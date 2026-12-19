# Build System & Release Packaging

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

Galaxy AI Agent includes a dual packaging workflow orchestrated either through a unified C++ build runner or individual platform scripts.

---

## 1. Build Architecture

```mermaid
graph TD
    Builder["C++ Orchestrator<br/>(tools/builder/build.cpp)"]
    
    subgraph ServerBuild["Server Build Pipeline"]
        ServerScript["scripts/server/buildServer.[sh|bat]"]
        PyEnv["Create/Verify .venv<br/>Install requirements.txt"]
        Nuitka["Nuitka Compiler<br/>--mode=onefile startGalaxy.py"]
        ServerBin["Standalone Server Binary<br/>(build/server_cli_launcher)"]
    end

    subgraph ClientBuild["Client Build Pipeline"]
        ClientScript["scripts/client/buildAgent.[sh|bat]"]
        FlutterPub["flutter pub get"]
        FlutterBuild["flutter build linux / macos / windows"]
        ClientBundle["Desktop Release Bundle<br/>(build/galaxy)"]
    end

    Builder --> ServerScript
    Builder --> ClientScript
    ServerScript --> PyEnv --> Nuitka --> ServerBin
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
| `./build` (no flags) | Compiles **both** the backend server and the Flutter desktop client. |
| `./build --server` | Compiles **only** the FastAPI server and terminal agent binary. |
| `./build --agent` | Compiles **only** the Flutter desktop client release package. |
| `./build -h` or `--help` | Displays builder options and usage menu. |

---

## 3. Server Packaging (`buildServer.sh` / `buildServer.bat`)

Located at `scripts/server/`:

1. **Environment Verification**:
   - Checks for `python3` (or `python.exe`) and verifies version $\ge 3.10$.
   - On Linux systems with missing Python, attempts automatic installation via apt, dnf, or pacman.
2. **Virtual Environment**:
   - Provisions `.galaxy/server/.venv` if not already present.
   - Upgrades `pip` and installs all packages from `.galaxy/server/requirements.txt` (including `nuitka==4.3.4`).
3. **Nuitka Compilation**:
   - Compiles `.galaxy/server/startGalaxy.py` into a highly optimized, C-level standalone binary using Nuitka:
     ```bash
     python -m nuitka --mode=onefile \
       --follow-imports \
       --include-package="$BACKEND/source" \
       --include-package=fastapi \
       --include-package=uvicorn \
       --include-package=cryptography \
       --include-package=langchain \
       --output-dir="$BACKEND_BUILD" \
       --output-filename=server_cli_launcher \
       "$BACKEND/startGalaxy.py"
     ```
   - Bundles icons (`--windows-icon-from-icon` on Windows, `--macos-create-app-bundle` on macOS, and automated `.desktop` entry registration on Linux).
   - Moves the compiled binary into the project root `build/` directory (`build/server_cli_launcher` or `build\server_cli_launcher.exe`).

---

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
# 1. Run the backend server & interactive terminal CLI (Nuitka binary):
./build/server_cli_launcher

# 2. Or launch the native Flutter desktop client:
./build/galaxy
```

**Windows:**
```cmd
:: 1. Run the backend server & interactive terminal CLI (Nuitka binary):
build\server_cli_launcher.exe

:: 2. Or launch the native Flutter desktop client:
build\galaxy.exe
```

---

## 🔗 Cross-Document Reference
- [Desktop UI Guide](desktop-ui.md) — Workspace screens, responsive layout, Tools catalog, connections, and themes
- [Installation Guide](installation.md) — System requirements and compiler setup
- [CLI Reference](cli.md) — Runtime arguments for `startGalaxy`
- [Troubleshooting](troubleshooting.md) — Compiler or Nuitka build diagnostics
