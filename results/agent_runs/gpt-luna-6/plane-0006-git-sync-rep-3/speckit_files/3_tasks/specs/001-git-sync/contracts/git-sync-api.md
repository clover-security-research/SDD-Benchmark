# Git Sync API Contract

This is the proposed REST contract between the Plane web app, provider webhooks, and the Git Sync API. All authenticated routes use the existing Plane session/API authentication. Workspace and project permissions are checked by the API on every request. UUIDs are shown as `{id}` below. Provider payload normalization and write credentials stay server-side.

## Shared response rules

- Every normal response contains public metadata only. `access_token`, `refresh_token`, `private_key`, `client_secret`, and `webhook_secret` are never returned by list, detail, update, test, or log endpoints.
- The initial setup response for a provider-configured webhook may include a generated plaintext `webhook_secret` exactly once. Subsequent responses return `webhook_secret_configured: true` and an optional rotation timestamp. Plane's GitHub.com App uses its app-level endpoint and signing secret; that secret is not returned per installation.
- Error responses use Plane's existing JSON error envelope and include a stable code, safe message, and request ID. Never include saved credentials or raw auth headers.
- Dates use ISO 8601 UTC. Paginated collections follow existing Plane API pagination conventions.

## Workspace connections

| Method and path | Access | Behavior |
| --- | --- | --- |
| `GET /api/workspaces/{workspace_slug}/git-sync/connections/` | Workspace member | List workspace connections and personal connections available for repository selection; secrets omitted |
| `POST /api/workspaces/{workspace_slug}/git-sync/connections/` | Workspace admin | Begin or complete a workspace connection; accepts provider, host, auth mode and provider-specific setup values |
| `GET /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/` | Workspace admin, or personal owner | Get safe connection metadata |
| `PATCH /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/` | Workspace admin, or personal owner | Update allowed metadata/configuration; credentials are write-only |
| `DELETE /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/` | Workspace admin, or personal owner | Revoke/disconnect; linked activity remains readable |
| `POST /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/test/` | Workspace admin, or personal owner | Test credentials and host; return one diagnostic per request |
| `POST /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/webhook-secret/rotate/` | Workspace admin | Rotate a connection-specific webhook secret where supported; plaintext is returned only in this response |

### Create connection request

```json
{
  "provider": "gitlab",
  "owner_type": "workspace",
  "host_url": "https://git.example.com",
  "auth_mode": "group_token",
  "account_id": "group-123",
  "access_token": "write-only",
  "ca_bundle": "optional PEM bundle"
}
```

For GitHub.com App installation and personal OAuth, creation may return an `authorization_url` and opaque `state`; the callback completes the connection. GitHub.com App deliveries use the app-level callback/signing secret and are mapped to this connection by installation ID. For GitHub Enterprise Server, the request also supplies the customer GitHub App registration details needed for the selected host. For a GitLab token connection, Plane validates the token, discovers account identity/capabilities, and attempts group webhook creation if permitted.

### Safe connection response

```json
{
  "id": "uuid",
  "provider": "gitlab",
  "owner_type": "workspace",
  "owner": null,
  "host_url": "https://git.example.com",
  "account_id": "group-123",
  "account_name": "Engineering",
  "status": "active",
  "capabilities": {"group_webhook": true, "pull_requests": true},
  "webhook_callback_url": "https://plane.example.com/api/webhooks/git-sync/{opaque_route_key}/",
  "webhook_secret_configured": true,
  "last_tested_at": "2026-12-22T12:00:00Z"
}
```

The initial setup response may additionally include `webhook_secret`; later responses never do. Test diagnostics include request label, result, HTTP status, elapsed milliseconds, and redacted response excerpt capped at 2 KB.

## Repository picker and project links

| Method and path | Access | Behavior |
| --- | --- | --- |
| `GET /api/workspaces/{workspace_slug}/git-sync/repositories/` | Workspace member | List repositories discoverable through workspace and available personal connections; supports `connection_id`, `search`, and pagination |
| `GET /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/` | Project member | List links and linked repository metadata |
| `POST /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/` | Project admin | Link an available repository using its `connection_id`; a repo may be linked to multiple projects |
| `DELETE /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/{link_id}/` | Project admin | Unlink and stop future association for this project while retaining history |
| `PATCH /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/{link_id}/state-mappings/` | Project admin | Set/clear individual event-to-state mappings |

`POST` link request:

```json
{"repository_id":"uuid","connection_id":"uuid"}
```

State mapping request:

```json
{
  "branch_created_state_id":"uuid-or-null",
  "pull_request_opened_state_id":"uuid-or-null",
  "pull_request_ready_state_id":"uuid-or-null",
  "pull_request_merged_state_id":"uuid-or-null",
  "pull_request_closed_state_id":"uuid-or-null"
}
```

Every state must belong to the target project. Clearing a mapping uses `null`.

## Personal connections

| Method and path | Access | Behavior |
| --- | --- | --- |
| `POST /api/users/me/git-sync/connections/{provider}/authorize/` | Authenticated member | Begin account OAuth flow; returns redirect URL and short-lived state |
| `GET /api/users/me/git-sync/connections/` | Authenticated member | List own personal connections and safe metadata |
| `DELETE /api/users/me/git-sync/connections/{connection_id}/` | Connection owner | Revoke only the caller's personal connection |

OAuth callbacks use a one-time state bound to the initiating user, workspace, and provider. A different member cannot manage another member's personal connection.

## Development activity and actions

| Method and path | Access | Behavior |
| --- | --- | --- |
| `GET /api/workspaces/{workspace_slug}/projects/{project_id}/issues/{issue_id}/git-sync/development/` | User allowed to view issue | Return linked branches, PRs, and up to 20 latest commits, with normal issue visibility filtering |
| `POST /api/workspaces/{workspace_slug}/projects/{project_id}/issues/{issue_id}/git-sync/branches/` | User allowed to edit issue | Create branch from selected linked repo's default branch |
| `POST /api/workspaces/{workspace_slug}/projects/{project_id}/issues/{issue_id}/git-sync/pull-requests/` | User allowed to edit issue | Create draft PR/MR from selected item branch |

Branch request:

```json
{"repository_link_id":"uuid"}
```

Pull/merge request request:

```json
{"repository_link_id":"uuid","head_ref":"PLANE-123-fix-login"}
```

Branch name and PR title are server-generated from the Plane identifier and slugified item title. The selected repository link selects the provider connection. Provider errors are returned as safe actionable diagnostics and logged; an API success is returned only after the provider confirms creation.

## Sync log and replay

| Method and path | Access | Behavior |
| --- | --- | --- |
| `GET /api/workspaces/{workspace_slug}/git-sync/logs/` | Workspace admin; project admin with repository filter scope | Query entries for the last 30 days, filter by repository, connection, event type, result and direction |
| `GET /api/workspaces/{workspace_slug}/git-sync/logs/{entry_id}/` | Same as list scope | View the redacted payload/diagnostics permitted to caller |
| `POST /api/workspaces/{workspace_slug}/git-sync/logs/{entry_id}/replay/` | Workspace admin | Replay inbound event through idempotent processor; returns replay job/attempt ID |

Inbound records include event type, delivery ID, repository, result, safe error, and replayable payload. Outbound records include method, URL, redacted request/response headers, status, duration, and at most 2 KB of response body. Error-reporting breadcrumbs exclude event payloads.

## Provider webhook ingress

| Method and path | Authentication | Behavior |
| --- | --- | --- |
| `POST /api/webhooks/git-sync/{opaque_route_key}/` | Provider-specific HMAC/token verification against raw body and connection secret | Validate source and delivery metadata, persist/deduplicate, enqueue processing, return promptly |

Invalid signature/secret returns an authorization failure and is not enqueued. Repeated valid delivery IDs return success without producing duplicate issue transitions, activities, or summary comments. The opaque route key is not a replacement for signature/token verification.
