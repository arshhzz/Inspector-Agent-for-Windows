#!/usr/bin/env python3
"""
Page Object Model Generator

Generates Page Object Model classes from enhanced XML for different test frameworks:
- Selenium WebDriver
- Playwright  
- PyWinAuto
- Custom frameworks

Usage:
    python pom_generator.py enhanced.xml --framework selenium|playwright|pywinauto
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Optional
import argparse
from datetime import datetime

class PageObjectModelGenerator:
    def __init__(self, framework: str = "selenium"):
        self.framework = framework
        self.class_templates = {
            'selenium': self._selenium_template(),
            'playwright': self._playwright_template(),
            'pywinauto': self._pywinauto_template()
        }
    
    def _selenium_template(self) -> Dict[str, str]:
        return {
            'imports': '''from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException
''',
            'class_header': '''class {class_name}:
    """Page Object Model for {app_name} - {section_name} section"""
    
    def __init__(self, driver: webdriver.WebDriver, timeout: int = 10):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)
        self.timeout = timeout
''',
            'locator_property': '''    @property
    def {element_name}(self):
        """Locator for {original_name}"""
        return (By.XPATH, "{xpath}")
''',
            'action_method': '''    def {method_name}(self{params}):
        """Actions for {element_name}: {original_name}"""
        element = self.wait.until(EC.element_to_be_clickable(self.{element_name}))
        {action_code}
        return element
''',
            'verification_method': '''    def verify_{element_name}_visible(self):
        """Verify {original_name} is visible"""
        try:
            element = self.wait.until(EC.visibility_of_element_located(self.{element_name}))
            return True
        except TimeoutException:
            return False
'''
        }
    
    def _playwright_template(self) -> Dict[str, str]:
        return {
            'imports': '''from playwright.sync_api import Page, expect, Locator
from typing import Optional
''',
            'class_header': '''class {class_name}:
    """Page Object Model for {app_name} - {section_name} section"""
    
    def __init__(self, page: Page):
        self.page = page
''',
            'locator_property': '''    @property
    def {element_name}(self) -> Locator:
        """Locator for {original_name}"""
        return self.page.locator("{xpath}")
''',
            'action_method': '''    def {method_name}(self{params}):
        """Actions for {element_name}: {original_name}"""
        {action_code}
        return self.{element_name}
''',
            'verification_method': '''    def verify_{element_name}_visible(self) -> bool:
        """Verify {original_name} is visible"""
        try:
            expect(self.{element_name}).to_be_visible()
            return True
        except Exception:
            return False
'''
        }
    
    def _pywinauto_template(self) -> Dict[str, str]:
        return {
            'imports': '''from pywinauto import Application, Desktop
from pywinauto.controls.uiawrapper import UIAWrapper
from typing import Optional, Union
import time
''',
            'class_header': '''class {class_name}:
    """Page Object Model for {app_name} - {section_name} section"""
    
    def __init__(self, app: Application):
        self.app = app
        self.main_window = app.top_window()
''',
            'locator_property': '''    @property
    def {element_name}(self) -> UIAWrapper:
        """Locator for {original_name}"""
        return self.main_window.child_window(auto_id="{automation_id}")
''',
            'action_method': '''    def {method_name}(self{params}) -> UIAWrapper:
        """Actions for {element_name}: {original_name}"""
        element = self.{element_name}
        {action_code}
        return element
''',
            'verification_method': '''    def verify_{element_name}_visible(self) -> bool:
        """Verify {original_name} is visible"""
        try:
            element = self.{element_name}
            return element.is_visible() and element.is_enabled()
        except Exception:
            return False
'''
        }
    
    def generate_page_objects(self, xml_file: Path, output_dir: Path) -> List[Path]:
        """Generate Page Object classes from enhanced XML"""
        
        # Parse XML
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        # Extract metadata
        metadata = root.find('metadata')
        app_name = metadata.find('basic_info').get('application', 'Unknown')
        
        # Get interactive elements by section
        interactive_sections = self._extract_interactive_sections(root)
        
        # Generate files
        generated_files = []
        output_dir.mkdir(exist_ok=True)
        
        for section_name, elements in interactive_sections.items():
            if not elements:  # Skip empty sections
                continue
                
            class_name = self._to_class_name(f"{app_name}_{section_name}_page")
            file_path = output_dir / f"{class_name.lower()}.py"
            
            class_content = self._generate_class_content(
                class_name, app_name, section_name, elements
            )
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(class_content)
            
            generated_files.append(file_path)
        
        # Generate main page class that combines all sections
        main_class_path = self._generate_main_page_class(
            app_name, interactive_sections, output_dir
        )
        if main_class_path:
            generated_files.append(main_class_path)
        
        return generated_files
    
    def _extract_interactive_sections(self, root: ET.Element) -> Dict[str, List[Dict]]:
        """Extract interactive elements organized by section"""
        sections = {}
        
        # Get interactive elements section
        interactive_elem = root.find('interactive_elements')
        if interactive_elem is None:
            return sections
        
        # Get UI hierarchy for detailed element info
        ui_hierarchy = root.find('ui_hierarchy')
        element_lookup = self._build_element_lookup(ui_hierarchy)
        
        # Process each section
        for section in interactive_elem.findall('section'):
            section_name = section.get('name')
            elements = []
            
            for elem_ref in section.findall('interactive_element'):
                xml_id = elem_ref.get('xml_id')
                element_details = element_lookup.get(xml_id)
                
                if element_details:
                    elements.append({
                        'xml_id': xml_id,
                        'element_data': element_details,
                        'type': elem_ref.get('type'),
                        'name': elem_ref.get('name'),
                        'automation_id': elem_ref.get('automation_id')
                    })
            
            sections[section_name] = elements
        
        return sections
    
    def _build_element_lookup(self, ui_hierarchy: ET.Element) -> Dict[str, ET.Element]:
        """Build lookup table for elements by ID"""
        lookup = {}
        
        def traverse(element):
            xml_id = element.get('id')
            if xml_id:
                lookup[xml_id] = element
            
            children_elem = element.find('children')
            if children_elem is not None:
                for child in children_elem.findall('ui_element'):
                    traverse(child)
        
        for elem in ui_hierarchy.findall('ui_element'):
            traverse(elem)
        
        return lookup
    
    def _generate_class_content(self, class_name: str, app_name: str, 
                               section_name: str, elements: List[Dict]) -> str:
        """Generate complete class content"""
        
        template = self.class_templates[self.framework]
        
        content = []
        
        # Add header comment
        content.append(f'"""')
        content.append(f'Generated Page Object Model for {app_name} - {section_name}')
        content.append(f'Framework: {self.framework}')
        content.append(f'Generated at: {datetime.now().isoformat()}')
        content.append(f'"""')
        content.append('')
        
        # Add imports
        content.append(template['imports'])
        content.append('')
        
        # Add class definition
        class_header = template['class_header'].format(
            class_name=class_name,
            app_name=app_name,
            section_name=section_name
        )
        content.append(class_header)
        content.append('')
        
        # Add locator properties
        content.append('    # Element Locators')
        for element in elements:
            element_data = element['element_data']
            locators = element_data.find('locators')
            
            if locators is not None:
                # Get best locator (highest reliability)
                best_locator = self._get_best_locator(locators)
                
                if best_locator:
                    clean_name = self._to_property_name(element['name'])
                    locator_prop = template['locator_property'].format(
                        element_name=clean_name,
                        original_name=element['name'],
                        xpath=best_locator['xpath'],
                        automation_id=element['automation_id']
                    )
                    content.append(locator_prop)
        
        content.append('')
        
        # Add action methods
        content.append('    # Action Methods')
        for element in elements:
            element_data = element['element_data']
            test_actions = element_data.find('test_actions')
            
            if test_actions is not None:
                clean_name = self._to_property_name(element['name'])
                
                for action in test_actions.findall('action'):
                    method_name = action.get('method')
                    action_code = self._generate_action_code(method_name, clean_name)
                    params = self._get_method_params(method_name)
                    
                    action_method = template['action_method'].format(
                        method_name=f"{method_name}_{clean_name}",
                        element_name=clean_name,
                        original_name=element['name'],
                        params=params,
                        action_code=action_code
                    )
                    content.append(action_method)
        
        content.append('')
        
        # Add verification methods
        content.append('    # Verification Methods')
        for element in elements:
            clean_name = self._to_property_name(element['name'])
            verification_method = template['verification_method'].format(
                element_name=clean_name,
                original_name=element['name']
            )
            content.append(verification_method)
        
        return '\\n'.join(content)
    
    def _get_best_locator(self, locators_elem: ET.Element) -> Optional[Dict[str, str]]:
        """Get the most reliable locator"""
        best_locator = None
        best_reliability = 0
        
        reliability_scores = {
            'very_high': 5,
            'high': 4,
            'medium': 3,
            'low': 2,
            'very_low': 1
        }
        
        for locator in locators_elem.findall('locator'):
            reliability = locator.get('reliability', 'low')
            score = reliability_scores.get(reliability, 1)
            
            if score > best_reliability:
                best_reliability = score
                best_locator = {
                    'xpath': locator.get('xpath'),
                    'css': locator.get('css'),
                    'strategy': locator.get('strategy'),
                    'reliability': reliability
                }
        
        return best_locator
    
    def _generate_action_code(self, action_type: str, element_name: str) -> str:
        """Generate framework-specific action code"""
        
        if self.framework == 'selenium':
            action_map = {
                'click': 'element.click()',
                'clear': 'element.clear()',
                'type_text': 'element.send_keys(text)',
                'get_text': 'return element.text',
                'verify_enabled': 'return element.is_enabled()',
                'verify_text': 'return element.text == expected_text'
            }
        elif self.framework == 'playwright':
            action_map = {
                'click': 'self.{}.click()'.format(element_name),
                'clear': 'self.{}.clear()'.format(element_name),
                'type_text': 'self.{}.fill(text)'.format(element_name),
                'get_text': 'return self.{}.text_content()'.format(element_name),
                'verify_enabled': 'return self.{}.is_enabled()'.format(element_name),
                'verify_text': 'expect(self.{}).to_have_text(expected_text)'.format(element_name)
            }
        elif self.framework == 'pywinauto':
            action_map = {
                'click': 'element.click()',
                'clear': 'element.set_text("")',
                'type_text': 'element.type_keys(text)',
                'get_text': 'return element.window_text()',
                'verify_enabled': 'return element.is_enabled()',
                'verify_text': 'return element.window_text() == expected_text'
            }
        else:
            action_map = {action_type: f'# TODO: Implement {action_type} action'}
        
        return action_map.get(action_type, f'# TODO: Implement {action_type} action')
    
    def _get_method_params(self, action_type: str) -> str:
        """Get method parameters for different action types"""
        param_map = {
            'type_text': ', text: str',
            'verify_text': ', expected_text: str',
            'select_option': ', option: str',
            'check': '', 
            'uncheck': '',
            'click': '',
            'clear': '',
            'get_text': '',
            'verify_enabled': ''
        }
        
        return param_map.get(action_type, '')
    
    def _generate_main_page_class(self, app_name: str, sections: Dict[str, List], 
                                 output_dir: Path) -> Optional[Path]:
        """Generate main page class that combines all sections"""
        
        if not sections:
            return None
        
        main_class_name = f"{self._to_class_name(app_name)}MainPage"
        file_path = output_dir / f"{main_class_name.lower()}.py"
        
        content = []
        
        # Header and imports
        content.append(f'"""')
        content.append(f'Main Page Object for {app_name} Application')
        content.append(f'Combines all page sections for easy access')
        content.append(f'Framework: {self.framework}')
        content.append(f'Generated at: {datetime.now().isoformat()}')
        content.append(f'"""')
        content.append('')
        
        # Import section classes
        for section_name in sections.keys():
            class_name = self._to_class_name(f"{app_name}_{section_name}_page")
            content.append(f'from .{class_name.lower()} import {class_name}')
        
        content.append('')
        
        # Framework-specific imports
        if self.framework == 'selenium':
            content.append('from selenium import webdriver')
        elif self.framework == 'playwright':
            content.append('from playwright.sync_api import Page')
        elif self.framework == 'pywinauto':
            content.append('from pywinauto import Application')
        
        content.append('')
        content.append('')
        
        # Main class definition
        if self.framework == 'selenium':
            init_param = 'driver: webdriver.WebDriver'
            init_code = 'self.driver = driver'
        elif self.framework == 'playwright':
            init_param = 'page: Page'
            init_code = 'self.page = page'
        elif self.framework == 'pywinauto':
            init_param = 'app: Application'
            init_code = 'self.app = app'
        
        content.append(f'class {main_class_name}:')
        content.append(f'    """Main Page Object for {app_name} - Access all sections"""')
        content.append('')
        content.append(f'    def __init__(self, {init_param}):')
        content.append(f'        {init_code}')
        content.append('')
        
        # Initialize section properties
        for section_name in sections.keys():
            class_name = self._to_class_name(f"{app_name}_{section_name}_page")
            prop_name = self._to_property_name(section_name)
            
            if self.framework == 'selenium':
                init_line = f'self.{prop_name} = {class_name}(driver)'
            elif self.framework == 'playwright':
                init_line = f'self.{prop_name} = {class_name}(page)'
            elif self.framework == 'pywinauto':
                init_line = f'self.{prop_name} = {class_name}(app)'
            
            content.append(f'        {init_line}')
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write('\\n'.join(content))
        
        return file_path
    
    def _to_class_name(self, name: str) -> str:
        """Convert to PascalCase class name"""
        cleaned = ''.join(c if c.isalnum() else '_' for c in name)
        return ''.join(word.capitalize() for word in cleaned.split('_') if word)
    
    def _to_property_name(self, name: str) -> str:
        """Convert to snake_case property name"""
        cleaned = ''.join(c if c.isalnum() else '_' for c in name)
        cleaned = '_'.join(word.lower() for word in cleaned.split('_') if word)
        return cleaned

def main():
    parser = argparse.ArgumentParser(description="Generate Page Object Model classes from enhanced XML")
    parser.add_argument("xml_file", help="Path to enhanced XML file")
    parser.add_argument("--framework", choices=["selenium", "playwright", "pywinauto"], 
                        default="selenium", help="Target test framework")
    parser.add_argument("--output-dir", help="Output directory for generated files")
    
    args = parser.parse_args()
    
    xml_file = Path(args.xml_file)
    if not xml_file.exists():
        print(f"❌ Error: XML file {xml_file} not found")
        return 1
    
    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        # Create page_objects directory if it doesn't exist - use absolute path resolution
        script_dir = Path(__file__).parent
        page_objects_base = script_dir.parent / "page_objects"
        page_objects_base.mkdir(exist_ok=True)
        
        output_dir = page_objects_base / f"{args.framework}_{xml_file.stem.replace('_enhanced', '')}"
    
    # Generate Page Objects
    generator = PageObjectModelGenerator(args.framework)
    generated_files = generator.generate_page_objects(xml_file, output_dir)
    
    print(f"[+] Generated {len(generated_files)} Page Object classes for {args.framework}")
    print(f"[*] Output directory: {output_dir}")
    print("[*] Generated files:")
    
    for file_path in generated_files:
        print(f"   - {file_path.name}")
    
    return 0

if __name__ == "__main__":
    exit(main())