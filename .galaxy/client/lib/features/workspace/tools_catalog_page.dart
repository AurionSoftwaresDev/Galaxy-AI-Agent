import 'dart:convert';

import 'package:flutter/material.dart';

import '../../models/assistant_state.dart';
import '../../theme/galaxy_theme.dart';

/// Read-only, backend-sourced inventory of tools and their input/output shape.
class ToolsCatalogPage extends StatefulWidget {
  final Map<String, dynamic>? catalog;
  final ConnectionStatus connection;
  final Future<void> Function() onRefresh;

  const ToolsCatalogPage({
    super.key,
    required this.catalog,
    required this.connection,
    required this.onRefresh,
  });

  @override
  State<ToolsCatalogPage> createState() => _ToolsCatalogPageState();
}

class _ToolsCatalogPageState extends State<ToolsCatalogPage> {
  final _searchController = TextEditingController();
  String _category = 'All categories';

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final tools = (widget.catalog?['tools'] as List? ?? const [])
        .whereType<Map<dynamic, dynamic>>()
        .map((tool) => Map<String, dynamic>.from(tool))
        .toList();
    final categories = <String>{
      'All categories',
      ...tools.map((tool) => '${tool['category'] ?? 'Assistant'}'),
    }.toList()..sort((a, b) => a == 'All categories' ? -1 : a.compareTo(b));
    final categoryCounts = <String, int>{
      'All categories': tools.length,
      for (final category in categories.skip(1))
        category: tools
            .where((tool) => '${tool['category'] ?? 'Assistant'}' == category)
            .length,
    };
    final query = _searchController.text.trim().toLowerCase();
    final visibleTools = tools.where((tool) {
      final category = '${tool['category'] ?? 'Assistant'}';
      if (_category != 'All categories' && category != _category) return false;
      if (query.isEmpty) return true;
      final searchable = [
        tool['name'],
        tool['description'],
        tool['category'],
        tool['source'],
        tool['input_schema'],
        tool['output_schema'],
      ].join(' ').toLowerCase();
      return searchable.contains(query);
    }).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: _heading(
                palette,
                'Tools',
                'Browse available tools, their inputs, and the results they return.',
              ),
            ),
            const SizedBox(width: 12),
            IconButton.filledTonal(
              tooltip: 'Refresh tool list',
              onPressed: () {
                widget.onRefresh();
              },
              icon: const Icon(Icons.refresh_rounded),
            ),
          ],
        ),
        const SizedBox(height: 18),
        if (widget.catalog == null)
          _statusMessage(
            palette,
            icon: widget.connection == ConnectionStatus.connected
                ? Icons.sync_problem_rounded
                : Icons.cloud_off_rounded,
            title: widget.connection == ConnectionStatus.connected
                ? 'Tool list is unavailable'
                : 'Connect the backend to view tools',
            message: 'The list is loaded from the local backend. Try again when it is ready.',
            action: true,
          )
        else ...[
          _filterBar(palette, categories, categoryCounts),
          const SizedBox(height: 12),
          Row(
            children: [
              _countBadge(palette, '${visibleTools.length} shown'),
              const SizedBox(width: 8),
              _countBadge(palette, '${tools.length} available'),
              const Spacer(),
              Text(
                'Select a tool to inspect details',
                style: TextStyle(color: palette.textSecondary, fontSize: 11),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (visibleTools.isEmpty)
            _statusMessage(
              palette,
              icon: Icons.search_off_rounded,
              title: 'No matching tools',
              message: 'Try a different search or category.',
            )
          else
            SizedBox(
              height: (MediaQuery.sizeOf(context).height * .58).clamp(
                240.0,
                620.0,
              ),
              child: Scrollbar(
                thumbVisibility: true,
                child: ListView.builder(
                  primary: false,
                  padding: EdgeInsets.zero,
                  itemCount: visibleTools.length,
                  itemBuilder: (context, index) =>
                      _toolCard(context, palette, visibleTools[index]),
                ),
              ),
            ),
        ],
      ],
    );
  }

  Widget _heading(GalaxyPalette palette, String title, String subtitle) =>
      Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: TextStyle(
              color: palette.textPrimary,
              fontSize: 26,
              fontWeight: FontWeight.w700,
              letterSpacing: -.35,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            subtitle,
            style: TextStyle(color: palette.textSecondary, fontSize: 12.5),
          ),
        ],
      );

  Widget _filterBar(
    GalaxyPalette palette,
    List<String> categories,
    Map<String, int> categoryCounts,
  ) => LayoutBuilder(
    builder: (context, constraints) {
      final search = TextField(
        controller: _searchController,
        onChanged: (_) => setState(() {}),
        style: TextStyle(color: palette.textPrimary, fontSize: 12),
        decoration: InputDecoration(
          hintText: 'Search tools, descriptions, or fields',
          hintStyle: TextStyle(color: palette.textSecondary, fontSize: 12),
          prefixIcon: Icon(
            Icons.search_rounded,
            color: palette.accent,
            size: 19,
          ),
          suffixIcon: _searchController.text.isEmpty
              ? null
              : IconButton(
                  tooltip: 'Clear search',
                  onPressed: () {
                    _searchController.clear();
                    setState(() {});
                  },
                  icon: const Icon(Icons.close_rounded, size: 17),
                ),
          filled: true,
          fillColor: palette.panel,
          contentPadding: const EdgeInsets.symmetric(vertical: 13),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(13),
            borderSide: BorderSide(color: palette.border),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(13),
            borderSide: BorderSide(color: palette.border),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(13),
            borderSide: BorderSide(color: palette.accent.withValues(alpha: .8)),
          ),
        ),
      );
      final selectedCategory = categories.contains(_category)
          ? _category
          : categories.first;
      final category = Container(
        padding: const EdgeInsets.fromLTRB(11, 6, 9, 6),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            colors: [palette.accent.withValues(alpha: .12), palette.panel],
          ),
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: palette.accent.withValues(alpha: .32)),
          boxShadow: [
            BoxShadow(
              color: palette.accent.withValues(alpha: .07),
              blurRadius: 16,
              offset: const Offset(0, 5),
            ),
          ],
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 31,
              height: 31,
              decoration: BoxDecoration(
                color: palette.accent.withValues(alpha: .15),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(
                Icons.category_rounded,
                size: 17,
                color: palette.accent,
              ),
            ),
            const SizedBox(width: 9),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'CATEGORY',
                      style: TextStyle(
                        color: palette.textSecondary,
                        fontSize: 8,
                        letterSpacing: 1.05,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(width: 9),
                    _categoryCountBadge(
                      palette,
                      categoryCounts[selectedCategory] ?? 0,
                    ),
                  ],
                ),
                const SizedBox(height: 1),
                DropdownButtonHideUnderline(
                  child: DropdownButton<String>(
                    value: selectedCategory,
                    isDense: true,
                    dropdownColor: palette.panel,
                    borderRadius: BorderRadius.circular(14),
                    icon: Icon(
                      Icons.expand_more_rounded,
                      color: palette.accent,
                      size: 19,
                    ),
                    style: TextStyle(
                      color: palette.textPrimary,
                      fontSize: 11.5,
                      fontWeight: FontWeight.w700,
                    ),
                    items: categories.map((item) {
                      final selected = item == selectedCategory;
                      return DropdownMenuItem(
                        value: item,
                        child: SizedBox(
                          width: 170,
                          child: Row(
                            children: [
                              Icon(
                                item == 'All categories'
                                    ? Icons.apps_rounded
                                    : Icons.sell_outlined,
                                size: 15,
                                color: selected
                                    ? palette.accent
                                    : palette.textSecondary,
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  item,
                                  overflow: TextOverflow.ellipsis,
                                ),
                              ),
                              _categoryCountBadge(
                                palette,
                                categoryCounts[item] ?? 0,
                                selected: selected,
                              ),
                            ],
                          ),
                        ),
                      );
                    }).toList(),
                    onChanged: (value) =>
                        setState(() => _category = value ?? categories.first),
                  ),
                ),
              ],
            ),
          ],
        ),
      );
      if (constraints.maxWidth < 580) {
        return Column(
          children: [
            search,
            const SizedBox(height: 9),
            SizedBox(width: double.infinity, child: category),
          ],
        );
      }
      return Row(
        children: [
          Expanded(child: search),
          const SizedBox(width: 10),
          category,
        ],
      );
    },
  );

  Widget _categoryCountBadge(
    GalaxyPalette palette,
    int count, {
    bool selected = true,
  }) {
    final tint = selected ? palette.accent : palette.textSecondary;
    return AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            tint.withValues(alpha: selected ? .18 : .10),
            palette.background.withValues(alpha: .8),
          ],
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: tint.withValues(alpha: selected ? .4 : .2)),
        boxShadow: selected
            ? [
                BoxShadow(
                  color: tint.withValues(alpha: .12),
                  blurRadius: 8,
                  offset: const Offset(0, 2),
                ),
              ]
            : const [],
      ),
      child: Text(
        '$count',
        style: TextStyle(
          color: tint,
          fontSize: 9,
          height: 1.1,
          fontWeight: FontWeight.w800,
        ),
      ),
    );
  }

  Widget _toolCard(
    BuildContext context,
    GalaxyPalette palette,
    Map<String, dynamic> tool,
  ) {
    final name = '${tool['name'] ?? 'Unnamed tool'}';
    final category = '${tool['category'] ?? 'Assistant'}';
    final source = '${tool['source'] ?? 'Backend'}';
    final description = '${tool['description'] ?? 'No description provided.'}';
    final inputSchema = _asMap(tool['input_schema']);
    final outputSchema = _asMap(tool['output_schema']);
    final requiredNames = (inputSchema['required'] as List? ?? const [])
        .map((value) => '$value')
        .toSet();
    final properties = _asMap(inputSchema['properties']);
    final outputProperties = _asMap(outputSchema['properties']);
    final outputRequired = (outputSchema['required'] as List? ?? const [])
        .map((value) => '$value')
        .toSet();
    final responseMode = '${tool['response_mode'] ?? 'content'}';
    final accent = source.toLowerCase() == 'mcp'
        ? const Color(0xFFA78BFA)
        : palette.accent;

    return Container(
      margin: const EdgeInsets.only(bottom: 9),
      decoration: BoxDecoration(
        color: palette.panel.withValues(alpha: .88),
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: palette.border),
      ),
      child: Theme(
        data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
        child: ExpansionTile(
          tilePadding: const EdgeInsets.symmetric(horizontal: 15, vertical: 3),
          childrenPadding: const EdgeInsets.fromLTRB(14, 0, 14, 14),
          iconColor: palette.accent,
          collapsedIconColor: palette.textSecondary,
          title: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                name,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 7),
              Wrap(
                spacing: 6,
                runSpacing: 5,
                children: [
                  _tag(palette, category, _categoryColor(category, palette)),
                  _tag(palette, source, accent),
                  _tag(
                    palette,
                    '${properties.length} inputs',
                    const Color(0xFF38BDF8),
                  ),
                ],
              ),
            ],
          ),
          subtitle: Padding(
            padding: const EdgeInsets.only(top: 5),
            child: Text(
              description,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                color: palette.textSecondary,
                fontSize: 11.5,
                height: 1.35,
              ),
            ),
          ),
          trailing: null,
          children: [
            _detailDropdown(
              context,
              palette,
              title: 'Input schema',
              subtitle:
                  '${properties.length} field${properties.length == 1 ? '' : 's'} · ${requiredNames.length} required',
              icon: Icons.input_rounded,
              child: properties.isEmpty
                  ? _emptySchema(
                      palette,
                      'This tool does not require input fields.',
                    )
                  : Column(
                      children: [
                        for (final entry in properties.entries)
                          _fieldCard(
                            palette,
                            entry.key,
                            _asMap(entry.value),
                            requiredNames.contains(entry.key),
                          ),
                        _rawJsonDropdown(
                          palette: palette,
                          title: 'Full input schema JSON',
                          value: inputSchema,
                        ),
                      ],
                    ),
            ),
            const SizedBox(height: 8),
            _detailDropdown(
              context,
              palette,
              title: 'Response format',
              subtitle: _responseSubtitle(outputSchema),
              icon: Icons.output_rounded,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _responseSummary(palette, responseMode, outputSchema),
                  if (outputProperties.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    for (final entry in outputProperties.entries)
                      _fieldCard(
                        palette,
                        entry.key,
                        _asMap(entry.value),
                        outputRequired.contains(entry.key),
                      ),
                    _rawJsonDropdown(
                      palette: palette,
                      title: 'Full response schema JSON',
                      value: outputSchema,
                    ),
                  ] else if (outputSchema.isNotEmpty) ...[
                    const SizedBox(height: 7),
                    _formattedJsonPanel(palette: palette, value: outputSchema),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _detailDropdown(
    BuildContext context,
    GalaxyPalette palette, {
    required String title,
    required String subtitle,
    required IconData icon,
    required Widget child,
  }) => Container(
    decoration: BoxDecoration(
      color: palette.background.withValues(alpha: .45),
      borderRadius: BorderRadius.circular(11),
      border: Border.all(color: palette.border.withValues(alpha: .8)),
    ),
    child: Theme(
      data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
      child: ExpansionTile(
        tilePadding: const EdgeInsets.symmetric(horizontal: 11, vertical: 1),
        childrenPadding: const EdgeInsets.fromLTRB(10, 0, 10, 10),
        leading: Icon(icon, color: palette.accent, size: 17),
        title: Text(
          title,
          style: TextStyle(
            color: palette.textPrimary,
            fontSize: 11.5,
            fontWeight: FontWeight.w600,
          ),
        ),
        subtitle: Text(
          subtitle,
          style: TextStyle(color: palette.textSecondary, fontSize: 10),
        ),
        children: [child],
      ),
    ),
  );

  Widget _fieldCard(
    GalaxyPalette palette,
    String name,
    Map<String, dynamic> schema,
    bool required,
  ) {
    final type = _schemaType(schema);
    final description = '${schema['description'] ?? ''}'.trim();
    final choices = schema['enum'] as List?;
    final hasDefault =
        schema.containsKey('default') && schema['default'] != null;
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 6),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: palette.panel,
        borderRadius: BorderRadius.circular(9),
        border: Border.all(color: palette.border.withValues(alpha: .8)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 6,
            runSpacing: 5,
            children: [
              Text(
                name,
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: 11.5,
                  fontWeight: FontWeight.w700,
                ),
              ),
              _tag(palette, type, const Color(0xFF38BDF8)),
              _tag(
                palette,
                required ? 'Required' : 'Optional',
                required ? const Color(0xFFF59E0B) : const Color(0xFF64748B),
              ),
            ],
          ),
          if (description.isNotEmpty) ...[
            const SizedBox(height: 5),
            Text(
              description,
              style: TextStyle(
                color: palette.textSecondary,
                fontSize: 10.5,
                height: 1.35,
              ),
            ),
          ],
          if (choices != null && choices.isNotEmpty || hasDefault) ...[
            const SizedBox(height: 6),
            if (choices != null && choices.isNotEmpty)
              Text(
                'Choices: ${choices.join(', ')}',
                style: TextStyle(color: palette.textSecondary, fontSize: 10),
              ),
            if (hasDefault)
              Text(
                'Default: ${_pretty(schema['default'])}',
                style: TextStyle(color: palette.textSecondary, fontSize: 10),
              ),
          ],
          if (schema['properties'] is Map || schema['items'] is Map) ...[
            const SizedBox(height: 6),
            _rawJsonDropdown(
              palette: palette,
              title: 'Nested field details',
              value: schema,
            ),
          ],
        ],
      ),
    );
  }

  // For nested schemas, keep the verbose representation collapsed as formatted JSON.
  Widget _rawJsonDropdown({
    required GalaxyPalette palette,
    required String title,
    required Map<String, dynamic> value,
  }) => Padding(
    padding: const EdgeInsets.only(top: 5),
    child: ExpansionTile(
      tilePadding: const EdgeInsets.symmetric(horizontal: 6),
      childrenPadding: const EdgeInsets.fromLTRB(8, 0, 8, 8),
      title: Text(
        title,
        style: TextStyle(color: palette.textSecondary, fontSize: 10.5),
      ),
      children: [
        Container(
          width: double.infinity,
          constraints: const BoxConstraints(maxHeight: 280),
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color: palette.background,
            borderRadius: BorderRadius.circular(8),
          ),
          child: SingleChildScrollView(
            child: SelectableText(
              _pretty(value),
              style: TextStyle(
                color: palette.textPrimary,
                fontFamily: 'monospace',
                fontSize: 10,
                height: 1.4,
              ),
            ),
          ),
        ),
      ],
    ),
  );

  Widget _formattedJsonPanel({
    required GalaxyPalette palette,
    required Map<String, dynamic> value,
  }) => Container(
    width: double.infinity,
    constraints: const BoxConstraints(maxHeight: 300),
    padding: const EdgeInsets.all(11),
    decoration: BoxDecoration(
      color: palette.background,
      borderRadius: BorderRadius.circular(9),
      border: Border.all(color: palette.border.withValues(alpha: .85)),
    ),
    child: SingleChildScrollView(
      child: SelectableText(
        _pretty(value),
        style: TextStyle(
          color: palette.textPrimary,
          fontFamily: 'monospace',
          fontSize: 10.5,
          height: 1.45,
        ),
      ),
    ),
  );

  Widget _responseSummary(
    GalaxyPalette palette,
    String mode,
    Map<String, dynamic> outputSchema,
  ) {
    final outputType = _schemaType(outputSchema);
    final outputProperties = _asMap(outputSchema['properties']);
    late final String detail;
    if (outputSchema.isEmpty) {
      detail = mode == 'content_and_artifact'
          ? 'The tool returns text content and a separate artifact. The agent receives the content; the artifact stays attached to the tool result.'
          : 'No fixed output schema is declared for this tool. Its result is returned as runtime content, which may be readable text or structured JSON.';
    } else if (outputType == 'string') {
      detail =
          'Declared return type: string content. Some tools encode status and details as JSON text; those fields vary by outcome and are not a fixed object schema.';
    } else if (outputProperties.isNotEmpty) {
      detail =
          'Declared object response with ${outputProperties.length} fields. Each field and its type are listed below.';
    } else {
      detail =
          'Declared return type: $outputType. The schema below shows the output shape sent back to the agent.';
    }
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(11),
      decoration: BoxDecoration(
        color: palette.panel,
        borderRadius: BorderRadius.circular(9),
        border: Border.all(color: palette.border),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline_rounded, size: 16, color: palette.accent),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              detail,
              style: TextStyle(
                color: palette.textSecondary,
                fontSize: 10.5,
                height: 1.4,
              ),
            ),
          ),
        ],
      ),
    );
  }

  String _responseSubtitle(Map<String, dynamic> schema) {
    if (schema.isEmpty) return 'Dynamic tool content';
    final type = _schemaType(schema);
    final properties = _asMap(schema['properties']);
    if (properties.isNotEmpty) {
      return '$type · ${properties.length} returned fields';
    }
    if (type == 'string') return 'string content returned to the agent';
    return '$type return value';
  }

  Color _categoryColor(String category, GalaxyPalette palette) {
    final normalized = category.toLowerCase();
    if (normalized.contains('weather') || normalized.contains('travel')) {
      return const Color(0xFF38BDF8);
    }
    if (normalized.contains('system') || normalized.contains('desktop')) {
      return const Color(0xFF34D399);
    }
    if (normalized.contains('communication') ||
        normalized.contains('calendar')) {
      return const Color(0xFFA78BFA);
    }
    if (normalized.contains('file') || normalized.contains('filesystem')) {
      return const Color(0xFFFBBF24);
    }
    return palette.accent;
  }

  Widget _tag(GalaxyPalette palette, String label, Color color) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
    decoration: BoxDecoration(
      color: color.withValues(alpha: .11),
      borderRadius: BorderRadius.circular(30),
      border: Border.all(color: color.withValues(alpha: .24)),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(
          label.toLowerCase() == 'mcp' ? Icons.hub_rounded : Icons.sell_rounded,
          size: 10,
          color: color,
        ),
        const SizedBox(width: 4),
        Text(
          label,
          style: TextStyle(
            color: color,
            fontSize: 9.5,
            fontWeight: FontWeight.w700,
          ),
        ),
      ],
    ),
  );

  Widget _countBadge(GalaxyPalette palette, String label) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
    decoration: BoxDecoration(
      color: palette.panel,
      borderRadius: BorderRadius.circular(9),
      border: Border.all(color: palette.border),
    ),
    child: Text(
      label,
      style: TextStyle(
        color: palette.textSecondary,
        fontSize: 10,
        fontWeight: FontWeight.w600,
      ),
    ),
  );

  Widget _statusMessage(
    GalaxyPalette palette, {
    required IconData icon,
    required String title,
    required String message,
    bool action = false,
  }) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(22),
    decoration: BoxDecoration(
      color: palette.panel,
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: palette.border),
    ),
    child: Column(
      children: [
        Icon(icon, color: palette.accent, size: 28),
        const SizedBox(height: 9),
        Text(
          title,
          style: TextStyle(
            color: palette.textPrimary,
            fontWeight: FontWeight.w700,
            fontSize: 13,
          ),
        ),
        const SizedBox(height: 5),
        Text(
          message,
          textAlign: TextAlign.center,
          style: TextStyle(
            color: palette.textSecondary,
            fontSize: 11,
            height: 1.4,
          ),
        ),
        if (action) ...[
          const SizedBox(height: 11),
          OutlinedButton.icon(
            onPressed: () {
              widget.onRefresh();
            },
            icon: const Icon(Icons.refresh_rounded, size: 16),
            label: const Text('Retry'),
          ),
        ],
      ],
    ),
  );

  Widget _emptySchema(GalaxyPalette palette, String message) => Padding(
    padding: const EdgeInsets.all(10),
    child: Text(
      message,
      style: TextStyle(color: palette.textSecondary, fontSize: 10.5),
    ),
  );

  Map<String, dynamic> _asMap(dynamic value) =>
      value is Map ? Map<String, dynamic>.from(value) : <String, dynamic>{};

  String _schemaType(Map<String, dynamic> schema) {
    final type = schema['type'];
    if (type is List) return type.join(' | ');
    if (type is String) return type;
    if (schema.containsKey('enum')) return 'choice';
    if (schema.containsKey('properties')) return 'object';
    if (schema.containsKey('items')) return 'array';
    return 'value';
  }

  String _pretty(dynamic value) {
    try {
      return const JsonEncoder.withIndent('  ').convert(value);
    } catch (_) {
      return '$value';
    }
  }
}
