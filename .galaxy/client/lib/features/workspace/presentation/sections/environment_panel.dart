import 'package:flutter/material.dart';

import '../../../../models/assistant_state.dart';
import '../../../../theme/galaxy_theme.dart';

class WorkspaceEnvironmentPanel extends StatefulWidget {
  final ConnectionStatus connection;
  final Map<String, dynamic>? environmentStatus;
  final Future<bool> Function(String name, String value) onUpdateEnvironment;
  final Future<String?> Function(String name) onRevealEnvironment;
  final Future<bool> Function(String name) onRemoveEnvironment;
  final Future<void> Function() onRefreshEnvironment;
  final Future<bool> Function() onMigrateLegacyCredentials;

  const WorkspaceEnvironmentPanel({
    super.key,
    required this.connection,
    required this.environmentStatus,
    required this.onUpdateEnvironment,
    required this.onRevealEnvironment,
    required this.onRemoveEnvironment,
    required this.onRefreshEnvironment,
    required this.onMigrateLegacyCredentials,
  });

  @override
  State<WorkspaceEnvironmentPanel> createState() =>
      _WorkspaceEnvironmentPanelState();
}

class _WorkspaceEnvironmentPanelState extends State<WorkspaceEnvironmentPanel> {
  final Map<String, String> _revealedEnvironmentValues = {};
  final Set<String> _environmentBusy = {};
  final Set<String> _hoveredEnvironmentActions = {};
  bool _migrationBusy = false;
  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final groups = widget.environmentStatus?['groups'] as List? ?? const [];
    final configured = groups.fold<int>(0, (sum, group) {
      final items = (group as Map)['items'] as List? ?? const [];
      return sum +
          items.where((item) => (item as Map)['configured'] == true).length;
    });
    final total = groups.fold<int>(
      0,
      (sum, group) => sum + (((group as Map)['items'] as List?)?.length ?? 0),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: _sectionTitle(
                'Environment & integrations',
                'Manage the credentials Galaxy uses to connect your services',
              ),
            ),
            Text(
              '$configured/$total',
              style: TextStyle(
                color: palette.accent,
                fontWeight: FontWeight.w700,
              ),
            ),
          ],
        ),
        if (widget.environmentStatus?['legacy_plaintext_present'] == true)
          Container(
            width: double.infinity,
            margin: const EdgeInsets.only(bottom: 12),
            padding: const EdgeInsets.all(13),
            decoration: BoxDecoration(
              color: const Color(0xFF3A2B13),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0xFF9A6B21)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Older credentials are still in .env', style: TextStyle(color: Color(0xFFFFD58A), fontWeight: FontWeight.w700)),
                const SizedBox(height: 5),
                const Text('Encrypt a copy into Galaxy’s local database. This keeps .env unchanged; remove it separately after reviewing the migrated values.', style: TextStyle(color: Color(0xFFE5D8BC), fontSize: 11)),
                const SizedBox(height: 7),
                Align(
                  alignment: Alignment.centerRight,
                  child: FilledButton.icon(
                    onPressed: _migrationBusy ? null : _migrateLegacyCredentials,
                    icon: _migrationBusy
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.lock_rounded, size: 15),
                    label: const Text('Encrypt legacy credentials'),
                  ),
                ),
              ],
            ),
          ),
        const SizedBox(height: 10),
        Container(
          width: double.infinity,
          margin: const EdgeInsets.only(bottom: 12),
          padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 11),
          decoration: BoxDecoration(
            color: palette.panel.withValues(alpha: .84),
            borderRadius: BorderRadius.circular(13),
            border: Border.all(color: palette.border.withValues(alpha: .9)),
            boxShadow: [
              BoxShadow(
                color: palette.accent.withValues(alpha: .06),
                blurRadius: 20,
                offset: const Offset(0, 7),
              ),
            ],
          ),
          child: Row(
            children: [
              Icon(Icons.shield_rounded, size: 17, color: palette.accent),
              const SizedBox(width: 9),
              Expanded(
                child: Text(
                  'Credentials stay private',
                  style: TextStyle(
                    color: palette.textPrimary,
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              Text(
                '$configured configured',
                style: TextStyle(
                  color: palette.textSecondary,
                  fontSize: 10,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
        ),
        if (groups.isEmpty)
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: const Color(0xB3121A29),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0xFF233047)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    widget.connection == ConnectionStatus.connected
                        ? 'Configuration could not be loaded. Check the backend version or retry.'
                        : 'Connect the backend to view configuration status.',
                    style: const TextStyle(
                      color: Color(0xFFADB9CB),
                      fontSize: 12,
                    ),
                  ),
                ),
                TextButton.icon(
                  onPressed: widget.onRefreshEnvironment,
                  icon: const Icon(Icons.refresh_rounded, size: 16),
                  label: const Text('Retry'),
                ),
              ],
            ),
          ),
        for (final group in groups)
          Container(
            margin: const EdgeInsets.only(bottom: 9),
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  palette.panel.withValues(alpha: .96),
                  palette.surface.withValues(alpha: .92),
                ],
              ),
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: palette.border.withValues(alpha: .92)),
              boxShadow: [
                BoxShadow(
                  color: palette.accent.withValues(alpha: .055),
                  blurRadius: 22,
                  offset: const Offset(0, 8),
                ),
                const BoxShadow(
                  color: Color(0x25000000),
                  blurRadius: 8,
                  offset: Offset(0, 3),
                ),
              ],
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 30,
                      height: 30,
                      decoration: BoxDecoration(
                        color: palette.accent.withValues(alpha: .12),
                        borderRadius: BorderRadius.circular(9),
                        border: Border.all(
                          color: palette.accent.withValues(alpha: .28),
                        ),
                      ),
                      child: Icon(
                        _environmentGroupIcon('${(group as Map)['name']}'),
                        size: 16,
                        color: palette.accent,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        '${group['name']}',
                        style: TextStyle(
                          color: palette.textPrimary,
                          fontWeight: FontWeight.w700,
                          fontSize: 12,
                        ),
                      ),
                    ),
                    Text(
                      '${(group['items'] as List? ?? const []).where((item) => (item as Map)['configured'] == true).length}/${(group['items'] as List? ?? const []).length}',
                      style: TextStyle(
                        color: palette.textSecondary,
                        fontSize: 10,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 9),
                Divider(
                  height: 1,
                  color: palette.border.withValues(alpha: .76),
                ),
                const SizedBox(height: 5),
                for (final item in (group['items'] as List? ?? const []))
                  Builder(
                    builder: (context) {
                      final indicator = Row(
                        children: [
                          Icon(
                            (item as Map)['configured'] == true
                                ? Icons.check_circle_rounded
                                : Icons.radio_button_unchecked_rounded,
                            size: 14,
                            color: (item['configured'] == true)
                                ? const Color(0xFF34D399)
                                : const Color(0xFF64748B),
                          ),
                          const SizedBox(width: 7),
                          Expanded(
                            child: Text(
                              '${item['name']}',
                              style: const TextStyle(
                                color: Color(0xFFADB9CB),
                                fontSize: 11,
                              ),
                            ),
                          ),
                        ],
                      );
                      final name = '${item['name']}';
                      final configured = item['configured'] == true;
                      final revealed = _revealedEnvironmentValues.containsKey(
                        name,
                      );
                      return Column(
                        children: [
                          Row(
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: [
                              Expanded(child: indicator),
                              const SizedBox(width: 12),
                              SizedBox(
                                width: 130,
                                child: Row(
                                  mainAxisAlignment: MainAxisAlignment.end,
                                  children: [
                                    _environmentAction(
                                      actionKey: '$name:reveal',
                                      tooltip: configured
                                          ? (revealed ? 'Hide value' : 'Show value')
                                          : 'Not set',
                                      onPressed: !configured || _environmentBusy.contains(name)
                                          ? null
                                          : () => _toggleEnvironmentReveal(name),
                                      palette: palette,
                                      icon: Icon(
                                        revealed
                                            ? Icons.visibility_off_rounded
                                            : Icons.visibility_rounded,
                                        size: 17,
                                      ),
                                    ),
                                    const SizedBox(width: 7),
                                    _environmentAction(
                                      actionKey: '$name:edit',
                                      tooltip: configured ? 'Replace value' : 'Set value',
                                      onPressed: () => _editEnvironment(item),
                                      palette: palette,
                                      icon: Icon(
                                        configured ? Icons.edit_rounded : Icons.add_rounded,
                                        size: 17,
                                      ),
                                    ),
                                    const SizedBox(width: 7),
                                    if (configured)
                                      _environmentAction(
                                        actionKey: '$name:remove',
                                        tooltip: 'Remove value',
                                        onPressed: _environmentBusy.contains(name)
                                            ? null
                                            : () => _removeEnvironment(name),
                                        palette: palette,
                                        icon: const Icon(
                                          Icons.delete_outline_rounded,
                                          size: 17,
                                        ),
                                      )
                                    else
                                      const SizedBox(width: 38),
                                  ],
                                ),
                              ),
                            ],
                          ),
                          if (revealed)
                            AnimatedSize(
                              duration: const Duration(milliseconds: 190),
                              curve: Curves.easeOutCubic,
                              child: Container(
                                width: double.infinity,
                                margin: const EdgeInsets.only(
                                  top: 4,
                                  bottom: 8,
                                ),
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 12,
                                  vertical: 11,
                                ),
                                decoration: BoxDecoration(
                                  color: palette.background.withValues(
                                    alpha: .9,
                                  ),
                                  borderRadius: BorderRadius.circular(11),
                                  border: Border.all(
                                    color: palette.accent.withValues(
                                      alpha: .32,
                                    ),
                                  ),
                                  boxShadow: [
                                    BoxShadow(
                                      color: palette.accent.withValues(
                                        alpha: .055,
                                      ),
                                      blurRadius: 12,
                                    ),
                                  ],
                                ),
                                child: SelectableText(
                                  _revealedEnvironmentValues[name] ?? '',
                                  style: TextStyle(
                                    color: palette.textPrimary,
                                    fontFamily: 'monospace',
                                    fontSize: 12,
                                    height: 1.35,
                                  ),
                                ),
                              ),
                            ),
                        ],
                      );
                    },
                  ),
              ],
            ),
          ),
        if (widget.environmentStatus?['restart_required_after_update'] == true)
          Text(
            'Updated settings may need a backend restart before connected tools use them.',
            style: TextStyle(color: palette.textSecondary, fontSize: 11),
          ),
      ],
    );
  }

  Future<void> _migrateLegacyCredentials() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Encrypt credentials from .env?'),
        content: const Text(
          'Galaxy will copy allowlisted values into the encrypted credentials database. Your .env file will remain untouched. Continue?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Encrypt copy'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _migrationBusy = true);
    final success = await widget.onMigrateLegacyCredentials();
    if (mounted) {
      setState(() => _migrationBusy = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            success
                ? '.env credentials copied into encrypted storage.'
                : 'Could not migrate credentials.',
          ),
        ),
      );
    }
  }

  Widget _environmentAction({
    required String actionKey,
    required String tooltip,
    required VoidCallback? onPressed,
    required GalaxyPalette palette,
    required Widget icon,
  }) {
    final hovered =
        _hoveredEnvironmentActions.contains(actionKey) && onPressed != null;
    return MouseRegion(
      cursor: onPressed == null
          ? SystemMouseCursors.basic
          : SystemMouseCursors.click,
      onEnter: onPressed == null
          ? null
          : (_) => setState(() => _hoveredEnvironmentActions.add(actionKey)),
      onExit: (_) =>
          setState(() => _hoveredEnvironmentActions.remove(actionKey)),
      child: Tooltip(
        message: tooltip,
        child: AnimatedScale(
          scale: hovered ? 1.08 : 1,
          duration: const Duration(milliseconds: 150),
          curve: Curves.easeOutCubic,
          child: Material(
            color: Colors.transparent,
            child: InkWell(
              onTap: onPressed,
              borderRadius: BorderRadius.circular(10),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 150),
                curve: Curves.easeOutCubic,
                width: 38,
                height: 34,
                decoration: BoxDecoration(
                  color: hovered
                      ? palette.accent.withValues(alpha: .14)
                      : palette.surface.withValues(alpha: .56),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(
                    color: hovered
                        ? palette.accent.withValues(alpha: .78)
                        : palette.border.withValues(alpha: .72),
                    width: hovered ? 1.2 : .8,
                  ),
                  boxShadow: hovered
                      ? [
                          BoxShadow(
                            color: palette.accent.withValues(alpha: .24),
                            blurRadius: 12,
                            spreadRadius: 1,
                          ),
                        ]
                      : const [],
                ),
                child: Center(
                  child: IconTheme(
                    data: IconThemeData(
                      color: onPressed == null
                          ? palette.textSecondary.withValues(alpha: .42)
                          : hovered
                          ? palette.accent
                          : palette.textSecondary,
                    ),
                    child: icon,
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  IconData _environmentGroupIcon(String name) {
    final value = name.toLowerCase();
    if (value.contains('provider')) return Icons.auto_awesome_rounded;
    if (value.contains('email')) return Icons.mark_email_read_rounded;
    if (value.contains('calendar')) return Icons.calendar_month_rounded;
    if (value.contains('weather') || value.contains('travel'))
      return Icons.route_rounded;
    if (value.contains('voice') || value.contains('tts'))
      return Icons.graphic_eq_rounded;
    if (value.contains('mcp')) return Icons.hub_rounded;
    return Icons.key_rounded;
  }

  Future<void> _toggleEnvironmentReveal(String name) async {
    if (_revealedEnvironmentValues.containsKey(name)) {
      setState(() => _revealedEnvironmentValues.remove(name));
      return;
    }
    setState(() => _environmentBusy.add(name));
    final value = await widget.onRevealEnvironment(name);
    if (!mounted) return;
    setState(() {
      _environmentBusy.remove(name);
      if (value != null) _revealedEnvironmentValues[name] = value;
    });
  }

  Future<void> _removeEnvironment(String name) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('Remove $name?'),
        content: const Text(
          'This clears the saved value from the backend environment file.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _environmentBusy.add(name));
    final removed = await widget.onRemoveEnvironment(name);
    if (!mounted) return;
    setState(() {
      _environmentBusy.remove(name);
      _revealedEnvironmentValues.remove(name);
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(removed ? '$name removed.' : 'Could not remove $name.'),
      ),
    );
  }

  Future<void> _editEnvironment(Map item) async {
    final name = item['name'] as String? ?? '';
    final controller = TextEditingController();
    final value = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF101827),
        title: Text(
          item['configured'] == true ? 'Replace $name' : 'Set $name',
          style: const TextStyle(color: Color(0xFFE2E8F0), fontSize: 17),
        ),
        content: TextField(
          controller: controller,
          autofocus: true,
          obscureText: item['secret'] == true,
          style: const TextStyle(color: Color(0xFFE2E8F0)),
          decoration: _fieldDecoration(
            item['configured'] == true
                ? 'Enter new value (current value is hidden)'
                : 'Enter value',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controller.text),
            child: const Text('Save'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (value == null || value.isEmpty || !mounted) return;
    final saved = await widget.onUpdateEnvironment(name, value);
    if (mounted)
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            saved
                ? '$name saved. Restart backend if the connected tool needs reload.'
                : 'Could not save $name.',
          ),
        ),
      );
  }
  InputDecoration _fieldDecoration(String label) => InputDecoration(
    labelText: label,
    labelStyle: const TextStyle(color: Color(0xFF8492A8)),
    filled: true,
    fillColor: const Color(0xFF0C1320),
    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(10),
      borderSide: const BorderSide(color: Color(0xFF233047)),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(10),
      borderSide: const BorderSide(color: Color(0xFF233047)),
    ),
  );
  Widget _sectionTitle(String title, String subtitle) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: const TextStyle(color: Color(0xFFE2E8F0), fontSize: 16, fontWeight: FontWeight.w600)),
      const SizedBox(height: 5),
      Text(subtitle, style: const TextStyle(color: Color(0xFF64748B), fontSize: 12)),
    ],
  );
}
