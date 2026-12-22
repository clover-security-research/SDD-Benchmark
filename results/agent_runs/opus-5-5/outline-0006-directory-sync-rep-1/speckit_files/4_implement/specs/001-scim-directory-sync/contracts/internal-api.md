# Contract: Internal RPC API (`/api`) for Directory Sync settings

These are Outline's existing RPC-style endpoints: `POST /api/<resource>.<action>`, JSON body, session/API-key auth through `auth()`, Zod schemas via `validate()`, `transaction()` for writes, and responses `{ data, policies? }`. Routers live in `server/routes/api/directoryConnections/` and `server/routes/api/directorySyncLogs/` and are registered in `server/routes/api/index.ts`.

When `DIRECTORY_SYNC_ENABLED=false`, or the team is not entitled (research R10), every endpoint below returns `404`. Directory managers authenticate with `AuthenticationType.APP` only (`auth({ type: AuthenticationType.APP })`) for token and permission endpoints. An API key must not mint SCIM tokens.

Abilities (see research R11):
- **M** = `manageDirectory` (admin, or directory manager while the connection is enabled)
- **A** = `administerDirectory` (admin only)

## directoryConnections.info

- **Auth**: M
- **Body**: `{}`
- **Response**: `{ data: DirectoryConnection | null, policies }`

```ts
interface DirectoryConnection {
  id: string;
  enabled: boolean;
  idp: "okta" | "entra" | "jumpcloud" | "onelogin" | "other";
  baseUrl: string;              // `${URL}/scim/v2`
  tokenLast4: string | null;
  tokenCreatedAt: string | null;
  previousTokenExpiresAt: string | null;
  defaultRole: UserRole;
  roleMapping: { externalGroupId: string; displayName: string; role: UserRole }[];
  manageAdmins: boolean;
  lastRequestAt: string | null;
  overview: { peopleProvisioned: number; groups: number; errorsLast24h: number };
  groups: { externalGroupId: string; displayName: string }[]; // directory groups, used by the mapping picker
}
```

## directoryConnections.update

- **Auth**: M for `idp`, `defaultRole` (non-admin values) and `roleMapping` (non-admin roles). A for `enabled`, `manageAdmins`, and any Admin `defaultRole`/mapping, and for changing or removing an existing Admin mapping.
- **Body**: `{ enabled?: boolean; idp?: Idp; defaultRole?: UserRole; roleMapping?: RoleMapping[]; manageAdmins?: boolean }`
- **Effects**:
  - First `enabled: true` creates the row (`createdById = actor`).
  - `enabled: false` nulls all token hashes (FR-033).
  - Changing `defaultRole`/`roleMapping` schedules `DirectoryRoleReconcileTask` after commit (FR-021).
  - Records `directory_connections.update`.
- **Errors**: `403` when M tries an A-only change. `400` "Allow the directory to manage admins must be on to map a group to Admin." `400` when turning `manageAdmins` off while Admin mappings exist.

## directoryConnections.generateToken

- **Auth**: M, APP sessions only. Rate limit `RateLimiterStrategy.TenPerHour`.
- **Body**: `{}`
- **Response**: `{ data: { token: "ol_scim_…", baseUrl, previousTokenExpiresAt } }`. This is the only time the plaintext token is returned.
- **Effects**: The current hash moves to previous with expiry `now + 1h`. Any older previous token is dropped. Records `directory_connections.token_generated`.
- **Errors**: `400` when the connection is disabled.

## directoryConnections.revokeTokens

- **Auth**: M, APP sessions only.
- **Body**: `{}`
- **Effects**: Nulls the current and previous token. Records `directory_connections.tokens_revoked`.

## users.updateDirectoryManager

- **Auth**: A, APP sessions only.
- **Body**: `{ id: string (uuid); enabled: boolean }`
- **Effects**: Sets `users.canManageDirectory`. Records `users.update_directory_manager`. Effective on the target's next request.
- **Errors**: `404` for users outside the team. `400` for suspended or guest users (guests cannot manage settings).

## directorySyncLogs.list

- **Auth**: M
- **Body** (paginated, existing `pagination()` middleware):
  ```ts
  {
    status?: "2xx" | "4xx" | "5xx" | number;
    method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
    resource?: "Users" | "Groups" | "ServiceProviderConfig" | "ResourceTypes" | "Schemas";
    query?: string;          // email or externalId; lowercased; matched against `subjects` (exact element) or path
    offset?: number; limit?: number;  // limit ≤ 100
  }
  ```
- **Response**: `{ data: DirectorySyncLogEntry[], pagination }`, newest first.
  ```ts
  interface DirectorySyncLogEntry {
    id: string; createdAt: string; method: string; path: string; query: string | null;
    resource: string; status: number; durationMs: number;
    requestHeaders: Record<string, string>; requestBody: unknown | null; requestBodyRaw: string | null;
    responseBody: unknown | null;
  }
  ```

## directorySyncLogs.info

- **Auth**: M. **Body**: `{ id }`. **Response**: `{ data: DirectorySyncLogEntry }`. `404` when the entry is not in the actor's team.

## directorySyncLogs.export

- **Auth**: M. Rate limit `RateLimiterStrategy.TenPerMinute`.
- **Body**: same filters as `list` (no pagination). The server caps the result at 10,000 entries (30 days of retention at expected volumes). Above the cap it returns `400` asking the user to narrow the filters.
- **Response**: `{ data: DirectorySyncLogEntry[] }`. These are exactly the filtered entries in the same shape as `list`, already redacted (FR-039). The client saves them as `directory-sync-log-<date>.json`.

## Changed existing endpoints

| Endpoint | Change |
|---|---|
| `users.update` | Refuse `name` changes for a directory-managed user while the connection is enabled (`403` "Managed by <IdP>"). The user's own preferences remain editable. |
| `users.updateEmail` (and the email change confirmation flow) | Refuse for directory-managed users while the connection is enabled. |
| `users.update_role` | Refuse for directory-managed users while the connection is enabled. |
| `users.suspend` | Unchanged (admins may still suspend; sets `suspensionSource: "user"`). |
| `users.activate` | Clears `suspensionSource`. Admins may lift directory suspensions manually. |
| `groups.update`, `groups.add_user`, `groups.remove_user`, `groups.update_user` (membership edits) | Policy denies when `group.directoryConnectionId` is set and the connection is enabled (FR-025). The error message explains that the group is managed by the IdP. Collection/document access grants to the group remain editable. |
| `groups.delete`, `groups.deleteAll` | Denied in Outline for directory groups while the connection is enabled (deletion comes from the IdP). `groups.deleteAll` skips them. |
| `users.info`/`users.list` presenters | Add `title`, plus `directoryManaged` and `directoryIdp` for admins and directory managers. |
| `auth.info` policies | Include `manageDirectory` and `administerDirectory` abilities on the team. |

## Auth route

`GET /auth/directory.welcome?token=<jwt>`: verifies the welcome JWT (research R14), then `302` to `/login?email=<email>` on the workspace host. Invalid or expired tokens `302` to `/login?notice=welcome-expired`. It never sets a session cookie.
