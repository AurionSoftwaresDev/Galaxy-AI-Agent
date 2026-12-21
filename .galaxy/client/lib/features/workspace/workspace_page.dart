import 'package:flutter/material.dart';

import '../chat/models/generated_image.dart';
import '../../models/assistant_state.dart';
import '../../theme/galaxy_theme.dart';
import '../../state/assistant_controller.dart';
import 'generated_images_page.dart';
import 'llm_providers_page.dart';
import 'tools_catalog_page.dart';
import 'weather_page.dart';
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
  final Map<String, String> _revealedEnvironmentValues = {};
  final Set<String> _environmentBusy = {};
  final Set<String> _hoveredEnvironmentActions = {};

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
            _infoPanel(
              context,
              'Recent tool activity',
              Icons.bolt_rounded,
              recentToolCalls.isEmpty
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

  Widget _dashboardPanels(BuildContext context, bool wide) {
    final usage = widget.systemUsage;
    final memory = usage?['memory'] as Map<String, dynamic>? ?? const {};
    final disk = usage?['disk'] as Map<String, dynamic>? ?? const {};
    final processor = usage?['processor'] as Map<String, dynamic>? ?? const {};
    final system = usage?['system'] as Map<String, dynamic>? ?? const {};
    final network = usage?['network'] as Map<String, dynamic>? ?? const {};
    final interfaces = network['interfaces'] as List? ?? const [];
    final gpus = usage?['gpu'] as List? ?? const [];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _sectionTitle(
          'Live system usage',
          'Updates every few seconds from this desktop backend',
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            _metricCard(
              context,
              'CPU',
              processor['usage_percent'],
              '%',
              Icons.memory_rounded,
              wide,
            ),
            _metricCard(
              context,
              'MEMORY',
              memory['percent'],
              '%',
              Icons.storage_rounded,
              wide,
            ),
            _metricCard(
              context,
              'DISK',
              disk['percent'],
              '%',
              Icons.save_rounded,
              wide,
            ),
          ],
        ),
        const SizedBox(height: 14),
        _infoPanel(
          context,
          'Processor & operating system',
          Icons.developer_board_rounded,
          [
            (
              'Processor',
              '${processor['name'] ?? system['architecture'] ?? 'Unknown'}',
            ),
            (
              'Cores',
              '${processor['physical_cores'] ?? '—'} physical · ${processor['logical_cores'] ?? '—'} logical',
            ),
            (
              'Frequency',
              processor['frequency_mhz'] == null
                  ? 'Unavailable'
                  : '${processor['frequency_mhz']} MHz',
            ),
            (
              'Per-core load',
              (processor['per_core_usage_percent'] as List? ?? const [])
                  .asMap()
                  .entries
                  .map(
                    (entry) =>
                        'Core ${entry.key + 1}: ${(entry.value as num).toStringAsFixed(0)}%',
                  )
                  .join(' · '),
            ),
            (
              'System',
              '${system['operating_system'] ?? 'Unknown'} ${system['os_release'] ?? ''} (${system['os_version'] ?? 'version unavailable'}) · ${system['architecture'] ?? ''}',
            ),
            (
              'Device / uptime',
              '${system['hostname'] ?? '—'} · ${_formatDuration(system['uptime_seconds'])}',
            ),
            ('Running processes', '${system['process_count'] ?? '—'}'),
          ],
        ),
        if ((processor['per_core_usage_percent'] as List? ?? const [])
            .isNotEmpty) ...[
          const SizedBox(height: 12),
          _coreUsagePanel(context, processor['per_core_usage_percent'] as List),
        ],
        const SizedBox(height: 12),
        _infoPanel(context, 'Memory, disk & graphics', Icons.memory_rounded, [
          (
            'RAM',
            '${_formatBytes(memory['used_bytes'])} used of ${_formatBytes(memory['total_bytes'])} · ${_formatBytes(memory['available_bytes'])} available',
          ),
          (
            'System disk (${disk['mount'] ?? 'system volume'})',
            '${_formatBytes(disk['used_bytes'])} used of ${_formatBytes(disk['total_bytes'])} · ${_formatBytes(disk['free_bytes'])} free',
          ),
          (
            'GPU',
            gpus.isEmpty
                ? 'No supported GPU telemetry detected'
                : gpus
                      .map(
                        (gpu) =>
                            '${gpu['name']} · ${gpu['load_percent']}% load · ${gpu['temperature_celsius']}°C',
                      )
                      .join('  |  '),
          ),
          (
            'Galaxy process',
            '${_formatBytes((usage?['process'] as Map<String, dynamic>?)?['memory_bytes'])} RAM · ${((usage?['process'] as Map<String, dynamic>?)?['threads'] ?? '—')} threads',
          ),
        ]),
        const SizedBox(height: 12),
        _infoPanel(context, 'Network', Icons.router_rounded, [
          (
            'Throughput',
            '↓ ${_formatBytes(network['received_bytes_per_second'])}/s  ·  ↑ ${_formatBytes(network['sent_bytes_per_second'])}/s',
          ),
          (
            'Interfaces',
            interfaces.isEmpty
                ? 'No network interfaces detected'
                : interfaces
                      .map((item) {
                        final addresses =
                            (item['addresses'] as List? ?? const []).join(', ');
                        final speed =
                            (item['speed_mbps'] as num?)?.toInt() ?? 0;
                        return '${item['name']}: ${item['is_up'] == true ? 'Up' : 'Down'}${speed > 0 ? ' · $speed Mbps' : ''}${addresses.isNotEmpty ? ' · $addresses' : ''}';
                      })
                      .join('  ·  '),
          ),
          (
            'Totals',
            'Received ${_formatBytes(network['total_bytes_received'])} · Sent ${_formatBytes(network['total_bytes_sent'])}',
          ),
        ]),
      ],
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

  String _formatBytes(dynamic value) {
    if (value is! num) return '—';
    var remaining = value.toDouble();
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var unit = 0;
    while (remaining >= 1024 && unit < units.length - 1) {
      remaining /= 1024;
      unit++;
    }
    return '${remaining.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  String _formatDuration(dynamic value) {
    if (value is! num) return '—';
    final duration = Duration(seconds: value.toInt());
    final days = duration.inDays;
    final hours = duration.inHours % 24;
    final minutes = duration.inMinutes % 60;
    return days > 0 ? '${days}d ${hours}h' : '${hours}h ${minutes}m';
  }

  Widget _infoPanel(
    BuildContext context,
    String title,
    IconData icon,
    List<(String, String)> rows,
  ) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: palette.panel.withValues(alpha: .86),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: palette.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 17, color: palette.accent),
              const SizedBox(width: 9),
              Text(
                title,
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
          const SizedBox(height: 11),
          for (final (label, value) in rows)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: LayoutBuilder(
                builder: (context, constraints) {
                  if (constraints.maxWidth < 460) {
                    return Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          label,
                          style: const TextStyle(
                            color: Color(0xFF718096),
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          value.isEmpty ? '—' : value,
                          style: const TextStyle(
                            color: Color(0xFFCAD5E4),
                            fontSize: 11.5,
                          ),
                        ),
                      ],
                    );
                  }
                  return Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      SizedBox(
                        width: 145,
                        child: Text(
                          label,
                          style: const TextStyle(
                            color: Color(0xFF718096),
                            fontSize: 11,
                          ),
                        ),
                      ),
                      Expanded(
                        child: Text(
                          value.isEmpty ? '—' : value,
                          style: const TextStyle(
                            color: Color(0xFFCAD5E4),
                            fontSize: 11.5,
                          ),
                        ),
                      ),
                    ],
                  );
                },
              ),
            ),
        ],
      ),
    );
  }

  Widget _metricCard(
    BuildContext context,
    String title,
    dynamic rawValue,
    String suffix,
    IconData icon,
    bool wide,
  ) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final value = rawValue is num ? rawValue.toStringAsFixed(1) : '—';
    final percent = rawValue is num
        ? (rawValue.toDouble() / 100).clamp(0.0, 1.0)
        : null;
    final meterColor = switch (title) {
      'CPU' => const Color(0xFF38BDF8),
      'MEMORY' => const Color(0xFFA78BFA),
      'DISK' => const Color(0xFF34D399),
      _ => palette.accent,
    };
    return SizedBox(
      width: wide ? 220 : 165,
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: palette.panel.withValues(alpha: .86),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: palette.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, size: 17, color: meterColor),
                const SizedBox(width: 8),
                Text(
                  title,
                  style: const TextStyle(
                    color: Color(0xFF8492A8),
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    letterSpacing: .7,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              '$value$suffix',
              style: const TextStyle(
                color: Color(0xFFE2E8F0),
                fontSize: 22,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 9),
            LinearProgressIndicator(
              value: percent,
              minHeight: 4,
              backgroundColor: palette.border,
              color: meterColor,
              borderRadius: BorderRadius.circular(4),
            ),
          ],
        ),
      ),
    );
  }

  Widget _coreUsagePanel(BuildContext context, List cores) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    const colors = [
      Color(0xFF38BDF8),
      Color(0xFFA78BFA),
      Color(0xFF34D399),
      Color(0xFFFBBF24),
      Color(0xFFFB7185),
      Color(0xFF2DD4BF),
    ];
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: palette.panel.withValues(alpha: .86),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: palette.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Per-core activity',
            style: TextStyle(
              color: palette.textPrimary,
              fontSize: 13,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 12),
          LayoutBuilder(
            builder: (context, constraints) {
              final columns = constraints.maxWidth > 650 ? 2 : 1;
              final rows = <Widget>[];
              for (var start = 0; start < cores.length; start += columns) {
                rows.add(
                  Row(
                    children: [
                      for (var offset = 0; offset < columns; offset++)
                        if (start + offset < cores.length)
                          Expanded(
                            child: Padding(
                              padding: EdgeInsets.only(
                                right: offset == 0 && columns == 2 ? 14 : 0,
                                bottom: 9,
                              ),
                              child: _coreMeter(
                                start + offset,
                                cores[start + offset],
                                colors,
                                palette,
                              ),
                            ),
                          )
                        else if (columns == 2)
                          const Expanded(child: SizedBox()),
                    ],
                  ),
                );
              }
              return Column(children: rows);
            },
          ),
        ],
      ),
    );
  }

  Widget _coreMeter(
    int index,
    dynamic value,
    List<Color> colors,
    GalaxyPalette palette,
  ) {
    final percent = value is num ? value.toDouble().clamp(0, 100) : 0.0;
    final color = colors[index % colors.length];
    return Row(
      children: [
        SizedBox(
          width: 48,
          child: Text(
            'Core ${index + 1}',
            style: TextStyle(color: palette.textSecondary, fontSize: 10),
          ),
        ),
        Expanded(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              value: percent / 100,
              minHeight: 7,
              color: color,
              backgroundColor: palette.border,
            ),
          ),
        ),
        SizedBox(
          width: 38,
          child: Text(
            '${percent.toStringAsFixed(0)}%',
            textAlign: TextAlign.end,
            style: TextStyle(
              color: color,
              fontSize: 10,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
      ],
    );
  }

  Widget _environmentPanel() {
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
                  style: TextStyle(color: palette.textPrimary, fontSize: 11, fontWeight: FontWeight.w600),
                ),
              ),
              Text(
                '$configured configured',
                style: TextStyle(color: palette.textSecondary, fontSize: 10, fontWeight: FontWeight.w600),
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
                        border: Border.all(color: palette.accent.withValues(alpha: .28)),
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
                        style: TextStyle(color: palette.textPrimary, fontWeight: FontWeight.w700, fontSize: 12),
                      ),
                    ),
                    Text(
                      '${(group['items'] as List? ?? const []).where((item) => (item as Map)['configured'] == true).length}/${(group['items'] as List? ?? const []).length}',
                      style: TextStyle(color: palette.textSecondary, fontSize: 10, fontWeight: FontWeight.w600),
                    ),
                  ],
                ),
                const SizedBox(height: 9),
                Divider(height: 1, color: palette.border.withValues(alpha: .76)),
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
                            children: [
                              Expanded(child: indicator),
                              _environmentAction(
                                actionKey: '$name:reveal',
                                tooltip: configured
                                    ? (revealed ? 'Hide value' : 'Show value')
                                    : 'Not set',
                                onPressed: !configured ||
                                        _environmentBusy.contains(name)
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
                              _environmentAction(
                                actionKey: '$name:edit',
                                tooltip: configured
                                    ? 'Replace value'
                                    : 'Set value',
                                onPressed: () => _editEnvironment(item),
                                palette: palette,
                                icon: Icon(
                                  configured
                                      ? Icons.edit_rounded
                                      : Icons.add_rounded,
                                  size: 17,
                                ),
                              ),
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
                                ),
                            ],
                          ),
                          if (revealed)
                            Container(
                              width: double.infinity,
                              margin: const EdgeInsets.only(top: 3, bottom: 7),
                              padding: const EdgeInsets.all(9),
                              decoration: BoxDecoration(
                                color: palette.background.withValues(alpha: .82),
                                borderRadius: BorderRadius.circular(10),
                                border: Border.all(
                                  color: palette.accent.withValues(alpha: .2),
                                ),
                              ),
                              child: SelectableText(
                                _revealedEnvironmentValues[name] ?? '',
                                style: TextStyle(
                                  color: palette.accent,
                                  fontFamily: 'monospace',
                                  fontSize: 11,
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

  Widget _environmentAction({
    required String actionKey,
    required String tooltip,
    required VoidCallback? onPressed,
    required GalaxyPalette palette,
    required Widget icon,
  }) {
    final hovered = _hoveredEnvironmentActions.contains(actionKey) &&
        onPressed != null;
    return MouseRegion(
      cursor: onPressed == null
          ? SystemMouseCursors.basic
          : SystemMouseCursors.click,
      onEnter: onPressed == null
          ? null
          : (_) => setState(() => _hoveredEnvironmentActions.add(actionKey)),
      onExit: (_) => setState(() => _hoveredEnvironmentActions.remove(actionKey)),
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
                width: 34,
                height: 34,
                decoration: BoxDecoration(
                  color: hovered
                      ? palette.accent.withValues(alpha: .14)
                      : palette.surface.withValues(alpha: .56),
                  borderRadius: BorderRadius.circular(10),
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
    if (value.contains('weather') || value.contains('travel')) return Icons.route_rounded;
    if (value.contains('voice') || value.contains('tts')) return Icons.graphic_eq_rounded;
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
                  borderRadius: BorderRadius.circular(10),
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
