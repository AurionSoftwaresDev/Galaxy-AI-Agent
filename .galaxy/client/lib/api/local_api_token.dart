import 'dart:convert';
import 'dart:io';
import 'dart:math';

/// Shares a per-user secret with the local Python backend without putting it
/// in process arguments, logs, or the settings UI.
class LocalApiToken {
  static String loadOrCreate() {
    final home = Platform.environment['USERPROFILE'] ??
        Platform.environment['HOME'];
    if (home == null || home.trim().isEmpty) {
      throw const FileSystemException('Could not locate the current user profile.');
    }
    final path = [home, '.galaxy', 'local-api-token']
        .join(Platform.pathSeparator);
    final file = File(path);
    file.parent.createSync(recursive: true);

    try {
      file.createSync(exclusive: true);
      final random = Random.secure();
      final bytes = List<int>.generate(48, (_) => random.nextInt(256));
      final token = base64Url.encode(bytes).replaceAll('=', '');
      file.writeAsStringSync(token, flush: true);
      return token;
    } on FileSystemException {
      if (!file.existsSync()) rethrow;
      final token = file.readAsStringSync().trim();
      if (token.length < 40) {
        throw const FileSystemException('The Galaxy local API token is invalid.');
      }
      return token;
    }
  }
}
