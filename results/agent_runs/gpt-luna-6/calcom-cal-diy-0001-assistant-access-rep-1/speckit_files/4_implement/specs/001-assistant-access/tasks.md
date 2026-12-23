---

description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request TDD or test tasks. Each story below has independent acceptance criteria; the design's [quickstart.md](quickstart.md) lists validation scenarios for implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch different files and have no incomplete-task dependency
- **[Story]**: User story served by the task
- Every task description names the implementation file or directory

## Path Conventions

- Feature services and persistence: `packages/features/assistant-access/`
- Prisma schema and migration: `packages/prisma/`
- Authenticated API: `packages/trpc/server/routers/viewer/assistantAccess/`
- Web pages and components: `apps/web/`
- English UI translations: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature module structure described by the implementation plan.

- [X] T001 Create repositories, services, notifications, and shared library directories for the feature in `packages/features/assistant-access/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the common instance policy and delegation authorization boundary required by all user stories.

- [X] T002 Add `AssistantAccessSettings` and access-level enums to `packages/prisma/schema.prisma` and create `packages/prisma/migrations/<timestamp>_assistant_access_settings/migration.sql`; define fields per [data-model.md](data-model.md): `AssistantAccessSettings.id`, `AssistantAccessSettings.enabled`, `AssistantAccessSettings.maximumAccessLevel`, `AssistantAccessSettings.maximumAssistantsPerPrincipal`, `AssistantAccessSettings.updatedAt`, and `AssistantAccessSettings.updatedByUserId`
- [X] T003 [P] Implement instance policy repository using explicit Prisma `select` projections in `packages/features/assistant-access/repositories/AssistantAccessSettingsRepository.ts`
- [X] T004 Implement shared access-level and feature-enabled policy helpers in `packages/features/assistant-access/lib/permissions.ts`
- [X] T005 [P] Add Zod schemas and shared access-level types for Assistant Access inputs in `packages/features/assistant-access/lib/schemas.ts`

**Checkpoint**: Instance policy can be read safely and server-side feature and access checks have a shared domain boundary.

---

## Phase 3: User Story 1 - Invite and onboard an assistant (Priority: P1) 🎯 MVP

**Goal**: Let a principal invite an assistant by email or code, and let the signed-in Cal.diy account accept while retaining its own identity.

**Independent Test**: Create a pending invite under the configured capacity; verify it has a link and six-digit code; accept using both link and code, including with an account email different from the invitation email; verify expired, cancelled, resent, reused, duplicate, and over-capacity invites are rejected.

### Implementation for User Story 1

- [X] T006 [US1] Add `AssistantInvitation` and `AssistantDelegation` models, enums, indexes, and relations in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_assistant_access_delegations/migration.sql`; define fields per [data-model.md](data-model.md): `AssistantInvitation.id`, `AssistantInvitation.principalUserId`, `AssistantInvitation.invitedEmailNormalized`, `AssistantInvitation.accessLevel`, `AssistantInvitation.label`, `AssistantInvitation.linkTokenHash`, `AssistantInvitation.encryptedLinkToken`, `AssistantInvitation.joinCodeHash`, `AssistantInvitation.encryptedJoinCode`, `AssistantInvitation.status`, `AssistantInvitation.expiresAt`, `AssistantInvitation.acceptedByUserId`, `AssistantInvitation.acceptedAt`, `AssistantInvitation.delegationId`, `AssistantInvitation.createdAt`, `AssistantInvitation.updatedAt`, `AssistantDelegation.id`, `AssistantDelegation.principalUserId`, `AssistantDelegation.assistantUserId`, `AssistantDelegation.invitationId`, `AssistantDelegation.accessLevel`, `AssistantDelegation.label`, `AssistantDelegation.status`, `AssistantDelegation.startedAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.endedByUserId`, and `AssistantDelegation.updatedAt`
- [X] T007 [P] [US1] Implement invitation and delegation persistence operations with explicit Prisma `select` projections in `packages/features/assistant-access/repositories/AssistantInvitationRepository.ts` and `packages/features/assistant-access/repositories/AssistantDelegationRepository.ts`
- [X] T008 [US1] Implement token and code generation, hashing, encrypted recoverable secrets, rotation, expiration, rate limiting, and transactional capacity/duplicate checks in `packages/features/assistant-access/services/AssistantInvitationService.ts`
- [X] T009 [US1] Implement atomic invitation acceptance that attaches the signed-in user regardless of email match, creates one active delegation, and rechecks current feature policy in `packages/features/assistant-access/services/AssistantAcceptanceService.ts`
- [X] T010 [US1] Send invite and accepted-invitation email notices through existing email facilities in `packages/features/assistant-access/services/AssistantInvitationEmailService.ts`
- [X] T011 [P] [US1] Add authenticated invite, list-for-principal, list-for-assistant, resend, cancel, and accept procedures with Zod inputs in `packages/trpc/server/routers/viewer/assistantAccess/invitations.ts`
- [X] T012 [US1] Register the Assistant Access invitation procedures in `packages/trpc/server/routers/viewer/assistantAccess/index.ts` and `packages/trpc/server/routers/viewer/_router.tsx`
- [X] T013 [P] [US1] Implement principal invitation management and assistant link/code acceptance screens in `apps/web/modules/assistant-access/components/InvitationManager.tsx` and `apps/web/modules/assistant-access/components/AcceptInvitation.tsx`
- [X] T014 [US1] Add the principal Settings → Assistants invitation page and signed-in acceptance route in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx` and `apps/web/app/(use-page-wrapper)/assistant-access/accept/page.tsx`; enforce route access in each `page.tsx`
- [X] T015 [P] [US1] Add invitation, acceptance, pending, expiry, and error UI strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: A principal can issue and manage a pending invitation; an assistant can accept it once by link or code and see the active delegation.

---

## Phase 4: User Story 2 - Manage bookings for several principals from one inbox (Priority: P1)

**Goal**: Give assistants one paginated, filterable inbox for all delegated principals, with allowed booking actions and free/busy schedule context.

**Independent Test**: Seed active delegations to two principals and bookings in requested, upcoming, and cancelled states; confirm principal labels, default action-needed results, principal/status/date filters, permitted actions, assistant attribution in history and attendee communications, and privacy-safe schedule output.

### Implementation for User Story 2

- [X] T016 [US2] Extend booking audit context parsing and validation with assistant, principal, and delegation identifiers in `packages/features/booking-audit/lib/dto/types.ts`
- [X] T017 [US2] Persist assistant as the audit actor and attach principal/delegation context when existing booking services execute delegated actions in `packages/features/booking-audit/lib/service/BookingAuditService.ts` and `packages/features/bookings/services/BookingDetailsService.ts`
- [X] T018 [P] [US2] Implement paginated inbox queries with principal, status, and date filters and explicit booking projections in `packages/features/assistant-access/services/AssistantInboxService.ts`
- [X] T019 [US2] Implement the delegated booking-action dispatcher for confirm, decline with reason, reschedule, request reschedule, cancel, add guests, change location, and no-show; re-read delegation and policy before invoking existing booking services in `packages/features/assistant-access/services/AssistantBookingActionService.ts`
- [X] T020 [P] [US2] Implement principal week schedule and free/busy query that omits private event titles, descriptions, and attendees in `packages/features/assistant-access/services/AssistantAvailabilityService.ts`
- [X] T021 [P] [US2] Add authenticated inbox, booking-action, and principal-availability procedures with bounded pagination and server-side authorization in `packages/trpc/server/routers/viewer/assistantAccess/inbox.ts`
- [X] T022 [US2] Render the Assistant Inbox with principal-identifying rows and per-row permitted actions in `apps/web/modules/assistant-access/components/AssistantInbox.tsx`
- [X] T023 [US2] Add principal, status, and date-range filters plus action-needed defaults to `apps/web/modules/assistant-access/components/AssistantInboxFilters.tsx`
- [X] T024 [US2] Add assistant attribution and principal context to booking history and attendee booking communications in `apps/web/modules/booking-audit/components/BookingHistory.tsx` and `packages/features/bookings/lib/BookingEmailSmsHandler.ts`
- [X] T025 [US2] Add the Assistant Inbox route and principal Calendar tab route, checking active delegation in each route's `page.tsx`, under `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/` and `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-calendar/[principalId]/`
- [X] T026 [P] [US2] Add inbox, booking action, filter, schedule, and attribution UI strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: An assistant can process bookings for multiple principals from one inbox while all actions are re-authorized and attributed.

---

## Phase 5: User Story 3 - Act as a principal within the granted access level (Priority: P1)

**Goal**: Let assistants switch into a principal workspace and use only the pages and operations granted by that delegation.

**Independent Test**: For each access level, switch into a principal workspace; verify the banner and account switcher, allowed pages and mutations, denied direct routes (including Settings → Assistants), immediate permission changes, and switch back to the assistant account.

### Implementation for User Story 3

- [X] T027 [US3] Resolve the acting principal and current delegation from the request context without changing the assistant identity or using admin impersonation semantics in `packages/features/assistant-access/services/ActingAsContextService.ts`
- [X] T028 [US3] Implement server-side page and mutation permission mapping for bookings, availability, event types, and conflict-calendar settings in `packages/features/assistant-access/lib/actingAsPermissions.ts`
- [X] T029 [US3] Add acting-as principal selection, return-to-self switching, and visible principal/access-level banner in `apps/web/modules/assistant-access/components/ActingAsSwitcher.tsx` and `apps/web/modules/assistant-access/components/ActingAsBanner.tsx`
- [X] T030 [US3] Add the protected principal workspace entry route and verify active delegation/access on every page request in `apps/web/app/(use-page-wrapper)/(main-nav)/act-as/[principalId]/page.tsx`
- [X] T031 [US3] Apply access checks and redirect restricted direct page requests to principal Bookings → Upcoming, including Settings → Assistants, in the relevant acting-as `page.tsx` routes under `apps/web/app/(use-page-wrapper)/(main-nav)/act-as/[principalId]/`
- [X] T032 [US3] Filter principal workspace navigation and page actions by current access level in `apps/web/modules/assistant-access/components/ActingAsNavigation.tsx`
- [X] T033 [P] [US3] Add acting-as banner, switching, access-level, and restricted-page strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Each delegation grants only its specified principal workspace capabilities and can be revoked or changed while the assistant is signed in.

---

## Phase 6: User Story 4 - Receive booking notifications in a chat channel (Priority: P2)

**Goal**: Let assistants configure per-principal chat and digest preferences, receive subscribed booking notifications, use safe one-time chat actions, and inspect sample-send results.

**Independent Test**: Configure each supported destination and event subscription; send a sample and inspect bounded status/body output; trigger request, cancellation, and reschedule events; verify only subscribed notifications and approved answers are delivered, action links are single-use, self-hosted redirect behavior is bounded, and digest sends once at 07:00 assistant-local time.

### Implementation for User Story 4

- [X] T034 [US4] Add `AssistantNotificationPreferences` and `AssistantChatActionToken` models, enums, indexes, and relations in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_assistant_access_notifications/migration.sql`; define fields per [data-model.md](data-model.md): `AssistantNotificationPreferences.id`, `AssistantNotificationPreferences.delegationId`, `AssistantNotificationPreferences.chatProvider`, `AssistantNotificationPreferences.encryptedDestination`, `AssistantNotificationPreferences.dailyDigestEnabled`, `AssistantNotificationPreferences.notifyNewRequests`, `AssistantNotificationPreferences.notifyCancellations`, `AssistantNotificationPreferences.notifyReschedules`, `AssistantNotificationPreferences.updatedAt`, `AssistantChatActionToken.id`, `AssistantChatActionToken.tokenHash`, `AssistantChatActionToken.bookingUid`, `AssistantChatActionToken.delegationId`, `AssistantChatActionToken.action`, `AssistantChatActionToken.expiresAt`, `AssistantChatActionToken.usedAt`, and `AssistantChatActionToken.createdAt`
- [X] T035 [P] [US4] Implement per-delegation preference persistence with secret destination redaction in `packages/features/assistant-access/repositories/AssistantNotificationPreferencesRepository.ts`
- [X] T036 [US4] Implement chat provider adapters for Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, and generic JSON destinations in `packages/features/assistant-access/notifications/providers/`
- [X] T037 [US4] Implement outbound HTTP delivery with DNS and redirect-hop validation, cloud metadata blocking, bounded redirects/timeouts/body sizes, and redacted logs in `packages/features/assistant-access/notifications/safeChatFetch.ts`
- [X] T038 [US4] Build booking notification payloads with principal/time-zone context, policy-approved attendee data and answers, one-use confirmation links, and existing reschedule/cancellation links in `packages/features/assistant-access/notifications/AssistantBookingNotificationService.ts`
- [X] T039 [US4] Queue subscribed booking chat notifications and re-check active delegation and preferences at delivery time using `packages/features/assistant-access/notifications/AssistantBookingNotificationTask.ts` and `packages/features/bookings/lib/tasker/`
- [X] T040 [US4] Implement scoped, expiring, single-use chat action token issue and atomic redemption through existing booking confirmation/decline services in `packages/features/assistant-access/notifications/AssistantChatActionService.ts`
- [X] T041 [US4] Add non-mutating chat-action GET confirmation and explicit action POST routes in `apps/web/app/api/assistant-access/chat-action/route.ts` and `apps/web/app/api/assistant-access/chat-action/confirm/route.ts`
- [X] T042 [US4] Implement assistant-local 07:00 digest selection, idempotency by assistant/local date, and active-subscription rechecks in `packages/features/assistant-access/notifications/AssistantDigestService.ts` and `apps/web/app/api/cron/assistant-access-digest/route.ts`
- [X] T043 [US4] Add authenticated preference read/update and sample-notification procedures in `packages/trpc/server/routers/viewer/assistantAccess/notifications.ts`
- [X] T044 [P] [US4] Implement per-principal chat destination, digest, event subscription, and sample-send controls in `apps/web/modules/assistant-access/components/AssistantNotificationPreferences.tsx`
- [X] T045 [US4] Add chat preferences and notification settings route with active-delegation authorization in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/notifications/page.tsx`
- [X] T046 [P] [US4] Add provider setup, subscription, delivery result, and digest UI strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Subscribed notifications and digests reach the assistant's configured destinations without bypassing booking permissions or leaking private data.

---

## Phase 7: User Story 5 - Review, change, and end delegations (Priority: P2)

**Goal**: Let principals review and change active delegations, inspect the preceding 90 days of assistant activity, and let either party end a delegation.

**Independent Test**: Change an assistant's access level and label and verify the next request uses them; remove the assistant and verify immediate inbox/acting-as denial and suppressed future notifications; separately leave as assistant; verify account lock/deletion ends affected relationships and the principal activity view shows attributed actions from the last 90 days.

### Implementation for User Story 5

- [X] T047 [US5] Implement transactional delegation update, principal removal, assistant leave, account lock/deletion cleanup, and immediate access invalidation in `packages/features/assistant-access/services/AssistantDelegationLifecycleService.ts`
- [X] T048 [US5] Send assistant removal and assistant-leave principal notices through existing email facilities in `packages/features/assistant-access/services/AssistantDelegationEmailService.ts`
- [X] T049 [US5] Implement principal-scoped, paginated assistant activity queries limited to the preceding 90 days in `packages/features/assistant-access/services/AssistantActivityService.ts`
- [X] T050 [US5] Add authenticated delegation update, remove, leave, and activity procedures in `packages/trpc/server/routers/viewer/assistantAccess/delegations.ts`
- [X] T051 [US5] Extend Settings → Assistants to display pending status/codes, active assistant level/label/start date/last activity, and access-level/label controls in `apps/web/modules/assistant-access/components/AssistantManagement.tsx`
- [X] T052 [US5] Add assistant leave controls and principal 90-day activity view in `apps/web/modules/assistant-access/components/AssistantActivity.tsx` and `apps/web/modules/assistant-access/components/LeaveDelegation.tsx`
- [X] T053 [US5] Update the Settings → Assistants route to load principal and assistant views with their own server-side ownership checks in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx`
- [X] T054 [US5] Connect delegation termination to invalidate outstanding chat action tokens and make stored preferences non-deliverable in `packages/features/assistant-access/services/AssistantDelegationLifecycleService.ts`
- [X] T055 [P] [US5] Add delegation management, activity attribution, removal, and leave strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Principal and assistant lifecycle actions immediately change authorization, audit visibility, and future notification eligibility.

---

## Phase 8: User Story 6 - Control Assistant Access for the instance (Priority: P3)

**Goal**: Let an instance administrator enable or disable Assistant Access and set the maximum grantable access level and assistants per principal.

**Independent Test**: As an instance administrator, change feature enablement and both limits; verify invite/accept/inbox/acting-as routes reject use while disabled, and invitations or access changes respect the current level and active-plus-pending cap when enabled.

### Implementation for User Story 6

- [X] T056 [US6] Implement administrator-authorized settings read/update procedures with positive-integer cap validation and updated-by attribution in `packages/trpc/server/routers/viewer/admin/assistantAccess.ts`
- [X] T057 [US6] Add the admin Assistant Access settings form for feature enablement, maximum access level, and assistant cap in `apps/web/modules/assistant-access/components/AdminAssistantAccessSettings.tsx`
- [X] T058 [US6] Add the admin Assistant Access settings page and authorize it in its `page.tsx` under `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/`
- [X] T059 [P] [US6] Add administrator settings, disabled-state, and limit validation strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Instance policy is administrator-controlled and enforced by all feature entry points and mutations.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared safeguards and usability details across the implemented stories.

- [X] T060 Review Assistant Access Prisma reads and use narrow explicit `select` projections for every response and internal query in `packages/features/assistant-access/`
- [X] T061 Verify all Assistant Access page authorization is in the corresponding `page.tsx` files and all mutations re-check current policy/delegation in `apps/web/app/(use-page-wrapper)/` and `packages/trpc/server/routers/viewer/assistantAccess/`
- [X] T062 [P] Ensure invitation, chat action, and destination secrets are excluded from logs, analytics, and API responses in `packages/features/assistant-access/`
- [X] T063 Review translation coverage for all Assistant Access UI strings in `packages/i18n/locales/en/common.json`
- [X] T064 Reconcile the implemented user journeys against the manual acceptance scenarios in `specs/001-assistant-access/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on setup; provides shared policy and authorization used by all stories.
- **User Stories (Phases 3–8)**: Depend on the foundational phase. The database and shared API surfaces are delivered in the earliest story that needs each model.
- **Polish (Phase 9)**: Depends on the desired user stories being implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. Provides invitations and active delegations used by the other story acceptance scenarios.
- **User Story 2 (P1)**: Starts after Phase 2; can use seeded active delegations. Booking audit integration is required for complete attribution.
- **User Story 3 (P1)**: Starts after Phase 2; can use seeded active delegations. Uses the shared permission model and existing booking/availability pages.
- **User Story 4 (P2)**: Starts after Phase 2 and requires an active delegation; use US1's acceptance flow for end-to-end onboarding. Each queued delivery re-checks delegation state and preferences when executed.
- **User Story 5 (P2)**: Starts after Phase 2 and requires delegation data; it extends US1's settings surface and relies on US2 audit attribution for complete activity history.
- **User Story 6 (P3)**: Starts after Phase 2. Its policy repository is foundational; this story adds the administrator interface and settings mutation API.

### Within Each User Story

- Persist the story's data model before services use it.
- Implement service authorization before exposing router or page behavior.
- Keep UI work independent by assigning separate component, route, and translation files where possible.
- Use the current policy and delegation state at the time of each mutation or queued delivery.

### Parallel Opportunities

- After Phase 2, US1 invitation persistence/email, router schemas, and UI components can proceed in parallel when working in separate files.
- In US2, inbox query, availability query, booking audit integration, and UI components have separate files and can proceed in parallel once the shared delegation model exists.
- In US3, acting-as context and permission mapping can be implemented in parallel; banner and navigation components can follow their interfaces.
- In US4, provider adapters, safe fetch, preference UI, and digest logic are separate workstreams after the notification schema exists.
- In US5, lifecycle service, activity query, email notices, and UI components use separate files; activity attribution depends on US2 audit context.
- In US6, administrator settings UI and translation work can proceed in parallel with the router after the policy model is available.

## Parallel Example: User Story 1

```text
Task: T007 Implement invitation and delegation persistence repositories
Task: T010 Implement invitation email delivery
Task: T013 Implement invitation manager and acceptance components
Task: T015 Add invitation and acceptance translations
```

## Parallel Example: User Story 2

```text
Task: T018 Implement paginated inbox query
Task: T020 Implement privacy-safe principal availability query
Task: T022 Implement Assistant Inbox component
Task: T026 Add inbox and schedule translations
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, including invitation persistence, policy checks, acceptance, email, and UI.
3. Validate invite by link and code, email-mismatch acceptance, expiry, cancellation, resend rotation, duplicate prevention, and capacity limits.
4. Deliver US1 as the first usable increment; follow with the P1 inbox and acting-as stories.

### Incremental Delivery

1. Complete setup and foundation, then deliver US1 onboarding.
2. Deliver US2 inbox and US3 acting-as access as independent P1 increments against active delegations.
3. Deliver US4 chat and digest notifications, then US5 delegation management and activity review.
4. Deliver US6 administrator controls and complete cross-cutting review.

## Notes

- Task IDs are sequential in execution order; story tasks carry their required `[US#]` label.
- `[P]` marks tasks with separate file ownership and no dependency on incomplete work.
- Tests are omitted as implementation tasks because they were not explicitly requested by the specification; independent test criteria remain defined for every story.
- Data model field references in the schema tasks point to canonical rules in `data-model.md`.
