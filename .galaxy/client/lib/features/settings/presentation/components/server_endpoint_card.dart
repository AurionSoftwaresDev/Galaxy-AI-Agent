import 'package:flutter/material.dart';

import '../../../../models/assistant_state.dart';

/// Settings controls for the backend URL and local server lifecycle.
class ServerEndpointCard extends StatelessWidget {
  final TextEditingController baseUrlController;
  final ConnectionStatus connectionStatus;
  final bool isStarting;
  final bool isTerminating;
  final bool runtimeAvailable;
  final String? serverActionFeedback;
  final VoidCallback onConnect;
  final VoidCallback onStart;
  final VoidCallback onTerminate;
  final VoidCallback onOpenCli;

  const ServerEndpointCard({
    super.key,
    required this.baseUrlController,
    required this.connectionStatus,
    required this.isStarting,
    required this.isTerminating,
    required this.runtimeAvailable,
    required this.serverActionFeedback,
    required this.onConnect,
    required this.onStart,
    required this.onTerminate,
    required this.onOpenCli,
  });

  @override
  Widget build(BuildContext context) {
    final connected = connectionStatus == ConnectionStatus.connected;
    final busy = isStarting || isTerminating;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Text(
              'Galaxy Server',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: Color(0xFFCBD5E1),
              ),
            ),
            const Spacer(),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
              decoration: BoxDecoration(
                color:
                    (connected
                            ? const Color(0xFF10B981)
                            : const Color(0xFF94A3B8))
                        .withValues(alpha: .1),
                borderRadius: BorderRadius.circular(99),
                border: Border.all(
                  color:
                      (connected
                              ? const Color(0xFF10B981)
                              : const Color(0xFF64748B))
                          .withValues(alpha: .38),
                ),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    width: 6,
                    height: 6,
                    decoration: BoxDecoration(
                      color: connected
                          ? const Color(0xFF34D399)
                          : const Color(0xFF94A3B8),
                      shape: BoxShape.circle,
                    ),
                  ),
                  const SizedBox(width: 6),
                  Text(
                    connectionStatus.label.toUpperCase(),
                    style: TextStyle(
                      color: connected
                          ? const Color(0xFF6EE7B7)
                          : const Color(0xFFCBD5E1),
                      fontSize: 8.5,
                      fontWeight: FontWeight.w800,
                      letterSpacing: .55,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        LayoutBuilder(
          builder: (context, constraints) {
            final compact = constraints.maxWidth < 540;
            final address = TextField(
              controller: baseUrlController,
              style: const TextStyle(fontSize: 12.5, color: Color(0xFFF1F5F9)),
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
            );
            final connect = TextButton(
              onPressed: busy ? null : onConnect,
              style: TextButton.styleFrom(
                foregroundColor: const Color(0xFF22D3EE),
                minimumSize: const Size(92, 42),
                padding: const EdgeInsets.symmetric(horizontal: 16),
              ),
              child: const Text('Connect', style: TextStyle(fontSize: 12)),
            );
            if (compact) {
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  address,
                  Align(alignment: Alignment.centerRight, child: connect),
                ],
              );
            }
            return Row(
              children: [
                Expanded(child: address),
                const SizedBox(width: 8),
                connect,
              ],
            );
          },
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
              const Text(
                'LOCAL SERVER CONTROLS',
                style: TextStyle(
                  color: Color(0xFF718096),
                  fontSize: 8,
                  fontWeight: FontWeight.w800,
                  letterSpacing: .8,
                ),
              ),
              const SizedBox(height: 9),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  if (runtimeAvailable)
                    OutlinedButton.icon(
                      onPressed: busy ? null : onStart,
                      style: OutlinedButton.styleFrom(
                        foregroundColor: const Color(0xFF6EE7B7),
                        side: const BorderSide(color: Color(0xFF10B981)),
                        minimumSize: const Size(136, 44),
                        padding: const EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 10,
                        ),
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
                  if (runtimeAvailable)
                    OutlinedButton.icon(
                      onPressed: busy ? null : onTerminate,
                      style: OutlinedButton.styleFrom(
                        foregroundColor: const Color(0xFFFDA4AF),
                        side: const BorderSide(color: Color(0xFFF43F5E)),
                        minimumSize: const Size(174, 44),
                        padding: const EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 10,
                        ),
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
                  OutlinedButton.icon(
                    onPressed: busy ? null : onOpenCli,
                    style: OutlinedButton.styleFrom(
                      foregroundColor: const Color(0xFF93C5FD),
                      side: const BorderSide(color: Color(0xFF3B82F6)),
                      minimumSize: const Size(136, 44),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 16,
                        vertical: 10,
                      ),
                    ),
                    icon: const Icon(Icons.terminal_rounded, size: 16),
                    label: const Text('Open CLI'),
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
