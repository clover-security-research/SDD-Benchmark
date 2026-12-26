# Data Model: Directory Sync (SCIM 2.0 provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL, accessed through Sequelize models in `server/models/`. Migrations are generated with `yarn sequelize migration:create`. Indexes on existing large tables (`users`, `groups`) are created concurrently.

## New entities

### DirectoryConnection (`directory_connections`)

One per workspace. Holds configuration. The on/off state is the team preference, see "Changed entities".

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `teamId` | UUID, FK `teams`, cascade delete | Unique: one connection per team. |
| `idp` | string | One of `okta`, `entra`, `jumpcloud`, `onelogin`, `other`. Drives help text and the "Managed by" label. |
| `tokenHash` | string, nullable, unique | SHA-256 of the current token. Null when no token or sync is off. |
| `tokenLast4` | string, nullable | For display only. |
| `tokenCreatedAt` | date, nullable | |
| `tokenCreatedById` | UUID, FK `users`, nullable | |
| `previousTokenHash` | string, nullable, unique | |
| `previousTokenExpiresAt` | date, nullable | Rotation time plus one hour. |
| `defaultRole` | enum `UserRole` | Default `member`. Never `admin` (model validator). |
| `allowAdminRole` | boolean | Default false. Admin-only. |
| `lastRequestAt` | date, nullable | Updated at most once a minute, excluded from changesets. |
| `lastRoleSyncAt` | date, nullable | |
| `roleSyncIssues` | JSONB, nullable | Replaced on each run, at most 50 items `{ userId, flag, at }`. |
| `createdById` | UUID, FK `users` | |
| `createdAt`, `updatedAt` | date | |

Rules:

- Token hashes are excluded from changesets and from every presenter.
- Lookup for authentication: `tokenHash = :h OR (previousTokenHash = :h AND previousTokenExpiresAt > now())`.
- Array and JSON attributes are replaced, never mutated in place.

Token state transitions:

```text
none ──generate──▶ current
current ──rotate──▶ current' + previous (expires in 1 hour)
current + previous ──revoke previous / expiry──▶ current
current + previous ──rotate──▶ current'' + previous = current' (older previous discarded)
any ──disable sync──▶ none
```

### DirectoryRoleMapping (`directory_role_mappings`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `teamId` | UUID, FK `teams`, cascade delete | |
| `directoryConnectionId` | UUID, FK, cascade delete | |
| `groupId` | UUID, FK `groups`, cascade delete | Must be a directory-owned group of the same connection. Unique: one rule per group. |
| `role` | enum `UserRole` | `admin` rules can be created, changed or removed by admins only. |
| `createdById` | UUID, FK `users` | |
| `createdAt`, `updatedAt` | date | |

### DirectoryGroupMember (`directory_group_members`)

What the IdP last pushed. Source for SCIM `members` and for role mapping (research R13).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `groupId` | UUID, FK `groups`, cascade delete | |
| `userId` | UUID, FK `users`, cascade delete | Must belong to the group's team. |
| `createdAt` | date | |

Indexes: unique `(groupId, userId)`, and `(userId)`.

Invariant: for every row whose user is not a Guest there is a `group_users` row for the same pair, and for every Guest there is none. Both are written in the same transaction.

### DirectorySyncLog (`directory_sync_logs`)

One authenticated provisioning request and its answer, after redaction. No `updatedAt`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `teamId` | UUID, FK `teams`, cascade delete | |
| `directoryConnectionId` | UUID, FK, cascade delete | |
| `method` | string | |
| `path` | string | |
| `query` | JSONB, nullable | Redacted. |
| `resourceType` | string, nullable | `User`, `Group`, `Discovery`. |
| `status` | integer | |
| `durationMs` | integer | |
| `requestHeaders` | JSONB | Redacted. |
| `requestBody` | JSONB, nullable | Redacted, at most 1 MB by the request limit. |
| `responseBody` | JSONB, nullable | Redacted. Replaced by a truncation marker over 256 KB. |
| `flags` | string[] | For example `admin_not_allowed`, `guest_not_allowed`, `last_admin_protected`, `admin_email_protected`. |
| `subjects` | text[] | Lowercased emails and identifiers found in the request, at most 2,000. |
| `createdAt` | date | |

Indexes: `(teamId, createdAt DESC)`, `(teamId, status)`, GIN on `subjects`, and `(createdAt)` for clean-up.

Rules: rows are written only after redaction, only for authenticated requests, and are deleted after 30 days.

## Changed entities

### User (`users`)

| New field | Type | Notes |
|-----------|------|-------|
| `externalId` | string(255), nullable | The IdP's identifier. Kept when sync is turned off. |
| `directoryConnectionId` | UUID, FK, nullable, set null on delete | Set when linked. |
| `directoryManagedAt` | date, nullable | When the account was linked. |
| `directoryRole` | enum `UserRole`, nullable | Explicit role last sent by the IdP. |
| `title` | string(255), nullable | Job title. |
| `suspensionSource` | string, nullable | `admin` or `directory`. Null when not suspended. Legacy suspended rows with null are treated as `admin`. |
| `isDirectoryManager` | boolean, default false | Cleared on suspension and on demotion below Member. |

Indexes: partial unique `("teamId", "externalId") WHERE "externalId" IS NOT NULL AND "deletedAt" IS NULL`, and `("directoryConnectionId")` partial where not null.

Derived, exposed by the presenter to admins and directory managers only:

- `isDirectoryManaged` = linked and the team's Directory sync preference is on.
- `suspendedByDirectory` = `suspensionSource === "directory"`.

Suspension states:

```text
active ──directory deactivation──▶ suspended(directory)   sessions, API keys, OAuth grants removed
active ──admin suspends──────────▶ suspended(admin)
suspended(directory) ──IdP active:true──▶ active           welcome email, no credential restored
suspended(admin) ──IdP active:true──▶ suspended(admin)     answer shows active:false
suspended(admin) ──directory deactivation──▶ suspended(admin)
suspended(admin) ──admin activates──▶ active
suspended(directory) ──admin activates──▶ refused while sync is on, allowed when off
```

The existing `users.suspend` and `users.activate` routes set and clear `suspensionSource`.

Validation from the requirements:

- Email unique in the workspace ignoring case, and within allowed domains when set (FR-012, FR-019).
- `userName` equals the primary email (FR-012).
- The last active admin cannot be suspended or demoted (existing hook, FR-018).
- While `allowAdminRole` is off, the directory cannot set role Admin and cannot change an Admin's email (FR-021, research R10).

### Group (`groups`)

| New field | Type | Notes |
|-----------|------|-------|
| `directoryConnectionId` | UUID, FK, nullable, set null on delete | Set for directory-owned groups. |

The existing `externalId` column stores the IdP's `externalId` for directory-owned groups when one is sent.

Indexes: partial unique `("directoryConnectionId", "externalId")` where both are not null and the row is not deleted, and `("directoryConnectionId")` partial.

The `isUniqueNameInTeam` validator becomes: unique `lower(name)` within the same `directoryConnectionId` for directory-owned groups, and for other groups the existing rule restricted to rows with no `directoryConnectionId`.

Derived: `isDirectoryManaged` = `directoryConnectionId` set and the team preference is on. While true, name, description and members are read-only in Outline.

### Team (`teams`)

- `TeamPreference.DirectorySync` (boolean, default false) in `shared/types/team.ts`. Written only by `directorySync.enable` and `directorySync.disable`.
- `TeamFlag.DirectorySync` for the staged cloud rollout.
- `PlanFeature.DirectorySync` in `shared/types/plans.ts`.

### Event (`events`)

No schema change. New `authType` value `scim`, a null `actorId` for directory changes, and `data.directoryConnectionId`. New event names are listed in research R17.

## Relationships

```text
Team 1 ── 0..1 DirectoryConnection
DirectoryConnection 1 ── * DirectoryRoleMapping * ── 1 Group (directory-owned)
DirectoryConnection 1 ── * DirectorySyncLog
DirectoryConnection 1 ── * Group (directory-owned) 1 ── * DirectoryGroupMember * ── 1 User
DirectoryConnection 1 ── * User (linked)
Group 1 ── * GroupUser (projection of DirectoryGroupMember for non-guests)
```

## Removal and retention

- Deleting a team removes its connection, mappings, group members and log rows through cascades. `teamPermanentDeleter` is checked for tables it deletes explicitly.
- Log rows: 30 days.
- Nothing is ever deleted from `users` or from content tables by a provisioning request (FR-005).
