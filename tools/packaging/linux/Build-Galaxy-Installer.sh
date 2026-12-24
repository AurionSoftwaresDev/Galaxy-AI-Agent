#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
FLUTTER_BIN="$(command -v flutter || true)"
if [[ -z "$FLUTTER_BIN" || "$FLUTTER_BIN" == /mnt/* || "$FLUTTER_BIN" == *.bat ]]; then
  echo "ERROR: Install the native Linux Flutter SDK and put its Linux bin/ on PATH. The Windows Flutter SDK mounted under /mnt/c cannot build Linux releases." >&2
  exit 1
fi
cd "$ROOT/.installer"
flutter clean
flutter pub get
flutter build linux --release
cd "$ROOT"
exec bash tools/packaging/linux/Build-SingleFileBundle.sh "$@"
