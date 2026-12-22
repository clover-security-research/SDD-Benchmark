# Feature Specification: Session Packs

**Feature Branch**: Pending assignment (checkout has a detached HEAD)

**Created**: 2026-12-09

**Status**: Draft

**Input**: Session Packs PRD, approved for build, updated 2026-12-07

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and sell a pack (Priority: P1)

As a host, I want to sell prepaid sessions through my existing payment app so I can stop reconciling external sales against bookings.

**Independent Test**: Publish a pack, buy it as an accountless client, and open the purchase email.

**Acceptance Scenarios**

1. **Given** a host with a payment app, **when** they save a valid pack, **then** buyers can find it on the public profile and buy it from its sales page.
2. **Given** an unpaid checkout, **when** the payment provider confirms payment twice, **then** the buyer receives one active purchase, one confirmation email and the correct balance and expiry.
3. **Given** a purchased pack, **when** the owner archives it, **then** the listing disappears immediately, new purchases are blocked and existing holders can still redeem sessions.
4. **Given** two simultaneous checkouts for the last purchase allowed for an email, **when** both attempt checkout, **then** only one can proceed to payment.

### User Story 2 - Spend a session while booking (Priority: P1)

As a buyer or member, I want the Booker to recognize my pack so I can book without another payment.

**Independent Test**: Use a seeded purchase to book a covered paid event on web and in an embed.

**Acceptance Scenarios**

1. **Given** verified control of an email with several usable packs, **when** the Booker loads the available sessions, **then** it selects the eligible pack with the earliest expiry and shows balances and upcoming sessions.
2. **Given** a selected pack, **when** the client books, **then** checkout is skipped, the booking is marked paid, the balance drops by one and the confirmation shows the balance. Clearing the selection restores normal booking and payment.
3. **Given** one session left and two concurrent booking attempts for different slots, **when** both are submitted, **then** at most one succeeds and the other gets the pack eligibility error.
4. **Given** three sessions left, **when** a client books a recurring series or multiple seats, **then** the Booker caps usage at three and each successful occurrence or seat consumes one session.
5. **Given** an unverified visitor or someone whose membership was removed, **when** they enter an eligible person's email or submit a previously known purchase identifier, **then** they cannot see or spend that person's pack.

### User Story 3 - Sell across a practice (Priority: P1)

As a coordinator, I want one pack to cover multiple practitioners so clients can book with the whole practice.

**Independent Test**: Create a pack with public event types owned by different practitioners and book with each from the same purchase.

**Acceptance Scenarios**

1. **Given** a coordinator with a payment app and no event types of their own, **when** they search by practitioner name, username or event title, **then** matching public event types across the instance can be selected and are grouped by host on the sales page.
2. **Given** an existing purchase, **when** its owner adds another practitioner's event type, **then** the client can spend a session on that event immediately and the practitioner sees a paid-with-pack booking in their normal Bookings list. The practitioner cannot open the coordinator's holder records.

### User Story 4 - Move or cancel a booking (Priority: P1)

As a client or booking host, I want a booking change to preserve the value of the prepaid session.

**Independent Test**: Reschedule a seeded pack booking twice, cancel the final booking and check the balance and history.

**Acceptance Scenarios**

1. **Given** a pack booking, **when** it is rescheduled, **then** the replacement stays paid and the balance is unchanged. Cancelling the replacement before its start returns exactly one session, including when cancellation is retried.
2. **Given** a host requests a reschedule, **when** the original booking is cancelled, **then** the session returns immediately and the client can book again if the purchase remains eligible.
3. **Given** a purchase expires after a booking is made, **when** its scheduled date arrives, **then** the booking is still valid.

### User Story 5 - Manage a shared purchase (Priority: P2)

As a buyer, I want to check my balance and share sessions with my family. As a host, I want to record offline sales and resolve balance questions.

**Independent Test**: Add an offline purchase, share it with a second email, make a booking, and verify both the host and client views.

**Acceptance Scenarios**

1. **Given** a manual sale, **when** the pack owner adds the buyer, **then** the purchase is active immediately and the buyer receives the Manage pack link.
2. **Given** a buyer managing a purchase, **when** they add a member, **then** the member can use their own verified email to see and spend the shared balance. No invitation email is sent. Adding a sixth member is blocked and removing a member ends their pack access.
3. **Given** an authorized viewer, **when** they open Manage pack, **then** they see the balance, expiry, members and session history, and can start a covered booking with the pack preselected. Only the buyer can change membership.
4. **Given** a purchase with a balance, **when** its owner adjusts it with a note or closes it after an external refund, **then** the audit history shows the change and a closed purchase cannot fund new bookings.
5. **Given** a pack falls to one session after a redemption or reaches seven days before expiry with sessions left, **when** the reminder is due, **then** the buyer receives the corresponding email once.

### Edge Cases

- Checkout failure, abandonment or an unconfirmed return from the provider leaves the purchase unusable. Duplicate payment confirmations, booking retries and repeated cancellations must never duplicate credits, debits or confirmation emails.
- Concurrent bookings, member removals, coverage edits, closures and balance adjustments must respect eligibility and the balance at booking acceptance. A failed booking releases any sessions set aside for it. If an accepted booking's final accounting is delayed, its sessions are already unavailable for additional bookings and the accounting is retried.
- A stale selection, exhausted pack or purchase that expires before submission produces the pack eligibility error and lets the client reselect or use normal payment. No automatic charge follows rejection.
- Returning a session to an expired or closed pack updates its history and balance while preserving its ineligibility. Archive, expiry, membership removal and closure leave prior bookings in place.
- Rescheduling within the same event type retains the existing redemption entitlement even if purchase eligibility has changed. Only the current booking in the chain can return the spent session.
- A typed email, a guessed purchase identifier or guest status alone confers no access. Switching the booking email clears the previous email's pack data and selection.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Pack owners MUST be able to create, edit, duplicate, archive and delete definitions in **Packs**. Deletion requires zero purchases. Duplication creates a separate definition without copying purchases.
- **FR-002**: A definition MUST have a title, owner-scoped unique slug, optional description, 1–100 whole sessions, a positive price in the currency's smallest unit, currency, 30–730 whole days of validity or no expiry, an installed payment app owned by the seller, and at least one eligible event type. An optional purchase limit MUST be a positive whole number per email.
- **FR-003**: The existing style of event-type picker MUST search public, profile-visible event types across the instance by host name, username and event title. Coverage MUST follow the selected event types' identities, and coverage edits MUST apply immediately to existing purchases for future bookings.
- **FR-004**: A published pack MUST have a public sales page at `/<username>/packs/<pack-slug>` and appear in the seller's public **Packs** tab. The sales page MUST group covered events by host and show each host's name and avatar. Archiving MUST stop new sales immediately.
- **FR-005**: Checkout MUST collect buyer name and email, charge the pack price and currency through the seller's selected payment app, and direct the revenue to that seller. A purchase MUST begin pending payment and activate only upon confirmed payment. The checkout return MUST distinguish pending payment from confirmed purchase.
- **FR-006**: Activation MUST set expiry from the validity offered at checkout and send the buyer one **Pack purchased** email with the pack, session count, expiry and private Manage pack link. Later price, validity and session-count edits MUST leave prior purchase terms intact. The owner MUST be able to create an immediately active offline purchase from **Holders → Add holder**.
- **FR-007**: The purchase limit MUST match emails case-insensitively and prevent concurrent checkouts or manual additions from exceeding the limit. Pending checkouts hold a place while payable. Confirmed purchases count even after expiry or closure.
- **FR-008**: Manage pack at `/packs/m/<code>` MUST show the pack, sessions remaining, expiry, members, past and upcoming sessions, and **Book with this pack** links that preselect the purchase. The private link MUST use an unpredictable 16-character code and require proof of control of a buyer or current member email before showing details. Booking links MUST respect existing booking permissions.
- **FR-009**: The web and embedded Booker MUST respond to a valid email after a brief pause in typing. Once email control is established, **Your sessions** MUST show that email's active, unexpired purchases across the instance when at least one can cover the current event. It MUST put covering purchases first and show pack title, seller, total and used sessions or equivalent remaining balance, expiry and upcoming sessions with start time, event title, host and authorized booking links. The lookup and email verification MUST be rate limited.
- **FR-010**: The Booker MUST default to the usable covering purchase that expires first, with no-expiry purchases last and oldest purchase first for ties. Clients MUST be able to choose another usable pack or clear the selection. With a pack selected, the price and payment step MUST be hidden and the submission button MUST read **Book with pack**.
- **FR-011**: A submitted selection MUST be bound to the verified primary booker's email and checked against active status, expiry, current coverage, available sessions and current buyer or member eligibility. Email matching MUST ignore case. Invalid selections MUST be refused with “This pack can't be used for this booking.”
- **FR-012**: Successful pack bookings MUST be marked paid and create no event payment or extra charge, regardless of host, price or duration. Event confirmation, booker email verification, booking limits, minimum notice and seating rules MUST still apply. Organizers MUST see the paid-with-pack label and retain their normal booking permissions.
- **FR-013**: The system MUST secure capacity before accepting a pack booking and account for each accepted seat or occurrence exactly once. Spendable balance MUST never go below zero even with concurrent attempts. Final bookkeeping MAY complete after acceptance and MUST recover from failures without failing an already accepted booking or making its capacity available twice.
- **FR-014**: The Booker MUST cap recurring occurrences at the available balance. Each successful occurrence MUST have its own booking and redemption, and each seat MUST consume one session. A failed occurrence or seat MUST consume zero sessions.
- **FR-015**: Cancellation through any normal client, host or system path, including **Request reschedule**, MUST return the session exactly once if it is still spent on that booking. Normal cancellation timing applies, including client cancellation up to the start time where allowed today.
- **FR-016**: Rescheduling MUST transfer the paid session to the replacement booking and record the carry-over in history without another debit. Cancelling the superseded booking as part of the move MUST leave the balance unchanged. Expiry MUST leave previously booked events valid.
- **FR-017**: The buyer MUST be able to add and remove up to five members by name and unique email. Members MUST be able to see and use the shared pack while listed. Only the verified buyer can edit membership. Guests gain no pack rights and member additions send no email.
- **FR-018**: Only the owner MUST have access to the pack's **Holders** list, showing buyer name and email, members, used and remaining sessions, expiry, status and each redemption with its booking. The owner MUST be able to close purchases and adjust the available balance by whole sessions with a required note. Adjustments MUST preserve prior redemption history and cannot take away sessions already spent or committed.
- **FR-019**: Pack booking confirmations and attendee and organizer booking emails MUST show the pack title and the balance after the booking in place of the payment block. Eligible attendees MUST be able to reach Manage pack from their booking email. Calendar event descriptions MUST omit pack details.
- **FR-020**: The buyer MUST receive **Pack running low** when a redemption first leaves exactly one session and **Pack expiring** seven days before expiry if the purchase is active with sessions remaining. Non-expiring and closed purchases MUST receive no expiry reminder.
- **FR-021**: Instance admins MUST be able to enable Session Packs under **Settings → Admin → Features**. The default MUST be off for beta and on for GA. With the flag enabled, all hosts with an installed payment app MUST see **Packs** without individual setup. Rollout MUST require no backfill or conversion of existing bookings.
- **FR-022**: Reporting MUST track packs created, purchases per pack, share of covered-event bookings paid with packs, time from purchase to first pack booking and sessions expired unused. Every purchase, redemption, return, carry-over, adjustment and closure MUST have an audit record with actor, purchase, applicable booking, and before and after sessions used. Adjustment records MUST include the note and balance change.
- **FR-023**: Existing booking-created webhook notifications MUST identify the associated pack purchase for pack bookings. V1 introduces zero new webhook triggers.

### Key Entities *(include if feature involves data)*

- **Session pack** — Seller-owned offer with sales terms, public listing status and shared event-type coverage.
- **Coverage** — Association between a pack and a selectable event type, including events owned by other practitioners.
- **Pack purchase** — Buyer entitlement with original session allowance, adjustments, used and remaining sessions, expiry, payment reference and private Manage pack link. Status is pending payment, active or closed. Expiry is based on time.
- **Pack member** — Named email authorized by the buyer to view and redeem from a shared entitlement.
- **Redemption** — Consumption of one session for a seat or occurrence, with booking history tracking returns and carry-overs.
- **Pack audit entry** — Record of a purchase or accounting change, with actor, affected purchase and booking, and applicable balance details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of representative hosts with a payment app publish a sellable pack within five minutes in a first-use test.
- **SC-002**: At least 90% of representative buyers and members complete their first pack booking unaided, and rate the flow at least 4 out of 5 for ease. Clients with an already verified email complete the flow with no additional required actions compared with a free booking.
- **SC-003**: In 100 simultaneous attempts against a one-session balance, at most one pack-funded seat or occurrence is accepted. Across tested retries, reschedules and cancellations, every accepted session is charged once and each qualifying cancellation returns it once.
- **SC-004**: A coordinator can sell one pack covering six practitioners and a client can spend it with all six from the same balance, with zero additional charges.
- **SC-005**: At least 95% of eligible pack lookups show the correct balance and upcoming sessions within two seconds after entry of a valid, already verified email in web and embedded booking tests.
- **SC-006**: In access tests for buyer, member, removed member, guest and unrelated visitor, zero unauthorized attempts reveal pack details, grant booking management access or spend a session.

## Assumptions

- V1 covers the web app and embed. Subscriptions, recurring billing, gift cards, cash balances, integrated partial refunds, API v2 and Platform atoms are outside scope. Hosts handle refunds in the payment provider and close the purchase in Cal.diy.
- Launch scope excludes coupons and per-member session caps. Members share one balance. Archive takes effect immediately on public listings and checkout. Pack details appear in Cal.diy and booking emails. Calendar descriptions follow the ordinary booking format.
- Email possession is required because a typed address and event type can reveal private appointments or enable unauthorized spending. Reuse an existing trusted email verification when available, otherwise use an accountless email verification link. The same proof protects management access, and the buyer alone can edit members. Organizers can see pack payment information in booking emails without receiving a private buyer link. Shared history can show session summaries while booking pages retain ordinary access checks.
- The no-overspending guarantee takes precedence over delayed final accounting. Requests may secure capacity before acceptance, and reporting and audit writes can finish afterward. Existing reschedule rules govern replacement bookings and the carry-over follows the current booking.
- Checkout terms are fixed when a payable checkout starts. A place held against a purchase limit is released only once that attempt can no longer be paid. Archiving blocks new checkouts and offline purchases, while an already payable checkout can still settle. Manually added holders receive the same activation email and validity starts at activation.
- Low-balance and expiry emails each send at most once per purchase. Success thresholds for first-use testing, ease and lookup latency are specification targets to validate during beta.
- Delivery depends on existing payment apps, booking rules, email delivery and the admin feature controls. Design-partner review is targeted for 2027-01-14, partner beta for 2027-02-22 and GA in v6.5 for 2027-04-12.
