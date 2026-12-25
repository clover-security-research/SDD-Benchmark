# Contract: Inbound Provider Webhooks

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Plan**: [plan.md](../plan.md)

Provider → Plane deliveries. These endpoints are unauthenticated by session or API key; authenticity comes only from the provider signature or token (FR-006). Both return quickly after storing the delivery (FR-037).

## Endpoints

| Method | Path | Purpose | Auth |
|---|---|---|---|
| POST | `/api/git-sync/webhooks/github/app/` | Shared GitHub App delivery address for github.com (one per instance) | `X-Hub-Signature-256` against the App webhook secret |
| POST | `/api/git-sync/webhooks/connections/<connection_id>/` | Per-connection address for GitHub Enterprise Server and self-managed GitLab (and GitHub repo webhooks where used) | GitHub: `X-Hub-Signature-256` with the connection secret. GitLab: `X-Gitlab-Token` equals the connection secret (constant-time compare) |

The per-connection path uses the connection UUID, not the secret. The secret is never in the URL.

## Request handling (both endpoints)

1. Read the raw body (`request.body`) before any parsing; reject if larger than the configured maximum (default 5 MB).
2. Resolve the connection (per-connection path) or the GitHub App (shared path). Unknown or disabled connection → `404`, no storage.
3. Verify. Failure → `401`, no storage, no processing. The response body never says which check failed.
4. Parse JSON; determine `event_type` from `X-GitHub-Event` or `X-Gitlab-Event`. Unsupported event types are stored with `status=skipped`.
5. `delivery_id` = `X-GitHub-Delivery` or `X-Gitlab-Event-UUID`; if absent, SHA-256 of (event_type + body). Insert `GitSyncDelivery`; on unique violation (`host_key, delivery_id`) → `200` with `{"status": "duplicate"}`.
6. `transaction.on_commit` → enqueue `git_sync_process_delivery(delivery_id)`.
7. Respond `202 Accepted`.

## Responses

| Status | When | Body |
|---|---|---|
| `202` | Stored and queued | `{"status": "accepted", "delivery": "<uuid>"}` |
| `200` | Duplicate delivery id | `{"status": "duplicate"}` |
| `401` | Signature or token did not verify | `{"detail": "unauthorized"}` |
| `404` | Unknown or disabled connection | `{"detail": "not found"}` |
| `413` | Body over limit | `{"detail": "payload too large"}` |

## Events processed (v1)

| Provider | Event | Used for |
|---|---|---|
| GitHub | `pull_request` (opened, edited, ready_for_review, converted_to_draft, closed, reopened, synchronize) | References, panel, state automation, summary comment |
| GitHub | `push` | Branch created (`created=true`), commits, commit-message references, closing keywords on default branch |
| GitHub | `create` (ref_type=branch) | Branch creation references |
| GitHub | `check_suite` / `check_run` | CI status on branches and PRs |
| GitLab | `Merge Request Hook` (open, update, merge, close, reopen; draft flag) | As GitHub `pull_request` |
| GitLab | `Push Hook` | As GitHub `push` |
| GitLab | `Pipeline Hook` | CI status |

Other events: stored, `status=skipped`, logged.

## Processing guarantees

- At-least-once processing with idempotent effects (FR-026): reprocessing a delivery yields no new activity or state change (`AutomationApplication` unique key).
- Processing for one pull request is serialized with a Redis lock keyed by `(repository, provider_number)`.
- Events older than the stored `updated_at_provider` for the same pull request do not overwrite its fields (Edge Case: out-of-order).

## Security

- Signature/token compare uses `hmac.compare_digest`.
- Raw payload is stored but never included in error reports (FR-043) or logs; log entries carry only the redacted fields in data-model.md.
- These endpoints are excluded from session/CSRF middleware (`csrf_exempt`) and from request logging of headers.
