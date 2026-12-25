# Contract: Payment app checkout

Two optional methods added to `IAbstractPaymentService` in `packages/types/PaymentService.d.ts`. Existing methods do not change. An app supports packs when it implements both.

```ts
type CheckoutRequest = {
  reference: string;        // purchase uid
  amount: number;           // smallest currency unit, from the pack
  currency: string;
  customerName: string;
  customerEmail: string;
  description: string;
  returnUrl: string;        // /packs/purchase/<token>
  cancelUrl: string;
};

type CheckoutResult = { externalId: string } & (
  | { kind: "redirect"; url: string }
  | { kind: "lightning_invoice"; paymentRequest: string }
);

type CheckoutStatus =
  | { state: "paid"; amount: number; currency: string; reference: string | null }
  | { state: "pending" }
  | { state: "failed" };

createCheckout?(request: CheckoutRequest): Promise<CheckoutResult>;
verifyCheckout?(checkout: { externalId: string; reference: string }): Promise<CheckoutStatus>;
```

## Rules for implementations

- Call only the provider; never read or write the database.
- Report `paid` only for money received in full, as defined in [research R2](../research.md#r2-checkout-with-existing-payment-apps).
- `verifyCheckout` can be called repeatedly and at the same time. For PayPal it captures an approved order with a fixed request id and treats "already captured" as paid.
- On a network or provider error, throw. The caller retries; it never treats an error as paid or failed.
- Do not log credentials or full provider responses.

## Rules for the caller (`SessionPackPurchaseService`)

- Activate only if `amount` and `currency` equal the purchase's terms and `reference`, when the provider returns one, equals its `uid`. Otherwise keep it pending and record `PAYMENT_MISMATCH`.
- Activate with one conditional update from `PENDING_PAYMENT`. In the same transaction, write the holder's access row, the audit entry and the `PURCHASED` notification. If no row changes, do nothing.
- `failed` stops automatic retries but does not prevent activation if a later check reports payment.
- Honour a payment even if the pack was archived or edited, or its limit reached, after checkout.
