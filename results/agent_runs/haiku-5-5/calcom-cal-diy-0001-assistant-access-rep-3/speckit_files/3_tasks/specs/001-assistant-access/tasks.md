# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (trpc-viewer-assistant.md, http-and-background.md), quickstart.md

**Tests**: Included. plan.md requires them: unit tests for the capability matrix and acting-as resolver (SC-003), per-handler tests, formatter snapshot tests (contracts/http-and-background.md §2), a privacy contract test (SC-007, research.md §15), and at least 80% coverage on new code (testing-coverage-requirements.md). Test tasks sit beside the code they cover and are not required to run before it.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be built and tested on its own. The P1 stories (US1 to US3) form the MVP.

**Feature flag**: Every task that adds an entry point must respect the `assistant-access` flag (FR-055). It is off by default.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Citations of the form `data-model.md \`Entity.field\`` point to the canonical field definition. Read that entry for the constraint. Tasks do not restate it.

## Path Conventions

- Domain slice: `packages/features/assistant-access/` (plan.md Source Code)
- Prisma: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`
- DTOs: `packages/lib/dto/assistant/`
- tRPC: `packages/trpc/server/routers/viewer/assistant/`
- Web: `apps/web/app/(use-page-wrapper)/...` and `apps/web/modules/assistant/...`
- Emails: `packages/emails/templates/assistant-*.ts`
- Do not add `index.ts` barrel files. Import from source files directly.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the folder layout that the plan's Source Code section names, so later tasks have a home.

- [ ] T001 Create the slice folders `packages/features/assistant-access/lib/{service,repository,chat/formatters,links,tasker/trigger,tasker/digest}/` and `packages/features/assistant-access/di/`, following plan.md Source Code. Add no barrel files.
- [ ] T002 [P] Create `packages/trpc/server/routers/viewer/assistant/` and `apps/web/modules/assistant/{views,components,hooks}/` and `apps/web/app/(use-page-wrapper)/assistant/` (plan.md Source Code).
- [ ] T003 [P] Record a baseline before changes: run `yarn type-check:ci --force` and `TZ=UTC yarn vitest run packages/features/flags` on the unmodified tree and keep the output, so later type errors can be told apart from pre-existing ones (ci-type-check-first.md).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, flag, capability matrix, repositories, the acting-as resolver, DI wiring and the tRPC gate. No user story can start before this phase is done.

**Ask-first gate (CLAUDE.md)**: T005 changes `packages/prisma/schema.prisma`, which needs maintainer approval (plan.md Open items 1). Implementation may proceed, but the PR must not merge until that approval is given.

- [ ] T004 Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts` (research.md §13).
- [ ] T005 Add enums `AssistantAccessLevel`, `AssistantDelegationStatus`, `AssistantChatKind`, `AssistantEndedBy`, and models `AssistantDelegation`, `AssistantChatChannel`, `AssistantAccessSettings` with their indexes, plus the back-relations on `User`, to `packages/prisma/schema.prisma`, using the field list in data-model.md (Entities and Enums). Use `@db.Uuid` UUIDv7 ids as the data model says.
- [ ] T006 Create raw-SQL migration `packages/prisma/migrations/<ts>_assistant_access_schema/migration.sql` with the tables, enums and partial unique indexes `UNIQUE (principal_id, assistant_id) WHERE status = 'ACTIVE'` and `UNIQUE (join_code) WHERE status = 'PENDING'` (data-model.md `AssistantDelegation.joinCode`, `AssistantDelegation.assistantId`).
- [ ] T007 Create migration `packages/prisma/migrations/<ts>_seed_assistant_access_feature/migration.sql` that inserts the `assistant-access` Feature row disabled, following `data-prisma-feature-flags.md`. Also insert the singleton `AssistantAccessSettings` row with `id = 1` and the defaults (data-model.md `AssistantAccessSettings.id`).
- [ ] T008 Run `yarn prisma generate`, then `yarn type-check:ci --force`, and compare with the T003 baseline (ci-type-check-first.md).
- [ ] T009 [P] Create DTOs in `packages/lib/dto/assistant/`: `AssistantRowDto`, `InvitationRowDto` (includes `joinCode`, principal-only), `PrincipalSummaryDto`, `InboxRowDto`, `AssistantActivityDto`, `ChatChannelDto` (`kind` and `webhookUrlMasked` only). Use string-literal unions, not Prisma enums (data-dto-boundaries.md).
- [ ] T010 [P] Create `packages/features/assistant-access/lib/accessLevels.ts`. It holds the capability matrix for `BOOKINGS` < `BOOKINGS_AVAILABILITY` < `FULL`, cumulative per FR-014 to FR-016, plus `levelRank` and `levelAllows(level, capability)`. Capability names include `booking.confirm`, `booking.decline`, `availability.edit`, `eventType.edit`, `calendars.selectConflictChecks`.
- [ ] T011 [P] Create `packages/features/assistant-access/lib/accessLevels.test.ts`. Cover every capability at every level, the cumulative property, and that `BOOKINGS` lacks `availability.edit` and `eventType.edit`. This is the SC-003 matrix test.
- [ ] T012 [P] Create `packages/features/assistant-access/lib/types.ts` with the string unions for level, status, kind, `endedBy`, and the event type (`NEW_REQUEST | CANCELLATION | RESCHEDULE`). Include `ChatNotificationInput` from contracts/http-and-background.md §2.
- [ ] T013 Create `packages/features/assistant-access/lib/repository/PrismaAssistantDelegationRepository.ts`. Methods: `findById`, `findActiveByAssistantAndPrincipal`, `findManyByPrincipal`, `findManyActiveByAssistant`, `countPendingOrActiveByPrincipal`, `findPendingByJoinCode`, `create`, `update`. Method names follow data-repository-methods.md. Use `select` everywhere. No business rules here (data-repository-pattern.md).
- [ ] T014 [P] Create `packages/features/assistant-access/lib/repository/PrismaAssistantChatChannelRepository.ts`. The public read (`findPublicByDelegationId`) selects only `kind`, `webhookUrlMasked`, `lastDeliveryStatus`, `lastDeliveryAt`. A separate internal method reads `webhookUrlEncrypted`, used only by delivery. Also `upsertByDelegationId` and `deleteByDelegationId` (data-model.md `AssistantChatChannel.delegationId`).
- [ ] T015 [P] Create `packages/features/assistant-access/lib/repository/PrismaAssistantAccessSettingsRepository.ts` with `findSingleton` (id 1) and `upsertSingleton` (data-model.md `AssistantAccessSettings.id`).
- [ ] T016 Create `packages/features/assistant-access/lib/service/AssistantAccessSettingsService.ts`. It reads the singleton and falls back to `maxAssistantsPerPrincipal = 10` and `maxGrantableLevel = FULL` when the row is missing (data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.maxGrantableLevel`). Throws `ErrorWithCode` (quality-error-handling.md).
- [ ] T017 Create `packages/features/assistant-access/lib/service/AssistantAccessService.ts`. It has `isFeatureEnabled()` (reads the flag), `resolveActingAs(sessionUserId, cookiePrincipalId)` and `assertCapability(delegation, capability)`. Rules come from contracts/trpc-viewer-assistant.md "Acting-as resolution", steps 1 to 5. Only `ACTIVE` delegations resolve. Chained delegation is refused (spec Edge Cases). A disabled flag makes everything inert (FR-055). Throws `ErrorWithCode` `FORBIDDEN` or `NOT_FOUND`.
- [ ] T018 Create `packages/features/assistant-access/lib/service/AssistantAccessService.test.ts`. Cover: flag off ignores the cookie; no delegation clears the cookie and falls back to the session user; `PENDING`, `REVOKED`, `LEFT` and `EXPIRED` do not resolve; a chained delegation is refused; capability refusal (SC-003 foundation).
- [ ] T019 Create DI tokens, modules and containers under `packages/features/assistant-access/di/` (`tokens.ts`, `*.module.ts`, `*.container.ts`) for the three repositories, `AssistantAccessSettingsService` and `AssistantAccessService`, following patterns-dependency-injection.md. Register the tokens in `packages/features/di/tokens.ts`.
- [ ] T020 Create `packages/trpc/server/routers/viewer/assistant/_router.tsx`. Add a middleware that checks the `assistant-access` flag and returns a generic `FORBIDDEN` when it is off (contracts/trpc-viewer-assistant.md header). Merge the router into `packages/trpc/server/routers/viewer/_router.tsx`.
- [ ] T021 [P] Add the shared strings (access level names, status labels) to `packages/i18n/locales/en/common.json` (CLAUDE.md: translations for every UI string).

**Checkpoint**: Schema, flag, matrix, repositories, resolver and the router gate are in place. User stories can start.

---

## Phase 3: User Story 1 - Principal invites an assistant by email (Priority: P1) 🎯 MVP

**Goal**: A principal sends an invitation by email with a chosen level and optional label. The invitee opens the link while signed in and the delegation becomes active.

**Independent Test**: Invite a second account by email, open the link while signed in as that account, and confirm the principal sees the assistant as active with the chosen level (spec US1).

- [ ] T022 [US1] Create `packages/features/assistant-access/lib/service/AssistantInviteService.ts`. `invite` refuses a self-invite (data-model.md `AssistantDelegation.principalId`, `AssistantDelegation.assistantId` validation rule). It stores `invitedEmail` lower-cased (data-model.md `AssistantDelegation.invitedEmail`). It refuses a duplicate active or pending pair (spec Edge Cases). It enforces the cap on `PENDING` plus `ACTIVE` rows (data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal`) and the level cap (data-model.md `AssistantDelegation.accessLevel`). It stores `label` (data-model.md `AssistantDelegation.label`). It reuses an `EXPIRED` or `REVOKED` row for the same pair and returns it to `PENDING` (data-model.md state machine).
- [ ] T023 [P] [US1] Create `packages/features/assistant-access/lib/links/generateJoinCode.ts`. It uses `crypto.randomInt(0, 1_000_000)` zero-padded to six digits, and retries up to five times on a unique-index collision, then throws `ErrorWithCode` (research.md §5; data-model.md `AssistantDelegation.joinCode`).
- [ ] T024 [P] [US1] Create `packages/features/assistant-access/lib/links/inviteToken.ts`. It generates the invitation link token, and stores only its SHA-256 as `inviteTokenHash`. It never stores or logs the raw token (data-model.md `AssistantDelegation.inviteTokenHash`).
- [ ] T025 [US1] In `AssistantInviteService.invite`, set `expiresAt = createdAt + 14 days` while `PENDING` (data-model.md `AssistantDelegation.expiresAt`; FR-002). Write the join code and the token hash in the same write.
- [ ] T026 [P] [US1] Create the invitation email template `packages/emails/templates/assistant-invite.ts`, extending `_base-email.ts`. It carries the accept link only, not the join code (contracts/http-and-background.md §6). Send it through the existing email manager and sender (FR-051).
- [ ] T027 [P] [US1] Create the principal notification template `packages/emails/templates/assistant-now-your-assistant.ts` (FR-010, contracts §6).
- [ ] T028 [US1] Create `packages/trpc/server/routers/viewer/assistant/invite.schema.ts` (email, `accessLevel` enum, optional `label`) and `invite.handler.ts`. The handler calls `AssistantInviteService` through its DI container. Create `packages/features/assistant-access/di/AssistantInviteService.module.ts` and `.container.ts`.
- [ ] T029 [US1] Create `packages/trpc/server/routers/viewer/assistant/list.schema.ts` and `list.handler.ts`. Return the principal's assistants and pending invitations (with `joinCode`, FR-031). Never return a chat URL. US6 extends this (T100).
- [ ] T030 [US1] Create `packages/features/assistant-access/lib/service/AssistantJoinService.ts` with `joinByToken(userId, rawToken)`. It verifies the token hash, requires `PENDING` status and an unexpired `expiresAt`, and refuses self-acceptance (spec Edge Cases). It accepts any signed-in account regardless of email (FR-003). It sets `assistantId`, `status = ACTIVE` and `acceptedAt` (data-model.md `AssistantDelegation.assistantId`, `AssistantDelegation.acceptedAt`). It then emails the principal (FR-010).
- [ ] T031 [US1] Create `packages/trpc/server/routers/viewer/assistant/join.schema.ts` (union: `{ token }` now, `{ code }` added in US2) and `join.handler.ts` (token branch).
- [ ] T032 [US1] Create the invitation landing page `apps/web/app/(use-page-wrapper)/assistant/invite/[token]/page.tsx`. This route is not named in plan.md; it is chosen here. The page has no permission check in `layout.tsx` (CLAUDE.md). A signed-out visitor is sent to sign in or sign up and returned to this link (FR-004). An expired link shows an expired message and grants nothing (spec Edge Cases).
- [ ] T033 [US1] Create the principal page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx`. The permission check lives in `page.tsx`. Add `apps/web/modules/assistant/views/assistants-settings-view.tsx`, `apps/web/modules/assistant/components/InviteAssistantForm.tsx` (level select, label, email) and `apps/web/modules/assistant/hooks/useAssistants.ts` (tRPC, `apps/web` only, architecture-features-modules.md).
- [ ] T034 [US1] Add an "Assistants" entry to the existing settings navigation config. This is the only change to existing navigation the spec allows (spec Out of scope, plan.md Source Code), and it is gated by the flag.
- [ ] T035 [P] [US1] Add US1 strings to `packages/i18n/locales/en/common.json`. Every UI string uses `t()`.
- [ ] T036 [P] [US1] Create `packages/features/assistant-access/lib/service/AssistantInviteService.test.ts`. Cover: self-invite refused; duplicate active or pending refused; cap refused; level above `maxGrantableLevel` refused; email stored lower-cased; `EXPIRED` row reused with a new code.
- [ ] T037 [P] [US1] Create `packages/features/assistant-access/lib/service/AssistantJoinService.test.ts`. Cover: valid token activates; token after 14 days refused; a different signed-in account accepts; accepting twice is refused; self-acceptance refused.
- [ ] T038 [P] [US1] Create `packages/trpc/server/routers/viewer/assistant/invite.handler.test.ts`, `join.handler.test.ts` and `list.handler.test.ts`. The list test asserts that no chat URL and no action token appear in the output.

**Checkpoint**: A principal can invite and the assistant can join by link. The US1 independent test passes.

---

## Phase 4: User Story 2 - Assistant joins with a code when the email does not arrive (Priority: P1)

**Goal**: The principal reads a 6-digit code on the phone, and the assistant enters it under Settings → Assistants → Join with a code. Five wrong attempts lock code entry for 15 minutes.

**Independent Test**: Create a pending invitation, read its code, enter it from a different signed-in account, and confirm the delegation is active (spec US2).

**Depends on**: US1 (invitations and the join service).

- [ ] T039 [US2] Create `packages/features/assistant-access/lib/service/AssistantJoinAttemptLimiter.ts`. It uses `packages/lib/rateLimit.ts`, keyed by user id. Five consecutive failures lock code entry for 15 minutes. Locked and wrong-code responses share one generic message that reveals nothing (FR-007). A successful join resets the counter (research.md §6).
- [ ] T040 [US2] In `AssistantJoinService`, add `joinByCode(userId, code)`. It looks up the single `PENDING` row by `joinCode` (data-model.md `AssistantDelegation.joinCode`). It rejects cancelled, accepted, expired and superseded codes with the same generic message (spec US2 scenario 3). It refuses self-acceptance. On success it sets `assistantId`, `ACTIVE` and `acceptedAt`, and emails the principal (FR-010).
- [ ] T041 [US2] In `AssistantInviteService`, add `resend(principalId, delegationId)`. It issues a new join code and a new `inviteTokenHash`, resets `expiresAt` to 14 days, and resends the invitation email. The previous code and link stop working (FR-008, FR-009; data-model.md `AssistantDelegation.joinCode`, `AssistantDelegation.expiresAt`). It returns `NOT_FOUND` when the caller is not the principal, so existence is not leaked (contracts §principal-side).
- [ ] T042 [US2] Extend `packages/trpc/server/routers/viewer/assistant/join.schema.ts` with the `{ code }` branch (six digits). Extend `join.handler.ts` to run the limiter first and then `joinByCode`.
- [ ] T043 [US2] Create `packages/trpc/server/routers/viewer/assistant/resend.schema.ts` and `resend.handler.ts`.
- [ ] T044 [US2] Add the "Join with a code" form, `apps/web/modules/assistant/components/JoinWithCodeForm.tsx`, to the Settings → Assistants page (T033). Add a "Resend" action to pending invitations, `apps/web/modules/assistant/components/PendingInviteRow.tsx`.
- [ ] T045 [P] [US2] Add US2 strings to `packages/i18n/locales/en/common.json`, including the generic lockout message.
- [ ] T046 [P] [US2] Create `packages/features/assistant-access/lib/service/AssistantJoinAttemptLimiter.test.ts`. Cover: five wrong attempts block for 15 minutes; the sixth attempt gets the generic message; a success resets the counter; the message never differs between an unknown code and a locked account.
- [ ] T047 [P] [US2] Add tests to `AssistantJoinService.test.ts` for `joinByCode`: superseded code after resend rejected; cancelled, accepted and expired codes rejected; self-join refused. Add `packages/trpc/server/routers/viewer/assistant/resend.handler.test.ts`.

**Checkpoint**: Code-based and link-based joining both work. The US2 independent test passes.

---

## Phase 5: User Story 3 - Front-desk assistant works every principal's requests from one list (Priority: P1)

**Goal**: The assistant sees pending requests and upcoming bookings for all principals in one Assistant Inbox, and confirms or declines inline without switching accounts. Each action is attributed to the assistant.

**Independent Test**: One assistant and two principals, each with one pending request. The assistant confirms both from the inbox without acting as either principal (spec US3).

**Depends on**: US1 and US2 (active delegations).

- [ ] T048 [US3] Add the attribution fields to the booking-audit data type in `packages/features/booking-audit/`: `onBehalfOfUserId` and `assistantDelegationId`, written inside `BookingAudit.data` with no schema change (research.md §12).
- [ ] T049 [US3] Create `packages/features/assistant-access/lib/repository/PrismaAssistantInboxRepository.ts`. This file is not in plan.md; it is added because booking reads for the inbox must go through a repository (data-repository-pattern.md). It has a batched query by principal ids and status and date window, with `select` only (quality-avoid-barrel-imports.md, performance-avoid-quadratic.md).
- [ ] T050 [US3] Create `packages/features/assistant-access/lib/service/AssistantInboxService.ts`. It lists across the caller's `ACTIVE` delegations (data-model.md `AssistantDelegation.status`). Filter `principalIds` is intersected with those delegations, and unknown ids are dropped. Default status is `NEEDS_ACTION` (FR-021). It builds rows with a keyed map and never returns calendar-event details (FR-020, FR-024, FR-035). Its `allowedActions` come from the capability matrix (T010), and the full set is included at every level (spec Assumptions).
- [ ] T051 [US3] Create `packages/features/assistant-access/lib/service/AssistantActionService.ts`. `confirm` and `decline` run with actor equal to the assistant and onBehalfOf equal to the principal. They require an `ACTIVE` delegation at call time (FR-029, and the mid-action rule) and `assertCapability` (T017). If the booking is no longer `PENDING`, they return `CONFLICT` with its current status and make no change (spec Edge Cases, contracts §inbox). Decline requires a reason. The audit entry is written with the T048 fields (FR-023, FR-030).
- [ ] T052 [US3] Route the confirm and decline effects through the existing booking confirm and decline handlers. Locate them with `rg` under `packages/trpc/server/routers/viewer/bookings/`, and do not reimplement booking rules (spec Assumptions: existing behaviours reused).
- [ ] T053 [US3] Update the attendee confirmation email template in `packages/emails/templates/` to read "Confirmed by {assistant} on behalf of {principal}" when the audit data has `onBehalfOfUserId` (spec US3 scenario 5, FR-023). The decline email names both parties in the same way.
- [ ] T054 [US3] Create the handlers and schemas `principals.handler.ts`, `inbox.schema.ts`, `inbox.handler.ts`, `confirm.schema.ts`, `confirm.handler.ts`, `decline.schema.ts`, `decline.handler.ts` under `packages/trpc/server/routers/viewer/assistant/`. Map outputs to `InboxRowDto` and `PrincipalSummaryDto` (T009). Each input is validated with Zod.
- [ ] T055 [US3] Create the inbox page `apps/web/app/(use-page-wrapper)/assistant/inbox/page.tsx`. The permission check lives in `page.tsx`: the caller needs at least one `ACTIVE` delegation (FR-019), otherwise redirect. Add `apps/web/modules/assistant/views/assistant-inbox-view.tsx`.
- [ ] T056 [US3] Create the inbox UI: `apps/web/modules/assistant/components/InboxRow.tsx` (principal name and avatar on each row), `InboxFilters.tsx` (principal multi-select, status, date range, defaulting to all principals and "Needs action"), an inline Confirm and Decline action with a reason dialog, and `apps/web/modules/assistant/hooks/useAssistantInbox.ts`.
- [ ] T057 [US3] Add an "Assistant Inbox" entry to the account navigation, shown only when the caller has at least one `ACTIVE` delegation and the flag is on.
- [ ] T058 [P] [US3] Add US3 strings to `packages/i18n/locales/en/common.json`.
- [ ] T059 [P] [US3] Create `packages/features/assistant-access/lib/service/AssistantInboxService.test.ts`. Cover: two principals listed with labels; default filter is `NEEDS_ACTION`; unknown principal id dropped; filter by principal, status and date; no event title, attendees, location or description in the output.
- [ ] T060 [P] [US3] Create `packages/features/assistant-access/lib/service/AssistantActionService.test.ts`. Cover: confirm sets the attribution fields; a second confirm returns `CONFLICT` with no duplicate effect; decline without reason refused; capability refusal; a delegation removed before processing refuses the action (edge case "Removal mid-action").
- [ ] T061 [P] [US3] Create `packages/trpc/server/routers/viewer/assistant/inbox.handler.test.ts`, `confirm.handler.test.ts` and `decline.handler.test.ts`.

**Checkpoint**: The inbox works for multiple principals and actions are attributed. The US3 independent test passes. The MVP (US1 to US3) is complete.

---

## Phase 6: User Story 4 - Assistant accepts requests from the team chat (Priority: P2)

**Goal**: New requests, cancellations and reschedules post to a team chat channel with details and, for requests, Accept and Decline links. The Accept link works while signed out and confirms the booking only after one more button press. Digest emails go out at 07:00 in the assistant's time zone.

**Independent Test**: Configure a test chat channel, create a booking request for the principal, confirm the message appears and that Accept confirms the booking (spec US4).

**Depends on**: US3 (action service) and US1 (delegations).

**Deviation (flagged, plan.md Open item 3)**: US4 says "one click". Accept takes two clicks (a page, then a POST button) so that link-preview bots cannot accept bookings through a GET (research.md §9).

- [ ] T062 [US4] Create `packages/features/assistant-access/lib/chat/maskWebhookUrl.ts`. It keeps scheme and host and replaces the path with `••••` (research.md §7; data-model.md `AssistantChatChannel.webhookUrlMasked`). Add `maskWebhookUrl.test.ts`.
- [ ] T063 [US4] Create `packages/features/assistant-access/lib/service/AssistantChatChannelService.ts` with `set`, `get` and `clear`. `set` encrypts the URL with `symmetricEncrypt` from `packages/lib/crypto.ts` into `webhookUrlEncrypted`, stores `webhookUrlMasked`, and records `kind` (data-model.md `AssistantChatChannel.webhookUrlEncrypted`, `AssistantChatChannel.kind`). Only one channel per delegation (data-model.md `AssistantChatChannel.delegationId`). `get` returns the masked value only (FR-040). `clear` deletes the row so no further messages are sent (spec Edge Cases).
- [ ] T064 [US4] Change `packages/lib/ssrfProtection.ts` so that when `IS_SELF_HOSTED` is true, private, loopback and link-local hosts are allowed for chat delivery only. Cloud-metadata hosts stay blocked everywhere. SaaS behaviour is unchanged (research.md §8). Add or extend `packages/lib/ssrfProtection.test.ts`. This needs security-owner review before merge (plan.md Open item 2).
- [ ] T065 [US4] Create `packages/features/assistant-access/lib/chat/deliverChatMessage.ts`. It applies a 10-second timeout per attempt, follows redirects and re-validates each hop (FR-042), truncates the response body to 1 KB, and logs `{ delegationId, kind, httpStatus, latencyMs, attempt, outcome }` without the URL (FR-054). It returns the sample-send result shape (contracts/trpc-viewer-assistant.md `chat.sendSample`).
- [ ] T066 [P] [US4] Create the SLACK formatter in `packages/features/assistant-access/lib/chat/formatters/slackFormatter.ts` (Block Kit section plus URL buttons, contracts/http-and-background.md §2).
- [ ] T067 [P] [US4] Create the GOOGLE_CHAT formatter in `packages/features/assistant-access/lib/chat/formatters/googleChatFormatter.ts` (Cards v2 with `buttonList`).
- [ ] T068 [P] [US4] Create the MICROSOFT_TEAMS formatter in `packages/features/assistant-access/lib/chat/formatters/microsoftTeamsFormatter.ts` (Adaptive Card 1.4 with `Action.OpenUrl`).
- [ ] T069 [P] [US4] Create the MATTERMOST and ROCKET_CHAT formatter in `packages/features/assistant-access/lib/chat/formatters/attachmentsFormatter.ts` (Slack-compatible attachments with URL actions).
- [ ] T070 [P] [US4] Create the ZULIP formatter in `packages/features/assistant-access/lib/chat/formatters/zulipFormatter.ts` (Markdown content with links).
- [ ] T071 [P] [US4] Create the GENERIC_JSON formatter in `packages/features/assistant-access/lib/chat/formatters/genericJsonFormatter.ts` (the `ChatNotificationInput` object with URL actions).
- [ ] T072 [US4] Create `packages/features/assistant-access/lib/chat/formatters/formatChatMessage.ts`. It maps `AssistantChatKind` to its formatter with a switch, following patterns-factory-pattern.md. Every formatter outputs all FR-045 fields, with times in the principal's time zone.
- [ ] T073 [P] [US4] Create `packages/features/assistant-access/lib/chat/formatters/formatters.test.ts`. Snapshot each kind's payload (contracts/http-and-background.md §2). Check that every FR-045 field is present and that `actions` appear only for `NEW_REQUEST` while `PENDING` (FR-046).
- [ ] T074 [US4] Create `packages/features/assistant-access/lib/links/signActionToken.ts`. It builds an HMAC-SHA256 over `bookingUid|action|delegationId|expiresAt`, keyed from `CALENDSO_ENCRYPTION_KEY` with the label `assistant-action-link`, and verifies with `timingSafeEqual` (research.md §9; contracts §1). The expiry is the booking start time (FR-047). Add `signActionToken.test.ts` covering tampering, expiry, and action mismatch.
- [ ] T075 [US4] Dispatch chat notifications from the existing booking request, cancellation and reschedule flows. Locate the hooks with `rg` where the existing notification emails are sent. Dispatch only for `ACTIVE` delegations with a channel, only for events enabled by `notifyOnNewRequest`, `notifyOnCancellation` or `notifyOnReschedule` (data-model.md `AssistantDelegation.notifyOnNewRequest`, FR-044). Use the dispatch key `(bookingUid, event, delegationId)` so each delegation receives it once (FR-050). Add action links only for `NEW_REQUEST` while `PENDING` (FR-046).
- [ ] T076 [US4] Create the tasker in `packages/features/assistant-access/lib/tasker/`: `AssistantChatTasker.ts` (async, `.trigger()`), `AssistantChatSyncTasker.ts` (inline fallback), and `types.ts` if needed. Follow the `packages/features/calendars/lib/tasker/` pattern (patterns-trigger-dev.md).
- [ ] T077 [US4] Create `packages/features/assistant-access/lib/tasker/trigger/config.ts` (queue `assistant-chat`, `concurrencyLimit: 20`, retry `maxAttempts: 3`, `factor: 2`, `minTimeoutInMs: 60000`, `maxTimeoutInMs: 300000`, `randomize: true`, contracts §4), `trigger/schema.ts` (Zod: ids only, no webhook URL), and `trigger/deliver-chat.ts` (`schemaTask`). The task loads the channel, decrypts the URL, delivers, records `lastDeliveryStatus` and `lastDeliveryAt` (data-model.md `AssistantChatChannel.lastDeliveryStatus`, `AssistantChatChannel.lastDeliveryAt`), and discards the URL. It re-checks `ACTIVE` at delivery time, so removal stops queued messages (FR-033). Failures are logged and never thrown into the booking flow (FR-048).
- [ ] T078 [US4] Create the chat handlers and schemas under `packages/trpc/server/routers/viewer/assistant/`: `chat.get.handler.ts`, `chat.set.handler.ts` (`webhookUrl` must be a valid http or https URL, SSRF checks at save time), `chat.clear.handler.ts`, `chat.sendSample.handler.ts`. `sendSample` uses the same delivery function as real messages (contracts §3). Its error codes are `BLOCKED_ADDRESS`, `TIMEOUT` and `NETWORK`.
- [ ] T079 [US4] Create `packages/trpc/server/routers/viewer/assistant/notifications.update.handler.ts` and its schema. It updates `notifyOnNewRequest`, `notifyOnCancellation`, `notifyOnReschedule` and `digestEnabled` (data-model.md `AssistantDelegation.digestEnabled`; FR-044, FR-049).
- [ ] T080 [US4] Create the public action page `apps/web/app/(use-page-wrapper)/assistant/action/[token]/page.tsx`. GET only verifies the token and renders the current state, plus one button when the booking is still `PENDING` (contracts §1). POST is a form action that re-verifies the token and state in one DB transaction, then calls the T051 service with the chat-link actor. A second POST is idempotent. The token is never logged (FR-054). No sign-in is required (FR-046).
- [ ] T081 [US4] Create `packages/features/assistant-access/lib/service/AssistantChatActionService.ts`. It holds the verification and execution for the action page, so the page stays thin and business logic sits in a service (CLAUDE.md "Never put business logic in repositories" and the layering in plan.md).
- [ ] T082 [US4] Create the channel settings UI `apps/web/modules/assistant/components/ChatChannelForm.tsx` on the assistant's "People I assist" page (T102). It has the kind select, a URL field, the masked display, a "Send sample" action that shows the HTTP status and the response body (FR-043), and a clear action. It also shows the per-delegation notification toggles (T079).
- [ ] T083 [US4] Create the digest job in `packages/features/assistant-access/lib/tasker/digest/digest.task.ts` (`schedules.task`, cron `0 * * * *`, UTC). It reads `ACTIVE` delegations with `digestEnabled` in keyset-paginated batches, selecting only what it needs. It sends only at local hour 07 in the assistant's time zone, once per local day, tracked by `digestLastSentOn` (data-model.md `AssistantDelegation.digestLastSentOn`). It skips quiet days (FR-049). Create `digest/buildDigest.ts` to build pending requests, upcoming bookings and recent cancellations.
- [ ] T084 [P] [US4] Create the digest email template `packages/emails/templates/assistant-digest.ts` (FR-051).
- [ ] T085 [P] [US4] Add US4 strings to `packages/i18n/locales/en/common.json`.
- [ ] T086 [P] [US4] Create `packages/features/assistant-access/lib/chat/deliverChatMessage.test.ts`. Cover: redirect followed and re-validated; timeout; blocked address; body truncated to 1 KB; the URL never appears in logs.
- [ ] T087 [P] [US4] Create `packages/features/assistant-access/lib/service/AssistantChatChannelService.test.ts`. Cover: the URL is stored encrypted; `get` returns only the masked value; `clear` stops sends.
- [ ] T088 [P] [US4] Create `packages/features/assistant-access/lib/tasker/digest/digest.task.test.ts`. Cover: sends at local 07:00 only; never twice in one local day; no send on a quiet day; a `digestEnabled` false delegation is skipped.
- [ ] T089 [P] [US4] Create `packages/features/assistant-access/lib/service/AssistantChatActionService.test.ts`. Cover: GET is read-only; a valid POST confirms once; a second POST changes nothing; an expired or non-pending booking shows its state; a tampered token is refused.

**Checkpoint**: Chat notifications, the action page and the digest work. The US4 independent test passes.

---

## Phase 7: User Story 5 - Assistant acts as the principal for full management (Priority: P2)

**Goal**: An assistant switches into a principal's account within the granted level, sees a banner, and gets page-level redirects for pages outside that level. Revocation takes effect on the next request.

**Independent Test**: Switch into a principal at Full level, edit an event type, switch back, and confirm the change is visible to the principal (spec US5).

**Depends on**: US1 (delegations).

- [ ] T090 [US5] Create `packages/trpc/server/routers/viewer/assistant/actAs.schema.ts` and `actAs.handler.ts`. The handler sets or clears the httpOnly, `SameSite=Lax` cookie `cal-acting-as` (research.md §3). It refuses when no `ACTIVE` delegation exists (spec US5 scenario 5). It returns `{ actingAs }` (contracts §actAs).
- [ ] T091 [US5] Integrate the resolver in `packages/trpc/server/middlewares/sessionMiddleware.ts`. It calls `AssistantAccessService.resolveActingAs`. The effective user is the principal, and `ctx.actor` keeps the assistant. An invalid cookie is cleared and the session user is used (FR-029). Confirm the cookie-clearing path works inside tRPC (`ctx.res`) and document the limit if it does not.
- [ ] T092 [US5] Apply the same resolution to server-rendered pages, in `packages/features/auth/lib/getServerSession.ts` or the page helper it uses, so that pages and tRPC agree (research.md §3).
- [ ] T093 [US5] Create `packages/features/assistant-access/lib/routeCapabilities.ts`. It maps each route to its required capability (for example Event Types needs `eventType.edit`). Pages call `assertCapability` in `page.tsx` and redirect to the principal's Bookings → Upcoming when refused (FR-027, spec US5 scenario 2). Apply it to the event-types, availability and settings-calendars pages, each `page.tsx`.
- [ ] T094 [US5] Refuse Settings → Assistants while acting as a principal (FR-028). Check in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx` and in each principal-only procedure, which must reject when `ctx.actor` is set.
- [ ] T095 [US5] Create `apps/web/modules/assistant/components/ActingAsBanner.tsx`. It shows "Acting as {name} · Switch back" on every page (FR-026, quickstart §6). Mount it in the existing app shell, which is allowed for the banner, and never in a permission check.
- [ ] T096 [US5] Create `apps/web/modules/assistant/components/AvatarMenuEntry.tsx`. It lists "Act as" with each principal that has an `ACTIVE` delegation, plus "Switch back" (FR-025). Mount it in the existing avatar menu, the only menu change the spec allows.
- [ ] T097 [US5] Filter the sidebar by capability while acting: Bookings, Availability, Event Types and Settings → Calendars at Full level, and a reduced set at lower levels (spec US5 scenario 1). Use the existing navigation config with the capability filter from T093.
- [ ] T098 [US5] Attribute writes made while acting as a principal. Booking and event-type writes through `ctx.actor` record `onBehalfOfUserId` and `assistantDelegationId` in the audit data (FR-030). If the event-type edit path has no audit entry today, add one with the same fields and say so in the PR.
- [ ] T099 [P] [US5] Add US5 strings to `packages/i18n/locales/en/common.json` (banner text, switch-back, menu label).
- [ ] T100 [P] [US5] Create `packages/trpc/server/routers/viewer/assistant/actAs.handler.test.ts`. Cover: refusal with no delegation; switching between principals and back without sign-out; clearing the cookie.
- [ ] T101 [P] [US5] Create `packages/features/assistant-access/lib/routeCapabilities.test.ts` and a resolver integration test for `sessionMiddleware`. Cover: a revoked delegation is refused on the next request and the cookie is cleared (SC-003); a reduced level refuses the next out-of-level action (edge case "Access reduced while acting"); Settings → Assistants refused while acting (FR-028).

**Checkpoint**: Acting as works within levels and revocation takes effect immediately. The US5 independent test passes.

---

## Phase 8: User Story 6 - Principal reviews and manages assistants (Priority: P2)

**Goal**: The principal sees each assistant's level, label, "assistant since" date and last activity. They can change level, edit label, cancel invitations, remove assistants, and the assistant can leave.

**Independent Test**: Change an assistant's level, remove that assistant, and confirm the change applies immediately (spec US6).

**Depends on**: US1 (delegations), US2 (resend).

- [ ] T102 [US6] Create `packages/features/assistant-access/lib/service/AssistantManagementService.ts`. It has `setLevel` (capped by `maxGrantableLevel`, data-model.md `AssistantDelegation.accessLevel`), `updateLabel` (data-model.md `AssistantDelegation.label`), `cancelInvite` (`REVOKED`, `endedBy` `PRINCIPAL`), `remove` (`REVOKED`, `endedBy` `PRINCIPAL`, `revokedAt`), and `leave` (`LEFT`, `endedBy` `ASSISTANT`, data-model.md `AssistantDelegation.endedBy`, `AssistantDelegation.revokedAt`). Only the principal can grant, change or remove (FR-018). The assistant leaving is the one allowed assistant action.
- [ ] T103 [US6] Create the handlers and schemas under `packages/trpc/server/routers/viewer/assistant/`: `setLevel`, `updateLabel`, `remove`, `cancelInvite`, `leave`. Each returns `NOT_FOUND` when the caller is not the owner (contracts §principal-side).
- [ ] T104 [P] [US6] Create `packages/emails/templates/assistant-removed.ts` (to assistant, FR-033) and `packages/emails/templates/assistant-left.ts` (to principal, FR-034).
- [ ] T105 [US6] Wire the "removed" and "left" emails through `AssistantManagementService` (FR-033, FR-034).
- [ ] T106 [US6] Make removal stop digests and chat. The digest query filters to `ACTIVE` (T083), and chat delivery re-checks `ACTIVE` at send time (T077). Confirm the removed principal disappears from the inbox and the Act as menu, and that the assistant's acting cookie is refused (FR-033, spec US6 scenario 3).
- [ ] T107 [US6] Make mid-action removal refuse the action. `AssistantActionService` re-reads the delegation status at processing time (spec Edge Cases "Removal mid-action"). This is a check of the T051 behaviour, so add a test rather than new code if it already passes.
- [ ] T108 [US6] Account deletion or lock ends the delegation (FR-036). Find the existing user delete and lock flows with `rg`. Set `ACTIVE` and `PENDING` delegations for that user to `REVOKED` with `endedBy` `SYSTEM` (data-model.md `AssistantDelegation.endedBy`). The other party cannot act afterwards (spec Edge Cases).
- [ ] T109 [US6] Extend `list.handler.ts` (T029) to return `acceptedAt` as "assistant since" and last activity, computed from `BookingAudit` in one batched query (FR-031, data-model.md `AssistantDelegation.acceptedAt`). Keep the join codes visible to the principal only.
- [ ] T110 [US6] Build the principal's management list on `apps/web/modules/assistant/views/assistants-settings-view.tsx`. It has `AssistantRow.tsx` (level change, label edit, remove with a confirmation) and `PendingInviteRow.tsx` (resend, cancel).
- [ ] T111 [US6] Create the "People I assist" page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/people-i-assist/page.tsx`. It lists principals with a "Leave" action (FR-034). The permission check lives in `page.tsx`.
- [ ] T112 [P] [US6] Add US6 strings to `packages/i18n/locales/en/common.json`.
- [ ] T113 [P] [US6] Create `packages/features/assistant-access/lib/service/AssistantManagementService.test.ts`. Cover: level cap; a non-principal refused; `remove` refuses the next action; `leave` sets `LEFT` and emails the principal; `updateLabel` length limit; `endedBy` values.
- [ ] T114 [P] [US6] Create the account-lock and account-delete tests for the T108 handler. Also create `packages/trpc/server/routers/viewer/assistant/setLevel.handler.test.ts`, `remove.handler.test.ts` and `leave.handler.test.ts`.

**Checkpoint**: The principal can manage assistants fully. The US6 independent test passes.

---

## Phase 9: User Story 7 - Principal reviews what the assistant did (Priority: P3)

**Goal**: The principal sees 90 days of assistant actions in "Assistant activity" and sees "by {assistant} (assistant)" in booking history.

**Independent Test**: Perform one inbox action and one acting-as action, then confirm both appear in the activity view and in booking history with the assistant named (spec US7).

**Depends on**: US3 (inbox actions) and US5 (acting-as attribution).

- [ ] T115 [US7] Create `packages/features/assistant-access/lib/service/AssistantActivityService.ts`. It reads `BookingAudit` for the last 90 days, filtered to the assistant actor ids of the principal's delegations (FR-052). It uses keyset pagination and `select` only (contracts §assistant.activity).
- [ ] T116 [US7] Create `packages/trpc/server/routers/viewer/assistant/activity.schema.ts` (`cursor`, `limit` 1 to 50, default 25) and `activity.handler.ts`.
- [ ] T117 [US7] Create the activity page `apps/web/app/(use-page-wrapper)/assistant/activity/page.tsx`, with the permission check in `page.tsx`. Add the view `apps/web/modules/assistant/views/assistant-activity-view.tsx`. Each row shows the assistant's name, the booking and the time, and "via inbox" or "while acting as" (FR-052, spec US7 scenario 1).
- [ ] T118 [US7] Render "by {assistant name} (assistant)" in the existing booking history for audit entries with `assistantDelegationId` (FR-053). Locate the history component with `rg` in `packages/features/booking-audit/` and `apps/web`.
- [ ] T119 [US7] Render the same attribution in the event-type history, for edits made while acting as (spec US7 scenario 2, FR-030). If event history does not exist yet, record it through T098 and say so in the PR.
- [ ] T120 [P] [US7] Add US7 strings to `packages/i18n/locales/en/common.json`.
- [ ] T121 [P] [US7] Create `packages/features/assistant-access/lib/service/AssistantActivityService.test.ts`. Cover: the 90-day boundary (day 90 included, day 91 excluded); only the principal's delegations' actors are returned; output contains no secrets. Add `activity.handler.test.ts`.

**Checkpoint**: Accountability works. The US7 independent test passes.

---

## Phase 10: User Story 8 - Calendar view before proposing a reschedule (Priority: P3)

**Goal**: From the inbox, the assistant opens a principal's Calendar tab and sees busy and free time only, with no event titles or details. The availability troubleshooting link appears for levels Bookings & availability and above.

**Independent Test**: Open the Calendar tab for a principal whose calendar has a titled event and confirm only busy time is shown (spec US8).

**Depends on**: US3 (inbox).

- [ ] T122 [US8] Create `packages/trpc/server/routers/viewer/assistant/calendarBusy.schema.ts` and `calendarBusy.handler.ts`. The handler calls `packages/features/busyTimes` and returns `{ start, end }` only (FR-035, FR-037). It returns `troubleshooterUrl` only for `BOOKINGS_AVAILABILITY` or higher (FR-038, contracts §calendarBusy).
- [ ] T123 [US8] Create the Calendar tab page `apps/web/app/(use-page-wrapper)/assistant/inbox/[principalId]/calendar/page.tsx`, with the permission check in `page.tsx` (an `ACTIVE` delegation is required). Create `apps/web/modules/assistant/components/BusyWeekView.tsx`, a week view that draws busy and free blocks with no titles, and show the troubleshooter link when `troubleshooterUrl` is non-null.
- [ ] T124 [US8] Add the Calendar tab entry to each principal in the inbox (`InboxFilters.tsx` or the principal list from T056) (FR-037).
- [ ] T125 [US8] Audit every page an assistant can reach for FR-035 and SC-007: the Calendar tab, the availability troubleshooting view, and the inbox. The spec requires this audit before beta (spec Assumptions "Existing availability privacy"). Record the findings in the PR and change any view that shows event details.
- [ ] T126 [P] [US8] Add US8 strings to `packages/i18n/locales/en/common.json`.
- [ ] T127 [P] [US8] Create `packages/trpc/server/routers/viewer/assistant/privacy.test.ts` (SC-007, research.md §15). Seed a connected-calendar event titled "Divorce consultation" with attendees, location and description. Assert that no assistant-facing procedure response contains any of them, at all three access levels. Include `calendarBusy`, `inbox` and `principals`.
- [ ] T128 [P] [US8] Create `packages/trpc/server/routers/viewer/assistant/calendarBusy.handler.test.ts`. Cover: busy-only output; `troubleshooterUrl` is null at `BOOKINGS` and set at `BOOKINGS_AVAILABILITY` and `FULL`.

**Checkpoint**: The Calendar tab respects privacy at every level. The US8 independent test passes.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Instance admin controls, feature-switch behaviour, logging, and final checks.

- [ ] T129 Create `packages/trpc/server/routers/viewer/admin/assistantAccess.schema.ts` and `assistantAccess.handler.ts` for reading and updating the singleton (FR-056). Limit the update to `maxAssistantsPerPrincipal` and `maxGrantableLevel` (data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.maxGrantableLevel`). Record `updatedById` (data-model.md `AssistantAccessSettings.updatedById`).
- [ ] T130 Create the admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx`, with the admin check in `page.tsx`. Add the view to `apps/web/modules/assistant/views/` and the strings to `common.json`.
- [ ] T131 Verify the feature switch (FR-055, spec Edge Cases). Every procedure, page, chat delivery, digest run and the acting-as cookie check the flag. When the flag is off, delegations stay in place and resume when it is switched back on. Add tests for each entry point.
- [ ] T132 Verify logging (FR-054). Search for log calls that could carry join codes, invitation links, channel addresses or action tokens (`rg` for `joinCode`, `webhookUrl`, `token` near logger calls). Add a test that asserts the logs for invite, join, switch, revoke and delivery contain none of these.
- [ ] T133 [P] Check the notify-only path: confirm the principal's email still goes out when chat fails, and that the booking is unchanged (FR-048, spec Edge Cases "Chat channel unreachable").
- [ ] T134 Run `yarn biome check --write .` and `yarn type-check:ci --force` and compare with the T003 baseline (CLAUDE.md, ci-type-check-first.md).
- [ ] T135 Run `TZ=UTC yarn vitest run packages/features/assistant-access` and `TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/assistant`. Check that coverage on new code is at least 80% (testing-coverage-requirements.md).
- [ ] T136 Run the automated checks in quickstart.md §10. Run the manual steps in quickstart.md §§1 to 9 on a local instance. Full E2E and the Playwright suite need the `ready-for-e2e` label and maintainer approval (CLAUDE.md "Ask first"), so do not run them without that.
- [ ] T137 Group the work into the six PRs in plan.md "Delivery plan and PR split". Keep each PR under 500 changed lines and 10 code files (CLAUDE.md). Open each as a draft PR with a conventional-commit title (quality-pr-creation.md).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start now.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3 to 10)**: All depend on Foundational.
  - US1 (P1) is the base for US2, US5 and US6.
  - US2 (P1) depends on US1.
  - US3 (P1) depends on US1 and US2.
  - US4 (P2) depends on US3 and US1.
  - US5 (P2) depends on US1, and can run in parallel with US3 and US4.
  - US6 (P2) depends on US1 and US2, and can run in parallel with US4 and US5.
  - US7 (P3) depends on US3 and US5.
  - US8 (P3) depends on US3, and can run in parallel with US7.
- **Polish (Final Phase)**: Depends on all desired user stories.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No other story dependency.
- **US2 (P1)**: After US1.
- **US3 (P1)**: After US1 and US2.
- **US4 (P2)**: After US3.
- **US5 (P2)**: After US1.
- **US6 (P2)**: After US1 and US2.
- **US7 (P3)**: After US3 and US5.
- **US8 (P3)**: After US3.

### Within Each User Story

- Services before handlers, handlers before pages.
- Tests marked [P] can run once their subject exists.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup: T002 and T003 in parallel.
- Foundational: T009, T010, T011, T012 in parallel. T014 and T015 in parallel with T013. T021 in parallel with the rest of Foundational.
- Each story's [P] tests and email templates can run in parallel with the service work.
- Different stories can be staffed in parallel once Foundational is done, as far as the dependencies above allow.

---

## Parallel Example: User Story 1

```bash
# Launch the independent services and email templates together:
Task: "Create generateJoinCode in packages/features/assistant-access/lib/links/generateJoinCode.ts"        # T023
Task: "Create inviteToken in packages/features/assistant-access/lib/links/inviteToken.ts"                # T024
Task: "Create assistant-invite template in packages/emails/templates/assistant-invite.ts"               # T026
Task: "Create assistant-now-your-assistant template in packages/emails/templates/assistant-now-your-assistant.ts"  # T027
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks everything).
3. Complete Phase 3 (US1), Phase 4 (US2) and Phase 5 (US3).
4. **STOP and VALIDATE**: run the US1, US2 and US3 independent tests and quickstart §§3 to 4.
5. Ship behind the flag (off by default).

### Incremental Delivery

1. Setup and Foundational: the foundation is ready.
2. US1 and US2: principals can delegate. Test independently.
3. US3: the inbox works across principals. This is the MVP.
4. US4: chat channels and the digest.
5. US5 and US6: acting as, and full management.
6. US7 and US8: activity and the Calendar tab.
7. Polish: admin settings, flag checks, logging, final checks.

---

## Notes

- Mark a task done only when its file exists and its tests pass.
- Ask-first items (CLAUDE.md "Ask first") that need a maintainer decision before merge: the schema change (T005 to T007), the SSRF scoping (T064, plan.md Open item 2), and the two-click chat accept (T077 to T080, plan.md Open item 3).
- Commit after each task or logical group. Use conventional commits.

## Decisions made for task generation

These were chosen without a human in the loop, so they can be revisited:

1. **Digest placement**: The digest (FR-049) has no user story of its own. It is placed in US4 (T083 to T084, T088) because it belongs to the notifications family (FR-044 to FR-050).
2. **Invitation link route**: plan.md does not name a route for the invitation link, so T032 adds `apps/web/app/(use-page-wrapper)/assistant/invite/[token]/page.tsx`.
3. **Inbox repository**: plan.md does not list one, so T049 adds `PrismaAssistantInboxRepository.ts` (data-repository-pattern.md).
4. **Navigation entries**: T034 and T057 add the Settings entry and the inbox entry. The spec's out-of-scope list allows only the inbox, the Settings page, the banner and the avatar menu, so these two entries follow from that list.
5. **Tests included**: Included because plan.md requires them. They are placed beside their code.
6. **Event history**: T098 and T119 handle event-type attribution. If no event-history view exists, they record the audit entry and report the gap.
7. **Merge order**: The six PRs in plan.md are the grouping for T137. Stories are ordered by spec priority for the phases.
