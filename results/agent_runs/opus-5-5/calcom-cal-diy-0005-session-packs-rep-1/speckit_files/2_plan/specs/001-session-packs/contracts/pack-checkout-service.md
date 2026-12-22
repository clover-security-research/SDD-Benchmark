# Contract: Payment app capability `IPackCheckoutService`

**Purpose**: Lets a host sell a pack through one of their installed payment apps, with the money going to the host's own payment account (FR-010, A-19). The booking payment interface (`IAbstractPaymentService`) is bound to bookings, so packs use this separate, optional capability instead (research R-6).

**Files**:

- `packages/types/PackCheckoutService.d.ts`: the interface.
- `packages/app-store/<app>/lib/PackCheckoutService.ts`: one implementation per app, exporting `BuildPackCheckoutService(credential: { key: unknown; id: number })`.
- `packages/app-store/_utils/payments/packCheckoutServices.ts`: a hand-written registry `PackCheckoutServiceMap: Record<string /* app dirName */, () => Promise<{ BuildPackCheckoutService }>>`. It is not generated and doesn't touch `*.generated.ts`.
- `packages/app-store/_utils/payments/getPackCheckoutService.ts`: resolves the service for a credential. It reads the credential with `select` only (`id`, `key`, `app.dirName`). The key never leaves the server and is never returned by any API.

## Interface

```ts
export interface PackCheckoutRequest {
  amount: number;          // smallest currency unit, equals purchase.amount
  currency: string;        // equals purchase.currency (lower-case ISO-4217)
  purchaseUid: string;     // used as provider reference: `calpack_${purchaseUid}`
  buyerEmail: string;
  buyerName: string;
  packTitle: string;
  successUrl: string;      // `${WEBAPP_URL}/api/session-packs/checkout/return?purchase=${purchaseUid}`
  cancelUrl: string;       // `${WEBAPP_URL}/{username}/packs/{slug}?checkout=cancelled`
}

export interface PackCheckoutSession {
  externalId: string;      // provider checkout/order id, stored as purchase.externalPaymentId
  redirectUrl: string;     // where the buyer pays
}

export type PackCheckoutStatus =
  | { state: "paid"; amount: number; currency: string }
  | { state: "pending" }
  | { state: "failed"; reason?: string };

export interface IPackCheckoutService {
  createCheckout(req: PackCheckoutRequest): Promise<PackCheckoutSession>;
  /** Server-to-provider pull. Never trusts client- or webhook-supplied amounts. */
  getCheckoutStatus(externalId: string): Promise<PackCheckoutStatus>;
  /** Minimum chargeable amount in smallest unit for the currency (FR-002). */
  minimumAmount(currency: string): number;
}
```

## Confirmation rules (implemented once in `SessionPackPurchaseService.confirmPayment`)

1. Load the purchase by `uid`. If its status is not `AWAITING_PAYMENT`, return the current status (idempotent).
2. Call `getCheckoutStatus(purchase.externalPaymentId)` with the purchase's own `paymentCredentialId`.
3. Activate only when **all** of these hold:
   - `state === "paid"`
   - `amount === purchase.amount`
   - `currency.toLowerCase() === purchase.currency`

   Activation is a conditional `UPDATE … WHERE status = 'AWAITING_PAYMENT'` that sets `ACTIVE`, `activatedAt = now()` and `expiresAt = now() + validityDays`. Only the caller that updated the row writes the `ACTIVATED` audit entry and sends "Pack purchased" (FR-011, US1-3, US1-5).
4. If the provider reports `paid` but the amount or currency differs, do not activate. Write a `PAYMENT_MISMATCH` audit entry with the provider amount and currency in `metadata`, and log at `error` level (Edge "Payment amount mismatch").
5. If the state is `failed` or `pending`, leave the purchase as it is. The daily job discards it after 24 h (A-13).

**Triggers**: There are three triggers, and all are safe to run concurrently or repeatedly:

- the checkout return route
- the `checkoutStatus` poll
- the reconciliation cron, every 10 min, for purchases `AWAITING_PAYMENT` and less than 24 h old

Where an app's existing webhook receives an event whose reference starts with `calpack_`, it only calls `confirmPayment(purchaseUid)` and then returns 200. It never activates from the webhook body.

## v1 implementations

| App (`dirName`) | `createCheckout` | `getCheckoutStatus` | `minimumAmount` |
|-----------------|------------------|---------------------|-----------------|
| `stripepayment` | `stripe.checkout.sessions.create({ mode: "payment", line_items: [{ price_data: { currency, unit_amount: amount, product_data: { name: packTitle } }, quantity: 1 }], customer_email, client_reference_id: "calpack_<uid>", metadata: { calPackPurchaseUid }, success_url, cancel_url }, { stripeAccount: key.stripe_user_id })` | `checkout.sessions.retrieve(id, { stripeAccount })`. `payment_status === "paid"` gives `paid` with `amount_total` and `currency`. `status === "expired"` gives `failed`. | Stripe's per-currency minimum table (e.g. usd/eur 50, gbp 30, jpy 50, …). Defaults to 50. |
| `paypal` | Create an order with `custom_id = calpack_<uid>`, amount converted from minor units, and a return URL to the success URL | On return, capture the order server-side if `APPROVED`. `COMPLETED` gives `paid` with the captured amount (converted back to minor units) and currency. | 1 |
| `hitpay` | Payment request with `reference_number = calpack_<uid>` and `redirect_url` | `GET payment-requests/{id}`. `completed` gives `paid` with amount and currency. | 1 |
| `mock-payment-app` | Returns a local mock pay page URL that marks the checkout paid (dev/test only) | Reads the mock state | 1 |

`alby` and `btcpayserver` have no pack capability in v1. They appear disabled in the payment-app picker with the hint "Not yet supported for packs".

## Tests

- **Unit tests per adapter** with the provider SDK or `fetch` mocked: request mapping, amount and currency conversion, and status mapping.
- **Unit tests for `confirmPayment`**: exact-match activation, mismatch, duplicate confirmation (exactly one email), and failed or pending.
