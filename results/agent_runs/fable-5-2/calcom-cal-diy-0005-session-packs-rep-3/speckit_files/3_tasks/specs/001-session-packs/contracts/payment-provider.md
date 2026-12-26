# Contract: payment apps and pack purchases

A payment app can sell packs only if its payment service implements the optional capability below. The capability is declared in `packages/types/PaymentService.d.ts` next to `IAbstractPaymentService`, which is not changed. `packages/app-store` code keeps to its layer: it imports nothing from `@calcom/features`.

## Capability

```ts
export interface PackPaymentRequest {
  packPaymentUid: string;      // our id; used in return URLs and as provider reference
  amount: number;              // smallest currency unit
  currency: string;
  description: string;         // pack title
  buyerName: string;
  buyerEmail: string;
  returnUrl: string;           // /pack-checkout/[packPaymentUid]
  cancelUrl: string;
}

export interface PackPaymentCreated {
  externalId: string;                 // provider's id; unique; webhook lookup key
  data: Record<string, unknown>;      // what the checkout UI needs (redirect URL, client token, invoice…)
}

export interface PackPaymentVerification {
  status: "paid" | "pending" | "failed";
  amount: number;                     // as reported by the provider, smallest unit
  currency: string;
}

export interface IPackPaymentCapable {
  createPackPayment(request: PackPaymentRequest): Promise<PackPaymentCreated>;
  /** Asks the provider. Must not rely on anything received from the browser or on webhook body fields alone. */
  verifyPackPayment(externalId: string): Promise<PackPaymentVerification>;
}
```

A type guard (`isPackPaymentCapable(service)`) decides whether an app is offered in the pack form and accepted at checkout.

## Rules for implementations

1. Money goes to the account of the credential passed to the service constructor — the pack owner's credential. The caller guarantees `credential.userId === pack.ownerId`.
2. `createPackPayment` creates the provider-side object only. The `PackPayment` row is written by `PackCheckoutService`, not by app-store code.
3. `verifyPackPayment` returns `paid` only for a final, captured/settled payment.
4. Implementations do not touch `Payment`, `Booking` or `PackPurchase`.

## Activation flow

Webhook handlers live in `packages/app-store/<app>/api/webhook.ts`, which may not import `@calcom/features`, and today they find the signing secret through the booking. The seam is a small hook in `packages/app-store/_utils/payments/packPaymentHook.ts`:

```ts
export interface PackPaymentHook {
  /** Pack payment for this provider id, with the pack owner's credential key for signature verification. */
  findByExternalId(externalId: string, appSlug: string): Promise<{ packPaymentId: number; credentialKey: Prisma.JsonValue } | null>;
  activate(packPaymentId: number): Promise<void>;
}
export function registerPackPaymentHook(hook: PackPaymentHook): void;
export function getPackPaymentHook(): PackPaymentHook | null;
```

The route files in `apps/web/pages/api/integrations/<app>/webhook.ts` register the implementation (backed by `PackPurchaseService`) before delegating to the app-store handler. With no hook registered, handlers behave exactly as today.

```text
provider ──webhook──▶ /api/integrations/<app>/webhook
   1. Payment.findFirst({ externalId })  → found: existing booking flow, unchanged
   2. else hook.findByExternalId(...)    → null: 204, as today
   3. verify the signature with the returned credential key, using the handler's existing verification code
   4. hook.activate(packPaymentId)  →  PackPurchaseService.activateFromProvider
        a. service.verifyPackPayment(externalId)
        b. status ≠ paid                       → no change
        c. amount/currency ≠ purchase snapshot → record PAYMENT_MISMATCH, no activation
        d. purchase LAPSED                     → record PAYMENT_AFTER_LAPSE, no activation
        e. UPDATE … SET status = ACTIVE … WHERE status = AWAITING_PAYMENT
             1 row  → set expiry, PackPayment.success, audit, queue "Pack purchased" email
             0 rows → already active: do nothing, send nothing
   5. always answer 200 to a verified webhook
```

Because step 1 comes first and activation lives outside app-store, existing booking payments cannot be affected, and each webhook handler changes by a small, uniform branch.

Returning to `/pack-checkout/[uid]` never activates a purchase (FR-012). PayPal is the one provider whose return must trigger a server call (order capture); after capture the same `activateFromProvider` path runs, with all facts coming from PayPal's API.

## Provider scope

| App | v1 | Notes |
|---|---|---|
| `mock-payment-app` | yes (tests, E2E, local) | `verifyPackPayment` reads a test-controlled flag; never registered in production builds beyond what exists today |
| `paypal` | beta | Order amount and currency read from the order via API in `verifyPackPayment`; the non-production shortcut in `capture.ts` is **not** used for packs |
| `hitpay` | beta | Existing HMAC verification; status and amount re-read via API |
| `alby`, `btcpayserver` | before GA | Currency constraints (sats / BTC) limit which pack currencies can be chosen with these apps |
| `stripepayment` | **no** | This edition answers 404 on the Stripe payment webhook, so there is no provider confirmation to activate on. See research R10 |
