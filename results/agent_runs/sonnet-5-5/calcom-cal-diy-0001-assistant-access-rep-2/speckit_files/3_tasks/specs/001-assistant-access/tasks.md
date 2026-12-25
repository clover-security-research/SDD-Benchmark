---

description: "Task list for Assistant Access"
---

# Tasks: Assistant Access

**Input**: Design documents from `/specs/001-assistant-access/`

**Prerequisites**: plan.md, spec.md, research.md (D1–D19), data-model.md, contracts/ (trpc-assistants, capability-policy, http-routes, chat-payloads), quickstart.md

**Tests**: Tests are included. plan.md requires per-slice Vitest tests, a policy-map completeness test, an SSRF matrix and an E2E (SC-004, SC-009, 80% coverage rule). Tests are written before the implementation they cover.

**Organization**: Grouped by user story. Paths are repo-root relative. Repo rules apply to every task: Prisma `select` only and only inside repositories, `ErrorWithCode` outside routers, DI via moduleLoader, no barrel imports, no `as any`, `import type`, all UI/email strings in `packages/i18n/locales/en/common.json`, never expose `credential.key`, never edit `*.generated.ts`. Constrained fields are cited as `data-model.md` `Entity.field`.

## Format: `- [ ] [ID] [P?] [Story] Description with file path`

- **[P]**: parallelizable (different files, no dependency on an incomplete task)
- **[Story]**: US1–US6 per spec.md (US1 invite/join, US2 inbox, US3 acting-as, US4 chat, US5 manage/audit, US6 admin)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag, schema, DTOs and error codes shared by every story (plan delivery slice 1)

- [ ] T001 Add `assistant-access` to `AppFlags` in `packages/features/flags/config.ts` and create the seed migration `packages/prisma/migrations/<ts>_seed_assistant_access_feature/migration.sql` (OPERATIONAL, `enabled=false`, per `agents/rules/data-prisma-feature-flags.md`)
- [ ] T002 Add enums and models `AssistantDelegation`, `AssistantChatDelivery`, `AssistantActionLink`, `AssistantAccessSettings` plus `User` back-relations to `packages/prisma/schema.prisma`, with every field, default, relation and index as defined in `data-model.md` (`AssistantDelegation.*`, `AssistantChatDelivery.*`, `AssistantActionLink.*`, `AssistantAccessSettings.*`)
- [ ] T003 Create migration `packages/prisma/migrations/<ts>_assistant_access/migration.sql` (generate with `yarn prisma migrate dev --create-only`) and append the raw SQL from `data-model.md`: partial unique index on `AssistantDelegation.joinCode` (PENDING), partial unique index on `AssistantDelegation.principalId`+`assistantId` (ACTIVE), `CHECK (principalId <> assistantId)`, and the `AssistantAccessSettings` id=1 seed row; run `yarn prisma generate`
- [ ] T004 [P] Create string-literal DTOs and level/capability unions in `packages/lib/dto/assistantAccess.ts` (`AssistantForPrincipalDto`, `PendingInvitationDto`, `PrincipalForAssistantDto`, `InboxBookingDto`, `BusyBlockDto`, `ChatDeliveryDto`, `ActivityItemDto`) with Zod schemas; no Prisma enum imports
- [ ] T005 [P] Add `AssistantAccessDisabled`, `AssistantLevelAboveMaximum`, `AssistantLimitReached`, `AssistantSelfDelegation`, `AssistantAlreadyActive`, `AssistantInvitationInvalid`, `AssistantRateLimited`, `AssistantForbidden`, `AssistantDestinationRejected` to `packages/lib/errorCodes.ts`
- [ ] T006 [P] Create DI tokens in `packages/features/assistant-access/di/tokens.ts` and register them in `packages/features/di/tokens.ts`
- [ ] T007 [P] Create `packages/features/assistant-access/lib/accessLevels.ts`: level ordering, `min(level, max)` clamp helper, level → capability sets (spec FR-010)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Repositories, settings and authorization core needed by all stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T008 [P] Implement `PrismaAssistantAccessSettingsRepository` in `packages/features/assistant-access/repositories/PrismaAssistantAccessSettingsRepository.ts` (read/update singleton `AssistantAccessSettings.maxAccessLevel`, `AssistantAccessSettings.maxAssistantsPerPrincipal`, `AssistantAccessSettings.allowedInternalDestinations`) and its DI module
- [ ] T009 [P] Implement `PrismaAssistantDelegationRepository` in `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.ts` (`select` only; methods: findById, findActiveByAssistantId, findActiveByPrincipalId, findPendingByTokenHash, findPendingByJoinCode, countActiveAndPendingByPrincipal, create, atomic `acceptPending` via `UPDATE … WHERE status='PENDING'`, updateLevelAndLabel, end transitions per the `data-model.md` state diagram, throttled `touchLastActivity`; never select `AssistantDelegation.chatUrlEncrypted` except in a dedicated delivery method) and its DI module
- [ ] T010 [P] Implement `PrismaAssistantActionLinkRepository` in `packages/features/assistant-access/repositories/PrismaAssistantActionLinkRepository.ts` (create group, `consumeGroup` atomic update, deleteUnusedByDelegation, purgeExpired; fields `AssistantActionLink.tokenHash`, `AssistantActionLink.groupId`, `AssistantActionLink.usedAt`) and its DI module
- [ ] T011 [P] Implement `PrismaAssistantChatDeliveryRepository` in `packages/features/assistant-access/repositories/PrismaAssistantChatDeliveryRepository.ts` (create, record attempt, list last 20 by delegation, purge older than 30 days) and its DI module
- [ ] T012 Implement `AssistantAccessSettingsService` in `packages/features/assistant-access/services/AssistantAccessSettingsService.ts` (isEnabled via existing `FeaturesRepository`, get/update settings, reject loopback/link-local/metadata entries for `AssistantAccessSettings.allowedInternalDestinations`, range-check `AssistantAccessSettings.maxAssistantsPerPrincipal`) and DI module/container (depends on T008)
- [ ] T013 Implement `DelegationAuthorizationService` in `packages/features/assistant-access/services/DelegationAuthorizationService.ts` (D2: load delegation, require ACTIVE, feature enabled, principal and assistant not locked, clamp level to instance max; `authorize({assistantId, principalId|delegationId, capability})`, batched variant for inbox) and DI module/container (depends on T009, T012)
- [ ] T014 [P] Unit tests for `accessLevels.ts` and `DelegationAuthorizationService` (revoked, left, locked, feature off, clamped level, wrong assistant) in `packages/features/assistant-access/services/DelegationAuthorizationService.test.ts`
- [ ] T015 [P] Integration tests for the delegation repository constraints (self-delegation check, duplicate ACTIVE, partial unique join code, concurrent accept) in `packages/features/assistant-access/repositories/PrismaAssistantDelegationRepository.integration-test.ts`
- [ ] T016 Create the `viewer.assistants` router skeleton `packages/trpc/server/routers/viewer/assistants/_router.ts` (feature-off → `NOT_FOUND`-equivalent via a shared middleware) and register it in the viewer router; add the admin router skeleton `packages/trpc/server/routers/viewer/admin/assistantAccess/_router.ts`

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Invite and join an assistant (Priority: P1) 🎯 MVP

**Goal**: Principal invites by email, assistant joins by link or 6-digit code, principal is notified.

**Independent Test**: Quickstart invite scenario — create invitation as user A, accept as user B by link and again (new invitation) by code; delegation ACTIVE and principal emailed.

### Tests for User Story 1

- [ ] T017 [P] [US1] Unit tests for `AssistantInvitationService` (limit counting active+pending, level above max, dedupe returns existing and resends, self-invite, expiry, resend rotates token and code, cancel, accept by other address, already-active, concurrent accept single winner, generic invalid error) in `packages/features/assistant-access/services/AssistantInvitationService.test.ts`
- [ ] T018 [P] [US1] Unit tests for join rate limiting (5/15 min per user then 30 min block, 20/15 min per IP, successful joins don't consume budget, identical failure message for unknown/expired/used/cancelled) in `packages/features/assistant-access/services/AssistantInvitationRateLimit.test.ts`

### Implementation for User Story 1

- [ ] T019 [P] [US1] Email templates `assistant-invite`, `assistant-joined` ("<Name> is now your assistant (<level>)", naming the account email and level) in `packages/emails/templates/AssistantInviteEmail.tsx`, `packages/emails/templates/AssistantJoinedEmail.tsx`, with senders added to `packages/emails/email-manager.ts`
- [ ] T020 [US1] Implement `AssistantInvitationService` in `packages/features/assistant-access/services/AssistantInvitationService.ts`: invite, resend, cancel, getInvitation, acceptInvitation, joinWithCode. Token = 32 random bytes stored as `AssistantDelegation.tokenHash`; code from `crypto.randomInt` stored as `AssistantDelegation.joinCode` with collision retry; `AssistantDelegation.inviteeEmail` lower-cased and never used for authorization; `AssistantDelegation.label` and `AssistantDelegation.expiresAt` per `data-model.md`; throws `ErrorWithCode` (depends on T009, T012, T019)
- [ ] T021 [US1] Add join/invite rate limiting (identifiers from `contracts/http-routes.md` Rate limits table, plus the global ceiling from research D9) using `packages/lib/checkRateLimitAndThrowError.ts` inside `AssistantInvitationService`; wire DI module/container `packages/features/assistant-access/di/AssistantInvitationService.module.ts` and `.container.ts`
- [ ] T022 [P] [US1] tRPC `invite`, `resendInvitation`, `cancelInvitation`, `listAssistants` (principal side; join codes returned only here) handlers and Zod schemas in `packages/trpc/server/routers/viewer/assistants/` (`invite.handler.ts`/`.schema.ts`, etc.) per `contracts/trpc-assistants.md`
- [ ] T023 [P] [US1] tRPC `getInvitation`, `acceptInvitation`, `joinWithCode` (`/^\d{6}$/`) handlers and schemas in `packages/trpc/server/routers/viewer/assistants/`
- [ ] T024 [US1] Register the US1 procedures in `packages/trpc/server/routers/viewer/assistants/_router.ts` (depends on T022, T023)
- [ ] T025 [P] [US1] Join page `apps/web/app/(use-page-wrapper)/assistants/join/[token]/page.tsx` (signed-out → `/auth/login?callbackUrl=<same url>`, sign-up preserves callback; generic invalid message) and view `apps/web/modules/assistant-access/views/assistant-join-view.tsx`
- [ ] T026 [P] [US1] Settings → Assistants page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx` (feature-flag check in `page.tsx`), view `apps/web/modules/assistant-access/views/assistants-settings-view.tsx` with invite form, pending list with join codes, resend/cancel, and "Join with a code" dialog; hooks in `apps/web/modules/assistant-access/hooks/useAssistants.ts`; add settings nav item
- [ ] T027 [US1] Add all US1 UI and email strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Assistant Inbox (Priority: P1)

**Goal**: One inbox across all principals with inline booking actions limited to delegation scope, plus busy/free Calendar tab.

**Independent Test**: One assistant, two principals — confirm a request from each inline; attendee emails and booking history name the assistant; guessed booking uid of a non-delegating principal is refused.

### Tests for User Story 2

- [ ] T028 [P] [US2] Unit tests for `AssistantBookingActionService` (no delegation, revoked, other principal's booking, identical `FORBIDDEN` for missing vs not-yours, level check, already-handled second action) in `packages/features/assistant-access/services/AssistantBookingActionService.test.ts`
- [ ] T029 [P] [US2] Unit tests for `AssistantInboxService` (single batched query across principals, grouping via `Map`, default filter, allowedActions from level, revoked principal rows disappear) in `packages/features/assistant-access/services/AssistantInboxService.test.ts`
- [ ] T030 [P] [US2] Unit test that busy blocks contain only `start`/`end` (no title/attendees/source) in `packages/features/assistant-access/services/AssistantAvailabilityService.test.ts`

### Implementation for User Story 2

- [ ] T031 [P] [US2] Extend `BookingAuditContextSchema` with optional `onBehalfOfUserUuid`, `assistantDelegationId`, `via: "assistant-chat-link"` in `packages/features/booking-audit/lib/dto/types.ts` (additive only; D7)
- [ ] T032 [P] [US2] Add optional `actionedBy: { name, onBehalfOf }` prop to attendee confirm/decline/cancel/reschedule/request-reschedule/add-guests/location emails in `packages/emails/templates/` and render "<Action> by <assistant> on behalf of <principal>" when present; output unchanged when absent
- [ ] T033 [US2] Implement `AssistantInboxService` in `packages/features/assistant-access/services/AssistantInboxService.ts` (list across ACTIVE delegations, filters principal/status/date range, `InboxBookingDto` with `allowedActions`; uses existing booking repositories, no Prisma in service) and DI module/container (depends on T013)
- [ ] T034 [US2] Implement `AssistantBookingActionService` in `packages/features/assistant-access/services/AssistantBookingActionService.ts`: resolve `bookingUid → organizer → ACTIVE delegation`, then call existing confirm/decline/reschedule/requestReschedule/cancel/addGuests/editLocation/markNoShow logic with the principal as effective user and the assistant as actor (D6), passing audit context from T031 and `actionedBy` from T032; identical `AssistantForbidden` for unknown and not-yours; DI module/container (depends on T013, T031, T032). May need a thin refactor of handlers under `packages/trpc/server/routers/viewer/bookings/` to extract logic callable with an explicit actor — keep that diff minimal and behaviour-preserving
- [ ] T035 [P] [US2] Implement `AssistantAvailabilityService.getBusyBlocks` in `packages/features/assistant-access/services/AssistantAvailabilityService.ts` reusing the existing busy-time computation and mapping to `BusyBlockDto` (`{start,end}`) at the boundary (D18) and DI module/container
- [ ] T036 [US2] tRPC `inbox.list`, `inbox.calendar`, and `inbox.confirm|decline|reschedule|requestReschedule|cancel|addGuests|editLocation|markNoShow` handlers and schemas in `packages/trpc/server/routers/viewer/assistants/inbox/`; register in `_router.ts`; add `listPrincipals` in `packages/trpc/server/routers/viewer/assistants/listPrincipals.handler.ts`
- [ ] T037 [P] [US2] Inbox page `apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx` (flag + ≥1 ACTIVE delegation re-checked in `page.tsx`; hidden ≠ protected) and views/components in `apps/web/modules/assistant-access/views/assistant-inbox-view.tsx` and `components/` (rows with principal name/avatar, multi-select principal filter, status and date filters, default Needs action, inline actions incl. decline reason dialog, Calendar tab week grid)
- [ ] T038 [US2] Add the Assistant Inbox navigation item (visible only with ≥1 ACTIVE delegation and flag on) in `apps/web/modules/shell/` navigation config; add US2 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 and US2 independently functional

---

## Phase 5: User Story 3 - Act as a principal within the granted level (Priority: P2)

**Goal**: Switch into a principal; pages and every tRPC call are limited by level, re-validated per request.

**Independent Test**: Full-level assistant changes an event type duration; Bookings-level assistant gets `FORBIDDEN` calling `viewer.eventTypes.update` directly; removal mid-session ends access on the next request.

### Tests for User Story 3

- [ ] T039 [P] [US3] Policy-map completeness test walking the merged app router: every procedure in exactly one of `ALLOW`, `NEVER`, `ACTING_AS_SHELL_READS` (new procedure in none fails CI) in `packages/features/assistant-access/lib/capabilityPolicy.integration-test.ts`
- [ ] T040 [P] [US3] Matrix test (each level × each policy entry through a real tRPC caller with an acting-as session), bypass test (Bookings level calls `viewer.eventTypes.update`), revocation test (delete delegation mid-session), and no-chaining test in `packages/trpc/server/middlewares/actingAs.integration-test.ts`
- [ ] T041 [P] [US3] Unit tests for acting-as resolution in `packages/features/auth/lib/getServerSession.test.ts`: cache bypassed for acting-as tokens, revoked/lowered/locked/feature-off falls back to the assistant identity with `actingAsEnded`, assistant `role` never copied, `impersonatedBy.kind = "assistant"`

### Implementation for User Story 3

- [ ] T042 [US3] Implement `packages/features/assistant-access/lib/capabilityPolicy.ts` (`ALLOW[level]`, `NEVER`, `ACTING_AS_SHELL_READS`, default deny) exactly per `contracts/capability-policy.md`; export a `redirectIfActingAsOutsideLevel` and `redirectIfActingAs` helper set in `packages/features/assistant-access/lib/actingAsGuards.ts` and an `assertNotActingAs()` for route handlers
- [ ] T043 [US3] Update `packages/features/auth/lib/getServerSession.ts`: bypass the in-memory `CACHE` for tokens with `actingAs`, re-read the delegation via `DelegationAuthorizationService` every request, swap `session.user` to the principal, set `impersonatedBy` (`kind: "assistant"`, no admin role) and expose `session.actingAs` (D3); extend session types accordingly
- [ ] T044 [US3] Update `packages/features/auth/lib/next-auth-options.ts` `jwt` callback to accept `session.update({ actingAsDelegationId })` only for an active delegation owned by the token's own user and never when already acting-as (no chaining); allow clearing
- [ ] T045 [US3] Enforce the policy in `packages/trpc/server/middlewares/sessionMiddleware.ts` (`isAuthed`): when `session.actingAs` is set, look up the procedure `path`; missing → `FORBIDDEN` (depends on T042, T043)
- [ ] T046 [P] [US3] tRPC `setActingAs` handler/schema in `packages/trpc/server/routers/viewer/assistants/setActingAs.handler.ts` (validates delegation owned by caller, caller not already acting-as) and register in `_router.ts`
- [ ] T047 [P] [US3] Apply `assertNotActingAs()` to every mutating `app/api/**` handler used from the signed-in UI and calling `getServerSession` (enumerate with `rg "getServerSession" apps/web/app/api`), and server actions, per the Non-tRPC surfaces table
- [ ] T048 [US3] Add `redirectIfActingAsOutsideLevel` to `page.tsx` of `/bookings/*`, `/availability/*`, `/event-types/*`, `/settings/my-account/calendars` and `redirectIfActingAs` to all other settings/apps/workflows/insights pages (including Settings → Assistants) under `apps/web/app/(use-page-wrapper)/`, redirecting to `/bookings/upcoming`
- [ ] T049 [P] [US3] Audit code treating any `impersonatedBy` as admin (`rg "impersonatedBy" apps packages`, e.g. Kbar, `useBanners`, user-table actions) and branch on `impersonatedBy.kind !== "assistant"`
- [ ] T050 [P] [US3] Shell UI in `apps/web/modules/shell/`: acting-as banner ("Acting as <Name> · <Level> · Switch back") on every page (rendered in layout, no permission checks there), "Act as" entry in the avatar menu (hidden when already acting-as), navigation filtered by `session.actingAs.level`, `actingAsEnded` toast, `useActingAs` hook calling `setActingAs` then `session.update()`; add US3 strings to `packages/i18n/locales/en/common.json`
- [ ] T051 [US3] Make acting-as edits attributable: confirm `impersonatedBy` flows into booking audit and attendee emails (`actionedBy`) for the booking handlers invoked under acting-as in `packages/trpc/server/routers/viewer/bookings/`; omit credential fields from `viewer.calendars.connectedCalendars` output while acting-as (never expose `credential.key`)

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - Chat notifications with Accept/Decline (Priority: P2)

**Goal**: Per-delegation chat destinations, notifications, sample message, sign-in-free confirm-by-POST Accept/Decline.

**Independent Test**: Configure destination, create a request, verify message, open Accept link (GET changes nothing), confirm via POST, booking confirmed and audit shows `assistant-chat-link`.

### Tests for User Story 4

- [ ] T052 [P] [US4] SSRF matrix tests for `safeOutboundFetch` (loopback, link-local, metadata, IPv4-mapped IPv6, RFC1918/ULA/CGNAT with and without allow-list, allow-listed host resolving to forbidden class, DNS rebinding with pinned address, redirect to forbidden address, >3 hops, header non-forwarding, 5 s timeout, 16 KiB cap) in `packages/lib/safeOutboundFetch.test.ts`
- [ ] T053 [P] [US4] Snapshot tests for each provider formatter and size/answers truncation (500/3000 chars) in `packages/features/assistant-access/lib/chat/providers/providers.test.ts`
- [ ] T054 [P] [US4] Unit tests for `AssistantActionLinkService` (preview GET never mutates, consume atomic, group consumption, already handled, expired, delegation ended, feature off, locked users, booking no longer PENDING) in `packages/features/assistant-access/services/AssistantActionLinkService.test.ts`
- [ ] T055 [P] [US4] Unit tests for `AssistantNotificationService` fan-out and delivery retry schedule (+0, +2 min, +10 min, then FAILED, scrubbed error) in `packages/features/assistant-access/services/AssistantNotificationService.test.ts`

### Implementation for User Story 4

- [ ] T056 [US4] Add an additive allow-list-aware IP/host classification export to `packages/lib/ssrfProtection.ts` (always-blocked vs allow-listable classes per the Address policy table in `contracts/chat-payloads.md`)
- [ ] T057 [US4] Implement `packages/lib/safeOutboundFetch.ts` on `node:http(s)` with `preflight` and POST: DNS resolve all A/AAAA, classify, pin via custom `lookup`, preserve `servername`/Host, manual redirect loop (301/302/307/308, ≤3 hops, full re-check per hop), 5 s timeout, body read ≤16 KiB, no cookies/auth forwarded, plain `http://` only for allow-listed internal hosts (D12). No new dependency (depends on T056)
- [ ] T058 [P] [US4] Provider formatters `slack.ts`, `gchat.ts`, `teams.ts`, `mattermost.ts`, `rocketchat.ts`, `zulip.ts`, `generic.ts` in `packages/features/assistant-access/lib/chat/providers/` plus shared `AssistantNotification` model and a `lib/chat/formatNotification.ts` dispatcher per `contracts/chat-payloads.md` (principal time zone, assistant locale, only booking answers flagged "show in notifications")
- [ ] T059 [US4] Implement `AssistantActionLinkService` in `packages/features/assistant-access/services/AssistantActionLinkService.ts` (issue Accept+Decline sibling links with `AssistantActionLink.tokenHash`, `AssistantActionLink.groupId`, `AssistantActionLink.expiresAt`; token 32 random bytes base64url never logged; preview summary; consume → run confirm/decline with audit `via: "assistant-chat-link"`, `assistantDelegationId`, email naming "an assistant of <principal>") and DI module/container (depends on T010, T034)
- [ ] T060 [US4] Implement `AssistantNotificationService` in `packages/features/assistant-access/services/AssistantNotificationService.ts` (`notifyBookingEvent`: ACTIVE delegations for the organizer with the event in `AssistantDelegation.notifyEvents` and a destination; one Tasker task per delegation; `AssistantChatDelivery.attempts` max 3) and DI module/container
- [ ] T061 [US4] Tasker entry points under `packages/features/assistant-access/lib/tasker/` (`AssistantNotificationTasker.ts`, delivery task with schema, retries at +0/+2/+10 min, decrypts `AssistantDelegation.chatUrlEncrypted` only here, logs `delegationId` and masked host only), following the existing `packages/features/tasker` patterns
- [ ] T062 [US4] Hook `AssistantNotificationService.notifyBookingEvent` into the booking requested/cancelled/rescheduled flows at the same call sites that trigger webhooks (locate with `rg "BOOKING_REQUESTED|BOOKING_CANCELLED|BOOKING_RESCHEDULED" packages/features/bookings`); no-op when feature off
- [ ] T063 [P] [US4] tRPC `setChatDestination` (validate via `safeOutboundFetch.preflight`; store `AssistantDelegation.chatUrlEncrypted` via `symmetricEncrypt`, masked display value in `AssistantDelegation.chatUrlMasked`; only that delegation's assistant may set/replace/clear; URL ≤ 2048 chars), `sendSampleMessage` (5 per 10 min, body ≤16 KiB, returned only to caller, never stored/logged), `listDeliveries` (≤20), `updateNotificationSettings` handlers and schemas in `packages/trpc/server/routers/viewer/assistants/`; register in `_router.ts`
- [ ] T064 [P] [US4] Confirm page `apps/web/app/(use-page-wrapper)/assistant-action/[token]/page.tsx` (read-only; booking summary in principal's TZ; confirm form, optional decline reason; `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`) and `apps/web/app/api/assistant-action/[token]/route.ts` (POST only, rejects cross-origin `Origin`, outcomes per `contracts/http-routes.md`, rate limit `assistantAction:ip`)
- [ ] T065 [P] [US4] "People I assist" section in `apps/web/modules/assistant-access/views/people-i-assist-view.tsx`: destination form (kind + URL, masked after save), event checkboxes, digest toggle, "Send a sample message" dialog showing HTTP status and body, delivery status list; add US4 strings to `packages/i18n/locales/en/common.json`
- [ ] T066 [US4] Delivery clean-up: purge `AssistantChatDelivery` older than 30 days and expired `AssistantActionLink` rows via the existing cleanup task or T070 cron

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Review, change, remove assistants; activity; digest (Priority: P2)

**Goal**: Principal manages and audits assistants; assistants leave; lifecycle side effects; daily digest.

**Independent Test**: Remove an active assistant mid-session in acting-as; next request returns to own identity; both parties emailed; activity lists last 90 days.

### Tests for User Story 5

- [ ] T067 [P] [US5] Unit tests for end-of-delegation effects (null chat URL/kind, set `endedAt`, delete unused links, stop digests), level change clamp, leave, lock/delete, and `AssistantActivityService` 90-day window and ownership restriction in `packages/features/assistant-access/services/AssistantLifecycle.test.ts`
- [ ] T068 [P] [US5] Unit tests for `AssistantDigestService` (local 07:00 selection, `AssistantDelegation.lastDigestSentOn` idempotency, empty → no email, invitation expiry sweep) in `packages/features/assistant-access/services/AssistantDigestService.test.ts`

### Implementation for User Story 5

- [ ] T069 [P] [US5] Email templates `assistant-removed`, `assistant-left`, `assistant-digest` in `packages/emails/templates/` with senders in `packages/emails/email-manager.ts`
- [ ] T070 [US5] Implement `AssistantDigestService` in `packages/features/assistant-access/services/AssistantDigestService.ts` and cron route `apps/web/app/api/cron/assistant-digest/route.ts` (existing cron-secret mechanism; hourly: digests at 07:00 assistant-local, mark invitations EXPIRED, purge per T066) and DI module/container
- [ ] T071 [P] [US5] Implement `AssistantActivityService` in `packages/features/assistant-access/services/AssistantActivityService.ts` (D7: `BookingAudit` last 90 days where actor or `impersonatedBy` is one of the principal's assistants, restricted to the principal's bookings, via existing booking-audit repository) and DI module/container
- [ ] T072 [US5] Implement removal/leave/level-change in `packages/features/assistant-access/services/AssistantDelegationManagementService.ts` (removeAssistant, leave, updateAssistant with level ≤ max per `AssistantDelegation.level` and `AssistantDelegation.label`; end-of-delegation effects; emails; secret-free structured logs for invite/join/switch/revoke) and DI module/container
- [ ] T073 [P] [US5] tRPC `updateAssistant`, `removeAssistant`, `leave`, `getActivity` (last 90 days, `limit≤50`) handlers/schemas in `packages/trpc/server/routers/viewer/assistants/`; register in `_router.ts`
- [ ] T074 [P] [US5] Extend `apps/web/modules/assistant-access/views/assistants-settings-view.tsx` with active assistants list (name, level, label, assistant since, last activity), change level, edit label, remove, "Assistant activity" view, and Leave action in "People I assist"; add US5 strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1–US5 independently functional

---

## Phase 8: User Story 6 - Instance admin settings (Priority: P3)

**Goal**: Admin switch and limits.

**Independent Test**: With feature off no assistant surface exists and delegations are inert; with limits set, over-limit grants are refused.

- [ ] T075 [P] [US6] Tests in `packages/features/assistant-access/services/AssistantAccessSettingsService.test.ts`: feature off makes delegations inert, lowering `AssistantAccessSettings.maxAccessLevel` clamps without data rewrite, over-limit invite refused, forbidden allow-list entries rejected
- [ ] T076 [P] [US6] Admin tRPC `getSettings` and `updateSettings` handlers/schemas in `packages/trpc/server/routers/viewer/admin/assistantAccess/` (admin role only; enabling uses existing `toggleFeatureFlag` for slug `assistant-access`)
- [ ] T077 [P] [US6] Admin page `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/admin/assistant-access/page.tsx` and view `apps/web/modules/assistant-access/views/assistant-access-admin-view.tsx` (enable toggle, max level, max assistants, internal destination allow-list); add strings to `packages/i18n/locales/en/common.json`
- [ ] T078 [US6] Verify every surface (settings page, inbox page, join page, action page, tRPC router, acting-as resolution, notifications, cron) returns inert/unavailable when the `assistant-access` flag is off; fix gaps

**Checkpoint**: All stories complete

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T079 [P] Playwright E2E invite → accept → inbox confirm → revoke in `apps/web/playwright/assistant-access.e2e.ts` (runs only with `ready-for-e2e`)
- [ ] T080 [P] Confirm Public API v1/v2 and API keys never resolve acting-as or expose assistant data (FR-038); add a regression test under `packages/features/assistant-access/lib/`
- [ ] T081 Security review pass: no secrets or chat URLs in logs, no `credential.key` in any select, join/invite error messages leak nothing, `Origin` check on POST route
- [ ] T082 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/assistant-access packages/lib/safeOutboundFetch.test.ts`; fix issues
- [ ] T083 Run the scenarios in `specs/001-assistant-access/quickstart.md` and fix discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (9)**
- Suggested PR stacking follows plan.md slices: Phase 1 (+T008/T012) = slice 1; US1 = slice 2–3; US3 = slice 4; US2 = slice 5; US4 = slices 6–7; US5/US6 finish slices 3 and 7; Phase 9 = slice 8. Each slice stays flag-off.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No story dependencies.
- **US2 (P1)**: after Phase 2; needs an ACTIVE delegation to test (use US1 or fixtures). T034 is reused by US4.
- **US3 (P2)**: after Phase 2; independent of US2. Its policy test (T039) must be kept current by every later story that adds procedures (add them to `ALLOW`/`NEVER`).
- **US4 (P2)**: after Phase 2 and T034 (booking action logic); otherwise independent.
- **US5 (P2)**: after Phase 2; T070 shares cleanup with T066; extends US1 UI.
- **US6 (P3)**: after Phase 2; T012 already provides the settings service.

### Within Each Story

Tests first (must fail) → repositories/DTOs → services → tRPC → pages/UI → i18n.

### Parallel Opportunities

- Phase 1: T004–T007 in parallel after T002/T003.
- Phase 2: T008–T011 in parallel; T014/T015 in parallel.
- Across stories after Phase 2: US1, US3 and US6 can run in parallel with different developers; US2 and US4 after T034.
- Within stories: all `[P]` tests, email templates, provider formatters, and independent tRPC handler files.

## Parallel Example: User Story 4

```bash
Task: "SSRF matrix tests in packages/lib/safeOutboundFetch.test.ts"
Task: "Provider formatter snapshot tests in packages/features/assistant-access/lib/chat/providers/providers.test.ts"
Task: "Provider formatters in packages/features/assistant-access/lib/chat/providers/"
Task: "Confirm page and POST route under apps/web/app/"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 + Phase 2 → 2. Phase 3 (US1) → 3. Validate invite/join by link and code → ship behind the disabled flag.

### Incremental Delivery

US1 → US2 (headline inbox value) → US3 (acting-as, with the default-deny gate) → US4 (chat) → US5 (manage/audit/digest) → US6 (admin UI) → Polish. Note US6's admin enablement is needed in practice to turn the flag on; until T076/T077 land, enable via the existing feature-flag admin toggle.

## Notes

- Schema changes and multi-package changes were approved by the plan author (plan.md Constitution Check); the PR size limit is met by the stacked slices.
- `[P]` = different files, no dependency on incomplete tasks. Commit per task or logical group.
