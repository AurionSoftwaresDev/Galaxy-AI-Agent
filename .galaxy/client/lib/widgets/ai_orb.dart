import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../models/assistant_state.dart';
import '../theme/galaxy_theme.dart';

/// A mathematically rendered, audio-reactive holographic assistant core.
/// Every layer is vector painted so it stays sharp at any display density.
class AIOrb extends StatefulWidget {
  final AssistantState state;
  final double amplitude;
  final List<double> spectrum;
  final List<double> amplitudeHistory;
  final bool isMuted;
  final double size;
  final VoidCallback onTap;

  const AIOrb({
    super.key,
    required this.state,
    required this.amplitude,
    this.spectrum = const [],
    this.amplitudeHistory = const [],
    required this.isMuted,
    required this.size,
    required this.onTap,
  });

  @override
  State<AIOrb> createState() => _AIOrbState();
}

class _AIOrbState extends State<AIOrb> with TickerProviderStateMixin {
  late final AnimationController _breathing = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 4200),
  )..repeat(reverse: true);
  late final AnimationController _rotation = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 18000),
  )..repeat();
  late final AnimationController _pulse = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 2200),
  )..repeat(reverse: true);
  bool _hovered = false;

  @override
  void initState() {
    super.initState();
    _syncMotion();
  }

  @override
  void didUpdateWidget(covariant AIOrb oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.state != widget.state ||
        oldWidget.isMuted != widget.isMuted) {
      _syncMotion();
    }
  }

  void _syncMotion() {
    final duration = switch (widget.state) {
      AssistantState.thinking => const Duration(milliseconds: 6200),
      AssistantState.writing => const Duration(milliseconds: 5600),
      AssistantState.speaking => const Duration(milliseconds: 10000),
      AssistantState.recognizing => const Duration(milliseconds: 13000),
      AssistantState.connecting => const Duration(milliseconds: 8000),
      AssistantState.error => const Duration(milliseconds: 26000),
      AssistantState.paused ||
      AssistantState.disconnected => const Duration(milliseconds: 40000),
      AssistantState.listening => const Duration(milliseconds: 22000),
    };
    _rotation.duration = duration;
    _rotation.repeat();
  }

  Color _primaryColor(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    if ((widget.isMuted || widget.state == AssistantState.paused) &&
        widget.state == AssistantState.listening) {
      return const Color(0xFF64748B);
    }
    return switch (widget.state) {
      AssistantState.disconnected ||
      AssistantState.paused => const Color(0xFF52647C),
      AssistantState.connecting => const Color(0xFF62CFFF),
      AssistantState.recognizing => const Color(0xFFFFD36B),
      AssistantState.thinking || AssistantState.writing => const Color(0xFFA99DFF),
      AssistantState.error => const Color(0xFFFF7187),
      AssistantState.listening || AssistantState.speaking => palette.accent,
    };
  }

  Color _secondaryColor(BuildContext context) => switch (widget.state) {
    AssistantState.disconnected ||
    AssistantState.paused => const Color(0xFF27374C),
    AssistantState.connecting => const Color(0xFF238FCB),
    AssistantState.recognizing => const Color(0xFFF4A43A),
    AssistantState.thinking || AssistantState.writing => const Color(0xFF5D5EEB),
    AssistantState.error => const Color(0xFFDA3F68),
    AssistantState.listening || AssistantState.speaking => Theme.of(
      context,
    ).extension<GalaxyPalette>()!.accentSecondary,
  };

  @override
  void dispose() {
    _breathing.dispose();
    _rotation.dispose();
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final primary = _primaryColor(context);
    final secondary = _secondaryColor(context);
    final energy = widget.amplitude.clamp(0.0, 1.0).toDouble();
    final isLive =
        widget.state == AssistantState.listening ||
        widget.state == AssistantState.speaking;

    return Semantics(
      button: true,
      label: 'Voice assistant, ${widget.state.displayLabel}',
      child: MouseRegion(
        cursor: SystemMouseCursors.click,
        onEnter: (_) => setState(() => _hovered = true),
        onExit: (_) => setState(() => _hovered = false),
        child: GestureDetector(
          onTap: widget.onTap,
          child: AnimatedBuilder(
            animation: Listenable.merge([_breathing, _rotation, _pulse]),
            builder: (context, _) {
              final breath = Curves.easeInOutSine.transform(_breathing.value);
              final pulse = Curves.easeInOutCubic.transform(_pulse.value);
              final stateMotion = widget.state == AssistantState.speaking
                  ? pulse * 0.018 + energy * 0.055
                  : widget.state == AssistantState.listening && !widget.isMuted
                  ? energy * 0.095
                  : (widget.state == AssistantState.thinking ||
                        widget.state == AssistantState.writing)
                  ? pulse * 0.018
                  : 0.0;
              final scale =
                  0.992 + breath * 0.018 + stateMotion + (_hovered ? 0.012 : 0);
              return Transform.scale(
                scale: scale,
                child: SizedBox.square(
                  dimension: widget.size,
                  child: CustomPaint(
                    isComplex: true,
                    willChange: true,
                    painter: _HolographicCorePainter(
                      state: widget.state,
                      primary: primary,
                      secondary: secondary,
                      rotation: _rotation.value * math.pi * 2,
                      breath: breath,
                      pulse: pulse,
                      amplitude: energy,
                      spectrum: widget.spectrum,
                      amplitudeHistory: widget.amplitudeHistory,
                      isMuted: widget.isMuted,
                      isLive: isLive,
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ),
    );
  }
}

class _HolographicCorePainter extends CustomPainter {
  final AssistantState state;
  final Color primary;
  final Color secondary;
  final double rotation;
  final double breath;
  final double pulse;
  final double amplitude;
  final List<double> spectrum;
  final List<double> amplitudeHistory;
  final bool isMuted;
  final bool isLive;

  const _HolographicCorePainter({
    required this.state,
    required this.primary,
    required this.secondary,
    required this.rotation,
    required this.breath,
    required this.pulse,
    required this.amplitude,
    required this.spectrum,
    required this.amplitudeHistory,
    required this.isMuted,
    required this.isLive,
  });

  @override
  void paint(Canvas canvas, Size size) {
    if (size.isEmpty) return;
    final center = Offset(size.width / 2, size.height / 2);
    final unit = math.min(size.width, size.height).toDouble();
    final radius = unit * (0.255 + breath * 0.007);
    final isOffline = state == AssistantState.disconnected;
    final signal = isLive ? amplitude : 0.12 + pulse * 0.1;

    _paintAtmosphere(canvas, center, radius, signal, isOffline);
    _paintOrbitals(canvas, center, radius, isOffline);
    _paintSpectrumHalo(canvas, center, radius, isOffline);
    _paintParticles(canvas, center, radius, isOffline);
    _paintSphere(canvas, center, radius, isOffline);
  }

  void _paintAtmosphere(
    Canvas canvas,
    Offset center,
    double radius,
    double signal,
    bool isOffline,
  ) {
    final rect = Rect.fromCircle(center: center, radius: radius * 2.16);
    canvas.drawCircle(
      center,
      radius * 2.16,
      Paint()
        ..shader = RadialGradient(
          colors: [
            primary.withValues(alpha: isOffline ? 0.055 : 0.10 + signal * 0.08),
            secondary.withValues(alpha: isOffline ? 0.018 : 0.052),
            Colors.transparent,
          ],
          stops: const [0, 0.54, 1],
        ).createShader(rect),
    );
    for (var ring = 0; ring < 3; ring++) {
      final ringRadius = radius * (1.53 + ring * 0.105 + signal * 0.045);
      canvas.drawCircle(
        center,
        ringRadius,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = ring == 0 ? 1.1 : 0.65
          ..color = primary.withValues(
            alpha: (isOffline ? 0.045 : 0.08 - ring * 0.018),
          ),
      );
    }
  }

  void _paintOrbitals(
    Canvas canvas,
    Offset center,
    double radius,
    bool isOffline,
  ) {
    final orbitRadius = radius * 1.48;
    final orbitals = [
      (rotation * 0.42, 0.36, 0.26, 0.72),
      (-rotation * 0.31 + 0.8, 0.23, 0.43, 0.48),
      (rotation * 0.19 + 2.1, 0.16, 0.52, 0.33),
    ];
    for (var index = 0; index < orbitals.length; index++) {
      final orbital = orbitals[index];
      final rect = Rect.fromCenter(
        center: center,
        width: orbitRadius * 2,
        height: orbitRadius * 2 * orbital.$2,
      );
      canvas.save();
      canvas.translate(center.dx, center.dy);
      canvas.rotate(orbital.$1);
      final localRect = rect.shift(Offset(-center.dx, -center.dy));
      final opacity = isOffline ? 0.11 : orbital.$4;
      canvas.drawOval(
        localRect,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = index == 0 ? 1.05 : 0.72
          ..shader = SweepGradient(
            colors: [
              Colors.transparent,
              primary.withValues(alpha: opacity * 0.25),
              secondary.withValues(alpha: opacity),
              Colors.white.withValues(alpha: opacity * 0.72),
              Colors.transparent,
            ],
            stops: const [0, 0.31, 0.56, 0.69, 1],
            transform: GradientRotation(orbital.$1),
          ).createShader(localRect),
      );
      final pointAngle = rotation * orbital.$3 + index * 2.05;
      final point = Offset(
        orbitRadius * math.cos(pointAngle),
        orbitRadius * orbital.$2 * math.sin(pointAngle),
      );
      final dotRadius = index == 0 ? 2.25 : 1.55;
      canvas.drawCircle(
        point,
        dotRadius * 3,
        Paint()..color = primary.withValues(alpha: opacity * 0.2),
      );
      canvas.drawCircle(
        point,
        dotRadius,
        Paint()..color = Colors.white.withValues(alpha: opacity),
      );
      canvas.restore();
    }
  }

  void _paintSpectrumHalo(
    Canvas canvas,
    Offset center,
    double radius,
    bool isOffline,
  ) {
    const count = 112;
    final ringRadius = radius * 1.29;
    final activeSignal = isOffline || isMuted ? 0.025 : 1.0;
    final halo = Paint()
      ..strokeCap = StrokeCap.round
      ..strokeWidth = 3.1
      ..color = primary.withValues(alpha: isOffline ? 0.04 : 0.12);
    final filament = Paint()..strokeCap = StrokeCap.round;
    for (var index = 0; index < count; index++) {
      final angle = (index / count) * math.pi * 2 + rotation * 0.08;
      final energy = spectrum.isEmpty
          ? amplitudeHistory.isEmpty
                ? amplitude
                : amplitudeHistory[(index * amplitudeHistory.length ~/ count)
                      .clamp(0, amplitudeHistory.length - 1)
                      .toInt()]
          : spectrum[(index * spectrum.length ~/ count)
                    .clamp(0, spectrum.length - 1)
                    .toInt()]
                .clamp(0.025, 1.0)
                .toDouble();
      final measuredEnergy = energy.clamp(0.0, 1.0).toDouble();
      final length = radius * (0.012 + measuredEnergy * activeSignal * 0.34);
      final inner = ringRadius - length * 0.38;
      final outer = ringRadius + length * 0.62;
      final start = Offset(
        center.dx + math.cos(angle) * inner,
        center.dy + math.sin(angle) * inner,
      );
      final end = Offset(
        center.dx + math.cos(angle) * outer,
        center.dy + math.sin(angle) * outer,
      );
      final opacity = isOffline
          ? 0.1
          : (0.12 + measuredEnergy * 0.72).clamp(0.0, 0.88).toDouble();
      halo.color = primary.withValues(alpha: opacity * 0.22);
      filament.color = Color.lerp(
        secondary.withValues(alpha: opacity * 0.58),
        Colors.white.withValues(alpha: opacity),
        (measuredEnergy * activeSignal * 0.42).clamp(0.0, 0.42).toDouble(),
      )!;
      canvas.drawLine(start, end, halo);
      filament.strokeWidth = index % 7 == 0 ? 1.15 : 0.7;
      canvas.drawLine(start, end, filament);
    }
  }

  void _paintParticles(
    Canvas canvas,
    Offset center,
    double radius,
    bool isOffline,
  ) {
    for (var index = 0; index < 52; index++) {
      final angle = rotation * (index.isEven ? 0.16 : -0.11) + index * 2.399963;
      final orbit = radius * (1.48 + 0.12 * math.sin(index * 1.7));
      final xScale = 0.72 + 0.25 * math.sin(index * 0.37 + 1.2);
      final point = Offset(
        center.dx + math.cos(angle) * orbit * xScale,
        center.dy + math.sin(angle) * orbit * 0.72,
      );
      final twinkle = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(rotation * 2 + index));
      final dot = (index % 9 == 0 ? 1.15 : 0.48) * twinkle;
      canvas.drawCircle(
        point,
        dot,
        Paint()
          ..color = (index.isEven ? primary : secondary).withValues(
            alpha: isOffline ? 0.13 : 0.23 + twinkle * 0.54,
          ),
      );
    }
  }

  void _paintSphere(
    Canvas canvas,
    Offset center,
    double radius,
    bool isOffline,
  ) {
    final sphere = Rect.fromCircle(center: center, radius: radius);
    final quiet = isOffline ? 0.3 : 1.0;
    canvas.drawCircle(
      center,
      radius * 1.14,
      Paint()
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, radius * 0.16)
        ..color = primary.withValues(alpha: (isOffline ? 0.08 : 0.24) * quiet),
    );
    canvas.drawCircle(
      center,
      radius,
      Paint()
        ..shader = RadialGradient(
          center: const Alignment(-0.38, -0.48),
          radius: 1.18,
          colors: [
            Color.lerp(const Color(0xFF172642), primary, 0.27)!,
            const Color(0xFF0B1427),
            const Color(0xFF040812),
          ],
          stops: const [0, 0.59, 1],
        ).createShader(sphere),
    );

    canvas.save();
    canvas.clipPath(Path()..addOval(sphere));
    final lightPoint = Offset(
      center.dx - radius * 0.35 + math.sin(rotation * 0.2) * radius * 0.12,
      center.dy - radius * 0.42,
    );
    canvas.drawCircle(
      lightPoint,
      radius * 0.94,
      Paint()
        ..shader =
            RadialGradient(
              colors: [
                primary.withValues(
                  alpha: isOffline ? 0.04 : 0.15 + amplitude * 0.06,
                ),
                secondary.withValues(alpha: 0.045),
                Colors.transparent,
              ],
              stops: const [0, 0.46, 1],
            ).createShader(
              Rect.fromCircle(center: lightPoint, radius: radius * 0.94),
            ),
    );
    _paintGlobeMesh(canvas, center, radius, isOffline);
    _paintCoreLens(canvas, center, radius, isOffline);
    canvas.restore();

    canvas.drawCircle(
      center,
      radius,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.15
        ..shader = LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            Colors.white.withValues(alpha: isOffline ? 0.13 : 0.52),
            primary.withValues(alpha: isOffline ? 0.16 : 0.74),
            secondary.withValues(alpha: 0.22),
            Colors.white.withValues(alpha: 0.12),
          ],
        ).createShader(sphere),
    );
    canvas.drawArc(
      sphere.deflate(2),
      -math.pi * 0.82,
      math.pi * 0.52,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round
        ..strokeWidth = 1.5
        ..color = Colors.white.withValues(alpha: isOffline ? 0.1 : 0.48),
    );
  }

  void _paintGlobeMesh(
    Canvas canvas,
    Offset center,
    double radius,
    bool isOffline,
  ) {
    final meshPaint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 0.62;
    for (var latitude = -3; latitude <= 3; latitude++) {
      final normalized = latitude / 4.1;
      final y = normalized * radius;
      final width =
          radius *
          math.sqrt(math.max(0.02, 1 - normalized * normalized).toDouble());
      final height = radius * (0.1 + 0.12 * (1 - normalized.abs()));
      final rect = Rect.fromCenter(
        center: Offset(center.dx, center.dy + y),
        width: width * 2,
        height: height * 2,
      );
      meshPaint.color = primary.withValues(
        alpha: isOffline ? 0.055 : (0.09 + 0.055 * (1 - normalized.abs())),
      );
      canvas.drawOval(rect, meshPaint);
    }
    for (var longitude = 0; longitude < 9; longitude++) {
      final angle = longitude * math.pi / 9 + rotation * 0.42;
      final width = radius * math.max(0.055, math.sin(angle).abs()).toDouble();
      final rect = Rect.fromCenter(
        center: center,
        width: width * 2,
        height: radius * 1.96,
      );
      meshPaint.color = secondary.withValues(
        alpha: isOffline ? 0.045 : 0.065 + 0.045 * math.cos(angle).abs(),
      );
      canvas.drawOval(rect, meshPaint);
    }
    final equator = Paint()
      ..strokeWidth = 0.85
      ..color = primary.withValues(alpha: isOffline ? 0.06 : 0.17);
    canvas.drawLine(
      Offset(center.dx - radius * 0.92, center.dy),
      Offset(center.dx + radius * 0.92, center.dy),
      equator,
    );
  }

  void _paintCoreLens(
    Canvas canvas,
    Offset center,
    double radius,
    bool isOffline,
  ) {
    final lensCenter = Offset(
      center.dx - radius * 0.055,
      center.dy - radius * 0.035,
    );
    final lensRadius = radius * 0.105;
    canvas.drawCircle(
      lensCenter,
      lensRadius * 2.7,
      Paint()
        ..shader =
            RadialGradient(
              colors: [
                Colors.white.withValues(alpha: isOffline ? 0.08 : 0.26),
                primary.withValues(alpha: isOffline ? 0.04 : 0.12),
                Colors.transparent,
              ],
            ).createShader(
              Rect.fromCircle(center: lensCenter, radius: lensRadius * 2.7),
            ),
    );
    canvas.drawCircle(
      lensCenter,
      lensRadius,
      Paint()
        ..shader = RadialGradient(
          center: const Alignment(-0.35, -0.4),
          colors: [
            Colors.white.withValues(alpha: isOffline ? 0.3 : 0.88),
            primary.withValues(alpha: isOffline ? 0.22 : 0.72),
            const Color(0xFF071020),
          ],
          stops: const [0, 0.27, 1],
        ).createShader(Rect.fromCircle(center: lensCenter, radius: lensRadius)),
    );
    canvas.drawCircle(
      lensCenter,
      lensRadius * 1.58,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 0.72
        ..color = primary.withValues(alpha: isOffline ? 0.16 : 0.4),
    );
  }

  @override
  bool shouldRepaint(covariant _HolographicCorePainter oldDelegate) =>
      oldDelegate.state != state ||
      oldDelegate.rotation != rotation ||
      oldDelegate.breath != breath ||
      oldDelegate.pulse != pulse ||
      oldDelegate.amplitude != amplitude ||
      oldDelegate.spectrum != spectrum ||
      !identical(oldDelegate.amplitudeHistory, amplitudeHistory) ||
      oldDelegate.primary != primary ||
      oldDelegate.secondary != secondary ||
      oldDelegate.isMuted != isMuted ||
      oldDelegate.isLive != isLive;
}
