# Feature Specification: Session Packs — sell sessions in bundles

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles" (approved PRD by Marisol Etxeberria, last updated 2026-12-07; beta 2027-02-22, GA in v6.5 on 2027-04-12). A host defines a pack (number of sessions, price, validity, covered event types), sells it from a public page with a payment app they already have installed, and clients spend sessions from it when they book, identified by their email address, with no account.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates and sells a pack (Priority: P1)

A host opens **Packs**, creates a pack ("10-class pass": 10 sessions, a price, a validity period, one of their installed payment apps, and the event types it is valid for), and gets a public sales page. A client opens the sales page, enters name and email, pays, and receives a **Pack purchased** email with a **Manage pack** link.

**Why this priority**: Nothing else exists without a pack that can be defined and bought. It replaces the spreadsheet-and-payment-link process hosts use today.

**Independent Test**: With the feature turned on, a host with a payment app creates a pack covering one of their own event types, a client buys it on the sales page, and the purchase shows as active for the host and in the client's email.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app, **When** they create a pack with valid fields and at least one of their own event types, **Then** the pack is saved, a sales page exists at the host's public address, and a "Packs" tab appears on their public profile.
2. **Given** a sales page, **When** a client enters name and email and completes payment, **Then** the purchase becomes active only after the payment provider confirms the payment, the expiry is set from the pack's validity, and the buyer receives the Pack purchased email with the Manage pack link.
3. **Given** a client who starts checkout but does not pay, **When** they return to the "Pack purchased" screen or anyone opens that screen's address, **Then** the purchase stays unpaid and cannot be used to book.
4. **Given** a pack with purchases, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered; an archived pack cannot be bought, and existing purchases keep working.
5. **Given** a host creating a pack, **When** they enter 0 or 101 sessions, a price of 0, a validity of 29 or 731 days, no event type, or a payment app that is not one of their own installed payment apps, **Then** the pack is not saved and the invalid field is identified.

---

### User Story 2 - Client books with a pack (Priority: P1)

A client opens an event type covered by their pack, picks a slot and fills in the booking form. Once the Booker knows the email address really is theirs, it shows **Your sessions**: their packs that cover this event type ("10-class pass — 7 of 10 left, valid until 12 May 2027"), with **Use a session from this pack** ticked, and the upcoming sessions already booked with the pack. The price and payment step are hidden, the button reads **Book with pack**, and after booking the confirmation screen and email show "Paid with 10-class pass · 6 left".

**Why this priority**: This is the reason the feature exists: a client who already paid books without paying again, without typing a pack code every week.

**Independent Test**: A client with an active pack books a covered event type; the booking is created as paid with no payment step, and the pack balance drops by exactly one.

**Acceptance Scenarios**:

1. **Given** a client whose email is confirmed as theirs (see FR-020) and who holds an active pack covering the event type, **When** they fill in the booking form, **Then** Your sessions appears with the soonest-expiring covering pack pre-selected, and the price and payment step are hidden.
2. **Given** that client, **When** they confirm the booking, **Then** the booking is created as paid without any payment, exactly one session is taken from the pack, and the confirmation shows the pack title and sessions left.
3. **Given** someone who types another person's email address into the booking form and has not confirmed it, **When** the form is filled in, **Then** no pack information for that address is shown (not titles, balances, upcoming sessions, booking links, nor whether any pack exists) and a booking cannot be paid with that person's pack.
4. **Given** a pack with one session left, **When** two bookings using it are submitted at the same moment, **Then** exactly one succeeds as a pack booking and the other is refused with "This pack can't be used for this booking."
5. **Given** a pack that is expired, closed, unpaid, has no sessions left, does not cover the event type, or does not list the booker's email as buyer or member, **When** a booking is submitted with that pack, **Then** the booking is refused with "This pack can't be used for this booking." and nothing is created.
6. **Given** a client with a covering pack, **When** they untick **Use a session from this pack**, **Then** the normal price and payment step return and no session is taken.
7. **Given** an event type that requires confirmation, **When** a client books it with a pack, **Then** the booking waits for the host's confirmation as usual; if the host declines it, the session goes back to the pack.

---

### User Story 3 - Client reschedules or cancels a pack booking (Priority: P2)

A client opens their booking page and reschedules or cancels exactly as today. Rescheduling keeps the same session on the new time. Cancelling puts the session back in the pack.

**Why this priority**: Harbourline's core ask: clients move appointments without losing a paid session. Without it packs feel unfair and hosts fall back to manual fixes.

**Independent Test**: Book with a pack, reschedule (balance unchanged), then cancel (balance goes up by one, once).

**Acceptance Scenarios**:

1. **Given** an upcoming pack booking, **When** the client or host reschedules it, **Then** the new booking is paid by the same session and the pack balance is unchanged, neither lower nor higher.
2. **Given** an upcoming pack booking, **When** the client or the host cancels it before its start time, **Then** the session is returned once and the balance rises by one.
3. **Given** a pack booking, **When** the host uses **Request reschedule**, **Then** the session is returned and the client books again with the pack.
4. **Given** a pack booking that was already cancelled (session returned), or whose start time has passed, **When** someone reschedules it where the event type permits that, **Then** the new booking needs a new session from the pack, or normal payment; the old session is not reused.
5. **Given** a purchase that expired after a booking was made, **When** the booking's date arrives, **Then** the booking is unaffected.

---

### User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

Kinetic's coordinator creates "10-class pass, any instructor". In **Valid for** she searches by instructor name, username or event type title and adds each instructor's "Mat Pilates 55 min". Each instructor approves having their event type covered. Clients buy from the coordinator's sales page and book with any approved instructor; instructors see the bookings in their own list labelled "Paid with pack".

**Why this priority**: Studios, clinics and tutoring centres (three of four design partners) need one pack across practitioners. It builds on stories 1 and 2.

**Independent Test**: A coordinator adds a colleague's event type to a pack, the colleague approves, a client buys the pack and books the colleague's event type at no further cost.

**Acceptance Scenarios**:

1. **Given** a coordinator editing Valid for, **When** they search, **Then** results contain only event types that are publicly listed on their host's profile, matched by host name, username or event type title.
2. **Given** a coordinator who adds another person's event type, **When** the pack is saved, **Then** that event type is shown as awaiting approval and the pack cannot be used to book it until someone who can manage that event type approves.
3. **Given** an approved event type, **When** a client with the pack books it, **Then** the booking is free of further charge and appears in the instructor's Bookings list labelled "Paid with pack".
4. **Given** an instructor who approved, **When** they withdraw approval or the coordinator removes the event type, **Then** new pack bookings for that event type are refused and existing bookings stay as they are.
5. **Given** a pack that clients already hold, **When** a newly added event type is approved, **Then** existing holders can book it with their pack at once.
6. **Given** an instructor whose event type is covered, **When** they look for the pack's holder list, **Then** they have no access to it; only the pack's owner does.

---

### User Story 5 - Pack holder manages the pack and shares it (Priority: P2)

From **Manage pack** the holder sees the pack, sessions left, expiry, members and all past and upcoming sessions, books from the list of covered event types with the pack pre-selected, and adds up to five people by name and email. Those people book with their own email like the holder.

**Why this priority**: Brightpath's siblings share one block; parents and clients need to see what is left.

**Independent Test**: Open the Manage pack link from the purchase email, add a person, and have that person book a covered event type with their own confirmed email.

**Acceptance Scenarios**:

1. **Given** the Manage pack link, **When** it is opened, **Then** it shows the pack, sessions left, expiry, members and every past and upcoming session with a link to its booking page.
2. **Given** a holder with four members, **When** they add a fifth and then a sixth, **Then** the fifth is added and the sixth is refused.
3. **Given** a newly added member, **When** they book a covered event type with their own confirmed email, **Then** they can use the pack exactly like the holder; they receive no email about having been added.
4. **Given** a removed member, **When** they try to book with the pack, **Then** it is refused; bookings they already made stay in place.
5. **Given** a member or guest, **When** they receive a booking email for a pack booking, **Then** it contains no Manage pack link.
6. **Given** an incorrect or guessed Manage pack address, **When** it is opened, **Then** nothing about any pack is shown, and repeated attempts are slowed down.

---

### User Story 6 - Host looks after holders (Priority: P3)

In **Packs → Holders** the pack's owner sees every purchase (buyer, members, sessions used and left, expiry, status, every session use with its booking), adds a holder who paid in cash or by bank transfer, closes a purchase, and adds or removes sessions with a note.

**Why this priority**: Needed for day-to-day support and manual refunds, but the buy-and-book loop works without it.

**Independent Test**: Add a holder manually, book with that pack, adjust sessions with a note, close the purchase, and see each step in the holder list and the audit trail.

**Acceptance Scenarios**:

1. **Given** the pack's owner, **When** they add a holder manually, **Then** the purchase is active at once and the buyer receives the Pack purchased email.
2. **Given** a closed purchase, **When** anyone tries to book with it, **Then** the booking is refused; bookings already made are not cancelled and are listed to the owner so they can cancel them if they wish.
3. **Given** a purchase with 4 of 10 sessions used, **When** the owner tries to reduce the total below 4 or adjusts without a note, **Then** the adjustment is refused.
4. **Given** any user who is not the pack's owner, including an instructor whose event type the pack covers, **When** they try to see holders, add a holder, close a purchase or adjust sessions for that pack, **Then** it is refused.

---

### User Story 7 - Recurring and seated bookings with a pack (Priority: P3)

A parent books a weekly lesson for a term with a pack; the Booker limits the number of occurrences to the sessions left and each occurrence uses one session. On seated events, each seat booked with a pack uses one session.

**Why this priority**: Important for Brightpath and for classes, but an extension of the single-booking flow.

**Independent Test**: With 5 sessions left, book a weekly recurring event; at most 5 occurrences can be chosen and the balance ends at 0.

**Acceptance Scenarios**:

1. **Given** a pack with 5 sessions left and a recurring event type, **When** the client books, **Then** the Booker offers at most 5 occurrences and each created occurrence takes one session.
2. **Given** a request for more occurrences than sessions left that reaches the system by any route, **When** it is processed, **Then** no more pack-paid occurrences are created than sessions were left.
3. **Given** a seated event, **When** two different clients each book a seat with their own packs, **Then** each pack loses one session; when one of them cancels their seat, only that client's session is returned.

---

### User Story 8 - Balance reminders (Priority: P3)

The buyer is told when the pack is running low (one session left) and seven days before it expires with sessions unused.

**Why this priority**: Helps clients use what they paid for and drives re-purchase; not needed to buy or book.

**Independent Test**: Use a pack down to one session and see one Pack running low email; let a pack with sessions left reach seven days before expiry and see one Pack expiring email.

**Acceptance Scenarios**:

1. **Given** a pack whose balance drops to exactly one session, **When** that booking is made, **Then** the buyer receives one Pack running low email; it is not repeated if the balance later returns to one after a cancellation and rebooking within the same day.
2. **Given** an active pack with sessions left, **When** it is seven days from expiry, **Then** the buyer receives one Pack expiring email; a pack with no sessions left, or no expiry, sends none.

---

### Edge Cases

- **Reschedule must not also return the session.** Rescheduling marks the original booking as cancelled internally. That must count as a move of the session, never as a cancellation, or every reschedule would hand back a free session.
- **Declined and lapsed requests.** A pack booking that the host declines, or that is never confirmed and lapses, returns its session just like a cancellation, even though it is not "cancelled".
- **Cancelling after the start time.** No automatic return; the pack's owner can add a session manually with a note.
- **Return to an expired or closed pack.** The session is recorded as returned but cannot be booked; the pack's owner decides whether to make it good manually.
- **The same cancellation reported twice**, or through several routes: the session is returned once. The used count never goes below zero or above the total.
- **Pack bookkeeping fails while booking.** The client is told the booking did not go through and can retry; the system never ends up with a pack-paid booking that took no session.
- **Guest emails.** Only the main booker's email decides whether a pack can be used. A guest whose email is on a pack does not make the booking eligible, and guests learn nothing about the pack beyond a "Paid with pack" label.
- **Reschedule to a different event type**: the session moves only if the pack covers the new event type as well; otherwise it is treated as a new booking.
- **Host changes the price, session count or validity after sales.** Existing purchases keep what they bought. A client mid-checkout pays the price shown when checkout started.
- **Payment confirmed twice, late, or for the wrong amount.** A repeated confirmation changes nothing and sends no second email. A confirmation whose amount, currency or receiving account does not match the purchase does not activate it.
- **Abandoned checkouts** are cleaned up after a period and never count towards "Limit to N purchases per email".
- **Payment app removed** from the owner's account: the pack goes off sale until another is selected; existing purchases keep working.
- **Covered event type deleted or hidden.** A deleted event type drops out of the pack; a pack left with none goes off sale. Hiding an already-covered event type does not remove coverage.
- **Feature turned off** after sales: no pack page, lookup or pack booking works; existing bookings stay as they are; balances are intact when it is turned on again.
- **Address clashes.** A user named "packs" or an event type with the address "packs" must not be shadowed by, or shadow, the new pages.
- **Leaked Manage pack link.** The pack's owner can issue a new link from Holders, which stops the old one working.
- **Buyer mistyped their email at purchase.** The pack's owner can correct the buyer email from Holders; the change is audited and a new Manage pack link is sent to the new address.
- **Same email is buyer on one pack and member on another**, or holds several covering packs: all are offered; the soonest-expiring is pre-selected and packs without expiry come last.

## Requirements *(mandatory)*

PRD requirement numbers are given in brackets for traceability.

### Functional Requirements

**Pack definitions**

- **FR-001**: A host MUST be able to create, edit, duplicate, archive and delete their own packs from **Packs**. Deletion MUST be possible only while the pack has no purchases of any status; otherwise only archiving. [PRD FR-1]
- **FR-002**: A pack MUST have: title, address (unique per owner), optional description, sessions (1–100), price (greater than zero), currency, validity (30–730 days from purchase, or no expiry), payment app, Valid for (at least one event type), and an optional limit of N purchases per email. [PRD FR-2]
- **FR-003**: The payment app MUST be one that the pack's owner has installed on their own account and that supports the chosen currency. Money from sales goes to the owner's account with that payment app.
- **FR-004**: An archived pack MUST stop being purchasable and disappear from the owner's public profile immediately; existing purchases keep working.
- **FR-005**: Pack title and description are shown publicly and MUST be displayed as text with the same safeguards as event type titles and descriptions.

**Valid for and consent**

- **FR-006**: Valid for MUST let the owner pick from their own event types and search other hosts' event types by host name, username or event type title. Search results MUST contain only event types publicly listed on their host's profile and only information already public there, and the search MUST be limited in rate. [PRD FR-3]
- **FR-007**: An event type MUST count as covered by a pack only if (a) the pack's owner is allowed to manage that event type, or (b) someone allowed to manage that event type has approved its inclusion in that pack. Until then it is shown to the owner as awaiting approval and MUST NOT be bookable with the pack or shown as covered on the sales page.
- **FR-008**: The people who can manage an event type MUST be notified of a request to cover it, MUST be able to approve or decline, and MUST be able to withdraw approval later. Withdrawal stops new pack bookings for that event type and leaves existing bookings untouched.
- **FR-009**: Changes to the covered event types MUST apply to existing purchases immediately. [PRD FR-4]
- **FR-010**: The sales page MUST list the covered event types grouped by host with each host's name and avatar. [PRD FR-5]

**Purchase**

- **FR-011**: The sales page MUST collect the buyer's name and email and start a checkout with the pack's payment app for the pack's price and currency. The purchase starts unpaid. [PRD FR-6]
- **FR-012**: A purchase MUST become active only on a payment confirmation that is verified as coming from the payment provider and that matches the purchase's amount, currency and receiving account. Returning to the "Pack purchased" screen MUST NOT activate anything. On activation the expiry is set from the validity and the Pack purchased email is sent. [PRD FR-7]
- **FR-013**: Activation MUST happen at most once per purchase, however many times the provider reports the payment.
- **FR-014**: Each purchase MUST keep the number of sessions and the price that applied when it was bought, unaffected by later edits to the pack.
- **FR-015**: Where a per-email purchase limit is set, checkout MUST be refused once that email has reached it. Only paid or manually added purchases count.
- **FR-016**: Starting a checkout MUST be limited in rate, and unpaid purchases MUST be removed after a period without payment.
- **FR-017**: The pack's owner MUST be able to add a purchase manually from Holders; it is active at once. [PRD FR-8]

**Showing packs in the Booker**

- **FR-018**: On an event type covered by at least one pack, the booking form MUST offer every visitor the same way to use a pack, whatever email they type, so that the form never reveals whether a given email address holds a pack.
- **FR-019**: Pack information for an email address (pack titles, hosts, balances, expiry, upcoming sessions, booking links, purchase identifiers, or the mere existence of a pack) MUST be shown only to someone who has shown that the address is theirs. [PRD G3; replaces the open lookup in PRD FR-10]
- **FR-020**: A person shows that an email address is theirs in one of these ways: (a) they are signed in to an account with that verified address; (b) they arrived from **Book with this pack** on the Manage pack page of a pack that lists that address as buyer or member; (c) they entered a one-time code sent to that address. A successful confirmation by (c) MUST be remembered on that browser for 30 days so that regular clients are not asked each week.
- **FR-021**: Sending one-time codes MUST be limited per email address and per requester, and attempts to guess a code MUST be limited.
- **FR-022**: Once the email is confirmed, **Your sessions** MUST list the active, unexpired purchases with sessions left that cover the current event type and where the email is buyer or member, showing pack title, host name, sessions left of total, expiry, and the upcoming sessions booked with the pack (start time, event type title, host name). A booking link is shown only for sessions booked with the confirmed email itself. Packs that do not cover the current event type are not shown in the Booker. [PRD FR-10, 5.3]
- **FR-023**: When at least one pack is listed, the soonest-expiring MUST be pre-selected, the price and payment step hidden and the button read **Book with pack**; the client MUST be able to untick it to pay normally or choose another pack. [PRD FR-11]
- **FR-024**: Your sessions MUST work the same in the embed. Where an embedding site prevents the browser from remembering the confirmation, the client confirms their email again.

**Booking with a pack**

- **FR-025**: A booking MUST be accepted as paid by a pack only if, at the moment of booking, all of the following hold: the feature is on; the purchase is active and unexpired; the event type is covered (FR-007); a session is left; the main booker's email is the purchase's buyer email or one of its member emails; and the person booking has shown that this email is theirs (FR-020). Otherwise the booking MUST be refused with "This pack can't be used for this booking." and nothing is created. This MUST be enforced by the system itself and not only by what the booking form shows. [PRD FR-12]
- **FR-026**: Knowing a purchase's identifier, with or without the holder's email address, MUST NOT be enough to see the pack or to book with it.
- **FR-027**: Taking the session and creating the booking MUST succeed or fail together. There MUST never be a pack-paid booking without a session taken for it, nor a session taken without a booking. [PRD G4; replaces the "record afterwards, never fail the booking" behaviour of PRD FR-14 and §7.2]
- **FR-028**: Across any number of simultaneous bookings, recurring occurrences and seats, the sessions in use on a purchase MUST never exceed its total, and the used count MUST never fall below zero.
- **FR-029**: A pack booking MUST skip the event type's payment entirely (no charge, booking marked paid), whatever the event type's own price, duration or host. All other event type settings MUST keep applying: requires confirmation, booker email verification, booking limits, minimum notice, seats. [PRD FR-13, FR-17]
- **FR-030**: The record that a booking was paid with a pack MUST be written only by the system after the checks in FR-025. Anything a booking request supplies that imitates that record MUST be ignored or refused.
- **FR-031**: Recurring bookings: each occurrence is a separate booking using one session. The Booker MUST cap the occurrences at the sessions left and the system MUST enforce the same cap itself. [PRD FR-15]
- **FR-032**: Seated events: each seat booked with a pack uses one session, tracked per seat so that seats on the same booking can be paid by different packs and returned separately. [PRD FR-16]
- **FR-033**: Bookings paid with a pack MUST be labelled "Paid with pack" in the host's Bookings list and on the booking page.

**Reschedule and cancel**

- **FR-034**: When an upcoming pack booking is cancelled before its start time by the client or the host, or is declined, or lapses unconfirmed, or the host requests a reschedule, its session MUST be returned to the pack exactly once, whichever route the cancellation takes. [PRD FR-18, FR-20]
- **FR-035**: Rescheduling a pack booking MUST move its session to the new booking: no new session is taken and none is returned. At any time a session is held by at most one live booking. [PRD FR-19]
- **FR-036**: A session MUST move on reschedule only if the original booking still holds a session that has not been returned, the original's start time has not passed, and the pack covers the new booking's event type. In every other case the new booking is treated as a new booking under FR-025.
- **FR-037**: Moving a session by reschedule MUST remain possible after the purchase has expired or been closed, and expiry MUST NOT affect bookings already made. [PRD FR-21]

**Manage pack and members**

- **FR-038**: Each purchase MUST have a Manage pack link that cannot be guessed. The page shows the pack, sessions left, expiry, members, and all past and upcoming sessions each linking to its booking page, and **Book with this pack** listing the covered event types with the pack pre-selected. [PRD FR-9]
- **FR-039**: Whoever has the Manage pack link can add up to 5 members by name and email and remove them. Members are not emailed. The buyer MUST be emailed whenever a member is added or removed. [PRD FR-22]
- **FR-040**: The Manage pack link MUST be sent only to the buyer's email address. It MUST NOT appear in emails to members, guests, other attendees or hosts, nor in calendar entries or data sent to third-party integrations.
- **FR-041**: Manage pack pages MUST be kept out of search engines, MUST not pass their address on to other sites, and attempts to open non-existent Manage pack addresses MUST be limited in rate.
- **FR-042**: The pack's owner MUST be able to replace a purchase's Manage pack link, which stops the old one working and sends the new one to the buyer.

**Holders (pack owner)**

- **FR-043**: Holders MUST list each purchase of the owner's packs: buyer name and email, members, sessions used and left, expiry, status, and every session use with its booking. [PRD FR-23]
- **FR-044**: The owner MUST be able to close a purchase (no further bookings; existing bookings are kept and listed to the owner), to add or remove sessions with a mandatory note, and to correct the buyer's email. The total can never be set below the sessions in use nor above 1,000.
- **FR-045**: Every pack, holder and purchase action by a signed-in user MUST be allowed only to the owner of the pack concerned, checked for the specific pack or purchase being acted on.

**Emails**

- **FR-046**: **Pack purchased** MUST go to the buyer with the pack, sessions, expiry and Manage pack link. [PRD FR-24]
- **FR-047**: Booking emails for pack bookings MUST show a "Paid with pack" block in place of the payment block. For the main booker it shows pack title and sessions left after this booking; the Manage pack link is added only when the main booker is the buyer. Hosts see the pack title; guests see only the "Paid with pack" label. [PRD FR-25]
- **FR-048**: **Pack running low** MUST go to the buyer when one session is left, and **Pack expiring** seven days before expiry if sessions are left, each at most once per day per purchase. [PRD FR-26]

**Rollout and records**

- **FR-049**: The whole feature MUST sit behind an instance-wide switch controlled by the instance admin, off by default in the beta and on by default at GA. While off, no pack page, public lookup, checkout or pack booking works, and a booking request naming a pack is refused. While on, every user with an installed payment app sees **Packs**; there is no per-user setting. [PRD §10]
- **FR-050**: Each purchase, activation, session use, return, move on reschedule, manual adjustment, closure, member change, coverage approval or withdrawal, and Manage pack link replacement MUST be recorded with who did it, the purchase, the booking where relevant, and the used count before and after. [PRD §11]
- **FR-051**: No new webhook events in v1. Booking-created notifications for pack bookings MUST include the purchase identifier, which is safe to share because of FR-026. [PRD §11]
- **FR-052**: Email addresses MUST be compared without regard to upper or lower case.

### Key Entities

- **Session pack**: What a host sells. Owner, title, address, description, number of sessions, price and currency, validity, payment app, optional per-email purchase limit, archived or not, and the event types it is valid for.
- **Covered event type**: The link between a pack and an event type, with its consent state (covered because the owner manages it, awaiting approval, approved and by whom, withdrawn).
- **Purchase**: One client's copy of a pack. Buyer name and email, status (awaiting payment, active, closed), sessions total and used, price paid, expiry, the payment it was activated by, and its secret Manage pack link.
- **Member**: A name and email the holder added to a purchase; at most five per purchase.
- **Session use**: One session taken from a purchase for one booking or one seat; either in use or returned, and whether it was moved from an earlier booking by a reschedule.
- **Email confirmation**: Evidence that a browser's user controls an email address, valid for 30 days.
- **Audit entry**: Who did what to which purchase or booking, with the used count before and after.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with a payment app already installed creates a pack and has a working sales page in under five minutes.
- **SC-002**: A returning client books with a pack in no more steps than booking a free event; a first-time client on a new browser has exactly one extra step (confirming their email), once per 30 days.
- **SC-003**: In testing with at least 1,000 simultaneous and repeated booking, cancelling and rescheduling attempts against packs, no purchase ever has more sessions in use than its total, and every pack-paid booking has exactly one session held for it.
- **SC-004**: In security testing, a person who knows a holder's email address and purchase identifier but controls neither the mailbox nor the Manage pack link obtains no pack information and makes zero bookings with the pack.
- **SC-005**: No event type is ever booked free of charge through a pack unless someone who manages that event type owns the pack or approved the coverage: zero such bookings in testing and in beta audit records.
- **SC-006**: Any sequence of reschedules followed by a cancellation before the start time leaves the pack balance exactly where it was before the first booking.
- **SC-007**: No purchase becomes active without a matching confirmed payment or a manual addition by the pack's owner: zero exceptions in beta audit records.
- **SC-008**: During beta, at least 50% of bookings on covered event types by pack holders are made with the pack, and design partners report that they no longer keep a separate sheet of pack balances.
- **SC-009**: Support tickets tagged `payments/discounts` fall by at least 40% in the quarter after GA compared with the 57 in Q3 2026.
- **SC-010**: Your sessions appears within two seconds of a confirmed email being entered, for 95% of bookings.

## Assumptions

**Decisions that depart from the PRD.** The PRD's goals G3 (only the buyer and the people they add can see or use a pack) and G4 (never more sessions than paid for) cannot be met by some of the mechanisms the PRD describes. Nobody was available to ask, so the goals were taken as binding and the mechanisms adjusted. These should be confirmed at the design-partner review on 2027-01-14.

- **Email must be confirmed before a pack is shown or spent** (FR-018 to FR-026). The PRD shows pack details, upcoming sessions and booking links to anyone who types an email address into the Booker (PRD FR-10, §7.4), and lets a booking spend a pack when the typed email matches (PRD FR-12). Email addresses are not secret, so anyone could read another person's sessions (sensitive for a counselling practice), open their bookings, and use up their sessions. "No account, no code" (G2) is read as "no account and no pack code to type every week": a one-time email confirmation, remembered for 30 days, and none at all when coming from the Manage pack link or when signed in. This is the main cost to G2 and the main item for the review call.
- **The Booker shows only packs that cover the current event type.** PRD FR-10 returns every pack on the instance for the email; PRD 5.3 describes only covering packs. The narrower reading was chosen; all packs are visible from Manage pack.
- **Other hosts' event types need their approval** (FR-007, FR-008). The PRD lets a pack owner cover any public event type on the instance (PRD FR-3, §9) while pack bookings skip that event type's own payment and the money goes to the pack owner. Any user could then sell a cheap pack for someone else's paid event type. Approval by someone who manages the event type keeps the coordinator flow (one approval per instructor per pack) and closes this.
- **A session is taken as part of making the booking, not afterwards** (FR-027, FR-028). The PRD checks the balance first and records the use later in a step whose failures are only logged (PRD FR-14, §7.2). Two simultaneous bookings, or a failed record, would give sessions away. Consequence: in the rare case that pack bookkeeping fails, the booking fails and the client retries.
- **Reschedule moves the session and is limited** (FR-035, FR-036). The PRD both copies the session to the new booking and returns sessions on every route that marks a booking cancelled (PRD §7.2); a reschedule marks the original cancelled, so each reschedule would return a free session. Instances can also permit rescheduling past or cancelled bookings, which would let one session be reused indefinitely.
- **Declined and lapsed booking requests return the session** (FR-034); the PRD covers only cancellation.
- **One session per seat** (FR-032) requires session uses to be tracked per seat. The PRD's data model allows one session use per booking, which cannot express PRD FR-16; the data model needs adjusting at planning.
- **The Manage pack link goes only to the buyer** (FR-040, FR-047). The PRD puts it in all attendee and organizer booking emails (PRD FR-25), which would give member-management rights to members, guests and instructors, contrary to PRD §4 and §9.
- **Payment confirmation must be verified and match the purchase** (FR-012, FR-013); the PRD says only that success is "keyed by the payment app's external id".
- **The buyer is emailed when members change** (FR-039), as a safeguard for a link-based page. Members are still not emailed.

**PRD open questions, resolved for v1**

- No coupon field on the sales page in v1; revisit with Deposits.
- The pack is not shown in calendar event descriptions, since calendar entries are shared with guests and external calendars. It is shown only in Cal.diy and its emails.
- Archived packs disappear from the public profile immediately.
- Per-member session caps are deferred to v2.

**Other assumptions**

- Out of scope as in the PRD: subscriptions, refunds of unused sessions through the payment provider (hosts refund in their provider's dashboard and close the purchase), gift cards or cash balances, and packs in API v2 and Platform atoms.
- A refund or dispute at the payment provider does not change a purchase automatically in v1; the owner closes it.
- "Someone who can manage an event type" means its owner and, for event types shared by a team, whoever the product already lets edit it.
- Validity runs from activation; a pack with no expiry never expires. Sessions left = total minus sessions in use.
- The per-email purchase limit is a sales rule and is not meant to stop a determined buyer using several addresses.
- Deleting a pack owner's account follows the product's existing account-deletion behaviour; warning the owner about active purchases is left to planning.
- Limits not given by the PRD were chosen as defaults: email confirmation remembered 30 days; manual session total capped at 1,000; reminder emails at most once per day per purchase.
- Depends on the existing payment apps and their payment confirmation handling, the existing booking, reschedule, cancellation and seat flows, the existing booker email verification, the instance feature switches, and the booking audit trail.
