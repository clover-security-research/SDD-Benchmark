# Contract: tRPC procedures for Session Packs

**Scope**: Procedures under `packages/trpc/server/routers/viewer/sessionPacks/`, mounted in `viewer/_router.tsx`. These are internal to the web app (FR-046: not in API v2 or Platform atoms in v1). All inputs are Zod-validated. All outputs are DTOs; no Prisma types, no `credential.key`, no booking or manage links except where stated.

**Errors**: Procedures in `packages/trpc` throw `TRPCError`. Service and repository code throws `ErrorWithCode`, which `errorConversionMiddleware` converts (`quality-error-handling`). The pack refusal message is always the constant `PACK_UNAVAILABLE_MESSAGE = "This pack can't be used for this booking."` (FR-021).

**Feature gate**: Every procedure first checks the `session-packs` flag (`checkIfFeatureIsEnabledGlobally`). When off, procedures respond `NOT_FOUND`.

## Host procedures (authenticated; owner or team admin, FR-040)

| Procedure | Kind | Input (summary) | Output | Errors |
|-----------|------|-----------------|--------|--------|
| `sessionPacks.list` | query | `{ includeArchived?: boolean }` | `SessionPackDto[]` with counts | |
| `sessionPacks.get` | query | `{ uuid }` | `SessionPackDetailDto` incl. covered event types | `NOT_FOUND` |
| `sessionPacks.create` | mutation | `{ title, slug, description?, sessions, priceAmount, currency, validityDays \| null, paymentAppSlug, coveredEventTypeIds[], purchaseLimitPerEmail? }` | `SessionPackDto` | `BAD_REQUEST` naming the invalid field (spec US1 AS4) |
| `sessionPacks.update` | mutation | `{ uuid, ...partial }` | `SessionPackDto` | `BAD_REQUEST`. Changing price, sessions or validity does not change existing purchases (FR-006) |
| `sessionPacks.setCoveredEventTypes` | mutation | `{ uuid, eventTypeIds[] }` | `SessionPackDetailDto` | `BAD_REQUEST` if an event type is hidden or not public (FR-004). Applies to existing purchases immediately (FR-005) |
| `sessionPacks.duplicate` | mutation | `{ uuid }` | `SessionPackDto` (new slug) | |
| `sessionPacks.archive` | mutation | `{ uuid }` | `SessionPackDto` | Idempotent |
| `sessionPacks.delete` | mutation | `{ uuid }` | `{ deleted: true }` | `PRECONDITION_FAILED` when purchases exist; response suggests archive (FR-002) |
| `sessionPacks.searchEventTypes` | query | `{ query: string (min 2) }` | `CoverableEventTypeDto[]` (title, slug, practitioner name, username, avatar URL) | Excludes hidden event types (FR-004). Results limited to 20 |
| `sessionPacks.holders.list` | query | `{ packUuid, cursor? }` | `PurchaseSummaryDto[]` (buyer, members, sessionsUsed, sessionsLeft, expiresAt, status) | FR-037 |
| `sessionPacks.holders.get` | query | `{ purchaseUuid }` | `PurchaseDetailDto` incl. every redemption with booking uid, start time, status | FR-037 |
| `sessionPacks.holders.recordManual` | mutation | `{ packUuid, buyerName, buyerEmail, note? }` | `PurchaseSummaryDto` (ACTIVE immediately) | FR-012 |
| `sessionPacks.holders.adjust` | mutation | `{ purchaseUuid, delta: -1 \| 1, note }` | `PurchaseSummaryDto` | `note` required (FR-038). Refused below `sessionsUsed` or above `sessionsTotal` at sale (FR-038). Writes `ADJUSTED` audit entry (FR-039) |
| `sessionPacks.holders.close` | mutation | `{ purchaseUuid }` | `PurchaseSummaryDto` | FR-038; writes `CLOSED` audit entry |

## Public procedures (no auth; rate-limited)

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `sessionPacks.public.getSalesPage` | query | `{ username, slug }` | `SalesPageDto` (title, description, sessions, price, currency, validity, coveredEventTypes grouped by practitioner with name and avatar, availability status) | Archived packs return `status: "ARCHIVED"` and no purchase button (spec Assumption). Respects the owner's public profile visibility |
| `sessionPacks.public.startCheckout` | mutation | `{ username, slug, buyerName, buyerEmail }` | `{ checkoutUrl: string }` | Creates a `PENDING` purchase and the payment-app checkout (research R-2). No purchase becomes active here (FR-009). Refused for archived packs and when the purchase limit per email is reached |
| `sessionPacks.public.getCheckoutStatus` | query | `{ purchaseUuid }` | `{ status: "PENDING" \| "ACTIVE" \| "FAILED" }` | Used for the return page. Exposes status only |

Payment confirmation is not a tRPC procedure. It is handled by the payment app's existing callback path, which calls `SessionPackPurchaseService.activateFromPayment({ externalPaymentId })`. That method is idempotent: the conditional update `WHERE status = 'PENDING'` means a repeat or late confirmation returns the existing purchase without creating sessions (FR-011, spec edge case).

## Panel procedure (no auth; rate-limited; email-keyed)

| Procedure | Kind | Input | Output |
|-----------|------|-------|--------|
| `sessionPacks.panel.forBooking` | query | `{ eventTypeId, email }` | `{ purchases: PanelPurchaseDto[] }` (max 20) |

`PanelPurchaseDto` (no links, FR-018):

```ts
type PanelPurchaseDto = {
  purchaseUuid: string;          // needed to submit the pack choice in the booking form
  packTitle: string;
  sessionsLeft: number;
  sessionsTotal: number;
  expiresAt: string | null;      // ISO
  role: "BUYER" | "MEMBER";      // controls whether the member sees balance only (FR-034)
  covers: true;                  // only covering purchases are returned for this eventTypeId
  upcomingBookings: Array<{      // FR-017: date, time, event type title, host name only
    startTime: string;           // ISO
    eventTypeTitle: string;
    hostName: string;
  }>;
  preselected: boolean;          // true for the soonest-expiring covering purchase (FR-016)
};
```

Behaviour:
- `email` is normalised (trim, lowercase) before lookup (FR-036).
- The response shape is identical for matches and non-matches (empty array). Non-matching emails reveal nothing about other purchases (FR-018, SC-005).
- Members receive the same panel but no member-management fields (FR-034).
- `upcomingBookings` is limited to the 5 nearest future bookings made with that purchase.

## Manage procedures (bearer: manage code, FR-013)

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `sessionPacks.manage.get` | query | `{ manageCode }` | `ManagePageDto` (pack, sessionsLeft, expiresAt, members, past and upcoming redemptions with booking links) | Booking links are allowed here because the caller holds the manage code (spec Assumption: manage link is a bearer secret). Looked up by hash |
| `sessionPacks.manage.addMember` | mutation | `{ manageCode, name, email }` | `ManagePageDto` | Refused: buyer email, duplicate, over five (FR-033, FR-036). Only the manage code holder, not members, can call this (FR-034) |
| `sessionPacks.manage.removeMember` | mutation | `{ manageCode, memberUuid }` | `ManagePageDto` | Removed member immediately loses panel access (US5 AS3) |
| `sessionPacks.manage.startBookingWithPack` | query | `{ manageCode }` | `{ bookingUrl, eventTypes: CoverableEventTypeDto[] }` | FR-014: pre-selects the purchase when the booking starts from here |

Manage code is never logged. It is accepted only in the request body (not in query strings) on mutations, and the manage page URL carries it in the path segment with `Referrer-Policy: no-referrer` on that route.

## Booking-pipeline procedures

No new public booking procedure. The existing booking creation mutation accepts an optional `sessionPackPurchaseUuid` (see [booking-form-and-public-routes.md](./booking-form-and-public-routes.md)). Its handling is internal to `packages/features/bookings`.
