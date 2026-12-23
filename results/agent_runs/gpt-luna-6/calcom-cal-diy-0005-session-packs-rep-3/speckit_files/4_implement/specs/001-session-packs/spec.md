# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Session Packs — let hosts define and sell bundles of prepaid sessions that clients can use for eligible bookings, including sharing sessions with email-identified members, across multiple practitioners, and handling reschedules and cancellations fairly."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and sell a pack (Priority: P1)

A host or practice coordinator creates a pack with a title, description, session quantity, price, currency, validity period, payment option, and one or more eligible event types. They publish it on a public sales page, where a client can purchase it with their name and email using the host's existing payment option. Hosts may also record a purchase made outside Cal.diy.

**Why this priority**: Packs cannot provide value until a host can define and sell them. This enables the core paid bundle offering.

**Independent Test**: Create a pack for one or more eligible event types, complete a purchase, and verify that the buyer receives an active pack and can see its balance.

**Acceptance Scenarios**:

1. **Given** a host has a supported payment option, **When** they create a pack with valid details and eligible event types, **Then** the pack is published on its own sales page and listed on the host's public profile.
2. **Given** a client submits valid name and email details and pays successfully, **When** payment completes, **Then** the client receives an active pack with the purchased session quantity and a private management link.
3. **Given** a host records a cash or bank-transfer sale, **When** they add the holder and purchase details, **Then** an active pack balance is created without an online checkout.
4. **Given** a pack has purchases, **When** the host archives it, **Then** it is no longer offered for sale while existing holders can continue to use eligible sessions.

---

### User Story 2 - Book using a pack (Priority: P1)

A buyer or a person they have added books an eligible event using their own email address. Cal.diy identifies matching active packs during booking, shows their remaining sessions and upcoming pack bookings, and lets the client use a session instead of paying the event's regular price.

**Why this priority**: Frictionless redemption is the main client benefit and resolves the current problem of clients being charged again after buying a bundle.

**Independent Test**: Purchase or manually add a pack, then book an eligible event using the buyer's email. Verify that the booking uses one session, requires no second payment, and shows the updated balance.

**Acceptance Scenarios**:

1. **Given** the entered email belongs to the buyer or a pack member and an active, unexpired pack covers the event with sessions remaining, **When** the email is entered during booking, **Then** the available pack and upcoming sessions are shown and the pack expiring soonest is selected by default.
2. **Given** the client selects a pack, **When** they confirm an eligible booking, **Then** no additional event charge is collected, the booking is treated as paid, and the remaining pack balance is reduced by one session.
3. **Given** a pack does not cover the event, is closed or expired, has no sessions left, or the booking email is not authorized, **When** the client attempts to use it, **Then** the booking cannot consume that pack and the client can continue with ordinary payment when available.
4. **Given** a covered event is recurring or has multiple seats, **When** a client books multiple occurrences or seats with a pack, **Then** each occurrence or seat consumes one session and the number booked cannot exceed the remaining balance.
5. **Given** two booking attempts compete for the last available session, **When** both are submitted, **Then** at most one booking consumes that session.

---

### User Story 3 - Share a balance across people and practitioners (Priority: P2)

A pack holder adds up to five people by name and email. The holder and members use the same session balance to book any event type included in the pack, including event types offered by different practitioners in a shared practice.

**Why this priority**: Family and practice-wide use cases are central to tutoring centres, studios, and clinics that sell shared bundles.

**Independent Test**: Create one pack covering events from multiple practitioners, add a member, and verify both the holder and member can book different covered events from the same balance.

**Acceptance Scenarios**:

1. **Given** a pack holder has a management link, **When** they add a person with a name and email, **Then** that email can use the shared balance for covered events.
2. **Given** a coordinator can create packs, **When** they select public event types owned by several practitioners, **Then** the sales page presents the covered events grouped by practitioner and a buyer can book with any of them.
3. **Given** a member is removed from a pack, **When** that person later tries to book with their email, **Then** they can no longer use the pack.
4. **Given** multiple members book from the same balance, **When** a session is consumed, **Then** the updated balance is shared across all authorized people.

---

### User Story 4 - Manage bookings and pack balances (Priority: P2)

Clients and hosts can reschedule or cancel bookings made with a pack. Clients can review their pack, balance, expiry, members, and past or upcoming sessions. Hosts can review purchasers and redemptions, close a purchase, or make a documented session adjustment.

**Why this priority**: Fair booking changes and understandable balances are necessary for trust in prepaid sessions and reduce manual reconciliation.

**Independent Test**: Make a pack booking, reschedule it and cancel another, then verify session accounting and the holder and host views.

**Acceptance Scenarios**:

1. **Given** a pack booking is rescheduled by the client, **When** the new booking is made, **Then** it remains covered by the same session without consuming an additional session.
2. **Given** a pack booking is cancelled by the client or host, **When** cancellation succeeds, **Then** its session is returned to the balance.
3. **Given** a host requests that a client reschedule, **When** the original booking is cancelled, **Then** its session is returned so the client may book again with an eligible active pack.
4. **Given** a pack expires, **When** it has upcoming bookings, **Then** those bookings remain valid and are not cancelled by expiry.
5. **Given** a holder opens their management link, **When** they review the pack, **Then** they can see its balance, expiry, members, and past and upcoming pack bookings with links to those bookings.
6. **Given** a host views holders, **When** they close a purchase or adjust its sessions, **Then** no further bookings can use a closed purchase and each balance adjustment is accompanied by a note.

---

### User Story 5 - Receive pack and booking updates (Priority: P3)

Buyers receive a purchase confirmation and booking communications that show which pack paid for the booking and the remaining balance. They receive a low-balance notice at one session and an expiry reminder seven days before expiry when sessions remain.

**Why this priority**: Clear notices help clients find their balance and use sessions before expiry, while supporting the core purchase and booking journeys.

**Independent Test**: Trigger a purchase, a pack booking that leaves one session, and the seven-day pre-expiry condition; verify each message contains the relevant pack details and management link.

**Acceptance Scenarios**:

1. **Given** an online pack purchase succeeds, **When** it becomes active, **Then** the buyer receives the pack details, session quantity, expiry, and management link.
2. **Given** a booking uses a pack, **When** booking communications are sent, **Then** they identify the pack, show the remaining sessions, and include the management link.
3. **Given** an active pack reaches one remaining session or is seven days from expiry with sessions left, **When** the relevant condition is met, **Then** the buyer receives the matching notice.

### Edge Cases

- A payment is started but does not succeed: the purchase remains unavailable for booking and the buyer is not given an active balance.
- A purchase limit per email has been reached: another purchase for that email is not accepted.
- A booking request arrives after the last session has been consumed elsewhere: the request cannot consume an additional session.
- A covered event type is hidden from the host's public profile or is otherwise not eligible: it cannot be selected for a pack or used to redeem one.
- The pack's eligible event types are edited after sale: the new eligibility applies to existing purchases; existing bookings remain unaffected.
- A pack is archived: its public sales offer disappears immediately, while valid existing purchases remain usable.
- A purchase is closed, expired, or fully used: new bookings cannot consume it; bookings already made with it remain valid.
- A booking requiring host confirmation is made with a pack: the existing confirmation requirement still applies, and the pack session is used for the booking.
- A client removes a member or removes themselves from a shared booking: pack eligibility is based on the email used for the booking, and guest attendees do not gain pack access.
- A pack management link is forwarded: possession of the link grants access to view and manage that purchase, including member changes; clients should treat the link as private.
- A session is returned after the purchase expires: the purchase retains its original expiry and cannot be used for a new booking.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hosts with a supported payment option MUST be able to create, edit, duplicate, archive, and delete pack offers. An offer with purchases MUST be archivable but MUST NOT be deletable.
- **FR-002**: Each offer MUST define a title, unique owner-scoped public address, optional description, 1–100 sessions, a positive price and currency, an optional validity of 30–730 days, a supported payment option, and at least one eligible event type. It MAY limit purchases per email.
- **FR-003**: Hosts MUST be able to choose eligible public event types across the instance, including event types owned by other practitioners. Event types hidden from their owner's profile MUST not be eligible. Offer details MUST identify the covered events and their practitioners.
- **FR-004**: Changes to eligible event types MUST apply to existing active purchases. The purchased session quantity and validity MUST remain fixed for each purchase even if the offer is later edited.
- **FR-005**: Each active offer MUST have a public sales page and appear in a Packs section on its owner's public profile. Archiving MUST remove the offer from public sales immediately.
- **FR-006**: The sales flow MUST collect buyer name and email and accept payment through the selected supported payment option. A purchase MUST remain unavailable until payment succeeds.
- **FR-007**: Hosts MUST be able to record a manually paid purchase, which becomes active immediately.
- **FR-008**: Each purchase MUST have a private management link that shows the offer, sessions remaining, expiry, members, and linked past and upcoming pack bookings, and allows the holder to start a booking for a covered event.
- **FR-009**: When a client enters an email while booking, the system MUST identify active, unexpired purchases on the instance where that email belongs to the buyer or a current member, and show whether each purchase covers the event, its balance, expiry, and upcoming pack bookings.
- **FR-010**: When an eligible purchase is available, the booking experience MUST preselect the one expiring first and let the client choose a different purchase or pay normally. Selecting a pack MUST remove the event's additional charge from the booking flow.
- **FR-011**: A pack MUST be usable only when the purchase is active and unexpired, covers the event, has an available session, and the booking email belongs to the buyer or a current member. If any condition fails, the system MUST refuse pack use with a clear explanation.
- **FR-012**: The system MUST ensure that accepted pack bookings never consume more sessions than were purchased plus any documented host adjustments. Simultaneous booking attempts MUST NOT consume the same remaining session more than once.
- **FR-013**: A pack booking MUST count as paid for the event, while preserving the event's existing confirmation, verification, notice, booking-limit, and seat rules. No second event payment is due, regardless of the covered event's own price or duration.
- **FR-014**: Each occurrence in a recurring booking and each seat booked MUST consume one session, and recurring bookings MUST be limited to the available balance.
- **FR-015**: Rescheduling a pack booking MUST carry its session to the replacement booking without consuming an additional session. Cancelling a pack booking MUST return its session. A host-requested reschedule MUST return the original session for a subsequent booking.
- **FR-016**: Expiry MUST prevent new pack bookings but MUST NOT invalidate bookings already made with the purchase.
- **FR-017**: A holder MUST be able to add and remove up to five members by name and email through the management link. Members MUST share the holder's balance and booking rights but MUST NOT add or remove members. Adding a member MUST NOT send that person an email.
- **FR-018**: Hosts MUST be able to review purchases of their offers, buyer and member details, balance, expiry, status, and linked redemptions; close a purchase; and add or remove sessions with a required note.
- **FR-019**: Purchase confirmation and pack booking communications MUST give the buyer the relevant pack details, remaining balance, and management link. The buyer MUST receive a low-balance notice at one remaining session and an expiry notice seven days before expiry when sessions remain.
- **FR-020**: The feature MUST be disabled by default during beta and controllable by an instance administrator. When enabled, eligible hosts with a supported payment option can use it.
- **FR-021**: The v1 experience MUST be available on the booking website and in embedded booking flows. Other developer platform integrations are outside the feature scope.
- **FR-022**: Buyers and members MUST be able to use packs through email identity without creating a Cal.diy account or entering a redemption code.

### Key Entities *(include if feature involves data)*

- **Pack offer**: A host-owned public offer describing price, currency, session quantity, validity, eligible event types, payment option, and optional per-email purchase limit.
- **Pack purchase**: A buyer's active or pending entitlement to a fixed number of sessions from an offer, with an expiry, current balance, and private management link.
- **Pack member**: A person identified by name and email who the holder authorizes to use the purchase's shared balance.
- **Pack booking**: A booking made against a purchase, identifying the event and attendee and consuming, carrying, or returning one session according to booking changes.
- **Session adjustment**: A host-recorded increase or decrease to a purchase's balance with an explanatory note.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host can complete pack setup and publish a sales page in under five minutes.
- **SC-002**: A client can purchase a pack and make an eligible booking using only an email address, without creating an account or entering a code.
- **SC-003**: Across all accepted bookings, the number of sessions consumed never exceeds the purchase's available sessions plus recorded host adjustments, including when booking requests occur concurrently.
- **SC-004**: In validation of the primary booking flow, clients can identify and book with an available pack without taking more steps than the equivalent free-event booking.
- **SC-005**: For every tested reschedule, cancellation, and host-requested reschedule, the resulting balance reflects exactly one carried, returned, or consumed session as applicable.
- **SC-006**: A practice coordinator can publish one offer covering event types from at least six practitioners, and a buyer can redeem its balance with each selected practitioner.
- **SC-007**: Every purchase and pack booking communication includes a working management link, and the displayed remaining balance matches the purchase's current balance after the relevant action.

## Assumptions

- V1 does not include coupon codes, partial refunds through Cal.diy, gift balances, subscriptions, or per-member usage caps. Members draw from one shared purchase balance.
- V1 does not show pack details in external calendar event descriptions; those details are available in Cal.diy booking and pack communications.
- An archived offer disappears from public sales immediately; valid purchases made before archiving continue to work.
- A management link is a bearer credential. Anyone with it can view that purchase and manage members, so the link is treated as private; members can book but cannot manage the member list.
- For v1, entering the buyer's or a member's email is treated as sufficient identification for pack lookup and booking eligibility; any additional email verification follows the covered event's existing settings.
- Pack validity begins when payment succeeds or a host creates a manual purchase. A returned session does not extend the original expiry.
- If an offer has no expiry, its purchases remain valid until used or closed by the host.
- Clients may proceed with ordinary event payment when a pack is unavailable or they choose not to use it.
- Beta access is controlled by an instance-wide feature setting; the feature is enabled by default at general availability as stated in the product requirements.
- Pack support is limited to the booking website and embedded booking flow; other developer platform integrations are excluded.
