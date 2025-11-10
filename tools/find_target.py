#!/usr/bin/env python3
"""
Utility to help find and select target applications for UI automation.
Shows running applications with their PIDs and window titles.
"""

import subprocess
import sys
from pywinauto import Desktop

def get_running_apps():
    """Get list of running applications with windows"""
    desktop = Desktop(backend="uia")
    apps = []
    
    for window in desktop.windows():
        try:
            info = window.element_info
            name = getattr(info, "name", "") or ""
            pid = getattr(info, "process_id", None)
            class_name = getattr(info, "class_name", "") or ""
            
            if name.strip() and pid and "Visual Studio Code" not in name:  # Filter out common system windows
                apps.append({
                    "title": name,
                    "pid": pid,
                    "class": class_name
                })
        except Exception:
            continue
    
    return apps

def get_calculator_processes():
    """Get Calculator-specific processes"""
    try:
        # Use PowerShell to get Calculator processes
        result = subprocess.run([
            "powershell", "-Command", 
            "Get-Process | Where-Object {$_.ProcessName -like '*calc*' -or $_.MainWindowTitle -like '*Calculator*'} | Select-Object ProcessName, Id, MainWindowTitle | ConvertTo-Json"
        ], capture_output=True, text=True)
        
        if result.returncode == 0 and result.stdout.strip():
            import json
            data = json.loads(result.stdout)
            if isinstance(data, dict):
                data = [data]  # Single result case
            return data
        return []
    except Exception:
        return []

def main():
    print("🔍 Finding Target Applications for UI Automation\n")
    
    # Method 1: Get Calculator processes specifically
    calc_processes = get_calculator_processes()
    if calc_processes:
        print("📱 Calculator Processes Found:")
        for i, proc in enumerate(calc_processes, 1):
            title = proc.get("MainWindowTitle", "No Window")
            pid = proc.get("Id", "Unknown")
            name = proc.get("ProcessName", "Unknown")
            print(f"   {i}. PID: {pid:>6} | Process: {name:<20} | Title: {title}")
        print()
    
    # Method 2: Get all visible applications
    print("🪟 All Visible Applications:")
    apps = get_running_apps()
    unique_apps = {}
    
    for app in apps:
        key = f"{app['title']}_{app['pid']}"
        if key not in unique_apps:
            unique_apps[key] = app
    
    sorted_apps = sorted(unique_apps.values(), key=lambda x: x['title'].lower())
    
    for i, app in enumerate(sorted_apps[:20], 1):  # Show top 20
        print(f"   {i:2}. PID: {app['pid']:>6} | {app['title']:<50} | Class: {app['class']}")
    
    if len(sorted_apps) > 20:
        print(f"   ... and {len(sorted_apps) - 20} more applications")
    
    print(f"\n💡 Usage Examples:")
    if calc_processes:
        calc_pid = calc_processes[0].get("Id", "")
        print(f"   python agent.py {calc_pid}                    # Target Calculator by PID")
    print(f'   python agent.py "Calculator"               # Target by window title')
    print(f'   python agent.py notepad                    # Target by process name')
    print(f'   python agent.py 1234 --no-interact        # Passive scan only')
    print(f'   python agent.py chrome --max-interactions 200  # Deep exploration')

if __name__ == "__main__":
    main()