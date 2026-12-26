# Phase 1 data model

Use additive Django migrations, UTC instants, opaque public UUIDs and realm-scoped queries. Validate all cross-table realm relationships in the action transaction. Keep legacy keys untouched.

| Record | Fields and invariants |
| --- | --- |
| Realm policy | Creation and approval UserGroup references default to Members and Administrators. Nullable ceiling in days accepts 30, 90, 180, 365. Use existing group-setting validation. Server enable switch defaults on. |
| ApiToken | Realm, acting UserProfile, creator, kind (personal, bot, connection), trimmed name 1–60, nonempty unique scope array from FR-05, restricted boolean, issued, expires, revoked, last_used, revision. Unique token/channel join rows reference Stream. Restricted with zero rows means no channels. Removing a stream never clears the flag. |
| CredentialVersion | Token, generation, unique SHA-256 digest of high-entropy secret, suffix, created, valid_until. Unique token/generation. Keep current and at most one previous. |
| Connection | One-to-one token, requester, approver equal to actor, unique app proof digest. Self-consent uses the same user for both roles. |
| ConnectionRequest | Realm, proof digest, optional bound requester and existing connection, normalized proposed terms including timezone and destination, revision, confirmed revision, state, created, deadline, decision time, reviewer, resulting grant, optional encrypted claim. Index state/deadline. |
| Rotation | One per token, interval 1–90 whole days, approved HTTPS URL, encrypted signing key, next_due, configuration revision. Index next_due. |
| Delivery | Unique token/generation, destination revision, encrypted payload, attempt count, next attempt, lease, terminal outcome and alert marker. Index pending due time. |
| Activity | Realm, request or token reference, time, actor or app/system attribution, IP and operation when available, safe change details, optional UTC hour. Partial unique token/operation/hour for usage. Index token/time and cleanup time. |
| Departure | Realm, deactivated profile, name, kind, deletion deadline. No token dependency. |
| Reporting and notices | Realm/day counters and approval duration sum/count. Unique notice by grant, expiry, offset and recipient. Persist terminal counters atomically with transitions so deletion retains only aggregates. |

## Transaction boundaries

- Lock acting account before counting unexpired, unrevoked grants including unclaimed approvals. Cap humans at 50 and bots at 10. Validate bot ownership, group eligibility, active status, scope authority and every channel again. Lock participants in ID order, then grant, request and delivery where applicable. Recheck revisions after locking.
- Personal default 30 days. Presets 7/30/90/365 or local midnight at start of custom date in displayed creator zone. Require future expiry within ceiling from original issue, including edits. Omitted app lifetime uses ceiling or null. Policy tightening leaves untouched dates intact.
- Pending → bound → review or approved. Editing increments revision, clears confirmation and returns review to bound. Reconfirmation reopens review. Decline and unresolved expiry at creation +24h are terminal. Approval creates grant and encrypted claim atomically. Approved → claimed consumes ciphertext under lock before response. Upgrades end at approved, mutate existing rights only and reject stale base revisions. No claim after invalidation or replacement.
- Rotation discards older overlap and caps previous at min(now +24h, expiry). New versions inherit grant expiry. Cancel obsolete deliveries and wipe transient ciphertext on success, exhaustion, invalidation or supersession. Bind encrypted data to realm, record and purpose. Keep keys outside database.
- Password changes and deactivation revoke all actor grants in the account transaction. Snapshot affected active names and kinds before deactivation deletion. Requester departure alone does not revoke another actor's grant. Revoke removes versions and pending work immediately. Cascade disconnected grants, proposals and activity immediately. Purge other revoked grants and activity after 30 days. Hide usage at 90 days and departures at 30 days with scheduled deletion by deadline. Expired grants remain inspectable without usable versions.
