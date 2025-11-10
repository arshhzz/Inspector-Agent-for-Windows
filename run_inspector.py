#!/usr/bin/env python3
"""
Inspector Main Runner

Convenient wrapper script to run Inspector tools with proper paths.
This script handles all the folder organization automatically.

Usage Examples:
    # Deep exploration of an application
    python run_inspector.py explore "Word"
    python run_inspector.py explore "Calculator"
    python run_inspector.py explore 1234

    # Convert JSON to XML
    python run_inspector.py convert json_explorations/deep_exploration_Word_20251110-114646.json

    # Generate Page Objects (Selenium)
    python run_inspector.py pom xml_models/deep_exploration_Word_20251110-114646_enhanced.xml
    
    # Generate Page Objects (Playwright)
    python run_inspector.py pom xml_models/deep_exploration_Word_20251110-114646_enhanced.xml --framework playwright

    # Basic UI inspection (legacy agent)
    python run_inspector.py inspect "Notepad"
"""

import sys
import subprocess
import argparse
from pathlib import Path

def run_exploration(target):
    """Run deep recursive exploration"""
    cmd = [sys.executable, "tools/deep_recursive_explorer.py", target]
    return subprocess.run(cmd, cwd=Path.cwd())

def run_conversion(json_file):
    """Convert JSON to XML"""
    json_path = Path(json_file)
    
    # If relative path provided, assume it's in json_explorations
    if not json_path.is_absolute() and not json_path.exists():
        json_path = Path("json_explorations") / json_file
    
    if not json_path.exists():
        print(f"❌ Error: JSON file not found: {json_path}")
        return 1
    
    cmd = [sys.executable, "tools/enhanced_converter.py", str(json_path)]
    return subprocess.run(cmd, cwd=Path.cwd())

def run_pom_generation(xml_file, framework="selenium"):
    """Generate Page Object Models"""
    xml_path = Path(xml_file)
    
    # If relative path provided, assume it's in xml_models
    if not xml_path.is_absolute() and not xml_path.exists():
        xml_path = Path("xml_models") / xml_file
    
    if not xml_path.exists():
        print(f"❌ Error: XML file not found: {xml_path}")
        return 1
    
    cmd = [sys.executable, "tools/pom_generator.py", str(xml_path), "--framework", framework]
    return subprocess.run(cmd, cwd=Path.cwd())

def run_basic_inspect(target):
    """Run basic UI inspection (legacy)"""
    cmd = [sys.executable, "tools/agent.py", target]
    return subprocess.run(cmd, cwd=Path.cwd())

def show_folder_structure():
    """Display current folder structure"""
    print("\n📁 Inspector Project Structure:")
    print("=" * 50)
    
    folders = {
        "json_explorations": "UI exploration JSON results",
        "xml_models": "Generated XML test automation models", 
        "page_objects": "Generated Page Object Model classes",
        "tools": "Inspector automation tools"
    }
    
    for folder, description in folders.items():
        folder_path = Path(folder)
        if folder_path.exists():
            file_count = len(list(folder_path.rglob("*.*")))
            print(f"  📂 {folder}/ - {description} ({file_count} files)")
        else:
            print(f"  📂 {folder}/ - {description} (not created)")
    
    print("\n📋 Recent Files:")
    print("-" * 30)
    
    # Show recent JSON explorations
    json_dir = Path("json_explorations")
    if json_dir.exists():
        json_files = sorted(json_dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:3]
        if json_files:
            print("  Latest JSON Explorations:")
            for f in json_files:
                size_mb = f.stat().st_size / (1024 * 1024)
                print(f"    • {f.name} ({size_mb:.1f}MB)")
    
    # Show recent XML models
    xml_dir = Path("xml_models")
    if xml_dir.exists():
        xml_files = sorted(xml_dir.glob("*.xml"), key=lambda x: x.stat().st_mtime, reverse=True)[:3]
        if xml_files:
            print("  Latest XML Models:")
            for f in xml_files:
                size_kb = f.stat().st_size / 1024
                print(f"    • {f.name} ({size_kb:.1f}KB)")
    
    # Show page object folders
    po_dir = Path("page_objects")
    if po_dir.exists():
        po_folders = [d for d in po_dir.iterdir() if d.is_dir()]
        if po_folders:
            print("  Page Object Sets:")
            for d in po_folders:
                py_files = len(list(d.glob("*.py")))
                print(f"    • {d.name}/ ({py_files} classes)")

def main():
    parser = argparse.ArgumentParser(
        description="Inspector UI Automation Tool Suite",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Explore command
    explore_parser = subparsers.add_parser("explore", help="Deep recursive UI exploration")
    explore_parser.add_argument("target", help="Application window title, exe name, or PID")
    
    # Convert command
    convert_parser = subparsers.add_parser("convert", help="Convert JSON to XML model")
    convert_parser.add_argument("json_file", help="JSON file path (relative to json_explorations/)")
    
    # POM command
    pom_parser = subparsers.add_parser("pom", help="Generate Page Object Models")
    pom_parser.add_argument("xml_file", help="XML file path (relative to xml_models/)")
    pom_parser.add_argument("--framework", choices=["selenium", "playwright", "pywinauto"], 
                           default="selenium", help="Test framework (default: selenium)")
    
    # Inspect command (legacy)
    inspect_parser = subparsers.add_parser("inspect", help="Basic UI inspection (legacy)")
    inspect_parser.add_argument("target", help="Application window title, exe name, or PID")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Show project structure and recent files")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 0
    
    if args.command == "explore":
        return run_exploration(args.target).returncode
    
    elif args.command == "convert":
        return run_conversion(args.json_file).returncode
    
    elif args.command == "pom":
        return run_pom_generation(args.xml_file, args.framework).returncode
    
    elif args.command == "inspect":
        return run_basic_inspect(args.target).returncode
        
    elif args.command == "status":
        show_folder_structure()
        return 0
    
    else:
        parser.print_help()
        return 1

if __name__ == "__main__":
    sys.exit(main())