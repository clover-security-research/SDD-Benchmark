# Data Model: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Column names follow the repository's camelCase Sequelize convention (`teamId`, `createdAt`). Types are PostgreSQL types. Models live in `server/models/` and extend `IdModel` or `ParanoidModel` as noted.

## Entities

### DirectoryConnection (`directory_connections`)

The link between one workspace and one IdP. One active connection per team (FR-040 turns it off, so a new one may be created later).

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | UUID | no | Primary key, `IdModel` |
| `teamId` | UUID | no | FK `teams.id`; partial unique index `WHERE revokedAt IS NULL` |
| `providerName` | varchar(255) | no | IdP name, for example "Okta"; used in "Managed by" and "Suspended by" labels |
| `tokenHash` | varchar(64) | no | SHA-256 hex of the current token; index for lookup (R2) |
| `previousTokenHash` | varchar(64) | yes | Hash of the token before the last rotation |
| `previousTokenExpiresAt` | timestamptz | yes | `rotatedAt + 1 hour`; the previous token is refused after this (FR-038) |
| `tokenPrefix` | varchar(16) | no | First characters of the token shown in the UI, to tell tokens apart |
| `defaultRole` | enum (`admin`, `member`, `viewer`, `guest`) | no | Default `member` (FR-017) |
| `createdById` | UUID | no | FK `users.id`, the admin who turned sync on |
| `lastRequestAt` | timestamptz | yes | Updated on each authenticated request (overview) |
| `revokedAt` | timestamptz | yes | Set when turned off (FR-040) or when the token is revoked; requests refused after |
| `createdAt`, `updatedAt` | timestamptz | no | Standard |

**Validation rules**

- `providerName`: 1–255 characters.
- `defaultRole`: one of the four `UserRole` values; a `Team.defaultUserRole` update is not used here.
- Turning on requires `isDirectorySyncAvailable(team)` (R9) and an admin actor.
- Turning off sets `revokedAt`, clears `tokenHash` and `previousTokenHash`, and leaves users and groups unchanged (FR-040).

**State transitions**

```text
(none) --turn on (admin)--> active --rotate token--> active (previous token valid 1 h)
active --turn off (admin)--> revoked --turn on again--> new connection row
```

### DirectoryRoleMapping (`directory_role_mappings`)

Associates one IdP group with an Outline role (spec "Role mapping rule"). One row per group per connection.

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | UUID | no | Primary key |
| `connectionId` | UUID | no | FK `directory_connections.id`, `ON DELETE CASCADE` |
| `groupName` | varchar(255) | no | IdP group display name, matched against SCIM group `displayName` |
| `role` | enum (`admin`, `member`, `viewer`, `guest`) | no | Mapped role |
| `createdAt`, `updatedAt` | timestamptz | no | Standard |

**Constraints**: unique `(connectionId, groupName)`.

**Validation rules**: `groupName` 1–255 characters, trimmed, compared case-sensitively as the IdP sends it. Resolution takes the highest role among matching rules (admin > member > viewer > guest, FR-015).

### DirectorySyncLog (`directory_sync_logs`)

One record per SCIM request and response, kept 30 days (FR-043, FR-046). The `Authorization` header is redacted before storage (R13).

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `id` | UUID | no | Primary key |
| `teamId` | UUID | no | FK `teams.id`, `ON DELETE CASCADE` |
| `connectionId` | UUID | yes | Null for requests refused before a connection is found |
| `method` | varchar(10) | no | HTTP method |
| `path` | varchar(1024) | no | Request path with query |
| `status` | smallint | no | Response status |
| `durationMs` | integer | no | Server time to respond |
| `resourceType` | enum (`User`, `Group`, `Discovery`, `Unknown`) | no | Used for the resource-type filter (FR-044) |
| `email` | varchar(255) | yes | Extracted from the request body, indexed for filtering |
| `externalId` | varchar(255) | yes | Extracted from the request body, indexed for filtering |
| `requestHeaders` | jsonb | no | As received, with `Authorization` redacted |
| `requestBody` | text | yes | As received, truncated to 64 KB with `truncated` flag in `meta` |
| `responseBody` | text | yes | As returned, truncated to 64 KB with flag |
| `meta` | jsonb | no | Default `{}`; `{ truncated: true }` for name truncation or body truncation |
| `createdAt` | timestamptz | no | Log time; drives 30-day retention |

**Indexes**: `(teamId, createdAt DESC)` for the list; `(teamId, status)`; `(teamId, email)`; `(teamId, externalId)`. Filtering "anywhere in the request" (FR-044) is served by the extracted `email` and `externalId` columns, plus a `requestBody ILIKE` fallback limited to the 30-day window.

### User (`users`), additions

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `directoryConnectionId` | UUID | yes | FK `directory_connections.id`, `ON DELETE SET NULL`. Non-null marks a directory-managed person (spec "Directory-managed person") |
| `directoryExternalId` | varchar(255) | yes | IdP's external identifier (SCIM `externalId`, or the IdP's stable id) |

**Existing fields reused**

- `suspendedAt`, `suspendedById`: suspension. `suspendedById` null with `directoryConnectionId` set means an IdP suspension, labeled "Suspended by <providerName>" (R5).
- `jwtSecret`: rotated on each directory suspension, which revokes sessions and welcome links (R4, R5).
- `flags` (`UserFlag.DirectoryManager`): the "Manage directory sync" grant (R11). Stored in the existing JSON, so no new column.
- `role`, `name`, `email`, `jobTitle`, `avatarUrl`, `language`.

**Validation rules**

- Email: one address; primary email becomes `email`; compared case-insensitively inside the team (R7).
- `directoryExternalId` unique within a connection where not null: partial unique index on `(directoryConnectionId, directoryExternalId)`.
- Directory-managed users: name, email and role are read-only in the member list and policies (FR-019, R10).

### Group (`groups`), additions

| Field | Type | Null | Notes |
|-------|------|------|-------|
| `directoryConnectionId` | UUID | yes | FK `directory_connections.id`, `ON DELETE SET NULL`. Non-null marks a directory group |
| `directoryExternalId` | varchar(255) | yes | IdP external identifier of the pushed group |

**Validation rules**: `name` 1–255 characters; longer names are truncated and the log records it (FR and edge case, R14). Directory groups refuse rename and membership edits in Outline (FR-021).

## Relationships

```text
Team 1 ── * DirectoryConnection (one active at a time)
DirectoryConnection 1 ── * DirectoryRoleMapping
DirectoryConnection 1 ── * User (directoryConnectionId)
DirectoryConnection 1 ── * Group (directoryConnectionId)
Team 1 ── * DirectorySyncLog
```

Company workspaces (spec entity) are not a table. They are computed from `TeamDomain` rows that share a domain name, after the exclusions in R8.

## Migrations

Generated with `yarn db:create-migration --name=<name>` (AGENTS.md). Order matters, because the foreign keys depend on earlier tables.

| # | Name | Contents | Notes |
|---|------|----------|-------|
| 1 | `create-directory-connections` | Table, partial unique index on `(teamId) WHERE revokedAt IS NULL`, index on `tokenHash`, index on `previousTokenHash` | Transactional |
| 2 | `create-directory-role-mappings` | Table, unique `(connectionId, groupName)` | Transactional |
| 3 | `create-directory-sync-logs` | Table and four indexes | Plain indexes are fine because the table is new and empty when they are built |
| 4 | `add-directory-columns-to-users-and-groups` | Nullable columns and FKs on `users` and `groups`; partial unique index `(directoryConnectionId, directoryExternalId) WHERE directoryExternalId IS NOT NULL` | Adding nullable columns is metadata-only |
| 5 | `add-users-team-lower-email-index` | `CREATE INDEX CONCURRENTLY users_team_lower_email ON users ("teamId", lower(email))` | **Must run outside a transaction** (`CONCURRENTLY`), in its own file (R7). Confirm `users` soft-delete behavior in tasks before adding a partial clause |

## Derived and cached values

- **Overview counts** (FR-041): count of directory-managed users and groups, last `lastRequestAt`, and errors in the last 24 hours (`directory_sync_logs` with `status >= 400` and `createdAt > now - 24h`). Cached in Redis with `Redis.ephemeralClient` for 60 seconds.
- **Company workspace list**: computed per request from `TeamDomain`, cached per team for 5 minutes in Redis, invalidated when a team's domains change.

## Data lifecycle

- Deactivation and deletion never delete users or content (FR-004).
- Sync-log rows older than 30 days are deleted by `CleanupOldDirectorySyncLogsTask` (daily).
- Handover: `OAuthAuthentication` rows of directory-suspended users are deleted after `suspendedAt + 14 days` by a daily cleanup task (R6). API keys are untouched.
- Turning sync off revokes the token and leaves users and groups in place, with `directoryConnectionId` cleared so they become editable (FR-040, User Story 4 scenario 6). Clearing is a single update in the same transaction as the revocation.
