# Feature Specification: Session Packs

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Approved Session Packs PRD, updated 2026-12-07.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and sell a pack (Priority: P1)

A host sells prepaid sessions from their public profile using an installed payment app.

**Why this priority** — Sales fund the sessions clients will book.

**Independent Test** — Publish a pack with a paid event type and complete checkout with a test buyer.

**Acceptance Scenarios**

1. **Given** a host with an installed payment app, **when** they publish a valid pack, **then** the profile shows a Packs tab and links to the sales page with price, terms and eligible events grouped by host with names and avatars.
2. **Given** a buyer who enters their name and email, **when** checkout starts and payment later succeeds, **then** the pending purchase activates once, its validity starts at activation, and the buyer receives a purchase confirmation with a Manage pack link.
3. **Given** a pack with a purchase, **when** the owner archives it, **then** public sales cease immediately and existing eligible purchases remain usable.

### User Story 2 - Book a prepaid session (Priority: P1)

A verified buyer or member books a covered event from the web Booker or embed and uses their balance.

**Why this priority** — Clients can use sessions without an account, a redemption code or another payment.

**Independent Test** — Book a paid event using one session from a seeded active purchase in each surface.

**Acceptance Scenarios**

1. **Given** a verified email with multiple eligible purchases, **when** the Booker shows Your sessions, **then** it lists upcoming sessions and preselects the eligible purchase expiring first. Choosing another eligible purchase updates the selection, and clearing it restores ordinary booking.
2. **Given** a valid selection, **when** the booking succeeds, **then** one session per occurrence or seat is used, the booking is paid, and the confirmation shows the pack title and updated balance.
3. **Given** one remaining session, **when** two otherwise valid requests compete for it, **then** at most one succeeds with the pack and the other receives the pack rejection message.
4. **Given** an email the visitor has yet to verify, **when** they enter it or submit a purchase identifier, **then** they receive neither pack details nor a pack-paid booking.

### User Story 3 - Sell a practice-wide pack (Priority: P2)

A coordinator sells a pack that covers public event types owned by multiple practitioners.

**Why this priority** — A practice can share one balance across practitioners.

**Independent Test** — Use a coordinator with no event types and two practitioners with public events.

**Acceptance Scenarios**

1. **Given** the coordinator owns the pack, **when** they search by practitioner name, username or event title, **then** they can select public events across the instance and hidden events are excluded.
2. **Given** an active purchase, **when** the coordinator adds another event to coverage, **then** that purchase can immediately book the new event and its practitioner sees the booking labelled Paid with pack. Holder records remain available to the pack owner.

### User Story 4 - Share and manage a purchase (Priority: P2)

A buyer checks their balance and shares it with up to five members. The pack owner handles offline sales and balance corrections.

**Why this priority** — Households and practices can manage the same balance without spreadsheets.

**Independent Test** — Manually activate a purchase, add a member, make a booking as that member, and review and close the purchase.

**Acceptance Scenarios**

1. **Given** a manually paid purchase, **when** the pack owner adds the holder, **then** the purchase is active immediately and the buyer receives access to Manage pack.
2. **Given** a buyer who adds a member, **when** that member verifies their own email, **then** they can view the purchase and use its balance. Membership changes send no member email, and only the buyer can change membership.
3. **Given** a purchase with booking history, **when** the pack owner records a balance correction with a note and then closes it, **then** both changes are auditable and the purchase stops accepting new bookings.

### User Story 5 - Move, cancel or repeat sessions (Priority: P2)

Clients manage pack bookings using the existing booking controls, including recurring lessons.

**Why this priority** — Appointment changes preserve the value already purchased.

**Independent Test** — Book a recurring series from a seeded balance, reschedule one occurrence, cancel one and request reschedule for another.

**Acceptance Scenarios**

1. **Given** three sessions left, **when** the client selects a weekly series, **then** the Booker caps it at three and consumes one session per successfully booked occurrence.
2. **Given** a pack booking, **when** it is rescheduled directly, **then** the replacement remains paid and the balance is unchanged. A subsequent cancellation returns the session once.
3. **Given** a pack booking, **when** the host requests a reschedule, **then** the original session returns to the purchase and the client can make a new booking if the purchase remains eligible.
4. **Given** an upcoming booking at purchase expiry, **when** the purchase expires, **then** the booking remains in place.

### Edge Cases

- Email case and surrounding whitespace do not affect matching. Duplicate member emails and the buyer's own email do not count as additional members. Booking guests acquire no pack access.
- A pending, closed, expired, exhausted or uncovered purchase cannot fund a new booking. A stale selection or removed membership triggers the same eligibility error and lets the client choose again.
- A request for more seats or occurrences than the current balance allows must be rejected before creation. If normal scheduling fails partway through a series, only successfully created occurrences consume sessions.
- Repeated payment notifications, booking retries, cancellations and reschedules must not duplicate activation, consume extra sessions, or return the same session twice.
- Archiving during checkout stops new checkouts. A previously initiated checkout can activate on valid payment confirmation.
- Cancellation after expiry or closure restores the session to the recorded balance while the purchase remains ineligible for new bookings.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001.** Pack owners MUST be able to create, edit, duplicate, archive and delete their definitions in Packs. A duplicate starts as an unpublished copy with its own slug. Deletion requires zero purchases, including pending ones. Archiving immediately removes the pack from public discovery and prevents new sales.
- **FR-002.** Each pack MUST have a title, a slug unique to its owner, 1–100 sessions, a positive price in the currency's smallest unit, a currency, validity of 30–730 days or no expiry, one of the owner's installed payment apps, and at least one covered event type. Description and a positive whole-number purchase limit per email are optional.
- **FR-003.** The coverage picker MUST reuse the familiar event picker experience and search profile-visible event types across the instance by host name, username or event title. Coverage MUST track specific events and additions or removals MUST apply immediately to existing purchases. Previously booked sessions remain valid.
- **FR-004.** A published pack MUST be available at `/<username>/packs/<pack-slug>` and through the owner's public Packs tab. The sales page MUST show price, session count, validity and covered events grouped by host with each host's name and avatar.
- **FR-005.** Checkout MUST collect name and email, create a pending purchase and charge through the selected installed payment app, with revenue going to the owner's account. The purchase MUST activate only after confirmed payment, with a purchase confirmation screen and one buyer email per successful purchase. Failed or abandoned checkout grants no sessions.
- **FR-006.** The owner MUST be able to add a holder manually for an offline payment. Manual purchases activate immediately. Each purchase starts with the purchased session count and validity terms. The expiry clock starts at activation and later pack edits leave those purchased terms intact.
- **FR-007.** Buyers and members MUST be able to use the Manage pack page at `/packs/m/<code>` after proving email ownership or following a valid email-delivered link scoped to their role. It MUST show pack details, sessions remaining, expiry, members, linked past and upcoming sessions, and covered events with a Book with this pack action that preselects the purchase.
- **FR-008.** The system MUST match normalized buyer and member emails across the instance and protect lookup from abuse. Before proof of email ownership, lookup MUST disclose no pack existence, balance, booking details or booking links. Verified clients MUST see their active, unexpired purchases with covered purchases first, including pack title, owner name, total and used sessions, expiry and upcoming sessions with start time, event title, host name and booking link.
- **FR-009.** The web and embedded Booker MUST refresh pack eligibility after a valid email changes, clear previous selections when the identity changes, and display Your sessions when at least one usable pack covers the event. It MUST default to the eligible pack expiring first, offer other eligible packs, and allow the client to opt out. The selected pack hides the event price and payment step and changes the action to Book with pack.
- **FR-010.** On submission the system MUST enforce verified buyer or member identity, active status, expiry, event coverage and sufficient balance for the requested sessions. Failed checks MUST refuse the pack booking with “This pack can't be used for this booking.” A successful pack booking is marked paid with no separate payment or additional charge, regardless of event price, duration or host.
- **FR-011.** Capacity MUST be guaranteed before a pack booking can succeed, including concurrent requests, retries, recurring bookings and seats. A failed booking releases any capacity assigned to it. After booking creation, redemption recording and balance updates MUST recover from transient failures without reversing or failing an already accepted booking or permitting spending beyond capacity. User-facing remaining balances MUST account for accepted bookings even while bookkeeping is pending.
- **FR-012.** Each successfully booked recurring occurrence and each seat MUST consume one session. The Booker MUST cap recurring occurrences at the remaining sessions. Existing confirmation, email verification, booking limits, minimum notice and seat rules MUST continue to apply.
- **FR-013.** Cancellation up to the start time by a client or host, including any equivalent cancellation flow, MUST return the session once and retain a returned redemption record. Host Request reschedule MUST return the session in the same way. A direct reschedule MUST carry the redemption to the replacement paid booking without another debit and preserve its history. Only the current booking in a reschedule chain can return the session. Expiry MUST leave upcoming bookings intact.
- **FR-014.** A buyer MUST be able to add or remove up to five distinct members by name and email. Members MAY view and book with the shared balance while their membership is active. The system MUST send no membership notification emails. Booking access outside the pack follows existing host and attendee permissions.
- **FR-015.** Owners MUST be able to inspect their purchases in Packs → Holders, including buyer details, members, sessions used and remaining, expiry, status and all linked redemptions. They MUST be able to close a purchase to further spending or adjust remaining sessions with a mandatory note. Adjustments cannot reduce the balance below zero. Practitioners see their own bookings labelled Paid with pack and retain ordinary booking controls.
- **FR-016.** Purchase emails MUST include the pack, purchased sessions, expiry and Manage pack link. Attendee and organizer booking emails MUST replace the payment block with the pack title and post-booking remaining balance. Authorized attendee recipients MUST receive their own Manage pack access link. Other recipients MUST receive no access credential.
- **FR-017.** The buyer MUST receive Pack running low when a redemption reduces the balance to one and Pack expiring seven days before expiry when an active purchase has sessions left. Retries MUST avoid duplicate notifications for the same qualifying event.
- **FR-018.** Instance admins MUST control the session-packs feature flag in Admin → Features. It defaults off in beta and on at v6.5 GA. With the feature enabled, every host with an installed payment app sees Packs without per-user configuration. Existing bookings and purchases need no backfill.
- **FR-019.** The system MUST track packs created, purchases per pack, percentage of bookings on covered events paid with a pack, elapsed time from purchase to first booking, and unused sessions at expiry. Audit history MUST capture purchase, redemption, return, carry-over, manual adjustment and closure, with actor, purchase, related booking if applicable, and used-session counts before and after. Existing booking-created webhook notifications MUST identify the purchase for pack bookings. The webhook event catalog stays the same.

### Key Entities *(include if feature involves data)*

- **Session pack** — Owner's prepaid offer with public slug, terms, payment app, sale status and optional per-email purchase limit.
- **Event coverage** — Current association between a pack and a specific event type, potentially owned by another practitioner.
- **Purchase** — Buyer's balance and purchased terms, linked to an offer and optionally to a provider payment. Its status is pending payment, active or closed, with expiry derived from its validity.
- **Member** — Named email with access to a shared purchase, subject to buyer-controlled membership.
- **Redemption** — Session use linked to a booking or seat, including return state and carry-over history.
- **Audit entry** — Record of a purchase or balance action with the actor, related records and balance history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001.** At least 90% of beta hosts with an installed payment app publish a purchasable pack in under five minutes on their first attempt.
- **SC-002.** At least 90% of verified buyers and members in usability testing complete a first pack booking unaided, with zero account creation, redemption code entry or additional payment.
- **SC-003.** Across 100 simultaneous attempts for one remaining session on otherwise available slots, exactly one booking is accepted with the pack. Replaying the winning request and its cancellation leaves one session restored.
- **SC-004.** A single purchase can fund one eligible booking with each of six practitioners, and each practitioner can manage their own booking.
- **SC-005.** In acceptance testing, 100% of successful direct reschedules preserve the balance, every eligible cancellation restores the appropriate sessions once, and expiry leaves all previously booked upcoming sessions in place.
- **SC-006.** At least 90% of verified participants in beta usability testing can find their remaining balance and next booked session from the Booker or Manage pack within 30 seconds.

## Assumptions

- Launch scope is web and embed. Subscriptions, recurring billing, gift cards, general cash balances, automated partial refunds, API v2 and Platform atoms are outside v1. For refunds, owners use the provider dashboard and close the purchase in Cal.diy.
- Coupons and per-member caps are deferred. Members share the full remaining balance. Paid with pack appears in Cal.diy and booking emails. External organizer calendar descriptions use the existing format. Archived packs disappear from public listings immediately.
- Where the PRD's email-only lookup and shared manage-link descriptions conflict with buyer and member privacy, proof of email ownership is required for disclosure and spending. Use an account-free email challenge or a still-valid prior verification for the same address. The buyer's manage link authorizes only the buyer role, with member access scoped to the member and revoked on removal. Link credentials are unguessable and bypass repeated prompts for their authorized recipient. Additional event-specific verification still applies.
- Where the PRD's post-booking bookkeeping conflicts with the no-overspend goal, available capacity is guaranteed before acceptance. Final redemption bookkeeping can finish after creation, with retries and recovery.
- For ordering, no-expiry purchases sort after dated purchases and equal expiries sort by oldest purchase first. Exhausted purchases may appear in the verified list but cannot be selected.
- The optional purchase limit is lifetime per normalized buyer email per pack, including manual and closed purchases. An outstanding checkout temporarily holds a place until it succeeds, fails or expires, and checkout retries reuse the outstanding place.
- Direct rescheduling that replaces an existing pack booking preserves the original session even after expiry, closure or coverage removal. A separate booking following cancellation or a reschedule request uses current eligibility.
- The existing payment apps, booking and cancellation flows, email delivery and instance feature controls are dependencies. The planned design-partner review is 2027-01-14, beta starts 2027-02-22 and v6.5 GA is targeted for 2027-04-12.
- The percentages and measurement thresholds in Success Criteria are proposed acceptance targets where the PRD provides no target.
