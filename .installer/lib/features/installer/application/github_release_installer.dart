import 'dart:io';
import 'dart:convert';

import '../data/github_release_repository.dart';
import '../data/installer_state_repository.dart';
import '../data/windows_release_payload.dart';
import '../data/release_manifest_verifier.dart';
import '../domain/installer_exception.dart';

class InstalledRelease {
  final String version;
  final String destination;

  const InstalledRelease({required this.version, required this.destination});
}

/// Coordinates release lookup, download verification, staging, and install.
class GithubReleaseInstaller {
  final GithubReleaseRepository _releases;
  final WindowsReleasePayload _payload;

  GithubReleaseInstaller({
    GithubReleaseRepository? releases,
    WindowsReleasePayload? payload,
  }) : _releases = releases ?? GithubReleaseRepository(),
       _payload = payload ?? WindowsReleasePayload();

  Future<InstalledRelease> installForCurrentPlatform({
    required String destination,
    required bool repairExisting,
    String? repairInstallId,
    required bool desktopShortcut,
    required bool startMenuShortcut,
    required InstallProgressCallback onProgress,
  }) async {
    if (Platform.isWindows) {
      return installWindows(
        destination: destination,
        repairExisting: repairExisting,
        repairInstallId: repairInstallId,
        desktopShortcut: desktopShortcut,
        startMenuShortcut: startMenuShortcut,
        onProgress: onProgress,
      );
    }
    final platformName = Platform.isLinux ? 'Linux' : Platform.isMacOS ? 'macOS' : Platform.operatingSystem;
    throw InstallerException('$platformName installer support is coming soon. Galaxy is not installed; no files were changed.');
  }

  Future<InstalledRelease> installWindows({
    required String destination,
    required bool repairExisting,
    String? repairInstallId,
    required bool desktopShortcut,
    required bool startMenuShortcut,
    required InstallProgressCallback onProgress,
  }) async {
    if (!Platform.isWindows) {
      throw const InstallerException(
        'The Windows release is available now. This device needs its own platform release.',
      );
    }
    final targetPath = destination.trim();
    if (targetPath.isEmpty) {
      throw const InstallerException('Choose an install location first.');
    }

    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 25);
    final temporary = await Directory.systemTemp.createTemp(
      'galaxy-installer-',
    );
    try {
      onProgress('Checking the latest Galaxy release', .04);
      final release = await _releases.latestWindowsRelease(client);
      onProgress('Verifying the signed release manifest', .06);
      final manifestText = await _downloadText(client, release.manifest.downloadUri);
      final signatureText = await _downloadText(client, release.signature.downloadUri);
      final verifiedManifest = await ReleaseManifestVerifier().verify(manifestText, signatureText);
      if (verifiedManifest.version != release.version) {
        throw const InstallerException('This release could not be verified. Please try again later or contact the person who provided this installer.');
      }
      if (verifiedManifest.assetName != release.windowsZip.name) {
        throw const InstallerException('The downloaded release information does not match. Please try again later or contact the person who provided this installer.');
      }
      if (verifiedManifest.sha256 != release.windowsZip.sha256) {
        throw const InstallerException('The release download failed its safety check. Nothing was installed. Please try again later.');
      }
      final archive = await _payload.downloadAndVerify(
        client,
        release.windowsZip,
        temporary,
        onProgress,
      );

      final staging = Directory(
        '${temporary.path}${Platform.pathSeparator}staged',
      );
      onProgress('Checking and unpacking the Windows release', .88);
      final package = await _payload.extractAndFindDesktop(staging, archive);
      final installDirectory = Directory(targetPath).absolute;
      await _payload.install(
        package,
        destination: installDirectory,
        repairExisting: repairExisting,
        repairInstallId: repairInstallId,
        desktopShortcut: desktopShortcut,
        startMenuShortcut: startMenuShortcut,
        onProgress: onProgress,
      );
      await InstallerStateRepository().register(
        installPath: installDirectory.path,
        desktopExecutableRelativePath: package.desktopExecutableRelativePath,
        version: release.version,
      );

      onProgress('Galaxy AI is installed', 1);
      return InstalledRelease(
        version: release.version,
        destination: installDirectory.path,
      );
    } finally {
      client.close(force: true);
      try {
        await temporary.delete(recursive: true);
      } on FileSystemException {
        // Temporary cleanup must not hide the actual install result.
      }
    }
  }

  Future<String> _downloadText(HttpClient client, Uri uri) async {
    final request = await client.getUrl(uri);
    request.headers.set(HttpHeaders.userAgentHeader, 'Galaxy-Installer');
    final response = await request.close().timeout(const Duration(seconds: 35));
    if (response.statusCode != HttpStatus.ok) throw const InstallerException('Could not download the signed release manifest.');
    final bytes = await response.fold<List<int>>([], (all, part) => all..addAll(part));
    if (bytes.isEmpty || bytes.length > 64 * 1024) throw const InstallerException('Signed release metadata is empty or too large.');
    return utf8.decode(bytes, allowMalformed: false);
  }
}
