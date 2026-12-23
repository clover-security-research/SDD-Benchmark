# Research: Session Packs

## Decisions

### Feature organization and API boundary

- **Decision**: Put the pack domain model and services in a dedicated `packages/features/session-packs` package, persistence behind repositories, host operations in authenticated `viewer` tRPC procedures, and public offer/checkout/lookup/management operations in public procedures and existing web route groups.
- **Rationale**: The repository uses feature packages with service/repository separation and separate authenticated and public tRPC routers. The spec excludes developer platform integrations, so an API v2 contract is unnecessary.
- **Alternatives considered**: Put domain behavior directly in `apps/web` routes or add an API v2 resource. The first would couple business rules to the UI; the latter is outside v1 scope.

### Purchase payment lifecycle

- **Decision**: Model pack checkout and purchase activation independently from booking payments. Use a pack-specific checkout adapter/provider callback with idempotent pending-to-active transition. Manual sales create the same active purchase without checkout.
- **Rationale**: Existing `Payment` records require a booking relation and cascade with booking deletion. `handlePaymentSuccess` is booking-specific and changes booking paid/status state. Existing `IAbstractPaymentService` integrations are also booking-oriented, so a fake booking would create incorrect payment and cancellation semantics.
- **Alternatives considered**: Attach a pack purchase payment to a synthetic booking or reuse booking `Payment` rows. These would couple pack liability and refunds to unrelated booking lifecycle behavior. Extend the payment abstraction only where provider integration genuinely requires it; do not call booking success handlers for pack purchases.

### Session balance and concurrent redemption

- **Decision**: Store `remainingSessions` on the purchase as the transactional balance and append a ledger entry for each purchase, redemption, return, or host adjustment. In a database transaction, lock or conditionally update the purchase row, revalidate state/expiry/event/member/balance, write the ledger and redemption, and persist the booking. Use stable idempotency keys for provider callbacks and per-occurrence/per-seat redemption rows.
- **Rationale**: A purchase-row lock/conditional update serializes attempts to consume the last session, while the ledger preserves reconciliation history. Booking and ledger changes in one transaction prevent a committed booking without its debit or a debit without its booking.
- **Alternatives considered**: Recompute balance from unconstrained aggregate ledger reads only. Concurrent aggregate reads can both observe the same last session unless separately locked; using a transactional counter plus ledger makes the invariant explicit and queryable.

### Recurrence, seats, rescheduling, and cancellation

- **Decision**: Integrate debit at the booking persistence boundary. Treat each recurrence occurrence and each seat as a separately keyed unit. Validate and reserve the complete requested pack quantity before recurring creation, then commit successful occurrences or compensate failed work so balance and created bookings agree. Carry the existing redemption during reschedule; return it only after a successful cancellation transition.
- **Rationale**: `RegularBookingService` and `createBooking.ts` own normal booking validation and persistence. Reschedule replacement and original cancellation already share a transaction there. `RecurringBookingService` creates occurrences sequentially, and cancellation can update or remove booking records, so pack accounting must be coordinated with those paths and retain enough history independently.
- **Alternatives considered**: Debit after booking creation or rely on `Booking.paid`. Either risks overselling under concurrency or fails to distinguish pack-funded bookings from other paid bookings. Relying on soft deletion is incompatible with existing cancellation behavior.

### Durable redemption history

- **Decision**: Preserve redemption and ledger history independently of booking deletion; keep the booking UID as an audit reference and snapshot event/attendee/time fields required to display cancelled or past pack sessions.
- **Rationale**: Existing cancellation paths may delete a booking. A cascading foreign key would erase the session history needed for holder/host views and auditability.
- **Alternatives considered**: Cascade pack records with bookings or change all booking cancellation behavior to retain rows. Those approaches lose history or broaden the feature beyond its required integration points.

### Shared email identity and management links

- **Decision**: Normalize buyer/member emails consistently for matching. Generate a cryptographically random bearer token for each purchase management link, store only a keyed hash, and never include the raw token in logs or analytics. Public lookup returns only purchases related to the supplied email and requested event, with fields necessary for pack selection.
- **Rationale**: The spec explicitly treats email as sufficient for booking eligibility and a management link as bearer authorization. The repository's Stripe verification token service demonstrates random token generation and hashed storage. Restricting lookup output and preserving covered event verification behavior limits unnecessary disclosure.
- **Alternatives considered**: Require a Cal.diy account, redemption code, or member email invitation. Each conflicts with v1 requirements. Storing the raw token would increase impact if purchase rows are exposed.

### Cross-practitioner eligibility

- **Decision**: Store explicit offer-to-event-type relations and validate each selected type is public and eligible at offer write, public display, booking lookup, and redemption. Resolve current offer eligibility at redemption so edits immediately affect existing purchases; snapshot purchase quantity and expiry at activation.
- **Rationale**: The feature spans practitioners and the spec requires owner profile visibility to control eligibility while offer edits affect current entitlements.
- **Alternatives considered**: Store eligibility as a denormalized JSON list or snapshot event eligibility onto each purchase. JSON is harder to validate/index and purchase snapshots conflict with the specified live eligibility rule.

### Global beta gate

- **Decision**: Add `session-packs` to typed `AppFlags` and seed a `Feature` row disabled by default. Enforce the flag in server services/procedures and public pages; expose it to UI only for rendering.
- **Rationale**: The repository has global admin-managed feature flags; `Feature.enabled` defaults false, and flag administration/cache invalidation already exist. A seeded RELEASE flag is the supported instance-wide control.
- **Alternatives considered**: Add a pack-specific settings table or rely on hiding navigation. The former duplicates flag infrastructure; the latter does not prevent direct public/API requests.

### Reminders and notifications

- **Decision**: Trigger purchase confirmation idempotently on activation, include pack context in booking notifications through existing booking communication orchestration, and run a daily scheduled task for one-session and seven-day expiry notices. Persist per-purchase notification sent timestamps or unique notification records to deduplicate retries.
- **Rationale**: The repository already has tasker and cron infrastructure; durable deduplication is needed because reminders and provider callbacks can retry.
- **Alternatives considered**: Send reminders only when clients open the management page or rely on an in-memory scheduler. Neither guarantees delivery on time or across restarts.

## Repository Findings

- `packages/features/bookings/lib/service/RegularBookingService.ts` orchestrates regular booking validation, payment and persistence.
- `packages/features/bookings/lib/handleNewBooking/createBooking.ts` transacts replacement booking creation with original cancellation during rescheduling.
- `packages/features/bookings/lib/service/RecurringBookingService.ts` creates recurring occurrences sequentially, so pack-series accounting must handle partial failures.
- `packages/features/bookings/lib/handleCancelBooking.ts` contains cancellation state changes, including recurring cancellation behavior; pack return must be idempotent and linked to a successful transition.
- `packages/prisma/schema.prisma` defines `Booking`, `BookingSeat`, `Payment`, `Feature`, and `PaymentOption`. A pack purchase must not be represented as a booking payment because `Payment.bookingId` is required.
- `packages/features/flags/config.ts`, `PrismaFeatureRepository`, and the admin toggle procedure provide the global flag path. `Feature.enabled` is false by default.
- `packages/app-store/stripepayment/lib/VerificationTokenService.ts` is a reference for raw random bearer token generation and hashed-at-rest storage.
- `packages/app-store/_utils/payments/handlePaymentSuccess.ts` is booking-specific; pack activation needs its own provider callback state transition.
- `packages/i18n/locales/en/common.json` is the required location for English UI strings.
