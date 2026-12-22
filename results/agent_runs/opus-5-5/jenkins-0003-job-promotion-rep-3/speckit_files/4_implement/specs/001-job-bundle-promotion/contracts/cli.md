# Contract: CLI Commands

All commands are `@Extension` subclasses of `hudson.cli.CLICommand`. They run as the authenticated CLI user with the same permission checks as the HTTP API ([http-api.md](./http-api.md)). Passphrases are never accepted as arguments.

| Command | Arguments / options | stdin | stdout | Exit codes |
|---|---|---|---|---|
| `export-bundle ITEM` | `-passphrase-stdin` | first line = passphrase (when flag set) | bundle bytes | 0 ok; 3 no such item / no ExtendedRead; 6 passphrase too short when secrets present |
| `import-bundle FOLDER` | `-passphrase-stdin`, `-apply` (default: preview only), `-format text\|json` | `[passphrase line]` + bundle bytes | preview or per-item result (JSON shape as in http-api Preview JSON plus `result`, `requestId`) | 0 applied / previewed / requested; 1 blocked (rows explain); 2 bad passphrase or unsafe bundle; 3 permission; 4 conflict (409 equivalent) |
| `inspect-bundle` | `-passphrase-stdin`, `-format text\|json` | `[passphrase line]` + bundle bytes | manifest, items, per-item secret IDs present (never values) | 0; 2 invalid bundle or passphrase |
| `list-promotion-requests [FOLDER]` | `-state open\|approved\|applying\|applied\|failed\|expired\|withdrawn`, `-format` | — | id, folder, requester, state, created | 0 |
| `get-promotion-request ID` | `-format` | — | request summary + preview (ExtendedRead) | 0; 3 |
| `approve-promotion-request ID` | `-fingerprints SHA[,SHA…]` (required; from `get-promotion-request`) | — | new state | 0; 3 self-approval / permission; 4 wrong state / fingerprints changed |
| `refresh-promotion-request ID` | — | — | new state | 0; 3 not requester; 4 applying |
| `withdraw-promotion-request ID` | — | — | `withdrawn` | 0; 3; 4 |

Notes:
- **stdin framing**: when `-passphrase-stdin` is set, bytes up to the first `\n` (with any trailing `\r` stripped) form the UTF-8 passphrase. The rest is the bundle.
- **Self-approval**: the CLI compares the user identity regardless of the authentication method (API token, SSH key, WebSocket). It uses the same `User.idStrategy()` comparison as the UI.
- **Help text**: command descriptions and option usage go in `core/src/main/resources/jenkins/promotion/cli/Messages.properties`.
