# Session pack payment adapters

| Provider | Creation and amount | Verified settlement | Quota release and launch status |
| --- | --- | --- | --- |
| Stripe | Connected-account Checkout Session with a stable purchase-derived idempotency key and integer Stripe API units. Card payments only. | Verify the Connect webhook, retrieve the session on the stored account, and compare final paid status, session and payment references, amount and currency. | Release only on the provider's expired status. Unresolved creation stays payable if the provider's idempotency window has passed. Sandbox validation pending. |
| PayPal | Hosted order creation requires a stable provider request ID and currency-aware decimal amounts. | Approved orders require completed capture on the snapshotted account. | Launch gap. No pack adapter or sandbox verification. |
| HitPay | Hosted payment request needs a proven replay-safe creation identity. | Verify completion on the selected seller account. | Launch gap. Definitive expiry and replay recovery unverified. |
| Alby | Invoice amount conversion and a stable merchant reference need verification. | Confirm fully settled invoices through the seller installation. | Launch gap. Replay recovery and definitive invoice expiration unverified. |
| BTCPay | Store-scoped invoice creation needs replay recovery for ambiguous requests. | Confirm final settlement and exact currency/amount in the snapshotted store. | Launch gap. Definitive expiration and late-payment behavior unverified. |
| Mock payment app | Intended for local deterministic provider scenarios. | Test authentication and finality need a dedicated pack adapter. | Launch gap for automated provider simulation. |

Stripe requires `STRIPE_PRIVATE_KEY` and `SESSION_PACK_STRIPE_WEBHOOK_SECRET` for a Connect webhook delivering checkout completion and expiration events. Online checkout also requires the configured idempotent mail transport. The beta flag stays disabled pending the acceptance gates.

[Stripe Checkout fulfillment](https://docs.stripe.com/checkout/fulfillment)
