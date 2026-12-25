# Contract: Internal App REST API (Git Sync)

Used by `apps/web`. Mounted under `apps/api/plane/app/urls/git_sync.py`, served by views in `plane/app/views/git_sync/`. All endpoints require an authenticated session. Responses never include credential, webhook secret or CA bundle values (FR-007); they return `*_configured` booleans instead.

Paths are relative to `/api/`.

## Workspace settings and feature switches

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `workspaces/{slug}/git-sync/settings/` | workspace member (admin for write) | Read `is_enabled`, `summary_comment_enabled`, `default_state_mappings` (FR-059, FR-061) |
| PATCH | `workspaces/{slug}/git-sync/settings/` | workspace admin | Update switches and defaults (FR-037, FR-061) |

Guests receive 403 for every Git Sync settings endpoint (FR-055).

## Workspace connections

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `workspaces/{slug}/git-sync/connections/` | workspace member; guests excluded | List workspace and the caller's own personal connections: provider, account, base URL, connected by, status (FR-010). Other members' personal connections show provider, account, connected-by and status only (User Story 6, scenario 2). |
| POST | `workspaces/{slug}/git-sync/connections/test/` | workspace admin | Run a connection test before saving. Body: `provider`, `host_kind`, `base_url`, `auth_type`, `credential`, optional `ca_bundle`. Returns a list of provider calls, each with `method`, `url`, `response_status`, `duration_ms`, `response_excerpt` (first 2 KB) and `classification` (`ok`, `auth_failed`, `sign_in_page`, `proxy_error`, `unreachable`) (FR-004, User Story 1 scenario 2). Nothing is saved. |
| POST | `workspaces/{slug}/git-sync/connections/` | workspace admin | Save a connection after the admin confirms the test (FR-004). Response includes `webhook_secret` **once** (FR-005), then the secret is never returned. Also returns `webhook_registration` (`registered`, `manual`, `failed`) and `webhook_url` when manual (FR-006). |
| PATCH | `workspaces/{slug}/git-sync/connections/{id}/` | workspace admin (workspace connections) | Edit non-secret fields. Credential replacement uses `PUT .../credential/` (FR-007). |
| PUT | `workspaces/{slug}/git-sync/connections/{id}/credential/` | workspace admin or owner | Replace the credential without re-entering other settings (FR-007). |
| POST | `workspaces/{slug}/git-sync/connections/{id}/rotate-webhook-secret/` | workspace admin or owner | Generate a new webhook secret; returned once. |
| DELETE | `workspaces/{slug}/git-sync/connections/{id}/` | workspace admin or owner | Mark `removed`; dependent links become `connection_removed` (FR-015, FR-052). |

## Personal connections (profile)

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `users/me/git-sync/connections/` | any member | The caller's personal connections (FR-008). |
| GET | `users/me/git-sync/oauth/{provider}/start/` | any member | Start the provider authorization flow; redirects to the provider (FR-008). |
| GET | `users/me/git-sync/oauth/{provider}/callback/` | any member | Validates `state`, stores credential, creates the personal connection (User Story 6 scenario 1). |
| DELETE | `users/me/git-sync/connections/{id}/` | owner only (FR-052) | Remove the personal connection; dependent links are marked (FR-009). |

## Repository links (project settings)

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `workspaces/{slug}/projects/{project_id}/git-sync/links/` | project member and above | List links with state mappings and status. Guests excluded (FR-055). |
| GET | `workspaces/{slug}/git-sync/connections/{id}/repositories/?search=&cursor=` | project admin | Searchable repository list for a connection. Returns at most 5,000 items; beyond that it returns `narrow_search: true` (edge case). |
| POST | `workspaces/{slug}/projects/{project_id}/git-sync/links/` | project admin (FR-053) | Body: `connection_id`, `repository` (provider id), `state_mappings`, `hide_draft_pull_requests`. Creates or re-uses the shared repository; a repository already linked to another project is stored once (FR-013). |
| PATCH | `workspaces/{slug}/projects/{project_id}/git-sync/links/{id}/` | project admin | Update `state_mappings`, `hide_draft_pull_requests`, `status` (`active` or `paused`). |
| DELETE | `workspaces/{slug}/projects/{project_id}/git-sync/links/{id}/` | project admin | Unlink; stops new events for this project and keeps Development entries (FR-014). |
| POST | `workspaces/{slug}/projects/{project_id}/git-sync/links/{id}/relink/` | project admin | Re-link after `connection_removed`, through a new connection (FR-015). |

`state_mappings` keys: `branch_created`, `pr_opened`, `pr_ready_for_review`, `pr_merged`, `pr_closed_without_merge`. Each value is a state id of this project or null (FR-023). Writing a state from another project returns 400.

## Work item Development panel

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/development/` | anyone who can view the work item (FR-021) | Returns `branches[]`, `pull_requests[]` (title, author, state, `ci_status`, `is_draft`, web URL), `commits[]` (latest 20, web URL) (FR-019). Returns 404 when the caller cannot view the item, so the panel is hidden (FR-021). Drafts are omitted when the project has `hide_draft_pull_requests` (FR-020). |
| POST | `workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/development/branches/` | members who can edit the item (FR-054) | Create branch `<identifier>-<slugified title>` from the default branch through the link's connection (FR-038, FR-040). Returns 409 with `code: branch_exists` when taken; never overwrites (User Story 5 scenario 2). |
| POST | `workspaces/{slug}/projects/{project_id}/work-items/{work_item_id}/development/draft-pull-requests/` | members who can edit the item | Body: `branch`. Opens a draft PR with the identifier in the title (FR-039). |

## Sync log

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `workspaces/{slug}/git-sync/sync-log/?direction=&result=&connection=&project=&cursor=` | workspace admin: all entries; project admin: entries for their projects' links only (FR-048) | Newest first; retained 30 days (FR-051). |
| GET | `workspaces/{slug}/git-sync/sync-log/{id}/` | same as above | Full entry. Credential values are already removed (FR-049). |
| POST | `workspaces/{slug}/git-sync/sync-log/deliveries/{delivery_id}/replay/` | workspace admin | Re-process a stored inbound delivery. Creates a new log entry with result `replayed`; produces no duplicate state change or activity (FR-050, SC-006). |

## Legacy GitHub migration

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| POST | `workspaces/{slug}/git-sync/migrate-legacy-github/` | workspace admin (triggered automatically on the first settings open) | Idempotent. Creates connections and links equivalent to the legacy ones; failures per repository are logged (FR-057, User Story 8). |
| GET | `workspaces/{slug}/integrations/github/legacy-status/` | workspace admin | Returns `read_only: true` and `redirect_to: git-sync` once migrated, so the legacy page can show the notice (FR-058). |

## Errors

Errors use the repository's existing DRF error shape `{"error": "<message>", "code": "<code>"}`. Codes used here: `connection_auth_failed`, `connection_sign_in_page`, `connection_proxy_error`, `connection_unreachable`, `branch_exists`, `state_not_in_project`, `forbidden_role`, `connection_removed`. No error body contains a payload or a credential (FR-049).
