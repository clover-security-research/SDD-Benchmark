---

description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (trpc-assistant-access.md, http-endpoints.md, chat-webhook.md), quickstart.md

**Tests**: The spec does not request TDD, but plan.md ("Testing") and `agents/rules/testing-coverage-requirements.md` require unit tests per service/renderer/policy, integration tests for repositories and concurrency, and an opt-in E2E. Test tasks are included and sit next to the code they cover; they are not required to be written first.

**Organization**: Tasks are grouped by user story. Priorities: US1 P1, US2 P1, US3 P2, US4 P2, US5 P2, US6 P3, US7 P3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US7, maps to spec.md
- Cite `data-model.md` and `Entity.field` for constrained fields; do not re-copy constraints.

## Path Conventions

Monorepo (see plan.md "Source Code"). `F` = `packages/features/assistant-access`, `T` = `packages/trpc/server/routers/viewer/assistantAccess`, `W` = `apps/web`.

**Repository rules that apply to every task**: Prisma `select` only (never `include`), Prisma only in `*Repository.ts`, services throw `ErrorWithCode`, DI via moduleLoader, no barrel imports, no `as any`, every UI/email string is a key in `packages/i18n/locales/en/common.json`, no `@calcom/trpc` import under `packages/features`.

## PR slice map (plan.md "PR slicing")

PR1 = Phase 1+2 schema part (T001–T009) · PR2 = rest of Phase 2 + US1 + US5 + US7 membership · PR3 = US3 · PR4 = US2 + US6 · PR5 = US4 chat · PR6 = digest + admin + metrics.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Flag and scaffolding. **Schema change needs human sign-off before merge (research.md D4).**

- [ ] T001 Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts`
- [ ] T002 [P] Create DI token file `packages/features/assistant-access/di/tokens.ts` (`ASSISTANT_ACCESS_DI_TOKENS` with service/repository and `_MODULE` symbols) and merge it into `packages/features/di/tokens.ts`
- [ ] T003 [P] Create `packages/features/assistant-access/lib/logger.ts` exporting a sub-logger with prefix `assistant-access` (FR-043, research.md D14)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories, access resolution and the policy primitives every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T004 Add enums `AssistantDelegationStatus`, `AssistantAccessLevel`, `AssistantChatKind`, `AssistantChatActionType` and models `AssistantDelegation`, `AssistantJoinAttempt`, `AssistantChatActionToken`, `AssistantAccessSettings` to `packages/prisma/schema.prisma`, exactly per `data-model.md` (all fields, defaults, relations with `onDelete: Cascade`, indexes). Add reverse relations on `User`. Run `yarn prisma generate`.
- [ ] T005 Create migration `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` (generate with `yarn prisma migrate dev --create-only --name add_assistant_access`), then hand-append the raw SQL Prisma cannot express: partial unique index on `AssistantDelegation.joinCode` where `status = 'PENDING'` (data-model.md `AssistantDelegation.joinCode`), partial unique index on `(principalId, assistantId)` where `status = 'ACTIVE'`, and `CHECK ("principalId" <> "assistantId")`; insert the singleton `AssistantAccessSettings` row `id = 1` with its defaults
- [ ] T006 Create migration `packages/prisma/migrations/<timestamp>_seed_assistant_access_feature/migration.sql` inserting the `assistant-access` `Feature` row with `enabled = false`, type `OPERATIONAL`, following `agents/rules/data-prisma-feature-flags.md`
- [ ] T007 [P] Create `packages/lib/dto/AssistantDelegationDto.ts` (Zod schema + type; status/level/chat kind as string-literal unions per `data-dto-boundaries`; must omit `AssistantDelegation.linkTokenHash`, `AssistantDelegation.chatUrlEncrypted`; may expose `AssistantDelegation.chatUrlHint`)
- [ ] T008 [P] Create `packages/lib/dto/AssistantInboxRowDto.ts` (fields per `viewer.assistantAccess.inbox.list` rows in contracts/trpc-assistant-access.md)
- [ ] T009 [P] Create `packages/features/assistant-access/lib/levels.ts` with ordered level type, `minLevel(a, b)`, `levelAtLeast(actual, required)` (ordering from data-model.md `AssistantDelegation.accessLevel`) and `packages/features/assistant-access/lib/__tests__/levels.test.ts`
- [ ] T010 [P] Create `PrismaAssistantAccessSettingsRepository.ts` in `packages/features/assistant-access/repositories/` (`find`, `update` of the singleton row; fields per data-model.md `AssistantAccessSettings.maxAccessLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowInternalChatDestinations`)
- [ ] T011 Create `PrismaAssistantDelegationRepository.ts` in `packages/features/assistant-access/repositories/` with generic data-access methods only (`findById`, `findByLinkTokenHash`, `findActiveByPrincipalAndAssistant`, `findActiveByAssistantId`, `findByPrincipalId`, `countPendingAndActiveByPrincipalId`, `create`, `acceptPendingConditionally` returning affected row count for `status='PENDING' AND expiresAt > now()`, `updateStatus`, `updateAccessLevel`, `updateLabel`, `updatePreferences`, `touchLastActivity`). Selects must never include `AssistantDelegation.chatUrlEncrypted` except in one dedicated `findByIdIncludeChatUrl`; `AssistantDelegation.linkTokenHash` only in the token lookup
- [ ] T012 [P] Create DI modules and containers in `packages/features/assistant-access/di/` for the two repositories above (`*.module.ts`, `*.container.ts`) per `patterns-dependency-injection`
- [ ] T013 Create `AssistantAccessResolverService.ts` in `packages/features/assistant-access/services/`: `isFeatureEnabled()`, `getEffectiveDelegation(assistantId, principalId)` and `listEffectivePrincipals(assistantId)` returning `min(AssistantDelegation.accessLevel, AssistantAccessSettings.maxAccessLevel)` and none when the flag is off, status is not ACTIVE, or either user is locked/deleted (data-model.md "Derived"; FR-022, FR-042). Add DI module/container and unit tests in `__tests__/AssistantAccessResolverService.test.ts`
- [ ] T014 [P] Create tRPC helper `packages/trpc/server/routers/viewer/assistantAccess/assertFlagEnabled.ts` throwing `NOT_FOUND` when the `assistant-access` flag is off (contracts/trpc-assistant-access.md preamble)
- [ ] T015 [P] Integration test `packages/features/assistant-access/repositories/__tests__/PrismaAssistantDelegationRepository.integration-test.ts`: partial unique indexes, self-delegation CHECK, conditional accept allows exactly one of two concurrent calls

**Checkpoint**: Schema, repositories, resolver ready; user stories can begin.

---

## Phase 3: User Story 1 - Invite an assistant and join by link or code (Priority: P1) 🎯 MVP

**Goal**: Principal invites; assistant joins via link or 6-digit code; principal is emailed on acceptance.

**Independent Test**: Invite as a principal, accept once by link and once by code from a different account; confirm an active delegation and an email to the principal each time (quickstart scenario 1).

### Implementation for User Story 1

- [ ] T016 [P] [US1] Create `PrismaAssistantJoinAttemptRepository.ts` in `packages/features/assistant-access/repositories/` (`create`, `countFailuresByUserIdSince`, `countFailuresSince`, `deleteOlderThan`; fields `AssistantJoinAttempt.userId`, `AssistantJoinAttempt.kind`, `AssistantJoinAttempt.succeeded`, `AssistantJoinAttempt.createdAt` per data-model.md; never store the submitted code) plus DI module/container
- [ ] T017 [US1] Create `AssistantJoinRateLimitService.ts` in `packages/features/assistant-access/services/` implementing research.md D6 (≥5 failures per user / 15 min, ≥200 global / 15 min → generic throttle error without evaluating the code; layer `checkRateLimitAndThrowError` from `packages/lib/rateLimit.ts` when configured) with DI module/container and unit tests (incl. SC-006 style loop of 10,000 attempts against one pending invitation)
- [ ] T018 [US1] Create `AssistantDelegationService.ts` in `packages/features/assistant-access/services/` with `invite`, `resend`, `cancel`, `acceptByToken`, `acceptByCode`. Invite: email lower-cased into `AssistantDelegation.invitedEmail`, reject principal's own primary/secondary emails, level ≤ instance max, pending+active count < `AssistantAccessSettings.maxAssistantsPerPrincipal` (US7-3). Token: 32 random bytes base64url, store SHA-256 in `AssistantDelegation.linkTokenHash`. Code: `crypto.randomInt` 6 digits in `AssistantDelegation.joinCode`, retry on unique-index collision. `AssistantDelegation.expiresAt` = now+14d, reset on resend (new token and code). Accept: conditional update via repository (concurrent accepts → one winner), reject self-delegation, if the user already has an ACTIVE delegation from the principal mark the invitation REVOKED and return `alreadyJoined`, clear `AssistantDelegation.joinCode` when leaving PENDING, set expired rows to EXPIRED lazily; all failures use one non-revealing `ErrorWithCode` message (FR-005); `AssistantDelegation.label` length per data-model.md. Add DI module/container and unit tests
- [ ] T019 [P] [US1] Create email template `packages/emails/templates/assistant-invitation-email.ts` (link `/assistants/join/<token>`, join code, level, expiry) and add `sendAssistantInvitationEmail` to `packages/emails/email-manager.ts`; strings in `en/common.json`
- [ ] T020 [P] [US1] Create email template `packages/emails/templates/assistant-accepted-email.ts` (assistant name, account email, level — FR-008) and add `sendAssistantAcceptedEmail` to `packages/emails/email-manager.ts`
- [ ] T021 [US1] Wire emails into `AssistantDelegationService` via an injected email port (invite/resend → invitation email; accept → accepted email to principal) in `packages/features/assistant-access/services/AssistantDelegationService.ts`
- [ ] T022 [P] [US1] Create tRPC procedures `invite`, `resend`, `cancel`, `list` under `packages/trpc/server/routers/viewer/assistantAccess/delegations/` (`*.handler.ts` + `*.schema.ts`, shapes per contracts/trpc-assistant-access.md; `list` maps through `AssistantDelegationDto` and never returns link token or chat URL)
- [ ] T023 [P] [US1] Create tRPC procedures `acceptByToken`, `acceptByCode`, `listPrincipals` under `packages/trpc/server/routers/viewer/assistantAccess/membership/` (code input `/^\d{6}$/`; calls rate-limit service before the delegation service)
- [ ] T024 [US1] Create `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx` exposing `delegations` and `membership` sub-routers (every procedure calls `assertFlagEnabled`) and register it in the `viewer` router; rebuild with `cd packages/trpc && yarn build`
- [ ] T025 [P] [US1] Create join page `apps/web/app/(use-page-wrapper)/assistants/join/[token]/page.tsx`: signed-out → redirect to `/auth/login?callbackUrl=<this URL>`; signed-in → `acceptByToken`; render success, "already joined", or one generic invalid/expired message (contracts/http-endpoints.md)
- [ ] T026 [P] [US1] Create view components in `apps/web/modules/assistant-access/views/` and `apps/web/modules/assistant-access/components/`: `MyAssistantsView.tsx` (invite form with level + label, pending rows with join code, expiry, resend/cancel), `JoinWithCodeView.tsx`, and tRPC hooks in `apps/web/modules/assistant-access/hooks/`
- [ ] T027 [US1] Create page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` with tabs My assistants / People I assist / Join with a code; add the sidebar entry (hidden when the flag is off) in the existing settings navigation; show the note that pasted channels receive attendee details (spec Assumptions)
- [ ] T028 [P] [US1] Unit tests for the delegation tRPC handlers in `packages/trpc/server/routers/viewer/assistantAccess/__tests__/delegations.test.ts` (flag off → NOT_FOUND, own-email invite rejected, expired/used/cancelled link rejected, link never returned by `list`)

**Checkpoint**: US1 independently testable — invitation and joining work end to end.

---

## Phase 4: User Story 2 - Assistant Inbox (Priority: P1)

**Goal**: One combined inbox across principals with inline booking actions attributed to the assistant.

**Independent Test**: Assistant serving two principals confirms one request from each; verify booking state, attendee email wording and history entry (quickstart scenario 2). Requires delegations from US1.

### Implementation for User Story 2

- [ ] T029 [US2] Verify and extend `ActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` with `ASSISTANT_CHAT` (research.md open item; confirm no DB enum migration is needed) and ensure audit context supports `impersonatedBy` plus optional `via: "assistant-chat"` (data-model.md "Existing entities touched")
- [ ] T030 [US2] Create `AssistantInboxService.ts` in `packages/features/assistant-access/services/`: `list` in a single indexed query over the assistant's effective principals (group by principal with a `Map`, status filters needsAction/upcoming/today/cancelled/all, date range, cursor); `resolveOwnedBooking(assistantId, bookingUid)` returning the owner only when an effective delegation ≥ BOOKINGS exists, otherwise `NOT_FOUND`-equivalent `ErrorWithCode` identical to missing booking (D11, FR-014); add the booking lookup method (generic name, `select`) to the existing booking repository and DI module
- [ ] T031 [US2] Add action dispatch to `AssistantInboxService`: `confirm`, `decline`, `reschedule`, `requestReschedule`, `cancel`, `addGuests`, `changeLocation`, `markNoShow`, each calling the existing handler with a context whose `user` is the principal and audit context `impersonatedBy` = assistant uuid; map already-handled status to `CONFLICT` with current status (FR-012, FR-013, US2-5); throttled `touchLastActivity`; add a conditional update where the existing confirm/decline path is not atomic
- [ ] T032 [P] [US2] Add optional `onBehalfOf?: { assistantName: string; principalName: string }` to the calendar-event/email props and render the "… on behalf of …" wording only when set in `packages/emails/templates/attendee-scheduled-email.ts`, `attendee-declined-email.ts`, `attendee-cancelled-email.ts`, `attendee-rescheduled-email.ts`, `attendee-location-change-email.ts`, `attendee-add-guests-email.ts`; strings in `en/common.json` (D12; additive only)
- [ ] T033 [US2] Thread `onBehalfOf` from the inbox dispatch (T031) through the booking action handlers into the email-manager calls so attendee emails carry it
- [ ] T034 [P] [US2] Create tRPC `inbox` procedures (`list`, `confirm`, `decline`, `reschedule`, `requestReschedule`, `cancel`, `addGuests`, `changeLocation`, `markNoShow`) in `packages/trpc/server/routers/viewer/assistantAccess/inbox/` and register in `_router.tsx`
- [ ] T035 [P] [US2] Update `apps/web/modules/booking-audit/components/BookingHistory.tsx` to show "by <assistant name> (assistant)" when `impersonatedBy` is an assistant, and extend `BookingAuditViewerService` lookup if it cannot resolve that user
- [ ] T036 [P] [US2] Create inbox UI in `apps/web/modules/assistant-access/components/` (`InboxFilters.tsx` multi-select principal/status/date range defaulting to all + Needs action, `InboxRow.tsx` with principal name and avatar and inline actions, decline-reason dialog) and `apps/web/modules/assistant-access/views/AssistantInboxView.tsx`; hide Confirm/Decline for rows with `needsConfirmation = false`
- [ ] T037 [US2] Create page `apps/web/app/(use-page-wrapper)/assistant-inbox/page.tsx` (own session, ≥1 effective delegation, flag on) and add an "Assistant Inbox" item in `apps/web/modules/shell/` navigation shown only to users with an active delegation
- [ ] T038 [P] [US2] Unit tests `packages/features/assistant-access/services/__tests__/AssistantInboxService.test.ts`: unserved booking and guessed uid → NOT_FOUND with no change; removed delegation hides rows; double action → exactly one wins; no-confirm bookings offer no confirm
- [ ] T039 [P] [US2] Integration test for concurrent confirm by two assistants in `packages/features/assistant-access/services/__tests__/AssistantInboxService.integration-test.ts`

**Checkpoint**: US1 + US2 form the viable MVP.

---

## Phase 5: User Story 3 - Act as a principal within the granted level (Priority: P2)

**Goal**: Re-validated acting-as overlay with default-deny server enforcement, banner and filtered navigation.

**Independent Test**: At each of the three levels, act as a principal; only permitted sections work, forbidden URLs and procedures are refused, changes are attributed to the assistant (quickstart scenario 3).

### Implementation for User Story 3

- [ ] T040 [P] [US3] Extend `packages/types/next-auth.d.ts` with `token.actingAs?: { principalId: number }` and `session.user.actingAs?: { principal: { id, name, image }, level, delegationId }`
- [ ] T041 [US3] In `packages/features/auth/lib/next-auth-options.ts` handle the jwt `update` trigger for `actingAs`: only accept when the server verifies an effective delegation via the resolver (never trust the client value); clear on `switchBack`
- [ ] T042 [US3] In `packages/features/auth/lib/getServerSession.ts` add the overlay: when the token has `actingAs`, bypass the in-memory `CACHE`, re-read the delegation through the resolver (flag, level, instance max, both accounts), and return a principal-shaped session with `user.impersonatedBy` = assistant and `user.actingAs` set; otherwise drop the overlay and return the assistant's own session; no extra query when no `actingAs` claim (FR-021: ignore principal's admin role and any delegations of the principal — no chaining). Unit tests in `packages/features/auth/lib/__tests__/getServerSession.actingAs.test.ts` (removal, level lowered, flag off take effect next request)
- [ ] T043 [P] [US3] Create `packages/features/assistant-access/lib/policy/actingAsPolicy.ts`: map of procedure path → `BOOKINGS | AVAILABILITY | FULL | NEVER` implementing the "Acting-as policy table" in contracts/trpc-assistant-access.md, default-deny lookup `getRequiredLevel(path)`, plus route/action patterns for `/api/**`
- [ ] T044 [US3] Create `packages/trpc/server/middlewares/actingAsMiddleware.ts` applying the policy when `session.user.actingAs` is set (refuse unknown, `NEVER`, and above-level; also refuse the `NEVER` own-session procedures) and hook it into `isAuthed`; ensure `getUserSession` (`userFromSessionUtils.ts`) loads the principal without exposing credentials and strips admin role while acting
- [ ] T045 [US3] Router-coverage test `packages/trpc/server/middlewares/__tests__/actingAsPolicyCoverage.test.ts`: enumerate the root router and fail on any procedure not in the policy (use a `Set`, no nested scan); plus per-level allow/deny tests in `actingAsMiddleware.test.ts` (incl. `viewer.apiKeys.list` refused, admin principal gains nothing)
- [ ] T046 [P] [US3] Create tRPC `actingAs` procedures `switch` and `switchBack` in `packages/trpc/server/routers/viewer/assistantAccess/actingAs/` and register in `_router.tsx`
- [ ] T047 [US3] Create `apps/web/proxy.ts` acting-as shield: decode JWT, when `actingAs` is present redirect page paths outside the allowlist (bookings, availability, event-types and the inbox-free pages) to `/bookings/upcoming` (D3; no DB access)
- [ ] T048 [US3] Create `assertActingAsLevel(section)` helper in `apps/web/modules/assistant-access/lib/assertActingAsLevel.ts` (DB-backed check and redirect to `/bookings/upcoming`) and call it from each allowed section's `page.tsx` (bookings, availability, troubleshooter, holidays/travel/ooo, event-types, calendar conflict selection) — never from a `layout.tsx`; Settings → Assistants page also redirects when acting
- [ ] T049 [P] [US3] Create `ActingAsBanner.tsx` ("Acting as X · level · Switch back") and `ActAsMenu.tsx` in `apps/web/modules/assistant-access/components/`; mount banner on every page and menu in the avatar menu in `apps/web/modules/shell/`
- [ ] T050 [US3] Filter sidebar navigation in `apps/web/modules/shell/` by `session.user.actingAs.level` (hide sections above level and all Settings → Assistants; hide NEVER items)
- [ ] T051 [US3] Ensure booking/event-type/availability mutations performed while acting record principal as actor and assistant as impersonator in audit (FR-023): verify the audit context reads `session.user.impersonatedBy` in the existing booking and event-type paths; add the thin plumbing where missing
- [ ] T052 [P] [US3] Unit tests for the proxy shield in `apps/web/__tests__/proxy.actingAs.test.ts` and for `assertActingAsLevel`

**Checkpoint**: US3 works independently of the inbox.

---

## Phase 6: User Story 4 - Accept requests from team chat (Priority: P2)

**Goal**: Per-assistant chat webhooks in seven formats with SSRF-safe delivery, retries, sample message and one-click Accept/Decline.

**Independent Test**: Configure a receiver, create a booking request, verify one correctly shaped message, Accept without sign-in, and the sample dialog (quickstart scenario 4).

### Implementation for User Story 4

- [ ] T053 [P] [US4] Create `packages/features/assistant-access/lib/chat/destinationGuard.ts`: classify resolved addresses per contracts/chat-webhook.md "Destination rules" using `packages/lib/ssrfProtection.ts` helpers (loopback, unspecified, link-local, metadata, IPv4-mapped always refused; private/CGNAT/ULA only when `AssistantAccessSettings.allowInternalChatDestinations`) and unit tests
- [ ] T054 [US4] Create `packages/features/assistant-access/lib/chat/AssistantChatSender.ts` per research.md D7: http/https only, own DNS resolution, connect to the validated IP with original Host/SNI, ≤3 manual redirects each re-validated, 10 s timeout, 64 KB response cap; verify `undici` resolves from `packages/features`, else use Node `https.request` with custom `lookup` (new dependency needs sign-off). Unit tests incl. rebinding (second resolution differs), redirect to metadata IP, redirect loop, huge body, timeout
- [ ] T055 [P] [US4] Create `packages/features/assistant-access/lib/chat/sanitize.ts` (length caps, control-character stripping, mention/trigger neutralisation per contracts/chat-webhook.md "Inert-text rules") and unit tests
- [ ] T056 [P] [US4] Create renderers `slack.ts`, `googleChat.ts`, `msTeams.ts` in `packages/features/assistant-access/lib/chat/renderers/` with body shapes from contracts/chat-webhook.md; buttons/links only from server-built URLs; fuzz-style inert tests for each
- [ ] T057 [P] [US4] Create renderers `mattermost.ts`, `rocketChat.ts`, `zulip.ts`, `generic.ts` in the same folder, same rules and tests
- [ ] T058 [P] [US4] Create `PrismaAssistantChatActionTokenRepository.ts` in `packages/features/assistant-access/repositories/` (`create`, `findByTokenHash`, `consumeConditionally` setting `AssistantChatActionToken.usedAt` only when null and unexpired, returning affected count; fields `AssistantChatActionToken.tokenHash`, `AssistantChatActionToken.action`, `AssistantChatActionToken.expiresAt` per data-model.md) with DI module/container
- [ ] T059 [US4] Create `AssistantNotificationService.ts` in `packages/features/assistant-access/services/`: for NEW_REQUEST / CANCELLATION / RESCHEDULE, fan out one tasker payload per eligible assistant (effective delegation, matching `AssistantDelegation.notifyNewRequest` / `notifyCancellation` / `notifyReschedule`, channel configured), minting Accept/Decline tokens (32 random bytes, hash stored, `AssistantChatActionToken.expiresAt` per data-model.md) only for bookings needing confirmation; DI module/container and tests
- [ ] T060 [US4] Create tasker task `packages/features/tasker/tasks/assistantChatDelivery.ts` (register in `packages/features/tasker/tasks/index.ts`) plus payload schema in `packages/features/assistant-access/lib/tasker/`: decrypt `AssistantDelegation.chatUrlEncrypted` via `symmetricDecrypt`, render, send, 3 attempts with ~1/3/6 min backoff, log status/latency/delegationId/attempt without URL (FR-033, D8); skip when delegation no longer effective
- [ ] T061 [US4] Hook `AssistantNotificationService` into the booking created / requested / cancelled / rescheduled flows (existing booking event hooks under `packages/features/bookings/`), enqueue-only so booking creation never fails on chat errors
- [ ] T062 [US4] Create `AssistantChatActionService.ts` in `packages/features/assistant-access/services/`: `peek(token)` (read-only summary) and `consume(token)` (conditional single-use, requires ACTIVE effective delegation, flag on, booking still pending) calling the shared confirm/decline path with actor = principal, `impersonatedBy` = assistant and `ASSISTANT_CHAT` source / `via: "assistant-chat"`; all failures yield one generic message; DI module/container and tests
- [ ] T063 [P] [US4] Create page `apps/web/app/(use-page-wrapper)/assistant-access/chat-action/[token]/page.tsx` (GET shows booking summary and one confirm button; never mutates) and route `apps/web/app/api/assistant-access/chat-action/route.ts` (POST consumes token) per contracts/http-endpoints.md
- [ ] T064 [US4] Add notification preference procedures `getNotificationPrefs`, `updateNotificationPrefs`, `sendSample` to `packages/trpc/server/routers/viewer/assistantAccess/membership/`: store `AssistantDelegation.chatUrlEncrypted` via `symmetricEncrypt` and `AssistantDelegation.chatUrlHint` masked, never return the URL, `chatUrl` ≤ 2048 and http/https, fail-fast destination check at save, only the delegation's assistant may replace/clear; `sendSample` calls the sender inline with a fixed fake booking and returns `{status, body ≤ 2 KB, error?}`
- [ ] T065 [P] [US4] Create "People I assist" notification UI in `apps/web/modules/assistant-access/components/ChatPreferencesForm.tsx` (kind select, masked URL, notify toggles, digest toggle, "Send a sample message" dialog showing status and body) and mount it in the Settings → Assistants page from T027
- [ ] T066 [P] [US4] Integration tests with a local HTTP receiver in `packages/features/assistant-access/__tests__/chatDelivery.integration-test.ts`: one message per assistant, 500 → 3 attempts then logged failure, URL absent from logs, removed delegation stops delivery and invalidates tokens

**Checkpoint**: US4 independently testable.

---

## Phase 7: User Story 5 - Manage, review and revoke assistants (Priority: P2)

**Goal**: Principals change level/label, remove, review activity; assistants can leave; lifecycle events end access.

**Independent Test**: Remove an assistant mid-session in acting-as mode; next action is refused and inbox/menu entries vanish (quickstart scenario 5).

### Implementation for User Story 5

- [ ] T067 [US5] Add `updateLevel`, `updateLabel`, `remove`, `leave` to `AssistantDelegationService` (`updateLevel` ≤ instance max; `remove`/`leave` set REVOKED/LEFT and `revokedAt`; chat action tokens die via cascade/ACTIVE check) and tests
- [ ] T068 [P] [US5] Create email templates `packages/emails/templates/assistant-removed-email.ts` (removed and left variants) and `sendAssistantRemovedEmail` / `sendAssistantLeftEmail` in `packages/emails/email-manager.ts`; wire into the service (FR-025, FR-026)
- [ ] T069 [US5] Create `AssistantActivityService.ts` in `packages/features/assistant-access/services/`: last 90 days of `BookingAudit` rows where `context.impersonatedBy` or actor is one of the principal's assistants (data-model.md "Assistant activity"), cursor pagination, limit ≤ 50; add a generic query method to the existing audit repository
- [ ] T070 [P] [US5] Add tRPC procedures `updateLevel`, `updateLabel`, `remove`, `activity` under `packages/trpc/server/routers/viewer/assistantAccess/delegations/` and `leave` under `membership/`
- [ ] T071 [P] [US5] Extend `MyAssistantsView.tsx` with active assistant rows (level, label, since, last activity, change level, edit label, remove) and an Assistant activity list; add Leave to the "People I assist" tab
- [ ] T072 [US5] Handle account lock/delete: confirm FK cascade for delete (T004) and add a sweep in `AssistantDelegationService.sweep()` that sets REVOKED for delegations whose principal or assistant is locked (data-model.md "State transitions"); unit test
- [ ] T073 [P] [US5] Tests: duplicate active delegation prevented on second accept (US5-5), level change effective next request, remove ends acting-as session, in `packages/features/assistant-access/services/__tests__/AssistantDelegationService.lifecycle.test.ts`

**Checkpoint**: US5 complete.

---

## Phase 8: User Story 6 - Check a principal's free time (Priority: P3)

**Goal**: Per-principal Calendar tab with busy/free intervals only.

**Independent Test**: Principal with private external events; network response contains only `{start, end}` (quickstart scenario 6).

### Implementation for User Story 6

- [ ] T074 [US6] Create `AssistantBusyTimeService.ts` in `packages/features/assistant-access/services/`: resolve effective delegation, derive intervals from the principal's existing busy-time computation, return only `{start, end}` (titles/attendees dropped server-side, D13) with DI module/container and unit test asserting no extra fields
- [ ] T075 [US6] Add `principalBusyTimes` procedure to `packages/trpc/server/routers/viewer/assistantAccess/inbox/` and register in the policy as an own-session inbox procedure
- [ ] T076 [P] [US6] Create Calendar tab in `apps/web/modules/assistant-access/components/PrincipalCalendarTab.tsx` reusing `apps/web/modules/troubleshooter/*` fed by `principalBusyTimes`; mount in `AssistantInboxView.tsx`; unreachable once delegation is removed
- [ ] T077 [P] [US6] Test that a removed delegation gets `NOT_FOUND` and responses contain only intervals in `packages/features/assistant-access/services/__tests__/AssistantBusyTimeService.test.ts`

**Checkpoint**: US6 complete.

---

## Phase 9: User Story 7 - Instance admin controls rollout (Priority: P3)

**Goal**: Flag off by default; admin sets max level, max assistants, internal destinations; daily digest and housekeeping cron.

**Independent Test**: Toggle flag and limits; every surface appears/disappears and limits apply (quickstart scenario 7).

### Implementation for User Story 7

- [ ] T078 [P] [US7] Add `getSettings` / `updateSettings` procedures under `packages/trpc/server/routers/viewer/assistantAccess/admin/` (instance admin only; fields `AssistantAccessSettings.maxAccessLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowInternalChatDestinations`; invalid values rejected by Zod using the data-model.md constraints) and register in `_router.tsx`
- [ ] T079 [P] [US7] Create admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` and `apps/web/modules/assistant-access/views/AssistantAccessAdminView.tsx`; add admin nav entry
- [ ] T080 [US7] Verify flag-off behaviour end to end: nav items, pages, join page, Act-as menu, notification fan-out and chat-action route all short-circuit, and acting-as ends on the next request; add tests in `packages/features/assistant-access/services/__tests__/flagOff.test.ts`
- [ ] T081 [P] [US7] Create `AssistantDigestService.ts` in `packages/features/assistant-access/services/`: select assistants with `AssistantDelegation.digestEnabled` whose local hour is 07 and `AssistantDelegation.lastDigestOn` is not today, group items by principal, send nothing when empty, update `lastDigestOn`; DI module/container and tests across time zones
- [ ] T082 [P] [US7] Create email template `packages/emails/templates/assistant-digest-email.ts` and `sendAssistantDigestEmail` in `packages/emails/email-manager.ts`
- [ ] T083 [US7] Create cron route `apps/web/app/api/cron/assistant-digest/route.ts` (existing cron-secret pattern from sibling routes): send digests, mark stale PENDING invitations EXPIRED, run the lock sweep (T072), prune `AssistantJoinAttempt` older than 24 h
- [ ] T084 [P] [US7] Add `assistant-access` cron schedule entry alongside other cron definitions (check `vercel.json`/cron docs in the repo) to run hourly

**Checkpoint**: All stories complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T085 [P] Add structured log events (`event`, `delegationId`, `via`, latency) for invite, join, switch, revoke, delivery in all services under `packages/features/assistant-access/services/` so the FR-043 metrics are measurable; never log tokens, join codes, or chat URLs
- [ ] T086 [P] Collect all UI and email strings into `packages/i18n/locales/en/common.json` and audit for hard-coded strings in `apps/web/modules/assistant-access/`
- [ ] T087 [P] Playwright E2E `apps/web/playwright/assistant-access.e2e.ts` for invite → join (link) → inbox confirm → act-as (opt-in via `ready-for-e2e`)
- [ ] T088 Security review pass: SC-003 attempts (unserved booking uid, direct URLs, direct tRPC calls for each level), SC-006 code guessing, SC-010 destinations; confirm no `credential.key` or chat URL in any response
- [ ] T089 Run `yarn prisma generate`, `cd packages/trpc && yarn build`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/assistant-access packages/trpc/server/routers/viewer/assistantAccess`
- [ ] T090 Execute every scenario in `specs/001-assistant-access/quickstart.md` and fix gaps

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks everything) → user stories → **Polish (10)**
- **US1** (after Phase 2) — MVP base.
- **US2** depends on US1 (needs delegations; practical test needs invite/join).
- **US3** depends on Phase 2 and the resolver; independent of US2. Needs US1 only to create test delegations.
- **US4** depends on US1; uses the `ASSISTANT_CHAT` source from T029 (US2) and `onBehalfOf` is not required.
- **US5** depends on US1 (extends service and views); T069 needs audit attribution from US2/US3.
- **US6** depends on US2 (inbox page) and US1.
- **US7**: admin settings are read from Phase 2 with defaults, so US7 can start any time after Phase 2; digest (T081–T084) depends on US1.

### Within Each Story

Repositories → services → emails → tRPC → pages/UI. Tests accompany the code they cover.

### Parallel Opportunities

- Phase 1: T002, T003 parallel. Phase 2: T007–T010, T012, T014, T015 parallel after T004.
- US1: T019/T020, T022/T023, T025/T026 parallel.
- US3 and US4 can proceed in parallel after US1 (different packages).
- US4 renderers T056/T057, T053, T055, T058 parallel.
- Polish T085–T087 parallel.

### Parallel Example: User Story 4

```bash
Task: "Create destinationGuard.ts in packages/features/assistant-access/lib/chat/"   # T053
Task: "Create sanitize.ts in packages/features/assistant-access/lib/chat/"           # T055
Task: "Create slack/googleChat/msTeams renderers"                                    # T056
Task: "Create mattermost/rocketChat/zulip/generic renderers"                         # T057
Task: "Create PrismaAssistantChatActionTokenRepository.ts"                           # T058
```

---

## Implementation Strategy

### MVP First

1. Phase 1 + 2 (schema PR needs sign-off), 2. US1, 3. US2, then **stop and validate** quickstart scenarios 1–2. Flag stays off in production until validated.

### Incremental Delivery

US3 (acting-as) → US4 (chat) → US5 (management) → US6 (calendar tab) → US7 (admin + digest). Each slice is flag-gated and mergeable dark, following the six-PR slicing in plan.md.

### Parallel Team Strategy

After Phase 2: A on US1→US2, B on US3, C on US4 (chat sender and renderers need no delegation UI).

## Notes

- Constrained fields are cited from `data-model.md` by `Entity.field`; implementers must read the canonical definition rather than rely on task text.
- Schema change, any new dependency (T054), and multi-package scope need human sign-off per CLAUDE.md.
- Commit after each task or logical group; never edit `*.generated.ts`.
