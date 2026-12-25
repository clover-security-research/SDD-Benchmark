# Research: Session Packs

**Feature**: 001-session-packs | **Date**: 2026-12-24

Each entry records a decision, the rationale, and the alternatives considered. Facts about the codebase were checked against the files named. Items marked **spike** need code work to confirm before the PR that depends on them.

## Baseline

Recorded before any feature change (T001). Environment: Node v22.20.0, Yarn 4.12.0 (from `packageManager`), clean worktree at the commit before `001-session-packs` code.

- `yarn install`: completed (a first attempt failed on a stale `node_modules/@calcom/docs` symlink from a parallel install; a clean rerun succeeded).
- `yarn prisma generate`: exit 0.
- `yarn type-check:ci --force`: exit 0, 0 `error TS` lines (about 2 minutes).
- No pre-existing failures to separate from new ones.

## Spike outcomes (T004, T005)

### R-4 outcome: claim inside the booking transaction

Read `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. The booking insert already runs in `prisma.$transaction(async (tx) => { ... tx.booking.create(...) })` (around line 139), and `RegularBookingService` calls that function. `RegularBookingService.ts` and `RecurringBookingService.ts` have no `$transaction` of their own.

**Decision**: add an optional `afterCreate(tx, bookingId)` hook to `createBooking`. The pack claim (`SessionPackClaimService.claim`) runs inside that same transaction, after `tx.booking.create`. A refused claim throws, which rolls back the booking insert, so a failed claim leaves no booking and no consumed session.

**Recurring**: `RecurringBookingService` calls `regularBookingService.createBooking` once per occurrence, each in its own transaction. Each occurrence claims one session inside its own transaction. The occurrence count is capped at `sessionsLeft` before any booking is created (FR-021). If an occurrence fails after earlier ones succeeded, the earlier bookings stand, which matches how recurring bookings already fail today. This is a deliberate v1 limit, and it is recorded here so it is not discovered later.

### R-2 outcome: payment checkout without a booking

Read `packages/app-store/stripepayment/lib/PaymentService.ts`, `packages/app-store/paypal/lib/PaymentService.ts`, `packages/app-store/_utils/payments/handlePaymentSuccess.ts`, and the webhook routes of paypal, alby, hitpay and btcpayserver.

Findings:
1. Stripe `create(payment, bookingId, ...)` creates the PaymentIntent with booking metadata and then writes a `Payment` row with `booking: { connect: { id: bookingId } }`. PayPal `create` has the same shape. Neither can create a checkout without a booking.
2. Stripe's webhook is not in the tree: `packages/app-store/stripepayment/api/index.ts` has `// TODO: Figure out how to handle webhook endpoints from App Store` and does not export `webhook`. Booking payments on Stripe are therefore not confirmed by a webhook in this repository.
3. PayPal, Alby, HitPay and BTCPay webhooks look up a `Payment` row by external id (`prisma.payment.findFirst`) and call `handlePaymentSuccess({ paymentId, bookingId, ... })`. That function requires a booking.

**Decision for v1**:
- Do not reuse `Payment` or `PaymentService.create` for packs (confirmed: `Payment.bookingId` is required).
- Add a pack-specific checkout port (`SessionPackCheckoutGateway`) with the purchase's `publicId` as the reference in provider metadata. Provider adapters are not written in this run. Without a Stripe webhook in the tree, a purchase cannot reach ACTIVE from a real payment in v1.
- Manual purchases (`addManual`, FR-011) are the only path that reaches ACTIVE without a provider. `confirmPayment(paymentExternalId)` stays idempotent, and the webhook routing (T064, T065) is deferred until a pack checkout adapter exists.
- v1 app list (proposed, not verified end to end): PayPal and Stripe are the targets. Alby, HitPay and BTCPay are excluded from packs.

**Status**: Decided for the implementation in this run. Online checkout (T061 `startCheckout` provider call, T064, T065, T071) is **not complete** and is reported as open.

## Gate decision (D-6)

The operator instruction for this run says the questions are not answered by anyone and the agent makes the decision. That instruction covers the schema confirmation in D-6, so the schema tasks (T006 to T010) are run in this run. Recorded here so the decision is visible.

## R-1: Where the session claim happens

**Decision**: Claim sessions inside the booking creation path, in the same database transaction as the booking insert, with one conditional UPDATE per purchase:

```sql
UPDATE "SessionPackPurchase"
SET "sessionsUsed" = "sessionsUsed" + :n
WHERE id = :purchaseId
  AND status = 'ACTIVE'
  AND ("expiresAt" IS NULL OR "expiresAt" > now())
  AND "sessionsUsed" + :n <= "sessionsTotal"
RETURNING id;
```

Zero rows returned means the booking is refused with "This pack can't be used for this booking." (FR-017, FR-019).

**Rationale**: Postgres row locks serialise two concurrent UPDATEs on the same row, so the second one re-checks the condition after the first commits. A check-then-update in application code would race. The claim must be part of the booking transaction so that a refused or failed booking does not leave a session consumed. CHECK constraints `0 <= sessionsUsed <= sessionsTotal` are a backstop.

**Alternatives considered**:
- *Claim after booking creation* (the PRD's approach). Rejected: two concurrent bookings can both pass the check and overdraw the last session. The spec calls this out in the Assumptions section.
- *Application-level lock (advisory lock or `SELECT ... FOR UPDATE` then update)*. Works, but needs one more round trip and an extra code path. The conditional UPDATE is one statement and the same guarantee.
- *Optimistic version column with retry*. Adds retry logic to a path where the conditional UPDATE already expresses the rule.

**Dependency**: R-4 confirms whether the booking path already runs in a transaction. If it does not, the claim runs first in its own transaction and is released by a compensating UPDATE if booking creation then fails.

## R-2: Pack checkout and payment confirmation without a booking (**spike**)

**Decision**: Use the host's existing payment app connection through the payment-app service interface (`IAbstractPaymentService`, created by `BuildPaymentService` in each app, see `packages/features/bookings/lib/handlePayment.ts` and `packages/app-store/payment.services.generated.ts`). Purchases are tracked in `SessionPackPurchase` with the provider's external reference stored in `paymentExternalId`. The provider webhook is routed to the pack purchase when the external reference belongs to a pack purchase.

**Rationale**: The spec requires reuse of the host's payment app (FR-008). The payment table is keyed by booking, so it cannot record a purchase that has no booking (`Payment.bookingId Int` is required in `packages/prisma/schema.prisma`).

**Open questions for the spike**:
1. Can the Stripe and PayPal checkout creators be called with an amount, currency and metadata but no `Booking`? Read `packages/app-store/stripepayment` and `packages/app-store/paypal` checkout code paths.
2. How do the payment-app webhooks resolve the `Payment` row they update? The pack path must hook in without changing the existing booking path.
3. Which apps are in scope for v1? The spec says "a payment app the host has installed". Proposed: Stripe and PayPal first; Alby, HitPay and BTCPay disabled for packs until verified.

**Alternatives considered**:
- *Create a hidden placeholder booking per purchase so `Payment` can be reused.* Rejected: it would show up in Bookings, reporting and availability.
- *Build a new payment integration for packs.* Rejected: FR-008 requires the existing connection, and duplicating provider code is exactly what the repo's app-store layout avoids.

**Status**: Open. PR 4 cannot start until this spike returns a decision.

## R-3: Email verification for the Your sessions panel

**Decision**: Reuse `verifyCodeUnAuthenticated` (`packages/features/auth/lib/verifyCodeUnAuthenticated.ts`). It is stateless TOTP keyed by the email and `CALENDSO_ENCRYPTION_KEY`, with a 900-second step and the `core` rate limit.

Flow:
- If the covered event type has `requiresBookerEmailVerification` (checked by `checkIfUserEmailVerificationRequired`), the form's existing verification gates the email. The panel then appears with the verified email.
- Otherwise the panel calls a public procedure that sends a one-time code with the existing `VerifyEmailByCode` template (`packages/emails/src/templates/VerifyEmailByCode.tsx`). Entering the code verifies the email.
- Every pack lookup and every pack booking re-checks the code, since the code is stateless and the TOTP window is 15 minutes.

**Rationale**: FR-010 requires reuse where it exists. Re-checking on each call matches the existing `bookingCreateBodySchema.verificationCode` behaviour, so no new session store is needed.

**Alternatives considered**:
- *Server-side verified session cookie.* More state and a new cookie scope for embeds. Rejected for this release.
- *Let the panel show a count only before verification.* The spec says no pack detail at all before verification (SC-004), so this is also rejected.

## R-4: Booking transaction boundary (**spike**)

**Decision**: Decide after reading `packages/features/bookings/lib/service/RegularBookingService.ts` (2,692 lines) and `RecurringBookingService.ts`. Look for `$transaction` usage around booking creation. The claim is placed inside that transaction when one exists (R-1). Otherwise the claim runs first with a compensating release.

**Status**: Open. Read the booking write path in PR 5 before writing the claim code.

## R-5: Where the pack branch hooks into booking creation

**Decision**: Add a pack branch beside the existing payment branch in `RegularBookingService`. When a valid pack is selected:
- `paymentAppData` is treated as price 0, so the payment step is skipped.
- The booking is written with `paid = true`. No `Payment` row is created (FR-018).
- The pack session use is recorded in `SessionPackSessionUse` after the claim.

Existing rules still run: requires confirmation, limits, minimum notice, booker verification and seats (FR-018). The `paid` and `payment` fields already exist (`packages/prisma/schema.prisma`, `Booking`), so no Booking column is added.

**Rationale**: The existing flag `paid` already exists and is respected by confirmation and cancellation code. Reusing it avoids a second source of truth.

**Alternatives considered**:
- *A separate booking service for pack bookings.* Rejected: it would duplicate limits, confirmation and seats logic.

## R-6: Notifications and audit after the booking

**Decision**: Use the Tasker pattern (`agents/rules/patterns-trigger-dev.md`). The async tasker dispatches to Trigger.dev when `ENABLE_ASYNC_TASKER` is on, and otherwise runs the same service inline. Two flows:
- *Immediate* (purchase confirmed, "Paid with pack" email): dispatched after the booking or purchase transaction commits.
- *Scheduled* (low balance at one session, expiry seven days ahead): a `schedules.task` run that scans purchases with an index on `(status, expiresAt)`.

Audit writes are best-effort and logged. A failure never fails an accepted booking (FR-039).

**Rationale**: Matches the calendars and webhooks tasker layouts already in the repo.

**Alternatives considered**:
- *Send emails inline in the booking request.* Rejected: a slow SMTP call would delay the client's confirmation and risk FR-039.
- *Reuse `booking-audit` for pack events.* Its model is booking-scoped and cannot represent purchase balances. A separate `SessionPackAuditEntry` table is used.

## R-7: Feature flag

**Decision**: Insert a row into `"Feature"` with slug `session-packs`, `enabled = false`, `type = OPERATIONAL`, and a description, using `ON CONFLICT DO NOTHING` (`agents/rules/data-prisma-feature-flags.md`). Check it with `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`.

**Rationale**: FR-040 requires an instance-level flag. Global check is what the spec describes ("switched on per instance").

**Alternatives considered**:
- *Environment variable.* Not visible in the admin feature UI and not checked the same way as other flags.

## R-8: Manage link secret

**Decision**: The manage link carries a random token of at least 32 bytes (base64url), stored hashed (SHA-256) in `SessionPackPurchase.manageTokenHash`. Lookup compares hashes. The token is shown once in the buyer's email and is never sent to anyone else (FR-013).

**Rationale**: The spec treats the link as a bearer secret. Storing only a hash limits damage from a database read.

**Alternatives considered**:
- *Plain token in the database, like other `VerificationToken` rows.* Rejected: a read-only database leak would expose every manage link.

## R-9: Member identity and email normalisation

**Decision**: Emails are stored lowercased and trimmed (`normalizeEmail`), and compared as equal values, which gives the case-insensitive matching the spec requires. Members are identified by email only (no user account). Unique index on `(purchaseId, emailLower)`.

**Alternatives considered**:
- *Case-insensitive index with `lower()`.* Works but is easy to bypass in new query code. Normalising on write is simpler.

## R-10: Date handling

**Decision**: Expiry is computed as `purchasedAt + validityDays` using native `Date` or `date-fns` (`agents/rules/performance-dayjs-usage.md`). No Day.js in the claim path.

## Summary of open items

| ID | Item | Blocks |
|----|------|--------|
| R-2 | Payment app checkout and webhook without a booking | PR 4 |
| R-4 | Booking transaction boundary | PR 5 |
