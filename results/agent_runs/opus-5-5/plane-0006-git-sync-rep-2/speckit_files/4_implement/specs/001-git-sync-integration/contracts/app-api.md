# Contract: Web App API (`/api/…`, session auth)

**Feature**: `001-git-sync-integration` | Entities: [data-model.md](../data-model.md)

Conventions (same as the rest of `plane.app`): session authentication with CSRF, JSON bodies, UUID ids, `slug` = workspace slug. Errors use `{"error": "<message>", "error_code": "<CODE>"}`. Permission failures return `403` except where noted (`404` for invisible work items). Every endpoint returns `404 {"error_code": "GIT_SYNC_DISABLED"}` when `is_git_sync_enabled(workspace)` is false (except instance-admin endpoints).

Role shorthand: **WA** = workspace admin; **WM** = any active workspace member (incl. guests at workspace level); **PA** = project admin (role 20 in project, incl. workspace admins who are project members); **ED** = can edit the work item (project role ≥ 15); **VI** = can view the work item (role ≥ 5 + restricted-guest rule).

## Serialized shapes

### `GitConnection` (never contains a credential — FR-004)

```json
{
  "id": "uuid",
  "provider": "github | github_enterprise | gitlab",
  "kind": "workspace | personal",
  "base_url": "https://gitlab.example.com",
  "account_login": "acme",
  "account_type": "organization | group | user",
  "group_path": "acme/platform",
  "installation_id": 12345,
  "app_id": "42",
  "has_access_token": true,
  "has_app_private_key": false,
  "has_webhook_secret": true,
  "has_ca_bundle": true,
  "has_oauth_client_secret": false,
  "webhook_url": "https://plane.example.com/api/git-sync/webhooks/gitlab/<id>/",
  "webhook_registration": "automatic | manual | failed",
  "repository_scope": "all | selected",
  "allowed_repository_ids": ["123"],
  "status": "active | needs_reauthorization | disabled | error",
  "status_message": "",
  "connected_by": {"id": "uuid", "display_name": "ana"},
  "owner_id": "uuid | null",
  "is_usable_by_me": true,
  "last_synced_at": "iso8601 | null",
  "migrated_from_legacy": false,
  "created_at": "iso8601"
}
```

`is_usable_by_me` = workspace connection, or personal connection owned by the requester (FR-012). WA-only fields (`allowed_repository_ids`, `group_path`, `app_id`) are omitted for non-admins.

### `RepositoryLink`

```json
{
  "id": "uuid",
  "project_id": "uuid",
  "repository": {"id": "uuid", "provider": "gitlab", "host": "gitlab.example.com", "full_path": "acme/web", "default_branch": "main", "visibility": "private", "web_url": "…"},
  "connection": {"id": "uuid", "kind": "personal", "account_login": "ana-r", "connected_by": {"id": "uuid", "display_name": "ana"}, "status": "active"},
  "status": "active | needs_connection",
  "automation": {
    "branch_created": {"state_id": "uuid", "invalid": false} ,
    "pr_opened": {"state_id": "uuid", "invalid": false},
    "pr_ready_for_review": null,
    "pr_merged": {"state_id": "uuid", "invalid": false},
    "pr_closed_unmerged": null
  },
  "show_details_publicly": false,
  "hide_draft_prs": false,
  "created_by": "uuid",
  "created_at": "iso8601"
}
```

## 1. Workspace settings & connections

| Method & path | Who | Request | Response |
|---|---|---|---|
| `GET /api/workspaces/<slug>/git-sync/settings/` | WM (read) | — | `200 {is_enabled, summary_comment_enabled, default_automation, legacy: {status: "none\|pending\|done", report}}`. For WA, first call enqueues legacy migration if legacy data exists and not yet migrated (FR-048). |
| `PATCH /api/workspaces/<slug>/git-sync/settings/` | WA | `{summary_comment_enabled?, default_automation?}` | `200` settings |
| `GET /api/workspaces/<slug>/git-sync/connections/` | WM | `?provider=&kind=` | `200 [GitConnection]` — all workspace connections + all personal connections (shown with "connected by") (FR-008) |
| `POST /api/workspaces/<slug>/git-sync/connections/test/` | WA | unsaved draft: `{provider, base_url, access_token?, app_id?, app_private_key?, installation_id?, group_path?, ca_bundle?}` **or** `{connection_id}` for a saved one | `200 {checks: [{name: "version"\|"group"\|"installation", method, url (redacted), status, elapsed_ms, body_excerpt (≤2048 B, redacted), ok, error_kind: null\|"dns"\|"tls"\|"timeout"\|"connection_refused"\|"destination_not_allowed"\|"http_error"\|"auth_failed"\|"redirect_blocked"\|"not_json"}]}`; `400 {error_code:"GIT_SYNC_DESTINATION_NOT_ALLOWED", help}` when FR-006 refuses (no request sent) |
| `POST /api/workspaces/<slug>/git-sync/connections/` | WA | `{provider, base_url, access_token? \| (app_id, app_private_key, installation_id), group_path?, ca_bundle?, oauth_client_id?, oauth_client_secret?, repository_scope?, allowed_repository_ids?}` (GHES/GitLab). github.com connections are created by the install flow (§2). | `201 {connection: GitConnection, webhook: {url, secret}}` — **`secret` returned only here and on rotate** (FR-004/007). Runs tests server-side first; `400` with `checks` if they fail. Creates Git Sync bot if first connection (FR-034). Enqueues webhook auto-registration. |
| `GET /api/workspaces/<slug>/git-sync/connections/<id>/` | WM | — | `200 GitConnection` |
| `PATCH /api/workspaces/<slug>/git-sync/connections/<id>/` | WA (workspace) / owner (personal) | any subset of create fields; credential fields are replace-only (empty/absent = keep) | `200 GitConnection` (re-runs tests if base URL or credential changed) |
| `POST /api/workspaces/<slug>/git-sync/connections/<id>/rotate-webhook-secret/` | WA / owner | — | `200 {webhook: {url, secret}}`; updates provider hook when `automatic` |
| `POST /api/workspaces/<slug>/git-sync/connections/<id>/register-webhook/` | WA | — | `202`; retries automatic registration |
| `DELETE /api/workspaces/<slug>/git-sync/connections/<id>/` | WA / owner | — | `204`; tokens wiped, provider hook removed if automatic, dependent links → `needs_connection` |
| `GET /api/workspaces/<slug>/git-sync/connections/<id>/repositories/` | PA of ≥1 project (workspace conn) / owner (personal) | `?search=&page=` | `200 {results: [{provider_repository_id, full_path, visibility, default_branch, web_url}], next_page}` — follows provider pagination up to 5,000 (FR-050); respects `repository_scope`. `403` for someone else's personal connection (FR-012). |

### github.com App install flow

| Method & path | Who | Behavior |
|---|---|---|
| `POST /api/workspaces/<slug>/git-sync/github/install/` | WA | `200 {install_url}` → `https://github.com/apps/<slug>/installations/new?state=<signed>`; state binds user+workspace+nonce (session) |
| `GET /api/git-sync/github/setup/?installation_id=&setup_action=&state=` | WA (same session) | Validates state (signed, ≤10 min, single use, same user) and verifies the installation via App JWT `GET /app/installations/{id}`; creates/updates `GitConnection(provider=github)`; redirects to web settings page. Invalid state → redirect with `?error=GIT_SYNC_STATE_INVALID`, nothing created. |

## 2. Personal connections (Profile → Connections)

| Method & path | Who | Request / Response |
|---|---|---|
| `GET /api/users/me/git-connections/?workspace=<slug>` | self | `200 [GitConnection]` (own personal connections) + `available_providers: [{provider, host, label}]` |
| `POST /api/users/me/git-connections/oauth/start/` | self, WM of workspace | `{workspace_slug, provider, host}` → `200 {authorize_url}`; state = signed `{user, workspace, provider, host, nonce}`, nonce in session |
| `GET /api/git-sync/oauth/callback/?code=&state=` | same signed-in user & session | exchanges code (pinned client), fetches provider account; `409 GIT_SYNC_ACCOUNT_ALREADY_CONNECTED` if another user in workspace has it (FR-010); creates `GitConnection(kind=personal)`; redirect to profile page. Any binding failure → redirect with error, nothing stored (Story 7 AS-2). |
| `DELETE /api/users/me/git-connections/<id>/` | owner | `204`; disable + wipe + revoke (FR-011) |

## 3. Project repository links (FR-012–FR-016, FR-025, FR-027, FR-036)

| Method & path | Who | Request | Response |
|---|---|---|---|
| `GET /api/workspaces/<slug>/projects/<pid>/git-sync/links/` | project member (≥15) | — | `200 [RepositoryLink]` |
| `POST /api/workspaces/<slug>/projects/<pid>/git-sync/links/` | PA | `{connection_id, provider_repository_id}` | `201 RepositoryLink`. Server fetches the repository **through `connection`** (FR-013) and stores host/id/path/visibility from the provider response; `403` if connection not usable by requester; `422 GIT_SYNC_REPOSITORY_NOT_ACCESSIBLE` if the provider says no; `409` if already linked to this project. Applies workspace default mappings. Adds bot to project. |
| `PATCH /api/workspaces/<slug>/projects/<pid>/git-sync/links/<id>/` | PA | `{automation?, show_details_publicly?, acknowledge_public_details?: true, hide_draft_prs?, connection_id?}` | `200 RepositoryLink`. `show_details_publicly=true` requires `acknowledge_public_details=true` when repo is public/internal. State ids validated against project. Changing `connection_id` re-verifies access. |
| `DELETE /api/workspaces/<slug>/projects/<pid>/git-sync/links/<id>/` | PA | — | `204` (status `unlinked`, references kept; bot removed if last link) |

## 4. Development panel & actions (FR-023–FR-026, FR-038–FR-040)

| Method & path | Who | Response |
|---|---|---|
| `GET /api/workspaces/<slug>/projects/<pid>/issues/<iid>/development/` | VI (else **404**) | `200 {branches: [{id, name, repository: {full_path, web_url, provider}, web_url, creator_login}], pull_requests: [{id, number, title, state, is_draft, ci_status, author_login, web_url, repository: {…}, is_closing}], commits: [{sha, short_sha, message_headline, git_author: {name, email, label: "reported_by_git"}, pusher_login, web_url, committed_at}] (≤20 newest), actions: {can_create_branch, can_open_draft_pr, repositories: [{link_id, full_path, connection_kind, acts_as_login}]}}`. Removed references excluded; drafts excluded if project hides drafts. |
| `POST /api/workspaces/<slug>/projects/<pid>/issues/<iid>/development/branches/` | ED | `{link_id, name?}` (default `<identifier>-<slug(title)>` ≤100 chars ASCII lower) → `201 {branch}`; `409 {error_code: "GIT_SYNC_BRANCH_EXISTS", branch}` (never overwrite; UI offers "use existing" which calls `…/branches/attach/`); `422 GIT_SYNC_PROVIDER_REJECTED {provider_status, message}`; `429` rate limit (per user 10/min, per connection 60/min) |
| `POST …/development/branches/attach/` | ED | `{link_id, name}` → `200 {branch}` — links an existing branch after verifying it exists on provider |
| `POST …/development/pull-requests/` | ED | `{link_id, source_branch, title?}` (title default `"[<IDENT>] <title>"`, `draft=true`, target = default branch) → `201 {pull_request}`; same error codes |
| `GET /api/workspaces/<slug>/projects/<pid>/issues/<iid>/development/branch-name-preview/?link_id=` | ED | `200 {name, exists}` |

`link_id` MUST be an `active` link of `<pid>` (FR-038); otherwise `400 GIT_SYNC_INVALID_LINK`.

## 5. Sync log (FR-041–FR-043, FR-020)

| Method & path | Who | Response |
|---|---|---|
| `GET /api/workspaces/<slug>/git-sync/logs/?direction=&result=&connection_id=&project_id=&cursor=` | WA: all; PA: entries whose `project` ∈ projects where requester is PA; others `403` | cursor-paginated `[{id, direction, created_at, connection_id, project_id, link_id, event_type, provider_delivery_id, repository_full_path, method, url, request_headers, response_status, response_headers, duration_ms, response_body_excerpt, result, error, attempt, note}]` (all values already redacted at write time) |
| `GET /api/workspaces/<slug>/git-sync/logs/<id>/` | same | entry + for inbound: `payload` (redacted) |
| `POST /api/workspaces/<slug>/git-sync/deliveries/<delivery_id>/replay/` | WA | `202`; re-enqueues processing with the delivery's original `receiver_key` (FR-017 scoping re-applied, FR-033 idempotency) |

## 6. Instance admin (god-mode) — `/api/instances/…`

Uses the existing `InstanceConfigurationEndpoint` (`GET/PATCH /api/instances/configurations/`, instance-admin only) with the new `GIT_SYNC` keys from data-model §15. Encrypted keys are returned masked (existing behavior) and are write-only. Validation added for `GIT_SYNC_ALLOWED_PRIVATE_NETWORKS` (comma-separated CIDRs, each must be a private/ULA range; loopback, link-local, `0.0.0.0/0`, `::/0` rejected) and `GIT_SYNC_ALLOWED_PRIVATE_HOSTS` (hostnames, no wildcards beyond a single leading `*.`). On Plane Cloud (`IS_SELF_MANAGED=False`) these two keys are ignored and hidden.

## 7. Workspace payload addition

`GET /api/workspaces/<slug>/` (existing) gains `git_sync_enabled: bool` so the web app can hide Git Sync UI (FR-046).
