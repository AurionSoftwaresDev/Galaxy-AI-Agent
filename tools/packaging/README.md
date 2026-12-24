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
  linux/
    Build-Galaxy-Installer.sh
    Build-SingleFileBundle.sh
  macos/
    Build-Galaxy-Installer.sh
    Build-SingleFileBundle.sh

build/installers/
  windows/
  linux/
  macos/
```

Windows details are in [windows/README.md](windows/README.md). Linux and macOS full-build scripts compile the Flutter app and then package that platform's release bundle as one shell launcher with an appended, path-preserving archive. Each script must run on its matching OS. Outputs go to `build/installers/linux/` and `build/installers/macos/`.
