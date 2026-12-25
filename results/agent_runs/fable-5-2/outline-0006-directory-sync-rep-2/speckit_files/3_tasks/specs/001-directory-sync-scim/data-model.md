# Data Model: Directory Sync (SCIM 2.0 provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL, accessed through Sequelize models in `server/models/`. Migrations are generated with `yarn sequelize migration:create`. Every new table carries `teamId`, and every query made on behalf of a connection filters by it.

## New tables

### `directory_connections` — model `DirectoryConnection`

One per workspace (FR-048). Created the first time Directory Sync is turned on and kept when it is turned off, so the preset, default role and mappings survive.

| Column | Type | Notes |
|--------|------|-------|
| `id` | uuid, PK | |
| `teamId` | uuid, FK `teams`, `ON DELETE CASCADE`, **unique** | At most one connection per workspace. |
| `idp` | enum `okta`, `entra`, `jumpcloud`, `onelogin`, `other` | Preset; drives help text and the "Managed by …" / "Suspended by …" name. Default `other`. |
| `tokenHash` | string, null, **unique** | SHA-256 of the current token. Excluded from changesets and presenters. |
| `tokenLast4` | string(4), null | Shown in settings to identify the token. |
| `tokenCreatedAt` | timestamp, null | |
| `previousTokenHash` | string, null, **unique** | SHA-256 of the token being rotated out. |
| `previousTokenExpiresAt` | timestamp, null | One hour after rotation; null when ended immediately. |
| `defaultRole` | enum `UserRole`, default `member` | FR-021. |
| `lastRequestAt` | timestamp, null | Updated after a response, at most every few seconds. |
| `createdById` | uuid, FK `users`, `ON DELETE SET NULL` | Admin who first turned the feature on. |
| `createdAt`, `updatedAt` | timestamp | |

Rules:

- The plaintext token is never stored (FR-049). `tokenHash` and `previousTokenHash` are never returned by any presenter.
- Turning the feature off sets `tokenHash`, `tokenLast4`, `tokenCreatedAt`, `previousTokenHash` and `previousTokenExpiresAt` to null (FR-051).
- Whether the feature is on is `TeamPreference.DirectorySync` on the team, not a column here (research R17).

Token lifecycle:

```text
(no token) ──generate──▶ current
current ──generate──▶ current' + previous(expires in 1 h)
current ──generate, end previous now──▶ current'
previous ──expiry reached──▶ ignored (cleared on next write)
any ──feature turned off──▶ (no token)
```

### `directory_role_mappings` — model `DirectoryRoleMapping`

| Column | Type | Notes |
|--------|------|-------|
| `id` | uuid, PK | |
| `teamId` | uuid, FK `teams`, cascade | |
| `directoryConnectionId` | uuid, FK `directory_connections`, cascade | |
| `externalGroupId` | uuid, FK `external_groups`, cascade | The pushed IdP group. Cascade implements "mappings pointing to it are dropped" (FR-027). |
| `role` | enum `UserRole` | |
| `createdById` | uuid, FK `users`, set null | |
| `createdAt`, `updatedAt` | timestamp | |

Indexes: unique `(directoryConnectionId, externalGroupId)`.

Validation: the external group must belong to the same connection; `role` must be one of admin, member, viewer, guest; Guest requires the workspace's `Guests` entitlement.

### `directory_group_members` — model `DirectoryGroupMember`

Membership exactly as the IdP pushed it (research R9). `GroupUser` rows are derived from it for non-guests.

| Column | Type | Notes |
|--------|------|-------|
| `id` | uuid, PK | |
| `teamId` | uuid, FK `teams`, cascade | |
| `externalGroupId` | uuid, FK `external_groups`, cascade | |
| `userId` | uuid, FK `users`, cascade | Must be a user of the same team. |
| `createdAt` | timestamp | |

Indexes: unique `(externalGroupId, userId)`; `(userId)`.

### `directory_sync_logs` — model `DirectorySyncLog`

One row per authenticated provisioning request (FR-039). Insert-only.

| Column | Type | Notes |
|--------|------|-------|
| `id` | uuid, PK | |
| `teamId` | uuid, FK `teams`, cascade | |
| `directoryConnectionId` | uuid, FK `directory_connections`, cascade | |
| `method` | string(8) | |
| `path` | string | Path below the base address, e.g. `/Users/{uuid}`. |
| `query` | text, null | Raw query string. |
| `resourceType` | enum `user`, `group`, `discovery` | Derived from the path, for filtering. |
| `status` | smallint | Response status. |
| `durationMs` | integer | |
| `requestHeaders` | jsonb | Redacted. |
| `requestBody` | jsonb, null | Redacted. |
| `responseBody` | jsonb, null | |
| `identifiers` | text[] | Lowercased search keys (research R15). Not presented. |
| `createdAt` | timestamp | |

Indexes: `(teamId, createdAt DESC)`; `(teamId, status, createdAt DESC)`; GIN on `identifiers`; `(createdAt)` for retention.

Rules:

- Credential values are replaced with `"[REDACTED]"` before the row is built (FR-040). There is no code path that stores an unredacted header or body.
- Reads always add `createdAt > now() - interval '30 days'`; a daily task deletes older rows (FR-043).
- Requests refused at authentication produce no row (FR-044).

## Changed tables

### `users` — model `User`

| New column | Type | Notes |
|------------|------|-------|
| `externalId` | string(255), null | The IdP's identifier (FR-017). |
| `directoryManagedAt` | timestamp, null | Marker: linked to the directory. |
| `directoryRole` | enum `UserRole`, null | Explicit role last sent by the IdP (research R10). |
| `directorySuspendedAt` | timestamp, null | Set when the directory made the current suspension (research R11). |
| `title` | string(255), null | Job title (FR-013). |
| `isDirectoryManager` | boolean, not null, default false | Delegated permission (FR-046). |

Indexes: unique partial `(teamId, externalId) WHERE externalId IS NOT NULL`; `(teamId, lower(email))`; partial `(teamId, directorySuspendedAt) WHERE directorySuspendedAt IS NOT NULL` for handover queries.

Derived state (getters on the model, mirrored on `app/models/User.ts`):

- `isDirectoryManaged` — `directoryManagedAt` is set **and** the team has Directory Sync on. When the feature is off the marker stays but has no effect (FR-051).
- `isSuspendedByDirectory` — `directorySuspendedAt` is set.

Invariants:

- `directorySuspendedAt IS NOT NULL` implies `suspendedAt IS NOT NULL` and `suspendedById IS NULL`.
- `isDirectoryManager` is cleared when the role becomes Guest.
- For a directory-managed person while the feature is on, `name`, `email` and `role` change only through the directory.

Suspension state:

```text
                 directory deactivates                 directory activates
   Active ───────────────────────────────▶ Suspended by directory ─────────▶ Active
     │        (suspendedAt, directorySuspendedAt set;                (both cleared;
     │         jwtSecret rotated; users.suspend)                      welcome email)
     │
     │ admin suspends                      directory activates
     └───────────────▶ Suspended by admin ─────────────────────▶ Suspended by admin
                         │    ▲             (no change; SCIM reports active:false)
        admin activates  │    │ directory deactivates (no change)
                         ▼    │
                        Active
```

An admin may lift a directory-made suspension only while Directory Sync is off.

### `external_groups` — model `ExternalGroup`

| Change | Notes |
|--------|-------|
| `authenticationProviderId` becomes nullable | |
| New `directoryConnectionId` uuid, null, FK `directory_connections`, cascade | |
| Check constraint: exactly one of `authenticationProviderId`, `directoryConnectionId` is set | |
| Unique partial index `(directoryConnectionId, externalId) WHERE directoryConnectionId IS NOT NULL` | |

A **directory group** is a `Group` with an `ExternalGroup` whose `directoryConnectionId` is set. It is read-only in Outline while the feature is on (FR-025).

### `groups` — model `Group`

No new columns. `Group.externalId` continues to mirror the linked external identifier.

### `teams` — model `Team`

No new columns. `preferences` gains the key `directorySync: boolean` (`TeamPreference.DirectorySync`), which can only be changed through `directorySync.enable` / `directorySync.disable`.

### `events`

The `authType` enum gains the value `directory`. Rows written by the directory have `actorId` null, `authType = 'directory'` and `data.directoryConnectionId` set (FR-054).

### `apiKeys`, `oauth_authentications`

No schema change. Reassignment updates `userId` (for OAuth, on every row sharing the `grantId`).

## Entities that are not tables

- **Get started link** — a signed token bound to one account and one email address, valid 7 days (research R13).
- **Handover item** — an API key, or an OAuth grant, owned by a person whose `directorySuspendedAt` is within the last 14 days (research R20).
- **Directory manager permission** — `users.isDirectoryManager`.

## Shared types (`shared/types`)

- `AuthenticationType.DIRECTORY`
- `PlanFeature.DirectorySync`
- `TeamPreference.DirectorySync`
- `DirectoryProvider` enum (`okta`, `entra`, `jumpcloud`, `onelogin`, `other`)
- `DirectorySyncValidation` in `shared/validations.ts` (maximum members per request 1,000; list page maximum 200; log download maximum 10,000)

## Validation rules by requirement

| Rule | Source |
|------|--------|
| `userName` equals the primary email, compared case-insensitively; otherwise reject. | FR-012 |
| Email unique within the workspace, case-insensitive; conflict otherwise. | FR-011, FR-014 |
| `externalId` unique within the workspace. | FR-017 |
| Role is one of admin, member, viewer, guest. | FR-020 |
| No change may leave the workspace without an active admin. | FR-019 |
| Group display name ≤ `GroupValidation.maxNameLength` and not equal to a group outside this connection. | FR-026 |
| At most 1,000 member values in one group request; applied in one transaction. | Edge cases |
| Every identifier is resolved inside the connection's workspace. | FR-004 |

## Migration order

1. Add `directory` to the `events.authType` enum.
2. Create `directory_connections`.
3. Alter `external_groups` (nullable provider, new column, constraint, index).
4. Create `directory_role_mappings`, `directory_group_members`, `directory_sync_logs`.
5. Add columns and indexes to `users` (indexes created concurrently, one per migration, following the existing index migrations).

All migrations are additive and reversible; no existing rows change.
