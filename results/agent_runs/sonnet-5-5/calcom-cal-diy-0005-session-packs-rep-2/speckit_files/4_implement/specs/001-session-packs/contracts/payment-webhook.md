# Contract: Payment success handling

Stripe Checkout Session for a pack carries `metadata.packPurchaseUid`. The existing handler `apps/web/pages/api/stripe/webhook.ts` routes such events to `PackPurchaseService.activate()`.

Rules (FR-007, SC-007):
1. Verify signature as today.
2. Load the purchase by uid. If already `ACTIVE`, return 200 and do nothing.
3. Compare `amount_total` and `currency` to the purchase snapshot. On mismatch: leave `PENDING_PAYMENT`, log, return 200.
4. Guarded update `… WHERE status = 'PENDING_PAYMENT'` sets `ACTIVE`, `activatedAt`, `expiresAt`; `externalPaymentId` is unique so replays cannot activate twice.
5. Only if the update changed a row: enqueue the Pack purchased email.
Out-of-order and duplicate events are therefore no-ops.
