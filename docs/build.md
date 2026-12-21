# Build System & Release Packaging

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

Galaxy AI Agent includes a dual packaging workflow orchestrated either through a unified C++ build runner or individual platform scripts.

The backend/CLI bundle uses **cx_Freeze** with three executable entry points and sibling Python/native dependency files. The Flutter client is compiled by Flutter's platform release builder. The server package is a relocatable multi-file folder, not a single self-contained executable; keep its executables, DLL/PYD files, libraries, and runtime data together.

---

## 1. Build Architecture

```mermaid
graph TD
    Builder["C++ Orchestrator<br/>(tools/builder/build.cpp)"]
    
    subgraph ServerBuild["Server Build Pipeline"]
        ServerScript["scripts/server/buildServer.[sh|bat]"]
        PyEnv["Create/Verify .venv<br/>Install requirements.txt"]
        RuntimeLauncher["cx_Freeze Setup<br/>(three entry points)"]
        ServerBin["Standalone Runtime Bundle<br/>(build/server)"]
    end

    subgraph ClientBuild["Client Build Pipeline"]
        ClientScript["scripts/client/buildAgent.[sh|bat]"]
        FlutterPub["flutter pub get"]
        FlutterBuild["flutter build linux / macos / windows"]
        ClientBundle["Desktop Release Bundle<br/>(build/galaxy)"]
    end

    Builder --> ServerScript
    Builder --> ClientScript
    ServerScript --> PyEnv --> RuntimeLauncher --> ServerBin
    ClientScript --> FlutterPub --> FlutterBuild --> ClientBundle
```

---

## 2. The Unified C++ Builder (`tools/builder`)

The builder orchestrator is located at `tools/builder/`:
- **`build.cpp`**: Main entry point invoking `ExecuteScript`.
- **`buildConfigurations.h`**: Defines flags (`--server`, `--agent`) and script paths.
- **`executeScript.h`**: Detects OS at compile and runtime (`_WIN32`, `__APPLE__`, `__linux__`), appends `.bat` or `.sh`, and executes the commands.

### Compiling and Running the Builder

```bash
cd tools/builder
g++ -std=c++17 build.cpp -o build
./build
```

On Windows (using MinGW or MSVC):
```cmd
cd tools\builder
g++ -std=c++17 build.cpp -o build.exe
build.exe
```

### Build Flags

| Command / Flag | Action |
|---|---|
| `./build` (no flags) | Builds the standalone backend/CLI runtime and Flutter desktop client. |
| `./build --server` | Prepares **only** the FastAPI server and terminal agent runtime. |
| `./build --server --output "/opt/galaxy/runtime"` | Builds the standalone server/CLI package into the requested folder. Paths with spaces are supported; relative paths resolve from the builder's current working directory. |
| `./build --agent` | Builds **only** the Flutter desktop client release package. |
| `./build -h` or `--help` | Displays builder options and usage menu. |

---

## 3. Server and CLI Runtime Packaging (`buildServer.sh` / `buildServer.bat`)

The unified C++ builder invokes the platform server script. Application dependencies remain in `.galaxy/server/requirements.txt`; packaging-only dependencies and cx_Freeze entry-point configuration are grouped under `.galaxy/server/packaging/`. The script then creates one standalone runtime folder at `build/server/`. It contains three executables:

- `Galaxy Runtime[.exe]`: supervisor; accepts the existing `server=true` and `agent=true` options.
- `Galaxy Server[.exe]`: FastAPI/Uvicorn child process.
- `Galaxy CLI[.exe]`: interactive terminal agent child process.

The supervisor starts sibling executables when frozen and keeps the existing Python child-process path for source runs. The executable names are branded across platforms. Windows packages embed the existing Galaxy `.ico` and set the Windows file description to `Galaxy AI Agent` instead of a generic frontend sentence. Terminal windows use the Galaxy logo and the title `Galaxy CLI` on Windows, Linux, and macOS. cx_Freeze copies Python modules and native dependencies instead of compiling the complete Python dependency graph to C. A single setup builds all three entry points into the same directory, keeping the executable count to three.

```powershell
"build\server\Galaxy Runtime.exe" server=true agent=false
"build\server\Galaxy Runtime.exe" server=false agent=true
"build\server\Galaxy Runtime.exe" server=true agent=true
```

The server package is first built in a sibling staging folder (`<destination>-staging`), then merged into the destination. The default destination is `build/server/`; pass `--server --output "D:\Galaxy Runtime"` to select a permanent custom folder. The publisher copies only staged application/runtime files; it never copies `.env`, databases, logs, or cache from `.galaxy/server/`. Existing files already in the selected destination are left in place. Runtime databases, logs, and cache are created by the application when needed. Create or copy `.env` into the selected runtime folder yourself, or enter keys through the desktop Environment page after starting it. cx_Freeze 8.6.4 supports Python 3.10–3.14, including the project's Python 3.13 runtime. The setup explicitly includes Rich's versioned Unicode tables, Pydantic's deprecated compatibility package, Uvicorn's dynamic runtime modules, the setuptools `distutils` shim used by GPUtil, and the `backports.zstd` package used by py7zr.

In packaged mode, the executable directory is the runtime root: `<destination>/.env`, `<destination>/databases/`, `<destination>/logs/`, and `<destination>/cache/`. These are created as the program needs them. The desktop Environment page writes to the active runtime `.env`; provider keys are not bundled or imported from the source tree. When running Python source directly, the runtime root remains `.galaxy/server/`. Move or copy the entire package folder together so its sibling DLL/PYD files stay beside the executables.

The desktop's **Run server** control resolves the packaged runtime relative to the running desktop executable: it checks a `server/` child beside the executable, then ancestor runtime roots, without assuming a folder named `build` or `release`. The launcher also recognizes the previous `server_cli_launcher` and `galaxy_server_runtime` names so an existing package continues to launch while it is being rebuilt. A custom runtime folder can still use `GALAXY_SERVER_RUNTIME_DIR`; the standard sibling layout needs no manual path setting. In source development, the launcher falls back to the project's `.galaxy/server/.venv` and `startGalaxy.py`. The server starts detached, with no terminal window; the desktop waits for `/health` before reconnecting.

## 4. Client Packaging (`buildAgent.sh` / `buildAgent.bat`)

Located at `scripts/client/`:

1. **Flutter SDK Detection**:
   - Verifies `flutter` is on PATH.
   - Checks desktop platform support (`linux`, `macos`, or `windows`).
2. **Dependency Resolution**:
   - Runs `flutter pub get` in `.galaxy/client/`.
3. **Release Build**:
   - Runs `flutter build <platform> --release`.
   - Copies the compiled executable and bundle data into `build/`.

---

## 5. Running the Project Output

Execute the built applications directly from `build/`:

### Workspace themes

The Flutter client includes **Style Studio** under **Settings → Appearance** with the original Galaxy theme, Ice Blue Neon, Solar Yellow Neon, and custom accent/background controls. Theme choices preview live while the app is open; the current selection resets to Galaxy Default after restarting the client.

**Linux / macOS:**
```bash
# Run the backend server & interactive terminal CLI:
./build/server/"Galaxy Runtime"

# 2. Or launch the native Flutter desktop client:
./build/galaxy
```

**Windows:**
```cmd
:: Run the backend server & interactive terminal CLI:
build\server\Galaxy Runtime.exe

:: 2. Or launch the native Flutter desktop client:
build\galaxy.exe
```

---

## 🔗 Cross-Document Reference
- [Desktop UI Guide](desktop-ui.md) — Workspace screens, responsive layout, Tools catalog, connections, and themes
- [Installation Guide](installation.md) — System requirements and build prerequisites
- [CLI Reference](cli.md) — Runtime arguments for `startGalaxy`
- [Troubleshooting](troubleshooting.md) — Runtime launcher and dependency diagnostics
