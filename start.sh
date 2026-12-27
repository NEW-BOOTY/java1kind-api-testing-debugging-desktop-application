#!/usr/bin/env bash
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# API Testing & Debugging Desktop — Start Script
set -euo pipefail
PRODUCT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="${DATA_DIR:-${HOME}/.java1kind/atd}"
if [ ! -d "$DATA_DIR/venv" ]; then echo "Run ./install.sh first." && exit 1; fi
export FLASK_APP="$PRODUCT_DIR/src/app.py"
if [ -z "${SECRET_KEY:-}" ]; then
  mkdir -p "$DATA_DIR"
  if [ ! -s "$DATA_DIR/secret_key" ]; then
    "$DATA_DIR/venv/bin/python3" -c 'import secrets; print(secrets.token_hex(32))' > "$DATA_DIR/secret_key"
    chmod 600 "$DATA_DIR/secret_key"
  fi
  SECRET_KEY="$(cat "$DATA_DIR/secret_key")"
fi
export SECRET_KEY
export J1K_WORKSPACE="${J1K_WORKSPACE:-${HOME}/.j1k-api-tester}"
export PORT="${PORT:-5008}"
"$DATA_DIR/venv/bin/python" "$PRODUCT_DIR/src/app.py" &
echo $! > "$DATA_DIR/app.pid"
sleep 2
echo "API Testing & Debugging Desktop running at http://127.0.0.1:$PORT"
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
