---
description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request TDD or test authoring. Each story below includes an independent validation criterion.

**Organization**: Tasks are grouped by user story to enable incremental implementation and independent validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits different files and has no incomplete-task dependency
- **[Story]**: User story label from spec.md
- Every implementation task names its target file path

## Path Conventions

Repository paths are relative to the monorepo root. The Prisma migration directory uses the repository's generated timestamp prefix.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The repository, Yarn/Turbo tooling, and application structure already exist. Feature-specific source structure is introduced with the foundational implementation tasks, so no standalone setup task is needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist feature state, provide administrator configuration, and centralize fresh grant and feature-enable checks before story work begins.

- [X] T001 Add Assistant Access enums, relations, uniqueness constraints, and lookup indexes in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_assistant_access/migration.sql`; follow the canonical field definitions in `specs/001-assistant-access/data-model.md` for `AssistantAccessSettings.id`, `AssistantAccessSettings.enabled`, `AssistantAccessSettings.maxAccessLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.updatedAt`, `AssistantAccessSettings.updatedByUserId`, `AssistantDelegation.id`, `AssistantDelegation.principalUserId`, `AssistantDelegation.assistantUserId`, `AssistantDelegation.invitedEmail`, `AssistantDelegation.status`, `AssistantDelegation.accessLevel`, `AssistantDelegation.label`, `AssistantDelegation.invitationTokenHash`, `AssistantDelegation.joinCodeHash`, `AssistantDelegation.joinCodeEncrypted`, `AssistantDelegation.expiresAt`, `AssistantDelegation.createdAt`, `AssistantDelegation.acceptedAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.endedByUserId`, `AssistantNotificationPreference.delegationId`, `AssistantNotificationPreference.channel`, `AssistantNotificationPreference.destinationEncrypted`, `AssistantNotificationPreference.notifyRequests`, `AssistantNotificationPreference.notifyCancellations`, `AssistantNotificationPreference.notifyReschedules`, `AssistantNotificationPreference.dailyDigestEnabled`, `AssistantNotificationPreference.createdAt`, `AssistantNotificationPreference.updatedAt`, `AssistantDigestDelivery.id`, `AssistantDigestDelivery.delegationId`, `AssistantDigestDelivery.localDeliveryDate`, `AssistantDigestDelivery.scheduledFor`, `AssistantDigestDelivery.status`, `AssistantDigestDelivery.attemptedAt`, `AssistantDigestDelivery.sentAt`, and `AssistantDigestDelivery.failureCode`
- [X] T002 Implement singleton settings persistence, disabled-by-default behavior, and admin-only get/update procedures in `packages/features/assistant-access/repositories/AssistantAccessSettingsRepository.ts`, `packages/features/assistant-access/services/AssistantAccessSettingsService.ts`, and `packages/trpc/server/routers/viewer/assistantAccess/settings.schema.ts`, `settings.handler.ts`, and `_router.tsx`
- [X] T003 Implement shared feature-enabled and fresh active-grant/access-level resolution in `packages/features/assistant-access/services/AssistantAccessAuthorizationService.ts` and central access-level/action policy mapping in `packages/features/assistant-access/lib/accessPolicy.ts`; use `select`-scoped Prisma reads and do not trust client-supplied principal identity as authorization

**Checkpoint**: Persistence, administrator-configurable limits, and reusable authorization checks are available to every story.

---

## Phase 3: User Story 1 - Invite and join an assistant (Priority: P1)

**Goal**: A principal creates a time-limited delegation invitation and a signed-in user accepts it by link or join code while retaining their own account.

**Independent Test**: With Assistant Access enabled, invite a second user, verify invitation email and six-digit code, accept by link and by code with an account email that differs from the invited address, and confirm expiry, cancellation, and resend invalidate old bearer values.

### Implementation for User Story 1

- [X] T004 [US1] Implement invitation lookup and state-transition persistence in `packages/features/assistant-access/repositories/AssistantDelegationRepository.ts`, including pending invitation queries, active-pair uniqueness handling, and indexed principal/assistant lookups
- [X] T005 [US1] Implement invitation token/code generation, verification hashes, encrypted displayable join code, 14-day expiry, resend rotation, cancel, and atomic acceptance with instance-limit revalidation in `packages/features/assistant-access/services/AssistantInvitationService.ts`
- [X] T006 [US1] Add invite, resend, cancel, accept-link, accept-code, and assistant-list tRPC procedures in `packages/trpc/server/routers/viewer/assistantAccess/delegations.schema.ts`, `delegations.handler.ts`, and `assistantAccess/_router.tsx`; require authentication for both acceptance procedures and return a generic unavailable result for invalid bearer values
- [X] T007 [P] [US1] Add invitation and acceptance-notice email templates in `packages/emails/templates/assistant-access-invitation-email.ts` and `packages/emails/templates/assistant-access-accepted-email.ts`, and connect them to `packages/features/assistant-access/services/AssistantInvitationService.ts`
- [X] T008 [P] [US1] Add the authenticated invitation-link landing/return flow and join-code acceptance page in `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-access/join/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-access/join/actions.ts`
- [X] T009 [US1] Add the principal invitation form and current join-code display to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx` and `apps/web/modules/assistant-access/AssistantInviteForm.tsx`

**Checkpoint**: A principal can create and manage pending invitations, and an authenticated assistant can join through either supported method.

---

## Phase 4: User Story 2 - Work from one assistant inbox (Priority: P1)

**Goal**: An assistant reviews bookings from all active principals in one filtered, paginated inbox and performs only actions permitted by each grant.

**Independent Test**: Give one assistant active grants to two principals at different levels and bookings in actionable, upcoming, and canceled states; verify default results, principal/status/date filters, pagination, allowed row actions, audit attribution, and immediate denial after revocation.

### Implementation for User Story 2

- [X] T010 [US2] Implement principal-scoped, paginated inbox aggregation and action availability in `packages/features/assistant-access/services/AssistantInboxService.ts`, using existing booking queries and the current grant/access policy for every principal
- [X] T011 [US2] Add inbox filter, date-range, pagination, and result schemas/handlers in `packages/trpc/server/routers/viewer/assistantAccess/inbox.schema.ts` and `inbox.handler.ts`
- [X] T012 [US2] Implement a shared delegated booking-action service and enforce fresh grant/action checks on confirm, decline, reschedule, request-reschedule, cancel, add-guest, location-change, and no-show mutation entry points in `packages/features/assistant-access/services/DelegatedBookingActionService.ts` and `packages/trpc/server/routers/viewer/bookings/`; pass authenticated assistant and represented principal context through `packages/features/booking-audit/lib/service/BookingAuditProducerService.interface.ts` and existing attendee communication paths
- [X] T013 [P] [US2] Build the Assistant Inbox route, principal/status/date filters, actionable/upcoming/canceled views, and pagination in `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` and `apps/web/modules/assistant-access/AssistantInbox.tsx`
- [X] T014 [US2] Render principal identity, row-specific permitted actions, and current-state action results in `apps/web/modules/assistant-access/AssistantInboxBookingRow.tsx`

**Checkpoint**: The assistant can work across principals from the inbox, with server-side authorization and dual-identity booking attribution.

---

## Phase 5: User Story 3 - Act as a principal within granted access (Priority: P1)

**Goal**: An assistant switches between their own account and actively assisted principals while the application enforces the grant level on navigation and requests.

**Independent Test**: For each access level, switch to a principal, verify the banner and permitted existing calendar pages/actions, directly open restricted pages and confirm redirect to Upcoming Bookings, then switch back; revoke a grant and confirm the delegated context stops working on the next request.

### Implementation for User Story 3

- [X] T015 [US3] Add delegated acting-as session context that preserves the authenticated assistant identity in `packages/types/next-auth.d.ts` and `packages/features/auth/lib/next-auth-options.ts`; resolve and revalidate the active grant in `packages/features/assistant-access/services/AssistantActingAsService.ts` on each protected request
- [X] T016 [US3] Add acting-as start, stop, and available-principals procedures in `packages/trpc/server/routers/viewer/assistantAccess/actingAs.schema.ts` and `actingAs.handler.ts`
- [X] T017 [US3] Apply central access-level checks to protected `page.tsx` routes for bookings, availability/schedules, event types, and connected-calendar settings, redirect restricted delegated requests to `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/upcoming/page.tsx`, and deny assistant-management routes while acting as a principal
- [X] T018 [P] [US3] Add the Act as selector, principal/access-level banner, and switch-back controls in `apps/web/modules/assistant-access/ActingAsSelector.tsx` and `apps/web/modules/assistant-access/ActingAsBanner.tsx`
- [X] T019 [US3] Connect the delegated selector and banner to the authenticated application navigation in `apps/web/app/(use-page-wrapper)/(main-nav)/layout.tsx`

**Checkpoint**: Delegated sessions remain distinguishable from support impersonation and honor current grant permissions on server requests and page loads.

---

## Phase 6: User Story 5 - Manage, review, and end delegations (Priority: P1)

**Goal**: Principals inspect and update pending/active delegations, review assistant activity, and revoke access; assistants can leave; account lock/deletion ends affected grants.

**Independent Test**: Change an active grant's level and label, confirm the new level is enforced and activity identifies both people, revoke it and confirm inbox/acting-as/actions/notifications stop and the assistant is emailed; separately verify assistant leave and account lock/deletion.

### Implementation for User Story 5

- [X] T020 [US5] Implement principal delegation listing, level/label updates, immediate revoke, assistant leave, and recent activity queries in `packages/features/assistant-access/services/AssistantDelegationManagementService.ts` and `packages/features/assistant-access/repositories/AssistantDelegationRepository.ts`
- [X] T021 [US5] Add principal-only list/update/revoke and assistant-only list/leave procedures in `packages/trpc/server/routers/viewer/assistantAccess/delegations.schema.ts` and `delegations.handler.ts`; invalidate delegated context and notification eligibility immediately after state changes
- [X] T022 [US5] End affected active or pending delegations when a user is locked or deleted in `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts`, `packages/trpc/server/routers/viewer/me/deleteMe.handler.ts`, and `packages/features/users/lib/deleteUser.ts`
- [X] T023 [P] [US5] Add assistant-removal email delivery and delegated actor/principal rendering in booking history in `packages/emails/templates/assistant-access-removed-email.ts` and `packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts`
- [X] T024 [US5] Complete Settings → Assistants listing for pending invitations, active assistants, access level, label, start date, recent activity, updates, revoke, and leave controls in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx` and `apps/web/modules/assistant-access/AssistantDelegationList.tsx`

**Checkpoint**: Principals and assistants can manage the full delegation lifecycle, with access changes taking effect immediately.

---

## Phase 7: User Story 4 - Receive booking notifications in a preferred channel (Priority: P2)

**Goal**: Assistants configure per-principal chat and digest preferences, receive privacy-filtered booking updates, and use safe one-click booking decisions.

**Independent Test**: Configure a supported destination and event preferences, send a sample, trigger each selected event, verify principal-local time and permitted booking answers, exercise an Accept/Decline link once and replay it, and verify a 07:00 assistant-local digest is idempotent and stops after revocation.

### Implementation for User Story 4

- [X] T025 [US4] Implement per-delegation notification preference persistence, destination encryption, and update/read services in `packages/features/assistant-access/repositories/AssistantNotificationPreferenceRepository.ts` and `packages/features/assistant-access/services/AssistantNotificationPreferenceService.ts`
- [X] T026 [US4] Implement Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, and generic JSON adapters with centralized deployment egress policy, bounded request size/timeouts, and redirect rejection in `packages/features/assistant-access/lib/notificationAdapters.ts` and `packages/features/assistant-access/services/AssistantNotificationDeliveryService.ts`
- [X] T027 [US4] Add preference update and sanitized sample-delivery procedures in `packages/trpc/server/routers/viewer/assistantAccess/notifications.schema.ts` and `notifications.handler.ts`; dispatch selected booking events through `packages/features/assistant-access/services/AssistantNotificationDeliveryService.ts` with principal identity, principal-local time, permitted notification answers, one-click actions, and booking-management links
- [X] T028 [US4] Implement assistant-local 07:00 digest summaries, unique per-local-date delivery records, bounded retries, and fresh feature/grant/preference checks in `packages/features/assistant-access/services/AssistantDigestService.ts`, `packages/emails/templates/assistant-access-daily-digest-email.ts`, and `apps/web/app/api/cron/assistant-access-digest/route.ts`
- [X] T029 [US4] Implement expiring, purpose-scoped, single-use Accept/Decline action tokens and an unauthenticated decision endpoint that rechecks current booking and delegation state in `packages/features/assistant-access/services/AssistantNotificationActionService.ts` and `apps/web/app/api/assistant-access/actions/[token]/route.ts`
- [X] T030 [P] [US4] Add notification channel, destination, event subscription, digest, sample-send, and sanitized delivery-status controls in `apps/web/modules/assistant-access/AssistantNotificationSettings.tsx`

**Checkpoint**: Booking notifications and digests are best-effort, privacy-filtered, and revalidate grants immediately before delivery or one-click mutation.

---

## Phase 8: User Story 6 - Check a principal's available time (Priority: P2)

**Goal**: An assistant sees a principal's week schedule as busy/free availability without private calendar event details.

**Independent Test**: Compare a delegated week view with the principal's availability and a personal busy event; confirm busy intervals align and titles/details are absent.

### Implementation for User Story 6

- [X] T031 [US6] Add a grant-checked week availability procedure using the existing privacy-preserving availability behavior in `packages/trpc/server/routers/viewer/assistantAccess/calendar.schema.ts`, `calendar.handler.ts`, and `packages/features/assistant-access/services/AssistantCalendarService.ts`
- [X] T032 [P] [US6] Add the principal selector and week-view Calendar tab to the Assistant Inbox in `apps/web/modules/assistant-access/AssistantInboxCalendar.tsx` and `apps/web/modules/assistant-access/AssistantInbox.tsx`

**Checkpoint**: Assistants can coordinate using a principal's busy/free week view without seeing private event content.

---

## Phase 9: User Story 7 - Configure instance-wide access limits (Priority: P2)

**Goal**: Instance administrators enable Assistant Access and set the maximum grant level and assistants per principal.

**Independent Test**: Disable the feature and verify invite/join/access endpoints deny operations; enable it, lower each limit and confirm over-limit invitations, upgrades, and acceptance are rejected; raise limits and verify permitted changes succeed.

### Implementation for User Story 7

- [X] T033 [US7] Add the instance administrator Assistant Access settings page with enabled state, maximum access level, and assistant-count controls in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` and `apps/web/modules/assistant-access/AssistantAccessAdminSettings.tsx`; connect it to the foundational settings procedures

**Checkpoint**: Administrators can operate the feature gate and both instance-wide delegation limits through the application.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared interface text after story UI work is defined.

- [X] T034 [P] Add English translations for all Assistant Access invitation, inbox, acting-as, delegation, notification, calendar, and administrator settings UI strings in `packages/i18n/locales/en/common.json`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No standalone setup work is required.
- **Foundational (Phase 2)**: Must complete before all user stories; provides persistence, settings gates, and centralized authorization.
- **User Stories (Phase 3+)**: All depend on Phase 2. Deliver in priority order for a single implementer; parallelize the independent files within each story when dependencies permit.
- **Polish (Phase 10)**: Depends on UI copy being finalized across the desired stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes pending invitations and active grants.
- **US2 (P1)**: Requires US1 acceptance to provide active grants; otherwise independent of US3 and US5.
- **US3 (P1)**: Requires US1 active grants; can proceed independently of US2 and US5 after US1.
- **US5 (P1)**: Requires US1 delegation lifecycle; should be completed before notification stop-on-revoke behavior in US4 is validated.
- **US4 (P2)**: Requires US1 grants and US5 revocation lifecycle for complete delivery suppression behavior.
- **US6 (P2)**: Requires US1 grants and the US2 Assistant Inbox route.
- **US7 (P2)**: The settings storage and admin-only procedures are foundational; this story adds the admin page and can be completed after the core stories without blocking their server-side gate behavior.

### Within Each User Story

- Implement repositories/services before procedures that call them.
- Implement server-side permission checks before relying on UI action visibility.
- For delegated booking mutations, use existing booking services and record both assistant actor and represented principal.
- For notification work, build preference and destination handling before dispatching booking events or digests.
- UI tasks can run alongside backend tasks when they edit separate files and use the contracts already documented in `contracts/`.

### Parallel Opportunities

- **Phase 2**: T001 precedes T002 because repository code needs the new Prisma models; T003 follows T001 and T002 to use the persisted settings and delegation records.
- **US1**: T007 and T008 can proceed in parallel after invitation interfaces are agreed; T009 follows the invite procedures.
- **US2**: T013 can proceed in parallel with T010–T012; T014 follows the inbox UI and action policy.
- **US3**: T018 can proceed in parallel with T015–T017; T019 integrates the components into navigation.
- **US5**: T023 can proceed in parallel with T020–T022; T024 follows the management procedures.
- **US4**: T030 can proceed alongside T025–T029 once the preference contract is stable; T026 is independent of UI work.
- **US6**: T032 can proceed alongside T031 against the calendar contract.
- **US7 / Polish**: T033 is independent of feature-specific UI work after foundational settings procedures; T034 is independent once labels are settled.

## Parallel Example: User Story 2

```text
Task: T010 Build the paginated assistant inbox service in packages/features/assistant-access/services/AssistantInboxService.ts
Task: T013 Build the Assistant Inbox route and filters in apps/web/modules/assistant-access/AssistantInbox.tsx
Task: T012 Add delegation checks and audit context to the existing booking action handlers
```

## Parallel Example: User Story 4

```text
Task: T026 Build provider adapters and outbound delivery policy in packages/features/assistant-access/lib/notificationAdapters.ts
Task: T030 Build notification preference controls in apps/web/modules/assistant-access/AssistantNotificationSettings.tsx
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2: Foundational persistence, settings gates, and authorization.
2. Complete Phase 3: User Story 1 invitations and acceptance.
3. Validate invite-by-link and invite-by-code acceptance independently, including expiry and resend rotation.
4. Continue with US2 and US3 to deliver the P1 assistant work experience, then US5 to deliver complete principal and assistant lifecycle control.

### Incremental Delivery

1. Complete foundational work and US1 to establish secure delegations.
2. Add US2 inbox and US3 acting-as access, validating each against grants at different access levels.
3. Add US5 lifecycle management before shipping notifications that need immediate revocation behavior.
4. Add US4 notifications/digests, US6 availability calendar, and US7 administrator UI as separate increments.
5. Complete shared translations and validate the applicable scenarios in `specs/001-assistant-access/quickstart.md`.
