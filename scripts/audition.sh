#!/usr/bin/env bash
# Run from a checkout. Only "provision" may resolve packages or fetch weights.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  provision)
    exec uv run --no-project --python 3.12 --with-requirements requirements-local.txt python -m ockham "$@"
    ;;
  run)
    export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
    exec uv run --offline --no-project --python 3.12 --with-requirements requirements-local.txt python -m ockham "$@"
    ;;
  *)
    exec uv run --offline --no-project python -m ockham "$@"
    ;;
esac
