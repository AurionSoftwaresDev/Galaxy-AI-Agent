import 'package:flutter/material.dart';

import '../../theme/galaxy_theme.dart';
import '../../widgets/provider_logo.dart';

/// Backend-driven provider selection, readiness, usage limits and fallbacks.
class VoiceTtsPage extends StatefulWidget {
  final Map<String, dynamic>? status;
  final Future<void> Function() onRefresh;
  final Future<bool> Function(Map<String, dynamic>) onSaveSettings;
  final Future<bool> Function(String) onSaveElevenLabsKey;

  const VoiceTtsPage({
    super.key,
    required this.status,
    required this.onRefresh,
    required this.onSaveSettings,
    required this.onSaveElevenLabsKey,
  });

  @override
  State<VoiceTtsPage> createState() => _VoiceTtsPageState();
}

class _VoiceTtsPageState extends State<VoiceTtsPage> {
  final _ollamaAddress = TextEditingController();
  final _freeCap = TextEditingController();
  final _cloudCap = TextEditingController();
  final _localCap = TextEditingController();
  final _spendCap = TextEditingController();
  final _replyCap = TextEditingController();
  String _provider = 'kokoro';
  String _tier = 'free';
  String _kokoroVoice = 'af_heart';
  String _ollamaModel = 'phonon';
  String _ollamaVoice = 'default';
  String _elevenModel = 'eleven_turbo_v2_5';
  String _elevenVoice = '';
  List<String> _fallbacks = ['kokoro', 'ollama_phonon'];
  bool _dirty = false;
  bool _saving = false;
  String? _feedback;

  Map<String, dynamic> get _prefs =>
      widget.status?['preferences'] as Map<String, dynamic>? ?? const {};
  List<Map<String, dynamic>> get _providers =>
      (widget.status?['providers'] as List<dynamic>? ?? const <dynamic>[])
          .whereType<Map<dynamic, dynamic>>()
          .map(Map<String, dynamic>.from)
          .toList();

  @override
  void initState() {
    super.initState();
    _applyStatus();
    WidgetsBinding.instance.addPostFrameCallback((_) => widget.onRefresh());
  }

  @override
  void didUpdateWidget(covariant VoiceTtsPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.status != widget.status && !_dirty) _applyStatus();
  }

  void _applyStatus() {
    if (_prefs.isEmpty) return;
    final p = _prefs;
    _provider = p['provider']?.toString() ?? 'kokoro';
    _tier = p['tier']?.toString() ?? 'free';
    _kokoroVoice = p['kokoro_voice']?.toString() ?? 'af_heart';
    _ollamaAddress.text =
        p['ollama_base_url']?.toString() ?? 'http://127.0.0.1:11434';
    _ollamaModel = p['ollama_model']?.toString() ?? 'phonon';
    _ollamaVoice = p['ollama_voice']?.toString() ?? 'default';
    _elevenModel = p['elevenlabs_model']?.toString() ?? 'eleven_turbo_v2_5';
    _elevenVoice = p['elevenlabs_voice_id']?.toString() ?? '';
    _freeCap.text = '${p['free_monthly_characters'] ?? 100000}';
    _cloudCap.text = '${p['premium_monthly_characters'] ?? 10000}';
    _localCap.text = '${p['premium_monthly_local_characters'] ?? 1000000}';
    _spendCap.text = '${p['premium_monthly_spend_usd'] ?? 0.8}';
    _replyCap.text = '${p['tts_max_chars'] ?? 1500}';
    _fallbacks = (p['fallbacks'] as List<dynamic>? ??
            <dynamic>['kokoro', 'ollama_phonon'])
        .map((item) => item.toString())
        .toList();
    _dirty = false;
  }

  @override
  void dispose() {
    _ollamaAddress.dispose();
    _freeCap.dispose();
    _cloudCap.dispose();
    _localCap.dispose();
    _spendCap.dispose();
    _replyCap.dispose();
    super.dispose();
  }

  void _edit(VoidCallback callback) {
    setState(() {
      callback();
      _dirty = true;
      _feedback = null;
    });
  }

  Future<void> _save() async {
    if (_saving) return;
    setState(() => _saving = true);
    final saved = await widget.onSaveSettings({
      'provider': _provider,
      'tier': _tier,
      'fallbacks': _fallbacks,
      'kokoro_voice': _kokoroVoice,
      'ollama_base_url': _ollamaAddress.text.trim(),
      'ollama_model': _ollamaModel,
      'ollama_voice': _ollamaVoice,
      'elevenlabs_model': _elevenModel,
      'elevenlabs_voice_id': _elevenVoice,
      'free_monthly_characters': int.tryParse(_freeCap.text) ?? 100000,
      'premium_monthly_characters': int.tryParse(_cloudCap.text) ?? 10000,
      'premium_monthly_local_characters':
          int.tryParse(_localCap.text) ?? 1000000,
      'premium_monthly_spend_usd': double.tryParse(_spendCap.text) ?? 0.8,
      'tts_max_chars': int.tryParse(_replyCap.text) ?? 1500,
    });
    if (!mounted) return;
    setState(() {
      _saving = false;
      _dirty = !saved;
      _feedback =
          saved ? 'Voice settings saved.' : 'Could not save voice settings.';
    });
  }

  Future<void> _setApiKey() async {
    final input = TextEditingController();
    final value = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Connect ElevenLabs'),
        content: TextField(
          controller: input,
          autofocus: true,
          obscureText: true,
          decoration: const InputDecoration(
            labelText: 'ElevenLabs API key',
            helperText:
                'Encrypted in Galaxy storage; reveal remains available from Environment.',
          ),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel')),
          FilledButton(
              onPressed: () => Navigator.pop(context, input.text),
              child: const Text('Save key')),
        ],
      ),
    );
    input.dispose();
    if (value == null || value.trim().isEmpty || !mounted) return;
    final saved = await widget.onSaveElevenLabsKey(value.trim());
    if (!mounted) return;
    setState(() => _feedback =
        saved ? 'ElevenLabs key saved securely.' : 'Could not save key.');
    if (saved) await widget.onRefresh();
  }

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final usage = widget.status?['usage'] as Map<String, dynamic>? ?? const {};
    final current = widget.status?['current_provider_name']?.toString() ??
        'Loading status…';
    final month = widget.status?['month']?.toString() ?? '';
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(22, 20, 22, 28),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          Expanded(
              child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                Row(children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(11),
                    child: Image.asset(
                      'assets/images/app_logo.png',
                      width: 42,
                      height: 42,
                      fit: BoxFit.cover,
                      errorBuilder: (context, error, stackTrace) => Container(
                        width: 42,
                        height: 42,
                        color: palette.panel,
                        child: Icon(Icons.auto_awesome_rounded,
                            color: palette.accent),
                      ),
                    ),
                  ),
                  const SizedBox(width: 11),
                  Expanded(
                    child: Text('Voice & TTS',
                        style: Theme.of(context)
                            .textTheme
                            .headlineSmall
                            ?.copyWith(fontWeight: FontWeight.w700)),
                  ),
                ]),
                const SizedBox(height: 4),
                Text(
                    'Speech providers are separate from your AI model provider.',
                    style: TextStyle(color: palette.textSecondary)),
              ])),
          IconButton(
              tooltip: 'Refresh provider status',
              onPressed: widget.onRefresh,
              icon: const Icon(Icons.refresh_rounded)),
        ]),
        const SizedBox(height: 14),
        _card(context,
            child: Row(children: [
              Icon(Icons.record_voice_over_rounded,
                  color: palette.accent, size: 28),
              const SizedBox(width: 12),
              Expanded(
                  child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                    Text('Currently using $current',
                        style: const TextStyle(fontWeight: FontWeight.w700)),
                    Text('Usage period: $month · UTC calendar month',
                        style: TextStyle(
                            color: palette.textSecondary, fontSize: 12)),
                  ])),
              _statusChip(context, _tier.toUpperCase(), palette.accent),
            ])),
        const SizedBox(height: 12),
        _card(context,
            child:
                Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              _title(context, 'Usage plan & limits', Icons.shield_moon_rounded),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: _tier,
                decoration: const InputDecoration(labelText: 'Usage profile'),
                items: const [
                  DropdownMenuItem(
                      value: 'free', child: Text('Free · local speech')),
                  DropdownMenuItem(
                      value: 'premium',
                      child: Text('Premium · capped cloud speech')),
                ],
                onChanged: (value) =>
                    value == null ? null : _edit(() => _tier = value),
              ),
              const SizedBox(height: 8),
              Text(
                  _tier == 'free'
                      ? 'Free keeps ElevenLabs disabled. Local speech uses the monthly character cap; system voice remains the final fallback.'
                      : 'Premium enables your ElevenLabs key within app-side caps. This is a local usage profile, not an account subscription check; ElevenLabs billing still applies.',
                  style: TextStyle(color: palette.textSecondary, fontSize: 12)),
              const SizedBox(height: 12),
              Wrap(spacing: 10, runSpacing: 10, children: [
                _numberField(context, 'Free local chars/month', _freeCap),
                if (_tier == 'premium') ...[
                  _numberField(context, 'Premium local chars/month', _localCap),
                  _numberField(context, 'Cloud chars/month', _cloudCap),
                  _numberField(context, 'Estimated spend cap · USD', _spendCap),
                ],
                _numberField(context, 'Max chars per reply', _replyCap),
              ]),
              const SizedBox(height: 12),
              Wrap(spacing: 8, runSpacing: 8, children: [
                _statusChip(
                    context,
                    'Cloud: ${usage['characters_by_provider'] is Map ? (usage['characters_by_provider'] as Map)['elevenlabs'] ?? 0 : 0} / ${usage['premium_monthly_character_limit'] ?? 10000}',
                    palette.accentSecondary),
                _statusChip(
                    context,
                    'Estimated spend: \$${usage['estimated_spend_usd'] ?? '0.00'} / \$${usage['premium_monthly_spend_limit_usd'] ?? '0.80'}',
                    palette.accent),
              ]),
              const SizedBox(height: 6),
              Text(
                  'Spend is an app estimate, not your live provider balance or invoice.',
                  style: TextStyle(color: palette.textSecondary, fontSize: 11)),
            ])),
        const SizedBox(height: 12),
        _card(context,
            child:
                Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              _title(context, 'Available providers', Icons.hub_rounded),
              const SizedBox(height: 4),
              Text('Provider status and setup details come from the backend.',
                  style: TextStyle(color: palette.textSecondary, fontSize: 12)),
              const SizedBox(height: 10),
              if (_providers.isEmpty)
                const LinearProgressIndicator(minHeight: 2),
              for (final item in _providers) _providerTile(context, item),
            ])),
        const SizedBox(height: 12),
        _card(context,
            child:
                Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              _title(context, 'Provider setup', Icons.tune_rounded),
              const SizedBox(height: 12),
              if (_provider == 'kokoro') _kokoroSetup(context),
              if (_provider == 'ollama_phonon') _ollamaSetup(context),
              if (_provider == 'elevenlabs') _elevenSetup(context),
              if (_provider == 'system')
                Text('Uses the operating system voice engine.',
                    style: TextStyle(color: palette.textSecondary)),
            ])),
        const SizedBox(height: 12),
        _card(context,
            child:
                Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              _title(context, 'Local fallback order', Icons.alt_route_rounded),
              Text('System voice is always the final safety fallback.',
                  style: TextStyle(color: palette.textSecondary, fontSize: 12)),
              for (final item in _providers.where(
                  (item) => item['id'] != _provider && item['id'] != 'system'))
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  dense: true,
                  value: _fallbacks.contains(item['id']),
                  title: Text(
                      '${item['name']} · ${item['available'] == true ? 'ready' : 'not ready'}'),
                  onChanged: (checked) => _edit(() {
                    final id = item['id'].toString();
                    _fallbacks.remove(id);
                    if (checked == true) _fallbacks.add(id);
                  }),
                ),
            ])),
        if (_feedback != null) ...[
          const SizedBox(height: 10),
          Text(_feedback!, style: TextStyle(color: palette.accent))
        ],
        const SizedBox(height: 14),
        Align(
            alignment: Alignment.centerRight,
            child: FilledButton.icon(
              onPressed: _saving ? null : _save,
              icon: _saving
                  ? const SizedBox.square(
                      dimension: 16,
                      child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.save_rounded),
              label: Text(_saving ? 'Saving…' : 'Save TTS settings'),
            )),
      ]),
    );
  }

  String _providerLogoAsset(String id) => switch (id) {
    'kokoro' => 'assets/images/providers/TTS/kokoro-logo.png',
    'ollama_phonon' => 'assets/images/providers/TTS/ollama-phonon-logo.png',
    'elevenlabs' => 'assets/images/providers/TTS/elevenlabs-logo.png',
    'system' => 'assets/images/providers/TTS/default-systemTTS-logo.png',
    _ => 'assets/images/providers/TTS/default-systemTTS-logo.png',
  };

  IconData _providerFallbackIcon(String id) => switch (id) {
    'kokoro' => Icons.graphic_eq_rounded,
    'ollama_phonon' => Icons.memory_rounded,
    'elevenlabs' => Icons.record_voice_over_rounded,
    _ => Icons.mic_rounded,
  };

  Widget _providerTile(BuildContext context, Map<String, dynamic> item) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final id = item['id']?.toString() ?? '';
    final active = id == _provider;
    final ready = item['available'] == true;
    final limitReached = item['limit_reached'] == true;
    final label = limitReached
        ? 'LIMIT REACHED'
        : ready
            ? 'READY'
            : (item['configured'] == true
                ? 'CHECK CONNECTION'
                : 'SETUP NEEDED');
    final statusColor = limitReached
        ? const Color(0xFFF87171)
        : ready
            ? const Color(0xFF34D399)
            : const Color(0xFFFBBF24);
    return Card(
      color: active ? palette.accent.withValues(alpha: .08) : palette.panel,
      child: ListTile(
        onTap: () => _edit(() => _provider = id),
        leading: Row(mainAxisSize: MainAxisSize.min, children: [
          ProviderLogo(
            assetPath: _providerLogoAsset(id),
            fallbackIcon: _providerFallbackIcon(id),
            size: 42,
          ),
          const SizedBox(width: 7),
          Icon(
            active ? Icons.radio_button_checked : Icons.radio_button_off,
            color: active ? palette.accent : palette.textSecondary,
            size: 18,
          ),
        ]),
        title: Wrap(
            spacing: 8,
            runSpacing: 5,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(item['name']?.toString() ?? id,
                  style: const TextStyle(fontWeight: FontWeight.w700)),
              _statusChip(
                  context,
                  active
                      ? 'ACTIVE'
                      : (item['tier']?.toString().toUpperCase() ?? 'LOCAL'),
                  palette.accentSecondary),
              _statusChip(context, label, statusColor),
            ]),
        subtitle: Padding(
            padding: const EdgeInsets.only(top: 5),
            child: Text(
                '${item['message'] ?? ''}\n${item['monthly_usage_characters'] ?? 0} chars used this month · limit ${item['monthly_usage_limit'] ?? '—'}',
                style: TextStyle(color: palette.textSecondary, fontSize: 12))),
        isThreeLine: true,
      ),
    );
  }

  Widget _kokoroSetup(BuildContext context) {
    final item = _providerDetails('kokoro');
    final voices = (item?['voices'] as List<dynamic>? ?? const ['af_heart'])
        .map((v) => v.toString())
        .toList();
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(
          'Local/offline speech. Install Kokoro and cache its model and voice before use; status checks never download assets.',
          style: TextStyle(
              color:
                  Theme.of(context).extension<GalaxyPalette>()!.textSecondary)),
      const SizedBox(height: 10),
      _dropdown(context, 'Voice', _kokoroVoice, voices,
          (value) => _edit(() => _kokoroVoice = value)),
      const SizedBox(height: 8),
      SelectableText(
          'Setup: ${item?['setup_url'] ?? 'Kokoro upstream guide'} · this project Python runtime may need a compatible Kokoro setup.',
          style: const TextStyle(fontSize: 11)),
    ]);
  }

  Widget _ollamaSetup(BuildContext context) {
    final item = _providerDetails('ollama_phonon');
    final models = (item?['models'] as List<dynamic>? ?? const ['phonon'])
        .map((v) => v.toString())
        .toList();
    final voices = (item?['voices'] as List<dynamic>? ?? const ['default'])
        .map((v) => v.toString())
        .toList();
    return Column(children: [
      TextField(
          controller: _ollamaAddress,
          onChanged: (_) => _edit(() {}),
          decoration: const InputDecoration(labelText: 'Ollama address')),
      const SizedBox(height: 8),
      _dropdown(context, 'Speech model', _ollamaModel, models,
          (value) => _edit(() => _ollamaModel = value)),
      const SizedBox(height: 8),
      _dropdown(context, 'Voice', _ollamaVoice, voices,
          (value) => _edit(() => _ollamaVoice = value)),
      const SizedBox(height: 8),
      SelectableText(
          'Guide: ${item?['guide_url'] ?? 'Ollama speech'} · Model: ${item?['setup_url'] ?? 'Phonon'}',
          style: const TextStyle(fontSize: 11)),
    ]);
  }

  Widget _elevenSetup(BuildContext context) {
    final item = _providerDetails('elevenlabs');
    final voices = (item?['voices'] as List<dynamic>? ?? const <dynamic>[])
        .whereType<Map<dynamic, dynamic>>()
        .map(Map<String, dynamic>.from)
        .toList();
    final models = (item?['models'] as List<dynamic>? ?? const <dynamic>[])
        .whereType<Map<dynamic, dynamic>>()
        .map(Map<String, dynamic>.from)
        .toList();
    final ids =
        voices.map((voice) => voice['voice_id']?.toString() ?? '').toSet();
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(children: [
        Expanded(
            child: Text(item?['configured'] == true
                ? 'API key configured (hidden).'
                : 'API key not configured.')),
        OutlinedButton.icon(
            onPressed: _setApiKey,
            icon: const Icon(Icons.key_rounded),
            label:
                Text(item?['configured'] == true ? 'Replace key' : 'Set key'))
      ]),
      if (item?['message'] != null)
        Padding(
            padding: const EdgeInsets.symmetric(vertical: 6),
            child: Text(item!['message'].toString(),
                style: TextStyle(
                    color: Theme.of(context)
                        .extension<GalaxyPalette>()!
                        .textSecondary))),
      const SizedBox(height: 8),
      _dropdownMap(context, 'Speech model', models, _elevenModel,
          (value) => _edit(() => _elevenModel = value),
          labelKey: 'name', valueKey: 'id'),
      const SizedBox(height: 8),
      _dropdownMap(
          context,
          'Voice',
          voices,
          ids.contains(_elevenVoice) ? _elevenVoice : null,
          (value) => _edit(() => _elevenVoice = value),
          labelKey: 'name',
          valueKey: 'voice_id'),
      const SizedBox(height: 8),
      SelectableText(
          'API key: ${item?['setup_url'] ?? 'not available'}\nPricing: ${item?['pricing_url'] ?? 'not available'}',
          style: const TextStyle(fontSize: 11)),
    ]);
  }

  Map<String, dynamic>? _providerDetails(String id) {
    for (final item in _providers) {
      if (item['id'] == id) return item;
    }
    return null;
  }

  Widget _dropdown(BuildContext context, String label, String value,
          List<String> values, ValueChanged<String> onChanged) =>
      DropdownButtonFormField<String>(
        value: values.contains(value) ? value : values.first,
        isExpanded: true,
        decoration: InputDecoration(labelText: label),
        items: [
          for (final option in values)
            DropdownMenuItem(value: option, child: Text(option))
        ],
        onChanged: (next) {
          if (next != null) onChanged(next);
        },
      );

  Widget _dropdownMap(
          BuildContext context,
          String label,
          List<Map<String, dynamic>> values,
          String? selected,
          ValueChanged<String> onChanged,
          {required String labelKey,
          required String valueKey}) =>
      DropdownButtonFormField<String>(
        value: values.any((item) => item[valueKey]?.toString() == selected)
            ? selected
            : null,
        isExpanded: true,
        decoration: InputDecoration(labelText: label),
        hint: Text(
            values.isEmpty ? 'Provider list unavailable' : 'Choose $label'),
        items: [
          for (final item in values)
            DropdownMenuItem(
                value: item[valueKey]?.toString(),
                child: Text('${item[labelKey] ?? item[valueKey]}'))
        ],
        onChanged: (next) {
          if (next != null) onChanged(next);
        },
      );

  Widget _numberField(BuildContext context, String label,
          TextEditingController controller) =>
      SizedBox(
        width: 210,
        child: TextField(
          controller: controller,
          keyboardType: TextInputType.number,
          onChanged: (_) => _edit(() {}),
          decoration: InputDecoration(labelText: label, isDense: true),
        ),
      );

  Widget _card(BuildContext context, {required Widget child}) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
            color: palette.surface.withValues(alpha: .76),
            border: Border.all(color: palette.border),
            borderRadius: BorderRadius.circular(16)),
        child: child);
  }

  Widget _title(BuildContext context, String label, IconData icon) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Row(children: [
      Icon(icon, size: 19, color: palette.accent),
      const SizedBox(width: 9),
      Text(label,
          style: TextStyle(
              color: palette.textPrimary,
              fontSize: 14,
              fontWeight: FontWeight.w700))
    ]);
  }

  Widget _statusChip(BuildContext context, String label, Color color) =>
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
            color: color.withValues(alpha: .12),
            border: Border.all(color: color.withValues(alpha: .35)),
            borderRadius: BorderRadius.circular(99)),
        child: Text(label,
            style: TextStyle(
                color: color,
                fontSize: 9.5,
                fontWeight: FontWeight.w800,
                letterSpacing: .35)),
      );
}
