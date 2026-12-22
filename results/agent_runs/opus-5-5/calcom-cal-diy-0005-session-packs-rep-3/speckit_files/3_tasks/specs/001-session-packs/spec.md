# Feature Specification: Session Packs — sell sessions in bundles

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the Session Packs feature described in the PRD 'Session Packs — sell sessions in bundles' (Payments & Monetization, beta 2027-02-22, GA v6.5 2027-04-12): hosts define a pack (number of sessions, price, validity, covered event types), sell it from a public page through an installed payment app, and clients spend sessions from it when booking, identified by email, without an account or code."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates and sells a pack (Priority: P1)

A host opens **Packs**, creates a pack (title, description, number of sessions, price and currency, validity, payment app, the event types it is valid for, optional per-email purchase limit) and gets a public sales page. A client opens the sales page, enters name and email, pays through the host's payment app, and receives a "Pack purchased" email with the pack details and a private **Manage pack** link.

**Why this priority**: Nothing else works until a pack can be defined and bought. On its own this already replaces the spreadsheet plus payment link that hosts use today.

**Independent Test**: Create a pack covering one of the host's own event types, buy it from the sales page with a test payment, and check that the purchase becomes active with the right session count and expiry, and that the buyer gets the email with a working Manage pack link.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app, **When** they create a pack with 10 sessions, a price of 150.00 EUR, 365-day validity and one of their event types, **Then** the pack is saved and its public sales page shows the title, description, price, session count, validity and covered event types grouped by host.
2. **Given** a published pack, **When** a client submits name and email on the sales page and payment succeeds, **Then** the purchase becomes active, its expiry is the payment date plus the validity, its session total is fixed at 10, and a "Pack purchased" email goes to the buyer.
3. **Given** a client starts checkout but does not complete payment, **Then** the purchase stays pending, cannot be used for bookings and does not appear in any lookup for that email.
4. **Given** the payment provider reports success for an amount or currency that does not match the pack, **Then** the purchase is not activated and the mismatch is logged for the host.
5. **Given** a pack with a limit of 1 purchase per email, **When** the same email tries to buy it again, **Then** checkout is refused with a clear message.
6. **Given** a pack has at least one purchase, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered. An archived pack can no longer be bought, and its existing purchases keep working.
7. **Given** a host's client paid in cash, **When** the host adds a holder manually, **Then** the purchase is active at once and the buyer gets the "Pack purchased" email.

---

### User Story 2 - Client books with a pack using their verified email (Priority: P1)

A client opens an event type covered by their pack, picks a slot and enters their email. Before any pack information is shown, the client proves they control that email by entering a one-time code sent to it. This is the same kind of code the Booker already sends for booker email verification. Once verified, a **Your sessions** panel lists the client's usable packs for this event type, pre-selects the one that expires first, and shows the sessions already booked with it. Payment is hidden, the button reads **Book with pack**, and the confirmation screen and email show "Paid with <pack> · N left".

**Why this priority**: This is the core value of the feature (G2) and also where pack-holder privacy (G3) and the session limit (G4) are enforced.

**Independent Test**: With an active pack, book a covered paid event type as the holder. Check that verification is requested, that no payment is taken, that the booking is marked paid, that one session is used, and that the "Paid with pack" block appears in the confirmation.

**Acceptance Scenarios**:

1. **Given** an active pack with 7 of 10 sessions left, **When** the holder enters their email on a covered event type and enters the verification code, **Then** the panel shows "10-class pass — 7 of 10 left, valid until <date>" with **Use a session from this pack** checked, plus their upcoming pack sessions.
2. **Given** someone enters an email they do not control, **When** they cannot provide the code, **Then** the Booker reveals nothing about whether that email holds any pack, and booking with a pack is not possible.
3. **Given** a verified holder books with the pack, **When** the booking is created, **Then** no payment is taken, the booking is marked paid, the pack shows 6 left, and the confirmation screen and email say "Paid with 10-class pass · 6 left".
4. **Given** the client unticks the pack, **When** they continue, **Then** the normal price and payment step apply.
5. **Given** a pack with 1 session left, **When** two bookings using that pack are submitted at the same moment, **Then** exactly one succeeds and the other is refused with "This pack can't be used for this booking."
6. **Given** a pack that is closed, pending, expired, out of sessions or does not cover this event type, or a booking email that is neither the buyer's nor a member's, **When** a booking is submitted with that pack, **Then** it is refused with "This pack can't be used for this booking." and no booking is created.
7. **Given** the event type requires confirmation, **When** a pack booking is made, **Then** the booking waits for host confirmation as usual. The session counts as used while the booking is pending and is returned if the host rejects it.
8. **Given** the event type has booking limits, minimum notice or other settings, **When** a pack booking is made, **Then** those settings apply exactly as for any other booking.

---

### User Story 3 - Reschedule and cancel without losing a session (Priority: P1)

A client or host reschedules or cancels a pack booking through the usual booking pages. A reschedule keeps the booking on the same session. A cancellation, a host rejection or a host's **Request reschedule** returns the session to the pack.

**Why this priority**: Harbourline's main ask (G6). Getting the bookkeeping wrong either costs clients sessions they paid for or gives away sessions nobody paid for (G4).

**Independent Test**: Book with a pack, reschedule twice, then cancel. Check that sessions used goes 1 → 1 → 1 → 0 and the audit trail records each step.

**Acceptance Scenarios**:

1. **Given** a pack booking, **When** the client reschedules it, **Then** the new booking is marked paid, linked to the same pack, and the pack's sessions-used count does not change.
2. **Given** a rescheduled pack booking, **When** it is then cancelled, **Then** exactly one session returns to the pack, never more.
3. **Given** a pack booking, **When** the client or host cancels it, **Then** the session returns to the pack and the pack audit records the return.
4. **Given** a pack booking, **When** the host uses **Request reschedule**, **Then** the session returns and the client can book again with the pack.
5. **Given** a pack has expired, **When** an upcoming booking made with it is rescheduled, **Then** the reschedule succeeds and stays on the pack. **When** such a booking is cancelled, **Then** the session count is corrected but the expired pack still cannot be used for new bookings.
6. **Given** a booking is cancelled by any path (client, host, seat removal, payment-app or integration-driven cancellation, admin action), **Then** the session is returned exactly once.

---

### User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

A coordinator such as Kinetic's front-desk lead creates one pass covering the event types of several instructors on the instance. Each instructor has agreed to their event type being included. Clients book with any of them. Instructors see the bookings labelled "Paid with pack".

**Why this priority**: The multi-practitioner case (G5) is the main reason the design partners want the feature, but it builds on Stories 1–3.

**Independent Test**: The coordinator adds two colleagues' event types. Each colleague approves. A holder books with both instructors on the same pack.

**Acceptance Scenarios**:

1. **Given** a coordinator searching **Valid for**, **When** they type an instructor's name, username or event type title, **Then** matching event types that are publicly listed on the instance appear. Hidden event types do not.
2. **Given** a coordinator adds another host's event type, **Then** the inclusion is pending and the pack cannot be used for that event type until that host approves it. The host can approve, decline or later revoke it.
3. **Given** an instructor approved inclusion, **When** a holder books that instructor's event type with the pack, **Then** the booking appears in the instructor's Bookings list labelled "Paid with pack", and the instructor can confirm, reschedule or cancel it, but cannot see the pack's holder list.
4. **Given** a coordinator adds a newly approved event type to an existing pack, **Then** existing holders can use it at once.
5. **Given** an instructor revokes inclusion, **Then** new bookings of that event type can no longer use the pack, and existing bookings are not affected.

---

### User Story 5 - Holder shares the pack and checks the balance (Priority: P2)

From **Manage pack**, the holder sees sessions left, expiry, members and all past and upcoming sessions, and can add up to 5 people by name and email (for example siblings). Members book with their own verified email, exactly as in Story 2.

**Why this priority**: Brightpath and Tempo need shared family packs, and every holder needs to see their balance.

**Independent Test**: The holder adds a member. The member verifies their own email and books. The holder sees the booking on Manage pack.

**Acceptance Scenarios**:

1. **Given** the Manage pack link, **When** it is opened, **Then** it shows the pack, sessions left, expiry, members and the list of past and upcoming sessions, each linking to its booking page.
2. **Given** the holder adds a member, **When** the member books a covered event type with their own email and verification code, **Then** the booking uses a session of the shared pack.
3. **Given** 5 members, **When** the holder tries to add a sixth, **Then** it is refused.
4. **Given** a member is removed, **Then** they can no longer book with the pack, and their existing bookings are not affected.
5. **Given** the holder thinks the Manage pack link has leaked, **When** they ask for a new link, **Then** the old link stops working and the new link is emailed to the buyer's address.
6. **Given** a member, **When** they view the pack in the Booker, **Then** they see the balance and upcoming sessions but cannot add or remove members.
7. **Given** **Book with this pack** on Manage pack, **When** the holder picks a covered event type, **Then** the Booker opens with that pack pre-selected once the email is verified.

---

### User Story 6 - Recurring and seated bookings (Priority: P3)

A parent books a weekly lesson for a term with a pack, and each occurrence uses one session. In seated events, each seat booked with a pack uses one session.

**Why this priority**: Important for Brightpath, but a variation of Story 2.

**Independent Test**: With 4 sessions left, book a recurring event. The Booker caps occurrences at 4, and all 4 bookings use one session each.

**Acceptance Scenarios**:

1. **Given** 4 sessions left, **When** the client sets up a weekly recurring booking, **Then** the Booker allows at most 4 occurrences.
2. **Given** a recurring booking submitted for more occurrences than sessions left, for example because sessions were used in another tab, **Then** the whole recurring booking is refused and no occurrences or sessions are created or used.
3. **Given** a seated event, **When** two different verified pack users each take a seat, **Then** each seat uses one session from its own pack, and cancelling one seat returns only that seat's session.

---

### User Story 7 - Host manages holders (Priority: P3)

**Packs → Holders** lists every purchase of the host's packs with buyer, members, sessions used and left, expiry, status and each session's booking. The host can close a purchase, or add or remove sessions with a note.

**Why this priority**: This is the support and refund tooling. It is needed for GA but is not on the client's critical path.

**Independent Test**: Adjust a purchase by −2 with a note, close it, and check the audit entries and that the pack can no longer be used.

**Acceptance Scenarios**:

1. **Given** a host's pack with purchases, **When** they open Holders, **Then** each purchase shows buyer name and email, members, sessions used and left, expiry, status and redemptions with booking links.
2. **Given** a host removes sessions, **Then** the remaining balance can never go below zero, and the note, the actor and the before and after values are recorded.
3. **Given** a host closes a purchase, **Then** no new bookings can use it, and existing bookings are not affected.
4. **Given** a host who is not the pack's owner, **When** they try to view or change its holders, **Then** access is denied.

---

### Edge Cases

- **Someone types another person's email** in the Booker: no pack data, upcoming sessions or booking links are revealed, and no session can be spent, until a code sent to that email is entered.
- **Repeated lookups** of the pack panel or verification from one source are rate limited, so pack holders' emails cannot be enumerated.
- **Concurrent bookings** with the last session (two tabs, two siblings, recurring plus single): only as many succeed as there are sessions left.
- **A reschedule cancels the original booking** as part of the move. That cancellation must not also return the session.
- **Booking creation fails** after the pack check (calendar error, slot taken): no session is used, or any reserved session is released at once.
- **The bookkeeping step after the booking fails** (for example a transient error): it must not leave a confirmed pack booking that is not counted against the pack. Booking and session use succeed or fail together.
- **Another host's paid event type** added to a coordinator's pack without that host's approval: the pack cannot be used for it.
- **An event type is deleted or made hidden** after inclusion: holders can no longer book it with the pack, and existing bookings are unaffected.
- **A pack's session count, price or validity is edited** after purchases: existing purchases keep the session total and expiry they were bought with.
- **Case differences in email** (Ana@x.com vs ana@x.com) match the same pack.
- **Guests** added to a pack booking cannot use or see the pack.
- **The host's payment app is uninstalled**: new sales stop and the sales page says the pack is unavailable. Existing purchases keep working.
- **A host adjusts sessions below the number already used**: refused, because the balance cannot be negative.
- **A pack is bought for 0 or a negative amount**: impossible, because the price must be greater than zero.
- **The payment provider reports a refund or chargeback**: the purchase is flagged for the host. Closing it is a manual decision in v1.
- **Running-low and expiring emails** are sent at most once per purchase per threshold.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions**

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete packs. Deletion MUST be refused once any purchase exists. Archived packs MUST NOT be purchasable, and their existing purchases MUST keep working.
- **FR-002**: A pack MUST have a title, a slug unique per owner, an optional description, sessions (1–100), a price greater than zero in the smallest currency unit, a currency, a validity of 30–730 days or none, a payment app chosen from the owner's installed payment apps, at least one covered event type, and an optional limit of purchases per email.
- **FR-003**: The **Valid for** picker MUST let the owner search event types across the instance by host name, username or event type title, and MUST only return event types that are publicly listed (not hidden).
- **FR-004**: The owner's own event types MUST be usable with the pack immediately. An event type owned by another host MUST only become usable after that host explicitly approves its inclusion. That host MUST be able to see which packs include their event types and to decline or revoke inclusion at any time.
- **FR-005**: Changes to covered event types (additions, approvals, removals, revocations) MUST apply to existing purchases for new bookings, and MUST NOT affect bookings already made.
- **FR-006**: Each pack MUST have a public sales page at `/<username>/packs/<pack-slug>` listing the usable covered event types grouped by host with name and avatar. The host's public profile MUST show a Packs tab when the host has at least one non-archived pack.

**Purchase**

- **FR-007**: The sales page MUST collect name and email and start checkout through the pack's payment app with the owner's existing credentials. The purchase MUST start as pending.
- **FR-008**: A purchase MUST become active only when the payment app confirms success for that purchase and the confirmed amount and currency match the pack's price at checkout time. On activation, the expiry MUST be set from the validity and the "Pack purchased" email sent. Duplicate success notifications MUST NOT activate the purchase or send the email twice.
- **FR-009**: The session total and validity MUST be fixed at purchase time. Later edits to the pack MUST NOT change existing purchases.
- **FR-010**: The per-email purchase limit, when set, MUST count active and pending purchases of that pack by that email, compared case-insensitively.
- **FR-011**: Owners MUST be able to add a holder manually. The purchase is active at once and the buyer gets the "Pack purchased" email.
- **FR-012**: Each purchase MUST have a secret, unguessable Manage pack code with at least 80 bits of randomness, used in the link `/packs/m/<code>`. The holder MUST be able to replace the code, which invalidates the old link and emails the new one to the buyer.

**Proving who is booking**

- **FR-013**: The Booker MUST NOT reveal whether an email holds any pack, or any pack detail, upcoming session or booking link, until the person has proved control of that email with a one-time code sent to it. Successful verification MUST be remembered for the rest of that booking session so it is asked at most once per booking flow.
- **FR-014**: Verification requests and pack lookups MUST be rate limited per email and per source, and responses MUST NOT differ in a way that shows whether an email has packs before verification.
- **FR-015**: Booking with a pack MUST require the same email proof on the server. A booking request that names a pack without proof of control of the booking email MUST be refused.

**Booking with a pack**

- **FR-016**: After verification, the Booker MUST list every active, unexpired purchase where the verified email is the buyer's or a member's. Packs covering the current event type come first, and each shows title, owner name, sessions total and used, expiry and upcoming sessions booked with it (start time, event type, host, booking link). If any listed pack covers the event type, the one that expires first MUST be pre-selected.
- **FR-017**: With a pack selected, the price and payment step MUST be hidden and the submit button MUST read **Book with pack**. The client MUST be able to deselect the pack or pick another.
- **FR-018**: The system MUST accept a pack for a booking only when the purchase is active, unexpired, covers the event type (with approval where required, FR-004), has a session left, and the verified booking email is the buyer's or a current member's. Otherwise the booking MUST be refused with "This pack can't be used for this booking."
- **FR-019**: Using a session MUST be atomic with creating the booking. The number of sessions in use MUST never exceed the session total, including under concurrent bookings, recurring bookings and seat bookings. If the booking is not created, no session is used.
- **FR-020**: A pack booking MUST NOT create a payment, MUST be marked paid, and MUST record which purchase paid for it. All other event-type settings MUST keep applying (requires confirmation, booker email verification, booking limits, minimum notice, seats).
- **FR-021**: The pack price MUST be the only charge. Covered event types are booked at no further cost regardless of their own price, duration or host.
- **FR-022**: Recurring bookings: each occurrence MUST use one session. The Booker MUST cap occurrences at the sessions left, and the server MUST refuse the whole series if there are not enough sessions.
- **FR-023**: Seated events: each seat booked with a pack MUST use one session, tracked per seat, and removing a seat MUST return only that seat's session.
- **FR-024**: Guests on a booking MUST NOT gain any access to the pack.

**Reschedule, cancel, reject**

- **FR-025**: Rescheduling a pack booking MUST move its session to the new booking, which is marked paid and linked to the same purchase, without using another session. The cancellation of the original booking that is part of the reschedule MUST NOT return the session.
- **FR-026**: Cancelling a pack booking by client or host, rejecting it, or the host's **Request reschedule**, MUST return its session exactly once. This MUST hold for every way a booking can end up cancelled or rejected (not only the main cancel flow).
- **FR-027**: At any moment, sessions used for a purchase MUST equal the number of its bookings or seats currently holding a session plus net manual adjustments, and MUST never be negative or exceed the total.
- **FR-028**: Expiry of a purchase MUST NOT affect bookings already made with it, including their reschedule and cancellation.

**Holders and members**

- **FR-029**: Anyone with the Manage pack link MUST be able to view the pack (sessions left, expiry, members, past and upcoming sessions with booking links) and add up to 5 members by name and email, or remove them. Members MUST NOT be emailed about being added in v1.
- **FR-030**: Members MUST be able to book with the pack exactly as the buyer (after verifying their own email), and MUST NOT be able to add or remove members.
- **FR-031**: Owners MUST see **Packs → Holders** for their own packs only, with buyer name and email, members, sessions used and left, expiry, status and each redemption with its booking. They MUST be able to close a purchase and adjust sessions with a mandatory note. Hosts whose event types are covered by another owner's pack MUST NOT see that pack's holders.
- **FR-032**: Only a pack's owner MUST be able to edit, archive, delete or manage holders of that pack.

**Emails and notifications**

- **FR-033**: The system MUST send a "Pack purchased" email to the buyer with the pack, session count, expiry and Manage pack link.
- **FR-034**: Booking emails to the person who booked with a pack MUST show a "Paid with pack" block in place of the payment block: pack title, sessions left after this booking, and the Manage pack link. Emails to organizers and other attendees MUST show that the booking was paid with a pack, without the Manage pack link.
- **FR-035**: The system MUST email the buyer once when a purchase reaches 1 session left, and once 7 days before expiry if sessions remain.

**Audit, rollout, integrations**

- **FR-036**: Every purchase activation, redemption, return, reschedule carry-over, manual adjustment, member change, link replacement and closure MUST write an audit entry with actor, purchase, booking where relevant, and sessions used before and after.
- **FR-037**: The feature MUST be behind the `session-packs` instance feature flag, off by default for beta. When on, every user with an installed payment app MUST see **Packs**.
- **FR-038**: Booking-created webhooks for pack bookings MUST include the identifier of the purchase used. No new webhook triggers are added in v1.
- **FR-039**: Pack support is limited to the web app and the embed. The Your sessions panel and the verification step MUST work inside the embed.

### Key Entities

- **Session Pack**: A host's sellable offering. It has an owner, title, slug, description, session count, price, currency, validity, payment app, optional per-email limit and archived state.
- **Pack Coverage**: The link between a pack and an event type it can be used for. It has an approval state when the event type belongs to someone other than the pack owner.
- **Pack Purchase**: One person's bought pack. It has a buyer name and email (lower-cased), a secret manage code, a status (pending payment, active, closed), a session total fixed at purchase, sessions used, an expiry and an external payment reference.
- **Pack Member**: A name and email the holder has added. At most 5 per purchase, unique per purchase.
- **Pack Redemption**: One session held by one booking or seat. It has a status (used, returned), records whether it was carried over from a rescheduled booking, and has timestamps.
- **Pack Audit Entry**: An immutable record of each change to a purchase's balance or state, with actor, before and after values, and a note.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with an installed payment app can create and publish a pack in under 5 minutes.
- **SC-002**: A returning pack holder can book a covered event type in no more steps than a free event plus one email verification code, and without entering any pack code.
- **SC-003**: In testing that includes concurrent, recurring, seated and rescheduled bookings, no purchase ever has more sessions in use than its total, and none goes negative (0 violations).
- **SC-004**: After any sequence of reschedules and cancellations, the sessions used for a purchase equal the active pack bookings plus adjustments, in 100% of audited cases.
- **SC-005**: Without the verification code for an email, a third party can learn nothing about that email's packs or bookings and cannot spend its sessions (verified by security testing).
- **SC-006**: No event type owned by another host is booked through a pack without that host's approval.
- **SC-007**: Support tickets tagged `payments/discounts` asking how to let prepaid clients book drop by at least 50% within one quarter of GA.
- **SC-008**: At least 3 of the 4 design partners use packs in production during beta and stop tracking packs in a separate spreadsheet.

## Assumptions

- **Email proof (resolves PRD gap, G3 vs FR-10/FR-12)**: The PRD returns pack details, upcoming sessions and booking links for any typed email, and accepts a pack for any booking whose typed email matches. Typed emails are not proof of identity, so this would let anyone see a holder's schedule and spend their sessions. Decision: reuse the Booker's existing one-time email code before showing or applying a pack, on every pack booking regardless of the event type's own verification setting. It is one short step and keeps the no-account, no-code promise (codes are emailed, not copied from a purchase).
- **Cross-host coverage needs consent (resolves PRD §9 / FR-3 / FR-17)**: The PRD lets any host add any public event type on the instance to their pack, and pack bookings skip that event type's own price, with revenue going to the pack owner. Without consent, any user could sell cheap access to another host's paid sessions. Decision: other hosts' event types need that host's approval before the pack can be used for them. Coordinators still get the practice-wide pass once each instructor approves.
- **Atomic session use (resolves FR-14 / §7.2)**: The PRD records session use in a best-effort step after the booking, with a read-then-write count. That allows overselling under concurrency and during recurring series, and lets a failed step leave a free booking (contradicting G4). Decision: session use is atomic with booking creation and conditional on a session being available. "Never hold up a booking" is kept for side effects such as emails and audit, not for the balance.
- **Reschedule vs cancel (resolves §7.2)**: A reschedule cancels the original booking internally. The PRD's "return on every path that sets CANCELLED" would therefore return the session during a reschedule while the carried-over booking does not count it, which loses track of sessions. Decision: the reschedule's own cancellation transfers the session instead of returning it.
- **Seats**: One booking can hold several seats, so sessions are tracked per seat rather than one per booking.
- **Manage pack link** is a bearer link by design (no account). It is protected by a long random code that can be replaced.
- **Rejected bookings** that required confirmation return their session, the same as a cancellation.
- **Refunds** are manual in the provider in v1. The host closes or adjusts the purchase in Cal.diy.
- **Open questions resolved**: (1) No coupon field on the sales page at launch. (2) The pack appears only in Cal.diy and booking emails, not in the organizer's calendar event description. (3) Archived packs disappear from the public profile immediately. (4) Per-member session caps are deferred to v2.
- **Out of scope**: subscriptions, provider-side partial refunds, gift cards or cash balances, API v2 and Platform atoms support, notifying members.
- **Dependencies**: existing payment apps and their success handling, the existing Booker email verification code flow, booking audit, and the instance feature-flag system.
