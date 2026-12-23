# Git Sync API Contract

This contract defines the planned REST surface. It is additive to Plane's existing `/api/` UI-facing API and `/api/v1/` programmatic API. `{slug}`, `{project_id}`, `{issue_id}`, `{connection_id}`, and `{link_id}` are workspace/project/work-item IDs or slugs as appropriate. Authenticated routes use the existing Plane session/token authentication and role checks.

## Workspace and personal connection routes (`/api/`)

| Method and path | Access | Contract |
|---|---|---|
| `GET /workspaces/{slug}/git-sync/` | Workspace member | Returns enablement and non-secret settings visible to the member. Disabled workspaces return feature unavailable. |
| `PATCH /workspaces/{slug}/git-sync/` | Workspace admin | Updates `enabled`, `summaries_enabled`, and default event-to-state-group mappings. |
| `POST /workspaces/{slug}/git-sync/connections/test/` | Workspace admin | Tests provider identity/version checks without persisting a connection. Accepts provider kind, base URL, credentials, and optional CA bundle. Returns one result per check: `status`, `duration_ms`, `response_excerpt` (max 2048 bytes, redacted), and safe error code. |
| `POST /workspaces/{slug}/git-sync/connections/prepare/` | Workspace admin | Begins self-managed provider setup and returns an expiring setup ID, provider event URL, and one-time generated webhook secret for manual provider configuration before activation. This secret is not returned after connection activation. GitHub.com uses the shared app event URL and has no per-connection webhook secret. |
| `GET /workspaces/{slug}/git-sync/connections/` | Workspace admin | Lists provider, account, base address, connecting member, status, and timestamps. Never returns credentials, private keys, OAuth tokens, CA bundle, webhook secret, or secret-bearing provider payload. |
| `POST /workspaces/{slug}/git-sync/connections/` | Workspace admin | Activates a tested workspace connection. Accepts provider metadata, encrypted-on-write credential input, and optional prepared setup ID. Returns non-secret connection metadata only. |
| `GET /workspaces/{slug}/git-sync/connections/{connection_id}/` | Workspace admin | Reads non-secret connection details. |
| `DELETE /workspaces/{slug}/git-sync/connections/{connection_id}/` | Workspace admin | Revokes/deactivates the connection and its grants; preserves activity and item history. |
| `GET /workspaces/{slug}/git-sync/personal-connections/` | Current member | Lists only the current member's personal connections in this workspace, without secrets. |
| `POST /workspaces/{slug}/git-sync/personal-connections/` | Current member | Creates a personal GitHub or GitLab connection through provider OAuth/access-token flow; secrets are encrypted and never returned. |
| `DELETE /workspaces/{slug}/git-sync/personal-connections/{connection_id}/` | Connection owner | Revokes the member's own connection. |

### Connection test response

```json
{
  "provider": "gitlab_self_managed",
  "checks": [
    { "name": "identity", "status": "passed", "duration_ms": 86, "response_excerpt": "{\"id\":42,\"username\":\"dev\"}" },
    { "name": "version", "status": "passed", "duration_ms": 31, "response_excerpt": "{\"version\":\"18.0\"}" }
  ],
  "overall_status": "passed"
}
```

The response excerpt is bounded and redacted before it leaves the backend. Secrets submitted to a test request are never echoed, even on validation failure.

## Repository and project-link routes (`/api/`)

| Method and path | Access | Contract |
|---|---|---|
| `GET /workspaces/{slug}/git-sync/connections/{connection_id}/repositories/` | Workspace/project member with link access | Cursor-paginated repository list available through that connection; optional search. Returns repository metadata and capabilities, never credentials. |
| `GET /workspaces/{slug}/projects/{project_id}/git-sync/repositories/` | Project member | Lists active project links and effective state mappings. |
| `POST /workspaces/{slug}/projects/{project_id}/git-sync/repositories/` | Project admin | Links an accessible repository using a connection grant. Copies workspace defaults resolved to project states. Duplicate active links return conflict or the existing link without duplication. |
| `PATCH /workspaces/{slug}/projects/{project_id}/git-sync/repositories/{link_id}/` | Project admin | Updates exact event-to-state mappings for this project. State IDs must belong to the project. |
| `DELETE /workspaces/{slug}/projects/{project_id}/git-sync/repositories/{link_id}/` | Project admin | Unlinks the repository. Stops new associations through this project link and preserves existing development history. |

## Work-item Development and actions (`/api/`)

| Method and path | Access | Contract |
|---|---|---|
| `GET /workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/development/` | User who can view the issue | Returns `branches`, non-draft `pull_requests`, and up to 20 latest `commits`, each with normalized author/state/CI metadata and provider URL. Query is scoped through existing issue visibility before reading references. |
| `POST /workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/development/branches/` | User who can edit the issue | Body: `{ "repository_link_id": "…" }`. Creates from repository default branch with `<identifier>-<slugified-title>`. Returns provider branch URL/name. |
| `POST /workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/development/pull-requests/` | User who can edit the issue | Body: `{ "repository_link_id": "…", "branch_name": "…" }`. Opens a draft request through that link's connection with identifier in title. Returns provider request metadata. |

The API v1 Development response must expose the same fields and apply the same issue visibility as the UI route. A caller who cannot retrieve the issue cannot retrieve its development data.

## Diagnostics and replay (`/api/`)

| Method and path | Access | Contract |
|---|---|---|
| `GET /workspaces/{slug}/git-sync/logs/` | Workspace admin | Cursor-paginated inbound deliveries and outbound calls from the previous 30 days. Includes type/ID/repository/result/error and sanitized details; provider calls include method, address, safe headers, status, duration, and a redacted excerpt up to 2 KB. |
| `GET /workspaces/{slug}/projects/{project_id}/git-sync/logs/` | Project admin | Same log shape, filtered strictly to links in this project. |
| `POST /workspaces/{slug}/git-sync/deliveries/{delivery_id}/replay/` | Workspace admin | Requeues an authenticated stored delivery through normal processing and de-duplication. Returns `{ "delivery_id": "…", "status": "queued" }`. |

## Programmatic API v1 (`/api/v1/`)

| Method and path | Access | Contract |
|---|---|---|
| `GET /workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/development/` | Same issue read permission as work-item detail | Same permitted Development representation as the UI API. |
| `GET /workspaces/{slug}/projects/{project_id}/git-sync/repositories/` | Project member | Read active repository links, provider metadata, and effective state mappings. |
| `POST /workspaces/{slug}/projects/{project_id}/git-sync/repositories/` | Project admin | Create a link using an accessible connection/repository grant. |
| `PATCH /workspaces/{slug}/projects/{project_id}/git-sync/repositories/{link_id}/` | Project admin | Update project event-to-state mappings. |
| `DELETE /workspaces/{slug}/projects/{project_id}/git-sync/repositories/{link_id}/` | Project admin | Unlink while preserving history. |

All v1 serializers are additive and exclude credential fields, webhook secrets, encrypted payloads, and unredacted provider diagnostics.

## Provider webhook ingress

| Method and path | Authentication | Contract |
|---|---|---|
| `POST /api/integrations/git-sync/webhooks/github/` | GitHub.com app webhook HMAC-SHA256 signature | Verify raw body with shared app secret using constant-time compare. Require delivery ID and event headers. Persist idempotently, enqueue, then acknowledge. |
| `POST /api/integrations/git-sync/webhooks/{setup_id}/` | Connection-scoped HMAC/signing secret or configured GitLab token header | Resolve only the setup/connection public identifier; validate signature/token before parsing or persistence. Require provider delivery key. Persist idempotently, enqueue, then acknowledge. |

Webhook endpoints do not use user authentication. Invalid authentication is rejected without storing payload details. Unknown but authenticated event types can be stored as ignored deliveries for diagnostics. The opaque route identifier is not a substitute for event signature validation.

## Shared response and error rules

- Standard Plane JSON response and pagination conventions apply.
- `400` indicates malformed configuration or invalid state mapping; `401/403` indicates authentication or role denial; `404` hides inaccessible work items/links; `409` indicates duplicate or conflicting active resource; `422` indicates provider validation failure; `429` preserves retry guidance where applicable.
- Provider/network errors return safe classification, per-check timing, and bounded redacted excerpts. Do not return exception traces, secret values, CA contents, or credentials embedded in request URLs.
- Provider event and outbound action effects are idempotent by durable database keys. Replays use existing records and normal uniqueness constraints.
