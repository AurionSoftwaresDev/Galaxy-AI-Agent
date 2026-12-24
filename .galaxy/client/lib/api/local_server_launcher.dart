import 'dart:io';

/// Launches the bundled or source-mode backend without attaching a terminal.
class LocalServerLauncher {
  static const _runtimeOverride = 'GALAXY_SERVER_RUNTIME_DIR';

  /// True only when a bundled runtime or the source-mode Python entry point exists.
  static bool get isAvailable => _resolveLaunch() != null;

  /// Starts the packaged CLI or source-mode CLI in a visible terminal.
  static Future<String?> openCli() async {
    final suffix = Platform.isWindows ? '.exe' : '';
    final roots = <String>{};
    var workingDirectory = Directory.current.absolute;
    for (var depth = 0; depth < 12; depth++) {
      roots.add(workingDirectory.path);
      final parent = workingDirectory.parent;
      if (parent.path == workingDirectory.path) break;
      workingDirectory = parent;
    }
    var directory = File(Platform.resolvedExecutable).absolute.parent;
    for (var depth = 0; depth < 12; depth++) {
      roots.add(directory.path);
      final parent = directory.parent;
      if (parent.path == directory.path) break;
      directory = parent;
    }
    for (final root in roots) {
      for (final candidate in [
        _join(root, _join('build', _join('server', 'Galaxy CLI$suffix'))),
        _join(root, _join('server', 'Galaxy CLI$suffix')),
        _join(root, 'Galaxy CLI$suffix'),
      ]) {
        if (!File(candidate).existsSync()) continue;
        try {
          await Process.start(
            candidate,
            const [],
            workingDirectory: File(candidate).parent.path,
            mode: ProcessStartMode.inheritStdio,
          );
          return null;
        } on ProcessException catch (error) {
          return 'Could not start Galaxy CLI: ${error.message}';
        } on FileSystemException catch (error) {
          return 'Could not access Galaxy CLI: ${error.message}';
        }
      }
      final source = _join(root, _join('.galaxy', 'server'));
      final python = Platform.isWindows
          ? _join(source, _join('.venv', _join('Scripts', 'python.exe')))
          : _join(source, _join('.venv', _join('bin', 'python')));
      final entry = File(_join(source, 'main.py'));
      if (File(python).existsSync() && entry.existsSync()) {
        try {
          await Process.start(
            python,
            [entry.path],
            workingDirectory: source,
            mode: ProcessStartMode.inheritStdio,
          );
          return null;
        } on ProcessException catch (error) {
          return 'Could not start source CLI: ${error.message}';
        }
      }
    }
    return 'Galaxy CLI was not found. Build it with scripts/server/buildServer.bat or place Galaxy CLI$suffix beside the server runtime.';
  }

  static Future<bool> start(String baseUrl) async {
    final uri = Uri.tryParse(baseUrl);
    if (uri == null || !_isLoopbackHost(uri.host)) return false;

    final launch = _resolveLaunch();
    if (launch == null) return false;

    try {
      await Process.start(
        launch.executable,
        launch.arguments,
        workingDirectory: launch.workingDirectory,
        mode: ProcessStartMode.detached,
      );
      return true;
    } on ProcessException {
      return false;
    } on FileSystemException {
      return false;
    }
  }

  static bool _isLoopbackHost(String host) =>
      host == 'localhost' || host == '127.0.0.1' || host == '::1';

  static _ServerLaunch? _resolveLaunch() {
    final executableSuffix = Platform.isWindows ? '.exe' : '';
    final launcherNames = [
      'Galaxy Runtime$executableSuffix',
      'server_cli_launcher$executableSuffix',
    ];
    final serverNames = [
      'Galaxy Server$executableSuffix',
      'galaxy_server_runtime$executableSuffix',
    ];

    final override = Platform.environment[_runtimeOverride]?.trim();
    if (override != null && override.isNotEmpty) {
      final overridePath = File(override);
      final overrideDirectory = Directory(override);
      final launch = overridePath.existsSync()
          ? _launchFromFile(overridePath.path, launcherNames, serverNames)
          : overrideDirectory.existsSync()
          ? _launchFromDirectory(
              overrideDirectory.path,
              launcherNames,
              serverNames,
            )
          : null;
      if (launch != null) return launch;
    }

    // Treat the folder that contains the running desktop executable as the
    // packaged runtime root. This keeps the lookup independent of whether the
    // desktop was placed in build/, release/, or a user-selected folder.
    final executableDirectory = File(Platform.resolvedExecutable)
        .absolute
        .parent;
    final roots = <String>{};
    var workingDirectory = Directory.current.absolute;
    for (var depth = 0; depth < 12; depth++) {
      roots.add(workingDirectory.path);
      final parent = workingDirectory.parent;
      if (parent.path == workingDirectory.path) break;
      workingDirectory = parent;
    }
    var directory = executableDirectory;
    for (var depth = 0; depth < 12; depth++) {
      roots.add(directory.path);
      final parent = directory.parent;
      if (parent.path == directory.path) break;
      directory = parent;
    }

    for (final root in roots) {
      for (final candidate in [
        _join(root, _join('build', 'server')),
        _join(root, 'server'),
        root,
      ]) {
        final launch = _launchFromDirectory(
          candidate,
          launcherNames,
          serverNames,
        );
        if (launch != null) return launch;
      }

      final sourceServer = _join(root, _join('.galaxy', 'server'));
      final sourceEntry = File(_join(sourceServer, 'startGalaxy.py'));
      final python = Platform.isWindows
          ? _join(sourceServer, _join('.venv', _join('Scripts', 'python.exe')))
          : _join(sourceServer, _join('.venv', _join('bin', 'python')));
      if (sourceEntry.existsSync() && File(python).existsSync()) {
        return _ServerLaunch(
          executable: python,
          arguments: [sourceEntry.path, 'server=true', 'agent=false'],
          workingDirectory: sourceServer,
        );
      }
    }

    return null;
  }

  static _ServerLaunch? _launchFromDirectory(
    String directory,
    List<String> launcherNames,
    List<String> serverNames,
  ) {
    for (final launcherName in launcherNames) {
      final launcher = File(_join(directory, launcherName));
      if (launcher.existsSync()) {
        return _launchFromFile(launcher.path, launcherNames, serverNames);
      }
    }

    for (final serverName in serverNames) {
      final serverRuntime = File(_join(directory, serverName));
      if (serverRuntime.existsSync()) {
        return _launchFromFile(serverRuntime.path, launcherNames, serverNames);
      }
    }
    return null;
  }

  static _ServerLaunch? _launchFromFile(
    String path,
    List<String> launcherNames,
    List<String> serverNames,
  ) {
    final fileName = File(path).uri.pathSegments.last;
    final isLauncher = launcherNames.contains(fileName);
    if (!isLauncher && !serverNames.contains(fileName)) return null;
    return _ServerLaunch(
      executable: path,
      arguments: isLauncher ? const ['server=true', 'agent=false'] : const [],
      workingDirectory: File(path).parent.path,
    );
  }

  static String _join(String parent, String child) =>
      '$parent${Platform.pathSeparator}$child';
}

class _ServerLaunch {
  final String executable;
  final List<String> arguments;
  final String workingDirectory;

  const _ServerLaunch({
    required this.executable,
    required this.arguments,
    required this.workingDirectory,
  });
}
