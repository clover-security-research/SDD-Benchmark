# Feature Specification: Session Packs — sell sessions in bundles

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for Session Packs as described in the PRD 'Session Packs — sell sessions in bundles' (Payments & Monetization, approved for build, beta 2027-02-22, GA v6.5 2027-04-12): hosts define a pack (number of sessions, price, validity, covered event types), sell it from a public page through an installed payment app, and clients spend sessions from it when they book, identified by email, with no account or code."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates and sells a pack (Priority: P1)

A host (coach, tutor, therapist, instructor) opens **Packs**, creates a pack ("10-class pass": 10 sessions, a price, a validity period, one of their installed payment apps, and the event types it covers), and publishes it. A client opens the pack's public sales page, enters their name and email, pays through the host's payment app, and receives a **Pack purchased** email with the pack's details and a private **Manage pack** link.

**Why this priority**: Nothing else in the feature works without a pack that has been sold. This alone already replaces the spreadsheet-plus-payment-link workflow hosts use today.

**Independent Test**: With the feature enabled and a payment app installed, create a pack, open its sales page in a private window, complete a test payment, and verify that the purchase shows as active in **Packs → Holders** and the buyer receives the confirmation email.

**Acceptance Scenarios**:

1. **Given** a host with at least one installed payment app, **When** they create a pack with a title, 10 sessions, a price above zero, a currency, a 180-day validity, that payment app, and at least one covered event type, **Then** the pack is saved, has a public sales page under the host's public URL, and a "Packs" tab appears on the host's public profile.
2. **Given** a published pack, **When** a client submits name and email on the sales page and the payment provider confirms the payment, **Then** a purchase is recorded as active with 10 sessions, an expiry 180 days after the payment confirmation, and the buyer receives the **Pack purchased** email with the Manage pack link.
3. **Given** a client who starts checkout but abandons the payment, **When** the payment provider never confirms payment, **Then** no usable pack exists for that client and the pending purchase never grants sessions.
4. **Given** a client returns to the "Pack purchased" screen without a confirmed payment (e.g. by editing the return URL), **When** the screen loads, **Then** the purchase stays pending and no sessions are granted.
5. **Given** a host with no installed payment app, **When** they open **Packs**, **Then** **Packs** is not shown in their navigation, and pack creation is refused if reached directly, with a message that a payment app is required.
6. **Given** a pack with "Limit to 1 purchase per email", **When** the same email tries to buy it a second time, **Then** checkout is refused with a clear message.

---

### User Story 2 - Client books a session with their pack (Priority: P1)

A pack holder opens a covered event type, picks a slot and fills in the booking form. After proving they control the email they entered, the Booker shows a **Your sessions** panel with the packs for that email that cover this event type (e.g. "10-class pass — 7 of 10 left, valid until 12 May 2027"), pre-selects the pack that expires first, hides price and payment, and the button reads **Book with pack**. On confirmation, the booking is created without payment, one session is used, and the confirmation screen and emails show "Paid with 10-class pass · 6 left".

**Why this priority**: This is the core value: clients who already paid can book without paying again, without codes or accounts. Together with Story 1 it forms the MVP.

**Independent Test**: With an active purchase for `client@example.com`, open a covered paid event type, enter that email, complete email verification, book, and verify the booking is confirmed without a payment step and the pack's remaining count drops by one.

**Acceptance Scenarios**:

1. **Given** an active, unexpired purchase with sessions left that covers the event type, **When** the buyer enters their email and completes email verification, **Then** the **Your sessions** panel lists that purchase with title, owner name, sessions left of total, expiry, and the pack's upcoming sessions, and **Use a session from this pack** is checked.
2. **Given** several eligible purchases for the email, **When** the panel loads, **Then** the purchase that expires first is pre-selected (purchases without expiry come last), and the client can pick another or untick to pay normally.
3. **Given** a pack is selected, **When** the client confirms, **Then** the booking is created with no payment collected, it is marked as paid by the pack, one session is consumed, and the confirmation screen and booking emails show the pack title and the sessions left after this booking.
4. **Given** the event type requires confirmation, **When** the client books with a pack, **Then** the booking is created as pending confirmation as usual and the session is held for it; if the host rejects it, the session goes back to the pack.
5. **Given** the client unticks the pack, **When** they continue, **Then** the normal price and payment step are shown and no session is used.
6. **Given** a purchase that is closed, expired, out of sessions, does not cover this event type, or does not belong to the entered email, **When** a booking is submitted naming that purchase, **Then** the booking is refused with "This pack can't be used for this booking." and no booking or payment is created.
7. **Given** an email that has not been verified in this booking flow, **When** it is entered in the Booker, **Then** no information about whether packs exist for that email is shown, and a booking that names a purchase is refused.
8. **Given** a purchase with 1 session left, **When** two bookings using it are submitted at the same moment, **Then** at most one succeeds with the pack; the other is refused with the pack error and no session count ever exceeds the total.
9. **Given** a client who arrives from **Book with this pack** on their Manage pack page, **When** they book with the buyer's email, **Then** the pack is pre-selected and they are not asked for a separate email verification code (the private Manage pack link already proves ownership).
10. **Given** the event type normally costs more than the pack's per-session price, belongs to another covered host, or has a different duration, **When** booked with the pack, **Then** no additional charge applies.

---

### User Story 3 - Client reschedules or cancels a pack booking (Priority: P1)

A client opens their booking page from the booking email (or from **Your sessions**) and reschedules or cancels exactly as today. A rescheduled booking keeps its session without using another; a cancelled booking gives its session back.

**Why this priority**: Harbourline's main requirement and goal G6. Without fair handling, clients lose paid sessions or hosts give away free ones, which makes the balance untrustworthy.

**Independent Test**: Book with a pack (7 → 6 left), reschedule the booking (still 6 left), then cancel it (back to 7 left); check that the holder view shows one session history entry moving across both bookings and then returned.

**Acceptance Scenarios**:

1. **Given** a booking that used a session, **When** the client or the host reschedules it, **Then** the new booking is marked paid by the same pack, the remaining count does not change, and the session is attached to the new booking rather than the old one.
2. **Given** a booking that used a session, **When** the client or the host cancels it (up to its start time, as today), **Then** exactly one session goes back to the pack.
3. **Given** a booking that was rescheduled (old booking closed as part of the reschedule), **When** the reschedule completes, **Then** the closing of the old booking does **not** return a session; only the session's move to the new booking is recorded.
4. **Given** a rescheduled pack booking, **When** it is later cancelled, **Then** exactly one session goes back to the pack (not zero, not two).
5. **Given** a host uses **Request reschedule** on a pack booking, **When** the request is sent, **Then** the session goes back to the pack and the client can book again with the pack.
6. **Given** a pack has expired or been closed after a booking was made, **When** the client reschedules that booking, **Then** the reschedule is allowed and keeps the session (expiry/closure only stops new bookings).
7. **Given** a pack booking is cancelled through any other system path (host removes it, a calendar or integration cancels it, account clean-up cancels it), **When** the booking ends up cancelled or rejected outside of a reschedule, **Then** its session goes back to the pack.

---

### User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

Inês, Kinetic's front-desk coordinator, creates "10-class pass, any instructor". In **Valid for** she searches by instructor name, username or event type title across the instance and adds each instructor's "Mat Pilates 55 min" event type. Each instructor approves including their event type. Clients buy from Inês's sales page and book with any of the six instructors; instructors see those bookings in their own Bookings list labelled "Paid with pack".

**Why this priority**: Goal G5 and the top request of two design partners, but it builds on Stories 1–3, which already deliver value to single-practitioner hosts.

**Independent Test**: As user A, add user B's public event type to a pack; verify it is not usable until B approves; after B approves, buy the pack and book B's event type with it; verify B sees the booking labelled "Paid with pack" and A sees it in the holder view.

**Acceptance Scenarios**:

1. **Given** a coordinator editing a pack, **When** they search **Valid for** by host name, username or event type title, **Then** results include public event types (not hidden from their host's profile) from across the instance, grouped by host.
2. **Given** the coordinator adds an event type owned by another host, **When** they save, **Then** that event type is shown as "Awaiting approval" on the pack, the other host is notified in-app and by email, and the pack cannot be used for that event type until the host approves.
3. **Given** an instructor approves a pending inclusion, **When** any existing or new holder books that event type, **Then** the pack can be used for it (applies immediately to existing purchases).
4. **Given** an instructor declines or later withdraws their event type, **When** a holder tries to book it with the pack, **Then** the pack is not offered and is refused; bookings already made keep their session and remain valid.
5. **Given** a team event type, **When** it is added to a pack, **Then** approval is given by an admin or owner of that team (or is automatic if the pack owner is one).
6. **Given** the sales page of a multi-host pack, **When** a client opens it, **Then** it lists the approved covered event types grouped by host, with each host's name and avatar.
7. **Given** an instructor whose event type is covered, **When** they view a pack booking, **Then** they can confirm, reschedule or cancel it like any other booking, but they cannot see the pack's holder list.

---

### User Story 5 - Holder shares a pack with family or colleagues (Priority: P2)

From **Manage pack**, the holder clicks **Add person** and enters a name and email (a sibling, a partner, a colleague). That person can then book covered event types with the pack using their own email, exactly as in Story 2.

**Why this priority**: Brightpath's siblings-share-one-block need. Valuable but not required for the basic buy-and-book flow.

**Independent Test**: Add `kid@example.com` to a purchase from its Manage pack page, then book a covered event type with that email after verification and verify the shared balance drops by one.

**Acceptance Scenarios**:

1. **Given** the Manage pack page, **When** the holder adds a person with a name and a valid email, **Then** that person is listed as a member and can book with the pack (after verifying their email in the Booker).
2. **Given** a purchase with 5 members, **When** the holder tries to add a sixth, **Then** it is refused with a message stating the limit of 5.
3. **Given** a member is removed, **When** they try to book with the pack, **Then** the pack is no longer offered or accepted; bookings they already made remain valid and keep their session.
4. **Given** a member is added, **Then** no email is sent to the member.
5. **Given** a member books with the pack, **When** they receive booking emails, **Then** the emails show the pack title and sessions left but do **not** include the Manage pack link (members cannot add or remove members).
6. **Given** the Manage pack page, **When** the holder views it, **Then** it shows the pack, sessions left, expiry, members, all past and upcoming sessions (with who booked each), links to the booking pages, and **Book with this pack** listing the covered event types.

---

### User Story 6 - Host manages holders (Priority: P2)

In **Packs → Holders**, a host sees every purchase of their packs: buyer name and email, members, sessions used and left, expiry, status and every session's booking. They can add a holder manually for cash or bank-transfer sales, close a purchase (e.g. after refunding it in their provider dashboard), and add or remove sessions with a note.

**Why this priority**: Needed for real operations (cash sales, refunds, corrections) but the feature is usable for online sales without it.

**Independent Test**: Add a manual holder; verify they can book immediately; remove 2 sessions with a note; close the purchase; verify further bookings are refused and the audit history shows each action.

**Acceptance Scenarios**:

1. **Given** a pack, **When** the host adds a holder manually with name and email, **Then** an active purchase is created immediately without payment, and the buyer receives the **Pack purchased** email.
2. **Given** an active purchase, **When** the host closes it, **Then** no new bookings can use it; already-booked sessions stay valid.
3. **Given** a purchase with 4 sessions in use, **When** the host tries to reduce its total below 4, **Then** the adjustment is refused; adjustments within range are applied and recorded with the note, the host, and before/after values.
4. **Given** a pack with no purchases, **When** the host deletes it, **Then** it is deleted; **Given** a pack with purchases, **Then** delete is not offered, archive is, and archiving stops new sales immediately (removed from the public profile and sales page) while existing purchases keep working.
5. **Given** a host duplicates a pack, **Then** a new unpublished copy is created with a new slug and no purchases; its covered event types owned by other hosts require approval again.

---

### User Story 7 - Recurring and seated bookings with a pack (Priority: P3)

A Brightpath parent books a weekly lesson for a term on a recurring event type. The Booker limits occurrences to the sessions left, and each occurrence uses one session. On seated events, each seat booked with a pack uses one session.

**Why this priority**: Important to two partners, but an extension of Story 2's core flow.

**Independent Test**: With 5 sessions left, book a weekly recurring event type: the Booker allows at most 5 occurrences; after booking, 0 left. On a seated event, book one seat with the pack and verify 1 session is used.

**Acceptance Scenarios**:

1. **Given** 5 sessions left, **When** the client books a recurring event type with the pack, **Then** the occurrence count cannot exceed 5 and each occurrence consumes one session.
2. **Given** the sessions left change between page load and submit so fewer remain than requested occurrences, **When** the series is submitted, **Then** the whole series is refused with the pack error (no partial series is silently created on the pack).
3. **Given** a seated event, **When** a client books a seat with the pack, **Then** one session is used for that seat; cancelling that seat returns it without affecting other seats.
4. **Given** one occurrence of a recurring pack series is cancelled, **Then** only that occurrence's session goes back.

---

### User Story 8 - Pack notifications (Priority: P3)

The buyer is kept informed by email: **Pack purchased**, "Paid with pack" details in each booking email, **Pack running low** when 1 session is left, and **Pack expiring** 7 days before expiry while sessions remain.

**Why this priority**: Improves trust and reduces support questions, but booking works without it.

**Independent Test**: Use sessions until 1 is left and verify one **Pack running low** email; set an expiry 7 days ahead with sessions left and verify one **Pack expiring** email.

**Acceptance Scenarios**:

1. **Given** a booking reduces the remaining sessions to exactly 1, **Then** the buyer receives one **Pack running low** email (not again if the count returns to 1 after a cancellation and drops again within the same purchase).
2. **Given** a purchase expiring in 7 days with sessions left, **Then** the buyer receives one **Pack expiring** email; no email if 0 sessions are left or the purchase is closed.
3. **Given** a pack booking, **Then** the attendee and organizer booking emails show a "Paid with pack" block in place of the payment block; the Manage pack link appears only in emails addressed to the buyer.

---

### Edge Cases

- **Someone else's email**: A person types another client's email into the Booker. They see nothing pack-related and cannot book with that pack, because pack details and pack use require proving control of the email (or holding the private Manage pack link).
- **Guests**: Additional guests on a pack booking receive normal booking emails without balance details or the Manage pack link and gain no access to the pack.
- **Simultaneous use**: Two members book the last session at the same moment — only one succeeds with the pack.
- **Booking creation fails after the pack is accepted** (slot taken, calendar error): the session is released; the pack never loses a session for a booking that does not exist.
- **Pack bookkeeping problem after the booking is created**: the booking stands for the client; the problem is logged and surfaced to the pack owner for correction, and the remaining count shown to clients never goes above what was paid for.
- **Reschedule vs. cancel**: the old booking being closed by a reschedule must not return a session; double counting in either direction is a defect.
- **Request reschedule after expiry**: if the pack has expired by the time the client rebooks, the returned session cannot be used; the host can extend or adjust manually (documented in host help).
- **Rejected or unconfirmed bookings**: a pending-confirmation booking holds a session; rejection returns it.
- **Covered event type deleted or made hidden**: it stops being bookable with the pack; existing bookings are unaffected.
- **Event type hidden after approval**: it remains covered (approval is about consent, search visibility is about discovery); hosts can withdraw it.
- **Payment app uninstalled by the pack owner**: the pack stops selling (sales page shows "not available"); existing purchases keep working.
- **Pack owner deletes their account**: their packs and purchases are removed; upcoming bookings already made stay as bookings. Account deletion warns the owner if active purchases exist.
- **Duplicate payment confirmations** from the provider: processed once; the purchase is activated once and one email is sent.
- **Payment amount/currency mismatch** with the pack price: the purchase is not activated and is flagged for the owner.
- **Email casing and whitespace**: `Ana@Example.com ` and `ana@example.com` are the same person for buying, membership and booking.
- **Buyer adds themselves or a duplicate as a member**: refused as already on the pack.
- **Feature flag turned off**: packs pages, sales pages and the Booker panel disappear; bookings with a pack are refused; existing pack bookings remain valid and can still be rescheduled or cancelled with session handling.
- **Guessing Manage pack codes or flooding lookups**: attempts are rate limited; codes are long and random.
- **Pending purchases never paid**: they expire after 24 hours and do not count toward the per-email purchase limit.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions (host)**

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete packs from a **Packs** area in the app navigation, visible to users with at least one installed payment app when the feature is enabled.
- **FR-002**: A pack MUST have: title, slug (unique per owner), optional description, number of sessions (1–100), price (> 0, in the currency's smallest unit), currency, validity (30–730 days from activation, or no expiry), one of the owner's installed payment apps, at least one covered event type, and an optional limit of N purchases per email.
- **FR-003**: Deleting a pack MUST only be possible while it has no purchases; otherwise the pack can be archived. Archiving MUST stop new sales immediately and remove it from the owner's public profile, while existing purchases keep working.
- **FR-004**: The **Valid for** picker MUST search event types across the instance by host name, username or event type title, and MUST only return event types that are not hidden from their host's profile.
- **FR-005**: Event types owned by the pack owner (or by a team where the pack owner is an admin/owner) MUST be covered as soon as they are saved. Any other event type MUST stay "awaiting approval" and MUST NOT be usable with the pack until its host (or, for team event types, a team admin/owner) approves. Hosts MUST be able to decline or later withdraw their event type from any pack.
- **FR-006**: Changes to covered event types (additions once approved, removals, withdrawals) MUST apply immediately to existing purchases for new bookings, and MUST NOT affect bookings already made.
- **FR-007**: Each published, non-archived pack MUST have a public sales page under the owner's public URL showing title, description, sessions, price, validity, and approved covered event types grouped by host with each host's name and avatar; the owner's public profile MUST show a "Packs" tab when they have at least one such pack.

**Purchase**

- **FR-008**: The sales page MUST collect the buyer's name and email and start checkout through the pack's payment app using the owner's existing payment app account, creating a purchase in a pending-payment state.
- **FR-009**: A purchase MUST become active only when the payment provider confirms a successful payment for the exact pack price and currency, processed once per payment. On activation the expiry MUST be set from the validity, the session total MUST be copied from the pack (later pack edits do not change it), and the **Pack purchased** email MUST be sent to the buyer.
- **FR-010**: Pending purchases MUST never grant sessions and MUST lapse after 24 hours without payment confirmation.
- **FR-011**: The per-email purchase limit, when set, MUST count active and closed purchases for that email (case-insensitive) and refuse checkout above the limit.
- **FR-012**: Pack owners MUST be able to add a holder manually (name, email), creating an active purchase immediately without payment and sending the **Pack purchased** email.
- **FR-013**: Each purchase MUST have a private, long, random manage code. The **Manage pack** page reached with it MUST show the pack, sessions left, expiry, members, all past and upcoming sessions with who booked each and links to their booking pages, and **Book with this pack** listing covered event types; booking from there MUST pre-select the pack.
- **FR-014**: The Manage pack link MUST only be sent to the buyer's email.

**Booking with a pack**

- **FR-015**: Before showing any pack information for an email in the Booker (including in embeds), the system MUST confirm the booker controls that email, by a one-time code sent to the email (reusing the instance's existing booker email verification), unless the booker arrived through **Book with this pack** from the Manage pack page or is signed in with that verified email. Without that confirmation, the Booker MUST NOT reveal whether packs exist for the email.
- **FR-016**: After confirmation, the **Your sessions** panel MUST list the active, unexpired purchases with sessions left where the email is the buyer's or a member's, those covering the current event type first, each with pack title, owner name, sessions total and used, expiry, and the pack's upcoming sessions (start time, event type, host). Booking-page links MUST only be shown for bookings where the confirmed email is the attendee.
- **FR-017**: If at least one listed purchase covers the event type, the Booker MUST pre-select the one expiring first, hide price and payment, and label the submit button **Book with pack**; the client MUST be able to untick it or pick another.
- **FR-018**: When a booking is submitted with a pack, the system MUST accept it only if: the purchase is active, unexpired, covers the event type (approved coverage), has a session left, the booking's email is the buyer's or a member's, and the email ownership confirmation of FR-015 is valid for that submission. Otherwise it MUST refuse the booking with "This pack can't be used for this booking."
- **FR-019**: A booking made with a pack MUST collect no payment, MUST be recorded as paid, and MUST record which purchase paid for it (visible to the booking's host as "Paid with pack" and included in existing booking-created webhook data as the purchase identifier). All other event type rules (requires confirmation, booking limits, minimum notice, seats, booker email verification) MUST still apply.
- **FR-020**: Accepting a pack for a booking and consuming its session MUST be a single all-or-nothing step: the number of sessions in use MUST never exceed the purchase's total, including under simultaneous bookings, and a session MUST be released if the booking is not ultimately created.
- **FR-021**: Each recurring occurrence MUST consume one session; the Booker MUST cap occurrences at the sessions left; a recurring series MUST be accepted only if sessions exist for every occurrence, otherwise the whole series is refused with the pack error.
- **FR-022**: Each seat booked with a pack MUST consume one session, tracked per seat.
- **FR-023**: The pack price MUST be the only charge; covered event types MUST be bookable with the pack regardless of their own price, duration or host.

**Reschedule and cancel**

- **FR-024**: At all times, each consumed session MUST be attached to exactly one live booking (or seat), and "sessions used" MUST equal the number of such attachments plus manual adjustments.
- **FR-025**: Rescheduling a pack booking (by client or host) MUST move its session to the new booking without consuming another, and the new booking MUST be recorded as paid by the same pack. The old booking's closure as part of a reschedule MUST NOT return a session. Reschedule MUST be allowed even if the purchase has since expired or been closed.
- **FR-026**: Cancelling or rejecting a pack booking (or seat), by the client, the host, **Request reschedule**, or any other system path, MUST return exactly one session to the purchase, at most once per session.
- **FR-027**: Expiry or closure of a purchase MUST NOT affect bookings already made with it.

**Holders and members**

- **FR-028**: Through the Manage pack page, the buyer MUST be able to add up to 5 members (name, email) and remove them. Members MUST NOT be emailed on being added. Members MUST be able to book with the pack exactly like the buyer, but MUST NOT be able to add or remove members.
- **FR-029**: **Packs → Holders** MUST list, for the owner's packs only, each purchase's buyer name and email, members, sessions used and left, expiry, status, and each session with its booking's date, event type, host and status.
- **FR-030**: Owners MUST be able to close a purchase (no further bookings) and to add or remove sessions with a mandatory note; removals MUST NOT reduce the total below sessions currently in use.
- **FR-031**: Only the pack's owner MUST be able to see or act on its definition and holders; hosts of covered event types MUST see pack bookings like any other booking but MUST NOT see holder lists.

**Emails**

- **FR-032**: The system MUST send a **Pack purchased** email to the buyer with pack, sessions, expiry and the Manage pack link.
- **FR-033**: Booking emails for pack bookings MUST show a "Paid with pack" block in place of the payment block with pack title and sessions left after the booking; the Manage pack link MUST only be included in emails addressed to the buyer.
- **FR-034**: The system MUST send **Pack running low** to the buyer once when remaining sessions first reach 1, and **Pack expiring** once 7 days before expiry if sessions remain and the purchase is active.

**Rollout, audit and abuse protection**

- **FR-035**: The whole feature MUST be controlled by an instance-wide `session-packs` feature flag, off by default during beta and on by default at GA. With the flag off, no pack pages, panels or pack bookings are available, but existing pack bookings keep their session handling on reschedule/cancel.
- **FR-036**: Every purchase activation, session consumption, return, carry-over on reschedule, manual adjustment, closure and coverage approval/withdrawal MUST be recorded in an audit history with actor, purchase, booking where relevant, and sessions used before and after.
- **FR-037**: Public pack lookups, verification code requests, checkout starts and Manage pack actions MUST be rate limited, using the same limits the Booker already applies to public lookups.
- **FR-038**: All emails for buyers and members MUST be stored and compared case-insensitively and trimmed.
- **FR-039**: All new user-facing text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Session Pack**: A host's sellable bundle. Owner, slug, title, description, session count, price, currency, validity (days or none), payment app, per-email purchase limit, archived state.
- **Pack Coverage**: Links a pack to an event type with an approval state (approved, awaiting approval, declined/withdrawn) and who approved it.
- **Pack Purchase**: One sale of a pack to a buyer (name, email). Status (pending payment, active, closed), session total (copied at activation), sessions used, expiry, private manage code, external payment reference, timestamps for "running low"/"expiring" notifications.
- **Pack Member**: A person (name, email) the buyer added to a purchase; at most 5 per purchase, unique by email within a purchase.
- **Pack Redemption**: One consumed session, linked to a purchase and to the booking (and seat, if any) currently holding it. States: used, returned; marked when carried over from a rescheduled booking.
- **Pack Audit Entry**: Who did what to a purchase and when, with booking reference, note, and sessions used before/after.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with an installed payment app can create and publish a pack in under 5 minutes (moderated test with design partners: 90% of participants).
- **SC-002**: A returning pack holder can complete a booking with their pack in no more steps than a free booking plus a single one-time email confirmation per device session, and in under 1 minute after choosing a slot.
- **SC-003**: Zero purchases ever show more sessions used than their total, and zero sessions are lost or double-counted across create, reschedule and cancel in automated testing of concurrent and mixed flows.
- **SC-004**: Zero cases where a person who is not the buyer or a member (and does not have the Manage pack link) can see a pack's details or book with it, verified by security testing.
- **SC-005**: The **Your sessions** panel appears within 1 second of email confirmation for 95% of lookups.
- **SC-006**: By 3 months after GA, at least 30% of bookings on covered event types are made with a pack, and support tickets about "already paid, how to book without paying again" fall by 50% versus Q3 2026.
- **SC-007**: All three beta design partners (Kinetic, Brightpath, Harbourline) stop tracking pack balances outside Cal.diy during the beta.

## Assumptions

Decisions taken without stakeholder input (nobody was available for questions); each replaces a potential clarification:

- **Email ownership check before using a pack (deviation from PRD FR-10/FR-12)**: The PRD lets anyone who types an email see that email's packs (including booking links) and book with them. That contradicts goal G3 (only the buyer and members can see or use a pack) and would let anyone spend another client's paid sessions or cancel their bookings. We require a one-time email code (reusing the existing booker email verification), skipped when arriving via the private Manage pack link or when signed in with that email. This is one extra step, not a pack code, and keeps G2 close to intact.
- **Consent for covering other hosts' event types (deviation from PRD FR-3/§9)**: The PRD lets any pack owner cover any public event type on the instance, which would let one user give away another host's paid sessions and keep the revenue. Other hosts (or team admins) must approve inclusion; this keeps the Kinetic/Brightpath flow with a one-time approval per instructor.
- **Session counting is atomic, not post-booking (deviation from PRD §7.2/FR-14)**: Recording the session in a best-effort step after the booking, with a read-then-write counter, would let simultaneous or failed updates exceed what was paid (violating G4). The session is consumed together with accepting the booking and released if the booking fails.
- **Reschedule does not return a session**: The PRD asks for a return on every path that cancels a booking, but rescheduling cancels the old booking internally; returning there would double count. Reschedule moves the session; only real cancellations/rejections return it.
- **Rejected bookings return the session** like cancellations; pending-confirmation bookings hold one.
- **Manage pack link only goes to the buyer**: Including it in every booking email would hand member-management rights to members, guests and covered instructors.
- **Panel booking links restricted** to the confirmed email's own bookings so members cannot cancel each other's bookings from the Booker (the buyer can see all via Manage pack).
- **Recurring series are all-or-nothing** on the pack.
- **Seats** are counted per seat, not per booking.
- **Pending purchases lapse after 24 hours** and do not count toward the per-email limit.
- **Expiry starts at payment confirmation** (or manual creation), not at checkout start.
- **Running-low email is sent once per purchase** at the first time the count reaches 1.
- **PRD open question 1 (coupons on sales page)**: Not in v1; wait for the Deposits work.
- **PRD open question 2 (pack on calendar event description)**: Not shown in calendar events in v1 (calendar descriptions are shared with all attendees and calendars); shown in Cal.diy booking views and booking emails only.
- **PRD open question 3 (archived packs on public profile)**: Removed immediately on archive.
- **PRD open question 4 (per-member session caps)**: v2; v1 shares the whole balance among buyer and members.
- **Out of scope (from PRD non-goals)**: subscriptions/recurring billing, refunds through the provider (hosts refund in their provider dashboard and close the purchase), gift cards/cash balance, API v2 and Platform atoms support. v1 is web app and embed only.
- **Payment apps**: Any installed payment app that already supports paid event types on the instance supports pack checkout; revenue goes to the pack owner's payment account.
- **Webhooks**: No new webhook triggers; existing booking webhooks carry the purchase identifier for pack bookings.
- **Dependencies**: existing payment apps and their success handling, existing booker email verification, existing booking create/reschedule/cancel/request-reschedule flows, email sending, scheduled job capability (for expiring/lapse jobs), feature-flag system, and rate limiting.
