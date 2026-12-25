# Session Packs research and decisions

## Sales without an appointment

**Decision.** Add a pack checkout interface alongside packages/types/PaymentService.d.ts and implement it in packages/app-store/{stripepayment,paypal,hitpay,alby,btcpayserver,mock-payment-app}. Reuse provider clients, supported units and verified callbacks. Dispatch pack references before _utils/payments/handlePaymentSuccess.ts. For redirect-only flows retrieve settlement server-side.

**Rationale.** Payment.bookingId and the current create contract require a booking. A seller may have no event. Snapshot the seller account identifier and terms before redirect. Use a 30-minute reservation with provider reconciliation at timeout. Cancel outstanding payment where supported. Quarantine late settlements after release for seller reconciliation without granting over-limit rights.

**Alternatives considered.** Synthetic appointments distort availability and notifications. Trusting browser returns cannot prove settlement. A Stripe-only integration misses supported apps.

## Authority and identity

**Decision.** Require a standing seller/event grant from the event owner or authorized team event manager via authenticated settings. Recheck on publication and redemption. Revocation removes effective coverage immediately. Bind grants to current controlling principal and invalidate on ownership change.

**Rationale.** Public search is necessary for coordinators but conveys no authority to waive fees. Explicit consent makes the participation assumption enforceable.

**Alternatives considered.** Same-owner filtering prevents studio sales. Implicit consent from visibility allows unauthorized discounts.

**Decision.** Reuse verified primary account email where available. Otherwise send an expiring one-use email link bound to a browser challenge. Complete it on a first-party page and let the originating form poll with a secret held in memory for a short-lived opaque proof. Remember verification in a secure HttpOnly first-party cookie where available. In embeds with blocked cookies use the same challenge exchange and keep proof inside the booking frame.

**Rationale.** This preserves form state across tabs without requiring third-party cookies. Check access from current database rows on every request.

**Alternatives considered.** An address, management URL or forwarded booking link alone proves no identity. Passing proof to the embedding parent leaks privileges.

## Consistency and side effects

**Decision.** Extend the transaction in packages/features/bookings/lib/handleNewBooking/createBooking.ts to accept an outer Prisma transaction. Stage regular, seat and recurring writes together. Use durable operation records for retries and asynchronous projection, mail and metrics.

**Rationale.** RegularBookingService also creates first seats separately and RecurringBookingService calls regular creation repeatedly. A balance check outside those writes races. A delayed history consumer cannot decide availability.

**Alternatives considered.** Per-occurrence commits leave partial series. Rolling back a spend on mail failure would fund a second visit. Keep existing normal payment behavior isolated.

## Defaults and time

**Decision.** Track explicit admin writes separately from release defaults because Feature.enabled is boolean. Apply scheduled changes only to untouched instances, using deployment configuration for design partners. Use UTC elapsed days from settlement or manual activation and database time at redemption. Count positive available balances moving to one from either direction, including initial one and returns.

**Rationale.** Exhaustion can reverse. Expiry and closure remain independent. Evaluate reminders against current state at dispatch.

**Alternatives considered.** Overwriting every flag at GA loses opt-outs. A daily expiry status job creates a spending window.
