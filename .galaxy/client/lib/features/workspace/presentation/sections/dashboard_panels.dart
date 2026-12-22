import 'package:flutter/material.dart';

import '../../../../theme/galaxy_theme.dart';

class WorkspaceInfoPanel extends StatelessWidget {
  final String title;
  final IconData icon;
  final List<(String, String)> rows;

  const WorkspaceInfoPanel({
    super.key,
    required this.title,
    required this.icon,
    required this.rows,
  });

  @override
  Widget build(BuildContext context) {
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
          Row(children: [
            Icon(icon, size: 17, color: palette.accent),
            const SizedBox(width: 9),
            Text(title, style: TextStyle(
              color: palette.textPrimary,
              fontSize: 13,
              fontWeight: FontWeight.w600,
            )),
          ]),
          const SizedBox(height: 11),
          for (final (label, value) in rows)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: LayoutBuilder(builder: (context, constraints) {
                final labelWidget = Text(label, style: const TextStyle(
                  color: Color(0xFF718096),
                  fontSize: 11,
                  fontWeight: FontWeight.w600,
                ));
                final valueWidget = Text(
                  value.isEmpty ? '—' : value,
                  style: const TextStyle(color: Color(0xFFCAD5E4), fontSize: 11.5),
                );
                if (constraints.maxWidth < 460) {
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [labelWidget, const SizedBox(height: 3), valueWidget],
                  );
                }
                return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  SizedBox(width: 145, child: labelWidget),
                  Expanded(child: valueWidget),
                ]);
              }),
            ),
        ],
      ),
    );
  }
}

class WorkspaceDashboardPanels extends StatelessWidget {
  final Map<String, dynamic>? usage;
  final bool wide;

  const WorkspaceDashboardPanels({
    super.key,
    required this.usage,
    required this.wide,
  });

  @override
  Widget build(BuildContext context) => _dashboardPanels(context, wide);

  Widget _dashboardPanels(BuildContext context, bool wide) {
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
  Widget _sectionTitle(String title, String subtitle) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: const TextStyle(color: Color(0xFFE2E8F0), fontSize: 16, fontWeight: FontWeight.w600)),
      const SizedBox(height: 5),
      Text(subtitle, style: const TextStyle(color: Color(0xFF64748B), fontSize: 12)),
    ],
  );}
