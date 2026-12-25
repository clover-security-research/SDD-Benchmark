# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Session Packs: let a host define a pack of sessions with a price, validity and covered event types, sell it from a public page through an existing payment app, and let clients spend sessions from it when booking by email, with no account and no code. Source: Product Requirements Document 'Session Packs — sell sessions in bundles' (approved for build; beta 2027-02-22, GA in v6.5 on 2027-04-12)."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Client books a covered session with a pack, without paying again or entering a code (Priority: P1)

A client who has bought a pack opens an event type that the pack covers, picks a time, and enters the email address they bought the pack with. A **Your sessions** panel shows their pack and how many sessions are left. They confirm the booking. No payment is requested, no code is typed, and one session is used.

**Why this priority**: This is the core value of the feature. Clients stop paying at every booking, and hosts stop tracking balances in spreadsheets. Without it, a pack is only a sales product with no benefit at booking time.

**Independent Test**: Create an active pack with a balance for an email address, then book a covered event type with that email. The booking is confirmed with no payment step, and the pack balance is one lower.

**Acceptance Scenarios**:

1. **Given** an active, unexpired pack covering event type E with 7 of 10 sessions left, **When** the client enters the buyer's email on the booking form for E and the email is verified (see FR-010), **Then** the Your sessions panel shows the pack title, "7 of 10 left", and the expiry date, with the pack pre-selected, the price and payment step are hidden, and the button reads "Book with pack".
2. **Given** the same pack is selected, **When** the client confirms the booking, **Then** the booking is confirmed without any payment request, and the confirmation screen and email show "Paid with [pack title] · 6 left".
3. **Given** the client's email matches no pack covering the event type, **When** they fill in the booking form, **Then** the Your sessions panel does not appear and the booking follows the event type's normal payment rules.
4. **Given** a pack is pre-selected, **When** the client unticks it, **Then** the booking follows the event type's normal payment rules.
5. **Given** the client's email is a member email on a pack (added by the buyer), **When** they enter it on a covered event type, **Then** the panel appears and the booking can use that pack exactly as the buyer could.
6. **Given** the email has not been verified, **When** the client enters it, **Then** no pack name, balance, expiry or booking list is shown, and the pack cannot be selected.

---

### User Story 2 - Host creates a pack and sells it from a public sales page (Priority: P1)

A host defines a pack (title, number of sessions, price, currency, validity, payment app, and the event types it covers), saves it, and shares its public sales page. A client enters their name and email, pays through the chosen payment app, and receives a confirmation email with a link to manage the pack.

**Why this priority**: Without a way to sell packs, nothing else can be used. It is the second half of the P1 value and needed for the beta.

**Independent Test**: As a host with a payment app installed, create a pack, open its public sales page as a new visitor, complete a test payment, and confirm the purchase is active with the expected balance and a confirmation email.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app, **When** they save a pack with a title, 1–100 sessions, a price above zero, a currency, a validity of 30–730 days or no expiry, and at least one covered event type, **Then** the pack is saved and its public sales page is reachable, and it appears on the host's public profile.
2. **Given** a pack with no covered event types, **When** the host tries to save it, **Then** saving is refused with a message that at least one event type is required.
3. **Given** a visitor on the sales page who enters name and email and completes payment, **When** the payment provider reports success, **Then** the purchase becomes active, its expiry is set from the validity period, and the buyer receives a "Pack purchased" email with the pack, the session count, the expiry and a manage link.
4. **Given** a visitor who starts checkout but does not pay, **When** the checkout ends, **Then** the purchase never becomes active and none of its sessions can be used.
5. **Given** a host with no installed payment app, **When** they create a pack, **Then** they cannot choose a payment app for online sales, though they may still record manual holders (User Story 6).

---

### User Story 3 - Practice coordinator sells one pack for several practitioners (Priority: P2)

A coordinator at a studio, clinic or tutoring centre creates one pack and adds event types from several practitioners on the same instance. Clients buy it once and book with any of those practitioners. Each practitioner sees the resulting bookings in their own Bookings list, labelled "Paid with pack".

**Why this priority**: This is the main reason for the design partner Kinetic Pilates Collective, but a single-host pack already delivers value, so it follows the P1 stories.

**Independent Test**: As a coordinator, create a pack covering event types owned by two different hosts on the same instance. Buy it once and book one session with each host. Both bookings are confirmed and the balance drops by two.

**Acceptance Scenarios**:

1. **Given** the coordinator is choosing event types for **Valid for**, **When** they search by host name, username or event type title, **Then** results include only public event types that are not hidden from their host's profile, and each result shows its host.
2. **Given** a pack covering event types of two hosts, **When** a client books a session with each host, **Then** both bookings are confirmed, each one uses one session, and each host sees the booking in their Bookings list labelled "Paid with pack".
3. **Given** clients already hold a pack, **When** the coordinator adds a new event type to it, **Then** those clients can book that event type immediately, without buying again.
4. **Given** clients have upcoming bookings on an event type the coordinator removes from the pack, **When** the removal is saved, **Then** those existing bookings stay in place, and no new bookings can be made on that event type with the pack.
5. **Given** the sales page of a multi-host pack, **When** a visitor views it, **Then** the covered event types are listed grouped by host, with each host's name and avatar.

---

### User Story 4 - Buyer adds family members and checks the balance (Priority: P2)

The buyer opens the **Manage pack** page from their email link. It shows the pack, sessions left, expiry, members, every past and upcoming session with a link to its booking, and a **Book with this pack** action. The buyer can add up to five members by name and email, and remove them. Members can then book with the pack from their own email, and they are not emailed about it.

**Why this priority**: Brightpath Tutoring's parents and siblings share one block, and the balance check replaces the "where is my pass?" question.

**Independent Test**: Buy a pack, add a member, then have the member book a covered event type with their own email. The booking uses the buyer's pack, and the Manage pack page lists it.

**Acceptance Scenarios**:

1. **Given** the buyer has the Manage pack link, **When** they open it, **Then** they see the pack title, sessions used and left, expiry, members, and the full list of past and upcoming sessions, each linking to its booking.
2. **Given** the buyer has fewer than five members, **When** they add a member by name and email, **Then** the member is saved and can book with the pack; no email is sent to the member.
3. **Given** the buyer already has five members, **When** they try to add another, **Then** the addition is refused with a message explaining the limit.
4. **Given** a member is removed, **When** they try to book with the pack, **Then** the booking is refused with "This pack can't be used for this booking." Their existing bookings are unaffected.
5. **Given** a member who opens the Manage pack link, **When** they look for member controls, **Then** they can see the pack and its sessions but cannot add or remove members (FR-032).

---

### User Story 5 - Client reschedules or cancels a pack booking, and the session is handled fairly (Priority: P2)

A client reschedules or cancels a pack booking from its booking page, exactly as they would any booking. A reschedule keeps the session on the pack. A cancellation returns the session to the pack. When a host requests a reschedule, or rejects a booking that required confirmation, the session is returned.

**Why this priority**: Harbourline Counselling needs clients to move appointments freely without losing a paid session. Without this, the feature punishes normal booking changes.

**Independent Test**: Book with a pack, reschedule the booking, and check the balance is unchanged. Then cancel it and check the balance goes up by one.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack, **When** the client reschedules it to a new time on a covered event type, **Then** the new booking uses the same pack and the balance does not change.
2. **Given** a booking made with a pack, **When** the client or the host cancels it, **Then** the session returns to the pack and the balance goes up by one.
3. **Given** a booking made with a pack, **When** the host uses **Request reschedule**, **Then** the session is returned and the client can book again with the pack.
4. **Given** a booking made with a pack on an event type that requires confirmation, **When** the host rejects it, **Then** the session is returned.
5. **Given** a reschedule that would move the booking to an event type the pack does not cover, **When** the client confirms, **Then** the reschedule is refused.

---

### User Story 6 - Host oversees holders and corrects balances (Priority: P3)

The host opens **Packs → Holders** to see every purchase of their packs: buyer, members, sessions used and left, expiry, status, and each booking made with it. They can add a holder for a pack paid in cash or by bank transfer, adjust a balance with a note, close a purchase, archive a pack, or delete a pack that has no purchases.

**Why this priority**: Needed for a host to run packs day to day and to handle offline payments and refunds, but the core booking flow works without it.

**Independent Test**: Add a manual holder, adjust their balance with a note, close the purchase, and confirm that bookings can no longer be made with it and that the adjustment is recorded.

**Acceptance Scenarios**:

1. **Given** a host, **When** they add a holder manually, **Then** the purchase is active immediately and no payment is requested.
2. **Given** a holder's purchase, **When** the host adjusts the number of sessions with a note, **Then** the balance changes accordingly, the note and the before and after values are recorded, and the balance never goes below zero or above the purchase total.
3. **Given** a closed purchase, **When** the holder tries to book, **Then** the booking is refused. Their existing bookings are unaffected.
4. **Given** a pack with at least one purchase, **When** the host tries to delete it, **Then** deletion is refused and the host is offered archiving.
5. **Given** an archived pack, **When** a visitor opens its sales page, **Then** no purchase can be started, but existing holders can still book with it.

---

### User Story 7 - Recurring and seated bookings use one session per occurrence or seat (Priority: P3)

A parent books a weekly lesson for a term with a pack. The booker limits the number of occurrences to the sessions left, and each occurrence uses one session. For a seated event, each seat booked with a pack uses one session.

**Why this priority**: Brightpath's weekly lessons depend on it, but single bookings deliver value first.

**Independent Test**: With a pack holding 3 sessions, set up a weekly recurring covered event type for 5 occurrences. The booker offers at most 3, and booking them uses all 3.

**Acceptance Scenarios**:

1. **Given** a recurring covered event type and a pack with 3 sessions left, **When** the client sets up 5 occurrences, **Then** the booker caps the occurrences at 3 and does not allow more.
2. **Given** a recurring booking of 3 occurrences, **When** it is confirmed, **Then** each occurrence is a separate booking that uses one session, and the balance drops by 3.
3. **Given** a seated covered event type and a pack with 2 sessions left, **When** a client books 3 seats with the pack, **Then** the booking is refused, because each seat needs one session.

---

### Edge Cases

- **Last session, two submissions at once**: When two bookings are submitted with the same pack at the same moment and only one session remains, exactly one succeeds and the other is refused. The balance never goes below zero.
- **Pack expires while the form is open**: If the pack expires between showing the panel and submitting the booking, the booking is refused with the same message as an invalid pack, and the client can pay normally.
- **Email case differences**: "Ana@Example.com" and "ana@example.com" match the same buyer.
- **Pack edited after sales**: Changing the pack's session count or price affects only new purchases. Existing purchases keep their original session total.
- **Purchase expires with upcoming bookings**: Existing upcoming bookings are unaffected and still happen. No new pack bookings are possible.
- **Event type removed, hidden or deleted after being covered**: No new bookings can be made on it with the pack. Existing bookings and purchases are unaffected.
- **Payment succeeds but the confirmation email fails**: The purchase is still active, and the email is retried or logged for the host.
- **Booking created but a side effect fails** (for example, the notification or audit entry): The booking stands and the client is not told it failed. The failure is logged. The session is never double-counted or lost (see Assumptions).
- **Unverified email**: No pack details are disclosed and no pack booking is accepted until the email is verified.
- **Booker email verification enabled on the event type**: The usual verification still applies on top of pack verification.
- **Booking limits, minimum notice and "requires confirmation"**: These event type settings still apply to pack bookings.
- **Refund**: A host who refunds a purchase in the payment provider's dashboard closes the purchase in Cal.diy. Existing bookings remain.
- **Member removed while a booking is upcoming**: The existing booking stays. Only new bookings are blocked.
- **Booking a non-covered event type with a pack**: The booking is refused, whatever the event type's price.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions (host)**

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete packs from a Packs area of their account.
- **FR-002**: A pack MUST have a title, a unique slug per host, an optional description, a number of sessions from 1 to 100, a price greater than zero in the smallest currency unit, a currency, a validity of 30 to 730 days from purchase or no expiry, a payment app the host has installed, at least one covered event type, and an optional limit on the number of purchases per email address.
- **FR-003**: Deleting a pack MUST be refused when it has at least one purchase. Archiving a pack MUST stop new sales but MUST leave existing purchases usable.
- **FR-004**: Covered event types MUST be chosen from public event types on the instance, searchable by host name, username and event type title. Event types hidden from their host's profile MUST NOT appear in results.
- **FR-005**: Editing the covered event types MUST apply immediately to existing purchases. Removing an event type MUST NOT cancel existing bookings.
- **FR-006**: The public sales page MUST list the covered event types grouped by host, with each host's name and avatar.
- **FR-007**: A pack with no covered event types MUST NOT be saveable.

**Purchase**

- **FR-008**: The sales page MUST collect the buyer's name and email and start a checkout through the pack's payment app, using the host's existing payment app connection. The purchase MUST be recorded as pending until payment is confirmed.
- **FR-009**: When payment is confirmed, the purchase MUST become active, its expiry MUST be set from the pack's validity, and a "Pack purchased" email MUST be sent to the buyer. A pending purchase MUST never allow bookings.
- **FR-010**: Pack details (title, balance, expiry, upcoming bookings) MUST be shown, and a pack MUST be usable for booking, only after the person has verified control of the email address they entered. Verification uses the mechanism the booking form already uses for booker email verification, or a one-time code sent to that address when that mechanism is not enabled.
- **FR-011**: Hosts MUST be able to add a purchase manually for a pack paid in cash or by bank transfer. Manually added purchases MUST be active immediately, with no payment request.
- **FR-012**: Every purchase MUST have a manage link, which shows the pack, balance, expiry, members, and the full list of past and upcoming sessions (each linking to its booking). The page MUST offer **Book with this pack**, which lists the covered event types and pre-selects the pack when the client continues.
- **FR-013**: Pack balance and booking details MUST only be visible to a verified pack holder or member (FR-010), or to anyone holding the manage link. The manage link MUST NOT be included in any email sent to someone other than the buyer.

**Booking with a pack**

- **FR-014**: When a client enters an email address on a booking form for a covered event type, the form MUST show a Your sessions panel listing every active, unexpired pack for that email whose buyer or member address matches, covering the event type first. Each entry MUST show the pack title, host, sessions left, expiry, and the upcoming sessions already booked with it.
- **FR-015**: When at least one pack covers the event type, the pack that expires first MUST be pre-selected. The client MUST be able to untick it or choose another pack.
- **FR-016**: When a pack is selected, the price and payment steps MUST be hidden and the button MUST read "Book with pack".
- **FR-017**: A booking with a pack MUST be accepted only when the pack purchase is active, unexpired, covers the event type, has at least one session left, and the booking email is the buyer's or a member's email, and that email is verified. Otherwise the booking MUST be refused with "This pack can't be used for this booking."
- **FR-018**: A booking with a pack MUST skip the event type's payment step entirely. No payment is requested, and the booking is marked as paid. "Requires confirmation", booking limits, minimum notice, booker email verification and seating MUST continue to apply as configured on the event type.
- **FR-019**: Checking that a session is available and claiming it MUST happen together, as one step, when the booking request is accepted. Two concurrent requests MUST NOT be able to use the same last session. The number of sessions used on a purchase MUST never exceed its session total.
- **FR-020**: The booking confirmation screen and confirmation email for a pack booking MUST show "Paid with [pack title] · [N] left", where N is the balance after this booking, with a link to the Manage pack page.
- **FR-021**: A recurring booking MUST create one booking per occurrence, and each occurrence MUST use one session. The booker MUST cap the number of occurrences at the sessions left.
- **FR-022**: A seated booking with a pack MUST use one session per seat. If the balance is less than the number of seats, the booking MUST be refused.
- **FR-023**: Covered event types MUST be booked without any further charge, regardless of their own price, duration or host.

**Reschedule, cancel and return**

- **FR-024**: Cancelling a pack booking, by the client or the host, MUST return its session to the purchase, so that the balance goes up by one and the session is marked returned.
- **FR-025**: Rescheduling a pack booking MUST keep the session on the same purchase without using another one. The new booking MUST keep the pack link, and its use MUST be recorded as carried over, not as a new use.
- **FR-026**: When a host uses **Request reschedule**, the session MUST be returned, and the client MUST be able to book again with the pack.
- **FR-027**: When a host rejects a pack booking that required confirmation, the session MUST be returned.
- **FR-028**: A reschedule of a pack booking MUST be refused when the new event type is not covered by the pack.
- **FR-029**: Expiry or closure of a purchase MUST NOT cancel or change its upcoming bookings.

**Holders and members**

- **FR-030**: A buyer MUST be able to add up to five members by name and email, and remove them, from the Manage pack page.
- **FR-031**: Members MUST be able to book with the pack, and MUST NOT be sent any email about the pack in this release.
- **FR-032**: Only the buyer MAY add or remove members. Members MUST NOT be able to add or remove members, including themselves. Members MAY view the pack and book with it.
- **FR-033**: A host MUST be able to view **Holders** for each of their packs: buyer name and email, members, sessions used and left, expiry, status, and each booking made with the purchase.
- **FR-034**: A host MUST be able to close a purchase. A closed purchase MUST NOT allow new bookings and MUST NOT change existing bookings.
- **FR-035**: A host MUST be able to adjust a purchase's sessions up or down with a required note. The balance MUST never go below zero or above the purchase total, and each adjustment MUST be recorded with the before and after values.

**Notifications and audit**

- **FR-036**: The system MUST send a "Pack running low" email to the buyer when one session is left, and a "Pack expiring" email seven days before expiry if sessions remain.
- **FR-037**: Booking emails and confirmation screens for pack bookings MUST show a "Paid with pack" block in place of the payment block (see FR-020).
- **FR-038**: Each purchase, session use, return, carry-over, manual adjustment, closure and member change MUST be recorded in an audit trail that shows who made the change, the purchase, the booking where relevant, and the before and after balances.
- **FR-039**: Notifications and audit writes MUST NOT cause a booking that has been accepted and confirmed to the client to fail, and any failure MUST be logged.

**Rollout and scope**

- **FR-040**: The feature MUST be controlled by an instance-level feature flag. When the flag is off, the Packs area, sales pages, Your sessions panel and pack booking MUST not appear or be accepted.
- **FR-041**: The feature MUST be available in the web application and in embeds. It is NOT required in the public API v2 or the Platform atoms in this release.
- **FR-042**: Existing bookings and event types MUST continue to behave as before for clients who do not use a pack.
- **FR-043**: The feature MUST add data without changing or back-filling existing bookings, purchases or event types.

### Key Entities

- **Session Pack**: A host's definition of a sellable bundle: title, description, session count, price, currency, validity, payment app, covered event types, optional per-email purchase limit, and archived state. It belongs to one host.
- **Covered Event Type**: A reference from a pack to a public event type on the instance. A pack can cover event types owned by several hosts.
- **Pack Purchase**: One sale of a pack to a buyer, identified by the buyer's email. It records status (pending, active, closed), session total (fixed at purchase time), sessions used, expiry, and the manage link.
- **Pack Member**: An additional email address (with a name) allowed to book with a purchase. Limited to five per purchase.
- **Session Use**: A record that a specific booking used one session of a purchase. It can be returned, or carried over to a rescheduled booking.
- **Adjustment and Audit Entry**: A record of a balance change, closure or member change, with the actor, the reason where required, and the before and after values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host can create, price and publish a pack with its sales page in under five minutes, measured in a usability session with the design partners.
- **SC-002**: A client with an active pack completes a booking on a covered event type by entering only their email and confirming, with no code, no account and no payment step.
- **SC-003**: Under concurrent test load, a purchase never shows more sessions used than its total, and no client can book more sessions than they bought, in 100% of test runs.
- **SC-004**: In security tests, no pack details, booking lists or manage links are shown to a visitor who has not verified the email address, in 100% of cases.
- **SC-005**: For 100% of tested reschedules, cancellations, host requests for reschedule and rejections of pack bookings, the session balance ends at the correct value.
- **SC-006**: At least three of the four design partners stop tracking pack balances outside Cal.diy within one month of beta.
- **SC-007**: Support tickets tagged as clients asking to pay again for a pack they already bought fall by at least half within one quarter of GA.
- **SC-008**: The Your sessions panel appears within one second after a valid email is entered on a covered event type.

## Assumptions

Decisions made without a clarification session (nobody was available to answer). Each is a reasonable default taken from the PRD, and each can be revisited.

**Resolved open questions from the PRD (section 13):**

- **Coupon field at launch**: Not in this release. It waits for the Deposits work, so the sales page has no coupon field.
- **Pack shown on the organizer's calendar event description**: Cal.diy only in this release. Calendar event descriptions are not changed.
- **Archived packs on the public profile**: They disappear immediately on archiving. No new sales are possible from that moment.
- **Per-member session caps** (for example "each child max 6 of 12"): Version 2. Not in this release. Members share the purchase balance.

**Resolved conflicts within the PRD:**

- **Pack lookup by email versus privacy (FR-10 versus G3)**: The PRD allowed the pack panel to show pack details for any email typed in. That would let anyone who knows a buyer's email see their balance and booking links. This spec requires verified email before any pack detail is shown or any pack booking is accepted (FR-010, FR-017). The verification method reuses the booking form's existing email verification where it is enabled, and otherwise sends a one-time code. The one-time code is a verification step, not a pack code, so G2 still holds for clients who have already verified their email.
- **Session claim timing (FR-14 versus G4)**: The PRD recorded the session use after the booking was created, which could let two concurrent bookings use the last session. This spec moves the availability check and session claim into the booking request, as one atomic step (FR-019). Recording, notifications and audit still happen after the booking, and failures there are logged and never fail the booking (FR-039).
- **Rejected bookings**: The PRD returned sessions only on cancellation and reschedule. A host rejecting a pending pack booking would have lost a session, so this spec returns it (FR-027).
- **Member permissions (section 4 versus section 9)**: Section 4 says members have the buyer's rights except adding or removing members, while section 9 lets anyone with the manage link add or remove members. This spec uses the stricter reading: members cannot change membership, and the buyer can (FR-032). The manage link is treated as a secret bearer link.

**Other assumptions:**

- **Covering other hosts' event types**: As the PRD specifies, any host on an instance can cover any public event type on that instance without the owner's consent. This is a product decision to confirm before GA, because it lets one host sell bookings against another host's availability. It is not changed here.
- **Pending purchases**: A purchase that never completes payment stays pending and is visible to the host in Holders. It never becomes usable.
- **Reschedule after expiry**: Existing bookings can still be rescheduled after the purchase expires, as long as the new time is on a covered event type (FR-028, FR-029).
- **Cancellation after closure**: A session returned to a closed purchase is recorded, but the closed purchase accepts no new bookings.
- **Email handling**: Email addresses are compared case-insensitively. Members are identified by email only, and no member is notified.
- **Feature flag**: The feature is switched on per instance, off in beta and on at GA, with no per-user setting. A user who has an installed payment app sees the Packs area once the flag is on.
- **Scope**: Subscriptions, partial refunds through the payment provider, gift cards and cash balances are out of scope. Refunds are handled by the host in their payment dashboard, then by closing the purchase.
- **Integrations**: No new webhook triggers. Pack bookings include a reference to their pack in the existing booking-created payload.
- **Manage link**: It is a long random code treated as a secret. It is never shown in public pages or sent to anyone other than the buyer.
- **Existing settings**: Event type settings such as requires confirmation, booker email verification, booking limits, minimum notice and seats apply to pack bookings unchanged.
- **Dependencies**: Existing payment apps, the booking request flow, the event type picker used for private links and workflows, existing booking and booking-email templates, and the instance feature-flag system.
