# Research: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each item lists the decision, the rationale, the alternatives considered, and what was actually verified in the repository. Items marked **VERIFY** are decisions whose assumptions must be confirmed in code before the related PR is merged.

## R-1: Atomic session consumption (FR-021, FR-022, SC-003)

**Decision**: Consume a session with one conditional statement on the purchase row:

```sql
UPDATE "SessionPackPurchase"
SET "sessionsUsed" = "sessionsUsed" + 1, "updatedAt" = now()
WHERE id = $1
  AND status = 'ACTIVE'
  AND ("expiresAt" IS NULL OR "expiresAt" > now())
  AND "sessionsUsed" < "sessionsTotal"
RETURNING id, "sessionsUsed", "sessionsTotal";
```

Zero rows updated means refusal with "This pack can't be used for this booking." Covered-event-type and email checks happen before the update, and the same check is also made in the row-level `WHERE`-independent eligibility function so the UI message stays consistent. The `CHECK ("sessionsUsed" <= "sessionsTotal")` constraint in the database is a last line of defence.

**Rationale**: A single statement is atomic under PostgreSQL's default READ COMMITTED isolation because the row is locked by the `UPDATE` and the predicate is re-evaluated on the locked row. No application-level lock or transaction retry loop is needed. It also gives SC-003 directly: at most one of two concurrent last-session requests matches the predicate.

**Alternatives considered**:
- `SELECT ... FOR UPDATE` in an interactive transaction: correct, but holds a row lock across application code and needs a retry policy; more failure modes.
- Optimistic version column with retry: correct but needs retry logic in every caller.
- Counting redemptions instead of a counter: a count-then-insert race needs a unique constraint or locking; the counter approach is simpler to reason about and to audit.

**Verified**: The repo uses Prisma with raw SQL elsewhere (for example `$executeRaw` in repositories). **VERIFY** during the PR 2 spike that the Prisma client's `$queryRaw` returns the `RETURNING` row in this Prisma version, and add an integration test (two concurrent requests, last session) that fails on a non-atomic implementation.

## R-2: Checkout for a pack purchase in an existing payment app (FR-008, FR-009, FR-010)

**Decision**: Start checkout through the payment app's existing credentials and currency handling, with a booking-less amount. Store the external payment identifier on `SessionPackPurchase.externalPaymentId` (unique). Activate the purchase only from a verified payment-confirmed callback for that identifier.

**Rationale**: The `Payment` table requires `bookingId` (verified in `packages/prisma/schema.prisma`, `model Payment`), so reusing it would mean making a column optional and touching every payment flow, which violates FR-047. Payment apps already own credentials (`packages/app-store/<app>/lib/PaymentService.ts`), so reusing them keeps the spec's "owner's existing payment app credentials" requirement.

**Alternatives considered**:
- Create a placeholder booking to carry the payment: rejected because it would create phantom bookings and break FR-037 reporting.
- Make `Payment.bookingId` optional: rejected for the FR-047 reason above.
- Build a new payment integration: rejected by spec assumption "no new payment app integration is required".

**VERIFY before the checkout PR merges**:
- The current `PaymentService` interface in each payment app (`stripepayment`, `paypal`, `alby`, `hitpay`, `btcpayserver`) takes a booking-linked `Payment` input. Confirm which of them can create a checkout from an amount, currency, and metadata without a booking. If one cannot, the plan needs a small per-app adapter in `packages/app-store/<app>/lib/`, and that app is marked as out of scope for packs until it has one.
- The success callback handler for each app is located and its idempotency keys are identified. FR-011 (repeat or late confirmations) depends on this. Confirmation must be keyed on the payment identifier, and the purchase activation must be a conditional update (`WHERE status = 'PENDING'`).

## R-3: Email lookup for the "Your sessions" panel (FR-016 to FR-018, SC-005)

**Decision**: The lookup is keyed on a normalised email (`trim` + `toLowerCase`), matching either `SessionPackPurchase.buyerEmailNormalized` or `SessionPackMember.emailNormalized`. The query is limited to purchases whose pack covers the event type, has status `ACTIVE`, and is not expired. It returns at most 20 purchases ordered by covering first, then `expiresAt ASC`. The response contains no booking, manage or access links, and nothing for non-matching emails (a non-match returns an empty array with the same shape and timing as a match, as far as practical).

**Rationale**: The spec and its Assumptions already fix the no-links rule (because the lookup is keyed only by email, anyone who knows the address could otherwise reach bookings). Normalised columns make the index simple and make FR-036's case-insensitive rule enforced in one place.

**Alternatives considered**:
- Matching with `LOWER(email)` at query time: works, but cannot use a plain index without a functional index; storing the normalised value is simpler.
- Returning booking links: rejected, matches Assumptions and spec.

**Abuse control**: The panel procedure is rate-limited using the existing rate limiting used by the booking form (spec Dependencies). **VERIFY** the limiter's key (IP or session) and reuse it rather than adding a new one.

## R-4: Where the booking pipeline changes (FR-023, FR-024, FR-027, FR-029, FR-032)

**Decision**: Add a pack step to the existing pipeline in `packages/features/bookings/lib/`:

1. Validation: the booking request may carry an optional `sessionPackPurchaseId`. When present, `SessionPackBookingService.assertEligible` runs before the booking is created (it does not replace existing validation, so booking limits, minimum notice, email verification and confirmation rules still apply, FR-023).
2. Consumption: after the booking row is created, `SessionPackBookingService.consume` runs the R-1 statement and creates a `SessionPackRedemption` linked to the booking. It is wrapped so that failure is logged and flagged (FR-024), and the booking is not failed.
3. Paid flag: the booking is created with `paid = true` and `metadata.sessionPackPurchaseId` (see contract booking-metadata-and-webhooks), with no `Payment` row.
4. Seats: consumption is per seat, all-or-nothing, executed as one statement with `sessionsUsed + seats` and `sessionsUsed + seats <= sessionsTotal`. A failure refuses the whole booking before creation (FR-025, spec edge case "Seated events").
5. Recurring: `create-recurring-booking.ts` caps occurrences at the balance before creation (FR-027). Each occurrence consumes one session in its own statement.

**Rationale**: Consumption after creation (with a flagged compensating path) follows FR-024 and SC-007, which say a booking must not fail because of pack bookkeeping. Eligibility before creation is needed for FR-021's refusal. The two-step design matches the spec's wording exactly.

**Trade-off**: A window exists between creation and consumption. Two requests can both pass eligibility and then one fails consumption. The spec accepts this by requiring that the booking be kept and the balance corrected or flagged (FR-024). The concurrency test (SC-003) must therefore be run against the consumption step and must show that the balance never goes negative. **VERIFY**: the R-1 predicate guarantees that consumption, not eligibility, is the authority. For the last-session race, the second request's booking must be the one that is flagged, not two sessions consumed.

**Alternative considered**: Consuming before creation inside one transaction. Rejected because the booking pipeline is not one transaction today and changing that is out of scope (spec: "existing booking pipeline" is a dependency, not something to rewrite).

**VERIFY**: whether `RegularBookingService` and `RecurringBookingService` already have a single transaction boundary around booking creation. If they do, consumption can join it and the flag path becomes unnecessary for the normal case. Record the answer in research.md before PR 5.

## R-5: Cancel, reschedule and request-reschedule (FR-028 to FR-032)

**Decision**: Model a return as a `SessionPackRedemption` status change `USED -> RETURNED` (a single conditional `UPDATE ... WHERE status = 'USED'`), which makes the return exactly-once per redemption (FR-032). Hook it into:
- `handleCancelBooking.ts` (client and host cancel, before start time, FR-028).
- The request-reschedule handler in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` (FR-030).
- The reschedule path (FR-029). The old redemption is marked `RETURNED` with `carriedOver = true` and a new redemption is created on the new booking in one step, so the balance is unchanged. The new booking's `fromReschedule` links to the original.

Paths that cancel a booking without going through those entry points (seat cancellation in `handleSeats/cancel/cancelAttendeeSeat.ts`, calendar sync, or the booking repository's own cancel method) are each listed in the tasks as a required hook. This satisfies FR-032's "every path, including paths not yet known", because a single `returnForBooking(bookingId)` function is idempotent: calling it twice is harmless.

**Rationale**: Making the return idempotent at the redemption row is simpler and more robust than trying to enumerate every caller.

**VERIFY**: the complete list of cancel entry points by searching for booking status writes to `CANCELLED` and `REJECTED` (initial scan found `handleCancelBooking.ts`, `BookingRepository.ts`, `cancelAttendeeSeat.ts`, `CalendarSyncService.ts`).

## R-6: Closed or archived purchases and packs (FR-031, FR-002, spec edge cases)

**Decision**:
- Closing a purchase sets `status = 'CLOSED'`, blocks new consumption (the R-1 predicate already requires `ACTIVE`), and does not touch existing bookings or redemptions (FR-031).
- A booking cancelled after closure still returns its session to the closed purchase's record (spec edge case). The return statement therefore does not require `ACTIVE`, only that the redemption is `USED`. This is the one place where the status predicate differs.
- Archiving a pack sets `archivedAt`. Delete is allowed only when there are no purchases (FR-002).

## R-7: Audit trail (FR-039)

**Decision**: A dedicated `SessionPackAuditEntry` table: `id` (uuid), `purchaseId`, `bookingUid` (nullable, plain string, mirrors the booking-audit convention), `action` (enum: PURCHASED, REDEEMED, RETURNED, CARRIED_OVER, ADJUSTED, CLOSED, MANUAL_RECORDED), `actorType` and `actorId`, `sessionsUsedBefore`, `sessionsUsedAfter`, `note`, `createdAt`.

**Rationale**: `BookingAudit` is keyed on `bookingUid` and records booking actions, but several pack events have no booking. The `makeActor`/actor-type convention from `packages/features/booking-audit` is reused for the actor fields so the vocabulary matches (USER, GUEST, SYSTEM).

**Alternatives considered**: Extending `BookingAudit` for pack events. Rejected because purchase-level events have no `bookingUid` and forcing them in distorts the model (recorded in plan Complexity Tracking).

## R-8: Feature flag (FR-045)

**Decision**: Seed `session-packs` in the `Feature` table with `enabled = false`, `type = 'OPERATIONAL'` (per `data-prisma-feature-flags`), via a migration using `ON CONFLICT ("slug") DO NOTHING`. Gate every entry point (tRPC procedures, the "Packs" nav item, the Packs tab on the public profile, booking-form panel, and booking-pipeline hooks) with `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`. For "every user with an installed payment app sees Packs" (FR-045), the nav check also requires a connected payment app, using the existing `getConnectedApps` helper in `packages/app-store/_utils/getConnectedApps.ts`.

**Rationale**: `FeaturesRepository` exposes `checkIfFeatureIsEnabledGlobally` (verified in `packages/features/flags/features.repository.interface.ts`). The global check is correct for a beta flag with no per-user setting (spec Assumptions: "There is no per-user setting").

**Verified**: The flag interface and the `Feature` model exist (verified in `packages/prisma/schema.prisma`, `model Feature`).

## R-9: Scheduled reminders (FR-043, FR-044, spec "Pending purchases after 7 days")

**Decision**: One Trigger.dev scheduled task (`schedules.task`) following `patterns-trigger-dev.md`: `SessionPackTaskService` runs daily, finds purchases with `expiresAt` within 7 days and sessions left and no `expiringEmailSentAt`, sends the email, and stamps the timestamp. The "running low" email is sent inline from the consume path on the transition to one session left (when `sessionsTotal - sessionsUsed` becomes 1), guarded by `runningLowEmailSentAt` so it is sent once. A second daily task removes `PENDING` purchases older than 7 days from host lists (spec Assumption) using a flag, not deletion, so audit history is kept.

**Rationale**: Time-based emails need a scheduler, and Trigger.dev is already the async runner (`ENABLE_ASYNC_TASKER`). The `*SentAt` timestamps make the emails idempotent, which satisfies "one" email in FR-043 and FR-044.

**Alternatives considered**:
- Existing `apps/web/app/api/cron` routes: workable, but the Trigger.dev pattern is the documented way to add a scheduled task and gives retries and concurrency control. **VERIFY** the cron routes are not already used for a similar sweep before choosing this.

## R-10: Member rules (FR-033 to FR-036)

**Decision**: Members are `SessionPackMember` rows with `emailNormalized`, a unique constraint on `(purchaseId, emailNormalized)`, and a service check that rejects the buyer's email and enforces five members. Member management is authorised by the manage code holder (the bearer secret, Assumption), not by member status, so members cannot manage membership (FR-034).

**Rationale**: The unique constraint makes duplicate refusal (spec edge case) reliable even under concurrency.

## R-11: Manage code (FR-013)

**Decision**: `manageCode` is a random value from a CSPRNG with at least 128 bits of entropy, encoded base64url (about 22 characters, above the 16-character minimum). Only a SHA-256 hash is stored, and the plain value is shown once to the buyer in the purchase email and the confirmation screen. Lookup is by hash.

**Rationale**: Storing a hash means a database read does not expose live manage links. This is a stricter choice than the spec requires and is recorded here so it can be reversed.

**VERIFY**: this is consistent with how the repo generates other bearer tokens (for example booking `uid` and verification tokens). Reuse an existing token helper if one exists.

## R-12: Currency and price (spec Assumptions)

**Decision**: Price is stored as an integer in the smallest currency unit (`priceAmount Int`, `currency String` in ISO 4217). Validation requires `priceAmount > 0`. The payment app receives the same integer. No tax, no coupon, no proration.

**Rationale**: Matches how `Payment.amount` is stored (an `Int` in the smallest unit), so the payment app code path is reused.

## Resolved NEEDS CLARIFICATION items

All Technical Context fields are filled from the repository. The remaining open items are the **VERIFY** markers above. None of them changes the design; each one changes a detail of an implementation step, and each is a required check in the task list.

## Decisions to confirm before implementation

1. Schema change approval (CLAUDE.md "Ask first"): required before any `schema.prisma` edit.
2. Multi-package change approval (CLAUDE.md "Ask first"): required before implementation starts.
3. Whether the spec's two deviations (no booking links in the panel; members cannot manage membership) are confirmed (already flagged in spec Assumptions).
4. R-2 payment-app coverage: which payment apps support booking-less checkout in v1. Apps that do not should be excluded from pack setup, and the exclusion recorded in the spec.

## Verification Results (implementation run)

Recorded by `/speckit-implement`. Each result comes from reading the repository. Nothing here was run against a live PostgreSQL database.

- **R-1 (conditional UPDATE ... RETURNING)**: Raw `$queryRaw` is already used with result rows in `packages/features/users/repositories/UserRepository.ts` and `packages/features/bookings/repositories/BookingRepository.ts`, so the pattern works in this Prisma version. Consumption is implemented as one conditional statement, in a transaction with the redemption insert (`PrismaSessionPackRedemptionRepository.consumeAndRecord`). **Still required:** the concurrent last-session integration test (T048) against a real database.
- **R-2 (booking-less checkout)**: Not supported by any in-scope payment app. Each `PaymentService.create` takes `bookingId` and writes a `Payment` row keyed to it: `stripepayment`, `paypal`, `alby`, `hitpay` (`PaymentService.ts` line ~48, reads `booking.findUnique`), `btcpayserver`. **Result:** all five apps fail the check, so v1 pack checkout has no provider. The spec Assumptions must say so before checkout is built.
- **R-3 (limiter key)**: The shared helper is `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts`, wraps `rateLimiter()` from `packages/lib/rateLimit.ts`). The booking form's exact identifier was not located by grep, so the panel procedure must choose its identifier when the router is written.
- **R-11 (token helper)**: No existing helper for manage codes was found. Booking `uid` and verification tokens use `packages/lib/crypto.ts` and `packages/features/auth/lib/verifyCodeUnAuthenticated.ts`. `packages/features/session-packs/lib/manageCode.ts` is a new helper that uses `node:crypto` (16 random bytes, SHA-256 hash stored).
- **R-4 (transaction)**: `packages/features/bookings/lib/handleNewBooking/createBooking.ts` wraps the booking update and create in `prisma.$transaction` (line ~139). `RecurringBookingService` has no transaction of its own. The plan keeps consumption after creation (FR-024). Joining the transaction is a later option, not implemented.
- **R-5 (cancel writes)**: The loose search found `handleCancelBooking.ts`, `BookingRepository.ts`, `cancelAttendeeSeat.ts`, `CalendarSyncService.ts`, `requestReschedule.handler.ts`, and others. The complete list was not checked, so T007 stays open.
- **R-8 (flag)**: `FeaturesRepository.checkIfFeatureIsEnabledGlobally` takes a key typed as `keyof AppFlags`. `"session-packs"` was added to `packages/features/flags/config.ts`.
- **R-9 (cron sweeps)**: Existing routes under `apps/web/app/api/cron/` are `bookingReminder`, `calendar-subscriptions`, `calendar-subscriptions-cleanup`, `changeTimeZone`, `selected-calendars`, `syncAppMeta`, `webhookTriggers`. None sweeps session packs, so a new Tasker-based sweep is appropriate.
- **T008 (metadata passthrough)**: `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` (line ~99) passes `dto.metadata` through. No allow-list was found, so `metadata.sessionPackPurchaseUuid` needs no factory change.
