# Data Model: Directory Sync

This design stores tenant-scoped directory identity separately from Outline user and group content. Existing `User`, `Group`, and `GroupUser` records remain the source of truth for workspace accounts, group presentation, and membership.

## Entities

### DirectoryConnection

One connection per workspace (`teamId` unique).

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required FK to `Team`; unique. |
| `provider` | enum/string | Required; `okta`, `entra`, `jumpcloud`, or `onelogin`. |
| `enabled` | boolean | Defaults false; false rejects all SCIM operations and unlocks managed settings. |
| `defaultRole` | `UserRole` | Defaults `Member`; allowed values are Admin, Member, Viewer, Guest. |
| `currentTokenHash` | string | Required when enabled; unique SHA-256 digest, never the raw token. |
| `previousTokenHash` | string, nullable | Previous digest during rotation overlap. |
| `previousTokenExpiresAt` | date, nullable | Previous token is accepted only before this instant (one hour after rotation). |
| `tokenLastRotatedAt` | date, nullable | Most recent successful rotation. |
| `lastRequestAt` | date, nullable | Updated after each authenticated SCIM request. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**Relationships**: belongs to one Team; has many DirectoryUser, DirectoryGroup, DirectoryRoleMapping, DirectoryManager, and DirectorySyncLog records.

**State transitions**: Disabled → Enabled when an admin turns the feature on and configures the connection. Enabled → Disabled revokes both token hashes and stops provisioning, while leaving user/account state untouched. Rotation replaces current hash with previous hash and a one-hour expiry, then installs a new current hash. A second rotation replaces the prior overlap.

**Indexes/constraints**: unique `teamId`; unique `currentTokenHash` when non-null; index `enabled` only if required for operational queries. Token lookup must be followed by `enabled` verification and team resolution before resource lookup.

### DirectoryUser

Maps one IdP identity to one Outline account in the connected workspace.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `connectionId` | UUID | Required FK to DirectoryConnection. |
| `userId` | UUID | Required FK to User. |
| `externalId` | string, nullable | IdP identity; unique within a connection when present. |
| `directoryActive` | boolean | Last accepted IdP active state; false maps to `User.suspendedAt`. |
| `explicitRole` | `UserRole`, nullable | Validated against Admin, Member, Viewer, Guest. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**Relationships**: belongs to one DirectoryConnection and one User; one User has at most one active DirectoryUser mapping because a workspace has one connection.

**Validation and matching**:

- A supplied `userName` and primary `emails[].value` must normalize to the same email; the email must pass existing Outline validation.
- An explicit role is read from SCIM User `roles[].value` and must match Admin, Member, Viewer, or Guest. Invalid or multiple conflicting explicit roles are rejected before mutation.
- Match `externalId` before email. A duplicate external ID or conflict with another managed user returns SCIM 409 and makes no change.
- Before creating a user, perform case-insensitive email matching in the connected workspace. Create/link inside a transaction with a database uniqueness constraint or transaction lock so concurrent retries cannot create duplicates.
- For other workspaces, match only accounts whose Team shares an allowed email domain; email matching checks connected workspace first. SCIM IDs can resolve an account in any eligible company workspace, but mutation remains constrained to the connected company scope.
- Ignore any password attribute. User profile changes go through normal model update paths. Update matching related workspace accounts for name, email, title, photo, and active state; do not apply role or group changes outside the connected workspace.

**State transitions**: Active → Suspended on `active:false` or DELETE, setting `directoryActive=false` and using normal user suspension hooks. Suspended → Active on `active:true`, clearing the directory suspension through the normal activation flow and sending a welcome message. Group membership is not restored until the IdP next sends the group membership. Directory Sync disablement stops updates and unlocks managed profile/role controls but retains this identity record and current account state.

**Indexes/constraints**: unique `(connectionId, externalId)` where externalId is not null; unique `(connectionId, userId)`; index `userId`; case-insensitive account-email matching index scoped by Team if current email indexes do not already provide equivalent lookup performance.

### DirectoryGroup

Tracks the provenance and stable IdP identifier for a managed Outline Group.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `connectionId` | UUID | Required FK to DirectoryConnection. |
| `groupId` | UUID | Required FK to Group. |
| `externalId` | string | Required IdP identifier. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**Relationships**: belongs to one DirectoryConnection and one Group; `GroupUser` rows represent the current synchronized membership.

**Validation**: group display name is non-empty according to existing Group validation and no longer than 255 characters. A managed group cannot be renamed or manually edited through Outline group settings. Name conflicts and external ID conflicts return a SCIM conflict without modifying another group.

Member references resolve only to User accounts in the connected workspace. Reject unresolved or out-of-workspace member IDs before changing any group membership.

**State transitions**: POST creates/upserts the group and membership; PUT replaces the group’s synchronized members; PATCH atomically applies supported member add/remove operations; DELETE removes the directory group and its group memberships while preserving users and their content. Disablement prevents further mutation but leaves the current group state intact.

**Indexes/constraints**: unique `(connectionId, externalId)`; unique `groupId`; index `groupId` and `connectionId`.

### DirectoryRoleMapping

Maps an IdP group to an Outline role for one connection.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `connectionId` | UUID | Required FK to DirectoryConnection. |
| `externalGroupId` | string | Required IdP group identifier, scoped to connection. |
| `role` | `UserRole` | Required; only Admin, Member, Viewer, Guest. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**Relationships**: belongs to a DirectoryConnection. Resolves against DirectoryGroup external IDs.

**Role selection**: explicit DirectoryUser role wins; otherwise choose the highest role from mapped groups using Admin > Member > Viewer > Guest; otherwise use DirectoryConnection.defaultRole. Unsupported role input is rejected before writes.

**State transitions**: A mapping/default-role edit commits first, then schedules an idempotent recalculation after commit. Recalculate affected managed users in bounded batches and complete within 60 seconds for the supported 9,000-user load.

**Indexes/constraints**: unique `(connectionId, externalGroupId)`; index `(connectionId, role)`.

### DirectoryManager

An explicit grant for an individual workspace member.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required FK to Team. |
| `userId` | UUID | Required FK to User; user must belong to `teamId`. |
| `grantedById` | UUID | Required FK to admin User. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**Relationships**: joins a Team to one User; grants only the `manageDirectorySync` policy action. It does not change the User role.

**State transitions**: Admin grant creates the row; admin removal deletes it. Removing the grant immediately denies future configuration, mapping, and log requests. Only workspace admins may enable/disable the connection or add/remove grants.

**Indexes/constraints**: unique `(teamId, userId)`; index `userId`.

### DirectorySyncLog

One SCIM request and its response summary for troubleshooting.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `connectionId` | UUID | Required FK to DirectoryConnection. |
| `occurredAt` | date | Request start time. |
| `method` | string | Normalized HTTP method. |
| `path` | string | Relative SCIM route; no bearer credential or query secrets. |
| `resourceType` | string, nullable | `User`, `Group`, or discovery resource. |
| `statusCode` | integer | Final HTTP status. |
| `durationMs` | integer | Non-negative elapsed time. |
| `email` | string, nullable | Normalized searchable email when available. |
| `externalId` | string, nullable | Searchable directory identifier when available. |
| `requestDetails` | JSONB | Sanitized, bounded request summary/body. |
| `responseDetails` | JSONB | Sanitized, bounded response details. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**Validation and privacy**: Remove `Authorization` and credential fields before persistence; redact password attributes and other authentication secrets case-insensitively, including nested body data. Enforce bounded SCIM body and page sizes. Only workspace admins and directory managers can read/export logs. No new log entries are available after 30 days.

**Indexes**: `(connectionId, occurredAt DESC)`, `(connectionId, statusCode, occurredAt DESC)`, `(connectionId, method, occurredAt DESC)`, `(connectionId, resourceType, occurredAt DESC)`, `(connectionId, lower(email), occurredAt DESC)` or equivalent normalized-email column, and `(connectionId, externalId, occurredAt DESC)`.

### DirectoryWelcomeLink

A seven-day, multi-use link that lets a newly created or reactivated user enter Outline directly.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `userId` | UUID | Required FK to User. |
| `tokenHash` | string | Required unique digest; raw link token is sent once and not stored. |
| `expiresAt` | date | Exactly seven days after issue. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**Relationships**: belongs to User. Each use creates an ordinary Outline session; the link is reusable on multiple devices until expiry. The normal suspended-user authorization check still applies. A new issuance may revoke prior welcome links for the same user.

**Indexes/constraints**: unique `tokenHash`; index `(userId, expiresAt)`.

### CredentialHandover

Represents an API-key or OAuth app authorization eligible for reassignment during a deactivation handover.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `userId` | UUID | Required FK to the deactivated User. |
| `credentialType` | enum/string | `apiKey` or `oauthAuthorization`. |
| `credentialId` | UUID | Required ID of the existing credential/authorization record. |
| `startedAt` | date | Set when the user is deactivated. |
| `endsAt` | date | Fourteen days after `startedAt`. |
| `reassignedToId` | UUID, nullable | New owning User after an authorized handover. |
| `completedAt` | date, nullable | Reassignment or expiry completion time. |
| `createdAt`, `updatedAt` | dates | Standard model timestamps. |

**State transitions**: Created on deactivation for each affected API key/OAuth authorization; pending records remain usable through `endsAt`; admins can reassign before expiry; an idempotent delayed task expires/revokes anything still pending. Reactivation does not extend an existing handover. Admins receive daily reminders while pending records exist.

**Indexes/constraints**: unique `(credentialType, credentialId)` while pending; index `(endsAt, completedAt)` and `(userId, completedAt)`.

## Existing Model Integration

- `User.suspendedAt` remains the account-access state and uses normal update hooks/events for admin safety checks, collaboration socket invalidation, and group count/cache updates.
- Add nullable `User.title` storage and include it in user update/presentation and member settings so directory-managed job title has a durable home. Use the existing avatar update pipeline for SCIM photo changes.
- `User` stores profile and local role values. Directory ownership metadata is not exposed to general settings responses.
- `Group` remains the displayed group model; `DirectoryGroup` marks which groups are IdP-managed. `GroupUser` remains the membership join model.
- `Team.entitlements` and installation configuration gate access. `DirectoryManager` provides the additional narrow capability.
- Cross-workspace writes are limited to matching user accounts in teams with an allowed shared email domain. Role, group, and connection data remain on the connected team.
- Enforce the 14-day credential exception in API-key and OAuth access-token authentication as well as expiry jobs. Interactive sessions and collaboration remain blocked immediately; integrations continue only until the handover deadline unless reassigned.
- Retain the existing invariant that a workspace must have an active admin. If a directory update would suspend or demote its last active admin, reject that resource mutation atomically with a conflict response.

## Transaction Boundaries

1. User create/link/update, DirectoryUser identity mapping, role assignment, and welcome-link creation are committed in one transaction; welcome and email-change mail scheduling happens after commit.
2. User/group PATCH operations validate all operations before applying changes, then mutate the resource and relationship rows in one transaction. Any failure rolls back the whole request.
3. Token rotation, enablement, and disablement update connection state atomically. Disabling clears both token hashes in that transaction.
4. Request-log persistence is performed for successful and failed requests in request-finalization middleware. Log write failures are surfaced to server observability and must not turn a committed provisioning operation into a reported rollback.
5. Role recalculation and handover notifications/expiry are scheduled after relevant commits and are safe to retry.
