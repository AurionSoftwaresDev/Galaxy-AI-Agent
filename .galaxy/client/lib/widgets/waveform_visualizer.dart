import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../models/assistant_state.dart';
import '../theme/galaxy_theme.dart';

/// Shows the recent measured audio-level envelope and optional PCM spectrum.
class WaveformVisualizer extends StatelessWidget {
  final AssistantState state;
  final double amplitude;
  final List<double> spectrum;
  final List<double> amplitudeHistory;
  final bool isMuted;
  final double width;
  final double height;

  const WaveformVisualizer({
    super.key,
    required this.state,
    required this.amplitude,
    this.spectrum = const [],
    this.amplitudeHistory = const [],
    required this.isMuted,
    this.width = 340,
    this.height = 56,
  });

  Color _color(GalaxyPalette palette) => switch (state) {
    AssistantState.recognizing => palette.voiceWaveEnd,
    AssistantState.thinking || AssistantState.writing => palette.voiceWaveEnd,
    AssistantState.error => const Color(0xFFFF7187),
    AssistantState.connecting => palette.voiceWaveStart,
    AssistantState.disconnected ||
    AssistantState.paused => const Color(0xFF526985),
    AssistantState.listening ||
    AssistantState.speaking => palette.voiceWaveStart,
  };

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final active =
        !isMuted &&
        state != AssistantState.paused &&
        state != AssistantState.disconnected &&
        state != AssistantState.error;
    return SizedBox(
      width: width,
      height: height,
      child: CustomPaint(
        painter: _AudioEnvelopePainter(
          amplitude: active ? amplitude : 0,
          spectrum: spectrum,
          amplitudeHistory: amplitudeHistory,
          color: _color(palette),
          secondaryColor: palette.voiceWaveEnd,
          active: active,
        ),
      ),
    );
  }
}

class _AudioEnvelopePainter extends CustomPainter {
  final double amplitude;
  final List<double> spectrum;
  final List<double> amplitudeHistory;
  final Color color;
  final Color secondaryColor;
  final bool active;

  const _AudioEnvelopePainter({
    required this.amplitude,
    required this.spectrum,
    required this.amplitudeHistory,
    required this.color,
    required this.secondaryColor,
    required this.active,
  });

  double _historyAt(double position) {
    if (amplitudeHistory.isEmpty) return amplitude;
    final index = (position * (amplitudeHistory.length - 1))
        .round()
        .clamp(0, amplitudeHistory.length - 1)
        .toInt();
    return amplitudeHistory[index].clamp(0.0, 1.0).toDouble();
  }

  @override
  void paint(Canvas canvas, Size size) {
    if (size.isEmpty) return;
    final centerY = size.height / 2;
    final bounds = Offset.zero & size;
    final capsule = RRect.fromRectAndRadius(
      bounds.deflate(1),
      Radius.circular(size.height / 2),
    );
    canvas.drawRRect(
      capsule,
      Paint()..color = color.withValues(alpha: active ? 0.035 : 0.018),
    );
    canvas.drawRRect(
      capsule,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1
        ..color = color.withValues(alpha: active ? 0.13 : 0.055),
    );

    final backgroundGlow = Paint()
      ..shader =
          RadialGradient(
            colors: [
              color.withValues(alpha: active ? 0.105 : 0.02),
              color.withValues(alpha: 0),
            ],
          ).createShader(
            Rect.fromCenter(
              center: Offset(size.width / 2, centerY),
              width: size.width * 0.8,
              height: size.height * 1.6,
            ),
          );
    canvas.drawRect(bounds, backgroundGlow);

    final sidePadding = size.width * 0.07;
    final count = amplitudeHistory.isEmpty
        ? 48
        : math.min(64, amplitudeHistory.length * 2);
    final step = (size.width - sidePadding * 2) / (count - 1);
    final halo = Paint()
      ..strokeCap = StrokeCap.round
      ..strokeWidth = math.max(3.0, size.width / 150).toDouble();
    final signal = Paint()
      ..strokeCap = StrokeCap.round
      ..strokeWidth = math.max(1.35, size.width / 240).toDouble();
    final upperTrace = Path();
    final lowerTrace = Path();

    for (var index = 0; index < count; index++) {
      final xRatio = index / (count - 1);
      final historyLevel = _historyAt(xRatio);
      final spectrumLevel = spectrum.isEmpty
          ? 1.0
          : spectrum[(index * spectrum.length ~/ count)
                    .clamp(0, spectrum.length - 1)
                    .toInt()]
                .clamp(0.0, 1.0)
                .toDouble();
      final edgeFade = 0.52 + 0.48 * math.sin(math.pi * xRatio);
      final energy = active ? historyLevel * spectrumLevel : 0.012;
      final halfHeight = (1.1 + energy * size.height * 0.39 * edgeFade)
          .clamp(1.1, size.height * 0.43)
          .toDouble();
      final x = sidePadding + index * step;
      final top = Offset(x, centerY - halfHeight);
      final bottom = Offset(x, centerY + halfHeight);
      if (index == 0) {
        upperTrace.moveTo(top.dx, top.dy);
        lowerTrace.moveTo(bottom.dx, bottom.dy);
      } else {
        upperTrace.lineTo(top.dx, top.dy);
        lowerTrace.lineTo(bottom.dx, bottom.dy);
      }

      halo.color = color.withValues(
        alpha: active ? 0.105 + energy * 0.13 : 0.025,
      );
      signal.color = Color.lerp(
        color.withValues(alpha: active ? 0.29 : 0.1),
        Colors.white.withValues(alpha: 0.92),
        (energy * 0.58).clamp(0.0, 0.58).toDouble(),
      )!;
      canvas.drawLine(top, bottom, halo);
      canvas.drawLine(top, bottom, signal);
    }

    final tracePaint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 0.8
      ..strokeCap = StrokeCap.round
      ..shader = LinearGradient(
        colors: [
          color.withValues(alpha: 0),
          secondaryColor.withValues(alpha: active ? 0.48 : 0.12),
          Colors.white.withValues(alpha: active ? 0.62 : 0.14),
          secondaryColor.withValues(alpha: active ? 0.48 : 0.12),
          color.withValues(alpha: 0),
        ],
      ).createShader(bounds);
    canvas.drawPath(upperTrace, tracePaint);
    canvas.drawPath(lowerTrace, tracePaint);
  }

  @override
  bool shouldRepaint(covariant _AudioEnvelopePainter oldDelegate) =>
      oldDelegate.amplitude != amplitude ||
      !identical(oldDelegate.spectrum, spectrum) ||
      !identical(oldDelegate.amplitudeHistory, amplitudeHistory) ||
      oldDelegate.color != color ||
      oldDelegate.secondaryColor != secondaryColor ||
      oldDelegate.active != active;
}
