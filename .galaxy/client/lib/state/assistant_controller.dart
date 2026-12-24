import 'dart:async';

import 'package:flutter/foundation.dart';

import '../api/backend_client.dart';
import '../features/chat/models/chat_message.dart';
import '../features/chat/models/generated_image.dart';
import '../features/chat/state/chat_controller.dart';
import '../features/voice/services/voice_service.dart';
import '../models/assistant_state.dart';
import 'shortcuts_controller_mixin.dart';

/// Coordinates app state, backend streams, settings, and voice interaction.
/// Chat history and transcript state live in [ChatController].
class AssistantController extends ChangeNotifier with ShortcutsControllerMixin {
  final BackendClient _backendClient;
  final VoiceService _voiceService;
  final ChatController _chatController;

  AssistantState _assistantState = AssistantState.connecting;
  ConnectionStatus _connectionStatus = ConnectionStatus.connecting;
  ToolActivity? _activeTool;
  AssistantError? _activeError;
  AgentSettingsSnapshot _settings = const AgentSettingsSnapshot();
  Map<String, List<Map<String, dynamic>>> _publicModelCatalog = const {};
  double _currentAmplitude = 0.0;
  bool _isChatPanelOpen = false;
  Map<String, dynamic>? _systemUsage;
  Map<String, dynamic>? _systemLogs;
  Map<String, dynamic>? _environmentStatus;
  Map<String, dynamic>? _toolCatalog;
  Map<String, dynamic>? _weatherSnapshot;
  Map<String, dynamic>? _ttsStatus;
  String _speechLanguage = 'hinglish';
  List<Map<String, dynamic>> _speechLanguages = const [];
  final StringBuffer _voiceReplyBuffer = StringBuffer();
  bool _speakNextReply = false;
  bool _assistantCompletionHandled = false;
  bool _disposed = false;
  int _recognitionToken = 0;
  int _voicePlaybackToken = 0;
  String _dashboardLogSource = 'agent';
  final StreamController<PermissionRequest> _permissionRequestController =
      StreamController<PermissionRequest>.broadcast();

  Stream<PermissionRequest> get permissionRequestStream =>
      _permissionRequestController.stream;

  Future<void> answerPermission(PermissionRequest request, bool approved) =>
      _backendClient.answerPermission(request.requestId, approved);

  StreamSubscription<ConnectionStatus>? _connectionSub;
  StreamSubscription<BackendEvent>? _eventSub;
  StreamSubscription<AssistantError>? _backendErrorSub;
  StreamSubscription<AssistantError>? _voiceErrorSub;
  StreamSubscription<double>? _amplitudeSub;
  StreamSubscription<String>? _speechSub;
  StreamSubscription<void>? _speakingDoneSub;

  AssistantController({
    required BackendClient backendClient,
    required VoiceService voiceService,
  }) : _backendClient = backendClient,
       _voiceService = voiceService,
       _chatController = ChatController(backendClient: backendClient) {
    _chatController.addListener(notifyListeners);
    _bindStreams();
  }

  AssistantState get assistantState => _assistantState;
  ConnectionStatus get connectionStatus => _connectionStatus;
  ToolActivity? get activeTool => _activeTool;
  AssistantError? get activeError => _activeError;
  AgentSettingsSnapshot get settings => _settings;
  Map<String, List<Map<String, dynamic>>> get publicModelCatalog =>
      _publicModelCatalog;
  double get currentAmplitude => _currentAmplitude;
  List<double> get playbackSpectrum => _voiceService.playbackSpectrum;
  List<double> get amplitudeHistory => _voiceService.amplitudeHistory;
  bool get isMuted => _voiceService.isMuted;
  bool get isMicActive =>
      _assistantState == AssistantState.listening && !_voiceService.isMuted;
  String get backendBaseUrl => _backendClient.config.baseUrl;
  String get streamingSubtitle => _chatController.streamingSubtitle;
  bool get isChatPanelOpen => _isChatPanelOpen;
  Map<String, dynamic>? get systemUsage => _systemUsage;
  Map<String, dynamic>? get systemLogs => _systemLogs;
  Map<String, dynamic>? get environmentStatus => _environmentStatus;
  Map<String, dynamic>? get toolCatalog => _toolCatalog;
  Map<String, dynamic>? get weatherSnapshot => _weatherSnapshot;
  String get dashboardLogSource => _dashboardLogSource;
  Map<String, dynamic>? get ttsStatus => _ttsStatus;
  String get speechLanguage => _speechLanguage;
  List<Map<String, dynamic>> get speechLanguages => _speechLanguages;
  List<ChatMessage> get messages => _chatController.messages;
  List<Map<String, dynamic>> get chatSessions => _chatController.chatSessions;
  List<GeneratedImage> get generatedImages => _chatController.generatedImages;
  int? get currentChatId => _chatController.currentChatId;
  String get currentChatTitle => _chatController.currentChatTitle;

  /// Toggles the left-side chat panel open or closed.
  void toggleChatPanel() {
    _isChatPanelOpen = !_isChatPanelOpen;
    notifyListeners();
  }

  /// Clears the local conversation transcript in the left chat panel.
  void clearChatHistory() => _chatController.clearChatHistory();

  /// Loads all chat sessions from `GET /chats/load-all`.
  Future<void> fetchAllChats() => _chatController.fetchAllChats();

  /// Refreshes the gallery from `GET /generated-images`.
  Future<void> fetchGeneratedImages() => _chatController.fetchGeneratedImages();

  Future<void> refreshSystemUsage() async {
    if (_connectionStatus != ConnectionStatus.connected) {
      if (_systemUsage != null) {
        _systemUsage = null;
        notifyListeners();
      }
      return;
    }
    final usage = await _backendClient.fetchSystemUsage();
    _systemUsage = _connectionStatus == ConnectionStatus.connected
        ? usage
        : null;
    notifyListeners();
  }

  Future<void> refreshSystemLogs({String source = 'agent'}) async {
    _dashboardLogSource = source;
    if (_connectionStatus != ConnectionStatus.connected) {
      if (_systemLogs != null) {
        _systemLogs = null;
        notifyListeners();
      }
      return;
    }
    final logs = await _backendClient.fetchSystemLogs(source: source);
    _systemLogs = _connectionStatus == ConnectionStatus.connected ? logs : null;
    notifyListeners();
  }

  Future<void> refreshEnvironmentStatus() async {
    if (_connectionStatus != ConnectionStatus.connected) {
      if (_environmentStatus != null) {
        _environmentStatus = null;
        notifyListeners();
      }
      return;
    }
    final status = await _backendClient.fetchEnvironmentStatus();
    _environmentStatus = _connectionStatus == ConnectionStatus.connected
        ? status
        : null;
    notifyListeners();
  }

  Future<ConnectionStatus> _waitForSettledConnection() => _backendClient
      .connectionStatusStream
      .firstWhere((status) => status != ConnectionStatus.connecting)
      .timeout(
        _backendClient.config.connectionTimeout + const Duration(seconds: 1),
        onTimeout: () => ConnectionStatus.offline,
      );

  Future<void> _connectAndWait() async {
    final settledConnection = _waitForSettledConnection();
    await _backendClient.connect();
    await settledConnection;
  }

  Future<void> refreshToolCatalog() async {
    _toolCatalog = await _backendClient.fetchToolCatalog() ?? _toolCatalog;
    notifyListeners();
  }

  Future<void> refreshWeather(String location) async {
    _weatherSnapshot = await _backendClient.fetchWeather(location);
    notifyListeners();
  }

  Future<Map<String, dynamic>?> fetchWeatherLocation() =>
      _backendClient.fetchWeatherLocation();

  Future<bool> saveWeatherLocation(Map<String, dynamic> location) =>
      _backendClient.saveWeatherLocation(location);

  Future<void> refreshTtsStatus() async {
    _ttsStatus = await _backendClient.fetchTtsStatus() ?? _ttsStatus;
    notifyListeners();
  }

  Future<bool> updateTtsSettings(Map<String, dynamic> settings) async {
    final updated = await _backendClient.updateTtsSettings(settings);
    if (updated == null) return false;
    _ttsStatus = updated;
    notifyListeners();
    return true;
  }

  Future<bool> updateTtsCredential(String apiKey) async {
    final saved = await _backendClient.updateTtsCredential(apiKey);
    if (saved) await refreshTtsStatus();
    return saved;
  }

  Future<void> refreshSpeechLanguage() async {
    final result = await _backendClient.fetchSpeechPreferences();
    if (result == null) return;
    _speechLanguage = result['language']?.toString() ?? _speechLanguage;
    _speechLanguages = (result['languages'] as List? ?? const [])
        .whereType<Map>()
        .map((entry) => Map<String, dynamic>.from(entry))
        .toList();
    notifyListeners();
  }

  Future<bool> updateSpeechLanguage(String language) async {
    final result = await _backendClient.updateSpeechPreferences(language);
    if (result == null) return false;
    _speechLanguage = result['language']?.toString() ?? language;
    _speechLanguages = (result['languages'] as List? ?? _speechLanguages)
        .whereType<Map>()
        .map((entry) => Map<String, dynamic>.from(entry))
        .toList();
    notifyListeners();
    return true;
  }

  Future<bool> updateEnvironmentValue(String name, String value) async {
    final success = await _backendClient.updateEnvironmentValue(name, value);
    if (success) await refreshEnvironmentStatus();
    return success;
  }

  Future<String?> revealEnvironmentValue(String name) =>
      _backendClient.revealEnvironmentValue(name);

  Future<bool> removeEnvironmentValue(String name) async {
    final success = await _backendClient.removeEnvironmentValue(name);
    if (success) await refreshEnvironmentStatus();
    return success;
  }

  Future<bool> migrateLegacyCredentials() async {
    final success = await _backendClient.migrateLegacyCredentials();
    if (success) await refreshEnvironmentStatus();
    return success;
  }

  /// Opens a local draft, or persists a named chat when a title is supplied.
  Future<void> createNewChat([String? title]) =>
      _chatController.createNewChat(title);

  /// Loads messages for a selected chat via `POST /chats/load-chat`.
  Future<void> selectChat(int chatId, String title) =>
      _chatController.selectChat(chatId, title);

  /// Updates chat title via `PATCH /chats/update-title`.
  Future<bool> renameChat(int chatId, String newTitle) =>
      _chatController.renameChat(chatId, newTitle);

  /// Deletes chat via `POST /chats/delete`.
  Future<bool> deleteChat(int chatId, String title) =>
      _chatController.deleteChat(chatId, title);

  /// Initializes default voice mode on startup, connects to `http://127.0.0.1:8000`,
  /// and loads available LLM providers and models from `/settings/*`.
  Future<void> initializeDefaultVoiceMode() async {
    _activeError = null;
    _setAssistantState(AssistantState.connecting);

    final audioReady = await _voiceService.initialize();
    if (!audioReady) {
      _setAssistantState(AssistantState.error);
      return;
    }

    await _voiceService.startListening();
    await _connectAndWait();

    if (_connectionStatus == ConnectionStatus.connected) {
      await refreshAgentSettings();
      await fetchAllChats();
      await refreshSpeechLanguage();
      await refreshTtsStatus();
    }
  }

  /// Loads configured providers from the grouped `/settings/avaliable-models` catalog.
  Future<void> refreshAgentSettings({bool discoverModels = false}) async {
    // Start both catalog requests together. Keep the provider list independent
    // from the model list because providers with no preconfigured models (for
    // example Groq and DeepSeek) are still valid choices after discovery.
    final providersFuture = _backendClient.fetchAvailableProviders();
    final modelsFuture = _backendClient.fetchAvailableModelsByProvider();
    final listedProviders = await providersFuture;
    final fetchedModels = await modelsFuture;

    final providers = <String>{
      ...listedProviders,
      ...fetchedModels.keys,
    }.toList();
    final models = <String, List<String>>{
      for (final entry in fetchedModels.entries) entry.key: [...entry.value],
    };

    // Preserve a previously loaded catalog during a temporary endpoint or
    // parsing failure rather than replacing the page with an empty state.
    if (providers.isEmpty) providers.addAll(_settings.availableProviders);
    if (models.isEmpty) {
      for (final entry in _settings.availableModelsByProvider.entries) {
        models[entry.key] = [...entry.value];
      }
    }

    _settings = _settings.copyWith(
      availableProviders: providers,
      availableModelsByProvider: models,
      modelDiscoveryStatuses: const {},
      activeProvider:
          _settings.activeProvider ??
          (providers.isNotEmpty ? providers.first : null),
    );
    notifyListeners();
    if (discoverModels) unawaited(refreshDiscoveredAgentModels());
  }

  /// Reads account-visible models for each configured LLM provider.
  Future<void> refreshDiscoveredAgentModels() async {
    final result = await _backendClient.discoverProviderModels();
    if (result == null) return;

    final rawCatalog = result['public_catalog'];
    if (rawCatalog is Map) {
      _publicModelCatalog = {
        for (final entry in rawCatalog.entries)
          if (entry.key is String && entry.value is List)
            entry.key as String: (entry.value as List)
                .whereType<Map>()
                .map((item) => Map<String, dynamic>.from(item))
                .toList(),
      };
    }

    final modelsByProvider = <String, List<String>>{
      for (final entry in _settings.availableModelsByProvider.entries)
        entry.key: [...entry.value],
    };
    final discoveryStatuses = <String, String>{};
    final providerNames = <String>{..._settings.availableProviders};
    final discovered = result['providers'];
    if (discovered is Map) {
      for (final entry in discovered.entries) {
        if (entry.key is! String || entry.value is! Map) continue;
        final provider = switch (entry.key as String) {
          'ChatGoogleGenerativeAI' => 'Gemini',
          'ChatOllama' => 'Ollama',
          'ChatMistralAI' => 'Mistral',
          'ChatOpenAI' => 'OpenAI',
          'GroqChatOpenAI' => 'Groq',
          'DeepSeekChatOpenAI' => 'DeepSeek',
          final name => name.trim(),
        };
        if (provider.isEmpty) continue;
        providerNames.add(provider);
        final providerResult = Map<String, dynamic>.from(entry.value as Map);
        discoveryStatuses[provider] = providerResult['success'] == true
            ? 'available'
            : '${providerResult['status'] ?? 'unavailable'}';
        if (providerResult['success'] != true) continue;
        final listed = (providerResult['models'] as List? ?? const [])
            .whereType<Map>()
            .map((model) => model['id']?.toString() ?? '')
            .where((model) => model.isNotEmpty);
        final combined = {
          ...listed,
          ...(modelsByProvider[provider] ?? const <String>[]),
        };
        modelsByProvider[provider] = combined.toList();
      }
    }

    final activeProviderValue = result['active_provider']?.toString();
    final activeProvider = switch (activeProviderValue) {
      'ChatGoogleGenerativeAI' => 'Gemini',
      'ChatOllama' => 'Ollama',
      'ChatMistralAI' => 'Mistral',
      'ChatOpenAI' => 'OpenAI',
      'GroqChatOpenAI' => 'Groq',
      'DeepSeekChatOpenAI' => 'DeepSeek',
      _ => activeProviderValue,
    };
    final activeModel = result['active_model']?.toString();
    if (activeProvider != null &&
        activeModel != null &&
        activeModel.isNotEmpty) {
      providerNames.add(activeProvider);
      final activeModels = modelsByProvider.putIfAbsent(
        activeProvider,
        () => <String>[],
      );
      if (!activeModels.contains(activeModel))
        activeModels.insert(0, activeModel);
    }
    _settings = _settings.copyWith(
      availableProviders: providerNames.toList(),
      availableModelsByProvider: modelsByProvider,
      modelDiscoveryStatuses: discoveryStatuses,
      activeProvider: activeProvider,
      activeModel: activeModel,
    );
    notifyListeners();
  }

  /// Updates the active LLM provider and optional model.
  Future<bool> changeProvider(String providerName, {String? modelName}) async {
    final ok = await _backendClient.changeAgentProvider(
      providerName,
      modelName: modelName,
    );
    if (ok) {
      _settings = _settings.copyWith(
        activeProvider: providerName,
        activeModel: modelName,
      );
      notifyListeners();
    }
    return ok;
  }

  Future<Map<String, dynamic>?> startOllamaModelPull(String model) =>
      _backendClient.startOllamaModelPull(model);

  Future<Map<String, dynamic>?> getOllamaModelPull(String jobId) =>
      _backendClient.getOllamaModelPull(jobId);

  /// Updates the LLM temperature via `PATCH /settings/change-agent-temperature`.
  Future<bool> changeTemperature(double newTemperature) async {
    final clamped = double.parse(
      newTemperature.clamp(0.0, 1.0).toStringAsFixed(2),
    );
    final ok = await _backendClient.changeAgentTemperature(clamped);
    if (ok) {
      _settings = _settings.copyWith(temperature: clamped);
      notifyListeners();
    }
    return ok;
  }

  /// Sends a chat or voice prompt to `/ws/assistant` (or `/agent/generate` fallback)
  /// and appends it to the left-side chat panel.
  Future<void> sendVoicePrompt(String prompt) =>
      _sendPrompt(prompt, speakReply: false);

  Future<void> _sendPrompt(String prompt, {required bool speakReply}) async {
    final trimmed = prompt.trim();
    if (trimmed.isEmpty) return;

    _voiceReplyBuffer.clear();
    _speakNextReply = speakReply;
    _assistantCompletionHandled = false;
    _activeError = null;
    _activeTool = null;
    _setAssistantState(AssistantState.thinking);

    _chatController.preserveDraftDuringReconnect();
    if (_connectionStatus == ConnectionStatus.offline) {
      await reconnect();
      if (_connectionStatus == ConnectionStatus.offline) {
        _chatController.beginAssistantTurn(trimmed);
        _chatController.finalizeAssistantTurnWithError(
          'Backend server at $backendBaseUrl is offline.',
        );
        return;
      }
    }

    if (_chatController.currentChatId == null) {
      var titleSource = trimmed;
      for (final message in _chatController.messages) {
        if (message.role == ChatRole.user) {
          titleSource = message.content;
          break;
        }
      }
      await createNewChat(_chatTitleFromFirstMessage(titleSource));
    }

    _chatController.beginAssistantTurn(trimmed);

    await _backendClient.sendPrompt(
      trimmed,
      chatId: _chatController.currentChatId,
    );
  }

  String _chatTitleFromFirstMessage(String message) {
    final firstLine = message
        .split(RegExp(r'[\r\n]'))
        .first
        .trim()
        .replaceAll(RegExp(r'\s+'), ' ');
    final runes = firstLine.runes.toList(growable: false);
    if (runes.length <= 56) return firstLine;
    return '${String.fromCharCodes(runes.take(53)).trimRight()}…';
  }

  /// Alias for sending message from chat panel input bar.
  Future<void> sendTextMessage(String text) =>
      _sendPrompt(text, speakReply: false);

  /// Toggles between active voice listening and muted state, or interrupts assistant speech.
  Future<void> toggleVoiceInteraction() async {
    if (_connectionStatus == ConnectionStatus.offline ||
        _assistantState == AssistantState.disconnected ||
        _assistantState == AssistantState.error) {
      await reconnect();
      return;
    }

    if (_assistantState == AssistantState.recognizing) {
      _recognitionToken++;
      _setAssistantState(AssistantState.listening);
      await _voiceService.startListening();
      return;
    }

    if (_assistantState == AssistantState.speaking) {
      await _backendClient.stopSpeechResponse();
      _voiceService.setMuted(false);
      _setAssistantState(AssistantState.listening);
      await _voiceService.startListening();
      return;
    }

    if (_assistantState == AssistantState.thinking ||
        _assistantState == AssistantState.writing) {
      await interruptAssistant();
      return;
    }

    if (_assistantState != AssistantState.listening || _voiceService.isMuted) {
      _voiceService.setMuted(false);
      await _voiceService.startListening();
      _setAssistantState(AssistantState.listening);
      return;
    }

    _setAssistantState(AssistantState.recognizing);
    final token = ++_recognitionToken;
    final wavBytes = await _voiceService.stopAndGetRecording();
    if (token != _recognitionToken || _disposed) return;
    if (wavBytes == null || wavBytes.isEmpty) {
      _setAssistantState(AssistantState.listening);
      await _voiceService.startListening();
      return;
    }

    final transcript = await _backendClient.transcribeSpeechAudio(
      wavBytes,
      language: _speechLanguage,
    );
    if (token != _recognitionToken || _disposed) return;
    final text = transcript?['text']?.toString().trim() ?? '';
    if (text.isEmpty) {
      _setAssistantState(AssistantState.listening);
      await _voiceService.startListening();
      return;
    }
    await _sendPrompt(text, speakReply: true);
  }

  /// Explicitly toggles microphone capture, discarding any paused recording.
  Future<void> toggleMute() async {
    final nextMuted = !_voiceService.isMuted;
    _voiceService.setMuted(nextMuted);
    if (nextMuted) {
      await _voiceService.cancelRecording();
    } else if (_assistantState == AssistantState.listening ||
        _assistantState == AssistantState.paused) {
      await _voiceService.startListening();
      _setAssistantState(AssistantState.listening);
    }
    notifyListeners();
  }

  /// Interrupts agent generation or current spoken playback and resumes capture.
  Future<void> interruptAssistant() async {
    _voicePlaybackToken++;
    if (_assistantState == AssistantState.speaking) {
      await _backendClient.stopSpeechResponse();
    } else if (_connectionStatus == ConnectionStatus.connected) {
      unawaited(_backendClient.interruptGeneration());
    }
    _speakNextReply = false;
    _recognitionToken++;
    _activeTool = null;
    _chatController.completeAssistantTurn();
    _voiceService.setMuted(false);
    _setAssistantState(AssistantState.listening);
    await _voiceService.startListening();
  }

  /// Stops voice activity and keeps the microphone muted until resumed manually.
  Future<void> stopVoiceActivity() async {
    final wasSpeaking = _assistantState == AssistantState.speaking;
    final wasThinking = _assistantState == AssistantState.thinking ||
        _assistantState == AssistantState.writing;

    _recognitionToken++;
    _voicePlaybackToken++;
    _speakNextReply = false;
    _voiceService.setMuted(true);

    if (wasThinking) {
      _assistantCompletionHandled = true;
      if (_connectionStatus == ConnectionStatus.connected) {
        unawaited(_backendClient.interruptGeneration());
      }
      _chatController.completeAssistantTurn();
    }

    final stopPlayback = wasSpeaking
        ? _backendClient.stopSpeechResponse()
        : null;
    _activeTool = null;

    if (_connectionStatus == ConnectionStatus.offline) {
      _setAssistantState(AssistantState.disconnected);
    } else {
      _setAssistantState(AssistantState.paused);
    }

    await _voiceService.cancelRecording();

    if (stopPlayback != null) {
      final stopped = await stopPlayback;
      if (!stopped && !_disposed) {
        _activeError = const AssistantError(
          type: AssistantErrorType.requestFailure,
          userMessage: 'Could not confirm that speech playback stopped.',
        );
        notifyListeners();
      }
    }
  }

  Future<void> _speakAgentResponse(String text) async {
    if (_disposed || text.trim().isEmpty) return;
    final playbackToken = ++_voicePlaybackToken;
    _setAssistantState(AssistantState.speaking);
    _voiceService.syncAssistantState(AssistantState.speaking);
    var meterRequestInFlight = false;
    final playbackMeter = Timer.periodic(const Duration(milliseconds: 72), (
      _,
    ) async {
      if (meterRequestInFlight ||
          _disposed ||
          playbackToken != _voicePlaybackToken) {
        return;
      }
      meterRequestInFlight = true;
      try {
        final metrics = await _backendClient.fetchSpeechPlaybackActivity();
        if (metrics == null || playbackToken != _voicePlaybackToken) return;
        final amplitude = metrics['amplitude'];
        final spectrum = metrics['spectrum'];
        if (amplitude is num) {
          _voiceService.pushRealtimeAmplitude(amplitude.toDouble());
        }
        if (spectrum is List) {
          _voiceService.pushRealtimeSpectrum(spectrum.whereType<num>());
        }
      } finally {
        meterRequestInFlight = false;
      }
    });
    Map<String, dynamic>? result;
    try {
      result = await _backendClient.speakSpeechResponse(text);
    } finally {
      playbackMeter.cancel();
      _voiceService.pushRealtimeAmplitude(0);
      _voiceService.pushRealtimeSpectrum(const []);
    }
    if (_disposed || playbackToken != _voicePlaybackToken) return;
    if (result == null) {
      if (_assistantState != AssistantState.error) {
        _setAssistantState(AssistantState.listening);
        await _voiceService.startListening();
      }
      return;
    }
    _setAssistantState(AssistantState.listening);
    await _voiceService.startListening();
  }

  /// Reconnects to the Python backend (`http://127.0.0.1:8000`) and restores default voice mode.
  Future<void> reconnect() async {
    _activeError = null;
    _activeTool = null;
    _chatController.clearStreamingSubtitle();
    _setAssistantState(AssistantState.connecting);
    await _voiceService.startListening();
    await _connectAndWait();

    if (_connectionStatus == ConnectionStatus.connected) {
      await refreshAgentSettings();
    }
  }

  /// Starts the configured local backend without opening a terminal, then connects.
  Future<bool> startDesktopServer() async {
    _activeError = null;
    _activeTool = null;
    _chatController.clearStreamingSubtitle();
    _setAssistantState(AssistantState.connecting);

    final launchReady = await _backendClient.startDesktopServer();
    if (!launchReady) {
      _setAssistantState(AssistantState.disconnected);
      notifyListeners();
      return false;
    }

    await _connectAndWait();
    final connected = _connectionStatus == ConnectionStatus.connected;
    if (connected) {
      await Future.wait([refreshSystemUsage(), refreshEnvironmentStatus()]);
    } else {
      _setAssistantState(AssistantState.disconnected);
    }
    notifyListeners();
    return connected;
  }

  /// Requests desktop server termination/kill via `POST /server/desktop/disconnect`,
  /// closes local streaming connection, and updates status to offline/disconnected.
  Future<bool> disconnectDesktopServer() async {
    _activeError = null;
    _activeTool = null;
    _chatController.clearStreamingSubtitle();
    await _voiceService.stopListening();
    _setAssistantState(AssistantState.disconnected);
    final result = await _backendClient.disconnectDesktopServer();
    notifyListeners();
    return result;
  }

  /// Updates the configurable backend base URL and reconnects.
  Future<void> updateBackendBaseUrl(String newBaseUrl) async {
    final sanitized = newBaseUrl.trim();
    if (sanitized.isEmpty) return;
    _activeError = null;
    _chatController.clearStreamingSubtitle();
    _setAssistantState(AssistantState.connecting);
    final settledConnection = _waitForSettledConnection();
    await _backendClient.updateConfig(
      _backendClient.config.copyWith(baseUrl: sanitized),
    );
    await settledConnection;
    if (_connectionStatus == ConnectionStatus.connected) {
      await refreshAgentSettings();
    }
  }

  /// Dismisses the current non-fatal error banner.
  void dismissError() {
    if (_activeError != null) {
      _activeError = null;
      if (_connectionStatus == ConnectionStatus.connected &&
          _assistantState == AssistantState.error) {
        _setAssistantState(AssistantState.listening);
      }
      notifyListeners();
    }
  }

  void _bindStreams() {
    _connectionSub = _backendClient.connectionStatusStream.listen((status) {
      _connectionStatus = status;
      if (status != ConnectionStatus.connected) {
        _systemUsage = null;
        _systemLogs = null;
        _environmentStatus = null;
      }
      if (status == ConnectionStatus.offline) {
        _setAssistantState(AssistantState.disconnected);
      } else if (status == ConnectionStatus.connecting) {
        _setAssistantState(AssistantState.connecting);
      } else if (status == ConnectionStatus.connected &&
          _assistantState != AssistantState.speaking &&
          _assistantState != AssistantState.thinking &&
          _assistantState != AssistantState.writing &&
          _assistantState != AssistantState.paused) {
        _setAssistantState(AssistantState.listening);
      }
      notifyListeners();
    });

    _eventSub = _backendClient.eventStream.listen((event) {
      if (event.permissionRequest != null) {
        _permissionRequestController.add(event.permissionRequest!);
      }
      if (event.generatedImageId != null) {
        // Refresh the gallery as soon as the backend confirms an image was saved.
        unawaited(fetchGeneratedImages());
        // Store the marker in chat text so the image can be restored when history reloads.
        _chatController.addGeneratedImageMarker(event.generatedImageId!);
      }
      if (event.toolActivity != null) {
        _activeTool = event.toolActivity;
        notifyListeners();
      }

      if (event.textDelta != null) {
        _chatController.queueStreamingDelta(event.textDelta!);
        _voiceReplyBuffer.write(event.textDelta!);
      }

      if (event.assistantState != null &&
          _assistantState != AssistantState.paused) {
        _setAssistantState(event.assistantState!);
      }

      if (event.isCompleted && !_assistantCompletionHandled) {
        _assistantCompletionHandled = true;
        _chatController.completeAssistantTurn();
        _activeTool = null;
        final response = _voiceReplyBuffer.toString();
        final shouldSpeak = _speakNextReply;
        _speakNextReply = false;
        if (shouldSpeak && response.trim().isNotEmpty) {
          unawaited(_speakAgentResponse(response));
        } else {
          _voiceService.onBackendStreamDone();
          _setAssistantState(AssistantState.listening);
        }
      }

      final isPlainTextDelta =
          event.textDelta != null &&
          event.assistantState != AssistantState.thinking &&
          event.assistantState != AssistantState.error &&
          event.assistantState != AssistantState.listening &&
          !event.isCompleted &&
          event.toolActivity == null &&
          event.generatedImageId == null &&
          event.permissionRequest == null;
      if (!isPlainTextDelta) {
        notifyListeners();
      }
    });

    _backendErrorSub = _backendClient.errorStream.listen((err) {
      if (_assistantState == AssistantState.paused) return;
      _speakNextReply = false;
      _activeError = err;
      _chatController.finalizeAssistantTurnWithError(err.userMessage);
      _setAssistantState(AssistantState.error);
      notifyListeners();
    });

    _voiceErrorSub = _voiceService.errorStream.listen((err) {
      if (_assistantState == AssistantState.paused) return;
      _activeError = err;
      _setAssistantState(AssistantState.error);
      notifyListeners();
    });

    _amplitudeSub = _voiceService.amplitudeStream.listen((amp) {
      _currentAmplitude = amp;
      notifyListeners();
    });

    _speechSub = _voiceService.recognizedSpeechStream.listen((speech) {
      if (speech.isNotEmpty) {
        sendVoicePrompt(speech);
      }
    });

    _speakingDoneSub = _voiceService.speakingCompletedStream.listen((_) {
      _chatController.clearStreamingSubtitle();
      if (_assistantState == AssistantState.speaking) {
        _setAssistantState(AssistantState.listening);
      }
    });
  }

  void _setAssistantState(AssistantState next) {
    if (_assistantState == next) return;
    _assistantState = next;
    _voiceService.syncAssistantState(next);
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _connectionSub?.cancel();
    _eventSub?.cancel();
    _backendErrorSub?.cancel();
    _voiceErrorSub?.cancel();
    _amplitudeSub?.cancel();
    _speechSub?.cancel();
    _speakingDoneSub?.cancel();
    _permissionRequestController.close();
    _chatController
      ..removeListener(notifyListeners)
      ..dispose();
    _voiceService.dispose();
    _backendClient.dispose();
    super.dispose();
  }
}
