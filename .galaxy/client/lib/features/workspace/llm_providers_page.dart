import 'package:flutter/material.dart';

import '../../state/assistant_controller.dart';
import '../../theme/galaxy_theme.dart';
import '../../widgets/provider_logo.dart';

/// Provider management lives in its own workspace so model selection is easy
/// to find and doesn't compete with ordinary desktop preferences.
class LlmProvidersPage extends StatefulWidget {
  final AssistantController controller;

  const LlmProvidersPage({super.key, required this.controller});

  @override
  State<LlmProvidersPage> createState() => _LlmProvidersPageState();
}

class _LlmProvidersPageState extends State<LlmProvidersPage> {
  final _modelController = TextEditingController(text: 'llama3.2:1b');
  final _catalogSearchController = TextEditingController();
  final Map<String, String> _pendingModels = {};
  Map<String, List<Map<String, dynamic>>>? _catalogSource;
  List<Map<String, dynamic>> _sortedCatalog = const [];
  String _catalogFilter = 'All';
  bool _refreshing = false;
  bool _catalogLoading = true;
  bool _pulling = false;
  String? _pullMessage;
  double? _pullProgress;

  @override
  void initState() {
    super.initState();
    _loadProviderData();
  }

  @override
  void dispose() {
    _modelController.dispose();
    _catalogSearchController.dispose();
    super.dispose();
  }

  Future<void> _loadProviderData() async {
    await widget.controller.refreshAgentSettings();
    if (!mounted) return;
    setState(() => _catalogLoading = true);
    await widget.controller.refreshDiscoveredAgentModels();
    if (mounted) setState(() => _catalogLoading = false);
  }

  Future<void> _refresh() async {
    if (_refreshing) return;
    setState(() {
      _refreshing = true;
      _catalogLoading = true;
    });
    await widget.controller.refreshAgentSettings();
    await widget.controller.refreshDiscoveredAgentModels();
    if (mounted) setState(() => _refreshing = false);
    if (mounted) setState(() => _catalogLoading = false);
  }

  Future<void> _pullModel() async {
    final model = _modelController.text.trim();
    if (model.isEmpty || _pulling) return;
    setState(() {
      _pulling = true;
      _pullMessage = 'Starting $model…';
      _pullProgress = null;
    });
    final started = await widget.controller.startOllamaModelPull(model);
    final jobId = started?['job_id']?.toString();
    if (jobId == null) {
      if (mounted)
        setState(() {
          _pulling = false;
          _pullMessage = 'Could not start download. Check that Ollama is installed and running.';
        });
      return;
    }
    var failedPolls = 0;
    while (mounted) {
      await Future<void>.delayed(const Duration(seconds: 1));
      final status = await widget.controller.getOllamaModelPull(jobId);
      if (status == null) {
        failedPolls++;
        if (failedPolls >= 5) {
          if (mounted) {
            setState(() {
              _pulling = false;
              _pullMessage = 'Lost download status connection. Check Ollama and refresh the model list.';
            });
          }
          return;
        }
        continue;
      }
      failedPolls = 0;
      final rawProgress = status['progress'];
      final progress = rawProgress is num ? rawProgress.toDouble() / 100 : null;
      final state = status['state']?.toString();
      if (mounted)
        setState(() {
          _pullMessage = status['status']?.toString();
          _pullProgress = progress;
        });
      if (state == 'complete' || state == 'failed') {
        if (state == 'complete')
          await widget.controller.refreshAgentSettings(discoverModels: true);
        if (mounted) setState(() => _pulling = false);
        return;
      }
    }
  }

  String _friendly(String provider) => switch (provider) {
    'ChatGoogleGenerativeAI' => 'Gemini',
    'ChatOllama' => 'Ollama',
    'ChatMistralAI' => 'Mistral',
    'ChatOpenAI' => 'OpenAI',
    'GroqChatOpenAI' => 'Groq',
    'DeepSeekChatOpenAI' => 'DeepSeek',
    _ => provider,
  };

  String _description(String name) => switch (name) {
    'Ollama' =>
      'Run models locally. Downloads happen only when you start them.',
    'Groq' => 'Fast hosted inference. Add GROQ_API_KEY to enable your account.',
    'DeepSeek' =>
      'Hosted reasoning and chat models. Add DEEPSEEK_API_KEY to connect.',
    'OpenAI' => 'OpenAI hosted models, configured with your own API key.',
    'Gemini' => 'Google hosted models, configured with your Google AI key.',
    'Mistral' => 'Mistral hosted models, configured with your Mistral key.',
    _ => 'Choose an available model for this provider.',
  };

  IconData _icon(String provider) => switch (provider) {
    'Ollama' => Icons.memory_rounded,
    'Groq' => Icons.bolt_rounded,
    'DeepSeek' => Icons.waves_rounded,
    'OpenAI' => Icons.auto_awesome_rounded,
    'Gemini' => Icons.diamond_rounded,
    'Mistral' => Icons.air_rounded,
    _ => Icons.hub_rounded,
  };

  String _logoAsset(String provider) => switch (provider) {
    'Gemini' => 'assets/images/providers/LLM/gemini-logo.png',
    'Ollama' => 'assets/images/providers/LLM/ollama-logo.png',
    'Mistral' => 'assets/images/providers/LLM/mistral-logo.png',
    'OpenAI' => 'assets/images/providers/LLM/openAI-logo.png',
    'Groq' => 'assets/images/providers/LLM/groq-logo.png',
    'DeepSeek' => 'assets/images/providers/LLM/deepseek-logo.png',
    _ => 'assets/images/app_logo.png',
  };

  List<Map<String, dynamic>> _visiblePublicModels() {
    final source = widget.controller.publicModelCatalog;
    if (!identical(source, _catalogSource)) {
      _catalogSource = source;
      final models = <Map<String, dynamic>>[];
      for (final entry in source.entries) {
        for (final model in entry.value) {
          models.add({
            ...model,
            '_provider': entry.key,
            '_search': '${entry.key} ${model['name']} ${model['id']} ${model['status']}'
                .toLowerCase(),
          });
        }
      }
      int rank(Map<String, dynamic> model) => switch (model['access']) {
        'free' => 0,
        'paid' => 1,
        _ => 2,
      };
      models.sort((a, b) {
        final accessOrder = rank(a).compareTo(rank(b));
        if (accessOrder != 0) return accessOrder;
        final providerOrder = '${a['_provider']}'.compareTo('${b['_provider']}');
        if (providerOrder != 0) return providerOrder;
        return (a['name']?.toString() ?? a['id']?.toString() ?? '')
            .toLowerCase()
            .compareTo((b['name']?.toString() ?? b['id']?.toString() ?? '').toLowerCase());
      });
      _sortedCatalog = models;
    }
    final query = _catalogSearchController.text.trim().toLowerCase();
    return _sortedCatalog.where((model) {
      final access = model['access']?.toString() ?? 'unknown';
      final status = model['status']?.toString() ?? '';
      final matchesFilter = switch (_catalogFilter) {
        'Free' => access == 'free',
        'Paid' => access == 'paid',
        'Provider status' => status.isNotEmpty,
        'No price data' => access == 'unknown',
        _ => true,
      };
      if (!matchesFilter) return false;
      if (query.isEmpty) return true;
      return (model['_search'] as String).contains(query);
    }).toList();
  }

  int get _publicModelCount => widget.controller.publicModelCatalog.values.fold(
    0,
    (sum, models) => sum + models.length,
  );

  Map<String, dynamic>? _publicModel(String provider, String id) {
    for (final model in widget.controller.publicModelCatalog[provider] ??
        const <Map<String, dynamic>>[]) {
      if (model['id'] == id) return model;
    }
    return null;
  }

  String _compactTokens(int value) => switch (value) {
    >= 1000000 => '${(value / 1000000).toStringAsFixed(1)}M',
    >= 1000 => '${(value / 1000).round()}K',
    _ => '$value',
  };

  Future<String?> _chooseModel(
    String provider,
    List<String> models,
    String? current,
  ) async {
    final search = TextEditingController();
    final sorted = [...models]..sort((a, b) => a.toLowerCase().compareTo(b.toLowerCase()));
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final screenSize = MediaQuery.sizeOf(context);
    final dialogWidth = (screenSize.width - 72).clamp(240.0, 560.0).toDouble();
    final dialogHeight = (screenSize.height * .7).clamp(280.0, 520.0).toDouble();
    final selected = await showDialog<String>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) {
          final query = search.text.trim().toLowerCase();
          final visible = sorted
              .where((model) => model.toLowerCase().contains(query))
              .toList();
          return AlertDialog(
            backgroundColor: palette.surface,
            title: Text('Choose $provider model'),
            content: SizedBox(
              width: dialogWidth,
              height: dialogHeight,
              child: Column(
                children: [
                  TextField(
                    controller: search,
                    autofocus: true,
                    onChanged: (_) => setDialogState(() {}),
                    decoration: InputDecoration(
                      hintText: 'Search ${models.length} account models',
                      prefixIcon: const Icon(Icons.search_rounded),
                    ),
                  ),
                  const SizedBox(height: 10),
                  Expanded(
                    child: visible.isEmpty
                        ? Center(
                            child: Text(
                              'No models match this search.',
                              style: TextStyle(color: palette.textSecondary),
                            ),
                          )
                        : ListView.builder(
                            itemCount: visible.length,
                            itemBuilder: (context, index) {
                              final model = visible[index];
                              final metadata = _publicModel(provider, model);
                              final access = metadata?['access']?.toString();
                              final contextLimit = metadata?['context'];
                              final outputLimit = metadata?['output_limit'];
                              return ListTile(
                                dense: true,
                                selected: model == current,
                                title: Text(
                                  model,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                subtitle: metadata == null
                                    ? null
                                    : Text([
                                        if (access != null) access,
                                        if (contextLimit is int)
                                          'context ${contextLimit} tokens',
                                        if (outputLimit is int)
                                          'output ${outputLimit} tokens',
                                      ].join(' · ')),
                                trailing: model == current
                                    ? Icon(Icons.check_circle_rounded, color: palette.accent)
                                    : const Icon(Icons.chevron_right_rounded),
                                onTap: () => Navigator.of(dialogContext).pop(model),
                              );
                            },
                          ),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(dialogContext).pop(),
                child: const Text('Cancel'),
              ),
            ],
          );
        },
      ),
    );
    search.dispose();
    return selected;
  }

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final settings = widget.controller.settings;
        final providers = settings.availableProviders;
        final publicModels = _visiblePublicModels();
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'LLM providers',
                        style: TextStyle(
                          color: palette.textPrimary,
                          fontSize: 25,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        'Search account models or browse public pricing and token limits. Only account-visible models can be selected.',
                        style: TextStyle(color: palette.textSecondary),
                      ),
                    ],
                  ),
                ),
                IconButton.filledTonal(
                  onPressed: _refreshing ? null : _refresh,
                  icon: _refreshing
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.refresh_rounded),
                  tooltip: 'Refresh provider models',
                ),
              ],
            ),
            ...[
              const SizedBox(height: 14),
              TextField(
                controller: _catalogSearchController,
                onChanged: (_) => setState(() {}),
                decoration: InputDecoration(
                  labelText: 'Search public model catalog',
                  hintText: 'Search by model name or ID',
                  prefixIcon: const Icon(Icons.search_rounded),
                  suffixIcon: _catalogSearchController.text.isEmpty
                      ? null
                      : IconButton(
                          tooltip: 'Clear model search',
                          onPressed: () {
                            _catalogSearchController.clear();
                            setState(() {});
                          },
                          icon: const Icon(Icons.close_rounded),
                        ),
                ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 7,
                runSpacing: 7,
                children: [
                  for (final filter in const [
                    'All',
                    'Free',
                    'Paid',
                    'Provider status',
                    'No price data',
                  ])
                    ChoiceChip(
                      label: Text(filter),
                      selected: _catalogFilter == filter,
                      onSelected: (_) => setState(() => _catalogFilter = filter),
                    ),
                ],
              ),
              const SizedBox(height: 5),
              Text(
                'Free/paid and token caps are public metadata. Provider account quotas and remaining rate limits may not be published.',
                style: TextStyle(color: palette.textSecondary, fontSize: 10.5),
              ),

            ],
            const SizedBox(height: 18),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.only(bottom: 24),
                children: [

                  if (_catalogLoading || widget.controller.publicModelCatalog.isNotEmpty) ...[
              const SizedBox(height: 12),
              _panel(
                palette,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            'All model catalog',
                            style: TextStyle(
                              color: palette.textPrimary,
                              fontSize: 15,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                        _badge(
                          '${publicModels.length} / $_publicModelCount',
                          palette.accent,
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Search and browse models from every provider here. Selectable entries are visible to your account.',
                      style: TextStyle(
                        color: palette.textSecondary,
                        fontSize: 11,
                      ),
                    ),
                    const SizedBox(height: 8),
                    SizedBox(
                      height: 250,
                      child: _catalogLoading && widget.controller.publicModelCatalog.isEmpty
                          ? const Center(child: CircularProgressIndicator())
                          : publicModels.isEmpty
                          ? Center(
                              child: Text(
                                'No catalog models match this search and filter.',
                                style: TextStyle(color: palette.textSecondary),
                              ),
                            )
                          : ListView.separated(
                              itemCount: publicModels.length,
                              separatorBuilder: (_, __) => Divider(
                                height: 1,
                                color: palette.border.withValues(alpha: .55),
                              ),
                              itemBuilder: (context, index) {
                                final model = publicModels[index];
                                final provider = model['_provider'].toString();
                                final modelId = model['id']?.toString() ?? '';
                                final accountModels =
                                    settings.availableModelsByProvider[provider] ??
                                    const <String>[];
                                final selectable = accountModels.contains(modelId);
                                final access =
                                    model['access']?.toString() ?? 'unknown';
                                final status =
                                    model['status']?.toString() ?? '';
                                final contextLimit = model['context'];
                                final outputLimit = model['output_limit'];
                                return ListTile(
                                  dense: true,
                                  contentPadding: const EdgeInsets.symmetric(
                                    horizontal: 3,
                                    vertical: 2,
                                  ),
                                  enabled: selectable,
                                  onTap: selectable
                                      ? () => setState(
                                          () => _pendingModels[provider] = modelId,
                                        )
                                      : null,
                                  title: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        model['name']?.toString() ?? modelId,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: TextStyle(
                                          color: selectable
                                              ? palette.textPrimary
                                              : palette.textSecondary,
                                          fontSize: 12,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                      const SizedBox(height: 5),
                                      Wrap(
                                        spacing: 5,
                                        runSpacing: 5,
                                        children: [
                                          _badge(
                                            access == 'unknown'
                                                ? 'NO PRICE'
                                                : access.toUpperCase(),
                                            access == 'free'
                                                ? palette.accent
                                                : access == 'paid'
                                                ? palette.accentSecondary
                                                : palette.textSecondary,
                                          ),
                                          if (status.isNotEmpty)
                                            _badge(
                                              status.toUpperCase(),
                                              palette.accentSecondary,
                                            ),
                                          if (contextLimit is int)
                                            _badge(
                                              'CTX ${_compactTokens(contextLimit)}',
                                              palette.accentSecondary,
                                            ),
                                          if (outputLimit is int)
                                            _badge(
                                              'OUT ${_compactTokens(outputLimit)}',
                                              palette.accent,
                                            ),
                                        ],
                                      ),
                                    ],
                                  ),
                                  subtitle: Text(
                                    '$provider · $modelId',
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      color: palette.textSecondary,
                                      fontSize: 10,
                                    ),
                                  ),
                                  trailing: Icon(
                                    selectable
                                        ? Icons.add_circle_outline_rounded
                                        : Icons.info_outline_rounded,
                                    color: selectable
                                        ? palette.accent
                                        : palette.textSecondary,
                                    size: 17,
                                  ),
                                );
                              },
                            ),
                    ),
                  ],
                ),
              ),
                  ],
                  if (providers.isEmpty)
                    _panel(
                      palette,
                      child: const Text(
                        'Connect to the backend to load providers and models.',
                      ),
                    )
                  else
                    ...providers.map((provider) {
                      final name = _friendly(provider);
                      final models = [
                        ...(settings.availableModelsByProvider[name] ??
                            const <String>[]),
                      ]..sort(
                          (a, b) => a.toLowerCase().compareTo(b.toLowerCase()),
                        );
                      final active = settings.activeProvider == name;
                      final selectedModel = active
                          ? settings.activeModel
                          : null;
                      final pendingModel = _pendingModels[name];
                      final value = models.contains(pendingModel)
                          ? pendingModel
                          : models.contains(selectedModel)
                          ? selectedModel
                          : (models.isNotEmpty ? models.first : null);
                      final discovery = settings.modelDiscoveryStatuses[name];
                      final availabilityLabel = active
                          ? 'ACTIVE'
                          : switch (discovery) {
                              'available' => 'CONNECTED',
                              'not_configured' => 'KEY NEEDED',
                              'connection_error' => 'OFFLINE',
                              'provider_http_error' => 'ACCESS ISSUE',
                              _ => 'AVAILABLE',
                            };
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: _panel(
                          palette,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Container(
                                    width: 42,
                                    height: 42,
                                    decoration: BoxDecoration(
                                      color: palette.accent.withValues(
                                        alpha: .12,
                                      ),
                                      borderRadius: BorderRadius.circular(13),
                                    ),
                                    child: ProviderLogo(
                                      assetPath: _logoAsset(name),
                                      fallbackIcon: _icon(name),
                                      size: 42,
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Wrap(
                                          crossAxisAlignment:
                                              WrapCrossAlignment.center,
                                          spacing: 9,
                                          runSpacing: 4,
                                          children: [
                                            Text(
                                              name,
                                              style: TextStyle(
                                                color: palette.textPrimary,
                                                fontWeight: FontWeight.w700,
                                                fontSize: 16,
                                              ),
                                            ),
                                            _badge(
                                              availabilityLabel,
                                              active
                                                  ? palette.accent
                                                  : palette.textSecondary,
                                            ),
                                          ],
                                        ),
                                        const SizedBox(height: 3),
                                        Text(
                                          _description(name),
                                          style: TextStyle(
                                            color: palette.textSecondary,
                                            fontSize: 12,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 15),
                              LayoutBuilder(
                                builder: (context, constraints) {
                                  final compact = constraints.maxWidth < 600;
                                  final picker = InkWell(
                                    borderRadius: BorderRadius.circular(12),
                                    onTap: models.isEmpty
                                        ? null
                                        : () async {
                                            final model = await _chooseModel(
                                              name,
                                              models,
                                              value,
                                            );
                                            if (model != null && mounted) {
                                              setState(() => _pendingModels[name] = model);
                                            }
                                          },
                                    child: InputDecorator(
                                      decoration: InputDecoration(
                                        labelText: 'Account model',
                                        helperText: models.isEmpty
                                            ? 'Refresh after configuring this provider'
                                            : '${models.length} models · tap to search',
                                        suffixIcon: const Icon(Icons.search_rounded),
                                        filled: true,
                                        fillColor: palette.background,
                                        border: OutlineInputBorder(
                                          borderRadius: BorderRadius.circular(12),
                                        ),
                                      ),
                                      child: Text(
                                        value ?? 'No account model available',
                                        overflow: TextOverflow.ellipsis,
                                        style: TextStyle(
                                          color: models.isEmpty
                                              ? palette.textSecondary
                                              : palette.textPrimary,
                                          fontSize: 13,
                                        ),
                                      ),
                                    ),
                                  );
                                  final apply = FilledButton.icon(
                                    onPressed: value == null ||
                                            (active && value == settings.activeModel)
                                        ? null
                                        : () async {
                                            final changed = await widget.controller
                                                .changeProvider(name, modelName: value);
                                            if (changed && mounted) {
                                              setState(() => _pendingModels.remove(name));
                                            }
                                          },
                                    icon: const Icon(Icons.check_rounded),
                                    label: Text(active ? 'Selected' : 'Use provider'),
                                  );
                                  if (compact) {
                                    return Column(
                                      crossAxisAlignment: CrossAxisAlignment.stretch,
                                      children: [picker, const SizedBox(height: 10), apply],
                                    );
                                  }
                                  return Row(
                                    children: [
                                      Expanded(child: picker),
                                      const SizedBox(width: 12),
                                      apply,
                                    ],
                                  );
                                },
                              ),
                              if (discovery == 'not_configured')
                                Padding(
                                  padding: const EdgeInsets.only(top: 8),
                                  child: Text(
                                    'Credentials are missing. Add this provider key in the Environment page to discover your account models.',
                                    style: TextStyle(
                                      color: palette.textSecondary,
                                      fontSize: 11,
                                    ),
                                  ),
                                ),
                              if (discovery == 'connection_error')
                                Padding(
                                  padding: const EdgeInsets.only(top: 8),
                                  child: Text(
                                    'Provider could not be reached. Check network access and refresh models.',
                                    style: TextStyle(
                                      color: palette.textSecondary,
                                      fontSize: 11,
                                    ),
                                  ),
                                ),
                            ],
                          ),
                        ),
                      );
                    }),
                  const SizedBox(height: 6),
                  _panel(
                    palette,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(Icons.download_rounded, color: palette.accent),
                            const SizedBox(width: 9),
                            Text(
                              'Install a local Ollama model',
                              style: TextStyle(
                                color: palette.textPrimary,
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 5),
                        Text(
                          'Model downloads use disk space and network bandwidth. Choose a small model to keep this setup lightweight.',
                          style: TextStyle(
                            color: palette.textSecondary,
                            fontSize: 12,
                          ),
                        ),
                        const SizedBox(height: 12),
                        LayoutBuilder(
                          builder: (context, constraints) {
                            final compact = constraints.maxWidth < 560;
                            final field = TextField(
                                controller: _modelController,
                                enabled: !_pulling,
                                decoration: InputDecoration(
                                  labelText: 'Ollama model name',
                                  hintText: 'for example: llama3.2:1b',
                                  filled: true,
                                  fillColor: palette.background,
                                  border: OutlineInputBorder(
                                    borderRadius: BorderRadius.circular(12),
                                  ),
                                ),
                              );
                            final download = FilledButton.icon(
                              onPressed: _pulling ? null : _pullModel,
                              icon: const Icon(Icons.download_rounded),
                              label: const Text('Download'),
                            );
                            if (compact) {
                              return Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [field, const SizedBox(height: 9), download],
                              );
                            }
                            return Row(
                              children: [
                                Expanded(child: field),
                                const SizedBox(width: 10),
                                download,
                              ],
                            );
                          },
                        ),
                        if (_pullMessage != null) ...[
                          const SizedBox(height: 10),
                          Text(
                            _pullMessage!,
                            style: TextStyle(
                              color: palette.textSecondary,
                              fontSize: 12,
                            ),
                          ),
                          const SizedBox(height: 5),
                          LinearProgressIndicator(value: _pullProgress),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        );
      },
    );
  }

  Widget _panel(GalaxyPalette palette, {required Widget child}) => Container(
    margin: const EdgeInsets.only(bottom: 4),
    padding: const EdgeInsets.all(17),
    decoration: BoxDecoration(
      color: palette.surface.withValues(alpha: .82),
      borderRadius: BorderRadius.circular(17),
      border: Border.all(color: palette.border),
    ),
    child: child,
  );

  Widget _badge(String text, Color color) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
    decoration: BoxDecoration(
      color: color.withValues(alpha: .12),
      borderRadius: BorderRadius.circular(99),
      border: Border.all(color: color.withValues(alpha: .3)),
    ),
    child: Text(
      text,
      style: TextStyle(
        color: color,
        fontSize: 9,
        fontWeight: FontWeight.w800,
        letterSpacing: .5,
      ),
    ),
  );
}
