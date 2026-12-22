# Data Model: Session Packs

**Feature**: `001-session-packs` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables live in `packages/prisma/schema.prisma` and are added through a single migration named `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql`. A second migration, `<timestamp>_seed_session_packs_feature`, seeds the feature flag (see [research.md R9](./research.md#r9-feature-flag-fr-035)). Prisma is only accessed from `Prisma*Repository` classes in `packages/features/session-packs/repositories/`. Services and UI use the DTOs listed at the end of this document.

## Enums

```prisma
enum SessionPackCoverageStatus {
  PENDING    // awaiting approval by the event type's host / team admin
  APPROVED
  DECLINED   // declined, or withdrawn after approval
}

enum SessionPackPurchaseStatus {
  PENDING_PAYMENT // checkout started; grants nothing
  ACTIVE
  CLOSED          // closed by owner; no new bookings
  LAPSED          // pending > 24h without confirmed payment
  FLAGGED         // provider amount/currency mismatch; owner must review
}

enum SessionPackPurchaseSource {
  CHECKOUT
  MANUAL
}

enum SessionPackRedemptionStatus {
  RESERVED  // held for an in-flight booking request
  USED      // attached to a live booking (or seat)
  RETURNED  // given back after cancel / reject / request-reschedule / deletion
  RELEASED  // reservation dropped because the booking was never created
}

enum SessionPackAuditAction {
  PURCHASE_CREATED
  PURCHASE_ACTIVATED
  PURCHASE_FLAGGED
  PURCHASE_LAPSED
  PURCHASE_CLOSED
  SESSION_RESERVED
  SESSION_USED
  SESSION_RELEASED
  SESSION_RETURNED
  SESSION_CARRIED_OVER
  SESSIONS_ADJUSTED
  MEMBER_ADDED
  MEMBER_REMOVED
  COVERAGE_REQUESTED
  COVERAGE_APPROVED
  COVERAGE_DECLINED
  COVERAGE_WITHDRAWN
}
```

## Entities

### SessionPack (Session Pack)

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `uid` | `String @unique @default(uuid())` | Used in URLs and DTOs instead of the numeric id |
| `ownerId` | `Int` → `User.id` | `onDelete: Cascade` (R20) |
| `slug` | `String` | `@@unique([ownerId, slug])`. Kebab-case, 1–64 characters. Reserved values: `embed`, `purchased` (R14) |
| `title` | `String` | 1–120 characters |
| `description` | `String?` | ≤ 2,000 characters, markdown-lite like event type descriptions |
| `sessionCount` | `Int` | 1–100 (FR-002) |
| `price` | `Int` | > 0, in the currency's smallest unit |
| `currency` | `String` | ISO 4217, lowercase, validated against the payment app's supported currencies |
| `validityDays` | `Int?` | `null` means no expiry. Otherwise 30–730 |
| `paymentCredentialId` | `Int?` → `Credential.id` | `onDelete: SetNull`. Must be the owner's credential for a pack-capable payment app. When null, the sales page shows "not available" |
| `paymentAppSlug` | `String` | Snapshot of the app `dirName` used to resolve the adapter |
| `maxPurchasesPerEmail` | `Int?` | `null` means unlimited. Otherwise ≥ 1 |
| `published` | `Boolean @default(false)` | |
| `archivedAt` | `DateTime?` | Non-null means archived: no sales and hidden from profile (FR-003) |
| `createdAt`, `updatedAt` | `DateTime` | |

Relations: `coverages SessionPackCoverage[]`, `purchases SessionPackPurchase[]`.

Indexes: `@@index([ownerId, archivedAt, published])`.

**Validation and state**
- A pack is publicly sellable when all of these hold: `published && archivedAt == null && paymentCredentialId != null && ≥1 APPROVED coverage && flag on`.
- **Delete** is allowed only when `purchases.count == 0` (`PENDING_PAYMENT` and `LAPSED` rows count too, for simplicity of audit; the UI offers archive instead).
- **Duplicate** copies all fields except `uid`, `slug` (adds a `-copy-N` suffix), `published = false` and `archivedAt = null`. It copies coverage rows with: owned or auto-approvable → `APPROVED`, otherwise → `PENDING` (acceptance 6.5).
- **Editing** `sessionCount`, `price`, `currency` or `validityDays` affects only future purchases. Purchases snapshot these values (FR-009).

### SessionPackCoverage (Pack Coverage)

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id` | |
| `packId` | `Int` → `SessionPack.id` | `onDelete: Cascade` |
| `eventTypeId` | `Int` → `EventType.id` | `onDelete: Cascade` (deleted event type means no longer covered) |
| `status` | `SessionPackCoverageStatus` | |
| `requestedById` | `Int?` → `User.id` | `SetNull` |
| `decidedById` | `Int?` → `User.id` | `SetNull`. The approver or decliner |
| `decidedAt` | `DateTime?` | |
| `createdAt`, `updatedAt` | | |

Constraints: `@@unique([packId, eventTypeId])`, `@@index([eventTypeId, status])`.

**Rules (FR-004–FR-006, R13)**
- **Adding a coverage row**:
  - If the event type's `userId == pack.ownerId`, or its `teamId` has an accepted `ADMIN`/`OWNER` membership for the owner, the status is `APPROVED` immediately, with `decidedById = owner`.
  - Otherwise the status is `PENDING`, and the approvers get the coverage-request email and a badge.
- **The picker** only returns event types with `hidden = false`. Approval is consent, not visibility, so hiding an event type after approval keeps it covered (edge case).
- **State transitions**:

  | From | To | Who |
  |---|---|---|
  | `PENDING` | `APPROVED` | Approver |
  | `PENDING` | `DECLINED` | Approver |
  | `APPROVED` | `DECLINED` (withdraw) | Approver |
  | `DECLINED` | `PENDING` | Pack owner re-requests |
  | Any | (row deleted) | Pack owner removes the event type |

- **Effect**: coverage is evaluated at reserve time only, so changes apply immediately to existing purchases and never touch existing redemptions (FR-006).

### SessionPackPurchase (Pack Purchase)

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id` | |
| `uid` | `String @unique @default(uuid())` | Public reference. Used in booking input, return URL and webhook payload |
| `packId` | `Int` → `SessionPack.id` | `onDelete: Cascade` |
| `source` | `SessionPackPurchaseSource` | |
| `status` | `SessionPackPurchaseStatus` | |
| `buyerName` | `String` | 1–120 characters |
| `buyerEmail` | `String` | **Normalised** (trim + lowercase, R19) |
| `sessionsTotal` | `Int` | Copied from the pack at creation; changed only by adjustments |
| `sessionsUsed` | `Int @default(0)` | Equals RESERVED + USED redemptions + net manual adjustment effect (see invariants) |
| `priceSnapshot` | `Int` | Pack price at checkout start; used for the provider check (R4) |
| `currencySnapshot` | `String` | |
| `validityDaysSnapshot` | `Int?` | |
| `expiresAt` | `DateTime?` | Set on activation as `activatedAt + validityDaysSnapshot` |
| `activatedAt` | `DateTime?` | |
| `closedAt` | `DateTime?` | |
| `manageCodeHash` | `String @unique` | SHA-256 of the 32-byte random code, used for lookup by `/pack-manage/{code}` |
| `manageCodeEncrypted` | `String` | `symmetricEncrypt(code, CALENDSO_ENCRYPTION_KEY)` (`packages/lib/crypto.ts`). Decrypted server-side only to build the Manage link in emails to the buyer. Never returned in any DTO |
| `paymentAppSlug` | `String?` | |
| `paymentCredentialId` | `Int?` → `Credential.id` | `SetNull`. The credential used for the checkout, needed for confirmation |
| `externalPaymentId` | `String? @unique` | Provider order, invoice or request id. Makes confirmation idempotent |
| `paidAmount` | `Int?` | |
| `paidCurrency` | `String?` | |
| `runningLowNotifiedAt` | `DateTime?` | Running-low email sent once (FR-034) |
| `expiringNotifiedAt` | `DateTime?` | |
| `createdAt`, `updatedAt` | | |

Relations: `members SessionPackMember[]`, `redemptions SessionPackRedemption[]`, `auditLogs SessionPackAuditLog[]`.

Indexes:
- `@@index([packId, status])`
- `@@index([buyerEmail, status])` for panel lookup and the per-email limit
- `@@index([status, createdAt])` for the pending sweep

**State transitions**

```text
                 provider confirms (amount+currency match)
PENDING_PAYMENT ───────────────────────────────────────────▶ ACTIVE ──owner closes──▶ CLOSED
      │  │                                                     ▲
      │  └── provider confirms with mismatch ──▶ FLAGGED ──────┘ (owner may "activate anyway"
      │                                                           or close; both audited)
      └── 24 h without confirmation ──▶ LAPSED
MANUAL source: created directly as ACTIVE (FR-012)
```

**Rules**
- **Usable for a new booking** when `status == ACTIVE`, `expiresAt` is null or in the future, and `sessionsUsed < sessionsTotal` (FR-018). `CLOSED`, expired and `FLAGGED` purchases still allow reschedules (FR-025, FR-027).
- **Per-email limit (FR-011)**: count purchases of the pack with `buyerEmail = normalised email` and `status ∈ {ACTIVE, CLOSED, FLAGGED}`. Refuse checkout or manual add when `count >= maxPurchasesPerEmail`. `PENDING_PAYMENT` and `LAPSED` do not count.
- **Adjustment (FR-030)**: `newTotal = sessionsTotal + delta`, where `delta` is non-zero and the note (1–500 characters) is required. Refused if `newTotal < sessionsUsed` or `newTotal > 1000`. The service validates this; the repository applies it under the row lock.

### SessionPackMember (Pack Member)

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id` | |
| `purchaseId` | `Int` → `SessionPackPurchase.id` | `onDelete: Cascade` |
| `name` | `String` | 1–120 characters |
| `email` | `String` | Normalised |
| `createdAt` | | |

Constraints: `@@unique([purchaseId, email])`, `@@index([email])`.

**Rules (FR-028)**
- At most 5 members per purchase, checked under the purchase row lock.
- `email != buyerEmail`, and no duplicates.
- Removing a member deletes the row, which immediately revokes use. Their existing redemptions are unaffected.
- No email is sent on add.

### SessionPackRedemption (Pack Redemption)

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id` | |
| `uid` | `String @unique @default(uuid())` | |
| `purchaseId` | `Int` → `SessionPackPurchase.id` | `onDelete: Cascade` |
| `status` | `SessionPackRedemptionStatus` | |
| `reservationToken` | `String?` | Groups the rows reserved by one request (one for a single booking, N for a series) |
| `reservedUntil` | `DateTime?` | `now + 15 min`. The sweep releases rows past it |
| `bookingId` | `Int?` → `Booking.id` | `onDelete: SetNull` (deletion counts as returnable; R8) |
| `bookingSeatId` | `Int?` → `BookingSeat.id` | `onDelete: SetNull`. Set for seat redemptions |
| `isSeat` | `Boolean @default(false)` | Distinguishes "seat deleted" from "never a seat" |
| `bookedByEmail` | `String` | Normalised. Buyer or member who booked; shown in the holder and manage views |
| `carriedOverFromBookingUid` | `String?` | Last booking it moved from on reschedule |
| `usedAt` | `DateTime?` | |
| `returnedAt` | `DateTime?` | |
| `createdAt`, `updatedAt` | | |

Indexes:
- `@@index([purchaseId, status])`
- `@@index([bookingId])`
- `@@index([reservationToken])`
- `@@index([status, reservedUntil])` for the release sweep
- `@@index([status, bookingId])` for the return sweep

**State transitions**

```text
RESERVED ──attach in booking tx──▶ USED ──cancel/reject/request-reschedule/booking or seat deleted──▶ RETURNED
   │                                │
   └──booking not created / expired─┴─▶ (RESERVED only) RELEASED
USED ──reschedule (same tx as new booking)──▶ USED (bookingId := new booking, carriedOverFromBookingUid := old uid)
```

**Return rule (R8)**: a redemption with status `USED` is returned when any of these hold:
- `booking.status ∈ {CANCELLED, REJECTED}`
- `bookingId IS NULL`
- `isSeat AND bookingSeatId IS NULL`

The `USED → RETURNED` update is conditional on `status = USED`, so each session is returned at most once (FR-026).

### SessionPackAuditLog (Pack Audit Entry)

| Field | Type | Rules |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `purchaseId` | `Int?` → `SessionPackPurchase.id` | `onDelete: Cascade` |
| `packId` | `Int` → `SessionPack.id` | `onDelete: Cascade`. Coverage events have a pack but no purchase |
| `action` | `SessionPackAuditAction` | |
| `actorType` | `String` | `"USER" \| "BUYER" \| "MEMBER" \| "SYSTEM" \| "PROVIDER"` |
| `actorUserId` | `Int?` | Soft reference, no FK, so the history survives deletion of the user |
| `actorEmail` | `String?` | Normalised, for buyer and member actors |
| `bookingUid` | `String?` | Plain string, like `BookingAudit` |
| `eventTypeId` | `Int?` | For coverage events |
| `sessionsUsedBefore` | `Int?` | |
| `sessionsUsedAfter` | `Int?` | |
| `sessionsTotalBefore` | `Int?` | |
| `sessionsTotalAfter` | `Int?` | |
| `note` | `String?` | Required for `SESSIONS_ADJUSTED` and `PURCHASE_CLOSED` (UI) |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([purchaseId, createdAt])`, `@@index([packId, createdAt])`.

The table is append-only. It is written in the **same transaction** as the change it records (FR-036).

### Changes to existing models

| Model | Change | Why |
|---|---|---|
| `User` | Back-relations `sessionPacks`, `sessionPackCoverageRequests`, `sessionPackCoverageDecisions` | Prisma relation requirements only; no columns |
| `EventType` | Back-relation `sessionPackCoverages` | |
| `Booking` | Back-relation `sessionPackRedemptions` | "Paid with pack" lookups; **no new column**. `paid = true` is set as today |
| `BookingSeat` | Back-relation `sessionPackRedemptions` | |
| `Credential` | Back-relations from `SessionPack` and `SessionPackPurchase` | |
| `Feature` (data) | Seed row `session-packs` with `enabled = false` and type `RELEASE` | FR-035 |

## Invariants (verified by integration tests, SC-003)

1. `0 ≤ sessionsUsed ≤ sessionsTotal` for every purchase, at all times.
2. `sessionsUsed = count(redemptions WHERE status IN (RESERVED, USED))`. Manual adjustments change `sessionsTotal`, never `sessionsUsed`; the spec's "sessions used = attachments + manual adjustments" is satisfied by expressing adjustments on the total, which keeps (1) simple to enforce.
3. Each `USED` redemption references at most one booking. Each live booking references at most one `USED` redemption, or one per seat for seated events.
4. A redemption moves to `RETURNED` at most once.
5. Every change to `sessionsUsed`, `sessionsTotal`, `status` or coverage has exactly one matching audit row in the same transaction.

## DTOs (`packages/lib/dto/`, ORM-agnostic string unions)

The `packages/lib/dto/` location follows `data-dto-boundaries.md`. Each DTO has a Zod schema next to it, which tRPC outputs and repository mappers use to parse data.

| DTO | Fields (summary) | Used by |
|---|---|---|
| `SessionPackDto` | `uid`, `slug`, `title`, `description`, `sessionCount`, `price`, `currency`, `validityDays`, `paymentAppSlug`, `maxPurchasesPerEmail`, `published`, `archived`, `purchaseCount` | Host list and editor |
| `SessionPackCoverageDto` | `eventTypeId`, `eventTypeTitle`, `eventTypeSlug`, `length`, `host: { id, name, username, avatarUrl }`, `status: "PENDING" \| "APPROVED" \| "DECLINED"` | Editor, approvals, sales page |
| `SessionPackForSalesPageDto` | Public fields of the pack, plus `owner: { name, username, avatarUrl }`, `coveredByHost: { host, eventTypes[] }[]` (APPROVED only), `available: boolean` | Sales page, profile tab |
| `SessionPackPurchaseForHolderDto` | `uid`, `buyerName`, `buyerEmail`, `members[]`, `sessionsTotal`, `sessionsUsed`, `expiresAt`, `status`, `source`, `sessions: { bookingUid, startTime, eventTypeTitle, hostName, bookingStatus, bookedByEmail, status }[]` | Holders view (owner only) |
| `SessionPackForBookerDto` | `purchaseUid`, `title`, `ownerName`, `sessionsTotal`, `sessionsUsed`, `expiresAt`, `coversEventType: boolean`, `upcoming: { startTime, eventTypeTitle, hostName, bookingUid?: string }[]` | Booker panel. `bookingUid` is present only when the verified email is that booking's attendee (FR-016) |
| `SessionPackForManagePageDto` | Pack summary, `sessionsTotal`, `sessionsUsed`, `expiresAt`, `members[]`, `sessions[]` (past and upcoming, with `bookedByEmail` and booking link), `bookableEventTypes[]` (with "Book with this pack" URLs carrying a purchase-scoped token) | Manage page |
| `SessionPackAuditEntryDto` | `action`, `actorLabel`, `bookingUid`, before/after counts, `note`, `createdAt` | Holders history |
| `PackBookingContext` (internal) | `purchaseUid`, `reservationToken`, `title`, `buyerEmail`, `sessionsLeftAfter` | Passed through the booking service to `saveBooking`, emails and the webhook payload |
