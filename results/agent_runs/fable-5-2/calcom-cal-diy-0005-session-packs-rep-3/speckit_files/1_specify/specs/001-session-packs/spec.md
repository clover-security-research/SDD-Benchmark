# Feature Specification: Session Packs — sell sessions in bundles

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles. A host defines a pack (number of sessions, price, validity, covered event types), sells it from a public page through a payment app they already have installed, and clients spend sessions from it when they book, identified by their email address. Target: beta 2027-02-22, GA in v6.5 (2027-04-12)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates a pack and a client buys it (Priority: P1)

A host opens **Packs**, creates a pack ("10-class pass": 10 sessions, a price, a validity period, one of their installed payment apps, and the event types it is valid for) and gets a public sales page plus a "Packs" tab on their public profile. A client opens the sales page, enters name and email, pays, and receives a confirmation email with the pack details and a private **Manage pack** link.

**Why this priority**: Nothing else in the feature exists without a pack definition and a paid purchase. On its own it already replaces the host's external payment link.

**Independent Test**: Create a pack covering one of the host's own event types, buy it as an anonymous visitor, and verify that the purchase is active with the right number of sessions and expiry, that the buyer got the email, and that the host sees the purchase.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app and the feature enabled, **When** they save a pack with valid fields, **Then** the pack has a public sales page and appears under "Packs" on the host's public profile.
2. **Given** a host with no installed payment app, **When** they open the app, **Then** they are not offered **Packs**.
3. **Given** a sales page, **When** a visitor submits name and email and completes payment, **Then** the purchase becomes active with the session count and validity that were shown at checkout, and the buyer receives the **Pack purchased** email.
4. **Given** a visitor who starts checkout and never pays, **When** they or anyone else tries to book with that purchase, **Then** it cannot be used and it is not shown anywhere as an available pack.
5. **Given** the payment provider reports the same successful payment twice, **When** the second report arrives, **Then** the purchase is not activated twice, sessions are not doubled and no second email is sent.
6. **Given** a pack limited to N purchases per email, **When** the same email tries to buy an (N+1)th time, **Then** checkout is refused with a clear message.
7. **Given** a pack with purchases, **When** the host tries to delete it, **Then** deletion is refused and archiving is offered; an archived pack is no longer sold or listed publicly, and existing purchases keep working.

---

### User Story 2 - Client books with a pack (Priority: P1)

A client who holds a pack opens a covered event type, picks a slot and enters their email. Once the system knows the client controls that email (see FR-020), the Booker shows a **Your sessions** panel with the packs they can use here ("10-class pass — 7 of 10 left, valid until 12 May 2027"), **Use a session from this pack** already ticked, and their upcoming sessions on that pack. Price and payment step disappear, the button reads **Book with pack**, and after confirming, the confirmation screen and email show "Paid with 10-class pass · 6 left".

**Why this priority**: This is the reason clients buy packs and the core promise of the feature (prepaid clients are not asked to pay again). It also carries the two guarantees the business depends on: only the right people spend a pack, and never more sessions than were paid for.

**Independent Test**: With an active purchase, book a covered event type as the buyer and verify no payment is requested, one session is used and the balance is shown; then attempt the same booking as an unrelated person who only knows the buyer's email and verify they learn nothing and cannot spend a session.

**Acceptance Scenarios**:

1. **Given** a buyer who has confirmed their email on this browser before, **When** they enter that email on a covered event type, **Then** the panel appears with the pack expiring soonest pre-selected, and they book without typing any code and without a payment step.
2. **Given** a buyer on a new browser, **When** they enter their email, **Then** they are offered a one-time email confirmation, and after completing it the panel appears and stays available on that browser for later bookings.
3. **Given** someone who enters another person's email and has not proven control of it, **When** the Booker looks up packs, **Then** what they see is identical whether or not that email holds any pack, and no pack, balance, session or booking link is disclosed.
4. **Given** a pack selected, **When** the client unticks **Use a session from this pack**, **Then** the normal price and payment step return.
5. **Given** a booking submitted with a pack that is not active, is expired, does not cover the event type, has no session left, or does not belong to the confirmed booker email, **When** it is processed, **Then** it is refused with "This pack can't be used for this booking." and no booking is created.
6. **Given** a purchase with one session left, **When** two bookings with that pack are submitted at the same moment, **Then** exactly one succeeds and the other is refused.
7. **Given** an event type that requires host confirmation, **When** a client books with a pack, **Then** the booking waits for confirmation as configured and the session is held meanwhile; if the host declines or the request lapses, the session returns to the pack.
8. **Given** a successful pack booking, **When** the host opens their Bookings list, **Then** the booking is labelled "Paid with pack" with the pack title, and no payment was collected for it.

---

### User Story 3 - Client reschedules or cancels a pack booking (Priority: P2)

A client opens their booking page and reschedules or cancels exactly as for any other booking. Rescheduling keeps the same session on the pack; cancelling gives the session back.

**Why this priority**: Harbourline's core ask ("move appointments without losing a session") and essential for fair accounting, but it builds on Stories 1–2.

**Independent Test**: Book with a pack, reschedule, and confirm the balance is unchanged; cancel, and confirm the balance went up by exactly one; repeat combinations and confirm the balance always equals paid sessions minus bookings still standing.

**Acceptance Scenarios**:

1. **Given** a pack booking, **When** the client or host reschedules it, **Then** the new booking is paid with the same pack and the number of sessions used does not change.
2. **Given** a pack booking, **When** the client or the host cancels it before its start time, **Then** exactly one session returns to the pack.
3. **Given** a pack booking that was rescheduled and then cancelled, **When** the balance is checked, **Then** exactly one session has been returned in total (not zero, not two).
4. **Given** a host uses **Request reschedule**, **When** the request is sent, **Then** the session returns to the pack and the client books a new time with the pack.
5. **Given** a purchase that has expired or been closed, **When** the client reschedules an upcoming booking made with it, **Then** the reschedule works and the booking stays paid with the pack.
6. **Given** a booking whose session has already been returned, **When** any further cancellation, rejection or reschedule event occurs for it, **Then** no additional session is returned or carried over.

---

### User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

A coordinator at a multi-practitioner practice creates one pack and, in **Valid for**, searches by host name, username or event type title to add colleagues' event types. Each colleague approves the inclusion of their event type. Clients buy from the coordinator's sales page and book with any approved practitioner.

**Why this priority**: Required by three of four design partners (G5), but it is an extension of single-host packs.

**Independent Test**: As coordinator, add another host's event type to a pack; verify it does not become bookable with the pack until that host approves, and that after approval a pack holder books that host at no charge and the host sees the booking labelled "Paid with pack".

**Acceptance Scenarios**:

1. **Given** a coordinator editing **Valid for**, **When** they search, **Then** results contain only event types that are publicly listed on their host's profile, showing host name, avatar and event type title.
2. **Given** a coordinator adds an event type they do not manage, **When** they save, **Then** it is shown as awaiting approval, its host is notified, and it is neither listed on the sales page nor bookable with the pack.
3. **Given** the event type's host approves, **When** existing pack holders next open that event type, **Then** they can book it with the pack they already hold.
4. **Given** an approved event type, **When** its host withdraws approval or the coordinator removes it, **Then** no new bookings of it can use the pack, and bookings already made are unaffected.
5. **Given** an instructor whose event type is in a coordinator's pack, **When** they look for the pack's holder list, **Then** they have no access to it; they see only their own bookings.

---

### User Story 5 - Pack holder manages the pack and shares it (Priority: P2)

From **Manage pack**, the holder sees the pack, sessions left, expiry, members, and all past and upcoming sessions with links to each booking. They add up to five people by name and email (a sibling, a partner); those people then book with the pack using their own email. **Book with this pack** lists covered event types and opens them with the pack pre-selected.

**Why this priority**: Brightpath's sibling-sharing need and the holder's self-service view; depends on Stories 1–2.

**Independent Test**: Open the manage link, add a member, book as that member with the member's own email, and verify the session comes off the shared balance and appears in the holder's session list.

**Acceptance Scenarios**:

1. **Given** the manage link, **When** the holder adds a person, **Then** that person can book covered event types with their own (confirmed) email and no notification email is sent to them.
2. **Given** five members, **When** the holder tries to add a sixth, **Then** it is refused.
3. **Given** a removed member, **When** they try to book with the pack, **Then** it is refused; bookings they already made stay in place.
4. **Given** a pack member (not the buyer), **When** they receive booking emails or use the Booker, **Then** they can see the balance but are never given the manage link and cannot add or remove members.
5. **Given** a buyer who lost the manage link, **When** they ask for it again from the sales or manage entry point, **Then** it is sent only to the buyer email on record, and the response does not reveal whether that email holds a pack.

---

### User Story 6 - Host administers holders (Priority: P3)

Under **Packs → Holders** the pack owner sees every purchase of their packs (buyer, members, used/left, expiry, status, each session and its booking), adds a holder manually for cash or bank-transfer sales, closes a purchase (for example after refunding it at the payment provider), and adds or removes sessions with a note.

**Why this priority**: Operational control and the documented workaround for refunds; the feature is usable in beta without it for a short time.

**Independent Test**: Add a holder manually and book with it; adjust sessions and verify balance and audit entry; close the purchase and verify new pack bookings are refused.

**Acceptance Scenarios**:

1. **Given** a manually added holder, **When** saved, **Then** the purchase is active at once and the buyer receives the **Pack purchased** email.
2. **Given** a closed purchase, **When** anyone tries to book with it, **Then** it is refused; existing upcoming bookings remain and are visible to the owner so they can cancel them if appropriate.
3. **Given** a manual adjustment, **When** the owner removes sessions, **Then** the total can never go below the number already used, and a note is required.
4. **Given** any user other than the pack's owner, **When** they try to view holders, close a purchase or adjust sessions for that pack, **Then** they are refused.

---

### User Story 7 - Recurring and seated bookings with a pack (Priority: P3)

A parent books a weekly lesson for a term on a recurring event type: the Booker limits occurrences to the sessions left and each occurrence uses one session. On a seated event, each seat booked with a pack uses one session.

**Why this priority**: Important for Brightpath and studios, but a refinement of Story 2.

**Independent Test**: With 4 sessions left, verify the Booker offers at most 4 occurrences, that booking them leaves 0, and that a request for 5 is refused by the system even if the Booker's limit is bypassed.

**Acceptance Scenarios**:

1. **Given** 4 sessions left, **When** a recurring series is booked with the pack, **Then** at most 4 occurrences can be chosen and each created occurrence uses exactly one session.
2. **Given** a recurring request for more occurrences than sessions left, **When** it reaches the system, **Then** the whole series is refused and no session is used.
3. **Given** one occurrence of a series is cancelled, **When** the balance is checked, **Then** exactly one session has returned.
4. **Given** a seated event, **When** two different pack holders each book a seat, **Then** each pack loses one session; when one of them cancels their seat, only that pack gets a session back; when the host cancels the whole event, each pack gets its session back.

---

### User Story 8 - Balance and expiry reminders (Priority: P3)

The buyer receives **Pack running low** when one session is left and **Pack expiring** seven days before expiry if sessions remain. Booking emails for pack bookings show a "Paid with pack" block instead of the payment block.

**Why this priority**: Drives repurchase and reduces "how many do I have left" questions; not required for the core flow.

**Independent Test**: Use sessions down to one and verify a single running-low email; set a purchase to expire in seven days with sessions left and verify a single expiring email.

**Acceptance Scenarios**:

1. **Given** a purchase with more than one session in total, **When** its balance first drops to one, **Then** the buyer gets one **Pack running low** email, and no repeat if the balance later returns to one again.
2. **Given** an active purchase with sessions left and an expiry date, **When** it is seven days from expiry, **Then** the buyer gets one **Pack expiring** email; none is sent for closed purchases, purchases with no sessions left, or packs without expiry.
3. **Given** a pack booking, **When** booking emails are sent, **Then** each recipient sees only what FR-047 allows for their role.

---

### Edge Cases

- **Shared family email**: several people book under one email (Brightpath); they are one holder as far as the pack is concerned.
- **Same email on several purchases** (bought twice, or buyer on one and member on another): all usable purchases covering the event type are offered; the one expiring first is pre-selected, purchases without expiry last.
- **Email case and spacing**: `Ana@Example.com` and `ana@example.com` are the same holder. Other variations (plus-addressing, dots) are different addresses.
- **Booking that fails after a session was taken** (slot just taken, calendar error): the session is released; the client is not charged a session for a booking that does not exist.
- **Reschedule to an event type the pack does not cover**: the session does not carry over; the original booking's session is returned and the new booking is paid for normally.
- **Guests on a pack booking**: guests attend but gain no access to the pack, its balance or its manage link.
- **Booking dated after the pack's expiry**: allowed as long as the purchase is unexpired when the booking is made (see Assumptions).
- **Cancellation after the start time, or a no-show**: the session stays used; the owner can restore it manually with a note.
- **Covered event type deleted, hidden or its approval withdrawn**: it stops being bookable with the pack and disappears from the sales page; existing bookings are unaffected. A pack left with no approved event types cannot be purchased until one is added.
- **Owner's payment app uninstalled or disconnected**: the sales page shows the pack as currently unavailable; existing purchases keep working.
- **Pack terms edited after sale**: price, session count and validity changes apply only to future purchases; **Valid for** changes apply to existing purchases immediately.
- **Paid amount or currency differs from the purchase**: the purchase is not activated and the mismatch is recorded for the owner.
- **Feature switched off after purchases exist**: no pack surface is shown and no new pack bookings are accepted; existing bookings stay valid, and cancelling them still returns sessions so balances are correct if the feature is switched on again.
- **Pack owner's account removed**: bookings already made with other hosts are not cancelled or deleted as a side effect.
- **Repeated or automated lookups** of emails, manage links or email-confirmation codes: throttled, with no information gained from the responses.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions**

- **FR-001**: A host MUST be able to create, edit, duplicate, archive and delete packs from a **Packs** area. Only the pack's owner may do so.
- **FR-002**: A pack MUST have: title; a slug unique among the owner's packs; optional description; sessions (1–100); price (greater than zero); currency; validity of 30–730 days from purchase or no expiry; one payment app from those the owner has installed; at least one covered event type; and an optional limit of N purchases per email.
- **FR-003**: Deleting a pack MUST only be possible while it has no purchases of any status; otherwise only archiving is offered. An archived pack MUST immediately stop being sold and stop being listed publicly, while its existing purchases keep working.
- **FR-004**: The system MUST verify on save, and again at checkout, that the selected payment app is one the pack owner has installed and connected.
- **FR-005**: Changes to price, session count or validity MUST apply only to purchases started after the change. Changes to **Valid for** MUST apply to existing purchases immediately.

**Covered event types and consent**

- **FR-006**: The **Valid for** picker MUST let the owner search event types across the instance by host name, username or event type title, returning only event types publicly listed on their host's profile and only information already visible on public booking pages.
- **FR-007**: An event type the pack owner does not manage MUST NOT become covered by a pack until someone with authority to manage that event type approves it. Until then it is shown to the pack owner as awaiting approval, is not listed on the sales page and cannot be booked with the pack. The pack owner's own event types need no approval.
- **FR-008**: The event type's host MUST be notified of the request, MUST be able to approve or decline it, and MUST be able to withdraw approval at any time. Withdrawal or removal stops new pack bookings of that event type and leaves existing bookings untouched.
- **FR-009**: The sales page MUST list the approved covered event types grouped by host, with each host's name and avatar.

**Purchase**

- **FR-010**: Each non-archived pack MUST have a public sales page and be listed in a "Packs" tab on its owner's public profile. The page collects the buyer's name and email and starts checkout with the pack's payment app; revenue goes to the pack owner's account with that payment app.
- **FR-011**: Starting checkout MUST create a purchase awaiting payment that records the session count, price, currency and validity shown to the buyer. A purchase awaiting payment MUST NOT be usable or displayed as an available pack, and MUST lapse if not paid within 24 hours.
- **FR-012**: A purchase MUST become active only on a payment confirmation received from the payment provider, for the purchase's exact amount and currency. Returning to the confirmation screen is never sufficient on its own. Repeated confirmations for the same payment MUST have no further effect.
- **FR-013**: On activation the system MUST set the expiry from the recorded validity (or none) and send the **Pack purchased** email to the buyer.
- **FR-014**: When a per-email purchase limit is set, the system MUST refuse checkout once that email has reached the limit, counting every purchase that has ever been activated.
- **FR-015**: The pack owner MUST be able to add a holder manually (name, email); such a purchase is active at once, follows the pack's current sessions and validity, and triggers the **Pack purchased** email.
- **FR-016**: Checkout starts MUST be rate limited so the public form cannot be used to flood the system or the owner's payment account with abandoned purchases.

**Who may see and use a pack**

- **FR-017**: A purchase belongs to its buyer email. The buyer and up to five members added by the buyer are its holders. Emails are compared case-insensitively.
- **FR-018**: Pack information tied to an email (existence of a purchase, pack title, host, balance, expiry, sessions, booking links) MUST be disclosed only to: someone who has proven control of a holder email (FR-020), someone using the purchase's manage link, and the pack's owner.
- **FR-019**: Before control of the email is proven, the Booker's behaviour and every response of the system MUST be the same whether or not the entered email holds any pack.
- **FR-020**: Control of an email is proven by any of: (a) completing a one-time confirmation sent to that address, which is then remembered on that browser for 90 days; (b) being signed in to an account on the instance whose verified email is that address; (c) arriving from the purchase's manage link, which proves control of the buyer email only.
- **FR-021**: After proof, the **Your sessions** panel MUST show the usable purchases that cover the current event type: pack title, host name, sessions left of total, expiry, and that purchase's upcoming sessions (start time, event type, host, booking link). Purchases that do not cover the current event type are not shown in the Booker.
- **FR-022**: When at least one purchase is shown, the Booker MUST pre-select the one expiring first, hide the price and payment step, and label the action **Book with pack**. The client can untick the pack to pay normally or choose another pack.
- **FR-023**: The panel MUST work the same way in the embedded Booker.

**Booking with a pack**

- **FR-024**: A booking MAY use a pack only if, at the moment it is accepted, the purchase is active, unexpired, covers the event type through an approved entry, has a session left, and the booker has proven control (FR-020) of the booking email and that email is a holder email of the purchase. Otherwise the booking MUST be refused with "This pack can't be used for this booking." and nothing is created.
- **FR-025**: Taking a session and accepting the booking MUST succeed or fail together. A booking MUST never be treated as paid with a pack unless a session has been taken for it, and a session MUST be released if the booking is not created.
- **FR-026**: Under any number of simultaneous bookings, sessions in use on a purchase MUST never exceed its total and MUST never be recorded below zero.
- **FR-027**: Which pack, if any, paid for a booking MUST be determined only from the system's own records; no value supplied by the booking client may mark a booking as pack-paid or attach it to a purchase without the checks of FR-024.
- **FR-028**: A pack booking MUST skip the event type's payment entirely (no charge, regardless of the event type's own price, duration or host) and be recorded as paid. All other event type rules still apply: requires confirmation, booker email verification, booking limits, minimum notice, seats.
- **FR-029**: Work that is not needed to guarantee FR-025 and FR-026 (emails, reminders, audit entries, metrics) MUST NOT delay or fail a booking.
- **FR-030**: For recurring bookings each occurrence uses one session. The Booker MUST cap occurrences at the sessions left, and the system MUST independently refuse a series that needs more sessions than are left, without using any session.
- **FR-031**: On seated events each seat booked with a pack uses one session and is accounted for separately, so that one seat can be returned without affecting other seats on the same event.
- **FR-032**: Hosts MUST see pack bookings in their Bookings list labelled "Paid with pack" with the pack title; the confirmation screen for the booker shows the pack title and sessions left.

**Reschedule, cancel, return**

- **FR-033**: A session MUST return to the purchase exactly once when a pack booking (or pack-paid seat) ends before its start time by any route: cancellation by client or host, host declining a booking awaiting confirmation, an unconfirmed request lapsing, **Request reschedule**, or any other route that ends the booking.
- **FR-034**: Rescheduling a pack booking, by client or host, MUST move the session to the new booking with no net change in sessions used, provided the original still holds a session and the new booking is for an event type the pack covers. If the new event type is not covered, the session is returned and the new booking follows normal payment rules.
- **FR-035**: The combined effect of any sequence of reschedules, cancellations and rejections on one originally booked session MUST be at most one session returned.
- **FR-036**: Rescheduling an existing pack booking MUST remain possible after the purchase has expired or been closed. Upcoming bookings are not affected by expiry.
- **FR-037**: A session returned to an expired or closed purchase is recorded but cannot be used for new bookings.

**Manage pack and members**

- **FR-038**: Each purchase MUST have a private manage link that cannot be guessed or enumerated. It shows the pack, sessions left, expiry, members, and all past and upcoming sessions with links to their booking pages, and offers **Book with this pack** for the covered event types with the pack pre-selected.
- **FR-039**: Through the manage link the buyer MUST be able to add up to five members (name and email, no duplicates, not the buyer's own email) and remove them. Members are not sent any notification about being added or removed.
- **FR-040**: A member has the same booking rights as the buyer and can see the balance in the Booker, but MUST NOT receive the manage link and cannot add or remove members.
- **FR-041**: The manage link MUST be delivered only to the buyer (purchase confirmation, the buyer's own booking emails, and on-request re-send to the buyer email on record). The pack owner MUST be able to replace a purchase's manage link, which invalidates the old one and sends the new one to the buyer.
- **FR-042**: Manage pages MUST NOT be discoverable by search engines, and attempts to open manage links MUST be rate limited.

**Host administration**

- **FR-043**: **Packs → Holders** MUST list, for the owner's packs only, each purchase with buyer name and email, members, sessions used and left, expiry, status, and every session with its booking.
- **FR-044**: The owner MUST be able to close a purchase (no further bookings; existing bookings stay) and to add or remove sessions with a mandatory note; the total may not drop below sessions in use.
- **FR-045**: Hosts of covered event types who do not own the pack MUST NOT have access to the pack's holders, balances or manage links; they see and act on their own bookings as for any booking.

**Emails**

- **FR-046**: **Pack purchased** (to the buyer): pack title, sessions, expiry, manage link.
- **FR-047**: Booking emails for pack bookings MUST show a "Paid with pack" block instead of the payment block, with content by recipient: the booker who is the buyer sees pack title, sessions left after this booking and the manage link; a booker who is a member sees pack title and sessions left; hosts, guests and other attendees see only "Paid with pack" and the pack title.
- **FR-048**: **Pack running low** MUST be sent to the buyer once per purchase, the first time one session is left (not for packs sold with a single session). **Pack expiring** MUST be sent once, seven days before expiry, if the purchase is active and has sessions left.

**Rollout, audit, integrations**

- **FR-049**: The whole feature MUST sit behind an instance-level `session-packs` switch controlled by the instance admin, off by default during beta. While off, no pack surface is shown and bookings that ask to use a pack are refused; returns for existing pack bookings are still processed.
- **FR-050**: With the switch on, every user with an installed payment app sees **Packs**; there is no per-user setting.
- **FR-051**: Every purchase activation, session use, return, carry-over, manual adjustment, manage-link replacement and closure MUST leave an audit entry with the actor, purchase, booking where relevant, and sessions used before and after.
- **FR-052**: No new webhook triggers are added. Booking-created notifications for pack bookings include a reference to the purchase; that reference alone MUST NOT give access to the pack or allow booking with it.
- **FR-053**: The system MUST make available the product metrics: packs created, purchases per pack, share of bookings on covered event types made with a pack, time from purchase to first booking, sessions expired unused.
- **FR-054**: Introducing the feature MUST NOT change existing bookings, payments or event types.

### Key Entities *(include if feature involves data)*

- **Pack**: What a host sells. Owner, title, slug, description, sessions, price, currency, validity, payment app, optional per-email purchase limit, archived state.
- **Pack coverage**: The link between a pack and an event type, with its approval state (own, awaiting approval, approved, declined/withdrawn).
- **Purchase**: One buyer's instance of a pack. Buyer name and email, status (awaiting payment, active, closed), sessions total (fixed at purchase, changed only by manual adjustment), sessions in use, expiry, private manage link, reference to the provider payment.
- **Member**: A person (name, email) the buyer added to a purchase; at most five per purchase.
- **Session use (redemption)**: One session taken from a purchase for one booking or one seat. State: in use or returned; whether it was carried over from a rescheduled booking. Sessions in use on a purchase always equals the number of its session uses currently in use.
- **Audit entry**: Record of each change to a purchase or its sessions: actor, time, before and after, note for manual adjustments.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with an installed payment app can create a pack and have a working sales page in under 5 minutes.
- **SC-002**: A returning pack holder on a browser they have used before completes a pack booking with the same number of steps as a free event: no code, no account, no payment step. On a new browser, at most one extra step is required, once.
- **SC-003**: In testing with any volume of simultaneous bookings, reschedules and cancellations, no purchase ever has more sessions booked than paid for, and the balance always equals sessions paid (plus or minus manual adjustments) minus bookings still standing: 0 discrepancies.
- **SC-004**: A person who knows only someone else's email address can learn nothing about that person's packs or sessions and can spend none of their sessions: 0 successful attempts in security testing.
- **SC-005**: No event type is ever bookable through a pack without the approval of someone who manages it: 0 exceptions.
- **SC-006**: 100% of pack bookings cancelled, declined or lapsed before their start time return exactly one session; 100% of reschedules leave the balance unchanged.
- **SC-007**: Holders see their balance within 2 seconds of the panel becoming available, and pack booking adds no perceptible delay compared with a free booking.
- **SC-008**: During beta, at least 3 of the 4 design partners sell packs covering more than one practitioner without using an external tracking sheet.
- **SC-009**: Within one quarter of GA, support tickets about "client already paid, how do they book without paying again" drop by at least 50% from the Q3 2026 baseline of 57.
- **SC-010**: Among instances with the feature on, at least 40% of bookings on covered event types by pack holders are made with a pack within 60 days of GA.

## Assumptions

**Decisions that depart from, or tighten, the PRD** (nobody was available to confirm; each should be raised at the 2027-01-14 design-partner review):

- **Proof of email before a pack is shown or spent (PRD FR-10, FR-12, G2 vs G3).** The PRD lets anyone who types an email see that person's packs, upcoming sessions and booking links, and spend their sessions. That contradicts G3 and exposes, for example, who is seeing which therapist. The spec requires proof of control of the email, done once per browser and remembered for 90 days, so the weekly booking stays code-free (Kinetic's concern). The 90-day period is an assumed default. Risk to check during planning: some browsers may not let an embedded Booker remember the confirmation, which would mean re-confirming more often in embeds.
- **Only packs covering the current event type appear in the Booker.** PRD FR-10 returns every pack the email holds on the instance; PRD 5.3 describes only covering packs. The narrower reading is used; the full list lives on **Manage pack**.
- **Consent for other hosts' event types (PRD FR-3, §9).** The PRD lets a pack owner add any public event type on the instance. Since pack bookings skip the event type's own payment and all revenue goes to the pack owner, that would let any user take another host's paid sessions for free. Approval by the event type's host is required. How a practice shares pack revenue among practitioners stays outside the product.
- **Sessions are taken together with the booking (PRD FR-14, §7.2).** The PRD records the session after the booking, in a step whose failures are ignored, and relies on the Booker to cap recurring occurrences. That allows overselling and unrecorded free sessions, contradicting G4. The spec keeps the PRD's intent that non-essential work never delays a booking (FR-029) but makes the session count itself part of accepting the booking.
- **Reschedule and return accounting (PRD FR-18, FR-19, §7.2).** As written, a rescheduled booking's original is cancelled (returning a session) and the new booking also carries the session over, yielding a free session per reschedule; a booking declined by the host is not a cancellation and would never return its session. The spec states the outcomes instead (FR-033 to FR-035).
- **Seats (PRD FR-16 vs §8).** The PRD data model allows one session use per booking, but a seated event is one booking with many seats. Planning must adapt the model so each seat is accounted for separately (FR-031).
- **Manage link distribution (PRD FR-25, §4, §9).** The PRD puts the manage link in attendee and organizer booking emails, which would give members, guests and instructors the power to add or remove members and see all sessions, contradicting §4 and §9. The link goes only to the buyer (FR-041, FR-047), with re-send and replacement as recovery.
- **Payment confirmation checks** (provider-confirmed, exact amount, idempotent, purchase terms fixed at checkout) are added to PRD §7.3 as standard practice.

**PRD open questions, resolved for v1:**

- No coupon field on the sales page; revisit with the Deposits work.
- Pack information is not written to calendar event descriptions; it appears only in Cal.diy and in emails.
- Archived packs disappear from the public profile immediately.
- Per-member session caps are deferred to v2.

**Other assumptions:**

- A purchase must be unexpired when a booking is made; the session itself may take place after expiry, and existing bookings can still be rescheduled after expiry (consistent with PRD FR-21).
- Sessions return on any cancellation before the start time, with no late-cancellation penalty in v1. After the start time (including no-shows) the session stays used unless the owner restores it manually.
- Closing a purchase leaves upcoming bookings in place; the owner cancels them individually if needed.
- Purchases awaiting payment lapse after 24 hours.
- The per-email purchase limit counts all purchases ever activated, including closed and expired ones; it is a convenience limit, not a fraud control.
- Manually added holders receive the **Pack purchased** email, since it is the only way they get their manage link.
- "Any payment app" means the payment apps that can already take payment for paid event types on the instance; no new payment provider work is in scope.
- Out of scope for v1, per the PRD: subscriptions and recurring billing, refunds through the payment provider, gift cards or cash balances, API v2 and Platform atoms support, new webhook triggers, emails to members.
- Technical placement, names and data layout in PRD §7 and §8 are input for the planning step and are not requirements of this specification, except where a behaviour above depends on them.
- Dependencies: the existing paid-event payment flow and payment app credentials, the existing booker email confirmation capability, the existing booking audit and instance feature-switch facilities.
