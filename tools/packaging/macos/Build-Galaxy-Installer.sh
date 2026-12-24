#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/.installer"
flutter clean
flutter pub get
flutter build macos --release
cd "$ROOT"
exec bash tools/packaging/macos/Build-SingleFileBundle.sh "$@"
