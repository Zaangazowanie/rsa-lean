#!/usr/bin/env bash
# POPIA: rebuild everything derived from popia/sources, in order.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/popia_parse.py
python3 tools/popia_refs.py
python3 tools/popia_check.py
python3 tools/popia_gen.py
