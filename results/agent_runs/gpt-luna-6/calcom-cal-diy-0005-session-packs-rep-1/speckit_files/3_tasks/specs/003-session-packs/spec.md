# Feature Specification: Session Packs

**Feature Branch**: `[not created]`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: Approved PRD for Session Packs, selling prepaid bundles of sessions

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and sell a pack (Priority: P1)

A host or practice coordinator creates a pack with a title, description, number of sessions, price, currency, validity period, payment option, and the event types where sessions may be used. They publish it and share its public sales page. A buyer enters their name and email, pays, and receives confirmation and a private link to manage the pack. A coordinator can include public event types owned by several practitioners.

**Why this priority**: Selling a pack is the starting point for the feature’s value: replacing off-platform package sales and manual tracking.

**Independent Test**: Create a pack covering one or more public event types, purchase it through the sales page using an available payment option, and verify that the buyer receives an active pack and can view its balance.

**Acceptance Scenarios**:

1. **Given** a host has an installed payment option and at least one eligible public event type, **When** they create and publish a pack with valid details, **Then** the pack has a public sales page showing its price, sessions, validity, and covered event types.
2. **Given** a published pack, **When** a buyer completes payment with their name and email, **Then** the purchase becomes active, its session total is fixed to the purchased amount, its expiry is based on the purchase date and stated validity, and the buyer receives a confirmation with a Manage pack link.
3. **Given** a practice coordinator can create packs, **When** they select public event types belonging to different practitioners, **Then** buyers can use the pack with each selected event type and the sales page groups the eligible event types by practitioner.
4. **Given** a host accepts cash or a bank transfer, **When** they manually add a holder to a pack, **Then** the holder has an active purchase with the pack’s session total.
5. **Given** a pack has no purchases, **When** its owner deletes it, **Then** it is no longer available for sale. **Given** it has one or more purchases, **When** its owner archives it, **Then** it stops being sold and existing active purchases remain usable.
6. **Given** the instance administrator enables Session Packs, **When** an eligible host opens their public profile, **Then** active packs are available from a Packs tab. Archived packs are absent from public discovery immediately.
7. **Given** an owner edits or duplicates a pack, **When** they save the change, **Then** the edited or copied pack is available with its saved details, while existing purchases retain their original session total.

---

### User Story 2 - Book using a pack (Priority: P1)

A pack holder or member books an eligible event using their email address. The booking experience shows eligible packs and remaining sessions, preselects the eligible pack that expires soonest, and allows the client to use it or pay normally. Booking with a pack removes the event’s separate payment step. Hosts continue to receive and manage the booking as usual.

**Why this priority**: The main client benefit is using prepaid sessions without entering a code, creating an account, or paying again at each booking.

**Independent Test**: Purchase or manually add an active pack, book an eligible event using the associated email, and verify that one session is used and no event-level charge is taken.

**Acceptance Scenarios**:

1. **Given** an email associated with an active, unexpired pack covering the selected event, **When** the client enters that email, **Then** they see the pack’s remaining sessions, expiry, and upcoming bookings made with it.
2. **Given** multiple eligible packs, **When** the pack choices are shown, **Then** the pack expiring soonest is preselected and the client can select another pack or continue with normal payment.
3. **Given** the client selects a pack, **When** they confirm an eligible booking, **Then** no event-level payment is requested, the booking is treated as paid, and the confirmation shows the pack name and remaining session balance.
4. **Given** the event requires host confirmation or has email verification, booking limits, minimum notice, or seat rules, **When** the client books using a pack, **Then** those event rules still apply.
5. **Given** a recurring booking or a seated event, **When** the client books using a pack, **Then** each occurrence or each seat consumes one session, and recurring occurrences are limited to the available sessions.
6. **Given** two booking attempts compete for the last available session, **When** both are submitted, **Then** no more than one confirmed booking consumes that session.
7. **Given** a pack is closed, expired, depleted, does not cover the event, or is associated with a different booking email, **When** a client attempts to use it, **Then** the booking cannot consume that pack and the client receives a clear explanation.
8. **Given** a booking is made with a pack, **When** the attendee and organizer receive booking messages, **Then** each message identifies the pack, shows the remaining sessions, and links to Manage pack in place of payment details.

---

### User Story 3 - Manage pack access and balance (Priority: P2)

A holder opens the Manage pack link to review their balance, expiry, members, and past or upcoming bookings. They can add up to five people by name and email or remove them. A member can book with the pack but cannot change its membership. The owner can review holders, close a purchase, and adjust its sessions with a recorded note.

**Why this priority**: Shared access supports families and teams, while self-service balance and holder management reduce administrative work for hosts.

**Independent Test**: Open a purchased pack’s management page, add a member, book using the member’s email, remove the member, and verify the pack owner can view the purchase and make an annotated balance adjustment.

**Acceptance Scenarios**:

1. **Given** a valid Manage pack link, **When** the holder opens it, **Then** they see pack details, remaining sessions, expiry, members, and past and upcoming pack bookings with links to those bookings.
2. **Given** fewer than five members, **When** the holder adds a person with a name and email, **Then** that email can use the pack for covered bookings. When the holder removes a member, that email can no longer use the pack.
3. **Given** a member uses their email to book, **When** the booking is completed, **Then** the member can use the pack in the same way as the holder but cannot add or remove members.
4. **Given** the pack owner opens the holder list, **When** they inspect a purchase, **Then** they can see buyer and member details, status, expiry, used and remaining sessions, and associated bookings.
5. **Given** the owner closes a purchase or adjusts its balance, **When** the action is completed, **Then** the purchase can no longer be used if closed, and a session adjustment includes the owner’s note.
6. **Given** a purchase, redemption, return, reschedule carry-over, adjustment, or closure occurs, **When** the owner reviews its activity, **Then** the actor and relevant purchase, booking, and before-and-after balance are traceable.

---

### User Story 4 - Reschedule, cancel, and keep balances fair (Priority: P2)

A client or host can reschedule or cancel a pack booking through the usual booking experience. A reschedule carries the existing session to the new booking. A cancellation restores the session. A host-requested reschedule returns the session so the client can choose a new time.

**Why this priority**: Pack holders need the same flexibility they have for ordinary bookings and should not lose prepaid value when plans change.

**Independent Test**: Book with a pack, reschedule the booking, and verify the balance is unchanged; then cancel a pack booking and verify one session is restored.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack, **When** the client reschedules it, **Then** the new booking remains covered by the pack and the move does not consume an additional session.
2. **Given** a booking made with a pack, **When** the client or host cancels it before its start time, **Then** the session is returned to the pack.
3. **Given** a host requests that a booking be rescheduled, **When** the original booking is cancelled, **Then** its session is returned for the client to use on a later booking.
4. **Given** a pack expires after a booking has already been made, **When** that upcoming booking takes place, **Then** the booking remains valid and is not cancelled because of the pack expiry.

---

### User Story 5 - Receive balance reminders (Priority: P3)

A buyer receives a reminder when one session remains and an expiry reminder seven days before a pack expires if it still has sessions. These reminders help the buyer use the pack and give the latest balance information a clear path back to pack management.

**Why this priority**: Reminders help buyers avoid losing track of unused sessions and reduce balance questions to the host.

**Independent Test**: Create test purchases that reach one remaining session and that are seven days from expiry with sessions remaining, and verify the buyer receives the corresponding reminder.

**Acceptance Scenarios**:

1. **Given** an active purchase reaches one remaining session, **When** its balance is updated, **Then** the buyer receives a low-balance reminder.
2. **Given** an active purchase has sessions remaining and is seven days from expiry, **When** the reminder is due, **Then** the buyer receives an expiry reminder.
3. **Given** a purchase has no sessions remaining or no expiry, **When** reminder eligibility is evaluated, **Then** it does not receive an expiry reminder.

---

### Edge Cases

- A pack has no expiry; its active balance remains usable until depleted or closed.
- A purchase reaches its expiry time with unused sessions; it can no longer be used for new bookings, but already booked upcoming sessions remain valid.
- A purchase is pending payment; it is not available for booking until payment succeeds.
- The selected event type is removed from a pack after a client buys it; the updated eligibility applies to existing purchases.
- A host changes a pack’s session count after purchase; existing purchases keep the session total they had when bought.
- A pack is depleted, closed, or its purchase limit per email has been reached; further bookings or purchases using that pack are prevented as applicable.
- The holder tries to add a sixth member or duplicate an existing member email; the change is rejected without altering current access.
- A booking is cancelled through any supported cancellation path; its used session is returned once, without creating duplicate balance.
- A client chooses not to use an available pack; the event’s normal price and payment flow remain available.
- A public profile or sales page lists an archived pack; archived packs are removed from sale and public discovery immediately.
- A holder or member enters an email that differs from the email associated with their access; the pack is not offered for that booking.
- A payment fails or is abandoned; the purchase remains unavailable for booking and no purchase confirmation is sent.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be available only when enabled for the instance. When enabled, a user with an installed payment option MUST be able to manage packs.
- **FR-002**: A pack owner MUST be able to create, edit, duplicate, archive, and delete packs. A pack with purchases MUST NOT be deletable; it MUST be archivable so new sales stop while existing purchases remain usable.
- **FR-003**: A pack MUST have a title, unique owner-scoped public address, optional description, session count from 1 to 100, positive price, currency, optional validity from 30 to 730 days, payment option, and at least one eligible event type. It MAY have a maximum number of purchases per buyer email.
- **FR-004**: The owner MUST be able to choose any public event type that is not hidden from its owner’s profile, including event types owned by other practitioners on the same instance. They MUST be able to search by practitioner name, username, or event title.
- **FR-005**: Changes to a pack’s eligible event types MUST apply to existing purchases. The pack’s session count at purchase MUST remain fixed for that purchase if the pack definition is later edited.
- **FR-006**: An active pack MUST appear in the owner’s public profile Packs tab and have a public sales page. The sales page MUST show its covered event types grouped by practitioner, with practitioner name and image, as well as the pack’s purchase details. An archived pack MUST disappear from public discovery immediately.
- **FR-007**: A buyer MUST be able to purchase a pack by providing their name and email and paying through the payment option selected by the owner, using that owner’s existing payment account. A purchase awaiting payment MUST NOT be usable.
- **FR-008**: After payment succeeds, the purchase MUST become active, receive an expiry based on its validity when applicable, and trigger a purchase confirmation to the buyer with the Manage pack link. A failed or abandoned payment MUST NOT activate the purchase.
- **FR-009**: The pack owner MUST be able to manually add an active purchase for a pack paid for outside the service.
- **FR-010**: Every purchase MUST have a private Manage pack link. Its holder MUST be able to see pack details, balance, expiry, members, and past and upcoming associated bookings, and start a booking for an eligible event.
- **FR-011**: The holder MUST be able to add and remove up to five members by name and email. Members MUST be able to book with the pack but MUST NOT be able to change its membership. Adding a member MUST NOT send them an email in this release.
- **FR-012**: The holder and members MUST be identified for pack eligibility by case-insensitive email matching. A pack MUST be offered only for an active, unexpired purchase associated with the entered buyer or member email.
- **FR-013**: For an eligible email and event, the booking experience MUST show matching purchases, their session balance and expiry, and upcoming bookings made with them. It MUST preselect the eligible purchase expiring soonest and allow the client to choose another pack or pay normally.
- **FR-014**: Before accepting a pack for a booking, the service MUST confirm the purchase is active and unexpired, covers the event, has an available session, and matches the booking email to the buyer or a current member. If any condition fails, the pack MUST NOT be applied and the client MUST receive a clear error.
- **FR-015**: A booking using a pack MUST bypass the event’s separate payment and be treated as paid. The event’s other booking rules, including confirmation and email verification, MUST continue to apply.
- **FR-016**: Each completed occurrence in a recurring booking and each attendee seat in a seated event MUST consume one session. Recurring booking choices MUST be capped at the available balance. Concurrent booking attempts MUST NOT cause more pack bookings to be confirmed than available sessions.
- **FR-017**: A pack booking MUST consume no more than one session per occurrence or seat, and the pack price MUST be the only price charged for the covered booking, regardless of the event’s own price, duration, or practitioner.
- **FR-018**: Cancelling a pack booking before its start time MUST return its session to the purchase. Returning a session MUST happen no more than once for the same booking.
- **FR-019**: Rescheduling a pack booking MUST keep the new booking covered by the same purchase without consuming an additional session. A host-requested reschedule MUST return the session for the client to use on a later booking.
- **FR-020**: Expiry MUST prevent new bookings with a purchase but MUST NOT affect bookings already made before expiry.
- **FR-021**: The pack owner MUST be able to see the purchases for their packs, including buyer and member details, purchase status, expiry, used and remaining sessions, and associated bookings. The owner MUST be able to close a purchase or adjust its session balance with a note.
- **FR-022**: Booking confirmations MUST identify that the booking was paid with a pack, show the pack title and remaining session balance, and provide the Manage pack link. The same information MUST be available in attendee and organizer booking messages.
- **FR-023**: The buyer MUST receive a low-balance notification when one session remains and an expiry reminder seven days before expiry when sessions remain.
- **FR-024**: A purchase, booking redemption, return, reschedule carry-over, manual adjustment, or closure MUST be traceable with the acting party, affected purchase, relevant booking when applicable, and balance before and after the action.
- **FR-025**: Session Packs MUST be available in the web booking experience and embed. It MUST NOT be available through API v2 or Platform atoms in this release.
- **FR-026**: Coupons, subscriptions, partial refunds through the payment provider, cash balances, and per-member usage caps MUST NOT be part of this release. A host who refunds outside the service MUST be able to close the associated purchase.

### Key Entities *(include if feature involves data)*

- **Pack**: A saleable offer owned by a host or coordinator; includes its public details, price, session count, validity, payment option, eligible event types, and sale status.
- **Purchase**: A buyer’s instance of a pack; includes the buyer’s identity, fixed session total, sessions used, status, expiry, and private management access.
- **Pack member**: A person identified by name and email who has been given booking access to a purchase by its holder.
- **Redemption**: The record of a session used by a booking, returned after cancellation, or carried to a replacement booking after rescheduling.
- **Booking**: A scheduled event associated with a pack purchase when the holder or a member uses a session.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of hosts in usability evaluation can create and publish a valid pack in under five minutes.
- **SC-002**: At least 90% of buyers in usability evaluation can complete a pack booking in under three minutes after selecting an eligible event, without entering a redemption code or creating an account.
- **SC-003**: In concurrency and balance validation, confirmed pack bookings never exceed the number of sessions purchased plus any owner-recorded session adjustments.
- **SC-004**: At least 95% of eligible test bookings show the correct available pack and balance for the entered email before the client submits the booking.
- **SC-005**: In usability evaluation, at least 90% of pack holders can find their balance and upcoming pack bookings without host assistance.
- **SC-006**: During the beta, the number of support requests about paying again for a previously purchased session decreases by at least 30% among participating practices compared with their pre-beta baseline.

## Assumptions

- The feature is disabled by default during beta, can be enabled by an instance administrator, and is enabled by default at general availability.
- A valid installed payment option and its existing payment account are required to publish a pack for paid checkout. The owner can record purchases paid outside the service manually.
- Email is the pack identity used for matching buyers and members, consistent with the existing attendee model. Matching is case-insensitive; event-level email verification remains in force when configured. The Manage pack link grants access to whoever possesses it, so the holder is responsible for sharing it only with trusted people.
- A pack’s validity countdown starts when payment succeeds or when an owner manually creates an active purchase. Packs without a validity period do not expire.
- Editing pack eligibility affects all purchases immediately, while editing pack terms does not retroactively change a purchase’s fixed session total.
- A purchase-per-email limit applies to completed purchases associated with that buyer email, not to members or individual bookings.
- Archived packs disappear from public profile discovery and sales immediately; existing purchases continue under their current terms.
- Organizer calendar descriptions do not gain pack details in this release; pack details appear in Cal.diy booking and management experiences and booking messages.
- Coupons, partial refunds through a payment provider, subscriptions, per-member session caps, API v2, and Platform atoms are out of scope for this release. Manual closure is the in-service action after an external refund.
- Any session balance adjustment is entered by the pack owner with a note and is included in the purchase’s activity history.
- Product outcomes will be measured during the design-partner beta and compared with baseline results where available.
