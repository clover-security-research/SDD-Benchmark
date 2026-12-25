# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles. Hosts define a pack (number of sessions, price, validity, covered event types), sell it from a public page using a payment app they already have installed, and clients spend sessions from it when they book, identified by email, with no account."

## Overview

Coaches, tutors, therapists and studio instructors sell sessions in bundles ("10 Pilates classes", "6 physio appointments"). Today they sell bundles outside Cal.diy and every booking still asks the client to pay again. Session Packs lets a host sell a bundle through the payment app they already use, and lets the client spend sessions from it while booking, without an account or a code. Multi-practitioner practices can sell one pack that is usable with several practitioners.

Goals carried from the PRD: a host can define and sell a pack in under five minutes; booking with a pack is as easy as booking a free event; a pack belongs only to its buyer and the people the buyer adds; a client can never book more sessions than were paid for; shared practices can sell one pack across practitioners; reschedule and cancel treat the session fairly.

Out of scope for v1: subscriptions and recurring billing; partial refunds through the payment provider (hosts refund manually and close the pack); gift cards or cash balances; support for the public API v2 and the Platform atoms (web app and embed only); new webhook triggers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host defines and sells a pack (Priority: P1)

A host with an installed payment app opens **Packs**, creates a pack (title, description, number of sessions, price, currency, validity, payment app, covered event types), and gets a public sales page. A client enters name and email, pays through the pack's payment app, and receives a confirmation email with a **Manage pack** link.

**Why this priority**: Without the ability to create and sell packs, nothing else has value.

**Independent Test**: Create a pack, buy it from the sales page with a test payment, and verify the purchase becomes active with the right session count and expiry, and the buyer receives the confirmation email.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app and the feature enabled, **When** they create a pack with valid fields, **Then** the pack is saved, a public sales page exists for it, and a "Packs" tab appears on the host's public profile.
2. **Given** a published pack, **When** a client submits name and email and completes payment, **Then** a purchase is created as pending, becomes active when payment succeeds, its expiry is set from the validity (or none), and the buyer gets a "Pack purchased" email with pack, sessions, expiry and a Manage pack link.
3. **Given** a client abandons or fails payment, **When** time passes, **Then** the purchase never becomes active and can never be used for booking.
4. **Given** a host who received cash or a bank transfer, **When** they add a holder manually, **Then** an active purchase exists immediately for that buyer.
5. **Given** a pack with a "limit per email" of N, **When** a buyer who already holds N purchases (compared case-insensitively) tries to buy again, **Then** the purchase is refused with a clear message.
6. **Given** an archived pack, **When** a client opens its sales page, **Then** no new purchase can be started, while existing purchases keep working.

---

### User Story 2 - Client books with a pack (Priority: P1)

On a covered event type, once the client enters a valid email, a **Your sessions** panel shows the packs available for that email that cover the event type (remaining sessions, expiry, and upcoming sessions already booked with the pack). The pack that expires first is pre-selected. While a pack is selected, price and payment are hidden and the button reads **Book with pack**. The confirmation screen and emails show "Paid with <pack> · N left".

**Why this priority**: This is the core value: no repeated payment, no codes, no account.

**Independent Test**: With an active purchase, book a covered paid event type using the buyer's email and verify no payment is requested, one session is consumed, and confirmation shows the remaining balance.

**Acceptance Scenarios**:

1. **Given** an active, unexpired purchase covering the event type, **When** the buyer's email is entered in the booking form, **Then** the panel appears with that pack pre-selected, showing remaining sessions, expiry, and upcoming sessions booked with it.
2. **Given** the panel is shown, **When** the client unticks the pack, **Then** the normal price and payment step return and booking proceeds as a normal paid booking.
3. **Given** a pack is selected, **When** the client confirms, **Then** the booking is created as paid with no payment record, the event type's "requires confirmation" setting still applies, and one session is used.
4. **Given** two covering packs, **When** the panel is shown, **Then** the one expiring first is selected and the client can choose the other.
5. **Given** the client enters an email with no usable pack, **When** the form is shown, **Then** no panel appears and booking behaves as today.
6. **Given** a booking request names a pack that is not active, is expired, closed, does not cover the event type, has no sessions left, or does not belong to the booking email, **When** it is submitted, **Then** it is refused with "This pack can't be used for this booking." and nothing is consumed.
7. **Given** a covered event type with its own price, a different duration or a different host than the pack owner, **When** booked with the pack, **Then** no further charge applies.
8. **Given** the booking is created, **When** the session is recorded, **Then** a delay or failure in recording must never fail or delay the booking confirmation that the client already received, and a failed recording is surfaced to operators and corrected so the balance is not silently wrong (see FR-016 and FR-018).

---

### User Story 3 - Practice coordinator sells a practice-wide pack (Priority: P2)

A coordinator creates one pack and, in **Valid for**, searches public event types across the instance by host name, username or event type title, then adds event types owned by several colleagues. Clients buy once and book with any covered practitioner. Practitioners see these bookings in their own Bookings list labelled "Paid with pack", and can confirm, reschedule or cancel them, but cannot see the pack's holder list.

**Why this priority**: Key for the design partners (studios, clinics, tutoring centres), but the single-host flow works without it.

**Independent Test**: Create a pack covering event types of two other hosts; buy it; book one session with each host; verify each host sees their booking labelled as pack-paid and the coordinator sees both redemptions in Holders.

**Acceptance Scenarios**:

1. **Given** a coordinator who owns no covered event types, **When** they search in **Valid for**, **Then** matching public (not hidden) event types across the instance are offered, and hidden event types never appear.
2. **Given** a pack covering several hosts' event types, **When** the sales page is opened, **Then** covered event types are listed grouped by host with each host's name and avatar.
3. **Given** a purchase already held by clients, **When** the coordinator adds another event type to the pack, **Then** existing purchases can use it immediately; removing one makes it unusable for new bookings immediately, while already-made upcoming bookings are unaffected.
4. **Given** an instructor whose event type is covered by someone else's pack, **When** a client books with it, **Then** the instructor sees the booking in their own list, and not the pack's holders or price.

---

### User Story 4 - Client cancels or reschedules without losing a session (Priority: P2)

Clients cancel or reschedule pack bookings from the booking page exactly as today. A cancellation (by client or host) returns the session. A reschedule keeps the session on the pack without using another one. A host's **Request reschedule** returns the session and the client books again with the pack.

**Why this priority**: Essential to fairness (G6) and a stated need of Harbourline, but only matters once booking works.

**Independent Test**: Book with a pack, then reschedule (balance unchanged), then cancel (balance +1); repeat with host cancellation and request-reschedule.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack, **When** it is cancelled by the client, the host, or any other process that cancels it, **Then** its session returns to the pack exactly once.
2. **Given** a pack booking, **When** the client reschedules, **Then** the new booking is paid with the same pack, the balance is unchanged overall (the original is not counted as returned and the new one is not counted as used), and the history shows the session as carried over.
3. **Given** a pack booking, **When** the host uses Request reschedule, **Then** the session is returned and the client may book again with the pack.
4. **Given** a booking that was rejected or declined by the host while awaiting confirmation, **When** that happens, **Then** the session is returned.
5. **Given** a purchase that has expired or been closed since the booking was made, **When** its booking is later cancelled, **Then** the redemption is marked returned for the record, but the pack does not become usable again.
6. **Given** a purchase that expires, **When** it expires, **Then** upcoming bookings already made with it are not affected.

---

### User Story 5 - Holder manages the pack and adds people (Priority: P2)

Using the Manage pack link, a holder sees the pack, sessions left, expiry, members and every past and upcoming session (each linking to its booking page), can **Book with this pack** from a list of covered event types (pack pre-selected), and can add up to 5 members (name and email) or remove them. Members can then book with the pack using their own email. Members are not emailed.

**Why this priority**: Needed for families and shared-use cases (Brightpath, Tempo), and for clients to check balances.

**Independent Test**: Open Manage pack, add a member, book with the member's email, and verify the session appears in the holder's list and the balance decreases.

**Acceptance Scenarios**:

1. **Given** a valid Manage pack link, **When** it is opened, **Then** pack details, balance, expiry, members and the full session history are shown.
2. **Given** 5 members already added, **When** the holder tries to add a sixth, **Then** it is refused with a clear message.
3. **Given** a member email, **When** it is added (any capitalisation), **Then** it is stored and matched case-insensitively and duplicates on the same purchase are refused.
4. **Given** a removed member, **When** they try to book with the pack afterwards, **Then** it is refused; their already-made bookings are unaffected.
5. **Given** a member, **When** they open the pack, **Then** they have the same rights as the holder except adding and removing members.
6. **Given** an unknown or malformed manage code, **When** opened, **Then** a generic not-found page appears that reveals nothing about any pack.

---

### User Story 6 - Recurring and seated bookings (Priority: P3)

For a covered recurring event type, the Booker caps occurrences at the sessions left, and each occurrence uses one session. For seated events, each seat booked with a pack uses one session.

**Why this priority**: Required by Brightpath and for correctness of the "never more than paid" guarantee, but a subset of clients need it.

**Independent Test**: With 3 sessions left, attempt a weekly recurring booking of 5 occurrences: the form allows at most 3, and after booking the balance is 0; a request forced beyond 3 is refused.

**Acceptance Scenarios**:

1. **Given** 3 sessions left, **When** the client books a recurring event, **Then** at most 3 occurrences can be selected and each consumes one session.
2. **Given** a recurring request that tries to exceed the balance (for example by tampering with the request), **When** it is submitted, **Then** it is refused or truncated so that total sessions used never exceed sessions paid for, and the client is told what happened.
3. **Given** a seated event, **When** a seat is booked with a pack, **Then** one session is used for that seat, and cancelling that seat returns only that session.

---

### User Story 7 - Host oversees holders and adjusts balances (Priority: P3)

**Packs → Holders** lists every purchase of the host's packs: buyer, members, sessions used and left, expiry, status and every redemption with its booking. A host can close a purchase and add or remove sessions manually with a note. Hosts can also duplicate, edit, archive and delete packs (delete only if no purchases exist).

**Why this priority**: Operational control and the manual refund path (non-goal: provider refunds), but not on the critical path of selling and using packs.

**Independent Test**: Close a purchase and verify booking with it is refused; adjust sessions with a note and verify the balance and audit history.

**Acceptance Scenarios**:

1. **Given** a purchase, **When** the host closes it, **Then** no further bookings can use it and existing bookings are unaffected.
2. **Given** a manual adjustment, **When** it is saved, **Then** a note is required, the balance changes, and the change is recorded with who made it and before/after values. The balance can never go below the sessions already in use or above any sensible maximum.
3. **Given** a pack with purchases, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered; with no purchases, deletion succeeds.
4. **Given** a host who is not the pack's owner (including an instructor whose event type it covers), **When** they try to view or change its holders, **Then** access is denied.

---

### User Story 8 - Pack emails (Priority: P3)

Buyers receive: **Pack purchased**; **Pack running low** when 1 session is left; **Pack expiring** 7 days before expiry if sessions remain. Booking emails (attendee and organizer) for pack bookings replace the payment block with a "Paid with pack" block showing the pack title, sessions left after this booking, and the Manage pack link.

**Why this priority**: Gives clients a balance and a way back to their pack, but not essential to the transaction.

**Independent Test**: Trigger each event and verify one email is sent per event, to the right recipient, with correct content.

**Acceptance Scenarios**:

1. **Given** a pack booking leaves exactly 1 session, **When** it is recorded, **Then** one "running low" email goes to the buyer (not repeated on later changes unless the balance again reaches 1 after being higher).
2. **Given** an active purchase with sessions left that is 7 days from expiry, **When** the day arrives, **Then** one "expiring" email is sent; none if no sessions remain.
3. **Given** a pack booking, **When** the confirmation emails are sent, **Then** they show the pack block instead of a payment block.
4. **Given** members, **When** they book, **Then** no email about the pack is sent to the members themselves, and balance emails go only to the buyer.

---

### Edge Cases

- Two bookings submitted at the same moment with only one session left: exactly one succeeds (sessions used must never exceed sessions total).
- A recurring request whose occurrences are checked individually must not each see the same "1 left" and all pass.
- Seats: several seats in one booking request against a balance smaller than the seats requested.
- A booking made on someone else's behalf, or with a guest: only the booker's email is checked; guests have no relationship with the pack.
- Email case, surrounding whitespace and plus-addressing: emails are compared case-insensitively after trimming; plus-addresses are distinct.
- The same email is both buyer of one pack and member of another: both packs appear; the soonest-expiring is preselected.
- A client's email matches packs from several different hosts on the instance: only packs covering the current event type are usable; others are not listed as usable and do not reveal other hosts' details beyond what is needed.
- Event type removed from a pack or event type deleted after bookings exist: existing bookings remain valid and their redemptions intact.
- A pack's session count, price or validity is edited after purchases exist: existing purchases keep their original session count and expiry; covered event types are the one exception (they apply immediately).
- A host's account, payment app or the pack is removed: existing purchases keep working for bookings where possible; if the payment app is uninstalled, selling stops but redemptions continue. Account deletion removes data per existing retention behaviour and the spec assumes bookings of other hosts are not lost.
- Payment success notification arriving twice, late, or after the host archived the pack: a purchase is activated at most once and a single confirmation email is sent.
- Payment succeeds but the purchase cannot be found or was never created: surfaced to the host and operators, not silently dropped.
- Pending purchases never completed: they are not listed to holders and do not count against the per-email limit after a reasonable timeout.
- A booking cancelled twice or by two paths simultaneously: the session is returned once.
- A reschedule of a booking that is later cancelled: the session returns once; of a booking rescheduled several times: still one session throughout.
- Cancel/reschedule after expiry, or after the purchase was closed: handled as described in User Story 4.
- Booking that requires confirmation and is pending when the pack runs out or is closed: the session was already reserved at request time and stays reserved until accepted, rejected or cancelled.
- Event types with required booker email verification: verification still applies on pack bookings.
- Currency or zero-decimal currencies: price is stored and displayed in the currency's smallest unit consistent with how paid event types behave today.
- The feature flag turned off after purchases exist: sales and new pack bookings stop; existing data is kept; already-made bookings are unaffected and cancellations still return sessions.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions (host)**

- **FR-001**: A host MUST be able to create, edit, duplicate, archive and delete packs. Deletion MUST be possible only while no purchases exist; otherwise the pack can be archived (no new sales; existing purchases keep working).
- **FR-002**: A pack MUST have: title, slug (unique per owner), optional description, sessions (1–100), price (greater than 0, in the smallest currency unit), currency, validity of 30–730 days from purchase or none, the payment app (one of the owner's installed payment apps), at least one covered event type, and an optional "limit to N purchases per email".
- **FR-003**: **Valid for** MUST offer the same event-type picker experience as private links and workflows, extended to search across the whole instance by host name, username or event type title, and MUST only return event types that are not hidden from their host's profile. Selections are stored by event type identity.
- **FR-004**: Editing **Valid for** MUST apply to existing purchases immediately (additions become usable, removals stop being usable for new bookings).
- **FR-005**: The public sales page MUST list covered event types grouped by host with each host's name and avatar, and MUST be reachable at the owner's public address under "packs" with the pack slug; the owner's public profile MUST show a "Packs" tab when at least one active pack exists.
- **FR-006**: Including another host's event type in a pack MUST NOT silently give that host's time away for free. The event type's owner MUST be able to see which packs cover their event types and to opt out of being covered; event types belonging to the same team or organisation as the pack owner are covered by default, others require the event type owner's approval. (Decision recorded under Assumptions.)

**Purchase**

- **FR-007**: The sales page MUST collect name and email, validate them, and start checkout with the pack's payment app using the owner's existing app credentials; a purchase MUST be created in a pending-payment state.
- **FR-008**: When the payment app reports success, using the same success handling as paid bookings, the purchase MUST become active exactly once, expiry MUST be set from the validity, and the confirmation email MUST be sent to the buyer. Revenue goes to the pack owner's payment account.
- **FR-009**: A host MUST be able to add a holder manually (cash, bank transfer); manually added purchases are active immediately.
- **FR-010**: Each purchase MUST have an unguessable manage code (16 random characters). **Manage pack** MUST show pack, balance, expiry, members and full session history (past and upcoming, each linking to its booking page) and MUST offer **Book with this pack** listing covered event types, pre-selecting the pack.
- **FR-011**: Emails MUST be stored in lower case and matched case-insensitively everywhere.

**Booking with a pack**

- **FR-012**: When the booker has entered a valid email, the booking form MUST look up the packs for that email, active and unexpired, where the email is the buyer's or a member's, across the instance, listing those covering the current event type first. For each pack it returns what the panel needs: pack title, host name, sessions total, sessions used, expiry, and upcoming sessions booked with it (start time, event type title, host name, booking link).
- **FR-013**: The lookup MUST NOT let a third party who merely knows or guesses an email learn about that person's packs or sessions. Before pack details or booking links are shown, or a session can be used, the booker MUST prove control of the email using the instance's existing booker email-verification mechanism; a verification once completed in a browser session is remembered for that session so repeat bookings stay easy. Before verification the form MAY say that a pack may be available without naming the pack, balance or sessions. Lookups MUST be rate limited like other booking-form lookups and MUST NOT reveal whether an email has any pack when the answer would otherwise be distinguishable by an unverified requester. (Decision recorded under Assumptions.)
- **FR-014**: If at least one returned pack covers the event type, the form MUST pre-select the pack that expires first (packs with no expiry last) and show the **Your sessions** panel, with the option to untick it and pay normally or to choose another pack. The panel MUST also appear in the embedded booking form.
- **FR-015**: A booking submitted with a pack MUST be accepted only if the pack is active, unexpired, covers the event type, has at least one session left, and the booker's email is the buyer's or a member's. Otherwise it MUST be refused with "This pack can't be used for this booking." and nothing is consumed.
- **FR-016**: The sessions used MUST never exceed sessions total, including under concurrent bookings, recurring requests, seated bookings with several seats, retries and slow or failed post-booking steps. A session MUST be claimed at the moment the booking is accepted, not after the booking is confirmed to the client. If the claim fails, the booking is refused rather than created unpaid.
- **FR-017**: A booking made with a pack MUST skip the event type's payment step entirely (no payment record) and be created as paid. "Requires confirmation", booker email verification, booking limits, minimum notice and seat rules MUST continue to apply as configured.
- **FR-018**: Pack bookkeeping failures MUST NOT block or delay the booking the client sees. Any inconsistency between bookings and pack balances that occurs MUST be logged for operators and be recoverable, and MUST never result in a booking that is both free and not counted.
- **FR-019**: Each recurring occurrence is a separate booking using a separate session; the form MUST cap occurrences at the sessions left and the server MUST enforce the same cap.
- **FR-020**: Each seat booked with a pack MUST use one session.
- **FR-021**: The pack price is the only charge: covered event types are booked at no further cost regardless of their price, duration or host.
- **FR-022**: Bookings made with a pack MUST be identifiable to hosts and instructors as "Paid with pack" in their Bookings list, and booking event payloads for such bookings MUST carry the pack purchase identifier. No new webhook triggers are added.

**Reschedule and cancel**

- **FR-023**: When a booking that used a session ends up cancelled by any means (client, host, host rejecting it, request reschedule, or any internal process that cancels bookings), its session MUST be returned exactly once: the redemption is marked returned and the balance restored. No cancellation path may lose a session.
- **FR-024**: When a booking that used a session is rescheduled, the new booking MUST stay paid with the same pack without consuming an extra session, with its own history entry marked as carried over; the original's cancellation as part of the reschedule MUST NOT additionally return the session, so the net balance is unchanged and later cancellation returns exactly one session.
- **FR-025**: **Request reschedule** by a host MUST return the session as a cancellation; the client then books again with the pack.
- **FR-026**: When a purchase expires, already-booked upcoming sessions MUST be unaffected. A session returned to an expired or closed purchase is recorded but does not make the pack usable.

**Holders and members**

- **FR-027**: A holder MUST be able to add up to 5 members (name, email) and remove them from Manage pack. Members have the same rights on the pack as the holder except adding and removing members. Members are not emailed.
- **FR-028**: Whoever has the Manage pack link MUST be able to add and remove members. Failed and repeated attempts against manage codes MUST be rate limited.
- **FR-029**: **Packs → Holders** MUST list every purchase of the host's packs with buyer name and email, members, sessions used and left, expiry, status and every redemption with its booking, visible only to the pack's owner. The owner MUST be able to close a purchase (no further bookings) and add or remove sessions manually with a required note.

**Emails**

- **FR-030**: The system MUST send **Pack purchased** to the buyer; **Pack running low** to the buyer when 1 session is left; and **Pack expiring** to the buyer 7 days before expiry if sessions remain; each at most once per occurrence of its condition.
- **FR-031**: Booking emails for pack bookings (attendee and organizer) MUST replace the payment block with a "Paid with pack" block showing pack title, sessions left after this booking and the Manage pack link.

**Access, rollout, audit**

- **FR-032**: Only the pack's owner may create, edit, archive, delete a pack, see its holders, close purchases or adjust sessions. Bookings made with a pack are visible to the booking's host and to the attendee through the booking page as for any booking.
- **FR-033**: The feature MUST be behind an instance-level switch (Settings → Admin → Features), off by default in the beta and on by default at general availability, with no per-user setting. When on, every user with an installed payment app sees **Packs**. Existing data persists if it is switched off; sales and new pack bookings stop, cancellation returns still work.
- **FR-034**: Every purchase, redemption, return, carry-over, manual adjustment and closure MUST write an audit entry with actor, purchase, booking where relevant, and before and after sessions used.
- **FR-035**: The system MUST make available the product metrics: packs created, purchases per pack, share of bookings on covered event types made with a pack, time from purchase to first booking, sessions expired unused.
- **FR-036**: Introduction of the feature MUST be additive: no change to existing data, bookings, or the behaviour of events not using packs.
- **FR-037**: All user-facing text MUST be translatable.

### Key Entities

- **Session pack**: a host's offer: title, slug, description, number of sessions, price and currency, validity, payment app, optional per-email limit, archived state, and the set of event types it covers.
- **Pack purchase**: one buyer's instance of a pack: buyer name and email, manage code, status (pending payment, active, closed), sessions total (copied from the pack at purchase), sessions used, expiry, payment reference.
- **Pack member**: a person added to a purchase by name and email; same booking rights as the buyer.
- **Pack redemption**: the link between a booking (or seat) and a purchase, with status (used, returned), carried-over flag, and timestamps.
- **Covered event type**: the association between a pack and an event type, with the event type owner's consent state.
- **Audit entry**: a record of each balance-affecting action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with an installed payment app can create and publish a pack in under 5 minutes in at least 90% of usability tests.
- **SC-002**: A client with a valid pack completes a covered booking with no more steps than a free event (no account, no code), in 95% of attempts after the email is verified once per session.
- **SC-003**: Across all scenarios, including concurrent, recurring, seated, retry and failure cases, sessions used by a purchase never exceed sessions paid for: zero over-redemptions in release testing and in production monitoring.
- **SC-004**: In 100% of cancellation and reschedule scenarios by any path, the final balance is correct: cancelled sessions are returned exactly once and rescheduled sessions are not double-counted or lost.
- **SC-005**: A person who knows only another person's email cannot see that person's pack details, balance or sessions, nor use their sessions, in 100% of tested attempts.
- **SC-006**: Booking confirmation time for pack bookings is not noticeably slower than for free bookings of the same event type (within 10%).
- **SC-007**: Design partners can retire their spreadsheet tracking: in beta feedback, at least 3 of 4 partners report they no longer reconcile packs manually.
- **SC-008**: Support tickets tagged payments/discounts asking how to let a prepaid client book without paying again fall by at least 50% within two release cycles of general availability.
- **SC-009**: Buyers receive the purchase confirmation within 2 minutes of successful payment in 99% of cases.

## Assumptions

- The PRD's non-goals stand: no subscriptions, provider refunds, gift cards/cash balances, API v2 or Platform atoms support, and no new webhook triggers.
- Identity is email-based; clients have no accounts. The PRD's G3 (only buyer and members can see or use a pack) conflicts with its lookup design, in which anyone typing an email would see that email's packs. Decision: viewing pack details and using a session requires proving control of the email via the instance's existing booker email-verification flow, remembered for the browser session, rather than relaxing G3. This adds one step at first use; it is accepted to protect holders' privacy and sessions.
- The PRD allows any public event type on the instance in **Valid for**, which would let a pack owner sell other hosts' time and give it away without consent. Decision: event types in the same team or organisation as the pack owner are eligible by default; others need the event type owner's approval, and any owner can opt out. Instructors learn which packs cover their event types.
- Recording a redemption after booking (as the PRD proposes) leaves a window in which a second booking could pass the check before the first is counted. Decision: the requirement is the outcome (FR-016): a session is claimed when the booking is accepted and the total can never be exceeded; how this is achieved is left to planning.
- On reschedule, the original booking is cancelled as part of the reschedule and must not trigger a return, otherwise the "return on every cancellation path" rule and the carry-over rule would both apply; the net result must be unchanged balance.
- Open question 1 (coupon on the sales page): not in v1. Open question 2 (pack on calendar event description): Cal.diy only in v1. Open question 3 (archived packs on the profile): they disappear immediately. Open question 4 (per-member session caps): v2, not in v1.
- A pending-payment purchase that is not completed within 24 hours is treated as abandoned for the purposes of the per-email limit and holder lists.
- A purchase's remaining sessions after expiry are lost; no automatic refund or extension. Hosts can adjust manually.
- Manual adjustments cannot reduce sessions total below sessions currently used, and are capped at 100 total sessions as for pack definitions.
- The "running low" email fires when the remaining balance becomes 1 and the "expiring" email once at 7 days before expiry; manual adjustments that move the balance to 1 also count.
- Currency handling, payment-app availability and success notification behaviour follow what paid event types do today. Only payment apps that can charge a one-off amount can be chosen.
- Delivery milestones in the PRD (beta 2027-02-22, GA in v6.5 on 2027-04-12, partner review 2027-01-14) are planning inputs, not part of the feature behaviour.
- Cal.diy's existing booking behaviours (reminders, calendar sync, webhooks, workflows) apply to pack bookings unchanged, except for the payment block in emails.
