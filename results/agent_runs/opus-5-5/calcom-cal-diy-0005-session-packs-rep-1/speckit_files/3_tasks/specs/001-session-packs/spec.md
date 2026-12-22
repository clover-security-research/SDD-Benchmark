# Feature Specification: Session Packs

**Feature Branch**: `001-session-packs`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for Session Packs, as described in the PRD 'Session Packs — sell sessions in bundles' (Payments & Monetization, last updated 2026-12-07). Hosts define a pack (number of sessions, price, validity, event types it covers), sell it from a public page through a payment app they already have installed, and clients spend sessions from it when they book with their email address, with no account and no code. Target: beta 2027-02-22, GA in v6.5 (2027-04-12)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host creates and sells a pack (Priority: P1)

A host (a coach, tutor, therapist or instructor) opens **Packs**, creates a pack such as "10-class pass" with a number of sessions, a price, a currency, a validity period, one of their installed payment apps and the event types it is valid for, and saves it. The pack gets a public sales page and appears on a "Packs" tab of the host's public profile. A client opens the sales page, enters name and email, pays through the host's payment app and receives a "Pack purchased" email with the pack details and a private **Manage pack** link.

**Why this priority**: Nothing else in the feature works until a pack can be defined and a client can own one. This is the revenue-bearing step and is useful on its own: the host stops tracking pack sales in a spreadsheet.

**Independent Test**: With the feature enabled and a payment app installed, create a pack, open its sales page in a private window, complete a test payment, and verify that the purchase becomes active with the right session count and expiry, the buyer receives the email, and the host sees the buyer under **Packs → Holders**.

**Acceptance Scenarios**:

1. **Given** a host with at least one installed payment app, **When** they create a pack with title, slug, 10 sessions, a positive price, currency, 180-day validity, a payment app and one covered event type, **Then** the pack is saved and its sales page is reachable at the host's public pack address.
2. **Given** a host with no installed payment app, **When** they look for **Packs**, **Then** **Packs** is not available to them and they are pointed to installing a payment app (see Assumptions A-17).
3. **Given** a published pack, **When** a client submits name and email on the sales page and the payment provider confirms payment of the pack's exact price and currency, **Then** the purchase becomes active, its expiry is set from the purchase-confirmation time plus the validity, and a "Pack purchased" email is sent to the buyer only.
4. **Given** a client who abandons or fails payment, **When** the provider does not confirm payment, **Then** the purchase is never activated, cannot be used to book, and does not count towards the session balance.
5. **Given** the same payment confirmation is delivered twice by the provider, **When** both are processed, **Then** the purchase is activated once and only one "Pack purchased" email is sent.
6. **Given** a pack with "Limit to 2 purchases per email" and an email that already holds 2 purchases of it (active or awaiting payment), **When** that email starts a third checkout, **Then** checkout is refused with a clear message.
7. **Given** a pack with no purchases, **When** the host deletes it, **Then** it is removed; **Given** a pack with at least one purchase, **Then** delete is not offered and the host can archive it instead.
8. **Given** an archived pack, **When** anyone opens its sales page or the host's profile, **Then** the pack is no longer offered for sale, and existing purchases keep working.
9. **Given** a client paid for a pack in cash or by bank transfer, **When** the host uses **Add holder** with name and email, **Then** an active purchase is created immediately and the buyer receives the "Pack purchased" email.

---

### User Story 2 - Client books with a pack using only their email (Priority: P1)

A pack holder opens a covered event type (directly or through an embed on the studio's website), picks a slot and fills in the booking form. After entering their email and proving they control it, the **Your sessions** panel shows their usable packs for that event type ("10-class pass — 7 of 10 left, valid until 12 May 2027"), with the one that expires first pre-selected and **Use a session from this pack** checked, plus their upcoming sessions already booked with that pack. Price and payment are hidden; the button reads **Book with pack**. On confirmation the booking is created without any payment, one session is used, and the confirmation screen and email show "Paid with 10-class pass · 6 left".

**Why this priority**: This is the core value of the feature (G2) and the main complaint from design partners. Together with User Story 1 it forms the MVP.

**Independent Test**: With one active purchase (created manually via **Add holder** to avoid payment setup), book a covered paid event type in the Booker using the holder's email, verify no payment step appears, the booking is created as paid, the balance drops by one, and the confirmation screen and email show the pack and remaining balance.

**Acceptance Scenarios**:

1. **Given** an active, unexpired purchase with sessions left that covers the event type, **When** the holder enters their email and verifies it, **Then** the **Your sessions** panel appears with that purchase pre-selected, and the price and payment step are hidden.
2. **Given** several usable purchases for the same email, **When** the panel appears, **Then** the purchase that expires first is pre-selected (purchases with no expiry are treated as expiring last) and the client can choose another or untick to pay normally.
3. **Given** the client unticks the pack, **When** they submit, **Then** the booking follows the event type's normal payment flow and no session is used.
4. **Given** a pack is selected, **When** the booking is submitted, **Then** no payment is requested or recorded, the booking is marked as paid, and exactly one session is used.
5. **Given** an event type that requires confirmation, **When** a booking is made with a pack, **Then** the booking is created as awaiting confirmation with the session reserved; if the host rejects it, the session is returned.
6. **Given** a purchase with exactly 1 session left and two bookings submitted for it at the same moment, **When** both are processed, **Then** exactly one booking is accepted with the pack and the other is refused with "This pack can't be used for this booking."
7. **Given** a purchase that is closed, expired, awaiting payment, out of sessions, does not cover the event type, or does not belong to the booker's email, **When** a booking is submitted with it, **Then** the booking is refused with "This pack can't be used for this booking." and no session is used.
8. **Given** an email that holds no usable pack, or has not been verified, **When** it is entered in the Booker, **Then** the Booker behaves exactly as today and reveals nothing about whether that email holds any pack.
9. **Given** a covered event type with its own price that differs from the pack's per-session value, or a different duration or host, **When** booked with the pack, **Then** no further charge is made.
10. **Given** the event type requires booker email verification, **When** booking with a pack, **Then** the client verifies their email once and that single verification satisfies both the event type and the pack.

---

### User Story 3 - Client reschedules or cancels a pack booking fairly (Priority: P2)

A client opens their booking page from the email or from **Your sessions** and reschedules or cancels exactly as they do today. On reschedule, the new time keeps the same pack session. On cancellation, by the client or the host, the session goes back to the pack. When the host uses **Request reschedule**, the session is returned and the client books again with the pack.

**Why this priority**: Harbourline and other partners need clients to move appointments without "losing" a session (G6). Without it, pack bookings are worse than regular bookings.

**Independent Test**: Book with a pack, reschedule it, and verify the balance is unchanged and the new booking shows "Paid with pack"; then cancel it and verify the balance goes up by one; then have the host request a reschedule on another pack booking and verify the session is returned.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack, **When** the client or host reschedules it, **Then** the new booking is paid with the same pack, the balance is unchanged, and the original booking no longer holds a session.
2. **Given** a booking made with a pack, **When** it is cancelled by the client or the host, through any cancellation path, **Then** the session is returned to the pack exactly once.
3. **Given** a booking made with a pack, **When** the host uses **Request reschedule**, **Then** the session is returned and the client can book a new time with the pack.
4. **Given** a booking that was rescheduled one or more times and is then cancelled, **When** the cancellation completes, **Then** exactly one session is returned in total.
5. **Given** a purchase that has expired or been closed, **When** a pack booking made before expiry or closure is rescheduled, **Then** the reschedule succeeds and the booking stays covered (FR-031); **When** it is cancelled, **Then** the session is recorded as returned but cannot be spent on an expired or closed purchase.
6. **Given** a cancellation is retried or processed twice, **When** both are processed, **Then** the balance changes only once.

---

### User Story 4 - Practice coordinator sells a practice-wide pack (Priority: P2)

Kinetic's front-desk lead creates "10-class pass, any instructor". In **Valid for** she searches public event types across the instance by instructor name, username or event type title and adds the "Mat Pilates 55 min" event type of each of six instructors. Each instructor approves including their event type in her pack. Clients buy the pass from her sales page and book with any of the six instructors; instructors see these bookings as usual, labelled "Paid with pack".

**Why this priority**: Multi-practitioner practices are the main design partners (G5), but single-host packs (User Stories 1–2) deliver value first.

**Independent Test**: As user A, create a pack and add user B's public event type; as user B, approve it; book B's event type with A's pack and verify B sees the booking labelled "Paid with pack" in their Bookings list and cannot see A's holder list.

**Acceptance Scenarios**:

1. **Given** the coordinator searches **Valid for** by name, username or title, **When** results appear, **Then** only event types that are not hidden from their owner's profile are listed, each with its host's name.
2. **Given** the coordinator adds another user's event type, **When** the pack is saved, **Then** that event type is listed as "awaiting approval", is not yet usable with the pack, and its owner is notified in-app (and by email) with options to approve or decline.
3. **Given** the event type owner approves, **When** a holder books that event type, **Then** the pack can be used; **Given** the owner declines or later withdraws approval, **Then** the pack can no longer be used for new bookings of that event type and existing bookings are unaffected.
4. **Given** the coordinator adds a newly approved event type to a pack that clients already hold, **When** a holder books it, **Then** their existing purchase covers it immediately.
5. **Given** an instructor whose event type is covered, **When** they view a pack booking, **Then** they see it labelled "Paid with pack" with the pack title, and can confirm, reschedule or cancel it like any booking, but they cannot see the pack's holders, members or balances of other bookings.
6. **Given** the sales page of a multi-host pack, **When** it is opened, **Then** it lists only the approved covered event types, grouped by host, with each host's name and avatar.

---

### User Story 5 - Holder shares a pack with family or colleagues (Priority: P2)

From **Manage pack**, the holder sees the pack, sessions left, expiry, members, and every past and upcoming session (each linking to its booking page). They click **Add person**, enter a sibling's name and email, and that person can now book with the pack by entering and verifying their own email. **Book with this pack** lists covered event types and pre-selects the pack when booking from there.

**Why this priority**: Brightpath's siblings-share-one-block case and Tempo's parents-see-what's-left case. Valuable but not required for the MVP.

**Independent Test**: Open the Manage pack link, add a member, then book a covered event type using the member's email and verify the booking uses the pack and appears on the Manage pack page.

**Acceptance Scenarios**:

1. **Given** the Manage pack link, **When** the holder adds a member with name and email, **Then** that email can book with the pack exactly like the holder, and the member receives no email.
2. **Given** a purchase with 5 members, **When** the holder tries to add a sixth, **Then** it is refused with a clear message.
3. **Given** a member is removed, **When** they next try to book with the pack, **Then** it is refused; their bookings already made with the pack are unaffected.
4. **Given** a member books with the pack, **When** they receive the booking email, **Then** it shows the pack title and sessions left but not the Manage pack link.
5. **Given** the holder suspects the Manage pack link was shared, **When** they request a new link, **Then** a new link is emailed to the buyer and the old link stops working.
6. **Given** the holder chooses **Book with this pack** from Manage pack, **When** the Booker opens, **Then** the pack is pre-selected for the buyer's email without a separate email verification.

---

### User Story 6 - Host manages holders and balances (Priority: P3)

From **Packs → Holders**, the host sees each purchase of their packs: buyer name and email, members, sessions used and left, expiry, status, and every redemption with its booking. They can close a purchase (no further bookings, e.g. after refunding in the provider dashboard), and add or remove sessions with a note.

**Why this priority**: Needed for support and reconciliation, but the feature is usable before it via the per-purchase data hosts can see in bookings.

**Independent Test**: With a purchase that has bookings, open Holders, verify the data matches, add 2 sessions with a note, close the purchase, and verify the client can no longer book with it.

**Acceptance Scenarios**:

1. **Given** a purchase, **When** the host adds or removes sessions with a note, **Then** the balance changes accordingly and an audit entry records actor, before and after values, and the note.
2. **Given** a purchase with 3 sessions in use (booked and not cancelled) out of 10, **When** the host tries to reduce the total below 3, **Then** the change is refused.
3. **Given** the host closes a purchase, **When** a holder tries to book with it, **Then** it is refused; existing upcoming bookings remain.
4. **Given** a host who does not own the pack (e.g. a covered instructor), **When** they try to open the pack's holder list, close a purchase or adjust sessions, **Then** access is denied.

---

### User Story 7 - Recurring bookings with a pack (Priority: P3)

A Brightpath parent books a weekly lesson for a term on a recurring event type covered by the pack. The Booker limits the number of occurrences to the sessions left, and each occurrence uses one session.

**Why this priority**: Important for one design partner, but builds on User Story 2.

**Independent Test**: With 4 sessions left, book a recurring event type; verify the occurrence count is capped at 4, booking 4 occurrences uses 4 sessions, and cancelling one returns one.

**Acceptance Scenarios**:

1. **Given** 4 sessions left, **When** the client books a recurring event type with the pack, **Then** they cannot select more than 4 occurrences.
2. **Given** a recurring series submitted with more occurrences than sessions left (for example because the balance changed meanwhile), **When** it is processed, **Then** the whole series is refused with the pack, no session is used, and the client can retry with fewer occurrences or pay normally.
3. **Given** a recurring series booked with a pack, **When** one occurrence is cancelled, **Then** one session is returned; **When** all remaining occurrences are cancelled, **Then** each returns one session.

---

### User Story 8 - Pack emails keep the client informed (Priority: P3)

The buyer receives "Pack purchased", booking emails for pack bookings with a "Paid with pack" block (pack title, sessions left after this booking, Manage pack link), "Pack running low" when 1 session is left, and "Pack expiring" 7 days before expiry if sessions are left.

**Why this priority**: Improves the experience and reduces support, but booking works without it.

**Independent Test**: Run a purchase through to 1 session left and to 7 days before expiry with a manually adjusted date, verifying each email arrives once with correct content and only to the buyer.

**Acceptance Scenarios**:

1. **Given** a booking made with a pack by the buyer, **When** booking emails are sent, **Then** the buyer's email shows the "Paid with pack" block with title, sessions left and the Manage pack link, in place of the payment block.
2. **Given** the same booking, **When** organizer and guest emails are sent, **Then** they show "Paid with pack" and the pack title but never the Manage pack link, balance or holder details.
3. **Given** a booking leaves exactly 1 session, **When** it completes, **Then** a single "Pack running low" email is sent to the buyer; it is not sent again unless the balance rises above 1 and falls back to 1.
4. **Given** a purchase with sessions left that expires in 7 days, **When** the daily check runs, **Then** one "Pack expiring" email is sent to the buyer.

---

### Edge Cases

- **Email ownership**: Someone enters a holder's email they don't control. They see no pack information and cannot book with the pack, because using or viewing a pack requires verifying the email (FR-020).
- **Concurrency / overspending**: Two bookings, a recurring series, or several seats race for the last session. The balance can never go below zero or exceed the sessions paid for; reservation happens as part of accepting the booking (FR-024).
- **Bookkeeping failure after booking**: Secondary steps (emails, audit, low-balance notices) fail after the booking is accepted. The booking stands and the failure is logged; the session reservation itself is never a secondary step.
- **Reschedule marks the original booking cancelled**: This must not return a session; the session moves to the new booking (FR-028).
- **Every cancellation path**: Client cancel, host cancel, request reschedule, rejection of a booking awaiting confirmation, cancellation of a single seat, cancellation because a host's credentials or account were removed, cancellation of a whole recurring series, and cancellation from payment-provider callbacks. Each returns the session at most once.
- **Seated events**: Several seats in the same seated booking are booked by the holder and members; each seat uses one session and cancelling one seat returns only that seat's session.
- **Requires confirmation then rejected**: Session returned on rejection.
- **Pack expires with upcoming bookings**: Those bookings stay valid (FR-031) and can be rescheduled.
- **Pack closed with upcoming bookings**: Those bookings stay; the host decides whether to cancel them.
- **Event type removed from Valid for, deleted, or hidden later**: Existing bookings stay; no new pack bookings for it.
- **Covered event type owner withdraws approval**: As above.
- **Pack owner's payment app uninstalled**: New sales stop and the sales page says the pack is unavailable; existing purchases keep working.
- **Pack owner deleted**: Their packs and purchases are removed per existing account-deletion rules; existing bookings with other hosts remain as bookings but are no longer linked to a balance.
- **Case and whitespace in emails**: "Ana@Example.com " and "ana@example.com" are the same holder.
- **Buyer adds their own email as a member, or a duplicate member**: Refused.
- **Holder changes the booking email during reschedule**: Not possible today; reschedule keeps the original attendee.
- **Booking made with a pack and also guests added**: Guests attend; only one session is used per booking (or per seat), and guests gain no pack access.
- **Pending purchases never paid**: Awaiting-payment purchases older than 24 hours are discarded and stop counting towards the per-email limit.
- **Feature flag turned off after purchases exist**: Packs are hidden, sales and new pack bookings stop; existing bookings, cancellations and returns continue to be honoured.
- **Abuse of public lookups**: Repeated pack lookups or Manage pack link guesses are rate limited and reveal nothing.
- **Payment amount mismatch**: A provider confirmation for an amount or currency that does not match the purchase does not activate it and is logged for the host.

## Requirements *(mandatory)*

### Functional Requirements

**Pack definitions (host)**

- **FR-001**: Hosts MUST be able to create, edit, duplicate, archive and delete packs from a **Packs** area. Delete MUST only be possible while a pack has no purchases (in any status); otherwise only archive is available.
- **FR-002**: A pack MUST have: title, slug (unique per host), optional description, sessions (1–100), price (> 0, in the smallest currency unit, and at least the payment app's minimum charge), currency, validity (30–730 days from activation, or no expiry), one of the host's installed payment apps, at least one covered event type, and an optional limit of purchases per email (≥ 1).
- **FR-003**: Archived packs MUST disappear from the public profile and sales page immediately and accept no new purchases; existing purchases MUST keep working.
- **FR-004**: Editing the session count or price of a pack MUST NOT change existing purchases; each purchase keeps the session total it was sold with.

**Coverage ("Valid for")**

- **FR-005**: The **Valid for** picker MUST let the owner search event types across the instance by host name, username or event type title, and MUST only show event types that are not hidden from their owner's profile.
- **FR-006**: A pack owner's own event types MUST be covered as soon as they are added. Another user's event type MUST only become covered after that event type's owner approves; until then it is shown as "awaiting approval" and cannot be booked with the pack.
- **FR-007**: The owner of a covered event type MUST be able to decline or later withdraw coverage of their event type from any pack.
- **FR-008**: Coverage MUST be evaluated at the time of booking, so changes apply to existing purchases immediately; bookings already made are never affected by coverage changes.
- **FR-009**: The sales page MUST list the covered (approved) event types grouped by host, with each host's name and avatar.

**Purchase**

- **FR-010**: The sales page MUST collect name and email and start a checkout through the pack's payment app, charging the pack's price to the pack owner's payment account. The purchase is created as awaiting payment.
- **FR-011**: A purchase MUST become active only when the payment provider confirms payment of the purchase's exact amount and currency. Activation MUST be idempotent. On activation, expiry is set from validity and the "Pack purchased" email is sent to the buyer.
- **FR-012**: The per-email purchase limit, when set, MUST count active purchases and purchases awaiting payment; awaiting-payment purchases older than 24 hours MUST be discarded.
- **FR-013**: The pack owner MUST be able to add a purchase manually (buyer name and email) that is active immediately and triggers the "Pack purchased" email.
- **FR-014**: Each purchase MUST have a secret, unguessable Manage pack link that is sent only to the buyer. The buyer MUST be able to request a new link, which invalidates the previous one.

**Manage pack (holder)**

- **FR-015**: The Manage pack page MUST show the pack, sessions left, expiry, status, members, and all past and upcoming sessions booked with the purchase, each linking to its booking page.
- **FR-016**: The Manage pack page MUST offer **Book with this pack**, listing covered event types; booking from there MUST pre-select the pack for the buyer's email and count as proof of control of that email.
- **FR-017**: The buyer MUST be able to add up to 5 members (name and email) and remove them from the Manage pack page. Members MUST NOT be emailed when added. Member emails MUST be distinct from each other and from the buyer's email.
- **FR-018**: Members MUST have the same booking rights as the buyer but MUST NOT be able to add or remove members or obtain the Manage pack link.

**Booking with a pack**

- **FR-019**: The Booker (including embeds) MUST, once the booker's email is entered and verified, show a **Your sessions** panel listing that email's active, unexpired purchases (as buyer or member), those covering the current event type first, each with pack title, host name, sessions total and used, expiry, and upcoming sessions booked with that purchase (start time, event type title, host name, link to the booking).
- **FR-020**: Pack information for an email MUST only be revealed, and a pack MUST only be accepted for a booking, after the booker has proven control of that email (a one-time code sent to the email, reusing the Booker's existing email verification, or arrival via the Manage pack link). Before that, the Booker MUST NOT disclose whether the email holds any pack; it MAY show a generic "Have a session pack? Verify your email to use it" prompt on any event type that is covered by at least one pack. One verification MUST last for the booker's browser session (up to 24 hours) so repeat bookings need no further codes.
- **FR-021**: If at least one returned purchase covers the event type, the purchase that expires first MUST be pre-selected (no expiry sorts last); the client MUST be able to choose another or untick to pay normally.
- **FR-022**: While a pack is selected the price and payment step MUST be hidden and the submit button MUST read **Book with pack**.
- **FR-023**: A booking MUST be accepted with a pack only when the purchase is active, unexpired, covers the event type, has a session left, the booker's verified email is the buyer's or a current member's email, and the pack feature is enabled. Otherwise the booking MUST be refused with "This pack can't be used for this booking." and no session used.
- **FR-024**: The session MUST be reserved as part of accepting the booking, such that concurrent bookings, seats and recurring occurrences can never use more sessions than the purchase has. If the booking itself then fails, the reservation MUST be released.
- **FR-025**: A booking made with a pack MUST skip the event type's payment entirely (no payment record, no charge), be marked as paid, and record which purchase paid for it. The pack's price is the only charge, regardless of the covered event type's own price, duration or host.
- **FR-026**: Existing event type rules MUST still apply to pack bookings: requires confirmation, booker email verification, booking limits, minimum notice and seats.
- **FR-027**: Secondary bookkeeping after an accepted booking (emails, audit entries, low-balance notices, webhook delivery) MUST NOT fail or delay a booking already confirmed to the client; failures MUST be logged.

**Reschedule and cancel**

- **FR-028**: Rescheduling a pack booking MUST move its session to the new booking without using another session and without returning one; the new booking MUST be marked paid with the same purchase. Each pack session MUST be held by at most one active booking (or seat) at any time.
- **FR-029**: Cancelling a pack booking, by the client or the host and through every path that cancels a booking (including single-seat cancellation, rejection of a booking awaiting confirmation, **Request reschedule**, and system-initiated cancellations), MUST return its session to the purchase exactly once. The original booking that is superseded by a reschedule MUST NOT return a session.
- **FR-030**: A recurring booking with a pack MUST use one session per occurrence; the Booker MUST cap the number of occurrences at the sessions left, and a series that does not fit in the remaining balance MUST be refused as a whole. Cancelling an occurrence returns one session.
- **FR-031**: Expiry or closure of a purchase MUST NOT affect bookings already made with it; such bookings MAY still be rescheduled, keeping their session.
- **FR-032**: Each seat booked with a pack in a seated event MUST use one session, and cancelling that seat MUST return exactly that session.

**Holders (host)**

- **FR-033**: The pack owner MUST be able to see, for each purchase of their packs: buyer name and email, members, sessions used and left, expiry, status, and every redemption with its booking. Only the pack owner MAY see this.
- **FR-034**: The pack owner MUST be able to close a purchase (no further bookings) and add or remove sessions with a mandatory note. The session total MUST NOT go below the sessions currently in use or above 1,000.
- **FR-035**: Hosts of covered event types who do not own the pack MUST see pack bookings labelled "Paid with pack" with the pack title, and manage the booking as usual, but MUST NOT see holders, members, balances or the Manage pack link.

**Emails**

- **FR-036**: The system MUST send "Pack purchased" to the buyer on activation (pack, sessions, expiry, Manage pack link).
- **FR-037**: Booking emails for pack bookings MUST replace the payment block with a "Paid with pack" block. The buyer's copy includes the pack title, sessions left after this booking and the Manage pack link; a member's copy includes the pack title and sessions left; organizer and guest copies include only the pack title.
- **FR-038**: The system MUST send "Pack running low" to the buyer once when the balance reaches 1, and "Pack expiring" to the buyer once, 7 days before expiry, if sessions are left.

**Rollout, audit and integrations**

- **FR-039**: The feature MUST be controlled by an instance-wide `session-packs` feature flag, off by default during beta. When on, every user with an installed payment app sees **Packs**. When off, sales and new pack bookings stop while existing bookings, reschedules and cancellations (including session returns) keep working.
- **FR-040**: Every purchase activation, redemption, return, carry-over on reschedule, manual adjustment, closure, member change and Manage pack link reset MUST write an audit entry (actor, purchase, booking where relevant, before and after balance).
- **FR-041**: Booking-created webhook payloads for pack bookings MUST include the paying purchase's identifier, and MUST NOT include the Manage pack link or buyer/member details beyond what booking payloads already contain. No new webhook triggers in v1.
- **FR-042**: Public pack lookups (Your sessions panel, sales page checkout, Manage pack page and member changes, verification codes) MUST be rate limited per client and per email.
- **FR-043**: Emails MUST be stored normalised (trimmed, lower-cased) and compared case-insensitively.
- **FR-044**: All new user-facing text MUST be translatable.

### Key Entities *(include if feature involves data)*

- **Session Pack**: A host's pack definition. Owner, title, slug, description, session count, price, currency, validity, payment app, optional per-email purchase limit, archived state. Has covered event types and purchases.
- **Pack Coverage**: Link between a pack and an event type, with an approval state (approved, awaiting approval, declined) when the event type belongs to someone other than the pack owner.
- **Pack Purchase**: One client's purchase of a pack. Buyer name and email, secret manage link, status (awaiting payment, active, closed), session total (copied at purchase), sessions in use, expiry, external payment reference. Has members and redemptions.
- **Pack Member**: A person added by the buyer (name, email) who can book with the purchase. At most 5 per purchase.
- **Pack Redemption**: One session held by one booking or seat. Status (used, returned), whether it was carried over from a rescheduled booking, timestamps. A booking or seat has at most one active redemption.
- **Pack Audit Entry**: Who did what to a purchase and when, with before and after balance and an optional note.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host with a payment app already installed can create and publish a pack in under 5 minutes (median, design-partner sessions).
- **SC-002**: A returning holder can book a covered event type with a pack in no more steps than a free event type plus, at most, one email code per browser session; no account or pack code is ever needed.
- **SC-003**: Across all test and beta traffic, the sessions used on any purchase never exceed the sessions paid for (zero overspend incidents), including under concurrent and recurring bookings.
- **SC-004**: 100% of cancellations of pack bookings return exactly one session, and 100% of reschedules keep the balance unchanged, across every cancellation and reschedule path.
- **SC-005**: Zero cases of pack details, balances or booking links being shown to someone who has not proven control of a buyer or member email, or does not hold the Manage pack link.
- **SC-006**: Booking success rate on covered event types does not drop compared with the same event types before the feature (pack bookkeeping never blocks a valid booking).
- **SC-007**: By end of beta, at least 3 of the 4 design partners have stopped tracking packs outside Cal.diy, and at least 50% of bookings on their covered event types are made with a pack.
- **SC-008**: Support tickets tagged `payments/discounts` asking how to let prepaid clients book drop by at least 50% in the quarter after GA.

## Assumptions

Decisions taken in the absence of stakeholders (no clarifications were available). Each resolves an ambiguity, a PRD open question, or a conflict between PRD requirements.

- **A-1 (Email verification before pack use — resolves conflict between G2/FR-10/FR-12 and G3)**: The PRD's lookup and booking checks trust whatever email is typed. Anyone knowing a holder's email could then see their balance and upcoming bookings (whose links allow rescheduling and cancelling) and spend their sessions. G3 says only the buyer and members can see or book with a pack, so viewing or using a pack requires proving control of the email via a one-time code (the Booker's existing email-verification step) or arriving from the Manage pack link. G2's "no code" is read as "no pack/discount code to copy"; a one-time email code, needed at most once per browser session, is accepted friction. Kinetic's concern was typing a pack code every week, which this avoids.
- **A-2 (Session reserved when the booking is accepted — resolves conflict between FR-14 and G4)**: Recording the session only after the booking, as a best-effort step, would let concurrent bookings, seats and recurring occurrences overspend a pack. The session reservation is therefore part of accepting the booking and is atomic; only secondary bookkeeping (emails, audit, notices) is best-effort and never blocks the booking.
- **A-3 (Coverage of other users' event types requires their approval — refines FR-3/§9)**: Letting any user cover any public event type on the instance would allow someone to sell packs that give free bookings with other hosts' paid event types, with revenue going to the pack seller. A host's own event types are covered immediately; other users' event types need their owner's approval, which can be withdrawn. Practice coordinators get approval once per instructor event type.
- **A-4 (Reschedule does not return a session)**: Reschedule cancels the original booking as part of creating the new one; that cancellation moves the session rather than returning it, so the session is not returned and re-used at the same time.
- **A-5 (Redemptions are per seat)**: To satisfy "each seat uses one session" and fair cancellation of single seats, a redemption belongs to a booking seat (attendee), not just to a booking.
- **A-6 (Manage pack link distribution)**: The Manage pack link is a bearer link that allows adding members, so it is sent only to the buyer. It never appears in organizer, guest or member emails, webhooks or instructors' views. The buyer can rotate it.
- **A-7 (Recurring series are all-or-nothing)**: A recurring series that does not fit in the remaining balance is refused as a whole rather than partly paid.
- **A-8 (Expiry clock)**: Validity counts from activation (payment confirmation or manual add), not checkout start; "unexpired" means the booking is made before the expiry moment, regardless of the session's start time.
- **A-9 (Open question 1 — coupons)**: No coupon field on the sales page in v1; deferred to the Deposits work.
- **A-10 (Open question 2 — calendar event description)**: Pack details are not added to calendar event descriptions in v1; they appear only in Cal.diy and its emails, to avoid leaking balances into shared calendars.
- **A-11 (Open question 3 — archived packs)**: Archived packs disappear from the public profile immediately.
- **A-12 (Open question 4 — per-member caps)**: Per-member session caps are deferred to v2.
- **A-13 (Pending purchases)**: Purchases awaiting payment for more than 24 hours are discarded.
- **A-14 (Manual adjustments)**: The session total can be raised up to 1,000 and lowered no further than the sessions in use; a note is mandatory.
- **A-15 (Refunds)**: Refunds happen in the provider dashboard (non-goal); hosts then close the purchase. Closing does not cancel upcoming bookings.
- **A-16 (Running-low email)**: Sent once each time the balance falls to exactly 1, not repeatedly.
- **A-17 (No payment app)**: Users without an installed payment app don't see **Packs** (per the PRD rollout). Manual "Add holder" therefore needs a payment app too in v1; a cash-only mode is deferred.
- **A-18 (Scope)**: Web app and embed only. API v2 and Platform atoms are out of scope, as are subscriptions, provider-side partial refunds, gift cards and cash balances.
- **A-19 (Reused infrastructure)**: The existing payment apps, payment-success handling, booking flow, email verification, rate limiting, feature flags and booking audit are reused; revenue goes to the pack owner's payment account as for paid event types.
- **A-20 (Feature flag off)**: Turning the flag off stops sales and new pack bookings but keeps honouring existing bookings, reschedules and cancellations, so no paid session is lost.
