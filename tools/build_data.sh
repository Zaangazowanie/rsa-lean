#!/usr/bin/env bash
# Rebuild everything derived from sources/, in order. Run this after changing any tool or source text.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/parse_edition.py
python3 tools/refs.py
python3 tools/amendments.py
python3 tools/threads.py
python3 tools/base1996.py
python3 tools/inserted.py
python3 tools/rebuild.py
python3 tools/gen_lean.py
