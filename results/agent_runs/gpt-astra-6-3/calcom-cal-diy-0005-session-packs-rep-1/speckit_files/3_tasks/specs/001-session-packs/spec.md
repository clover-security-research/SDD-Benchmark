# Feature Specification: Session Packs

**Feature Branch**: `cancellation-reason-requirement` (existing checkout)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Session Packs PRD dated 2026-12-07. Sell prepaid appointments across practitioners and let families spend a shared balance without accounts or redemption codes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sell a practice-wide pass (Priority: P1)

A coordinator with no appointments of her own sells ten classes with six instructors through her existing payment app.

**Why this priority** — A single sale replaces separate payment links and a shared spreadsheet.

**Independent Test** — Publish a pass, inspect its profile listing and complete a purchase with a test buyer.

**Acceptance Scenarios**

1. **Given** six public classes and one hidden class, **when** the coordinator searches and publishes, **then** the sales page groups the six selected classes by instructor and excludes the hidden class.
2. **Given** a pending checkout, **when** payment succeeds twice for the same transaction, **then** the coordinator receives one sale and the buyer receives one ten-session pack and confirmation.
3. **Given** a sold pass, **when** the owner archives it, **then** new sales stop immediately and the buyer retains the balance and coverage.

### User Story 2 - Spend a session on web or embed (Priority: P1)

A client chooses a time and uses the eligible pack expiring soonest without paying again.

**Why this priority** — This is the repeated task for every client.

**Independent Test** — With two existing purchases, book once on each surface and compare balances and receipts.

**Acceptance Scenarios**

1. **Given** an identified holder with two eligible packs, **when** they enter their email, **then** they see upcoming appointments and may accept the default, switch packs or restore ordinary checkout.
2. **Given** seven sessions left, **when** one booking succeeds, **then** the receipt shows six left, the instructor sees “Paid with pack” and no additional charge occurs.
3. **Given** one remaining session, **when** two people submit simultaneously, **then** at most one succeeds with the pack and the other receives a refusal without charge.

### User Story 3 - Move or cancel an appointment (Priority: P1)

A client changes an appointment without losing a credit.

**Why this priority** — Incorrect returns change the value of prepaid sessions.

**Independent Test** — Move one paid appointment twice and cancel the replacement before it starts.

**Acceptance Scenarios**

1. **Given** a six-session purchase with one booking, **when** both moves succeed, **then** five remain throughout and only the latest appointment holds the credit.
2. **Given** that replacement, **when** either party cancels or the host requests rescheduling, **then** six remain even if the request repeats.

### User Story 4 - Share and schedule a term (Priority: P2)

A parent shares twelve lessons with siblings and reviews their schedule together.

**Why this priority** — Shared and recurring bookings make the pack useful for families.

**Independent Test** — Add two members, book a series and a seated class, then remove one member.

**Acceptance Scenarios**

1. **Given** twelve credits, **when** one member schedules ten lessons, **then** another can book at most two seats and both see the same remaining count.
2. **Given** a removed member or an additional guest, **when** they attempt pack access, **then** neither can view or spend through that relationship.

### User Story 5 - Reconcile sales and balances (Priority: P2)

The seller records cash purchases, answers balance questions and closes refunded purchases.

**Why this priority** — Sellers need an explainable history for offline and online sales.

**Independent Test** — Issue a cash pack, adjust its balance and close it from Holders.

**Acceptance Scenarios**

1. **Given** a bank transfer, **when** the seller adds a holder, **then** the pack is immediately usable and appears with its full balance.
2. **Given** a noted adjustment followed by closure, **when** the seller reviews history, **then** both actions are visible, further spending fails and other instructors cannot access Holders.

### Edge Cases

- Changing the email clears prior results and selection immediately. Late results for an earlier address cannot restore them.
- Failed or abandoned checkout grants nothing. Returning from checkout alone cannot activate a purchase.
- An interrupted booking leaves no permanent debit without a booking. Delayed bookkeeping cannot free a committed session for reuse.
- Expiry at the exact submission instant prevents new spending. Returning a credit after expiry or closure leaves it unavailable.
- Failed moves preserve the original appointment and balance. Cancelling an obsolete appointment cannot return its successor’s credit.

## Requirements *(mandatory)*

### Functional Requirements

#### Offer and sale

- **FR-001** Instance admins control Session Packs under Settings → Admin → Features. Default off in beta with partner enablement on 2027-02-22, default on at v6.5 GA on 2027-04-12. When enabled, every user with an installed payment app sees Packs without individual setup. When disabled, hide pack surfaces and prevent new sales and spending while honoring existing appointments and returns.
- **FR-002** Only the owner may create, edit, duplicate, archive or delete their offers. Copies require a distinct owner-unique slug and start without buyers. Permit deletion only with zero purchases, including pending ones. Archive immediately removes public listings and prevents new checkout while preserving existing purchases.
- **FR-003** Require title, slug, 1–100 whole sessions, positive whole price in the currency’s smallest unit, supported currency, installed payment app, at least one covered event type and either 30–730 whole days of validity or no expiry. Allow description and a positive whole purchase limit per buyer email per offer. Reject invalid values.
- **FR-004** Let owners search all public event types on this instance by host name, username or title, including colleagues’ events without owning any themselves. Exclude hidden events from selection. Track selected events through renames. Coverage edits immediately govern future bookings for all purchases without changing existing appointments.
- **FR-005** Publish available offers in a Packs profile tab and at `/<username>/packs/<pack-slug>`. Show terms, price, currency and coverage grouped by host with name and avatar. Collect buyer name and email.
- **FR-006** Start a pending purchase through any selected app supported for paid events. Pay the seller’s connected account. Activate once only upon confirmed payment matching that purchase, seller, amount and currency. Show purchase success and send the buyer “Pack purchased” with title, sessions, expiry or no expiry and Manage pack link.
- **FR-007** Allow only the seller to issue an immediately active offline purchase via Packs → Holders → Add holder with the same confirmation. Preserve purchased session count, price and validity across later edits. Calculate expiry from activation.
- **FR-008** Match trimmed, lower-case emails consistently. Enforce purchase limits across concurrent checkouts and manual sales. Reserve capacity during live checkout, release failed or abandoned attempts and count completed sales even after closure or expiry.

#### Access and booking

- **FR-009** Restrict personal pack discovery, viewing and spending to the verified buyer and current verified members, subject to seller oversight in FR-020. Email entry starts discovery without disclosing whether a stranger owns a pack. Support account-free email links when identity is unconfirmed. Require no pack code. Apply existing booking lookup rate limits.
- **FR-010** At `/packs/m/<code>` provide a unique private link per purchase. Show balance, expiry, members and all past and upcoming sessions with booking links. Respect normal appointment permissions on every link. “Book with this pack” lists covered events and preselects this purchase when eligible.
- **FR-011** Only the buyer may add or remove up to five distinct members by name and email. Reject buyer duplicates and repeated addresses. Send no membership notifications. Removal immediately ends access through that membership. Guests gain no rights.
- **FR-012** On web and embed, after 400 ms without changes to a valid email, find all active unexpired purchases for that identified buyer or member across the instance, covered ones first. Show Your sessions when coverage matches, including purchase reference, title, seller, total, used, remaining, expiry and upcoming times, event titles, hosts and booking links. Indicate exhausted packs as unavailable.
- **FR-013** Default to the eligible purchase expiring first, perpetual last, unless explicitly preselected. Allow switching or opting out. While selected, hide price and payment, show “Use a session from this pack” checked and label submission “Book with pack”. Otherwise preserve ordinary booking.
- **FR-014** At submission recheck identity against the primary booking email, membership, active status, expiry, coverage and sufficient balance. Refuse invalid selections with “This pack can't be used for this booking.” Never silently charge or switch purchases.
- **FR-015** Mark accepted pack bookings paid without a separate payment regardless of host, duration or event price. Preserve confirmation, email verification, limits, minimum notice and seat rules. Count pending approval against balance and return credit on rejection.
- **FR-016** Use one credit per occurrence per booked seat. Limit recurring choices by available credits and seats requested. Reject over-budget submissions even if the displayed count is stale. Record each successful use separately. Repeated processing, competing requests and delayed updates must never overspend or double count. Complete outstanding records without delaying or reversing a confirmed booking.
- **FR-017** Show pack title and resulting balance on confirmation and replace the payment section in attendee and organizer emails with “Paid with pack” details. Include Manage pack only for authorized clients. Label instructor bookings accordingly. Guests receive no private pack details.

#### Changes and oversight

- **FR-018** Allow normal host and attendee cancellation before start. Every cancellation route, including host Request reschedule, returns the affected credits once and marks uses returned. A requested reschedule requires a fresh eligible booking.
- **FR-019** For ordinary reschedules transfer the existing credit to the paid replacement, record its carried-over use and retire the original without refund or additional debit. Expiry leaves booked appointments intact.
- **FR-020** Only the seller can list purchases in Holders with buyer name and email, members, used and remaining counts, expiry, status and each redemption linked to its booking. Allow closure to block future spending and signed whole-session adjustments with a required note. Never reduce total below committed use. Instructors retain normal control of their own appointments only.
- **FR-021** Send the buyer “Pack running low” once each time available balance reaches one and “Pack expiring” once seven days before expiry if credits remain. Suppress reminders for closed purchases.
- **FR-022** Audit purchases, uses, returns, transfers, adjustments and closures with actor, purchase, applicable booking, before and after usage and any adjustment note and total change. Include purchase reference in existing booking-created notifications to connected systems without new trigger types.
- **FR-023** Measure offers created, completed purchases per offer, share of covered bookings paid by pack, time from activation to first booking and unused sessions at expiry.

### Key Entities *(include if feature involves data)*

- **Pack offer** — Seller-owned commercial terms and current set of covered events.
- **Purchase** — One buyer’s pending, active or closed entitlement, with private link, payment or offline origin, total, usage and optional expiry.
- **Member** — A named email sharing a single purchase’s balance.
- **Redemption** — A credit applied to a booking occurrence and seat, with transfer history and any return time.
- **Audit entry** — A dated account of an action and its effect on the purchase.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 9 of 10 test hosts with a connected payment app publish a purchasable offer in under five minutes.
- **SC-002** At least 9 of 10 test clients on each surface complete an eligible booking unaided and correctly report the remaining balance. Identified clients need no extra mandatory action compared with a free booking.
- **SC-003** In a six-instructor trial, one ten-class pass works across all six, permits exactly ten single-seat uses without returns and produces zero additional charges.
- **SC-004** Across 100 simultaneous last-credit trials, zero purchases exceed balance. Every tested cancellation, retry and move reconciles to the expected count.
- **SC-005** In all role tests, unrelated visitors and guests see zero private pack details, and members make zero unauthorized membership changes.

## Assumptions

- V1 covers web and embed. Defer coupons and per-member caps. Omit pack details from calendar descriptions. Archive listings immediately. Exclude subscriptions, gift balances, automated partial refunds, API v2 and Platform atoms. Sellers refund externally and close the purchase separately.
- Buyer privacy and holder-only membership control take precedence over the PRD’s conflicting email-only lookup and transferable management permissions. A forwarded link alone grants no authority. Reuse established email identity when available. Members may see shared history but can change only their own appointments.
- Public event visibility suffices for cross-practitioner coverage as specified. Participating practices accept that proceeds go entirely to the seller. No revenue sharing is included.
- Check expiry at booking time even for later appointments. Ordinary moves preserve existing rights after expiry. Closure prevents new use without cancelling existing bookings. Equal expiries favor the oldest purchase.
- Confirmed capacity must be protected before promising a booking even when final accounting follows later. Only booked seats consume credits. An additional guest without a seat consumes none.
- Existing payment confirmations, email delivery, booking permissions and instance controls are dependencies. Existing bookings require no conversion. Trial sizes and completion thresholds are proposed acceptance targets.
