# Contract: Webhook ingress & OAuth callbacks (`plane.git_sync.urls`, mounted at `/api/git-sync/`)

These endpoints are unauthenticated in the Plane sense: they are authenticated only by the provider signature (FR-041, FR-047), and they are CSRF-exempt. They do not rate-limit through the user throttle classes. Instead, a per-IP throttle of 50 requests per second guards abuse.

## 1. github.com (Plane's GitHub App)

`POST /api/git-sync/webhooks/github/`

| Header | Use |
|---|---|
| `X-GitHub-Event` | Event type |
| `X-GitHub-Delivery` | Delivery id (dedupe key, `source_key="github.com"`) |
| `X-Hub-Signature-256` | `sha256=<hex>` HMAC-SHA256 of the raw body with `GITHUB_APP_WEBHOOK_SECRET` |

## 2. GHES and GitLab (per connection)

`POST /api/git-sync/webhooks/github-enterprise/{webhook_token}/`: signature as above, using the connection's secret.

`POST /api/git-sync/webhooks/gitlab/{webhook_token}/`

| Header | Use |
|---|---|
| `X-Gitlab-Event` | Event type (`Push Hook`, `Merge Request Hook`, `Pipeline Hook`, `System Hook` (ignored)) |
| `X-Gitlab-Token` | Compared with the connection secret using `hmac.compare_digest` |
| `Idempotency-Key` / `X-Gitlab-Event-UUID` | Delivery id (fallback `sha256(body)`) |

## Processing order (all ingress endpoints)

1. Read the body as a stream, up to `GIT_SYNC_MAX_PAYLOAD_BYTES` (10 MiB). Over the limit, the response is `413` and nothing is processed.
   - A signature cannot be checked on a truncated body. So a header-only sync-log row (`result=rejected`, `error=payload_too_large`, `event_type` and `delivery_id` taken from the headers, `unverified=true`, no payload) is written only when the path's `webhook_token` resolves to an existing connection. These rows are throttled to 1 per connection per minute.
   - On the shared github.com endpoint the request cannot be tied to a workspace, so nothing is stored.
2. Resolve the connection by `webhook_token`. If none is found, run a dummy constant-time compare and respond **`401 {"error":"unauthorized"}`**.
3. Verify the signature or token in constant time. On failure, respond with the **same** `401` body and headers, and store nothing.
4. If the feature is disabled for the workspace (github.com: for all routed workspaces), respond `202` and store nothing.
5. Parse JSON. If it is malformed, store a `GitEventDelivery(status=rejected)` plus a log row, and respond `400 {"error":"malformed_payload"}`.
6. Host check (GHES/GitLab): the repository/project web URL host must equal `connection.host`, or the delivery is `rejected` (FR-018). github.com: there must be at least one connection with a matching `installation.id`, or the delivery is `ignored`.
7. `INSERT … ON CONFLICT (source_key, delivery_id) DO NOTHING`. A duplicate returns `202 {"status":"duplicate"}`.
8. `transaction.on_commit(process_delivery.delay)`, then `202 {"status":"accepted"}`. The target is ≤ 1 s (FR-042).

Steps 1–3 must not log the body, the headers containing secrets, or the token from the path. The access log must mask `webhook_token` (a path segment), because it identifies the connection.

## Normalized events (produced by `providers/*.normalize`)

| Normalized | GitHub source | GitLab source | Mappable key |
|---|---|---|---|
| `branch_created` | `create` (ref_type=branch) / `push` with `created=true` | `Push Hook` with `before=000…0` | `branch_created` |
| `push` | `push` | `Push Hook` | closing keywords on the default branch |
| `pr_opened` | `pull_request.opened`/`reopened` | MR `open`/`reopen` | `pr_opened` |
| `pr_ready` | `pull_request.ready_for_review` | MR `update` with draft→false | `pr_ready_for_review` |
| `pr_edited` | `pull_request.edited`/`synchronize` | MR `update` | (references + summary) |
| `pr_merged` | `pull_request.closed` + `merged=true` | MR `merge` | `pr_merged` + closing keywords |
| `pr_closed` | `pull_request.closed` + `merged=false` | MR `close` | `pr_closed_unmerged` |
| `ci_status` | `check_suite`, `check_run`, `status` | `Pipeline Hook` | — |
| `repo_changed` | `repository.renamed/transferred/deleted/publicized/privatized` | `Project Hook` (system) / refresh on access | — |
| `installation_changed` | `installation.*`, `installation_repositories.*` | — | — (status updates) |

## OAuth callback

`GET /api/git-sync/oauth/{provider}/callback/?code=…&state=…`
- The user must be signed in, with the same user and session that started the flow (R10).
- The state is consumed with `GETDEL`. A missing, expired, reused or mismatched state redirects to `{WEB_URL}/settings/profile/connections?error=invalid_state`, and no connection is created or changed (US7-2).
- On success, the code is exchanged through the safe HTTP client, the provider user is fetched, and the personal `GitConnection` is upserted. The callback then redirects to `…/settings/profile/connections?connected=1`.

`GET /api/git-sync/github/install/callback/?installation_id=…&setup_action=install&state=…`
- The state is bound to the workspace admin, session and workspace.
- The installation is verified with the App JWT (`GET /app/installations/{id}`), and the github.com workspace connection is upserted.
- The callback redirects to the workspace Git Sync settings page.
