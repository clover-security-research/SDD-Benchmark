# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Session Packs — sell sessions in bundles" (Marisol Etxeberria, last updated 2026-12-07). Hosts define a pack (number of sessions, price, validity, covered event types), sell it from a public page through a payment app they already have installed, and clients spend sessions from it when they book, with no account and no pack code. Web app and embed only. Beta 2027-02-22, GA in v6.5 on 2027-04-12.

> **Read first**: this specification departs from the PRD in several places where the PRD's own goals conflict with its described mechanics, or with how bookings behave today. The four that change what users see or do are one-time email confirmation, approval by event type owners, sessions being taken before a booking is confirmed, and who receives Manage pack links. All are listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates and sells a pack (Priority: P1)

A host defines a pack covering their own event types and shares its sales page. A client enters a name and email, pays through the host's payment app, and receives an email with the pack details and a personal Manage pack link.

**Why this priority**: Without packs that can be sold, nothing else in the feature has value.

**Independent Test**: Create a pack on an account with a payment app, buy it as a client with no account, and check that the purchase is active, the email arrives and the host sees the holder.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app and a visible event type, **When** they save a pack with valid details, **Then** it has a public sales page and appears in a "Packs" tab on their public profile.
2. **Given** a pack on sale, **When** a client completes payment, **Then** the purchase becomes active, its expiry is counted from activation, and the buyer receives the "Pack purchased" email.
3. **Given** a client who abandons or fails payment, **When** they try to book, **Then** no sessions are available from that purchase.
4. **Given** the payment provider reports the same successful payment twice, **When** the second report arrives, **Then** nothing is activated, extended or emailed again.
5. **Given** a pack with at least one purchase, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered.
6. **Given** a client who paid in cash, **When** the host adds them as a holder, **Then** the purchase is active at once and the client receives the "Pack purchased" email.

---

### User Story 2 - Client books with a pack (Priority: P1)

A pack holder opens a covered event type, picks a slot and enters their email. If that email is already confirmed on their browser, the "Your sessions" panel appears with a pack selected and they book without paying. On a new browser they confirm the email once first.

**Why this priority**: This is the core promise: clients who already paid are not asked to pay again.

**Independent Test**: With an active 10-session purchase, book a paid event type and check that no payment is requested, one session is used and the remaining balance is shown.

**Acceptance Scenarios**:

1. **Given** a holder whose email is confirmed on this browser, **When** they enter it on a covered event type, **Then** the panel shows the covering packs with balance and expiry, plus upcoming sessions booked with them, and the earliest-expiring pack is selected.
2. **Given** a selected pack, **When** the client views the form, **Then** price and payment are hidden and the button reads "Book with pack".
3. **Given** a selected pack with 7 sessions left, **When** the client books, **Then** the booking needs no payment, 6 sessions remain, and the client sees "Paid with 10-class pass · 6 left".
4. **Given** a holder on a new browser, **When** they choose "Have a pack?" and enter the code sent to their email, **Then** the panel appears and that browser is not asked again for 90 days.
5. **Given** a holder who arrives from their personal Manage pack link, **When** they choose "Book with this pack" and a covered event type, **Then** the pack is pre-selected with no code to type.
6. **Given** someone who types another person's email without confirming it, **When** the form reacts, **Then** it looks the same whether or not that email has a pack, and no pack, session or booking link is shown.
7. **Given** someone who knows a holder's email and purchase identifier but has not confirmed the email, **When** they submit a booking request with that pack, **Then** it is refused and no session is used.
8. **Given** a client with a pack selected, **When** they untick it, **Then** the event type's normal price and payment step return.

---

### User Story 3 - Sessions can never be overspent (Priority: P1)

A pack never yields more sessions than were paid for, even when several people book at once or something fails part-way.

**Why this priority**: Hosts provide a real hour for each session. Overspending is direct revenue loss.

**Independent Test**: With one session left, submit many simultaneous bookings from the holder and a member and check that exactly one succeeds.

**Acceptance Scenarios**:

1. **Given** one session left, **When** two pack bookings are submitted at the same moment, **Then** exactly one succeeds and the other is refused with "This pack can't be used for this booking."
2. **Given** a pack booking that fails after its session was taken (for example, the slot was just filled), **When** the failure occurs, **Then** the session is available again.
3. **Given** a session that cannot be taken, for any reason, **When** the client submits, **Then** no booking is created as paid.

---

### User Story 4 - Client reschedules or cancels (Priority: P1)

Clients move and cancel pack bookings as they do any other. A moved booking keeps its session; a booking cancelled before it starts gives it back.

**Why this priority**: Moving appointments without losing a paid session is Harbourline's main need, and errors here either cost clients sessions or hand out free ones.

**Independent Test**: Take one pack booking through reschedule, second reschedule and cancel, checking the balance after each step.

**Acceptance Scenarios**:

1. **Given** a pack booking and 6 sessions left, **When** the client reschedules, **Then** the new booking is paid with the pack and 6 remain.
2. **Given** a pack booking that was rescheduled one or more times, **When** the latest booking is cancelled before it starts, **Then** exactly one session is returned.
3. **Given** a pack booking, **When** the host rejects it, cancels it, or uses Request reschedule before it starts, **Then** its session is returned.
4. **Given** a host used Request reschedule, **When** the client picks a new time, **Then** a session is used again; if none can be used, the client pays normally or is refused.
5. **Given** a booking that has already been rescheduled, **When** its old reschedule link is used again, **Then** it does not produce a second booking on the same session.
6. **Given** a pack booking that has started, **When** it is cancelled, **Then** the session stays used, and the host may return it manually.
7. **Given** a purchase that has expired, **When** the client reschedules a booking made before expiry, **Then** the new booking stays on the pack.

---

### User Story 5 - Coordinator sells a practice-wide pack (Priority: P2)

A coordinator builds one pack covering several colleagues' event types. Each colleague approves the use of their event types, after which clients can book any of them with the pack.

**Why this priority**: This is the main need of three of the four design partners, but it builds on single-host packs.

**Independent Test**: Create a pack with event types of two colleagues, have one approve, and check that only the approved one is listed and bookable with the pack.

**Acceptance Scenarios**:

1. **Given** a coordinator, **When** they search by host name, username or event type title, **Then** only event types visible on public profiles are returned.
2. **Given** a colleague's event type is added, **When** the pack is saved, **Then** it is marked "Awaiting approval", its owner is notified, and it is neither advertised nor bookable with the pack.
3. **Given** a pending request, **When** the instructor approves, **Then** the event type is covered at once for new and existing purchases.
4. **Given** several requests from one coordinator, **When** the instructor opens them, **Then** they can approve all in one action.
5. **Given** an approved event type, **When** its owner withdraws approval, **Then** new pack bookings stop immediately and bookings already made are unaffected.
6. **Given** a pack booking with an instructor, **When** they view their Bookings list, **Then** it is labelled "Paid with pack" and they can manage it as usual, but cannot see the holder list.

---

### User Story 6 - Holder checks and shares a pack (Priority: P2)

A holder opens Manage pack to see the balance, expiry and sessions, and adds up to five people who can book with their own email.

**Why this priority**: Brightpath's siblings share blocks, and clients want to see their balance. Booking with the holder's own email works without it.

**Independent Test**: Add a member, book as that member, and check that both see the shared balance and that the member cannot change the member list.

**Acceptance Scenarios**:

1. **Given** a holder on their Manage pack page, **When** they add a person, **Then** that person can book with the pack after confirming their own email, and receives no notification of being added.
2. **Given** five members, **When** the holder adds a sixth, **Then** it is refused.
3. **Given** a member viewing the pack, **When** the page opens, **Then** they see the balance and sessions but cannot add or remove people.
4. **Given** a removed member, **When** they next try to view or book with the pack, **Then** they cannot, while their existing bookings remain.
5. **Given** a guest or host who receives a booking email, **When** they read it, **Then** it contains no Manage pack link and no balance.

---

### User Story 7 - Client books a recurring series (Priority: P2)

A parent books a weekly lesson for a term and each occurrence uses one session.

**Why this priority**: Essential for Brightpath, but limited to hosts with recurring event types.

**Independent Test**: With 5 sessions left, attempt 5 and then 6 occurrences.

**Acceptance Scenarios**:

1. **Given** 5 sessions left, **When** a client configures a series, **Then** they can choose at most 5 occurrences with the pack, or fewer if the event type's own limit is lower.
2. **Given** 5 sessions left, **When** a request for 6 occurrences is submitted despite the cap, **Then** the whole series is refused and nothing is booked.
3. **Given** a series with some occurrences in the past, **When** the remainder is cancelled, **Then** only sessions for occurrences that have not started are returned.

---

### User Story 8 - Host supports pack holders (Priority: P3)

The pack owner sees all purchases, adjusts sessions with a note, resends a client's link and closes purchases. Clients are told when a pack is running low or about to expire.

**Why this priority**: Replaces the spreadsheet and lowers support load, but sales and bookings work without it.

**Independent Test**: As owner, adjust, close and resend for a purchase; check the effects, the history, and that another host cannot do the same.

**Acceptance Scenarios**:

1. **Given** purchases of a host's packs, **When** they open Holders, **Then** they see buyer, members, sessions used and left, expiry, status and every session booked.
2. **Given** a purchase, **When** the owner adds or removes sessions, **Then** a note is required, the balance changes and the change is recorded.
3. **Given** a closed purchase, **When** anyone tries to book with it, **Then** it is refused, while upcoming bookings remain until someone cancels them.
4. **Given** another host on the instance, **When** they try to view or change a purchase of a pack they do not own, **Then** they are refused.
5. **Given** a buyer reports that their link was shared, **When** the owner replaces it, **Then** the old link stops working and the new one is emailed to the buyer only.

### Edge Cases

- **Payment after archiving**: if checkout started before the pack was archived and payment then succeeds, the purchase is honoured.
- **Payment mismatch**: a payment whose amount, currency or receiving account does not match the purchase does not activate it, and is recorded for the host.
- **Purchase with a mistyped email**: nobody can use it until the host fixes it by closing it and adding the right holder. The post-payment screen shows the address used but never the Manage pack link.
- **Seated events**: each seat uses its own session. Cancelling or moving one seat affects only that seat's session, and one client's pack never marks another client's seat as paid.
- **Expiry between opening the form and submitting**: the booking is refused, with the option to pay normally. Validity is judged when booking, so a session may take place after expiry.
- **Cancellation on an expired or closed purchase**: the session is returned to the record but cannot be booked unless the purchase is usable.
- **Same action repeated**: double submission, retries or concurrent cancellations use or return a session at most once.
- **Event type changes**: covered event types stay covered if later hidden, repriced or lengthened. A deleted event type is no longer covered; if none remain, the pack cannot be sold.
- **Payment app removed**: the sales page stops accepting purchases; active purchases keep working.
- **Holder is also a member of another pack**: all covering packs are offered. A buyer cannot be added as a member of their own purchase.
- **Feature turned off with packs outstanding**: selling and booking with packs stop; existing bookings stand, and cancellations and reschedules still update balances.
- **Browser that does not keep data inside an embed**: confirmation lasts for the current visit and may be needed again next time.
- **Bookings changed outside the web app** (API, connected apps, automatic processes): session return and carry-over still apply.

## Requirements *(mandatory)*

### Functional Requirements

#### Pack definitions

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete their own packs. A pack with any purchase, in any status, MUST NOT be deletable. Archiving MUST stop new sales and remove it from the public profile immediately, while existing purchases keep working.
- **FR-002**: A pack MUST have a title, a slug unique to its owner, 1–100 sessions, a price above zero, a currency, a validity of 30–730 days or none, one of the owner's installed payment apps, and at least one event type. Description and a limit on purchases per email are optional.
- **FR-003**: The Valid for picker MUST search the instance by host name, username or event type title, and MUST return only event types visible on their host's public profile. It MUST NOT expose or search by host email or other non-public details. The same visibility rule MUST be enforced on save, not only in the picker.
- **FR-004**: An event type the pack owner does not manage MUST be covered only after someone who manages it approves its use in that pack. The request MUST show the pack's title, owner, sessions and price, and state that bookings are made at no charge to the client and the pack owner receives the money.
- **FR-005**: Event type managers MUST be notified of requests, MUST be able to approve or decline them individually or together, and MUST be able to see and withdraw approvals at any time. Withdrawal MUST stop new pack bookings immediately and leave existing bookings unchanged.
- **FR-006**: Changes to Valid for, including approvals, MUST apply to existing purchases immediately. The owner MUST be warned before removing an event type while active purchases exist.
- **FR-007**: Each non-archived pack with at least one covered event type MUST have a public sales page at `/<username>/packs/<pack-slug>` listing covered event types grouped by host with name and avatar. Unapproved event types MUST NOT be listed. The profile's Packs tab MUST appear only when there is a pack to show, and existing event type and profile links MUST keep working.

#### Purchase

- **FR-008**: The sales page MUST collect name and email and start checkout for the pack's current price using the owner's payment app. The purchase MUST remain unusable until payment is confirmed.
- **FR-009**: A purchase MUST be activated only by a payment confirmation verified as coming from the payment provider and matching the purchase's amount, currency and receiving account. The client returning from checkout is not confirmation. Repeated confirmations MUST have no further effect.
- **FR-010**: Sessions, price, currency and validity MUST be fixed on the purchase when checkout starts, so later pack edits do not alter it. Expiry MUST be counted from activation.
- **FR-011**: Owners MUST be able to add a holder manually to their own packs; the purchase is active at once.
- **FR-012**: Where a pack limits purchases per email, the buyer MUST confirm their email before checkout. Active, expired, closed and manually added purchases count towards the limit; unfinished checkouts do not. If a payment completes after the limit has been reached, the purchase MUST be honoured and flagged to the owner.

#### Proving who the client is

- **FR-013**: The system MUST NOT disclose pack information for an email, or let a pack be used with it, until the person has shown they control that email. Typing an address is not proof. This MUST be enforced by the system on every lookup and booking, not only in the form.
- **FR-014**: Any one of these MUST count as proof: opening the personal pack link sent to that address; entering a one-time code sent to that address; or being signed in to an account with that verified address.
- **FR-015**: Proof MUST be remembered on that browser for 90 days, for that email only, and MUST work in the embed as far as the browser allows. It MUST NOT be forgeable or transferable to another email.
- **FR-016**: For an unproven email, the Booker MUST respond identically whether or not that email has a pack. On event types covered by a pack it MUST show the same "Have a pack? Confirm your email" option to everyone, and MUST never block booking and paying normally.
- **FR-017**: One-time codes MUST expire within 15 minutes and stop working after 5 wrong attempts. Requests for codes, code attempts, pack lookups, link openings and checkout starts MUST be rate limited both by requester and, where one is supplied, by email address.

#### Booking with a pack

- **FR-018**: Once the email is proven, the panel MUST show the usable purchases held by that email, as buyer or member, that cover the current event type, with title, pack owner's name, sessions total and used, expiry, and upcoming sessions booked with them. The purchase expiring first MUST be pre-selected, unless the client came from a specific pack; purchases without expiry come last. The client MUST be able to choose another or pay normally.
- **FR-019**: On submission, the system MUST accept a pack only if the purchase is active, unexpired, covers the event type, has enough sessions, and the booking email is both proven and the purchase's buyer or a current member. Otherwise it MUST refuse with "This pack can't be used for this booking." without revealing which check failed.
- **FR-020**: Sessions MUST be taken before a pack booking is confirmed, in a way that keeps the total within the purchase's allowance under simultaneous requests. If a session cannot be taken, the booking MUST NOT be created. If the booking is not created, the session MUST be released; a session held by an interrupted attempt MUST be released automatically within 15 minutes.
- **FR-021**: Emails, metrics and other follow-up to a pack booking MUST NOT delay or fail it. Taking the session is not follow-up work.
- **FR-022**: A pack booking MUST be recorded as paid without any payment being created, regardless of the event type's price, duration or host. Only the system's own session record may mark a booking as pack-paid; pack details supplied by the client in other booking data MUST be ignored.
- **FR-023**: Requires confirmation, booker email verification, booking limits, minimum notice, seat limits, and restrictions on cancelling or rescheduling MUST continue to apply. A booking awaiting confirmation holds its session.
- **FR-024**: For a recurring series, the form MUST cap occurrences at the sessions left, and the system MUST take sessions for the whole series up front or refuse it all. Each occurrence uses one session; sessions for occurrences that are not created MUST be released.
- **FR-025**: Each seat booked with a pack MUST use one session and be tracked separately from other seats.

#### Rescheduling, cancelling and rejection

- **FR-026**: When a pack booking or seat is cancelled or rejected before its start time, by anyone and through any route, its session MUST be returned exactly once. Cancellation after the start time MUST NOT return it automatically.
- **FR-027**: Rescheduling before the start time MUST move the session to the new booking without changing the balance, even if the purchase has expired or been closed. The change of status this causes on the original booking MUST NOT return a session. A session MUST be attached to at most one live booking or seat at any time.
- **FR-028**: Request reschedule MUST return the session if the booking has not started. A later rebooking MUST NOT inherit paid status: it MUST pass the checks of FR-019 and use a session, or be paid for normally.
- **FR-029**: The same rule MUST apply to rescheduling any booking whose session was already returned or moved, or that has already started. None of these may create a booking that is paid without using a session.
- **FR-030**: A rescheduled booking MUST stay on an event type the pack covers, or on the same event type as the original.

#### Manage pack and members

- **FR-031**: Manage pack MUST show the pack, balance, expiry, members, and past and upcoming sessions, with a "Book with this pack" list of covered event types.
- **FR-032**: Pack links MUST be personal: the buyer's link allows managing members, and a member's link allows viewing and booking only. Links MUST be impossible to guess, MUST NOT be indexed by search engines or leaked to other sites, and MUST be replaceable, which disables the old one.
- **FR-033**: Pack links MUST be sent only to the address they belong to. They MUST NOT appear in messages, screens, calendar entries, webhooks, logs or lists reaching hosts, guests, other members or other seat holders.
- **FR-034**: Sessions booked by the viewer MUST link to their booking page. Sessions booked by others on the pack MUST show time, event type, host and booker's name only, because a booking link allows cancelling and exposes the booker's answers.
- **FR-035**: Buyers MUST be able to add up to 5 members by name and email, and remove them. The limit MUST hold under simultaneous requests. Members MUST NOT be emailed about being added. Removal MUST end their access immediately and keep their existing bookings.
- **FR-036**: Emails MUST be stored lower-cased and matched without regard to case.

#### Holders view

- **FR-037**: Only a pack's owner MUST be able to see its holders and purchases, close a purchase, adjust sessions, or resend or replace the buyer's link. This MUST be checked on every request against the specific purchase.
- **FR-038**: The holders view MUST show each session's time, event type, host, booker and status, but MUST NOT show booking answers or notes, or link to bookings the owner could not otherwise open.
- **FR-039**: Adjusting sessions MUST require a note and MUST NOT take the total below sessions already used. Closing a purchase MUST stop new bookings and leave existing ones in place.

#### Emails

- **FR-040**: The buyer MUST receive "Pack purchased" with pack, sessions, expiry and personal link, on activation only.
- **FR-041**: Booking emails for pack bookings MUST replace the payment block with "Paid with pack" and the pack title. Sessions left and the recipient's personal link MUST be included only in the copy sent to the buyer or member who booked. The booking page MUST show sessions left only to someone who has proven that person's email.
- **FR-042**: The buyer MUST receive "Pack running low" when use of a session brings the balance to 1, and "Pack expiring" 7 days before expiry if sessions remain. Neither is sent for closed purchases; "Pack expiring" is sent once per purchase.
- **FR-043**: User-supplied text in pack emails and pages MUST be shown as plain text, and all interface text MUST be translatable.

#### Rollout, records and metrics

- **FR-044**: The feature MUST be controlled by an instance-wide `session-packs` switch, off by default in beta and on at GA. When off, every pack page and action MUST be unavailable, not merely hidden, except that existing bookings continue to return and carry over sessions.
- **FR-045**: Packs MUST appear in navigation for every user with an installed payment app when the feature is on. Users without one MUST still be able to answer approval requests.
- **FR-046**: Purchase, activation, use, return, carry-over, adjustment, closure, member change, link replacement and approval change MUST each be recorded with who acted, the purchase or pack, the booking where relevant, and balance before and after where relevant. Records MUST NOT contain links or codes.
- **FR-047**: The system MUST make available: packs created, purchases per pack, share of bookings on covered event types made with a pack, time from purchase to first booking, and sessions expired unused.
- **FR-048**: Existing booking-created webhooks MUST include the purchase identifier for pack bookings. That identifier alone MUST NOT grant access to, or use of, a pack.

### Key Entities *(include if feature involves data)*

- **Session Pack**: What a host sells. Title, slug, description, sessions, price, currency, validity, payment app, purchase limit, archived state. Belongs to one owner.
- **Pack Coverage**: The link between a pack and an event type, with its approval state, who decided and when.
- **Pack Purchase**: One client's bought or manually added pack. Buyer name and email, status (pending payment, active, closed), the terms fixed at checkout, sessions used, expiry, payment reference. Expired is derived from the expiry date.
- **Pack Member**: A person, by name and email, allowed by the buyer to view and book with a purchase. At most five per purchase.
- **Pack Redemption**: One session's use by one booking or seat. Records whether it is held, used, returned, or moved to a rescheduled booking, and whether it was carried over.
- **Pack Link**: Personal access to a purchase for its buyer or one member; replaceable.
- **Confirmed Email**: Time-limited proof that a browser's user controls an email address.
- **Pack History Entry**: Record of a change to a purchase or pack, including adjustment notes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with an installed payment app can create a pack and open its sales page in under 5 minutes, without help.
- **SC-002**: On a browser where their email is confirmed, a client completes a pack booking with no more steps than booking a free event.
- **SC-003**: At least 80% of pack bookings are completed without typing a confirmation code, measured over the beta after each client's first booking.
- **SC-004**: Across all purchases, live sessions used never exceed sessions paid for or granted, including when 50 bookings compete for the last session.
- **SC-005**: After any sequence of booking, rescheduling, rejecting and cancelling before the start time, the balance matches the number of live or attended pack bookings in 100% of test cases.
- **SC-006**: In testing, someone who knows only a client's email address cannot find out whether that person has a pack, see any session, or spend one.
- **SC-007**: No event type can be booked with a pack without the agreement of someone who manages it.
- **SC-008**: Clients with a confirmed email see their packs within 1 second of finishing typing it, in 95% of cases.
- **SC-009**: Support tickets about letting already-paid clients book without paying again fall by 50% from the Q3 2026 level (57) in the first full quarter after GA.
- **SC-010**: During beta, Kinetic, Brightpath and Harbourline each run pack sales and bookings for four weeks without a parallel spreadsheet.

## Assumptions

### Decisions that change the PRD

No one was available to confirm these. Product and design should review them, ideally before the 2027-01-14 design-partner call.

| PRD says | This specification says | Why |
|---|---|---|
| Entering an email shows its packs and upcoming sessions, with booking links (FR-10, §7.4) | The email must be proven once per browser every 90 days (FR-013 to FR-017) | Otherwise anyone could type a client's address to see their therapy appointments and open links that cancel them. This breaks G3. |
| A pack is accepted if the booking email matches (FR-12) | The email must also be proven | Otherwise anyone who knows the address could spend the client's sessions. |
| "No code" (G2) | No pack code ever; an email code only on a new browser with no pack link | Pack links in emails count as proof, so most clients should never see a code. This is the lightest option found that keeps G3. |
| Lookup returns every purchase on the instance (FR-10) | Only purchases covering the current event type | The panel needs nothing more; the rest is on Manage pack. |
| Any public event type can be covered (FR-3, §9) | Its owner must approve (FR-004, FR-005) | Otherwise any user could sell, or give themselves, free access to a colleague's paid event types. |
| Sessions are recorded after booking, and failures only logged (FR-14, §7.2) | Sessions are taken first; only follow-up work is deferred (FR-020, FR-021) | Late or failed recording lets clients overspend, contradicting G4. |
| Series are checked per occurrence, with a cap in the form (FR-15, §7.2) | The whole series is checked and reserved up front | Avoids half-booked series and requests that bypass the form. |
| Every path to cancelled status returns the session (§7.2) | Only real cancellations do; rescheduling moves it | Rescheduling marks the original as cancelled, so each move would otherwise create a free session. |
| Only cancellation returns a session | Host rejection does too | A rejected booking has a different status and the client would lose a paid session. |
| Bookings can be cancelled up to start time "as today" (FR-18) | Existing cancellation rules are unchanged, but sessions are returned only before the start time | Bookings can currently be cancelled until they end, so a client could attend and get the session back. |
| One redemption per booking (§8) | One per booking or seat | Several clients can use packs on one seated booking. |
| Booking emails to attendees and organizers carry the Manage pack link (FR-25); whoever has the link manages members (§9) | Links are personal and go only to their owner; member links cannot manage people | Guests, hosts and members would otherwise gain the buyer's rights, contradicting §4. |
| Every session links to its booking page (FR-9) | Only the viewer's own sessions do (FR-034) | §9 limits booking control to the host and the attendee. |

### Answers to the PRD's open questions

- **Coupons**: not in v1; wait for the Deposits work.
- **Pack on the calendar event**: not shown. It appears only in Cal.diy and booking emails, since calendar entries reach guests.
- **Archived packs**: removed from the public profile immediately.
- **Per-member session caps**: deferred to v2.

### Scope and defaults

- Out of scope: subscriptions, automatic refunds of packs, gift cards or cash balances, creating or using packs through the public API or Platform components, and hosts booking with a client's pack on the client's behalf.
- Refunds are made by the host in their payment provider, followed by closing the purchase. Refunds and disputes do not close a purchase automatically.
- Cancelling has no pack-specific notice period; hosts use existing event type settings. A no-show keeps its session used.
- Adding a member shares the pack's session list with them; the page tells the buyer this when adding someone.
- Approvals are per pack and event type. Approval is not needed for event types the pack owner manages.
- A pack's owner is a single user and receives the revenue. Ownership transfer is not included. Deleting an account that has active purchases must warn the owner that clients will lose their packs.
- All payment apps that support paid event types at booking time are expected to support packs. Any that cannot confirm payment under FR-009 is not offered in the pack form.
- The feature depends on existing payment apps, email delivery, email verification codes, rate limiting, feature switches and the booking lifecycle. No existing data needs to be migrated.
- The project constitution is an unfilled template, so repository engineering rules are the governing constraints for planning.
