---
description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: No separate test-writing tasks are included because the feature specification does not explicitly request TDD or implementation of tests. Each story includes its independent verification criterion from the specification.

**Organization**: Tasks are grouped by user story in specification priority order. Shared persistence and authorization prerequisites are in Setup and Foundational phases.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it has no dependency on their unfinished work and edits different files
- **[Story]**: User story label for story-specific tasks
- Descriptions name the implementation files and cite canonical constrained fields in `data-model.md` where applicable

## Path Conventions

Repository-root paths follow the monorepo layout in `plan.md`: `packages/prisma/`, `packages/features/`, `packages/trpc/`, and `apps/web/`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature package and persistent model foundation used by the user stories.

- [X] T001 [P] Create the Assistant Access feature package manifest and source entry point in `packages/features/assistant-access/package.json` and `packages/features/assistant-access/index.ts`, following neighboring feature package conventions without adding dependencies.
- [X] T002 Add Assistant Access enums and settings, invitation, and delegation Prisma models and relations in `packages/prisma/schema.prisma`; implement all field types, defaults, lifecycle rules, and indexes cited from `data-model.md`: `AssistantAccessSettings.id`, `AssistantAccessSettings.enabled`, `AssistantAccessSettings.maximumAccessLevel`, `AssistantAccessSettings.maximumAssistantsPerPrincipal`, `AssistantAccessSettings.updatedByUserId`, `AssistantAccessSettings.createdAt`, `AssistantAccessSettings.updatedAt`, `AssistantInvitation.id`, `AssistantInvitation.principalUserId`, `AssistantInvitation.invitedEmail`, `AssistantInvitation.label`, `AssistantInvitation.accessLevel`, `AssistantInvitation.status`, `AssistantInvitation.inviteTokenHash`, `AssistantInvitation.joinCodeCiphertext`, `AssistantInvitation.joinCodeLookupHash`, `AssistantInvitation.createdAt`, `AssistantInvitation.expiresAt`, `AssistantInvitation.resentAt`, `AssistantInvitation.acceptedAt`, `AssistantInvitation.canceledAt`, `AssistantInvitation.expiredAt`, `AssistantInvitation.acceptedAssistantUserId`, `AssistantInvitation.delegationId`, `AssistantDelegation.id`, `AssistantDelegation.principalUserId`, `AssistantDelegation.assistantUserId`, `AssistantDelegation.activePairKey`, `AssistantDelegation.accessLevel`, `AssistantDelegation.label`, `AssistantDelegation.startedAt`, `AssistantDelegation.lastActivityAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.endReason`, `AssistantDelegation.createdAt`, and `AssistantDelegation.updatedAt`.
- [X] T003 Add per-delegation notification preference and single-use action token Prisma models in `packages/prisma/schema.prisma`, including unique and relation constraints cited from `data-model.md`: `AssistantNotificationPreference.id`, `AssistantNotificationPreference.delegationId`, `AssistantNotificationPreference.provider`, `AssistantNotificationPreference.webhookUrlCiphertext`, `AssistantNotificationPreference.chatEnabled`, `AssistantNotificationPreference.dailyDigestEnabled`, `AssistantNotificationPreference.notifyNewRequests`, `AssistantNotificationPreference.notifyCancellations`, `AssistantNotificationPreference.notifyReschedules`, `AssistantNotificationPreference.createdAt`, `AssistantNotificationPreference.updatedAt`, `AssistantActionToken.id`, `AssistantActionToken.tokenHash`, `AssistantActionToken.delegationId`, `AssistantActionToken.bookingUid`, `AssistantActionToken.action`, `AssistantActionToken.expiresAt`, `AssistantActionToken.consumedAt`, and `AssistantActionToken.createdAt`.
- [X] T004 Create the Prisma migration under `packages/prisma/migrations/` for the Assistant Access enums, tables, user relations, foreign keys, singleton/settings constraints, and uniqueness/index rules defined in `packages/prisma/schema.prisma` and `data-model.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared authorization and capability policy that every principal-scoped operation must use.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [X] T005 [P] Define the access-level capability matrix and explicit level ranking in `packages/features/assistant-access/lib/access-level.ts`, covering booking, availability, event type, and conflict-calendar capabilities from `data-model.md` and `spec.md`.
- [X] T006 Implement the shared current-state authorization service in `packages/features/assistant-access/services/AssistantAccessPolicyService.ts`; on each protected operation resolve the enabled instance setting, active delegation, current access level, and both account lock states (`data-model.md`: `User.locked`) from Prisma using explicit `select` projections.
- [X] T007 Add shared token digest, secure random generation, and encryption helpers in `packages/features/assistant-access/lib/secret.ts` using existing repository crypto utilities and `CALENDSO_ENCRYPTION_KEY`; expose typed helpers for invitation tokens, join codes, and action capabilities without returning stored digests or ciphertext.

**Checkpoint**: Persistence and fail-closed access policy are available to each story implementation.

---

## Phase 3: User Story 1 - Invite and onboard an assistant (Priority: P1) 🎯 MVP

**Goal**: A principal can invite a user by link or six-digit code, and the accepting signed-in user becomes the assistant under their own account.

**Independent Test**: Enable Assistant Access and configure the principal within the instance limit; invite a second user at a chosen level, accept by link or code while signed in (including with a different account email), and verify the active delegation without using the principal's credentials.

### Implementation for User Story 1

- [X] T008 [US1] Implement invitation create, resend, cancel, link acceptance, and code acceptance lifecycle services in `packages/features/assistant-access/services/AssistantInvitationService.ts`; enforce pending-only redemption, normalized duplicate checks, 14-day original expiry, resend invalidation, rate limits, transactional terminal transitions, and secret clearing according to `data-model.md` fields `AssistantInvitation.invitedEmail`, `AssistantInvitation.label`, `AssistantInvitation.accessLevel`, `AssistantInvitation.status`, `AssistantInvitation.inviteTokenHash`, `AssistantInvitation.joinCodeCiphertext`, `AssistantInvitation.joinCodeLookupHash`, `AssistantInvitation.expiresAt`, `AssistantInvitation.resentAt`, `AssistantInvitation.acceptedAt`, `AssistantInvitation.canceledAt`, `AssistantInvitation.expiredAt`, `AssistantInvitation.acceptedAssistantUserId`, and `AssistantInvitation.delegationId`.
- [X] T009 [US1] Add invitation and activation email templates and delivery calls in `packages/features/assistant-access/services/AssistantInvitationEmailService.ts`, including the invitation link and principal's six-digit code and the principal confirmation with assistant identity and granted level.
- [X] T010 [P] [US1] Define Zod inputs and typed outputs for invitation create, resend, cancel, accept-link, and accept-code operations in `packages/trpc/server/routers/viewer/assistantAccess/invitations.schema.ts`.
- [X] T011 [US1] Add authenticated tRPC handlers for invitation lifecycle operations in `packages/trpc/server/routers/viewer/assistantAccess/invitations.handler.ts`, delegating business rules to `AssistantInvitationService` and returning only contract-approved fields.
- [X] T012 [US1] Mount invitation lifecycle procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx` and expose the router through `packages/trpc/server/routers/viewer/_router.tsx`.
- [X] T013 [P] [US1] Build the invitation landing page in `apps/web/app/(use-page-wrapper)/assistant-invites/[token]/page.tsx` so the pending token survives sign-in or registration and returns the signed-in user to an explicit accept action.
- [X] T014 [US1] Build the six-digit code join flow in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/join/page.tsx` and its form in `apps/web/modules/assistant-access/JoinCodeForm.tsx`.
- [X] T015 [US1] Add principal invitation creation and pending-invite controls to `apps/web/modules/assistant-access/AssistantInvitationForm.tsx` for email, access level, optional label, resend, and cancel.

**Checkpoint**: A principal can invite and a signed-in assistant can accept by either supported redemption method.

---

## Phase 4: User Story 2 - Manage requests across principals in one inbox (Priority: P1)

**Goal**: An assistant can review and act on eligible bookings for all served principals from one filtered inbox.

**Independent Test**: Give an assistant active delegations to multiple principals with different booking states and access levels; verify combined rows, principal/status/date filters, permitted actions, assistant attribution, and no data exposure when there are no active delegations.

### Implementation for User Story 2

- [X] T016 [US2] Implement the paginated multi-principal inbox read model in `packages/features/assistant-access/services/AssistantInboxService.ts`; scope queries to current active delegations, support principal/status/date filters and the needs-action default, and return only explicit booking fields plus principal identity.
- [X] T017 [US2] Implement permitted booking action dispatch in `packages/features/assistant-access/services/AssistantBookingActionService.ts` for confirm, decline with reason, reschedule, request-reschedule, cancel, add guests, change location, and mark no-show; revalidate delegation and booking ownership and call existing booking handlers.
- [X] T018 [US2] Extend booking audit creation and attendee-facing booking messages with assistant actor, principal/delegation context, and on-behalf-of wording in `packages/features/booking-audit/lib/dto/types.ts` and `packages/features/bookings/lib/BookingEmailSmsHandler.ts`; use the context fields specified by `data-model.md` under `BookingAudit / AuditActor` (delegation ID, principal user ID/UUID, and `onBehalfOf`).
- [X] T019 [P] [US2] Define Zod schemas for inbox pagination/filter inputs and booking action inputs in `packages/trpc/server/routers/viewer/assistantAccess/inbox.schema.ts`.
- [X] T020 [US2] Add authenticated inbox query and booking action handlers in `packages/trpc/server/routers/viewer/assistantAccess/inbox.handler.ts`, delegating to feature services and preserving the assistant as the authenticated actor.
- [X] T021 [US2] Mount inbox query and action procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`.
- [X] T022 [US2] Build the Assistant Inbox page in `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` with principal, status, and date filters, request/upcoming/cancellation views, principal labels, pagination, and action affordances driven by returned capabilities.
- [X] T023 [P] [US2] Implement inbox booking rows and action controls in `apps/web/modules/assistant-access/AssistantInbox.tsx` and `apps/web/modules/assistant-access/AssistantInboxBookingRow.tsx`.

**Checkpoint**: Inbox data is scoped to active principals and booking actions use existing booking domain behavior with assistant attribution.

---

## Phase 5: User Story 3 - Act as a principal within granted access (Priority: P1)

**Goal**: An assistant can switch into a principal's context and use existing screens only within the current delegation tier.

**Independent Test**: For each access level, enter acting-as mode, inspect allowed sections and actions, directly request a restricted page and verify return to upcoming bookings, then switch to another principal or the assistant's own account.

### Implementation for User Story 3

- [X] T024 [US3] Implement acting-as context resolution, selection, and clear operations in `packages/features/assistant-access/services/AssistantActingAsService.ts`; treat the selected principal as navigation context only and resolve the active delegation and current tier on every request.
- [X] T025 [US3] Define acting-as context and principal selection schemas in `packages/trpc/server/routers/viewer/assistantAccess/actingAs.schema.ts` and authenticated handlers in `packages/trpc/server/routers/viewer/assistantAccess/actingAs.handler.ts`.
- [X] T026 [US3] Mount acting-as procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx` and set or clear a signed same-site server-owned context cookie through `apps/web/app/api/assistant-access/context/route.ts`.
- [X] T027 [P] [US3] Add account-menu principal switching, return-to-own-account control, and visible principal/access-level banner in `apps/web/modules/assistant-access/AssistantAccessSwitcher.tsx` and `apps/web/modules/assistant-access/ActingAsBanner.tsx`.
- [X] T028 [P] [US3] Add server-side acting-as route and procedure capability gates in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`, `apps/web/app/(use-page-wrapper)/(main-nav)/availability/page.tsx`, `apps/web/app/(use-page-wrapper)/availability/[schedule]/page.tsx`, `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/page.tsx`, `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx`, `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/calendars/page.tsx`, and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/out-of-office/page.tsx`; apply the same current-tier policy to owner-scoped procedures in `packages/trpc/server/routers/viewer/availability/`, `packages/trpc/server/routers/viewer/eventTypes/`, and `packages/trpc/server/routers/viewer/calendars/`, redirect restricted direct page requests to the selected principal's upcoming bookings, and exclude Settings → Assistants while acting as a principal.
- [X] T029 [US3] Route acting-as booking mutations through the existing booking handlers with assistant audit actor and principal context in `packages/features/assistant-access/services/AssistantBookingActionService.ts` and `packages/features/booking-audit/lib/dto/types.ts`.

**Checkpoint**: Acting-as context remains navigational, and every protected request enforces the current delegation tier and revocation state.

---

## Phase 6: User Story 5 - Review, change, or end a delegation (Priority: P1)

**Goal**: Principals can review, update, and remove assistants; assistants can leave; principals can inspect recent assistant activity.

**Independent Test**: Change an active assistant's level and label and verify the next request reflects them; remove or leave the delegation and verify inbox, acting-as, booking access, and queued notifications are denied; review the principal's last 90 days of attributed activity.

### Implementation for User Story 5

- [X] T030 [US5] Implement principal update/remove and assistant leave transitions in `packages/features/assistant-access/services/AssistantDelegationService.ts`; maintain historical ended periods, clear the active pair key, recheck the instance maximum on access-level changes, and notify a removed assistant by email using `data-model.md` fields `AssistantDelegation.activePairKey`, `AssistantDelegation.accessLevel`, `AssistantDelegation.label`, `AssistantDelegation.endedAt`, and `AssistantDelegation.endReason`.
- [X] T031 [US5] Connect account lock and deletion flows to terminate related delegations and pending invitations in `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts` and the delete operation in `packages/trpc/server/routers/viewer/users/_router.ts`; ensure policy checks still deny locked accounts immediately.
- [X] T032 [P] [US5] Implement principal-owned active assistant and pending invitation settings queries, including pending join-code decryption, in `packages/features/assistant-access/services/AssistantPrincipalSettingsService.ts` with explicit field projections.
- [X] T033 [P] [US5] Implement the principal's 90-day assistant activity query over `BookingAudit` in `packages/features/assistant-access/services/AssistantActivityService.ts`, filtering by principal/delegation context and returning assistant identity, action, timestamp, and booking reference.
- [X] T034 [US5] Define Zod schemas and authenticated handlers for principal settings, delegation update/remove, assistant leave, and activity queries in `packages/trpc/server/routers/viewer/assistantAccess/delegations.schema.ts` and `packages/trpc/server/routers/viewer/assistantAccess/delegations.handler.ts`.
- [X] T035 [US5] Mount delegation lifecycle, settings, and activity procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`.
- [X] T036 [US5] Build Settings → Assistants in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx` and `apps/web/modules/assistant-access/AssistantSettings.tsx` to show active assistants, access level, label, since date, last activity, pending join codes, update/remove controls, Leave, and the activity list.

**Checkpoint**: Principal changes, assistant departure, account lifecycle termination, and 90-day activity review are implemented with current-state revocation.

---

## Phase 7: User Story 4 - Receive and act on chat notifications (Priority: P2)

**Goal**: An assistant can configure per-principal webhook and digest preferences, receive selected booking events, and authorize sign-in-free confirmation actions.

**Independent Test**: Configure provider and event preferences, generate each selected booking event, verify allowlisted payload and links, send a sample and inspect its bounded response, exercise one-use Accept/Decline links, and run a digest at 07:00 in the assistant's timezone.

### Implementation for User Story 4

- [X] T037 [P] [US4] Implement preference reads and updates in `packages/features/assistant-access/services/AssistantNotificationPreferenceService.ts`; scope writes to the assistant's active delegation, validate supported provider and URL, encrypt the URL at rest, and never return URL or ciphertext according to `data-model.md` fields `AssistantNotificationPreference.delegationId`, `AssistantNotificationPreference.provider`, `AssistantNotificationPreference.webhookUrlCiphertext`, `AssistantNotificationPreference.chatEnabled`, `AssistantNotificationPreference.dailyDigestEnabled`, `AssistantNotificationPreference.notifyNewRequests`, `AssistantNotificationPreference.notifyCancellations`, and `AssistantNotificationPreference.notifyReschedules`.
- [X] T038 [US4] Implement outbound Discord and generic JSON notification formatting and delivery in `packages/features/assistant-access/services/AssistantNotificationService.ts`, using an explicit payload allowlist, principal-local times, notification-marked answers only, and validated redirect hops, with bounded timeout and response size.
- [X] T039 [US4] Implement synthetic sample notification delivery and bounded, redacted response results in `packages/features/assistant-access/services/AssistantSampleNotificationService.ts` without changing booking state.
- [X] T040 [P] [US4] Implement high-entropy action capability creation and atomic one-time consumption in `packages/features/assistant-access/services/AssistantActionTokenService.ts`; bind each token to a delegation, booking, action, seven-day expiry, and current eligibility using `data-model.md` fields `AssistantActionToken.tokenHash`, `AssistantActionToken.delegationId`, `AssistantActionToken.bookingUid`, `AssistantActionToken.action`, `AssistantActionToken.expiresAt`, and `AssistantActionToken.consumedAt`.
- [X] T041 [US4] Add the sign-in-free action confirmation GET page and POST handler in `apps/web/app/api/assistant-access/actions/[token]/route.ts` and `apps/web/app/(use-page-wrapper)/assistant-access/actions/[token]/page.tsx`; GET must be side-effect free and POST must revalidate and atomically consume the bound action token.
- [X] T042 [US4] Add notification preference, sample-send, and action-token Zod schemas and authenticated tRPC handlers in `packages/trpc/server/routers/viewer/assistantAccess/notifications.schema.ts` and `packages/trpc/server/routers/viewer/assistantAccess/notifications.handler.ts`.
- [X] T043 [US4] Mount preference and sample notification procedures in `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`.
- [X] T044 [US4] Publish selected booking events to the existing tasker path and add delivery and assistant-local 07:00 digest tasks in `packages/features/assistant-access/tasker/AssistantNotificationTaskService.ts` and `packages/features/assistant-access/tasker/AssistantDigestTaskService.ts`; use the assistant's current timezone (`data-model.md`: `User.timeZone`), re-read current preferences and delegation state at execution, and make delivery idempotent.
- [X] T045 [US4] Connect booking created, canceled, and rescheduled events to Assistant Access notification task production in the existing booking event flow under `packages/features/bookings/lib/`.
- [X] T046 [US4] Add per-principal provider, webhook, chat, digest, and event preference controls plus sample-send result UI in `apps/web/modules/assistant-access/AssistantNotificationSettings.tsx` and the Settings → Assistants route.

**Checkpoint**: Chat and digest delivery honor current preferences and delegation state, and sign-in-free actions are scoped, confirmed, and single-use.

---

## Phase 8: User Story 6 - Check a principal's schedule while planning (Priority: P2)

**Goal**: An assistant can inspect a principal's weekly busy intervals while personal calendar details remain private.

**Independent Test**: Open the Calendar tab for an active principal with busy and free time; verify the existing availability troubleshooter week view shows busy intervals and neither the response nor UI exposes event titles, descriptions, metadata, or attendee details.

### Implementation for User Story 6

- [X] T047 [P] [US6] Implement principal availability authorization and a busy-interval-only response projection in `packages/features/assistant-access/services/AssistantAvailabilityService.ts`, requiring Bookings & availability or Full calendar management access and returning only interval start/end values.
- [X] T048 [US6] Define availability range input/output schemas and authenticated handler in `packages/trpc/server/routers/viewer/assistantAccess/availability.schema.ts` and `packages/trpc/server/routers/viewer/assistantAccess/availability.handler.ts`.
- [X] T049 [US6] Mount the principal availability procedure in `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`.
- [X] T050 [P] [US6] Add the principal-specific Calendar tab route and reuse the availability troubleshooter week-view components in `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/[principalId]/calendar/page.tsx` and `apps/web/modules/assistant-access/AssistantPrincipalCalendar.tsx`.

**Checkpoint**: Assistants can inspect availability without any personal event fields crossing the service response boundary.

---

## Phase 9: User Story 7 - Enable and limit Assistant Access for an instance (Priority: P2)

**Goal**: An instance administrator can enable Assistant Access and control maximum grantable level and assistants per principal.

**Independent Test**: As an administrator, verify the feature starts disabled, enable it, adjust both limits, and verify users can create delegations within but not above those limits; verify defaults are Full calendar management and 10 assistants.

### Implementation for User Story 7

- [X] T051 [P] [US7] Implement singleton instance setting reads and updates in `packages/features/assistant-access/services/AssistantAccessSettingsService.ts`, applying disabled, Full calendar management, and 10-assistant defaults when no row exists and enforcing positive bounded assistant limits according to `data-model.md` fields `AssistantAccessSettings.id`, `AssistantAccessSettings.enabled`, `AssistantAccessSettings.maximumAccessLevel`, and `AssistantAccessSettings.maximumAssistantsPerPrincipal`.
- [X] T052 [US7] Add administrator-only settings Zod schemas and handlers in `packages/trpc/server/routers/viewer/admin/assistantAccess/assistantAccess.schema.ts` and `packages/trpc/server/routers/viewer/admin/assistantAccess/assistantAccess.handler.ts`.
- [X] T053 [US7] Mount administrator get/update procedures in `packages/trpc/server/routers/viewer/admin/assistantAccess/_router.tsx` and expose them through `packages/trpc/server/routers/viewer/admin/_router.tsx`.
- [X] T054 [P] [US7] Build the admin settings page in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` for enablement, maximum access level, and maximum assistants per principal.
- [X] T055 [US7] Gate Assistant Access navigation and user workflow entry points on the current instance `enabled` setting in `apps/web/modules/shell/navigation/Navigation.tsx`, `apps/web/modules/shell/SideBar.tsx`, and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx`.

**Checkpoint**: Instance-level rollout and limits are administrator-controlled and enforced by server services.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared UI copy and validate the implementation against the design artifacts.

- [X] T056 [P] Add English translations for Assistant Access navigation, forms, validation, empty states, booking actions, notification controls, admin limits, and privacy messaging in `packages/i18n/locales/en/common.json`.
- [X] T057 Review Assistant Access Prisma reads and API outputs across `packages/features/assistant-access/` and `packages/trpc/server/routers/viewer/assistantAccess/` for explicit `select` projections and exclusion of credential keys, token digests, join-code hashes, webhook ciphertext, private calendar details, and fields outside the contracts.
- [X] T058 Reconcile the completed user workflows with `specs/001-assistant-access/quickstart.md` and update implementation paths or behavior where needed; keep validation execution to the separate verification workflow.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 may proceed in parallel with schema work. T002 must precede T003's dependent schema additions only insofar as they share the schema file; apply T002 and T003 together before creating the migration in T004.
- **Foundational (Phase 2)**: Depends on the package and schema foundation; T005 and T007 can proceed in parallel, then T006 uses the capability policy and persisted models. This phase blocks all stories.
- **User Stories (Phase 3+)**: Depend on Phase 2. Stories are ordered by the priorities in `spec.md`; within a story, complete services before their handlers and UI integration.
- **Polish (Phase 10)**: Depends on all selected stories. T056 depends on final UI copy; T057 and T058 depend on implemented contracts and routes.

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational. Its independent verification requires the instance setting to be enabled; use the administrator workflow when US7 is complete or an enabled settings record in a controlled development fixture.
- **User Story 2 (P1)**: Can start after Foundational and can be verified with active delegation and booking fixtures; uses invitation-created delegations in the integrated journey.
- **User Story 3 (P1)**: Can start after Foundational. Depends on the shared authorization policy and reuses US2 booking attribution for booking actions.
- **User Story 5 (P1)**: Can start after Foundational. Its revocation behavior is enforced by the shared policy and affects US2/US3/US4 on each subsequent request or delivery.
- **User Story 4 (P2)**: Can start after Foundational. Uses active delegations from US1 and the lifecycle revocation behavior from US5 in the integrated journey.
- **User Story 6 (P2)**: Can start after Foundational. Uses the access-level policy from US3 and the principal calendar experience established by US2.
- **User Story 7 (P2)**: Can start after Foundational. It supplies the normal UI path to enable the feature and configure limits; other stories can be implemented and independently verified with controlled settings fixtures before it is complete.

### Within Each User Story

- Implement shared service behavior before its tRPC handlers; mount procedures before wiring client pages.
- Keep booking mutations in existing booking handlers and validate current delegation state on every operation.
- Keep notification production separate from booking state changes and recheck delegation/preferences at task execution.
- Tests are not listed as implementation tasks because the specification does not explicitly request a test-first workflow; the independent criteria above define the story completion checks.

### Parallel Opportunities

- T001 can run in parallel with T002/T003 because it creates separate package files.
- T005 and T007 can run in parallel after the package scaffold; T006 follows T005 and the schema migration.
- After Foundational, US1, US2, US4, US5, US6, and US7 have separable first-pass service/UI work, subject to the explicit cross-story integrations above. US3's booking attribution integration follows the shared booking action work in US2.
- Within US4, preference storage and action-token services touch distinct service files and can proceed independently after the models exist; delivery tasks depend on both.

### Parallel Examples by User Story

```text
User Story 1 - after T008 and T009 establish the service contract:
Task: T010 - Define invitation Zod schemas in packages/trpc/server/routers/viewer/assistantAccess/invitations.schema.ts
Task: T013 - Build the invitation landing page in apps/web/app/(use-page-wrapper)/assistant-invites/[token]/page.tsx

User Story 2 - after T016 and T017 establish inbox and action behavior:
Task: T019 - Define inbox and booking action schemas in packages/trpc/server/routers/viewer/assistantAccess/inbox.schema.ts
Task: T023 - Build booking rows and controls in apps/web/modules/assistant-access/AssistantInboxBookingRow.tsx

User Story 3 - after T024 establishes acting-as context semantics:
Task: T027 - Build account switching and banner UI in apps/web/modules/assistant-access/AssistantAccessSwitcher.tsx and apps/web/modules/assistant-access/ActingAsBanner.tsx
Task: T028 - Gate existing pages and procedures in the listed page and router files

User Story 4 - after the shared models are available:
Task: T037 - Implement preferences in packages/features/assistant-access/services/AssistantNotificationPreferenceService.ts
Task: T040 - Implement action capabilities in packages/features/assistant-access/services/AssistantActionTokenService.ts

User Story 5 - after T018 supplies booking audit context:
Task: T032 - Implement principal settings reads in packages/features/assistant-access/services/AssistantPrincipalSettingsService.ts
Task: T033 - Implement activity reads in packages/features/assistant-access/services/AssistantActivityService.ts

User Story 6 - from the documented availability contract:
Task: T047 - Implement busy-interval authorization and projection in packages/features/assistant-access/services/AssistantAvailabilityService.ts
Task: T050 - Build the calendar tab using the existing troubleshooter view in apps/web/modules/assistant-access/AssistantPrincipalCalendar.tsx

User Story 7 - from the documented instance settings contract:
Task: T051 - Implement settings defaults and limits in packages/features/assistant-access/services/AssistantAccessSettingsService.ts
Task: T054 - Build the administrator settings page in apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational authorization and token primitives.
3. Complete Phase 3: invitation creation, delivery, acceptance by link/code, and principal controls.
4. Verify the US1 independent test with Assistant Access enabled and a controlled principal/assistant pair.

### Incremental Delivery

1. Deliver US1 to establish secure delegation onboarding.
2. Add US2 for multi-principal booking work and then US3 for existing screens under acting-as policy.
3. Add US5 lifecycle control and activity review so access can be changed or ended promptly.
4. Add US4 notifications and US6 availability view as separate P2 increments.
5. Add US7 admin controls for the supported instance rollout path; user-facing workflows remain server-gated until enabled.

### Parallel Team Strategy

1. Complete Setup and Foundational phases first.
2. Assign independent story service/UI work to separate contributors, keeping the dependencies above explicit.
3. Integrate shared router mounting, booking attribution, and translations after the contributing story work is ready.

---

## Notes

- Every task uses the required checkbox and sequential task ID format; story tasks carry their `[US#]` label and parallelizable tasks carry `[P]`.
- Tasks cite canonical constrained data-model fields in the implementing task descriptions; constraint prose is not duplicated from `data-model.md`.
- Tasks omit test-writing work because no test-first request appears in the feature specification.
- Run schema generation, focused checks, and the quickstart during the separate implementation/verification workflow.
