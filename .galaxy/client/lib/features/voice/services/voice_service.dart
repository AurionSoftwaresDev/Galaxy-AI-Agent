import 'dart:async';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:record/record.dart';

import '../../../models/assistant_state.dart';

/// Captures a WAV utterance and reports real microphone amplitude for the UI.
class VoiceService {
  final AudioRecorder _recorder = AudioRecorder();
  final StreamController<double> _amplitudeController =
      StreamController<double>.broadcast();
  final StreamController<String> _recognizedSpeechController =
      StreamController<String>.broadcast();
  final StreamController<void> _speakingCompletedController =
      StreamController<void>.broadcast();
  final StreamController<AssistantError> _errorController =
      StreamController<AssistantError>.broadcast();

  StreamSubscription<Amplitude>? _meteringSubscription;
  Timer? _meteringTimer;
  bool _isInitialized = false;
  bool _isCapturing = false;
  bool _isMuted = false;
  double _externalAmplitude = 0;
  double _smoothedAmplitude = 0;
  List<double> _playbackSpectrum = const [];
  final List<double> _amplitudeHistory = List<double>.filled(48, 0);
  AssistantState _activeMode = AssistantState.disconnected;

  bool get isInitialized => _isInitialized;
  bool get isCapturing => _isCapturing;
  bool get isMuted => _isMuted;
  List<double> get playbackSpectrum => _playbackSpectrum;
  List<double> get amplitudeHistory => List.unmodifiable(_amplitudeHistory);
  Stream<double> get amplitudeStream => _amplitudeController.stream;
  Stream<String> get recognizedSpeechStream =>
      _recognizedSpeechController.stream;
  Stream<void> get speakingCompletedStream =>
      _speakingCompletedController.stream;
  Stream<void> get speakingDoneStream => speakingCompletedStream;
  Stream<AssistantError> get errorStream => _errorController.stream;

  Future<bool> initialize() async {
    try {
      // record 6.2.1 does not expose a microphone permission check on Windows
      // or Linux. Those systems enforce access at the OS/audio-service level;
      // start() below reports an actionable error if capture is unavailable.
      _isInitialized = switch (defaultTargetPlatform) {
        TargetPlatform.windows || TargetPlatform.linux => true,
        _ => await _recorder.hasPermission(),
      };
      if (!_isInitialized) {
        _emitAudioError(_microphonePermissionHint);
      }
      return _isInitialized;
    } catch (_) {
      _isInitialized = false;
      _emitAudioError('Microphone is unavailable. Check device permissions.');
      return false;
    }
  }

  Future<void> startListening() async {
    if (_isMuted || _isCapturing) return;
    if (!_isInitialized && !await initialize()) return;
    try {
      final filePath =
          '${Directory.systemTemp.path}${Platform.pathSeparator}'
          'galaxy_voice_${DateTime.now().microsecondsSinceEpoch}.wav';
      await _recorder.start(
        const RecordConfig(
          encoder: AudioEncoder.wav,
          sampleRate: 16000,
          numChannels: 1,
          // Preserve real loudness changes for the live meter. Automatic gain
          // control can normalize quiet and loud speech to a similar level.
          autoGain: false,
          echoCancel: true,
          noiseSuppress: true,
        ),
        path: filePath,
      );
      _isCapturing = true;
      _activeMode = AssistantState.listening;
      await _meteringSubscription?.cancel();
      _meteringSubscription = _recorder
          .onAmplitudeChanged(const Duration(milliseconds: 50))
          .listen((level) {
            // record reports dBFS. Convert to normalized linear RMS so the
            // visual meter preserves quiet-to-loud differences.
            final dbfs = level.current.clamp(-72.0, 0.0).toDouble();
            final linearRms = math.pow(10.0, dbfs / 20).toDouble();
            _externalAmplitude = (linearRms * 3.2).clamp(0.0, 1.0).toDouble();
          });
      _startMeteringLoop();
    } catch (_) {
      _isCapturing = false;
      _emitAudioError(_recordingSetupHint);
    }
  }

  Future<Uint8List?> stopAndGetRecording() async {
    if (!_isCapturing) return null;
    _isCapturing = false;
    await _meteringSubscription?.cancel();
    _meteringSubscription = null;
    try {
      final filePath = await _recorder.stop();
      if (filePath == null) return null;
      final audioFile = File(filePath);
      final bytes = await audioFile.readAsBytes();
      await audioFile.delete().catchError((_) => audioFile);
      return bytes;
    } catch (_) {
      _emitAudioError('Could not read the microphone recording.');
      return null;
    }
  }

  Future<void> cancelRecording() async {
    if (!_isCapturing) return;
    _isCapturing = false;
    await _meteringSubscription?.cancel();
    _meteringSubscription = null;
    try {
      final filePath = await _recorder.stop();
      if (filePath != null) {
        await File(filePath).delete().catchError((_) => File(filePath));
      }
    } catch (_) {
      // A device may already have stopped recording.
    }
    _externalAmplitude = 0;
  }

  Future<void> stopListening() => cancelRecording();

  void setMuted(bool muted) {
    _isMuted = muted;
    if (muted) _externalAmplitude = 0;
  }

  void syncAssistantState(AssistantState state) {
    _activeMode = state;
    if (state != AssistantState.listening && state != AssistantState.speaking) {
      _externalAmplitude = 0;
    }
  }

  void onBackendStreamDone() {
    _externalAmplitude = 0;
    if (!_speakingCompletedController.isClosed) {
      _speakingCompletedController.add(null);
    }
  }

  void submitRecognizedUtterance(String utterance) {
    final trimmed = utterance.trim();
    if (trimmed.isNotEmpty && !_recognizedSpeechController.isClosed) {
      _recognizedSpeechController.add(trimmed);
    }
  }

  void pushRealtimeAmplitude(double level) {
    _externalAmplitude = level.clamp(0.0, 1.0);
  }

  void pushRealtimeSpectrum(Iterable<num> values) {
    _playbackSpectrum = values
        .map((value) => value.toDouble().clamp(0.0, 1.0).toDouble())
        .toList(growable: false);
  }

  void _startMeteringLoop() {
    _meteringTimer?.cancel();
    _meteringTimer = Timer.periodic(const Duration(milliseconds: 32), (_) {
      final target =
          _activeMode == AssistantState.listening && !_isMuted && _isCapturing
          ? _externalAmplitude
          : _activeMode == AssistantState.speaking
          ? _externalAmplitude
          : 0.0;
      final smoothing = target > _smoothedAmplitude ? 0.52 : 0.19;
      _smoothedAmplitude += (target - _smoothedAmplitude) * smoothing;
      for (var index = 0; index < _amplitudeHistory.length - 1; index++) {
        _amplitudeHistory[index] = _amplitudeHistory[index + 1];
      }
      _amplitudeHistory.last = _smoothedAmplitude.clamp(0.0, 1.0).toDouble();
      if (!_amplitudeController.isClosed) {
        _amplitudeController.add(_amplitudeHistory.last);
      }
    });
  }

  void _emitAudioError(String message) {
    if (_errorController.isClosed) return;
    _errorController.add(
      AssistantError(
        type: AssistantErrorType.microphoneUnavailable,
        userMessage: message,
      ),
    );
  }

  String get _microphonePermissionHint => switch (defaultTargetPlatform) {
    TargetPlatform.macOS => 'Allow microphone access in System Settings → Privacy & Security → Microphone.',
    TargetPlatform.windows => 'Enable Windows Settings → Privacy & security → Microphone → Let desktop apps access your microphone.',
    TargetPlatform.linux => 'Check your PulseAudio/PipeWire microphone input and install the Linux audio packages listed in the setup guide.',
    _ => 'Allow microphone access in your device settings to use Voice.',
  };

  String get _recordingSetupHint => switch (defaultTargetPlatform) {
    TargetPlatform.macOS => 'Could not start recording. Check microphone permission in System Settings → Privacy & Security.',
    TargetPlatform.windows => 'Could not start recording. Check Windows desktop-app microphone privacy access and the selected input device.',
    TargetPlatform.linux => 'Could not start recording. Check PulseAudio/PipeWire and install parecord, pactl, and ffmpeg.',
    _ => 'Could not start microphone recording. Check device permissions and input settings.',
  };

  Future<void> dispose() async {
    await cancelRecording();
    _meteringTimer?.cancel();
    await _meteringSubscription?.cancel();
    await _recorder.dispose();
    await _amplitudeController.close();
    await _recognizedSpeechController.close();
    await _speakingCompletedController.close();
    await _errorController.close();
  }
}
