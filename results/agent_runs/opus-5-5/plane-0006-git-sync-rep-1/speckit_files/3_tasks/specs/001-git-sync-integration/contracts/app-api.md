# Contract: App API (session-authenticated)

Base: `/api/workspaces/<slug>/…` — session auth, same conventions as other `plane/app/urls/*.py` routes (JSON, `400` with `{"error": …}`, `403` with `{"error": "You don't have the required permissions."}`, `404` when the object is outside the caller's reach). All routes return `404` when `GitSyncWorkspaceSettings.is_enabled` is false.

Roles: **WA** workspace admin · **WM** workspace member · **PA** project admin (or WA who is a project member, FR-018) · **PE** can edit the item (project role ≥ MEMBER, not a restricted guest) · **PV** can view the item (incl. restricted-guest rule, FR-022) · **Owner** owner of a personal connection.

## Secret-handling rule (applies to every response)

Credential fields are **never** serialized. Connection objects expose instead:

```json
{
  "credentials": {
    "token": {"is_set": true, "updated_at": "2026-12-12T10:00:00Z"},
    "refresh_token": {"is_set": false, "updated_at": null},
    "private_key": {"is_set": false, "updated_at": null},
    "oauth_client_secret": {"is_set": false, "updated_at": null},
    "webhook_secret": {"is_set": true, "updated_at": "2026-12-12T10:00:00Z"}
  }
}
```

The only responses that contain a secret are `POST …/git-connections/` and `POST …/regenerate-webhook-secret/`, which include `"webhook_secret_once": "<value>"` exactly once.

## Workspace settings

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `/git-sync/settings/` | WM | Runs legacy migration once (FR-047) when caller is WA; returns `{is_enabled, summary_comment_enabled, default_state_mappings, legacy_migrated_at, github_app: {configured, install_url}}` |
| PATCH | `/git-sync/settings/` | WA | `summary_comment_enabled`, `default_state_mappings` |

## Connections

| Method | Path | Role | Body / Response |
|---|---|---|---|
| GET | `/git-connections/` | WM | Workspace connections + caller's own personal connections. Item: `{id, kind, provider, base_url, account_login, status, status_reason, connected_by: {id, display_name}, last_synced_at, webhook_url, webhook_registered, credentials{…}, is_owner}` (FR-009) |
| POST | `/git-connections/` | WA | `{provider, base_url?, token?, gitlab_group_id?, app_id?, private_key?, installation_id?, oauth_client_id?, oauth_client_secret?, ca_bundle_pem?}` → `201` connection + `webhook_secret_once`. Runs address policy + provider checks first; `400 {"error": "address_not_allowed"}` on refusal |
| POST | `/git-connections/test/` | WA | Same body as create (nothing stored) → `200 {checks: [{name, ok, http_status, elapsed_ms, excerpt, problem}]}`; `excerpt` ≤ 2 KB redacted; `problem` ∈ `address_not_allowed`, `redirect_to_other_origin`, `tls_error`, `timeout`, `unauthorized`, `not_found`, `unexpected_content` (FR-005) |
| GET | `/git-connections/<id>/` | WM (personal: Owner) | single connection |
| PATCH | `/git-connections/<id>/` | WA (personal: Owner) | write-only credential replacement and `ca_bundle_pem`; changing `base_url` re-runs tests |
| POST | `/git-connections/<id>/test/` | WA (personal: Owner) | test stored connection |
| POST | `/git-connections/<id>/regenerate-webhook-secret/` | WA (personal: Owner) | → `{webhook_secret_once}`; re-registers hook if possible |
| POST | `/git-connections/<id>/reauthorize/` | WA (personal: Owner) | → `{authorize_url}` for OAuth/App flows |
| DELETE | `/git-connections/<id>/` | WA (workspace); Owner or WA (personal — remove only, FR-002) | soft delete, credentials wiped, links → `needs_connection` |
| GET | `/git-connections/<id>/repositories/?search=&cursor=` | WM for workspace connections; **Owner only** for personal (FR-012) | `{results: [{provider_repository_id, full_path, visibility, default_branch}], next_cursor}`; 25/page, cap 5,000 |

### GitHub App installation (github.com and GHES)

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `/git-connections/github-app/install/` | WA | → `{redirect_url}`; stores single-use `state` bound to session user + workspace |
| GET | `/api/git-sync/github-app/callback/?installation_id=&code=&state=` | session user that started it | Rejects mismatched/missing state or different user; verifies `installation_id ∈ GET /user/installations` (research R6); redirects to settings page |

## Personal connections (Profile → Connections)

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `/git-connections/personal/authorize/?provider=&connection_id=` | WM | → `{authorize_url}`; `connection_id` (optional) selects a self-managed host whose workspace connection carries OAuth client credentials |
| GET | `/api/git-sync/oauth/callback/?code=&state=` | initiating session user only | FR-011; creates `kind=personal, owner=request.user`; PKCE for GitLab |
| GET | `/api/users/me/git-connections/` | self | caller's personal connections across workspaces |

## Repository links (project)

Base `/projects/<project_id>/git-repository-links/`

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `` | project member (non-guest) | `[{id, repository: {full_path, visibility, web_url, provider}, connection: {id, kind, account_login, is_owner}, status, state_on_*, publish_details_on_public_repos}]` |
| POST | `` | PA | `{connection_id, provider_repository_id, state_on_*?, publish_details_on_public_repos?}`; checks `connection ∈ usable_by(user)`, personal → owner only, provider access verified (FR-015) → `201`; else `403`/`400 {"error":"repository_not_accessible"}` |
| PATCH | `<link_id>/` | PA | mappings (states must belong to project), `publish_details_on_public_repos` (WA only to set `true`, with UI warning), `connection_id` (re-point, re-verified) |
| DELETE | `<link_id>/` | PA | soft delete; history kept (FR-017) |

## Development panel and actions (work item)

Base `/projects/<project_id>/issues/<issue_id>/`

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `development/` | PV (uses `issue_hidden_from_guest`) | `development` object ([data-model.md](../data-model.md#derived-read-model-development-work-item)) |
| GET | `development/actions/` | PE | `{repositories: [{link_id, full_path, can_act, reason}]}` — `can_act=false, reason="personal_connection_of_other_user"` (FR-012) |
| POST | `development/branch/` | PE | `{link_id}` → `201 {branch, created: true}` or `200 {branch, created: false, message: "branch_exists"}`; `403` when link is through someone else's personal connection |
| POST | `development/draft-pr/` | PE | `{link_id, branch?}` → `201 {pull_request}`; errors `{error, provider_message}` in plain language (FR-041) |

## Sync log

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `/git-sync/log/?direction=&connection_id=&link_id=&result=&cursor=` | WA: all; PA: only entries whose `link.project` they administer (FR-043) | entries per [data-model.md](../data-model.md#gitsynclogentry-git_sync_log_entries); payload of inbound deliveries included for WA, and for PA only when the delivery was routed to their link |
| POST | `/git-sync/deliveries/<delivery_id>/replay/` | WA | → `202`; re-processed via the normal pipeline (FR-044) |
