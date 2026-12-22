import 'package:flutter/foundation.dart';

export 'backend_config.dart';
export '../features/chat/models/chat_message.dart';
export 'frontend_shortcuts.dart';

/// Represents the primary operational state of the Galaxy AI assistant.
enum AssistantState {
  disconnected,
  connecting,
  listening,
  paused,
  recognizing,
  thinking,
  writing,
  speaking,
  error;

  /// Alias for the default ready/listening state.
  static const AssistantState idle = AssistantState.listening;

  String get displayLabel {
    switch (this) {
      case AssistantState.disconnected:
        return 'Disconnected';
      case AssistantState.connecting:
        return 'Connecting';
      case AssistantState.listening:
        return 'Listening';
      case AssistantState.paused:
        return 'Voice paused';
      case AssistantState.recognizing:
        return 'Recognizing';
      case AssistantState.thinking:
        return 'Thinking';
      case AssistantState.writing:
        return 'Writing';
      case AssistantState.speaking:
        return 'Speaking';
      case AssistantState.error:
        return 'Unavailable';
    }
  }

  String get subtitleHint {
    switch (this) {
      case AssistantState.disconnected:
        return 'Galaxy AI backend server (port 8000) is offline';
      case AssistantState.connecting:
        return 'Connecting to Galaxy AI server...';
      case AssistantState.listening:
        return 'Speak naturally or type in the left chat panel';
      case AssistantState.paused:
        return 'Voice is stopped. Use the microphone to resume.';
      case AssistantState.recognizing:
        return 'Transcribing your recording locally...';
      case AssistantState.thinking:
        return 'Galaxy AI is reasoning...';
      case AssistantState.writing:
        return 'Putting the response together...';
      case AssistantState.speaking:
        return 'Press Esc or click orb to interrupt';
      case AssistantState.error:
        return 'Agent request encountered an error';
    }
  }
}

/// Represents the transport connection status to the Galaxy server.
enum ConnectionStatus {
  offline,
  connecting,
  connected;

  String get label {
    switch (this) {
      case ConnectionStatus.offline:
        return 'Offline';
      case ConnectionStatus.connecting:
        return 'Connecting';
      case ConnectionStatus.connected:
        return 'Connected';
    }
  }
}

/// Optional subtle tool execution state displayed during agent reasoning.
@immutable
class ToolActivity {
  final String toolId;
  final String statusText;
  final bool isActive;
  final List<String> sourceDomains;
  final ToolActivityKind kind;

  const ToolActivity({
    required this.toolId,
    required this.statusText,
    this.isActive = true,
    this.sourceDomains = const [],
    this.kind = ToolActivityKind.generic,
  });
}

enum ToolActivityKind { web, local, system, generic }

/// Categorized frontend/transport error model for clean UI presentation.
enum AssistantErrorType {
  backendUnavailable,
  connectionLost,
  microphoneUnavailable,
  audioInitializationFailure,
  requestFailure,
  timeout,
  unexpectedResponse,
}

@immutable
class PermissionRequest {
  final String requestId;
  final String toolName;
  final String title;
  final String details;

  const PermissionRequest({
    required this.requestId,
    required this.toolName,
    required this.title,
    required this.details,
  });
}

@immutable
class AssistantError {
  final AssistantErrorType type;
  final String userMessage;
  final bool canRetry;

  const AssistantError({
    required this.type,
    required this.userMessage,
    this.canRetry = true,
  });
}

/// Represents the backend LLM provider & model configuration from `/settings/*`.
@immutable
class AgentSettingsSnapshot {
  final List<String> availableProviders;
  final Map<String, List<String>> availableModelsByProvider;
  final Map<String, String> modelDiscoveryStatuses;
  final String? activeProvider;
  final String? activeModel;
  final double temperature;

  List<String> get availableModels => availableModelsByProvider.values
      .expand((providerModels) => providerModels)
      .toSet()
      .toList();

  const AgentSettingsSnapshot({
    this.availableProviders = const [],
    this.availableModelsByProvider = const {},
    this.modelDiscoveryStatuses = const {},
    this.activeProvider,
    this.activeModel,
    this.temperature = 0.2,
  });

  AgentSettingsSnapshot copyWith({
    List<String>? availableProviders,
    Map<String, List<String>>? availableModelsByProvider,
    Map<String, String>? modelDiscoveryStatuses,
    String? activeProvider,
    String? activeModel,
    double? temperature,
  }) {
    return AgentSettingsSnapshot(
      availableProviders: availableProviders ?? this.availableProviders,
      availableModelsByProvider:
          availableModelsByProvider ?? this.availableModelsByProvider,
      modelDiscoveryStatuses:
          modelDiscoveryStatuses ?? this.modelDiscoveryStatuses,
      activeProvider: activeProvider ?? this.activeProvider,
      activeModel: activeModel ?? this.activeModel,
      temperature: temperature ?? this.temperature,
    );
  }
}
