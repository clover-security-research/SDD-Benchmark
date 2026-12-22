# Contract: Public tRPC router `viewer.public.sessionPacks`

**Location**: `packages/trpc/server/routers/publicViewer/sessionPacks/_router.ts`, mounted in `publicViewer/_router.tsx` as `sessionPacks`. These procedures are unauthenticated (`publicProcedure`). The Booker (including embeds), the sales page and the Manage pack page call them.

**Common rules**:

- **Feature flag.** If the `session-packs` flag is off, every procedure returns the "empty/unavailable" shape described in its row, or `NOT_FOUND`. The exception is `manage.get`, which stays available read-only (A-20, research R-15).
- **Rate limiting** (FR-042, research R-13). Every procedure is limited per IP (`sessionPacks:<op>:ip:<hash>`). Procedures that take an email are also limited per email (`sessionPacks:<op>:email:<hash>`). A rate-limit error has the same generic shape as other errors.
- **No disclosure** (FR-020, SC-005). Unless a valid **pack access token** for an email is presented, no response reveals whether that email holds a pack.
- **Pack access token** (research R-5). A JWS (HS256) carrying `sub` (the normalised email), `scope: "session-packs"`, `exp` (≤ 24 h) and optionally `pid` (a purchase uid, when minted from a Manage pack link). Clients send it as the `packAccessToken` input field. An invalid or expired token is treated exactly like "no token".

## Booker

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `eventTypeHasPacks` | query | `{ eventTypeId: number }` | `{ hasPacks: boolean }` | `true` if the event type has at least one `APPROVED` coverage on a published pack. This drives the generic prompt "Have a session pack? Verify your email to use it" (FR-020). It reveals nothing about any email. |
| `verifyEmail` | mutation | `{ email, code }` | `{ packAccessToken, expiresAt }` | Reuses `verifyCodeUnAuthenticated(email, code)`, so the existing TOTP, rate limit and blocklist apply. A bad code throws `BAD_REQUEST invalid_code`, the existing message. The code is sent beforehand with the existing `viewer.auth.sendVerifyEmailCode`. The same code is also used as `verificationCode` when the event type requires booker verification (US2-10). |
| `lookup` | query | `{ packAccessToken, eventTypeId: number }` | `{ email, purchases: YourSessionsPurchaseDto[] }` | Lists the token email's purchases as buyer or member that are `ACTIVE` and unexpired with `sessionsLeft > 0`. Purchases covering `eventTypeId` come first, each group sorted by `expiresAt` ascending with nulls last (FR-019, FR-021). If the token is missing or invalid, returns `{ purchases: [] }`, never an error that reveals state. |
| `bookingSummary` | query | `{ packAccessToken, bookingUid }` | `{ packTitle, sessionsLeft } \| null` | For the success screen "Paid with {title} · {n} left" (US2). Only returns data when the token email is the buyer or a member of the purchase that paid for that booking. |

```ts
type YourSessionsPurchaseDto = {
  purchaseUid: string;
  packTitle: string;
  hostName: string;            // pack owner's name
  sessionsTotal: number;
  sessionsUsed: number;
  sessionsLeft: number;
  expiresAt: string | null;    // ISO
  coversEventType: boolean;    // covers the current eventTypeId (APPROVED + not hidden)
  role: "BUYER" | "MEMBER";
  upcoming: {                  // FR-019: upcoming sessions booked with this purchase
    bookingUid: string;
    startTime: string;
    eventTypeTitle: string;
    hostName: string;
    bookingUrl: string;        // /booking/{uid}
  }[];
};
```

**Recurring cap** (FR-030): the Booker caps the occurrence count at `sessionsLeft` of the selected purchase. The server reservation is authoritative (see [booking-api.md](./booking-api.md)).

## Sales page and checkout

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `pack` | query | `{ username, slug }` | `PublicPackDto \| null` | Returns `null` when the pack is archived, the flag is off, or the owner doesn't exist. `PublicPackDto = { uid, title, description, sessionCount, price, currency, validityDays, owner: { name, username, avatarUrl }, available: boolean, coveredEventTypes: { host: { name, username, avatarUrl }, eventTypes: { id, title, slug, length, url }[] }[] }`. Only `APPROVED` coverages of non-hidden event types are included, grouped by host (FR-009, US4-6). `available = false` when the payment credential is missing or uninstalled (Edge). |
| `listForProfile` | query | `{ username }` | `PublicPackListItemDto[]` | Published packs for the profile **Packs** tab (US1). Empty when the flag is off. |
| `startCheckout` | mutation | `{ packUid, name, email }` | `{ redirectUrl }` | Creates an `AWAITING_PAYMENT` purchase. It copies `sessionsTotal`, `amount`, `currency`, `validityDays`, `paymentAppSlug` and `paymentCredentialId` from the pack, under the per-email advisory lock (data-model). It then calls `IPackCheckoutService.createCheckout` ([pack-checkout-service.md](./pack-checkout-service.md)) and stores `externalPaymentId`. Errors: `session_pack_purchase_limit_reached` (US1-6), `session_pack_unavailable` (archived, no app, or flag off), or the provider error mapped to `session_pack_checkout_failed`. |
| `checkoutStatus` | query | `{ purchaseUid }` | `{ status: "AWAITING_PAYMENT" \| "ACTIVE" \| "FAILED" }` | Polled by the result page after the provider redirect. It triggers `confirmPayment` (idempotent) when the status is still awaiting. It reveals no buyer data. |

## Manage pack (bearer link)

The `token` is the clear manage token from the buyer's email. The server looks the purchase up by `sha256(token)`. An unknown token returns `NOT_FOUND` with the generic `session_pack_link_invalid`.

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `manage.get` | query | `{ token }` | `ManagePackDto` | `{ purchaseUid, pack: { title, description, ownerName }, status, sessionsTotal, sessionsUsed, sessionsLeft, expiresAt, members: { name, email }[], sessions: { bookingUid, bookingUrl, startTime, eventTypeTitle, hostName, status: "UPCOMING" \| "PAST" \| "CANCELLED", redeemedByEmail }[], coveredEventTypes: (same grouping as PublicPackDto), canBook: boolean, packAccessToken }` (FR-015). `packAccessToken` is minted for the **buyer** email with `pid` and powers **Book with this pack** without another code (FR-016, US5-6). `canBook = flag on ∧ isUsable`. |
| `manage.addMember` | mutation | `{ token, name, email }` | `{ members }` | At most 5 members (`session_pack_member_limit`). The email must not be the buyer's or a duplicate (`session_pack_member_invalid`). No email is sent to the member (FR-017). Writes audit entry `MEMBER_ADDED`. Disabled when the flag is off. |
| `manage.removeMember` | mutation | `{ token, email }` | `{ members }` | Writes audit entry `MEMBER_REMOVED`. Existing bookings are unaffected (US5-3). |
| `manage.rotateLink` | mutation | `{ token }` | `{ ok: true }` | Replaces `manageTokenHash` and emails the new link **to the buyer only**. The old token stops working immediately (FR-014, US5-5). Writes audit entry `LINK_ROTATED`. |
| `manage.requestLink` | mutation | `{ email, purchaseUid? }` | `{ ok: true }` (always) | For a buyer who lost the link. If the email is the buyer of one or more active purchases, it rotates each matching purchase's link and emails the new links. It always returns `ok`, so it never discloses anything. Rate limited per email and per IP. |

Members never receive or see the manage token: `manage.*` requires the token itself, and the token is only ever emailed to the buyer (FR-018, A-6).
