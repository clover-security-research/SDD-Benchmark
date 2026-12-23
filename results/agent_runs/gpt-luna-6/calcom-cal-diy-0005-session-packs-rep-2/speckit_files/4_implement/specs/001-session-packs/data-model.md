# Data Model: Session Packs

This is the proposed persistence model for the feature. Model and enum names are descriptive; implementation should follow the repository's Prisma naming conventions.

## Entities

### SessionPack

An owner's offer. The authenticated user who owns the configured payment credential owns the pack; the selected public events may belong to any practitioner in the instance.

| Field | Type / constraint | Notes |
|---|---|---|
| `id` | UUID/string primary key | Stable internal identifier. |
| `ownerUserId` | FK to `User` | Owner-scoped authorization and unique slug. |
| `slug` | string; unique with `ownerUserId` | Public sales URL segment. Normalize before persistence. |
| `title` | non-empty string | Public display name. |
| `description` | nullable string | Optional public description. |
| `sessions` | integer, 1–100 | Units included in each new purchase. |
| `price` | positive integer in minor currency units | Pack-only sale price. |
| `currency` | ISO currency code | Use the selected payment app's supported currency validation. |
| `validityDays` | nullable integer, 30–730 | Null means no expiry. |
| `paymentCredentialId` | FK/reference to configured `Credential` | Store the credential reference only; never expose its key. |
| `purchaseLimitPerEmail` | nullable positive integer | Limit applies to completed purchases for normalized email. |
| `status` | `DRAFT`, `PUBLISHED`, `ARCHIVED` | Archived offers cannot be purchased; existing purchases remain valid. |
| timestamps | created/updated, nullable `archivedAt` | Maintain normal Prisma timestamps. |

**Relationships**: One owner; one configured payment credential; many eligible event joins; many purchases. An offer may be deleted only if it has no purchases. Archive instead of deleting after first purchase.

**Validation**: `sessions` is 1–100; price is greater than zero; optional validity is 30–730; at least one eligible public event is required to publish; slug is unique per owner. Updates to eligible events affect only future booking eligibility.

### SessionPackEventType

Join entity linking a pack to an eligible public `EventType`.

| Field | Type / constraint | Notes |
|---|---|---|
| `sessionPackId` | FK to `SessionPack` | Cascade with offer deletion only when no purchases exist. |
| `eventTypeId` | FK to `EventType` | Current eligibility source. |
| `createdAt` | timestamp | Audit of when coverage was added. |

**Constraints**: Composite primary/unique key on `(sessionPackId, eventTypeId)`. Selection and publication validate that the event is public (`hidden = false`) and currently bookable according to existing event rules. A unique join avoids duplicate coverage.

### SessionPackPurchase

A buyer's pending or active entitlement. A purchase captures offer terms needed to preserve what was sold even if the offer is later edited.

| Field | Type / constraint | Notes |
|---|---|---|
| `id` | UUID/string primary key | Internal ID. |
| `sessionPackId` | FK to `SessionPack` | Keep existing purchases when the offer is archived. |
| `buyerName` | string | Used in holder view and emails. |
| `buyerEmail` | string | Display value supplied at checkout. |
| `buyerEmailNormalized` | lowercase/trimmed string | Case-insensitive lookup and purchase-limit key; indexed. |
| `sessionsPurchased` | integer | Snapshot of offer count at sale time. |
| `sessionsAvailable` | integer | Materialized available balance, atomically maintained with allocations and ledger entries. |
| `pricePaid` / `currency` | integer minor units / currency | Snapshot of completed purchase amount and currency. |
| `status` | `PENDING`, `ACTIVE`, `CLOSED`, `FAILED` | Only active, unexpired purchases can receive new allocations. |
| `purchasedAt` | nullable timestamp | Set after confirmed payment; set immediately for offline sale. |
| `expiresAt` | nullable timestamp | Derived from purchase time plus the offer validity snapshot. Null means no expiry. |
| `manageTokenHash` | unique hash | Hash of high-entropy bearer token; raw token is emitted only into the private management URL. |
| notification markers | nullable timestamps/keys | Prevent duplicate low-balance and expiry reminders. |
| timestamps | created/updated | Standard audit timestamps. |

**Relationships**: One offer, one buyer identity, zero to five members, one or more checkout payment records, allocations, and audit/ledger entries.

**Validation**: `PENDING` and `FAILED` are not redeemable. On successful payment, transition once to `ACTIVE`, set `purchasedAt`, compute `expiresAt` from the snapshotted validity, and set the initial available balance. Offline sale creates an active purchase immediately. Closed purchases cannot accept new allocations. An already accepted allocation remains valid after expiry or closure.

### SessionPackPurchasePayment

Provider-side checkout state for pack acquisition, separate from booking `Payment`.

| Field | Type / constraint | Notes |
|---|---|---|
| `id` | primary key | Internal row identifier. |
| `purchaseId` | FK to `SessionPackPurchase` | Purchase being paid for. |
| `appId` / `credentialId` | provider and configured credential references | Must not expose credential secret fields. |
| `externalId` | unique string | Provider payment/checkout identity for webhook idempotency. |
| `amount` / `currency` | integer / code | Snapshot of amount requested from the provider. |
| `status` | pending/succeeded/failed/refunded as supported | Provider event can activate the purchase only once. |
| `providerData` | JSON with allowlisted fields | Store only what is required for reconciliation; never return it in public responses. |
| timestamps | created/updated | Provider reconciliation. |

**Validation**: Verify provider signature and correlate the external payment to the stored purchase and expected amount/currency before activation. Apply the purchase activation and payment success in one transaction. Duplicate callbacks are safe.

### SessionPackMember

A person the holder authorizes to redeem a purchase.

| Field | Type / constraint | Notes |
|---|---|---|
| `id` | primary key | Internal row ID. |
| `purchaseId` | FK to `SessionPackPurchase` | Owning purchase. |
| `name` | string | Holder-provided member name. |
| `email` | string | Display value. |
| `emailNormalized` | lowercase/trimmed string | Used for case-insensitive booking authorization. |
| `createdAt` | timestamp | Membership history. |

**Constraints**: Unique `(purchaseId, emailNormalized)`; maximum five current members enforced by the purchase service in a transaction. Adding/removing members does not change existing bookings. Members can redeem but cannot operate holder management actions.

### SessionPackBookingAllocation

The unique allocation of one session to a booking or a booked seat. It is the current link used for cancellation and reschedule behavior.

| Field | Type / constraint | Notes |
|---|---|---|
| `id` | primary key | Internal row identifier. |
| `purchaseId` | FK to `SessionPackPurchase` | Purchase being consumed. |
| `bookingId` | FK to `Booking` | One allocation per booking occurrence, or per seat where seat-based booking requires it. |
| `bookingSeatId` | nullable FK/reference to `BookingSeat` | Distinguishes multiple purchased seats associated with one booking. |
| `status` | `RESERVED`, `CONSUMED`, `RETURNED`, `TRANSFERRED` | Tracks current lifecycle and protects retries. |
| `createdAt` / `updatedAt` | timestamps | Allocation history. |

**Constraints**: Unique allocation identity for each booking (and seat when applicable). For recurring requests, allocate one unit for each occurrence and reject the request if the locked available balance is insufficient. Allocation creation and available-balance update happen in the booking transaction after row-locking and revalidating the purchase.

### SessionPackLedgerEntry

Append-only record of each balance-affecting event and its actor.

| Field | Type / constraint | Notes |
|---|---|---|
| `id` | primary key | Stable audit entry. |
| `purchaseId` | FK or retained purchase identifier | Purchase affected. |
| `allocationId` | nullable FK/reference to allocation | Set for consume/return/transfer entries. |
| `actorType` / `actorId` | user, guest, app, or system identity | Identify the host, booking client, payment provider, or scheduled task. Prefer soft actor references where deletion must not erase the audit trail. |
| `action` | `PURCHASE`, `CONSUME`, `RETURN`, `ADJUST`, `TRANSFER`, `CLOSE` | Lifecycle/balance action. |
| `delta` | signed integer | Balance change; transfer is recorded as linked entries or an explicit no-net-change event. |
| `note` | nullable string | Required for host adjustments; user-visible only to authorized owner/holder as appropriate. |
| `bookingUid` | nullable string | Preserve booking context, including when booking is removed. |
| `idempotencyKey` | unique string | Prevent duplicate payment, cancellation, or retry effects. |
| `createdAt` | timestamp | Immutable event time. |

**Validation**: Every manual balance adjustment has a note and authenticated host actor. Each action and its balance mutation commit atomically. Do not edit or delete ledger rows to correct history; record a compensating entry.

## State transitions

### Offer lifecycle

```text
DRAFT -> PUBLISHED -> ARCHIVED
   |          |
   +----------+-> DELETE only when no purchases exist
```

Archiving immediately removes public sale availability. Existing purchases remain redeemable according to purchase status, expiry, balance, and current event coverage.

### Purchase lifecycle

```text
PENDING --verified payment success--> ACTIVE --owner close--> CLOSED
    |                                      |
    +--payment failure--> FAILED           +--expiry/depletion--> ACTIVE but not eligible for new use
```

Expiry/depletion are eligibility conditions rather than destructive transitions: accepted upcoming bookings remain valid. Offline purchases enter `ACTIVE` directly. Payment callbacks cannot transition a closed or failed purchase to active without a verified successful payment and an allowed state transition.

### Session allocation lifecycle

```text
RESERVED -> CONSUMED -> RETURNED
     |          |
     +----------+-> TRANSFERRED to replacement booking on client reschedule
```

Create the allocation and reduce available sessions within the booking transaction. If host confirmation is required, reserve the unit while the booking is pending and mark it consumed on acceptance; release the reservation on rejection. A pre-start cancellation returns the unit once. A client reschedule transfers the same unit to the replacement booking; a host-requested reschedule returns it for a future booking. Existing allocations are not revoked by later pack expiry, closure, member removal, or coverage changes.

## Cross-entity invariants

- Normalize buyer and member email before lookup, limit checks, and uniqueness checks.
- A booking may consume a purchase only if it is active, not expired, not closed, has sufficient unallocated sessions, covers the event now, and the booking email matches the buyer or a current member.
- Never trust a purchase identifier or email lookup supplied by the browser without rechecking all rules in the booking service.
- Session available-balance changes, allocation state, booking state, and ledger entries must be atomic and idempotent.
- Persist only token hashes and avoid returning provider data or credential secrets through tRPC/public page loaders.
