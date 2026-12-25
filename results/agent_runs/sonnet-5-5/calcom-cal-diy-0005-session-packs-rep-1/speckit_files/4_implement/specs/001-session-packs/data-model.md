# Data Model: Session Packs

All tables are new and additive. Conventions follow `schema.prisma` (Int autoincrement ids, camelCase). Emails are stored lower-cased and trimmed (FR-011). Plus-addressing is preserved.

## Enums

- `PackPurchaseStatus`: `PENDING_PAYMENT | ACTIVE | CLOSED`
- `PackPurchaseSource`: `PAYMENT | MANUAL`
- `PackRedemptionStatus`: `HELD | USED | RETURNED | CARRIED_OVER`
- `PackCoverageConsent`: `PENDING | APPROVED | DECLINED`
- `PackAuditAction`: `PURCHASE_CREATED | PURCHASE_ACTIVATED | REDEEMED | RETURNED | CARRIED_OVER | ADJUSTED | CLOSED | MEMBER_ADDED | MEMBER_REMOVED | COMPENSATED | RECONCILED`

"Expired" is derived (`status = ACTIVE AND expiresAt <= now()`), not stored, so no job is needed to flip status.

## SessionPack

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| userId | Int FK User | Owner. Delete behaviour follows existing account-deletion retention. |
| title | String | 1–120 chars |
| slug | String | Unique per owner |
| description | String? | |
| sessions | Int | 1–100 (FR-002) |
| price | Int | > 0, smallest currency unit |
| currency | String | Lower-case ISO, same set as paid event types |
| validityDays | Int? | null = no expiry, otherwise 30–730 |
| paymentAppSlug | String | Must be one of the owner's installed apps with `supportsPacks` |
| credentialId | Int? | The owner's credential used for checkout. Never selected into DTOs. |
| limitPerEmail | Int? | ≥ 1 |
| archivedAt | DateTime? | Archived: no new sales, existing purchases work |
| createdAt, updatedAt | DateTime | |

Indexes: `@@unique([userId, slug])`, `@@index([userId, archivedAt])`.

Validation: edits to `sessions`, `price` and `validityDays` apply to future purchases only. Purchases copy `sessionsTotal` and compute expiry at activation (spec edge case).

## SessionPackEventType (covered event type)

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| packId | Int FK SessionPack, cascade | |
| eventTypeId | Int FK EventType, cascade | Selection by identity |
| consent | PackCoverageConsent | `APPROVED` automatically when the event type's owner is the pack owner, or when the event type belongs to the same team or organisation. Otherwise `PENDING`. |
| decidedById | Int? | Event type owner who approved or declined |
| decidedAt | DateTime? | |

Indexes: `@@unique([packId, eventTypeId])`, `@@index([eventTypeId, consent])`.

Rules: only `APPROVED` rows make an event type usable and listed on the sales page (FR-004: changes take effect immediately for existing purchases). Deleting the event type cascades the row, and existing bookings and redemptions are untouched.

## PackPurchase

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| packId | Int FK SessionPack, restrict | Packs with purchases cannot be deleted (FR-001) |
| buyerName | String | |
| buyerEmail | String | lower-case |
| manageCode | String | 16 random chars from a 32-char alphabet via `crypto.randomBytes`, unique |
| status | PackPurchaseStatus | |
| source | PackPurchaseSource | |
| sessionsTotal | Int | Copied from the pack at purchase, changed by adjustments |
| sessionsUsed | Int | Includes `HELD` and `USED` redemptions |
| expiresAt | DateTime? | Set at activation |
| activatedAt | DateTime? | |
| closedAt | DateTime? | |
| lowBalanceNotifiedAt | DateTime? | Cleared when balance goes above 1 |
| expiringNotifiedAt | DateTime? | |
| createdAt, updatedAt | DateTime | |

Constraints (SQL, in migration): `CHECK (sessionsUsed >= 0 AND sessionsUsed <= sessionsTotal)`, `CHECK (sessionsTotal BETWEEN 1 AND 100)`.

Indexes: `@@unique([manageCode])`, `@@index([buyerEmail, status])`, `@@index([packId, status])`, `@@index([status, expiresAt])` for the expiry cron.

Derived: `sessionsLeft = sessionsTotal - sessionsUsed`. Pending purchases older than 24 h are excluded from holder lists and the per-email limit (spec assumption), by query predicate on `createdAt`.

State transitions:

```text
PENDING_PAYMENT --payment success (once)--> ACTIVE --host close--> CLOSED
(manual add) ---------------------------> ACTIVE
PENDING_PAYMENT --24h--> (treated as abandoned, never usable)
ACTIVE --time passes--> (derived expired: unusable for new bookings; upcoming bookings unaffected)
```

## PackMember

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| purchaseId | Int FK PackPurchase, cascade | |
| name | String | |
| email | String | lower-case |
| createdAt | DateTime | |

Indexes: `@@unique([purchaseId, email])`, `@@index([email])`. A member count of at most 5 per purchase is enforced in the service inside a transaction. The buyer's email cannot be added as a member.

## PackRedemption

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| purchaseId | Int FK PackPurchase, restrict | |
| bookingId | Int? FK Booking, set null | Null while `HELD` |
| bookingUid | String? | Snapshot so history survives booking deletion |
| seatReferenceUid | String? | For per-seat redemptions |
| status | PackRedemptionStatus | |
| carriedOver | Boolean | True on the new redemption of a reschedule |
| carriedOverFromId | Int? | Self reference |
| redeemedByEmail | String | The verified booker email (buyer or member) |
| createdAt | DateTime | Claim time |
| usedAt / returnedAt | DateTime? | |

Partial unique index (migration SQL): one active redemption per booking and seat: `UNIQUE ("bookingId", COALESCE("seatReferenceUid", '')) WHERE status IN ('HELD','USED')`. This also makes `returnForBooking` and carry-over safe to retry.

Indexes: `@@index([bookingId])`, `@@index([purchaseId, status])`, `@@index([status, createdAt])` for the reconcile sweep.

State transitions:

```text
HELD --booking linked--> USED --cancel/reject/request-reschedule (once)--> RETURNED
HELD --creation failed--> RETURNED (compensate)
USED --reschedule--> CARRIED_OVER   (new row: USED, carriedOver=true)
```

`CARRIED_OVER` and `RETURNED` are terminal and never change `sessionsUsed` again. A return on a closed or expired purchase marks `RETURNED` and decrements `sessionsUsed`, but `ACTIVE`/expiry checks keep the pack unusable (FR-026).

## PackAuditEntry

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| purchaseId | Int FK PackPurchase, cascade | |
| action | PackAuditAction | |
| actorType | `USER | CLIENT | SYSTEM` | Host, holder or member by email, or system |
| actorUserId | Int? | |
| actorEmail | String? | |
| bookingId / bookingUid | Int? / String? | |
| usedBefore / usedAfter | Int | `sessionsUsed` before and after |
| totalBefore / totalAfter | Int | For adjustments |
| note | String? | Required for `ADJUSTED` |
| createdAt | DateTime | |

Written in the same transaction as the balance change. Never updated or deleted. Index `@@index([purchaseId, createdAt])`.

## Payment (existing, additive)

- `bookingId` `Int` → `Int?` (drop `NOT NULL`).
- Add `packPurchaseId Int?` FK `PackPurchase` (set null) with `@@index([packPurchaseId])`.
- Invariant: exactly one of `bookingId` or `packPurchaseId` is set (SQL `CHECK`).

## Feature

Seed row `session-packs` (`enabled=false`, `type=RELEASE`) and add `"session-packs": boolean` to `AppFlags`.

## DTOs (`packages/lib/dto/`, Zod-validated at boundaries)

- `SessionPackDto`, `SessionPackWithEventTypesDto` (host editor).
- `PackForSalesPageDto`: pack fields, covered event types grouped by host `{ name, username, avatarUrl, eventTypes[] }`. No credentials or holders.
- `PackPurchaseForHolderListDto`: buyer, members, used, left, expiry, status, redemptions (owner only).
- `PackPurchaseForManageDto`: pack title, sessions left, expiry, members, session history `{ bookingUid, startTime, eventTypeTitle, hostName, status, carriedOver }`.
- `PackForBookerDto`: purchase id, pack title, host name, `sessionsTotal`, `sessionsUsed`, `expiresAt`, `coversEventType`, `upcomingSessions[]`.
- `PackBookingBadgeDto`: `{ purchaseId, packTitle }`, which is all instructors see.
