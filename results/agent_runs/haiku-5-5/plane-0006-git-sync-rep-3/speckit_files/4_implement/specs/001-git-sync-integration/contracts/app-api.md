# Contract: Git Sync application API

**Feature**: 001-git-sync-integration | **Consumers**: `apps/web` (workspace settings, project settings,
profile connections, work item Development panel) | **Mounted at**: `apps/api/plane/app/urls/git_sync.py`,
included under the existing `api/` prefix (`apps/api/plane/urls.py`).

Conventions (same as existing `plane.app` endpoints):
- Session-authenticated (the same auth classes as other app endpoints). All paths are scoped by
  `{slug}` (workspace) and, where present, `{project_id}`.
- Errors use the DRF error shape already used by `plane.app`. Codes below name the HTTP status and the reason.
- Lists are cursor-paginated. Provider list endpoints stop at 5,000 items and set `truncated: true`.
- No response contains `credentials`, `webhook_secret`, `ca_bundle`, or any token. This is enforced by serializers
  (FR-007, SC-006). Write-only input fields are accepted on create and replace only.
- Every endpoint returns 404 when `GitSyncWorkspaceSettings.enabled` is false for the workspace (FR-049),
  except the inbound webhook, which also returns 404 (see inbound contract).

## Permission matrix

| Action | Workspace admin | Project admin | Member (edit item) | Member (view) | Guest | Personal owner | Other |
|--------|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Read Git Sync settings page | yes | no | no | no | no (404) | no | no |
| Create/edit/test/delete workspace connection | yes | no | no | no | no | no | no |
| Create/edit/test/delete personal connection | — | — | — | — | — | yes (own only) | no |
| Read workspace connections (name, status, "connected by") | yes | yes (picker) | no | no | no | yes (own) | no |
| Link/unlink repository, edit mappings | no | yes | no | no | no | no | no |
| Read sync log (all) | yes | no | no | no | no | no | no |
| Read sync log (project) | yes | yes (own project) | no | no | no | no | no |
| Replay inbound delivery | yes | yes (own project only) | no | no | no | no | no |
| Read Development panel | yes | yes | yes | yes | only permitted items | yes | no |
| Create branch / open draft PR | yes | yes | yes (edit) | no | no | no | no |
| Toggle summary comment | yes | no | no | no | no | no | no |

A workspace admin who is also a project member can link and configure as a project admin (FR-042).
Only the project admin role on that project gates link operations; workspace admin alone does not.

## Workspace settings

### `GET /api/workspaces/{slug}/git-sync/settings/`

Returns the workspace settings. On the first call for a workspace with a legacy GitHub
`WorkspaceIntegration`, runs the idempotent migration (R10) before responding.

Workspace admins only. Other callers get `404`. Admins get `200` even while the feature is disabled
(`enabled: false`), so the settings page can show the toggle state. Every other Git Sync endpoint returns `404`
while the feature is disabled.

```json
{
  "enabled": true,
  "summary_comment_enabled": true,
  "legacy": {
    "present": true,
    "migrated_at": "2026-12-24T10:00:00Z",
    "status": "completed_with_errors",
    "read_only_notice": true
  }
}
```

### `PATCH /api/workspaces/{slug}/git-sync/settings/`

Workspace admin only. Body: `{ "summary_comment_enabled": false }`. `enabled` is read-only here; it is set by
staff tooling (R8). Response: the same shape as GET.

## Workspace connections

### `GET /api/workspaces/{slug}/git-sync/connections/`

```json
{
  "results": [
    {
      "id": "uuid",
      "kind": "workspace",
      "provider": "gitlab",
      "base_url": "http://gitlab.internal:8080",
      "auth_method": "token",
      "account_login": "platform-bot",
      "status": "connected",
      "status_reason": null,
      "created_by": { "id": "uuid", "display_name": "Ada" },
      "credentials_stored": true,
      "has_ca_bundle": false,
      "webhook_url": "https://plane.example.com/api/git-sync/webhooks/<path_token>/",
      "created_at": "2026-12-24T09:00:00Z"
    }
  ],
  "next_cursor": null
}
```

`webhook_url` is shown for every connection. The webhook secret is never returned by any GET.

### `POST /api/workspaces/{slug}/git-sync/connections/`

Workspace admin only. Creates a workspace connection.

Request (multipart when `ca_bundle` is attached, otherwise JSON):

```json
{
  "provider": "github",
  "base_url": "https://ghes.example.com",
  "auth_method": "github_app",
  "credentials": { "app_id": "123", "installation_id": "456", "private_key_pem": "-----BEGIN ..." },
  "ca_bundle": "(optional PEM text or file part)"
}
```

Response `201`: the connection shape above, plus `webhook_secret` **once**, in this response only (FR-006).
The connection is created with `status: "error"` until `POST .../test/` passes. Failure to store
credentials returns `500` with no partial row (research R2).

Errors: `400` invalid `base_url` (scheme not `http`/`https`, or unparsable); `400` provider mismatch for a
credential shape; `403` not workspace admin; `409` duplicate `(provider, base_url, account_id)`.

### `PATCH /api/workspaces/{slug}/git-sync/connections/{id}/`

Workspace admin only. Editable fields: `base_url`, `ca_bundle` (set or clear), `auth_method`. Changing
`base_url` sets `status: "error"` until re-tested. Credentials use the dedicated endpoint below.

### `PUT /api/workspaces/{slug}/git-sync/connections/{id}/credentials/`

Workspace admin only (or personal owner for personal connections). Replaces stored credentials. Body
shape as in create. Response `200` with the connection shape (no secret fields). Sets `status: "error"`
until re-tested. This is the only way to change credentials (FR-007, Story 1 scenario 3).

### `POST /api/workspaces/{slug}/git-sync/connections/{id}/test/`

Runs the connection test (FR-005). Admin or personal owner.

Response `200`:

```json
{
  "status": "connected",
  "checks": [
    {
      "check": "version",
      "method": "GET",
      "url": "http://gitlab.internal:8080/api/v4/version",
      "response_status": 200,
      "elapsed_ms": 84,
      "body_excerpt": "{\"version\":\"17.4.1\",\"revision\":\"...\"}",
      "ok": true
    },
    {
      "check": "groups",
      "method": "GET",
      "url": "http://gitlab.internal:8080/api/v4/groups?min_access_level=10",
      "response_status": 200,
      "elapsed_ms": 120,
      "body_excerpt": "[{\"id\":7,\"path\":\"platform\"}]",
      "ok": true
    }
  ]
}
```

Rules:
- `url` has query parameters and userinfo removed; `body_excerpt` is at most 2,048 bytes (FR-005, Story 1 scenario 2).
- Any failing check sets `status` to `error` and the connection is not marked `connected` (Story 1 scenario 2).
- Each check is also written to the sync log (outbound).
- Check set per provider: GitHub `GET /meta` or `/api/v3/meta` for GHES, plus `GET /user` or the installation
  check; GitLab `GET /api/v4/version` and `GET /api/v4/groups` or `/projects` for the token.

### `DELETE /api/workspaces/{slug}/git-sync/connections/{id}/`

Workspace admin only (or personal owner). Sets all linked `RepositoryLink.status` to `needs_reauthorization`
and `connection` to null. Existing Development entries remain (Edge Cases). Response `204`.

### `GET /api/workspaces/{slug}/git-sync/connections/{id}/repositories/?search=&cursor=`

Repository browser for the link picker (FR-011). Available to project admins and to the connection's owner.

```json
{
  "results": [
    { "provider_repo_id": "123", "full_path": "acme/web", "default_branch": "main", "visibility": "private", "web_url": "https://github.com/acme/web" }
  ],
  "next_cursor": null,
  "truncated": false
}
```

Stops at 5,000 items with `truncated: true` (Edge Cases).

## Personal connections

Only the owner can read, edit, test, replace credentials for, or delete a personal connection. A workspace admin who
is not the owner gets `403` on those routes (FR-008). Personal connections have no webhook fields.

### `GET /api/workspaces/{slug}/git-sync/me/connections/`

Returns the caller's own personal connections (same shape, `kind: "personal"`, `owner` set).

### `POST /api/workspaces/{slug}/git-sync/me/connections/`

Any workspace member (FR-008). Same body as workspace create, with `kind` implied. Returns `201` with the
connection shape. Webhook fields are omitted for personal connections (personal connections are used for
attribution and repository access, and do not register webhooks).

### OAuth flow for personal connections

- `GET /api/workspaces/{slug}/git-sync/me/oauth/{provider}/authorize/` returns the provider authorization URL with a
  signed `state` (the same approach as the existing OAuth callback state checks in `plane.authentication`).
- `GET /api/git-sync/oauth/callback/` validates `state`, exchanges the code, and stores the connection. It redirects
  to the profile Connections page.

## Project repository links

### `GET /api/workspaces/{slug}/projects/{project_id}/git-sync/connections/`

Connection picker for the link form. Project admins only. Returns the workspace connections and the caller's own
personal connections, as `{ "results": [...] }` with the same entry shape as the connections list. Not paginated.

### `GET /api/workspaces/{slug}/projects/{project_id}/git-sync/links/`

Visible to project members who can view the project. Shows, per link: repository, connection (kind, provider, account, status,
"connected by"), mappings, and status (FR-009, Story 2).

### `POST /api/workspaces/{slug}/projects/{project_id}/git-sync/links/`

Project admin only (FR-042).

```json
{
  "connection_id": "uuid",
  "repository": { "provider_repo_id": "123", "full_path": "acme/web" },
  "mappings": {
    "branch_created_state_id": null,
    "pr_opened_state_id": "uuid",
    "pr_ready_state_id": null,
    "pr_merged_state_id": "uuid",
    "pr_closed_state_id": null
  }
}
```

Response `201` with the link. Creates or reuses the `Repository` row (FR-014). Requires an active connection that
can see the repository. Errors: `409` when an active link already exists for `(project, repository)`;
`400` when a mapping state is not in the project.

### `PATCH /api/workspaces/{slug}/projects/{project_id}/git-sync/links/{id}/`

Project admin only. Updates `mappings` only.

### `DELETE /api/workspaces/{slug}/projects/{project_id}/git-sync/links/{id}/`

Project admin only. Sets `status: "unlinked"` (FR-013). New events stop for this project; existing Development
entries stay. Response `204`.

## Sync log

### `GET /api/workspaces/{slug}/git-sync/log/?kind=&result=&cursor=`

Workspace admin only. Returns entries with fields from FR-045 and Story 7. Entries older than 30 days are excluded.

### `GET /api/workspaces/{slug}/projects/{project_id}/git-sync/log/?kind=&result=&cursor=`

Project admin of the project. Entries scoped to `project`.

Entry shape:

```json
{
  "id": "uuid",
  "kind": "outbound",
  "created_at": "2026-12-24T09:12:00Z",
  "event_type": null,
  "method": "GET",
  "url": "https://gitlab.internal:8080/api/v4/projects/7/merge_requests",
  "request_headers": { "Accept": "application/json", "PRIVATE-TOKEN": "[redacted]" },
  "response_status": 502,
  "response_headers": { "Content-Type": "text/html" },
  "duration_ms": 1430,
  "response_body_excerpt": "<html>502 Bad Gateway ...",
  "result": "retry",
  "delivery_id": null,
  "error": "upstream 502"
}
```

Inbound entries include `event_type`, `delivery_id`, `repository`, and `payload` (redacted, FR-045). The
`payload` field is included on the inbound detail view only, `GET .../log/{entry_id}/`.

### `GET /api/workspaces/{slug}/git-sync/log/{entry_id}/`

Workspace admin only. Returns one entry in the shape above. `payload` is set for inbound entries and `null` for
outbound entries.

### `POST /api/workspaces/{slug}/git-sync/log/{delivery_id}/replay/`

Workspace admin, or project admin when every link of the delivery's repository in that project is theirs.
Re-enqueues the stored delivery (FR-038). Response `202`. Replay is idempotent (FR-026, SC-005).

## Development panel

### `GET /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/development/`

Returns the Development panel for a work item (FR-017). Visibility is the work item's visibility (FR-018, R9).

```json
{
  "branches": [
    { "id": "uuid", "name": "web-123-fix-login", "repository": "acme/web", "web_url": "https://github.com/acme/web/tree/web-123-fix-login", "source": "branch_name" }
  ],
  "pull_requests": [
    {
      "id": "uuid", "number": 42, "title": "Fix login redirect (WEB-123, API-7)", "author_login": "ada",
      "state": "draft", "ci_status": "pending", "repository": "acme/web",
      "web_url": "https://github.com/acme/web/pull/42", "sources": ["title"], "is_closing": false
    }
  ],
  "commits": [
    { "sha": "9f3c2a1", "title": "Fixes WEB-9: guard redirect", "author_login": "ada", "web_url": "https://github.com/acme/web/commit/9f3c2a1...", "repository": "acme/web" }
  ],
  "commits_truncated": false
}
```

`commits` holds at most the last 20 (FR-017). `commits_truncated` is true when more exist.

## Work item actions

### `POST /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/git-sync/branches/`

Requires edit permission on the work item (FR-033). Body: `{ "repository_link_id": "uuid" }`.
Creates `{identifier}-{slugified-title}` from the default branch via the link's connection (FR-035, R1).
Response `201` with the branch entry. On provider failure, returns `502` with
`{ "error": "<provider reason>", "provider_status": 422 }` and creates no Development entry (Story 5 scenario 4).

### `POST /api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/git-sync/draft-pulls/`

Requires edit permission on the work item (FR-034). Body: `{ "repository_link_id": "uuid", "branch": "web-123-fix-login-redirect" }`.
Opens a draft PR with the identifier in the title. Response `201` with the PR entry, or `502` on provider failure
as above.

## Error summary

| Status | Meaning |
|--------|---------|
| 400 | Validation failed (`base_url`, mapping state not in project, credential shape) |
| 403 | Caller lacks the role in the permission matrix |
| 404 | Workspace feature disabled, or resource not found or not visible |
| 409 | Duplicate connection or active link |
| 502 | Provider call failed; body carries the provider reason, no secrets |
