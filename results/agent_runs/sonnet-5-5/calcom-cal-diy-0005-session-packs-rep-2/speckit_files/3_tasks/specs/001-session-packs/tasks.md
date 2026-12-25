---

description: "Task list for Session Packs"
---

# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan requires Vitest unit and integration tests per slice (80% coverage on new code, concurrency and cancel-route tests) and a Playwright E2E for buy → book → cancel.

**Organization**: Grouped by user story. Stories US1–US3 are all P1 and, per the plan, US2 (claim) and US3 (release) MUST ship together before the `session-packs` flag is enabled for anyone.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US8)
- Constrained fields cite `data-model.md` and the exact `Entity.field`; the canonical constraint lives there and is not restated.

## Path Conventions

Monorepo paths from plan.md: `packages/prisma`, `packages/lib/dto`, `packages/features/packs`, `packages/features/bookings`, `packages/trpc/server/routers/viewer/packs`, `packages/app-store/stripepayment`, `packages/emails`, `apps/web`. All code follows CLAUDE.md (`select` not `include`, `ErrorWithCode` outside tRPC, DI via moduleLoader, no barrel imports, no `as any`, strings in `packages/i18n/locales/en/common.json`). Each phase group maps to the plan's Delivery Slices and should be its own draft PR (≤500 lines / ≤10 code files where possible).

---

## Phase 1: Setup (Shared Infrastructure) — Slice 1

**Purpose**: Schema, flag and DTOs. Schema changes require maintainer sign-off before merge ("Ask first").

- [ ] T001 Add enum `PackPurchaseStatus` and models `Pack`, `PackEventType`, `PackPurchase`, `PackMember`, `PackRedemption`, `PackAuditEntry`, `PackEmailProof` to `packages/prisma/schema.prisma` per data-model.md, including all indexes, unique keys and `Restrict`/`Cascade` relations (and the `Booking`/`EventType`/`User` back-relations)
- [ ] T002 Create migration `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql` with the generated DDL, the CHECK constraint on data-model.md `PackPurchase.sessionsUsed` (against `sessionsTotal`), the unique index on data-model.md `PackPurchase.externalPaymentId`, and the `session-packs` Feature seed (`OPERATIONAL`, disabled, `ON CONFLICT DO NOTHING`) per `agents/rules/data-prisma-feature-flags.md`
- [ ] T003 [P] Add `"session-packs"` to `AppFlags` in `packages/features/flags/config.ts`
- [ ] T004 [P] Extend zod `userMetadata` with `packSharing.allowedOwnerIds: number[]` (default empty) in `packages/prisma/zod-utils.ts`
- [ ] T005 [P] Create `packages/lib/dto/pack.ts` with zod schemas and types `PackDto`, `PackPurchaseForHolderDto`, `PackPurchaseForLookupDto`, `PackPurchaseForManageDto`, using string-literal unions for `PackPurchaseStatus`, audit `action` and `actorType` (data-model.md `PackPurchase.status`, `PackAuditEntry.action`, `PackAuditEntry.actorType`)
- [ ] T006 Run `yarn prisma generate` and confirm `yarn type-check:ci --force` passes with the new models

---

## Phase 2: Foundational (Blocking Prerequisites) — Slice 2 (part)

**Purpose**: Repositories, DI wiring, shared errors and utilities used by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T007 [P] Create `PrismaPackRepository` in `packages/features/packs/repositories/PrismaPackRepository.ts` (CRUD, find by owner/slug, archive, count purchases; `select` only)
- [ ] T008 [P] Create `PrismaPackPurchaseRepository` in `packages/features/packs/repositories/PrismaPackPurchaseRepository.ts` (create pending/manual, find by uid, find by `lower(buyerEmail)`+status, guarded `PENDING_PAYMENT → ACTIVE` update, close, adjust total, member add/remove/count; data-model.md `PackPurchase.buyerEmail`, `PackMember.email`)
- [ ] T009 [P] Create `PrismaPackRedemptionRepository` in `packages/features/packs/repositories/PrismaPackRedemptionRepository.ts` with primitives that accept a transaction client: guarded claim `UPDATE … sessionsUsed + 1 … WHERE status='ACTIVE' AND sessionsUsed < sessionsTotal AND (expiresAt IS NULL OR expiresAt > now())` (data-model.md `PackPurchase.sessionsUsed`, `PackPurchase.sessionsTotal`, `PackPurchase.expiresAt`), insert redemption (data-model.md `PackRedemption.seatKey`, `PackRedemption.bookingId`), release `WHERE returnedAt IS NULL`, re-point on carry-over, find unreturned redemptions for cancelled/rejected bookings
- [ ] T010 [P] Create `PrismaPackEmailProofRepository` in `packages/features/packs/repositories/PrismaPackEmailProofRepository.ts` (create, increment attempts, consume, purge expired; data-model.md `PackEmailProof.attempts`, `PackEmailProof.expiresAt`)
- [ ] T011 [P] Create `PrismaPackAuditRepository` in `packages/features/packs/repositories/PrismaPackAuditRepository.ts` (insert entry, list by purchase; data-model.md `PackAuditEntry.balanceBefore`, `PackAuditEntry.balanceAfter`)
- [ ] T012 Add `PackNotUsable` (and other pack codes needed) to `packages/lib/errorCodes.ts` and confirm `errorConversionMiddleware` maps them
- [ ] T013 Create DI `packages/features/packs/di/tokens.ts`, import into `packages/features/di/tokens.ts`, and add `*.module.ts` for each repository from T007–T011 using `bindModuleToClassOnToken`
- [ ] T014 [P] Create `packages/features/packs/lib/constants.ts` (device-token and code TTLs, 24 h pending-ignore window, member max, notice thresholds; values taken from spec/research, not from data-model constraints)
- [ ] T015 [P] Create `packages/features/packs/lib/manageToken.ts`: 32-byte random code, SHA-256 hash for `PackPurchase.manageCodeHash`, encrypt/decrypt with `CALENDSO_ENCRYPTION_KEY` for `PackPurchase.manageCodeEncrypted` (research R7), plus unit test `manageToken.test.ts`
- [ ] T016 [P] Create `PackPaymentGateway` interface in `packages/features/packs/lib/PackPaymentGateway.ts` (create checkout, list supporting apps) with no app-store imports (research R2)

**Checkpoint**: Foundation ready — user story work can begin.

---

## Phase 3: User Story 1 — Host defines a pack and a client buys it (P1) 🎯 MVP

**Goal**: Hosts create/edit/duplicate/archive/delete packs, sell through Stripe, add manual holders; buyers get the purchase email.

**Independent Test**: Create a pack, buy it via Stripe test payment, confirm ACTIVE with correct sessions and expiry, one email, holder visible; add a manual holder and confirm it is active at once; replayed webhook changes nothing.

### Tests for User Story 1

- [ ] T017 [P] [US1] Unit tests for `PackService` (validation of data-model.md `Pack.sessions`, `Pack.priceCents`, `Pack.validityDays`, `Pack.maxPurchasesPerEmail`, `Pack.slug`; delete refused with purchases; archive; duplicate slug) in `packages/features/packs/services/PackService.test.ts`
- [ ] T018 [P] [US1] Unit tests for `PackPurchaseService` (per-email limit case-insensitive and ignoring abandoned pending; price snapshot comparison; activation idempotency; amount/currency mismatch leaves pending; manual add active) in `packages/features/packs/services/PackPurchaseService.test.ts`
- [ ] T019 [P] [US1] Webhook contract test for pack branch (duplicate, out-of-order, mismatch, signature) in `apps/web/test/stripe-pack-webhook.test.ts`

### Implementation for User Story 1

- [ ] T020 [US1] Implement `PackService` in `packages/features/packs/services/PackService.ts` (create/update/duplicate/archive/unarchive/delete, owner check, payment app must be an installed gateway-capable app of the owner via `paymentAppSlug` selecting only `id`, `appId`, `type`; edits never alter existing purchases; FR-001/002/004)
- [ ] T021 [US1] Implement `PackPurchaseService` in `packages/features/packs/services/PackPurchaseService.ts`: `startCheckout` (limit check, price/currency snapshot into data-model.md `PackPurchase.priceCentsAtPurchase` and `PackPurchase.currencyAtPurchase`, pending purchase, manage code), `activate` (guarded update, expiry from `Pack.validityDays`, only enqueue email when a row changed), `addManual` (isManual, `PackPurchase.paymentAppSlug` null, active at once)
- [ ] T022 [P] [US1] Add `PackService.module.ts`/`.container.ts` and `PackPurchaseService.module.ts`/`.container.ts` in `packages/features/packs/di/`
- [ ] T023 [P] [US1] Create `PackTasker`, `PackTriggerTasker`, `PackSyncTasker`, `types.ts` and `trigger/{config,schema,send-pack-purchased}.ts` under `packages/features/packs/lib/tasker/` per `agents/rules/patterns-trigger-dev.md`
- [ ] T024 [P] [US1] Create `PackNotificationService` (purchased email only for now) in `packages/features/packs/services/PackNotificationService.ts` and its DI module/container
- [ ] T025 [P] [US1] Create the Pack purchased email template `packages/emails/templates/pack-purchased-email.ts` + `packages/emails/src/templates/PackPurchasedEmail.tsx` with pack, sessions, expiry and manage link (FR-026) and register in `packages/emails/email-manager.ts`
- [ ] T026 [US1] Implement `createPackCheckout()` in `packages/app-store/stripepayment/lib/packCheckout.ts` carrying `metadata.packPurchaseUid`, and a Stripe `PackPaymentGateway` implementation; expose via the app's service map without importing `packages/features`
- [ ] T027 [US1] Add the pack branch to `apps/web/pages/api/stripe/webhook.ts` routing events with `metadata.packPurchaseUid` to `PackPurchaseService.activate()` per contracts/payment-webhook.md; export what the handler needs through `packages/platform/libraries/index.ts` only if API v2 requires it
- [ ] T028 [US1] Create host tRPC router `packages/trpc/server/routers/viewer/packs/_router.tsx` with `list`, `create`, `update`, `duplicate`, `archive`, `unarchive`, `delete`, `paymentApps`, `holders`, `addHolder` handlers and zod schemas (flag-gated per contracts/host-trpc.md); register in `packages/trpc/server/routers/viewer/_router.tsx`
- [ ] T029 [US1] Create public tRPC router `packages/trpc/server/routers/viewer/packs/public/` with rate-limited `startCheckout` (contracts/public-routes.md) using `checkRateLimitAndThrowError`
- [ ] T030 [P] [US1] Host UI: Packs list and editor (sessions, price/currency, validity, payment app, limit, archive/duplicate/delete) in `apps/web/app/(use-page-wrapper)/(main-nav)/packs/` and `apps/web/modules/packs/views/`, hooks in `apps/web/modules/packs/hooks/`; add Packs nav item
- [ ] T031 [P] [US1] Host UI: Holders list with Add holder in `apps/web/modules/packs/views/pack-holders-view.tsx` (paginated, default 25, single grouped query, no O(n²))
- [ ] T032 [P] [US1] Sales page `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` + view (404 if archived or flag off; name/email form; pending-state message; payment app removed pauses sales)
- [ ] T033 [P] [US1] Add **Packs** tab to the public profile in `apps/web/modules/users/views/` hiding archived packs immediately (FR-005)
- [ ] T034 [US1] Add all US1 UI and email strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: A host can sell packs and see holders (limited to covered event types by owner only until US4 picker).

---

## Phase 4: Email proof and lookup (US2 prerequisite) — Slice 5

**Purpose**: FR-014/SC-005 privacy gate. Treated as part of US2's delivery; labelled [US2].

- [ ] T035 [P] [US2] Unit tests for `PackEmailProofService` (always `{sent:true}`, 6-digit code hashed, 10 min expiry, 5 attempts then invalidated, HMAC device token bound to lowercase email, 30-day expiry) in `packages/features/packs/services/PackEmailProofService.test.ts`
- [ ] T036 [P] [US2] Privacy tests for `PackLookupService` proving identical response shape and `proofRequired` for emails with/without packs, with/without token (SC-005), in `packages/features/packs/services/PackLookupService.test.ts`
- [ ] T037 [US2] Implement `PackEmailProofService` in `packages/features/packs/services/PackEmailProofService.ts` (issue/verify, same DB work and deferred send for both cases, token signed with `NEXTAUTH_SECRET`) and DI
- [ ] T038 [US2] Implement `PackLookupService` in `packages/features/packs/services/PackLookupService.ts` (active unexpired purchases as buyer or member, case-insensitive, one indexed query on `lower(email)`, covering packs first, soonest expiry first with no-expiry last, upcoming sessions, re-validates consent and event-type visibility; never returns manage code) and DI
- [ ] T039 [P] [US2] Create proof email template `packages/emails/templates/pack-email-proof-email.ts` and `PackEmailProofEmail.tsx`; add a dispatch task to the PackTasker
- [ ] T040 [US2] Add public tRPC `requestProof`, `verifyProof`, `lookup` with per-IP and per-email-hash rate limits per contracts/pack-lookup-and-proof.md in `packages/trpc/server/routers/viewer/packs/public/`
- [ ] T041 [US2] Add proof-purge and structure for the cron route `apps/web/app/api/cron/packs/route.ts` (protected like other crons with `CRON_API_KEY`; purge expired `PackEmailProof`)
- [ ] T042 [US2] Add i18n strings for proof/lookup in `packages/i18n/locales/en/common.json`

---

## Phase 5: User Story 2 — Client books with a pack (P1) — Slice 6

**Goal**: Booker panel, atomic claim inside the booking transaction, no payment step.

**Independent Test**: With an active purchase, book a covered paid event type with the buyer's email on a proven device: no payment step, session used, booking marked paid with the pack; two simultaneous bookings with one session left yield exactly one success.

### Tests for User Story 2

- [ ] T043 [P] [US2] Concurrency integration test (1 session left, parallel claims → exactly one success; overspend never) in `packages/features/packs/services/PackRedemptionService.integration.test.ts`
- [ ] T044 [P] [US2] Booking handler tests for pack booking: refusal cases (inactive, expired, not covering, none left, email not buyer/member, invalid proof token) all return `PackNotUsable`; claim and booking roll back together; confirmation-required still applies in `packages/features/bookings/lib/handleNewBooking/test/pack-booking.test.ts`
- [ ] T045 [P] [US2] Test that API v1/v2 and platform entry points strip/ignore `packPurchaseUid` (FR-033) in `packages/features/bookings/lib/handleNewBooking/test/pack-booking-api-stripped.test.ts`

### Implementation for User Story 2

- [ ] T046 [US2] Implement `PackRedemptionService.claim` in `packages/features/packs/services/PackRedemptionService.ts`: validates purchase active/unexpired, event-type coverage via `PackEventType`, owner consent, booker email is buyer or member with valid proof token, then calls the repository guarded claim and insert; all failures throw `ErrorWithCode(PackNotUsable)` without detail; DI module/container
- [ ] T047 [US2] Add optional `packPurchaseUid` and `packProofToken` to the booking body schema with stripping and `allowPacks: false` for non-web/embed routes in `packages/features/bookings/lib/dto/types.ts` and the API v1/v2 body schemas' pass-through (contracts/booking-create.md)
- [ ] T048 [US2] Call `PackRedemptionService.claim` inside the existing `$transaction` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, set `paid = true`, skip payment creation in the payment flow of `handleNewBooking`, keep confirmation/email-verification/limit/notice/seat rules; resolve research R3 open point (side effects run after commit)
- [ ] T049 [US2] Post-commit work in the booking service: audit entries (`REDEEMED`), running-low check, notifications dispatched via `PackTasker` with errors caught and logged (FR-019) in `packages/features/bookings/lib/service/RegularBookingService.ts` and `PackNotificationService`
- [ ] T050 [P] [US2] Booker `YourSessions` panel in `packages/features/bookings/Booker/components/YourSessions.tsx` (debounced lookup after valid email, code step "Check for a pack", pre-select soonest expiry, untick/choose another pack, embed-safe, device token in `localStorage`) and hook `useYourSessions.ts`
- [ ] T051 [US2] Wire panel into `packages/features/bookings/Booker/components/hooks/useBookingForm.ts`: post `packPurchaseUid`/`packProofToken`, hide payment step, button text **Book with pack**, fallback to normal payment on untick
- [ ] T052 [P] [US2] Show "Paid with {{pack}} · {{count}} left" on the booking success page in `apps/web/modules/bookings/views/bookings-single-view.tsx`
- [ ] T053 [US2] Add "Paid with pack" block replacing the payment block in booking email templates (`packages/emails/src/templates/`), driven by optional `packInfo` on the calendar event payload; `manageUrl` only in the buyer's own attendee email, never in calendar invite text (FR-027)
- [ ] T054 [US2] Add i18n strings for the panel, button and email block in `packages/i18n/locales/en/common.json`
- [ ] T055 [P] [US2] Playwright E2E for buy → book (with panel) → balance in `apps/web/playwright/packs.e2e.ts`

**Checkpoint**: Pack booking works end-to-end. Do NOT enable the flag until Phase 6 is complete.

---

## Phase 6: User Story 3 — Reschedule and cancel without losing or gaining sessions (P1) — Slice 7

**Goal**: Exactly-once return on every cancel/decline/request-reschedule route; zero-net reschedule carry-over.

**Independent Test**: Book with a pack, then cancel, reschedule, request reschedule as host, decline; confirm balances; repeat cancel changes nothing.

### Tests for User Story 3

- [ ] T056 [P] [US3] Unit/integration tests for `releaseForBookings` (exactly once, idempotent on repeat, balance equals total minus live redemptions, expired/closed purchase not reusable after return) in `packages/features/packs/services/PackRedemptionService.release.test.ts`
- [ ] T057 [P] [US3] Cancel-route matrix test covering each path listed in research R4 (`handleCancelBooking`, `cancelAttendeeSeat`, `lastAttendeeDeleteBooking`, `requestReschedule`, decline in `handleConfirmation`, bulk/`updateMany`, series, credential deletion) asserting SC-004 in `packages/features/bookings/lib/handleCancelBooking/test/pack-release.test.ts`
- [ ] T058 [P] [US3] Reschedule carry-over test (net zero, `carriedOverFromBookingId` set, old cancel returns nothing, works after expiry/closure — FR-023) in `packages/features/bookings/lib/handleNewBooking/test/pack-reschedule.test.ts`

### Implementation for User Story 3

- [ ] T059 [US3] Implement `PackRedemptionService.releaseForBookings(bookingIds, reason)` and `carryOver(oldBookingId, newBookingId)` in `packages/features/packs/services/PackRedemptionService.ts` (guarded update, decrement by rows changed, audit `RETURNED`/`CARRIED_OVER`, resets `PackPurchase.lowNoticeSentAt` when balance rises above 1)
- [ ] T060 [US3] Call release from `packages/features/bookings/lib/handleCancelBooking.ts` (including recurring series and organizer/admin paths)
- [ ] T061 [P] [US3] Call release from the decline path in `packages/features/bookings/lib/handleConfirmation.ts`
- [ ] T062 [P] [US3] Call release from `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [ ] T063 [P] [US3] Call release from remaining status-setting paths found in research R4 (`packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, `.../lastAttendeeDeleteBooking.ts`, `combineTwoSeatedBookings.ts`, `BookingRepository` `updateMany` helper, `handleDeleteCredential.ts`); re-grep for any other `status: CANCELLED|REJECTED` writers and cover them
- [ ] T064 [US3] Call `carryOver` in `createBooking.ts` when `rescheduleUid` refers to a booking holding a redemption, in the same transaction, with no claim
- [ ] T065 [US3] Implement reconciliation in `PackRedemptionService.reconcile()` (release redemptions whose booking is CANCELLED/REJECTED with `returnedAt IS NULL`) and run it from `apps/web/app/api/cron/packs/route.ts`
- [ ] T066 [US3] Verify `Restrict` relations block silent deletion of bookings/event types/users holding redemptions or open purchases; add account/event-type deletion checks that ask the host to close the purchase first (research R13, spec Edge Cases) in the relevant deletion handlers under `packages/trpc/server/routers/viewer/`

**Checkpoint**: US2 + US3 complete — the flag may now be enabled for beta.

---

## Phase 7: User Story 4 — Coordinator sells one pack for several practitioners (P2)

**Goal**: Cross-host Valid for picker with host consent; instructors see "Paid with pack" without holder data.

**Independent Test**: Coordinator adds event types owned by two consenting hosts, client buys and books with each; each host sees the labelled booking; coordinator sees both redemptions; non-consenting event types are not selectable.

- [ ] T067 [P] [US4] Tests for consent validation (save, lookup-time and claim-time re-validation, hidden/deleted/withdrawn event types, empty covered list) in `packages/features/packs/services/PackService.consent.test.ts`
- [ ] T068 [US4] Add `eligibleEventTypes` (public + consented, search by host name, username or title, cursor paging) and `setSharing` to `PackService` and the host tRPC router; add repository query in `PrismaPackRepository`
- [ ] T069 [US4] Enforce consent in pack save (`PackEventType` rows) and re-check in `PackLookupService` and `PackRedemptionService.claim` (research R8)
- [ ] T070 [P] [US4] Extend the event-type picker with instance-wide search for **Valid for** in `apps/web/modules/packs/components/ValidForPicker.tsx`
- [ ] T071 [P] [US4] Host consent setting UI in `apps/web/modules/settings/` (sharing allowlist stored in `User.metadata`) and strings in `packages/i18n/locales/en/common.json`
- [ ] T072 [P] [US4] Sales page grouping of covered event types by host with name and avatar in `apps/web/modules/packs/views/pack-sales-view.tsx`
- [ ] T073 [US4] Expose `paidWithPack` and pack title only on the bookings list output in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and show the label in `apps/web/modules/bookings/views/bookings-view.tsx`; confirm instructors get no holder data

---

## Phase 8: User Story 5 — Holder checks balance and shares with family (P2) — Slice 9 (part)

**Goal**: Manage pack page and members.

**Independent Test**: Add a member, book with the member's email, balance drops; remove the member and they can no longer see or use the pack.

- [ ] T074 [P] [US5] Tests for member rules (max 5 per data-model.md `PackMember` rows per purchase inside a transaction, case-insensitive duplicates by `PackMember.email`, removal revokes access, no email sent, members cannot add/remove) in `packages/features/packs/services/PackPurchaseService.members.test.ts`
- [ ] T075 [US5] Implement `addMember`/`removeMember` and `getForManage` in `PackPurchaseService` (lookup by manage-code hash, audit `MEMBER_ADDED`/`MEMBER_REMOVED`) and public router `packs.manage.*` with per-IP rate limit
- [ ] T076 [P] [US5] Manage pack page `apps/web/app/(booking-page-wrapper)/pack/manage/[code]/page.tsx` with `noindex` and `Referrer-Policy: no-referrer`, sessions list with booking links, members, **Book with this pack** (pre-selects the pack)
- [ ] T077 [P] [US5] Ensure guests never receive pack details: add test in `packages/emails/templates/pack-guest-email.test.ts` that guest emails contain no balance, manage link or pack details
- [ ] T078 [US5] Add i18n strings for Manage pack in `packages/i18n/locales/en/common.json`

---

## Phase 9: User Story 6 — Recurring and seated bookings (P2) — Slice 8

**Goal**: Occurrences capped by sessions left and per-seat claims.

**Independent Test**: With 3 sessions left a 5-occurrence series is capped/refused and consumes 3; one seat booked and cancelled consumes and returns exactly one.

- [ ] T079 [P] [US6] Tests: series within N, series exceeding N refused as a whole with nothing consumed, single occurrence cancel returns one, seat claim/release with `seatKey` in `packages/features/bookings/lib/handleNewBooking/test/pack-recurring-seats.test.ts`
- [ ] T080 [US6] Whole-series pre-check and all-or-nothing claim across occurrences in `packages/features/bookings/lib/create-recurring-booking.ts` and the recurring path of `handleNewBooking`
- [ ] T081 [US6] Per-seat claim and release with `PackRedemption.seatKey` in `packages/features/bookings/lib/handleSeats/` (new-seat and cancel-seat paths)
- [ ] T082 [P] [US6] Cap occurrences at `sessionsLeft` in the Booker recurring selector in `packages/features/bookings/Booker/components/` when a pack is selected

---

## Phase 10: User Story 7 — Hosts see holders and manage purchases (P2) — Slice 9 (part)

**Goal**: Owner-only detailed holder view, close and adjust.

**Independent Test**: Close a purchase: no longer offered, existing bookings stay; adjust with a note: balance and audit entry correct; another host is denied.

- [ ] T083 [P] [US7] Tests for close/adjust (owner-only, cannot adjust below used or above the data-model.md `PackPurchase.sessionsTotal` ceiling, close is final, existing bookings unaffected, audit before/after) in `packages/features/packs/services/PackPurchaseService.admin.test.ts`
- [ ] T084 [US7] Implement `closePurchase` and `adjustSessions` in `PackPurchaseService` writing `CLOSED`/`ADJUSTED` audit entries (data-model.md `PackPurchase.closedAt`, `PackAuditEntry.note`) and wire the tRPC procedures
- [ ] T085 [P] [US7] Holders view: members, redemptions with booking links, Close and Adjust dialogs in `apps/web/modules/packs/views/pack-holders-view.tsx` and `components/`
- [ ] T086 [US7] Add i18n strings for holders actions in `packages/i18n/locales/en/common.json`

---

## Phase 11: User Story 8 — Timely pack emails (P3) — Slice 10

**Goal**: Running-low and expiring emails sent once per condition; Paid with pack blocks complete.

**Independent Test**: Drive a purchase to 1 left and to 7 days before expiry; each email sent once to the buyer only.

- [ ] T087 [P] [US8] Tests for dedupe (`PackPurchase.lowNoticeSentAt`, `PackPurchase.expiryNoticeSentAt`; reset when balance goes above 1; no expiring email with 0 sessions left) in `packages/features/packs/services/PackNotificationService.test.ts`
- [ ] T088 [P] [US8] Create `pack-running-low-email` and `pack-expiring-email` templates in `packages/emails/templates/` and `packages/emails/src/templates/`, and tasker jobs
- [ ] T089 [US8] Implement running-low and expiring logic in `PackNotificationService` and run the expiring reminder from `apps/web/app/api/cron/packs/route.ts`
- [ ] T090 [US8] Verify booking emails: buyer's email has Manage pack link, member/guest/host emails show pack title and balance where relevant but never the link (FR-027, SC-006) with tests in `packages/emails/templates/pack-booking-emails.test.ts`
- [ ] T091 [P] [US8] Add i18n strings for the two emails in `packages/i18n/locales/en/common.json`

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T092 [P] Audit entries for `PURCHASED`, `REDEEMED`, `RETURNED`, `CARRIED_OVER`, `ADJUSTED`, `CLOSED` written post-transaction and never blocking (FR-019, FR-030); include purchase id (never the manage link) in booking-created audit/notification payloads in `packages/features/booking-audit/`
- [ ] T093 [P] Metrics queries/views for FR-031 (packs created, purchases per pack, share of covered bookings with pack, time to first booking, sessions expired unused) in `packages/features/packs/repositories/PrismaPackMetricsRepository.ts`
- [ ] T094 Feature-flag-off behaviour: host tools and sales hidden, but booking, manage, cancel and reschedule for existing purchases keep working; add test in `packages/features/packs/services/flag-off.test.ts`
- [ ] T095 [P] Verify no new webhook triggers and that webhook payload carries `metadata.packPurchaseUid` only (FR-030) in `packages/features/webhooks/`
- [ ] T096 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/packs packages/features/bookings/lib/handleNewBooking/test`, confirm ≥80% coverage on new code
- [ ] T097 Run quickstart.md scenarios 1–7 end to end and fix gaps

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories
- **US1 (3)** needs Phase 2 only. **Proof/lookup (4)** needs Phase 2 and the email tasker from T023.
- **US2 (5)** needs Phase 4 and US1's purchase service. **US3 (6)** needs US2's claim service/transaction (T046, T048). **US2 and US3 ship together** before any flag enablement.
- **US4 (7)** needs US1 (pack editor) and lookup/claim consent hooks from US2.
- **US5 (8)** needs US1 and the lookup member matching from Phase 4.
- **US6 (9)** needs US2 and US3.
- **US7 (10)** needs US1 holders view.
- **US8 (11)** needs US2/US3 (balance events) and the tasker from US1.
- **Polish (12)** last.

### Within Each Story

Tests first (must fail) → repositories/services → routers → UI → i18n.

### Parallel Opportunities

- Phase 1: T003, T004, T005 in parallel after T001–T002.
- Phase 2: T007–T011, T014–T016 in parallel; T013 after them.
- US1: T017–T019 together; T023–T025 together; T030–T033 together after T028/T029.
- US2: T043–T045 together; T050 and T052 in parallel with backend T046–T049.
- US3: T061–T063 in parallel after T059.
- US4–US8 can run in parallel with each other once US2/US3 are merged (different files), except shared edits to `PackPurchaseService.ts`, `PackService.ts` and `common.json`, which must be sequenced.

### Parallel Example: User Story 1

```bash
Task: "Unit tests for PackService in packages/features/packs/services/PackService.test.ts"
Task: "Unit tests for PackPurchaseService in packages/features/packs/services/PackPurchaseService.test.ts"
Task: "Webhook contract test in apps/web/test/stripe-pack-webhook.test.ts"
```

---

## Implementation Strategy

### MVP First

1. Phases 1–2 (schema, repositories, DI), then US1 (sell packs).
2. Add Phase 4 + US2 + US3 as one release unit: claim and release must land together. This is the real MVP for enabling the flag in beta (target 2027-02-22).
3. Validate with quickstart scenarios 1–5 and the concurrency and cancel-route matrix tests.

### Incremental Delivery

US4 (coordinators) → US5 (members) → US6 (recurring/seats) → US7 (holder admin) → US8 (reminder emails), each as its own PR(s) behind the flag. GA (v6.5, 2027-04-12) flips the flag seed default in a later migration.

### PR Slicing (from plan.md)

Slice 1 = Phase 1; slice 2 = Phase 2 + T020; slice 3 = T030/T031/T068–T071; slice 4 = T021–T029, T032–T034; slice 5 = Phase 4; slice 6 = Phase 5; slice 7 = Phase 6; slice 8 = Phase 9; slice 9 = Phases 8 and 10; slice 10 = Phase 11 and Polish.

## Notes

- Never edit `*.generated.ts`; never expose `credential.key`; use `select` in all Prisma queries.
- Services throw `ErrorWithCode`; only tRPC routers use `TRPCError`.
- Commit after each task or logical group using conventional commits.
