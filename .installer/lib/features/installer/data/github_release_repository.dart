import 'dart:convert';
import 'dart:io';

import '../domain/installer_exception.dart';

class GithubReleaseAsset {
  final String name;
  final Uri downloadUri;
  final int size;
  final String sha256;

  const GithubReleaseAsset({
    required this.name,
    required this.downloadUri,
    required this.size,
    required this.sha256,
  });
}

class GithubRelease {
  final String version;
  final GithubReleaseAsset windowsZip;
  final GithubReleaseAsset manifest;
  final GithubReleaseAsset signature;

  const GithubRelease({required this.version, required this.windowsZip, required this.manifest, required this.signature});
}

class GithubReleaseRepository {
  static final _latestReleaseUri = Uri.https(
    'api.github.com',
    '/repos/AurionSoftwaresDev/Galaxy-AI-Agent/releases',
    {'per_page': '100'},
  );
  static const _maxAssetBytes = 8 * 1024 * 1024 * 1024;

  Uri get releasesUri => _latestReleaseUri;

  Future<GithubRelease> latestWindowsRelease(HttpClient client) async {
    final request = await client.getUrl(_latestReleaseUri);
    request.headers.set(
      HttpHeaders.acceptHeader,
      'application/vnd.github+json',
    );
    request.headers.set(HttpHeaders.userAgentHeader, 'Galaxy-Installer');
    request.headers.set('X-GitHub-Api-Version', '2022-11-28');
    final response = await request.close().timeout(const Duration(seconds: 35));
    final body = await utf8.decoder.bind(response).join();
    if (response.statusCode != HttpStatus.ok) {
      if (response.statusCode == HttpStatus.notFound) {
        throw const InstallerException(
          'A Galaxy release is not available right now. Please try again later.',
        );
      }
      throw const InstallerException(
        'Could not check for a Galaxy release. Check your internet connection and try again.',
      );
    }
    final value = jsonDecode(body);
    if (value is! List) {
      throw const InstallerException(
        'Galaxy release information could not be read. Please try again later.',
      );
    }
    return selectCompleteRelease(value);
  }

  GithubRelease selectCompleteRelease(Object? rawReleases) {
    if (rawReleases is! List) {
      throw const InstallerException('Galaxy release information could not be read. Please try again later.');
    }
    for (final rawRelease in rawReleases.whereType<Map<String, dynamic>>()) {
      if (rawRelease['draft'] == true || rawRelease['prerelease'] == true) continue;
      final version = (rawRelease['tag_name'] as String?)?.trim();
      if (version == null || version.isEmpty) continue;
      final assets = rawRelease['assets'];
      try {
        final windowsZip = selectWindowsZip(assets);
        final manifestAsset = _assetNamed(assets, 'galaxy-release-manifest.json');
        final signatureAsset = _assetNamed(assets, 'galaxy-release-manifest.sig');
        return GithubRelease(version: version, windowsZip: windowsZip, manifest: manifestAsset, signature: signatureAsset);
      } on InstallerException {
        // A release can contain only the installer EXE or source archive.
        // Skip it and find the newest release with the complete app payload.
      }
    }
    throw const InstallerException('A Galaxy Windows release is not available right now. Please try again later.');
  }

  GithubReleaseAsset _assetNamed(Object? rawAssets, String expectedName) {
    if (rawAssets is! List) throw const InstallerException('Galaxy’s release information is incomplete. Please try again later or contact the person who provided this installer.');
    final found = rawAssets.whereType<Map<String, dynamic>>().where((asset) => asset['name'] == expectedName).toList();
    if (found.length != 1) throw const InstallerException('Galaxy’s release information is incomplete. Please try again later or contact the person who provided this installer.');
    final value = found.single;
    final name = value['name'];
    final url = value['browser_download_url'];
    final size = value['size'];
    if (name is! String || url is! String || size is! num || size <= 0 || size > 1024 * 1024) {
      throw const InstallerException('Galaxy’s release information could not be read. Please try again later.');
    }
    final uri = Uri.tryParse(url);
    if (uri == null || uri.scheme != 'https' || uri.host != 'github.com') {
      throw const InstallerException('Galaxy’s release download link could not be verified. Please try again later.');
    }
    return GithubReleaseAsset(name: name, downloadUri: uri, size: size.toInt(), sha256: '');
  }

  GithubReleaseAsset selectWindowsZip(Object? rawAssets) {
    if (rawAssets is! List) {
      throw const InstallerException(
        'A Galaxy download is not available right now. Please try again later.',
      );
    }
    final assets = rawAssets.whereType<Map<String, dynamic>>().toList();
    // Ignore GitHub's automatically generated source archives. Select an
    // explicitly named Windows bundle first; otherwise accept the project's
    // established Galaxy AI Agent ZIP naming convention.
    final releaseZips = assets.where((asset) {
      final name = (asset['name'] as String? ?? '').toLowerCase();
      return name.endsWith('.zip') &&
          !name.startsWith('source code') &&
          !name.startsWith('galaxy-ai-agent-source');
    }).toList();
    final explicitlyWindows = releaseZips.where((asset) {
      final name = (asset['name'] as String? ?? '').toLowerCase();
      return name.contains('windows') || name.contains('win-x64') || name.contains('win-x86');
    }).toList();
    final galaxyBundle = releaseZips.where((asset) {
      final name = (asset['name'] as String? ?? '').toLowerCase();
      return name.startsWith('galaxy.ai.agent.') ||
          (name.startsWith('galaxy-ai-agent-') && !name.contains('source')) ||
          name.startsWith('galaxy ai agent ');
    }).toList();
    final candidates = galaxyBundle.length == 1
        ? galaxyBundle
        : explicitlyWindows.length == 1
        ? explicitlyWindows
        : explicitlyWindows.isNotEmpty
        ? explicitlyWindows
        : releaseZips;
    if (candidates.length != 1) {
      throw const InstallerException(
        'A Windows download is not available right now. Please try again later or contact the person who provided this installer.',
      );
    }
    final asset = candidates.single;
    final name = asset['name'];
    final url = asset['browser_download_url'];
    final size = asset['size'];
    final digest = _parseSha256(asset['digest']);
    if (name is! String || url is! String || size is! num) {
      throw const InstallerException(
        'The Windows download information could not be read. Please try again later.',
      );
    }
    if (digest == null) {
      throw const InstallerException(
        'The Windows download could not pass its safety check. Nothing was installed. Please try again later.',
      );
    }
    final uri = Uri.tryParse(url);
    if (uri == null || uri.scheme != 'https' || uri.host != 'github.com') {
      throw const InstallerException(
        'The Windows download link could not be verified. Please try again later.',
      );
    }
    if (size <= 0 || size > _maxAssetBytes) {
      throw const InstallerException(
        'The Windows download size looks invalid. Please try again later or contact the person who provided this installer.',
      );
    }
    return GithubReleaseAsset(
      name: name,
      downloadUri: uri,
      size: size.toInt(),
      sha256: digest,
    );
  }

  String? _parseSha256(Object? rawDigest) {
    if (rawDigest is! String) return null;
    final digest = rawDigest.startsWith('sha256:')
        ? rawDigest.substring('sha256:'.length)
        : rawDigest;
    return RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(digest)
        ? digest.toLowerCase()
        : null;
  }
}
