import 'package:flutter/material.dart';

enum GalaxyThemePreset { galaxy, iceNeon, solarNeon, custom }

class GalaxyPalette extends ThemeExtension<GalaxyPalette> {
  final Color background;
  final Color surface;
  final Color panel;
  final Color accent;
  final Color accentSecondary;
  final Color border;
  final Color textPrimary;
  final Color textSecondary;

  const GalaxyPalette({
    required this.background,
    required this.surface,
    required this.panel,
    required this.accent,
    required this.accentSecondary,
    required this.border,
    required this.textPrimary,
    required this.textSecondary,
  });

  @override
  GalaxyPalette copyWith({
    Color? background,
    Color? surface,
    Color? panel,
    Color? accent,
    Color? accentSecondary,
    Color? border,
    Color? textPrimary,
    Color? textSecondary,
  }) => GalaxyPalette(
    background: background ?? this.background,
    surface: surface ?? this.surface,
    panel: panel ?? this.panel,
    accent: accent ?? this.accent,
    accentSecondary: accentSecondary ?? this.accentSecondary,
    border: border ?? this.border,
    textPrimary: textPrimary ?? this.textPrimary,
    textSecondary: textSecondary ?? this.textSecondary,
  );

  @override
  GalaxyPalette lerp(ThemeExtension<GalaxyPalette>? other, double t) {
    if (other is! GalaxyPalette) return this;
    return GalaxyPalette(
      background: Color.lerp(background, other.background, t)!,
      surface: Color.lerp(surface, other.surface, t)!,
      panel: Color.lerp(panel, other.panel, t)!,
      accent: Color.lerp(accent, other.accent, t)!,
      accentSecondary: Color.lerp(accentSecondary, other.accentSecondary, t)!,
      border: Color.lerp(border, other.border, t)!,
      textPrimary: Color.lerp(textPrimary, other.textPrimary, t)!,
      textSecondary: Color.lerp(textSecondary, other.textSecondary, t)!,
    );
  }
}

class GalaxyThemeController extends ChangeNotifier {
  GalaxyThemePreset _preset = GalaxyThemePreset.galaxy;
  Color _customAccent = const Color(0xFF43D9FF);
  Color _customBackground = const Color(0xFF080D17);

  GalaxyThemePreset get preset => _preset;
  Color get customAccent => _customAccent;
  Color get customBackground => _customBackground;

  GalaxyPalette get palette {
    switch (_preset) {
      case GalaxyThemePreset.galaxy:
        return _palette(
          background: const Color(0xFF07090E),
          surface: const Color(0xFF090E18),
          panel: const Color(0xFF101827),
          accent: const Color(0xFF22D3EE),
          secondary: const Color(0xFF818CF8),
          border: const Color(0xFF233047),
        );
      case GalaxyThemePreset.iceNeon:
        return _palette(
          background: const Color(0xFF07111D),
          surface: const Color(0xFF0A1726),
          panel: const Color(0xFF102237),
          accent: const Color(0xFF72E4FF),
          secondary: const Color(0xFF4AA8FF),
          border: const Color(0xFF23435C),
        );
      case GalaxyThemePreset.solarNeon:
        return _palette(
          background: const Color(0xFF151108),
          surface: const Color(0xFF1B160B),
          panel: const Color(0xFF29200D),
          accent: const Color(0xFFFFD76A),
          secondary: const Color(0xFFFFA94D),
          border: const Color(0xFF51401D),
        );
      case GalaxyThemePreset.custom:
        return _palette(
          background: _customBackground,
          surface: Color.lerp(_customBackground, Colors.black, .08)!,
          panel: Color.lerp(_customBackground, Colors.white, .07)!,
          accent: _customAccent,
          secondary: HSVColor.fromColor(_customAccent)
              .withHue((HSVColor.fromColor(_customAccent).hue + 42) % 360)
              .toColor(),
          border: Color.lerp(_customAccent, _customBackground, .68)!,
        );
    }
  }

  GalaxyPalette _palette({
    required Color background,
    required Color surface,
    required Color panel,
    required Color accent,
    required Color secondary,
    required Color border,
  }) => GalaxyPalette(
    background: background,
    surface: surface,
    panel: panel,
    accent: accent,
    accentSecondary: secondary,
    border: border,
    textPrimary: const Color(0xFFF1F5F9),
    textSecondary: const Color(0xFF9AAAC0),
  );

  void select(GalaxyThemePreset preset) {
    _preset = preset;
    notifyListeners();
  }

  void setCustomAccent(Color color) {
    _customAccent = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }

  void setCustomBackground(Color color) {
    _customBackground = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }
}

ThemeData galaxyThemeData(GalaxyPalette palette) => ThemeData(
  brightness: Brightness.dark,
  scaffoldBackgroundColor: palette.background,
  colorScheme: ColorScheme.dark(
    primary: palette.accent,
    secondary: palette.accentSecondary,
    surface: palette.panel,
    error: const Color(0xFFF43F5E),
  ),
  extensions: [palette],
  useMaterial3: true,
);
