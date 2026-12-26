# Contract: Pack checkout providers

Location: `packages/app-store/_utils/packs/` for the types and map, and `packages/app-store/<app>/lib/PackCheckoutProvider.ts` for each app. These files must not import from `@calcom/features`.

```ts
export interface PackCheckoutProvider {
  createCheckout(input: {
    reference: string; // random and unique per purchase, echoed by the provider
    title: string;
    amount: number; // smallest currency unit
    currency: string;
    buyer: { name: string; email: string };
    returnUrl: string;
    cancelUrl: string;
    expiresAt: Date;
  }): Promise<{ externalId: string; redirectUrl?: string; lightningInvoice?: string; data?: unknown }>;

  getSettlement(input: { externalId: string; data?: unknown }): Promise<
    | { state: "PENDING" }
    | { state: "FAILED" }
    | { state: "PAID"; amount: number; currency: string; reference: string }
  >;
}

export type BuildPackCheckoutProvider = (credential: { key: unknown }) => PackCheckoutProvider;
```

## Rules

1. `getSettlement` asks the provider's API. It never accepts data from a browser or an unverified message.
2. `PAID` means the money has been received. Approved, processing or authorised is `PENDING`.
3. `amount`, `currency` and `reference` come from the provider's answer, not from our database.
4. `getSettlement` can be called repeatedly. PayPal reads the order first and captures it only if it is approved and not yet captured.
5. A network error throws. It must not be reported as `FAILED`.
6. Errors and logs contain no credentials, buyer details or checkout tokens.

## Settlement

`PackSettlementService.settle(purchaseId)`:

1. Load the purchase and its credential. Stop if the status is `ACTIVE`.
2. Call `getSettlement`. For `PENDING`, schedule the next check; for `FAILED`, stop checking.
3. For `PAID`, compare reference, amount and currency (ignoring currency case). On a mismatch or a `CLOSED` purchase, set `paymentProblem` and write history.
4. In one transaction, update `AWAITING_PAYMENT` to `ACTIVE` with a condition on the old status, set `activatedAt` and `expiresAt`, create the holder's link and write history.
5. Only the call that changed the row queues the Pack purchased email.

## Starting a checkout

1. Lock the pack row, check that it is on sale, check the per-email limit, and create the purchase with the terms copied from the pack. Commit.
2. Call `createCheckout` **after** the commit, so that no lock is held during a network call.
3. Save `externalId`. If the provider call fails, mark the checkout as expired so that it does not count towards the limit.

## Cron: `/api/cron/session-packs`, every minute

Authenticated with `CRON_API_KEY` like the existing cron routes. Each step processes a limited batch, and one failure does not stop the others.

1. Settle open checkouts that are due.
2. Release expired holds and repair missed returns ([research R6](../research.md#r6-returning-sessions-exactly-once)).
3. Queue Pack expiring emails, and Pack purchased emails that were never queued.
4. Delete expired challenges, proofs and rate-limit rows.
