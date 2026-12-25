# Contract: Session API (web and admin apps)

Base path `/api/`. Session-cookie authentication and CSRF as for every `plane.app` endpoint. JSON in and out. Field shapes reference [data-model.md](../data-model.md).

## Rules that apply to every endpoint here

1. **Feature switch** — if Git Sync is off for the workspace: `404 {"error": "Git Sync is not available"}` (FR-049).
2. **Object scoping** — every object named in a path or body (`connection_id`, `link_id`, `project_id`, `issue_id`, `state` ids, `delivery_id`) is looked up *within* the workspace in the path, and where applicable within the project in the path. An id from elsewhere is `404`, the same as a missing one.
3. **Secrets** — no response contains `credentials`, `webhook_secret`, `ca_bundle` private material, App private keys, tokens or authorization headers. The two endpoints that return a webhook secret say so explicitly; they return it once.
4. **Refusals** — `403 {"error": "You don't have the required permissions."}` for role failures (the existing message); `404` where confirming existence would itself leak (other users' personal connections, work items a guest cannot see).
5. **Code-host text** — titles, logins, messages and diagnostic excerpts are returned as plain JSON strings and rendered by clients as text only.
6. **Errors** — messages derived from code-host responses or exceptions pass through redaction first.

Role names: **WS-admin** = workspace role 20; **WS-member** = workspace role ≥ 15; **P-admin** = project admin as defined by the existing `allow_permission([ROLE.ADMIN])`; **P-member** = project role ≥ 15; **Owner** = the personal connection's owner.

## Workspace settings

| Method & path | Who | Purpose |
|---|---|---|
| `GET /workspaces/{slug}/git-sync/settings/` | WS-member | `{is_enabled, summary_comments_enabled, default_state_groups}` |
| `PATCH /workspaces/{slug}/git-sync/settings/` | WS-admin | `summary_comments_enabled`, `default_state_groups` (FR-042, FR-051). `is_enabled` is not writable here. |
| `POST /workspaces/{slug}/git-sync/legacy-conversion/` | WS-admin | Idempotent conversion (FR-052). Called by the settings page on load **only** when the viewer is a WS-admin. Returns `{converted: bool, connections, links}`. |

## Connections

| Method & path | Who | Purpose |
|---|---|---|
| `GET /workspaces/{slug}/git-sync/connections/` | WS-member (not guests) | Workspace connections; plus the caller's own personal connections; plus, for WS-admins, other members' personal connections **that have links in this workspace**, in a reduced shape `{id, provider, account_login, owner, status, link_count}` (FR-010). |
| `POST /workspaces/{slug}/git-sync/connections/` | WS-admin | Create a GitLab or GHES workspace connection. Body: `provider`, `base_url` (not for `gitlab_cloud`), credentials (`access_token` \| `app_id` + `private_key`), `ca_bundle?`, `allow_all_projects` (**required**, no default), `project_ids?`, `acknowledge_insecure_transport?`, `email_matching_enabled?`. Response `201`: connection + `inbound_url` + `webhook_secret` (**shown once**). |
| `POST /workspaces/{slug}/git-sync/connections/test/` | WS-admin | Test unsaved values (same body as create). Response: `{ok, diagnostics: [{name, status, elapsed_ms, body_excerpt}]}`; excerpt ≤ 2 KB, redacted (FR-006). Throttled per user. |
| `GET /workspaces/{slug}/git-sync/connections/{id}/` | WS-member for workspace kind; Owner for personal | Detail, including `projects` allow-list for WS-admins. |
| `PATCH /workspaces/{slug}/git-sync/connections/{id}/` | WS-admin, workspace kind only (a personal connection has no editable fields; its owner re-authorizes or removes it) | `allow_all_projects`, `project_ids`, `email_matching_enabled`, `ca_bundle`, `base_url`. Changing `base_url` without credentials in the same body → `400 {"error": "Credentials must be re-entered when the base URL changes."}` (FR-005). |
| `POST /workspaces/{slug}/git-sync/connections/{id}/test/` | WS-admin; Owner | Test the saved connection. Same response shape. |
| `POST /workspaces/{slug}/git-sync/connections/{id}/credentials/` | WS-admin; Owner (re-authorize) | Replace credentials (FR-007). |
| `POST /workspaces/{slug}/git-sync/connections/{id}/rotate-webhook-secret/` | WS-admin | Response: `{webhook_secret}` (**shown once**). For GitLab hooks registered by Plane, the hooks are updated. |
| `DELETE /workspaces/{slug}/git-sync/connections/{id}/` | WS-admin (workspace kind); Owner (personal) | Wipes stored secrets, stops links (FR-011, FR-015). |
| `GET /workspaces/{slug}/git-sync/connections/{id}/repositories/?search=&cursor=` | P-admin of `project_id` (query param, required) **and** allowed to link through this connection for that project; Owner for personal | Repository browser, proxied live from the code host; nothing is cached across users (FR-016). Otherwise `403`/`404` and no list. |

Destination refusals (create, test, patch, credentials): `400 {"error": "...", "code": "DESTINATION_NOT_ALLOWED" | "PRIVATE_HOST_NOT_APPROVED" | "INSECURE_TRANSPORT" | "INVALID_CA_BUNDLE"}`. `PRIVATE_HOST_NOT_APPROVED` tells the admin to ask an instance administrator; no request is sent in any of these cases.

### github.com App installation (FR-008)

| Method & path | Who | Purpose |
|---|---|---|
| `POST /workspaces/{slug}/git-sync/connections/github/install/` | WS-admin | Body: `allow_all_projects` (required), `project_ids?`, `connection_id?` (re-authorization of an existing or converted connection). Creates state; returns `{redirect_url}`. |
| `GET /git-sync/callbacks/github/install/?installation_id&code&state` | the same signed-in user | Verifies per research R-14, creates/reactivates the connection, redirects to the workspace's Git Sync settings. Any failed check → redirect with a generic error; nothing stored. |

### Personal connections (FR-012 – FR-015)

| Method & path | Who | Purpose |
|---|---|---|
| `POST /workspaces/{slug}/git-sync/personal-connections/{provider}/authorize/` | WS-member (not guests), `provider` ∈ `github_cloud`, `gitlab_cloud` | Creates state (+ PKCE); returns `{redirect_url}`. |
| `GET /git-sync/callbacks/{provider}/authorize/?code&state` | the same signed-in user | Single-use, 10-minute state bound to user and workspace. Mismatch, reuse or expiry → generic error, nothing stored. |
| `DELETE /workspaces/{slug}/git-sync/connections/{id}/links/` | WS-admin | Removes the links made through another member's personal connection (US6 scenario 5). Does not expose or use the connection. |

## Repository links (project settings)

| Method & path | Who | Purpose |
|---|---|---|
| `GET /workspaces/{slug}/projects/{project_id}/git-sync/links/` | P-member | Links with repository summary, status, mappings, flags. |
| `POST /workspaces/{slug}/projects/{project_id}/git-sync/links/` | P-admin | Body: `connection_id`, `provider_repo_id`, `accept_personal_disclosure?`. Any other repository field in the body is ignored. Validation per data-model "GitSyncRepositoryLink → Validation (create)". Personal connection without `accept_personal_disclosure: true` → `400` with the disclosure text key. New links receive the workspace default mappings. |
| `PATCH /workspaces/{slug}/projects/{project_id}/git-sync/links/{id}/` | P-admin | `mappings: {event: state_id \| null}` — a state outside this project → `400` (FR-030). `public_details_opt_in: true` requires `acknowledge_public_warning: true` (FR-040). |
| `DELETE /workspaces/{slug}/projects/{project_id}/git-sync/links/{id}/` | P-admin; WS-admin | Unlink (FR-019). |

## Development panel and actions (work item)

| Method & path | Who | Purpose |
|---|---|---|
| `GET /workspaces/{slug}/projects/{project_id}/issues/{issue_id}/git-sync/development/` | anyone who can view the work item; restricted guests only for items they created, otherwise `404` (FR-029) | `{branches[], pull_requests[], commits[≤20], can_create_branch, can_open_draft_pr, links[]}` (FR-028). |
| `POST .../issues/{issue_id}/git-sync/branches/` | can edit the item (P-member) | Body: `link_id` (must be an active link of the item's project). Name computed server-side. Throttle scope `git_sync_action` (FR-043, FR-044). Response `201 {branch}`. |
| `POST .../issues/{issue_id}/git-sync/draft-pull-requests/` | can edit the item | Body: `link_id`, `branch_id` (a branch on the panel for this item and repository). Response `201 {pull_request}`. |

Action failures from the code host: `502 {"error": <redacted message>, "code": "CODE_HOST_ERROR" | "CONNECTION_NEEDS_REAUTHORIZATION" | "CODE_HOST_RATE_LIMITED"}`.

## Sync log

| Method & path | Who | Purpose |
|---|---|---|
| `GET /workspaces/{slug}/git-sync/log/?direction&connection_id&result&cursor` | WS-admin | All entries for the workspace, last 30 days (FR-047). |
| `GET /workspaces/{slug}/git-sync/log/{id}/` | WS-admin | Entry with stored payload. |
| `POST /workspaces/{slug}/git-sync/deliveries/{id}/replay/` | WS-admin | Re-processes under current links and permissions; recorded with the admin's identity; idempotent (FR-048). `202`. |
| `GET /workspaces/{slug}/projects/{project_id}/git-sync/log/?cursor` | P-admin | Entries whose `project_ids` contain this project; **no payloads**, no detail endpoint. |

## Instance administration (`/api/instances/`, instance admins only)

| Method & path | Purpose |
|---|---|
| `GET/PATCH /api/instances/configurations/` (existing) | New `GIT_SYNC_*` keys (research R-05). Encrypted Git Sync keys are returned as `{"value": "", "is_set": true|false}`; they are never returned in clear. `GIT_SYNC_APPROVED_PRIVATE_HOSTS` entries are validated as `host` or `host:port`. |
| `PATCH /api/instances/workspaces/{id}/git-sync/` | `{is_enabled: true|false|null}` — per-workspace feature switch (FR-049). |

## Response shapes (abridged)

```jsonc
// Connection (never contains secrets)
{ "id": "…", "kind": "workspace", "provider": "gitlab_self_managed", "base_url": "https://git.example.com",
  "account_login": "platform", "connected_by": { "id": "…", "display_name": "…" }, "status": "active",
  "status_reason": "", "allow_all_projects": false, "project_ids": ["…"], "email_matching_enabled": true,
  "has_ca_bundle": true, "inbound_url": "https://plane.example.com/api/git-sync/inbound/3f…/" }

// Development panel item
{ "id": "…", "number": 42, "title": "Fix login redirect (WEB-123)", "author_login": "octocat",
  "state": "open", "is_draft": true, "ci_status": "pending", "web_url": "https://github.com/acme/web/pull/42",
  "repository": "acme/web" }
```
