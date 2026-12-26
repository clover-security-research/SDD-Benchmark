# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles" (Marisol Etxeberria, last updated 2026-12-07, approved for build). A host defines a pack (number of sessions, price, validity, covered event types), sells it from a public page through a payment app they already use, and clients spend sessions from it when they book, using only their email address.

**References**: "PRD FR-n" and "PRD §n" refer to the source PRD. "FR-nnn" refers to requirements in this document. Where this document deliberately differs from the PRD, the difference is listed under [Decisions that refine or change the PRD](#decisions-that-refine-or-change-the-prd).

## User Scenarios & Testing *(mandatory)*

**Actors**

| Actor | Description |
|---|---|
| Host | A Cal.diy user who owns event types. |
| Pack owner | The host or practice coordinator who created a pack. Receives the money and manages its purchases. |
| Practice coordinator | A pack owner whose pack covers colleagues' event types. May own no event types. |
| Holder | The person whose email address bought the pack. Usually has no Cal.diy account. |
| Member | Someone the holder added to the pack by email address. |
| Guest | An additional attendee on one booking. Has no relationship with the pack. |
| Instance admin | Turns the feature on for the instance. |

### User Story 1 - Host creates and sells a pack (Priority: P1)

A host defines "10-class pass", chooses the price, validity, payment app and which of their own event types it covers, and shares its public sales page. A client pays there and receives an email with their pack and a private Manage pack link.

**Why this priority**: Nothing else in the feature works until a pack exists and somebody holds it. It already replaces the external payment link and the start of the host's spreadsheet.

**Independent Test**: Create a pack covering the host's own event type, buy it with a test payment, and check that the purchase is active with the right sessions and expiry, that the email arrives, and that the purchase appears under Holders.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app and a visible event type, **When** they save a pack with valid details, **Then** the pack has a public sales page and appears in a Packs tab on their public profile.
2. **Given** a pack on sale, **When** a client enters name and email and the payment succeeds, **Then** the purchase becomes active with the sessions and price shown at checkout, its validity starts at that moment, and the holder is emailed the pack details and Manage pack link.
3. **Given** a checkout that is abandoned or fails, **When** anyone tries to use that purchase, **Then** it cannot be used and it is not presented as an active pack.
4. **Given** the payment app reports the same successful payment twice, **When** the second report arrives, **Then** nothing changes: no second purchase, no later expiry, no second email.
5. **Given** a pack with at least one purchase, **When** the owner tries to delete it, **Then** deletion is refused and archiving is offered.
6. **Given** an archived pack, **When** a client visits its sales page, **Then** it cannot be bought, while existing purchases keep working.
7. **Given** a pack limited to one purchase per email, **When** an email that already bought it starts another checkout, **Then** checkout is refused with a clear message.

---

### User Story 2 - Client books with a pack (Priority: P1)

A client opens a covered event type, picks a slot and enters their email. On a device where that email is already confirmed, a Your sessions panel appears with the pack selected, the price is hidden, and they book in one step. The first time on a new device they confirm the email once.

**Why this priority**: Booking without paying again is the core value and the source of most related support tickets.

**Independent Test**: With an active purchase, book a paid, covered event type on a device where the email is confirmed; check that no payment is requested and that the balance drops by one.

**Acceptance Scenarios**:

1. **Given** a holder with 7 of 10 sessions left and an email confirmed on this device, **When** they enter it on a covered event type, **Then** the panel shows the pack, "7 of 10 left", its expiry and its upcoming sessions, with the pack preselected, no price or payment step, and a "Book with pack" button.
2. **Given** scenario 1, **When** they confirm, **Then** the booking is made without a payment and the confirmation screen and the holder's email show "Paid with 10-class pass · 6 left".
3. **Given** an email that is not confirmed on this device, **When** it is entered on an event type covered by any pack, **Then** the form shows the same neutral "Have a pack? Confirm your email to use it" prompt whether or not that email has a pack.
4. **Given** someone who knows a holder's email but cannot read its mailbox, **When** they enter it, or submit a booking naming that holder's purchase directly, **Then** they see no pack information and the pack is not used.
5. **Given** a client who opens a covered event type from their Manage pack link, **When** they book, **Then** that pack is preselected and no further confirmation is asked.
6. **Given** a client with two usable packs, **When** the panel opens, **Then** the one that expires first is preselected, and they can choose the other or untick it and pay normally.
7. **Given** a selected pack that is closed, expired, out of sessions, or does not cover the event type at the moment of submission, **When** the client submits, **Then** no booking is made and they see "This pack can't be used for this booking."
8. **Given** a pack with one session left, **When** two bookings using it are submitted at the same time, **Then** exactly one succeeds with the pack.
9. **Given** an event type that requires confirmation, **When** a pack booking is requested, **Then** one session is set aside while the request is pending, and it returns to the pack if the host rejects the request.

---

### User Story 3 - Client reschedules or cancels a pack booking (Priority: P1)

A client moves or cancels a pack booking just as they do today. Moving it keeps the same session; cancelling before it starts returns the session.

**Why this priority**: Paid clients will move appointments from day one. An error here either takes a paid session from a client or gives sessions away.

**Independent Test**: From a known balance, book, reschedule twice and cancel. The balance must drop by one at booking, stay unchanged through both reschedules, and return to the starting value on cancellation.

**Acceptance Scenarios**:

1. **Given** a pack booking that has not started, **When** the client or host cancels it, **Then** exactly one session returns to the pack.
2. **Given** a pack booking that has not started, **When** it is rescheduled, **Then** the new booking is paid with the same session and the balance is unchanged, although the original booking is internally replaced.
3. **Given** a pack booking that was rescheduled several times, **When** the latest booking is cancelled, **Then** exactly one session returns.
4. **Given** a pack booking whose start time has passed, **When** it is cancelled or used as the starting point for a new time, **Then** its session is not returned or carried over.
5. **Given** a booking whose host used Request reschedule, **When** the request is sent, **Then** the session returns to the pack and the client can use it to book again.
6. **Given** a purchase that has expired or been closed, **When** one of its upcoming bookings is rescheduled, **Then** the new time keeps the session and no payment is asked.
7. **Given** the same booking is cancelled by two people at once, **When** both actions complete, **Then** only one session returns.

---

### User Story 4 - Coordinator sells a practice-wide pack (Priority: P2)

Inês creates "10-class pass, any instructor", searches for each instructor's class and adds it. Each instructor receives a request and approves it in one click. Clients can then use the pass with every instructor who approved.

**Why this priority**: This is the main request of the multi-practitioner design partners, but single-host packs already deliver value.

**Independent Test**: As one user, add another user's event type to a pack. Check that it cannot be booked with the pack before approval, can be booked after it, and cannot be newly booked after the approval is withdrawn.

**Acceptance Scenarios**:

1. **Given** a coordinator, **When** they search by host name, username or event type title, **Then** they see matching event types that are visible on public profiles and no hidden ones.
2. **Given** a colleague's event type is added, **When** the pack is saved, **Then** the colleague is asked to approve, and until they do, the event type is marked "Waiting for approval", is absent from the sales page, and cannot be booked with the pack.
3. **Given** an approval request, **When** the instructor opens it, **Then** it shows the pack owner, sessions, price and validity, and states that bookings will be made without payment to the instructor and that the pack owner receives the money.
4. **Given** clients already hold the pass, **When** a new instructor's event type is added and approved, **Then** existing holders can use it immediately.
5. **Given** an instructor withdraws approval, **When** a client next tries to book that event type with the pass, **Then** the pass cannot be used, while bookings already made stay valid.
6. **Given** a pass booking with an instructor, **When** the instructor opens Bookings, **Then** it is labelled "Paid with pack" and can be confirmed, rescheduled or cancelled as usual, without access to the pack's holder list.

---

### User Story 5 - Holder checks the pack and shares it with family (Priority: P2)

From the Manage pack link, the holder sees what is left and the pack's sessions, and adds up to five people by name and email. Each of them can then book with the pack using their own email.

**Why this priority**: Sharing between siblings is central for Brightpath, and "what is left" is central for Tempo. A single-person pack works without it.

**Independent Test**: Open a holder link, add a member, book as that member, then remove them and check that they can no longer book with or view the pack.

**Acceptance Scenarios**:

1. **Given** a holder on Manage pack, **When** they add a person, **Then** that person can use the pack after confirming their own email, and no email is sent to them about being added.
2. **Given** a pack with five members, **When** the holder adds a sixth, **Then** it is refused with a clear message.
3. **Given** a member, **When** they open their view of the pack, **Then** they see the balance, expiry and sessions, and cannot add or remove people.
4. **Given** a member is removed, **When** they try to book with or view the pack, **Then** they cannot, including through links they received earlier; their upcoming bookings stay valid.
5. **Given** a booking made with the pack has a guest, **When** the guest receives the booking email, **Then** it contains no pack link and no balance.
6. **Given** a pack with sessions booked by several people, **When** any of them views the session list, **Then** they can open the booking page only for sessions booked with their own email.

---

### User Story 6 - Pack owner manages holders (Priority: P2)

The pack owner lists everyone who holds the pack, adds a client who paid in cash, corrects a balance with a note, and closes a pack after refunding it outside Cal.diy.

**Why this priority**: Replaces the spreadsheet and gives owners the tool to resolve exceptions.

**Independent Test**: Add a holder manually, adjust the balance, close the purchase, and check the visible balance, the recorded history and that new pack bookings are refused.

**Acceptance Scenarios**:

1. **Given** a client who paid in cash, **When** the owner adds them as a holder, **Then** the purchase is active at once and the client receives the pack email.
2. **Given** a purchase, **When** the owner adds or removes sessions, **Then** a note is required, the change is recorded, and the total cannot go below the sessions already used.
3. **Given** an active purchase, **When** the owner closes it, **Then** no further bookings can use it and existing bookings stay.
4. **Given** a user who does not own the pack, including an instructor it covers, **When** they request its holders or try any holder action, **Then** they are refused.
5. **Given** a redemption on another instructor's booking, **When** the pack owner views it, **Then** they see date, event type, host, client and status, but not the booking form answers or a link that would let them change the booking.

---

### User Story 7 - Client books a recurring series with a pack (Priority: P3)

A parent books weekly lessons for a term. The number of lessons is limited to the sessions left, and each lesson uses one.

**Why this priority**: Important for Brightpath and Tempo, but single bookings cover the same need with more steps.

**Independent Test**: With 5 sessions left, book a series of 5 and check that the balance is 0. Repeat with 4 left and a directly submitted series of 5, and check that nothing is booked.

**Acceptance Scenarios**:

1. **Given** 5 sessions left, **When** the client selects the pack on a recurring event type, **Then** at most 5 occurrences can be chosen.
2. **Given** a series that needs more sessions than remain at submission, **When** it is submitted, **Then** the entire series is refused before any booking is created.
3. **Given** a booked series, **When** one upcoming occurrence is cancelled, **Then** one session returns; **When** all remaining occurrences are cancelled, **Then** one session returns for each.

---

### User Story 8 - Client is kept informed (Priority: P3)

The holder is told when one session is left and when unused sessions are about to expire.

**Why this priority**: Encourages repeat sales and prevents disappointment, but is not needed to sell or use packs.

**Independent Test**: Bring a purchase to one session left, and another to seven days before expiry with sessions left; check that each triggers one email to the holder only.

**Acceptance Scenarios**:

1. **Given** a pack with two sessions left, **When** one is used, **Then** the holder receives one "Pack running low" email.
2. **Given** an active pack with sessions left, **When** it is seven days from expiry, **Then** the holder receives one "Pack expiring" email.
3. **Given** a closed pack, an expired pack or one with no sessions left, **When** the seven-day point arrives, **Then** no expiry email is sent.

### Edge Cases

- **Booking fails after a session is set aside** (slot taken, limit reached, error): the session becomes available again without anyone intervening.
- **Series fails part-way**: sessions for occurrences that were not created become available again; created occurrences keep theirs.
- **Bookings cancelled indirectly**, for example when a host removes an integration, a connected app moves the booking, or two seated bookings are merged: the same return and carry-over rules apply as for direct actions.
- **Booking rejected** rather than cancelled: the session returns.
- **Seated event**: several clients, or several packs, can pay for seats in one booking. Cancelling or moving one seat affects only that seat's session; cancelling the whole booking returns every seat's session.
- **Rescheduling a booking that was already cancelled**, where the event type allows it: the session was already returned, so the new booking needs an available session like any new pack booking.
- **Reschedule to a different event type or a different booker email**: treated as a new pack booking and checked in full, never carried over automatically.
- **Client-supplied claims** that a booking is paid, carried over or linked to a pack are ignored; only the system's own records count.
- **Pack expires between opening the form and submitting**: the booking is refused, and the client can untick the pack and pay normally.
- **Session date after the expiry date**: allowed if the booking is made before expiry.
- **Session returned to an expired or closed purchase**: the balance is corrected, but the session cannot be used unless the owner makes other arrangements.
- **Pack edited, archived or its price changed during checkout**: the buyer gets the terms they were shown and paid for.
- **Payment arrives for the wrong amount or currency, or for a purchase already closed**: the purchase does not become active, and the problem is recorded for the pack owner.
- **Payment app removed**: the sales page says the pack cannot currently be bought; existing purchases keep working.
- **Covered event type is hidden later**: coverage continues, since the owner approved it. **Deleted**: it leaves the pack. **Changes owner**: the new owner must approve.
- **All coverage of a pack is lost**: new sales stop until at least one approved event type is covered.
- **Holder adds their own address or the same person twice**, including with different capitalisation: refused with a clear message.
- **Shared device**, such as a front-desk tablet: a client can choose "Forget this email on this device".
- **Existing usernames or event types that use words such as "packs"**: their existing public addresses keep working.
- **Feature is turned off after packs were sold**: selling and booking with packs stop. Existing bookings remain valid, cancellations still return sessions, and payments already under way are still recorded.

## Requirements *(mandatory)*

### Functional Requirements

#### Pack definitions

- **FR-001**: Pack owners MUST be able to create, edit, duplicate and archive their packs, and delete a pack only while it has no purchases of any status. (PRD FR-1)
- **FR-002**: A pack MUST have a title, an address unique among the owner's packs, sessions (1–100), a price above zero, a currency, a validity of 30–730 days or none, one of the owner's installed payment apps, and at least one event type under Valid for. A description and a maximum number of purchases per email are optional. The system MUST enforce these limits whichever way the pack is submitted. (PRD FR-2)
- **FR-003**: The Valid for picker MUST search event types across the instance by host name, username or title. It MUST return only event types visible on public profiles and only information already public there; it MUST NOT reveal hosts' email addresses. Adding a hidden event type MUST be refused even if it is submitted without the picker. (PRD FR-3)
- **FR-004**: An event type owned by someone other than the pack owner MUST NOT be covered until its owner approves it for that specific pack. The approval request MUST show the information in User Story 4, scenario 3. The pack owner's own event types need no approval.
- **FR-005**: An event type's owner MUST be able to see every pack covering their event types, and decline or withdraw approval at any time. Withdrawal stops new pack bookings immediately and leaves existing bookings, including their later reschedules on the same event type, unaffected.
- **FR-006**: When a pack's price, currency, sessions or validity changes, the owners of approved event types MUST be notified so they can withdraw. Duplicating a pack MUST NOT copy approvals.
- **FR-007**: Changes to approved coverage MUST apply at once to existing purchases. (PRD FR-4) Changes to price, sessions, currency or validity MUST affect only checkouts started afterwards.
- **FR-008**: Only the pack's owner MUST be able to view or change its settings, purchases and holders. This MUST be enforced for every action, not only by hiding controls.

#### Sales and purchase

- **FR-009**: Each pack on sale MUST have a public sales page listing its approved event types grouped by host, with each host's name and avatar, and MUST appear in a Packs tab on the owner's public profile. Archiving MUST remove it from the profile and stop new checkouts immediately. (PRD FR-5)
- **FR-010**: The sales page MUST collect name and email and start a checkout with the pack's payment app and the pack owner's payment account. The price, currency, sessions and validity MUST come from the pack as stored, never from the buyer's request, and MUST be fixed on the purchase when checkout starts. (PRD FR-6)
- **FR-011**: A purchase MUST become active only on payment success that is authenticated as coming from the payment app and that matches the purchase, amount and currency. Repeated success reports MUST have no further effect. Validity MUST start on activation. (PRD FR-7)
- **FR-012**: The per-email purchase limit MUST be enforced by the system, ignoring capitalisation, and MUST hold when several checkouts are started at once. Unpaid checkouts that were abandoned MUST NOT count permanently towards it.
- **FR-013**: Pack owners MUST be able to add a holder manually with name and email. The purchase MUST be active at once with the pack's current sessions and validity, and the holder MUST receive the Pack purchased email. (PRD FR-8)
- **FR-014**: The "Pack purchased" screen after payment MUST tell the buyer to check their email and MUST NOT show the Manage pack link, because the email address has not yet been confirmed.
- **FR-015**: Existing payment behaviour for paid bookings MUST remain unchanged.

#### Proving who may use or see a pack

- **FR-016**: Pack information (including whether any pack exists for an email address) and pack use MUST be available only to someone who has shown they control the holder's or a current member's email address. Typing an address is not sufficient.
- **FR-017**: Control of an email address MUST be shown in one of these ways:
  - confirming a one-time message sent to that address;
  - being signed in to a Cal.diy account whose verified email is that address;
  - opening the private pack link sent to that address, which gives access to that one purchase only.
- **FR-018**: A confirmed email MUST be remembered on that device for 90 days from last use, in the web app and in the embed, so that a regular client is not asked at each booking. Clients MUST be able to forget it on the device. Where a browser prevents the embed from remembering it, the private pack link MUST remain a way to book without another confirmation.
- **FR-019**: Before confirmation, the booking form MUST show the same neutral prompt, with the same wording, for every email address on event types covered by a pack. Requesting a confirmation MUST NOT reveal whether the address has a pack.
- **FR-020**: Confirmation messages, confirmation attempts, pack lookups, pack link attempts and checkouts MUST be rate limited, by both requester and email address where an address is involved. One-time confirmations MUST expire and MUST work only once.
- **FR-021**: Email addresses MUST be compared as complete addresses, ignoring only capitalisation.
- **FR-022**: Private pack links MUST be impossible to guess in practice and MUST be specific to one person: a management link for the holder and a separate, non-managing link for each member. A member's link MUST stop working when they are removed. The holder and the pack owner MUST be able to replace the holder's link, which sends the new one to the holder's email and disables the old one; the pack owner MUST NOT be shown the link.
- **FR-023**: Private pack links MUST be sent only to the email address they belong to. They MUST NOT appear in anything sent to guests, hosts or other attendees, nor in calendar entries, webhook payloads, logs or audit entries.

#### Booking with a pack

- **FR-024**: Once the email is confirmed, the Your sessions panel MUST show the person's active, unexpired packs with sessions left that cover the current event type: title, pack owner, the holder's name when the client is a member, sessions left and total, expiry, and upcoming sessions. The pack that expires first MUST be preselected, except that a pack chosen from Manage pack takes precedence. Packs with no expiry come last. (PRD FR-10, FR-11)
- **FR-025**: The panel MUST let the client choose another listed pack or none. With a pack selected, price and payment MUST be hidden and the button MUST read "Book with pack"; with none, the normal payment flow MUST apply. The panel MUST work in both the web app and the embed.
- **FR-026**: On submission the system MUST itself check that the purchase is active and unexpired, that it covers the event type with a current approval, that enough sessions are left, that the booking's main attendee email is the holder's or a current member's, and that control of that email has been shown (FR-016). If any check fails, the booking MUST be refused with "This pack can't be used for this booking.", without saying which check failed. (PRD FR-12)
- **FR-027**: A session MUST be set aside as part of accepting the booking, before the booking is confirmed to anyone. If it cannot be set aside, the booking MUST NOT be created as a pack booking. If the booking is not created, the session MUST be released. (Replaces PRD FR-14.)
- **FR-028**: Under any number of simultaneous bookings, cancellations and adjustments, sessions in use MUST NOT exceed the purchase's total and MUST NOT fall below zero.
- **FR-029**: A pack booking MUST require no payment and be treated as paid, whatever the event type's price, duration or host. All other event type rules (confirmation by the host, booker email verification, booking limits, minimum notice and seats) MUST still apply. One email confirmation MUST satisfy both the pack and the event type's own verification. (PRD FR-13, FR-17)
- **FR-030**: Whether a booking is paid by a pack, and by which one, MUST be determined only from the system's own records and never from information supplied with the booking request.
- **FR-031**: Each occurrence of a recurring booking MUST use one session. The form MUST limit occurrences to the sessions left, and the system MUST set aside sessions for the entire series or refuse it before creating any booking. (PRD FR-15)
- **FR-032**: Each seat booked with a pack MUST use one session and be tracked separately, so that one seated booking can hold seats paid by different packs or by other means. (PRD FR-16)

#### Reschedule, cancel and reject

- **FR-033**: When a pack booking or seat ends before its start time through cancellation by anyone, rejection, Request reschedule, or any indirect cancellation, its session MUST be returned exactly once, however many times or by however many routes the action is triggered. (PRD FR-18, FR-20)
- **FR-034**: A booking cancelled at or after its start time MUST NOT return its session automatically. The pack owner can add it back manually.
- **FR-035**: Rescheduling before the start time MUST move the session from the original booking to the new one with no change in balance. The original MUST NOT also return it. After any number of reschedules, the chain MUST hold at most one session. (PRD FR-19)
- **FR-036**: A session MUST be carried over only if the original booking currently holds it, has not started, and the new booking has the same event type and the same main attendee email. Otherwise the new booking MUST meet FR-026 as a new pack booking or be paid for normally.
- **FR-037**: Expiry or closure of the purchase MUST NOT affect bookings already made with it, including their rescheduling under FR-036. (PRD FR-21)

#### Holders, members and visibility

- **FR-038**: Manage pack MUST show the pack, sessions left, expiry, status, members, all past and upcoming sessions, and Book with this pack listing the covered event types. (PRD FR-9)
- **FR-039**: The holder MUST be able to add up to 5 members by name and email, and remove them. Members MUST NOT be able to change membership. The system MUST NOT email a person about being added. (PRD FR-22)
- **FR-040**: For each session, holders and members MUST see the date, event type, host, status and who booked it. Links that open a booking page, and so allow it to be changed, MUST be shown only for bookings made with the viewer's own email. Booking form answers MUST NOT appear on any pack page or panel. Manage pack MUST tell the holder, when adding someone, that everyone on the pack can see its sessions.
- **FR-041**: Pack owners MUST see for each purchase the holder's name and email, members, sessions used and left, expiry, status and every redemption. For bookings hosted by others, they MUST see only date, event type, host, client name and status. (PRD FR-23)
- **FR-042**: Pack owners MUST be able to close a purchase, and to add or remove sessions with a required note. The total MUST NOT be set below the sessions in use.
- **FR-043**: Hosts of covered event types MUST see pack bookings in their Bookings list labelled "Paid with pack" and manage them as usual. They MUST NOT see holder lists, balances or sessions with other hosts unless they own the pack.

#### Emails

- **FR-044**: The holder MUST receive a Pack purchased email with the pack, sessions, expiry and Manage pack link. (PRD FR-24)
- **FR-045**: Booking emails for a pack booking MUST replace the payment block with a "Paid with pack" block. The main attendee's email MUST show the pack title, sessions left after the booking, and that person's own pack link. Emails to hosts MUST show only the title. Guests and other attendees MUST NOT receive pack details. (PRD FR-25)
- **FR-046**: The holder MUST receive a Pack running low email when an active pack of more than one session first reaches 1 session left, and a Pack expiring email 7 days before expiry if sessions are left. Each MUST be sent at most once per purchase, except that adding sessions manually allows Pack running low to be sent again. (PRD FR-26)
- **FR-047**: Text entered by hosts, buyers and holders MUST be displayed as text in pages and emails, and MUST NOT be able to add active content or disguised links.

#### Administration, records and rollout

- **FR-048**: The feature MUST be controlled by an instance-wide switch, off by default in the beta and on by default at general availability. While it is off, new sales, pack lookups and pack bookings MUST be refused, not merely hidden. Returns and payments already in progress MUST still be handled.
- **FR-049**: With the switch on, Packs MUST appear for every user with an installed payment app and for every user with existing packs or approval requests.
- **FR-050**: Every purchase, activation, redemption, release, return, carry-over, manual adjustment, closure, membership change, link replacement and approval change MUST be recorded with who did it, when, the purchase or pack, the booking where relevant, and the sessions used before and after.
- **FR-051**: Existing booking-created notifications to external systems MUST include the pack purchase reference for pack bookings. Knowing this reference MUST NOT grant any access to the pack or its sessions. No new notification types are added.
- **FR-052**: The system MUST make these metrics available: packs created, purchases per pack, share of bookings on covered event types made with a pack, time from purchase to first booking, and sessions expired unused.
- **FR-053**: All new user-facing text MUST be translatable in the same way as existing text.

### Key Entities *(include if feature involves data)*

- **Session Pack**: What a host sells. Has an owner, title, address, description, sessions, price, currency, validity, payment app, optional limit per email, and archived state.
- **Pack Coverage**: The link between a pack and an event type, with its approval state (waiting, approved, declined or withdrawn) and who decided and when.
- **Pack Purchase**: One holder's copy of a pack. Has the holder's name and email, status (awaiting payment, active or closed), the terms fixed at checkout, sessions in use, expiry and payment reference. It belongs to one pack.
- **Pack Member**: A person added to a purchase by the holder, with name, email and their own pack link. At most 5 per purchase.
- **Pack Redemption**: One session of a purchase used by one booking, or by one seat of a seated booking. It is in use or returned, and it moves with the booking when rescheduled.
- **Session Adjustment**: A pack owner's manual change to a purchase's total, with a note.
- **Email Confirmation**: Evidence that a device's user controls an email address, valid for a limited period.
- **Pack History Entry**: The permanent record described in FR-050.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of first-time hosts with a payment app installed create a pack and have a working sales page in under 5 minutes.
- **SC-002**: On a device where the email is already confirmed, booking with a pack takes no more steps than booking a free event with the same form.
- **SC-003**: At least 90% of pack bookings by clients who have booked with that pack before are completed without being asked to confirm their email.
- **SC-004**: Zero purchases ever have more sessions in use than their total, including in tests with 50 simultaneous bookings against one remaining session.
- **SC-005**: For every purchase, the balance shown equals the total minus the sessions in use according to its history, in 100% of reconciliation checks.
- **SC-006**: In security testing, a person who knows only a holder's email address obtains no pack information and completes no booking with that pack.
- **SC-007**: In 100% of tested ways to reschedule, reject or cancel a booking before it starts, the client neither loses nor gains a session.
- **SC-008**: 95% of clients see their packs within 2 seconds of entering an already confirmed email.
- **SC-009**: 95% of buyers receive the Pack purchased email within 2 minutes of a successful payment.
- **SC-010**: Within one quarter of general availability, support tickets asking how to let prepaid clients book without paying again fall by at least 50% from the Q3 2026 level (57 tickets tagged `payments/discounts`).
- **SC-011**: By the end of the beta, the design partners no longer need a separate spreadsheet to track pack balances.

## Assumptions

### Decisions that refine or change the PRD

No one was available to answer questions, so each conflict or gap was resolved as follows. The first three affect what users experience and should be confirmed by product before planning is finalised.

1. **Typing an email is not enough to see or use a pack** (changes PRD FR-10, FR-12 and §9). As written, anyone who enters a client's email would see their packs and appointments, including therapy appointments, with links that allow those bookings to be cancelled, and could spend their sessions. That contradicts G3. The decision is a confirmation once per device, remembered for 90 days, or no confirmation at all from the private pack link. This is the closest fit to G2 and to Kinetic's objection to typing a code every week. **Trade-off**: a client may have to confirm once on a new device.
2. **Colleagues approve before their event types are covered** (changes PRD FR-3 and §9). As written, any user on an instance could sell, or give away, free access to any other user's paid event types and keep the money. One-click approval keeps G5 practical for studios. **Trade-off**: a coordinator's pack covers a colleague only after that colleague responds.
3. **Booking links and Manage pack links are personal** (changes PRD FR-9, FR-10 and FR-25). A booking page link allows a booking to be changed, and the shared Manage pack link would let members and guests who receive a booking email manage the pack. Each person therefore gets their own link and can open only their own bookings. **Trade-off**: a parent using a different email from their child cannot change the child's booking from Manage pack.
4. **Sessions are set aside before the booking is confirmed** (replaces PRD FR-14 and the post-booking step in §7.2). Counting afterwards, with failures only logged, would allow more sessions to be used than were paid for, contradicting G4.
5. **A reschedule moves one session** (refines PRD FR-19 and §7.2). Rescheduling cancels the original booking internally, so returning a session on every cancellation as well as carrying it over would create a free session at each reschedule.
6. **Rejected requests return the session.** The PRD mentions only cancellation.
7. **Sessions are not returned once a booking has started.** The PRD says bookings can be cancelled "up to start time as today", but today cancellation is allowed until the end time. General cancellation rules stay as they are; only the session's return is limited.
8. **One session is tracked per seat, not per booking** (changes the one-redemption-per-booking rule in PRD §8, which conflicts with PRD FR-16).
9. **Only packs that cover the current event type appear in the panel** (narrows PRD FR-10), to avoid showing unrelated relationships with other hosts. All of a pack's sessions remain visible on Manage pack.
10. **Expiry is checked when the booking is made**, not against the session date, consistent with PRD FR-21.
11. **Pack owners see a summary of colleagues' bookings**, not their form answers or booking links, because PRD §9 limits booking access to the booking's host and attendee.

### PRD open questions

1. **Coupon field**: not in v1; wait for the Deposits work.
2. **Pack on the organizer's calendar event**: only in Cal.diy, because calendar entries are also visible to guests.
3. **Archived packs**: disappear from the public profile immediately.
4. **Per-member session caps**: not in v1; revisit in v2.

### Scope boundaries

- Out of scope: subscriptions and recurring billing, refunds through the payment provider, gift cards or cash balances, and pack support in API v2 and the Platform atoms.
- Refunds and payment disputes do not change a purchase automatically; the pack owner closes it.
- There is no backfill of packs sold outside Cal.diy. Owners add those clients manually.

### Other assumptions and dependencies

- The holder is the email address entered at checkout, even if someone else pays. If it was mistyped, the pack owner closes the purchase and adds the correct holder.
- Holders can place any person's address on their pack; the pack owner's and holder's names shown in the panel let that person recognise it and decline to use it.
- A client marked as a no-show keeps the session used.
- Deleting a pack owner's account follows the existing account deletion rules; bookings with other hosts remain valid.
- The feature depends on the existing payment apps, email verification, email delivery, feature switches and booking history. Any payment app that supports paid event types must support immediate payment for a pack to be offered in the pack form.
- Milestones are those in the PRD: beta for design partners on 2027-02-22 and general availability in v6.5 on 2027-04-12. Decisions 1 and 2 add work that the PRD dates did not account for.
- The project constitution is still an unfilled template, so the repository's contribution rules are the governing constraints for planning.
