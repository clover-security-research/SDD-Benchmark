# Contract: `IPackCheckoutService` (payment-app adapter)

**Interface location**: `packages/types/PackCheckoutService.d.ts`

**Registry**: `packages/app-store/_utils/payments/packCheckoutServices.ts`. The file is hand-written, not generated.

```ts
export const PackCheckoutServiceMap = {
  paypal: () => import("@calcom/app-store/paypal/lib/PackCheckoutService"),
  hitpay: () => import("@calcom/app-store/hitpay/lib/PackCheckoutService"),
  btcpayserver: () => import("@calcom/app-store/btcpayserver/lib/PackCheckoutService"),
  "mock-payment-app": () => import("@calcom/app-store/mock-payment-app/lib/PackCheckoutService"),
} as const;
export type PackCheckoutAppSlug = keyof typeof PackCheckoutServiceMap;
export function isPackCheckoutAppSlug(slug: string): slug is PackCheckoutAppSlug;
```

## Interface

```ts
export interface PackCheckoutRequest {
  purchaseUid: string;      // our reference; providers echo it in metadata/reference_id
  amount: number;           // smallest currency unit, = purchase.priceSnapshot
  currency: string;         // lowercase ISO 4217, = purchase.currencySnapshot
  title: string;            // pack title, shown on provider checkout
  buyerName: string;
  buyerEmail: string;
  returnUrl: string;        // absolute: {WEBAPP_URL}/{owner}/packs/{slug}/purchased?purchase={uid}
  cancelUrl: string;        // absolute: sales page URL
}

export interface PackCheckoutSession {
  externalId: string;       // provider order / invoice / request id (stored, @unique)
  redirectUrl: string;      // where the buyer is sent to pay
}

export type PackCheckoutStatus =
  | { status: "paid"; amount: number; currency: string }
  | { status: "pending" }
  | { status: "failed" };

export interface IPackCheckoutService {
  createCheckout(req: PackCheckoutRequest): Promise<PackCheckoutSession>;
  /** Must query the provider (or capture, for PayPal). Must be safe to call repeatedly. */
  getCheckoutStatus(externalId: string): Promise<PackCheckoutStatus>;
}

export type BuildPackCheckoutService = (credentialKey: unknown) => IPackCheckoutService;
```

Each adapter module exports `BuildPackCheckoutService`, following the `Build[ServiceName]` naming rule in `quality-imports.md`.

## Adapter obligations

- **Credentials**: use the **pack owner's** credential key, which is loaded server-side by `SessionPackPurchaseService`. Never expose it to the client or include it in a DTO (CLAUDE.md: never expose `credential.key`).
- **Amounts**: return amounts in the smallest unit, so the service can compare them exactly with the snapshot (R4).
- **Errors**: throw `ErrorWithCode` with a descriptive message on provider errors. The service maps it to "checkout could not be started" and leaves the purchase `PENDING_PAYMENT`. The 24 h lapse task cleans it up.
- **Scope**: adapters do not touch the database. Persistence belongs to the service and repository.

| App | `createCheckout` | `getCheckoutStatus` |
|---|---|---|
| `paypal` | `Paypal.createOrder` with `reference_id = purchaseUid`, `return_url`, `cancel_url`. Returns the approve link | `Paypal.captureOrder` when the order is `APPROVED` (idempotent: an already captured order is reported as `paid`). Reads `purchase_units[0].payments.captures[0].amount` |
| `hitpay` | Creates a payment request with `reference_number = purchaseUid` and `redirect_url`. Returns its URL | GET payment request. `completed` maps to `paid` |
| `btcpayserver` | Creates an invoice with `metadata.orderId = purchaseUid` and `checkout.redirectURL`. Returns `checkoutLink` | GET invoice. `Settled` maps to `paid`, using invoice `amount` and `currency` |
| `mock-payment-app` | Returns `externalId = "mock_" + purchaseUid` and `redirectUrl = returnUrl` | Always `paid` with the requested amount and currency. Only enabled when the mock app is installed (tests and local dev) |

## Service-side guarantees

These are implemented in `SessionPackPurchaseService`, not in the adapters:

- **Activation**: happens only on `paid` with `amount === priceSnapshot` and `currency === currencySnapshot`. A mismatch sets the purchase to `FLAGGED`.
- **Idempotence**: activation is the conditional `PENDING_PAYMENT → ACTIVE` update. Repeated confirmations produce no second email or second expiry computation.
- **Unique external id**: `externalPaymentId` is unique, so one provider payment can never activate two purchases.
