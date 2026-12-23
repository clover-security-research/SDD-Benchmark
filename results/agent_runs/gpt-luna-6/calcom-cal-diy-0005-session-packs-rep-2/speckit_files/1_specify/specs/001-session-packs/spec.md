# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: PRD “Session Packs — sell sessions in bundles” (approved for build; beta target 2027-02-22, GA target 2027-04-12)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and sell a session pack (Priority: P1)

A host defines a pack with its price, session count, validity, payment method and eligible event types, then shares its public sales page. A buyer can purchase the pack by providing their name and email and paying through the host’s existing payment method.

**Why this priority**: Hosts need a direct way to offer and sell prepaid sessions before clients can use them.

**Independent Test**: Create a pack covering one public event type, purchase it as a client, and confirm the buyer receives a usable pack and its management link after successful payment.

**Acceptance Scenarios**:

1. **Given** a host has an available payment method and at least one public event type, **When** they create a pack with valid details and publish it, **Then** a public sales page is available, the pack appears in the host’s Packs listing, and a Packs tab appears on the host’s public profile.
2. **Given** a published pack, **When** a buyer submits their name and email and completes payment, **Then** the pack becomes usable, its validity begins from purchase, and the buyer receives a confirmation with a Manage pack link.
3. **Given** a checkout that does not complete successfully, **When** the buyer returns to the sales page, **Then** the purchase is not usable and no sessions can be booked from it.
4. **Given** a pack with a per-email purchase limit, **When** an email address reaches that limit in completed purchases, **Then** another purchase for that email cannot be completed.
5. **Given** a host enters a session count outside 1–100, a non-positive price, no eligible event, or a validity below 30 or above 730 days, **When** they try to publish the pack, **Then** the invalid details are rejected with a clear explanation.
6. **Given** a host has an existing pack, **When** they duplicate and edit it, **Then** the copy can be published as a separate pack without changing the original.
7. **Given** the instance feature setting is off, **When** a user opens the host experience, **Then** pack creation and sales are unavailable; when it is enabled, **Then** users with an available payment method can create packs.

---

### User Story 2 - Book using an available session (Priority: P1)

A pack holder or member enters their email while booking an eligible event. The booking experience shows matching packs and their remaining sessions, preselects the eligible pack that expires soonest, and lets the client book without paying again.

**Why this priority**: Using prepaid sessions at booking is the central client benefit and removes repeated payment friction.

**Independent Test**: Purchase or manually add a pack, book a covered event using the purchaser’s or member’s email, and confirm that the booking is paid by the pack and one session is consumed.

**Acceptance Scenarios**:

1. **Given** an active, unexpired pack with sessions remaining that covers the event, **When** the buyer or a member enters their email, **Then** the Booker shows the eligible pack, its balance and expiry, and upcoming bookings made with that pack.
2. **Given** multiple eligible packs, **When** the Booker selects a default, **Then** it selects the eligible pack that expires first, treating a pack with no expiry as expiring after packs with a date, and lets the client choose another pack or continue with regular payment.
3. **Given** a client confirms a booking with a selected pack, **When** the booking is accepted, **Then** the client is not charged the event’s separate price, the booking is marked paid, and exactly one session is consumed.
4. **Given** a pack is closed, expired, does not cover the event, has no sessions remaining, or the booking email is not authorized for it, **When** the client attempts to use it, **Then** the booking cannot use that pack and the client can choose another available payment option.
5. **Given** simultaneous booking attempts against a pack’s final available session, **When** both are submitted, **Then** no more than one booking consumes that final session.
6. **Given** a recurring booking or a booking for multiple seats, **When** it is made with a pack, **Then** each occurrence or seat consumes one session and the number booked cannot exceed the available balance.
7. **Given** a booking is made with a pack, **When** the booking email is sent, **Then** it shows the pack name, updated session balance and Manage pack link instead of payment details.
8. **Given** a purchase first reaches one remaining session, **When** its balance changes, **Then** the buyer receives one low-balance email; if it expires in seven days with sessions left, the buyer receives an expiry reminder.
9. **Given** a covered event requires host confirmation or booker email verification, **When** it is booked with a pack, **Then** those event requirements still apply.
10. **Given** a client books from the embedded booking experience, **When** they enter an eligible email, **Then** they can see and use matching packs as in the standard booking experience.

---

### User Story 3 - Share a pack across a practice (Priority: P2)

A practice coordinator creates a pack that covers public event types belonging to multiple practitioners. Buyers can use the pack with any listed practitioner, and each practitioner sees their own resulting bookings as usual.

**Why this priority**: Practices need to sell one coherent bundle across staff rather than maintaining separate packs for each practitioner.

**Independent Test**: Create a pack covering public event types owned by two practitioners, purchase it, and book one eligible event with each practitioner using the same pack.

**Acceptance Scenarios**:

1. **Given** a coordinator can create packs, **When** they search for public event types by practitioner or event title and select multiple practitioners’ event types, **Then** the pack’s sales page lists the covered events grouped by practitioner.
2. **Given** a purchased pack covers event types from multiple practitioners, **When** its holder books any covered event, **Then** the booking uses the pack regardless of which practitioner owns the event.
3. **Given** a coordinator adds another eligible event type to an existing pack, **When** a holder books after that change, **Then** the existing purchase can be used for the newly covered event.
4. **Given** an event type hidden from its practitioner’s public profile, **When** a coordinator searches for eligible events, **Then** that event type is not offered for selection.

---

### User Story 4 - Manage a pack and its sessions (Priority: P2)

A holder uses the Manage pack link to view the balance and booking history, add or remove up to five members, and find covered events. A host can review purchases, close a purchase, or adjust its balance with a recorded note.

**Why this priority**: Clients need to understand and share their balance, while hosts need to support purchases and handle offline payments.

**Independent Test**: Open a Manage pack link, add a member, verify that member can book, then remove them and verify they can no longer book; separately verify the host can close or adjust a purchase.

**Acceptance Scenarios**:

1. **Given** a valid Manage pack link, **When** it is opened, **Then** it shows the pack, remaining sessions, expiry, members, covered events, and past and upcoming sessions with links to their bookings.
2. **Given** a holder has fewer than five members, **When** they add a person by name and email, **Then** that email can use the pack; when the holder removes the member, that email can no longer use it.
3. **Given** a host creates an offline sale, **When** they add a holder with a name and email, **Then** the purchase is active immediately with the pack’s session count and validity.
4. **Given** a host closes a purchase, **When** a holder attempts a new booking with it, **Then** the pack cannot be used for that booking.
5. **Given** a host adjusts a purchase’s session balance, **When** the adjustment is saved with a note, **Then** the displayed balance reflects the adjustment and the change is attributable to the host.
6. **Given** a pack has purchases, **When** its owner archives it, **Then** it is no longer available for new purchases while existing purchases remain usable; when no purchases exist, the owner can delete it.
7. **Given** a host opens the holder list, **When** they view a purchase or make a closure or balance adjustment, **Then** they can see the buyer, members, balance, expiry, status and related bookings, and the change is recorded with the acting person, purchase and relevant booking.

---

### User Story 5 - Reschedule and cancel fairly (Priority: P2)

A client or host can reschedule or cancel a booking made with a pack using the existing booking actions. Rescheduling carries the session to the new booking; cancellation returns it to the pack. A host-requested reschedule returns the session so the client can book again.

**Why this priority**: Pack holders must be able to manage appointments without losing paid sessions unfairly.

**Independent Test**: Use a pack for a booking, reschedule it, then cancel another pack booking and verify the remaining balance changes according to each action.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack, **When** the client reschedules it, **Then** the new booking remains paid by the pack and no additional session is consumed.
2. **Given** a booking made with a pack, **When** the client or host cancels it before its start time, **Then** the session is returned to the purchase.
3. **Given** a host requests that a pack booking be rescheduled, **When** the original booking is cancelled, **Then** its session is returned and may be used for a new booking.
4. **Given** a purchase expires after an upcoming booking was made, **When** the booking takes place, **Then** the existing booking remains valid.

---

### Edge Cases

- A pack purchase is pending or payment fails: it cannot be used until payment succeeds.
- A pack expires or is closed after a booking has already been accepted: that booking remains valid, while new bookings are refused.
- A pack has exactly one session remaining and multiple clients try to book at once: no more than one confirmed booking can consume the last session.
- A client removes a member who already has an upcoming pack booking: the existing booking remains valid, but the removed member cannot make new pack bookings.
- A pack’s eligible event list changes after a purchase: the current list applies to new bookings; existing bookings are unaffected.
- A recurring series has more occurrences requested than available sessions: the Booker limits the series to the available number of sessions.
- A booking is rescheduled more than once: each replacement remains associated with the original consumed session, without consuming another session.
- A host archives a pack with active purchases: sales stop immediately and existing purchases continue to work within their validity and balance.
- Emails differ only in capitalization: they identify the same buyer or member.
- A host attempts to delete a pack with purchases: deletion is unavailable; the host can archive it instead.
- A buyer shares the Manage pack link: anyone with the link can access the pack management page; the buyer should treat it as private.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete their own packs. Deletion MUST be available only while a pack has no purchases.
- **FR-002**: A pack MUST include a title, unique owner-scoped public slug, optional description, 1–100 sessions, positive price, currency, optional validity of 30–730 days, a payment method already available to its owner, at least one eligible event type, and an optional purchase limit per email.
- **FR-003**: Pack owners MUST be able to select public event types across the instance by practitioner name, username or event title. Event types hidden from the practitioner’s public profile MUST not be selectable.
- **FR-004**: Owners MUST be able to add or remove eligible event types after a pack is purchased, and changes MUST apply to future bookings made with existing purchases.
- **FR-005**: A public sales page MUST show the pack’s price, sessions, validity and covered event types grouped by practitioner, and collect the buyer’s name and email.
- **FR-006**: A buyer MUST be able to pay through the pack owner’s selected, already-configured payment method. A purchase MUST remain unusable until payment succeeds.
- **FR-007**: After successful payment, a purchase MUST become active, receive its validity period measured from purchase time when applicable, and trigger a purchase confirmation email to the buyer with a Manage pack link.
- **FR-008**: A host MUST be able to add an offline purchase manually. It MUST be active immediately and use the pack’s session count and validity.
- **FR-009**: Every purchase MUST have a private Manage pack link. Its page MUST show pack details, remaining sessions, expiry, members, the full past and upcoming booking list with booking links, and covered events from which the holder can start a booking.
- **FR-010**: When a valid booking email is entered, the Booker MUST show active, unexpired purchases available to that email, prioritize packs covering the current event, display their balance and expiry, and show upcoming bookings made with each available pack.
- **FR-011**: If at least one available purchase covers the event, the Booker MUST preselect the eligible purchase that expires first. The client MUST be able to choose another eligible purchase or continue without a pack.
- **FR-012**: A booking MUST use a pack only when the purchase is active, unexpired, open, covers the event, has enough sessions, and the booking email matches the buyer or a current member. Otherwise, the pack MUST be rejected for that booking.
- **FR-013**: A booking accepted with a pack MUST not charge the event’s separate price, MUST be treated as paid, and MUST continue to respect the event’s confirmation and booking rules.
- **FR-014**: A confirmed pack booking MUST consume one session without making booking confirmation wait for balance display updates. Concurrent bookings MUST never consume more sessions than are available.
- **FR-015**: For recurring bookings, each occurrence MUST count as a separate booking and consume one session; the number of occurrences MUST not exceed the remaining balance.
- **FR-016**: For events with multiple seats, each seat booked with a pack MUST consume one session.
- **FR-017**: The pack purchase price MUST be the only charge for a covered booking, regardless of the event’s own price, duration or practitioner.
- **FR-018**: Cancelling a pack booking before its start time, by the client or host, MUST return its session to the purchase.
- **FR-019**: Rescheduling a pack booking MUST carry the existing session to the replacement booking without consuming another session.
- **FR-020**: A host-requested reschedule MUST return the session to the purchase so the client can book again.
- **FR-021**: Expiring a purchase MUST not invalidate its already accepted upcoming bookings.
- **FR-022**: A holder MUST be able to add and remove up to five members by name and email. Members MUST be able to book with the pack under the same eligibility rules as the buyer, but MUST not manage membership. Members MUST not receive notification emails when added in v1.
- **FR-023**: Pack owners MUST be able to view their purchases, buyers, members, balances, expiry, status and associated bookings; close a purchase; and adjust its session balance with a note. Closed purchases MUST not be usable for new bookings.
- **FR-024**: Buyers MUST receive an email after purchase containing pack details, session count, expiry and the Manage pack link.
- **FR-025**: Booking emails for pack bookings MUST show the pack name, remaining sessions after the booking and the Manage pack link in place of payment details.
- **FR-026**: The buyer MUST receive a low-balance email when one session remains and an expiry reminder seven days before expiry when sessions remain.
- **FR-027**: Pack-related session adjustments and purchase lifecycle actions MUST be attributable to an actor and purchase; booking-related actions MUST also be attributable to the booking.
- **FR-028**: The feature MUST be controllable by an instance-level feature setting that is off by default during beta and enabled by default at general availability.
- **FR-029**: Packs MUST be available in the web booking experience and embed. Pack booking support in the platform API and platform booking atoms is out of scope for v1.

### Key Entities *(include if feature involves data)*

- **Session pack**: An owner’s offer defining its price, currency, number of sessions, validity, payment method, purchase limit and covered event types.
- **Pack purchase**: A buyer’s active or pending entitlement to a fixed number of sessions, with its balance, expiry, status and private management link.
- **Pack member**: A person identified by name and email who is allowed by the buyer to use a purchase.
- **Pack booking**: A booking or seat that consumes a session from a purchase, and may be returned or carried to a rescheduled booking.
- **Eligible event type**: A public event that a pack purchase may be used to book, selected by the pack owner.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host who has a payment method configured can create and publish a pack in under five minutes.
- **SC-002**: A buyer can complete a pack purchase and make their first eligible booking without creating a Cal.diy account or entering a redemption code.
- **SC-003**: In all booking outcomes, the number of sessions consumed from a purchase never exceeds its purchased and manually adjusted available balance.
- **SC-004**: A client can identify available packs and their remaining sessions from the booking flow after entering an eligible email, without leaving the booking flow.
- **SC-005**: Cancelling a pack booking before its start restores one session, and rescheduling it consumes no additional session.
- **SC-006**: A pack purchase can be used across every eligible practitioner selected by its owner, and each resulting booking appears to its practitioner.
- **SC-007**: At least 90% of beta participants who attempt to create, purchase and use a pack can complete each task without staff intervention.
- **SC-008**: Pack-related support requests about paying again for already-purchased sessions decrease by at least 50% among beta participants compared with their pre-beta baseline.

## Assumptions

- The four unresolved PRD questions are decided for v1 as follows: coupon entry is deferred; pack details are not added to external calendar descriptions; archived packs disappear from public sales surfaces immediately; and per-member session caps are deferred.
- Anyone who has the private Manage pack link can view the pack and perform holder actions. The buyer is responsible for keeping the link private; members can book but cannot add or remove members.
- Pack holder and member identity is determined by a case-insensitive email match. The Booker lookup exposes only purchases matching the entered email and does not require a new Cal.diy account.
- A per-email purchase limit applies to completed active purchases; pending or failed checkouts do not use up a purchase slot.
- When choosing a default among eligible packs, dated expiries sort before packs without an expiry; packs without an expiry sort last.
- Validity starts when payment succeeds, or immediately when a host manually adds an offline purchase. A pack with no expiry remains usable until closed or depleted.
- A host’s payment method must already be configured and usable for paid event types. Partial refunds of unused sessions are not supported in v1; the host handles provider refunds and closes the purchase in Cal.diy.
- Existing event-type confirmation, email verification, booking limits, notice periods and seat rules continue to apply to bookings made with packs.
- The feature is delivered to web and embed booking experiences; subscriptions, gift balances, API v2 and platform atoms are excluded from v1.
- The beta target is 2027-02-22 and general availability is targeted for v6.5 on 2027-04-12; release dates do not change the functional scope in this specification.
