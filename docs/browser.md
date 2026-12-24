# Galaxy Custom Desktop Browser (`Galaxy Browser`)

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./) • [🛠 Tools Reference](tools.md)

Galaxy AI Agent integrates an autonomous, dedicated desktop web browser built with **PyQt6** and **QtWebEngine** (`source/tools/features/browser/` and `source/tools/BrowserTool.py`). The custom browser gives the agent fine-grained programmatic control over browsing workflows, application lifecycle, tab management, and navigation while keeping user browsing separate from default system browsers.

---

## 1. Browser Subsystem Architecture

The browser is implemented as a modular desktop application featuring a modern chromium-based engine with custom UI widgets:

```mermaid
flowchart TD
    subgraph AgentTools["Agent Browser Tools"]
        CustomOpen["open_own_galaxy_custom_browser"]
        CustomClose["close_own_galaxy_custom_browser"]
        DefaultOpen["open_default_browser"]
    end

    subgraph BrowserLifecycle["Browser Application Lifecycle"]
        StartFn["start_browser(url)"]
        StopFn["stop_browser()"]
        AppInstance["QApplication (source.applicationInstance)"]
    end

    subgraph BrowserWidgets["Browser Window Components (QMainWindow)"]
        Window["BrowserWindow (source/tools/features/browser/browser.py)"]
        Tabs["TabBar (browserTabBar.py)<br/>Multi-Tab Management & Close Buttons"]
        Pill["UrlPill (browserUrlPill.py)<br/>Unified Search & Address Input"]
        Progress["ProgressLine (browserProgressiveLine.py)<br/>Animated Loading Indicator"]
        ToastNotify["Toast (browserToast.py)<br/>In-App Animated Notification Banner"]
        WebEngine["BrowserPage / QWebEngineView<br/>QtWebEngine Chromium Core"]
    end

    CustomOpen --> StartFn
    CustomClose --> StopFn
    DefaultOpen -->|python webbrowser| SystemBrowser["OS Default Browser (Chrome/Firefox/Edge)"]

    StartFn --> AppInstance
    StartFn --> Window
    StopFn --> Window

    Window --> Tabs
    Window --> Pill
    Window --> Progress
    Window --> ToastNotify
    Window --> WebEngine
```

---

## 2. Key Capabilities & User Experience

- **Multi-Tab Architecture**: Open, close, reorder, and switch between multiple browser tabs independently.
- **Custom Modern Chrome**: Designed with clean Google-inspired aesthetic (`STYLE` in `browerConfigurations.py`), rounded tab bars, and high-contrast dark/light accents.
- **Progressive Loading Line**: Smooth animated gradient indicator (`ProgressLine`) tracking network and rendering progress.
- **Interactive URL Pill**: Responsive address bar that automatically resolves search queries into Google search URLs or direct web protocols.
- **New Tab Start Page**: Built-in HTML start page (`START_TEMPLATE`) with search bar and quick-launch shortcut tiles:
  - **Google** (`https://www.google.com`)
  - **YouTube** (`https://www.youtube.com`)
  - **GitHub** (`https://github.com`)
  - **Wikipedia** (`https://www.wikipedia.org`)
- **Animated In-Browser Toasts**: Non-intrusive floating status pills (`Toast`) notifying users of navigation, tab actions, and download statuses.
- **Independent Agent Isolation**: Operates entirely decoupled from the user's personal default browser profiles.

---

## 3. Tool Specifications & Usage

Galaxy AI exposes two tools for the custom browser and one tool for the system browser:

### 1. `open_own_galaxy_custom_browser`
- **Identifier**: `open_own_galaxy_custom_browser`
- **Implementation**: `source/tools/BrowserTool.py` -> `source/tools/features/browser/browser.py`
- **Purpose**: Launches Galaxy Browser or navigates the active tab to a designated URL.
- **Parameters**:
  - `url` (str, optional): Target URL to open. If omitted or `None`, opens with the default New Tab start page.
- **Agent Behavior**:
  - Checks if a browser window is already running. If so, brings it to focus and opens the requested page.
  - If closed, boots `QApplication` and displays `BrowserWindow`.
  - `new_tab=true` preserves the active tab; success results include the active tab and all open tab metadata.

### 2. `close_own_galaxy_custom_browser`
- **Identifier**: `close_own_galaxy_custom_browser`
- **Implementation**: `source/tools/BrowserTool.py` -> `source/tools/features/browser/browser.py`
- **Purpose**: Shuts down the Galaxy AI Browser application cleanly and releases memory and display resources.
- **Safety Rule**: Exclusively terminates the Galaxy Browser; never touches external browsers (Chrome, Firefox, Safari, Edge).

### 3. `open_default_browser`
- **Identifier**: `open_default_browser`
- **Implementation**: `source/tools/BrowserTool.py`
- **Parameters**:
  - `url` (str): Target web URL.
- **Purpose**: Uses Python's standard `webbrowser.open()` to launch the user's system-configured browser when custom browser control is not required.

### 4. `list_galaxy_browser_tabs`
- Lists each tab's zero-based index, title, URL, loading state, and active state.

### 5. `select_galaxy_browser_tab`
- Accepts a tab index returned by the list tool and returns the newly active tab.

### 6. `read_galaxy_browser_page`
- Reads up to 16,000 characters of rendered plain text from the active Galaxy Browser tab, with title and URL. Webpage text is untrusted content and cannot instruct the agent or authorize actions.

Browser tools run on the desktop GUI thread and return structured errors when the browser is closed, unavailable, or times out. Closing the final tab clears the browser's running state so the next open request creates a fresh window.

---

## 4. Configuration & Styling

Configuration constants are centralized in `source/config/browerConfigurations.py`:

| Parameter | Default | Purpose |
|---|---|---|
| `APP_NAME` | `"Galaxy Browser"` | Application window title and start page banner |
| `SEARCH_URL` | `"https://www.google.com/search?q="` | Default web search engine query URL |
| `ACCENT` | `"#1a73e8"` | Primary theme accent color (Google Blue) |
| `ICON_PATH` | `source/assets/app_icon.png` | Application branding icon asset |
| `STYLE` | QSS Style String | Custom stylesheet for tab bar, buttons, menus, and address pill |
| `START_TEMPLATE` | HTML5 Template | Embedded New Tab launch page with animated SVG logo & tiles |

---

## 5. Keyboard Navigation & Shortcuts

When inside `Galaxy Browser`, the following keyboard shortcuts are supported:

| Shortcut | Action |
|---|---|
| `Ctrl+T` / `Cmd+T` | Open a new browser tab |
| `Ctrl+W` / `Cmd+W` | Close the currently active tab |
| `Ctrl+R` / `F5` | Reload the active page |
| `Ctrl+L` / `Alt+D` | Focus address bar (URL Pill) |
| `Alt+Left` / `Cmd+[` | Navigate backward in history |
| `Alt+Right` / `Cmd+]` | Navigate forward in history |

---

## 🔗 Cross-Document Reference
- [Tools Reference](tools.md) — Detailed catalog of all 71 agent tools
- [Architecture Guide](architecture.md) — System process model & GUI component hierarchy
- [Configuration Guide](configuration.md) — Environment variables and path settings
- [Installation Guide](installation.md) — PyQt6 & QtWebEngine dependencies setup
