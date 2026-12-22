# Contract: Webhook ingress (code host → Plane)

Unauthenticated at the HTTP-session level; authenticated by signature/token. CSRF-exempt, no session, throttled per source IP (reuse DRF throttle classes in `plane/throttles`).

## Endpoints

| Path | Used by | Authentication |
|---|---|---|
| `POST /api/git-sync/hooks/github-app/` | github.com App (instance-wide) | `X-Hub-Signature-256: sha256=<hex>` = HMAC-SHA256(raw body, instance `GITHUB_APP_WEBHOOK_SECRET`) |
| `POST /api/git-sync/hooks/c/<webhook_token>/` | GHES App, GitLab (cloud/self-managed), personal connections | GitHub-style: `X-Hub-Signature-256` with connection secret. GitLab: `X-Gitlab-Token` equal to connection secret |

All comparisons use `hmac.compare_digest`. Unknown `webhook_token` performs a comparison against a dummy secret before refusing.

## Responses

| Case | Status | Body |
|---|---|---|
| Verified, stored, enqueued | `202` | `{"status": "accepted"}` |
| Verified duplicate delivery (same scope + delivery id) | `202` | `{"status": "duplicate"}` |
| Unknown token, bad/missing signature, disconnected connection | `401` | `{"error": "unauthorized"}` (identical in every case) |
| Body > 10 MB | `413` | `{"error": "payload_too_large"}` |
| Malformed JSON after successful verification | `400` | `{"error": "invalid_payload"}` |
| `ping` / `installation` events | `202` | handled (installation deleted/suspended → `needs_reauthorization`) |

Target latency to response: < 1 s (FR-033). Nothing is written to the database before verification succeeds (FR-032).

## Delivery identity and de-duplication

- `provider_delivery_id`: `X-GitHub-Delivery`; GitLab `X-Gitlab-Event-UUID` → `X-Gitlab-Webhook-UUID` → `sha256(body)`.
- `scope_key`: `gh-installation:<payload.installation.id>` (github.com endpoint) or `connection:<connection.id>` (per-connection endpoint).
- `UNIQUE (scope_key, provider_delivery_id)` — one tenant cannot suppress another's deliveries.

## Routing rules (FR-016, FR-034)

1. Receiving scope → candidate connections: the connection itself, or (github.com) active connections with that `installation_id`.
2. Repository: `GitRepository` with `connection ∈ candidates` and `provider_repository_id = payload.repository.id` (GitHub) / `payload.project.id` (GitLab). For self-managed connections the payload repository URL host must equal the connection's base host; otherwise `ignored`.
3. Links: active `GitRepositoryLink` on those repositories only.
4. Reference resolution: identifiers whose project identifier is one of the linked projects' identifiers (FR-020); all others dropped silently.

## Events handled

| Provider | Events |
|---|---|
| GitHub | `create`/`delete` (branch), `push`, `pull_request` (`opened`, `reopened`, `edited`, `ready_for_review`, `converted_to_draft`, `synchronize`, `closed`), `check_suite`/`status` (CI), `repository` (`renamed`, `transferred`, `publicized`, `privatized`), `installation`, `installation_repositories`, `ping` |
| GitLab | `Push Hook`, `Merge Request Hook` (`open`, `reopen`, `update`, `merge`, `close`, draft changes), `Pipeline Hook`, `Project Hook`/system rename where available |

Unhandled event types are stored with status `ignored`.
