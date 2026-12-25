# Data Model: Session Packs

All tables are new. Names follow the Prisma style in `packages/prisma/schema.prisma`. Emails are stored lowercased (FR-032). Prisma access only through repositories.

## Enums
- `PackPurchaseStatus`: `PENDING_PAYMENT`, `ACTIVE`, `CLOSED`

## Pack
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| ownerId | Int → User | Restrict |
| title | String | required |
| slug | String | unique with ownerId |
| description | String? | |
| sessions | Int | 1–100 |
| priceCents | Int | > 0, smallest currency unit |
| currency | String | ISO 4217 lowercase |
| validityDays | Int? | 30–730, null = no expiry |
| paymentAppSlug | String | installed app of owner |
| maxPurchasesPerEmail | Int? | ≥ 1 |
| archivedAt | DateTime? | set = no new sales |
| createdAt / updatedAt | DateTime | |

Indexes: `(ownerId, slug)` unique, `(ownerId, archivedAt)`.
Delete allowed only with zero purchases (service check plus Restrict FK).

## PackEventType
Link pack ↔ covered event type. `(packId, eventTypeId)` unique. `eventTypeId → EventType` Restrict. Editing applies to existing purchases at once (lookup reads this table).

## PackPurchase
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| uid | String unique | public-safe id |
| packId | Int → Pack | Restrict |
| buyerName | String | |
| buyerEmail | String | lowercase, indexed |
| status | PackPurchaseStatus | |
| sessionsTotal | Int | snapshot at purchase, adjustable by owner (≤ 100, ≥ sessionsUsed) |
| sessionsUsed | Int | 0 ≤ used ≤ total (CHECK constraint) |
| priceCentsAtPurchase | Int | snapshot, compared against the payment (FR-007) |
| currencyAtPurchase | String | snapshot |
| expiresAt | DateTime? | set at activation |
| activatedAt, closedAt | DateTime? | |
| paymentAppSlug | String? | null for manual holders |
| externalPaymentId | String? | unique when set, gives webhook idempotency |
| isManual | Boolean | |
| manageCodeHash | String unique | SHA-256 |
| manageCodeEncrypted | String | for buyer emails |
| lowNoticeSentAt, expiryNoticeSentAt | DateTime? | dedupe notices |
| createdAt | DateTime | pending older than 24 h is ignored for limits |

Indexes: `(buyerEmail, status)`, `(packId, status)`.
Transitions: `PENDING_PAYMENT → ACTIVE` (once, guarded `UPDATE … WHERE status='PENDING_PAYMENT'`), `ACTIVE → CLOSED`. Manual add starts `ACTIVE`. `CLOSED` is final.
Per-email limit counts `PENDING_PAYMENT` (younger than 24 h) and `ACTIVE`, not `CLOSED`, matched on lowercase email.

## PackMember
`purchaseId`, `name`, `email` (lowercase). `(purchaseId, email)` unique. Max 5 per purchase (service check inside a transaction). Cascade with purchase.

## PackRedemption
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| purchaseId | Int → PackPurchase | Restrict |
| bookingId | Int → Booking | Restrict, repointed on carry-over |
| seatKey | String | attendee seat uid, or "" for non-seated, part of the unique key |
| usedByEmail | String | lowercase |
| returnedAt | DateTime? | null = holds a session |
| carriedOverFromBookingId | Int? | set on reschedule |
| createdAt | DateTime | |

Unique `(bookingId, seatKey)`. Index `(purchaseId, returnedAt)`.
Invariant: `PackPurchase.sessionsUsed` = number of redemptions with `returnedAt IS NULL`, plus any owner adjustments are carried in `sessionsTotal`, never in `sessionsUsed`.

## PackAuditEntry
`purchaseId`, `action` (`PURCHASED`, `REDEEMED`, `RETURNED`, `CARRIED_OVER`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`), `actorType` (`SYSTEM`, `HOST`, `BUYER`, `MEMBER`), `actorUserId?`, `bookingId?`, `balanceBefore`, `balanceAfter`, `note?`, `createdAt`. Written after the main transaction (FR-019); never blocks booking.

## PackEmailProof
`emailHash`, `codeHash`, `expiresAt`, `attempts`, `consumedAt?`. Short-lived; purged by the pack cron. Device tokens are stateless signed values and are not stored.

## Other changes
- `User.metadata` (JSON): `packSharing.allowedOwnerIds: number[]`.
- `Feature` row: `session-packs` seeded disabled.
- `Booking.paid = true` for pack bookings. No `Payment` row is created.
