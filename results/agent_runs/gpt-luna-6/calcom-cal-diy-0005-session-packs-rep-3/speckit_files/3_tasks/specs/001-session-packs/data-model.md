# Data Model: Session Packs

This document describes the proposed persistence model. Names are conceptual until the implementation step. Add models and relations to `packages/prisma/schema.prisma` with a migration; keep domain validation in the session-packs feature services.

## Entities

### PackOffer

Public, editable offer owned by a host or practice profile.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/cuid primary key | Stable internal identifier |
| `ownerUserId` | user relation | Required for an individual profile owner |
| `ownerTeamId` | nullable team relation | Optional team/practice scope; team ownership must use existing membership authorization |
| `createdByUserId` | user relation | Actor who created or last manages the offer as appropriate |
| `slug` | string | Unique within the owner scope; validated public path segment |
| `title` | string | Required and non-empty |
| `description` | nullable text | Optional |
| `sessionCount` | integer | 1–100; copied to each purchase on activation |
| `price` | integer minor units | Positive; avoids floating-point money arithmetic |
| `currency` | string | Valid supported currency code; normalized consistently with existing payment apps |
| `validityDays` | nullable integer | Null means no expiry; otherwise 30–730 |
| `paymentAppId` | string | Must refer to a supported, enabled payment option available to the owner |
| `purchaseLimitPerEmail` | nullable integer | Positive when supplied; enforced for normalized buyer email across active and pending purchases |
| `status` | enum | `ACTIVE` or `ARCHIVED`; purchases do not inherit archive state |
| `createdAt`, `updatedAt` | timestamp | Standard audit timestamps |

The offer has many `PackOfferEventType` rows. Each relation references an `EventType`; validation requires the event to be publicly bookable and not hidden from its owner's public profile. An offer must have at least one relation. Cross-practitioner events remain allowed when the creator has the required existing practice/team permission.

### PackOfferEventType

Join record between an offer and one eligible event type. Enforce uniqueness on `(offerId, eventTypeId)`. Deleting an offer removes its join rows. Event type deletion or loss of public visibility removes it from effective eligibility; the service must prevent publishing or saving an offer with no valid eligible events.

### PackPurchase

One buyer's entitlement to an offer. It preserves the offer terms that must not change retroactively.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/cuid primary key | Stable internal identifier |
| `offerId` | offer relation | Required |
| `buyerName` | string | Required |
| `buyerEmail` | string | Required; normalize for comparisons while preserving a display form |
| `sessionCount` | integer | Snapshot of offer count; 1–100 |
| `remainingSessions` | integer | Atomic balance projection; initialized only on activation and kept in sync with ledger deltas |
| `price` / `currency` | integer / string | Snapshot of amount collected or manually recorded |
| `validityDays` | nullable integer | Snapshot of offer validity |
| `expiresAt` | nullable timestamp | Computed at successful payment or manual creation; expiry does not revoke existing bookings |
| `status` | enum | `PENDING_PAYMENT`, `ACTIVE`, or `CLOSED`; expired/fully-used state is derived from timestamps/balance for eligibility |
| `managementTokenHash` | string | Unique keyed hash of the bearer token; raw token is returned only when creating the link and never stored |
| `paymentAppId` | nullable string | Selected provider for online purchases |
| `providerPurchaseId` | nullable string | Provider-side checkout/payment reference; unique when present for callback idempotency |
| `paymentData` | nullable JSON | Minimal non-secret provider metadata only; never persist credential keys |
| `createdAt`, `activatedAt`, `closedAt` | timestamps | Lifecycle timestamps |
| `lowBalanceNoticeSentAt` | nullable timestamp | Deduplicates the one-session notice |
| `expiryNoticeSentAt` | nullable timestamp | Deduplicates the seven-day notice |

Use indexes on `(buyerEmail, status, expiresAt)`, `(offerId, status)`, and provider reference. The online purchase-limit check must count pending and active purchases for the offer and normalized buyer email within a transaction; failed checkout purchases must not become active. A manual sale is active immediately with its full balance.

### PackMember

An email-identified person authorized to use a purchase's shared balance.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/cuid primary key | Stable internal identifier |
| `purchaseId` | purchase relation | Required |
| `name` | string | Required and non-empty |
| `email` | string | Required and normalized for matching |
| `createdAt` | timestamp | Audit timestamp |

Enforce unique `(purchaseId, email)` and a maximum of five current members in the service transaction. The buyer is authorized independently of this list and does not use one of the five member slots. Only the bearer-link holder can add/remove members; member emails do not receive an invitation from this operation.

### PackRedemption

One session consumed from a purchase for one booking occurrence and attendee/seat. It remains after booking cancellation/deletion for history and reconciliation.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/cuid primary key | Stable identifier |
| `purchaseId` | purchase relation | Required |
| `bookingUid` | string | Snapshot reference; intentionally not cascading so cancellation/deletion preserves history |
| `unitKey` | string | Stable unique key for one occurrence and seat/attendee; prevents duplicate consumption |
| `eventTypeId` | nullable integer | Historical reference when retained |
| `eventTitle` | string | Snapshot for history after event/booking deletion |
| `attendeeName`, `attendeeEmail` | strings | Snapshot of person whose email authorized redemption |
| `startTime`, `endTime` | timestamps | Booking-time snapshots for history and upcoming/past grouping |
| `createdAt` | timestamp | Consumption time |

Enforce uniqueness on `(purchaseId, unitKey)`. Booking UID is an application reference, not a foreign key, because existing cancellation paths may remove booking records. Active/future booking links resolve through the UID; missing/cancelled bookings display from the snapshot and matching return entry.

### PackSessionLedgerEntry

Append-only accounting record for every balance movement.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/cuid primary key | Stable identifier |
| `purchaseId` | purchase relation | Required |
| `kind` | enum | `PURCHASE`, `REDEMPTION`, `RETURN`, or `ADJUSTMENT` |
| `delta` | integer | Signed session delta; purchase/return/positive adjustment are positive; redemption/negative adjustment are negative |
| `idempotencyKey` | string | Unique per purchase; provider callback, booking unit, cancellation return, and adjustment retries must not double apply |
| `bookingUid` | nullable string | Booking reference for consumption/return; retained without cascading FK |
| `note` | nullable text | Required for `ADJUSTMENT`; optional for system movements |
| `actorUserId` | nullable user relation | Required for host adjustments and manual sales when actor is known |
| `createdAt` | timestamp | Immutable movement time |

For active purchases, `remainingSessions` must equal the initial purchase movement plus all subsequent deltas, remain non-negative, and not exceed purchased sessions plus positive documented adjustments. Update the balance and insert the ledger row in the same transaction. The service rejects any adjustment that would make balance negative. Closing a purchase blocks future redemption without erasing the remaining balance or ledger.

### Feature flag

Add `session-packs` to typed `AppFlags` and seed the global `Feature` row disabled by default with type `RELEASE`. Existing global admin flag controls and cache invalidation apply; no new per-team flag model is needed.

## Lifecycle and state transitions

```text
PackOffer:   ACTIVE <-> ARCHIVED
                         (existing purchases remain usable)

PackPurchase: PENDING_PAYMENT -> ACTIVE -> CLOSED
                   |                 |
                   +-- failed/       +-- expiry or zero balance blocks new redemption
                       abandoned        without invalidating existing bookings

PackRedemption: created with a negative ledger movement in the booking transaction;
                returned once with a positive movement after successful cancellation;
                retained for historical display in both cases.
```

An offer edit updates current event eligibility for all its purchases. Activation snapshots quantity, price, currency, and validity to the purchase and calculates expiry once. Returning a session after expiry changes the historical balance but does not extend expiry or allow a new booking.

## Transaction invariants

1. Online activation is idempotent by provider purchase reference and is the only path from `PENDING_PAYMENT` to active online entitlement.
2. Pack eligibility (feature enabled, active/unexpired purchase, currently public covered event, holder/member email, open purchase, and sufficient balance) is rechecked inside the same transaction that debits and persists each booking unit.
3. Each recurrence occurrence and each seat consumes exactly one unit with a unique redemption key. A complete recurring request is reserved against the balance before occurrence creation; failed partial creation returns every uncommitted unit or compensates committed units idempotently.
4. Rescheduling carries a redemption to its replacement without an extra debit. Cancellation returns a redemption only on a successful non-cancelled-to-cancelled transition.
5. Ledger movement, balance projection, redemption record, booking create/cancel state, and reschedule carry-forward are atomic at the relevant database boundary wherever existing transactions allow.
