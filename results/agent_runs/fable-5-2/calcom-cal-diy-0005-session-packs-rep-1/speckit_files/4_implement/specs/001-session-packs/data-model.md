# Data Model: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` with one migration under `packages/prisma/migrations/` (plus a separate seed migration for the feature flag). Existing models gain relation fields only; no existing column changes. Emails are stored normalised (`trim().toLowerCase()`). Money is integer minor units, as in `Payment`.

Field types are indicative; exact Prisma syntax is settled in implementation.

## Entities

### SessionPack — what a host sells (spec: Pack)

| Field | Type | Rules |
|-------|------|-------|
| id | Int, autoincrement | |
| ownerId | Int → `User`, onDelete Cascade | only the owner may read settings, edit, archive, delete (FR-003) |
| title | String | 1–100 chars, plain text |
| slug | String | event-type slug rules; reserved: `embed`; `@@unique([ownerId, slug])` |
| description | String? | rendered with the event-type description sanitiser |
| sessions | Int | 1–100 |
| price | Int | > 0 |
| currency | String | one supported by the selected payment app |
| validityDays | Int? | null = no expiry, else 30–730 |
| paymentAppId | String (`App.slug`) | owner must have a credential for it whose service supports pack checkout |
| maxPurchasesPerEmail | Int? | null = unlimited, else ≥ 1 |
| archivedAt | DateTime? | set = not purchasable, hidden from profile (FR-004) |
| createdAt / updatedAt | DateTime | |

Index: `[ownerId, archivedAt]`.

*Derived*: **purchasable** = `archivedAt IS NULL` and ≥ 1 `APPROVED` coverage and the owner has a credential for `paymentAppId` and the feature flag is on. **Deletable** = no purchase with `activatedAt IS NOT NULL` and no `AWAITING_PAYMENT` purchase that has not lapsed (FR-001).

Changing `sessions`, `price`, `currency`, `validityDays` never touches existing purchases (FR-005): purchases copy them.

### SessionPackCoverage — a pack is valid for an event type (spec: Pack coverage)

| Field | Type | Rules |
|-------|------|-------|
| id | Int | |
| packId | Int → `SessionPack`, Cascade | |
| eventTypeId | Int → `EventType`, Cascade | when added: exists, `teamId IS NULL`, not hidden, owner has a username (FR-009) |
| status | enum `SessionPackCoverageStatus` | `PENDING`, `APPROVED`, `WITHDRAWN` |
| decidedByUserId | Int? → `User`, SetNull | who approved / withdrew |
| decidedAt | DateTime? | |
| createdAt | DateTime | |

`@@unique([packId, eventTypeId])`, index `[eventTypeId, status]`.

State transitions:

```text
(add, event type owned by pack owner) ──────────────► APPROVED
(add, owned by someone else) ─► PENDING ─ approve ─► APPROVED
APPROVED / PENDING ─ withdraw or decline (event type owner) ─► WITHDRAWN
WITHDRAWN ─ pack owner adds again ─► PENDING        (own event type ─► APPROVED)
any ─ pack owner removes, or event type deleted ─► row deleted
```

Only `APPROVED` rows make a pack usable on an event type or appear on the sales page (FR-007, FR-011). Changes apply to existing purchases immediately (FR-010). Hiding an event type after it was added does not change the row.

### SessionPackPurchase — one client's copy of a pack (spec: Purchase)

| Field | Type | Rules |
|-------|------|-------|
| id | Int | |
| uid | String, unique (UUID) | public reference; grants no access (FR-060) |
| packId | Int → `SessionPack`, Cascade | deletion of packs with activated purchases is refused in the service |
| buyerName | String | plain text |
| buyerEmail | String | normalised |
| status | enum `SessionPackPurchaseStatus` | `AWAITING_PAYMENT`, `ACTIVE`, `CLOSED`, `LAPSED` |
| source | enum `SessionPackPurchaseSource` | `CHECKOUT`, `MANUAL` |
| sessionsTotal | Int | copied from pack at checkout; changed only by manual adjustment |
| sessionsUsed | Int, default 0 | number of `IN_USE` usages |
| priceAmount / currency | Int / String | copied from pack at checkout (FR-014, FR-015) |
| validityDays | Int? | copied from pack at checkout |
| expiresAt | DateTime? | set at activation = activation time + `validityDays`; null = no expiry |
| checkoutExpiresAt | DateTime? | creation + 24 h for `CHECKOUT` (FR-017) |
| paymentAppId | String? | app used for checkout |
| paymentExternalId | String?, unique | provider's checkout/order/invoice id |
| paidAt / activatedAt | DateTime? | |
| createdByUserId | Int? → `User`, SetNull | owner, for `MANUAL` |
| closedAt / closedByUserId | DateTime? / Int? | |
| manageSecret | String | random 32 bytes; link token is derived from it with the server key |
| manageTokenHash | String, unique | `sha256` of the link token; lookup key |
| manageLinkVersion | Int, default 1 | incremented on replacement; invalidates link grants |
| expiringNoticeSentAt | DateTime? | claim marker for "Pack expiring" |
| createdAt / updatedAt | DateTime | |

Indexes: `[buyerEmail, status]`, `[packId, status]`, `[status, expiresAt]`, `[status, checkoutExpiresAt]`.

Database CHECK constraints (raw SQL in the migration): `sessionsUsed >= 0`, `sessionsTotal >= 0`, `sessionsUsed <= sessionsTotal`.

State transitions:

```text
(checkout started) ─► AWAITING_PAYMENT ─ provider confirms full amount+currency, before checkoutExpiresAt ─► ACTIVE
                      AWAITING_PAYMENT ─ 24 h pass ─► LAPSED            (terminal)
(owner adds holder) ───────────────────────────────────────────────► ACTIVE
ACTIVE ─ owner closes ─► CLOSED                                          (terminal)
```

*Derived*: **usable** = `status = ACTIVE` and (`expiresAt IS NULL` or `expiresAt > now`). Expiry is not a stored status. `sessionsLeft = sessionsTotal − sessionsUsed`. Expiry, closure and returns never alter bookings already made (FR-042).

Activation is a single conditional update (`WHERE status = AWAITING_PAYMENT AND checkoutExpiresAt > now()`); only the request that changes the row sends "Pack purchased" (FR-014).

### SessionPackMember — a person the buyer added (spec: Member)

| Field | Type | Rules |
|-------|------|-------|
| id | Int | |
| purchaseId | Int → `SessionPackPurchase`, Cascade | at most 5 per purchase, enforced in the adding transaction |
| name | String | plain text |
| email | String | normalised; ≠ buyer email; `@@unique([purchaseId, email])` (FR-045) |
| viewSecret / viewTokenHash | String / String unique | member's view-only link, same construction as the manage link |
| createdAt | DateTime | |

Index: `[email]`. Removal deletes the row; bookings and usages already made keep `bookedByEmail` (FR-047).

### SessionPackUsage — one session tied to one booking or seat (spec: Session use)

| Field | Type | Rules |
|-------|------|-------|
| id | Int | |
| purchaseId | Int → `SessionPackPurchase`, Cascade | |
| bookingId | Int? → `Booking`, SetNull | re-pointed on reschedule; null only if the booking row was deleted |
| seatReferenceUid | String? | set for seated bookings: `BookingSeat.referenceUid` (spec A10) |
| eventTypeId | Int? → `EventType`, SetNull | for metrics |
| bookedByEmail | String | normalised booker email |
| bookedByRole | enum | `BUYER`, `MEMBER` |
| status | enum `SessionPackUsageStatus` | `IN_USE`, `RETURNED` |
| originalBookingUid | String | uid of the booking the session was first used for |
| carriedOverCount | Int, default 0 | reschedules carried |
| returnedAt / returnReason | DateTime? / enum? | `CANCELLED`, `SEAT_REMOVED`, `DECLINED`, `RESCHEDULE_REQUESTED`, `BOOKING_REMOVED`, `SWEEP` |
| createdAt | DateTime | |

Indexes: `[purchaseId, status]`, `[bookingId]`, `[seatReferenceUid]`.

Partial unique indexes (raw SQL): `(bookingId) WHERE status = 'IN_USE' AND seatReferenceUid IS NULL`; `(seatReferenceUid) WHERE status = 'IN_USE' AND seatReferenceUid IS NOT NULL`.

State transitions:

```text
(booking accepted with pack, same transaction as the booking insert) ─► IN_USE
IN_USE ─ reschedule ─► IN_USE (bookingId re-pointed, carriedOverCount + 1; sessionsUsed unchanged)
IN_USE ─ booking/seat stops taking place before its start ─► RETURNED (sessionsUsed − 1)   (terminal)
```

Invariant (FR-041): for every purchase, `sessionsUsed = count(usages WHERE status = IN_USE)` and `0 ≤ sessionsUsed ≤ sessionsTotal`. A booking or seat is "paid with pack" if and only if it has an `IN_USE` usage (FR-028, FR-029). `Booking.paid` and `Payment` are not used for pack bookings.

### SessionPackLedgerEntry — the trail (spec: Pack record entry)

| Field | Type | Rules |
|-------|------|-------|
| id | Int | append-only |
| packId | Int → `SessionPack`, Cascade | |
| purchaseId | Int? → `SessionPackPurchase`, Cascade | null for pack-level events (coverage) |
| action | enum `SessionPackLedgerAction` | `CHECKOUT_STARTED`, `ACTIVATED`, `MANUALLY_ADDED`, `LAPSED`, `PAID_AFTER_LAPSE`, `SESSION_USED`, `SESSION_RETURNED`, `CARRIED_OVER`, `ADJUSTED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `LINK_REPLACED`, `COVERAGE_APPROVED`, `COVERAGE_WITHDRAWN`, `CLOSED`, `LIMIT_EXCEEDED_AT_ACTIVATION` |
| actorType | enum | `USER`, `SYSTEM`, `CLIENT_LINK`, `CLIENT_VERIFIED_EMAIL` |
| actorUserId / actorEmail | Int? / String? | |
| usageId | Int? | |
| bookingUid | String? | plain string so it survives booking deletion |
| eventTypeId | Int? | coverage events |
| sessionsTotalBefore / After, sessionsUsedBefore / After | Int? | balance before and after (FR-059) |
| note | String? | required for `ADJUSTED` |
| createdAt | DateTime | |

Index: `[purchaseId, createdAt]`, `[packId, createdAt]`.

### SessionPackEmailChallenge — one-time code (spec: Confirmed email on a device, first half)

| Field | Type | Rules |
|-------|------|-------|
| id | String (UUID) | |
| emailHash | String | HMAC of the normalised email; no plain email stored |
| codeHash | String | HMAC of code + id |
| requesterHash | String | hashed IP |
| attempts | Int, default 0 | max 5; incremented atomically before comparison |
| expiresAt | DateTime | creation + 10 min |
| consumedAt | DateTime? | single use |
| createdAt | DateTime | |

Index: `[emailHash, createdAt]`, `[requesterHash, createdAt]`, `[expiresAt]`. Issuance limits: 5 per email and 20 per requester per hour. Rows are deleted by the cron after expiry.

The second half of "Confirmed email on a device" is **not stored**: it is the signed `cal_pack_proof` cookie (90 days) or a 24-hour link-grant cookie (see research R7).

## Changes to existing models and types

| Where | Change |
|-------|--------|
| `User`, `EventType`, `Booking` | back-relation fields only |
| `Feature` (data) | seed row `session-packs`, disabled, `OPERATIONAL` |
| `packages/features/flags/config.ts`, `apps/web/modules/feature-flags/hooks/useFlags.ts` | add `"session-packs"` |
| `bookingCreateBodySchema` | optional `sessionPack: { purchaseUid }` |
| `CalendarEvent` (`packages/types/Calendar.d.ts`) | optional `sessionPack?: { title: string }` |
| `EventPayloadType` (`packages/features/webhooks/lib/sendPayload.ts`) | optional `sessionPack?: { purchaseUid: string; title: string }` |
| `IAbstractPaymentService` (`packages/types/PaymentService.d.ts`) | three optional pack-checkout methods |
| `ErrorCode` (`packages/lib/errorCodes.ts`) | `SessionPackNotUsable`, `SessionPackNotFound`, plus form-validation codes |
| `TaskPayloads` (`packages/features/tasker/tasker.ts`) | three task types |

## DTOs (`packages/lib/dto/`)

String-literal unions, no Prisma types (`data-dto-boundaries.md`). What each audience may receive is fixed by the DTO, not by the caller:

| DTO | Audience | Contains | Never contains |
|-----|----------|----------|----------------|
| `SessionPackDto` | owner | full pack settings, coverage with status | — |
| `SessionPackPublicDto` | anyone | title, description, sessions, price, currency, validity, approved event types grouped by host (name, username, avatar) | owner email, pending coverage, purchases |
| `SessionPackPurchaseForOwnerDto` | pack owner | buyer, members, balance, expiry, status, usages with booking uid, ledger | manage/member tokens |
| `SessionPackPurchaseForHolderDto` | buyer (Manage link) | pack, balance, expiry, members, all sessions with booking links | other purchases |
| `SessionPackPurchaseForMemberDto` | member | pack title, balance, expiry, **own** sessions | members, others' sessions, manage link (FR-046) |
| `SessionPackBookerPanelItemDto` | proven email in Booker | proven email it belongs to, role, purchase uid, title, owner name, total/used, expiry, `coversEventType`, upcoming sessions per role (FR-024) | tokens |
| `SessionPackCoverageForHostDto` | event type owner | pack title, pack owner name, status | buyers, balances (FR-008, FR-052) |

## Requirement traceability (data)

| Requirement | Enforced by |
|-------------|-------------|
| FR-002 | zod schema shared by form and procedure + service checks (credential, coverage) |
| FR-014, FR-017 | conditional activation update; `paymentExternalId` unique |
| FR-016 | count of ever-activated purchases per pack + email before checkout |
| FR-029, FR-033, SC-004 | conditional increment in the booking transaction; CHECK constraints |
| FR-034 | `seatReferenceUid` + partial unique index |
| FR-037–FR-040 | idempotent `IN_USE → RETURNED` update; usage re-pointing on reschedule |
| FR-041 | counter + usages + ledger before/after; sweep |
| FR-043, FR-049 | derived token, hash lookup, secret regeneration |
| FR-045 | unique `[purchaseId, email]`, count ≤ 5 in transaction |
| FR-059, FR-061 | `SessionPackLedgerEntry`; queries over purchases, usages, bookings |
