# Directory persistence and invariants

Use Sequelize UUID models with timestamps and explicit foreign keys. Enforce team consistency with composite keys or locked parent checks. Exclude soft-deleted accounts from matching. Keep sensitive columns out of default presenters.

| Record | Fields and constraints |
| --- | --- |
| DirectoryConnection | Unique teamId, creatorId, provider enum, enabled, epoch, defaultRole Member, rulesVersion, appliedVersion, lastRequestAt. One row survives disable. |
| DirectoryToken | connectionId, unique digest, slot current or previous unique per connection, issuedAt, expiresAt, actorId. Rotation under connection lock deletes old previous and expires former current at rotation + 1 hour. Disable deletes both and increments epoch. |
| DirectoryManager | Unique teamId and userId pair, grantedById. Revoke by deletion. Require active local membership on every use. |
| DirectoryUser | Unique userId, teamId, connectionId, nullable externalId unique per team when supplied, explicitRole nullable. Retain link through suspension. User owns profile including new nullable title, avatar revision and link generation. |
| DirectorySuspension | One open record per user, source connection, provider snapshot, startedAt, restoredAt, independent suspension marker. Record propagated suspensions even without a local directory link. User.suspendedAt remains effective while either cause exists. |
| DirectoryGroup | Unique groupId, teamId, connectionId, optional externalId unique per team among groups. Group.id is stable even without externalId. GroupUser uniquely pairs group and user. GroupMembership holds resource grants. |
| DirectoryRoleRule | Unique connectionId and external group ID, validated UserRole. Resolve via DirectoryGroup within team. Remove rule with group. |
| DirectoryHandover | suspensionId, original user, exactly one API key or OAuth authorization reference, original scopes and grant ceiling, deadline, state, recipientId and transferredAt. Index pending deadline and owner. Only one pending item per credential. |
| DirectoryExchange | teamId, connectionId, receivedAt, method, path, query, status, durationMs, resource, sanitized headers and request/response JSON, extracted email and externalId arrays. Index connection/time/id and status/time, GIN for search arrays. |
| DirectoryEffect | Unique mutation ID, subject, effect kind and revision, epoch, delivery state, retry time. Store identifiers only. Reconstruct mail and fetch current avatar source securely at dispatch. |

## State and integrity

- Check for an existing live unique index on teamId and lower(email). Resolve duplicates before adding any missing constraint. Index TeamDomain(name, teamId), reverse GroupUser lookups and scoped external IDs. Normalize email case for equality only. Validate addresses and reject names over 255 characters.
- Disabled links remain historical and editable. Re-enable with fresh token and resume ownership on provider reconciliation using link epoch. Release prior links from local edit guards immediately. Never undo suspensions or extend deadlines on disable.
- Active → directory suspended captures existing credentials once and invalidates sessions and links. Repeat is a no-op. Restore only the directory cause for matching managed users and accounts suspended by that source. Keep independent blocks. Membership remains mutable by directory while suspended.
- Pending → revoked, transferred or expired. Earlier natural expiry wins. Keep transferred rights bounded by original scopes and resource/action grants intersected with current recipient permissions. Persist the ceiling on the credential lineage through refresh. Never resurrect revoked credentials.
- Effective role is explicit, else highest mapped actual membership (admin > member > viewer > guest), else default. Recompute after removal as well as addition. Resolve from current rows on retry.
- Exclude exchanges at age 30 days even before nightly batched deletion. Purge dependent search data with rows. Retain only operational counts beyond retention.
