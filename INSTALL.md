# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# API Testing & Debugging Desktop — Installation
**Product ID:** J1K-ATD-008

Requirements: Python 3.9+ (macOS, Ubuntu, or Windows via WSL2).

```bash
./install.sh   # venv under ~/.java1kind/atd (DATA_DIR overridable)
./start.sh     # http://127.0.0.1:5008 (PORT overridable), no login/setup
```

Manual: `python3 -m venv ~/.java1kind/atd/venv && ~/.java1kind/atd/venv/bin/pip install -r requirements.txt`,
then run `src/app.py` with that venv's python. Workspace data lives at
`~/.j1k-api-tester/workspace.json` unless `J1K_WORKSPACE` is set.

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
