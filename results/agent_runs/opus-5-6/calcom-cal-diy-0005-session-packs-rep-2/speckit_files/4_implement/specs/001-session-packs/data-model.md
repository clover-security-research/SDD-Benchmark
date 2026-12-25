# Data Model: Session Packs

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All changes add new tables; the only edits to existing models are relation fields. No backfill. Money is an integer in the currency's smallest unit. Emails are stored trimmed and in lower case (FR-021).

## Relationships

```text
User ──< SessionPack ──< SessionPackEventType >── EventType
              └──< SessionPackPurchase ──< SessionPackAccess ──< SessionPackEmailProof (link proofs)
                            ├──< SessionPackRedemption >── Booking (nullable)
                            └──< SessionPackNotification
SessionPackAuditEntry → pack and, where relevant, purchase and booking
SessionPackEmailChallenge (standalone)
```

## SessionPack

| Field | Type | Rules |
|---|---|---|
| id, uid | int, uuid unique | |
| userId | FK User, cascade | Owner |
| title | string | Required, up to 100 characters |
| slug | string | Unique with `userId`; slug format; not `embed` |
| description | string? | Rendered as sanitised text |
| sessions | int | 1–100 |
| price, currency | int, string | Price above 0; currency supported by the app |
| validityDays | int? | 30–730; null means no expiry |
| maxPurchasesPerEmail | int? | 1 or more |
| paymentAppSlug | string | App that supports packs |
| credentialId | FK Credential?, set null | Must belong to the owner; null pauses sales |
| archivedAt | datetime? | Set when archived |
| createdAt, updatedAt | datetime | |

**On sale** when: flag on, not archived, credential present, and at least one usable event type.
**Deletable** when it has no purchases in any status.

## SessionPackEventType

| Field | Type | Rules |
|---|---|---|
| packId, eventTypeId | FKs, cascade | Unique together; index on `eventTypeId, status` |
| status | PENDING, APPROVED, DECLINED, WITHDRAWN | |
| requestedAt, decidedAt | datetime | |
| decidedByUserId | FK User?, set null | |

- The owner's own event types start as `APPROVED`; all others start as `PENDING`.
- `PENDING → APPROVED | DECLINED`; `APPROVED → WITHDRAWN`; `DECLINED | WITHDRAWN → APPROVED` by the practitioner. The pack owner can only add or remove the row; adding it again starts at `PENDING`.
- The decision belongs to the event type's owner, or to a team admin or owner if it has a team.
- Visibility (F15) is checked when a row is added, not for existing rows.
- **Usable for booking**: `APPROVED`. **Listed for sale**: also not hidden.

## SessionPackPurchase

| Field | Type | Rules |
|---|---|---|
| id, uid | int, uuid unique | `uid` is the public `packPurchaseId`; grants nothing |
| packId | FK SessionPack, cascade | |
| status | PENDING_PAYMENT, ACTIVE, CLOSED | Expiry is never a status |
| source | CHECKOUT, MANUAL | |
| buyerName, buyerEmail | string | Index on `packId, buyerEmail` |
| title, price, currency, validityDays | copy | Terms shown at checkout |
| sessionsTotal, sessionsUsed | int | `CHECK (sessionsUsed >= 0 AND sessionsUsed <= sessionsTotal)` |
| paymentAppSlug, credentialId, externalId | | `externalId` unique per app |
| lightningInvoice | string? | Payment request shown on the return page while a Lightning payment is pending |
| checkoutTokenHash | string? unique | For the return page |
| nextSettlementAt | datetime? | Null when finished |
| activatedAt, expiresAt, closedAt, createdAt | datetime | `expiresAt = activatedAt + validityDays` |

- `PENDING_PAYMENT → ACTIVE` once, through a conditional update; `ACTIVE → CLOSED`. Manual purchases start as `ACTIVE`.
- **Usable for new bookings**: `ACTIVE`, not expired, and `sessionsUsed < sessionsTotal`.
- `sessionsUsed` counts redemptions in `RESERVED` and `HELD`. A session that has taken place stays `HELD`.
- Adjusting adds to or subtracts from `sessionsTotal`, never below `sessionsUsed`.

## SessionPackAccess (holder and members, with their personal link)

| Field | Type | Rules |
|---|---|---|
| id, purchaseId | FK, cascade | |
| role | HOLDER, MEMBER | One holder; at most 5 current members, checked under the purchase lock |
| name, email | string | Unique `purchaseId, email`; index on `email` |
| linkNonce, linkHash | string | `linkHash` unique; see R8 |
| removedAt | datetime? | Set for members only; adding again clears it and changes the nonce |

## SessionPackEmailChallenge

`id` (uuid), `email`, `codeHash`, `requesterHash`, `attempts` (up to 5), `expiresAt` (15 minutes), `consumedAt`, `createdAt`. Indexed by `email, createdAt` and `requesterHash, createdAt` for the limits in R4. Deleted after 2 days.

## SessionPackEmailProof

| Field | Type | Rules |
|---|---|---|
| browserTokenHash | string, indexed | One browser can hold several proofs |
| email | string | |
| method | CODE, LINK | |
| accessId | FK SessionPackAccess?, cascade | Set for `LINK`; limits the proof to that person and purchase |
| lastUsedAt, expiresAt | datetime | 90 days from last use, updated at most daily |

A proof never replaces the check that the person is still the holder or a current member.

## SessionPackRedemption

| Field | Type | Rules |
|---|---|---|
| id, purchaseId | FK, cascade | |
| state | RESERVED, HELD, RETURNED, CARRIED_OVER | |
| reservationKey, reservedUntil | | While `RESERVED` |
| bookingId | FK Booking?, set null | |
| bookingUid | string? | Survives deletion of the booking |
| seatReferenceUid | string? | Not a foreign key (F11) |
| eventTypeId, bookerEmail, bookerName | | Must match the booking at attach |
| sessionStartsAt | datetime | Used by the start-time rule |
| previousRedemptionId | self FK?, unique | The session can be carried over once |
| claimKey, claimedUntil | | Claimed by a reschedule in progress |
| returnedAt, returnReason | | |

**State transitions**

```text
(new) → RESERVED → HELD → RETURNED        session goes back
            │        └──→ CARRIED_OVER     a new HELD row takes over
            └──→ row deleted               booking failed or reservation expired
```

Partial unique indexes, written in the migration SQL because Prisma cannot express them:

- One `HELD` row per `bookingId` where `seatReferenceUid IS NULL`
- One `HELD` row per `seatReferenceUid` where it is not null

**Invariant (SC-004)**: `sessionsUsed = count(RESERVED) + count(HELD)` for every purchase. The reconciler checks it and logs any difference.

## SessionPackNotification

`purchaseId`, `kind` (PURCHASED, RUNNING_LOW, EXPIRING, MEMBERS_CHANGED), `occurrenceKey`, `payload` (no codes or links), `sentAt`, `attempts`. Unique on `purchaseId, kind, occurrenceKey`.

| Kind | Occurrence key |
|---|---|
| PURCHASED | `activation` |
| RUNNING_LOW | Id of the redemption that brought the balance to 1, evaluated once per request; never when the total is 1 |
| EXPIRING | The expiry date |
| MEMBERS_CHANGED | Audit entry id |

## SessionPackAuditEntry

`packId`, `purchaseId?`, `bookingUid?`, `action`, `actorType` (USER, HOLDER, MEMBER, SYSTEM), `actorUserId?`, `actorAccessId?`, `sessionsUsedBefore?`, `sessionsUsedAfter?`, `sessionsTotalBefore?`, `sessionsTotalAfter?`, `note?`, `createdAt`.

Actions: PURCHASED, ADDED_MANUALLY, REDEEMED, RETURNED, CARRIED_OVER, ADJUSTED, CLOSED, MEMBER_ADDED, MEMBER_REMOVED, APPROVAL_REQUESTED, APPROVED, DECLINED, WITHDRAWN, EVENT_TYPE_REMOVED, PAYMENT_MISMATCH.

Rows are only inserted. Ids are stored without foreign keys, so records outlive what they describe.

## Measurement (FR-049)

| Measure | Source |
|---|---|
| Packs created | `SessionPack.createdAt` |
| Purchases per pack | `SessionPackPurchase` with `activatedAt` set, grouped by pack |
| Share of bookings made with a pack | Bookings on `APPROVED` event types since `decidedAt`: those with a redemption divided by all |
| Time from purchase to first booking | First `REDEEMED` entry minus `activatedAt` |
| Sessions expired unused | `sessionsTotal - sessionsUsed` where `expiresAt < now()` |

## Migrations

1. Tables, enums, indexes, `CHECK` constraint and partial unique indexes.
2. Insert the `session-packs` flag, off, using the pattern in `agents/rules/data-prisma-feature-flags.md`.
3. At GA only: turn the flag on.
