# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for tests explicitly, but plan.md names unit tests (`TZ=UTC yarn vitest run packages/features/session-packs`) and an `*.integration-test.ts` concurrency test for the last-session claim (SC-003), and CLAUDE.md requires near-80% coverage of new code. Test tasks are written alongside the code they cover, not as a strict test-first gate.

**Organization**: Tasks are grouped by user story (spec.md priority order) so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US7, from spec.md. Setup, Foundational and Polish tasks have no story label.
- Paths are relative to the repository root unless they start with `specs/`.

## Decisions taken while generating this list

Nobody was available to answer, so these choices were made and are recorded here. Each one should be reviewed before the PR that depends on it.

- **D-1 Opaque purchase id**: contracts/booking-create-extension.md and session-packs-trpc.md require an opaque public id, but data-model.md has none. `SessionPackPurchase.publicId` (uuid, unique) is added in T007.
- **D-2 Confirmation link without a stored token**: the "Paid with" block must link to Manage pack (FR-020), but only the token hash is stored (R-8), so the booker cannot be given the link directly. The confirmation links to a request page. A verified buyer email then receives a fresh manage link, and only the buyer's address gets it (T091, T092 and T094).
- **D-3 No tRPC in the Booker**: `packages/features` may not import `@calcom/trpc` (architecture-features-modules.md). The Your sessions panel is therefore a render slot that `apps/web` passes into the Booker (T048).
- **D-4 Nullable manage-token hash**: the token is generated and emailed only at payment confirmation, so `SessionPackPurchase.manageTokenHash` is nullable until then (T007). Data-model.md makes it required.
- **D-5 Once-only notification flags**: FR-036 says "sent once per purchase". Two nullable timestamps, `lowBalanceNotifiedAt` and `expiringNotifiedAt`, are added to `SessionPackPurchase` (T007). Otherwise the scheduled task cannot tell a sent email from an unsent one.
- **D-6 Schema gate**: CLAUDE.md lists schema changes under "Ask first". T006 to T010 are gated on confirmation before any of them run. This list does not start them.
- **D-7 Spike outcomes**: R-2 (payment checkout without a booking) and R-4 (transaction boundary) are open. Their spike tasks (T004, T005) must write the outcome into `specs/001-session-packs/research.md` before the dependent tasks start. Any alternative chosen there replaces the matching implementation task.

## Delivery mapping (plan.md PR sequence)

Each phase lands as one or more draft PRs behind the disabled `session-packs` flag. Split any PR that goes over 500 lines or 10 code files, as CLAUDE.md requires.

| Phase | Plan PR | Gate |
|---|---|---|
| Phase 1 Setup, Phase 2 Foundational | PR 1 and PR 2 | D-6 schema confirmation |
| Phase 3 US1 | PR 5 (domain parts already in PR 2) | R-4 spike (T004) |
| Phase 4 US2 | PR 3 (host area) and PR 4 (purchase) | R-2 spike (T005) |
| Phase 5 US3 | PR 3 (picker and grouping) | none |
| Phase 6 US4 | PR 6 | none |
| Phase 7 US5 | PR 7 | PR 5 merged |
| Phase 8 US6 | PR 8 | PR 3 merged |
| Phase 9 US7 | PR 9 | PR 5 merged |
| Phase 10 Polish and notifications | PR 9 | PR 4 merged |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Baseline and shared strings, before any feature code

- [X] T001 Record the baseline before changes: run `yarn install`, `yarn prisma generate`, and `yarn type-check:ci --force`, and note the existing failures in `specs/001-session-packs/research.md` under a "Baseline" line so later failures can be told apart from new ones
- [X] T002 [P] Add every fixed user-visible refusal and error message from `contracts/session-packs-trpc.md` (Error mapping) and `contracts/booking-create-extension.md` to `packages/i18n/locales/en/common.json`, including "This pack can't be used for this booking.", "Invalid verification code", "A purchase can have up to five members.", "Only the buyer can change members.", "This pack has purchases. Archive it instead.", and "Pack purchased"
- [X] T003 [P] Create the DI token map `packages/features/session-packs/di/tokens.ts` with `SESSION_PACK_DI_TOKENS` symbols for each repository, service, claim service, tasker and module, and merge it into `packages/features/di/tokens.ts` the same way the calendars tokens are merged

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, migration, shared helpers, repositories, audit, tasker and DI wiring. No user story can start until this phase is complete.

**⚠️ CRITICAL**: Phase 2 does not begin until D-6 (schema confirmation) is given.

### Spikes (decisions, no production code)

- [X] T004 Spike R-4: read `packages/features/bookings/lib/service/RegularBookingService.ts` and `RecurringBookingService.ts` for `$transaction` usage around booking creation, and record the decision (claim inside the transaction, or claim first with a compensating release) in `specs/001-session-packs/research.md` under R-4
- [X] T005 Spike R-2: read the checkout and webhook code paths in `packages/app-store/stripepayment` and `packages/app-store/paypal` (and the `IAbstractPaymentService` implementations reached through `packages/app-store/payment.services.generated.ts`) to decide whether checkout can be created with amount, currency and metadata but no `Booking`, and how the webhook finds its row. Record the decision and the v1 app list in `specs/001-session-packs/research.md` under R-2

### Schema and migration (gated by D-6)

- [X] T006 Add the enums `SessionPackStatus` (DRAFT, ACTIVE, ARCHIVED), `SessionPackPurchaseStatus` (PENDING, ACTIVE, CLOSED), `SessionPackUseStatus` (CONSUMED, RETURNED, CARRIED_OVER), `SessionPackAuditAction` and `SessionPackActorType` to `packages/prisma/schema.prisma` (data-model.md Entities)
- [X] T007 Add the models `SessionPack` (data-model.md: `SessionPack.sessionsTotal`, `SessionPack.priceAmount`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.slug`, `SessionPack.paymentAppId`, `SessionPack.perEmailPurchaseLimit`, `SessionPack.status`), `SessionPackCoveredEventType` (unique `(sessionPackId, eventTypeId)`, index on `eventTypeId`), `SessionPackPurchase` (data-model.md: `SessionPackPurchase.buyerEmail`, `sessionsTotal`, `sessionsUsed`, `status`, `expiresAt`, `paymentExternalId`, `manualPayment`, `manageTokenHash`; plus the decision additions D-1 `publicId` uuid unique, D-4 nullable `manageTokenHash`, D-5 `lowBalanceNotifiedAt` and `expiringNotifiedAt`), `SessionPackMember` (data-model.md: `SessionPackMember.emailLower`, unique `(purchaseId, emailLower)`), `SessionPackSessionUse` (data-model.md: `SessionPackSessionUse.bookingId`, `bookingSeatId`, `status`, `carriedOverFromUseId`, `bookedByEmailLower`) and `SessionPackAuditEntry` (data-model.md: `SessionPackAuditEntry.note`, `balanceBefore`, `balanceAfter`, `action`) in `packages/prisma/schema.prisma`. Do not add relations on `User`, `EventType`, `Booking` or `BookingSeat` beyond back-relation fields Prisma requires (FR-043)
- [X] T008 Add the relation back-fields that Prisma requires on `User`, `EventType`, `Booking` and `BookingSeat` in `packages/prisma/schema.prisma`, changing no existing column (FR-043)
- [X] T009 Create the migration with `yarn prisma migrate dev --create-only --name add_session_packs` under `packages/prisma/migrations/`. Add the CHECK constraints (data-model.md: `SessionPack.sessionsTotal` 1..100, `SessionPack.priceAmount` > 0, `SessionPack.validityDays` null or 30..730, `SessionPackPurchase.sessionsUsed` between 0 and `sessionsTotal`) and the Feature seed from data-model.md "Feature flag seed" (slug `session-packs`, enabled false, `ON CONFLICT DO NOTHING`)
- [X] T010 Run `yarn prisma generate` and confirm `SessionPack*` types resolve. Check that the migration applies to a clean database with `TZ=UTC yarn workspace @calcom/prisma db-migrate`

### Shared helpers

- [X] T011 [P] Implement `normalizeEmail` (trim and lowercase) in `packages/features/session-packs/lib/normalizeEmail.ts` (research.md R-9; data-model.md `SessionPackPurchase.buyerEmail` and `SessionPackMember.emailLower`), with unit tests in `packages/features/session-packs/tests/normalizeEmail.test.ts`
- [X] T012 [P] Implement the manage-token generator and hasher in `packages/features/session-packs/lib/manageToken.ts`: at least 32 random bytes, base64url, SHA-256 hash for storage (research.md R-8; data-model.md `SessionPackPurchase.manageTokenHash`), with unit tests in `packages/features/session-packs/tests/manageToken.test.ts`
- [X] T013 [P] Implement `assertSessionPacksEnabled` in `packages/features/session-packs/lib/assertSessionPacksEnabled.ts` using `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")` (FR-040, research.md R-7). Throw `ErrorWithCode`, not `TRPCError`. Add unit tests in `packages/features/session-packs/tests/assertSessionPacksEnabled.test.ts`

### Repositories (Prisma only here, `select` only, no business rules)

- [X] T014 [P] Create `packages/features/session-packs/repositories/SessionPackRepository.ts` with constructor injection of `PrismaClient` and a `findById` that uses `select` (data-repository-pattern.md, patterns-dependency-injection.md). Feature-specific methods are added in later phases
- [X] T015 [P] Create `packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts` with constructor injection and a `findById` using `select` (feature methods are added in later phases)
- [X] T016 [P] Create `packages/features/session-packs/repositories/SessionPackSessionUseRepository.ts` with constructor injection and a `findByBookingId` using `select`
- [X] T017 [P] Create `packages/features/session-packs/repositories/SessionPackAuditRepository.ts` with constructor injection and a `create` that inserts one `SessionPackAuditEntry` and returns only `{ id: true }`
- [X] T018 Create `packages/features/session-packs/services/SessionPackAuditService.ts`. `record(entry)` is best-effort: it logs and swallows any failure, so it never fails the caller (FR-038, FR-039, research.md R-6). Require `note` when `action` is `ADJUSTED` (FR-035, data-model.md `SessionPackAuditEntry.note`). Record `balanceBefore` and `balanceAfter` (data-model.md `SessionPackAuditEntry.balanceBefore`). Log with `@calcom/lib/logger`
- [X] T019 Create the DI modules `packages/features/session-packs/di/SessionPackRepository.module.ts`, `SessionPackPurchaseRepository.module.ts`, `SessionPackSessionUseRepository.module.ts`, `SessionPackAuditRepository.module.ts` and `SessionPackAuditService.module.ts` with `bindModuleToClassOnToken` and the Prisma module loader (patterns-dependency-injection.md)
- [X] T020 Create the container `packages/features/session-packs/di/SessionPack.container.ts` with `getSessionPackAuditService()` and the repository getters. Use `moduleLoader`, not manual `container.load`

### Tasker foundation (async with sync fallback)

- [X] T021 Create `packages/features/session-packs/lib/tasker/types.ts` with the `ISessionPackTasker` interface and the payload types for "Pack purchased", "Paid with pack", "Pack running low" and "Pack expiring", following `packages/features/calendars/lib/tasker/types.ts` (patterns-trigger-dev.md)
- [X] T022 Create `packages/features/session-packs/lib/tasker/SessionPackTasker.ts`, `SessionPackTriggerTasker.ts` (calls `.trigger()`) and `SessionPackSyncTasker.ts` (runs the same service inline). The choice follows `ENABLE_ASYNC_TASKER` the way `CalendarsTasker.ts` does
- [X] T023 Create `packages/features/session-packs/lib/tasker/SessionPackTaskService.ts` with the business logic shared by both taskers, and `packages/features/session-packs/lib/tasker/trigger/config.ts` (queue, retry with `outOfMemory`, `machine`) and `trigger/schema.ts` (Zod payload schema with `schemaTask`)
- [X] T024 Create `packages/features/session-packs/di/SessionPackNotificationTasker.module.ts` and add it to `SessionPack.container.ts`
- [X] T025 [P] Add unit tests in `packages/features/session-packs/tests/SessionPackSyncTasker.test.ts`: an email failure is logged and does not throw (FR-039, edge case "payment succeeds but confirmation email fails")

**Checkpoint**: Foundation ready. Schema is migrated, the feature flag is seeded disabled, and the repositories, audit, tasker and DI container exist. User story work can now start.

---

## Phase 3: User Story 1 - Client books a covered session with a pack, without paying again or entering a code (Priority: P1) 🎯 MVP

**Goal**: A buyer or member enters their verified email on a covered event type, sees the Your sessions panel, and books with one session claimed and no payment step.

**Independent Test**: Seed an ACTIVE, unexpired purchase with a balance for an email and a covered event type. Book with that email. The booking is confirmed with no payment step, and `sessionsUsed` goes up by one.

### Lookup and panel data

- [X] T026 [P] [US1] Add `findActiveByBookerEmailForEventType` to `packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts`. It matches `buyerEmail` or a `SessionPackMember.emailLower` (data-model.md `SessionPackPurchase.buyerEmail`, `SessionPackMember.emailLower`), filters on `status` ACTIVE and `expiresAt` (`SessionPackPurchase.expiresAt`), and uses `select` throughout
- [X] T027 [P] [US1] Create `packages/features/session-packs/dto/YourSessionsPanelDto.ts` with the type and Zod schema from contracts/session-packs-trpc.md (`YourSessionsPanelDto`). Use the opaque `publicId` (D-1), never the database id
- [X] T028 [US1] Create `packages/features/session-packs/services/SessionPackBookingService.ts` with `getYourSessionsPanel({ emailLower, eventTypeId, now })`. It returns packs that cover the event type first, then sorts by `expiresAt` ascending, pre-selects the one that expires first (FR-015), and includes upcoming bookings with `uid`, `startTime` and `eventTitle` (FR-014)
- [X] T029 [P] [US1] Add unit tests in `packages/features/session-packs/tests/SessionPackBookingService.test.ts` for panel ordering, pre-selection, no-match returning an empty panel (scenario 3), and an expired pack being excluded

### Verification (no pack data before a verified email)

- [ ] T030 [US1] Create `packages/trpc/server/routers/publicViewer/sessionPacks/requestEmailCode.handler.ts` and `requestEmailCode.schema.ts`. Send a one-time code with `VerifyEmailByCode` (research.md R-3, `packages/features/auth/lib/verifyEmail.ts`), rate-limited with the `core` limiter, and always return `{ sent: true }`
- [ ] T031 [US1] Create `packages/trpc/server/routers/publicViewer/sessionPacks/panelForEmail.handler.ts` and `panelForEmail.schema.ts`. Verify the code with `verifyCodeUnAuthenticated` (`packages/features/auth/lib/verifyCodeUnAuthenticated.ts`) before calling the service. Return nothing about packs when verification fails (FR-010, SC-004). Re-check on every call (research.md R-3)
- [ ] T032 [US1] Register the `sessionPacks` procedures in `packages/trpc/server/routers/publicViewer/_router.tsx`. Refuse all procedures when the flag is off (FR-040)

### Claim and resolution (domain)

- [X] T033 [US1] Add `claimSessions(tx, purchaseId, count)` to `packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts`: one conditional `UPDATE ... WHERE sessionsUsed + n <= sessionsTotal AND status = 'ACTIVE' AND (expiresAt IS NULL OR expiresAt > now()) RETURNING id` (research.md R-1; data-model.md `SessionPackPurchase.sessionsUsed`, `sessionsTotal`, `status`, `expiresAt`). Use `Prisma.sql` and no `as any`
- [X] T034 [US1] Add `create(tx, data)` to `packages/features/session-packs/repositories/SessionPackSessionUseRepository.ts` for a `SessionPackSessionUse` row with status CONSUMED and `bookedByEmailLower` (data-model.md `SessionPackSessionUse.bookingId`, `bookingSeatId`, `status`, `bookedByEmailLower`)
- [X] T035 [US1] Create `packages/features/session-packs/services/SessionPackClaimService.ts` with `claim({ tx, purchaseId, count, bookingId, bookingSeatId, bookedByEmailLower })`. It calls `claimSessions` and then creates the use row in the same transaction. Zero rows updated throws `ErrorWithCode` with "This pack can't be used for this booking." (FR-017, FR-019)
- [X] T036 [US1] Create `packages/features/session-packs/lib/resolveSessionPackPurchase.ts`. It checks the flag (T013), the verified email, that the purchase is ACTIVE, unexpired, covers the event type (`SessionPackCoveredEventType`), and that the booker's email is the buyer's or a member's (FR-017). It returns the purchase or throws the same refusal message. It does not check the pack's own status, so existing holders can still book after archiving (US6.5)
- [X] T037 [P] [US1] Add `SessionPackClaimService.ts` DI module `packages/features/session-packs/di/SessionPackClaimService.module.ts` and wire it into `SessionPack.container.ts`

### Booking request extension

- [ ] T038 [US1] Add the optional `sessionPackPurchaseId` field to `packages/features/bookings/lib/bookingCreateBodySchema.ts` (contracts/booking-create-extension.md). Absent means today's behaviour (FR-042)
- [ ] T039 [US1] In `packages/features/bookings/lib/service/RegularBookingService.ts`, add the pack branch that runs before payment: flag check, verification code check, call `resolveSessionPackPurchase`, and set the price to zero (FR-018). Use the R-4 decision from T004
- [ ] T040 [US1] In the same pack branch, skip the payment step, set `paid = true`, and create no `Payment` row (FR-018, research.md R-5). Claim the session inside the booking transaction (R-1, T004) so that a failed booking leaves no session consumed
- [ ] T041 [US1] After the booking transaction commits, enqueue the "Paid with pack" email through `SessionPackTasker` and record a `SESSION_USED` audit entry through `SessionPackAuditService`. Failures are logged and never fail the booking (FR-039)
- [ ] T042 [US1] Return the `paymentDisplay` object `{ kind: "PACK", packTitle, sessionsLeftAfter, manageUrl }` in the booking response (contracts/booking-create-extension.md Response). For `manageUrl`, use the request-link page from D-2 (added in T094)
- [ ] T043 [US1] Add the optional `sessionPack` object `{ purchaseId, packId, packTitle, sessionsLeftAfter }` to the BOOKING_CREATED payload in `packages/features/webhooks/lib/getWebhookPayloadForBooking.ts`, present only for pack bookings (contracts/booking-create-extension.md Webhook payload)
- [ ] T044 [US1] Add a "Paid with [pack title] · [N] left" block in place of the payment block to the attendee booking-confirmation template(s) in `packages/emails/src/templates/` (FR-037). Find the payment block with `rg -n "payment" packages/emails/src/templates`
- [ ] T045 [US1] Create `packages/emails/src/templates/SessionPackPaidWith.tsx` for the "Paid with pack" email, linking to the request-link page (D-2) and not to a token-bearing link

### Booker UI (no tRPC inside packages/features, D-3)

- [ ] T046 [US1] Create `apps/web/modules/session-packs/hooks/useYourSessionsPanel.ts`, a tRPC hook over `publicViewer.sessionPacks.panelForEmail` and `requestEmailCode`
- [ ] T047 [US1] Create `apps/web/modules/session-packs/components/YourSessionsPanel.tsx`. It shows pack title, host, "N of M left", expiry, the pre-selected pack, an untick option (scenario 4), and the "Book with pack" button label. It hides the price and payment steps (FR-016)
- [ ] T048 [US1] Add a render slot prop to the Booker in `packages/features/bookings/Booker/` for the panel, filled by `apps/web`. The Booker shows the panel only when an email is entered on a covered event type, and it passes `sessionPackPurchaseId` in the create request when a pack is selected. It must not import `@calcom/trpc` (D-3, architecture-features-modules.md)
- [ ] T049 [P] [US1] Add the panel and confirmation strings to `packages/i18n/locales/en/common.json` (CLAUDE.md, FR-020)

### Tests for US1

- [X] T050 [P] [US1] Add unit tests in `packages/features/session-packs/tests/resolveSessionPackPurchase.test.ts` for each refusal: unverified email, PENDING, CLOSED, expired, not covering the event type, email not buyer or member, and flag off (scenarios S2 and FR-017)
- [X] T051 [P] [US1] Add unit tests in `packages/features/session-packs/tests/SessionPackClaimService.test.ts` for a zero-row claim refusal and for the use row being written in the same transaction
- [X] T052 [US1] Add `packages/features/session-packs/tests/SessionPackClaim.integration-test.ts` against real Postgres. Two concurrent claims on the last session: exactly one succeeds, and `sessionsUsed` never exceeds `sessionsTotal` (SC-003, quickstart S3). Also cover an expiry that passes between the panel and the submit (edge case)
- [ ] T053 [US1] Add a booking-level test in `packages/features/bookings/lib/service/RegularBookingService.packs.test.ts` for the no-payment path: `paid` is true, no `Payment` row, the balance drops by one, and a failed booking leaves no consumed session (FR-018, FR-019)

**Checkpoint**: User Story 1 is complete and testable on its own. A seeded buyer can book with the pack without paying or entering a code.

---

## Phase 4: User Story 2 - Host creates a pack and sells it from a public sales page (Priority: P1)

**Goal**: A host defines a pack and shares its public sales page. A visitor pays through the host's installed payment app, the purchase becomes ACTIVE, and the buyer gets a "Pack purchased" email with a manage link.

**Independent Test**: As a host with a payment app installed, create a pack, open the sales page as a visitor, complete a test payment, and check the purchase is ACTIVE with the expected balance and expiry and that the email arrives.

### Host pack rules (domain)

- [ ] T054 [US2] Add `create`, `update` and `findByHostUserId` to `packages/features/session-packs/repositories/SessionPackRepository.ts`, with `select` only. `sessionsTotal` is never changed for existing purchases by update (spec Edge Cases)
- [ ] T055 [US2] Create `packages/features/session-packs/services/SessionPackService.ts` with `create` and `update`. Enforce FR-002: unique slug per host (data-model.md `SessionPack.slug`), `sessionsTotal` 1..100 (`SessionPack.sessionsTotal`), `priceAmount` > 0 (`SessionPack.priceAmount`), `currency` ISO 4217 (`SessionPack.currency`), `validityDays` 30..730 or null (`SessionPack.validityDays`), optional `perEmailPurchaseLimit` (`SessionPack.perEmailPurchaseLimit`). Refuse a `paymentAppId` the host has not installed (US2.5, `SessionPack.paymentAppId`). Throw `ErrorWithCode`
- [ ] T056 [US2] Add the at-least-one-covered-event-type rule to `SessionPackService.ts` for save (FR-007, data-model.md Validation rules). Covered types must be public and not hidden (FR-004)
- [ ] T057 [US2] Add `duplicate`, `archive` (sets `SessionPack.status` to ARCHIVED, FR-003) and `delete` to `SessionPackService.ts`. `delete` is refused when any `SessionPackPurchase` exists for the pack, and the error suggests archiving (FR-003, contracts error mapping)
- [ ] T058 [US2] Add `setCoveredEventTypes` to `SessionPackService.ts` and the covered-types methods to `SessionPackRepository.ts`. Use the unique `SessionPackCoveredEventType` key `(sessionPackId, eventTypeId)` (data-model.md). Changes apply to existing purchases immediately, and removing a type cancels no booking (FR-005)
- [ ] T059 [P] [US2] Add unit tests in `packages/features/session-packs/tests/SessionPackService.test.ts` for FR-002 bounds, FR-007, the delete guard, the uninstalled payment app, and archive

### Purchase state machine

- [ ] T060 [US2] Add `createPending`, `findByExternalId`, `setActive` and `setPaymentExternalId` to `packages/features/session-packs/repositories/SessionPackPurchaseRepository.ts`. Copy `sessionsTotal` and the price snapshot from the pack, and store `buyerEmail` normalised (data-model.md `SessionPackPurchase.sessionsTotal`, `priceAmount`, `currency`, `paymentExternalId`, D-1 `publicId`)
- [ ] T061 [US2] Create `packages/features/session-packs/services/SessionPackPurchaseService.ts` with `startCheckout`. It refuses a pack that is not ACTIVE, enforces `perEmailPurchaseLimit`, creates a PENDING purchase (FR-008), and starts checkout through the R-2 decision from T005. A PENDING purchase never allows bookings (FR-009)
- [ ] T062 [US2] Add `confirmPayment(paymentExternalId)` to `SessionPackPurchaseService.ts`. It is idempotent, moves PENDING to ACTIVE, sets `purchasedAt`, computes `expiresAt` as `purchasedAt + validityDays` or null (FR-009, data-model.md `SessionPackPurchase.expiresAt`), generates the manage token and stores its hash (D-4, research.md R-8), and records `PURCHASED` and `ACTIVATED` audit entries
- [ ] T063 [US2] From `confirmPayment`, enqueue the "Pack purchased" email through `SessionPackTasker`. A send failure is logged and retried by the task runner, and the purchase stays ACTIVE (edge case)
- [ ] T064 [US2] Add the Stripe webhook routing for pack purchases in `packages/app-store/stripepayment/` (the file that handles the checkout-completed event, located with `rg -n "checkout.session.completed" packages/app-store/stripepayment`). It calls `confirmPayment` only when the external reference belongs to a pack purchase, and leaves the booking path unchanged (FR-042, R-2)
- [ ] T065 [P] [US2] Add the equivalent PayPal webhook routing in `packages/app-store/paypal/` (R-2). Skip this task if the T005 spike puts PayPal outside v1, and record that in research.md
- [ ] T066 [US2] Create `packages/emails/src/templates/SessionPackPurchased.tsx` with pack title, session count, expiry and the manage link (FR-009, contracts Emails table). Only the buyer receives this email (FR-013)
- [ ] T067 [P] [US2] Add unit tests in `packages/features/session-packs/tests/SessionPackPurchaseService.test.ts`: PENDING never usable, `confirmPayment` is idempotent, `expiresAt` with validity and with null, checkout refused for an archived pack, and the per-email limit

### tRPC procedures

- [ ] T068 [US2] Create `packages/trpc/server/routers/viewer/sessionPacks/` with `_router.tsx`, and `list`, `get`, `create` and `update` handlers with Zod input (contracts/session-packs-trpc.md Host procedures). Return DTOs only, never a Prisma type or `credential.key`
- [ ] T069 [US2] Add `setCoveredEventTypes`, `archive`, `delete` and `duplicate` handlers to `packages/trpc/server/routers/viewer/sessionPacks/`. Map `ErrorWithCode` to the matching `TRPCError` code in the router (contracts error mapping). Register the router in `packages/trpc/server/routers/viewer/_router.tsx`
- [ ] T070 [US2] Create `packages/trpc/server/routers/publicViewer/sessionPacks/salesPage.handler.ts` and `salesPage.schema.ts`. Return only ACTIVE packs with their covered event types, and no holder data (FR-006, contracts)
- [ ] T071 [US2] Create `packages/trpc/server/routers/publicViewer/sessionPacks/startCheckout.handler.ts` and `startCheckout.schema.ts`, calling `SessionPackPurchaseService.startCheckout`

### Host and sales UI (permission checks in page.tsx, not layout.tsx)

- [ ] T072 [US2] Create `apps/web/app/(use-page-wrapper)/packs/page.tsx` with the permission check and the flag check (FR-040), and `apps/web/modules/session-packs/views/packs-list-view.tsx`
- [ ] T073 [US2] Create the pack editor at `apps/web/app/(use-page-wrapper)/packs/new/page.tsx` and `apps/web/app/(use-page-wrapper)/packs/[id]/edit/page.tsx`, with `apps/web/modules/session-packs/views/pack-editor-view.tsx`. The payment-app picker lists only apps the host has installed (US2.5)
- [ ] T074 [US2] Create `apps/web/modules/session-packs/components/CoveredEventTypesPicker.tsx` for single-host covering in this phase. US3 widens it
- [ ] T075 [US2] Create the public sales page at `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/modules/session-packs/views/sales-page-view.tsx`, with name and email fields and a checkout button. The archived check is in T061
- [ ] T076 [US2] Show the host's ACTIVE packs on the public profile in the existing profile view under `apps/web/modules/users/` (locate with `rg -ln "PublicPage|UserPage" apps/web/modules/users`). Archived packs disappear immediately (Assumptions)
- [ ] T077 [P] [US2] Add pack-area and sales-page strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 2 is complete. A host can sell a pack, and a purchase becomes ACTIVE only after payment is confirmed.

---

## Phase 5: User Story 3 - Practice coordinator sells one pack for several practitioners (Priority: P2)

**Goal**: One pack covers event types from several hosts on the same instance. Each booking uses one session, and each host sees its bookings labelled "Paid with pack".

**Independent Test**: A pack covers event types owned by two hosts. Buy once, book one session with each host. Both bookings are confirmed and the balance drops by two.

- [ ] T078 [US3] Add `searchCoverableEventTypes` to `SessionPackService.ts`, matching host name, username and event type title, returning only public event types not hidden from the host's profile, each with its host name (FR-004)
- [ ] T079 [US3] Add the `searchCoverableEventTypes` query to `packages/trpc/server/routers/viewer/sessionPacks/` with a `CoverableEventTypeDto` in `packages/features/session-packs/dto/`
- [ ] T080 [US3] Extend `CoveredEventTypesPicker.tsx` to search across hosts and show each result's host (US3.1)
- [ ] T081 [US3] Change `salesPage.handler.ts` and `sales-page-view.tsx` to group covered event types by host, with each host's name and avatar (FR-006, US3.5)
- [ ] T082 [US3] Label bookings "Paid with pack" in each host's Bookings list. Add a select-only join to `SessionPackSessionUse` in the bookings list query under `packages/trpc/server/routers/viewer/bookings/` (locate with `rg -ln "bookings" packages/trpc/server/routers/viewer/bookings`), and render the label in the bookings list view (US3.2)
- [ ] T083 [P] [US3] Add unit tests in `packages/features/session-packs/tests/multiHostCoverage.test.ts`: a newly added covered type is bookable at once by existing holders (US3.3), and a removed type keeps its bookings but blocks new ones (US3.4, FR-005)
- [ ] T084 [P] [US3] Add an integration test `packages/features/session-packs/tests/MultiHostPack.integration-test.ts`: book one session with each of two hosts, and check the balance drops by two and both bookings are linked to the purchase (US3 independent test)
- [ ] T085 [P] [US3] Add the search and grouping strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 3 works on its own. Cross-host coverage is in place.

---

## Phase 6: User Story 4 - Buyer adds family members and checks the balance (Priority: P2)

**Goal**: The buyer opens the Manage pack page, adds and removes up to five members, and sees every past and upcoming session. Members can book with the pack but cannot change members.

**Independent Test**: Buy a pack, add a member, then have the member book a covered event type with their own email. The booking uses the buyer's pack, and the Manage pack page lists it.

- [ ] T086 [US4] Add the member methods to `SessionPackPurchaseRepository.ts`: `findMembersByPurchaseId`, `countMembers`, `createMember` and `deleteMember` (scoped to the purchase). Use `select` throughout (data-model.md `SessionPackMember.purchaseId`, `name`, `emailLower`)
- [X] T087 [US4] Create `packages/features/session-packs/services/SessionPackMemberService.ts`. `addMember` runs in a transaction that counts existing members first and refuses above five (FR-030, data-model.md Validation rules). It is buyer-only (FR-032), sends no email to the member (FR-031), and throws "A purchase can have up to five members." when refused
- [X] T088 [US4] Add `removeMember` to `SessionPackMemberService.ts`. It is buyer-only, and existing bookings made by the member are not changed (US4.4, edge case "Member removed while a booking is upcoming")
- [X] T089 [US4] Add `getManageView({ tokenHash })` to `SessionPackPurchaseService.ts` returning `ManagePackDto` with `viewerRole`, `canManageMembers` and the past and upcoming session list (FR-012, FR-013). Look the purchase up by hash only (R-8)
- [X] T090 [US4] Create `packages/trpc/server/routers/publicViewer/sessionPacks/manageByToken.handler.ts`, `manage.addMember.handler.ts`, `manage.removeMember.handler.ts` and `manage.bookingsList.handler.ts`. A member mutation returns FORBIDDEN (FR-032). Use the messages from contracts
- [X] T091 [US4] Add a re-issue path for the manage link (D-2). Create `packages/trpc/server/routers/publicViewer/sessionPacks/requestManageLink.handler.ts` and `requestManageLink.schema.ts`. A verified email receives a fresh manage link only if it equals the buyer's `buyerEmail`. The response is always `{ sent: true }` so that it does not reveal who has a pack, and it is rate-limited
- [X] T092 [US4] Create `packages/emails/src/templates/SessionPackManageLink.tsx` for the re-issued manage link (buyer only)
- [ ] T093 [US4] Create the manage page at `apps/web/app/(use-page-wrapper)/packs/manage/[token]/page.tsx`. It sets `robots` noindex, and it calls `manageByToken` in `page.tsx`, rendering not-found for an invalid token (contracts/manage-pack-links.md). Do not put the check in `layout.tsx`
- [ ] T094 [US4] Create `apps/web/app/(use-page-wrapper)/packs/manage/request/page.tsx` for the request-link form (D-2)
- [ ] T095 [US4] Create `apps/web/modules/session-packs/views/manage-pack-view.tsx` with the pack title, sessions used and left, expiry, members, the session list with booking links, and "Book with this pack", which lists covered event types and pre-selects the pack (FR-012). Member controls are hidden for `viewerRole` MEMBER (US4.5)
- [ ] T096 [P] [US4] Add unit tests in `packages/features/session-packs/tests/SessionPackMemberService.test.ts`: the five-member limit, buyer-only mutations, member removal leaves bookings unchanged, and no email to a member
- [ ] T097 [P] [US4] Add unit tests in `packages/features/session-packs/tests/requestManageLink.test.ts`: only the buyer's address gets the link, and the response is identical for unknown emails
- [ ] T098 [P] [US4] Add the manage-page and member strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 4 works on its own. The buyer can manage members, and members can book.

---

## Phase 7: User Story 5 - Client reschedules or cancels a pack booking, and the session is handled fairly (Priority: P2)

**Goal**: Cancelling, host request-reschedule and host rejection return the session. Rescheduling keeps the session on the same purchase.

**Independent Test**: Book with a pack, reschedule, and check the balance is unchanged. Then cancel and check the balance goes up by one.

- [ ] T099 [US5] Add `markReturned` and `markCarriedOver` to `packages/features/session-packs/repositories/SessionPackSessionUseRepository.ts`. Both change only rows in CONSUMED status (data-model.md `SessionPackSessionUse.status`)
- [ ] T100 [US5] Add `returnSession(tx, useId, reason)` to `packages/features/session-packs/services/SessionPackClaimService.ts`. It sets the use RETURNED, decrements `sessionsUsed` by one, and is idempotent (FR-024, FR-027, data-model.md `SessionPackPurchase.sessionsUsed`). It writes a `SESSION_RETURNED` audit entry with before and after balances (FR-038)
- [ ] T101 [US5] Hook the return into the existing cancel path for pack bookings, in the same transaction. Locate the path with `rg -n "cancelBooking" packages/features/bookings packages/trpc/server/routers/viewer/bookings`. It must cover both client and host cancellations (FR-024)
- [ ] T102 [US5] Hook the return into the host's reject path for pending pack bookings (FR-027) and the host's Request reschedule path (FR-026). Locate both with `rg -n "requestReschedule|rejectBooking" packages/features/bookings packages/trpc/server/routers/viewer/bookings`. After a request-reschedule, the client can book again with the pack
- [ ] T103 [US5] Implement the carry-over for reschedules in the reschedule path of `RegularBookingService.ts`: refuse when the new event type is not covered (FR-028). Mark the old use CARRIED_OVER, create a new use with `carriedOverFromUseId` pointing at the old row, and change `sessionsUsed` by zero (FR-025, data-model.md `SessionPackSessionUse.carriedOverFromUseId`)
- [ ] T104 [US5] Make the carry-over skip the expiry check, so that a reschedule after expiry still works for covered types (spec Assumptions "Reschedule after expiry"). Only new bookings are blocked by expiry or closure
- [ ] T105 [US5] Write `SESSION_CARRIED_OVER` audit entries for carry-overs (FR-038)
- [ ] T106 [P] [US5] Add unit tests in `packages/features/session-packs/tests/SessionPackClaimService.return.test.ts` for return idempotency and carry-over with no balance change
- [ ] T107 [US5] Add the integration test `packages/features/session-packs/tests/SessionPackBalanceMatrix.integration-test.ts` covering reschedule, cancel by client, cancel by host, request-reschedule, host rejection and a refused reschedule. Assert the balance at each step (SC-005, quickstart S4)
- [ ] T108 [P] [US5] Add a unit test showing a returned session on a closed purchase is recorded but allows no new booking (Assumptions "Cancellation after closure")

**Checkpoint**: User Story 5 works on its own. The balance matches in every tested change.

---

## Phase 8: User Story 6 - Host oversees holders and corrects balances (Priority: P3)

**Goal**: The host sees every purchase, adds manual holders, adjusts balances with a note, and closes purchases.

**Independent Test**: Add a manual holder, adjust the balance with a note, close the purchase, and check bookings are refused and the adjustment is recorded.

- [ ] T109 [US6] Create `packages/features/session-packs/services/SessionPackHolderService.ts` with `list` (cursor paged, select only), showing buyer, members, used and left, expiry, status and bookings (FR-033)
- [ ] T110 [US6] Add `addManual` to `SessionPackHolderService.ts`. The purchase is ACTIVE at once with `manualPayment` true, no payment request, and a `MANUAL_CREATED` audit entry (FR-011, data-model.md `SessionPackPurchase.manualPayment`, `status`)
- [ ] T111 [US6] Add `adjust(purchaseId, delta, note)` to `SessionPackHolderService.ts`. `note` is required (FR-035). Use a conditional update that keeps `sessionsUsed` between 0 and `sessionsTotal` (data-model.md `SessionPackPurchase.sessionsUsed`). Record `ADJUSTED` with before and after values (FR-035, data-model.md `SessionPackAuditEntry.note`)
- [ ] T112 [US6] Add `close(purchaseId)` to `SessionPackHolderService.ts`. It sets `status` CLOSED and `closedAt`, and records `CLOSED`. Existing bookings are not changed (FR-034, FR-029)
- [ ] T113 [US6] Add `holders.list`, `holders.addManual`, `holders.adjust` and `holders.close` handlers under `packages/trpc/server/routers/viewer/sessionPacks/` (contracts Host procedures), and register the holders sub-router
- [ ] T114 [US6] Create `apps/web/app/(use-page-wrapper)/packs/[id]/holders/page.tsx` with the permission check in `page.tsx`, and `apps/web/modules/session-packs/views/holders-view.tsx` with add-manual, adjust-with-note and close actions
- [ ] T115 [P] [US6] Add unit tests in `packages/features/session-packs/tests/SessionPackHolderService.test.ts`: bounds on adjust, a required note, a closed purchase refusing new bookings but keeping existing ones, and manual purchases ACTIVE at once
- [ ] T116 [P] [US6] Add a test that an archived pack refuses new checkout but keeps its existing holders' booking through `resolveSessionPackPurchase` (US6.5)
- [ ] T117 [P] [US6] Add the holders strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 6 works on its own. The host has full control of balances.

---

## Phase 9: User Story 7 - Recurring and seated bookings use one session per occurrence or seat (Priority: P3)

**Goal**: A recurring booking uses one session per occurrence, capped at the balance. A seated booking uses one session per seat.

**Independent Test**: With a pack holding 3 sessions, set up a weekly covered event for 5 occurrences. The booker offers at most 3, and booking them uses all 3.

- [ ] T118 [US7] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, add the pack branch. Refuse when occurrences exceed `sessionsLeft` (FR-021), claim one session per occurrence in one transaction, and create one booking per occurrence (FR-021, data-model.md `SessionPackPurchase.sessionsUsed`)
- [ ] T119 [US7] Cap the recurring occurrence selector at `sessionsLeft` in the Booker under `packages/features/bookings/Booker/`, fed through the same panel slot as T048 (US7.1)
- [ ] T120 [US7] In `packages/features/bookings/lib/handleSeats/`, add the pack branch: one claim per seat, refuse when the balance is below the seat count (FR-022). Set `bookingSeatId` on each use row (data-model.md `SessionPackSessionUse.bookingSeatId`, unique `(bookingId, bookingSeatId)`)
- [ ] T121 [P] [US7] Add unit tests in `packages/features/bookings/lib/service/RecurringBookingService.packs.test.ts` for 5 occurrences refused against 3 left, and 3 occurrences dropping the balance by 3 (US7.1, US7.2)
- [ ] T122 [P] [US7] Add a unit test in `packages/features/bookings/lib/handleSeats/` for 3 seats refused against 2 left, and per-seat uses (US7.3)
- [ ] T123 [P] [US7] Add the recurring and seat strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Story 7 works on its own.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Scheduled notifications (FR-036), flag-off regression (FR-040, FR-042), and final checks

- [ ] T124 Create `packages/features/session-packs/lib/tasker/trigger/send-low-balance-and-expiry.ts` as a `schedules.task`. It uses the `(status, expiresAt)` index (data-model.md), sends "Pack running low" once when one session is left (`SessionPackPurchase.lowBalanceNotifiedAt`, D-5) and "Pack expiring" seven days before expiry if sessions remain (`SessionPackPurchase.expiringNotifiedAt`, D-5). It loads the service with a dynamic import (patterns-trigger-dev.md)
- [ ] T125 [P] Create `packages/emails/src/templates/SessionPackLowBalance.tsx` and `SessionPackExpiring.tsx`. Each shows the manage link to the buyer only (FR-013, contracts Emails table), and the strings go in `packages/i18n/locales/en/common.json`
- [ ] T126 [P] Add a flag-off regression test in `packages/features/bookings/lib/service/RegularBookingService.packs.test.ts`: with the flag off, a request carrying `sessionPackPurchaseId` is refused, and a request without it behaves exactly as before (FR-040, FR-042)
- [ ] T127 [P] Verify no `include` and no `credential.key` appears in any new query or response. Run `rg -n "include:|credential.key" packages/features/session-packs packages/trpc/server/routers/publicViewer/sessionPacks packages/trpc/server/routers/viewer/sessionPacks` and fix any match
- [ ] T128 Run the quickstart scenarios S1 to S8 (`specs/001-session-packs/quickstart.md`) manually or in E2E. E2E runs only with the `ready-for-e2e` label. Record each result in `specs/001-session-packs/quickstart.md` under "Expected outcomes"
- [ ] T129 Run `yarn type-check:ci --force` and `yarn biome check --write .`, then `TZ=UTC yarn vitest run packages/features/session-packs`. Compare the result with the T001 baseline
- [ ] T130 Check the PR split against plan.md's delivery plan and CLAUDE.md size limits (500 lines, 10 code files). Split any PR that is over the limit before opening it as a draft

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup and on D-6 (schema confirmation). Blocks every user story
- **US1 (Phase 3)**: Depends on Foundational and on the R-4 spike (T004)
- **US2 (Phase 4)**: Depends on Foundational and on the R-2 spike (T005). US1 end-to-end testing needs a purchase, so US2 is needed for the full flow, but US1 can be tested with seeded purchases
- **US3 (Phase 5)**: Depends on US2 (the pack and picker exist)
- **US4 (Phase 6)**: Depends on US2 (purchases and tokens exist)
- **US5 (Phase 7)**: Depends on US1 (the claim exists)
- **US6 (Phase 8)**: Depends on US2 (purchases and the host area exist)
- **US7 (Phase 9)**: Depends on US1 (the claim exists)
- **Polish (Phase 10)**: Depends on the stories it covers

### Within Each User Story

- Repository before domain service, domain service before tRPC procedure, procedure before UI
- Claim and resolution before the booking request change
- Tests written alongside, and passing before the checkpoint

### Parallel Opportunities

- Phase 1: T002 and T003 run in parallel
- Phase 2: T011, T012 and T013 run in parallel. T014 to T017 run in parallel. T021 and T023 can run in parallel
- Within US1: T026 and T027 run in parallel. T050 and T051 run in parallel
- Within US2: T060 and T064 can be parallel (different files). T065 runs in parallel with T064
- US5, US6 and US7 can run in parallel once US1 and US2 are complete

---

## Implementation Strategy

### MVP First (User Story 1 and the minimum of User Story 2)

1. Complete Phase 1 and Phase 2 (after D-6 confirmation)
2. Complete the R-4 spike (T004) and the R-2 spike (T005)
3. Complete Phase 3 (US1), seeding a purchase for the test
4. Complete the US2 purchase path (T060 to T067 and T070 to T071)
5. **STOP and VALIDATE** with quickstart S1 and S2

### Incremental Delivery

1. Foundation, then US1 and US2: the core value, behind the disabled flag
2. US3 and US4: multi-host and members
3. US5: reschedule, cancel and return
4. US6 and US7: holders, recurring and seated
5. Polish: scheduled notifications and the final checks

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to its user story for traceability
- Each story has its own checkpoint, so it can be checked on its own
- Stop and record an answer in `research.md` whenever R-2 or R-4 changes the plan
- Each `data-model.md` constrained field is cited in at least one implementing task (T007, T009, T055, T060, T062, T111, T086)
- Commit after each task or logical group, using conventional commits
</content>
