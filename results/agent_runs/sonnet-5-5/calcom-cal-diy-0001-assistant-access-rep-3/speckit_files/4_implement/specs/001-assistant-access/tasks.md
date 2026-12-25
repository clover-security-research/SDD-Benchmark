---

description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`trpc-assistant-router.md`, `http-routes.md`, `chat-payloads.md`), quickstart.md

**Tests**: Included. plan.md (Testing) and `agents/rules/testing-coverage-requirements.md` require 80%+ coverage of new code, so unit tests (colocated `*.test.ts`) and repository `*.integration-test.ts` files are part of each story. Playwright E2E is last in Polish and runs only with the `ready-for-e2e` label.

**Organization**: Tasks are grouped by user story. Paths are repo-root relative. `FEAT` = `packages/features/assistant-access`. `TRPC` = `packages/trpc/server/routers/viewer/assistant`. `WEB` = `apps/web`.

## Format: `- [ ] [ID] [P?] [Story] Description with file path`

- **[P]**: different files, no dependency on an incomplete task
- **[Story]**: US1..US6 (user-story phases only)
- A task citing `data-model.md Entity.field` implements the canonical constraint there. It adds no restated rules unless it says "task-specific".

## Decisions recorded (no one was available to ask)

- Constitution is the unfilled template, so gating uses `CLAUDE.md` and `agents/rules/*` (per plan.md).
- Schema change is additive and treated as approved by plan.md. Delivery follows the plan's 5 PR slices, and each phase notes its slice.
- Story order follows the delivery slices: US6 (admin settings) is built in Foundational because every story reads the settings and flag. The US6 phase holds its admin UI and acceptance validation.
- Nothing outside `packages/features/assistant-access` may import `@calcom/trpc` from `packages/features`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffolding and flag plumbing

- [X] T001 Create the slice directory skeleton `packages/features/assistant-access/{di,repositories,services,lib/chat/formatters}` with `lib/constants.ts` (invite expiry 14 days, invites per 24 h = 20, join code length 6, chat field limits, outbox schedule) per plan.md
- [X] T002 [P] Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts`
- [X] T003 [P] Add all new UI strings (invite dialog, list headings, join page messages, banner, inbox, chat prefs, admin page, emails, errors) to `packages/i18n/locales/en/common.json`. Extend this task's keys as later tasks need them.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, repositories, DI, level logic, settings, flag gate. (PR slice 1)

**⚠️ CRITICAL**: No user story work begins until this phase is complete.

- [X] T004 Add enums `AssistantAccessLevel`, `AssistantDelegationStatus`, `AssistantChatKind`, `AssistantAcceptedVia`, `AssistantOutboxStatus` and models `AssistantDelegation`, `AssistantAccessSettings`, `AssistantNotificationOutbox`, `AssistantJoinThrottle` to `packages/prisma/schema.prisma`. Fields, defaults, relations and indexes per `data-model.md` (`AssistantDelegation.status`, `AssistantDelegation.level`, `AssistantDelegation.tokenHash`, `AssistantDelegation.expiresAt`, `AssistantAccessSettings.id`, `AssistantNotificationOutbox.status`, `AssistantNotificationOutbox.attempts`, `AssistantJoinThrottle.scope`)
- [X] T005 Write the additive migration `packages/prisma/migrations/<ts>_add_assistant_access/migration.sql`. It creates the tables and enums, the partial unique indexes (`AssistantDelegation.principalId`+`assistantId` where ACTIVE, `AssistantDelegation.joinCodeHash` where PENDING), the CHECK constraint on `AssistantDelegation.assistantId`, the seed of the `assistant-access` `Feature` row (`ON CONFLICT DO NOTHING`, per `agents/rules/data-prisma-feature-flags.md`) and the settings row `id = 1`. Then run `yarn prisma generate`. (depends on T004)
- [X] T006 [P] Create DTOs and string-literal unions in `packages/lib/dto/AssistantDelegation.dto.ts` (`AssistantDelegationDto`, `PendingInvitationDto`, `ActiveAssistantDto`, `PrincipalDto`, `AssistantActivityDto`, level/status unions). No webhook URL or token hash in any DTO (`AssistantDelegation.chatWebhookUrlEncrypted`, `AssistantDelegation.tokenHash`).
- [X] T007 [P] Implement `packages/features/assistant-access/lib/levels.ts` (rank, `min()`, `effectiveLevel(granted, settings.maxLevel)`, per `AssistantAccessSettings.maxLevel` and `AssistantDelegation.level`) and `levels.test.ts`
- [X] T008 [P] Implement `PrismaAssistantAccessSettingsRepository` in `packages/features/assistant-access/repositories/PrismaAssistantAccessSettingsRepository.ts` (`get`, `update`; `select` only; settings per `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowedChatDestinations`, `AssistantAccessSettings.updatedBy`) with an `*.integration-test.ts`
- [X] T009 [P] Implement `PrismaAssistantDelegationRepository` in `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts`: `create`, `findById`, `findByTokenHash`, `findActiveByAssistantAndPrincipal`, `listByPrincipal`, `listActiveByAssistant`, `countPendingAndActive`, `countCreatedSince`, an atomic `acceptPending` (single conditional UPDATE: PENDING, unexpired, not self, per `AssistantDelegation.status`, `AssistantDelegation.expiresAt`, `AssistantDelegation.assistantId`), `transitionToEnded` (nulls `AssistantDelegation.tokenHash`, `AssistantDelegation.joinCodeHash`, `AssistantDelegation.joinCodeEncrypted`, `AssistantDelegation.chatWebhookUrlEncrypted`, `AssistantDelegation.chatWebhookHostMasked`; sets `AssistantDelegation.endedAt`), `touchLastActivity` (throttled to 1 write per 5 min per `AssistantDelegation.lastActivityAt`), `updateLevelAndLabel`, `updateNotificationPrefs`, and an expiry sweep. Use `select`, and never select the encrypted URL except in the dedicated delivery method. Add `*.integration-test.ts`, including a two-concurrent-accepts race test.
- [X] T010 [P] Implement `PrismaAssistantNotificationOutboxRepository` in `packages/features/assistant-access/repositories/PrismaAssistantNotificationOutboxRepository.ts` (`enqueue`, `claimDue`, `markDelivered`, `markRetry`, `markFailed`, `cancelForDelegation`, `pruneTerminal` older than 7 days; fields per `AssistantNotificationOutbox.payload`, `AssistantNotificationOutbox.attempts`, `AssistantNotificationOutbox.nextAttemptAt`, `AssistantNotificationOutbox.lastError`) with `*.integration-test.ts`
- [X] T011 [P] Implement `PrismaAssistantJoinThrottleRepository` in `packages/features/assistant-access/repositories/PrismaAssistantJoinThrottleRepository.ts` (`get`, `recordFailure`, `lock`, per `AssistantJoinThrottle.scope`, `AssistantJoinThrottle.key`, `AssistantJoinThrottle.windowStart`, `AssistantJoinThrottle.failures`, `AssistantJoinThrottle.lockedUntil`) with `*.integration-test.ts`
- [X] T012 Create DI tokens in `packages/features/assistant-access/di/tokens.ts`, register them in `packages/features/di/tokens.ts`, and add `*Repository.module.ts` files for T008–T011 using `bindModuleToClassOnToken` (depends on T008–T011)
- [X] T013 Implement `AssistantAccessResolver` in `packages/features/assistant-access/services/AssistantAccessResolver.ts`. It reloads the delegation, both accounts (locked/deleted), the flag and the settings, and returns `{delegationId, principalId, assistantId, level}` or null (FR-024). No caching beyond the request. Add `AssistantAccessResolver.module.ts`, `.container.ts` and a unit test covering each fail-closed branch (revoked, flag off, locked, level capped).
- [X] T014 [P] Implement `packages/features/assistant-access/lib/destinationRules.ts` (match hostname, `*.suffix` or CIDR against `AssistantAccessSettings.allowedChatDestinations`. Loopback, link-local and metadata always refused, FR-035) with `destinationRules.test.ts`. It is used by both admin validation (US6) and delivery (US3).
- [X] T015 [P] Add the shared flag gate `assertFeatureEnabled()` in `packages/features/assistant-access/lib/assertFeatureEnabled.ts`, reading the `assistant-access` feature flag and throwing `ErrorWithCode.Factory.Forbidden("Assistant Access is not enabled")`. Add a test.
- [X] T016 Add the admin settings tRPC procedures in `packages/trpc/server/routers/viewer/admin/assistantAccessSettings.get.handler.ts`, `.update.handler.ts` and `.schema.ts`, and wire them into the admin router. Validation: `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal` (range per data-model), `AssistantAccessSettings.allowedChatDestinations` (entries validated through T014, unallowable ranges rejected). Set `updatedBy`/`updatedAt` per `AssistantAccessSettings.updatedAt`. Uses `authedAdminProcedure`. (depends on T012, T014)

**Checkpoint**: Schema, repositories, DI, resolver, settings backend ready.

---

## Phase 3: User Story 1 - Invite an assistant and let them join (Priority: P1) 🎯 MVP

**Goal**: A principal invites by email, with level and label. The assistant joins by link or 6-digit code. The principal is notified. (PR slice 2)

**Independent Test**: With the flag on, user A invites user B, and B joins by link. Repeat with a code. Each delegation becomes ACTIVE and A gets the email. Expired, cancelled, reused and self-accept attempts are refused (quickstart manual scenarios).

### Tests for User Story 1

- [X] T017 [P] [US1] Unit tests for `joinCode.ts` and `inviteToken.ts` (format, uniqueness, hash compare, no plaintext persisted) in `packages/features/assistant-access/lib/joinCode.test.ts` and `inviteToken.test.ts`
- [X] T018 [P] [US1] Unit tests for `AssistantInvitationService` covering create limits, resend rotation, cancel, expiry, self-accept, duplicate active, throttle lock refusing a correct code, and generic failure messages (FR-006/007/008) in `packages/features/assistant-access/services/AssistantInvitationService.test.ts`

### Implementation for User Story 1

- [X] T019 [P] [US1] Implement `packages/features/assistant-access/lib/inviteToken.ts` (random token, `sha256` hash for `AssistantDelegation.tokenHash`) and `joinCode.ts` (6-digit code, HMAC for `AssistantDelegation.joinCodeHash`, `symmetricEncrypt` for `AssistantDelegation.joinCodeEncrypted`)
- [X] T020 [US1] Implement `AssistantInvitationService` in `packages/features/assistant-access/services/AssistantInvitationService.ts` with `create`, `resend`, `cancel`, `acceptByToken`, `acceptByCode`. Rules: `AssistantDelegation.invitedEmail` lower-cased, `AssistantDelegation.label` trimmed, `AssistantDelegation.level` not above the instance max, count below `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantDelegation.expiresAt` = now + 14 days on create or resend, `AssistantDelegation.acceptedVia` set to LINK or CODE, and invitations per 24 h limited (FR-008). Uses T009, T011, T013, T015. `ErrorWithCode` only. Failures never reveal the code's principal (FR-007). Add DI module and container. (depends on T012, T019)
- [X] T021 [P] [US1] Create email templates and senders: `assistant-invite-email.ts`, `assistant-joined-email.ts` in `packages/emails/templates/`, React templates in `packages/emails/src/templates/`, and `sendAssistantInviteEmail` / `sendAssistantJoinedEmail` in `packages/emails/email-manager.ts`. Joined email shows the assistant's name, email and level (FR-009). Strings come from T003.
- [X] T022 [US1] Hook the emails into `AssistantInvitationService` through an injected email-sender dependency in `packages/features/assistant-access/services/AssistantInvitationService.ts` (depends on T020, T021)
- [X] T023 [US1] Create the tRPC router skeleton `packages/trpc/server/routers/viewer/assistant/_router.ts` and register it in the viewer router. Add `invitations.create`, `invitations.resend`, `invitations.cancel`, `invitations.acceptByToken`, `invitations.acceptByCode` handlers and `.schema.ts` files in `packages/trpc/server/routers/viewer/assistant/`. Zod: `code` `/^\d{6}$/`, `AssistantDelegation.invitedEmail`, `AssistantDelegation.label`, `AssistantDelegation.level`. Each begins with `assertFeatureEnabled()` (depends on T020)
- [X] T024 [US1] Add `delegations.listForPrincipal` handler (active and pending with join codes, no URL) in `packages/trpc/server/routers/viewer/assistant/delegations.listForPrincipal.handler.ts` and `.schema.ts`, mapped to DTOs from T006 (depends on T023)
- [X] T025 [P] [US1] Build the principal section of Settings → Assistants (list, invite dialog, pending with join code, resend, cancel) in `apps/web/modules/assistant/views/assistants-view.tsx`, `apps/web/modules/assistant/components/InviteAssistantDialog.tsx`, and hooks in `apps/web/modules/assistant/hooks/`
- [X] T026 [P] [US1] Build the "Join with a code" dialog in `apps/web/modules/assistant/components/JoinWithCodeDialog.tsx`, and add it to the assistants view (depends on T025 file existing, so sequence after T025)
- [X] T027 [US1] Add the page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` (flag check and not-acting-as check in `page.tsx`, not layout) and the settings navigation entry (depends on T025)
- [X] T028 [US1] Add the join-link page `apps/web/app/(use-page-wrapper)/assistant/join/[token]/page.tsx`. Signed in: call `acceptByToken` and redirect to the assistants page. Signed out: redirect to `/auth/login?callbackUrl=/assistant/join/<token>`. Failures render one generic message (depends on T023)
- [X] T029 [US1] Add structured logs for invite, join and throttle events (FR-043, no codes or tokens) and `lib` counters for FR-044 link vs code in `packages/features/assistant-access/services/AssistantMetricsService.ts`, and call them from `AssistantInvitationService` (depends on T020)

**Checkpoint**: US1 works independently. This is the MVP, together with T030–T033 from US5 (revocation ships with invitations per the spec).

---

## Phase 4: User Story 5 - Manage and revoke assistants (Priority: P1)

**Goal**: Principal changes level and label, removes assistants and views activity. Assistants leave. Account deletion or locking ends delegations. (PR slice 2, continued)

**Independent Test**: With an active session, the principal removes the assistant. The assistant's next request is refused, and both parties get emails.

### Tests for User Story 5

- [X] T030 [P] [US5] Unit tests for `AssistantDelegationService` (update level above max refused, remove, leave, lifecycle cleanup nulls secrets and cancels outbox) in `packages/features/assistant-access/services/AssistantDelegationService.test.ts`

### Implementation for User Story 5

- [X] T031 [US5] Implement `AssistantDelegationService` in `packages/features/assistant-access/services/AssistantDelegationService.ts` (`listForPrincipal`, `listForAssistant`, `update` with `AssistantDelegation.level` ≤ instance max and `AssistantDelegation.label`, `remove` → REVOKED, `leave` → LEFT, and `endForAccount` lifecycle hook) with DI module and container. Transitions follow the data-model state machine and cancel outbox rows (T010). (depends on T012)
- [X] T032 [P] [US5] Add removal and leave emails (`assistant-removed-email.ts` in `packages/emails/templates/`, React template, `sendAssistantRemovedEmail`/`sendAssistantLeftEmail` in `packages/emails/email-manager.ts`) and call them from T031
- [X] T033 [US5] Add tRPC handlers `delegations.update`, `delegations.remove`, `delegations.leave`, `delegations.listForAssistant` in `packages/trpc/server/routers/viewer/assistant/` (with `.schema.ts`), per `contracts/trpc-assistant-router.md` (depends on T031, T023)
- [X] T034 [P] [US5] Implement `AssistantActivityService` in `packages/features/assistant-access/services/AssistantActivityService.ts` reading `BookingAudit` through the existing booking-audit repository, scoped to the principal's own bookings, last 90 days, `context.viaAssistant` only (FR-041), with a unit test. Depends on T046 for the context key. Add the `activity.list` handler in `packages/trpc/server/routers/viewer/assistant/activity.list.handler.ts`.
- [X] T035 [US5] Add "People I assist" with Leave, the active list (level select, label edit, remove) and the "Assistant activity" list in `apps/web/modules/assistant/views/assistants-view.tsx` and `apps/web/modules/assistant/components/ActivityList.tsx` (depends on T033, T034)
- [X] T036 [US5] Extend the outbox cron route `apps/web/app/api/cron/assistant/outbox/route.ts` (created in T067) with housekeeping that expires stale PENDING invitations and marks delegations with a locked or deleted principal or assistant as REVOKED. Add a unit test for the sweep in `packages/features/assistant-access/services/AssistantDelegationService.test.ts`. (Sequence after T067.)

**Checkpoint**: US1 and US5 are complete. Invitation and revocation can ship.

---

## Phase 5: User Story 4 - Act as a principal (Priority: P2)

**Goal**: Level-enforced acting-as with a banner, cookie pointer, default-deny policy and attribution. (PR slice 3)

**Independent Test**: An assistant at Bookings & availability edits a schedule while acting as a principal, and a direct visit to Event Types redirects. Switching back restores their own account (quickstart).

### Tests for User Story 4

- [X] T037 [P] [US4] Unit tests for the cookie (`actingAsCookie.test.ts`: tamper, expiry at 12 h, wrong assistant) and for `resolveEffectiveSession` (revoked, level lowered, flag off, locked, success returns principal copy with `impersonatedBy`) in `packages/features/assistant-access/lib/`
- [X] T038 [P] [US4] Unit tests for `accessPolicy.ts` (longest-prefix match, default-deny, level ordering, never-list) in `packages/features/assistant-access/lib/accessPolicy.test.ts`
- [X] T039 [US4] Write the coverage test `packages/trpc/server/routers/viewer/assistant/__tests__/policyCoverage.test.ts`. It walks `appRouter` and fails when any procedure has no policy entry. (depends on T041)

### Implementation for User Story 4

- [X] T040 [P] [US4] Implement `packages/features/assistant-access/lib/actingAsCookie.ts` (sign, verify, `cal-acting-as` value format and 12 h expiry per `contracts/http-routes.md`, HMAC keyed by `NEXTAUTH_SECRET`)
- [X] T041 [US4] Implement the default-deny registry in `packages/features/assistant-access/lib/accessPolicy.ts` (`TRPC_POLICY` and `PAGE_POLICY`, longest-prefix, per-procedure entries for mixed prefixes such as `viewer.me.*`, the `never` list per FR-023: password/email/2FA, API keys, credentials, delete/lock, assistants, sessions, admin) and the pure `checkAccess(path, level)` function (depends on T007)
- [X] T042 [US4] Implement `packages/features/assistant-access/lib/resolveEffectiveSession.ts` per `contracts/http-routes.md` (verify cookie, call T013, return a principal-identity copy with `user.actingAs` and `user.impersonatedBy`, never write it to the session cache, clear the cookie on failure) (depends on T013, T040)
- [X] T043 [US4] Extend NextAuth typing with `user.actingAs` in `packages/types/next-auth.d.ts`, and call `resolveEffectiveSession()` from `packages/features/auth/lib/userFromSessionUtils.ts` and the tRPC context session path only (not `/api/*` routes). Verify fail-closed for non-tRPC routes. (depends on T042)
- [X] T044 [US4] Add `packages/trpc/server/middlewares/assistantAccessMiddleware.ts` calling `checkAccess` (T041), and apply it inside `isAuthed` in `packages/trpc/server/middlewares/sessionMiddleware.ts` only when `user.actingAs` is set. Denied returns `FORBIDDEN` (depends on T041, T043)
- [X] T045 [US4] Add `actingAs.start`, `actingAs.stop`, `actingAs.current` handlers and schemas in `packages/trpc/server/routers/viewer/assistant/actingAs.*` (start refused when already acting-as or without an active delegation, and sets or clears the cookie). All other `viewer.assistant.*` are never-listed while acting-as. (depends on T040, T044)
- [X] T046 [US4] Extend booking-audit context with `viaAssistant`, `onBehalfOf` and `channel` in `packages/features/booking-audit/lib/dto/types.ts`, show "by <name> (assistant)" in the history display under `packages/features/booking-audit/lib/`, and set the acting-as marker from `user.impersonatedBy` in booking action paths (per research D5)
- [X] T047 [P] [US4] Add the optional `actedOnBehalf` data and a "{{Action}} by {{assistant}} on behalf of {{principal}}" line to attendee confirmed, declined, cancelled and rescheduled email templates under `packages/emails/templates/` and `packages/emails/src/templates/`
- [X] T048 [US4] Implement `checkActingAsPagePolicy(pathname, actingAs)` in `packages/features/assistant-access/lib/accessPolicy.ts`, redirecting denied pages to `/bookings/upcoming`. Call it from the `page.tsx` of bookings, availability, event-types, my-account calendars, settings and assistants pages under `apps/web/app/(use-page-wrapper)/` (not layouts). (depends on T041)
- [X] T049 [P] [US4] Build `apps/web/modules/assistant/components/ActingAsBanner.tsx` (principal, level, Switch back), mount it in `apps/web/modules/shell/`, and add the avatar-menu "Act as" submenu with full reload on switch (US4.7)
- [X] T050 [US4] Filter shell navigation from the same registry (`apps/web/modules/shell/`) so hidden entries and enforcement cannot drift (depends on T041, T049)
- [X] T051 [US4] Add `last activity` updates and structured logs for acting-as switches (FR-043/044) in `AssistantMetricsService.ts` and `AssistantDelegationService.ts` (depends on T031, T045)

**Checkpoint**: US4 works. The coverage test (T039) must pass before merging.

---

## Phase 6: User Story 2 - Work every principal's requests from one inbox (Priority: P1)

**Goal**: Combined inbox with filters, per-row actions in the assistant's own identity and a free/busy Calendar tab. (PR slice 4)

**Independent Test**: An assistant with two principals, each with a pending request, confirms one and declines the other. Both bookings change and attendee emails say "on behalf of".

### Tests for User Story 2

- [X] T052 [P] [US2] Unit tests for `AssistantInboxService` (principal-set intersection, action refused for non-delegated booking and after revocation, `allowedActions` by level, no N+1 query shape) in `packages/features/assistant-access/services/AssistantInboxService.test.ts`
- [X] T053 [P] [US2] Unit test that `inbox.calendarWeek` output matches a strict schema with only `timeZone` and `busy[{start,end}]` (FR-019/042) in `packages/features/assistant-access/services/AssistantCalendarService.test.ts`

### Implementation for User Story 2

- [X] T054 [US2] Implement `requireDelegationForBooking` and `AssistantInboxService` in `packages/features/assistant-access/services/AssistantInboxService.ts` (one query across `userId IN (...)`, status and date filters, default `needs_action`, page size ≤ 50, cursor, `allowedActions`) with DI module and container. Any booking data comes through an existing booking repository method (add `findManyByUserIds...` select-only to the existing repository if needed, in `packages/features/bookings/repositories/`). (depends on T012, T013)
- [X] T055 [P] [US2] Implement `AssistantCalendarService` in `packages/features/assistant-access/services/AssistantCalendarService.ts`, reusing the troubleshooter busy computation in `packages/features/troubleshooter/` and returning only start and end ranges
- [X] T056 [US2] Add `inbox.list` and `inbox.calendarWeek` handlers and schemas in `packages/trpc/server/routers/viewer/assistant/inbox.*` (depends on T054, T055)
- [X] T057 [US2] Add action handlers `inbox.confirm`, `inbox.decline`, `inbox.cancel`, `inbox.requestReschedule`, `inbox.reschedule`, `inbox.addGuests`, `inbox.editLocation`, `inbox.markNoShow` in `packages/trpc/server/routers/viewer/assistant/inbox.*`. Each calls `requireDelegationForBooking`, then the existing booking handler or service with the assistant as actor and the principal as `onBehalfOf`, and sets `viaAssistant` (FR-039) using T046 and T047 (depends on T054, T046, T047). _Note: `inbox.reschedule` throws NOT_IMPLEMENTED (needs the booker flow); chat-action confirms do not yet write the assistant audit context._
- [X] T058 [US2] Update `lastActivityAt` on inbox actions and emit FR-044 events (inbox actions per assistant, time-to-confirm) in `AssistantMetricsService.ts` (depends on T057)
- [X] T059 [P] [US2] Build the inbox views in `apps/web/modules/assistant/views/assistant-inbox-view.tsx`, `apps/web/modules/assistant/components/InboxRow.tsx`, `InboxFilters.tsx`, `PrincipalCalendarTab.tsx` and hooks in `apps/web/modules/assistant/hooks/` (principal name and avatar per row, multi-select principal filter, decline reason dialog)
- [X] T060 [US2] Add the page `apps/web/app/(use-page-wrapper)/assistant/page.tsx` (not-found when the user has no effective delegation or the flag is off and no principal queries are made, US2.5), plus the sidebar nav entry shown only with a delegation in `apps/web/modules/shell/` (depends on T056, T059)

**Checkpoint**: US2 works independently of chat.

---

## Phase 7: User Story 3 - Receive requests in team chat and accept them there (Priority: P2)

**Goal**: Provider-formatted chat messages through a reliable outbox, one-click Accept and Decline via a safe confirmation page, sample message and daily digest. (PR slice 5)

**Independent Test**: Configure a channel, send a sample, create a booking request, see the message arrive and Accept it from the link (quickstart).

### Tests for User Story 3

- [X] T061 [P] [US3] Fixture tests per formatter (including long strings, markup, emoji, RTL, 8 KB cap, topic ≤ 60 chars) in `packages/features/assistant-access/lib/chat/formatters/*.test.ts`
- [X] T062 [P] [US3] Unit tests for `safeChatFetch` (connected-address check, redirect cap of 3 with revalidation, refusals not retried, no URL in errors) in `packages/features/assistant-access/lib/chat/safeChatFetch.test.ts`
- [X] T063 [P] [US3] Unit tests for `chatActionToken` (expiry, wrong booking, ended delegation, non-pending booking, concurrent handler "already handled") in `packages/features/assistant-access/lib/chatActionToken.test.ts`
- [X] T064 [P] [US3] Unit tests for `AssistantNotificationService` (one outbox row per interested active assistant, event filters, nothing for ended delegations) and `AssistantDigestService` (07:00 local, per-date dedupe, skip when empty) in `packages/features/assistant-access/services/`

### Implementation for User Story 3

- [X] T065 [P] [US3] Implement `lib/chat/escape.ts` (truncation limits per `contracts/chat-payloads.md` and per-product escaping) and the seven formatters `slack.ts`, `googleChat.ts`, `teams.ts`, `mattermost.ts`, `rocketchat.ts`, `zulip.ts`, `generic.ts` in `packages/features/assistant-access/lib/chat/formatters/`. Each is a pure function that never throws.
- [X] T066 [P] [US3] Implement `packages/features/assistant-access/lib/chat/safeChatFetch.ts` (POST JSON, 5 s timeout, resolve then connect to the validated IP, manual redirects ≤ 3, rules from T014, status and capped body returned for sample). Webhook URL ciphertext handling per `AssistantDelegation.chatWebhookUrlEncrypted` (≤ 2048 chars, no embedded credentials, `https?` only).
- [X] T067 [US3] Implement `AssistantNotificationService` (fan-out booking events to outbox rows, with payload per `AssistantNotificationOutbox.payload` containing no secrets, and honoring `AssistantDelegation.notifyOnNewRequest`, `AssistantDelegation.notifyOnCancellation`, `AssistantDelegation.notifyOnReschedule`) in `packages/features/assistant-access/services/AssistantNotificationService.ts`. Add the outbox cron route `apps/web/app/api/cron/assistant/outbox/route.ts` (`CRON_API_KEY`, `defaultResponderForAppDir`, delivery schedule now / +2 min / +8 min per `AssistantNotificationOutbox.nextAttemptAt` and `AssistantNotificationOutbox.attempts`, log fields without URL or body, `AssistantNotificationOutbox.lastError` ≤ 200 chars and URL-free). It returns `{delivered, retried, failed}`. (depends on T010, T065, T066)
- [X] T068 [US3] Hook booking creation, cancellation and reschedule paths to enqueue through `AssistantNotificationService`, wrapped so a failure never delays or fails the booking (FR-032). Edit the existing handlers in `packages/features/bookings/lib/` at the post-booking event points. (depends on T067)
- [X] T069 [P] [US3] Implement `lib/chatActionToken.ts` (`symmetricEncrypt` token `{v, bookingUid, delegationId, action, exp}` minted at send time, `exp` = earlier of booking end or 14 days, validation steps in `contracts/chat-payloads.md`)
- [X] T070 [US3] Add the confirmation page `apps/web/app/assistant/chat-action/page.tsx` (GET never changes state, neutral message for any invalid token) and `apps/web/app/api/assistant/chat-action/route.ts` (POST, same-origin check, per-IP rate limit via `@calcom/lib/rateLimit`, conditional-on-PENDING confirm or decline attributed to the assistant with `channel = assistant_chat`, reason codes logged but never the token) (depends on T069, T046)
- [X] T071 [US3] Implement `notificationPrefs.get`, `notificationPrefs.save`, `notificationPrefs.sendSample` handlers and schemas in `packages/trpc/server/routers/viewer/assistant/notificationPrefs.*`. Save validates the URL through T014/T066 and stores `AssistantDelegation.chatKind`, `AssistantDelegation.chatWebhookUrlEncrypted`, `AssistantDelegation.chatWebhookHostMasked`, `AssistantDelegation.digestEnabled`. Omitting the URL keeps the stored value. `sendSample` is rate limited to 5 per minute per user, with no retry, and shows status and body (≤ 1 KB, control characters stripped) even on 2xx errors. (depends on T066, T065)
- [X] T072 [P] [US3] Build `apps/web/modules/assistant/components/ChatChannelForm.tsx` and `SampleMessageDialog.tsx`, and add per-principal chat preferences to the assistant section of `assistants-view.tsx`. Principal-facing rows show only "chat enabled" and kind. (depends on T071)
- [X] T073 [P] [US3] Add the `showInNotifications?: boolean` option to booking question fields. Update the field config type and form-builder UI in `packages/features/form-builder/` and the event-type booking-questions editor under `apps/web/modules/event-types/`. The notification service reads only flagged answers (max 10).
- [X] T074 [P] [US3] Create the digest email (`assistant-digest-email.ts`, React template, `sendAssistantDigestEmail`) in `packages/emails/` and implement `AssistantDigestService` in `packages/features/assistant-access/services/AssistantDigestService.ts` (07:00 in the assistant's time zone, per-assistant per-local-date dedupe, one email across principals, skipped when empty, Accept and Decline links via T069)
- [X] T075 [US3] Add `apps/web/app/api/cron/assistant/digest/route.ts` (`CRON_API_KEY`, returns `{sent, skippedEmpty}`) and `.github/workflows/cron-assistantAccess.yml` (outbox `* * * * *`, digest `0 * * * *`, following existing `cron-*.yml`) (depends on T074)
- [X] T076 [US3] Add delivery metrics (status, latency) and share-of-confirmations-from-chat events in `AssistantMetricsService.ts` (FR-043/044) (depends on T067, T070)

**Checkpoint**: US3 works. Removing a delegation makes previously posted links inert (T063 covers it).

---

## Phase 8: User Story 6 - Instance admin enables and bounds the feature (Priority: P2)

**Goal**: Admin UI and end-to-end enforcement of instance limits. (PR slice 1 UI; the backend is in Phase 2.)

**Independent Test**: With the flag off no assistant UI is reachable. Turn it on, set the max level to Bookings, and a principal can no longer pick a higher level.

- [X] T077 [P] [US6] Build the admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` and `apps/web/modules/assistant/views/admin-assistant-access-view.tsx` (max level select, max assistants, allowed destinations list, validation feedback). Add the admin nav entry. The feature flag is toggled through the existing Admin → Features page. (depends on T016)
- [X] T078 [P] [US6] Hide the levels above the instance maximum in `InviteAssistantDialog.tsx` and the level selector (reads settings through `delegations.listForPrincipal`, extending its output with `maxLevel` and `maxAssistants`) in `apps/web/modules/assistant/components/` (depends on T025)
- [X] T079 [US6] Add tests for the feature-off and cap scenarios in `packages/features/assistant-access/services/AssistantAccessResolver.test.ts` and `AssistantInvitationService.test.ts`: flag off grants nothing, a lowered max caps the effective level at once without editing rows, and a lowered max-assistants blocks only new invitations (US6.1–6.4)

**Checkpoint**: All stories functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T080 [P] Add Playwright E2E specs for the join (link and code), inbox confirm/decline and acting-as redirect journeys in `apps/web/playwright/assistant-access.e2e.ts`
- [X] T081 [P] Security pass: confirm no `credential.key`, webhook URL, token or code appears in any DTO, tRPC output or log (grep and review `packages/features/assistant-access/` and `packages/trpc/server/routers/viewer/assistant/`)
- [X] T082 [P] Verify `packages/features/assistant-access/` imports nothing from `@calcom/trpc` and no barrel imports. Check `packages/platform/libraries` needs no change (web-only feature).
- [X] T083 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn test` for the new paths, and fix all findings
- [ ] T084 _(not run: no database or running app in this environment; deviations: `inbox.reschedule` not implemented, chat-action audit attribution pending, repo integration tests not executed)_ Run the `quickstart.md` manual scenarios and the "done when" checklist, and record the "Known deviations to verify with stakeholders"
- [ ] T085 _(not done: left to the PR step)_ Split work into the 5 draft PRs by slice (plan.md Delivery Slices) and confirm each is under about 500 lines or 10 code files, splitting further if not

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** and **US5 (4)** depend only on Foundational. US5 needs the router from T023.
- **US4 (5)** depends on Foundational and T031 for the lifecycle hooks. T046 and T047 also feed US2, US3 and US5's activity list.
- **US2 (6)** depends on Foundational, T046 and T047. It works with or without the acting-as UI.
- **US3 (7)** depends on Foundational, T046 and T014. T036 depends on T067.
- **US6 (8)** UI depends on T016 and T025.
- **Polish (9)** depends on the desired stories.

### User Story Dependencies

- US1: no dependency on other stories (MVP).
- US5: extends the router and view from US1.
- US4: independent of US2 and US3 except for shared attribution (T046, T047).
- US2: uses T046 and T047 from US4.
- US3: uses T046, and T036 housekeeping needs T067.
- US6: backend is foundational, and its UI is independent.

### Within Each Story

Tests, then repositories, then services, then tRPC handlers, then UI and pages.

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T006–T011, T014, T015 in parallel after T005.
- US1: T017, T018, T019, T021 together. T025 and T026 touch the same view area, so run them sequentially.
- US4: T037, T038, T040, T047, T049 in parallel.
- US3: T061–T066, T069, T073, T074 in parallel.

## Parallel Example: User Story 3

```bash
Task: "Fixture tests per formatter in packages/features/assistant-access/lib/chat/formatters/*.test.ts"
Task: "Implement safeChatFetch in packages/features/assistant-access/lib/chat/safeChatFetch.ts"
Task: "Implement chatActionToken in packages/features/assistant-access/lib/chatActionToken.ts"
Task: "Create digest email in packages/emails/"
```

## Implementation Strategy

### MVP First

1. Phase 1 and 2.
2. Phase 3 (US1) and Phase 4 (US5): invitations and immediate revocation, which the spec says must ship together.
3. Validate with quickstart, then ship slice 2 behind the flag.

### Incremental Delivery

1. Add US4 (acting-as, with the coverage test) as slice 3.
2. Add US2 (inbox) as slice 4.
3. Add US3 (chat and digest) as slice 5.
4. US6 admin UI ships with slice 1 and is validated at the end.

## Notes

- [P] means different files and no dependency on incomplete tasks.
- Repositories hold no business logic, services use `ErrorWithCode`, and routers use `TRPCError` only if needed. Use `select`, never `include`.
- Never edit `*.generated.ts`. Add no new dependencies.
- Commit after each task or logical group, using conventional commits.
