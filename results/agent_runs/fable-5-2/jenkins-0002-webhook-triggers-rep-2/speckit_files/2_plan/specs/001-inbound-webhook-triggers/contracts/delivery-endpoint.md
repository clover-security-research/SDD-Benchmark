# Contract: Delivery Endpoint

Audience: senders (GitHub, GitLab, Bitbucket Cloud, internal tools). Requirements: FR-015 – FR-031.

## Request

```text
POST <jenkins-root>/webhook/<hook-id>/[?name=value&…]
```

- No Jenkins login, no CSRF crumb. The hook's secret is the only credential.
- Body: JSON (`application/json`), at most 5 MB (5 242 880 bytes). GitHub preset also accepts `application/x-www-form-urlencoded` with a `payload` field containing the JSON.
- The trailing slash is optional.

### Per preset

| Preset | Proof of the secret | Event | Delivery ID | Ref used by the ref pattern |
|---|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | `X-GitHub-Event` | `X-GitHub-Delivery` | `$.ref` |
| GitLab | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | `$.ref`, else `$.object_attributes.target_branch` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex>` | `X-Event-Key` | `X-Request-UUID` | `$.push.changes[0].new.name` |
| Generic | `X-Jenkins-Signature: sha256=<hex>` | body field `event`, default `trigger` | `X-Jenkins-Delivery` | `$.ref` |

`<hex>` = lower- or upper-case hex of HMAC-SHA256 over the **exact body bytes** with the hook's secret as key.

Delivery ID: optional; if absent Jenkins generates one. If present: 1–128 characters from `A–Z a–z 0–9 - _ . :`.

### Query string

Only names listed on the hook as **allowed in the URL** are used, and they override the value mapped from the body. `callback_url` is honoured only if listed. Everything else is ignored and shown as ignored on the delivery. The query string is not covered by any signature.

### Generic example (shown on the hook page with a placeholder)

```sh
BODY='{"event":"trigger","ref":"refs/heads/main"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" -hex | sed 's/^.* //')
curl -X POST "https://jenkins.example.com/webhook/<hook-id>/" \
  -H 'Content-Type: application/json' \
  -H "X-Jenkins-Signature: sha256=$SIG" \
  -H "X-Jenkins-Delivery: $(uuidgen)" \
  --data-binary "$BODY"
```

## Responses

| Status | When | Body | Recorded |
|---|---|---|---|
| `202 Accepted` | Secret verified (hook enabled or disabled; also for a duplicate) | `{"delivery":"<delivery id>"}` (`application/json`) | Delivery |
| `400 Bad Request` | Secret verified, sender delivery ID invalid | fixed text | no |
| `403 Forbidden` | Credential missing, malformed, or not matching — identical response in all three cases | fixed text | Rejected attempt (no body, no credentials) |
| `404 Not Found` | Unknown hook ID, or feature switched off | — | no |
| `405 Method Not Allowed` | Not `POST` | — | no |
| `413 Content Too Large` | Body over 5 MB (by `Content-Length`, or while reading) | fixed text | no |
| `503 Service Unavailable` | Background backlog full; `Retry-After: 30` | fixed text | no — a retry with the same ID is not a duplicate |

`202` means "authenticated and durably recorded". Filtering, mapping and build scheduling happen afterwards; their result is visible in the job's Deliveries view and API, not in this response.

## Guarantees

- The secret comparison takes the same time whatever part of the presented value is correct.
- Two authenticated deliveries to the same hook with the same delivery ID, within the hook's retained history, start builds at most once — including when they arrive simultaneously. The later one is recorded as `duplicate`. Rejected attempts never count.
- A delivery acknowledged with `202` is processed even if the controller restarts.
- A build is started on a job only if the hook's owner currently exists and may build that job.
- Nothing in the request can influence the identity a build runs under.

## Outcomes (visible in Deliveries)

`triggered`, `filtered` (event not selected, ref does not match, body could not be read), `duplicate`, `disabled`, `not started` (passed the filters, no target could be started), `rejected`.

## Mapping rules

- Path notation: `$`, `.name`, `['name']`, `[n]`.
- Missing path or JSON `null` → parameter omitted (job default applies). Object/array → its JSON text. Values are cut to 4 KB.
- Each started job receives only parameters it defines; values pass the job's normal parameter validation; a rejected value means that job is not started.
- `callback_url` is never passed to builds.
