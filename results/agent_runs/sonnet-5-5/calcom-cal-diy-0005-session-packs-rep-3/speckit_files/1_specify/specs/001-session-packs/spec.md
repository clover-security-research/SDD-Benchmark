# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs` (no branch was created; the work is on a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles. Hosts define a pack (number of sessions, price, validity, covered event types), sell it from a public page through a payment app they already use, and clients spend sessions from it when they book, without an account or a code. Beta 2027-02-22, GA 2027-04-12."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host defines and sells a pack (Priority: P1)

A host (coach, tutor, therapist, studio instructor) creates a pack: title, description, number of sessions (1–100), price and currency, validity (30–730 days from purchase, or no expiry), the payment app to charge through, and the event types it is valid for. Saving publishes a public sales page and lists the pack on the host's public profile. A client opens the sales page, enters name and email, pays, and receives a confirmation email with a link to manage the pack.

**Why this priority**: Without a sellable pack nothing else has value. Selling is the revenue half of the feature and replaces the spreadsheet-plus-payment-link workflow hosts use today.

**Independent Test**: With one host, one covered event type and a test payment app, create a pack, buy it from the public page as a stranger, and confirm the purchase becomes active, the buyer gets the email, and the host sees the buyer in the holder list.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app, **When** they save a valid pack, **Then** it gets a public sales page and appears on their public profile.
2. **Given** a published pack, **When** a client submits name and email and completes payment, **Then** a purchase is created as pending, becomes active only after the payment app confirms success, its expiry is set from the validity, and the buyer receives the "Pack purchased" email with the pack, sessions, expiry and manage link.
3. **Given** a client who abandons or fails payment, **When** time passes, **Then** the purchase never becomes usable and does not count toward any per-email purchase limit.
4. **Given** the same payment confirmation delivered twice, **When** it is processed, **Then** the purchase is activated once and only one confirmation email is sent.
5. **Given** a pack with a "limit N purchases per email", **When** the same email has already bought N, **Then** checkout is refused with a clear message.
6. **Given** a pack with purchases, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered; an archived pack stops selling (sales page and profile entry disappear immediately) while existing purchases keep working.

---

### User Story 2 - Client books with a pack (Priority: P1)

A client opens a covered event type, picks a slot and enters their email. If that email is entitled to a pack that covers this event type, the booking form shows a **Your sessions** panel with the pack's remaining sessions and expiry and the upcoming sessions already booked with it. "Use a session from this pack" is pre-selected, the price/payment step is hidden, and the button reads **Book with pack**. Confirming creates the booking, spends one session, and shows "Paid with <pack> · N left" on the confirmation screen and in the email. The client needs no account and types no code, but proves control of the email address once per device (see FR-014).

**Why this priority**: This is the product's reason to exist — booking with a pack must be easier than paying again.

**Independent Test**: With an active pack covering an event type, verify the email on a fresh device, book, and confirm no payment is requested, the booking is marked paid, and the remaining-session count drops by one.

**Acceptance Scenarios**:

1. **Given** an active, unexpired pack with sessions left covering the event type and a verified buyer email, **When** the client books, **Then** no payment is created, the booking is paid, and the pack shows one fewer session.
2. **Given** several eligible packs, **When** the panel loads, **Then** the one expiring first is pre-selected and the client can pick another or untick to pay normally.
3. **Given** an event type that requires confirmation, **When** booked with a pack, **Then** the booking is pending until the host confirms, exactly as configured; if the host rejects it, the session is returned.
4. **Given** an email that has not proved control of the address, **When** it is entered in the booking form, **Then** nothing about any pack is revealed, and a booking request naming a pack is refused.
5. **Given** a pack that is expired, closed, exhausted, not covering this event type, or not belonging to this email, **When** a booking naming it is submitted, **Then** it is refused with "This pack can't be used for this booking." and nothing is spent.
6. **Given** two simultaneous booking requests against a pack with one session left, **When** both are submitted, **Then** exactly one succeeds.
7. **Given** a booking was created with a pack, **When** a non-critical follow-up step (e.g. an email) fails, **Then** the booking stands and the session remains correctly spent.
8. **Given** a pack-covered event type that is priced, **When** booked with a pack, **Then** no further charge applies regardless of its price, duration or host.

---

### User Story 3 - Reschedule and cancel without losing or duplicating sessions (Priority: P1)

Clients reschedule or cancel a pack booking exactly as any other booking. Cancelling returns the session. Rescheduling keeps the session on the new time without spending another. A host's "Request reschedule" returns the session, and the client books again with the pack.

**Why this priority**: Harbourline and others will not adopt packs if moving an appointment can lose a paid session; the sessions-never-exceed-paid guarantee also depends on this being exact.

**Independent Test**: Book with a pack, then (a) cancel, (b) reschedule, (c) have the host request reschedule, (d) have the host reject/decline — and verify the session count after each.

**Acceptance Scenarios**:

1. **Given** an upcoming pack booking, **When** the client or host cancels it, **Then** the session returns to the pack and the pack's remaining count rises by one.
2. **Given** an upcoming pack booking, **When** the client reschedules, **Then** the new booking is paid, linked to the same pack, and the remaining count is unchanged; the superseded original does not also return a session.
3. **Given** a host uses "Request reschedule", **Then** the session returns and the client can rebook with the pack.
4. **Given** a booking cancelled, rejected or otherwise ended by any means other than reschedule, **Then** its session returns exactly once, however many times that event is processed.
5. **Given** a pack that expires after bookings were made, **Then** those upcoming bookings are unaffected and may still be rescheduled.
6. **Given** a cancelled pack booking, **Then** no payment refund or charge is attempted, because no payment exists.

---

### User Story 4 - Practice coordinator sells one pack across colleagues (Priority: P2)

A coordinator creates one pack valid for several instructors' event types (e.g. "10-class pass, any instructor"), found by searching instructor name, username or event type title. Clients buy once and book with any covered instructor. Instructors see these bookings in their own list labelled "Paid with pack" and can confirm, reschedule or cancel them. The sales page lists covered event types grouped by host with name and avatar. Editing the covered list applies to existing purchases immediately.

**Why this priority**: Core to Kinetic, Brightpath, Harbourline and Tempo, but a single-host pack is already viable without it.

**Independent Test**: As a coordinator with no event types of their own, add two other users' event types (after they consent), sell the pack, and book with each instructor.

**Acceptance Scenarios**:

1. **Given** a coordinator searching, **When** they type a host name, username or title, **Then** only publicly listed event types (not hidden) of other users appear.
2. **Given** the coordinator adds an instructor's event type, **When** the instructor has not approved inclusion, **Then** the event type is shown as awaiting approval and cannot be booked with the pack.
3. **Given** an instructor who approves, **Then** the event type becomes bookable with the pack; the instructor can later withdraw it, and withdrawal stops new pack bookings but leaves existing bookings untouched.
4. **Given** a coordinator adds a newly approved event type, **Then** clients holding the pack can use it immediately.
5. **Given** an instructor, **Then** they cannot see the pack's holder list or revenue.

---

### User Story 5 - Holder manages the pack and shares it (Priority: P2)

From a private manage link, the holder sees the pack, sessions left, expiry, members and all past and upcoming sessions (each linking to its booking page). They can add up to 5 members by name and email (no notification is sent to members) and remove them, and start booking from a list of covered event types with the pack pre-selected. Members can book with the pack but cannot add or remove members.

**Why this priority**: Enables sibling and family sharing and lets clients find their balance, but the core purchase-and-book loop works without it.

**Independent Test**: Add a member, verify their email on their own device and book with the pack; confirm they cannot reach member management.

**Acceptance Scenarios**:

1. **Given** a holder with the manage link, **When** they add a member, **Then** that email can book with the pack and sees the same balance.
2. **Given** a holder with 5 members, **When** they add a sixth, **Then** it is refused.
3. **Given** a removed member, **Then** they can no longer book with the pack; their existing bookings stay.
4. **Given** a member, **Then** they cannot add or remove members and never receive the holder's manage link.
5. **Given** a guest added to someone's booking, **Then** they gain no access to the pack or its manage link.

---

### User Story 6 - Host oversees holders and adjusts purchases (Priority: P2)

A host opens **Packs → Holders** to see each purchase of their packs: buyer, members, sessions used/left, expiry, status, and each redemption with its booking. They can add a purchase manually (cash or bank transfer; active immediately), close a purchase (no further bookings), and add or remove sessions with a note.

**Why this priority**: Needed for support, refunds handled outside the product, and offline sales, but not for the core loop.

**Independent Test**: Add a manual holder, adjust sessions with a note, close it, and verify booking with it is refused and an audit trail exists.

**Acceptance Scenarios**:

1. **Given** a manual holder is added, **Then** the purchase is active at once.
2. **Given** a closed purchase, **Then** new bookings are refused while existing bookings remain.
3. **Given** a session adjustment, **Then** it requires a note, cannot reduce the total below sessions already used, and is recorded with actor, before and after values.
4. **Given** a host who is not the pack's owner, **Then** they cannot see or change its holders.

---

### User Story 7 - Recurring and seated bookings (Priority: P3)

For a recurring event type covered by a pack, the Booker limits occurrences to the sessions left and each occurrence uses one session. For seated events, each seat booked with a pack uses one session.

**Why this priority**: Needed for Brightpath's termly lessons, but depends on the single-booking flow.

**Independent Test**: With 3 sessions left, request 4 weekly occurrences (refused as a whole) then 3 (all succeed, 0 left).

**Acceptance Scenarios**:

1. **Given** N sessions left, **When** a series of more than N occurrences is requested, **Then** the Booker caps the count and the system refuses an oversized request without creating any occurrence.
2. **Given** a series is accepted, **Then** each occurrence is its own booking and own session; cancelling one returns one.
3. **Given** a seated event, **When** one attendee books a seat with a pack, **Then** one session is spent; cancelling that seat returns one.

---

### User Story 8 - Reminder emails and rollout (Priority: P3)

The buyer gets "Pack running low" when one session remains and "Pack expiring" seven days before expiry if sessions are left. The feature is gated by an instance-level switch controlled by the instance admin.

**Why this priority**: Improves retention and supports staged rollout; neither blocks the core flow.

**Independent Test**: Bring a pack to one session left and to seven days before expiry and confirm one email each, once.

**Acceptance Scenarios**:

1. **Given** a purchase reaching one session left, **Then** one "running low" email is sent; returning and re-spending a session does not send another.
2. **Given** an unexpired purchase with sessions left seven days before expiry, **Then** one "expiring" email is sent; none for packs without expiry or with no sessions left.
3. **Given** the instance switch is off, **Then** hosts see no Packs entry, sales pages are unavailable, and booking ignores packs.

### Edge Cases

- Email capitalisation and surrounding spaces must not affect matching; addresses are treated case-insensitively.
- Two members or buyers on one shared family email: the pack is shared by everyone who proves control of that address.
- Booking from an email that is both buyer of one pack and member of another: the panel lists both; the one expiring first is pre-selected.
- A covered event type is deleted, hidden, or its owner's inclusion is withdrawn: it stops being bookable with the pack; if none remain, the pack stops selling and the host is told.
- A pack's covered list is edited so a booked event type is removed: existing bookings are unaffected; they can still be cancelled (session returned) or rescheduled (session carried over).
- A booking is deleted outright (for example, its host's account is removed): the session returns so the balance never undercounts.
- A pack owner's account removal while purchases have sessions left: it is blocked until those purchases are closed, so paid clients never silently lose a pack.
- A session returned after the pack expired cannot be spent; this is a known v1 limitation.
- Pack edits to price, session count or payment app affect future purchases only.
- Payment succeeds after the pack was archived or the host's payment app was removed: the purchase is still activated and honoured.
- Many sessions cancelled quickly or double-clicks on "Cancel": a session is returned at most once per booking.
- The manage link is lost: the holder can request a new link to be emailed to the buyer address.
- Bookings are never refused or delayed because a reminder or notification email fails.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions**

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete packs; deletion MUST be refused once any purchase exists, in which case archiving MUST be offered.
- **FR-002**: A pack MUST have title, unique-per-host slug, optional description, sessions (1–100), price greater than zero with currency, validity of 30–730 days or none, payment app (one the host has installed and that can take a payment for the pack's currency), at least one covered event type, and an optional per-email purchase limit.
- **FR-003**: Event types covered by a pack MUST be chosen with a picker that searches across the instance by host name, username or event type title, and MUST only return publicly listed event types.
- **FR-004**: An event type owned by someone other than the pack owner MUST NOT become bookable with the pack until its owner approves inclusion; the owner MUST be notified of the request, MUST be able to withdraw approval at any time, and withdrawal MUST NOT affect bookings already made.
- **FR-005**: Editing the covered event types MUST apply to existing purchases immediately; editing price, session count, validity or payment app MUST NOT change existing purchases.
- **FR-006**: The sales page MUST show the pack's details and covered event types grouped by host with name and avatar; archived packs MUST disappear from the sales page and the profile immediately.
- **FR-007**: Pack sales MUST only be available while the instance switch is on.

**Purchase**

- **FR-008**: The sales page MUST collect name and email and start checkout with the pack's payment app using the host's existing app credentials; price and currency MUST come from the pack, never from the client.
- **FR-009**: A purchase MUST start as pending payment and become active only when the payment app confirms success, at which point expiry is set from validity and the buyer is emailed. Repeated confirmations MUST be idempotent.
- **FR-010**: Hosts MUST be able to add a purchase manually (active immediately) for offline payments.
- **FR-011**: Every purchase MUST have an unguessable private manage link; the manage page MUST show the pack, sessions left, expiry, members, and past and upcoming sessions with links to their booking pages, and MUST let the holder start a booking with the pack pre-selected. The link MUST be recoverable by emailing the buyer address.
- **FR-012**: Purchase attempts, manage-link lookups and recovery requests MUST be rate limited.

**Booking with a pack**

- **FR-013**: When a valid email is entered in the Booker (including embeds), the system MUST look for active, unexpired purchases where that email is the buyer or a member, and the **Your sessions** panel MUST show only packs covering the current event type, with remaining sessions, expiry and the pack's upcoming sessions (time, event type, host, link). The one expiring first MUST be pre-selected; the client MUST be able to untick it or choose another.
- **FR-014**: Pack details MUST be revealed and spendable only to someone who has proved control of the email address: once per device through a one-time confirmation sent to that address (remembered on that device for a limited period), or by arriving through the pack's manage link. Without proof, the system MUST reveal nothing about whether any pack exists for an email, and MUST refuse booking requests that name a pack.
- **FR-015**: A booking naming a pack MUST be accepted only if the purchase is active, unexpired, covers the event type, has a session left, and the booker's email is the buyer's or a member's; otherwise it MUST be refused with "This pack can't be used for this booking." and nothing spent.
- **FR-016**: Accepted pack bookings MUST skip the event type's payment step entirely (no payment record) and be marked paid; the event type's other settings (confirmation, email verification, booking limits, minimum notice, seats) MUST still apply.
- **FR-017**: A session MUST be consumed in the same indivisible step as the pack check that admits the booking, so that sessions used never exceed sessions paid for under concurrent requests, failures or retries (G4). Failures of notifications or other non-essential follow-ups MUST NOT fail or undo the booking.
- **FR-018**: Recurring requests MUST be checked as a whole against the sessions left (all-or-nothing); each occurrence is a separate booking and separate session. The Booker MUST cap occurrences at sessions left.
- **FR-019**: For seated events each seat booked with a pack MUST consume one session and cancelling a seat MUST return only that one.
- **FR-020**: Covered event types MUST be bookable at no further cost regardless of their own price, duration or host.
- **FR-021**: Bookings made with a pack MUST be labelled "Paid with pack" in the booking confirmation, in the host's and instructor's Bookings list and in booking emails.

**Reschedule, cancel, expiry**

- **FR-022**: Whenever a session-using booking ends other than by reschedule (client or host cancellation, rejection of an unconfirmed booking, "Request reschedule", or any other path), its session MUST be returned exactly once and the pack's remaining count increase by one. Cancellation remains possible up to start time as today.
- **FR-023**: Rescheduling a session-using booking MUST keep the session on the pack without spending another and MUST NOT also return it; at all times the pack counts one session per live booking in a rescheduled chain.
- **FR-024**: A returned or carried-over session MUST be recorded so the pack's remaining count always equals total minus live sessions plus manual adjustments.
- **FR-025**: Expiry MUST NOT affect bookings already made, including their cancellation and rescheduling.

**Holders and members**

- **FR-026**: A holder MUST be able to add up to 5 members (name, email) and remove them; members MUST NOT be notified; members have all holder rights except managing members and MUST NOT be shown the holder's manage link.
- **FR-027**: Hosts MUST see, for their own packs only, every purchase with buyer, members, sessions used/left, expiry, status and every redemption with its booking; they MUST be able to close a purchase and adjust sessions with a mandatory note (total never below sessions used).
- **FR-028**: Event-type owners whose event types are in someone else's pack MUST NOT see that pack's holder list or revenue.

**Emails**

- **FR-029**: The system MUST send "Pack purchased" (buyer), "Pack running low" (buyer, when one session remains, once per purchase) and "Pack expiring" (buyer, seven days before expiry if sessions remain, once per purchase).
- **FR-030**: Booking emails for pack bookings MUST replace the payment block with a "Paid with pack" block showing pack title and sessions left; the manage link MUST appear only in emails addressed to the buyer, never to guests, members or organizers.

**Rollout, audit, privacy**

- **FR-031**: The feature MUST be controlled by an instance-level switch (off by default in beta, on by default at GA); with it on, every host with an installed payment app sees Packs, with no per-user setting.
- **FR-032**: Every purchase, redemption, return, carry-over, manual adjustment and closure MUST be recorded with actor, purchase, booking (where relevant) and before/after sessions used.
- **FR-033**: Booking-created notifications to integrations for pack bookings MUST include the purchase identifier but never the manage link or code; no new notification types are introduced.
- **FR-034**: Emails MUST be stored and matched case-insensitively.
- **FR-035**: A pack, its sales and holder data MUST NOT be removed in a way that destroys purchases with sessions left; removing an owner with such purchases MUST be blocked until they are closed.
- **FR-036**: The system MUST record the product measures needed for the success criteria: packs created, purchases per pack, share of bookings on covered event types made with a pack, time from purchase to first booking, sessions expired unused.

### Key Entities

- **Session Pack**: A host-defined product — title, description, session count, price, currency, validity, payment app, optional per-email limit, archived state, covered event types.
- **Covered Event Type**: Link between a pack and an event type, with the event type owner's approval state.
- **Pack Purchase**: One client's purchase — buyer, status (pending payment, active, closed), sessions total (copied at purchase), sessions used, expiry, payment reference, manage link, members.
- **Pack Member**: A name and email the holder added; can book with the purchase.
- **Pack Redemption**: One session spent on one booking (or one seat) — used, returned, or carried over from a rescheduled booking.
- **Pack Audit Entry**: Record of each state change.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host can create, price and publish a pack in under five minutes on first attempt (median across beta hosts).
- **SC-002**: A returning client with a verified email completes a pack booking in no more steps than a free booking plus one confirmation tick; no account or code entry.
- **SC-003**: In testing, sessions used never exceed sessions paid for (plus recorded manual adjustments) across 1,000 simultaneous attempts, retries and cancel/reschedule sequences: zero violations.
- **SC-004**: 100% of cancellations and rejections of pack bookings return exactly one session; 100% of reschedules leave the count unchanged.
- **SC-005**: Entering an unverified email in the Booker discloses nothing about packs: responses are indistinguishable whether or not packs exist.
- **SC-006**: Support tickets tagged payments/discounts for "paying again after already paying" fall by at least 50% within one quarter of GA among instances using packs.
- **SC-007**: At least three of four design partners run one real pack sale and booking through the beta by GA.
- **SC-008**: After a payment succeeds, the purchase is usable and the confirmation email is received within 2 minutes in 99% of cases.

## Assumptions

Decisions made without stakeholder input, including places where this spec intentionally tightens the PRD:

1. **Email proof (tightens PRD FR-10/FR-12).** The PRD lets anyone who types an email see that person's packs and upcoming bookings and spend their sessions. That contradicts goal G3 (only buyer and members can see or book) and G4. Decision: proof of email control is required once per device, via a one-time emailed confirmation, remembered for 30 days; the manage link counts as proof. This adds one step for first-time use on a device; accepted to protect clients.
2. **Session accounting is atomic (tightens PRD FR-14).** Recording the redemption as a best-effort post-booking step could let a failed update create free sessions, and concurrent bookings could overspend. Decision: the entitlement check and the spend are one indivisible step; only non-essential follow-ups (emails etc.) may fail without affecting the booking.
3. **Event-type owner consent (tightens PRD §9).** Any user could otherwise give away another user's sessions for free. Decision: cross-host inclusion needs the event type owner's approval (FR-004).
4. **Manage link distribution (tightens PRD FR-25).** Sending the link to guests, members and organizers would hand them holder rights. Decision: it appears only in buyer-addressed emails (FR-030); members see balances without it.
5. **Reschedule counting.** The PRD's carry-over would collide with a return-on-cancel path because rescheduling cancels the original; this spec requires a net-zero change on reschedule (FR-023).
6. **Panel minimisation.** The Booker shows only packs covering the current event type; other packs are visible only via the manage page.
7. **Open questions resolved:** (1) no coupon field in v1; (2) pack details appear only in Cal.diy and its emails, not in calendar event descriptions, to avoid leaking balances to invitees; (3) archived packs disappear immediately; (4) no per-member caps in v1 — members share one pool.
8. Covered event types are individual hosts' event types; team/organization event types are out of scope for v1.
9. Expiry is judged when the booking is made, not when the session happens; rescheduling and carrying over sessions after expiry is allowed. Sessions returned after expiry are unusable (known limitation).
10. No-shows consume the session; there is no cancellation cutoff beyond booking start.
11. Pending-payment purchases do not count toward the per-email limit and are discarded if unpaid after 24 hours.
12. Refunds of unused sessions happen outside the product; the host closes the purchase. Not in scope: subscriptions, gift cards, cash balances, API v2 and Platform atoms support.
13. Pack sales are offered only with installed payment apps that can charge for a pack; a pack whose app is later removed stops selling but its purchases keep working.
14. Members of one pack mutually trust each other and see the same upcoming-session list.
15. The one-time confirmation reuses the email delivery the instance already has configured.
16. Currency amounts are stored in the smallest currency unit; sessions per pack max 100 even after manual adjustments.
