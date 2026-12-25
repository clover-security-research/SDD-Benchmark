# Directory persistence and invariants

Use Sequelize UUID keys, timestamps and explicit foreign keys. Scope every join by Team, including references supplied in member operations. Use additive CLI migrations, register models in server/models/index.ts and preserve existing rows.

| Record | Fields and constraints |
|---|---|
| DirectoryConnection | unique teamId, enabled, provider preset, defaultRole initially member, rulesVersion, appliedVersion, lastRequestAt. Absence means disabled. |
| DirectoryToken | connectionId, unique digest, slot current or previous unique per connection, expiresAt, createdById. Under connection lock delete previous, shift current with expiry at rotation + 1 hour and insert current. Disable deletes both. |
| DirectoryManager | unique (teamId,userId), grantedById, grantedAt. Require active local membership on every management call. |
| DirectoryApproval | unique (fromTeamId,toTeamId), approvingAdminId, timestamp. Distinct teams. Either deletion breaks the pair. |
| DirectoryPerson | unique userId, connectionId, nullable externalId unique when present per connection, nullable explicitRole. Keep binding through suspension. Index local lower(email) on User and reject ambiguous matches. |
| User additions | nullable title, directorySuspensionConnectionId and provider snapshot alongside suspendedAt, signInGeneration default zero. Invalidate grants on every email change or suspension including local paths. |
| ExternalGroup | add nullable directoryConnectionId, require exactly one of it and authenticationProviderId. Preserve original provider uniqueness and add unique (directoryConnectionId,externalId) and unique directory link per group. Use generated local identifier internally when externalId absent and distinguish it from supplied IDs. |
| DirectoryMapping | unique (connectionId,externalGroupId), role enum. Cascade on unlink. GroupUser remains membership authority. |
| DirectoryHandover | suspension event ID, teamId, originalOwnerId, exactly one ApiKey or OAuthAuthentication reference, deadline, state, newOwnerId, resolvedAt. Unique pending item per credential, index pending deadline and team. Preserve history on credential removal via immutable credential identifier and kind. |
| DirectoryExchange | teamId and connectionId nullable for operator-only records, provider snapshot, receivedAt, durationMs, status, method, path, query, request headers, request and response JSON, resource, sanitized request search text. Index (teamId,receivedAt,id), status, expiry and trigram search where available. |
| Directory delivery | unique (changeId,recipientId,kind), generation, delivery state and retry time. Store identifiers only. Reuse for daily reminders keyed by team, admin and UTC day. |

## Consistency

- Serialize assignment by team and folded address including absent rows. Share the guard with sign-in account creation. Lock affected teams and accounts in UUID order, use NO_KEY_UPDATE scoped to the target for non-key changes and revalidate approvals, old email, uniqueness and token state before writing. Roll back all participants on conflict.
- Active → directory suspended sets source and timestamp once, rotates sessions, retains memberships and snapshots credentials. Repeated inactive is a no-op. Explicit active clears directory suspension only, cancels still-valid pending items and recomputes current access. Never clear independent local suspensions. Pending → transferred, revoked, expired or cancelled under credential lock. Enforce expiry before cancellation even if cleanup lags.
- Effective role is explicit, else maximum mapped membership (admin > member > viewer > guest), else default. Save promotions before demotions. Lock rules while computing a batch, skip stale versions, retry until appliedVersion catches up. Membership changes reconcile in their own transaction.
- Disable keeps bindings, grants, roles and suspension history but suppresses management locks and stale reconciliation. Re-enable requires new issuance. Retain handover deadlines independently. Delete directory groups with context and remove only their grants and mappings.
- Exclude exchanges aged 30 days on reads and purge in indexed batches. Existing SSO rows stay valid during migration. Roll back application exposure first, preserve pending deadlines and export or migrate directory associations before restoring the non-null provider constraint.
