#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
if [ ! -f config.toml ]; then cp config.example.toml config.toml; fi
if [ ! -f .env ]; then cp deploy.env.example .env; fi
mkdir -p storage
printf '%s\n' 'Configuration ready. Existing settings have been preserved.'
