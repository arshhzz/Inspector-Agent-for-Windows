#!/usr/bin/env python3
"""
Deep Recursive UI Explorer

This enhanced version performs complete recursive exploration of dynamic UI elements.
When it clicks buttons like "File", it explores all revealed elements recursively
until no more interactive elements can be found.

Key Features:
- Recursive exploration of dynamic menus/dropdowns
- Smart interaction strategies for different element types
- Robust error handling to prevent crashes
- Progress tracking and detailed logging
- Configurable safety limits
"""

import sys
import json
import time
import traceback
from pathlib import Path
from pywinauto import Application, Desktop
from pywinauto.controls.uiawrapper import UIAWrapper
from typing import Dict, Any, List, Set, Optional

class DeepUIExplorer:
    def __init__(self, max_depth=25, max_interactions=1000, delay=0.2, timeout=30):
        self.max_depth = max_depth
        self.max_interactions = max_interactions  
        self.delay = delay
        self.timeout = timeout
        
        # Tracking
        self.visited_elements = set()
        self.interaction_count = 0
        self.exploration_log = []
        self.discovered_elements = []
        
        # Section tracking for comprehensive exploration
        self.major_sections_visited = set()
        self.navigation_elements = []  # Store found navigation elements for later exploration
        self.explored_windows = set()  # Track explored windows to prevent recursion
        
        # Safety - buttons/elements to avoid
        self.dangerous_keywords = {
            'delete', 'remove', 'uninstall', 'format', 'reset', 'clear all',
            'factory reset', 'erase', 'wipe', 'destroy', 'purge', 'close window'
        }
        
        # Interactive element types to explore
        self.interactive_types = {
            'Button', 'MenuItem', 'ComboBox', 'DropDownButton', 
            'TabItem', 'TreeItem', 'SplitButton', 'MenuButton',
            'ListItem', 'CheckBox', 'RadioButton', 'Edit',
            'Hyperlink', 'Image', 'Text', 'Link', 'Custom'
        }
        
        # Scrollable container types
        self.scrollable_types = {
            'List', 'Tree', 'DataGrid', 'Pane', 'ScrollViewer',
            'Table', 'Document', 'Group'
        }
    
    def safe_getattr(self, obj, attr, default=None):
        """Safely get attribute from object"""
        try:
            return getattr(obj, attr, default)
        except Exception:
            return default
    
    def is_safe_to_interact(self, wrapper: UIAWrapper) -> bool:
        """Determine if element is safe to interact with"""
        try:
            info = wrapper.element_info
            name = self.safe_getattr(info, "name", "").lower()
            automation_id = self.safe_getattr(info, "automation_id", "").lower()
            
            # Check for dangerous keywords
            text_to_check = f"{name} {automation_id}"
            for keyword in self.dangerous_keywords:
                if keyword in text_to_check:
                    return False
            
            # Must be enabled and visible
            if not wrapper.is_enabled() or not wrapper.is_visible():
                return False
                
            return True
            
        except Exception as e:
            self.log_action(f"Safety check failed: {e}")
            return False
    
    def get_element_signature(self, wrapper: UIAWrapper) -> str:
        """Generate unique signature for element to avoid revisiting"""
        try:
            info = wrapper.element_info
            signature_parts = [
                self.safe_getattr(info, "control_type", ""),
                self.safe_getattr(info, "name", ""),
                self.safe_getattr(info, "automation_id", ""),
                self.safe_getattr(info, "class_name", ""),
                str(self.safe_getattr(info, "runtime_id", []))
            ]
            return "|".join(str(part) for part in signature_parts)
        except Exception:
            return f"unknown_{id(wrapper)}"
    
    def wait_for_ui_settle(self, seconds=1.0):
        """Wait for UI to settle after interactions"""
        time.sleep(seconds)
    
    def robust_click(self, wrapper: UIAWrapper) -> bool:
        """Try multiple click methods for better compatibility"""
        
        # Method 1: Standard click
        try:
            if hasattr(wrapper, 'click'):
                wrapper.click()
                return True
        except Exception:
            pass
        
        # Method 2: Click via invoke pattern
        try:
            if hasattr(wrapper.element_info, 'invoke') or hasattr(wrapper, 'invoke'):
                if hasattr(wrapper, 'invoke'):
                    wrapper.invoke()
                else:
                    wrapper.element_info.invoke()
                return True
        except Exception:
            pass
        
        # Method 3: Mouse click at element center
        try:
            rect = wrapper.rectangle()
            center_x = rect.left + (rect.width() // 2)
            center_y = rect.top + (rect.height() // 2)
            
            import pyautogui
            pyautogui.click(center_x, center_y)
            return True
        except Exception:
            pass
        
        # Method 4: Set focus and send Enter
        try:
            wrapper.set_focus()
            time.sleep(0.1)
            wrapper.type_keys('{ENTER}')
            return True
        except Exception:
            pass
        
        # Method 5: Try parent element
        try:
            parent = wrapper.parent()
            if parent and hasattr(parent, 'click'):
                parent.click()
                return True
        except Exception:
            pass
        
        return False
    
    def log_action(self, message: str):
        """Log action with timestamp"""
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.exploration_log.append(log_entry)
        print(log_entry)
    
    def is_element_visible(self, wrapper: UIAWrapper) -> bool:
        """Check if element is actually visible on screen"""
        try:
            if not wrapper.is_visible():
                return False
            
            # Check if element has valid rectangle
            rect = wrapper.rectangle()
            if rect.width() <= 0 or rect.height() <= 0:
                return False
            
            # Basic screen bounds check
            if rect.left > 3000 or rect.top > 2000 or rect.right < -100 or rect.bottom < -100:
                return False
                
            return True
        except Exception:
            return False
    
    def scroll_element_into_view(self, wrapper: UIAWrapper) -> bool:
        """Attempt to scroll element into view"""
        try:
            # Try to set focus to make element visible
            wrapper.set_focus()
            self.wait_for_ui_settle(0.3)
            
            # Check if element became visible
            if self.is_element_visible(wrapper):
                self.log_action(f"✓ Scrolled element into view")
                return True
                
            # Try scrolling parent containers
            parent = wrapper.parent()
            for _ in range(3):  # Try up to 3 parent levels
                try:
                    if parent and hasattr(parent, 'scroll'):
                        # Try different scroll directions
                        try:
                            parent.scroll('down', 'page')
                            self.wait_for_ui_settle(0.5)
                            if self.is_element_visible(wrapper):
                                self.log_action(f"✓ Scrolled container down to reveal element")
                                return True
                        except Exception:
                            pass
                        
                        try:
                            parent.scroll('up', 'page') 
                            self.wait_for_ui_settle(0.5)
                            if self.is_element_visible(wrapper):
                                self.log_action(f"✓ Scrolled container up to reveal element")
                                return True
                        except Exception:
                            pass
                    
                    parent = parent.parent() if parent else None
                except Exception:
                    break
                    
            return False
            
        except Exception as e:
            self.log_action(f"Scroll attempt failed: {e}")
            return False
    
    def explore_scrollable_container(self, wrapper: UIAWrapper) -> List[Dict[str, Any]]:
        """Explore scrollable containers by scrolling to reveal all content"""
        discovered_elements = []
        
        try:
            control_type = self.safe_getattr(wrapper.element_info, "control_type", "")
            
            # Only attempt scrolling for containers that are likely to be scrollable
            scrollable_candidates = {'List', 'Tree', 'DataGrid', 'Document'}
            if control_type not in scrollable_candidates:
                return discovered_elements
            
            # Check if element actually supports scrolling before attempting
            try:
                # Quick check for scroll patterns
                scroll_patterns = wrapper.get_scroll_info()
                if not scroll_patterns.get('vertical', False):
                    return discovered_elements
            except Exception:
                # If we can't check scroll info, don't attempt scrolling
                return discovered_elements
            
            self.log_action(f"Attempting to scroll {control_type} to discover hidden content")
            
            # Get initial children count
            initial_children = wrapper.children()
            initial_count = len(initial_children)
            
            # Use a more conservative scrolling approach
            scroll_attempts = 0
            max_scroll_attempts = 3  # Reduced attempts
            
            while scroll_attempts < max_scroll_attempts:
                try:
                    # Try multiple scrolling methods
                    scrolled = False
                    
                    # Method 1: PyWinAuto scroll
                    try:
                        wrapper.scroll('down', 'page')
                        scrolled = True
                    except Exception:
                        pass
                    
                    # Method 2: Keyboard scrolling as fallback
                    if not scrolled:
                        try:
                            wrapper.set_focus()
                            wrapper.type_keys('{PGDN}')
                            scrolled = True
                        except Exception:
                            pass
                    
                    if not scrolled:
                        break  # Can't scroll, exit early
                    
                    self.wait_for_ui_settle(0.8)  # Longer wait for dynamic content
                    
                    # Check for new children
                    current_children = wrapper.children()
                    current_count = len(current_children)
                    
                    if current_count > initial_count:
                        new_elements = current_count - initial_count
                        self.log_action(f"✓ Scrolling revealed {new_elements} new elements")
                        
                        # Add newly discovered elements to exploration list
                        for child in current_children[initial_count:]:
                            if self.is_element_visible(child):
                                discovered_elements.append(child)
                        
                        initial_count = current_count
                        scroll_attempts = 0  # Reset counter on success
                    else:
                        scroll_attempts += 1
                        
                except Exception as e:
                    scroll_attempts += 1
                    if scroll_attempts >= max_scroll_attempts:
                        break
            
            # Scroll back to top for consistent state
            try:
                wrapper.scroll('up', 'line', count=10)
                self.wait_for_ui_settle(0.3)
            except Exception:
                try:
                    wrapper.set_focus()
                    wrapper.type_keys('^{HOME}')  # Ctrl+Home
                    self.wait_for_ui_settle(0.3)
                except Exception:
                    pass
                
        except Exception as e:
            # Don't log scroll errors unless they're unexpected
            if "not scrollable" not in str(e).lower():
                self.log_action(f"Scrollable container exploration failed: {e}")
        
        return discovered_elements
    
    def interact_with_element(self, wrapper: UIAWrapper) -> bool:
        """Perform appropriate interaction based on element type"""
        try:
            info = wrapper.element_info
            control_type = self.safe_getattr(info, "control_type", "")
            name = self.safe_getattr(info, "name", "")
            
            self.log_action(f"Interacting with {control_type}: '{name}'")
            
            # Count children before interaction
            children_before = self.get_children_count(wrapper.parent())
            
            success = False
            
            if control_type == "MenuItem":
                # For menu items, click to open the menu and explore its contents
                try:
                    # First try clicking to open menu
                    if self.robust_click(wrapper):
                        self.wait_for_ui_settle(1.0)
                        self.log_action(f"✓ Clicked MenuItem: '{name}' - exploring menu contents")
                        
                        # Now find and explore the opened menu
                        self.explore_opened_menus(wrapper)
                        success = True
                    else:
                        # Fallback: try hover/expand
                        wrapper.set_focus()
                        self.wait_for_ui_settle(0.5)
                        if hasattr(wrapper, 'expand') and callable(wrapper.expand):
                            wrapper.expand()
                            self.wait_for_ui_settle(0.5)
                            self.explore_opened_menus(wrapper)
                        success = True
                except Exception as e:
                    self.log_action(f"MenuItem interaction failed: {e}")
            
            elif control_type in ["ComboBox", "DropDownButton"]:
                try:
                    wrapper.expand()
                    success = True
                except Exception as e:
                    self.log_action(f"Dropdown expansion failed: {e}")
            
            elif control_type == "TabItem":
                try:
                    wrapper.select()
                    success = True
                except Exception as e:
                    self.log_action(f"Tab selection failed: {e}")
            
            elif control_type == "TreeItem":
                try:
                    wrapper.expand()
                    success = True
                except Exception as e:
                    self.log_action(f"Tree expansion failed: {e}")
            
            elif control_type in ["Button", "ListItem", "Hyperlink", "Image"]:
                # Enhanced button/clickable element handling
                element_name = name.lower() if name else ""
                automation_id = self.safe_getattr(wrapper.element_info, "automation_id", "").lower()
                
                # Check for dangerous actions to avoid
                is_dangerous = any(danger in element_name for danger in self.dangerous_keywords)
                
                # Expanded safe interaction keywords for comprehensive exploration
                safe_keywords = [
                    'activity', 'chat', 'calendar', 'calls', 'teams', 'files', 'onedrive', 'copilot',
                    'intranet', 'workday', 'people', 'apps', 'tab', 'menu', 'navigation',
                    'more', 'options', 'expand', 'show', 'view', 'details', 'filter',
                    'settings', 'preferences', 'configure', 'advanced', 'tools', 'search',
                    'find', 'browse', 'explore', 'dropdown', 'popup', 'help', 'info',
                    'open', 'select', 'choose', 'pick', 'navigate', 'go', 'list', 'items',
                    'content', 'data', 'folder', 'directory', 'contacts', 'profile'
                ]
                
                # Check if element seems safe to click or is a navigation element
                is_safe_click = any(keyword in element_name or keyword in automation_id 
                                   for keyword in safe_keywords)
                
                # Be more aggressive about clicking navigation and UI elements for comprehensive exploration
                should_interact = (
                    not is_dangerous and (
                        control_type in ["ListItem", "Hyperlink", "CheckBox", "RadioButton"] or
                        is_safe_click or
                        not element_name or  # Elements without names are often safe navigation
                        (wrapper.is_enabled() and control_type == "Button") or  # Click most enabled buttons
                        'ctrl+' in element_name  # Keyboard shortcut elements are navigation
                    )
                )
                
                if should_interact:
                    try:
                        # Ensure element is visible before clicking
                        if not self.is_element_visible(wrapper):
                            if self.scroll_element_into_view(wrapper):
                                self.log_action(f"Scrolled {control_type} into view before clicking")
                            else:
                                self.log_action(f"Could not make {control_type} visible for clicking")
                                return False
                        
                        # Try multiple click methods for better compatibility
                        if self.robust_click(wrapper):
                            success = True
                            self.log_action(f"✓ Clicked {control_type}: '{name}'")
                        else:
                            self.log_action(f"{control_type} click failed: No working click method found")
                    except Exception as e:
                        self.log_action(f"{control_type} click failed: {e}")
                else:
                    self.log_action(f"Skipping potentially unsafe {control_type}: '{name}'")
            
            elif control_type == "Edit":
                # Interact with text fields by setting focus (reveals any dropdowns/suggestions)
                try:
                    if not self.is_element_visible(wrapper):
                        self.scroll_element_into_view(wrapper)
                    
                    wrapper.set_focus()
                    self.wait_for_ui_settle(0.3)
                    success = True
                    self.log_action(f"✓ Focused Edit field: '{name}'")
                except Exception as e:
                    self.log_action(f"Edit field focus failed: {e}")
            
            elif control_type in ["CheckBox", "RadioButton"]:
                # Interact with checkboxes and radio buttons
                try:
                    if not self.is_element_visible(wrapper):
                        self.scroll_element_into_view(wrapper)
                    
                    # Toggle state to see any dependent UI changes
                    wrapper.click()
                    self.wait_for_ui_settle(0.3)
                    success = True
                    self.log_action(f"✓ Toggled {control_type}: '{name}'")
                except Exception as e:
                    self.log_action(f"{control_type} toggle failed: {e}")
                    
            else:
                # For other interactive types, try focus/hover
                try:
                    if not self.is_element_visible(wrapper):
                        self.scroll_element_into_view(wrapper)
                        
                    wrapper.set_focus()
                    self.wait_for_ui_settle(0.2)
                    success = True
                    self.log_action(f"✓ Focused {control_type}: '{name}'")
                except Exception as e:
                    self.log_action(f"{control_type} focus failed: {e}")
            
            if success:
                self.interaction_count += 1
                self.wait_for_ui_settle(self.delay)
                
                # Check if new elements appeared
                children_after = self.get_children_count(wrapper.parent())
                if children_after > children_before:
                    new_elements = children_after - children_before
                    self.log_action(f"✓ Interaction revealed {new_elements} new elements")
                
                # After clicking menus/buttons, explore any new content that appears
                if control_type in ["Button", "MenuItem", "Hyperlink"]:
                    self.wait_for_ui_settle(1.0)  # Give UI time to respond
                    
                    # Check for new windows
                    self.handle_new_windows()
                    
                    # Also check for new UI elements in the current context (menus, dialogs, etc.)
                    self.explore_opened_content(wrapper)
                
                return True
            
        except Exception as e:
            self.log_action(f"Interaction error: {e}")
            
        return False
    
    def get_children_count(self, wrapper: UIAWrapper) -> int:
        """Get count of children safely"""
        try:
            return len(wrapper.children())
        except Exception:
            return 0
    
    def identify_major_navigation(self, wrapper: UIAWrapper, name: str, depth: int):
        """Identify and track major navigation elements for comprehensive exploration"""
        if not name:
            return False
            
        name_lower = name.lower()
        
        # Major application sections/tabs to explore
        major_sections = [
            'activity', 'chat', 'calendar', 'calls', 'teams', 'files', 'onedrive',
            'copilot', 'people', 'contacts', 'settings', 'apps', 'notifications',
            'search', 'profile', 'status', 'meetings', 'tasks', 'notes'
        ]
        
        # Check if this is a major navigation element
        for section in major_sections:
            if (section in name_lower and 
                depth < 20 and  # Only consider navigation elements at reasonable depth
                section not in self.major_sections_visited):
                
                # Store navigation element for later exploration
                self.navigation_elements.append({
                    'wrapper': wrapper,
                    'name': name,
                    'section': section,
                    'depth': depth
                })
                
                self.log_action(f"🎯 Found major navigation: '{name}' (Section: {section})")
                return True
        
        return False
    
    def handle_new_windows(self) -> bool:
        """Detect and explore any new windows that may have opened during interactions"""
        try:
            from pywinauto import Desktop
            
            # Get all current windows
            desktop = Desktop(backend="uia")
            current_windows = []
            
            # Find visible application windows
            for window in desktop.windows():
                try:
                    if (window.is_visible() and 
                        window.window_text() and 
                        window.rectangle().width() > 100 and 
                        window.rectangle().height() > 100):
                        current_windows.append({
                            'handle': window.handle,
                            'title': window.window_text(),
                            'wrapper': window
                        })
                except Exception:
                    continue
            
            # Check if there are new windows we haven't explored
            for win_info in current_windows:
                title = win_info['title']
                wrapper = win_info['wrapper']
                
                # Skip if we've already explored this window
                window_signature = f"{title}_{win_info['handle']}"
                if window_signature in self.explored_windows:
                    continue
                
                self.explored_windows.add(window_signature)
                
                # Skip Teams windows completely
                if 'teams' in title.lower() or 'microsoft teams' in title.lower():
                    continue
                
                # Look for dialog boxes, popups, or new application windows related to Notion
                dialog_keywords = ['dialog', 'popup', 'authentication', 'login', 'sign', 'connect', 'setup', 'configuration']
                is_dialog = any(keyword in title.lower() for keyword in dialog_keywords)
                is_notion_related = 'notion' in title.lower() or 'todos' in title.lower()
                
                if is_dialog or is_notion_related:
                    self.log_action(f"🪟 Detected new window: '{title}' - exploring content")
                    
                    try:
                        # Explore the new window
                        new_window_exploration = self.explore_element_recursive(wrapper, depth=0)
                        self.log_action(f"✅ Completed exploration of new window: '{title}'")
                        return True
                        
                    except Exception as e:
                        self.log_action(f"Error exploring new window '{title}': {e}")
            
            return False
            
        except Exception as e:
            self.log_action(f"Error in new window detection: {e}")
            return False
    
    def explore_opened_content(self, clicked_wrapper: UIAWrapper):
        """Explore content that appears after clicking (menus, dialogs, popups)"""
        try:
            self.wait_for_ui_settle(0.5)
            
            # Get the top level window to check for new content
            top_window = clicked_wrapper.top_level_parent()
            
            # Look for common popup/menu containers
            popup_types = ['Menu', 'PopupWindow', 'ToolTip', 'Dialog', 'Pane']
            
            for popup_type in popup_types:
                try:
                    # Find elements of this type that might be new popups/menus
                    popups = top_window.descendants(control_type=popup_type)
                    
                    for popup in popups:
                        try:
                            # Check if this popup is visible and not already explored
                            if (popup.is_visible() and 
                                popup.rectangle().width() > 50 and 
                                popup.rectangle().height() > 50):
                                
                                popup_name = self.safe_getattr(popup, 'window_text', '') or popup_type
                                
                                # Skip if we've already explored this popup recently
                                signature = self.get_element_signature(popup)
                                if signature not in self.visited_elements:
                                    self.log_action(f"🔍 Exploring opened {popup_type}: '{popup_name}'")
                                    
                                    # Explore the popup content with limited depth
                                    self.explore_element_recursive(popup, depth=0)
                                    self.visited_elements.add(signature)
                                    
                                    self.log_action(f"✅ Finished exploring {popup_type}: '{popup_name}'")
                        
                        except Exception as e:
                            continue
                            
                except Exception:
                    continue
                    
        except Exception as e:
            self.log_action(f"Error exploring opened content: {e}")
    
    def explore_opened_menus(self, menu_wrapper: UIAWrapper):
        """Specifically explore menu contents when a menu is opened"""
        try:
            self.wait_for_ui_settle(0.5)
            
            # Get the top window and look for menu elements
            top_window = menu_wrapper.top_level_parent()
            
            # Find any menu or popup elements that appeared
            menu_elements = []
            
            try:
                # Look for Menu controls
                menus = top_window.descendants(control_type="Menu")
                menu_elements.extend(menus)
                
                # Also look for Panes that might be menu containers
                panes = top_window.descendants(control_type="Pane")
                for pane in panes:
                    try:
                        # Check if this pane looks like a menu (has menu items as children)
                        children = pane.children()
                        if any(child.element_info.control_type == "MenuItem" for child in children):
                            menu_elements.append(pane)
                    except Exception:
                        continue
            except Exception:
                pass
            
            # Explore each menu we found
            for menu_elem in menu_elements:
                try:
                    if (menu_elem.is_visible() and 
                        menu_elem.rectangle().width() > 10 and 
                        menu_elem.rectangle().height() > 10):
                        
                        signature = self.get_element_signature(menu_elem)
                        if signature not in self.visited_elements:
                            self.log_action(f"📋 Exploring menu contents")
                            
                            # Explore menu items within this menu
                            menu_items = menu_elem.descendants(control_type="MenuItem")
                            for item in menu_items[:10]:  # Limit to first 10 items to avoid infinite loops
                                try:
                                    item_name = self.safe_getattr(item.element_info, "name", "")
                                    if item_name and item.is_visible():
                                        self.log_action(f"  📌 Found menu item: '{item_name}'")
                                        
                                        # Interact with menu item
                                        if self.robust_click(item):
                                            self.log_action(f"  ✓ Clicked menu item: '{item_name}'")
                                            self.wait_for_ui_settle(1.0)
                                            
                                            # Check for any dialogs or windows that opened
                                            self.handle_new_windows()
                                            self.interaction_count += 1
                                        
                                except Exception:
                                    continue
                            
                            self.visited_elements.add(signature)
                            
                except Exception:
                    continue
                    
        except Exception as e:
            self.log_action(f"Error exploring opened menus: {e}")
    
    def explore_major_navigation_sections(self):
        """Systematically explore major navigation sections found during initial exploration"""
        
        if not self.navigation_elements:
            self.log_action("No major navigation elements found to explore")
            return
            
        self.log_action(f"🚀 Beginning systematic exploration of {len(self.navigation_elements)} major navigation sections")
        
        for nav_item in self.navigation_elements:
            if self.interaction_count >= self.max_interactions:
                break
                
            section = nav_item['section']
            if section in self.major_sections_visited:
                continue
                
            wrapper = nav_item['wrapper']
            name = nav_item['name']
            
            try:
                self.log_action(f"🎯 Exploring major section: '{name}' ({section})")
                
                # Ensure element is visible and clickable
                if not self.is_element_visible(wrapper):
                    if not self.scroll_element_into_view(wrapper):
                        self.log_action(f"Could not make navigation element '{name}' visible")
                        continue
                
                # Click the navigation element to enter the section
                if self.robust_click(wrapper):
                    self.wait_for_ui_settle(1.0)  # Allow section to load
                    
                    self.major_sections_visited.add(section)
                    self.interaction_count += 1
                    self.log_action(f"✅ Successfully navigated to '{name}' section")
                    
                    # Check for new windows after navigation
                    self.handle_new_windows()
                    
                else:
                    self.log_action(f"❌ Failed to click navigation element '{name}'")
                    continue
                
                # Now explore the content in this new section
                try:
                    # Get the current active window/content area
                    app_window = wrapper.top_level_parent()
                    if app_window:
                        # Do a limited depth exploration of the new section content
                        section_exploration = self.explore_element_recursive(
                            app_window, 
                            depth=0
                        )
                        self.log_action(f"Completed exploration of '{name}' section content")
                    
                except Exception as e:
                    self.log_action(f"Error exploring '{name}' section content: {e}")
                
            except Exception as e:
                self.log_action(f"Error navigating to '{name}' section: {e}")
        
        self.log_action(f"✅ Completed systematic navigation exploration. Visited {len(self.major_sections_visited)} sections")
    
    def extract_element_data(self, wrapper: UIAWrapper) -> Dict[str, Any]:
        """Extract comprehensive data from UI element"""
        try:
            info = wrapper.element_info
            
            # Get rectangle safely
            try:
                r = wrapper.rectangle()
                rect = {"left": int(r.left), "top": int(r.top), 
                       "right": int(r.right), "bottom": int(r.bottom)}
            except Exception:
                rect = None
            
            # Get runtime ID safely
            runtime_id = self.safe_getattr(info, "runtime_id", None)
            try:
                if runtime_id is not None:
                    runtime_id = list(runtime_id)
            except Exception:
                runtime_id = str(runtime_id) if runtime_id else None
            
            return {
                "control_type": self.safe_getattr(info, "control_type", None),
                "name": self.safe_getattr(info, "name", None),
                "automation_id": self.safe_getattr(info, "automation_id", None),
                "class_name": self.safe_getattr(info, "class_name", None),
                "process_id": self.safe_getattr(info, "process_id", None),
                "runtime_id": runtime_id,
                "framework_id": self.safe_getattr(info, "framework_id", None),
                "rectangle": rect,
                "is_enabled": self.get_property_safe(wrapper, "is_enabled"),
                "is_visible": self.get_property_safe(wrapper, "is_visible"),
                "handle": self.get_property_safe(wrapper, "handle"),
                "interactions_performed": [],
                "children_revealed": 0
            }
            
        except Exception as e:
            self.log_action(f"Data extraction error: {e}")
            return {"error": str(e)}
    
    def get_property_safe(self, wrapper: UIAWrapper, prop_name: str):
        """Safely get property from wrapper"""
        try:
            method = getattr(wrapper, prop_name)
            if callable(method):
                result = method()
                return result
            return method
        except Exception:
            return None
    
    def explore_element_recursive(self, wrapper: UIAWrapper, depth: int = 0, parent_signature: str = "") -> Dict[str, Any]:
        """Recursively explore UI element and its children"""
        
        # Check limits
        if depth > self.max_depth:
            return {"note": f"max depth {self.max_depth} reached"}
        
        if self.interaction_count >= self.max_interactions:
            return {"note": f"max interactions {self.max_interactions} reached"}
        
        # Get element signature to avoid cycles
        try:
            current_wrapper = wrapper.wrapper_object() if hasattr(wrapper, 'wrapper_object') else wrapper
        except Exception:
            current_wrapper = wrapper
        
        signature = self.get_element_signature(current_wrapper)
        
        if signature in self.visited_elements:
            return {"note": "already visited", "signature": signature}
        
        self.visited_elements.add(signature)
        
        # Extract element data
        element_data = self.extract_element_data(current_wrapper)
        element_data["depth"] = depth
        element_data["exploration_signature"] = signature
        
        control_type = element_data.get("control_type", "")
        name = element_data.get("name", "")
        
        self.log_action(f"Exploring {control_type} '{name}' at depth {depth}")
        
        # Identify major navigation elements for comprehensive exploration
        if control_type in ["Button", "TabItem", "MenuItem"]:
            self.identify_major_navigation(current_wrapper, name, depth)
        
        # Try interaction if element is interactive and safe
        interacted = False
        should_interact = (
            control_type in self.interactive_types and 
            self.is_safe_to_interact(current_wrapper) and 
            self.interaction_count < self.max_interactions
        )
        
        # For comprehensive exploration, also interact with buttons that seem navigation-related
        if (not should_interact and 
            control_type == "Button" and 
            self.interaction_count < self.max_interactions and 
            depth > 10):  # Only at deeper levels to avoid disrupting main UI
            
            button_name = name.lower() if name else ""
            nav_keywords = ['back', 'next', 'previous', 'forward', 'up', 'down', 'left', 'right']
            if any(keyword in button_name for keyword in nav_keywords):
                should_interact = True
                self.log_action(f"Attempting navigation button for comprehensive exploration")
        
        if should_interact:
            
            children_before = self.get_children_count(current_wrapper)
            
            if self.interact_with_element(current_wrapper):
                interacted = True
                element_data["interactions_performed"].append("expanded/activated")
                
                # Wait a bit longer for complex UI changes
                self.wait_for_ui_settle(self.delay * 2)
                
                children_after = self.get_children_count(current_wrapper)
                element_data["children_revealed"] = max(0, children_after - children_before)
        
        # Explore children - including scrollable content discovery
        children_data = []
        all_children = []
        
        try:
            # Get immediate children
            child_wrappers = current_wrapper.children()
            all_children.extend(child_wrappers)
            
            # If this is a scrollable container, discover additional content
            # But only for specific types and at reasonable depth
            if (control_type in ['List', 'Tree', 'DataGrid'] and 
                depth < self.max_depth - 10 and 
                len(child_wrappers) > 5):  # Only scroll if there are already several children
                scrolled_elements = self.explore_scrollable_container(current_wrapper)
                if scrolled_elements:
                    self.log_action(f"Found {len(scrolled_elements)} additional elements through scrolling")
                    # Add unique scrolled elements (avoid duplicates)
                    for scrolled_elem in scrolled_elements:
                        scrolled_sig = self.get_element_signature(scrolled_elem)
                        if scrolled_sig not in self.visited_elements:
                            all_children.append(scrolled_elem)
            
            # Explore all discovered children
            for i, child in enumerate(all_children):
                try:
                    # Add a small delay between child explorations
                    if i > 0:
                        time.sleep(0.1)
                    
                    # Skip if not visible and can't make visible
                    if not self.is_element_visible(child):
                        if not self.scroll_element_into_view(child):
                            # Skip invisible elements we can't make visible
                            continue
                    
                    child_data = self.explore_element_recursive(
                        child, 
                        depth + 1, 
                        signature
                    )
                    children_data.append(child_data)
                    
                    # Check limits frequently
                    if self.interaction_count >= self.max_interactions:
                        children_data.append({"note": "interaction limit reached during child exploration"})
                        break
                        
                except Exception as e:
                    children_data.append({
                        "error": f"child exploration failed: {str(e)}",
                        "child_index": i
                    })
                    
        except Exception as e:
            self.log_action(f"Children enumeration failed: {e}")
            element_data["children_error"] = str(e)
        
        element_data["children"] = children_data
        
        # Cleanup - try to collapse what we expanded
        if interacted and control_type in ["ComboBox", "DropDownButton", "TreeItem"]:
            try:
                if hasattr(current_wrapper, 'collapse') and callable(current_wrapper.collapse):
                    current_wrapper.collapse()
                    element_data["interactions_performed"].append("collapsed")
                    self.wait_for_ui_settle(0.3)
            except Exception:
                pass  # Cleanup failure is not critical
        
        return element_data
    
    def connect_to_app(self, identifier: str) -> tuple[Application, Any]:
        """Connect to application using various methods"""
        app = Application(backend="uia")
        
        try:
            # Try PID first
            if identifier.isdigit():
                pid = int(identifier)
                app.connect(process=pid)
                return app, app.top_window()
            
            # Try executable path
            try:
                app.connect(path=identifier)
                return app, app.top_window()
            except Exception:
                pass
            
            # Try title regex
            try:
                app.connect(title_re=identifier)
                return app, app.top_window()
            except Exception:
                pass
            
            # Try title substring
            desktop = Desktop(backend="uia")
            for window in desktop.windows():
                try:
                    title = self.safe_getattr(window.element_info, "name", "")
                    if identifier.lower() in title.lower():
                        pid = self.safe_getattr(window.element_info, "process_id", None)
                        if pid:
                            app.connect(process=pid)
                            return app, app.window(handle=window.handle)
                except Exception:
                    continue
            
            raise RuntimeError(f"Could not connect to application: {identifier}")
            
        except Exception as e:
            raise RuntimeError(f"Connection failed: {e}")
    
    def run_deep_exploration(self, identifier: str) -> Dict[str, Any]:
        """Run complete deep exploration of application"""
        
        start_time = time.time()
        self.log_action(f"Starting deep exploration of: {identifier}")
        
        try:
            # Connect to application
            app, top_window = self.connect_to_app(identifier)
            self.log_action(f"✓ Connected to application")
            
            # Get root element
            try:
                root = top_window.wrapper_object()
            except Exception:
                root = top_window
            
            self.log_action(f"Starting recursive exploration...")
            
            # Perform deep exploration
            exploration_result = self.explore_element_recursive(root, depth=0)
            
            # After initial exploration, systematically explore major navigation sections
            self.explore_major_navigation_sections()
            
            # Final check for any remaining new windows
            self.log_action("🔍 Final check for any new windows opened during exploration")
            self.handle_new_windows()
            
            # Calculate statistics
            end_time = time.time()
            duration = end_time - start_time
            
            # Compile final results
            results = {
                "identifier": identifier,
                "timestamp": time.strftime("%Y%m%d-%H%M%S"),
                "exploration_type": "deep_recursive",
                "configuration": {
                    "max_depth": self.max_depth,
                    "max_interactions": self.max_interactions,
                    "delay": self.delay,
                    "timeout": self.timeout
                },
                "statistics": {
                    "total_interactions": self.interaction_count,
                    "elements_visited": len(self.visited_elements),
                    "exploration_duration": round(duration, 2),
                    "elements_per_second": round(len(self.visited_elements) / duration, 2),
                    "interactions_per_minute": round(self.interaction_count * 60 / duration, 2)
                },
                "exploration_log": self.exploration_log[-50:],  # Last 50 log entries
                "root": exploration_result
            }
            
            self.log_action(f"✓ Exploration complete!")
            self.log_action(f"  - Duration: {duration:.2f} seconds")
            self.log_action(f"  - Elements visited: {len(self.visited_elements)}")
            self.log_action(f"  - Interactions performed: {self.interaction_count}")
            
            return results
            
        except Exception as e:
            self.log_action(f"Exploration failed: {e}")
            traceback.print_exc()
            
            return {
                "identifier": identifier,
                "timestamp": time.strftime("%Y%m%d-%H%M%S"),
                "exploration_type": "deep_recursive_failed",
                "error": str(e),
                "statistics": {
                    "total_interactions": self.interaction_count,
                    "elements_visited": len(self.visited_elements)
                },
                "exploration_log": self.exploration_log
            }

def main():
    if len(sys.argv) < 2:
        print("Usage: python deep_recursive_explorer.py <window-title|exe-name|pid>")
        print("Examples:")
        print("  python deep_recursive_explorer.py Word")
        print("  python deep_recursive_explorer.py notepad.exe")
        print("  python deep_recursive_explorer.py 1234")
        sys.exit(1)
    
    identifier = sys.argv[1]
    
    # Configuration - enhanced for comprehensive exploration
    explorer = DeepUIExplorer(
        max_depth=40,           # Deeper exploration for nested UIs
        max_interactions=5000,  # Much more interactions for thorough coverage
        delay=0.2,              # Faster exploration while maintaining stability
        timeout=120             # Longer timeout for complex apps with scrolling
    )
    
    print("🔍 Deep Recursive UI Explorer")
    print("=" * 50)
    print(f"Target: {identifier}")
    print(f"Max Depth: {explorer.max_depth}")
    print(f"Max Interactions: {explorer.max_interactions}")
    print("=" * 50)
    
    # Run exploration
    results = explorer.run_deep_exploration(identifier)
    
    # Save results
    timestamp = results.get("timestamp", time.strftime("%Y%m%d-%H%M%S"))
    
    # Create output directory if it doesn't exist - use absolute path resolution
    script_dir = Path(__file__).parent
    output_dir = script_dir.parent / "json_explorations"
    output_dir.mkdir(exist_ok=True)
    
    output_file = output_dir / f"deep_exploration_{identifier.replace(' ', '_')}_{timestamp}.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Results saved to: {output_file}")
    
    # Print summary
    stats = results.get("statistics", {})
    print(f"\nExploration Summary:")
    print(f"  Duration: {stats.get('exploration_duration', 0):.2f} seconds")
    print(f"  Elements visited: {stats.get('elements_visited', 0)}")
    print(f"  Interactions: {stats.get('total_interactions', 0)}")
    print(f"  Speed: {stats.get('elements_per_second', 0):.1f} elements/sec")

if __name__ == "__main__":
    main()