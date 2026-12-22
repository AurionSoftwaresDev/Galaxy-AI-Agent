import 'package:flutter/material.dart';

import '../../theme/galaxy_theme.dart';

class StyleStudioPage extends StatelessWidget {
  final GalaxyThemeController controller;

  const StyleStudioPage({super.key, required this.controller});

  static const _presets = [
    (
      GalaxyThemePreset.galaxy,
      'Galaxy Default',
      'The original deep-space cyan look',
      Icons.auto_awesome_rounded,
    ),
    (
      GalaxyThemePreset.iceNeon,
      'Ice Blue Neon',
      'Cool blue glow on a midnight canvas',
      Icons.ac_unit_rounded,
    ),
    (
      GalaxyThemePreset.solarNeon,
      'Solar Yellow Neon',
      'Warm golden glow with amber depth',
      Icons.wb_sunny_rounded,
    ),
    (
      GalaxyThemePreset.midnightViolet,
      'Midnight Violet',
      'Soft violet accents on a deep plum canvas',
      Icons.nights_stay_rounded,
    ),
    (
      GalaxyThemePreset.emeraldPulse,
      'Emerald Pulse',
      'Fresh green and teal tones for the workspace',
      Icons.eco_rounded,
    ),
    (
      GalaxyThemePreset.roseNebula,
      'Rose Nebula',
      'Rose and lavender accents with a warm dark base',
      Icons.flare_rounded,
    ),
  ];

  static const _backgrounds = [
    Color(0xFF080D17),
    Color(0xFF101116),
    Color(0xFF151020),
    Color(0xFF101A1A),
  ];

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Style Studio',
            style: TextStyle(
              color: palette.textPrimary,
              fontSize: 26,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 7),
          Text(
            'Choose a Galaxy look or tune your own colors. Changes preview live across the workspace.',
            style: TextStyle(color: palette.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 24),
          LayoutBuilder(
            builder: (context, constraints) {
              final compact = constraints.maxWidth < 720;
              final cards = _presets
                  .map((entry) => _presetCard(context, entry, palette))
                  .toList();
              return compact
                  ? Column(
                      children: [
                        for (final card in cards)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 10),
                            child: card,
                          ),
                      ],
                    )
                  : Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (var i = 0; i < cards.length; i++)
                          Expanded(
                            child: Padding(
                              padding: EdgeInsets.only(
                                right: i == cards.length - 1 ? 0 : 12,
                              ),
                              child: cards[i],
                            ),
                          ),
                      ],
                    );
            },
          ),
          const SizedBox(height: 20),
          _customizer(context, palette),
          const SizedBox(height: 16),
          _componentControls(context, palette),
          const SizedBox(height: 20),
          _preview(palette),
        ],
      ),
    );
  }

  Widget _componentControls(BuildContext context, GalaxyPalette palette) {
    const fonts = [
      'Segoe UI', 'Segoe UI Variable', 'Arial', 'Arial Narrow',
      'Calibri', 'Calibri Light', 'Bahnschrift', 'Consolas', 'Cambria',
      'Georgia', 'Tahoma', 'Trebuchet MS', 'Verdana', 'Courier New',
      'Times New Roman', 'Franklin Gothic Medium', 'Microsoft Sans Serif',
      'Candara', 'Constantia', 'Corbel', 'Garamond', 'Impact', 'Lucida Console',
    ];
    const swatches = [
      Color(0xFF22D3EE), Color(0xFF818CF8), Color(0xFF38BDF8),
      Color(0xFF34D399), Color(0xFFFBBF24), Color(0xFFFB7185),
      Color(0xFFC084FC), Color(0xFFF472B6), Color(0xFF2DD4BF),
      Color(0xFF60A5FA), Color(0xFFFB923C), Color(0xFFE2E8F0),
    ];
    Widget colorRow(String label, Color selected, ValueChanged<Color> apply) => Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(label, style: TextStyle(color: palette.textSecondary, fontSize: 12)),
        const SizedBox(height: 7),
        Wrap(spacing: 8, runSpacing: 8, children: [
          for (final color in swatches)
            InkWell(
              onTap: () => apply(color),
              borderRadius: BorderRadius.circular(20),
              child: Container(
                width: 25, height: 25,
                decoration: BoxDecoration(
                  color: color, shape: BoxShape.circle,
                  border: Border.all(
                    color: selected == color ? palette.textPrimary : palette.border,
                    width: selected == color ? 2 : 1,
                  ),
                ),
              ),
            ),
          TextButton.icon(
            onPressed: () => _editHexColor(context, label, selected, apply),
            icon: const Icon(Icons.colorize_rounded, size: 15),
            label: const Text('Custom HEX'),
          ),
        ]),
      ]),
    );

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: palette.border),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text('Component colors & typography', style: TextStyle(
          color: palette.textPrimary, fontSize: 14, fontWeight: FontWeight.w700,
        )),
        Text('Tune the chat and voice gradient independently. Workspace and sidebar follow the selected palette.',
          style: TextStyle(color: palette.textSecondary, fontSize: 11.5)),
        colorRow('Chat message color', controller.customChatBubble, controller.setCustomChatBubble),
        colorRow('Sidebar background', controller.customSidebar, controller.setCustomSidebar),
        colorRow('Voice wave gradient · start', controller.customVoiceStart, controller.setCustomVoiceStart),
        colorRow('Voice wave gradient · end', controller.customVoiceEnd, controller.setCustomVoiceEnd),
        const SizedBox(height: 12),
        Text('Application font', style: TextStyle(color: palette.textSecondary, fontSize: 12)),
        const SizedBox(height: 6),
        DropdownButtonFormField<String>(
          value: controller.fontFamily,
          decoration: const InputDecoration(isDense: true, prefixIcon: Icon(Icons.font_download_rounded)),
          items: [for (final font in fonts) DropdownMenuItem(value: font, child: Text(font, style: TextStyle(fontFamily: font)))],
          onChanged: (font) { if (font != null) controller.setFontFamily(font); },
        ),
      ]),
    );
  }

  Widget _presetCard(
    BuildContext context,
    (GalaxyThemePreset, String, String, IconData) item,
    GalaxyPalette palette,
  ) {
    final selected = controller.preset == item.$1;
    final swatch = switch (item.$1) {
      GalaxyThemePreset.galaxy => const Color(0xFF22D3EE),
      GalaxyThemePreset.iceNeon => const Color(0xFF72E4FF),
      GalaxyThemePreset.solarNeon => const Color(0xFFFFD76A),
      GalaxyThemePreset.midnightViolet => const Color(0xFFC4A1FF),
      GalaxyThemePreset.emeraldPulse => const Color(0xFF58E0A1),
      GalaxyThemePreset.roseNebula => const Color(0xFFFF8FB1),
      GalaxyThemePreset.custom => controller.customAccent,
    };
    return InkWell(
      onTap: () => controller.select(item.$1),
      borderRadius: BorderRadius.circular(15),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        padding: const EdgeInsets.all(15),
        decoration: BoxDecoration(
          color: palette.panel,
          borderRadius: BorderRadius.circular(15),
          border: Border.all(
            color: selected ? palette.accent : palette.border,
            width: selected ? 1.5 : 1,
          ),
          boxShadow: selected
              ? [
                  BoxShadow(
                    color: palette.accent.withValues(alpha: .14),
                    blurRadius: 18,
                  ),
                ]
              : null,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(item.$4, color: swatch, size: 19),
                const Spacer(),
                if (selected)
                  Icon(
                    Icons.check_circle_rounded,
                    color: palette.accent,
                    size: 18,
                  ),
              ],
            ),
            const SizedBox(height: 14),
            Text(
              item.$2,
              style: TextStyle(
                color: palette.textPrimary,
                fontSize: 14,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 5),
            Text(
              item.$3,
              style: TextStyle(color: palette.textSecondary, fontSize: 11.5),
            ),
            const SizedBox(height: 13),
            Row(
              children: [
                for (final color in [
                  palette.background,
                  swatch,
                  palette.accentSecondary,
                ])
                  Container(
                    width: 24,
                    height: 8,
                    margin: const EdgeInsets.only(right: 6),
                    decoration: BoxDecoration(
                      color: color,
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _customizer(BuildContext context, GalaxyPalette palette) {
    final hsv = HSVColor.fromColor(controller.customAccent);
    final secondaryHsv = HSVColor.fromColor(controller.customSecondary);
    final backgroundHsv = HSVColor.fromColor(controller.customBackground);
    return Container(
      padding: const EdgeInsets.all(17),
      decoration: BoxDecoration(
        color: palette.surface,
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: palette.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.tune_rounded, color: palette.accent, size: 18),
              const SizedBox(width: 9),
              Text(
                'Make it yours',
                style: TextStyle(
                  color: palette.textPrimary,
                  fontWeight: FontWeight.w700,
                  fontSize: 14,
                ),
              ),
            ],
          ),
          const SizedBox(height: 15),
          Text(
            'Accent color',
            style: TextStyle(color: palette.textSecondary, fontSize: 12),
          ),
          Row(
            children: [
              Expanded(
                child: Slider(
                  value: hsv.hue,
                  min: 0,
                  max: 360,
                  activeColor: controller.customAccent,
                  onChanged: (hue) => controller.setCustomAccent(
                    HSVColor.fromAHSV(1, hue, .68, 1).toColor(),
                  ),
                ),
              ),
              Container(
                width: 25,
                height: 25,
                decoration: BoxDecoration(
                  color: controller.customAccent,
                  shape: BoxShape.circle,
                  boxShadow: [
                    BoxShadow(
                      color: controller.customAccent.withValues(alpha: .5),
                      blurRadius: 12,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Text(
                '#${controller.customAccent.value.toRadixString(16).substring(2).toUpperCase()}',
                style: TextStyle(
                  color: palette.textSecondary,
                  fontSize: 10,
                  fontFamily: 'monospace',
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'Secondary color',
            style: TextStyle(color: palette.textSecondary, fontSize: 12),
          ),
          Row(
            children: [
              Expanded(
                child: Slider(
                  value: secondaryHsv.hue,
                  min: 0,
                  max: 360,
                  activeColor: controller.customSecondary,
                  onChanged: (hue) => controller.setCustomSecondary(
                    HSVColor.fromAHSV(1, hue, .62, 1).toColor(),
                  ),
                ),
              ),
              Container(
                width: 24,
                height: 24,
                decoration: BoxDecoration(
                  color: controller.customSecondary,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 8),
              Text(
                '#${controller.customSecondary.value.toRadixString(16).substring(2).toUpperCase()}',
                style: TextStyle(
                  color: palette.textSecondary,
                  fontSize: 10,
                  fontFamily: 'monospace',
                ),
              ),
            ],
          ),
          const SizedBox(height: 5),
          Text(
            'Background tint',
            style: TextStyle(color: palette.textSecondary, fontSize: 12),
          ),
          Slider(
            value: backgroundHsv.hue,
            min: 0,
            max: 360,
            activeColor: controller.customBackground,
            onChanged: (hue) => controller.setCustomBackground(
              HSVColor.fromAHSV(
                1,
                hue,
                backgroundHsv.saturation.clamp(.2, .6).toDouble(),
                backgroundHsv.value.clamp(.06, .18).toDouble(),
              ).toColor(),
            ),
          ),
          const SizedBox(height: 4),
          Wrap(
            spacing: 6,
            runSpacing: 4,
            children: [
              TextButton.icon(
                onPressed: () => _editHexColor(
                  context,
                  'Accent color',
                  controller.customAccent,
                  controller.setCustomAccent,
                ),
                icon: const Icon(Icons.colorize_rounded, size: 15),
                label: const Text('Accent HEX'),
              ),
              TextButton.icon(
                onPressed: () => _editHexColor(
                  context,
                  'Secondary color',
                  controller.customSecondary,
                  controller.setCustomSecondary,
                ),
                icon: const Icon(Icons.colorize_rounded, size: 15),
                label: const Text('Secondary HEX'),
              ),
              TextButton.icon(
                onPressed: () => _editHexColor(
                  context,
                  'Background color',
                  controller.customBackground,
                  controller.setCustomBackground,
                ),
                icon: const Icon(Icons.colorize_rounded, size: 15),
                label: const Text('Background HEX'),
              ),
            ],
          ),
          const SizedBox(height: 5),
          Text(
            'Background',
            style: TextStyle(color: palette.textSecondary, fontSize: 12),
          ),
          const SizedBox(height: 9),
          Wrap(
            spacing: 10,
            runSpacing: 8,
            children: [
              for (final color in _backgrounds)
                InkWell(
                  onTap: () => controller.setCustomBackground(color),
                  borderRadius: BorderRadius.circular(20),
                  child: Container(
                    width: 31,
                    height: 31,
                    decoration: BoxDecoration(
                      color: color,
                      shape: BoxShape.circle,
                      border: Border.all(
                        color: controller.customBackground == color
                            ? palette.accent
                            : palette.border,
                        width: controller.customBackground == color ? 2 : 1,
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Future<void> _editHexColor(
    BuildContext context,
    String label,
    Color current,
    ValueChanged<Color> onSelected,
  ) async {
    final textController = TextEditingController(
      text: current.value.toRadixString(16).substring(2).toUpperCase(),
    );
    final color = await showDialog<Color>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text('Set $label'),
        content: TextField(
          controller: textController,
          autofocus: true,
          maxLength: 8,
          decoration: const InputDecoration(
            labelText: 'HEX color',
            hintText: '22D3EE or FF22D3EE',
            prefixText: '#',
          ),
          onSubmitted: (value) {
            final parsed = _parseHexColor(value);
            if (parsed != null) Navigator.of(dialogContext).pop(parsed);
          },
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final parsed = _parseHexColor(textController.text);
              if (parsed != null) Navigator.of(dialogContext).pop(parsed);
            },
            child: const Text('Apply'),
          ),
        ],
      ),
    );
    textController.dispose();
    if (color != null) onSelected(color);
  }

  Color? _parseHexColor(String value) {
    final hex = value.trim().replaceFirst('#', '');
    if (hex.length != 6 && hex.length != 8) return null;
    try {
      return Color(int.parse(hex.length == 6 ? 'FF$hex' : hex, radix: 16));
    } on FormatException {
      return null;
    }
  }

  Widget _preview(GalaxyPalette palette) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(17),
    decoration: BoxDecoration(
      color: palette.background,
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: palette.border),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'LIVE PREVIEW',
          style: TextStyle(
            color: palette.accent,
            fontSize: 10,
            fontWeight: FontWeight.w800,
            letterSpacing: 1.2,
          ),
        ),
        const SizedBox(height: 13),
        Row(
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                color: palette.accent.withValues(alpha: .14),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(
                Icons.auto_awesome_rounded,
                color: palette.accent,
                size: 18,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Galaxy workspace',
                    style: TextStyle(
                      color: palette.textPrimary,
                      fontWeight: FontWeight.w600,
                      fontSize: 13,
                    ),
                  ),
                  Text(
                    'Assistant is ready',
                    style: TextStyle(
                      color: palette.textSecondary,
                      fontSize: 11,
                    ),
                  ),
                ],
              ),
            ),
            FilledButton(
              onPressed: () {},
              style: FilledButton.styleFrom(
                backgroundColor: palette.accent,
                foregroundColor: palette.background,
              ),
              child: const Text('Action'),
            ),
          ],
        ),
        const SizedBox(height: 13),
        ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: LinearProgressIndicator(
            value: .68,
            minHeight: 5,
            backgroundColor: palette.panel,
            color: palette.accent,
          ),
        ),
      ],
    ),
  );
}
