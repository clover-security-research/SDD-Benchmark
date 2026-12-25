# Contract: Inbound provider events

Code: `plane/app/views/git_sync/webhook.py`, routed from `plane/app/urls/git_sync.py`. These are the only Git Sync endpoints reachable without a Plane session or API key.

## Addresses

| Address | Used by | Secret |
|---|---|---|
| `POST /api/git-sync/webhooks/github/` | The instance's github.com GitHub App | Instance key `GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET` |
| `POST /api/git-sync/webhooks/<webhook_id>/` | One GitHub Enterprise Server, GitLab or personal connection | That connection's webhook secret |

`<webhook_id>` is a random UUID that is not the connection's primary key and stops resolving the moment the connection is disconnected.

## Request handling, in this order

| # | Step | Failure response |
|---|---|---|
| 1 | Method is `POST`; `Content-Length` present and ≤ `GIT_SYNC_MAX_WEBHOOK_BYTES` (default 5 MB); body read with the same hard cap | `405` / `413 {"error": "payload too large"}` |
| 2 | Per-source-IP throttle (300/min) | `429` |
| 3 | Authenticate over the **raw bytes**: GitHub `X-Hub-Signature-256: sha256=<hex>` (HMAC-SHA256); GitLab `X-Gitlab-Token`. Constant-time comparison. Unknown `webhook_id`, disconnected connection, missing header, malformed header and wrong secret all take the same code path (comparison against a dummy secret) | `401 {"error": "invalid signature"}` — identical body and status in every case (FR-023) |
| 4 | Per-connection throttle (600/min; counted only after step 3 succeeded) | `429`, `Retry-After` |
| 5 | Feature flag for the connection's workspace | `202` — acknowledged, nothing stored |
| 6 | Insert `GitEventDelivery(connection, delivery_id, event_type, payload, status=received)`; duplicate `(connection, delivery_id)` → skip step 7 | `202` |
| 7 | Enqueue `plane.bgtasks.git_sync_task.process_delivery(delivery_id)` | |
| 8 | Respond | `202 {"status": "accepted"}` |

Nothing before step 3 touches the database except the connection lookup; nothing before step 6 stores any part of the body. The view does no provider calls and no reference parsing, which is what keeps the acknowledgement under 1 second (FR-026).

For the shared github.com address, after step 3 the body's `installation.id` selects the active github.com connections holding that installation; steps 4–7 run once per connection. A signed event for an installation no workspace has attached is acknowledged and dropped. `installation` / `installation_repositories` events update connection status (`deleted`, `suspend` → `needs_reauth`).

Delivery id: `X-GitHub-Delivery`; GitLab `X-Gitlab-Event-UUID`, else `Idempotency-Key`, else `sha256(body)`.

## Processing guarantees (`process_delivery`)

1. Loads the delivery and its connection; stops if the connection is not `active`/`degraded` or the flag is off.
2. Resolves the repository **only** as `GitRepository(connection_id=delivery.connection_id, external_id=<payload repository id>)`. Host names, URLs, owner names and workspace hints inside the payload are never used to select data (FR-024). No match, or no active link → status `ignored`.
3. Upserts the branch / PR / commit on its natural key, ignoring updates older than what is stored.
4. Parses references ([research R17](../research.md)), resolving identifiers only within projects that hold an active link to that repository; caps at 50 per PR/commit and records truncation in `notes`.
5. Runs state automation ([research R13](../research.md)) and schedules the summary comment ([research R14](../research.md)).
6. Sets `processed` / `failed` with a fixed error code. Retries (provider unavailable while checking permissions, etc.) keep the same delivery row.

Re-delivery, replay and out-of-order arrival produce no duplicate panel entry, state change or activity (SC-010).

## Events consumed

| Provider | Events |
|---|---|
| GitHub | `create` (branch), `delete` (branch), `push`, `pull_request` (`opened`, `edited`, `ready_for_review`, `converted_to_draft`, `closed`, `reopened`, `synchronize`), `check_suite` / `status` (CI), `repository` (`renamed`, `transferred`, `publicized`, `privatized`, `deleted`), `installation`, `installation_repositories`, `ping` |
| GitLab | `Push Hook`, `Merge Request Hook`, `Pipeline Hook`, system-level project rename/visibility changes where delivered |

Anything else is stored as `ignored`.

## What a caller can learn

Only `202`, `401`, `413`, `429`. The response never depends on whether an identifier, project, repository or work item exists (FR-029 "no signal visible on the code host").
