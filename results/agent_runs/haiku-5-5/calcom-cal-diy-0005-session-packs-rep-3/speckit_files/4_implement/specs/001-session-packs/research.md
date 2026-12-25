# Research: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file records the decisions taken during planning (D-n) and the technical questions that need a spike before or during implementation (R-n). Nobody was available to answer questions, so each choice below was made by the planner and is recorded here so it can be reviewed and redirected.

## Decisions

### D-1: Governing rules when the constitution is a template

- **Decision**: Use the repository's `CLAUDE.md` and `agents/rules/` as the gates in plan.md. Do not invent principles in `.specify/memory/constitution.md`.
- **Rationale**: The constitution file still contains only placeholders (`[PRINCIPLE_1_NAME]` and so on). Filling it is a separate step (`/speckit-constitution`) and was not asked for here. The repository rules are concrete and already enforced by CI.
- **Alternatives considered**: Writing a constitution from the repository rules inside this step. Rejected because it changes a shared project document outside this step's scope.

### D-2: Session claim is a conditional atomic update inside the booking transaction

- **Decision**: Claim a session with one conditional update, `UPDATE "SessionPack..." SET sessionsUsed = sessionsUsed + 1 WHERE id = ? AND status = 'ACTIVE' AND (expiresAt IS NULL OR expiresAt > now()) AND sessionsUsed < sessionsSold`, and create the `SessionPackSessionUse` row (status `USED`) in the same `prisma.$transaction` as the booking row. A booking that fails for any reason rolls back the claim.
- **Rationale**: PostgreSQL takes a row lock on the updated row, so two concurrent claims for the last session serialize. The counter can never exceed the sold count. Doing the usage record in the same transaction avoids the case where a booking exists but its session is not recorded (the spec permits a later write, but a single transaction is simpler and removes the reconciliation path). This resolves the deviation flagged in spec Assumptions (FR-018) and keeps FR-013 and SC-003 as hard guarantees.
- **Alternatives considered**: (a) Claim after booking creation, as the PRD says. Rejected: it allows sales above the sold count in a race, and conflicts with FR-013. (b) `SELECT ... FOR UPDATE` on the purchase row, the pattern in `handleSeats/create/createNewSeat.ts`. Also valid, and kept as a fallback if the conditional update does not work with the Prisma version pinned here. The conditional update is preferred because it needs one round trip and no explicit lock. (c) A separate reservation table. Rejected as unnecessary complexity.
- **Verification**: Spike R-1 (concurrency test) runs 50 concurrent claims for the last session against a real PostgreSQL and asserts exactly one success.

### D-3: Lookup discloses only what is needed to choose a pack

- **Decision**: The lookup endpoint returns, per matching purchase: `publicId`, pack title, host name, sessions left, expiry, and whether it covers the requested event type. It does not return upcoming sessions, booking links or member lists. Those appear only on the manage page.
- **Rationale**: Spec FR-015 and the Assumptions section. SC-005 requires no pack details for unrelated emails.
- **Alternatives considered**: Following the PRD and returning upcoming sessions. Rejected because it exposes a person's schedule to anyone who knows their email.
- **Residual risk**: Anyone who knows a buyer's email can book a covered event type with it and consume a session. This is accepted in the spec. Mitigations (not in v1): purchase limit per email (FR-002), and host-visible booking records in the Holders view (FR-031).

### D-4: Manage code is stored as a hash

- **Decision**: Generate the manage code with `crypto.randomBytes(24)` encoded as base64url (32 characters, above the 16-character minimum in FR-012). Store only a SHA-256 hash in `SessionPackPurchase.manageCodeHash` (unique). The plain code is shown only in the buyer's email and the manage URL.
- **Rationale**: FR-038 says the link is a secret. A hash means a database read does not reveal working manage links.
- **Alternatives considered**: Storing the plain code, as the existing booking `uid` is stored. Rejected because the manage code grants member-management rights and is more sensitive than a booking uid.

### D-5: Schema approval is an open gate

- **Decision**: Plan the schema in data-model.md. Do not edit `packages/prisma/schema.prisma` or create migrations until the user approves, because `CLAUDE.md` lists schema changes under "Ask first".
- **Rationale**: The rule is explicit. The plan is complete without the approval, so review can happen first.
- **Alternatives considered**: Making the schema change now. Rejected because the rule requires approval and nobody was available to give it during this step.

### D-6: Purchase-confirmation emails and running-low/expiring jobs use the Tasker pattern

- **Decision**: Use the Tasker layers from `patterns-trigger-dev` under `packages/features/session-packs/lib/tasker/`. A `schedules.task` runs daily for expiring packs (7 days before expiry) and a `schemaTask` runs after each claim that leaves 1 session (running-low). Both have a sync fallback when `ENABLE_ASYNC_TASKER` is `"false"`.
- **Rationale**: Emails are not on the critical path of booking or checkout. Reusing the calendars and webhooks Tasker layout keeps one pattern.
- **Alternatives considered**: Inline sends. Rejected for latency and for coupling booking success to email delivery.

### D-7: Public purchase identifier separate from internal id and manage code

- **Decision**: Each purchase has a `publicId` (random 16-character string, unique). The booking form sends `publicId` as `sessionPackPurchaseId`. The server re-checks that the booking email is the buyer's or a member's email before claiming.
- **Rationale**: Internal sequential ids must not be guessable or exposed. The manage code is a secret and must not go into the booking form. The re-check means the `publicId` alone grants nothing.
- **Alternatives considered**: Using the internal integer id. Rejected: it is enumerable, and the lookup would hand out ids.

### D-8: Email matching is case-insensitive via a normalized column

- **Decision**: Store `emailNormalized` (trimmed, lowercased) on purchases and members, with an index on it. Matching uses `emailNormalized` only. The display email keeps the buyer's original casing.
- **Rationale**: FR-033 and the "Anna@Example.com" edge case. An expression index on `lower(email)` would also work, but a stored normalized column is simpler to query with Prisma `select` and is what the repository layer needs.
- **Alternatives considered**: Prisma `mode: "insensitive"` on each query. Works, but it cannot use the unique constraint on (purchaseId, emailNormalized) for members.

### D-9: Feature switch is a `Feature` row

- **Decision**: Use `Feature` slug `session-packs`, `enabled = false`, seeded by a migration as `data-prisma-feature-flags` describes. Check it with `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`. Once on, any host with an installed payment method sees the Packs area (FR-037).
- **Rationale**: This is the repository's established instance-level switch mechanism.
- **Alternatives considered**: An environment variable. Rejected: it is not toggled per instance without a deploy.

### D-10: Pack booking is an optional field on the existing booking input

- **Decision**: Add an optional `sessionPackPurchaseId` to `bookingCreateBodySchema.ts`. Absence means the normal path. No existing field changes.
- **Rationale**: `api-no-breaking-changes`. Public API v2 is out of scope for v1 (spec), so this is an internal web and embed input only.

### D-11: Recurring bookings check balance at selection and at submission

- **Decision**: The booker's occurrence count is capped by the balance returned by the lookup. `RecurringBookingService` re-checks the balance and claims one session per occurrence inside one transaction. If any occurrence fails, the whole series is refused, so no partial series is charged to the pack.
- **Rationale**: FR-021 and the recurring edge case. All-or-nothing is the simplest rule to explain and avoids a half-booked term.
- **Alternatives considered**: Claiming per occurrence and keeping partial successes. Rejected: a parent would end up with a partially booked term and no clear result.

### D-12: Seated events claim one session per seat

- **Decision**: Claim inside the existing `createNewSeat` transaction (already locks the booking row with `FOR UPDATE`), one session per new seat. A booking for N seats needs N sessions left.
- **Rationale**: FR-022, and reuse of the existing locking.

### D-13: Carry-over on reschedule

- **Decision**: On reschedule of a pack booking, in one transaction: create the new booking, move the existing `SessionPackSessionUse` to the new booking with `carriedOver = true`, and mark the original booking as no longer active. No counter change. If the pack has expired, the carry-over still succeeds (FR-028).
- **Rationale**: FR-025 and the "reschedule after expiry" edge case.

### D-14: Return on every cancellation path, once

- **Decision**: Return the session in `handleCancelBooking` and seat-cancel paths inside the cancel transaction. The return is a conditional update: `USED -> RETURNED` on the use row, and only when it changed one row, decrement `sessionsUsed`. Repeats are no-ops.
- **Rationale**: FR-024, FR-027 and SC-004. The status transition makes it idempotent without a separate lock.

## Spikes (technical questions to verify before the dependent PR)

### R-1: Concurrency of the conditional claim under Prisma and PostgreSQL

- **Question**: Does `updateMany` with a conditional `where` (including `sessionsUsed < sessionsSold`) give exactly one winner for the last session under concurrent requests in the Prisma version pinned by this repo?
- **Plan**: Integration test in PR 1 with 50 parallel claims on a purchase with one session left, and parallel claim plus cancel. Assert sessions used never exceeds sold and returns happen once.
- **Fallback**: `SELECT ... FOR UPDATE` on the purchase row, as in `createNewSeat.ts`.
- **Status**: Passed on local PostgreSQL 18 (`packages/features/session-packs/tests/claim-concurrency.integration-test.ts`). 50 parallel claims for one session give exactly one success; 50 claims for 5 sessions give exactly 5. The conditional raw `UPDATE` is used, so the `FOR UPDATE` fallback is not needed.

### R-2: Checkout and activation through the existing payment services

- **Question**: The existing paid-booking path (`packages/features/bookings/lib/handlePayment.ts`) creates payments through `PaymentServiceMap` and records them in `Payment`, which requires a `bookingId`. Can a payment for a pack purchase reuse the payment app's `BuildPaymentService` and its create-payment-link call with no booking, and can its success webhook activate the purchase? If not, what is the smallest purchase-level entry point to add to `IAbstractPaymentService`?
- **Why it matters**: This is the largest unknown. It determines whether PR 3 needs changes in `packages/app-store` payment apps (Stripe at least) and their webhook handlers, which would also raise the PR size.
- **Plan**: Spike in PR 3 before writing the checkout code. Read `handlePayment.ts`, `packages/app-store/stripepayment/lib/client/createPaymentLink.ts` and the Stripe webhook handler. Decide between (a) a synthetic payment record keyed by `publicId`, and (b) a purchase-level payment service method. Record the outcome as D-15.
- **Status**: Not verified in this planning step. The plan does not depend on the outcome beyond PR 3. The sales page and booking work in PR 4 can proceed with manual purchases while R-2 is open.

### R-3: Where the booking-created notification and webhook payload get the purchase name

- **Question**: FR-023 needs the booking-created email and webhook to show which purchase was used. Confirm the places that build booking emails (`packages/emails/templates`) and webhook payloads (`packages/features/webhooks/lib/factory/...`) can receive an optional `sessionPack` block without changing existing consumers.
- **Plan**: Check during PR 5. Additive fields only.
- **Status**: Not yet verified.

## Summary of open items

| Item | Status | Blocks |
|------|--------|--------|
| D-5 Schema approval | Open, needs the user | PR 1 implementation |
| R-1 Concurrency spike | Passed (local PostgreSQL 18) | — |
| R-2 Payment flow | Not verified | PR 3 design |
| R-3 Notifications and webhook | Not verified | PR 5 |

### Implementation note

The R-2 spike (D-15), R-3 check and D-16 are still open. The checkout path (T035-T037) waits for D-15.
