# Windows one-file installer

`Build-SingleFileBundle.ps1` takes a complete Flutter Windows Release folder and emits one downloadable EXE. It does not edit the Flutter app, the installer source, or the release bundle.

The packager zips the release folder with its relative paths intact, compiles a native Windows launcher with the Visual Studio C++ x64 toolchain, and appends the ZIP plus a length footer to that EXE. Windows PowerShell extracts the embedded payload to `%LOCALAPPDATA%\GalaxyInstallerBundle\<sha256>`, then starts `galaxy_installer.exe` with that folder as its working directory.

For a fresh build, double-click this batch file, or run it from the repository root:

```bat
tools\packaging\windows\Build-Galaxy-Installer.bat
```

It runs `flutter clean`, `flutter pub get`, `flutter build windows --release`, then invokes the PowerShell packager. The batch file is the one-command entry point; the `.ps1` packages an already-built Flutter release. The `.cpp` is the native launcher source compiled automatically by the `.ps1`.

The default source is `.installer/build/windows/x64/runner/Release/`. The output is `build/installers/windows/Galaxy Installer Windows x64.exe`. The Flutter app itself remains named **Galaxy Installer**. Before cleaning/building, the batch checks that the configured public key is exactly 64 hexadecimal characters.

Put `GALAXY_INSTALLER_SIGNING_PUBLIC_KEY` in `.installer/.env` or the process environment for a local build. The batch embeds only that public key and `GALAXY_INSTALLER_SIGNING_KEY_ID` into the Flutter executable. Never put the private key in the installer project or pass it to this build command.

The packager checks `galaxy_installer.exe`, `flutter_windows.dll`, and `data/`, and preserves the rest of the release files. The launcher uses Windows PowerShell for extraction and does not need a separate .NET or 7-Zip install. The resulting distribution is one EXE; Flutter's runtime files are extracted to LocalAppData before startup so normal DLL and asset loading still works.

You can override source and destination paths:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/packaging/windows/Build-SingleFileBundle.ps1 `
  -PayloadDirectory "C:\path\to\installer-release" `
  -OutputPath "C:\path\to\Galaxy Installer Windows x86.exe"
```
