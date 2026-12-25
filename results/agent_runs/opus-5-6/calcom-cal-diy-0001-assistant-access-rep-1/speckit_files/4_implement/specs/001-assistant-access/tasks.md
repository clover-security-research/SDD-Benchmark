# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The success criteria require tested refusals (SC-005 to SC-010), the plan sets a testing approach, and the repository requires at least 80% coverage of new code. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story. Phase 2 covers the plan's increments 1 and 2, which block every story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task belongs to
- `SLICE` means `packages/features/assistant-access`
- `ROUTER` means `packages/trpc/server/routers/viewer/assistantAccess`
- `<ts>` in a migration path means the timestamp Prisma generates

## Rules for every task

- Prisma only in repositories, with `select`. Services and repositories are created through dependency injection, using the tokens from T004 and one `SLICE/di/<Name>.module.ts` (plus `.container.ts` where callers need it) per class.
- `ErrorWithCode` outside tRPC, `TRPCError` inside it. No `as any`. No barrel imports.
- UI text comes from `packages/i18n/locales/en/common.json`. Each story has one task that adds its text, so UI tasks can run in parallel.
- Log the FR-067 events through the helper from T014. Never log the values listed in FR-068.
- Before each PR: `yarn type-check:ci --force`, `yarn biome check --write .` and the relevant tests with `TZ=UTC`. Keep PRs under 500 lines and 10 code files, as drafts.

## Decisions made while generating tasks

Nobody was available to answer questions. Reviewers should check these.

| # | Decision | Reason |
|---|---|---|
| G1 | The lock trigger is created in T007 and replaced in T114 | It must clear chat addresses, deliveries and links, whose tables arrive only with Story 5 |
| G2 | T114 also creates preference rows for delegations that are already active, and T121 creates them on acceptance from then on | Preferences are "created on acceptance", but acceptance ships before the table |
| G3 | The `bookingAudit` retry path must skip the organization check for entries with an `assistant` context | Research F5: the consumer drops bookings without an organization, so the retry in D6 would write nothing |
| G4 | `AssistantBookingActionService` and the busy-time mask are foundational | Stories 2, 4 and 5 share the first; Stories 4 and 7 share the second |
| G5 | The troubleshooter hides its calendar list at every level in acting-as mode | It calls `calendars.connectedCalendars`, which is Full only, and FR-044 allows calendar names only in the conflict-checking setting |
| G6 | `proxy.ts` needs a wider `matcher` | It currently runs on a few paths only, so the planned redirects would not run |
| G7 | Attempt limits get their own `AssistantRateLimitService` | The plan lists limits under repositories, but repositories may not hold business rules |
| G8 | The shell and allowed pages must not call procedures missing from the access policy | For example `me.getUserTopBanners` and `apps.integrations` would otherwise cause refused requests on every page |

---

## Phase 1: Setup

**Purpose**: Prepare the checkout and confirm the one technical assumption the design rests on

- [X] T001 Install dependencies and record a baseline: run `yarn`, `yarn prisma generate`, `yarn type-check:ci --force` and `TZ=UTC yarn test` from the repository root, using a local `.env` based on `.env.example`. Note existing failures in the first PR description; do not commit `.env`
- [X] T002 Confirm research D3 with a test in `packages/trpc/server/middlewares/__tests__/procedureMeta.test.ts`: middleware in the installed tRPC version receives the final procedure's `meta`, both when `.meta()` is declared before `.input()` and when the procedure is called through a sub-router. If this fails, stop and revise D3 in `specs/001-assistant-access/research.md` before T082
- [X] T003 [P] Add `assistant-access` to `AppFlags` in `packages/features/flags/config.ts` and to any exhaustive flag maps that then fail type checking, including `packages/features/flags/hooks/` and `apps/web/playwright/fixtures/features.ts`
- [X] T004 [P] Create `SLICE/di/tokens.ts` with tokens for every service and repository in the plan's project structure, plus `AssistantRateLimitService`, and register them in `packages/features/di/tokens.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, authorization, correct booking handlers, history and attribution

**⚠️ CRITICAL**: No user story can start until this phase is complete. T005 needs reviewer approval because it changes the schema.

### 2A. Schema, settings and authorization (plan increment 1)

- [X] T005 Add enums `AssistantAccessLevel`, `AssistantDelegationStatus` and `AssistantRateEventKind`, and three models with their relations and indexes, to `packages/prisma/schema.prisma`. Field rules are defined in data-model.md:
  - data-model.md `AssistantDelegation.id`, `AssistantDelegation.principalId`, `AssistantDelegation.assistantId`, `AssistantDelegation.level`, `AssistantDelegation.label`, `AssistantDelegation.status`, `AssistantDelegation.invitedEmail`, `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCodeHash`, `AssistantDelegation.joinCodeEncrypted`, `AssistantDelegation.joinCodeExpiresAt`, `AssistantDelegation.inviteVersion`, `AssistantDelegation.inviteExpiresAt`, `AssistantDelegation.joinMethod`, `AssistantDelegation.acceptedAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.lastActivityAt`, `AssistantDelegation.createdAt`, `AssistantDelegation.updatedAt`
  - data-model.md `AssistantAccessSettings.id`, `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.approvedChatDestinations`, `AssistantAccessSettings.updatedById`, `AssistantAccessSettings.updatedAt`
  - data-model.md `AssistantAccessRateEvent.id`, `AssistantAccessRateEvent.kind`, `AssistantAccessRateEvent.userId`, `AssistantAccessRateEvent.createdAt`
- [X] T006 [P] Write failing database tests in `SLICE/repositories/__tests__/schema.integration-test.ts`: one active delegation per pair, unique live join codes, no self-delegation, `ACTIVE` needs an assistant and acceptance date, locking either account ends delegations and clears the invitation fields, unlocking restores nothing, and deleting an account cascades
- [X] T007 Create `packages/prisma/migrations/<ts>_add_assistant_access/migration.sql`: the T005 tables, the partial unique indexes and check constraints under "Constraints" in data-model.md, the `users.locked` trigger, the settings row, and the `assistant-access` feature seeded as disabled. Run `yarn prisma generate` and make T006 pass (depends on T005)
- [X] T008 [P] Create level ranking, `effectiveLevel()` and `levelAllows()` with tests in `SLICE/lib/accessLevels.ts` and `SLICE/lib/accessLevels.test.ts`. Use an explicit rank, never enum order (FR-016)
- [X] T009 [P] Add an uncached flag read that uses the primary database to `packages/features/flags/repositories/`, with a test that a change applies to the next call (research F6)
- [X] T010 [P] Create `SLICE/repositories/AssistantDelegationRepository.ts`: find active by ID or by principal and assistant pair, list by either side, conditional status changes, and last-activity update. Return the `locked` state of both accounts, working around `packages/prisma/extensions/exclude-locked-users.ts` with an explicit `locked` filter
- [X] T011 [P] Create `SLICE/repositories/AssistantAccessSettingsRepository.ts` with uncached read and update of the single row
- [X] T012 [P] Create `SLICE/repositories/AssistantRateEventRepository.ts`: transaction-level advisory lock, count by kind, user and window, insert, and delete rows older than 2 days
- [X] T013 Create `SLICE/services/AssistantRateLimitService.ts` with tests, applying the limits and rolling windows defined for data-model.md `AssistantAccessRateEvent.kind`. A database error must refuse the attempt (FR-007) (depends on T012)
- [X] T014 [P] Create `SLICE/lib/securityLog.ts` with tests: one typed function per FR-067 event, accepting only IDs, levels, statuses and durations, so forbidden values cannot be passed
- [X] T015 [P] Create DTOs with Zod schemas for status, settings, delegations and invitations in `packages/lib/dto/AssistantAccessDto.ts`, following the outputs in contracts/trpc-assistant-access.md. Levels and statuses are string unions, not Prisma enums
- [X] T016 [P] Write failing tests in `SLICE/services/__tests__/AssistantAuthorizationService.test.ts`: feature off, ended delegation, locked principal or assistant, level below requirement, lowered maximum, database error, chained delegation, and a delegation from someone other than the booking's organizer
- [X] T017 Implement `SLICE/services/AssistantAuthorizationService.ts` as the only place that decides access: `authorizeDelegation(delegationId, assistantId, requiredLevel)` and `authorizeBooking(assistantId, bookingUid)`, the second starting from `booking.userId`. All reads are uncached (FR-015 to FR-017) (depends on T008 to T011, T016)
- [X] T018 [P] Carry the five codes in contracts/access-policy.md "Error codes" through `packages/lib/errorCodes.ts`, `packages/trpc/server/middlewares/errorConversionMiddleware.ts` and `packages/trpc/server/errorFormatter.ts` as `error.data.assistantAccessCode`, with tests in `packages/trpc/server/errorFormatter.test.ts`
- [X] T019 Create `ROUTER/_router.ts` with `status`, `admin.getSettings` and `admin.updateSettings` (maximum level and assistant limit only for now), and shared middleware that returns `NOT_FOUND` when the feature is off, except for `status` and `admin.*`. Validate input against data-model.md `AssistantAccessSettings.maxLevel` and `AssistantAccessSettings.maxAssistantsPerPrincipal`. Mount it in `packages/trpc/server/routers/viewer/_router.tsx`, `apps/web/pages/api/trpc/assistantAccess/[trpc].ts` and `ENDPOINTS` in `packages/trpc/react/shared.ts` (depends on T009, T011, T015)
- [X] T020 Test the router's feature gate and admin-only access in `ROUTER/__tests__/settings.test.ts` (depends on T019)

### 2B. Existing behaviour fixed by tests (plan increment 2)

Each test must pass on today's code for the principal before the matching handler changes.

- [X] T021 [P] Cover confirm and decline, single and recurring, including calls from `/api/link` and `/api/verify-booking-token`, in `packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts`
- [X] T022 [P] Cover cancel as host, attendee and anonymous visitor, with seats, a recurring series, required reasons and no-show fees, in `packages/features/bookings/lib/handleCancelBooking/test/handleCancelBooking.test.ts`
- [X] T023 [P] Cover request reschedule, including emails, webhooks and calendar deletion, in `apps/web/test/handlers/requestReschedule.test.ts`
- [X] T024 [P] Cover change location with calendar and conferencing credentials in `packages/trpc/server/routers/viewer/bookings/editLocation.handler.test.ts`
- [X] T025 [P] Cover add guests in a new `packages/trpc/server/routers/viewer/bookings/addGuests.handler.test.ts`
- [X] T026 [P] Cover marking host and attendees as no-shows in `packages/features/handleMarkNoShow.test.ts`
- [X] T027 [P] Cover rescheduling by owner and attendee, including confirmation rules and `rescheduledBy`, in `packages/features/bookings/lib/handleNewBooking/test/reschedule-attribution.test.ts`

### 2C. Attribution and history (plan increment 2)

- [X] T028 Add to `packages/prisma/schema.prisma`, with `packages/prisma/migrations/<ts>_add_assistant_booking_attribution/migration.sql`: the nullable columns data-model.md `BookingAudit.principalUuid`, `BookingAudit.assistantUuid` and `BookingAudit.delegationId` with their index, and the model using data-model.md `BookingResponseClaim.bookingId`, `BookingResponseClaim.claimId` and `BookingResponseClaim.claimedAt`. Run `yarn prisma generate` (depends on T007)
- [X] T029 Add the optional object defined at data-model.md `BookingAuditContextSchema.assistant` to `packages/features/booking-audit/lib/dto/types.ts`, and the three new columns to `packages/features/booking-audit/lib/repository/IBookingAuditRepository.ts` and `PrismaBookingAuditRepository.ts` (depends on T028)
- [X] T030 Create `packages/features/booking-audit/lib/service/AssistantBookingAuditService.ts` with DI module and tests. It writes entries directly after a successful action, with the actor rules in FR-063 and a display-name snapshot. If writing fails, it queues a `bookingAudit` task and logs an error. Link answers use source `MAGIC_LINK` (depends on T029)
- [X] T031 Let `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts` and `packages/features/booking-audit/lib/types/bookingAuditTask.ts` process entries with an `assistant` context for bookings without an organization, and make a retry idempotent by `operationId`. Test in `packages/features/booking-audit/lib/service/__tests__/` that entries without it behave as before (decision G3) (depends on T030)
- [X] T032 [P] Define a server-built `AssistantAttribution` type (principal, assistant, delegation, route, display names) in `packages/features/bookings/lib/dto/AssistantAttribution.ts`, and add an optional `assistantAttribution` (action, assistant name, principal name) to `CalendarEvent` in `packages/types/Calendar.d.ts`
- [X] T033 Create `packages/emails/src/components/AssistantAttributionLine.tsx` and show it in the scheduled, declined, cancelled, cancelled-seat, rescheduled, reschedule-request, add-guests and location-change attendee templates in `packages/emails/src/templates/`, with its text in `packages/i18n/locales/en/common.json`. Names are plain text and the assistant's email never appears (FR-054, FR-064). Test in `packages/emails/src/components/__tests__/AssistantAttributionLine.test.tsx` (depends on T032)
- [X] T034 [P] Remove `assistantAttribution` from webhook payloads in `packages/features/webhooks/lib/sendPayload.ts` and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`, with a test that payloads are unchanged (depends on T032)

### 2D. Handler repairs (plan increment 2)

Follow the "Existing booking handlers" table in plan.md. Ship as separate PRs. The matching tests from 2B must still pass.

- [X] T035 Create `packages/features/bookings/repositories/BookingResponseClaimRepository.ts`: take over claims older than 5 minutes, claim every pending booking of one organizer in a series in one statement, and release. Test parallel claims in `BookingResponseClaimRepository.integration-test.ts` beside it (depends on T028)
- [X] T036 Repair `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/features/bookings/lib/handleConfirmation.ts`: claim before side effects, refuse delegated calls unless the booking is pending, limit a series to its organizer, and pass attribution to emails (F10, F11) (depends on T021, T032, T035)
- [X] T037 [P] Repair `packages/features/bookings/lib/handleCancelBooking.ts`: set `cancelledBy` on the server for identified people, do not store an unverified value equal to the organizer's email, limit a series to its organizer, and pass the principal for host, seat and fee rules (F11, F13) (depends on T022, T032)
- [X] T038 [P] Repair `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` so the organizer comes from the booking, not the signed-in user (F12) (depends on T023, T032)
- [X] T039 [P] Repair `packages/trpc/server/routers/viewer/bookings/editLocation.handler.ts` to use the organizer's credentials, and refuse a `credentialId` that is not theirs (F12) (depends on T024, T032)
- [X] T040 [P] Pass attribution through `packages/trpc/server/routers/viewer/bookings/addGuests.handler.ts`, and make sure that attending a booking gives an assistant no extra access (depends on T025, T032)
- [X] T041 [P] Check access before marking the host in `packages/trpc/server/routers/loggedInViewer/markNoShow.handler.ts`, and check that attendees belong to the booking in `packages/features/handleMarkNoShow.ts` (F14) (depends on T026)
- [X] T042 [P] Repair `packages/features/bookings/lib/service/RegularBookingService.ts` for reschedules: accept a server-supplied principal ID for owner confirmation rules, require the original event type, set `rescheduledBy` on the server, and do not store an unverified value equal to the organizer's email (F13) (depends on T027, T032)
- [X] T043 Write failing tests in `packages/trpc/server/routers/viewer/bookings/__tests__/AssistantBookingActionService.test.ts`: every row of contracts/access-policy.md "Booking references" with IDs from another principal and from the assistant, a crafted `recurringEventId`, a changed `updatedAt`, an already handled booking, and forged attribution fields. Each refusal must leave the booking unchanged
- [X] T044 Implement `packages/trpc/server/routers/viewer/bookings/AssistantBookingActionService.ts` for confirm, decline, cancel, reschedule, request reschedule, add guests, change location and mark no-show. Order: authorize through T017, check references and `expectedUpdatedAt`, call the existing handler as the principal with attribution, write history through T030, and update data-model.md `AssistantDelegation.lastActivityAt`. Treat a null `Booking.updatedAt` as its own version (depends on T017, T030, T036 to T043)
- [X] T045 [P] Create the pure helper `SLICE/lib/maskBusyTimes.ts` with tests. It builds new objects containing only `start` and `end`, so unknown source fields cannot pass through (FR-044)
- [X] T046 [P] Add a Playwright fixture in `apps/web/playwright/fixtures/assistantAccess.ts`, registered in `apps/web/playwright/lib/fixtures.ts`, that enables the feature and creates a principal, an assistant and an active delegation at a chosen level directly in the database, so each story can be tested alone

**Checkpoint**: Handlers behave as before for principals. Authorization, history and attribution are ready. The feature stays off.

---

## Phase 3: User Story 1 - Invite an assistant and have them join (Priority: P1) 🎯 MVP

**Goal**: A principal invites someone by email, and they join by link or 6-digit code.

**Independent Test**: With two ordinary accounts, invite from one and join from the other, once by link and once by code. Both produce an active delegation at the chosen level.

### Tests for User Story 1

- [X] T047 [P] [US1] Write unit tests in `SLICE/services/__tests__/AssistantInvitationService.test.ts` for FR-001 to FR-014: 14-day and 1-hour expiry, resend and cancel, identical messages for bad codes, own invitation, already an assistant, different address, lowered maximum or limit at acceptance, ticket bound to account and version, and the email limit including resends
- [X] T048 [P] [US1] Write concurrency tests in `SLICE/services/__tests__/AssistantInvitationService.integration-test.ts`: two accounts accept one invitation, two invitations compete for the last place, and parallel wrong codes never exceed 5 per account or 50 per instance
- [X] T049 [P] [US1] Write router tests in `ROUTER/__tests__/invitations.test.ts`: `NOT_FOUND` for other people's delegations, `INVITATION_INVALID` without the principal's details, and `TOO_MANY_ATTEMPTS` even for a correct code
- [X] T050 [P] [US1] Write `apps/web/playwright/assistant-access/invite-and-join.e2e.ts` for quickstart scenario 1, including joining after sign-in and after sign-up

### Implementation for User Story 1

- [X] T051 [P] [US1] Add invitation, join, settings and email text to `packages/i18n/locales/en/common.json`. The form must say that every level shows all of the principal's Cal.diy bookings
- [X] T052 [P] [US1] Create `SLICE/lib/inviteCredentials.ts` with tests: 32-byte link tokens with SHA-256 hashes, `crypto.randomInt` codes with HMAC and encrypted display value, and encrypted 10-minute tickets (research D7). Follow data-model.md `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCodeHash` and `AssistantDelegation.joinCodeEncrypted`
- [X] T053 [P] [US1] Create the invitation and joined emails in `packages/emails/src/templates/AssistantInvitationEmail.tsx`, `packages/emails/src/templates/AssistantJoinedEmail.tsx`, `packages/emails/templates/assistant-invitation-email.ts`, `packages/emails/templates/assistant-joined-email.ts` and `packages/emails/assistant-access-email-service.ts`. Names and labels are plain text and never become links (FR-011, FR-012)
- [X] T054 [US1] Implement invite, resend, cancel, and pending list with code replacement in `SLICE/services/AssistantInvitationService.ts`. Enforce data-model.md `AssistantDelegation.label`, `AssistantDelegation.invitedEmail`, `AssistantDelegation.inviteExpiresAt`, `AssistantDelegation.inviteVersion` and `AssistantDelegation.joinCodeExpiresAt` (depends on T047, T052, T053)
- [X] T055 [US1] Add link preview, code preview and acceptance to `SLICE/services/AssistantInvitationService.ts`. Codes go through T013. Acceptance locks the principal's row, re-checks settings, and claims the invitation with a conditional update that sets data-model.md `AssistantDelegation.joinMethod`, `AssistantDelegation.acceptedAt` and `AssistantDelegation.assistantId`. A lowered maximum joins at the lower level and tells both sides (depends on T048, T054)
- [X] T056 [US1] Add `principal.list`, `principal.invite`, `principal.resend`, `principal.cancelInvitation`, `assistant.previewInvitation`, `assistant.previewCode`, `assistant.accept` and `assistant.list` with their schemas to `ROUTER/_router.ts` and one handler file each. Send `principal.list` with `Cache-Control: no-store` (depends on T049, T055)
- [X] T057 [US1] Create the settings page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` and `apps/web/modules/assistant-access/settings/assistants-view.tsx`: invitation form, pending invitations with code and expiry, resend, cancel, active assistants, "People I assist" and Join with a code. Link it in `SettingsLayoutAppDirClient.tsx` only when `status.enabled` (depends on T051, T056)
- [X] T058 [US1] Create `apps/web/app/assistant/join/[token]/page.tsx` and `apps/web/modules/assistant-access/join/join-view.tsx`: show the name and level, accept only on a button press, and send signed-out visitors to `/auth/login` with a callback. Fix the callback in `apps/web/modules/signup-view.tsx` if sign-up loses it (depends on T051, T056)
- [X] T059 [P] [US1] Add the token-page headers in contracts/http-routes.md for `/assistant/join/*` and `/assistant/respond/*` to `apps/web/next.config.ts`, and redact both token paths in `apps/web/instrumentation-client.ts`, `apps/web/sentry.server.config.ts` and `apps/web/sentry.edge.config.ts`, with tests

**Checkpoint**: Delegations can be created by link and by code.

---

## Phase 4: User Story 2 - Handle every principal's requests from one inbox (Priority: P1)

**Goal**: One list of requests and bookings for all principals, with inline actions.

**Independent Test**: Give one assistant active delegations from three principals (fixture T046), handle all requests without switching accounts, then check histories and attendee emails.

### Tests for User Story 2

- [X] T060 [P] [US2] Write `SLICE/services/__tests__/AssistantInboxService.integration-test.ts`: several principals, filters, ignored foreign `principalIds`, today and last-7-days limits, paging, organizer changes, no secrets in rows (FR-025), and a query that stays within SC-003 for 14 principals with 1,000 bookings each
- [X] T061 [P] [US2] Write `ROUTER/__tests__/inbox.test.ts`: every action refused with `NOT_FOUND` for people without a delegation, `BOOKING_CHANGED` and `BOOKING_ALREADY_HANDLED`, and results equal to the principal's own (FR-024)
- [X] T062 [P] [US2] Write `apps/web/playwright/assistant-access/inbox.e2e.ts` for quickstart scenario 2, plus Reschedule and Cancel pages used by a signed-in assistant and by an anonymous visitor (FR-062)

### Implementation for User Story 2

- [X] T063 [P] [US2] Add inbox text and "by {name} (assistant)" history text to `packages/i18n/locales/en/common.json`
- [X] T064 [US2] Add a paged query by several organizer IDs to `packages/features/bookings/repositories/BookingRepository.ts`, add row DTOs in `packages/lib/dto/AssistantInboxDto.ts`, and implement `SLICE/services/AssistantInboxService.ts` with the filters and allowed actions in contracts/trpc-assistant-access.md "Inbox" (depends on T060)
- [X] T065 [US2] Add `inbox.list`, `inbox.confirm`, `inbox.decline`, `inbox.cancel`, `inbox.requestReschedule`, `inbox.addGuests`, `inbox.editLocation` and `inbox.markNoShow` to `ROUTER/_router.ts`, all calling `AssistantBookingActionService` with route `INBOX` (depends on T061, T064)
- [X] T066 [US2] Create `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` and `apps/web/modules/assistant-access/inbox/`: list, filters by principal, status and date, inline actions reusing the dialogs in `apps/web/components/dialog/`, and row refresh after a conflict. Show it in `apps/web/modules/shell/navigation/Navigation.tsx` only when `status.assistsCount` is above 0; people without delegations see no bookings (depends on T063, T065)
- [X] T067 [US2] Recognize assistants on the existing booking routes in `apps/web/app/api/cancel/route.ts`, `apps/web/pages/api/book/event.ts`, `apps/web/pages/api/book/recurring-event.ts` and `apps/web/lib/reschedule/[uid]/getServerSideProps.ts`, applying the four rules in contracts/http-routes.md "Existing booking routes" in order. Rule 2 is added in T096 (depends on T044, T062)
- [X] T068 [P] [US2] Show assistant entries in `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts` and `apps/web/modules/booking-audit/components/BookingHistory.tsx`, using the stored name after an account is deleted, and naming chat or digest links (FR-063) (depends on T030, T063)

**Checkpoint**: The largest partner's daily job works without switching accounts.

---

## Phase 5: User Story 3 - Change or end an assistant's access (Priority: P1)

**Goal**: Lowering, removing and leaving apply from the next request.

**Independent Test**: While an assistant has the inbox open, remove them and try every route again. Stories 4 and 5 repeat this for acting-as mode and links in T081 and T110.

### Tests for User Story 3

- [X] T069 [P] [US3] Write `SLICE/services/__tests__/AssistantDelegationService.integration-test.ts`: every transition in data-model.md "State transitions", all others refused, cleared fields, unlocking restores nothing, and turning the feature off and on suspends and resumes
- [X] T070 [P] [US3] Write `ROUTER/__tests__/ending-access.test.ts`: for removal, leaving, lower level, locking, deletion, lower maximum and feature off, the next call to every existing delegated procedure is refused or limited (SC-005)
- [X] T071 [P] [US3] Write `apps/web/playwright/assistant-access/end-access.e2e.ts` for removing and leaving with an inbox already open in two browsers

### Implementation for User Story 3

- [X] T072 [P] [US3] Add manage, remove, leave and email text to `packages/i18n/locales/en/common.json`
- [X] T073 [P] [US3] Create removed and left emails in `packages/emails/src/templates/AssistantRemovedEmail.tsx`, `packages/emails/src/templates/AssistantLeftEmail.tsx` and matching files in `packages/emails/templates/`, sent from `packages/emails/assistant-access-email-service.ts` (FR-041) (depends on T053)
- [X] T074 [US3] Implement `SLICE/services/AssistantDelegationService.ts`: change level within the maximum, edit label, remove, leave and expire. All endings use one transactional method that sets data-model.md `AssistantDelegation.status` and `AssistantDelegation.endedAt` and that Story 5 can extend (depends on T069, T073)
- [X] T075 [US3] Add `principal.update`, `principal.remove` and `assistant.leave` to `ROUTER/_router.ts` (depends on T070, T074)
- [X] T076 [US3] Add level, label, remove and leave controls, start date and last activity to `apps/web/modules/assistant-access/settings/assistants-view.tsx`, and explain ended access when the page opens with `?ended=1` (depends on T057, T072, T075)

**Checkpoint**: All P1 stories work. Access can be granted, used and reliably ended.

---

## Phase 6: User Story 4 - Act as a principal (Priority: P2)

**Goal**: An assistant uses Cal.diy as the principal, limited to their level, with everything else refused.

**Independent Test**: At each level, use every allowed page and try every excluded action through the page and directly.

**Release rule**: T093 must ship in the same release as the first task that lets someone enter this mode (T087), or event titles would be exposed.

### Tests for User Story 4

- [X] T077 [P] [US4] Write `packages/trpc/server/__tests__/assistantAccessPolicy.test.ts`: walk the real router, compare it with a checked-in list matching contracts/access-policy.md, fail on any new or unassigned procedure, and call every procedure at every level (SC-006)
- [X] T078 [P] [US4] Write `packages/features/auth/lib/__tests__/sessionCallers.test.ts`: list every `getServerSession` and `getToken` caller in the repository and compare it with a checked-in reviewed list
- [X] T079 [P] [US4] Write `SLICE/services/__tests__/RequestIdentityService.test.ts`: `self`, `acting`, `ended` and `anonymous`; a cookie from another account; a forged or expired cookie; `role: USER` for an admin principal; no fallback from `ended` to `self`; and header mismatches in both directions
- [X] T080 [P] [US4] Write record-ownership tests in `packages/trpc/server/__tests__/assistantAccessOwnership.test.ts`: for each input ID in the policy, use one from another principal and one from the assistant (FR-018)
- [X] T081 [P] [US4] Write `apps/web/playwright/assistant-access/acting-as.e2e.ts` for quickstart scenarios 3 and 4, including two tabs, ending access while acting, forged session updates, and use of the session with API v2 (FR-020)

### Implementation for User Story 4

- [X] T082 [US4] Add typed `assistantAccess: { level, action }` metadata to `packages/trpc/server/trpc.ts` (depends on T002)
- [X] T083 [P] [US4] Add banner, switcher, refusal and page text to `packages/i18n/locales/en/common.json`
- [X] T084 [P] [US4] Create the `cal.acting-as` cookie helpers with tests in `SLICE/lib/actingAsCookie.ts`, and its options in `packages/lib/default-cookies.ts`, as described in research D1
- [X] T085 [US4] Implement `SLICE/services/RequestIdentityService.ts` following "How a request is decided" in plan.md (depends on T017, T079, T084)
- [X] T086 [US4] Make `packages/features/auth/lib/getServerSession.ts` return `null` while a valid acting-as cookie is present, without using its session cache for that decision, and clear the cookie on sign-out in `apps/web/proxy.ts` and `packages/features/auth/lib/next-auth-options.ts` (depends on T078, T085)
- [X] T087 [US4] Create `apps/web/app/api/assistant/act-as/route.ts` (`GET`, `POST`, `DELETE`) and `apps/web/app/api/assistant/ended/route.ts` following contracts/http-routes.md, including `Origin` and header checks, with tests in `apps/web/app/api/assistant/act-as/__tests__/route.test.ts` (depends on T085)
- [X] T088 [US4] Use the resolver in `packages/trpc/server/middlewares/sessionMiddleware.ts` and `packages/features/auth/lib/userFromSessionUtils.ts`: refuse procedures without metadata, check the header and effective level, and provide the principal as `ctx.user` and the assistant as `ctx.assistantAccess`. Run public procedures as anonymous. Admin procedures never accept metadata. Server-side callers in `apps/web/app/_trpc/context.ts` get the same checks (depends on T082, T077, T085)
- [X] T089 [US4] Send `x-cal-identity-context` from all six files listed in contracts/http-routes.md "Identity header", using a provider in `apps/web/modules/assistant-access/identity/IdentityContextProvider.tsx` that is rendered from `apps/web/app/layout.tsx`. Explain `IDENTITY_CONTEXT_CHANGED` and go to `/api/assistant/ended` on `ASSISTANT_ACCESS_ENDED` (depends on T088)
- [X] T090 [US4] Assign the Bookings-level procedures in contracts/access-policy.md: metadata, organizer-only filters and routing through `AssistantBookingActionService` with route `ACTING_AS` in `packages/trpc/server/routers/viewer/bookings/_router.tsx` and `packages/trpc/server/routers/loggedInViewer/_router.tsx`; reduced output in `packages/trpc/server/routers/viewer/me/get.handler.ts`; and limits on `me.bookingUnconfirmedCount`, `eventTypes.listWithTeam` and `apps.locationOptions` (depends on T044, T080, T088)
- [X] T091 [P] [US4] Assign the availability, holiday and out-of-office procedures in `packages/trpc/server/routers/viewer/availability/`, `packages/trpc/server/routers/viewer/holidays/_router.ts` and `packages/trpc/server/routers/viewer/ooo/_router.tsx`, with ownership checks for schedules, event types and `selectedDefaultScheduleId` (F17) (depends on T080, T088)
- [X] T092 [P] [US4] Add `travelSchedules.update`, which accepts travel schedules only, in `packages/trpc/server/routers/viewer/travelSchedules/`, and assign both procedures, with tests (F18, FR-034) (depends on T088)
- [X] T093 [US4] Mask `packages/trpc/server/routers/viewer/availability/user.handler.ts` in acting-as mode with T045, limit `username` to the principal, and test in `user.handler.test.ts` that the principal still sees their own titles (F15, FR-044) (depends on T045, T088)
- [X] T094 [P] [US4] Assign the Full-level procedures in `packages/trpc/server/routers/viewer/eventTypes/_router.ts`, `packages/trpc/server/routers/viewer/eventTypes/heavy/_router.ts` and `packages/trpc/server/routers/viewer/calendars/_router.tsx`. Refuse the fields in "Refused fields in event-type changes" unless unchanged, reduce `connectedCalendars` output, and test that duplicating copies no webhooks (depends on T080, T088)
- [X] T095 [P] [US4] Check credential, calendar and event-type ownership in `apps/web/app/api/availability/calendar/route.ts`, and allow it at Full level for calendars that are already connected (F16, FR-033) (depends on T085)
- [X] T096 [US4] Accept acting-as identity in `apps/web/app/api/cancel/route.ts`, `apps/web/pages/api/book/event.ts` and `apps/web/pages/api/book/recurring-event.ts` for the current principal only (rule 2). Refuse new bookings (depends on T067, T085)
- [X] T097 [US4] Return the display-only session from `GET /api/auth/session`, and refuse session updates in this mode, in `apps/web/pages/api/auth/[...nextauth].ts`, with a test that no principal email or admin role is returned (depends on T085)
- [X] T098 [US4] Log each change made in this mode with both identities from `packages/trpc/server/middlewares/sessionMiddleware.ts` and T095's route, using T014. Include changes to `successRedirectUrl` (FR-067, research D16) (depends on T088, T095)
- [X] T099 [US4] Add the banner, "Act as" menu and Switch back in `apps/web/modules/assistant-access/acting-as/`, `apps/web/modules/shell/banners/LayoutBanner.tsx` and `apps/web/modules/shell/user-dropdown/UserDropdown.tsx`. Each switch does a full page load (FR-027, FR-029) (depends on T083, T087, T089)
- [X] T100 [US4] Limit the shell to allowed sections in `apps/web/modules/shell/navigation/Navigation.tsx`, `apps/web/modules/shell/Kbar.tsx` and `apps/web/modules/shell/banners/useBanners.ts`. Turn off the time zone dialog, onboarding redirect and email prompt in `apps/web/modules/settings/components/TimezoneChangeDialog.tsx` and `apps/web/modules/shell/Shell.tsx`. Make no refused calls (F20, FR-036, decision G8) (depends on T090)
- [X] T101 [US4] Redirect pages outside the allowed list in `apps/web/proxy.ts`, extending `config.matcher`, with tests in `apps/web/proxy.test.ts` (decision G6) (depends on T084)
- [X] T102 [US4] Check the level and skip `unstable_cache` on the booking and event-type pages in contracts/access-policy.md "Pages": `(main-nav)/bookings/[status]/page.tsx`, `(main-nav)/booking/[uid]/logs/page.tsx`, `(main-nav)/event-types/page.tsx` and `event-types/[type]/page.tsx` under `apps/web/app/(use-page-wrapper)/`, plus `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and `apps/web/lib/reschedule/[uid]/getServerSideProps.ts` (F19) (depends on T090, T094)
- [X] T103 [US4] Do the same for `(main-nav)/availability/page.tsx`, `availability/[schedule]/page.tsx`, `availability/troubleshoot/page.tsx` and `settings/(settings-layout)/my-account/calendars/page.tsx` under `apps/web/app/(use-page-wrapper)/`. Show only conflict checking on the calendars page, and hide `apps/web/modules/troubleshooter/components/CalendarToggleContainer.tsx` in this mode (decision G5) (depends on T091, T093, T094, T095)
- [X] T104 [P] [US4] Create `holidays`, `travel` and `out-of-office` pages under `apps/web/app/(use-page-wrapper)/(main-nav)/availability/`, reusing `apps/web/modules/settings/my-account/holidays-view.tsx`, `apps/web/modules/settings/my-account/out-of-office-view.tsx` and `apps/web/components/settings/TravelScheduleModal.tsx`, and hide team listings (depends on T083, T091, T092)
- [X] T105 [P] [US4] Hide the Apps and Webhooks tabs, destination calendar, secondary email and team controls, and skip their queries, in `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx`, `apps/web/modules/event-types/components/EventTypeLayout.tsx` and `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedWebWrapper.tsx` (depends on T094)

**Checkpoint**: Acting-as mode works at all three levels, and the policy tests pass.

---

## Phase 7: User Story 5 - Receive and answer requests in team chat (Priority: P2)

**Goal**: Chat notifications with safe Accept and Decline links, and a daily digest.

**Independent Test**: Connect a channel, send a sample, create a booking that needs confirmation, and accept it from the message in a browser with no session.

### Tests for User Story 5

- [X] T106 [P] [US5] Write `packages/lib/outboundAddressPolicy.test.ts` for the destination table in contracts/chat-delivery.md: embedded IPv4 forms, metadata addresses inside approved ranges, wildcards, and ranges that are never reachable
- [X] T107 [P] [US5] Write `SLICE/outbound/__tests__/AssistantOutboundHttpClient.test.ts` with an injected resolver and transport: changing DNS answers, mixed answers, redirects to forbidden destinations, a fourth redirect, body kept after each redirect type, time limit and response size
- [X] T108 [P] [US5] Write `SLICE/outbound/__tests__/formatters.test.ts`: formatting, links and mentions in attendee text for each of the seven products, and generic JSON equal to the contract
- [X] T109 [P] [US5] Write `SLICE/services/__tests__/AssistantNotificationService.integration-test.ts`: fan-out, one message under parallel claims, three attempts, cancellation after a channel, delegation or booking change, one message for a series, and bookings unaffected by failures
- [X] T110 [P] [US5] Write `apps/web/app/api/assistant/respond/__tests__/route.test.ts`: every ending condition in FR-060, GET and HEAD without effect, `Origin` check, wrong booking, a second answer, and a signed-in assistant's own delegation (FR-061)
- [X] T111 [P] [US5] Write `SLICE/services/__tests__/AssistantDigestService.test.ts`: daylight-saving changes, half-hour zones, repeated runs, empty days, and a delegation ended before sending
- [X] T112 [P] [US5] Write `apps/web/playwright/assistant-access/chat-links.e2e.ts` for quickstart scenario 5, with a local test server approved through the settings

### Implementation: notifications

- [X] T113 [US5] Add enums `AssistantChatProduct`, `AssistantNotificationEvent`, `AssistantDeliveryStatus` and `AssistantLinkChannel`, and three models, to `packages/prisma/schema.prisma`. Field rules are defined in data-model.md:
  - data-model.md `AssistantNotificationPreference.delegationId`, `AssistantNotificationPreference.product`, `AssistantNotificationPreference.chatUrlEncrypted`, `AssistantNotificationPreference.channelVersion`, `AssistantNotificationPreference.notifyNewRequest`, `AssistantNotificationPreference.notifyCancellation`, `AssistantNotificationPreference.notifyReschedule`, `AssistantNotificationPreference.digestEnabled`, `AssistantNotificationPreference.updatedAt`
  - data-model.md `AssistantNotificationDelivery.id`, `AssistantNotificationDelivery.delegationId`, `AssistantNotificationDelivery.bookingId`, `AssistantNotificationDelivery.event`, `AssistantNotificationDelivery.channelVersion`, `AssistantNotificationDelivery.status`, `AssistantNotificationDelivery.attempts`, `AssistantNotificationDelivery.claimedAt`, `AssistantNotificationDelivery.deliveredAt`, `AssistantNotificationDelivery.responseStatus`, `AssistantNotificationDelivery.durationMs`, `AssistantNotificationDelivery.failureReason`, `AssistantNotificationDelivery.createdAt`
  - data-model.md `AssistantResponseLink.id`, `AssistantResponseLink.tokenHash`, `AssistantResponseLink.delegationId`, `AssistantResponseLink.bookingId`, `AssistantResponseLink.channel`, `AssistantResponseLink.channelVersion`, `AssistantResponseLink.expiresAt`, `AssistantResponseLink.usedAt`, `AssistantResponseLink.revokedAt`, `AssistantResponseLink.createdAt`
- [X] T114 [US5] Create `packages/prisma/migrations/<ts>_add_assistant_notifications/migration.sql`: the T113 tables, preference rows for active delegations (decision G2), and a replacement lock trigger that also clears chat addresses, cancels unsent deliveries and revokes links (decision G1). Extend `SLICE/repositories/__tests__/schema.integration-test.ts` (depends on T113)
- [X] T115 [P] [US5] Add chat, preference, "show in notifications", response-page and digest text to `packages/i18n/locales/en/common.json`. Warn that anyone in a shared channel can answer
- [X] T116 [P] [US5] Implement `packages/lib/outboundAddressPolicy.ts` with `ipaddr.js` (depends on T106)
- [X] T117 [US5] Implement `SLICE/outbound/AssistantOutboundHttpClient.ts` with a custom `lookup`, manual redirects and fixed error codes, following contracts/chat-delivery.md (depends on T107, T116)
- [X] T118 [P] [US5] Create `SLICE/lib/plainText.ts` and one formatter per product in `SLICE/outbound/formatters/` (depends on T108)
- [X] T119 [US5] Accept `approvedChatDestinations` in `admin.updateSettings` in `ROUTER/_router.ts`, validated as data-model.md `AssistantAccessSettings.approvedChatDestinations` requires (depends on T116)
- [X] T120 [US5] Create `SLICE/repositories/AssistantNotificationPreferenceRepository.ts`, `SLICE/repositories/AssistantNotificationDeliveryRepository.ts` and `SLICE/repositories/AssistantResponseLinkRepository.ts`, with an atomic delivery claim and an atomic link use (depends on T114)
- [X] T121 [US5] Create the preference row on acceptance in `SLICE/services/AssistantInvitationService.ts`, and extend the ending method in `SLICE/services/AssistantDelegationService.ts` to clear the address, cancel deliveries and revoke links in the same transaction (FR-040) (depends on T074, T120)
- [X] T122 [P] [US5] Add the optional flag defined at data-model.md `fieldSchema.showInNotifications` to `packages/prisma/zod-utils.ts`, and its checkbox to `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, off by default (FR-053) (depends on T115)
- [X] T123 [US5] Implement `SLICE/services/AssistantResponseLinkService.ts`: create at send time, read without change, and answer through a passed-in action. Check every condition under data-model.md "AssistantResponseLink" when used (depends on T110, T120)
- [X] T124 [US5] Implement `SLICE/services/AssistantNotificationService.ts` for fan-out, message content, re-checks, claims, attempts and cancelling after an answer, following contracts/chat-delivery.md "Delivery" and "Message content" (depends on T109, T117, T118, T123)
- [X] T125 [US5] Add the `assistantNotificationDelivery` task in `packages/features/tasker/tasks/assistantNotificationDelivery.ts`, `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasker.ts`. Its payload is only a delivery ID, and attempts are at about 0, 5 and 10 minutes (depends on T124)
- [X] T126 [US5] Trigger notifications after saving, without delaying or failing the booking, from `packages/features/bookings/lib/handleBookingRequested.ts`, `packages/features/bookings/lib/handleCancelBooking.ts`, `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`. Cancel unsent request messages from `confirm.handler.ts` (depends on T125)
- [X] T127 [US5] Add `notifications.get`, `notifications.update`, `notifications.setChannel`, `notifications.clearChannel` and `notifications.sendSample` to `ROUTER/_router.ts`, and the chat product to `principal.list`. Never return the full address; limit samples through T013. Test in `ROUTER/__tests__/notifications.test.ts` (depends on T121, T117, T118, T124)
- [X] T128 [US5] Create the preferences dialog in `apps/web/modules/assistant-access/notifications/`, opened from "People I assist", with sample result and last delivery status, and show principals the chat product in `assistants-view.tsx` (FR-046) (depends on T076, T115, T127)

### Implementation: response links

- [X] T129 [US5] Create `apps/web/app/api/assistant/respond/route.ts` following contracts/http-routes.md "Response page". It calls `AssistantBookingActionService` with route `CHAT_LINK` or `DIGEST_LINK`, or as the signed-in assistant when they have their own delegation (depends on T044, T123)
- [X] T130 [US5] Create `apps/web/app/assistant/respond/[token]/page.tsx` and `apps/web/modules/assistant-access/respond/respond-view.tsx`, with one confirmation button, an optional decline reason and no change on load (depends on T059, T115, T129)

### Implementation: daily digest (plan increment 7)

- [X] T131 [US5] Add the model using data-model.md `AssistantDigestLog.assistantId`, `AssistantDigestLog.localDate`, `AssistantDigestLog.status` and `AssistantDigestLog.createdAt` to `packages/prisma/schema.prisma`, with `packages/prisma/migrations/<ts>_add_assistant_digest_log/migration.sql` and `SLICE/repositories/AssistantDigestLogRepository.ts` (depends on T114)
- [X] T132 [P] [US5] Create the digest email in `packages/emails/src/templates/AssistantDigestEmail.tsx` and `packages/emails/templates/assistant-digest-email.ts`, grouped by principal, with the same fields as chat messages (FR-052, FR-056) (depends on T115)
- [X] T133 [US5] Implement `SLICE/services/AssistantDigestService.ts`: assistants whose local time is 07:00 to 12:00 and who have no row for that date, claimed by inserting the row, with `DIGEST` links created at send time (depends on T111, T123, T131, T132)
- [X] T134 [US5] Create `apps/web/app/api/cron/assistant-digest/route.ts` with route tests, and schedule it every 5 minutes in `apps/web/vercel.json`. It also expires old invitations and removes old rate events (depends on T012, T074, T133)

**Checkpoint**: Requests can be answered from chat and email. Previews answer nothing.

---

## Phase 8: User Story 6 - Review what an assistant did (Priority: P3)

**Goal**: Principals see 90 days of assistant activity on their own bookings.

**Independent Test**: Act once from the inbox, once while acting as the principal and once from chat, and find all three under the right assistant.

### Tests for User Story 6

- [X] T135 [P] [US6] Write `SLICE/services/__tests__/AssistantActivityService.integration-test.ts`: all four routes, the 90-day limit, former and deleted assistants, nothing about other principals, and paging
- [X] T136 [P] [US6] Write `apps/web/playwright/assistant-access/activity.e2e.ts` for the three acceptance scenarios

### Implementation for User Story 6

- [X] T137 [P] [US6] Add activity text to `packages/i18n/locales/en/common.json`
- [X] T138 [US6] Add a paged query by principal and assistant to `packages/features/booking-audit/lib/repository/PrismaBookingAuditRepository.ts` and its interface, using the new index, and implement `SLICE/services/AssistantActivityService.ts` (depends on T135)
- [X] T139 [US6] Add `principal.activity` to `ROUTER/_router.ts`, with a test that no procedure can change or delete entries (FR-066) (depends on T138)
- [X] T140 [US6] Create `apps/web/modules/assistant-access/activity/assistant-activity-view.tsx`, with a filter by assistant, linked from the Assistants settings page (depends on T057, T137, T139)

**Checkpoint**: Principals can review every assistant booking action.

---

## Phase 9: User Story 7 - See when a principal is free (Priority: P3)

**Goal**: A week view of free and busy time that never reveals personal events.

**Independent Test**: Put a distinctively titled event in the principal's connected calendar, then check the page and everything sent to the assistant's browser.

### Tests for User Story 7

- [X] T141 [P] [US7] Write `SLICE/services/__tests__/AssistantCalendarViewService.test.ts`: only `start` and `end` for busy time, a new upstream field does not appear, bookings come from the `Booking` table, and ranges over 14 days are refused
- [X] T142 [P] [US7] Write `apps/web/playwright/assistant-access/calendar-privacy.e2e.ts`: at every level, search all response bodies for a distinctive title in the inbox tab and the troubleshooter, and check that the principal still sees it (SC-008)

### Implementation for User Story 7

- [X] T143 [P] [US7] Add Calendar tab text to `packages/i18n/locales/en/common.json`
- [X] T144 [US7] Implement `SLICE/services/AssistantCalendarViewService.ts` with T045, returning time zone, working hours, date overrides, bookings and busy blocks (FR-043) (depends on T045, T141)
- [X] T145 [US7] Add `inbox.calendar` to `ROUTER/_router.ts` (depends on T144)
- [X] T146 [US7] Create the Calendar tab in `apps/web/modules/assistant-access/inbox/calendar/`, reusing the week view in `packages/features/calendars/weeklyview/` (depends on T066, T143, T145)

**Checkpoint**: Assistants can find free time without seeing private details.

---

## Phase 10: User Story 8 - Enable and limit the feature (Priority: P3)

**Goal**: Instance admins control the feature from Settings → Admin.

**Independent Test**: Change each setting as an admin and confirm its effect on a principal and an existing assistant.

### Tests for User Story 8

- [X] T147 [P] [US8] Write `SLICE/services/__tests__/AssistantMetricsService.integration-test.ts` for each FR-069 measure and the number of live join codes
- [X] T148 [P] [US8] Write `apps/web/playwright/assistant-access/admin.e2e.ts` for quickstart scenario 7, a lowered maximum, chat server approval, and refusal for non-admins

### Implementation for User Story 8

- [X] T149 [P] [US8] Add admin page text to `packages/i18n/locales/en/common.json`
- [X] T150 [US8] Implement `SLICE/services/AssistantMetricsService.ts` from delegation, history and delivery data, and add `admin.metrics` to `ROUTER/_router.ts` (research D17) (depends on T147)
- [X] T151 [US8] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` and `apps/web/modules/assistant-access/admin/admin-settings-view.tsx` with the settings, metrics and last digest run, and link it in `SettingsLayoutAppDirClient.tsx` (depends on T119, T131, T149, T150)

**Checkpoint**: All stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T152 [P] Write the admin guide in `apps/docs/content/assistant-access.mdx` and list it in `apps/docs/content/_meta.ts`: enabling, limits, approving chat servers, cron setup for self-hosted instances, and redacting tokens in reverse-proxy logs
- [X] T153 [P] Write `SLICE/__tests__/logSafety.integration-test.ts`: capture logs and `Task` rows during an invitation, chat delivery and link answer, and search for links, codes, chat addresses and answers (FR-068). Also check that every FR-067 event is logged
- [X] T154 [P] Check that all new interface and email text uses translation keys, and that new pages work with a keyboard and on mobile, in `apps/web/modules/assistant-access/` and `packages/emails/src/templates/Assistant*.tsx` (FR-073)
- [X] T155 Run a security review of the full feature against `contracts/access-policy.md`, `contracts/http-routes.md` and `contracts/chat-delivery.md`. Add a failing test for each finding before fixing it
- [X] T156 Run every scenario and final check in `specs/001-assistant-access/quickstart.md`, including the timed inbox with 14 principals, and record the results in the PR
- [X] T157 Run `yarn type-check:ci --force`, `yarn biome check --write .` and the full `TZ=UTC yarn test` from the repository root, and compare with the T001 baseline
- [ ] T158 Before beta, a person must check link previews in Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat and Zulip (SC-009), and record the results against `specs/001-assistant-access/quickstart.md`. An agent without those accounts must leave this task open

---

## Dependencies & Execution Order

### Phase dependencies

```text
Phase 1 Setup
  └─ Phase 2 Foundational: 2A → 2C → 2D, with 2B before 2D
       ├─ US1 (P1) ─┬─ US3 (P1) ──┐
       │            └─ US6 (P3) *  │
       ├─ US2 (P1) ─┬─ US4 (P2)    │
       │            └─ US7 (P3)    │
       └───────────────────────────┴─ US5 (P2) ── US8 (P3)
                                                    └─ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 | Phase 2 | |
| US2 | Phase 2 | Uses fixture delegations, so it does not wait for US1 |
| US3 | US1 | Extends its settings page and email service. Its browser test (T071) also needs the US2 inbox (T066) |
| US4 | US2 (T067) | Adds acting-as to the same booking routes |
| US5 | US1 (T059), US3 (T074, T076) | Adds to the ending method, settings page and token headers |
| US6 | US1 (T057) | Adds to the settings page. \* Its full test also needs US4 and US5, for the acting-as and chat entries |
| US7 | US2 (T066) | Adds a tab to the inbox. Its troubleshooter test also needs US4 (T093) |
| US8 | US5 (T119, T131) | Shows chat approvals and the last digest run. Settings already work through tRPC from T019 |

### Mapping to the plan's increments

| Increment | Tasks |
|---|---|
| 1 | Phase 1, 2A |
| 2 | 2B, 2C, 2D |
| 3 | US1, US3 |
| 4 | US2 |
| 5 | US4 |
| 6 | US5 notifications and response links |
| 7 | US5 daily digest |
| 8 | US6, US7 |
| 9 | US8, Polish |

### Requirement coverage

| Requirements | Main tasks |
|---|---|
| FR-001 to FR-014 | T007, T013, T047 to T058 |
| FR-015 to FR-019 | T008, T016, T017, T043, T044, T077, T080, T088 |
| FR-020 | T081, T086 |
| FR-021 to FR-026 | T060 to T066 |
| FR-027 to FR-036 | T077 to T105 |
| FR-037 to FR-042 | T057, T069 to T076, T121 |
| FR-043, FR-044 | T045, T093, T103, T141 to T146 |
| FR-045 to FR-055 | T106 to T128 |
| FR-056 | T111, T131 to T134 |
| FR-057 to FR-062 | T062, T067, T110, T123, T129, T130 |
| FR-063 to FR-065 | T028 to T044, T068 |
| FR-066 | T135 to T140 |
| FR-067, FR-068 | T014, T059, T098, T153 |
| FR-069 | T147, T150 |
| FR-070 to FR-072 | T003, T007, T019, T055, T119, T151 |
| FR-073 | T154 |

### Shared files

These files are touched by several tasks, so do not edit them in parallel: `packages/prisma/schema.prisma`, `packages/i18n/locales/en/common.json`, `ROUTER/_router.ts`, `assistants-view.tsx`, and `SettingsLayoutAppDirClient.tsx`. When stories run at the same time, merge changes to them in small PRs. Merge each migration before the code that uses it.

---

## Parallel Examples

```text
Foundational: T021 to T027 together (one handler's tests each)
              then T037 to T042 together (one handler each)
US1: T047, T048, T049, T050 together; then T051, T052, T053 together
US2: T060, T061, T062 together
US3: T069, T070, T071 together; then T072, T073 together
US4: T077 to T081 together; after T088: T091, T092, T094 together; later T104, T105 together
US5: T106 to T112 together; then T115, T116, T118 together
US6: T135, T136, T137 together
US7: T141, T142, T143 together
US8: T147, T148, T149 together
```

After Phase 2, one person can take US1 then US3 while another takes US2 then US4.

---

## Implementation Strategy

### MVP

1. Finish Phases 1 and 2. The handler repairs are useful on their own.
2. Finish US1 and check it alone. This is the smallest demonstrable step.
3. Finish US2 and US3 before anyone relies on it. An invitation has no practical use without the inbox, and access must be possible to end. **The usable MVP is all three P1 stories.**

### Release rules

- Keep the feature flag off for beta partners until US1 to US5 (without the digest) are merged and T077 to T081 pass, as the plan requires.
- Partners with internal chat need T119 or the page from T151 before testing.
- Confirm the plan's "Confirm at design review" items and decisions G1 to G8 before T007 merges.

### Incremental delivery

US1 → US2 → US3 → US4 → US5 → US6 → US7 → US8. Stop at each checkpoint and run that story's independent test.
