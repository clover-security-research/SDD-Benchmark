# Data Model: Session Packs

Phase 1 output for [plan.md](./plan.md). The models go in `packages/prisma/schema.prisma` with a normal migration. Items marked **SQL** need hand-written SQL in that migration, because Prisma cannot express them.

## Relationships

```text
User 1──* SessionPack 1──* PackCoverage *──1 EventType
               │
               └──* PackPurchase 1──* PackMember
                         │  1──* PackAccessLink   (one for the holder, one per member)
                         │  1──* PackRedemption *──0..1 Booking
                         └──* PackSessionAdjustment

PackDeviceProof, PackEmailChallenge, PackRateLimit   (proof of email and limits)
PackHistoryEntry                                     (append-only, no foreign keys)
```

Email columns hold the trimmed, lowercased address. Money is an `Int` in the currency's smallest unit, as in the rest of the app.

## SessionPack

| Field | Type | Rules |
|---|---|---|
| `id`, `uid` | Int PK, unique String | |
| `ownerId` | FK `User`, cascade | The only user who can manage the pack |
| `title` | String | 1–100 characters, no URL or control characters |
| `slug` | String | `[a-z0-9-]`, 1–80, not `embed`; unique with `ownerId` |
| `description` | String? | Up to 2,000 characters, plain text |
| `sessions` | Int | 1–100 (**SQL** check) |
| `price` | Int | Above 0 (**SQL** check) |
| `currency` | String | Supported by the chosen app |
| `validityDays` | Int? | 30–730, or null for no expiry (**SQL** check) |
| `paymentAppSlug` | String | Must have a checkout provider |
| `credentialId` | Int?, FK `Credential`, set null | Must belong to the owner. Null means it cannot currently be bought |
| `maxPurchasesPerEmail` | Int? | 1 or more |
| `archivedAt` | DateTime? | |
| `createdAt`, `updatedAt` | DateTime | |

**On sale** when it is not archived, the credential is present, at least one coverage is effective, and the feature is on. Deletion is allowed only with no purchases of any status, checked by the service while the pack row is locked (starting a checkout takes the same lock). The foreign key is `Cascade` rather than `Restrict`, because `Restrict` would block the existing account deletion.

## PackCoverage

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `packId` | FK, cascade | Unique with `eventTypeId` |
| `eventTypeId` | FK `EventType`, cascade | Deleting the event type removes coverage |
| `status` | `WAITING`, `APPROVED`, `DECLINED`, `WITHDRAWN` | |
| `approvedByUserId` | Int? | Who approved |
| `decidedAt`, `lastRequestedAt` | DateTime? | A new request is allowed 24 hours after the last |

**Effective** when `status = APPROVED` **and** `approvedByUserId = EventType.userId`. This one rule is used by the sales page, panel and booking check.

```text
WAITING ──approve──> APPROVED ──withdraw──> WITHDRAWN ──request again──> WAITING
   └────decline────> DECLINED ─────────────request again──────────────────┘
```

The owner's own event types start as `APPROVED`. If an event type changes owner, coverage becomes ineffective and is shown as waiting for the new owner.

## PackPurchase

| Field | Type | Rules |
|---|---|---|
| `id`, `uid` | Int PK, unique String | `uid` appears in webhooks and **never grants access** |
| `packId` | FK, cascade | See the deletion rule above |
| `holderName`, `holderEmail` | String | Index on `holderEmail` |
| `status` | `AWAITING_PAYMENT`, `ACTIVE`, `CLOSED` | |
| `source` | `CHECKOUT`, `MANUAL` | |
| `title`, `price`, `currency`, `validityDays` | | Copied from the pack at checkout, then fixed |
| `sessionsTotal`, `sessionsUsed` | Int | **SQL** check `0 <= sessionsUsed AND sessionsUsed <= sessionsTotal` |
| `activatedAt`, `expiresAt`, `closedAt` | DateTime? | `expiresAt` is set on activation |
| `paymentAppSlug`, `credentialId`, `externalPaymentId` | | App and external id are unique together |
| `checkoutTokenHash` | String?, unique | For the return page; separate from `uid` |
| `checkoutExpiresAt`, `nextSettlementCheckAt`, `settlementAttempts` | | Used by the settlement job |
| `paymentProblem` | String? | `AMOUNT_MISMATCH`, `CURRENCY_MISMATCH`, `PAID_WHEN_CLOSED` |
| `purchasedEmailSentAt`, `lowBalanceEmailSentAt`, `expiringEmailSentAt` | DateTime? | Claimed with a conditional update; adding sessions clears the low-balance one |

```text
AWAITING_PAYMENT ──verified payment──> ACTIVE ──owner closes──> CLOSED
        └────────────owner closes──────────────────────────────────┘
```

Expired is calculated from `expiresAt` and is not a status. An unpaid checkout past `checkoutExpiresAt` is treated as abandoned. **Usable** means `ACTIVE`, not expired, and `sessionsUsed < sessionsTotal`.

`sessionsUsed` always equals the number of redemptions with status `HELD` or `IN_USE`.

## PackMember

`id`, `purchaseId` (FK, cascade), `name`, `email`, `addedAt`, `removedAt?`.

- **SQL** partial unique index on (`purchaseId`, `email`) where `removedAt IS NULL`.
- At most 5 current members, checked while the purchase row is locked.
- The holder's own address is refused.

## PackAccessLink

`id`, `publicId` (unique, random), `purchaseId` (FK, cascade), `memberId?` (null for the holder), `version`, `revokedAt?`.

The token is calculated (see [research R4](./research.md#r4-private-links-and-rate-limits)) and is never stored. **SQL** partial unique index: one unrevoked link per person and purchase.

## PackRedemption

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `purchaseId` | FK, cascade | |
| `email` | String | Main attendee who booked |
| `status` | `HELD`, `IN_USE`, `RETURNED` | |
| `bookingId` | Int?, FK `Booking`, **set null** | Survives deletion of the booking |
| `bookingUid`, `eventTypeId`, `sessionStartsAt` | | Copies for history and the safety net; updated on a move |
| `seatReferenceUid` | String? | Plain text and not a foreign key, because seats are deleted |
| `holdExpiresAt`, `holdGroupId` | | Only while `HELD` |
| `settledAt` | DateTime? | Set when the session has started: never returned or carried over |
| `returnedAt`, `createdAt`, `updatedAt` | DateTime | |

```text
HELD ──booking created──> IN_USE ──ended before start──> RETURNED
  └──failed or expired──> RETURNED     ├──reschedule──> IN_USE (new booking)
                                       └──seat moving to an empty time──> HELD
```

**SQL** partial unique indexes for `IN_USE` rows: one per `bookingId` when there is no seat, and one per `seatReferenceUid`. Indexes on `purchaseId`, `bookingId`, and (`status`, `holdExpiresAt`).

## PackSessionAdjustment

`id`, `purchaseId` (FK, cascade), `delta` (not 0), `note` (required, 1–500 characters), `userId`, `createdAt`. The total cannot go below `sessionsUsed`.

## PackDeviceProof

`id`, `deviceTokenHash`, `email`, `purchaseId?` and `accessLinkId?` (set only for proofs from a pack link; cascade), `expiresAt`, `lastUsedAt`.

`purchaseId` null means the whole address was confirmed. Expiry is 90 days from last use, written at most once a day. Unique on device, email and purchase, with null handled by a partial index (**SQL**).

## PackEmailChallenge

`id`, `publicId` (unique), `email`, `codeHash`, `deviceTokenHash`, `attempts` (up to 5), `expiresAt` (15 minutes), `consumedAt?`.

## PackRateLimit

`key` (PK, hashed), `windowStart`, `count`. Updated with one atomic upsert.

## PackHistoryEntry

Append-only and never updated or deleted by the application.

| Field | Content |
|---|---|
| `id`, `createdAt` | |
| `action` | `PURCHASE_STARTED`, `ACTIVATED`, `PAYMENT_PROBLEM`, `HOLDER_ADDED`, `REDEEMED`, `RELEASED`, `RETURNED`, `CARRIED_OVER`, `KEPT_AFTER_START`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `LINK_REPLACED`, `COVERAGE_REQUESTED`, `COVERAGE_APPROVED`, `COVERAGE_DECLINED`, `COVERAGE_WITHDRAWN` |
| `actorType` | `USER`, `HOLDER`, `MEMBER`, `ATTENDEE`, `SYSTEM` |
| `actorUserId?`, `actorEmail?` | Who acted |
| `packId`, `purchaseId?`, `redemptionId?`, `eventTypeId?`, `bookingUid?` | Plain values without foreign keys |
| `usedBefore?`, `usedAfter?`, `totalBefore?`, `totalAfter?`, `note?` | |

Each entry is written in the same transaction as the change. It never contains a link, token or code.

## Existing models

- `User`, `EventType`, `Credential` and `Booking` gain only relation fields.
- `Booking.paid` is **not** set for pack bookings ([research R5](./research.md#r5-setting-sessions-aside)).
- `Payment` is unchanged.
- `Feature` gets a `session-packs` row, disabled, in its own seed migration.

## Retention

The cron job deletes expired challenges, proofs and rate-limit rows. Deleting a pack owner's account deletes their packs, purchases and redemptions; bookings with other hosts and history entries remain.
