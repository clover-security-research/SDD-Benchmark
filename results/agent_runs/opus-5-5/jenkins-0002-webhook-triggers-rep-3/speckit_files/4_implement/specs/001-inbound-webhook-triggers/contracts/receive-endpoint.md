# Contract: Receive Endpoint

**Covers**: FR-016 … FR-025, FR-051; US1, US4, US7, US10. Implemented by `jenkins.webhooks.receive.WebhookRootAction`.

## Request

```http
POST <jenkins-root>/webhook/<hook-id>/[?<query>]
Content-Type: application/json | application/x-www-form-urlencoded (GitHub "payload=" only)
<preset headers, see below>

<body ≤ 5 MB>
```

- No Jenkins authentication, no CSRF crumb (exempted by `WebhookCrumbExclusion` for `/webhook/` only).
- Trailing slash optional. Any method other than `POST` → `405`.
- `<hook-id>`: 40 lowercase hex characters.

### Preset headers

| Preset | Authentication (required) | Event | Delivery ID |
|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(secret, body)>` | `X-GitHub-Event` | `X-GitHub-Delivery` |
| GitLab | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex HMAC-SHA256(secret, body)>` | `X-Event-Key` | `X-Request-UUID` |
| Generic | `X-Jenkins-Signature: sha256=<hex HMAC-SHA256(secret, T "\n" Q "\n" B)>`; optional `X-Jenkins-Timestamp: <unix seconds>` (required if hook has `requireTimestamp`) | body `event` field, default `trigger` | `X-Jenkins-Delivery` |

Generic canonical string: `T` = timestamp header value or empty; `Q` = raw query string as sent (no leading `?`, empty if none); `B` = raw body bytes. Timestamp window ±300 s.

If the delivery-ID header is absent a UUID is generated.

## Processing order (request thread)

1. Feature disabled → `404` (endpoint not routed).
2. Hook ID unknown → `404`, nothing recorded.
3. `Content-Length` > 5 MB or streamed body exceeds 5 MB → `413`; rejected-attempt summary "payload too large".
4. Authenticate per preset (constant-time). Failure → `403`; `RejectedAttempt` (rate-limited summary).
5. Hook disabled → `202`, delivery recorded `disabled`.
6. Atomic duplicate claim (per hook). Already claimed → `202`, recorded `duplicate`.
7. Inbox full (> 10,000 waiting) → `503` with `Retry-After: 30`; the duplicate claim is released.
8. Durable inbox write → `202`.

## Responses

| Status | Body | When |
|---|---|---|
| `202 Accepted` | `{"delivery":"<delivery-id>"}` (`application/json`) | Authenticated (enabled, disabled, or duplicate) |
| `403 Forbidden` | `{"error":"forbidden"}` | Authentication failed (no detail on which check) |
| `404 Not Found` | empty | Unknown hook / feature off |
| `405 Method Not Allowed` | empty | Not POST |
| `413 Content Too Large` | `{"error":"payload too large"}` | > 5 MB |
| `503 Service Unavailable` | `{"error":"busy"}` + `Retry-After: 30` | Receive buffer full |

Filtering, mapping and scheduling happen **after** the `202` (FR-020). Errors in those steps appear only in delivery history.

## Asynchronous outcomes (recorded on the Delivery)

| Outcome | Reason examples |
|---|---|
| `triggered` | "started 4 builds" |
| `filtered` | "event `issues` not selected"; "ref `refs/heads/feature/x` does not match `refs/heads/main`"; "no ref in payload; ref pattern `refs/heads/main` set" |
| `duplicate` | "delivery `abc` already accepted at 2026-12-10T09:12:03Z" |
| `disabled` | "hook is disabled" |
| `failed` | "body is not valid JSON"; "all targets skipped"; "hook configuration not validated" |

## Query-string parameters

- Generic: each `name=value` pair (URL-decoded; last wins) is a candidate build parameter overriding body mappings; `callback_url` selects the callback URL (subject to policy); `token` is masked in history.
- Other presets: ignored; names listed under `ignoredQueryParameters`.
