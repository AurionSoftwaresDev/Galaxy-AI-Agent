# Installation & Setup Guide

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This guide walks you through setting up Galaxy AI Agent on Linux, macOS, and Windows.

---

## 1. System Requirements

### Hardware
- **CPU**: 64-bit multi-core processor (x86_64 or ARM64 / Apple Silicon).
- **RAM**: Minimum 4 GB RAM (8 GB+ recommended, especially if running local Ollama models).
- **Disk Space**: At least 2 GB for dependencies, virtual environments, and caches.

### Software Prerequisites
- **Python**: Version `3.10` or higher (`3.11+` recommended; verify via `python3 --version`).
- **Git**: Latest stable release.
- **Flutter SDK** *(Optional, required only if compiling the Flutter desktop client)*: Version `3.27.0` or higher (Dart `3.6+`).
- **C++ Compiler** *(For the one-command builder `tools/builder/build.cpp`)*: `g++` (GCC), `clang++`, or `MSVC` with C++17 support.

---

## 2. Platform-Specific Dependencies

### Linux (Ubuntu / Debian)
```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv build-essential \
    clang cmake ninja-build pkg-config libgtk-3-dev liblzma-dev libstdc++-12-dev \
    libnss3 libasound2t64 libegl1 libgl1-mesa-glx
```

### Linux (Arch Linux)
```bash
sudo pacman -Syu --needed python python-pip base-devel clang cmake ninja pkgconf gtk3 nss alsa-lib
```

### Linux (Fedora / RHEL)
```bash
sudo dnf install -y python3 python3-pip python3-devel gcc-c++ clang cmake ninja-build gtk3-devel nss alsa-lib
```

### macOS
Ensure Xcode Command Line Tools are installed:
```bash
xcode-select --install
```
If building the Flutter desktop app on macOS:
```bash
brew install cocoapods
```

### Windows
- Install **Python 3.10+** from [python.org](https://www.python.org/) (ensure **"Add Python to PATH"** is checked during installation).
- Install **Git for Windows**.
- For C++ compilation: Visual Studio Community with "Desktop development with C++" or MinGW-w64.

---

## 3. Setup & Project Run: One-Command Build with `build.cpp`

Galaxy completely eliminates running multiple manual setup commands across different directories. The unified builder in `tools/builder/build.cpp` prepares the backend Python environment and Flutter dependencies, then builds a standalone server/CLI runtime bundle and a native desktop client.

### Step 1: Optional Provider Setup

No API key or manual `.env` file setup is required to start Galaxy. After the desktop opens, use its **Environment** page to save provider credentials. Galaxy encrypts them in the active runtime's `databases/credentials.db`; legacy `.env` values remain supported. The Environment page can copy existing values into encrypted storage while preserving `.env`. Values are not shown in the status view; use the page's reveal control only when you need to inspect a saved value. See the [Environment screen guide](desktop-ui.md#environment) or the [CLI guide](cli.md#3-built-in-slash-commands-16-commands) for the terminal workflow.

Create a key from the relevant official portal when you are ready to use that provider:
- **Google Gemini (`GOOGLE_API_KEY`)**: [**Generate / Copy in Google AI Studio**](https://aistudio.google.com/app/apikey) *(or [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials))*
- **Mistral AI (`MISTRAL_API_KEY`)**: [**Generate / Copy in Mistral Console**](https://console.mistral.ai/api-keys/)
- **OpenAI (`OPENAI_API_KEY`, optional)**: [**Create an OpenAI API Key**](https://platform.openai.com/api-keys); the provider uses the pinned `langchain-openai` backend dependency.
- **Gmail SMTP (`SMTP_SENDER_PASSWORD`, optional)**: [**Generate Google App Password**](https://myaccount.google.com/apppasswords) *(requires [2-Step Verification](https://myaccount.google.com/signinoptions/two-step-verification))*
- **Local Ollama (No API Key Required)**: [**Download Ollama**](https://ollama.com/download) and run `ollama pull qwen3:8b` ([Model Page](https://ollama.com/library/qwen3:8b))

> For all credential links and setup details, see the [**Configuration Guide**](configuration.md#quick-direct-links-generate-copy-api-keys).

### Step 2: Compile `build.cpp` and Run!

Navigate to `tools/builder`:
```bash
cd tools/builder
```

- **Linux / macOS**:
  ```bash
  g++ -std=c++17 -O2 -pipe -s build.cpp -o build
  ./build
  ```
- **Windows (MinGW)**:
  ```cmd
  g++ -std=c++17 -O2 -pipe -finput-charset=UTF-8 -fexec-charset=UTF-8 -s build.cpp -o build.exe
  build.exe
  ```
- **Windows (MSVC)**:
  ```cmd
  cl /nologo /O2 /utf-8 /EHsc /std:c++17 build.cpp /Fe:build.exe
  build.exe
  ```

`-O2` (or MSVC `/O2`) optimizes the small C++ launcher, `-pipe` can speed up GCC compilation, and `-s` strips the standalone launcher. The Windows compiler commands explicitly use UTF-8 source and execution encodings. Avoid `-march=native` when the executable may be moved to another computer. These flags optimize only `build.cpp`; Flutter and Python package build times are controlled by their own build steps and caches.

The Windows builder switches console output to UTF-8 so its divider and status symbols render correctly in modern Windows terminals.
The server build script prints progress before creating its Python environment, installing requirements, checking dependencies, and packaging executables, so a quiet environment setup is distinguishable from a stalled build.

To compile with optimization and extra warnings, then verify the builder UI without starting a build, use MinGW from `tools/builder`:
```bash
g++ -std=c++17 -O2 -pipe -finput-charset=UTF-8 -fexec-charset=UTF-8 -Wall -Wextra -pedantic build.cpp -o builder-check
./builder-check --help
```
On Windows with MinGW, use `-o builder-check.exe` and run `builder-check.exe --help`. For MSVC, compile with `/O2 /utf-8 /EHsc /std:c++17`.

### What `build.cpp` Executes Automatically:
1. Calls `scripts/server/buildServer.[sh|bat]`:
   - Creates `.galaxy/server/.venv` when needed and requires Python 3.10 or newer.
   - Resolves and installs `.galaxy/server/requirements.txt` together with build-only dependencies from `.galaxy/server/packaging/requirements-build.txt`, so pip can choose one compatible environment for both.
   - Uses cx_Freeze configuration in `.galaxy/server/packaging/setup.py` to create the supervisor, server, and CLI executables plus their DLL/PYD and library files.
   - Builds in a staging folder and safely publishes the bundle to `build/server/` by default, preserving an existing `.env`, databases, logs, and cache.
2. Calls `scripts/client/buildAgent.[sh|bat]`:
   - Checks Flutter SDK installation and desktop engine support.
   - Runs `flutter pub get`.
   - Compiles the release desktop bundle into `build/` and preserves Flutter's incremental build cache for faster subsequent builds. Each run still invokes Flutter so source changes are rebuilt; use `flutter clean` manually only when a clean rebuild is needed.

**Done!** No manual setup or dependency commands are required.

### Choosing a Permanent Server Runtime Folder

The standalone server/CLI package defaults to `build/server/`. To place it elsewhere, pass `--output` together with `--server`:

```bash
# Build only the server/CLI runtime:
./build --server --output "/opt/galaxy/runtime"

# Build server/CLI and the Flutter desktop client:
./build --server --agent --output "/opt/galaxy/runtime"
```

On Windows, for example:

```cmd
build.exe --server --output "D:\Galaxy Runtime"
```

Paths with spaces are supported. A relative destination is resolved from the builder's current working directory. The selected folder receives the complete multi-file runtime bundle; move or copy the whole folder together. The build does not copy `.env`, databases, logs, or cache from `.galaxy/server/`; the program creates runtime data folders when needed. Add `.env` to the selected folder yourself or set credentials from the desktop Environment page. Direct Python source runs continue to use `.galaxy/server/`.

---

## 4. Running the Desktop Bundle and Runtime

Once the one-command build finishes, the desktop release bundle and the three-executable server/CLI runtime are in `build/`:

### Linux / macOS:
```bash
# Run backend server & interactive terminal agent:
./build/server/"Galaxy Runtime"

# 2. Or launch the Flutter desktop client:
./build/galaxy
```

### Windows:
```cmd
:: Run backend server & interactive terminal agent:
"build\server\Galaxy Runtime.exe"

:: 2. Or launch the Flutter desktop client:
build\galaxy.exe
```

---

## 5. Verification & Health Check

Verify that the backend server is operating properly:

```bash
# Query health endpoint
curl http://127.0.0.1:8000/server/health
```

Expected output:
```json
{"Status": 200, "Message": "AI Agent Server Health Is Good."}
```

---

## 🔗 Cross-Document Reference
- [Configuration Guide](configuration.md) — Configuring environment variables and ports
- [Build Guide](build.md) — Build flags (`--server`, `--agent`, `--output`) and packaging details
- [CLI Reference](cli.md) — Command line arguments for `startGalaxy`
- [Troubleshooting](troubleshooting.md) — Resolving missing packages or compiler errors
