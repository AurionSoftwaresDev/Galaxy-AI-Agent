import 'dart:io';
import 'dart:convert';

import '../domain/installer_exception.dart';
import 'github_release_repository.dart';

typedef InstallProgressCallback = void Function(String message, double value);

class WindowsReleasePackage {
  final Directory root;
  final String desktopExecutableRelativePath;

  const WindowsReleasePackage({
    required this.root,
    required this.desktopExecutableRelativePath,
  });
}

class WindowsReleasePayload {
  Future<File> downloadAndVerify(
    HttpClient client,
    GithubReleaseAsset asset,
    Directory temporary,
    InstallProgressCallback onProgress,
  ) async {
    final archive = File(
      '${temporary.path}${Platform.pathSeparator}${asset.name}',
    );
    final request = await client.getUrl(asset.downloadUri);
    request.headers.set(HttpHeaders.userAgentHeader, 'Galaxy-Installer');
    final response = await request.close().timeout(const Duration(seconds: 35));
    if (response.statusCode != HttpStatus.ok) {
      throw InstallerException(
        'Release ZIP download failed (HTTP ${response.statusCode}).',
      );
    }
    if (response.contentLength > 8 * 1024 * 1024 * 1024) {
      throw const InstallerException(
        'The release ZIP exceeds the download size limit.',
      );
    }

    var received = 0;
    final sink = archive.openWrite();
    try {
      await for (final chunk in response.timeout(const Duration(minutes: 2))) {
        sink.add(chunk);
        received += chunk.length;
        final total = response.contentLength > 0
            ? response.contentLength
            : asset.size;
        final fraction = (received / total).clamp(0.0, 1.0).toDouble();
        onProgress(
          'Downloading Galaxy AI (${_formatBytes(received)})',
          .08 + .68 * fraction,
        );
      }
      await sink.flush();
    } finally {
      await sink.close();
    }
    if (received == 0 ||
        (response.contentLength > 0 && received != response.contentLength)) {
      throw const InstallerException(
        'The release ZIP download was incomplete.',
      );
    }

    onProgress('Verifying the downloaded SHA-256 digest', .82);
    final localDigest = await _sha256(archive.path);
    if (localDigest != asset.sha256) {
      throw const InstallerException(
        'The downloaded ZIP failed SHA-256 verification. Nothing was installed.',
      );
    }
    return archive;
  }

  Future<WindowsReleasePackage> extractAndFindDesktop(
    Directory staging,
    File archive,
  ) async {
    await staging.create(recursive: true);
    const script = r'''
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipPath = $env:GALAXY_ARCHIVE
$stagePath = [System.IO.Path]::GetFullPath($env:GALAXY_STAGE)
$zip = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
try {
  foreach ($entry in $zip.Entries) {
    $name = $entry.FullName.Replace('\', '/')
    $parts = $name.Split('/')
    if ($name.StartsWith('/') -or $name -match '^[A-Za-z]:' -or $parts -contains '..') {
      throw 'The release ZIP contains an unsafe path.'
    }
  }
} finally {
  $zip.Dispose()
}
[System.IO.Compression.ZipFile]::ExtractToDirectory($zipPath, $stagePath)
''';
    final result = await Process.run(
      'powershell.exe',
      ['-NoProfile', '-NonInteractive', '-Command', script],
      environment: {
        'GALAXY_ARCHIVE': archive.path,
        'GALAXY_STAGE': staging.path,
      },
    );
    if (result.exitCode != 0) {
      throw InstallerException(
        'Could not safely unpack the release ZIP: ${result.stderr.toString().trim()}',
      );
    }
    final applications = <File>[];
    await for (final entity in staging.list(
      recursive: true,
      followLinks: false,
    )) {
      if (entity is File &&
          _entityName(entity).toLowerCase() == 'galaxy_ai_agent.exe') {
        applications.add(entity);
      }
    }
    if (applications.length == 1) {
      final rootPath = staging.absolute.path;
      final separator = Platform.pathSeparator;
      final appPath = applications.single.absolute.path;
      final prefix = rootPath.endsWith(separator)
          ? rootPath
          : '$rootPath$separator';
      if (!appPath.toLowerCase().startsWith(prefix.toLowerCase())) {
        throw const InstallerException(
          'The desktop executable is outside the extracted release folder.',
        );
      }
      final packageRoot = File(appPath).parent;
      final serverRoot = Directory(
        '${packageRoot.path}${Platform.pathSeparator}server',
      );
      final requiredServerExecutables = [
        'Galaxy Server.exe',
        'Galaxy Runtime.exe',
        'Galaxy CLI.exe',
      ];
      final serverLayoutIsValid =
          await serverRoot.exists() &&
          (await Future.wait(
            requiredServerExecutables.map(
              (name) =>
                  File('${serverRoot.path}${Platform.pathSeparator}$name')
                      .exists(),
            ),
          )).every((exists) => exists);
      if (!serverLayoutIsValid) {
        throw const InstallerException(
          'This Windows release ZIP has a flattened or incomplete server bundle. It must keep server\\Galaxy Server.exe, server\\Galaxy Runtime.exe, and server\\Galaxy CLI.exe beside the desktop package. The installer stopped before changing your installation.',
        );
      }
      return WindowsReleasePackage(
        root: staging,
        desktopExecutableRelativePath: appPath.substring(prefix.length),
      );
    }
    if (applications.length > 1) {
      throw const InstallerException(
        'The Windows ZIP contains more than one Galaxy_AI_Agent.exe. The release layout is ambiguous.',
      );
    }
    throw const InstallerException(
      'The Windows ZIP does not contain Galaxy_AI_Agent.exe. Nothing was installed.',
    );
  }

  Future<void> install(
    WindowsReleasePackage package, {
    required Directory destination,
    required bool repairExisting,
    String? repairInstallId,
    required bool desktopShortcut,
    required bool startMenuShortcut,
    required InstallProgressCallback onProgress,
  }) async {
    onProgress('Installing Galaxy AI files', .94);
    if (repairExisting) {
      await _clearManagedInstall(package, destination, repairInstallId);
    } else {
      await _rejectUnrecognizedDestination(destination);
    }
    final hadFlattenedServer = await _mergePayload(package.root, destination);
    if (hadFlattenedServer) {
      await _removeFlattenedServerResidue(
        package.root,
        destination,
        package.desktopExecutableRelativePath,
      );
    }
    final executable = File(
      '${destination.path}${Platform.pathSeparator}${package.desktopExecutableRelativePath}',
    );
    if (!await executable.exists()) {
      throw const InstallerException(
        'Galaxy files were copied, but the desktop executable is missing from the destination.',
      );
    }
    final installedServer = Directory(
      '${executable.parent.path}${Platform.pathSeparator}server',
    );
    final installedServerExecutables = [
      'Galaxy Server.exe',
      'Galaxy Runtime.exe',
      'Galaxy CLI.exe',
    ];
    final serverInstallIsValid =
        await installedServer.exists() &&
        (await Future.wait(
          installedServerExecutables.map(
            (name) =>
                File('${installedServer.path}${Platform.pathSeparator}$name')
                    .exists(),
          ),
        )).every((exists) => exists);
    if (!serverInstallIsValid) {
      throw const InstallerException(
        'Galaxy desktop files were copied, but the server bundle did not land beside them. The install was not marked complete; check the destination folder permissions and retry.',
      );
    }
    if (desktopShortcut || startMenuShortcut) {
      onProgress('Creating the selected shortcuts', .98);
      await _createShortcuts(
        executable.path,
        desktopShortcut: desktopShortcut,
        startMenuShortcut: startMenuShortcut,
      );
    }
  }

  Future<void> _clearManagedInstall(
    WindowsReleasePackage package,
    Directory destination,
    String? repairInstallId,
  ) async {
    final desktop = File(
      '${destination.path}${Platform.pathSeparator}${package.desktopExecutableRelativePath}',
    );
    final server = File(
      '${desktop.parent.path}${Platform.pathSeparator}server${Platform.pathSeparator}Galaxy Server.exe',
    );
    final flattenedServer = File(
      '${destination.path}${Platform.pathSeparator}Galaxy Server.exe',
    );
    var hasGalaxyFootprint =
        await desktop.exists() &&
        (await server.exists() || await flattenedServer.exists());
    if (!hasGalaxyFootprint &&
        repairInstallId != null &&
        repairInstallId.isNotEmpty) {
      final marker = File(
        '${destination.path}${Platform.pathSeparator}.galaxy-install.json',
      );
      if (await marker.exists()) {
        try {
          final value = jsonDecode(await marker.readAsString());
          hasGalaxyFootprint =
              value is Map<String, dynamic> &&
              value['product'] == 'Galaxy AI Agent' &&
              value['installId'] == repairInstallId;
        } on Object {
          hasGalaxyFootprint = false;
        }
      }
    }
    if (!hasGalaxyFootprint) {
      throw const InstallerException(
        'The selected repair location does not contain a recognizable Galaxy installation. No files were cleared.',
      );
    }
    await _deleteManagedEntries(destination);
  }

  Future<void> _rejectUnrecognizedDestination(Directory destination) async {
    if (!await destination.exists()) return;
    const userData = {'.env', 'databases', 'logs', 'cache'};
    await for (final entity in destination.list(followLinks: false)) {
      if (userData.contains(_entityName(entity).toLowerCase())) continue;
      throw const InstallerException(
        'The destination already contains files but is not a recognized Galaxy installation. Choose another folder or use Repair for an existing Galaxy install.',
      );
    }
  }

  Future<void> _deleteManagedEntries(Directory destination) async {
    if (!await destination.exists()) return;
    const userData = {'.env', 'databases', 'logs', 'cache'};
    await for (final entity in destination.list(followLinks: false)) {
      if (userData.contains(_entityName(entity).toLowerCase())) continue;
      if (entity is Link) {
        await entity.delete();
      } else if (entity is Directory) {
        await entity.delete(recursive: true);
      } else if (entity is File) {
        await entity.delete();
      }
    }
  }

  Future<String> _sha256(String path) async {
    final result = await Process.run(
      'powershell.exe',
      const [
        '-NoProfile',
        '-NonInteractive',
        '-Command',
        r'(Get-FileHash -Algorithm SHA256 -LiteralPath $env:GALAXY_HASH_FILE).Hash.ToLowerInvariant()',
      ],
      environment: {'GALAXY_HASH_FILE': path},
    );
    if (result.exitCode != 0) {
      throw const InstallerException(
        'Windows could not calculate the ZIP SHA-256 digest.',
      );
    }
    final digest = result.stdout.toString().trim().toLowerCase();
    if (!RegExp(r'^[a-f0-9]{64}$').hasMatch(digest)) {
      throw const InstallerException(
        'Windows returned an invalid SHA-256 digest.',
      );
    }
    return digest;
  }

  Future<bool> _mergePayload(Directory source, Directory destination) async {
    await destination.create(recursive: true);
    final hadFlattenedServer = await _repairFlattenedServer(destination);
    await for (final entity in source.list(followLinks: false)) {
      final name = _entityName(entity);
      if (name == '.env' ||
          name == 'databases' ||
          name == 'logs' ||
          name == 'cache') {
        continue;
      }
      final target = '${destination.path}${Platform.pathSeparator}$name';
      if (entity is Link) {
        throw const InstallerException(
          'The release ZIP contains an unsupported symbolic link.',
        );
      } else if (entity is Directory) {
        await _copyDirectory(entity, Directory(target));
      } else if (entity is File) {
        await entity.copy(target);
      }
    }
    return hadFlattenedServer;
  }

  Future<bool> _repairFlattenedServer(Directory destination) async {
    const runtimeExecutables = {
      'galaxy cli.exe',
      'galaxy runtime.exe',
      'galaxy server.exe',
    };
    final rootEntries = await destination.list(followLinks: false).toList();
    final hasFlatRuntime = rootEntries.any(
      (entry) =>
          entry is File &&
          runtimeExecutables.contains(_entityName(entry).toLowerCase()),
    );
    if (!hasFlatRuntime) return false;

    final server = Directory(
      '${destination.path}${Platform.pathSeparator}server',
    );
    await server.create(recursive: true);
    for (final entry in rootEntries) {
      final name = _entityName(entry);
      final normalized = name.toLowerCase();
      final isServerDirectory =
          entry is Directory &&
          const {'assets', 'lib', 'share', 'static'}.contains(normalized);
      final isServerFile =
          entry is File &&
          (runtimeExecutables.contains(normalized) ||
              normalized == 'python3.dll' ||
              normalized == 'python313.dll' ||
              normalized == 'frozen_application_license.txt' ||
              normalized.startsWith('msvcp') ||
              normalized.startsWith('concrt') ||
              normalized.startsWith('vcruntime') ||
              normalized.startsWith('vcomp') ||
              normalized.startsWith('vcamp') ||
              normalized.startsWith('vccorlib'));
      if (!isServerDirectory && !isServerFile) continue;

      final targetPath = '${server.path}${Platform.pathSeparator}$name';
      if (entry is Directory) {
        final targetDirectory = Directory(targetPath);
        if (await targetDirectory.exists()) {
          await _copyDirectory(entry, targetDirectory);
          await entry.delete(recursive: true);
        } else {
          await entry.rename(targetPath);
        }
      } else if (entry is File) {
        await entry.copy(targetPath);
        await entry.delete();
      }
    }
    return true;
  }

  Future<void> _removeFlattenedServerResidue(
    Directory packageRoot,
    Directory destination,
    String desktopExecutableRelativePath,
  ) async {
    final serverFileNames = <String>{};
    await for (final entity in packageRoot.list(
      recursive: true,
      followLinks: false,
    )) {
      if (entity is! Directory ||
          _entityName(entity).toLowerCase() != 'server') {
        continue;
      }
      await for (final serverEntity in entity.list(
        recursive: true,
        followLinks: false,
      )) {
        if (serverEntity is File) {
          serverFileNames.add(_entityName(serverEntity).toLowerCase());
        }
      }
    }
    if (serverFileNames.isEmpty) return;

    final appPath =
        '${packageRoot.path}${Platform.pathSeparator}$desktopExecutableRelativePath';
    final appRootFiles = <String>{};
    final desktopRoot = File(appPath).parent;
    if (await desktopRoot.exists()) {
      await for (final entity in desktopRoot.list(followLinks: false)) {
        if (entity is File) {
          appRootFiles.add(_entityName(entity).toLowerCase());
        }
      }
    }

    await for (final entity in destination.list(followLinks: false)) {
      if (entity is! File) continue;
      final name = _entityName(entity).toLowerCase();
      if (name == '.env' || appRootFiles.contains(name)) continue;
      if (serverFileNames.contains(name)) await entity.delete();
    }
  }

  Future<void> _copyDirectory(Directory source, Directory destination) async {
    await destination.create(recursive: true);
    await for (final entity in source.list(followLinks: false)) {
      final name = _entityName(entity);
      final target = '${destination.path}${Platform.pathSeparator}$name';
      if (entity is Link) {
        throw const InstallerException(
          'The release ZIP contains an unsupported symbolic link.',
        );
      } else if (entity is Directory) {
        await _copyDirectory(entity, Directory(target));
      } else if (entity is File) {
        await entity.copy(target);
      }
    }
  }

  Future<void> _createShortcuts(
    String executable, {
    required bool desktopShortcut,
    required bool startMenuShortcut,
  }) async {
    const script = r'''
$ErrorActionPreference = 'Stop'
$shell = New-Object -ComObject WScript.Shell
$target = $env:GALAXY_EXECUTABLE
if ($env:GALAXY_DESKTOP -eq '1') {
  $desktop = [Environment]::GetFolderPath('Desktop')
  $link = $shell.CreateShortcut((Join-Path $desktop 'Galaxy AI Agent.lnk'))
  $link.TargetPath = $target
  $link.WorkingDirectory = Split-Path -Parent $target
  $link.Save()
}
if ($env:GALAXY_START_MENU -eq '1') {
  $programs = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Galaxy AI Agent'
  New-Item -ItemType Directory -Force -Path $programs | Out-Null
  $link = $shell.CreateShortcut((Join-Path $programs 'Galaxy AI Agent.lnk'))
  $link.TargetPath = $target
  $link.WorkingDirectory = Split-Path -Parent $target
  $link.Save()
}
''';
    final result = await Process.run(
      'powershell.exe',
      ['-NoProfile', '-NonInteractive', '-STA', '-Command', script],
      environment: {
        'GALAXY_EXECUTABLE': executable,
        'GALAXY_DESKTOP': desktopShortcut ? '1' : '0',
        'GALAXY_START_MENU': startMenuShortcut ? '1' : '0',
      },
    );
    if (result.exitCode != 0) {
      throw InstallerException(
        'Galaxy is installed, but shortcut creation failed: ${result.stderr.toString().trim()}',
      );
    }
  }

  String _formatBytes(int bytes) {
    if (bytes < 1024 * 1024) return '${(bytes / 1024).toStringAsFixed(0)} KB';
    return '${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB';
  }

  String _entityName(FileSystemEntity entity) =>
      entity.uri.pathSegments.lastWhere((segment) => segment.isNotEmpty);
}
