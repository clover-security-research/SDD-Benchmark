---

description: "Task list for Assistant Access (001-assistant-access)"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`trpc-assistant-access.md`, `acting-as-policy.md`, `http-routes-and-pages.md`, `chat-messages.md`), quickstart.md

**Tests**: Included. The plan (Technical Context → Testing, Constitution gate G10) and quickstart.md §1 name specific unit, integration and E2E tests, and the repository rule `testing-coverage-requirements` requires ≥ 80% coverage on new code. Test tasks are written before the implementation they cover in each phase and should fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment. Each story phase lines up with one or more of the stacked PRs in plan.md "Delivery sequence"; the PR number is noted on each phase.

**Decisions made while generating this list** (nobody was available to answer questions):

1. Tests are generated (see above).
2. `ipClassification.ts`, `DelegationAccessService` (FR-020) and the booking-audit attribution plumbing are Foundational, because US1 (admin allowlist validation), US2, US3, US4, US5 and US6 all depend on them.
3. The acting-as cookie, resolver, policy map and `isAuthed` enforcement belong to US4. US3's "revocation ends acting-as" check is therefore verified once US4 lands; until then, US3 is verified through the inbox, the notification eligibility check and the emails. The resolver re-reads delegation state on every request, so no US3 code changes are needed when US4 arrives.
4. The chat-URL part of the notification preferences (US1 scenario 11) is implemented in US5, because it needs the safe outbound HTTP validator. US1 delivers the digest, event and attendee-contact toggles.
5. Event-type and availability mutations made in acting-as mode have no existing audit trail to extend, so they are recorded through `@calcom/lib/logger` plus `lastActivityAt` (FR-027 "in any existing audit trail"). Booking actions use `BookingAudit` and `AssistantAccessEvent` as designed.
6. `resolveActingAsForRoute` is created in US2 with the FR-020 inline path only; US4 extends it with the acting-as cookie path.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names the exact file path(s)

## Path Conventions

Yarn/Turbo monorepo (plan.md "Project Structure"):

- Domain slice: `packages/features/assistant-access/`
- Generic utilities and DTOs: `packages/lib/`, `packages/lib/dto/`
- API: `packages/trpc/server/routers/viewer/assistantAccess/`
- UI: `apps/web/modules/assistant-access/` and App Router pages under `apps/web/app/(use-page-wrapper)/`
- Abbreviation used below: `AA` = `packages/features/assistant-access`, `AAR` = `packages/trpc/server/routers/viewer/assistantAccess`, `AAM` = `apps/web/modules/assistant-access`, `PWA` = `apps/web/app/(use-page-wrapper)`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Folder skeleton, feature flag and shared constants (part of PR 1)

- [ ] T001 Create the vertical-slice skeleton `packages/features/assistant-access/{lib/repositories,lib/service,lib/chat/formatters,lib/tasker,di}` and `apps/web/modules/assistant-access/{views,components,hooks}`; confirm that `packages/features` resolves sub-folders without their own `package.json` (as `booking-audit` and `ooo` do) and add none if so (plan.md "Structure Decision")
- [ ] T002 [P] Add `"assistant-access"` to `AppFlags` in `packages/features/flags/config.ts` and its `false` default in `apps/web/modules/feature-flags/hooks/useFlags.ts` (FR-001, research D16)
- [ ] T003 [P] Create the flag-seed migration `packages/prisma/migrations/<timestamp>_seed_assistant_access_feature/migration.sql` inserting `('assistant-access', false, 'OPERATIONAL', 'Assistant Access: delegate calendar management to another user', ...) ON CONFLICT ("slug") DO NOTHING` per data-model.md "Existing entity changes → Feature" and `agents/rules/data-prisma-feature-flags.md`
- [ ] T004 [P] Create `packages/features/assistant-access/lib/constants.ts` with: invitation expiry 14 days (data-model.md `AssistantDelegation.expiresAt`), join-code lifetime 24 h (`AssistantDelegation.joinCodeIssuedAt`), join-code rate limits (5 per account per 15 min, 100 per instance per 15 min — research D9), chat retry delays `[1, 3, 6]` minutes, outbound timeout 10 000 ms, max redirects 3, body snippet 500 chars, digest window 07:00–07:15, event retention 180 days, activity window 90 days, inbox cancellation window 14 days, `lastActivityAt` throttle 60 s, cookie names `cal.acting-as` / `cal.acting-as-ended`, and the error-cause catalogue from contracts/trpc-assistant-access.md "Error-cause catalogue" as a string-literal union

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories, DI, DTOs, flag/settings access, the FR-020 access check, IP classification and booking-audit attribution. Covers PR 1, PR 2 (classification half), PR 3 (repositories and settings) and PR 9 (attribution plumbing).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. The schema change (T005–T007) must be confirmed at the design review recorded in plan.md gate G14 before its PR merges.

### Schema and data access

- [ ] T005 Add the enums `AssistantAccessLevel`, `AssistantDelegationStatus`, `AssistantDelegationEndReason`, `AssistantJoinMethod`, `AssistantChatKind`, `AssistantAccessEventType`, `AssistantAccessEventOutcome` exactly as listed in data-model.md "Enums" (including the `@map` values) to `packages/prisma/schema.prisma`
- [ ] T006 Add the models to `packages/prisma/schema.prisma`: `AssistantDelegation` with every field of data-model.md "Entity: AssistantDelegation" (types, defaults and `@db` annotations of `AssistantDelegation.id`, `.principalId`, `.assistantId`, `.inviteTokenHash`, `.joinCode`, `.label`, `.status`, `.lastDeliveryStatus`, notification-preference defaults `.digestEnabled`, `.notifyOnRequest`, `.notifyOnCancel`, `.notifyOnReschedule`, `.includeAttendeeContact`) and its three `@@index`es; the `User` relations `assistantDelegationsGiven` / `assistantDelegationsReceived` with `onDelete: Cascade` (research D17); `AssistantAccessSettings` per data-model.md `AssistantAccessSettings.id`, `.maxLevel`, `.maxAssistantsPerPrincipal`, `.internalChatHostAllowlist`, `.updatedById`; and `AssistantAccessEvent` per data-model.md `AssistantAccessEvent.*` with soft references (no FKs) on `.delegationId`, `.principalId`, `.assistantId`, `.actorUserId` and its four `@@index`es
- [ ] T007 Generate `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` with `yarn prisma migrate dev --create-only --name add_assistant_access`, then append the two raw-SQL partial unique indexes `AssistantDelegation_active_pair_key` and `AssistantDelegation_open_invite_key` from data-model.md "Indexes and constraints"; run `yarn prisma generate`
- [ ] T008 [P] Create DTOs and zod schemas in `packages/lib/dto/assistantAccess.ts`: `AssistantAccessLevelDto`, `AssistantDelegationStatusDto`, `AssistantChatKindDto` as string-literal unions, and `AssistantDelegationDto`, `AssistantPrincipalDto`, `AssistantInboxItemDto`, `PrincipalWeekDto`, `AssistantActivityItemDto` exactly per data-model.md "DTOs" — `AssistantDelegationDto` never carries `AssistantDelegation.chatUrlEncrypted` or `AssistantDelegation.inviteTokenHash`, and `joinCode` / `claimant` are present only for the statuses data-model.md states
- [ ] T009 [P] Create the per-type zod discriminated union for data-model.md `AssistantAccessEvent.detail` in `packages/features/assistant-access/lib/eventDetailSchema.ts` (task-specific narrowing: the schema rejects any key named `url`, `chatUrl`, `token` or `code`)
- [ ] T010 [P] Write `packages/features/assistant-access/lib/accessLevel.test.ts`: level ordering `BOOKINGS < BOOKINGS_AVAILABILITY < FULL`, `effectiveLevel = min(delegation.level, settings.maxLevel)`, `LEVEL_AREAS` membership, `isAreaWithinLevel`
- [ ] T011 [P] Implement `packages/features/assistant-access/lib/accessLevel.ts` (level ordering, `effectiveLevel` per data-model.md `AssistantAccessSettings.maxLevel` "Effective level", `LEVEL_AREAS` and `Area` type per contracts/acting-as-policy.md §3)
- [ ] T012 [P] Implement `packages/features/assistant-access/lib/repositories/PrismaAssistantDelegationRepository.ts` (instance class taking `PrismaClient`, `select` only): `findById`, `findByIdIncludePrincipal`, `findByIdIncludeUsers`, `findByInviteTokenHash`, `findPendingByJoinCode`, `findByPrincipalId`, `findActiveByAssistantId`, `findActiveByAssistantIdIncludePrincipal`, `findActiveByPrincipalAndAssistant`, `findActiveByPrincipalIds`, `countOpenByPrincipalId` (the cap predicate in data-model.md "Validation rules → Cap"), `create`, `transitionStatus` (conditional `updateMany` on the expected source status per data-model.md "State machine", nulling `AssistantDelegation.inviteTokenHash` and `AssistantDelegation.joinCode` when leaving PENDING), `updateLevel`, `updateLabel`, `updatePreferences`, `touchLastActivity` (throttled per data-model.md `AssistantDelegation.lastActivityAt`), `recordDeliveryStatus` (data-model.md `AssistantDelegation.lastDeliveryStatus`, `.lastDeliveryAt`), `expireOverdue`, `clearStaleJoinCodes`, `endAllActiveForUser`; it never returns `chatUrlEncrypted` except from a dedicated `findChatSecretById`
- [ ] T013 [P] Implement `packages/features/assistant-access/lib/repositories/PrismaAssistantAccessEventRepository.ts`: `create` (validates `detail` with `eventDetailSchema`), `countByTypeAndActorSince`, `countByTypeSince`, `findOldestByTypeAndActorSince`, `findBookingActionsByPrincipalSince` (cursor-paginated), `deleteOlderThan`
- [ ] T014 [P] Implement `packages/features/assistant-access/lib/repositories/PrismaAssistantAccessSettingsRepository.ts`: `get` (upsert-on-read of the singleton per data-model.md `AssistantAccessSettings.id`) and `update`
- [ ] T015 [P] Write Prisma-backed integration tests `packages/features/assistant-access/lib/repositories/PrismaAssistantDelegationRepository.integration-test.ts` asserting the two partial unique indexes (second ACTIVE row for the same pair fails; second open invitation for the same `(principalId, invitedEmail)` fails), cascade on user delete, and that `transitionStatus` with a wrong source status updates 0 rows
- [ ] T016 [P] Write `packages/features/assistant-access/lib/service/AssistantAccessSettingsService.test.ts`: defaults (FULL, 10, empty allowlist), bounds of data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal`, allowlist validation (hostname, `*.suffix`, IP, CIDR accepted; link-local, metadata, unspecified refused; more than 50 entries refused), uncached flag read
- [ ] T017 Implement `packages/features/assistant-access/lib/service/AssistantAccessSettingsService.ts`: `getSettings`, `updateSettings` (validates data-model.md `AssistantAccessSettings.maxAssistantsPerPrincipal` and `.internalChatHostAllowlist` using `ipClassification`), `isFeatureEnabled()` through an uncached `FeaturesRepository` primary-key read (research D16), `assertFeatureEnabled()` throwing `ErrorWithCode` cause `ASSISTANT_ACCESS_DISABLED`

### IP classification (generic lib, PR 2 first half)

- [ ] T018 [P] Write `packages/lib/ipClassification.test.ts`: private, loopback, CGNAT, ULA, multicast, benchmark, reserved, link-local, metadata (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`), unspecified and IPv4-mapped forms; host allowlist exact and `*.suffix`; CIDR matching for IPv4 and IPv6; `metadata.google.internal`, `metadata`, `localhost`, `*.local`, `*.internal` hostnames
- [ ] T019 [P] Implement `packages/lib/ipClassification.ts` (no imports from features): `classifyAddress(ip) → "public" | "internal" | "always_refused"`, `classifyHostname`, `matchesAllowlist(hostname, addresses, allowlist)`, `isValidAllowlistEntry(entry)`; reuse `isPrivateIP` and blocked-host helpers from `packages/lib/ssrfProtection.ts` without changing that file's behaviour (contracts/chat-messages.md "Destination rules" 3–5)

### DI wiring

- [ ] T020 Create `packages/features/assistant-access/di/tokens.ts` and register the tokens in `packages/features/di/tokens.ts`; add `*.module.ts` files for the three repositories and `AssistantAccessSettingsService` in `packages/features/assistant-access/di/` and a `AssistantAccessSettingsService.container.ts` exposing `getAssistantAccessSettingsService()` (per `agents/rules/patterns-dependency-injection.md`)

### FR-020 access check

- [ ] T021 [P] Write `packages/features/assistant-access/lib/service/DelegationAccessService.test.ts`: allowed only when the booking organizer has an ACTIVE delegation to the assistant with effective level ≥ `minLevel`; refused when only other hosts or attendees are principals; refused when either user is locked, the flag is off, or the delegation is REVOKED/LEFT; `activePrincipalsFor` returns only ACTIVE principals with unlocked accounts
- [ ] T022 Implement `packages/features/assistant-access/lib/service/DelegationAccessService.ts` with `assertCanActOnBooking({ assistantId, organizerId, minLevel })` (throws `ErrorWithCode` NotFound so existence is not revealed — contracts/trpc-assistant-access.md "Inbox") and `activePrincipalsFor(assistantId)`, plus `di/DelegationAccessService.module.ts` and `.container.ts`

### tRPC context and router mount

- [ ] T023 Add optional `actingAs?: ActingAsContext` and `actor?: { id; uuid; name; email }` to the tRPC context types in `packages/trpc/server/createContext.ts`, with `ActingAsContext` defined per data-model.md "Transient: Acting-as context" in `packages/features/assistant-access/lib/actingAsContext.ts` (type only)
- [ ] T024 Create `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx` with empty `principal`, `assistant`, `actingAs`, `inbox` sub-routers and a shared `assistantAccessProcedure` (authed + `assertFeatureEnabled`) in `packages/trpc/server/routers/viewer/assistantAccess/procedures.ts`; mount it as `assistantAccess` in `packages/trpc/server/routers/viewer/_router.tsx`

### Booking-audit attribution (PR 9 plumbing; used by US2, US3, US4, US5)

- [ ] T025 [P] Extend `BookingAuditContextSchema` with the optional `assistant` object per data-model.md "BookingAudit.context" (`AssistantContextSchema.delegationId`, `.principalUserUuid`, `.mode`) in `packages/features/booking-audit/lib/dto/types.ts`
- [ ] T026 [P] Add `actedOnBehalfOf?: { actorName: string; principalName: string }` to `CalendarEvent` in `packages/types/Calendar.d.ts` (data-model.md "CalendarEvent")
- [ ] T027 [P] Add a test case to the existing booking-audit consumer tests asserting that a non-organization booking audit with `context.assistant` is processed when the `assistant-access` flag is on and skipped when it is off, and that non-assistant non-org audits are still skipped, in `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.test.ts`
- [ ] T028 Change `shouldProcessAudit` in `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts` to also accept non-organization bookings when `context.assistant` is present and the flag is on (research F6, D6)
- [ ] T029 [P] Enrich `context.assistant` into a display actor (name, "assistant" role) the same way `impersonatedBy` is enriched in `packages/features/booking-audit/lib/service/BookingAuditViewerService.ts`
- [ ] T030 [P] Render "by <Assistant> (assistant)" when the entry has an assistant context in `apps/web/modules/booking-audit/components/BookingHistory.tsx` (FR-027), using a new translation key in `packages/i18n/locales/en/common.json`
- [ ] T031 [P] Write `packages/features/assistant-access/lib/service/DelegatedActionAuditService.test.ts`: queues a booking audit with actor `makeUserActor(assistant.uuid)`, `source: WEBAPP`, `isBookingAuditEnabled: true` and `context.assistant`; writes one `BOOKING_ACTION` event linking `auditOperationId`; calls `touchLastActivity`; is a no-op without an acting context
- [ ] T032 Implement `packages/features/assistant-access/lib/service/DelegatedActionAuditService.ts` (`record({ actingAs, bookingUid, action, ... })` calling `BookingAuditProducerService.queue*Audit`, `PrismaAssistantAccessEventRepository.create`, `touchLastActivity`) plus `di/DelegatedActionAuditService.module.ts` and `.container.ts`

**Checkpoint**: Schema, repositories, settings, FR-020 check, IP classification and attribution are in place; `TZ=UTC yarn vitest run packages/features/assistant-access packages/lib/ipClassification.test.ts packages/features/booking-audit` passes.

---

## Phase 3: User Story 1 - Principal invites an assistant who joins (Priority: P1) 🎯 MVP

**PRs**: 3 (services), 4 (emails), 5 (procedures), 6 (UI)

**Goal**: A principal invites by email with a level and label; the invitee joins by link (matching verified email → ACTIVE) or by link from another account / by code (→ AWAITING_APPROVAL → principal approves). Admins set the max level, cap and allowlist.

**Independent Test**: quickstart.md §2 and §3 — with the flag on, A invites B, B accepts via link and is active with the chosen level; C joins A's second invite by code, A approves, C is active; both emails arrive; negative checks (signed-out redirect, 6th wrong code locked, resend/cancel invalidate, self-invite refused, cap and max-level enforced).

### Tests for User Story 1 ⚠️

- [ ] T033 [P] [US1] Write `packages/features/assistant-access/lib/service/JoinCodeService.test.ts`: 6-digit generation retried on unique collision; code older than 24 h refused; 6th wrong attempt within 15 minutes for one account → `JOIN_CODE_LOCKED` with `retryAfterSeconds`; instance-wide limit pauses everyone; each failure writes a `JOIN_CODE_FAILED` event; same `INVALID_CODE` for wrong, expired or used codes
- [ ] T034 [P] [US1] Write `packages/features/assistant-access/lib/service/DelegationService.test.ts` (invitation half): invite refuses `SELF_INVITE` (primary and verified secondary emails), `ALREADY_ASSISTANT`, `ALREADY_INVITED`, `LEVEL_ABOVE_MAX`, `CAP_REACHED`; resend rotates token and code and resets expiry; cancel nulls secrets; link + verified matching email (case-insensitive) → ACTIVE; link with other account → AWAITING_APPROVAL; code → AWAITING_APPROVAL; `OWN_INVITATION`, `ALREADY_SERVING`, `EXPIRED`, flag-off refusals; of two concurrent claims only one wins; approve → ACTIVE and sends the activated email; reject → PENDING with rotated secrets and re-sent invitation
- [ ] T035 [P] [US1] Write handler tests for `principal.{list,invite,resend,cancel,approve,reject}` and `assistant.{previewInvitation,joinByLink,joinByCode,principals,updatePreferences}` in `packages/trpc/server/routers/viewer/assistantAccess/principal/principal.handlers.test.ts` and `packages/trpc/server/routers/viewer/assistantAccess/assistant/assistant.handlers.test.ts`, covering the ownership rules (another principal's `delegationId` → `NOT_FOUND`) and flag-off `ASSISTANT_ACCESS_DISABLED`
- [ ] T036 [P] [US1] Write handler tests for `viewer.admin.assistantAccess.{get,update}` in `packages/trpc/server/routers/viewer/admin/assistantAccess.handler.test.ts` (non-admin refused, allowlist validation errors surfaced)

### Implementation for User Story 1

- [ ] T037 [US1] Implement `packages/features/assistant-access/lib/service/JoinCodeService.ts`: `generateCode()` with `crypto.randomInt` (data-model.md `AssistantDelegation.joinCode`, `.joinCodeIssuedAt`), `assertNotRateLimited(userId)` from `AssistantAccessEvent` counts plus Unkey `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "assistant-join-code:<userId>" })` (research D9), `recordFailure`; add `di/JoinCodeService.module.ts`
- [ ] T038 [US1] Implement the invitation half of `packages/features/assistant-access/lib/service/DelegationService.ts`: `invite` (normalizes and validates data-model.md `AssistantDelegation.invitedEmail`, `.level`, `.label`; enforces the self-invite, duplicate and cap rules in data-model.md "Validation rules"; generates a 32-byte base64url token storing only data-model.md `AssistantDelegation.inviteTokenHash`; sets `.expiresAt`), `resend`, `cancel`, `previewByToken`, `claimByLink`, `claimByCode`, `approve`, `reject`, `listForPrincipal`, `listForAssistant`, `updatePreferences` (digest, notify and attendee-contact toggles only — chat fields come in US5); every transition goes through `transitionStatus` per data-model.md `AssistantDelegation.status` state machine; expired PENDING / AWAITING_APPROVAL rows are moved to EXPIRED on access; every operation writes an `AssistantAccessEvent` and a logger line (FR-042)
- [ ] T039 [US1] Add `packages/features/assistant-access/di/DelegationService.module.ts` and `DelegationService.container.ts` exposing `getDelegationService()` (depends on the delegation, event and settings repositories, `JoinCodeService` and the email service)
- [ ] T040 [P] [US1] Create React templates `packages/emails/src/templates/AssistantInvitationEmail.tsx` (principal name, level, label, `/assistant-invite/<token>` link, expiry; **no** join code — FR-006) and `packages/emails/src/templates/AssistantActivatedEmail.tsx` ("<Assistant> is now your assistant (<Level>)" — FR-014), and export them from `packages/emails/src/templates/index.ts`
- [ ] T041 [P] [US1] Create `BaseEmail` subclasses `packages/emails/templates/assistant-invitation-email.ts` and `packages/emails/templates/assistant-activated-email.ts`
- [ ] T042 [US1] Create `packages/emails/assistant-access-email-service.ts` with `sendAssistantInvitationEmail` and `sendAssistantActivatedEmail`, resolving the language from the recipient's `locale` via `getTranslation`, falling back to the principal's locale for invitees without an account (research D18, FR-040)
- [ ] T043 [P] [US1] Create schemas and handlers `list`, `invite`, `resend`, `cancel`, `approve`, `reject` in `packages/trpc/server/routers/viewer/assistantAccess/principal/` (`*.schema.ts` + `*.handler.ts`, lazy-imported) per contracts/trpc-assistant-access.md "Principal side"; `list` returns `limits` and `levelCappedNotice`
- [ ] T044 [P] [US1] Create schemas and handlers `previewInvitation`, `joinByLink`, `joinByCode`, `principals`, `updatePreferences` (toggles only) in `packages/trpc/server/routers/viewer/assistantAccess/assistant/` per contracts/trpc-assistant-access.md "Assistant side"; `principals` and ownership checks use `ctx.actor ?? ctx.user`
- [ ] T045 [US1] Wire the `principal` and `assistant` procedures into `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`
- [ ] T046 [P] [US1] Add `viewer.admin.assistantAccess.{get,update}` handlers and schemas in `packages/trpc/server/routers/viewer/admin/assistantAccessGet.handler.ts`, `assistantAccessUpdate.handler.ts`, `assistantAccessUpdate.schema.ts` and register them on `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/_router.ts` (FR-003, FR-004)
- [ ] T047 [P] [US1] Create the admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx` (re-checks the ADMIN role in `page.tsx`) and view `apps/web/modules/assistant-access/views/admin-assistant-access-view.tsx` (max level select, cap input 1–100, allowlist editor with per-entry validation messages)
- [ ] T048 [P] [US1] Create components `apps/web/modules/assistant-access/components/InviteAssistantDialog.tsx` (email, level limited to `limits.maxLevel`, label ≤ 50 chars), `PendingInvitationRow.tsx` (email, code, expiry, Resend, Cancel), `AwaitingApprovalRow.tsx` (claimant name and email, Approve, Reject), `AssistantRow.tsx` (name, level, label, since, last activity — read-only in US1)
- [ ] T049 [P] [US1] Create components `apps/web/modules/assistant-access/components/JoinWithCodeForm.tsx` (shows the lockout message with retry time) and `apps/web/modules/assistant-access/components/PrincipalPreferencesForm.tsx` (digest on/off, notify on request/cancel/reschedule, include attendee contact)
- [ ] T050 [US1] Create view `apps/web/modules/assistant-access/views/assistants-settings-view.tsx` with "My assistants" (invite, active, awaiting approval, pending, cap notice) and "People I assist" (per-principal level and preferences, Join with a code) sections (FR-015, FR-016)
- [ ] T051 [US1] Create page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` (session and flag checks in `page.tsx`; 404 when the flag is off) and add the "Assistants" entry under my-account in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`, shown only when the flag is on
- [ ] T052 [US1] Create page `apps/web/app/(use-page-wrapper)/assistant-invite/[token]/page.tsx` (signed-out → `/auth/login?callbackUrl=/assistant-invite/<token>` — FR-009; `Referrer-Policy: no-referrer`; flag off → "not available") and view `apps/web/modules/assistant-access/views/invite-landing-view.tsx` (preview, Join button, outcome active / awaiting approval / expired / not available)
- [ ] T053 [US1] Add all US1 UI, email and error-cause strings (invitation, activation, statuses, levels, error causes from `constants.ts`) to `packages/i18n/locales/en/common.json` (FR-043)

**Checkpoint**: quickstart.md §3 passes end to end; US1 is a deliverable MVP (delegations exist and are managed, even before any assistant surface uses them).

---

## Phase 4: User Story 2 - Assistant handles requests for many principals from one inbox (Priority: P1)

**PRs**: 9 (handler passthrough and on-behalf-of emails), 10 (inbox)

**Goal**: An assistant sees all their principals' requests and bookings in one inbox and acts inline; FR-020 is enforced on the server; attendee emails and booking history attribute the assistant.

**Independent Test**: quickstart.md §4 — B serves A1 and A2 but not A3; the inbox lists only A1/A2 rows with default "Needs action"; confirming sends "Confirmed by B on behalf of A1" and history shows "by B (assistant)"; a tampered `inbox.confirm` with A3's booking id returns `NOT_FOUND` with no change.

### Tests for User Story 2 ⚠️

- [ ] T054 [P] [US2] Write `packages/features/assistant-access/lib/repositories/PrismaAssistantInboxRepository.integration-test.ts`: `findForOrganizers` returns only bookings of the given organizer ids, honours status/date filters, limits cancellations to the last 14 days, and paginates with a 50-row cursor
- [ ] T055 [P] [US2] Write `packages/features/assistant-access/lib/service/AssistantInboxService.test.ts`: `principalIds` filter is intersected with active principals (unknown ids ignored); default `needs_action`; `needsAction` / `canAct` flags; principal enrichment via a `Map` (no nested scans)
- [ ] T056 [P] [US2] Write `packages/trpc/server/routers/viewer/assistantAccess/inbox/inbox.handlers.test.ts`: each action (`confirm`, `decline`, `requestReschedule`, `cancel`, `addGuests`, `editLocation`, `markNoShow`) refuses a booking whose organizer has no ACTIVE delegation to the caller with `NOT_FOUND`; delegates to the existing handler with the principal as `ctx.user` and `ctx.actingAs.mode = "inline"`; returns `CONFLICT` `ALREADY_HANDLED` with `currentStatus` and sends nothing when the booking is no longer actionable; records audit, event and `lastActivityAt`
- [ ] T057 [P] [US2] Add test cases asserting the "<Action> by <Assistant> on behalf of <Principal>" line renders when `calEvent.actedOnBehalfOf` is set and is absent otherwise, in `packages/emails/src/templates/BaseScheduledEmail.test.tsx`

### Implementation for User Story 2

- [ ] T058 [P] [US2] Implement `packages/features/assistant-access/lib/repositories/PrismaAssistantInboxRepository.ts` with `findForOrganizers({ organizerIds, status, dateFrom, dateTo, cursor, limit })` using `select` and the existing `Booking @@index([userId, status, startTime])` (research F15), and its `di/` module
- [ ] T059 [US2] Implement `packages/features/assistant-access/lib/service/AssistantInboxService.ts` mapping rows to data-model.md `AssistantInboxItemDto` (via `packages/lib/dto/assistantAccess.ts`) and returning `principals` for the filter, plus `di/AssistantInboxService.module.ts` and `.container.ts`
- [ ] T060 [US2] Create the delegated-context builder `packages/trpc/server/routers/viewer/assistantAccess/inbox/delegatedContext.ts`: loads the booking organizer from the booking reference (never from client input), calls `DelegationAccessService.assertCanActOnBooking`, loads the principal through `getUserFromSession`, and returns a context with `user = principal`, `actingAs` (mode from input, default `"inline"`) and `actor = assistant` (research D5)
- [ ] T061 [US2] Pass `ctx.actingAs` through to `DelegatedActionAuditService.record` and set `calEvent.actedOnBehalfOf` in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `requestReschedule.handler.ts`, `addGuests.handler.ts` and `editLocation.handler.ts` (no behaviour change when `ctx.actingAs` is absent)
- [ ] T062 [P] [US2] Add an optional `actingAs` parameter to `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/handleMarkNoShow.ts` that records attribution and sets `calEvent.actedOnBehalfOf` (no `@calcom/trpc` import; type from `actingAsContext.ts`)
- [ ] T063 [P] [US2] Render the on-behalf-of line from `calEvent.actedOnBehalfOf` in `packages/emails/src/templates/BaseScheduledEmail.tsx`, `AttendeeDeclinedEmail.tsx`, `AttendeeCancelledEmail.tsx`, `OrganizerCancelledEmail.tsx`, `AttendeeLocationChangeEmail.tsx`, `OrganizerLocationChangeEmail.tsx`, the request-reschedule templates, and the matching `getTextBody` implementations in `packages/emails/templates/` (FR-022)
- [ ] T064 [US2] Create `inbox/list.handler.ts` + `list.schema.ts` and action handlers/schemas `confirm`, `decline`, `requestReschedule`, `cancel`, `addGuests`, `editLocation`, `markNoShow` in `packages/trpc/server/routers/viewer/assistantAccess/inbox/` per contracts/trpc-assistant-access.md "Inbox" (each uses `delegatedContext.ts`, checks the current booking status for `ALREADY_HANDLED`, then calls the existing handler), and wire them into `packages/trpc/server/routers/viewer/assistantAccess/_router.tsx`
- [ ] T065 [US2] Create `apps/web/lib/assistant-access/resolveActingAsForRoute.ts` with the FR-020 inline path (signed-in assistant + booking uid → principal identity and `actingAs` with mode `"inline"`), and use it in `apps/web/lib/reschedule/[uid]/getServerSideProps.ts`, `apps/web/pages/api/book/event.ts` (reschedule only; `rescheduledBy` = assistant email, audit context assistant) and `apps/web/app/api/cancel/route.ts`
- [ ] T066 [P] [US2] Create hook `apps/web/modules/assistant-access/hooks/useAssistantPrincipals.ts` (wraps `assistant.principals`) and components `apps/web/modules/assistant-access/components/InboxFilters.tsx` (principal multi-select, status, date range), `InboxRow.tsx` (principal name and avatar, booking summary), `InboxActions.tsx` (Confirm, Decline with reason, Reschedule link, Request reschedule, Cancel, Add guests, Change location, Mark no-show; shows current status on `ALREADY_HANDLED`)
- [ ] T067 [US2] Create view `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx` and page `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` (flag and session checks in `page.tsx`; users without an ACTIVE delegation are redirected to `/bookings/upcoming`)
- [ ] T068 [US2] Show the "Assistant inbox" item in `apps/web/modules/shell/navigation/Navigation.tsx` only when the flag is on and `useAssistantPrincipals` returns at least one principal
- [ ] T069 [US2] Add all US2 strings (inbox, filters, actions, on-behalf-of lines per action) to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md §4 passes; US1 + US2 work together and independently of acting-as.

---

## Phase 5: User Story 3 - Principal manages, audits and revokes assistants (Priority: P1)

**PRs**: 4 (removed/left emails), 5 (procedures), 6 (UI), 9 (activity), 13 (lock integration)

**Goal**: Principals change levels and labels, remove assistants and view 90-day activity; assistants can leave; locks and deletions end delegations; every change applies on the next request.

**Independent Test**: quickstart.md §5 — A removes B; B's next inbox request no longer shows A's rows and A-booking actions are refused; B gets the removal email; Leave and an admin lock behave the same; A's Assistant activity lists B's inline actions. (The acting-as part of this test is verified after US4, see decision 3.)

### Tests for User Story 3 ⚠️

- [ ] T070 [P] [US3] Extend `packages/features/assistant-access/lib/service/DelegationService.test.ts` with: `updateLevel` refuses `LEVEL_ABOVE_MAX`; `updateLabel` validation; `remove` (ACTIVE only) → REVOKED with `REMOVED_BY_PRINCIPAL` and removal email; `leave` → LEFT with `LEFT_BY_ASSISTANT` and left email; `endAllForUser(userId, "ACCOUNT_LOCKED")` revokes every ACTIVE delegation where the user is either party; terminal states cannot transition
- [ ] T071 [P] [US3] Write handler tests for `principal.{updateLevel,updateLabel,remove,activity}` and `assistant.leave` in `packages/trpc/server/routers/viewer/assistantAccess/principal/principal.manage.handlers.test.ts`, including that `activity` returns only the caller's rows from the last 90 days
- [ ] T072 [P] [US3] Add test cases to `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.test.ts` asserting that locking a user calls `DelegationService.endAllForUser(userId, "ACCOUNT_LOCKED")`

### Implementation for User Story 3

- [ ] T073 [US3] Add `updateLevel`, `updateLabel`, `remove`, `leave`, `endAllForUser`, `listActivityForPrincipal` to `packages/features/assistant-access/lib/service/DelegationService.ts`, setting data-model.md `AssistantDelegation.endReason` and `.endedAt` per the state machine and logging `LEVEL_CHANGED`, `LABEL_CHANGED`, `REVOKED`, `LEFT` events
- [ ] T074 [P] [US3] Create templates `packages/emails/src/templates/AssistantRemovedEmail.tsx` and `AssistantLeftEmail.tsx` (exported from `index.ts`), classes `packages/emails/templates/assistant-removed-email.ts` and `assistant-left-email.ts`, and add `sendAssistantRemovedEmail` / `sendAssistantLeftEmail` to `packages/emails/assistant-access-email-service.ts` (FR-018)
- [ ] T075 [P] [US3] Create schemas and handlers `updateLevel`, `updateLabel`, `remove`, `activity` in `packages/trpc/server/routers/viewer/assistantAccess/principal/` (activity maps to data-model.md `AssistantActivityItemDto`) and `leave` in `packages/trpc/server/routers/viewer/assistantAccess/assistant/` (clears the `cal.acting-as` cookie when it points at this delegation), and wire them in `_router.tsx`
- [ ] T076 [P] [US3] Call `DelegationService.endAllForUser(userId, "ACCOUNT_LOCKED")` from `packages/trpc/server/routers/viewer/admin/lockUserAccount.handler.ts` and `packages/features/api-keys-legacy/api-keys/lib/autoLock.ts`, catching and logging errors so locking itself never fails (research D17)
- [ ] T077 [US3] Make `apps/web/modules/assistant-access/components/AssistantRow.tsx` interactive (change level within `maxLevel`, edit label, Remove with confirmation, capped-level notice) and add Leave with confirmation to the "People I assist" section in `apps/web/modules/assistant-access/views/assistants-settings-view.tsx`
- [ ] T078 [US3] Create view `apps/web/modules/assistant-access/views/assistant-activity-view.tsx` (cursor list, assistant filter) and page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/activity/page.tsx`, linked from the "My assistants" section (FR-041)
- [ ] T079 [US3] Add all US3 strings (level change, remove, leave, activity, removed/left emails) to `packages/i18n/locales/en/common.json`

**Checkpoint**: All P1 stories are complete (plan.md: "The P1 stories (1–3) are complete after PR 10").

---

## Phase 6: User Story 4 - Assistant acts as the principal within the granted level (Priority: P2)

**PRs**: 7 (tRPC enforcement and privacy guards), 8 (pages, proxy, shell UI, `actingAs.*`)

**Goal**: Assistants switch into a principal's account from the avatar menu, see a banner, use only in-level pages and procedures (enforced on the server, deny by default), and switch back without signing out.

**Independent Test**: quickstart.md §6 — B at Bookings acts as A; only Bookings shows; `/availability`, `/event-types`, `/settings/my-account/profile` redirect to `/bookings/upcoming`; `viewer.availability.schedule.update` / `viewer.eventTypes.update` return `FORBIDDEN` `ASSISTANT_ACCESS_REFUSED`; at Full the event-type edit saves; `apiKeys`, `webhook`, `assistantAccess.principal.*` are refused at every level; troubleshoot shows only "Busy"; Switch back restores B. Also re-run quickstart.md §5 step 1–2 (revocation while acting).

### Tests for User Story 4 ⚠️

- [ ] T080 [P] [US4] Write `packages/features/assistant-access/lib/actingAsCookie.test.ts`: round-trip sign/verify of `v1.<delegationId>.<assistantUserId>.<issuedAt>.<sig>`; tampered fields, wrong key and malformed values fail (contracts/acting-as-policy.md §1)
- [ ] T081 [P] [US4] Write `packages/features/assistant-access/lib/service/ActingAsResolver.test.ts`: `none` without cookie; `ended("invalid")` for bad signature or mismatched assistant; `ended("impersonation")`; `ended("disabled")`; `ended("revoked")` for REVOKED, LEFT, missing, reassigned, locked principal or locked assistant; `active` with `level = min(level, maxLevel)`; no caching between calls (FR-017, SC-004)
- [ ] T082 [P] [US4] Write `packages/trpc/server/routers/viewer/assistantAccess/actingAsPolicy.exhaustive.test.ts`: every key of `appRouter._def.procedures` is in `TRPC_POLICY`, and no path matching the always-refused patterns is classified `principal` (contracts/acting-as-policy.md §4)
- [ ] T083 [P] [US4] Write `packages/trpc/server/middlewares/sessionMiddleware.actingAs.test.ts`: in-level `principal` path swaps `ctx.user` and sets `ctx.actingAs` / `ctx.actor`; out-of-level and `never`/unlisted paths → `FORBIDDEN` `ASSISTANT_ACCESS_REFUSED` and an `ACTING_AS_REFUSED` event; `assistant` paths unchanged; `ended` → `FORBIDDEN` `ACTING_AS_ENDED` and the cookie cleared
- [ ] T084 [P] [US4] Add privacy test cases: `viewer.availability.user` returns no titles when `ctx.actingAs` is set (`packages/trpc/server/routers/viewer/availability/user.handler.test.ts`); `viewer.me.get` reduced projection (`packages/trpc/server/routers/viewer/me/get.handler.test.ts`); `viewer.calendars.connectedCalendars` omits `credential` and error details when acting (`packages/trpc/server/routers/viewer/calendars/connectedCalendars.handler.test.ts`)
- [ ] T085 [P] [US4] Write handler tests for `actingAs.{current,start,stop}` in `packages/trpc/server/routers/viewer/assistantAccess/actingAs/actingAs.handlers.test.ts`: `start` refuses a delegation not ACTIVE for the real signed-in user (chaining, FR-026) and refuses `IMPERSONATION_CONFLICT`; sets and clears the cookie; logs started/stopped events

### Implementation for User Story 4

- [ ] T086 [P] [US4] Implement `packages/features/assistant-access/lib/actingAsCookie.ts` (HKDF of `NEXTAUTH_SECRET` with label `assistant-acting-as`, HMAC-SHA256, base64url, constant-time compare, cookie attributes and `__Secure-` prefix per contracts/acting-as-policy.md §1)
- [ ] T087 [US4] Implement `packages/features/assistant-access/lib/service/ActingAsResolver.ts` (`resolveActingAs({ sessionUser, cookieValue })` in the exact check order of contracts/acting-as-policy.md §2, one delegation query plus the uncached flag read) with `di/ActingAsResolver.module.ts` and `.container.ts`
- [ ] T088 [US4] Implement `packages/features/assistant-access/lib/actingAsPolicy.ts`: `Classification` type, `TRPC_POLICY` classifying **every** current tRPC procedure path (starting from the excerpt in contracts/acting-as-policy.md §4; the `assistantAccess.principal.*` and `admin.*` paths are `never`), `ALWAYS_REFUSED_PATTERNS`, `PAGE_AREAS` (§5 table) and `PROXY_ALLOWED_PATH_PREFIXES` for `proxy.ts`
- [ ] T089 [US4] Change `isAuthed` in `packages/trpc/server/middlewares/sessionMiddleware.ts` to read the `cal.acting-as` cookie, call `resolveActingAs`, apply the classification (swap to the principal via `getUserFromSession` only for in-level `principal` paths), set `ctx.actingAs` / `ctx.actor`, refuse everything else with `TRPCError` `FORBIDDEN` and the causes from contracts/acting-as-policy.md §4, and clear the cookie plus set the `cal.acting-as-ended` flash cookie on `ended`; for successful in-level mutations outside `bookings`, log the assistant and principal through `@calcom/lib/logger` and call `touchLastActivity` (decision 5)
- [ ] T090 [US4] Handle the `ACTING_AS_ENDED` cause in the tRPC client links in `packages/trpc/react/trpc.ts` by reloading to `/bookings/upcoming?actingAsEnded=1` (research D2)
- [ ] T091 [P] [US4] Apply the privacy guards: `isOwnAvailability = user.id === ctx.user.id && !ctx.actingAs` in `packages/trpc/server/routers/viewer/availability/user.handler.ts`; reduced projection (no identity-provider, 2FA, password, API-key, billing `metadata` or secondary-email fields) when `ctx.actingAs` is set in `packages/trpc/server/routers/viewer/me/get.handler.ts`; omit `credential` objects and error details when acting in `packages/trpc/server/routers/viewer/calendars/connectedCalendars.handler.ts` (contracts/acting-as-policy.md §7, FR-028, FR-030)
- [ ] T092 [US4] Create schemas and handlers `current`, `start`, `stop` in `packages/trpc/server/routers/viewer/assistantAccess/actingAs/` per contracts/trpc-assistant-access.md "Acting-as" and wire them into `_router.tsx`
- [ ] T093 [US4] Create `apps/web/lib/assistant-access/getActingAwarePageSession.ts` (`{ session, userId, actingAs }`; out-of-level area → `redirect("/bookings/upcoming")`; ended → clear cookie and `redirect("/assistant-inbox?actingAsEnded=1")`) and extend `apps/web/lib/assistant-access/resolveActingAsForRoute.ts` with the acting-as cookie path (contracts/acting-as-policy.md §5, §6)
- [ ] T094 [US4] Opt the bookings-area pages in by calling `getActingAwarePageSession({ area: "bookings" })` from `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx` and the `booking/[uid]/logs` `page.tsx`
- [ ] T095 [US4] Opt the availability-area pages in with `getActingAwarePageSession({ area: "availability" })` in the `page.tsx` files of `/availability`, `/availability/[schedule]`, `/availability/troubleshoot` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/out-of-office/page.tsx`
- [ ] T096 [US4] Opt the event-types-area pages in with `getActingAwarePageSession({ area: "event_types" })` in the `page.tsx` files of `/event-types`, `/event-types/[type]` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/calendars/page.tsx` (install/remove controls hidden while acting), and make `apps/web/app/api/availability/calendar/route.ts` use `resolveActingAsForRoute({ area: "event_types" })`
- [ ] T097 [US4] Extend `apps/web/proxy.ts` (matcher and handler): when the `cal.acting-as` cookie is present, redirect page paths outside `PROXY_ALLOWED_PATH_PREFIXES` to `/bookings/upcoming`, with no database access (UX only)
- [ ] T098 [P] [US4] Create hook `apps/web/modules/assistant-access/hooks/useActingAs.ts` (wraps `actingAs.current`, `start`, `stop`) and banner `apps/web/modules/shell/banners/ActingAsBanner.tsx` ("Acting as {name} · {level} · Switch back", ended notice), and render it from `apps/web/modules/shell/banners/LayoutBanner.tsx` / `useBanners.ts`
- [ ] T099 [P] [US4] Add the "Act as" submenu (exactly the active principals, plus "Switch back" while acting) to `apps/web/modules/shell/user-dropdown/UserDropdown.tsx`
- [ ] T100 [US4] Filter `apps/web/modules/shell/navigation/Navigation.tsx` while acting: hide items outside the level and hide "Apps" and "More" at every level (FR-025)
- [ ] T101 [US4] Add all US4 strings (banner, Act as menu, ended notice, refusal messages) to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md §5 (acting-as part) and §6 pass; P2 acting-as is complete.

---

## Phase 7: User Story 5 - Assistant gets requests in team chat and handles them from there (Priority: P2)

**PRs**: 2 (safe HTTP client), 12 (chat notifications and decide page)

**Goal**: Assistants configure a per-principal chat channel, send a sample, and receive one formatted message per event; Accept/Decline open a signed-in confirmation page; delivery is SSRF-safe with retries.

**Independent Test**: quickstart.md §7 — loopback and metadata URLs refused (also after allowlisting metadata); sample to an allowlisted receiver shows status and ≤ 500-char body; a 307 to loopback is refused; a new request produces one JSON message with the required fields and `/assistant/decide/<uid>?action=accept`; signed-out → login; non-delegate refused; second click shows status; receiver down → retries at ~+1/+3/+6 min and `lastDeliveryStatus` shows the failure.

### Tests for User Story 5 ⚠️

- [ ] T102 [P] [US5] Write `packages/lib/safeOutboundHttp.test.ts` with an injected resolver and a local HTTP server: scheme and userinfo refusals; any refused resolved address refuses the request; allowlisted host allowed; always-refused addresses refused even when allowlisted; redirect to a refused address refused; more than 3 redirects → `too_many_redirects`; 303 is non-success; body snippet ≤ 500 chars and only for text/JSON; 10 s total timeout; the socket connects to the validated address (rebinding)
- [ ] T103 [P] [US5] Write formatter tests in `packages/features/assistant-access/lib/chat/formatters/formatters.test.ts` (one `describe` per kind): payload shape per contracts/chat-messages.md "Per-kind payloads", escaping of user strings, Zulip form encoding, attendee email omitted when contact is off, Accept/Decline only for requests needing confirmation
- [ ] T104 [P] [US5] Write `packages/features/assistant-access/lib/chat/ChatMessageBuilder.test.ts`: fields per contracts/chat-messages.md "Message content" (time in the principal's zone, "+N more", only "show in notifications" answers, links), and that no `oneTimePassword`, `/api/verify-booking-token` link or chat URL ever appears
- [ ] T105 [P] [US5] Write `packages/features/assistant-access/lib/service/AssistantNotificationService.test.ts` (one task per eligible assistant; skips disabled event, no channel, locked user, flag off, non-ACTIVE; enqueue errors are swallowed and logged) and `packages/features/assistant-access/lib/service/ChatDeliveryService.test.ts` (re-checks eligibility at send time; on failure enqueues attempt n+1 at +1/+3/+6 min up to attempt 4; writes `lastDeliveryStatus`, `lastDeliveryAt` and a `CHAT_DELIVERY` event with status and latency)
- [ ] T106 [P] [US5] Write handler tests for `assistant.updatePreferences` (chat fields), `assistant.sendSample` and `inbox.decisionContext` in `packages/trpc/server/routers/viewer/assistantAccess/assistant/chat.handlers.test.ts`: `CHAT_URL_REFUSED` with reason; URL stored encrypted with hint; principal's `list` shows only the hint; sample rate limit 10/min; `decisionContext.canDecide` false for non-delegates and handled bookings

### Implementation for User Story 5

- [ ] T107 [US5] Implement `packages/lib/safeOutboundHttp.ts` exporting `safeOutboundPost` and `validateOutboundUrl` with the signatures and normative destination rules 1–7 of contracts/chat-messages.md "Safe outbound HTTP", using `node:http`/`node:https` with a custom `lookup` that returns only the validated address and `ipClassification.ts` for classification
- [ ] T108 [P] [US5] Implement the seven formatters `packages/features/assistant-access/lib/chat/formatters/{slack,googleChat,msTeams,mattermost,rocketChat,zulip,generic}.ts` and a kind → formatter map (no barrel `index.ts`) in `packages/features/assistant-access/lib/chat/formatterMap.ts` keyed by data-model.md `AssistantDelegation.chatKind` values (no `if` chains — plan gate G7)
- [ ] T109 [US5] Implement `packages/features/assistant-access/lib/chat/ChatMessageBuilder.ts` building the view from a booking, the principal and data-model.md `AssistantDelegation.includeAttendeeContact` (translated event label in the assistant's locale)
- [ ] T110 [US5] Add the chat-channel part of `updatePreferences` to `packages/features/assistant-access/lib/service/DelegationService.ts`: validate with `validateOutboundUrl` and the settings allowlist, store data-model.md `AssistantDelegation.chatUrlEncrypted` with `symmetricEncrypt(url, CALENDSO_ENCRYPTION_KEY)` together with `AssistantDelegation.chatKind` and `AssistantDelegation.chatUrlHint`; decrypt only in `listForAssistant` for the owning assistant (FR-032)
- [ ] T111 [US5] Implement `packages/features/assistant-access/lib/service/ChatDeliveryService.ts` (`deliver({ delegationId, bookingUid, event, attempt })` and `sendSample(delegationId)` with fixed sample data) plus `di/ChatDeliveryService.module.ts` and `.container.ts`
- [ ] T112 [US5] Implement `packages/features/assistant-access/lib/service/AssistantNotificationService.ts` (`onBookingEvent({ bookingId, event })` fan-out with `referenceUid = <bookingUid>:<event>:<delegationId>:<attempt>`) plus `di/` module and container
- [ ] T113 [US5] Add the `assistantChatDelivery` payload per data-model.md "Task" `assistantChatDelivery` (`attempt: 1 | 2 | 3 | 4`) to `TaskPayloads` in `packages/features/tasker/tasker.ts`, create handler `packages/features/assistant-access/lib/tasker/chatDelivery.ts` (zod-validated, dynamic import of the container) and register it in `packages/features/tasker/tasks/index.ts`
- [ ] T114 [US5] Call `AssistantNotificationService.onBookingEvent` next to the existing webhook triggers in `packages/features/bookings/lib/handleBookingRequested.ts` (requested), `packages/features/bookings/lib/handleCancelBooking.ts` (cancelled, including request-reschedule) and `packages/features/bookings/lib/service/RegularBookingService.ts` (rescheduled), wrapped so failures never affect the booking (FR-036)
- [ ] T115 [US5] Extend `packages/trpc/server/routers/viewer/assistantAccess/assistant/updatePreferences.schema.ts` / `.handler.ts` with `chatKind` and `chatUrl`, and add `sendSample.handler.ts` / `.schema.ts` (rate-limited 10/min/user) in the same folder, per contracts/trpc-assistant-access.md "Assistant side"
- [ ] T116 [US5] Add `inbox/decisionContext.handler.ts` / `.schema.ts` in `packages/trpc/server/routers/viewer/assistantAccess/inbox/` and accept `mode: "chat_link" | "digest_link"` on `inbox.confirm` / `inbox.decline`
- [ ] T117 [P] [US5] Add chat channel fields (kind select, URL, last delivery status) to `apps/web/modules/assistant-access/components/PrincipalPreferencesForm.tsx` and create `apps/web/modules/assistant-access/components/SendSampleDialog.tsx` (HTTP status, latency, ≤ 500-char body or error)
- [ ] T118 [US5] Create page `apps/web/app/(use-page-wrapper)/assistant/decide/[bookingUid]/page.tsx` (signed-out → login with `callbackUrl`; flag check) and view `apps/web/modules/assistant-access/views/decide-view.tsx` (booking summary, current status, one-click Accept/Decline via `inbox.confirm` / `inbox.decline` with the mode from `?src=chat|digest`, refusal message for non-delegates) (FR-038)
- [ ] T119 [US5] Add all US5 strings (chat kinds, preferences, sample dialog, refusal reasons, decide page, chat event labels and button texts) to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md §7 passes; all P2 stories complete.

---

## Phase 8: User Story 6 - Assistant sees the principal's free/busy week (Priority: P3)

**PR**: 11

**Goal**: A busy-only week view of a principal's working hours, Cal.diy bookings and anonymous busy blocks.

**Independent Test**: quickstart.md §8 step 1 — A's connected event "Doctor appointment" shows as an untitled "Busy" block; A's Cal.diy booking shows with its title.

### Tests for User Story 6 ⚠️

- [ ] T120 [P] [US6] Write `packages/features/assistant-access/lib/service/PrincipalWeekService.test.ts`: non-booking blocks carry only `{ kind: "busy", start, end }` even when the provider returns `title`/`source`; Cal.diy bookings appear as `kind: "booking"` with title and uid; working hours are mapped; refused without an ACTIVE delegation
- [ ] T121 [P] [US6] Write `packages/trpc/server/routers/viewer/assistantAccess/inbox/principalWeek.handler.test.ts` (any level allowed; non-delegate → `NOT_FOUND`)

### Implementation for User Story 6

- [ ] T122 [US6] Implement `packages/features/assistant-access/lib/service/PrincipalWeekService.ts` calling `getUserAvailability` for the principal in `"slots"` mode and mapping to data-model.md `PrincipalWeekDto` (research D14), plus `di/` module and container
- [ ] T123 [US6] Add `inbox/principalWeek.handler.ts` / `.schema.ts` in `packages/trpc/server/routers/viewer/assistantAccess/inbox/` and wire it into `_router.tsx`
- [ ] T124 [US6] Create view `apps/web/modules/assistant-access/views/principal-week-view.tsx` (read-only week grid reusing `@calcom/features/calendars/weeklyview`) and page `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/calendar/[principalId]/page.tsx`, and add the per-principal "Calendar" tab link in `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx`
- [ ] T125 [US6] Add US6 strings ("Busy", Calendar tab, week navigation) to `packages/i18n/locales/en/common.json`

**Checkpoint**: quickstart.md §8 step 1 passes.

---

## Phase 9: User Story 7 - Daily digest email (Priority: P3)

**PR**: 13

**Goal**: One email per assistant at 07:00 local time covering principals with the digest on; nothing sent when empty; plus the expiry sweep and event pruning that run on the same cron.

**Independent Test**: quickstart.md §8 step 2 — with B in Europe/Oslo, digest on for A1 and off for A2, the cron at 07:00–07:14 Oslo time enqueues one digest containing only A1's items; a second cron run in the same window sends nothing.

### Tests for User Story 7 ⚠️

- [ ] T126 [P] [US7] Write `packages/features/assistant-access/lib/service/AssistantDigestService.test.ts` with a fake clock: selects assistants whose local time is in `[07:00, 07:15)` including :30/:45 offsets; `referenceUid = digest:<assistantId>:<localDate>`; covers only digest-enabled ACTIVE delegations; sends nothing when empty; Accept/Decline links point to `/assistant/decide/...`; attendee email honours `includeAttendeeContact`
- [ ] T127 [P] [US7] Write `apps/web/app/api/cron/assistant-digest/route.test.ts`: rejects missing/invalid `CRON_API_KEY` / `CRON_SECRET`; calls enqueue, invitation sweep, join-code clearing and 180-day prune

### Implementation for User Story 7

- [ ] T128 [US7] Implement `packages/features/assistant-access/lib/service/AssistantDigestService.ts` (`enqueueDue(now)` using `Intl.DateTimeFormat`/`date-fns` for local time, `buildAndSend({ assistantId, localDate })`) plus `di/` module and container
- [ ] T129 [P] [US7] Create `packages/emails/src/templates/AssistantDigestEmail.tsx` (exported from `index.ts`) and `packages/emails/templates/assistant-digest-email.ts`, and add `sendAssistantDigestEmail` to `packages/emails/assistant-access-email-service.ts` (FR-037, FR-039, FR-040)
- [ ] T130 [US7] Add the `assistantDigest` payload per data-model.md "Task" `assistantDigest` (`localDate` as `YYYY-MM-DD`) to `packages/features/tasker/tasker.ts`, create handler `packages/features/assistant-access/lib/tasker/digest.ts`, and register it in `packages/features/tasker/tasks/index.ts`
- [ ] T131 [US7] Create cron route `apps/web/app/api/cron/assistant-digest/route.ts` (existing cron auth pattern) that enqueues due digests, sweeps PENDING/AWAITING_APPROVAL rows past data-model.md `AssistantDelegation.expiresAt` to EXPIRED, clears `AssistantDelegation.joinCode` older than 24 h, and prunes `AssistantAccessEvent` rows older than 180 days (data-model.md "Retention"); add `{ "path": "/api/cron/assistant-digest", "schedule": "*/15 * * * *" }` to `apps/web/vercel.json`
- [ ] T132 [US7] Add US7 strings (digest subject, sections, empty-state never sent) to `packages/i18n/locales/en/common.json`

**Checkpoint**: All seven stories complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end coverage, flag-off behaviour, checks and docs

- [ ] T133 [P] Write Playwright E2E `apps/web/playwright/assistant-access.e2e.ts` covering Stories 1–4 (invite + link join, code join + approval, inbox confirm with attribution, tampered booking refused, revoke while acting, level-based redirects and refusals); runs only with the `ready-for-e2e` label
- [ ] T134 [P] Verify flag-off behaviour across surfaces (quickstart.md §9): settings page 404, inbox and Act as hidden, invitation links "not available", acting-as tab returns to own account, records kept; fix any surface that does not check the flag
- [ ] T135 [P] Audit every new UI, email and chat string against `packages/i18n/locales/en/common.json` and remove any hard-coded text (FR-043)
- [ ] T136 [P] Security pass against SC-005/SC-006: confirm no new query uses `include`, no DTO or log line contains `chatUrlEncrypted`, `inviteTokenHash`, tokens, codes or `credential.key`, and every `assistantAccess.*` handler applies its ownership rule
- [ ] T137 [P] Add the self-hosting note (call `/api/cron/assistant-digest` every 15 minutes and `/api/tasks/cron` every minute with `Authorization: Bearer $CRON_SECRET`) next to the existing cron documentation in `apps/web/README.md` or the existing self-hosting docs page
- [ ] T138 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn test` for the paths in quickstart.md §1; fix failures (types first) and confirm ≥ 80% coverage on new code
- [ ] T139 Run the full manual validation in `specs/001-assistant-access/quickstart.md` §2–§9 and record results in the PR descriptions

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; **blocks all stories**. T005 → T006 → T007 are sequential (same schema file, then migration); repositories (T012–T014) need T007; services need repositories and T020 DI tokens.
- **US1 (Phase 3)**: after Foundational. No dependency on other stories.
- **US2 (Phase 4)**: after Foundational. Needs active delegations to exist, which tests can seed directly; in the product, US1 creates them.
- **US3 (Phase 5)**: after US1 (extends `DelegationService`, the settings view and the email service). Its acting-as verification completes after US4.
- **US4 (Phase 6)**: after Foundational and US1 (`DelegationService`); T088's exhaustive policy must classify every procedure added by US1–US3, so finish it after those are merged or update it when they land.
- **US5 (Phase 7)**: after US1 (preferences) and US2 (`inbox.confirm/decline`, `delegatedContext.ts`).
- **US6 (Phase 8)**: after US2 (inbox view and router).
- **US7 (Phase 9)**: after US5 (decide page links and `ChatMessageBuilder` field rules) and US1.
- **Polish (Phase 10)**: after the desired stories.

### Story completion order

```text
Setup → Foundational ─┬─► US1 ─┬─► US3 ───────────────┐
                      │        ├─► US4 (acting-as) ───┤
                      └─► US2 ─┴─► US5 ─► US7         ├─► Polish
                             └───► US6 ───────────────┘
```

### Within Each User Story

- Tests first; they should fail before implementation.
- Repositories → services → DI → tRPC handlers → pages/views → i18n.
- Edits to the same file (`DelegationService.ts`, `_router.tsx`, `common.json`, `Navigation.tsx`) are sequential across stories.

### Parallel Opportunities

- Setup: T002, T003, T004.
- Foundational: T008–T011, T012–T014 (after T007), T015/T016, T018/T019 (independent of the schema), T021, T025–T027, T029–T031.
- US1: tests T033–T036; emails T040/T041 alongside handlers T043/T044 and admin T046/T047; components T048/T049.
- US2: tests T054–T057; T058, T062, T063, T066 in parallel.
- US4: tests T080–T085; T086 with T088; shell UI T098/T099.
- US5: `safeOutboundHttp` (T102, T107) can start right after Foundational, in parallel with any story; formatters T108 alongside T109–T112.
- US6 and US3 can run in parallel with US4/US5 by different developers.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "JoinCodeService.test.ts in packages/features/assistant-access/lib/service/"
Task: "DelegationService.test.ts (invitation half) in packages/features/assistant-access/lib/service/"
Task: "principal/assistant handler tests in packages/trpc/server/routers/viewer/assistantAccess/"
Task: "admin assistantAccess handler test in packages/trpc/server/routers/viewer/admin/"

# Once DelegationService exists:
Task: "AssistantInvitationEmail / AssistantActivatedEmail templates in packages/emails/src/templates/"
Task: "principal.* handlers in packages/trpc/server/routers/viewer/assistantAccess/principal/"
Task: "assistant.* handlers in packages/trpc/server/routers/viewer/assistantAccess/assistant/"
Task: "admin page and view for /settings/admin/assistant-access"
```

## Parallel Example: User Story 2

```bash
Task: "PrismaAssistantInboxRepository.integration-test.ts"
Task: "AssistantInboxService.test.ts"
Task: "inbox handler tests"
Task: "BaseScheduledEmail on-behalf-of test"
# then
Task: "PrismaAssistantInboxRepository.ts"
Task: "handleCancelBooking / handleMarkNoShow actingAs passthrough"
Task: "on-behalf-of line in email templates"
Task: "InboxFilters / InboxRow / InboxActions components"
```

## Parallel Example: User Story 5

```bash
Task: "safeOutboundHttp.test.ts + safeOutboundHttp.ts in packages/lib/"
Task: "formatters/*.ts + formatters.test.ts in packages/features/assistant-access/lib/chat/"
Task: "PrincipalPreferencesForm chat fields + SendSampleDialog in apps/web/modules/assistant-access/components/"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational.
2. Phase 3 (US1): invite, join by link or code, approval, admin limits.
3. **Stop and validate** with quickstart.md §2–§3. The flag stays off in production until US2 and US3 land, because a delegation without a way to use or revoke it is not useful to partners.

### Incremental Delivery

1. Foundation + US1 → delegations can be created (MVP, behind the flag).
2. + US2 → assistants work from the inbox (first partner-visible value).
3. + US3 → full management, audit and revocation; **P1 complete — beta-ready**.
4. + US4 → acting-as with server-side enforcement.
5. + US5 → chat notifications.
6. + US6, US7 → Calendar tab and digest.

Each increment maps to the stacked PRs in plan.md "Delivery sequence" (each < 500 lines, < 10 code files, flag-inert until enabled).

### Parallel Team Strategy

After Foundational: developer A takes US1 → US3; developer B takes US2 → US6; developer C starts `safeOutboundHttp` (US5) and then US4 once US1's procedures exist; US7 follows US5.

---

## Notes

- [P] = different files, no dependency on incomplete tasks; [USn] maps to spec.md user stories.
- data-model.md is the canonical source for field constraints; tasks cite `Entity.field` instead of restating them.
- Never use `include`, `as any` or barrel imports; `packages/features/assistant-access` must not import `@calcom/trpc`.
- Commit after each task or logical group with conventional commits (`feat(assistant-access): …`); open PRs as drafts.
