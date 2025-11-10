#!/usr/bin/env python3
import sys, json, time
from pathlib import Path
from pywinauto import Application, Desktop
from pywinauto.controls.uiawrapper import UIAWrapper

def safe_getattr(obj, attr, default=None):
    try:
        return getattr(obj, attr)
    except Exception:
        return default

def supports_method(wrapper: UIAWrapper, method: str) -> bool:
    """Check if wrapper supports a specific method safely"""
    return hasattr(wrapper, method) and callable(getattr(wrapper, method, None))

def get_children_count(wrapper: UIAWrapper) -> int:
    """Get count of children safely"""
    try:
        return len(wrapper.children())
    except Exception:
        return 0

def detect_ui_change(wrapper: UIAWrapper, before_count: int) -> dict:
    """Detect if UI structure changed after interaction"""
    try:
        after_count = get_children_count(wrapper)
        return {
            "children_before": before_count,
            "children_after": after_count,
            "new_elements_revealed": max(0, after_count - before_count),
            "ui_changed": after_count != before_count
        }
    except Exception:
        return {"ui_changed": False, "error": "detection_failed"}

def should_interact_with_button(wrapper: UIAWrapper) -> bool:
    """
    Determine if a button should be clicked based on its properties.
    Returns True for navigation, menu, dropdown, and other safe exploration buttons.
    """
    try:
        info = wrapper.element_info
        name = safe_getattr(info, "name", "").lower()
        automation_id = safe_getattr(info, "automation_id", "").lower()
        
        # Navigation and menu buttons
        navigation_keywords = [
            "open navigation", "navigation", "menu", "hamburger", "toggle", 
            "expand", "more", "options", "settings", "view", "mode"
        ]
        
        # Safe automation IDs that typically open menus/options
        safe_automation_ids = [
            "togglepanebutton", "navigationbutton", "menubutton", 
            "morebutton", "optionsbutton", "viewbutton"
        ]
        
        # Check name for navigation keywords
        for keyword in navigation_keywords:
            if keyword in name:
                return True
                
        # Check automation ID
        for safe_id in safe_automation_ids:
            if safe_id in automation_id:
                return True
                
        # Additional heuristics for flyout/dropdown buttons
        if any(word in name for word in ["flyout", "dropdown", "history", "memory"]):
            return True
            
        return False
        
    except Exception:
        return False

def safe_interact(wrapper: UIAWrapper, control_type: str, delay: float = 0.1) -> list:
    """
    Safely interact with UI elements to expose hidden children.
    Returns list of actions taken.
    """
    actions_taken = []
    
    try:
        if control_type == "TabItem" and supports_method(wrapper, "select"):
            wrapper.select()
            actions_taken.append("selected_tab")
            time.sleep(delay)
            
        elif control_type == "TreeItem" and supports_method(wrapper, "expand"):
            wrapper.expand()
            actions_taken.append("expanded_tree")
            time.sleep(delay)
            
        elif control_type == "ComboBox" and supports_method(wrapper, "expand"):
            wrapper.expand()
            actions_taken.append("expanded_combo")
            time.sleep(delay)
            
        elif control_type == "MenuItem" and supports_method(wrapper, "expand"):
            wrapper.expand()
            actions_taken.append("expanded_menu")
            time.sleep(delay)
            
        elif control_type == "SplitButton" and supports_method(wrapper, "expand"):
            wrapper.expand()
            actions_taken.append("expanded_split_button")
            time.sleep(delay)
            
        elif control_type == "Button":
            # Check if this button should be clicked for exploration
            if should_interact_with_button(wrapper):
                # Try multiple interaction methods
                clicked = False
                
                # Method 1: Try expand() first for dropdown buttons
                if supports_method(wrapper, "expand"):
                    try:
                        wrapper.expand()
                        actions_taken.append("expanded_button")
                        clicked = True
                        time.sleep(delay)
                    except Exception:
                        pass
                
                # Method 2: Try click() for navigation buttons
                if not clicked and supports_method(wrapper, "click"):
                    try:
                        wrapper.click()
                        actions_taken.append("clicked_button")
                        clicked = True
                        time.sleep(delay)
                    except Exception as e:
                        actions_taken.append(f"click_failed: {str(e)}")
                
                # Method 3: Try invoke() pattern
                if not clicked and supports_method(wrapper, "invoke"):
                    try:
                        wrapper.invoke()
                        actions_taken.append("invoked_button")
                        clicked = True
                        time.sleep(delay)
                    except Exception:
                        pass
                
                if not clicked:
                    actions_taken.append("button_interaction_failed")
            else:
                actions_taken.append("button_skipped_not_safe")
            
    except Exception as e:
        actions_taken.append(f"interaction_failed: {str(e)}")
    
    return actions_taken

def wrapper_to_dict(wrapper: UIAWrapper):
    info = wrapper.element_info
    try:
        r = wrapper.rectangle()
        rect = {"left": int(r.left), "top": int(r.top),
                "right": int(r.right), "bottom": int(r.bottom)}
    except Exception:
        rect = None
    runtime_id = safe_getattr(info, "runtime_id", None)
    try:
        if runtime_id is not None:
            runtime_id = list(runtime_id)
    except Exception:
        runtime_id = str(runtime_id)
    d = {
        "control_type": safe_getattr(info, "control_type", None),
        "name": safe_getattr(info, "name", None),
        "automation_id": safe_getattr(info, "automation_id", None),
        "class_name": safe_getattr(info, "class_name", None),
        "process_id": safe_getattr(info, "process_id", None),
        "runtime_id": runtime_id,
        "framework_id": safe_getattr(info, "framework_id", None),
        "rectangle": rect,
        "is_enabled": None,
        "is_visible": None,
        "handle": None,
    }
    try: d["is_enabled"] = wrapper.is_enabled()
    except: pass
    try: d["is_visible"] = wrapper.is_visible()
    except: pass
    try: d["handle"] = int(wrapper.handle) if wrapper.handle else None
    except: pass
    return d

def build_tree(wrapper, max_depth=15, depth=0, interact=True, max_interactions=500, 
               interaction_count=[0], visited_elements=None):
    """
    Recursively build UI tree with optional interaction to expose hidden elements.
    
    Args:
        wrapper: UI element wrapper
        max_depth: Maximum recursion depth
        depth: Current depth
        interact: Whether to interact with elements
        max_interactions: Maximum number of interactions allowed
        interaction_count: Mutable list to track interaction count
        visited_elements: Set to track visited elements and avoid loops
    """
    if depth > max_depth: 
        return {"note": "max depth reached"}
    
    if interaction_count[0] >= max_interactions:
        return {"note": "max interactions reached"}
    
    # Initialize visited set on first call
    if visited_elements is None:
        visited_elements = set()
    
    node = wrapper_to_dict(wrapper)
    
    # Create unique identifier for this element to avoid infinite loops
    element_id = (
        node.get("control_type"),
        node.get("name"),
        node.get("automation_id"),
        tuple(node.get("runtime_id", []) or []),
        node.get("handle")
    )
    
    if element_id in visited_elements:
        return {"note": "already visited", "element_signature": str(element_id)}
    
    visited_elements.add(element_id)
    
    # Capture initial state
    initial_children_count = get_children_count(wrapper)
    
    # Try to interact with element to reveal more UI
    actions_taken = []
    ui_change_info = {}
    
    if interact and interaction_count[0] < max_interactions:
        control_type = node.get("control_type")
        # Expand list of interactive elements to include Buttons
        if control_type in ["TabItem", "TreeItem", "ComboBox", "MenuItem", "SplitButton", "Button"]:
            actions_taken = safe_interact(wrapper, control_type)
            if actions_taken and not any("failed" in action for action in actions_taken):
                interaction_count[0] += 1
                # Add a longer delay for UI to stabilize after button clicks
                if control_type == "Button" and any("click" in action or "invoke" in action for action in actions_taken):
                    time.sleep(0.5)  # Extra time for UI changes to take effect
                
                # Check if interaction revealed new UI elements
                ui_change_info = detect_ui_change(wrapper, initial_children_count)
                if ui_change_info.get("ui_changed"):
                    actions_taken.append(f"revealed_{ui_change_info.get('new_elements_revealed', 0)}_new_elements")
    
    node["actions_performed"] = actions_taken
    node["depth"] = depth
    if ui_change_info:
        node["ui_change_detected"] = ui_change_info
    
    # Get children (potentially new ones after interaction)
    children = []
    try: 
        child_wrappers = wrapper.children()
    except Exception: 
        child_wrappers = []
    
    for cw in child_wrappers:
        try: 
            child_node = build_tree(cw, max_depth, depth + 1, interact, 
                                  max_interactions, interaction_count, visited_elements)
            children.append(child_node)
        except Exception as e: 
            children.append({"error": f"failed to read child: {str(e)}"})
        
        # Break if we've hit interaction limit
        if interaction_count[0] >= max_interactions:
            children.append({"note": "stopping due to interaction limit"})
            break
    
    node["children"] = children
    
    # Cleanup: try to collapse what we expanded (be nice to the UI)
    if actions_taken and interact:
        try:
            control_type = node.get("control_type")
            if control_type in ["TreeItem", "ComboBox", "SplitButton"] and supports_method(wrapper, "collapse"):
                wrapper.collapse()
                node["cleanup_action"] = "collapsed"
        except Exception:
            node["cleanup_action"] = "collapse_failed"
    
    return node

def connect_to_app(identifier: str, backend="uia"):
    app = Application(backend=backend)
    
    # if numeric, assume PID
    if identifier.isdigit():
        pid = int(identifier)
        app.connect(process=pid)
        return app, app.top_window()

    # 1) try by executable path
    try:
        app.connect(path=identifier)
        return app, app.top_window()
    except: 
        pass

    # 2) title regex
    try:
        app.connect(title_re=identifier)
        return app, app.top_window()
    except: 
        pass

    # 3) Enhanced substring match with filtering
    desktop = Desktop(backend=backend)
    candidates = []
    
    for w in desktop.windows():
        try:
            title = safe_getattr(w.element_info, "name", "") or ""
            class_name = safe_getattr(w.element_info, "class_name", "") or ""
            pid = safe_getattr(w.element_info, "process_id", None)
            
            if identifier.lower() in title.lower() and pid:
                # Filter out unwanted applications
                if any(unwanted in title for unwanted in ["Visual Studio Code", "Chrome", "Edge", "- Work -"]):
                    continue
                
                # Prioritize specific window classes for calculator
                priority = 0
                if identifier.lower() == "calculator":
                    if "ApplicationFrameWindow" in class_name:
                        priority = 3  # Highest priority for modern Calculator UI
                    elif "Calculator" in title and "Calculator" == title.strip():
                        priority = 2  # Pure Calculator title
                    else:
                        priority = 1
                
                candidates.append({
                    'window': w,
                    'pid': pid,
                    'title': title,
                    'class': class_name,
                    'priority': priority
                })
        except Exception:
            continue
    
    # Sort by priority (highest first)
    candidates.sort(key=lambda x: x['priority'], reverse=True)
    
    for candidate in candidates:
        try:
            app.connect(process=candidate['pid'])
            print(f"[+] Connected to: {candidate['title']} (PID: {candidate['pid']}, Class: {candidate['class']})")
            return app, app.window(handle=candidate['window'].handle)
        except Exception:
            continue
    
    # If no candidates found, try the original method
    for w in desktop.windows():
        title = safe_getattr(w.element_info, "name", "") or ""
        if identifier.lower() in title.lower():
            pid = safe_getattr(w.element_info, "process_id", None)
            if pid:
                try:
                    app.connect(process=pid)
                    return app, app.window(handle=w.handle)
                except: 
                    return None, w
    
    raise RuntimeError(f"Cannot find window or process for identifier '{identifier}'")

def main():
    if len(sys.argv) < 2:
        print("Usage: python agent.py <window-title|exe-name|pid> [--no-interact] [--max-interactions N]")
        print("Examples:")
        print("  python agent.py chrome")
        print("  python agent.py notepad.exe") 
        print("  python agent.py 1234")
        print("  python agent.py calculator --no-interact")
        print("  python agent.py \"My App\" --max-interactions 100")
        sys.exit(1)
    
    # Parse arguments
    identifier = sys.argv[1]
    interact = True
    max_interactions = 500
    
    for i, arg in enumerate(sys.argv[2:], 2):
        if arg == "--no-interact":
            interact = False
        elif arg == "--max-interactions" and i + 1 < len(sys.argv):
            try:
                max_interactions = int(sys.argv[i + 1])
            except ValueError:
                print("Error: --max-interactions must be followed by a number")
                sys.exit(1)
    
    print(f"[*] Connecting to: {identifier}")
    print(f"[*] Interactive mode: {'ON' if interact else 'OFF'}")
    print(f"[*] Max interactions: {max_interactions}")
    
    ts = time.strftime("%Y%m%d-%H%M%S")
    mode_suffix = "interactive" if interact else "passive"
    out_path = Path(f"uia_layout_{identifier}_{mode_suffix}_{ts}.json").resolve()
    
    try:
        app, top_window = connect_to_app(identifier)
        print(f"[+] Connected successfully!")
        
        try: 
            root = top_window.wrapper_object()
        except: 
            root = top_window
        
        print(f"[*] Starting UI exploration...")
        interaction_count = [0]  # Mutable counter
        tree_data = {
            "identifier": identifier, 
            "timestamp": ts,
            "mode": "interactive" if interact else "passive",
            "max_interactions_allowed": max_interactions,
            "root": build_tree(root, interact=interact, max_interactions=max_interactions, 
                             interaction_count=interaction_count)
        }
        
        # Add statistics
        tree_data["statistics"] = {
            "total_interactions_performed": interaction_count[0],
            "exploration_complete": interaction_count[0] < max_interactions
        }
        
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(tree_data, f, indent=2, ensure_ascii=False)
        
        print(f"[+] Layout exported to {out_path}")
        print(f"[+] Performed {interaction_count[0]} interactions")
        
    except Exception as e:
        print(f"[!] Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
