---

description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec's success criteria (SC-004 to SC-007) are defined as test results, `contracts/acting-as-policy.md` lists required
tests, and the repository requires 80% coverage of new code. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story. US1, US2 and US3 are all P1; US3 comes before US2, as in the plan's delivery order, because
delegated access must not ship without a way to withdraw it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours (different files) once any task named after "depends on" is done
- **[Story]**: The user story the task belongs to
- **D1–D18** and **F1–F19** refer to `research.md`. Field rules are cited as `data-model.md` followed by `Entity.field` and are not repeated here

## Path Conventions

- `AA/` = `packages/features/assistant-access/`
- `TRPC/` = `packages/trpc/server/routers/viewer/`
- `WEB/` = `apps/web/`
- `PAGES/` = `apps/web/app/(use-page-wrapper)/`

Everything else is relative to the repository root.

**Rules for every task**: use `select`; no Prisma outside repositories; `ErrorWithCode` in features and `TRPCError` in routers; no `as any`; no
barrel imports; put UI and email text in `packages/i18n/locales/en/common.json`. Tasks that touch `common.json` or a shared `_router.tsx` must
merge those edits one at a time, even when marked [P].

---

## Phase 1: Setup

**Purpose**: Settle the three unconfirmed assumptions in `research.md` ("Checks to run first") before building on them

- [X] T001 Install dependencies, run `yarn prisma generate`, then record the current results of `yarn type-check:ci --force` and `TZ=UTC yarn test` in the pull request notes, so later failures can be compared with them (setup steps in `specs/001-assistant-access/quickstart.md`)
- [X] T002 [P] Write `packages/trpc/server/middlewares/procedureMeta.test.ts`, proving that a middleware on a base procedure receives the final procedure's `meta`, both over HTTP and through `createCallerFactory`. If it does not, update D3 in `specs/001-assistant-access/research.md` before starting Phase 6
- [X] T003 [P] Check in a running app that a `has: [{ type: "cookie" }]` matcher works in `apps/web/proxy.ts` for both cookie names in `contracts/acting-as-policy.md`. Record the result, or the fallback matcher, under D16 in `specs/001-assistant-access/research.md`
- [X] T004 [P] Compare the adapter table in `specs/001-assistant-access/contracts/chat-notifications.md` with the current webhook documentation of Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat and Zulip. Correct the table and record sources in `specs/001-assistant-access/research.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Fix two existing booking bugs the feature relies on, then add the tables and the single access decision point

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Fixes for all users (separate `fix:` pull requests)

- [X] T005 [P] Add failing tests showing that confirming, declining or cancelling a series leaves another organizer's bookings with the same `recurringEventId` unchanged, in `packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts` and `packages/features/bookings/lib/handleCancelBooking/test/handleCancelBooking.test.ts`
- [X] T006 Add the organizer's `userId` to every query that matches on `recurringEventId` (F8) in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `packages/features/bookings/lib/handleConfirmation.ts` and `packages/features/bookings/lib/handleCancelBooking.ts`; depends on T005
- [X] T007 Add the `BookingActionClaim` model to `packages/prisma/schema.prisma` with its own migration `packages/prisma/migrations/<timestamp>_add_booking_action_claim/migration.sql`, following `data-model.md` `BookingActionClaim.key`, `data-model.md` `BookingActionClaim.token` and `data-model.md` `BookingActionClaim.expiresAt`
- [X] T008 [P] Write `AA/services/BookingActionClaimService.integration-test.ts`: two simultaneous claims give one winner, an expired claim can be taken over, and only the token holder can release
- [X] T009 Create `AA/repositories/BookingActionClaimRepository.ts`, `AA/services/BookingActionClaimService.ts` and their DI files in `AA/di/`. Use the series key whenever the booking has a `recurringEventId`, even for an action on one booking, so that single and whole-series actions exclude each other; depends on T007, T008
- [X] T010 In `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, take the claim for all callers, re-read the status, require `PENDING`, and release in `finally`. Accept an already-held claim as a server-only argument so that callers holding one do not block themselves. Add overlap and already-declined tests to `confirm.handler.test.ts` and keep existing tests unchanged; depends on T006, T009

### Schema and shared code

- [X] T011 Add the enums, the remaining 7 models and the `User` back-relations to `packages/prisma/schema.prisma`, with foreign keys, indexes and uniques as in `specs/001-assistant-access/data-model.md`. Generate `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` and add the partial unique index by hand. Get schema approval at review, as `CLAUDE.md` asks; depends on T007
- [X] T012 Seed the disabled `assistant-access` flag in `packages/prisma/migrations/<timestamp>_seed_assistant_access_feature/migration.sql` and add it to `AppFlags` in `packages/features/flags/config.ts`; depends on T011
- [X] T013 [P] Create `AA/lib/accessLevels.ts` (order, comparison, effective level) and `AA/lib/accessLevels.test.ts`, following the order in `data-model.md` `AssistantDelegation.level`
- [X] T014 [P] Create `packages/lib/dto/AssistantAccessDto.ts` with string-literal unions and Zod schemas for the outputs in `specs/001-assistant-access/contracts/trpc-procedures.md`. Preference DTOs have no field for the chat address
- [X] T015 [P] Create `AA/lib/assistantAccessLogger.ts` with one typed function per FR-054 event, accepting only ids, levels, statuses, codes and durations, and `AA/lib/assistantAccessLogger.test.ts`
- [X] T016 Create `AA/repositories/AssistantDelegationRepository.ts`, including conditional status updates and a method that locks the principal's user row, using `data-model.md` `AssistantDelegation.principalUserId`, `data-model.md` `AssistantDelegation.assistantUserId` and `data-model.md` `AssistantDelegation.status`; depends on T011
- [X] T017 [P] Create `AA/repositories/AssistantAccessSettingsRepository.ts`, returning defaults when the row is missing, per `data-model.md` `AssistantAccessSettings.id`, `data-model.md` `AssistantAccessSettings.maxLevel`, `data-model.md` `AssistantAccessSettings.maxAssistantsPerPrincipal` and `data-model.md` `AssistantAccessSettings.allowedChatHosts`; depends on T011
- [X] T018 [P] Create `AA/repositories/AssistantNotificationPreferenceRepository.ts`; `data-model.md` `AssistantNotificationPreference.chatUrlEncrypted` is selected by one delivery-only method; depends on T011
- [X] T019 [P] Create `AA/repositories/AssistantNotificationDeliveryRepository.ts` with a create that ignores duplicates, a conditional claim, and skip-pending-for-delegation, using `data-model.md` `AssistantNotificationDelivery.status`, `data-model.md` `AssistantNotificationDelivery.claimedUntil` and `data-model.md` `AssistantNotificationDelivery.dedupeKey`; depends on T011
- [X] T020 Create `AA/di/tokens.ts` and modules for the repositories above, and register the tokens in `packages/features/di/tokens.ts`; depends on T009, T016, T017, T018, T019
- [X] T021 [P] Write `AA/services/AssistantAccessResolver.test.ts`: every rule under "Rules" in `data-model.md`, flag off, either account locked, null assistant, maximum level, mutual and chained delegations, and no caching between calls
- [X] T022 Implement `AA/services/AssistantAccessResolver.ts` with its module and container in `AA/di/`. It reads the flag through the uncached `PrismaFeatureRepository` (F14) and offers: resolve one delegation for a caller, list a caller's usable delegations, and find one by principal and caller; depends on T020, T013, T021
- [X] T023 Create `TRPC/assistantAccess/_router.ts` with a base procedure that returns `NOT_FOUND` while the flag is off. Mount it in `TRPC/_router.tsx`, add `WEB/pages/api/trpc/assistantAccess/[trpc].ts`, and add the endpoint to `packages/trpc/react/shared.ts`; depends on T022

**Checkpoint**: Both booking fixes can ship alone. The tables exist, and one service decides whether access exists.

---

## Phase 3: User Story 1 - Grant an assistant access (Priority: P1) 🎯 MVP

**Goal**: A principal invites someone by email and level; they join by link or by code

**Independent Test**: Invite two people, have one join by link and the other by code, and see both as active assistants at the chosen levels (quickstart scenario 1)

### Tests for User Story 1

- [X] T024 [P] [US1] Write `AA/services/AssistantDelegationService.test.ts` for invite, resend, regenerate, cancel, accept and join: self-invite, already active, expired, replaced token, mismatched email, unverified email, maximum level and assistant limit
- [X] T025 [P] [US1] Write `AA/services/AssistantDelegationService.integration-test.ts`: simultaneous accepts give one success, simultaneous invites cannot exceed the limit, and parallel wrong codes cannot pass the cut-off
- [X] T026 [P] [US1] Write `AA/services/AssistantAccessLimiter.integration-test.ts` for the three limits in D10 with `UNKEY_ROOT_KEY` unset

### Implementation for User Story 1

- [X] T027 [P] [US1] Create `AA/lib/invitationSecrets.ts` and its test: link token and hash, 6-digit code from `crypto.randomInt`, and code encryption (D9), per `data-model.md` `AssistantDelegation.linkTokenHash` and `data-model.md` `AssistantDelegation.joinCodeEncrypted`
- [X] T028 [US1] Implement `AA/repositories/AssistantAccessRateEventRepository.ts` and `AA/services/AssistantAccessLimiter.ts` with a per-user advisory lock and `data-model.md` `AssistantAccessRateEvent.kind`; add DI files in `AA/di/`; depends on T026
- [X] T029 [US1] Implement invite, resend, regenerate code and cancel in `AA/services/AssistantDelegationService.ts`, using `data-model.md` `AssistantDelegation.invitedEmail`, `data-model.md` `AssistantDelegation.label`, `data-model.md` `AssistantDelegation.level` and `data-model.md` `AssistantDelegation.expiresAt`. Check self-invite, maximum level, assistant limit and the daily email limit; depends on T027, T028, T024, T025
- [X] T030 [US1] Implement accept by link and join by code in `AA/services/AssistantDelegationService.ts`. Count the attempt before comparing (D10), return one identical failure for every wrong principal, code or invitation, and create the preferences row in the same transaction. Fields: `data-model.md` `AssistantDelegation.joinCodeAttempts`, `data-model.md` `AssistantDelegation.joinMethod`, `data-model.md` `AssistantDelegation.acceptedAt`, `data-model.md` `AssistantDelegation.assistantName`, `data-model.md` `AssistantNotificationPreference.delegationId`, `data-model.md` `AssistantNotificationPreference.assistantUserId`, `data-model.md` `AssistantNotificationPreference.digestEnabled` and `data-model.md` `AssistantNotificationPreference.events`; depends on T029
- [X] T031 [P] [US1] Create the invitation, assistant-joined and join-codes-disabled emails in `packages/emails/templates/assistant-invitation-email.ts`, `assistant-joined-email.ts` and `assistant-codes-disabled-email.ts`, with `packages/emails/src/templates/AssistantInvitationEmail.tsx`, `AssistantJoinedEmail.tsx` and `AssistantCodesDisabledEmail.tsx`. The joined email points out a different or unverified address and links to removal (FR-007). Names and labels are plain text (FR-041)
- [X] T032 [US1] Create `packages/emails/assistant-access-email-service.ts` and send these emails from `AA/services/AssistantDelegationService.ts` after commit. A failed send is logged and never undoes the change; depends on T030, T031
- [X] T033 [US1] Add `listAssistants`, `invite`, `resendInvitation`, `regenerateCode`, `cancelInvitation`, `getInvitation`, `acceptInvitation`, `joinWithCode` and `listPrincipals` in `TRPC/assistantAccess/`, one handler and schema file each, following `contracts/trpc-procedures.md`. Add `TRPC/assistantAccess/invitations.test.ts` for output fields, identical errors and other people's ids; depends on T032, T023, T014, T015
- [X] T034 [P] [US1] Remove `/assistant/join/*` and `/assistant/decide/*` paths from error reports in `apps/web/instrumentation-client.ts`, `apps/web/sentry.server.config.ts` and `apps/web/sentry.edge.config.ts`, covering events and transactions. Use one shared helper, `WEB/lib/assistant-access/redactTokenPaths.ts`, with a test
- [X] T035 [P] [US1] Set the three response headers from `contracts/http-routes.md` for token pages in `apps/web/next.config.ts`, and leave third-party scripts out of those pages
- [X] T036 [US1] Create `PAGES/assistant/join/[token]/page.tsx` and `PAGES/assistant/join/page.tsx` with views in `WEB/modules/assistant-access/join/`. Opening the page changes nothing; signed-out visitors return through `callbackUrl` after sign-in or sign-up; depends on T033, T034, T035
- [X] T037 [US1] Create `PAGES/settings/(settings-layout)/my-account/assistants/page.tsx` and `WEB/modules/assistant-access/settings/assistants-view.tsx` with the active list, pending invitations with code and expiry, invite dialog and people I assist. The dialog says that assistants at every level see all of the principal's bookings. Add the flag-gated entry in `PAGES/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`; depends on T033
- [X] T038 [US1] Add invite, join by link through sign-in, and join by code to `apps/web/playwright/assistant-access.e2e.ts`; depends on T036, T037

**Checkpoint**: Delegations can be created. They give no access to anything yet.

---

## Phase 4: User Story 3 - Remove or change an assistant's access (Priority: P1)

**Goal**: Removal, leaving, a lower level, locking and deletion apply from the next request

**Independent Test**: End a delegation in each possible way and check that the resolver refuses it on the next call and that its secrets are gone. The checks on an open inbox, acting-as tab and chat link are added with those stories (T068, T095, T120)

### Tests for User Story 3

- [X] T039 [P] [US3] Write `AA/services/endDelegation.integration-test.ts`: remove, leave, lock and delete for each account; unlocking restores nothing; token, code and preferences are gone and pending deliveries are `SKIPPED`; the assistant's name remains
- [X] T040 [P] [US3] Add tests that each known lock site ends delegations in `TRPC/admin/lockUserAccount.handler.test.ts`, `packages/features/api-keys-legacy/api-keys/lib/autoLock.test.ts` and `apps/web/app/api/auth/signup/handlers/calcomSignupHandler.test.ts`

### Implementation for User Story 3

- [X] T041 [US3] Implement `updateAssistant`, `removeAssistant`, `leave` and `endAllForUser` in `AA/services/AssistantDelegationService.ts`, doing everything under "On every end" in `data-model.md` in one transaction and setting `data-model.md` `AssistantDelegation.endReason` and `data-model.md` `AssistantDelegation.endedAt`; depends on T039
- [X] T042 [US3] Call `endAllForUser` after locking in `TRPC/admin/lockUserAccount.handler.ts`, in `lockUser` in `packages/features/api-keys-legacy/api-keys/lib/autoLock.ts`, and in `apps/web/app/api/auth/signup/handlers/calcomSignupHandler.ts`, the only caller of `UserRepository.lockByEmail`; the repository itself stays free of business logic; depends on T041, T040
- [X] T043 [US3] Make `AA/services/AssistantAccessResolver.ts` end an active delegation when it finds either account locked (D15), and cover it in its test; depends on T041
- [X] T044 [P] [US3] Create the removed-assistant email in `packages/emails/templates/assistant-removed-email.ts` and `packages/emails/src/templates/AssistantRemovedEmail.tsx`
- [X] T045 [US3] Add `updateAssistant`, `removeAssistant` and `leave` in `TRPC/assistantAccess/`, send the removal email through `packages/emails/assistant-access-email-service.ts`, and test ownership checks in `TRPC/assistantAccess/management.test.ts`; depends on T041, T044
- [X] T046 [US3] Add change level, edit label, remove and leave, with confirmation dialogs, to `WEB/modules/assistant-access/settings/assistants-view.tsx`. The joined email's link opens the remove dialog; depends on T045
- [X] T047 [US3] Add change, remove and leave to `apps/web/playwright/assistant-access.e2e.ts`; depends on T046

**Checkpoint**: Access can be granted and reliably withdrawn. Delegated access may now be built on top.

---

## Phase 5: User Story 2 - Handle every principal's bookings from one inbox (Priority: P1)

**Goal**: One list of all principals' bookings, with inline actions recorded and attributed to the assistant

**Independent Test**: With one assistant and two principals, process requests for both from the inbox and check attendee emails and booking history (quickstart scenario 2)

### Tests for User Story 2

- [X] T048 [P] [US2] Write `AA/services/AssistantBookingAuthorizer.test.ts`: current organizer only, moved bookings, attendee-only bookings, team bookings, and the same `NOT_FOUND` for missing and foreign bookings
- [X] T049 [P] [US2] Write `AA/services/AssistantActivityRecorder.integration-test.ts`: started, succeeded and failed outcomes, and a `BookingAudit` row for every Bookings-level action with the flag `booking-audit` off and no organization
- [X] T050 [P] [US2] Write `TRPC/assistantAccess/assistantBookingActions.test.ts`: every action for own and foreign principals, a series mixed with another organizer's bookings, event-type rules, the principal acting at the same moment, and extra client fields ignored
- [X] T051 [P] [US2] Write `AA/services/AssistantInboxService.integration-test.ts`: the four views, filters, unknown principals ignored, paging, and one query regardless of the number of principals

### Recording and attribution

- [X] T052 [US2] Create `AA/repositories/AssistantActivityRepository.ts` and `AA/lib/activityActions.ts` (the fixed action list), using `data-model.md` `AssistantActivity.id`, `data-model.md` `AssistantActivity.principalUserId`, `data-model.md` `AssistantActivity.action`, `data-model.md` `AssistantActivity.itemType`, `data-model.md` `AssistantActivity.itemId`, `data-model.md` `AssistantActivity.route`, `data-model.md` `AssistantActivity.outcome`, `data-model.md` `AssistantActivity.delegationId`, `data-model.md` `AssistantActivity.assistantUserUuid` and `data-model.md` `AssistantActivity.assistantName`
- [X] T053 [P] [US2] Add the optional context in `data-model.md` `BookingAuditContextSchema.onBehalfOf` to `packages/features/booking-audit/lib/dto/types.ts`, and a synchronous write path for assistant entries in `packages/features/booking-audit/lib/service/AssistantBookingAuditWriter.ts`, reusing the existing action services. Leave other entries' flag and organization checks alone
- [X] T054 [US2] Implement `AA/services/AssistantActivityRecorder.ts` with `run(entry, fn)` as in D7, and update `data-model.md` `AssistantDelegation.lastActivityAt`; depends on T052, T053, T049
- [X] T055 [US2] Show "by <name> (assistant)" and the route in `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts` and `WEB/modules/booking-audit/components/BookingHistory.tsx`, taking the name from the activity row if the account is deleted. Make sure the principal can read assistant entries without an organization; depends on T054
- [X] T056 [US2] Add `data-model.md` `CalendarEvent.actedBy` to `packages/types/Calendar.d.ts` and show it in the shared layout `packages/emails/src/templates/BaseScheduledEmail.tsx` and any attendee template that bypasses it, with separate wording for direct actions and notification links. Test the attendee emails in `packages/emails/src/templates/actedBy.test.tsx`, including that the assistant's address never appears
- [X] T057 [US2] Remove `actedBy` in `packages/features/webhooks/lib/sendPayload.ts` and `packages/lib/CalEventParser.ts`, and before the calendar and app calls made by the booking handlers. Test webhook payloads and calendar descriptions; depends on T056

### Booking actions

- [X] T058 [US2] Implement `AA/services/AssistantBookingAuthorizer.ts` (booking, then current organizer, then delegation). Do not use `BookingAccessService` (F6); depends on T048
- [X] T059 [US2] Accept server-only `actedBy` in `TRPC/bookings/confirm.handler.ts`, `requestReschedule.handler.ts`, `editLocation.handler.ts` and `addGuests.handler.ts`, and in `packages/features/bookings/lib/handleConfirmation.ts` and `packages/features/bookings/lib/handleCancelBooking.ts`. None of the Zod input schemas may accept it; depends on T010, T057
- [X] T060 [US2] Implement `TRPC/assistantAccess/assistantBookingActions.ts` for confirm, decline, request reschedule, cancel, add guests, change location and mark no-show. Each one authorizes, claims, re-checks the status, records, and calls the existing handler as the organizer with server-built input. Pass the held claim to `confirmHandler`, take the series id from the booking, set `cancelledBy` to the principal's email, check that a location credential is the principal's, and allow no-show only after the start time; depends on T058, T054, T059, T050
- [X] T061 [US2] Implement `AA/services/AssistantInboxService.ts` and the booking query it needs in `packages/features/bookings/repositories/BookingRepository.ts`, returning each row's `allowedActions` from status, level and event-type rules; depends on T051
- [X] T062 [US2] Add `inbox.list`, the action procedures and `inbox.locationOptions` in `TRPC/assistantAccess/inbox/_router.ts` with handlers and schemas, using the errors in `contracts/trpc-procedures.md`; depends on T060, T061
- [X] T063 [US2] Make the manage pages recognise an assistant (`contracts/http-routes.md`, "Changes to existing routes") through a helper in `WEB/lib/assistant-access/resolveManagePageActor.ts`. Use it in `apps/web/pages/api/book/event.ts` for reschedules and `apps/web/app/api/cancel/route.ts`, and pass `actedBy` through `packages/features/bookings/lib/service/RegularBookingService.ts`. An attendee stays an attendee, client-sent `cancelledBy` and `rescheduledBy` are replaced, and the route is `MANAGE_PAGE`. Add tests beside the helper; depends on T060
- [X] T064 [US2] Give a signed-in assistant the organizer's options and rules on `WEB/modules/bookings/views/bookings-single-view.tsx` and its `getServerSideProps`, and in `WEB/lib/reschedule/[uid]/getServerSideProps.ts`, without adding private data to the page; depends on T063

### Interface

- [X] T065 [US2] Create `PAGES/(main-nav)/assistant/inbox/page.tsx` and `WEB/modules/assistant-access/inbox/inbox-view.tsx` with rows, filters (default: all principals, "Needs action"), empty state and paging; 404 with no usable delegation; depends on T062
- [X] T066 [US2] Add inline actions and dialogs in `WEB/modules/assistant-access/inbox/components/`, reusing `apps/web/components/dialog/` and `apps/web/components/booking/actions/` where they accept a different mutation. On `CONFLICT`, show the current state and refresh the row. Reschedule opens the existing page; depends on T065, T064
- [X] T067 [US2] Add the inbox link for users with a usable delegation in `WEB/modules/shell/navigation/Navigation.tsx` and `WEB/modules/shell/navigation/useMobileMoreItems.ts`; depends on T065
- [X] T068 [US2] Add a revocation test in `TRPC/assistantAccess/inbox/revocation.test.ts`: after removal or with the flag off, the next inbox list, action and manage-page change are refused; depends on T062, T063
- [X] T069 [US2] Add inbox actions, attendee email text and history text to `apps/web/playwright/assistant-access.e2e.ts`; depends on T066, T055

**Checkpoint**: US1, US3 and US2 together are the first useful release.

---

## Phase 6: User Story 4 - Act as a principal (Priority: P2)

**Goal**: An assistant works in the principal's account within the granted level, and everything else is refused

**Independent Test**: At each level, use every available section and try pages and direct calls outside it (quickstart scenario 4)

### Tests for User Story 4 (release blockers)

- [X] T070 [P] [US4] Write `packages/trpc/server/assistantAccessPolicy.test.ts`, walking `appRouter` and comparing each procedure's metadata with the checked-in list `packages/trpc/server/assistantAccessPolicy.snapshot.json`. Fail for a new procedure or a permitted mutation without `activity`
- [X] T071 [P] [US4] Write `packages/trpc/server/assistantAccessEnforcement.test.ts`, calling every procedure directly at every level; anything outside the level must return `FORBIDDEN` before its handler runs (SC-007)
- [X] T072 [P] [US4] Write `packages/trpc/server/middlewares/sessionMiddleware.test.ts`: states `none`, `active` and `ended`; missing and wrong header; admin principal; admin impersonation; expected account for server-side callers; and the cached session unchanged

### Enforcement, with nothing permitted yet

- [X] T073 [US4] Add the `ProcedureMeta` type to `packages/trpc/server/trpc.ts` and `actingAs` to `packages/trpc/server/createContext.ts`; depends on T002
- [X] T074 [P] [US4] Create `AA/lib/actingAsCookie.ts` (names, options, read, write, clear) and its test, as in `contracts/acting-as-policy.md`
- [X] T075 [US4] Resolve the state and enforce the metadata in `packages/trpc/server/middlewares/sessionMiddleware.ts`: rebuild `user` and `session` for the principal with role `USER` and no organization rights, record permitted mutations through `AssistantActivityRecorder`, and return the error codes in the contract. `getServerSession` stays unchanged (D2); depends on T073, T074, T072, T071
- [X] T076 [US4] Mark `listPrincipals` as `"self"` and add `getActingAs`, also `"self"`, in `TRPC/assistantAccess/_router.ts`. Create the list for T070 with every other procedure refused; depends on T075, T070
- [X] T077 [P] [US4] Create `WEB/lib/assistant-access/requirePageAccess.ts` and its test: returns the effective user for a permitted page, redirects to `/bookings/upcoming` when the level is too low and to `/api/assistant-access/ended` when access has ended
- [X] T078 [US4] Create `WEB/app/api/assistant-access/acting-as/route.ts` and `WEB/app/api/assistant-access/ended/route.ts` with tests, as in `contracts/http-routes.md`. Log each switch (FR-054); depends on T074, T015
- [X] T079 [US4] Redirect pages outside the fixed list when the cookie is present in `apps/web/proxy.ts`, and cover it in `apps/web/proxy.test.ts`; depends on T003, T074

### Switching and showing the state

- [X] T080 [US4] Create `WEB/modules/assistant-access/ActingAsProvider.tsx` and `WEB/modules/assistant-access/hooks/useEffectiveUser.ts`, seeded by the server when the page is rendered. Send `x-cal-acting-as` from `apps/web/app/_trpc/trpc-client.ts` and from browser calls to the REST routes in the policy. On `CONFLICT`, ask the user to reload; on `ASSISTANT_ACCESS_ENDED`, go to the ended route; depends on T076, T078
- [X] T081 [US4] Show the banner with name, level and "Switch back" on every page through `WEB/modules/shell/Shell.tsx`, the settings layout and pages without the shell. Add "Act as" to `WEB/modules/shell/user-dropdown/UserDropdown.tsx`. Switching does a full page load; depends on T080
- [X] T082 [US4] While acting-as, show only permitted sections in `WEB/modules/shell/navigation/Navigation.tsx`, `useMobileMoreItems.ts`, `WEB/modules/shell/Kbar.tsx` and `PAGES/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`. Skip `getUserTopBanners` in `WEB/modules/shell/banners/useBanners.ts`. Use the effective user instead of `useSession` in permitted views; depends on T080

### Bookings level

- [X] T083 [US4] Mark and guard the Bookings-level reads in `TRPC/bookings/_router.tsx`, `TRPC/me/_router.tsx` and `TRPC/apps/_router.tsx`, with the limits in `contracts/acting-as-policy.md`. Refuse team and user filters, return only the listed `me.get` fields, and remove calendar references; depends on T076
- [X] T084 [US4] Send acting-as `confirm`, `requestReschedule`, `editLocation`, `addGuests` and `markNoShow` through `TRPC/assistantAccess/assistantBookingActions.ts` with route `ACTING_AS`, in `TRPC/bookings/_router.tsx` and `packages/trpc/server/routers/loggedInViewer/_router.tsx`. The action service writes the activity row, so the middleware must not write a second one; depends on T083
- [X] T085 [US4] Use the acting-as state and header in `apps/web/app/api/cancel/route.ts` and `apps/web/pages/api/book/event.ts`, recording `ACTING_AS`, and refuse `/api/integrations/*` in `apps/web/pages/api/integrations/[...args].ts`; depends on T075, T063
- [X] T086 [US4] Apply T077 in `PAGES/(main-nav)/bookings/[status]/page.tsx` and `PAGES/(main-nav)/booking/[uid]/logs/page.tsx`. In `WEB/modules/bookings/`, turn off controls whose calls are refused, such as saved filter segments, member filters, `listWithTeam` and reporting; depends on T083, T084, T085, T077, T082

### Bookings & availability level

- [X] T087 [US4] Mark and guard the procedures in `TRPC/availability/_router.tsx`, `TRPC/availability/schedule/_router.tsx`, `TRPC/ooo/_router.tsx` and `TRPC/holidays/_router.ts`. Schedule and `userId` inputs must belong to the principal, and out-of-office may only forward to the principal's existing choices; depends on T076
- [X] T088 [US4] Create `TRPC/travelSchedules/update.handler.ts` and `update.schema.ts`, sharing the save logic now inside `TRPC/me/updateProfile.handler.ts` (F16), and mark both travel-schedule procedures; depends on T076
- [X] T089 [US4] Apply T077 in `PAGES/(main-nav)/availability/page.tsx`, `PAGES/availability/[schedule]/page.tsx` and `PAGES/settings/(settings-layout)/my-account/out-of-office/page.tsx`. Bypass `unstable_cache` while acting-as and add the effective user id to its key (F4). Open `apps/web/components/settings/TravelScheduleModal.tsx` from the availability page and hide the troubleshooter link; depends on T087, T088, T077, T082

### Full calendar management level

- [X] T090 [P] [US4] Create `TRPC/eventTypes/assistantEventTypeGuard.ts` and its test: personal event types only, refused fields as in the contract, unchanged refused fields dropped, and credentials limited to the principal's
- [X] T091 [US4] Mark and guard the event-type procedures in `TRPC/eventTypes/_router.ts`, `TRPC/eventTypes/heavy/_router.ts`, `eventTypeOrder` in `packages/trpc/server/routers/loggedInViewer/_router.tsx` and `bulkUpdateToDefaultAvailability` in `TRPC/availability/schedule/_router.tsx`, with the reduced `eventTypes.get` output; depends on T090, T076
- [X] T092 [US4] Mark `connectedCalendars` with its reduced output in `TRPC/calendars/_router.tsx`. In `apps/web/app/api/availability/calendar/route.ts`, support acting-as for `POST` and `DELETE`, refuse `GET`, check that the credential belongs to the effective user, and record the change; depends on T076
- [X] T093 [US4] Apply T077 in `PAGES/(main-nav)/event-types/page.tsx`, `PAGES/event-types/[type]/page.tsx` and `PAGES/settings/(settings-layout)/my-account/calendars/page.tsx`, with the same cache change as T089. Hide apps, payments and webhooks tabs, private-link and host calls that are refused, "connect calendar" and destination calendar in `WEB/modules/event-types/components/EventTypeWebWrapper.tsx` and `WEB/modules/calendars/components/SelectedCalendarsSettingsWebWrapper.tsx`; depends on T091, T092, T077, T082

### Story checks

- [X] T094 [US4] Write `packages/trpc/server/assistantAccessPrivacy.integration-test.ts`: put "Oncology appointment" in a connected calendar, call everything permitted at each level, and search the raw responses (SC-006); depends on T084, T087, T091, T092
- [X] T095 [US4] Write `WEB/lib/assistant-access/revocation.test.ts`: ending access or lowering the level between two calls refuses the second for tRPC, the three REST routes and the cached pages (SC-004); depends on T086, T089, T093
- [X] T096 [US4] Add acting-as tests to `apps/web/playwright/assistant-access-acting-as.e2e.ts`: every permitted page at every level, redirects, banner, admin principal, and a stale second tab; depends on T086, T089, T093, T081

**Checkpoint**: Each level can ship as soon as its own tasks, T070, T071 and T094 pass for it.

---

## Phase 7: User Story 5 - Get requests in team chat (Priority: P2)

**Goal**: Requests arrive in the assistant's chat and daily digest, with links that accept or decline safely

**Independent Test**: Connect a channel, create a request, and accept it from the message in a signed-out browser (quickstart scenario 5)

### Tests for User Story 5

- [X] T097 [P] [US5] Write `AA/notifications/chatDestinationPolicy.test.ts` for every row and note under "Destination rules" in `contracts/chat-notifications.md`, including IPv4 inside IPv6 and several resolved addresses
- [X] T098 [P] [US5] Write `AA/notifications/ChatDeliveryClient.test.ts` against local servers with injected rules: the connection uses the checked address, redirects keep the POST body, the third redirect passes and the fourth fails, a redirect to a refused address returns no response text, and time and size limits hold
- [X] T099 [P] [US5] Write `AA/lib/decisionLink.test.ts` and `WEB/app/api/assistant-access/decide/route.test.ts`: tampering, every row of the failure table, no change on `GET` and `HEAD`, and a repeated `POST`
- [X] T100 [P] [US5] Write `AA/notifications/AssistantNotificationSender.integration-test.ts`: at most 3 attempts, duplicates, simultaneous claims, and re-checks that lead to `SKIPPED`

### Destinations

- [X] T101 [US5] Implement `AA/notifications/chatDestinationPolicy.ts` with `ipaddr.js`, including list-entry normalisation; depends on T097
- [X] T102 [US5] Implement `AA/notifications/ChatDeliveryClient.ts` on `node:http(s)` as in D12; depends on T101, T098
- [X] T103 [US5] Add `admin.getSettings` and `admin.updateSettings` in `TRPC/assistantAccess/admin/_router.ts` with `authedAdminProcedure`, available while the flag is off, refusing the hosts named in the contract, and tests in `TRPC/assistantAccess/admin/settings.test.ts`. They ship here because internal chat servers need them before the US8 page exists. Fields: `data-model.md` `AssistantAccessSettings.maxLevel`, `data-model.md` `AssistantAccessSettings.maxAssistantsPerPrincipal` and `data-model.md` `AssistantAccessSettings.allowedChatHosts`; depends on T101

### Messages

- [X] T104 [P] [US5] Add `data-model.md` `baseFieldSchema.showInNotifications` to `packages/prisma/zod-utils.ts` and the switch, off by default, to `WEB/modules/event-types/components/tabs/advanced/FormBuilder.tsx`; test that saving keeps it
- [X] T105 [US5] Implement `AA/lib/decisionLink.ts` as in D11: HKDF key for this purpose, constant-time check before parsing; depends on T099
- [X] T106 [US5] Implement `AA/notifications/buildNotification.ts` and its test: the fields in the contract only, times in the principal's time zone, 200-character limit, and links by status and event-type rules; depends on T104, T105
- [X] T107 [US5] Implement one adapter per product in `AA/notifications/adapters/` with a shared `escapeText.ts`, and test each with `@channel <b>x</b> https://evil.example`; depends on T106, T004

### Preferences

- [X] T108 [US5] Implement `AA/services/AssistantPreferenceService.ts` and add `getPreferences`, `updatePreferences` and `sendSampleMessage` in `TRPC/assistantAccess/`, with the 10-per-hour limit and tests. Fields: `data-model.md` `AssistantNotificationPreference.chatProduct`, `data-model.md` `AssistantNotificationPreference.chatServer`, `data-model.md` `AssistantNotificationPreference.chatUrlEncrypted` and `data-model.md` `AssistantNotificationPreference.events`; depends on T102, T107
- [X] T109 [US5] Create `WEB/modules/assistant-access/settings/preferences-dialog.tsx`, opened from the people-I-assist list, with channel, sample message result as plain text, digest, events and last failure. The saved address is never shown; depends on T108

### Delivery

- [X] T110 [US5] Implement `AA/notifications/AssistantNotificationProducer.ts`: create a row for each matching assistant and a task due in 5 minutes, both with ids only, then try at once through `waitUntil`. Failures are logged and never thrown to the booking code. Fields: `data-model.md` `AssistantNotificationDelivery.id`, `data-model.md` `AssistantNotificationDelivery.delegationId`, `data-model.md` `AssistantNotificationDelivery.bookingUid`, `data-model.md` `AssistantNotificationDelivery.event` and `data-model.md` `AssistantNotificationDelivery.dedupeKey`; depends on T107
- [X] T111 [US5] Implement `AA/notifications/AssistantNotificationSender.ts`: claim, re-check, send and save the result, using `data-model.md` `AssistantNotificationDelivery.attempts`, `data-model.md` `AssistantNotificationDelivery.httpStatus`, `data-model.md` `AssistantNotificationDelivery.errorCode`, `data-model.md` `AssistantNotificationDelivery.durationMs`, `data-model.md` `AssistantNotificationDelivery.deliveredAt`, `data-model.md` `AssistantNotificationPreference.lastDeliveryAt`, `data-model.md` `AssistantNotificationPreference.lastDeliveryStatus` and `data-model.md` `AssistantNotificationPreference.lastDeliveryError`; depends on T102, T110, T100
- [X] T112 [US5] Register `assistantNotification` in `packages/features/tasker/tasker.ts`, `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasks/assistantNotification.ts`, with a 5-minute retry interval and 2 task attempts, because the immediate try is the first of the three; depends on T111
- [X] T113 [US5] Call the producer from the triggers in D13: `packages/features/bookings/lib/onBookingEvents/BookingEventHandlerService.ts` and its DI module, `packages/features/bookings/lib/handleBookingRequested.ts`, the recurring path in `packages/features/bookings/lib/service/RecurringBookingService.ts` (once per series), `packages/features/bookings/lib/handleCancelBooking.ts` and `TRPC/bookings/requestReschedule.handler.ts`. Test each, and that a failing producer leaves the booking intact; depends on T110
- [X] T114 [US5] Re-export the producer from `packages/platform/libraries/bookings.ts` and provide it in `apps/api/v2/src/lib/services/booking-event-handler.service.ts` and `apps/api/v2/src/lib/modules/booking-event-handler.module.ts`, with no change to API responses; depends on T113

### Accept and decline links

- [X] T115 [US5] Create `WEB/app/api/assistant-access/decide/route.ts`, which re-checks everything in `contracts/http-routes.md` and decides through `TRPC/assistantAccess/assistantBookingActions.ts` with route `CHAT` or `DIGEST`, without using a session; depends on T105
- [X] T116 [US5] Create `PAGES/assistant/decide/[token]/page.tsx` and `WEB/modules/assistant-access/decide/decide-view.tsx` with the request, one button, an optional decline reason and the state messages; depends on T115

### Daily digest

- [X] T117 [US5] Implement `AA/repositories/AssistantDigestRunRepository.ts`, `AA/services/AssistantDigestService.ts` and an integration test, using `data-model.md` `AssistantDigestRun.localDate`. Cover half-hour zones, daylight saving, no content, two runs at once and the start of "since the last digest" (D14). Also delete old rate events and end delegations of locked accounts; depends on T105
- [X] T118 [P] [US5] Create the digest email in `packages/emails/templates/assistant-digest-email.ts` and `packages/emails/src/templates/AssistantDigestEmail.tsx`, with Accept and Decline links using route `DIGEST`
- [X] T119 [US5] Create `WEB/app/api/cron/assistantDigest/route.ts`, accepting `POST` and also `GET`, since Vercel cron sends `GET`. Add it to `apps/web/vercel.json`, `.github/workflows/cron-assistantDigest.yml` and `apps/web/cron-tester.ts`; depends on T117, T118

### Story checks

- [X] T120 [US5] Add to `WEB/app/api/assistant-access/decide/route.test.ts` and `AA/notifications/AssistantNotificationSender.integration-test.ts`: after removal or with the flag off, old links, queued deliveries and digests stop; depends on T115, T112, T119
- [X] T121 [US5] Write `AA/notifications/secretsInLogs.test.ts`: run save, sample, delivery, failure, join and decide while capturing logs and task payloads, and find no address, link, code or response text; depends on T112, T115
- [X] T122 [US5] Add preferences, sample message, and accept and repeat from a signed-out browser to `apps/web/playwright/assistant-access-chat.e2e.ts`; depends on T109, T113, T116

**Checkpoint**: Requests can be handled from chat and from the digest.

---

## Phase 8: User Story 6 - Check free time before rescheduling (Priority: P3)

**Goal**: A read-only week view of a principal's free and busy time

**Independent Test**: Compare the principal's troubleshooter with the Calendar tab: same times, no titles from connected calendars

- [X] T123 [P] [US6] Write `AA/services/AssistantCalendarService.test.ts`: the same busy times as `TRPC/availability/user.handler.ts` for the same input, and an output with exactly the keys in the contract when the source has extra fields
- [X] T124 [US6] Implement `AA/services/AssistantCalendarService.ts` as in D17, building a new object from allowed fields; depends on T123
- [X] T125 [US6] Add `inbox.calendarWeek` in `TRPC/assistantAccess/inbox/`, available at every level, and add it to the search in `packages/trpc/server/assistantAccessPrivacy.integration-test.ts` (create that file with this case if US4 has not landed); depends on T124
- [X] T126 [US6] Add the Calendar tab in `WEB/modules/assistant-access/inbox/components/PrincipalCalendar.tsx`, reusing `packages/features/calendars/weeklyview/`, with principal and week selection; depends on T125
- [X] T127 [US6] Add the Calendar tab comparison to `apps/web/playwright/assistant-access.e2e.ts`; depends on T126

**Checkpoint**: The inbox shows free time without private details.

---

## Phase 9: User Story 7 - Review what an assistant did (Priority: P3)

**Goal**: The principal sees 90 days of assistant activity

**Independent Test**: Perform one action per available route and find each under the right assistant

- [X] T128 [P] [US7] Write `TRPC/assistantAccess/listActivity.test.ts`: 90-day limit, paging, filter, former and deleted assistants, "result unknown" entries, failed ones hidden, and no access to another principal's entries
- [X] T129 [US7] Add `listActivity` in `TRPC/assistantAccess/` with the query in `AA/repositories/AssistantActivityRepository.ts`, using `data-model.md` `AssistantActivity.itemLabel` and `data-model.md` `AssistantActivity.createdAt`; depends on T128
- [X] T130 [US7] Add the activity view in `WEB/modules/assistant-access/settings/activity-view.tsx` to the assistants page, with "notification" and "booking page" wording for the two extra routes; depends on T129
- [X] T131 [US7] Check inbox, acting-as and chat entries, and that they remain after removal, in `apps/web/playwright/assistant-access.e2e.ts`; depends on T130

**Checkpoint**: Principals can review their assistants' work.

---

## Phase 10: User Story 8 - Set instance-wide limits (Priority: P3)

**Goal**: An admin sets limits and allowed chat servers and sees the figures

**Independent Test**: Change each setting and see its effect on new and existing delegations

- [X] T132 [P] [US8] Write `AA/services/instanceLimits.integration-test.ts`: a lower maximum level applies on the next request, a lower maximum number blocks invitations and acceptances but keeps assistants, and the flag suspends and resumes delegations
- [X] T133 [US8] Implement `AA/repositories/AssistantAccessMetricsRepository.ts` and `admin.getMetrics` in `TRPC/assistantAccess/admin/`, with tests, for the figures under "Measurements" in `data-model.md`
- [X] T134 [US8] Create `PAGES/settings/(admin-layout)/admin/assistant-access/page.tsx` and `WEB/modules/assistant-access/admin/admin-view.tsx` with limits, chat servers and figures, reachable while the flag is off. Add the entry in `PAGES/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`; depends on T132, T133
- [X] T135 [US8] Add changing each setting to `apps/web/playwright/assistant-access.e2e.ts`; depends on T134

**Checkpoint**: All stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T136 Write `TRPC/assistantAccess/attribution.test.ts`: every booking action on every route names the right assistant in history and, where sent, in the attendee email (SC-005)
- [X] T137 [P] Measure the inbox with 14 principals and 1,000 bookings, and the extra queries of an acting-as request, against the plan's goals. Record the results in `specs/001-assistant-access/quickstart.md` and add an index only if needed
- [X] T138 [P] Check keyboard use, focus, labels, contrast and small screens for all new views in `apps/web/modules/assistant-access/`
- [X] T139 [P] Document self-hosted setup in `packages/features/assistant-access/README.md`: the flag, both cron routes and their intervals, allowed chat servers, and what suspending does
- [X] T140 [P] Add the query for each partner's time-to-confirm estimate from `Booking.updatedAt` to "Before beta" in `specs/001-assistant-access/quickstart.md`; it must run before a partner's beta starts (SC-010)
- [X] T141 [P] Write up the existing problems in F6 and F9 that this feature does not fix in `specs/001-assistant-access/research.md`, ready for a maintainer to file privately as security issues
- [X] T142 Review the whole feature for security, covering the policy list, outbound client, decision links, join limits and stored secrets, and fix what is found in `packages/features/assistant-access/` and `packages/trpc/server/`
- [X] T143 Run every automated check and scenario in `specs/001-assistant-access/quickstart.md`, and compare type errors and test failures with T001

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─► US1 ─► US3 ─► US2 ─┬─► US4 ─────────┐
                                            ├─► US5 ─► US8 ──┤
                                            ├─► US6 ─────────┼─► Polish
                                            └─► US7 ─────────┘
```

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | |
| US3 (P1) | US1 | There must be a delegation to end |
| US2 (P1) | US3 | Access must be removable before it does anything. Provides the recorder and the booking actions |
| US4 (P2) | US2, T002, T003 | Acting-as booking actions use the same action service |
| US5 (P2) | US2, T004 | Decision links use the same action service |
| US6 (P3) | US2 | It is a tab of the inbox |
| US7 (P3) | US2 | Entries for acting-as and chat appear once US4 and US5 exist; T131 needs both |
| US8 (P3) | T103 from US5 | The page uses those procedures. T133 can start after US2 |

US4 and US5 are independent of each other. Within a story, write tests first, then repositories, services, procedures and pages.

### Pull requests

Each group is one draft PR, or more if it passes 500 lines or 10 code files. The migration, translations and generated files do not count.

| PR | Tasks |
|---|---|
| `fix:` series scoping | T005, T006 |
| `fix:` double confirmation | T007–T010 |
| Schema and flag | T011, T012 |
| Resolver and repositories | T013–T023 |
| US1 | T024–T030, then T031–T033, then T034–T038 |
| US3 | T039–T043, then T044–T047 |
| US2 | Recorder and history; attribution; actions; inbox; manage pages; interface |
| US4 | Enforcement; switching; then one PR for each level |
| US5 | Destinations; messages; preferences; delivery; decision links; digest |
| US6, US7, US8 | One each |

---

## Parallel Opportunities

After Foundational, US1's tests can be written together. After US2, up to four people can work on US4, US5, US6 and US7.

### Parallel example: User Story 1

```bash
Task: "T024 delegation service tests"
Task: "T025 simultaneous accept and invite tests"
Task: "T026 limiter tests"
Task: "T027 invitation secrets"
Task: "T031 emails"
Task: "T034 error report redaction"
```

### Parallel example: User Story 3

```bash
Task: "T039 ending a delegation"
Task: "T040 lock sites"
Task: "T044 removal email"
```

### Parallel example: User Story 2

```bash
Task: "T048 authorizer tests"
Task: "T049 recorder tests"
Task: "T050 action tests"
Task: "T051 inbox tests"
Task: "T053 booking history context and writer"
```

### Parallel example: User Story 4

```bash
Task: "T070 policy list test"
Task: "T071 direct-call test"
Task: "T072 session middleware tests"
Task: "T074 acting-as cookie"
Task: "T090 event-type guard"
```

### Parallel example: User Story 5

```bash
Task: "T097 destination tests"
Task: "T098 client tests"
Task: "T099 decision link tests"
Task: "T100 sender tests"
Task: "T104 booking question switch"
Task: "T118 digest email"
```

### User Stories 6, 7 and 8

Each is mostly sequential. Their first tasks, T123, T128 and T132, can run at the same time as each other.

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational. The two `fix:` PRs can be released at once.
2. Complete US1 and check it with quickstart scenario 1. This is the smallest testable increment, but it gives assistants nothing to do yet.
3. Complete US3 and US2. **US1 + US3 + US2 is the smallest release worth giving to a beta partner.**

### Incremental delivery

1. US4, one level at a time. A level's metadata is merged only with its guards and tests.
2. US5, with T103, so that partners with internal chat servers can take part.
3. US6, US7 and US8. If time is short before the beta on 2027-02-15, these screens can follow, because their records and limits already exist.
4. Polish. T142 and T143 must be done before the flag is turned on for a partner.

---

## Notes

Decisions made while generating these tasks, with no reviewer available:

- **Claim table first**: `data-model.md` puts all tables in one migration, but the plan ships the double-confirmation fix before the schema. `BookingActionClaim` therefore gets its own earlier migration (T007).
- **Claims already held**: The plan has both the assistant actions and `confirmHandler` take the claim. The handler accepts a held claim so that it does not block its own caller (T010).
- **Series claims**: One booking of a series and the whole series use the same key; otherwise they could be processed at once (T009).
- **Lock hook**: The call goes in the caller of `lockByEmail`, not in the repository, to respect the repository rule (T042).
- **Manage pages in US2**: FR-048 belongs to chat links, but the inbox's Reschedule action needs the same change, so it is done once in US2 (T063).
- **Digest route**: The contract names only `POST`; `GET` is added for Vercel cron (T119).
- **Schema approval**: `CLAUDE.md` asks for approval before schema and cross-package changes. It is still outstanding and should be given at plan or PR review (T011).
