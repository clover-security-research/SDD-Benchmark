# Data Model: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

**Status**: Proposed. Not applied to `packages/prisma/schema.prisma` until the schema change is approved (research.md D-5).

Conventions follow the existing Prisma schema: `Int` autoincrement ids, `uid`-style random strings for externally visible identifiers, `createdAt` and `updatedAt` on every table, and explicit `@@index` for lookup paths. Enums are `UPPER_SNAKE_CASE`. Application code maps them to string-literal unions in `packages/lib/dto/` (`data-dto-boundaries`).

## Entities

### SessionPack

A host's offer.

| Field | Type | Notes |
|-------|------|-------|
| id | Int, PK | |
| userId | Int, FK User | Owner (host or coordinator). `onDelete: Cascade`, matching other owner relations. |
| teamId | Int?, FK Team | Set when the pack is created from a team/organization context. Optional in v1. |
| slug | String | Unique per owner: `@@unique([userId, slug])`. Used in the sales page address. |
| title | String | Required. |
| description | String? | Optional. |
| sessionCount | Int | 1..100 (FR-002). Checked in service and by a DB check constraint in the migration. |
| priceInSmallestUnit | Int | > 0 (FR-002). Same convention as `EventType.price`. |
| currency | String | ISO currency code, as used by paid event types. |
| validityDays | Int? | 30..730 or null for no expiry (FR-002). |
| paymentAppId | String | Installed payment app of the owner (FR-002). Foreign key to `App.slug` is not used so that uninstalling an app does not cascade into purchases; the service checks the app is installed at checkout. |
| purchaseLimitPerEmail | Int? | Optional cap (FR-002). |
| status | SessionPackStatus | `ACTIVE` or `ARCHIVED` (FR-006, FR-007). |
| archivedAt | DateTime? | |
| createdAt, updatedAt | DateTime | |

Indexes: `@@unique([userId, slug])`, `@@index([userId, status])`.

Edit rules: changing `sessionCount`, `priceInSmallestUnit`, `currency` or `validityDays` does not change existing purchases (FR-008). Covered event type changes apply immediately (FR-004). Deletion only when no purchases exist (FR-006).

### SessionPackCoveredEventType

Link between a pack and an event type, with the practitioner who owns it.

| Field | Type | Notes |
|-------|------|-------|
| id | Int, PK | |
| sessionPackId | Int, FK SessionPack | `onDelete: Cascade` |
| eventTypeId | Int, FK EventType | Stored by identity (FR-003). |
| practitionerUserId | Int, FK User | Owner of the event type at the time of selection. Used to group the sales page by practitioner (FR-005). |
| createdAt | DateTime | |

Indexes and constraints: `@@unique([sessionPackId, eventTypeId])`, `@@index([eventTypeId])`.

Removal (FR-004): delete the row. Existing bookings remain (Edge case: event type removed).

### SessionPackPurchase

One person's bought copy of a pack.

| Field | Type | Notes |
|-------|------|-------|
| id | Int, PK | |
| publicId | String, unique | Random 16 characters. Sent by the booking form (D-7). |
| sessionPackId | Int, FK SessionPack | |
| buyerName | String | |
| buyerEmail | String | Original casing (for display and emails). |
| buyerEmailNormalized | String | Trimmed and lowercased (D-8). Indexed. |
| status | SessionPackPurchaseStatus | `PENDING_PAYMENT`, `ACTIVE`, `CLOSED` (FR-009, FR-011, FR-032). |
| sessionsSold | Int | Copied from the pack at purchase. Never changes from pack edits (FR-008). |
| sessionsUsed | Int, default 0 | Counter maintained by conditional updates (D-2, D-14). Invariant: `0 <= sessionsUsed <= sessionsSold + adjustments`. |
| expiresAt | DateTime? | Set on activation from `validityDays`. Null when the pack has no expiry. |
| activatedAt | DateTime? | |
| closedAt | DateTime? | |
| manageCodeHash | String, unique | SHA-256 of the manage code (D-4). |
| paymentReference | String? | Payment-app reference for the checkout (R-2). Not a `Payment` row. |
| paymentNote | String? | Set for manual purchases (FR-011). |
| source | SessionPackPurchaseSource | `CHECKOUT` or `MANUAL` (FR-011). |
| createdAt, updatedAt | DateTime | |

Indexes:
- `@@index([buyerEmailNormalized])` for lookups.
- `@@index([sessionPackId, status])` for host views.

Invariants enforced in the claim update (D-2):
- Claim is allowed only when `status = ACTIVE`, `expiresAt IS NULL OR expiresAt > now()`, and `sessionsUsed < sessionsSold`.

Adjustments (FR-032) change `sessionsSold` by a signed amount, recorded as an audit row. Adjusting down below `sessionsUsed` is refused.

### SessionPackMember

A person added by a holder to a purchase.

| Field | Type | Notes |
|-------|------|-------|
| id | Int, PK | |
| sessionPackPurchaseId | Int, FK SessionPackPurchase | `onDelete: Cascade` |
| name | String | |
| email | String | Original casing. |
| emailNormalized | String | D-8. |
| createdAt | DateTime | |

Constraints: `@@unique([sessionPackPurchaseId, emailNormalized])` (no duplicate member; the buyer's own email is checked in the service). Maximum 5 per purchase is enforced in the service inside a transaction with a row lock on the purchase (FR-029, "sixth member refused"). No notification is sent (FR-029).

Removal keeps upcoming bookings in place (User Story 5, scenario 4). Lookup and booking checks stop matching the removed email from that moment.

### SessionPackSessionUse

A record that one booking used one session of a purchase.

| Field | Type | Notes |
|-------|------|-------|
| id | Int, PK | |
| sessionPackPurchaseId | Int, FK SessionPackPurchase | `onDelete: Cascade` |
| bookingId | Int?, FK Booking | Nullable with `onDelete: SetNull` so a hard-deleted booking does not break the record. |
| status | SessionPackSessionUseStatus | `USED` or `RETURNED` (FR-024). |
| carriedOver | Boolean, default false | True after a reschedule carry-over moved this use to a new booking (FR-025). |
| recurringEventId | String? | Set for recurring occurrences (FR-021). |
| seatReferenceId | String? | Set for seated bookings (FR-022). |
| usedAt | DateTime | |
| returnedAt | DateTime? | Set once, on `USED -> RETURNED`. |
| createdAt, updatedAt | DateTime | |

Indexes: `@@index([sessionPackPurchaseId, status])`, `@@index([bookingId])`.

Idempotency: a return is `updateMany where id = ? and status = 'USED'` and decrements `sessionsUsed` only if one row changed (D-14).

### SessionPackAudit

Records who did what on a purchase (FR-032, FR-031 reporting; spec Assumptions "Reporting").

| Field | Type | Notes |
|-------|------|-------|
| id | Int, PK | |
| sessionPackPurchaseId | Int, FK SessionPackPurchase | `onDelete: Cascade` |
| action | SessionPackAuditAction | `CLOSED`, `ADJUSTED`, `MANUAL_CREATED`, `ACTIVATED`, `SESSION_USED`, `SESSION_RETURNED`, `CARRIED_OVER`, `MEMBER_ADDED`, `MEMBER_REMOVED`. |
| actorUserId | Int? | Host who made the change. Null for system events. |
| sessionsBefore | Int? | Before and after values for adjustments (FR-032). |
| sessionsAfter | Int? | |
| note | String? | Required for adjustments in the service (FR-032). |
| bookingId | Int? | For session events. |
| createdAt | DateTime | |

Indexes: `@@index([sessionPackPurchaseId, createdAt])`.

Reconciliation: a failed write to this table is logged, not fatal, because the usage row is the source of truth (spec FR-018 wording, now satisfied by D-2 since the usage row is written in the booking transaction).

## Enums

```text
SessionPackStatus:            ACTIVE | ARCHIVED
SessionPackPurchaseStatus:    PENDING_PAYMENT | ACTIVE | CLOSED
SessionPackPurchaseSource:    CHECKOUT | MANUAL
SessionPackSessionUseStatus:  USED | RETURNED
SessionPackAuditAction:       CLOSED | ADJUSTED | MANUAL_CREATED | ACTIVATED | SESSION_USED
                              | SESSION_RETURNED | CARRIED_OVER | MEMBER_ADDED | MEMBER_REMOVED
```

## Relationships

```text
User 1 ── * SessionPack 1 ── * SessionPackCoveredEventType * ── 1 EventType
SessionPack 1 ── * SessionPackPurchase 1 ── * SessionPackMember
SessionPackPurchase 1 ── * SessionPackSessionUse * ── 0..1 Booking
SessionPackPurchase 1 ── * SessionPackAudit
```

`Booking` gets no new column in v1. The pack link is `SessionPackSessionUse.bookingId`. This keeps `Booking` untouched (FR-039) and lets the booking-list "Paid with pack" marker be a left join from booking to usage.

## State transitions

### SessionPackPurchase.status

```text
(create via checkout)  -> PENDING_PAYMENT
PENDING_PAYMENT        -> ACTIVE        payment confirmed (sets activatedAt and expiresAt)
PENDING_PAYMENT        -> (no change)   payment not confirmed; no sessions granted (edge case)
(create manual)        -> ACTIVE        immediately (FR-011)
ACTIVE                 -> CLOSED        host closes (FR-032); no further claims
CLOSED                 -> (terminal)
```

Expiry is not a status. Claims check `expiresAt`. Existing bookings are unaffected (FR-028).

### SessionPackSessionUse.status

```text
(claim in booking tx)  -> USED
USED                   -> RETURNED     cancel (client, host or system), or host request-reschedule; once only (FR-024, FR-026, FR-027)
USED                   -> USED         reschedule carry-over: bookingId moves to the new booking, carriedOver = true (FR-025, D-13)
```

Carry-over detail: on reschedule, the existing use row is updated in place to point at the new booking, with `carriedOver = true`. The counter `sessionsUsed` is not touched. The original booking is set to cancelled or rescheduled by the existing reschedule flow, so it no longer holds a use. All of this happens in one transaction with the booking changes, and a `CARRIED_OVER` audit row is written.

## Validation rules (from spec)

| Rule | Where enforced |
|------|----------------|
| `sessionCount` in 1..100 (FR-002) | Zod schema for input and a DB check constraint in the migration |
| `priceInSmallestUnit > 0` (FR-002) | Zod schema and DB check constraint |
| `validityDays` in 30..730 or null (FR-002) | Zod schema |
| At least one covered event type (FR-002) | Service, on activation of the pack for sale |
| Covered event type is public and not hidden from the practitioner's profile (FR-003) | Service, on selection |
| Members at most 5 per purchase (FR-029) | Service, in a transaction with a row lock on the purchase |
| Adjustment note required (FR-032) | Zod schema and service |
| Pack with purchases cannot be deleted (FR-006) | Service, before delete |
| Email matching is case-insensitive (FR-033) | `emailNormalized` only |
| Claim respects active, unexpired, covers event type, has session left, email is buyer or member (FR-017) | `SessionPackBookingService.claim`, one conditional update plus checks in the same transaction |

## Migration plan (for approval, D-5)

1. `<ts>_add_session_packs`: create the enums, tables, unique constraints, indexes and check constraints above. No changes to existing tables.
2. `<ts>_seed_session_packs_feature`: `INSERT INTO "Feature" ("slug", "enabled", "type", "description", "createdAt", "updatedAt") VALUES ('session-packs', false, 'OPERATIONAL', 'Session packs: sell and book sessions in bundles', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) ON CONFLICT ("slug") DO NOTHING;`, following `data-prisma-feature-flags`.

Both migrations are additive (FR-039). Rollback is dropping the new tables and the flag row.
