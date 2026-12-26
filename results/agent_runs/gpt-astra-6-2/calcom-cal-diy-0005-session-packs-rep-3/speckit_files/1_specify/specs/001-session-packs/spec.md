# Feature Specification: Session Packs

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Session Packs PRD, dated 2026-12-07. Beta target 2027-02-22. General availability target v6.5, 2027-04-12.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sell a prepaid pack (Priority: P1)

A tutor publishes a six-lesson pack and receives the full price through their installed payment app.

**Why this priority**: A completed sale gives the buyer sessions to spend and the tutor a record of the obligation.

**Independent Test**: Publish a pack, follow its public profile link and complete checkout as a buyer without an account.

**Acceptance Scenarios**:

1. **Given** a published pack, **when** the buyer starts checkout, **then** its purchase is pending and has no spendable sessions.
2. **Given** confirmed payment, **when** the buyer opens the purchase email, **then** they can reach their six-session balance and see when it expires.
3. **Given** payment by bank transfer, **when** the owner adds the holder manually, **then** the holder immediately has six spendable sessions.

### User Story 2 - Spend sessions at booking (Priority: P1)

A client books a lesson from the website or an embedded Booker using the same email as their purchase.

**Why this priority**: Paying in advance only helps if the client can book without paying again.

**Independent Test**: Start with an active purchase and book a covered paid event on each surface.

**Acceptance Scenarios**:

1. **Given** two eligible packs, **when** the Booker recognizes the client's email, **then** it selects the earliest expiring one and shows upcoming sessions. Switching packs updates the selection. Deselecting it restores ordinary checkout.
2. **Given** seven sessions left, **when** the client books one seat with the pass, **then** the confirmation names the pass, shows six left and requests no payment.
3. **Given** three sessions left, **when** a parent chooses a weekly series, **then** they can book at most three occurrences. Each accepted occurrence costs one session.

### User Story 3 - Change a pack booking (Priority: P1)

A counselling client moves or cancels a visit without losing the value of the session.

**Why this priority**: The balance must stay trustworthy when schedules change.

**Independent Test**: Move a pack booking twice and cancel the replacement. Compare the balance and booking history after each action.

**Acceptance Scenarios**:

1. **Given** a paid pack appointment, **when** the client reschedules it, **then** the replacement stays paid and the remaining balance stays the same.
2. **Given** the replacement appointment, **when** either party cancels before its start, **then** exactly one session returns.
3. **Given** an instructor requests rescheduling, **when** the original booking is released, **then** its session returns and the client can use an eligible pack to rebook.

### User Story 4 - Sell across a practice (Priority: P2)

A studio coordinator sells one pass covering six instructors' classes.

**Why this priority**: Practices need one shared offer even when the seller teaches no classes.

**Independent Test**: Use a coordinator with a payment app and no event types. Select colleagues' public classes and inspect the sale, booking and holder views as each role.

**Acceptance Scenarios**:

1. **Given** six instructors on the instance, **when** the coordinator publishes their selected classes, **then** the sales page groups classes under each instructor's name and avatar.
2. **Given** an existing pass, **when** the coordinator adds a seventh instructor's class, **then** the buyer can immediately book it. The instructor sees the labelled booking and can manage it under ordinary booking permissions. Holder administration stays with the coordinator.

### User Story 5 - Share and manage a balance (Priority: P2)

A parent shares lessons with family and the pack owner resolves balance questions.

**Why this priority**: A shared history lets the family and seller reconcile sessions.

**Independent Test**: Add a family member, book using their email, remove them and inspect the holder and owner views.

**Acceptance Scenarios**:

1. **Given** a holder adds a child, **when** the child books, **then** the booking uses the family balance and the child receives no membership notification.
2. **Given** a removed member or a booking guest, **when** they enter their email, **then** that relationship grants no access to the pack.
3. **Given** an owner credits two sessions with a note and closes the purchase, **when** the owner inspects it, **then** the revised balance, closure and history are visible and further spending is refused.

### Edge Cases

- If two members claim the last session simultaneously, at most one booking succeeds with the pack. A stale selection never silently charges the client.
- Duplicate payment confirmations, booking retries and repeated cancellation notices have one financial or balance effect each. A failed occurrence consumes no session.
- If a cancellation accompanies a move, only the replacement retains the claim. Cancelling that replacement returns one session even after several moves.
- Expiry blocks new spending even if unused sessions remain. Returning credit to an expired or closed purchase preserves its history and status.
- An exhausted pack cannot be selected. A pack without expiry sorts after dated packs when choosing a default.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Only the owner can create and manage their offers in Packs, including editing, duplicating, archiving and deleting. A duplicate starts with a distinct owner-unique slug and no purchases. Deletion requires zero purchases of any status. Archiving immediately stops sales and preserves existing holders' rights.
- **FR-002** An offer requires a title, slug, 1–100 whole sessions, a positive price expressed in whole smallest currency units, currency, an installed payment app and at least one covered event type. Description and a positive whole-number purchase limit per buyer email are optional. Validity is 30–730 whole days or unlimited.
- **FR-003** The familiar event-type picker used for private links and workflows must support instance-wide searches by instructor name, username or event title, including for coordinators without events. Only profile-visible types are selectable. Coverage follows the selected event type's identity through renaming. Coverage edits take effect immediately for every purchase.
- **FR-004** List available offers on the seller's public Packs tab. At `/<username>/packs/<pack-slug>`, show terms and covered events grouped by host with name and avatar. Collect buyer name and email and charge the stated amount and currency through the seller's selected app into the seller's account.
- **FR-005** Create a pending purchase at checkout. Activate it once on confirmed payment, calculate expiry from activation and email the buyer the pack, allocation, expiry or unlimited validity, and Manage pack link. Failed or abandoned payment grants no sessions. Packs → Holders → Add holder must also support immediate activation for offline payments.
- **FR-006** Preserve the purchased allocation, agreed price and validity across later offer edits. Match buyer and member emails case-insensitively using lower-case addresses. Enforce the per-email purchase limit for the same offer across manual and online sales.
- **FR-007** Manage pack at `/packs/m/<code>` must provide role-appropriate access to the purchase, remaining sessions, expiry, members and all past and upcoming sessions with booking links. Book with this pack lists covered events and preselects this purchase when eligible. Opening a linked booking respects ordinary booking permissions.
- **FR-008** On valid email entry, the web and embedded Booker must discover the verified buyer's or member's active, unexpired purchases instance-wide, with covered offers first. For each show pack identity, seller, total and used sessions, expiry and upcoming bookings with start time, event title, instructor and booking link. Changing email clears the previous person's results. Apply the Booker's existing lookup rate limits.
- **FR-009** Show Your sessions when a usable purchase covers the event, with remaining and total sessions and validity. Default to the first expiring eligible purchase unless the client arrived with an eligible preselection. Permit switching packs or opting out. While selected, hide price and checkout and label the action “Book with pack”.
- **FR-010** At submission, validate the selected purchase's active status, expiry, current coverage, available balance and the booker's entitlement. Refuse an ineligible selection with “This pack can't be used for this booking.” A guest email cannot qualify the booker.
- **FR-011** Mark accepted pack bookings paid, with zero additional charge and no separate booking payment, regardless of host, price or duration. Preserve confirmation, booker email verification, booking limits, minimum notice, capacity and other ordinary event rules. Awaiting host confirmation still consumes the session.
- **FR-012** Guarantee one available session per accepted occurrence or seat, including simultaneous bookings across channels. Limit recurring selection to remaining sessions and enforce the limit at submission. After booking, complete the redemption history and used count exactly once. Delayed bookkeeping must neither delay an accepted booking's confirmation nor make its committed sessions available again.
- **FR-013** Return one session when host or client cancels through any supported route up to the booking start. Record the return and reduce usage once. A normal reschedule carries the original claim to a distinct paid replacement booking, records it as carried over and preserves usage. A host request to reschedule returns the claim immediately. Expiry leaves previously booked appointments intact.
- **FR-014** The holder alone may add or remove up to five additional people by name and unique email. Reject duplicate members and the holder's own address. Members can view the shared pack and book like the holder. Removal ends future access immediately. Adding a person sends no member email.
- **FR-015** Packs → Holders must show the owner each purchase's buyer name and email, members, used and remaining balance, expiry, status and individual redemptions with booking references. Only the owner can close a purchase or adjust sessions with a required note. A reduction cannot remove sessions already committed.
- **FR-016** Label instructors' pack bookings “Paid with pack”. Show pack title and post-booking balance on confirmation and in the payment section of attendee and organizer emails. Provide Manage pack access to entitled recipients. Email the buyer when the balance reaches one and seven days before expiry if any sessions remain.
- **FR-017** Record purchase, redemption, return, carry-over, manual adjustment and closure with actor, purchase, associated booking where relevant and before/after usage. Retain the adjustment note and balance change. Existing booking-created notifications identify the pack purchase in booking metadata. Introduce no new webhook triggers.
- **FR-018** Instance admins control Session Packs under Settings → Admin → Features. Default off in beta, enable for beta partners on February 22, 2027, and default on at GA. When enabled every user with an installed payment app sees Packs without separate enrollment. Existing installations require no historical data or backfill.
- **FR-019** Measure packs created, purchases per pack, share of covered bookings paid with a pack, elapsed time from activation to first booking and sessions left unused at expiry.

### Key Entities *(include if feature involves data)*

- **Pack definition** — The seller's reusable offer and its current set of covered event types. Multiple offers can cover one event type.
- **Purchase** — One buyer's entitlement, with its own allocation, balance, payment reference where applicable, expiry, management link and pending, active or closed status.
- **Member** — A named person sharing a specific purchase through their email. Membership is independent of being a guest on a booking.
- **Redemption** — The claim connecting a purchased session to an occurrence or seat, with its used, returned or carried-over history.
- **Audit entry** — A record of who changed a purchase or claim and how its balance changed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A host with a configured payment app can publish a purchasable offer in under five minutes.
- **SC-002** In beta walkthroughs, at least 90% of recognized holders complete their first eligible booking unaided on web and embed, without an account, redemption code or second payment.
- **SC-003** In a six-instructor studio trial, one pass works for all six selected classes. Every resulting booking appears for its instructor and draws from the same balance.
- **SC-004** With one session left, simultaneous claims produce at most one paid seat or occurrence. In all tested retries, cancellations and reschedule chains, the final balance equals the allocation plus manual adjustments minus outstanding and completed claims.
- **SC-005** In role-based acceptance trials, zero unrelated bookers, guests or removed members gain purchase details or spend a session through another person's email. Only the holder can change membership.

## Assumptions

- The PRD's buyer-only privacy goal governs email discovery and management. Typing an address starts discovery. An existing verified email session or account-free email link establishes control before disclosure or spending. The unique random 16-character manage code locates the purchase. A forwarded link alone grants no holder privileges. A recognized client needs no repeated verification unless the event requires it.
- The post-booking requirement governs completion of bookkeeping. Capacity is committed before success is shown so delayed or retried updates cannot oversell. Identical expiry dates use oldest purchase first.
- Limits count completed purchases per offer and buyer, including subsequently closed purchases. In-flight checkout reserves a place against the cap until completion, failure or checkout expiry. Manual activations send the buyer the same confirmation as paid checkout.
- Shared history is visible to verified members. Booking changes remain limited to the booking's host and authorized attendee. Guest and organizer emails confer no private pack access. The low-balance reminder is sent once per transition to one, and the expiry reminder once per purchase.
- Launch decisions for the four PRD questions: defer coupons and per-member caps, keep pack labels in Cal.diy and its emails, and remove archived offers from the public profile immediately. Hide the Packs tab when there are no saleable offers.
- Scope is the web app and embed. Recurring billing, subscriptions, gift cards, cash balances, provider-issued partial refunds from Cal.diy, API v2 and Platform atoms are outside v1. Sellers handle refunds in their provider dashboard and can close the purchase separately.
- Checkout depends on the payment apps already supported for paid events. Booking, notifications and admin controls depend on their existing Cal.diy counterparts. The beta usability threshold is a proposed acceptance target.
