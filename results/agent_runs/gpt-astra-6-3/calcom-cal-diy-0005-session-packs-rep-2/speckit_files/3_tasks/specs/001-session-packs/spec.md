# Feature Specification: Session Packs

**Feature Branch**: Detached checkout (feature directory `001-session-packs`)
**Created**: 2026-12-24
**Status**: Draft
**Input**: Approved Session Packs PRD, 2026-12-07. A client buys a bundle once and books covered appointments across practitioners using an email address, without an account or redemption code.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sell a practice-wide pass (Priority: P1)

Inês runs a studio desk. She wants to sell ten classes with any of six instructors even though she teaches none herself.

**Why this priority**: One sale must replace the studio's external payment link and tracking sheet.

**Independent Test**: Publish a pass with six participating instructors, purchase it as a new visitor and compare the receipt with the seller's holder list.

**Acceptance Scenarios**:

1. **Given** a coordinator with a payment app, **When** she searches by instructor and class and publishes, **Then** her profile links to a sale page grouping the six classes by instructor with names and avatars.
2. **Given** a buyer who submitted a name and email, **When** payment remains pending, **Then** there are no spendable sessions. **When** success arrives twice, **Then** the buyer receives one ten-session pass and one purchase email.
3. **Given** a sold pass, **When** Inês adds a seventh instructor and archives the pass, **Then** the buyer can book with all seven, the profile listing disappears and the old sale link cannot start checkout.

### User Story 2 - Book without paying again (Priority: P1)

A returning client wants to see upcoming lessons and spend a session on the website or in the studio's embedded booking form.

**Why this priority**: Redeeming a prepaid session is the primary recurring client task.

**Independent Test**: Give a client two eligible purchases and one unrelated purchase. Repeat the same booking on each surface with fresh balances.

**Acceptance Scenarios**:

1. **Given** a recognized buyer with seven sessions left on the earliest-expiring eligible pass, **When** they enter their email, **Then** Your sessions shows that pass selected, its validity and upcoming bookings, and Book with pack replaces payment.
2. **Given** that selection, **When** the client books one appointment, **Then** the screen and email show the pass title and six left, the instructor sees Paid with pack and no additional charge occurs.
3. **Given** multiple passes, **When** the client selects another eligible pass, **Then** only that balance decreases. **When** they opt out before booking instead, **Then** normal pricing and checkout apply and all balances stay unchanged.
4. **Given** two family members trying to spend the last session simultaneously, **When** both submit, **Then** only one can book with it and the other sees a refusal without a charge.

### User Story 3 - Move or release an appointment (Priority: P1)

A counselling client needs to change appointment times without losing credit.

**Why this priority**: A balance error can cost the client a paid visit.

**Independent Test**: Start with a fully spent six-session purchase and move one future visit twice before cancelling it.

**Acceptance Scenarios**:

1. **Given** zero left, **When** the client moves the visit twice, **Then** only the latest appointment remains live, paid, with zero left.
2. **Given** that replacement, **When** the host or client cancels before the start and the cancellation is processed twice, **Then** exactly one session becomes available.
3. **Given** a host request to reschedule, **When** the client later rebooks, **Then** the original credit returns first and the new booking spends it once if still eligible.

### User Story 4 - Share a lesson block (Priority: P2)

A parent adds children to one twelve-lesson block and books weekly lessons.

**Why this priority**: Families need a common balance across people and dates.

**Independent Test**: Add two members, book a series, then remove one member and check access.

**Acceptance Scenarios**:

1. **Given** a holder's Manage pack page, **When** the holder adds two children, **Then** both can use their own addresses without invitation emails and neither can change membership.
2. **Given** four remaining sessions, **When** a member requests six weekly lessons, **Then** the form limits the series to four and confirming four leaves zero. Cancelling one restores one.
3. **Given** a removed member and a booking guest, **When** either tries to use the pack, **Then** neither receives access through that relationship and existing appointments remain intact.

### User Story 5 - Reconcile offline sales and balances (Priority: P2)

The seller records bank transfers, answers balance questions and closes refunded purchases.

**Why this priority**: These tasks let a practice retire its spreadsheet.

**Independent Test**: Add a cash buyer, adjust their balance, inspect history and close the purchase.

**Acceptance Scenarios**:

1. **Given** an offline payment, **When** the seller adds a holder, **Then** the purchase is usable immediately and the buyer gets a receipt.
2. **Given** two remaining sessions, **When** the seller removes one with a note, **Then** history explains the change and the buyer receives the low-balance notice.
3. **Given** a closed purchase, **When** a client submits a previously opened booking form, **Then** redemption fails and the seller can still review past activity.

### Edge Cases

- Changing the email or event clears stale selections and private details immediately. A delayed result for the old address must never reappear.
- A failed booking leaves all credits available. A delayed activity entry cannot make a committed credit spendable again. Repeating the same confirmation never spends twice.
- Two seats on one date cost two sessions. An additional guest occupying no separate seat costs none. Cancelling one seat restores only its credit.
- At the expiry instant new spending stops. A visit booked earlier for a later date remains valid. Returning credit after expiry or closure updates history without reopening spending.
- If a covered event disappears, its replacement with the same title does not inherit coverage. With no bookable coverage, pause sales and retain purchase history.
- A failed move leaves the original booking and balance intact. Cancelling a superseded appointment never releases its replacement's credit.

## Requirements *(mandatory)*

### Functional Requirements

#### Publishing and rollout

- **FR-01**: Instance admins must control Session Packs in Settings → Admin → Features. Default off in beta, enable for design partners on 2027-02-22 and default on at v6.5 GA on 2027-04-12. Preserve explicit admin choices. When enabled, show Packs in left navigation to every user with an installed payment app, without individual opt-in.
- **FR-02**: Only the seller may create and manage their definitions, including edit, duplicate as a separate offer without purchases, archive and delete. Allow deletion only with no purchases, including pending ones. Archive immediately stops new sales and removes public listings while preserving purchased rights.
- **FR-03**: Require a title, seller-unique slug, 1–100 whole sessions, positive whole price in the currency's smallest unit, supported currency, installed payment app, at least one covered event and either 30–730 whole days of validity or no expiry. Allow an optional description and positive whole purchase limit per buyer email. Reject invalid saves with field-specific feedback.
- **FR-04**: Valid for must search across the instance by host name, username or event title, excluding hidden events. Coordinators need no events of their own. Track distinct events across renames. Coverage changes immediately govern new redemptions on all purchases without changing confirmed visits.
- **FR-05**: List available offers in a public Packs profile tab. At `/<username>/packs/<pack-slug>` show title, description, price, currency, count, validity and covered events grouped by host with name and avatar.

#### Purchase and access

- **FR-06**: Collect buyer name and email and start pending checkout through any selected app already supported for paid events. Pay the seller's connected account. Enforce the per-offer buyer limit across concurrent online and manual purchases, matching lower-cased addresses case-insensitively.
- **FR-07**: Activate once only on confirmed payment matching that checkout, seller, amount and currency. A return to the purchase screen alone grants no credit. Failed or abandoned payments grant none. Preserve the agreed count, price and validity through edits. Calculate expiry from activation.
- **FR-08**: Allow the seller to record offline sales through Packs → Holders → Add holder with immediate activation. On either activation send the buyer Pack purchased with title, count, expiry or no expiry and a unique Manage pack link at `/packs/m/<code>`.
- **FR-09**: Restrict private pack access to the verified holder and current members, apart from seller oversight under FR-21. Opening a link or entering an address alone must disclose no private information. Recognize previously verified addresses and offer account-free email link verification when needed. Preserve slot and form choices and leave normal booking available.
- **FR-10**: Manage pack must show remaining and total sessions, expiry, members and complete past and upcoming session history. Link to booking pages subject to ordinary booking permissions. Book with this pack must list covered events and preselect that purchase when eligible.
- **FR-11**: Only the buyer may add or remove up to five current members by name and email. Reject duplicates and the buyer's own address. Send no membership emails. Members share viewing and spending rights until removal. Guests gain no pack rights.

#### Booking and accounting

- **FR-12**: On valid email entry in web and embed, find all active unexpired purchases belonging to the verified buyer or member across the instance, covering offers first. Show Your sessions when an eligible purchase exists. Identify each by title, seller, total, used, remaining and expiry, with upcoming times, event titles, practitioner names and permitted booking links. Only eligible packs may be selected.
- **FR-13**: Default to the earliest eligible expiry, no expiry last, unless arriving with an eligible explicit choice. Allow switching and opting out. While selected hide price and payment, check Use a session from this pack and show Book with pack.
- **FR-14**: At submission recheck verified booking email, current membership or ownership, active status, unexpired validity, coverage and sufficient balance. On failure refuse with “This pack can't be used for this booking.” Never silently charge or substitute a purchase.
- **FR-15**: Mark accepted pack bookings paid without a separate payment regardless of host, price or duration. Preserve confirmation, email verification, booking limits, notice and seat rules. Pending approval consumes capacity and credit. Declining releases both.
- **FR-16**: Count one credit per booked seat per occurrence. Cap recurrence by remaining affordable occurrences and reject over-budget submissions even if availability changed. Track each occurrence and seat separately. Never commit more than the adjusted entitlement, including simultaneous bookings and retries. Delayed history updates must neither delay an otherwise secured booking nor reverse it.
- **FR-17**: Show Paid with pack in practitioner Bookings. Confirmation screens and attendee and organizer emails must replace payment details with pack title and remaining balance after booking. Include Manage pack only for authorized clients.
- **FR-18**: Every cancellation path, including host or attendee cancellation before start and host Request reschedule, must mark the affected use returned and restore it exactly once. Rebooking after a request requires fresh eligibility.
- **FR-19**: Ordinary rescheduling must carry the same paid credit to the replacement, record the transfer and retire the original use without returning or spending credit. Preserve this across repeated moves even at zero balance.
- **FR-20**: Expiry and closure must prevent fresh redemption while preserving existing bookings. No automatic refund occurs.

#### Operations and communication

- **FR-21**: Only the seller may inspect Packs → Holders for their offers, including buyer name and email, members, usage, remaining balance, expiry, status and every redemption with a booking reference. Allow closure and signed whole-session adjustments with a mandatory note, never reducing entitlement below usage. Practitioners retain ordinary booking controls without gaining holder-list access.
- **FR-22**: Email the buyer Pack running low when the available balance reaches one and Pack expiring seven days before finite expiry if credit remains. Suppress duplicate deliveries for the same transition and reminders for closed purchases.
- **FR-23**: Record each purchase, use, return, transfer, adjustment and closure with actor, purchase reference, applicable booking reference, used counts before and after, and adjustment note and balance change where applicable.
- **FR-24**: Measure packs created, purchases per pack, share of covered bookings paid by pack, time from activation to first booking and unused sessions at expiry. Existing booking-created notifications to connected services must carry the purchase reference for pack bookings. Introduce no new notification triggers for those services.

### Key Entities

- **Pack definition** — A seller's public offer, terms, purchase limit, publication state and current set of covered events.
- **Purchase** — One buyer's pending, active or closed entitlement with agreed terms, expiry, shared balance and private management link. Expiry and exhaustion independently limit use.
- **Member** — A named email address granted access to one purchase by its buyer.
- **Redemption** — One session applied to a booked seat on a particular date, with its transfer or return history.
- **Activity entry** — A record explaining who changed a purchase, when, why and how its balance changed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: At least 9 of 10 hosts with a connected payment app publish a purchasable offer in under five minutes without assistance.
- **SC-02**: At least 9 of 10 returning verified clients on each surface complete a covered booking unaided with no more steps than a free booking. At least 9 of 10 can explain their remaining balance from the confirmation.
- **SC-03**: In each of 100 trials where two people simultaneously try to spend the same final session on different bookings, exactly one booking succeeds and no extra charge occurs.
- **SC-04**: In a six-instructor trial, a single ten-session pass works across all six instructors and the client's and seller's balances agree after every booking, move and cancellation.
- **SC-05**: Across access trials with unrelated visitors, guests, removed members and non-owner instructors, zero unauthorized private views, membership changes or redemptions succeed.
- **SC-06**: A twelve-lesson family trial with two members accounts for all twelve credits after recurring bookings, individual cancellations and rebooking, with no duplicate reminders or charges.

## Assumptions

- **Launch scope** — Web and embed only. Defer coupons and per-member caps. Omit pack details from external calendar descriptions. Hide archived offers immediately and hide an empty profile tab. Exclude subscriptions, gift cards, cash balances, automated partial refunds, API v2 and Platform atoms. Sellers refund externally and close purchases manually.
- **Privacy** — The PRD's buyer protection and holder-only membership rules take precedence over unrestricted email lookup and transferable management privileges. First use on an unrecognized device may require an email link. No account or typed pack code is required. Shared history does not confer control over another person's booking.
- **Practice authority** — Public discovery alone cannot authorize waiving another practitioner's fees. Assume participating practitioners authorize the coordinator's coverage before sale, including additions to existing passes. Revenue stays with the coordinator.
- **Balance integrity** — Guaranteed capacity takes precedence over delayed bookkeeping. Only history may lag. A seller's documented additions count as new entitlement. Ordinary moves within the same event preserve existing rights after expiry or closure.
- **Commercial terms** — Count lifetime activated purchases including closed ones toward the limit. Pending checkouts reserve a place until failure or timeout. Honor already-started valid payments after archive. Break expiry ties by oldest activation. Send the low notice once per transition to one, including initial activation.
- **Dependencies** — Existing payment confirmation, email delivery, event visibility, booking controls and instance feature settings remain available. Disabling the feature stops new sales and spending while preserving existing appointments and returns. No historical bookings need conversion.
- **Evaluation** — Trial sizes and pass rates beyond the five-minute product goal are proposed acceptance targets for beta review.
