# Contract: App API (session-authenticated, `apps/web`)

Base: `/api/` (`plane/app/urls/git_sync.py`). Authentication: the existing session/cookie auth with the CSRF and origin checks of the app API.

When Git Sync is disabled for the workspace (R19), every endpoint below returns `404`. Error bodies follow the existing `{"error": "..."}` shape. Any authorization failure returns `403 {"error": "You don't have the required permissions."}` (`allow_permission`).

Roles: **WA** = workspace admin; **WM** = any active workspace member; **PA** = project admin (or workspace admin who is a project member, as in `allow_permission`); **OWN** = owner of the personal connection; **EDIT** = can edit the issue (project Member+, not a guest); **VIEW** = can view the issue (project member and `issue_hidden_from_guest` is False).

## Credential rule (applies to every response)

A response never contains `access_token`, `refresh_token`, `private_key`, `webhook_secret`, `oauth_client_secret`, or any `*_encrypted` value (FR-006, SC-006). Connections expose:

```json
{ "credentials": { "access_token": "set" | null, "private_key": "set" | null,
                   "refresh_token": "set" | null, "webhook_secret": "set" | null } }
```

The only exception is `webhook_secret` in the **create** and **regenerate-secret** responses, which is shown once.

## Connection (shape)

```json
{
  "id": "uuid", "provider": "github|gitlab", "host_kind": "cloud|self_managed",
  "kind": "workspace|personal", "auth_type": "github_app|gitlab_token|oauth|personal_token",
  "base_url": "https://git.halvorsen.local", "host": "git.halvorsen.local",
  "account_login": "platform-team", "status": "connected|needs_reauth|error|disabled",
  "status_reason": "string", "connected_by": {"id": "uuid", "display_name": "..."},
  "owner": {"id": "uuid", "display_name": "..."} | null,
  "webhook_url": "https://plane.example.com/api/git-sync/webhooks/gitlab/<token>/",
  "webhook_registered": true, "has_ca_bundle": true,
  "credentials": { "...": "set" }, "migrated_from_legacy": false,
  "last_synced_at": "iso8601|null", "created_at": "iso8601"
}
```

Workspace members (WM) and every viewer of a personal connection that is not their own get the **reduced** shape: `id, provider, host, account_login, kind, owner, status` (FR-009, US7-6). `webhook_url` appears only for WA, and for OWN on personal connections.

## Endpoints

| # | Method & path | Roles | Purpose / FR |
|---|---|---|---|
| 1 | `GET workspaces/{slug}/git-sync/settings/` | WM (read), triggers legacy migration for WA | `{is_enabled, summary_comment_enabled, default_state_mapping, legacy: {migrated_at, migrated_connections, migrated_links}}` (FR-037, FR-020, FR-051) |
| 2 | `PATCH workspaces/{slug}/git-sync/settings/` | WA | Update `summary_comment_enabled`, `default_state_mapping` |
| 3 | `GET workspaces/{slug}/git-sync/connections/` | WM | List (full shape for WA, reduced otherwise) |
| 4 | `POST workspaces/{slug}/git-sync/connections/test/` | WA | Test **unsaved** input (FR-004). Body = create body. Response below |
| 5 | `POST workspaces/{slug}/git-sync/connections/` | WA | Create a workspace connection (FR-001/002/007/008). Response: Connection + `webhook_secret` (once) + `webhook_registration: {registered, scope, detail}` |
| 6 | `GET workspaces/{slug}/git-sync/connections/{id}/` | WM (reduced) / WA / OWN | Detail |
| 7 | `PATCH workspaces/{slug}/git-sync/connections/{id}/` | WA (workspace) / OWN (personal) | Replace credentials, CA bundle, base URL (re-tested before save) |
| 8 | `POST …/connections/{id}/test/` | WA / OWN | Test a saved connection |
| 9 | `POST …/connections/{id}/regenerate-webhook-secret/` | WA / OWN | Returns the new `webhook_secret` once and re-registers |
| 10 | `DELETE …/connections/{id}/` | WA / OWN | FR-010: erase credentials, links → `needs_reauth`, keep references |
| 11 | `GET workspaces/{slug}/git-sync/github/install-url/` | WA | `{url}` to install Plane's GitHub App, with a bound `state` |
| 12 | `GET workspaces/{slug}/git-sync/connections/{id}/repositories/?search=&cursor=` | PA of ≥1 project **and** `connection ∈ usable_by(user)` | Repository browser (FR-015, FR-012). `{results:[{provider_repo_id, full_path, visibility, default_branch, web_url}], next_cursor, truncated}` |
| 13 | `GET workspaces/{slug}/projects/{project_id}/git-sync/links/` | Project member (read) | Links with mapping, status and `access_owner` |
| 14 | `POST workspaces/{slug}/projects/{project_id}/git-sync/links/` | PA + usable connection | `{connection_id, provider_repo_id, state_mapping?, public_full_details?}`. Response: Link with pre-filled defaults (US2-6) |
| 15 | `PATCH …/git-sync/links/{link_id}/` | PA | Update `state_mapping`, `public_full_details` (the UI shows a warning; the server requires `confirm_public_details: true` when turning it on for a public repository) |
| 16 | `DELETE …/git-sync/links/{link_id}/` | PA | Unlink (soft delete, FR-019) |
| 17 | `GET workspaces/{slug}/projects/{project_id}/issues/{issue_id}/development/` | VIEW | Development panel (FR-023/024), shape below |
| 18 | `POST …/issues/{issue_id}/development/branches/` | EDIT | `{link_id?}` (required when >1 link). `201 {branch, created: true}` or `200 {branch, created: false, message: "branch_exists"}` (FR-038) |
| 19 | `POST …/issues/{issue_id}/development/pull-requests/` | EDIT | `{link_id?, branch_name?}`, then a draft PR (FR-039) |
| 20 | `GET workspaces/{slug}/git-sync/logs/?direction=&result=&project_id=&cursor=` | WA (all) / PA (own projects only) | Sync log list (FR-044/046) |
| 21 | `GET workspaces/{slug}/git-sync/logs/{log_id}/` | same scope | Detail including redacted headers/body |
| 22 | `POST workspaces/{slug}/git-sync/deliveries/{delivery_id}/replay/` | WA | `202 {status: "queued"}` (FR-043) |
| 23 | `GET users/me/git-sync/connections/?workspace={slug}` | Self | The member's personal connections (Profile → Connections) |
| 24 | `POST users/me/git-sync/connections/oauth/start/` | WM | `{workspace_slug, provider, host}`, returns `{authorize_url}` (state bound to user+session, R10) |
| 25 | `POST users/me/git-sync/connections/token/` | WM | Personal access token for self-managed hosts without OAuth (write-only) |

The OAuth callback is in [webhook-ingress.md](./webhook-ingress.md#oauth-callback) because it is served by `plane.git_sync.urls`.

### Create body (workspace connection)

```json
// GitLab self-managed
{ "provider": "gitlab", "host_kind": "self_managed", "base_url": "https://git.halvorsen.local",
  "auth_type": "gitlab_token", "access_token": "glpat-…", "group": "platform",
  "ca_bundle_pem": "-----BEGIN CERTIFICATE-----…", "register_webhook": true }
// GHES
{ "provider": "github", "host_kind": "self_managed", "base_url": "https://ghe.corp.example",
  "auth_type": "github_app", "app_id": "12", "private_key": "-----BEGIN RSA PRIVATE KEY-----…",
  "installation_id": 34, "webhook_secret": "optional", "ca_bundle_pem": null }
// github.com: created by the install callback (installation_id verified with App JWT), not by this body
```

Validation errors: `400 {"base_url": ["not_reachable_from_cloud" | "blocked_address" | "invalid_scheme"]}`. The message for Cloud reads: "This address is not reachable from Plane Cloud. Self-managed instances must be publicly reachable from Plane Cloud's published egress IPs." (US1-4)

### Test response (FR-004)

```json
{ "ok": false,
  "checks": [
    { "name": "instance_version", "url": "https://git.halvorsen.local/api/v4/version",
      "ok": true, "status": 200, "elapsed_ms": 142, "body_excerpt": "{\"version\":\"17.5.1\"…" },
    { "name": "group_access", "url": "https://git.halvorsen.local/api/v4/groups/platform",
      "ok": false, "status": 302, "elapsed_ms": 88,
      "body_excerpt": "<html>…", "redirect_refused_to": "https://sso.halvorsen.local/login",
      "error": "redirect_to_other_origin" }
  ] }
```

`body_excerpt` is ≤ 2,048 bytes, after redaction. A policy refusal produces `{"ok": false, "error": "blocked_address", "status": null}`, and no request is made.

### Development response (FR-023)

```json
{ "branches": [{ "id", "name", "repository": {"full_path","web_url"}, "web_url", "created_at" }],
  "pull_requests": [{ "id", "number", "title", "state": "open|draft|merged|closed", "is_draft": true,
                      "ci_status": "success", "author": {"login","display_name|null"},
                      "repository": {...}, "web_url", "updated_at" }],
  "commits": [{ "sha", "short_sha", "message_title", "git_author_name", "web_url", "committed_at" }],
  "commits_total": 35,
  "can_create_branch": true, "links": [{ "id", "repository_full_path", "status" }] }
```

`commits` contains at most 20, newest first. `git_author_email` is never returned. `links` is present only for EDIT.

### Sync log entry (shape)

```json
{ "id", "direction": "inbound|outbound", "created_at", "result", "error",
  "event_type", "delivery_id", "repository_path",
  "request_method", "request_url", "request_headers": {"Authorization": "[REDACTED]", "Accept": "…"},
  "response_status", "response_headers": {...}, "response_body", "duration_ms",
  "payload": {...}   // inbound, detail endpoint only, redacted
}
```

## Activity serializer extension

Activity items for state changes made by automation gain:

```json
"git_sync": { "origin": "Git Sync", "event": "pr_merged", "source_label": "#482",
              "source_url": "https://…/pull/482", "provider_actor_login": "jdoe" }
```

The rendered text is "{actor} moved {ID} to {State} via {source_label}" (FR-029).
