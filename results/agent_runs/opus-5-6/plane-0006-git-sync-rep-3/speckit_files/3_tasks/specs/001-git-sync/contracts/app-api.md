# Contract: App API

Session-authenticated endpoints for `apps/web` and `apps/admin`. Views in `apps/api/plane/app/views/git_sync/`, routes in `plane/app/urls/git_sync.py`. Paths start with `/api/workspaces/<slug>/` unless noted.

## Rules for every endpoint

- Git Sync off for the workspace: `404`.
- IDs from another workspace, and personal repositories that are not shared: `404`, identical to an unknown ID.
- Roles use `allow_permission`. **WA** workspace admin, **WM** workspace member or admin, **PA** project admin (including a workspace admin who belongs to the project), **PM** project member or admin.
- No response contains a credential or webhook secret, except the two marked **once**.
- Errors: `{"error": "<message>", "error_code": "<CODE>"}`. Provider text appears only in test results and the sync log.

## Connections

| Method and path | Who | Purpose |
|---|---|---|
| `GET git-sync/` | WM | Settings, connection summary, migration status. For a WA, the first call starts legacy migration. |
| `PATCH git-sync/` | WA | `is_summary_comment_enabled`, `default_state_groups` |
| `GET git-sync/connections/` | WM | Provider, account, base URL, connected by, status |
| `POST git-sync/connections/` | WA | Create. Returns `webhook_url` and, **once**, a generated `webhook_secret` |
| `GET git-sync/connections/<id>/` | WM | |
| `PATCH git-sync/connections/<id>/` | WA | Workspace connections only |
| `DELETE git-sync/connections/<id>/` | WA, or owner of a personal connection | |
| `POST git-sync/connections/test/` | WA | Test unsaved values; stores nothing except masked log entries |
| `POST git-sync/connections/<id>/test/` | WA, or owner of a personal connection | |
| `POST git-sync/connections/<id>/webhook-secret/` | WA | Regenerate (returned **once**) or replace. Not for personal connections. |
| `GET git-sync/connections/<id>/repositories/?search=&cursor=` | PA of any project in the workspace | Repository browser. Personal connections return shared repositories only. |

**Create (GitLab)**

```json
{ "kind": "gitlab_token", "base_url": "https://git.corp.example/gitlab", "credential": "<token>",
  "group_path": "platform", "ca_bundle": "-----BEGIN CERTIFICATE-----..." }
```

**Create (GitHub Enterprise Server)**: `kind: "github_enterprise_app"`, `base_url`, `app_id`, `credential` (private key), `webhook_secret` (optional), `installation_id`. If several installations exist and none is given: `409 INSTALLATION_REQUIRED` with the list.

github.com connections are created only through the OAuth flow below, never through `POST`.

**Test result**: `200` even when checks fail.

```json
{ "ok": false, "is_plain_http": false,
  "checks": [{ "name": "version", "status": 401, "elapsed_ms": 84, "response_excerpt": "{\"message\":\"401 Unauthorized\"}", "error_code": null }] }
```

Both test endpoints share a limit of 10 per user per minute (`429`). Testing a saved connection with a changed `base_url` and no credential is refused, so the stored credential cannot be sent elsewhere.

**Codes**: `CREDENTIAL_REQUIRED`, `DESTINATION_NOT_ALLOWED`, `HTTPS_REQUIRED`, `HOST_NOT_APPROVED`, `INVALID_BASE_URL`, `INVALID_CA_BUNDLE`, `ENCRYPTION_FAILED` (500, nothing saved), `CONNECTION_EXISTS`.

## Authorization flow

Paths start with `/api/`.

| Method and path | Who | Purpose |
|---|---|---|
| `POST workspaces/<slug>/git-sync/oauth/start/` | See purpose | Returns `authorization_url` |
| `POST git-sync/oauth/complete/` | The user who started it | Body `{code, state, installation_id?}` |

| `purpose` | Who | Result |
|---|---|---|
| `attach_installation` | WA | Connection, after proof of administration (R5) |
| `reauthorize` | WA, or owner | Same connection; the account must match |
| `connect_personal` | WM | Personal connection, identity scopes only |
| `share_repositories` | Owner | Adds repository scope; the account must match |

The workspace, purpose and user come from the session, not from the request. The role is checked again on completion. Unknown, used, expired (10 minutes) or foreign state: `400 INVALID_STATE`. Others: `403 NOT_INSTALLATION_ADMIN`, `409 ACCOUNT_ALREADY_CONNECTED`, `409 ACCOUNT_MISMATCH`.

## Personal connections

| Method and path | Who | Purpose |
|---|---|---|
| `GET git-sync/personal-connections/me/` | WM | Own connections |
| `GET git-sync/personal-connections/<id>/repositories/` | Owner only | Own repositories, to choose from |
| `GET`, `POST git-sync/personal-connections/<id>/shared-repositories/` | Owner only | `POST` needs `external_id` and `acknowledged: true` |
| `DELETE git-sync/personal-connections/<id>/shared-repositories/<id>/` | Owner only | Immediate effect |

A workspace admin gets `404` for the last three.

## Repository links

Paths start with `projects/<project_id>/git-sync/`.

| Method and path | Who |
|---|---|
| `GET links/` | PM |
| `POST links/` | PA |
| `PATCH links/<id>/`, `DELETE links/<id>/` | PA |
| `GET`, `PATCH settings/` (`show_draft_pull_requests`) | PM read, PA write |

```json
{ "connection_id": "uuid", "repository_external_id": "4711",
  "state_mappings": { "pr_opened": "state-uuid", "pr_merged": "state-uuid", "pr_closed": null },
  "is_automation_enabled": true, "is_comment_enabled": true,
  "publish_details": false, "confirm_publish_public": false }
```

- Omitted `state_mappings` use the workspace defaults.
- The connection must be usable by the project and reach the repository now: otherwise `404 CONNECTION_NOT_AVAILABLE` or `400 REPOSITORY_NOT_REACHABLE`.
- `publish_details: true` on a non-private repository without confirmation: `409 PUBLISH_CONFIRMATION_REQUIRED`.
- Turning publishing off queues withdrawal of published details.
- Saving a migrated link with `reviewed: true` completes its review.
- The response includes `status`, `events_status`, `warnings` (for example `MAPPED_STATE_DELETED`) and `action_required_by`.

## Work item

Paths start with `projects/<project_id>/issues/<issue_id>/development/`.

| Method and path | Who |
|---|---|
| `GET` | Anyone who can view the item. Restricted guests: `issue_hidden_from_guest`, `403`. |
| `GET repositories/` | Item editors: repositories available for the actions |
| `POST branches/` `{link_id}` | Item editors |
| `POST pull-requests/` `{link_id, branch_id?}` | Item editors |

```json
{ "branches": [{ "id": "uuid", "name": "web-123-fix-login-redirect", "url": "…", "repository": "acme/web" }],
  "pull_requests": [{ "id": "uuid", "number": 482, "title": "…", "url": "…", "state": "open", "is_draft": false,
    "ci_status": "success", "author": { "name": "…", "login": "…", "avatar_url": "…" }, "repository": "acme/web" }],
  "commits": [{ "sha": "…", "message": "…", "url": "…", "stated_author": "…", "authored_at": "…" }] }
```

- `issue_id` must belong to `project_id`, and `link_id` to the same project.
- Create branch: `201`, or `200` with `already_exists: true`. Repeated clicks are serialized per item and repository.
- Codes: `BRANCH_HAS_NO_COMMITS`, `DRAFT_NOT_SUPPORTED`, `CONNECTION_NEEDS_REAUTHORIZATION`, `PROVIDER_UNAVAILABLE`.
- With publishing off, names and titles use the identifier only.

## Identities, log and legacy view

| Method and path | Who | Purpose |
|---|---|---|
| `GET git-sync/identities/?status=` | WA | |
| `POST git-sync/identities/confirm/` `{matches: [{identity_id, member_id}]}` | WA | One or many; members must be active, non-bot |
| `PATCH git-sync/identities/<id>/` | WA | Change, reject or clear |
| `GET git-sync/logs/`, `GET git-sync/logs/<id>/` | WA | Filters: connection, repository, direction, status |
| `GET projects/<project_id>/git-sync/logs/`, `.../<id>/` | PA | Repositories linked to this project; other projects' outcomes and restricted bodies removed |
| `POST git-sync/deliveries/<id>/replay/` | WA | `202`; `409` if queued or processing |
| `GET git-sync/legacy/` | WA | Legacy records, read-only, without credentials |

## Instance admin

`GET` / `PATCH /api/instances/configurations/` with the `GIT_SYNC` keys from research R4. Write-only keys return `{"key": "...", "value": "", "is_set": true}`.

## Web routes

| Route | Content |
|---|---|
| `/:workspaceSlug/settings/git-sync` | Connections, people matching, sync log |
| `/:workspaceSlug/settings/integrations` | Legacy page, read-only with banner |
| `/:workspaceSlug/settings/projects/:projectId/git-sync` | Links, mappings, publishing, log |
| `/settings/profile/git-sync` | Personal connections by workspace |
| `/git-sync/callback` | Completes authorization |
| `/god-mode/git-sync` | Instance settings |
