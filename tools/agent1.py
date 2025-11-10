#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UIA Explorer/Crawler for Windows apps using pywinauto.
- Connect by PID / exe name / window title (regex or substring).
- Actively navigates safe controls (tabs, trees, menus, combos) to expose more UI.
- Captures a full JSON of the discovered UI tree + actions taken.

Requirements:
    pip install pywinauto

Usage:
    python uia_crawler.py <identifier> [--max-depth 20] [--max-actions 2000]
                          [--include-types TabItem,TreeItem,ComboBox,MenuItem,SplitButton]
                          [--exclude-types Button,Hyperlink]
                          [--no-interact] [--delay 0.1]

Where <identifier> can be PID (digits), exe name like chrome.exe, or a window title/substring.
"""

import sys
import re
import json
import time
import argparse
from pathlib import Path
from typing import Dict, Any, List, Set, Tuple

from pywinauto import Application, Desktop
from pywinauto.controls.uiawrapper import UIAWrapper
from pywinauto.base_wrapper import BaseWrapper


# ----------------------------- Utilities -----------------------------

def safe_getattr(obj, attr, default=None):
    try:
        return getattr(obj, attr)
    except Exception:
        return default

def rect_dict(wrapper: UIAWrapper):
    try:
        r = wrapper.rectangle()
        return {"left": int(r.left), "top": int(r.top), "right": int(r.right), "bottom": int(r.bottom)}
    except Exception:
        return None

def runtime_id_list(info) -> List[int] | None:
    rid = safe_getattr(info, "runtime_id", None)
    if rid is None:
        return None
    try:
        return list(rid)
    except Exception:
        try:
            return [int(x) for x in rid]
        except Exception:
            return None

def wrapper_properties(wrapper: UIAWrapper) -> Dict[str, Any]:
    info = wrapper.element_info
    return {
        "control_type": safe_getattr(info, "control_type", None),
        "name": safe_getattr(info, "name", None),
        "automation_id": safe_getattr(info, "automation_id", None),
        "class_name": safe_getattr(info, "class_name", None),
        "process_id": safe_getattr(info, "process_id", None),
        "framework_id": safe_getattr(info, "framework_id", None),
        "runtime_id": runtime_id_list(info),
        "handle": safe_int(wrapper, "handle"),
        "rectangle": rect_dict(wrapper),
        "is_enabled": safe_call_bool(wrapper, "is_enabled"),
        "is_visible": safe_call_bool(wrapper, "is_visible"),
        "depth_note": None,
    }

def safe_int(wrapper, attr):
    try:
        v = getattr(wrapper, attr)
        return int(v) if v is not None else None
    except Exception:
        return None

def safe_call_bool(wrapper, method):
    try:
        fn = getattr(wrapper, method)
        return bool(fn())
    except Exception:
        return None

def key_node_id(props: Dict[str, Any]) -> Tuple:
    """Create a stable-ish identity to dedupe during traversal."""
    return (
        props.get("control_type"),
        props.get("name"),
        props.get("automation_id"),
        tuple(props.get("runtime_id") or []),
        props.get("handle"),
    )

def supports(wrapper: UIAWrapper, method: str) -> bool:
    return hasattr(wrapper, method) and callable(getattr(wrapper, method, None))

def sleep_delay(seconds: float):
    if seconds and seconds > 0:
        time.sleep(seconds)

# --------------------------- Interaction Policy ---------------------------

DEFAULT_SAFE_ACTIONS = {
    "TabItem": ["select"],
    "TreeItem": ["expand", "collapse"],  # expand during entry; collapse on exit
    "MenuItem": ["expand_menu"],         # custom “open menu” without invoking command
    "ComboBox": ["expand", "collapse"],
    "SplitButton": ["expand"],           # when supported, expand drop
}

# Controls we only *inspect* (no action) by default
DEFAULT_NO_ACTION_TYPES = {
    "Button", "Hyperlink", "Edit", "Text", "Pane", "Window", "Group",
    "List", "ListItem", "DataItem", "Image", "StatusBar", "TitleBar",
    "ScrollBar", "ToolBar", "Thumb", "Separator", "CheckBox", "RadioButton",
}

def parse_types(csv: str) -> Set[str]:
    return set([s.strip() for s in csv.split(",") if s.strip()])

# ----------------------------- Connector -----------------------------

def connect_to_app(identifier: str, backend="uia") -> Tuple[Application, BaseWrapper]:
    app = Application(backend=backend)

    # PID
    if identifier.isdigit():
        app.connect(process=int(identifier))
        return app, app.top_window()

    # exe path/name
    try:
        app.connect(path=identifier)
        return app, app.top_window()
    except Exception:
        pass

    # title regex
    try:
        app.connect(title_re=identifier)
        return app, app.top_window()
    except Exception:
        pass

    # substring scan
    desktop = Desktop(backend=backend)
    for w in desktop.windows():
        title = safe_getattr(w.element_info, "name", "") or ""
        if identifier.lower() in title.lower():
            pid = safe_getattr(w.element_info, "process_id", None)
            if pid:
                try:
                    app.connect(process=pid)
                    return app, app.window(handle=w.handle)
                except Exception:
                    # fallback to wrapper from Desktop
                    return app, w

    raise RuntimeError(f"Cannot find window/process for identifier '{identifier}'")

# ---------------------------- Menu Helpers ----------------------------

def try_expand_menu(wrapper: UIAWrapper) -> bool:
    """
    Attempt to open a menu without invoking its command.
    Strategy:
      - if supports expand(): expand()
      - else try set_focus() + type_keys('%{DOWN}') on parent menubar (too invasive, skipped by default)
    We keep this minimal to avoid triggering app actions.
    """
    try:
        if supports(wrapper, "expand"):
            wrapper.expand()
            return True
    except Exception:
        pass
    return False

# ----------------------------- Crawler -----------------------------

class Crawler:
    def __init__(self,
                 include_types: Set[str] | None,
                 exclude_types: Set[str] | None,
                 safe_actions: Dict[str, List[str]],
                 do_interact: bool,
                 max_depth: int,
                 max_actions: int,
                 delay: float):
        self.include_types = include_types or set()
        self.exclude_types = exclude_types or set()
        self.safe_actions = safe_actions
        self.do_interact = do_interact
        self.max_depth = max_depth
        self.max_actions = max_actions
        self.delay = delay

        self.visited: Set[Tuple] = set()
        self.actions_taken = 0

    def should_visit(self, props: Dict[str, Any]) -> bool:
        ct = props.get("control_type")
        if self.include_types and ct not in self.include_types:
            return False
        if ct in self.exclude_types:
            return False
        return True

    def interact_if_safe(self, wrapper: UIAWrapper, props: Dict[str, Any], node: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Perform safe interactions to expose hidden children.
        Returns (entered_state_changed, actions_log).
        If we expanded something, we try to collapse on unwind.
        """
        if not self.do_interact:
            return False, []

        ct = props.get("control_type")
        actions = self.safe_actions.get(ct, [])
        logs = []
        changed = False

        # Avoid too many interactions
        if self.actions_taken >= self.max_actions:
            return False, []

        # TabItem → select
        if "select" in actions and supports(wrapper, "select"):
            try:
                wrapper.select()
                self.actions_taken += 1
                logs.append("select()")
                sleep_delay(self.delay)
                changed = True
            except Exception as e:
                logs.append(f"select() failed: {e}")

        # TreeItem → expand
        if "expand" in actions and supports(wrapper, "expand"):
            try:
                wrapper.expand()
                self.actions_taken += 1
                logs.append("expand()")
                sleep_delay(self.delay)
                changed = True
            except Exception as e:
                logs.append(f"expand() failed: {e}")

        # MenuItem → try expand
        if "expand_menu" in actions:
            try:
                if try_expand_menu(wrapper):
                    self.actions_taken += 1
                    logs.append("expand_menu()")
                    sleep_delay(self.delay)
                    changed = True
            except Exception as e:
                logs.append(f"expand_menu() failed: {e}")

        # ComboBox → expand
        if "expand" in actions and ct == "ComboBox" and supports(wrapper, "expand"):
            try:
                wrapper.expand()
                self.actions_taken += 1
                logs.append("combobox.expand()")
                sleep_delay(self.delay)
                changed = True
            except Exception as e:
                logs.append(f"combobox.expand() failed: {e}")

        # SplitButton → expand (if available)
        if "expand" in actions and ct == "SplitButton" and supports(wrapper, "expand"):
            try:
                wrapper.expand()
                self.actions_taken += 1
                logs.append("splitbutton.expand()")
                sleep_delay(self.delay)
                changed = True
            except Exception as e:
                logs.append(f"splitbutton.expand() failed: {e}")

        node["actions"] = logs
        return changed, logs

    def unwind_if_needed(self, wrapper: UIAWrapper, props: Dict[str, Any], node: Dict[str, Any]):
        """Collapse things we expanded, to leave the UI roughly as we found it."""
        ct = props.get("control_type")
        actions = self.safe_actions.get(ct, [])
        # Collapse for TreeItem / ComboBox / SplitButton if we expanded before
        if "expand" in actions:
            if supports(wrapper, "collapse"):
                try:
                    wrapper.collapse()
                    node.setdefault("actions_after", []).append("collapse()")
                    sleep_delay(self.delay)
                except Exception:
                    pass
        # Menus: best effort collapse via collapse()
        if "expand_menu" in actions and supports(wrapper, "collapse"):
            try:
                wrapper.collapse()
                node.setdefault("actions_after", []).append("collapse()")
                sleep_delay(self.delay)
            except Exception:
                pass

    def children_of(self, wrapper: UIAWrapper) -> List[UIAWrapper]:
        try:
            return wrapper.children()
        except Exception:
            return []

    def visit(self, wrapper: UIAWrapper, depth: int) -> Dict[str, Any]:
        if depth > self.max_depth:
            return {"note": "max depth reached"}

        # Normalize to wrapper object
        try:
            w = wrapper.wrapper_object()
        except Exception:
            w = wrapper

        props = wrapper_properties(w)
        props["depth_note"] = depth

        node_id = key_node_id(props)
        if node_id in self.visited:
            return {"note": "already visited", "ref": list(node_id)}
        self.visited.add(node_id)

        node: Dict[str, Any] = {"properties": props, "children": []}

        # Pre-action (expand/select) to reveal more children
        entered, _ = self.interact_if_safe(w, props, node)

        # Enumerate children
        for child in self.children_of(w):
            cprops = wrapper_properties(child)
            if not self.should_visit(cprops):
                # still include node stub to show layout, but skip deep visit
                node["children"].append({"properties": cprops, "children": [], "skipped": True})
                continue

            try:
                node["children"].append(self.visit(child, depth + 1))
            except Exception as e:
                node["children"].append({"error": f"child visit failed: {e}"})

            if self.actions_taken >= self.max_actions:
                node.setdefault("notes", []).append("max actions reached; traversal truncated")
                break

        # Post-action unwind
        if entered:
            self.unwind_if_needed(w, props, node)

        return node


# ------------------------------ Main ------------------------------

def main():
    parser = argparse.ArgumentParser(description="UIA Crawler with cautious interactions")
    parser.add_argument("identifier", help="PID | exe name (e.g., java.exe) | window title/regex/substring")
    parser.add_argument("--max-depth", type=int, default=20, help="Depth limit (default: 20)")
    parser.add_argument("--max-actions", type=int, default=2000, help="Max safe interactions to perform")
    parser.add_argument("--include-types", type=str, default="", help="Comma-separated control types to include (empty = all)")
    parser.add_argument("--exclude-types", type=str, default="", help="Comma-separated control types to exclude")
    parser.add_argument("--no-interact", action="store_true", help="Do not perform any actions; just enumerate")
    parser.add_argument("--delay", type=float, default=0.05, help="Delay in seconds after each action")

    args = parser.parse_args()
    include_types = parse_types(args.include_types) if args.include_types else set()
    exclude_types = parse_types(args.exclude_types) if args.exclude_types else set()

    # Compose action policy
    safe_actions = dict(DEFAULT_SAFE_ACTIONS)
    no_action_types = set(DEFAULT_NO_ACTION_TYPES)

    # If user explicitly includes some types, allow actions only for those types (if present in default list)
    if include_types:
        safe_actions = {k: v for k, v in safe_actions.items() if k in include_types}

    # If user excludes, remove from action map and add to skip
    for t in list(safe_actions.keys()):
        if t in exclude_types:
            safe_actions.pop(t, None)
    no_action_types |= exclude_types

    # Connect
    app, top = connect_to_app(args.identifier)
    try:
        root = top.wrapper_object()
    except Exception:
        root = top

    # Crawl
    ts = time.strftime("%Y%m%d-%H%M%S")
    out_path = Path(f"uia_crawl_{args.identifier.replace(' ', '_')}_{ts}.json").resolve()

    crawler = Crawler(
        include_types=include_types,
        exclude_types=exclude_types,
        safe_actions=safe_actions,
        do_interact=(not args.no_interact),
        max_depth=args.max_depth,
        max_actions=args.max_actions,
        delay=args.delay,
    )

    tree = {
        "inspected_identifier": args.identifier,
        "timestamp": ts,
        "policy": {
            "max_depth": args.max_depth,
            "max_actions": args.max_actions,
            "include_types": sorted(list(include_types)) if include_types else "ALL",
            "exclude_types": sorted(list(exclude_types)),
            "do_interact": not args.no_interact,
            "delay": args.delay,
            "safe_actions": safe_actions,
        },
        "root": crawler.visit(root, depth=0),
        "totals": {
            "visited_nodes": len(crawler.visited),
            "actions_taken": crawler.actions_taken,
        }
    }

    with out_path.open("w", encoding="utf-8") as f:
        json.dump(tree, f, indent=2, ensure_ascii=False)

    print(str(out_path))


if __name__ == "__main__":
    main()
