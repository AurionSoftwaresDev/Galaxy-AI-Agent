import 'package:flutter/material.dart';

import '../chat/models/generated_image.dart';
import '../../models/assistant_state.dart';
import '../../theme/galaxy_theme.dart';
import '../../state/assistant_controller.dart';
import 'generated_images_page.dart';
import 'llm_providers_page.dart';
import 'tools_catalog_page.dart';
import 'weather_page.dart';
import 'presentation/sections/environment_panel.dart';
import 'presentation/sections/dashboard_panels.dart';
import 'workspace_section.dart';
import 'voice_tts_page.dart';

class WorkspacePage extends StatefulWidget {
  final WorkspaceSection section;
  final ConnectionStatus connection;
  final AssistantState assistantState;
  final ToolActivity? activeTool;
  final AssistantError? error;
  final int messageCount;
  final Map<String, dynamic>? systemUsage;
  final Map<String, dynamic>? systemLogs;
  final Map<String, dynamic>? environmentStatus;
  final Map<String, dynamic>? toolCatalog;
  final List<GeneratedImage> generatedImages;
  final String imageBaseUrl;
  final Future<void> Function() onRefreshImages;
  final Future<void> Function() onRefreshToolCatalog;
  final Map<String, dynamic>? weatherSnapshot;
  final Map<String, dynamic>? ttsStatus;
  final Future<void> Function() onRefreshTts;
  final Future<bool> Function(Map<String, dynamic>) onSaveTtsSettings;
  final Future<bool> Function(String) onSaveElevenLabsKey;
  final Future<void> Function(String) onRunPrompt;
  final VoidCallback onReconnect;
  final Future<void> Function(String) onRefreshWeather;
  final Future<Map<String, dynamic>?> Function() onLoadWeatherLocation;
  final Future<bool> Function(Map<String, dynamic>) onSaveWeatherLocation;
  final Future<void> Function(String source) onRefreshLogs;
  final Future<bool> Function(String name, String value) onUpdateEnvironment;
  final Future<String?> Function(String name) onRevealEnvironment;
  final Future<bool> Function(String name) onRemoveEnvironment;
  final Future<void> Function() onRefreshEnvironment;
  final Future<bool> Function() onMigrateLegacyCredentials;
  final GalaxyThemeController themeController;
  final AssistantController assistantController;

  const WorkspacePage({
    super.key,
    required this.section,
    required this.connection,
    required this.assistantState,
    required this.activeTool,
    required this.error,
    required this.messageCount,
    required this.systemUsage,
    required this.systemLogs,
    required this.environmentStatus,
    required this.toolCatalog,
    required this.generatedImages,
    required this.imageBaseUrl,
    required this.onRefreshImages,
    required this.onRefreshToolCatalog,
    required this.weatherSnapshot,
    required this.ttsStatus,
    required this.onRefreshTts,
    required this.onSaveTtsSettings,
    required this.onSaveElevenLabsKey,
    required this.onRunPrompt,
    required this.onReconnect,
    required this.onRefreshWeather,
    required this.onLoadWeatherLocation,
    required this.onSaveWeatherLocation,
    required this.onRefreshLogs,
    required this.onUpdateEnvironment,
    required this.onRevealEnvironment,
    required this.onRemoveEnvironment,
    required this.onRefreshEnvironment,
    required this.onMigrateLegacyCredentials,
    required this.themeController,
    required this.assistantController,
  });

  @override
  State<WorkspacePage> createState() => _WorkspacePageState();
}

class _WorkspacePageState extends State<WorkspacePage> {
  final ScrollController _logsScrollController = ScrollController();
  bool _autoScrollLogs = true;
  bool _initialLogPositionSet = false;
  String _logSource = 'agent';
  @override
  void dispose() {
    _logsScrollController.dispose();
    super.dispose();
  }

  @override
  void didUpdateWidget(covariant WorkspacePage oldWidget) {
    super.didUpdateWidget(oldWidget);
    final oldLines = oldWidget.systemLogs?['lines'] as List? ?? const [];
    final newLines = widget.systemLogs?['lines'] as List? ?? const [];
    final changed =
        oldLines.length != newLines.length ||
        (oldLines.isNotEmpty &&
            newLines.isNotEmpty &&
            oldLines.last != newLines.last) ||
        oldWidget.systemLogs?['source'] != widget.systemLogs?['source'];
    if (_autoScrollLogs && (changed || oldWidget.systemLogs == null)) {
      _scrollLogsToLatest(animate: oldWidget.systemLogs != null);
    }
  }

  void _scrollLogsToLatest({required bool animate}) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_logsScrollController.hasClients) return;
      final position = _logsScrollController.position;
      if (animate) {
        _logsScrollController.animateTo(
          position.maxScrollExtent,
          duration: const Duration(milliseconds: 240),
          curve: Curves.easeOutCubic,
        );
      } else {
        _logsScrollController.jumpTo(position.maxScrollExtent);
      }
    });
  }

  bool get _sectionOwnsScrollableViewport => switch (widget.section) {
    WorkspaceSection.tools ||
    WorkspaceSection.images ||
    WorkspaceSection.llmProviders => true,
    _ => false,
  };

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 1080;
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final pagePadding = EdgeInsets.all(wide ? 32 : 18);
    return Container(
      decoration: BoxDecoration(
        gradient: RadialGradient(
          center: Alignment(0.65, -0.8),
          radius: 1.25,
          colors: [palette.panel, palette.background],
        ),
      ),
      child: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final content = _content(context, wide);
            if (_sectionOwnsScrollableViewport) {
              // These pages contain Expanded/ListView children, so they need a
              // finite viewport and must not be placed inside a scroll view.
              return Padding(
                padding: pagePadding,
                child: Align(
                  alignment: Alignment.topLeft,
                  child: SizedBox(
                    width: (constraints.maxWidth - pagePadding.horizontal)
                        .clamp(0.0, 1120.0)
                        .toDouble(),
                    height: (constraints.maxHeight - pagePadding.vertical)
                        .clamp(0.0, double.infinity)
                        .toDouble(),
                    child: content,
                  ),
                ),
              );
            }
            return SingleChildScrollView(
              padding: pagePadding,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1120),
                child: content,
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _content(BuildContext context, bool wide) {
    final section = widget.section;
    switch (section) {
      case WorkspaceSection.overview:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _heading('Good to see you', 'Your Galaxy workspace at a glance.'),
            const SizedBox(height: 24),
            Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                _statusCard(
                  'BACKEND',
                  widget.connection.label,
                  widget.connection == ConnectionStatus.connected
                      ? Icons.cloud_done_rounded
                      : Icons.cloud_off_rounded,
                  widget.connection == ConnectionStatus.connected
                      ? const Color(0xFF34D399)
                      : const Color(0xFFFBBF24),
                  wide,
                ),
                _statusCard(
                  'ASSISTANT',
                  widget.assistantState.displayLabel,
                  Icons.auto_awesome_rounded,
                  const Color(0xFF22D3EE),
                  wide,
                ),
                _statusCard(
                  'CHAT',
                  '${widget.messageCount} messages',
                  Icons.forum_rounded,
                  const Color(0xFFA78BFA),
                  wide,
                ),
              ],
            ),
            const SizedBox(height: 18),
            _dashboardPanels(context, wide),
            const SizedBox(height: 28),
            _sectionTitle(
              'Quick actions',
              'Ask Galaxy to use its available tools',
            ),
            const SizedBox(height: 12),
            _actionGrid(wide),
            if (widget.activeTool?.isActive == true) ...[
              const SizedBox(height: 24),
              _liveCard(
                'Tool running',
                widget.activeTool!.statusText,
                Icons.sync_rounded,
                const Color(0xFF22D3EE),
              ),
            ],
            if (widget.error != null) ...[
              const SizedBox(height: 14),
              _liveCard(
                'Needs attention',
                widget.error!.userMessage,
                Icons.warning_amber_rounded,
                const Color(0xFFFBBF24),
              ),
            ],
          ],
        );
      case WorkspaceSection.tools:
        return ToolsCatalogPage(
          catalog: widget.toolCatalog,
          connection: widget.connection,
          onRefresh: widget.onRefreshToolCatalog,
        );
      case WorkspaceSection.images:
        return GeneratedImagesPage(
          images: widget.generatedImages,
          imageBaseUrl: widget.imageBaseUrl,
          onRefresh: widget.onRefreshImages,
        );
      case WorkspaceSection.weather:
        return WeatherPage(
          snapshot: widget.weatherSnapshot,
          onRefresh: widget.onRefreshWeather,
          onLoadLocation: widget.onLoadWeatherLocation,
          onSaveLocation: widget.onSaveWeatherLocation,
        );
      case WorkspaceSection.environment:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _heading(
              'Environment',
              'Manage API keys and local integration configuration.',
            ),
            const SizedBox(height: 22),
            _environmentPanel(),
          ],
        );
      case WorkspaceSection.activity:
        final recentToolCalls =
            (widget.systemLogs?['lines'] as List? ?? const [])
                .where((line) => '$line'.contains('AI Agent Called'))
                .toList()
                .reversed
                .take(12)
                .toList();
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _heading(
              'Live activity',
              'Current connection and tool execution from the backend stream.',
            ),
            const SizedBox(height: 24),
            _liveCard(
              'Backend connection',
              widget.connection.label,
              widget.connection == ConnectionStatus.connected
                  ? Icons.wifi_rounded
                  : Icons.wifi_off_rounded,
              widget.connection == ConnectionStatus.connected
                  ? const Color(0xFF34D399)
                  : const Color(0xFFFBBF24),
            ),
            const SizedBox(height: 12),
            _liveCard(
              widget.activeTool?.isActive == true
                  ? 'Tool in progress'
                  : 'No active tool',
              widget.activeTool?.isActive == true
                  ? widget.activeTool!.statusText
                  : 'Run a task to see live tool activity here.',
              Icons.bolt_rounded,
              const Color(0xFF22D3EE),
            ),
            if (widget.error != null) ...[
              const SizedBox(height: 12),
              _liveCard(
                'Latest error',
                widget.error!.userMessage,
                Icons.error_outline_rounded,
                const Color(0xFFF87171),
              ),
            ],
            const SizedBox(height: 18),
            OutlinedButton.icon(
              onPressed: widget.onReconnect,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Reconnect backend'),
            ),
            const SizedBox(height: 20),
            WorkspaceInfoPanel(
              title: 'Recent tool activity',
              icon: Icons.bolt_rounded,
              rows: recentToolCalls.isEmpty
                  ? [
                      (
                        'Activity',
                        'No tool calls found in the recent agent log window.',
                      ),
                    ]
                  : recentToolCalls.map((line) {
                      final match = RegExp(r'AI Agent Called (.+?) Tool')
                          .firstMatch('$line');
                      return ('Tool', match?.group(1) ?? '$line');
                    }).toList(),
            ),
            const SizedBox(height: 16),
            _logsPanel(),
          ],
        );
      case WorkspaceSection.voice:
        return Center(
          child: _liveCard(
            'Voice workspace',
            'Use the Voice tab to open the orb and microphone controls.',
            Icons.graphic_eq_rounded,
            const Color(0xFF22D3EE),
          ),
        );
      case WorkspaceSection.voiceTts:
        return VoiceTtsPage(
          status: widget.ttsStatus,
          onRefresh: widget.onRefreshTts,
          onSaveSettings: widget.onSaveTtsSettings,
          onSaveElevenLabsKey: widget.onSaveElevenLabsKey,
        );
      case WorkspaceSection.llmProviders:
        return LlmProvidersPage(controller: widget.assistantController);
    }
  }

  Widget _dashboardPanels(BuildContext context, bool wide) =>
      WorkspaceDashboardPanels(usage: widget.systemUsage, wide: wide);
  Widget _environmentPanel() => WorkspaceEnvironmentPanel(
    connection: widget.connection,
    environmentStatus: widget.environmentStatus,
    onUpdateEnvironment: widget.onUpdateEnvironment,
    onRevealEnvironment: widget.onRevealEnvironment,
    onRemoveEnvironment: widget.onRemoveEnvironment,
    onRefreshEnvironment: widget.onRefreshEnvironment,
    onMigrateLegacyCredentials: widget.onMigrateLegacyCredentials,
  );
  Widget _logsPanel() {
    final logs = widget.systemLogs?['lines'] as List? ?? const [];
    if (!_initialLogPositionSet && logs.isNotEmpty && _autoScrollLogs) {
      _initialLogPositionSet = true;
      _scrollLogsToLatest(animate: false);
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: _sectionTitle(
                'Recent logs',
                'Secret-like values are redacted in the dashboard',
              ),
            ),
            PopupMenuButton<String>(
              tooltip: 'Choose log stream',
              color: const Color(0xFF111B2B),
              elevation: 16,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(13),
                side: const BorderSide(color: Color(0xFF2B3A52)),
              ),
              onSelected: (value) {
                setState(() => _logSource = value);
                widget.onRefreshLogs(value);
              },
              itemBuilder: (context) => [
                _logMenuItem(
                  'agent',
                  'Agent runtime',
                  Icons.auto_awesome_rounded,
                ),
                _logMenuItem('server', 'Server', Icons.dns_rounded),
              ],
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 11,
                  vertical: 8,
                ),
                decoration: BoxDecoration(
                  color: const Color(0xFF111B2B),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: const Color(0xFF2B3A52)),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      _logSource == 'agent'
                          ? Icons.auto_awesome_rounded
                          : Icons.dns_rounded,
                      size: 16,
                      color: const Color(0xFF22D3EE),
                    ),
                    const SizedBox(width: 7),
                    Text(
                      _logSource == 'agent' ? 'Agent logs' : 'Server logs',
                      style: const TextStyle(
                        color: Color(0xFFE2E8F0),
                        fontSize: 11.5,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(width: 5),
                    const Icon(
                      Icons.expand_more_rounded,
                      size: 17,
                      color: Color(0xFF8492A8),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(width: 6),
            Tooltip(
              message: _autoScrollLogs
                  ? 'Auto-scroll is on'
                  : 'Auto-scroll is off',
              child: OutlinedButton.icon(
                onPressed: () {
                  setState(() => _autoScrollLogs = !_autoScrollLogs);
                  if (_autoScrollLogs) _scrollLogsToLatest(animate: false);
                },
                icon: Icon(
                  _autoScrollLogs
                      ? Icons.vertical_align_bottom_rounded
                      : Icons.pause_rounded,
                  size: 15,
                ),
                label: Text(_autoScrollLogs ? 'Follow' : 'Paused'),
                style: OutlinedButton.styleFrom(
                  foregroundColor: _autoScrollLogs
                      ? const Color(0xFF67E8F9)
                      : const Color(0xFF94A3B8),
                  side: const BorderSide(color: Color(0xFF2B3A52)),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 9,
                    vertical: 7,
                  ),
                  textStyle: const TextStyle(
                    fontSize: 10.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Container(
          height: 260,
          width: double.infinity,
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFF080D15),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: const Color(0xFF233047)),
          ),
          child: logs.isEmpty
              ? const Center(
                  child: Text(
                    'No log entries yet.',
                    style: TextStyle(color: Color(0xFF8492A8)),
                  ),
                )
              : ListView.builder(
                  controller: _logsScrollController,
                  reverse: false,
                  itemCount: logs.length,
                  itemBuilder: (context, index) => Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          width: 3,
                          height: 18,
                          margin: const EdgeInsets.only(right: 9, top: 2),
                          decoration: BoxDecoration(
                            color: _severityColor('${logs[index]}'),
                            borderRadius: BorderRadius.circular(4),
                          ),
                        ),
                        Expanded(
                          child: SelectableText(
                            '${logs[index]}',
                            style: TextStyle(
                              color: _severityColor('${logs[index]}')
                                  .withValues(alpha: .92),
                              fontSize: 10.5,
                              fontFamily: 'monospace',
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
        ),
      ],
    );
  }

  PopupMenuItem<String> _logMenuItem(
    String value,
    String label,
    IconData icon,
  ) => PopupMenuItem<String>(
    value: value,
    child: Row(
      children: [
        Icon(
          icon,
          size: 17,
          color: _logSource == value
              ? const Color(0xFF22D3EE)
              : const Color(0xFF8492A8),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            label,
            style: const TextStyle(color: Color(0xFFE2E8F0), fontSize: 12),
          ),
        ),
        if (_logSource == value)
          const Icon(Icons.check_rounded, size: 16, color: Color(0xFF34D399)),
      ],
    ),
  );

  Color _severityColor(String line) {
    final level = RegExp(
      r'\b(CRITICAL|ERROR|WARNING|WARN|INFO|DEBUG)\b',
      caseSensitive: false,
    ).firstMatch(line)?.group(1)?.toUpperCase();
    return switch (level) {
      'CRITICAL' || 'ERROR' => const Color(0xFFF87171),
      'WARNING' || 'WARN' => const Color(0xFFFBBF24),
      'INFO' => const Color(0xFF67E8F9),
      'DEBUG' => const Color(0xFF94A3B8),
      _ => const Color(0xFFCBD5E1),
    };
  }

  Widget _actionGrid(bool wide) {
    final actions = <(String, String, IconData, String)>[
      (
        'Route estimate',
        'Distance and travel time between places',
        Icons.route_rounded,
        'Ask me for a route estimate between two places',
      ),
      (
        'Find information',
        'Search the web or research a topic',
        Icons.travel_explore_rounded,
        'Search the web for the latest information about ',
      ),
      (
        'Files & folders',
        'Read, organize, or inspect files',
        Icons.folder_open_rounded,
        'Help me inspect my files',
      ),
      (
        'Email',
        'Review recent email or draft a message',
        Icons.mail_outline_rounded,
        'Show my recent emails',
      ),
      (
        'Calendar',
        'Find upcoming calendar events',
        Icons.calendar_month_rounded,
        'Show my upcoming calendar events',
      ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = wide ? 2 : 1;
        final width = (constraints.maxWidth - (columns - 1) * 12) / columns;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: actions
              .map(
                (item) => SizedBox(
                  width: width,
                  child: _actionCard(item.$1, item.$2, item.$3, item.$4),
                ),
              )
              .toList(),
        );
      },
    );
  }

  Widget _actionCard(
    String title,
    String subtitle,
    IconData icon,
    String prompt,
  ) => Material(
    color: const Color(0xB3121A29),
    borderRadius: BorderRadius.circular(14),
    child: InkWell(
      onTap: () => widget.onRunPrompt(prompt),
      borderRadius: BorderRadius.circular(14),
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: const Color(0xFF233047)),
        ),
        child: Row(
          children: [
            Container(
              width: 38,
              height: 38,
              decoration: BoxDecoration(
                color: const Color(0xFF22D3EE).withValues(alpha: .10),
                borderRadius: BorderRadius.circular(11),
              ),
              child: Icon(icon, color: const Color(0xFF22D3EE), size: 19),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(
                      color: Color(0xFFE2E8F0),
                      fontWeight: FontWeight.w600,
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    subtitle,
                    style: const TextStyle(
                      color: Color(0xFF8492A8),
                      fontSize: 11.5,
                    ),
                  ),
                ],
              ),
            ),
            const Icon(
              Icons.arrow_outward_rounded,
              color: Color(0xFF64748B),
              size: 16,
            ),
          ],
        ),
      ),
    ),
  );

  Widget _heading(String title, String subtitle) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        title,
        style: const TextStyle(
          color: Color(0xFFF1F5F9),
          fontSize: 25,
          fontWeight: FontWeight.w700,
          letterSpacing: -.3,
        ),
      ),
      const SizedBox(height: 7),
      Text(
        subtitle,
        style: const TextStyle(color: Color(0xFF8492A8), fontSize: 13),
      ),
    ],
  );
  Widget _sectionTitle(String title, String subtitle) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        title,
        style: const TextStyle(
          color: Color(0xFFE2E8F0),
          fontSize: 16,
          fontWeight: FontWeight.w600,
        ),
      ),
      const SizedBox(height: 5),
      Text(
        subtitle,
        style: const TextStyle(color: Color(0xFF64748B), fontSize: 12),
      ),
    ],
  );

  Widget _statusCard(
    String label,
    String value,
    IconData icon,
    Color color,
    bool wide,
  ) => SizedBox(
    width: wide ? 220 : 165,
    child: _liveCard(label, value, icon, color),
  );

  Widget _liveCard(String title, String value, IconData icon, Color color) =>
      Builder(
        builder: (context) {
          final palette = Theme.of(context).extension<GalaxyPalette>()!;
          return Container(
            width: double.infinity,
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: palette.panel.withValues(alpha: .86),
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: palette.border),
            ),
            child: Row(
              children: [
                Icon(icon, color: color, size: 19),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: TextStyle(
                          color: palette.textSecondary,
                          fontSize: 10,
                          fontWeight: FontWeight.w700,
                          letterSpacing: .8,
                        ),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        value,
                        style: TextStyle(
                          color: palette.textPrimary,
                          fontSize: 13,
                        ),
                        maxLines: 3,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          );
        },
      );
}
