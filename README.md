# 🔍 Inspector - UI Test Automation Builder# Inspector JSON to XML Test Builder



### A comprehensive Windows UI automation tool that generates test automation assets from live application exploration.Convert **any Windows application's** UI structure from Inspector JSON to structured XML and Page Object Models for test automation.



## 📁 Project Structure## 🚀 Quick Start



``````bash

Inspector/# 1. Discover UI structure

├── 📂 json_explorations/     # Raw UI exploration resultspython agent.py notepad --max-interactions 200 #this is merely a number, this is recommnended to       be                                             higher, as if this reaches, the code will break out.

│   ├── deep_exploration_Word_*.json# or: python agent.py "My App Name" 

│   ├── deep_exploration_Calculator_*.json# or: python agent.py 1234 (PID)

│   └── uia_layout_*.json

├── 📂 xml_models/           # Structured XML test models# 2. Generate structured XML

│   ├── *_enhanced.xml       # Hierarchical UI models with locatorspython enhanced_converter.py app_layout.json --pretty

│   └── *.xml               # Test automation metadata

├── 📂 page_objects/         # Generated Page Object Model classes# 3. Create Page Object Models

│   ├── selenium_*/         # Selenium WebDriver classespython pom_generator.py enhanced.xml --framework pywinauto

│   ├── playwright_*/       # Playwright classes  ```

│   └── pywinauto_*/        # PyWinAuto classes

├── 📂 tools/               # Core automation tools## 🎯 Problem Solved

│   ├── deep_recursive_explorer.py    # Advanced UI exploration

│   ├── enhanced_converter.py         # JSON to XML conversion**Challenge**: Multiple buttons with same names can't be distinguished in test automation

│   ├── pom_generator.py             # Page Object Model generation- "Close" button in title bar vs dialog vs navigation panel

│   └── agent.py                     # Basic UI inspection- "Settings" button in toolbar vs menu vs preferences

├── run_inspector.py        # Main runner script- "Save" button in different contexts within the same application

└── README.md              # This file

```**Solution**: Hierarchical classification with contextual paths

- `myapp.titlebar.close` vs `myapp.dialog.close` vs `myapp.navigation.close`

## 🚀 Quick Start- Automatic section organization based on UI structure and element types



### 1. Explore an Application## 📊 Output Structure

```bash

# Deep recursive exploration (recommended)### XML with Button Disambiguation

python run_inspector.py explore "Word"```xml

python run_inspector.py explore "Calculator" <ui_element type="Button" section="navigation" 

python run_inspector.py explore "Notepad"            name="Close Panel" 

            class_path="myapp.sidebar.navigation">

# Using PID for specific process  <locators>

python run_inspector.py explore 1234    <locator strategy="automation_id" reliability="high"

```             xpath="//*[@AutomationId='ClosePanelButton']"/>

    <locator strategy="combined" reliability="very_high"

### 2. Convert to XML Model             xpath="//*[@AutomationId='ClosePanelButton' and @Name='Close Panel']"/>

```bash  </locators>

# Convert JSON exploration to structured XML</ui_element>

python run_inspector.py convert deep_exploration_Word_20251110-114646.json```



# Full path also works### Generated Page Object

python run_inspector.py convert json_explorations/deep_exploration_Word_20251110-114646.json```python

```class AppNavigationPage:

    @property

### 3. Generate Page Objects    def close_panel(self):

```bash        return self.main_window.child_window(auto_id="ClosePanelButton")

# Generate Selenium Page Objects (default)    

python run_inspector.py pom deep_exploration_Word_20251110-114646_enhanced.xml    def click_close_panel(self):

        self.close_panel.click()

# Generate Playwright Page Objects          

python run_inspector.py pom deep_exploration_Word_20251110-114646_enhanced.xml --framework playwright    def verify_panel_closed(self):

        return not self.close_panel.is_visible()

# Generate PyWinAuto Page Objects```

python run_inspector.py pom deep_exploration_Word_20251110-114646_enhanced.xml --framework pywinauto

```## 🔧 Key Features



### 4. Check Project Status- **Universal Application Support**: Works with any Windows executable (.exe, .msi installers, web apps)

```bash- **Button Disambiguation**: Same names → unique identifiers via context paths

python run_inspector.py status- **Smart Section Organization**: Auto-classify elements based on UI patterns

```- **Multi-Framework**: Generate for Selenium, Playwright, PyWinAuto

- **Reliable Selectors**: XPath strategies with fallback options

## 🎯 Key Features- **Test-Ready**: Pre-built action methods and verifications



### **Deep Recursive Exploration**## 🎯 Supported Applications

- **Smart interaction detection** - Automatically finds and interacts with expandable elements

- **Safety mechanisms** - Avoids dangerous operations (delete, close, format, etc.)| Application Type | Examples | Generated Sections |

- **Progressive discovery** - Tracks new UI elements revealed by each interaction|------------------|----------|-------------------|

- **Configurable limits** - Prevents infinite loops with depth and interaction constraints| **Office Apps** | Word, Excel, PowerPoint | ribbon_toolbar, document_area, sidebar |

| **IDEs** | Visual Studio, VS Code, IntelliJ | editor, sidebar, terminal, menu_bar |

### **Hierarchical Button Classification**| **Browsers** | Chrome, Edge, Firefox | address_bar, tabs, bookmarks, extensions |

- **Section organization** - Groups elements by logical function (navigation, controls, etc.)| **Media Players** | VLC, Windows Media Player | controls, playlist, video_area |

- **Button disambiguation** - Same-named buttons differentiated by class paths:| **File Managers** | Explorer, Total Commander | navigation, file_list, toolbar |

  ```| **Custom Apps** | Your enterprise applications | Auto-detected based on UI structure |

  calculator.navigation.close   vs   calculator.titlebar.close

  word.outspacenavbar.back     vs   word.general_controls.back  ## 📁 Core Files

  ```

| File | Purpose |

### **Multi-Framework Page Objects**|------|---------|

- **Selenium WebDriver** - Ready-to-use classes with WebDriverWait| `agent.py` | UI extraction with smart interactions |

- **Playwright** - Async/await patterns with modern selectors  | `enhanced_converter.py` | JSON → structured XML with sections |

- **PyWinAuto** - Native Windows automation with UIA backend| `pom_generator.py` | XML → Page Object Model classes |

| `find_target.py` | Discover running applications |

### **Comprehensive XML Models**

- **Multiple locator strategies** - XPath, CSS, AutomationId with reliability scores## 🎯 Example Results

- **Test action methods** - Click, type, verify for each interactive element

- **Metadata inclusion** - Statistics, element distribution, interaction results**Calculator App** (83 elements): 37 buttons → navigation, number_pad, memory_operations sections  

**Notepad** (25 elements): 15 buttons → file_menu, edit_toolbar, format_controls sections  

## 📊 Supported Applications**Visual Studio Code** (200+ elements): 80+ buttons → sidebar, editor, terminal, extensions sections  



- ✅ **Calculator** - Complete navigation, number pad, operations (83 elements, 6 sections)All generate:

- ✅ **Word** - File menu, ribbon interface, backstage view (74+ elements, 4 sections)  - **Unique identifiers** for disambiguation

- ✅ **Notepad** - Basic text editing interface- **Logical sections** based on UI structure  

- ✅ **Any Windows Application** - Universal UIA element support- **3 frameworks** → Selenium, Playwright, PyWinAuto classes

- **Multiple selectors** → AutomationId, Name, Combined strategies

## 🔧 Advanced Usage

## 💡 Usage Examples

### Direct Tool Usage

### PyWinAuto Test Examples

If you prefer to use the tools directly:```python

# Test any Windows application

```bashfrom page_objects_pywinauto.notepadmainpage import NotepadMainPage

# Deep exploration (from tools/ directory)from page_objects_pywinauto.vscodeMainpage import VsCodeMainPage

cd tools

python deep_recursive_explorer.py "Word"# Notepad automation

app = Application().connect(title="Notepad")

# Conversion (from tools/ directory) notepad = NotepadMainPage(app)

cd toolsnotepad.file_menu.click_new()

python enhanced_converter.py "../json_explorations/deep_exploration_Word_20251110-114646.json"notepad.edit_controls.type_text("Hello World")



# Page Object generation (from tools/ directory)# VS Code automation  

cd tools  app = Application().connect(title="Visual Studio Code")

python pom_generator.py "../xml_models/deep_exploration_Word_20251110-114646_enhanced.xml" --framework seleniumvscode = VsCodeMainPage(app)

```vscode.sidebar.click_explorer()

vscode.editor.create_new_file()

### Configuration Options```



**Deep Explorer Configuration:**### Target Any Application

```python```bash

explorer = DeepUIExplorer(# By application name

    max_depth=30,           # Maximum exploration depthpython agent.py notepad

    max_interactions=2000,  # Maximum interactions to performpython agent.py "Visual Studio Code"

    delay=0.3,              # Delay between interactions (seconds)python agent.py chrome

    timeout=60              # Overall timeout (seconds)

)# By process ID  

```python find_target.py  # List running apps

python agent.py 1234   # Use specific PID

## 📈 Performance

# By executable

- **Speed**: ~6 elements/second exploration ratepython agent.py notepad.exe

- **Efficiency**: Minimal UI disruption during explorationpython agent.py "C:\Program Files\MyApp\app.exe"

- **Scalability**: Handles applications with 100+ UI elements  

- **Memory**: JSON results typically 50KB-650KB depending on UI complexity# Generate for all frameworks

python pom_generator.py enhanced.xml --framework selenium

## 🔄 Complete Workflow Examplepython pom_generator.py enhanced.xml --framework playwright  

python pom_generator.py enhanced.xml --framework pywinauto

```bash```

# 1. Explore application

python run_inspector.py explore "MyApp"## ⚡ Benefits



# 2. Convert to XML model  ✅ **No More Ambiguous Selectors** - Context-based button identification  

python run_inspector.py convert deep_exploration_MyApp_20251110-120000.json✅ **Organized Structure** - Logical UI sections reduce maintenance  

✅ **Framework Agnostic** - Works with any test automation tool  

# 3. Generate test classes✅ **Production Ready** - Reliable selectors with fallback strategies  

python run_inspector.py pom deep_exploration_MyApp_20251110-120000_enhanced.xml✅ **Rapid Development** - Generate complete Page Objects in minutes  



# 4. Use in your test framework - classes are ready!Transform chaotic UI dumps into structured, maintainable test automation code.
```

## 🛡️ Safety Features

- **Dangerous operation detection** - Automatically skips potentially harmful buttons
- **UI state management** - Properly collapses expanded elements after exploration  
- **Error resilience** - Continues exploration even if individual elements fail
- **Resource limits** - Prevents runaway exploration with configurable constraints

## 📝 Example Outputs

### JSON Exploration Results
```json
{
  "identifier": "Word",
  "timestamp": "20251110-114646", 
  "exploration_type": "deep_recursive",
  "statistics": {
    "total_interactions": 5,
    "elements_visited": 74,
    "exploration_duration": 12.21
  }
}
```

### Generated Page Object Classes  
```python
class WordGeneralControlsPage:
    def __init__(self, driver: webdriver.WebDriver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
    
    @property
    def singh_arshdeep(self):
        return (By.XPATH, "//*[@AutomationId='MeControlWidget']")
    
    def click_singh_arshdeep(self):
        element = self.wait.until(EC.element_to_be_clickable(self.singh_arshdeep))
        element.click()
```

## Requirements

- Python 3.8+
- pywinauto
- pathlib  
- xml.etree.ElementTree

## 🆘 Troubleshooting

**Common Issues:**
- **"Could not connect to application"** - Ensure target app is running and accessible
- **"Max interactions reached"** - Increase limit in deep_recursive_explorer.py  
- **"File not found"** - Check paths, use `python run_inspector.py status` to verify structure

---

**Built for comprehensive Windows UI test automation** 🚀