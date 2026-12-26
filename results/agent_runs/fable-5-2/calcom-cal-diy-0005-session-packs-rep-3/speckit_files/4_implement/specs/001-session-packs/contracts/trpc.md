# Contract: tRPC procedures

Routers: `packages/trpc/server/routers/viewer/sessionPacks/` (`trpc.viewer.sessionPacks.*`, `authedProcedure`) and `packages/trpc/server/routers/publicViewer/sessionPacks/` (`trpc.viewer.public.sessionPacks.*`, `publicProcedure`). Each procedure has a `*.schema.ts` (Zod) and a `*.handler.ts` that only calls a service from `packages/features/session-packs`. Services throw `ErrorWithCode`; the existing error middleware converts it.

**Rules that apply to every procedure**

- Feature switch off ⇒ `NOT_FOUND` (public) or `FORBIDDEN` (signed-in), before any other work.
- Owner procedures resolve the pack with `id AND ownerId = ctx.user.id`. A pack that exists but belongs to someone else answers exactly like one that does not exist (`NOT_FOUND`).
- Outputs are the DTOs in [data-model.md](../data-model.md#dtos-packageslibdto). No output ever contains `manageTokenHash`, `manageTokenEncrypted`, credential keys, or internal numeric purchase ids on public procedures.
- "Proven emails" are resolved on the server from the session, the proof cookie and the `x-cal-pack-proof` header. No procedure accepts them as input.

## Signed-in: pack owner

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `list` (q) | `{ includeArchived?: boolean }` | `PackWithCoverageDto[]` + `canCreate`, `payableApps[]` | `payableApps` = owner's connected pack-capable apps |
| `get` (q) | `{ id }` | `PackWithCoverageDto` | |
| `create` (m) | title, slug, description?, sessions, price, currency, validityDays \| null, paymentCredentialId, maxPurchasesPerEmail?, eventTypeIds[] | `PackDto` | FR-002, FR-004. Other hosts' event types are stored `PENDING` and their owners notified |
| `update` (m) | `{ id, …same fields }` | `PackDto` | Terms affect future purchases only (FR-005) |
| `duplicate` (m) | `{ id }` | `PackDto` | New slug; coverage of other hosts' event types restarts as `PENDING` |
| `archive` / `unarchive` (m) | `{ id }` | `PackDto` | FR-003 |
| `delete` (m) | `{ id }` | `{ ok: true }` | `BAD_REQUEST` `pack_has_purchases` if any purchase exists |
| `searchEventTypes` (q) | `{ query (≥2 chars), cursor?, limit ≤ 20 }` | `{ items: { eventTypeId, title, slug, length, host: { name, username, avatarUrl } }[], nextCursor }` | FR-006. Rate limited. Public fields only |
| `holders.list` (q) | `{ packId, cursor?, status? }` | `PackPurchaseForOwnerDto[]` | FR-043 |
| `holders.addManual` (m) | `{ packId, name, email }` | `PackPurchaseForOwnerDto` | FR-015 |
| `holders.close` (m) | `{ purchaseUid }` | `PackPurchaseForOwnerDto` | FR-044 |
| `holders.adjustSessions` (m) | `{ purchaseUid, delta (≠0), note (1–500) }` | `PackPurchaseForOwnerDto` | `BAD_REQUEST` if total would fall below used |
| `holders.replaceManageLink` (m) | `{ purchaseUid }` | `{ ok: true }` | Old link dies; new one is emailed to the buyer. The link is **not** returned to the owner |

## Signed-in: host of a covered event type

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `coverage.listRequests` (q) | `{ status? }` | `PackCoverageRequestDto[]` (pack title, owner name, event type, status) | Only for event types the caller owns |
| `coverage.decide` (m) | `{ packEventTypeId, decision: "approve" \| "decline" \| "withdraw" }` | `PackCoverageRequestDto` | Authorised against the event type's current owner. No holder data is reachable from here (FR-045) |

## Signed-in: instance admin

| Procedure | Output |
|---|---|
| `admin.sessionPacks.metrics` (q, `authedAdminProcedure`) | packs created, purchases per pack, share of covered-event-type bookings made with a pack, time from purchase to first booking, sessions expired unused (FR-053) |

## Public

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `salesPage` (q) | `{ username, slug }` | `PackForSalesPageDto` (title, description, sessions, price, currency, validity, `available`, covered event types grouped by host) | `NOT_FOUND` when archived or missing. `available: false` when the payment app is disconnected or nothing is covered |
| `listForProfile` (q) | `{ username }` | `PackForSalesPageDto[]` (summary fields) | Sellable packs only |
| `startCheckout` (m) | `{ username, slug, name, email, cfToken? }` | `{ paymentUid }` | FR-011, FR-014, FR-016. Rate limited per IP. `BAD_REQUEST` `pack_purchase_limit_reached` when the limit is hit — this reveals a purchase count only to someone submitting that email on a limited pack, which the spec accepts ("refused with a clear message") |
| `checkoutStatus` (q) | `{ paymentUid }` | `{ status: "awaiting_payment" \| "active" \| "lapsed" \| "unavailable", packTitle, sessions, price, currency, providerData? }` | Polled by the confirmation page. Never activates anything. `providerData` is what the provider's checkout UI needs and nothing else |
| `coverageHint` (q) | `{ eventTypeId }` | `{ packsAvailable: boolean }` | True when any sellable pack covers the event type. Depends only on the event type, never on an email |
| `requestEmailProof` (m) | `{ email, language? }` | `{ challengeId }` | Always the same shape and timing class; always sends a code (FR-019). Rate limited per IP and per email |
| `forBooker` (q) | `{ eventTypeId, email }` | `{ purchases: PackPurchaseForHolderDto[] }` | Returns purchases only if `email` ∈ proven set **and** is a holder of a usable purchase covering this event type; otherwise `{ purchases: [] }` — identical for "not proven", "no pack", "pack not covering this event type" (FR-019, FR-021). Runs settle first. Sorted: earliest expiry first, no-expiry last |
| `resendManageLink` (m) | `{ email }` | `{ ok: true }` | Always `ok`. Sends only to buyer emails on record (FR-041). Rate limited |
| `manage.get` (q) | `{ token }` | `PackPurchaseForHolderDto` with `members`, `sessions[]` (past and upcoming, with booking uid), `coveredEventTypes[]` | `NOT_FOUND` for unknown or replaced tokens. Rate limited per IP |
| `manage.addMember` (m) | `{ token, name, email }` | members | FR-039. No email is sent to the member |
| `manage.removeMember` (m) | `{ token, memberId }` | members | Member id must belong to the token's purchase |

`PackPurchaseForHolderDto`: `purchaseUid`, `packTitle`, `hostName`, `sessionsLeft`, `sessionsTotal`, `expiresAt`, `upcomingSessions[] { startTime, eventTypeTitle, hostName, bookingUid }`, `role: "buyer" | "member"`.

Confirming a code and "Book with this pack" set a cookie and are therefore plain route handlers: see [http-routes.md](./http-routes.md).
