import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:web_socket_channel/io.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'credential_transport.dart';
import '../features/chat/models/generated_image.dart';
import '../models/assistant_state.dart';
import 'local_server_launcher.dart';
import 'backend_client.dart';

part 'http_websocket_backend_client/chat_api.dart';
part 'http_websocket_backend_client/settings_api.dart';

String _canonicalProviderName(String name) => switch (name.trim()) {
  'ChatGoogleGenerativeAI' => 'Gemini',
  'ChatOllama' => 'Ollama',
  'ChatMistralAI' => 'Mistral',
  'ChatOpenAI' => 'OpenAI',
  'GroqChatOpenAI' => 'Groq',
  'DeepSeekChatOpenAI' => 'DeepSeek',
  _ => name.trim(),
};

String _normalizedResponseKey(Object? key) =>
    key.toString().toLowerCase().replaceAll(RegExp(r'[^a-z0-9]'), '');

/// Production HTTP + WebSocket implementation wired to the exact routes in `backend/`:
/// - `GET /health`
/// - `WS /ws/assistant`
/// - `POST /agent/generate`
/// - `GET /settings/avaliable-providers`
/// - `GET /settings/avaliable-models`
/// - `PATCH /settings/change-agent-provider`
/// - `PATCH /settings/change-agent-temperature`
/// - `POST /server/desktop/disconnect`
//...
class HttpWebSocketBackendClient
    with ChatApiMethods, SettingsApiMethods
    implements BackendClient {
  BackendConfig _config;

  final http.Client _httpClient;

  WebSocketChannel? _wsChannel;
  StreamSubscription<dynamic>? _wsSubscription;

  final StreamController<ConnectionStatus> _connectionController =
      StreamController<ConnectionStatus>.broadcast();

  final StreamController<BackendEvent> _eventController =
      StreamController<BackendEvent>.broadcast();

  final StreamController<AssistantError> _errorController =
      StreamController<AssistantError>.broadcast();

  bool _isDisposed = false;
  bool _isWebSocketReady = false;

  HttpWebSocketBackendClient({
    BackendConfig config = const BackendConfig(),
    http.Client? httpClient,
  }) : _config = config,
       _httpClient = _LocalTokenHttpClient(
         httpClient ?? http.Client(),
         config.localApiToken,
       );

  @override
  BackendConfig get config => _config;

  @override
  Stream<ConnectionStatus> get connectionStatusStream =>
      _connectionController.stream;

  @override
  Stream<BackendEvent> get eventStream => _eventController.stream;

  @override
  Stream<AssistantError> get errorStream => _errorController.stream;

  @override
  Future<void> connect() async {
    if (_isDisposed) return;
    await _closeWebSocket();
    _emitConnectionStatus(ConnectionStatus.connecting);

    try {
      // 1. Verify Galaxy server health via `GET /health`
      final response = await _httpClient
          .get(_config.healthUri)
          .timeout(_config.connectionTimeout);

      if (response.statusCode != 200) {
        _emitConnectionStatus(ConnectionStatus.offline);
        _emitError(
          const AssistantError(
            type: AssistantErrorType.backendUnavailable,
            userMessage: 'Galaxy AI server health check failed.',
          ),
        );
        return;
      }

      // 2. Open real-time streaming WebSocket at `WS /ws/assistant`
      _wsChannel = IOWebSocketChannel.connect(
        _config.assistantWebSocketUri,
        headers: {'Authorization': 'Bearer ${_config.localApiToken}'},
      );
      await _wsChannel!.ready.timeout(_config.connectionTimeout);
      _isWebSocketReady = true;

      _wsSubscription = _wsChannel!.stream.listen(
        _handleWebSocketMessage,
        onError: (_) {
          _isWebSocketReady = false;
          _emitConnectionStatus(ConnectionStatus.offline);
          _emitError(
            const AssistantError(
              type: AssistantErrorType.connectionLost,
              userMessage: 'WebSocket connection to Galaxy AI was lost.',
            ),
          );
        },
        onDone: () {
          _isWebSocketReady = false;
          _emitConnectionStatus(ConnectionStatus.offline);
        },
        cancelOnError: false,
      );

      _emitConnectionStatus(ConnectionStatus.connected);
      _emitEvent(
        const BackendEvent(
          type: BackendEventType.stateChange,
          assistantState: AssistantState.listening,
        ),
      );
    } on TimeoutException {
      _isWebSocketReady = false;
      _emitConnectionStatus(ConnectionStatus.offline);
      _emitError(
        const AssistantError(
          type: AssistantErrorType.timeout,
          userMessage: 'Connection to Galaxy AI server (port 8000) timed out.',
        ),
      );
    } catch (_) {
      _isWebSocketReady = false;
      _emitConnectionStatus(ConnectionStatus.offline);
      _emitError(
        AssistantError(
          type: AssistantErrorType.backendUnavailable,
          userMessage:
              'Unable to reach Galaxy AI server at ${_config.baseUrl}.',
        ),
      );
    }
  }

  @override
  Future<void> disconnect() async {
    await _closeWebSocket();
    _emitConnectionStatus(ConnectionStatus.offline);
  }

  @override
  Future<void> updateConfig(BackendConfig newConfig) async {
    _config = newConfig;
    await connect();
  }

  @override
  Future<void> sendPrompt(String prompt, {int? chatId}) async {
    if (_isDisposed) return;
    final trimmed = prompt.trim();
    if (trimmed.isEmpty) return;

    // Primary path: stream via `WS /ws/assistant` (`agentWebSocketController.py`)
    if (_wsChannel != null && _isWebSocketReady) {
      try {
        final payload = jsonEncode({'content': trimmed, 'chat_id': chatId});
        _wsChannel!.sink.add(payload);
        return;
      } catch (_) {
        _isWebSocketReady = false;
      }
    }

    // Fallback path: HTTP `POST /agent/generate` (`agentResponse.py`)
    await _sendPromptViaHttpRest(trimmed, chatId: chatId);
  }

  @override
  Future<void> interruptGeneration() async {
    if (_isDisposed || _wsChannel == null || !_isWebSocketReady) return;
    _wsChannel!.sink.add(jsonEncode({'type': 'interrupt'}));
  }

  @override
  Future<void> answerPermission(String requestId, bool approved) async {
    if (_isDisposed || _wsChannel == null || !_isWebSocketReady) return;
    _wsChannel!.sink.add(
      jsonEncode({
        'type': 'permission_response',
        'payload': {'request_id': requestId, 'approved': approved},
      }),
    );
  }

  Future<void> _sendPromptViaHttpRest(String prompt, {int? chatId}) async {
    _emitEvent(
      const BackendEvent(
        type: BackendEventType.stateChange,
        assistantState: AssistantState.thinking,
      ),
    );

    try {
      final response = await _httpClient
          .post(
            _config.generateUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'prompt': prompt, 'chat_id': chatId}),
          )
          .timeout(_config.requestTimeout);

      final decoded = jsonDecode(response.body);
      if (response.statusCode == 201 || response.statusCode == 200) {
        final text = (decoded is Map<String, dynamic>)
            ? (decoded['response'] as String? ?? '')
            : '';

        if (text.isNotEmpty) {
          _emitEvent(
            BackendEvent(
              type: BackendEventType.textDelta,
              assistantState: AssistantState.speaking,
              textDelta: text,
            ),
          );
        }

        // REST fallback returns image IDs separately so they are not read aloud as text.
        final imageIds =
            (decoded is Map<String, dynamic> && decoded['images'] is List)
            ? (decoded['images'] as List).whereType<String>()
            : const <String>[];
        for (final imageId in imageIds) {
          if (RegExp(r'^[0-9a-f]{32}$').hasMatch(imageId)) {
            _emitEvent(
              BackendEvent(
                type: BackendEventType.imageResult,
                generatedImageId: imageId,
              ),
            );
          }
        }

        _emitEvent(
          const BackendEvent(type: BackendEventType.done, isCompleted: true),
        );
      } else {
        final errorMsg = (decoded is Map<String, dynamic>)
            ? (decoded['Error'] as String? ?? 'Failed to generate response.')
            : 'Failed to generate response.';
        _emitError(
          AssistantError(
            type: AssistantErrorType.requestFailure,
            userMessage: errorMsg,
          ),
        );
      }
    } on TimeoutException {
      _emitError(
        const AssistantError(
          type: AssistantErrorType.timeout,
          userMessage: 'Agent generation request timed out.',
        ),
      );
    } catch (_) {
      _emitError(
        const AssistantError(
          type: AssistantErrorType.requestFailure,
          userMessage: 'Failed to communicate with /agent/generate.',
        ),
      );
    }
  }

  @override
  Future<List<String>> fetchAvailableProviders() async {
    if (_isDisposed) return const [];
    try {
      final response = await _httpClient
          .get(_config.availableProvidersUri)
          .timeout(_config.connectionTimeout);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body);
        if (decoded is Map) {
          Object? list;
          for (final entry in decoded.entries) {
            if (_normalizedResponseKey(entry.key) == 'availableproviders' ||
                _normalizedResponseKey(entry.key) == 'avaliableproviders' ||
                _normalizedResponseKey(entry.key) == 'providers') {
              list = entry.value;
              break;
            }
          }
          if (list is Iterable) {
            final providers = <String>{};
            for (final item in list) {
              if (item is String && item.trim().isNotEmpty) {
                providers.add(_canonicalProviderName(item));
              }
            }
            return providers.toList();
          }
          // Some backend builds expose providers as a map keyed by name.
          if (list is Map) {
            final providers = <String>{};
            for (final key in list.keys) {
              final name = _canonicalProviderName(key.toString());
              if (name.isNotEmpty) providers.add(name);
            }
            return providers.toList();
          }
        }
      }
    } catch (_) {
      // Return empty list cleanly on error
    }
    return const [];
  }

  @override
  Future<List<String>> fetchAvailableModels() async {
    if (_isDisposed) return const [];
    try {
      final response = await _httpClient
          .get(_config.availableModelsUri)
          .timeout(_config.connectionTimeout);

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body);
        if (decoded is Map<String, dynamic>) {
          final list = decoded['Avaliable Models'];
          if (list is List) {
            return list.whereType<String>().toList();
          }
        }
      }
    } catch (_) {
      // Return empty list cleanly on error
    }
    return const [];
  }

  @override
  Future<Map<String, List<String>>> fetchAvailableModelsByProvider() async {
    if (_isDisposed) return const {};
    try {
      final response = await _httpClient
          .get(_config.availableModelsUri)
          .timeout(_config.connectionTimeout);
      if (response.statusCode != 200) return const {};
      final decoded = jsonDecode(response.body);
      Object? grouped;
      if (decoded is Map) {
        for (final entry in decoded.entries) {
          if (_normalizedResponseKey(entry.key) == 'modelsbyprovider') {
            grouped = entry.value;
            break;
          }
        }
      }
      if (grouped is! Map) return const {};
      final result = <String, List<String>>{};
      for (final entry in grouped.entries) {
        if (entry.value is! Iterable) continue;
        final provider = _canonicalProviderName(entry.key.toString());
        final names = (entry.value as Iterable)
            .whereType<String>()
            .map((model) => model.trim())
            .where((model) => model.isNotEmpty)
            .toSet()
            .toList();
        if (provider.isNotEmpty) result[provider] = names;
      }
      return result;
    } catch (_) {
      return const {};
    }
  }

  @override
  Future<Map<String, dynamic>?> discoverProviderModels() async {
    if (_isDisposed) return null;
    try {
      final response = await _httpClient
          .get(_config.discoverModelsUri)
          .timeout(_config.requestTimeout);
      if (response.statusCode != 200) return null;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> ? decoded : null;
    } catch (_) {
      return null;
    }
  }

  @override
  Future<bool> startDesktopServer() async {
    if (_isDisposed) return false;
    final uri = Uri.tryParse(_config.baseUrl);
    if (uri == null || !{'localhost', '127.0.0.1', '::1'}.contains(uri.host)) {
      return false;
    }

    Future<bool> isHealthy() async {
      try {
        final response = await _httpClient
            .get(_config.healthUri)
            .timeout(const Duration(milliseconds: 900));
        return response.statusCode == 200;
      } catch (_) {
        return false;
      }
    }

    if (await isHealthy()) return true;
    if (!await LocalServerLauncher.start(_config.baseUrl)) return false;

    // The source server imports the full FastAPI/LangChain tool registry on
    // startup; first launch can take substantially longer than a normal health
    // request, especially on Windows or a cold disk cache.
    for (var attempt = 0; attempt < 360; attempt++) {
      if (await isHealthy()) return true;
      await Future<void>.delayed(const Duration(milliseconds: 250));
    }
    return false;
  }

  @override
  Future<bool> disconnectDesktopServer() async {
    if (_isDisposed) return false;
    bool contactedServer = false;
    try {
      final response = await _httpClient
          .post(
            _config.disconnectServerUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'action': 'disconnect'}),
          )
          .timeout(const Duration(seconds: 4));

      if (response.statusCode >= 200 && response.statusCode < 300) {
        contactedServer = true;
      }
    } catch (_) {
      try {
        final getResp = await _httpClient
            .get(_config.disconnectServerUri)
            .timeout(const Duration(seconds: 3));
        if (getResp.statusCode >= 200 && getResp.statusCode < 300) {
          contactedServer = true;
        }
      } catch (_) {
        // Server process may terminate immediately
      }
    } finally {
      await _closeWebSocket();
      _emitConnectionStatus(ConnectionStatus.offline);
    }
    return contactedServer;
  }

  Future<Map<String, dynamic>?> _getDashboardJson(Uri uri) async {
    if (_isDisposed) return null;
    try {
      final response = await _httpClient
          .get(uri)
          .timeout(_config.requestTimeout);
      if (response.statusCode != 200) return null;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> ? decoded : null;
    } catch (_) {
      return null;
    }
  }

  @override
  Future<Map<String, dynamic>?> fetchSystemUsage() =>
      _getDashboardJson(_config.systemUsageUri);

  @override
  Future<Map<String, dynamic>?> fetchSystemLogs({String source = 'agent'}) =>
      _getDashboardJson(
        _config.systemLogsUri.replace(queryParameters: {'source': source}),
      );

  @override
  Future<Map<String, dynamic>?> fetchEnvironmentStatus() =>
      _getDashboardJson(_config.systemEnvironmentUri);

  @override
  Future<Map<String, dynamic>?> fetchToolCatalog() =>
      _getDashboardJson(_config.systemToolsUri);

  @override
  Future<Map<String, dynamic>?> fetchWeather(String location) =>
      _getDashboardJson(_config.systemWeatherUri(location));

  @override
  Future<Map<String, dynamic>?> fetchWeatherLocation() =>
      _getDashboardJson(_config.systemWeatherLocationUri);

  @override
  Future<bool> saveWeatherLocation(Map<String, dynamic> location) async {
    if (_isDisposed) return false;
    try {
      final response = await _httpClient
          .put(
            _config.systemWeatherLocationUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode(location),
          )
          .timeout(_config.requestTimeout);
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  @override
  Future<bool> updateEnvironmentValue(String name, String value) async {
    if (_isDisposed) return false;
    try {
      final encrypted = await CredentialTransport.encrypt(
        _config.localApiToken,
        {'name': name, 'value': value},
      );
      final response = await _httpClient
          .put(
            _config.systemEnvironmentUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'name': name, ...encrypted}),
          )
          .timeout(_config.requestTimeout);
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  @override
  Future<String?> revealEnvironmentValue(String name) async {
    if (_isDisposed) return null;
    try {
      final response = await _httpClient
          .post(
            _config.systemEnvironmentRevealUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'name': name}),
          )
          .timeout(_config.requestTimeout);
      if (response.statusCode != 200) return null;
      final envelope = jsonDecode(response.body) as Map<String, dynamic>;
      final decoded = await CredentialTransport.decryptResponse(
        _config.localApiToken,
        envelope,
      );
      return decoded['value'] as String?;
    } catch (_) {
      return null;
    }
  }

  @override
  Future<bool> removeEnvironmentValue(String name) async {
    if (_isDisposed) return false;
    try {
      final response = await _httpClient
          .post(
            _config.systemEnvironmentRemoveUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'name': name}),
          )
          .timeout(_config.requestTimeout);
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  @override
  Future<bool> migrateLegacyCredentials() async {
    if (_isDisposed) return false;
    try {
      final response = await _httpClient
          .post(
            _config.systemEnvironmentMigrateUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'confirmed': true}),
          )
          .timeout(_config.requestTimeout);
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  @override
  Future<Map<String, dynamic>?> transcribeSpeechAudio(
    List<int> wavBytes, {
    required String language,
  }) async {
    if (_isDisposed || wavBytes.isEmpty) return null;
    try {
      final response = await _httpClient
          .post(
            _config.systemSpeechTranscribeUri.replace(
              queryParameters: {'language': language},
            ),
            headers: const {'Content-Type': 'audio/wav'},
            body: wavBytes,
          )
          .timeout(const Duration(seconds: 150));
      final decoded = jsonDecode(response.body);
      if (response.statusCode == 200 && decoded is Map<String, dynamic>) {
        return decoded;
      }
      final detail = decoded is Map<String, dynamic>
          ? decoded['detail']?.toString()
          : null;
      _emitSpeechRequestError(detail ?? 'Speech transcription failed.');
    } catch (_) {
      _emitSpeechRequestError('Could not connect to local speech recognition.');
    }
    return null;
  }

  @override
  Future<Map<String, dynamic>?> fetchSpeechPreferences() =>
      _getDashboardJson(_config.systemSpeechPreferencesUri);

  @override
  Future<Map<String, dynamic>?> updateSpeechPreferences(String language) async {
    if (_isDisposed) return null;
    try {
      final response = await _httpClient
          .put(
            _config.systemSpeechPreferencesUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'language': language}),
          )
          .timeout(_config.requestTimeout);
      final decoded = jsonDecode(response.body);
      if (response.statusCode == 200 && decoded is Map<String, dynamic>) {
        return decoded;
      }
      final detail = decoded is Map<String, dynamic>
          ? decoded['detail']?.toString()
          : null;
      _emitSpeechRequestError(detail ?? 'Could not save the speech language.');
    } catch (_) {
      _emitSpeechRequestError('Could not connect to speech language settings.');
    }
    return null;
  }

  @override
  Future<Map<String, dynamic>?> speakSpeechResponse(String text) async {
    if (_isDisposed || text.trim().isEmpty) return null;
    try {
      final response = await _httpClient
          .post(
            _config.systemSpeechSpeakUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({'text': text}),
          )
          .timeout(const Duration(minutes: 3));
      final decoded = jsonDecode(response.body);
      if (response.statusCode == 200 && decoded is Map<String, dynamic>) {
        return decoded;
      }
      final detail = decoded is Map<String, dynamic>
          ? decoded['detail']?.toString()
          : null;
      _emitSpeechRequestError(detail ?? 'Speech playback failed.');
    } catch (_) {
      _emitSpeechRequestError('Could not play the spoken agent response.');
    }
    return null;
  }

  @override
  Future<Map<String, dynamic>?> fetchSpeechPlaybackActivity() async {
    if (_isDisposed) return null;
    try {
      final response = await _httpClient
          .get(_config.systemSpeechActivityUri)
          .timeout(const Duration(milliseconds: 700));
      if (response.statusCode != 200) return null;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> ? decoded : null;
    } catch (_) {
      return null;
    }
  }

  @override
  Future<bool> stopSpeechResponse() async {
    if (_isDisposed) return false;
    try {
      final response = await _httpClient
          .post(_config.systemSpeechStopUri)
          .timeout(_config.requestTimeout);
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  @override
  Future<Map<String, dynamic>?> fetchTtsStatus() =>
      _getDashboardJson(_config.systemTtsUri);

  @override
  Future<Map<String, dynamic>?> updateTtsSettings(
    Map<String, dynamic> settings,
  ) async {
    if (_isDisposed) return null;
    try {
      final response = await _httpClient
          .put(
            _config.systemTtsUri,
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode(settings),
          )
          .timeout(_config.requestTimeout);
      final decoded = jsonDecode(response.body);
      if (response.statusCode == 200 && decoded is Map<String, dynamic>) {
        return decoded;
      }
      final detail = decoded is Map<String, dynamic>
          ? decoded['detail']?.toString()
          : null;
      _emitSpeechRequestError(detail ?? 'Could not save voice settings.');
    } catch (_) {
      _emitSpeechRequestError('Could not connect to voice provider settings.');
    }
    return null;
  }

  @override
  Future<bool> updateTtsCredential(String apiKey) async {
    return apiKey.trim().isNotEmpty &&
        await updateEnvironmentValue('ELEVENLABS_API_KEY', apiKey.trim());
  }

  void _emitSpeechRequestError(String message) {
    _emitError(
      AssistantError(
        type: AssistantErrorType.requestFailure,
        userMessage: message,
      ),
    );
  }

  void _handleWebSocketMessage(dynamic rawData) {
    if (_isDisposed || rawData is! String) return;

    try {
      final decoded = jsonDecode(rawData);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Expected JSON object from WebSocket');
      }
      final event = BackendEvent.fromWebSocketJson(decoded);
      _emitEvent(event);

      if (event.type == BackendEventType.error && event.errorMessage != null) {
        _emitError(
          AssistantError(
            type: AssistantErrorType.requestFailure,
            userMessage: event.errorMessage!,
          ),
        );
      }
    } catch (_) {
      _emitError(
        const AssistantError(
          type: AssistantErrorType.unexpectedResponse,
          userMessage: 'Received an unrecognized message from /ws/assistant.',
        ),
      );
    }
  }

  void _emitConnectionStatus(ConnectionStatus status) {
    if (!_isDisposed && !_connectionController.isClosed) {
      _connectionController.add(status);
    }
  }

  void _emitEvent(BackendEvent event) {
    if (!_isDisposed && !_eventController.isClosed) {
      _eventController.add(event);
    }
  }

  void _emitError(AssistantError error) {
    if (!_isDisposed && !_errorController.isClosed) {
      _errorController.add(error);
    }
  }

  Future<void> _closeWebSocket() async {
    _isWebSocketReady = false;
    await _wsSubscription?.cancel();
    _wsSubscription = null;
    try {
      await _wsChannel?.sink.close();
    } catch (_) {
      // Ignore sink close errors during teardown
    }
    _wsChannel = null;
  }

  @override
  void dispose() {
    _isDisposed = true;
    _closeWebSocket();
    _httpClient.close();
    _connectionController.close();
    _eventController.close();
    _errorController.close();
  }
}

class _LocalTokenHttpClient extends http.BaseClient {
  final http.Client _inner;
  final String _token;

  _LocalTokenHttpClient(this._inner, this._token);

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) {
    request.headers['Authorization'] = 'Bearer $_token';
    return _inner.send(request);
  }

  @override
  void close() {
    _inner.close();
    super.close();
  }
}
