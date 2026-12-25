# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Technical Context, Constitution Check, Project Structure) and SC-004 require unit and integration tests for the access policy, the procedure level map, join codes, chat policy, and removal. Test tasks are marked per story.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently. Each phase names its PR number from plan.md "PR Split" where one applies.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US9). Setup, Foundational and Polish tasks have no story label.
- Paths are repository-relative. Citations such as `AssistantDelegation.label` refer to `data-model.md`.

## Path Conventions

- Domain slice: `packages/features/assistant-access/`
- Prisma: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`
- tRPC: `packages/trpc/server/routers/viewer/assistants/`
- Web UI and routes: `apps/web/modules/assistants/`, `apps/web/modules/assistant-inbox/`, `apps/web/modules/assistant-access/`, `apps/web/app/`
- Emails: `packages/emails/templates/`
- Translations: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Verify open items from research.md and create the configuration shared by all stories.

- [ ] T001 Verify that `rateLimiter()` in `packages/lib/rateLimit.ts` uses a store shared across instances (Redis or database). Record the result under research.md R4 (open item 1). If it is process-local, the join-code limiter in T045 must use a database-backed counter instead.
- [ ] T002 Verify which service the availability troubleshooter reads busy times from (`apps/web/modules/availability/troubleshoot/troubleshoot-view.tsx` and its data loader). Record the result under research.md R13 (open item 2). This sets where the projection in T093 is placed.
- [ ] T003 Verify the decline-reason validator and its reuse point in `packages/trpc/server/routers/viewer/bookings/` and `handleConfirmation.ts`. Record the result under research.md R8 (open item 3). This is used by T073.
- [ ] T004 Verify whether a unit test can walk the tRPC router tree in `packages/trpc/server/routers/viewer/_router.tsx` to list every procedure path. Record the result under research.md open item 4. This decides how T019 is written.
- [ ] T005 [P] Create `packages/features/assistant-access/config/assistantAccessConfig.ts`. Read `ASSISTANT_ACCESS_MAX_ASSISTANTS_PER_PRINCIPAL` (default 10, research R15) and `ASSISTANT_ACCESS_MAX_GRANTABLE_LEVEL` (default `FULL_CALENDAR_MANAGEMENT`) with Zod. Export the parsed values only, never `process.env`.
- [ ] T006 [P] Add `ASSISTANT_ACCESS_MAX_ASSISTANTS_PER_PRINCIPAL` and `ASSISTANT_ACCESS_MAX_GRANTABLE_LEVEL` with their defaults to `.env.example`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, feature flag, access policy, credential helpers, DI wiring, and the tRPC router skeleton. No user story can start until this phase is done.

**PR 1 in plan.md. Merge is blocked until a maintainer approves the `schema.prisma` change (CLAUDE.md "Ask first"; plan.md Open Items 1 and 2).**

**Schema**

- [ ] T007 Add the four enums to `packages/prisma/schema.prisma`: `AssistantAccessLevel` (`BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, `FULL_CALENDAR_MANAGEMENT`), `AssistantDelegationStatus` (`PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED`), `AssistantChatChannelKind` (seven values, FR-041), `AssistantChatDeliveryResult` (`DELIVERED`, `FAILED_RETRYING`, `FAILED_FINAL`, `SAMPLE`). Use data-model.md "Enums".
- [ ] T008 Add the `AssistantDelegation` model to `packages/prisma/schema.prisma` with the fields in data-model.md `AssistantDelegation`. Include `principalId` and `assistantId` (FKs to `User.id`, cascade; `assistantId` nullable), `invitedEmail` (lower-cased), `status` (default `PENDING`), `accessLevel`, `label` (max 100 characters, `AssistantDelegation.label`), `inviteTokenHash` (unique), `joinCodeLookupHash`, `joinCodeEncrypted` (Json), `expiresAt`, `acceptedAt`, `revokedAt`, `endedAt`, `lastActivityAt`, and timestamps. Add `@@index([principalId, status])` and `@@index([assistantId, status])`. Add the back-relations on `User`.
- [ ] T009 Add the `AssistantNotificationSetting` model to `packages/prisma/schema.prisma` with the fields in data-model.md `AssistantNotificationSetting`. Include `delegationId` (`@unique`), `channelKind` (nullable), `webhookEncrypted` (Json), `webhookHint` (last 6 characters), `notifyNewRequest` (default true), `notifyCancellation` and `notifyReschedule` (default false), `digestEnabled` (default false), and `digestLastSentOn` (`@db.Date`).
- [ ] T010 Add the `AssistantChatDeliveryRecord` model to `packages/prisma/schema.prisma` with the fields in data-model.md `AssistantChatDeliveryRecord`. Include `settingId` (cascade), `bookingUid` (plain string, nullable), `eventKind`, `attempt` (1 to 3, `AssistantChatDeliveryRecord.attempt`), `result`, `httpStatus` (nullable), `latencyMs`, `responseSnippet` (first 500 characters, `AssistantChatDeliveryRecord.responseSnippet`), and `errorMessage`. Add `@@index([settingId, createdAt])` and `@@index([bookingUid])`.
- [ ] T011 Run `yarn prisma generate` after T007 to T010 succeed.
- [ ] T012 Create the migration `packages/prisma/migrations/<ts>_add_assistant_access/migration.sql` with `yarn prisma migrate dev --create-only --name add_assistant_access`. Then add by hand, in the same file: partial unique index `(principalId, assistantId) WHERE status = 'ACTIVE'` (data-model.md `AssistantDelegation`, FR-009); partial unique index on `joinCodeLookupHash WHERE status = 'PENDING'` (FR-005); check constraint `principalId <> assistantId` (`AssistantDelegation` validation rules); check constraint that `AssistantNotificationSetting.channelKind` is null or `webhookEncrypted` is not null (data-model.md `AssistantNotificationSetting` rules).
- [ ] T013 Create the migration `packages/prisma/migrations/<ts>_seed_assistant_access_feature/migration.sql`. It inserts `Feature` slug `assistant-access`, `enabled = false`, type `OPERATIONAL`, `ON CONFLICT ("slug") DO NOTHING`, following `agents/rules/data-prisma-feature-flags.md`.

**Access policy (pure code)**

- [ ] T014 [P] Create `packages/features/assistant-access/policy/AccessLevelPolicy.ts`. Levels are ordered `BOOKINGS` < `BOOKINGS_AND_AVAILABILITY` < `FULL_CALENDAR_MANAGEMENT`, and each includes the levels before it (FR-014). Export a pure `(level, requiredLevel) => boolean` check and a helper that returns whether a level may be granted under a ceiling (FR-012). No Prisma or tRPC imports (research R16).
- [ ] T015 [P] Create `packages/features/assistant-access/policy/procedureLevels.ts` exporting `ASSISTANT_ACCESS_PROCEDURE_LEVELS`. Map the procedures in contracts/trpc-assistants.md "Level map" (bookings confirm, decline, reschedule, cancel, requestReschedule, addGuests, editLocation, markNoShow to `BOOKINGS`; availability, ooo, holidays, travelSchedules to `BOOKINGS_AND_AVAILABILITY`; eventTypes writes and calendar conflict selection to `FULL_CALENDAR_MANAGEMENT`). Export a lookup that returns "denied" for any path not in the map (default deny, FR-016). `assistants.*` is never mapped (FR-020).
- [ ] T016 [P] Create `packages/features/assistant-access/lib/tokens.ts`. It generates the invitation token (32 random bytes, base64url, 43 characters), hashes it with SHA-256 for `AssistantDelegation.inviteTokenHash` (unique), generates the 6-digit join code with `crypto.randomInt(0, 1_000_000)` zero-padded, and computes an HMAC-SHA256 lookup hash for `AssistantDelegation.joinCodeLookupHash` (research R3). Validate the token with a regex before any lookup, and the code with `^\d{6}$`.

**Errors, flag, DI, and request identity**

- [ ] T017 Create `packages/features/assistant-access/config/isAssistantAccessEnabled.ts`. It checks the `assistant-access` flag through `FeaturesRepository.checkIfFeatureIsEnabledGlobally` (research R1). Feature-off requests are refused everywhere (FR-013).
- [ ] T018 Create the DI tokens file `packages/features/assistant-access/di/tokens.ts` and add its tokens to `packages/features/di/tokens.ts`, following `agents/rules/patterns-dependency-injection.md`.
- [ ] T019 Add the tRPC procedure-coverage unit test under `packages/features/assistant-access/tests/procedureLevels.test.ts` (or under `packages/trpc/server/routers/viewer/assistants/`, depending on T004). It must fail when a procedure in the router tree is not in `ASSISTANT_ACCESS_PROCEDURE_LEVELS` and not explicitly exempt (SC-004, plan Security Review Item 4).
- [ ] T020 Add the tRPC context keys `actualUser` and `effectiveUser` to the tRPC context builder under `packages/trpc/server/` (locate the existing context creator first). `effectiveUser` equals `actualUser` unless acting (research R6). Optional keys only, so existing procedures are unaffected (plan Constitution Check, "No breaking API changes").
- [ ] T021 Add the `actingAsUserId` claim to `packages/features/auth/lib/next-auth-options.ts`, next to the existing `impersonatedBy` claim (research R6).
- [ ] T022 Create the router skeleton `packages/trpc/server/routers/viewer/assistants/_router.tsx` with no procedures yet, and register it in `packages/trpc/server/routers/viewer/_router.tsx` under the key `assistants` (contracts/trpc-assistants.md).

**Repositories and services shared by all stories**

- [ ] T023 [P] Create `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts`. Use `select` on every query (never `include`, and never select credential fields). Method names follow `agents/rules/data-repository-methods.md` (for example `findById`, `findByInviteTokenHash`, `findByJoinCodeLookupHash`, `findActiveByPrincipalAndAssistant`, `findActiveByAssistantId`, `countActiveOrPendingByPrincipalId`, `create`, `update`). Key columns: `AssistantDelegation.status`, `AssistantDelegation.principalId`, `AssistantDelegation.assistantId`. No business logic here.
- [ ] T024 [P] Create `packages/features/assistant-access/repositories/PrismaAssistantNotificationRepository.ts` for `AssistantNotificationSetting` (find by delegation id, upsert, update digest date). Use `select`.
- [ ] T025 [P] Create `packages/features/assistant-access/repositories/PrismaAssistantChatDeliveryRepository.ts` for `AssistantChatDeliveryRecord` (create, list by setting with cursor and limit max 50, prune older than 90 days). Use `select`.
- [ ] T026 Create DI modules and containers under `packages/features/assistant-access/di/` (`*.module.ts` for each repository, `*.container.ts` for the entry points), following `agents/rules/patterns-dependency-injection.md`. Depends on T023 to T025.
- [ ] T027 Create the error-handling convention for this slice: services throw `ErrorWithCode` (`ErrorCode` values added to `packages/lib/errorCodes.ts` as needed), and routers map to `TRPCError` (`agents/rules/quality-error-handling.md`). Record the chosen `ErrorCode` values in the file header of `packages/features/assistant-access/services/errors.ts`.

**Checkpoint**: Schema, flag, policy and map, credential helpers, DI, and the router skeleton are in place. User stories can start.

---

## Phase 3: User Story 1 - Principal invites an assistant by email (Priority: P1) 🎯 MVP

**PR 2 in plan.md (invite and join by link). Depends on Phase 2.**

**Goal**: A principal enters an assistant's email, chooses a level and an optional label, and the assistant accepts via the link. The principal gets a confirmation email.

**Independent Test**: One principal invites one assistant by email. The assistant opens the link while signed in. An ACTIVE delegation exists at the chosen level, and both users received the expected emails (spec.md US1 Independent Test).

### Tests for User Story 1

- [ ] T028 [P] [US1] Unit tests for invite rules in `packages/features/assistant-access/tests/DelegationService.test.ts`: self-invite refused (FR-009), active duplicate refused (FR-009), limit counts active plus pending (FR-011), level above ceiling refused (FR-012), expiry set to 14 days (FR-008).
- [ ] T029 [P] [US1] Unit tests for accept rules in the same file: token hash lookup, expired token refused (FR-008), already-assistant refused (Edge Cases), generic error for unknown token (FR-007).
- [ ] T030 [US1] Integration test `packages/features/assistant-access/tests/DelegationService.integration-test.ts`: invite, then accept by token, then assert ACTIVE with `assistantId` set and `inviteTokenHash` cleared (`AssistantDelegation.inviteTokenHash`).

### Implementation for User Story 1

- [ ] T031 [US1] Create `packages/features/assistant-access/services/DelegationService.ts` with `invite`. It checks the flag (T017), rejects self-invite and duplicate active delegations, counts active plus pending against the limit from T005, enforces the ceiling, normalises `invitedEmail` to lower case (`AssistantDelegation.invitedEmail`), sets `expiresAt` to now plus 14 days (`AssistantDelegation.expiresAt`), and stores the token hash and the join-code lookup hash from T016. Throws `ErrorWithCode`.
- [ ] T032 [US1] Add `accept` (by token) to `DelegationService.ts`. It validates the token format, finds the row by hash, refuses expired rows, sets `status = ACTIVE`, `assistantId`, `acceptedAt`, clears `inviteTokenHash`, `joinCodeLookupHash` and `joinCodeEncrypted`, and clears `expiresAt` (state transitions, data-model.md).
- [ ] T033 [P] [US1] Create the invitation email template `packages/emails/templates/assistant-invitation-email.ts` on `_base-email.ts`. The link is `/assistants/join/<token>`. Wording is limited to the PRD wording (research R14).
- [ ] T034 [P] [US1] Create the "now your assistant" email template `packages/emails/templates/assistant-now-assistant-email.ts`. It states the assistant's name and the level granted (FR-010).
- [ ] T035 [US1] Wire the email sends in `DelegationService.ts`: invitation on invite, and "now your assistant" to the principal on accept, through the existing `email-manager.ts` sender (FR-051).
- [ ] T036 [US1] Create `packages/trpc/server/routers/viewer/assistants/invite.handler.ts` and `invite.schema.ts`. Input: email (lower-cased), `accessLevel`, optional label (max 100, `AssistantDelegation.label`). Map `ErrorWithCode` to `TRPCError` codes from contracts/trpc-assistants.md. Register it in `_router.tsx`.
- [ ] T037 [US1] Create `packages/trpc/server/routers/viewer/assistants/listAsPrincipal.handler.ts` and `.schema.ts`. Return status, level, label, invited email, assistant name and avatar, `expiresAt`, and `acceptedAt`. Use `select` and never return credential fields. The join code is added in T046.
- [ ] T038 [US1] Create `packages/trpc/server/routers/viewer/assistants/previewByToken.handler.ts` and `.schema.ts`. Return only `{ valid }` plus principal name, avatar and level when valid (FR-007).
- [ ] T039 [US1] Create `packages/trpc/server/routers/viewer/assistants/acceptByToken.handler.ts` and `.schema.ts`. Call `DelegationService.accept`. Return a generic `BAD_REQUEST` "This link is not valid" for any failure (contracts/trpc-assistants.md).
- [ ] T040 [US1] Create the join route `apps/web/app/assistants/join/[token]/page.tsx`. Check the session in `page.tsx` (not `layout.tsx`). Signed-out visitors go to sign-in with `callbackUrl=/assistants/join/<token>` (FR-003). Set `Referrer-Policy: no-referrer` on this route. Do not log the path segment (plan Security Review Item 3).
- [ ] T041 [US1] Create the join view under `apps/web/modules/assistants/` (for example `JoinInvitation.tsx`). It shows the principal's name and level with an Accept button, and the generic "This link is not valid or has expired." message (contracts join route table).
- [ ] T042 [US1] Create the Settings → Assistants page `apps/web/app/(use-page-wrapper)/settings/assistants/page.tsx`. Check the feature flag and the signed-in user in `page.tsx`.
- [ ] T043 [US1] Create the invite form and list components under `apps/web/modules/assistants/` (email, level select, label). Use tRPC hooks from `apps/web/modules/`, not `packages/features` (architecture-features-modules.md).
- [ ] T044 [US1] Add the Settings sidebar entry "Assistants" in the settings navigation (locate the existing settings navigation definition first). Show it only when the flag is on (quickstart section 2). Add all US1 UI strings to `packages/i18n/locales/en/common.json` (CLAUDE.md "Add translations"); no hard-coded text in components.

**Checkpoint**: A principal can invite by email, the assistant can accept via the link, and both emails are sent. This satisfies the US1 Independent Test.

---

## Phase 4: User Story 2 - Assistant joins with a 6-digit code over the phone (Priority: P1)

**PR 2 in plan.md. Depends on Phase 3 (invitation rows exist).**

**Goal**: The principal sees a 6-digit code for each pending invitation. Any signed-in user can join by entering it. Failures are rate-limited.

**Independent Test**: Create a pending invitation, read its code, enter the code from a different signed-in account, and confirm the delegation becomes ACTIVE (spec.md US2 Independent Test).

### Tests for User Story 2

- [ ] T045 [P] [US2] Unit tests `packages/features/assistant-access/tests/JoinCodeService.test.ts`: code lookup by HMAC, generic failure for unknown, expired, cancelled and accepted codes (FR-007), resend invalidates the old code (FR-005), rate limit blocks after five failures in fifteen minutes and for fifteen minutes after (FR-006).

### Implementation for User Story 2

- [ ] T046 [US2] Create `packages/features/assistant-access/services/JoinCodeService.ts`. Generate the code (T016), store the HMAC lookup hash in `AssistantDelegation.joinCodeLookupHash`, and store the encrypted copy in `AssistantDelegation.joinCodeEncrypted` with `encryptSecret` from `packages/lib/crypto/keyring.ts`, AAD = delegation id + the code (research R5, plan Security Review Item 6). Add a new keyring ring name in `packages/lib/crypto/keyring.ts` only if none fits.
- [ ] T047 [US2] Add the join-code rate limit in `JoinCodeService.ts`. Use `rateLimiter()` from `packages/lib/rateLimit.ts` with key `assistant-join-code:<userId>`, per T001. If the store is process-local, use a database-backed failure counter instead (plan Security Review Item 2). Count five failures in fifteen minutes, then block fifteen minutes (FR-006).
- [ ] T048 [US2] Add `joinByCode` to `JoinCodeService.ts`. It looks up `AssistantDelegation.joinCodeLookupHash` among `PENDING` rows only, refuses expired rows (FR-008), and returns the same generic "Code not valid" error for unknown, expired, cancelled and accepted codes (FR-007). On success it reuses the accept path in `DelegationService.accept` (T032), regardless of the invited email (Story 2 scenario 2).
- [ ] T049 [US2] Add `resend` to `DelegationService.ts`. It regenerates `inviteTokenHash`, `joinCodeLookupHash` and `joinCodeEncrypted`, renews `expiresAt`, and resends the invitation email (FR-005, FR-008). Only the owning principal may call it.
- [ ] T050 [US2] Add `cancel` to `DelegationService.ts`. It sets `status = REVOKED` with `revokedAt` set, and clears `inviteTokenHash`, `joinCodeLookupHash` and `joinCodeEncrypted` (FR-039). Planner decision: keep the row as REVOKED rather than deleting it, so FR-055 logging and history are kept (data-model.md state transitions).
- [ ] T051 [US2] Enforce expiry on read. Every accept and join path refuses a `PENDING` row whose `AssistantDelegation.expiresAt` is in the past (FR-008). No sweep job in this story; the list view shows such rows as expired.
- [ ] T052 [P] [US2] Create `packages/trpc/server/routers/viewer/assistants/joinByCode.handler.ts` and `joinByCode.schema.ts`. Input `code` matches `^\d{6}$`. Map the rate limit to `TOO_MANY_REQUESTS`, and the generic failure to `BAD_REQUEST` "Code not valid" (contracts/trpc-assistants.md).
- [ ] T053 [P] [US2] Create `packages/trpc/server/routers/viewer/assistants/resendInvite.handler.ts`, `cancelInvite.handler.ts` and their `.schema.ts` files. Return `NOT_FOUND` for rows the caller does not own (FR-007).
- [ ] T054 [US2] Add the `joinCode` field to `listAsPrincipal` (T037). Return it only for `PENDING` rows owned by the calling principal, and `null` once accepted (contracts/trpc-assistants.md notes).
- [ ] T055 [US2] Add the "Join with a code" form to Settings → Assistants under `apps/web/modules/assistants/` (six digits, numeric input). Show the code next to each pending invitation, and add Resend and Cancel actions.
- [ ] T056 [US2] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Codes work from any signed-in account, resend invalidates old codes, and the rate limit holds. US1 and US2 together satisfy the P1 invite path.

---

## Phase 5: User Story 3 - Front-desk assistant works all principals' requests from one inbox (Priority: P1)

**PR 4 in plan.md (assistant inbox). See the ordering note in "Dependencies" below.**

**Goal**: An assistant sees requests, bookings and recent cancellations for every principal they serve, and acts on them inline with level-filtered actions.

**Independent Test**: One assistant with two principals and pending requests. Open the inbox, confirm one request for each, and confirm both are confirmed with no account switch, and the attendee email names the assistant on behalf of the principal (spec.md US3 Independent Test).

### Tests for User Story 3

- [ ] T057 [P] [US3] Unit tests `packages/features/assistant-access/tests/InboxService.test.ts`: default filter (all principals, "Needs action"), level check per row principal (FR-026), 50-row pagination, filters by principal, status and date range (FR-025).
- [ ] T058 [P] [US3] Integration test: an inbox confirm writes a booking audit entry with actor = assistant and `context.onBehalfOf` = principal (FR-052, FR-027).

### Implementation for User Story 3

- [ ] T059 [US3] Add `onBehalfOf` (string, principal UUID) and `assistantDelegationId` (string) to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts` (data-model.md "Context key additions", research R8). Both are optional so existing audit rows still parse.
- [ ] T060 [US3] Create `packages/features/assistant-access/services/InboxService.ts` with `list`. It reads delegations with `status = ACTIVE` for the assistant, then the bookings of those principals (unconfirmed requests, today's and upcoming bookings, recent cancellations). It returns a page of 50 rows with the principal's name and avatar. Use indexed lookups, not nested scans (performance-avoid-quadratic.md).
- [ ] T061 [US3] Add the inbox booking queries to a repository in `packages/features/assistant-access/repositories/` (for example `PrismaAssistantInboxRepository.ts`), with `select` and method names following data-repository-methods.md.
- [ ] T062 [US3] Add `listAsAssistant` to `InboxService.ts` or the delegation repository (ACTIVE rows, principal name, avatar, time zone, level, label). Used by the inbox and the Act-as menu (contracts "Assistant management").
- [ ] T063 [US3] Create the `listAsAssistant` handler and schema under `packages/trpc/server/routers/viewer/assistants/`. Register it in `_router.tsx`.
- [ ] T064 [US3] Create `packages/features/assistant-access/services/InboxActionService.ts` with `confirm`. It calls the existing booking confirm handler (`packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`) with actor = assistant and owner = principal, and writes `context.onBehalfOf` and `context.assistantDelegationId` (research R8, FR-052). Check the level with `AccessLevelPolicy` (T014) for `BOOKINGS` first.
- [ ] T065 [US3] Add `decline` to `InboxActionService.ts`. It reuses the existing decline path (T003) and requires a reason (FR-029).
- [ ] T066 [US3] Add `reschedule`, `requestReschedule`, `cancel`, `addGuests`, `editLocation` and `markNoShow` to `InboxActionService.ts`. Each calls the existing booking handler with the same actor and owner rules as T064. Each level check uses the procedure map (T015). Cancellations and reschedules send the same attendee and principal notifications the principal's own action would send (FR-028).
- [ ] T067 [US3] Create the inbox tRPC handlers and schemas under `packages/trpc/server/routers/viewer/assistants/` (`inboxList`, `inboxConfirm`, `inboxDecline`, `inboxReschedule`, `inboxRequestReschedule`, `inboxCancel`, `inboxAddGuests`, `inboxEditLocation`, `inboxMarkNoShow`), one handler file each. Map `ErrorWithCode` to `TRPCError`.
- [ ] T068 [US3] Update the attendee confirmation and decline email wording to "Confirmed by <assistant> on behalf of <principal>" (or the decline equivalent) when `onBehalfOf` is set. Locate the existing booking confirmation email template in `packages/emails/templates/` and change it (FR-027, US3 scenario 4).
- [ ] T069 [US3] Create the inbox page `apps/web/app/(use-page-wrapper)/assistant/inbox/page.tsx`. Redirect to `/` in `page.tsx` when the user has no active delegation (contracts "Pages").
- [ ] T070 [US3] Create the inbox table in `apps/web/modules/assistant-inbox/` with the principal's name and avatar on each row, default filters (all principals, "Needs action"), and the multi-select principal, status and date-range filters (FR-025).
- [ ] T071 [US3] Create the row actions in `apps/web/modules/assistant-inbox/`. Show only the actions allowed by the row principal's level (FR-026). At `BOOKINGS` that is Confirm, Decline, Reschedule, Request reschedule, Cancel, Add guests, Change location, Mark no-show, with no event-type or availability actions (US3 scenario 3).
- [ ] T072 [US3] Create the decline dialog with a required reason field in `apps/web/modules/assistant-inbox/` (FR-029).
- [ ] T073 [US3] Add "Assistant Inbox" to the sidebar for users with at least one active delegation (FR-023). Locate the existing sidebar navigation first.
- [ ] T074 [US3] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

**Checkpoint**: All P1 stories are done. The beta can open with US1 to US3, plus US5 and US6 from the plan's beta constraint.

---

## Phase 6: User Story 4 - Assistant acts as the principal within the granted level (Priority: P2)

**PR 3 in plan.md (enforce access levels and acting as).**

**Goal**: "Act as" a principal shows a banner on every page. Pages outside the level are hidden and redirect when opened by URL. Access is enforced on the server for every request.

**Independent Test**: Delegate at "Bookings & availability". Act as the principal. Availability pages work, event-type pages are hidden and redirect when opened by URL, and Settings → Assistants is unreachable (spec.md US4 Independent Test).

### Tests for User Story 4

- [ ] T075 [P] [US4] Unit tests `packages/trpc/server/middlewares/assistantAccessLevel.test.ts`: unmapped procedures are denied while acting (FR-016), a procedure above the granted level is refused (SC-004), and `assistants.*` is refused while acting (FR-020).
- [ ] T076 [P] [US4] Integration test `packages/features/assistant-access/tests/ActingAsService.integration-test.ts`: act-as with no delegation is refused (FR-034, SC-004), removal takes effect on the next request (SC-005), and a level lowered mid-session is applied on the next request (Edge Cases).
- [ ] T077 [P] [US4] Test that a ciphertext copied to another row fails to decrypt (plan Security Review Item 6, research R5). Place it in `packages/features/assistant-access/tests/keyringAad.test.ts`.

### Implementation for User Story 4

- [ ] T078 [US4] Create `packages/features/assistant-access/services/ActingAsService.ts` with `actAs` and `stopActingAs`. `actAs` checks for an ACTIVE delegation (FR-034) and sets the session claim `actingAsUserId` (T021). `stopActingAs` clears it (FR-030).
- [ ] T079 [US4] Add per-request resolution to `ActingAsService.ts`. On every request where `actingAsUserId` is set, reload the delegation for `(principal = actingAsUserId, assistant = actualUser)` and require `status = ACTIVE` (research R6, SC-005). No cache. Update `AssistantDelegation.lastActivityAt` (FR-054). If the delegation is gone, return the user to their own account with a one-time notice (Edge Cases).
- [ ] T080 [US4] Create the tRPC middleware `packages/trpc/server/middlewares/assistantAccessLevel.ts`. When `effectiveUser !== actualUser`, look up the procedure path in `ASSISTANT_ACCESS_PROCEDURE_LEVELS` (T015), deny unmapped paths, check the level with `AccessLevelPolicy`, and refuse `assistants.*` (FR-016, FR-020). Wire it into the procedure chain.
- [ ] T081 [US4] Create the handlers `packages/trpc/server/routers/viewer/assistants/actAs.handler.ts` and `stopActingAs.handler.ts` with schemas. `actAs` accepts `principalId` or `delegationId`. Register them in `_router.tsx`.
- [ ] T082 [US4] Add page-level checks in `page.tsx` for `/availability/*` (level `BOOKINGS_AND_AVAILABILITY` when acting), `/event-types/*` (level `FULL_CALENDAR_MANAGEMENT` when acting), and `/settings/assistants` (never while acting). Each redirects to `/bookings/upcoming` (FR-032, contracts "Pages"). Never put these checks in `layout.tsx`.
- [ ] T083 [US4] Filter the sidebar while acting so it shows only pages the level allows (FR-032). Locate the sidebar component and add the filter.
- [ ] T084 [US4] Create the acting banner `apps/web/modules/assistant-access/acting-as-banner.tsx`. It shows "Acting as <principal> · <level> · Switch back" on every page (FR-030).
- [ ] T085 [US4] Add an "Act as" entry to the avatar menu listing ACTIVE delegations (`listAsAssistant`, T063). Locate the avatar menu component first.
- [ ] T086 [US4] Implement the one-time notice for removal while acting. Store it as a one-time session flash value and show it on the next page (contracts "Acting as").
- [ ] T087 [US4] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

**Checkpoint**: The server enforces levels for every request. US4 Independent Test passes.

---

## Phase 7: User Story 5 - Request notifications arrive in the team chat with Accept and Decline (Priority: P2)

**PR 6 in plan.md (chat notifications). Depends on Phase 5. Security review must close before this merges (plan Security Review Item 1).**

**Goal**: An assistant configures a team-chat webhook per principal. Booking requests, cancellations and reschedules are posted, with Accept and Decline links that work without sign-in.

**Independent Test**: Configure a channel URL, use "Send a sample message" to see the HTTP status and body, then trigger a booking request and confirm the message and its Accept link (spec.md US5 Independent Test).

### Tests for User Story 5

- [ ] T088 [P] [US5] Unit tests `packages/features/assistant-access/tests/ChatDestinationPolicy.test.ts`: cloud metadata blocked, link-local `169.254.0.0/16` blocked, non-HTTP(S) schemes blocked, RFC1918 and loopback allowed (FR-044), every redirect hop re-checked (FR-045), DNS-resolved addresses checked (plan Security Review Item 1).
- [ ] T089 [P] [US5] Unit tests for formatters `packages/features/assistant-access/tests/ChatFormatters.test.ts`: one envelope per channel kind matching contracts/join-route-and-chat-message.md, and the stale-request rule drops Accept and Decline for non-PENDING bookings (Edge Cases).
- [ ] T090 [P] [US5] Unit tests for `ChatDeliveryService` in `packages/features/assistant-access/tests/ChatDeliveryService.test.ts`: 2xx success; 307 and 308 keep the POST body; 301, 302 and 303 re-send POST (research R10); 408, 429, 5xx, timeouts and network errors retried; other 4xx permanent (contracts "Delivery rules"); response truncated to 500 characters with the URL removed (`AssistantChatDeliveryRecord.responseSnippet`).

### Implementation for User Story 5

- [ ] T091 [US5] Create `packages/features/assistant-access/lib/chat/ChatDestinationPolicy.ts`. Allow only `http:` and `https:`. Always block cloud metadata (`isCloudMetadataEndpoint` from `packages/lib/ssrfProtection.ts`) and link-local ranges. Allow RFC1918 and loopback (FR-044). Resolve the hostname and check every address before connecting (DNS rebinding). Do not modify `packages/lib/ssrfProtection.ts` (plan Complexity Tracking).
- [ ] T092 [P] [US5] Create `packages/features/assistant-access/lib/chat/ChatMessageContent.ts`. It builds the logical content in contracts/join-route-and-chat-message.md (principal name, event type, start in the principal's time zone via the existing time-zone helper, attendee, answers marked for notifications, the four links). It drops Accept and Decline unless the booking is `PENDING` (stale-request rule).
- [ ] T093 [P] [US5] Create `packages/features/assistant-access/lib/chat/ChatFormatters.ts` with one formatter per `AssistantChatChannelKind` value (SLACK, GOOGLE_CHAT, MICROSOFT_TEAMS, MATTERMOST, ROCKET_CHAT, ZULIP, GENERIC_JSON), using the envelopes in the contracts table. Every envelope includes a plain-text fallback with the same links (contracts "Channel envelopes").
- [ ] T094 [US5] Create `packages/features/assistant-access/lib/chat/ChatDeliveryService.ts`. It does one HTTP POST with a 10-second timeout, follows redirects manually (up to five hops, with `redirect: "manual"`, re-checking each `Location` with T091), classifies results as in T090, and records each attempt through the repository from T025 (`AssistantChatDeliveryRecord.attempt`, `result`, `httpStatus`, `latencyMs`). Log only status and latency, never the URL or response body (plan Security Review Item 3).
- [ ] T095 [US5] Create the Tasker types in `packages/features/assistant-access/lib/tasker/types.ts`, including the payload type and the `ITasker` interface.
- [ ] T096 [US5] Create `packages/features/assistant-access/lib/tasker/trigger/config.ts` (queue `assistant-chat`, `concurrencyLimit: 20`, `maxAttempts: 3`, `factor: 4`, `minTimeoutInMs: 120000`, `randomize: false`, machine `small-2x`, plus an `outOfMemory` retry). Follow `packages/features/calendars/lib/tasker/trigger/config.ts` (research R11).
- [ ] T097 [P] [US5] Create `packages/features/assistant-access/lib/tasker/trigger/schema.ts` (Zod payload) and `packages/features/assistant-access/lib/tasker/trigger/chat-delivery.ts` (`schemaTask` with a dynamic import of the DI container inside `run`, per patterns-trigger-dev.md).
- [ ] T098 [US5] Create `packages/features/assistant-access/lib/tasker/AssistantChatTaskService.ts` (shared by async and sync), `AssistantChatTriggerTasker.ts` (calls `.trigger()`), `AssistantChatSyncTasker.ts` (one attempt inline, research R11) and `AssistantChatTasker.ts` (dispatch by `ENABLE_ASYNC_TASKER`).
- [ ] T099 [US5] Hook the booking events into `AssistantChatTasker`. Dispatch for new request, cancellation and reschedule. Filter by `AssistantDelegation.status = ACTIVE` (FR-035) and the per-event flags `notifyNewRequest`, `notifyCancellation`, `notifyReschedule` on `AssistantNotificationSetting` (FR-046). Locate the existing "New booking request" email trigger and reuse its event point. Skip everything when the flag is off (Edge Cases).
- [ ] T100 [US5] Create the notification settings handlers under `packages/trpc/server/routers/viewer/assistants/`: `notificationSettingsGet` (returns `webhookHint`, never the full URL, FR-042) and `notificationSettingsUpdate`. The update encrypts `webhookUrl` with `encryptSecret` (AAD = setting id + `"webhook"`, research R5). Only the assistant who configured it may update (`AssistantNotificationSetting` rules). Require `channelKind` when `webhookUrl` is set (`AssistantNotificationSetting.webhookEncrypted`).
- [ ] T101 [US5] Create the `sendSample` handler. It posts a sample synchronously with `eventKind = SAMPLE` and returns `httpStatus`, `latencyMs`, and the truncated `responseSnippet` (FR-043). Errors are shown in the dialog. Record the attempt with `result = SAMPLE`.
- [ ] T102 [US5] Create the `deliveries.list` handler with `limit` (max 50) and cursor, per contracts "Assistant management".
- [ ] T103 [US5] Create the notification settings UI under `apps/web/modules/assistants/`: channel kind select, webhook URL field (never shown again in full), per-event toggles, the "Send a sample message" button with a dialog that shows the status and response body, and the delivery history list (FR-043, FR-049).
- [ ] T104 [US5] Create the Accept and Decline links for chat. They reuse the existing "New booking request" token, expiry and single-use rules (spec Assumptions, FR-048). Confirm that these links work when the user is not signed in, the same as the principal's own email link. No new credential type.
- [ ] T105 [US5] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Chat delivery works with retries and recorded results. A failure does not notify the principal (spec Assumptions).

---

## Phase 8: User Story 6 - Principal removes an assistant or assistant leaves (Priority: P2)

**PR 5 in plan.md (remove, leave and revocation). Depends on Phase 6.**

**Goal**: Removal and leave end access on the next request, stop chat and digest, and email both parties.

**Independent Test**: Remove an assistant during an open acting-as session. Their next request is refused, the principal disappears from their inbox and Act-as menu, and chat and digest stop (spec.md US6 Independent Test).

### Tests for User Story 6

- [ ] T106 [P] [US6] Integration test `packages/features/assistant-access/tests/DelegationService.remove.integration-test.ts`: remove sets `REVOKED` and `revokedAt`, next request refused (SC-005), chat dispatch stops (FR-035), and both emails are queued (FR-037).
- [ ] T107 [P] [US6] Integration test for leave and for account deletion or lock cascade (FR-038), in `packages/features/assistant-access/tests/DelegationService.leave.integration-test.ts`.

### Implementation for User Story 6

- [ ] T108 [US6] Add `remove` to `DelegationService.ts`. Only `ACTIVE` rows can be removed. Set `REVOKED` and `revokedAt`. Return the same shape whether or not the assistant has other delegations (contracts "Principal management").
- [ ] T109 [US6] Add `leave` to `DelegationService.ts`. The assistant leaves an `ACTIVE` delegation. Set `LEFT` and `endedAt` (data-model.md state transitions).
- [ ] T110 [P] [US6] Create the removal email template `packages/emails/templates/assistant-removed-email.ts` (to the assistant, FR-037) and the leave email template `packages/emails/templates/assistant-left-email.ts` (to the principal, FR-036).
- [ ] T111 [US6] Wire the removal and leave emails in `DelegationService.ts` (FR-037).
- [ ] T112 [US6] Create the `remove` and `leave` handlers and schemas under `packages/trpc/server/routers/viewer/assistants/`. `remove` is principal-only; `leave` is assistant-only.
- [ ] T113 [US6] Add the account-deletion and lock cascade (FR-038). Locate the existing user deletion and lock handlers. On either, set matching ACTIVE and PENDING delegations to `LEFT` with `endedAt` set (`AssistantDelegation.endedAt`). Foreign-key cascade covers deletion only, so the lock path needs an explicit update.
- [ ] T114 [US6] Add a "Remove" action on the principal's assistant list and a "People I assist" section with "Leave" for the assistant, under `apps/web/modules/assistants/`.
- [ ] T115 [US6] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Revocation is effective on the next request, and both parties are emailed.

---

## Phase 9: User Story 7 - Principal reviews assistant activity (Priority: P3)

**PR 7 in plan.md (activity view). Depends on Phase 5.**

**Goal**: The principal sees each assistant's level, label, "assistant since" date, last activity, and the last 90 days of booking-history entries made by or through that assistant.

**Independent Test**: The assistant confirms a booking and acts as the principal. Both entries appear in the principal's activity view with the assistant named (spec.md US7 Independent Test).

### Tests for User Story 7

- [ ] T116 [P] [US7] Unit tests `packages/features/assistant-access/tests/ActivityService.test.ts`: entries older than 90 days are excluded (US7 scenario 3), an inbox entry names the assistant as actor, and an acting-as entry shows the principal as actor with `byAssistant: true`.

### Implementation for User Story 7

- [ ] T117 [US7] Update `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts` so that when the impersonator is a delegated assistant, the display reads "by <name> (assistant)" (FR-053, research R9). Reuse `enrichImpersonator`.
- [ ] T118 [US7] Create `packages/features/assistant-access/services/ActivityService.ts`. Load the principal's booking UIDs (indexed by `Booking.userId`), then `BookingAudit` rows with `bookingUid IN (...)` and `timestamp >= now - 90 days`. Keep rows where the actor is the assistant or `context.assistantDelegationId` matches (data-model.md "Activity query shape", FR-054).
- [ ] T119 [US7] Create the `activity` handler and schema under `packages/trpc/server/routers/viewer/assistants/` (contracts "Principal management").
- [ ] T120 [US7] Create the activity panel under `apps/web/modules/assistants/`, showing level, label, "assistant since", last activity (`AssistantDelegation.lastActivityAt`), and the entries.
- [ ] T121 [US7] Create the page `apps/web/app/(use-page-wrapper)/assistant/activity/page.tsx`. Check the principal's permissions in `page.tsx`, per plan.md Project Structure. Add a link to it from Settings → Assistants.
- [ ] T122 [US7] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

---

## Phase 10: User Story 8 - Assistant receives a daily digest (Priority: P3)

**PR 8 in plan.md (digest and calendar tab). Depends on Phase 5.**

**Goal**: One digest email per principal at 07:00 in the assistant's time zone, only when there is something to report, and never twice in one day.

**Independent Test**: Enable the digest, advance the clock to 07:00 in the assistant's time zone, and confirm one digest per principal with the expected entries (spec.md US8 Independent Test).

### Tests for User Story 8

- [ ] T123 [P] [US8] Unit tests `packages/features/assistant-access/tests/DigestService.test.ts`: sent at 07:00 local (FR-050), not sent when disabled, not sent when empty (spec Assumptions), not sent twice on the same local date (`AssistantNotificationSetting.digestLastSentOn`, research R12).

### Implementation for User Story 8

- [ ] T124 [US8] Create `packages/features/assistant-access/services/DigestService.ts`. Select settings with `digestEnabled = true` and ACTIVE delegations where the assistant's local hour is 07 and `digestLastSentOn` is not today's local date (`AssistantNotificationSetting.digestLastSentOn`, `@db.Date`). Use native `Date` and `date-fns`, not Day.js, for this math (performance-dayjs-usage.md). Build upcoming bookings and open requests per principal, and send one email per principal if the list is not empty.
- [ ] T125 [P] [US8] Create the digest email template `packages/emails/templates/assistant-digest-email.ts`.
- [ ] T126 [US8] Create `packages/features/assistant-access/lib/tasker/trigger/digest.ts` as a `schedules.task` with cron `0 * * * *` and timezone `UTC`, using the same config file as T096 (plan Project Structure, research R12).
- [ ] T127 [US8] Set `digestLastSentOn` in the same update that records the send, so a retried run does not send twice (research R12).
- [ ] T128 [US8] Add the digest toggle to the per-principal notification settings UI (T103). It uses `notificationSettingsUpdate` (T100).
- [ ] T129 [US8] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

---

## Phase 11: User Story 9 - Calendar tab shows when the principal is free (Priority: P3)

**PR 8 in plan.md. Depends on Phase 5.**

**Goal**: Each principal in the inbox has a Calendar tab with the principal's week as busy and free time, in the same view as the principal's Troubleshooter. Event titles, descriptions, locations and attendees are never sent to the assistant.

**Independent Test**: Compare the assistant's Calendar tab for a principal with the principal's own Troubleshooter week view. Busy blocks show times only (spec.md US9 Independent Test).

### Tests for User Story 9

- [ ] T130 [P] [US9] Unit test `packages/features/assistant-access/tests/CalendarTabService.test.ts`: the projection keeps only `start`, `end` and a busy flag, and drops title, description, location and attendees (FR-022, SC-009).

### Implementation for User Story 9

- [ ] T131 [US9] Create `packages/features/assistant-access/services/CalendarTabService.ts`. Read the troubleshooter's week data from the source confirmed in T002, then apply the projection at the service boundary so the client never receives removed fields (research R13).
- [ ] T132 [US9] Create the calendar-week handler and schema under `packages/trpc/server/routers/viewer/assistants/`.
- [ ] T133 [US9] Add a Calendar tab per principal in the inbox (`apps/web/modules/assistant-inbox/`). Reuse the troubleshooter's week view component (FR-056).
- [ ] T134 [US9] Add the UI strings for this story to `packages/i18n/locales/en/common.json`.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Operations, retention, security checks, and final validation.

- [ ] T135 Add operator logging for invitation, join, switch-into-principal, revoke, leave and notification delivery (status code and latency) (FR-055). Make sure tokens, join codes, webhook URLs and response bodies are not logged (plan Security Review Item 3).
- [ ] T136 Add a scheduled task that deletes `AssistantChatDeliveryRecord` rows older than 90 days (research R12 retention, data-model.md "Retention"). Place it in `packages/features/assistant-access/lib/tasker/trigger/`.
- [ ] T137 Verify that the join route and any analytics do not record the token path segment (contracts join route "Headers").
- [ ] T138 Verify that no query selects `credential.key` and that no response returns it (CLAUDE.md "Don't"). Search the feature's changed files.
- [ ] T139 Verify that no `as any`, no barrel imports, and no `include` are in the changed files (CLAUDE.md "Don't" and "Do").
- [ ] T140 Run `yarn prisma generate` and `cd packages/trpc && yarn build` after the schema and router changes (`agents/rules/ci-git-workflow.md`).
- [ ] T141 Run `yarn type-check:ci --force` and fix all errors before the tests (`agents/rules/ci-type-check-first.md`).
- [ ] T142 Run `yarn biome check --write .` on the changed files.
- [ ] T143 Run `TZ=UTC yarn vitest run packages/features/assistant-access` and `TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistants`.
- [ ] T144 Walk through the quickstart checks in quickstart.md sections 3 to 11 and record the outcome in the PR descriptions.
- [ ] T145 Close the security review items in plan.md ("Security Review Items" 1 to 6) or record each one as explicitly accepted by a maintainer, before the chat and access-enforcement PRs merge.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 to T004 gate the design choices in T019, T046, T047, T093 and T131.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story. T007 to T013 need the maintainer's approval of the schema change before merge.
- **User Stories (Phase 3 to 11)**: Depend on Foundational. P1 stories (US1 to US3) first, then P2 (US4 to US6), then P3 (US7 to US9).
- **Polish (Phase 12)**: Depends on the stories being built.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on other stories.
- **US2 (P1)**: Starts after US1 (it needs the invitation rows and the accept path).
- **US3 (P1)**: Starts after Phase 2. It needs active delegations to exist (US1) for end-to-end testing. Its level checks use `AccessLevelPolicy` (T014) directly, so it does not need the acting-as middleware from US4.
- **US4 (P2)**: Starts after US1. Uses the session claim (T021) and the tRPC context (T020).
- **US5 (P2)**: Starts after US3. Accept and Decline links depend on the existing booking flow and the inbox.
- **US6 (P2)**: Starts after US4 (removal while acting, T086).
- **US7 (P3)**: Starts after US3 (needs inbox audit entries).
- **US8 (P3)**: Starts after US3 (digest uses delegations and bookings).
- **US9 (P3)**: Starts after US3 (lives in the inbox).

**Ordering note**: plan.md's PR sequence puts the inbox (PR 4) after acting-as (PR 3). This task list lets US3 start before US4, because the inbox enforces levels in `InboxService` and `InboxActionService`, not in the acting-as middleware. Either order works. Merging US3 first lets the P1 stories ship without waiting for the middleware. The maintainers may still prefer the plan's order.

### Within Each User Story

- Tests (where included) are written first and must fail before implementation.
- Repositories before services. Services before handlers. Handlers before UI.
- Emails and translations can run in parallel with services.

### Parallel Opportunities

- Setup: T005 and T006.
- Foundational: T014, T015, T016 (pure code, separate files); T023, T024, T025 (separate repository files).
- US1: T028 and T029 (test file split is optional); T033 and T034 (two email templates).
- US2: T052 and T053 (separate handler files).
- US5: T092, T093 (separate files); T097 (separate trigger files).
- US6: T110 (two email templates).
- Across stories: once Phase 2 is done, US1, US3 and US4 can be worked in parallel by different people, then US5 and US6, then US7 to US9.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together (different test scenarios):
Task: "Unit tests for invite rules in packages/features/assistant-access/tests/DelegationService.test.ts"
Task: "Unit tests for accept rules in the same file"

# Email templates for US1 together:
Task: "Create packages/emails/templates/assistant-invitation-email.ts"
Task: "Create packages/emails/templates/assistant-now-assistant-email.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001 to T006).
2. Complete Phase 2: Foundational (T007 to T027). This is the blocking step, and the schema change needs approval.
3. Complete Phase 3: User Story 1 (T028 to T044a).
4. **STOP and VALIDATE**: Run the US1 Independent Test and the quickstart section 3 checks.

### Beta Scope (per plan.md "Beta constraint")

1. MVP above, then US2 and US3 (all P1 stories).
2. Then US4, US5 and US6 (P2 stories). US5 requires the security review (T145) before it merges.
3. P3 stories (US7, US8, US9) can follow beta.

### Incremental Delivery

Each phase is a checkpoint. Stop after any checkpoint and validate that story independently.

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task.
- [Story] labels map each task to its user story for traceability.
- Every constrained field in data-model.md has at least one implementing task that cites it: `AssistantDelegation.label` (T008, T036), `AssistantDelegation.inviteTokenHash` (T008, T016, T030), `AssistantDelegation.joinCodeLookupHash` (T012, T046, T048), `AssistantDelegation.joinCodeEncrypted` (T046), `AssistantDelegation.expiresAt` (T031, T051), `AssistantDelegation.status` and `principalId`/`assistantId` (T012, T023, T060), `AssistantNotificationSetting.digestLastSentOn` (T124, T127), `AssistantNotificationSetting.webhookEncrypted` and `channelKind` (T012, T100), `AssistantChatDeliveryRecord.attempt` and `responseSnippet` (T010, T090, T094).
- **Decisions recorded in this file** (the spec and plan left these open):
  1. Cancelling a pending invitation sets `REVOKED` and keeps the row (T050). The plan allowed either option.
  2. Tests are included because plan.md and SC-004 require them, though the spec does not ask for TDD.
  3. Chat retry schedule follows research R11 (three attempts about 0, 2 and 10 minutes). The sync fallback makes one attempt only.
  4. Redirects 301, 302 and 303 are re-sent as POST (research R10 planner decision). Confirm against each chat product before GA.
  5. Delivery records are kept for 90 days and then pruned (T136).
- **Blocking items for merge** (not implementation tasks): maintainer approval of the `schema.prisma` change (plan Open Item 1), approval of the multi-package change (plan Open Item 2), review of the private-destination policy (plan Open Item 3, T091), and the decision on whether to ratify the constitution (plan Open Item 4).
- Avoid vague tasks, same-file conflicts, and cross-story dependencies that break independence.
