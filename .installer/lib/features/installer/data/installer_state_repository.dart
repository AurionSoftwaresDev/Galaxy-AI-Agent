import 'dart:convert';
import 'dart:io';
import 'dart:math';

import '../domain/installer_exception.dart';

class InstalledGalaxy {
  final String installPath;
  final String desktopExecutableRelativePath;
  final String version;
  final String installId;

  const InstalledGalaxy({
    required this.installPath,
    required this.desktopExecutableRelativePath,
    required this.version,
    required this.installId,
  });
}

class InstallerStateRepository {
  static const _stateFolderName = 'GalaxyInstaller';
  static const _manifestName = 'install.json';
  static const _uninstallerName = 'GalaxyUninstaller.exe';
  static const _preservedData = {'.env', 'databases', 'logs', 'cache'};

  Directory get _stateDirectory {
    final localAppData = Platform.environment['LOCALAPPDATA'];
    if (localAppData == null || localAppData.trim().isEmpty) {
      throw const InstallerException(
        'Windows could not locate your local application data folder.',
      );
    }
    return Directory('$localAppData${Platform.pathSeparator}$_stateFolderName');
  }

  File get _manifest =>
      File('${_stateDirectory.path}${Platform.pathSeparator}$_manifestName');

  Future<InstalledGalaxy?> read() async {
    final manifest = _manifest;
    if (!await manifest.exists()) return null;
    try {
      final decoded = jsonDecode(await manifest.readAsString());
      if (decoded is! Map<String, dynamic> ||
          decoded['product'] != 'Galaxy AI Agent' ||
          decoded['schemaVersion'] != 1) {
        throw const FormatException('Unsupported Galaxy install manifest.');
      }
      final path = decoded['installPath'];
      final executable = decoded['desktopExecutableRelativePath'];
      final version = decoded['version'];
      final installId = decoded['installId'];
      if (path is! String ||
          path.trim().isEmpty ||
          executable is! String ||
          !_isSafeRelativePath(executable) ||
          version is! String ||
          installId is! String ||
          !RegExp(r'^[a-f0-9]{64}$').hasMatch(installId)) {
        throw const FormatException('Invalid fields in install manifest.');
      }
      return InstalledGalaxy(
        installPath: Directory(path).absolute.path,
        desktopExecutableRelativePath: executable,
        version: version,
        installId: installId,
      );
    } on Object catch (error) {
      throw InstallerException(
        'The Galaxy install record is invalid. Refusing to remove any files: $error',
      );
    }
  }

  Future<bool> hasInstalledFiles(InstalledGalaxy installed) async {
    final executable = File(
      '${installed.installPath}${Platform.pathSeparator}${installed.desktopExecutableRelativePath}',
    );
    final serverDirectory = Directory(
      '${executable.parent.path}${Platform.pathSeparator}server',
    );
    if (!await executable.exists() || !await serverDirectory.exists()) {
      return false;
    }
    for (final name in [
      'Galaxy Server.exe',
      'Galaxy Runtime.exe',
      'Galaxy CLI.exe',
    ]) {
      if (!await File('${serverDirectory.path}${Platform.pathSeparator}$name')
          .exists()) {
        return false;
      }
    }
    return true;
  }

  Future<bool> hasGalaxyFootprint(InstalledGalaxy installed) async {
    final root = Directory(installed.installPath);
    if (!await root.exists()) return false;
    final desktop = File(
      '${root.path}${Platform.pathSeparator}${installed.desktopExecutableRelativePath}',
    );
    if (!await desktop.exists()) return false;
    final server = Directory(
      '${desktop.parent.path}${Platform.pathSeparator}server',
    );
    return await File(
          '${server.path}${Platform.pathSeparator}Galaxy Server.exe',
        ).exists() ||
        await File('${root.path}${Platform.pathSeparator}Galaxy Server.exe')
            .exists();
  }

  Future<void> register({
    required String installPath,
    required String desktopExecutableRelativePath,
    required String version,
  }) async {
    if (!Platform.isWindows) return;
    if (!_isSafeRelativePath(desktopExecutableRelativePath)) {
      throw const InstallerException(
        'The installed desktop executable path is not safe to record.',
      );
    }

    await _stateDirectory.create(recursive: true);
    final currentExecutable = File(Platform.resolvedExecutable).absolute;
    final uninstaller = File(
      '${_stateDirectory.path}${Platform.pathSeparator}$_uninstallerName',
    );
    if (currentExecutable.path.toLowerCase() !=
        uninstaller.absolute.path.toLowerCase()) {
      await currentExecutable.copy(uninstaller.path);
    }

    final record = <String, Object>{
      'installId': List<int>.generate(
        32,
        (_) => Random.secure().nextInt(256),
      ).map((byte) => byte.toRadixString(16).padLeft(2, '0')).join(),
      'schemaVersion': 1,
      'product': 'Galaxy AI Agent',
      'version': version,
      'installPath': Directory(installPath).absolute.path,
      'desktopExecutableRelativePath': desktopExecutableRelativePath,
      'updatedAtUtc': DateTime.now().toUtc().toIso8601String(),
    };
    final marker = File(
      '${Directory(installPath).absolute.path}${Platform.pathSeparator}.galaxy-install.json',
    );
    await marker.writeAsString(
      jsonEncode({
        'product': 'Galaxy AI Agent',
        'installId': record['installId'],
      }),
      flush: true,
    );
    final temporary = File('${_manifest.path}.tmp');
    await temporary.writeAsString(
      const JsonEncoder.withIndent('  ').convert(record),
      flush: true,
    );
    if (await _manifest.exists()) await _manifest.delete();
    await temporary.rename(_manifest.path);
    await _createUninstallShortcut(uninstaller.path);
  }

  Future<List<String>> uninstall(InstalledGalaxy installed) async {
    final target = Directory(installed.installPath).absolute;
    if (!_isSafeInstallDirectory(target)) {
      throw const InstallerException(
        'The recorded install location is too broad or unsafe. No files were removed.',
      );
    }

    final desktopExecutable = File(
      '${target.path}${Platform.pathSeparator}${installed.desktopExecutableRelativePath}',
    );
    final serverDirectory = Directory(
      '${desktopExecutable.parent.path}${Platform.pathSeparator}server',
    );
    final serverExecutable = File(
      '${serverDirectory.path}${Platform.pathSeparator}Galaxy Server.exe',
    );
    if (!await desktopExecutable.exists() || !await serverExecutable.exists()) {
      throw const InstallerException(
        'The recorded Galaxy app and server were not both found at this location. No files were removed.',
      );
    }
    final marker = File(
      '${target.path}${Platform.pathSeparator}.galaxy-install.json',
    );
    if (!await marker.exists()) {
      throw const InstallerException(
        'This location has no Galaxy ownership marker. No files were removed.',
      );
    }
    final markerValue = jsonDecode(await marker.readAsString());
    if (markerValue is! Map<String, dynamic> ||
        markerValue['product'] != 'Galaxy AI Agent' ||
        markerValue['installId'] != installed.installId) {
      throw const InstallerException(
        'The Galaxy ownership marker does not match the install record. No files were removed.',
      );
    }

    final preserved = <String>[];
    await for (final entity in target.list(followLinks: false)) {
      final name = _entityName(entity);
      if (_preservedData.contains(name.toLowerCase())) {
        preserved.add(name);
        continue;
      }
      await _deleteEntity(entity);
    }

    if (preserved.isEmpty && await target.exists()) {
      await target.delete();
    }
    await _removeUninstallShortcut();
    if (await _manifest.exists()) await _manifest.delete();
    return preserved;
  }

  bool _isSafeRelativePath(String value) {
    if (value.trim().isEmpty || value.contains('\u0000')) return false;
    final normalized = value.replaceAll('\\', '/');
    if (normalized.startsWith('/') ||
        RegExp(r'^[A-Za-z]:').hasMatch(normalized)) {
      return false;
    }
    return normalized
        .split('/')
        .every((part) => part.isNotEmpty && part != '..');
  }

  bool _isSafeInstallDirectory(Directory target) {
    final normalized = target.path.replaceAll('/', '\\').toLowerCase();
    final parent = target.parent.path.replaceAll('/', '\\').toLowerCase();
    if (normalized == parent || normalized.endsWith('\\')) return false;
    if (RegExp(r'^[a-z]:\\?$').hasMatch(normalized)) return false;
    return true;
  }

  String _entityName(FileSystemEntity entity) =>
      entity.uri.pathSegments.lastWhere((segment) => segment.isNotEmpty);

  Future<void> _deleteEntity(FileSystemEntity entity) async {
    if (entity is Link) {
      await entity.delete();
    } else if (entity is Directory) {
      await entity.delete(recursive: true);
    } else if (entity is File) {
      await entity.delete();
    }
  }

  Future<void> _createUninstallShortcut(String uninstaller) async {
    const script = r'''
$ErrorActionPreference = 'Stop'
$programs = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Galaxy AI Agent'
New-Item -ItemType Directory -Force -Path $programs | Out-Null
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path $programs 'Uninstall Galaxy AI.lnk'))
$link.TargetPath = $env:GALAXY_UNINSTALLER
$link.Arguments = '--uninstall'
$link.WorkingDirectory = Split-Path -Parent $env:GALAXY_UNINSTALLER
$link.Save()
''';
    final result = await Process.run(
      'powershell.exe',
      ['-NoProfile', '-NonInteractive', '-STA', '-Command', script],
      environment: {'GALAXY_UNINSTALLER': uninstaller},
    );
    if (result.exitCode != 0) {
      throw InstallerException(
        'Galaxy was installed, but the uninstaller shortcut could not be created: ${result.stderr.toString().trim()}',
      );
    }
  }

  Future<void> _removeUninstallShortcut() async {
    const script = r'''
$path = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Galaxy AI Agent\Uninstall Galaxy AI.lnk'
if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
''';
    await Process.run('powershell.exe', [
      '-NoProfile',
      '-NonInteractive',
      '-Command',
      script,
    ]);
  }
}
