# Contract: tRPC router `viewer.sessionPacks`

**Location**: `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx`. Each procedure has a `*.handler.ts` and a `*.schema.ts` file (`Z…InputSchema` and `T…InputSchema`).

**Registration**
- Add the router to `viewer/_router.tsx`.
- Add `apps/web/pages/api/trpc/sessionPacks/[trpc].ts`, which calls `createNextApiHandler(sessionPacksRouter)`.
- Add `"sessionPacks"` to the endpoint list in `packages/trpc/react/shared.ts`.

**Handlers** stay thin. They parse input, call a service from `packages/features/session-packs/di/*.container.ts`, and return DTOs ([data-model.md § DTOs](../data-model.md#dtos-packageslibdto-orm-agnostic-string-unions)). Services throw `ErrorWithCode`, which `errorConversionMiddleware` maps to tRPC codes.

**Feature flag**: every procedure first checks the `session-packs` flag. Host procedures return `FORBIDDEN` when it is off. Public procedures return `NOT_FOUND` when it is off, or `{ covered: false }` for `isEventTypeCovered`.

**Money and email rules**: amounts are integers in the smallest currency unit. Emails are normalised server-side (trim, lowercase) before any use.

## Host procedures (`authedProcedure`)

Ownership is enforced in the service. Every pack, purchase or coverage lookup is scoped by `ownerId = ctx.user.id`, except approval procedures, which are scoped to the approver. A non-owner always gets `NOT_FOUND`, never `FORBIDDEN`, so pack uids are not revealed (FR-031).

| Procedure | Type | Input | Output | Errors / rules |
|---|---|---|---|---|
| `access` | query | – | `{ canCreatePacks: boolean, supportedPaymentApps: { credentialId, appSlug, name }[], pendingApprovalCount: number }` | Drives navigation visibility and the "payment app required" state (acceptance 1.5) |
| `list` | query | `{ includeArchived?: boolean }` | `SessionPackDto[]` | |
| `get` | query | `{ uid }` | `SessionPackDto & { coverages: SessionPackCoverageDto[] }` | `NOT_FOUND` |
| `create` | mutation | `{ title, slug, description?, sessionCount: 1..100, price: int>0, currency, validityDays: 30..730 \| null, paymentCredentialId, maxPurchasesPerEmail?: int>=1 \| null, eventTypeIds: int[] (min 1), published?: boolean }` | `SessionPackDto` | `BAD_REQUEST` "payment_app_required_for_packs" if the credential is not the user's or the app has no pack adapter. `CONFLICT` on slug. Slug is not `embed` or `purchased`. Coverage rows are created per FR-005 |
| `update` | mutation | `{ uid, …same fields optional }` | `SessionPackDto` | Changes to sessions, price or validity apply to future purchases only |
| `setEventTypes` | mutation | `{ uid, eventTypeIds: int[] (min 1) }` | `SessionPackCoverageDto[]` | Adds create `APPROVED` or `PENDING` rows (and send approval emails). Removals delete rows. FR-006 |
| `searchEventTypes` | query | `{ query: string (2..100), cursor?: number, limit?: 1..25 }` | `{ groups: { host, eventTypes: { id, title, slug, length }[] }[], nextCursor }` | Event types with `hidden = false` only, across the instance. Matches host name, username or title with case-insensitive `contains`. Paginated, uses indexed columns, rate limited `core` per user (FR-004) |
| `duplicate` | mutation | `{ uid }` | `SessionPackDto` | Unpublished copy with a new slug. Foreign coverage is reset to `PENDING` (acceptance 6.5) |
| `archive` | mutation | `{ uid }` | `{ ok: true }` | Stops sales immediately (FR-003) |
| `unarchive` | mutation | `{ uid }` | `{ ok: true }` | |
| `delete` | mutation | `{ uid }` | `{ ok: true }` | `BAD_REQUEST` "pack_has_purchases_archive_instead" if any purchases exist |
| `holders` | query | `{ packUid, status?: ("ACTIVE"\|"CLOSED"\|"FLAGGED"\|"PENDING_PAYMENT"\|"LAPSED")[], search?: string, cursor?, limit?: 1..50 }` | `{ items: SessionPackPurchaseForHolderDto[], nextCursor }` | Owner only (FR-029) |
| `holderHistory` | query | `{ purchaseUid, cursor?, limit? }` | `{ items: SessionPackAuditEntryDto[], nextCursor }` | Owner only |
| `addHolder` | mutation | `{ packUid, buyerName, buyerEmail }` | `SessionPackPurchaseForHolderDto` | Created as `ACTIVE`, source `MANUAL`. Sends the Pack purchased email. Respects the per-email limit (FR-011, FR-012) |
| `closePurchase` | mutation | `{ purchaseUid, note?: string (≤500) }` | `{ ok: true }` | `ACTIVE` or `FLAGGED` becomes `CLOSED`. Audited (FR-030) |
| `activateFlaggedPurchase` | mutation | `{ purchaseUid, note: string (1..500) }` | `{ ok: true }` | Owner override after a mismatch review. Audited |
| `adjustSessions` | mutation | `{ purchaseUid, delta: int ≠ 0 (−1000..1000), note: string (1..500) }` | `{ sessionsTotal, sessionsUsed }` | `BAD_REQUEST` "pack_adjustment_below_used" if the new total would be below `sessionsUsed` (acceptance 6.3) |
| `approvals` | query | `{ status?: "PENDING" \| "APPROVED" \| "DECLINED" }` | `{ packUid, packTitle, owner: { name, username }, eventType: { id, title }, status, requestedAt }[]` | Coverage rows where the caller is an approver (R13) |
| `decideCoverage` | mutation | `{ packUid, eventTypeId, decision: "APPROVE" \| "DECLINE" \| "WITHDRAW" }` | `{ status }` | Caller must be the approver. `WITHDRAW` only from `APPROVED`. Audited (FR-005) |
| `activePurchaseCount` | query | – | `{ count: number }` | For the account-deletion warning (R20) |

## Public procedures (`publicProcedure`)

All public procedures are rate limited with `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "sessionPacks.<proc>:" + piiHasher.hash(getIP(req)) })` (FR-037).

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `public.isEventTypeCovered` | query | `{ eventTypeId }` | `{ covered: boolean }` | True if any sellable or active pack has `APPROVED` coverage of the event type. Says nothing about any email (R7) |
| `public.verifyEmail` | mutation | `{ email, code, eventTypeId? }` | `{ accessToken: string, expiresAt: string, packs: SessionPackForBookerDto[] }` | Verifies the code with `verifyCodeUnAuthenticated(email, code)`. On failure: `BAD_REQUEST` "invalid_verification_code", the same as today. Returns packs where the email is the buyer or a member, status `ACTIVE`, unexpired, `sessionsUsed < sessionsTotal`. Covering packs are sorted first, then by `expiresAt` ascending (nulls last) (FR-015, FR-016) |
| `public.listForBooker` | query | `{ accessToken?: string, email, eventTypeId }` | `{ packs: SessionPackForBookerDto[] }` | Requires a valid token whose email matches, or `ctx.session` with a matching verified email. Otherwise `UNAUTHORIZED` with no detail. Used after reload and for "Book with this pack" deep links |
| `public.startCheckout` | mutation | `{ ownerUsername, packSlug, buyerName (1..120), buyerEmail }` | `{ redirectUrl: string, purchaseUid: string }` | The pack must be sellable. Enforces the per-email limit (`BAD_REQUEST` "pack_purchase_limit_reached"). Creates a `PENDING_PAYMENT` purchase with snapshots and calls `IPackCheckoutService.createCheckout`. Additional rate limit keyed by the email hash (FR-008, FR-011) |
| `public.confirmPurchase` | mutation | `{ purchaseUid }` | `{ status: "ACTIVE" \| "PENDING_PAYMENT" \| "FLAGGED" \| "LAPSED" }` | Polled by the "purchased" page while pending. Asks the provider; never trusts query parameters (R4) |
| `public.manage.get` | query | `{ code }` | `SessionPackForManagePageDto` | `NOT_FOUND` on an unknown code. Rate limited per IP (FR-013) |
| `public.manage.addMember` | mutation | `{ code, name, email }` | `SessionPackForManagePageDto["members"]` | `BAD_REQUEST` "pack_member_limit_reached" (5) or "pack_member_already_on_pack". No email is sent (FR-028) |
| `public.manage.removeMember` | mutation | `{ code, email }` | same | |

## Error code mapping

New `ErrorCode` values go in `packages/lib/errorCodes.ts`. Message keys go in `packages/i18n/locales/en/common.json`.

| ErrorCode | HTTP / tRPC | Message key |
|---|---|---|
| `SessionPackNotUsable` | 400 / BAD_REQUEST | `session_pack_cannot_be_used` ("This pack can't be used for this booking.") |
| `SessionPackPaymentAppRequired` | 400 | `payment_app_required_for_packs` |
| `SessionPackPurchaseLimitReached` | 400 | `pack_purchase_limit_reached` |
| `SessionPackHasPurchases` | 400 | `pack_has_purchases_archive_instead` |
| `SessionPackAdjustmentBelowUsed` | 400 | `pack_adjustment_below_used` |
| `SessionPackMemberLimitReached` | 400 | `pack_member_limit_reached` |
| `SessionPackMemberDuplicate` | 409 | `pack_member_already_on_pack` |
| `SessionPackNotAvailable` | 404 | `pack_not_available` |
