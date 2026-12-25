# Data Model: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Prisma models are proposed for `packages/prisma/schema.prisma`. **This is a schema change and requires approval before it is applied** (CLAUDE.md "Ask first"). Field names are camelCase per Prisma convention in this repo. Status values are stored as Prisma enums and mirrored as string-literal unions in `packages/features/session-packs/types.ts` for DTOs (`data-dto-boundaries`).

## Entities

### SessionPack (host definition)

| Field | Type | Notes |
|-------|------|-------|
| id | Int, autoincrement | Internal key, matches repo convention |
| uuid | String, unique | Public-safe identifier for admin references |
| ownerUserId | Int? | Owner; FK to `User`, `onDelete: Cascade` |
| teamId | Int? | Set when a team owns the pack (coordinator case, FR-040) |
| slug | String | Unique per owner: `@@unique([ownerUserId, slug])` |
| title | String | Required |
| description | String? | Optional |
| sessions | Int | 1 to 100 (validated in service) |
| priceAmount | Int | > 0, smallest currency unit (research R-12) |
| currency | String | ISO 4217 |
| validityDays | Int? | 30 to 730, or null for no expiry |
| paymentAppSlug | String | FK to `App.slug`; must be one of the owner's installed payment apps |
| purchaseLimitPerEmail | Int? | Optional (spec Assumption) |
| archivedAt | DateTime? | Set on archive; no new sales when set |
| createdAt / updatedAt | DateTime | |

Relations: `coveredEventTypes SessionPackCoveredEventType[]`, `purchases SessionPackPurchase[]`.

Constraints: `CHECK (sessions BETWEEN 1 AND 100)`, `CHECK (priceAmount > 0)`, `CHECK (validityDays IS NULL OR validityDays BETWEEN 30 AND 730)`.

Price, sessions and validity are copied onto each purchase at sale (FR-006), so edits to the pack never change existing purchases.

### SessionPackCoveredEventType (link)

| Field | Type | Notes |
|-------|------|-------|
| id | Int | |
| packId | Int | FK `SessionPack`, `onDelete: Cascade` |
| eventTypeId | Int | FK `EventType`, `onDelete: Cascade` |
| createdAt | DateTime | |

Constraint: `@@unique([packId, eventTypeId])`. Editing covered event types applies to existing purchases immediately (FR-005): coverage is read from this table at booking time, not copied to purchases. An event type removed or hidden stops being covered for new bookings (spec edge case), and the eligibility check also requires the event type to be publicly visible to its owner's profile (FR-004).

### SessionPackPurchase (one sale)

| Field | Type | Notes |
|-------|------|-------|
| id | Int | |
| uuid | String, unique | |
| packId | Int | FK `SessionPack`, `onDelete: Restrict` (a pack with purchases cannot be deleted, FR-002) |
| buyerName | String | |
| buyerEmail | String | As entered |
| buyerEmailNormalized | String | `trim().toLowerCase()`, indexed |
| status | enum `SessionPackPurchaseStatus` | `PENDING`, `ACTIVE`, `CLOSED` |
| sessionsTotal | Int | Fixed at sale (FR-015); changed only by a recorded adjustment |
| sessionsUsed | Int | Default 0; `CHECK (sessionsUsed >= 0 AND sessionsUsed <= sessionsTotal)` |
| priceAmount | Int | Copied from pack at sale (FR-006) |
| currency | String | Copied from pack |
| validityDays | Int? | Copied from pack |
| expiresAt | DateTime? | Set on activation: `activatedAt + validityDays`; null for no expiry |
| activatedAt | DateTime? | |
| closedAt | DateTime? | |
| manageCodeHash | String, unique | SHA-256 of the manage code (research R-11) |
| externalPaymentId | String? , unique | Payment-app reference (research R-2). Null for manual purchases |
| source | enum | `ONLINE`, `MANUAL` (FR-012) |
| runningLowEmailSentAt | DateTime? | Idempotency for FR-043 |
| expiringEmailSentAt | DateTime? | Idempotency for FR-044 |
| createdAt / updatedAt | DateTime | |

Indexes: `@@index([buyerEmailNormalized])`, `@@index([packId, status])`, `@@index([expiresAt])`.

Derived values (not stored): `sessionsLeft = sessionsTotal - sessionsUsed`.

**State transitions**:

```text
PENDING --payment confirmed (conditional update WHERE status='PENDING')--> ACTIVE
PENDING --older than 7 days, unpaid--> hidden from host list (no deletion; spec Assumption)
ACTIVE  --host closes--> CLOSED
ACTIVE  --expiresAt passes--> still ACTIVE in storage; treated as unusable by eligibility (no write needed)
CLOSED  --never reopened in v1
MANUAL  --created directly as ACTIVE (FR-012)
```

Pending purchases can never have sessions used, because consumption requires `ACTIVE` (R-1).

### SessionPackMember

| Field | Type | Notes |
|-------|------|-------|
| id | Int | |
| purchaseId | Int | FK, `onDelete: Cascade` |
| name | String | |
| email | String | As entered |
| emailNormalized | String | |
| createdAt | DateTime | |

Constraints: `@@unique([purchaseId, emailNormalized])` (duplicate refusal, FR-036). Maximum five per purchase is enforced in `SessionPackMemberService` inside a transaction that counts existing rows. A count-then-insert in one transaction is acceptable here because a race can only overshoot by one member, which the unique constraint does not catch; **VERIFY** whether the limit must be strict under concurrency, and if so use a conditional insert as in R-1.

The buyer's email is never stored as a member (refused by service, FR-036). Members have no login and receive no emails (FR-035).

### SessionPackRedemption (one booking's use of sessions)

| Field | Type | Notes |
|-------|------|-------|
| id | Int | |
| uuid | String, unique | |
| purchaseId | Int | FK, `onDelete: Restrict` |
| bookingId | Int, unique | FK `Booking`; a booking has at most one redemption (spec: "linked to exactly one redemption") |
| sessionCount | Int | 1 for a normal booking; seat count for a seated booking (FR-025); >= 1 |
| status | enum `SessionPackRedemptionStatus` | `USED`, `RETURNED` |
| carriedOver | Boolean | Default false; true for the new booking created by a reschedule (FR-029) |
| previousRedemptionId | Int? | Set on carry-over; links to the redemption that was returned |
| returnedAt | DateTime? | |
| createdAt / updatedAt | DateTime | |

Indexes: `@@index([purchaseId, status])`.

Consumption adds `sessionCount` to `sessionsUsed` (R-1). Returning subtracts it. A seat cancellation returns one session and reduces `sessionCount` by one, so a seated booking's redemption always matches the number of seats still booked.

### SessionPackAuditEntry

| Field | Type | Notes |
|-------|------|-------|
| id | String (uuid) | |
| purchaseId | Int | FK, `onDelete: Restrict` |
| bookingUid | String? | Plain string, no FK (booking-audit convention) |
| action | enum | `PURCHASED`, `MANUAL_RECORDED`, `REDEEMED`, `RETURNED`, `CARRIED_OVER`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED` |
| actorType | enum | `USER`, `GUEST`, `SYSTEM`, `APP` (payment app callbacks; same vocabulary as booking-audit, research R-7) |
| actorId | String? | User uuid, or null for system and payment app |
| sessionsUsedBefore | Int? | |
| sessionsUsedAfter | Int? | |
| sessionsTotalBefore / After | Int? | Set on `ADJUSTED` |
| note | String? | Required for `ADJUSTED` (FR-038) |
| createdAt | DateTime | |

Append-only: the repository exposes no update or delete.

## Relationships

```text
User 1─* SessionPack 1─* SessionPackCoveredEventType *─1 EventType
SessionPack 1─* SessionPackPurchase 1─* SessionPackMember
SessionPackPurchase 1─* SessionPackRedemption 1─1 Booking
SessionPackPurchase 1─* SessionPackAuditEntry
Booking.metadata.sessionPackPurchaseId  (denormalised reference, see contract)
```

## Validation rules (service layer, `packages/features/session-packs/lib/eligibility.ts`)

| Rule | Source | Where |
|------|--------|-------|
| sessions 1..100; price > 0; validity 30..730 or none | FR-003, spec US1 AS4 | `SessionPackService` on save; DB CHECK as backstop |
| slug unique per owner | FR-003 | DB unique + service message |
| delete refused when purchases exist; offer archive | FR-002 | `SessionPackService.delete` |
| "Valid for" event types must be publicly visible to owner | FR-004 | `SessionPackService` |
| purchase must be ACTIVE, unexpired, not closed | FR-009, FR-021, FR-031 | `eligibility.ts` + R-1 predicate |
| purchase covers the event type | FR-021 | `eligibility.ts` (coverage query) |
| booking email is buyer or member (normalised) | FR-021, FR-036 | `eligibility.ts` |
| sessionsLeft >= sessionCount | FR-021, FR-025 | R-1 predicate |
| event type email verification (if required) | spec Assumption | existing booking rule, run before consume |
| adjustment cannot go below sessionsUsed or above sessionsTotal-sold | FR-038 | `SessionPackPurchaseService.adjust` |
| buyer email cannot be added as member; no duplicates; max five | FR-033, FR-036 | `SessionPackMemberService` |
| refusal text for all eligibility failures | FR-021 | one shared constant `PACK_UNAVAILABLE_MESSAGE` |

## Indexes summary

- `SessionPackPurchase(buyerEmailNormalized)`: panel lookup.
- `SessionPackMember(purchaseId, emailNormalized)` unique: member lookup and duplicate check. Also add `SessionPackMember(emailNormalized)` for the panel's member branch.
- `SessionPackPurchase(packId, status)`: host lists.
- `SessionPackRedemption(purchaseId, status)`: balance and host views.
- `SessionPackRedemption(bookingId)` unique: one redemption per booking.

## Migration plan

1. `<ts>_add_session_packs`: create enums, tables, indexes, CHECK constraints. No data migration (new feature).
2. `<ts>_seed_session_packs_feature`: `INSERT INTO "Feature" ("slug","enabled","type","description","createdAt","updatedAt") VALUES ('session-packs', false, 'OPERATIONAL', 'Sell and redeem session packs', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) ON CONFLICT ("slug") DO NOTHING;`

Both are generated with `yarn prisma migrate dev --create-only` per `data-prisma-feature-flags`, then reviewed by hand. Run `yarn prisma generate` after the schema is approved.

## Booking metadata (no new column)

`Booking.metadata` (existing `Json?`) gains an optional key `sessionPackPurchaseUuid` for pack bookings only. The source of truth remains `SessionPackRedemption`. See [contracts/booking-metadata-and-webhooks.md](./contracts/booking-metadata-and-webhooks.md).
