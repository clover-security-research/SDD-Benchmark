# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

A principal delegates their calendar to another user on the same instance at one of three access levels. The assistant works from a combined inbox (`/assistant`), can "act as" the principal, and receives chat/email notifications with one-click Accept/Decline. The feature ships behind the `assistant-access` flag and is bounded by instance-admin settings.

Technical approach (details in [research.md](./research.md)):

- **Data**: one new table `AssistantDelegation` (invitation and delegation in one row, status machine), a single-row `AssistantAccessSettings` table, an `AssistantNotificationOutbox` table for retried chat delivery, and an `AssistantJoinThrottle` table for code-guess throttling. Secrets are stored hashed (invite token) or encrypted (join code, webhook URL).
- **Acting-as**: a signed, httpOnly cookie that only *names* a principal. It is never trusted. `resolveEffectiveSession()` re-loads the delegation, both accounts, the flag and the instance maximum on **every** request (FR-024). It is used only by the tRPC context and app-router page sessions, so non-tRPC API routes keep ignoring it and fail closed.
- **Level enforcement without editing every procedure (spec Assumption 261)**: a default-deny policy registry (`tRPC path → minimum level | "never"`) enforced by one middleware added to the shared `isAuthed` middleware, plus a path policy for pages. A coverage test walks `appRouter` and fails CI if any procedure is unclassified, so new procedures cannot silently become reachable.
- **Inbox**: a new `assistant` tRPC router. Inbox actions run in the assistant's own identity, check the booking owner against active delegations, and then call the existing booking handlers or services.
- **Attribution**: reuse the booking-audit `context.impersonatedBy` and extend it with an `assistant` marker (inbox actions use the assistant as the actor and the principal as `onBehalfOf`). Attendee emails get an optional "on behalf of" line.
- **Chat**: provider formatters (Slack, Google Chat, Teams, Mattermost, Rocket.Chat, Zulip, generic), an SSRF-safe sender that checks the connected address, manual redirect handling, and a DB outbox drained by a cron route (3 attempts over about 10 min). Accept/Decline use encrypted, booking- and delegation-bound tokens and a confirmation page with a POST button (so link unfurlers cannot confirm).
- **Digest**: an hourly cron sends the 07:00-local digest, deduplicated per assistant per local date.

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, React 18/Next.js App Router (`apps/web`)

**Primary Dependencies**: Next.js, tRPC, Prisma, NextAuth.js, Zod, `@evyweb/ioctopus` (DI), `ipaddr.js` (already present), existing `@calcom/emails`, existing `@calcom/lib/ssrfProtection`, `@calcom/lib/crypto`, `@calcom/lib/rateLimit`. **No new dependencies.**

**Storage**: PostgreSQL via Prisma. New models are in [data-model.md](./data-model.md). One additive migration plus a `Feature` seed row for `assistant-access`.

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), Prisma-backed `*.integration-test.ts` for repositories, and Playwright E2E for the join, inbox and acting-as journeys (run only with the `ready-for-e2e` label).

**Target Platform**: Self-hosted or Vercel Next.js server. The web app is the only surface (API v2 and API keys are out of scope).

**Project Type**: Web application (Turbo monorepo: `apps/web`, `packages/features`, `packages/trpc`, `packages/prisma`, `packages/emails`, `packages/lib`)

**Performance Goals**: The per-request delegation re-check is 1 indexed query (`assistantId + principalId + status`) plus the cached flag and settings reads. The inbox is one query per page across principals (`userId IN (...)`) with no per-principal N+1. Chat delivery is within 1 min for 95% of events (SC-007).

**Constraints**:

- Level and delegation checks on every request, with no cache of delegation state beyond the request.
- Default-deny for acting-as.
- No secrets (webhook URL, join code, token) in logs.
- Repositories hold no business logic. Prisma is used only in repositories.
- `select` rather than `include`.
- `ErrorWithCode` outside tRPC routers.
- No barrel imports.
- No imports of `@calcom/trpc` from `packages/features`.

**Scale/Scope**: Up to 10 assistants per principal (default), an assistant serving about 14+ principals, and an inbox page size of 25. Digest and outbox crons must be O(delegations with digest/outbox work).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled Spec Kit template. It defines no ratified principles, so there is nothing to gate against. The binding project rules are `CLAUDE.md` and `agents/rules/*`, and the gate below uses them. This is recorded as a decision (not an error) because the template contains no enforceable text.

| Gate (source) | Status | Notes |
|---|---|---|
| Vertical slice: code in `packages/features/assistant-access/` (architecture-vertical-slices) | PASS | Repositories, services, DI, formatters, tasker-less outbox and tests all live under one slice. |
| No circular deps; `features` must not import `@calcom/trpc` (architecture-circular-dependencies, features-modules) | PASS | The tRPC router lives in `packages/trpc/server/routers/viewer/assistant/`. The tRPC middleware imports the pure policy module from `features`. React hooks that use tRPC go in `apps/web/modules/assistant/`. |
| Repository isolation, DI via moduleLoader, no static methods (data-repository-pattern, patterns-dependency-injection) | PASS | `PrismaAssistantDelegationRepository`, `PrismaAssistantAccessSettingsRepository`, `PrismaAssistantNotificationOutboxRepository` and `PrismaAssistantJoinThrottleRepository` are bound with `bindModuleToClassOnToken`. |
| DTOs at boundaries, string-literal enums (data-dto-boundaries) | PASS | DTOs go in `packages/lib/dto/` (`AssistantDelegationDto` etc.). The level and status are string unions. The webhook URL and token hashes never appear in a DTO. |
| `select` not `include`; never expose `credential.key` (data-prefer-select) | PASS | All repository queries use `select`. Webhook URL ciphertext is selected only by the delivery path. |
| `ErrorWithCode` in services, `TRPCError` only in routers (quality-error-handling) | PASS | |
| Level enforcement everywhere (FR-013) | PASS (by design) | Central default-deny registry, plus a router-coverage test. See research D3. |
| Schema change needs approval ("Ask first") | NOTED | The spec requires persistence, and nobody is available to approve. The decision is recorded here: the migration is additive only, with no change to existing tables. |
| Multi-package change / PR size (<500 lines, <10 files) | NOTED | The feature is large. Delivery is split into 5 PRs (see Delivery Slices) following the spec's milestone order. |
| New dependencies | PASS | None. |
| Translations in `en/common.json`; `t()` for all UI strings | PASS (planned) | |
| Permission checks in `page.tsx`, not `layout.tsx` | PASS (planned) | Acting-as page policy is applied in each `page.tsx` through a shared `checkActingAsPagePolicy()` helper. |
| Tests: 80%+ coverage for new code (testing-coverage-requirements) | PLANNED | Unit tests for the policy, token, throttle, SSRF and formatters, and integration tests for repositories. |

**Post-design re-check (after Phase 1)**: all gates still hold. The one open risk is the width of `BookingAudit.context` (research D9), which is additive JSON and needs no migration.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md              # This file
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1 entities, state machine, validation
├── quickstart.md        # Phase 1 validation scenarios
├── contracts/
│   ├── trpc-assistant-router.md   # tRPC procedures and the access policy
│   ├── http-routes.md             # Public/cron routes, cookie and pages
│   └── chat-payloads.md           # Chat formats, outbox and token contracts
├── checklists/requirements.md
└── tasks.md             # Created later by /speckit-tasks (not by this step)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AssistantDelegation, AssistantAccessSettings,
│                                                   #   AssistantNotificationOutbox, enums
└── migrations/<ts>_add_assistant_access/migration.sql   # tables + Feature seed for `assistant-access`

packages/lib/dto/
└── AssistantDelegation.dto.ts                      # AssistantDelegationDto, ...ForPrincipalDto, ...ForAssistantDto, level/status unions

packages/features/assistant-access/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantAccessSettingsRepository.ts
│   ├── PrismaAssistantNotificationOutboxRepository.ts
│   └── PrismaAssistantJoinThrottleRepository.ts
├── services/
│   ├── AssistantInvitationService.ts               # invite, resend, cancel, accept (link/code), throttle
│   ├── AssistantDelegationService.ts               # list, update level/label, remove, leave, lifecycle hooks
│   ├── AssistantAccessResolver.ts                  # live delegation + level resolution (used per request)
│   ├── AssistantInboxService.ts                    # cross-principal query, filters, action authorization
│   ├── AssistantCalendarService.ts                 # free/busy only week view (reuses troubleshooter busy logic)
│   ├── AssistantNotificationService.ts             # fan-out of booking events to outbox rows
│   ├── AssistantDigestService.ts
│   ├── AssistantActivityService.ts                 # 90-day activity from BookingAudit
│   └── AssistantMetricsService.ts                  # FR-044 counters via structured logs
├── lib/
│   ├── levels.ts                                   # AssistantAccessLevel order, min(), effectiveLevel()
│   ├── accessPolicy.ts                             # default-deny registry: tRPC paths + page paths -> level | "never"
│   ├── actingAsCookie.ts                           # sign/verify the pointer cookie
│   ├── resolveEffectiveSession.ts                  # session layer entry point
│   ├── joinCode.ts / inviteToken.ts                # generation, hashing (HMAC), compare
│   ├── chatActionToken.ts                          # encrypted Accept/Decline token
│   ├── chat/
│   │   ├── formatters/{slack,googleChat,teams,mattermost,rocketchat,zulip,generic}.ts
│   │   ├── escape.ts                               # truncation + per-product escaping
│   │   ├── safeChatFetch.ts                        # connected-address SSRF check + redirect loop
│   │   └── destinationRules.ts                     # admin allow-list matching (host / CIDR)
│   └── constants.ts
└── **/*.test.ts                                    # colocated unit tests; repositories have *.integration-test.ts

packages/features/booking-audit/lib/                # extend: context.assistant marker + "(assistant)" display
packages/emails/templates/                          # assistant-invite-email.ts, assistant-joined-email.ts,
                                                    # assistant-removed-email.ts, assistant-digest-email.ts
packages/emails/src/templates/ (or email-manager)   # + React templates and sendAssistant*Email in email-manager.ts
packages/emails/templates/*attendee/organizer*      # optional `onBehalfOf` line on confirmed/declined/cancelled/rescheduled

packages/features/auth/lib/
└── userFromSessionUtils.ts                         # call resolveEffectiveSession() when the cookie is present

packages/trpc/server/
├── middlewares/sessionMiddleware.ts                # isAuthed: apply assistant access policy when acting-as
├── middlewares/assistantAccessMiddleware.ts        # policy check (calls into features/accessPolicy)
└── routers/viewer/assistant/
    ├── _router.ts
    ├── invitations.*.handler.ts / .schema.ts       # create, resend, cancel, accept, acceptByCode
    ├── delegations.*                               # list, updateLevel, updateLabel, remove, leave
    ├── actingAs.*                                  # start, stop, current
    ├── inbox.*                                     # list, calendarWeek, confirm, decline, cancel, ...
    ├── notificationPrefs.*                         # get, save, sendSample
    ├── activity.list.*
    └── __tests__/policyCoverage.test.ts            # every router procedure must be classified
packages/trpc/server/routers/viewer/admin/
└── assistantAccessSettings.{get,update}.*          # admin-only settings

apps/web/app/
├── (use-page-wrapper)/assistant/page.tsx           # Assistant Inbox (+ principal Calendar tab)
├── (use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx   # principal + assistant management
├── (use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx     # instance settings
├── (use-page-wrapper)/assistant/join/[token]/page.tsx                             # link join (sign-in return)
├── assistant/chat-action/page.tsx                  # Accept/Decline confirmation page (no sign-in)
├── api/assistant/chat-action/route.ts              # POST confirm/decline from the page
└── api/cron/assistant/{outbox,digest}/route.ts     # CRON_API_KEY protected
.github/workflows/cron-assistantAccess.yml          # schedules outbox (every minute) and digest (hourly)

apps/web/modules/assistant/                         # views, hooks (tRPC), ActingAsBanner, JoinWithCodeDialog,
                                                    # InviteAssistantDialog, ChatChannelForm, SampleMessageDialog
apps/web/modules/shell/                             # nav entry, avatar-menu "Act as", acting-as banner mount
packages/i18n/locales/en/common.json                # all new strings
```

**Structure Decision**: a single vertical slice in `packages/features/assistant-access/` containing all framework-agnostic logic. The tRPC adapter lives in `packages/trpc`, and UI and routes live in `apps/web` (`modules/assistant`, `app/...`). This follows `architecture-features-modules.md`: features hold repositories, services and policy, while tRPC and hooks stay in trpc/web.

### Delivery Slices (PR sizing)

CLAUDE.md caps PRs at about 500 lines or 10 code files, so the work ships as ordered, independently mergeable PRs that follow the spec's milestone order. All are draft PRs behind the `assistant-access` flag:

1. **Schema and settings**: Prisma models, migration, flag seed, DTOs, repositories, DI, `levels.ts`, and admin settings router and page.
2. **Delegations and invites** (US1, US5, US6): invitation service, throttle, emails, delegation management router, Settings → Assistants pages, join page.
3. **Acting-as and enforcement** (US4): cookie, `resolveEffectiveSession`, access policy registry, middleware, coverage test, banner, avatar menu, attribution, "never" list.
4. **Inbox** (US2): inbox service and router, free/busy calendar tab, action wiring, attribution and attendee emails.
5. **Chat and digest** (US3): formatters, safe sender, outbox, cron, chat-action page, sample message, digest email, metrics.

Each slice may need to be split further if it exceeds the size limit. `/speckit-tasks` should keep tasks sized accordingly.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four new tables (delegation, settings, outbox, join throttle) | Delegation state, instance limits, retried delivery and throttling must be durable and re-checked per request | Reusing `Feature`/`Membership`/`Webhook` would mix unrelated semantics (no secret fields, no per-pair uniqueness, no throttled secret lookup). Encoding settings in env vars would not be admin-editable at runtime (FR-046). |
| Default-deny policy registry plus coverage test | FR-013 requires enforcement on every operation, and editing every procedure is the "touch every procedure" cost the spec wants to avoid | A menu-only check would let an assistant call any procedure directly. An allow-list per procedure with no coverage test would silently regress as procedures are added. |
| DB outbox plus cron instead of Trigger.dev tasker | Retries must work when `ENABLE_ASYNC_TASKER=false` (self-hosted cal.diy) | A Trigger.dev-only task has no retry in sync mode, and a 10-minute in-request retry would block the booking flow (violates FR-032). |
