#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
PAYLOAD="${1:-$ROOT/.installer/build/macos/Build/Products/Release/galaxy_installer.app}"
OUTPUT="${2:-$ROOT/releases/installers/macos/Galaxy-Installer-macOS-universal.command}"
APP="galaxy_installer.app"

if [[ ! -d "$PAYLOAD" || ! -f "$PAYLOAD/Contents/Info.plist" || ! -x "$PAYLOAD/Contents/MacOS/galaxy_installer" ]]; then
  echo "ERROR: Flutter macOS app bundle is incomplete: $PAYLOAD" >&2
  exit 1
fi

mkdir -p "$(dirname "$OUTPUT")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/payload"
ditto "$PAYLOAD" "$TMP/payload/$APP"
ARCHIVE="$TMP/payload.tar.gz"
tar -C "$TMP/payload" -czf "$ARCHIVE" "$APP"

cat >"$TMP/launcher" <<'LAUNCHER'
#!/bin/bash
set -euo pipefail
SELF="$(perl -e 'open my $f, "<", $ARGV[0] or die $!; binmode $f; local $/; my $s=<$f>; my $m="__GALAXY_PAYLOAD_BELOW__\n"; my $i=index($s,$m); die "Bad installer payload marker" if $i < 0; print $i + length($m)' "$0")"
HASH=$(tail -c +"$((SELF + 1))" "$0" | shasum -a 256 | awk '{print $1}')
CACHE_ROOT="${HOME}/Library/Caches/GalaxyInstallerBundle"
DEST="$CACHE_ROOT/$HASH"
if [[ ! -x "$DEST/galaxy_installer.app/Contents/MacOS/galaxy_installer" ]]; then
  mkdir -p "$CACHE_ROOT"
  STAGING="$CACHE_ROOT/.extract-$$"
  rm -rf "$STAGING"
  mkdir -p "$STAGING"
  tail -c +"$((SELF + 1))" "$0" | tar -xz -C "$STAGING"
  [[ -x "$STAGING/galaxy_installer.app/Contents/MacOS/galaxy_installer" ]] || { rm -rf "$STAGING"; echo 'Galaxy Installer bundle is incomplete.' >&2; exit 1; }
  rm -rf "$DEST"
  mv "$STAGING" "$DEST"
fi
exec "$DEST/galaxy_installer.app/Contents/MacOS/galaxy_installer" "$@"
LAUNCHER
printf '\n%s\n' '__GALAXY_PAYLOAD_BELOW__' >>"$TMP/launcher"
cat "$ARCHIVE" >>"$TMP/launcher"
chmod 0755 "$TMP/launcher"
ditto "$TMP/launcher" "$OUTPUT"
echo "Created macOS one-file installer: $OUTPUT"
