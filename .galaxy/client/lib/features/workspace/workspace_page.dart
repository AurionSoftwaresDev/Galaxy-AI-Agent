import 'package:flutter/material.dart';

import '../../models/assistant_state.dart';
import '../../theme/galaxy_theme.dart';
import 'style_studio_page.dart';
import 'workspace_section.dart';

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
  final Map<String, dynamic>? weatherSnapshot;
  final Future<void> Function(String) onRunPrompt;
  final VoidCallback onReconnect;
  final Future<void> Function(String) onRefreshWeather;
  final Future<void> Function(String source) onRefreshLogs;
  final Future<bool> Function(String name, String value) onUpdateEnvironment;
  final Future<void> Function() onRefreshEnvironment;
  final GalaxyThemeController themeController;
  final Map<String, dynamic>? toolsCatalog;
  final Map<String, dynamic>? systemConnections;
  final Future<bool> Function(String serverName) onDiscoverMcpServer;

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
    required this.weatherSnapshot,
    required this.onRunPrompt,
    required this.onReconnect,
    required this.onRefreshWeather,
    required this.onRefreshLogs,
    required this.onUpdateEnvironment,
    required this.onRefreshEnvironment,
    required this.themeController,
    required this.toolsCatalog,
    required this.systemConnections,
    required this.onDiscoverMcpServer,
  });

  @override
  State<WorkspacePage> createState() => _WorkspacePageState();
}

class _WorkspacePageState extends State<WorkspacePage> {
  final ScrollController _logsScrollController = ScrollController();
  bool _autoScrollLogs = true;
  bool _initialLogPositionSet = false;
  final TextEditingController _locationController = TextEditingController(
    text: 'Delhi',
  );
  String _logSource = 'agent';
  final TextEditingController _toolSearchController = TextEditingController();
  String _toolCategory = 'All';
  final Set<String> _discoveringServers = {};
  final Set<String> _hoveredToolCards = {};

  @override
  void dispose() {
    _locationController.dispose();
    _logsScrollController.dispose();
    _toolSearchController.dispose();
    super.dispose();
  }

  @override
  void didUpdateWidget(covariant WorkspacePage oldWidget) {
    super.didUpdateWidget(oldWidget);
    final oldLines = oldWidget.systemLogs?['lines'] as List? ?? const [];
    final newLines = widget.systemLogs?['lines'] as List? ?? const [];
    final changed = oldLines.length != newLines.length ||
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

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 1080;
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Container(
      decoration: BoxDecoration(
        gradient: RadialGradient(
          center: Alignment(0.65, -0.8),
          radius: 1.25,
          colors: [palette.panel, palette.background],
        ),
      ),
      child: SafeArea(
        child: SingleChildScrollView(
          padding: EdgeInsets.all(wide ? 32 : 18),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1120),
            child: _content(context, wide),
          ),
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
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _heading(
              'Tool launcher',
              'Choose a task; Galaxy will select the relevant backend tools.',
            ),
            const SizedBox(height: 24),
            _toolsDashboard(context),
            const SizedBox(height: 12),
            _mcpConnectionsPanel(context),
            const SizedBox(height: 12),
            _environmentPanel(),
            const SizedBox(height: 18),
            _liveCard(
              'Approvals stay enabled',
              'Actions that need permission will open Galaxy’s existing approval dialog.',
              Icons.verified_user_rounded,
              const Color(0xFF34D399),
            ),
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
      case WorkspaceSection.styleStudio:
        return StyleStudioPage(controller: widget.themeController);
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
    final weather = widget.weatherSnapshot;
    final currentWeather =
        weather?['current_weather'] as Map<String, dynamic>? ?? const {};
    final location = weather?['location'] as Map<String, dynamic>? ?? const {};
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
                : interfaces.map((item) {
                    final addresses =
                        (item['addresses'] as List? ?? const []).join(', ');
                    final speed = (item['speed_mbps'] as num?)?.toInt() ?? 0;
                    return '${item['name']}: ${item['is_up'] == true ? 'Up' : 'Down'}${speed > 0 ? ' · $speed Mbps' : ''}${addresses.isNotEmpty ? ' · $addresses' : ''}';
                  }).join('  ·  '),
          ),
          (
            'Totals',
            'Received ${_formatBytes(network['total_bytes_received'])} · Sent ${_formatBytes(network['total_bytes_sent'])}',
          ),
        ]),
        const SizedBox(height: 22),
        Row(
          children: [
            Expanded(
              child: _sectionTitle(
                'Weather & air',
                'Live provider snapshot for a chosen location',
              ),
            ),
            IconButton(
              onPressed: () =>
                  widget.onRefreshWeather(_locationController.text.trim()),
              tooltip: 'Refresh weather',
              icon: const Icon(Icons.refresh_rounded, color: Color(0xFF22D3EE)),
            ),
          ],
        ),
        LayoutBuilder(
          builder: (context, constraints) {
            final compact = constraints.maxWidth < 460;
            final field = TextField(
              controller: _locationController,
              textInputAction: TextInputAction.search,
              style: const TextStyle(color: Color(0xFFE2E8F0), fontSize: 13),
              decoration: _fieldDecoration('City or location').copyWith(
                hintText: 'e.g. Delhi',
                floatingLabelBehavior: FloatingLabelBehavior.always,
                isDense: true,
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 14,
                  vertical: 16,
                ),
              ),
              onSubmitted: (value) => widget.onRefreshWeather(value.trim()),
            );
            final load = FilledButton.icon(
              onPressed: () =>
                  widget.onRefreshWeather(_locationController.text.trim()),
              icon: const Icon(Icons.cloud_download_rounded, size: 17),
              label: const Text('Load'),
            );
            return compact
                ? Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [field, const SizedBox(height: 8), load],
                  )
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(child: field),
                      const SizedBox(width: 8),
                      load,
                    ],
                  );
          },
        ),
        const SizedBox(height: 10),
        if (weather == null)
          _liveCard(
            'Weather panel',
            'Enter a city to load current weather, forecast and air quality.',
            Icons.wb_cloudy_rounded,
            const Color(0xFF22D3EE),
          )
        else if (weather['success'] != true)
          _liveCard(
            'Weather unavailable',
            '${weather['status'] ?? 'Provider error'}',
            Icons.cloud_off_rounded,
            const Color(0xFFFBBF24),
          )
        else
          _liveCard(
            '${location['name'] ?? _locationController.text} · ${location['country'] ?? ''}',
            'Now ${currentWeather['temperature_2m'] ?? '—'}° · Feels ${currentWeather['apparent_temperature'] ?? '—'}° · AQI ${((weather['air_quality'] as Map<String, dynamic>?)?['us_aqi']) ?? '—'}',
            Icons.wb_sunny_rounded,
            const Color(0xFFFBBF24),
          ),
        const SizedBox(height: 22),
        _environmentPanel(),
      ],
    );
  }

  InputDecoration _fieldDecoration(String label) => InputDecoration(
        labelText: label,
        labelStyle: const TextStyle(color: Color(0xFF8492A8)),
        filled: true,
        fillColor: const Color(0xFF0C1320),
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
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
    final percent =
        rawValue is num ? (rawValue.toDouble() / 100).clamp(0.0, 1.0) : null;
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

  Widget _toolsDashboard(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final tools = widget.toolsCatalog?['tools'] as List? ?? const [];
    final categorySet = <String>{
      'All',
      ...tools.map((item) => '${(item as Map)['category'] ?? 'Assistant'}'),
    };
    final categoryCounts = <String, int>{'All': tools.length};
    for (final item in tools) {
      final category = '${(item as Map)['category'] ?? 'Assistant'}';
      categoryCounts.update(category, (count) => count + 1, ifAbsent: () => 1);
    }
    final selectedCategory =
        categorySet.contains(_toolCategory) ? _toolCategory : 'All';
    final query = _toolSearchController.text.trim().toLowerCase();
    final visibleTools = tools.where((item) {
      final tool = item as Map;
      final categoryMatches = selectedCategory == 'All' ||
          '${tool['category'] ?? 'Assistant'}' == selectedCategory;
      final searchMatches = query.isEmpty ||
          '${tool['name']} ${tool['description']} ${tool['category']}'
              .toLowerCase()
              .contains(query);
      return categoryMatches && searchMatches;
    }).toList();
    return _expandableToolSection(
      context,
      title: 'Backend tool catalog · ${widget.toolsCatalog?['count'] ?? 0}',
      subtitle: 'Search and browse tools provided by the running backend',
      icon: Icons.widgets_rounded,
      initiallyExpanded: false,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 12),
          TextField(
            controller: _toolSearchController,
            onChanged: (_) => setState(() {}),
            style: TextStyle(color: palette.textPrimary, fontSize: 12),
            decoration: _fieldDecoration('Search tools').copyWith(
              prefixIcon: Icon(
                Icons.search_rounded,
                color: palette.accent,
                size: 18,
              ),
            ),
          ),
          const SizedBox(height: 8),
          Container(
            height: 48,
            padding: const EdgeInsets.symmetric(horizontal: 11),
            decoration: BoxDecoration(
              color: palette.background.withValues(alpha: .78),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: palette.accent.withValues(alpha: .34)),
              boxShadow: [
                BoxShadow(
                  color: palette.accent.withValues(alpha: .07),
                  blurRadius: 14,
                  spreadRadius: 1,
                ),
              ],
            ),
            child: DropdownButtonHideUnderline(
              child: DropdownButton<String>(
                value: selectedCategory,
                isExpanded: true,
                menuMaxHeight: 360,
                borderRadius: BorderRadius.circular(13),
                dropdownColor: palette.panel,
                icon: Icon(Icons.expand_more_rounded, color: palette.accent),
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
                selectedItemBuilder: (context) => [
                  for (final category in categorySet)
                    _categoryDropdownLabel(
                      context,
                      category,
                      categoryCounts[category] ?? 0,
                      selected: true,
                    ),
                ],
                items: [
                  for (final category in categorySet)
                    DropdownMenuItem<String>(
                      value: category,
                      child: _categoryDropdownLabel(
                        context,
                        category,
                        categoryCounts[category] ?? 0,
                      ),
                    ),
                ],
                onChanged: (category) {
                  if (category != null) {
                    setState(() => _toolCategory = category);
                  }
                },
              ),
            ),
          ),
          if (widget.toolsCatalog == null)
            _liveCard(
              'Catalog unavailable',
              'Connect to the backend to load its tools.',
              Icons.cloud_off_rounded,
              const Color(0xFFFBBF24),
            )
          else if (visibleTools.isEmpty)
            _liveCard(
              'No matching tools',
              'Try another category or search term.',
              Icons.search_off_rounded,
              palette.accent,
            )
          else
            for (final item in visibleTools)
              _toolCatalogCard(context, item as Map),
        ],
      ),
    );
  }

  Widget _mcpConnectionsPanel(BuildContext context) {
    final connections = widget.systemConnections ?? const {};
    final mcp = connections['mcp'] as Map? ?? const {};
    final servers = mcp['configured'] as List? ?? const [];
    final phone = connections['phone'] as Map? ?? const {};
    return _expandableToolSection(
      context,
      title: 'MCP & device connections',
      subtitle: '${servers.length} configured servers · phone pairing status',
      icon: Icons.hub_rounded,
      initiallyExpanded: false,
      child: Column(
        children: [
          if (servers.isEmpty)
            _liveCard(
              'No MCP servers configured',
              'Configure an allowlisted MCP server in the backend, then refresh this screen.',
              Icons.cable_rounded,
              const Color(0xFFFBBF24),
            )
          else
            for (final server in servers)
              _mcpConnectionCard(context, server as Map),
          const SizedBox(height: 9),
          _liveCard(
            phone['paired'] == true
                ? 'Phone paired'
                : 'Phone pairing unavailable',
            phone['message'] as String? ??
                'Phone pairing support is not available in this backend.',
            phone['paired'] == true
                ? Icons.phone_android_rounded
                : Icons.phone_disabled_rounded,
            phone['paired'] == true
                ? const Color(0xFF34D399)
                : const Color(0xFFFBBF24),
          ),
        ],
      ),
    );
  }

  Widget _categoryDropdownLabel(
    BuildContext context,
    String category,
    int count, {
    bool selected = false,
  }) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Row(
      children: [
        Icon(
          category == 'All' ? Icons.grid_view_rounded : Icons.sell_rounded,
          size: 15,
          color: selected ? palette.accent : palette.textSecondary,
        ),
        const SizedBox(width: 9),
        Expanded(
          child: Text(
            category == 'All' ? 'All categories' : category,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              color: palette.textPrimary,
              fontSize: 12,
              fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            ),
          ),
        ),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
          decoration: BoxDecoration(
            color: palette.accent.withValues(alpha: selected ? .17 : .1),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Text(
            '$count',
            style: TextStyle(
              color: palette.accent,
              fontSize: 10,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
      ],
    );
  }

  Widget _expandableToolSection(
    BuildContext context, {
    required String title,
    required String subtitle,
    required IconData icon,
    required bool initiallyExpanded,
    required Widget child,
  }) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Container(
      decoration: BoxDecoration(
        color: palette.panel.withValues(alpha: .72),
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: palette.border),
      ),
      child: Theme(
        data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
        child: ExpansionTile(
          initiallyExpanded: initiallyExpanded,
          tilePadding: const EdgeInsets.symmetric(horizontal: 15, vertical: 4),
          childrenPadding: const EdgeInsets.fromLTRB(13, 0, 13, 14),
          leading: Container(
            width: 36,
            height: 36,
            decoration: BoxDecoration(
              color: palette.accent.withValues(alpha: .13),
              borderRadius: BorderRadius.circular(11),
            ),
            child: Icon(icon, color: palette.accent, size: 18),
          ),
          title: Text(
            title,
            style: TextStyle(
              color: palette.textPrimary,
              fontSize: 13,
              fontWeight: FontWeight.w700,
            ),
          ),
          subtitle: Text(
            subtitle,
            style: TextStyle(color: palette.textSecondary, fontSize: 11),
          ),
          iconColor: palette.accent,
          collapsedIconColor: palette.textSecondary,
          children: [child],
        ),
      ),
    );
  }

  Widget _toolCatalogCard(BuildContext context, Map tool) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final schema = tool['input_schema'];
    final name = '${tool['name'] ?? 'Tool'}';
    final hovered = _hoveredToolCards.contains(name);
    return MouseRegion(
      onEnter: (_) => setState(() => _hoveredToolCards.add(name)),
      onExit: (_) => setState(() => _hoveredToolCards.remove(name)),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        curve: Curves.easeOutCubic,
        transform: Matrix4.translationValues(0, hovered ? -2 : 0, 0),
        width: double.infinity,
        margin: const EdgeInsets.only(top: 8),
        padding: const EdgeInsets.all(13),
        decoration: BoxDecoration(
          color: palette.panel.withValues(alpha: .84),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: hovered
                ? palette.accent.withValues(alpha: .55)
                : palette.border,
          ),
          boxShadow: hovered
              ? [
                  BoxShadow(
                    color: palette.accent.withValues(alpha: .10),
                    blurRadius: 18,
                    spreadRadius: 1,
                  ),
                ]
              : const [],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(
              spacing: 7,
              runSpacing: 6,
              children: [
                Text(
                  name,
                  style: TextStyle(
                    color: palette.textPrimary,
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    letterSpacing: .1,
                  ),
                ),
                _badge('${tool['category'] ?? 'Assistant'}', palette.accent),
                _badge(
                  '${tool['source'] ?? 'Galaxy'}',
                  palette.accentSecondary,
                ),
              ],
            ),
            const SizedBox(height: 7),
            SelectableText(
              '${tool['description'] ?? 'No description provided.'}',
              style: TextStyle(
                color: palette.textSecondary,
                fontSize: 12.5,
                height: 1.55,
              ),
            ),
            if (schema is Map && schema.isNotEmpty)
              ExpansionTile(
                tilePadding: EdgeInsets.zero,
                title: Text(
                  'Inputs · ${((schema['properties'] as Map?)?.length ?? 0)} fields',
                  style: TextStyle(
                    color: palette.textPrimary,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                children: [_schemaFields(context, schema)],
              ),
          ],
        ),
      ),
    );
  }

  Widget _badge(String text, Color color) =>
      _PremiumToolBadge(text: text, color: color);

  Widget _schemaFields(BuildContext context, Map schema, {int depth = 0}) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final properties = schema['properties'];
    if (properties is! Map || properties.isEmpty) {
      return Padding(
        padding: const EdgeInsets.only(left: 8, bottom: 8),
        child: Text(
          schema['description']?.toString() ?? 'No input fields are required.',
          style: TextStyle(color: palette.textSecondary, fontSize: 11.5),
        ),
      );
    }

    final requiredFields = (schema['required'] as List? ?? const [])
        .map((value) => value.toString())
        .toSet();
    return Padding(
      padding: const EdgeInsets.only(left: 8, bottom: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final entry in properties.entries)
            if (entry.value is Map)
              _schemaField(
                context,
                entry.key.toString(),
                entry.value as Map,
                required: requiredFields.contains(entry.key.toString()),
                depth: depth,
              ),
        ],
      ),
    );
  }

  Widget _schemaField(
    BuildContext context,
    String name,
    Map details, {
    required bool required,
    required int depth,
  }) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final rawType = details['type'];
    final type = rawType is List
        ? rawType.map((value) => value.toString()).join(' / ')
        : rawType?.toString() ??
            (details['properties'] is Map ? 'object' : 'value');
    final enumValues = details['enum'] as List?;
    final description = details['description']?.toString();
    final itemSchema = details['items'];
    final nestedProperties = details['properties'];
    final indent = depth == 0 ? 0.0 : 10.0;
    return Container(
      margin: EdgeInsets.only(left: indent, bottom: 7),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: palette.background.withValues(alpha: .72),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: palette.border.withValues(alpha: .8)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 6,
            runSpacing: 5,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(
                name,
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                ),
              ),
              _badge(type, palette.accentSecondary),
              _badge(
                required ? 'Required' : 'Optional',
                required ? const Color(0xFFFBBF24) : palette.textSecondary,
              ),
            ],
          ),
          if (description != null && description.trim().isNotEmpty) ...[
            const SizedBox(height: 5),
            SelectableText(
              description,
              style: TextStyle(
                color: palette.textSecondary,
                fontSize: 11.5,
                height: 1.4,
              ),
            ),
          ],
          if (enumValues != null && enumValues.isNotEmpty) ...[
            const SizedBox(height: 7),
            Text(
              'Allowed values',
              style: TextStyle(
                color: palette.textSecondary,
                fontSize: 10,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 4),
            Wrap(
              spacing: 5,
              runSpacing: 5,
              children: [
                for (final value in enumValues)
                  _badge(value.toString(), palette.accent),
              ],
            ),
          ],
          if (details.containsKey('default'))
            _schemaHint(context, 'Default', details['default'].toString()),
          if (details.containsKey('example'))
            _schemaHint(context, 'Example', details['example'].toString()),
          if (nestedProperties is Map && nestedProperties.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 7),
              child: _schemaFields(context, details, depth: depth + 1),
            ),
          if (type == 'array' && itemSchema is Map) ...[
            const SizedBox(height: 7),
            Text(
              'Each item',
              style: TextStyle(
                color: palette.textSecondary,
                fontSize: 10,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 4),
            itemSchema['properties'] is Map
                ? _schemaFields(context, itemSchema, depth: depth + 1)
                : _badge(
                    itemSchema['type']?.toString() ?? 'value',
                    palette.accentSecondary,
                  ),
          ],
        ],
      ),
    );
  }

  Widget _schemaHint(BuildContext context, String label, String value) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Padding(
      padding: const EdgeInsets.only(top: 6),
      child: RichText(
        text: TextSpan(
          style: TextStyle(color: palette.textSecondary, fontSize: 10.5),
          children: [
            TextSpan(
              text: '$label: ',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            TextSpan(text: value),
          ],
        ),
      ),
    );
  }

  Widget _mcpConnectionCard(BuildContext context, Map server) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final name = '${server['name'] ?? 'MCP server'}';
    final loaded = (server['loaded_tool_count'] as num?)?.toInt() ?? 0;
    final busy = _discoveringServers.contains(name);
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: palette.panel.withValues(alpha: .84),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: palette.border),
      ),
      child: Row(
        children: [
          Icon(Icons.hub_rounded, color: palette.accent, size: 19),
          const SizedBox(width: 9),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  name,
                  style: TextStyle(
                    color: palette.textPrimary,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 5),
                Wrap(
                  spacing: 6,
                  children: [
                    _badge(
                      '${server['transport'] ?? 'MCP'}',
                      palette.accentSecondary,
                    ),
                    _badge(
                      loaded > 0 ? '$loaded tools loaded' : 'Configured',
                      loaded > 0
                          ? const Color(0xFF34D399)
                          : const Color(0xFFFBBF24),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          FilledButton.tonal(
            onPressed: busy ? null : () => _discoverMcpServer(name),
            child: Text(
              busy
                  ? 'Loading…'
                  : loaded > 0
                      ? 'Refresh'
                      : 'Connect',
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _discoverMcpServer(String name) async {
    setState(() => _discoveringServers.add(name));
    final success = await widget.onDiscoverMcpServer(name);
    if (!mounted) return;
    setState(() => _discoveringServers.remove(name));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          success
              ? '$name tools loaded for the next agent turn.'
              : 'Could not discover $name. Check backend logs.',
        ),
      ),
    );
  }

  Widget _environmentPanel() {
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
    return _expandableToolSection(
      context,
      title: 'Environment & API keys · $configured/$total',
      subtitle: 'Masked credentials and service configuration',
      icon: Icons.key_rounded,
      initiallyExpanded: false,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 10),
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
              padding: const EdgeInsets.all(13),
              decoration: BoxDecoration(
                color: const Color(0xB3121A29),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFF233047)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${(group as Map)['name']}',
                    style: const TextStyle(
                      color: Color(0xFFE2E8F0),
                      fontWeight: FontWeight.w600,
                      fontSize: 12,
                    ),
                  ),
                  const SizedBox(height: 6),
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
                        final action = TextButton(
                          onPressed: () => _editEnvironment(item),
                          child: Text(
                            item['configured'] == true ? 'Replace' : 'Set',
                          ),
                        );
                        return Row(
                          children: [
                            Expanded(child: indicator),
                            action,
                          ],
                        );
                      },
                    ),
                ],
              ),
            ),
          if (widget.environmentStatus?['restart_required_after_update'] ==
              true)
            const Text(
              'Updated settings may need a backend restart before connected tools use them.',
              style: TextStyle(color: Color(0xFF8492A8), fontSize: 11),
            ),
        ],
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
              message:
                  _autoScrollLogs ? 'Auto-scroll is on' : 'Auto-scroll is off',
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
  ) =>
      PopupMenuItem<String>(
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
              const Icon(Icons.check_rounded,
                  size: 16, color: Color(0xFF34D399)),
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
        'Weather & air',
        'Current conditions, forecast, and AQI',
        Icons.wb_cloudy_rounded,
        'Check current weather and air quality for my location',
      ),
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
  ) =>
      Material(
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
  ) =>
      SizedBox(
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

class _PremiumToolBadge extends StatefulWidget {
  final String text;
  final Color color;

  const _PremiumToolBadge({required this.text, required this.color});

  @override
  State<_PremiumToolBadge> createState() => _PremiumToolBadgeState();
}

class _PremiumToolBadgeState extends State<_PremiumToolBadge> {
  bool _hovered = false;

  @override
  Widget build(BuildContext context) => MouseRegion(
        onEnter: (_) => setState(() => _hovered = true),
        onExit: (_) => setState(() => _hovered = false),
        child: AnimatedScale(
          scale: _hovered ? 1.045 : 1,
          duration: const Duration(milliseconds: 150),
          curve: Curves.easeOutCubic,
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 150),
            curve: Curves.easeOutCubic,
            padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
            decoration: BoxDecoration(
              color: widget.color.withValues(alpha: _hovered ? .2 : .11),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(
                color: widget.color.withValues(alpha: _hovered ? .62 : .3),
              ),
              boxShadow: _hovered
                  ? [
                      BoxShadow(
                        color: widget.color.withValues(alpha: .16),
                        blurRadius: 10,
                        spreadRadius: .5,
                      ),
                    ]
                  : const [],
            ),
            child: Text(
              widget.text,
              style: TextStyle(
                color: widget.color,
                fontSize: 10,
                fontWeight: FontWeight.w700,
                letterSpacing: .15,
              ),
            ),
          ),
        ),
      );
}
