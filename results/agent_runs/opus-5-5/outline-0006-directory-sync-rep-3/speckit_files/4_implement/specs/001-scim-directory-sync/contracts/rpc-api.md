# Contract: Internal RPC API (`/api`) for Directory Sync

These endpoints follow the existing conventions:
- `POST /api/<namespace>.<action>`
- request validation with zod (`schema.ts` next to the router)
- `{ data, policies, pagination? }` responses
- cookie or API-key authentication through `auth()`
- `authorize()` against cancan policies

New router: `server/routes/api/directorySync/directorySync.ts` (+ `schema.ts`, `directorySync.test.ts`).
New router: `server/routes/api/teamLinks/teamLinks.ts`.
Changes in `server/routes/api/users/users.ts`.

All endpoints return `404` when `DirectorySyncHelper.isAvailable(team)` is false (self-hosted switch off, or the plan or rollout flag is missing on cloud).

## Abilities (server/policies, serialized to the client)

| Ability | Subject | Granted to |
|---|---|---|
| `manageDirectorySync` | Team | Admins, and people with `isDirectoryManager`. Requires the feature to be available. |
| `configureDirectorySync` | Team | Admins only. Covers enable and disable, `allowAdminRole`, and team links. |
| `grantDirectoryManager` / `revokeDirectoryManager` | User | Admins only. The target is another non-guest, non-suspended person in the team (grant) or anyone holding it (revoke). |
| `promote` / `demote` | User | Existing rules, **plus** the target is not directory-managed. |
| `update` (name/email fields) | User | Existing rules. Name and email changes are rejected when the target is directory-managed. |
| `update`, `delete`, membership changes | Group | Existing rules, **plus** the group is not linked to an enabled directory connection. |

## Endpoints

### `directorySync.info`

- **Auth**: `manageDirectorySync`.
- **Body**: `{}`.
- **Returns**: `data: DirectoryConnectionPresentation | null`.

```ts
interface DirectoryConnectionPresentation {
  id: string;
  provider: "okta" | "entra" | "jumpcloud" | "onelogin" | "other";
  providerName: string;
  enabled: boolean;
  baseUrl: string;              // `${env.URL}/scim/v2`
  hasToken: boolean;
  tokenLast4: string | null;
  tokenCreatedAt: string | null;
  previousTokenExpiresAt: string | null;
  defaultRole: UserRole;
  allowAdminRole: boolean;
  lastRequestAt: string | null;
  createdAt: string;
  updatedAt: string;
}
```

The token value is never present here.

### `directorySync.stats` (FR-006)

- **Auth**: `manageDirectorySync`.
- **Returns**: `{ peopleProvisioned, groups, lastRequestAt, errorsLast24h }`.

### `directorySync.update`

- **Auth**: `manageDirectorySync`. Fields marked † require `configureDirectorySync`.
- **Body**:

```ts
{
  enabled?: boolean;         // †
  provider?: DirectoryProvider;
  defaultRole?: UserRole;    // "admin" requires allowAdminRole
  allowAdminRole?: boolean;  // †
}
```

- **Behavior**:
  - Creates the connection on first enable.
  - `enabled: false` revokes all tokens immediately (FR-005).
  - A `defaultRole` change schedules role re-evaluation (FR-023).
- **Events**: `directorySync.enable`, `directorySync.disable` and `directorySync.update`, all with the acting user.
- **Errors**: `403` for a † field without the ability; `400` for `defaultRole: "admin"` while `allowAdminRole` is false.

### `directorySync.rotateToken` (FR-004)

- **Auth**: `manageDirectorySync`. The connection must be enabled.
- **Rate limit**: `RateLimiterStrategy.TenPerHour`.
- **Returns**: `{ data: DirectoryConnectionPresentation & { token: string } }`. `token` appears **only** in this response.
- **Behavior**: the previous token stays valid for 1 hour.
- **Event**: `directorySync.rotateToken`, with the acting user.

### `directorySync.mappings`

- **Auth**: `manageDirectorySync`.
- **Returns**: `data: Array<{ id, groupId, groupName: string | null, groupExists: boolean, role }>`.
- `groupExists: false` is rendered as "Group no longer exists".

### `directorySync.updateMappings`

- **Auth**: `manageDirectorySync`.
- **Body**: `{ mappings: Array<{ groupId: string; role: UserRole }> }` (max 200).
- **Behavior**:
  - Replaces the whole mapping set.
  - Every `groupId` must belong to the team.
  - `role: "admin"` requires `allowAdminRole`.
  - Schedules `DirectoryRoleEvaluationTask`.
- **Event**: `directorySync.mappingsUpdate`.

### `directorySync.logs.list` <a id="directorysynclogslist"></a>

- **Auth**: `manageDirectorySync`.
- **Pagination**: `pagination()` (offset/limit, max 100).
- **Body**:

```ts
{
  status?: "2xx" | "4xx" | "5xx";
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  resource?: "users" | "groups" | "discovery" | "other";
  term?: string;          // email or external id, exact (case-insensitive) match anywhere in the request
  since?: string;         // ISO date, optional
}
```

- **Returns**: `data: DirectorySyncLogPresentation[]`, newest first.

```ts
interface DirectorySyncLogPresentation {
  id: string;
  createdAt: string;
  method: string;
  path: string;
  query: string | null;
  resource: string;
  status: number;
  durationMs: number;
  requestHeaders: Record<string, string>;   // redacted
  requestBody: unknown | null;              // redacted
  responseBody: unknown | null;
}
```

### `directorySync.logs.info`

- **Auth**: `manageDirectorySync`.
- **Body**: `{ id }`.
- **Returns**: a single `DirectorySyncLogPresentation`. Returns 404 for other teams.

### `directorySync.logs.export` (FR-038)

- **Auth**: `manageDirectorySync`.
- **Rate limit**: `TenPerMinute`.
- **Body**: same filters as `logs.list`.
- **Returns**: `Content-Type: application/json`, `Content-Disposition: attachment; filename="directory-sync-log-<date>.json"`. The body is a JSON array of `DirectorySyncLogPresentation` matching the filter, newest first, capped at 10,000 entries.

### `users.update_directory_manager` (FR-002)

- **Auth**: `grantDirectoryManager` or `revokeDirectoryManager` on the target user.
- **Body**: `{ id: string; enabled: boolean }`.
- **Returns**: `{ data: UserPresentation, policies }`.
- **Event**: `users.grantDirectoryManager` or `users.revokeDirectoryManager`, with the acting admin (FR-040).

### `teamLinks.list`

- **Auth**: `configureDirectorySync`.
- **Returns**: `data: Array<{ id, otherTeam: { id, name, url } | null, direction: "outgoing" | "incoming", confirmedAt: string | null, createdAt }>`.
- For pending outgoing links, `otherTeam` shows only the `url` the admin entered.

### `teamLinks.create`

- **Auth**: `configureDirectorySync`.
- **Rate limit**: `TenPerHour`.
- **Body**: `{ url: string }` (the other workspace's URL or subdomain).
- **Behavior**:
  - Creates a pending link.
  - Always responds with success when the input is syntactically valid, so it does not reveal whether the workspace exists.
  - Linking to its own team gives 400.

### `teamLinks.confirm`

- **Auth**: `configureDirectorySync` in the team that did **not** request the link.
- **Body**: `{ id }`.
- **Event**: `teamLinks.confirm`.

### `teamLinks.delete`

- **Auth**: `configureDirectorySync` in either team.
- **Body**: `{ id }`.
- **Event**: `teamLinks.delete`.

## Changes to existing presenters

- `UserPresentation` gains:
  - `title: string | null`
  - `managedBy: string | null` (admin and directory-manager viewers only)
  - `isDirectoryManager?: boolean` (same viewers)
  - `suspendedBy?: { type: "user" | "directory"; name: string; at: string } | null`
- `GroupPresentation.externalGroup` gains `directory: { provider, providerName } | null`, so the existing "Synced" source column and badges show the IdP.
- `TeamPresentation` is unchanged. The availability flag comes through the policy abilities.
