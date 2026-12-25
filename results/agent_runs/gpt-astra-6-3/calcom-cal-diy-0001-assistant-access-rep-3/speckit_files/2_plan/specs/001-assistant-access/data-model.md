# Phase 1 data model

Proposed Prisma records use opaque IDs and UTC timestamps. Use database constraints for uniqueness, service validation for policy and explicit selects for responses.

| Record | Fields and relationships | Invariants |
|---|---|---|
| AssistantPolicy | Singleton, maxLevel, maxSeats, revision, enabled generation, updatedBy, updatedAt | Missing limits mean Full and 10. Positive integral seats. Global Feature.enabled defaults false. Increment generation on disable |
| Delegation | principalId, nullable assistantId → User, invitedEmail, label, level, state, createdAt, expiresAt, acceptedAt, joinMethod, endedAt, endReason, lastActivityAt, revision | Distinct accounts. Partial unique active pair. Index principal/state/expiry and assistant/state. Last activity null until first booking change |
| InvitationSecret | delegationId unique, linkDigest, codeDigest, encryptedCode, generation | Unique digests among outstanding invitations. Remove on consumption or end. Retry code collisions, fail cleanly on exhaustion |
| AssistantPreference | delegationId unique, provider, encrypted destination and auth, destinationRevision, requests, cancellations, reschedules, digest, cursor, lastLocalDate | One optional destination. All four booleans initially true. Use authenticated encryption with instance-managed key and per-record nonce |
| AssistantActivity | delegationId, principalId, assistantId, name snapshots, booking UID, operationId unique, action, source, actorId nullable, channel, occurredAt | Immutable. Index principal/time and booking/time. Preserve snapshots and stable historical IDs independent of account deletion |
| NotificationEvent | eventId, booking UID, request revision, owner, category, occurredAt, minimal protected message snapshot | Unique per committed transition. Index owner/time/id. Never store private conflicts |
| AssistantDelivery | grant, event or digest window, channel, generation, destinationRevision, dueAt, attempts, leaseUntil, status, dedupeKey unique | Index status/dueAt. Unique grant/event/channel or grant/local date. Lifecycle mail uses separate transition keys |
| DecisionToken | tokenDigest unique, delivery, grant, booking UID, request revision, action, generation, resolvedAt | Opaque random token per action and entry. Encrypted retry payload only while needed. Both actions close together |
| AssistantOperation | kind, time, grant and account references, method/source, result, status, elapsedMs, correlationId | Index kind/time. No addresses, answers, raw URLs, codes, tokens or response bodies |
| ConfirmationFact | request ID, principal, requestedAt, confirmedAt, source | One per individual request across all paths, including baseline |
| ClaimAttempt | keyed subject, window, count | Atomic increments and expiry for shared throttling |

## State and transaction rules

- Lock policy for consistent reads, then affected user rows in ID order, grant and booking in a consistent order. Serialize owner capacity checks on the owner row. Count active plus unexpired pending seats. Reject additions at capacity. On claim verify the existing reservation, no net increase, current ceiling, both accounts and pair uniqueness. Reject new levels above ceiling. Effective level is the lesser of saved and current maximum.
- Pending → active by conditional consumption before createdAt + 14 days. Match the current generation under lock. Create preferences, join record and one activation mail intent atomically. Resend rotates both secrets, invalidates old mail jobs and retains expiry. Pending → revoked on cancel or → expired at deadline even before cleanup.
- Active → revoked on removal or → left on departure. Lock or deletion terminates every active relationship on either side and pending invitations owned by that account before account changes commit. Keep terminal records detached from deleted users, erase secrets and preferences, invalidate tokens and cancel jobs. Owner removal queues a distinct one-time removal email exempt from the ended-grant filter. Unlock never reactivates.
- Reauthorize writes inside the transaction. Compare booking owner, current status and expected revision, increment revision on every relevant change including organizer decisions. Only the winner writes activity, updates last activity, resolves sibling tokens and enqueues effects. Use stable operation keys for retries. External sends occur after commit. Recheck eligibility at dispatch under a per-grant dispatch fence shared with termination, bound network time and cancel stale leases. Already transmitted messages cannot be recalled.
- Digest windows use ordered (occurredAt, id) boundaries from activation or last successful cutoff. Claim once per assistant local date per grant at or after 07:00, including catch-up. Advance on success or empty window. Skip muted periods and disabled generations. Recheck selections and destination on retry.
