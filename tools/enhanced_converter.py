#!/usr/bin/env python3
"""
Enhanced Test Automation Page Object Model Generator

Converts Inspector JSON output into:
1. Structured XML with hierarchical element organization
2. Page Object Model classes for different test frameworks
3. Element locator strategy recommendations
4. Test data and action templates

Usage:
    python enhanced_converter.py input.json --format xml|pom|both
"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Set, Optional
import argparse
from datetime import datetime
import re

class EnhancedTestAutomationBuilder:
    def __init__(self):
        self.element_counter = 0
        self.button_registry = {}
        self.class_hierarchy = []
        self.page_sections = {}  # Organize by logical page sections
        self.interactive_elements = []  # Elements that can be interacted with
        
    def clean_name(self, name: str) -> str:
        """Clean element name for XML and code compatibility"""
        if not name:
            return "unnamed"
        # Replace problematic characters
        cleaned = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        cleaned = re.sub(r'_+', '_', cleaned)  # Remove multiple underscores
        cleaned = cleaned.strip('_').lower()
        return cleaned if cleaned else "unnamed"
    
    def to_camel_case(self, name: str) -> str:
        """Convert to camelCase for method names"""
        cleaned = self.clean_name(name)
        parts = cleaned.split('_')
        return parts[0] + ''.join(word.capitalize() for word in parts[1:])
    
    def to_pascal_case(self, name: str) -> str:
        """Convert to PascalCase for class names"""
        cleaned = self.clean_name(name)
        return ''.join(word.capitalize() for word in cleaned.split('_'))
    
    def determine_section(self, element_data: Dict[str, Any], class_path: str) -> str:
        """Determine which logical section this element belongs to"""
        automation_id = element_data.get("automation_id", "") or ""
        name = element_data.get("name", "") or ""
        control_type = element_data.get("control_type", "") or ""
        
        # Define section mapping based on automation IDs and names
        if any(x in automation_id.lower() for x in ["nav", "menu", "toggle"]):
            return "navigation"
        elif any(x in automation_id.lower() for x in ["memory", "mem"]):
            return "memory_operations"
        elif any(x in automation_id.lower() for x in ["num", "digit", "button"]):
            return "number_pad"
        elif any(x in automation_id.lower() for x in ["plus", "minus", "multiply", "divide", "equal"]):
            return "operators"
        elif any(x in automation_id.lower() for x in ["clear", "backspace", "percent"]):
            return "display_controls"
        elif any(x in automation_id.lower() for x in ["history", "keep"]):
            return "utility_controls"
        elif "expression" in automation_id.lower() or "result" in automation_id.lower():
            return "display_area"
        elif control_type in ["Window", "TitleBar"]:
            return "window_controls"
        else:
            # Use class path to determine section
            path_parts = class_path.lower().split('.')
            if "memory" in path_parts:
                return "memory_operations"
            elif any(x in path_parts for x in ["number", "pad"]):
                return "number_pad"
            elif any(x in path_parts for x in ["operator", "function"]):
                return "operators"
            else:
                return "general_controls"
    
    def generate_locator_strategies(self, element_data: Dict[str, Any]) -> Dict[str, str]:
        """Generate multiple locator strategies with priority"""
        strategies = {}
        
        automation_id = element_data.get("automation_id", "")
        name = element_data.get("name", "")
        class_name = element_data.get("class_name", "")
        control_type = element_data.get("control_type", "")
        
        # Priority 1: Automation ID (most stable)
        if automation_id:
            strategies['automation_id'] = {
                'xpath': f'//*[@AutomationId="{automation_id}"]',
                'css': f'[automation-id="{automation_id}"]',
                'priority': 1,
                'reliability': 'high'
            }
        
        # Priority 2: Unique name
        if name:
            strategies['name'] = {
                'xpath': f'//*[@Name="{name}"]',
                'css': f'[name="{name}"]', 
                'priority': 2,
                'reliability': 'medium'
            }
        
        # Priority 3: Combined selectors
        if automation_id and name:
            strategies['combined'] = {
                'xpath': f'//*[@AutomationId="{automation_id}" and @Name="{name}"]',
                'css': f'[automation-id="{automation_id}"][name="{name}"]',
                'priority': 1,
                'reliability': 'very_high'
            }
        
        # Priority 4: Class-based (least reliable)
        if class_name:
            strategies['class'] = {
                'xpath': f'//*[@ClassName="{class_name}"]',
                'css': f'.{class_name}',
                'priority': 4,
                'reliability': 'low'
            }
        
        # Priority 5: Control type (for generic interactions)
        strategies['control_type'] = {
            'xpath': f'//*[@ControlType="{control_type}"]',
            'css': f'[control-type="{control_type}"]',
            'priority': 5,
            'reliability': 'very_low'
        }
        
        return strategies
    
    def is_interactive_element(self, element_data: Dict[str, Any]) -> bool:
        """Determine if element is interactive for test automation"""
        control_type = element_data.get("control_type", "")
        is_enabled = element_data.get("is_enabled", False)
        is_visible = element_data.get("is_visible", False)
        
        interactive_types = {
            "Button", "MenuItem", "ComboBox", "Edit", "CheckBox", 
            "RadioButton", "TabItem", "TreeItem", "ListItem"
        }
        
        return (control_type in interactive_types and 
                is_enabled and is_visible)
    
    def generate_test_actions(self, element_data: Dict[str, Any]) -> List[str]:
        """Generate appropriate test actions for element"""
        control_type = element_data.get("control_type", "")
        name = element_data.get("name", "")
        
        actions = []
        
        if control_type == "Button":
            actions.extend(["click", "verify_enabled", "verify_text"])
            if "toggle" in name.lower():
                actions.append("toggle_state")
        elif control_type == "Edit":
            actions.extend(["clear", "type_text", "get_text", "verify_placeholder"])
        elif control_type == "ComboBox":
            actions.extend(["expand", "select_option", "get_selected", "get_all_options"])
        elif control_type in ["CheckBox", "RadioButton"]:
            actions.extend(["check", "uncheck", "is_checked", "verify_state"])
        elif control_type == "TabItem":
            actions.extend(["select", "verify_selected", "get_tab_text"])
        elif control_type == "Text":
            actions.extend(["get_text", "verify_text", "verify_visible"])
        
        return actions
    
    def build_enhanced_xml(self, json_data: Dict[str, Any]) -> ET.Element:
        """Build enhanced XML with section organization"""
        # Reset state
        self.element_counter = 0
        self.button_registry = {}
        self.class_hierarchy = []
        self.page_sections = {}
        self.interactive_elements = []
        
        # Create root XML
        root_xml = ET.Element("test_automation_model")
        root_xml.set("version", "2.0")
        root_xml.set("generator", "Enhanced Inspector JSON to Test Model Converter")
        root_xml.set("generated_at", datetime.now().isoformat())
        
        # Add metadata
        self._add_metadata_section(root_xml, json_data)
        
        # Process UI hierarchy and organize by sections
        ui_hierarchy = ET.SubElement(root_xml, "ui_hierarchy")
        root_element = json_data.get("root")
        if root_element:
            self._process_element_enhanced(root_element, ui_hierarchy, 0)
        
        # Add organized sections
        self._add_page_sections(root_xml)
        
        # Add interactive elements summary
        self._add_interactive_elements_summary(root_xml)
        
        # Add locator recommendations
        self._add_locator_recommendations(root_xml)
        
        return root_xml
    
    def _add_metadata_section(self, root_xml: ET.Element, json_data: Dict[str, Any]) -> None:
        """Add comprehensive metadata section"""
        metadata = ET.SubElement(root_xml, "metadata")
        
        # Basic info
        basic_info = ET.SubElement(metadata, "basic_info")
        basic_info.set("application", json_data.get("identifier", "unknown"))
        basic_info.set("timestamp", json_data.get("timestamp", ""))
        basic_info.set("exploration_mode", json_data.get("mode", ""))
        
        # Statistics
        stats = json_data.get("statistics", {})
        if stats:
            stats_elem = ET.SubElement(metadata, "exploration_stats")
            for key, value in stats.items():
                stats_elem.set(key, str(value))
        
        # Element type distribution
        type_counts = self._count_element_types(json_data.get("root", {}))
        if type_counts:
            distribution = ET.SubElement(metadata, "element_distribution")
            for element_type, count in sorted(type_counts.items()):
                type_elem = ET.SubElement(distribution, "element_type")
                type_elem.set("name", element_type)
                type_elem.set("count", str(count))
                type_elem.set("percentage", f"{(count/sum(type_counts.values()))*100:.1f}%")
    
    def _process_element_enhanced(self, element_data: Dict[str, Any], parent_xml: ET.Element, depth: int) -> None:
        """Process element with enhanced metadata and organization"""
        
        control_type = element_data.get("control_type", "Unknown") or "Unknown"
        name = element_data.get("name", "") or ""
        automation_id = element_data.get("automation_id", "") or ""
        
        # Update class hierarchy
        is_container = control_type in ["Group", "Pane", "Window", "Custom", "MenuBar"]
        if is_container and (name or automation_id):
            container_name = self.clean_name(name or automation_id)
            self.class_hierarchy.append(container_name)
        
        # Create XML element
        xml_element = ET.SubElement(parent_xml, "ui_element")
        xml_element.set("id", str(self.element_counter))
        xml_element.set("type", control_type)
        xml_element.set("depth", str(depth))
        
        class_path = ".".join(self.class_hierarchy)
        xml_element.set("class_path", class_path)
        
        # Determine section
        section = self.determine_section(element_data, class_path)
        xml_element.set("section", section)
        
        self.element_counter += 1
        
        # Basic identification
        if name:
            xml_element.set("name", str(name))
            xml_element.set("clean_name", self.clean_name(name))
            xml_element.set("camel_case", self.to_camel_case(name))
            xml_element.set("pascal_case", self.to_pascal_case(name))
        
        if automation_id:
            xml_element.set("automation_id", str(automation_id))
        
        # Enhanced properties
        props_elem = ET.SubElement(xml_element, "properties")
        for key, value in element_data.items():
            if key not in ["children", "actions_performed", "ui_change_detected"] and value is not None:
                if isinstance(value, dict):
                    prop_elem = ET.SubElement(props_elem, key)
                    for sub_key, sub_value in value.items():
                        if sub_value is not None:
                            prop_elem.set(sub_key, str(sub_value))
                else:
                    props_elem.set(key, str(value))
        
        # Interaction capability
        is_interactive = self.is_interactive_element(element_data)
        xml_element.set("interactive", str(is_interactive))
        
        if is_interactive:
            self.interactive_elements.append({
                'element_data': element_data,
                'section': section,
                'class_path': class_path,
                'xml_id': self.element_counter - 1
            })
            
            # Add test actions
            actions = self.generate_test_actions(element_data)
            if actions:
                actions_elem = ET.SubElement(xml_element, "test_actions")
                for action in actions:
                    action_elem = ET.SubElement(actions_elem, "action")
                    action_elem.set("method", action)
        
        # Locator strategies
        locators = self.generate_locator_strategies(element_data)
        if locators:
            locators_elem = ET.SubElement(xml_element, "locators")
            for strategy_name, strategy_info in locators.items():
                locator_elem = ET.SubElement(locators_elem, "locator")
                locator_elem.set("strategy", strategy_name)
                locator_elem.set("xpath", strategy_info["xpath"])
                locator_elem.set("css", strategy_info["css"])
                locator_elem.set("priority", str(strategy_info["priority"]))
                locator_elem.set("reliability", strategy_info["reliability"])
        
        # Organize by sections
        if section not in self.page_sections:
            self.page_sections[section] = []
        self.page_sections[section].append(xml_element)
        
        # Process children
        children = element_data.get("children", [])
        if children:
            children_elem = ET.SubElement(xml_element, "children")
            for child in children:
                if isinstance(child, dict) and "control_type" in child:
                    self._process_element_enhanced(child, children_elem, depth + 1)
        
        # Remove from class hierarchy after processing
        if is_container and self.class_hierarchy:
            self.class_hierarchy.pop()
    
    def _add_page_sections(self, root_xml: ET.Element) -> None:
        """Add organized page sections for easier navigation"""
        sections_elem = ET.SubElement(root_xml, "page_sections")
        
        for section_name, elements in self.page_sections.items():
            section_elem = ET.SubElement(sections_elem, "section")
            section_elem.set("name", section_name)
            section_elem.set("element_count", str(len(elements)))
            
            # Reference elements by ID
            for element in elements:
                ref_elem = ET.SubElement(section_elem, "element_ref")
                ref_elem.set("id", element.get("id"))
                ref_elem.set("type", element.get("type"))
                ref_elem.set("name", element.get("name", ""))
    
    def _add_interactive_elements_summary(self, root_xml: ET.Element) -> None:
        """Add summary of interactive elements for test planning"""
        interactive_elem = ET.SubElement(root_xml, "interactive_elements")
        interactive_elem.set("total_count", str(len(self.interactive_elements)))
        
        # Group by section
        section_groups = {}
        for elem_info in self.interactive_elements:
            section = elem_info['section']
            if section not in section_groups:
                section_groups[section] = []
            section_groups[section].append(elem_info)
        
        for section, elements in section_groups.items():
            section_elem = ET.SubElement(interactive_elem, "section")
            section_elem.set("name", section)
            section_elem.set("count", str(len(elements)))
            
            for elem_info in elements:
                elem_data = elem_info['element_data']
                elem_ref = ET.SubElement(section_elem, "interactive_element")
                elem_ref.set("xml_id", str(elem_info['xml_id']))
                elem_ref.set("type", elem_data.get("control_type", ""))
                elem_ref.set("name", elem_data.get("name", ""))
                elem_ref.set("automation_id", elem_data.get("automation_id", ""))
    
    def _add_locator_recommendations(self, root_xml: ET.Element) -> None:
        """Add locator strategy recommendations"""
        recommendations_elem = ET.SubElement(root_xml, "locator_recommendations")
        
        # Best practices
        best_practices = ET.SubElement(recommendations_elem, "best_practices")
        practices = [
            "Prefer AutomationId over Name for stability",
            "Use combined selectors (AutomationId + Name) for maximum reliability",
            "Avoid ClassName-only selectors as they can be fragile",
            "Consider xpath with contains() for partial text matches",
            "Implement wait strategies for dynamic content"
        ]
        
        for i, practice in enumerate(practices, 1):
            practice_elem = ET.SubElement(best_practices, "practice")
            practice_elem.set("priority", str(i))
            practice_elem.text = practice
    
    def _count_element_types(self, element: Dict[str, Any]) -> Dict[str, int]:
        """Count occurrences of each element type"""
        counts = {}
        
        def count_recursive(elem):
            if isinstance(elem, dict):
                control_type = elem.get("control_type")
                if control_type:
                    counts[control_type] = counts.get(control_type, 0) + 1
                for child in elem.get("children", []):
                    count_recursive(child)
        
        count_recursive(element)
        return counts

def main():
    parser = argparse.ArgumentParser(description="Enhanced Inspector JSON to Test Automation Model Converter")
    parser.add_argument("input_json", help="Path to Inspector JSON file")
    parser.add_argument("-o", "--output", help="Output file (default: input_name_enhanced.xml)")
    parser.add_argument("--format", choices=["xml", "pom", "both"], default="xml", 
                        help="Output format (default: xml)")
    parser.add_argument("--pretty", action="store_true", help="Pretty print XML output")
    
    args = parser.parse_args()
    
    # Load JSON data
    input_path = Path(args.input_json)
    if not input_path.exists():
        print(f"❌ Error: Input file {input_path} not found")
        return 1
    
    with open(input_path, 'r', encoding='utf-8') as f:
        json_data = json.load(f)
    
    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        # Create xml_models directory if it doesn't exist - use absolute path resolution
        script_dir = Path(__file__).parent
        xml_models_dir = script_dir.parent / "xml_models"
        xml_models_dir.mkdir(exist_ok=True)
        
        output_path = xml_models_dir / f"{input_path.stem}_enhanced.xml"
    
    # Convert to enhanced XML
    builder = EnhancedTestAutomationBuilder()
    root_xml = builder.build_enhanced_xml(json_data)
    
    # Write XML file
    if args.pretty:
        from xml.dom import minidom
        rough_string = ET.tostring(root_xml, 'utf-8')
        reparsed = minidom.parseString(rough_string)
        pretty_xml = reparsed.toprettyxml(indent="  ")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(pretty_xml)
    else:
        tree = ET.ElementTree(root_xml)
        tree.write(output_path, encoding='utf-8', xml_declaration=True)
    
    print(f"[+] Enhanced model generated: {output_path}")
    print(f"[*] Processed {builder.element_counter} UI elements")
    print(f"[*] Found {len(builder.interactive_elements)} interactive elements")
    print(f"[*] Organized into {len(builder.page_sections)} logical sections:")
    
    for section, elements in builder.page_sections.items():
        interactive_count = len([e for e in elements if e.get("interactive") == "True"])
        print(f"   - {section}: {len(elements)} elements ({interactive_count} interactive)")
    
    return 0

if __name__ == "__main__":
    exit(main())