# Feature Specification: Session Packs

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Session Packs PRD, updated 2026-12-07. Design-partner beta is targeted for 2027-02-22 and v6.5 general availability for 2027-04-12.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sell a practice-wide pass (Priority: P1)

A coordinator sells ten classes across six instructors from one profile. She can run the sale even if she teaches no classes herself.

**Why this priority**: A single purchase replaces separate payment links and a shared spreadsheet.

**Independent Test**: Give the coordinator an installed payment app and six public classes. Publish a pass, buy it and follow the buyer's receipt.

**Acceptance Scenarios**:

1. **Given** classes from several instructors, **when** the coordinator searches by instructor or class and publishes her selection, **then** her profile links to a sales page grouping the selected classes by instructor.
2. **Given** a checkout awaiting payment, **when** payment succeeds, **then** the coordinator receives the sale through her account and the buyer receives one active ten-session pass with its expiry and management link.
3. **Given** a sold pass, **when** its owner archives it, **then** new sales stop immediately and existing holders retain their sessions.

### User Story 2 - Spend a session when booking (Priority: P1)

A client books from the web or an embedded booking form using their usual email.

**Why this priority**: Clients have already paid and need to reserve a place without paying again.

**Independent Test**: Start with two eligible purchases for the same client. Book the same paid class in the web and embed flows using separate slots.

**Acceptance Scenarios**:

1. **Given** a recognized holder with two usable packs, **when** they enter their email, **then** they see balances and upcoming sessions with the earliest-expiring eligible pack selected. They can switch packs or pay normally.
2. **Given** seven of ten sessions left, **when** the client selects “Book with pack” for one place, **then** the confirmation and email name the pass and show six left. The instructor sees an ordinary booking labelled “Paid with pack”.
3. **Given** one remaining session and two simultaneous requests for it, **when** both are submitted, **then** only one can obtain a pack-funded booking.

### User Story 3 - Move or cancel a paid appointment (Priority: P1)

A counselling client can change a time without losing the value of the original appointment.

**Why this priority**: A reliable balance is essential for trusting a prepaid pass.

**Independent Test**: Start with a pack-funded appointment, move it twice, then cancel the final appointment and inspect the history and balance.

**Acceptance Scenarios**:

1. **Given** a funded appointment, **when** it is rescheduled, **then** the replacement remains paid and the available balance stays the same.
2. **Given** the replacement, **when** the attendee or host cancels before its start, **then** exactly one session returns. A host request to reschedule likewise returns the session and the client's subsequent booking spends it anew.

### User Story 4 - Share a lesson block and book a series (Priority: P2)

A parent manages a twelve-lesson block and shares it with family members who use their own email.

**Why this priority**: A household can plan a term against one balance.

**Independent Test**: Start with three sessions left, add a family member and use the management page to book a weekly lesson.

**Acceptance Scenarios**:

1. **Given** a holder's invitation by name and email, **when** the member books, **then** the shared pack is available and no membership email is sent. A guest on the same booking gains no pack access.
2. **Given** three sessions left, **when** a member chooses a weekly series, **then** at most three single-seat occurrences can be selected and each confirmed occurrence uses one session.
3. **Given** a member removed by the holder, **when** they next try to use or inspect the pack, **then** access ends and their existing bookings remain intact.

### User Story 5 - Reconcile offline sales and balances (Priority: P2)

A pack owner records cash sales, answers balance questions and closes refunded passes.

**Why this priority**: The owner needs one reliable record for online and offline sales.

**Independent Test**: Record a bank-transfer sale, adjust its balance, inspect the history and close the purchase.

**Acceptance Scenarios**:

1. **Given** an offline sale, **when** the owner adds the holder, **then** the pass is immediately active and appears in Holders.
2. **Given** an adjustment with a note followed by closure, **when** the owner inspects the purchase, **then** the adjustment and closure are traceable and future redemption is refused. A covered instructor cannot access the holder list.

### Edge Cases

- A stale booking form cannot spend a session after the purchase expires, closes, loses coverage or runs out. The client can return to ordinary checkout.
- A failed booking leaves its sessions available. A repeated payment confirmation, booking notification, cancellation or reschedule cannot change the balance twice.
- An expired or closed purchase can receive a returned session for historical accuracy. The return does not reactivate it. Expiry leaves existing future appointments valid.
- A shared email represents one holder identity even when siblings attend different lessons. Adding the buyer or a duplicate member under different capitalization does not create another membership.
- A pack with no expiry sorts after dated packs. For equal expiries, select the oldest eligible purchase. Exhausted purchases can show history but cannot be selected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Only the owner can create and manage their definitions in Packs, including edit, duplicate, archive and delete. Deletion requires zero purchases of any status. Duplication creates a separately editable definition with a distinct slug and no purchases.
- **FR-002** Require a title, slug unique for that owner, 1–100 whole sessions, positive price in whole minor currency units, currency, installed payment app, at least one covered event type and either 30–730 whole days of validity or no expiry. Allow a description and an optional positive whole-number purchase limit per buyer email.
- **FR-003** The familiar event-type picker must search the instance by host name, username or event title, including other practitioners' public event types and excluding types hidden from profiles. Coverage follows the selected event's identity through renames. Changes to coverage affect existing purchases immediately.
- **FR-004** List saleable packs on a Packs tab on the owner's public profile. Each sales page at `/<username>/packs/<pack-slug>` presents terms and covered event types grouped by host with name and avatar. Archiving removes the listing and disables checkout immediately.
- **FR-005** Collect buyer name and email, create a pending purchase and collect the advertised amount and currency through the selected app using the owner's existing payment account. Support every app used for paid event types. Enforce the per-email limit across simultaneous checkouts.
- **FR-006** Activate once on confirmed payment success. Pending, failed and abandoned payments grant no sessions. Snapshot session entitlement and purchase terms, calculate expiry from activation and send the buyer a confirmation with pack, sessions, expiry and Manage pack link. The owner can use Packs → Holders → Add holder for an immediately active offline sale.
- **FR-007** Each purchase has a distinct private Manage pack link at `/packs/m/<code>`. Show title, remaining sessions, expiry, members and the full past and upcoming session history with booking links subject to ordinary booking permissions. “Book with this pack” lists covered events and preselects this purchase when eligible.
- **FR-008** On valid email entry in the web or embedded Booker, look up active, unexpired purchases across the instance for the buyer or member. Match emails case-insensitively. Show authorized users covering purchases first, with purchase identity, title, selling host, total, used and remaining sessions, expiry, and upcoming sessions with start time, event title, host and booking link.
- **FR-009** Show “Your sessions” when a usable purchase covers the event. Default to the earliest expiry unless the client entered through a selected pack. Allow selection of another eligible purchase or ordinary payment. While selected, hide price and payment, and label the action “Book with pack”. Changing email must clear the prior person's selection and details.
- **FR-010** At submission, accept the selected purchase only for its buyer or current member, for a covered event, while active and unexpired with sufficient balance. Otherwise refuse with “This pack can't be used for this booking.” A guest's email cannot qualify the booker.
- **FR-011** A funded booking is paid in full regardless of price, duration or practitioner. Create no separate booking payment. Preserve confirmation requirements, email verification, booking limits, minimum notice, capacity and other ordinary event settings.
- **FR-012** Each booked seat in each occurrence consumes one session. Limit series length to the balance available for the requested seats and enforce the same limit at submission. Concurrent bookings must never spend the same entitlement. Record redemptions after booking creation without holding up an accepted booking for bookkeeping; delayed or retried recording must preserve the correct spendable balance.
- **FR-013** For every cancellation path, including host or attendee cancellation up to the start time and a host request to reschedule, mark the applicable spend returned and restore it once. On ordinary reschedule, keep the replacement paid, record the carried-over redemption against the new booking and preserve the original net spend. Final cancellation returns only the outstanding entitlement.
- **FR-014** Only the buyer may add or remove members, up to five distinct additional people per purchase, by name and email. Members can view and book with the shared pack on the same terms as the holder. Send no membership emails. Guests have ordinary attendance rights only.
- **FR-015** In Holders, show the owner's purchases with buyer name and email, members, sessions used and left, expiry, status and every redemption linked to its booking. Allow closure and positive or negative whole-session adjustments with a required note. An adjustment cannot leave fewer sessions than already committed.
- **FR-016** Covered instructors can view, confirm, reschedule and cancel their own pack bookings under ordinary booking permissions. Show “Paid with pack” in Bookings. Direct pack questions to the owner.
- **FR-017** Replace the usual payment block on the booking confirmation and in attendee and organizer booking emails with pack title and remaining balance after booking. Include a Manage pack link in booking emails subject to the recipient's access rights. Email the buyer when the balance reaches one, and seven days before expiry if sessions remain.
- **FR-018** The instance admin controls the session-packs flag in Settings → Admin → Features. Default off in beta except enabled design partners, and on at GA. When enabled, all users with an installed payment app see Packs without individual opt-in. Introduction requires no conversion of existing bookings or purchases.
- **FR-019** Record purchases, redemptions, returns, carry-overs, adjustments and closures with actor, purchase, related booking where applicable and before/after sessions used. Include the purchase reference in existing booking-created notifications for funded bookings. Introduce no new webhook triggers.
- **FR-020** Report packs created, purchases per pack, percentage of covered bookings funded by packs, elapsed time from purchase to first booking and sessions expired unused.

### Key Entities *(include if feature involves data)*

- **Session pack** — An owner's offer, its public listing, sale terms and current set of covered event types.
- **Purchase** — One buyer's paid or manually granted entitlement, with payment status, original allowance, adjustments, usage, expiry and private management link. A pending purchase becomes active once, and the owner can close it.
- **Member** — A named email address the buyer authorizes to view and spend from one purchase.
- **Redemption** — The association between a booking and the sessions it used, retained when returned or carried over so that the owner can trace a balance.
- **Audit entry** — A dated record of who changed a purchase or its usage, including an adjustment's reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A host with a payment app can publish a valid, purchasable pack in under five minutes during a timed walkthrough.
- **SC-002** At least 90% of design-partner test clients complete their first eligible booking unaided on web or embed, without creating an account, typing a redemption code or paying again.
- **SC-003** A ten-session pass shared across six instructors funds exactly ten single-seat bookings before exhaustion, including when the final bookings are submitted simultaneously.
- **SC-004** Across all tested cancellation, reschedule and retry paths, the balance equals granted sessions plus adjustments less outstanding spend, with zero duplicate charges or returns.
- **SC-005** In access checks, every unrelated visitor and booking guest is denied private pack information and spending rights, and every member is denied membership-management rights.

## Assumptions

- Launch decisions for the PRD's four open questions: defer coupons, keep pack information out of external calendar descriptions, remove archived packs from profiles immediately, and defer per-member caps. All members draw from one shared balance.
- Where bare email lookup or possession of a forwarded link conflicts with buyer/member privacy, private details and spending require evidence of control of the relevant email. Reuse established verification when available, otherwise allow account-free email-link verification. Entering an address may start discovery without revealing whether a pack exists. A management link identifies the purchase; the verified viewer's role determines available actions. Booking links retain ordinary host/attendee permissions.
- Where delayed bookkeeping conflicts with the paid-session ceiling, accepted bookings immediately claim their entitlement. Later recording can finish or recover without making that credit available to another booking.
- Instance-wide selection of public events is intentional, including for coordinators with no events. The sale goes to the pack owner. Existing purchases keep their original price, allowance and expiry when definitions change; event coverage remains live.
- The per-email maximum applies per definition to online and manual purchases. Completed purchases count even after expiry or closure. Pending checkouts temporarily occupy a place until failed or abandoned. Validity is checked at booking submission; an appointment may take place after expiry.
- The 90% unaided-completion threshold is a proposed beta acceptance target. The web Booker, its embed, existing payment apps, booking permissions and booking email delivery are dependencies. Subscriptions, recurring billing, provider refunds, gift cards, cash balances, API v2 and Platform atoms are outside v1. Hosts handle refunds in their provider dashboard and close the purchase separately.
