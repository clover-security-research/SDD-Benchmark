# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for TDD, but plan.md (Testing, and the per-service and per-procedure test plan) and the repository rule `testing-coverage-requirements` (80%+ for new code) require them. Test tasks sit first in each phase so they can be written before the implementation they cover. Drop them only if the user says so.

**Organization**: Tasks are grouped by user story (spec.md priorities: P1 = US1, US2, US3; P2 = US4, US5, US7; P3 = US6), then cross-cutting work, then Polish.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US7, from spec.md. Setup, Foundational, Digest/operations and Polish tasks carry no story label.
- Every task names the file path it creates or changes. Paths marked "(locate with rg)" point at existing code that this list does not verify line by line; the implementer confirms the exact file first.
- Constrained fields cite `data-model.md` and the exact `Entity.field` they implement.

## Path Conventions

Monorepo layout from plan.md: domain logic in `packages/features/assistant-access/`, Prisma in `packages/prisma/`, tRPC in `packages/trpc/server/routers/loggedInViewer/`, pages and components in `apps/web/`, emails in `packages/emails/templates/`, shared helpers in `packages/lib/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Shared types, instance configuration and constants that every later phase imports

- [X] T001 [P] Add `ASSISTANT_ACCESS_MAX_PER_PRINCIPAL` (default `10`) and `ASSISTANT_ACCESS_MAX_LEVEL` (default `FULL`) with a one-line note on what each limits to `.env.example` (research R2)
- [X] T002 [P] Create string-literal DTO types (no Prisma enum imports) in `packages/features/assistant-access/types.ts`: `AssistantAccessLevel`, `DelegationStatus`, `ChatChannelType`, `EndedBy`, `ChatDeliveryOutcome`, `InboxAction`, `InboxStatusFilter`, and the row DTO shapes in `contracts/trpc-assistant-access.md` (Shared types)
- [X] T003 [P] Create `packages/features/assistant-access/config.ts`: read `ASSISTANT_ACCESS_MAX_PER_PRINCIPAL` and `ASSISTANT_ACCESS_MAX_LEVEL` with the defaults above; named constants for join-code limits, 5 failed attempts per user per 15 minutes then a 15-minute cooling-off period (FR-006, SC-009, research R5)
- [X] T004 Create `packages/features/assistant-access/constants.ts`: the single level-to-action map (FR-014 to FR-016; table in `contracts/trpc-assistant-access.md`), strict nesting `BOOKINGS` ⊂ `BOOKINGS_AND_AVAILABILITY` ⊂ `FULL`, invitation lifetime of 14 days (FR-007), digest local hour 7 (FR-050), chat retry offsets of about 1, 3 and 6 minutes (FR-045), activity window of 90 days (FR-053), and the dedicated log category name (FR-054). Depends on T002.

**Checkpoint**: Shared types, limits and constants exist. No feature behaviour yet.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories, the access guard, DI wiring and the tasker skeleton. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The schema change needs sign-off before this phase merges (CLAUDE.md "Ask first"; research R1). Sign-off does not block writing the code.

- [X] T005 Add enums `AssistantDelegationStatus`, `AssistantAccessLevel`, `AssistantChatChannelType`, and models `AssistantDelegation` and `AssistantChannelDelivery` with every field in data-model.md "Entities", plus back-relations on `User` (`assistantDelegationsOwned`, `assistantDelegationsServed`) in `packages/prisma/schema.prisma`. Schema change: needs sign-off (research R1). Then run `yarn prisma generate`.
- [X] T006 Create migration `packages/prisma/migrations/<timestamp>_assistant_access/migration.sql` following data-model.md "Migration outline" steps 1 to 4: enum types; both tables with `principalId` ON DELETE CASCADE and `assistantId` ON DELETE SET NULL; partial unique indexes on `AssistantDelegation` for `(principalId, assistantId)` where ACTIVE, `(principalId, inviteEmail)` where PENDING, and `joinCode` where PENDING; the `(assistantId, status)`, `(principalId, status)` and `expiresAt`-where-PENDING indexes; the `(delegationId, createdAt)` index on `AssistantChannelDelivery`; and the `Feature` seed row `assistant-access` (enabled false, OPERATIONAL)
- [X] T007 [P] Create `packages/lib/assistantAccessFlag.ts`: thin wrapper over the existing features repository (`packages/features/flags/`) for the `assistant-access` flag (research R2). Used by the guard and by UI gating.
- [X] T008 Create `packages/features/assistant-access/repositories/AssistantDelegationRepository.ts`: Prisma access only, `select` and never `include`, no business logic, and method names without the entity name (`data-repository-methods`). Methods: `findByInviteTokenHash`, `findPendingByJoinCode`, `findActiveByPair`, `findByIdForPrincipal`, `listByPrincipal`, `listActiveByAssistant`, `countActiveAndPendingByPrincipal`, `findExpiredPending`, `update`. Cite data-model.md `AssistantDelegation.status`, `inviteTokenHash`, `joinCode`, `expiresAt`. Depends on T005 and T006.
- [X] T009 [P] Create `packages/features/assistant-access/repositories/AssistantChannelDeliveryRepository.ts`: insert one attempt row, list recent rows for a delegation, and delete rows older than 90 days. Cite data-model.md `AssistantChannelDelivery.attempt` (1 to 4) and `AssistantChannelDelivery.outcome` (`SENT`, `FAILED_RETRYABLE`, `FAILED_FINAL`, `SKIPPED_NOT_PENDING`). Depends on T005.
- [X] T010 Create `packages/features/assistant-access/services/AssistantAccessGuard.ts`: resolves (assistantId, principalId) to `{ accessLevel }` only when the flag is on and the delegation is ACTIVE with a matching `assistantId`, and returns null otherwise. Used by acting-as, inbox and row actions, so revocation is enforced on every request (FR-036, SC-004). Cite data-model.md `AssistantDelegation.status` and `assistantId`. Depends on T007 and T008.
- [X] T011 Create `packages/features/assistant-access/di/tokens.ts` with the `ASSISTANT_ACCESS_DI_TOKENS` symbols, and add them to the central `packages/features/di/tokens.ts` (`patterns-dependency-injection`). Depends on T002.
- [X] T012 Create `packages/features/assistant-access/di/AssistantAccessRepository.module.ts` binding both repositories with `bindModuleToClassOnToken`. Depends on T008, T009 and T011.
- [X] T013 Create `packages/features/assistant-access/di/AssistantAccess.container.ts`: `createContainer` and exported getter functions. Each later story adds its own getter. Depends on T012.
- [X] T014 [P] Create `packages/features/assistant-access/tasker/types.ts`: the `ITasker` interface and the payload type union. Payload Zod schemas live in `tasker/trigger/schema.ts` (added per story). Follows `packages/features/calendars/lib/tasker/types.ts`.
- [X] T015 [P] Create `packages/features/assistant-access/tasker/AssistantAccessTasker.ts`: dispatches to the async tasker when `ENABLE_ASYNC_TASKER !== "false"`, otherwise to the sync tasker. Depends on T014.
- [X] T016 [P] Create `packages/features/assistant-access/tasker/AssistantAccessTriggerTasker.ts`: calls `.trigger()` on a `schemaTask`. Depends on T014.
- [X] T017 [P] Create `packages/features/assistant-access/tasker/AssistantAccessSyncTasker.ts`: runs the task inline, one attempt, no retry (research R9). Depends on T014.
- [X] T018 [P] Create `packages/features/assistant-access/tasker/trigger/config.ts` with the shared queue `assistant-access` (`concurrencyLimit: 10`, per research R9) and machine `small-2x`. Per-task retry is added in the story phases. Follows `packages/features/calendars/lib/tasker/trigger/config.ts`.
- [X] T019 [P] Write foundational tests: `packages/features/assistant-access/__tests__/constants.test.ts` (the level map is strictly nested and each level adds only its own actions) and `packages/features/assistant-access/__tests__/AssistantAccessGuard.test.ts` (returns null when the flag is off and for PENDING, REVOKED, LEFT, EXPIRED and wrong-assistant cases; returns the level only for an ACTIVE match). Depends on T004 and T010.

**Checkpoint**: Schema, repositories, guard, DI container and tasker skeleton exist and are unit-tested. User stories can start.

---

## Phase 3: User Story 1 - Principal delegates bookings to an assistant (Priority: P1) 🎯 MVP

**Goal**: A principal invites an assistant by email at a chosen level. The assistant accepts the invitation link while signed in and becomes an active delegation. The principal gets an email.

**Independent Test**: A principal invites an assistant at the Bookings level. The assistant accepts the link while signed in, and the delegation becomes ACTIVE at that level. The principal receives the "joined" email. The final step of the spec's test, confirming a pending request, needs the inbox from US3 (Phase 5). That step is verified there.

### Tests for User Story 1 ⚠️

- [X] T020 [P] [US1] Write `packages/features/assistant-access/__tests__/AssistantDelegationService.invite.test.ts`: self-invite refused (FR-010); active duplicate refused; second pending for the same address refused (FR-010); limit counts ACTIVE plus PENDING (FR-011); level above `ASSISTANT_ACCESS_MAX_LEVEL` refused (FR-018); `inviteEmail` stored lower-case (data-model.md `AssistantDelegation.inviteEmail`); token stored only as SHA-256 (data-model.md `inviteTokenHash`); `expiresAt` is 14 days out (data-model.md `AssistantDelegation.expiresAt`); accept sets ACTIVE and clears `inviteTokenHash`; accept of an expired invitation refused (FR-007).
- [X] T021 [P] [US1] Write `packages/trpc/server/routers/loggedInViewer/assistants/invite.handler.test.ts`: refuses with FORBIDDEN when the flag is off (FR-055); the response is a DTO with no Prisma row fields; the join code is visible only to the principal.

### Implementation for User Story 1

- [X] T022 [US1] Create `packages/features/assistant-access/services/AssistantJoinCodeService.ts`: six-digit code from `crypto.randomInt(0, 1_000_000)`, zero-padded, regenerated on collision among PENDING rows with a bounded retry count (research R5). Cite data-model.md `AssistantDelegation.joinCode` (six digits, unique among PENDING).
- [X] T023 [US1] Create `packages/features/assistant-access/services/AssistantDelegationService.ts` with `invite()`: applies the data-model.md "Validation rules" (self-invite, already ACTIVE, limit, level ≤ max). Generates a 32-byte base64url token, stores only its SHA-256 in `inviteTokenHash`, stores `joinCode` from T022, sets `expiresAt` to now + 14 days, lower-cases `inviteEmail`, and sets status PENDING with `accessLevel` within the ceiling. Errors use `ErrorWithCode`, not TRPCError (`quality-error-handling`). Returns `{ delegationId, joinCode, expiresAt }` and hands the raw token to the email task only. Depends on T008, T022.
- [X] T024 [US1] Add `accept()` to `packages/features/assistant-access/services/AssistantDelegationService.ts`, shared by the link path here and the code path in US2. It sets status ACTIVE, `assistantId`, `acceptedAt`, and clears `inviteTokenHash`. It does not clear `joinCode`, because the PENDING partial unique index no longer applies and status alone blocks reuse. It stores the notification preferences (FR-012; data-model.md `digestEnabled` default false, `notifyNewRequest` default true, `notifyCancellation` and `notifyReschedule` default false), accepts regardless of address match (spec edge case), and refuses a principal accepting their own invitation. Queues the "joined" email to the principal (FR-009).
- [X] T025 [US1] Create `packages/features/assistant-access/tasker/AssistantAccessTaskService.ts`: email dispatch for the invitation and joined emails, called by the tasker from T015 to T017. Email failures are logged and do not roll back the state change (contracts/public-links-and-email.md). Depends on T014 and T024.
- [X] T026 [US1] Add the Zod payload for `sendAssistantEmail` (kinds `invitation` and `joined`; US7 adds `removed` and `left`) to `packages/features/assistant-access/tasker/trigger/schema.ts`.
- [X] T027 [US1] Create `packages/features/assistant-access/tasker/trigger/send-assistant-email.ts`: a `schemaTask` using the shared config from T018, with the container loaded through a dynamic import inside `run` (`patterns-trigger-dev`). Depends on T018 and T026.
- [X] T028 [P] [US1] Create `packages/emails/templates/assistant-invitation-email.ts`: principal name, access level, invitation link, join code (with a note for users who cannot open the link), and expiry date (contracts/public-links-and-email.md, FR-051).
- [X] T029 [P] [US1] Create `packages/emails/templates/assistant-joined-email.ts`: accepting account's name and email, and the granted level, so the principal can spot an unexpected acceptance (FR-009).
- [X] T030 [US1] Add the English strings for both emails, the invite form and the invitation page to `packages/i18n/locales/en/common.json` (CLAUDE.md translation rule).
- [X] T031 [US1] Create `packages/trpc/server/routers/loggedInViewer/assistants/` with `_router.ts`, `list.handler.ts`, `list.schema.ts`, `invite.handler.ts` and `invite.schema.ts`. `list` returns active rows and pending rows with join codes (FR-034). Handlers use `select`, return DTOs, and refuse with FORBIDDEN when the flag is off. Register the router in `packages/trpc/server/routers/loggedInViewer/_router.tsx`. Depends on T023.
- [X] T032 [US1] Create `packages/trpc/server/routers/loggedInViewer/assistantJoin/` with `_router.ts`, `acceptLink.handler.ts` and `acceptLink.schema.ts`. `acceptLink` is signed-in only (FR-003) and takes the notification preferences from FR-012. Register it in `_router.tsx`. Depends on T024.
- [X] T033 [US1] Add `previewLink` in the public (signed-out) tRPC router group. Locate the existing public router folder with rg. The contract file puts all procedures under loggedInViewer, but `previewLink` must work signed out (FR-004), so it cannot live there. Returns only the principal's name, level and expiry, or a state of EXPIRED, CANCELLED, ALREADY_ACCEPTED or NOT_FOUND.
- [X] T034 [US1] Create `apps/web/app/(use-page-wrapper)/assistant-invite/[token]/page.tsx`: permission check in `page.tsx` (not `layout.tsx`). Signed out: sign-in or sign-up, returning to the same URL (FR-004). Signed in: principal name, level, the notification-preferences form (FR-012), and accept. Expired, cancelled, already accepted or unknown: a clear message, nothing changes (FR-007).
- [X] T035 [US1] Create the invite form and the active and pending lists in `apps/web/modules/assistants/` (tRPC hooks belong in `apps/web`, per `architecture-features-modules`). The level selector only offers levels up to the instance ceiling. Optional label.
- [X] T036 [US1] Create `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` with the permission check in `page.tsx`. Renders "My assistants" and "Pending invitations". Not rendered when the flag is off (FR-055).
- [X] T037 [US1] Add an "Assistants" entry to the my-account settings navigation, shown only when the flag is on (locate the settings nav with rg).
- [X] T038 [US1] Create `packages/features/assistant-access/di/AssistantDelegationService.module.ts` and add its getter to `AssistantAccess.container.ts`. Depends on T023 and T024.

**Checkpoint**: US1 works. A principal can invite; the assistant accepts by link while signed in; the principal gets the email. Inbox confirmation is verified in Phase 5.

---

## Phase 4: User Story 2 - Assistant joins with a code (Priority: P1)

**Goal**: When the email never arrives, a signed-in user enters the principal's six-digit code and becomes an active assistant. Wrong attempts are rate-limited. Resend and cancel work.

**Independent Test**: With a pending invitation whose email is never opened, a signed-in user enters the join code and becomes ACTIVE at the invited level. Repeated wrong codes trigger cooling-off. A cancelled or expired code is rejected.

### Tests for User Story 2 ⚠️

- [X] T039 [P] [US2] Write `packages/features/assistant-access/__tests__/AssistantDelegationService.joinCode.test.ts`: correct code accepts at the invited level; the 6th failed attempt in the window is refused with cooling-off (SC-009); a cancelled, expired or already-accepted code gets the same message as the link (US2 scenario 3); resend issues a new code, new token hash and restarts the 14 days (FR-008); cancel sets REVOKED with `revokedAt` (data-model.md `AssistantDelegation.status`).
- [X] T040 [P] [US2] Write `packages/trpc/server/routers/loggedInViewer/assistantJoin/joinWithCode.handler.test.ts`: rejects input that is not exactly six digits (`^\d{6}$`); cooling-off message includes the time remaining; no delegation is created on failure.

### Implementation for User Story 2

- [X] T041 [US2] Check whether `packages/lib/rateLimit.ts` (`rateLimiter`) shares state across app instances (research R5). If it does, key it by user id with 5 failures per 15 minutes and a 15-minute cooling-off. If it does not, add an `AssistantJoinAttempt` table in the migration from T006. That needs its own schema sign-off, and the decision is recorded in the Decisions section below.
- [X] T042 [US2] Add `joinWithCode(userId, code)` to `packages/features/assistant-access/services/AssistantDelegationService.ts`. It checks the rate limit first, then looks up PENDING rows by `joinCode` and treats EXPIRED the same as missing (data-model.md `AssistantDelegation.expiresAt`). It calls `accept()` from T024. Wrong codes get a generic message. Cancelled, expired and accepted codes all get the same message as the link path.
- [X] T043 [US2] Add `resend(delegationId)` and `cancel(delegationId)` to `AssistantDelegationService.ts`. Resend issues a new `joinCode` (T022), a new token hash and `expiresAt` = now + 14 days, and queues the invitation email again (FR-051). Cancel moves PENDING to REVOKED, sets `revokedAt`, and clears `inviteTokenHash` (data-model.md "State transitions").
- [X] T044 [US2] Create `packages/trpc/server/routers/loggedInViewer/assistantJoin/joinWithCode.handler.ts` and `joinWithCode.schema.ts` (Zod `z.string().regex(/^\d{6}$/)`). Register in `assistantJoin/_router.ts`. Depends on T042.
- [X] T045 [US2] Create `packages/trpc/server/routers/loggedInViewer/assistants/resend.handler.ts`, `resend.schema.ts`, `cancel.handler.ts` and `cancel.schema.ts`, and register them in `assistants/_router.ts`. Depends on T043.
- [X] T046 [US2] Add "Join with a code" (six-digit input, client-side length check, server-side validation) and the pending rows' join code, expiry, Resend and Cancel actions in `apps/web/modules/assistants/` and the settings page from T036.
- [X] T047 [US2] Add the English strings for the code-entry and cooling-off messages to `packages/i18n/locales/en/common.json`.

**Checkpoint**: US1 and US2 both work. An assistant can join by link or by code.

---

## Phase 5: User Story 3 - Front-desk assistant handles many principals from one list (Priority: P1)

**Goal**: An assistant with several active delegations sees every principal's requests, bookings and cancellations in one inbox. They filter, act inline at each row's level, and see a busy-only Calendar tab.

**Independent Test**: An assistant with ACTIVE delegations to three principals sees pending requests from all three in one list, filters by principal and by "Needs action", and confirms one request without changing accounts. Completing US1's confirm step is verified here.

### Tests for User Story 3 ⚠️

- [X] T048 [P] [US3] Write `packages/features/assistant-access/__tests__/AssistantInboxService.test.ts`: only ACTIVE delegations are listed (FR-024); the default status filter is NEEDS_ACTION and the default principal set is all; `allowedActions` per row come from the level map in `constants.ts`; the repository is called once per data type across all principals, with no per-principal loop (SC-003, plan Performance Goals).
- [X] T049 [P] [US3] Write `packages/features/assistant-access/__tests__/AssistantActionService.test.ts`: an action outside the row's level is refused even when the page was loaded earlier (spec edge case); a booking that is no longer pending returns ALREADY_HANDLED with no change (US4 scenario 4 wording); the audit entry names the assistant as actor and the principal as owner (FR-052); the attendee email payload carries `actedBy` (FR-023).
- [X] T050 [P] [US3] Write `packages/features/assistant-access/__tests__/AssistantCalendarBusyService.test.ts`: each mapped block has only `start` and `end` keys, so no title, attendee or event detail can leak (R10, SC-006).

### Implementation for User Story 3

- [X] T051 [US3] Create `packages/features/assistant-access/services/AssistantInboxService.ts`: cross-principal list for principals with ACTIVE delegations (FR-020, FR-024). Filters: principal multi-select, status (default NEEDS_ACTION), date range (FR-021). Batched queries per data type, so no N+1. Each row includes principal name and avatar, and `allowedActions` from the level map (FR-022). Depends on T004, T008 and T010.
- [ ] T052 [US3] Create `packages/features/assistant-access/services/AssistantActionService.ts`: runs an action on one booking. It re-checks the guard and the action against the row principal's level on every call (FR-022). It delegates to the existing booking services (confirm, decline, reschedule, cancel, mark no-show, add guests, change location, request reschedule; locate in `packages/features/bookings` with rg). It returns DONE, or ALREADY_HANDLED when the booking is no longer pending (first action wins, spec Assumptions). Depends on T010.
- [ ] T053 [US3] Add the assistant-as-actor audit write to the existing booking audit path (locate with rg for the BookingAudit write helper). Actor is the assistant's user, owner is the principal, and `impersonatedBy` is set. Verify the write site first and add `impersonatedBy` only if it is missing (research R8). Used by inbox actions here and acting-as writes in US5.
- [ ] T054 [US3] Show "by [assistant name] (assistant)" in booking history for every assistant action (FR-052). Derive the label at read time, by checking whether the actor has an ACTIVE or past delegation to the booking owner (research R8). Change `BookingAuditViewerService` (locate with rg).
- [X] T055 [US3] Add an optional `actedBy` field to the booking-confirmation event payload and the attendee confirmation email (locate the template in `packages/emails` with rg). Inbox-triggered confirmations pass it, producing "Confirmed by [assistant] on behalf of [principal]" (FR-023, SC-005). Other emails are unchanged.
- [X] T056 [US3] Create `packages/features/assistant-access/services/AssistantCalendarBusyService.ts`: calls the busy-time function in `packages/features/availability/lib/getUserAvailability.ts` for the principal and maps each block to `{ start, end }` only (FR-025, SC-006, R10).
- [X] T057 [US3] Create `packages/trpc/server/routers/loggedInViewer/assistantInbox/` with `_router.ts`, `list.handler.ts`, `list.schema.ts`, `action.handler.ts`, `action.schema.ts`, `calendar.handler.ts` and `calendar.schema.ts`. Inputs follow `contracts/trpc-assistant-access.md`. Register in `_router.tsx`. Depends on T051, T052 and T056.
- [X] T058 [US3] Add getters for the inbox services to `packages/features/assistant-access/di/AssistantAccess.container.ts`, with modules for each service under `di/`. Depends on T051, T052 and T056.
- [X] T059 [US3] Create `apps/web/app/(use-page-wrapper)/assistant-inbox/page.tsx`: permission check in `page.tsx`. Signed out goes to sign-in; no active delegation shows an empty state (contracts/public-links-and-email.md).
- [X] T060 [US3] Create the inbox views in `apps/web/modules/assistants/`: rows with principal avatar and name; filters for principal (multi-select), status (default "Needs action") and date range; inline actions limited to `allowedActions`; a per-principal Calendar tab with a busy/free week grid and no titles or attendees.
- [X] T061 [US3] Add an "Assistant Inbox" entry to `apps/web/modules/shell`, shown only with the flag on and at least one ACTIVE delegation (FR-019). Not shown while acting as a principal (spec Assumptions).
- [X] T062 [US3] Add the English strings for the inbox, filters, row actions and Calendar tab to `packages/i18n/locales/en/common.json`.

**Checkpoint**: P1 stories complete. The MVP (US1 + US2 + US3) is usable and the spec's US1 confirm step is verified.

---

## Phase 6: User Story 4 - Assistant accepts requests from the team chat (Priority: P2)

**Goal**: Assistants receive new-request, cancellation and reschedule messages in a chat channel (Slack, Google Chat, Teams, Mattermost, Rocket.Chat, Zulip, or generic JSON). They can send a sample message and see the result. Accept and Decline work from the message without sign-in.

**Independent Test**: An assistant sets a channel URL and sends a sample, which returns the HTTP status and body. A new pending request for the principal produces a message in that channel. Accept from the message confirms the booking. A second click reports already handled.

**Note**: spec.md lists Stories 1 and 3 as dependencies. The notification path needs only US1's delegations and channel settings. The accept path reuses the existing `/api/verify-booking-token` route.

### Tests for User Story 4 ⚠️

- [X] T063 [P] [US4] Write `packages/features/assistant-access/chat/__tests__/ChatChannelUrlCrypto.test.ts`: encrypt and decrypt round trip; the AAD binds the value to its `delegationId`, so decrypting with a different id fails (data-model.md `chatWebhookUrlEncrypted`); the masked form shows only the tail (data-model.md `chatWebhookUrlMasked`); non-http(s) schemes are refused (data-model.md validation rules).
- [X] T064 [P] [US4] Write `packages/features/assistant-access/chat/__tests__/ChatChannelSender.test.ts`: follows up to 5 redirects; a redirect to a non-HTTP(S) scheme fails; more than 5 hops is FAILED_FINAL; a 10-second timeout; internal hostnames and private addresses are allowed (FR-042); status and truncated body are captured.
- [X] T065 [P] [US4] Write `packages/features/assistant-access/chat/__tests__/classifyDeliveryResult.test.ts`: 2xx is SENT; 2xx with an error body (Slack `invalid_payload`, Mattermost `"status":"error"`) is a failure; 408, 429, 5xx and network errors are FAILED_RETRYABLE; other 4xx are FAILED_FINAL (contracts/chat-channels.md).
- [X] T066 [P] [US4] Write `packages/features/assistant-access/chat/formatters/__tests__/formatters.test.ts`: one fixture per channel checked against the wire format in `contracts/chat-channels.md`. Accept and Decline appear only when the booking is pending.
- [X] T067 [P] [US4] Write `packages/features/assistant-access/__tests__/AssistantNotificationService.test.ts`: no message for REVOKED, LEFT, flag-off or opted-out delegations; NEW_REQUEST only when pending; each assistant on a shared channel gets their own message (FR-049).

### Implementation for User Story 4

- [X] T068 [US4] Create `packages/features/assistant-access/chat/ChatChannelUrlCrypto.ts` on top of `encryptSecret` and `decryptSecret` in `packages/lib/crypto/keyring.ts`, with AAD `{ delegationId, purpose: "assistant-chat" }` (research R4 and data-model.md). Also `mask()`. Cite data-model.md `AssistantDelegation.chatWebhookUrlEncrypted` and `chatWebhookUrlMasked`.
- [X] T069 [US4] Create `packages/features/assistant-access/chat/ChatChannelSender.ts`: the only code that fetches a channel URL. It accepts only URLs stored on the delegation, follows up to 5 redirects, fails redirects to non-HTTP(S), sets a 10-second timeout and captures status and a truncated body. It does not import or change `packages/lib/ssrfProtection.ts` (research R4).
- [X] T070 [US4] Create `packages/features/assistant-access/chat/classifyDeliveryResult.ts`: maps a sender result to `ChatDeliveryOutcome` using the table in `contracts/chat-channels.md`.
- [X] T071 [US4] Create `packages/features/assistant-access/chat/types.ts` with `ChatNotificationModel` from `contracts/chat-channels.md`.
- [X] T072 [P] [US4] Create `packages/features/assistant-access/chat/formatters/SlackFormatter.ts` (mrkdwn, links as `<url|label>`).
- [X] T073 [P] [US4] Create `packages/features/assistant-access/chat/formatters/GoogleChatFormatter.ts` (`text`, links as `<url|label>`).
- [X] T074 [P] [US4] Create `packages/features/assistant-access/chat/formatters/MicrosoftTeamsFormatter.ts` (`text`, Markdown links). This is the Teams chat product's webhook, not the removed Cal.diy Teams feature.
- [X] T075 [P] [US4] Create `packages/features/assistant-access/chat/formatters/MattermostFormatter.ts` (`text`, Markdown links).
- [X] T076 [P] [US4] Create `packages/features/assistant-access/chat/formatters/RocketChatFormatter.ts` (`text`, Markdown links).
- [X] T077 [P] [US4] Create `packages/features/assistant-access/chat/formatters/ZulipFormatter.ts` (`{ topic, content }`, topic = principal name). Verify against current Zulip docs in this PR (research R11).
- [X] T078 [P] [US4] Create `packages/features/assistant-access/chat/formatters/GenericJsonFormatter.ts` with the fixed version-1 schema from `contracts/chat-channels.md`.
- [X] T079 [US4] Create `packages/features/assistant-access/chat/formatters/formatChatMessage.ts`: a switch on channel type at the entry point (`patterns-factory-pattern`). Depends on T072 to T078.
- [X] T080 [US4] Create `packages/features/assistant-access/services/AssistantNotificationService.ts`: fan-out for NEW_REQUEST, CANCELLED and RESCHEDULED to each ACTIVE delegation that opted in to that event and has a channel configured. SAMPLE is excluded. Queues one delivery per assistant. Cite data-model.md `AssistantDelegation.status`, `notifyNewRequest`, `notifyCancellation`, `notifyReschedule`, `chatChannelType`, and `AssistantChannelDelivery.eventKind`.
- [X] T081 [US4] Hook the notification service into the existing booking-request creation, cancellation and reschedule paths (locate with rg in `packages/features/bookings`). Call it after the state change and do not block the booking on it.
- [X] T082 [US4] Create `packages/features/assistant-access/services/AssistantChannelDeliveryService.ts`: one attempt: decrypt, format, send, classify, insert an `AssistantChannelDelivery` row (data-model.md `attempt` 1 to 4, `outcome`, `latencyMs`), update `chatLastStatusCode`, `chatLastStatusAt` and `chatLastError` (truncated), and log under the dedicated category with latency (FR-054, SC-007). The URL is shown only masked in logs.
- [X] T083 [US4] Add the chat retry settings to `packages/features/assistant-access/tasker/trigger/config.ts`: `maxAttempts: 4` (the first attempt plus 3 retries), backoff of about 1, 3 and 6 minutes (FR-045, R9).
- [X] T084 [US4] Add the chat payload to `tasker/trigger/schema.ts` and create `packages/features/assistant-access/tasker/trigger/deliver-chat-notification.ts` as a `schemaTask` with the container loaded in a dynamic import.
- [X] T085 [US4] Make the sync tasker run one attempt inline with no retry, and record the outcome (research R9). Update `tasker/AssistantAccessSyncTasker.ts`.
- [X] T086 [US4] Add `sendSample(delegationId)` to `AssistantChannelDeliveryService.ts`: synchronous, no retry. Returns `statusCode`, `responseBody`, `ok` and `error` (contracts/trpc-assistant-access.md, FR-044). A 2xx with an error-looking body returns `ok: false` with that body.
- [X] T087 [US4] Create `packages/trpc/server/routers/loggedInViewer/assistantChannel/` with `_router.ts`, `set.handler.ts`, `set.schema.ts`, `clear.handler.ts`, `clear.schema.ts`, `sendSample.handler.ts` and `sendSample.schema.ts`. `set` requires an ACTIVE delegation where the caller is the assistant, an http(s) URL, and returns the masked value only (FR-041). Register in `_router.tsx`.
- [X] T088 [US4] Add DI modules and getters for the channel and notification services to `AssistantAccess.container.ts`.
- [X] T089 [US4] Create the channel dialog in `apps/web/modules/assistants/`: type select, paste-URL field, masked display after save, "Send a sample message" with the HTTP status and response body, and the last status and error from the delegation (FR-044, FR-045).
- [X] T090 [US4] Check that the existing `/api/verify-booking-token` response already says "already handled" and "no longer pending" (research R7 gap). If not, add the message keys to `packages/i18n/locales/en/common.json` rather than a new route. Do not change the route otherwise.
- [X] T091 [US4] Add the English strings for the channel dialog and the sample-result states to `packages/i18n/locales/en/common.json`.

**Checkpoint**: US4 works with the flag on. Each channel type gets a message, and Accept works without sign-in.

---

## Phase 7: User Story 5 - Principal's EA switches into the partner's account (Priority: P2)

**Goal**: A Full-level assistant switches into the principal's account from the avatar menu, sees a banner, edits the principal's event types with the existing screens, and switches back without signing out. A Bookings-level assistant is redirected away from pages above their level.

**Independent Test**: A Full-level assistant acts as the principal, edits an event type's duration, switches back, and the change is recorded as made by the assistant on the principal's behalf.

### Tests for User Story 5 ⚠️

- [X] T092 [P] [US5] Write `packages/trpc/server/routers/loggedInViewer/actAs/start.handler.test.ts`: `start` is refused without an ACTIVE delegation to the target (FR-033); on success the claim is set; `stop` clears it and returns the caller to their own account without sign-out (FR-031).
- [X] T093 [P] [US5] Write `packages/features/assistant-access/__tests__/actingAsResolution.test.ts`: after revocation the claim is dropped on the next request and `actingAs` is null (FR-036, SC-004); each route resolves to its minimum level from the map in `constants.ts`, and a route above the caller's level resolves to a redirect to the principal's Bookings → Upcoming (FR-028).

### Implementation for User Story 5

- [X] T094 [US5] Add `actingAsUserId` to the NextAuth JWT and session in `packages/features/auth/lib/next-auth-options.ts`, separate from the existing `impersonatedBy` (research R3, admin impersonation is a different power).
- [X] T095 [US5] Resolve the claim on every request. Do it in tRPC context creation (locate with rg under `packages/trpc/server`) and in the server-session helper used by `apps/web` pages. Call `AssistantAccessGuard`. If it returns null, drop the claim and return `actingAs: null` (research R3, FR-036).
- [X] T096 [US5] Create `packages/trpc/server/routers/loggedInViewer/actAs/` with `_router.ts`, `start.handler.ts`, `start.schema.ts`, `stop.handler.ts` and `stop.schema.ts`. Register in `_router.tsx`. `start` depends on T010.
- [X] T097 [US5] Create `packages/trpc/server/routers/loggedInViewer/assistantJoin/listMine.handler.ts` and `listMine.schema.ts`, returning active delegations where the caller is the assistant (contracts/trpc-assistant-access.md). It feeds the Act-as menu and "People I assist". It returns an empty list when the flag is off, so the UI can hide itself.
- [X] T098 [US5] Add the route-to-minimum-level map to `packages/features/assistant-access/constants.ts`: bookings pages at BOOKINGS, availability pages at BOOKINGS_AND_AVAILABILITY, event-type pages at FULL (contracts/trpc-assistant-access.md level table).
- [X] T099 [US5] Add a page-level guard helper in `apps/web/modules/assistants/` that redirects to the principal's `/bookings/upcoming` when the level is too low (FR-028). Call it from `page.tsx` of each restricted route (locate event-type and availability pages with rg). Not in `layout.tsx`.
- [X] T100 [US5] Create the acting-as banner in `apps/web/modules/shell`: at the top of every page, shows the principal's name, the access level and a Switch back control (FR-030, FR-031).
- [X] T101 [US5] Add an "Act as" entry to the avatar menu in `apps/web/modules/shell` that lists principals from `listMine`. Switching between principals or back to self does not sign out (FR-026, FR-031).
- [X] T102 [US5] Filter navigation in `apps/web/modules/shell` by the delegation's level (FR-028). Hide Settings → Assistants while acting as a principal (FR-029).
- [X] T103 [US5] Make every `assistants.*` procedure refuse with FORBIDDEN while `actingAsUserId` is set (FR-029). Add the check in the handlers from T031, T045 and the activity handler in US6, and test it.
- [ ] T104 [US5] Confirm writes made under acting-as set `impersonatedBy` to the assistant, so they are attributed to the assistant on the principal's behalf (FR-032, research R8). Use the same audit path as T053.

**Checkpoint**: US5 works. Acting-as, the banner, level-based navigation and redirects work, and revocation takes effect on the next request.

---

## Phase 8: User Story 7 - Principal removes an assistant who has left (Priority: P2)

**Goal**: A principal removes an assistant, or an assistant leaves a delegation. Access ends immediately. Notifications stop, the other party is emailed, and an in-progress acting-as session loses access on its next request.

**Independent Test**: An assistant is in acting-as mode and viewing the inbox. The principal removes them. The next request is refused, the principal disappears from the inbox and Act-as menu, and the assistant gets an email.

### Tests for User Story 7 ⚠️

- [X] T105 [P] [US7] Write `packages/features/assistant-access/__tests__/AssistantDelegationService.revoke.test.ts`: remove moves ACTIVE to REVOKED with `endedBy` = principal (data-model.md `endedBy`); leave moves ACTIVE to LEFT with `endedBy` = assistant; each queues the right email; after either, no chat message or digest is produced (FR-036); an acting-as request after removal is refused (SC-004).

### Implementation for User Story 7

- [X] T106 [US7] Add `remove(principalId, delegationId)` and `leave(assistantId, delegationId)` to `packages/features/assistant-access/services/AssistantDelegationService.ts`, following the state transitions in data-model.md. Set `revokedAt` (remove) or the leave state, `endedBy`, and queue the removed or left email (FR-036, FR-037).
- [X] T107 [P] [US7] Create `packages/emails/templates/assistant-removed-email.ts` (to the assistant: access ended, channel and digest stopped) and `packages/emails/templates/assistant-left-email.ts` (to the principal: assistant name, access ended) (FR-051).
- [X] T108 [US7] Extend `tasker/trigger/schema.ts` and `send-assistant-email.ts` with the `removed` and `left` kinds.
- [X] T109 [US7] Create `assistants/remove.handler.ts` and `remove.schema.ts`, and `assistantJoin/leave.handler.ts` and `leave.schema.ts`. Register both routers. Both refuse while acting as a principal (FR-029, for `assistants.*`).
- [X] T110 [US7] Add a Remove action with a confirmation step to the principal's list, and a "People I assist" section with a Leave action to the assistant's settings page (FR-037).
- [X] T111 [US7] Add the English strings for the remove and leave flows and their emails to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Revocation works end to end.

---

## Phase 9: User Story 6 - Principal reviews assistant activity (Priority: P3)

**Goal**: The principal sees, for the last 90 days, what each assistant did, with the assistant named.

**Independent Test**: After an assistant confirms two bookings and cancels one, the principal's activity view lists those three actions with the assistant's name. An action older than 90 days is not listed.

### Tests for User Story 6 ⚠️

- [X] T112 [P] [US6] Write `packages/features/assistant-access/__tests__/AssistantActivityService.test.ts`: entries older than 90 days are excluded (FR-053); entries where the actor or `impersonatedBy` is a current or past assistant of this principal are included, so historical entries survive removal (data-model.md "Assistant's account is deleted").

### Implementation for User Story 6

- [X] T113 [US6] Create `packages/features/assistant-access/services/AssistantActivityService.ts`: queries `BookingAudit` for the last 90 days with the owner set to the principal and the actor or `impersonatedBy` in the principal's delegation history. Uses `select` and cursor pagination (data-model.md "Derived").
- [X] T114 [US6] Create `packages/trpc/server/routers/loggedInViewer/assistants/activity.handler.ts` and `activity.schema.ts`. Refuses while acting as a principal (FR-029), and register in `assistants/_router.ts`.
- [X] T115 [US6] Add the "Assistant activity" section (action, time, assistant name) to the settings page from T036.

**Checkpoint**: Principal-side trust view works.

---

## Phase 10: Digest, Operations and Hardening (cross-cutting)

**Purpose**: Behaviour that spans stories: the daily digest, the admin ceiling, the flag-off behaviour, account cascades, logging and retention. Plan.md places these in PR 6 and PR 1 to 4.

- [X] T116 [P] Create `packages/features/assistant-access/services/AssistantDigestService.ts`: builds the 07:00 digest content per assistant across all principals, with the same content as chat messages (FR-050). Tests in `packages/features/assistant-access/__tests__/AssistantDigestService.test.ts`.
- [X] T117 [P] Create `packages/emails/templates/assistant-digest-email.ts` with one section per principal (FR-051).
- [X] T118 Create `packages/features/assistant-access/tasker/trigger/send-digest.ts` as an hourly `schedules.task`. It selects assistants whose local hour is 7 and whose `lastDigestSentOn` differs from today's local date (data-model.md `AssistantDelegation.lastDigestSentOn`, research R9). It uses dedupe key `assistant-digest:<assistantId>:<localDate>`. It also prunes `AssistantChannelDelivery` rows older than 90 days and runs the ceiling check from T119.
- [X] T119 Add `enforceLevelCeiling()` to `AssistantDelegationService.ts`: ACTIVE delegations above `ASSISTANT_ACCESS_MAX_LEVEL` are reduced to the ceiling and both parties are emailed (FR-018, spec edge case). Called from the hourly task in T118.
- [X] T120 Cascade on account delete or lock (FR-038): before the account change, end all of the user's delegations as principal and as assistant, with status REVOKED and `endedBy` = system. Only the standard removal email goes out (data-model.md migration outline step 2). Locate the delete and lock flows with rg.
- [X] T121 Flag-off behaviour (FR-055): the guard returns null, UI is hidden, `assistants.*` and `assistantInbox.*` procedures refuse, `assistantJoin.listMine` returns empty, and delegation rows are not changed. Add tests for these.
- [X] T122 Logging (FR-054): log invitation, join, acting-as switch, revocation and delivery status with latency under the dedicated category from `constants.ts`. Depends on T004. Put the calls where the events happen, not in a separate logger.

**Checkpoint**: Digest, operations and hardening are in place.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks across the whole feature

- [X] T123 [P] Run `yarn biome check --write` on all changed files and fix every finding (CLAUDE.md).
- [X] T124 Run `yarn type-check:ci --force`, then `TZ=UTC yarn vitest run packages/features/assistant-access` and `TZ=UTC yarn vitest run packages/trpc/server/routers/loggedInViewer`. Fix type errors first, then failing tests (`ci-type-check-first`).
- [X] T125 Grep the diff for `as any`, barrel imports (`from "@calcom/ui"` or any `index.ts` re-export), `include:` in new Prisma queries, and any `credential.key`, full webhook URL or join-code leakage in responses or logs. Fix every hit.
- [ ] T126 [P] Review comments in new code. Keep only "why" comments (`quality-code-comments`).
- [X] T127 Check that every new UI string has a key in `packages/i18n/locales/en/common.json`.
- [ ] T128 Run the quickstart scenarios S1 to S7 in `specs/001-assistant-access/quickstart.md` with the flag on, and record results.
- [ ] T129 Check that each PR in the stack stays under 500 changed lines and 10 code files (plan.md Phasing). Split further by page or by formatter group if a PR goes over.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 9)**: Depend on Foundational.
  - US1 (Phase 3) before US2 (Phase 4), since US2 reuses `accept()` and resend.
  - US3 (Phase 5) needs US1's delegations for test data and verifies US1's confirm step.
  - US4 (Phase 6) needs US1's delegations and channel settings.
  - US5 (Phase 7) needs US1 and US2 (delegations exist) and the Phase 2 guard.
  - US7 (Phase 8) needs US1 and US5 (the in-progress acting-as test).
  - US6 (Phase 9) needs US3 (actions to report) and US1.
- **Digest and Hardening (Phase 10)**: Depends on US1, US4 (digest uses chat content) and US7.
- **Polish (Phase 11)**: Depends on all of the above.

### Story Dependencies vs. spec.md

spec.md lists Story 4 as depending on Stories 1 and 3. The notification path needs only US1, and Accept reuses the existing token route, so the spec's dependency is about product order rather than code.

### Parallel Opportunities

- Phase 1: T001, T002 and T003 run in parallel.
- Phase 2: T007, T009, T014 to T019 run in parallel once their inputs exist.
- Each story's test tasks run in parallel.
- Within US4, the seven formatters (T072 to T078) run in parallel.
- Phase 10: T116 and T117 run in parallel.

---

## Parallel Example: User Story 4

```bash
# Tests first, in parallel:
Task: "ChatChannelUrlCrypto.test.ts (T063)"
Task: "ChatChannelSender.test.ts (T064)"
Task: "classifyDeliveryResult.test.ts (T065)"

# Formatters, in parallel:
Task: "SlackFormatter.ts (T072)"
Task: "GoogleChatFormatter.ts (T073)"
Task: "MicrosoftTeamsFormatter.ts (T074)"
```

---

## Implementation Strategy

### MVP scope

The MVP is **Phase 1, Phase 2, US1, US2 and US3**. All three P1 stories are needed for the feature to be useful, as spec.md's priorities state. US1 alone cannot show the inbox, and the spec's US1 test depends on it. After the MVP, add US4 (chat), then US5 (acting-as), then US7 and US6, then Phase 10.

### Mapping to plan.md's PR stack

| Draft PR (plan.md Phasing) | Tasks |
|---|---|
| 1. Foundation | Phases 1 and 2 (T001 to T019). Schema sign-off blocks merge. |
| 2. Invite and join | Phases 3 and 4 (T020 to T047) |
| 3. Access levels and acting-as | Phase 7 (T092 to T104) |
| 4. Assistant Inbox | Phases 5 and 9 (T048 to T062, T112 to T115) |
| 5. Chat channels | Phase 6 (T063 to T091) |
| 6. Digest, revocation and leave | Phases 8 and 10 (T105 to T122) |

Phases 2 to 4 are large. Expect them to exceed the 500-line and 10-file limits. T129 requires splitting them further (for example by formatter group in PR 5, or by page in PR 4).

---

## Decisions taken for this task list (no stakeholder available)

1. **Tests are included** in every story phase, based on plan.md's Testing section and `testing-coverage-requirements`. spec.md does not ask for TDD, so the test tasks can be dropped if the user prefers.
2. **Story order** follows spec.md priorities: US1, US2, US3 (P1), then US4, US5, US7 (P2), then US6 (P3). US7 comes before US6 because it is P2.
3. **`previewLink` is public**, not under loggedInViewer (T033), because FR-004 requires it to work signed out. This contradicts the contract's scope line, which is recorded here.
4. **US1's confirm step is verified in Phase 5**, so US1 is testable alone for invite and accept only.
5. **Schema sign-off** (research R1) is a merge condition for PR 1, not a condition for writing the tasks.
6. **Join-code rate limiting** (T041): the decision between the shared `rateLimiter` and an `AssistantJoinAttempt` table depends on checking `packages/lib/rateLimit.ts`. It is deferred to that task, and the schema change needs its own sign-off if the table is needed.
7. **Cross-cutting items** (digest, ceiling reduction, account cascade, flag-off, logging) are in Phase 10, not in a user-story phase, because spec.md does not tie them to one story.
8. **Existing code locations** are marked "(locate with rg)". Only the paths cited in research.md and plan.md were checked in this step. Each implementer confirms the exact file before editing.
9. **Route-to-level mapping** (T098) is in `constants.ts`, the single source, so navigation, guard and redirects share one table.

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task.
- Each story phase has a checkpoint, and the story can be stopped and validated there.
- Run `yarn prisma generate` after T005, and `cd packages/trpc && yarn build` after tRPC changes (`ci-git-workflow`).
- Commit after each task or logical group. Push before checking CI.

## Decisions taken during implementation (no stakeholder available)

- **Flag wrapper (T007)**: placed in `packages/features/assistant-access/flag.ts` instead of `packages/lib`, because `packages/lib` must not import from `packages/features` (`architecture-circular-dependencies`).
- **Join-code limiter (T041)**: no preset matches 5 attempts per 15 minutes, so a small Unkey-backed limiter counts every attempt per user (`JoinAttemptRateLimit.ts`). It fails open when `UNKEY_ROOT_KEY` is unset, as the shared `rateLimiter` does.
- **Acting-as identity (T095)**: while an ACTIVE delegation backs the claim, the session user becomes the principal and the assistant is kept in `user.actingAs`. Assistant self-service procedures (inbox, channel, join, leave) refuse while acting. The `assistants.*` procedures refuse too (T103).
- **Chat Decline link**: chat links use the same `/api/link/` format as the principal's V1 email, because the existing `verify-booking-token` route refuses GET for reject.
- **Inbox actions**: CONFIRM, DECLINE, CANCEL, MARK_NO_SHOW and ADD_GUESTS are wired. RESCHEDULE, REQUEST_RESCHEDULE and CHANGE_LOCATION return a typed refusal because they need a booker or credential flow (T052 open).
- **Audit**: CONFIRM, DECLINE and CANCEL write booking audit rows naming the assistant as actor (T053 open for the other actions).
- **Schema (T005, T006)**: written as specified. Sign-off is still required before merge (`CLAUDE.md` "Ask first"; research R1).
- **Level ceiling and digest**: the ceiling notice uses an extra template, `assistant-level-reduced-email`, not in FR-051.
