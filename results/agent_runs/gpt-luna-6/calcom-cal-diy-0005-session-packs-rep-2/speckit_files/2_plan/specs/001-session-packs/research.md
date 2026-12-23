# Research: Session Packs

## Decisions

### Keep pack sales payments separate from booking payments

**Decision**: Add a pack-purchase payment record and a purchase-specific checkout/callback contract. Reuse the owner's configured payment credential and payment-app provider where supported, but do not create a synthetic booking or store pack charges in `Payment`.

**Rationale**: Prisma `Payment` requires `bookingId`; the existing `IAbstractPaymentService` and provider services take a booking as payment context. A session pack is a product purchase with no booking yet. Coupling the sale to a fake booking would distort booking lists, cancellations, and payment reporting. The pack callback must identify its purchase, verify provider success, and activate it idempotently.

**Alternatives considered**: Reuse the booking `Payment` table with a synthetic booking; rejected because the relation and provider service semantics are booking-specific. Generalize the shared payment model immediately; rejected for the v1 plan because it broadens the payment migration and risks existing booking payment behavior. Implement an independent payment provider; rejected because existing credentials and supported provider integrations should be reused where their APIs allow.

### Put pack rules and persistence in a feature domain

**Decision**: Place pack services, repositories, and schemas under `packages/features/session-packs/`; add Prisma models and migration in `packages/prisma/`; expose owner and public operations through tRPC; place user-facing views in `apps/web/modules/session-packs/` and the public booking route group.

**Rationale**: Cal.diy uses feature packages for business logic and repositories, tRPC as its app API boundary, Prisma/PostgreSQL for durable records, and Next.js modules/routes for views. The repository guide says repositories should not contain business logic.

**Alternatives considered**: Implement pack business logic directly in the web app or tRPC handlers; rejected because the feature also runs in booking transactions, payment callbacks, emails, and Tasker jobs. Add a new standalone app; rejected because the flows extend existing booking and host experiences.

### Store mutable eligibility on the offer and validate at redemption

**Decision**: Relate a pack offer to its eligible `EventType` rows through a join model. A purchase references its offer; when a host changes coverage, future redemptions use the current join rows, while existing booking allocations remain unchanged.

**Rationale**: The specification explicitly makes event eligibility changes apply to existing purchases for future bookings and preserves already-accepted bookings. Event types already provide public visibility and practitioner ownership data.

**Alternatives considered**: Snapshot eligible event IDs on each purchase; rejected because owners would need to migrate every purchase when changing an offer. Persist an unvalidated list in JSON; rejected because referential integrity and efficient matching queries matter.

### Make the instance feature toggle a global feature flag

**Decision**: Add `session-packs` to the global boolean feature-flag config and seed it as disabled during beta. Treat GA enablement as an explicit release operation that turns the global flag on. Check the flag server-side for authoring and new sales; preserve access to existing purchase management and redemption if sales are disabled, so buyers can continue using an entitlement already purchased.

**Rationale**: The feature specification requests an instance-level setting, and the repository's `Feature` table and `PrismaFeatureRepository` represent global instance settings. Current flag additions also extend `packages/features/flags/config.ts` and use a Prisma seed migration. Preserving existing entitlements interprets “creation and sales are unavailable” narrowly and avoids revoking a paid balance during a rollout pause.

**Alternatives considered**: User- or team-scoped feature rows; rejected because they do not match the requested instance-level control. Gate every redemption and manage action when sales are off; rejected because disabling a rollout should not strand active purchased sessions. Seed the flag enabled; rejected because the specification requires beta-off behavior.

### Use a booking-linked allocation with an immutable session audit trail

**Decision**: Represent each booking/seat's use of a purchase as a unique allocation row and record session consumption, return, adjustment, and transfer actions as append-only ledger/audit entries. Validate eligibility and reserve or consume the requested count while holding the purchase row lock in the same transaction as booking creation. Use idempotency keys for provider callbacks, booking allocations, and lifecycle transitions.

**Rationale**: The existing booking creation path already uses database transactions, and the seated-booking flow demonstrates row-lock-then-recheck behavior. The spec requires no overspend under concurrency, one unit per occurrence/seat, clean reschedule transfers, and auditable balance adjustments. An allocation provides the current association; immutable entries explain how it changed.

**Alternatives considered**: Read a balance and decrement outside the booking transaction; rejected because concurrent requests can overdraw the final session. Derive all availability only by scanning bookings; rejected because membership, adjustments, returned sessions, and reschedule transfers make current eligibility costly and error-prone to calculate. Update a balance without recording entries; rejected because owners need attributable adjustment and lifecycle history.

### Treat the management URL as a bearer capability

**Decision**: Generate a high-entropy management token, store only a one-way hash, and place the raw token only in the private URL delivered to the buyer. Allow holder operations with that token; members can redeem but cannot manage membership. Normalize emails to lowercase for matching and enforce the five-member cap in the service and database uniqueness constraints.

**Rationale**: The specification says anyone with the private link can manage the purchase and that account creation is not required. Hashing the token reduces the impact of database disclosure. Case-insensitive email identity is a required behavior.

**Alternatives considered**: Require a Cal.diy account; rejected by the stated no-account purchase and management journey. Store or return the raw token from general purchase queries; rejected because it unnecessarily exposes the bearer credential. Treat members as managers; rejected by the explicit membership-management limitation.

### Extend shared booking flows and preserve established booking behavior

**Decision**: Add a pack lookup/selection contract to shared Booker state, and validate the selected purchase again in the authoritative server booking service. Mark a pack-backed booking paid and skip the event's separate charge while retaining event confirmation, email verification, booking limits, notice periods, and seat rules. Return a session on an eligible pre-start cancellation; transfer the same allocation on client reschedule; release it for a host-requested reschedule.

**Rationale**: Standard and embedded booking share the same booking UI and server orchestration. UI lookup alone cannot enforce entitlement under races or malicious requests. The existing payment and reschedule paths are booking-specific and must not charge an event price after a pack is selected.

**Alternatives considered**: Make the Booker the authority for eligibility; rejected because clients can bypass it and concurrent use can overspend. Add a separate pack-only booking flow; rejected because it would drift from standard event rules and duplicate embed support.

### Use existing email and scheduled-task infrastructure

**Decision**: Add pack purchase, low-balance, expiry-reminder, and pack booking email content to `packages/emails`; dispatch balance-change notifications after the successful database transaction and use Tasker/recurring job infrastructure for the seven-day expiry reminder. Persist notification markers or idempotency keys to prevent duplicate sends.

**Rationale**: Booking emails already run through the email manager and React Email templates; scheduled tasks live under `packages/features/tasker/tasks/`. The required reminders must survive retries without duplicate messages.

**Alternatives considered**: Send email directly from a page or provider callback; rejected because delivery would be coupled to request success and non-idempotent retries. Add a new scheduler; rejected because Tasker already handles scheduled work.

## Repository evidence

- `packages/prisma/schema.prisma`: `Payment.bookingId` is required; `Booking` contains payment, paid state, seats, recurring ID, and reschedule links; `EventType.hidden`, owner, team, and host relationships provide event eligibility context.
- `packages/features/bookings/lib/service/RegularBookingService.ts`, `lib/handleNewBooking/createBooking.ts`, `lib/handlePayment.ts`, and `lib/handleCancelBooking.ts`: booking orchestration, payment, transaction, reschedule, and cancellation integration points.
- `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`: row lock and revalidation pattern for seat capacity.
- `packages/features/flags/config.ts`, `packages/features/flags/repositories/PrismaFeatureRepository.ts`, and migrations `20260226000000_seed_sink_shortener_feature` and `20260212202500_add_signup_watchlist_review_feature`: global flag registry and seed conventions.
- `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`, `apps/web/modules/users/views/users-public-view.tsx`, `apps/web/modules/bookings/components/BookerWebWrapper.tsx`, and shared Booker code under `packages/features/bookings/Booker/`: profile, standard, embed, and booking UI integration points.
- `packages/emails/email-manager.ts`, `packages/emails/src/templates/`, and `packages/features/tasker/tasks/`: email dispatch and scheduled-task patterns.
- `.specify/memory/constitution.md`: unfilled template only; the repository-provided engineering rules are the operative design constraints.
