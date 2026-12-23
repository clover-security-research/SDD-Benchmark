# Git Sync HTTP API Contract

This document describes the REST resources and behavior required by the feature. Endpoint paths below are proposed canonical routes under the existing `/api` namespace; implementation should register them through the existing Django URL modules and include them in the generated API schema. All JSON responses use the repository's existing response and error conventions.

## Authentication and authorization

- Authenticated requests use the existing Plane session/token authentication.
- Workspace connections, workspace settings, and full sync logs require workspace-admin permission.
- A member may create, inspect, or revoke their personal connection. Project repository links and state mappings require project-admin permission.
- Work-item Development reads and branch/PR actions require the existing issue visibility and edit checks. Enforce restricted guest visibility on the server before querying linked Git records.
- Authorized workspace automation tools may read development records and manage repository links within the scopes granted to their existing API token.
- Provider credentials and webhook secrets are never returned by list/detail APIs. The newly generated webhook secret is returned exactly once in the create/rotate response.

## Resources

| Method and path | Purpose | Required behavior |
|---|---|---|
| `GET /api/workspaces/{workspace_slug}/git-sync/connections/` | List authorized connections | Return provider, account, base URL, owner/connecting member, scope, status and safe timestamps. Never include secrets. |
| `POST /api/workspaces/{workspace_slug}/git-sync/connections/` | Create a workspace connection | Workspace admin only. Validate provider/base URL/credentials or installation; accept optional certificate bundle. Return redacted connection and one-time webhook secret when generated. |
| `POST /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/test/` | Test connection | Return per-check name, outcome, elapsed milliseconds, HTTP status and redacted response excerpt up to 2 KB. Do not persist submitted secrets in diagnostics. |
| `POST /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/webhook-secret/` | Generate or rotate webhook secret | Workspace admin only. Return secret once; subsequent reads must omit it. Rotation invalidates the previous secret. |
| `POST /api/workspaces/{workspace_slug}/git-sync/oauth/{provider}/authorize/` | Start personal OAuth authorization | Authenticated member only. Create short-lived, single-use state bound to member/workspace/provider and return redirect URL. The callback consumes state and persists the personal connection. |
| `GET /api/workspaces/{workspace_slug}/git-sync/connections/{connection_id}/repositories/` | Browse repositories | Require project access and connection access. Paginate provider results and return provider repository ID, owner/path, URL, default branch and visibility. |
| `GET /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/` | List project links | Project admin/member visibility rules; include link status, connection label and repository metadata. |
| `POST /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/` | Link a repository | Project admin only. Body: `connection_id`, `provider_repository_id`; verify repository access through that connection before saving. |
| `PATCH /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/{link_id}/` | Update link settings | Project admin only. Supports event-to-state mappings and closing keyword configuration. State IDs must belong to the project. |
| `DELETE /api/workspaces/{workspace_slug}/projects/{project_id}/git-sync/repositories/{link_id}/` | Unlink repository | Project admin only. Stop new processing for that project and preserve already stored development history. |
| `GET /api/workspaces/{workspace_slug}/projects/{project_id}/issues/{issue_id}/development/` | Read Development panel | Apply issue visibility rules. Return branches, non-draft PRs/MRs, CI status and up to 20 recent commits; accept `include_drafts=true`. |
| `POST /api/workspaces/{workspace_slug}/projects/{project_id}/issues/{issue_id}/git-sync/branches/` | Create a branch | Require issue edit permission and active linked repository. Body selects `repository_link_id`; derive branch name from identifier and title, create from default branch using that link's connection. |
| `POST /api/workspaces/{workspace_slug}/projects/{project_id}/issues/{issue_id}/git-sync/pull-requests/` | Open a draft PR/MR | Require issue edit permission, an existing item branch and active linked repository. Use that link's connection; include the item identifier in the title. |
| `GET/PATCH /api/workspaces/{workspace_slug}/git-sync/settings/` | Read/update workspace settings | Workspace admin only. Includes `summary_comments_enabled`; defaults true for new workspaces. Opening this resource must ensure legacy migration has run. |
| `GET /api/workspaces/{workspace_slug}/git-sync/deliveries/` | Browse sync log | Workspace admins see the workspace. Project admins may filter to links in their projects and must not receive unrelated workspace deliveries. Include safe diagnostics only. |
| `POST /api/workspaces/{workspace_slug}/git-sync/deliveries/{delivery_id}/replay/` | Replay a delivery | Authorized admin only. Return `202 Accepted` and enqueue the same idempotent processing pipeline; record actor and replay attempt. |

## Shared response and error rules

- All timestamps are ISO 8601 UTC. Lists are paginated using the repository's established API pagination convention.
- Unknown or inaccessible work items return the same status/body behavior as the existing issue API to avoid identifier disclosure.
- A repository that is visible to the connection but inaccessible for required actions returns a field-level permission diagnostic and is not linked as usable.
- Provider failures use stable error categories (`authentication_failed`, `permission_denied`, `provider_unavailable`, `invalid_response`, `invalid_host`, `rate_limited`) plus a safe display message. Do not return raw exception text, credential-bearing headers, or full provider bodies.
- Provider tests and sync log excerpts are limited to 2 KB after redaction.
- Repeated create/link/action requests should use idempotency keys where a provider mutation can otherwise create duplicate branches or comments.
- Branch creation returns the branch ref and provider URL. Draft PR/MR creation returns the provider object ID, URL, title and draft state.

## API schema and compatibility

Represent the resources in the API's existing OpenAPI generation path (`drf-spectacular`). Add shared client types under `packages/types`; do not copy legacy response types that include `api_token`, `access_token`, or `webhook_secret`. Preserve existing GitHub integration routes during the read-only transition, but direct new UI flows to the Git Sync resources.
