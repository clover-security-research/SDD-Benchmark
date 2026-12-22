# Contract: Delivery Endpoint

**Handler**: `jenkins.webhooks.WebhookRootAction` (`UnprotectedRootAction`, URL name `webhook`)
**Requirements**: FR-011 – FR-018, FR-040, edge cases (oversize, queue full, feature off)

## Request

```http
POST {JENKINS_URL}/webhook/{hookId}/[?query]
Content-Type: application/json | application/x-www-form-urlencoded (GitHub "payload=" only)
<preset headers>

<body ≤ 5 MB>
```

- No Jenkins login, session, API token or crumb is required or used. Any `Authorization` header is ignored for
  authentication and redacted in history.
- Path: exactly one segment `{hookId}` with optional trailing slash. Extra segments → `404`.
- Methods other than `POST` → `405` (nothing recorded).

### Preset headers

| Preset | Proof (required) | Event | Delivery ID (optional) |
|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` = HMAC-SHA256(secret, rawBody) | `X-GitHub-Event` | `X-GitHub-Delivery` |
| GitLab | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex>` = HMAC-SHA256(secret, rawBody) | `X-Event-Key` | `X-Request-UUID` |
| Generic | `X-Jenkins-Signature: sha256=<hex>` = HMAC-SHA256(secret, rawQuery + "\n" + rawBody) | body `event` (default `trigger`) | `X-Jenkins-Delivery` |

`rawQuery` is the query string exactly as sent after `?` (without `?`; empty string if none). Hex is lowercase or
uppercase (case-insensitive compare after decoding). Comparisons are constant-time.

Generic signing example (documented on the hook page and in help):

```sh
BODY='{"event":"deploy","service":"web","env":"staging"}'
QUERY='ENV=prod-eu'
SIG=$(printf '%s\n%s' "$QUERY" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -X POST "$JENKINS_URL/webhook/$HOOK_ID/?$QUERY" \
  -H 'Content-Type: application/json' \
  -H "X-Jenkins-Signature: sha256=$SIG" \
  -H "X-Jenkins-Delivery: $(uuidgen)" \
  --data-binary "$BODY"
```

## Responses

Evaluated in this order:

| # | Condition | Status | Body | Recorded |
|---|---|---|---|---|
| 1 | Feature disabled (`-Djenkins.webhooks.enabled=false`) | `404` | Jenkins default | nothing |
| 2 | Unknown hook ID (or job deleted) | `404` | Jenkins default | nothing |
| 3 | Body > 5 MB (`Content-Length` or streamed count) | `413` | `{"error":"body too large"}` | `rejected` "body too large", no body |
| 4 | Missing/invalid proof | `403` | `{"error":"invalid signature"}` | `rejected` in rejected history, no body |
| 5 | Hook disabled | `202` | `{"delivery":"<id>"}` | `disabled` |
| 6 | Duplicate (id or fingerprint of a non-rejected delivery) | `202` | `{"delivery":"<id>"}` | `duplicate`, reason names earlier delivery |
| 7 | Dispatcher queue full (10,000) | `503` + `Retry-After: 30` | `{"error":"controller busy"}` | `failed` "controller busy" |
| 8 | Otherwise | `202` | `{"delivery":"<id>"}` | `received`, then processed asynchronously |

- Responses are `application/json;charset=UTF-8`. `202` is sent before filtering/mapping/scheduling (FR-014).
- Error bodies never reveal whether a secret was close, which job a hook belongs to, or the hook name.
- `<id>` is the provider delivery ID or a generated UUID.

## Asynchronous processing (after `202`)

1. Parse body (JSON; or form `payload=` for GitHub). Failure → `failed` "body is not valid JSON".
2. Determine event. Forge preset without event header → `filtered` "no event type".
3. Event not selected → `filtered` "event `<e>` is not selected".
4. Ref pattern set and ref missing / not matching → `filtered` "ref `<r>` does not match `<pattern>`".
5. Evaluate mappings; Generic: apply query parameters on top; resolve callback URL (see
   [callback.md](./callback.md)).
6. Resolve owner (or redelivering user); missing user or no Item/Build on hook's job → `failed` with reason
   ("hook owner `<u>` no longer exists" / "hook owner is not permitted to build this job").
7. Schedule hook's job + deduplicated also-start jobs, each with only its defined parameters, a
   `WebhookCause` and a `WebhookAuthorizationAction`. Not found / not permitted → per-job note
   "not started: job not found or not permitted". Outcome `triggered`.

## Recorded headers

Stored as received except: `X-Gitlab-Token`, `Authorization`, `Cookie`, `Proxy-Authorization` → `[redacted]`;
`X-Hub-Signature-256`, `X-Hub-Signature`, `X-Jenkins-Signature` → `[signature valid]` / `[signature invalid]`.
