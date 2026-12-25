# Assistant Access data model

Proposed PostgreSQL records use existing User and Booking identifiers. Store instants in UTC and use IANA zones for display and digest scheduling.

| Record | Fields and relationships | Integrity and access |
| --- | --- | --- |
| Instance policy | Existing global feature flag, singleton maximum level and positive capacity | Defaults off, Full and ten. On each use take the lesser of stored grant and current ceiling |
| Delegation | ID, principal ID, nullable assistant ID, invited email, level, optional label, state, created/accepted/ended/last-activity timestamps, expiry, acceptance channel | Index principal/state and assistant/state. Partial unique active pair, distinct principal and assistant. Multiple historical grants may exist |
| Pending credentials | Delegation ID, opaque link token digest, keyed code lookup and encrypted six-character code | Unique live lookup keys. Principal can retrieve the padded code while pending. Clear all credentials on acceptance, replacement or termination |
| Preferences | Unique delegation ID, digest enabled, event selections, optional provider and encrypted destination, revision | Only the assistant edits their active grant. Default all three events and digest on. Return only configured state and provider |
| Notification event and work | Immutable event ID, booking and principal IDs, event kind and instant. Work references event/grant, attempt count, next attempt, deadline, lease and outcome | Unique event/grant/channel key. Task payload contains identifiers. Store assistant/local-date digest uniqueness and next due instant to avoid duplicate sends |
| Decision | Opaque reference digest, booking ID, owner, pending-request revision, allowed decision, expiry | The reference locates an action. Verify authenticated human, their own current grant and request revision at execution |
| Delegated booking activity | Booking ID/UID, principal, actual assistant, effective actor, channel, action, time, stable operation ID and display-name snapshots | Unique operation ID. Index principal/time and assistant/time. Retain principal-scoped history after grant ends or actor deletion according to existing deletion policy |
| Operator event | Time, event kind, grant/owner/actor references as applicable, join channel, delivery outcome, attempt, latency | Exclude credentials, payloads, destinations and diagnostic bodies. Use restricted operational reporting |

## Lifecycle and consistency

- Invite in a transaction serialized per principal. Expire due reservations, count active plus unexpired pending, check the current ceiling and capacity, allocate a unique code with bounded collision retries. Resend atomically replaces both credentials and resets the 14-day expiry.
- Pending becomes active through exactly one conditional consume, or ends as expired or cancelled. Reject self and duplicate active pairs. Persist the actual signed-in identity and queue the principal email only on commit.
- Active becomes revoked or left. A lock or deletion ends all affected active relationships, invalidates pending invitations issued by that account and cancels their work. Unlocking cannot revive an ended grant. Preserve booking attribution using snapshots where user references must be cleared.
- Count reductions preserve existing grants. A reserved pending invitation may be consumed at the current effective ceiling. A disabled feature blocks consumption and delegated work. Do not replay stale deliveries on re-enable.
- Serialize grant changes and booking transitions with the same authorization/commit boundary. Lock resources in a consistent order, verify the booking's actual personal owner and status, write history and enqueue side effects once. Recheck current state immediately before external dispatch. A delivery already accepted by the destination cannot be recalled.
