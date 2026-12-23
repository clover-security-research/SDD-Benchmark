# Session Packs Data Model

This design adds Prisma models in `packages/prisma/schema.prisma` and a migration. Names below describe domain records; implementation may align names with existing Prisma naming conventions.

## Entities

### SessionPack

Saleable pack definition.

| Field | Meaning / validation |
|---|---|
| `id` | Primary key |
| `ownerUserId` | Set when owned by an individual host; relation to `User` |
| `ownerTeamId` | Set when owned by a practice/team; relation to `Team` |
| `slug` | Public address segment; unique within its user or team owner scope |
| `title` | Required, non-empty |
| `description` | Optional |
| `sessionCount` | Integer from 1 through 100 |
| `price` | Positive integer in the repository's smallest currency unit |
| `currency` | Required supported currency code |
| `validityDays` | Null for no expiry; otherwise 30 through 730 |
| `paymentCredentialId` | Installed owner payment credential; server-only relation, never returned to clients |
| `maxPurchasesPerEmail` | Optional positive limit on completed purchases by buyer email |
| `status` | `DRAFT`, `PUBLISHED`, or `ARCHIVED` |
| `createdAt`, `updatedAt` | Audit timestamps |

Exactly one owner relation must be populated. Enforce the rule in the database migration with a check constraint and in service validation. A pack with purchases cannot be deleted; it can be archived. Archiving removes public sale and discovery immediately while leaving purchases usable.

### SessionPackEventType

Join relation between a pack and its currently eligible event types.

| Field | Meaning / validation |
|---|---|
| `sessionPackId` | Relation to `SessionPack` |
| `eventTypeId` | Relation to `EventType` |
| `createdAt` | Relation creation time |

Use a composite primary/unique key on `(sessionPackId, eventTypeId)`. At selection time require an event type that is public and not hidden from its owner's profile. Service authorization permits the pack owner/practice coordinator to choose eligible events across practitioners on the same instance. Public lookup always uses the current relation, so removing an event type immediately removes it from every purchase's future eligibility.

### SessionPackPurchase

One buyer's purchase or owner-recorded manual purchase.

| Field | Meaning / validation |
|---|---|
| `id` | Primary key |
| `sessionPackId` | Relation to pack |
| `buyerName` | Required display name |
| `buyerEmail` | Submitted email for messages |
| `normalizedBuyerEmail` | Trimmed, lowercase value for matching and purchase-limit checks; index with purchase status |
| `sessionTotal` | Immutable snapshot of pack session count taken when checkout begins or a manual purchase is created |
| `availableSessions` | Current mutable balance; never below zero |
| `price` | Immutable amount snapshot taken when checkout begins or a manual purchase is created |
| `currency` | Immutable currency snapshot for that purchase |
| `validityDaysSnapshot` | Immutable validity copied from pack at purchase/manual activation |
| `expiresAt` | Null or expiry based on payment-success/manual activation time |
| `status` | `PENDING_PAYMENT`, `ACTIVE`, or `CLOSED`; `EXPIRED` and `DEPLETED` are derived display/usability states |
| `manageTokenHash` | Unique hash of a cryptographically random bearer token; used for verification |
| `manageTokenCiphertext` | Server-encrypted token for purchase-confirmation delivery/reissue; never returned by reads and decrypted only in the mail service |
| `paymentProvider` | Provider/app slug |
| `paymentCredentialId` | Credential reference used for checkout; no credential contents exposed |
| `externalCheckoutId` | Nullable unique provider checkout/payment reference |
| `activatedAt`, `createdAt`, `updatedAt` | Lifecycle timestamps |

Pending purchases have no redeemable balance and do not count against the completed-purchase email limit. Snapshot session count, price, currency, and validity when checkout begins so edits during an outstanding checkout cannot change what was offered. Verified payment changes status once to `ACTIVE`, initializes balance, and sets expiry from payment-success time. A manual outside-service purchase is created directly as `ACTIVE`, snapshots current terms, and sets expiry from manual activation time. Purchase limits count completed purchases, including closed purchases. Usability requires active status, a positive balance, no expiry or `now < expiresAt`, current event eligibility, and buyer/member email match. The raw management token is never stored or returned; keep encrypted token material inaccessible to normal repository projections and use it only when an authorized mail workflow must construct the private URL.

### SessionPackMember

One additional person authorized to use a purchase.

| Field | Meaning / validation |
|---|---|
| `id` | Primary key |
| `purchaseId` | Relation to purchase |
| `name` | Required display name |
| `email` | Submitted email |
| `normalizedEmail` | Trimmed lowercase email, unique per purchase |
| `createdAt` | Added time |

Enforce at most five current members in a transaction. Removing a member revokes their future eligibility immediately. Members can book but cannot manage membership or use the holder-only management operations.

### SessionPackRedemption

Reservation/use of one session for a single booking occurrence or attendee seat.

| Field | Meaning / validation |
|---|---|
| `id` | Primary key |
| `purchaseId` | Relation to purchase |
| `bookingId` | Required relation to the concrete booking occurrence |
| `bookingSeatId` | Relation to a seated attendee when applicable |
| `status` | `RESERVED`, `CONSUMED`, or `RETURNED` |
| `createdAt`, `updatedAt` | Lifecycle timestamps |

Use a unique idempotency key, a partial unique index on non-seated `bookingId` redemptions, and a unique `bookingSeatId` index for seated redemptions. Recurring occurrences are represented by their concrete booking rows. Reserve in the same database transaction as booking association creation. A pending-confirmation booking keeps its reservation until confirmed, declined, or cancelled. A reschedule moves the redemption to the replacement booking without changing balance; a host-requested reschedule returns the session. A cancellation before the booking start time can return it only once.

### SessionPackActivity

Append-only audit ledger for purchase, redemption, return, reschedule carry-over, adjustment, and closure.

| Field | Meaning / validation |
|---|---|
| `id` | Primary key |
| `purchaseId` | Affected purchase |
| `action` | `PURCHASED`, `REDEEMED`, `RETURNED`, `RESCHEDULED`, `ADJUSTED`, or `CLOSED` |
| `actorType`, `actorId` | Buyer/system/owner and acting user where applicable |
| `bookingId` | Optional related concrete booking |
| `relatedBookingId` | Optional second booking for a reschedule carry-over |
| `redemptionId` | Optional related redemption |
| `delta` | Signed balance change; zero for a pure carry-over/close event if balance is unchanged |
| `balanceBefore`, `balanceAfter` | Exact balance snapshots for audit |
| `note` | Required for owner balance adjustments; optional otherwise |
| `idempotencyKey` | Unique operation identity for retry-safe writes |
| `createdAt` | Action time |

Every balance update and matching activity insert commit in the same transaction. Do not update or delete prior activities. An adjustment cannot reduce available balance below zero. Close changes purchase usability and emits one activity event.

### SessionPackReminder

Delivery deduplication record for reminder dispatch.

| Field | Meaning / validation |
|---|---|
| `id` | Primary key |
| `purchaseId` | Related purchase |
| `reminderType` | `LOW_BALANCE` or `EXPIRY` |
| `triggerActivityId` | Balance activity that caused a low-balance reminder; null for expiry reminder |
| `idempotencyKey` | Unique purchase/type/trigger identity, including a stable expiry key |
| `status` | `PENDING` or `SENT` |
| `sentAt` | Delivery completion time |

Use the unique idempotency key to claim a reminder before sending, then mark it sent after successful delivery; failed claims must be retryable without a second concurrent sender. Expiry reminders are eligible once per purchase at seven days remaining with positive balance. Low-balance reminders are eligible when a balance activity changes available balance to exactly one from another value.

## Relationships

```text
User or Team ──< SessionPack >──< SessionPackEventType >── EventType
                       │
                       └──< SessionPackPurchase >──< SessionPackMember
                                    │
                                    ├──< SessionPackRedemption >── Booking / BookingSeat
                                    ├──< SessionPackActivity
                                    └──< SessionPackReminder
```

## Transaction and State Rules

1. **Pack lifecycle**: `DRAFT → PUBLISHED → ARCHIVED`; published packs may be edited or duplicated. Delete is allowed only when there are no purchases.
2. **Purchase lifecycle**: `PENDING_PAYMENT → ACTIVE → CLOSED`; provider confirmation and manual activation are idempotent. Expired/depleted are derived states and block new redemptions without mutating historical bookings.
3. **Balance**: An atomic conditional decrement or a purchase-row lock guards reservations. Update balance, redemption, and activity together. The operation fails if the purchase is no longer active/unexpired/eligible or lacks capacity.
4. **Bookings**: One session per concrete recurring occurrence or seat. A host confirmation state does not release a reservation. Cancellation before the booking start time or decline returns a reservation at most once. Reschedule carry-over does not change balance.
5. **Authorization**: Owner/team role controls pack administration. The purchase Manage link is a bearer credential scoped to that purchase. Buyer and member access during booking is established by case-insensitive email equality; members have no membership-edit authority.
6. **Historical terms**: Purchase session total, price/currency and validity snapshots do not change when an offer is edited. Current eligible event types are read from `SessionPackEventType` on every new booking attempt.
