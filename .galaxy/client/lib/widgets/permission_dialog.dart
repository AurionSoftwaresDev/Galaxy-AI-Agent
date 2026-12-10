import 'package:flutter/material.dart';

import '../models/assistant_state.dart';

class PermissionDialog extends StatelessWidget {
    final PermissionRequest request;
    final ValueChanged<bool> onDecision;

    const PermissionDialog({
        super.key,
        required this.request,
        required this.onDecision,
    });

    @override
    Widget build(BuildContext context) {
        return AlertDialog(
            title: Text(request.title),
            content: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 560, maxHeight: 360),
                child: SingleChildScrollView(
                    child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisSize: MainAxisSize.min,
                        children: [
                            Text('Galaxy AI is requesting permission to run ${request.toolName}.'),
                            const SizedBox(height: 12),
                            SelectableText(request.details),
                            const SizedBox(height: 12),
                            const Text('Allow this operation?'),
                        ],
                    ),
                ),
            ),
            actions: [
                TextButton(
                    onPressed: () => onDecision(false),
                    child: const Text('Deny'),
                ),
                FilledButton(
                    onPressed: () => onDecision(true),
                    child: const Text('Allow'),
                ),
            ],
        );
    }
}
