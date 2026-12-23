import 'dart:io';

import 'package:flutter/material.dart';

import '../data/installer_state_repository.dart';

class UninstallerShell extends StatefulWidget {
  final InstalledGalaxy? initialInstalled;
  final bool filesPresent;
  final VoidCallback onInstallOrRepair;

  const UninstallerShell({
    super.key,
    this.initialInstalled,
    this.filesPresent = false,
    required this.onInstallOrRepair,
  });

  @override
  State<UninstallerShell> createState() => _UninstallerShellState();
}

class _UninstallerShellState extends State<UninstallerShell> {
  final _state = InstallerStateRepository();
  InstalledGalaxy? _installed;
  String? _error;
  List<String>? _preserved;
  bool _loading = true;
  bool _working = false;
  bool _filesPresent = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final installed = widget.initialInstalled ?? await _state.read();
      final filesPresent = widget.initialInstalled != null
          ? widget.filesPresent
          : installed != null && await _state.hasInstalledFiles(installed);
      if (!mounted) return;
      setState(() {
        _installed = installed;
        _filesPresent = filesPresent;
        _loading = false;
      });
    } on Object catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _loading = false;
      });
    }
  }

  Future<void> _uninstall() async {
    final installed = _installed;
    if (installed == null || _working) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF111824),
        title: const Text('Uninstall Galaxy AI?'),
        content: Text(
          'Galaxy files will be removed from:\n${installed.installPath}\n\nYour .env, databases, logs, and cache will be kept.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Uninstall'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _working = true);
    try {
      var registered = installed;
      if (registered.installId.isEmpty) {
        await _state.register(
          installPath: registered.installPath,
          desktopExecutableRelativePath:
              registered.desktopExecutableRelativePath,
          version: registered.version,
        );
        registered = (await _state.read())!;
      }
      final preserved = await _state.uninstall(registered);
      if (!mounted) return;
      setState(() {
        _preserved = preserved;
        _installed = null;
        _working = false;
      });
    } on Object catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _working = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 600),
          child: Padding(
            padding: const EdgeInsets.all(28),
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: const Color(0xFF0D131E),
                borderRadius: BorderRadius.circular(24),
                border: Border.all(color: const Color(0xFF263448)),
              ),
              child: Padding(
                padding: const EdgeInsets.all(30),
                child: _content(),
              ),
            ),
          ),
        ),
      ),
    ),
  );

  Widget _content() {
    if (_loading) {
      return const Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          SizedBox(
            width: 20,
            height: 20,
            child: CircularProgressIndicator(strokeWidth: 2),
          ),
          SizedBox(width: 14),
          Text('Reading the Galaxy install record…'),
        ],
      );
    }

    final finished = _preserved != null;
    final title = finished
        ? 'Galaxy AI was uninstalled'
        : _installed == null
        ? 'No Galaxy install found'
        : 'Uninstall Galaxy AI';
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Icon(
          Icons.auto_awesome_rounded,
          color: Color(0xFF49D8F2),
          size: 32,
        ),
        const SizedBox(height: 20),
        Text(
          title,
          style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 12),
        if (_installed case final installed?)
          Text(
            '${_filesPresent ? 'Version ${installed.version}' : 'Galaxy files are missing or incomplete.'}\n${installed.installPath}',
            style: const TextStyle(color: Color(0xFF9AA9BC), height: 1.55),
          )
        else if (finished)
          Text(
            _preserved!.isEmpty
                ? 'Galaxy files and the install record were removed.'
                : 'Galaxy files were removed. Kept user data: ${_preserved!.join(', ')}.',
            style: const TextStyle(color: Color(0xFF9AA9BC), height: 1.55),
          )
        else
          const Text(
            'The per-user install record is missing, so no folder will be removed.',
            style: TextStyle(color: Color(0xFF9AA9BC), height: 1.55),
          ),
        if (_error != null) ...[
          const SizedBox(height: 18),
          Text(
            _error!,
            style: const TextStyle(color: Color(0xFFFF8293), height: 1.45),
          ),
        ],
        const SizedBox(height: 26),
        Row(
          children: [
            const Spacer(),
            FilledButton(
              onPressed: _working
                  ? null
                  : finished
                  ? () => exit(0)
                  : !_filesPresent
                  ? widget.onInstallOrRepair
                  : _uninstall,
              child: Text(
                _working
                    ? 'Removing Galaxy…'
                    : finished
                    ? 'Close'
                    : !_filesPresent
                    ? _installed == null
                          ? 'Open installer'
                          : 'Repair Galaxy AI'
                    : 'Uninstall Galaxy AI',
              ),
            ),
          ],
        ),
      ],
    );
  }
}
