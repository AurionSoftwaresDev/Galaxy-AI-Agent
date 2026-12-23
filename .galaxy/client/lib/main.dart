import 'package:flutter/material.dart';

import 'api/backend_client.dart';
import 'api/local_api_token.dart';
import 'features/voice/services/voice_service.dart';
import 'models/assistant_state.dart';
import 'screens/main_screen.dart';
import 'state/assistant_controller.dart';
import 'theme/galaxy_theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const GalaxyAiApp());
}

/// Root desktop application widget for Galaxy AI Agent.
class GalaxyAiApp extends StatefulWidget {
  const GalaxyAiApp({super.key});

  @override
  State<GalaxyAiApp> createState() => _GalaxyAiAppState();
}

class _GalaxyAiAppState extends State<GalaxyAiApp> {
  late final AssistantController _assistantController;
  late final GalaxyThemeController _themeController;

  @override
  void initState() {
    super.initState();
    _themeController = GalaxyThemeController();
    final backendClient = HttpWebSocketBackendClient(
      config: BackendConfig(
        baseUrl: BackendConfig.defaultBaseUrl,
        localApiToken: LocalApiToken.loadOrCreate(),
      ),
    );
    final voiceService = VoiceService();

    _assistantController = AssistantController(
      backendClient: backendClient,
      voiceService: voiceService,
    );

    // Immediately initialize default voice mode and connect to backend on launch.
    _assistantController.initializeDefaultVoiceMode();
  }

  @override
  void dispose() {
    _assistantController.dispose();
    _themeController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _themeController,
      builder: (context, _) => MaterialApp(
        title: 'Galaxy AI',
        debugShowCheckedModeBanner: false,
        theme: galaxyThemeData(
          _themeController.palette,
          fontFamily: _themeController.fontFamily,
        ),
        darkTheme: galaxyThemeData(
          _themeController.palette,
          fontFamily: _themeController.fontFamily,
        ),
        themeMode: ThemeMode.dark,
        home: MainScreen(
          controller: _assistantController,
          themeController: _themeController,
        ),
      ),
    );
  }
}
