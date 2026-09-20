#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/goodflow-init.sh
if ! command -v docker >/dev/null 2>&1; then
  printf '%s\n' 'Docker is required. Install your approved Docker Engine and Compose v2 first.' >&2
  exit 1
fi
docker compose version >/dev/null
if [ "${1:-}" = "--offline" ]; then
  docker image inspect good-flow:1.3.7 >/dev/null
  docker compose -f compose.goodflow.yml up -d --no-build --pull never webui
else
  docker compose -f compose.goodflow.yml up -d --build webui
fi
docker compose -f compose.goodflow.yml ps
