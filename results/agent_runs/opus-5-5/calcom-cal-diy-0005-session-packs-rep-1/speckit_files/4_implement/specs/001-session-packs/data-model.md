# Data Model: Session Packs

**Feature**: `001-session-packs` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

## Where the schema lives

- **Database**: PostgreSQL via Prisma 6 (`packages/prisma/schema.prisma`).
- **Migrations**:
  - `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql` creates the tables and enums. It also adds a hand-written CHECK constraint, because Prisma doesn't model CHECKs.
  - `<timestamp>_seed_session_packs_feature/migration.sql` seeds the feature flag.
- **Conventions**:
  - `Int @id @default(autoincrement())` primary keys.
  - Public identifiers use `uid String @unique @default(cuid())`.
  - `createdAt` / `updatedAt` on every table.
  - Foreign keys have `@@index` and an explicit `onDelete`.

## Entity overview

```text
User 1───* SessionPack 1───* SessionPackCoverage *───1 EventType
                    │
                    1
                    │
                    *
            SessionPackPurchase 1───* SessionPackMember
                    │ 1
                    ├───* SessionPackRedemption *───0..1 Booking
                    │                          *───0..1 Attendee (seat)
                    └───* SessionPackAuditEntry
Credential 1───* SessionPack   (the payment app used to sell it)
```

---

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `SessionPackCoverageStatus` | `APPROVED`, `PENDING`, `DECLINED` | `PENDING`/`DECLINED` only occur for event types not owned by the pack owner (FR-006, FR-007). |
| `SessionPackPurchaseStatus` | `AWAITING_PAYMENT`, `ACTIVE`, `CLOSED`, `DISCARDED` | `DISCARDED` is for abandoned checkouts older than 24 h (FR-012, A-13). It is kept so history and audit stay intact. |
| `SessionPackPurchaseSource` | `CHECKOUT`, `MANUAL` | `MANUAL` is the host's **Add holder** (FR-013). |
| `SessionPackRedemptionStatus` | `RESERVED`, `USED`, `RETURNED`, `CARRIED_OVER`, `RELEASED` | See the state machine below. |
| `SessionPackAuditAction` | `ACTIVATED`, `MANUAL_ADD`, `REDEEMED`, `RETURNED`, `CARRIED_OVER`, `RELEASED`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `LINK_ROTATED`, `PAYMENT_MISMATCH` | FR-040 and the payment-mismatch edge case. |
| `SessionPackAuditActorType` | `HOST`, `BUYER`, `MEMBER`, `SYSTEM` | |

---

## SessionPack

A host's pack definition (Key Entity "Session Pack").

| Field | Type | Constraints / validation | Source |
|-------|------|--------------------------|--------|
| `id` | Int PK | autoincrement | |
| `uid` | String | unique, cuid | |
| `ownerId` | Int FK → `User.id` | required; `onDelete: Cascade` (Edge "Pack owner deleted") | |
| `title` | String | 1–100 characters, trimmed | FR-002 |
| `slug` | String | slugified, 1–64 characters; `@@unique([ownerId, slug])`; reserved value `embed` (research R-10) | FR-002 |
| `description` | String? | ≤ 2,000 characters; rendered as markdown-safe text | FR-002 |
| `sessionCount` | Int | 1–100 | FR-002 |
| `price` | Int | > 0, smallest currency unit, ≥ `minimumAmount(currency)` of the selected app | FR-002, R-6 |
| `currency` | String | ISO-4217 lower-case, 3 characters | FR-002 |
| `validityDays` | Int? | null means no expiry; otherwise 30–730 | FR-002 |
| `paymentCredentialId` | Int? FK → `Credential.id` | must be a payment credential owned by `ownerId` whose app supports pack checkout; `onDelete: SetNull`. When it is null (app uninstalled), the sales page shows "unavailable" (Edge "payment app uninstalled"). | FR-002, R-6 |
| `paymentAppSlug` | String | the app slug at the time of saving (`stripe`, `paypal`, `hitpay`, `mock-payment-app`) | R-6 |
| `maxPurchasesPerEmail` | Int? | null means unlimited; otherwise ≥ 1 | FR-002, FR-012 |
| `archivedAt` | DateTime? | non-null means archived; archived packs are excluded from public queries | FR-001, FR-003 |
| `createdAt`, `updatedAt` | DateTime | | |

**Indexes**:
- `@@unique([ownerId, slug])`
- `@@index([ownerId, archivedAt])`
- `@@index([paymentCredentialId])`

**Rules**:
- A pack can be **deleted** only if it has no purchases with any status (FR-001). The service checks this and the repository runs a conditional delete. The `SessionPackPurchase.packId` FK uses `onDelete: Restrict` so the database refuses accidental deletes.
- **Edits** to `sessionCount`/`price` affect only future purchases, because each purchase copies its own values (FR-004).
- **Duplicate** creates a new pack copying all fields except `uid`, with slug suffix `-copy[-n]` and coverage rows copied with their current status.
- **Published** means `archivedAt IS NULL`, the flag is on, a `paymentCredentialId` is present, and at least one `APPROVED` coverage exists.

---

## SessionPackCoverage

The link between a pack and an event type (Key Entity "Pack Coverage").

| Field | Type | Constraints | Source |
|-------|------|-------------|--------|
| `id` | Int PK | | |
| `packId` | Int FK → `SessionPack.id` | `onDelete: Cascade` | |
| `eventTypeId` | Int FK → `EventType.id` | `onDelete: Cascade` (Edge "event type deleted") | |
| `status` | `SessionPackCoverageStatus` | `APPROVED` when the event type's `userId = pack.ownerId`, otherwise `PENDING` | FR-006 |
| `requestedById` | Int FK → `User.id` | the pack owner at request time; `onDelete: Cascade` | |
| `decidedById` | Int? FK → `User.id` | the event type owner who approved or declined; `onDelete: SetNull` | FR-007 |
| `decidedAt` | DateTime? | | |
| `withdrawnAt` | DateTime? | set when previously approved coverage is withdrawn; status becomes `DECLINED` | FR-007 |
| `createdAt`, `updatedAt` | DateTime | | |

**Indexes**:
- `@@unique([packId, eventTypeId])`
- `@@index([eventTypeId, status])`, used by the Booker lookup and the "pack exists" prompt

**Rules**:
- Only personal event types can be added: `EventType.userId` must be set and `teamId` null (research R-9). The event type must not be `hidden` at the moment it is added (FR-005).
- Coverage is read **at booking time** (FR-008). A covered event type is usable only when coverage is `APPROVED` and the event type is still not hidden. Becoming hidden later stops new pack bookings (Edge).
- Removing an event type from **Valid for** deletes the row. Existing redemptions are unaffected, because they reference bookings, not coverage.

---

## SessionPackPurchase

One client's purchase (Key Entity "Pack Purchase").

| Field | Type | Constraints | Source |
|-------|------|-------------|--------|
| `id` | Int PK | | |
| `uid` | String | unique cuid; the public id used in webhooks and the checkout return | FR-041 |
| `packId` | Int FK → `SessionPack.id` | `onDelete: Restrict` (deleting a pack with purchases is not allowed). When the account is deleted, the owner cascade is handled by deleting purchases first in the account-deletion path; see the note below. | FR-001 |
| `status` | `SessionPackPurchaseStatus` | default `AWAITING_PAYMENT` (`ACTIVE` for `MANUAL`) | FR-010, FR-013 |
| `source` | `SessionPackPurchaseSource` | | FR-013 |
| `buyerName` | String | 1–100 characters | FR-010 |
| `buyerEmail` | String | normalised (`trim().toLowerCase()`) | FR-043 |
| `buyerLocale` | String | default `"en"`; captured from the sales page or **Add holder** request; used for pack emails | FR-044 |
| `sessionsTotal` | Int | copied from `pack.sessionCount` at checkout; adjustable to 0…1,000 but ≥ `sessionsUsed` | FR-004, FR-034 |
| `sessionsUsed` | Int | default 0; counts `RESERVED` + `USED` redemptions | FR-024 |
| `amount` | Int | copied from `pack.price` at checkout; `0` for `MANUAL` | FR-011 |
| `currency` | String | copied at checkout | FR-011 |
| `paymentAppSlug` | String? | copied at checkout | R-6 |
| `paymentCredentialId` | Int? FK → `Credential.id` | copied at checkout so confirmation can query the provider even if the pack changes app later; `onDelete: SetNull` | R-6 |
| `externalPaymentId` | String? | provider checkout/order id; unique when set | FR-011 |
| `validityDays` | Int? | copied at checkout | A-8 |
| `activatedAt` | DateTime? | set on activation | A-8 |
| `expiresAt` | DateTime? | `activatedAt + validityDays`; null means no expiry | FR-011, A-8 |
| `closedAt` | DateTime? | | FR-034 |
| `manageTokenHash` | String | unique; SHA-256 (hex) of the 32-byte manage token | FR-014, R-11 |
| `lowBalanceNotifiedAt` | DateTime? | set when the balance reaches exactly 1; cleared when it rises above 1 | FR-038, A-16 |
| `expiryNotifiedAt` | DateTime? | | FR-038 |
| `createdAt`, `updatedAt` | DateTime | | |

**Constraints** (written in the migration SQL):

```text
CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal" AND "sessionsTotal" <= 1000)
```

**Indexes**:
- `@@index([packId, status])`
- `@@index([buyerEmail, status])`, for the Booker lookup by buyer
- `@@index([status, createdAt])`, for reconciliation and discard jobs
- `@@index([status, expiresAt])`, for the expiry job
- `@@unique([externalPaymentId])`

**Derived values** (computed, never stored):
- `sessionsLeft = sessionsTotal − sessionsUsed`
- `isUsable(now) = status = ACTIVE ∧ (expiresAt IS NULL ∨ expiresAt > now) ∧ sessionsLeft > 0`, per FR-023 and A-8

**Account deletion**: when a pack owner is deleted, `SessionPack` cascades, but `SessionPackPurchase.packId` is `Restrict`. The user-deletion path (`packages/features/users/lib/deleteUser.ts` and the tRPC delete handlers) therefore calls `SessionPackRepository.deleteAllByOwnerId(userId)` first. That deletes purchases (which cascade to members, redemptions and audit entries), then packs. Bookings with other hosts stay; their redemption rows are deleted with the purchase, so those bookings are "no longer linked to a balance" (Edge "Pack owner deleted").

### Purchase state machine

```text
                 checkout started
                       │
                       ▼
             ┌──────────────────┐  provider says paid with exact amount/currency
             │ AWAITING_PAYMENT │──────────────────────────────────────────────┐
             └──────────────────┘                                              │
               │            │ amount/currency mismatch → stays, audit          │
     > 24 h    │            │ PAYMENT_MISMATCH                                  ▼
     (daily)   ▼                                                        ┌──────────┐
         ┌───────────┐                       host "Add holder" ───────▶ │  ACTIVE  │
         │ DISCARDED │                                                  └──────────┘
         └───────────┘                                                       │ host closes
                                                                             ▼
                                                                       ┌──────────┐
                                                                       │  CLOSED  │
                                                                       └──────────┘
```

- **Activation** is a conditional update `WHERE uid = ? AND status = 'AWAITING_PAYMENT'`. Only the caller that changes the row sends "Pack purchased" and writes `ACTIVATED`, which makes it idempotent (US1-5).
- **Expiry** is not a status. It is evaluated from `expiresAt`, so an expired purchase is still `ACTIVE`, but `isUsable` returns false for it.
- `CLOSED` and `DISCARDED` are terminal. There is no reopen in v1.
- **Per-email limit** (FR-012): count purchases of the same pack where `buyerEmail = ?` and `status IN (ACTIVE, AWAITING_PAYMENT)` and, for `AWAITING_PAYMENT`, `createdAt > now − 24 h`. The check happens in the same transaction as the insert, using a `pg_advisory_xact_lock(hashtext(packId || ':' || email))` so concurrent checkouts can't exceed the limit.

---

## SessionPackMember

A person the buyer has allowed to book with the purchase (Key Entity "Pack Member").

| Field | Type | Constraints | Source |
|-------|------|-------------|--------|
| `id` | Int PK | | |
| `purchaseId` | Int FK → `SessionPackPurchase.id` | `onDelete: Cascade` | |
| `name` | String | 1–100 characters | FR-017 |
| `email` | String | normalised; must differ from `purchase.buyerEmail` | FR-017, FR-043, Edge |
| `createdAt` | DateTime | | |

**Indexes**:
- `@@unique([purchaseId, email])`, which prevents duplicates
- `@@index([email])`, for the Booker lookup by member

**Rules**:
- **At most 5 members per purchase.** The count check and the insert run in one transaction with `SELECT … FOR UPDATE` on the purchase row (US5-2).
- **Removing a member** deletes the row (hard delete). Past and upcoming bookings stay, because redemptions reference the booking or attendee, not the member (US5-3). An audit entry `MEMBER_REMOVED` keeps the history.
- **No email is sent to members** when they are added (FR-017).

---

## SessionPackRedemption

One session held by one booking or seat (Key Entity "Pack Redemption").

| Field | Type | Constraints | Source |
|-------|------|-------------|--------|
| `id` | Int PK | | |
| `purchaseId` | Int FK → `SessionPackPurchase.id` | `onDelete: Cascade` | |
| `status` | `SessionPackRedemptionStatus` | | |
| `reservationId` | String | groups the redemptions reserved by one request (1, or N for a recurring series) | R-2, R-3 |
| `reservedUntil` | DateTime? | `now + 15 min` while `RESERVED`; null after attach | R-2 |
| `bookingId` | Int? FK → `Booking.id` | set on attach; `onDelete: SetNull`, so a deleted booking leaves an orphan that the sweep returns | R-7 |
| `attendeeId` | Int? FK → `Attendee.id` | set for seated events, and for regular bookings too (the booker attendee); `onDelete: SetNull` | FR-032, A-5 |
| `redeemedByEmail` | String | normalised verified email of the booker (buyer or member); drives recipient filtering for emails | FR-037 |
| `carriedOverFromId` | Int? FK → `SessionPackRedemption.id` | self-relation; `onDelete: SetNull` | FR-028 |
| `usedAt` | DateTime? | | |
| `returnedAt` | DateTime? | | |
| `createdAt`, `updatedAt` | DateTime | | |

**Indexes**:
- `@@index([purchaseId, status])`
- `@@index([bookingId])`
- `@@index([attendeeId])`
- `@@index([status, reservedUntil])`, for the stale-reservation sweep
- `@@index([reservationId])`

**Invariant: at most one active redemption per booking or seat** (FR-028). Two partial unique indexes are written in the migration SQL:
- `UNIQUE ("attendeeId") WHERE status = 'USED' AND "attendeeId" IS NOT NULL`
- `UNIQUE ("bookingId") WHERE status = 'USED' AND "attendeeId" IS NULL`

**Balance invariant**: `purchase.sessionsUsed = count(redemptions WHERE status IN ('RESERVED','USED'))`. Every service operation keeps this true in the same transaction. The integration tests assert it after concurrency scenarios.

### Redemption state machine

```text
      reserve (conditional UPDATE on purchase, +1 sessionsUsed)
                         │
                         ▼
                   ┌──────────┐  booking failed / reservedUntil passed
                   │ RESERVED │────────────────────────────────────▶ RELEASED  (−1 sessionsUsed)
                   └──────────┘
                         │ booking/seat created → attach(bookingId, attendeeId)
                         ▼
                   ┌──────────┐  cancel / reject / request reschedule / seat cancel /
                   │   USED   │  booking deleted (sweep) ───────────▶ RETURNED  (−1 sessionsUsed)
                   └──────────┘
                         │ reschedule creates new booking
                         ▼
                   CARRIED_OVER  (old row; new USED row with carriedOverFromId, sessionsUsed unchanged)
```

- **All transitions** are conditional updates on the current status (`WHERE status = 'RESERVED'` or `WHERE status = 'USED'`), which makes every path idempotent (US3-6, Edge "Every cancellation path").
- **A return on a `CLOSED` or expired purchase** still decrements `sessionsUsed`, so the record is accurate. The returned session can't be spent, because `isUsable` is false (US3-5).
- **Release, return and carry-over** do not check the feature flag (FR-039, A-20).

---

## SessionPackAuditEntry

Records who did what to a purchase (Key Entity "Pack Audit Entry").

| Field | Type | Constraints |
|-------|------|-------------|
| `id` | Int PK | |
| `purchaseId` | Int FK → `SessionPackPurchase.id` | `onDelete: Cascade` |
| `action` | `SessionPackAuditAction` | |
| `actorType` | `SessionPackAuditActorType` | |
| `actorUserId` | Int? FK → `User.id` | `onDelete: SetNull` |
| `actorEmail` | String? | normalised; set for buyer/member actions |
| `bookingId` | Int? | plain column, not a foreign key, so it survives booking deletion |
| `redemptionId` | Int? | plain column |
| `sessionsTotalBefore`, `sessionsTotalAfter` | Int | |
| `sessionsUsedBefore`, `sessionsUsedAfter` | Int | |
| `note` | String? | required (non-empty, ≤ 500 characters) for `ADJUSTED` (FR-034) |
| `metadata` | Json? | e.g. `{ providerAmount, providerCurrency }` for `PAYMENT_MISMATCH` |
| `createdAt` | DateTime | |

**Indexes**: `@@index([purchaseId, createdAt])`.

**Rules**:
- **Balance-changing actions** write their audit entry in the same transaction as the change.
- **Notification failures** (emails) are logged, not audited (FR-027).

---

## Changes to existing models

| Model | Change | Why |
|-------|--------|-----|
| `User` | back-relations `sessionPacks`, `sessionPackCoverageRequests` (`requestedById`), `sessionPackCoverageDecisions` (`decidedById`), `sessionPackAuditEntries` | relations only; no new columns |
| `EventType` | back-relation `sessionPackCoverages` | relations only |
| `Credential` | back-relations `sessionPacks`, `sessionPackPurchases` | relations only |
| `Booking` | back-relation `sessionPackRedemptions` | "Paid with pack" label (FR-035), returns |
| `Attendee` | back-relation `sessionPackRedemptions` | per-seat redemptions (A-5) |
| `Feature` (data) | seed row `session-packs` (disabled, `OPERATIONAL`) | FR-039 |

No existing columns change. `Payment`, `Booking.paid` semantics and `BookingStatus` are unchanged. A pack booking sets `paid = true`, the same way a successful payment does.

---

## Validation summary (Zod, shared by tRPC and services)

Defined in `packages/features/session-packs/lib/schemas.ts`. These are framework-agnostic and reused by the tRPC `*.schema.ts` files.

| Schema | Rules |
|--------|-------|
| `packInputSchema` | `title` 1–100; `slug` matches `^[a-z0-9-]{1,64}$` and is not `embed`; `description` ≤ 2,000; `sessionCount` int 1–100; `price` int > 0; `currency` 3 letters; `validityDays` null or int 30–730; `paymentCredentialId` int; `eventTypeIds` int[] with at least 1 element; `maxPurchasesPerEmail` null or int ≥ 1. The `minimumAmount` check runs in the service because it depends on the app. |
| `checkoutInputSchema` | `packUid`; `name` 1–100; `email` valid email, normalised |
| `memberInputSchema` | `name` 1–100; `email` valid email, normalised; must not equal the buyer's email or an existing member's (service) |
| `adjustSessionsInputSchema` | `purchaseUid`; `delta` int ≠ 0; `note` 1–500. The service checks `sessionsUsed ≤ total + delta ≤ 1000`. |
| `bookingPackFieldsSchema` | `sessionPackPurchaseUid?: string`; `packAccessToken?: string`. Both are required together. |
