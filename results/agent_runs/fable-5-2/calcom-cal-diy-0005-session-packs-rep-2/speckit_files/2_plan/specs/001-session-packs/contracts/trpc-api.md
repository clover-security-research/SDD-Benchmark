# Contract: tRPC procedures

Routers live in `packages/trpc/server/routers/viewer/sessionPacks/` (signed-in) and `packages/trpc/server/routers/publicViewer/sessionPacks/` (public). Handlers are thin: they call services from `packages/features/session-packs` and return DTOs from `packages/lib/dto`. Every procedure first checks the `session-packs` flag and answers `NOT_FOUND` when it is off.

Types below are shapes, not code. Entities are described in [data-model.md](../data-model.md).

## Signed-in: `viewer.sessionPacks`

Authorisation rule for every procedure in the **Owner** group: the pack (or the purchase's pack) is loaded by id and its `ownerId` must equal the caller; otherwise `NOT_FOUND`. There is no role or team path to another user's pack (FR-045).

### Owner: packs

| Procedure | Input | Output | Errors |
|-----------|-------|--------|--------|
| `list` (query) | `{ includeArchived?: boolean }` | `SessionPackDto[]` with counts of active purchases | |
| `get` (query) | `{ packId }` | `SessionPackWithEventTypesDto` | |
| `paymentApps` (query) | none | `{ credentialId, appSlug, name, currencies[] }[]`: the caller's installed payment apps that have a pack provider | |
| `create` (mutation) | `{ title, slug, description?, sessions, price, currency, validityDays: number \| null, credentialId, maxPurchasesPerEmail?, eventTypeIds: number[] }` | `SessionPackWithEventTypesDto` | `BAD_REQUEST` with the offending field: sessions outside 1–100, price ≤ 0, validity outside 30–730, empty `eventTypeIds`, credential not the caller's payment app or currency unsupported, slug taken |
| `update` (mutation) | `{ packId, ...same fields optional }` | `SessionPackWithEventTypesDto` | as `create` |
| `duplicate` (mutation) | `{ packId }` | new `SessionPackDto` with a free slug; coverage rows are recreated (`PENDING` again for other hosts' event types) | |
| `archive` / `unarchive` (mutation) | `{ packId }` | `SessionPackDto` | |
| `delete` (mutation) | `{ packId }` | `{ deleted: true }` | `CONFLICT` "has purchases, archive instead" when any purchase row exists |

Event types the caller can manage are saved as `OWNER_MANAGED`; all others as `PENDING`, and their managers are notified.

### Owner: Valid for

| Procedure | Input | Output | Notes |
|-----------|-------|--------|-------|
| `searchEventTypes` (query) | `{ query: string (min 2), cursor? }` | `{ items: { eventTypeId, title, slug, host: { name, username, avatarUrl } }[], nextCursor }` | Only event types listed on their host's public profile; matches host name, username or title; rate limited per caller (FR-006) |
| `addEventType` / `removeEventType` (mutation) | `{ packId, eventTypeId }` | coverage row | `addEventType` on an event type not publicly listed and not manageable by the caller gives `NOT_FOUND` |

### Owner: Holders

| Procedure | Input | Output | Errors |
|-----------|-------|--------|--------|
| `holders.list` (query) | `{ packId, cursor?, status? }` | `SessionPackPurchaseWithMembersAndUsesDto[]` (buyer, members, used, left, expiry, status, each use with booking UID, start time, event type title, state) | |
| `holders.addManually` (mutation) | `{ packId, buyerName, buyerEmail }` | purchase, `ACTIVE` at once; Pack purchased email sent | |
| `holders.close` (mutation) | `{ purchaseId }` | purchase plus its upcoming bookings | |
| `holders.adjustSessions` (mutation) | `{ purchaseId, sessionsTotal, note }` | purchase | `BAD_REQUEST` when `note` is empty, `sessionsTotal` < used, or > 1,000 |
| `holders.correctBuyerEmail` (mutation) | `{ purchaseId, buyerEmail }` | purchase; a new Manage pack link is issued and sent to the new address | |
| `holders.replaceManageLink` (mutation) | `{ purchaseId }` | `{ replaced: true }`; the old link stops working, the new one is emailed to the buyer and is not returned | |

### Event type managers: consent

| Procedure | Input | Output | Authorisation |
|-----------|-------|--------|---------------|
| `coverage.listForMe` (query) | none | `{ coverageId, status, pack: { title, ownerName, ownerUsername }, eventType: { id, title } }[]` | rows whose event type the caller can manage |
| `coverage.decide` (mutation) | `{ coverageId, decision: "APPROVE" \| "DECLINE" \| "WITHDRAW" }` | coverage row | caller can manage that event type; the pack's holders are never exposed here (FR-045, US4 AS6) |

### Bookings list

`viewer.bookings.get` and `viewer.bookings.getBookingDetails` gain `paidWithSessionPack: boolean` per booking. No pack fields beyond that are added for hosts who do not own the pack.

## Public: `publicViewer.sessionPacks`

None of these accept or return anything keyed by purchase identifier alone (FR-026).

| Procedure | Input | Output | Notes |
|-----------|-------|--------|-------|
| `salesPage` (query) | `{ username, packSlug }` | `SessionPackSalesPageDto`: title, description, sessions, price, currency, validity, covered event types grouped by host (name, avatar), `onSale` | `NOT_FOUND` for archived, off-sale or unknown packs; only covered event types are listed |
| `listForProfile` (query) | `{ username }` | on-sale packs: title, slug, sessions, price, currency | Drives the Packs tab |
| `startCheckout` (mutation) | `{ username, packSlug, buyerName, buyerEmail }` | `{ purchaseUid, payment: provider client data or redirect URL }` | Rate limited; refuses with a generic message when the per-email limit is reached; creates an `AWAITING_PAYMENT` purchase with snapshots |
| `purchaseStatus` (query) | `{ purchaseUid }` | `{ status: "pending" \| "active" }` | Reads only; never triggers activation; returns nothing else |
| `listForBooker` (query) | `{ eventTypeId, email }` | `{ emailConfirmed: boolean, packs: SessionPackForBookerDto[] }` | `packs` is empty unless this browser (cookie) or session has confirmed `email`; identical shape and timing for "not confirmed" and "no packs" |
| `requestEmailCode` (mutation) | `{ email, eventTypeId, language }` | `{ sent: true }` always | Sends the existing verification-code email regardless of whether the address holds a pack; rate limited per email and requester |
| `manage.get` (query) | `{ token }` | pack title, host, sessions left and total, expiry, status, buyer, members, all uses (start, event type, host, state, booking UID), covered event types | `NOT_FOUND` for unknown tokens; misses are rate limited per requester |
| `manage.addMember` (mutation) | `{ token, name, email }` | members | `CONFLICT` when five members exist; buyer is emailed; the member is not |
| `manage.removeMember` (mutation) | `{ token, memberId }` | members | buyer is emailed |

`SessionPackForBookerDto`: `{ purchaseUid, packTitle, hostName, sessionsLeft, sessionsTotal, expiresAt, upcoming: { startTime, eventTypeTitle, hostName, bookingUid? }[] }`, ordered by `expiresAt` ascending with no-expiry last. `bookingUid` is present only for sessions booked with the confirmed email itself (FR-022). Only usable purchases covering `eventTypeId` are returned.

`publicViewer.event` gains `hasSessionPacks: boolean` (the event type is covered by at least one on-sale or held pack). It is the same for every visitor.

## Errors

Services throw `ErrorWithCode`; routers rely on the existing conversion middleware. The redemption failure is always `ErrorCode.SessionPackNotUsable` with the single user-facing message "This pack can't be used for this booking." whatever the cause.
