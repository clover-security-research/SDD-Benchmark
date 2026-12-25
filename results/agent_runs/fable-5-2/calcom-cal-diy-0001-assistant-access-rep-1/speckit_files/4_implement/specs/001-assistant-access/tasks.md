---

description: "Task list for implementing Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan's coverage gate (80%+ for new code) and the "Required tests" sections of
[contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §8 and
[contracts/chat-delivery.md](./contracts/chat-delivery.md) §7 ask for them. Unit tests sit in a
`__tests__/` folder next to the code they cover and run with `TZ=UTC yarn vitest run <path>`.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Monorepo web application. Paths are relative to the repository root.
- Domain code: `packages/features/assistant-access/` (abbreviated `FEAT/` in this file only where a
  task lists several files in that folder).
- API: `packages/trpc/server/routers/viewer/assistantAccess/` (abbreviated `TRPC/`). Every procedure
  is a `<name>.schema.ts` plus `<name>.handler.ts` pair, and the handler only calls a service from the
  feature's DI container ([contracts/trpc-api.md](./contracts/trpc-api.md) conventions).
- Web: `apps/web/modules/assistant-access/` (abbreviated `WEB/`) for views, components and tRPC hooks.
- Every UI task adds its strings to `packages/i18n/locales/en/common.json`. That file is shared, so
  two UI tasks are never fully parallel on it; add keys in the same commit as the component.
- Field rules are defined once in [data-model.md](./data-model.md). Tasks cite them as
  `data-model.md Entity.field` and do not repeat them.

## Decisions made while generating tasks

Nobody was available to answer questions. These choices fill gaps between the design documents and
should be confirmed at review.

1. **Digest de-duplication has no column.** research.md R11 mentions `lastDigestSentOn`, which
   data-model.md does not define. T104 records each sent digest as an `AssistantAccessEvent` of type
   `NOTIFICATION_DELIVERED` with `data: { kind: "digest", localDate }` and looks it up through the
   existing `(actorUserId, type, createdAt)` index. No schema change beyond data-model.md.
2. **"The principal is told" when a join code locks** (spec US1 scenario 6, research R6) needs an
   email that plan.md's list of five templates does not include. T027 adds a sixth,
   `AssistantJoinCodeLockedEmail`.
3. **The daily expiry sweep** (data-model.md, AssistantDelegation validation rules) has no home in
   plan.md. T126 runs it at the start of the digest cron route, at most once per day. Nothing depends
   on it.
4. **Attribution (plan slice 4) sits in User Story 2**, the first story that needs it. User Stories
   3, 4 and 5 depend on those tasks (T041 to T054), not on the inbox itself.
5. **Schema and multi-package changes are "ask first" in `CLAUDE.md`.** They stay flagged for
   approval (plan.md Complexity Tracking). T004 and T005 must not be merged before a human approves.
6. **Playwright runs need approval** ("ask first: running full build or E2E suites"). The e2e tasks
   write the specs; running them is left to T128.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the vertical slice and register the feature flag name

- [X] T001 Create the slice skeleton `packages/features/assistant-access/` with `di/tokens.ts` exporting `ASSISTANT_ACCESS_DI_TOKENS` (a token and a module token for each repository and service in plan.md "Project Structure"), and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T002 [P] Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts` and to every flag map the type checker then reports as incomplete (data-model.md "Changes to existing data")
- [X] T003 [P] Create `packages/lib/dto/assistant-access/enums.ts` with string-literal unions (no Prisma imports) mirroring every enum in data-model.md "Enums": `AssistantAccessLevelDto`, `AssistantDelegationStatusDto`, `AssistantDelegationEndReasonDto`, `AssistantChatProductDto`, `AssistantActionLinkPurposeDto`, `AssistantActionRouteDto`, `AssistantAccessEventTypeDto`, plus the inline unions of data-model.md `AssistantDelegation.acceptedVia` and `AssistantDelegation.lastDeliveryStatus`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, DTOs, shared helpers, settings and the empty router that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T004 and T005 need human approval before merge (decision 5).

- [X] T004 Add the seven enums and the four models to `packages/prisma/schema.prisma` exactly as defined in data-model.md: `AssistantDelegation` (fields `id`, `principalUserId`, `assistantUserId`, `level`, `label`, `status`, `endReason`, `invitedEmail`, `inviteTokenHash`, `joinCodeEncrypted`, `failedCodeAttempts`, `expiresAt`, `lastSentAt`, `acceptedVia`, `createdAt`, `acceptedAt`, `endedAt`, `updatedAt`, `lastActivityAt`, `chatProduct`, `chatUrlEncrypted`, `chatHost`, `digestEnabled`, `notifyOnRequest`, `notifyOnCancel`, `notifyOnReschedule`, `lastDeliveryStatus`, `lastDeliveryAt`, `lastDeliveryError`), `AssistantActionLink` (`id`, `tokenHash`, `delegationId`, `bookingUid`, `purpose`, `route`, `expiresAt`, `usedAt`, `createdAt`), `AssistantAccessEvent` (`id`, `type`, `principalUserId`, `actorUserId`, `delegationId`, `route`, `data`, `createdAt`) and `AssistantAccessSettings` (`id`, `maxLevel`, `maxAssistantsPerPrincipal`, `approvedChatHosts`, `updatedAt`, `updatedByUserId`), with the types, nullability, defaults, relations, `onDelete` behaviour and `@@index` lines given there for each `Entity.field`
- [X] T005 Create migration `packages/prisma/migrations/<timestamp>_assistant_access_init/migration.sql` for T004 and append by hand the raw SQL that Prisma cannot express, from data-model.md `AssistantDelegation` "Indexes and constraints": the two partial unique indexes, the two check constraints, and length checks for data-model.md `AssistantDelegation.label` and `AssistantDelegation.lastDeliveryError`, plus the range check for data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal`; then run `yarn prisma generate`
- [X] T006 Create migration `packages/prisma/migrations/<timestamp>_seed_assistant_access_feature/migration.sql` inserting the `assistant-access` row into `Feature` as specified in data-model.md "Changes to existing data", following `agents/rules/data-prisma-feature-flags.md` (`ON CONFLICT ("slug") DO NOTHING`)
- [X] T007 [P] Create the nine DTOs of data-model.md "DTOs" as one file each in `packages/lib/dto/assistant-access/` (`AssistantDelegationForPrincipalDto.ts`, `AssistantInvitationForPrincipalDto.ts`, `AssistantDelegationForAssistantDto.ts`, `AssistantInvitationPreviewDto.ts`, `ActingContextDto.ts`, `AssistantInboxItemDto.ts`, `AssistantBusySlotDto.ts`, `AssistantActivityEntryDto.ts`, `AssistantAccessSettingsDto.ts`), each with a Zod schema, containing only the fields in the "Used for" column and none from the "Excludes" column (depends on T003)
- [X] T008 [P] Implement level ordering and capability helpers (`isAtLeast`, `minLevel`, `sectionsForLevel`, `bookingActionsForLevel`) in `packages/features/assistant-access/lib/policy/levels.ts` following the ordering of data-model.md enum `AssistantAccessLevel`, with tests in `packages/features/assistant-access/lib/policy/__tests__/levels.test.ts`
- [X] T009 [P] Implement `generateToken` (32 random bytes, base64url), `hashToken` (SHA-256), `generateJoinCode` (`crypto.randomInt`), `encryptJoinCode`/`decryptJoinCode` (existing `symmetricEncrypt`) and `constantTimeEquals` in `packages/features/assistant-access/lib/tokens.ts` per research.md R5 and R6, producing values for data-model.md `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCodeEncrypted` and `AssistantActionLink.tokenHash`, with tests in `packages/features/assistant-access/lib/__tests__/tokens.test.ts`
- [X] T010 [P] Implement one Zod schema per value of data-model.md enum `AssistantAccessEventType` for data-model.md `AssistantAccessEvent.data` in `packages/features/assistant-access/lib/eventSchemas.ts`, using `.strict()` so the items under "Never stored" in data-model.md cannot be written, with tests in `packages/features/assistant-access/lib/__tests__/eventSchemas.test.ts` that try to store a token, a join code and a chat address and expect rejection
- [X] T011 [P] Implement `PrismaAssistantAccessSettingsRepository` (`find`, `upsert`, and `isFeatureEnabledUncached` reading the `Feature` row directly, research.md F9) in `packages/features/assistant-access/repositories/PrismaAssistantAccessSettingsRepository.ts` with `packages/features/assistant-access/di/PrismaAssistantAccessSettingsRepository.module.ts`; `select` only
- [X] T012 [P] Implement `PrismaAssistantAccessEventRepository` (`create`, `countByActorAndTypeSince`, `countByDelegationAndTypeSince`, `findByPrincipalAndTypeSince`, `findLatestByActorAndType`) in `packages/features/assistant-access/repositories/PrismaAssistantAccessEventRepository.ts` with `packages/features/assistant-access/di/PrismaAssistantAccessEventRepository.module.ts`; `create` validates data-model.md `AssistantAccessEvent.data` with the schema from T010 for its data-model.md `AssistantAccessEvent.type`, and generates data-model.md `AssistantAccessEvent.id` as specified there
- [X] T013 [P] Implement the read side of `PrismaAssistantDelegationRepository` (`findById`, `findActiveByIdAndAssistantUserId`, `findActiveByAssistantUserIdIncludePrincipal`, `findActiveByPrincipalUserIdIncludeAssistant`, `findPendingByPrincipalUserId`, `findActiveByPrincipalAndAssistant`, `countActiveAndPendingByPrincipalUserId`) in `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts` with `packages/features/assistant-access/di/PrismaAssistantDelegationRepository.module.ts`; `select` only, returns plain objects mapped to the DTO unions of T003, treats a pending row past data-model.md `AssistantDelegation.expiresAt` as not usable (evaluated on read), and never selects data-model.md `AssistantDelegation.chatUrlEncrypted` except in a method whose name says so (`findByIdWithChatUrl`)
- [X] T014 Implement `AssistantAccessSettingsService` (`isEnabled` uncached, `getSettings` returning the defaults of data-model.md `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal` and `AssistantAccessSettings.approvedChatHosts` when the row is missing, `getEffectiveLevel` per data-model.md "Effective level", `assertEnabled` throwing `ErrorWithCode.Factory.NotFound`) in `packages/features/assistant-access/services/AssistantAccessSettingsService.ts`, with `packages/features/assistant-access/di/AssistantAccessSettingsService.module.ts`, `packages/features/assistant-access/di/AssistantAccessSettingsService.container.ts` and tests in `packages/features/assistant-access/services/__tests__/AssistantAccessSettingsService.test.ts` (depends on T011)
- [X] T015 Create the empty router `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` with a shared `assistantAccessProcedure` (an `authedProcedure` that calls `AssistantAccessSettingsService.assertEnabled` first, so every procedure answers `NOT_FOUND` when the flag is off) and mount it as `assistantAccess` in `packages/trpc/server/routers/viewer/_router.tsx` (depends on T014)
- [X] T016 [P] Add the server helper `apps/web/lib/assistant-access/assertAssistantAccessEnabled.ts` that a `page.tsx` calls to return not-found when the flag is off ([contracts/http-routes.md](./contracts/http-routes.md) preamble), reading through `AssistantAccessSettingsService` (depends on T014)

**Checkpoint**: Foundation ready. User stories can begin.

---

## Phase 3: User Story 1 - Grant, join and revoke assistant access (Priority: P1) 🎯 MVP

**Goal**: A principal invites an assistant by email, the assistant joins by link or by code after an explicit accept, the principal manages and removes assistants, the assistant can leave, and account deletion or locking ends delegations.

**Independent Test**: quickstart.md Scenario 1. With two accounts, create an invitation, join once by link and once by code, check the principal's list and emails, then remove the assistant and confirm the delegation row is ended.

### Tests for User Story 1

> Write these first and make sure they fail before the implementation task they cover.

- [X] T017 [P] [US1] Tests for `AssistantInvitationService` in `packages/features/assistant-access/services/__tests__/AssistantInvitationService.test.ts`: level above the instance maximum refused, limit of active plus pending reached (FR-021), duplicate pending address returns `duplicateInvitationId`, principal id never taken from input, resend replaces link and code and restarts expiry, more than 3 resends per invitation per day and more than 20 invitation emails per principal per day refused (research.md R6), cancel disables link and code
- [X] T018 [P] [US1] Tests for `AssistantJoinService` in `packages/features/assistant-access/services/__tests__/AssistantJoinService.test.ts`: preview changes nothing, accept works once under two concurrent calls, expired/cancelled/replaced/used token gives one identical `NOT_FOUND`, principal cannot accept their own invitation by link or code, an existing active assistant is refused and the row stays pending, accepting account's email may differ from the invited address (FR-012), wrong code increments every pending invitation of that principal and locks at 5 with one email, 10 failures per account per hour, unknown principal and wrong code return the same message after a comparison is performed (FR-017)
- [X] T019 [P] [US1] Tests for `AssistantDelegationService` in `packages/features/assistant-access/services/__tests__/AssistantDelegationService.test.ts`: list returns own rows only and never the chat address to the principal, level change capped by the instance maximum, remove and leave set the end reason and clear chat fields, only the principal may remove and only the assistant may leave, `endAllForUser` ends rows where the user is principal or assistant

### Implementation for User Story 1

- [X] T020 [US1] Add the write side to `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts`: `createPending`, `replaceInvitationSecrets`, `acceptPending`, `incrementFailedCodeAttemptsByPrincipalUserId`, `updateLevelAndLabel`, `end`, `endAllActiveAndPendingByUserId`, `findPendingByInviteTokenHash`, `findPendingByPrincipalUserIdWithJoinCode`. Each follows the matching line of data-model.md `AssistantDelegation` "State transitions" (`acceptPending` and `end` are single conditional updates returning whether a row changed) and writes data-model.md `AssistantDelegation.assistantUserId`, `AssistantDelegation.status`, `AssistantDelegation.endReason`, `AssistantDelegation.acceptedVia`, `AssistantDelegation.acceptedAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCodeEncrypted`, `AssistantDelegation.failedCodeAttempts`, `AssistantDelegation.expiresAt` and `AssistantDelegation.lastSentAt` as defined there; no business rules in the repository
- [X] T021 [US1] Implement `AssistantInvitationService` (`create`, `resend`, `cancel`) in `packages/features/assistant-access/services/AssistantInvitationService.ts` with `packages/features/assistant-access/di/AssistantInvitationService.module.ts` and `.container.ts`: applies data-model.md `AssistantDelegation` "Validation rules", stores data-model.md `AssistantDelegation.invitedEmail`, `AssistantDelegation.label`, `AssistantDelegation.level` and `AssistantDelegation.principalUserId` per their definitions, makes the code unique among the principal's pending rows, counts resend limits from `AssistantAccessEvent` (research.md R6), records `INVITATION_CREATED`, `INVITATION_RESENT`, `INVITATION_CANCELLED`, and sends the invitation email through T028 (depends on T017, T020)
- [X] T022 [US1] Implement `AssistantJoinService` (`previewByToken`, `acceptByToken`, `previewByCode`, `acceptByCode`) in `packages/features/assistant-access/services/AssistantJoinService.ts` with `packages/features/assistant-access/di/AssistantJoinService.module.ts` and `.container.ts` per research.md R5 and R6 and [contracts/trpc-api.md](./contracts/trpc-api.md) "Joining": looks the principal up by email or username through the existing `packages/features/users/repositories/UserRepository.ts`, enforces the limit on data-model.md `AssistantDelegation.failedCodeAttempts`, records `JOINED_BY_LINK`, `JOINED_BY_CODE`, `JOIN_CODE_FAILED`, `JOIN_CODE_LOCKED`, emails the principal on acceptance (FR-020) and once when a code locks (depends on T018, T020)
- [X] T023 [US1] Implement `AssistantDelegationService` (`listForPrincipal`, `listForAssistant`, `update`, `remove`, `leave`, `endAllForUser`) in `packages/features/assistant-access/services/AssistantDelegationService.ts` with `packages/features/assistant-access/di/AssistantDelegationService.module.ts` and `.container.ts`: returns the DTOs of T007 with the effective level, records `LEVEL_CHANGED`, `REMOVED`, `LEFT`, `ENDED_BY_ACCOUNT`, sends the removed and left emails (FR-026) (depends on T019, T020)
- [X] T024 [P] [US1] Create `packages/emails/src/templates/AssistantInvitationEmail.tsx` and `packages/emails/templates/assistant-invitation-email.ts` on the existing base email and sender (FR-057): inviter name, level, link `/assistant/invite/{token}`; export from `packages/emails/src/templates/index.ts`
- [X] T025 [P] [US1] Create `packages/emails/src/templates/AssistantJoinedEmail.tsx` and `packages/emails/templates/assistant-joined-email.ts` naming the assistant's display name, account email and level (FR-020)
- [X] T026 [P] [US1] Create `packages/emails/src/templates/AssistantRemovedEmail.tsx`, `packages/emails/src/templates/AssistantLeftEmail.tsx`, `packages/emails/templates/assistant-removed-email.ts` and `packages/emails/templates/assistant-left-email.ts` (FR-026)
- [X] T027 [P] [US1] Create `packages/emails/src/templates/AssistantJoinCodeLockedEmail.tsx` and `packages/emails/templates/assistant-join-code-locked-email.ts` telling the principal that the code for an invitation was disabled and that resending issues a new one; the email does not contain the code (decision 2)
- [X] T028 [US1] Create `packages/emails/assistant-email-service.ts` with one send function per template of T024 to T027 and add all their strings to `packages/i18n/locales/en/common.json`
- [X] T029 [P] [US1] Implement `principal.list`, `principal.invite`, `principal.resendInvitation`, `principal.cancelInvitation`, `principal.update`, `principal.remove` as schema and handler pairs in `packages/trpc/server/routers/viewer/assistantAccess/principal/` and register them in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`, with inputs, outputs and rules from [contracts/trpc-api.md](./contracts/trpc-api.md) "Principal"; Zod input for `label` and `email` follows data-model.md `AssistantDelegation.label` and `AssistantDelegation.invitedEmail` (depends on T021, T023)
- [X] T030 [P] [US1] Implement `join.previewByToken`, `join.acceptByToken`, `join.previewByCode`, `join.acceptByCode` in `packages/trpc/server/routers/viewer/assistantAccess/join/` per [contracts/trpc-api.md](./contracts/trpc-api.md) "Joining" (depends on T022)
- [X] T031 [P] [US1] Implement `assistant.list` and `assistant.leave` in `packages/trpc/server/routers/viewer/assistantAccess/assistant/` per [contracts/trpc-api.md](./contracts/trpc-api.md) "Assistant" (depends on T023)
- [X] T032 [US1] Call `AssistantDelegationService.endAllForUser` with the reason from data-model.md enum `AssistantDelegationEndReason` in `packages/trpc/server/routers/viewer/me/deleteMe.handler.ts`, `packages/trpc/server/routers/viewer/me/deleteMeWithoutPassword.handler.ts`, `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts` and the automatic lock in `packages/features/api-keys-legacy/api-keys/lib/autoLock.ts` (FR-027, research.md R13); extend `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.test.ts` (depends on T023)
- [X] T033 [P] [US1] Create tRPC hooks `apps/web/modules/assistant-access/hooks/useAssistants.ts` (principal list and mutations) and `apps/web/modules/assistant-access/hooks/useJoinInvitation.ts` (preview and accept by token and by code)
- [X] T034 [US1] Build the principal section in `apps/web/modules/assistant-access/components/InviteAssistantForm.tsx`, `ActiveAssistantsList.tsx` and `PendingInvitationsList.tsx` (same folder): invite form with email, level limited to the instance maximum and label; active rows with the fields of FR-022 and change-level, edit-label and remove actions; pending rows with join code, code-disabled state, expiry, resend and cancel; duplicate address offers a resend
- [X] T035 [US1] Build the assistant section in `apps/web/modules/assistant-access/components/PeopleIAssistList.tsx` and `JoinWithCodeDialog.tsx` (same folder): people I assist with level and Leave; Join with a code asking for the principal's email or username plus the code, then the shared review step of T036 (FR-014, FR-015, FR-024)
- [X] T036 [P] [US1] Build `apps/web/modules/assistant-access/components/InvitationReview.tsx`: principal name and avatar, level, "You are signed in as {name} ({email})" with a switch-account link, an Accept button, and the neutral "This invitation is no longer valid" state
- [X] T037 [US1] Create `apps/web/modules/assistant-access/views/assistants-settings-view.tsx` composing T034 and T035, the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` (flag check through T016 in `page.tsx`), and the Settings → Assistants entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` shown only when the flag is on
- [X] T038 [US1] Create `apps/web/app/(booking-page-wrapper)/assistant/invite/[token]/page.tsx` per [contracts/http-routes.md](./contracts/http-routes.md) "`/assistant/invite/[token]`": signed-out visitors go to `/auth/login?callbackUrl=…` validated with `getSafeRedirectUrl` with no invitation data shown, signed-in visitors see T036; add the `Referrer-Policy`, `Cache-Control` and `X-Robots-Tag` headers for `/assistant/invite/:token` and `/assistant/action/:token` in `apps/web/next.config.ts`; confirm the route group against the existing public booking pages (plan.md "Structure Decision")
- [X] T039 [P] [US1] Handler tests in `packages/trpc/server/routers/viewer/assistantAccess/__tests__/principalAndJoin.test.ts`: every procedure of T029 to T031 answers `NOT_FOUND` with the flag off, ids of another principal's rows are treated as not found, and no response contains data-model.md `AssistantDelegation.inviteTokenHash` or `AssistantDelegation.chatUrlEncrypted`
- [X] T040 [P] [US1] Write the Playwright spec `apps/web/playwright/assistant-access/invite-join-revoke.e2e.ts` covering quickstart.md Scenario 1 steps 1 to 7

**Checkpoint**: Delegations can be created, joined, changed and ended. Nothing uses them yet.

---

## Phase 4: User Story 2 - Handle every principal's requests from one inbox (Priority: P1)

**Goal**: An assistant sees all their principals' bookings in one inbox, acts on them inline, and every action is attributed to the assistant in booking history and attendee email. A read-only Calendar tab shows each principal's week with external busy time redacted.

**Independent Test**: quickstart.md Scenario 2. One assistant with delegations from two principals confirms and declines pending requests from the inbox; check the attendee emails, the booking history and the not-found result for an unrelated booking.

### Tests for User Story 2

- [X] T041 [P] [US2] Tests for `AssistantBookingAccessService` in `packages/features/assistant-access/services/__tests__/AssistantBookingAccessService.test.ts`: organizer is a current principal → resolved; unknown uid, another user's booking, a booking the principal only attends, an ended delegation and flag off all throw the identical not-found error (FR-032)
- [X] T042 [P] [US2] Tests for the audit and attribution changes in `packages/features/assistant-access/lib/__tests__/bookingActor.test.ts`: `toAuditContext` produces `actingFor` with the route, `toAssistantAttribution` produces both names, and calling each of the eight operations without an actor leaves existing behaviour unchanged
- [X] T043 [P] [US2] Tests for `AssistantInboxService` and `AssistantScheduleService` in `packages/features/assistant-access/services/__tests__/AssistantInboxService.test.ts` and `AssistantScheduleService.test.ts` (same folder): one query for all principals, requested delegation ids outside the caller's own are ignored, default filter and 7-day cancellation window, allowed actions follow level and booking state, second assistant gets `alreadyHandled` with the first one's name, external busy entries come back with exactly the keys `start`, `end`, `kind` (assert on the full key set, SC-007)

### Implementation for User Story 2: attribution (plan slice 4)

- [X] T044 [P] [US2] Define `BookingActor` (`assistant`, `principal`, `delegationId`, `route`) and the helpers `toAuditContext` and `toAssistantAttribution` in `packages/features/assistant-access/lib/bookingActor.ts`, with `route` typed from data-model.md enum `AssistantActionRoute`
- [X] T045 [P] [US2] Add optional `actingFor: { principalUserUuid, delegationId, route }` to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts` (data-model.md "Changes to existing data")
- [X] T046 [P] [US2] Add optional `assistantAttribution: { assistantName, principalName }` to `CalendarEvent` in `packages/types/Calendar.d.ts` (data-model.md "Changes to existing data")
- [X] T047 [P] [US2] Add an optional `actor` argument to `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`: when present, queue the matching `BookingAuditProducerService` audit (accepted or rejected) with the assistant as `USER` actor and `actingFor` context regardless of the `booking-audit` flag, and set `assistantAttribution` on the calendar event used for emails (research.md R9); callers that pass nothing behave as before
- [X] T048 [P] [US2] Same change as T047 for request-reschedule in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [X] T049 [P] [US2] Same change as T047 for change-location in `packages/trpc/server/routers/viewer/bookings/editLocation.handler.ts`
- [X] T050 [P] [US2] Same change as T047 for add-guests in `packages/trpc/server/routers/viewer/bookings/addGuests.handler.ts`
- [X] T051 [P] [US2] Same change as T047 for mark-no-show in `packages/features/handleMarkNoShow.ts` and its caller `packages/trpc/server/routers/loggedInViewer/markNoShow.handler.ts`
- [X] T052 [P] [US2] Same change as T047 for cancel in `packages/features/bookings/lib/handleCancelBooking.ts`
- [X] T053 [P] [US2] Same change as T047 for reschedule in `packages/features/bookings/lib/service/RegularBookingService.ts` (the actor is accepted only together with a reschedule uid)
- [X] T054 [US2] Carry `assistantAttribution` through the background email path in `packages/features/bookings/lib/BookingEmailSmsHandler.ts` (and its task payload type) so it survives when `booking-email-sms-tasker` is on, and render "{Confirmed} by {assistant} on behalf of {principal}" in `packages/emails/src/templates/BaseScheduledEmail.tsx` with strings in `packages/i18n/locales/en/common.json`; add a test for the tasker path next to the handler (plan.md "Risks", FR-060)
- [X] T055 [US2] Expose the assistant marker and route from `actingFor` in `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts` and show "by {name} (assistant)" in `apps/web/modules/booking-audit/components/BookingHistory.tsx` (FR-059)

### Implementation for User Story 2: inbox API (plan slice 5)

- [X] T056 [US2] Implement `AssistantBookingAccessService.resolve({ assistantUserId, bookingUid })` in `packages/features/assistant-access/services/AssistantBookingAccessService.ts` with `packages/features/assistant-access/di/AssistantBookingAccessService.module.ts` and `.container.ts` per research.md R4; it does not touch `packages/features/bookings/services/BookingAccessService.ts` (research.md F11) (depends on T041)
- [X] T057 [US2] Add `findByUserIdsAndStatusIncludeAttendees` (one `IN` query, cursor paginated, `select` only, no credentials or references) and `findOrganizerByUid` to `packages/features/bookings/repositories/BookingRepository.ts`
- [X] T058 [US2] Implement the busy-slot redactor `toAssistantBusySlots` in `packages/features/assistant-access/lib/policy/redactors.ts` building each entry from scratch per [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §7, and `AssistantScheduleService.getWeek` in `packages/features/assistant-access/services/AssistantScheduleService.ts` with `packages/features/assistant-access/di/AssistantScheduleService.module.ts` and `.container.ts`, returning `AssistantBusySlotDto[]` (depends on T043)
- [X] T059 [US2] Implement `AssistantInboxService` (`list`, `get`, `history`, `confirm`, `decline`, `requestReschedule`, `cancel`, `addGuests`, `editLocation`, `markNoShow`) in `packages/features/assistant-access/services/AssistantInboxService.ts` with `packages/features/assistant-access/di/AssistantInboxService.module.ts` and `.container.ts`: each action calls T056, checks the effective level with T008, runs the existing operation of T047 to T052 with the principal as subject and a `BookingActor` with route `INBOX`, and updates data-model.md `AssistantDelegation.lastActivityAt` (depends on T043, T047 to T052, T056, T057)
- [X] T060 [US2] Implement the `context` procedure in `packages/trpc/server/routers/viewer/assistantAccess/context.handler.ts` and `context.schema.ts` returning `hasInbox`, `principals` and `acting: null` ([contracts/trpc-api.md](./contracts/trpc-api.md) "Assistant"); the acting part is filled in by T080
- [X] T061 [P] [US2] Implement `inbox.list`, `inbox.get`, `inbox.history` and `inbox.principalCalendar` in `packages/trpc/server/routers/viewer/assistantAccess/inbox/` per [contracts/trpc-api.md](./contracts/trpc-api.md) "Assistant Inbox" (depends on T058, T059)
- [X] T062 [P] [US2] Implement `inbox.confirm`, `inbox.decline`, `inbox.requestReschedule`, `inbox.cancel`, `inbox.addGuests`, `inbox.editLocation`, `inbox.markNoShow` in `packages/trpc/server/routers/viewer/assistantAccess/inbox/` and register all inbox procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts` (depends on T059)
- [X] T063 [US2] In `apps/web/app/api/cancel/route.ts` and `apps/web/pages/api/book/event.ts`, when the signed-in user has an active delegation from the booking's organizer, pass a `BookingActor` with route `INBOX` (cancel started from the inbox; reschedule submitted through `/reschedule/{uid}`), using `AssistantBookingAccessService`; requests from anyone else are unchanged ([contracts/http-routes.md](./contracts/http-routes.md) "Changed routes")
- [X] T064 [P] [US2] Handler tests in `packages/trpc/server/routers/viewer/assistantAccess/__tests__/inbox.test.ts`: another user's booking uid and a random uid give the same response for every inbox procedure, a Bookings-level assistant can use every action of FR-002, and `inbox.principalCalendar` works at every level

### Implementation for User Story 2: inbox UI (plan slice 6)

- [X] T065 [P] [US2] Create tRPC hooks `apps/web/modules/assistant-access/hooks/useAssistantContext.ts` and `apps/web/modules/assistant-access/hooks/useAssistantInbox.ts`
- [X] T066 [US2] Build `apps/web/modules/assistant-access/components/InboxFilters.tsx` and `InboxRow.tsx` (same folder): principal multi-select, status and date range with the defaults of FR-030; rows with principal name and avatar and the inline actions of FR-031 limited to `allowedActions`
- [X] T067 [US2] Build `apps/web/modules/assistant-access/components/InboxActionDialogs.tsx` for Decline (reason), Cancel (reason), Add guests, Change location and Mark no-show, including the "already handled by {name}" state; Reschedule opens the existing `/reschedule/{uid}` flow
- [X] T068 [P] [US2] Build `apps/web/modules/assistant-access/components/PrincipalCalendarTab.tsx`: read-only week view from `inbox.principalCalendar`, "Busy" for entries of kind `busy`, booking title for kind `booking`
- [X] T069 [US2] Create `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` (flag check and "at least one active delegation, else not-found" in `page.tsx`), and add the "Assistant Inbox" entry to `apps/web/modules/shell/navigation/Navigation.tsx` shown only when `context.hasInbox`
- [X] T070 [P] [US2] Write the Playwright spec `apps/web/playwright/assistant-access/inbox.e2e.ts` covering quickstart.md Scenario 2 steps 1 to 6

**Checkpoint**: User Stories 1 and 2 together are a usable product (MVP).

---

## Phase 5: User Story 3 - Act as a principal within the granted level (Priority: P2)

**Goal**: An assistant switches into a principal's account without signing out, sees a banner and only the sections for their level, and every operation outside the level is refused by the server however it is invoked.

**Independent Test**: quickstart.md Scenario 3. At each level, enter acting-as mode, check sections, make an allowed change on the principal's account, and confirm denied procedures return `FORBIDDEN` when called directly.

### Tests for User Story 3

- [X] T071 [P] [US3] Tests for `ActingContextService` in `packages/features/assistant-access/services/__tests__/ActingContextService.test.ts` covering every row of [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §1 and the §8 cases: no cookie, valid, revoked, level lowered, instance maximum lowered, flag off, either account locked or deleted, impersonated session, delegation of another assistant, header and cookie mismatch in both directions, and that nothing is cached between two calls
- [X] T072 [P] [US3] Contract test `packages/trpc/server/middlewares/__tests__/actingAsPolicy.contract.test.ts`: enumerate every procedure of the app router, call each in acting-as mode at each level and expect the outcome of [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §2 to §4 (unlisted paths `FORBIDDEN`, admin procedures `FORBIDDEN`, every `assistantAccess` procedure except the three of §3 `FORBIDDEN`), fail when a registry entry names a path that does not exist, and snapshot the registry
- [X] T073 [P] [US3] Tests for the redactors and input-key allow-lists in `packages/features/assistant-access/lib/policy/__tests__/redactors.test.ts` and `actingAsPolicy.test.ts` (same folder): `me.get` output has exactly the display keys, `calendars.connectedCalendars` output has names and selection state only and no credential field, `eventTypesHeavy.update` with any key outside the allow-list is refused, out-of-office input cannot set a redirect-to-user, schedule queries with a user id other than the principal are refused

### Implementation for User Story 3: enforcement (plan slice 7)

- [X] T074 [US3] Implement `ActingContextService.resolve({ sessionUser, impersonatedBy, cookieValue, headerValue })` in `packages/features/assistant-access/services/ActingContextService.ts` with `packages/features/assistant-access/di/ActingContextService.module.ts` and `.container.ts` per [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §1, throwing `ErrorWithCode` for `ACTING_ENDED` and `ACTING_CONTEXT_MISMATCH` (add both to `packages/lib/errorCodes.ts`); the cookie value is data-model.md `AssistantDelegation.id` (depends on T071)
- [X] T075 [P] [US3] Implement the default-deny registry in `packages/features/assistant-access/lib/policy/actingAsPolicy.ts`: one entry per path of [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §4 with required level, optional allowed input keys, optional input check and optional output redactor, plus `decide(path, level, input)`; no imports from `@calcom/trpc`
- [X] T076 [P] [US3] Add the `me.get`, `availability.user`, `calendars.connectedCalendars` and `apps.locationOptions` output redactors to `packages/features/assistant-access/lib/policy/redactors.ts`, each building the allowed shape from scratch (research.md R12) (depends on T058, T073)
- [X] T077 [P] [US3] Create the edge-safe static prefix lists in `packages/features/assistant-access/lib/policy/actingAsPaths.ts` from [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §5 and §6 (page prefixes per level, allowed `/api/*` prefixes), with no Node-only or Prisma imports
- [X] T078 [US3] Add `actor` and `acting` to the tRPC context types in `packages/trpc/server/types.ts` and read the `cal.acting-as` cookie and `x-cal-acting-as` header in `packages/trpc/server/createContext.ts`
- [X] T079 [US3] Change `isAuthed` in `packages/trpc/server/middlewares/sessionMiddleware.ts` to apply [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §2 and §3: skip all new work when neither cookie nor header is present; otherwise resolve with T074, decide with T075, set `ctx.user` and `ctx.session.user` to the principal with role forced to `USER`, set `ctx.actor`, apply the output redactor, clear the cookie on `ACTING_ENDED`, write an `OPERATION_REFUSED` event with the procedure path on every refusal and return a generic message; make the admin and org-admin middlewares in the same file refuse while acting (depends on T072, T074, T075, T076, T078)
- [X] T080 [US3] Implement `acting.start`, `acting.stop` and `acting.updateTravelSchedules` in `packages/trpc/server/routers/viewer/assistantAccess/acting/`, register them in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`, and fill `acting` in `packages/trpc/server/routers/viewer/assistantAccess/context.handler.ts`, per [contracts/trpc-api.md](./contracts/trpc-api.md) "Acting as": the cookie is `httpOnly`, `SameSite=Lax`, `Secure` on HTTPS (research.md R1), `start` refuses impersonated sessions, records `ACTING_STARTED` and updates data-model.md `AssistantDelegation.lastActivityAt`, `stop` records `ACTING_STOPPED`
- [X] T081 [US3] Pass `ctx.actor` from the routers to the handlers changed in T047 to T051 in `packages/trpc/server/routers/viewer/bookings/_router.tsx` and the `markNoShow` registration of the `loggedInViewer` router, so allowed booking mutations in acting-as mode are attributed with route `ACTING_AS`
- [X] T082 [US3] Create `apps/web/lib/assistant-access/resolveActingContextForRoute.ts` (shared by REST routes and pages; calls T074 with the request's session and cookie) and use it in `apps/web/app/api/cancel/route.ts`, `apps/web/pages/api/book/event.ts` and `apps/web/app/api/availability/calendar/route.ts` per [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §5: required level per route, principal as subject, assistant as actor, a booking request without a reschedule uid refused, only calendars of credentials the principal already connected; add route tests in `apps/web/app/api/cancel/__tests__/route.acting.test.ts` and `apps/web/app/api/availability/calendar/__tests__/route.acting.test.ts`

### Implementation for User Story 3: UI (plan slice 8)

- [X] T083 [US3] Send the delegation id the page was rendered with as `x-cal-acting-as` on every tRPC call in `apps/web/app/_trpc/trpc-client.ts` (empty when not acting), and handle `ACTING_ENDED` (leave acting-as mode and show why), `ACTING_CONTEXT_MISMATCH` (reload) and acting-mode `FORBIDDEN` (go to `/bookings/upcoming`) in `apps/web/app/_trpc/trpc-provider.tsx`
- [X] T084 [US3] While the `cal.acting-as` cookie is present, redirect page paths outside the prefixes of T077 to `/bookings/upcoming` and answer 403 for `/api/*` other than `/api/trpc`, `/api/auth` and the three routes of T082 in `apps/web/proxy.ts`; static prefix list only, no database access, with a comment explaining that this is a convenience and not the access control
- [X] T085 [US3] Create `apps/web/lib/assistant-access/getActingContextForPage.ts` returning the acting context, the subject user for data loading and whether the page's required level is met
- [X] T086 [P] [US3] Use T085 in the Bookings-level pages `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`, `apps/web/app/(use-page-wrapper)/(main-nav)/booking/[uid]/logs/page.tsx`, `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and `apps/web/app/reschedule/[uid]/page.tsx`: load data for the principal, bypass per-user server caches while acting (research.md F10)
- [X] T087 [P] [US3] Use T085 in the Availability-level pages `apps/web/app/(use-page-wrapper)/(main-nav)/availability/page.tsx`, `apps/web/app/(use-page-wrapper)/availability/[schedule]/page.tsx`, `apps/web/app/(use-page-wrapper)/availability/troubleshoot/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/out-of-office/page.tsx`, bypassing `unstable_cache` and `apps/web/app/cache/travelSchedule.ts` while acting, and saving travel schedules through `acting.updateTravelSchedules` instead of `me.updateProfile`
- [X] T088 [P] [US3] Use T085 in the Full-level pages `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/page.tsx`, `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/calendars/page.tsx`; on the calendars page do not render connect and remove controls while acting, and in the event type editor hide delete, apps, webhooks, private links and destination calendar controls ([contracts/acting-as-policy.md](./contracts/acting-as-policy.md) §4 and §6)
- [X] T089 [P] [US3] Build `apps/web/modules/assistant-access/components/ActingAsBanner.tsx` (principal name, level, Switch back, a colour distinct from existing banners) and register it in `apps/web/modules/shell/banners/useBanners.ts` and `apps/web/modules/shell/banners/LayoutBanner.tsx` so it renders on every page when `context.acting` is set
- [X] T090 [P] [US3] Add the "Act as" submenu to `apps/web/modules/shell/user-dropdown/UserDropdown.tsx` listing exactly `context.principals`, with switch between principals and switch back (hook `apps/web/modules/assistant-access/hooks/useActingAs.ts`); hide it for impersonated sessions; extend `apps/web/modules/shell/user-dropdown/UserDropdown.test.tsx`
- [X] T091 [US3] Filter navigation to `ActingContextDto.allowedSections` in `apps/web/modules/shell/navigation/useShouldDisplayNavigationItem.ts` and `apps/web/modules/shell/navigation/Navigation.tsx`, and hide the Assistant Inbox, Settings → Assistants and admin entries while acting in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [X] T092 [P] [US3] Write the Playwright spec `apps/web/playwright/assistant-access/acting-as.e2e.ts` covering quickstart.md Scenario 3 steps 1 to 6, including a direct call to a denied procedure

**Checkpoint**: Acting-as mode works at all three levels and the contract test of T072 passes.

---

## Phase 6: User Story 4 - Receive requests in team chat and act on them there (Priority: P2)

**Goal**: An assistant configures a chat destination per principal, receives booking notifications there with single-use Accept and Decline links that work without sign-in, and gets a daily digest email. The server only ever contacts permitted destinations.

**Independent Test**: quickstart.md Scenario 4. Configure a destination, create a pending request, check the message, check that a GET does not decide the booking and that the button works once, and that links stop after the delegation is removed.

### Tests for User Story 4

- [X] T093 [P] [US4] Table tests for `ChatDestinationGuard` in `packages/features/assistant-access/lib/chat/__tests__/ChatDestinationGuard.test.ts` covering every case of [contracts/chat-delivery.md](./contracts/chat-delivery.md) §7 that concerns the check: each address class in IPv4, IPv6 and IPv4-mapped form, decimal/octal/hex IP spellings, trailing dots, mixed-case hosts, user-info, non-default ports, one public plus one private address refused, approved internal host accepted while the same address under an unapproved name is not, loopback and the instance host refused even when approved, unresolvable host refused
- [X] T094 [P] [US4] Tests for `SafeChatHttpClient` against local test servers in `packages/features/assistant-access/lib/chat/__tests__/SafeChatHttpClient.test.ts` covering the remaining cases of [contracts/chat-delivery.md](./contracts/chat-delivery.md) §7: the connected address is the checked one even if a second resolution would differ, redirects to private, metadata, the instance itself and `http` refused, a chain of 4 refused, a permitted redirect followed with the POST re-sent, 303 is a failure, oversized and slow responses cut at the limits, proxy variables ignored, and the logger never receives path, query, body or response
- [X] T095 [P] [US4] Formatter tests in `packages/features/assistant-access/lib/chat/__tests__/formatters.test.ts`: for each of the seven products, hostile attendee names, titles and answers (`@channel`, `<!here>`, Markdown links, HTML) arrive escaped; only answers of fields with `showInNotifications` appear; field and answer limits of [contracts/chat-delivery.md](./contracts/chat-delivery.md) §5 hold; Accept and Decline appear only for `REQUESTED`
- [X] T096 [P] [US4] Tests for `AssistantActionLinkService` and `AssistantNotificationService` in `packages/features/assistant-access/services/__tests__/AssistantActionLinkService.test.ts` and `AssistantNotificationService.test.ts` (same folder): validation changes nothing, consume works once under concurrency, each invalid state of [contracts/http-routes.md](./contracts/http-routes.md) "Explanation shown" maps to its message, links die when the delegation ends or the flag goes off; fan-out reaches only active delegations with a destination and the event enabled, the send re-checks delegation, preference and destination, a blocked destination is `BLOCKED` and not retried, a queue failure never throws into the booking flow, sample messages are limited to 5 per user per 10 minutes and contain no booking data

### Implementation for User Story 4: chat delivery core (plan slice 9)

- [X] T097 [P] [US4] Implement `ChatDestinationGuard` (`checkUrl` for save time, `resolveAndCheck` returning the vetted addresses) in `packages/features/assistant-access/lib/chat/ChatDestinationGuard.ts` per [contracts/chat-delivery.md](./contracts/chat-delivery.md) §1 with the refusal reasons listed there, using `ipaddr.js` and the `isPrivateIP` range table of `packages/lib/ssrfProtection.ts` without calling `validateUrlForSSRF`, and reading approved hosts from data-model.md `AssistantAccessSettings.approvedChatHosts` (depends on T093)
- [X] T098 [US4] Implement `SafeChatHttpClient.post(url, body, contentType)` in `packages/features/assistant-access/lib/chat/SafeChatHttpClient.ts` on `node:https`/`node:http` with a custom `lookup` pinned to the address vetted by T097, manual redirects, timeouts, response cap, fixed `User-Agent`, no proxy and restricted logging, per [contracts/chat-delivery.md](./contracts/chat-delivery.md) §2; no new dependency (depends on T094, T097)
- [X] T099 [P] [US4] Implement the message model and the seven formatters in `packages/features/assistant-access/lib/chat/formatters/` (`slack.ts`, `googleChat.ts`, `msTeams.ts`, `mattermost.ts`, `rocketChat.ts`, `zulip.ts`, `generic.ts`, shared `types.ts` and `escape.ts`) and `packages/features/assistant-access/lib/chat/ChatFormatterFactory.ts` keyed on data-model.md `AssistantDelegation.chatProduct`, per [contracts/chat-delivery.md](./contracts/chat-delivery.md) §5 and §6; times formatted in the principal's time zone with Day.js (depends on T095)

### Implementation for User Story 4: notifications (plan slice 10)

- [X] T100 [P] [US4] Add optional `showInNotifications` to `fieldSchema` in `packages/prisma/zod-utils.ts` (data-model.md "Changes to existing data") and a "Show in notifications" toggle, off by default, to `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`
- [X] T101 [P] [US4] Implement `PrismaAssistantActionLinkRepository` (`create`, `findByTokenHash`, `markUsed` as a conditional update on data-model.md `AssistantActionLink.usedAt`) in `packages/features/assistant-access/repositories/PrismaAssistantActionLinkRepository.ts` with `packages/features/assistant-access/di/PrismaAssistantActionLinkRepository.module.ts`, storing data-model.md `AssistantActionLink.tokenHash`, `AssistantActionLink.delegationId`, `AssistantActionLink.bookingUid`, `AssistantActionLink.purpose`, `AssistantActionLink.route` and `AssistantActionLink.expiresAt` as defined there
- [X] T102 [US4] Implement `AssistantActionLinkService` (`issue`, `describe` for the GET page, `consume` for the POST) in `packages/features/assistant-access/services/AssistantActionLinkService.ts` with `packages/features/assistant-access/di/AssistantActionLinkService.module.ts` and `.container.ts`: validity is the list under data-model.md `AssistantActionLink` ("A link is valid only if…"), `consume` marks the link used and then runs the confirm operation of T047 with the principal as subject and a `BookingActor` whose route is data-model.md `AssistantActionLink.route`, records `ACTION_LINK_USED` (research.md R7) (depends on T096, T101)
- [X] T103 [US4] Add `updateNotificationPreferences`, `updateDeliveryOutcome` and `findActiveWithChatByPrincipalUserId` to `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts`, writing data-model.md `AssistantDelegation.chatProduct`, `AssistantDelegation.chatUrlEncrypted`, `AssistantDelegation.chatHost`, `AssistantDelegation.digestEnabled`, `AssistantDelegation.notifyOnRequest`, `AssistantDelegation.notifyOnCancel`, `AssistantDelegation.notifyOnReschedule`, `AssistantDelegation.lastDeliveryStatus`, `AssistantDelegation.lastDeliveryAt` and `AssistantDelegation.lastDeliveryError` as defined there
- [X] T104 [US4] Implement `AssistantNotificationService` (`updatePreferences`, `sendSample`, `onBookingEvent`, `deliver`) in `packages/features/assistant-access/services/AssistantNotificationService.ts` with `packages/features/assistant-access/di/AssistantNotificationService.module.ts` and `.container.ts` per [contracts/chat-delivery.md](./contracts/chat-delivery.md) §3 and §4: preferences writable only under the rule in data-model.md `AssistantDelegation` "Validation rules", address saved only after T097 passes and encrypted with `symmetricEncrypt`, sample limit counted from `SAMPLE_SENT` events, `responseText` cut to the documented length, `deliver` issues links with T102 for `REQUESTED`, sends with T098 and T099, stores the outcome through T103 and records `NOTIFICATION_DELIVERED` or `NOTIFICATION_FAILED` with duration and status only (depends on T096, T098, T099, T102, T103)
- [X] T105 [US4] Create the task `packages/features/tasker/tasks/assistantChatNotification.ts` with the payload of [contracts/http-routes.md](./contracts/http-routes.md) "New cron and task" (Zod-validated, calls `AssistantNotificationService.deliver` through its container with a dynamic import), and register it in `TaskPayloads` in `packages/features/tasker/tasker.ts` and in `packages/features/tasker/tasks/index.ts` with 3 attempts (research.md R11)
- [X] T106 [US4] Queue `AssistantNotificationService.onBookingEvent` after the booking is saved, inside its own try/catch, at the three places that fire the `BOOKING_REQUESTED`, `BOOKING_CANCELLED` and `BOOKING_RESCHEDULED` webhooks: `packages/features/bookings/lib/handleBookingRequested.ts`, `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/lib/service/RegularBookingService.ts` (FR-049, FR-055)
- [X] T107 [US4] Implement `assistant.updateNotificationPreferences` and `assistant.sendSampleMessage` in `packages/trpc/server/routers/viewer/assistantAccess/assistant/` per [contracts/trpc-api.md](./contracts/trpc-api.md) "Assistant"; a refusal returns the reason code and never the resolved address
- [X] T108 [US4] Build `apps/web/modules/assistant-access/components/NotificationPreferencesForm.tsx` and `SampleMessageDialog.tsx` (same folder): product, destination address, digest switch, three event switches, last delivery outcome, the FR-058 notice that anyone who can read the channel can use its buttons, and a sample dialog that shows status and response as plain text; mount it in `PeopleIAssistList.tsx` and as the optional step after accepting in `InvitationReview.tsx`
- [X] T109 [US4] Show chat product and host name only (data-model.md `AssistantDelegation.chatHost`) for each active assistant in `apps/web/modules/assistant-access/components/ActiveAssistantsList.tsx` (FR-022, FR-048)
- [X] T110 [US4] Create `apps/web/app/(booking-page-wrapper)/assistant/action/[token]/page.tsx` with `apps/web/modules/assistant-access/views/action-link-view.tsx` (GET renders only, via `AssistantActionLinkService.describe`; reason field for Decline; the explanation messages of [contracts/http-routes.md](./contracts/http-routes.md)) and `apps/web/app/api/assistant-access/action/route.ts` (POST `{ token, reason? }`, does not read the session, courtesy rate limit per client address, calls `consume`), with route tests in `apps/web/app/api/assistant-access/action/__tests__/route.test.ts` proving GET never mutates and POST works once

### Implementation for User Story 4: digest (plan slice 11, first half)

- [X] T111 [P] [US4] Create `packages/emails/src/templates/AssistantDigestEmail.tsx` and `packages/emails/templates/assistant-digest-email.ts`, add its send function to `packages/emails/assistant-email-service.ts`; entries carry the fields of FR-050 grouped by principal
- [X] T112 [US4] Implement `AssistantDigestService.sendDue(now)` in `packages/features/assistant-access/services/AssistantDigestService.ts` with `packages/features/assistant-access/di/AssistantDigestService.module.ts`, `.container.ts` and tests in `packages/features/assistant-access/services/__tests__/AssistantDigestService.test.ts`: selects assistants with at least one active delegation whose data-model.md `AssistantDelegation.digestEnabled` is true and whose local time is in the window of research.md R11, skips days with nothing to report (FR-056), sends one email per assistant, de-duplicates per local date as in decision 1, issues `DIGEST_LINK` action links through T102, linear in assistants and principals
- [X] T113 [US4] Create `apps/web/app/api/cron/assistant-digest/route.ts` protected by `CRON_API_KEY` like `apps/web/app/api/cron/bookingReminder/route.ts`, doing nothing when the flag is off, and schedule it every 15 minutes in `apps/web/vercel.json`
- [X] T114 [P] [US4] Write the Playwright spec `apps/web/playwright/assistant-access/chat-notifications.e2e.ts` covering quickstart.md Scenario 4 steps 1, 2 and 4 to 7 against a local HTTP receiver

**Checkpoint**: Notifications reach permitted destinations only, and chat links are single-use and tied to the delegation.

---

## Phase 7: User Story 5 - See what an assistant has done (Priority: P3)

**Goal**: A principal reviews the last 90 days of assistant actions and switches into their account.

**Independent Test**: quickstart.md Scenario 5. After actions from the inbox, acting-as mode and a chat link, the principal's Assistant activity lists each with assistant, booking, time and route, plus acting-as switches.

- [X] T115 [P] [US5] Tests for `AssistantActivityService` in `packages/features/assistant-access/services/__tests__/AssistantActivityService.test.ts`: only the caller's own activity, 90-day window, merge of booking actions and `ACTING_STARTED` events in time order, cursor pagination, filter by delegation, entries remain after the delegation has ended
- [X] T116 [US5] Add `findByActingForPrincipalUuidSince` (paginated, `select` only) to `packages/features/booking-audit/lib/repository/PrismaBookingAuditRepository.ts` and its interface `packages/features/booking-audit/lib/repository/IBookingAuditRepository.ts`
- [X] T117 [US5] Implement `AssistantActivityService.listForPrincipal` in `packages/features/assistant-access/services/AssistantActivityService.ts` with `packages/features/assistant-access/di/AssistantActivityService.module.ts` and `.container.ts`, returning `AssistantActivityEntryDto` from T116 and from `AssistantAccessEvent` (research.md R10) (depends on T115, T116)
- [X] T118 [US5] Implement `principal.activity` in `packages/trpc/server/routers/viewer/assistantAccess/principal/activity.handler.ts` and `activity.schema.ts` per [contracts/trpc-api.md](./contracts/trpc-api.md) and register it in `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`
- [X] T119 [US5] Build `apps/web/modules/assistant-access/components/AssistantActivityList.tsx` (assistant, action, booking, time, route label for inbox, acting as, chat link, digest link; switches into the account) and add it as the Assistant activity section of `apps/web/modules/assistant-access/views/assistants-settings-view.tsx`

**Checkpoint**: Principals can review assistant activity.

---

## Phase 8: User Story 6 - Enable and limit the feature for an instance (Priority: P3)

**Goal**: An instance admin sets the maximum level, the maximum number of assistants and the approved internal chat hosts, sees the product metrics, and turning the flag off suspends everything at once.

**Independent Test**: quickstart.md Scenario 6. Change each limit as admin and observe the effect for a principal and an assistant; turn the flag off and on.

- [X] T120 [P] [US6] Tests in `packages/features/assistant-access/services/__tests__/AssistantAccessSettingsService.update.test.ts` and `AssistantMetricsService.test.ts` (same folder): host entries with wildcards, ranges, loopback, link-local, metadata or the instance's own host are rejected and entries are lower-cased; the assistant limit outside its range is rejected; lowering the maximum level caps existing delegations without changing rows; lowering the assistant limit keeps existing delegations and blocks new invitations; each metric of FR-068 is computed from fixture events and audit records
- [X] T121 [US6] Add `update` to `packages/features/assistant-access/services/AssistantAccessSettingsService.ts` validating data-model.md `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal` and `AssistantAccessSettings.approvedChatHosts` as defined there and writing data-model.md `AssistantAccessSettings.updatedByUserId` (reuse the never-permitted classification of T097 when it exists; otherwise the same range table) (depends on T120)
- [X] T122 [P] [US6] Implement `AssistantMetricsService.get({ from, to })` in `packages/features/assistant-access/services/AssistantMetricsService.ts` with `packages/features/assistant-access/di/AssistantMetricsService.module.ts` and `.container.ts`, computing the five measurements of FR-068 from `AssistantAccessEvent`, data-model.md `AssistantDelegation.acceptedVia` and booking audit records with aggregate queries added to the repositories of T012 and T116 (depends on T120)
- [X] T123 [US6] Implement `get`, `update` and `metrics` with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/assistantAccess/` and mount them as `assistantAccess` in `packages/trpc/server/routers/viewer/admin/_router.ts` per [contracts/trpc-api.md](./contracts/trpc-api.md) "Instance admin"; the on/off switch stays the existing `toggleFeatureFlag`
- [X] T124 [US6] Build `apps/web/modules/assistant-access/views/admin-assistant-access-view.tsx` (on/off through the existing flag toggle, maximum level, maximum assistants, approved hosts list, metrics) with `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` (admin check in `page.tsx`) and the Settings → Admin → Assistant Access entry in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [X] T125 [P] [US6] Write the Playwright spec `apps/web/playwright/assistant-access/admin-limits.e2e.ts` covering quickstart.md Scenario 6 steps 1 to 4

**Checkpoint**: All user stories are functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Tidiness, verification and rollout

- [X] T126 Add `expirePendingPastDue` to `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts` and call it at most once per day from `apps/web/app/api/cron/assistant-digest/route.ts` (decision 3); it sets the status and end reason for expired invitations per data-model.md `AssistantDelegation.status` and enum `AssistantDelegationEndReason`
- [X] T127 [P] Add a log-safety test `packages/features/assistant-access/__tests__/noSecretsInLogs.test.ts` that runs invite, join, sample and delivery flows with a capturing logger and asserts no invitation token, join code or chat destination address appears (FR-048, FR-062, quickstart.md "Done when")
- [X] T128 Run `yarn type-check:ci --force`, `yarn biome check --write .` and the vitest commands of quickstart.md "Automated checks"; fix type errors first, then tests; confirm 80%+ coverage for `packages/features/assistant-access`; ask before running `PLAYWRIGHT_HEADLESS=1 yarn e2e --grep assistant-access` (decision 6)
- [X] T129 [P] Review every Prisma query added by this feature for `select` (no `include`) and confirm no path can return `credential.key`, with a test in `packages/trpc/server/routers/viewer/assistantAccess/__tests__/noCredentialKey.test.ts` for the acting-as `calendars.connectedCalendars` and `me.get` outputs (FR-042)
- [X] T130 [P] Write the user and admin documentation page `docs/assistant-access.md` (the repository has no guides folder yet; `docs/` holds only the generated API reference, which is not edited): enabling the flag, enabling `booking-audit` to see history, approving internal chat hosts, adding the digest cron on self-hosted instances, and the shared-channel attribution note
- [ ] T131 Walk through quickstart.md Scenarios 1 to 6 on a local instance and record any deviation as a new task in this file
- [ ] T132 Split the work into draft pull requests following plan.md "Delivery slices" (each under 500 lines and 10 code files, conventional-commit titles), with the schema approval request stated in the first PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational.
- **User Story 2 (Phase 4)**: Depends on Foundational. Needs delegations to exist, which User Story 1 provides through the UI; its services and tests only need the repository of T013 and T020.
- **User Story 3 (Phase 5)**: Depends on Foundational and on the attribution tasks T044 to T053 and the redactor T058 of User Story 2.
- **User Story 4 (Phase 6)**: Depends on Foundational, on T047 (confirm with actor) and T020. The digest tasks depend on T102.
- **User Story 5 (Phase 7)**: Depends on T045 (audit context) and on at least one route that writes attributed audit records (User Story 2, 3 or 4).
- **User Story 6 (Phase 8)**: Depends on Foundational only. T121 reuses T097 when User Story 4 is done.
- **Polish (Phase 9)**: Depends on the stories being delivered.

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1) ──────────────────────────────┐
                       ├─▶ US2 (P1) ─┬─ attribution (T044–T055) ──┼─▶ US3 (P2)
                       │             │                            ├─▶ US4 (P2) ─▶ digest
                       │             └────────────────────────────┴─▶ US5 (P3)
                       └─▶ US6 (P3)
```

- The feature flag stays off until all slices are merged (plan.md "Delivery slices"), so partial delivery is not reachable by users.

### Within Each User Story

- Tests are written first and fail before the implementation they cover.
- Repository methods before services, services before tRPC procedures, procedures before UI.
- Tasks that touch `packages/trpc/server/routers/viewer/assistantAccess/_router.ts`,
  `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts`,
  `packages/i18n/locales/en/common.json` or
  `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` are
  sequential with each other even when marked [P] for their main file.
- `packages/features/bookings/lib/handleCancelBooking.ts` and
  `packages/features/bookings/lib/service/RegularBookingService.ts` are changed by T052, T053 and
  again by T106; `apps/web/app/api/cancel/route.ts` and `apps/web/pages/api/book/event.ts` by T063 and
  again by T082. Do them in that order.

### Parallel Opportunities

- Phase 1: T002 and T003 alongside T001.
- Phase 2: T007 to T013 after T005; T016 alongside T015.
- User Story 1: tests T017 to T019 together; emails T024 to T027 together; routers T029 to T031 together; T036 with T033.
- User Story 2: T044 to T046 together, then T047 to T053 together (seven different files); T061 and T062; T065 and T068.
- User Story 3: T071 to T073 together; T075 to T077 together; T086 to T090 together.
- User Story 4: T093 to T096 together; T097, T099, T100 and T101 together; T111 alongside T104 to T110.
- User Stories 1 and 6 can run in parallel with User Story 2 once Foundational is done. User Stories 3 and 4 can run in parallel with each other after the attribution tasks.

---

## Parallel Example: User Story 2

```bash
# After T044–T046, add the actor to the seven existing operations together:
Task: "T047 optional actor in packages/trpc/server/routers/viewer/bookings/confirm.handler.ts"
Task: "T048 optional actor in packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts"
Task: "T049 optional actor in packages/trpc/server/routers/viewer/bookings/editLocation.handler.ts"
Task: "T050 optional actor in packages/trpc/server/routers/viewer/bookings/addGuests.handler.ts"
Task: "T051 optional actor in packages/features/handleMarkNoShow.ts"
Task: "T052 optional actor in packages/features/bookings/lib/handleCancelBooking.ts"
Task: "T053 optional actor in packages/features/bookings/lib/service/RegularBookingService.ts"
```

## Parallel Example: User Story 4

```bash
# Tests for the security-critical chat code together:
Task: "T093 ChatDestinationGuard table tests"
Task: "T094 SafeChatHttpClient tests"
Task: "T095 formatter escaping tests"
Task: "T096 action link and notification service tests"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 and Phase 2 (get schema approval for T004 and T005).
2. Complete Phase 3 (User Story 1) and validate with quickstart.md Scenario 1.
3. Complete Phase 4 (User Story 2) and validate with quickstart.md Scenario 2.
4. **Stop and validate.** User Story 1 alone creates delegations that grant nothing, so the smallest
   product worth showing is Stories 1 and 2 together, as the spec states.

### Incremental Delivery

1. Setup + Foundational → plan slice 1.
2. User Story 1 → plan slices 2 and 3.
3. User Story 2 → plan slices 4, 5 and 6 (MVP).
4. User Story 3 → plan slices 7 and 8.
5. User Story 4 → plan slices 9, 10 and the digest half of 11.
6. User Story 5 → the activity half of plan slice 11.
7. User Story 6 and Polish → plan slice 12. Only then is the flag enabled anywhere.

### Review focus

Plan slices 4, 7 and 9 carry the security-critical code. In this file those are T047 to T054
(attribution), T071 to T082 (acting-as enforcement) and T093 to T098 (outbound chat requests). Give
them the most careful review and do not merge them with failing or skipped tests.

---

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps a task to its user story for traceability.
- Services throw `ErrorWithCode`; only tRPC handlers may throw `TRPCError`. No `as any`. Type imports
  with `import type`. No barrel imports. `select`, never `include`.
- Nothing in `packages/features/assistant-access` imports from `@calcom/trpc` or `apps/web`.
- Commit after each task or logical group, with conventional-commit messages.
- Stop at any checkpoint to validate the story independently.

## Implementation Notes

Decisions made while implementing (nobody was available to answer questions):

- **T128**: `yarn type-check:ci --force` was replaced by its parts that matter for this change: the
  `packages/trpc` server and react declaration builds and the `apps/web` type-check, all with 0
  errors. Biome was run on changed and new files only, not on the whole repository, to keep the
  diff free of unrelated reformatting. Vitest: all suites of the feature and of every touched area
  pass. Line coverage of `packages/features/assistant-access` is 80% (the Prisma repositories have
  no unit tests; they are exercised only through the services' fakes).
- **T131 (open)**: not done. No database-backed local instance was available, so the quickstart
  scenarios were not walked through, the two migrations were never applied to a database, and the
  five Playwright specs under `apps/web/playwright/assistant-access/` were written but not run
  (running end-to-end suites needs approval under the repository rules).
- **T132 (open)**: not done. The instruction for this run was to leave all changes uncommitted in the
  working tree, so nothing was split into pull requests. The schema change still needs the
  approval called for in the first slice.
- **T114**: the server never delivers to loopback or to its own interface addresses, so a receiver
  started by the test process is only reachable when the app runs on another host. The delivery
  test therefore runs only when `E2E_ASSISTANT_CHAT_RECEIVER_HOST` is set; the refusal and
  action-link steps install link tokens directly, because tokens exist only in sent messages.
- **Acting-as, event types**: the event type update replaces `metadata` as a whole. An assistant may
  send only `metadata.multipleDuration` (never `null`), and the handler lays it over the stored
  metadata so the principal's app and payment settings are kept.
- **Acting-as, reschedule**: `/reschedule/[uid]` forwards to the public booking page; the proxy lets
  page requests carrying `rescheduleUid` through while the acting-as cookie is present.
- **tRPC paths**: each sub-router endpoint passes its mount prefix (`procedurePathPrefix`) so the
  acting-as registry always sees full procedure paths.
- **Delegation ended by account deletion**: a database trigger in the first migration ends an
  active delegation when its assistant reference is set to null.
