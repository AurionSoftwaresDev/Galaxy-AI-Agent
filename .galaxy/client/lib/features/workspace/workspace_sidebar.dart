import 'package:flutter/material.dart';

import '../../theme/galaxy_theme.dart';
import 'workspace_section.dart';

class WorkspaceSidebar extends StatelessWidget {
  final WorkspaceSection selected;
  final ValueChanged<WorkspaceSection> onSelect;
  final VoidCallback onChat;
  final VoidCallback onSettings;
  final VoidCallback onToggleCollapse;
  final bool compact;
  final bool chatOpen;

  const WorkspaceSidebar({
    super.key,
    required this.selected,
    required this.onSelect,
    required this.onChat,
    required this.onSettings,
    required this.onToggleCollapse,
    required this.compact,
    required this.chatOpen,
  });

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final accent = palette.accent;
    return Container(
      width: compact ? 66 : 208,
      decoration: BoxDecoration(
      color: palette.sidebarBackground,
        border: Border(right: BorderSide(color: palette.border)),
      ),
      child: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: EdgeInsets.fromLTRB(
                compact ? 0 : 14,
                12,
                compact ? 0 : 12,
                14,
              ),
              child: Row(
                mainAxisAlignment: compact
                    ? MainAxisAlignment.center
                    : MainAxisAlignment.start,
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(11),
                    child: Image.asset(
                      'assets/images/app_logo.png',
                      width: 40,
                      height: 40,
                      fit: BoxFit.cover,
                      errorBuilder: (context, error, stackTrace) => Container(
                        width: 40,
                        height: 40,
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(11),
                          gradient: LinearGradient(
                            colors: [palette.accent, palette.accentSecondary],
                          ),
                        ),
                        child: const Icon(
                          Icons.auto_awesome_rounded,
                          color: Color(0xFF07111B),
                          size: 21,
                        ),
                      ),
                    ),
                  ),
                  if (!compact) ...[
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        'Galaxy AI',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          color: palette.textPrimary,
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          letterSpacing: .2,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
            Expanded(
              child: SingleChildScrollView(
                child: Column(
                  children: [
                    _item(
                      Icons.dashboard_rounded,
                      'Overview',
                      WorkspaceSection.overview,
                      accent,
                    ),
                    _item(
                      Icons.grid_view_rounded,
                      'Tools',
                      WorkspaceSection.tools,
                      accent,
                    ),
                    _item(
                      Icons.photo_library_rounded,
                      'Images',
                      WorkspaceSection.images,
                      accent,
                    ),
                    _item(
                      Icons.cloud_rounded,
                      'Weather',
                      WorkspaceSection.weather,
                      accent,
                    ),
                    _item(
                      Icons.tune_rounded,
                      'Environment',
                      WorkspaceSection.environment,
                      accent,
                    ),
                    _item(
                      Icons.bolt_rounded,
                      'Activity',
                      WorkspaceSection.activity,
                      accent,
                    ),
                    _item(
                      Icons.graphic_eq_rounded,
                      'Voice',
                      WorkspaceSection.voice,
                      accent,
                    ),
                    _item(
                      Icons.record_voice_over_rounded,
                      'Voice & TTS',
                      WorkspaceSection.voiceTts,
                      accent,
                    ),
                    _item(
                      Icons.hub_rounded,
                      'LLM Providers',
                      WorkspaceSection.llmProviders,
                      accent,
                    ),
                    _entry(
                      Icons.forum_rounded,
                      'Chat',
                      chatOpen,
                      onChat,
                      accent,
                    ),
                    _action(
                      compact
                          ? Icons.keyboard_double_arrow_right_rounded
                          : Icons.keyboard_double_arrow_left_rounded,
                      compact ? 'Expand sidebar' : 'Collapse sidebar',
                      onToggleCollapse,
                      palette.textSecondary,
                    ),
                  ],
                ),
              ),
            ),
            _action(
              Icons.settings_rounded,
              'Settings',
              onSettings,
              const Color(0xFF94A3B8),
            ),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }

  Widget _item(
    IconData icon,
    String label,
    WorkspaceSection section,
    Color accent,
  ) {
    final active = selected == section;
    return _entry(icon, label, active, () => onSelect(section), accent);
  }

  Widget _action(
    IconData icon,
    String label,
    VoidCallback action,
    Color accent,
  ) => _entry(icon, label, false, action, accent);

  Widget _entry(
    IconData icon,
    String label,
    bool active,
    VoidCallback action,
    Color accent,
  ) {
    final color = active ? accent : const Color(0xFF94A3B8);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      child: Tooltip(
        message: label,
        child: Material(
          color: active ? accent.withValues(alpha: .12) : Colors.transparent,
          borderRadius: BorderRadius.circular(10),
          child: InkWell(
            onTap: action,
            borderRadius: BorderRadius.circular(10),
            child: SizedBox(
              height: 44,
              child: Row(
                mainAxisAlignment: compact
                    ? MainAxisAlignment.center
                    : MainAxisAlignment.start,
                children: [
                  const SizedBox(width: 12),
                  Icon(icon, color: color, size: 19),
                  if (!compact) ...[
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        label,
                        style: TextStyle(
                          color: color,
                          fontSize: 12.5,
                          fontWeight: active
                              ? FontWeight.w600
                              : FontWeight.w400,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
