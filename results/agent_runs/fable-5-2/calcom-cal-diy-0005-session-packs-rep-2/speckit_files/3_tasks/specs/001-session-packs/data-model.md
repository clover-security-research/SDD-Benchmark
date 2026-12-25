# Phase 1 Data Model: Session Packs

**Feature**: `001-session-packs` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

All models are new and go in `packages/prisma/schema.prisma` with one migration, plus one migration that seeds the `session-packs` feature flag. No existing table changes shape. Field names follow the existing schema's camelCase. Emails are stored trimmed and lower-cased (FR-052). Money is an integer in the smallest currency unit.

## Relationships

```text
User 1 ── * SessionPack 1 ── * SessionPackEventType * ── 1 EventType
                      │
                      └─ 1 ── * SessionPackPurchase 1 ── * SessionPackMember
                                         │ 1 ── 0..1 SessionPackPayment
                                         │ 1 ── *    SessionPackUse * ── 0..1 Booking
                                         └ 1 ── *    SessionPackAudit (plain ids, no FK)

SessionPackEmailConfirmation (standalone, optionally scoped to one purchase)
```

## SessionPack

What a host sells.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `ownerId` | Int → `User`, cascade | Only this user may manage the pack and its purchases (FR-045) |
| `title` | String | 1–100 chars; rendered as text (FR-005) |
| `slug` | String | `slugify`d; unique per owner; cannot be changed to one in use |
| `description` | String? | up to 1,000 chars; rendered with the same safeguards as event type descriptions |
| `sessions` | Int | 1–100 (FR-002) |
| `price` | Int | > 0 |
| `currency` | String | ISO code supported by the payment app |
| `validityDays` | Int? | 30–730, or null for no expiry |
| `credentialId` | Int? → `Credential`, set null | Must belong to `ownerId` and be a payment app with a pack provider (FR-003). Null means off sale |
| `maxPurchasesPerEmail` | Int? | ≥ 1 when set (FR-015) |
| `archivedAt` | DateTime? | Set means not purchasable and not on the profile (FR-004) |
| `createdAt`, `updatedAt` | DateTime | |

Constraints: `@@unique([ownerId, slug])`, `@@index([ownerId])`.

**On sale** = flag on, `archivedAt` null, `credentialId` not null, and at least one covered event type.

**Delete** is allowed only when the pack has no purchase rows at all (FR-001); otherwise archive.

## SessionPackEventType

The link between a pack and an event type, with its consent state (FR-007, FR-008).

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `packId` | Int → `SessionPack`, cascade | |
| `eventTypeId` | Int → `EventType`, cascade | Deleting the event type drops it from the pack |
| `status` | enum `SessionPackCoverageStatus` | `OWNER_MANAGED`, `PENDING`, `APPROVED`, `DECLINED`, `WITHDRAWN` |
| `decidedById` | Int? | User who approved, declined or withdrew |
| `decidedAt` | DateTime? | |
| `createdAt` | DateTime | |

Constraints: `@@unique([packId, eventTypeId])`, `@@index([eventTypeId, status])`.

**Covered** = `APPROVED`, or `OWNER_MANAGED` and the pack's owner can manage the event type right now.

State transitions:

```text
(added, owner can manage)      → OWNER_MANAGED
(added, owner cannot manage)   → PENDING ──approve──▶ APPROVED ──withdraw──▶ WITHDRAWN
                                   └──decline──▶ DECLINED          ▲              │
DECLINED / WITHDRAWN ──owner asks again──▶ PENDING                 └──approve─────┘
any state ──owner removes──▶ (row deleted)
```

Only someone who can manage the event type may approve, decline or withdraw. Existing bookings are never touched by a transition.

## SessionPackPurchase

One client's copy of a pack.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `uid` | String, unique | Public identifier (UUID). Safe to disclose (FR-026, FR-051) |
| `packId` | Int → `SessionPack`, cascade | |
| `buyerName` | String | |
| `buyerEmail` | String | normalised; correctable by the owner (audited) |
| `status` | enum `SessionPackPurchaseStatus` | `AWAITING_PAYMENT`, `ACTIVE`, `CLOSED` |
| `source` | enum `SessionPackPurchaseSource` | `CHECKOUT`, `MANUAL` |
| `sessionsTotal` | Int | Snapshot of the pack at checkout; owner may adjust, never below `sessionsUsed`, never above 1,000 (FR-044) |
| `sessionsUsed` | Int, default 0 | Equals the number of `IN_USE` uses |
| `pricePaid` | Int | Snapshot (FR-014); 0 for manual |
| `currency` | String | Snapshot |
| `validityDays` | Int? | Snapshot |
| `activatedAt` | DateTime? | |
| `expiresAt` | DateTime? | `activatedAt + validityDays`; null = never |
| `closedAt` | DateTime? | |
| `manageTokenHash` | String, unique | SHA-256 of the Manage pack token; the only lookup key |
| `manageTokenEncrypted` | String | Encrypted token, used only to build the buyer's emails |
| `lowBalanceEmailSentAt` | DateTime? | At most one per UTC day (FR-048) |
| `expiringEmailSentAt` | DateTime? | Sent once |
| `createdAt`, `updatedAt` | DateTime | |

Constraints: `@@index([packId])`, `@@index([buyerEmail])`, `@@index([status, expiresAt])`, and in the migration SQL `CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal")`.

**Usable for booking** = `ACTIVE`, not expired, `sessionsUsed < sessionsTotal`.

State transitions:

```text
(checkout started) → AWAITING_PAYMENT ──provider confirms, values match──▶ ACTIVE ──owner closes──▶ CLOSED
                         └── 24 h without payment ──▶ (deleted)
(owner adds holder manually) ───────────────────────────────────────────▶ ACTIVE
```

Activation is a guarded update on `status = 'AWAITING_PAYMENT'`; it happens once (FR-013). Expiry is not a status: an expired purchase is `ACTIVE` with `expiresAt` in the past, so reschedule moves keep working (FR-037). `CLOSED` is terminal.

## SessionPackPayment

The payment a checkout purchase is activated by.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `purchaseId` | Int, unique → `SessionPackPurchase`, cascade | |
| `appSlug` | String | Payment app |
| `externalId` | String, unique | Provider's payment identifier |
| `amount` | Int | Expected amount |
| `currency` | String | Expected currency |
| `receivingAccount` | String | Derived from the owner's credential at checkout |
| `success` | Boolean, default false | |
| `data` | Json | What the client needs to pay; no secrets |
| `createdAt`, `updatedAt` | DateTime | |

Activation requires the provider's reported amount, currency and receiving account to equal the stored ones (FR-012). The credential key is never selected into any response.

## SessionPackMember

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `purchaseId` | Int → `SessionPackPurchase`, cascade | |
| `name` | String | |
| `email` | String | normalised; not the buyer's email |
| `createdAt` | DateTime | |

Constraints: `@@unique([purchaseId, email])`, `@@index([email])`. At most five per purchase, enforced under the purchase row lock (FR-039). Removing a member does not touch their bookings.

## SessionPackUse

One session taken from a purchase for one booking or one seat.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `purchaseId` | Int → `SessionPackPurchase`, cascade | |
| `bookingId` | Int? → `Booking`, set null | |
| `bookingUid` | String | Kept as a plain value for history and links |
| `seatReferenceUid` | String? | Plain value; set for seated events (FR-032) |
| `bookerEmail` | String | The confirmed email that spent the session |
| `status` | enum `SessionPackUseStatus` | `IN_USE`, `RETURNED`, `MOVED` |
| `movedFromUseId` | Int? | The use this one continues after a reschedule |
| `returnReason` | enum? `SessionPackReturnReason` | `CANCELLED`, `REJECTED`, `LAPSED`, `RESCHEDULE_REQUESTED`, `RESCHEDULED_WITHOUT_MOVE`, `BOOKING_DELETED` |
| `createdAt` | DateTime | |
| `endedAt` | DateTime? | When it was returned or moved |

Constraints: `@@index([purchaseId, status])`, `@@index([bookingId])`, and partial unique indexes in the migration SQL: one `IN_USE` row per `bookingId` where `seatReferenceUid` is null, and one `IN_USE` row per `seatReferenceUid`.

State transitions:

```text
(booking or seat created with pack) → IN_USE ──cancel / decline / lapse / request reschedule──▶ RETURNED   (sessionsUsed − 1)
                                        └──reschedule, session moves──▶ MOVED + new IN_USE row (sessionsUsed unchanged)
```

`RETURNED` and `MOVED` are terminal. A booking with any use row, in any state, is a pack-origin booking: its `paid` flag is never inherited by a reschedule (research R2).

Invariants (FR-027, FR-028, FR-035):

- `sessionsUsed` = count of `IN_USE` rows of the purchase, and 0 ≤ `sessionsUsed` ≤ `sessionsTotal`.
- A pack-paid booking and its `IN_USE` row are created in one transaction.
- A session is held by at most one live booking: a move ends the old row in the same transaction that creates the new one.

## SessionPackEmailConfirmation

Evidence that a browser's user controls an email address (FR-020).

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `browserTokenHash` | String | SHA-256 of the random token in the browser's cookie |
| `email` | String | normalised |
| `method` | enum `SessionPackEmailConfirmationMethod` | `CODE`, `MANAGE_LINK` |
| `purchaseId` | Int? → `SessionPackPurchase`, cascade | Set for `MANAGE_LINK`: valid for that purchase only |
| `expiresAt` | DateTime | 30 days for `CODE`, 24 hours for `MANAGE_LINK` |
| `createdAt` | DateTime | |

Constraints: `@@index([browserTokenHash, email])`, `@@index([expiresAt])`. A signed-in user's verified addresses need no row. Rows for an address are deleted when a purchase's buyer email is corrected away from it or a member is removed.

Failed code attempts are counted per normalised email in a small companion table, `SessionPackEmailCodeAttempt` (`emailHash`, `failures`, `windowStartedAt`), so the five-failures limit works without the external limiter.

## SessionPackAudit

Append-only (FR-050).

| Field | Type | Rules |
|-------|------|-------|
| `id` | String (UUID), PK | |
| `packId` | Int | Plain value, no FK |
| `purchaseUid` | String? | Plain value |
| `bookingUid` | String? | Plain value |
| `action` | enum `SessionPackAuditAction` | `PURCHASE_STARTED`, `PURCHASE_ACTIVATED`, `PURCHASE_ADDED_MANUALLY`, `PURCHASE_CLOSED`, `SESSION_TAKEN`, `SESSION_RETURNED`, `SESSION_MOVED`, `SESSIONS_ADJUSTED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `BUYER_EMAIL_CORRECTED`, `MANAGE_LINK_REPLACED`, `COVERAGE_REQUESTED`, `COVERAGE_APPROVED`, `COVERAGE_DECLINED`, `COVERAGE_WITHDRAWN`, `COVERAGE_REMOVED` |
| `actorType` | enum `SessionPackAuditActorType` | `USER`, `MANAGE_LINK`, `BOOKER`, `PAYMENT_PROVIDER`, `SYSTEM` |
| `actorUserId` | Int? | |
| `actorEmail` | String? | |
| `usedBefore`, `usedAfter` | Int? | For actions on a purchase |
| `note` | String? | Mandatory for `SESSIONS_ADJUSTED` (FR-044) |
| `data` | Json? | Action detail (for example totals before and after) |
| `createdAt` | DateTime | |

Constraints: `@@index([purchaseUid])`, `@@index([packId, createdAt])`, `@@index([bookingUid])`. Rows are written in the same transaction as the change they describe and are never updated.

## Feature flag

Migration `seed_session_packs_feature`: `INSERT INTO "Feature" (slug, enabled, description, type) VALUES ('session-packs', false, ..., 'RELEASE') ON CONFLICT (slug) DO NOTHING`. `"session-packs": boolean` is added to `AppFlags` in `packages/features/flags/config.ts`.

## Changes to existing types (no table changes)

- `bookingCreateBodySchema`: optional `sessionPackPurchaseUid: string` (web Booker only; not added to the API schemas).
- `CreateBookingMeta`: optional `sessionPackEmailProof` supplied by the web booking endpoints.
- `CalendarEvent`: optional `sessionPackPurchaseUid`.
- `ErrorCode`: `SessionPackNotUsable`.

## DTOs

In `packages/lib/dto/`, with string-literal unions instead of Prisma enums: `SessionPackDto`, `SessionPackWithEventTypesDto`, `SessionPackPurchaseDto`, `SessionPackPurchaseWithMembersAndUsesDto`, `SessionPackForBookerDto`, `SessionPackSalesPageDto`. None of them carries the Manage token, its hash, a credential key, or `SessionPackPayment.data` beyond what the paying browser needs.
