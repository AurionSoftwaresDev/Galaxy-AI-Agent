import 'dart:io';
import 'dart:ffi' show Abi;

import 'package:flutter/material.dart';

import '../application/github_release_installer.dart';
import 'installer_step_view.dart';
import 'widgets/folder_browser_dialog.dart';

class InstallerShell extends StatefulWidget {
  final String? initialInstallPath;
  final bool repairExisting;
  final String? repairInstallId;

  const InstallerShell({
    super.key,
    this.initialInstallPath,
    this.repairExisting = false,
    this.repairInstallId,
  });

  @override
  State<InstallerShell> createState() => _InstallerShellState();
}

class _InstallerShellState extends State<InstallerShell> {
  int _step = 0;
  late final TextEditingController _pathController = TextEditingController(
    text: widget.initialInstallPath ?? _defaultInstallPath(),
  );
  bool _desktopShortcut = true;
  bool _appMenuShortcut = true;
  bool _isInstalling = false;
  double _installProgress = 0;
  String? _installStatus;
  String? _installError;
  String? _installedVersion;

  static const _steps = [
    ('Welcome', Icons.auto_awesome_rounded),
    ('Install options', Icons.folder_open_rounded),
    ('Review & install', Icons.verified_user_rounded),
    ('Complete', Icons.check_circle_outline_rounded),
  ];

  String _defaultInstallPath() {
    final home =
        Platform.environment['USERPROFILE'] ??
        Platform.environment['HOME'] ??
        Directory.current.path;
    return '$home${Platform.pathSeparator}.galaxy';
  }

  @override
  void dispose() {
    _pathController.dispose();
    super.dispose();
  }

  void _next() {
    if (_step < 2) setState(() => _step++);
  }

  void _back() {
    if (_step > 0) setState(() => _step--);
  }

  void _closeInstaller() => exit(0);

  Future<void> _browseInstallPath() async {
    final selectedPath = await showDialog<String>(
      context: context,
      builder: (context) =>
          FolderBrowserDialog(initialPath: _pathController.text.trim()),
    );
    if (selectedPath != null && mounted) {
      setState(() => _pathController.text = selectedPath);
    }
  }

  Future<void> _install() async {
    if (_isInstalling) return;
    setState(() {
      _isInstalling = true;
      _installProgress = 0;
      _installStatus = 'Preparing the release download';
      _installError = null;
    });
    try {
      final installer = GithubReleaseInstaller();
      final installed = await installer.installForCurrentPlatform(
        destination: _pathController.text.trim(),
        repairExisting: _isRepairingSameLocation,
        repairInstallId: widget.repairInstallId,
        desktopShortcut: _desktopShortcut,
        startMenuShortcut: _appMenuShortcut,
        onProgress: (message, value) {
          if (!mounted) return;
          setState(() {
            _installStatus = message;
            _installProgress = value;
          });
        },
      );
      if (!mounted) return;
      setState(() {
        _installedVersion = installed.version;
        _isInstalling = false;
        _step = 3;
      });
    } on Object catch (error) {
      if (!mounted) return;
      setState(() {
        _installError = error.toString();
        _isInstalling = false;
      });
    }
  }

  bool get _isRepairingSameLocation {
    if (!widget.repairExisting || widget.initialInstallPath == null) {
      return false;
    }
    final selected = Directory(_pathController.text.trim()).absolute.path;
    final original = Directory(widget.initialInstallPath!).absolute.path;
    return selected.toLowerCase() == original.toLowerCase();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: LayoutBuilder(
        builder: (context, constraints) {
          final compact = constraints.maxWidth < 820;
          return Row(
            children: [
              if (!compact) _sidebar(),
              Expanded(
                child: Column(
                  children: [
                    if (compact) _compactHeader(),
                    Expanded(
                      child: Center(
                        child: ConstrainedBox(
                          constraints: const BoxConstraints(maxWidth: 920),
                          child: Padding(
                            padding: EdgeInsets.fromLTRB(
                              compact ? 20 : 48,
                              compact ? 20 : 36,
                              compact ? 20 : 48,
                              24,
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                _stepHeading(),
                                const SizedBox(height: 24),
                                Expanded(
                                  child: AnimatedSwitcher(
                                    duration: const Duration(milliseconds: 180),
                                    child: InstallerStepView(
                                      key: ValueKey(_step),
                                      step: _step,
                                      installPath: _pathController,
                                      desktopShortcut: _desktopShortcut,
                                      appMenuShortcut: _appMenuShortcut,
                                      repairExisting: _isRepairingSameLocation,
                                      isInstalling: _isInstalling,
                                      installProgress: _installProgress,
                                      installStatus: _installStatus,
                                      installError: _installError,
                                      installedVersion: _installedVersion,
                                      onDesktopShortcutChanged: (value) =>
                                          setState(
                                            () => _desktopShortcut = value,
                                          ),
                                      onAppMenuShortcutChanged: (value) =>
                                          setState(
                                            () => _appMenuShortcut = value,
                                          ),
                                      onEditPath: _browseInstallPath,
                                    ),
                                  ),
                                ),
                                const SizedBox(height: 20),
                                _footer(),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          );
        },
      ),
    ),
  );

  Widget _sidebar() => Container(
    width: 258,
    padding: const EdgeInsets.fromLTRB(22, 24, 18, 20),
    decoration: const BoxDecoration(
      color: Color(0xFF0B1019),
      border: Border(right: BorderSide(color: Color(0xFF202A39))),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _brand(),
        const SizedBox(height: 45),
        for (var i = 0; i < _steps.length; i++) _stepItem(i),
        const Spacer(),
        _platformLabel(),
        const SizedBox(height: 12),
        const Text(
          'A careful setup for your Galaxy workspace.',
          style: TextStyle(color: Color(0xFF77869A), fontSize: 11, height: 1.5),
        ),
      ],
    ),
  );

  Widget _brand() => Row(
    children: [
      Container(
        width: 38,
        height: 38,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(12),
          gradient: const LinearGradient(
            colors: [Color(0xFF49D8F2), Color(0xFF9B8BFF)],
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
          boxShadow: [
            BoxShadow(
              color: const Color(0xFF49D8F2).withValues(alpha: .18),
              blurRadius: 18,
            ),
          ],
        ),
        child: const Icon(Icons.auto_awesome_rounded, color: Color(0xFF08111A)),
      ),
      const SizedBox(width: 11),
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
              fontSize: 9,
              letterSpacing: 1.5,
            ),
          ),
        ],
      ),
    ],
  );

  Widget _stepItem(int index) {
    final active = index == _step;
    final complete = index < _step;
    final accent = active || complete;
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 160),
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 12),
        decoration: BoxDecoration(
          color: active ? const Color(0xFF151F2C) : Colors.transparent,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: active ? const Color(0xFF2C3B50) : Colors.transparent,
          ),
        ),
        child: Row(
          children: [
            Container(
              width: 29,
              height: 29,
              decoration: BoxDecoration(
                color: accent
                    ? const Color(0xFF49D8F2).withValues(alpha: .13)
                    : const Color(0xFF151C27),
                shape: BoxShape.circle,
              ),
              child: Icon(
                complete ? Icons.check_rounded : _steps[index].$2,
                size: 15,
                color: accent
                    ? const Color(0xFF49D8F2)
                    : const Color(0xFF718097),
              ),
            ),
            const SizedBox(width: 11),
            Expanded(
              child: Text(
                _steps[index].$1,
                style: TextStyle(
                  color: active
                      ? const Color(0xFFEAF2FB)
                      : const Color(0xFF8492A6),
                  fontSize: 12,
                  fontWeight: active ? FontWeight.w600 : FontWeight.w500,
                ),
              ),
            ),
            if (active)
              const Icon(
                Icons.chevron_right_rounded,
                size: 17,
                color: Color(0xFF49D8F2),
              ),
          ],
        ),
      ),
    );
  }

  Widget _compactHeader() => Container(
    padding: const EdgeInsets.fromLTRB(18, 14, 18, 12),
    decoration: const BoxDecoration(
      color: Color(0xFF0B1019),
      border: Border(bottom: BorderSide(color: Color(0xFF202A39))),
    ),
    child: Row(
      children: [
        _brand(),
        const Spacer(),
        Text(
          '${_step + 1} / ${_steps.length}',
          style: const TextStyle(color: Color(0xFF8E9DB1), fontSize: 12),
        ),
      ],
    ),
  );

  Widget _stepHeading() => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        'STEP 0${_step + 1}  ·  ${_steps[_step].$1.toUpperCase()}',
        style: const TextStyle(
          color: Color(0xFF49D8F2),
          fontSize: 10,
          fontWeight: FontWeight.w700,
          letterSpacing: 1.3,
        ),
      ),
      const SizedBox(height: 9),
      Text(
        switch (_step) {
          0 => 'Make room for\nGalaxy AI.',
          1 => 'Choose your setup.',
          2 => 'Everything looks ready.',
          _ => 'You’re all set.',
        },
        style: const TextStyle(
          color: Color(0xFFF1F5FA),
          fontSize: 31,
          height: 1.12,
          fontWeight: FontWeight.w700,
          letterSpacing: -.7,
        ),
      ),
    ],
  );

  Widget _footer() => Row(
    children: [
      if (_step > 0)
        TextButton.icon(
          onPressed: _back,
          icon: const Icon(Icons.arrow_back_rounded, size: 16),
          label: const Text('Back'),
          style: TextButton.styleFrom(foregroundColor: const Color(0xFF9AA9BC)),
        )
      else
        const Text(
          'Your choices can be reviewed before setup.',
          style: TextStyle(color: Color(0xFF718097), fontSize: 11),
        ),
      const Spacer(),
      FilledButton.icon(
        onPressed: _isInstalling
            ? null
            : _step == 2
            ? _install
            : _step == _steps.length - 1
            ? _closeInstaller
            : _next,
        icon: Icon(
          _step == _steps.length - 1
              ? Icons.check_rounded
              : Icons.arrow_forward_rounded,
          size: 17,
        ),
        label: Text(
          _isInstalling
              ? 'Installing…'
              : switch (_step) {
                  0 => 'Get started',
                  1 => 'Review setup',
                  2 =>
                    _isRepairingSameLocation
                        ? 'Repair Galaxy AI'
                        : 'Install Galaxy AI',
                  _ => 'Done',
                },
        ),
        style: FilledButton.styleFrom(
          backgroundColor: const Color(0xFF49D8F2),
          foregroundColor: const Color(0xFF071018),
          padding: const EdgeInsets.symmetric(horizontal: 19, vertical: 15),
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
        ),
      ),
    ],
  );

  String get _architectureLabel => switch (Abi.current()) {
    Abi.windowsX64 || Abi.linuxX64 || Abi.macosX64 => 'x64',
    Abi.windowsIA32 || Abi.linuxIA32 => 'x86',
    Abi.windowsArm64 || Abi.linuxArm64 || Abi.macosArm64 => 'ARM64',
    _ => 'UNKNOWN ARCH',
  };

  Widget _platformLabel() => Text(
    '${Platform.operatingSystem.toUpperCase()}  ·  $_architectureLabel  ·  DESKTOP EDITION',
    style: const TextStyle(
      color: Color(0xFF49D8F2),
      fontSize: 9,
      fontWeight: FontWeight.w700,
      letterSpacing: .8,
    ),
  );
}
