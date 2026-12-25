# Assistant Access data model

Proposed PostgreSQL records extend the existing User, Booking and Feature models. Persist UTC instants and use each user's IANA zone for local-day calculations.

| Record | Fields, relationships and invariants |
| --- | --- |
| Instance policy | Singleton key, maximum level (default Full), positive slot limit (default 10). Read alongside the global flag. Effective level is the lower of grant and current policy. |
| Delegation | ID, principal ID, nullable assistant ID, invited email, optional label, level, status, invited/accepted/expiry/ended/last-activity timestamps and end reason. An active pair must contain distinct live users. Partial unique index on active principal/assistant; indexes on principal/status and assistant/status. |
| Pending credentials | Grant ID, random link-token digest, keyed six-digit-code digest, encrypted display code and expiry. Unique live lookup keys, regenerate on collision. Treat codes as strings. Rotate both credentials on resend and erase on termination or claim. |
| Preferences | Unique grant ID, digest enabled (true), three event category toggles (all true), nullable provider and encrypted destination/configuration. One assistant can set different preferences for every principal. |
| Notification event and delivery | Stable event ID, booking UID, owner, category and occurrence time. Delivery has grant ID, channel, status, attempt count, next attempt, lease expiry, response status and elapsed time. Unique event/grant/channel. Group digest items by assistant and local date with a unique send ledger. |
| Notification decision | Opaque random token digest bound to grant, booking UID, pending request version, source and a single allowed action. Invalidate siblings after resolution. Rotate authority when a new confirmation cycle starts. |
| Delegated booking activity | Operation ID (unique), booking UID, immutable principal and assistant identity snapshots where known, actor, source, action, reason as appropriate and timestamp. Index principal/time and booking UID/time. Retain rows after grant termination or account deletion according to existing data retention rules. |
| Lifecycle/operational events | Timestamp, operation ID, grant reference, acceptance method, source, outcome, response status and latency as applicable. Exclude destination secrets, codes, tokens and response bodies. |

## Transitions and consistency

- Create pending under a principal-scoped lock. Expire overdue invitations before counting pending plus active slots. Resend renews the same reservation for 14 days. Reducing the count blocks new reservations while at or above capacity.
- Lock and validate the invitation for either claim method. In one transaction verify both users, feature and non-self/nonduplicate pair, consume credentials, bind the session actor, create preferences and enqueue the principal notice. Failure rolls back the entire claim.
- Cancelled pending and removed active records become revoked with an end reason. Leaving becomes left. Unclaimed overdue becomes expired. Lock or deletion of either linked account ends current grants and clears credentials atomically, including pending invitations owned by that principal. Use nullable historical references or tombstones for deletion. A later unlock or rejoin requires a fresh grant.
- Disabling suspends live grants. Check current policy, grant and users inside the protected mutation, coordinating writes with revocation through consistent row locking. A stale tab cannot reuse old authorization. Cancel stale queued events on disable so re-enabling cannot replay suspended traffic.
- For competing decisions condition the write on owner, booking version and pending state. Commit one activity and one outbox intent for the winning operation. Process side effects with stable operation keys. Dispatch workers serialize eligibility and handoff with grant invalidation; an external request already handed off cannot be recalled.
