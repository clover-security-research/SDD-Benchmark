# Persistence and invariants

Use additive Sequelize CLI migrations, UUID keys, UTC timestamps and team foreign keys. Existing teams start without a connection, existing users unmanaged and undelegated. Register models and associations in server/models. Keep directory data out of general presenters.

| Record | Fields and constraints |
| --- | --- |
| DirectoryConnection | Unique teamId, creatorId, enabled, provider, defaultRole (member), mappingRevision, lastRequestAt. Preserve ID through disablement. |
| DirectoryToken | connectionId, slot (unique per connection), unique SHA-256 digest of high-entropy token, createdAt, expiresAt. Lock connection, delete previous, move current to previous until rotation + 1h, insert new current. Disable deletes both. |
| User and DirectoryPerson | User gains nullable title, delegation boolean default false and welcome generation counter. Link unique userId to connectionId with nullable externalId unique per connection and nullable explicitRole. Enforce same team. Index teamId and lower(email) for exact lookup. Reject ambiguous matches. |
| DirectorySuspension | Unique userId, originating connection, provider, startedAt, episode UUID. Independent of management link for sibling accounts. Use User.suspendedAt for enforcement. Never clear a manual suspension. |
| DirectoryGroup and DirectoryMapping | Unique local groupId, connectionId and optional externalId unique within connection. Require nonempty displayName up to 255 characters. Mapping unique by connection and externalId with UserRole. Allow preconfiguration. Delete associated mapping when group is removed. Membership uses unique GroupUser pairs. |
| DirectoryHandover | episode, teamId, ownerId, exactly one ApiKey or OAuthAuthentication FK, original scopes and permission ceiling, deadline, recipientId, disposition, resolvedAt. Unique pending row per credential. Index pending team and deadline. Preserve audit IDs on revocation. |
| DirectoryVersion | Team primary key and monotonic revision, including teams without connections. Bump on relevant local, domain, SSO and directory writes. |
| DirectoryEffect | Unique transition ID and kind plus target, revision, dueAt, completion and retry state. Index outstanding dueAt. Store references only. |
| DirectoryEntry | teamId, connectionId, provider, receivedAt, method, resource, sanitized path/query/headers/request/response JSONB, status, durationMs, normalized request search text. Index team/time/id, team/status/time and expiry. Use literal substring search within scoped time range. |

## Transition rules

- Lock connection and involved accounts/groups in deterministic ID order, recheck authorization, domain set and pre-change email under transaction. Serialize competing email claims with team locks shared by account writers. Check destination conflicts in every target before writes. Replace JSON values. Roll back all targets on conflict.
- New active account or directory suspension → active increments welcome generation and queues one welcome. Linking active accounts sends none. Address change increments generation and queues the changed-address variant only. Bind signed grants to purpose, team, user, generation, email digest and fixed transition expiry. Recheck on redemption. Suppress stale effects.
- Active → directory suspended sets timestamp, rotates JWT secret, invalidates welcome grants and snapshots existing credentials once. Repeated inactive requests preserve the episode. Keep processing membership removals. Reactivation clears only directory suspension, cancels still-valid pending rows and permanently expires overdue rows. Manual suspension takes precedence.
- Pending → reassigned, revoked, expired or cancelled under credential lock. Deadline is startedAt + 14 days exclusive. Transfer updates credential ownership and retains scope and permission ceiling. Intersect with recipient rights on use. Enforce expiry even during worker outages.
- Resolve explicit role, then strongest current mapping (admin > member > viewer > guest), then default. Recompute from current edges in transaction. Configuration changes increment revision and enqueue paged recomputation with revision checks. Disabled links remain stored and cease enforcing local locks. Never undo suspension on disable.
