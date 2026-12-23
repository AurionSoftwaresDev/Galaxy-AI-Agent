import 'dart:io';

import 'package:flutter/material.dart';

import 'widgets/installer_components.dart';

class InstallerStepView extends StatelessWidget {
  final int step;
  final TextEditingController installPath;
  final bool desktopShortcut;
  final bool appMenuShortcut;
  final bool repairExisting;
  final bool isInstalling;
  final double installProgress;
  final String? installStatus;
  final String? installError;
  final String? installedVersion;
  final ValueChanged<bool> onDesktopShortcutChanged;
  final ValueChanged<bool> onAppMenuShortcutChanged;
  final VoidCallback onEditPath;

  const InstallerStepView({
    super.key,
    required this.step,
    required this.installPath,
    required this.desktopShortcut,
    required this.appMenuShortcut,
    required this.repairExisting,
    required this.isInstalling,
    required this.installProgress,
    required this.installStatus,
    required this.installError,
    required this.installedVersion,
    required this.onDesktopShortcutChanged,
    required this.onAppMenuShortcutChanged,
    required this.onEditPath,
  });

  @override
  Widget build(BuildContext context) => switch (step) {
    0 => _welcome(),
    1 => _options(context),
    2 => _review(context),
    _ => _complete(),
  };

  Widget _welcome() => SingleChildScrollView(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'A focused installer for your desktop setup.',
          style: TextStyle(
            color: Color(0xFF9AA9BC),
            fontSize: 14,
            height: 1.55,
          ),
        ),
        const SizedBox(height: 22),
        _heroCard(),
        const SizedBox(height: 16),
        const Wrap(
          spacing: 9,
          runSpacing: 9,
          children: [
            InstallerCapabilityChip(
              icon: Icons.verified_user_outlined,
              label: 'Verified payload',
            ),
            InstallerCapabilityChip(
              icon: Icons.folder_copy_outlined,
              label: 'Your chosen location',
            ),
            InstallerCapabilityChip(
              icon: Icons.tune_rounded,
              label: 'Your shortcut choices',
            ),
          ],
        ),
        const SizedBox(height: 15),
      ],
    ),
  );

  Widget _heroCard() => AspectRatio(
    // Let the rectangular artwork define the banner bounds without a frame.
    aspectRatio: 2480 / 640,
    child: Image.asset(
      'assets/brand/galaxy-hero-banner.png',
      fit: BoxFit.fill,
      alignment: Alignment.center,
    ),
  );

  Widget _options(BuildContext context) => SingleChildScrollView(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Set the destination and the shortcuts you want.',
          style: TextStyle(color: Color(0xFF9AA9BC), fontSize: 13, height: 1.5),
        ),
        const SizedBox(height: 19),
        InstallerSectionCard(
          title: 'Install location',
          subtitle: repairExisting
              ? 'Galaxy files will be refreshed here; user data stays in place.'
              : 'Galaxy will be installed in this folder.',
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              TextField(
                controller: installPath,
                onChanged: (_) {},
                decoration: InputDecoration(
                  labelText: 'Destination folder',
                  prefixIcon: const Icon(Icons.folder_outlined),
                  suffixIcon: IconButton(
                    tooltip: 'Browse for a folder',
                    onPressed: onEditPath,
                    icon: const Icon(Icons.more_horiz_rounded),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'The final install root will be shown in the review before any files are written.',
                style: TextStyle(color: Color(0xFF78889D), fontSize: 10.5),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        InstallerSectionCard(
          title: 'Shortcuts',
          subtitle: 'You can change these choices before installing.',
          child: Column(
            children: [
              InstallerChoiceTile(
                icon: Icons.desktop_windows_outlined,
                title: 'Desktop shortcut',
                subtitle: 'Add Galaxy AI to the desktop.',
                value: desktopShortcut,
                onChanged: onDesktopShortcutChanged,
              ),
              const Divider(height: 1, color: Color(0xFF273346)),
              InstallerChoiceTile(
                icon: Platform.isMacOS
                    ? Icons.apps_rounded
                    : Icons.grid_view_rounded,
                title: Platform.isWindows
                    ? 'Start menu shortcut'
                    : Platform.isMacOS
                    ? 'Applications shortcut'
                    : 'Applications menu shortcut',
                subtitle: 'Make Galaxy AI easy to find in your app list.',
                value: appMenuShortcut,
                onChanged: onAppMenuShortcutChanged,
              ),
            ],
          ),
        ),
      ],
    ),
  );

  Widget _review(BuildContext context) => SingleChildScrollView(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Check the choices before the installer starts.',
          style: TextStyle(color: Color(0xFF9AA9BC), fontSize: 13, height: 1.5),
        ),
        const SizedBox(height: 18),
        InstallerSectionCard(
          title: repairExisting ? 'Repair plan' : 'Install plan',
          subtitle: repairExisting
              ? 'Managed app files will be replaced; user data is preserved.'
              : 'Review your installation preferences.',
          child: Column(
            children: [
              InstallerSummaryRow(
                'Platform',
                installerPlatformName(),
                Icons.computer_rounded,
              ),
              InstallerSummaryRow(
                'Destination',
                installPath.text.trim(),
                Icons.folder_outlined,
              ),
              InstallerSummaryRow(
                'Shortcuts',
                [
                  if (desktopShortcut) 'Desktop',
                  if (appMenuShortcut)
                    Platform.isWindows ? 'Start menu' : 'App menu',
                  if (!desktopShortcut && !appMenuShortcut) 'None',
                ].join(' · '),
                Icons.launch_rounded,
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        const InstallerNoticeCard(
          icon: Icons.shield_outlined,
          title: 'Release integrity check',
          message: 'The installer checks the Windows ZIP against its SHA-256 digest from the GitHub release before extracting it.',
        ),
        if (installStatus != null) ...[
          const SizedBox(height: 12),
          InstallerProgressCard(
            message: installError ?? installStatus!,
            progress: installProgress,
            isBusy: isInstalling,
            hasError: installError != null,
          ),
        ],
        const SizedBox(height: 12),
      ],
    ),
  );

  Widget _complete() => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 560),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 72,
            height: 72,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: const Color(0xFF52DBB0).withValues(alpha: .12),
              border: Border.all(
                color: const Color(0xFF52DBB0).withValues(alpha: .35),
              ),
            ),
            child: const Icon(
              Icons.check_rounded,
              color: Color(0xFF52DBB0),
              size: 34,
            ),
          ),
          const SizedBox(height: 19),
          Text(
            repairExisting ? 'Galaxy AI is repaired' : 'Galaxy AI is installed',
            style: const TextStyle(
              color: Color(0xFFF1F5FA),
              fontSize: 23,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            '${installedVersion ?? 'Latest release'} ${repairExisting ? 'repaired' : 'installed'} at ${installPath.text.trim()}.',
            textAlign: TextAlign.center,
            style: const TextStyle(
              color: Color(0xFF9AA9BC),
              fontSize: 12.5,
              height: 1.55,
            ),
          ),
          const SizedBox(height: 19),
          InstallerSectionCard(
            title: 'Your selected setup',
            subtitle: 'Your selected preferences',
            child: Column(
              children: [
                InstallerSummaryRow(
                  'Destination',
                  installPath.text.trim(),
                  Icons.folder_outlined,
                ),
                InstallerSummaryRow(
                  'Platform',
                  installerPlatformName(),
                  Icons.computer_rounded,
                ),
              ],
            ),
          ),
        ],
      ),
    ),
  );
}
