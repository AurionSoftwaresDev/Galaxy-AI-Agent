import 'dart:io';

import 'package:flutter/material.dart';

class FolderBrowserDialog extends StatefulWidget {
  final String initialPath;

  const FolderBrowserDialog({super.key, required this.initialPath});

  @override
  State<FolderBrowserDialog> createState() => _FolderBrowserDialogState();
}

class _FolderBrowserDialogState extends State<FolderBrowserDialog> {
  late final TextEditingController _pathController;
  late Directory _directory;
  List<Directory> _folders = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    final requested = widget.initialPath.isEmpty
        ? Directory.current.path
        : widget.initialPath;
    _pathController = TextEditingController(text: requested);
    _directory = Directory(requested);
    _loadFolders();
  }

  @override
  void dispose() {
    _pathController.dispose();
    super.dispose();
  }

  Future<void> _loadFolders() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      var browseDirectory = _directory;
      while (!await browseDirectory.exists()) {
        final parent = browseDirectory.parent;
        if (parent.path == browseDirectory.path) break;
        browseDirectory = parent;
      }
      final entries = await browseDirectory.list(followLinks: false).toList();
      final folders = entries.whereType<Directory>().toList()
        ..sort((a, b) => a.path.toLowerCase().compareTo(b.path.toLowerCase()));
      if (!mounted) return;
      setState(() {
        _directory = browseDirectory;
        _folders = folders;
        _loading = false;
      });
    } on FileSystemException catch (error) {
      if (!mounted) return;
      setState(() {
        _folders = const [];
        _loading = false;
        _error = error.message;
      });
    }
  }

  Future<void> _openPath() async {
    final path = _pathController.text.trim();
    if (path.isEmpty) return;
    final directory = Directory(path);
    if (await directory.exists()) {
      setState(() => _directory = directory);
      await _loadFolders();
    } else {
      setState(
        () => _error = 'That folder does not exist yet. You can still use it as the destination.',
      );
    }
  }

  Future<void> _enter(Directory directory) async {
    setState(() {
      _directory = directory;
      _pathController.text = directory.path;
    });
    await _loadFolders();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Choose install location'),
    content: SizedBox(
      width: 520,
      height: 420,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Browse folders or enter a destination path.',
            style: TextStyle(color: Color(0xFF9AA9BC), fontSize: 12),
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _pathController,
                  onSubmitted: (_) => _openPath(),
                  decoration: const InputDecoration(
                    labelText: 'Destination folder',
                    prefixIcon: Icon(Icons.folder_outlined),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              IconButton.filledTonal(
                tooltip: 'Open folder',
                onPressed: _openPath,
                icon: const Icon(Icons.arrow_forward_rounded),
              ),
            ],
          ),
          const SizedBox(height: 9),
          Row(
            children: [
              IconButton(
                tooltip: 'Parent folder',
                onPressed: _directory.parent.path == _directory.path
                    ? null
                    : () => _enter(_directory.parent),
                icon: const Icon(Icons.arrow_upward_rounded),
              ),
              Expanded(
                child: Text(
                  _directory.path,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: Color(0xFF8393A8),
                    fontSize: 11,
                  ),
                ),
              ),
            ],
          ),
          const Divider(height: 1),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                ? Center(
                    child: Text(
                      _error!,
                      style: const TextStyle(
                        color: Color(0xFFFFC66D),
                        fontSize: 12,
                      ),
                    ),
                  )
                : _folders.isEmpty
                ? const Center(
                    child: Text(
                      'No folders here',
                      style: TextStyle(color: Color(0xFF8393A8), fontSize: 12),
                    ),
                  )
                : ListView.builder(
                    itemCount: _folders.length,
                    itemBuilder: (context, index) {
                      final folder = _folders[index];
                      final name = folder.path
                          .split(Platform.pathSeparator)
                          .last;
                      return ListTile(
                        dense: true,
                        leading: const Icon(
                          Icons.folder_outlined,
                          color: Color(0xFF49D8F2),
                          size: 19,
                        ),
                        title: Text(name.isEmpty ? folder.path : name),
                        onTap: () => _enter(folder),
                      );
                    },
                  ),
          ),
        ],
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.of(context).pop(),
        child: const Text('Cancel'),
      ),
      FilledButton.icon(
        onPressed: () {
          final path = _pathController.text.trim();
          if (path.isNotEmpty) Navigator.of(context).pop(path);
        },
        icon: const Icon(Icons.check_rounded, size: 17),
        label: const Text('Use this location'),
      ),
    ],
  );
}
