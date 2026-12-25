# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs` (no branch was created; the `before_specify` hook is not registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles. Hosts define a pack (number of sessions, price, validity, covered event types), sell it from a public page through a payment app they already use, and clients spend sessions from it when they book, identified by email with no account. Targets beta 2027-02-22 and GA in v6.5 (2027-04-12). Web app and embed only."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A host defines a pack and a client buys it (Priority: P1)

A host opens **Packs**, creates a pack ("10-class pass": 10 sessions, a price and currency, a validity of 30–730 days or no expiry, one of their installed payment apps, and the event types it is **Valid for**) and saves it. The pack gets a public sales page and the host's public profile gains a **Packs** tab. A client opens the sales page, enters name and email, pays through the pack's payment app and receives a **Pack purchased** email with the pack details and a **Manage pack** link. A host can also add a purchase by hand for packs paid in cash or by bank transfer.

**Why this priority**: Nothing else works without something to sell and a way to sell it. On its own this replaces the spreadsheet and the payment link that hosts use today.

**Independent Test**: Create a pack, buy it through a test payment, and confirm that the purchase becomes active with the right session count and expiry, that the buyer receives the email, and that the host sees the holder. Add a manual holder and confirm it is active at once.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app, **When** they save a valid pack, **Then** it has a public sales page at the host's pack URL and appears on the host's profile **Packs** tab.
2. **Given** a published pack, **When** a client submits name and email and completes payment, **Then** a purchase becomes active with the pack's session count, an expiry computed from the validity (or none), and the buyer receives the **Pack purchased** email.
3. **Given** a client who starts checkout but never pays, **When** time passes, **Then** the purchase stays pending, cannot be used to book and does not count as an active pack.
4. **Given** a payment success notification delivered twice, **When** it is processed, **Then** the purchase is activated once and only one confirmation email is sent.
5. **Given** a pack with a limit of N purchases per email, **When** the same email (in any letter case) already holds N non-closed purchases of it, **Then** checkout is refused with a clear message.
6. **Given** a pack with at least one purchase, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered; an archived pack takes no new sales but existing purchases keep working.
7. **Given** a host editing a pack's price after a client started checkout, **When** that client's payment completes, **Then** the purchase is judged against the price and session count shown at checkout, not the edited values.

---

### User Story 2 - A client books with a pack, with no code and no account (Priority: P1)

A client opens a covered event type, picks a slot and fills in the booking form. When they enter their email, a **Your sessions** panel shows the packs available for that email that cover this event type ("10-class pass — 7 of 10 left, valid until 12 May 2027"), with **Use a session from this pack** ticked and a short list of sessions already booked with the pack. The price and payment step disappear and the button reads **Book with pack**. After confirming, the booking is created, one session is used, and the confirmation screen and emails show "Paid with 10-class pass · 6 left".

**Why this priority**: This is the reason the feature exists. Clients must not be asked to pay again.

**Independent Test**: With an active purchase, book a covered paid event type using the buyer's email. Confirm there is no payment step, the booking is confirmed (or pending confirmation if the event type requires it), the pack shows one more session used, and the booking is labelled as paid with the pack.

**Acceptance Scenarios**:

1. **Given** an active purchase covering the event type, **When** the buyer's email is entered in the booking form, **Then** the panel lists the covering packs first (soonest expiry pre-selected), shows sessions left, expiry and upcoming pack sessions, and the payment step is hidden while a pack is selected.
2. **Given** the panel is shown, **When** the client unticks the pack or picks another pack, **Then** the booking proceeds with normal payment or with the chosen pack respectively.
3. **Given** a booking submitted with a pack, **When** the pack is not active, is expired, does not cover the event type, has no session left, or the booker's email is neither the buyer's nor a member's, **Then** the booking is refused with "This pack can't be used for this booking." and no session is used.
4. **Given** a successful pack booking, **When** it is created, **Then** no payment exists for it, it is recorded as paid, the event type's own price, duration and host make no difference, and the event type's confirmation, email-verification, booking-limit, minimum-notice and seat settings still apply.
5. **Given** a pack with one session left and two bookings submitted at nearly the same moment (or from two browser tabs), **When** both are processed, **Then** exactly one succeeds with the pack; the other is refused or falls back to normal payment, and sessions used never exceeds sessions purchased.
6. **Given** any pack booking that was accepted, **When** the booking exists, **Then** a session has been consumed for it. A booking is never left marked as paid with a pack without a matching consumed session, and a failure in secondary bookkeeping (emails, audit entries, running-low notices) never fails or delays the booking.

---

### User Story 3 - Reschedule and cancel without losing or gaining sessions (Priority: P1)

A client (or the host) cancels or reschedules a pack booking exactly as today. Cancelling returns the session to the pack. Rescheduling keeps the booking on the pack with no extra session used. A host's **Request reschedule** returns the session, and the client books again with the pack.

**Why this priority**: Without fair handling of moves and cancellations, clients lose paid sessions or hosts give away free ones. Harbourline will not adopt without it.

**Independent Test**: Book with a pack, then (a) cancel, (b) reschedule, (c) request a reschedule as host. Confirm the balance is correct after each, and that repeating a cancel does not return more than one session.

**Acceptance Scenarios**:

1. **Given** a booking that used a session, **When** the client or host cancels it (before its start time, as today), **Then** the session returns to the pack and the balance goes up by exactly one.
2. **Given** a booking that used a session, **When** it is rescheduled, **Then** the new booking is paid with the same pack, the balance is unchanged after the whole operation (no session is returned and none is consumed), and the new booking is marked as carried over from the original.
3. **Given** a host uses **Request reschedule**, **When** the request is made, **Then** the session returns and the client books again with the pack.
4. **Given** a pack booking that requires confirmation, **When** the host declines it, **Then** the session returns.
5. **Given** a booking is cancelled by any other route (host cancelling several bookings, a recurring series cancelled, an organizer leaving, an admin action, an automated clean-up), **When** its status becomes cancelled, **Then** its session returns exactly once.
6. **Given** a cancelled booking whose session was already returned, **When** a second cancel signal arrives, **Then** nothing further changes.
7. **Given** a pack that has expired or been closed, **When** an existing booking on it is rescheduled or cancelled, **Then** existing bookings are unaffected by expiry and the reschedule keeps working; a returned session on an expired or closed pack does not make the pack usable again.

---

### User Story 4 - A practice coordinator sells one pack for several practitioners (Priority: P2)

A coordinator (Inês at Kinetic) creates "10-class pass, any instructor". In **Valid for** she searches across the instance by host name, username or event type title and adds each instructor's event type. Clients buy once and book with any of those instructors. Each instructor sees the resulting bookings in their own Bookings list labelled "Paid with pack" and can confirm, reschedule or cancel them, but does not see the pack's holder list. The sales page lists covered event types grouped by host, with name and avatar. Editing **Valid for** later applies immediately to existing purchases.

**Why this priority**: This is the headline use case for three of four design partners, but a single-host pack is already valuable without it.

**Independent Test**: As a coordinator, add event types owned by two other hosts to a pack. Buy it, book with each host, and confirm each host sees the booking and the coordinator sees both redemptions in the holder list.

**Acceptance Scenarios**:

1. **Given** the picker, **When** the coordinator searches, **Then** results come from any user on the instance, match on host name, username or event type title, and include only event types that are public (not hidden from the host's profile) and whose host has allowed inclusion in packs.
2. **Given** an event type's host has not allowed it to be included in another user's packs, **When** another user tries to add it to a pack, **Then** it is not selectable or the request is refused. (See Assumptions: host consent.)
3. **Given** a pack that already has purchases, **When** the coordinator adds an event type, **Then** existing holders can use it immediately.
4. **Given** a covered event type is later hidden, deleted, or its host withdraws consent, **When** a client tries to book with the pack on it, **Then** the pack is not offered and not accepted for new bookings; bookings already made are unaffected.
5. **Given** an instructor whose event type is covered, **When** they view their bookings, **Then** pack bookings appear with a "Paid with pack" label and the instructor cannot see the holder list, buyer's other sessions with other instructors, or the manage link.

---

### User Story 5 - A holder checks their balance and shares the pack with family (Priority: P2)

From **Manage pack** (reachable through the private link from the purchase email), the holder sees the pack, sessions left, expiry, members, and every past and upcoming session, each linking to its booking page. They can add up to 5 members (name and email) and remove them. A member can book with the pack by entering their own email, exactly as in Story 2. Members are not emailed when added. Manage pack also offers **Book with this pack**, listing covered event types and pre-selecting the pack.

**Why this priority**: Siblings sharing a block is a design-partner requirement, and a self-service balance view cuts support load. Single-person packs work without it.

**Independent Test**: Add a member, book with the member's email and confirm the pack's balance drops; remove the member and confirm they can no longer book or see the pack.

**Acceptance Scenarios**:

1. **Given** a holder on Manage pack with fewer than 5 members, **When** they add a name and email, **Then** the person can use the pack by booking with that email, and no email is sent to them.
2. **Given** 5 members already, **When** the holder tries to add another, **Then** it is refused with a clear message.
3. **Given** a removed member, **When** they enter their email in the Booker, **Then** the pack is no longer offered and a submission naming it is refused.
4. **Given** two members booking at the same time, **When** the last session is claimed, **Then** only one booking succeeds with the pack (as in Story 2, scenario 5).
5. **Given** the same email written in different letter case, **When** matching buyers, members and booker emails, **Then** they are treated as the same person.
6. **Given** a guest added to a single booking, **When** that booking uses a pack, **Then** the guest receives the booking email without any pack balance, pack manage link, or other pack details beyond the fact the booking is confirmed.

---

### User Story 6 - Recurring and seated bookings (Priority: P2)

For a recurring event type covered by a pack, the Booker limits the number of occurrences to the sessions left, and each occurrence consumes one session. For seated events, each seat booked with a pack consumes one session.

**Why this priority**: Brightpath's weekly lessons depend on recurring; seats are used by studios. Both are common, but single bookings deliver value first.

**Independent Test**: With 3 sessions left, try to book a 5-occurrence series and confirm it is capped at 3 and consumes 3. Book and cancel a single seat and confirm exactly one session is consumed and returned.

**Acceptance Scenarios**:

1. **Given** a covered recurring event type and N sessions left, **When** the client chooses occurrences, **Then** they cannot choose more than N.
2. **Given** a recurring series submitted directly with more occurrences than sessions left (bypassing the Booker), **When** it is processed, **Then** the whole series is refused with the pack and nothing is consumed partially without the client's knowledge.
3. **Given** one occurrence of a series is cancelled, **When** it is processed, **Then** only that occurrence's session returns.
4. **Given** a seated event and a pack booking for one seat, **When** that attendee cancels their seat while others remain, **Then** one session returns for that seat only.

---

### User Story 7 - Hosts see holders and manage purchases (Priority: P2)

**Packs → Holders** lists each purchase of the host's packs: buyer, members, sessions used and left, expiry, status, and every redemption with its booking. The host can close a purchase (no further bookings), adjust sessions with a note, and add a holder manually. Hosts refund through their payment provider themselves and close the purchase here.

**Why this priority**: Required for support and manual refunds; the feature is usable in a limited way without it.

**Independent Test**: Close a purchase and confirm it can no longer be used and existing bookings remain; adjust sessions with a note and confirm balance and audit entry.

**Acceptance Scenarios**:

1. **Given** an active purchase, **When** the owner closes it, **Then** the Booker no longer offers it, new submissions are refused, and its upcoming bookings are unaffected.
2. **Given** a manual adjustment, **When** the owner adds or removes sessions with a note, **Then** the balance changes and the audit entry records who, the note, and the before and after values. The balance cannot drop below the number of sessions already used or exceed a defined maximum.
3. **Given** another host (not the pack's owner), **When** they try to view holders, close or adjust a purchase, **Then** access is denied.

---

### User Story 8 - Clients get timely pack emails (Priority: P3)

Buyers receive **Pack purchased**, **Pack running low** (when 1 session is left) and **Pack expiring** (7 days before expiry, if sessions remain). Booking emails for pack bookings show a "Paid with pack" block in place of the payment block with the pack title and sessions left.

**Why this priority**: These reduce support and increase repeat bookings, but the feature works without them.

**Independent Test**: Drive a purchase to 1 session left and to 7 days before expiry and confirm each email is sent once to the buyer only.

**Acceptance Scenarios**:

1. **Given** a pack reaching 1 session left, **When** that happens, **Then** the buyer receives one running-low email; returning a session and consuming it again does not send a second one for the same purchase unless the count goes back above 1 first and then down again by normal use.
2. **Given** a purchase with sessions left 7 days before expiry, **When** the reminder runs, **Then** the buyer receives one expiring email; none if no sessions are left.
3. **Given** a booking made with a pack by the buyer, **When** the booking email is sent, **Then** it shows the pack title, sessions left after this booking and the buyer's Manage pack link in place of the payment block.
4. **Given** a booking made by a member, or any booking email going to a guest or to the host, **When** it is sent, **Then** it shows the pack title and balance where relevant but never the Manage pack link, because that link allows changing members.

---

### Edge Cases

- **Privacy of email lookup**: Entering any email in the Booker must not let a stranger learn that the email holds a pack, how many sessions it has, who it is booked with or links to its bookings. Responses for emails without packs and with packs are indistinguishable until the person proves control of that email (see FR-014).
- **Guessing**: Manage pack codes and lookup responses must resist guessing and automated harvesting.
- **Event-type withdrawal**: Event types deleted, hidden or withdrawn from a pack while purchases exist: existing bookings stay valid; the pack still works on remaining covered types. If a pack's covered list becomes empty, it keeps existing purchases but is not offered anywhere.
- **Payment app removed**: The host uninstalls the pack's payment app or its credentials fail: new sales are paused with a message; existing purchases are unaffected.
- **Account and data deletion**: Deleting a pack owner's account, an event type, or a booking when paid balances or redemption history exist must not silently erase a client's remaining sessions or the record of what was used; it is blocked or requires explicit closing first.
- **Currencies**: Price is in the smallest unit of the pack's currency; zero or negative prices, sessions outside 1–100 and validity outside 30–730 days are rejected. Hosts may have packs in different currencies.
- **Slug**: Pack slugs are unique per host; duplicating a pack yields a new slug.
- **Late cancellation**: A booking can be cancelled up to its start time as today; whatever late-cancel rules exist for the event type do not stop the session from returning.
- **No-shows**: A booking that was missed or marked as a no-show keeps its session used.
- **Expiry boundary**: A pack is usable until its expiry instant, which is shown to clients in their own timezone.
- **Existing bookings after expiry**: Upcoming bookings made before expiry stay valid (FR-021); only new pack bookings are blocked.
- **Booker email verification**: Event types that require booker email verification still require it for pack bookings.
- **Feature flag off**: Hosts lose access to **Packs** and sales pages; already-sold purchases continue to be honoured for booking, managing, cancelling and reschedule, so paid clients are never stranded.
- **Pending purchases**: Pending-payment purchases never appear in lookups or count against any limit after they are abandoned (see Assumptions).
- **Embed**: Everything in the Booker panel works inside the embed.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions**

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete packs. Deleting is allowed only while the pack has no purchases; otherwise the host can archive it (no new sales; existing purchases keep working).
- **FR-002**: A pack MUST have a title, a slug unique among the host's packs, an optional description, 1–100 sessions, a price greater than zero with a currency, a validity of 30–730 days or none, one of the host's installed payment apps, at least one covered event type, and an optional limit of purchases per email.
- **FR-003**: **Valid for** MUST offer the same event-type picker used elsewhere, extended to search across the whole instance by host name, username or event type title. Only event types that are public (not hidden from the host's profile) and whose host has allowed inclusion in packs (see Assumptions) may appear or be saved.
- **FR-004**: Editing **Valid for** MUST apply to existing purchases immediately. Editing price, session count or validity MUST NOT change purchases that already exist.
- **FR-005**: The sales page MUST list covered event types grouped by host with each host's name and avatar, and show title, description, sessions, price and validity. Archived packs MUST NOT appear on the sales page or on the profile **Packs** tab as soon as they are archived.

**Purchase**

- **FR-006**: The sales page MUST collect name and email and start a checkout with the pack's payment app using the host's existing app connection, creating a pending purchase.
- **FR-007**: When the payment app reports success, the pending purchase MUST become active exactly once, with the expiry set from the validity and a **Pack purchased** email sent to the buyer. Repeated or out-of-order notifications MUST NOT activate twice, send twice or change an already active purchase. The amount and currency paid MUST match what the buyer was shown at checkout; a mismatch MUST NOT activate the purchase.
- **FR-008**: Hosts MUST be able to add a purchase manually (**Packs → Holders → Add holder**); it is active immediately.
- **FR-009**: Each purchase MUST have a private manage link. **Manage pack** MUST show the pack, sessions left, expiry, members, and every past and upcoming session linking to its booking page, plus **Book with this pack** listing the covered event types with the pack pre-selected.

**Booking with a pack**

- **FR-010**: When a booker's email is entered, the Booker MUST look up active, unexpired purchases for that email (as buyer or member, matched case-insensitively) across the instance, covering packs first, returning for each: pack title, host name, sessions total and used, expiry, and the upcoming sessions booked with it (time, event type, host, link). The lookup MUST be rate limited and MUST apply the privacy rules of FR-014.
- **FR-011**: If at least one returned pack covers the event type, the Booker MUST pre-select the one expiring first (a no-expiry pack ranks last) and show **Your sessions**; the client can untick it or choose another pack.
- **FR-012**: A booking submitted with a pack MUST be accepted only if the purchase is active, unexpired, covers the event type, has a session left, and the booking email is the buyer's or a member's. Otherwise it MUST be refused with "This pack can't be used for this booking."
- **FR-013**: A pack booking MUST skip the event type's payment entirely: no payment is created and the booking is recorded as paid. Requires-confirmation and all other event-type rules still apply.
- **FR-014**: Pack details beyond the fact that a pack exists, and any booking links, MUST only be shown to someone who has proven control of the email entered, and a pack MUST only be spent by a booker who has proven control of that email. Proof can be a one-time confirmation sent to the email and remembered on that device for a limited time. Booking with a pack MUST stay as light as booking a free event for returning clients on a verified device.
- **FR-015**: Sessions used MUST never exceed sessions purchased, including when bookings are made at the same time, from several devices, or as a series. Accepting a pack booking and consuming its session MUST be consistent: no pack booking without a consumed session, and no consumed session without its booking.
- **FR-016**: Recurring bookings: each occurrence is a separate booking and uses its own session. The Booker caps occurrences at sessions left, and a series that exceeds the sessions left is refused as a whole.
- **FR-017**: Seated events: each seat booked with a pack uses one session, tracked per seat.
- **FR-018**: The pack's price is the only charge. Covered event types are booked at no further cost regardless of their own price, duration or host.
- **FR-019**: Secondary work after booking (emails, audit entries, low-balance notices, analytics) MUST NOT fail or delay a booking that has been created.

**Reschedule and cancel**

- **FR-020**: When a booking that used a session is cancelled by the client or the host, or is declined, the session MUST return to the pack exactly once, by whatever route the booking became cancelled or declined.
- **FR-021**: Rescheduling a booking that used a session MUST keep the new booking on the same pack without consuming another session. The overall effect on the balance MUST be zero, and the new booking MUST be marked as carried over.
- **FR-022**: **Request reschedule** by a host MUST return the session as a cancellation does.
- **FR-023**: Pack expiry MUST NOT affect bookings already made with the pack, including rescheduling them.

**Holders and members**

- **FR-024**: A holder MUST be able to add up to 5 members (name and email) and remove them from **Manage pack**. Members are not emailed. Members MUST NOT be able to add or remove members, and MUST NOT receive the manage link.
- **FR-025**: **Packs → Holders** MUST list each purchase of the host's packs with buyer, members, sessions used and left, expiry, status and every redemption with its booking. Hosts MUST be able to close a purchase and adjust sessions with a note. Only the pack's owner may do this.

**Emails**

- **FR-026**: The buyer MUST receive **Pack purchased** with pack, sessions, expiry and manage link.
- **FR-027**: Booking emails for pack bookings MUST show a "Paid with pack" block in place of the payment block, with the pack title and sessions left after this booking. The manage link appears only in the buyer's own booking emails. Guests and hosts never receive it, and the pack is not described in calendar invite text.
- **FR-028**: The buyer MUST receive **Pack running low** when 1 session is left and **Pack expiring** 7 days before expiry if sessions remain, each at most once per condition.

**Access, rollout and records**

- **FR-029**: Everything MUST sit behind a feature flag that instance admins control, off by default in beta and on by default at GA. With the flag on, every user with an installed payment app sees **Packs**. Turning it off hides host tools and sales but keeps existing purchases working.
- **FR-030**: Each purchase, redemption, return, carry-over, manual adjustment and closure MUST write an audit entry (actor, purchase, booking where relevant, balance before and after). Booking-created notifications for pack bookings MUST identify the pack purchase but never include the manage link. No new webhook triggers are introduced.
- **FR-031**: Product metrics MUST be derivable: packs created, purchases per pack, share of covered-event bookings made with a pack, time from purchase to first booking, sessions expired unused.
- **FR-032**: Emails are stored and matched without regard to letter case. All pack text is translatable.
- **FR-033**: Pack support applies to the web app and embed only; the public API and platform components are out of scope.

### Key Entities

- **Pack**: A host-owned product: title, slug, description, session count, price, currency, validity, payment app, optional per-email purchase limit, archived state and covered event types.
- **Covered event type**: A link between a pack and a public event type that may belong to any host who has allowed inclusion.
- **Purchase**: One client's purchase of a pack: buyer name and email, private manage link, status (pending payment, active, closed), sessions total (fixed at purchase), sessions used, expiry, and a payment reference.
- **Member**: A person added by the buyer by name and email who can book with the purchase.
- **Redemption**: The record that one booking (or one seat) consumed one session of a purchase: used or returned, and whether carried over by a reschedule.
- **Audit entry**: Who did what to a purchase, with before and after balances.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new host can define, price and publish a pack in under 5 minutes in at least 90% of observed attempts.
- **SC-002**: A returning client with a pack completes a pack booking with no more steps than a free booking: no payment step, no code to type, no account.
- **SC-003**: In all concurrency, recurring and seated test runs, sessions used is never greater than sessions purchased (zero overspend).
- **SC-004**: After any sequence of book, cancel, decline, request-reschedule and reschedule actions, the pack balance equals sessions purchased minus bookings currently holding a session, in 100% of test cases, across every route that can cancel a booking.
- **SC-005**: An email that has not proven control of an address learns nothing about that address's packs or bookings: responses for emails with and without packs are indistinguishable.
- **SC-006**: No email other than the buyer's own booking and purchase emails contains a manage link.
- **SC-007**: Payment success notifications repeated any number of times result in exactly one activation and one confirmation email.
- **SC-008**: Within 3 months of GA, support tickets tagged payments/discounts about "already paid, how do I book without paying again" fall by at least 50% relative to Q3 2026 (57 tickets).
- **SC-009**: All four design partners complete a full buy, book, reschedule, cancel cycle during beta without manual balance corrections by the host.
- **SC-010**: The Booker's pack lookup appears within 1 second of a valid email being entered in at least 95% of cases.

## Assumptions

- **Host consent for shared event types** (decision on a gap in the PRD): The PRD lets any host add any public event type on the instance, which would let one host give away another host's paid sessions at the cost of their own pack price. In this specification a host controls whether their event types may be included in other hosts' packs (default: allowed only for their own packs; they can allow named coordinators or their whole practice). Coordinators can only select event types that are allowed. Settlement of revenue between coordinator and instructors is outside the product, as today's payments go to the pack owner's account.
- **Proof of email control** (decision on a PRD tension between G2 and G3): Because emails are not verified in the Booker, anyone knowing an address could see or spend its sessions. This spec requires a one-time confirmation sent to that address, remembered on the device, before pack details are shown or a session spent (FR-014). The client only sees this on a new device or after the remembered period; the PRD's "no code at booking" goal holds for repeat use.
- **Manage link scope**: The manage link goes only to the buyer. Members book by email and do not get a link, which matches the PRD's rule that only holders add or remove members.
- **Atomic session use**: The PRD records usage after booking creation. This spec instead requires the session to be claimed together with the booking (FR-015), since after-the-fact recording would allow overspend and free bookings. How is a planning matter.
- **Reschedule is not a return**: Because a reschedule cancels the old booking and creates a new one, only the carry-over applies; the old booking's cancellation must not also return the session.
- **Validity is judged when booking**: A pack must be unexpired at the moment a booking is made (as in the PRD). The slot itself may fall after expiry, limited by the event type's booking window.
- **Decisions on the PRD's open questions**: (1) No coupon field in v1. (2) The pack is shown only in Cal.diy and its emails, never in calendar invite descriptions. (3) Archived packs disappear from the profile immediately. (4) Per-member session caps are deferred to v2.
- **Pending purchases**: An abandoned pending purchase is not usable, and does not count toward the per-email limit after 24 hours.
- **No-show and late cancellations** do not change session handling: no-shows keep their session used, cancellations always return it.
- **Adjustments**: Manual adjustment changes the purchase's session total and cannot go below sessions already used; a sensible maximum is the pack session limit of 100.
- **Payment apps**: Only payment apps that can take a one-off payment outside a booking can be chosen; others are hidden in the pack form.
- **Dependencies**: Reuses existing payment apps, the booking flow (including recurring, seated, confirmation, reschedule and cancel paths), the email system and the admin feature-flag settings.
- **Out of scope**: Subscriptions, partial refunds through the provider, gift cards or cash balances, public API and platform components, new webhook triggers and per-member caps.
