# API Testing & Debugging Desktop Application

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Proprietary source snapshot

This repository contains proprietary JAVA1KIND™ source code created by Devin B. Royal. Publication of this source does not grant a licence to use, copy, modify, distribute, or create derivative works, except where a separate licence file in this repository expressly grants those rights.

Repository visibility at publication: **public**.

### Included source components

- `.` — source component `portfolio-completion-20261211/08-API-TESTING-DESKTOP` (26 files)

Runtime state, credentials, private keys, environment files, dependency directories, databases, logs, backups, and generated build caches were excluded from this snapshot.

---

## Project README

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# API Testing & Debugging Desktop (J1K-ATD-008)

Local-first API client in your browser. Build requests (method, params,
headers, JSON/form/text body, API-key/Bearer/Basic auth), send them, and check
assertions (status code, JSON path, response time, body contains, header).
Save full requests — headers, params, body, auth and assertions — into
collections, load them back, or run a whole collection. Environments hold
`{{variables}}` substituted on send/run; select one in the Env tab and edit
its variables as JSON. Import a cURL command (full request) or an OpenAPI 3.x
JSON document (becomes a collection).

Honest scope: trusted local tool with **no account/login**. It binds
127.0.0.1 by default; do not expose it to an untrusted network — anyone who
can reach it can send requests from your machine. State-changing API calls
require a CSRF token so other websites cannot drive it through your browser.
Workspace data (collections incl. any credentials you save in requests,
environments, history) is plaintext JSON at `~/.j1k-api-tester/workspace.json`
(override with `J1K_WORKSPACE`); protect that file. There is no mock server.
`CredentialStore` in `src/core/api_tester.py` is an AES-256-GCM library API
(per-store salt, requires `cryptography`) and is not wired into the web UI.

## Run (no Docker required)
```bash
./install.sh   # venv under ~/.java1kind/atd (DATA_DIR overridable)
./start.sh     # http://127.0.0.1:5008 (PORT overridable)
```
It opens directly — there is no setup/login step.

## Tests
```bash
python -m pytest tests/ -q
```

# Copyright © 2026 Devin B. Royal. All Rights Reserved.

---

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.
