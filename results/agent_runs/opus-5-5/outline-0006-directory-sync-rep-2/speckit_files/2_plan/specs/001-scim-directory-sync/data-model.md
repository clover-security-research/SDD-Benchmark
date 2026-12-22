# Data Model: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables live in PostgreSQL and are managed by Sequelize models in `server/models/` with migrations in `server/migrations/` (created with `yarn sequelize migration:create`). Index creation on existing large tables (`users`, `events`) uses `CREATE INDEX CONCURRENTLY` in its own migration, following existing migrations.

---

## 1. DirectoryConnection (new) — `directory_connections`

One per workspace. Spec entity "Directory connection".

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. |
| `teamId` | UUID → `teams.id` | no | `ON DELETE CASCADE`. Unique. |
| `enabled` | BOOLEAN | no | Default `false`. "Directory sync on" (FR-001, FR-044). |
| `provider` | ENUM `okta`, `entra`, `jumpcloud`, `onelogin`, `other` | no | Default `other`. Drives help text and the "Managed by <IdP>" label (FR-003). |
| `tokenHash` | STRING(64) | yes | SHA-256 hex of the current token. Unique partial index where not null. |
| `tokenLast4` | STRING(4) | yes | Display only. |
| `tokenCreatedAt` | DATE | yes | |
| `previousTokenHash` | STRING(64) | yes | Unique partial index where not null. |
| `previousTokenExpiresAt` | DATE | yes | `tokenCreatedAt` of rotation + 1 hour. |
| `defaultRole` | ENUM `admin`,`member`,`viewer`,`guest` (reuses `UserRole`) | no | Default `member` (FR-020). |
| `allowAdminAssignment` | BOOLEAN | no | Default `false`. "Directory may assign Admin" (FR-024). |
| `lastRequestAt` | DATE | yes | Updated at most once per 10 s per connection (debounced in Redis) to avoid row contention. |
| `issues` | JSONB | no | Default `[]`. Array of `{ type: "lastAdminProtected" \| "propagationFailed", userId?, message, occurredAt }`, latest 20 kept; shown on the overview (US4-7). Replaced, never mutated in place. |
| `createdById` | UUID → `users.id` | no | Admin who first turned it on. |
| `createdAt`, `updatedAt` | DATE | no | |

**Validation rules**

- `defaultRole = admin` only if `allowAdminAssignment = true` (model validator) and only settable by admins (policy).
- `enabled = false` ⇒ `tokenHash`, `previousTokenHash`, `previousTokenExpiresAt` are null (set together in the disable command).

**State transitions**

```text
(no row) --admin enables--> enabled, no token
enabled, no token --generate--> enabled, token(T1)
enabled, token(T1) --rotate--> enabled, token(T2), previous(T1, expires +1h)
enabled, token(T2), previous(T1) --rotate--> enabled, token(T3), previous(T2, +1h)   [T1 ends immediately]
enabled, * --admin disables--> disabled, no tokens   [welcome links invalid; accounts unchanged]
disabled --admin enables--> enabled, no token   [mappings and settings retained]
```

**Relationships**: has many `DirectoryRoleMapping`, `ExternalGroup` (directory groups), `DirectorySyncLog`; has many directory-managed `User`s via `users.directoryConnectionId`.

---

## 2. DirectoryRoleMapping (new) — `directory_role_mappings`

Spec entity "Role mapping".

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. |
| `directoryConnectionId` | UUID → `directory_connections.id` | no | `ON DELETE CASCADE`. |
| `externalGroupId` | UUID → `external_groups.id` | no | `ON DELETE CASCADE` — deleting the IdP group removes the mapping. Unique together with `directoryConnectionId`. |
| `role` | `UserRole` enum | no | `admin` only allowed if set by an admin (policy) and only effective if `allowAdminAssignment`. |
| `createdById` | UUID → `users.id` | no | |
| `createdAt`, `updatedAt` | DATE | no | |

Mappings reference groups the directory has already pushed (picked from a list in the UI), so they survive IdP group renames. Saving the mapping set is one replace operation (see contracts) inside one transaction; it schedules role re-evaluation after commit (FR-022).

---

## 3. User (changed) — `users`

Spec entities "Directory-managed person" and "Directory manager permission".

| New field | Type | Null | Notes |
|---|---|---|---|
| `directoryConnectionId` | UUID → `directory_connections.id` | yes | `ON DELETE SET NULL`. Non-null ⇒ directory-managed (the marker). |
| `directoryExternalId` | STRING(255) | yes | SCIM `externalId`. Unique partial index on `(teamId, directoryExternalId)` where not null (spec edge case "Duplicate external identifier"). |
| `directoryRole` | `UserRole` enum | yes | Last explicit role sent by the IdP (`null` = none), used by re-evaluation (FR-021). |
| `suspendedByDirectory` | BOOLEAN | no | Default `false`. True only when the current suspension was applied by the directory (FR-018). |
| `directoryWelcomeIssuedAt` | DATE | yes | Issue time of the newest welcome link; older links are invalid (FR-032). |
| `directoryManager` | BOOLEAN | no | Default `false`. "Manage directory sync" permission (FR-002). |
| `title` | STRING(255) | yes | Job title from the directory, shown on the profile (FR-014). |

**Validation & rules**

- `directoryManager = true` only for roles Admin or Member (granting to Viewer/Guest is refused; a later demotion to Viewer/Guest clears it in the same update).
- `userName` = primary `email` (FR-013) is enforced in the SCIM layer, not the model.
- "Directory-managed" for policies means `directoryConnectionId` is set **and** that connection is `enabled` (FR-019, FR-044).
- Existing `checkRoleChange` last-admin hook applies to all directory writes (FR-023).
- An admin `users.suspend` sets `suspendedByDirectory = false`; `users.activate` clears it.

**State transitions (suspension)**

```text
active --SCIM active=false / DELETE--> suspended(byDirectory=true, suspendedAt=t)
suspended(byDirectory=true) --SCIM active=false--> unchanged (suspendedAt stays t)
suspended(byDirectory=true) --SCIM active=true--> active  [welcome email sent]
suspended(byDirectory=false, by admin) --SCIM active=true--> unchanged; SCIM reports active=false
suspended(any) --admin users.activate--> active, byDirectory=false
```

---

## 4. ExternalGroup (changed) — `external_groups`

Spec entity "Directory group".

| Change | Notes |
|---|---|
| `authenticationProviderId` becomes nullable | Directory groups have no sign-in provider. |
| New `directoryConnectionId` UUID → `directory_connections.id`, nullable, `ON DELETE CASCADE` | Set for groups created by the directory. |
| Check constraint | Exactly one of `authenticationProviderId`, `directoryConnectionId` is non-null. |
| Unique index `(directoryConnectionId, externalId)` where `directoryConnectionId` not null | `externalId` here is the Outline-issued SCIM group id's IdP-side `externalId` if sent, otherwise the SCIM resource id. |
| New `displayName` usage | `name` stores the IdP display name truncated to 255; the linked `Group.name` carries the same truncated value (FR-025). |

Existing sign-in group sync (`groupsSyncer`, `SyncUserGroupsTask`) must filter on `authenticationProviderId` so it never touches directory groups, and vice versa (FR-027).

**SCIM group `id`**: the Outline `Group.id` (UUID). The `ExternalGroup` row is the link and stores the IdP `externalId`.

---

## 5. Group / GroupUser (behaviour change only)

- No new columns. A group is "directory-managed" when it has an `ExternalGroup` with `directoryConnectionId` of an **enabled** connection.
- Policy changes: `update`, member add/remove and `delete` are denied in Outline for directory-managed groups (FR-027); the existing deny-delete for externally synced groups remains.
- Deactivation never removes `GroupUser` rows (FR-028).

---

## 6. TeamLink (new) — `team_links`

Spec entity "Workspace link".

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. |
| `teamId` | UUID → `teams.id` | no | Requesting workspace. `ON DELETE CASCADE`. |
| `linkedTeamId` | UUID → `teams.id` | no | Target workspace. `ON DELETE CASCADE`. `teamId <> linkedTeamId`. |
| `requestedById` | UUID → `users.id` | no | Admin of `teamId`. |
| `acceptedById` | UUID → `users.id` | yes | Admin of `linkedTeamId`. |
| `acceptedAt` | DATE | yes | Non-null ⇒ link in effect. |
| `createdAt`, `updatedAt` | DATE | no | |

- Unique expression index on `(LEAST(teamId, linkedTeamId), GREATEST(teamId, linkedTeamId))`: one link per pair.
- Accept requires a shared `team_domains.name` at that time; propagation re-checks it per change (FR-035).
- Deleting by either side destroys the row (hard delete) and records a `teams.unlink` event in both workspaces.

**State transitions**: `requested (acceptedAt null)` → `accepted` → `(deleted)`; `requested` → `(deleted)` (declined or withdrawn).

---

## 7. DirectorySyncLog (new) — `directory_sync_logs`

Spec entity "Sync log entry".

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. |
| `directoryConnectionId` | UUID → `directory_connections.id` | no | `ON DELETE CASCADE`. |
| `teamId` | UUID → `teams.id` | no | `ON DELETE CASCADE`. |
| `method` | STRING(10) | no | |
| `path` | STRING(2048) | no | Path below `/scim/v2`. |
| `query` | STRING(4096) | yes | Raw query string. |
| `resourceType` | STRING(50) | yes | `Users`, `Groups`, `ServiceProviderConfig`, `ResourceTypes`, `Schemas`. |
| `status` | SMALLINT | no | |
| `durationMs` | INTEGER | no | |
| `requestHeaders` | JSONB | no | Redacted (FR-038). |
| `requestBody` | JSONB | yes | Redacted passwords; capped at 256 KB with `{"truncated":true}` marker. |
| `responseBody` | JSONB | yes | Capped at 256 KB. |
| `subjects` | TEXT[] | no | Lowercased emails, `userName`, `externalId`, ids and filter literals found in the request. GIN index. |
| `notes` | JSONB | no | Default `[]`, e.g. `{"type":"roleDowngraded","from":"admin","to":"member"}`, `{"type":"nameTruncated","fullLength":312}`. |
| `createdAt` | DATE | no | Index `(directoryConnectionId, createdAt DESC)`; index `(createdAt)` for cleanup. |

- No `updatedAt`; rows are immutable. Only authenticated requests are stored; rate-limited requests are not.
- Retention: deleted after 30 days by `CleanupDirectorySyncLogsTask` (FR-041).
- Overview counts (FR-006): errors in last 24 h = `status >= 400` count over the `(directoryConnectionId, createdAt)` index.

---

## 8. DirectoryCacheVersion (new) — `directory_cache_versions`

Supports FR-042 (see research R16).

| Field | Type | Null | Notes |
|---|---|---|---|
| `teamId` | UUID → `teams.id` | no | PK, `ON DELETE CASCADE`. |
| `version` | BIGINT | no | Incremented with `INSERT … ON CONFLICT (teamId) DO UPDATE SET version = directory_cache_versions.version + 1` inside the writing transaction. |

Bumped by: `User` hooks when SCIM-visible fields change; `Group` create/update/destroy; `GroupUser` create/destroy (and explicit calls in bulk paths that skip hooks); `ExternalGroup` create/destroy.

---

## 9. Welcome link (no table)

Spec entity "Welcome link". Stateless JWT signed with `users.jwtSecret`:

| Claim | Meaning |
|---|---|
| `id` | User id. |
| `type` | `"directory-welcome"`. |
| `connectionId` | Directory connection that sent it; must be enabled. |
| `email` | Account email at issue time; must equal current email. |
| `issuedAt` | Must equal `users.directoryWelcomeIssuedAt`. |
| `exp` | Issue time + 7 days. |

Valid only if the account is not suspended. Multi-use (FR-031, FR-032).

---

## 10. Event (changed) — `events`

- `authType` enum gains `directory` (migration `ALTER TYPE … ADD VALUE`).
- New event names: `directorySync.enable`, `directorySync.disable`, `directorySync.update`, `directorySync.rotateToken`, `directorySync.updateRoleMappings`, `users.updateDirectoryManager`, `teams.link`, `teams.acceptLink`, `teams.unlink`. Directory-originated changes reuse `users.create`, `users.update`, `users.suspend`, `users.activate`, `users.promote`, `users.demote`, `groups.create`, `groups.update`, `groups.delete`, `groups.add_user`, `groups.remove_user` with `actorId = null`, `authType = "directory"`, and `data.directoryConnectionId` (FR-043).

---

## 11. Shared types and client models

- `shared/types/auth.ts`: `AuthenticationType.Directory`.
- `shared/types/plans.ts`: `PlanFeature.DirectorySync`.
- `shared/types/directory.ts` (new): `DirectoryProvider` enum, `DirectorySyncIssueType`, `DirectorySyncLogFilter` interface — shared by server presenters and client.
- `app/models/DirectoryConnection.ts`, `app/models/DirectorySyncLog.ts`, `app/models/TeamLink.ts` with stores `app/stores/DirectoryConnectionsStore.ts`, `DirectorySyncLogsStore.ts`, `TeamLinksStore.ts`; `app/models/User.ts` gains `directoryManaged`, `directoryProvider`, `directoryManager`, `title`, `suspendedByDirectory`.

## Entity relationships

```text
Team 1──1 DirectoryConnection 1──* DirectoryRoleMapping *──1 ExternalGroup
  │                │  1──* ExternalGroup(directoryConnectionId) 1──1 Group 1──* GroupUser *──1 User
  │                │  1──* DirectorySyncLog
  │                └─ 1──* User(directoryConnectionId)
  ├─1──1 DirectoryCacheVersion
  └─*──* Team via TeamLink (mutual, accepted)
```
