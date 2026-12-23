# Galaxy AI Installer

Standalone Flutter desktop installer project for Windows, Linux, and macOS. Windows currently has the complete signed-release install/repair/uninstall flow. Linux/macOS can build the shared UI, but their platform-specific install flows and one-file packagers are not implemented. See the root [Installer Guide](../docs/installer.md) for the supported platform matrix, signing setup, release assets, and build steps.

The cross-platform display name is **Galaxy Installer**. The default destination is the user's home directory with a `.galaxy` folder name. The internal Flutter package and executable slug is `galaxy_installer`; the macOS/Linux application ID is `com.aurionproducts.galaxy.installer`. Windows, macOS, Linux, and web icons are generated from `assets/brand/app_logo.png`.

## Source layout

- `lib/app/` contains the app root and shared theme.
- `lib/features/installer/application/` coordinates the install flow and release work.
- `lib/features/installer/data/` handles GitHub release lookup and Windows payload operations.
- `lib/features/installer/domain/` contains installer errors and shared rules.
- `lib/features/installer/presentation/` contains the installer flow shell and step screens.
- `lib/features/installer/presentation/widgets/` contains reusable installer UI and the folder browser.
- `lib/main.dart` starts the app.

## Local development

From this directory, install Flutter dependencies, regenerate platform icons after replacing the source logo if needed, and run the desktop target supported by the current machine:

```powershell
flutter pub get
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tooling/generate-icons.ps1
flutter run -d windows
```

Use `flutter run -d linux` or `flutter run -d macos` on those platforms. Replace `assets/brand/app_logo.png` with the final square app icon, then run `tooling/generate-icons.ps1` on Windows to refresh all platform icon assets. The installer hero uses `assets/brand/galaxy-hero-banner.png`. Release builds should be generated on matching GitHub Actions runners.

## Signing configuration

`tools/installer/generate_sha256.cpp` is the repository's OpenSSL 3 Ed25519 key-pair generator (the filename is historical; it does not hash ZIP files). Its custom compile and run steps are in [the build guide](../docs/build.md#installer-release-signing-key-generator). Keep generated private keys outside Git. The installer still verifies the ZIP using GitHub's asset SHA-256 digest; signed release-manifest verification is not integrated yet.

## Windows release asset contract

- Publish one Windows `.zip` asset in a stable GitHub Release. Include `windows` in its filename when the release contains assets for multiple platforms.
- The ZIP must contain exactly one `Galaxy_AI_Agent.exe` and the complete Flutter/server runtime bundle. The installer preserves the ZIP's folder structure, including a top-level `build/` wrapper if the release has one. Before changing the selected install, it verifies that `server/` contains `Galaxy Server.exe`, `Galaxy Runtime.exe`, and `Galaxy CLI.exe`; flattened or incomplete release ZIPs are rejected with a clear error.
- For the current builder output, `Galaxy_AI_Agent.exe`, `data/`, Flutter DLLs, and `server/` belong together at the same package root; the `server/` directory itself keeps its `assets/`, `lib/`, `share/`, and `static/` contents.
- The GitHub Releases API must return a valid `sha256:` digest for the ZIP. The installer rejects a missing digest, a mismatch, unsafe archive paths, or a ZIP without the desktop executable.
- The installer currently uses the latest stable release; drafts and prereleases are not selected by GitHub's `/releases/latest` endpoint.
- A successful Windows install writes `%LOCALAPPDATA%\GalaxyInstaller\install.json` with the install path, desktop executable relative path, and release version. It also places the same installer executable in that per-user folder and creates a Start Menu `Uninstall Galaxy AI` shortcut that launches it with `--uninstall`.
- Uninstall reads and validates that manifest and matching `.galaxy-install.json` ownership marker, verifies the recorded desktop/server files before deleting anything, and removes only entries at the recorded install root. `.env`, `databases/`, `logs/`, and `cache/` are preserved; the install folder remains if any of those user-data entries remain. The uninstall flow always asks for confirmation.
- On launch, the installer checks the manifest and expected desktop/server files, then offers **Install / Repair** and **Uninstall**. An existing healthy or legacy Galaxy folder offers Repair; repair clears only managed application files and refreshes them from the verified release while preserving user data. If no installation exists, selecting Uninstall explains that and provides a direct route to Install. An unrelated non-empty destination is rejected instead of overwritten.
