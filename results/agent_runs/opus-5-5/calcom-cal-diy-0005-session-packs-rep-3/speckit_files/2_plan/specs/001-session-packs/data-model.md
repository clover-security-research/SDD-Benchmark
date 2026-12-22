# Data Model: Session Packs

**Feature**: `001-session-packs` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` in one migration, `YYYYMMDDHHMMSS_add_session_packs`. The feature-flag seed is a separate migration, `YYYYMMDDHHMMSS_seed_session_packs_feature`. Conventions follow existing models such as `OutOfOfficeEntry`: `Int` autoincrement ids, a public `uid` where an identifier leaves the server, `createdAt` / `updatedAt`, explicit `@@index`. Prisma is used only in `packages/features/session-packs/repositories/*Repository.ts`. Everything above that layer uses the DTOs in `packages/lib/dto/` (see the end of this document).

## Entity overview

```text
User 1─* SessionPack 1─* PackCoverage *─1 EventType
                    1─* PackPurchase 1─* PackMember
                                     1─* PackRedemption *─1 Booking
                                     │                  *─0..1 Attendee (seat)
                                     1─* PackAdjustment
                                     1─* PackAuditEntry
```

## Enums

```text
enum PackCoverageStatus  { APPROVED  PENDING  DECLINED  REVOKED }
enum PackPurchaseStatus  { PENDING_PAYMENT  ACTIVE  CLOSED }
enum PackPurchaseSource  { CHECKOUT  MANUAL }
enum PackRedemptionStatus{ RESERVED  USED  RETURNED  CARRIED_OVER }
enum PackAuditAction     { PURCHASE_ACTIVATED  PURCHASE_CREATED_MANUALLY  PAYMENT_MISMATCH
                           REDEEMED  RESERVED  RESERVATION_RELEASED  RETURNED  CARRIED_OVER
                           ADJUSTED  MEMBER_ADDED  MEMBER_REMOVED  MANAGE_LINK_REPLACED
                           CLOSED  REFUND_FLAGGED }
enum PackAuditActorType  { OWNER  HOLDER  BOOKER  SYSTEM }
```

## SessionPack

The host's sellable offering (spec entity "Session Pack"; FR-001, FR-002).

| Field | Type | Rules |
|---|---|---|
| id | Int PK | |
| uid | String @unique | Public identifier (cuid) |
| ownerId | Int → User (onDelete: Cascade) | The host who owns and is paid for the pack |
| title | String | 1–100 chars, trimmed |
| slug | String | `^[a-z0-9-]{1,64}$`, unique per owner: `@@unique([ownerId, slug])` |
| description | String? | ≤ 2000 chars, markdown rendered as on event types |
| sessions | Int | 1–100 |
| price | Int | > 0, smallest currency unit |
| currency | String | ISO 4217 code, must be supported by the chosen payment app's `currencyOptions` |
| validityDays | Int? | null = no expiry, otherwise 30–730 |
| paymentAppSlug | String | `App.slug` of the owner's installed payment app with a pack checkout adapter (research R3) |
| paymentCredentialId | Int? → Credential (onDelete: SetNull) | The owner's credential, selected without `key`. If it becomes null (uninstalled), the pack is not purchasable (edge case) |
| maxPurchasesPerEmail | Int? | null = unlimited, otherwise ≥ 1 |
| archivedAt | DateTime? | non-null = archived |
| createdAt / updatedAt | DateTime | |

Indexes: `@@unique([ownerId, slug])`, `@@index([ownerId, archivedAt])`.

**Validation and state**
- `active → archived` is allowed at any time. `archived → active` (unarchive) is allowed.
- Delete is allowed only when no `PackPurchase` exists for the pack. Otherwise the service refuses with `ErrorWithCode(ErrorCode.SessionPackHasPurchases)` and the UI offers to archive (FR-001).
- A pack is **purchasable** when `archivedAt IS NULL`, `paymentCredentialId IS NOT NULL`, the credential's app is still installed, and at least one coverage row is usable.
- Edits to `sessions`, `price`, `currency` and `validityDays` never touch existing purchases, because purchases snapshot those values (FR-009).
- "Duplicate" copies all fields and coverage, with `slug = <slug>-copy[-n]` and `archivedAt = null`. Coverage rows for other hosts' event types restart as `PENDING`.

## PackCoverage

The link between a pack and an event type (FR-003 to FR-005).

| Field | Type | Rules |
|---|---|---|
| id | Int PK | |
| packId | Int → SessionPack (Cascade) | |
| eventTypeId | Int → EventType (Cascade) | Must be a personal event type (`userId` not null, `teamId` null, `parentId` null) |
| status | PackCoverageStatus | `APPROVED` when `eventType.userId = pack.ownerId`, else `PENDING` |
| decidedByUserId | Int? → User (SetNull) | The event-type owner who approved, declined or revoked |
| decidedAt | DateTime? | |
| createdAt / updatedAt | DateTime | |

Indexes: `@@unique([packId, eventTypeId])`, `@@index([eventTypeId, status])`.

**State transitions** (only the event-type owner can decide; the pack owner can add or remove rows)

```text
(add, other host) → PENDING ──approve──▶ APPROVED ──revoke──▶ REVOKED
                          └──decline──▶ DECLINED
(add, own event type) → APPROVED
REVOKED / DECLINED ──(pack owner re-adds)──▶ PENDING
(pack owner removes) → row deleted
```

**Usable for booking** when `status = APPROVED`, `eventType.hidden = false`, and the event type still exists (deletion cascades the row). This is evaluated at booking time, so changes apply to existing purchases for new bookings only (FR-005).

## PackPurchase

One person's bought pack (spec entity "Pack Purchase"; FR-007 to FR-012).

| Field | Type | Rules |
|---|---|---|
| id | Int PK | |
| uid | String @unique | Public identifier, used in URLs to the checkout return route and in webhooks (`sessionPackPurchaseUid`) |
| packId | Int → SessionPack (Restrict) | Restrict enforces "no delete once purchased" at the DB level as well |
| buyerName | String | 1–100 chars |
| buyerEmail | String | Stored lower-cased and trimmed |
| manageCodeHash | String @unique | `sha256(code)`, where the code is 128-bit base64url (research R19) |
| status | PackPurchaseStatus | See transitions below |
| source | PackPurchaseSource | `CHECKOUT` or `MANUAL` |
| sessionsTotal | Int | Snapshot of `pack.sessions` at checkout. Immutable |
| sessionsUsed | Int @default(0) | `CHECK (sessionsUsed >= 0 AND sessionsUsed <= sessionsTotal)` |
| validityDays | Int? | Snapshot at checkout |
| amount | Int | Snapshot of the price at checkout (FR-008 match) |
| currency | String | Snapshot at checkout |
| paymentAppSlug | String | Snapshot |
| paymentCredentialId | Int? → Credential (SetNull) | Snapshot, used to verify and refresh the checkout |
| externalPaymentId | String? | Provider checkout/order id. `@@unique([paymentAppSlug, externalPaymentId])` |
| activatedAt | DateTime? | |
| expiresAt | DateTime? | `activatedAt + validityDays` days; null when validity is none |
| closedAt | DateTime? | |
| closedByUserId | Int? → User (SetNull) | |
| refundFlaggedAt | DateTime? | Research R4 |
| runningLowEmailSentAt | DateTime? | Claimed once (FR-035) |
| expiringEmailSentAt | DateTime? | Claimed once (FR-035) |
| createdAt / updatedAt | DateTime | |

Indexes: `@@index([buyerEmail, status])`, `@@index([packId, status])`, `@@index([status, expiresAt])` (for the reminder cron).

**State transitions**

```text
                 provider confirms paid AND amount/currency match
PENDING_PAYMENT ─────────────────────────────────────────────────▶ ACTIVE ──owner closes──▶ CLOSED
      │                                                             ▲
      │ mismatch → stays PENDING_PAYMENT + PAYMENT_MISMATCH audit   │ manual holder (source=MANUAL)
      └─────────────────────────────────────────────────────────────┘ is created ACTIVE directly
```

- Activation is a conditional `updateMany({ where: { id, status: PENDING_PAYMENT } })`. Only the winning call sets `activatedAt`, sets `expiresAt` and sends the email, so duplicate notifications have no effect (FR-008).
- "Expired" is derived (`expiresAt <= now()`), not a status. That way expiry never needs a job, and existing bookings are untouched (FR-028).
- **Usable for a new redemption** when `status = ACTIVE`, not expired, `sessionsUsed < sessionsTotal`, plus the coverage and identity checks (FR-018).
- The per-email limit (FR-010) counts `PENDING_PAYMENT` and `ACTIVE` purchases of the pack by `buyerEmail`, which is already lower-cased. The checkout start counts and creates in one serializable step, so two parallel checkouts cannot exceed the limit. Pending purchases older than 24 h with no paid checkout are excluded from the count, so an abandoned checkout does not lock the buyer out.
- Pending purchases are never returned by any lookup (acceptance 1.3).

## PackMember

People the holder shares the pack with (FR-029, FR-030).

| Field | Type | Rules |
|---|---|---|
| id | Int PK | |
| purchaseId | Int → PackPurchase (Cascade) | |
| name | String | 1–100 chars |
| email | String | lower-cased, must differ from `buyerEmail` |
| createdAt | DateTime | |

Indexes: `@@unique([purchaseId, email])`, `@@index([email])`.

Rules: at most 5 rows per purchase. The service enforces this inside a transaction that counts then inserts, with the purchase row locked by a no-op `update` to serialize concurrent adds. Removing a member deletes the row; their existing redemptions are kept, because a redemption references the booking, not the member.

## PackRedemption

One session held by one booking or seat (FR-019 to FR-027).

| Field | Type | Rules |
|---|---|---|
| id | Int PK | |
| purchaseId | Int → PackPurchase (Restrict) | |
| bookingId | Int? → Booking (SetNull) | null only while `RESERVED` for a recurring series |
| attendeeId | Int? → Attendee (SetNull) | Set for seated events (the seat's attendee) |
| recurringEventId | String? | Set for recurring reservations |
| bookerEmail | String | lower-cased verified email that spent the session |
| status | PackRedemptionStatus | See below |
| carriedOverFromId | Int? → PackRedemption (SetNull) | Set on the new row created by a reschedule |
| returnReason | String? | `cancelled`, `rejected`, `reschedule_requested`, `payment_failed`, `seat_removed`, … |
| createdAt / updatedAt | DateTime | |

Indexes:
- `@@index([purchaseId, status])`
- `@@index([bookingId])`
- `@@index([recurringEventId, status])`
- a raw-SQL partial unique index: `UNIQUE (bookingId, COALESCE(attendeeId, 0)) WHERE status = 'USED'`. One booking or seat never holds two sessions.

**State transitions** (the only places `sessionsUsed` changes, besides adjustments)

| From → To | Trigger | sessionsUsed |
|---|---|---|
| ∅ → USED | Single or seat booking created with a pack (same transaction as the booking) | +1 (conditional) |
| ∅ → RESERVED ×n | Recurring series start | +n (conditional, all or nothing) |
| RESERVED → USED | Each occurrence's booking transaction | 0 |
| RESERVED → RETURNED | Series failed, or stale for 15 min | −k |
| USED → CARRIED_OVER, plus a new USED row for the new booking | Reschedule (same transaction as the reschedule's own cancel), seat move, managed reassignment | 0 |
| USED → RETURNED | Cancel (any path), reject, request reschedule, seat removal, provider-driven cancel | −1 per row changed (`updateMany` count) |

**Invariant (FR-027, SC-004)**: `sessionsUsed = count(status ∈ {USED, RESERVED}) + Σ PackAdjustment.delta`, and `0 ≤ sessionsUsed ≤ sessionsTotal`. `SessionPackReconciliationService.verify` checks this, and integration tests run it after every scenario.

## PackAdjustment

A manual change by the owner (FR-031, research R10).

| Field | Type | Rules |
|---|---|---|
| id | Int PK | |
| purchaseId | Int → PackPurchase (Cascade) | |
| delta | Int | ≠ 0. Positive = sessions removed from the holder (used goes up); negative = sessions given back |
| note | String | 1–500 chars, mandatory |
| actorUserId | Int → User (Restrict) | Must be the pack owner |
| createdAt | DateTime | |

The adjustment is applied with a conditional update: `sessionsUsed + delta` must stay within `[0, sessionsTotal]`, otherwise it is refused (edge case "adjust below used").

## PackAuditEntry

An immutable history of every change (FR-036, research R15).

| Field | Type | Rules |
|---|---|---|
| id | Int PK | |
| purchaseId | Int → PackPurchase (Cascade) | |
| action | PackAuditAction | |
| actorType | PackAuditActorType | |
| actorUserId | Int? → User (SetNull) | |
| actorEmail | String? | For HOLDER / BOOKER actors (lower-cased) |
| bookingId | Int? | Plain column, not an FK, so history survives booking deletion |
| sessionsUsedBefore | Int | |
| sessionsUsedAfter | Int | |
| note | String? | |
| data | Json? | e.g. `{ expectedAmount, receivedAmount, expectedCurrency, receivedCurrency }` for `PAYMENT_MISMATCH` |
| createdAt | DateTime | |

Index: `@@index([purchaseId, createdAt])`. The repository exposes `create` and `findByPurchaseId` only.

## Changes to existing models

| Model | Change |
|---|---|
| User | Back-relations `sessionPacks SessionPack[]`, `packCoverageDecisions PackCoverage[]`, `packAdjustments PackAdjustment[]`, `packAuditEntries PackAuditEntry[]`, `closedPackPurchases PackPurchase[]` |
| EventType | Back-relation `packCoverages PackCoverage[]` |
| Booking | Back-relation `packRedemptions PackRedemption[]`. No new columns: whether a booking was paid with a pack is derived from a `USED` redemption, and `paid = true` keeps its existing meaning |
| Attendee | Back-relation `packRedemptions PackRedemption[]` |
| Credential | Back-relations `sessionPacks SessionPack[]`, `packPurchases PackPurchase[]` |
| Feature (data) | Seed row `session-packs`, `enabled = false`, `type = 'OPERATIONAL'` |

The `Payment` model is **not** changed (research R3).

## DTOs (`packages/lib/dto/`)

String literal unions only, with no Prisma enums (`data-dto-boundaries`). Each is validated with Zod at the boundary.

- `SessionPackDto`: id, uid, title, slug, description, sessions, price, currency, validityDays, paymentAppSlug, maxPurchasesPerEmail, archived, purchasable
- `SessionPackWithCoverageDto`: `SessionPackDto` plus `coverage: { eventTypeId, title, slug, length, ownerName, ownerUsername, ownerAvatarUrl, status }[]`
- `SessionPackForSalesPageDto`: public fields only, with usable coverage grouped by host
- `PackPurchaseDto`: uid, packTitle, buyerName, buyerEmail, status (`"PENDING_PAYMENT" | "ACTIVE" | "CLOSED"`), sessionsTotal, sessionsUsed, sessionsLeft, expiresAt, expired, refundFlagged
- `PackPurchaseWithRedemptionsDto`: `PackPurchaseDto` plus `members[]` and `redemptions: { bookingUid, startTime, eventTypeTitle, hostName, status }[]`
- `PackPurchaseForBookerDto`: uid, title, ownerName, sessionsTotal, sessionsUsed, expiresAt, coversEventType, isBuyer, upcoming: `{ bookingUid, startTime, eventTypeTitle, hostName }[]`. Never includes the members list or the manage code.
- `PackCoverageRequestDto`: for the "Included in other packs" tab
- `PackAuditEntryDto`

`manageCodeHash` and credential keys never leave the repository layer. Credential lookups `select` only `id`, `appId` and `app.dirName`, except inside the checkout adapter, which needs `key`.
