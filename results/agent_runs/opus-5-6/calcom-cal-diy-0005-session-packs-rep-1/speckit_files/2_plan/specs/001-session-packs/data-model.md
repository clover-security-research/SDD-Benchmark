# Data Model: Session Packs

New tables in `packages/prisma/schema.prisma`. No existing data is migrated. Decisions are explained in [research.md](research.md).

All emails are lower-cased before writing or comparing (FR-036). `uid` values are random UUIDs, safe to expose and never sufficient for access.

## Enums

- `PackCoverageStatus`: `PENDING`, `APPROVED`, `DECLINED`, `WITHDRAWN`
- `PackPurchaseStatus`: `PENDING_PAYMENT`, `ACTIVE`, `CLOSED`
- `PackPurchaseSource`: `CHECKOUT`, `MANUAL`
- `PackRedemptionStatus`: `HELD`, `USED`, `RETURNED`, `MOVED`, `RELEASED`
- `PackHistoryAction`: `PACK_CREATED`, `PACK_UPDATED`, `PACK_ARCHIVED`, `COVERAGE_REQUESTED`, `COVERAGE_APPROVED`, `COVERAGE_DECLINED`, `COVERAGE_WITHDRAWN`, `COVERAGE_REMOVED`, `PURCHASED`, `ACTIVATED`, `PAYMENT_MISMATCH`, `LIMIT_EXCEEDED`, `SESSION_USED`, `SESSION_RETURNED`, `SESSION_CARRIED_OVER`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `LINK_REPLACED`

## SessionPack

| Field | Type | Rules |
|---|---|---|
| `id`, `uid` | Int, String | `uid` unique |
| `ownerId` | Int → User | Cascade on user deletion |
| `title` | String | 1–100 characters |
| `slug` | String | Unique with `ownerId`; not `embed` |
| `description` | String? | Shown as plain text |
| `sessions` | Int | 1–100 |
| `price` | Int | Above 0, smallest currency unit |
| `currency` | String | Supported by the payment app |
| `validityDays` | Int? | 30–730, or null for no expiry |
| `paymentAppSlug` | String | App must be able to confirm payments |
| `paymentCredentialId` | Int? → Credential | Must belong to the owner; set null on deletion, which stops sales |
| `purchaseLimitPerEmail` | Int? | 1 or more |
| `archivedAt` | DateTime? | |
| `createdAt`, `updatedAt` | DateTime | |

**On sale** when: switch on, not archived, credential present and at least one approved event type exists.

## PackCoverage

| Field | Type | Rules |
|---|---|---|
| `id` | Int | |
| `packId` | → SessionPack | Cascade |
| `eventTypeId` | → EventType | Cascade; unique with `packId` |
| `status` | PackCoverageStatus | |
| `requestedAt` | DateTime | |
| `decidedAt`, `decidedByUserId` | DateTime?, Int? | |

Index: `(eventTypeId, status)`.

```text
(added, own event type)      → APPROVED
(added, someone else's)      → PENDING → APPROVED → WITHDRAWN
                                       → DECLINED
DECLINED or WITHDRAWN, requested again → PENDING
(removed by pack owner)      → row deleted, history kept
```

Only `APPROVED` rows are advertised or bookable. If an event type changes owner, coverage that the pack owner does not manage returns to `PENDING`.

## PackPurchase

| Field | Type | Rules |
|---|---|---|
| `id`, `uid` | Int, String | `uid` unique |
| `packId` | → SessionPack | **No action** on delete |
| `ownerId` | → User | Cascade; copy of the pack's owner |
| `buyerName`, `buyerEmail` | String | |
| `status` | PackPurchaseStatus | |
| `source` | PackPurchaseSource | |
| `packTitle`, `price`, `currency`, `validityDays` | | Fixed at checkout (FR-010) |
| `sessionsTotal`, `sessionsLeft` | Int | Check: `0 <= sessionsLeft <= sessionsTotal` |
| `activatedAt`, `expiresAt` | DateTime? | `expiresAt = activatedAt + validityDays` |
| `closedAt` | DateTime? | |
| `limitExceeded` | Boolean | Flags FR-012 to the owner |
| `paymentAppSlug`, `paymentCredentialId` | String?, Int? | Null for manual |
| `paymentExternalId` | String? | Unique with `paymentAppSlug` |
| `paymentAccountId` | String? | Receiving account recorded at checkout |
| `paymentData` | Json? | Checkout URL or invoice; never sent to clients whole |
| `expiryNoticeSentAt` | DateTime? | |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `(buyerEmail, status)`, `(ownerId, status)`, `(packId)`, `(status, expiresAt)`.

**Why `ownerId` is stored here**: the "no action" rule lets the database itself refuse deletion of a pack with purchases (FR-001). Deleting the owner's account still works, because purchases and packs are then removed in the same statement. This must have an integration test.

```text
PENDING_PAYMENT ──matching confirmation──► ACTIVE ──owner closes──► CLOSED
manual add ──────────────────────────────► ACTIVE
```

- **Usable**: `ACTIVE`, not past `expiresAt`, `sessionsLeft > 0`, switch on.
- "Expired" is derived, never stored.
- Activation is a conditional update from `PENDING_PAYMENT`; only the request that changes the row sends email.
- A payment that does not match leaves the purchase pending and adds `PAYMENT_MISMATCH`.
- Pending purchases are never purged, since a late payment must be honoured. They therefore also block pack deletion.

## PackMember

| Field | Type | Rules |
|---|---|---|
| `id` | Int | |
| `purchaseId` | → PackPurchase | Cascade |
| `name`, `email` | String | Email unique with `purchaseId`; not the buyer's |
| `slot` | Int | 1–5; unique with `purchaseId` |
| `createdAt` | DateTime | |

The unique `slot` enforces the limit of five under simultaneous requests: a sixth has no free slot. Removing a member deletes the row, revokes their link and deletes proofs made with it.

## PackRedemption

| Field | Type | Rules |
|---|---|---|
| `id` | Int | |
| `purchaseId` | → PackPurchase | Cascade |
| `status` | PackRedemptionStatus | |
| `bookingId` | Int? → Booking | Set null on deletion; null while `HELD` |
| `seatReferenceUid` | String? | Plain value, not a foreign key: seats are deleted on cancellation |
| `eventTypeId` | Int? → EventType | Set null |
| `bookedByEmail`, `bookedByName` | String | |
| `eventTypeTitle`, `hostName`, `startTime` | | Copies for history if the booking is deleted |
| `holdGroupUid`, `heldUntil` | String?, DateTime? | Series only |
| `carriedFromId` | Int? → PackRedemption | Unique |
| `createdAt`, `returnedAt` | DateTime | |

Constraints written in the migration, because Prisma cannot express partial indexes:

- Unique `(bookingId)` where `status = 'USED'` and `seatReferenceUid` is null
- Unique `(seatReferenceUid)` where `status = 'USED'`

Indexes: `(bookingId)`, `(purchaseId, status)`, `(status, heldUntil)`, `(holdGroupUid)`.

```text
single booking or seat ──────────────► USED
series ──► HELD ──occurrence created──► USED
               ──not created, expired─► RELEASED   (sessionsLeft +1)
USED ──cancelled or rejected before start, or returned by owner──► RETURNED (+1)
USED ──rescheduled──► MOVED, and a new USED row with carriedFromId (no change)
```

**Invariant**: `sessionsTotal - sessionsLeft` equals the number of `HELD` and `USED` rows. Every transition changes the row and the balance in one transaction.

An owner's manual return for a started booking (US4 scenario 6) marks that redemption `RETURNED`. Other adjustments change `sessionsTotal` and `sessionsLeft` together by the same amount, so the invariant holds; reducing is conditional on enough sessions left.

## PackLink

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Part of the token; the signature is not stored |
| `purchaseId` | → PackPurchase | Cascade |
| `memberId` | Int? → PackMember | Null for the buyer; cascade |
| `email` | String | |
| `revokedAt` | DateTime? | |
| `createdAt` | DateTime | |

One unrevoked link per purchase and person. Links work for closed or expired purchases, to show history.

## ConfirmedEmail

| Field | Type | Rules |
|---|---|---|
| `id` | Int | |
| `browserTokenHash` | String | SHA-256; unique with `email` |
| `email` | String | |
| `sourceLinkId` | UUID? → PackLink | Null for proof by code |
| `expiresAt` | DateTime | 90 days |

Revoking a link deletes rows with that `sourceLinkId`. Proof by code replaces `sourceLinkId` with null, since it stands on its own.

## PackEmailCode

`browserTokenHash`, `email` (unique together), `codeHash`, `attempts`, `expiresAt`. A new request from the same browser replaces the row. Success deletes it. Each attempt first increments `attempts` with the condition `attempts < 5`.

## PackRateLimit

`key`, `windowStart` (unique together), `count`, `expiresAt`. Keys contain hashes only.

## PackHistoryEntry

`packId` and `purchaseId` (nullable, cascade), `bookingId` (nullable, set null), `action`, `actorUserId` or `actorEmail` (or neither, for the system), `balanceBefore`, `balanceAfter`, `note`, `createdAt`. Entries are written in the same transaction as the change. Links and codes are never recorded.

## Existing models

- `Booking`, `EventType`, `User`, `Credential`: back-relations only, no new columns.
- `Booking.paid`: set to true for non-seated pack bookings. Whether it was a pack is always determined from `PackRedemption`.
- `Feature`: seeded with `session-packs`, disabled.

## Requirement coverage

| Rule | Enforced by |
|---|---|
| Never overspent (FR-020, SC-004) | Conditional decrement and database check |
| One live booking per session (FR-027) | Conditional `USED → MOVED`, unique `carriedFromId`, partial unique indexes |
| Returned once (FR-026) | Conditional `USED → RETURNED` |
| At most five members (FR-035) | Unique `slot` |
| Pack with purchases not deletable (FR-001) | Foreign key |
| Replaced link stops working everywhere (FR-032) | `revokedAt` and deletion by `sourceLinkId` |
