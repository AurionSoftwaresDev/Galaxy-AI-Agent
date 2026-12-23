# Installer packaging

One-file packaging is grouped by target platform. Each platform has its own build script and notes, while generated release files go under the matching folder in `build/installers/`.

```text
tools/packaging/
  windows/
    Build-Galaxy-Installer.bat
    Build-SingleFileBundle.ps1
    single-file-launcher/
      GalaxySingleFileLauncher.cpp
    README.md
  linux/       # reserved for the Linux one-file packager
  macos/       # reserved for the macOS one-file packager

build/installers/
  windows/
  linux/
  macos/
```

Build details and prerequisites for Windows are in [windows/README.md](windows/README.md). Linux and macOS scripts can be added in their platform folders without changing the Windows launcher.
