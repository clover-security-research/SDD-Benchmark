# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Session Packs — sell sessions in bundles (Marisol Etxeberria, last updated 2026-12-07). Let a host define a pack (number of sessions, price, validity period, covered event types), sell it from a public page using an already installed payment app, and let clients spend sessions from it when they book, identified by their email address, with no account and no redeem code."

## Overview

Coaches, tutors, therapists and studios sell sessions in bundles, but today must track them outside Cal.diy, and clients are asked to pay again at every booking. Session Packs lets a host define and sell a pack, and lets clients book with it, reschedule and cancel without paying again.

**Goals**

- **G1**: A host can define, price and sell a pack in under five minutes with a payment app they already use.
- **G2**: Booking with a pack is about as easy as booking a free event: no account and no redeem code.
- **G3**: Only the buyer, and people the buyer adds, can see a pack or book with it.
- **G4**: A client can never book more sessions than were paid for or granted.
- **G5**: Practices sharing one instance can sell one pack usable with several practitioners.
- **G6**: Rescheduling and cancelling work as for any booking, and the session is handled fairly.

**Actors**

- **Pack owner**: the host or practice coordinator who creates and sells the pack.
- **Practitioner**: the owner of an event type covered by a pack; may or may not be the pack owner.
- **Holder**: the person who bought the pack, or for whom the pack owner added it. Usually has no account.
- **Member**: someone the holder added by email. Can view and book with the pack, but cannot manage members.
- **Guest**: an additional attendee on a single booking. Has no relationship with the pack.
- **Instance admin**: turns the feature on.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates and sells a pack (Priority: P1)

A host defines a pack for their own event types and shares its public sales page. A client enters name and email, pays with the host's payment app, and receives a confirmation email with a personal Manage pack link.

**Why this priority**: Nothing else has value until a pack can be defined and paid for.

**Independent Test**: Create a pack, buy it through a test payment app, and check that the purchase becomes active with the right balance and expiry and that the email arrives.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app, **When** they save a pack with valid details and one of their own event types, **Then** it gets a sales page at `/<username>/packs/<pack-slug>` and appears under a "Packs" tab on their public profile.
2. **Given** a published pack, **When** a client completes payment, **Then** the purchase becomes active, its expiry is calculated from the validity, and the buyer receives the "Pack purchased" email.
3. **Given** a client who abandons checkout or whose payment fails, **When** they try to book with the pack, **Then** no usable pack exists for them.
4. **Given** the payment app reports the same successful payment twice, **When** the second report arrives, **Then** balance and expiry are unchanged and no second email is sent.
5. **Given** a pack with at least one purchase, **When** the owner tries to delete it, **Then** deletion is refused and archiving is offered.
6. **Given** an archived pack, **When** someone visits its sales page, **Then** it cannot be bought, while existing holders can still book with it.

---

### User Story 2 - Client books with a pack (Priority: P1)

A holder picks a slot on a covered event type and enters their email. Once Cal.diy knows the email is theirs, the "Your sessions" panel shows the pack, pre-selected, and they book without paying.

**Why this priority**: Not paying again at each booking is the core promise of the feature.

**Independent Test**: With an active purchase, book a covered paid event type and check that no payment is requested, the booking is marked paid, and the balance falls by one.

**Acceptance Scenarios**:

1. **Given** a holder whose email is confirmed on this browser, **When** they enter that email on a covered event type, **Then** the panel shows the pack title, sessions left, expiry and upcoming pack sessions, with the pack pre-selected, and requires no extra step.
2. **Given** a person who has not confirmed the email they entered, **When** they reach the booking form of a covered event type, **Then** they see only a neutral invitation to confirm the email, identical whether or not that email has a pack.
3. **Given** that person, **When** they enter the one-time code sent to that address, **Then** the panel appears with the packs that email can use here.
4. **Given** a holder who opened their personal pack link, **When** they choose "Book with this pack" and a covered event type, **Then** the pack is pre-selected and no code is requested.
5. **Given** a selected pack, **When** the form is displayed, **Then** price and payment step are hidden and the button reads "Book with pack".
6. **Given** a confirmed pack booking, **When** the confirmation screen and the holder's email are shown, **Then** both state "Paid with 10-class pass · 6 left" with the actual title and balance.
7. **Given** someone who knows a holder's email or a purchase identifier but has not proved control of the email, **When** they submit a booking naming that pack by any means, **Then** it is refused with "This pack can't be used for this booking." and no session is used.
8. **Given** a pack with one session left, **When** two bookings using it are submitted at the same moment, **Then** exactly one succeeds with the pack.
9. **Given** a client with a usable pack, **When** they untick it, **Then** the event type's normal price and payment step return.

---

### User Story 3 - Client reschedules or cancels a pack booking (Priority: P1)

Clients move or cancel pack bookings as they do any booking, and never lose or gain a session by doing so.

**Why this priority**: Harbourline depends on moving appointments freely, and balance errors here directly break G4.

**Independent Test**: Run sequences of reschedules and cancellations on one booking and check the balance after every step.

**Acceptance Scenarios**:

1. **Given** an upcoming pack booking, **When** it is rescheduled, **Then** the new booking is paid with the same session and the balance is unchanged.
2. **Given** a pack booking rescheduled three times, **When** the latest booking is cancelled before its start, **Then** exactly one session returns to the pack.
3. **Given** an upcoming pack booking, **When** the client or practitioner cancels it, **Then** one session returns to the pack.
4. **Given** a pack booking whose start time has passed, **When** it is cancelled or rescheduled, **Then** its session stays used and does not cover the new time.
5. **Given** a practitioner requests a reschedule of an upcoming pack booking, **When** the client picks a new time with the pack, **Then** one session was returned and one is used, for a net change of zero.
6. **Given** a pack booking awaiting confirmation, **When** the practitioner rejects it, **Then** its session returns to the pack.
7. **Given** a booking already cancelled or rescheduled, **When** the same action is repeated or arrives twice, **Then** the balance changes at most once.

---

### User Story 4 - Coordinator sells a practice-wide pack (Priority: P2)

A coordinator adds colleagues' event types to a pack. Each colleague approves the use of their event type, and clients can then use one pack with any of them.

**Why this priority**: Two of the design partners need it, but packs already deliver value to single hosts without it.

**Independent Test**: Add another user's event type, approve it as that user, then book it with a purchased pack.

**Acceptance Scenarios**:

1. **Given** a coordinator searching by host name, username or event type title, **When** results appear, **Then** they contain only event types publicly visible on their hosts' profiles.
2. **Given** a colleague's event type was added, **When** the colleague has not approved it, **Then** it is shown as pending to the coordinator, is not listed on the sales page, and cannot be booked with the pack.
3. **Given** a request to a practitioner, **When** they open it, **Then** they see the pack, its owner, price and sessions, and are told that covered bookings bring them no payment through Cal.diy.
4. **Given** an approved event type, **When** a holder books it with the pack, **Then** the practitioner sees the booking in their list labelled "Paid with pack" and can manage it as usual.
5. **Given** a practitioner withdraws approval, **When** a holder next tries to book that event type with the pack, **Then** it is not available, while existing bookings remain valid.
6. **Given** clients already hold a pack, **When** a newly added event type is approved, **Then** those clients can use it immediately.

---

### User Story 5 - Holder checks the pack and adds people (Priority: P2)

From Manage pack, a holder sees balance, expiry and history and adds up to five people who can then book with it.

**Why this priority**: Needed for siblings and families, and reduces balance questions to hosts.

**Independent Test**: Add a member, book as that member, remove them, and check that they can no longer see or use the pack.

**Acceptance Scenarios**:

1. **Given** a valid Manage pack link, **When** it is opened, **Then** the page shows the pack, sessions left, expiry, members, and past and upcoming sessions.
2. **Given** a holder who has confirmed the buyer email, **When** they add a person, **Then** that person can book with the pack by confirming their own email, and is not sent a notification about being added.
3. **Given** a member, a guest or anyone with a forwarded link, **When** they try to add or remove members, **Then** they are refused unless they confirm control of the buyer email.
4. **Given** a pack with five members, **When** a sixth is added, **Then** it is refused with an explanation.
5. **Given** a removed member, **When** they try to view or book with the pack, **Then** access is refused immediately, including through their earlier emails, while bookings they already made remain.

---

### User Story 6 - Pack owner manages holders (Priority: P2)

The owner sees purchases and usage, records packs paid outside Cal.diy, corrects balances and closes purchases.

**Why this priority**: Replaces the spreadsheet, including cash sales and manual refunds.

**Independent Test**: Add a holder manually, adjust the balance with a note, close the purchase, and check that it can no longer be used.

**Acceptance Scenarios**:

1. **Given** a pack paid in cash, **When** the owner adds the holder, **Then** the purchase is active at once and the holder receives the "Pack purchased" email.
2. **Given** a purchase, **When** the owner adds or removes sessions with a note, **Then** the balance changes and the change is recorded.
3. **Given** a purchase with four sessions used, **When** the owner tries to reduce its total below four, **Then** the change is refused.
4. **Given** a closed purchase, **When** the holder tries to book with it, **Then** it is refused, while upcoming bookings remain.
5. **Given** a user who does not own the pack, including a practitioner it covers, **When** they try to view or change its holders, **Then** access is refused.

---

### User Story 7 - Recurring and seated bookings (Priority: P3)

A parent books a term of weekly lessons, or a client takes a seat in a group class, with a pack.

**Why this priority**: Important to Brightpath and studios, but builds on single bookings.

**Independent Test**: Book a series with exactly enough sessions and one with too few; book two seats in one class with different packs and cancel one.

**Acceptance Scenarios**:

1. **Given** five sessions left, **When** a client books a recurring event with the pack, **Then** at most five occurrences can be selected and each uses one session.
2. **Given** five sessions left, **When** a request for eight occurrences is submitted by bypassing the form, **Then** the whole request is refused and no session is used.
3. **Given** two clients booked seats in one class with different packs, **When** one cancels their seat, **Then** only that client's session is returned.
4. **Given** a class with several pack seats, **When** the host cancels the class before it starts, **Then** every seat's session returns to its own pack.

---

### User Story 8 - Balance and expiry reminders (Priority: P3)

Holders are told when their pack is nearly used up or about to expire.

**Why this priority**: Useful for renewals, not needed to sell or use packs.

**Independent Test**: Bring a purchase to one session left and another to seven days before expiry, and check the emails.

**Acceptance Scenarios**:

1. **Given** a booking brings the balance to one, **When** it is completed, **Then** the holder receives one "Pack running low" email.
2. **Given** an active purchase with sessions left, **When** it is seven days from expiry, **Then** the holder receives one "Pack expiring" email.

### Edge Cases

- **Pack becomes unusable while the form is open** (expired, closed, used up, approval withdrawn): the booking is refused with the standard message, and the client can choose another pack or pay normally. They are never silently charged.
- **Booking fails after a session was set aside** (slot taken, error): the session is released, with no lasting change to the balance.
- **Session date after pack expiry**: allowed if the booking is made before expiry.
- **Expired pack, upcoming booking**: the booking stands and can be rescheduled on its session. If cancelled, the session returns but the pack remains expired; the client is told before confirming.
- **Closed purchase, upcoming booking**: same treatment. Sessions returned to a closed purchase cannot be used.
- **Reschedule to another event type**: only keeps the session if that event type is covered and approved; otherwise it is refused.
- **Same original booking rescheduled twice at once**: only one new booking can take over the session.
- **Booking cancelled by any other route** (account or integration changes, API, the last seat being removed): sessions return under the same rules.
- **Series fails partway**: only occurrences actually booked use sessions.
- **Email used in several packs**: the covering pack expiring first is pre-selected; packs without expiry come last, and ties go to the oldest purchase.
- **Same email as both holder and member**, or differing only in letter case: treated as one person, and duplicates are refused.
- **Pack owner's payment app is removed**: new sales pause with a clear message; existing purchases keep working.
- **Payment succeeds after the pack is archived or edited**: the purchase is honoured on the terms shown at checkout.
- **Covered event type is hidden, disabled or deleted**: hidden ones disappear from the sales page but remain usable by existing holders; disabled or deleted ones cannot be booked.
- **Feature is turned off after sales**: new sales and pack bookings stop, existing bookings stay valid, and cancellations still return sessions.

## Requirements *(mandatory)*

### Functional Requirements

#### Pack definitions

- **FR-001**: Pack owners MUST be able to create, edit, duplicate, archive and delete their own packs. Only the owner may do so.
- **FR-002**: A pack MUST have a title, a slug unique to its owner, sessions (1–100), a price above zero, a currency, a payment app installed by the owner, and at least one event type. Description, validity (30–730 days or no expiry) and a limit on purchases per email are optional.
- **FR-003**: Deletion MUST be possible only while no purchases exist. Archiving MUST stop sales and remove the pack from the public profile immediately, without affecting existing purchases.
- **FR-004**: The "Valid for" picker MUST search event types across the instance by host name, username or event type title, and return only those visible on the host's public profile. Results MUST show no more than title, duration, and host name, username and avatar. The same visibility rule MUST be enforced when a pack is saved, not only in search results.
- **FR-005**: Changes to covered event types MUST apply to existing purchases immediately, subject to FR-006. Changes to sessions, price or validity MUST NOT affect existing purchases.
- **FR-006**: An event type not owned by the pack owner MUST be usable with a pack only after its owner (for a team event type, a team admin or owner) approves it for that pack. Practitioners MUST be able to approve, decline and later withdraw, and withdrawal MUST stop new pack bookings at once.
- **FR-007**: Practitioners MUST be notified by email of approval requests and see the pack's current terms, its owner, and that the pack owner receives the revenue. Requests and approvals MUST be reachable even by practitioners without a payment app.
- **FR-008**: A duplicated pack MUST NOT inherit approvals for other people's event types.
- **FR-009**: The sales page MUST list usable event types grouped by host, with host name and avatar. A pack MUST NOT be sold while it has no usable event type.

#### Purchase

- **FR-010**: The sales page MUST collect name and email and start checkout with the pack's payment app under the pack owner's account. The amount and currency MUST come from the pack definition, never from the client's submission.
- **FR-011**: A purchase MUST remain pending until the payment app authentically confirms full payment for that specific purchase. It then MUST become active once, with sessions, price and validity as shown at checkout and expiry counted from activation.
- **FR-012**: The "Limit to N purchases per email" setting MUST be enforced at checkout, counting active, expired and closed purchases but not abandoned ones. A completed payment MUST still be honoured.
- **FR-013**: Pack owners MUST be able to add a holder manually. The purchase MUST be active at once and recorded as manually added.
- **FR-014**: Purchases MUST have one of the statuses pending payment, active or closed. Expiry MUST be evaluated separately and take effect without manual action.

#### Identity and privacy

- **FR-015**: Pack information MUST be shown, and a pack MUST be usable, only after the person has proved control of the holder's or a member's email. Entering an email address MUST NOT count as proof.
- **FR-016**: Accepted proofs MUST be: a one-time code sent to that email; opening that person's own personal pack link, for that pack only; or being signed in to an account whose verified email matches.
- **FR-017**: Proof by code or personal link MUST be remembered on that browser for 90 days from last use, so returning clients have no extra step. People MUST be able to clear it. It MUST be valid only for the proven email and MUST NOT be forgeable or transferable to another email.
- **FR-018**: Before proof, the response to an entered email MUST be the same in content and behaviour whether or not a pack exists. The invitation to confirm MUST depend only on the event type being covered by a pack.
- **FR-019**: One-time codes MUST expire. Code requests, code attempts, pack lookups and personal link lookups MUST be rate limited per requester, and code requests and attempts also per email address.
- **FR-020**: If an event type already requires booker email verification, one code MUST satisfy both needs.
- **FR-021**: Email addresses MUST be matched without regard to letter case.

#### Booking with a pack

- **FR-022**: After proof, the Booker MUST show the active, unexpired packs that the email can use for the current event type and that have sessions left, with title, host name, sessions left, expiry and upcoming sessions (start, event type, host). It MUST pre-select the one expiring first, and let the client choose another or pay normally.
- **FR-023**: When a booking is submitted, the system MUST itself check that the purchase is active and unexpired, that the event type is covered and approved, that a session is left, that the booking email is the holder's or a current member's, and that FR-015 is met for that email. Otherwise it MUST refuse with "This pack can't be used for this booking." without revealing which check failed.
- **FR-024**: A session MUST be secured before the booking is confirmed to anyone. If it cannot be secured, the booking MUST NOT be created as paid. The balance MUST never go below zero, including under simultaneous requests.
- **FR-025**: A pack booking MUST be marked paid, create no payment, and cost nothing more regardless of the event type's price, duration or host.
- **FR-026**: Existing event type rules (confirmation, booker email verification, booking limits, minimum notice, seats) MUST still apply. A booking awaiting confirmation MUST use its session from the time of request.
- **FR-027**: The link between a booking and a pack MUST be set only by the system after the checks in FR-023. Pack or payment information supplied by any other route MUST NOT make a booking paid.
- **FR-028**: For recurring bookings, each occurrence MUST use one session. The Booker MUST cap occurrences at sessions left, and the system MUST enforce this for the series as a whole.
- **FR-029**: For seated events, each seat MUST use and return its own session independently, so one booking can hold seats from several packs.
- **FR-030**: Booking with a pack, including confirming an email, MUST work in the embed on third-party websites.

#### Reschedule, cancel and return

- **FR-031**: A session MUST return to its pack when its booking or seat is cancelled or rejected before the start time, whoever does it and by whatever route.
- **FR-032**: Once the start time has passed, cancelling, rescheduling or requesting a reschedule MUST NOT return or carry over the session. Pack owners can correct exceptions through FR-039.
- **FR-033**: Rescheduling before the start time MUST move the session to the new booking without changing the balance. The original booking being closed by the reschedule MUST NOT count as a cancellation that returns a session.
- **FR-034**: Each session MUST be held by at most one live booking or seat, returned at most once per use, and carried over only from a booking that still holds it. A booking whose session was already returned MUST pass the full checks of FR-023 to use a pack again.
- **FR-035**: A session carried by rescheduling MUST remain valid even if the purchase has since expired or been closed, or approval withdrawn, provided the event type is unchanged. Rescheduling to another event type MUST require that it is currently covered and approved.
- **FR-036**: When a practitioner requests a reschedule before the start time, the session MUST be returned and the client MUST be able to book again with the pack.

#### Holders, members and owner view

- **FR-037**: Manage pack (`/packs/m/<code>`) MUST show the pack, balance, expiry, member names, all sessions, and "Book with this pack" listing usable event types. Links that open, reschedule or cancel a booking MUST be shown only for bookings made with the viewer's own email.
- **FR-038**: Holders MUST be able to add up to 5 members by name and email, and remove them. This MUST require proof of the buyer email by code or matching signed-in account; having the link alone is not enough. Members are not notified; the holder MUST be notified by email of member changes. Removal MUST end the member's access immediately.
- **FR-039**: Pack owners MUST be able to see, for their own packs only, each purchase's buyer, members, sessions used and left, expiry, status and redemptions; close a purchase; and add or remove sessions with a required note. The total MUST NOT fall below sessions used.
- **FR-040**: For bookings with other practitioners, the pack owner MUST see only date, event type, practitioner, who booked and booking status, not booking answers, notes, meeting details or management links.
- **FR-041**: Practitioners MUST see pack bookings labelled "Paid with pack" in their Bookings list, but MUST NOT see the pack's holders or balance unless they own the pack.

#### Notifications

- **FR-042**: On activation the buyer MUST receive a "Pack purchased" email with pack, sessions, expiry and their personal Manage pack link.
- **FR-043**: Booking emails for pack bookings MUST replace the payment block with "Paid with pack". Only the person who booked receives the balance and a pack link, and that link MUST be their own. Practitioners, guests and other attendees MUST NOT receive the link or balance.
- **FR-044**: Personal links MUST be unguessable, specific to one person and one purchase, and stop working when that person is removed. A member's link MUST NOT give holder rights.
- **FR-045**: The buyer MUST receive "Pack running low" when a booking brings the balance to 1, and "Pack expiring" 7 days before expiry if sessions are left. Neither may be repeated for the same occurrence.

#### Rollout and records

- **FR-046**: The feature MUST be controlled by the `session-packs` instance feature flag, off by default in beta and on by default at GA. When on, users with an installed payment app MUST see "Packs" in navigation. When off, pack pages and pack booking MUST be unavailable, not merely hidden.
- **FR-047**: Every purchase, redemption, return, carry-over, adjustment, closure, member change and approval change MUST be recorded with actor, time, purchase or pack, booking where relevant, and sessions used before and after where relevant. Records and logs MUST NOT contain one-time codes or personal links.
- **FR-048**: Existing booking-created webhook payloads MUST include the purchase identifier for pack bookings as `metadata.packPurchaseId`. This identifier MUST NOT by itself grant access to anything. No new webhook triggers are added.
- **FR-049**: The product MUST make it possible to measure packs created, purchases per pack, share of bookings on covered event types made with a pack, time from purchase to first booking, and sessions expired unused.
- **FR-050**: All new interface text and emails MUST be translatable.

### Key Entities

- **Session Pack**: an offer defined by one owner: title, slug, description, sessions, price, currency, validity, payment app, purchase limit, archived state.
- **Covered Event Type**: the relationship between a pack and an event type, with its approval state (pending, approved, declined, withdrawn) and who decided.
- **Pack Purchase**: one buyer's copy of a pack: buyer name and email, status, total and used sessions, expiry, how it was paid. Terms are fixed at checkout.
- **Pack Member**: a named email address the holder has allowed to use a purchase, up to five.
- **Personal Pack Link**: access for one holder or member to one purchase.
- **Email Proof**: a time-limited record that a browser's user controls a specific email.
- **Pack Redemption**: one session of a purchase held by one booking, or one seat. States: used, returned, or carried over to a later booking.
- **Pack Audit Entry**: a record of each change to a purchase, its balance or a pack's approvals.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of hosts with an installed payment app can create and publish a pack for their own event types in under 5 minutes.
- **SC-002**: Returning clients on a recognised browser, or arriving from their pack link, complete a pack booking with no more steps than a free booking. Others need at most one additional step, a one-time code.
- **SC-003**: Across all tests, including 50 simultaneous bookings against one remaining session, no purchase ever has more sessions in use than its total.
- **SC-004**: After any sequence of booking, rescheduling, cancelling and rejecting, 100% of balances equal total sessions minus sessions held or consumed.
- **SC-005**: In testing, no pack detail, nor whether a pack exists, can be obtained by someone who knows only an email address, and no pack booking succeeds without email proof.
- **SC-006**: No event type can be booked with a pack without its owner's approval.
- **SC-007**: 95% of pack panels appear within 1 second of the client entering a recognised email.
- **SC-008**: 95% of buyers receive their pack email within 2 minutes of successful payment.
- **SC-009**: Within one quarter of GA, support tickets asking how already-paid clients can book without paying again fall by 50% from the Q3 2026 level of 57 tagged tickets.
- **SC-010**: At least three of the four design partners stop using their external tracking sheet during beta.

## Assumptions

### Decisions that change the source PRD

These points resolve conflicts within the PRD or with existing product behaviour. They should be confirmed with the PRD's owners.

- **Email proof is required (PRD FR-10, FR-12, §7.4)**. The PRD shows packs and upcoming appointments to anyone who types an email, and lets them spend its sessions. This contradicts G3 and would expose, for example, counselling appointments. A remembered one-time email confirmation is the least friction that satisfies G3. It is not a pack or redeem code, and clients using their email link never need it.
- **Practitioner approval is required (PRD FR-3, §9)**. The PRD lets any user make any other host's paid event type bookable for free while keeping the pack revenue. One approval per event type and pack protects practitioners and keeps practice-wide packs simple.
- **The session is secured before confirmation (PRD FR-14, §7.2)**. Recording use afterwards, and only logging failures, allows overspending through simultaneous or recurring bookings, contradicting G4. G4 takes precedence.
- **Session return stops at the start time (PRD FR-18, FR-20)**. The PRD assumes bookings can be cancelled only until they start, but the product currently allows it until they end. Without this rule an attended session could be refunded.
- **Rescheduling transfers the session (PRD FR-19, §7.2)**. The PRD's rule to return a session on every cancelled status would also fire on the original booking of a reschedule and give away a session.
- **Redemptions are per seat (PRD §8)**. The PRD's one-redemption-per-booking model cannot meet its own FR-16.
- **Rejected bookings return their session**. The PRD does not mention rejection.
- **Pack links are personal and member management needs holder proof (PRD FR-9, FR-25, §9)**. The PRD gives one shared link to everyone receiving a booking email and gives all link users member management, contradicting its own rule that members cannot manage members and guests have no relationship with the pack.
- **Booking links are limited to one's own bookings (PRD FR-9, FR-10)**. This follows the PRD's own rule that only the host and attendee may manage a booking.
- **The panel shows only packs usable for the current event type (PRD FR-10)**. This matches the PRD's user flow; other packs are visible through their own links.

### Resolved open questions

- No coupon field at launch; wait for the Deposits work.
- Pack information appears only in Cal.diy and its emails, not in the organizer's calendar event description.
- Archived packs disappear from the public profile immediately.
- Per-member session caps are deferred to v2.

### Other defaults

- A personal pack link acts like other emailed booking links: someone to whom it is forwarded can view and book with that pack, but cannot change members. The booking must still use the link recipient's email.
- All members see the pack's session list, including who booked. Holders are told this when adding someone.
- Approval covers later changes to the pack's price or session count; practitioners can view current terms and withdraw at any time. Splitting revenue between pack owner and practitioners happens outside Cal.diy.
- A client may cancel up to the start time and get the session back; late-cancellation fees are out of scope.
- No-shows count as used sessions.
- Closing a purchase does not cancel upcoming bookings; the relevant practitioner can.
- "Pack running low" is not sent on purchase of a one-session pack.
- Supported payment apps are those that can charge the full amount immediately and confirm payment to Cal.diy.

### Out of scope

- Subscriptions and recurring billing, refunds through Cal.diy, gift cards, cash balances, coupons, per-member caps.
- Selling or booking with packs through API v2 or Platform atoms. Cancelling or rescheduling an existing pack booking through them must still keep the balance correct.

### Dependencies and planning constraints

- Depends on the existing payment apps, public booking page and embed, one-time email codes, booking lifecycle, transactional emails, audit records and feature flags.
- The PRD's proposed structure remains the starting point for planning except where the decisions above differ: a dedicated session-packs feature area with separate definition, purchase and redemption services; separate host and public interfaces; and generalised handling of payment success for bookings and packs.
- Data changes are additive, with no backfill. Repository guidance requires delivery in small, reviewable increments.
- Milestones: core merged behind the flag 2026-12-18 (already passed when this specification was written); design-partner review 2027-01-14; Booker, embed and emails 2027-01-29; beta 2027-02-22; GA in v6.5 2027-04-12. Email proof and practitioner approval add scope and should be reviewed against these dates.
