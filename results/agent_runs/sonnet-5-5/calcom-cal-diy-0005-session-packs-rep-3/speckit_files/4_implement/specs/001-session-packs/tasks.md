---

description: "Task list for Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (host-trpc.md, public-http.md, booking-integration.md, emails-and-events.md), quickstart.md

**Tests**: Included. The plan commits to unit and integration tests per slice, and the repository requires 80%+ coverage on new code (`agents/rules/testing-coverage-requirements.md`). Integration tests (`*.integration-test.ts`) cover concurrency and ledger invariants (SC-003, SC-004).

**Organization**: Tasks are grouped by user story. Plan.md "Delivery Slicing" asks for small, separately mergeable PRs, so the Foundational phase and each story phase below are PR boundaries. Split a story further if a PR would pass 500 lines or 10 code files.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US8)
- Constrained fields are cited as `data-model.md` `Entity.field`. The canonical rule lives there, so do not restate it in code comments or tasks.

## Path Conventions

Monorepo paths from plan.md "Source Code". `FEAT` = `packages/features/session-packs`. `WEB` = `apps/web`. Repository files follow `Prisma<Entity>Repository.ts`, service files `<Name>Service.ts`. Imports go directly to source files (no barrels). Prisma queries use `select`, never `include`. Services throw `ErrorWithCode`, and only the tRPC router layer uses `TRPCError`. Every new UI or email string goes into `packages/i18n/locales/en/common.json`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffolding with no behaviour.

- [X] T001 Create the vertical-slice directory skeleton with `repositories/`, `services/`, `lib/`, `lib/tasker/`, `di/` under `packages/features/session-packs/` (git does not track empty directories, so each directory is created by the first task that adds a file to it)
- [X] T002 [P] Add `session-packs` to `AppFlags` in `packages/features/flags/config.ts` (type only, per research R7)
- [X] T003 [P] Add session-pack entries to the `ErrorCode` enum in `packages/lib/errorCodes.ts`: pack unusable, pack not found, archive-instead, purchase limit reached, member limit reached, adjustment invalid, proof invalid, consent not allowed, feature disabled

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, repositories, DI and shared guards that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Schema changes need maintainer approval (CLAUDE.md "Ask first"). plan.md records that approval as implied by the spec, but flag it in the PR description.

- [X] T004 Add the enums `SessionPackPurchaseStatus`, `SessionPackApprovalStatus`, `SessionPackRedemptionState`, `SessionPackAuditAction` and models `SessionPack`, `SessionPackEventType`, `SessionPackPurchase`, `SessionPackMember`, `SessionPackRedemption`, `SessionPackAuditEntry`, `SessionPackEmailProof` to `packages/prisma/schema.prisma`, with relations and indexes exactly as in `data-model.md`. Cite `data-model.md` `SessionPack.ownerId` (Restrict), `SessionPackPurchase.packId` (Restrict), `SessionPackEventType.eventTypeId` (Cascade), `SessionPackRedemption.bookingId` (SetNull). Do not add `Booking.sessionPackPurchaseId`
- [X] T005 Create the migration `packages/prisma/migrations/<timestamp>_session_packs/migration.sql` via `yarn prisma migrate dev --create-only --name session_packs`, then hand-add: CHECK constraints for `data-model.md` `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.buyerEmail`, `SessionPackMember.email`, `SessionPackEmailProof.email` (lower-case), the partial unique index on `data-model.md` `SessionPackRedemption.state` = `USED` keyed `(bookingId, coalesce(bookingSeatId,0))`, and unique `data-model.md` `SessionPackPurchase.paymentExternalId`. Depends on T004
- [X] T006 Seed the `session-packs` Feature row (OPERATIONAL, disabled) in a separate migration `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql`, following `agents/rules/data-prisma-feature-flags.md`. Depends on T005
- [X] T007 Run `yarn prisma generate` and confirm `yarn type-check:ci --force` is clean on the schema alone. Depends on T006
- [X] T008 [P] Create Zod DTOs with string-literal status unions in `packages/lib/dto/SessionPackDto.ts` (pack, pack with event types, input schemas) and `packages/lib/dto/SessionPackPurchaseDto.ts` (purchase, member, redemption, audit entry, public lookup shape). Field limits come from `data-model.md` `SessionPack.sessions`, `SessionPack.priceCents`, `SessionPack.validityDays`, `SessionPack.maxPurchasesPerEmail`, `SessionPack.slug`
- [X] T009 [P] Add `normalizeEmail` (trim and lower-case, FR-034) and the manage-token helpers (32-byte base64url generate, SHA-256 hash, constant-time compare, per research R6) in `packages/features/session-packs/lib/sessionPackTokens.ts`, citing `data-model.md` `SessionPackPurchase.manageTokenHash` and `SessionPackPurchase.buyerEmail`
- [X] T010 [P] Create the DI tokens in `packages/features/session-packs/di/tokens.ts` and register them in `packages/features/di/tokens.ts`, per `agents/rules/patterns-dependency-injection.md`
- [X] T011 [P] Implement `PrismaSessionPackRepository` in `packages/features/session-packs/repositories/PrismaSessionPackRepository.ts` (data access only: find by id, owner and slug, list by owner, create, update, archive, delete, count purchases). Cite `data-model.md` `SessionPack.slug` for the per-owner uniqueness
- [X] T012 [P] Implement `PrismaSessionPackPurchaseRepository` in `packages/features/session-packs/repositories/PrismaSessionPackPurchaseRepository.ts`: create pending, activate-if-pending (`WHERE status='PENDING_PAYMENT'`), find by uid, by manage token hash, by buyer or member email with status, list by pack with cursor, count by email for the limit (counts only the statuses stated in `data-model.md` `SessionPackPurchase.status` notes), close, adjust total
- [X] T013 [P] Implement `PrismaSessionPackRedemptionRepository` in `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.ts` with the single conditional `spendSession` UPDATE plus ledger insert, `spendMany`, return-if-USED, carry-over, list by purchase or booking, orphan search. Cite `data-model.md` `SessionPackPurchase.sessionsUsed`, `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.expiresAt`, `SessionPackRedemption.state`, `SessionPackRedemption.carriedFromId` (research R1, R2)
- [X] T014 [P] Implement `PrismaSessionPackAuditRepository` (append-only), `PrismaSessionPackMemberRepository`, `PrismaSessionPackEventTypeRepository` and `PrismaSessionPackEmailProofRepository` in `packages/features/session-packs/repositories/` (one file each). Cite `data-model.md` `SessionPackAuditEntry.note`, `SessionPackMember.email`, `SessionPackEventType.approvalStatus`, `SessionPackEmailProof.codeHash`, `SessionPackEmailProof.attempts`
- [X] T015 Create `.module.ts` and `.container.ts` DI files for every repository from T011 to T014 under `packages/features/session-packs/di/`. Depends on T010 to T014
- [X] T016 [P] Add `SessionPackFeatureGate` in `packages/features/session-packs/services/SessionPackFeatureGateService.ts` that reads the `session-packs` flag through the existing flags repository and throws the feature-disabled `ErrorWithCode` (R7). Add its DI module and container
- [X] T017 [P] Add a rate-limit helper in `packages/features/session-packs/lib/sessionPackRateLimit.ts` wrapping `packages/lib/rateLimit.ts` `checkRateLimitAndThrowError` with per-IP and per-email identifiers for checkout, proof request, proof verify, lookup, manage lookup and recovery (R11, FR-012)
- [X] T018 Repository integration test `packages/features/session-packs/repositories/PrismaSessionPackRedemptionRepository.integration-test.ts`: 1,000 concurrent `spendSession` calls against a purchase with N sessions never exceed N, and the partial unique index rejects a second USED row per booking (SC-003). Depends on T015

**Checkpoint**: Schema, ledger primitives, DI and guards ready. Stories can now start.

---

## Phase 3: User Story 1 - Host defines and sells a pack (Priority: P1) 🎯 MVP

**Goal**: A host publishes a pack and a stranger buys it through a pack-capable payment app, and the purchase activates exactly once.

**Independent Test**: One host, one covered event type, a test payment app. Create a pack, buy it from the public page, confirm the purchase becomes ACTIVE only after the confirmation call (sent twice, one email), the buyer is emailed, and the host sees the buyer.

### Tests for User Story 1

- [X] T019 [P] [US1] Unit tests for `SessionPackService` (validation limits, slug uniqueness, delete refused with purchases, archive, duplicate) in `packages/features/session-packs/services/SessionPackService.test.ts`
- [X] T020 [P] [US1] Unit tests for `SessionPackPurchaseService` (checkout creates PENDING_PAYMENT from pack price not client input, per-email limit counts only ACTIVE and CLOSED, idempotent activation, expiry from validity) in `packages/features/session-packs/services/SessionPackPurchaseService.test.ts`
- [X] T021 [P] [US1] Integration test: activation delivered twice activates once and enqueues one email, in `packages/features/session-packs/services/SessionPackPurchaseService.integration-test.ts`
- [X] T022 [P] [US1] Unit test for the Stripe confirmation endpoint (signature check, `checkout.session.completed`, replay) in `packages/app-store/stripepayment/api/webhook.test.ts`

### Implementation for User Story 1

- [X] T023 [US1] Implement `SessionPackService` in `packages/features/session-packs/services/SessionPackService.ts`: create, update (never touches existing purchases except the covered list, FR-005), duplicate, archive, unarchive, delete (archive-instead error), list, get. Validate against `data-model.md` `SessionPack.sessions`, `SessionPack.priceCents`, `SessionPack.currency`, `SessionPack.validityDays`, `SessionPack.paymentAppSlug`, `SessionPack.maxPurchasesPerEmail`. Add DI module and container. Depends on T015, T016
- [X] T024 [P] [US1] Add the optional pack-checkout capability type (`createPackCheckout`, `supportsPackCheckout`) to `packages/types/PaymentService.d.ts` and the app metadata type in `packages/types/App.d.ts` (R4)
- [X] T025 [P] [US1] Add the activation callback interface and registry in `packages/lib/sessionPackActivation.ts` (app-store calls it, the web layer registers the implementation, so app-store never imports features, R4)
- [X] T026 [US1] Implement `createPackCheckout` for Stripe in `packages/app-store/stripepayment/lib/PaymentService.ts` using the host's existing credentials (never exposing `credential.key`), and set `supportsPackCheckout` in `packages/app-store/stripepayment/_metadata.ts`. Depends on T024
- [X] T027 [US1] Add the Stripe confirmation endpoint `packages/app-store/stripepayment/api/webhook.ts` (verify signature with the app's webhook secret, handle `checkout.session.completed`, call the callback from T025) and export it in `packages/app-store/stripepayment/api/index.ts`. Depends on T025, T026
- [X] T028 [US1] Implement `SessionPackPurchaseService` in `packages/features/session-packs/services/SessionPackPurchaseService.ts`: `startCheckout` (limit check, pending purchase with price and currency snapshot, manage token generation, calls the app's `createPackCheckout`), `activate(externalId)` (idempotent, sets expiry from `data-model.md` `SessionPack.validityDays`, `activatedAt`, audit `ACTIVATED`, enqueue the email once), `addManual` is deferred to US6. Cite `data-model.md` `SessionPackPurchase.status`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.paymentExternalId`, `SessionPackPurchase.priceCents`. Depends on T012, T023, T024
- [X] T029 [US1] Register the activation callback implementation at the web layer in `apps/web/lib/sessionPacks/registerSessionPackActivation.ts` and import it where the Stripe webhook route is mounted. Depends on T025, T028
- [X] T030 [P] [US1] Create the "Pack purchased" email template (pack, sessions, expiry, manage link) in `packages/emails/templates/session-pack-purchased-email.ts` and `packages/emails/src/templates/SessionPackPurchasedEmail.tsx`, and a send function in `packages/emails/email-manager.ts`
- [X] T031 [US1] Implement the `sessionPacks.sendEmail` tasker (types, Tasker, Trigger and Sync taskers, `schemaTask` with queue and retry config) in `packages/features/session-packs/lib/tasker/` per `agents/rules/patterns-trigger-dev.md`, idempotent per purchase and kind, with only the purchased email wired for now. Depends on T028, T030
- [X] T032 [US1] Build the host tRPC router `viewer.sessionPacks` for `list`, `get`, `create`, `update`, `duplicate`, `archive`, `unarchive`, `delete`, `paymentApps` in `packages/trpc/server/routers/viewer/sessionPacks/` (`_router.ts`, `*.handler.ts`, `*.schema.ts`), each checking the flag and ownership, and register it in the viewer router. Depends on T023
- [X] T033 [P] [US1] Add the `/api/session-packs/checkout` route handler in `apps/web/app/api/session-packs/checkout/route.ts` (Zod body `{ packId, name, email }`, flag check, rate limit, refuse on limit, archived or no bookable event type). Depends on T017, T028
- [X] T034 [P] [US1] Build the host Packs list and editor UI (all fields, payment app select, archive and delete with the archive-instead prompt) in `apps/web/app/(use-page-wrapper)/packs/page.tsx`, `apps/web/app/(use-page-wrapper)/packs/[id]/page.tsx` and `apps/web/modules/session-packs/views/`, with tRPC hooks in `apps/web/modules/session-packs/hooks/`. Permission checks in `page.tsx`, not layout. Depends on T032
- [X] T035 [P] [US1] Build the sales page `apps/web/app/(booking-page-wrapper)/packs/[user]/[slug]/page.tsx` (details, covered event types grouped by host with name and avatar, name and email form, 404 when archived or flag off) with its view in `apps/web/modules/session-packs/views/`. Depends on T033
- [X] T036 [US1] List the host's non-archived packs on the public profile page (`apps/web/modules/users/views/users-public-view.tsx`, behind the flag). Depends on T035
- [X] T037 [US1] Add the Packs navigation entry (visible only with the flag on and an installed payment app) in `packages/features/shell/navigation/Navigation.tsx`. Depends on T034
- [X] T038 [US1] Add all US1 UI and email strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 is functional and testable alone (single-host packs, Stripe).

---

## Phase 4: User Story 2 - Client books with a pack (Priority: P1)

**Goal**: A client with a proven email sees "Your sessions", books with the pack without payment, and one session is spent atomically.

**Independent Test**: With an ACTIVE pack (seeded or from US1), verify the email on a fresh device, book, and confirm no payment is created, the booking is paid, and the count drops by one. An unverified email reveals nothing (SC-005).

### Tests for User Story 2

- [X] T039 [P] [US2] Unit tests for `SessionPackEmailProofService` (code hashed, 10 minute expiry, attempt limit, constant response, cookie signing and tamper rejection) in `packages/features/session-packs/services/SessionPackEmailProofService.test.ts`
- [X] T040 [P] [US2] Unit tests for `SessionPackRedemptionService.spend` and the eligibility rules (FR-015: expired, closed, exhausted, uncovered event type, wrong email, no proof, all give the same error) in `packages/features/session-packs/services/SessionPackRedemptionService.test.ts`
- [X] T041 [P] [US2] Contract test for `lookup`: responses for no pack, unproven pack and proven pack are identical where required, byte for byte (SC-005), in `apps/web/app/api/session-packs/lookup/route.test.ts`
- [X] T042 [P] [US2] Integration test: concurrent bookings against one remaining session, exactly one succeeds, and a failure after the spend rolls back the spend, in `packages/features/bookings/lib/handleNewBooking/sessionPack.integration-test.ts`

### Implementation for User Story 2

- [X] T043 [US2] Implement `SessionPackEmailProofService` in `packages/features/session-packs/services/SessionPackEmailProofService.ts` (`request` sends a 6-digit code only if packs exist but always returns the same result, `verify` checks hash and attempts, then issues proof) with the signed 30-day HTTP-only cookie helper in `packages/features/session-packs/lib/sessionPackDeviceProof.ts` that holds proven emails. Cite `data-model.md` `SessionPackEmailProof.codeHash`, `SessionPackEmailProof.expiresAt`, `SessionPackEmailProof.attempts`, `SessionPackEmailProof.consumedAt`. Add DI. Depends on T015
- [X] T044 [P] [US2] Create the "Proof code" email template in `packages/emails/templates/session-pack-proof-code-email.ts` and `packages/emails/src/templates/SessionPackProofCodeEmail.tsx`, with a send function in `packages/emails/email-manager.ts`
- [X] T045 [US2] Implement `SessionPackRedemptionService` in `packages/features/session-packs/services/SessionPackRedemptionService.ts`: `validateEligibility` (the FR-015 rule from `data-model.md` "Validation rules", using `SessionPackEventType.approvalStatus`, `SessionPackPurchase.status`, `SessionPackPurchase.expiresAt`, `SessionPackPurchase.sessionsUsed`) and `spend` (calls the repository's conditional update, writes audit `REDEEMED`, sets `firstRedeemedAt` once). Single generic `ErrorWithCode` "This pack can't be used for this booking." Add DI. Depends on T013, T014
- [X] T046 [US2] Implement `SessionPackLookupService` in `packages/features/session-packs/services/SessionPackLookupService.ts` (packs for a proven email covering the event type, with remaining sessions, expiry and upcoming bookings, expiring-first order, returns `{ packs: [] }` when proof is missing). Depends on T045
- [X] T047 [P] [US2] Add route handlers `apps/web/app/api/session-packs/proof/request/route.ts` (always `202 {}`), `apps/web/app/api/session-packs/proof/verify/route.ts` (`204` plus cookie, or generic `400`) and `apps/web/app/api/session-packs/lookup/route.ts`, each with flag check, Zod validation and rate limits. Depends on T017, T043, T046
- [X] T048 [US2] Add optional `sessionPack: { purchaseUid }` to `packages/features/bookings/lib/bookingCreateBodySchema.ts` and thread it through the booking input types (additive, no breaking change)
- [X] T049 [US2] Integrate into the single-booking path in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`: flag off means ignore, require server-side email proof, validate, skip payment creation, set `paid = true`, call `spend` inside the booking transaction, keep confirmation, email verification, limits, notice and seats behaviour, keep emails and webhooks outside the transaction (booking-integration.md rules 1 to 6). Depends on T045, T048
- [X] T050 [US2] Build the Booker "Your sessions" panel, pre-selected checkbox (expiring first, untickable, other pack selectable), hidden payment step and "Book with pack" button in `packages/features/bookings/Booker/components/` (new `SessionPackPanel.tsx`, wired from the booking form), calling lookup when a valid email is entered, with an inline proof-code step. Embeds must work. Depends on T047, T049
- [X] T051 [P] [US2] Add the "Paid with pack · N left" confirmation line on the booking success page (`apps/web/modules/bookings/views/bookings-single-view.tsx`) from the redemption lookup by booking. Depends on T049
- [X] T052 [P] [US2] Add the "Paid with pack" block replacing the payment block in booking emails (`packages/emails/src/templates/` booking templates and `packages/emails/templates/`), never containing the manage link (FR-021, FR-030). Depends on T049
- [X] T053 [P] [US2] Add the "Paid with pack" label to the host Bookings list item (`apps/web/modules/bookings/` list item component and its data query, selecting only what is needed). Depends on T049
- [X] T054 [US2] Add all US2 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 and US2 together deliver the core buy-and-book loop.

---

## Phase 5: User Story 3 - Reschedule and cancel without losing or duplicating sessions (Priority: P1)

**Goal**: Sessions return exactly once on every ending path, and rescheduling keeps the count unchanged.

**Independent Test**: Book with a pack, then cancel, reschedule, host request-reschedule and host reject, checking the count after each, and replay each event to confirm no double return.

### Tests for User Story 3

- [X] T055 [P] [US3] Unit tests for `returnForBooking` and `carryOver` (idempotent, seat-specific, expired purchase still returns) in `packages/features/session-packs/services/SessionPackRedemptionService.lifecycle.test.ts`
- [X] T056 [P] [US3] Integration test over cancel, double cancel, reschedule chain (original cancellation must not return), host reject, request-reschedule, and booking deletion, asserting `remaining = total − count(USED) + adjustments` after every step (SC-004), in `packages/features/bookings/lib/sessionPackLifecycle.integration-test.ts`
- [X] T057 [P] [US3] Unit test for the reconcile task (returns orphaned USED rows whose booking is CANCELLED, REJECTED or missing) in `packages/features/session-packs/lib/tasker/reconcile.test.ts`

### Implementation for User Story 3

- [X] T058 [US3] Add `returnForBooking`, `carryOver` and `findOrphans` to `SessionPackRedemptionService` (return is a conditional `USED` to `RETURNED` update, and only a changed row decrements the counter, audit `RETURNED` and `CARRIED_OVER`). Cite `data-model.md` `SessionPackRedemption.state`, `SessionPackRedemption.carriedFromId`, `SessionPackRedemption.resolvedAt`. Depends on T045
- [X] T059 [US3] Call `returnForBooking` from the client and host cancel path (`packages/features/bookings/lib/handleCancelBooking.ts`), skipping it when the cancellation is part of a reschedule
- [X] T060 [US3] Call `returnForBooking` on host rejection and decline (`packages/features/bookings/lib/handleConfirmation.ts` and the confirm tRPC handler under `packages/trpc/server/routers/viewer/bookings/`)
- [X] T061 [US3] Call `returnForBooking` on host "Request reschedule" (`packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`)
- [X] T062 [US3] Call `carryOver(originalBookingId, newBookingId)` in the reschedule branch of `RegularBookingService.ts` (detected via `rescheduleUid`), in the same transaction as the new booking, with no counter change and no spend. Depends on T049, T058
- [X] T063 [US3] Make booking deletion safe: set the `bookingUid` snapshot on `SessionPackRedemption` at spend time (T045) and ensure the user-removal and booking-delete paths leave the row for the safety net; block owner account removal while purchases have sessions left (FR-035) in the user deletion service under `packages/features/users/`. Cite `data-model.md` `SessionPackRedemption.bookingId` and `SessionPack.ownerId`
- [X] T064 [US3] Implement the `sessionPacks.reconcile` task (daily: return orphans, verify `sessionsUsed` equals the USED row count, report mismatches) in `packages/features/session-packs/lib/tasker/reconcile.ts` with config and schema per the Trigger.dev rule. Depends on T058
- [X] T065 [US3] Confirm no payment refund or charge is attempted for pack bookings on the cancel path (payment lookup is skipped when there is no `Payment` row) and add a regression test in the cancel handler test file

**Checkpoint**: P1 stories complete. The feature is a releasable MVP.

---

## Phase 6: User Story 4 - Practice coordinator sells one pack across colleagues (Priority: P2)

**Goal**: One pack covers several hosts' event types, with the event type owners' consent.

**Independent Test**: A coordinator with no event types adds two other users' event types, both stay unbookable until approved, then clients book with each instructor.

### Tests for User Story 4

- [X] T066 [P] [US4] Unit tests for `SessionPackConsentService` (own event types approved at once, other owners start PENDING, withdraw blocks new bookings but not old ones, non-owner cannot decide) in `packages/features/session-packs/services/SessionPackConsentService.test.ts`
- [X] T067 [P] [US4] Unit tests for the event type search (min 2 chars, max 20, only non-hidden individual event types of other users, no holder or revenue data for instructors) in `packages/features/session-packs/services/SessionPackService.search.test.ts`

### Implementation for User Story 4

- [X] T068 [US4] Add `searchEventTypes` to `PrismaSessionPackEventTypeRepository` (indexed, case-insensitive match on host name, username and title, `select` only, limit 20) and a `searchEventTypes` method on `SessionPackService` (R8, FR-003)
- [X] T069 [US4] Implement `SessionPackConsentService` in `packages/features/session-packs/services/SessionPackConsentService.ts` (request, approve, withdraw, list requests), cite `data-model.md` `SessionPackEventType.approvalStatus`, `SessionPackEventType.requestedAt`, `SessionPackEventType.decidedAt`. Add DI. Depends on T014
- [X] T070 [US4] Extend create and update in `SessionPackService` to set covered event types through the consent service, and stop selling a pack that has no bookable event type left (notify the host). Depends on T023, T069
- [X] T071 [P] [US4] Create the "Inclusion request" email in `packages/emails/templates/session-pack-consent-request-email.ts` and `packages/emails/src/templates/SessionPackConsentRequestEmail.tsx`, and enqueue it through the tasker from T031
- [X] T072 [US4] Add the tRPC procedures `searchEventTypes`, `consent.listRequests`, `consent.decide` to the `viewer.sessionPacks` router in `packages/trpc/server/routers/viewer/sessionPacks/` (decide is allowed only for the event type owner)
- [X] T073 [P] [US4] Add the event type picker with approval state badges to the pack editor (`apps/web/modules/session-packs/views/`) and an inclusion-requests list in the owner's settings (`apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/` new page, permission check in `page.tsx`). Depends on T072
- [X] T074 [US4] Enforce `APPROVED`, not hidden and owner not removed in `validateEligibility` and in the sales page event type list, and make host Bookings list show the label to instructors for their own event types (verifying T053 query). Depends on T045
- [X] T075 [US4] Add US4 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US4 works with US1 to US3 unchanged.

---

## Phase 7: User Story 5 - Holder manages the pack and shares it (Priority: P2)

**Goal**: The holder uses a private manage link to see sessions and manage up to 5 members, and members can book.

**Independent Test**: Add a member, verify their email on another device and book. Confirm a member cannot reach member management or receive the link.

### Tests for User Story 5

- [X] T076 [P] [US5] Unit tests for `SessionPackMemberService` (sixth member refused inside a transaction, buyer-only changes, removal keeps existing bookings, no notification sent) in `packages/features/session-packs/services/SessionPackMemberService.test.ts`
- [X] T077 [P] [US5] Tests for manage-link rotation and recovery (constant response, old token invalid, token never stored in clear) in `packages/features/session-packs/services/SessionPackPurchaseService.manage.test.ts`

### Implementation for User Story 5

- [X] T078 [US5] Implement `SessionPackMemberService` in `packages/features/session-packs/services/SessionPackMemberService.ts` (add, remove, limit enforced in a transaction, audit `MEMBER_ADDED` and `MEMBER_REMOVED`), cite `data-model.md` `SessionPackMember.email` and `SessionPackMember.name`. Add DI. Depends on T014
- [X] T079 [US5] Add `getByManageToken` and `recoverLink` (rotates the token, emails the buyer address, constant response) to `SessionPackPurchaseService`, and make a manage-link request count as email proof for the buyer address (R5, R6). Depends on T028, T043
- [X] T080 [P] [US5] Create the "Link recovery" email in `packages/emails/templates/session-pack-link-recovery-email.ts` and `packages/emails/src/templates/SessionPackLinkRecoveryEmail.tsx`, and wire it into the tasker
- [X] T081 [P] [US5] Add route handlers `apps/web/app/api/session-packs/recover/route.ts` and `apps/web/app/api/session-packs/members/route.ts` (buyer link only, Zod, flag, rate limit). Depends on T078, T079
- [X] T082 [US5] Build the manage page `apps/web/app/(booking-page-wrapper)/packs/manage/[token]/page.tsx` with its view (balance, expiry, members, past and upcoming sessions linking to booking pages, covered event types with "Book with pack" pre-selecting the pack, member forms shown only for the buyer link, link recovery form). Depends on T079, T081
- [X] T083 [US5] Make the Booker accept a pre-selected pack from the manage page (query parameter carrying the purchase uid, never the token) in `packages/features/bookings/Booker/components/SessionPackPanel.tsx`. Depends on T050, T082
- [X] T084 [US5] Ensure guests added to a booking gain no access: confirm lookup and manage paths only match `SessionPackPurchase.buyerEmail` and `SessionPackMember.email`, and add a regression test in `packages/features/session-packs/services/SessionPackLookupService.test.ts`
- [X] T085 [US5] Add US5 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US5 works independently of US6 to US8.

---

## Phase 8: User Story 6 - Host oversees holders and adjusts purchases (Priority: P2)

**Goal**: A host sees every purchase and redemption of their own packs, adds manual purchases, closes purchases and adjusts sessions with a note.

**Independent Test**: Add a manual holder, adjust sessions with a note, close the purchase, then verify booking with it is refused and the audit trail exists. A non-owner sees nothing.

### Tests for User Story 6

- [X] T086 [P] [US6] Unit tests for `addManual`, `close` and `adjustSessions` (note required, never below used, never above 100, audit before and after values, non-owner `FORBIDDEN`) in `packages/features/session-packs/services/SessionPackHolderService.test.ts`

### Implementation for User Story 6

- [X] T087 [US6] Implement `SessionPackHolderService` in `packages/features/session-packs/services/SessionPackHolderService.ts` (`list` with cursor, `addManual` active immediately with source MANUAL and audit `MANUAL_ADDED`, `close` with audit `CLOSED`, `adjustSessions` with audit `ADJUSTED`). Cite `data-model.md` `SessionPackPurchase.sessionsTotal`, `SessionPackPurchase.source`, `SessionPackAuditEntry.note`, `SessionPackAuditEntry.totalBefore`, `SessionPackAuditEntry.totalAfter`. Add DI. Depends on T012, T014
- [X] T088 [US6] Add `holders.list`, `holders.addManual`, `holders.close`, `holders.adjustSessions` to the `viewer.sessionPacks` router, owner-only, with no equivalent procedure for event type owners (FR-028). Depends on T087
- [X] T089 [US6] Build the Holders view (`apps/web/app/(use-page-wrapper)/packs/[id]/holders/page.tsx` and its view) with purchases, members, used and left, expiry, status, redemptions with booking links, and the manual add, close and adjust dialogs. Depends on T088
- [X] T090 [US6] Add US6 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US6 complete.

---

## Phase 9: User Story 7 - Recurring and seated bookings (Priority: P3)

**Goal**: Series are checked and spent as a whole, and each seat uses one session.

**Independent Test**: With 3 sessions left, 4 weekly occurrences are refused with nothing created, then 3 succeed and 0 are left. A seat booking spends one and its cancellation returns one.

### Tests for User Story 7

- [X] T091 [P] [US7] Integration test for the recurring series (4 of 3 refused with no bookings, 3 of 3 succeed, cancelling one returns one) in `packages/features/bookings/lib/service/RecurringBookingService.sessionPack.integration-test.ts`
- [X] T092 [P] [US7] Integration test for seats (one session per seat keyed by `bookingSeatId`, cancelling a seat returns only that one) in `packages/features/bookings/lib/handleSeats/sessionPack.integration-test.ts`

### Implementation for User Story 7

- [X] T093 [US7] Add `spendMany` to `SessionPackRedemptionService` (one transaction, all or nothing, N pre-computed occurrences) and use it in `packages/features/bookings/lib/service/RecurringBookingService.ts`, failing before any occurrence is created. Cite `data-model.md` `SessionPackPurchase.sessionsUsed` and `SessionPackPurchase.sessionsTotal`. Depends on T045, T049
- [X] T094 [US7] Handle seat bookings in `packages/features/bookings/lib/handleSeats/` (spend per attendee seat keyed by `SessionPackRedemption.bookingSeatId`, return the seat's redemption on seat cancellation). Cite `data-model.md` `SessionPackRedemption.bookingSeatId`. Depends on T058, T049
- [X] T095 [US7] Cap recurring occurrences at sessions left in the Booker (`packages/features/bookings/Booker/components/` recurring selector and `SessionPackPanel.tsx`). Depends on T050
- [X] T096 [US7] Add US7 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US7 complete.

---

## Phase 10: User Story 8 - Reminder emails and rollout (Priority: P3)

**Goal**: Once-only low and expiring reminders, plus a working instance switch.

**Independent Test**: Bring a pack to one session left and another to 7 days before expiry, run the scan, expect one email each, none on a second run. With the flag off, Packs entries, sales pages and booking integration disappear.

### Tests for User Story 8

- [X] T097 [P] [US8] Unit tests for `SessionPackReminderService` (low notice once even after return and re-spend, expiring notice only with sessions left and an expiry, marker set before enqueue) in `packages/features/session-packs/services/SessionPackReminderService.test.ts`
- [X] T098 [P] [US8] Test that with the flag off every public route, tRPC procedure, the lookup and the booking integration behave as if packs do not exist, in `packages/features/session-packs/services/SessionPackFeatureGateService.test.ts`

### Implementation for User Story 8

- [X] T099 [US8] Implement `SessionPackReminderService` in `packages/features/session-packs/services/SessionPackReminderService.ts`, setting `data-model.md` `SessionPackPurchase.lowNoticeSentAt` and `SessionPackPurchase.expiringNoticeSentAt` atomically before sending, plus expired-unused session counting for FR-036. Add DI. Depends on T012
- [X] T100 [P] [US8] Create "Pack running low" and "Pack expiring" email templates in `packages/emails/templates/` and `packages/emails/src/templates/` (`SessionPackRunningLowEmail.tsx`, `SessionPackExpiringEmail.tsx`) and send functions in `packages/emails/email-manager.ts`
- [X] T101 [US8] Add the `sessionPacks.reminderScan` (daily) and trigger on the spend path for the low notice, in `packages/features/session-packs/lib/tasker/`, with config, schema and retry per the Trigger.dev rule. Depends on T031, T099, T100
- [X] T102 [P] [US8] Add the `sessionPacks.discardPending` (hourly, `PENDING_PAYMENT` older than 24h to `DISCARDED`) and `sessionPacks.purgeProofs` (daily) tasks in `packages/features/session-packs/lib/tasker/`. Cite `data-model.md` `SessionPackPurchase.status` and `SessionPackEmailProof.expiresAt`
- [X] T103 [US8] Gate every entry point with `SessionPackFeatureGate`: sales and manage pages (404), route handlers, tRPC procedures, Booker lookup, booking integration, navigation and profile listing. Audit by search for any ungated pack entry point. Depends on T016
- [X] T104 [US8] Add optional `sessionPackPurchaseId` (public uid) to the booking webhook payload builder in `packages/features/webhooks/lib/` with no manage link or code and no new trigger types (FR-033, R13), plus a test
- [X] T105 [US8] Record the FR-036 product measures (packs created, purchases per pack, share of bookings on covered event types made with a pack, time to first booking from `firstRedeemedAt`, expired unused sessions) as an admin query in `packages/features/session-packs/services/SessionPackMetricsService.ts`, with a test
- [X] T106 [US8] Add US8 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All stories complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T107 [P] (Not done: optional per R4, only Stripe is pack-capable so the other apps stay unlisted in `paymentApps`) Add other pack-capable payment apps if time allows (`packages/app-store/paypal`, `alby`, `hitpay`, `btcpayserver`: `createPackCheckout` and confirmation callback). Optional per app (R4), so skipping leaves those apps unlisted in `paymentApps`
- [X] T108 [P] Playwright E2E for sell, verify, book and cancel in `apps/web/playwright/session-packs.e2e.ts` (runs only with the `ready-for-e2e` label)
- [X] T109 Security review: no `credential.key` in any query or response, price and currency never taken from the client, tokens and codes never logged, constant responses for proof, lookup and recover (SC-005)
- [X] T110 Performance review: pack lookup is one indexed query, the event type search is capped, no nested iteration over holders or redemptions
- [X] T111 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn test`, and fix findings
- [ ] T112 (Not done: needs a running database, a payment app and a browser, none of which exist in this environment) Run the `quickstart.md` manual scenarios 1 to 9 and record results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: none
- **Foundational (2)**: after Setup, blocks every story
- **US1 (3)**: after Foundational
- **US2 (4)**: after Foundational. Needs a purchase to exist, which tests can seed, or use US1 for the full path
- **US3 (5)**: after US2 (extends the redemption service and booking path)
- **US4 (6)**: after US1 (extends pack editing and the approval rule in US2's eligibility)
- **US5 (7)**: after US1 and US2 (proof service, Booker panel)
- **US6 (8)**: after Foundational. Independent of US2 to US5 except for shared router files
- **US7 (9)**: after US2 and US3
- **US8 (10)**: after US1 (tasker, email) and US2 (spend)
- **Polish (11)**: after the desired stories

### Within Each Story

Tests, then services, then endpoints and routers, then UI. Schema, repositories and DI come only from Phase 2.

### Parallel Opportunities

- T002 and T003 in Setup, and T008 to T014, T016, T017 in Foundational (different files)
- Within US1: T019 to T022, then T024 and T025, T030, T033 to T035
- Within US2: T039 to T042, then T044, T047, T051 to T053
- US6 can proceed in parallel with US2 to US5 once Phase 2 is done
- Shared files that block parallelism: `RegularBookingService.ts` (T049, T062, T093, T094), `SessionPackRedemptionService.ts` (T045, T058, T093), the tRPC router (T032, T072, T088), `email-manager.ts`, and `common.json`

## Parallel Example: User Story 1

```bash
Task: "Unit tests for SessionPackService in packages/features/session-packs/services/SessionPackService.test.ts"
Task: "Unit tests for SessionPackPurchaseService in packages/features/session-packs/services/SessionPackPurchaseService.test.ts"
Task: "Unit test for the Stripe confirmation endpoint in packages/app-store/stripepayment/api/webhook.test.ts"

Task: "Pack-checkout capability type in packages/types/PaymentService.d.ts"
Task: "Activation callback registry in packages/lib/sessionPackActivation.ts"
Task: "Pack purchased email template in packages/emails/templates/session-pack-purchased-email.ts"
```

## Implementation Strategy

### MVP First (US1 to US3)

1. Phase 1 and 2 (flag, schema, ledger primitives)
2. US1 (sell), then US2 (book), then US3 (cancel and reschedule safety). The three P1 stories are inseparable for release, since selling without safe lifecycle handling could lose or duplicate paid sessions
3. Validate with the quickstart scenarios 1 to 4, leave the flag off by default

### Incremental Delivery

Follow plan.md "Delivery Slicing": schema and flag (Phase 1 to 2), pack definitions and purchase (US1), email proof, panel and spend (US2), return and carry-over (US3), consent (US4), holders and members (US5, US6), recurring and seated (US7), reminders, metrics and rollout (US8). Keep each PR under 500 lines and 10 code files by splitting a phase further at the service, router and UI boundaries.

## Notes

- Never edit `*.generated.ts` files. If registering the Stripe webhook route needs app-store generated output, change the generator inputs and re-run the app-store CLI.
- Booking-handler edits (T049, T059 to T062, T093, T094) carry the main risk (research R3). Keep each hook small, and rely on T064 as the safety net.
- Commit after each task or logical group, using conventional commits.
