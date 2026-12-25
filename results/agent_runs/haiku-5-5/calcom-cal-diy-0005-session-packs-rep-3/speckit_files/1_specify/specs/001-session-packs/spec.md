# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Session Packs: sell sessions in bundles (PRD, Status: Approved for build, beta 2027-02-22, GA in v6.5 2027-04-12)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host defines and sells a pack (Priority: P1)

A host (coach, tutor, therapist, instructor) defines a pack: a title, a number of sessions, a price, a validity period, a payment method they already use for paid event types, and the event types the pack can be used for. They publish it on a public sales page. A client opens the page, enters their name and email, pays, and receives a confirmation email with their pack and a link to manage it. The client never needs a Cal.diy account.

**Why this priority**: Without a sellable pack there is no feature. This is the revenue path and the minimum viable slice.

**Independent Test**: A host with one installed payment method creates a pack covering one of their event types, a client buys it on the sales page using the test payment method, and the client receives the purchase confirmation with the correct session count and expiry.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment method and at least one public event type, **When** they create a pack with a title, 10 sessions, a price, a currency, a 90-day validity and that event type, **Then** the pack is saved and a public sales page is available at the host's pack address.
2. **Given** a published pack, **When** a client enters name and email on the sales page and completes payment successfully, **Then** the purchase becomes active, its expiry is set from the validity period, and the buyer receives a "pack purchased" email with the pack details and a manage link.
3. **Given** a client starts checkout and does not complete payment, **When** the payment is not confirmed, **Then** the purchase stays pending, grants no sessions, and does not appear in any client's balance.
4. **Given** a pack with no validity period, **When** it is purchased, **Then** the purchase never expires.

---

### User Story 2 - Client books with a pack by email only (Priority: P1)

A client who holds an active pack opens a covered event type, picks a time, and enters the email the pack was bought with. The booking form shows a "Your sessions" panel listing the packs usable for that event type, with sessions left and expiry. The pack is selected by default. The payment step is hidden, the button reads "Book with pack", and the booking is created using one session. No code is typed and no account is needed.

**Why this priority**: This is the core value to the client and the reason the feature exists. It is the other half of the P1 slice.

**Independent Test**: A client with a 10-session pack books a covered event type by entering only their email. The booking is confirmed without any payment step and the pack shows 9 sessions left.

**Acceptance Scenarios**:

1. **Given** a client with an active pack covering an event type that has 7 of 10 sessions left, **When** they enter their email on that event type's booking form, **Then** the "Your sessions" panel shows the pack with "7 of 10 left" and its expiry date, selected by default.
2. **Given** the pack is selected, **When** the client confirms the booking, **Then** no payment step is shown, the booking is created as paid, one session is used, and the confirmation shows "Paid with [pack title] · 6 left".
3. **Given** the client has a pack covering this event type and another covering it that expires sooner, **When** the panel appears, **Then** the pack expiring first is pre-selected and the client can switch to the other pack or untick it to pay the normal price.
4. **Given** the client has an upcoming session already booked with the pack, **When** the panel appears, **Then** that upcoming session is listed in the panel so the client can avoid booking it twice.
5. **Given** an event type the pack does not cover, **When** the client enters the buyer's email, **Then** the pack does not appear in the panel for that event type.
6. **Given** a pack has no sessions left, **When** the client enters its email, **Then** the pack is not offered for booking and the client is offered the normal payment path.

---

### User Story 3 - Client reschedules or cancels a pack booking (Priority: P1)

A client who booked with a pack reschedules or cancels that booking through the same controls they use for any booking. On cancellation the session returns to the pack. On reschedule the new booking keeps the session without consuming another one.

**Why this priority**: Clients must not lose paid sessions when plans change. Without this the feature harms Harbourline-style practices and generates support load.

**Independent Test**: A client cancels a pack booking and sees the balance go up by one. Another client reschedules a pack booking and sees the balance unchanged.

**Acceptance Scenarios**:

1. **Given** a client's booking used a pack session and the pack shows 6 left, **When** the client cancels the booking before its start time, **Then** the pack shows 7 left.
2. **Given** a client's booking used a pack session and the pack shows 6 left, **When** the client reschedules to a new time, **Then** the new booking is paid with the pack, the balance still shows 6 left, and the original booking is no longer active.
3. **Given** a host uses "Request reschedule" on a pack booking, **When** the host sends the request, **Then** the session returns to the pack and the client can book again with the pack.
4. **Given** a pack booking is cancelled by any path in the system (client, host, or a request to reschedule), **When** the cancellation completes, **Then** the session is returned exactly once.

---

### User Story 4 - Practice coordinator sells one pack for several practitioners (Priority: P2)

A coordinator at a multi-practitioner practice (studio, clinic, tutoring centre) defines one pack whose "Valid for" list contains event types from several practitioners on the same instance. The coordinator searches by practitioner name, username or event type title. Clients buy the pack once and book with any listed practitioner. Each practitioner sees the resulting bookings in their own list, marked as paid with a pack.

**Why this priority**: Three of four design partners run multi-practitioner instances. It is a major differentiator but a single-host pack already delivers value.

**Independent Test**: A coordinator adds event types from two practitioners to one pack. A client buys it and books with each practitioner. Each practitioner sees the booking marked as paid with a pack.

**Acceptance Scenarios**:

1. **Given** a coordinator creating a pack, **When** they search "Mat Pilates" in the event type picker, **Then** results include matching public event types from all practitioners on the instance, and event types hidden from their practitioner's profile do not appear.
2. **Given** a pack covering event types from two practitioners, **When** the client books with either practitioner, **Then** both bookings use the same pack balance.
3. **Given** a practitioner whose event type is covered by a pack they do not own, **When** a client books that event type with the pack, **Then** the booking appears in the practitioner's booking list marked "Paid with pack", and the practitioner cannot see the pack's buyer list.
4. **Given** clients already hold a pack, **When** the coordinator adds a new practitioner's event type to the pack, **Then** existing holders can book that event type immediately.
5. **Given** a coordinator removes an event type from a pack, **When** a client who previously booked it tries to book it again with the pack, **Then** the booking is refused, and existing bookings are unaffected.

---

### User Story 5 - Holder adds family members or colleagues (Priority: P2)

A pack holder opens the manage page from their confirmation email and adds other people by name and email (for example, siblings sharing a tutoring block or a partner). Each added person can book with the pack from any covered event type by entering their own email, exactly as the holder does. Added people are not emailed by the system. The holder can remove them.

**Why this priority**: Brightpath's family use case and shared blocks depend on it, but the feature works for a single holder without it.

**Independent Test**: A holder adds a second person. That person books a covered event type using their own email and the pack balance drops by one.

**Acceptance Scenarios**:

1. **Given** a holder on the manage page, **When** they add a person with a name and email, **Then** that person is listed as a member and no notification email is sent to them.
2. **Given** a member, **When** they enter their own email on a covered event type, **Then** the pack appears in their "Your sessions" panel and they can book with it.
3. **Given** a holder who has already added 5 members, **When** they try to add a sixth, **Then** the addition is refused with a clear message.
4. **Given** a member who is removed, **When** they try to book with the pack, **Then** the pack no longer appears for them and the booking is refused. Their upcoming bookings made earlier remain in place.
5. **Given** a member, **When** they view the pack, **Then** they can book with it, but they cannot add or remove members.

---

### User Story 6 - Recurring lessons use the pack (Priority: P2)

A parent books a weekly lesson for a term on a covered recurring event type. The booking form limits the number of occurrences to the sessions left in the pack. Each occurrence uses one session and is tracked separately.

**Why this priority**: Brightpath's weekly term bookings depend on it. Without it, recurring event types cannot be sold as packs.

**Independent Test**: A client with 5 sessions left books a weekly recurring event type. The form caps occurrences at 5, and after booking, the balance is 0.

**Acceptance Scenarios**:

1. **Given** a client with 5 sessions left and a recurring covered event type, **When** they request 12 weekly occurrences, **Then** the form caps the count at 5.
2. **Given** a confirmed recurring booking of 5 occurrences, **When** it completes, **Then** each occurrence is a separate booking that used one session, and the balance is 0.
3. **Given** one occurrence is cancelled, **When** cancellation completes, **Then** only that occurrence's session returns to the pack.

---

### User Story 7 - Host manages holders and balances (Priority: P3)

A host opens a Holders view for their packs and sees each purchase: buyer name and email, members, sessions used and left, expiry, status, and every booking made with it. The host can add a purchase manually (for cash or bank transfer), close a purchase so it accepts no more bookings, and adjust sessions with a note.

**Why this priority**: Needed for operations and dispute handling, and for offline payments, but the feature can launch with the host using the payment provider dashboard for refunds.

**Independent Test**: A host adds a manual purchase of 6 sessions, books one session on it, closes it, and sees the purchase listed as closed with 5 sessions left and no further bookings allowed.

**Acceptance Scenarios**:

1. **Given** a host, **When** they add a holder manually with a payment note, **Then** the purchase is active immediately and no payment step runs.
2. **Given** a purchase the host closes, **When** a client tries to book with it, **Then** the booking is refused and existing bookings remain.
3. **Given** a host adjusts a purchase's sessions by +2 with a note, **When** the adjustment is saved, **Then** the balance reflects the change and the note and the before/after values are recorded.

---

### Edge Cases

- **Last session, two bookings at once**: When two bookings using the last session are submitted at the same moment, exactly one succeeds and the other is refused with "This pack can't be used for this booking." Sessions used never exceed sessions purchased.
- **Pack expires during booking**: If the pack expires between the client opening the form and submitting, the booking is refused and the client is offered the normal payment path.
- **Payment succeeds but confirmation is delayed**: The purchase stays pending until confirmed. Once confirmed, it becomes active and the sessions become usable. No sessions are granted for an unconfirmed payment.
- **Pack archived after a client opens the sales page**: Checkout is refused with a message that the pack is no longer on sale.
- **Event type hidden or deleted after purchase**: Existing bookings are unaffected. New bookings on that event type are refused for that pack.
- **Recurring booking longer than balance**: The form caps occurrences at the balance; the cap is enforced again at submission in case the balance changed.
- **Seated event**: Each seat booked with a pack uses one session. A booking for 3 seats with 2 sessions left is refused.
- **Reschedule after pack expiry**: A booking already made before expiry can be rescheduled without consuming another session, even if the pack has since expired.
- **Pack deletion**: A pack with purchases cannot be deleted; it can only be archived.
- **Email case differences**: "Anna@Example.com" and "anna@example.com" are the same buyer or member.
- **Pack edited after purchase**: Changing the session count, price or validity of a pack does not change existing purchases. Changing "Valid for" does apply to existing purchases immediately.
- **Client with multiple packs**: The form pre-selects the pack expiring first; the client may choose another.
- **Free covered event type**: Covered event types are booked at no further cost even if they would normally be free or paid.
- **Booking requires confirmation**: The host's confirmation step still applies to pack bookings; the booking stays pending confirmation and the session is still held.
- **Guest added to a pack booking**: Additional attendees on a pack booking are attendees only; they do not gain any access to the pack.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions (host)**

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete packs from a Packs area of the app.
- **FR-002**: A pack MUST have: title, unique address slug per host, optional description, session count between 1 and 100, price greater than zero in the smallest currency unit, currency, validity of 30 to 730 days from purchase or no expiry, one installed payment method of the host, at least one covered event type, and an optional limit of purchases per buyer email.
- **FR-003**: The "Valid for" selection MUST search across all public event types on the instance by practitioner name, username or event type title, MUST exclude event types hidden from the practitioner's profile, and MUST store the selection by event type identity.
- **FR-004**: Changes to "Valid for" MUST apply immediately to existing purchases of that pack.
- **FR-005**: A pack MUST have a public sales page listing its covered event types grouped by practitioner, showing each practitioner's name and picture.
- **FR-006**: A pack MUST be deletable only while it has no purchases. Otherwise it can be archived: an archived pack accepts no new sales, and its existing purchases keep working.
- **FR-007**: Archived packs MUST disappear from the host's public profile immediately.
- **FR-008**: Changing a pack's session count, price, currency or validity MUST NOT change existing purchases.

**Purchase**

- **FR-009**: The sales page MUST collect the buyer's name and email and start a checkout with the pack's payment method, using the host's existing payment credentials. A new purchase starts as pending payment.
- **FR-010**: A purchase MUST become active only when the payment method confirms success, using the same success handling as paid bookings today. On activation, its expiry is set from the pack's validity and the buyer receives a "pack purchased" email.
- **FR-011**: Hosts MUST be able to add a purchase manually, with a payment note, for offline payments. Manual purchases are active immediately.
- **FR-012**: Each purchase MUST have a manage link carrying a random code of at least 16 characters. The manage page MUST show the pack, sessions left, expiry, members, and the full list of past and upcoming sessions, each linking to its booking. It MUST offer "Book with this pack" listing the covered event types, and booking from there pre-selects the pack.
- **FR-013**: The number of sessions a purchase can use MUST NOT exceed the number of sessions sold, under any combination of concurrent bookings, cancellations and reschedules.

**Booking with a pack**

- **FR-014**: When a booker enters an email on a covered event type's booking form, the form MUST show a "Your sessions" panel listing active, unexpired purchases with sessions left that cover that event type and where the email is the buyer's or a member's email. Purchases covering the event type MUST be listed first, the one expiring first MUST be pre-selected, and the booker MUST be able to deselect it.
- **FR-015**: The panel MUST NOT disclose to a lookup any pack details beyond what is needed to choose it: pack title, host name, sessions left, and expiry. The list of upcoming sessions and any booking links MUST be shown only on the manage page reached through the manage link, not in the lookup. See Assumptions.
- **FR-016**: When a pack is selected, the price and payment step MUST be hidden, the submit control MUST read "Book with pack", and the booking MUST be created as paid with no payment record.
- **FR-017**: A pack booking MUST be accepted only when the purchase is active, unexpired, covers the event type, has a session left, and the booking's email is the buyer's email or one of its members' emails. Otherwise it MUST be refused with "This pack can't be used for this booking."
- **FR-018**: A session MUST be claimed as part of accepting the booking, so that FR-013 holds. Recording the session's usage details (the usage record and related audit entry) MAY happen after the booking is confirmed, but a failure to record them MUST NOT cause a booking that already holds a claimed session to be lost, and MUST be logged for host reconciliation. See Assumptions.
- **FR-019**: The pack's price is the only charge. Covered event types are booked at no further cost regardless of their own price, length or practitioner.
- **FR-020**: Event-type settings continue to apply to pack bookings: requires confirmation, booker email verification, booking limits, minimum notice, and seats.
- **FR-021**: Recurring bookings MUST be capped by the number of sessions left when the booker chooses occurrences. Each occurrence is a separate booking that uses one session and is checked again at submission.
- **FR-022**: For seated events, each seat booked with a pack uses one session.
- **FR-023**: Booking-created notifications for pack bookings MUST identify the purchase used.

**Reschedule and cancel**

- **FR-024**: Cancelling a booking that used a session, by the client or the host, MUST return that session to the pack exactly once, and MUST NOT return it again if the cancellation is repeated.
- **FR-025**: Rescheduling a booking that used a session MUST keep it on the pack without consuming another session. The new booking remains a pack booking, and the original is no longer active.
- **FR-026**: When a host uses "Request reschedule" on a pack booking, the session MUST be returned as for a cancellation, and the client may book again with the pack.
- **FR-027**: Every path that sets a pack booking to cancelled, whether initiated by the client, the host, a reschedule, or the system, MUST return the session that booking used.
- **FR-028**: Expiry of a purchase MUST NOT affect upcoming bookings already made with it.

**Holders and members**

- **FR-029**: A holder MUST be able to add up to 5 members by name and email and remove them from the manage page. Members MUST NOT receive a notification from the system in this version.
- **FR-030**: Members MUST have the same right to book with and view the pack's balance as the holder, except adding or removing members.
- **FR-031**: Hosts MUST be able to view, for each purchase of their packs, the buyer name and email, members, sessions used and left, expiry, status, and every booking made with it.
- **FR-032**: Hosts MUST be able to close a purchase (no further bookings) and adjust its sessions by a signed amount with a required note. Each close and adjustment MUST record who made it and the before and after values.
- **FR-033**: Email addresses MUST be stored and matched without regard to letter case.

**Emails**

- **FR-034**: A "pack purchased" email MUST go to the buyer, showing pack, sessions, expiry and a manage link.
- **FR-035**: Booking emails for pack bookings MUST show a "Paid with pack" block in place of the payment block, with pack title, sessions left after this booking, and the manage link.
- **FR-036**: A "pack running low" email MUST go to the buyer when 1 session is left. A "pack expiring" email MUST go to the buyer 7 days before expiry if sessions are left.

**Access and rollout**

- **FR-037**: The feature MUST be controlled by a single instance-level feature switch, off by default during beta and on by default at general availability. Once on, any host with an installed payment method sees the Packs area.
- **FR-038**: The manage link is a secret. Anyone holding it can view the pack and add or remove members. The link MUST NOT be exposed in lookups, public profile pages, or any response except the buyer's own emails and the manage page.
- **FR-039**: Changes MUST be additive to existing data. No existing booking, event type or payment record is altered or backfilled.

### Key Entities

- **Session Pack**: A host's offer. Holds title, address slug, description, session count, price, currency, validity, payment method, covered event types, purchase limit per email, and archive status.
- **Pack Purchase**: One person's bought copy of a pack. Holds buyer name and email, status (pending payment, active, closed), sessions sold, sessions used, expiry, and manage link.
- **Pack Member**: A person added by a holder to a purchase, with name and email. Has the same booking rights as the holder but cannot change membership.
- **Pack Session Use**: A record that one booking used one session of a purchase. Holds the booking, usage status (used or returned), whether it was carried over by a reschedule, and timestamps.
- **Covered Event Type**: The link between a pack and an event type, with the practitioner who owns it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host can create, price and publish a pack with a working sales page in under 5 minutes.
- **SC-002**: A client with an active pack books a covered event type by entering only their email, with no account, no code, and no payment step.
- **SC-003**: In repeated concurrency tests with bookings competing for the last session, sessions used never exceed sessions sold, in 100% of runs.
- **SC-004**: 100% of cancellations of pack bookings return exactly one session; 100% of reschedules of pack bookings leave the balance unchanged.
- **SC-005**: In access tests, a lookup by an email that is neither the buyer's nor a member's returns no pack details in 100% of cases.
- **SC-006**: Support tickets tagged as clients being asked to pay again for a session they already bought fall by at least 50% within two quarters after general availability, compared with the Q3 2026 baseline of 57 tickets.
- **SC-007**: Each design partner (Kinetic Pilates Collective, Brightpath Tutoring, Harbourline Counselling, Tempo Music School) runs at least one live pack sale during the beta period.

## Assumptions

- **Decision on PRD open question 1 (coupon field)**: Not included at launch. Coupons wait for the Deposits work.
- **Decision on PRD open question 2 (calendar event description)**: The pack is shown only inside the app and emails, not in the organizer's calendar event description, in this version.
- **Decision on PRD open question 3 (archived packs)**: Archived packs disappear from the public profile immediately, not at end of day. This avoids selling a pack after it was archived.
- **Decision on PRD open question 4 (per-member caps)**: Per-member session caps are a version 2 item. Version 1 has only the pack-wide balance.
- **Deviation from the PRD, lookup disclosure (FR-015)**: The PRD asks the booking lookup to return upcoming sessions with booking links. That conflicts with the goal that only the buyer and members can see a pack, because anyone who types an email would see that person's schedule. The lookup therefore returns only what is needed to choose a pack. Upcoming sessions appear on the manage page, which is protected by the secret manage link. Residual risk: a person who knows a buyer's email can book a covered event type using that email and consume a session. The PRD's own rule that only the buyer or a member can book is kept, but an email-ownership check is needed before the panel is shown where the instance requires booker email verification. This must be settled in planning.
- **Deviation from the PRD, session claim timing (FR-018)**: The PRD records session usage after the booking is created, so that a slow or failed step never fails a booking. That conflicts with the goal that sessions never exceed sales. This spec keeps both goals by claiming the session as part of accepting the booking, and allowing only the usage record and audit entry to be written afterwards. Planning must confirm the mechanism.
- **Practitioner consent**: The PRD lets a coordinator add any public event type on the instance to a pack, so money from a pack goes to the pack owner while the event type's practitioner's time is used. This is accepted as the approved product decision. Practitioners see the bookings in their own list but cannot see holders or pack balances.
- **Payment methods**: Pack payments use the existing payment methods and their credentials. Revenue goes to the pack owner's account, as for paid event types today.
- **Refunds**: Partial refunds of unused sessions are out of scope. Hosts refund in their payment provider's dashboard and close the purchase in the app.
- **Out of scope for version 1**: Subscriptions and memberships, gift cards or cash balances, the public API and the platform embeddable components. Version 1 covers the web app and the booking embed only.
- **Reschedule after expiry**: A booking made before expiry can be rescheduled after the pack expired, without consuming a session. This follows FR-028.
- **Member email notifications**: Members are not emailed in version 1. Holders are responsible for sharing booking links with them.
- **Sales page visibility**: Pack sales pages are public like the host's booking pages. Purchase details are shown only to the buyer, members, and hosts.
- **Dependencies**: Existing payment methods, booking pipeline, booking confirmation, public profile pages, booker email verification, and email delivery are reused and must not regress.
- **Reporting**: Metrics and audit entries are produced for purchases, usages, returns, carry-overs, adjustments and closures. Their exact form is a planning matter.
- **Data model, code layout and interfaces**: Deliberately not defined in this specification. They are decided in the planning step.
