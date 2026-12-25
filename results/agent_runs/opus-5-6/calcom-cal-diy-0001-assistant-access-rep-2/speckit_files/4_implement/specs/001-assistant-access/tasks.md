---

description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan requires tests in every slice (80% coverage gate and the "Testing Focus" table). Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story. Within priority P2, Story 5 comes before Stories 3 and 4 because Story 3's Troubleshooter uses Story 5's redacted calendar service.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to

## Path Conventions

Paths are relative to the repository root. These abbreviations are used throughout:

| Abbreviation | Path |
|---|---|
| `AA/` | `packages/features/assistant-access/` |
| `ROUTERS/` | `packages/trpc/server/routers/viewer/` |
| `PAGES/` | `apps/web/app/(use-page-wrapper)/` |
| `WEB/` | `apps/web/modules/assistant-access/` |

Every new service and repository also gets its `AA/di/*.module.ts` binding (plus a container for services called from outside the slice), following `agents/rules/patterns-dependency-injection.md`. Unit tests sit beside their source as `*.test.ts`; database tests are `*.integration-test.ts`.

---

## Phase 1: Setup

**Purpose**: Approval, a baseline and the empty slice

- [X] T001 Record maintainer approval for the schema and multi-package changes in the "Constitution Check" table of specs/001-assistant-access/plan.md, as `CLAUDE.md` requires. If nobody can approve, note that there and state it in the first PR
  - Nobody could approve; recorded in plan.md. The first PR must say so.
- [X] T002 Install dependencies and run `yarn type-check:ci --force` and `TZ=UTC yarn test` before any change; note existing failures in the first PR so later ones can be told apart (commands in specs/001-assistant-access/quickstart.md)
  - Baseline recorded in plan.md under "Implementation Notes". The first PR must include it.
- [X] T003 Create AA/di/tokens.ts and register it in packages/features/di/tokens.ts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, authorization core and attribution shared by the stories

**⚠️ Deadline**: Part A must be deployed to beta partners by **2027-01-18**, or SC-004 will have no four-week baseline before the 2027-02-15 beta. Ship it first, on its own.

**Blocking**: Story 1 needs Parts A and B. Stories 2, 3, 4 and 6 also need Part C. Story 5 needs A and B only.

### Part A: Prerequisites (plan slice 0)

- [X] T004 [P] Write a failing test that a session token whose `email` names another user still resolves to its own `sub`, in apps/api/v2/src/modules/auth/strategies/next-auth/next-auth.strategy.spec.ts
- [X] T005 Resolve the user by token `sub` with `findByIdWithProfile` instead of by `email`, refusing a missing or non-numeric `sub`, in apps/api/v2/src/modules/auth/strategies/next-auth/next-auth.strategy.ts. Raise the existing weakness (research.md, "Existing issue") for separate security triage
- [X] T006 Add `BookingDecisionLock` and `AssistantAccessEvent` to packages/prisma/schema.prisma and create their migration under packages/prisma/migrations/. Definitions: `data-model.md` `BookingDecisionLock.key`, `BookingDecisionLock.token`, `BookingDecisionLock.expiresAt`; `data-model.md` `AssistantAccessEvent.type`, `AssistantAccessEvent.route`, `AssistantAccessEvent.outcome`, and the remaining listed columns, with no foreign keys
- [X] T007 [P] Implement acquire, take over when expired, and release only by the token holder in packages/features/bookings/repositories/PrismaBookingDecisionLockRepository.ts, per `data-model.md` `BookingDecisionLock.token` and `BookingDecisionLock.expiresAt`
- [X] T008 [P] Implement AA/repositories/PrismaAssistantAccessEventRepository.ts and AA/services/AssistantEventService.ts: a typed `record()` that accepts only the columns of `data-model.md` `AssistantAccessEvent`, writes a structured log line, and never throws to its caller. `AssistantAccessEvent.type` and `AssistantAccessEvent.route` accept only the values listed in data-model.md (FR-053)
- [X] T009 Implement packages/features/bookings/services/BookingDecisionLockService.ts with `withLock(key, fn)`, releasing in `finally`; key by recurring series id or booking uid per `data-model.md` `BookingDecisionLock.key`
- [X] T010 Integration test for parallel confirm and decline of one booking, and of one recurring series, in packages/trpc/server/routers/viewer/bookings/confirm.handler.integration-test.ts: exactly one wins
- [X] T011 In ROUTERS/bookings/confirm.handler.ts, take the lock for every caller, re-read the booking's status inside it, refuse one already decided with its current status, and record `REQUEST_DECIDED` for everyone once the decision is saved. Keep the existing behaviour for paid bookings
- [X] T012 Take the same lock when the booking is pending in packages/features/bookings/lib/handleCancelBooking.ts and ROUTERS/bookings/requestReschedule.handler.ts
- [X] T013 [P] Test that forged `cancelledBy` and `rescheduledBy` values, including the organizer's address, are discarded for anonymous callers and that an attendee's own address is kept, in packages/features/bookings/lib/resolveBookingActorEmail.test.ts
- [X] T014 Create packages/features/bookings/lib/resolveBookingActorEmail.ts (session user first, then an address that is an attendee of the booking, otherwise nothing) and use it in apps/web/app/api/cancel/route.ts, apps/web/pages/api/book/event.ts and apps/web/pages/api/book/recurring-event.ts. Request schemas and API v2 callers stay unchanged

### Part B: Authorization core (plan slice 1)

- [X] T015 Add the enums and `AssistantDelegation`, `AssistantThrottle` and `AssistantAccessSettings` to packages/prisma/schema.prisma, with `User` relations, indexes and a migration containing the partial unique index and the disabled `assistant-access` flag. Definitions:
  - `data-model.md` `AssistantDelegation.principalId`, `AssistantDelegation.assistantId`, `AssistantDelegation.assistantName`, `AssistantDelegation.level`, `AssistantDelegation.label`, `AssistantDelegation.status`, `AssistantDelegation.endReason`, `AssistantDelegation.invitedEmail`, `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.inviteExpiresAt`, `AssistantDelegation.joinCodeHash`, `AssistantDelegation.joinCodeEncrypted`, `AssistantDelegation.joinCodeExpiresAt`, `AssistantDelegation.lastActivityAt`, `AssistantDelegation.acceptedVia`
  - `data-model.md` `AssistantThrottle.key`, `AssistantThrottle.failures`, `AssistantThrottle.blockedUntil`
  - `data-model.md` `AssistantAccessSettings.id`, `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.approvedChatHosts`
- [X] T016 Add `AssistantNotificationPreference`, `AssistantChatDelivery`, `AssistantActionLink` and `AssistantDigestDelivery`, plus the `BookingAudit` column and index, to packages/prisma/schema.prisma with a second migration. They are needed now because ending a delegation cleans them up. Definitions:
  - `data-model.md` `AssistantNotificationPreference.delegationId`, `AssistantNotificationPreference.chatProduct`, `AssistantNotificationPreference.chatUrlEncrypted`, `AssistantNotificationPreference.chatUrlMasked`, `AssistantNotificationPreference.notifyNewRequest`, `AssistantNotificationPreference.notifyCancellation`, `AssistantNotificationPreference.notifyReschedule`, `AssistantNotificationPreference.digestEnabled`
  - `data-model.md` `AssistantChatDelivery.delegationId`, `AssistantChatDelivery.bookingUid`, `AssistantChatDelivery.event`, `AssistantChatDelivery.status`, `AssistantChatDelivery.attemptCount`
  - `data-model.md` `AssistantActionLink.tokenHash`, `AssistantActionLink.delegationId`, `AssistantActionLink.bookingUid`, `AssistantActionLink.action`, `AssistantActionLink.channel`, `AssistantActionLink.expiresAt`, `AssistantActionLink.usedAt`
  - `data-model.md` `AssistantDigestDelivery.assistantId`, `AssistantDigestDelivery.localDate`, `AssistantDigestDelivery.status`, `AssistantDigestDelivery.attemptCount`
  - `data-model.md` `BookingAudit.delegationId`
- [X] T017 [P] Add `assistant-access` to `AppFlags` in packages/features/flags/config.ts and update any exhaustive flag fixtures type checking reports
- [X] T018 [P] Create packages/lib/dto/AssistantDelegationDto.ts and packages/lib/dto/AssistantAttributionDto.ts with Zod schemas and string-literal unions. The attribution DTO holds delegation id, route, and both people's ids, uuids and names
- [X] T019 [P] Implement level ranking, `effectiveLevel(granted, max)` and permitted sections per level, with tests, in AA/lib/accessLevels.ts, per `data-model.md` `AssistantDelegation.level` and `AssistantAccessSettings.maxLevel`
- [X] T020 [P] Implement address and host rules with a table-driven test in AA/lib/outbound/addressPolicy.ts: public, needs approval, or never allowed (research.md R10), and normalization of `host` and `host:port` entries, rejecting those that can never be allowed, per `data-model.md` `AssistantAccessSettings.approvedChatHosts`
- [X] T021 [P] Implement AA/repositories/PrismaAssistantDelegationRepository.ts: lookups, conditional acceptance, listing by principal or assistant, row lock on the principal, and `lastActivityAt` written at most as often as `data-model.md` `AssistantDelegation.lastActivityAt` allows
- [X] T022 [P] Implement AA/repositories/PrismaAssistantAccessSettingsRepository.ts (single row, defaults when absent, per `data-model.md` `AssistantAccessSettings.id`) and an uncached read of the flag in AA/repositories/PrismaAssistantFeatureFlagRepository.ts
- [X] T023 [P] Implement AA/repositories/PrismaAssistantThrottleRepository.ts and AA/services/ThrottleService.ts, locking the row for the whole attempt and using the keys and limits of `data-model.md` `AssistantThrottle.key`, `AssistantThrottle.failures` and `AssistantThrottle.blockedUntil`
- [X] T024 Integration test for parallel attempts, user and instance limits, and unblocking, with `UNKEY_ROOT_KEY` unset, in AA/services/ThrottleService.integration-test.ts
- [X] T025 Implement `endDelegation` in AA/services/DelegationEndService.ts: in one transaction set status, reason and end time, clear link and code secrets, erase the chat address, delete action links and cancel pending deliveries; then record `ENDED`. Follow the transitions of `data-model.md` `AssistantDelegation.status` and `AssistantDelegation.endReason`; ending twice is harmless
- [X] T026 Implement AA/services/AssistantAccessResolver.ts: resolve by delegation id and assistant, or by booking organizer and assistant, reading flag, settings, delegation and both lock states uncached. End a delegation found locked. Return typed refusals (`ASSISTANT_ACCESS_ENDED`, `OUTSIDE_ACCESS_LEVEL`) and never fall back to the assistant's own account
- [X] T027 Integration test for each ending cause, maximum level, flag off and on again, self-owned and other people's bookings, and no chaining from A through B to C, in AA/services/AssistantAccessResolver.integration-test.ts
- [X] T028 Create the router and feature-gated procedure (`NOT_FOUND` when off) in ROUTERS/assistants/_router.ts and ROUTERS/assistants/assistantsProcedure.ts; mount it in ROUTERS/_router.tsx, add `assistants` to packages/trpc/react/shared.ts and create apps/web/pages/api/trpc/assistants/[trpc].ts

### Part C: Attribution (plan slice 3)

- [X] T029 [P] Extend `BookingAuditContextSchema` in packages/features/booking-audit/lib/dto/types.ts with the optional `assistant` object, per `data-model.md` `BookingAudit.context`
- [X] T030 Store and read the column in packages/features/booking-audit/lib/repository/IBookingAuditRepository.ts and packages/features/booking-audit/lib/repository/PrismaBookingAuditRepository.ts, per `data-model.md` `BookingAudit.delegationId`
- [X] T031 [P] Test direct recording without an organization, retry through the queue after a failed write without duplicating the entry, and correct action type for each booking action, in AA/services/AssistantAuditService.test.ts
- [X] T032 Implement `recordAction` in AA/services/AssistantAuditService.ts: write to `BookingAudit` directly after the change, independent of organization and the `booking-audit` flag; on failure queue a retry with a stable operation id and log an alert. Update packages/features/tasker/tasks/bookingAudit.ts and packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts so such a retry is not dropped for lacking an organization
- [X] T033 Add optional server-only `assistantAttribution` to `CalendarEvent` in packages/types/Calendar.d.ts, and remove it from payloads in packages/features/webhooks/lib/sendPayload.ts and packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts, with tests that no webhook contains it
- [X] T034 [P] Test the wording for each action, both the named and the chat-link form, and that names cannot inject markup or links, in packages/emails/src/components/AssistantAttributionLine.test.tsx
- [X] T035 Create packages/emails/src/components/AssistantAttributionLine.tsx and render it in attendee emails through packages/emails/src/templates/BaseScheduledEmail.tsx, checking that all attendee templates for confirm, decline, cancel, reschedule, request reschedule, location change and added guests show it (FR-050). Include the plain-text versions in packages/emails/templates/, and strings in packages/i18n/locales/en/common.json
- [X] T036 Accept an optional `attribution` argument, outside the input schema, in ROUTERS/bookings/confirm.handler.ts and ROUTERS/bookings/requestReschedule.handler.ts; pass it to the emails and record history
- [X] T037 Do the same in ROUTERS/bookings/addGuests.handler.ts, ROUTERS/bookings/editLocation.handler.ts, packages/trpc/server/routers/loggedInViewer/markNoShow.handler.ts and packages/features/handleMarkNoShow.ts
- [X] T038 Do the same in packages/features/bookings/lib/handleCancelBooking.ts, packages/features/bookings/lib/service/RegularBookingService.ts and packages/features/bookings/lib/handleSeats/handleSeats.ts, covering seated bookings and cancelling all remaining occurrences
- [X] T039 Show "by … (assistant)" or "via …'s chat notification" in packages/features/booking-audit/lib/service/BookingAuditViewerService.ts and apps/web/modules/booking-audit/components/BookingHistory.tsx, taking the name from the live user and otherwise from `data-model.md` `AssistantDelegation.assistantName`; test in packages/features/booking-audit/lib/service/__tests__/BookingAuditViewerService.assistant.test.ts

**Checkpoint**: Delegations can be stored and authorized, and actions attributed. Nothing is visible to users.

---

## Phase 3: User Story 1 - Grant, join and revoke access (Priority: P1) 🎯 MVP

**Goal**: A principal invites, changes and removes an assistant, who joins by link or code.

**Independent Test**: With two accounts, invite and accept by link, invite again and join by code, change the level, then remove. Check both people's pages and emails at each step (quickstart scenario 1).

### Tests for User Story 1

- [X] T040 [P] [US1] Integration test for invalid, replaced, cancelled and expired links and codes, own invitation, already assisting, address mismatch, and two people accepting at once, in AA/services/InvitationAcceptanceService.integration-test.ts
- [X] T041 [P] [US1] Integration test for invite, resend, cancel, update, remove, leave, the assistant limit under parallel invites, and code replacement below 10 minutes, in AA/services/DelegationService.integration-test.ts
- [X] T042 [P] [US1] Integration test that every lock and delete path ends delegations and that unlocking does not restore them, in AA/services/accountClosure.integration-test.ts
- [X] T043 [P] [US1] Contract test of the `principal`, `join` and `assistant` procedures against contracts/trpc-api.md, including `NOT_FOUND` for others' delegations and identical `CODE_INVALID` responses, in ROUTERS/assistants/assistants.router.test.ts

### Implementation for User Story 1

- [X] T044 [P] [US1] Implement generation, hashing, keyed HMAC and encryption of link secrets and codes in AA/lib/inviteSecrets.ts, per `data-model.md` `AssistantDelegation.inviteTokenHash`, `AssistantDelegation.joinCodeHash` and `AssistantDelegation.joinCodeEncrypted`; retry on a code collision
- [X] T045 [US1] Add all Story 1 page and email strings to packages/i18n/locales/en/common.json, including the notice that an assistant sees every booking the principal organizes
- [X] T046 [P] [US1] Create the invitation, "now your assistant" (with address-mismatch notice) and "removed" emails: packages/emails/src/templates/AssistantInviteEmail.tsx, AssistantJoinedEmail.tsx and AssistantRemovedEmail.tsx, their packages/emails/templates/assistant-*-email.ts classes, exports in packages/emails/src/templates/index.ts, and senders in packages/emails/assistant-email-service.ts. Labels and names are plain text
- [X] T047 [US1] Implement invite, resend, cancel, update, remove, leave and list in AA/services/DelegationService.ts, enforcing `data-model.md` `AssistantDelegation.invitedEmail`, `AssistantDelegation.label`, `AssistantDelegation.inviteExpiresAt`, `AssistantDelegation.joinCodeExpiresAt` and `AssistantAccessSettings.maxAssistantsPerPrincipal`; throttle invitation and resend emails, and record events
- [X] T048 [US1] Implement preview and acceptance by link and code in AA/services/InvitationAcceptanceService.ts: one conditional update that sets `data-model.md` `AssistantDelegation.assistantName` and `AssistantDelegation.acceptedVia`, throttling of codes, events, and the principal's email
- [X] T049 [US1] End delegations on locking in ROUTERS/admin/lockUserAccount.handler.ts, packages/features/api-keys-legacy/api-keys/lib/autoLock.ts, and at the callers of `lockByEmail` in packages/features/users/repositories/UserRepository.ts (the repository itself stays free of business logic)
- [X] T050 [US1] End delegations before deletion in packages/features/users/lib/deleteUser.ts, ROUTERS/me/deleteMeWithoutPassword.handler.ts and ROUTERS/users/_router.ts, so former assistants' names are kept. Also cover packages/features/auth/lib/next-auth-custom-adapter.ts and the callers of `UserRepository.deleteMany`; for API v2 deletion, rely on the resolver refusing a null assistant and on reconciliation
- [X] T051 [P] [US1] Add `list`, `invite`, `resend`, `cancelInvite`, `update` and `remove` handlers and schemas in ROUTERS/assistants/principal/, per contracts/trpc-api.md
- [X] T052 [P] [US1] Add `previewLink`, `acceptLink`, `previewCode` and `acceptCode` handlers and schemas in ROUTERS/assistants/join/
- [X] T053 [P] [US1] Add `navigation`, `list` and `leave` handlers and schemas in ROUTERS/assistants/assistant/
- [X] T054 [US1] Register the Story 1 procedures in ROUTERS/assistants/_router.ts
- [X] T055 [P] [US1] Build My assistants and pending invitations (invite dialog, live code countdown, level, label, resend, cancel, remove) in WEB/components/MyAssistants.tsx, InviteAssistantDialog.tsx and PendingInvitations.tsx
- [X] T056 [P] [US1] Build People I assist and Join with a code, showing the principal and level before accepting and the retry time when blocked, in WEB/components/PeopleIAssist.tsx and JoinWithCode.tsx
- [X] T057 [US1] Create PAGES/settings/(settings-layout)/my-account/assistants/page.tsx with its access check, and add the menu entry, hidden while the flag is off, in PAGES/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx
- [X] T058 [US1] Create PAGES/assistant-invite/[token]/page.tsx and WEB/views/assistant-invite-view.tsx: opening changes nothing, Accept needs sign-in and a press, sign-in and sign-up return here, and disabled sign-up tells the visitor to ask the admin. Send the headers required by contracts/http-routes.md from apps/web/proxy.ts and load no third-party scripts
- [X] T059 [US1] Add the invite, sign-in return, link, code and removal journeys to apps/web/playwright/assistant-access.e2e.ts

**Checkpoint**: Delegations can be granted, joined and ended. Do not announce to users yet: a delegation gives no ability until Story 2.

---

## Phase 4: User Story 2 - One inbox for every principal (Priority: P1)

**Goal**: An assistant sees and handles all their principals' bookings in one list.

**Independent Test**: Give one assistant three principals with bookings in different states, perform each action, and check booking, attendee email and history (quickstart scenario 2).

**Depends on**: Phase 2 Part C and Story 1's delegations (seed rows to test before Story 1 is finished).

### Tests for User Story 2

- [X] T060 [P] [US2] Integration test for views, filters, cursor, 7-day cancellations, guest-only bookings excluded and no leak between principals, in AA/services/AssistantInboxService.integration-test.ts
- [X] T061 [P] [US2] Test each action for a stranger's booking (`NOT_FOUND`), a decided or started one (`CONFLICT` with status), an assistant's own `credentialId` refused, and use of the principal's identity, calendars and credentials, in ROUTERS/assistants/inbox/inbox.handlers.test.ts

### Implementation for User Story 2

- [X] T062 [US2] Add all inbox strings to packages/i18n/locales/en/common.json
- [X] T063 [P] [US2] Create packages/lib/dto/AssistantInboxBookingDto.ts with exactly the row fields in contracts/trpc-api.md
- [X] T064 [P] [US2] Implement the organizer-only list query with `select` and a cursor in AA/repositories/PrismaAssistantInboxRepository.ts
- [X] T065 [US2] Implement AA/services/AssistantInboxService.ts: views, filters and `allowedActions` by booking state and level; update last activity on actions
- [X] T066 [US2] Implement ROUTERS/assistants/inbox/resolveInboxAction.ts: find the delegation from the booking's organizer to the caller, load the principal as the handler's user (role `USER`, own profile), build the attribution, and map conflicts to `CONFLICT` with `currentStatus`
- [X] T067 [US2] Add `list`, `confirm`, `decline` and `requestReschedule` in ROUTERS/assistants/inbox/, requiring a pending booking with a future start for decisions
- [X] T068 [P] [US2] Add `cancel`, `addGuests`, `changeLocation`, `locationOptions` and `markNoShow` in ROUTERS/assistants/inbox/
- [X] T069 [US2] Register the inbox procedures in ROUTERS/assistants/_router.ts and record `INBOX_ACTION` for each
- [X] T070 [US2] In apps/web/app/api/cancel/route.ts, apps/web/pages/api/book/event.ts and apps/web/pages/api/book/recurring-event.ts, detect a signed-in assistant with a delegation from the booking's organizer, attribute the change, and run it with the principal's user id so a reschedule has the same effect as the principal's own (FR-022, FR-045). For anyone else keep today's behaviour. Add tests beside each route
- [X] T071 [P] [US2] Build the list, filters and empty states with keyboard support in WEB/components/inbox/InboxList.tsx, InboxFilters.tsx and InboxRow.tsx
- [X] T072 [P] [US2] Build the inline actions and dialogs, reusing the existing booking dialogs where possible, and show the current status on a conflict, in WEB/components/inbox/InboxActions.tsx
- [X] T073 [US2] Create PAGES/(main-nav)/assistant-inbox/page.tsx with its access check, and show the navigation entry only when `assistant.navigation` allows it, in apps/web/modules/shell/navigation/Navigation.tsx and apps/web/modules/shell/navigation/useMobileMoreItems.ts
- [X] T074 [US2] Add inbox confirm, decline, reschedule and cancel journeys, with email and history checks, to apps/web/playwright/assistant-access.e2e.ts

**Checkpoint**: Stories 1 and 2 form the first complete product.

---

## Phase 5: User Story 5 - See when a principal is free (Priority: P2)

**Goal**: A week view of free and busy time with nothing private in it.

**Independent Test**: Give a principal distinctively titled private events, then search every response an assistant can obtain for those titles and the calendar's name (quickstart scenario 5).

**Depends on**: Phase 2 Part B. Only the last task needs Story 2's inbox page.

### Tests for User Story 5

- [X] T075 [P] [US5] Search full serialized results and errors for seeded titles, descriptions, locations, participants, calendar names and out-of-office reasons in AA/services/PrincipalCalendarService.test.ts

### Implementation for User Story 5

- [X] T076 [US5] Add Calendar tab strings to packages/i18n/locales/en/common.json
- [X] T077 [P] [US5] Create packages/lib/dto/AssistantCalendarDto.ts as strict schemas for the week and event-type outputs in contracts/trpc-api.md
- [X] T078 [US5] Implement AA/services/PrincipalCalendarService.ts over packages/features/availability/lib/getUserAvailability.ts, building new objects from named fields; `bookingTitle` only for bookings the principal organizes, and provider errors replaced by a generic one
- [X] T079 [US5] Add `calendar.week` and `calendar.eventTypes` in ROUTERS/assistants/calendar/ and register them in ROUTERS/assistants/_router.ts
- [X] T080 [US5] Build WEB/components/PrincipalCalendar.tsx on the existing weekly view, with text alternatives for busy and free times, and add it as the inbox's Calendar tab in PAGES/(main-nav)/assistant-inbox/page.tsx

**Checkpoint**: The Calendar tab works at every level, including Bookings.

---

## Phase 6: User Story 3 - Act as a principal (Priority: P2)

**Goal**: An assistant uses the usual pages in a principal's account, within the level and nothing more.

**Independent Test**: At each level, exercise every section inside and outside it, through pages and by calling the operations directly (quickstart scenario 3).

**Depends on**: Phase 2 Part C, Story 5's calendar service.

**⚠️ Release as one unit**: keep switching disabled until T114 passes. A missing page guard or cache bypass is not safe.

### Tests for User Story 3

- [X] T081 [P] [US3] Contract test that walks `appRouter` and compares every `assistantAccess` annotation with the table in contracts/access-policy.md, in packages/trpc/server/assistantAccessPolicy.test.ts
- [X] T082 [P] [US3] Test switching with someone else's delegation, extra fields, a client-supplied claim, and an impersonation session, plus the `null` default of `getServerSession`, in packages/features/auth/lib/actingAs.test.ts
- [X] T083 [P] [US3] Test each step of "Order of checks" in contracts/access-policy.md, including missing and mismatched headers, an admin principal, and no added queries without a claim, in packages/trpc/server/middlewares/sessionMiddleware.test.ts
- [X] T084 [P] [US3] Integration test that removal, leaving, a lowered level, locking and switch-off apply to the next request for tRPC, REST and pages, in packages/trpc/server/assistantAccessRevocation.integration-test.ts

### Session and enforcement

- [X] T085 [US3] Add the `actingAs: { delegationId }` claim to `JWT` and `Session` in packages/types/next-auth.d.ts
- [X] T086 [US3] Handle `update({ assistantSwitch })` in the JWT callback of packages/features/auth/lib/next-auth-options.ts: verify against `token.sub`, refuse impersonation sessions, ignore other values, never accept the claim from the client, and record `SWITCHED` and `SWITCHED_BACK`. Keep the claim out of reach of the existing copy of client values
- [X] T087 [US3] Return `null` when the claim is present unless `allowActingAs` is passed, and otherwise the assistant's identity plus the claim, in packages/features/auth/lib/getServerSession.ts; check that its cache cannot mix the two results
- [X] T088 [US3] Add the `AssistantAccessMeta` type to packages/trpc/server/trpc.ts
- [X] T089 [US3] Implement the order of checks in packages/trpc/server/middlewares/sessionMiddleware.ts and opt in at packages/trpc/server/createContext.ts and packages/features/auth/lib/userFromSessionUtils.ts: replace `ctx.user` with the principal, set `ctx.actingAs`, check the named booking, record `ACTING_CHANGE`, and update last activity
- [X] T090 [US3] Send `x-cal-acting-context` from apps/web/app/_trpc/trpc-client.ts and packages/trpc/react/trpc.ts, and from the direct requests in apps/web/components/booking/CancelBooking.tsx, packages/features/bookings/lib/create-booking.ts, packages/features/bookings/lib/create-recurring-booking.ts and apps/web/modules/calendars/components/CalendarSwitch.tsx, reading it from the rendered page rather than the live session

### Bookings level

- [X] T091 [US3] Annotate the Bookings-level procedures of contracts/access-policy.md in ROUTERS/bookings/_router.tsx, ROUTERS/me/_router.tsx, ROUTERS/apps/_router.tsx and packages/trpc/server/routers/loggedInViewer/_router.tsx, and pass attribution from `ctx.actingAs` to the handlers changed in T036 and T037
- [X] T092 [US3] Restrict lists and counts to bookings the principal organizes while acting, in ROUTERS/bookings/get.handler.ts and ROUTERS/me/bookingUnconfirmedCount.handler.ts
- [X] T093 [US3] Return the reduced object of research.md R4 while acting in ROUTERS/me/get.handler.ts, with a test in ROUTERS/me/get.handler.test.ts
- [X] T094 [US3] Opt in with the rules of contracts/access-policy.md, including the header check, in apps/web/app/api/cancel/route.ts, apps/web/pages/api/book/event.ts and apps/web/pages/api/book/recurring-event.ts

### Bookings & availability level

- [X] T095 [US3] Extract travel schedule changes from ROUTERS/me/updateProfile.handler.ts into packages/features/travelSchedule/services/TravelScheduleService.ts with its repository, keep `updateProfile` working through it, and add `travelSchedules.update` in ROUTERS/travelSchedules/_router.tsx
- [X] T096 [US3] Annotate ROUTERS/availability/_router.tsx, ROUTERS/availability/schedule/_router.tsx, ROUTERS/holidays/_router.ts, ROUTERS/ooo/_router.tsx and ROUTERS/travelSchedules/_router.tsx; accept only the principal's own id for `userId` and `forUserId`
- [X] T097 [US3] Never request event titles when `ctx.actingAs` is set in ROUTERS/availability/user.handler.ts, as a second safeguard behind the refusal
- [X] T098 [US3] While acting, show WEB/components/PrincipalCalendar.tsx instead of the calendar and hide connected-calendar details in apps/web/modules/troubleshooter/components/Troubleshooter.tsx; the principal's own view is unchanged (FR-034)
- [X] T099 [US3] Offer the travel schedule editor on the Availability page while acting, reusing apps/web/components/settings/TravelScheduleModal.tsx in apps/web/modules/availability/availability-view.tsx, because its usual page (General settings) is closed to assistants

### Full level

- [X] T100 [US3] Annotate the Full-level procedures in ROUTERS/eventTypes/_router.ts, ROUTERS/eventTypes/heavy/_router.ts, ROUTERS/calendars/_router.tsx, ROUTERS/apps/_router.tsx, ROUTERS/availability/schedule/_router.tsx and packages/trpc/server/routers/loggedInViewer/_router.tsx
- [X] T101 [US3] Implement the "Field rules for `eventTypes`" of contracts/access-policy.md in AA/lib/assertEventTypeChangeAllowed.ts with tests, and call it from ROUTERS/eventTypes/heavy/create.handler.ts, duplicate.handler.ts and update.handler.ts
- [X] T102 [US3] Add a read-only mode that writes no default destination to packages/features/calendars/lib/getConnectedDestinationCalendars.ts, use it while acting in ROUTERS/calendars/connectedCalendars.handler.ts, and return no credential data from ROUTERS/apps/integrations.handler.ts
- [X] T103 [US3] Opt in at Full level, checking that credential and event type belong to the principal, in apps/web/app/api/availability/calendar/route.ts

### Pages and interface

- [X] T104 [US3] Add banner, menu, access-ended and unavailable-control strings to packages/i18n/locales/en/common.json
- [X] T105 [US3] Add `acting.current`, and allow it and the current principal's calendar procedures while acting, in ROUTERS/assistants/acting/current.handler.ts and ROUTERS/assistants/_router.ts
- [X] T106 [US3] Create apps/web/lib/assistant-access/requirePageAccess.ts: resolve the live level, redirect to `/bookings/upcoming` when it is too low and to `/assistant-access-ended` when access has ended
- [X] T107 [US3] Use the guard in PAGES/(main-nav)/bookings/[status]/page.tsx, PAGES/(main-nav)/booking/[uid]/logs/page.tsx, PAGES/(main-nav)/availability/page.tsx, PAGES/availability/[schedule]/page.tsx, PAGES/availability/troubleshoot/page.tsx and PAGES/settings/(settings-layout)/my-account/out-of-office/page.tsx, and bypass `unstable_cache` while acting
- [X] T108 [US3] Do the same in PAGES/(main-nav)/event-types/page.tsx, PAGES/event-types/[type]/page.tsx and PAGES/settings/(settings-layout)/my-account/calendars/page.tsx
- [X] T109 [US3] Redirect pages closed at every level by the claim's presence alone in apps/web/proxy.ts, leaving public pages, sign-out, `/assistant-access-ended` and token pages reachable; test in apps/web/test/lib/proxy.assistantAccess.test.ts
- [X] T110 [US3] Build the banner and place it on every signed-in page in WEB/components/ActingAsBanner.tsx and apps/web/modules/shell/Shell.tsx, and add Act as and Switch back with a full page load to apps/web/modules/shell/user-dropdown/UserDropdown.tsx
- [X] T111 [US3] Create PAGES/assistant-access-ended/page.tsx, which clears the claim and explains, and send the browser there on `ASSISTANT_ACCESS_ENDED` from apps/web/app/_trpc/query-client.ts
- [X] T112 [US3] While acting, hide sections outside the level and skip shell queries that are now refused, in apps/web/modules/shell/navigation/Navigation.tsx, apps/web/modules/shell/navigation/useMobileMoreItems.ts, apps/web/modules/shell/banners/useBanners.ts, apps/web/modules/shell/Kbar.tsx and PAGES/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx
- [X] T113 [US3] Make controls outside the level unavailable on allowed pages (event-type delete, webhooks, destination calendar, connecting apps, reporting, charging, recordings), and replace `useSession()` used for data with `me.get` or `acting.current`, in apps/web/modules/event-types/, apps/web/modules/bookings/, apps/web/modules/availability/, apps/web/components/booking/ and apps/web/modules/settings/my-account/
- [X] T114 [US3] Extend apps/web/playwright/assistant-access.e2e.ts to visit every allowed page at each of the three levels without refused requests, every closed page with a redirect, the two-factor routes with 401, and a stale tab after switching with nothing saved. All Story 3 tests must pass before switching is enabled

**Checkpoint**: Acting-as mode is complete and can be enabled as a whole.

---

## Phase 7: User Story 4 - Handle requests from team chat (Priority: P2)

**Goal**: Requests arrive in the team's chat with Accept and Decline buttons that work without signing in.

**Independent Test**: Configure a channel of each kind, including an approved internal one, send a sample, trigger each event, and press the buttons signed out (quickstart scenario 4).

**Depends on**: Phase 2 Part C and Story 2's action handling. Internal hosts need an approval: use Story 8's admin page, or insert the settings row when testing before it exists.

### Tests for User Story 4

- [X] T115 [P] [US4] Test the real client against local servers: address table, IP literals, redirects to private addresses, changing DNS answers, more than 3 redirects, slow and oversized responses, in AA/lib/outbound/safeChatRequest.test.ts
- [X] T116 [P] [US4] Run every required input of contracts/chat-messages.md through every formatter in AA/lib/chat-formatters/chatFormatters.test.ts
- [X] T117 [P] [US4] Integration test that GET changes nothing, POST acts once, and used, started, decided, foreign, ended and feature-off links answer as contracts/http-routes.md says, in AA/services/AssistantActionLinkService.integration-test.ts
- [X] T118 [P] [US4] Integration test for three attempts, no duplicate or lost attempt after a crash, rechecks before each attempt, and unaffected bookings, in AA/services/ChatNotificationService.integration-test.ts

### Implementation for User Story 4

- [X] T119 [US4] Add notification settings, message, action page and booking-question strings to packages/i18n/locales/en/common.json
- [X] T120 [P] [US4] Add optional `showInNotifications` to `fieldSchema` in packages/prisma/zod-utils.ts and its switch in apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx, off by default and unavailable while acting, per the "Booking field JSON" row of `data-model.md`
- [X] T121 [P] [US4] Implement AA/lib/outbound/safeChatRequest.ts on `node:http` and `node:https` as described in research.md R10, using AA/lib/outbound/addressPolicy.ts for every hop, bounded reading of the response, and no address in errors or logs
- [X] T122 [P] [US4] Implement the shared text cleaning, the `AssistantChatMessage` type and the Slack, Google Chat and Teams formatters in AA/lib/chat-formatters/
- [X] T123 [US4] Implement the Mattermost, Rocket.Chat, Zulip and generic formatters and the product lookup in AA/lib/chat-formatters/
- [X] T124 [P] [US4] Implement AA/repositories/PrismaAssistantNotificationPreferenceRepository.ts, encrypting on write and returning only the masked form except to the sender, per `data-model.md` `AssistantNotificationPreference.chatUrlEncrypted` and `AssistantNotificationPreference.chatUrlMasked`
- [X] T125 [P] [US4] Implement AA/repositories/PrismaAssistantActionLinkRepository.ts, per `data-model.md` `AssistantActionLink.tokenHash`, `AssistantActionLink.expiresAt` and `AssistantActionLink.usedAt`
- [X] T126 [P] [US4] Implement AA/repositories/PrismaAssistantChatDeliveryRepository.ts with the conditional claim, creating the next task in the same transaction, per `data-model.md` `AssistantChatDelivery.attemptCount` and `AssistantChatDelivery.status`
- [X] T127 [US4] Implement issue, inspect and authorize in AA/services/AssistantActionLinkService.ts, setting the route from `data-model.md` `AssistantActionLink.channel` and limiting each link to its `AssistantActionLink.action`
- [X] T128 [US4] Implement AA/services/ChatNotificationService.ts: `notify` creates deliveries for subscribed assistants and starts the first attempt without being awaited; each attempt rechecks delegation, preference and booking, issues links, sends, and records `CHAT_DELIVERY`. `sendSample` uses fixed text and the sample throttle. Subscriptions follow `data-model.md` `AssistantNotificationPreference.notifyNewRequest`, `AssistantNotificationPreference.notifyCancellation` and `AssistantNotificationPreference.notifyReschedule`
- [X] T129 [US4] Register `assistantChatDelivery`, whose payload is only `{ deliveryId, attempt }`, in packages/features/tasker/tasker.ts, packages/features/tasker/tasks/index.ts and packages/features/tasker/tasks/assistantChatDelivery.ts
- [X] T130 [US4] Call `notify` after the change is saved, swallowing and logging failures, in packages/features/bookings/lib/handleBookingRequested.ts, packages/features/bookings/lib/service/RegularBookingService.ts, packages/features/bookings/lib/handleCancelBooking.ts and ROUTERS/bookings/requestReschedule.handler.ts, including seated bookings; test that a failing or slow notifier changes nothing
- [X] T131 [US4] Add `assistant.updateNotifications` and `assistant.sendSample` in ROUTERS/assistants/assistant/ and register them in ROUTERS/assistants/_router.ts
- [X] T132 [US4] Build the notification settings dialog (product, masked address, events, digest switch, sample with status and plain-text body, and a prompt to ask the admin for unapproved hosts) in WEB/components/NotificationSettingsDialog.tsx, opened from WEB/components/PeopleIAssist.tsx
- [X] T133 [US4] Implement `POST` in apps/web/app/api/assistant-action/[token]/route.ts: take action and booking from the stored link, run the confirm handler as the principal with chat or digest attribution, and answer as contracts/http-routes.md says, without creating a session
- [X] T134 [US4] Create PAGES/assistant-action/[token]/page.tsx and WEB/views/assistant-action-view.tsx with a single button, the same protective headers as the invitation page (apps/web/proxy.ts), and the booking's status only while the delegation is active
- [X] T135 [US4] Add save, sample, GET without effect, signed-out press and removed-assistant journeys, using a local receiver, to apps/web/playwright/assistant-access.e2e.ts

**Checkpoint**: Chat works for public addresses and approved internal ones.

---

## Phase 8: User Story 6 - Review what assistants did (Priority: P3)

**Goal**: Principals see 90 days of assistant actions on their own bookings.

**Independent Test**: Act through the inbox, acting-as mode and chat, then check that each action appears once with the right assistant, also after that account is deleted (quickstart scenario 6.1).

- [X] T136 [P] [US6] Integration test for the 90-day limit, cursor, removed and deleted assistants, an assistant of two principals, and one entry per action, in AA/services/AssistantAuditService.integration-test.ts
- [X] T137 [US6] Add activity strings to packages/i18n/locales/en/common.json
- [X] T138 [US6] Implement `listActivity` in AA/services/AssistantAuditService.ts, selecting through the principal's delegations, per `data-model.md` `BookingAudit.delegationId`
- [X] T139 [US6] Add `principal.activity` in ROUTERS/assistants/principal/activity.handler.ts and register it in ROUTERS/assistants/_router.ts
- [X] T140 [US6] Build WEB/components/AssistantActivity.tsx and add it to PAGES/settings/(settings-layout)/my-account/assistants/page.tsx

**Checkpoint**: Principals can review delegated work.

---

## Phase 9: User Story 7 - Receive a daily digest (Priority: P3)

**Goal**: One email at 07:00 local time with pending requests and the day's bookings.

**Independent Test**: Use two assistants in different time zones, one with the digest off for a principal, and check time and content (quickstart scenario 6.2).

**Depends on**: Story 4's action links (T127, T133, T134) and question setting (T120). If this ships before Story 4, build those four tasks first.

- [X] T141 [P] [US7] Test 30- and 45-minute zones, daylight-saving changes, repeated runs, catch-up until 09:00, ended or switched-off principals, and nothing to report, in AA/services/AssistantDigestService.test.ts
- [X] T142 [US7] Add digest strings to packages/i18n/locales/en/common.json
- [X] T143 [P] [US7] Implement AA/repositories/PrismaAssistantDigestDeliveryRepository.ts, claiming one row per person and day, per `data-model.md` `AssistantDigestDelivery.assistantId`, `AssistantDigestDelivery.localDate`, `AssistantDigestDelivery.status` and `AssistantDigestDelivery.attemptCount`
- [X] T144 [P] [US7] Create packages/emails/src/templates/AssistantDigestEmail.tsx and packages/emails/templates/assistant-digest-email.ts, export and send them through packages/emails/src/templates/index.ts and packages/emails/assistant-email-service.ts, grouped by principal with times in each principal's zone. Attendee text must not become a link or formatting in mail clients
- [X] T145 [US7] Implement AA/services/AssistantDigestService.ts, honouring `data-model.md` `AssistantNotificationPreference.digestEnabled`, issuing links with the digest channel, and recording `DIGEST_DELIVERY`
- [X] T146 [US7] Create apps/web/app/api/cron/assistant-digest/route.ts with the authentication of the existing jobs, and schedule it every 15 minutes in apps/web/vercel.json, .github/workflows/cron-assistantDigest.yml and apps/web/cron-tester.ts

**Checkpoint**: Digests arrive once a day, or not at all when empty.

---

## Phase 10: User Story 8 - Control the feature across the instance (Priority: P3)

**Goal**: Admins cap levels, limit assistants and approve internal chat hosts. The switch and server-side enforcement already exist from Phase 2.

**Independent Test**: Change each setting and check new and existing delegations (quickstart scenario 6.3 and 6.4).

**Note**: Needs only Phase 2. Bring it forward if the partners with internal chat servers start with Story 4.

- [X] T147 [P] [US8] Test that only admins can read or change settings, also while the feature is off, that never-allowed hosts are rejected, and that a lowered maximum or limit affects existing and new delegations as in FR-057, in ROUTERS/assistants/admin/admin.handlers.test.ts
- [X] T148 [US8] Add admin strings to packages/i18n/locales/en/common.json
- [X] T149 [US8] Add `admin.getSettings` and `admin.updateSettings` with `authedAdminProcedure` in ROUTERS/assistants/admin/ and register them in ROUTERS/assistants/_router.ts, validating `data-model.md` `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal` and `AssistantAccessSettings.approvedChatHosts`
- [X] T150 [US8] Create PAGES/settings/(admin-layout)/admin/assistant-access/page.tsx and WEB/views/admin-assistant-access-view.tsx, explaining `host:port` approvals and linking to the feature switch, and add the menu entry in PAGES/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx

**Checkpoint**: All stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T151 Implement AA/services/AssistantMaintenanceService.ts with tests and call it from apps/web/app/api/cron/assistant-digest/route.ts: mark invitations expired, reconcile locked and deleted accounts, and delete old links, throttles and locks, and events past the retention stated for `AssistantAccessEvent` in data-model.md
- [X] T152 [P] Write queries for the five measures of FR-054, in total and per week or day as stated, in AA/repositories/PrismaAssistantMetricsRepository.ts with an integration test
- [X] T153 [P] Seed 14 principals with 5,000 bookings each in scripts/seed-assistant-access.ts, measure the inbox against 2 seconds (SC-003), and correct the query or its indexes if it misses
- [X] T154 [P] Test that logs, events and task payloads contain no link secret, code, chat address, action link or message content, in AA/services/secretLeakage.test.ts
- [X] T155 Check every procedure and REST route available to signed-in users against contracts/access-policy.md at each level (SC-006), including routes under apps/web/pages/api/ and packages/app-store/, and correct any that grants more
- [ ] T156 [P] Check new pages and dialogs by keyboard and screen reader and correct problems in WEB/ (FR-058)
  - **Open**: keyboard use, focus order, focus return and accessible names were checked in Chromium and corrected. Still to do: a check with a real screen reader.
- [ ] T157 Check every required input on a real instance of each chat product, Zulip especially, and correct AA/lib/chat-formatters/ as needed
  - **Open**: no instance of any chat product was available. The formatters are covered by unit tests, and delivery by a browser test with a generic webhook only.
- [X] T158 [P] Document the scheduled jobs, `host:port` approvals, private certificate authorities, the action links' open use by channel members, and the lack of retries and digests without a scheduler, in apps/docs/content/assistant-access.mdx
- [X] T159 Run every scenario and the automated checks in specs/001-assistant-access/quickstart.md, including `yarn type-check:ci --force` and `yarn biome check .`
  - Scenarios were run as unit, integration and browser tests, not by hand. `yarn biome check .` fails for the repository as it did before; the files of this feature have no errors.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► 2A ─► 2B ─┬─► US1 ─────────────► US2 ─► US4 ─► US7
                   ├─► 2C ─► US2, US3, US4, US6
                   ├─► US5 ─► US3
                   └─► US8
All desired stories ─► Polish
```

| Story | Needs | Can start once |
|---|---|---|
| US1 (P1) | 2A, 2B | Foundation is ready |
| US2 (P1) | 2C, US1 | Rows can be seeded before US1's pages exist |
| US5 (P2) | 2B; the tab needs US2's page | Service can start with US2 |
| US3 (P2) | 2C, US1, US5's service and view | US5 is done |
| US4 (P2) | 2C, US1, US2's action handling | US2 is done |
| US6 (P3) | 2C, US1's page | Data comes from whichever of US2, US3, US4 exist |
| US7 (P3) | US1, US4's links and pages | US4 is done |
| US8 (P3) | 2B | Any time after the foundation |

### Within Each Story

Tests, then repositories and helpers, then services, handlers, router registration, components, pages and E2E. These files are shared by several stories, so changes to them must be merged one at a time: `packages/prisma/schema.prisma`, `packages/i18n/locales/en/common.json`, `ROUTERS/assistants/_router.ts`, `apps/web/proxy.ts`, the booking handlers and `apps/web/playwright/assistant-access.e2e.ts`.

### Pull Requests

Keep each PR under 500 lines and 10 code files, in draft, with the feature off. The subheadings of Phases 2 and 6 are natural boundaries but still need splitting. Suggested first PRs:

1. T004–T005: API v2 identity (security fix, on its own)
2. T006–T012: decision lock and recording of decisions
3. T013–T014: forged attribution

---

## Parallel Examples

**Foundation, Part B** (after T016): T017, T018, T019, T020, T021, T022 and T023.

**User Story 1**: tests T040, T041, T042 and T043 together; later T051, T052 and T053; then T055 and T056.

**User Story 2**: T060 with T061; T063 with T064; T071 with T072.

**User Story 5**: T075 with T077; the whole service alongside User Story 2.

**User Story 3**: T081, T082, T083 and T084. Implementation is mostly sequential because it builds on T089.

**User Story 4**: T115, T116, T117 and T118; then T120, T121, T122, T124, T125 and T126.

**User Story 7**: T141, T143 and T144. **User Stories 6 and 8** have one test task each and are otherwise sequential, but can run alongside each other.

---

## Implementation Strategy

### MVP

1. Ship Phase 2 Part A at once, by 2027-01-18.
2. Finish the foundation and Story 1, then validate it on its own.
3. Add Story 2 before giving it to anyone. Story 1 is the smallest testable increment, but Stories 1 and 2 together are the first useful product.

### Incremental Delivery

1. Stories 1 and 2: named access and the inbox
2. Story 5: calendar, then Story 3 as one release
3. Story 4 and Story 8: chat with approved internal hosts, needed by two beta partners
4. Stories 6 and 7, then polish

With several developers, after the foundation: one on Stories 1 and 2, one on Stories 5 and 3, one on Story 8 and then Story 4 once Story 2's action handling is merged.

---

## Decisions Made While Generating Tasks

Nobody was available to confirm these.

| Decision | Reason |
|---|---|
| Story 5 is built before Stories 3 and 4 | Same priority; Story 3 must replace the Troubleshooter's calendar, and the plan uses this order |
| Attribution is foundational, although Story 1 does not need it | Four stories depend on it |
| All remaining tables are created in Phase 2 | Ending a delegation must clean up chat addresses, links and deliveries from the start |
| Travel schedules are edited on the Availability page while acting (T099) | The spec includes them in the second level, but their only page, General settings, is closed to assistants, and the plan names no other |
| More account-deletion callers are covered than the plan's three (T050) | The repository has further ones: the NextAuth adapter, `UserRepository.deleteMany` and API v2 |
| Rescheduling by an assistant runs with the principal's user id (T070) | Otherwise it could be treated as an attendee's change and need confirmation again, contradicting FR-022 |
| The acting header is also sent by direct requests, not only tRPC (T090) | The contract requires it on all browser mutations, and four callers bypass tRPC |
