# Data Model: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-directory-sync-scim` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Storage follows `AGENTS.md`: Sequelize models in `server/models/`, migrations generated with `yarn sequelize migration:create`, and indexes for every query path listed below.

## Entity overview

```text
Team (workspace) ──1:1── DirectoryConnection ──1:N── DirectoryRoleMapping
     │                         │
     │                         └──1:N── DirectorySyncLog   (30-day retention)
     │
     ├──1:N── User (directory-managed when directoryConnectionId is set)
     │            └── optional scimExternalId, directorySuspendedAt
     │
     └──1:N── Group (directory-managed when directoryManaged is true)
```

## DirectoryConnection

One row per workspace. Table `directory_connections`. Model `server/models/DirectoryConnection.ts`.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key (`IdModel`). |
| `teamId` | UUID | no | FK to `teams`. Unique: one connection per workspace. |
| `providerType` | string enum | no | `okta`, `entra`, `onelogin`, `jumpcloud`, `other`. Informational, used for the "Managed by <IdP>" label. |
| `enabled` | boolean | no | Default `true`. Turning off sets it to `false` and clears the token hashes (FR-032). |
| `currentTokenHash` | string(64) | yes | SHA-256 hex of the current token. Null when the connection is disabled. |
| `previousTokenHash` | string(64) | yes | SHA-256 hex of the token before the last rotation. |
| `previousTokenExpiresAt` | timestamp | yes | `rotatedAt + 1 hour`. Previous token is rejected after this time (FR-031). |
| `tokenCreatedAt` | timestamp | yes | When the current token was generated. |
| `defaultRole` | enum | no | `admin`, `member`, `viewer`, `guest`. Default `member` (spec Assumptions). |
| `createdById` | UUID | yes | FK to `users`, the admin who turned sync on. |
| `lastRequestAt` | timestamp | yes | Updated on each authenticated request. |
| `createdAt`, `updatedAt` | timestamp | no | Standard. |

**Validation rules**
- A token hash is required whenever `enabled` is true.
- `defaultRole` must be one of the four roles (FR-011).
- `previousTokenExpiresAt` is set only when `previousTokenHash` is set.

**State transitions**

```text
disabled ──enable (admin)──▶ enabled, no token  ──generate token──▶ enabled, token A
enabled, token A ──rotate──▶ enabled, token B, previous = A (until +1h)
enabled, token B, previous = A ──(time passes)──▶ previous cleared on next read
enabled ──disable (admin)──▶ disabled, hashes cleared, all accounts keep their state (FR-032)
```

## DirectoryRoleMapping

Table `directory_role_mappings`. Model `server/models/DirectoryRoleMapping.ts`.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `connectionId` | UUID | no | FK to `directory_connections`, `ON DELETE CASCADE`. |
| `groupExternalId` | string(255) | no | Provider's group identifier. |
| `role` | enum | no | `admin`, `member`, `viewer`, `guest`. |
| `createdAt`, `updatedAt` | timestamp | no | Standard. |

**Constraints and indexes**
- Unique `(connectionId, groupExternalId)`. One rule per group.
- Index on `connectionId`.

**Validation rules**
- The role calculator takes the highest role among matched groups (admin > member > viewer > guest).

## User (additions)

Existing table `users`. Model `server/models/User.ts`. New columns only:

| Field | Type | Null | Notes |
|---|---|---|---|
| `directoryConnectionId` | UUID | yes | FK to `directory_connections`, `ON DELETE SET NULL`. Non-null means directory-managed (spec: Directory-managed person). |
| `scimExternalId` | string(255) | yes | Provider's identifier for the person. Used for lookups by external identifier. |
| `directorySuspendedAt` | timestamp | yes | Set when Directory Sync suspends this person. Starts the 14-day handover window (FR-020). Cleared on reactivation. |
| `directoryManagedBy` (computed) | string | — | Read from the connection's `providerType`, used for the "Managed by <IdP>" label. Not a column. |

**Existing fields reused**
- `email`: the account email. Equals the primary work email (FR-007).
- `suspendedAt`, `suspendedById`: suspension. `suspendedById` is null for directory suspensions. The `UserSuspendedError` message uses the connection's provider name instead of an admin email.
- `flags` (JSON): stores `UserFlag.DirectoryManager` (research D13).

**Constraints and indexes**
- Partial unique index on `(teamId, scimExternalId)` where `scimExternalId` is not null. Guarantees one person per provider identifier per workspace.
- Index on `directoryConnectionId` (partial, where not null) for re-evaluation batches.
- Index on `(teamId, lower(email))` for case-insensitive account linking (FR-006). Created with `CREATE INDEX CONCURRENTLY` in a migration that runs outside a transaction, per the repository's migration rules.

**State transitions for a directory-managed person**

```text
(none) ──provision (create or link)──▶ active
active ──deactivate / unassign / DELETE──▶ suspended (directorySuspendedAt set)
suspended ──reactivate (active=true)──▶ active (directorySuspendedAt cleared), welcome link sent
active ──email change──▶ active (email updated), email-change message sent to new address
suspended ──14 days after directorySuspendedAt──▶ handover window closed (keys and authorizations stop working)
```

**Validation rules**
- A directory-managed person's `role` is set by the role calculator and cannot be changed in Settings → Members (FR-013).
- Email changes must not collide with another account in the workspace, compared case-insensitively. A collision returns a conflict and changes nothing (spec edge cases).

## Group (additions)

Existing table `groups`. Model `server/models/Group.ts`. New columns:

| Field | Type | Null | Notes |
|---|---|---|---|
| `directoryManaged` | boolean | no | Default `false`. When true, name and membership are read-only in Outline (FR-014). |

**Existing fields reused**
- `name`: the provider's display name, truncated to 255 characters. The full original name is kept in that request's sync log entry (spec Open question 3).
- `externalId`: the provider's group identifier. Unique per workspace through the existing scoping.

**Validation rules**
- Membership changes for a request are applied in one transaction, including up to 1,000 members (spec edge cases).

## DirectorySyncLog

Table `directory_sync_logs`. Model `server/models/DirectorySyncLog.ts`. Retention 30 days (FR-027).

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `connectionId` | UUID | yes | FK to `directory_connections`, `ON DELETE CASCADE`. Null for requests refused before a connection is identified. |
| `teamId` | UUID | no | FK to `teams`, the connected workspace. |
| `createdAt` | timestamp | no | Request time. |
| `method` | string(10) | no | HTTP method. |
| `path` | string(512) | no | Request path including the query string with any token parameter removed. |
| `resource` | string(32) | yes | `Users`, `Groups`, `ServiceProviderConfig`, and so on. |
| `status` | integer | no | HTTP response status. |
| `durationMs` | integer | no | Time from request start to response end. |
| `tokenPresented` | boolean | no | Records that a token was sent without its value (FR-028). |
| `requestHeaders` | JSON | no | Headers as received, with `authorization` replaced by `"[redacted token presented]"`. |
| `requestBody` | JSON | yes | Body as received. |
| `responseBody` | JSON | yes | Response body as sent. |
| `identifiers` | text[] | no | Lowercased email addresses and external identifiers found at any depth of the request body and path. Used for email and external identifier search. |
| `truncatedName` | text | yes | Full original group display name when it was truncated to 255 characters (spec Open question 3). |

**Constraints and indexes**
- Index `(teamId, createdAt DESC)` for list and retention queries.
- GIN index on `identifiers` for `@>` and `&&` search by email or external identifier.
- Free-text search over `requestBody` uses `requestBody::text ILIKE` within the `(teamId, createdAt)` range. Accepted cost, noted in research D5.

**Validation rules**
- `status` is recorded from the actual response, including refusals (401, 404, 409, 429, invalid-filter errors).
- Token values never appear in any column (FR-028). The redaction is applied by `directoryLogRecorder` before insert and is covered by tests that search the table for the token value.
- The welcome link is never written here. Outgoing emails are not logged by this table.

**Retention**
- Daily cron task `CleanupOldDirectorySyncLogsTask` deletes rows with `createdAt < now - 30 days` in batches of 1,000.

## Derived and computed values (not stored)

| Value | Derived from | Used by |
|---|---|---|
| Handover entries | Users with `directorySuspendedAt` in the last 14 days, and their API keys and OAuth authorizations | `DirectoryHandoverNotificationsTask` and the handover email (FR-020) |
| Company workspaces | Teams that share at least one `TeamDomain` name with the connected team | Profile, email and deactivation propagation (FR-021) |
| Role | Explicit role, highest mapped group role, then `defaultRole` | `directoryRoleCalculator` (FR-011) |
| "Managed by <IdP>" label | `DirectoryConnection.providerType` | Members control (FR-013) |

## Entities not added

- No separate table for welcome links. The welcome link is a signed JWT (research D6), so no row is created or cleaned up.
- No separate table for handover windows. The window is `directorySuspendedAt + 14 days` on the person (research D7).
- No separate table for directory managers. The permission is a user flag (research D13).
