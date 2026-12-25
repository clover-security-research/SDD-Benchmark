# Contract: Git Sync REST API

Three surfaces, following the repository's existing split:

| Surface | Prefix | Auth | Code |
|---|---|---|---|
| App API | `/api/` | Session cookie (+ CSRF) | `plane/app/views/git_sync/`, `plane/app/urls/git_sync.py` |
| Public API | `/api/v1/` | `X-Api-Key` | `plane/api/views/git_sync.py`, `plane/api/urls/git_sync.py` |
| Instance admin | `/api/instances/` | Instance-admin session | existing `plane/license/api/` |

## Rules that apply to every endpoint

1. **Flag** — `GitSyncEnabledPermission` runs first; when Git Sync is off for the workspace every route below answers `404` (FR-055).
2. **Workspace scoping** — the workspace is taken from `<slug>`; every id in the path or body (connection, repository, link, project, state, work item, delivery) is looked up *filtered by that workspace* and, where a project is in the path, by that project. A foreign id answers `404`, the same as a non-existent one (FR-025).
3. **No secrets out** — no response, error or validation message contains a token, private key, client secret, refresh token or webhook secret. The only exception is `webhook_secret` in the `201` of connection create and the `200` of `rotate-webhook-secret`, returned once (FR-007, FR-009). Write-only request fields are marked 🔒.
4. **Roles** use the existing meanings: *WS admin* = `WorkspaceMember.role 20`; *WS member* = role ≥ 15 (guests excluded); *project admin* = `ProjectMember.role 20` (or WS admin who is a project member, as `allow_permission` already grants); *editor* = project role ≥ 15; *viewer* = any active project member, subject to `issue_hidden_from_guest`.
5. **Errors** — `{"error": "<human message>", "code": "<stable_code>"}`. Provider and network failures are mapped to fixed codes (`destination_not_allowed`, `provider_unauthorized`, `provider_unavailable`, `provider_rejected`, `repository_not_accessible`, `branch_exists`, …); raw provider bodies are shown only by *Test connection*, scrubbed.
6. **Throttles** (DRF `SimpleRateThrottle`, keyed by user id): `git_sync_test` 10/min, `git_sync_browse` 60/min, `git_sync_action` 20/min, `git_sync_replay` 30/min, `git_sync_oauth` 10/min.
7. Lists use the repository's cursor paginator.

## Objects

**Connection** (read shape — identical on every surface)

```json
{
  "id": "uuid", "kind": "workspace|personal",
  "provider": "github|github_enterprise|gitlab|gitlab_self_managed",
  "base_url": "https://git.example.com", "is_insecure_http": false,
  "account": {"id": "123", "login": "acme"},
  "status": "active|degraded|needs_reauth", "status_reason": "",
  "connected_by": {"id": "uuid", "display_name": "…"},
  "owner": null, "is_shared": false, "is_mine": false,
  "has_ca_bundle": false, "trust_host_emails": false,
  "webhook": {"url": "https://plane.example.com/api/git-sync/webhooks/<uuid>/", "registered": true},
  "supports_personal_connections": true,
  "created_at": "…"
}
```

**RepositoryLink**: `id`, `project_id`, `repository {id, full_path, web_url, visibility, default_branch, is_missing}`, `connection {id, kind, provider, account.login, owner.display_name}`, `state_mappings`, `merged_requires_closing_keyword`, `public_details_opt_in`, `needs_connection`, `mapping_error`, `created_by`, `created_at`.

**Development** (per work item):

```json
{
  "branches": [{"id": "uuid", "name": "web-123-fix-login", "repository": "acme/web", "url": "https://…", "is_deleted": false}],
  "pull_requests": [{"id": "uuid", "number": 42, "title": "Fix login redirect (web-123)", "author": "octocat",
                     "state": "open|draft|merged|closed", "is_draft": false, "ci_status": "success",
                     "repository": "acme/web", "url": "https://…", "is_closing": true}],
  "commits": [{"id": "uuid", "sha": "abc1234…", "message": "…", "author": "octocat", "committed_at": "…", "url": "https://…"}],
  "commits_total": 37,
  "actions": {"can_create_branch": true, "can_open_draft_pr": true, "repositories": [{"link_id": "uuid", "full_path": "acme/web"}]}
}
```

`commits` holds at most the 20 most recent (FR-031). All strings are plain text; `url` is empty unless it is an `http(s)` URL on the connection's own host (FR-033).

## App API

### Workspace connections

| Method & path (under `/api/workspaces/<slug>/git-sync/`) | Role | Behaviour |
|---|---|---|
| `GET connections/` | WS member | Connections the caller can use — workspace connections, shared personal connections — plus the caller's own (FR-012). Query `usable_for_project=<uuid>` narrows to those the caller may link through. |
| `POST connections/test/` | WS admin | Body as create, or `{"connection_id"}` to test stored credentials. Returns `{"checks": [{"name": "version", "status": 200, "duration_ms": 41, "body_excerpt": "…≤2KB…"}, {"name": "account", …}], "ok": true}`. Outbound policy applies; excerpt scrubbed; `git_sync_test` throttle (FR-006). |
| `POST connections/` | WS admin | Create GHES / GitLab connection. Body: `provider`, `base_url`, `insecure_http_acknowledged`, `ca_bundle`, `trust_host_emails`, and 🔒 `access_token` (GitLab) **or** 🔒 `app_id` + `private_key` (GHES), optional 🔒 `oauth_client_id` + `oauth_client_secret`. Server runs the test, stores credentials, generates the webhook secret, tries to register the webhook. `201` = Connection + `"webhook_secret": "…"` + `"webhook_manual_setup": {…} \| null`. |
| `POST connections/github/install/` | WS admin | Starts the github.com App installation flow. `200 {"redirect_url": "https://github.com/apps/<slug>/installations/new?state=…"}` (FR-011). |
| `GET connections/<id>/` | WS member, and `can_use` or WS admin | Connection. |
| `PATCH connections/<id>/` | WS admin (workspace kind only) | `trust_host_emails`, `ca_bundle`, credentials. Changing `base_url` or https→http without a full set of new credentials → `400 credentials_required` (FR-010). A personal connection → `403`. |
| `POST connections/<id>/rotate-webhook-secret/` | WS admin (workspace kind) | New secret returned once; old one stops working. |
| `DELETE connections/<id>/` | WS admin (any kind), owner (own personal) | Disconnect: remove provider webhook (best effort), erase secrets, disable address, flag links (FR-013). WS admins may delete — but not read details of, edit, test or use — someone else's personal connection (FR-017). `204`. |
| `GET connections/<id>/repositories/?search=&cursor=` | Project admin of at least one project **and** `can_use` | Live repository browser through the connection (FR-021). `git_sync_browse` throttle. Returns `[{external_id, full_path, visibility, default_branch, web_url}]`. |

`GET /api/git-sync/github/setup/` — browser callback for the installation flow. Requires a session; verifies single-use `state`, exchanges `code`, confirms the installation is in `GET /user/installations` for that user, creates the connection, redirects to `/<slug>/settings/integrations/git-sync/?connected=<id>` or `…?error=<code>`. No other redirect target exists.

### Personal connections

| Method & path | Role | Behaviour |
|---|---|---|
| `GET /api/users/me/git-sync/connections/` | signed-in user | The caller's personal connections across their workspaces. |
| `POST /api/workspaces/<slug>/git-sync/personal-connections/authorize/` | WS member | Body `{"provider", "host_connection_id"?}`. Returns `{"redirect_url"}` to the code host's authorize page with minimal identity scope, PKCE and a session-bound single-use state (FR-014, FR-015). |
| `POST …/personal-connections/<id>/share/authorize/` | owner only | Body `{"acknowledged": true}` required. Returns `{"redirect_url"}` requesting the sharing scopes (FR-016). |
| `POST …/personal-connections/<id>/unshare/` | owner only | Erases stored tokens, flags links. `200` Connection. |
| `POST …/personal-connections/<id>/test/` | owner only | As connection test. |
| `DELETE …/personal-connections/<id>/` | owner; WS admin | Disconnect. |
| `GET /api/git-sync/oauth/callback/` | session | Completes `connect` or `share`. Rejects missing/mismatched/expired/reused state, a different signed-in user or session, and an account already connected by another member of the workspace (`409 account_already_connected`, FR-018). Redirects to `/settings/profile/connections/?…`. |

### Workspace settings and migration

| Method & path (under `/api/workspaces/<slug>/git-sync/`) | Role | Behaviour |
|---|---|---|
| `GET settings/` | WS member | `{summary_comment_enabled, default_mappings, legacy: {has_legacy_data, migrated_at}}` |
| `PATCH settings/` | WS admin | `summary_comment_enabled`, `default_mappings` (trigger → state group). `is_enabled` is not accepted here. |
| `POST legacy-migration/` | WS admin | Idempotent; `200 {"migrated": true, "connections": n, "links": n, "already_done": bool}` (FR-058). Others → `403`, nothing happens. |

### Project links

Under `/api/workspaces/<slug>/projects/<project_id>/git-sync/`:

| Method & path | Role | Behaviour |
|---|---|---|
| `GET links/` | viewer (not guest) | Links of the project. |
| `POST links/` | project admin | Body `{"connection_id", "repository_external_id"}`. Server checks: connection in this workspace; `can_use(connection, user)`; the repository is returned by the provider **through that connection right now**; then upserts `GitRepository` from the provider's answer (never from the request body), creates the link with workspace default mappings, ensures the bot's project membership and the repository hook where needed. Failures: `404` (foreign/unknown connection), `403 connection_not_usable`, `400 repository_not_accessible`, `409 already_linked`. |
| `PATCH links/<id>/` | project admin | `state_mappings` (each state must belong to this project → else `400 invalid_state`), `merged_requires_closing_keyword`, `public_details_opt_in` (true requires `"acknowledge_public": true`), `connection_id` (re-point a link flagged `needs_connection`; same checks as create). |
| `DELETE links/<id>/` | project admin | Unlink; history kept (FR-020). |

### Development panel and actions

Under `/api/workspaces/<slug>/projects/<project_id>/issues/<issue_id>/`:

| Method & path | Role | Behaviour |
|---|---|---|
| `GET development/` | viewer | `403` when `issue_hidden_from_guest(...)` is true — the same rule and response as the work item's other sub-resources (FR-032). Issue looked up with `project_id` and `workspace__slug`. |
| `POST development/branches/` | editor | Body `{"link_id"}` (optional when the project has exactly one link). Branch name is generated on the server. `201 {"branch": {…}}`; `409 branch_exists`; `400 connection_unavailable` when the link needs a connection or its personal connection is no longer shared (FR-048, FR-049). `git_sync_action` throttle; logged with `requested_by`. |
| `POST development/pull-requests/` | editor | Body `{"link_id", "branch_id"}`; branch must be referenced by this work item and belong to the link's repository. Opens a draft PR titled `<IDENTIFIER> <title>`. |

### Sync log

| Method & path | Role | Behaviour |
|---|---|---|
| `GET /api/workspaces/<slug>/git-sync/log/?kind=&connection_id=&repository_id=&status=` | WS admin | Deliveries and outbound calls, full detail (payload fetched per entry). |
| `GET …/git-sync/log/deliveries/<id>/` | WS admin | One delivery with payload. |
| `GET …/git-sync/log/outbound/<id>/` | WS admin | One outbound call (already redacted at write time). |
| `POST …/git-sync/log/deliveries/<id>/replay/` | WS admin | `202`; processed under the original connection against current links; `409 connection_inactive` otherwise (FR-053). |
| `GET /api/workspaces/<slug>/projects/<project_id>/git-sync/log/` | project admin | Deliveries for repositories linked to this project only: `{id, event_type, received_at, repository, status, error}`. No payload, no outbound calls (FR-052). |

## Public API (`/api/v1/`, FR-022)

| Method & path | Behaviour |
|---|---|
| `GET workspaces/<slug>/projects/<project_id>/work-items/<work_item_id>/development/` | Same payload as the app endpoint minus `actions`. |
| `GET workspaces/<slug>/projects/<project_id>/git-sync/repository-links/` | Same as app `GET links/`. |
| `POST workspaces/<slug>/projects/<project_id>/git-sync/repository-links/` | Same body, checks and errors as app `POST links/`. |

Both surfaces call the same functions in `plane/utils/git_sync/services/` for permission, validation and effects; views contain no rules of their own. `test_api_permission_parity.py` is extended to assert identical outcomes per role. The token's owner is the acting user; the Git Sync bot can hold no token.

## Instance admin API

The existing `GET/PATCH /api/instances/configurations/` gains the `GIT_SYNC` keys (see [research R9](../research.md)); the encrypted `GIT_SYNC` keys are returned with an empty value and `"is_set": true|false` only. One new route, guarded by `InstanceAdminPermission`: `PATCH /api/instances/workspaces/<uuid:pk>/git-sync/` with body `{"is_enabled": true|false|null}` (`null` = follow `GIT_SYNC_DEFAULT_ENABLED`); the existing `GET /api/instances/workspaces/` list gains a read-only `git_sync_enabled` field. Validation of `GIT_SYNC_TRUSTED_HOSTS` / `_NETWORKS` rejects wildcards, never-allowed ranges and over-broad prefixes with a field error.
