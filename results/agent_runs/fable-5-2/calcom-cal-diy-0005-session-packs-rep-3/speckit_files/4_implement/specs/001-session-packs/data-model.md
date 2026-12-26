# Phase 1 Data Model: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new, in `packages/prisma/schema.prisma`. No existing column changes type or nullability (FR-054). Existing models gain relation fields only (`User`, `EventType`, `Credential`, `Booking`, `App`, `AuditActor`). Money is an integer in the currency's smallest unit, as in `Payment.amount`. Emails are stored `trim().toLowerCase()`.

```text
User 1─* Pack 1─* PackEventType *─1 EventType
              1─* PackPurchase 1─* PackMember
                               1─* PackRedemption *─0..1 Booking
                               1─* PackPayment
                               1─* PackAuditLog *─1 AuditActor
PackEmailChallenge, PackEmailProof   (keyed by email; no relation to purchases)
```

---

## Pack

What a host sells.

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `ownerId` | Int → `User`, cascade | only the owner manages the pack (FR-001) |
| `title` | String | 1–100 chars |
| `slug` | String | lowercase, `[a-z0-9-]`, not `embed`; unique with `ownerId` |
| `description` | String? | plain text / safe markdown, ≤ 2 000 chars |
| `sessions` | Int | 1–100 |
| `price` | Int | > 0, smallest currency unit |
| `currency` | String | ISO 4217, must be supported by the chosen app |
| `validityDays` | Int? | 30–730, `null` = no expiry |
| `paymentAppSlug` | String | must be a pack-capable payment app |
| `paymentCredentialId` | Int? → `Credential`, set null | must belong to `ownerId`; `null` after uninstall ⇒ "currently unavailable" |
| `maxPurchasesPerEmail` | Int? | ≥ 1 |
| `archivedAt` | DateTime? | set ⇒ not sold, not listed; purchases keep working |
| `createdAt`, `updatedAt` | DateTime | |

Constraints: `@@unique([ownerId, slug])`, `@@index([ownerId])`. DB `CHECK`s for the numeric ranges.

Rules: delete only when it has **no** `PackPurchase` row of any status (FR-003), enforced in the service (`PackService.delete`). Sellable = not archived AND credential present and valid AND at least one coverage row in `OWN`/`APPROVED` whose event type exists and is not hidden.

---

## PackEventType (coverage)

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `packId` | Int → `Pack`, cascade | |
| `eventTypeId` | Int → `EventType`, cascade | personal, non-hidden event types only (research R12) |
| `status` | enum `PackCoverageStatus` | `OWN`, `PENDING`, `APPROVED`, `DECLINED`, `WITHDRAWN` |
| `requestedAt` | DateTime | |
| `decidedAt` | DateTime? | |
| `decidedByUserId` | Int? | soft reference |

Constraints: `@@unique([packId, eventTypeId])`, `@@index([eventTypeId, status])`.

State transitions:

```text
(add own event type)        → OWN
(add someone else's)        → PENDING ──approve──▶ APPROVED ──withdraw──▶ WITHDRAWN
                                   └──decline──▶ DECLINED                     │
DECLINED / WITHDRAWN ──owner re-requests──▶ PENDING ◀─────────────────────────┘
any ──pack owner removes──▶ (row deleted)
APPROVED/OWN ──event type changes owner──▶ PENDING (evaluated at use and by cron)
```

Covered ⇔ `status ∈ {OWN, APPROVED}` AND event type exists AND `hidden = false` AND (`OWN` ⇒ event type owner = pack owner). Only the event type's owner may approve, decline or withdraw (FR-007, FR-008).

---

## PackPurchase

One buyer's instance of a pack.

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `uid` | String, unique (uuid) | public reference (webhooks, booking request). Opens nothing by itself (FR-052) |
| `packId` | Int → `Pack`, cascade | cascade, so deleting the owner's account is not blocked by sold packs (research R11) |
| `buyerName` | String | |
| `buyerEmail` | String | normalised; holder identity (FR-017) |
| `status` | enum `PackPurchaseStatus` | `AWAITING_PAYMENT`, `ACTIVE`, `CLOSED`, `LAPSED` |
| `source` | enum `PackPurchaseSource` | `CHECKOUT`, `MANUAL` |
| `sessionsTotal` | Int | snapshot at checkout; changed only by manual adjustment |
| `sessionsUsed` | Int, default 0 | = number of `HELD` + `IN_USE` redemptions |
| `price`, `currency` | Int, String | snapshot (FR-011) |
| `validityDays` | Int? | snapshot |
| `paymentAppSlug` | String? | snapshot; `null` for `MANUAL` |
| `activatedAt` | DateTime? | |
| `expiresAt` | DateTime? | `activatedAt + validityDays`, `null` = never |
| `closedAt` | DateTime? | |
| `manageTokenHash` | String, unique | SHA-256 of the manage token |
| `manageTokenEncrypted` | String | `symmetricEncrypt` of the token, for re-sending |
| `lowBalanceEmailSentAt` | DateTime? | once-only claim (FR-048) |
| `expiringEmailSentAt` | DateTime? | once-only claim (FR-048) |
| `createdAt`, `updatedAt` | DateTime | |

Constraints: `CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal")`, `CHECK ("sessionsTotal" >= 1)`; `@@index([buyerEmail, status])`, `@@index([packId, status])`, `@@index([status, expiresAt])`, `@@index([status, createdAt])`.

State transitions:

```text
AWAITING_PAYMENT ──provider confirms exact amount+currency (once)──▶ ACTIVE
AWAITING_PAYMENT ──24 h without payment──▶ LAPSED            (terminal)
(manual holder) ───────────────────────────────────────────▶ ACTIVE
ACTIVE ──owner closes──▶ CLOSED                              (terminal)
```

"Expired" is not a status: it is `status = ACTIVE AND expiresAt <= now()`.
Usable for a new booking ⇔ `status = ACTIVE` AND not expired AND `sessionsUsed < sessionsTotal`.
Every transition is a conditional update on the previous status, which makes activation idempotent (FR-012).

---

## PackMember

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `purchaseId` | Int → `PackPurchase`, cascade | |
| `name` | String | |
| `email` | String | normalised; ≠ buyer email |
| `createdAt` | DateTime | |

Constraints: `@@unique([purchaseId, email])`, `@@index([email])`. At most 5 per purchase, enforced in the service inside a transaction that locks the purchase row (insert-then-count would race).

Holder emails of a purchase = `buyerEmail` ∪ member emails. Removing a member deletes the row; their existing bookings and redemptions are untouched.

---

## PackRedemption (session use)

One session, for one booking or one seat.

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `purchaseId` | Int → `PackPurchase`, cascade | |
| `status` | enum `PackRedemptionStatus` | `HELD`, `IN_USE`, `RETURNED` |
| `bookingId` | Int? → `Booking`, **set null** | `null` while `HELD`, or after the booking row was deleted |
| `bookingUid` | String? | soft copy for history and links |
| `bookingStartTime` | DateTime? | snapshot, used when the booking row is gone |
| `seatReferenceUid` | String? | set for seated events; soft reference |
| `eventTypeId` | Int? | soft reference, for history and metrics |
| `holderEmail` | String | which holder booked |
| `reservationId` | String? | groups the rows reserved for one recurring series |
| `carriedOver` | Boolean, default false | moved from a rescheduled booking at least once |
| `originalBookingUid` | String? | first booking this session was used for |
| `returnReason` | enum `PackReturnReason`? | `CANCELLED`, `REJECTED`, `LAPSED`, `RESCHEDULE_REQUESTED`, `RESCHEDULED_UNCOVERED`, `BOOKING_FAILED`, `BOOKING_DELETED`, `HOLD_EXPIRED` |
| `createdAt` | DateTime | |
| `returnedAt` | DateTime? | |

Constraints (the two partial unique indexes are written by hand in the migration SQL and noted in the schema with the repository's `// @@partial_index(...)` comment convention):

- unique `("bookingId")` where `status = 'IN_USE' AND "seatReferenceUid" IS NULL`
- unique `("bookingId", "seatReferenceUid")` where `status = 'IN_USE' AND "seatReferenceUid" IS NOT NULL`
- `@@index([purchaseId, status])`, `@@index([bookingId])`, `@@index([reservationId])`, `@@index([status, createdAt])`

State transitions:

```text
(single booking / seat)   ──take, inside booking tx──────────▶ IN_USE
(recurring series)        ──reserve N before the loop──▶ HELD ──claim, inside each booking tx──▶ IN_USE
HELD   ──series ended or hold older than 15 min──▶ RETURNED (HOLD_EXPIRED)
IN_USE ──reschedule to a covered event type──▶ IN_USE on the new booking (carriedOver = true; no counter change)
IN_USE ──booking ended before its start by any route──▶ RETURNED          (counter − 1, exactly once)
IN_USE ──booking took place, or ended after its start──▶ stays IN_USE     (owner may restore manually)
```

Invariants (asserted by integration tests and re-checked by the reconciler):

1. `PackPurchase.sessionsUsed` = count of its redemptions in `HELD` or `IN_USE`.
2. `0 ≤ sessionsUsed ≤ sessionsTotal` at all times.
3. A booking (or a seat) has at most one `IN_USE` redemption.
4. A redemption leaves `IN_USE`/`HELD` at most once; `RETURNED` is terminal.
5. A booking is "paid with pack" ⇔ it has an `IN_USE` redemption (or a `RETURNED` one, for history). No other field or client value decides this (FR-027).

A return to a `CLOSED` or expired purchase is recorded like any other; it cannot be re-used because the purchase is not usable (FR-037).

---

## PackPayment

Provider payment for a purchase. Mirrors `Payment` without a booking.

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `uid` | String, unique | used in `/pack-checkout/[uid]` |
| `purchaseId` | Int → `PackPurchase`, cascade | |
| `appId` | String? → `App.slug` | |
| `amount`, `currency` | Int, String | must equal the purchase snapshot |
| `externalId` | String, unique | provider's id; webhook lookup key |
| `success` | Boolean, default false | set only by `activateFromProvider` |
| `data` | Json | provider payload needed by the checkout UI; never contains owner secrets |
| `mismatch` | Json? | provider-reported amount/currency/status when activation was refused |
| `createdAt`, `updatedAt` | DateTime | |

---

## PackAuditLog

| Field | Type | Notes |
|---|---|---|
| `id` | String, PK (uuid v7) | |
| `purchaseUid` | String | soft reference, survives deletion |
| `packId` | Int | soft reference |
| `actorId` | String → `AuditActor`, restrict | owner, buyer/member (guest actor by email), app (payment webhook), system (cron) |
| `action` | enum `PackAuditAction` | `PURCHASE_ACTIVATED`, `SESSION_USED`, `SESSION_RETURNED`, `SESSION_CARRIED_OVER`, `SESSIONS_ADJUSTED`, `MANAGE_LINK_REPLACED`, `PURCHASE_CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `PAYMENT_MISMATCH`, `PAYMENT_AFTER_LAPSE` |
| `bookingUid` | String? | |
| `sessionsUsedBefore`, `sessionsUsedAfter` | Int | |
| `sessionsTotalBefore`, `sessionsTotalAfter` | Int | differ only for adjustments |
| `note` | String? | required for `SESSIONS_ADJUSTED` |
| `timestamp` | DateTime | time of the change (may precede `createdAt` when written by the tasker) |
| `createdAt` | DateTime | |

Indexes: `purchaseUid`, `packId`, `timestamp`. Rows are append-only; no update or delete path exists in the repository class.

---

## PackEmailChallenge

| Field | Type | Notes |
|---|---|---|
| `id` | String, PK (uuid) | returned to the client as the challenge id |
| `email` | String | normalised |
| `codeHash` | String | SHA-256 of `code + id` |
| `attempts` | Int, default 0 | challenge is dead at 5 |
| `expiresAt` | DateTime | created + 10 min |
| `consumedAt` | DateTime? | single use |
| `createdAt` | DateTime | |

Rules: at most 3 unconsumed, unexpired challenges per email (older ones are invalidated). A row is created for every request regardless of whether the email holds a pack (FR-019).

## PackEmailProof

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `browserTokenHash` | String | SHA-256 of the random cookie value |
| `email` | String | normalised |
| `source` | enum `PackProofSource` | `EMAIL_CODE`, `MANAGE_LINK` |
| `expiresAt` | DateTime | created + 90 days |
| `createdAt`, `lastUsedAt` | DateTime | |

Constraints: `@@unique([browserTokenHash, email])`, `@@index([expiresAt])`. At most 10 emails per browser token. Signed-in proof (verified account email) is computed from the session and is not stored here.

---

## Validation rules by requirement

| Rule | Where enforced |
|---|---|
| Pack field ranges (FR-002) | Zod input schema → service → DB `CHECK` |
| Payment app belongs to owner and is pack-capable (FR-004) | `PackService.save`, `PackCheckoutService.start` |
| Coverage needs consent (FR-007) | `PackCoverageService`; `PackBookingAuthorizer` reads only `OWN`/`APPROVED` |
| Purchase usable + holder email proven (FR-024) | `PackBookingAuthorizer`, then again by the conditional update in the transaction |
| Never oversold (FR-026) | conditional update + DB `CHECK` |
| Return at most once (FR-035) | conditional status change on `PackRedemption` |
| Max 5 members, no duplicates, not the buyer (FR-039) | `PackMemberService` under row lock + unique index |
| Total never below used; note required (FR-044) | `PackHolderAdminService.adjust` + DB `CHECK` |
| Owner-only administration (FR-001, FR-043 – FR-045) | every owner procedure loads the pack by `id AND ownerId = ctx.user.id` |

## DTOs (`packages/lib/dto/`)

`PackDto`, `PackWithCoverageDto`, `PackForSalesPageDto`, `PackPurchaseForHolderDto` (Booker panel and manage page; never contains the manage token, other holders' emails for members, or internal ids), `PackPurchaseForOwnerDto`, `PackRedemptionDto`, `PackCoverageRequestDto`. Status fields are string-literal unions, not Prisma enums. Mapping goes through Zod schemas.

## Migrations (order)

1. `add_session_packs_tables` — enums, the nine tables, `CHECK`s, partial unique indexes.
2. `seed_session_packs_feature` — `INSERT INTO "Feature" … ('session-packs', false, 'RELEASE', …) ON CONFLICT DO NOTHING`.

Both are additive; rollback is dropping the new tables and the feature row.
