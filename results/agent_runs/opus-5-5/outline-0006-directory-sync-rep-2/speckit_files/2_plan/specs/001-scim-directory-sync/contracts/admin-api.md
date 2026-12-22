# Contract: Directory Sync Admin API (RPC)

**Base**: `POST {URL}/api/<method>` — Outline's existing RPC API (`server/routes/api/`). All endpoints use `auth()`, `validate(schema)` with zod schemas in a collocated `schema.ts`, presenters in `server/presenters/`, and return `{ data, policies? }`. Mutating endpoints use `transaction()` and are restricted to `AuthenticationType.APP` (session cookie) so API keys cannot change directory credentials or permissions. All endpoints return `404` when `DIRECTORY_SYNC_ENABLED=false` or the workspace is not eligible (FR-001).

Who may call: **Admin** = workspace admin; **Manager** = member with `directoryManager` (FR-002). Policies live in `server/policies/directoryConnection.ts`, `server/policies/teamLink.ts` and `server/policies/user.ts`.

## Connection — `server/routes/api/directorySync/`

| Method | Who | Request body | Response `data` | Notes |
|---|---|---|---|---|
| `directorySync.info` | Admin, Manager | `{}` | `DirectoryConnection` (below) or `null` | Never includes token or hashes. |
| `directorySync.overview` | Admin, Manager | `{}` | `{ usersCount, groupsCount, lastRequestAt, errorsLast24h, issues[] }` | FR-006. |
| `directorySync.enable` | Admin | `{}` | `DirectoryConnection` | Creates or re-enables. Event `directorySync.enable`. |
| `directorySync.disable` | Admin | `{}` | `DirectoryConnection` | Clears tokens; welcome links stop working; accounts unchanged (FR-044). Event `directorySync.disable`. |
| `directorySync.update` | Admin, Manager | `{ provider?, defaultRole?, allowAdminAssignment? }` | `DirectoryConnection` | `allowAdminAssignment` and `defaultRole: "admin"` admin-only (FR-024); turning `allowAdminAssignment` off while `defaultRole` is admin → `400`. Default role change schedules re-evaluation (FR-022). |
| `directorySync.rotateToken` | Admin; Manager only while `allowAdminAssignment` is off | `{}` | `{ connection: DirectoryConnection, token: "ol_scim_…", baseUrl }` | Token shown once (FR-003). Previous token valid 1 hour. Event `directorySync.rotateToken` (no token in event). |
| `directorySync.roleMappings` | Admin, Manager | `{}` | `DirectoryRoleMapping[]` | |
| `directorySync.updateRoleMappings` | Admin, Manager | `{ mappings: [{ externalGroupId: uuid, role: "admin"\|"member"\|"viewer"\|"guest" }] }` (≤500) | `DirectoryRoleMapping[]` | Replaces the whole set in one transaction. Any added or changed `admin` mapping by a Manager → `403` (FR-024). Schedules re-evaluation (FR-022). |
| `directorySync.groups` | Admin, Manager | `{ query?, limit, offset }` | `[{ externalGroupId, groupId, name, membersCount }]` | Pushed directory groups for the mapping picker. |

### `DirectoryConnection` presentation

```json
{
  "id": "uuid",
  "enabled": true,
  "provider": "okta",
  "providerName": "Okta",
  "baseUrl": "https://app.example.com/scim/v2",
  "hasToken": true,
  "tokenLast4": "9QzA",
  "tokenCreatedAt": "2026-12-12T10:00:00Z",
  "previousTokenExpiresAt": "2026-12-12T11:00:00Z",
  "defaultRole": "member",
  "allowAdminAssignment": false,
  "lastRequestAt": "2026-12-12T10:05:00Z",
  "createdAt": "…",
  "updatedAt": "…"
}
```

## Sync log — `server/routes/api/directorySyncLogs/`

| Method | Who | Request body | Response |
|---|---|---|---|
| `directorySyncLogs.list` | Admin, Manager | `{ status?: "2xx"\|"4xx"\|"5xx"\|number, method?, resourceType?, subject?: string, limit (≤100), offset }` | `{ data: DirectorySyncLog[], pagination }` newest first (FR-039). |
| `directorySyncLogs.info` | Admin, Manager | `{ id }` | `{ data: DirectorySyncLog }` |
| `directorySyncLogs.export` | Admin, Manager | same filters as `list`, no paging | `application/json` attachment `directory-sync-log-<date>.json`, an array of the same `DirectorySyncLog` objects as the list (FR-040), streamed, limited to retention window. Rate limited (`RateLimiterStrategy.TenPerMinute`). |

`subject` is matched case-insensitively against the entry's `subjects` (emails, userName, externalId, ids).

```json
{
  "id": "uuid",
  "createdAt": "…",
  "method": "PATCH",
  "path": "/Users/6c3e…",
  "query": "",
  "resourceType": "Users",
  "status": 200,
  "durationMs": 42,
  "requestHeaders": { "authorization": "[redacted]", "content-type": "application/scim+json", "user-agent": "Okta SCIM Client 1.0.0" },
  "requestBody": { "schemas": ["…PatchOp"], "Operations": [{ "op": "replace", "value": { "active": "False" } }] },
  "responseBody": { "id": "6c3e…", "active": false },
  "notes": []
}
```

## Directory manager permission — `server/routes/api/users/`

| Method | Who | Request body | Response |
|---|---|---|---|
| `users.updateDirectoryManager` | Admin | `{ id, directoryManager: boolean }` | `{ data: User, policies }` — refused for Viewer/Guest targets. Event `users.updateDirectoryManager`. Does not change role (FR-002). |

Changed behaviour on existing endpoints while the user is directory-managed and the connection is enabled (FR-019):

- `users.update` (name, email), `users.updateEmail`, `users.update_role` → `403` "Managed by <IdP>".
- `users.activate` by an admin is allowed and clears `suspendedByDirectory`.
- `users.info`/`users.list` include `directoryManaged`, `title`, `suspendedByDirectory`; `directoryProvider` and `directoryManager` only for Admin/Manager viewers.

## Groups — changed behaviour on existing endpoints

`groups.update`, `groups.add_user`, `groups.remove_user`, `groups.update_user`, `groups.delete` (and exclusion from `groups.deleteAll`) → `403` "Managed by <IdP>" for directory-managed groups while the connection is enabled (FR-027). `groups.info`/`groups.list` add `directoryManaged` and the policy reflects it so the UI disables controls.

## Workspace links — `server/routes/api/teamLinks/`

| Method | Who | Request body | Response |
|---|---|---|---|
| `teamLinks.list` | Admin | `{}` | Links where the team is either side, with `status: "pending_outgoing"\|"pending_incoming"\|"accepted"`, other workspace name/URL and shared domains. |
| `teamLinks.create` | Admin | `{ url: string }` (other workspace URL or subdomain) | Pending link. `400` if no shared allowed domain; response never reveals whether a workspace exists when it does not share a domain (same generic error). |
| `teamLinks.accept` | Admin of the linked workspace | `{ id }` | Accepted link; re-checks shared domain (FR-035). |
| `teamLinks.delete` | Admin of either side | `{ id }` | `{ success: true }`. |

All link actions are recorded as events with the acting admin (FR-043).
