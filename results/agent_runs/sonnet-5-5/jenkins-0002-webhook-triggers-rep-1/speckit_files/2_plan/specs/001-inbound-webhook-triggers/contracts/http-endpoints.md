# HTTP contracts

## `POST /webhook/<hook-id>/` (sender, no Jenkins login, no crumb)
- Body: JSON, or form-encoded `payload=` (GitHub). Max 5 MB (else `413`, nothing stored).
- Auth by preset: GitHub `X-Hub-Signature-256`; Bitbucket Cloud `X-Hub-Signature`; Generic `X-Jenkins-Signature` (all `sha256=<hex HMAC of raw body>`); GitLab `X-Gitlab-Token`.
- Event: `X-GitHub-Event` / `X-Gitlab-Event` / `X-Event-Key`; Generic: body `event` (default `trigger`).
- Delivery ID: `X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID`, `X-Jenkins-Delivery`, else generated.
- Query: build parameters (override mapped values), `callback_url`.
- Responses: `202 {"delivery":"<id>"}` (accepted, also for disabled hooks, duplicates and filtered), `403` (missing/invalid secret), `404` (unknown hook), `413`, `503` (queue full, with `Retry-After`).

## Job pages (`<job>/webhooks/`) – Stapler, POST with crumb for changes
| Path | Method | Permission |
|---|---|---|
| `/` , `/hook?id=` , change log | GET | Item/Read |
| `/deliveries`, `/delivery?hook=&id=` | GET | Item/Read + Item/Build |
| `/create`, `/save`, `/delete`, `/toggle`, `/regenerateSecret`, `/takeOwnership`, `/convertRemoteTrigger` | POST | Item/Configure |
| `/redeliver` | POST | Item/Configure + Item/Build (runs as acting user) |

## JSON API
- `GET <job>/webhooks/api/json` – hooks, no secrets (Item/Read).
- `GET <job>/webhooks/api/json?tree=...` for deliveries at `<job>/webhooks/deliveries/api/json` (Item/Read + Item/Build), headers masked.
- `POST <job>/webhooks/redeliver` as above.

## Admin
`/manage/configure` section "Webhooks" (Overall/Administer): workers, history size, callback timeout, destination rules.
