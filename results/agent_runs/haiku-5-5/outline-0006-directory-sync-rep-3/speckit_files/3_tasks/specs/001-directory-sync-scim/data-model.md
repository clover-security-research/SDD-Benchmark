# Data Model: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Entities from the spec's Key Entities section, mapped to Sequelize models in `server/models/` and PostgreSQL tables. Names follow the repository's snake_case table convention. Columns on existing tables are additions. All new columns are nullable or have defaults so that existing rows remain valid without a backfill.

## DirectoryConnection (new)

Table `directory_connections`, model `server/models/DirectoryConnection.ts`. One row per workspace, enforced by a unique index on `teamId`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `teamId` | UUID | FK to `teams`, unique |
| `idpType` | enum | `okta`, `entra_id`, `jumpcloud`, `onelogin`, `other` (FR-011) |
| `enabled` | boolean | Default `true`. Turning off revokes the token (FR-007) |
| `tokenHash` | string | SHA-256 of the current token, unique (research §2) |
| `previousTokenHash` | string, nullable | Hash of the token rotated out |
| `previousTokenExpiresAt` | timestamp, nullable | One hour after rotation (FR-010) |
| `defaultRole` | enum | `admin`, `member`, `viewer`, `guest`. Default `member` (FR-022) |
| `roleMappings` | JSONB | Ordered array of `{ groupName: string, role: UserRole }`, max 50 entries |
| `lastRequestAt` | timestamp, nullable | Updated on each authenticated request, throttled to once a minute |
| `createdById` | UUID | FK to `users` |
| `createdAt`, `updatedAt` | timestamp | |

**Validation**

- `groupName` is 1 to 255 characters after trimming. Matching is case-insensitive.
- `role` is one of the four `UserRole` values.
- `roleMappings` is replaced as a whole value on update, never mutated in place (AGENTS.md Sequelize JSON rule).

**Relationships**: has many `DirectorySyncLog`; has many managed `User` rows; has many `Group` rows.

## Directory-managed person (columns on `users`)

| Column | Type | Notes |
|--------|------|-------|
| `directoryConnectionId` | UUID, nullable | FK to `directory_connections`. Non-null means directory-managed |
| `directoryId` | string, nullable | The IdP's identifier for the person (FR-020). Unique per connection with a partial index where non-null |
| `suspendedByDirectory` | boolean | Default `false`. Set `true` by a directory suspension (FR-018, §10) |
| `title` | string, nullable | Job title from SCIM `title` (FR-015). New column |
| `canManageDirectorySync` | boolean | Default `false`. The "Manage directory sync" permission (FR-049, FR-050) |

**Derived values** (presenter and policy, not stored)

- `directoryManaged` = `directoryConnectionId IS NOT NULL`. Name, email and role are read-only when true (FR-024).
- `suspendedBy label` = `Suspended by <IdP>` when `suspendedAt IS NOT NULL AND suspendedByDirectory`, where `<IdP>` comes from `directory_connections.idpType`.

**State transitions** (`suspendedAt`, `suspendedByDirectory`)

```text
active ──(active:false | unassign | DELETE)──> suspended-by-directory
suspended-by-directory ──(active:true)──> active
active ──(admin suspends)──> suspended-by-admin          (existing behaviour)
suspended-by-admin ──(directory active:true)──> unchanged (directory does not reactivate admin suspensions)
suspended-by-directory ──(admin activates)──> active     (existing behaviour; clears suspendedByDirectory)
```

The last two rows follow the spec's rule that reactivation applies to a directory-suspended account (FR-017). An admin suspension is not overridden by the directory. The decision is recorded here because the spec does not state it.

**Validation**

- `email` equals SCIM `userName` and the primary `emails` value (FR-014). Comparison is case-insensitive.
- A changed email must not match another account in the workspace, ignoring case (FR-016).
- `role` is required to be an allowed `UserRole` (FR-021).

## Directory group (columns on `groups`)

| Column | Type | Notes |
|--------|------|-------|
| `directoryConnectionId` | UUID, nullable | FK to `directory_connections`. Non-null means directory-managed |
| `directoryId` | string, nullable | The IdP's group identifier. Unique per connection with a partial index where non-null |

The group's `name` holds the IdP display name, truncated to 255 characters (FR-042). `Group.externalId` is not used (research §8).

**Validation**: Membership changes are applied in one transaction, in batches of 200 (FR-041). Renaming or editing members of a directory group is refused (FR-026).

## Directory sync log entry (new)

Table `directory_sync_logs`, model `server/models/DirectorySyncLog.ts`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `connectionId` | UUID | FK to `directory_connections`, indexed with `createdAt` |
| `teamId` | UUID | Denormalised from the connection for team-scoped reads |
| `method` | string | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` |
| `path` | string | Request path, for example `/scim/v2/Users/abc` |
| `resourceType` | enum | `User`, `Group`, `ServiceProviderConfig`, `ResourceType`, `Schema`, `Other` |
| `status` | integer | HTTP response status (FR-044 status filter) |
| `durationMs` | integer | Time from request start to response finish |
| `requestHeaders` | JSONB | As received, with `authorization` masked (FR-048) |
| `requestBody` | text, nullable | As received, with `password` values replaced by `[REDACTED]` (research §5) |
| `responseBody` | text, nullable | As sent |
| `bodyTruncated` | boolean | True if either body exceeded 1 MiB |
| `email` | string, nullable | Extracted at write time for filtering |
| `externalId` | string, nullable | Extracted at write time for filtering |
| `createdAt` | timestamp | Retention reference (FR-046) |

**Indexes**

- `(connectionId, createdAt DESC)`: primary list order.
- `(connectionId, status)` and `(connectionId, method)`: status and method filters.
- GIN trigram on `requestBody`, and btree on `email` and `externalId`: "contains anywhere" filters (research §6).

**Lifecycle**: Rows older than 30 days are deleted by `CleanupOldDirectorySyncLogsTask` (FR-046). Rows are not updated after insert.

## Welcome link (not stored)

A signed JWT, not a database row (research §14).

| Claim | Value |
|-------|-------|
| `type` | `directory-welcome` |
| `id` | Account ID |
| `iat`, `exp` | Issued at, and issued plus 7 days (FR-031) |

Signed with the account's `jwtSecret`. Validation fails on signature mismatch, expiry, or a suspended or missing account (FR-032).

## Handover window (derived, not stored)

A credential is in its handover window when its owner has `suspendedByDirectory = true` and `suspendedAt` is less than 14 days ago. It applies to `ApiKey` and `OAuthAuthentication` rows owned by that user (FR-033). The window is computed at each request and each daily digest; it is not stored.

## Company workspace set (derived, not stored)

The other teams that share at least one `TeamDomain.name` with the connected team (research §16). Computed at request time. A person's accounts across this set are matched by case-insensitive email.

## Existing entities reused without change

- `User` (suspension, role, sessions via `jwtSecret`, avatar import through `UploadUserAvatarTask`).
- `GroupUser` (group memberships).
- `ApiKey` and `OAuthAuthentication` (handover credentials).
- `Event` (audit trail).
- `TeamDomain` (company workspace set).
- `Team` (`getPreference`, `emailSigninEnabled` is deliberately not consulted by the welcome route).

## Migrations

Generated with `yarn sequelize migration:create --name=add-directory-sync`, as one or more files:

1. Create `directory_connections` with its unique `teamId` index and `tokenHash` unique index.
2. Create `directory_sync_logs` with the indexes above. The GIN trigram index is created `CONCURRENTLY` in its own migration with `LockHelper.tryAcquire` polling, per AGENTS.md, so that it does not block startup on a large existing database.
3. Add the nullable and default-valued columns to `users` and `groups`, and their partial unique indexes. The `users` and `groups` partial indexes are created `CONCURRENTLY` in their own migration for the same reason.

No backfill is needed. Existing rows have `directoryConnectionId = NULL`, `suspendedByDirectory = false` and `canManageDirectorySync = false`.
