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
          const SizedBox(height: 20),
          _preview(palette),
        ],
      ),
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
