# Data Model: Directory Sync

Models follow `server/models` conventions (`IdModel` = `id`, `createdAt`, `updatedAt`). All new tables use UUID keys and `ON DELETE CASCADE` from `teams` unless noted. Reasons are in [research.md](./research.md).

## Changed tables

### `users`

| Column                         | Type                                         | Notes                                              |
| ------------------------------ | -------------------------------------------- | -------------------------------------------------- |
| `directoryConnectionId`        | uuid null → `directory_connections` SET NULL | The workspace's own connection manages this person |
| `directoryExternalId`          | varchar(255) null                            | External ID from the IdP, case-sensitive           |
| `directoryRole`                | varchar null                                 | Last explicit `role` sent by the IdP               |
| `profileDirectoryConnectionId` | uuid null → `directory_connections` SET NULL | A linked connection manages name and email only    |
| `suspendedByConnectionId`      | uuid null → `directory_connections` SET NULL | Set only when a directory applied the suspension   |
| `jobTitle`                     | varchar(255) null                            | Set by the directory                               |
| `isDirectoryManager`           | boolean not null default false               | FR-033                                             |

Indexes, created concurrently: unique (`directoryConnectionId`, `directoryExternalId`) where the external ID is not null and `deletedAt` is null; (`teamId`, `lower(email)`) where `deletedAt` is null.

Rules:

- **Managed**: the referenced connection is turned on and `SCIM_ENABLED` is not false. Own connection protects name, email and role; a linked connection protects name and email.
- `isDirectoryManager` is cleared by a `BeforeUpdate` hook when the person is suspended or stops being a Member. If a token exists, the hook also sets `tokenReplacementRequestedAt` on the connection.
- `email` is stored in lower case. Another account with the address is a conflict.

### `external_groups`

| Change                                                                 | Notes                   |
| ---------------------------------------------------------------------- | ----------------------- |
| `authenticationProviderId` nullable                                    | Existing rows unchanged |
| `directoryConnectionId` uuid null → `directory_connections` CASCADE    |                         |
| `externalId` nullable                                                  | Okta sends none         |
| Check: exactly one of the two sources is set                           |                         |
| Unique (`directoryConnectionId`, `externalId`) where both are not null |                         |
| Index on `groupId`                                                     | Lookup by SCIM ID       |

`name` holds the display name shortened to 255 characters. `groups.externalId` is set to this row's `id`.

### `groups`, `group_users`

`createdById` becomes nullable in both, for changes made by the directory.

### `events`

No schema change. `authType` accepts `scim`. For directory changes `actorId` is null and `data.directoryConnectionId` is set.

## New tables

### `directory_connections`

One per workspace: unique `teamId`. Kept when turned off, so managed state survives turning it on again.

| Column                                             | Type                         | Notes                                                                             |
| -------------------------------------------------- | ---------------------------- | --------------------------------------------------------------------------------- |
| `teamId`                                           | uuid                         |                                                                                   |
| `createdById`                                      | uuid null → `users` SET NULL |                                                                                   |
| `provider`                                         | varchar                      | `okta`, `entra`, `jumpcloud`, `onelogin`, `other` (default)                       |
| `enabledAt`                                        | timestamptz null             | Null means off                                                                    |
| `defaultRole`                                      | varchar default `member`     | Never `admin`                                                                     |
| `managesAdmins`                                    | boolean default false        | "Let the directory manage admins"                                                 |
| `tokenHash`                                        | varchar null, unique         | SHA-256; excluded from changesets                                                 |
| `tokenLast4`, `tokenCreatedAt`, `tokenCreatedById` |                              | Shown in settings                                                                 |
| `previousTokenHash`                                | varchar null, unique         | Excluded from changesets                                                          |
| `previousTokenExpiresAt`                           | timestamptz null             | One hour after replacement                                                        |
| `tokenReplacementRequestedAt`                      | timestamptz null             | Cleared when a token is generated                                                 |
| `protectedAdminId`                                 | uuid null → `users` SET NULL | Last admin kept by a re-evaluation; cleared by the next run that does not need it |
| `lastRequestAt`                                    | timestamptz null             | Written by the log writer, at most once a minute                                  |

```text
absent ──enable──▶ on (no token) ──generate──▶ on (token)
on (token) ──generate──▶ on (token + previous, 1 hour)
on (token) ──turn on managesAdmins──▶ on (no token)
on (any) ──disable──▶ off (both hashes cleared) ──enable──▶ on (no token)
```

### `directory_role_mappings`

`directoryConnectionId`, `externalGroupId` (unique, CASCADE), `role`. The group must belong to the same connection. Creating, changing or deleting an entry whose old or new role is `admin` requires an admin.

### `external_group_members`

`externalGroupId` and `userId`, composite key, both CASCADE; index on `userId`. This is membership as the IdP sent it, including suspended people and guests. `group_users` = these rows minus guests, updated in the same transaction. Role evaluation reads this table.

### `directory_links`

| Column                                         | Type                         | Notes                             |
| ---------------------------------------------- | ---------------------------- | --------------------------------- |
| `directoryConnectionId`                        | uuid                         | Connected side                    |
| `teamId`                                       | uuid                         | Connected workspace, for policies |
| `linkedTeamId`                                 | uuid null → `teams` CASCADE  | Unknown until approved            |
| `requestedById`, `approvedById`, `revokedById` | uuid null → `users` SET NULL |                                   |
| `codeHash`                                     | varchar null, unique         | Cleared on approval or removal    |
| `codeExpiresAt`                                | timestamptz                  | 7 days                            |
| `includeAdminEmails`                           | boolean default false        | Set by the approver               |
| `approvedAt`, `revokedAt`                      | timestamptz null             |                                   |

Unique (`directoryConnectionId`, `linkedTeamId`) where `revokedAt` is null. The two workspaces must differ.

```text
pending ──approve (other workspace's admin)──▶ approved ──remove (admin of either side)──▶ revoked
pending ──expire or cancel──▶ revoked
```

A link is **effective** when it is approved, not revoked, its connection is usable (on and available), and the linked workspace is neither suspended nor deleted. Approval and removal set and clear `users.profileDirectoryConnectionId` with one update in the same transaction.

### `directory_link_operations`

Outbox for changes in linked workspaces.

| Column                    | Type                   | Notes                                                    |
| ------------------------- | ---------------------- | -------------------------------------------------------- |
| `sequence`                | bigserial              | Order per target                                         |
| `directoryLinkId`         | uuid CASCADE           |                                                          |
| `targetUserId`            | uuid → `users` CASCADE | Resolved by the old email in the source transaction      |
| `changes`                 | jsonb                  | Any of `name`, `email`, `jobTitle`, `photoUrl`, `active` |
| `status`                  | varchar                | `pending`, `applied`, `failed`, `cancelled`              |
| `reason`                  | varchar null           | `last_admin`, `admin_email`, `email_conflict`, `error`   |
| `attempts`, `completedAt` |                        |                                                          |

Rows for one target apply in `sequence` order under a lock on the target. A row is cancelled if its link is no longer effective. Finished rows are deleted after 30 days.

### `directory_sync_logs`

| Column                                          | Type                     | Notes                                                                  |
| ----------------------------------------------- | ------------------------ | ---------------------------------------------------------------------- |
| `teamId`, `directoryConnectionId`               | uuid                     |                                                                        |
| `method`, `path`, `query`                       | varchar, text, text null | `query` is redacted                                                    |
| `resource`                                      | varchar                  | `users`, `groups`, `other`                                             |
| `status`, `durationMs`                          | integer                  |                                                                        |
| `requestHeaders`, `requestBody`, `responseBody` | text (JSON)              | Redacted; bodies nullable                                              |
| `bodyOmittedReason`                             | varchar null             | `invalid_json`, `too_large`                                            |
| `searchTerms`                                   | text[]                   | Lower-cased emails, external IDs and resource IDs found in the request |
| `createdAt`                                     | timestamptz              | No `updatedAt`                                                         |

Indexes: (`teamId`, `createdAt` desc, `id`); (`teamId`, `createdAt`) where `status >= 400`; GIN on `searchTerms`; `createdAt` for cleanup.

### `directory_handover_items`

| Column                                       | Type             | Notes                                                           |
| -------------------------------------------- | ---------------- | --------------------------------------------------------------- |
| `teamId`, `userId`                           | uuid             | Workspace and leaver                                            |
| `type`                                       | varchar          | `apiKey` or `oauthAuthentication`                               |
| `credentialId`                               | uuid             | No foreign key; API key ID or OAuth client ID                   |
| `name`, `scope`, `lastActiveAt`              |                  | Copied at suspension; never a credential or its last characters |
| `expiresAt`                                  | timestamptz      | 14 days after suspension                                        |
| `assignedToId`, `assignedById`, `assignedAt` |                  | Set by Reassign                                                 |
| `closedAt`                                   | timestamptz null | Set by Reassign or reactivation                                 |
| `lastNotifiedAt`                             | timestamptz null | Prevents duplicate daily emails                                 |

**Outstanding**: `closedAt` is null and `expiresAt` is in the future. One OAuth item per app, not per grant.

### `welcome_links`

`userId`, `teamId`, `email`, `expiresAt` (7 days), `firstUsedAt`, `revokedAt`. Index on `userId`. The token is derived, so it is not stored.

**Valid** when all hold: not revoked or expired; email equals the account's; the person is not suspended or deleted; the workspace is not suspended; Directory Sync is on.

```text
issued ──confirm──▶ used (session) ──confirm + emailed code──▶ used (session)
issued or used ──expiry, suspension, email change, newer link, turn off, other sign-in──▶ invalid
```

## Role evaluation

```text
role(person, connection):
  if person is Admin and not connection.managesAdmins: return Admin
  candidate = person.directoryRole
           ?? highest(mapped roles of person's external_group_members,
                      without Admin unless connection.managesAdmins)
           ?? connection.defaultRole
```

If `managesAdmins` is off and the stored explicit role is Admin, it is ignored. When an Outline admin removes Admin under FR-031, the evaluation runs as if the person were not an Admin.

## Cleanup

`teamPermanentDeleter` deletes link operations, logs and handover items in batches before the team; the rest cascade. The new cron tasks are listed in [plan.md](./plan.md#background-work).

## Migration order

1. Create `directory_connections`, then the other new tables.
2. Add the `users` columns; change `external_groups`; drop `NOT NULL` on the two `createdById` columns.
3. Create indexes on existing tables with `CREATE INDEX CONCURRENTLY`, one migration each, outside a transaction.

All changes are additive or relax constraints, so the previous release keeps working during a deploy. Rolling back step 2 requires deleting rows with null `createdById` or `authenticationProviderId`; the `down` migrations do this and say so.
