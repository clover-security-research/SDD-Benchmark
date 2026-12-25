# Data Model: Session Packs

**Feature**: 001-session-packs | **Date**: 2026-12-24

Source: spec.md Key Entities and FR-001..043. Prisma naming follows existing models (`packages/prisma/schema.prisma`). Every new table is additive. No existing table is changed (FR-043).

## Entities

### SessionPack

A host's sellable definition.

| Field | Type | Rules |
|---|---|---|
| id | Int, PK | autoincrement |
| hostUserId | Int, FK User | owner; cascade on user delete is **not** used (restrict) |
| slug | String | unique per `hostUserId` (FR-002) |
| title | String | required |
| description | String? | optional |
| sessionsTotal | Int | 1..100 (FR-002) |
| priceAmount | Int | > 0, smallest currency unit |
| currency | String | ISO 4217, lowercase as the app stores it |
| validityDays | Int? | 30..730, or null for no expiry |
| paymentAppId | String? | FK `App.slug`; must be installed by the host to sell (FR-002, US2.5) |
| perEmailPurchaseLimit | Int? | optional cap on purchases per buyer email |
| status | Enum `SessionPackStatus` | `DRAFT`, `ACTIVE`, `ARCHIVED` |
| createdAt, updatedAt | DateTime | |

Relations: `coveredEventTypes`, `purchases`.

Constraints: CHECK `sessionsTotal BETWEEN 1 AND 100`, CHECK `priceAmount > 0`, CHECK `validityDays IS NULL OR validityDays BETWEEN 30 AND 730`. Unique `(hostUserId, slug)`.

Validation: at least one covered event type to save (FR-007). Enforced in the service, because it spans two tables.

### SessionPackCoveredEventType

Join from a pack to a public event type on the instance (FR-004..006).

| Field | Type | Rules |
|---|---|---|
| id | Int, PK | |
| sessionPackId | Int, FK SessionPack | cascade on pack delete (packs with purchases cannot be deleted, FR-003) |
| eventTypeId | Int, FK EventType | |
| createdAt | DateTime | |

Unique `(sessionPackId, eventTypeId)`. Index on `eventTypeId`.

Removing a row never cancels bookings (FR-005). The booking path checks coverage at booking time only.

### SessionPackPurchase

One sale of a pack, identified by the buyer's email.

| Field | Type | Rules |
|---|---|---|
| id | Int, PK | |
| sessionPackId | Int, FK SessionPack | restrict on delete |
| buyerName | String | |
| buyerEmail | String | normalised lowercase (R-9) |
| status | Enum `SessionPackPurchaseStatus` | `PENDING`, `ACTIVE`, `CLOSED` |
| sessionsTotal | Int | copied from pack at purchase time; **never changed** by pack edits (spec Edge Cases) |
| sessionsUsed | Int | 0 ≤ sessionsUsed ≤ sessionsTotal; changed only through the claim, return, or adjustment paths |
| priceAmount, currency | Int, String | snapshot of price paid, for display |
| purchasedAt | DateTime? | set when status becomes ACTIVE |
| expiresAt | DateTime? | `purchasedAt + validityDays`, or null for no expiry (FR-009) |
| paymentExternalId | String? unique | provider reference for the checkout (R-2) |
| manualPayment | Boolean | true when added by the host for cash or bank transfer (FR-011) |
| manageTokenHash | String unique | SHA-256 of the manage token (R-8) |
| closedAt | DateTime? | |
| createdAt, updatedAt | DateTime | |

Constraints: CHECK `sessionsUsed >= 0 AND sessionsUsed <= sessionsTotal`. Index `(buyerEmail)`. Index `(status, expiresAt)` for the scheduled notification task.

Derived values, not stored: `sessionsLeft = sessionsTotal - sessionsUsed`.

State transitions:

```text
PENDING --(payment confirmed)--> ACTIVE
(manual purchase)  --created directly as--> ACTIVE   (FR-011)
ACTIVE  --(host closes)--------> CLOSED
ACTIVE  --(expiresAt passed)---> still ACTIVE in data; "expired" is derived, so bookings are refused by the claim condition
CLOSED  --(no transitions)
```

Expiry is derived in queries (`expiresAt IS NULL OR expiresAt > now()`), so no job is needed to flip status. Expired purchases remain usable for reschedules to covered types (spec Assumptions).

### SessionPackMember

Additional email allowed to book with a purchase (FR-030..032).

| Field | Type | Rules |
|---|---|---|
| id | Int, PK | |
| purchaseId | Int, FK SessionPackPurchase | cascade |
| name | String | |
| emailLower | String | normalised (R-9) |
| createdAt | DateTime | |

Unique `(purchaseId, emailLower)`. Limit of 5 per purchase, enforced in the service inside a transaction that counts existing members first (FR-030). Index `(emailLower)` for the lookup in the Your sessions panel.

Members cannot add or remove members (FR-032). This is enforced by authorisation in the service: only the buyer identity (verified buyer email matching `buyerEmail`, or the manage token holder with buyer role) may mutate members.

### SessionPackSessionUse

One session consumed by one booking. This is the link from a booking to a pack, so `Booking` is not altered (R-5).

| Field | Type | Rules |
|---|---|---|
| id | Int, PK | |
| purchaseId | Int, FK SessionPackPurchase | restrict |
| bookingId | Int, FK Booking | unique (one use per booking; for seats see `bookingSeatId`) |
| bookingSeatId | Int? FK BookingSeat | set for seated bookings; one use per seat |
| status | Enum `SessionPackUseStatus` | `CONSUMED`, `RETURNED`, `CARRIED_OVER` |
| carriedOverFromUseId | Int? | set when a reschedule keeps this session (FR-025) |
| bookedByEmailLower | String | the verified email used for the booking |
| createdAt, updatedAt | DateTime | |

Unique `(bookingId, bookingSeatId)` with null-safe handling, enforced in code for seats. Index `(purchaseId, status)`.

Lifecycle:
- Created with `CONSUMED` in the claim transaction (FR-019).
- Cancellation or host reject: `RETURNED`, purchase `sessionsUsed` decremented by 1 (FR-024, FR-027).
- Reschedule (FR-025): the old use is set to `CARRIED_OVER`, and a new use row is created for the new booking with `carriedOverFromUseId` pointing at the old row. The balance is unchanged because no `sessionsUsed` increment happens for a carry-over. **Decision**: a new row per booking keeps each booking's history separate.
- Host request-reschedule: `RETURNED` and decrement, so the client can book again (FR-026).

### SessionPackAuditEntry

Append-only record of purchase, use, return, carry-over, adjustment, closure and member changes (FR-038).

| Field | Type | Rules |
|---|---|---|
| id | Int, PK | |
| purchaseId | Int, FK SessionPackPurchase | restrict |
| bookingId | Int? | where relevant |
| action | Enum `SessionPackAuditAction` | `PURCHASED`, `ACTIVATED`, `SESSION_USED`, `SESSION_RETURNED`, `SESSION_CARRIED_OVER`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `MANUAL_CREATED` |
| actorType | Enum | `HOST`, `BUYER`, `CLIENT`, `SYSTEM` |
| actorEmailLower | String? | |
| note | String? | required for `ADJUSTED` (FR-035) |
| balanceBefore, balanceAfter | Int? | sessions left before and after |
| createdAt | DateTime | |

Index `(purchaseId, createdAt)`.

## Relationships

```text
User 1──* SessionPack 1──* SessionPackCoveredEventType *──1 EventType
SessionPack 1──* SessionPackPurchase 1──* SessionPackMember
SessionPackPurchase 1──* SessionPackSessionUse *──1 Booking
SessionPackSessionUse *──0..1 BookingSeat
SessionPackPurchase 1──* SessionPackAuditEntry
```

## Feature flag seed

```sql
INSERT INTO "Feature" ("slug", "enabled", "type", "description", "createdAt", "updatedAt")
VALUES ('session-packs', false, 'OPERATIONAL', 'Session packs: sell and spend bundled sessions', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
ON CONFLICT ("slug") DO NOTHING;
```

## Validation rules mapping

| Rule | Where enforced |
|---|---|
| Title, sessions 1..100, price > 0, validity 30..730 or none | Zod schema at tRPC input, plus CHECK constraints |
| ≥1 covered event type | SessionPackService on save |
| Covered event types public and not hidden | SessionPackService on add (FR-004) |
| Delete refused when purchases exist | SessionPackService, before delete |
| Balance within [0, total] | Claim/return/adjust SQL conditions and CHECK constraints |
| Purchase must be ACTIVE and unexpired to book | Claim SQL condition (R-1) |
| Email verified before any pack data | Public procedure requires verification code (R-3) |
| Max 5 members | SessionPackMemberService inside a transaction |
| Adjustment note required | Zod schema and service |
