# Research — Session Packs

## Payment collection and activation

**Decision.** Introduce a pack checkout capability on existing payment apps, beginning with HitPay and a mock adapter for tests. Reuse the signed settlement pattern in `packages/app-store/hitpay/api/webhook.ts` and the credential handling in `packages/app-store/hitpay/lib/PaymentService.ts`. Require a provider-backed terminal state before releasing a checkout limit reservation. Feature eligibility for sales requires an installed, pack-capable payment app.

**Rationale.** The booking payment path associates payment with a booking. A pack sale precedes any booking and needs its own owner credential, immutable terms and payment reference. A redirect can arrive before the webhook and must read the server's persisted status. Provider support must cover creation idempotency, payment verification and terminal-state reconciliation.

**Alternatives considered.** A synthetic booking for each sale would expose it in Bookings and couple sale expiry to scheduling. An independent merchant account would route funds away from the owner's selected account.

## Checkout quota and booking accounting

**Decision.** Use PostgreSQL transactions with explicit purchase-row serialization for balance mutations and a stable definition lock for checkout limits. Persist booking holds before creation. Write booking-to-redemption linkage at the booking write boundary and reconcile pending finalization from those links.

**Rationale.** A count followed by an independent write races. Durable correlation survives errors after the booking is committed, including failures in notifications or integrations. Reconciliation can settle accepted units and release only units definitively unused.

**Alternatives considered.** Browser-only balance checks permit overspend. Holding a database transaction open through external payment, calendar or notification calls introduces contention and cannot make those calls atomic.

## Guest identity and coverage

**Decision.** Reuse a current verified-email identity when it matches the submitted email. Otherwise issue a short-lived one-time email link bound to the initiating flow and normalized email. Treat management codes as opaque locators and require matching buyer or current member proof on every read and write. Resolve coverage against current public event types.

**Rationale.** Guest and embed flows need proof without account creation. Live coverage and membership checks make edits effective immediately and protect stale Booker submissions.

**Alternatives considered.** Granting access on email entry or possession of a management URL would disclose appointment data. Copying eligible events into each purchase would make coverage edits stale.

## Notifications and rollout

**Decision.** Use the existing email, tasker, analytics and webhook paths, with database-backed event identities for retryable work. Keep the beta seed off and change the default at the GA release milestone while preserving explicit administrator overrides.

**Rationale.** A persisted delivery intent can be written with the state transition and recovered after interruption. A release-managed default avoids time-dependent behavior in old deployments.

**Alternatives considered.** Synchronous sends in the purchase transaction cannot reliably coordinate database commit and email delivery. New integration event types duplicate the booking-created event and force subscription changes.

## Choices carried into design

- Manual issuance enforces the same lifetime cap as paid issuance. Users can retry an existing payable checkout for the same checkout attempt rather than occupying another quota slot.
- Public event discovery uses existing event visibility, excludes hidden and deleted event types and exposes a minimal public host projection.
- Existing purchases retain their purchase terms when definitions are edited. A booking-funded receipt snapshots the display label at acceptance.
- Beta disablement blocks new pack entry points and redemptions. Provider callbacks, recovery and lifecycle accounting for existing bookings continue so the flag cannot strand a charge or balance hold.

- HitPay sandbox validation must prove signed settlement and terminal-state recovery. Use a stable merchant reference and provider idempotency where supported. Without a safe create retry, keep an ambiguous attempt pending and reconcile the original reference before permitting another provider request. The Stripe community endpoint is disabled. Additional installed payment apps need a capability implementation before their owners can publish.
- Guest verification uses deliberate confirmation, a single-use token stored as a hash, and an exchange bound to the initiating browser or iframe nonce. The iframe polls the original origin and receives scoped proof without third-party cookies. Limit challenges and lookups by IP and hashed normalized email. A link preview alone cannot complete verification.
- Host rejection of an unconfirmed request returns units using the same accounting operation as cancellation. Seat funding is computed from attendee seat records so paid-by-pack labels and returns stay scoped in mixed-payment bookings.
- Match the existing local duration and notice rules at booking. The purchase's terms snapshot includes display title for receipts and the sale confirmation. Changing the pack definition never changes the purchase's stored terms.
