# Data Model: Directory Sync

This design uses PostgreSQL Sequelize models and migrations. Workspace-owned records carry `teamId` directly or through their `DirectoryConnection`; public SCIM reads and mutations always resolve through the authenticated connection.

## Entities

### DirectoryConnection

One row per workspace. Stores the provider label, enabled state, service address configuration, default role, current token hash, previous token hash and expiry, and last request status/time. The bearer token itself is returned once at generation and never persisted. Enforce uniqueness on `teamId`. On rotation, keep the previous hash valid until `previousTokenExpiresAt` (one hour); on disable, clear both token hashes and reject all provisioning requests.

### DirectoryPerson

Maps one provider identity to one Outline `User` in the connected workspace. Fields: `connectionId`, `teamId`, `userId`, `externalId`, `explicitRole` (nullable), `deactivatedAt` (nullable), `handoverEndsAt` (nullable), and timestamps. Enforce unique `(connectionId, externalId)` and `(connectionId, userId)`. The associated `User` stores the canonical email, name, new `title` field, avatar URL, role, and `suspendedAt`. `userName` and primary work email must be the same case-insensitive address. Email lookups are workspace-scoped.

### DirectoryGroup

Maps an external group to one Outline `Group`. Fields: `connectionId`, `teamId`, `groupId`, `externalId`, and timestamps. Enforce unique `(connectionId, externalId)` and `(connectionId, groupId)`. The linked `Group` stores the display name (truncated to 255 characters) and memberships through `GroupUser`. Do not use `ExternalGroup`, which belongs to authentication provider synchronization.

### DirectoryRoleMapping

A connection-scoped mapping from `externalGroupId` to an Outline role. Fields: `connectionId`, `externalGroupId`, `role`, and timestamps. Enforce unique `(connectionId, externalGroupId)`. Valid roles are Admin, Member, Viewer, and Guest. For a person in multiple mapped groups, select the highest role using the existing `UserRoleHelper` ordering; an explicit directory role overrides mappings, and connection default is the fallback.

### DirectoryManager

A workspace-scoped assignment granting one user the Directory Sync management ability. Fields: `teamId`, `userId`, and `createdById` plus timestamps. Enforce unique `(teamId, userId)`. Only an administrator can create or remove this assignment. A directory manager does not receive a broader Outline role.

### DirectorySyncLog

A request record with `teamId`, `connectionId`, `occurredAt`, `method`, `path`, `resourceType`, `resourceId`, `email`, `externalId`, `statusCode`, `durationMs`, `requestHeaders`, `requestBody`, and `responseBody`. Store request and response details after masking bearer credentials. Index `(teamId, occurredAt)` and the supported filter fields. Remove records older than 30 days with a daily task.

### DirectoryWelcomeLink

A repeatable welcome link record with `userId`, `tokenHash`, `expiresAt`, `revokedAt` (nullable), and timestamps. Store only a cryptographic hash of a random token. A new/re-activation welcome flow creates a fresh seven-day token; redemption is allowed repeatedly before expiry while the account remains eligible to sign in.

### DirectoryHandover

A handover notice/action record for an API key or OAuth authorization associated with a directory-deactivated person. Fields: `teamId`, `directoryPersonId`, credential type and credential record ID, `expiresAt`, `reassignedToId` (nullable), `completedAt` (nullable), and timestamps. Enforce uniqueness for a credential/deactivation pair. At expiry, revoke pending credentials; reassignment is allowed only to another active user in the same workspace and is audited.

### User profile extension

Add nullable `title` to `User` and include it in the relevant user presenters and account update paths. Existing users remain valid with a null title. `User.suspendedAt` continues to drive the common suspended presentation, while `DirectoryPerson.deactivatedAt` records Directory Sync ownership of that lifecycle and prevents reactivation from clearing a manual suspension.

## Relationships

- `Team 1—1 DirectoryConnection`.
- `DirectoryConnection 1—many DirectoryPerson`, `DirectoryGroup`, `DirectoryRoleMapping`, and `DirectorySyncLog`.
- `DirectoryPerson many—1 User` in the connection workspace; linked workspaces contain separate `User` records.
- `DirectoryGroup many—1 Group`; `Group many—many User` through existing `GroupUser`.
- `DirectoryManager many—1 User` and belongs to one Team.
- `DirectoryWelcomeLink many—1 User`.
- `DirectoryHandover many—1 DirectoryPerson`; each row references one API key or OAuth authorization.

## State transitions

| State/event | Persisted change | Access result |
|---|---|---|
| Connection enabled | `enabled=true`, current token hash exists | SCIM bearer accepted for that workspace |
| Token rotated | New current hash; old current becomes previous for one hour | Both tokens work during overlap |
| Connection disabled | `enabled=false`; current and previous hashes cleared | SCIM denied; current account state stays; member settings can edit managed fields again |
| Person created/reactivated | Mapping active; user unsuspended only if Directory Sync owns suspension; new seven-day welcome token | Normal app and collaboration access allowed |
| Person deactivated | Set mapping deactivation and 14-day deadline; suspend account; rotate session secret; write handover records | Web and collaboration access denied immediately; API/OAuth allowed through deadline only |
| Handover reassigned | Set new owner and completion time on handover record and credential | Credential remains usable by the active recipient |
| Handover expired | Revoke pending credential/authorization and complete record | Credential no longer authenticates |
| Log retention | Delete logs older than 30 days | Recent records remain filterable/exportable |

## Validation and transaction rules

- Resolve every SCIM token to an enabled `DirectoryConnection` before loading workspace resources.
- Treat `externalId` as unique only within its connection; never resolve it across workspaces.
- Normalize email comparisons case-insensitively and require username/primary email equality before mutation.
- Parse filters into an allowlisted AST; invalid syntax or unsupported attributes return SCIM `invalidFilter` without querying arbitrary columns.
- Resolve linked accounts with the current address before applying an email change. Create/update a person and its groups/memberships in transactions. Group membership replacements and cross-workspace profile/activation updates commit completely before reporting success.
- Emit queue work and email side effects after commit. Scheduling failures must not roll back a committed provisioning request; report/log the resulting status according to whether the resource mutation succeeded.
- Mask bearer credentials before writing log JSONB, not only when presenting or exporting records.
