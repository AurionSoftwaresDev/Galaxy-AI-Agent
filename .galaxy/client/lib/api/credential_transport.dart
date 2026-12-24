import 'dart:convert';

import 'package:cryptography/cryptography.dart';

/// Encrypts credential payloads before they enter the local HTTP request body.
class CredentialTransport {
  static const _aadPrefix = 'galaxy-local-credential-transport-v1:';
  static final _algorithm = AesGcm.with256bits();

  static Future<Map<String, String>> encrypt(
    String token,
    Map<String, Object?> value,
  ) async {
    final key = await _key(token);
    final nonce = _algorithm.newNonce();
    final box = await _algorithm.encrypt(
      utf8.encode(jsonEncode(value)),
      secretKey: key,
      nonce: nonce,
      aad: utf8.encode('${_aadPrefix}request'),
    );
    return {
      'nonce': base64Encode(nonce),
      'ciphertext': base64Encode([...box.cipherText, ...box.mac.bytes]),
    };
  }

  static Future<Map<String, dynamic>> decryptResponse(
    String token,
    Map<String, dynamic> envelope,
  ) async {
    final nonce = base64Decode(envelope['nonce'] as String);
    final combined = base64Decode(envelope['ciphertext'] as String);
    if (nonce.length != 12 || combined.length < 16) {
      throw const FormatException('Invalid encrypted credential response.');
    }
    final box = SecretBox(
      combined.sublist(0, combined.length - 16),
      nonce: nonce,
      mac: Mac(combined.sublist(combined.length - 16)),
    );
    final clear = await _algorithm.decrypt(
      box,
      secretKey: await _key(token),
      aad: utf8.encode('${_aadPrefix}response'),
    );
    final decoded = jsonDecode(utf8.decode(clear));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Invalid encrypted credential response.');
    }
    return decoded;
  }

  static Future<SecretKey> _key(String token) async {
    final digest = await Sha256().hash(
      utf8.encode('galaxy-credential-transport-v1\u0000$token'),
    );
    return SecretKey(digest.bytes);
  }
}
