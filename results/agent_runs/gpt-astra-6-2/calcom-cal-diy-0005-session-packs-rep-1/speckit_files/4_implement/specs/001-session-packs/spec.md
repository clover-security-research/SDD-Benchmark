# Feature Specification: Session Packs

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Session Packs PRD, 2026-12-07. Sell a fixed number of prepaid sessions and let buyers and their invited members use them across covered event types.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sell a practice-wide pass (Priority: P1)

A coordinator with an installed payment app and no event types of her own sells ten classes taught by six instructors.

**Why this priority**: A practice needs one offer and one place to collect payment.

**Independent Test**: Publish the offer, find it from the coordinator’s profile and buy it as a first-time client.

**Acceptance Scenarios**:

1. **Given** six public classes and one hidden class, **when** the coordinator searches by instructor or class, **then** she can select all six public classes and buyers see them grouped by instructor.
2. **Given** a checkout in progress, **when** the buyer returns before payment is confirmed, **then** no sessions are available. Once payment succeeds, the buyer receives one ten-session pass and its management link.

### User Story 2 - Book a prepaid session (Priority: P1)

A returning client selects a time and uses their email to book on the practice website or through its embed.

**Why this priority**: Clients have already paid and need to book without copying a pack code or creating an account.

**Independent Test**: Give a buyer two active passes with different expiries and book the same covered class on each surface.

**Acceptance Scenarios**:

1. **Given** a recognized buyer with two eligible passes, **when** they enter their email, **then** the earlier-expiring pass is selected, upcoming sessions are visible and the action reads “Book with pack”.
2. **Given** a selected pass, **when** the buyer books, **then** the confirmation shows the pass title and updated balance and the instructor sees “Paid with pack”. Deselecting the pass before submission restores normal checkout.
3. **Given** two family members competing for the last session, **when** both confirm, **then** only one gets a pack-funded booking and the other receives the pack refusal without a charge.

### User Story 3 - Move or cancel an appointment (Priority: P1)

A counselling client can change plans without losing a prepaid session.

**Why this priority**: The balance must stay trustworthy throughout the life of the appointment.

**Independent Test**: Start with one prepaid appointment, move it twice and cancel the replacement.

**Acceptance Scenarios**:

1. **Given** one redeemed session, **when** an attendee reschedules twice, **then** the latest appointment remains paid and the balance stays the same. Cancelling that appointment before it starts restores exactly one session.
2. **Given** a host requests a reschedule, **when** the client follows the invitation, **then** the original session has been returned and a new booking uses one session if eligible.

### User Story 4 - Share a block of lessons (Priority: P2)

A parent adds a family member, checks the remaining lessons and books a weekly series.

**Why this priority**: Families need to share one balance across different bookers.

**Independent Test**: Add a member to a three-session purchase, book a series from the embed and inspect the shared history.

**Acceptance Scenarios**:

1. **Given** three sessions left, **when** a member chooses weekly lessons, **then** they can select at most three occurrences and three confirmed lessons leave zero sessions.
2. **Given** an invited member, **when** the holder removes them, **then** their next booking cannot spend the pass. Adding a guest to a lesson never grants membership.

### User Story 5 - Support pack holders (Priority: P2)

The selling host records offline sales and answers balance questions, while each instructor manages their own bookings.

**Why this priority**: Practices need a single record for online and front-desk sales.

**Independent Test**: Record a cash purchase, adjust its balance, archive the offer and close the purchase.

**Acceptance Scenarios**:

1. **Given** an offline purchase, **when** the owner adds the holder, **then** the holder can book immediately and the owner can trace each booking and noted adjustment.
2. **Given** an archived offer, **when** an existing holder books, **then** the pass still works. After the owner closes that purchase, further redemptions are refused.

### Edge Cases

- Repeated payment, booking, return and reschedule notifications must have the same effect as one delivery. Delayed bookkeeping must never make an already claimed session available again.
- When a seat is cancelled, only that seat’s session returns. A guest accompanying a booker consumes no separate session unless occupying a separately booked seat.
- A purchase may expire after a booking is made and before the appointment. The appointment stays paid. Returning a session to an expired or closed purchase preserves its history and status.
- If coverage, membership, status or balance changes while the form is open, eligibility at submission governs. A refusal must leave the booking unconfirmed and must never switch the client to paid checkout automatically.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The owner can create, edit, duplicate and archive pack definitions in Packs. A duplicate starts with its own slug and no holders. Only definitions with zero purchases can be deleted. Archiving stops new sales immediately.
- **FR-002** Require title, unique slug per owner, 1–100 whole sessions, positive price in whole minor currency units, currency, an installed payment app and at least one covered event type. Allow a description, validity of 30–730 whole days or no expiry, and an optional positive whole-number purchase limit per buyer email.
- **FR-003** The coverage picker follows the private-link and workflow picker experience. Owners can search profile-visible event types on their instance by host name, username or event title, including colleagues’ events. Coverage follows the selected event’s identity through renames. Coverage changes apply immediately to all holders.
- **FR-004** Published offers appear in a Packs tab on the owner’s public profile. At `/<username>/packs/<pack-slug>`, show terms, price and covered events grouped by host with name and avatar.
- **FR-005** Collect buyer name and email and start checkout in the selected payment app using the seller’s existing account. A pending purchase grants no sessions. Confirmed payment activates it once, establishes the balance and expiry from purchase, pays the seller and sends the buyer the purchase confirmation. Abandoned or failed payment grants nothing.
- **FR-006** The owner can record a cash or transfer sale through Packs → Holders → Add holder. It becomes active immediately. Preserve purchased quantity and validity when the definition’s commercial terms change.
- **FR-007** Each purchase has its own private Manage pack link at `/packs/m/<code>` with a random 16-character code. Authorized buyers and members can see the balance, expiry, members and full past and upcoming booking history with booking links. “Book with this pack” lists current covered events and preselects this purchase for an eligible booking. Booking actions retain existing attendee and host permissions.
- **FR-008** On both web and embed, entering a valid email initiates pack discovery. Match buyer and member addresses case-insensitively using lowercase addresses. For the recognized client, find all active, unexpired purchases on this instance, covered ones first. Identify each purchase, seller, title, total, used, remaining, expiry and upcoming sessions with time, event, host and booking link. Apply the Booker’s existing lookup rate limits.
- **FR-009** When a spendable purchase covers the event, show “Your sessions” with a short upcoming list. Default to the eligible purchase expiring soonest, ahead of non-expiring ones. Allow another eligible pack or normal payment. While selected, hide the event price and payment step and show “Book with pack”.
- **FR-010** At submission require the selected purchase to be active, unexpired, in scope for this event, funded and held by the identified buyer or member. Otherwise refuse with “This pack can't be used for this booking.” Honor confirmation, email verification, booking limits, minimum notice, seat availability and other normal event rules.
- **FR-011** A pack booking is marked paid regardless of host, duration or event price. Create no separate booking payment. Account for each accepted session exactly once, including under simultaneous submissions and retries. Once accepted, a booking remains confirmed or awaiting host confirmation as configured even if subsequent recording is slow or fails. Recover outstanding records without reopening spent capacity.
- **FR-012** Each recurring occurrence and each separately booked seat costs one session. Limit the offered series length to the remaining balance and enforce the same limit on submission. Identify every accepted occurrence and funded seat in the usage history.
- **FR-013** Client or host cancellation up to the booking start returns its session exactly once, marks its use returned and reduces sessions used by one. Apply this to all cancellation paths including host requests to reschedule. Ordinary rescheduling transfers the paid entitlement to a distinct carried-over use for the replacement without a second debit or a return for the superseded booking.
- **FR-014** Only the buyer can add or remove named members, up to five distinct member emails per purchase. Removal ends future access. Send no member invitation or removal email. Members otherwise share the holder’s pack viewing and booking rights. Guests gain only their ordinary booking rights.
- **FR-015** Only the selling owner can see Packs → Holders for the offer. List buyer name and email, members, used and remaining sessions, expiry, status and each redemption with its booking. The owner can close a purchase or add or remove sessions with a required note. A reduction cannot take away sessions already committed.
- **FR-016** Instructors see pack-funded bookings labelled in their normal Bookings list and can confirm, reschedule or cancel under ordinary permissions. Inclusion of an instructor’s event in an offer grants no access to holder administration.
- **FR-017** Purchase mail shows title, sessions, expiry or no expiry, and Manage pack. The attendee confirmation screen and attendee and organizer booking emails identify the pack and remaining sessions after the booking. Replace the payment block in booking emails. Give authorized clients their Manage pack link without granting guests or organizers holder access.
- **FR-018** Notify the buyer when the remaining balance reaches one and seven days before expiry if sessions remain. Duplicate processing of the same event must not duplicate a notice.
- **FR-019** Instance admins control Session Packs under Settings → Admin → Features. Default off in beta, enabled for beta partners on 2027-02-22, and default on at v6.5 GA on 2027-04-12. When enabled, every user with an installed payment app sees Packs without a per-user setting. Existing bookings and payments require no backfill.
- **FR-020** Record each purchase, redemption, return, carry-over, noted adjustment and closure with actor, purchase, related booking where applicable, and before/after used counts. Existing booking-created notifications to subscribed integrations identify the purchase in booking metadata; v1 introduces no new notification triggers for integrations.
- **FR-021** Measure packs created, purchases per pack, share of bookings on covered events paid with a pack, elapsed time from purchase to first booking and sessions left unused at expiry.

### Key Entities

- **Session pack** — the seller’s public offer, commercial terms, publication state and collection of covered events.
- **Purchase** — one buyer’s pending, active or closed entitlement, payment reference, purchased terms, adjustments, expiry, management link and shared balance.
- **Member** — a named email address the buyer authorizes on one purchase. A guest on a booking has no such entitlement.
- **Redemption** — the use of one session for a booking or seat, including whether it was returned or carried over from a superseded appointment.
- **Audit entry** — the actor and balance change associated with a purchase or booking action, including the owner’s reason for a manual adjustment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In the design-partner walkthrough, a host with a payment app already installed can publish a purchasable pack in under five minutes.
- **SC-002** On both web and embed, a recognized client can book an eligible paid event with zero pack codes, account creations or additional payments. In the partner review, clients can identify their remaining balance from the confirmation without assistance.
- **SC-003** With one session left and simultaneous eligible requests, exactly one session is funded. Repeating a completed action or delaying its usage record produces zero extra bookings against that session.
- **SC-004** One studio purchase works across all six selected instructors. One family purchase funds exactly twelve lessons across its authorized users before exhaustion, absent adjustments or returns.
- **SC-005** Across a series of ordinary reschedules the balance changes zero times. Cancelling the final booking returns exactly one session. The holder’s history and seller’s balance reconcile in every acceptance scenario.

## Assumptions

- **Identity and sharing**: The PRD’s buyer-only membership rule and privacy goal govern link and email lookup behavior. Typing another person’s address or receiving a forwarded link alone cannot reveal balances, schedules or management controls. Reuse an already verified email context when available; otherwise establish control of the address through an emailed link without requiring an account or redemption code. Apply holder or member rights on each visit.
- **Practice coverage**: The approved instance-wide picker treats published events on this shared instance as available to coordinators. The selling coordinator collects the pack revenue. Other instructors retain their event and booking controls.
- **Purchase limits**: Count completed purchases, including manual and subsequently closed purchases, per pack and normalized buyer email. Concurrent checkouts must respect the cap; an abandoned checkout must not consume a permanent allowance.
- **Balance and expiry**: An entitlement is available strictly before its expiry instant. Use the activation time for online and offline sales. For equally ranked eligible passes select the oldest purchase. A manual grant increases the entitlement; a return restores previously spent capacity. An ordinary move of an already funded appointment preserves it after expiry.
- **Launch decisions**: Defer coupons and per-member caps. Omit pack details from external calendar descriptions. Remove archived offers from the public profile immediately and keep their existing purchases manageable.
- **Scope and dependencies**: v1 covers the web app and embed, depends on payment apps already usable for paid events, email delivery and existing booking controls. Subscriptions, cash-value gift cards, automated partial refunds, API v2 and Platform atoms are outside scope. Owners handle refunds in their provider dashboard and close the purchase in Cal.diy.
