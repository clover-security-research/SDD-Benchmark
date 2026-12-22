# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a Cal.diy user (principal) delegate calendar management to another user on the same instance (assistant) at one of three levels, behind the instance-wide `assistant-access` flag. Assistants work from a combined **Assistant Inbox** (acting as themselves, scoped by delegation), can **act as** a principal within their level, and can receive **chat notifications** whose Accept/Decline links lead to a signed-in confirmation page.

The technical approach is built around the spec's security departures (D1–D8):

- **Acting-as is an opt-in overlay, not a session swap.** The session identity stays the assistant. A signed httpOnly cookie names the delegation, and the principal identity is applied only by (a) a tRPC middleware that consults a **deny-by-default, path-keyed procedure policy**, (b) a `page.tsx` guard on allow-listed pages, and (c) three booking HTTP routes. The edge `proxy.ts` adds an independent route-level deny gate. The delegation and level are re-read from the DB on every request (R1–R6).
- **Inbox and chat actions** re-scope every booking to the *owner's* delegation to *this* assistant (R5), then call the existing booking handlers with the principal as `ctx.user` and an `AssistantActionContext` that drives attribution in `BookingAudit` and "on behalf of" lines in attendee emails (R7, R8).
- **Chat delivery** uses a new dependency-free HTTP client whose socket `lookup` enforces an admin destination policy on the actual connected address and on every redirect hop. Retries use the existing DB-backed tasker, and every send re-checks that the delegation is still active (R11, R13).
- **Invitations** use hashed single-use tokens and HMAC'd 6-digit codes. Acceptance by a non-matching account goes to principal approval. Code attempts are counted in the DB (Unkey fails open on self-hosted) (R9, R10).
- **Privacy**: busy-only week view and troubleshooter while acting as, a principal toggle for attendee details in chat, and webhook URLs encrypted with only the host shown to the principal (R17, D8).

## Technical Context

**Language/Version**: TypeScript 5.x (strict), Node.js 22 (`.nvmrc`: v22.20.0)

**Primary Dependencies**: Next.js (App Router and Pages API), tRPC, NextAuth.js, Prisma, Zod, `@evyweb/ioctopus` DI (`packages/features/di`), the internal DB tasker (`packages/features/tasker`), `ipaddr.js` (already in `@calcom/lib`), `node:http`/`node:https`/`node:dns`/`node:crypto`, Tailwind and `@calcom/ui`, next-i18next. **No new third-party dependencies** (R11).

**Storage**: PostgreSQL via Prisma. 8 new tables and 7 enums ([data-model.md](./data-model.md)), one raw-SQL expression index on `BookingAudit.context`, one feature-flag seed migration. No column changes to existing tables.

**Testing**: Vitest unit (`*.test.ts`), Vitest integration with a real DB (`*.integration-test.ts`, `VITEST_MODE=integration`), Playwright E2E (`apps/web/playwright/assistant-access/*.e2e.ts`). `TZ=UTC` always.

**Target Platform**: Self-hosted and hosted Cal.diy web app (Linux server, Next.js Node runtime, edge middleware for `proxy.ts`).

**Project Type**: Web application inside the existing Yarn/Turbo monorepo (`apps/web` + `packages/*`).

**Performance Goals**: Inbox first page < 2 s p95 for 14 principals × 50 upcoming bookings (SC-004). The acting-as per-request re-check is a single indexed query (< 5 ms). Chat delivery is ≥ 90% first-attempt success to valid destinations (SC-012).

**Constraints**: Revocation effective on the next request (SC-007), so there is no caching of delegation state. Server-side deny-by-default enforcement (SC-008). Zero requests to loopback, link-local, metadata or non-listed private addresses (SC-009). No external event details reach the assistant's browser (SC-011). Delivery: 3 s connect, 5 s total, 2 KB response cap, ≤ 5 redirects. PRs < 500 lines / < 10 code files each (CLAUDE.md), so the feature ships as a stack of 10 PRs (R21).

**Scale/Scope**: Default ≤ 10 assistants per principal (admin-configurable 1–100). Assistants serving tens of principals. About 150 existing authenticated tRPC procedures to classify (R4). 8 user stories, 57 FRs.

All Technical Context items are resolved. There are no remaining `NEEDS CLARIFICATION` markers (see [research.md](./research.md) R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (spec A18, research F13). It defines no ratified principles, so there is nothing to violate formally. As the spec directs, the gates below are taken from the binding project rules in `CLAUDE.md` and `agents/rules/`.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---------------|--------------|-------------|----------|
| G1 | Vertical slice in `packages/features/<domain>` (`architecture-vertical-slices`) | PASS | PASS | All domain code in `packages/features/assistant-access/` |
| G2 | No circular dependencies: features ↛ trpc/web; lib ↛ features (`architecture-circular-dependencies`, `architecture-features-modules`) | PASS | PASS | Procedure policy and middleware live in `packages/trpc`. tRPC hooks and views in `apps/web/modules/assistant-access`. DTOs in `packages/lib/dto`. The services never import tRPC |
| G3 | Repository pattern: Prisma only in `Prisma*Repository`; no business logic in repositories; DI via moduleLoader (`data-repository-pattern`, `data-repository-methods`, `patterns-dependency-injection`) | PASS | PASS | 6 repositories plus services with DI modules and containers. Transactions that span repositories are exposed as repository methods taking a callback, with orchestration in services |
| G4 | DTOs at boundaries, Zod-validated, string-literal enums (`data-dto-boundaries`) | PASS | PASS | [data-model.md § DTOs](./data-model.md#dtos-packageslibdto) |
| G5 | `select`, never `include`; never expose `credential.key` (CLAUDE.md) | PASS | PASS | Repositories select explicit fields. Encrypted URL, token and code hashes are never selected into DTOs |
| G6 | `ErrorWithCode` outside routers, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS | Contracts list i18n error keys raised as `ErrorWithCode` |
| G7 | Permission checks in `page.tsx`, never `layout.tsx` (CLAUDE.md) | PASS | PASS | `getActingAsAwareSession` and the flag checks are called from `page.tsx`. The layout only reads banner state |
| G8 | Feature flag seeded by migration (`data-prisma-feature-flags`) | PASS | PASS | R19 |
| G9 | All UI strings translated (CLAUDE.md, FR-057) | PASS | PASS | Keys in `packages/i18n/locales/en/common.json`, listed in contracts |
| G10 | No O(n²) on hot paths (`performance-avoid-quadratic`) | PASS | PASS | Inbox uses a single `IN` query with keyset pagination. Notification fan-out uses one query per booking event. Policy lookups use `Map`s |
| G11 | No breaking API changes (`api-no-breaking-changes`) | PASS | PASS | Existing procedures and routes keep their inputs and outputs. Behaviour changes only when `ctx.actingAs` or `assistantAction` is present. API v2 is untouched (A15) |
| G12 | ≥ 80% coverage for new code (`testing-coverage-requirements`) | PASS | PASS | R22 |
| G13 | PR size < 500 lines / < 10 files (CLAUDE.md) | **Requires split** | PASS with plan | 10-PR stack, each independently mergeable with the flag off (R21) |
| G14 | "Ask first": schema changes, multi-package changes, new deps, E2E runs (CLAUDE.md Boundaries) | **Requires decision** | Recorded | Nobody was available. Schema changes are unavoidable and recorded in data-model.md. No new dependencies (R11). The feature spans packages by nature. E2E runs stay gated on the `ready-for-e2e` label. Recorded in Complexity Tracking |
| G15 | Day.js only where timezone-aware (`performance-dayjs-usage`) | PASS | PASS | `date-fns`/native Date for windows. `@calcom/dayjs` only for time-zone formatting in chat messages and digest windows |

**Result**: No unjustified violations. G13 and G14 are handled by the PR split and the recorded decisions below.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── spec.md
├── plan.md                         # This file
├── research.md                     # Phase 0: decisions R1–R22, codebase findings F1–F13
├── data-model.md                   # Phase 1: tables, enums, state machine, DTOs
├── quickstart.md                   # Phase 1: validation scenarios S1–S8
├── contracts/
│   ├── acting-as-policy.md         # Per-level allow-lists for tRPC, pages, HTTP routes
│   ├── trpc-assistant-access.md    # viewer.assistantAccess.* procedures + changes to existing ones
│   ├── http-routes.md              # Pages, acting-as cookie route, invite/chat-action pages, crons
│   ├── chat-payloads.md            # Destination policy, envelope, per-kind payloads
│   └── emails.md                   # New emails + "on behalf of" changes
├── checklists/
│   └── requirements.md
└── tasks.md                        # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + enums & models (data-model.md)
└── migrations/
    ├── <ts>_add_assistant_access/migration.sql     # tables + BookingAudit expression index + default settings row
    └── <ts>_seed_assistant_access_feature/migration.sql

packages/lib/dto/
└── AssistantAccess*Dto.ts                          # DTOs + Zod schemas

packages/features/assistant-access/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantNotificationPreferenceRepository.ts
│   ├── PrismaAssistantChatActionLinkRepository.ts
│   ├── PrismaAssistantAccessSettingsRepository.ts  # instance settings + principal settings
│   ├── PrismaAssistantJoinCodeAttemptRepository.ts
│   └── PrismaAssistantNotificationDeliveryRepository.ts  # + digest state
├── services/
│   ├── AssistantInvitationService.ts               # invite, resend, cancel, accept-by-link, join-by-code, approve, reject, expire
│   ├── AssistantDelegationService.ts               # change level, label, remove, leave, endAllForUser, lists
│   ├── ActingAsResolverService.ts                  # cookie verify + per-request DB check (R1, R3)
│   ├── AssistantBookingScopeService.ts             # R5
│   ├── AssistantInboxService.ts                    # R18
│   ├── AssistantCalendarViewService.ts             # busy-only week (R17)
│   ├── AssistantAccessSettingsService.ts           # instance settings, cap lowering (R12)
│   ├── AssistantNotificationService.ts             # enqueue + send-time checks (R13)
│   ├── ChatActionLinkService.ts                    # R14
│   ├── AssistantDigestService.ts                   # R16
│   └── AssistantActivityService.ts                 # FR-054
├── lib/
│   ├── constants.ts                                # lockout thresholds, expiries, limits
│   ├── levels.ts                                   # ordering, min(), requiredLevel(action)
│   ├── tokens.ts                                   # token/code generation, hashing, cookie HMAC
│   ├── busyOnly.ts                                 # toBusyOnly() mapper
│   ├── delivery/
│   │   ├── ChatDestinationPolicy.ts               # pure policy (R11)
│   │   └── SafeWebhookClient.ts                    # node:http(s) + guarded lookup + redirects + caps
│   └── chat/
│       ├── ChatMessageBuilder.ts
│       └── formatters/{slack,googleChat,msTeams,mattermost,rocketChat,zulip,genericJson}.ts
└── tasks/
    └── assistantChatDelivery.ts                    # tasker handler (registered in packages/features/tasker/tasks/index.ts)

packages/features/ (existing, touched)
├── flags/config.ts                                 # + "assistant-access"
├── tasker/tasker.ts, tasker/tasks/index.ts         # + assistantChatDelivery type/config
├── auth/lib/getActingAsAwareSession.ts             # NEW: L3 guard used by page.tsx and the 3 HTTP routes
├── booking-audit/lib/dto/types.ts                  # context.assistant
├── booking-audit/lib/service/*Producer*, *Consumer*, BookingAuditAccessService, BookingAuditViewerService
├── bookings/lib/handleConfirmation.ts, handleCancelBooking, handleNewBooking (reschedule path)  # thread AssistantActionContext
├── handleMarkNoShow.ts
└── form-builder/schema.ts                          # showInNotifications (R15a)

packages/emails/
├── assistant-access-email-service.ts
├── templates/assistant-*.ts                        # 7 new templates
└── templates/attendee-*.ts                         # actedBy line (R8)

packages/types/Calendar.d.ts                        # CalendarEvent.actedBy

packages/trpc/server/
├── middlewares/actingAs/
│   ├── actingAsMiddleware.ts                       # piped into isAuthed
│   ├── procedurePolicy.ts                          # ACTING_AS_PROCEDURE_POLICY
│   └── procedurePolicy.test.ts                     # "every procedure classified"
├── middlewares/sessionMiddleware.ts                # isAuthed → actingAs; admin middlewares refuse when acting as
└── routers/viewer/
    ├── assistantAccess/_router.tsx + {principal,assistant,inbox,calendar,chatAction,actingAs,admin}/*.handler.ts|*.schema.ts
    ├── travelSchedules/update.handler.ts|schema.ts # new narrow procedure
    └── (bookings|availability|me|eventTypes/heavy|loggedInViewer)/…  # small ctx.actingAs-aware changes per contract

apps/web/
├── proxy.ts                                        # L1 edge gate + clear cookie on logout
├── app/api/assistant-access/acting-as/route.ts     # POST/DELETE
├── app/api/cron/assistant-digest/route.ts
├── app/api/cron/assistant-access-maintenance/route.ts
├── app/api/cancel/route.ts, app/api/availability/calendar/route.ts, pages/api/book/{event,recurring-event}.ts  # L3 guard
├── app/(use-page-wrapper)/assistant-inbox/page.tsx
├── app/(use-page-wrapper)/assistant-access/{invite/[token],booking-action/[token]}/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/{page.tsx,activity/page.tsx}
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx
├── app/(use-page-wrapper)/(main-nav)/{bookings,availability,event-types}/…/page.tsx  # L3 guard calls
├── modules/assistant-access/                       # views, hooks (tRPC), components: banner, act-as menu, inbox, calendar tab, dialogs
├── modules/shell/                                  # banner + nav filtering + "Assistant Inbox" nav item
├── vercel.json                                     # crons
└── playwright/assistant-access/*.e2e.ts

packages/i18n/locales/en/common.json                # all new keys
```

**Structure Decision**: Use the existing monorepo layout. Domain logic goes in a new vertical slice `packages/features/assistant-access`. API surface goes in `packages/trpc/server/routers/viewer/assistantAccess` plus the acting-as middleware in `packages/trpc/server/middlewares/actingAs`. UI and tRPC hooks go in `apps/web/modules/assistant-access` with App Router pages under `apps/web/app/(use-page-wrapper)`. Edge enforcement goes in `apps/web/proxy.ts`. This follows `architecture-features-modules.md` (no tRPC in `packages/features`) and the dependency order lib → features → trpc → web.

## Design Overview

### Request flow while acting as

```text
Browser (assistant session cookie + calcom-acting-as cookie)
   │
   ▼
L1 proxy.ts ── cookie present? ── path in union allow-list? ──no──► 403 (/api) or redirect (private page)
   │ yes / no cookie
   ▼
/api/trpc/*  → isAuthed (assistant user) → actingAsMiddleware
                  ├─ ActingAsResolverService.resolve()  (DB, uncached)
                  │     ended → clear cookie, FORBIDDEN "assistant_acting_as_ended_{reason}" → client toast + reload
                  ├─ policy[path] missing/deny/level too low → FORBIDDEN
                  ├─ "self" → ctx.user = assistant
                  └─ allowed → ctx.user = principal, ctx.actingAs = {...}; log mutations
page.tsx     → getActingAsAwareSession({ requiredLevel }) → principal session or redirect
/api/cancel, /api/book/*, /api/availability/calendar → same guard
everything else → runs as the assistant (no overlay)
```

### Inbox and chat action flow

```text
inbox.confirm(bookingId) ─► AssistantBookingScopeService.assertCanAct (owner's ACTIVE delegation to me, level ≥ B, flag, locks)
                         ─► load principal user ─► confirmHandler({ ctx.user: principal, assistantAction: { mode: "inbox" } })
                               ├─ existing effects: calendar, emails (+ "on behalf of"), webhooks, workflows
                               └─ BookingAudit (actor = assistant, context.assistant) via producer (org gate bypassed for assistant context)
chat link GET  ─► sign-in ─► read-only confirmation page ─► chatAction.perform (POST) ─► same path with mode "chat"
```

### Notification flow

```text
booking requested / cancelled / rescheduled (principal's booking)
   └─► AssistantNotificationService.enqueueForBooking → 1 task per subscribed ACTIVE delegation (referenceUid per delegation)
          └─► tasker → assistantChatDelivery: re-check (flag, ACTIVE, locks, subscription) → build message → SafeWebhookClient
                 └─► delivery log + structured log; retry ≤ 3 attempts; policy refusals not retried
```

## Phase 0: Research (complete)

See [research.md](./research.md). Summary of the main decisions:

| Topic | Decision | Ref |
|-------|----------|-----|
| Acting-as state | Signed httpOnly cookie with the delegation id only. The JWT is untouched | R1 |
| Identity overlay | Opt-in in tRPC middleware, `page.tsx` guard, 3 booking HTTP routes | R2 |
| Freshness | Uncached DB re-check per request | R3 |
| tRPC enforcement | Path-keyed deny-by-default policy plus a CI test that every procedure is classified | R4 |
| Booking scope | Owner's delegation to this assistant (not `BookingAccessService`) | R5 |
| Route enforcement | Edge gate in `proxy.ts` | R6 |
| Attribution | Existing `BookingAudit`, wired for assistant actions, org gate bypassed only for assistant context | R7 |
| Attendee wording | `CalendarEvent.actedBy` plus one template line | R8 |
| Tokens and codes | sha256 token; HMAC plus encrypted code; NULL-out for uniqueness among live invitations | R9 |
| Brute force | DB counters: 5 per account per 15 min, 60 per instance per hour | R10 |
| SSRF | Guarded `lookup` on `node:http(s)`, admin allow-list, per-hop checks, no env bypass | R11, R22 |
| Retries | Internal tasker, 3 attempts, send-time re-check | R13 |
| Chat links | Hashed, single-action, expiring; GET read-only; POST to act | R14 |
| Booking answers | New `showInNotifications` field flag, default off | R15a |
| Digest | 15-minute cron, 07:00 local window, per-day state | R16 |
| Privacy | Server-side `toBusyOnly()` | R17 |
| Delivery | 10-PR stack behind the flag | R21 |

## Phase 1: Design & Contracts (complete)

- **Data model**: [data-model.md](./data-model.md). 8 tables, enums, the delegation state machine, validation rules and DTOs.
- **Contracts**:
  - [contracts/acting-as-policy.md](./contracts/acting-as-policy.md): the per-level allow-list (tRPC paths, pages, HTTP routes) and end reasons.
  - [contracts/trpc-assistant-access.md](./contracts/trpc-assistant-access.md): all new procedures and changes to existing ones.
  - [contracts/http-routes.md](./contracts/http-routes.md): pages, the acting-as cookie route, invite and chat-action pages, crons, the tasker task.
  - [contracts/chat-payloads.md](./contracts/chat-payloads.md): destination policy table, envelope, payloads for 7 channel kinds.
  - [contracts/emails.md](./contracts/emails.md): 7 new emails and the attendee-email wording change.
- **Validation guide**: [quickstart.md](./quickstart.md). Scenarios S1–S8 cover every user story and the security success criteria.
- **Agent context**: no agent-context update script is part of this Spec Kit installation. `CLAUDE.md` is unchanged.

### Requirement → design traceability (abridged)

| Requirements | Design element |
|--------------|----------------|
| FR-001–003 | Flag (R19), `AssistantAccessInstanceSettings`, `admin.*`, `/settings/admin/assistant-access` |
| FR-004–014 | `AssistantInvitationService`, invite page and server action, `joinWithCode`, `AssistantJoinCodeAttempt`, emails |
| FR-015–019 | `principal.*` / `assistant.*`, `activePairKey`, `endAllForUser` (R20) |
| FR-020–028 | Acting-as cookie route, `ActingAsResolverService`, `actingAsMiddleware`, procedure policy, `proxy.ts` gate, `getActingAsAwareSession`, banner |
| FR-029–034 | `inbox.*`, `AssistantBookingScopeService`, `AssistantInboxService`, `AssistantActionContext` |
| FR-035–036 | `calendar.week`, `toBusyOnly()` in the troubleshooter procedures |
| FR-037–051 | Preferences, `ChatDestinationPolicy`, `SafeWebhookClient`, tasker task, formatters, `AssistantChatActionLink`, chat-action page, digest cron |
| FR-052 | [emails.md](./contracts/emails.md) |
| FR-053–056 | R7 audit wiring, activity query + expression index, mutation logging, structured logs without secrets |
| FR-057 | i18n keys everywhere |

### Post-design Constitution re-check

Re-evaluated after Phase 1 (see the Post-design column above). All gates pass. G13 and G14 are handled by the PR plan and the recorded decisions in Complexity Tracking. No new violations were introduced by the design.

## Risks

| Risk | Mitigation |
|------|-----------|
| A future tRPC procedure is added without classification | `procedurePolicy.test.ts` fails CI; a missing entry is denied at runtime anyway |
| A future HTTP route acts on the session user | It runs as the assistant (overlay is opt-in) and is blocked at the edge while acting as (R6) |
| Existing handlers that read `ctx.session.user` instead of `ctx.user` would see the assistant while acting as | `actingAsMiddleware` also replaces `ctx.session.user.id`/`email`/`name` with the principal's values and adds `ctx.session.user.actingAsAssistantId`. A tasks-phase audit of allow-listed handlers confirms they use `ctx.user` |
| The booking-audit org gate bypass is too broad | The bypass requires `context.assistant` **and** the flag. Unit tests cover non-assistant audits staying skipped |
| Pre-existing `PermissionCheckService` stubs return `true` (F11) | Outside this feature. Assistant access never relies on them. Reported for separate follow-up |
| DNS answers differ between save and send | The check happens at connect time on every attempt and hop (R11) |
| Self-hosters without the cron | The tasker cron is already required for webhooks. Expiry is enforced lazily on read. A missing digest cron means no digests, nothing unsafe |

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds the 500-line / 10-file PR limit (G13) | 57 FRs across schema, services, tRPC, edge middleware, UI, emails and a delivery pipeline | One large PR breaks CLAUDE.md and can't be reviewed safely. Cutting scope would drop P1/P2 stories. Resolved by the 10-PR stack in R21 |
| Schema changes and cross-package edits without the "Ask first" confirmation (G14) | The spec requires persistent delegations, links, settings and counters. Nobody was available to ask | Storing them in `User.metadata` JSON would lose constraints (one active pair, unique live codes), indexes and FKs. Recorded here and in data-model.md for reviewer sign-off on PR 1 |
| Three enforcement layers for acting-as (edge, tRPC, page/route) | SC-008 requires 0 out-of-level actions, including direct calls | A single layer leaves gaps: tRPC-only misses HTTP routes, edge-only doesn't know the level, and a session swap (PRD) is allow-by-default |
| A new HTTP client instead of reusing `ssrfProtection.ts` | `ssrfProtection.ts` permits private addresses on self-hosted, passes DNS failures, and has a check/use gap (F8) | Changing `ssrfProtection.ts` would alter the behaviour of the existing webhooks product for every self-hoster. Out of scope and risky |
| Narrow bypass of the booking-audit organization gate | Booking history is otherwise empty for non-org users (F7), so FR-053 couldn't be met | A separate activity table would contradict FR-053 ("in booking history"). Enabling audit for all bookings is scope creep |
