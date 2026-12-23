import 'dart:io';

import 'package:flutter/material.dart';

String installerPlatformName() => switch (Platform.operatingSystem) {
  'windows' => 'Windows',
  'macos' => 'macOS',
  'linux' => 'Linux',
  final name => name[0].toUpperCase() + name.substring(1),
};

class InstallerSectionCard extends StatelessWidget {
  final String title;
  final String subtitle;
  final Widget child;

  const InstallerSectionCard({
    super.key,
    required this.title,
    required this.subtitle,
    required this.child,
  });

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: const Color(0xFF101722),
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: const Color(0xFF273448)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            color: Color(0xFFE6EEF7),
            fontSize: 13,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 3),
        Text(
          subtitle,
          style: const TextStyle(color: Color(0xFF8291A6), fontSize: 10.5),
        ),
        const SizedBox(height: 14),
        child,
      ],
    ),
  );
}

class InstallerChoiceTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final bool value;
  final ValueChanged<bool> onChanged;

  const InstallerChoiceTile({
    super.key,
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.value,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) => SwitchListTile.adaptive(
    contentPadding: EdgeInsets.zero,
    value: value,
    onChanged: onChanged,
    secondary: Icon(icon, color: const Color(0xFF49D8F2), size: 19),
    title: Text(
      title,
      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
    ),
    subtitle: Text(
      subtitle,
      style: const TextStyle(color: Color(0xFF8291A6), fontSize: 10.5),
    ),
    activeThumbColor: const Color(0xFF49D8F2),
  );
}

class InstallerSummaryRow extends StatelessWidget {
  final String label;
  final String value;
  final IconData icon;

  const InstallerSummaryRow(this.label, this.value, this.icon, {super.key});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 7),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: const Color(0xFF49D8F2), size: 16),
        const SizedBox(width: 10),
        SizedBox(
          width: 95,
          child: Text(
            label,
            style: const TextStyle(color: Color(0xFF8493A8), fontSize: 10.5),
          ),
        ),
        Expanded(
          child: SelectableText(
            value,
            style: const TextStyle(color: Color(0xFFD8E2ED), fontSize: 11.5),
          ),
        ),
      ],
    ),
  );
}

class InstallerCapabilityChip extends StatelessWidget {
  final IconData icon;
  final String label;

  const InstallerCapabilityChip({
    super.key,
    required this.icon,
    required this.label,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
    decoration: BoxDecoration(
      color: const Color(0xFF101722),
      borderRadius: BorderRadius.circular(9),
      border: Border.all(color: const Color(0xFF273448)),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, color: const Color(0xFF49D8F2), size: 14),
        const SizedBox(width: 7),
        Text(
          label,
          style: const TextStyle(color: Color(0xFFB7C5D5), fontSize: 10.5),
        ),
      ],
    ),
  );
}

class InstallerNoticeCard extends StatelessWidget {
  static const _accent = Color(0xFF49D8F2);
  final IconData icon;
  final String title;
  final String message;

  const InstallerNoticeCard({
    super.key,
    required this.icon,
    required this.title,
    required this.message,
  });

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(13),
    decoration: BoxDecoration(
      color: _accent.withValues(alpha: .055),
      borderRadius: BorderRadius.circular(12),
      border: Border.all(color: _accent.withValues(alpha: .2)),
    ),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: _accent, size: 17),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  color: _accent,
                  fontSize: 11.5,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                message,
                style: const TextStyle(
                  color: Color(0xFF9AA9BC),
                  fontSize: 10.5,
                  height: 1.45,
                ),
              ),
            ],
          ),
        ),
      ],
    ),
  );
}

class InstallerProgressCard extends StatelessWidget {
  final String message;
  final double progress;
  final bool isBusy;
  final bool hasError;

  const InstallerProgressCard({
    super.key,
    required this.message,
    required this.progress,
    required this.isBusy,
    required this.hasError,
  });

  @override
  Widget build(BuildContext context) {
    final color = hasError ? const Color(0xFFFF7187) : const Color(0xFF49D8F2);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: color.withValues(alpha: .055),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: .2)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                hasError
                    ? Icons.error_outline_rounded
                    : Icons.downloading_rounded,
                color: color,
                size: 18,
              ),
              const SizedBox(width: 9),
              Expanded(
                child: Text(
                  message,
                  style: TextStyle(
                    color: color,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
          if (isBusy) ...[
            const SizedBox(height: 11),
            LinearProgressIndicator(
              value: progress > 0 ? progress : null,
              minHeight: 4,
              borderRadius: BorderRadius.circular(4),
              backgroundColor: const Color(0xFF273448),
              color: color,
            ),
          ],
        ],
      ),
    );
  }
}
