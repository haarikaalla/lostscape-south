#!/usr/bin/env bash
set -euo pipefail
export MPLBACKEND=Agg
export MPLCONFIGDIR="${PWD}/work/mplcache"
export XDG_CACHE_HOME="${PWD}/work/cache"
mkdir -p "$MPLCONFIGDIR" "$XDG_CACHE_HOME"
if [[ -x .venv/bin/python ]]; then PYTHON_BIN=.venv/bin/python; elif command -v python3 >/dev/null; then PYTHON_BIN=python3; else PYTHON_BIN=python; fi
"$PYTHON_BIN" -m src.eval.release_evidence_audit
"$PYTHON_BIN" -m pytest -q
"$PYTHON_BIN" scripts/privacy_scan.py
echo "Release check complete: four-state gate, result integrity, tests and privacy passed."
