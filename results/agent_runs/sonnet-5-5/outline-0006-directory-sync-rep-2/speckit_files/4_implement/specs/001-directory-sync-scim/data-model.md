# Data Model: Directory Sync

All tables use UUID primary keys and `createdAt`/`updatedAt` like existing models. Migrations are created with `yarn sequelize migration:create`; indexes on large tables use `CREATE INDEX CONCURRENTLY` following existing migration conventions.

## DirectoryConnection (`directory_connections`) — new

One per workspace.

| Field | Type | Notes |
|---|---|---|
| id | UUID | PK |
| teamId | UUID FK teams | **unique**; cascade on team delete |
| createdById | UUID FK users | who created it |
| idp | enum string | `okta`, `entra`, `jumpcloud`, `onelogin`, `other` (shared `DirectoryIdp`) |
| enabled | boolean | default false |
| tokenHash | string | SHA-256 of current token; unique index; null until generated |
| tokenLast4 | string | display only |
| tokenCreatedAt | date | |
| previousTokenHash | string null | unique index |
| previousTokenExpiresAt | date null | exactly +1 h from rotation |
| defaultRole | `UserRole` | default `member`; `admin` only settable by admin |
| roleMapping | JSONB | array of `{ groupExternalId?: string, groupName?: string, role: UserRole }`, max 200 entries; replaced wholesale on update |
| lastRequestAt | date null | updated at most once per minute |

Validation: `defaultRole`/mapping role ∈ {admin, member, viewer, guest}; setting/keeping `admin` requires an admin actor (policy-level). Tokens never stored in plain text and never returned except in the `generateToken` response.

## User (`users`) — new columns

| Field | Type | Notes |
|---|---|---|
| externalId | string(255) null | IdP identifier; unique per team (`UNIQUE (teamId, externalId) WHERE externalId IS NOT NULL AND deletedAt IS NULL`) |
| directoryConnectionId | UUID null FK | non-null ⇒ directory-managed (`directoryManaged` presenter flag) |
| title | string(255) null | profile title (also shown on profile) |
| isDirectoryManager | boolean | default false; admin-granted permission |
| suspendedByDirectory | boolean | default false; true when suspension came from the IdP, drives "Suspended by <IdP>" and gating of `active: true` |

State transitions (directory-managed user):

```text
(none) --create--> active
active --active:false | DELETE | unassign--> suspended(by directory)
suspended(by directory) --active:true--> active   (+ welcome email)
suspended(by admin)     --active:true--> unchanged
existing account --create(email match)--> active, linked (no email if already active)
```

Rules: email unique per team (case-insensitive) — an email change onto another account → 409 `uniqueness`; `userName` must equal primary email; last active admin cannot be suspended or demoted (existing `User.checkRoleChange` guard).

## Group (`groups`) — new columns

| Field | Type | Notes |
|---|---|---|
| externalId | string(255) null | IdP group id; `UNIQUE (teamId, externalId)` partial |
| directoryConnectionId | UUID null FK | non-null ⇒ directory-created: name and membership read-only in the app |

Name truncated to 255 chars at write. Membership changes are applied atomically (≤ 1,000 members per request).

## DirectorySyncLog (`directory_sync_logs`) — new

| Field | Type | Notes |
|---|---|---|
| id | UUID | PK |
| teamId | UUID | indexed `(teamId, createdAt DESC)` |
| directoryConnectionId | UUID | |
| method | string | |
| path | string | e.g. `/scim/v2/Users/<id>` |
| resource | string | `Users`, `Groups`, `ServiceProviderConfig`, … for filtering |
| query | text | redacted |
| status | smallint | indexed with team for status-class filter |
| durationMs | integer | |
| requestHeaders | JSONB | `authorization`/`cookie` replaced by `[REDACTED]` |
| requestBody | text | redacted, ≤ 64 KB |
| requestBodyTruncated | boolean | |
| responseBody | text | redacted, ≤ 64 KB |
| responseBodyTruncated | boolean | |
| searchTerms | text[] | lower-cased emails/userNames/externalIds found in path, query, body; GIN index |
| createdAt | date | retention 30 days (daily cleanup task) |

Immutable after insert. No `updatedAt`.

## Role mapping (embedded value)

`RoleMappingEntry { groupExternalId?: string; groupName?: string; role: UserRole }`. Resolution order: explicit `role` (Outline extension schema) → highest-privilege mapped role across the user's directory groups (`admin > member > viewer > guest`) → `defaultRole`.

## Welcome link (not persisted)

JWT `type: "directory-welcome"`, claims `{ id, email, iat, exp(+7d) }`, signed with the user's `jwtSecret`. Invalid when: expired, user suspended, email differs, `jwtSecret` rotated (suspension), or an SSO authentication of the user was created/updated after `iat`.

## Events (new/extended names)

`directoryConnections.create|update|token_generate|mapping_update` (actor = user); existing `users.*` and `groups.*` events emitted by directory commands with `actorId = null` and `data.source = "directory-sync"`.

## Relationships

```text
Team 1─1 DirectoryConnection 1─* User (directoryConnectionId)
                              1─* Group (directoryConnectionId)
                              1─* DirectorySyncLog
Group *─* User via GroupUser (unchanged)
```

## Cache keys (Redis, ephemeral)

- `scim:ver:{teamId}` — integer version bumped on User/Group/GroupUser changes
- `scim:list:{teamId}:{version}:{queryHash}` — cached list/lookup response, TTL 60 s
- Rate limit key derived via `RateLimiter.identifierForCredential(token)`
