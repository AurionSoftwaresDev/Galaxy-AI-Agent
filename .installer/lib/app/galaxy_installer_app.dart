import 'package:flutter/material.dart';

import '../features/installer/presentation/installer_entry_shell.dart';

class GalaxyInstallerApp extends StatelessWidget {
  const GalaxyInstallerApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Galaxy AI Installer',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      brightness: Brightness.dark,
      scaffoldBackgroundColor: const Color(0xFF080B12),
      colorScheme: const ColorScheme.dark(
        primary: Color(0xFF49D8F2),
        secondary: Color(0xFF9B8BFF),
        surface: Color(0xFF111824),
        error: Color(0xFFFF7187),
      ),
      useMaterial3: true,
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: const Color(0xFF0B111B),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: Color(0xFF29364A)),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: Color(0xFF29364A)),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: Color(0xFF49D8F2), width: 1.4),
        ),
      ),
    ),
    home: const InstallerEntryShell(),
  );
}
