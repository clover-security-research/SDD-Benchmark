# Contract: Bundle Archive Layout

**Feature**: `001-support-center` | Data shapes: [../data-model.md](../data-model.md) §3

The archive stays a `tar.gz` with entries under `/bundle/` (unchanged), optionally `age`-encrypted when `public_keys` is set. Existing file names do not change. Every file passes the bundle-wide redaction step before it is written (FR-023).

| Path (under `/bundle/`) | Collector | Org bundle | Instance bundle | Content |
|---|---|---|---|---|
| `basic.json` | `basic` | yes (no per-org data) | yes | existing fields + `replica`, `bundleScope`, `orgId` |
| `server.log` | `server-logs` | yes, org-filtered | yes, full | logfmt; first line is a `# ` header with replica, buffer start, line count, `filtered=org:<id>` or `filtered=none` |
| `settings.json` | `settings` | no | optional | unchanged |
| `db.md` | `db` | no | optional | unchanged |
| `usage-stats.json` | `usage-stats` | no | optional | unchanged |
| `users.json`, `ldap.md`, `oauth-<provider>.md` | instance collectors | no | optional | unchanged |
| `plugins.json` | `plugins` | yes, bundle org's plugin settings only | unchanged | |
| `folders.json` | `folder-stats` | yes, bundle org only | unchanged | |
| `connectivity/summary.json` | `connectivity` | yes | yes | see data model §3 |
| `connectivity/datasources/<ds-uid>.har` | `connectivity` | yes | yes | HAR 1.2, redacted |
| `connectivity/endpoints.har` | `connectivity` | when endpoints given | same | HAR 1.2, redacted |
| `errors.json` | bundle builder | when a collector failed | same | `[{collector, message}]` |
| `recipe.json` | bundle builder | when created by a recipe | same | run UID, recipe ID, publisher name/origin |

Existing collectors also emit Markdown (`db.md`, `ldap.md`, `oauth-*.md`); the viewer shows these as plain text, never rendered.

## Redaction markers

- Header, URL and log values: `[REDACTED]`.
- JSON keys containing `password|secret|token|key`: `*********` (existing settings rule).
- HAR bodies over 64 KB: cut at 64 KB, entry has `"_truncated": true`.

## Viewer rendering contract

| File type | Viewer |
|---|---|
| `.json`, `.log`, `.md`, anything else | read-only plain text |
| `.har` | request list (method, URL, status, time) + detail pane (headers, timing, `_tls`, body as text) + **Copy as cURL** |
| `connectivity/summary.json` | table: target, result, status, DNS, resolved IP, latency, TLS expiry, reason |

No file content is ever rendered as HTML, Markdown or executed.
