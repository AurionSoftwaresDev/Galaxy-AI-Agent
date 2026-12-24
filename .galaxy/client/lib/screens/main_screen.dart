import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../features/chat/chat.dart';
import '../features/settings/settings.dart';
import '../features/voice/voice.dart';
import '../features/workspace/workspace_page.dart';
import '../features/workspace/workspace_section.dart';
import '../features/workspace/workspace_sidebar.dart';
import '../models/assistant_state.dart';
import '../state/assistant_controller.dart';
import '../theme/galaxy_theme.dart';
import '../widgets/ai_orb.dart';
import '../widgets/error_banner.dart';
import '../widgets/permission_dialog.dart';
import '../widgets/tool_activity_indicator.dart';
import '../widgets/waveform_visualizer.dart';

/// Primary desktop screen for Galaxy AI Agent featuring a collapsible
/// left-side Chat Panel alongside the central Voice Interaction stage.
class MainScreen extends StatefulWidget {
  final AssistantController controller;
  final GalaxyThemeController themeController;

  const MainScreen({
    super.key,
    required this.controller,
    required this.themeController,
  });

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  final FocusNode _keyboardFocusNode = FocusNode();
  bool _isChatInputFocused = false;
  bool _sidebarExpanded = true;
  double _chatPanelWidth = 360;
  StreamSubscription<PermissionRequest>? _permissionSub;
  Timer? _dashboardTimer;
  int _dashboardRefreshCount = 0;
  WorkspaceSection _selectedSection = WorkspaceSection.overview;

  @override
  void initState() {
    super.initState();
    HardwareKeyboard.instance.addHandler(_handleHardwareKey);
    _permissionSub = widget.controller.permissionRequestStream.listen(
      _showPermissionDialog,
    );
    unawaited(widget.controller.refreshSystemUsage());
    unawaited(widget.controller.refreshSystemLogs());
    unawaited(widget.controller.refreshEnvironmentStatus());
    unawaited(widget.controller.refreshToolCatalog());
    _dashboardTimer = Timer.periodic(const Duration(seconds: 5), (_) {
      unawaited(widget.controller.refreshSystemUsage());
      _dashboardRefreshCount++;
      if (widget.controller.environmentStatus == null ||
          _dashboardRefreshCount % 6 == 0) {
        unawaited(widget.controller.refreshEnvironmentStatus());
      }
      if (_dashboardRefreshCount % 3 == 0) {
        unawaited(
          widget.controller.refreshSystemLogs(
            source: widget.controller.dashboardLogSource,
          ),
        );
      }
      if (_dashboardRefreshCount % 6 == 0) {
        unawaited(widget.controller.refreshToolCatalog());
      }
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        _keyboardFocusNode.requestFocus();
        widget.controller.fetchAllChats();
        // Load persisted images so the gallery is populated on startup.
        widget.controller.fetchGeneratedImages();
      }
    });
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_handleHardwareKey);
    _permissionSub?.cancel();
    _dashboardTimer?.cancel();
    _keyboardFocusNode.dispose();
    super.dispose();
  }

  Future<void> _showPermissionDialog(PermissionRequest request) async {
    if (!mounted) {
      await widget.controller.answerPermission(request, false);
      return;
    }
    var answered = false;
    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => PermissionDialog(
        request: request,
        onDecision: (approved) async {
          if (answered) return;
          answered = true;
          Navigator.of(dialogContext).pop();
          await widget.controller.answerPermission(request, approved);
        },
      ),
    );
  }

  void _focusVoiceStage() {
    _isChatInputFocused = false;
    _keyboardFocusNode.requestFocus();
  }

  bool _isTextInputFocused() {
    if (_isChatInputFocused) {
      return true;
    }
    final primaryFocus = FocusManager.instance.primaryFocus;
    final focusContext = primaryFocus?.context;
    if (focusContext == null) {
      return false;
    }
    if (focusContext.widget is EditableText ||
        focusContext.widget is TextField) {
      return true;
    }
    if (focusContext.findAncestorWidgetOfExactType<EditableText>() != null ||
        focusContext.findAncestorWidgetOfExactType<TextField>() != null ||
        focusContext.findAncestorStateOfType<EditableTextState>() != null) {
      return true;
    }
    return false;
  }

  bool _executeShortcutKey(LogicalKeyboardKey logicalKey) {
    // If user is recording a new key for a frontend shortcut:
    final recordingAction = widget.controller.recordingShortcutAction;
    if (recordingAction != null) {
      if (FrontendShortcutsConfig.isModifierKey(logicalKey)) {
        return true;
      }
      widget.controller.updateShortcut(recordingAction, logicalKey);
      return true;
    }

    // Do not fire main screen shortcuts when a modal dialog is open on top
    if (mounted && !(ModalRoute.of(context)?.isCurrent ?? true)) {
      return false;
    }

    // Ignore global shortcuts when typing inside any TextField / EditableText
    if (_isTextInputFocused()) {
      return false;
    }

    // Ignore when modifier keys (Ctrl, Alt, Cmd) are pressed
    final keyboard = HardwareKeyboard.instance;
    if (keyboard.isControlPressed ||
        keyboard.isMetaPressed ||
        keyboard.isAltPressed) {
      return false;
    }

    final shortcuts = widget.controller.shortcuts;

    if (shortcuts.matches(
      FrontendShortcutAction.toggleVoiceInteraction,
      logicalKey,
    )) {
      widget.controller.toggleVoiceInteraction();
      return true;
    }
    if (shortcuts.matches(FrontendShortcutAction.toggleMute, logicalKey)) {
      widget.controller.toggleMute();
      return true;
    }
    if (shortcuts.matches(
      FrontendShortcutAction.interruptAssistant,
      logicalKey,
    )) {
      widget.controller.interruptAssistant();
      return true;
    }
    if (shortcuts.matches(FrontendShortcutAction.reconnect, logicalKey)) {
      widget.controller.reconnect();
      return true;
    }

    return false;
  }

  bool _handleHardwareKey(KeyEvent event) {
    if (event is! KeyDownEvent) {
      return false;
    }
    return _executeShortcutKey(event.logicalKey);
  }

  KeyEventResult _handleKeyEvent(FocusNode node, KeyEvent event) {
    if (event is! KeyDownEvent) {
      return KeyEventResult.ignored;
    }
    final handled = _executeShortcutKey(event.logicalKey);
    return handled ? KeyEventResult.handled : KeyEventResult.ignored;
  }

  void _openSettingsDialog() {
    showDialog<void>(
      context: context,
      barrierDismissible: true,
      barrierColor: Colors.black.withValues(alpha: 0.65),
      builder: (ctx) => SettingsDialog(
        controller: widget.controller,
        themeController: widget.themeController,
      ),
    ).then((_) {
      if (mounted) {
        _focusVoiceStage();
      }
    });
  }

  void _openKeyboardShortcutsDialog() {
    widget.controller.cancelRecordingShortcutSilently();
    showDialog<void>(
      context: context,
      barrierDismissible: true,
      barrierColor: Colors.black.withValues(alpha: 0.65),
      builder: (ctx) => KeyboardShortcutsDialog(controller: widget.controller),
    ).then((_) {
      if (mounted) {
        _focusVoiceStage();
      }
    });
  }

  Widget _buildChatPanel(AssistantState state) => ChatPanel(
    messages: widget.controller.messages,
    assistantState: state,
    onSendMessage: widget.controller.sendTextMessage,
    onInterrupt: widget.controller.interruptAssistant,
    onClearHistory: widget.controller.clearChatHistory,
    onClosePanel: widget.controller.toggleChatPanel,
    onInputFocusChanged: (isFocused) {
      _isChatInputFocused = isFocused;
    },
    chatSessions: widget.controller.chatSessions,
    currentChatId: widget.controller.currentChatId,
    currentChatTitle: widget.controller.currentChatTitle,
    imageBaseUrl: widget.controller.backendBaseUrl,
    onCreateChat: widget.controller.createNewChat,
    onSelectChat: widget.controller.selectChat,
    onRenameChat: widget.controller.renameChat,
    onDeleteChat: widget.controller.deleteChat,
  );

  Future<void> _runWorkspacePrompt(String prompt) async {
    if (!widget.controller.isChatPanelOpen) {
      widget.controller.toggleChatPanel();
    }
    if (widget.controller.isMicActive) {
      widget.controller.toggleMute();
    }
    await widget.controller.sendTextMessage(prompt);
  }

  void _toggleChatPanel() {
    widget.controller.toggleChatPanel();
    if (widget.controller.isMicActive) {
      widget.controller.toggleMute();
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    return Focus(
      focusNode: _keyboardFocusNode,
      autofocus: true,
      onKeyEvent: _handleKeyEvent,
      child: Scaffold(
        backgroundColor: palette.background,
        body: AnimatedBuilder(
          animation: widget.controller,
          builder: (context, _) {
            final state = widget.controller.assistantState;
            final connection = widget.controller.connectionStatus;
            final isMuted = widget.controller.isMuted;
            final amplitude = widget.controller.currentAmplitude;
            final error = widget.controller.activeError;
            final tool = widget.controller.activeTool;
            final isChatOpen = widget.controller.isChatPanelOpen;
            final screenWidth = MediaQuery.sizeOf(context).width;
            final compactSidebar = screenWidth < 980 || !_sidebarExpanded;
            final showChatPanel = isChatOpen && screenWidth >= 760;
            final chatTakesWorkspace = isChatOpen && screenWidth < 760;
            final shortcuts = widget.controller.shortcuts;

            final toggleVoiceKeyLabel = shortcuts.labelFor(
              FrontendShortcutAction.toggleVoiceInteraction,
            );
            final muteKeyLabel = shortcuts.labelFor(
              FrontendShortcutAction.toggleMute,
            );
            final interruptKeyLabel = shortcuts.labelFor(
              FrontendShortcutAction.interruptAssistant,
            );

            String titleText = state.displayLabel;
            String subtitleText = state.subtitleHint;

            if (state == AssistantState.speaking) {
              titleText = 'Speaking';
              subtitleText =
                  'Press $interruptKeyLabel or click the orb to interrupt';
            } else if (state == AssistantState.thinking) {
              titleText = 'Thinking';
              subtitleText = tool != null
                  ? tool.statusText
                  : 'Galaxy AI is reasoning...';
            } else if (state == AssistantState.writing) {
              titleText = 'Writing response';
              subtitleText = 'Press $interruptKeyLabel or click the orb to stop';
            } else if (state == AssistantState.recognizing) {
              titleText = 'Recognizing';
              subtitleText = 'Transcribing your recording with the backend...';
            } else if (state == AssistantState.listening) {
              subtitleText = isMuted
                  ? 'Click the orb or press $toggleVoiceKeyLabel to unmute microphone'
                  : 'Speak naturally or open Chat from the sidebar';
            }

            return Row(
              children: [
                WorkspaceSidebar(
                  selected: _selectedSection,
                  compact: compactSidebar,
                  chatOpen: isChatOpen,
                  onSelect: (section) {
                    setState(() => _selectedSection = section);
                    if (section == WorkspaceSection.images) {
                      unawaited(widget.controller.fetchGeneratedImages());
                    }
                  },
                  onChat: () {
                    _toggleChatPanel();
                  },
                  onSettings: _openSettingsDialog,
                  onToggleCollapse: () =>
                      setState(() => _sidebarExpanded = !_sidebarExpanded),
                ),
                // On narrow windows the conversation takes the workspace;
                // wide windows keep it in a right-side panel.
                Expanded(
                  child: chatTakesWorkspace
                      ? _buildChatPanel(state)
                      : _selectedSection == WorkspaceSection.voice
                      ? GestureDetector(
                          behavior: HitTestBehavior.translucent,
                          onTap: _focusVoiceStage,
                          child: LayoutBuilder(
                            builder: (context, constraints) {
                              final stageHeight = constraints.maxHeight;
                              final compact = constraints.maxWidth < 620;
                              final orbSize = (stageHeight * 0.32).clamp(
                                compact ? 104.0 : 140.0,
                                240.0,
                              );
                              final waveWidth = (constraints.maxWidth * 0.42)
                                  .clamp(compact ? 120.0 : 200.0, 360.0);

                              return Container(
                                decoration: BoxDecoration(
                                  gradient: RadialGradient(
                                    center: Alignment(0, -0.1),
                                    radius: 0.85,
                                    colors: [palette.panel, palette.background],
                                  ),
                                ),
                                padding: EdgeInsets.symmetric(
                                  horizontal: compact ? 14 : 32,
                                  vertical: compact ? 12 : 24,
                                ),
                                child: Column(
                                  children: [
                                    // Header
                                    VoiceStageHeader(
                                      isChatPanelOpen: isChatOpen,
                                      messageCount:
                                          widget.controller.messages.length,
                                      connectionStatus: connection,
                                      onToggleChat: _toggleChatPanel,
                                      onOpenSettings: _openSettingsDialog,
                                      onReconnect: widget.controller.reconnect,
                                    ),

                                    // Center AI Orb & Waveform
                                    Expanded(
                                      child: Center(
                                        child: SingleChildScrollView(
                                          physics:
                                              const NeverScrollableScrollPhysics(),
                                          child: Column(
                                            mainAxisSize: MainAxisSize.min,
                                            children: [
                                              AIOrb(
                                                state: state,
                                                amplitude: amplitude,
                                                spectrum: widget
                                                    .controller
                                                    .playbackSpectrum,
                                                amplitudeHistory: widget
                                                    .controller
                                                    .amplitudeHistory,
                                                isMuted: isMuted,
                                                size: orbSize,
                                                onTap: widget
                                                    .controller
                                                    .toggleVoiceInteraction,
                                              ),
                                              const SizedBox(height: 18),
                                              WaveformVisualizer(
                                                state: state,
                                                amplitude: amplitude,
                                                spectrum: widget
                                                    .controller
                                                    .playbackSpectrum,
                                                amplitudeHistory: widget
                                                    .controller
                                                    .amplitudeHistory,
                                                isMuted: isMuted,
                                                width: waveWidth,
                                                height: 52,
                                              ),
                                              const SizedBox(height: 18),
                                              Text(
                                                titleText,
                                                style: const TextStyle(
                                                  fontSize: 16,
                                                  fontWeight: FontWeight.w600,
                                                  color: Color(0xFFF1F5F9),
                                                ),
                                              ),
                                              const SizedBox(height: 6),
                                              Text(
                                                subtitleText,
                                                textAlign: TextAlign.center,
                                                style: const TextStyle(
                                                  fontSize: 12.5,
                                                  color: Color(0xFF64748B),
                                                ),
                                              ),
                                              if (tool != null &&
                                                  (tool.isActive ||
                                                      tool.sourceDomains.isNotEmpty)) ...[
                                                const SizedBox(height: 14),
                                                ToolActivityIndicator(
                                                  toolActivity: tool,
                                                ),
                                              ],
                                              if (error != null) ...[
                                                const SizedBox(height: 14),
                                                ErrorBanner(
                                                  error: error,
                                                  onRetry: widget
                                                      .controller
                                                      .reconnect,
                                                  onDismiss: widget
                                                      .controller
                                                      .dismissError,
                                                ),
                                              ],
                                            ],
                                          ),
                                        ),
                                      ),
                                    ),

                                    // Footer with Left-Bottom Settings & Shortcuts
                                    VoiceStageFooter(
                                      state: state,
                                      isMuted: isMuted,
                                      connection: connection,
                                      toggleVoiceKeyLabel: toggleVoiceKeyLabel,
                                      muteKeyLabel: muteKeyLabel,
                                      shortcuts: shortcuts,
                                      onToggleVoice: widget
                                          .controller
                                          .toggleVoiceInteraction,
                                      onToggleMute:
                                          widget.controller.toggleMute,
                                      onStopVoice:
                                          widget.controller.stopVoiceActivity,
                                      onOpenShortcutsDialog:
                                          _openKeyboardShortcutsDialog,
                                      onOpenSettings: _openSettingsDialog,
                                    ),
                                  ],
                                ),
                              );
                            },
                          ),
                        )
                      : WorkspacePage(
                          section: _selectedSection,
                          connection: connection,
                          assistantState: state,
                          activeTool: tool,
                          error: error,
                          messageCount: widget.controller.messages.length,
                          systemUsage: widget.controller.systemUsage,
                          systemLogs: widget.controller.systemLogs,
                          toolCatalog: widget.controller.toolCatalog,
                          generatedImages: widget.controller.generatedImages,
                          imageBaseUrl: widget.controller.backendBaseUrl,
                          onRefreshImages:
                              widget.controller.fetchGeneratedImages,
                          onRefreshToolCatalog:
                              widget.controller.refreshToolCatalog,
                          environmentStatus:
                              widget.controller.environmentStatus,
                          weatherSnapshot: widget.controller.weatherSnapshot,
                          ttsStatus: widget.controller.ttsStatus,
                          onRefreshTts: widget.controller.refreshTtsStatus,
                          onSaveTtsSettings:
                              widget.controller.updateTtsSettings,
                          onSaveElevenLabsKey:
                              widget.controller.updateTtsCredential,
                          onRunPrompt: _runWorkspacePrompt,
                          onReconnect: widget.controller.reconnect,
                          onRefreshWeather: widget.controller.refreshWeather,
                          onLoadWeatherLocation:
                              widget.controller.fetchWeatherLocation,
                          onSaveWeatherLocation:
                              widget.controller.saveWeatherLocation,
                          onRefreshLogs: (source) => widget.controller
                              .refreshSystemLogs(source: source),
                          onUpdateEnvironment:
                              widget.controller.updateEnvironmentValue,
                          onRevealEnvironment:
                              widget.controller.revealEnvironmentValue,
                          onRemoveEnvironment:
                              widget.controller.removeEnvironmentValue,
                          onRefreshEnvironment:
                              widget.controller.refreshEnvironmentStatus,
                          onMigrateLegacyCredentials:
                              widget.controller.migrateLegacyCredentials,
                          themeController: widget.themeController,
                          assistantController: widget.controller,
                        ),
                ),
                if (showChatPanel)
                  Row(
                    children: [
                      MouseRegion(
                        cursor: SystemMouseCursors.resizeColumn,
                        child: GestureDetector(
                          onHorizontalDragUpdate: (details) => setState(() {
                            _chatPanelWidth =
                                (_chatPanelWidth - details.delta.dx).clamp(
                                  260.0,
                                  screenWidth * .58,
                                );
                          }),
                          child: Container(
                            width: 7,
                            height: double.infinity,
                            color: palette.border.withValues(alpha: .45),
                          ),
                        ),
                      ),
                      SizedBox(
                        width: _chatPanelWidth.clamp(260.0, screenWidth * .58),
                        child: _buildChatPanel(state),
                      ),
                    ],
                  ),
              ],
            );
          },
        ),
      ),
    );
  }
}
