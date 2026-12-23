import 'dart:io';

import 'package:flutter/material.dart';

import '../data/installer_state_repository.dart';
import 'installer_shell.dart';
import 'uninstaller_shell.dart';

class InstallerEntryShell extends StatefulWidget {
  const InstallerEntryShell({super.key});

  @override
  State<InstallerEntryShell> createState() => _InstallerEntryShellState();
}

class _InstallerEntryShellState extends State<InstallerEntryShell> {
  final _state = InstallerStateRepository();
  InstalledGalaxy? _installed;
  bool _layoutReady = false;
  bool _loading = true;
  String? _statusError;

  String get _defaultPath {
    final home =
        Platform.environment['USERPROFILE'] ??
        Platform.environment['HOME'] ??
        Directory.current.path;
    return '$home${Platform.pathSeparator}.galaxy';
  }

  @override
  void initState() {
    super.initState();
    _inspectInstall();
  }

  Future<void> _inspectInstall() async {
    InstalledGalaxy? installed;
    try {
      installed = await _state.read();
    } on Object catch (error) {
      _statusError = error.toString();
    }
    if (installed == null) {
      final legacy = InstalledGalaxy(
        installPath: Directory(_defaultPath).absolute.path,
        desktopExecutableRelativePath: 'Galaxy_AI_Agent.exe',
        version: 'Existing installation',
        installId: '',
      );
      if (await _state.hasGalaxyFootprint(legacy)) installed = legacy;
    }
    final filesReady =
        installed != null && await _state.hasInstalledFiles(installed);
    if (!mounted) return;
    setState(() {
      _installed = installed;
      _layoutReady = filesReady;
      _loading = false;
    });
  }

  void _openInstaller({required bool repair}) {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => InstallerShell(
          initialInstallPath: _installed?.installPath ?? _defaultPath,
          repairExisting: repair || _installed != null,
          repairInstallId: _installed?.installId,
        ),
      ),
    );
  }

  void _openUninstaller() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => UninstallerShell(
          initialInstalled: _installed,
          filesPresent: _layoutReady,
          onInstallOrRepair: () => _openInstaller(repair: _installed != null),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 860),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _brand(),
                const SizedBox(height: 46),
                const Text(
                  'What would you like to do?',
                  style: TextStyle(
                    fontSize: 30,
                    fontWeight: FontWeight.w700,
                    letterSpacing: -.5,
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  _loading
                      ? 'Checking this device for an existing Galaxy installation…'
                      : _installed == null
                      ? 'No Galaxy installation was found. You can install Galaxy AI here.'
                      : _layoutReady
                      ? 'Galaxy ${_installed!.version} is installed at ${_installed!.installPath}.'
                      : 'An install record exists, but some Galaxy files are missing. Repair the installation to restore it.',
                  style: const TextStyle(
                    color: Color(0xFF91A1B6),
                    height: 1.55,
                  ),
                ),
                if (_statusError != null) ...[
                  const SizedBox(height: 14),
                  Text(
                    'Install record check failed: $_statusError',
                    style: const TextStyle(color: Color(0xFFFF8293)),
                  ),
                ],
                const SizedBox(height: 30),
                LayoutBuilder(
                  builder: (context, constraints) {
                    final vertical = constraints.maxWidth < 620;
                    final install = _optionCard(
                      icon: _installed == null
                          ? Icons.download_rounded
                          : Icons.build_circle_outlined,
                      title: _installed == null
                          ? 'Install Galaxy AI'
                          : 'Repair Galaxy AI',
                      description: _installed == null
                          ? 'Download the verified release and set up Galaxy on this device.'
                          : 'Replace Galaxy application files with a fresh release and keep your user data.',
                      buttonText: _installed == null ? 'Install' : 'Repair',
                      onPressed: _loading
                          ? null
                          : () => _openInstaller(repair: _installed != null),
                    );
                    final uninstall = _optionCard(
                      icon: Icons.delete_outline_rounded,
                      title: 'Uninstall Galaxy AI',
                      description: _installed == null
                          ? 'Galaxy is not installed. Choose Install to set it up first.'
                          : 'Remove Galaxy application files from the recorded location. User data is kept.',
                      buttonText: 'Uninstall',
                      onPressed: _loading ? null : _openUninstaller,
                      muted: _installed == null,
                    );
                    if (vertical) {
                      return Column(
                        children: [
                          install,
                          const SizedBox(height: 16),
                          uninstall,
                        ],
                      );
                    }
                    return Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(child: install),
                        const SizedBox(width: 16),
                        Expanded(child: uninstall),
                      ],
                    );
                  },
                ),
                if (_loading) ...[
                  const SizedBox(height: 24),
                  const LinearProgressIndicator(minHeight: 2),
                ],
              ],
            ),
          ),
        ),
      ),
    ),
  );

  Widget _brand() => Row(
    children: [
      Container(
        width: 42,
        height: 42,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(13),
          gradient: const LinearGradient(
            colors: [Color(0xFF49D8F2), Color(0xFF9B8BFF)],
          ),
        ),
        child: const Icon(Icons.auto_awesome_rounded, color: Color(0xFF08111A)),
      ),
      const SizedBox(width: 12),
      const Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'GALAXY',
            style: TextStyle(fontWeight: FontWeight.w800, letterSpacing: 1.4),
          ),
          SizedBox(height: 2),
          Text(
            'INSTALLER',
            style: TextStyle(
              color: Color(0xFF8494AA),
              fontSize: 10,
              letterSpacing: 1.5,
            ),
          ),
        ],
      ),
    ],
  );

  Widget _optionCard({
    required IconData icon,
    required String title,
    required String description,
    required String buttonText,
    required VoidCallback? onPressed,
    bool muted = false,
  }) => Container(
    constraints: const BoxConstraints(minHeight: 245),
    padding: const EdgeInsets.all(22),
    decoration: BoxDecoration(
      color: const Color(0xFF0D131E),
      borderRadius: BorderRadius.circular(20),
      border: Border.all(color: const Color(0xFF263448)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          icon,
          color: muted ? const Color(0xFF7D8BA0) : const Color(0xFF49D8F2),
          size: 27,
        ),
        const SizedBox(height: 20),
        Text(
          title,
          style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 9),
        Text(
          description,
          style: const TextStyle(color: Color(0xFF91A1B6), height: 1.5),
        ),
        const SizedBox(height: 18),
        FilledButton(onPressed: onPressed, child: Text(buttonText)),
      ],
    ),
  );
}
