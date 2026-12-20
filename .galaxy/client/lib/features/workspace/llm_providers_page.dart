import 'dart:async';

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
  bool _refreshing = false;
  bool _pulling = false;
  String? _pullMessage;
  double? _pullProgress;

  @override
  void initState() {
    super.initState();
    unawaited(widget.controller.refreshAgentSettings(discoverModels: true));
  }

  @override
  void dispose() {
    _modelController.dispose();
    super.dispose();
  }

  Future<void> _refresh() async {
    if (_refreshing) return;
    setState(() => _refreshing = true);
    await widget.controller.refreshAgentSettings(discoverModels: true);
    if (mounted) setState(() => _refreshing = false);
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

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final settings = widget.controller.settings;
        final providers = settings.availableProviders;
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
                        'Select a provider and its model. The light default setup stays unchanged until you switch.',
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
            const SizedBox(height: 18),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.only(bottom: 24),
                children: [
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
                      final models =
                          settings.availableModelsByProvider[name] ??
                          const <String>[];
                      final active = settings.activeProvider == name;
                      final selectedModel = active
                          ? settings.activeModel
                          : null;
                      final value = models.contains(selectedModel)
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
                                        Row(
                                          children: [
                                            Text(
                                              name,
                                              style: TextStyle(
                                                color: palette.textPrimary,
                                                fontWeight: FontWeight.w700,
                                                fontSize: 16,
                                              ),
                                            ),
                                            const SizedBox(width: 9),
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
                              Row(
                                children: [
                                  Expanded(
                                    child: DropdownButtonFormField<String>(
                                      value: value,
                                      isExpanded: true,
                                      dropdownColor: palette.surface,
                                      decoration: InputDecoration(
                                        labelText: 'Model',
                                        helperText:
                                            '${models.length} model choices',
                                        filled: true,
                                        fillColor: palette.background,
                                        border: OutlineInputBorder(
                                          borderRadius: BorderRadius.circular(
                                            12,
                                          ),
                                        ),
                                      ),
                                      items: models
                                          .map(
                                            (model) => DropdownMenuItem(
                                              value: model,
                                              child: Text(
                                                model,
                                                overflow: TextOverflow.ellipsis,
                                              ),
                                            ),
                                          )
                                          .toList(),
                                      onChanged: models.isEmpty
                                          ? null
                                          : (model) async {
                                              if (model != null)
                                                await widget.controller
                                                    .changeProvider(
                                                      name,
                                                      modelName: model,
                                                    );
                                            },
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  FilledButton.icon(
                                    onPressed:
                                        value == null ||
                                            (active &&
                                                value == settings.activeModel)
                                        ? null
                                        : () =>
                                              widget.controller.changeProvider(
                                                name,
                                                modelName: value,
                                              ),
                                    icon: const Icon(Icons.check_rounded),
                                    label: Text(
                                      active ? 'Selected' : 'Use provider',
                                    ),
                                  ),
                                ],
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
                        Row(
                          children: [
                            Expanded(
                              child: TextField(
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
                              ),
                            ),
                            const SizedBox(width: 10),
                            FilledButton.icon(
                              onPressed: _pulling ? null : _pullModel,
                              icon: const Icon(Icons.download_rounded),
                              label: const Text('Download'),
                            ),
                          ],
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
