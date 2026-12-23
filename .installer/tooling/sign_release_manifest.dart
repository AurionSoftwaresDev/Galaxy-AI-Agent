import 'dart:convert';
import 'dart:io';

import 'package:cryptography/cryptography.dart';

Future<void> main(List<String> args) async {
  if (args.length < 2 || args.length > 3) {
    stderr.writeln('Usage: dart run tooling/sign_release_manifest.dart <version> <local-windows-zip> [release-asset-name]');
    exitCode = 2;
    return;
  }
  final localEnv = await _readLocalEnv();
  final privateHex = (Platform.environment['GALAXY_INSTALLER_SIGNING_PRIVATE_KEY'] ??
          localEnv['GALAXY_INSTALLER_SIGNING_PRIVATE_KEY'] ?? '')
      .trim();
  final keyId = (Platform.environment['GALAXY_INSTALLER_SIGNING_KEY_ID'] ??
          localEnv['GALAXY_INSTALLER_SIGNING_KEY_ID'] ?? '')
      .trim();
  final privateBytes = _hex(privateHex, 32);
  if (privateBytes == null || keyId.isEmpty) {
    stderr.writeln('Signing failed closed: provide a 32-byte raw-hex private key and key ID in the environment.');
    exitCode = 1;
    return;
  }
  final archive = File(args[1]);
  if (!await archive.exists()) {
    stderr.writeln('Windows release ZIP not found.');
    exitCode = 1;
    return;
  }
  final assetName = args.length == 3 ? args[2].trim() : archive.uri.pathSegments.last;
  if (assetName.isEmpty || !assetName.toLowerCase().endsWith('.zip') ||
      assetName.contains('/') || assetName.contains('\\')) {
    stderr.writeln('Release asset name must be a plain .zip filename.');
    exitCode = 2;
    return;
  }
  final digest = await Sha256().hash(await archive.readAsBytes());
  final manifest = jsonEncode({
    'key_id': keyId,
    'version': args[0],
    'asset': assetName,
    'sha256': digest.bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join(),
  });
  final keyPair = await Ed25519().newKeyPairFromSeed(privateBytes);
  final signature = await Ed25519().sign(utf8.encode(manifest), keyPair: keyPair);
  final outputDir = archive.parent;
  await File('${outputDir.path}${Platform.pathSeparator}galaxy-release-manifest.json').writeAsString(manifest);
  await File('${outputDir.path}${Platform.pathSeparator}galaxy-release-manifest.sig').writeAsString(
    signature.bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join(),
  );
  stdout.writeln('Signed release manifest created for ${archive.uri.pathSegments.last}.');
}

Future<Map<String, String>> _readLocalEnv() async {
  final file = File('${Directory.current.path}${Platform.pathSeparator}.env');
  if (!await file.exists()) return const {};
  final result = <String, String>{};
  for (var line in await file.readAsLines()) {
    line = line.trim().replaceFirst('\uFEFF', '');
    if (line.isEmpty || line.startsWith('#')) continue;
    if (line.startsWith('export ')) line = line.substring(7).trim();
    final separator = line.indexOf('=');
    if (separator < 1) continue;
    final key = line.substring(0, separator).trim();
    if (key != 'GALAXY_INSTALLER_SIGNING_PRIVATE_KEY' &&
        key != 'GALAXY_INSTALLER_SIGNING_KEY_ID') {
      continue;
    }
    result[key] = line.substring(separator + 1).trim().replaceAll(RegExp(r'''^['"]|['"]$'''), '');
  }
  return result;
}

List<int>? _hex(String value, int byteCount) {
  if (value.length != byteCount * 2 || !RegExp(r'^[a-fA-F0-9]+$').hasMatch(value)) return null;
  return [for (var i = 0; i < value.length; i += 2) int.parse(value.substring(i, i + 2), radix: 16)];
}
