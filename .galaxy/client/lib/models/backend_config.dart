import 'package:flutter/foundation.dart';

import 'assistant_state.dart';

/// Central configuration matching the Galaxy server in `backend/startGalaxy.py`
/// and `backend/source/routers/allRoutes.py`.
@immutable
class BackendConfig {
  /// Matches `uvicorn server:agentServer --port 8000` in `startGalaxy.py`.
  static const String defaultBaseUrl = 'http://127.0.0.1:8000';

  final String baseUrl;
  final String localApiToken;
  final Duration connectionTimeout;
  final Duration requestTimeout;

  const BackendConfig({
    this.baseUrl = defaultBaseUrl,
    this.localApiToken = '',
    this.connectionTimeout = const Duration(seconds: 6),
    this.requestTimeout = const Duration(seconds: 30),
  });

  String get _normalizedBase => baseUrl.endsWith('/')
      ? baseUrl.substring(0, baseUrl.length - 1)
      : baseUrl;

  /// `GET /health` -> `{"Status": 200, "Message": "AI Agent Server Health Is Good."}`
  Uri get healthUri => Uri.parse('$_normalizedBase/health');

  /// `POST /agent/generate` -> body `{"prompt": "..."}` -> `{"status": 201, "response": "..."}`
  Uri get generateUri => Uri.parse('$_normalizedBase/agent/generate');

  /// `WS /ws/assistant` -> sends `{"content": "..."}` and streams `state_change`, `text_delta`, `done`, `error`
  Uri get assistantWebSocketUri {
    final parsed = Uri.parse(_normalizedBase);
    final scheme = parsed.scheme == 'https' ? 'wss' : 'ws';
    return parsed.replace(scheme: scheme, path: '/ws/assistant');
  }

  /// `GET /settings/avaliable-providers` -> `{"Avaliable Providers": [...]}`
  Uri get availableProvidersUri =>
      Uri.parse('$_normalizedBase/settings/avaliable-providers');

  /// `GET /settings/avaliable-models` -> `{"Avaliable Models": [...]}`
  Uri get availableModelsUri =>
      Uri.parse('$_normalizedBase/settings/avaliable-models');

  /// `GET /settings/discover-models` -> account-visible models by provider.
  Uri get discoverModelsUri =>
      Uri.parse('$_normalizedBase/settings/discover-models');

  Uri get ollamaPullUri =>
      Uri.parse('$_normalizedBase/settings/ollama/models/pull');
  Uri ollamaPullStatusUri(String id) =>
      Uri.parse('$_normalizedBase/settings/ollama/models/pull/$id');

  /// `PATCH /settings/change-agent-temperature` -> body `{"temperature": 0.2}`
  Uri get changeTemperatureUri =>
      Uri.parse('$_normalizedBase/settings/change-agent-temperature');

  /// `PATCH /settings/change-agent-provider` -> body `{"provider": "..."}`
  Uri get changeProviderUri =>
      Uri.parse('$_normalizedBase/settings/change-agent-provider');

  /// `POST /server/desktop/disconnect` -> requests shutdown/termination of the desktop server process
  Uri get disconnectServerUri =>
      Uri.parse('$_normalizedBase/server/desktop/disconnect');

  /// `GET /chats/load-all` -> lists all conversations
  Uri get loadAllChatsUri => Uri.parse('$_normalizedBase/chats/load-all');

  /// `POST /chats/create` -> creates a new conversation
  Uri get createChatUri => Uri.parse('$_normalizedBase/chats/create');

  /// `POST /chats/load-chat` -> loads a specific conversation and its messages
  Uri get loadChatUri => Uri.parse('$_normalizedBase/chats/load-chat');

  /// `POST /chats/save-message` -> persists a user or assistant message to SQLite
  Uri get saveChatMessageUri =>
      Uri.parse('$_normalizedBase/chats/save-message');

  /// `PATCH /chats/update-title` -> updates a conversation title
  Uri get updateChatTitleUri =>
      Uri.parse('$_normalizedBase/chats/update-title');

  /// `POST /chats/delete` -> deletes a conversation from SQLite
  Uri get deleteChatUri => Uri.parse('$_normalizedBase/chats/delete');

  /// `GET /generated-images` -> lists saved PNG IDs and creation metadata.
  Uri get generatedImagesUri => Uri.parse('$_normalizedBase/generated-images');

  Uri get systemUsageUri => Uri.parse('$_normalizedBase/system/usage');
  Uri get systemLogsUri => Uri.parse('$_normalizedBase/system/logs');
  Uri get systemEnvironmentUri =>
      Uri.parse('$_normalizedBase/system/environment');
  Uri get systemEnvironmentRevealUri =>
      Uri.parse('$_normalizedBase/system/environment/reveal');
  Uri get systemEnvironmentRemoveUri =>
      Uri.parse('$_normalizedBase/system/environment/remove');
  Uri get systemEnvironmentMigrateUri =>
      Uri.parse('$_normalizedBase/system/environment/migrate');
  Uri get systemToolsUri => Uri.parse('$_normalizedBase/system/tools');
  Uri get systemSpeechTranscribeUri =>
      Uri.parse('$_normalizedBase/system/speech/transcribe');
  Uri get systemSpeechPreferencesUri =>
      Uri.parse('$_normalizedBase/system/speech/preferences');
  Uri get systemSpeechSpeakUri =>
      Uri.parse('$_normalizedBase/system/speech/speak');
  Uri get systemSpeechStopUri =>
      Uri.parse('$_normalizedBase/system/speech/stop');
  Uri get systemSpeechActivityUri =>
      Uri.parse('$_normalizedBase/system/speech/activity');
  Uri get systemTtsUri => Uri.parse('$_normalizedBase/system/tts');
  Uri get systemTtsCredentialUri =>
      Uri.parse('$_normalizedBase/system/tts/credential');
  Uri systemWeatherUri(String location) =>
      Uri.parse('$_normalizedBase/system/weather')
          .replace(queryParameters: {'location': location});
  Uri get systemWeatherLocationUri =>
      Uri.parse('$_normalizedBase/system/weather/location');

  BackendConfig copyWith({
    String? baseUrl,
    String? localApiToken,
    Duration? connectionTimeout,
    Duration? requestTimeout,
  }) {
    return BackendConfig(
      baseUrl: baseUrl ?? this.baseUrl,
      localApiToken: localApiToken ?? this.localApiToken,
      connectionTimeout: connectionTimeout ?? this.connectionTimeout,
      requestTimeout: requestTimeout ?? this.requestTimeout,
    );
  }
}

/// Types of WebSocket messages emitted by `agentWebSocketController.py`.
enum BackendEventType {
  stateChange,
  textDelta,
  done,
  error,
  permissionRequest,

  /// The server generated an image; `generatedImageId` identifies its file.
  imageResult,
}

/// Structured event received from `ws://127.0.0.1:8000/ws/assistant` or `POST /agent/generate`.
@immutable
class BackendEvent {
  final BackendEventType type;
  final AssistantState? assistantState;
  final String? textDelta;
  final ToolActivity? toolActivity;
  final String? errorMessage;
  final bool isCompleted;
  final PermissionRequest? permissionRequest;

  /// ID used to load a generated image from the backend's image endpoint.
  final String? generatedImageId;

  const BackendEvent({
    required this.type,
    this.assistantState,
    this.textDelta,
    this.toolActivity,
    this.errorMessage,
    this.isCompleted = false,
    this.permissionRequest,
    this.generatedImageId,
  });

  factory BackendEvent.fromWebSocketJson(Map<String, dynamic> json) {
    final rawType = (json['type'] as String?)?.toLowerCase().trim() ?? '';
    final payload = (json['payload'] is Map<String, dynamic>)
        ? (json['payload'] as Map<String, dynamic>)
        : const <String, dynamic>{};

    if (rawType == 'state_change' || rawType == 'change_state') {
      final rawState =
          (payload['state'] as String?)?.toLowerCase().trim() ?? '';
      if (rawState == 'thinking') {
        return const BackendEvent(
          type: BackendEventType.stateChange,
          assistantState: AssistantState.thinking,
        );
      }
      if (rawState == 'writing') {
        return const BackendEvent(
          type: BackendEventType.stateChange,
          assistantState: AssistantState.writing,
        );
      }
      if (rawState == 'completed') {
        return const BackendEvent(
          type: BackendEventType.stateChange,
          isCompleted: true,
        );
      }
      if (rawState == 'error') {
        return const BackendEvent(
          type: BackendEventType.stateChange,
          assistantState: AssistantState.error,
        );
      }
      if (rawState == 'listening') {
        return const BackendEvent(
          type: BackendEventType.stateChange,
          assistantState: AssistantState.listening,
        );
      }
      if (rawState == 'speaking') {
        return const BackendEvent(
          type: BackendEventType.stateChange,
          assistantState: AssistantState.speaking,
        );
      }
    }

    if (rawType == 'text_delta') {
      final content = payload['content'] as String? ?? '';
      return BackendEvent(
        type: BackendEventType.textDelta,
        assistantState: AssistantState.writing,
        textDelta: content,
      );
    }

    if (rawType == 'permission_request') {
      final requestId = payload['request_id'] as String?;
      if (requestId == null || requestId.isEmpty) {
        throw const FormatException('Permission request is missing its ID');
      }
      return BackendEvent(
        type: BackendEventType.permissionRequest,
        permissionRequest: PermissionRequest(
          requestId: requestId,
          toolName: payload['tool_name'] as String? ?? 'Protected tool',
          title: payload['title'] as String? ?? 'Approval required',
          details: payload['details'] as String? ?? '',
        ),
      );
    }

    if (rawType == 'image_result') {
      // Validate IDs before the UI uses one to build an image request URL.
      final imageId = payload['image_id'] as String?;
      if (imageId == null || !RegExp(r'^[0-9a-f]{32}$').hasMatch(imageId)) {
        throw const FormatException('Generated image event has an invalid ID');
      }
      return BackendEvent(
        type: BackendEventType.imageResult,
        generatedImageId: imageId,
      );
    }

    if (rawType == 'done') {
      return const BackendEvent(type: BackendEventType.done, isCompleted: true);
    }

    if (rawType == 'error') {
      final message =
          (payload['message'] as String?) ??
          'AI Agent Failed To Generate A Response.';
      return BackendEvent(
        type: BackendEventType.error,
        assistantState: AssistantState.error,
        errorMessage: message,
      );
    }

    if (rawType == 'tool_activity' || payload.containsKey('tool_name')) {
      final toolName = (payload['tool_name'] as String?) ?? 'tool';
      final completed = payload['status'] == 'completed';
      final sourceDomains = (payload['source_domains'] as List<dynamic>? ?? [])
          .whereType<String>()
          .where((domain) =>
              RegExp(r'^[a-z0-9.-]{1,253}$').hasMatch(domain) &&
              domain.contains('.') &&
              !domain.startsWith('.'))
          .take(6)
          .toList(growable: false);
      final activity = switch (toolName) {
        'deep_search' => ('Searching the web', ToolActivityKind.web),
        'fetching_news' => ('Checking current news', ToolActivityKind.web),
        'search_local_documents' =>
          ('Searching local documents', ToolActivityKind.local),
        'search_personal_memory' || 'search_conversation_history' =>
          ('Searching saved context', ToolActivityKind.local),
        'generate_image' => ('Creating an image', ToolActivityKind.generic),
        _ => ('Working with ${toolName.replaceAll('_', ' ')}',
            ToolActivityKind.system),
      };
      return BackendEvent(
        type: BackendEventType.stateChange,
        assistantState: AssistantState.thinking,
        toolActivity: ToolActivity(
          toolId: toolName,
          statusText: completed
              ? (sourceDomains.isNotEmpty ? 'Sources found' : 'Reviewing results')
              : activity.$1,
          isActive: !completed,
          sourceDomains: sourceDomains,
          kind: activity.$2,
        ),
      );
    }

    return const BackendEvent(type: BackendEventType.stateChange);
  }
}
