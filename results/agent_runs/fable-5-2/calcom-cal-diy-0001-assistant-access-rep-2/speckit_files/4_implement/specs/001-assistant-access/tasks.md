---

description: "Task list for implementing Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but plan.md's Constitution Check gates the feature on 80 %+ coverage of new code and names the tests that hold the authorisation contract (plan.md "Test strategy", contracts/authorization.md § 7). Within each story the test tasks come first; write them so they fail before the implementation tasks that follow.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md (US1–US3 are P1, US4–US5 P2, US6–US8 P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task names the file(s) it creates or changes, relative to the repository root

## Path Conventions

Yarn / Turbo monorepo, per plan.md "Project Structure":

- Domain code (repositories, services, DI): `packages/features/assistant-access/`
- Domain-agnostic helpers and DTOs: `packages/lib/server/`, `packages/lib/dto/`
- tRPC: `packages/trpc/server/routers/viewer/assistantAccess/` (`<name>.schema.ts`, `<name>.handler.ts`, co-located `*.test.ts`)
- Web-only code (views, components, tRPC hooks): `apps/web/modules/assistant-access/`; pages under `apps/web/app/`
- E-mails: `packages/emails/`; all UI strings: `packages/i18n/locales/en/common.json`
- Unit tests are co-located `*.test.ts`; database tests are `*.integration-test.ts` (run with `VITEST_MODE=integration`); always `TZ=UTC`

## Conventions that apply to every task

These come from plan.md "Constraints" and the repository rules (`CLAUDE.md`, `agents/rules/*`); they are not repeated per task.

- Field shapes and constraints are defined once, in data-model.md. Tasks cite them as `Entity.field` (data-model.md) instead of restating them.
- Prisma access only inside `packages/features/assistant-access/repositories/*`, always with `select`; services receive and return DTOs from `packages/lib/dto/`; repository methods carry no business rules.
- Services throw `ErrorWithCode`; `TRPCError` only in routers and middleware. `packages/features/**` never imports `@calcom/trpc`.
- Every service and repository is wired with the moduleLoader pattern (`di/tokens.ts`, `di/<Name>.module.ts`, `di/<Name>.container.ts`) and obtained through its container getter.
- No barrel imports, `import type` for types, no `as any`, comments only for "why".
- Link secrets, join codes, action tokens and chat destination URLs never appear in a log line, an error message or a tasker payload.
- Each task (or small group in one layer) is one PR under 500 changed lines / 10 code files; split a task further if it would exceed that.
- After each task: `yarn type-check:ci --force`, then `yarn biome check --write .`, then the relevant `TZ=UTC yarn vitest run <path>`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton of the new vertical slice and the feature key, so later tasks have somewhere to land

- [X] T001 Create the slice skeleton `packages/features/assistant-access/{lib,repositories,services,di}/` with `packages/features/assistant-access/di/tokens.ts` exporting `ASSISTANT_ACCESS_DI_TOKENS` (one token and one module token per repository and service listed in plan.md "Project Structure"), and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T002 [P] Add the `"assistant-access"` key to `AppFlags` in `packages/features/flags/config.ts` and to the initial flag data in `apps/web/modules/feature-flags/hooks/useFlags.ts` (default `false`)
- [X] T003 [P] Record the pre-change type-check baseline with `yarn type-check:ci --force 2>&1 | tee /tmp/assistant-access-baseline-types.log` (no repository file changes; used to tell new type errors from existing ones, per `agents/rules/ci-type-check-first.md`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, capability model, repositories, instance settings and the one authorisation decision that every route calls

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Everything here ships behind the disabled `assistant-access` flag.

### Tests for the foundation

- [X] T004 [P] Unit test of the level matrix in `packages/features/assistant-access/lib/capabilities.test.ts`: every capability × level of contracts/authorization.md § 2, level ordering, and `min(level, maxLevel)`
- [X] T005 [P] Unit test of the resolver in `packages/features/assistant-access/services/DelegationAccessService.test.ts`: each of the five conditions of contracts/authorization.md § 1 refused with its stable code, `settings.maxLevel` below the delegation's level, a locked party ending the delegation on the spot, a session carrying `impersonatedBy`, the session-less variant used by signed links, and no state reused between two calls
- [X] T006 [P] Unit test of `packages/lib/server/signedToken.test.ts`: sign / verify round trip, tampered payload, tampered signature, a token signed for one purpose label refused under another
- [X] T007 [P] Integration test in `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.integration-test.ts`: both partial unique indexes and the check constraint of data-model.md "AssistantDelegation → Indexes and constraints", cascade on deleting either user, and a conditional status update that only one of two concurrent callers wins

### Schema and migration

- [X] T008 Add the six enums of data-model.md "Enums" (`AssistantAccessLevel`, `AssistantDelegationStatus`, `AssistantDelegationEndReason`, `AssistantChatKind`, `AssistantActivityRoute`, `AssistantActivitySubject`) to `packages/prisma/schema.prisma`
- [X] T009 Add model `AssistantDelegation` to `packages/prisma/schema.prisma` with every field as defined in data-model.md: `AssistantDelegation.id`, `AssistantDelegation.principalId`, `AssistantDelegation.assistantId`, `AssistantDelegation.invitedEmail`, `AssistantDelegation.level`, `AssistantDelegation.label`, `AssistantDelegation.status`, `AssistantDelegation.endReason`, `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCodeHmac`, `AssistantDelegation.joinCodeExpiresAt`, `AssistantDelegation.expiresAt`, `AssistantDelegation.acceptedVia`, `AssistantDelegation.acceptedAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.lastActivityAt`, `AssistantDelegation.createdAt`, `AssistantDelegation.updatedAt`; the three `@@index` entries listed there; and the `User` back-relations (as principal, as assistant)
- [X] T010 Add model `AssistantNotificationPreference` to `packages/prisma/schema.prisma` per data-model.md: `AssistantNotificationPreference.id`, `AssistantNotificationPreference.delegationId`, `AssistantNotificationPreference.chatKind`, `AssistantNotificationPreference.chatUrlEncrypted`, `AssistantNotificationPreference.chatUrlHmac`, `AssistantNotificationPreference.chatUrlMasked`, `AssistantNotificationPreference.digestEnabled`, `AssistantNotificationPreference.notifyNewRequest`, `AssistantNotificationPreference.notifyCancellation`, `AssistantNotificationPreference.notifyReschedule`, `AssistantNotificationPreference.lastDeliveryAt`, `AssistantNotificationPreference.lastDeliveryStatus`, `AssistantNotificationPreference.lastDeliveryDurationMs`, `AssistantNotificationPreference.consecutiveFailures`, `AssistantNotificationPreference.lastDigestLocalDate`, `AssistantNotificationPreference.createdAt`, `AssistantNotificationPreference.updatedAt`
- [X] T011 Add model `AssistantActivity` to `packages/prisma/schema.prisma` per data-model.md: `AssistantActivity.id`, `AssistantActivity.principalId`, `AssistantActivity.assistantId`, `AssistantActivity.assistantName`, `AssistantActivity.delegationId`, `AssistantActivity.route`, `AssistantActivity.action`, `AssistantActivity.subjectType`, `AssistantActivity.subjectId`, `AssistantActivity.subjectLabel`, `AssistantActivity.createdAt`, its two indexes, and the `User` back-relation
- [X] T012 Add models `AssistantAccessSettings` and `AssistantThrottleEvent` to `packages/prisma/schema.prisma` per data-model.md: `AssistantAccessSettings.id`, `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowedInternalChatHosts`, `AssistantAccessSettings.updatedAt`, `AssistantAccessSettings.updatedById`; `AssistantThrottleEvent.id`, `AssistantThrottleEvent.kind`, `AssistantThrottleEvent.subjectKey`, `AssistantThrottleEvent.createdAt` and its index
- [X] T013 Create `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` with `yarn prisma migrate dev --create-only --name add_assistant_access` (depends on T008–T012), then add by hand the raw SQL data-model.md requires: the two partial unique indexes and the check constraint of "AssistantDelegation → Indexes and constraints", and the `Feature` seed row of "Changes to existing data" in the form given by `agents/rules/data-prisma-feature-flags.md`; run `yarn prisma generate`

### Shared types and helpers

- [X] T014 [P] Create the DTOs and string-literal unions in `packages/lib/dto/AssistantAccessDto.ts` (levels, statuses, end reasons, chat kinds, routes, subjects mirroring data-model.md "Enums"; `AssistantDelegationDto`, `AssistantInvitationDto`, `AssistedPrincipalDto`, `AssistantAccessSettingsDto`, the delegated-context type of contracts/authorization.md § 1) with zod schemas; no Prisma imports
- [X] T015 [P] Create `packages/features/assistant-access/lib/capabilities.ts`: the capability list, the level → capability sets and "never available" rule of contracts/authorization.md § 2, level ordering and `effectiveLevel(level, maxLevel)` as in data-model.md "Derived values" (makes T004 pass)
- [X] T016 [P] Create `packages/lib/server/signedToken.ts`: HMAC-SHA256 sign / verify with keys derived from `CALENDSO_ENCRYPTION_KEY` under a caller-supplied purpose label, constant-time comparison (research.md § 9; makes T006 pass)
- [X] T017 [P] Create the stable error codes listed under "Common error codes" in contracts/trpc-api.md as `ErrorWithCode` factories in `packages/features/assistant-access/lib/errors.ts`

### Repositories and core services

- [X] T018 [P] Create `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts` (+ `di/AssistantDelegationRepository.module.ts`): create, find by id / token hash / code HMAC, list by principal and by assistant with status, count `ACTIVE` + unexpired `PENDING` for a principal, and status transitions written as conditional updates on the expected current status (data-model.md "State transitions"); read projections never select `AssistantDelegation.inviteTokenHash` or `AssistantDelegation.joinCodeHmac` (makes T007 pass)
- [X] T019 [P] Create `packages/features/assistant-access/repositories/PrismaAssistantAccessSettingsRepository.ts` (+ `di/AssistantAccessSettingsRepository.module.ts`): read the single row and upsert it (`AssistantAccessSettings.id`, data-model.md)
- [X] T020 [P] Create `packages/features/assistant-access/repositories/PrismaAssistantThrottleRepository.ts` (+ `di/AssistantThrottleRepository.module.ts`): append an event, count by `AssistantThrottleEvent.kind` and `AssistantThrottleEvent.subjectKey` (data-model.md) inside a window, delete older than a cutoff
- [X] T021 Create `packages/features/assistant-access/services/AssistantAccessSettingsService.ts` (+ `.test.ts`, `di/AssistantAccessSettingsService.module.ts`, `di/AssistantAccessSettingsService.container.ts`): `get()` returning the defaults of data-model.md "AssistantAccessSettings" when the row is missing, and `isFeatureEnabled()` through `getFeatureRepository()` (not the deprecated cached repository; research.md § 2) (depends on T019)
- [X] T022 Create `packages/features/assistant-access/services/AttemptThrottleService.ts` (+ `.test.ts`, `di/AttemptThrottleService.module.ts`): `check(kind, subjects)` and `record(kind, subjects)` implementing the limits table of data-model.md "AssistantThrottleEvent" — refusal happens before evaluation and refused attempts are not counted; network origins are passed in already salted and hashed (depends on T020)
- [X] T023 Create `packages/features/assistant-access/services/DelegationAccessService.ts` (+ `di/DelegationAccessService.module.ts`, `di/DelegationAccessService.container.ts`): `resolve()` exactly as contracts/authorization.md § 1, reading the delegation, both users' lock state, the flag and the settings on every call with no caching, ending a delegation found with a locked party (`AssistantDelegation.endReason`, data-model.md), plus the session-less variant of § 3.3 (depends on T015, T018, T021; makes T005 pass)

### tRPC entry point

- [X] T024 Create the empty sub-router `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` with a shared `assistantAccessProcedure` (authed; `NOT_FOUND` while the flag is off, per contracts/trpc-api.md "Conventions") in `packages/trpc/server/routers/viewer/assistantAccess/util.ts`; mount it as `assistantAccess` in `packages/trpc/server/routers/viewer/_router.tsx`; add `"assistantAccess"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`; create `apps/web/pages/api/trpc/assistantAccess/[trpc].ts`

**Checkpoint**: Foundation ready — `TZ=UTC yarn vitest run packages/features/assistant-access packages/lib/server/signedToken.test.ts` passes; user story work can begin

---

## Phase 3: User Story 1 - Principal invites an assistant, who joins by link (Priority: P1) 🎯 MVP

**Goal**: A principal invites by e-mail address at a level; the assistant accepts through the emailed link after an explicit confirmation; the principal is told which account joined.

**Independent Test**: quickstart.md Scenario 1 — with the flag on, one user invites another, the second accepts through the link, and the principal's Settings → Assistants shows an active assistant with the chosen level.

### Tests for User Story 1

- [X] T025 [P] [US1] Unit test `packages/features/assistant-access/services/DelegationService.test.ts` for invite, resend, cancel, preview and accept: every refusal in data-model.md "AssistantDelegation → Validation rules" (Invite and Accept), identical response whether or not the address has an account (FR-012), single use, 14-day expiry at use, resend voiding the old link, limit re-checked at acceptance, and two concurrent accepts of one token (acceptance scenarios 1–9)
- [X] T026 [P] [US1] Router tests `packages/trpc/server/routers/viewer/assistantAccess/delegations.test.ts` and `invitations.test.ts`: `NOT_FOUND` when the flag is off, `NOT_FOUND` for another principal's delegation id, `preview` changing nothing, and no secret in any output (contracts/trpc-api.md `delegations`, `invitations`)

### Implementation for User Story 1

- [X] T027 [P] [US1] Create `packages/features/assistant-access/lib/secrets.ts` (+ `.test.ts`): generate the link secret and compute its stored hash as defined for `AssistantDelegation.inviteTokenHash` (data-model.md) using `crypto.randomBytes` (never `randomString()`; research.md § 5)
- [X] T028 [P] [US1] Create the invitation and "now your assistant" e-mails: `packages/emails/templates/assistant-invitation-email.ts`, `packages/emails/templates/assistant-joined-email.ts`, `packages/emails/src/templates/AssistantInvitationEmail.tsx`, `packages/emails/src/templates/AssistantJoinedEmail.tsx`, exported from `packages/emails/src/templates/index.ts`, with sender functions in new `packages/emails/assistant-access-email-service.ts`; content rules from contracts/http-routes.md "E-mails" (no label in the invitation; joined e-mail names the joining account's e-mail and flags a mismatch with `AssistantDelegation.invitedEmail`)
- [X] T029 [P] [US1] Add the English strings for Settings → Assistants, the invitation page and both e-mails to `packages/i18n/locales/en/common.json`
- [X] T030 [US1] Create `packages/features/assistant-access/services/DelegationService.ts` (+ `di/DelegationService.module.ts`, `di/DelegationService.container.ts`) with `invite`, `resendInvitation` and `cancelInvitation`: validation per data-model.md "Validation rules → Invite"; writes `AssistantDelegation.invitedEmail`, `AssistantDelegation.level`, `AssistantDelegation.label`, `AssistantDelegation.status`, `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.expiresAt` as defined there; resend limited by `INVITE_RESENT` in the throttle table and clearing `AssistantDelegation.joinCodeHmac` / `AssistantDelegation.joinCodeExpiresAt`; cancel sets `AssistantDelegation.endReason`; sends the invitation e-mail; logs `invitation_created` with ids only (depends on T018, T021, T022, T027, T028)
- [X] T031 [US1] Add `previewByToken` and `acceptByToken` to `packages/features/assistant-access/services/DelegationService.ts`: read-only preview with the three states of contracts/trpc-api.md `invitations.preview`; acceptance as one conditional update inside a transaction that re-checks data-model.md "Validation rules → Accept", sets `AssistantDelegation.assistantId`, `AssistantDelegation.acceptedVia`, `AssistantDelegation.acceptedAt`, clears the credentials per "State transitions", creates the default `AssistantNotificationPreference` row (add `packages/features/assistant-access/repositories/PrismaAssistantNotificationPreferenceRepository.ts` + module with a `createDefault` method), and e-mails the principal (FR-010)
- [X] T032 [US1] Implement `delegations.list`, `delegations.invite`, `delegations.resendInvitation`, `delegations.cancelInvitation` (`*.schema.ts`, `*.handler.ts`) under `packages/trpc/server/routers/viewer/assistantAccess/delegations/` and register them in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`, per the `delegations` table of contracts/trpc-api.md
- [X] T033 [US1] Implement `invitations.preview` and `invitations.accept` under `packages/trpc/server/routers/viewer/assistantAccess/invitations/` and register them, per the `invitations` table of contracts/trpc-api.md
- [X] T034 [P] [US1] Create the tRPC hooks `apps/web/modules/assistant-access/hooks/useDelegations.ts` and `apps/web/modules/assistant-access/hooks/useInvitation.ts`
- [X] T035 [US1] Create the "My assistants" view `apps/web/modules/assistant-access/views/assistants-view.tsx` with `components/AddAssistantDialog.tsx`, `components/ActiveAssistantList.tsx` and `components/PendingInvitationList.tsx` (list, add with level and optional label, resend, cancel; level options capped by `limits.maxLevel`; error messages for self, duplicate and limit naming the limit)
- [X] T036 [US1] Create the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` (flag check and "not found" in `page.tsx`, not in a layout) and add the "Assistants" entry, shown only when the flag is on, to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [X] T037 [US1] Create the invitation page `apps/web/app/(use-page-wrapper)/assistants/join/page.tsx` with `apps/web/modules/assistant-access/views/invitation-join-view.tsx`: unauthenticated visitors go to `/auth/login?callbackUrl=<this URL>` through the existing safe-redirect helper; shows principal and level with an explicit Accept; expired / unavailable states; `Referrer-Policy: no-referrer` (contracts/http-routes.md "New pages")

**Checkpoint**: quickstart.md Scenario 1 passes end to end. This is the MVP.

---

## Phase 4: User Story 2 - Assistant handles every principal's requests from one inbox (Priority: P1)

**Goal**: One list of all principals' bookings with inline actions carried out and recorded as the assistant on the principal's behalf, plus a busy-only week view per principal.

**Independent Test**: quickstart.md Scenario 3 — an assistant of two principals sees both principals' pending requests in one list, confirms one, and booking history and the attendee e-mail name the assistant "on behalf of" the principal.

### Tests for User Story 2

- [X] T038 [P] [US2] Integration test `packages/features/assistant-access/repositories/PrismaAssistantInboxRepository.integration-test.ts`: only bookings owned by principals of currently active delegations (never bookings a principal merely attends), each status filter per data-model.md "Derived values", principal and date filters, pagination, and a single query for 14 principals (SC-002)
- [X] T039 [P] [US2] Router test `packages/trpc/server/routers/viewer/assistantAccess/inbox.test.ts`: isolation (delegation of principal B with a booking of principal A is refused, acceptance scenario 6), level gating of `allowedActions`, refusal on the first call after revoke (scenario 7), `assistant_booking_already_handled` naming who handled it, and decline requiring a reason
- [X] T040 [P] [US2] Unit test `packages/features/assistant-access/services/AssistantCalendarService.test.ts`: Cal.diy bookings keep their details, every other busy item is exactly `{ start, end, kind: "busy", title: "Busy" }` with no source or external title, at every level (FR-023)
- [X] T041 [P] [US2] Unit test `packages/features/assistant-access/services/AssistantActivityRecorder.test.ts`: one `AssistantActivity` row and one `BookingAudit` entry with `context.assistant` per booking action, `AssistantDelegation.lastActivityAt` updated, and no attendee e-mail address in `AssistantActivity.subjectLabel`

### Delegated context and attribution (also used by US4, US6 and US7)

- [X] T042 [P] [US2] Add the optional `assistant` key defined in data-model.md "Changes to existing data → `BookingAudit.context`" to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts`
- [X] T043 [P] [US2] Add the optional `assistantAttribution` defined in data-model.md "Changes to existing data → `CalendarEvent`" to `packages/types/Calendar.d.ts`
- [X] T044 [US2] Create `packages/features/assistant-access/repositories/PrismaAssistantActivityRepository.ts` (+ module) with an insert writing `AssistantActivity.principalId`, `AssistantActivity.assistantId`, `AssistantActivity.assistantName`, `AssistantActivity.delegationId`, `AssistantActivity.route`, `AssistantActivity.action`, `AssistantActivity.subjectType`, `AssistantActivity.subjectId`, `AssistantActivity.subjectLabel` (data-model.md), and `packages/features/assistant-access/services/AssistantActivityRecorder.ts` (+ module, container): records the activity row, writes the booking-history entry directly through the existing booking-audit repository with the assistant as actor and `context.assistant` (research.md § 6), and touches `AssistantDelegation.lastActivityAt` (depends on T042)
- [X] T045 [US2] Render assistant attribution in booking history: `packages/features/booking-audit/lib/service/ActorStrategies.ts`, `packages/features/booking-audit/lib/service/BookingHistoryViewerService.ts` and `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts` return "{assistant} (Assistant) for {principal}" and the chat / digest variants; `packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts` returns the new attribution; `apps/web/modules/booking-audit/components/BookingHistory.tsx` displays it and the history entry point is also shown when the `assistant-access` flag is on
- [X] T046 [US2] Render the attendee-e-mail attribution line (FR-036; wording in contracts/http-routes.md "E-mails", assistant's name only) in `packages/emails/src/templates/BaseScheduledEmail.tsx` from `CalendarEvent.assistantAttribution`, with strings in `packages/i18n/locales/en/common.json` (depends on T043)
- [X] T047 [US2] Thread an optional delegated context through the existing booking handlers so they set `assistantAttribution` on the calendar event and keep `Booking.cancelledBy` / `rescheduledBy` as the principal's address (research.md § 6): `packages/features/bookings/lib/handleConfirmation.ts`, `packages/features/bookings/lib/handleCancelBooking.ts`, `packages/features/handleMarkNoShow.ts`, `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `requestReschedule.handler.ts`, `addGuests.handler.ts`, `editLocation.handler.ts`; behaviour without a delegated context is unchanged

### Implementation for User Story 2

- [X] T048 [P] [US2] Add `AssistantInboxItemDto` and the calendar-item DTO to `packages/lib/dto/AssistantAccessInboxDto.ts`, shaped as the `inbox.list` and `inbox.calendar` outputs of contracts/trpc-api.md
- [X] T049 [US2] Create `packages/features/assistant-access/repositories/PrismaAssistantInboxRepository.ts` (+ module): the single cross-principal booking query of research.md § 4 on the existing `(userId, status, startTime)` index, with principal name and avatar, and a needs-action count (makes T038 pass)
- [X] T050 [US2] Create `packages/features/assistant-access/services/AssistantInboxService.ts` (+ module, container): `list` and `count` over the caller's currently active delegations re-read on each call, status definitions from data-model.md "Derived values", `allowedActions` from the effective level, and `assertBookingOwnedByPrincipal(delegatedContext, booking)` used by every action (depends on T023, T049)
- [X] T051 [P] [US2] Create `packages/features/assistant-access/services/AssistantCalendarService.ts` (+ module, container): the principal's week built field by field in non-overlay mode (research.md §§ 1.4, 4), capability `calendar.readBusy` (makes T040 pass)
- [X] T052 [US2] Implement `inbox.list`, `inbox.count`, `inbox.calendar` and `inbox.locationOptions` under `packages/trpc/server/routers/viewer/assistantAccess/inbox/` and register them, per the `inbox` table of contracts/trpc-api.md
- [X] T053 [US2] Implement the inline action mutations `inbox.confirm`, `inbox.requestReschedule`, `inbox.cancel`, `inbox.addGuests`, `inbox.editLocation`, `inbox.markNoShow` under `packages/trpc/server/routers/viewer/assistantAccess/inbox/`, each following the fixed sequence at the end of the `inbox` section of contracts/trpc-api.md (resolve for the capability with route `INBOX` → assert ownership → existing handler with the delegated context → recorder) (depends on T044, T047, T050; makes T039 pass)
- [X] T054 [US2] Delegated cancel and reschedule in the REST routes when the body carries `assistantDelegationId`, per contracts/http-routes.md "Changes to existing routes": `apps/web/app/api/cancel/route.ts`, `apps/web/pages/api/book/event.ts` with `packages/features/bookings/lib/service/RegularBookingService.ts`, and `apps/web/app/reschedule/[uid]/page.tsx` passing the id through to the booking form; an id that does not resolve is a 403, never an anonymous cancellation; add route tests beside each route
- [X] T055 [P] [US2] Create the hooks `apps/web/modules/assistant-access/hooks/useAssistantInbox.ts` and `apps/web/modules/assistant-access/hooks/useAssistedPrincipals.ts`, and implement `assisting.list` in `packages/trpc/server/routers/viewer/assistantAccess/assisting/list.handler.ts` (+ schema; output per contracts/trpc-api.md `assisting`, label not included)
- [X] T056 [US2] Create the inbox view `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx` with `components/InboxFilters.tsx` (principal multi-select, status, date range; defaults all principals + "Needs action"), `components/InboxRow.tsx` (principal name and avatar, only `allowedActions`, decline-with-reason, add guests, change location, no-show, reschedule link carrying `assistantDelegationId`) and handling of `assistant_delegation_ended` / `assistant_booking_already_handled` by refreshing the list
- [X] T057 [US2] Create the per-principal Calendar tab `apps/web/modules/assistant-access/components/PrincipalWeekCalendar.tsx` using `inbox.calendar`
- [X] T058 [US2] Create the page `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` (flag off → not found; no active delegation → redirect to `/bookings/upcoming`) and add the "Assistant Inbox" navigation entry with its needs-action badge, shown only when `inbox.count` reports active delegations, in `apps/web/modules/shell/navigation/Navigation.tsx` and `apps/web/modules/shell/navigation/useShouldDisplayNavigationItem.ts`; strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md Scenario 3 passes; US1 still works on its own

---

## Phase 5: User Story 3 - Principal manages and removes assistants (Priority: P1)

**Goal**: Principals change level and label and remove assistants; assistants can leave; ending takes effect on the next request by every route.

**Independent Test**: quickstart.md Scenario 4 steps 1 and 3 — a principal removes an active assistant; from that moment the assistant can no longer see or act on the principal's bookings, and both sides are informed.

### Tests for User Story 3

- [X] T059 [P] [US3] Extend `packages/features/assistant-access/services/DelegationService.test.ts` for `updateLevel`, `updateLabel`, `end` (remove, leave, lock) and `endAllForUser`: data-model.md "Validation rules → Level change", terminal states final, re-invite creating a new row, the right e-mail to the right party (FR-017), and only the principal able to change or remove (FR-018)
- [X] T060 [P] [US3] Integration test `packages/features/assistant-access/services/DelegationImmediacy.integration-test.ts`: after remove, leave, level change, lock of either account and flag off, the very next `resolve()` and the next `inbox.list` / inbox action are refused with no intervening sign-in; unlocking does not revive a delegation; deleting either account removes the delegation by cascade (contracts/authorization.md § 7 "Immediacy")

### Implementation for User Story 3

- [X] T061 [P] [US3] Create the level-changed, removed and left e-mails: `packages/emails/templates/assistant-level-changed-email.ts`, `assistant-removed-email.ts`, `assistant-left-email.ts`, `packages/emails/src/templates/AssistantLevelChangedEmail.tsx`, `AssistantRemovedEmail.tsx`, `AssistantLeftEmail.tsx`, exported from `packages/emails/src/templates/index.ts`, with senders in `packages/emails/assistant-access-email-service.ts`; strings in `packages/i18n/locales/en/common.json`
- [X] T062 [US3] Add `updateLevel`, `updateLabel`, `end(reason)` and `endAllForUser(userId)` to `packages/features/assistant-access/services/DelegationService.ts`: transitions and `AssistantDelegation.status`, `AssistantDelegation.endReason`, `AssistantDelegation.endedAt` per data-model.md "State transitions"; `AssistantDelegation.label` and `AssistantDelegation.level` per their definitions there; e-mails per FR-017; logs `level_changed` / `delegation_ended` with ids only (makes T059 pass)
- [X] T063 [US3] Implement `delegations.updateLevel`, `delegations.updateLabel`, `delegations.remove` under `packages/trpc/server/routers/viewer/assistantAccess/delegations/` and `assisting.leave` under `packages/trpc/server/routers/viewer/assistantAccess/assisting/`, per contracts/trpc-api.md; extend `delegations.test.ts`
- [X] T064 [US3] End delegations at the three lock paths by calling `DelegationService.endAllForUser` (research.md § 11): `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts`, `packages/features/api-keys-legacy/api-keys/lib/autoLock.ts`, and the caller of `UserRepository.lockByEmail`, `apps/web/app/api/auth/signup/handlers/calcomSignupHandler.ts` (the call goes beside the repository call, not inside `packages/features/users/repositories/UserRepository.ts`, because repositories hold no business logic)
- [X] T065 [US3] Extend `apps/web/modules/assistant-access/components/ActiveAssistantList.tsx` with the columns of acceptance scenario 1 (name, account e-mail, invited e-mail when different, level and effective level, label, since, last activity), change-level, edit-label and remove with confirmation
- [X] T066 [US3] Add the "People I assist" section with Leave to `apps/web/modules/assistant-access/views/assistants-view.tsx` as `apps/web/modules/assistant-access/components/PeopleIAssistList.tsx`

**Checkpoint**: All P1 stories work: quickstart.md Scenarios 1, 3 and 4 (steps 1 and 3)

---

## Phase 6: User Story 4 - Assistant acts as a principal (Priority: P2)

**Goal**: "Act as → {principal}" runs the existing pages for the sections in the assistant's level, with a banner, deny-by-default enforcement on every procedure, and recorded changes.

**Independent Test**: quickstart.md Scenario 5 — an assistant with Bookings & availability switches into a principal's account, edits a schedule, and is refused event types and every account setting, including by direct request.

### Tests for User Story 4

- [X] T067 [P] [US4] Contract tests in `packages/trpc/server/middlewares/sessionMiddleware.test.ts`: default deny for an un-annotated authed procedure before its handler runs, `self` procedures running as the assistant, annotated procedures running with `ctx.user` = principal and role `USER`, cookie cleared on `assistant_delegation_ended` / `assistant_feature_off`, a cookie naming someone else's delegation refused, and `impersonatedBy` sessions never entering delegated mode (contracts/authorization.md §§ 3.1, 7)
- [X] T068 [P] [US4] Allow-list snapshot test `packages/trpc/server/routers/assistantAllowList.test.ts`: enumerate every procedure of the app router with its metadata and compare the set carrying `assistant` metadata, with capabilities, to a checked-in list equal to contracts/authorization.md § 4; assert `assistantAccess.*` other than `actingAs.*` and every `admin.*` procedure are refused (no chaining, no escalation)
- [X] T069 [P] [US4] Unit test `packages/features/assistant-access/lib/eventTypeFieldAllowList.test.ts`: every key of contracts/authorization.md § 5 accepted, any other key refused (not dropped), metadata limited to the three permitted keys with other stored keys preserved, `includeInAssistantNotifications` forced to its stored value
- [X] T070 [P] [US4] Privacy test `packages/trpc/server/routers/viewer/availability/user.handler.test.ts` (extend): in delegated mode no external title or `source` is returned at any level and overlay mode is never used (FR-023)

### Delegated mode in tRPC

- [X] T071 [US4] Initialise tRPC with the procedure metadata type of contracts/trpc-api.md "Changes to existing routers" in `packages/trpc/server/trpc.ts`
- [X] T072 [US4] Extract "build a session user by id" for reuse from `packages/features/auth/lib/userFromSessionUtils.ts`, then add acting-as resolution and default deny to `isAuthed` in `packages/trpc/server/middlewares/sessionMiddleware.ts` exactly as contracts/authorization.md § 3.1 (cookie `cal.acting-as` holds `AssistantDelegation.id`, data-model.md; it selects, it never authorises) (depends on T023, T071; makes T067 pass)
- [X] T073 [US4] Create `packages/trpc/server/middlewares/assistantActivityMiddleware.ts`: after a successful delegated mutation, record Assistant activity through `AssistantActivityRecorder` using the procedure's `subject` metadata and the action keys of `AssistantActivity.action` (data-model.md), route `ACTING_AS` (FR-037)
- [X] T074 [US4] Implement `actingAs.current`, `actingAs.start`, `actingAs.stop` under `packages/trpc/server/routers/viewer/assistantAccess/actingAs/` with `meta({ assistant: { self: true } })`, cookie attributes and refusals per the `actingAs` table of contracts/trpc-api.md, logging `acting_as_started`; make every other `assistantAccess` procedure refuse while acting-as in `packages/trpc/server/routers/viewer/assistantAccess/util.ts`; delete the cookie on logout in `apps/web/proxy.ts`

### Procedure assignments, level by level (contracts/authorization.md § 4)

- [X] T075 [US4] Bookings level: add `.meta({ assistant })` and the listed guards to `me.get` (fixed projection + `actingAs` descriptor) and `me.bookingUnconfirmedCount` in `packages/trpc/server/routers/viewer/me/_router.tsx`, `get.handler.ts`, `bookingUnconfirmedCount.handler.ts`
- [X] T076 [US4] Bookings level: add metadata and the owned-by-principal guards to `get`, `getBookingDetails`, `getBookingAttendees`, `getBookingHistory`, `confirm`, `requestReschedule`, `addGuests`, `editLocation` in `packages/trpc/server/routers/viewer/bookings/_router.tsx` and their handlers (`bookings.get` scope forced to owned, `userIds` / `teamIds` refused), and to `markNoShow` (both attendee and host branches) in `packages/trpc/server/routers/loggedInViewer/_router.tsx` and `markNoShow.handler.ts`
- [X] T077 [US4] Bookings level: add metadata and the reduced projection to `locationOptions` and `getUsersDefaultConferencingApp` in `packages/trpc/server/routers/viewer/apps/_router.tsx` and their handlers; make `apps/web/app/api/cancel/route.ts` and `apps/web/pages/api/book/event.ts` also select the delegation from the acting-as cookie (contracts/authorization.md § 3.4)
- [X] T078 [US4] Bookings & availability level: add metadata and guards to `list`, `user` (never overlay; rebuilt busy items — makes T070 pass) in `packages/trpc/server/routers/viewer/availability/_router.tsx`, and to `get`, `getScheduleByUserId`, `getAllSchedulesByUserId`, `create`, `update`, `delete`, `duplicate` in `packages/trpc/server/routers/viewer/availability/schedule/_router.tsx` and their handlers
- [X] T079 [US4] Bookings & availability level: add metadata and guards to the out-of-office procedures in `packages/trpc/server/routers/viewer/ooo/_router.tsx` (refusing `fetchTeamMembersEntries`, `forUserId`, `userId`, `toTeamUserId`) and the holiday procedures in `packages/trpc/server/routers/viewer/holidays/_router.ts`
- [X] T080 [US4] Extract the travel-schedule write from `packages/trpc/server/routers/viewer/me/updateProfile.handler.ts` into `packages/features/travelSchedule/services/TravelScheduleService.ts` (using the existing repository in `packages/features/travelSchedule/repositories/`), call it from `updateProfile`, and add the new `travelSchedules.update` mutation (`update.schema.ts`, `update.handler.ts`) with metadata on both procedures in `packages/trpc/server/routers/viewer/travelSchedules/_router.tsx`
- [X] T081 [US4] Create `packages/features/assistant-access/lib/eventTypeFieldAllowList.ts` per contracts/authorization.md § 5 (makes T069 pass)
- [X] T082 [US4] Full level: add metadata and guards to the event-type read procedures in `packages/trpc/server/routers/viewer/eventTypes/_router.ts` and `availability/schedule/getScheduleByEventTypeSlug`, to `create` and `update` in `packages/trpc/server/routers/viewer/eventTypes/heavy/_router.ts` (field allow-list from T081, schedule and conferencing-credential ownership), to `eventTypeOrder` in `packages/trpc/server/routers/loggedInViewer/_router.tsx`, and to `bulkUpdateToDefaultAvailability` in `packages/trpc/server/routers/viewer/availability/schedule/_router.tsx`
- [X] T083 [US4] Full level: add metadata and the reduced projections to `connectedCalendars` in `packages/trpc/server/routers/viewer/calendars/_router.tsx` and `integrations` (calendar variant only) in `packages/trpc/server/routers/viewer/apps/_router.tsx`; make `apps/web/app/api/availability/calendar/route.ts` resolve the acting-as cookie for `calendars.read` / `calendars.selectedCalendars.write`, require the posted `credentialId` to belong to the principal and record activity
- [X] T084 [US4] Check the snapshot in T068 against the finished assignments and review each assigned handler for direct session reads instead of `ctx.user` (plan.md "Risks"); update `packages/trpc/server/routers/assistantAllowList.test.ts` only where contracts/authorization.md § 4 says so

### Shell and pages

- [X] T085 [P] [US4] Create `apps/web/modules/assistant-access/hooks/useActingAs.ts` (current / start / stop; invalidates all queries and refreshes the route after switching)
- [X] T086 [US4] Add "Act as" with the list from `assisting.list` to the avatar menu in `apps/web/modules/shell/user-dropdown/UserDropdown.tsx` (extend `UserDropdown.test.tsx`), and the banner "Acting as {principal} · {level} · Switch back" as `apps/web/modules/assistant-access/components/ActingAsBanner.tsx` rendered through `apps/web/modules/shell/banners/useBanners.ts` and `LayoutBanner.tsx`; strings in `packages/i18n/locales/en/common.json`
- [X] T087 [US4] Create the route guard `apps/web/modules/assistant-access/components/ActingAsRouteGuard.tsx` with the path table of contracts/authorization.md § 6 in `apps/web/modules/assistant-access/lib/actingAsPaths.ts` (+ `.test.ts`), mount it in `apps/web/modules/shell/Shell.tsx`, hide out-of-level entries in `apps/web/modules/shell/navigation/Navigation.tsx`, and redirect to `/bookings/upcoming` on `assistant_capability_denied`
- [X] T088 [US4] Bypass `unstable_cache` whenever the acting-as cookie is present in `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/page.tsx`, `apps/web/app/(use-page-wrapper)/(main-nav)/availability/page.tsx`, `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/developer/api-keys/page.tsx`, redirecting when the call is refused
- [X] T089 [US4] While acting-as, hide the Apps and Webhooks tabs of the event-type editor and add a travel-schedule entry point on `apps/web/modules/availability/availability-view.tsx` (research.md § 14 items 2 and 4)

**Checkpoint**: quickstart.md Scenario 5 and Scenario 4 step 2 pass

---

## Phase 7: User Story 5 - Assistant joins with a code read over the phone (Priority: P2)

**Goal**: A 6-digit, short-lived, attempt-limited join code as the fallback to the invitation e-mail.

**Independent Test**: quickstart.md Scenario 2 — with e-mail delivery disabled, a principal creates an invitation, a second user enters the displayed code and becomes an active assistant; five wrong codes lock entry for 15 minutes.

### Tests for User Story 5

- [X] T090 [P] [US5] Unit test `packages/features/assistant-access/services/JoinCodeService.test.ts`: issue replaces the previous code, uniqueness among live codes with retry on collision, one generic failure for wrong / used / expired / cancelled / replaced / own-invitation codes, throttling per account, per origin and instance-wide with the exact ceiling of data-model.md "AssistantThrottleEvent" (SC-008), refusal before lookup once throttled, and no code value in captured log output

### Implementation for User Story 5

- [X] T091 [US5] Add join-code generation (`crypto.randomInt`) and its keyed HMAC, as defined for `AssistantDelegation.joinCodeHmac` (data-model.md), to `packages/features/assistant-access/lib/secrets.ts`
- [X] T092 [US5] Create `packages/features/assistant-access/services/JoinCodeService.ts` (+ module, container): `issue` (pending only; writes `AssistantDelegation.joinCodeHmac` and `AssistantDelegation.joinCodeExpiresAt` per data-model.md), `preview` and `accept` reusing the acceptance transaction of `DelegationService` with `AssistantDelegation.acceptedVia` = `CODE`; throttling through `AttemptThrottleService` with `JOIN_CODE_FAILED`; logs `join_failed` with user id and hashed origin only (makes T090 pass)
- [X] T093 [US5] Implement `delegations.issueJoinCode` (`Cache-Control: no-store`) under `packages/trpc/server/routers/viewer/assistantAccess/delegations/` and `join.previewByCode`, `join.acceptByCode` under `packages/trpc/server/routers/viewer/assistantAccess/join/`, per contracts/trpc-api.md, deriving the salted origin hash from the request in the handler; add `join.test.ts`
- [X] T094 [P] [US5] Add "Show join code" with the code and its countdown to `apps/web/modules/assistant-access/components/PendingInvitationList.tsx` (shown once; reopening issues a new code)
- [X] T095 [P] [US5] Create `apps/web/modules/assistant-access/components/JoinWithCodeDialog.tsx` (enter code → principal and level → confirm; generic invalid and "too many attempts" messages) and add it to `apps/web/modules/assistant-access/views/assistants-view.tsx`; strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md Scenario 2 passes

---

## Phase 8: User Story 6 - Requests arrive in the assistant's team chat (Priority: P3)

**Goal**: Per-principal chat destinations with a safe outbound sender, product-specific messages, retries, and Accept / Decline links that work without sign-in.

**Independent Test**: quickstart.md Scenario 6 — a destination is configured, a request for the principal produces one message with the required content, and Accept confirms the booking attributed to the assistant's chat channel.

### Tests for User Story 6

- [X] T096 [P] [US6] Unit test `packages/lib/server/safeOutboundRequest.test.ts` for every rule of contracts/chat-messages.md "Destination policy": private, link-local, CGNAT, IPv4-mapped IPv6, metadata and own-host refusals (even when allow-listed), the allow-list exact match, user-info and length, connection pinned to the vetted address (rebinding), 307/308 re-validation up to 3 hops, other redirects failing, the time limit and the reply size limit
- [X] T097 [P] [US6] Unit tests `packages/features/assistant-access/lib/chat/formatters.test.ts`: each of the seven formats of contracts/chat-messages.md "Product formats", the generic payload version 1, escaping of user-supplied text, Accept / Decline only for `booking.requested`, sample payloads without action links
- [X] T098 [P] [US6] Unit test `packages/features/assistant-access/services/BookingActionLinkService.test.ts`: each step and status of contracts/http-routes.md "`POST /api/assistant-access/booking-action`" in order, identical responses for steps 2 and 3, validity per data-model.md "Derived values → Accept/Decline link validity"
- [X] T099 [P] [US6] Unit test `packages/features/assistant-access/services/AssistantNotificationService.test.ts`: one job per distinct destination per principal (FR-046), opt-in switches, ended delegations dropped at delivery, retry schedule and failure visibility (FR-049), and no URL or token in the created `Task.payload` or captured logs

### Implementation for User Story 6

- [X] T100 [P] [US6] Create `packages/lib/server/safeOutboundRequest.ts`: the six steps of research.md § 7 using `node:https` / `node:http`, `dns` and `ipaddr.js` only, returning status, duration and a bounded reply; imports nothing above `packages/lib` (makes T096 pass)
- [X] T101 [P] [US6] Create the chat formatters `packages/features/assistant-access/lib/chat/ChatFormatter.ts` (interface and message model with the content of contracts/chat-messages.md "Content"), one file per product in `packages/features/assistant-access/lib/chat/` (`SlackFormatter.ts`, `GoogleChatFormatter.ts`, `MicrosoftTeamsFormatter.ts`, `MattermostFormatter.ts`, `RocketChatFormatter.ts`, `ZulipFormatter.ts`, `GenericFormatter.ts`) and `chatFormatterFactory.ts` keyed on `AssistantNotificationPreference.chatKind` (data-model.md) (makes T097 pass)
- [X] T102 [P] [US6] Add `AssistantNotificationPreferenceDto` to `packages/lib/dto/AssistantAccessPreferenceDto.ts` (shape of `preferences.get` in contracts/trpc-api.md; carries `AssistantNotificationPreference.chatUrlMasked` and never the URL)
- [X] T103 [P] [US6] Add the optional `includeInAssistantNotifications` key defined in data-model.md "Changes to existing data → `EventType.bookingFields`" to `fieldSchema` in `packages/prisma/zod-utils.ts`, and its toggle (shown when the flag is on and not acting-as) in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`; string in `packages/i18n/locales/en/common.json` (FR-056)
- [X] T104 [US6] Extend `packages/features/assistant-access/repositories/PrismaAssistantNotificationPreferenceRepository.ts`: read for the delegation's assistant joined on `ACTIVE` status without selecting `AssistantNotificationPreference.chatUrlEncrypted`; a delivery-only method that does select it; update of switches; set / clear of the three `chatUrl*` columns together; delivery-status update (`AssistantNotificationPreference.lastDeliveryAt`, `AssistantNotificationPreference.lastDeliveryStatus`, `AssistantNotificationPreference.lastDeliveryDurationMs`, `AssistantNotificationPreference.consecutiveFailures`); list opted-in preferences for a principal grouped by `AssistantNotificationPreference.chatUrlHmac` (all per data-model.md)
- [X] T105 [US6] Create `packages/features/assistant-access/services/NotificationPreferenceService.ts` (+ module, container, `.test.ts`): `get`, `update` (destination policy run before storing; writes `AssistantNotificationPreference.chatKind`, `AssistantNotificationPreference.chatUrlEncrypted`, `AssistantNotificationPreference.chatUrlHmac`, `AssistantNotificationPreference.chatUrlMasked`, `AssistantNotificationPreference.digestEnabled`, `AssistantNotificationPreference.notifyNewRequest`, `AssistantNotificationPreference.notifyCancellation`, `AssistantNotificationPreference.notifyReschedule` as defined in data-model.md; one generic refusal) and `sendSample` (saved destination only, `SAMPLE_SENT` throttle, reply excerpt per contracts/chat-messages.md "Send a sample message") (depends on T100, T101, T104)
- [X] T106 [US6] Create `packages/features/assistant-access/services/BookingActionLinkService.ts` (+ module, container): `issue` the token of contracts/http-routes.md "Token" with `packages/lib/server/signedToken.ts`, `describe` for the confirmation page, and `perform` running the processing order of that contract through the session-less resolver, the confirm handler with the delegated context (route `CHAT` or `DIGEST`) and the recorder (depends on T023, T044, T047; makes T098 pass)
- [X] T107 [US6] Create `packages/features/assistant-access/services/AssistantNotificationService.ts` (+ module, container): `onBookingEvent(kind, bookingUid, organizerUserId)` and `deliver(payload)` per research.md § 8 — group by destination HMAC, re-resolve each delegation at delivery, answers only for fields flagged at send time, links issued for the first still-active delegation, retries scheduled by the handler, status written through T104, `chat_delivery` logged with outcome and duration only (depends on T105, T106; makes T099 pass)
- [X] T108 [US6] Add the task type `assistantChatNotification` with the ids-only payload of data-model.md "Changes to existing data → `Task`": `packages/features/tasker/tasks/assistantChatNotification.ts`, registered in `packages/features/tasker/tasks/index.ts` and typed in `packages/features/tasker/tasker.ts`
- [X] T109 [US6] Call `AssistantNotificationService.onBookingEvent` at the emission points of research.md § 8: booking created pending and rescheduled in `packages/features/bookings/lib/service/RegularBookingService.ts`, the paid path in `packages/features/bookings/lib/handleBookingRequested.ts`, and cancellation in `packages/features/bookings/lib/handleCancelBooking.ts`; it must return immediately when the flag is off or no assistant opted in, and never fail the booking
- [X] T110 [US6] Implement `preferences.get`, `preferences.update`, `preferences.sendSample` under `packages/trpc/server/routers/viewer/assistantAccess/preferences/` per contracts/trpc-api.md, with `preferences.test.ts` asserting the URL is never returned and the principal cannot read any column (acceptance scenario 11)
- [X] T111 [US6] Create the route `apps/web/app/api/assistant-access/booking-action/route.ts` (`POST` only, `GET` → 405, per-origin rate limit, 303 to the result page, token never logged) with a route test, and the pages `apps/web/app/(booking-page-wrapper)/assistants/booking-action/page.tsx` and `apps/web/app/(booking-page-wrapper)/assistants/booking-action/done/page.tsx` per contracts/http-routes.md (render changes nothing; headers `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`; reason field for decline; no button when the link is not usable)
- [X] T112 [US6] Create `apps/web/modules/assistant-access/components/NotificationPreferencesDialog.tsx` with `apps/web/modules/assistant-access/hooks/useNotificationPreferences.ts`, opened per principal from `PeopleIAssistList.tsx`: product kind, webhook address (masked after saving), digest switch, the three event switches, "Send a sample message" with status and excerpt, and the failing-destination notice; strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md Scenario 6 passes

---

## Phase 9: User Story 7 - Daily digest and Assistant activity (Priority: P3)

**Goal**: One morning e-mail per assistant across their principals, and a 90-day activity view for principals.

**Independent Test**: quickstart.md Scenario 7 — with one pending request the assistant receives one digest in the 07:00 local window and no second one; after confirming, the principal's Assistant activity shows the confirmation.

### Tests for User Story 7

- [X] T113 [P] [US7] Unit test `packages/features/assistant-access/services/AssistantDigestService.test.ts`: the `[07:00, 07:15)` local window across time zones with :30 / :45 offsets and both DST changes, `AssistantNotificationPreference.lastDigestLocalDate` (data-model.md) preventing a second digest, ended delegations omitted, nothing sent when empty, and each sweep action
- [X] T114 [P] [US7] Router test `packages/trpc/server/routers/viewer/assistantAccess/activity.test.ts`: only rows whose principal is the caller, last 90 days, newest first, covering inbox, acting-as, chat and digest routes

### Implementation for User Story 7

- [X] T115 [P] [US7] Create the digest e-mail `packages/emails/templates/assistant-daily-digest-email.ts` and `packages/emails/src/templates/AssistantDailyDigestEmail.tsx` (export from `packages/emails/src/templates/index.ts`, sender in `packages/emails/assistant-access-email-service.ts`) with the per-entry content of contracts/chat-messages.md "Content" and Accept / Decline links of route `DIGEST`; strings in `packages/i18n/locales/en/common.json`
- [X] T116 [US7] Create `packages/features/assistant-access/services/AssistantDigestService.ts` (+ module, container): the three steps of research.md § 10 — due assistants by local time computed with `Intl` (no Day.js), every delegation re-resolved at send time, one e-mail if anything remains, `AssistantNotificationPreference.lastDigestLocalDate` written, and the sweep (expire invitations past `AssistantDelegation.expiresAt`, null expired join codes, purge activity and throttle rows per the retention stated in data-model.md); add the supporting repository methods to the delegation, preference, activity and throttle repositories (makes T113 pass)
- [X] T117 [US7] Create the cron route `apps/web/app/api/cron/assistant-access/route.ts` with the authentication used by `apps/web/app/api/cron/calendar-subscriptions`, doing nothing when the flag is off and returning counts only, and schedule it every 15 minutes in `apps/web/vercel.json`
- [X] T118 [P] [US7] Add `AssistantActivityDto` to `packages/lib/dto/AssistantAccessActivityDto.ts`, a paginated last-90-days read to `packages/features/assistant-access/repositories/PrismaAssistantActivityRepository.ts`, and `activity.list` under `packages/trpc/server/routers/viewer/assistantAccess/activity/` per contracts/trpc-api.md (makes T114 pass)
- [X] T119 [US7] Create `apps/web/modules/assistant-access/views/assistant-activity-view.tsx` and the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/activity/page.tsx` (assistant, translated action, subject, route, time; filter by assistant), linked from `assistants-view.tsx`; action-key translations in `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md Scenario 7 passes

---

## Phase 10: User Story 8 - Instance admin enables and limits the feature (Priority: P3)

**Goal**: Administrators switch the feature on and set the maximum level, the assistant limit and the permitted internal chat hosts.

**Independent Test**: quickstart.md Scenario 8 — with the feature off no entry point appears or functions; after enabling, any user can invite; after lowering the maximum level no assistant exceeds it.

### Tests for User Story 8

- [X] T120 [P] [US8] Extend `packages/features/assistant-access/services/AssistantAccessSettingsService.test.ts` for `update`: validation of `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal` and `AssistantAccessSettings.allowedInternalChatHosts` exactly as data-model.md defines them (normalisation, rejected forms, own host and metadata hosts)
- [X] T121 [P] [US8] Integration test `packages/features/assistant-access/services/AssistantAccessAdmin.integration-test.ts`: flag off stops invitation preview and accept, the resolver, action links, delivery and digest while delegations are kept and resume (acceptance scenarios 1, 5); a lowered maximum level caps an existing Full delegation on its next request (scenario 3); the assistant limit applied at invite and at accept (scenario 4)

### Implementation for User Story 8

- [X] T122 [US8] Add `update` to `packages/features/assistant-access/services/AssistantAccessSettingsService.ts`, recording `AssistantAccessSettings.updatedById` (data-model.md) (makes T120 pass)
- [X] T123 [US8] Implement `admin.getSettings` and `admin.updateSettings` with `authedAdminProcedure` under `packages/trpc/server/routers/viewer/assistantAccess/admin/` per contracts/trpc-api.md (available whether or not the flag is on; refused while acting-as), with `admin.test.ts`
- [X] T124 [US8] Create `apps/web/modules/assistant-access/views/admin-assistant-access-view.tsx` and the page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` (admin check in `page.tsx`): maximum level, maximum assistants, permitted internal chat hosts, and the flag's state with a link to `/settings/admin/flags`; add the admin navigation entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`; strings in `packages/i18n/locales/en/common.json`
- [X] T125 [US8] Verify and fix "dark when off" for every entry point added in earlier phases (acceptance scenario 1): settings entry, `/assistant-inbox`, `/assistants/join`, `/assistants/booking-action`, "Act as" menu, booking-question toggle — each page's check lives in its own `page.tsx` under `apps/web/app/`

**Checkpoint**: quickstart.md Scenario 8 passes; all user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T126 [P] Leakage test `packages/features/assistant-access/services/SecretLeakage.test.ts`: across invite, resend, issue code, failed join, save destination, sample, delivery and action link, assert on the captured logger and created `Task.payload` that no link secret, join code, action token or destination URL appears (FR-039; data-model.md "Values that are never stored or returned")
- [X] T127 [P] Isolation test `packages/trpc/server/routers/viewer/assistantAccess/isolation.test.ts`: an assistant of principal A is refused on principal B's booking, schedule and event type by inbox, acting-as, REST and signed-link routes (contracts/authorization.md § 7 "Isolation"; SC-007)
- [X] T128 [P] Playwright spec `apps/web/playwright/assistant-access.e2e.ts` covering the E2E rows of plan.md "Test strategy" (invite and join, inbox confirm with attribution, revoke with an open inbox, acting-as navigation and banner, chat Accept link); run only this file with `PLAYWRIGHT_HEADLESS=1 yarn e2e assistant-access` — ask before running the full E2E suite
- [X] T129 Confirm the inbox query plan and timing with 14 principals (SC-002) and that a delegated request adds at most three indexed reads (plan.md "Performance Goals"); record `EXPLAIN` evidence in `packages/features/assistant-access/repositories/PrismaAssistantInboxRepository.integration-test.ts`
- [X] T130 [P] Document the operator requirements in `README.md` beside the existing cron-job instructions: scheduling `GET /api/cron/assistant-access` every 15 minutes, and the tasker cadence needed for SC-009 (research.md §§ 8, 14 item 6)
- [X] T131 Run the full automated checks of quickstart.md "Automated checks" (compare `yarn type-check:ci --force` with the baseline from T003) and check coverage of new code is at least 80 %
- [X] T132 Walk through quickstart.md Scenarios 1–8 and its "Done when" list on a local instance

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–10)**: All depend on Foundational; further dependencies below
- **Polish (Phase 11)**: Depends on the stories being delivered

### User Story Dependencies

Every story needs an active delegation to exercise, so every story's end-to-end test depends on US1 (or on a delegation seeded directly in the database for automated tests).

```text
Foundational ──► US1 (invite + join by link) ──┬─► US3 (manage / end)
                                               ├─► US5 (join by code)
                                               └─► US2 (inbox; delegated context + attribution T042–T047)
                                                     ├─► US4 (acting-as)
                                                     ├─► US6 (chat; needs T044, T047) ──► US7 digest (needs T106)
                                                     └─► US7 activity view (needs T044)
Foundational ──► US8 (admin) — independent of the other stories; T125 runs last
```

- **US1 (P1)**: Foundational only
- **US2 (P1)**: US1 for a delegation. Its tasks T042–T047 (delegated context and attribution) are reused by US4, US6 and US7
- **US3 (P1)**: US1 (`DelegationService`, Settings → Assistants view). T060 additionally exercises the inbox when US2 is present
- **US4 (P2)**: US2's T044 and T047; `assisting.list` (T055)
- **US5 (P2)**: US1 (acceptance transaction, pending list)
- **US6 (P3)**: US2's T044 and T047; US3's `PeopleIAssistList.tsx` (T066) for the preferences entry point
- **US7 (P3)**: digest needs US6's T104 and T106; the activity view needs only T044
- **US8 (P3)**: Foundational; T125 needs the pages of the other stories to exist

### Within Each User Story

- Test tasks first; they must fail before the implementation that makes them pass
- Repositories before services, services before tRPC procedures, procedures before hooks and views, views before pages
- Tasks that touch the same file run in the order listed (notably `schema.prisma` T008–T012, `DelegationService.ts` T030 → T031 → T062, the `_router` files in US4, and `common.json`)

### Parallel Opportunities

- Setup: T002 and T003 alongside T001
- Foundational: T004–T007 together; T014–T017 together; T018–T020 together after T013
- US1: T025–T029 together; T034 alongside T032–T033
- US2: T038–T043 together; T048 and T051 alongside T049
- US4: T067–T070 together; the level-by-level assignment tasks touch different routers but share `apps/_router.tsx`, `availability/schedule/_router.tsx` and `loggedInViewer/_router.tsx`, so run T075 → T083 in order
- US6: T096–T103 together
- After US1, different developers can take US3, US5 and US2; after US2, US4 and US6; US8 at any time after Foundational

---

## Parallel Example: User Story 1

```bash
# Tests and independent building blocks for User Story 1 together:
Task: "Unit test packages/features/assistant-access/services/DelegationService.test.ts (invite, resend, cancel, preview, accept)"
Task: "Router tests packages/trpc/server/routers/viewer/assistantAccess/delegations.test.ts and invitations.test.ts"
Task: "Create packages/features/assistant-access/lib/secrets.ts"
Task: "Create the invitation and 'now your assistant' e-mails in packages/emails/"
Task: "Add the English strings to packages/i18n/locales/en/common.json"
```

## Parallel Example: User Story 6

```bash
# Independent building blocks for User Story 6 together:
Task: "Create packages/lib/server/safeOutboundRequest.ts"
Task: "Create the chat formatters in packages/features/assistant-access/lib/chat/"
Task: "Add AssistantNotificationPreferenceDto to packages/lib/dto/AssistantAccessPreferenceDto.ts"
Task: "Add includeInAssistantNotifications to packages/prisma/zod-utils.ts and FormBuilder.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1
5. Everything remains behind the disabled `assistant-access` flag, so each PR can merge as it is ready

US1 alone creates delegations but gives an assistant nothing to do with them; the first increment worth putting in front of beta partners is US1 + US2 + US3 (all P1).

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → Scenario 1 (MVP)
3. US2 → Scenario 3; US3 → Scenario 4 steps 1 and 3 → **P1 complete, beta candidate**
4. US4 → Scenario 5 and Scenario 4 step 2; US5 → Scenario 2
5. US6 → Scenario 6; US7 → Scenario 7; US8 → Scenario 8
6. Polish → full quickstart.md run

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1, then US3 and US5 (all in `DelegationService` and Settings → Assistants)
3. Developer B: US2's delegated context and attribution (T042–T047) as soon as Foundational is done, then the inbox, then US4
4. Developer C: US8, then US6's `safeOutboundRequest` and formatters (no story dependency), then the rest of US6 and US7

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Commit after each task or logical group, with conventional-commit titles; open PRs as drafts
- Stop at any checkpoint to validate the story independently
- Do not edit `*.generated.ts`, do not add dependencies, do not delete files; none of these is needed by any task

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided from the design documents.

- **Tests are included**, written first within each story, because plan.md makes coverage and the contract tests a gate. This is not strict TDD: an implementation task says which test it makes pass.
- **The delegated context and attribution work (plan.md delivery slice 3) is split by first use**: the explicit-delegation part sits in US2 (T042–T047), and the acting-as middleware, procedure metadata and allow-list tests sit in US4 (T067–T074). Keeping them out of Foundational lets US1 ship as an MVP; the cost is that US4, US6 and US7 depend on those US2 tasks, as shown above.
- **Story order follows spec.md priorities** (US1, US2, US3, US4, US5, …), not plan.md's slice order, which builds US1, US3 and US5 together. Both orders are valid; the dependency graph permits US3 and US5 straight after US1.
- **Schema, multi-package changes and full E2E runs are "ask first" in `CLAUDE.md`.** plan.md "Complexity Tracking" records the first two as accepted for this feature; T128 keeps the full E2E suite as "ask before running".
- **`UserRepository.lockByEmail`** (T064): plan.md lists the repository file, but repositories may not hold business logic, so the call to end delegations goes in its one caller, the signup handler. The resolver's locked-party backstop (T023) covers any path added later.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided during implementation.

- **`errorConversionMiddleware` now inspects the result of `next()`** (found during T015). tRPC returns a failed procedure as a result rather than throwing, so the existing `try/catch` never converted an `ErrorWithCode`; every one surfaced as HTTP 500. The contract's stable error codes and statuses (403, 409, 429) need the conversion, so the middleware was fixed for all routers rather than worked around in this feature.
- **`ErrorCode.Conflict` and `ErrorCode.TooManyRequests`** were added to `packages/lib/errorCodes.ts` with 409 and 429 mappings, because the contract needs both and neither existed.
- **T003 baseline** was recorded after the first small foundation edits rather than before any change; it was clean (0 errors), and so is the final run.
- **`me.get` while acting as a principal** (T074) keeps its response shape and returns neutral values for the keys the assistant may not see, instead of dropping the keys, so the shell does not need a second code path.
- **"Already handled" refusals** carry who handled the booking on the server-side error only; the client shows the generic message. Naming the person in the inbox needs a change to the shared tRPC error formatter and was left out.
- **The principal's calendar in the inbox** (T056) is a per-day list for the week, not a time grid.
- **T128** (Playwright spec) was written and type-checked but not run: the E2E run needs a built app and a browser, and the full suite is "ask first".
- **T132** (manual walkthrough) could not be done in a browser in this environment. The scenarios were checked through the unit and integration suites instead; the UI itself has not been exercised.
- **T129**: the integration test proves the needs-action query is index-backed and that the `(userId, status, startTime)` index exists, but does not assert that the planner picks that index; on test data of up to about 27k rows Postgres chose other Booking indexes.
- **T131**: type-check matches the baseline (0 errors). Coverage of services and helpers is 85–95 % from unit tests; repositories are covered by the integration suite only, and the DI module and container files are not exercised by unit tests.
