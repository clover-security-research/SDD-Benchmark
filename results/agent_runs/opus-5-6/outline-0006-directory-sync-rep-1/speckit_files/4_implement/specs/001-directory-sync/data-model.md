# Data Model: Directory Sync

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All ids are UUIDs. All new tables have `createdAt` and `updatedAt` unless noted. Foreign keys to `teams` and to the owning connection cascade on delete. "User" means the existing account model.

## Overview

```text
Team 1─0..1 DirectoryConnection 1─* DirectoryRoleMapping *─1 ExternalGroup 0..1─1 Group
                 │ 1                                              │ 1
                 ├─* DirectoryUser 1─1 User                       └─* DirectoryGroupUser *─1 User
                 ├─* DirectoryLink *─1 Team (linked)
                 │        └─* DirectoryPropagation
                 ├─* DirectorySyncLog
                 └─* DirectoryAlert
User 1─* DirectoryWelcomeLink
User 1─* DirectoryHandover *─0..1 ApiKey / OAuthClient
```

## Changes to existing tables

### `users`

| Column | Type | Notes |
|---|---|---|
| `title` | string(255), null | Shown on the profile. Set only by the directory |
| `directoryConnectionId` | uuid, null, FK, on delete set null | Non-null means directory-managed. In a linked workspace it points to the *other* team's connection |
| `suspendedByConnectionId` | uuid, null, FK, on delete set null | Set only while suspended by a directory. Never set together with `suspendedById` |
| `canManageDirectorySync` | boolean, default false | The directory manager permission |

Indexes (concurrent): `(teamId, lower(email)) WHERE deletedAt IS NULL`; `(directoryConnectionId, id) WHERE directoryConnectionId IS NOT NULL`.

Model hooks:

- **BeforeUpdate, protection**: if the account is directory-managed, reject changes to `name`, `email`, `title`, `avatarUrl` and `role` without a directory context. `role` is allowed when the connection belongs to another team. The avatar upload task supplies the directory context.
- **BeforeUpdate, permission**: becoming suspended or a Guest clears `canManageDirectorySync`. It is not restored. If it was set, raise a `rotate_token` alert.
- **BeforeDestroy**: delete the `directory_users` row in the same transaction, freeing the external id at once.
- **AfterCreate/AfterUpdate/AfterDestroy**: increment the connection `version` after commit if a SCIM-visible field changed.
- `isInvited` becomes `!lastActiveAt && !directoryConnectionId`.

### `external_groups`

| Column | Change |
|---|---|
| `authenticationProviderId` | Becomes nullable |
| `directoryConnectionId` | New, uuid, null, FK cascade |

Constraint: exactly one of the two is set. Unique: `(directoryConnectionId, externalId) WHERE directoryConnectionId IS NOT NULL`. Existing rows and their unique index are unaffected.

### `events`

`directoryConnectionId`: uuid, null, no foreign key, so history survives. The `authType` column is a plain string, so the new value `scim` needs no migration.

### Enums and flags

- `PlanFeature.DirectorySync`; added to Business and Enterprise automatically, as they list all features.
- `TeamFlag.DirectorySync`; `AuthenticationType.SCIM`.
- `DirectoryProvider`: `okta`, `entra`, `jumpcloud`, `onelogin`, `other`.

## New tables

### `directory_connections` — DirectoryConnection

One per team, kept when turned off.

| Column | Type | Notes |
|---|---|---|
| `teamId` | uuid, unique | |
| `enabled` | boolean | |
| `provider` | string | `DirectoryProvider`; `other` shows as "your identity provider" |
| `createdById` | uuid | Admin who last turned it on; used for required `createdById` columns |
| `tokenHash`, `tokenLast4` | string, null | `tokenHash` unique. Excluded from changesets and presenters |
| `tokenCreatedAt`, `tokenCreatedById` | null | |
| `tokenConfirmedAt`, `tokenConfirmedById` | null | Set at once when an admin generates the token |
| `previousTokenHash`, `previousTokenExpiresAt`, `previousTokenConfirmedAt` | null | Hash unique. Valid for one hour |
| `defaultRole` | enum | `member` initially. Never `admin` |
| `rolesRevision` | integer, default 0 | +1 when the default role or a mapping changes |
| `version` | bigint, default 0 | +1 after any SCIM-visible change; not in changesets |
| `lastRequestAt` | date, null | Written at most once a minute |

```text
off ──enable (admin)──▶ on, no token ──generate──▶ on, active token
                                                     │  ▲
                                          rotate ────┘  └── previous token: 1 hour, or ended early
on ──disable (admin) or no longer eligible──▶ off: both hashes cleared, pending work cancelled,
                                              welcome links revoked, directoryConnectionId cleared
Token by a directory manager: unconfirmed ──an admin confirms──▶ confirmed
```

Suspensions are not changed by turning off.

### `directory_users` — DirectoryUser

What the IdP last said about one account.

| Column | Type | Notes |
|---|---|---|
| `userId` | uuid, unique, FK cascade | |
| `teamId` | uuid | The account's own team |
| `directoryConnectionId` | uuid | |
| `externalId` | string(255), null | Unique with `teamId` where not null |
| `role` | enum, null | Explicit role; null if none sent |
| `active` | boolean | The IdP's wish, which can differ from the account's state |
| `photoUrl` | string(4096), null | As sent |
| `removedAt` | date, null | Set by SCIM delete; hides the person from SCIM |
| `sourceUserId` | uuid, null, FK set null | In a linked workspace, the account of the same person in the connected workspace. Indexed |
| `wasAdmin` | boolean | An unconfirmed token took the admin role away, so the protection of admins still applies |
| `unconfirmedFields` | string[] | Parts last changed by an unconfirmed token; never copied to an admin of a linked workspace. Cleared when an admin confirms the token |

SCIM reports `active` as `users.suspendedAt IS NULL`, so a manual suspension shows as inactive.

### `directory_group_users` — DirectoryGroupUser

The IdP's membership list; `group_users` is derived from it.

| Column | Notes |
|---|---|
| `externalGroupId` | FK cascade; primary key with `userId` |
| `userId` | FK cascade; indexed |

Rule: `group_users` for a directory group = these rows, without people whose role is Guest. It is updated in the transaction that changes the membership or role.

### `directory_role_mappings` — DirectoryRoleMapping

| Column | Notes |
|---|---|
| `directoryConnectionId` | |
| `externalGroupId` | Unique; FK cascade, so deleting the group removes the mapping |
| `role` | `admin`, `member`, `viewer`, `guest` |
| `createdById` | |

The external group must belong to the same connection. Creating, changing or removing an `admin` row requires an admin.

### `directory_links` — DirectoryLink

| Column | Notes |
|---|---|
| `directoryConnectionId` | The connected workspace |
| `linkedTeamId` | Null until approved |
| `codeHash` | Unique; cleared on approval |
| `codeExpiresAt` | 7 days |
| `requestedById`, `requestedAt` | Connected workspace's admin |
| `approvedById`, `approvedAt` | Linked workspace's admin |
| `endedAt`, `endedById`, `endedReason` | `admin`, `domain_removed` |

Unique: `linkedTeamId WHERE approvedAt IS NOT NULL AND endedAt IS NULL`.

`pending → active → ended`, or `pending → expired / cancelled`. Ended links are not reopened. A link counts as active only if it is approved, not ended, the connection is on, **and** both teams still share an allowed domain. Ending a link clears `directoryConnectionId` on accounts in the linked team. Ending does not reactivate anyone.

### `directory_propagations` — DirectoryPropagation

| Column | Notes |
|---|---|
| `directoryLinkId`, `sourceUserId` | |
| `matchEmail` | Email before the change |
| `isConfirmed` | Whether the token used was confirmed (FR-035) |
| `fields` | The parts of the person that the request changed |
| `syncLogId` | uuid of the log entry; no FK |
| `status` | `pending`, `done`, `skipped`, `failed`, `cancelled` |
| `attempts`, `lastError` | |

Index: `(status, createdAt) WHERE status = 'pending'`. Finished rows are deleted after 7 days.

### `directory_welcome_links` — DirectoryWelcomeLink

| Column | Notes |
|---|---|
| `userId`, `teamId` | |
| `tokenHash` | Unique |
| `email` | Address it was sent to; must equal the current one |
| `kind` | `welcome`, `email_changed` (7 days); `renewal` (10 minutes) |
| `parentId` | For a renewal, the original link |
| `expiresAt`, `usedAt`, `revokedAt` | |

A new `welcome` or `email_changed` link revokes all earlier links. A new `renewal` revokes earlier renewals only, so the original can offer another.

### `directory_handovers` — DirectoryHandover

| Column | Notes |
|---|---|
| `teamId`, `userId` | The leaver |
| `kind` | `api_key` or `oauth_client` |
| `apiKeyId` / `oauthClientId` | One is set |
| `name`, `lastActiveAt` | Copied for display |
| `expiresAt` | Suspension time + 14 days |
| `status` | See below |
| `assignedToId`, `assignedById`, `assignedAt` | |
| `completedAt`, `lastNotifiedAt` | |

```text
pending ──admin assigns──▶ offered ──member accepts──▶ reassigned
   ▲                          │
   └── declined or changed ───┘
pending / offered ──person reactivated──▶ restored
pending / offered ──14 days────────────▶ removed (credential hard-deleted)
```

Unique open item per credential, so repeated deactivations do not restart the window. An item is hidden as soon as `expiresAt` passes, even before cleanup runs.

### `directory_alerts` — DirectoryAlert

`teamId`, `directoryConnectionId`, `kind`, `userId` (null), `data` (jsonb), `resolvedAt`. Unique open alert per `(teamId, kind, userId)`.

| Kind | Raised when | Resolved when |
|---|---|---|
| `last_admin_deactivation` | IdP tried to deactivate the last admin | The person is suspended, or the IdP says active |
| `last_admin_demotion` | Rules give the last admin a lower role | Re-evaluation succeeds or no longer applies |
| `rotate_token` | A directory manager lost the permission or was suspended | The token is rotated, or an admin dismisses it |
| `propagation_failed` | A linked workspace could not be updated | A later update for that person succeeds, or dismissed |

"Token needs confirmation" is read from the connection, not stored here.

### `directory_sync_logs` — DirectorySyncLog

No `updatedAt`.

| Column | Type | Notes |
|---|---|---|
| `directoryConnectionId`, `teamId` | uuid | |
| `method`, `path`, `query` | string / text | Redacted |
| `status`, `durationMs` | integer | |
| `requestHeaders`, `requestBody`, `responseBody` | text | Redacted JSON text |
| `requestBodySize`, `error` | null | Used when a body is not stored |
| `resourceType` | string, null | `User`, `Group`, or null |
| `resourceId`, `subjectEmail`, `subjectExternalId` | string, null | Email in lowercase |
| `notes` | jsonb | Skipped members, skipped or failed linked changes |

Indexes: `(directoryConnectionId, createdAt DESC, id)`; the same with `subjectEmail`, `subjectExternalId`; a partial one for `status >= 400`; and `(createdAt)` for cleanup. Added after measuring with 10 million rows, as partial indexes for rare values: `status <> 200`, `method <> 'GET'` and `resourceType = 'Group'`.

## Validation rules

| Input | Rule |
|---|---|
| Email | Valid address, at most 255 characters, stored in lowercase |
| Person's name | 1 to 255 characters, no URL (existing rule) → `invalidValue` |
| Title | At most 255 characters → `invalidValue` |
| Photo | `http(s)` URL, at most 4096 characters. If it cannot be fetched, the person is still saved |
| Explicit role | One of four, case-insensitive. Empty clears it. Guest needs the plan feature |
| Group name | Truncated to 255 characters |
| Member id | Must be in the connected workspace. Linked only: skipped and noted. Anything else: `invalidValue` |

## Locks and transaction order

1. Email lock `users:email:{teamId}`, only for creates and email changes.
2. External group row, for group writes.
3. User rows in id order, `NO KEY UPDATE`.
4. **Then** read role inputs.
5. Existing `users:{teamId}` lock, taken by the last-admin hook.
6. After commit: increment `version`, apply to linked workspaces, schedule tasks, send emails.

A linked workspace is always a separate transaction. Two workspaces are never locked at once.

## Migrations

1. Create new tables; add columns and constraints (nullable or with constant defaults, so no table rewrite).
2. Separately, outside a transaction, create indexes on `users` with `CREATE INDEX CONCURRENTLY IF NOT EXISTS`.
3. In the same way, create the three partial log indexes for rare filter values.

All can be deployed before the code. No data is backfilled.
