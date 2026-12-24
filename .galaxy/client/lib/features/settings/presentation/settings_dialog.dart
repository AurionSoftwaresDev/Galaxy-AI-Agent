import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../api/local_server_launcher.dart';
import '../../../models/assistant_state.dart';
import '../../../state/assistant_controller.dart';
import '../../../theme/galaxy_theme.dart';
import '../../workspace/style_studio_page.dart';
import 'components/server_endpoint_card.dart';
import 'components/speech_language_card.dart';
import 'components/shortcut_row_item.dart';
import 'components/temperature_slider_card.dart';
import 'components/voice_prompt_test_card.dart';

/// Minimal dark glassmorphic dialog for configuring backend `/settings/*` endpoints
/// and frontend shortcuts.
class SettingsDialog extends StatefulWidget {
  final AssistantController controller;
  final GalaxyThemeController themeController;

  const SettingsDialog({
    super.key,
    required this.controller,
    required this.themeController,
  });

  @override
  State<SettingsDialog> createState() => _SettingsDialogState();
}

class _SettingsDialogState extends State<SettingsDialog> {
  late final TextEditingController _baseUrlController;
  late final TextEditingController _voicePromptController;
  final FocusNode _shortcutFocusNode = FocusNode();
  late double _temperature;
  bool _isStartingServer = false;
  bool _isTerminatingServer = false;
  String? _serverActionFeedback;

  @override
  void initState() {
    super.initState();
    _baseUrlController = TextEditingController(
      text: widget.controller.backendBaseUrl,
    );
    _voicePromptController = TextEditingController();
    _temperature = widget.controller.settings.temperature;
    widget.controller.refreshSpeechLanguage();
    HardwareKeyboard.instance.addHandler(_handleHardwareKey);
  }

  @override
  void dispose() {
    HardwareKeyboard.instance.removeHandler(_handleHardwareKey);
    widget.controller.setRecordingShortcutAction(null, notify: false);
    _shortcutFocusNode.dispose();
    _baseUrlController.dispose();
    _voicePromptController.dispose();
    super.dispose();
  }

  bool _handleHardwareKey(KeyEvent event) {
    final recording = widget.controller.recordingShortcutAction;
    if (recording == null) {
      return false;
    }
    if (event is KeyDownEvent) {
      if (!FrontendShortcutsConfig.isModifierKey(event.logicalKey)) {
        widget.controller.updateShortcut(recording, event.logicalKey);
        if (mounted) {
          setState(() {});
        }
      }
    }
    return true;
  }

  KeyEventResult _handleDialogKeyEvent(FocusNode node, KeyEvent event) {
    final recording = widget.controller.recordingShortcutAction;
    if (recording == null) {
      return KeyEventResult.ignored;
    }
    if (event is KeyDownEvent &&
        !FrontendShortcutsConfig.isModifierKey(event.logicalKey)) {
      widget.controller.updateShortcut(recording, event.logicalKey);
      if (mounted) {
        setState(() {});
      }
    }
    return KeyEventResult.handled;
  }

  Future<void> _handleTemperatureCommitted(double value) async {
    await widget.controller.changeTemperature(value);
  }

  Future<void> _handleSendPrompt() async {
    final text = _voicePromptController.text.trim();
    if (text.isEmpty) return;
    _voicePromptController.clear();
    Navigator.of(context).pop();
    await widget.controller.sendVoicePrompt(text);
  }

  Future<void> _handleStartServer() async {
    if (_isStartingServer || _isTerminatingServer) return;
    setState(() {
      _isStartingServer = true;
      _serverActionFeedback = null;
    });

    final success = await widget.controller.startDesktopServer();

    if (mounted) {
      setState(() {
        _isStartingServer = false;
        _serverActionFeedback = success
            ? 'Server is running in the background and connected.'
            : 'Could not start the local server. Put the server runtime in a “server” folder beside the desktop app, then try again.';
      });
    }
  }

  Future<void> _handleTerminateServer() async {
    if (_isTerminatingServer) return;
    setState(() {
      _isTerminatingServer = true;
      _serverActionFeedback = null;
    });

    final success = await widget.controller.disconnectDesktopServer();

    if (mounted) {
      setState(() {
        _isTerminatingServer = false;
        _serverActionFeedback = success
            ? 'Server termination requested.'
            : 'Could not reach the server. It may already be stopped.';
      });
    }
  }

  Future<void> _handleOpenCli() async {
    final error = await LocalServerLauncher.openCli();
    if (!mounted || error == null) return;
    setState(() => _serverActionFeedback = error);
  }

  Widget _responsivePair(
    BuildContext context, {
    required Widget first,
    required Widget second,
  }) {
    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth < 780) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [first, const SizedBox(height: 14), second],
          );
        }
        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: first),
            const SizedBox(width: 16),
            Expanded(child: second),
          ],
        );
      },
    );
  }

  Widget _sectionHeading({
    required IconData icon,
    required String title,
    required String subtitle,
    required String badge,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: Row(
      children: [
        Container(
          width: 34,
          height: 34,
          decoration: BoxDecoration(
            color: const Color(0xFF22D3EE).withValues(alpha: .1),
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: const Color(0xFF22D3EE).withValues(alpha: .18),
            ),
          ),
          child: Icon(icon, color: const Color(0xFF22D3EE), size: 17),
        ),
        const SizedBox(width: 11),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  color: Color(0xFFF1F5F9),
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                subtitle,
                style: const TextStyle(
                  color: Color(0xFF8492A8),
                  fontSize: 10.5,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(width: 10),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
          decoration: BoxDecoration(
            color: const Color(0xFF111827),
            borderRadius: BorderRadius.circular(99),
            border: Border.all(color: const Color(0xFF26364C)),
          ),
          child: Text(
            badge,
            style: const TextStyle(
              color: Color(0xFF94A3B8),
              fontSize: 8.5,
              fontWeight: FontWeight.w800,
              letterSpacing: .6,
            ),
          ),
        ),
      ],
    ),
  );

  Widget _settingsPanel({required Widget child}) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: const Color(0xFF0B101A),
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: const Color(0xFF202D40)),
    ),
    child: child,
  );

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: !widget.controller.isRecordingShortcut,
      child: Focus(
        focusNode: _shortcutFocusNode,
        autofocus: true,
        onKeyEvent: _handleDialogKeyEvent,
        child: Dialog(
          insetPadding: const EdgeInsets.all(10),
          backgroundColor: const Color(0xFF0B0E17),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
            side: const BorderSide(color: Color(0xFF1E293B)),
          ),
          child: SizedBox(
            width: MediaQuery.sizeOf(context).width * .98,
            height: MediaQuery.sizeOf(context).height * .96,
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 20),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 1120),
                  child: AnimatedBuilder(
                    animation: widget.controller,
                    builder: (context, _) {
                      final shortcuts = widget.controller.shortcuts;
                      final recordingAction =
                          widget.controller.recordingShortcutAction;

                      return Column(
                        mainAxisSize: MainAxisSize.min,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          // Dialog Header
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              const Text(
                                'Settings',
                                style: TextStyle(
                                  fontSize: 19,
                                  fontWeight: FontWeight.w700,
                                  color: Color(0xFFF8FAFC),
                                ),
                              ),
                              IconButton(
                                onPressed: () => Navigator.of(context).pop(),
                                icon: const Icon(
                                  Icons.close_rounded,
                                  size: 18,
                                  color: Color(0xFF64748B),
                                ),
                                padding: EdgeInsets.zero,
                                constraints: const BoxConstraints(
                                  minWidth: 28,
                                  minHeight: 28,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 18),

                          _sectionHeading(
                            icon: Icons.dns_rounded,
                            title: 'Connection',
                            subtitle:
                                'Backend address and local server controls',
                            badge: 'SERVER',
                          ),
                          ServerEndpointCard(
                            baseUrlController: _baseUrlController,
                            connectionStatus:
                                widget.controller.connectionStatus,
                            isStarting: _isStartingServer,
                            isTerminating: _isTerminatingServer,
                            serverActionFeedback: _serverActionFeedback,
                            runtimeAvailable: LocalServerLauncher.isAvailable,
                            onConnect: () {
                              widget.controller.updateBackendBaseUrl(
                                _baseUrlController.text,
                              );
                            },
                            onStart: _handleStartServer,
                            onTerminate: _handleTerminateServer,
                            onOpenCli: _handleOpenCli,
                          ),
                          const SizedBox(height: 20),

                          _sectionHeading(
                            icon: Icons.tune_rounded,
                            title: 'Model & language',
                            subtitle:
                                'Tune responses and microphone recognition',
                            badge: 'AGENT',
                          ),
                          _responsivePair(
                            context,
                            first: _settingsPanel(
                              child: TemperatureSliderCard(
                                temperature: _temperature,
                                onChanged: (val) =>
                                    setState(() => _temperature = val),
                                onChangeEnd: _handleTemperatureCommitted,
                              ),
                            ),
                            second: SpeechLanguageCard(
                              controller: widget.controller,
                            ),
                          ),
                          const SizedBox(height: 16),

                          _sectionHeading(
                            icon: Icons.keyboard_voice_rounded,
                            title: 'Voice & shortcuts',
                            subtitle: 'Send a quick prompt or adjust keyboard controls',
                            badge: 'INPUT',
                          ),
                          _responsivePair(
                            context,
                            first: _settingsPanel(
                              child: VoicePromptTestCard(
                                voicePromptController: _voicePromptController,
                                onSend: _handleSendPrompt,
                              ),
                            ),
                            second: Container(
                              padding: const EdgeInsets.all(14),
                              decoration: BoxDecoration(
                                color: const Color(0xFF080B12),
                                borderRadius: BorderRadius.circular(10),
                                border: Border.all(
                                  color: const Color(0xFF1E293B),
                                ),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    mainAxisAlignment:
                                        MainAxisAlignment.spaceBetween,
                                    children: [
                                      const Row(
                                        children: [
                                          Icon(
                                            Icons.keyboard_command_key_rounded,
                                            size: 14,
                                            color: Color(0xFF22D3EE),
                                          ),
                                          SizedBox(width: 6),
                                          Text(
                                            'Keyboard Shortcuts (Frontend)',
                                            style: TextStyle(
                                              fontSize: 12.5,
                                              fontWeight: FontWeight.w600,
                                              color: Color(0xFFF1F5F9),
                                            ),
                                          ),
                                        ],
                                      ),
                                      InkWell(
                                        canRequestFocus: false,
                                        onTap: () {
                                          widget.controller
                                              .resetShortcutsToDefault();
                                          setState(() {});
                                        },
                                        borderRadius: BorderRadius.circular(6),
                                        child: const Padding(
                                          padding: EdgeInsets.symmetric(
                                            horizontal: 8,
                                            vertical: 4,
                                          ),
                                          child: Text(
                                            'Reset Defaults',
                                            style: TextStyle(
                                              fontSize: 11,
                                              color: Color(0xFF22D3EE),
                                            ),
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 12),
                                  for (final action
                                      in FrontendShortcutAction.values)
                                    Padding(
                                      padding: const EdgeInsets.only(bottom: 8),
                                      child: ShortcutRowItem(
                                        action: action,
                                        shortcuts: shortcuts,
                                        isRecording: recordingAction == action,
                                        onTap: () {
                                          final nextAction =
                                              recordingAction == action
                                              ? null
                                              : action;
                                          widget.controller
                                              .setRecordingShortcutAction(
                                                nextAction,
                                              );
                                          if (nextAction != null) {
                                            _shortcutFocusNode.requestFocus();
                                          }
                                          setState(() {});
                                        },
                                        onKeySelected: (key) {
                                          widget.controller.updateShortcut(
                                            action,
                                            key,
                                          );
                                          setState(() {});
                                        },
                                        onCancel: () {
                                          widget.controller
                                              .setRecordingShortcutAction(null);
                                          setState(() {});
                                        },
                                      ),
                                    ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(height: 18),
                          Container(
                            decoration: BoxDecoration(
                              color: const Color(0xFF080B12),
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(
                                color: const Color(0xFF1E293B),
                              ),
                            ),
                            child: Theme(
                              data: Theme.of(context).copyWith(
                                dividerColor: Colors.transparent,
                                expansionTileTheme:
                                    const ExpansionTileThemeData(
                                      iconColor: Color(0xFF22D3EE),
                                      collapsedIconColor: Color(0xFF94A3B8),
                                    ),
                              ),
                              child: ExpansionTile(
                                leading: const Icon(
                                  Icons.palette_rounded,
                                  color: Color(0xFF22D3EE),
                                ),
                                title: const Text(
                                  'Appearance',
                                  style: TextStyle(
                                    color: Color(0xFFF1F5F9),
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                                subtitle: const Text(
                                  'Themes and Style Studio',
                                  style: TextStyle(
                                    color: Color(0xFF64748B),
                                    fontSize: 11,
                                  ),
                                ),
                                childrenPadding: const EdgeInsets.fromLTRB(
                                  16,
                                  0,
                                  16,
                                  16,
                                ),
                                children: [
                                  StyleStudioPage(
                                    controller: widget.themeController,
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                      );
                    },
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
