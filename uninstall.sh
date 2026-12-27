#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
DATA_DIR="${HOME}/.java1kind/atd"
read -r -p "Remove all API Testing & Debugging Desktop data and virtual environment? [y/N] " confirm
if [[ "$confirm" =~ ^[Yy]$ ]]; then
  ./stop.sh 2>/dev/null || true
  rm -rf "$DATA_DIR"
  echo "API Testing & Debugging Desktop uninstalled."
fi
# Copyright © Devin B. Royal. All Rights Reserved.
