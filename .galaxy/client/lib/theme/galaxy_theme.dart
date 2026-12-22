import 'package:flutter/material.dart';

enum GalaxyThemePreset {
  galaxy,
  iceNeon,
  solarNeon,
  midnightViolet,
  emeraldPulse,
  roseNebula,
  custom,
}

class GalaxyPalette extends ThemeExtension<GalaxyPalette> {
  final Color background;
  final Color surface;
  final Color panel;
  final Color accent;
  final Color accentSecondary;
  final Color chatUserBubble;
  final Color sidebarBackground;
  final Color voiceWaveStart;
  final Color voiceWaveEnd;
  final Color border;
  final Color textPrimary;
  final Color textSecondary;

  const GalaxyPalette({
    required this.background,
    required this.surface,
    required this.panel,
    required this.accent,
    required this.accentSecondary,
    required this.chatUserBubble,
    required this.sidebarBackground,
    required this.voiceWaveStart,
    required this.voiceWaveEnd,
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
    Color? chatUserBubble,
    Color? sidebarBackground,
    Color? voiceWaveStart,
    Color? voiceWaveEnd,
    Color? border,
    Color? textPrimary,
    Color? textSecondary,
  }) => GalaxyPalette(
    background: background ?? this.background,
    surface: surface ?? this.surface,
    panel: panel ?? this.panel,
    accent: accent ?? this.accent,
    accentSecondary: accentSecondary ?? this.accentSecondary,
    chatUserBubble: chatUserBubble ?? this.chatUserBubble,
    sidebarBackground: sidebarBackground ?? this.sidebarBackground,
    voiceWaveStart: voiceWaveStart ?? this.voiceWaveStart,
    voiceWaveEnd: voiceWaveEnd ?? this.voiceWaveEnd,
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
      chatUserBubble: Color.lerp(chatUserBubble, other.chatUserBubble, t)!,
      sidebarBackground: Color.lerp(sidebarBackground, other.sidebarBackground, t)!,
      voiceWaveStart: Color.lerp(voiceWaveStart, other.voiceWaveStart, t)!,
      voiceWaveEnd: Color.lerp(voiceWaveEnd, other.voiceWaveEnd, t)!,
      border: Color.lerp(border, other.border, t)!,
      textPrimary: Color.lerp(textPrimary, other.textPrimary, t)!,
      textSecondary: Color.lerp(textSecondary, other.textSecondary, t)!,
    );
  }
}

class GalaxyThemeController extends ChangeNotifier {
  GalaxyThemePreset _preset = GalaxyThemePreset.galaxy;
  Color _customAccent = const Color(0xFF43D9FF);
  Color _customSecondary = const Color(0xFF818CF8);
  Color _customBackground = const Color(0xFF080D17);
  Color _customChatBubble = const Color(0xFF0E7490);
  Color? _customSidebar;
  Color _customVoiceStart = const Color(0xFF22D3EE);
  Color _customVoiceEnd = const Color(0xFF818CF8);
  String _fontFamily = 'Segoe UI';

  GalaxyThemePreset get preset => _preset;
  Color get customAccent => _customAccent;
  Color get customSecondary => _customSecondary;
  Color get customBackground => _customBackground;
  Color get customChatBubble => _customChatBubble;
  Color get customSidebar => _customSidebar ?? const Color(0xFF090E18);
  Color get customVoiceStart => _customVoiceStart;
  Color get customVoiceEnd => _customVoiceEnd;
  String get fontFamily => _fontFamily;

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
      case GalaxyThemePreset.midnightViolet:
        return _palette(
          background: const Color(0xFF100B1C),
          surface: const Color(0xFF171127),
          panel: const Color(0xFF21183A),
          accent: const Color(0xFFC4A1FF),
          secondary: const Color(0xFF7C6BFF),
          border: const Color(0xFF3B2D5E),
        );
      case GalaxyThemePreset.emeraldPulse:
        return _palette(
          background: const Color(0xFF07140F),
          surface: const Color(0xFF0A1B14),
          panel: const Color(0xFF10271C),
          accent: const Color(0xFF58E0A1),
          secondary: const Color(0xFF54C8C0),
          border: const Color(0xFF244A38),
        );
      case GalaxyThemePreset.roseNebula:
        return _palette(
          background: const Color(0xFF170B13),
          surface: const Color(0xFF21101B),
          panel: const Color(0xFF301724),
          accent: const Color(0xFFFF8FB1),
          secondary: const Color(0xFFC89BFF),
          border: const Color(0xFF573047),
        );
      case GalaxyThemePreset.custom:
        return _palette(
          background: _customBackground,
          surface: Color.lerp(_customBackground, Colors.black, .08)!,
          panel: Color.lerp(_customBackground, Colors.white, .07)!,
          accent: _customAccent,
          secondary: _customSecondary,
          border: Color.lerp(_customAccent, _customBackground, .68)!,
          chatBubble: _customChatBubble,
          sidebar: _customSidebar ?? Color.lerp(_customBackground, Colors.black, .08)!,
          voiceStart: _customVoiceStart,
          voiceEnd: _customVoiceEnd,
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
    Color? chatBubble,
    Color? sidebar,
    Color? voiceStart,
    Color? voiceEnd,
  }) => GalaxyPalette(
    background: background,
    surface: surface,
    panel: panel,
    accent: accent,
    accentSecondary: secondary,
    chatUserBubble: chatBubble ?? Color.lerp(accent, secondary, .28)!,
    sidebarBackground: sidebar ?? surface,
    voiceWaveStart: voiceStart ?? accent,
    voiceWaveEnd: voiceEnd ?? secondary,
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

  void setCustomSecondary(Color color) {
    _customSecondary = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }

  void setCustomBackground(Color color) {
    _customBackground = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }

  void setCustomChatBubble(Color color) {
    _customChatBubble = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }

  void setCustomSidebar(Color color) {
    _customSidebar = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }

  void setCustomVoiceStart(Color color) {
    _customVoiceStart = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }

  void setCustomVoiceEnd(Color color) {
    _customVoiceEnd = color;
    _preset = GalaxyThemePreset.custom;
    notifyListeners();
  }

  void setFontFamily(String family) {
    _fontFamily = family;
    notifyListeners();
  }
}

ThemeData galaxyThemeData(GalaxyPalette palette, {String fontFamily = 'Segoe UI'}) => ThemeData(
  brightness: Brightness.dark,
  fontFamily: fontFamily,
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
