#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/goodflow-init.sh
if ! command -v uv >/dev/null 2>&1; then echo 'Install your approved uv executable first.' >&2; exit 1; fi
uv sync --frozen --no-dev
printf '%s\n' 'Installed. Launch using: bash webui.sh'
