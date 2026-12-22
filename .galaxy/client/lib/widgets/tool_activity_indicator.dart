import 'package:flutter/material.dart';

import '../models/assistant_state.dart';

/// Compact, animated view of the agent's current research or tool activity.
class ToolActivityIndicator extends StatelessWidget {
  final ToolActivity? toolActivity;

  const ToolActivityIndicator({super.key, required this.toolActivity});

  IconData _iconFor(ToolActivity activity) => switch (activity.kind) {
    ToolActivityKind.web => Icons.travel_explore_rounded,
    ToolActivityKind.local => Icons.folder_open_rounded,
    ToolActivityKind.system => Icons.memory_rounded,
    ToolActivityKind.generic => Icons.auto_awesome_rounded,
  };

  @override
  Widget build(BuildContext context) {
    final activity = toolActivity;
    final visible = activity != null &&
        (activity.isActive || activity.sourceDomains.isNotEmpty);

    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 260),
      switchInCurve: Curves.easeOutCubic,
      switchOutCurve: Curves.easeInCubic,
      transitionBuilder: (child, animation) => FadeTransition(
        opacity: animation,
        child: SlideTransition(
          position: Tween<Offset>(
            begin: const Offset(0, 0.12),
            end: Offset.zero,
          ).animate(animation),
          child: child,
        ),
      ),
      child: visible
          ? Padding(
              key: ValueKey('${activity.toolId}:${activity.statusText}'),
              padding: const EdgeInsets.only(top: 12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(
                        width: 29,
                        height: 29,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: const Color(0xFF818CF8).withValues(alpha: 0.12),
                          border: Border.all(
                            color: const Color(0xFF818CF8).withValues(alpha: 0.25),
                          ),
                        ),
                        child: activity.isActive
                            ? Padding(
                                padding: const EdgeInsets.all(7),
                                child: CircularProgressIndicator(
                                  strokeWidth: 1.8,
                                  valueColor: AlwaysStoppedAnimation<Color>(
                                    activity.kind == ToolActivityKind.web
                                        ? const Color(0xFF67E8F9)
                                        : const Color(0xFFA5B4FC),
                                  ),
                                ),
                              )
                            : Icon(
                                _iconFor(activity),
                                size: 15,
                                color: const Color(0xFF67E8F9),
                              ),
                      ),
                      const SizedBox(width: 9),
                      Text(
                        activity.statusText,
                        style: const TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w500,
                          letterSpacing: 0.15,
                          color: Color(0xFFD8DEFF),
                        ),
                      ),
                    ],
                  ),
                  if (activity.sourceDomains.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: activity.sourceDomains
                          .map((domain) => _SourceBadge(domain: domain))
                          .toList(growable: false),
                    ),
                  ],
                ],
              ),
            )
          : const SizedBox(height: 26),
    );
  }
}

class _SourceBadge extends StatelessWidget {
  final String domain;

  const _SourceBadge({required this.domain});

  @override
  Widget build(BuildContext context) {
    final label = domain.startsWith('www.') ? domain.substring(4) : domain;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
      decoration: BoxDecoration(
        color: const Color(0xFF1E293B).withValues(alpha: 0.78),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: const Color(0xFF475569).withValues(alpha: 0.55)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.public_rounded, size: 12, color: Color(0xFF67E8F9)),
          const SizedBox(width: 5),
          Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(fontSize: 10.5, color: Color(0xFFCBD5E1)),
          ),
        ],
      ),
    );
  }
}
