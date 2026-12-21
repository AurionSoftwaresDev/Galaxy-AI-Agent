import 'package:flutter/material.dart';

import '../../../../models/assistant_state.dart';

/// Settings controls for the backend URL and local server lifecycle.
class ServerEndpointCard extends StatelessWidget {
  final TextEditingController baseUrlController;
  final ConnectionStatus connectionStatus;
  final bool isStarting;
  final bool isTerminating;
  final String? serverActionFeedback;
  final VoidCallback onConnect;
  final VoidCallback onStart;
  final VoidCallback onTerminate;

  const ServerEndpointCard({
    super.key,
    required this.baseUrlController,
    required this.connectionStatus,
    required this.isStarting,
    required this.isTerminating,
    required this.serverActionFeedback,
    required this.onConnect,
    required this.onStart,
    required this.onTerminate,
  });

  @override
  Widget build(BuildContext context) {
    final connected = connectionStatus == ConnectionStatus.connected;
    final busy = isStarting || isTerminating;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'FastAPI Server',
          style: TextStyle(fontSize: 12, color: Color(0xFF94A3B8)),
        ),
        const SizedBox(height: 6),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: baseUrlController,
                style: const TextStyle(
                  fontSize: 12.5,
                  color: Color(0xFFF1F5F9),
                ),
                decoration: InputDecoration(
                  isDense: true,
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 10,
                  ),
                  filled: true,
                  fillColor: const Color(0xFF111827),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(8),
                    borderSide: const BorderSide(color: Color(0xFF1E293B)),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 8),
            TextButton(
              onPressed: busy ? null : onConnect,
              style: TextButton.styleFrom(
                foregroundColor: const Color(0xFF22D3EE),
              ),
              child: const Text('Connect', style: TextStyle(fontSize: 12)),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFF0F172A),
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: const Color(0xFF1E293B)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    width: 7,
                    height: 7,
                    decoration: BoxDecoration(
                      color: connected
                          ? const Color(0xFF10B981)
                          : const Color(0xFF64748B),
                      shape: BoxShape.circle,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    'Status: ${connectionStatus.label}',
                    style: const TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w500,
                      color: Color(0xFFCBD5E1),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: busy ? null : onStart,
                      style: OutlinedButton.styleFrom(
                        foregroundColor: const Color(0xFF6EE7B7),
                        side: const BorderSide(color: Color(0xFF10B981)),
                        padding: const EdgeInsets.symmetric(vertical: 9),
                      ),
                      icon: isStarting
                          ? const SizedBox(
                              width: 13,
                              height: 13,
                              child: CircularProgressIndicator(
                                strokeWidth: 1.5,
                                color: Color(0xFF6EE7B7),
                              ),
                            )
                          : const Icon(Icons.play_arrow_rounded, size: 16),
                      label: Text(isStarting ? 'Starting…' : 'Run server'),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: busy ? null : onTerminate,
                      style: OutlinedButton.styleFrom(
                        foregroundColor: const Color(0xFFFDA4AF),
                        side: const BorderSide(color: Color(0xFFF43F5E)),
                        padding: const EdgeInsets.symmetric(vertical: 9),
                      ),
                      icon: isTerminating
                          ? const SizedBox(
                              width: 13,
                              height: 13,
                              child: CircularProgressIndicator(
                                strokeWidth: 1.5,
                                color: Color(0xFFFDA4AF),
                              ),
                            )
                          : const Icon(
                              Icons.power_settings_new_rounded,
                              size: 14,
                            ),
                      label: Text(
                        isTerminating ? 'Terminating…' : 'Terminate server',
                      ),
                    ),
                  ),
                ],
              ),
              if (serverActionFeedback != null) ...[
                const SizedBox(height: 7),
                Text(
                  serverActionFeedback!,
                  style: const TextStyle(
                    fontSize: 11,
                    color: Color(0xFF93C5FD),
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }
}
