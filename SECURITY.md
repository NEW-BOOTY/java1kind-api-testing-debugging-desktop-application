# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# API Testing & Debugging Desktop — Security Policy
**Product ID:** J1K-ATD-008

## Supported Versions
| Version | Supported |
|---------|-----------|
| 1.0.x   | Yes       |

## Reporting
Email: security@java1kind.com

## Security model (read this)
- **No account/login.** This is a trusted local tool binding 127.0.0.1 by
  default. Anyone who can reach it can send HTTP requests from your machine,
  so never expose it to an untrusted network (HOST is overridable at your risk).
- State-changing API calls require a CSRF token (Flask-WTF), so other
  websites cannot drive it through your browser.
- Workspace data is plaintext JSON at `~/.j1k-api-tester/workspace.json`,
  including any credentials saved inside collection requests and environment
  variables. Protect that file; prefer `{{variables}}` over hard-coding secrets.
- `CredentialStore` (library API in src/core) is AES-256-GCM with a per-store
  random salt and requires `cryptography`; it has no insecure fallback and is
  not wired into the web UI.

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
