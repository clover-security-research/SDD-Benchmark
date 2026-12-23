# Data Model: Directory Sync

This model describes the persistence and state needed by the feature. SCIM request and response shapes are specified in [contracts/scim.yaml](contracts/scim.yaml).

## DirectoryConnection

One connection belongs to one Outline `Team` and one identity provider.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required foreign key; unique so a workspace has at most one connection. |
| `provider` | enum/string | Required supported-provider identifier, including Okta, Microsoft Entra ID, JumpCloud, or OneLogin. |
| `enabled` | boolean | Defaults false; checked for every SCIM request. |
| `credentialHash` | string | Nullable hash of the active opaque bearer credential. Plaintext is returned only during generation/rotation. |
| `previousCredentialHash` | string, nullable | Previous hash, accepted only before `previousCredentialExpiresAt`. |
| `previousCredentialExpiresAt` | timestamp, nullable | Set one hour after credential rotation. |
| `defaultRole` | `UserRole` | Defaults to Member; Guest is the lowest role in mapping precedence. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Constraints and indexes**: unique `teamId`; index enabled connections by ID for credential resolution. Enabling is rejected unless the workspace passes plan/rollout or self-hosted feature checks. Disabling clears both credential hashes and stops SCIM writes, while leaving managed identity state intact and locally editable.

## DirectoryUser

Links one SCIM User resource to one Outline `User` in a connection. Profile values are persisted on the Outline user using its existing `name`, `email`, and `avatarUrl` fields; this link identifies directory ownership and role provenance.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key and stable SCIM resource ID. |
| `connectionId` | UUID | Required foreign key to `DirectoryConnection`. |
| `userId` | UUID | Required foreign key to `User`; at most one active link per connection/user. |
| `externalId` | string | Provider's stable ID; required, unique within a connection. |
| `explicitRole` | `UserRole`, nullable | Role supplied directly by the directory; if present it wins over group rules/default. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Constraints and indexes**: unique `(connectionId, externalId)` and `(connectionId, userId)`; index `(connectionId, userId)` and normalized email lookup on `User`. Email matching in the connected workspace uses case-insensitive equality before creating a new user. Reject a provisioned record unless username and primary email normalize to the same address. A cross-workspace identifier is resolved through the associated user and shared allowed domains; role and group changes remain connection-local.

## DirectoryGroupUser

Stores the identity provider's current membership graph independently from Outline's application-facing `GroupUser` membership. Retaining these rows while a user is suspended lets reactivation restore the last supplied memberships until a later SCIM update replaces them.

| Field | Type | Rules |
| --- | --- | --- |
| `directoryUserId` | UUID | Required foreign key to `DirectoryUser`. |
| `directoryGroupId` | UUID | Required foreign key to `DirectoryGroup`. |
| `createdAt` | timestamp | Membership receipt time. |

**Constraints and indexes**: unique `(directoryUserId, directoryGroupId)` and reverse index `(directoryGroupId, directoryUserId)`. Group changes reconcile these rows and the Outline `GroupUser` records in the same transaction.

**State transitions**:

```text
unmanaged --provision/match or create--> active managed
active managed --deactivate/delete/unassign--> suspended managed
suspended managed --reactivate--> active managed
active/suspended managed --connection disabled--> retained, locally editable
```

Suspension updates the existing `User.suspendedAt` state and invokes the established session/collaboration invalidation behavior. It does not delete content or the directory link.

## DirectoryGroup

Maps a provider group to an Outline `Group` in the connected workspace.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key and stable SCIM resource ID. |
| `connectionId` | UUID | Required foreign key to `DirectoryConnection`. |
| `groupId` | UUID | Required foreign key to `Group`; group edits and local membership changes are disabled while managed. |
| `externalId` | string | Provider-stable identifier, unique within a connection. |
| `displayName` | string | Provider name truncated to the Outline group display-name limit; external ID is unchanged. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Constraints and indexes**: unique `(connectionId, externalId)` and `(connectionId, groupId)`. Group creation, renaming, and membership replacement are idempotent. Existing `Group` and `GroupUser` records remain the application-facing representation.

## DirectoryRoleRule

Associates a directory-managed group with a workspace role.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `connectionId` | UUID | Required foreign key to `DirectoryConnection`. |
| `directoryGroupId` | UUID | Required foreign key to `DirectoryGroup`. |
| `role` | `UserRole` | Required mapped role. |

**Constraints and indexes**: unique `(connectionId, directoryGroupId)`. Resolve roles in this order: explicit directory role, highest matching mapped role, connection default. Hierarchy is Admin, Member, Viewer, Guest. Mapping updates enqueue recalculation for users linked to the affected group and must complete within one minute.

## DirectoryManager

Grants scoped management capability without changing the member's existing workspace role.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace foreign key. |
| `userId` | UUID | Required workspace member foreign key. |
| `createdById` | UUID | Admin who granted the permission. |
| `createdAt` | timestamp | Grant time. |

**Constraints and indexes**: unique `(teamId, userId)`. Only admins may create/remove grants or enable/disable a connection. Directory managers may rotate credentials, edit role rules, view/export logs, and configure the connection without access to unrelated administrative actions.

## DirectoryProvisioningRecord

Immutable, time-limited diagnostic record for one completed provisioning request.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `connectionId` | UUID | Required connection foreign key. |
| `occurredAt` | timestamp | Request completion time. |
| `method`, `path`, `operation`, `resourceType` | strings | Request method/path and normalized operation/resource. |
| `statusCode` | integer | SCIM response status. |
| `durationMs` | integer | Non-negative elapsed time. |
| `email`, `externalId` | strings, nullable | Searchable normalized identifiers when safely available. |
| `requestDetails`, `responseDetails` | JSONB | Redacted request/response diagnostic detail; never persist bearer values, passwords, or equivalent secrets. |

**Indexes and retention**: index `(connectionId, occurredAt DESC)`, `(connectionId, statusCode, occurredAt DESC)`, `(connectionId, method, resourceType, occurredAt DESC)`, and connection-scoped normalized email/external ID. A scheduled cleanup deletes records older than 30 days. Filtering and JSON export apply the same query predicate and presenter shape.

## DirectoryWelcomeToken

Opaque, repeatable, seven-day sign-in capability issued for a newly provisioned or reactivated account.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `userId` | UUID | Required target `User`. |
| `tokenHash` | string | Required unique hash; plaintext is only in the generated link. |
| `expiresAt` | timestamp | Seven days after issue. |
| `createdAt` | timestamp | Issue time. |

The token is not consumed on first use, so it works across devices until expiry. Suspending the user invalidates sign-in through the existing suspended-user checks; expired tokens are rejected. A replacement welcome token invalidates older outstanding tokens for that user.

## Integration credential handover

Existing API-key and connected-application credential records remain linked to the suspended user. Add or derive a credential-specific `handoverUntil` value set to deactivation time plus 14 days. Authentication may honor those existing API/OAuth credentials until that instant under a narrow suspended-user exception. Browser/session sign-in and collaboration continue to reject the suspended account immediately. A scheduled expiry job revokes the integration credentials and supports a daily admin notice with reassignment actions during the window.
