import 'dart:async';

import '../features/chat/models/generated_image.dart';
import '../models/assistant_state.dart';

export 'http_websocket_backend_client.dart';

/// Contract for communicating with the Galaxy AI server (`server.py`).
abstract class BackendClient {
  BackendConfig get config;
  Stream<ConnectionStatus> get connectionStatusStream;
  Stream<BackendEvent> get eventStream;
  Stream<AssistantError> get errorStream;

  /// Connects to `GET /health` and opens `WS /ws/assistant`.
  Future<void> connect();

  /// Disconnects the active WebSocket session.
  Future<void> disconnect();

  /// Updates the backend base URL and reconnects.
  Future<void> updateConfig(BackendConfig newConfig);

  /// Sends a user prompt over `WS /ws/assistant` (`{"content": prompt}`),
  /// or falls back to `POST /agent/generate` (`{"prompt": prompt}`).
  Future<void> sendPrompt(String prompt, {int? chatId});
  Future<void> interruptGeneration();

  /// Calls `WS /ws/assistant` Sends an approval decision for a pending protected tool request.
  Future<void> answerPermission(String requestId, bool approved);

  /// Calls `GET /settings/avaliable-providers`.
  Future<List<String>> fetchAvailableProviders();

  /// Calls `GET /settings/avaliable-models`.
  Future<List<String>> fetchAvailableModels();
  Future<Map<String, List<String>>> fetchAvailableModelsByProvider();
  Future<Map<String, dynamic>?> discoverProviderModels();
  Future<Map<String, dynamic>?> startOllamaModelPull(String model);
  Future<Map<String, dynamic>?> getOllamaModelPull(String jobId);

  /// Calls `PATCH /settings/change-agent-provider` with `{"provider": providerName}`.
  Future<bool> changeAgentProvider(String providerName, {String? modelName});

  /// Calls `PATCH /settings/change-agent-temperature` with `{"temperature": temperature}`.
  Future<bool> changeAgentTemperature(double temperature);

  /// Starts the local packaged/source server in the background and waits for health.
  Future<bool> startDesktopServer();

  /// Calls `POST /server/desktop/disconnect` to kill/terminate the backend server process.
  Future<bool> disconnectDesktopServer();

  /// Calls `GET /chats/load-all` -> returns list of all chat sessions.
  Future<List<Map<String, dynamic>>> fetchAllChats();

  /// Calls `GET /generated-images` and returns saved image metadata.
  Future<List<GeneratedImage>> fetchGeneratedImages();

  Future<Map<String, dynamic>?> fetchSystemUsage();
  Future<Map<String, dynamic>?> fetchSystemLogs({String source = 'agent'});
  Future<Map<String, dynamic>?> fetchEnvironmentStatus();
  Future<Map<String, dynamic>?> fetchToolCatalog();
  Future<bool> updateEnvironmentValue(String name, String value);
  Future<String?> revealEnvironmentValue(String name);
  Future<bool> removeEnvironmentValue(String name);
  Future<bool> migrateLegacyCredentials();
  Future<Map<String, dynamic>?> fetchWeather(String location);
  Future<Map<String, dynamic>?> fetchWeatherLocation();
  Future<bool> saveWeatherLocation(Map<String, dynamic> location);
  Future<Map<String, dynamic>?> transcribeSpeechAudio(
    List<int> wavBytes, {
    required String language,
  });
  Future<Map<String, dynamic>?> fetchSpeechPreferences();
  Future<Map<String, dynamic>?> updateSpeechPreferences(String language);
  Future<Map<String, dynamic>?> speakSpeechResponse(String text);
  Future<Map<String, dynamic>?> fetchSpeechPlaybackActivity();
  Future<bool> stopSpeechResponse();
  Future<Map<String, dynamic>?> fetchTtsStatus();
  Future<Map<String, dynamic>?> updateTtsSettings(
    Map<String, dynamic> settings,
  );
  Future<bool> updateTtsCredential(String apiKey);

  /// Calls `POST /chats/create` with `{"title": title}` -> returns created chat details.
  Future<Map<String, dynamic>?> createChat(String title);

  /// Calls `POST /chats/load-chat` with `{"chatId": chatId, "title": title}` -> returns chat details and messages.
  Future<Map<String, dynamic>?> loadChat(int chatId, String title);

  /// Calls `POST /chats/save-message` with `{"chatId": chatId, "role": role, "content": content}`.
  Future<bool> saveChatMessage(int chatId, String role, String content);

  /// Calls `PATCH /chats/update-title` with `{"chatId": chatId, "title": title}`.
  Future<bool> updateChatTitle(int chatId, String title);

  /// Calls `POST /chats/delete` with `{"chatId": chatId, "title": title}`.
  Future<bool> deleteChat(int chatId, String title);

  void dispose();
}
