# Research: Session Packs

## Decisions

### Data ownership and feature placement

**Decision**: Implement domain rules in a dedicated `packages/features/session-packs` module, using repository and service separation. Register owner operations under the authenticated viewer tRPC surface and use narrowly scoped public procedures for sale-page discovery, checkout, and bearer-token management. Use the existing public profile routes and Next.js application for the UI.

**Rationale**: This matches existing feature organization and router conventions. Cross-practitioner event discovery belongs in the server-side feature layer, where ownership and publication checks can be enforced consistently. The public web and embedded booking experiences share the same server-side eligibility rules.

**Alternatives considered**: Put all behavior in a tRPC handler (mixes persistence and business rules); expose the feature through API v2 or Platform atoms (explicitly out of scope); create a separate service application (unnecessary in this monorepo).

### Payment initiation and fulfillment

**Decision**: Add a pack checkout adapter contract to supported app-store payment providers. Persist a pending pack purchase before starting checkout, associate it with the selected owner credential and a unique provider checkout reference, and activate it only after server-side provider verification. Make provider success handling idempotent. Do not use the booking `Payment` table for pack purchases.

**Rationale**: `IAbstractPaymentService` and the existing `Payment` model are booking-bound: charge creation requires a booking ID, and `Payment.bookingId` is required. Existing app-store services resolve the payment app from a credential and protect credentials server-side, but that interface does not provide a non-booking checkout or a common purchase fulfillment hook. The community Stripe payment webhook route currently returns 404, and the existing Stripe callback is for premium signup, so pack fulfillment needs an explicit provider integration rather than assuming those handlers activate arbitrary purchases. A pending purchase also supports reliable abandoned/failed checkout behavior.

**Alternatives considered**: Reuse `Payment` by creating a synthetic booking (incorrect domain relation); activate from a success redirect (can be forged or skipped); implement only a Stripe-specific checkout with no adapter (does not meet the spec's installed payment option language); treat checkout initiation as payment success (allows unpaid redemption).

**Integration requirement**: Each provider marked eligible for pack sales must implement checkout creation and server-side result verification, including a stable external reference. Providers without this capability must not be offered for pack publication until adapted. The exact provider set is an implementation-time product/configuration decision; the domain flow is provider-neutral.

### Booking redemption, concurrency, and cancellation

**Decision**: Revalidate eligibility and atomically reserve one session per booking occurrence or attendee seat in the database transaction that creates the booking association. Persist a unique redemption identity and balance activity in that transaction. Return the reservation on an eligible cancellation/decline only once. Move the same redemption on reschedule; release it for host-requested reschedule.

**Rationale**: `RegularBookingService` coordinates the main booking flow, `RecurringBookingService` creates occurrences through it, seated booking has a separate transaction in `createNewSeat`, and cancellation/rescheduling have additional regular and seat-specific paths. Seat creation already uses PostgreSQL row locking against capacity races. The pack balance needs its own lock or atomic conditional update and uniqueness guard; form-time availability is only advisory. Holding a session for a booking pending confirmation prevents two clients from using it simultaneously.

**Alternatives considered**: Decrement after booking confirmation (oversubscription window); rely on UI balance checks (TOCTOU race); infer usage from booking rows only (does not capture adjustments, returns, reschedule carry-over, or actor history).

### Public access, feature gating, and reminders

**Decision**: Add `session-packs` to the typed global feature flag configuration and seed its `Feature` record disabled by default for beta. Gate all pack surfaces and mutations server-side. Resolve eligible event types through scoped queries that verify public visibility. Store a hash of a random Manage pack bearer token. Dispatch reminders through an authenticated cron/task path and persist idempotency markers per qualifying trigger.

**Rationale**: `packages/features/flags/config.ts` defines the typed global flag shape; the feature repository and admin router provide existing global flag management. Public profiles live under the `[user]` route. Reminder cron code checks `CRON_API_KEY` and persists markers to suppress duplicates. Holder access is explicitly link-based, so token confidentiality and capability checks are central security boundaries.

**Alternatives considered**: Feature flag only on UI (leaves direct procedures open); raw purchase IDs as management links (guessable); send reminders from ad hoc page reads (not timely or reliable); run a non-idempotent cron loop (duplicates on retries).

## Repository Findings

- Booking payment entry: `packages/features/bookings/lib/handlePayment.ts` resolves an app-store payment service and event-specific payment metadata.
- Provider service contract: `packages/types/PaymentService.d.ts`; Stripe implementation: `packages/app-store/stripepayment/lib/PaymentService.ts`.
- Payment success handling for bookings: `packages/app-store/_utils/payments/handlePaymentSuccess.ts`; it updates the payment and booking in a transaction, but assumes both are booking-linked.
- Community Stripe webhook route: `apps/web/pages/api/integrations/stripepayment/webhook.ts` currently responds 404. Existing `packages/app-store/stripepayment/api/paymentCallback.ts` handles a premium flow, not generic purchase fulfillment.
- Booking creation and reschedule: `packages/features/bookings/lib/service/RegularBookingService.ts`; recurring occurrences: `packages/features/bookings/lib/service/RecurringBookingService.ts`.
- Seat creation uses a transaction and `SELECT ... FOR UPDATE`: `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`.
- Regular cancellation: `packages/features/bookings/lib/handleCancelBooking.ts`; seated cancellation and reschedule have separate `handleSeats` flows.
- Feature flag types and services: `packages/features/flags/config.ts`, `packages/features/flags/`, and `packages/trpc/server/routers/viewer/admin/`.
- Public profile pages: `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`; event grouping reference: `packages/trpc/server/routers/viewer/eventTypes/getUserEventGroups.handler.ts`.
- Reminder scheduling reference: `apps/web/app/api/cron/bookingReminder/route.ts`; email implementation lives under `packages/emails/`.
- Prisma schema and migrations live under `packages/prisma/`; booking-bound `Payment.bookingId` is required, confirming a separate purchase-payment association is needed.

## Resolved Product/Technical Questions

- A pack is owned either by an individual host or a practice/team; team coordinator access follows the existing team role checks. Eligible events can belong to different practitioners, but must be public and visible to their owners when selected.
- The installed payment app is a provider integration, not the booking `PaymentOption` enum (`ON_BOOKING`/`HOLD`). Only providers with the new pack checkout capability can be selected.
- Pending host-confirmation bookings reserve a session. If declined, the reservation is returned once; this is necessary to preserve the one-session/one-booking invariant.
- Balance reads return only packs matching the normalized booking email and current event eligibility. Purchase/member identity uses lowercase normalized email while preserving the submitted display email for communication.
- Packs with no validity have `expiresAt = null`; a validity snapshot produces expiry from payment-success time or manual activation time.
- No unresolved questions remain for the plan. Provider rollout and exact route naming are implementation configuration details that do not change the domain contract.
