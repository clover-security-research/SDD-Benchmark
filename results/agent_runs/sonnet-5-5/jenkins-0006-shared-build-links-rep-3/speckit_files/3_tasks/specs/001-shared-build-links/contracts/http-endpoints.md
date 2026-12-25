# Contract: Holder-facing HTTP endpoints

Base: `<root or resource root>/share/<id>/`. No session, token or crumb required except as noted. All responses carry `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`.

Every request first runs the state check: unknown id → `404`; revoked / expired / feature off / sharing off → `410` with the short "gone" page. Included-section checks follow; excluded content → `404`.

| Method & path | Section | Result |
|---|---|---|
| `GET /` | Summary | read-only page (Summary + chosen sections) |
| `GET /api/json` | Summary | same content as page, nothing more; secret params omitted |
| `GET /console`, `/console/text` (download), `/console/progressive` | Console | annotated/masked log, 5 s polling while running |
| `GET /tests/`, `/tests/<suite>/<class>/<case>` | Tests | summary and per-case pages |
| `GET /artifacts/`, `GET /artifacts/<path>` | Artifacts | list; file as attachment with original name, `Range` supported; `403`-style message "This link's downloads have been used. Ask the sender for a new link." once the limit is used |
| `GET /related/`, `GET /related/<job full name>/<number>/…` | Related | only chain members; others `404`; shows Summary, Console/Tests if included, own Related list; never Artifacts/Rerun |
| `POST /rerun` | Re-run | crumb-exempt; own page only; form of string/choice overrides; `429` with message when limits exceeded; `400` on invalid choice; `409` if disabled/not buildable |
| `GET /rerun/status` | Re-run | `{number, result}` of the queued build only |

Anything else under `/share/<id>/` returns `404`; no Stapler traversal into `Run`/`Job` objects.
