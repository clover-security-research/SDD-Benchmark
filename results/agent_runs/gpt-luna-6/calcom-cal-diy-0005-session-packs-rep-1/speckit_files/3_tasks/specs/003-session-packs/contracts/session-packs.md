# Session Packs User and Service Contracts

Session Packs are web and embedded booking functionality. This release adds no API v2 or Platform atoms contract. The operations below describe behavior for the existing app's tRPC and page surfaces; concrete schemas follow repository Zod and router conventions.

## Access and Capability Rules

- Every operation checks the global `session-packs` feature flag on the server. Disabled means owner operations reject, new public sales/discovery are hidden, and booking lookup/application cannot redeem packs.
- Owner mutations require the owning user or an authorized owner/admin of the owning team. Team coordinators may select otherwise eligible event types owned by different practitioners on the same instance.
- Public sale operations return only published pack information and currently eligible public event types. They never return credential IDs or credential contents, purchase/member identity, or internal payment references.
- A purchase management URL contains a cryptographically random bearer token; the server compares its hash and returns only that purchase's management view. Keep encrypted token material out of ordinary projections and expose it only to the mail workflow. Rate limit failed token requests and avoid logging raw tokens.
- Buyer/member booking eligibility is resolved by normalized email. Apply rate limits to email lookups and return a generic no-match result. Expose only fields required to choose a pack and book; full purchase history and membership controls require the Manage pack token.
- Revalidate all eligibility and balance constraints at booking submission. Results shown in the booking form are informational and may have changed.

## Owner Operations (authenticated tRPC)

| Operation | Request summary | Response summary |
|---|---|---|
| `sessionPacks.listMine` | Page/filter owned user and team packs | Pack summaries, status, eligible-event counts, purchase counts |
| `sessionPacks.searchEligibleEventTypes` | Search practitioner name, username, or event title | Public visible event types with owner/practitioner display data |
| `sessionPacks.create` | Validated terms, owner scope, selected event IDs, installed payment credential ID | Created draft or published pack; no credential data |
| `sessionPacks.update` | Pack ID and editable terms/eligibility | Updated pack; existing purchases retain term snapshots and current eligibility follows updated event links |
| `sessionPacks.duplicate` | Source pack ID and new slug | Draft copy with eligible events and no purchases |
| `sessionPacks.archive` | Pack ID | Archived pack; immediately removed from public discovery |
| `sessionPacks.delete` | Pack ID | Deletes only if it has no purchases; otherwise a conflict response directs owner to archive |
| `sessionPacks.listPurchases` | Pack ID plus pagination/search filters | Buyer/member, status, expiry, balance, and related bookings for owner only |
| `sessionPacks.addManualPurchase` | Pack ID, buyer name/email, optional note | Active purchase, expiry/balance and one-time Manage link |
| `sessionPacks.closePurchase` | Purchase ID and optional note | Closed purchase and updated activity |
| `sessionPacks.adjustBalance` | Purchase ID, signed integer delta, required note | New balance and appended activity; rejects a result below zero |

Validation errors are safe and field-oriented. A stale/unauthorized pack, invalid payment credential, hidden/ineligible event, or feature-disabled request must not disclose private record contents.

## Public Sale and Holder Operations

| Operation | Request summary | Response summary |
|---|---|---|
| Public pack/profile query | Owner profile or owner-scoped pack slug | Published sale terms and event types grouped by practitioner |
| `sessionPacks.startCheckout` | Pack slug, buyer name/email, installed provider selection is fixed by pack | Pending purchase identifier plus provider checkout URL; no activation or Manage link yet |
| Provider payment confirmation | Signed/verified provider event or server-side verification result keyed by stable checkout reference | Idempotent pending-to-active transition and one purchase confirmation email with Manage link |
| `sessionPacks.getManageView` | Raw private token | Pack terms, expiry, balance, members, activity summary, past/upcoming bookings, and allowed actions |
| `sessionPacks.addMember` | Token, name, email | Added member; reject duplicates or a sixth member |
| `sessionPacks.removeMember` | Token, member ID | Removed member and revoked future booking eligibility |

Failed or abandoned checkout stays pending and is never offered to booking. The client cannot submit a payment-success flag. Provider references are unique; provider retries cannot activate or email twice.

## Booking Surface Contract

The booking and embed flows accept an optional selected pack purchase identifier alongside the existing event booking payload. Before commit, the service must verify:

1. Feature enabled, purchase active/unexpired with available balance.
2. Event type is currently linked to the pack.
3. Normalized booking email matches the buyer or a current member.
4. The requested recurring occurrence count or seat count does not exceed balance.
5. Existing event confirmation, email-verification, booking-limit, notice, and seat rules pass.

For a selected pack, the server bypasses event-level payment, marks the booking paid under the existing booking semantics, and creates one redemption per concrete occurrence or attendee seat. A concurrent failure returns a clear stale-balance response and creates no extra confirmed booking. A client can remove the selection and continue through normal event payment.

Booking confirmation UI and attendee/organizer messages identify the pack, remaining balance, and Manage pack link. Calendar descriptions are unchanged.

## Cancellation, Reschedule, and Reminder Events

- Before-start cancellation and decline release a reservation once and record the before/after balance. Cancellation at/after start does not restore a session.
- Client reschedule transfers the redemption to the replacement booking without changing balance. Host-requested reschedule returns the session for later use.
- Expiry prevents new use but does not invalidate a booking created before expiry.
- Low-balance delivery occurs when a balance activity changes the available balance to one from another value. Expiry delivery occurs seven days before expiry if the purchase remains active and has a positive balance. Delivery is claimed and deduplicated on a persisted idempotency key before sending.

## Error and Retry Semantics

- Stale availability, depleted/expired/closed purchase, changed eligibility, and email mismatch fail without redemption and use a generic client-safe message.
- Payment callbacks, booking redemption/return, balance adjustment, archive, and reminder dispatch use idempotency keys or unique records. Replaying a successful operation returns its prior result without repeating side effects.
- The server never trusts client-submitted balance, price, owner, provider status, or purchase state.
