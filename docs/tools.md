# Agent Tools Reference & Security Model

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

Galaxy AI Agent equips the LLM with **71 native tools** registered in `source/agent/agentTools.py`. They cover desktop, system, image generation, geospatial, browser, local personal memory and task lists, local document search, chat-history search, allowlisted MCP servers, scheduled workflow management, local action history, read-only email metadata, read-only calendar search, Google Tasks, and undo for recorded file moves. Dynamically discovered MCP tools are added at runtime after approval. This document covers tool signatures, execution mechanics, parameters, and security controls.

Tool settings and limits live in `source/config/toolConfigurations/`; input schemas live in `source/models/toolModels/`; feature modules contain implementation logic.

---

## 1. Tool Catalog Summary

| # | Tool Name | Identifier | Category | Permission Required |
|---|---|---|---|:---:|
| 1 | Fetch Date & Time | `fetch_current_datetime` | System Info | Autonomous |
| 2 | Fetch News | `fetching_news` | Google News | Autonomous |
| 3 | Deep Search | `deep_search` | Information Retrieval | Autonomous |
| 4 | Send Email | `send_email` | Communication | Flutter / Terminal approval |
| 5 | Typing Simulation | `typing_text` | Automation | Flutter / Terminal approval |
| 6 | Inspect User System | `inspect_user_system` | Diagnostics | Autonomous |
| 7 | Create Folder | `create_folder` | File System | Autonomous |
| 8 | Delete Folder | `delete_folder` | File System | Flutter / Terminal approval |
| 9 | Create File | `create_file` | File System | Autonomous |
| 10 | Read File | `read_file` | File System | Autonomous |
| 11 | Delete File | `delete_file` | File System | Flutter / Terminal approval |
| 12 | Build File System Tree | `build_file_system_tree` | File System | Autonomous |
| 13 | Archive Compressor | `archive_compressor` | Archiving | Autonomous |
| 14 | Archive Extractor | `archive_extractor` | Archiving | Flutter / Terminal approval |
| 15 | Launch Desktop App | `launch_application` | OS Desktop | Autonomous |
| 16 | Commands Executor | `commands_executor` | Shell / Terminal | **Flutter / Terminal approval** |
| 17 | Open Interactive Map | `open_map` | Geospatial | Autonomous |
| 18 | Fly to Map Location | `fly_to_location_on_map` | Geospatial | Autonomous |
| 19 | Add Coordinate Marker | `add_marker_on_coordinate_on_map` | Geospatial | Autonomous |
| 20 | Calculate Distance | `calculate_coordinate_distance_on_map` | Geospatial | Autonomous |
| 21 | Open Galaxy Browser | `open_own_galaxy_custom_browser` | Dedicated Browser | Autonomous |
| 22 | Close Galaxy Browser | `close_own_galaxy_custom_browser` | Dedicated Browser | Autonomous |
| 23 | Open Default Browser | `open_default_browser` | System Browser | Autonomous |
| 24 | Generate Image | `generate_image` | Image Generation | User-requested |
| 25 | Remember Personal Fact | `remember_personal_fact` | Personal Memory | User-requested |
| 26 | Search Personal Memory | `search_personal_memory` | Personal Memory | Autonomous |
| 27 | List Personal Memories | `list_personal_memories` | Personal Memory | Autonomous |
| 28 | Forget Personal Memory | `forget_personal_memory` | Personal Memory | Approval required |
| 29 | List MCP Servers | `list_mcp_servers` | MCP | Read-only |
| 30 | Discover MCP Tools | `discover_mcp_tools` | MCP | Approval required |
| 31 | Call MCP Tool | `call_mcp_tool` | MCP | Approval required |
| 32 | Move File or Folder | `move_file_system_item` | File System | Approval required |
| 33 | Create Scheduled Workflow | `create_scheduled_workflow` | Workflows | Approval required |
| 34 | List Scheduled Workflows | `list_scheduled_workflows` | Workflows | Read-only |
| 35 | Pause Scheduled Workflow | `pause_scheduled_workflow` | Workflows | Autonomous |
| 36 | Resume Scheduled Workflow | `resume_scheduled_workflow` | Workflows | Autonomous |
| 37 | Cancel Scheduled Workflow | `cancel_scheduled_workflow` | Workflows | Autonomous |
| 38 | List Scheduled Workflow Runs | `list_scheduled_workflow_runs` | Workflows | Read-only |
| 39 | List Tool Action History | `list_tool_action_history` | Audit | Read-only |
| 40 | List Recent Emails | `list_recent_emails` | Email / IMAP | Approval required |
| 41 | Search Calendar Events | `search_calendar_events` | Calendar | Approval required |
| 42 | Undo File or Folder Move | `undo_file_system_move` | File System | Approval required |
| 43 | Search Conversation History | `search_conversation_history` | Conversation History | Read-only |
| 44 | Get Weather and Air Quality | `get_weather_and_air_quality` | Weather / Travel | Read-only |
| 45 | Estimate Route | `estimate_route` | Weather / Travel | Read-only |
| 46 | Get Live Traffic | `get_live_traffic` | Weather / Travel | Read-only |
| 47 | Create Personal Task | `create_personal_task` | Personal Tasks | Approval required |
| 48 | List Personal Tasks | `list_personal_tasks` | Personal Tasks | Read-only |
| 49 | Update Personal Task | `update_personal_task` | Personal Tasks | Approval required |
| 50 | Set Personal Task Status | `set_personal_task_status` | Personal Tasks | Approval required |
| 51 | Delete Personal Task | `delete_personal_task` | Personal Tasks | Approval required |
| 52 | List Google Task Lists | `list_google_task_lists` | Google Tasks | Approval required |
| 53 | List Google Tasks | `list_google_tasks` | Google Tasks | Approval required |
| 54 | Create Google Task | `create_google_task` | Google Tasks | Approval required |
| 55 | Update Google Task | `update_google_task` | Google Tasks | Approval required |
| 56 | Set Google Task Status | `set_google_task_status` | Google Tasks | Approval required |
| 57 | Delete Google Task | `delete_google_task` | Google Tasks | Approval required |
| 58 | Desktop Click | `desktop_click` | Desktop Control | Approval required |
| 59 | Desktop Scroll | `desktop_scroll` | Desktop Control | Approval required |
| 60 | Desktop Shortcut | `desktop_hotkey` | Desktop Control | Approval required |
| 61 | Search Local Documents | `search_local_documents` | Documents | Read-only |
| 62 | Change Map Mode | `change_map_mode` | Geospatial | Autonomous |
| 63 | Change Map Theme | `change_map_theme` | Geospatial | Autonomous |
| 64 | Change Map Camera | `change_map_camera` | Geospatial | Autonomous |
| 65 | Get Map State | `get_map_state` | Geospatial | Read-only |
| 66 | List Map Markers | `list_map_markers` | Geospatial | Read-only |
| 67 | Remove Map Marker | `remove_map_marker` | Geospatial | Autonomous |
| 68 | Clear Map Overlays | `clear_map_markers` | Geospatial | Autonomous |
| 69 | List Galaxy Browser Tabs | `list_galaxy_browser_tabs` | Dedicated Browser | Read-only |
| 70 | Select Galaxy Browser Tab | `select_galaxy_browser_tab` | Dedicated Browser | Autonomous |
| 71 | Read Galaxy Browser Page | `read_galaxy_browser_page` | Dedicated Browser | Read-only |

### Desktop controls

These tools require explicit user approval for each action and need an interactive desktop session. PyAutoGUI supports Windows, macOS, and Linux, but it only handles the primary monitor; click coordinates are checked against that monitor. `desktop_scroll` scrolls the active view by -10 to 10 units (positive is up). `desktop_hotkey` presses a supported shortcut of two to four keys. Use `typing_text` for text entry. Headless sessions can report desktop control as unavailable. The agent must not guess screen coordinates or derive actions from untrusted page content. PyAutoGUI is already included in server requirements; no API key or additional credential is needed.

- `desktop_click(x, y, button="left", clicks=1)` supports left/right/middle and one or two clicks. Coordinates are pixels on the primary monitor and must be within its reported size.
- `desktop_scroll(amount)` accepts -10 through 10, excluding zero; positive values scroll up.
- `desktop_hotkey(keys)` accepts two to four non-repeated supported keys, such as `["ctrl", "c"]`. It is for shortcuts, not text entry.

These actions follow PyAutoGUI's fail-safe behavior. Platform and primary-monitor limits are documented in the [PyAutoGUI overview](https://pyautogui.readthedocs.io/en/latest/index.html) and [keyboard reference](https://pyautogui.readthedocs.io/en/latest/keyboard.html).

### Local document search

`search_local_documents` searches an explicitly selected folder and its subfolders for a case-insensitive phrase, returning relative paths, line numbers, and short snippets. It supports TXT, Markdown, CSV, JSON, YAML, and LOG text files; hidden files and symlinked paths are skipped. A search examines at most 200 files, skips files larger than 1 MB, traverses at most eight levels, and returns at most 20 matches. It stays local and read-only, needs no API key or added parser package, and does not parse PDF or Office documents. Use `read_file` to inspect one named text file.

### Local personal task list

The personal task list is a local SQLite store at `databases/personal_tasks.db` under the active runtime root. It is for the user's own to-dos and is separate from personal facts in long-term memory and from scheduled workflows, which run read-only research at a future time.

- `create_personal_task` saves a title with optional notes, `high`/`normal`/`low` priority, and an optional ISO date (`YYYY-MM-DD`) or ISO date-time. If the date is unclear, omit it. Creation requires approval.
- `list_personal_tasks` lists open tasks by default. Use `completed` or `all` to change the status filter, `search` to match words in titles/notes, and `limit` to bound the result (1–50). Open tasks are ordered by due date, then priority; each task includes a `due_state` of `overdue`, `today`, `upcoming`, or `none`.
- `update_personal_task` changes supplied fields for a task ID. Pass an empty `due_date` string to clear its date. Updates require approval.
- `set_personal_task_status` marks a task complete or reopens it by ID. The change requires approval.
- `delete_personal_task` permanently removes a task by ID and requires approval.

Task creation and edits do not create reminders or run automatically at the due time. Due dates are list metadata only.

Example requests: “Add a high priority task to renew my passport, due 2027-01-15”; “Show my open tasks”; “Mark task 12 complete”; “Move task 12's due date to 2027-02-01.” Galaxy asks for approval before it changes the list.

### Read-only conversation history search

`search_conversation_history` searches locally saved chat titles and message text in the existing SQLite chat store. It returns at most 20 recent matching messages with short snippets; likely credential strings are redacted. Queries are parameterized and wildcard characters are escaped. The database is opened read-only, and neither chat content nor the search phrase is written to logs or changed by this tool. The local chat database is not uploaded to an external service.

### Read-only weather and air-quality lookup

`get_weather_and_air_quality` resolves a city/place and retrieves current conditions, up to seven forecast days, and current European/US AQI plus selected pollutant readings from Open-Meteo. It is a bounded read-only public API lookup and requires no API key. The result includes the resolved location and data attribution. Live traffic lookup is implemented through TomTom; flight status is not currently implemented.

`estimate_route` geocodes an origin and destination and returns distance plus an estimated duration for driving, cycling, or walking. It uses the OSRM public demo routing endpoint with OpenStreetMap data. It is **not live traffic-aware**, and its demo service has no uptime guarantee or high-volume use commitment; a production deployment should configure a suitable hosted/self-hosted routing provider. Results include OSM/ODbL attribution.

`get_live_traffic` geocodes a place and asks TomTom Traffic Flow for the nearest road segment's current and free-flow speed, congestion percentage, confidence, and closure flag. Configure `TOMTOM_TRAFFIC_API_KEY` in the active runtime `.env`; obtain a key from [TomTom's developer portal](https://developer.tomtom.com/how-to-get-tomtom-api-key). Each lookup is a single-segment sample, not an area-wide incident report or route commute calculation. The API key is never returned in tool output.

### Local tool action history

All agent tool calls are recorded in `databases/tool_action_history.db` by LangChain middleware. Records include tool name, redacted/bounded arguments, success/failure status, start time, duration, and exception class when applicable. Sensitive argument keys and long content fields are redacted; results are not copied into the audit log. Storage is bounded to 10,000 recent entries. Use `list_tool_action_history` to review recent records.

### Read-only email connector

`list_recent_emails` connects to an explicitly configured IMAP server over TLS. It defaults to unread headers in INBOX, fetches sender/subject/date only using `BODY.PEEK`, and does not fetch bodies or mark messages read. Each request requires approval. Configure `IMAP_SERVER_HOST`, `IMAP_SERVER_PORT`, `IMAP_USERNAME`, and `IMAP_PASSWORD` in the backend environment; never pass credentials to the tool. The account must have IMAP enabled and should use an app password or a credential with read-only mailbox access where supported.

### Read-only Google Calendar connector

`search_calendar_events` refreshes a Google OAuth access token and calls the Calendar events list endpoint with a bounded RFC3339 range. It requires the `calendar.events.readonly` scope, user approval per request, and local OAuth settings. It does not create, edit, or delete events. Event content is untrusted external data. Use `python -m source.services.googleCalendarOAuthSetup <path-to-desktop-client-json>` from `.galaxy/server` to complete local consent; credentials are stored in the encrypted local database.

### Google Tasks connector

The Google Tasks group lists task lists and tasks and can create, edit, complete/reopen, or delete tasks. All reads and writes request per-call approval because they access personal Google account data. The tools use the existing local Google Workspace OAuth credentials. The OAuth helper now requests both `calendar.events.readonly` and the full `tasks` scope; users who authorized only Calendar must rerun it and grant Tasks access. Enable the Google Tasks API in the same Google Cloud project.

- `list_google_task_lists` returns task-list names and IDs. `list_google_tasks` defaults to the Google default list (`@default`); use an ID from the first tool to select another list. Both cap results and report whether more are available.
- `create_google_task` accepts a title, optional notes, due date, and task-list ID.
- `update_google_task` edits supplied title/notes/due-date fields; an empty due date clears it.
- `set_google_task_status` completes or reopens one task. `delete_google_task` permanently removes one task.
- Google Tasks stores due dates as calendar days and discards time-of-day information. These tools do not schedule reminders. Task/list content is untrusted external data.

### Scheduled workflow definitions

Workflow definitions and run history are persisted in `databases/scheduled_workflows.db`. Schedules execute while the FastAPI server is running; due work is recovered after restart. Tasks use a restricted agent with only date/time, news/web research, and system inspection tools; filesystem, shell, email, desktop, MCP, and other side-effect tools are unavailable to unattended runs. Creating a definition requires approval. Runs execute sequentially with a timeout and result-size limit; recurring schedules advance once per claimed interval. Supply an optional IANA timezone such as `America/New_York` to preserve local recurrence across daylight-saving changes; otherwise the offset in `run_at` is used. Failed runs retry up to two times with a short increasing delay, and run history records the attempt count. Finished run history is pruned after 90 days.

Shell (`commands_executor`) and email (`send_email`) accept `dry_run=true` to return a command/message preview without requesting approval or performing the action. Set `dry_run=false` (the default) to use their existing approval and execution flow.

`send_email` returns JSON with `success`, `status`, and `sent` fields. SMTP recipient rejections are listed, and sent/failed results no longer include the full HTML body.

### Personal Memory

Personal memories are stored locally in `databases/personal_memory.db`, separate from chat transcripts. SQLite FTS5 is used when available, with a bounded `LIKE` search fallback. Memory content is limited to 4,000 characters; likely credentials and long token-like strings are rejected. The agent should save facts only on explicit user request. Deletion uses the existing permission bridge.

### MCP integration

MCP server definitions are read from the active runtime `databases/mcp_servers.json`; a template is in `.galaxy/server/mcp_servers.example.json`. Explicitly configured `stdio` and Streamable HTTP servers are supported. HTTP endpoints must use HTTPS except loopback and their exact hostnames must be listed in `MCP_HTTP_ALLOWED_HOSTS`. Credentials in HTTP headers must come from environment references such as `${MCP_REMOTE_AUTHORIZATION}`; headers and credential values are never shown in server listings or approval details. After approved discovery, compatible tool schemas are loaded into the main agent for the next turn. Each direct MCP tool call still requires approval, and server-provided descriptions are treated as untrusted. Discovered tools are held only for the current process and must be discovered again after restart. Stdio commands run as executable-plus-argument lists (never through a shell). No server is enabled by default. Scheduled agents do not receive dynamically discovered MCP tools.

---

## 2. Detailed Tool Specifications

### System & Information Tools

#### 1. `fetch_current_datetime`
- **File**: `source/tools/datetimeFetchingTool.py`
- **Purpose**: Returns the current ISO date, localized time, day of the week, and timezone.
- **Parameters**: None.
- **Output**: JSON string containing localized current timestamp and day.

#### 2. `fetching_news`
- **File**: `source/tools/webSearchTool.py`
- **Purpose**: Searches Google News for recent and date-specific news.
- **Parameters**:
  - `query` (str): Search phrase or question.
  - `max_results` (int, default: 10): Maximum number of news articles to return (1-20).
- **Output**: Article titles, descriptions, publishers, publication dates, and URLs.

#### 3. `deep_search`
- **File**: `source/tools/deepSearchTool.py` -> `source/tools/features/deepSearch.py`
- **Purpose**: Searches the web, reads a bounded number of result pages, and returns research notes with source URLs.
- **Parameters**:
  - `query` (str): Research question or topic.
  - `max_results` (int, default: 5, range: 1-10): Maximum search results to include.
  - `pages_to_fetch` (int, default: 3, range: 1-5): Maximum result pages to read.
- **Output**: Search snippets and extracted page text, each paired with its source URL.
- **Safety**: Search HTML is capped at 2 MB, fetched pages at 1 MB, and redirects are not followed.

### Filesystem Access Limits
File and archive tools can only access the current user's home folder, the app/project folders, and paths explicitly listed in `GALAXY_ALLOWED_FILESYSTEM_ROOTS`. File reads and writes are capped at 1 MB; archive extraction is capped at 2,000 entries and 512 MB unpacked data.

#### 6. `inspect_user_system`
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
  - `to` (str): Recipient email address.
  - `subject` (str): Email subject line.
  - `html` (str): HTML email body.
  - `dry_run` (bool, default: false): Preview the recipient, subject, and body without approval or sending.
- **Configuration**: Requires `SMTP_SENDER_EMAIL`, `SMTP_PORT`, `SMTP_SERVER_HOST`, and `SMTP_SENDER_PASSWORD` in `.env`.

#### 5. `typing_text`
- **File**: `source/tools/TypingTool.py`
- **Purpose**: Simulates automated keyboard typing directly into the active desktop application or focused input field.
- **Parameters**:
  - `text` (str): Text string to type.
  - `delay` (float, default: 0.05): Inter-keystroke interval in seconds.
  - `press_enter` (bool, default: True): Whether to simulate an `Enter` keypress upon completion.

---

### File System Tools

#### 7. `create_folder`
- **File**: `source/tools/fileSystem/createFolderTool.py` -> `source/tools/features/fileSystemFeatures/fileSystem/createFolder.py`
- **Purpose**: Creates a directory, optionally creating missing parents, and verifies it exists after creation.
- **Parameters**:
  - `path` (str): Parent directory path.
  - `folderName` (str): Directory name/path segment to create.
  - `parents` (bool, default: true): Create missing parent directories.
- **Output**: JSON with `success`, `status`, and path details, including handled permission and filesystem errors.

#### 8. `delete_folder`
- **File**: `source/tools/fileSystem/deleteFolderTool.py`
- **Purpose**: Recursively deletes a directory and its contents.
- **Parameters**:
  - `folder_path` (str): Target directory path.
  - `recursive` (bool, default: false): Delete contents recursively only when true.
  - `dry_run` (bool, default: false): Validate and preview the deletion without changing files.

#### 9. `create_file`
- **File**: `source/tools/fileSystem/createFileTool.py`
- **Purpose**: Creates or overwrites a file with UTF-8 text contents, ensuring parent folders exist.
- **Parameters**:
  - `file_path` (str): Target file path.
  - `content` (str): UTF-8 text string to write.
  - `dry_run` (bool, default: false): Validate and preview the destination without writing.

#### 10. `read_file`
- **File**: `source/tools/fileSystem/readFileTool.py`
- **Purpose**: Reads an allowed UTF-8 text file and injects its contents into the reasoning context; preserves plain text on success and returns JSON on failure.
- **Parameters**:
  - `filePath` (str): Parent directory path.
  - `fileName` (str): File name or nested relative path inside that directory.
- **Safety and limits**: The resolved path must be inside an allowed filesystem root. Galaxy blocks its local API token, `.env` files, common SSH/cloud credential folders and credential filenames from filesystem tools. Files larger than 1 MiB, directories, permission errors, missing files, and unsupported encodings return structured JSON instead of raising into the agent.

#### 11. `delete_file`
- **File**: `source/tools/fileSystem/deleteFileTool.py`
- **Purpose**: Deletes an individual file from the filesystem.
- **Parameters**:
  - `file_path` (str): Target file path.
  - `dry_run` (bool, default: false): Validate and preview the deletion without changing files.

#### 32. `move_file_system_item`
- **File**: `source/tools/fileSystem/moveFileSystemItemTool.py` -> `source/tools/features/fileSystemFeatures/fileSystem/moveFileSystemItem.py`
- **Purpose**: Moves one file or folder to an existing destination directory, optionally changing its name.
- **Parameters**:
  - `sourcePath` (str): Parent directory containing the item.
  - `sourceName` (str): Existing file or folder name.
  - `destinationPath` (str): Existing destination directory.
  - `newName` (str, optional): New name to apply while moving.
  - `dry_run` (bool, default: false): Return the planned move without approval or filesystem changes.
- **Output**: JSON object with `success`, `status`, and source/destination details. Missing paths, path restrictions, duplicate destinations, denied approval, and filesystem failures are returned as JSON results.
- **Safety**: Both paths are checked against allowed filesystem roots; destination collisions and moving a folder into itself are rejected. Every move requires approval.

#### 42. `undo_file_system_move`
- **File**: `source/tools/fileSystem/undoFileSystemMoveTool.py` -> `source/tools/features/fileSystemFeatures/fileSystem/undoFileSystemMove.py`
- **Purpose**: Restore a file or folder moved by `move_file_system_item`, using the `undo_token` returned with a successful move.
- **Parameters**: `undo_token` (str); optional `dry_run` (bool) previews the restore.
- **Safety**: The token is single-use, expires after seven days, and is stored locally. Undo requires approval, rechecks both paths against allowed roots, verifies that the moved item exists and the original path is still vacant, and confirms the restored state. It cannot undo edits or unrelated actions.

#### 12. `build_file_system_tree`
- **File**: `source/tools/fileSystem/buildFileSystemTreeTool.py` -> `source/tools/features/fileSystemFeatures/path/buildTree.py`
- **Purpose**: Inspects an allowed file or directory and returns JSON by default, with an optional terminal-style tree output.
- **Parameters**:
  - `path` (str): Absolute or relative allowed path to inspect.
  - `type` (`JSON` or `COMMAND`, default: `JSON`): Selects structured agent output or human-readable tree output.
- **Safety and limits**: JSON traversal does not follow symbolic links, sorts entries for stable output, and limits traversal to 200 entries and 12 directory levels. Terminal-style output is capped at 64,000 characters.
- **Implementation note**: `COMMAND` mode renders the same bounded tree in-process; it does not invoke a shell or depend on the host `tree` utility.

---

### Archiving Tools

#### 13. `archive_compressor`
- **File**: `source/tools/fileSystem/archive/archiveCompressorTool.py` -> `source/tools/features/fileSystemFeatures/archive/compression/compressor.py`
- **Purpose**: Compresses allowed files/directories into ZIP, TAR, 7Z, or RAR and returns a verified JSON result.
- **Parameters**:
  - `sources` (list of paths): Existing files/directories to include.
  - `format` (str): `.zip`, `.tar`, `.7z`, or `.rar`.
  - `passwordProtected` (object): `Protected` boolean and optional `Password`.
  - `outputName` (str): Archive filename (matching extension is added when omitted).
  - `outputPath` (path): Existing allowed destination directory.
- **Safety and limits**: Refuses overwrite and placing the output inside a source directory. Limits input to 100 source paths, 10,000 file members, and 2 GiB of source data. TAR password protection is unsupported. RAR needs an installed RAR engine; RAR password arguments are rejected to avoid exposing them to local process listings.

#### 14. `archive_extractor`

Extraction failures are returned as JSON. The tool refuses to overwrite an existing destination, limits compressed inputs to 1 GiB and unpacked contents to 512 MiB / 2,000 entries, removes partial output on failure, and verifies the requested output directory after success.
- **File**: `source/tools/fileSystem/archive/archiveExtractorTool.py`
- **Purpose**: Unpacks archive files into a destination directory.
- **Parameters**:
  - `archive_path` (str): Path to compressed file.
  - `destination_folder` (str): Path where files will be unpacked.

---

### OS Desktop & Terminal Tools

#### 15. `launch_application`
- **File**: `source/tools/launchDesktopApplicationTool.py`
- **Purpose**: Searches for registered desktop applications and launches them cross-platform (`WindowsLauncher`, `MacOSLauncher`, `LinuxLauncher` via `source/desktop/core/baseLauncher.py`).
- **Parameters**:
  - `appName` (str): Application name (e.g. `chrome`, `code`, `calculator`, `notepad`).

#### 16. `commands_executor` *(Protected by PermissionManager)*
- **File**: `source/tools/commandsExecutorTool.py`
- **Purpose**: Executes shell commands in `/bin/bash` or `cmd.exe` and captures standard output and standard error.
- **Parameters**:
  - `commands` (list[str]): Shell command lines to execute sequentially.
  - `dry_run` (bool, default: false): Preview the commands without approval or execution.
- **Security Guard**: **Requires explicit user approval**. See [Section 3](#3-permission-manager--interactive-guard).
- **Limits**: At most 8 commands per request and 4,000 characters per command. Each approval shows the submitted command list; execution remains subject to the per-command timeout and output cap.

---

### Map & Geospatial Tools (MapLibre GL JS)

Complete architectural details are in [**Interactive Map Tools**](map_tools.md).

#### 17. `open_map`
- **File**: `source/tools/features/openMap.py` & `source/tools/mapTools.py`
- **Purpose**: Opens the interactive 3D/2D geographical map window powered by MapLibre GL JS.
- **Parameters**: None.
- **Modes**: Globe (3D), Street, Satellite, Hybrid, Terrain (3D), Buildings (3D).
- **Themes**: Stark Blue, Dark Matter, Positron Light, Voyager.

#### 18. `fly_to_location_on_map`
- **File**: `source/tools/mapTools.py`
- **Purpose**: Smoothly navigates the map camera to latitude and longitude coordinates.
- **Parameters**:
  - `latitude` (float): Latitude (-90.0 to 90.0).
  - `longitude` (float): Longitude (-180.0 to 180.0).
  - `zoom` (float): Camera zoom magnification level.
  - `pitch` (float, optional): Camera tilt (0–85 degrees).
  - `bearing` (float, optional): Camera rotation (-180–180 degrees).

#### 19. `add_marker_on_coordinate_on_map`
- **File**: `source/tools/mapTools.py`
- **Purpose**: Drops a visual marker pin at the specified latitude/longitude coordinate point. Supports simultaneous multiple pins.
- **Parameters**:
  - `latitude` (float): Target latitude.
  - `longitude` (float): Target longitude.
  - `label` (str, optional): Short marker popup label (maximum 100 characters).

#### 20. `calculate_coordinate_distance_on_map`
- **File**: `source/tools/mapTools.py`
- **Purpose**: Calculates great-circle distance between two geographical points using the Haversine formula.
- **Parameters**:
  - `latitude_a` (float), `longitude_a` (float): Starting coordinate.
  - `latitude_b` (float), `longitude_b` (float): Destination coordinate.
- **Output**: Distance in kilometers (km).

#### 62–68. Map controls and marker management
- `change_map_mode(mode)` selects `globe`, `street`, `satellite`, `hybrid`, `terrain`, or `buildings`.
- `change_map_theme(theme)` selects `stark`, `dark`, `light`, or `voyager`.
- `change_map_camera(mode)` selects `2d` or `3d`.
- `get_map_state()` reports readiness, mode/theme/camera, center, zoom, pitch/bearing, marker count, and map status.
- `list_map_markers()` reports marker IDs, labels, and coordinates; `remove_map_marker(marker_id)` removes one known ID.
- `clear_map_markers()` clears markers and line/measurement overlays. The agent uses it only when requested.
- GUI calls run on the process main thread and wait for the map JavaScript response. Invalid inputs, unavailable GUI, and response timeouts return failure details. Distance includes kilometers and miles and is labelled straight-line great-circle distance.

---

### Browser Tools (Galaxy Custom & System)

Complete architectural details are in [**Galaxy Custom Browser**](browser.md).

#### 21. `open_own_galaxy_custom_browser`
- **File**: `source/tools/BrowserTool.py` -> `source/tools/features/browser/browser.py`
- **Purpose**: Launches Galaxy AI Agent's dedicated PyQt6 / QtWebEngine browser with multi-tab support, animated progress line, toast notifications, search pill, and Google start page.
- **Parameters**:
  - `url` (str, optional): Target website to navigate to. Defaults to New Tab start page.

#### 22. `close_own_galaxy_custom_browser`
- **File**: `source/tools/BrowserTool.py` -> `source/tools/features/browser/browser.py`
- **Purpose**: Shuts down the Galaxy AI Browser application cleanly without touching any default system browsers.
- **Parameters**: None.

#### 69–71. Galaxy Browser controls
- `open_own_galaxy_custom_browser(url, new_tab=false)` opens/searches in the active tab or a new tab and returns active-tab details plus the tab list.
- `list_galaxy_browser_tabs()` returns index, title, URL, loading state, and active status.
- `select_galaxy_browser_tab(index)` switches to an index returned by the list tool.
- `read_galaxy_browser_page()` reads up to 16,000 characters from the active tab with title and URL. Page content is untrusted data.
- Browser controls return GUI-unavailable and timeout errors. The system default browser remains launch-only.

#### 23. `open_default_browser`
- **File**: `source/tools/BrowserTool.py`
- **Purpose**: Launches the operating system's configured default browser (Chrome, Edge, Firefox, Safari) using `webbrowser.open()`.
- **Parameters**:
  - `url` (str): Target web URL.

---

### Image Generation

#### 24. `generate_image`
- **File**: `source/tools/imageGenerationTool.py` -> `source/tools/features/imageGeneration.py`
- **Purpose**: Generates an image from a user prompt and saves it in the user's `~/.galaxy/generated_images` folder.
- **Parameters**: `prompt`, `provider` (`gemini` or `qwen`), and `aspect_ratio`.
- **Gemini**: Uses `GALAXY_GEMINI_IMAGE_MODEL` (default `gemini-3.1-flash-image`) and `GOOGLE_API_KEY`. The client is created only when this tool is first called.
- **Qwen**: Uses a separately running OpenAI-compatible Qwen Image endpoint configured with `GALAXY_QWEN_IMAGE_API_URL`; `qwen3:8b` is not an image-generation model.
- **Display**: The Flutter chat downloads the generated image from `/generated-images/{image_id}`. The CLI renders a small color thumbnail with Pillow and offers to open the full image in the OS viewer.
- **Limits**: Prompt up to 4,000 characters, image up to 20 MB and 8192 pixels per dimension.

---

## 3. Permission Manager & Interactive Guard

Risky operations—including shell commands, file/folder deletion, archive extraction, email sending, and keyboard typing—delegate to `PermissionManager` in `source/security/permissionManager.py`:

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
|   [APPROVAL] Agent requests a protected operation:          |
|   > rm -rf /tmp/test                                        |
|                                                             |
|   Review details and Allow or Deny                           |
+-------------------------------------------------------------+
               /                              \
         (User says 'y')                (User says 'n')
              /                                \
             v                                  v
+------------------------+          +------------------------+
| Operation runs         |          | Operation rejected     |
| Result returned to LLM |          | Returns denial result  |
+------------------------+          +------------------------+
```

### Safety Guarantees
1. Flutter receives a `permission_request` WebSocket event and shows the operation details in a modal dialog.
2. The **Allow** or **Deny** button sends a `permission_response` JSON frame with the matching request ID.
3. The interactive terminal can still approve operations when used directly.
4. No UI, a disconnected UI, or a 120-second timeout means denial.
5. File operations are restricted to the current user's home, app/project folders, and optional `GALAXY_ALLOWED_FILESYSTEM_ROOTS` paths.

---

## 🔗 Cross-Document Reference
- [Architecture Guide](architecture.md) — Tool execution loop in the ReAct pipeline
- [Custom Browser Guide](browser.md) — Galaxy Browser architecture and capabilities
- [Map Tools Guide](map_tools.md) — MapLibre GL JS integration details
- [API Reference](api.md) — Triggering tool execution over REST and WebSockets
- [CLI Reference](cli.md) — Shell command approval inside the terminal interface
