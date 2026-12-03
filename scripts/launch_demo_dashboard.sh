#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"
echo "Checking owner authorization and cached upright browser videos…"
.venv/bin/python -c 'from demo_dashboard.prepare import prepare_media; prepare_media()'
echo "Open http://127.0.0.1:8514 — Compare Two Events — Four-Camera View"
exec .venv/bin/python -m demo_dashboard.server "$@"