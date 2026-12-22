# Assistant Access data model

The names below are proposed Prisma models. Identity, booking ownership, account status and timezone come from the existing User and Booking records.

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| Instance policy | Singleton with enabled, maxLevel and maxActiveAssistants | Defaults to disabled, Full and 10. Maximum count is a nonnegative integer. Effective level is the lower of stored grant and current ceiling. |
| Invitation | ID, principal ID, intended normalized email, requested level, label, generation, link digest, keyed code digest, expiry, state, claimant ID, claim method and lifecycle timestamps | A six-digit code is scoped to the invitation and generation. Sign-in and rate limits apply to redemption. Resend rotates both credentials and clears any claim. |
| Delegation | ID, unique originating invitation ID, principal ID, assistant ID, granted level, label, activatedAt, lastActivityAt, endedAt and endReason | Active uniqueness per principal and assistant. Both accounts must be eligible and distinct. Ended relationships are terminal. |
| Notification preferences | Unique delegation ID, optional approved destination ID, enabled chat, enabled digest, selected events | Digest and all three events start enabled. Chat starts unset. Only the assistant can edit their preferences. |
| Approved destination | Provider, admin-approved endpoint and network scope, encrypted URL or secret configuration, enabled state | Endpoints and destination credentials are server-only. Disablement applies to every attempt. |
| Delivery record | Event or digest identity, delegation ID, channel, due time, attempts, status, deadline, lease and idempotency key | Unique per event, delegation and channel. Digest key includes assistant local date. Resolve current access and preferences before rendering or sending. |
| Delegated activity | Booking identity, principal and actor IDs, display-name snapshots, action, origin, occurredAt and booking history reference | Attribute at commit time. Keep historical attribution after removal or deletion. Principal-visible activity is filtered to the preceding 90 days. |

## Lifecycle

- Invitation states are pending, awaiting approval, consumed, canceled and expired. A matching verified email link consumes a pending invitation and creates a delegation. A code or alternate account claim moves it to awaiting approval for that specific account. Approval consumes it. Cancel and expiry terminate pending or claimed invitations. Expiry uses the server clock even before cleanup.
- Activation serializes against resend, cancel, approval and other activations for the same principal. It checks current policy, invitation generation, both accounts, active pair uniqueness and count before consuming the invitation in the same transaction.
- An active delegation ends through removal, leaving, locking or deletion. Unlocking requires a new invitation. Disabling the feature suspends authorization and delivery across active relationships. Over-count relationships remain active when the count limit drops. The level ceiling applies at authorization time.
- Commit a delegated booking transition, attribution and durable event intent together when supported by the booking path. Reuse existing booking history where available. Use a shared event identity where multiple entry points report the same transition. The losing stale request returns the current state.
- Persist acting-as selection as an opaque delegation reference scoped to the authenticated web session. Resolve policy and relationship from storage at every protected boundary. An ended relationship invalidates the selection.
