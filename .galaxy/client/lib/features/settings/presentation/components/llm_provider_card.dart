import 'package:flutter/material.dart';

/// LLM provider and account-visible model selectors in Backend Settings.
class LlmProviderCard extends StatelessWidget {
  final List<String> providers;
  final Map<String, List<String>> modelsByProvider;
  final Map<String, String> discoveryStatuses;
  final String? selectedProvider;
  final String? selectedModel;
  final bool isSaving;
  final bool isRefreshingModels;
  final ValueChanged<String?> onProviderChanged;
  final ValueChanged<String?> onModelChanged;
  final VoidCallback onRefreshModels;

  const LlmProviderCard({
    super.key,
    required this.providers,
    required this.modelsByProvider,
    required this.discoveryStatuses,
    required this.selectedProvider,
    required this.selectedModel,
    required this.isSaving,
    required this.isRefreshingModels,
    required this.onProviderChanged,
    required this.onModelChanged,
    required this.onRefreshModels,
  });

  String _providerKey(String provider) => switch (provider) {
    'ChatGoogleGenerativeAI' => 'Gemini',
    'ChatOllama' => 'Ollama',
    'ChatMistralAI' => 'Mistral',
    'ChatOpenAI' => 'OpenAI',
    _ => provider,
  };

  String _statusText(String? status) => switch (status) {
    'available' => 'Account-visible models loaded',
    'not_configured' =>
      'Showing configured models; provider credentials are not set',
    'connection_error' =>
      'Provider could not be reached; showing configured models',
    'provider_http_error' =>
      'Provider rejected model discovery; showing configured models',
    'invalid_provider_response' =>
      'Provider returned an unreadable list; showing configured models',
    _ => 'Configured models shown; refresh to check provider availability',
  };

  @override
  Widget build(BuildContext context) {
    final providerValue = providers.contains(selectedProvider)
        ? selectedProvider
        : (providers.isNotEmpty ? providers.first : null);
    final providerKey = providerValue == null
        ? ''
        : _providerKey(providerValue);
    final models = modelsByProvider[providerKey] ?? const <String>[];
    final modelValue = models.contains(selectedModel)
        ? selectedModel
        : (models.isNotEmpty ? models.first : null);
    final discoveryStatus = discoveryStatuses[providerKey];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'LLM Provider and Model',
          style: TextStyle(fontSize: 12, color: Color(0xFF94A3B8)),
        ),
        const SizedBox(height: 7),
        _dropdown<String>(
          value: providerValue,
          hint: 'Connect backend to load providers',
          icon: Icons.hub_outlined,
          items: providers
              .map(
                (provider) => DropdownMenuItem(
                  value: provider,
                  child: Text(_providerKey(provider)),
                ),
              )
              .toList(),
          onChanged: isSaving || isRefreshingModels ? null : onProviderChanged,
        ),
        const SizedBox(height: 9),
        Row(
          children: [
            const Expanded(
              child: Text(
                'MODEL',
                style: TextStyle(
                  color: Color(0xFF64748B),
                  fontSize: 9,
                  letterSpacing: 1,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
            TextButton.icon(
              onPressed: isRefreshingModels || isSaving
                  ? null
                  : onRefreshModels,
              icon: isRefreshingModels
                  ? const SizedBox(
                      width: 12,
                      height: 12,
                      child: CircularProgressIndicator(strokeWidth: 1.5),
                    )
                  : const Icon(Icons.refresh_rounded, size: 14),
              label: const Text('Refresh models'),
              style: TextButton.styleFrom(
                foregroundColor: const Color(0xFF67E8F9),
                padding: const EdgeInsets.symmetric(horizontal: 7),
                textStyle: const TextStyle(fontSize: 10),
              ),
            ),
          ],
        ),
        const SizedBox(height: 3),
        _dropdown<String>(
          value: modelValue,
          hint: models.isEmpty ? 'No model choices returned' : 'Select a model',
          icon: Icons.memory_rounded,
          items: models
              .map(
                (model) => DropdownMenuItem(
                  value: model,
                  child: Text(model, overflow: TextOverflow.ellipsis),
                ),
              )
              .toList(),
          onChanged: isSaving || isRefreshingModels || models.isEmpty
              ? null
              : onModelChanged,
        ),
        const SizedBox(height: 6),
        Row(
          children: [
            const Icon(
              Icons.info_outline_rounded,
              size: 13,
              color: Color(0xFF64748B),
            ),
            const SizedBox(width: 5),
            Expanded(
              child: Text(
                '${models.length} listed · ${_statusText(discoveryStatus)}',
                style: const TextStyle(
                  fontSize: 10,
                  color: Color(0xFF64748B),
                  height: 1.3,
                ),
              ),
            ),
          ],
        ),
        if (isSaving) ...[
          const SizedBox(height: 7),
          const LinearProgressIndicator(minHeight: 2),
        ],
      ],
    );
  }

  Widget _dropdown<T>({
    required T? value,
    required String hint,
    required IconData icon,
    required List<DropdownMenuItem<T>> items,
    required ValueChanged<T?>? onChanged,
  }) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10),
    decoration: BoxDecoration(
      color: const Color(0xFF111827),
      borderRadius: BorderRadius.circular(9),
      border: Border.all(color: const Color(0xFF1E293B)),
    ),
    child: DropdownButtonHideUnderline(
      child: DropdownButton<T>(
        value: value,
        isExpanded: true,
        dropdownColor: const Color(0xFF111827),
        borderRadius: BorderRadius.circular(10),
        icon: const Icon(
          Icons.expand_more_rounded,
          color: Color(0xFF67E8F9),
          size: 18,
        ),
        hint: Row(
          children: [
            Icon(icon, size: 15, color: const Color(0xFF64748B)),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                hint,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 11, color: Color(0xFF64748B)),
              ),
            ),
          ],
        ),
        selectedItemBuilder: (context) => items
            .map(
              (item) => Align(
                alignment: Alignment.centerLeft,
                child: DefaultTextStyle(
                  style: const TextStyle(
                    fontSize: 11.5,
                    color: Color(0xFFF1F5F9),
                  ),
                  child: item.child,
                ),
              ),
            )
            .toList(),
        style: const TextStyle(fontSize: 11.5, color: Color(0xFFF1F5F9)),
        items: items,
        onChanged: onChanged,
      ),
    ),
  );
}
