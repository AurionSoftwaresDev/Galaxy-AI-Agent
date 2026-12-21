#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BACKEND="$PROJECT_ROOT/.galaxy/server"
PACKAGING="$BACKEND/packaging"
VENV="$BACKEND/.venv"
PYTHON="$VENV/bin/python"
REQUIREMENTS="$BACKEND/requirements.txt"
BUILD_REQUIREMENTS="$PACKAGING/requirements-build.txt"
FINAL_OUTPUT="${GALAXY_BUILD_OUTPUT:-$PROJECT_ROOT/build/server}"
STAGING_OUTPUT="${FINAL_OUTPUT}-staging"

error_exit() {
    echo "[ERROR] $1" >&2
    exit 1
}

[[ -f "$PACKAGING/setup.py" ]] || error_exit "Backend packaging setup.py was not found."
[[ -f "$REQUIREMENTS" ]] || error_exit "Backend requirements.txt was not found."

if [[ ! -x "$PYTHON" ]]; then
    command -v python3 >/dev/null 2>&1 || error_exit "Python 3 was not found; install Python 3.10 or newer."
    python3 -m venv "$VENV" || error_exit "Could not create the backend virtual environment."
fi

"$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' \
    || error_exit "Python 3.10 or newer is required."

"$PYTHON" -m pip install --disable-pip-version-check -r "$REQUIREMENTS" \
    || error_exit "Backend dependencies could not be installed."

"$PYTHON" -m pip install --disable-pip-version-check -r "$BUILD_REQUIREMENTS" \
    || error_exit "cx_Freeze build dependencies could not be installed."

"$PYTHON" -m pip check \
    || error_exit "Installed backend and packaging requirements conflict. Resolve the reported versions before building."

cd "$BACKEND"
GALAXY_SERVER_PACKAGE_OUTPUT="$STAGING_OUTPUT" \
    "$PYTHON" "$PACKAGING/setup.py" build_exe || error_exit "Standalone server/CLI packaging failed."

"$PYTHON" "$PROJECT_ROOT/scripts/server/publishServerBuild.py" \
    "$STAGING_OUTPUT" "$FINAL_OUTPUT" \
    || error_exit "Package built but could not be published. Close Galaxy if it is running and retry."

printf '\n[OK] Standalone runtime published in %s; source .env and runtime data were not copied.\n' "$FINAL_OUTPUT"
printf 'Executables: server_cli_launcher, galaxy_server_runtime, galaxy_cli_runtime\n'
printf 'Run: build/server/server_cli_launcher server=true agent=false\n'
