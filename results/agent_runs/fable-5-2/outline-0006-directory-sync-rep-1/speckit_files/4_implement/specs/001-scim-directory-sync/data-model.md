# Data Model: Directory Sync (SCIM 2.0 provisioning)

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-25

All tables are PostgreSQL, accessed through Sequelize models in `server/models/`. Migrations are generated with `yarn sequelize migration:create`. Indexes on existing tables are created concurrently. Decision references (R1 to R20) point at [research.md](./research.md).

## New tables

### `directory_connections` — model `DirectoryConnection`

One per workspace. Created the first time an admin turns Directory Sync on, kept when it is turned off.

| Column | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `teamId` | uuid, FK `teams`, unique, cascade | The token alone resolves to this workspace. |
| `enabled` | boolean, default false | Only admins change it (FR-012). |
| `provider` | string | `okta` \| `entra` \| `jumpcloud` \| `onelogin` \| `other` (FR-013). |
| `tokenHash` | string, unique, nullable | SHA-256 hex of the current token (R3). |
| `tokenLast4` | string, nullable | Display only. |
| `tokenCreatedById` | uuid, FK `users`, nullable, set null | FR-050. |
| `tokenCreatedAt` | timestamp, nullable | |
| `tokenOwnerAlertSentAt` | timestamp, nullable | Reset on rotation (R16). |
| `previousTokenHash` | string, unique, nullable | |
| `previousTokenExpiresAt` | timestamp, nullable | Rotation time plus one hour. |
| `defaultRole` | string, default `member` | `member` \| `viewer` \| `guest` only (FR-025). |
| `lastRequestAt` | timestamp, nullable | Updated at most once a minute. |
| `createdAt`, `updatedAt` | timestamp | |

Rules:

- Hash columns are excluded from changesets (`@SkipChangeset`) and from every presenter.
- Turning off: `enabled = false`, all four token columns null, `users.directoryConnectionId` and `groups.directoryConnectionId` cleared for every row that points at this connection, all `directory_welcome_links` for the workspace deleted. `scimExternalId`, `directory_groups`, mappings and links are kept.
- Turning on again requires a new token.
- `defaultRole = guest` requires the workspace's existing Guests entitlement.

### `directory_role_mappings` — model `DirectoryRoleMapping`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `directoryConnectionId` | uuid, FK, cascade | |
| `directoryGroupId` | uuid, FK `directory_groups`, unique, cascade | One role per pushed group. |
| `role` | string | `admin` \| `member` \| `viewer` \| `guest`. `admin` only while the workspace preference is on (FR-024). |
| `createdById` | uuid, FK `users`, set null | |
| `createdAt`, `updatedAt` | timestamp | |

### `directory_groups` — model `DirectoryGroup`

The IdP's group and the Outline group it produced (R10).

| Column | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `directoryConnectionId` | uuid, FK, cascade | |
| `teamId` | uuid, FK `teams`, cascade | |
| `groupId` | uuid, FK `groups`, unique, cascade | The SCIM `id` of the group. |
| `externalId` | string(255), nullable | The IdP's identifier. Unique per connection when present. |
| `displayName` | string(255) | Longer names are refused, never shortened. |
| `createdAt`, `updatedAt` | timestamp | |

Indexes: unique `(directoryConnectionId, externalId)` where `externalId IS NOT NULL`; unique `(directoryConnectionId, lower(displayName))`.

### `directory_group_members` — model `DirectoryGroupMember`

Membership exactly as the directory last pushed it. Source for role mapping and for materializing `group_users`.

| Column | Type | Notes |
|---|---|---|
| `directoryGroupId` | uuid, FK, cascade | PK part |
| `userId` | uuid, FK `users`, cascade | PK part. Must be in the connected workspace. |
| `createdAt` | timestamp | |

Index: `(userId)`.

Rule: a `group_users` row exists for `(group, user)` if and only if a `directory_group_members` row exists and the person's role is not Guest. Deactivation does not remove rows.

### `directory_workspace_links` — model `DirectoryWorkspaceLink`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `directoryConnectionId` | uuid, FK, cascade | The connected workspace's connection. |
| `teamId` | uuid, FK `teams`, cascade | The connected workspace. |
| `linkedTeamId` | uuid, FK `teams`, cascade | The other workspace. Never equal to `teamId`. |
| `requestedById` | uuid, FK `users`, set null | Admin of the connected workspace. |
| `approvedById` | uuid, FK `users`, set null, nullable | Admin of the other workspace. |
| `approvedAt` | timestamp, nullable | Null means pending. |
| `expiresAt` | timestamp, nullable | Pending requests only, 7 days. |
| `createdAt`, `updatedAt` | timestamp | |

Indexes: unique `(directoryConnectionId, linkedTeamId)`; `(linkedTeamId)`.

State transitions: `pending` → `approved` (admin of `linkedTeamId`) → removed (admin of either side). `pending` → removed (declined, withdrawn or expired). Only rows with `approvedAt` set and an enabled connection contribute to a request's scope. Removal deletes the row and clears `users.directoryConnectionId` in the linked workspace.

### `directory_sync_logs` — model `DirectorySyncLog`

One per authenticated request (R13). No `updatedAt`.

| Column | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `teamId` | uuid, FK `teams`, cascade | Always the token's workspace. |
| `directoryConnectionId` | uuid, FK, cascade | |
| `method` | string | |
| `path` | string | |
| `query` | text, nullable | Redacted. |
| `resourceType` | string, nullable | `User` \| `Group` \| `Discovery`. |
| `status` | integer | |
| `durationMs` | integer | |
| `requestHeaders` | jsonb | Redacted before insert. |
| `requestBody` | jsonb, nullable | Redacted before insert, capped. |
| `responseBody` | jsonb, nullable | Capped. |
| `searchTerms` | text[] | Lowercased string leaves of the request. |
| `createdAt` | timestamp | |

Indexes: `(teamId, createdAt DESC)`; GIN on `searchTerms`; `(createdAt)` for clean-up.

Retention: not readable after 30 days (query predicate), deleted by `CleanupDirectorySyncLogsTask`.

### `directory_welcome_links` — model `DirectoryWelcomeLink`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `userId` | uuid, FK `users`, cascade | |
| `teamId` | uuid, FK `teams`, cascade | |
| `email` | string | Lowercased address the link was issued for. |
| `tokenHash` | string, unique | SHA-256 of the random token. |
| `expiresAt` | timestamp | Issue time plus 7 days. |
| `consumedAt` | timestamp, nullable | Set once, atomically, by the first direct sign-in. |
| `createdAt` | timestamp | |

Deleted on suspension, on email change, when Directory Sync is turned off, and by the daily clean-up after expiry.

### `directory_handover_items` — model `DirectoryHandoverItem`

| Column | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `teamId` | uuid, FK `teams`, cascade | |
| `userId` | uuid, FK `users`, cascade | The deactivated owner. |
| `kind` | string | `apiKey` \| `oauthAuthentication`. |
| `name` | string | API key name or application name. Never a secret or hash. |
| `lastActiveAt` | timestamp, nullable | |
| `deactivatedAt` | timestamp | Start of the 14 days. |
| `lastNotifiedAt` | timestamp, nullable | Daily digest de-duplication. |
| `dismissedAt` | timestamp, nullable | |
| `dismissedById` | uuid, FK `users`, set null, nullable | |
| `createdAt` | timestamp | |

Index: `(teamId, deactivatedAt)`.

## Changes to existing tables

### `users`

| Column | Type | Notes |
|---|---|---|
| `scimExternalId` | string(255), nullable | The IdP's identifier. Kept when sync is turned off. |
| `directoryConnectionId` | uuid, FK `directory_connections`, set null, nullable | Managed marker (R17). For a linked workspace's account it points at the connected workspace's connection. |
| `directoryRole` | string, nullable | Explicit role last sent by the IdP (R11). |
| `directoryManager` | boolean, default false | FR-048. Cleared by a hook when the role is not Member or the account is suspended. |
| `suspensionSource` | string, nullable | `admin` \| `directory` (R7). Null on historical rows means admin. |
| `title` | string(255), nullable | Job title (FR-019). |

Indexes: unique partial `("teamId", "scimExternalId")` where `"scimExternalId" IS NOT NULL AND "deletedAt" IS NULL`; `("teamId", lower(email))`; partial `("directoryConnectionId")` where not null.

Validation:

- `directoryManager` can be true only for an active Member.
- `suspensionSource` is non-null only while `suspendedAt` is set.

State transitions for one account:

```text
active ──directory deactivate/delete──▶ suspended (source: directory) ──directory activate──▶ active
active ──admin suspend──▶ suspended (source: admin) ──admin activate──▶ active
suspended (source: directory) ──admin suspend──▶ suspended (source: admin)
suspended (source: admin|null) ──directory activate──▶ unchanged, reported inactive
suspended (any) ──admin activate──▶ active
```

### `groups`

| Column | Type | Notes |
|---|---|---|
| `directoryConnectionId` | uuid, FK, set null, nullable | Lock marker for pushed groups (R10). Cleared when sync is turned off. |
| `createdById` | uuid | Becomes nullable. |

`groups.externalId` is set to `scim:<directoryGroupId>` for pushed groups.

### `group_users`

`createdById` becomes nullable for rows created by the directory.

### `events`

No schema change. `authType` gains the value `directory`; `actorId` is null for changes made by the directory; `data.directoryConnectionId` identifies the connection (R12).

### Shared types

- `PlanFeature.DirectorySync`, `TeamPreference.DirectoryAdminAssignment` (boolean, default false), `TeamFlag.DirectorySync`, `AuthenticationType.DIRECTORY`.
- `DirectoryProvider` and `SuspensionSource` enums in `shared/types`.

## Mapping from the spec's entities

| Spec entity | Storage |
|---|---|
| Directory connection | `directory_connections` plus `TeamPreference.DirectoryAdminAssignment` |
| Role mapping rule | `directory_role_mappings` |
| Workspace link | `directory_workspace_links` |
| Person (account) | new columns on `users` |
| Directory group | `directory_groups`, `directory_group_members`, marker on `groups` |
| Sync log entry | `directory_sync_logs` |
| Welcome link | `directory_welcome_links` |
| Handover item | `directory_handover_items` |
