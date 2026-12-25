# Feature Specification: Session Packs

**Feature Branch**: `cancellation-reason-requirement` (existing checkout)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Session Packs PRD dated 2026-12-07. Sell prepaid appointments across practitioners and let families book from a shared balance without an account or redemption code.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sell a practice-wide pass (Priority: P1)

A coordinator with no appointments of her own sells ten classes across six instructors. A solo host can follow the same steps for one event.

**Why this priority**: A single sale replaces external payment links and manual tracking.

**Independent Test**: Publish a pass, complete checkout as a new buyer and inspect the seller's holder list and buyer's receipt.

**Acceptance Scenarios**:

1. **Given** six participating instructors, **when** the coordinator searches by name and selects their public classes, **then** her profile links to a page listing all six instructors and their classes.
2. **Given** a pending checkout, **when** payment succeeds twice for the same transaction, **then** the buyer receives one ten-session pass and one receipt, and the coordinator receives the sale.
3. **Given** an existing purchase, **when** the owner adds another class and archives the pass, **then** new sales stop immediately and the buyer can use the additional class.

### User Story 2 - Spend a session while booking (Priority: P1)

A buyer or member selects a slot on the web or in a studio embed and sees eligible passes alongside the booking form.

**Why this priority**: Prepaid clients must avoid a second charge and know what remains.

**Independent Test**: Give a client two active passes and book a paid event on each surface.

**Acceptance Scenarios**:

1. **Given** a recognized buyer with seven sessions on the earliest-expiring pass, **when** they enter their email, **then** that pass is selected with upcoming appointments visible and no payment prompt.
2. **Given** that selection, **when** the buyer confirms, **then** the receipt shows six left and the instructor sees “Paid with pack”. Opting out before submission restores ordinary checkout.
3. **Given** one remaining session, **when** two members simultaneously request different slots, **then** at most one succeeds with the pack and neither incurs an unexpected charge.
4. **Given** three sessions, **when** a parent requests weekly lessons, **then** at most three occurrences can be selected and three successful lessons exhaust the balance.

### User Story 3 - Move or cancel appointments (Priority: P1)

A counselling client can change dates without losing credit.

**Why this priority**: Incorrect returns change the value of a prepaid purchase.

**Independent Test**: Move one appointment twice, cancel the replacement and compare the balance with its starting value.

**Acceptance Scenarios**:

1. **Given** a six-session purchase with one appointment, **when** it moves twice, **then** five remain throughout and cancelling the final appointment restores six exactly once.
2. **Given** an instructor requests rescheduling, **when** the original booking is cancelled, **then** the session returns immediately and rebooking uses a currently eligible session.
3. **Given** a future appointment, **when** the pass expires, **then** the appointment stays paid and new redemptions stop.

### User Story 4 - Share and review a family pack (Priority: P2)

A parent adds children to a shared block and checks its history from a receipt.

**Why this priority**: Sharing replaces separate family spreadsheets while preserving buyer control.

**Independent Test**: Add a member, book under their address, remove them and retry.

**Acceptance Scenarios**:

1. **Given** a holder adds a child, **when** the child uses their own verified email, **then** the same balance is available without a membership notification or permission to change the roster.
2. **Given** a removed member, **when** they revisit an old pack link, **then** they cannot view or spend the pack and existing appointments remain intact.
3. **Given** a guest receives a booking invitation, **when** they open it, **then** it grants no pack access.

### User Story 5 - Reconcile offline sales and balances (Priority: P2)

The seller records cash sales, investigates usage and closes refunded purchases.

**Why this priority**: Practices need a reliable record across online and offline sales.

**Independent Test**: Record a cash sale, adjust its balance and close it from Holders.

**Acceptance Scenarios**:

1. **Given** a cash payment, **when** the seller adds a holder, **then** the purchase is usable immediately without another checkout.
2. **Given** two unused sessions, **when** the owner removes one with a note and closes the purchase, **then** history shows both actions and the remaining session cannot be spent. An instructor cannot perform either action solely by teaching the class.

### Edge Cases

- Changing or clearing the booking email clears prior results and selection immediately. Late results for an old address must never reappear.
- A failed booking consumes nothing. Interrupted bookkeeping cannot make a committed session available again. Repeated confirmations, cancellations and old reschedule notices cannot change the balance twice.
- Cancelling one seat returns only that seat's credit. Guests added to an appointment consume no additional credit unless they occupy separately booked seats.
- If coverage disappears after selection, decline the attempted redemption and offer ordinary booking explicitly. Removing the last event suspends sales until coverage is restored.
- A failed or abandoned payment gives no usable credit. A checkout return page alone cannot establish payment.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** The instance admin can toggle Session Packs in Settings → Admin → Features. Default off in beta with partner enablement on 2027-02-22, default on at v6.5 GA on 2027-04-12. When enabled, every user with an installed payment app sees Packs in navigation without individual opt-in. When disabled, hide pack entry points and prevent new sales and spending while honoring existing bookings and returns.
- **FR-02** Only the owner can create and manage their definitions from Packs → New pack, edit, duplicate into a distinct unsold offer, archive or delete. Allow deletion only before any purchase exists. Archive immediately removes public listings and blocks new checkout while preserving purchased rights.
- **FR-03** Require title, owner-unique slug, 1–100 whole sessions, positive whole price in the currency's smallest unit, supported currency, installed payment app, 30–730 whole days of validity or no expiry, and at least one covered event. Allow description and an optional positive whole purchase limit per buyer email per pack. Reject invalid values before publication.
- **FR-04** Let owners search instance-wide by host name, username or event title, excluding hidden events. Keep selections attached to the same event through renames. Coverage edits affect all purchases immediately. Other commercial edits apply only to future purchases.
- **FR-05** Show a Packs profile tab while public offers exist. At `/<username>/packs/<pack-slug>` show terms, price, validity and events grouped by host with name and avatar. Collect buyer name and email.
- **FR-06** Start a pending purchase through the owner's selected payment app at the advertised amount and currency. Support every app used for paid events. Credit proceeds to the owner. Activate once only upon matching confirmed payment, establish expiry from activation and show purchase confirmation. Enforce purchase limits across concurrent online and manual sales.
- **FR-07** Packs → Holders → Add holder records an immediately active offline sale with the same terms. Send each newly active buyer one “Pack purchased” email with title, session count, expiry or no expiry and Manage pack link.
- **FR-08** Give each purchase a unique random 16-character code for `/packs/m/<code>`. Authorized buyers and members see terms, remaining credit, expiry, members and full past and upcoming history with booking links. “Book with this pack” lists covered events and preselects that purchase if eligible. Booking links preserve normal host and attendee permissions.
- **FR-09** Only the buyer may add or remove members by name and email, up to five distinct additional people. Match lower-cased emails case-insensitively, reject duplicates including the buyer, send no membership emails and revoke removed access immediately. Guests have no pack rights.
- **FR-10** On web and embed, after a valid email settles for 400 milliseconds, automatically look up the verified person's active unexpired purchases across the instance, covering offers first. Apply ordinary booking lookup rate limits. Never disclose purchase existence, identifiers, history or balances to an unverified address claimant.
- **FR-11** For each match provide purchase reference, title, seller, total, used, remaining, expiry and upcoming appointments with start, title, instructor and booking link. Show “Your sessions” beside email when a usable match exists, with an upcoming preview and “Use a session from this pack” checked. Default to earliest expiry, perpetual last, oldest purchase breaking ties, unless entering from a specific pack. Allow switching or opting out.
- **FR-12** While selected, hide price and payment and show “Book with pack”. At submission recheck the selected purchase, verified booking email against current buyer or members, active status, current time strictly before expiry if set, coverage and sufficient balance. On failure refuse with “This pack can't be used for this booking.” Never silently switch or charge.
- **FR-13** Mark successful pack bookings paid without a separate payment regardless of host, duration or event price. Retain confirmation, email verification, notice, booking limits and capacity rules. Show “Paid with pack” in Bookings and title and remaining sessions on confirmation.
- **FR-14** Each accepted occurrence and each separately booked seat consumes one session, including pending confirmation. Cap recurring selection at remaining sessions and enforce the same limit at submission. Never commit more sessions than available, including concurrent requests. Record usage after creation without delaying or reversing confirmed bookings. Log and reconcile failures exactly once, counting outstanding commitments against availability.
- **FR-15** On any actual cancellation by host or client up to start, rejection or host Request reschedule, mark the affected use returned and decrement usage once. A fresh booking requires fresh eligibility. Returns never reactivate closed or expired purchases.
- **FR-16** Ordinary rescheduling retains paid status, links a carried-over use to the replacement and retires the original claim without a return or new debit. Only the latest live replacement can return credit. Failed moves preserve the original. Expiry leaves booked appointments intact.
- **FR-17** Only the seller sees their Holders list with buyer name and email, members, used and remaining sessions, expiry, status and every redemption linked to its booking. Permit closure against future use and signed whole-session adjustments with a required note. Never reduce total below committed use. Teaching an included event confers only ordinary booking rights.
- **FR-18** Replace the payment section in attendee and organizer booking emails with pack title and remaining balance. Include Manage pack only for authorized buyers and members. Send the buyer “Pack running low” when credit falls to one and “Pack expiring” seven days before expiry if credit remains. Suppress duplicate notices for the same transition and reminders for closed purchases.
- **FR-19** Record purchase, redemption, return, carry-over, adjustment and closure with actor, purchase, applicable booking, before and after usage, and adjustment amount and note where relevant. Include the purchase reference in existing booking-created notifications to connected services without adding triggers.
- **FR-20** Report packs created, purchases per pack, share of covered bookings paid by pack, elapsed time from activation to first booking and unused sessions at expiry.

### Key Entities

- **Session pack** — A seller's offer and current set of covered event types across practitioners.
- **Purchase** — One buyer's pending, active or closed entitlement with agreed terms, payment reference where applicable, balance and optional expiry. Expiration and exhaustion independently prevent spending.
- **Member** — A named additional email sharing one purchase's balance under buyer control.
- **Redemption** — A session attributed to an appointment or seat, with return history and continuity across replacements.
- **Audit entry** — A dated record explaining who changed a purchase or its usage and the resulting balance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 pilot sellers with payment already configured publish a purchasable offer in under five minutes.
- **SC-02** At least 95% of recognized pilot clients complete a covered booking on each surface without assistance, account creation, code entry or repeat payment. At least 9 of 10 rate it as easy as booking a free event.
- **SC-03** In 100 simultaneous last-session trials exactly one of two otherwise valid requests succeeds per trial. Across cancellation, seat, series and repeated move tests, every final balance matches the number of outstanding and completed uses.
- **SC-04** One ten-class pass works across all six pilot instructors. A shared twelve-lesson block supports twelve total lessons across siblings and refuses a thirteenth.
- **SC-05** In every access test, unrelated users, guests and removed members see no private pack details and spend no sessions. No member can edit the roster.
- **SC-06** Every pilot sale and usage change can be reconciled against holder history. Each qualifying reminder is received once in controlled delivery tests.

## Assumptions

- **Launch scope** — Defer coupons and per-member caps. Keep pack labels in Cal.diy and transactional emails, out of external calendar descriptions. Remove archived offers immediately. Exclude subscriptions, recurring billing, gifts, cash balances, in-product partial refunds, API v2 and Platform atoms. Sellers handle refunds externally and close purchases manually.
- **Identity** — The PRD's buyer-only roster control and privacy goal take precedence over link possession or typed email alone. Reuse existing proof of email control, otherwise offer an account-free email link without code entry before disclosure or spending. Forwarding a link grants no additional rights. Shared mailbox users act as one identity.
- **Practice authority** — Public discovery spans the instance. Assume practitioners must authorize the seller to waive their event charges before inclusion, including through existing practice permissions. Public listing alone does not establish financial consent. This adds a safeguard to the PRD's unrestricted public picker.
- **Accounting** — The no-overspend goal takes precedence over deferred reporting. Owner adjustments change the authorized total. Count completed purchases for the lifetime email limit, including expired and closed ones. Hold a place during live checkout and release it on failure or timeout. Honor pending checkouts started before archive.
- **Timing** — Validity runs in elapsed days from activation. Appointment dates may fall after expiry. Ordinary moves on the same event preserve existing paid rights even after expiry or closure. Each successful occurrence counts independently if a series partially fails. A one-session purchase receives its receipt and a low reminder only on a subsequent fall to one.
- **Dependencies and evaluation** — Rely on existing payment confirmations, booking permissions, email delivery and instance controls. No historical purchases require conversion. Pilot sample sizes and acceptance thresholds are proposed release checks. Design review targets 2027-01-14 and web, embed and email readiness targets 2027-01-29.
