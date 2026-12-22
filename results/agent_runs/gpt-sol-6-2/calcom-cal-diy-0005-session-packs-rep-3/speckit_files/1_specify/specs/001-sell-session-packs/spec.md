# Feature Specification: Session Packs

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved Session Packs PRD, updated 2026-12-07.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and sell a pack (Priority: P1)

A host publishes prepaid sessions using a payment app they already use.

**Why this priority** — Hosts can collect payment and issue passes in Cal.diy.

**Independent Test** — Publish a pack, buy it as a guest and open the purchase confirmation.

**Acceptance Scenarios**

1. **Given** a host with an installed payment app, **when** they save a valid pack, **then** clients can find it on the public profile and see covered events grouped by instructor on the sales page.
2. **Given** a client enters their name and email, **when** their payment succeeds, **then** the owner receives the sale in their payment account and the buyer receives one active pack and its management link.
3. **Given** a pack has purchases, **when** the owner archives it, **then** it disappears from public sales immediately and its existing purchases remain usable.

### User Story 2 - Book with prepaid sessions (Priority: P1)

A buyer or member uses their email to book on the web or in an embed.

**Why this priority** — Clients can spend prepaid sessions in the regular booking flow.

**Independent Test** — Book a covered paid event with an active purchase and compare the balance and booking receipt.

**Acceptance Scenarios**

1. **Given** multiple eligible packs, **when** the client establishes control of their email, **then** the Booker selects the pack expiring first and shows the balance, expiry and upcoming sessions. The client can switch packs or use regular checkout.
2. **Given** an eligible pack is selected, **when** the client submits, **then** the booking incurs no additional charge, retains the event's confirmation rules and shows the pack name and updated balance.
3. **Given** one session remains, **when** two clients try to spend it simultaneously, **then** at most one booking is accepted using the pack.
4. **Given** a client is booking a series or several seats, **when** the requested units exceed the balance, **then** the Booker caps the series and the system rejects a submission that would exceed the balance.

### User Story 3 - Sell across a practice (Priority: P2)

A coordinator sells one pack that covers multiple instructors on the instance.

**Why this priority** — Practices can sell and administer a shared pass centrally.

**Independent Test** — Use a coordinator with no event types of their own and book covered appointments with two instructors.

**Acceptance Scenarios**

1. **Given** public and hidden event types, **when** the coordinator searches by instructor name, username or event title, **then** only public event types appear. Adding a public event makes it eligible for existing holders immediately.
2. **Given** a booking with another instructor, **when** that instructor opens Bookings, **then** they see the pack payment label and retain their normal booking controls. Holder records are available only to the pack owner.

### User Story 4 - Share and manage a purchase (Priority: P2)

A buyer manages their balance and shares it with family members. The pack owner can administer purchases.

**Why this priority** — Shared passes and offline sales work without a spreadsheet.

**Independent Test** — Manually issue a pack, add and remove a member, adjust the balance and close the purchase.

**Acceptance Scenarios**

1. **Given** an offline sale, **when** the owner adds the holder, **then** the purchase becomes active immediately and appears with balance, expiry, status, members and redemption history.
2. **Given** a verified buyer, **when** they add a member, **then** that member can view and spend the shared balance using their verified email without receiving an invitation email. Removing them revokes future access.
3. **Given** a verified member or a guest on a booking, **when** they try to change membership, **then** access is denied.
4. **Given** an owner adjusts a purchase with a note or closes it, **when** the purchase is viewed or used again, **then** the updated balance or closure is reflected and the action is auditable.

### User Story 5 - Move or cancel a booking (Priority: P2)

Attendees and hosts use the existing booking controls while keeping the pack balance accurate.

**Why this priority** — Clients retain the value of sessions when plans change.

**Independent Test** — Reschedule a pack booking, cancel its replacement and compare the balance after each action.

**Acceptance Scenarios**

1. **Given** a pack booking, **when** it is directly rescheduled, **then** its replacement remains paid and the balance stays the same.
2. **Given** a valid cancellation or host request to reschedule, **when** the action succeeds, **then** exactly one session per redeemed unit is restored, even if the action is repeated.
3. **Given** a purchase expires, **when** the client checks existing upcoming bookings, **then** they remain in place.

### Edge Cases

- Failed, abandoned or delayed checkout grants no spending rights until payment succeeds. Repeated success reports activate the same purchase and send only one confirmation.
- Concurrent checkouts must honor the purchase limit. A pending checkout counts toward the limit until it succeeds or can no longer succeed.
- A stale selection, including after expiry, closure, removal of eligibility or another redemption, must fail without charging the client or creating a pack-funded booking.
- Failed booking creation releases any held sessions. A failure to finish redemption bookkeeping after booking acceptance must leave those sessions unavailable and be retried without double counting.
- A reschedule transfers the original entitlement. Only a cancellation of the current booking in the chain restores it. Returned sessions on expired or closed purchases do not reopen them.
- If a covered event becomes hidden or is deleted, it is unavailable for new pack bookings. If no covered event remains available, pause sales until the owner restores coverage.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Owners MUST be able to create, edit, duplicate, archive and delete definitions from **Packs**. Deletion requires zero purchase records. Duplication creates a separate pack with a distinct slug and no purchase history.
- **FR-002** — A definition MUST have an owner-unique slug, title, optional description, 1–100 sessions, positive price in the currency's smallest unit, currency, installed payment app, validity of 30–730 days or no expiry, at least one eligible event and an optional positive purchase limit per email.
- **FR-003** — Owners MUST be able to search public event types across the instance by host name, username or event title. Coverage edits apply immediately to existing purchases. The sales page MUST group covered event types by host and show each host's name and avatar.
- **FR-004** — A saleable pack MUST have a public page at `/<username>/packs/<pack-slug>` and appear in the profile's **Packs** tab. The tab appears while there is at least one saleable pack.
- **FR-005** — Checkout MUST collect buyer name and email, enforce the purchase limit and use the pack owner's selected payment account. Purchases remain pending until successful payment, then activate once, set expiry from activation and send confirmation. Owners MUST also be able to issue immediately active purchases with **Add holder**.
- **FR-006** — **Manage pack** at `/packs/m/<code>` MUST use an unguessable purchase-specific link and enforce email ownership. It MUST show pack details, balance, expiry, members, past and upcoming sessions and eligible event types with **Book with this pack** preselected when available. Booking links MUST respect the attendee's and organizer's existing access rights.
- **FR-007** — The web and embedded Booker MUST begin lookup when the email is valid, limit repeated attempts and disclose pack information only after email ownership is established. It MUST show active, unexpired buyer and member purchases across the instance, with covered purchases first, including pack title, owner, total and used sessions, expiry and upcoming booking times, event titles, hosts and authorized booking links.
- **FR-008** — When at least one purchase can fund the current booking, **Your sessions** MUST offer eligible packs and select the one expiring first, with no-expiry packs last. The client MUST be able to select another or use normal checkout. When a pack is selected, show **Book with pack** and hide the regular price and payment step.
- **FR-009** — At submission, the system MUST verify the client's email and access to an active, unexpired purchase, current coverage and sufficient available sessions. An invalid selection MUST be refused with “This pack can't be used for this booking.”
- **FR-010** — A pack booking MUST be recorded as paid and skip the regular payment and charge regardless of the covered event's price, duration or host. Existing confirmation, email verification, limits, minimum notice and seat rules MUST still apply. The confirmation screen and host Bookings list MUST identify pack payment, and the confirmation screen MUST show the remaining balance.
- **FR-011** — The system MUST secure enough sessions before accepting a pack booking, including simultaneous submissions. Final redemption accounting MUST be recoverable after acceptance without blocking confirmation or charging the same session twice. Each occurrence and each seat in an occurrence MUST use one session. The Booker MUST cap recurrence at the affordable number of occurrences.
- **FR-012** — Cancellation through any normal cancellation path, including host **Request reschedule**, MUST restore the sessions consumed by the cancelled booking once. The existing cancellation deadline applies. Direct rescheduling MUST preserve paid status and retain the original debit, with linked redemption history for the replacement.
- **FR-013** — Expiry and closure MUST block new bookings while leaving existing bookings intact.
- **FR-014** — Buyers MUST be able to add and remove members by name and unique email, up to five members per purchase. Membership changes require buyer access. Members share the balance and can view the pack and book. A booking guest gains no pack access from attendance. Adding a member MUST send no email.
- **FR-015** — **Holders** MUST be accessible only to the owner and MUST show buyer name and email, members, used and remaining sessions, expiry, status and all redemptions with their bookings. The owner MUST be able to close a purchase and adjust its session allocation with a required note.
- **FR-016** — The purchase email MUST include pack details, sessions, expiry and a management link. Attendee and organizer booking emails MUST substitute a **Paid with pack** block for the payment block, showing title and remaining sessions. The attendee receives the management link. The organizer receives it only when independently entitled to manage the purchase.
- **FR-017** — Send the buyer **Pack running low** when an active pack drops to one available session and **Pack expiring** seven days before expiry if an active pack has sessions left.
- **FR-018** — Instance admins MUST control availability with the `session-packs` feature flag in Admin Features. The beta default is off, with partner opt-in from 2027-02-22. The v6.5 GA default is on from 2027-04-12. When enabled, users with installed payment apps see **Packs**. Existing accounts and bookings require no conversion.
- **FR-019** — Audit purchases, redemptions, returns, carry-overs, adjustments and closures with the actor, purchase reference, relevant booking reference and before/after usage. Record adjustment notes.
- **FR-020** — Measure packs created, purchases per pack, share of covered bookings paid by pack, purchase-to-first-booking time and sessions expired unused. Existing booking-created notifications to integrations MUST identify the associated purchase. No new integration event types are required.

### Key Entities *(include if feature involves data)*

- **Session pack** — An owner's saleable definition with terms, payment app, publication state and current event-type coverage.
- **Pack purchase** — A buyer's shared session allocation with payment state, remaining balance, expiry and management link. Its initial allocation is fixed at purchase.
- **Pack member** — A named person the buyer authorizes to view and spend the purchase by email.
- **Redemption** — The sessions associated with a booking, their return state and any carry-over history.
- **Pack audit entry** — A record of a purchase or balance-related action and its actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of representative hosts with a configured payment app publish their first pack and reach a sale-ready page within five minutes in usability testing.
- **SC-002** — At least 90% of verified buyers and members complete their first eligible pack booking unaided in both web and embedded tests, with no account creation, pack code or second payment. At least 80% rate it as easy as a free booking.
- **SC-003** — At least 95% of eligible lookups show the panel within two seconds of a valid email entry in a verified session under representative beta traffic.
- **SC-004** — Across concurrent, recurring and seated booking tests, zero purchases accept more sessions than available. Repeated cancellations and reschedules leave the expected balance in every tested case.
- **SC-005** — A practice can sell one pack and book covered events with all six instructors in the design-partner scenario. Every instructor sees their own booking and zero unauthorized instructors can view the pack's holder records.
- **SC-006** — In access tests, an unverified email, a removed member and a booking guest each yield zero unauthorized disclosures or redemptions.

## Assumptions

- The first release covers the web app and embed. Subscriptions, partial provider refunds, gift cards, cash balances, API v2 and Platform atoms are outside scope. Owners handle refunds in their provider dashboard and close the purchase in Cal.diy.
- Launch sales omit coupons, organizer calendar descriptions omit pack details, archive removes public listings immediately and all members draw from one shared balance without individual caps.
- Email text alone would expose pack and appointment details and allow spending by impersonation. Reuse verified email in the current session when available. Otherwise establish control through an email link that returns the client to the same flow without requiring an account or typed code. The management link locates the purchase. Verified members can also open the purchase from their Booker panel. Only the verified buyer can change membership. Shared history exposes booking links only to people authorized for those bookings.
- Compare emails case-insensitively after trimming surrounding whitespace. A buyer cannot add their own email as a member. Resolve equal expiry dates by oldest purchase first.
- Snapshot price, currency, session allocation and validity at checkout or manual issuance. Apply validity from successful activation, using elapsed days. Count pending payable, active and closed purchases toward a lifetime per-email limit, including manually issued purchases. A sale already in checkout can complete after archival.
- Manual issuance sends the buyer the same confirmation as online activation. Administrative adjustments change the allocation and cannot reduce it below consumed and held sessions. They may exceed the original definition's 100-session limit. Direct reschedules preserve the original entitlement even after closure, expiry or coverage changes, subject to existing reschedule rules.
- Recurring pack submissions require enough sessions for the requested series before acceptance. If normal booking rules prevent an occurrence from being created, only successful bookings consume sessions. Seated cancellations restore only the seats actually cancelled.
- Low-balance email sends once per purchase on a transition from more than one session to one. The expiry reminder sends once and applies only to purchases that expire.
- The schedule retains the 2026-12-18 foundation milestone, 2027-01-14 partner review and 2027-01-29 Booker, embed and email milestone. Existing payment apps must support purchase confirmation, and existing booking and email capabilities are dependencies. The usability and lookup thresholds are proposed acceptance targets.
