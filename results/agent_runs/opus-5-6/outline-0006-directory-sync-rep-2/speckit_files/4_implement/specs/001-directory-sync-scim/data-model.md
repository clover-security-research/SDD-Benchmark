# Data Model: Directory Sync

**Plan**: [plan.md](./plan.md) | **Reasons**: [research.md](./research.md)

All new tables have a UUID `id` and `createdAt`/`updatedAt` unless noted. Foreign keys to `teams`, `users` and `directory_connections` cascade on delete unless noted, so `teamPermanentDeleter` keeps working. Credential and hash columns use `@SkipChangeset`.

## Changes to existing tables

### `users`

| Column | Type | Notes |
|---|---|---|
| `title` | varchar(255), null | Shown on the profile. Editable in Outline when not governed. |
| `suspendedByConnectionId` | uuid, null, FK `directory_connections` `SET NULL` | The directory's hold (R8). |
| `canManageDirectorySync` | boolean, not null, default false | Cleared by a hook when the person is suspended or their role is no longer Member. |

`UserFlag.WelcomeSigninOnly` records that every sign-in so far used a welcome link. `removeIdentifyingInfo` also clears `title` and deletes the `directory_users` row.

### Enums and constants

- `AuthenticationType.SCIM = "scim"`, `PlanFeature.DirectorySync`, `TeamFlag.DirectorySync`
- `DirectoryProvider`: `okta`, `entra`, `jumpcloud`, `onelogin`, `other` (in `shared/types`)

## New tables

### `directory_connections`

One per team; kept when sync is turned off.

| Column | Type | Notes |
|---|---|---|
| `teamId` | uuid, unique | |
| `provider` | varchar | `DirectoryProvider` |
| `enabledAt` | timestamptz, null | Null means off. |
| `defaultRole` | varchar, default `member` | Never `admin`. |
| `welcomeSigninEnabled` | boolean, null | Null follows `team.emailSigninEnabled`. |
| `rolesVersion`, `rolesAppliedVersion` | integer, default 0 | R11. |
| `createdById` | uuid, FK `users` | |

**States**: off → on (admin; reseeds memberships, R20) → off (admin, or eligibility lost). Turning off revokes all tokens and welcome links and cancels pending propagations in one transaction. Changing `provider` changes labels only.

### `directory_tokens`

| Column | Type | Notes |
|---|---|---|
| `connectionId` | uuid | |
| `hash` | varchar, unique | SHA-256 |
| `last4` | varchar(4) | Display only. |
| `expiresAt` | timestamptz, null | Set when superseded; at most one hour ahead. |
| `revokedAt` | timestamptz, null | |
| `adminApprovedById`, `adminApprovedAt` | uuid / timestamptz, null | Approval for admin changes. |
| `createdById` | uuid | |
| `lastActiveAt` | timestamptz, null | Source of "last request". |

**States**: current → previous (superseded) → expired or revoked. At most one current and one previous. The value is never recoverable.

### `directory_users`

Marks a person as directory-managed.

| Column | Type | Notes |
|---|---|---|
| `connectionId`, `userId` | uuid | `userId` unique |
| `externalId` | varchar(255), null | Unique per connection when not null. |
| `active` | boolean | What the directory last said. |
| `suppliedRole` | varchar, null | From the Outline extension. |
| `photoUrl` | varchar(4096), null | Source URL; reported back, and used to ignore outdated photo jobs. |

Deleting the row is how an admin confirms "same person" (FR-019): the next `POST` links the account again.

### `directory_groups`

| Column | Type | Notes |
|---|---|---|
| `connectionId` | uuid | |
| `groupId` | uuid, unique, FK `groups` | Also the SCIM id. |
| `externalId` | varchar(255), null | Unique per connection when not null. |
| `displayName` | text | Full name; `groups.name` holds the first 255 characters. |

Read together with a non-deleted `groups` row. If that group was deleted while sync was off, the resource is "not found".

### `directory_group_members`

`directoryGroupId`, `userId`; unique together. What the directory reports, including guests and suspended people. No `updatedAt`.

### `directory_role_mappings`

| Column | Type | Notes |
|---|---|---|
| `connectionId` | uuid | |
| `directoryGroupId` | uuid, null, `SET NULL` | Null means inactive. |
| `groupName` | varchar(255) | Label kept after the group is gone. |
| `role` | varchar | One mapping per group. |
| `createdById` | uuid | |

### `directory_workspace_links`

| Column | Type | Notes |
|---|---|---|
| `sourceTeamId` | uuid | Its directory sends changes. |
| `targetTeamId` | uuid, null | Set on acceptance. |
| `codeHash`, `codeExpiresAt` | varchar unique / timestamptz | Cleared on acceptance. |
| `requestedById`, `acceptedById`, `acceptedAt` | | One admin from each side. |
| `endedAt`, `endedById`, `endReason` | null | `admin` or `domain`. |

**States**: requested → active → ended; requested → expired. Unique `(sourceTeamId, targetTeamId)` while not ended. A link is *effective* only when accepted, not ended, both teams exist, they share a `team_domains` name, and the source connection is on. A `TeamDomain` destroy hook ends links that no longer share a domain.

### `directory_propagations` (outbox)

| Column | Type | Notes |
|---|---|---|
| `sequence` | bigserial | Processing order. |
| `linkId`, `sourceUserId` | uuid | Ordering key. |
| `matchEmail` | varchar | Email before the change, lower-case. |
| `operation` | varchar | `deactivate`, `reactivate`, `profile` |
| `payload` | jsonb | Changed profile fields only. |
| `adminApproved` | boolean | Copied from the token that made the request. |
| `requestedAt` | timestamptz | For the deactivation-time metric. |
| `status`, `attempts`, `error` | | `pending` → `done`, `skipped`, `failed`, `cancelled` |

Finished rows are deleted after 30 days.

### `directory_problems`

`teamId`, `connectionId` (null for a linked workspace), `type`, `userId` (null), `dedupeKey`, `details` jsonb, `lastNotifiedAt`, `resolvedAt`, `resolvedById`. Unique `(teamId, dedupeKey)` while unresolved, so IdP retries do not create duplicates or repeat emails within 24 hours.

Types: `last_admin`, `admin_approval_required`, `identifier_conflict`, `duplicate_email`, `linked_email_conflict`, `linked_failed`. Resolved automatically when the condition clears, or by an admin.

### `directory_sync_logs`

No `updatedAt`. Everything is redacted before insert.

`connectionId`, `method`, `path`, `resource` (`Users`, `Groups`, `Other`), `query` jsonb, `status`, `durationMs`, `requestHeaders` jsonb, `requestBody` jsonb null, `responseBody` jsonb null, `rejectedReason` (malformed or oversized bodies), `identifiers` text[].

### `directory_welcome_links`

| Column | Type | Notes |
|---|---|---|
| `userId`, `connectionId` | uuid | |
| `kind` | varchar | `welcome`, `email_change`, `fresh` |
| `parentId` | uuid, null | The 7-day link that a `fresh` link came from. |
| `email` | varchar | Must still equal the account email. |
| `tokenHash` | varchar, unique, null | Set when the email is sent. |
| `directSignin` | boolean | Eligibility when issued. |
| `expiresAt` | timestamptz | 7 days; 10 minutes for `fresh`. |
| `redeemedAt`, `revokedAt` | timestamptz, null | |

Issuing a `welcome` or `email_change` link revokes earlier ones. All are revoked on suspension, email change, turning sync off, or sign-in by another method.

### `directory_handover_items`

`teamId`, `formerOwnerId`, `kind` (`api_key`, `oauth`), `apiKeyId` null, `oauthClientId` null, `name`, `scope` text[] null, `lastActiveAt`, `credentialExpiresAt`, `expiresAt` (14 days), `newOwnerId`, `newApiKeyId`, `reassignedById`, `reassignedAt`, `completedAt`, `lastNotifiedAt`.

**States**: outstanding → reassigned → completed (key revealed or app authorized); outstanding → expired. App authorizations are grouped per app. No secret is stored.

## Rules used across the feature

**Governance** (`DirectorySyncHelper.governance(user)`)

| Result | When | Read-only in Outline |
|---|---|---|
| `full` | The person has a `directory_users` row and the connection is on and available | name, email, title, photo, role |
| `profile` | An effective link targets this team, the team has no active connection, and the source has a directory-managed person with the same email | name, email, title, photo |
| none | Otherwise | nothing |

A batch version serves lists. A group is governed when it has a `directory_groups` row and the connection is on.

**Role**: `suppliedRole` ?? highest role among active mappings of the person's directory groups ?? `defaultRole`.

**Lifting a suspension**: an admin may remove the directory's hold only when that connection no longer governs the account.

## Indexes

Created with `CONCURRENTLY` on existing tables; new foreign keys on `users` are added `NOT VALID` and then validated.

- `users ("teamId", lower(email)) WHERE "deletedAt" IS NULL` — not unique, because existing data may contain duplicates. The current `users_email` index is case-sensitive.
- `users ("suspendedByConnectionId")` partial, not null
- `directory_groups ("connectionId", "displayName")`; `directory_group_members ("userId")`
- `directory_sync_logs ("connectionId", "createdAt" DESC, id)`, `("createdAt")`, GIN `(identifiers)`, and `("connectionId", "createdAt") WHERE status >= 400`
- `directory_propagations ("linkId", "sourceUserId", sequence) WHERE status = 'pending'`
- `directory_workspace_links ("targetTeamId") WHERE "endedAt" IS NULL`
- `directory_handover_items ("teamId", "expiresAt")`
