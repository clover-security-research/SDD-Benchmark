# Contract: Authenticated tRPC router `viewer.sessionPacks`

**Location**: `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx`, with one `<name>.handler.ts` / `<name>.schema.ts` pair per procedure, following `viewer/ooo`.

**Registration**:
- `packages/trpc/server/routers/viewer/_router.tsx`: `sessionPacks: sessionPacksRouter`
- `apps/web/pages/api/trpc/sessionPacks/[trpc].ts`
- `"sessionPacks"` in `ENDPOINTS` (`packages/trpc/react/shared.ts`)

**Common rules for every procedure**:
- `authedProcedure`.
- If the `session-packs` feature flag is off globally → `TRPCError NOT_FOUND`.
- Handlers only map input to a service call and map `ErrorWithCode` (via `errorConversionMiddleware`). Business rules live in `packages/features/session-packs/services/*`.
- Ownership is checked in the service: `pack.ownerId === ctx.user.id`, otherwise `Forbidden`. Coverage decisions check `eventType.userId === ctx.user.id`. A non-owner gets `FORBIDDEN` / `NOT_FOUND` and never sees holder data (FR-031, FR-032, US7-4).
- All outputs are DTOs from `packages/lib/dto/` (see [data-model.md](../data-model.md#dtos-packageslibdto)).

## Pack definitions

| Procedure | Type | Input (Zod) | Output | Errors |
|---|---|---|---|---|
| `list` | query | `{ includeArchived?: boolean }` | `SessionPackDto[]` | |
| `get` | query | `{ id: number }` | `SessionPackWithCoverageDto` | NOT_FOUND / FORBIDDEN |
| `paymentApps` | query | `{}` | `{ slug, name, credentialId, currencies: string[] }[]`: installed payment apps that have a pack checkout adapter (research R3) | |
| `create` | mutation | `ZSessionPackInput` (below) | `SessionPackDto` | `slug_taken`, `payment_app_not_installed`, `currency_not_supported`, BAD_REQUEST on validation |
| `update` | mutation | `{ id } & ZSessionPackInput.partial()` | `SessionPackDto` | as create |
| `duplicate` | mutation | `{ id }` | `SessionPackDto` | |
| `archive` | mutation | `{ id, archived: boolean }` | `SessionPackDto` | |
| `delete` | mutation | `{ id }` | `{ ok: true }` | `session_pack_has_purchases` (CONFLICT): the UI then offers archive (US1-6) |
| `searchEventTypes` | query | `{ query: string (1–100) }` | `{ eventTypeId, title, slug, length, ownerName, ownerUsername, ownerAvatarUrl, isOwn }[]` (≤ 20) | |

`ZSessionPackInput`:

```text
title: string 1..100 (trimmed)
slug: string /^[a-z0-9-]{1,64}$/
description?: string ≤ 2000
sessions: int 1..100
price: int > 0                  // smallest currency unit
currency: string length 3 (upper-cased)
validityDays: int 30..730 | null
paymentAppSlug: string
maxPurchasesPerEmail?: int ≥ 1 | null
eventTypeIds: int[] min 1, max 50, unique
```

When `eventTypeIds` contains another host's event type, the service creates the `PackCoverage` row as `PENDING` (FR-004). Removing an id deletes the row; existing bookings are unaffected (FR-005).

`searchEventTypes` only returns personal event types with `hidden = false` (FR-003). It matches title, owner name or username case-insensitively and selects public fields only.

## Coverage approvals (for hosts whose event types are included elsewhere)

| Procedure | Type | Input | Output | Errors |
|---|---|---|---|---|
| `coverageRequests` | query | `{ status?: "PENDING" \| "APPROVED" \| "DECLINED" \| "REVOKED" }` | `PackCoverageRequestDto[]` (pack title, pack owner name, event type, status). **No holder data.** | |
| `decideCoverage` | mutation | `{ coverageId: number, decision: "APPROVE" \| "DECLINE" \| "REVOKE" }` | `PackCoverageRequestDto` | FORBIDDEN unless the caller owns the event type; BAD_REQUEST on an invalid transition (see data-model state machine) |

## Holders (owner only)

| Procedure | Type | Input | Output | Errors |
|---|---|---|---|---|
| `holders.list` | query | `{ packId?: number, status?: "ACTIVE" \| "CLOSED" \| "PENDING_PAYMENT", search?: string, cursor?: number, limit?: 1..100 }` | `{ items: PackPurchaseWithRedemptionsDto[], nextCursor?: number }` | |
| `holders.get` | query | `{ purchaseUid: string, refreshPaymentStatus?: boolean }` | `PackPurchaseWithRedemptionsDto & { audit: PackAuditEntryDto[] }` | NOT_FOUND / FORBIDDEN |
| `holders.addManual` | mutation | `{ packId, buyerName: 1..100, buyerEmail: email }` | `PackPurchaseDto` (ACTIVE; sends "Pack purchased", FR-011) | `purchase_limit_reached` |
| `holders.adjust` | mutation | `{ purchaseUid, delta: int ≠ 0, note: string 1..500 }` | `PackPurchaseDto` | `adjustment_out_of_range` (balance would be < 0 or > total) |
| `holders.close` | mutation | `{ purchaseUid, note?: string ≤ 500 }` | `PackPurchaseDto` | BAD_REQUEST when already closed |

With `refreshPaymentStatus = true`, the service calls `IPackCheckoutService.retrieveCheckout` and sets `refundFlaggedAt` when the provider reports a refund (research R4). This call is rate limited per user.
