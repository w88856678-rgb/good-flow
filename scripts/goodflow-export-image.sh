#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
platform="${1:-linux/amd64}"
case "$platform" in linux/amd64|linux/arm64) ;; *) echo 'Usage: bash scripts/goodflow-export-image.sh [linux/amd64|linux/arm64]' >&2; exit 1;; esac
docker buildx version >/dev/null
mkdir -p offline
# Configure approved mirrors through environment variables when needed.
docker buildx build --platform "$platform" --load -t good-flow:1.3.7 \
  --build-arg "PYTHON_IMAGE=${GOODFLOW_PYTHON_IMAGE:-python:3.11-slim-bookworm}" \
  --build-arg "PIP_INDEX_URL=${GOODFLOW_PIP_INDEX_URL:-https://pypi.org/simple}" \
  -f Dockerfile.goodflow .
output="offline/good-flow-1.3.7-${platform##*/}.image.tar.gz"
docker save good-flow:1.3.7 | gzip > "$output"
if command -v sha256sum >/dev/null 2>&1; then sha256sum "$output" > "$output.sha256"; else shasum -a 256 "$output" > "$output.sha256"; fi
printf '%s\n' "Image saved to $output. Transfer it together with this source package to the offline server."
