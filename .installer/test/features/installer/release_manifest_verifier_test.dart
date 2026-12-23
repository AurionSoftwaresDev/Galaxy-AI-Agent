import 'dart:convert';

import 'package:cryptography/cryptography.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:galaxy_installer/features/installer/data/release_manifest_verifier.dart';
import 'package:galaxy_installer/features/installer/domain/installer_exception.dart';

void main() {
  test('rejects a release when the installer public key is not configured', () async {
    if (ReleaseManifestVerifier.publicKeyHex.isNotEmpty) return;
    expect(
      () => ReleaseManifestVerifier().verify(
        '{"key_id":"galaxy-release-v1","version":"v1.0.0","asset":"windows.zip","sha256":"${'a' * 64}"}',
        '00' * 64,
      ),
      throwsA(isA<InstallerException>()),
    );
  });

  test('accepts a raw-hex Ed25519 signature and rejects tampering', () async {
    final algorithm = Ed25519();
    final pair = await algorithm.newKeyPairFromSeed(List<int>.filled(32, 7));
    final publicKey = await pair.extractPublicKey();
    final manifest = jsonEncode({
      'key_id': 'test-key-v1',
      'version': 'v1.2.3',
      'asset': 'Galaxy-Windows.zip',
      'sha256': 'a' * 64,
    });
    final signature = await algorithm.sign(utf8.encode(manifest), keyPair: pair);
    String hex(List<int> bytes) => bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
    final verifier = ReleaseManifestVerifier(publicKeyHex: hex(publicKey.bytes), keyId: 'test-key-v1');
    final verified = await verifier.verify(manifest, hex(signature.bytes));
    expect(verified.assetName, 'Galaxy-Windows.zip');
    expect(verified.sha256, 'a' * 64);
    await expectLater(
      verifier.verify(manifest.replaceFirst('v1.2.3', 'v1.2.4'), hex(signature.bytes)),
      throwsA(isA<InstallerException>()),
    );
    await expectLater(
      ReleaseManifestVerifier(publicKeyHex: hex(publicKey.bytes), keyId: 'wrong-key').verify(manifest, hex(signature.bytes)),
      throwsA(isA<InstallerException>()),
    );
  });
}
