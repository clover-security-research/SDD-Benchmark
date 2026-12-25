# Contract: pack checkout capability for payment apps

Optional additions to `IAbstractPaymentService` (`packages/types/PaymentService.d.ts`). A payment app **supports pack checkout** when its service returned by `BuildPaymentService(credential)` implements all of `createPackCheckout` and `getPackCheckoutStatus`. Implementations live in `packages/app-store/<app>/lib/PaymentService.ts` and import nothing from `packages/features`.

```ts
type PackCheckoutState = "paid" | "pending" | "failed" | "expired";

interface PackCheckoutInput {
  reference: string;        // purchase uid; echoed in provider metadata, never trusted on the way back
  amount: number;           // minor units
  currency: string;
  title: string;            // pack title, plain text
  buyerName: string;
  buyerEmail: string;
  successUrl: string;       // /{user}/packs/{slug}/purchased?ref={purchaseUid}
  cancelUrl: string;        // the sales page
  expiresAt: Date;          // purchase.checkoutExpiresAt
}

interface IAbstractPaymentService {
  // …existing members unchanged…
  createPackCheckout?(input: PackCheckoutInput): Promise<{ externalId: string; redirectUrl: string }>;
  getPackCheckoutStatus?(externalId: string): Promise<{ state: PackCheckoutState; amount: number; currency: string }>;
  cancelPackCheckout?(externalId: string): Promise<void>;
}
```

## Obligations of an implementation

1. **Funds go to the credential's own account** — the pack owner's (FR-013, FR-019). No platform fee or split.
2. `createPackCheckout` creates a provider-hosted payment for exactly `amount` + `currency`, expiring no later than `expiresAt` where the provider supports expiry, and returns the provider's id and hosted URL. It writes nothing to the database.
3. `getPackCheckoutStatus` asks the provider, using the credential, about `externalId` and reports the provider's own view: `paid` only when the provider states the payment is complete, with the amount actually paid and its currency. If the provider needs a server-side finalisation step after the buyer approves (PayPal capture), it performs it here, idempotently.
4. `cancelPackCheckout` invalidates an unpaid checkout where the provider supports it; a no-op otherwise.
5. No secrets or credential keys in return values or logs.

## Obligations of the caller (`PackPurchaseActivationService`)

- Activate only when `state === "paid"` **and** `amount === purchase.priceAmount` **and** currency matches (case-insensitive) **and** the purchase is `AWAITING_PAYMENT` and not past `checkoutExpiresAt` (FR-014, FR-017).
- A mismatch or late payment never activates; it is recorded in the ledger for the owner.
- Resolve the service from the pack owner's credential for `purchase.paymentAppId`; if the owner no longer has that credential, checkout cannot start and the sales page says payment is unavailable (edge case "host uninstalls the pack's payment app").

## v1 support matrix

| App | Mechanism | Slice |
|-----|-----------|-------|
| `stripe` | Checkout Session (`mode: "payment"`) on the connected account; status from `checkout.sessions.retrieve` (`payment_status`, `amount_total`, `currency`) | first |
| `mock-payment-app` | test double, only when `MOCK_PAYMENT_APP_ENABLED` | first |
| `paypal` | order with approve link; status = capture then order details | second |
| `hitpay` | payment request URL; status from payment request | second |
| `btcpayserver` | invoice checkout link; status from invoice | second |
| `alby` | — not supported (no hosted checkout) | — |
