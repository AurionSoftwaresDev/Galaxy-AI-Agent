# Agent Tools Reference & Security Model

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

Galaxy AI Agent equips the LLM with **23 native desktop, system, geospatial, and browser tools** registered in `source/agent/agentTools.py`. This document covers tool signatures, execution mechanics, parameters, and security controls.

---

## 1. Tool Catalog Summary

| # | Tool Name | Identifier | Category | Permission Required |
|---|---|---|---|:---:|
| 1 | Fetch Date & Time | `fetch_current_datetime` | System Info | Autonomous |
| 2 | Web Search | `web_search` | Information Retrieval | Autonomous |
| 3 | Send Email | `send_email` | Communication | Autonomous |
| 4 | Typing Simulation | `typing_tool` | Automation | Autonomous |
| 5 | Inspect User System | `inspect_user_system` | Diagnostics | Autonomous |
| 6 | Create Folder | `create_folder` | File System | Autonomous |
| 7 | Delete Folder | `delete_folder` | File System | Autonomous |
| 8 | Create File | `create_file` | File System | Autonomous |
| 9 | Read File | `read_file` | File System | Autonomous |
| 10 | Delete File | `delete_file` | File System | Autonomous |
| 11 | Build File System Tree | `build_file_system_tree` | File System | Autonomous |
| 12 | Archive Compressor | `archive_compressor` | Archiving | Autonomous |
| 13 | Archive Extractor | `archive_extractor` | Archiving | Autonomous |
| 14 | Launch Desktop App | `launch_application` | OS Desktop | Autonomous |
| 15 | Commands Executor | `commands_executor` | Shell / Terminal | **Yes (Interactive Guard)** |
| 16 | Open Interactive Map | `open_map` | Geospatial | Autonomous |
| 17 | Fly to Map Location | `fly_to_location_on_map` | Geospatial | Autonomous |
| 18 | Add Coordinate Marker | `add_marker_on_coordinate_on_map` | Geospatial | Autonomous |
| 19 | Calculate Distance | `calculate_coordinate_distance_on_map` | Geospatial | Autonomous |
| 20 | Open Galaxy Browser | `open_own_galaxy_custom_browser` | Dedicated Browser | Autonomous |
| 21 | Close Galaxy Browser | `close_own_galaxy_custom_browser` | Dedicated Browser | Autonomous |
| 22 | Open Default Browser | `open_default_browser` | System Browser | Autonomous |
| 23 | Deep Search | `deep_search` | Information Retrieval | Autonomous |

---

## 2. Detailed Tool Specifications

### System & Information Tools

#### 1. `fetch_current_datetime`
- **File**: `source/tools/datetimeFetchingTool.py`
- **Purpose**: Returns the current ISO date, localized time, day of the week, and timezone.
- **Parameters**: None.
- **Output**: JSON string containing localized current timestamp and day.

#### 2. `web_search`
- **File**: `source/tools/webSearchTool.py`
- **Purpose**: Performs real-time internet search using DuckDuckGo / web scraping to fetch recent web results.
- **Parameters**:
  - `query` (str): Search phrase or question.
  - `max_results` (int, default: 5): Maximum number of search snippets to return.
- **Output**: Formatted text summary of top search results with page URLs.

#### 3. `deep_search`
- **File**: `source/tools/deepSearchTool.py` -> `source/tools/features/deepSearch.py`
- **Purpose**: Searches the web, reads a bounded number of result pages, and returns research notes with source URLs.
- **Parameters**:
  - `query` (str): Research question or topic.
  - `max_results` (int, default: 5, range: 1-10): Maximum search results to include.
  - `pages_to_fetch` (int, default: 3, range: 1-5): Maximum result pages to read.
- **Output**: Search snippets and extracted page text, each paired with its source URL.

#### 3. `inspect_user_system`
- **File**: `source/tools/inspectUserSystemTool.py`
- **Purpose**: Inspects hardware and platform information including OS name, release version, CPU core count, RAM usage, and active username.
- **Parameters**: None.
- **Output**: Formatted system telemetry dictionary.

---

### Communication & Automation Tools

#### 4. `send_email`
- **File**: `source/tools/sendEmaillTool.py`
- **Purpose**: Sends emails via SMTP using the credentials configured in `.env`.
- **Parameters**:
  - `receiver_email` (str): Recipient email address.
  - `subject` (str): Email subject line.
  - `body` (str): Plain text or HTML email body.
- **Configuration**: Requires `SMTP_SENDER_EMAIL`, `SMTP_PORT`, `SMTP_SERVER_HOST`, and `SMTP_SENDER_PASSWORD` in `.env`.

#### 5. `typing_tool`
- **File**: `source/tools/TypingTool.py`
- **Purpose**: Simulates automated keyboard typing directly into the active desktop application or focused input field.
- **Parameters**:
  - `text` (str): Text string to type.
  - `delay` (float, default: 0.05): Inter-keystroke interval in seconds.
  - `press_enter` (bool, default: True): Whether to simulate an `Enter` keypress upon completion.

---

### File System Tools

#### 6. `create_folder`
- **File**: `source/tools/fileSystem/createFolderTool.py`
- **Purpose**: Creates directory structures recursively (`mkdir -p`).
- **Parameters**:
  - `folder_path` (str): Absolute or relative filesystem directory path.

#### 7. `delete_folder`
- **File**: `source/tools/fileSystem/deleteFolderTool.py`
- **Purpose**: Recursively deletes a directory and its contents.
- **Parameters**:
  - `folder_path` (str): Target directory path.

#### 8. `create_file`
- **File**: `source/tools/fileSystem/createFileTool.py`
- **Purpose**: Creates or overwrites a file with UTF-8 text contents, ensuring parent folders exist.
- **Parameters**:
  - `file_path` (str): Target file path.
  - `content` (str): UTF-8 text string to write.

#### 9. `read_file`
- **File**: `source/tools/fileSystem/readFileTool.py`
- **Purpose**: Reads file contents and injects them directly into the reasoning context.
- **Parameters**:
  - `file_path` (str): Path to file to read.

#### 10. `delete_file`
- **File**: `source/tools/fileSystem/deleteFileTool.py`
- **Purpose**: Deletes an individual file from the filesystem.
- **Parameters**:
  - `file_path` (str): Target file path.

#### 11. `build_file_system_tree`
- **File**: `source/tools/fileSystem/buildFileSystemTreeTool.py`
- **Purpose**: Generates an ASCII tree diagram of a directory up to a specified depth limit.
- **Parameters**:
  - `root_path` (str): Directory root to map.
  - `max_depth` (int, default: 3): Maximum recursion depth.

---

### Archiving Tools

#### 12. `archive_compressor`
- **File**: `source/tools/fileSystem/archive/archiveCompressorTool.py`
- **Purpose**: Compresses a directory into a `.zip`, `.tar`, or `.tar.gz` archive.
- **Parameters**:
  - `source_folder` (str): Folder to compress.
  - `output_archive_path` (str): Path of the destination archive.
  - `format` (str, default: `"zip"`): Compression format (`zip`, `tar`, `gztar`).

#### 13. `archive_extractor`
- **File**: `source/tools/fileSystem/archive/archiveExtractorTool.py`
- **Purpose**: Unpacks archive files into a destination directory.
- **Parameters**:
  - `archive_path` (str): Path to compressed file.
  - `destination_folder` (str): Path where files will be unpacked.

---

### OS Desktop & Terminal Tools

#### 14. `launch_application`
- **File**: `source/tools/launchDesktopApplicationTool.py`
- **Purpose**: Searches for registered desktop applications and launches them cross-platform (`WindowsLauncher`, `MacOSLauncher`, `LinuxLauncher` via `source/desktop/core/baseLauncher.py`).
- **Parameters**:
  - `appName` (str): Application name (e.g. `chrome`, `code`, `calculator`, `notepad`).

#### 15. `commands_executor` *(Protected by PermissionManager)*
- **File**: `source/tools/commandsExecutorTool.py`
- **Purpose**: Executes shell commands in `/bin/bash` or `cmd.exe` and captures standard output and standard error.
- **Parameters**:
  - `command` (str): Shell command line string.
- **Security Guard**: **Requires explicit user approval**. See [Section 3](#3-permission-manager--interactive-guard).

---

### Map & Geospatial Tools (MapLibre GL JS)

Complete architectural details are in [**Interactive Map Tools**](map_tools.md).

#### 16. `open_map`
- **File**: `source/tools/features/openMap.py` & `source/tools/mapTools.py`
- **Purpose**: Opens the interactive 3D/2D geographical map window powered by MapLibre GL JS.
- **Parameters**: None.
- **Modes**: Globe (3D), Street, Satellite, Hybrid, Terrain (3D), Buildings (3D).
- **Themes**: Stark Blue, Dark Matter, Positron Light, Voyager.

#### 17. `fly_to_location_on_map`
- **File**: `source/tools/mapTools.py`
- **Purpose**: Smoothly navigates the map camera to latitude and longitude coordinates.
- **Parameters**:
  - `latitude` (float): Latitude (-90.0 to 90.0).
  - `longitude` (float): Longitude (-180.0 to 180.0).
  - `zoom` (float): Camera zoom magnification level.

#### 18. `add_marker_on_coordinate_on_map`
- **File**: `source/tools/mapTools.py`
- **Purpose**: Drops a visual marker pin at the specified latitude/longitude coordinate point. Supports simultaneous multiple pins.
- **Parameters**:
  - `latitude` (float): Target latitude.
  - `longitude` (float): Target longitude.

#### 19. `calculate_coordinate_distance_on_map`
- **File**: `source/tools/mapTools.py`
- **Purpose**: Calculates great-circle distance between two geographical points using the Haversine formula.
- **Parameters**:
  - `latitude_a` (float), `longitude_a` (float): Starting coordinate.
  - `latitude_b` (float), `longitude_b` (float): Destination coordinate.
- **Output**: Distance in kilometers (km).

---

### Browser Tools (Galaxy Custom & System)

Complete architectural details are in [**Galaxy Custom Browser**](browser.md).

#### 20. `open_own_galaxy_custom_browser`
- **File**: `source/tools/BrowserTool.py` -> `source/tools/features/browser/browser.py`
- **Purpose**: Launches Galaxy AI Agent's dedicated PyQt6 / QtWebEngine browser with multi-tab support, animated progress line, toast notifications, search pill, and Google start page.
- **Parameters**:
  - `url` (str, optional): Target website to navigate to. Defaults to New Tab start page.

#### 21. `close_own_galaxy_custom_browser`
- **File**: `source/tools/BrowserTool.py` -> `source/tools/features/browser/browser.py`
- **Purpose**: Shuts down the Galaxy AI Browser application cleanly without touching any default system browsers.
- **Parameters**: None.

#### 22. `open_default_browser`
- **File**: `source/tools/BrowserTool.py`
- **Purpose**: Launches the operating system's configured default browser (Chrome, Edge, Firefox, Safari) using `webbrowser.open()`.
- **Parameters**:
  - `url` (str): Target web URL.

---

## 3. Permission Manager & Interactive Guard

To protect system security against destructive scripts or unintended autonomous executions, `commands_executor` delegates to `PermissionManager` in `source/security/permissionManager.py`:

```
+-------------------------------------------------------------+
|                     Agent Reasoning Loop                    |
|             Agent calls: commands_executor("rm -rf ...")    |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
|             PermissionManager Interception Prompt           |
|                                                             |
|   [SECURITY ALERT] Agent requests to execute shell command: |
|   > rm -rf /tmp/test                                        |
|                                                             |
|   Allow execution? (y/N):                                   |
+-------------------------------------------------------------+
               /                              \
         (User says 'y')                (User says 'n')
              /                                \
             v                                  v
+------------------------+          +------------------------+
| Shell executes command |          | Execution rejected     |
| Output returned to LLM |          | Returns denial error   |
+------------------------+          +------------------------+
```

### Safety Guarantees
1. Non-interactive environments automatically reject unapproved shell executions.
2. In the interactive terminal, execution blocks until the operator enters `y` or `yes`.
3. Rejection returns an error message to the model explaining that permission was denied by the user.

---

## 🔗 Cross-Document Reference
- [Architecture Guide](architecture.md) — Tool execution loop in the ReAct pipeline
- [Custom Browser Guide](browser.md) — Galaxy Browser architecture and capabilities
- [Map Tools Guide](map_tools.md) — MapLibre GL JS integration details
- [API Reference](api.md) — Triggering tool execution over REST and WebSockets
- [CLI Reference](cli.md) — Shell command approval inside the terminal interface
