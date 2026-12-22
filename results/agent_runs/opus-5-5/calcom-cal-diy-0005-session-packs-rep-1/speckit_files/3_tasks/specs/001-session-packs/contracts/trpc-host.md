# Contract: Host tRPC router `viewer.sessionPacks`

**Location**: `packages/trpc/server/routers/viewer/sessionPacks/_router.ts`. Each procedure has its own `<name>.handler.ts` and `<name>.schema.ts`, and the router is registered in `packages/trpc/server/routers/viewer/_router.tsx` as `sessionPacks`.

**Common rules for every procedure**:

- **Procedure type.** All procedures are `authedProcedure`.
- **Feature-flag gating.** Every procedure first checks `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`. If the flag is off, it throws `TRPCError NOT_FOUND`. One exception: `holders.*` read procedures still work when the flag is off, so hosts can honour existing purchases (A-20).
- **Payment-app check.** Every procedure except the `coverageRequests.*` group requires the viewer to have at least one installed payment app (A-17). Otherwise it throws `FORBIDDEN` with `session_packs_requires_payment_app`.
- **Ownership.** Ownership is enforced in the **service** using `ctx.user.id`. Repository queries always filter on `ownerId`. Accessing a pack or purchase the viewer doesn't own returns `NOT_FOUND` rather than `FORBIDDEN`, so the response doesn't reveal that the pack or purchase exists (US6-4).
- **Errors.** Services throw `ErrorWithCode`. `errorConversionMiddleware` maps it to a `TRPCError`.
- **Response shapes.** Outputs are DTOs from `packages/lib/dto/session-packs/` (no Prisma types). `manageTokenHash` is never returned.

## Packs

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `list` | query | `{ includeArchived?: boolean }` | `SessionPackListItemDto[]`: `{ uid, title, slug, sessionCount, price, currency, validityDays, archived, purchaseCount, coverage: { approved, pending, declined }, publicUrl, paymentApp: { slug, name, available } }` | |
| `get` | query | `{ uid }` | `SessionPackDto` (all editable fields, plus `coverage: CoverageDto[]` where `CoverageDto = { eventTypeId, title, ownerName, ownerUsername, ownerAvatarUrl, status, isOwn }`, plus `canDelete`) | `canDelete = purchaseCount === 0` (FR-001) |
| `paymentApps` | query | `{}` | `{ credentialId, appSlug, appName, supportsPacks, minimumAmount: Record<currency, number> }[]` | Lists the viewer's installed payment apps. Apps where `supportsPacks = false` are shown as disabled options (research R-6). |
| `create` | mutation | `packInputSchema` (data-model.md) | `{ uid }` | Validates that slug is unique per owner, that the credential belongs to the viewer and supports packs, and that `price ≥ minimumAmount`. Each event type must be a non-hidden personal event type. The viewer's own event types become `APPROVED`; others become `PENDING`, and the owner gets a request email (FR-006). |
| `update` | mutation | `{ uid } & packInputSchema` | `{ uid }` | Coverage changes are diffed: added rows are created as above, removed rows are deleted. Session count and price changes don't touch existing purchases (FR-004). |
| `duplicate` | mutation | `{ uid }` | `{ uid }` | The new slug is `<slug>-copy[-n]`. |
| `archive` | mutation | `{ uid, archived: boolean }` | `{ uid, archived }` | Takes effect publicly at once (FR-003). |
| `delete` | mutation | `{ uid }` | `{ ok: true }` | Throws `BAD_REQUEST session_pack_has_purchases` if any purchase exists (FR-001). |
| `searchEventTypes` | query | `{ query: string (2–100), cursor?: number, limit?: 1–20 }` | `{ items: { eventTypeId, title, slug, length, ownerName, ownerUsername, ownerAvatarUrl, isOwn }[], nextCursor? }` | Searches event types instance-wide where `hidden = false`, `teamId IS NULL`, `userId IS NOT NULL`, and the title, owner name or username contains the query (case-insensitive). Uses `select` only and never returns metadata or price data. Rate limited per user (FR-005). |

## Coverage requests (event type owners)

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `coverageRequests.list` | query | `{ status?: "PENDING" \| "APPROVED" \| "DECLINED" }` | `{ coverageId, pack: { title, ownerName, ownerUsername, price, currency, sessionCount }, eventType: { id, title } , status, requestedAt }[]` | Only lists coverages whose `eventType.userId = ctx.user.id` |
| `coverageRequests.count` | query | `{}` | `{ pending: number }` | Drives the **Requests** badge |
| `coverageRequests.decide` | mutation | `{ coverageId, decision: "APPROVE" \| "DECLINE" }` | `{ status }` | Allowed transitions: `PENDING` → `APPROVED` or `DECLINED`, `APPROVED` → `DECLINED` (sets `withdrawnAt`, FR-007), and `DECLINED` → `APPROVED` (re-approve). Takes effect for new bookings immediately (FR-008). |

## Holders

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `holders.list` | query | `{ packUid?: string, status?: SessionPackPurchaseStatus[], search?: string, cursor?: number, limit?: 1–50 }` | `{ items: HolderRowDto[], nextCursor? }`. `HolderRowDto = { purchaseUid, packTitle, buyerName, buyerEmail, memberCount, sessionsTotal, sessionsUsed, sessionsLeft, expiresAt, status, source, createdAt }` | Owner-only (FR-033). Defaults to excluding `DISCARDED`. |
| `holders.get` | query | `{ purchaseUid }` | `HolderDetailDto = HolderRowDto & { members: { name, email }[], redemptions: { id, status, bookingUid, bookingTitle, startTime, eventTypeTitle, hostName, redeemedByEmail, carriedOver, usedAt, returnedAt }[], audit: { action, actorType, actorLabel, sessionsUsedBefore, sessionsUsedAfter, sessionsTotalBefore, sessionsTotalAfter, note, createdAt }[] }` | Owner-only. Never includes the manage link (A-6). |
| `holders.add` | mutation | `{ packUid, name, email }` | `{ purchaseUid }` | **Add holder** (FR-013). The purchase is created `ACTIVE`/`MANUAL` immediately. The per-email limit applies. Writes audit entry `MANUAL_ADD`, then sends "Pack purchased" with the manage link to the buyer (best-effort, FR-027). |
| `holders.adjustSessions` | mutation | `adjustSessionsInputSchema` | `{ sessionsTotal, sessionsUsed }` | Conditional update: `sessionsUsed ≤ sessionsTotal + delta ≤ 1000`. Otherwise throws `BAD_REQUEST session_pack_adjust_out_of_range` (FR-034, US6-2). Writes audit entry `ADJUSTED` with the note. Clears `lowBalanceNotifiedAt` when the balance rises above 1. |
| `holders.close` | mutation | `{ purchaseUid }` | `{ status: "CLOSED" }` | `ACTIVE` → `CLOSED`. Writes audit entry `CLOSED`. Upcoming bookings are not cancelled (A-15). |

## Error codes (i18n keys)

| Key | When |
|-----|------|
| `session_packs_requires_payment_app` | No installed payment app |
| `session_pack_slug_taken` | Duplicate slug for this owner |
| `session_pack_slug_reserved` | Slug `embed` |
| `session_pack_price_below_minimum` | `price < minimumAmount` |
| `session_pack_payment_app_not_supported` | The selected credential's app has no pack checkout |
| `session_pack_event_type_not_eligible` | The event type is hidden, a team event type, or doesn't exist |
| `session_pack_has_purchases` | Delete attempted with purchases |
| `session_pack_adjust_out_of_range` | The adjusted total is below the sessions in use or above 1,000 |
| `session_pack_purchase_limit_reached` | Per-email limit (also used by public checkout) |
