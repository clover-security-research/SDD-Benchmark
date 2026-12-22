# Contract: Pages, HTTP routes and the pack checkout adapter

## 1. Pages (Next.js App Router)

| URL | File | Access | Notes |
|---|---|---|---|
| `/packs` | `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` → `apps/web/modules/session-packs/views/packs-listing-view.tsx` | Authed. `page.tsx` checks the session (redirects to `/auth/login`) and the flag (`notFound()` when off) | Tabs: **Packs**, **Holders**, **Included in other packs** |
| `/packs/new`, `/packs/[id]` | `apps/web/app/(use-page-wrapper)/packs/[id]/page.tsx` (`new` handled as id) → `views/pack-edit-view.tsx` | Authed and the pack owner (checked in `page.tsx` via the service; non-owners get `notFound()`) | Form fields per `ZSessionPackInput`, plus the **Valid for** picker with pending-approval badges |
| `/<username>/packs/<slug>` | `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` → `views/pack-sales-view.tsx` | Public | Title, description, price, sessions, validity, covered event types grouped by host with avatar (FR-006). Name and email form, then `startCheckout`. Shows "This pack is currently unavailable" when not purchasable |
| `/<username>/packs/<slug>?purchase=<uid>` | same | Public | Success / pending state. Polls `purchaseStatus` |
| `/packs/m/<code>` | `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` → `views/pack-manage-view.tsx` | Bearer code (rate limited) | Balance, expiry, members (add/remove ≤ 5), past and upcoming sessions with booking links, **Book with this pack** (links to `/<owner>/<eventSlug>?pack=<purchaseUid>`), **Get a new link**. The page sets `Referrer-Policy: no-referrer` and `robots: noindex` |
| `/<username>` | existing `users-public-view.tsx` | Public | Adds a **Packs** tab when the user has ≥ 1 non-archived, purchasable pack (FR-006) |

All UI strings are added to `packages/i18n/locales/en/common.json`.

The `?pack=<purchaseUid>` query on the booking page only pre-selects that pack **after** email verification, and only if `listForBooker` returns it for the verified email (US5-7). On its own it reveals nothing.

## 2. Booker additions (`apps/web/modules/bookings/components/BookEventForm/*`, `packages/features/bookings/Booker/store.ts`)

- Store slice: `sessionPack: { token: string | null; tokenEmail: string | null; selectedPurchaseUid: string | null; packs: PackPurchaseForBookerDto[] }`. It lives in memory only and is cleared when the email field changes.
- Flow:
  1. When the flag is on and the event type has ≥ 1 usable pack coverage (a boolean `acceptsSessionPacks` added to the public event payload, which reveals no holder data), the form shows a **"Have a pack? Verify your email to use it"** affordance under the email field.
  2. Clicking it sends the code (existing `sendVerifyEmailCode`) and opens the existing `VerifyCodeDialog`. On submit, the form calls `sessionPacks.verifyEmail` instead of `verifyCodeUnAuthenticated`.
  3. With the token, it calls `listForBooker` and renders the **Your sessions** panel. The pre-selected pack is ticked ("Use a session from this pack"), and the panel shows the upcoming sessions.
  4. With a pack selected, the price/payment UI is hidden and the submit label is **Book with pack** (`book_with_pack`). The recurring occurrence input is capped at `sessionsLeft` (FR-022).
  5. The submit sends `sessionPackPurchaseUid` and `sessionPackToken`.
- If the event type itself requires booker email verification, one successful pack verification also satisfies it for the same email: `verificationCode` stays supported, and the pack token is accepted as equivalent proof. Either way the user verifies at most once per flow (FR-013).
- Works unchanged inside `/[user]/[type]/embed` (FR-039).

## 3. HTTP routes

| Method | Path | File | Contract |
|---|---|---|---|
| GET | `/api/session-packs/checkout/return?purchase=<uid>` | `apps/web/app/api/session-packs/checkout/return/route.ts` | Calls `SessionPackPurchaseService.confirmCheckout(uid)`, which verifies with the provider (paid, amount, currency) and activates idempotently. Then redirects (302) to `/<owner>/packs/<slug>?purchase=<uid>`. Never trusts query parameters other than `purchase`. Rate limited per IP |
| GET | `/api/session-packs/checkout/cancel?purchase=<uid>` | `apps/web/app/api/session-packs/checkout/cancel/route.ts` | Redirects back to the sales page with `?cancelled=1`. The purchase stays `PENDING_PAYMENT` and is invisible to lookups (US1-3) |
| POST | `/api/integrations/paypal/webhook` (existing) | `packages/app-store/paypal/api/webhook.ts` | New branch: if `resource.purchase_units[0].custom_id` starts with `pack:`, verify the webhook signature with the pack's credential (as today), then call the activation function (`CHECKOUT.ORDER.APPROVED`, which captures) or the refund-flag function (`PAYMENT.CAPTURE.REFUNDED` / `REVERSED`). The function is injected to respect the app-store→features boundary, the same way as the session returner (see booking-integration §3) |
| GET | `/api/cron/sessionPackReminders` | `apps/web/app/api/cron/sessionPackReminders/route.ts` | `CRON_API_KEY` guard copied from `bookingReminder`. Sends the expiring email for `ACTIVE` purchases with `expiresAt` within 7 days, `sessionsUsed < sessionsTotal` and `expiringEmailSentAt IS NULL` (claim first). Batches of 100. Scheduled daily by `.github/workflows/cron-sessionPackReminders.yml` |

## 4. `IPackCheckoutService` (payment adapter interface)

Interface file: `packages/types/PackCheckoutService.d.ts`, next to `PaymentService.d.ts`, so both app-store and features can depend on it.

```ts
export type PackCheckoutStatus = "paid" | "pending" | "failed";

export interface PackCheckoutCreateInput {
  amount: number;          // smallest currency unit
  currency: string;        // ISO 4217
  purchaseUid: string;     // carried as provider metadata / custom_id "pack:<uid>"
  title: string;
  buyerEmail: string;
  successUrl: string;      // /api/session-packs/checkout/return?purchase=<uid>
  cancelUrl: string;
}

export interface PackCheckoutResult {
  status: PackCheckoutStatus;
  amount: number | null;   // as confirmed by the provider
  currency: string | null; // lower/upper-case normalised by caller
  refunded: boolean;
}

export interface IPackCheckoutService {
  createCheckout(input: PackCheckoutCreateInput): Promise<{ externalId: string; redirectUrl: string }>;
  retrieveCheckout(externalId: string): Promise<PackCheckoutResult>; // PayPal: captures if APPROVED
}
```

- Factories: `BuildPackCheckoutService(credentialKey)` in
  - `packages/app-store/stripepayment/lib/PackCheckoutService.ts`: a Checkout Session on the connected account. `retrieveCheckout` reads `payment_status`, `amount_total`, `currency` and the charge's `refunded` flag.
  - `packages/app-store/paypal/lib/PackCheckoutService.ts`: an order with `custom_id`. `retrieveCheckout` captures an approved order (idempotent through `PayPal-Request-Id = purchaseUid`) and reads the captured amount.
  - `packages/app-store/mock-payment-app/lib/PackCheckoutService.ts`: deterministic, for tests and local development. It can be told to return a mismatching amount, to cover US1-4.
- Map: `packages/app-store/_utils/payments/packCheckoutServices.ts`, `Record<appDirName, () => Promise<{ BuildPackCheckoutService }>>`. This is a hand-maintained file, not generated.
- Activation rule, in `SessionPackPurchaseService.confirmCheckout`:
  - `status === "paid" && amount === purchase.amount && upper(currency) === upper(purchase.currency)` → conditional `PENDING_PAYMENT → ACTIVE`, then send the email (FR-008).
  - A paid status with an amount or currency mismatch → stays pending, plus a `PAYMENT_MISMATCH` audit entry with expected and received values, visible to the host in Holders (US1-4).
