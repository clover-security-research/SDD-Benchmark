# Session Packs research

## Booking admission and lifecycle

**Decision** — Debit at the durable booking or seat write, with a durable event for retryable downstream work. Use a separate fenced hold only for a path that must secure capacity before its write. Reuse existing reschedule authorization for same-event carry-over.

**Rationale** — `RegularBookingService.ts` in `packages/features/bookings/lib/service` already runs booking rules. Its `lib/handleNewBooking/createBooking.ts` and `lib/handleSeats/create/createNewSeat.ts` paths already transact their primary writes. Integrate the separate first-seat and added-seat paths. `RecurringBookingService.ts` calls the regular service per occurrence. Cap server-side and collect actual committed results. Apply returns and transfers in the corresponding booking and seat writers, including `handleCancelBooking.ts`, `handleSeats/cancel/cancelAttendeeSeat.ts`, and the viewer bookings `requestReschedule.handler.ts` and `confirm.handler.ts` rejection paths. Hold capacity for organizer-pending bookings from admission and return it on rejection.

**Alternatives considered** — A post-booking debit permits overspending. An event-level paid flag alone loses mixed seat funding. Treat each seat's redemption as authoritative for its funding and preserve normal payment for other attendees.

## Payment and limit

**Decision** — Add one-time purchase adapters using the selected seller's existing installed payment credential and provider SDK. Validate callback authenticity, account, payment identity, terminal paid status, currency and amount. Reconcile checkout creation, settlement and definitive expiration independently of the buyer's return.

**Rationale** — The app-store payment mapping includes Stripe, PayPal, HitPay, Alby and BTCPay, plus a test app. Its existing payment service requires booking IDs and Payment rows. The Stripe booking webhook in `apps/web/pages/api/integrations/stripepayment/webhook.ts` returns 404 in this checkout. Plan pack-specific signed callback entry points where supported and authenticated provider reads for reconciliation. PayPal order approval requires completed capture. Define an adapter matrix covering amount conversions, finality, duplicate creation/capture, timeout recovery and quota release per provider. A provider lacking a demonstrated safe checkout lifecycle remains a launch gap against FR-005/021.

**Alternatives considered** — Fake bookings create unrelated booking side effects. Browser-return activation trusts an unconfirmed redirect and misses buyers who close the tab. An app-local timeout can release a place for a checkout still payable at the provider.

## Identity, catalog and UI

**Decision** — Read verified account email from the database for the current authenticated session, or issue short-lived, pack-purpose email proof from trusted server verification or a single-use email link. For embeds, exchange a short-lived single-use challenge bound to the initiating Booker instance, and keep the resulting proof in memory. Scope rates by hashed email and request origin IP using the repository rate-limit helper. Require proof and current entitlement on every protected read and mutation.

**Rationale** — The Booker is shared by web and embed through `apps/web/modules/bookings/components/Booker.tsx`. Client verification flags and submitted addresses are untrusted. The public visibility baseline is `packages/features/eventtypes/lib/getEventTypesPublic.ts`. Use a paginated projection with equivalent visibility and resolvable public paths, independent of seller ownership. Adapt the troubleshooter event-picker style. Suppress profile single-event redirect while a published pack is visible.

**Alternatives considered** — Requiring an account breaks accountless access. A manage code as sole authorization exposes private data. Cookie-only proof can be unavailable inside an iframe. An unrestricted event search leaks hidden events.

## Delivery, reporting and rollout

**Decision** — Persist uniquely keyed notification intents with state changes. Run leased processing and reconciliation through the existing authenticated task cron. Send purchase, first qualifying low-balance, and seven-day expiry emails with stable delivery identities. Keep private data out of task payloads. Use the existing operational feature flag registry and admin controls.

**Rationale** — `apps/web/app/api/tasks/cron/route.ts` already invokes the tasker. The base email class catches transport errors, so pack mail needs a delivery path that surfaces failures. Plain SMTP has no idempotent acceptance contract across ambiguous sends. Require idempotent delivery or a queryable delivery receipt for the exact-once beta gate. Preserve ambiguous states for reconciliation and suppress blind resend. Seed disabled for beta, then change the GA default while preserving explicit admin choices. Flag off blocks new purchases and spends while allowing in-flight settlement and existing lifecycle accounting. Derive reporting from durable purchase, coverage-at-booking and accounting events, with expiry projections keyed by purchase.

**Alternatives considered** — In-request mail loses work on failure. Blind SMTP retry can duplicate a send. Inferring historical report dimensions from current coverage rewrites past metrics.
