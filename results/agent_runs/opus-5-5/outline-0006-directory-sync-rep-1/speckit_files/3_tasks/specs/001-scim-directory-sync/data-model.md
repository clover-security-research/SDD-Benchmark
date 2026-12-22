# Data Model: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are PostgreSQL, accessed through Sequelize models in `server/models/`. Migrations are created with `yarn sequelize migration:create`. Indexes on existing large tables (`users`, `groups`) are added with `CREATE INDEX CONCURRENTLY` in their own non-transactional migrations, following existing repository practice.

---

## 1. DirectoryConnection (new table `directory_connections`)

One per workspace. Model: `server/models/DirectoryConnection.ts` (extends `IdModel`, not `ParanoidModel`: the row is disabled rather than deleted, so soft deletes are not needed).

| Field | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | no | uuidv4 | PK. Also the `directoryConnectionId` in event data. |
| `teamId` | UUID FK → `teams.id` (CASCADE) | no | | **Unique** (one connection per workspace). |
| `enabled` | BOOLEAN | no | `false` | Admin-only toggle (FR-030, FR-033). |
| `idp` | ENUM `okta`, `entra`, `jumpcloud`, `onelogin`, `other` | no | `other` | Sets help text and the badge label "Managed by <IdP>" (FR-031). |
| `tokenHash` | STRING(64) | yes | | SHA-256 of the current token. Partial unique index where not null. |
| `tokenLast4` | STRING(4) | yes | | For display ("…abcd"). |
| `tokenCreatedAt` | DATE | yes | | |
| `previousTokenHash` | STRING(64) | yes | | Hash of the token replaced by the last **Generate token**. Partial unique index where not null. |
| `previousTokenExpiresAt` | DATE | yes | | `tokenCreatedAt + 1h` of the newer token (FR-032). |
| `defaultRole` | ENUM `UserRole` | no | `member` | FR-020. `admin` only when `manageAdmins`. |
| `roleMapping` | JSONB | no | `[]` | Array of `{ externalGroupId: string, displayName: string, role: UserRole }`. `externalGroupId` is the IdP group `externalId`. Replaced as a whole on update (AGENTS.md: never mutate JSON in place). |
| `manageAdmins` | BOOLEAN | no | `false` | "Allow the directory to manage admins" (FR-022). |
| `lastRequestAt` | DATE | yes | | Updated at most once per 10 s per connection (debounced in Redis) to avoid a hot row. Shown on Overview (FR-035). |
| `createdById` | UUID FK → `users.id` | no | | Admin who first enabled the connection. Also used as `groups.createdById` for directory groups. |
| `createdAt`, `updatedAt` | DATE | no | | |

**Validation rules**
- `roleMapping`: max 500 entries, unique `externalGroupId`, `role ∈ {admin, member, viewer, guest}`.
- `defaultRole === admin` or any `roleMapping[].role === admin` requires `manageAdmins === true` (enforced in `directoryConnections.update`, and only admins can set them).
- Setting `manageAdmins` to `false` is refused while Admin appears in `defaultRole` or `roleMapping`.
- `guest` requires `PlanFeature.Guests`. Otherwise it is resolved as `viewer` (research R12).

**State transitions**

```text
(none) --admin enables--> enabled, no token
enabled, no token --generate--> enabled, token
enabled, token --generate--> enabled, token + previous (expires 1h)
any token state --revoke now--> enabled, no token
enabled * --admin disables--> disabled, no token (all hashes nulled)
disabled --admin enables--> enabled, no token
```

**Associations**: `belongsTo Team`, `belongsTo User (createdBy)`, `hasMany DirectorySyncLog`, `hasMany ExternalGroup (directoryConnectionId)`, `hasMany User (directoryConnectionId)`.

**Presenter** (`server/presenters/directoryConnection.ts`): never includes hashes. Exposes `tokenLast4`, `tokenCreatedAt`, `hasPreviousToken`, `previousTokenExpiresAt`, `baseUrl` (`${env.URL}/scim/v2`), and the other fields. The plaintext token appears only in the `directoryConnections.generateToken` response.

---

## 2. User (existing table `users`, extended)

| New field | Type | Null | Default | Notes |
|---|---|---|---|---|
| `externalId` | STRING(255) | yes | | IdP `externalId`. Partial **unique** index `(teamId, externalId) WHERE externalId IS NOT NULL` → `409 uniqueness`. |
| `directoryConnectionId` | UUID FK → `directory_connections.id` (SET NULL) | yes | | Directory-managed marker (non-null = managed). Indexed. |
| `directoryRole` | ENUM `UserRole` | yes | | Explicit extension `role` last sent by the IdP (FR-020 step 1). Null = not sent. |
| `title` | STRING(255) | yes | | Job title (FR-012). Shown on profile. |
| `suspensionSource` | ENUM `user`, `directory` | yes | | Set with `suspendedAt`. Null with non-null `suspendedAt` (legacy rows) is treated as `user`. |
| `canManageDirectory` | BOOLEAN | no | `false` | Directory manager permission (research R11). Only admins can change it. |

**New index**: `CREATE INDEX CONCURRENTLY users_team_id_lower_email ON users ("teamId", lower(email))` (research R5, R8).

**Derived getters**
- `isDirectoryManaged`: `!!directoryConnectionId`.
- `isSuspendedByDirectory`: `!!suspendedAt && suspensionSource === "directory"`.

**Validation rules**
- `userName` and primary email must be equal (case-insensitive), else `400 invalidValue` (FR-011).
- Email unique per team case-insensitively, checked in the command under the per-email advisory lock, else `409 uniqueness`.
- `name`: `name.formatted`, else `givenName + " " + familyName` trimmed, else the email local part. Capped at `UserValidation.maxNameLength`.
- `title`: max 255 characters. Longer values are truncated.

**State transitions** (SCIM-relevant)

```text
not-managed --POST match / write to existing--> managed (externalId + directoryConnectionId set)
active --active:false | DELETE--> suspended(source=directory)   [jwtSecret rotated, users.suspend event]
suspended(source=directory) --active:true--> active             [welcome email]
suspended(source=user) --active:true--> unchanged (response active:false)
managed --connection disabled--> stays managed but editable (UI checks connection.enabled)
```

Admin protection guards every transition on a user whose `role === admin`, or whose resolved role would be admin, when `!connection.manageAdmins` (→ `403`). The last active admin can never be suspended or demoted (existing `User.checkRoleChange` → SCIM error).

**Presenter** (`presentUser`): adds `directoryManaged: boolean`, `directoryIdp: string | null` and `title`. `directoryManaged`/`directoryIdp` are included only when the viewer is an admin or directory manager. `canManageDirectory` is included for admins and for the user themself.

---

## 3. ExternalGroup (existing table `external_groups`, extended) = "Directory group link"

| Change | Type | Notes |
|---|---|---|
| `authenticationProviderId` | now **nullable** | SSO-synced groups keep it set. |
| `directoryConnectionId` (new) | UUID FK → `directory_connections.id` (CASCADE), nullable | Set for SCIM-pushed groups. |
| `displayName` (new) | TEXT, nullable | Full IdP display name (may exceed 255). Used for `displayName eq` lookups and in the role-mapping UI. |
| CHECK constraint | | `num_nonnulls("authenticationProviderId", "directoryConnectionId") = 1` |
| Unique index | | `(directoryConnectionId, externalId) WHERE directoryConnectionId IS NOT NULL` |
| Index | | `(directoryConnectionId, lower("displayName"))` |

`externalId` for a SCIM group is the IdP `externalId` if sent. Otherwise it is the IdP `displayName`, because Entra and Okta always send `displayName` but not always `externalId`. The SCIM resource `id` returned to the IdP is `external_groups.id`.

`groupsSyncer` (SSO group sync) must filter on `authenticationProviderId` and never touch rows with `directoryConnectionId`.

## 4. Group (existing table `groups`, extended)

| New field | Type | Notes |
|---|---|---|
| `directoryConnectionId` | UUID FK → `directory_connections.id` (SET NULL), nullable, indexed | Marks directory-created groups for cheap policy checks (FR-025). |

`name` = IdP display name truncated to `GroupValidation.maxNameLength` (255). `createdById` = `connection.createdById`. Memberships are ordinary `group_users` rows. Suspension never deletes them (FR-018).

---

## 5. DirectorySyncLog (new table `directory_sync_logs`)

Model: `server/models/DirectorySyncLog.ts` (`IdModel`, no `updatedAt`).

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID FK → `teams` (CASCADE) | no | |
| `directoryConnectionId` | UUID FK → `directory_connections` (CASCADE) | no | |
| `method` | STRING(10) | no | `GET`/`POST`/`PUT`/`PATCH`/`DELETE` |
| `path` | STRING(2048) | no | Path below `/scim/v2`, e.g. `/Users/…` |
| `query` | TEXT | yes | Raw query string |
| `resource` | STRING(32) | no | `Users`, `Groups`, `ServiceProviderConfig`, `ResourceTypes`, `Schemas`, `Unknown` |
| `status` | SMALLINT | no | HTTP status |
| `durationMs` | INTEGER | no | |
| `requestHeaders` | JSONB | no | Redacted (research R9) |
| `requestBody` | JSONB | yes | Redacted parsed body. Null when absent. |
| `requestBodyRaw` | TEXT | yes | Only when the body was not valid JSON (redacted text, max 1 MB) |
| `responseBody` | JSONB | yes | Redacted |
| `subjects` | TEXT[] | no | Lowercased emails, userNames, externalIds and ids found anywhere in the request. GIN index. |
| `createdAt` | DATE | no | Index `(directoryConnectionId, createdAt DESC)` for listing. Index `(createdAt)` for cleanup. |

**Validation / invariants**: no value under a credential-like key is ever stored (tested by SC-007 tests). Rows are immutable.

**Lifecycle**: deleted by `CleanupDirectorySyncLogsTask` (daily `CronTask`, partitioned like `CleanupWebhookDeliveriesTask`) when `createdAt < now - 30 days` (FR-040).

**Overview aggregates** (FR-035), computed on request:
- people provisioned = `count(users WHERE directoryConnectionId = :id AND deletedAt IS NULL)`
- groups = `count(external_groups WHERE directoryConnectionId = :id AND groupId IS NOT NULL)`
- last request = `connection.lastRequestAt`
- errors (24h) = `count(directory_sync_logs WHERE directoryConnectionId = :id AND status >= 400 AND createdAt > now - 24h)`

---

## 6. Welcome message (no table)

A stateless JWT (research R14): `{ type: "directory-welcome", id: userId, teamId, createdAt, expiresAt: +7d }` signed with `users.jwtSecret`. It is invalidated by expiry or by `jwtSecret` rotation on suspension. Validity requires `!user.isSuspended && user.teamId === host team`.

## 7. Events (existing table `events`)

| Event name | actorId | data |
|---|---|---|
| `users.create`, `users.update`, `users.suspend`, `users.activate`, `users.promote`/`users.demote` (existing) | null | `{ source: "scim", directoryConnectionId, ... }` |
| `groups.create`, `groups.update`, `groups.delete`, `groups.add_user`, `groups.remove_user` (existing) | null | `{ source: "scim", directoryConnectionId }` |
| `directory_connections.update` (new) | acting user | changed fields (no secrets) |
| `directory_connections.token_generated` (new) | acting user | `{ tokenLast4 }` |
| `directory_connections.tokens_revoked` (new) | acting user | `{}` |
| `users.update_directory_manager` (new) | acting admin | `{ enabled }` |

New event names are added to the `Event` type union in `server/types.ts`.

## Entity relationships

```text
Team 1─1 DirectoryConnection 1─* DirectorySyncLog
                 │
                 ├─* User (directoryConnectionId)      User *─* Group via GroupUser
                 ├─* ExternalGroup (directoryConnectionId) *─1 Group
                 └─* Group (directoryConnectionId)
```
