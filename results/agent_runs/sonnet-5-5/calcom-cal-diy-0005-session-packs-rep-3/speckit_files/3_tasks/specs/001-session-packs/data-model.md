# Data Model: Session Packs

Prisma models in `packages/prisma/schema.prisma` (one migration). Money is an integer in the smallest currency unit. Emails are stored lower-cased and trimmed (FR-034), enforced by normalising in the service and a CHECK `email = lower(email)`.

## Enums

- `SessionPackPurchaseStatus`: `PENDING_PAYMENT`, `ACTIVE`, `CLOSED`, `DISCARDED` (unpaid after 24h)
- `SessionPackApprovalStatus`: `PENDING`, `APPROVED`, `WITHDRAWN`
- `SessionPackRedemptionState`: `USED`, `RETURNED`, `CARRIED_OVER`
- `SessionPackAuditAction`: `PURCHASED`, `ACTIVATED`, `REDEEMED`, `RETURNED`, `CARRIED_OVER`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `MANUAL_ADDED`

## SessionPack

| Field | Type | Rules |
|-------|------|-------|
| id | Int PK | |
| ownerId | Int → User | `onDelete: Restrict`. Account removal is blocked while purchases have sessions left (FR-035), checked in the service. |
| slug | String | Unique with ownerId |
| title, description | String, String? | |
| sessions | Int | 1–100 |
| priceCents | Int | > 0 |
| currency | String | Supported by the app |
| validityDays | Int? | 30–730, null = no expiry |
| paymentAppSlug | String | Installed and pack-capable for the currency |
| maxPurchasesPerEmail | Int? | ≥ 1 |
| archivedAt | DateTime? | Archived means not sold, purchases keep working |
| createdAt, updatedAt | DateTime | |

Index: `(ownerId, slug)` unique, `(ownerId, archivedAt)`.

## SessionPackEventType

`(packId, eventTypeId)` unique. `approvalStatus`, `requestedAt`, `decidedAt`. `eventTypeId` FK `onDelete: Cascade`. Bookable only if `APPROVED`, the event type is not hidden and its owner is not removed.

## SessionPackPurchase

| Field | Type | Rules |
|-------|------|-------|
| id, uid | Int, String (public uid) | uid unique |
| packId | → SessionPack | Restrict |
| buyerName, buyerEmail | String | Email lower-cased. Index on buyerEmail. |
| status | enum | PENDING_PAYMENT → ACTIVE → CLOSED, or → DISCARDED |
| sessionsTotal | Int | Copied from the pack at purchase, never above 100 after adjustments |
| sessionsUsed | Int | `0 ≤ sessionsUsed ≤ sessionsTotal` (CHECK) |
| expiresAt | DateTime? | Set at activation |
| source | `ONLINE` or `MANUAL` | |
| paymentAppSlug, paymentExternalId | String?, String? | `paymentExternalId` unique |
| priceCents, currency | Int, String | Snapshot for host revenue views |
| manageTokenHash | String | SHA-256 of the token |
| firstRedeemedAt, lowNoticeSentAt, expiringNoticeSentAt, activatedAt | DateTime? | Once-only markers and measures |
| createdAt | DateTime | |

Indexes: `(buyerEmail, status)`, `(packId, status)`, `(status, createdAt)` for cleanup, `(status, expiresAt)` for reminders. CHECK on the used/total bounds.

State transitions: `PENDING_PAYMENT → ACTIVE` (payment confirmed, idempotent), `PENDING_PAYMENT → DISCARDED` (24h), `ACTIVE → CLOSED` (host), manual purchases are created `ACTIVE`. Expiry is derived from `expiresAt`, not a status.

Per-email limit counts `ACTIVE` and `CLOSED` purchases only (spec scenario 3).

## SessionPackMember

`(purchaseId, email)` unique, `name`, `createdAt`. Max 5 per purchase, enforced in the service inside a transaction.

## SessionPackRedemption (ledger)

| Field | Rules |
|-------|-------|
| id, purchaseId | FK Restrict |
| bookingId | Int?, FK `onDelete: SetNull`, plus `bookingUid` snapshot |
| bookingSeatId | Int?, for seated events |
| state | USED / RETURNED / CARRIED_OVER |
| carriedFromId | Self reference for reschedule chains |
| redeemerEmail | Booker email (a buyer or a member) |
| createdAt, resolvedAt | |

Partial unique index: one `USED` row per `(bookingId, coalesce(bookingSeatId,0))`. Invariant: `sessionsUsed = count(USED) − adjustment-free`, verified by a reconciliation query.

## SessionPackAuditEntry

`id, purchaseId, action, actorUserId?, actorLabel (e.g. holder email, "system"), bookingId?, usedBefore, usedAfter, totalBefore?, totalAfter?, note?, createdAt`. Append-only, and adjustments require `note`.

## SessionPackEmailProof

One-time codes: `id, email, codeHash, expiresAt, attempts, consumedAt`. Index `(email, expiresAt)`. Purged by the cleanup task. Device proof is a signed cookie, so nothing is stored for it.

## Validation rules (from the spec)

- Sessions 1–100, validity 30–730 or null, price > 0 (FR-002).
- Adjustments never reduce `sessionsTotal` below `sessionsUsed`, and never raise it above 100 (assumption 16).
- Pack edits never touch existing purchases except the covered list (FR-005).
- Booking acceptance rule (FR-015): purchase ACTIVE, unexpired, covers the event type (APPROVED), `sessionsUsed < sessionsTotal`, booker email is buyer or member, and email proof exists.
