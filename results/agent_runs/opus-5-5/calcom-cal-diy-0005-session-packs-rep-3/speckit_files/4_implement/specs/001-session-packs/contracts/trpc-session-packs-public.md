# Contract: Public tRPC procedures `viewer.public.sessionPacks`

**Location**: `packages/trpc/server/routers/publicViewer/sessionPacks/` (handlers + schemas), mounted as `sessionPacks` in `packages/trpc/server/routers/publicViewer/_router.tsx`. It is served by the existing `pages/api/trpc/public/[trpc].ts` endpoint, so no new `ENDPOINTS` entry is needed.

**Common rules for every procedure**:
- `publicProcedure`.
- If the `session-packs` flag is off → `NOT_FOUND`.
- Every procedure is rate limited with `checkRateLimitAndThrowError`, keyed on a hash of the request IP, and additionally on the hashed email where an email is present. Over the limit → `TOO_MANY_REQUESTS`.
- Responses before email proof never depend on whether the email holds packs (FR-014).

## Sales page and checkout

| Procedure | Type | Input | Output | Errors |
|---|---|---|---|---|
| `salesPage` | query | `{ username: string, slug: string }` | `SessionPackForSalesPageDto & { purchasable: boolean }` | NOT_FOUND if the pack is missing, archived or the owner is unknown |
| `startCheckout` | mutation | `{ packUid: string, buyerName: 1..100, buyerEmail: email }` | `{ purchaseUid: string, redirectUrl: string }` | `pack_unavailable` (archived, payment app removed, no usable coverage), `purchase_limit_reached` ("You've already bought this pack" message key, FR-010 / US1-5), `checkout_failed` |
| `purchaseStatus` | query | `{ purchaseUid: string }` | `{ status: "PENDING_PAYMENT" \| "ACTIVE" \| "FAILED" }` | NOT_FOUND |

- `startCheckout` creates a `PENDING_PAYMENT` purchase with snapshots (data-model) and calls `IPackCheckoutService.createCheckout`. It returns the provider URL. The manage code is generated at this point but emailed only on activation.
- `purchaseStatus` reveals no buyer data. While the purchase is pending it re-runs provider verification (`SessionPackPurchaseService.confirmCheckout`) at most once per 10 s per purchase.

## Email proof and Booker panel

| Procedure | Type | Input | Output | Errors |
|---|---|---|---|---|
| `verifyEmail` | mutation | `{ email: email, code: string 6 digits }` | `{ token: string, expiresAt: string (ISO) }` | `invalid_code` (same response whether or not the email has packs) |
| `listForBooker` | query | `{ token: string, eventTypeId: number }` | `{ packs: PackPurchaseForBookerDto[], preselectedPurchaseUid: string \| null }` | UNAUTHORIZED when the token is invalid or expired |

- Sending the code reuses the existing `viewer.auth.sendVerifyEmailCode` unchanged.
- `verifyEmail` checks the code with `verifyCodeUnAuthenticated(email, code)`. It then issues the HMAC pack access token described in research R5 (60 min, purpose `session-pack`, lower-cased email).
- `listForBooker` returns active, unexpired purchases where the token email is the buyer or a member (FR-016). Packs covering `eventTypeId` come first; within those, earliest expiry first. `preselectedPurchaseUid` is the earliest-expiring pack that covers the event type and has a session left, or `null`. For each pack, `upcoming` lists future bookings with a `USED` redemption on that purchase. The members list and the manage link are never included (US5-6: members see balance and upcoming sessions only).

## Manage pack (bearer link `/packs/m/<code>`)

The `code` is always sent in the request body, never as a query parameter, so it stays out of tRPC GET URLs and access logs. All procedures are mutations, including reads, for that reason. A wrong code returns `NOT_FOUND`, with the per-IP rate limit applied.

| Procedure | Input | Output | Errors |
|---|---|---|---|
| `manage.get` | `{ code }` | `PackPurchaseWithRedemptionsDto & { coveredEventTypes: { title, slug, ownerUsername, ownerName }[] }` | NOT_FOUND |
| `manage.addMember` | `{ code, name: 1..100, email: email }` | `{ members: { name, email }[] }` | `member_limit_reached` (> 5, US5-3), `member_exists`, `member_is_buyer`, BAD_REQUEST when the purchase is closed |
| `manage.removeMember` | `{ code, email }` | `{ members: … }` | NOT_FOUND |
| `manage.replaceLink` | `{ code }` | `{ ok: true }`: the new link is **emailed to the buyer only** and never returned (US5-5) | NOT_FOUND |

Every mutation writes a `PackAuditEntry` with actor type `HOLDER` (FR-036). Members are not emailed (FR-029).
