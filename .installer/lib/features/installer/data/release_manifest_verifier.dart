import 'dart:convert';

import 'package:cryptography/cryptography.dart';

import '../domain/installer_exception.dart';

class VerifiedReleaseManifest {
  final String version;
  final String assetName;
  final String sha256;

  const VerifiedReleaseManifest({
    required this.version,
    required this.assetName,
    required this.sha256,
  });
}

class ReleaseManifestVerifier {
  static const publicKeyHex = String.fromEnvironment(
    'GALAXY_INSTALLER_SIGNING_PUBLIC_KEY',
  );
  static const expectedKeyId = String.fromEnvironment(
    'GALAXY_INSTALLER_SIGNING_KEY_ID',
    defaultValue: 'galaxy-release-v1',
  );
  static final _signatureAlgorithm = Ed25519();

  final String configuredPublicKeyHex;
  final String configuredKeyId;

  ReleaseManifestVerifier({String? publicKeyHex, String? keyId})
    : configuredPublicKeyHex = publicKeyHex ?? ReleaseManifestVerifier.publicKeyHex,
      configuredKeyId = keyId ?? ReleaseManifestVerifier.expectedKeyId;

  Future<VerifiedReleaseManifest> verify(String manifestText, String signatureHex) async {
    final publicBytes = _decodeHex(configuredPublicKeyHex, expectedLength: 32);
    final signatureBytes = _decodeHex(signatureHex.trim(), expectedLength: 64);
    if (configuredKeyId.trim().isEmpty) {
      throw const InstallerException('This installer cannot verify the release right now. Please download a fresh installer from the official Galaxy source.');
    }

    final Object? decoded;
    try {
      decoded = jsonDecode(manifestText);
    } on FormatException {
      throw const InstallerException('Galaxy release information could not be verified. Please try again later.');
    }
    if (decoded is! Map<String, dynamic>) {
      throw const InstallerException('Galaxy release information could not be verified. Please try again later.');
    }
    if (decoded['key_id'] != configuredKeyId) {
      throw const InstallerException('This release could not be verified by this installer. Please download a fresh installer from the official Galaxy source.');
    }
    final version = decoded['version'];
    final assetName = decoded['asset'];
    final digest = decoded['sha256'];
    if (version is! String || version.trim().isEmpty ||
        assetName is! String || assetName.trim().isEmpty ||
        digest is! String || !RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(digest)) {
      throw const InstallerException('Galaxy release information is incomplete. Please try again later.');
    }

    final key = SimplePublicKey(publicBytes, type: KeyPairType.ed25519);
    final message = utf8.encode(manifestText);
    final signature = Signature(signatureBytes, publicKey: key);
    if (!await _signatureAlgorithm.verify(message, signature: signature)) {
      throw const InstallerException('The release could not pass its security check. Nothing was installed. Please download it again later.');
    }
    return VerifiedReleaseManifest(
      version: version,
      assetName: assetName,
      sha256: digest.toLowerCase(),
    );
  }

  List<int> _decodeHex(String value, {required int expectedLength}) {
    if (value.length != expectedLength * 2 || !RegExp(r'^[a-fA-F0-9]+$').hasMatch(value)) {
      throw const InstallerException('The release could not pass its security check. Nothing was installed. Please download a fresh installer from the official Galaxy source.');
    }
    return [for (var index = 0; index < value.length; index += 2)
      int.parse(value.substring(index, index + 2), radix: 16)];
  }
}
