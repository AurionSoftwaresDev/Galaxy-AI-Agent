#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
PAYLOAD="${1:-$ROOT/.installer/build/linux/x64/release/bundle}"
OUTPUT="${2:-$ROOT/releases/installers/linux/Galaxy-Installer-Linux-x64.run}"
APP="galaxy_installer"

if [[ ! -x "$PAYLOAD/$APP" ]]; then
  echo "ERROR: Flutter Linux release executable not found: $PAYLOAD/$APP" >&2
  exit 1
fi
if [[ ! -d "$PAYLOAD/data" || ! -f "$PAYLOAD/lib/libflutter_linux_gtk.so" ]]; then
  echo "ERROR: Flutter Linux release bundle is incomplete (data/ or Flutter runtime missing)." >&2
  exit 1
fi

mkdir -p "$(dirname "$OUTPUT")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
ARCHIVE="$TMP/payload.tar.gz"
tar -C "$PAYLOAD" -czf "$ARCHIVE" .

cat >"$TMP/launcher" <<'LAUNCHER'
#!/bin/sh
set -eu
SELF=$(readlink -f "$0")
MARKER_OFFSET=$(LC_ALL=C grep -abo '^__GALAXY_PAYLOAD_BELOW__$' "$SELF" | head -n 1 | cut -d: -f1)
PAYLOAD_START=$((MARKER_OFFSET + 26))
CACHE_ROOT="${XDG_CACHE_HOME:-$HOME/.cache}/galaxy-installer-bundle"
HASH=$(tail -c +"$((PAYLOAD_START + 1))" "$SELF" | sha256sum | cut -d' ' -f1)
DEST="$CACHE_ROOT/$HASH"
if [ ! -x "$DEST/galaxy_installer" ]; then
  mkdir -p "$CACHE_ROOT"
  TMPDIR_EXTRACT="$CACHE_ROOT/.extract-$$"
  rm -rf "$TMPDIR_EXTRACT"
  mkdir -p "$TMPDIR_EXTRACT"
  tail -c +"$((PAYLOAD_START + 1))" "$SELF" | tar -xz -C "$TMPDIR_EXTRACT"
  [ -x "$TMPDIR_EXTRACT/galaxy_installer" ] && [ -d "$TMPDIR_EXTRACT/data" ] || { rm -rf "$TMPDIR_EXTRACT"; echo 'Galaxy Installer bundle is incomplete.' >&2; exit 1; }
  rm -rf "$DEST"
  mv "$TMPDIR_EXTRACT" "$DEST"
fi
cd "$DEST"
exec "$DEST/galaxy_installer" "$@"
LAUNCHER
cat >>"$TMP/launcher" <<'MARKER'
__GALAXY_PAYLOAD_BELOW__
MARKER
cat "$ARCHIVE" >>"$TMP/launcher"
install -m 0755 "$TMP/launcher" "$OUTPUT"
echo "Created Linux one-file installer: $OUTPUT"
