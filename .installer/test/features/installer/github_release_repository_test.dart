import 'package:flutter_test/flutter_test.dart';
import 'package:galaxy_installer/features/installer/data/github_release_repository.dart';
import 'package:galaxy_installer/features/installer/domain/installer_exception.dart';

Map<String, dynamic> asset(String name) => {
  'name': name,
  'browser_download_url': 'https://github.com/AurionSoftwaresDev/Galaxy-AI-Agent/releases/download/v1.4/$name',
  'size': 1024,
  'digest': 'sha256:${'a' * 64}',
};

void main() {
  final repository = GithubReleaseRepository();

  test('requests the releases collection with a real query parameter', () {
    expect(repository.releasesUri.path, '/repos/AurionSoftwaresDev/Galaxy-AI-Agent/releases');
    expect(repository.releasesUri.queryParameters['per_page'], '100');
  });

  test('selects dotted Windows bundle and ignores generated source ZIPs', () {
    final selected = repository.selectWindowsZip([
      asset('Source code (zip)'),
      asset('Source code (tar.gz)'),
      asset('Galaxy.AI.Agent.V1.0.0.zip'),
    ]);
    expect(selected.name, 'Galaxy.AI.Agent.V1.0.0.zip');
  });

  test('prefers the Galaxy payload over an installer ZIP', () {
    final selected = repository.selectWindowsZip([
      asset('Galaxy.AI.Agent.V1.0.0.zip'),
      asset('Galaxy Installer Windows x64.zip'),
    ]);
    expect(selected.name, 'Galaxy.AI.Agent.V1.0.0.zip');
  });

  test('accepts hyphenated Windows release ZIP names', () {
    final selected = repository.selectWindowsZip([
      asset('Galaxy-AI-Agent-v1.4-windows-x64.zip'),
    ]);
    expect(selected.name, 'Galaxy-AI-Agent-v1.4-windows-x64.zip');
  });

  test('prefers Galaxy payload over a second Windows ZIP asset', () {
    final selected = repository.selectWindowsZip([
      asset('Galaxy Installer Windows x64.zip'),
      asset('Galaxy.AI.Agent.V1.0.0.zip'),
    ]);
    expect(selected.name, 'Galaxy.AI.Agent.V1.0.0.zip');
  });

  test('rejects ambiguous Windows release payloads', () {
    expect(
      () => repository.selectWindowsZip([
        asset('Galaxy.Windows.x64.zip'),
        asset('Galaxy.Windows.arm64.zip'),
      ]),
      throwsA(isA<InstallerException>()),
    );
  });

  test('skips newest installer-only release and finds complete signed app release', () {
    final releases = [
      {
        'tag_name': 'Installer_v1.4_v1.0.0',
        'draft': false,
        'prerelease': false,
        'assets': [asset('Galaxy.Installer.Windows.x64.V1.0.0.exe')],
      },
      {
        'tag_name': 'v1.4',
        'draft': false,
        'prerelease': false,
        'assets': [
          asset('galaxy-release-manifest.json'),
          asset('galaxy-release-manifest.sig'),
          asset('Galaxy.AI.Agent.V1.0.0.zip'),
        ],
      },
    ];
    final selected = repository.selectCompleteRelease(releases);
    expect(selected.version, 'v1.4');
    expect(selected.windowsZip.name, 'Galaxy.AI.Agent.V1.0.0.zip');
  });
}
