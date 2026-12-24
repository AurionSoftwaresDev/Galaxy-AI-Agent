# Galaxy Installer Guide

> **Galaxy AI Documentation Hub**: [🏠 Root README / Master Index](../README.md) • [📂 Docs Directory](./)

This guide describes the standalone Flutter installer, its Windows release flow, signed release metadata, and the current Linux/macOS support boundary.

## Current platform support

| Platform | Installer UI | Install/repair flow | One-file package |
|---|---|---|---|
| Windows x64 | Available | Available | Available as an EXE |
| Linux | Flutter project can build/run | Not implemented; install action reports that support is coming | Packaging script added; must be built/tested on Linux |
| macOS | Flutter project can build/run | Not implemented; install action reports that support is coming | Packaging script added; must be built/tested on macOS |

The installer detects the host platform when opened. The Windows flow runs only on Windows. Linux and macOS do not download or modify files yet; they receive a clear unsupported-flow message. One-file packaging scripts now exist for Linux and macOS, but have not yet been exercised on matching hosts. Building the shared Flutter UI or packaging a launcher does not complete those install flows.

## Windows user flow

1. The installer checks for an existing Galaxy install and offers Install/Repair or Uninstall.
2. Install/Repair fetches the latest stable GitHub release for `AurionSoftwaresDev/Galaxy-AI-Agent`.
3. It requires exactly one Windows ZIP, one `galaxy-release-manifest.json`, and one `galaxy-release-manifest.sig` asset in that release.
4. It verifies the manifest signature with the embedded Ed25519 public key, checks the signing key ID, and compares release version, ZIP filename, and SHA-256.
5. Only after verification does it download and hash the ZIP, validate archive paths and required payload files, stage the payload, and install/repair it.
6. The default install destination is the user's home folder under `.galaxy`. Existing user data such as `.env`, databases, logs, and cache is preserved during repair/uninstall.

Any missing or mismatched release metadata stops the install before extraction. User-facing messages avoid asking users to repair release assets themselves; they direct users to retry later or contact the installer publisher.

## Release assets and manifest

All three files belong in the same GitHub Release's **Assets** list. The metadata files are separate assets; they do not go inside the ZIP.

| Asset | Purpose |
|---|---|
| Windows release ZIP | Galaxy desktop, server, and runtime payload |
| `galaxy-release-manifest.json` | Signed release version, exact ZIP asset filename, key ID, and ZIP SHA-256 |
| `galaxy-release-manifest.sig` | Detached Ed25519 signature over the manifest's exact UTF-8 bytes, encoded as hex |

The manifest JSON fields are `key_id`, `version`, `asset`, and `sha256`. The ZIP filename and digest must describe the exact ZIP uploaded to the same release. If the release tag, filename, or ZIP contents change, regenerate both metadata assets and replace them together.

### Generate/sign the manifest locally

The signer reads `GALAXY_INSTALLER_SIGNING_PRIVATE_KEY` and `GALAXY_INSTALLER_SIGNING_KEY_ID` from the process environment or `.installer/.env`. The private key must be the raw 32-byte Ed25519 seed encoded as 64 hexadecimal characters; PEM is not accepted.

From `.installer`, pass the GitHub release tag, local ZIP path, and exact uploaded ZIP asset name:

```powershell
dart run tooling/sign_release_manifest.dart v1.4 `
  "..\releases\Galaxy AI Agent V1.0.0.zip" `
  "Galaxy.AI.Agent.V1.0.0.zip"
```

The command writes `galaxy-release-manifest.json` and `galaxy-release-manifest.sig` beside the local ZIP. Upload those two files with the ZIP to the same GitHub Release. The version argument must equal the GitHub release tag exactly, including its `v` prefix.

### GitHub Actions signing

Store the private key as the Actions secret `GALAXY_INSTALLER_SIGNING_PRIVATE_KEY`. Supply `GALAXY_INSTALLER_SIGNING_KEY_ID` as a repository variable or workflow value. Invoke the same Dart signer with the release tag and built ZIP path. Do not upload the private key, put it in the ZIP, or embed it in an installer build. The public key is not secret and is embedded in the installer executable at build time.

## Build the Windows installer

From the repository root, run:

```bat
tools\packaging\windows\Build-Galaxy-Installer.bat
```

The batch validates the configured raw-hex public key, runs Flutter clean/package resolution/release build, then invokes the one-file packager. Output:

```text
build/installers/windows/Galaxy Installer Windows x64.exe
```

The Flutter installer app is named **Galaxy Installer**. The `.bat` is the full clean-build entry point, the `.ps1` packages an existing Flutter release folder, and the `.cpp` is the native launcher source compiled by the PowerShell packager. Details: [Windows one-file packaging](../tools/packaging/windows/README.md).

The one-file EXE extracts its bundled Flutter release files under `%LOCALAPPDATA%\GalaxyInstallerBundle\<payload-sha256>` and launches the unchanged Flutter app there. It is a single downloadable file, not an in-memory Flutter executable.

### Linux and macOS packaging commands

Run these on the matching operating system with its native Flutter SDK on `PATH` (Linux must not use a Windows SDK mounted under `/mnt/c`):

```bash
bash tools/packaging/linux/Build-Galaxy-Installer.sh
bash tools/packaging/macos/Build-Galaxy-Installer.sh
```

Linux outputs `build/installers/linux/Galaxy-Installer-Linux-x64.run`; macOS outputs `build/installers/macos/Galaxy-Installer-macOS-universal.command`. Each launcher unpacks the Flutter runtime into a per-user cache and starts the original app bundle. These are unsigned shell launchers and are not notarized macOS applications; verify and test them on their target OS before publishing. Their payload install flows inside Flutter remain unsupported for now.

## Installer source map

```text
.installer/
  lib/features/installer/
    application/   # platform dispatch and install orchestration
    data/          # GitHub release, signature verification, ZIP/install operations
    domain/        # installer errors and shared rules
    presentation/  # entry, install, review, completion, and uninstall screens
  tooling/
    sign_release_manifest.dart
  windows/         # Windows Flutter runner and version/icon resources
tools/packaging/
  windows/         # clean build batch, one-file packager and native launcher
  linux/           # reserved for Linux packaging implementation
  macos/           # reserved for macOS packaging implementation
build/installers/
  windows/         # generated Windows installer release output
  linux/           # generated Linux output location
  macos/           # generated macOS output location
```

## Security properties and limits

- Raw Ed25519 key material is length/hex checked; the private key is only used by the release signing helper.
- The installer verifies the signature and key ID before comparing the signed release fields and before downloading/extracting the ZIP.
- It then checks the downloaded ZIP against the signed SHA-256 and GitHub's digest.
- Missing metadata, invalid signature, key ID mismatch, version/name/digest mismatch, unsafe ZIP paths, or invalid package layout fails closed.
- Release asset publication and local installation are separate operations. Updating the GitHub release requires replacing the manifest and signature whenever the exact ZIP, version, or key ID changes.

---

See also: [Build & Packaging](build.md) • [Architecture](architecture.md) • [Installation](installation.md) • [Troubleshooting](troubleshooting.md)
