# Contract: Inbound provider webhooks

These endpoints are called by GitHub and GitLab, not by Plane clients. They take no session, no API key and no CSRF token; the only credential is the provider signature or token.

## Endpoints

| Path | Used by | Secret |
|------|---------|--------|
| `POST /api/git-sync/webhooks/c/<webhook_key>/` | GitLab (cloud and self-managed) connections, GitHub Enterprise Server connections, personal connections | that connection's own webhook secret |
| `POST /api/git-sync/webhooks/github/` | the Plane GitHub App on github.com | the app's webhook secret (instance setting) |

`<webhook_key>` is a random value generated for the connection. It identifies the connection; it is not a credential and is not sufficient on its own.

## Request

| Provider | Headers read | Authentication |
|----------|--------------|----------------|
| GitHub / GHES | `X-GitHub-Event`, `X-GitHub-Delivery`, `X-Hub-Signature-256` | HMAC-SHA256 of the **raw request body** with the secret, hex, constant-time comparison. `X-Hub-Signature` (SHA-1) alone is not accepted |
| GitLab | `X-Gitlab-Event`, `X-Gitlab-Event-UUID`, `X-Gitlab-Token` | constant-time comparison of the token with the secret |

Body: the provider's JSON payload, at most `GIT_SYNC_WEBHOOK_MAX_BODY_BYTES` (default 5 MB).

## Responses

| Situation | Response |
|-----------|----------|
| Authenticated, new delivery | `202 {"status": "accepted"}` within 1 s; processing is asynchronous |
| Authenticated, delivery id already seen **on this connection** | `202 {"status": "accepted"}`; nothing further happens |
| Missing or wrong signature/token | `400 {"error": "Delivery rejected"}` |
| Unknown `webhook_key` | `400 {"error": "Delivery rejected"}` |
| Body over the size limit | `400 {"error": "Delivery rejected"}` |
| Connection not active, or Git Sync off for its workspace | `400 {"error": "Delivery rejected"}` |
| Malformed JSON, missing event headers | `400 {"error": "Delivery rejected"}` |
| Rate limit exceeded | `429` with `Retry-After` |

All rejections are byte-identical and are produced after the same work (an HMAC/token comparison is performed even when the key is unknown), so a caller cannot tell whether a connection exists (FR-022). Rejected requests are never stored as deliveries and never appear as valid entries in the sync log.

Rate limits: per `webhook_key` (hashed; applied whether or not the key exists) and per client IP. Defaults: 600 deliveries/min per connection, 120 rejected requests/min per IP.

## Guarantees

1. **Authentication precedes everything** — no payload field is read, stored or acted on before the signature check passes (FR-021).
2. **Reach is bounded by the receiving connection** — the repository id in a payload is matched only against repositories of the connection that authenticated the delivery. A payload naming any other repository is recorded as `rejected` and has no effect. On the shared github.com endpoint the receiving connections are those securely bound to the payload's installation id.
3. **De-duplication is per connection** — the key is (`connection`, delivery id). The same delivery id on another connection is an unrelated delivery (FR-024).
4. **Payloads are hints** — for pull/merge-request events Plane re-reads the object from the provider through the connection before recording or acting (research R-5).
5. **No loss after acknowledgement** — a `202` means the delivery is stored; a sweeper re-enqueues deliveries that were not picked up; failed processing is retried with back-off and recorded (FR-023).

## Events handled

| Normalised event | GitHub | GitLab | Effect |
|------------------|--------|--------|--------|
| Branch created | `create` (ref_type `branch`), `push` with `created` | Push Hook with zero `before` | Record branch, resolve references, *branch created* automation |
| Branch deleted | `delete`, `push` with `deleted` | Push Hook with zero `after` | Mark branch deleted |
| Push | `push` | Push Hook | Store referencing commits; closing keywords when the ref is the default branch |
| PR opened / reopened / edited / synchronised | `pull_request` | Merge Request Hook | Upsert PR, recompute references, *PR opened* automation, schedule summary comment |
| PR ready for review | `pull_request` `ready_for_review` | Merge Request Hook (draft flag cleared) | *PR ready* automation |
| PR merged / closed | `pull_request` `closed` | Merge Request Hook `merge` / `close` | *PR merged* (+ closing keywords) / *PR closed* automation |
| CI status | `check_suite`, `status` | Pipeline Hook | Update PR `ci_status` |
| Repository renamed / transferred / visibility changed | `repository` | re-read on next event; project hooks where available | Refresh path; pause summary comment if it became public |
| Access removed | `installation` `deleted`/`suspend`, `installation_repositories` `removed` | 401/403/404 on next call | Mark connection or link as needing attention |
| Anything else | — | — | Stored as `ignored` |

Exact header and event names are to be confirmed against current provider documentation during implementation (research, items marked **[verify]**).

## Webhook registration by Plane

Where Plane registers the hook itself (FR-008) it subscribes only to the events above, sets the address above and the connection's secret, and enables TLS verification on the provider side whenever Plane's public URL is HTTPS. The hook id is stored so it can be removed when the connection or link is removed.
