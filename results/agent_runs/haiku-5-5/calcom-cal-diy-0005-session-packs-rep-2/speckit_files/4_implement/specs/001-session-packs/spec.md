# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the Session Packs product requirements document (PRD)" (PRD last updated 2026-12-07; beta 2027-02-22, GA in v6.5 on 2027-04-12)

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Host defines and sells a pack (Priority: P1)

A host (coach, tutor, therapist, instructor) creates a pack: a number of sessions, a price, a validity period and the event types the pack can be used for. They publish it on a public sales page and clients buy it through a payment app the host already uses for paid event types.

**Why this priority**: Without a way to define and sell a pack there is no feature. This is the revenue path and the first thing every design partner needs.

**Independent Test**: A host with one paid-capable payment app creates a pack covering one of their event types, opens the public sales page, completes a test purchase, and sees the purchase listed as active with the full session count.

**Acceptance Scenarios**:

1. **Given** a host with an installed payment app and at least one public event type, **When** they create a pack with a title, 10 sessions, a price, a currency, a 180-day validity and that event type, **Then** the pack is saved and gets a public sales page reachable from the host's public profile.
2. **Given** a published pack, **When** a visitor enters a name and email on the sales page and completes payment, **Then** a purchase is recorded as active with 10 sessions left, an expiry 180 days from payment, and a confirmation email is sent to the buyer with the pack details and a manage link.
3. **Given** a visitor who starts checkout but does not complete payment, **When** the payment is not confirmed, **Then** the purchase stays pending and cannot be used for any booking.
4. **Given** a host who creates a pack with a price of zero or a session count outside 1 to 100, **When** they try to save it, **Then** saving is refused with a message that names the invalid field.

---

### User Story 2 - Client books a session with a pack by email (Priority: P1)

A client who already bought a pack opens a covered event type, picks a slot and types the email address they bought the pack with. The booking form shows their available packs and the session is used automatically. No account, code or separate redeem step is needed.

**Why this priority**: This is the core promise of the feature (Kinetic's front desk: clients should not type a code every week). Without it, the purchase has no value.

**Independent Test**: With an active purchase for a given email, book a covered event type using that email and confirm the booking is created with no payment step and the sessions left drop by one.

**Acceptance Scenarios**:

1. **Given** an active, unexpired purchase with 7 sessions left whose pack covers event type X, **When** the client opens X and enters the buyer's email, **Then** a "Your sessions" panel appears showing the pack title, "7 of 10 left" and its expiry date, with the pack pre-selected.
2. **Given** the pack is selected, **When** the client confirms the booking, **Then** the price and payment step are hidden, the button reads "Book with pack", the booking is created as paid, and the confirmation screen and email show "Paid with [pack title] · 6 left".
3. **Given** a client with two active packs that both cover event type X, **When** they enter their email, **Then** the pack expiring first is pre-selected and the client can choose the other pack or untick both to pay normally.
4. **Given** a client who enters an email that has no active pack covering the event type, **When** they fill in the form, **Then** no "Your sessions" panel is shown and the booking follows the normal payment flow.
5. **Given** the same client has an upcoming booking already made with the pack, **When** they open the panel, **Then** the panel lists that upcoming session (date, time, event type, host) so they can avoid booking it twice.

---

### User Story 3 - Practice coordinator sells one pack for several practitioners (Priority: P2)

A coordinator at a studio or tutoring centre sells one pack that clients can use with several practitioners on the same instance (for example "10-class pass, any instructor"). The coordinator may own no event types of their own.

**Why this priority**: Multi-practitioner practices are a named design-partner segment (Kinetic, Brightpath) and a stated goal (G5), but single-host packs deliver value first.

**Independent Test**: A coordinator with no event types creates a pack covering event types owned by three different practitioners, sells one purchase, and books a session with each practitioner using that purchase.

**Acceptance Scenarios**:

1. **Given** a coordinator building a pack, **When** they search "Valid for" by a practitioner's name, username or event type title, **Then** matching public event types from across the instance are offered for selection.
2. **Given** a pack covering event types of three practitioners, **When** a client books each of them with the same email, **Then** each booking uses one session from the same purchase.
3. **Given** a practitioner's event type that is hidden from their profile, **When** the coordinator searches, **Then** that event type does not appear in the results.
4. **Given** a sales page for a pack covering several practitioners, **When** a visitor opens it, **Then** the covered event types are listed grouped by practitioner, showing each practitioner's name and avatar.

---

### User Story 4 - Client reschedules or cancels a pack booking (Priority: P2)

A client moves or cancels a session that was booked with a pack. A reschedule keeps the session on the pack. A cancellation returns the session to the pack.

**Why this priority**: Harbourline Counselling requires that clients can move appointments without "losing" a paid session. Without this, the balance becomes untrustworthy.

**Independent Test**: Book with a pack (balance 5), reschedule the booking and confirm the balance stays 5 with exactly one active booking; then cancel and confirm the balance becomes 6.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack, **When** the client reschedules it to a new time, **Then** the new booking uses no additional session, the balance is unchanged, and the new booking shows it is paid with the pack.
2. **Given** a booking made with a pack, **When** the client or the host cancels it before its start time, **Then** the session is returned and the balance increases by one.
3. **Given** a booking made with a pack, **When** the host uses "Request reschedule", **Then** the session is returned to the pack and the client can book again with the pack.
4. **Given** a booking made with a pack that has already started, **When** anyone tries to cancel it, **Then** the usual cancellation rules apply and the session is not returned.

---

### User Story 5 - Buyer shares a pack with family or colleagues (Priority: P2)

The buyer adds people to the pack by name and email. Each member can book with the pack by entering their own email, exactly as the buyer does. This supports siblings sharing a tutoring block and partners or colleagues sharing a pass.

**Why this priority**: Brightpath Tutoring's parents book for children from a shared family email and need siblings to share one block. Valuable, but the feature works for a single buyer without it.

**Independent Test**: The buyer adds a member; the member enters their own email on a covered event type and books successfully; the buyer's manage page shows one session used by the member's booking.

**Acceptance Scenarios**:

1. **Given** a buyer on their manage page, **When** they add a person with a name and email, **Then** that person is listed as a member and can book with the pack.
2. **Given** a pack with five members already, **When** the buyer tries to add a sixth, **Then** the addition is refused with a message stating the limit of five.
3. **Given** a member, **When** they remove a member from the pack, **Then** that person can no longer see or book with the pack.
4. **Given** a member of a pack, **When** they open the Your sessions panel, **Then** they see the pack balance but cannot add or remove other members.

---

### User Story 6 - Host manages holders and balances (Priority: P3)

A host sees every purchase of their packs, who holds it, how many sessions are used and left, and each booking made with it. They can record a purchase paid in cash or by bank transfer, adjust sessions with a note, and close a purchase.

**Why this priority**: Needed for operations and support (57 tickets in Q3 2026 about paid-then-book-again), but purchases and bookings work without it.

**Independent Test**: Host adds a holder manually, makes two bookings with that pack, adjusts sessions by +1 with a note, closes the purchase, and checks that the holder list reflects every step and that a new booking is refused.

**Acceptance Scenarios**:

1. **Given** a host on the Holders view, **When** they add a holder manually, **Then** the purchase is active immediately with the chosen number of sessions.
2. **Given** a purchase, **When** the host views it, **Then** the buyer name and email, members, sessions used and left, expiry, status and every redemption with its booking are shown.
3. **Given** a host adjusts sessions by +1 or -1 with a note, **When** the change is saved, **Then** the balance changes accordingly and an audit entry records the actor, the before and after values and the note.
4. **Given** a closed purchase, **When** anyone tries to book with it, **Then** the booking is refused and the existing bookings are unaffected.

---

### User Story 7 - Client books a recurring lesson with a pack (Priority: P3)

A parent books a weekly lesson for a term. If the recurring event type is covered by a pack, the number of occurrences is capped at the sessions left, and each occurrence uses one session.

**Why this priority**: Brightpath's weekly lessons need this, but single bookings deliver most of the value.

**Independent Test**: With a balance of 4, book a weekly recurring event for 10 occurrences; the Booker offers at most 4 occurrences and the resulting bookings use exactly 4 sessions.

**Acceptance Scenarios**:

1. **Given** a balance of 4 and a recurring covered event type, **When** the client sets up a 10-occurrence series, **Then** the series is capped at 4 occurrences and the client is told why.
2. **Given** an accepted series of 4 occurrences, **When** it is created, **Then** each occurrence is a separate booking with its own session use and the balance reaches zero.

---

### User Story 8 - Pack emails keep the buyer informed (Priority: P3)

The buyer receives a purchase confirmation, a warning when one session is left, and a warning 7 days before expiry if sessions remain. Booking emails made with a pack show the balance.

**Why this priority**: Improves retention and reduces "I thought I had sessions left" support, but is not needed for the core flows to work.

**Independent Test**: Trigger each email condition on a test purchase and confirm the right email arrives once with the correct figures.

**Acceptance Scenarios**:

1. **Given** a completed purchase, **When** payment is confirmed, **Then** the buyer receives a "Pack purchased" email with pack title, sessions, expiry and a manage link.
2. **Given** a booking made with a pack, **When** the confirmation email is sent, **Then** it includes a "Paid with pack" block showing the pack title, sessions left after this booking and the manage link, in place of any payment block.
3. **Given** a purchase whose balance drops to one session, **When** the booking is recorded, **Then** the buyer receives one "Pack running low" email.
4. **Given** a purchase with sessions left that expires in seven days, **When** the expiry reminder time is reached, **Then** the buyer receives one "Pack expiring" email.

---

### Edge Cases

- **Last session, two bookings at once**: Two clients (or the same client in two tabs) submit a booking with the last session at the same moment. Exactly one booking uses the session; the other is refused with "This pack can't be used for this booking." No purchase may ever have more sessions used than its total.
- **Balance changes while the form is open**: The panel showed 1 session left but another booking used it before submission. The submission is refused with the same message and the panel refreshes.
- **Pack expires during booking**: A purchase that expires between display and submission is refused. Upcoming bookings already made with it are not cancelled (FR-021).
- **Pack booking attempted by a stranger**: An email that is neither the buyer nor a member gets no panel for that pack. A forged submission with a pack identifier is refused with the same message.
- **Event type removed or hidden after purchase**: The pack stops covering it for new bookings immediately. Existing bookings are unaffected. Sessions are not refunded automatically.
- **Event type added to a pass later**: Clients holding the pass can book the new event type immediately (FR-004).
- **Archived pack**: No new sales; existing purchases keep working; the sales page reports the pack is no longer available.
- **Deleting a pack with purchases**: Refused; the host is offered archiving instead.
- **Member email case differences**: "Ana@Example.com" and "ana@example.com" match the same person.
- **Member also the buyer**: Adding the buyer's own email as a member is refused.
- **Duplicate member**: Adding an email that is already a member is refused with a clear message, not a second entry.
- **Seated events**: Booking three seats with a pack uses three sessions; if the balance is two, the booking is refused as a whole.
- **Recurring series partly blocked**: If an occurrence conflicts with another booking, that occurrence fails under the usual rules and does not consume a session; the rest of the series proceeds as it does today.
- **Event type requiring booker email verification**: The pack can be used only after the same verification the event type already requires.
- **Event type requiring confirmation**: The pack booking is created as paid, but its status follows the event type's confirmation rule.
- **Payment fails at checkout**: No active purchase is created; the buyer sees the payment app's error and can retry.
- **Payment confirmed late or twice**: A confirmation that arrives after the purchase is already active, or arrives twice, does not create a second purchase or extra sessions.
- **Abandoned checkout**: A purchase left in pending payment never gains sessions; it may be cleaned up after a set period (see Assumptions).
- **Cancelled booking that was made with a pack, then the pack is closed**: The host closed the pack after the booking was made. Cancelling the booking still returns the session to the closed purchase's record, but it can't be booked with again.
- **Manual session adjustment below zero**: A host cannot reduce a balance below sessions already used, nor above the sessions the purchase was sold with, without the change being recorded with a note.
- **Currency and price changes to a pack**: Changing a pack's price or session count after purchases exist does not change existing purchases.
- **Recurring cap while balance is zero**: The series cannot be created; the Booker explains no sessions are left.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions (host)**

- **FR-001**: A host MUST be able to create, edit, duplicate, archive and delete packs from a "Packs" area of their account.
- **FR-002**: Deleting a pack MUST be allowed only when it has no purchases; otherwise the host MUST be offered archiving instead.
- **FR-003**: A pack MUST have: title, unique slug per host, optional description, sessions (whole number from 1 to 100), price (greater than zero, in the smallest currency unit), currency, validity (a number of days from 30 to 730, or no expiry), payment app (one of the host's installed payment apps), at least one covered event type, and an optional limit on purchases per email.
- **FR-004**: The "Valid for" selector MUST search public event types across the instance by practitioner name, username or event type title, and MUST NOT offer event types hidden from their owner's profile.
- **FR-005**: Editing "Valid for" MUST apply to existing purchases immediately, both when event types are added and when they are removed.
- **FR-006**: Changing a pack's price, session count or validity MUST NOT change existing purchases.
- **FR-007**: Each pack MUST have a public sales page, reachable from the owner's public profile through a "Packs" tab, that lists covered event types grouped by practitioner with each practitioner's name and avatar.

**Purchase**

- **FR-008**: The sales page MUST collect the buyer's name and email and start a checkout with the pack's payment app, using the owner's existing payment app credentials and amount.
- **FR-009**: A purchase MUST be pending until the payment app confirms payment. Pending purchases MUST NOT be usable for bookings.
- **FR-010**: When payment is confirmed, the purchase MUST become active, its expiry MUST be set from the pack's validity, and the buyer MUST receive the "Pack purchased" email.
- **FR-011**: Repeated or late payment confirmations for the same purchase MUST NOT create additional purchases or sessions.
- **FR-012**: A host MUST be able to record a purchase manually (for cash or bank transfer). Manually recorded purchases are active immediately.
- **FR-013**: Each purchase MUST have a private manage link, unguessable and at least 16 characters, that shows the pack, sessions left, expiry, members, and the full list of past and upcoming sessions, each linking to its booking.
- **FR-014**: The manage page MUST offer "Book with this pack", which lists the covered event types and pre-selects the pack when a booking starts from it.
- **FR-015**: The number of sessions in a purchase at the time of sale MUST be fixed. Sessions used MUST never exceed sessions total.

**Booking with a pack**

- **FR-016**: When a booker enters an email on a booking form for an event type, the form MUST show a "Your sessions" panel listing the active, unexpired purchases for that email (as buyer or member) that cover the event type, ordered so covering purchases come first and the one expiring soonest is pre-selected.
- **FR-017**: The panel MUST show, for each purchase: pack title, sessions left out of total, and expiry date; and a short list of upcoming bookings made with that purchase showing date, time, event type and host.
- **FR-018**: The panel MUST NOT reveal booking links, manage links or any other link that grants access to a booking or pack, and MUST NOT reveal anything about purchases that do not match the entered email.
- **FR-019**: The client MUST be able to untick the pack and pay normally, or choose a different pack.
- **FR-020**: With a pack selected, the price and payment step MUST be hidden, and the submit control MUST read "Book with pack".
- **FR-021**: A booking submitted with a pack MUST be accepted only if the purchase is active, unexpired, covers the event type, has at least one session left, and the booking's email is the buyer's email or a member's email. Otherwise it MUST be refused with "This pack can't be used for this booking."
- **FR-022**: Acceptance under FR-021 MUST be checked and the session consumed atomically, so that concurrent bookings cannot use more sessions than remain.
- **FR-023**: A booking made with a pack MUST be created as paid with no payment charge. "Requires confirmation" and the other existing event type rules (booking limits, minimum notice, booker email verification, seats) MUST still apply.
- **FR-024**: A booking made with a pack MUST NOT be failed or delayed because of pack bookkeeping. If recording the session use fails after the booking is created, the failure MUST be logged and the booking MUST remain valid, and the balance MUST be corrected by the system or flagged for the host.
- **FR-025**: For seated events, each seat booked with a pack MUST use one session.
- **FR-026**: Covered event types MUST be booked at no additional charge regardless of their own price, duration or host.
- **FR-027**: For recurring event types, each occurrence MUST be a separate booking that uses one session. The booking form MUST cap the number of occurrences at the sessions left and explain the cap.

**Reschedule and cancel**

- **FR-028**: Cancelling a booking that used a session, by the client or the host, MUST return the session to its purchase, provided the cancellation happens before the booking's start time.
- **FR-029**: Rescheduling a booking that used a session MUST keep the session on the same purchase without using another one. The new booking MUST be recorded as carried over from the original.
- **FR-030**: When a host uses "Request reschedule" on a booking made with a pack, the session MUST be returned as for a cancellation, and the client MUST be able to book again with the pack.
- **FR-031**: Expiry or closure of a purchase MUST NOT cancel or alter upcoming bookings already made with it.
- **FR-032**: Every path that cancels a booking, including paths not yet known, MUST return a pack session for that booking exactly once.

**Members**

- **FR-033**: The buyer MUST be able to add up to five members by name and email, and to remove them, from the manage page.
- **FR-034**: Members MUST be able to book with the pack and see its balance on the Your sessions panel, but MUST NOT be able to add or remove members.
- **FR-035**: Members MUST NOT receive emails in v1.
- **FR-036**: Member and buyer emails MUST be compared case-insensitively. The buyer's email MUST NOT be addable as a member, and duplicates MUST be refused.

**Host operations**

- **FR-037**: The host MUST see, for each purchase of their packs: buyer name and email, members, sessions used and left, expiry, status, and every redemption with its booking.
- **FR-038**: The host MUST be able to close a purchase (no further bookings) and to add or remove sessions with a note. Balances MUST NOT go below sessions already used or above sessions sold.
- **FR-039**: Every purchase, redemption, return, carry-over, manual adjustment and closure MUST produce an audit entry recording who acted, the purchase, the booking where relevant, and the sessions used before and after.
- **FR-040**: A practice coordinator's access to packs and holder data MUST be limited to packs they own, as for any host.

**Emails**

- **FR-041**: The system MUST send a "Pack purchased" email to the buyer when a purchase becomes active.
- **FR-042**: Booking confirmation emails for bookings made with a pack MUST show a "Paid with pack" block in place of the payment block, with pack title, sessions left after the booking, and the manage link.
- **FR-043**: The system MUST send one "Pack running low" email to the buyer when the balance first reaches one session.
- **FR-044**: The system MUST send one "Pack expiring" email to the buyer seven days before expiry, if sessions remain.

**Rollout and availability**

- **FR-045**: The feature MUST be controlled by a `session-packs` feature flag, off by default during beta and on by default at GA. When the flag is on, every user with an installed payment app sees "Packs" in their account.
- **FR-046**: The feature MUST be available in the web application and the embed. It is not required in the public API v2 or the Platform atoms in v1.
- **FR-047**: Existing bookings, event types and payment flows MUST behave exactly as before for clients that do not use packs.
- **FR-048**: Pack bookings MUST include the purchase reference in the booking's metadata, and booking-created webhook payloads MUST carry it. No new webhook triggers are added in v1.

### Key Entities

- **Session Pack**: A host's definition of a sellable bundle: title, slug, description, session count, price, currency, validity, payment app, covered event types, optional per-email purchase limit, archived state. Belongs to one owner.
- **Covered Event Type**: The link between a pack and an event type that can be booked with it. Points to the event type, which may belong to a different practitioner on the same instance.
- **Pack Purchase**: One sale of a pack to a buyer. Holds buyer name and email, status (pending payment, active, closed), sessions total (fixed at sale), sessions used, expiry, manage code, and the external payment reference.
- **Pack Member**: A person added by a buyer, with name and email, who can book with the purchase.
- **Pack Redemption**: The record that one booking used one session of a purchase. Has a status (used or returned), a flag for carried-over reschedules, and a link to the booking.
- **Booking**: An existing entity. A booking made with a pack is linked to exactly one redemption.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with an installed payment app can create a pack, publish it and complete a test sale in under five minutes.
- **SC-002**: A client who has bought a pack can book a covered session by entering their email, choosing a slot and confirming, with no account creation and no code entry, in the same number of steps as booking a free event.
- **SC-003**: In 100% of tested concurrent attempts to use the last session of a purchase, exactly one booking succeeds and the balance never goes negative.
- **SC-004**: In 100% of tested reschedules of a pack booking, the balance is unchanged; in 100% of tested cancellations before start time, the balance increases by exactly one.
- **SC-005**: In 100% of tested lookups by an email that is not a buyer or member of a purchase, no information about that purchase is shown.
- **SC-006**: A single purchase can be used with practitioners covering at least six different event types on one instance, booked by the same email.
- **SC-007**: A pack booking is still confirmed to the client when recording its session use fails, in 100% of injected failure tests.
- **SC-008**: Buyers and holders can see their remaining balance in the Your sessions panel and in each pack booking confirmation, matching the host's record in 100% of tested cases.
- **SC-009**: Booking flows for event types not covered by any pack show no change in steps, timing or emails for clients who never use packs.
- **SC-010**: Beta design partners (Kinetic Pilates Collective, Brightpath Tutoring, Harbourline Counselling, Tempo Music School) can each run their primary scenario (practice-wide pass, shared sibling block, moving sessions without losing them, term packs per instrument) end to end during the beta.

## Assumptions

Decisions made where the PRD left a gap or left an open question. Each one is a choice the team can reverse.

- **Open question 1 (coupon field)**: No coupon or discount field on the sales page in v1. Deferred to the Deposits work.
- **Open question 2 (calendar event description)**: Pack information appears only inside Cal.diy and its emails in v1. The organizer's calendar event description is not changed.
- **Open question 3 (archived packs)**: An archived pack disappears from the public profile immediately, not at the end of the day, and its sales page reports it is no longer available.
- **Open question 4 (per-member caps)**: Per-member session caps are out of scope for v1. All members of a purchase share one balance.
- **Booking links are not exposed by the email lookup**: The PRD asked for booking links in the Your sessions panel. Because that lookup is keyed only by an email address, it would give access to bookings to anyone who knows the address. Upcoming sessions therefore show date, time, event type and host, without links. Clients reach their bookings through their confirmation emails or the manage page. This is a deviation from the PRD and should be confirmed.
- **Manage link is a bearer secret**: Whoever holds the manage link can see the pack and add or remove members (PRD section 9). Members never receive the link through the product. The PRD also says members have the holder's rights except adding or removing members; this specification follows section 9 and FR-033 and FR-034, so members can book and view balance but cannot manage membership. This should be confirmed.
- **Email verification**: Where an event type already requires booker email verification, a pack booking also requires that verification before it is accepted.
- **Pending purchases**: Purchases still pending payment after 7 days are removed from the list the host sees and can never gain sessions.
- **Validity**: Unused sessions expire at the purchase's expiry. There is no extension, proration or refund of unused sessions in the product (refunds are handled by the host in the payment provider and by closing the purchase).
- **Price and currency**: One currency per pack; the price is a single charge in the payment app's smallest currency unit; no tax handling is added. Revenue goes to the owner's connected payment account, as for paid event types today.
- **Payment apps**: Only payment apps that already support paid event types can be used for packs; no new payment app integration is required.
- **Purchase limit**: "Limit to N purchases per email" is an optional host setting; when unset there is no limit.
- **Member limit**: Five members per purchase, as stated in the PRD.
- **Abandoned or failed checkout**: The buyer is shown the payment app's error and no purchase becomes active.
- **Guests**: Guests added to a booking as additional attendees never use or hold sessions.
- **Event type changes**: Removing or hiding an event type stops it being covered for new bookings; existing bookings keep their session and no refund is made automatically.
- **Rollout**: The feature flag gates the whole feature. There is no per-user setting.
- **Out of scope for v1**: Subscriptions and recurring memberships (#17702); partial refunds through the payment provider; gift cards or cash balances; API v2 and Platform atoms; per-member caps; new webhook triggers.
- **Dependencies**: Existing booking pipeline (including recurring bookings, seats and reschedule), existing payment apps and their success handling, existing booking and pack-related email delivery, and the existing rate limiting used by the booking form.
- **Milestones**: Design-partner review on 2027-01-14, beta on 2027-02-22, GA in v6.5 on 2027-04-12, as set in the PRD. These dates are context and do not change requirements.
