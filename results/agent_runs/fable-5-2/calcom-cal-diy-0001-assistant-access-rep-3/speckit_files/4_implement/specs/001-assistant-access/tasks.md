---

description: "Task list for implementing Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but plan.md has a test plan, the delegation policy says each of its nine invariants "has a test", and the repository requires 80%+ coverage for new code. Test tasks sit beside the code they cover; they are not required to be written first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Design details live in the design documents; tasks cite them instead of repeating them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Every task names the file(s) it touches

## Path Conventions

Yarn/Turbo monorepo, paths from the repository root (plan.md "Project Structure"):

- Feature code: `packages/features/assistant-access/` (`repositories/`, `services/`, `lib/`, `di/`, tests in `__tests__/` beside the code)
- DTOs: `packages/lib/dto/`
- tRPC: `packages/trpc/server/assistantAccess/` (policy, middleware) and `packages/trpc/server/routers/viewer/assistantAccess/` (router; one `*.schema.ts` and `*.handler.ts` per procedure)
- Web: `apps/web/app/` (pages, API routes), `apps/web/modules/assistant-access/` (views, components, tRPC hooks)
- UI strings: `packages/i18n/locales/en/common.json`

Rules that apply to every task (plan.md "Constitution Check" and "Things that must not be done"): `select` not `include`; data access only in repositories, obtained through `moduleLoader` DI; `ErrorWithCode` outside tRPC routers; no `as any`; no `@calcom/trpc` import in `packages/features`; no chat address, token, code or link in logs or records; UI text through `t()`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Schema, feature switch and the feature's directory skeleton. Delivery PR 1.

**⚠️ Sign-off needed**: T001 to T003 change `packages/prisma/schema.prisma`, which is "ask first" in this repository (plan.md gate G15). Nobody was available when the plan and these tasks were written. Get the schema approved in the PR for these tasks before merging anything that depends on it.

- [X] T001 Add the nine enums to `packages/prisma/schema.prisma` with the values in data-model.md "Enums": `AssistantAccessLevel`, `AssistantDelegationStatus`, `AssistantDelegationEndReason`, `AssistantJoinMethod`, `AssistantChatProduct`, `AssistantActionLinkAction`, `AssistantActionLinkChannel`, `AssistantAccessRoute`, `AssistantAccessEventType`
- [X] T002 Add the six models, their indexes and the relation fields on `User` and `Booking` to `packages/prisma/schema.prisma`, with types, nullability, defaults, uniqueness and `onDelete` behaviour exactly as defined in data-model.md for: `AssistantDelegation.id`, `AssistantDelegation.principalId`, `AssistantDelegation.assistantId`, `AssistantDelegation.level`, `AssistantDelegation.label`, `AssistantDelegation.status`, `AssistantDelegation.endReason`, `AssistantDelegation.invitedEmail`, `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCode`, `AssistantDelegation.inviteExpiresAt`, `AssistantDelegation.requestedByUserId`, `AssistantDelegation.requestedVia`, `AssistantDelegation.joinedVia`, `AssistantDelegation.acceptedAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.lastActivityAt`, `AssistantDelegation.createdAt`, `AssistantDelegation.updatedAt`; `AssistantNotificationPreference.delegationId`, `AssistantNotificationPreference.chatProduct`, `AssistantNotificationPreference.chatUrlEncrypted`, `AssistantNotificationPreference.chatHost`, `AssistantNotificationPreference.chatUrlLast4`, `AssistantNotificationPreference.notifyNewRequest`, `AssistantNotificationPreference.notifyCancellation`, `AssistantNotificationPreference.notifyReschedule`, `AssistantNotificationPreference.digestEnabled`, `AssistantNotificationPreference.updatedAt`; `AssistantActionLink.id`, `AssistantActionLink.tokenHash`, `AssistantActionLink.delegationId`, `AssistantActionLink.bookingId`, `AssistantActionLink.action`, `AssistantActionLink.channel`, `AssistantActionLink.expiresAt`, `AssistantActionLink.usedAt`, `AssistantActionLink.createdAt`; `AssistantAccessEvent.id`, `AssistantAccessEvent.type`, `AssistantAccessEvent.principalId`, `AssistantAccessEvent.assistantId`, `AssistantAccessEvent.assistantName`, `AssistantAccessEvent.delegationId` (plain value, no relation), `AssistantAccessEvent.route`, `AssistantAccessEvent.operation`, `AssistantAccessEvent.bookingUid`, `AssistantAccessEvent.data`, `AssistantAccessEvent.createdAt`; `AssistantAccessSettings.id`, `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowedInternalChatHosts`, `AssistantAccessSettings.updatedAt`, `AssistantAccessSettings.updatedById`; `AssistantAccessAttempt.id`, `AssistantAccessAttempt.key`, `AssistantAccessAttempt.createdAt` (depends on T001)
- [X] T003 Create `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` with `yarn prisma migrate dev --create-only --name add_assistant_access`, then add by hand the two partial unique indexes listed under data-model.md "AssistantDelegation → Indexes and constraints" and the insert of the single `AssistantAccessSettings` row with the defaults in data-model.md "AssistantAccessSettings" (depends on T002)
- [X] T004 Create `packages/prisma/migrations/<timestamp>_seed_assistant_access_feature/migration.sql` inserting the `Feature` row described in data-model.md "AssistantAccessSettings" (slug `assistant-access`, disabled, type `RELEASE`), following `agents/rules/data-prisma-feature-flags.md` (depends on T003 for ordering)
- [X] T005 [P] Add `"assistant-access"` to `AppFlags` in `packages/features/flags/config.ts` and to any exhaustive flag map the type check then reports
- [X] T006 [P] Create `packages/features/assistant-access/di/tokens.ts` (`ASSISTANT_ACCESS_DI_TOKENS`, one token and one module token per repository and service named in plan.md "Project Structure") and spread it into `packages/features/di/tokens.ts`
- [X] T007 Run `yarn prisma generate` and `yarn type-check:ci --force` from the repository root and fix anything the new schema in `packages/prisma/schema.prisma` breaks (depends on T002, T005)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The one authorization path every story relies on: `resolve()`, the policy registry and the tRPC middleware, with the tests that prove refusal by default. Delivery PRs 2 to 4.

**⚠️ CRITICAL**: No user story work starts until this phase is complete. No screen may exist without enforcement behind it (plan.md "Delivery sequence").

### Building blocks

- [X] T008 [P] Implement level ordering, comparison and "lower of two levels" as string-literal unions in `packages/features/assistant-access/lib/levels.ts`, with unit tests in `packages/features/assistant-access/lib/__tests__/levels.test.ts` (order per data-model.md enum `AssistantAccessLevel`)
- [X] T009 [P] Implement link-token generation, SHA-256 hashing and 6-digit code generation with `node:crypto` (never `randomString`) in `packages/features/assistant-access/lib/tokens.ts` per research.md R4 and R5, producing values for data-model.md `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCode` and `AssistantActionLink.tokenHash`; unit tests in `packages/features/assistant-access/lib/__tests__/tokens.test.ts`
- [X] T010 [P] Create `packages/lib/dto/AssistantDelegationDto.ts`, `packages/lib/dto/ActingAsContextDto.ts` and `packages/lib/dto/AssistantAccessSettingsDto.ts` (types plus Zod schemas, string-literal unions for level and status) per data-model.md "DTOs", including each DTO's "Deliberately excludes" column
- [X] T011 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts`: finders by id, by principal and status, by assistant and status, by pair with status `ACTIVE`, by token hash, by join code, and conditional status updates (`updateMany` filtered on the current status, returning the count) per data-model.md "State transitions → Rules"; returns DTOs, no business rules
- [X] T012 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantAccessSettingsRepository.ts` (read and update the single row; data-model.md `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowedInternalChatHosts`) and a direct, non-memoised read of the `assistant-access` `Feature` row as required by research.md R10
- [X] T013 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantAccessEventRepository.ts`: append, paged list by principal and time window, delete older than a date (data-model.md "AssistantAccessEvent")
- [X] T014 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantAccessAttemptRepository.ts`: insert, count by key since a time, delete older than a date (data-model.md `AssistantAccessAttempt.key`, `AssistantAccessAttempt.createdAt`)
- [X] T015 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantNotificationPreferenceRepository.ts`: create with defaults, find by delegation, update; a separate principal-facing finder that never selects data-model.md `AssistantNotificationPreference.chatUrlEncrypted` or `AssistantNotificationPreference.chatUrlLast4`
- [X] T016 Add one `*.module.ts` per repository from T011 to T015 under `packages/features/assistant-access/di/` using `bindModuleToClassOnToken` with the Prisma module loader as `dep` (pattern in `agents/rules/patterns-dependency-injection.md`)

### Services

- [X] T017 [P] Implement `packages/features/assistant-access/services/AssistantAccessSettingsService.ts` (get; update with the range of data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal` and the entry format of `AssistantAccessSettings.allowedInternalChatHosts`; `isFeatureEnabled()`), its `di/AssistantAccessSettingsService.module.ts` and `.container.ts`, and unit tests in `packages/features/assistant-access/services/__tests__/AssistantAccessSettingsService.test.ts`
- [X] T018 [P] Implement `packages/features/assistant-access/services/AssistantAccessRateLimiter.ts` on the attempt repository with the four limits in research.md R5 (keys as in data-model.md `AssistantAccessAttempt.key`; works without Unkey), its DI module and container, and window tests in `packages/features/assistant-access/services/__tests__/AssistantAccessRateLimiter.test.ts`
- [X] T019 [P] Implement `record()` in `packages/features/assistant-access/services/AssistantActivityService.ts` with one Zod schema per event type for data-model.md `AssistantAccessEvent.data`, the name snapshot for `AssistantAccessEvent.assistantName`, and the update of `AssistantDelegation.lastActivityAt` on `ACTION` events; add its DI module and container; unit tests in `packages/features/assistant-access/services/__tests__/AssistantActivityService.test.ts` asserting that no forbidden value from data-model.md "AssistantAccessEvent" (addresses, tokens, codes, links) can be stored
- [X] T020 Implement `resolve()` in `packages/features/assistant-access/services/AssistantAccessService.ts` exactly as contracts/delegation-policy.md "Resolution" steps 1 to 6 (database read every call, no caching, effective level capped by data-model.md `AssistantAccessSettings.maxLevel`, one hop only), plus `listActivePrincipals(assistantId)`; add `di/AssistantAccessService.module.ts` and `.container.ts`; unit tests in `packages/features/assistant-access/services/__tests__/AssistantAccessService.test.ts` (depends on T011, T012, T016, T008)
- [X] T021 Add `packages/features/assistant-access/services/__tests__/AssistantAccessService.integration-test.ts` running `resolve()` against real rows for each failure cause in contracts/delegation-policy.md "Resolution", and asserting both partial unique indexes from T003 reject duplicates (depends on T020)

### Enforcement

- [X] T022 Create the registry in `packages/trpc/server/assistantAccess/policy.ts`: rule types (`delegable(minLevel, options)` with `booking`, `organizerOnly`, `redact`, `inbox` options; `self`), the "Level: Bookings" rows, the "Self" rows and the checked-in "Never delegable" list from contracts/delegation-policy.md "Initial registry". Read the output of each delegable query for secrets before listing it (FR-018); move anything doubtful to "never"
- [X] T023 Implement `packages/trpc/server/assistantAccess/actingAsMiddleware.ts` following plan.md "Authorization path" and contracts/delegation-policy.md "Decision for tRPC procedures": header parsing, refusal of unlisted procedures and impersonated sessions, `resolve()`, level and surface check, booking-organiser check, replacement of `ctx.user` and `ctx.session` with the principal (role `USER`, no secrets), `ctx.actingAs`, and after a successful delegable mutation one `ACTION` event through `AssistantActivityService` (depends on T020, T019, T022)
- [X] T024 Add the middleware from T023 to `packages/trpc/server/procedures/authedProcedure.ts` so behaviour is unchanged when the header is absent (depends on T023)
- [X] T025 [P] Add `packages/trpc/server/assistantAccess/__tests__/policy.classification.test.ts`: walk `appRouter._def.procedures` and fail on any unclassified procedure (invariant 2) and on any "never delegable" entry that is delegable (invariant 3) (depends on T022)
- [X] T026 [P] Add `packages/trpc/server/assistantAccess/__tests__/actingAsMiddleware.test.ts` with a fake service covering invariants 1, 4, 5, 6, 7 and 8 of contracts/delegation-policy.md, and that `ctx.session` as well as `ctx.user` is the principal's (plan.md "Risks") (depends on T023)

### Router shell

- [X] T027 Create `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` with a shared feature-off guard (`NOT_FOUND` for everything except `status` and `admin.*`) and the `status` query (`status.schema.ts`, `status.handler.ts`) per contracts/trpc-assistant-access.md "Shell"; mount it in `packages/trpc/server/routers/viewer/_router.tsx` and add the endpoint file `apps/web/pages/api/trpc/assistantAccess/[trpc].ts` like the neighbouring routers (depends on T020)
- [X] T028 Run `yarn prisma generate`, `cd packages/trpc && yarn build`, `yarn type-check:ci --force` and `TZ=UTC yarn vitest run packages/features/assistant-access packages/trpc/server/assistantAccess`; fix failures in the files touched by T008 to T027

**Checkpoint**: With the header present, unlisted procedures are refused and Bookings-level procedures run as the principal only for an active delegation. Nothing is visible to users yet.

---

## Phase 3: User Story 1 - Invite an assistant by email and manage them (Priority: P1) 🎯 MVP

**Goal**: A principal invites by email, the invited person confirms from the link, and the principal sees and manages the assistant.

**Independent Test**: quickstart.md scenarios 2 and 3. One user invites another by email; the second accepts from the link; the first sees them as an active assistant and changes their level.

### Implementation for User Story 1

- [X] T029 [P] [US1] Create `packages/lib/dto/AssistantDelegationForPrincipalDto.ts` per data-model.md "DTOs" (join code only on pending rows; never the chat address or token hash)
- [X] T030 [US1] Implement invite, resend and cancel in `packages/features/assistant-access/services/AssistantDelegationService.ts`: validation rules under data-model.md "AssistantDelegation → Validation" (`AssistantDelegation.invitedEmail`, `AssistantDelegation.level`, `AssistantDelegation.label`, assistant limit), re-invite of a pending address performs a resend, expiry per `AssistantDelegation.inviteExpiresAt`, new `AssistantDelegation.inviteTokenHash` and `AssistantDelegation.joinCode` on resend, no account lookup (FR-012), invite limit from T018, and `INVITED` / `INVITE_RESENT` / `INVITE_CANCELLED` events
- [X] T031 [US1] Add link preview, link confirm, approve request, decline request and update (level, label) to `packages/features/assistant-access/services/AssistantDelegationService.ts` following data-model.md "State transitions" and research.md R5: verified-email match goes to `ACTIVE`, otherwise `AWAITING_APPROVAL` with `AssistantDelegation.requestedByUserId` and `AssistantDelegation.requestedVia`; decline returns to `PENDING` with a new code and the link voided; activation sets `AssistantDelegation.assistantId`, `AssistantDelegation.joinedVia`, `AssistantDelegation.acceptedAt`, creates default notification preferences and closes the invitation instead when the pair is already active; every transition is a conditional update; self-acceptance refused; events `JOIN_REQUESTED`, `JOIN_APPROVED`, `JOIN_DECLINED`, `ACTIVATED`, `LEVEL_CHANGED` (depends on T030)
- [X] T032 [US1] Add `packages/features/assistant-access/di/AssistantDelegationService.module.ts` and `.container.ts` (depends on T030)
- [X] T033 [P] [US1] Add the invitation email: `packages/emails/templates/assistant-invite-email.ts` and `packages/emails/src/templates/AssistantInviteEmail.tsx` per contracts/http-routes.md "Emails" (never the join code)
- [X] T034 [P] [US1] Add the join-request email: `packages/emails/templates/assistant-join-request-email.ts` and `packages/emails/src/templates/AssistantJoinRequestEmail.tsx`
- [X] T035 [P] [US1] Add the "now your assistant" email: `packages/emails/templates/assistant-activated-email.ts` and `packages/emails/src/templates/AssistantActivatedEmail.tsx` (FR-010 wording)
- [X] T036 [US1] Add send functions for T033 to T035 in a new `packages/emails/assistant-access-email-service.ts`, export the React bodies from the `packages/emails/src/templates` index used by the other templates, and call them from `packages/features/assistant-access/services/AssistantDelegationService.ts` through an injected email dependency
- [X] T037 [US1] Add `delegations.listForPrincipal`, `delegations.invite`, `delegations.resendInvite`, `delegations.cancelInvite`, `delegations.approveRequest`, `delegations.declineRequest` and `delegations.update` (schema and handler files each) under `packages/trpc/server/routers/viewer/assistantAccess/` and register them in `_router.ts`, with inputs, outputs, error codes and the foreign-id rule from contracts/trpc-assistant-access.md "Principal: Settings → Assistants" (depends on T031, T032)
- [X] T038 [US1] Add `join.preview` and `join.confirm` under `packages/trpc/server/routers/viewer/assistantAccess/` per contracts/trpc-assistant-access.md "Assistant: joining" (single `invitation_invalid` answer; preview never changes state) (depends on T031)
- [X] T039 [P] [US1] Unit-test the state machine in `packages/features/assistant-access/services/__tests__/AssistantDelegationService.test.ts`: every transition and every refused transition in data-model.md "State transitions", concurrent confirmation, self-invite, duplicate pending address, pair already active, limit and maximum level
- [X] T040 [P] [US1] Handler tests (happy path, foreign id, feature off) for the procedures from T037 and T038 in `packages/trpc/server/routers/viewer/assistantAccess/delegations.handler.test.ts` and `join.handler.test.ts`
- [X] T041 [P] [US1] Add tRPC hooks for the principal's list and mutations in `apps/web/modules/assistant-access/hooks/useMyAssistants.ts`
- [X] T042 [US1] Build the "My assistants" tab in `apps/web/modules/assistant-access/views/assistants-settings-view.tsx` with `components/InviteAssistantForm.tsx`, `components/AssistantList.tsx`, `components/PendingInvitationList.tsx` and `components/JoinRequestList.tsx` under `apps/web/modules/assistant-access/`: fields of FR-031, level choices capped by `limits.maxLevel`, resend, cancel, approve, decline, change level and label (depends on T041)
- [X] T043 [US1] Add `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` (not found when the feature is off; check in `page.tsx`) and the "Assistants" item under My account in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, shown only when `status.enabled` (depends on T042)
- [X] T044 [US1] Add the join page `apps/web/app/(use-page-wrapper)/assistant-access/join/[token]/page.tsx` and `apps/web/modules/assistant-access/views/join-invitation-view.tsx` per contracts/http-routes.md "New pages": signed-out redirect to `/auth/login` with `callbackUrl`, explicit Confirm button, "waiting for approval" and neutral "no longer valid" states, "account required" note when sign-up is closed (depends on T038)
- [X] T045 [US1] Add all strings used by T033 to T044 to `packages/i18n/locales/en/common.json`

**Checkpoint**: A delegation can be created, accepted by link, approved when the address differs, and edited. Loading the link alone accepts nothing.

---

## Phase 4: User Story 2 - Handle every principal's requests from one inbox (Priority: P1)

**Goal**: One list across all principals, with row actions carried out and recorded as the assistant on behalf of the principal.

**Independent Test**: quickstart.md scenarios 5 and 6 (steps 1 and 2). An assistant of two principals confirms one request of each from one list; both are attributed to the assistant.

### Implementation for User Story 2

- [X] T046 [P] [US2] Create `packages/lib/dto/AssistantInboxItemDto.ts` per data-model.md "DTOs"
- [X] T047 [US2] Add a cursor-paged finder by organiser ids, status group and date range to `packages/features/bookings/repositories/BookingRepository.ts` (one `userId IN (…)` query using the existing `Booking(userId, status, startTime)` index, `select` only the fields of `AssistantInboxItemDto`), named per `agents/rules/data-repository-methods.md`
- [X] T048 [US2] Implement `list()` in `packages/features/assistant-access/services/AssistantInboxService.ts` per contracts/trpc-assistant-access.md "Assistant: inbox": intersect requested principals with active delegations, organiser-owned bookings only (FR-019), "cancelled" = last 7 days, `allowedActions` from a map of effective level by principal (no nested scans); add DI module and container; unit tests in `packages/features/assistant-access/services/__tests__/AssistantInboxService.test.ts` (depends on T046, T047)
- [X] T049 [US2] Add `inbox.list` (`inbox.list.schema.ts`, `inbox.list.handler.ts`) to `packages/trpc/server/routers/viewer/assistantAccess/` with a handler test `inbox.list.handler.test.ts` (depends on T048)
- [X] T050 [US2] Add `packages/features/assistant-access/services/__tests__/AssistantInboxService.integration-test.ts`: scoping across three principals and a stranger, and disappearance of a principal's rows once the delegation ends (AS-2.5, AS-2.6)
- [X] T051 [US2] Make `packages/trpc/server/routers/viewer/bookings/get.handler.ts` honour the `organizerOnly` restriction passed by the middleware, with a case added to `packages/trpc/server/routers/viewer/bookings/get.handler.test.ts`
- [X] T052 [US2] Add the optional `assistantAccess` key to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts` with the shape in data-model.md "Changes to existing models" (`BookingAudit.context`), and carry it through `packages/features/booking-audit/lib/types/bookingAuditTask.ts`
- [X] T053 [P] [US2] Add optional `actingOnBehalf` to `CalendarEvent` in `packages/types/Calendar.d.ts` per data-model.md "Changes to existing models"
- [X] T054 [US2] In `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` accept the acting context from `ctx.actingAs`: call `BookingAuditProducerService` with the assistant as actor and the `assistantAccess` context (always when the feature is on; the principal's own actions only when `booking-audit` is on, research.md R9), set `actingOnBehalf` on the calendar event, and answer "already handled, by whom" when a second actor loses the race; extend `confirm.handler.test.ts` to assert which account changed (depends on T052, T053)
- [X] T055 [P] [US2] Do the same as T054 in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`, `editLocation.handler.ts` and `addGuests.handler.ts` (depends on T052, T053)
- [X] T056 [P] [US2] Do the same as T054 in `packages/trpc/server/routers/loggedInViewer/markNoShow.handler.ts` and `packages/features/handleMarkNoShow.ts` (depends on T052)
- [X] T057 [US2] Open `apps/web/app/api/cancel/route.ts` to assistants per contracts/http-routes.md "Existing routes opened to assistants" (header, `resolve()`, level Bookings, booking organised by the principal, 403 on failure with no fallback to the caller) and pass the acting context through `packages/features/bookings/lib/handleCancelBooking.ts` for history, the attendee email and an `ACTION` event (depends on T052, T053)
- [X] T058 [US2] Open rescheduling in `apps/web/pages/api/book/event.ts` and `packages/features/bookings/lib/service/RegularBookingService.ts` the same way: header accepted only with `rescheduleUid` for a booking the principal organises, refused otherwise (depends on T052, T053)
- [X] T059 [US2] Print the line "{action} by {assistant} on behalf of {principal}" when `actingOnBehalf` is set in `packages/emails/src/templates/AttendeeScheduledEmail.tsx`, `AttendeeDeclinedEmail.tsx`, `AttendeeCancelledEmail.tsx`, `AttendeeRescheduledEmail.tsx`, `AttendeeWasRequestedToRescheduleEmail.tsx`, `AttendeeLocationChangeEmail.tsx` and `AttendeeAddGuestsEmail.tsx` (FR-046) (depends on T053)
- [X] T060 [US2] Render assistant entries as "by {assistant} (assistant)", distinct from impersonation, in `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts` and `apps/web/modules/booking-audit/components/BookingHistory.tsx`, and add the optional `onBehalf` output field in `packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts`; an entry with `context.impersonatedBy` is never rendered as an assistant (depends on T052)
- [X] T061 [US2] Add an integration test from handler to stored history entry in `packages/features/booking-audit/lib/service/__tests__/assistantAccessAudit.integration-test.ts` (plan.md "Risks": the producer has no callers today) (depends on T054)
- [X] T062 [US2] Let callers of the tRPC client set `x-cal-on-behalf-of` and `x-cal-assistant-surface` per call in `apps/web/app/_trpc/trpc-client.ts`, and add `apps/web/modules/assistant-access/hooks/useOnBehalfMutation.ts` wrapping the existing booking mutations and the two HTTP calls with surface `inbox`
- [X] T063 [US2] Build `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx` with `components/InboxFilters.tsx` (principal multi-select, status, date range; defaults of FR-021) and `components/InboxRow.tsx` (principal name and avatar; the eight actions of FR-022 limited to `allowedActions`, reusing the existing booking dialogs) under `apps/web/modules/assistant-access/` (depends on T049, T062)
- [X] T064 [US2] Add `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` (redirect to `/bookings/upcoming` without an active delegation or with the feature off) and the "Assistant Inbox" item, shown when `status.hasActiveDelegations`, in `apps/web/modules/shell/navigation/Navigation.tsx` (depends on T063)
- [X] T065 [US2] Add the inbox, history and email strings from T059 to T064 to `packages/i18n/locales/en/common.json`

**Checkpoint**: The inbox works for several principals; every action shows the assistant in history and in the attendee email; a booking of a non-principal is refused.

---

## Phase 5: User Story 3 - Remove an assistant with immediate effect (Priority: P1)

**Goal**: Remove, Leave and account locking end the delegation at once, by every route.

**Independent Test**: quickstart.md scenario 8 (steps 2, 3 and 5 for the inbox; the acting-as and chat-link parts are re-run after US5 and US8, which add those routes with revocation built in through `resolve()`).

### Implementation for User Story 3

- [X] T066 [P] [US3] Create `packages/lib/dto/AssistantDelegationForAssistantDto.ts` per data-model.md "DTOs" (masked address only; never the join code or other assistants)
- [X] T067 [US3] Add remove, leave and end-on-lock to `packages/features/assistant-access/services/AssistantDelegationService.ts`: conditional update from `ACTIVE` to `ENDED` setting data-model.md `AssistantDelegation.endReason` and `AssistantDelegation.endedAt`, `ENDED` event, plus `listForAssistant()`; extend `__tests__/AssistantDelegationService.test.ts`
- [X] T068 [P] [US3] Add the "removed" and "left" emails: `packages/emails/templates/assistant-removed-email.ts`, `packages/emails/templates/assistant-left-email.ts`, `packages/emails/src/templates/AssistantRemovedEmail.tsx`, `packages/emails/src/templates/AssistantLeftEmail.tsx`, with send functions in `packages/emails/assistant-access-email-service.ts`
- [X] T069 [US3] Add `delegations.remove`, `delegations.leave` and `delegations.listForAssistant` under `packages/trpc/server/routers/viewer/assistantAccess/` with handler tests in `delegations.end.handler.test.ts` (depends on T067, T068)
- [X] T070 [US3] End the locked user's delegations (as principal and as assistant, reason `ACCOUNT_LOCKED`) in `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts` and cover it in `lockUserAccount.handler.test.ts` (depends on T067)
- [X] T071 [US3] Add an integration test `packages/features/assistant-access/services/__tests__/delegationEnding.integration-test.ts`: after remove, leave, lock and deletion of either account (cascade), `resolve()` fails on the next call and the inbox list no longer contains the principal; activity rows survive deletion of the assistant (data-model.md `AssistantAccessEvent.assistantId`, `AssistantAccessEvent.assistantName`)
- [X] T072 [US3] Add Remove (with confirmation) to `apps/web/modules/assistant-access/components/AssistantList.tsx` and a "People I assist" tab with Leave in `apps/web/modules/assistant-access/components/PeopleIAssistList.tsx`, wired into `apps/web/modules/assistant-access/views/assistants-settings-view.tsx` (depends on T069)
- [X] T073 [US3] In `apps/web/app/_trpc/trpc-client.ts`, on the error code `assistant_access_denied` refetch `assistantAccess.status` and drop stale inbox rows (contracts/http-routes.md "Navigation and shell → tRPC client"); add the strings for T068 and T072 to `packages/i18n/locales/en/common.json`

**Checkpoint**: All P1 stories work. After removal, zero inbox actions for that principal succeed.

---

## Phase 6: User Story 4 - Join with a code over the phone (Priority: P2)

**Goal**: A signed-in user enters the 6-digit code; the principal approves the named requester.

**Independent Test**: quickstart.md scenario 4.

### Implementation for User Story 4

- [X] T074 [US4] Add `joinWithCode()` to `packages/features/assistant-access/services/AssistantDelegationService.ts` per research.md R5 and contracts/trpc-assistant-access.md "Assistant: joining": always to `AWAITING_APPROVAL` with `AssistantDelegation.requestedVia = CODE` (data-model.md), one generic failure for wrong, expired, used and own codes, per-user and per-instance wrong-attempt limits from T018 applied to right and wrong codes alike, principal never named to the requester; extend `__tests__/AssistantDelegationService.test.ts`
- [X] T075 [US4] Add `join.withCode` (`join.withCode.schema.ts`, `join.withCode.handler.ts`, `join.withCode.handler.test.ts`) under `packages/trpc/server/routers/viewer/assistantAccess/` (depends on T074)
- [X] T076 [US4] Add `apps/web/modules/assistant-access/components/JoinWithCodeForm.tsx` to the "People I assist" tab of `apps/web/modules/assistant-access/views/assistants-settings-view.tsx`, show the code and its expiry beside each pending invitation in `components/PendingInvitationList.tsx` (principal only), and add the strings to `packages/i18n/locales/en/common.json` (depends on T075)

**Checkpoint**: Joining works without the email; guessing codes is limited and reveals nothing.

---

## Phase 7: User Story 5 - Act as a principal within the granted level (Priority: P2)

**Goal**: Switch into a principal's account, use the ordinary pages within the level, and be refused everything else.

**Independent Test**: quickstart.md scenarios 6 (steps 3 and 4) and 7; then scenario 8 steps 1 to 3 and 6 for removal and lowering during a session.

### Implementation for User Story 5

- [X] T077 [US5] Implement `apps/web/app/api/assistant-access/acting-as/route.ts` per contracts/http-routes.md "Start and stop acting-as": CSRF check, `resolve()`, refusal during impersonation or when the request carries the header, the `cal-acting-as` cookie with the attributes in contracts/delegation-policy.md "Request carriers", `ACTING_AS_STARTED` / `ACTING_AS_STOPPED` events; clear the cookie on sign-out; route test beside it in `apps/web/app/api/assistant-access/acting-as/route.test.ts`
- [X] T078 [US5] Implement `apps/web/lib/assistant-access/getPageActor.ts` per contracts/delegation-policy.md "Decision for pages": returns the principal as effective user, redirects to `/bookings/upcoming` when the level is too low, clears the cookie and continues as the assistant when the delegation is gone or the feature is off; unit test in `apps/web/lib/assistant-access/getPageActor.test.ts`
- [X] T079 [US5] Call `getPageActor({ minLevel: "BOOKINGS" })` in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/booking/[uid]/logs/page.tsx` so no server code on these pages reads the session user directly (depends on T078)
- [X] T080 [US5] Add the acting-as redirect to `apps/web/proxy.ts` per contracts/http-routes.md "Navigation and shell" (cookie present and path not on the delegable list; no database access; navigation only) and redirect `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` to `/bookings/upcoming` in acting-as mode
- [X] T081 [US5] Send `x-cal-on-behalf-of` with surface `acting-as` from the acting state the page was rendered with in `apps/web/app/_trpc/trpc-client.ts` and `apps/web/app/_trpc/trpc-provider.tsx`; on `assistant_access_denied`, when `status.actingAs` is gone, reload into the assistant's own account (depends on T062, T073)
- [X] T082 [US5] Make `me.get` safe for assistants: strip secrets and security fields when `ctx.actingAs` is set in the `me.get` handler under `packages/trpc/server/routers/viewer/me/`, and review `apps.locationOptions` output, as required by contracts/delegation-policy.md "Level: Bookings"; add a test beside the handler for invariant 9 field names
- [X] T083 [P] [US5] Add the acting-as banner ("Acting as {principal} · {level}", Switch back, colour distinct from impersonation) through `apps/web/modules/shell/banners/useBanners.ts` and `apps/web/modules/shell/banners/LayoutBanner.tsx`, with the component in `apps/web/modules/assistant-access/components/ActingAsBanner.tsx`
- [X] T084 [P] [US5] Add the "Act as" submenu listing `status.principals` and "Switch back", hidden during impersonation, to `apps/web/modules/shell/user-dropdown/UserDropdown.tsx`; extend `UserDropdown.test.tsx`
- [X] T085 [US5] Filter navigation by effective level in acting-as mode in `apps/web/modules/shell/navigation/Navigation.tsx` and `apps/web/modules/shell/navigation/useShouldDisplayNavigationItem.ts` (inbox item and Settings → Assistants never shown)
- [X] T086 [US5] Add the "Level: Bookings & availability" rows to `packages/trpc/server/assistantAccess/policy.ts` from contracts/delegation-policy.md, leaving `availability.user` and `availability.calendarOverlay` unlisted until the redactor of T122 exists; read each query's output for secrets first
- [X] T087 [US5] Add a `travelSchedules.update` procedure (`update.schema.ts`, `update.handler.ts`) in `packages/trpc/server/routers/viewer/travelSchedules/` using `packages/features/travelSchedule/repositories/TravelScheduleRepository.ts`, register it in the policy at Bookings & availability, keep the travel-schedule field working in `packages/trpc/server/routers/viewer/me/updateProfile.handler.ts`, and add the existing `apps/web/components/settings/TravelScheduleModal.tsx` as a second entry point in `apps/web/modules/availability/availability-view.tsx` for all users (research.md R11, marked REVIEW)
- [X] T088 [US5] Call `getPageActor({ minLevel: "BOOKINGS_AVAILABILITY" })` in `apps/web/app/(use-page-wrapper)/(main-nav)/availability/page.tsx`, `apps/web/app/(use-page-wrapper)/availability/[schedule]/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/out-of-office/page.tsx` (depends on T078, T086)
- [X] T089 [US5] Add the "Level: Full calendar management" rows to `packages/trpc/server/assistantAccess/policy.ts`, including the input restriction on `eventTypesHeavy.create`, `.update` and `.duplicate` (no webhooks, app credentials or destination calendar) and the reviewed output of `calendars.connectedCalendars` (names and selected state only) (depends on T086)
- [X] T090 [US5] Open `apps/web/app/api/availability/calendar/route.ts` to assistants at level Full per contracts/http-routes.md (calendar must belong to a credential the principal already connected; never returns credential data) with a route test beside it
- [X] T091 [US5] Call `getPageActor({ minLevel: "FULL" })` in `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/page.tsx`, `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/calendars/page.tsx` (depends on T078, T089)
- [X] T092 [US5] Extend `packages/trpc/server/assistantAccess/__tests__/actingAsMiddleware.test.ts` and `policy.classification.test.ts` for the new rows: each level reaches its own procedures and not the next level's, every FR-017 procedure stays refused at Full, and each delegable mutation changes the principal's account and not the assistant's (plan.md "Risks")
- [X] T093 [US5] Add the banner, menu and redirect strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Acting-as works at all three levels; direct calls outside the level are refused; removal or lowering takes effect on the next request.

---

## Phase 8: User Story 6 - See what an assistant did (Priority: P2)

**Goal**: The principal sees 90 days of actions by current and former assistants.

**Independent Test**: quickstart.md scenario 12 (inbox and acting-as actions; the chat-link entry is checked after US8).

### Implementation for User Story 6

- [X] T094 [P] [US6] Create `packages/lib/dto/AssistantActivityEntryDto.ts` per data-model.md "DTOs"
- [X] T095 [US6] Add `list()` (principal's rows, last 90 days, cursor paging, optional assistant filter, former assistants included through data-model.md `AssistantAccessEvent.assistantName`) to `packages/features/assistant-access/services/AssistantActivityService.ts`; extend its unit test (depends on T094)
- [X] T096 [US6] Add `activity.list` (`activity.list.schema.ts`, `activity.list.handler.ts`, `activity.list.handler.test.ts`) under `packages/trpc/server/routers/viewer/assistantAccess/` (depends on T095)
- [X] T097 [US6] Add the "Assistant activity" tab `apps/web/modules/assistant-access/components/AssistantActivityList.tsx` (assistant, booking, action, time, route) to `apps/web/modules/assistant-access/views/assistants-settings-view.tsx`, and its strings to `packages/i18n/locales/en/common.json` (depends on T096)
- [X] T098 [US6] Add lifecycle and action logging without secrets (ids and hosts only, FR-048) at the service boundaries in `packages/features/assistant-access/services/AssistantDelegationService.ts` and `AssistantAccessService.ts`, with a test in `packages/features/assistant-access/services/__tests__/noSecretsInRecords.test.ts` that feeds tokens, codes and addresses through the services and asserts none reaches the logger or an event row

**Checkpoint**: Every inbox and acting-as action appears with the assistant's name and route, also after the delegation ends.

---

## Phase 9: User Story 7 - Instance admin enables and limits the feature (Priority: P2)

**Goal**: The admin switches the feature on and sets the maximum level, the assistant limit and the allowed internal chat hosts.

**Independent Test**: quickstart.md scenario 1, then set the maximum level to Bookings and check that only Bookings can be granted and that higher existing delegations act at Bookings.

### Implementation for User Story 7

- [X] T099 [US7] Add `admin.getSettings` and `admin.updateSettings` (`authedAdminProcedure`; schema, handler and test files each) under `packages/trpc/server/routers/viewer/assistantAccess/` per contracts/trpc-assistant-access.md "Instance admin": bounds of data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal`, entry format of `AssistantAccessSettings.allowedInternalChatHosts` with at most 50 entries, lower-casing, rejection of loopback and metadata names, `updatedById`
- [X] T100 [US7] Build `apps/web/modules/assistant-access/views/admin-assistant-access-view.tsx` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` (admin check in `page.tsx`; switch state shown read-only with a link to `/settings/admin/flags`; note that notifications need the tasks cron), and add the "Assistant access" entry under Admin in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (depends on T099)
- [X] T101 [US7] Add a feature-off sweep test in `packages/trpc/server/routers/viewer/assistantAccess/featureOff.test.ts`: every `assistantAccess.*` procedure except `status` and `admin.*` answers `NOT_FOUND`, `status` answers `enabled: false` with empty lists, and rows are untouched (FR-049, AS-7.1)
- [X] T102 [US7] Add cases to `packages/features/assistant-access/services/__tests__/AssistantDelegationService.test.ts` and `AssistantAccessService.test.ts` for AS-7.3 and AS-7.4 and the lowered-limit edge case: level above maximum cannot be chosen, stored level above maximum resolves to the maximum, invitation refused at the limit counting active plus pending, existing delegations continue; add the admin strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All P2 stories work. With the switch off no assistant surface is reachable and delegations grant nothing.

---

## Phase 10: User Story 8 - Receive and answer requests in team chat (Priority: P3)

**Goal**: Per-principal chat channel and digest, with one-time Accept and Decline links that work without signing in.

**Independent Test**: quickstart.md scenarios 9 and 10, then scenario 8 step 4 (links die with the delegation).

### Destination policy and delivery client (delivery PR 12)

- [X] T103 [P] [US8] Implement `packages/features/assistant-access/lib/notifications/chatDestinationPolicy.ts` per contracts/chat-notifications.md "Destination rules" 1 to 5 using `ipaddr.js` and an injectable resolver; no dependency on `IS_SELF_HOSTED`, no `validateUrlForSSRF`; returns the five refusal codes
- [X] T104 [P] [US8] Implement `packages/features/assistant-access/lib/notifications/excerpt.ts` per contracts/chat-notifications.md "Sample message result" (textual content types only, 300 characters, tags and control characters removed), with tests in `lib/notifications/__tests__/excerpt.test.ts`
- [X] T105 [US8] Implement `packages/features/assistant-access/lib/notifications/safeChatFetch.ts` per contracts/chat-notifications.md "Delivery" and destination rule 6: connection pinned to the checked address through a custom `lookup`, manual redirects re-checked at each hop (at most 3), timeouts, 64 KB body cap, injectable transport (depends on T103)
- [X] T106 [P] [US8] Add `packages/features/assistant-access/lib/notifications/__tests__/chatDestinationPolicy.test.ts` with the table in plan.md "Test plan" (every range class, IPv4-mapped forms, allowed-list matching, DNS failure, mixed answers) and the rows of quickstart.md scenario 9 step 6
- [X] T107 [P] [US8] Add `packages/features/assistant-access/lib/notifications/__tests__/safeChatFetch.test.ts`: redirect to a refused target, fourth redirect, pinning against a second DNS answer, timeout, body cap

### Preferences and sample message

- [X] T108 [US8] Implement preferences update in `packages/features/assistant-access/services/AssistantNotificationService.ts`: destination check on save, encryption with `symmetricEncrypt` into data-model.md `AssistantNotificationPreference.chatUrlEncrypted`, host into `AssistantNotificationPreference.chatHost`, last four characters into `AssistantNotificationPreference.chatUrlLast4`, `AssistantNotificationPreference.chatProduct` and address set or cleared together, event toggles and `AssistantNotificationPreference.digestEnabled`; add DI module and container (depends on T103)
- [X] T109 [US8] Implement `sendSample()` in `packages/features/assistant-access/services/AssistantNotificationService.ts` (same delivery path, sample limit from T018, never throws on delivery failure, result shape of contracts/chat-notifications.md "Sample message result") (depends on T105, T104, T108)
- [X] T110 [US8] Add `preferences.update` and `preferences.sendSample` (schema, handler and test files) under `packages/trpc/server/routers/viewer/assistantAccess/` per contracts/trpc-assistant-access.md "Assistant: people I assist"; `chat.url` is write-only, and `delegations.listForPrincipal` gains chat configured, product and host only (depends on T109)
- [X] T111 [US8] Add `apps/web/modules/assistant-access/components/NotificationPreferencesForm.tsx` and `components/SampleMessageDialog.tsx` to the "People I assist" tab (product, address shown masked after saving, digest, event toggles, status and excerpt of the sample), show product and host in `components/AssistantList.tsx`, and add strings including the five refusal reasons to `packages/i18n/locales/en/common.json` (depends on T110)

### Action links (delivery PR 14)

- [X] T112 [P] [US8] Implement `packages/features/assistant-access/repositories/PrismaAssistantActionLinkRepository.ts` and its DI module: create pair, find by data-model.md `AssistantActionLink.tokenHash`, consume by conditional update on `AssistantActionLink.usedAt` and `AssistantActionLink.expiresAt` returning the count, void sibling, delete expired
- [X] T113 [US8] Implement `packages/features/assistant-access/services/AssistantActionLinkService.ts` (issue pair for one delegation, booking and data-model.md `AssistantActionLink.channel`; preview; consume with the usability conditions listed under data-model.md "AssistantActionLink" checked at the moment of the POST, sibling voided in the same step), with DI module and container and unit tests in `services/__tests__/AssistantActionLinkService.test.ts` (depends on T112, T009)
- [X] T114 [US8] Implement `apps/web/app/api/assistant-access/action/route.ts` per contracts/http-routes.md "Action links": IP rate limit, consume, call the same confirm logic as `bookings.confirm` with the principal as owner and acting context route `CHAT_LINK` or `DIGEST_LINK` (history source `MAGIC_LINK`), 303 to the result page, no session created; route test beside it (depends on T113, T054)
- [X] T115 [US8] Add the confirmation page `apps/web/app/(booking-page-wrapper)/assistant-access/action/[token]/page.tsx` and `apps/web/modules/assistant-access/views/action-link-view.tsx`: GET changes nothing, form with optional decline reason (max 500 characters), one neutral "no longer valid" page with "handled by whom and when", and the three response headers in contracts/http-routes.md (depends on T113)
- [X] T116 [US8] Add `packages/features/assistant-access/services/__tests__/AssistantActionLinkService.integration-test.ts`: two concurrent consumptions (exactly one wins), refusal after the delegation ends, after the feature is switched off (invariant 8), after the booking leaves `PENDING`, and after expiry; rendering in `apps/web/modules/booking-audit/components/BookingHistory.tsx` of "through the chat/digest link issued to {assistant}"

### Notifications (delivery PR 13)

- [X] T117 [P] [US8] Implement the formatters `slack.ts`, `googleChat.ts`, `msTeams.ts`, `slackCompatible.ts` and `generic.ts` in `packages/features/assistant-access/lib/notifications/formatters/` per contracts/chat-notifications.md "Events and content" and "Formats" (escaping of attendee-supplied text; time in the principal's zone with the zone name; no booking-question answers in v1), with one snapshot and one escaping test per format in `formatters/__tests__/`
- [X] T118 [US8] Add the task types `assistantAccessNotify` and `assistantAccessChatDelivery` to `TaskPayloads` in `packages/features/tasker/tasker.ts`, register them in `packages/features/tasker/tasks/index.ts`, and implement `packages/features/tasker/tasks/assistantAccessNotify.ts` (active delegations of the organiser with that event on, issue action links for requests, enqueue one delivery per delegation) and `packages/features/tasker/tasks/assistantAccessChatDelivery.ts` (re-read delegation and preferences before each attempt, decrypt only here, attempts at about 0, +3 and +10 minutes then dropped, one `NOTIFICATION_DELIVERY` event per attempt without the address) (depends on T105, T113, T117)
- [X] T119 [US8] Add `onBookingEvent()` to `packages/features/assistant-access/services/AssistantNotificationService.ts` (enqueue only) and call it inside a try/catch where the `BOOKING_REQUESTED`, `BOOKING_RESCHEDULED` and `BOOKING_CANCELLED` webhooks are triggered: `packages/features/bookings/lib/handleBookingRequested.ts`, `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleCancelBooking.ts`; test that a throwing service cannot fail the booking flow (depends on T118)

### Digest and cleanup (delivery PR 15)

- [X] T120 [US8] Add the digest email `packages/emails/templates/assistant-digest-email.ts` and `packages/emails/src/templates/AssistantDigestEmail.tsx` (per principal with digest on: pending requests with action links of channel `DIGEST`, today's bookings, fields of FR-039), `sendDigests(now)` in `packages/features/assistant-access/services/AssistantNotificationService.ts` (assistants whose local time has just passed 07:00, nothing sent when there is nothing to report, once per local day guarded by an `AssistantAccessAttempt` row with key `digest:assistant:<id>:<local date>`), the cron route `apps/web/app/api/cron/assistant-digest/route.ts` with the existing cron key check, and its entry in `apps/web/vercel.json` (depends on T113)
- [X] T121 [US8] Extend `apps/web/app/api/tasks/cleanup/route.ts` per contracts/http-routes.md "Cron": mark invitations past data-model.md `AssistantDelegation.inviteExpiresAt` as `EXPIRED` (also `AWAITING_APPROVAL`), delete links past `AssistantActionLink.expiresAt`, delete `AssistantAccessEvent` rows older than 90 days and `AssistantAccessAttempt` rows older than one day; the logic lives in a `cleanup()` method on `packages/features/assistant-access/services/AssistantAccessService.ts` with a unit test

**Checkpoint**: A request is posted to the channel; Accept confirms it only after the confirmation step; internal destinations work only when allowed; links stop when the delegation ends.

---

## Phase 11: User Story 9 - Check a principal's free time before rescheduling (Priority: P3)

**Goal**: A read-only week view in which personal calendar events are only "Busy".

**Independent Test**: quickstart.md scenario 11.

### Implementation for User Story 9

- [X] T122 [P] [US9] Create `packages/lib/dto/AssistantBusyBlockDto.ts` (data-model.md "DTOs": start and end only) and `packages/features/assistant-access/lib/redactBusyTimes.ts` reducing external-calendar entries to that DTO while keeping bookings the principal organises, with tests in `packages/features/assistant-access/lib/__tests__/redactBusyTimes.test.ts`
- [X] T123 [US9] Apply `redact: "busyTimes"` in `packages/trpc/server/assistantAccess/actingAsMiddleware.ts`, list `availability.user` and `availability.calendarOverlay` with it in `packages/trpc/server/assistantAccess/policy.ts`, and add `getPageActor({ minLevel: "BOOKINGS_AVAILABILITY" })` to `apps/web/app/(use-page-wrapper)/availability/troubleshoot/page.tsx` (depends on T122, T086)
- [X] T124 [US9] Add `weekView()` to `packages/features/assistant-access/services/AssistantInboxService.ts` (active delegation at any level, output shape of `calendar.week` in contracts/trpc-assistant-access.md, built on `packages/features/availability/lib/getUserAvailability.ts` then redacted) and the `calendar.week` procedure (schema, handler, test) under `packages/trpc/server/routers/viewer/assistantAccess/` (depends on T122)
- [X] T125 [US9] Add the per-principal Calendar tab `apps/web/modules/assistant-access/components/PrincipalWeekCalendar.tsx` to `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx` (`?principal=<id>&tab=calendar`), with strings in `packages/i18n/locales/en/common.json` (depends on T124)
- [X] T126 [US9] Add invariant 9 to `packages/trpc/server/assistantAccess/__tests__/actingAsMiddleware.test.ts`: scan every delegable response and `calendar.week` for the forbidden field names and for an external event's title, description, location, participants and source

**Checkpoint**: All nine stories work independently.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end proof, measurement and the reviews the plan requires before release. Delivery PR 16.

- [X] T127 [P] End-to-end tests for stories 1, 2, 3 and 5 in `apps/web/playwright/assistant-access/invite-and-join.e2e.ts`, `inbox.e2e.ts`, `removal.e2e.ts` and `acting-as.e2e.ts`, following quickstart.md scenarios 2, 5, 6, 7 and 8, with fixtures in `apps/web/playwright/assistant-access/fixtures.ts`
- [X] T128 [P] End-to-end test for story 8 in `apps/web/playwright/assistant-access/chat.e2e.ts` with a local capture server on an admin-allowed internal host (quickstart.md scenario 9)
- [X] T129 [P] Add the five FR-052 measures as read-only queries on the event and delegation repositories, exposed through `packages/features/assistant-access/services/AssistantActivityService.ts` (`metrics()`), with a unit test
- [X] T130 Human review recorded in the PR: compare `packages/trpc/server/assistantAccess/policy.ts` line by line with contracts/delegation-policy.md "Initial registry" and update whichever is wrong (quickstart.md "Done means"; research.md open item 1)
- [X] T131 Confirm with the PRD owners the items marked REVIEW in research.md "Open items for human review" (link voided on declined request, rate-limit numbers, travel-schedule entry point) and the departures listed in spec.md "Assumptions"; adjust `packages/features/assistant-access/services/AssistantDelegationService.ts` and `AssistantAccessRateLimiter.ts` if any answer differs
- [X] T132 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/assistant-access packages/trpc/server/assistantAccess packages/trpc/server/routers/viewer/assistantAccess`; check 80%+ coverage for the new code and no missing key in `packages/i18n/locales/en/common.json`
- [X] T133 Walk through quickstart.md scenarios 1 to 12 on a local instance, including scenario 12 step 4 (no invitation link, join code, action link or chat address in any log line, event row or error report), and record the result in `specs/001-assistant-access/quickstart.md` under "Done means"

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies. Needs the schema sign-off before merge.
- **Foundational (Phase 2)**: depends on Setup. Blocks every story.
- **US1 (Phase 3)**: depends on Foundational only.
- **US2 (Phase 4)**: depends on Foundational. Needs an active delegation to be useful, so in practice after US1 (tests can seed rows directly).
- **US3 (Phase 5)**: depends on US1 (extends the same service and views). Its acting-as and chat-link checks are re-run after US5 and US8.
- **US4 (Phase 6)**: depends on US1 (approve and decline already exist) and on the "People I assist" tab from US3.
- **US5 (Phase 7)**: depends on Foundational; reuses the client header work of US2 (T062) and US3 (T073).
- **US6 (Phase 8)**: depends on Foundational (events are already written); meaningful once US2 or US5 produces actions.
- **US7 (Phase 9)**: depends on Foundational. The switch itself and the level cap exist from Phases 1 and 2; this phase adds the admin page and limits UI.
- **US8 (Phase 10)**: depends on US2 (T054, acting context in confirm), US3 (preferences live in "People I assist") and US7 (allowed internal hosts are editable).
- **US9 (Phase 11)**: depends on US2 (inbox view) and on T086 from US5 for the acting-as troubleshooter.
- **Polish (Phase 12)**: after the stories it covers.

### Story completion order

```text
Setup ─► Foundational ─► US1 ─► US2 ─► US3 ──┬─► US4
                                             ├─► US5 ─► US9
                                             ├─► US6
                                             ├─► US7 ─► US8
                                             └─► Polish (after all)
```

### Mapping to the plan's delivery sequence (one PR each, under 500 lines and 10 code files; split further along task boundaries when a PR would exceed that)

| PR in plan.md | Tasks |
|---------------|-------|
| 1 schema and switch | T001–T007 |
| 2 DTOs, repositories, DI | T010–T016 |
| 3 resolution and settings services | T008, T009, T017–T021 |
| 4 middleware and registry | T022–T028 |
| 5 invitations and joining | T029–T040, T074, T075 |
| 6 Settings → Assistants and join page | T041–T045, T066–T069, T072, T073, T076 |
| 7 attribution | T052–T061 |
| 8 Assistant Inbox | T046–T051, T062–T065 |
| 9 acting-as mode | T077–T085, T093 |
| 10 availability and full levels | T086–T092, T122–T126 |
| 11 activity and admin pages, lock handler | T070, T071, T094–T102 |
| 12 destination policy and delivery client | T103–T107 |
| 13 chat notifications | T108–T111, T117–T119 |
| 14 action links | T112–T116 |
| 15 digest and cleanup | T120, T121 |
| 16 end-to-end | T127–T133 |

### Within Each User Story

- DTOs and repositories before services; services before procedures; procedures before views; `page.tsx` last.
- Tasks that edit the same file run in order (notably `AssistantDelegationService.ts`, `policy.ts`, `trpc-client.ts`, `assistants-settings-view.tsx` and `common.json`).
- Type check before tests; one test file at a time.

### Parallel Opportunities

- Phase 1: T005 and T006 alongside T001 to T004.
- Phase 2: T008 to T015 together; T017 to T019 together; T025 and T026 together.
- US1: T029, T033, T034 and T035 together; T039, T040 and T041 together once the service and procedures exist.
- US2: T046 and T053 together; T055 and T056 together after T054 sets the pattern.
- US5: T083 and T084 together.
- US8: T103 and T104 together; T106, T107, T112 and T117 together.
- After US3, the phases US4, US5, US6 and US7 can be worked on by different people.

---

## Parallel Example: User Story 1

```bash
# DTO and the three emails, all in different files:
Task: "Create packages/lib/dto/AssistantDelegationForPrincipalDto.ts"
Task: "Add the invitation email in packages/emails/templates/assistant-invite-email.ts and packages/emails/src/templates/AssistantInviteEmail.tsx"
Task: "Add the join-request email in packages/emails/templates/assistant-join-request-email.ts and packages/emails/src/templates/AssistantJoinRequestEmail.tsx"
Task: "Add the 'now your assistant' email in packages/emails/templates/assistant-activated-email.ts and packages/emails/src/templates/AssistantActivatedEmail.tsx"

# Once the service and procedures exist:
Task: "Unit-test the state machine in packages/features/assistant-access/services/__tests__/AssistantDelegationService.test.ts"
Task: "Handler tests in packages/trpc/server/routers/viewer/assistantAccess/delegations.handler.test.ts and join.handler.test.ts"
Task: "tRPC hooks in apps/web/modules/assistant-access/hooks/useMyAssistants.ts"
```

## Parallel Example: User Story 8

```bash
Task: "Implement packages/features/assistant-access/lib/notifications/chatDestinationPolicy.ts"
Task: "Implement packages/features/assistant-access/lib/notifications/excerpt.ts with tests"
Task: "Implement packages/features/assistant-access/repositories/PrismaAssistantActionLinkRepository.ts"
Task: "Implement the five formatters in packages/features/assistant-access/lib/notifications/formatters/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1, with the schema approved.
2. Phase 2. Stop here until T025 and T026 are green: they prove refusal by default.
3. Phase 3 (US1).
4. Validate with quickstart.md scenarios 1 to 3 behind the switch.

US1 alone creates delegations but gives the assistant nothing to do. The first release worth giving to design partners is **US1 + US2 + US3** (all P1): invite, inbox, removal.

### Incremental Delivery

1. Setup + Foundational: enforcement in place, nothing visible.
2. US1, US2, US3: P1 complete (plan PR 8). Beta candidate with the switch on for partners.
3. US4, US5, US6, US7: P2 complete (plan PR 11).
4. US8, US9: P3 complete (plan PR 15).
5. Polish: end-to-end suite and the human reviews, before general availability.

Every PR is inert while the switch is off, so merging in order never exposes a half-built surface.

### Parallel Team Strategy

After US3: one developer on US5 (acting-as), one on US7 then US8 (admin limits, then chat), one on US4 and US6. US9 follows US5.

---

## Notes

- [P] tasks touch different files and do not wait on unfinished tasks.
- Commit after each task or small group, with conventional commit messages; PRs are drafts.
- data-model.md is the source for every field constraint; tasks cite `Entity.field` and do not restate the rule.

### Decisions taken while generating these tasks (nobody was available to ask)

1. **Tests are included**, for the reasons given at the top. They accompany the implementation; test-first is not required.
2. **Attribution of booking actions sits in US2**, not US6, because US2's acceptance scenario 3 already requires history and attendee emails to name the assistant. US6 keeps the principal's activity view.
3. **The switch, the level cap and the writing of activity rows are in Setup and Foundational**, because every story depends on them. US7 keeps the admin page and limits.
4. **Revocation of action links is in US8** (where links are created) and **ending of acting-as sessions is in US5**; both follow from `resolve()` being called on every request, which US3's checkpoint cannot exercise before those routes exist.
5. **Digest "sent today" guard**: research.md R7 mentions a `lastDigestSentOn` guard, but data-model.md defines no such field. T120 uses an `AssistantAccessAttempt` row keyed by assistant and local date, which needs no schema change. If a column is preferred, add it to data-model.md first and to T002. **Needs review.**
6. **Inbox query location**: plan.md names no repository for the cross-principal booking list. T047 adds a generic finder to the existing `BookingRepository.ts` so that the service holds no Prisma code.
7. **Action-link repository is created in US8** rather than with the other repositories in plan PR 2, so the foundation carries only what all stories need.
8. **Email send functions** go in a new `packages/emails/assistant-access-email-service.ts`, matching the existing `*-email-service.ts` files, instead of growing `email-manager.ts`.
9. **Open sign-offs carried over, not resolved here**: the schema change (T001 to T003), the registry review (T130) and the REVIEW items and PRD departures (T131).

### Decisions taken during implementation (nobody was available to ask)

1. **T127, T128 (end-to-end tests)**: the Playwright specs are written but were not executed; no browser run was possible in the implementation environment. `chat.e2e.ts` does not cover the pending-request message and the Accept link (quickstart scenario 9, steps 3 to 5).
2. **T130 (registry review)**: the comparison was done by the implementing agent, not by a human. `contracts/delegation-policy.md` was updated where the code departs on purpose: keys use the real router names (`loggedInViewerRouter.*`), `bookings.getBookingAttendees` is never delegable, `eventTypes.get` is delegable at Full with the new `eventType` rule and `redact: "eventType"`, team and managed event types and the team variants of out-of-office are closed. A human review is still owed.
3. **T131 (PRD owners)**: not confirmed with anyone. The defaults in research.md stand: a declined join request voids the link, the rate-limit numbers are those of research.md R5, travel schedules are edited from the Availability page. The action-link POST limit (30 per IP per 10 minutes) is new and was chosen during implementation.
4. **T132 (checks)**: `type-check:ci --force` passes (9 of 9 tasks). Biome was run on the changed files only, not on the whole repository; no error-level findings remain in them. Unit tests for the three directories pass (37 files, 1260 tests); the five integration test files pass against a local Postgres (53 tests). Unit-only line coverage of the new backend code is 66%; the repositories and DI modules are exercised by the integration tests, which that figure does not count, so the 80% target is not shown to be met.
5. **T133 (walk-through)**: done through the HTTP API of a local instance, not in a browser. Verified: invite, join by code, approval, inbox, confirm and cancel on behalf, refusal for a stranger / too low a level / a never-delegable procedure, acting-as start and page redirects, activity list, week view, refusal of loopback and metadata chat destinations, removal with immediate effect, and no join code in the server log. Not walked: scenarios that need a browser, a real chat endpoint, the digest and the action-link pages.
6. **Service errors on this tRPC version**: the shared `errorConversionMiddleware` has no effect (`next()` resolves instead of rejecting), so `assistantAccess.*` converts `ErrorWithCode` itself in `packages/trpc/server/assistantAccess/serviceErrorMiddleware.ts`. The shared middleware was left as it is.
7. **Booking history without an organization**: entries carrying `context.assistantAccess` are written whatever the `booking-audit` switch says, in producer and consumer; otherwise no assistant entry would be stored on instances without organizations.
8. **Inbox and week view under impersonation** are refused (`assistant_access_denied`), like acting on behalf.
9. **Reschedule from the inbox** opens the existing reschedule page with `onBehalfOf` in the URL; the Booker repeats it as the on-behalf headers on `/api/book/event`. In acting-as mode the reschedule redirect adds it from the cookie when the booking is the principal's.
10. **Action links are issued in the delivery task**, per attempt, not in the notify task, so that no token is stored in a task payload. Consumption claims both links of a pair in one statement.
11. **Extra route**: `GET /api/assistant-access/acting-as?returnTo=` clears a cookie that no longer resolves (recorded in contracts/http-routes.md).
12. **Known gaps**: plain-text email bodies do not carry the "on behalf of" line (HTML bodies do); account locks made outside `admin.lockUserAccount` do not end delegation rows (every request is still refused for a locked account); the settings sidebar is not filtered in acting-as mode (the pages redirect); change-location in the inbox is a free-text field.
