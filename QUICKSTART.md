# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# API Testing & Debugging Desktop — Quick Start
**Product ID:** J1K-ATD-008

```bash
./install.sh
./start.sh        # http://127.0.0.1:5008 (PORT overridable)
```

No setup/login step. Enter a URL, add params/headers/body/auth/assertions,
and Send. Save the full request to a collection, click a collection to load a
request back, or ▶ Run the whole collection. In the Env tab, create an
environment, edit its variables as JSON, and click it to activate
`{{variable}}` substitution. Import cURL or an OpenAPI JSON document from the
top bar. Stop with `./stop.sh`.

Data location: `~/.j1k-api-tester/workspace.json` (plaintext JSON — protect
it; override with `J1K_WORKSPACE`).

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
