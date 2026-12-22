# Data Model: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables use UUID primary keys and `createdAt`/`updatedAt` timestamps, as in the existing Sequelize models in `server/models/`. Migrations are added under `server/migrations/` with the `YYYYMMDDHHMMSS-kebab-name.js` convention. New models are registered in `server/models/index.ts`.

---

## 1. DirectoryConnection (new) — table `directory_connections`

One per workspace. Model file: `server/models/DirectoryConnection.ts`.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID FK → `teams` | no | **unique**. ON DELETE CASCADE. |
| `provider` | ENUM `okta`, `entra`, `jumpcloud`, `onelogin`, `other` | no | Sets the "Managed by" label and setup help. |
| `enabled` | BOOLEAN | no | Default `false`. Turning it off clears both token hashes in the same update (FR-005). |
| `tokenHash` | STRING(64) | yes | SHA-256 hex of the current token. **Unique** partial index where not null. |
| `tokenLast4` | STRING(4) | yes | Shown as `ol_scim_…abcd` so admins can recognize the token. |
| `tokenCreatedAt` | DATE | yes | |
| `tokenCreatedById` | UUID FK → `users` | yes | ON DELETE SET NULL. Recorded for audit only. The token never depends on this person (User Story 5, scenario 4). |
| `previousTokenHash` | STRING(64) | yes | **Unique** partial index where not null. |
| `previousTokenExpiresAt` | DATE | yes | `rotation time + 1 hour` (FR-004). |
| `defaultRole` | ENUM `UserRole` | no | Default `member` (FR-022). |
| `allowAdminRole` | BOOLEAN | no | Default `false`. Only admins may change it (FR-024). |
| `lastRequestAt` | DATE | yes | Updated at most once every 10 s per connection, throttled in Redis, so it does not add a write to every request. |
| `createdById` | UUID FK → `users` | yes | ON DELETE SET NULL. |

**Associations**: `belongsTo Team`, `hasMany DirectoryRoleMapping`, `hasMany DirectorySyncLog`, `hasMany ExternalGroup`.

**Methods** (sketch):
- `static findByToken(token)`: matches on `tokenHash`, or on `previousTokenHash` while `previousTokenExpiresAt > now`.
- `static findByTokenForLogging(token)`: matches on either hash, ignoring expiry and `enabled`.
- `rotateToken(ctx)`: returns the plaintext once. Moves the current hash to `previous*` with `expiresAt = now + 1h`.
- `disable(ctx)`: sets `enabled = false` and nulls all token fields.
- `get displayName()`: "Okta", "Microsoft Entra ID", "JumpCloud", "OneLogin", or "your identity provider".

**State transitions**:

```text
(no row) ──enable──▶ enabled, no token ──rotateToken──▶ enabled, token T1
enabled, T1 ──rotateToken──▶ enabled, T2 (+T1 valid until +1h)
enabled, * ──disable──▶ disabled, no tokens   (accounts untouched; badges disappear)
disabled ──enable──▶ enabled, no token        (settings and mappings kept)
```

**Validation**:
- `defaultRole = admin` requires `allowAdminRole = true`.
- `provider` must be one of the enum values.

---

## 2. DirectoryRoleMapping (new) — table `directory_role_mappings`

Model file: `server/models/DirectoryRoleMapping.ts`.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `directoryConnectionId` | UUID FK | no | ON DELETE CASCADE |
| `teamId` | UUID FK | no | Denormalized for scoping. |
| `groupId` | UUID FK → `groups` | no | Must be a group in `teamId`. Groups are paranoid (soft-deleted), so a row whose group has `deletedAt` set is ignored during evaluation and shown as "Group no longer exists". |
| `role` | ENUM `UserRole` | no | `admin` requires `connection.allowAdminRole`. |
| `createdById` | UUID FK → `users` | yes | |

**Indexes**: unique `(directoryConnectionId, groupId)`.

**Rules**:
- Saving mappings replaces the whole set in one transaction.
- Saving schedules `DirectoryRoleEvaluationTask` afterCommit (FR-023).
- Mappings may reference any team group. Directory-pushed groups are the expected case.

---

## 3. User (extended) — table `users`

| New field | Type | Null | Notes |
|---|---|---|---|
| `externalId` | STRING(255) | yes | SCIM `externalId`. Partial **unique** index `(teamId, externalId) WHERE externalId IS NOT NULL AND deletedAt IS NULL`. |
| `title` | STRING(255) | yes | Shown on the profile (FR-016). Presented to all team members. |
| `directoryConnectionId` | UUID FK → `directory_connections` | yes | Directory-managed marker. ON DELETE SET NULL. |
| `suspendedByDirectoryConnectionId` | UUID FK → `directory_connections` | yes | Set together with `suspendedAt` when the directory suspends. Cleared on any activation. |
| `isDirectoryManager` | BOOLEAN | no | Default `false`. The "Allow managing directory sync" permission (FR-002). |

**New index**: `(teamId, lower(email))`, non-unique, for SCIM matching (research R7).

**Computed**:
- `isDirectoryManaged`: `directoryConnectionId != null && directoryConnection.enabled`.
- `managedByLabel`: `directoryConnection.displayName` when managed.

**Rules**:
- **Email**: lowercased on SCIM writes. Unique within the team (case-insensitive), enforced under an advisory lock. A conflict gives SCIM 409 `uniqueness`.
- **`userName`**: must equal the primary email, case-insensitively (FR-015). Otherwise SCIM 400 `invalidValue`.
- **Admin guard and last admin** (FR-024/FR-025): see research R16. Last-admin protection is the existing `User.checkRoleChange`.
- **Read-only fields**: `name`, `email` and `role` are read-only in the app while `isDirectoryManaged` is true (FR-021). Admin suspend and activate stay allowed.
- **Granting the permission**: `isDirectoryManager` can be granted only by an admin, only to a non-guest, non-suspended person, and never to oneself. Revoking is always allowed for admins.

**Presentation** (`server/presenters/user.ts`):
- Adds `title` for everyone.
- Adds `managedBy` (string or null) and `isDirectoryManager` only when the viewer is an admin or a directory manager.
- `externalId` is never presented through the RPC API, only through SCIM.
- Adds `suspendedBy` as `{ type: "user" | "directory", name, at }` for admin and directory-manager viewers ("Suspended by Okta").

**Suspension state** (directory perspective):

```text
active ──SCIM active:false / DELETE──▶ suspended (suspendedByDirectoryConnectionId set, jwtSecret rotated)
suspended ──SCIM active:true──▶ active (suspension fields cleared, welcome email sent)
active ──admin suspend──▶ suspended (suspendedById = admin)  ──SCIM active:true──▶ active
```

---

## 4. ExternalGroup (extended) — table `external_groups`

| Change | Notes |
|---|---|
| `authenticationProviderId` | Becomes **nullable**. |
| `directoryConnectionId` | New UUID FK, nullable, ON DELETE CASCADE. |
| CHECK | `num_nonnulls("authenticationProviderId", "directoryConnectionId") = 1` |
| Index | Partial **unique** `(directoryConnectionId, externalId) WHERE directoryConnectionId IS NOT NULL`. The existing unique `(authenticationProviderId, externalId)` stays. |

`externalId` holds the SCIM group `externalId`, or the Outline `Group.id` when the IdP sends none. `name` holds the display name truncated to 255.

**Rules**:
- The SCIM group `id` is `Group.id`. `Group.name` is the truncated display name.
- `Group.externalId` mirrors `ExternalGroup.externalId`, so `isUniqueNameInTeam` does not clash with manual groups.
- While the connection is enabled, the Outline group cannot be renamed, deleted or have members edited in the app (FR-027).
- SCIM DELETE soft-deletes the `Group` through `destroyWithCtx`, destroys its `GroupUser` rows and `ExternalGroup`, and leaves content and other links untouched (FR-028).
- Membership updates are atomic, for up to 1,000 members per request. Guests are skipped (research R8).
- Existing auth-provider group sync code (`groupsSyncer`, `SyncUserGroupsTask`) must filter on `authenticationProviderId IS NOT NULL` so it never touches directory groups.

---

## 5. TeamLink (new) — table `team_links`

Model file: `server/models/TeamLink.ts`.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID FK → `teams` | no | Lower UUID of the pair. ON DELETE CASCADE. |
| `linkedTeamId` | UUID FK → `teams` | no | Higher UUID of the pair. ON DELETE CASCADE. |
| `requestedByTeamId` | UUID | no | Which side initiated. |
| `requestedById` | UUID FK → `users` | yes | Admin of the requesting team. |
| `confirmedById` | UUID FK → `users` | yes | Admin of the other team. |
| `confirmedAt` | DATE | yes | Null means pending. Propagation requires a non-null value. |

**Indexes**: unique `(teamId, linkedTeamId)`; CHECK `teamId < linkedTeamId`.

**State transitions**:

```text
(none) ──A admin: create──▶ pending (requestedByTeamId = A)
pending ──B admin: confirm──▶ confirmed
pending | confirmed ──A or B admin: delete──▶ (row deleted)
```

**Rules**:
- Only admins act, never directory managers (FR-033).
- A team cannot link to itself.
- Confirming requires the actor to be an admin of the team that did **not** request the link.
- Propagation targets are teams with a confirmed link whose `allowedDomains` include the person's email domain (FR-034).

---

## 6. DirectorySyncLog (new) — table `directory_sync_logs`

Model file: `server/models/DirectorySyncLog.ts`. `updatedAt: false`.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID FK | no | ON DELETE CASCADE |
| `directoryConnectionId` | UUID FK | no | ON DELETE CASCADE |
| `createdAt` | DATE | no | Request start time. |
| `method` | STRING(10) | no | |
| `path` | TEXT | no | Path after `/scim/v2`. |
| `query` | TEXT | yes | Raw query string, redacted. |
| `resource` | ENUM `users`, `groups`, `discovery`, `other` | no | Derived from the path. |
| `status` | SMALLINT | no | HTTP status. |
| `durationMs` | INTEGER | no | |
| `requestHeaders` | JSONB | no | Redacted (FR-037). |
| `requestBody` | JSONB | yes | Redacted. Stored as received otherwise, including untruncated group names. |
| `responseBody` | JSONB | yes | Exact response, with password redaction applied defensively. |
| `searchTerms` | TEXT[] | no | Lowercased emails, `userName`, `externalId` and id values extracted from the path, query and request body. |

**Indexes**:
- `(teamId, createdAt DESC)`, for listing.
- `(teamId, status, createdAt DESC)`.
- GIN on `searchTerms`.
- `(createdAt)`, for retention.

**Rules**:
- Written asynchronously after the response (research R15).
- Deleted after 30 days by `CleanupDirectorySyncLogsTask` (FR-039).
- Filters: status class (`2xx`, `4xx`, `5xx`), method, resource, term (exact match in `searchTerms`), and a date range. Results are paginated, newest first.
- Download: the same filter, capped at 10,000 entries per file, in the same shape as the list presenter.

---

## 7. Event (changed usage) — table `events`

- No schema change.
- `actorId` may be `null` for directory-made changes. `BaseEvent.actorId` in `server/types.ts` becomes `string | null`.
- `authType = "scim"` for directory-made changes. `data.directory = { connectionId, provider, sourceTeamId? }`.
- New event names, all with a human `actorId`, except `directorySync.roleSkipped`, which has `actorId: null`:
  - `directorySync.enable`, `directorySync.disable`, `directorySync.update`, `directorySync.rotateToken`, `directorySync.mappingsUpdate`, `directorySync.roleSkipped`
  - `users.grantDirectoryManager`, `users.revokeDirectoryManager`
  - `teamLinks.create`, `teamLinks.confirm`, `teamLinks.delete`

---

## 8. Welcome sign-in link (no table)

A stateless JWT of type `directory-welcome`, signed with `user.jwtSecret`:

| Claim | Meaning |
|---|---|
| `id` | User id |
| `email` | Lowercased email when issued |
| `type` | `"directory-welcome"` |
| `createdAt` | Issue time |
| `exp` | `createdAt + 7 days` |

It is valid only while every one of these holds (FR-031):
- The signature verifies against the current `jwtSecret`. Rotation happens on directory suspension and on sign-out of all sessions.
- `exp` has not passed.
- The user is not suspended.
- `email` matches the user's current email.
- The user has never completed a regular sign-in: `lastSignedInAt IS NULL`, no `UserAuthentication` and no passkeys.

The link can be reused.

---

## 9. Shared types and constants

- `shared/types/auth.ts`: `AuthenticationType.SCIM = "scim"`.
- `shared/types/plans.ts`: `PlanFeature.DirectorySync`; `shared/utils/PlanHelper.ts` adds it to Business and Enterprise.
- `shared/types/directorySync.ts` (new): `DirectoryProvider` enum and the `DirectorySyncLogResource` enum, shared by client and server.
- `server/models/Team.ts`: `TeamFlag.DirectorySyncPreview`.
- `server/env.ts`: `DIRECTORY_SYNC_ENABLED` (public, default `true`) and `DIRECTORY_SYNC_GA` (default `false`).
- Redis keys (ephemeral client):
  - `scim:ver:{teamId}:{resource}`
  - `scim:list:{teamId}:{resource}:{ver}:{hash}` (30 s TTL)
  - `scim:lastRequest:{connectionId}` (10 s TTL throttle)

---

## Entity relationship summary

```text
Team 1──1 DirectoryConnection 1──* DirectoryRoleMapping *──1 Group
Team 1──* User *──0..1 DirectoryConnection        (managed marker)
DirectoryConnection 1──* ExternalGroup 1──0..1 Group 1──* GroupUser *──1 User
DirectoryConnection 1──* DirectorySyncLog
Team *──* Team  via TeamLink (confirmed, mutual)
```
