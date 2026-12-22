---

description: "Task list for Assistant Access (001-assistant-access)"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (acting-as-policy.md, trpc-assistant-access.md, http-routes.md, notifications.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the plan's gate G11 (≥ 80% coverage of new code, `agents/rules/testing-coverage-requirements.md`) and `contracts/acting-as-policy.md` § "Acceptance tests bound to this contract" make tests mandatory. This decision was made without stakeholders. Test tasks come before the implementation tasks of each story and should fail until it is implemented. Playwright E2E suites (Polish phase) need sign-off before they run ("Ask first: running E2E suites", CLAUDE.md).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. The plan's 15-PR delivery sequence (plan.md § "Delivery sequence") still applies: each PR must stay under 500 changed lines and 10 code files. The "PR" hints on phases show how the tasks map onto that sequence.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names exact file paths

## Path Conventions

Yarn/Turbo monorepo (plan.md § "Project Structure"):
- Domain slice: `packages/features/assistant-access/`
- Transport utilities and DTOs: `packages/lib/net/`, `packages/lib/dto/`
- tRPC: `packages/trpc/server/routers/viewer/assistantAccess/`
- Emails: `packages/emails/`
- Web UI and tRPC hooks: `apps/web/modules/assistant-access/`, pages under `apps/web/app/(use-page-wrapper)/`
- Abbreviations used below: `AA` = `packages/features/assistant-access`, `AAR` = `packages/trpc/server/routers/viewer/assistantAccess`, `AAW` = `apps/web/modules/assistant-access`, `PAGES` = `apps/web/app/(use-page-wrapper)`

Cross-cutting rules for every task (CLAUDE.md, `agents/rules/*`): use `select` (never `include`) in Prisma, Prisma only inside `*Repository.ts`, `ErrorWithCode` in services and `TRPCError` only in routers, no `as any`, no barrel imports, `import type` for types, every UI string as an `assistant_access_*` key in `packages/i18n/locales/en/common.json`, permission checks in `page.tsx` (never `layout.tsx`), and no webhook URL, token, join code or cookie content in any log line (`contracts/notifications.md` §7).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the feature skeleton and the flag key. (PR 1, PR 3)

- [X] T001 Create the vertical-slice folders `AA/{lib,lib/chat/formatters,lib/tasker,repositories,services,di}`, `AAR/`, `AAW/{views,components,hooks}` and `apps/web/playwright/assistant-access/`, and add `AA/constants.ts` with `ASSISTANT_ACCESS_LEVEL_RANK` (`BOOKINGS`=1 < `BOOKINGS_AVAILABILITY`=2 < `FULL`=3, per data-model.md § Enums), `INVITATION_TTL_DAYS = 14`, `ACTION_LINK_TTL_DAYS = 7`, `JOIN_CODE_ACCOUNT_LIMIT = { failures: 5, windowMinutes: 15 }`, `JOIN_CODE_INSTANCE_LIMIT = { failures: 100, windowMinutes: 60, pauseMinutes: 15 }`, `INVITES_PER_DAY = 20`, `SAMPLE_LIMIT = { count: 5, windowMinutes: 10, minGapSeconds: 30 }`, `ACTIVITY_RETENTION_DAYS = 90`, `JOIN_ATTEMPT_RETENTION_DAYS = 30`, `INBOX_CANCELLED_WINDOW_DAYS = 7`, `CHAT_RETRY_DELAYS_MIN = [2, 8]` (values from research.md R2–R4, R10, R16, R17)
- [X] T002 [P] Add `"assistant-access": boolean` to `AppFlags` in `packages/features/flags/config.ts` (research.md R1)
- [X] T003 [P] Add a `AA/lib/logger.ts` sub-logger `logger.getSubLogger({ prefix: ["assistant-access"] })` with a `safeLogFields()` helper that drops the deny-listed keys (`webhookUrl`, `url`, `token`, `joinCode`, `code`, `cookie`, `answers`) before logging, plus `AA/lib/logger.test.ts` (FR-042, contracts/notifications.md §7)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, tokens, repositories, DI, the flag-gated router shell, the outbound-request utility and the owner-scoped access check. Every story depends on these. (PR 1, PR 2, PR 3)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Schema and migrations (PR 1)

- [X] T004 Add the six enums `AssistantAccessLevel`, `AssistantDelegationStatus`, `AssistantJoinMethod`, `AssistantDelegationEndReason`, `AssistantChatChannelKind` and `AssistantActivitySurface` with the `@map` values from data-model.md § Enums to `packages/prisma/schema.prisma`
- [X] T005 Add model `AssistantDelegation` to `packages/prisma/schema.prisma` exactly as defined in data-model.md: `AssistantDelegation.id`, `AssistantDelegation.uuid` (unique, `@db.Uuid`), `AssistantDelegation.principalId` (Cascade), `AssistantDelegation.assistantId` (nullable, Cascade), `AssistantDelegation.invitedEmail`, `AssistantDelegation.inviteTokenHash` (unique, nullable), `AssistantDelegation.joinCodeLookup` (unique, nullable), `AssistantDelegation.joinCodeEncrypted`, `AssistantDelegation.requestedById` (SetNull), `AssistantDelegation.requestMethod`, `AssistantDelegation.joinMethod`, `AssistantDelegation.level`, `AssistantDelegation.label` (`@db.VarChar(60)`), `AssistantDelegation.status` (default `PENDING`), `AssistantDelegation.expiresAt`, `AssistantDelegation.createdAt`, `AssistantDelegation.updatedAt`, `AssistantDelegation.lastSentAt`, `AssistantDelegation.acceptedAt`, `AssistantDelegation.endedAt`, `AssistantDelegation.endReason`, `AssistantDelegation.lastActivityAt`, the three `@@index`es, and a schema comment pointing to the raw-SQL partial unique index
- [X] T006 Add model `AssistantNotificationPreference` to `packages/prisma/schema.prisma` per data-model.md: `AssistantNotificationPreference.delegationId` (unique, Cascade), `AssistantNotificationPreference.channelKind` (nullable), `AssistantNotificationPreference.webhookUrlEncrypted`, `AssistantNotificationPreference.webhookHostHash`, `AssistantNotificationPreference.notifyNewRequest` (default true), `AssistantNotificationPreference.notifyCancellation` (default true), `AssistantNotificationPreference.notifyReschedule` (default true), `AssistantNotificationPreference.digestEnabled` (default false), `AssistantNotificationPreference.lastDigestSentAt`, `AssistantNotificationPreference.lastSampleSentAt`, timestamps
- [X] T007 Add model `AssistantActionLink` to `packages/prisma/schema.prisma` per data-model.md: `AssistantActionLink.tokenHash` (unique), `AssistantActionLink.delegationId` (Cascade), `AssistantActionLink.bookingId` (Cascade), `AssistantActionLink.surface`, `AssistantActionLink.expiresAt`, `AssistantActionLink.usedAt`, `AssistantActionLink.usedAction`, `AssistantActionLink.revokedAt`, `AssistantActionLink.createdAt`, and its three indexes
- [X] T008 Add model `AssistantActivityLog` to `packages/prisma/schema.prisma` per data-model.md: `AssistantActivityLog.id` (`uuid(7)`, `@db.Uuid`), `AssistantActivityLog.principalId` (Cascade), `AssistantActivityLog.assistantId` (SetNull), `AssistantActivityLog.assistantName`, `AssistantActivityLog.delegationId` (SetNull), `AssistantActivityLog.surface`, `AssistantActivityLog.action`, `AssistantActivityLog.entityType`, `AssistantActivityLog.entityId`, `AssistantActivityLog.createdAt`, and its three indexes
- [X] T009 Add models `AssistantJoinAttempt` and `AssistantAccessSettings` to `packages/prisma/schema.prisma` per data-model.md: `AssistantJoinAttempt.userId` (Cascade), `AssistantJoinAttempt.method`, `AssistantJoinAttempt.success`, `AssistantJoinAttempt.ipHash`, `AssistantJoinAttempt.createdAt` with both indexes; `AssistantAccessSettings.id` (default 1), `AssistantAccessSettings.maxLevel` (default `FULL`), `AssistantAccessSettings.maxAssistantsPerPrincipal` (default 10), `AssistantAccessSettings.allowedChatHosts` (default `[]`), `AssistantAccessSettings.updatedAt`, `AssistantAccessSettings.updatedById` (SetNull)
- [X] T010 Add the back-relations listed in data-model.md § "User (existing)" and § "Booking (existing)" (`principalDelegations`, `assistantDelegations`, `requestedDelegations`, activity, join-attempt and settings-updater relations on `User`; `assistantActionLinks` on `Booking`) in `packages/prisma/schema.prisma`, with no new columns
- [X] T011 Generate migration `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` with `yarn prisma migrate dev --create-only --name add_assistant_access`, then append the partial unique index `CREATE UNIQUE INDEX "AssistantDelegation_active_pair_key" ON "AssistantDelegation" ("principalId","assistantId") WHERE status = 'active';` (data-model.md § AssistantDelegation constraints, FR-013)
- [X] T012 Create `packages/prisma/migrations/<timestamp>_seed_assistant_access_feature/migration.sql` inserting `('assistant-access', false, 'RELEASE', 'Assistant Access: let someone else run your calendar', …) ON CONFLICT ("slug") DO NOTHING` (research.md R1, `agents/rules/data-prisma-feature-flags.md`), then run `yarn prisma generate`
- [X] T013 [P] Add the optional `showInAssistantNotifications?: boolean` (default `false`) to the booking-field Zod schema in `packages/prisma/zod-utils.ts` (data-model.md § "Booking fields JSON", research.md R15)

### DTOs, types and tokens (PR 3)

- [X] T014 [P] Create the ORM-agnostic DTOs in `packages/lib/dto/AssistantAccess.ts`: `AssistantAccessLevelDto`, `AssistantDelegationStatusDto`, `AssistantChatChannelKindDto`, `AssistantActivitySurfaceDto`, `AssistantDelegationForPrincipalDto`, `AssistantDelegationForAssistantDto`, `AssistantInboxRowDto`, `InboxActionDto`, `FreeBusyBlockDto`, `ActingAsContextDto`, `AssistantActivityEntryDto`, exactly as listed in data-model.md § "Application DTOs", with Zod schemas used for DTO conversion (`agents/rules/data-dto-boundaries.md`)
- [X] T015 [P] Extend `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts` with the optional `onBehalfOf`, `assistantDelegationId` and `assistantSurface` fields per data-model.md § "Booking audit context JSON" (keep `impersonatedBy` unchanged)
- [X] T016 [P] Add the optional `assistantActor?: { assistantName: string; principalName: string }` to `CalendarEvent` in `packages/types/Calendar.d.ts` (data-model.md § CalendarEvent, research.md R11)
- [X] T017 [P] Implement `AA/lib/tokens.ts`: `generateLinkToken()` (32 random bytes, base64url, 43 chars) + `hashToken()` (SHA-256) for `AssistantDelegation.inviteTokenHash` and `AssistantActionLink.tokenHash` (data-model.md); `generateJoinCode()` (`crypto.randomInt`, zero-padded 6 digits), `joinCodeLookup(code)` (HKDF-derived HMAC-SHA256 key from `CALENDSO_ENCRYPTION_KEY`, domain-separated) for `AssistantDelegation.joinCodeLookup`, and `encryptJoinCode`/`decryptJoinCode` via `symmetricEncrypt` for `AssistantDelegation.joinCodeEncrypted`; plus `AA/lib/tokens.test.ts` (research.md R2)
- [X] T018 [P] Implement `AA/lib/accessLevel.ts` with `effectiveLevel(level, maxLevel)` = min by `ASSISTANT_ACCESS_LEVEL_RANK` (data-model.md `AssistantDelegation.level`, `AssistantAccessSettings.maxLevel`), `isLevelAtLeast()`, and the `ActivityAction` / `ActivityEntityType` closed unions matching data-model.md `AssistantActivityLog.action` and `AssistantActivityLog.entityType`, plus `AA/lib/accessLevel.test.ts`

### Repositories and DI (PR 3)

- [X] T019 [P] Implement `AA/repositories/PrismaAssistantDelegationRepository.ts` (constructor-injected `PrismaClient`, `select` only, no business logic): `create`, `findByUuid`, `findByInviteTokenHash`, `findByJoinCodeLookup`, `findManyByPrincipalId`, `findActiveByAssistantIdIncludePrincipal`, `findActiveByPrincipalIdIncludePreference`, `findActiveByIdIncludeUsers` (with both users' `locked`), `findActivePair`, `countOpenByPrincipalId` (statuses `PENDING`, `AWAITING_CONFIRMATION`, `ACTIVE`), `countInvitesSentSince`, `transitionStatus({ id, from, data })` returning the `updateMany` count, `touchLastActivity` (writes `AssistantDelegation.lastActivityAt` only when older than 1 minute, per data-model.md), `markExpired`; plus `AA/repositories/PrismaAssistantDelegationRepository.test.ts` using prismock
- [X] T020 [P] Implement `AA/repositories/PrismaAssistantAccessSettingsRepository.ts`: `get()` returning defaults when the row is missing and `upsert({ … , updatedById })` on `where { id: 1 }` (data-model.md `AssistantAccessSettings.id`, `AssistantAccessSettings.maxLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowedChatHosts`, `AssistantAccessSettings.updatedById`), plus a prismock test
- [X] T021 [P] Implement `AA/repositories/PrismaAssistantActivityRepository.ts`: `create`, `findManyByPrincipalId({ since, cursor, limit, assistantId? })` on index `(principalId, createdAt)`, `countBySurfaceBetween`, `deleteOlderThan` (data-model.md `AssistantActivityLog.*`), plus a prismock test
- [X] T022 [P] Implement `AA/services/AssistantActivityService.ts`: `record({ principalId, assistant, delegationId, surface, action, entityType, entityId })` storing the snapshot in `AssistantActivityLog.assistantName`, storing ids only in `AssistantActivityLog.entityId` (never input payloads, data-model.md), and calling `touchLastActivity`; plus `AA/services/AssistantActivityService.test.ts`
- [X] T023 [P] Implement `AA/services/DelegationAccessService.ts`: `assertCanAct({ assistantId, ownerId, action })` (requires an `ACTIVE` delegation **from that owner**, flag on via uncached `FeaturesRepository.checkIfFeatureIsEnabledGlobally`, both users unlocked, `effectiveLevel` permits the action; throws `ErrorWithCode` `FORBIDDEN not_an_assistant_of_owner`), `getEffectiveLevel(delegation)`, `listAllowedPrincipalIds(assistantId)`, and `isFeatureEnabled()`; plus `AA/services/DelegationAccessService.test.ts` covering the A3 cross-principal case (FR-022, research.md R9, R20)
- [X] T024 Create `AA/di/tokens.ts` (`ASSISTANT_ACCESS_DI_TOKENS`), register it in `packages/features/di/tokens.ts`, and add `*.module.ts`/`*.container.ts` for the repositories and services from T019–T023 following `agents/rules/patterns-dependency-injection.md` (`bindModuleToClassOnToken`, `moduleLoader`)

### Outbound request utility (PR 2, no dependency on PR 1)

- [X] T025 [P] Implement `packages/lib/net/destinationPolicy.ts`: classify resolved IPs with `ipaddr.js` (normalize IPv4-mapped IPv6); always block unspecified, loopback, link-local (incl. 169.254.169.254, fd00:ec2::254), multicast, broadcast, reserved, `metadata.google.internal`/`metadata` and the instance's own addresses (from `WEBAPP_URL`, `NEXT_PUBLIC_WEBSITE_URL`); allow private/unique-local/CGNAT only for exact allowlisted hostnames or allowlisted CIDRs; `parseAllowlistEntry()` validating a hostname or CIDR; reason keys `blocked_address`, `internal_not_allowed`, `https_required`, `dns_failed` (research.md R13, FR-033)
- [X] T026 [P] Write `packages/lib/net/destinationPolicy.test.ts` covering each blocked class, IPv4-mapped IPv6, allowlisted host, allowlisted CIDR, and `http:` allowed only for allowlisted internal destinations
- [X] T027 Implement `packages/lib/net/safeOutboundRequest.ts` with only `node:http`, `node:https` and `node:dns`: `dns.lookup(host, { all: true })`, every address must pass `destinationPolicy`, connection pinned through the request `lookup` option, manual redirects (≤ 3, each re-checked; POST kept only on 307/308), 5 s connect / 10 s total timeouts, request body ≤ 32 KB, response read to ≤ 2 KB then socket destroyed, control characters stripped; returns `{ status, bodyPreview, latencyMs }` or `{ errorKey }` (research.md R13, FR-033, FR-034)
- [X] T028 Write `packages/lib/net/safeOutboundRequest.test.ts` with a local `http.createServer` sink and a mocked `dns.lookup`: DNS-rebinding (second resolution differs) still connects to the validated IP, redirect to 169.254.169.254 refused, 4th redirect refused, oversized body truncated to 2 KB, timeout returns `errorKey`

### tRPC shell (PR 5 prerequisite)

- [X] T029 Create `AAR/_router.ts` with a `flagGatedProcedure` (uncached flag check, `NOT_FOUND` when off) and empty sub-routers `principal`, `join`, `assistant`, `inbox`, `actingAs`, `actionLink`, `admin`; mount it as `assistantAccess` in `packages/trpc/server/routers/viewer/_router.tsx`; add `"assistantAccess"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`; add `apps/web/pages/api/trpc/assistantAccess/[trpc].ts` (contracts/trpc-assistant-access.md conventions)
- [X] T030 [P] Create `packages/emails/assistant-access-email-service.ts` exporting one send function per template, using the instance's existing sender (FR-039, research.md R19). Each user story adds its own templates and send functions to it.

**Checkpoint**: The schema is migrated, the flag exists (off) and the shared services compile and are tested. User story work can now begin.

---

## Phase 3: User Story 1 – Principal invites an assistant and the assistant joins (Priority: P1) 🎯 MVP

**Goal**: A principal invites by email at a level with an optional label. The assistant joins by matching link (instantly) or by mismatched link or code (after the principal confirms). The principal manages pending invitations and active assistants' level and label. (PR 4, PR 5, PR 6)

**Independent Test**: With the flag on, `pro` invites `maria@example.com` at Bookings with label "Front desk". Maria joins by link and becomes active. `free` joins a second invitation by code and becomes active after `pro` confirms. Both receive the expected emails (quickstart.md Scenarios 1–3).

### Tests for User Story 1 ⚠️

- [X] T031 [P] [US1] Write `AA/services/AssistantInvitationService.test.ts` covering: invite (self-invite against primary and verified secondary emails refused, `level > maxLevel` refused, limit refused, 20/24 h invite limit), matched-link join → `ACTIVE` with `joinMethod LINK_MATCHED`, mismatched link → `AWAITING_CONFIRMATION`, code → `AWAITING_CONFIRMATION`, confirm, reject (rotated token and code, new 14-day expiry), resend (old token and code stop working), cancel, expired derived state, consumed invitation (`count === 0` → unavailable), self-join and duplicate refused, the 5-failures-per-15-min account lock and the instance pause, all without Unkey configured
- [X] T032 [P] [US1] Write `AAR/principal/principal.router.test.ts` and `AAR/join/join.router.test.ts`: flag off → `NOT_FOUND`; error-code mapping per contracts/trpc-assistant-access.md; `joinCode` only on `PENDING` rows; `previewByToken` never returns `invitedEmail`; `acceptByCode` returns the same `NOT_FOUND invalid_or_expired_code` for wrong, expired and used codes

### Implementation for User Story 1

- [X] T033 [P] [US1] Implement `AA/repositories/PrismaAssistantJoinAttemptRepository.ts`: `create` (data-model.md `AssistantJoinAttempt.userId`, `AssistantJoinAttempt.method` limited to `"CODE"`/`"LINK"`, `AssistantJoinAttempt.success`, `AssistantJoinAttempt.ipHash` from `piiHasher.hash(ip)`; never a code or token), `countFailuresByUserSince`, `oldestFailureByUserSince`, `countFailuresSince` (instance window), `deleteOlderThan`; plus a prismock test
- [X] T034 [P] [US1] Implement `AA/repositories/PrismaAssistantNotificationPreferenceRepository.ts` with `createDefaultForDelegation(delegationId)` (data-model.md defaults: `AssistantNotificationPreference.channelKind` null, `AssistantNotificationPreference.digestEnabled` false, `AssistantNotificationPreference.notifyNewRequest`/`notifyCancellation`/`notifyReschedule` true) and `findByDelegationId`; register in DI (`AA/di/`)
- [X] T035 [US1] Implement `AA/services/AssistantInvitationService.ts` `invite()` and `resend()`/`cancel()`: normalize `AssistantDelegation.invitedEmail` (lower-case, trimmed, `isValidEmail`) and refuse the principal's own primary or verified secondary emails; refuse when `countOpenByPrincipalId >= AssistantAccessSettings.maxAssistantsPerPrincipal` (`assistant_limit_reached`) or `AssistantDelegation.level` above `AssistantAccessSettings.maxLevel` (`level_above_instance_max`); trim `AssistantDelegation.label` to ≤ 60 plain-text chars; set `AssistantDelegation.expiresAt` = now + 14 d and `AssistantDelegation.lastSentAt`; retry join-code unique collisions up to 5 times; enforce 20 invites/24 h per principal plus Unkey `assistantAccess:invite:<userId>`; resend allowed only from `PENDING`/`EXPIRED` and rotates `AssistantDelegation.inviteTokenHash` and `AssistantDelegation.joinCodeLookup`/`AssistantDelegation.joinCodeEncrypted`; cancel allowed from `PENDING`, `EXPIRED`, `AWAITING_CONFIRMATION` → `CANCELLED`; log `invite.created|resent|cancelled` (data-model.md § state transitions, research.md R2–R4, FR-005, FR-006, FR-010–FR-012)
- [X] T036 [US1] Add `previewByToken()`, `acceptByToken()` and `acceptByCode()` to `AA/services/AssistantInvitationService.ts`: treat `PENDING` with `expiresAt < now` as `EXPIRED`; refuse self-joins (`self_join`) and existing active pairs (`already_assistant`); activate immediately only when the user's email is verified and the primary or a verified secondary email equals `AssistantDelegation.invitedEmail` case-insensitively (set `AssistantDelegation.joinMethod` = `LINK_MATCHED`, `AssistantDelegation.acceptedAt`, `AssistantDelegation.assistantId`, and create the default preference via T034); otherwise move to `AWAITING_CONFIRMATION` with `AssistantDelegation.requestedById` and `AssistantDelegation.requestMethod` (`LINK_CONFIRMED`/`CODE_CONFIRMED`); clear `inviteTokenHash`, `joinCodeLookup` and `joinCodeEncrypted` on leaving `PENDING`; use conditional `transitionStatus`; for codes, check the account lock (5 failures/15 min) and the instance pause (100 failures/60 min → 15 min pause, `join-code.instance-lock` error log) **before** lookup; record every attempt in `AssistantJoinAttempt` and log `join.attempt` with outcome (research.md R3, R4, FR-007–FR-009, FR-012, FR-013)
- [X] T037 [US1] Add `confirmJoin()` and `rejectJoin()` to `AA/services/AssistantInvitationService.ts`: confirm `AWAITING_CONFIRMATION` → `ACTIVE` with `assistantId = requestedById`, `AssistantDelegation.joinMethod` = `AssistantDelegation.requestMethod`, `acceptedAt` set, default preference created, `CONFLICT already_assistant` when the partial unique index or `findActivePair` hits; reject → `PENDING` with rotated token and code, `expiresAt` reset, `requestedById`/`requestMethod` cleared; log `join.confirmed|rejected` (FR-008)
- [X] T038 [US1] Implement `AA/services/AssistantDelegationService.ts` `updateDelegation({ principalId, delegationUuid, level?, label? })`: only `ACTIVE`, new `AssistantDelegation.level` ≤ `AssistantAccessSettings.maxLevel`, `AssistantDelegation.label` trimmed ≤ 60 or null; log `level.changed` (FR-016, FR-018) and register it in DI
- [X] T039 [US1] Implement `toPrincipalDto()`/`toAssistantDto()` mappers in `AA/lib/delegationDtoMapper.ts` that produce `AssistantDelegationForPrincipalDto` (decrypted `joinCode` only for `PENDING`, `effectiveLevel`, `channelKind` only, never `webhookUrl`) and `AssistantDelegationForAssistantDto` (data-model.md § Application DTOs; spec "webhook address visibility")
- [X] T040 [P] [US1] Add email templates following the `TeamInviteEmail` pattern: `packages/emails/templates/assistant-invite-email.ts` + `packages/emails/src/templates/AssistantInviteEmail.tsx` (principal name, level, label, Join link, expiry; **no join code**), `assistant-activated-email.ts` + `AssistantActivatedEmail.tsx`, `assistant-awaiting-confirmation-email.ts` + `AssistantAwaitingConfirmationEmail.tsx`, `assistant-confirmation-rejected-email.ts` + `AssistantConfirmationRejectedEmail.tsx`; export them in `packages/emails/src/templates/index.ts` and add the send functions to `packages/emails/assistant-access-email-service.ts` (contracts/notifications.md §6, FR-014, FR-039)
- [X] T041 [US1] Wire the emails from T040 into `AssistantInvitationService` (invite and resend → invite email; activation → activated email to principal; awaiting → awaiting email to principal; reject → rejected email to requester)
- [X] T042 [US1] Implement `AAR/principal/` handlers and schemas (`list`, `invite`, `resend`, `cancelInvite`, `confirmJoin`, `rejectJoin`, `updateDelegation`), thin and calling DI containers, with Zod inputs and outputs per contracts/trpc-assistant-access.md § `assistantAccess.principal.*`; `list` returns `{ active, pending, awaitingConfirmation, expired, limits: { max, used, maxLevel } }`
- [X] T043 [US1] Implement `AAR/join/` handlers (`previewByToken` with a 43-char base64url token, `acceptByToken`, `acceptByCode` with `/^\d{6}$/`) and `AAR/assistant/listPrincipals` per contracts/trpc-assistant-access.md, passing the request IP for `AssistantJoinAttempt.ipHash`
- [X] T044 [P] [US1] Add the `assistant_access_*` i18n keys for Settings → Assistants, invitation and join pages, the four US1 emails and every US1 error key to `packages/i18n/locales/en/common.json` (FR-044)
- [X] T045 [P] [US1] Create tRPC hooks `AAW/hooks/usePrincipalAssistants.ts` and `AAW/hooks/useJoinInvitation.ts`
- [X] T046 [US1] Build `AAW/components/InviteAssistantDialog.tsx` (email, level limited to `limits.maxLevel`, optional label ≤ 60) and `AAW/views/assistants-view.tsx` (sections Active with level/label edit, Pending with code + expiry + Resend/Cancel, Awaiting your confirmation with requester name + email + Confirm/Reject, Expired with Resend; "capped by your administrator" hint when `effectiveLevel < level`), using `@calcom/ui/components/*` direct imports
- [X] T047 [P] [US1] Build `AAW/views/join-code-view.tsx` (6-digit code entry, locked message on `TOO_MANY_REQUESTS`) and `AAW/views/join-link-view.tsx` (preview state VALID/EXPIRED/UNAVAILABLE, a Join button that calls `acceptByToken`, never mutating on load, "Switch back to join" when acting-as, notification-preferences link on success)
- [X] T048 [P] [US1] Build `AAW/views/people-i-assist-view.tsx` listing `assistant.listPrincipals` (principal, effective level, label, since). US4 and US5 extend it.
- [X] T049 [US1] Create the pages `PAGES/settings/(settings-layout)/assistants/page.tsx`, `…/assistants/join/page.tsx` and `…/assistants/people-i-assist/page.tsx` (session required, `notFound()` when the flag is off, redirect to `/bookings/upcoming` while acting-as), and `PAGES/assistants/join/[token]/page.tsx` (unauthenticated → `redirect("/auth/login?callbackUrl=<WEBAPP_URL>/assistants/join/<token>")`) per contracts/http-routes.md
- [X] T050 [US1] Add the "Assistants" tab group (Assistants, People I assist, Join with a code; Activity is added in US5) to `PAGES/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, visible only when the flag is on (research.md R23)

**Checkpoint**: US1 is fully functional and testable on its own. Password sharing is no longer needed.

---

## Phase 4: User Story 2 – Assistant handles every principal's requests from one inbox (Priority: P1)

**Goal**: One inbox across all principals with owner-scoped booking actions, recorded as "‹assistant› on behalf of ‹principal›" in emails, booking history and activity. (PR 7, PR 8, PR 9, PR 10)

**Independent Test**: Maria has active delegations from `pro` and `free`. She confirms one pending row and declines the other with a reason. Attendee emails and booking history name Maria. A direct `inbox.confirm` on a third user's booking returns `FORBIDDEN` (quickstart.md Scenario 4).

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Write `AA/services/AssistantBookingActionService.test.ts`: every action (confirm, decline, cancel, requestReschedule, addGuests, editLocation, markNoShow) refused without an active delegation from `booking.userId` (A3 case) and after revocation (stale page); success path passes `assistantActor`, writes `AssistantActivityLog` (surface `INBOX`) and a `BookingAudit` with actor = assistant and `context.onBehalfOf`; a concurrent second confirm gets `already_handled`
- [X] T052 [P] [US2] Write `AA/services/AssistantInboxService.test.ts` and `AAR/inbox/inbox.router.test.ts`: client `principalIds` intersected with allowed ids (foreign ids silently dropped); buckets NEEDS_ACTION (default), TODAY, UPCOMING, CANCELLED (last 7 days); `hasPrincipals` false for non-assistants; cursor pagination
- [X] T053 [P] [US2] Write `packages/features/booking-audit/lib/service/BookingAuditViewerService.test.ts` cases for the "by ‹assistant› (assistant)" attribution and an email-template test that renders the `assistant_access_action_on_behalf` line only when `calEvent.assistantActor` is set

### Implementation for User Story 2

- [X] T054 [P] [US2] Render "by ‹assistant› (assistant)" when `context.assistantSurface` is present in `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts`, and show the booking-history tab when **either** `booking-audit` or `assistant-access` is enabled in `apps/web/modules/booking-audit/components/BookingHistory.tsx` and its gating caller (research.md R10)
- [X] T055 [P] [US2] Add `packages/emails/src/components/AssistantOnBehalfLine.tsx` and render it, when `calEvent.assistantActor` is set, in the attendee templates for scheduled/confirmed, declined, cancelled, rescheduled, request-reschedule, location-changed and add-guests in `packages/emails/src/templates/` (research.md R11, FR-023)
- [X] T056 [US2] Add a conditional status claim (`updateMany where { id, status: PENDING }`, `ErrorWithCode` "already handled" when count is 0) before confirm/reject side effects in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, and accept an optional actor/audit-context argument that is forwarded into the audit producer (research.md R9 concurrency)
- [X] T057 [P] [US2] Add the generic `findManyByUserIdsIncludeAttendeesAndEventType({ userIds, statuses, startAfter, startBefore, cancelledSince, cursor, limit })` to `packages/features/bookings/repositories/BookingRepository.ts` (owned bookings only, `select` only, cursor pagination), with a test in the existing repository test file (research.md R12)
- [X] T058 [US2] Implement `AA/services/AssistantBookingActionService.ts`: load the owner from `booking.userId`, call `DelegationAccessService.assertCanAct`, then invoke the existing handler **as the owner** (confirm/decline via `confirmHandler`, `handleCancelBooking`, request-reschedule, add-guests, edit-location, mark-no-show handlers) with `CalendarEvent.assistantActor`; write `BookingAudit` through `BookingAuditTaskerProducerService` (actor = assistant, `context = { onBehalfOf, assistantDelegationId, assistantSurface }`, `source` WEBAPP or MAGIC_LINK) and `AssistantActivityService.record` with data-model.md `AssistantActivityLog.surface` = `INBOX`/`CHAT_LINK`/`DIGEST_LINK` and the matching `AssistantActivityLog.action` (`BOOKING_*`); register in DI (research.md R9–R11, FR-021–FR-023)
- [X] T059 [US2] Implement `AA/services/AssistantInboxService.ts` `hasPrincipals()` and `list({ assistantId, principalIds?, bucket, dateFrom?, dateTo?, cursor, limit })`: `userIds` = allowed ids ∩ filter, bucket → status/time filters, map rows to `AssistantInboxRowDto` with the principal `{id, name, avatarUrl}` and `allowedActions` from that principal's effective level; register in DI (research.md R12, FR-019–FR-021)
- [X] T060 [US2] Implement `AAR/inbox/` handlers `hasPrincipals`, `list`, `confirm`, `decline`, `cancel`, `requestReschedule`, `addGuests`, `editLocation`, `markNoShow` and `rescheduleUrl` with the Zod inputs from contracts/trpc-assistant-access.md § `assistantAccess.inbox.*`; map `not_an_assistant_of_owner` → `FORBIDDEN` and `already_handled` → `CONFLICT`
- [X] T061 [US2] Record reschedules started from the inbox: in the booker reschedule path (`packages/features/bookings/lib/handleNewBooking` reschedule branch, or `BookingEventHandlerService.onBookingRescheduled`), when the **authenticated session user** has an active delegation from the booking owner, write `AssistantActivityLog` `BOOKING_RESCHEDULED` (surface `INBOX`). Never trust the `rescheduledBy` query value (contracts/trpc-assistant-access.md `rescheduleUrl`)
- [X] T062 [P] [US2] Add the inbox i18n keys (`assistant_access_inbox_*`, `assistant_access_action_on_behalf`, error keys) to `packages/i18n/locales/en/common.json`
- [X] T063 [P] [US2] Create the tRPC hook `AAW/hooks/useAssistantInbox.ts` (list + mutations with invalidation, refetch on window focus so revoked principals disappear)
- [X] T064 [US2] Build `AAW/components/InboxFilters.tsx` (principal multi-select, status bucket defaulting to Needs action, date range) and `AAW/components/InboxRow.tsx` (principal avatar + name, booking summary, actions limited to `allowedActions`, decline-with-reason and cancel-reason dialogs, add-guests and change-location dialogs, reschedule via `rescheduleUrl`)
- [X] T065 [US2] Build `AAW/views/inbox-view.tsx` (Inbox tab, empty "not an assistant" state, error toast on refused actions) and `PAGES/assistant-inbox/page.tsx` (session required, `notFound()` when the flag is off, refused while acting-as)
- [X] T066 [US2] Add the "Assistant Inbox" top-level item to `getNavigationItems()` in `apps/web/modules/shell/navigation/Navigation.tsx`, shown only when the flag is on and `assistantAccess.inbox.hasPrincipals` is true (research.md R23, US2-6)

**Checkpoint**: US1 and US2 deliver the MVP. Assistants can work every principal's requests without acting-as.

---

## Phase 5: User Story 3 – Assistant acts as the principal within the granted level (Priority: P2)

**Goal**: Act as a principal through a separate encrypted cookie, re-checked on every request, with deny-by-default server enforcement via procedure `meta.actingAs`, page opt-in and a banner. (PR 11, PR 12, PR 13)

**Independent Test**: Maria (Bookings & availability from `pro`) acts as `pro`, edits a schedule, is redirected from `/event-types`, and gets `FORBIDDEN` on `eventTypesHeavy.update`, `me.updateProfile`, `apiKeys.create`, `auth.changePassword` and `admin.*`. Revocation takes effect on the next request (quickstart.md Scenario 5).

### Tests for User Story 3 ⚠️

- [X] T067 [P] [US3] Write `AA/services/ActingAsResolver.test.ts`: returns `null` (and signals cookie clear + `acting-as.refused` log) for flag off, bad or old cookie version, `cookie.assistantId !== token.sub`, non-`ACTIVE` delegation, locked or missing user, and token with `impersonatedBy`; returns context with `effectiveLevel` capped by `AssistantAccessSettings.maxLevel`
- [X] T068 [P] [US3] Write `packages/trpc/server/middlewares/actingAsPolicy.test.ts`: a snapshot of every procedure in `appRouter` and in each separately mounted router with its `meta.actingAs`; for each level, the highest allowed procedure succeeds and one from the next level returns `FORBIDDEN`; for each FR-028 category one direct call returns `FORBIDDEN`; revocation (revoke, lock, flag off) → next call `FORBIDDEN` or served as the assistant for `"self"`; `ctx.user.role` is `USER` when acting as an admin principal (contracts/acting-as-policy.md § Acceptance tests)
- [X] T069 [P] [US3] Write masking tests in `packages/trpc/server/routers/viewer/availability/user.handler.test.ts` and `calendarOverlay.handler.test.ts`: in acting-as mode no title, description, location or attendees leave for external events (research.md R22, FR-040)

### Implementation for User Story 3

- [X] T070 [P] [US3] Implement `AA/lib/actingAsCookie.ts`: cookie name `calcom.acting-as`, `encodeActingAsCookie({ delegationId, assistantId })` = `symmetricEncrypt(JSON.stringify({ v: 1, delegationId, assistantId, issuedAt }))`, `decodeActingAsCookie()` returning `null` on any failure, and cookie options (`HttpOnly`, `Secure` when `WEBAPP_URL` is https, `SameSite=Lax`, `Path=/`, max age = session max age), plus tests (contracts/http-routes.md § Cookie)
- [X] T071 [US3] Implement `AA/services/ActingAsResolver.ts` `resolve({ token, cookieValue })`: one repository query (`findActiveByIdIncludeUsers`) plus one uncached flag check; enforces contracts/acting-as-policy.md preconditions 1–5; returns `ActingAsContext { delegationId, delegationUuid, effectiveLevel, principal, assistant }` or `null` with a reason; register in DI (research.md R6, FR-029, FR-031)
- [X] T072 [US3] Expose a hook in `packages/features/auth/lib/userFromSessionUtils.ts` that loads the principal through the same `getUserFromSession` path for a given user id, so the tRPC middleware can build the principal's `ctx.user` (plan.md § existing files modified)
- [X] T073 [US3] Change `initTRPC` to `initTRPC.context<…>().meta<TrpcProcedureMeta>()` in `packages/trpc/server/trpc.ts` with `type TrpcProcedureMeta = { actingAs?: { minLevel: AssistantAccessLevelDto; activity?: ActivityAction } | "self" }` (research.md R7)
- [X] T074 [US3] Add acting-as enforcement to `isAuthed` in `packages/trpc/server/middlewares/sessionMiddleware.ts`: when the cookie is present, resolve the context **after** the session LRU and either serve as the principal (`ctx.user` = principal, `role` forced to `USER`, `ctx.actingAs` set) when `effectiveLevel ≥ meta.actingAs.minLevel`, serve as the assistant for `"self"`, or throw `FORBIDDEN assistant_access_not_allowed_in_acting_as` and log `acting-as.refused` with procedure and reason (never input); after a successful mutation with `meta.actingAs.activity`, call `AssistantActivityService.record` with surface `ACTING_AS` (research.md R6, R7, R10, FR-027, FR-029, FR-030)
- [X] T075 [P] [US3] Add `travelSchedules.create` and `travelSchedules.delete` procedures (write `TravelSchedule` rows for `ctx.user` only) in `packages/trpc/server/routers/viewer/travelSchedules/` with Zod schemas and tests (research.md R8)
- [X] T076 [US3] Tag the booking procedures with `.meta({ actingAs: { minLevel: "BOOKINGS", activity? } })` per contracts/acting-as-policy.md: `bookings.{get,find,getBookingDetails,getBookingAttendees,getBookingHistory,confirm,requestReschedule,editLocation,addGuests}`, `loggedInViewer.markNoShow`, `me.{bookingUnconfirmedCount,get}` and `slots.{getSchedule,isAvailable,reserveSlot,removeSelectedSlotMark}` in their router files under `packages/trpc/server/routers/viewer/`; forward `ctx.actingAs` into the confirm handler audit (actor = principal, `context.impersonatedBy` = assistant uuid, `assistantSurface: "ACTING_AS"`)
- [X] T077 [US3] Tag the availability procedures at `BOOKINGS_AVAILABILITY` per contracts/acting-as-policy.md: `availability.{list,user,calendarOverlay}`, `availability.schedule.{get,getScheduleByUserId,getAllSchedulesByUserId,getScheduleByEventSlug,create,update,delete,duplicate,bulkUpdateToDefaultAvailability}`, `holidays.*` (listed ones), `travelSchedules.{get,create,delete}`, `ooo.{outOfOfficeEntriesList,outOfOfficeReasonList,outOfOfficeCreateOrUpdate,outOfOfficeEntryDelete}`, each with its `activity` action
- [X] T078 [US3] Tag the event-type and calendar procedures at `FULL` per contracts/acting-as-policy.md: `eventTypes.{getByViewer,getUserEventGroups,getEventTypesFromGroup,list,getHashedLink,getHashedLinks,bulkEventFetch,delete,bulkUpdateToDefaultLocation}`, `eventTypesHeavy.{create,duplicate,update}`, `loggedInViewer.eventTypeOrder`, `calendars.connectedCalendars`; and tag `"self"` on `i18n.get`, `timezones.*`, `features.{map,list}`, `me.{getUserTopBanners,shouldVerifyEmail}`
- [X] T079 [US3] Mask external events when `ctx.actingAs` is set: use `mode: "slots"` in `packages/trpc/server/routers/viewer/availability/user.handler.ts` and null `title`, `description`, `location` and `attendees` in `calendarOverlay.handler.ts` (research.md R22, F15)
- [X] T080 [US3] Return a reduced DTO from `me.get` when `ctx.actingAs` is set (no `identityProvider`, `twoFactorEnabled`, secondary emails, `metadata`, API or app data) in `packages/trpc/server/routers/viewer/me/get.handler.ts`
- [X] T081 [US3] Implement `AAR/actingAs/` `current` (returns `ActingAsContextDto | null`) and `listPrincipals` (always the assistant's own active delegations, never the principal's) with `meta.actingAs = "self"` (FR-024, no chaining), then update the T068 snapshot
- [X] T082 [US3] Implement `apps/web/app/api/assistant-access/acting-as/route.ts` `POST` (checks in the order: CSRF, session, flag, no `impersonatedBy`, `ACTIVE` delegation with `assistantId === session.user.id`, neither user locked; ignores any current cookie for authorization; sets the cookie; logs `ACTING_AS_STARTED` and `ACTING_AS_ENDED` for the previous principal on switch) and `DELETE` (always clears the cookie, logs `ACTING_AS_ENDED` when valid), returning 404 when the flag is off except for `DELETE` (contracts/http-routes.md), with a route test
- [X] T083 [US3] Implement `AA/lib/getActingAsAwareSession.ts` `getActingAsAwareSession({ requiredLevel })` for `page.tsx` and route handlers: returns the principal's session when acting-as at a sufficient level, `redirect("/bookings/upcoming")` when the level is insufficient, and the assistant's session otherwise (research.md R6 §2)
- [X] T084 [US3] Opt the allowlisted pages in via `getActingAsAwareSession` in their `page.tsx` files: `/bookings/[status]`, `/booking/[uid]`, `/reschedule/[uid]` (gSSP variant) at `BOOKINGS`; `/availability`, `/availability/[schedule]`, `/availability/troubleshoot`, `/settings/my-account/out-of-office` at `BOOKINGS_AVAILABILITY`; `/event-types`, `/event-types/[type]`, `/settings/my-account/calendars` at `FULL` (hide connect, disconnect and destination controls when acting-as) (contracts/acting-as-policy.md § Page allowlist)
- [X] T085 [US3] Opt `apps/web/app/api/availability/calendar/route.ts` in at `FULL` (logs `SELECTED_CALENDARS_UPDATED`) and `/api/cancel` in at `BOOKINGS` (audit `impersonatedBy` = assistant, logs `BOOKING_CANCELLED`), unchanged without acting-as (contracts/acting-as-policy.md § Non-tRPC routes)
- [X] T086 [US3] Extend `apps/web/proxy.ts`: when `calcom.acting-as` is present and the path is outside the prefix allowlist (`/bookings`, `/booking/`, `/reschedule/`, `/availability`, `/event-types`, `/settings/my-account/out-of-office`, `/settings/my-account/calendars`, `/auth/logout`, `/assistants/action/`) → `302 /bookings/upcoming`; delete the cookie on `/auth/logout`
- [X] T087 [P] [US3] Build `AAW/components/ActingAsBanner.tsx` ("Acting as ‹name› · ‹level› · Switch back") and register it in `apps/web/modules/shell/banners/LayoutBanner.tsx` and `useBanners.ts`
- [X] T088 [P] [US3] Build `AAW/components/ActAsMenu.tsx` (Act as → principals from `actingAs.listPrincipals`, Switch back, using `POST/DELETE /api/assistant-access/acting-as` with the CSRF token) and add it to `apps/web/modules/shell/user-dropdown/UserDropdown.tsx`; hide navigation items outside the level while acting-as
- [X] T089 [P] [US3] Add the acting-as i18n keys (banner, menu, `assistant_access_not_allowed_in_acting_as`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Acting-as works within each level, everything outside the level is refused by the server, and revocation applies on the next request.

---

## Phase 6: User Story 4 – Assistant receives requests in team chat and acts on them (Priority: P2)

**Goal**: Per-delegation chat channels with a destination-checked sample, one message per opted-in assistant per event, retries, delegation-bound Accept/Decline links that never act on GET, and a 07:00 digest. (PR 14, PR 15)

**Independent Test**: Maria sets a Mattermost webhook for `pro`. A new request produces exactly one message. Fetching Accept with `curl` changes nothing; clicking Accept confirms it as Maria on behalf of `pro`. After removal, nothing more is sent and old links show "no longer an assistant" (quickstart.md Scenarios 6–7).

### Tests for User Story 4 ⚠️

- [X] T090 [P] [US4] Write `AA/lib/chat/formatters/formatters.test.ts`: payload shape per channel kind (contracts/notifications.md §3), escaping of `<!channel>`, `@here`/`@all`, Markdown links and HTML, only `showInAssistantNotifications` answers included, value (300) and block (1,500) truncation, generic JSON `version: 1`
- [X] T091 [P] [US4] Write `AA/services/AssistantActionLinkService.test.ts`: preview never mutates; submit claims atomically; re-validation failures roll back the claim; states `ALREADY_HANDLED`, `EXPIRED`, `NO_LONGER_ASSISTANT`, `INVALID`; revoked links refused; result attributed to the assistant on behalf of the principal
- [X] T092 [P] [US4] Write `AA/services/AssistantChatDeliveryService.test.ts` and `AA/services/AssistantNotificationProducerService.test.ts`: one task per (delegation, booking, event, updatedAt) and idempotent re-enqueue; only first occurrence of recurring series; re-check before each attempt (flag, delegation active, preference); retries at +2 and +8 min (t0, ~2 min, ~10 min), no retry on 4xx or policy refusal, `chat.delivery-failed` after attempt 3; no webhook URL in logs
- [X] T093 [P] [US4] Write `AA/services/AssistantDigestService.test.ts`: only assistants whose local hour is 7; one email across all digest-enabled principals; nothing sent when empty but `lastDigestSentAt` updated; no re-send within 20 h

### Implementation for User Story 4

- [X] T094 [P] [US4] Add the "show in notifications" toggle to the booking-field editor in `apps/web/modules/form-builder/` (writes the booking field's `showInAssistantNotifications`, data-model.md § "Booking fields JSON"), visible only when the flag is on (research.md R15)
- [X] T095 [P] [US4] Implement `AA/lib/chat/ChatMessageFormatter.ts` (interface, shared `ChatMessageInput` with headline, title, when, principal, attendee, answers, links, and the `ChatMessageFormatterFactory` keyed by data-model.md `AssistantNotificationPreference.channelKind`) and `AA/lib/chat/escape.ts` (per-kind escaping per contracts/notifications.md §2)
- [X] T096 [P] [US4] Implement the formatters in `AA/lib/chat/formatters/`: `SlackFormatter.ts`, `MattermostFormatter.ts`, `RocketChatFormatter.ts`, `ZulipFormatter.ts`, `GoogleChatFormatter.ts`, `MsTeamsFormatter.ts` (Adaptive Card 1.4, links only through `Action.OpenUrl`), `GenericJsonFormatter.ts` (contracts/notifications.md §3)
- [X] T097 [US4] Extend `AA/repositories/PrismaAssistantNotificationPreferenceRepository.ts` with `update`, `findOptedInActiveByPrincipalId({ principalId, event })`, `setLastSampleSentAt` and `setLastDigestSentAt`; add `AA/repositories/PrismaAssistantActionLinkRepository.ts` with `create`, `findByTokenHash`, `claim({ tokenHash, action, now })` (`updateMany where usedAt null, revokedAt null, expiresAt > now`), `unclaim`, `revokeOpenByDelegationId`, `deleteExpiredBefore`; register both in DI
- [X] T098 [US4] Implement `AA/services/AssistantNotificationSettingsService.ts`: `updateNotifications()` validates the URL with `destinationPolicy` + DNS at save time (≤ 2,048 chars), stores `AssistantNotificationPreference.webhookUrlEncrypted` via `symmetricEncrypt` and `AssistantNotificationPreference.webhookHostHash` (SHA-256 of the host), and updates `notifyNewRequest`, `notifyCancellation`, `notifyReschedule`, `digestEnabled`; `sendSample()` enforces 5 per 10 min (Unkey `assistantAccess:sample:<userId>`) **and** the 30-second gap via `AssistantNotificationPreference.lastSampleSentAt`, formats the fixed sample booking, sends with `safeOutboundRequest` and returns `{ ok, status, bodyPreview ≤ 2,048 chars, errorKey, latencyMs }` (FR-032–FR-034); register in DI
- [X] T099 [US4] Implement `AA/services/AssistantActionLinkService.ts`: `issue({ delegationId, bookingId, surface })` with data-model.md `AssistantActionLink.surface` ∈ `CHAT_LINK`/`DIGEST_LINK` and `AssistantActionLink.expiresAt` = min(now + 7 d, booking start); `preview(token)` (read-only); `submit({ token, action, reason?, ipHash })` that claims (setting `AssistantActionLink.usedAt` and `AssistantActionLink.usedAction` = `"ACCEPT"`/`"DECLINE"`), re-validates delegation (active, effective level ≥ `BOOKINGS`, flag, unlocked) and booking (still `PENDING`, start in the future), calls `AssistantBookingActionService` with that surface, and rolls back the claim on failure in the same transaction; logs `action-link.used|refused` (research.md R17, FR-037)
- [X] T100 [US4] Implement `AA/services/AssistantChatDeliveryService.ts` `deliver({ delegationId, bookingUid, event, attempt })`: re-check flag, delegation `ACTIVE`, both users unlocked, preference opt-in and channel; build `ChatMessageInput` (principal's time zone via `Intl.DateTimeFormat` with the assistant's locale; attendee + "+N more"; answers only for `showInAssistantNotifications` fields; Accept/Decline links from `AssistantActionLinkService.issue` for `NEW_REQUEST` and pending `RESCHEDULE`; reschedule and cancel links always); send with `safeOutboundRequest`; success rules per kind; on retryable failure (network, 429, 5xx) with attempt < 3, enqueue the next attempt with `scheduledAt = now + [2, 8] min`; log `chat.delivered`/`chat.delivery-failed`/`chat.destination-refused` with hostHash only (contracts/notifications.md §4, FR-035, FR-036)
- [X] T101 [US4] Register the legacy tasker task `assistantChatNotification` (payload ids only: `delegationId`, `bookingUid`, `event`, `attempt`) in `AA/lib/tasker/assistantChatNotification.ts` and in the task map under `packages/features/tasker/` (research.md R16)
- [X] T102 [US4] Implement `AA/services/AssistantNotificationProducerService.ts` `onBookingEvent({ bookingUid, event })`: if the flag is on, select the owner's active delegations whose preference opts in and has a channel; skip non-first recurring occurrences; enqueue one task each with `referenceUid = "aa:<delegationId>:<bookingUid>:<event>:<bookingUpdatedAtMs>"`; register in DI
- [X] T103 [US4] Call the producer from `packages/features/bookings/lib/onBookingEvents/BookingEventHandlerService.ts` (`onBookingCreated` → `NEW_REQUEST` when `PENDING` or `NEW_BOOKING` when `ACCEPTED`; `onBookingRescheduled` → `RESCHEDULE`) with its DI module updated, from `packages/features/bookings/lib/handleBookingRequested.ts` (`NEW_REQUEST`), and from `packages/features/bookings/lib/handleCancelBooking.ts` and the request-reschedule handler (`CANCELLATION`); failures must never break the booking flow (contracts/notifications.md §1)
- [X] T104 [US4] Implement `AAR/assistant/` `updateNotifications` and `sendSample`, and `AAR/actionLink/` `preview` and `submit` as `publicProcedure` with Unkey `core` rate limiting per hashed IP (contracts/trpc-assistant-access.md)
- [X] T105 [P] [US4] Build `AAW/components/NotificationPreferencesDialog.tsx` (channel kind, webhook URL shown in full only to the assistant, event toggles, digest toggle, shared-channel warning that anyone in the channel can use the links) and `AAW/components/SampleResultDialog.tsx` (HTTP status plus ≤ 2 KB body as plain text, never as HTML), and open the dialog from `AAW/views/people-i-assist-view.tsx` and after a successful join in `AAW/views/join-link-view.tsx`
- [X] T106 [US4] Build `AAW/views/action-link-view.tsx` (state messages, Accept and Decline buttons with optional reason, `intent` only preselects) and the public page `PAGES/assistants/action/[token]/page.tsx` with `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` and no mutation on GET (contracts/http-routes.md)
- [X] T107 [US4] Add `packages/emails/templates/assistant-digest-email.ts` + `packages/emails/src/templates/AssistantDigestEmail.tsx` (grouped per principal: Needs action with `DIGEST_LINK` Accept/Decline + Reschedule/Cancel, Today in the principal's time zone, Cancelled since the last digest; HTML-escaped) and export it (contracts/notifications.md §5)
- [X] T108 [US4] Implement `AA/services/AssistantDigestService.ts` `runHourly(now)`: select assistants with ≥ 1 active digest-enabled delegation whose `User.timeZone` local hour is 7 (`Intl.DateTimeFormat`, no Day.js in the loop) and whose `AssistantNotificationPreference.lastDigestSentAt` is older than 20 h; build one email covering all flag-passing principals; skip empty but update `lastDigestSentAt`; log `digest.sent`; return counts (research.md R18, FR-038)
- [X] T109 [US4] Add `apps/web/app/api/cron/assistantDigest/route.ts` (`CRON_API_KEY` via header or `?apiKey=`, else 401; returns `{ ok, digestsSent, skippedEmpty, expiredInvitations, purgedActivity }`), `.github/workflows/cron-assistantDigest.yml` (`"0 * * * *"`, `changeTimeZone` pattern) and an hourly entry in `apps/web/vercel.json`
- [X] T110 [P] [US4] Add the chat, sample, action-link and digest i18n keys to `packages/i18n/locales/en/common.json`

**Checkpoint**: Chat and digest notifications work end to end and are revocable.

---

## Phase 7: User Story 5 – Principal reviews activity and removes or loses an assistant (Priority: P2)

**Goal**: Assistant activity (90 days), immediate removal and leave, and delegations ended when an account is locked or deleted. (Completes PR 4–6 scope for removal; lock hook ships with PR 13 in the plan)

**Independent Test**: Maria performs an inbox action and an acting-as action for `pro`. `pro` sees both in Assistant activity. `pro` removes Maria, and the inbox, open acting-as session, chat links and digest all refuse her (quickstart.md Scenarios 4.7, 5.7, 6.5).

### Tests for User Story 5 ⚠️

- [X] T111 [P] [US5] Write `AA/services/AssistantDelegationService.test.ts` cases for `remove` (`ACTIVE` → `REVOKED`, `REMOVED_BY_PRINCIPAL`), `leave` (`ACTIVE` → `LEFT`, `LEFT_BY_ASSISTANT`), `endAllForUser` (`ACCOUNT_LOCKED`), open action links revoked in the same transaction, correct emails sent, and `principal.activity` returning only the caller's rows from the last 90 days

### Implementation for User Story 5

- [X] T112 [US5] Add `remove()`, `leave()` and `endAllForUser(userId, reason)` to `AA/services/AssistantDelegationService.ts`: conditional `ACTIVE` → `REVOKED`/`LEFT` setting `AssistantDelegation.endedAt` and `AssistantDelegation.endReason` (`REMOVED_BY_PRINCIPAL`, `LEFT_BY_ASSISTANT`, `ACCOUNT_LOCKED`, `ADMIN`) and `AssistantActionLink.revokedAt` on open links in one transaction; log `delegation.ended` (data-model.md § state transitions, FR-017, research.md R20)
- [X] T113 [P] [US5] Add `packages/emails/templates/assistant-removed-email.ts` + `AssistantRemovedEmail.tsx` (to assistant) and `assistant-left-email.ts` + `AssistantLeftEmail.tsx` (to principal), export them, add the send functions to `packages/emails/assistant-access-email-service.ts`, and send them from `remove()`/`leave()`
- [X] T114 [US5] Call `endAllForUser(userId, "ACCOUNT_LOCKED")` from the admin `lockUserAccount` handler (`packages/trpc/server/routers/viewer/admin/`) and from every caller of `UserRepository.lockByEmail` (`packages/features/users/repositories/UserRepository.ts`); the call goes in the callers, because repositories hold no business logic (research.md R20, US5-4)
- [X] T115 [US5] Implement `AA/services/AssistantActivityService.ts` `listForPrincipal({ principalId, cursor, limit, assistantUuid? })` (last 90 days, `AssistantActivityEntryDto` with `bookingTitle` resolved for booking entries) and `AAR/principal/` `remove` and `activity`, plus `AAR/assistant/leave` (contracts/trpc-assistant-access.md)
- [X] T116 [P] [US5] Build `AAW/views/activity-view.tsx` (filter by assistant, surface badges, cursor paging) and `PAGES/settings/(settings-layout)/assistants/activity/page.tsx`; add the Activity tab to the Assistants group in `SettingsLayoutAppDirClient.tsx`
- [X] T117 [US5] Add Remove (with confirmation dialog) to `AAW/views/assistants-view.tsx` and Leave to `AAW/views/people-i-assist-view.tsx`, plus the i18n keys in `packages/i18n/locales/en/common.json`

**Checkpoint**: Principals can audit and revoke, and revocation reaches every surface.

---

## Phase 8: User Story 6 – Assistant checks the principal's free time (Priority: P3)

**Goal**: A Calendar tab in the inbox with the principal's week as free/busy only. (PR 9, PR 10)

**Independent Test**: `pro` has a connected calendar event "Divorce consultation – client X". Maria's Calendar tab for `pro` shows a "Busy" block at that time with no title, description, location or attendees (spec US6).

**Dependency note**: The Calendar tab lives inside the Assistant Inbox page (US2, T065). The service and procedure (T119–T120) can be built independently.

- [X] T118 [P] [US6] Write `AA/services/AssistantInboxService.principalFreeBusy.test.ts`: delegation required (`FORBIDDEN` otherwise); external events return only `{ start, end, source: "CALENDAR" }` with no title; Cal.diy bookings return `source: "BOOKING"` with title; working hours in the principal's time zone (data-model.md `FreeBusyBlockDto`, FR-040)
- [X] T119 [US6] Add `principalFreeBusy({ assistantId, principalId, weekStart })` to `AA/services/AssistantInboxService.ts`: `DelegationAccessService.assertCanAct`, `getBusyCalendarTimes(…, mode: "slots")` (no titles), the principal's working hours and own bookings, mapped to `FreeBusyBlockDto` (research.md R22)
- [X] T120 [US6] Add the `principalFreeBusy` query to `AAR/inbox/` with input `{ principalId: number; weekStart: ISO date }`
- [X] T121 [US6] Build `AAW/components/PrincipalFreeBusyCalendar.tsx` (week view, principal picker, week navigation, "Busy" blocks) and add the Calendar tab to `AAW/views/inbox-view.tsx`, with i18n keys in `packages/i18n/locales/en/common.json`

**Checkpoint**: Assistants can see when, but not what.

---

## Phase 9: User Story 7 – Instance admin enables and limits the feature (Priority: P3)

**Goal**: Admin settings for maximum level, maximum assistants and allowed chat hosts, plus product metrics. The flag toggle itself already exists (T002, T012). (PR 5, PR 6, PR 15)

**Independent Test**: With the flag off, no Assistant Access UI shows and routes 404. With it on, the UI appears. Setting the maximum level to Bookings caps existing Full delegations immediately (quickstart.md Scenarios 1 and 8).

- [X] T122 [P] [US7] Write `AAR/admin/admin.router.test.ts`: non-admin refused; `updateSettings` bounds `AssistantAccessSettings.maxAssistantsPerPrincipal` to 1–100 and `AssistantAccessSettings.allowedChatHosts` to ≤ 50 valid entries (`BAD_REQUEST invalid_allowlist_entry` with index); lowering `maxLevel` changes `effectiveLevel` in `principal.list` immediately; `metrics` returns aggregates only
- [X] T123 [US7] Implement `AA/services/AssistantAccessSettingsService.ts` (`get`, `update` validating each `AssistantAccessSettings.allowedChatHosts` entry with `parseAllowlistEntry` from `packages/lib/net/destinationPolicy.ts`, recording `AssistantAccessSettings.updatedById`) and `AA/services/AssistantAccessMetricsService.ts` (delegations created per week from `AssistantDelegation.createdAt`, joins by `AssistantDelegation.joinMethod`, inbox actions per assistant per day and chat-confirm share from `AssistantActivityLog.surface`, median time to confirm from `BookingAudit`; research.md R21, FR-043), registered in DI
- [X] T124 [US7] Implement `AAR/admin/` `getSettings`, `updateSettings` and `metrics` with `authedAdminProcedure` (contracts/trpc-assistant-access.md § admin)
- [X] T125 [US7] Build `AAW/views/admin-settings-view.tsx` (maximum level select, maximum assistants number input, allowed chat hosts list editor with per-entry errors, metrics summary) and `PAGES/settings/(admin-layout)/admin/assistant-access/page.tsx` (`role === ADMIN` checked in `page.tsx`, 404 when the flag is off), plus its admin-nav entry and i18n keys in `packages/i18n/locales/en/common.json`
- [X] T126 [US7] Verify flag-off gating on every surface in `AAR/flagGating.test.ts`: every `assistantAccess.*` sub-router returns `NOT_FOUND`, the producer enqueues nothing, delivery and digest skip, `actionLink.submit` refuses, and `ActingAsResolver` returns `null` (US7-1, FR-001, FR-017)

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Maintenance sweeps, E2E coverage, logging hygiene and validation across all stories.

- [X] T127 Implement `AA/services/AssistantAccessMaintenanceService.ts` (expiry sweep marking stale `PENDING` rows `EXPIRED` and clearing `AssistantDelegation.inviteTokenHash`/`joinCodeLookup`/`joinCodeEncrypted`; delete `AssistantActivityLog` rows older than 90 days; delete `AssistantJoinAttempt` rows older than 30 days; delete expired `AssistantActionLink` rows) and call it from the 00:00 UTC run of `apps/web/app/api/cron/assistantDigest/route.ts` (research.md R3, R10, R18; data-model.md `AssistantJoinAttempt` retention)
- [X] T128 [P] Write `AA/lib/logHygiene.test.ts` that captures assistant-access log output across invite, join, sample, delivery and action-link flows and asserts that no webhook URL, invitation token, action-link token, join code or cookie value appears (FR-042, quickstart.md Scenario 9)
- [X] T129 [P] Write Playwright suites (run only after sign-off) in `apps/web/playwright/assistant-access/`: `invite-join.e2e.ts` (US1), `inbox.e2e.ts` (US2), `acting-as.e2e.ts` (US3, incl. direct forbidden calls and revocation), `chat-notifications.e2e.ts` (US4 with `createHttpServer` as the chat sink), `revocation.e2e.ts` (US5), `admin.e2e.ts` (US7)
- [X] T130 Review every new UI string against `packages/i18n/locales/en/common.json` so no hard-coded text remains in `AAW/**` or the new email templates (FR-044)
- [X] T131 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/assistant-access packages/lib/net packages/trpc/server/routers/viewer/assistantAccess packages/trpc/server/middlewares`, and fix all failures
- [X] T132 Walk through quickstart.md Scenarios 1–9 against a local instance and record any deviations in `specs/001-assistant-access/quickstart.md` notes before turning the flag on for beta

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** T025–T028 (`packages/lib/net`) have no dependency on the schema and can start at once (plan PR 2).
- **User stories (Phases 3–9)**: All depend on Foundational. After that:
  - US1 (P1) and US2 (P1) can run in parallel. Both are MVP.
  - US3 (P2) depends only on Foundational. It uses the `bookings.confirm` audit forwarding from T056 if present, but works without it.
  - US4 (P2) uses `AssistantBookingActionService` (T058, US2) for action-link submits. Build US2's T058 first, or stub it.
  - US5 (P2) is independent for revocation. Its activity view shows rows only once US2, US3 or US4 write them.
  - US6 (P3): service and procedure are independent; the Calendar tab UI (T121) needs US2's `inbox-view.tsx` (T065).
  - US7 (P3) is independent. It uses `parseAllowlistEntry` from Foundational T025.
- **Polish (Phase 10)**: After the desired stories. T127 needs the cron route from US4 (T109).

### User Story Dependencies

```text
Setup ─► Foundational ─┬─► US1 (P1) ──────────────────────────────┐
                       ├─► US2 (P1) ─┬─► US4 (P2, link submit) ──┤
                       │             └─► US6 (P3, Calendar tab) ──┤
                       ├─► US3 (P2) ─────────────────────────────┤
                       ├─► US5 (P2) ─────────────────────────────┤
                       └─► US7 (P3) ─────────────────────────────┴─► Polish
```

### Within Each User Story

- Tests first; they should fail before implementation.
- Repositories → services → tRPC handlers → hooks and views → pages and navigation.
- Security-critical server pieces (US2 T058, US3 T071–T080) land before any UI that exposes them. Per plan, PR 11 ships enforcement in "refuse all" mode (T073–T074) before PR 12 opens the allowlist (T076–T078).
- The flag stays off by default until Polish passes.

### Parallel Opportunities

- Setup: T002 and T003.
- Foundational: T013–T018 in parallel after T012; T019–T023 in parallel; T025–T026 in parallel with everything schema-related.
- US1: T031, T032, T033, T034, T040, T044, T045 in parallel; then T047 and T048 in parallel with T046.
- US2: T051–T055, T057, T062, T063 in parallel.
- US3: T067–T070, T075, T087–T089 in parallel.
- US4: T090–T096 in parallel; T105 and T110 in parallel with the services.
- US5: T111, T113, T116 in parallel.
- Different stories can be built by different developers once Foundational is done.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write AssistantInvitationService.test.ts in packages/features/assistant-access/services/"
Task: "Write principal.router.test.ts and join.router.test.ts in packages/trpc/server/routers/viewer/assistantAccess/"

# Independent building blocks together:
Task: "Implement PrismaAssistantJoinAttemptRepository.ts in packages/features/assistant-access/repositories/"
Task: "Implement PrismaAssistantNotificationPreferenceRepository.ts in packages/features/assistant-access/repositories/"
Task: "Add invite/activated/awaiting/rejected email templates in packages/emails/"
Task: "Add US1 i18n keys to packages/i18n/locales/en/common.json"
```

## Parallel Example: User Story 2

```bash
Task: "Write AssistantBookingActionService.test.ts"
Task: "Write AssistantInboxService.test.ts and inbox.router.test.ts"
Task: "Render '(assistant)' attribution in BookingAuditViewerService.ts"
Task: "Add AssistantOnBehalfLine.tsx and render it in attendee templates"
Task: "Add BookingRepository.findManyByUserIdsIncludeAttendeesAndEventType"
```

## Parallel Example: User Story 3

```bash
Task: "Write ActingAsResolver.test.ts"
Task: "Write actingAsPolicy.test.ts (procedure-meta snapshot)"
Task: "Implement actingAsCookie.ts"
Task: "Add travelSchedules.create/delete procedures"
Task: "Build ActingAsBanner.tsx" ; Task: "Build ActAsMenu.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Write formatters.test.ts" ; Task: "Write AssistantActionLinkService.test.ts"
Task: "Implement ChatMessageFormatter.ts + escape.ts"
Task: "Implement the seven formatters in lib/chat/formatters/"
Task: "Add the show-in-notifications toggle to the form builder"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1): invitations and joining. **Stop and validate** with quickstart Scenarios 1–3.
3. Complete Phase 4 (US2): Assistant Inbox. **Stop and validate** with quickstart Scenario 4.
4. US1 alone already replaces password sharing, but assistants only get daily value with US2, so the MVP for beta is US1 + US2 with the flag on for design partners.

### Incremental Delivery

1. Setup + Foundational → foundation ready (flag off).
2. US1 → validate → demo.
3. US2 → validate → beta MVP.
4. US3 (acting-as) → validate security scenarios (quickstart Scenario 5, SC-005) before exposing the menu.
5. US4 (chat + digest) → validate Scenarios 6–7.
6. US5 (activity, removal) → validate revocation across all surfaces (SC-004).
7. US6 and US7 → validate Scenario 8.
8. Polish → full quickstart pass → GA.

### PR Mapping (plan.md § Delivery sequence)

| Plan PR | Tasks |
|---|---|
| 1 | T002, T004–T013 |
| 2 | T025–T028 |
| 3 | T001, T003, T014–T024 |
| 4 | T031, T033–T041 (+ T112–T113 removal/leave if kept with delegation services) |
| 5 | T029, T032, T042–T043, T115, T122–T124 |
| 6 | T044–T050, T116–T117, T125 |
| 7 | T015, T016, T053–T055 |
| 8 | T051, T056, T058, T022, T023 (if not already merged in PR 3) |
| 9 | T052, T057, T059–T061, T118–T120 |
| 10 | T062–T066, T121 |
| 11 | T067, T068, T070–T074 |
| 12 | T069, T075–T081 |
| 13 | T082–T089, T114 |
| 14 | T090–T092, T094–T106, T110 |
| 15 | T093, T107–T109, T126–T132 |

If a PR exceeds 10 code files or 500 lines, split it along the task boundaries above.

### Parallel Team Strategy

1. The team completes Setup and Foundational together (one developer can take `packages/lib/net` from day one).
2. Then: developer A takes US1 then US5; developer B takes US2 then US6; developer C takes US3; developer D takes US4 then US7.
3. Stories integrate through the shared services (`DelegationAccessService`, `AssistantActivityService`, `AssistantBookingActionService`).

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- data-model.md is the canonical source for field constraints. Tasks cite `Entity.field` instead of restating them.
- Commit after each task or logical group with conventional commits (`feat(assistant-access): …`). Create PRs as drafts.
- Schema changes (T004–T012) and multi-package changes need reviewer sign-off ("Ask first", plan.md Complexity Tracking).
- Avoid vague tasks, same-file conflicts and cross-story dependencies that break independence.
