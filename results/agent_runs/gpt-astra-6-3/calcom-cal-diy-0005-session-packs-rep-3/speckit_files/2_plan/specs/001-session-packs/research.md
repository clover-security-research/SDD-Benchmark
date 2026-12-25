# Phase 0 research — Session Packs

Decisions below resolve open design choices against [the specification](spec.md) and this checkout.

## Instance rollout and consent

**Decision** Register an instance flag in `packages/features/flags/config.ts` and the Feature seed. Use the instance value for every request. Maintain an explicit event-to-seller grant approved by its owner or authorized team event administrator. Personal ownership qualifies directly. For shared teaching require authority over the whole event. Revalidate on publication, sale and spend. Revocation immediately removes effective coverage.

**Rationale** App installation determines navigation. Public event visibility and ordinary team membership cannot confer permission to waive payment. Search can still show public events with an approval-required state. Explicit approval also works between unrelated accounts.

**Alternatives considered** Restricting sales to the instructor excludes coordinators. Inferring consent from edit access risks unauthorized charges being waived.

## Account-free identity

**Decision** Accept server-verified matching NextAuth email or a short-lived email challenge bound to the initiating browser. On explicit request send a single-use link regardless of holdings. Confirm in a first-party page with a deliberate action, then let the original web or embedded form exchange its private verifier for scoped proof. Require fresh proof on another device.

**Rationale** `apps/web/modules/bookings/hooks/useVerifyEmail.ts` uses client state and 600 ms debounce. Keep event verification independent. A separate 400 ms lookup and server proof work without third-party cookies. Management codes identify purchases only.

**Alternatives considered** Trusting a client flag or URL exposes family records. Sending mail on each edit enables abuse. Requiring login defeats guest access.

## Payment compatibility

**Decision** Add purchase checkout and settlement mapping alongside each PaymentService in `packages/app-store/{stripepayment,paypal,hitpay,alby,btcpayserver,mock-payment-app}`. Reuse seller credential resolution, provider currency rules and authenticated callbacks. Verify authoritative settlement by server retrieval where callbacks lack evidence. Dispatch by persisted payment purpose before `_utils/payments/handlePaymentSuccess.ts`. Test mock locally and require sandbox or signed fixture parity per adapter before release.

**Rationale** Prisma Payment requires bookingId and existing creation and success hooks assume a calendar booking. Separate records preserve those invariants. Lock a pack while allocating a buyer limit place across online and offline sales. Expire provider sessions where possible and reconcile late money separately.

**Alternatives considered** Synthetic bookings affect calendars and capacity. Redirect success is forgeable. Checking limits only on activation risks collecting excess payments.

## Booking consistency

**Decision** Use PostgreSQL transactions with deterministic locks, unique operation keys and bounded retries on serialization failure. Commit a minimal claim with the booking or seat. Materialize reporting history and delivery work asynchronously from immutable transaction facts.

**Rationale** `packages/features/bookings/lib/handleNewBooking/createBooking.ts` already groups replacement and cancellation. RegularBookingService writes first seats separately and handleSeats handles subsequent seats. Both need transaction-aware persistence. Request reschedule can leave a cancelled UID eligible for fresh booking. A UID alone cannot prove continuity.

**Alternatives considered** A post-response debit races the final session. A standalone reservation can leak on crash. Holding database locks through calendar or payment calls increases contention and cannot roll back external effects.

## Delivery and measurement

**Decision** Drain durable work via the existing authenticated cron pattern in `apps/web/app/api/cron/bookingReminder/route.ts`. Use repository email templates, stable delivery keys, retry leases and reconciliation. Capture covered status at creation and balance at expiry from ordered facts.

**Rationale** Current coverage and today's balance cannot reconstruct historical denominators. Delivery providers without idempotency require checking uncertain sends before retry.

**Alternatives considered** In-memory timers lose reminders on restart. New infrastructure and new webhook triggers are unnecessary.
