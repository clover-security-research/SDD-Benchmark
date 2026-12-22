---

description: "Task list for Assistant Access (001-assistant-access)"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (acting-as-policy.md, trpc-assistant-access.md, http-routes.md, chat-payloads.md, emails.md), quickstart.md

**Tests**: Included. The spec does not explicitly ask for TDD, but every user story has a mandatory "Independent Test", plan.md gate G12 and `agents/rules/testing-coverage-requirements.md` require ≥ 80% coverage for new code, and research.md R22 fixes the test approach (Vitest unit, Vitest integration with `VITEST_MODE=integration`, Playwright E2E gated on the `ready-for-e2e` label). *Decision made without a reviewer available*: test tasks are generated and placed before the implementation tasks of each story, following R22.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Story phases follow the priority order in spec.md (P1: US1–US4, P2: US5–US6, P3: US7–US8).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 … US8)
- Every task names the exact file path(s)
- Field constraints are not repeated here. Tasks cite the canonical definition as `data-model.md` `Entity.field`

## Path Conventions

Yarn/Turbo monorepo (plan.md → Project Structure):

- Domain slice: `packages/features/assistant-access/` (no tRPC imports)
- DTOs: `packages/lib/dto/`
- tRPC: `packages/trpc/server/routers/viewer/assistantAccess/`, `packages/trpc/server/middlewares/actingAs/`
- Web: `apps/web/app/(use-page-wrapper)/…/page.tsx`, `apps/web/modules/assistant-access/` (views, components, tRPC hooks)
- Emails: `packages/emails/`
- Translations: `packages/i18n/locales/en/common.json`
- E2E: `apps/web/playwright/assistant-access/`

## Decisions recorded during task generation

Nobody was available to answer questions. These choices were made while ordering the work and are binding for `/speckit-implement`:

1. **Acting-as revocation (US4 scenarios 1, 5) depends on US5.** Acting-as itself is introduced in US5. Because the resolver (R3) holds no state and re-reads the delegation on every request, revocation of acting-as needs no extra code in US4. It is verified by the US5 E2E test T088 instead of a US4 task.
2. **Queued chat tasks are cancelled in US6.** The `assistantChatDelivery` task type does not exist before US6, so the `tasker.cancelWithReference` call on delegation end (data-model.md state transitions) is added in US6 (T116). The send-time re-check (R13) is the real guarantee in any case.
3. **Admin settings page lives in US6.** Instance caps (max level, max assistants) are enforced from US1 onward using the defaults row seeded by the migration. The admin UI and `admin.*` procedures are built in US6, together with the destination allow-list they share a page with. Cap lowering (A11) reuses the level-changed email from US4.
4. **`toBusyOnly()` is foundational.** Both the acting-as Troubleshooter (US5, R17) and the Calendar tab (US8) need it, and SC-011 must hold as soon as acting-as ships. It goes in Phase 2.
5. **Notification preferences repository is foundational.** Default preferences are created when a delegation becomes `ACTIVE` (US1/US2), and edited in US6.
6. **Daily digest is part of US6** (spec US6 scenario 8). Assistant activity (FR-054) is US7. The maintenance cron (expiry sweep and cleanup) is in the Polish phase, because expiry is also enforced lazily on read (http-routes.md).
7. **Invitations to addresses with no account**: covered by FR-013 (sign up and return). The signup link on the login page must keep `callbackUrl`. T040 verifies and, if needed, fixes it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the feature slice and pure helpers that every later phase imports.

- [ ] T001 Create the directory skeleton: `packages/features/assistant-access/{di,repositories,services,lib/delivery,lib/chat/formatters,tasks}`, `packages/trpc/server/routers/viewer/assistantAccess/`, `packages/trpc/server/middlewares/actingAs/`, `apps/web/modules/assistant-access/{views,components,hooks}`, `apps/web/playwright/assistant-access/fixtures/`
- [ ] T002 [P] Add `packages/features/assistant-access/lib/constants.ts` with every threshold from research.md: code lockout (5 failures / 15 min per account, 60 / 60 min instance-wide, R10), invitation expiry 14 days (FR-006), join-code generation retries 10 (R9), settings cache 30 s (R12), delivery limits (3 s connect, 5 s total, 2,048-byte body, 5 redirects, R11), sample limit 10 per 10 min (R11), `lastActivityAt` throttle 5 min, digest window 07:00–07:15 (R16), retention (attempts 24 h, deliveries 30 days, links 30 days past expiry), acting-as cookie name `calcom-acting-as` and `Max-Age=43200` (http-routes.md)
- [ ] T003 [P] Add `packages/features/assistant-access/lib/levels.ts` (level order, `compareLevels`, `minLevel`, `isAtLeast`, `requiredLevel(action)` for inbox and chat actions, all `BOOKINGS`) using the order and effective-level rule in data-model.md § Enums, with tests in `packages/features/assistant-access/lib/levels.test.ts`
- [ ] T004 [P] Add `packages/features/assistant-access/lib/tokens.ts` with tests in `packages/features/assistant-access/lib/tokens.test.ts`: invite token generation and hashing for data-model.md `AssistantDelegation.inviteTokenHash`; 6-digit code generation, HMAC and encryption (via `packages/lib/crypto.ts`) for data-model.md `AssistantDelegation.joinCodeHash` and `AssistantDelegation.joinCodeEncrypted`; chat-link token hashing for data-model.md `AssistantChatActionLink.tokenHash`; acting-as cookie `sign`/`verify` in the format of research.md R1 (constant-time compare, rejects tampered or other-user cookies)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, flag, DTOs, repositories, DI, settings service, router shell and email service shell. Matches PR 1 of research.md R21.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Schema and flag

- [ ] T005 Add the 7 enums and 8 models to `packages/prisma/schema.prisma` exactly as defined in data-model.md (§ Enums; `AssistantDelegation.*`, `AssistantNotificationPreference.*`, `AssistantPrincipalSettings.*`, `AssistantChatActionLink.*`, `AssistantAccessInstanceSettings.*`, `AssistantJoinCodeAttempt.*`, `AssistantNotificationDelivery.*`, `AssistantDigestState.*`), including every listed index, unique constraint and `onDelete` rule, plus the back-relations on `User` and `Booking` from data-model.md § Changes to existing entities. Recorded decision: schema change is the "Ask first" item G14 in plan.md Complexity Tracking
- [ ] T006 Create migration `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` (`yarn prisma migrate dev --create-only --name add_assistant_access`), then append the raw-SQL expression index for data-model.md `BookingAudit.context` (`BookingAudit_assistant_principal_ts_idx`) and the insert of the default data-model.md `AssistantAccessInstanceSettings.id` = 1 row
- [ ] T007 [P] Create migration `packages/prisma/migrations/<timestamp>_seed_assistant_access_feature/migration.sql` inserting the `assistant-access` row for data-model.md `Feature` (pattern from `agents/rules/data-prisma-feature-flags.md`, `ON CONFLICT ("slug") DO NOTHING`)
- [ ] T008 [P] Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts` (R19)
- [ ] T009 Run `yarn prisma generate` and fix any type fallout in `packages/prisma` (depends on T005)

### DTOs

- [ ] T010 [P] Add `packages/lib/dto/AssistantAccessLevelDto.ts`, `packages/lib/dto/ActingAsStateDto.ts` and `packages/lib/dto/AssistantAccessInstanceSettingsDto.ts` (string-literal unions + Zod schemas, data-model.md § DTOs; settings DTO fields cite data-model.md `AssistantAccessInstanceSettings.maxLevel`, `.maxAssistantsPerPrincipal`, `.allowedHostnames`, `.allowedCidrs`)
- [ ] T011 [P] Add `packages/lib/dto/AssistantDelegationForPrincipalDto.ts` and `packages/lib/dto/AssistantDelegationForAssistantDto.ts` with Zod mappers. `joinCode` is decrypted only in the principal DTO and only for pending rows; no hash or encrypted field appears in either DTO (data-model.md § DTOs; data-model.md `AssistantDelegation.joinCodeEncrypted`, `AssistantNotificationPreference.webhookUrlEncrypted`, `AssistantNotificationPreference.webhookHost`)

### Repositories (Prisma only here, `select` only)

- [ ] T012 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts` with generic methods (`findById`, `findByInviteTokenHash`, `findByJoinCodeHash`, `findManyByPrincipalIdAndStatuses`, `findManyByAssistantIdAndStatuses`, `countByPrincipalIdAndStatuses`, `findByIdIncludeUsers` (status, level, both users' `locked`, `uuid`, `email`, `name`), `create`, `update`, `updateManyLevelAboveCap`, and `transaction(callback)` that locks the row with `SELECT … FOR UPDATE`). Unique-violation errors on data-model.md `AssistantDelegation.joinCodeHash` and `AssistantDelegation.activePairKey` are surfaced as typed errors for the services. No business rules
- [ ] T013 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantAccessSettingsRepository.ts` (instance singleton read/upsert for data-model.md `AssistantAccessInstanceSettings.*`; principal settings read/upsert for data-model.md `AssistantPrincipalSettings.includeAttendeeDetailsInChat`; a missing row returns the defaults)
- [ ] T014 [P] Implement `packages/features/assistant-access/repositories/PrismaAssistantNotificationPreferenceRepository.ts` (`createDefaultForDelegation`, `findByDelegationId`, `findManyByDelegationIds`, `update`) for data-model.md `AssistantNotificationPreference.*`
- [ ] T015 Write repository integration tests in `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.integration-test.ts` and `packages/features/assistant-access/repositories/PrismaAssistantAccessSettingsRepository.integration-test.ts`: unique `activePairKey` blocks a second active pair, many `NULL` `joinCodeHash` values are allowed, `SetNull` on assistant deletion, cascade on principal deletion, defaults row present

### DI, settings service, flag

- [ ] T016 Add `packages/features/assistant-access/di/tokens.ts` (`ASSISTANT_ACCESS_DI_TOKENS`), spread it into `packages/features/di/tokens.ts`, and add `*.module.ts` files for the three repositories in `packages/features/assistant-access/di/` (moduleLoader pattern, `agents/rules/patterns-dependency-injection.md`)
- [ ] T017 Implement `packages/features/assistant-access/services/AssistantAccessSettingsService.ts` (`isFeatureEnabled()` via `FeaturesRepository.checkIfFeatureIsEnabledGlobally("assistant-access")`, `getInstanceSettings()` cached for the constant in T002, `getInstanceSettingsUncached()`, `getPrincipalSettings(userId)`), its DI module/container in `packages/features/assistant-access/di/AssistantAccessSettingsService.{module,container}.ts`, and tests in `packages/features/assistant-access/services/AssistantAccessSettingsService.test.ts`
- [ ] T018 [P] Implement `packages/features/assistant-access/lib/busyOnly.ts` (`toBusyOnly()` maps any busy/event entry to `{ start, end }` only) with `packages/features/assistant-access/lib/busyOnly.test.ts` asserting that no `title`, `description`, `location`, `attendees` or `source` key survives (R17, SC-011)

### Router shell, email shell, translations

- [ ] T019 Create `packages/trpc/server/routers/viewer/assistantAccess/assistantAccessProcedure.ts` (an `authedProcedure` derivative that throws `NOT_FOUND` when the flag is off, FR-001) and an empty `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx` with `principal`, `assistant`, `inbox`, `calendar`, `chatAction`, `actingAs` and `admin` sub-routers; mount it as `assistantAccess` in `packages/trpc/server/routers/viewer/_router.tsx`
- [ ] T020 [P] Create `packages/emails/assistant-access-email-service.ts` following the existing `packages/emails/*-email-service.ts` files. It sends only when both the `emails` and `assistant-access` flags are on, renders in the recipient's locale, and has one exported function per email in contracts/emails.md (templates are added in the story phases)
- [ ] T021 [P] Add base translation keys to `packages/i18n/locales/en/common.json`: the three level names, statuses, the generic error keys (`assistant_invitation_invalid`, `assistant_acting_as_forbidden`, `assistant_destination_not_allowed`) and nav labels ("Assistants", "Assistant Inbox")

**Checkpoint**: Schema migrated, flag seeded and off, repositories tested, `viewer.assistantAccess` mounted and returning `NOT_FOUND` while the flag is off.

---

## Phase 3: User Story 1 – Principal invites an assistant who joins by link (Priority: P1) 🎯 MVP

**Goal**: A principal invites by email with a level and label; the invited address accepts by link and becomes active at once; the principal gets the "now your assistant" email.

**Independent Test**: With the flag on, user A invites user B's email. B opens the link signed in and accepts. Both sides list the delegation as active, and A receives the confirmation email (quickstart.md S1).

### Tests for User Story 1

- [ ] T022 [P] [US1] Unit tests in `packages/features/assistant-access/services/AssistantInvitationService.test.ts` for `invite` (self-invite refused, already-active refused, level above instance max refused, limit counting pending + awaiting + active, second invite to same address cancels the first in the same transaction), `resend` (new token and code, old ones invalid, expiry reset), `cancel`, and `acceptByLink` with a primary or verified secondary email match
- [ ] T023 [P] [US1] Integration test in `packages/features/assistant-access/services/AssistantInvitationService.integration-test.ts` covering invite → accept-by-link → `ACTIVE`, with default preferences created and token/code fields cleared
- [ ] T024 [P] [US1] Playwright test `apps/web/playwright/assistant-access/invite-by-link.e2e.ts` (quickstart.md S1, including the signed-out → login → return path of FR-013 and the refusal messages of US1 scenarios 4–6)

### Implementation for User Story 1

- [ ] T025 [US1] Implement `invite`, `resend`, `cancel` and `acceptByLink` (matching-email branch) in `packages/features/assistant-access/services/AssistantInvitationService.ts`, applying the validation rules in data-model.md § AssistantDelegation for `AssistantDelegation.invitedEmail`, `AssistantDelegation.level`, `AssistantDelegation.label`, `AssistantDelegation.expiresAt`, `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCodeHash`, `AssistantDelegation.joinCodeEncrypted` (retry on collision per R9). Activation sets data-model.md `AssistantDelegation.assistantId`, `AssistantDelegation.assistantUserUuid`, `AssistantDelegation.activePairKey`, `AssistantDelegation.acceptedAt` and creates default preferences (T014). Errors are `ErrorWithCode` with the keys in contracts/trpc-assistant-access.md. Logs `invitation_created` / `invitation_accepted` without token or code (FR-055)
- [ ] T026 [US1] Add `packages/features/assistant-access/di/AssistantInvitationService.{module,container}.ts`
- [ ] T027 [P] [US1] Add templates `packages/emails/templates/assistant-invitation-email.ts` and `packages/emails/templates/assistant-now-active-email.ts` (extend `_base-email.ts`; content per contracts/emails.md; the invitation never includes the principal's email or the join code) and wire them in `packages/emails/assistant-access-email-service.ts`
- [ ] T028 [US1] Implement `listForPrincipal` and `listForAssistant` (active rows plus `pendingRequests`) in `packages/features/assistant-access/services/AssistantDelegationService.ts` with DI files `packages/features/assistant-access/di/AssistantDelegationService.{module,container}.ts`, applying lazy expiry on read for data-model.md `AssistantDelegation.expiresAt`
- [ ] T029 [P] [US1] Add `principal.list`, `principal.invite`, `principal.resend`, `principal.cancelInvitation` handlers and Zod schemas in `packages/trpc/server/routers/viewer/assistantAccess/principal/` (`list.handler.ts`, `invite.handler.ts` + `invite.schema.ts`, `resend.handler.ts` + `.schema.ts`, `cancelInvitation.handler.ts` + `.schema.ts`) and register them in `_router.tsx`. Foreign ids return `NOT_FOUND`
- [ ] T030 [P] [US1] Add `assistant.list` handler in `packages/trpc/server/routers/viewer/assistantAccess/assistant/list.handler.ts` and register it
- [ ] T031 [US1] Create the invitation page `apps/web/app/(use-page-wrapper)/assistant-access/invite/[token]/page.tsx` (flag check → `notFound()`; signed out → redirect to `/auth/login?callbackUrl=…`; invalid token → generic message; `GET` never mutates) and the `acceptInvitation(token)` server action in `apps/web/app/(use-page-wrapper)/assistant-access/invite/[token]/actions.ts` per contracts/http-routes.md § Invitation accept (matching-email branch; redirects to `/settings/my-account/assistants?tab=people-i-assist&prefs={id}`)
- [ ] T032 [P] [US1] Create the view `apps/web/modules/assistant-access/views/invite-view.tsx` (principal name, level, label, Accept button, invalid state)
- [ ] T033 [US1] Create `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` (flag check in `page.tsx`) and `apps/web/modules/assistant-access/views/assistants-settings-view.tsx` with the "My assistants" and "People I assist" tabs
- [ ] T034 [P] [US1] Create `apps/web/modules/assistant-access/components/InviteAssistantDialog.tsx` (email, level limited to the instance max, label) and `apps/web/modules/assistant-access/components/PrincipalDelegationList.tsx` (active and pending rows with join code, expiry, resend, cancel)
- [ ] T035 [P] [US1] Create `apps/web/modules/assistant-access/components/PeopleIAssistList.tsx` (principal, level, label; actions are added in later stories)
- [ ] T036 [P] [US1] Create tRPC hooks in `apps/web/modules/assistant-access/hooks/usePrincipalDelegations.ts` and `apps/web/modules/assistant-access/hooks/useAssistantDelegations.ts`
- [ ] T037 [US1] Add the "Assistants" entry under My account in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, shown only when the flag is on
- [ ] T038 [P] [US1] Add US1 strings (invite dialog, list, invite page, email subjects/bodies, errors `assistant_invite_self`, `assistant_already_active`, `assistant_level_above_max`, `assistant_limit_reached`) to `packages/i18n/locales/en/common.json`
- [ ] T039 [US1] Unit tests for the US1 handlers in `packages/trpc/server/routers/viewer/assistantAccess/principal/invite.handler.test.ts` (flag off → `NOT_FOUND`, error mapping)
- [ ] T040 [US1] Verify, and fix if needed, that the signup link on `apps/web/modules/auth/login-view.tsx` keeps `callbackUrl` so a new user returns to the invite page (FR-013, recorded decision 7)

**Checkpoint**: US1 works on its own (quickstart.md S1).

---

## Phase 4: User Story 2 – Assistant joins from another address or with a code, and the principal approves (Priority: P1)

**Goal**: Non-matching link acceptance and code entry go to "awaiting approval"; the principal approves or rejects; code guessing is rate-limited (D1).

**Independent Test**: User A invites `x@example.com`; user C enters the code; C has no access until A approves and has access right after (quickstart.md S2).

### Tests for User Story 2

- [ ] T041 [P] [US2] Unit tests in `packages/features/assistant-access/services/AssistantInvitationService.join.test.ts`: non-matching link → `AWAITING_APPROVAL`; code → `AWAITING_APPROVAL`; approve requires the displayed `requesterId` (`CONFLICT assistant_request_changed`); reject → `PENDING` with a new code and the same link; expired/cancelled/used → generic invalid; the per-account and instance-wide lockouts, including that a correct code is refused while locked
- [ ] T042 [P] [US2] Integration test in `packages/features/assistant-access/repositories/PrismaAssistantJoinCodeAttemptRepository.integration-test.ts`: attempts are counted inside the lookup transaction, so parallel guesses cannot exceed the limit
- [ ] T043 [P] [US2] Playwright test `apps/web/playwright/assistant-access/join-with-code.e2e.ts` (quickstart.md S2 steps 1–5)

### Implementation for User Story 2

- [ ] T044 [P] [US2] Implement `packages/features/assistant-access/repositories/PrismaAssistantJoinCodeAttemptRepository.ts` (`create`, `countFailuresByUserSince`, `countFailuresSince`, `deleteOlderThan`) for data-model.md `AssistantJoinCodeAttempt.userId`, `AssistantJoinCodeAttempt.succeeded`, `AssistantJoinCodeAttempt.createdAt`, plus its DI module
- [ ] T045 [US2] Extend `packages/features/assistant-access/services/AssistantInvitationService.ts` with the non-matching branch of `acceptByLink`, `joinWithCode` (R10 counters from T002, `retryAfterSeconds`, warn log on instance lockout), `approve` and `reject`, setting data-model.md `AssistantDelegation.requesterId`, `AssistantDelegation.requestedVia`, `AssistantDelegation.requestedAt` and, on reject, a new data-model.md `AssistantDelegation.joinCodeHash` / `AssistantDelegation.joinCodeEncrypted`. Logs accepted-by-code, approved, rejected, failed attempt and lockout (FR-055)
- [ ] T046 [P] [US2] Add template `packages/emails/templates/assistant-awaiting-approval-email.ts` (requester name and account email, method, invited address, Review button only) and wire it in `packages/emails/assistant-access-email-service.ts`
- [ ] T047 [P] [US2] Add `principal.approve` and `principal.reject` handlers and schemas in `packages/trpc/server/routers/viewer/assistantAccess/principal/` and register them
- [ ] T048 [P] [US2] Add `assistant.joinWithCode` handler and schema (`^\d{6}$`) in `packages/trpc/server/routers/viewer/assistantAccess/assistant/joinWithCode.{handler,schema}.ts` and register it
- [ ] T049 [US2] Extend the server action in `apps/web/app/(use-page-wrapper)/assistant-access/invite/[token]/actions.ts` and `apps/web/modules/assistant-access/views/invite-view.tsx` with the "Waiting for {principal} to approve" state
- [ ] T050 [P] [US2] Create `apps/web/modules/assistant-access/components/JoinWithCodeDialog.tsx` and add it plus the pending-requests list to `apps/web/modules/assistant-access/components/PeopleIAssistList.tsx`
- [ ] T051 [P] [US2] Add awaiting-approval rows with Approve/Reject (passing the displayed `requesterId`) to `apps/web/modules/assistant-access/components/PrincipalDelegationList.tsx`
- [ ] T052 [P] [US2] Add US2 strings (waiting state, join dialog, approval row, `assistant_code_locked`, `assistant_request_changed`, email) to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 – Assistant handles every principal's requests from one inbox (Priority: P1)

**Goal**: A combined inbox across principals, with booking actions scoped to the owner's delegation to this assistant, attributed to the assistant in booking history and in attendee emails ("on behalf of").

**Independent Test**: Two principals each delegate to one assistant and each have an unconfirmed booking; the assistant sees both and confirms both; booking history records the assistant and attendee emails say "on behalf of" (quickstart.md S3).

### Tests for User Story 3

- [ ] T053 [P] [US3] Unit tests in `packages/features/assistant-access/services/AssistantBookingScopeService.test.ts`: allowed only for the booking's current owner's `ACTIVE` delegation to this assistant; refused for another principal's booking, ended delegation, locked user, flag off, effective level below the action's required level (R5, SC-008)
- [ ] T054 [P] [US3] Unit tests in `packages/features/assistant-access/services/AssistantInboxService.test.ts`: filters, principal ids intersected with active delegations (tampered ids dropped), keyset pagination, the 7-day cancelled window, assistant's own bookings excluded
- [ ] T055 [P] [US3] Unit tests in a new `packages/features/booking-audit/lib/service/__tests__/BookingAuditTaskerProducerService.test.ts`: an audit with `context.assistant` and the flag on passes the org gate; every audit without `context.assistant` is still skipped (plan.md Risks)
- [ ] T056 [P] [US3] Unit tests for the "on behalf of" line in `packages/emails/templates/attendee-actedBy.test.ts`: present in the 7 templates when `actedBy` is set, absent otherwise
- [ ] T057 [P] [US3] Playwright test `apps/web/playwright/assistant-access/inbox.e2e.ts` (quickstart.md S3, including the tamper call in step 4)

### Implementation for User Story 3

- [ ] T058 [P] [US3] Add `packages/lib/dto/AssistantInboxRowDto.ts` (data-model.md § DTOs) and `packages/features/assistant-access/lib/AssistantActionContext.ts` (type per research.md R7)
- [ ] T059 [US3] Implement `packages/features/assistant-access/services/AssistantBookingScopeService.ts` (`assertCanAct`, `loadPrincipalSessionUser` using the same select as `getUserSession`), reading data-model.md `AssistantDelegation.status` and `AssistantDelegation.level` together with data-model.md `AssistantAccessInstanceSettings.maxLevel` uncached (R12), with DI files `packages/features/assistant-access/di/AssistantBookingScopeService.{module,container}.ts`. Throws `ErrorWithCode` `assistant_booking_not_delegated`
- [ ] T060 [US3] Add an inbox query method (`findManyForInbox` by owner ids, status/date filter, keyset on `(startTime, id)`, row fields only) to `packages/features/bookings/repositories/BookingRepository.ts` and implement `packages/features/assistant-access/services/AssistantInboxService.ts` with DI files (R18, FR-030, FR-034)
- [ ] T061 [US3] Extend the audit context schema in `packages/features/booking-audit/lib/dto/types.ts` with optional `assistant` per data-model.md `BookingAudit.context`
- [ ] T062 [US3] Bypass the organization/`booking-audit` gate only when `context.assistant` is set and the flag is on, in `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts` and `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts` (R7)
- [ ] T063 [US3] Add optional `actedBy` (data-model.md `CalendarEvent.actedBy`) to `packages/types/Calendar.d.ts`
- [ ] T064 [US3] Render the `assistant_acted_on_behalf` line when `actedBy` is set in `packages/emails/templates/attendee-scheduled-email.ts`, `attendee-declined-email.ts`, `attendee-cancelled-email.ts`, `attendee-rescheduled-email.ts`, `attendee-was-requested-to-reschedule-email.ts`, `attendee-location-change-email.ts` and `attendee-add-guests-email.ts` (contracts/emails.md § Changes to existing attendee emails; organizer emails get the same line)
- [ ] T065 [US3] Add an optional `assistantAction?: AssistantActionContext` parameter that sets `calEvent.actedBy` (inbox/chat modes) and queues a `BookingAudit` entry via `BookingAuditTaskerProducerService` (actor and `impersonatedBy` per R7) to `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/features/bookings/lib/handleConfirmation.ts` (confirm and decline)
- [ ] T066 [US3] Thread the same `assistantAction` parameter through `packages/features/bookings/lib/handleCancelBooking.ts`, `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`, `packages/trpc/server/routers/viewer/bookings/addGuests.handler.ts`, `packages/trpc/server/routers/viewer/bookings/editLocation.handler.ts` and `packages/features/handleMarkNoShow.ts`. Behaviour is unchanged when the parameter is absent (plan.md G11)
- [ ] T067 [US3] Add `inbox.list`, `inbox.confirm`, `inbox.decline`, `inbox.cancel`, `inbox.requestReschedule`, `inbox.addGuests`, `inbox.editLocation` (credential must belong to the principal), `inbox.markNoShow` and `inbox.rescheduleUrl` handlers and schemas in `packages/trpc/server/routers/viewer/assistantAccess/inbox/` following the 4-step flow in contracts/trpc-assistant-access.md § Inbox, returning `CONFLICT assistant_booking_already_handled` with `{ by, at }` for non-pending bookings; register them
- [ ] T068 [US3] Add `touchLastActivity` (throttled per data-model.md `AssistantDelegation.lastActivityAt`) to `packages/features/assistant-access/services/AssistantDelegationService.ts` and call it from the inbox mutations
- [ ] T069 [US3] Let the booking owner read assistant-attributed entries for non-organization bookings in `packages/features/booking-audit/lib/service/BookingAuditAccessService.ts` and `packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts`; render "by {assistant} (assistant)" when `context.assistant` is set in `apps/web/modules/booking-audit/components/BookingHistory.tsx` (FR-053)
- [ ] T070 [US3] Create `apps/web/app/(use-page-wrapper)/assistant-inbox/page.tsx` (flag check; `notFound()` without an active delegation, FR-029) and `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx` (filters: principal multi-select, status, date range; default all principals + "Needs action")
- [ ] T071 [P] [US3] Create `apps/web/modules/assistant-access/components/InboxRow.tsx` (principal name and avatar, `availableActions`) and dialogs reusing existing booking dialogs where possible: `apps/web/modules/assistant-access/components/InboxActionDialogs.tsx` (decline reason, cancel reason, request reschedule, add guests, change location, mark no-show)
- [ ] T072 [P] [US3] Create `apps/web/modules/assistant-access/hooks/useAssistantInbox.ts` (list query + mutations)
- [ ] T073 [US3] Add the top-level "Assistant Inbox" nav item, visible only to users with at least one active delegation and the flag on, in `apps/web/modules/shell/navigation/Navigation.tsx` and `apps/web/modules/shell/navigation/useShouldDisplayNavigationItem.ts`
- [ ] T074 [P] [US3] Add US3 strings (inbox, filters, actions, `assistant_acted_on_behalf`, `assistant_action_*`, `assistant_booking_not_delegated`, `assistant_booking_already_handled`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1–US3 work; assistant actions are attributed (SC-006).

---

## Phase 6: User Story 4 – Principal removes an assistant and access ends immediately (Priority: P1)

**Goal**: Remove, leave, change level, lock and delete end or narrow access on the next request, with emails.

**Independent Test**: Remove an active assistant; the assistant's next inbox request no longer lists the principal and actions on that principal's bookings are refused; the "removed" email is sent. Acting-as revocation is checked in T088 (recorded decision 1).

### Tests for User Story 4

- [ ] T075 [P] [US4] Unit tests in `packages/features/assistant-access/services/AssistantDelegationService.test.ts`: `remove` → `REVOKED`, `leave` → `LEFT`, `endAllForUser` → `ENDED` with reason; each clears `activePairKey`, sets `endedAt` and sends the right email; `changeLevel` refuses above the instance max; `updateLabel`; terminal states are never reopened
- [ ] T076 [P] [US4] Playwright test `apps/web/playwright/assistant-access/revocation.e2e.ts` (quickstart.md S4 for the inbox side: remove, leave, lock, flag off and back on)

### Implementation for User Story 4

- [ ] T077 [US4] Implement `changeLevel`, `updateLabel`, `remove`, `leave` and `endAllForUser(userId, reason)` in `packages/features/assistant-access/services/AssistantDelegationService.ts` per the transitions in data-model.md § AssistantDelegation (data-model.md `AssistantDelegation.status`, `AssistantDelegation.endedReason`, `AssistantDelegation.activePairKey`, `AssistantDelegation.endedAt`, `AssistantDelegation.level`, `AssistantDelegation.label`), with level-change/removal/leave logs (FR-055)
- [ ] T078 [P] [US4] Add templates `packages/emails/templates/assistant-removed-email.ts`, `packages/emails/templates/assistant-left-email.ts` and `packages/emails/templates/assistant-level-changed-email.ts` (contracts/emails.md) and wire them in `packages/emails/assistant-access-email-service.ts`
- [ ] T079 [P] [US4] Add `principal.changeLevel`, `principal.updateLabel`, `principal.remove` handlers/schemas in `packages/trpc/server/routers/viewer/assistantAccess/principal/` and `assistant.leave` in `packages/trpc/server/routers/viewer/assistantAccess/assistant/`; register them
- [ ] T080 [US4] Call `AssistantDelegationService.endAllForUser(userId, "account_locked")` from `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts` (when locking) and `packages/features/api-keys-legacy/api-keys/lib/autoLock.ts`; update `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.test.ts` (R20)
- [ ] T081 [US4] Call `endAllForUser(userId, "account_deleted")` before deletion in `packages/features/users/lib/deleteUser.ts` so the removed/left emails go out before the cascade (R20)
- [ ] T082 [P] [US4] Add change level, edit label and remove actions to `apps/web/modules/assistant-access/components/PrincipalDelegationList.tsx`, and Leave to `apps/web/modules/assistant-access/components/PeopleIAssistList.tsx`
- [ ] T083 [P] [US4] Add US4 strings (actions, confirmations, emails) to `packages/i18n/locales/en/common.json`

**Checkpoint**: All P1 stories (US1–US4) are complete: the MVP.

---

## Phase 7: User Story 5 – Assistant acts as the principal within their level (Priority: P2)

**Goal**: Switch into a principal via a signed cookie; enforce levels on the server in three layers (edge, tRPC, page/route), deny by default; banner and nav filtering; no chaining.

**Independent Test**: At each level, switch in, call one allowed and one forbidden action of each kind directly; allowed ones succeed and are attributed with the assistant as impersonator, forbidden ones are refused (quickstart.md S5).

### Tests for User Story 5

- [ ] T084 [P] [US5] Unit tests in `packages/features/assistant-access/services/ActingAsResolverService.test.ts` for every outcome in contracts/acting-as-policy.md §4 (`invalid_cookie`, `flag_off`, `revoked`/`left`/`expired`/`ended`, `account_locked`, `account_deleted`) and for downgrade narrowing the effective level without ending
- [ ] T085 [P] [US5] Create `packages/trpc/server/middlewares/actingAs/procedurePolicy.test.ts`: walks `appRouter._def.procedures` and fails if any authenticated procedure has no entry, or an entry names a non-existent path (R4)
- [ ] T086 [P] [US5] Unit tests in `packages/trpc/server/middlewares/actingAs/actingAsMiddleware.test.ts`: missing/deny/too-low → `FORBIDDEN`; `self` keeps the assistant; allowed → `ctx.user` and `ctx.session.user` are the principal and `ctx.actingAs` is set; ended → cookie cleared with reason; mutations log `assistant_access.acting_as.mutation`; admin middlewares refuse while acting as
- [ ] T087 [P] [US5] Unit tests for the edge gate in the existing `apps/web/proxy.test.ts`: with the cookie, non-listed `/api/*` → 403 JSON, non-listed private page → redirect, listed paths pass, no cookie → unchanged
- [ ] T088 [P] [US5] Playwright test `apps/web/playwright/assistant-access/acting-as-levels.e2e.ts`: the full matrix in quickstart.md S5 with direct tRPC/HTTP calls carrying the cookie, downgrade mid-session, and removal while acting as (US4 scenarios 1 and 5, SC-007, SC-008)

### Implementation for User Story 5

- [ ] T089 [US5] Implement `packages/features/assistant-access/services/ActingAsResolverService.ts` (`resolve({ sessionUserId, cookie })`, uncached, one query via `findByIdIncludeUsers` plus uncached data-model.md `AssistantAccessInstanceSettings.maxLevel`; requires non-null data-model.md `AssistantDelegation.assistantId` matching the session user) with DI files (R3)
- [ ] T090 [US5] Create `apps/web/app/api/assistant-access/acting-as/route.ts` (`POST` switch in/switch to another principal with same-origin check, only the session user's own `ACTIVE` delegations (FR-026), sets the cookie; `DELETE` clears it; logs switch in/out) per contracts/http-routes.md
- [ ] T091 [US5] Create `packages/trpc/server/middlewares/actingAs/procedurePolicy.ts` with `ACTING_AS_PROCEDURE_POLICY` exactly as classified in contracts/acting-as-policy.md §1 (exact paths, missing = deny)
- [ ] T092 [US5] Create `packages/trpc/server/middlewares/actingAs/actingAsMiddleware.ts` and pipe it into `isAuthed` in `packages/trpc/server/middlewares/sessionMiddleware.ts`; make `isAdminMiddleware` and `isOrgAdminMiddleware` refuse when `ctx.actingAs` is set; add `actingAs` to the tRPC context type
- [ ] T093 [P] [US5] Add `actingAs.current` and `actingAs.listTargets` handlers in `packages/trpc/server/routers/viewer/assistantAccess/actingAs/` (policy `self`) and register them
- [ ] T094 [US5] Create `packages/features/auth/lib/getActingAsAwareSession.ts` (`{ requiredLevel }` → principal session, redirect to `/bookings/upcoming?acting_as_blocked=1`, or clear cookie and redirect with `acting_as_ended={reason}`), contracts/acting-as-policy.md §2
- [ ] T095 [US5] Call `getActingAsAwareSession` with the level from contracts/acting-as-policy.md §2 in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`, `(main-nav)/booking/[uid]/page.tsx`, `(main-nav)/availability/page.tsx`, `(main-nav)/availability/[schedule]/page.tsx`, `(main-nav)/availability/troubleshoot/page.tsx`, `settings/(settings-layout)/my-account/out-of-office/page.tsx`, `(main-nav)/event-types/page.tsx`, `(main-nav)/event-types/[type]/page.tsx` and `settings/(settings-layout)/my-account/calendars/page.tsx` (all under `apps/web/app/(use-page-wrapper)/`)
- [ ] T096 [US5] Replace `getServerSession` with `getActingAsAwareSession` (level per contracts/acting-as-policy.md §3, attribution `mode: "acting_as"`) in `apps/web/app/api/cancel/route.ts`, `apps/web/pages/api/book/event.ts`, `apps/web/pages/api/book/recurring-event.ts` and `apps/web/app/api/availability/calendar/route.ts`; request/response formats unchanged
- [ ] T097 [US5] Add the edge gate to `apps/web/proxy.ts` (private-app prefixes and the union allow-list of contracts/acting-as-policy.md §2–§3), and clear `calcom-acting-as` next to the session cookie on sign-out
- [ ] T098 [US5] Pass `assistantAction = { mode: "acting_as", … }` from `ctx.actingAs` in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `requestReschedule.handler.ts`, `editLocation.handler.ts`, `addGuests.handler.ts` and `packages/trpc/server/routers/loggedInViewer/markNoShow.handler.ts`
- [ ] T099 [P] [US5] Add `redactMeForActingAs()` to `packages/trpc/server/routers/viewer/me/get.handler.ts` (removes security, identity-provider, secondary-email, API and billing fields when `ctx.actingAs` is set) with a test in `packages/trpc/server/routers/viewer/me/get.handler.test.ts`
- [ ] T100 [P] [US5] Refuse app/credential and webhook field changes while acting as in `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts`, with a test
- [ ] T101 [P] [US5] Apply `toBusyOnly()` (T018) to busy results when `ctx.actingAs` is set in `packages/trpc/server/routers/viewer/availability/user.handler.ts` and `packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts` (FR-036), with tests asserting no title survives
- [ ] T102 [US5] Add the new `viewer.travelSchedules.update` procedure in `packages/trpc/server/routers/viewer/travelSchedules/update.{handler,schema}.ts` (same validation as the travel-schedule part of `me.updateProfile`), register it in `packages/trpc/server/routers/viewer/travelSchedules/_router.tsx`, and switch `apps/web/components/settings/TravelScheduleModal.tsx` to it; add a "Manage travel schedules" button on the default schedule page in `apps/web/modules/availability/[schedule]/`
- [ ] T103 [US5] Audit every handler allow-listed in `procedurePolicy.ts` for reads of `ctx.session.user` instead of `ctx.user` and fix any found (plan.md Risks); record the result in the PR description
- [ ] T104 [P] [US5] Create `apps/web/modules/assistant-access/components/ActingAsBanner.tsx` (principal name, level, Switch back) and render it on every page from `apps/web/modules/shell/Shell.tsx`; show the ended-reason toast from `acting_as_ended` / tRPC errors
- [ ] T105 [P] [US5] Filter nav items to the effective level while acting as in `apps/web/modules/shell/navigation/Navigation.tsx` (FR-025), and add "Act as…" (or "Switch to…" while acting as) to `apps/web/modules/shell/user-dropdown/UserDropdown.tsx` using `actingAs.listTargets` and the cookie route; hide connect/disconnect controls on the calendars settings page while acting as
- [ ] T106 [P] [US5] Create `apps/web/modules/assistant-access/hooks/useActingAs.ts` (current state, switch in/out via `fetch` to the cookie route, then reload)
- [ ] T107 [P] [US5] Add US5 strings (banner, menu, `assistant_acting_as_ended_{reason}` for every reason, `assistant_acting_as_forbidden`, blocked-page message) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Acting-as is enforced on the server at every level (SC-008).

---

## Phase 8: User Story 6 – Assistant receives chat notifications and acts on them safely (Priority: P2)

**Goal**: Per-delegation chat channels with an admin destination policy (SSRF-safe delivery), retries, privacy toggle, signed-in chat action page, and the daily digest.

**Independent Test**: Point a delegation's channel at a test receiver; create a request; check message format and content; following the Accept link signed out changes nothing; signed in as the assistant, pressing Confirm does (quickstart.md S6).

### Tests for User Story 6

- [ ] T108 [P] [US6] Unit tests in `packages/features/assistant-access/lib/delivery/ChatDestinationPolicy.test.ts` covering every row of the policy table in contracts/chat-payloads.md (IPv4, IPv6, IPv4-mapped, CIDR and hostname allow-listing, always-refused hosts, userinfo URLs, schemes)
- [ ] T109 [P] [US6] Unit tests in `packages/features/assistant-access/lib/delivery/SafeWebhookClient.test.ts` against a local test server with an injected fake resolver: refused address never connects, redirect to a refused address stops, 5-hop limit, `redirect_method_change`, timeouts, 2,048-byte cap, only the two allowed headers sent (no environment bypass, R22)
- [ ] T110 [P] [US6] Snapshot tests per channel kind in `packages/features/assistant-access/lib/chat/formatters/formatters.test.ts`, including escaping and the attendee-details-off shape
- [ ] T111 [P] [US6] Unit tests in `packages/features/assistant-access/services/ChatActionLinkService.test.ts` (usable-link rules from data-model.md § AssistantChatActionLink, decision must match action, already-handled returns who/when, single use) and `packages/features/assistant-access/tasks/assistantChatDelivery.test.ts` (send-time re-check skips ended delegations, flag off, unsubscribed; policy refusal not retried)
- [ ] T112 [P] [US6] Unit tests in `packages/features/assistant-access/services/AssistantDigestService.test.ts` (07:00 window including +05:45 and DST days, fallback time zone, one email per day, nothing to list → no email)
- [ ] T113 [P] [US6] Playwright test `apps/web/playwright/assistant-access/chat-notifications.e2e.ts` (quickstart.md S6; the receiver runs on the CI host's private-interface address added to the allow-list in setup, R22)

### Implementation for User Story 6

- [ ] T114 [P] [US6] Implement `packages/features/assistant-access/lib/delivery/ChatDestinationPolicy.ts` (pure, `ipaddr.js`, R11) using data-model.md `AssistantAccessInstanceSettings.allowedHostnames` and `AssistantAccessInstanceSettings.allowedCidrs`
- [ ] T115 [US6] Implement `packages/features/assistant-access/lib/delivery/SafeWebhookClient.ts` on `node:http`/`node:https` with the guarded `lookup`, manual redirects and limits from contracts/chat-payloads.md § Delivery envelope (depends on T114)
- [ ] T116 [P] [US6] Implement `packages/features/assistant-access/repositories/PrismaAssistantNotificationDeliveryRepository.ts` (create, count samples per user since, delete older than) for data-model.md `AssistantNotificationDelivery.*` and data-model.md `AssistantDigestState.lastSentLocalDate`, plus DI modules; and extend `AssistantDelegationService` (T077) to call `tasker.cancelWithReference("assistant-delegation:{id}", "assistantChatDelivery")` on every transition out of `ACTIVE` (recorded decision 2)
- [ ] T117 [US6] Add `updatePreferences` (save-time policy check with fresh DNS; encrypt URL; store host) to `packages/features/assistant-access/services/AssistantNotificationService.ts` for data-model.md `AssistantNotificationPreference.channelKind`, `AssistantNotificationPreference.webhookUrlEncrypted`, `AssistantNotificationPreference.webhookHost`, `AssistantNotificationPreference.digestEnabled`, `AssistantNotificationPreference.notifyOnRequest`, `AssistantNotificationPreference.notifyOnCancel`, `AssistantNotificationPreference.notifyOnReschedule`, and `sendSample` (rate limit from T002, delivery log `SAMPLE`, returns `{ httpStatus, bodyExcerpt }`), with DI files
- [ ] T118 [P] [US6] Add `assistant.updatePreferences` and `assistant.sendSample` handlers/schemas in `packages/trpc/server/routers/viewer/assistantAccess/assistant/` and `principal.setChatPrivacy` (data-model.md `AssistantPrincipalSettings.includeAttendeeDetailsInChat`) in `.../principal/`; register them
- [ ] T119 [P] [US6] Add optional `showInNotifications` (data-model.md `EventType.bookingFields`, R15a) to the field schema in `packages/features/form-builder/schema.ts` and a "Show in notifications" toggle in the booking-question editor under `packages/features/form-builder/`
- [ ] T120 [P] [US6] Implement `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts` (common model from contracts/chat-payloads.md; assistant's locale, principal's time zone; attendee/answers omitted when the principal turned details off)
- [ ] T121 [P] [US6] Implement formatters `slack.ts`, `googleChat.ts`, `msTeams.ts`, `mattermost.ts`, `rocketChat.ts`, `zulip.ts`, `genericJson.ts` in `packages/features/assistant-access/lib/chat/formatters/` per contracts/chat-payloads.md § Per-kind payloads
- [ ] T122 [US6] Implement `packages/features/assistant-access/repositories/PrismaAssistantChatActionLinkRepository.ts` and `packages/features/assistant-access/services/ChatActionLinkService.ts` (create accept/decline links per data-model.md `AssistantChatActionLink.expiresAt`; resolve; `perform` with the booking row locked `FOR UPDATE`, setting data-model.md `AssistantChatActionLink.usedAt` and `AssistantChatActionLink.usedById`; calls the confirm handler with `mode: "chat"` or no context when the principal acts), with DI files
- [ ] T123 [US6] Register task type `assistantChatDelivery` (data-model.md `Task`; payload and config in contracts/http-routes.md § Cron and tasks) in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, and implement the handler `packages/features/assistant-access/tasks/assistantChatDelivery.ts` (send-time re-checks, build, send, delivery log with data-model.md `AssistantNotificationDelivery.attempt`, `.outcome`, `.httpStatus`, `.latencyMs`, `.errorCode`; structured log without URL/token)
- [ ] T124 [US6] Add `enqueueForBooking({ bookingId, event })` to `AssistantNotificationService` (one task per subscribed `ACTIVE` delegation, `referenceUid = "assistant-delegation:{id}"`) and call it after unconfirmed booking creation and reschedule in `packages/features/bookings/lib/service/RegularBookingService.ts` (and `RecurringBookingService.ts` for recurring requests) and after cancellation in `packages/features/bookings/lib/handleCancelBooking.ts`, only when the flag is on
- [ ] T125 [US6] Add `chatAction.perform` handler/schema in `packages/trpc/server/routers/viewer/assistantAccess/chatAction/` and register it
- [ ] T126 [US6] Create `apps/web/app/(use-page-wrapper)/assistant-access/booking-action/[token]/page.tsx` (read-only; sign-in redirect; generic invalid message; already-handled state; `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`) and `apps/web/modules/assistant-access/views/booking-action-view.tsx` (Confirm or Decline with reason)
- [ ] T127 [US6] Implement `packages/features/assistant-access/services/AssistantAccessSettingsService.ts` `updateInstanceSettings` (CIDR validation, forbidden ranges, cap lowering of data-model.md `AssistantDelegation.level` above data-model.md `AssistantAccessInstanceSettings.maxLevel` in one transaction, level-changed emails from T078, records data-model.md `AssistantAccessInstanceSettings.updatedById`) and `admin.getSettings` / `admin.updateSettings` handlers in `packages/trpc/server/routers/viewer/assistantAccess/admin/` on `authedAdminProcedure` (recorded decision 3)
- [ ] T128 [US6] Create `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` and `apps/web/modules/assistant-access/views/admin-assistant-access-view.tsx`, and link it from the admin settings nav in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`
- [ ] T129 [P] [US6] Create `apps/web/modules/assistant-access/components/NotificationPreferencesDialog.tsx` (channel kind, URL, digest, events, Send a sample message with status and `<pre>` text excerpt), open it from `PeopleIAssistList.tsx` and from the `prefs` query parameter after acceptance (FR-014)
- [ ] T130 [P] [US6] Add the "Include attendee details in chat" toggle to `apps/web/modules/assistant-access/views/assistants-settings-view.tsx`
- [ ] T131 [US6] Implement `packages/features/assistant-access/services/AssistantDigestService.ts` (R16) with DI files, template `packages/emails/templates/assistant-daily-digest-email.ts` wired in `packages/emails/assistant-access-email-service.ts`, and cron route `apps/web/app/api/cron/assistant-digest/route.ts` (`CRON_API_KEY` pattern of `apps/web/app/api/cron/webhookTriggers/route.ts`); add the 15-minute schedule to `apps/web/vercel.json`
- [ ] T132 [P] [US6] Add US6 strings (preferences, sample result, destination error, chat message texts, booking-action page, admin page, digest email) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Chat delivery is SSRF-safe (SC-009) and chat links never act without a signed-in confirm (D4).

---

## Phase 9: User Story 7 – Principal reviews assistant activity and manages assistants (Priority: P3)

**Goal**: Assistant activity view (90 days) and a complete principal list (last activity, chat host, privacy setting).

**Independent Test**: An assistant does one inbox action and one acting-as action; both appear in the principal's Assistant activity, attributed to the assistant (quickstart.md S7 step 1).

### Tests for User Story 7

- [ ] T133 [P] [US7] Integration test in `packages/features/assistant-access/services/AssistantActivityService.integration-test.ts`: entries from current and former assistants within 90 days, newest first, cursor pagination, other principals' entries excluded
- [ ] T134 [P] [US7] Playwright test `apps/web/playwright/assistant-access/activity.e2e.ts`

### Implementation for User Story 7

- [ ] T135 [US7] Add `findManyByAssistantPrincipalUuid` (uses the expression index on data-model.md `BookingAudit.context`) to `packages/features/booking-audit/lib/repository/PrismaBookingAuditRepository.ts` (and `IBookingAuditRepository.ts`) and implement `packages/features/assistant-access/services/AssistantActivityService.ts` with DI files (FR-054)
- [ ] T136 [P] [US7] Add `principal.activity` handler/schema in `packages/trpc/server/routers/viewer/assistantAccess/principal/` and register it
- [ ] T137 [US7] Create `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/activity/page.tsx` and `apps/web/modules/assistant-access/views/assistant-activity-view.tsx` (mode shown: inbox / chat / acting as)
- [ ] T138 [P] [US7] Show "assistant since", last activity (data-model.md `AssistantDelegation.lastActivityAt`), chat destination host or "none" (data-model.md `AssistantNotificationPreference.webhookHost`) and an "Assistant activity" link in `apps/web/modules/assistant-access/components/PrincipalDelegationList.tsx` (FR-015)
- [ ] T139 [P] [US7] Add US7 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Principals can see what assistants did (G5).

---

## Phase 10: User Story 8 – Assistant checks a principal's free time before rescheduling (Priority: P3)

**Goal**: A busy-only week view per principal in the inbox.

**Independent Test**: The principal has an external event titled "Doctor appointment"; the assistant's Calendar tab shows a "Busy" block with no title, and the `calendar.week` response contains no title in `busy[]` (quickstart.md S7 step 2).

### Tests for User Story 8

- [ ] T140 [P] [US8] Unit test in `packages/features/assistant-access/services/AssistantCalendarViewService.test.ts`: the serialized output has no `title`, `description`, `location`, `attendees` or `source` key inside `busy[]`; no active delegation → `NOT_FOUND`

### Implementation for User Story 8

- [ ] T141 [P] [US8] Add `packages/lib/dto/AssistantBusyWeekDto.ts` (data-model.md § DTOs)
- [ ] T142 [US8] Implement `packages/features/assistant-access/services/AssistantCalendarViewService.ts` (scope check at any level like R5; working hours and date overrides from the default schedule; the principal's Cal.diy bookings; external busy times from `getBusyCalendarTimes` mapped by `toBusyOnly()`) with DI files
- [ ] T143 [US8] Add `calendar.week` handler/schema in `packages/trpc/server/routers/viewer/assistantAccess/calendar/` and register it
- [ ] T144 [US8] Create `apps/web/modules/assistant-access/components/PrincipalCalendarTab.tsx` (week view, "Busy" labels) and add per-principal tabs to `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx`
- [ ] T145 [P] [US8] Add US8 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All eight stories work independently.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T146 Create `apps/web/app/api/cron/assistant-access-maintenance/route.ts` (hourly; expire invitations per data-model.md `AssistantDelegation.expiresAt` and clear codes; delete old rows per data-model.md `AssistantJoinCodeAttempt.createdAt`, `AssistantNotificationDelivery.createdAt`, `AssistantChatActionLink.expiresAt`) and add the schedule to `apps/web/vercel.json` (contracts/http-routes.md § Cron and tasks)
- [ ] T147 [P] Add a seeding fixture for 14 principals × 50 upcoming bookings in `apps/web/playwright/assistant-access/fixtures/inboxLoad.ts` and measure `inbox.list` first-page p95 (< 2 s, SC-004); add a booking index only if the measurement requires it (R18)
- [ ] T148 [P] Security review pass against SC-008 – SC-011: grep the new code for logging of tokens, codes or webhook URLs (FR-055), for `include:` in Prisma queries, and for any `credential.key` selection; fix any findings
- [ ] T149 [P] Confirm every new UI string uses `t()` and exists in `packages/i18n/locales/en/common.json` (FR-057)
- [ ] T150 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/assistant-access packages/trpc/server/middlewares/actingAs`, and `VITEST_MODE=integration yarn test packages/features/assistant-access`; check ≥ 80% coverage on new code
- [ ] T151 Walk through quickstart.md S1–S8 manually and record any deviation as a follow-up task in this file
- [ ] T152 Split the work into the 10-PR stack in research.md R21 (each under 500 lines / 10 code files, draft PRs, mergeable with the flag off); PR 4 (acting-as enforcement) must merge before any UI that lets users start acting as

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on US1 (extends `AssistantInvitationService`, the invite page and the settings view)
- **US3 (Phase 5)**: depends on Foundational; needs active delegations, which tests can seed directly. In practice runs after US1
- **US4 (Phase 6)**: depends on US1 (settings UI, `AssistantDelegationService`)
- **US5 (Phase 7)**: depends on US3 (`assistantAction` threading, T065–T066) and US4 (revocation emails, verified in T088)
- **US6 (Phase 8)**: depends on US3 (confirm path with `mode: "chat"`, scope service) and US4 (delegation end hook T116, level-changed email T078)
- **US7 (Phase 9)**: depends on US3 (audit entries); acting-as entries need US5
- **US8 (Phase 10)**: depends on US3 (inbox view) and T018
- **Polish (Phase 11)**: after the desired stories

### Story completion order

```text
Setup → Foundational → US1 → US2
                        ├──→ US3 ──┬──→ US5 ──→ US7
                        └──→ US4 ──┤
                                   └──→ US6
                             US3 ──→ US8
```

### Within each story

- Tests first; they must fail before implementation
- DTOs/repositories → services → DI → tRPC handlers → pages/views → nav/strings
- Tasks touching the same file run in order (for example T025 → T045 in `AssistantInvitationService.ts`; T028 → T068 → T077 → T116 in `AssistantDelegationService.ts`)

---

## Parallel Examples

### Phase 2

```text
T007 seed migration | T008 flag config | T010 base DTOs | T011 delegation DTOs
T012 delegation repo | T013 settings repo | T014 preferences repo | T018 busyOnly
T020 email service shell | T021 base strings
```

### User Story 1

```text
Tests:  T022 service unit | T023 integration | T024 E2E
Impl:   T027 email templates | T029 principal handlers | T030 assistant.list
UI:     T032 invite view | T034 dialog + list | T035 people-I-assist | T036 hooks | T038 strings
```

### User Story 2

```text
T041 unit | T042 integration | T043 E2E | T044 attempts repo | T046 email
then T047 approve/reject handlers | T048 joinWithCode | T050 join dialog | T051 approval rows | T052 strings
```

### User Story 3

```text
T053 scope tests | T054 inbox tests | T055 audit tests | T056 email tests | T057 E2E | T058 DTO + context type
then T071 inbox row/dialogs | T072 hooks | T074 strings (after T067)
```

### User Story 4

```text
T075 unit | T076 E2E | T078 emails | T079 handlers | T082 UI | T083 strings
```

### User Story 5

```text
T084 resolver tests | T085 policy test | T086 middleware tests | T087 proxy tests | T088 E2E
T093 actingAs handlers | T099 me redaction | T100 eventTypes guard | T101 busy-only troubleshooter
T104 banner | T105 nav + menu | T106 hook | T107 strings
```

### User Story 6

```text
T108 policy tests | T109 client tests | T110 formatter snapshots | T111 link + task tests | T112 digest tests | T113 E2E
T114 policy | T116 delivery repo | T119 showInNotifications | T120 builder | T121 formatters
T129 preferences dialog | T130 privacy toggle | T132 strings
```

### User Stories 7 and 8

```text
T133 + T134 + T136 + T138 + T139 (US7)  in parallel with  T140 + T141 + T145 (US8)
```

---

## Implementation Strategy

### MVP first (P1: US1 → US4)

1. Phase 1 Setup and Phase 2 Foundational
2. US1 (invite by link) → **stop and validate** with quickstart.md S1. This alone removes password sharing (G1)
3. US2 (code and different address with approval) → S2
4. US3 (inbox with attribution) → S3
5. US4 (removal, leave, lock, delete) → S4 for the inbox side
6. Ship the MVP behind the flag (research.md R21 PRs 1–3 and 6–7)

### Incremental delivery

- Add US5 (acting-as) only together with its full enforcement (T085 policy test, T092 middleware, T097 edge gate). Never ship the "Act as" menu (T105) before them (R21: PR 4 first)
- Add US6 (chat + digest), then US7 (activity) and US8 (calendar tab)
- Every increment is mergeable with the flag off and changes no behaviour of existing procedures when `ctx.actingAs` / `assistantAction` are absent (plan.md G11)

### Parallel team strategy

After Foundational: developer A takes US1 → US2; developer B takes US3 (seeding delegations in tests); developer C prepares US6's pure parts (T108–T110, T114, T115, T120, T121), which have no story dependencies. US4 → US5 → US7/US8 follow.

---

## Notes

- [P] = different files, no dependency on an incomplete task
- `packages/features/**` never imports `@calcom/trpc`; tRPC hooks live in `apps/web/modules/assistant-access/hooks`
- Use `ErrorWithCode` in services and `TRPCError` only in routers; error messages are i18n keys
- Permission and flag checks go in `page.tsx`, never `layout.tsx`
- Commit after each task or logical group with conventional commit messages
