import 'package:flutter/material.dart';

/// Displays a bundled provider mark on a light backplate so transparent and
/// dark logos remain legible across Galaxy's dark and custom themes.
class ProviderLogo extends StatelessWidget {
  final String assetPath;
  final double size;
  final IconData fallbackIcon;

  const ProviderLogo({
    super.key,
    required this.assetPath,
    this.size = 42,
    this.fallbackIcon = Icons.graphic_eq_rounded,
  });

  @override
  Widget build(BuildContext context) => Container(
    width: size,
    height: size,
    padding: EdgeInsets.all(size * .13),
    decoration: BoxDecoration(
      color: const Color(0xFFF3F6FA),
      borderRadius: BorderRadius.circular(size * .28),
      border: Border.all(color: Colors.white.withValues(alpha: .72)),
      boxShadow: [
        BoxShadow(
          color: Colors.black.withValues(alpha: .12),
          blurRadius: 8,
          offset: const Offset(0, 2),
        ),
      ],
    ),
    child: Image.asset(
      assetPath,
      fit: BoxFit.contain,
      filterQuality: FilterQuality.medium,
      errorBuilder: (context, error, stackTrace) => Icon(
        fallbackIcon,
        size: size * .56,
        color: const Color(0xFF334155),
      ),
    ),
  );
}
