# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A principal delegates their calendar to another user on the instance at one of three levels. The assistant works from a combined inbox, can act as the principal within the level, and can get requests in team chat with Accept and Decline links. Every action is attributed to the assistant, personal calendar details stay hidden, and removal takes effect on the next request.

Technical approach, from [research.md](./research.md):

- **Identity never changes.** The session always belongs to the assistant. "On behalf of principal N" is a per-request header (tRPC and three HTTP routes) or a cookie (page rendering) that grants nothing by itself; the server looks up the active delegation in the database on every request. Code that does not know about delegation keeps acting on the assistant's own account, so new surfaces are closed by default.
- **One policy registry** lists which tRPC procedures an assistant may use and at which level. Anything not listed is refused when the header is present. A test fails CI when a procedure is unclassified.
- **Booking scope** is checked in the middleware: the booking must be organised by that principal.
- **Chat links** are new one-time, expiring, revocable links tied to one delegation and one booking, with a confirmation step. The principal's existing `/api/link` is not reused.
- **Chat delivery** uses a dedicated destination check (admin list for internal hosts, loopback and metadata always refused, re-checked on redirects, connection pinned to the checked address) and runs on the internal tasker, outside the booking flow.
- **Attribution** uses the existing booking-history module (which currently has no callers) plus a new activity table.
- Ships behind the `assistant-access` feature switch, off by default, with admin limits in a new settings row.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22

**Primary Dependencies**: Next.js 16 (App Router, plus `pages/api` for tRPC and booking), React 18, tRPC 11, NextAuth 4 (JWT sessions), Prisma 6.16, Zod 3, `@evyweb/ioctopus` DI via the repository's `moduleLoader` pattern, `ipaddr.js` (already present), Tailwind, `next-i18next`. No new dependencies.

**Storage**: PostgreSQL through Prisma. Six new tables and nine enums ([data-model.md](./data-model.md)); two partial unique indexes written in SQL in the migration; one seed migration for the feature switch.

**Testing**: Vitest (`TZ=UTC yarn test`) for unit and `*.integration-test.ts`; Playwright for end-to-end (`apps/web/playwright`).

**Target Platform**: Self-hosted Linux server or Vercel-style deployment of `apps/web`. Web app only; API v1/v2 are out of scope.

**Project Type**: Web application in a Yarn 4 / Turbo monorepo.

**Performance Goals**: Resolving the acting context adds at most 4 indexed single-row reads per request (delegation, principal, settings, switch); target under 15 ms p95 added latency. Inbox first page under 500 ms p95 for an assistant with 14 principals, using the existing `Booking(userId, status, startTime)` index. No added latency in the booking flow (notifications only enqueue).

**Constraints**:
- Refusal by default for every assistant operation (FR-015); state read at the moment of each action (FR-014).
- No secrets in responses to assistants (FR-018); no chat address, invitation link, join code or action link in logs or records (FR-035, FR-048).
- Limits must hold without Unkey configured (FR-007, FR-038).
- Tokens and codes come from `node:crypto`, not `randomString`.
- No breaking change to existing tRPC inputs or outputs.
- Repository PR limits: under 500 changed lines and 10 code files per PR.

**Scale/Scope**: Up to 10 assistants per principal by default (admin limit up to 100); assistants with dozens of principals (tested with 14, designed for 200). About 195 existing tRPC procedures to classify once. 5 new pages, 1 new tRPC router (about 20 procedures), 3 new API routes, 3 existing routes opened, 6 email templates, 7 chat formats.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The gates below are the repository's own binding rules (`CLAUDE.md` and `agents/rules/`), which the request said to follow. If a constitution is ratified later, re-run this check.

| # | Gate (source) | Pre-research | Post-design |
|---|---------------|--------------|-------------|
| G1 | Vertical slice: feature code in `packages/features/assistant-access`; no `@calcom/trpc` imports there; tRPC hooks and views in `apps/web/modules` (architecture rules) | PASS | PASS |
| G2 | No circular dependencies: lib ← features ← trpc ← web | PASS | PASS — the policy registry lives in `packages/trpc`, the service it calls in `packages/features` |
| G3 | Data access only in repositories, `select` not `include`, no business logic in repositories, DI through `moduleLoader` (data and patterns rules) | PASS | PASS for all new code. Existing handlers that use Prisma directly are not refactored here |
| G4 | DTOs at boundaries, in `packages/lib/dto`, no Prisma types in tRPC outputs or UI (data-dto-boundaries) | PASS | PASS — eight DTOs listed in data-model.md |
| G5 | `ErrorWithCode` outside tRPC routers, `TRPCError` only in routers and middleware (quality-error-handling) | PASS | PASS |
| G6 | No `as any`; never expose `credential.key`; no secrets committed | PASS | PASS — invariant 9 in the delegation policy tests the second point |
| G7 | No breaking API changes (api-no-breaking-changes) | PASS | PASS — additive only; `me.updateProfile` keeps its travel-schedule field |
| G8 | No O(n²) on the server (performance rules) | PASS | PASS — inbox is one `userId IN (…)` query; allowed-action computation uses a map keyed by principal |
| G9 | Day.js only where time zones matter | PASS | PASS — digest "07:00 local" and "principal's time zone" need it; expiry arithmetic uses native `Date` |
| G10 | 80%+ coverage for new code; type check before tests (testing and CI rules) | PASS | PASS — test plan below |
| G11 | All UI strings through `t()` and `common.json` | PASS | PASS |
| G12 | Permission checks in `page.tsx`, never `layout.tsx` | PASS | PASS — `getPageActor()` is called from each page; `proxy.ts` redirect is navigation only |
| G13 | Feature switch seeded by migration (data-prisma-feature-flags) | PASS | PASS |
| G14 | PRs under 500 lines / 10 files, conventional titles, draft | PASS | PASS — delivery sequence below |
| G15 | Ask first: schema changes, changes across packages, new dependencies | **Needs sign-off** | **Needs sign-off** — see Complexity Tracking. No new dependencies |
| G16 | Trigger.dev tasker pattern for async tasks (patterns-trigger-dev) | Deviation | Deviation, justified — see Complexity Tracking |

Result: no unjustified violations. G15 cannot be satisfied by this command because nobody was available; it is recorded for the reviewer and isolated in the first PR.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── delegation-policy.md      # who may do what; the authorization contract
│   ├── trpc-assistant-access.md  # new router and changes to existing procedures
│   ├── http-routes.md            # pages, API routes, cron, emails, shell
│   └── chat-notifications.md     # destination rules, delivery, formats
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # new enums and models
└── migrations/
    ├── <ts>_add_assistant_access/migration.sql     # tables, partial unique indexes, settings row
    └── <ts>_seed_assistant_access_feature/migration.sql

packages/lib/
└── dto/                                            # AssistantDelegationDto.ts, AssistantInboxItemDto.ts, …

packages/features/assistant-access/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantNotificationPreferenceRepository.ts
│   ├── PrismaAssistantActionLinkRepository.ts
│   ├── PrismaAssistantAccessEventRepository.ts
│   ├── PrismaAssistantAccessSettingsRepository.ts
│   └── PrismaAssistantAccessAttemptRepository.ts
├── services/
│   ├── AssistantAccessService.ts                   # resolve(): the one place that decides "active, at what level"
│   ├── AssistantDelegationService.ts               # invite, resend, cancel, confirm, code, approve, decline, update, remove, leave
│   ├── AssistantInboxService.ts                    # cross-principal list, week view
│   ├── AssistantActionLinkService.ts               # issue, preview, consume
│   ├── AssistantActivityService.ts                 # record and list events
│   ├── AssistantAccessSettingsService.ts
│   ├── AssistantAccessRateLimiter.ts
│   └── AssistantNotificationService.ts             # onBookingEvent, fan-out, digest
├── lib/
│   ├── levels.ts                                   # ordering and comparison of levels
│   ├── tokens.ts                                   # crypto random token, code, hashing
│   ├── redactBusyTimes.ts
│   └── notifications/
│       ├── chatDestinationPolicy.ts
│       ├── safeChatFetch.ts
│       ├── excerpt.ts
│       └── formatters/                             # slack.ts, googleChat.ts, msTeams.ts, slackCompatible.ts, generic.ts
└── **/__tests__/                                   # unit and integration tests beside the code

packages/features/tasker/
├── tasker.ts                                       # two new task types
└── tasks/
    ├── assistantAccessNotify.ts
    └── assistantAccessChatDelivery.ts

packages/features/flags/config.ts                   # "assistant-access" in AppFlags
packages/features/booking-audit/lib/                # context schema key, viewer rendering of assistant entries
packages/features/bookings/lib/                     # handleCancelBooking, RegularBookingService: acting context, notification trigger
packages/types/Calendar.d.ts                        # CalendarEvent.actingOnBehalf

packages/emails/
├── templates/                                      # assistant-invite, -join-request, -activated, -removed, -left, -digest
└── src/templates/                                  # matching React bodies; on-behalf line in attendee templates

packages/trpc/server/
├── assistantAccess/
│   ├── policy.ts                                   # the registry
│   ├── actingAsMiddleware.ts
│   └── __tests__/                                  # classification completeness, invariants 1–9
├── procedures/authedProcedure.ts                   # add the middleware
└── routers/viewer/
    ├── _router.tsx                                 # mount assistantAccess
    ├── assistantAccess/                            # _router.ts, *.schema.ts, *.handler.ts
    ├── bookings/                                   # confirm, requestReschedule, editLocation, addGuests, get: acting context
    ├── travelSchedules/                            # new update procedure
    └── admin/lockUserAccount.handler.ts            # end delegations on lock

apps/web/
├── proxy.ts                                        # acting-as navigation redirect
├── lib/assistant-access/getPageActor.ts
├── app/(use-page-wrapper)/
│   ├── (main-nav)/assistant-inbox/page.tsx
│   ├── assistant-access/join/[token]/page.tsx
│   ├── settings/(settings-layout)/my-account/assistants/page.tsx
│   ├── settings/(admin-layout)/admin/assistant-access/page.tsx
│   └── (existing delegable pages)                  # call getPageActor()
├── app/(booking-page-wrapper)/assistant-access/action/[token]/page.tsx
├── app/api/
│   ├── assistant-access/acting-as/route.ts
│   ├── assistant-access/action/route.ts
│   ├── cron/assistant-digest/route.ts
│   ├── cancel/route.ts                             # opened to assistants
│   └── availability/calendar/route.ts              # opened to assistants (Full)
├── pages/api/book/event.ts                         # reschedule on behalf
├── app/_trpc/                                      # on-behalf header in the client
├── modules/assistant-access/                       # views, components, hooks (tRPC)
├── modules/shell/                                  # banner, Act as menu, nav item, nav filtering
├── vercel.json                                     # digest cron
└── playwright/assistant-access/*.e2e.ts

packages/i18n/locales/en/common.json                # new strings
```

**Structure Decision**: The repository's vertical-slice layout. Domain logic, repositories and DI in `packages/features/assistant-access`; DTOs in `packages/lib/dto`; the tRPC router, policy registry and middleware in `packages/trpc`; pages, API routes and tRPC-using UI in `apps/web`. Existing code is touched only at the points listed above.

## Design overview

Details are in the contracts; this section fixes the parts tasks must not reinterpret.

### Authorization path

```text
request ──► session (always the real user)
              │
              ├─ no on-behalf header ─────────────────────────► handler as self (unchanged)
              │
              └─ header present
                    │
                    ├─ policy says "self" ────────────────────► handler as self
                    ├─ not in policy ─────────────────────────► FORBIDDEN
                    └─ delegable(minLevel, options)
                          │
                          AssistantAccessService.resolve()      (DB, every request)
                          │   feature on · not impersonating · delegation ACTIVE
                          │   both accounts unlocked · level = min(stored, admin max)
                          ├─ fails or level too low ──────────► FORBIDDEN
                          ├─ booking option: booking.userId ≠ principal ► FORBIDDEN
                          └─ handler with ctx.user = principal (role USER), ctx.actingAs set
                                └─ on success (mutation): activity row, lastActivityAt
```

`resolve()` is the only function that answers "may this user act for that principal now, and at what level". The middleware, `getPageActor()`, the three opened HTTP routes, the inbox service, the action-link consumer and the notification tasks all call it. No caller caches its answer beyond one request.

### Things that must not be done

- Do not put delegation state in the JWT or session.
- Do not reuse `/api/link` tokens for chat or digest.
- Do not use `validateUrlForSSRF`, `checkRateLimitAndThrowError` alone, or `randomString` for this feature's destination checks, limits or secrets (reasons in research.md).
- Do not add a procedure to the registry without reading its output for secrets and external event details.
- Do not log or store the chat address, tokens, codes or links; pass ids and hosts to the logger.
- Do not authorize by `principalId` supplied in an input body; the principal comes from the header and is verified by `resolve()`.

### Requirement coverage

| Requirements | Covered by |
|--------------|------------|
| FR-001–FR-012 | `AssistantDelegationService`, `join.*` and `delegations.*` procedures, join page, rate limiter |
| FR-013–FR-019 | `resolve()`, policy registry, middleware, registry tests |
| FR-020–FR-023 | `AssistantInboxService`, `inbox.list`, existing booking procedures with surface `inbox` |
| FR-024–FR-028 | acting-as route and cookie, `getPageActor()`, `proxy.ts`, banner, menu |
| FR-029–FR-030 | `calendar.week`, `redactBusyTimes`, registry `redact` option |
| FR-031–FR-033 | Settings → Assistants views, cascade deletes, lock handler, `resolve()` per request |
| FR-034–FR-043 | preferences procedures, destination policy, `safeChatFetch`, tasker tasks, formatters, action links, digest cron, email templates |
| FR-044–FR-048 | booking-history producer calls with `assistantAccess` context, `AssistantAccessEvent`, `actingOnBehalf` in emails, activity view |
| FR-049–FR-052 | feature switch, `AssistantAccessSettings`, admin page, metrics derived from events |

## Test plan

| Layer | What | Where |
|-------|------|-------|
| Unit | Level ordering; state machine (every transition, every refused transition, concurrency by conditional update); invite rules; code and token generation; rate limiter windows | `packages/features/assistant-access/**/__tests__` |
| Unit | Destination policy table (every range class, IPv4-mapped forms, allowed-list matching, DNS failure, mixed answers); redirect handling; pinning; body cap; excerpt cleaning | `lib/notifications/__tests__` |
| Unit | One snapshot per chat format; escaping of attendee-supplied text | `lib/notifications/formatters/__tests__` |
| Unit | Policy: every procedure classified; "never" list not delegable; invariants 1–9 with a fake service | `packages/trpc/server/assistantAccess/__tests__` |
| Integration (DB) | `resolve()` against real rows for each failure cause; partial unique indexes; action-link consumption race; inbox scoping across three principals and a stranger; cleanup | `*.integration-test.ts` |
| Handler | Each `assistantAccess.*` handler: happy path, foreign id, feature off | `routers/viewer/assistantAccess/*.test.ts` |
| End-to-end | Stories 1, 2, 3, 5 and 8 as in quickstart scenarios 2, 5, 6, 7, 8, 9 (chat with a local capture server on an allowed internal host) | `apps/web/playwright/assistant-access` |

Order when working: type check, then unit, then integration, one file at a time.

## Delivery sequence

Each line is one PR, mergeable in order, each inert until the switch is on. Sizes follow the repository limits; lines that would exceed them are split along the commas.

1. `feat(prisma): assistant access schema and feature switch` — enums, models, migrations, `AppFlags` entry. Needs the schema sign-off (G15).
2. `feat(assistant-access): DTOs, repositories and DI wiring`.
3. `feat(assistant-access): access resolution and settings services` — `resolve()`, levels, settings, rate limiter, with tests.
4. `feat(trpc): on-behalf middleware and policy registry` — registry with Bookings-level rules only, classification and invariant tests.
5. `feat(assistant-access): invitations and joining` — service, `delegations.*` and `join.*` procedures, emails.
6. `feat(web): Settings → Assistants and join page`.
7. `feat(assistant-access): attribution` — booking-history calls and context, `AssistantAccessEvent`, on-behalf line in attendee emails, opened `/api/cancel` and reschedule.
8. `feat(web): Assistant Inbox` — `inbox.list`, page, row actions with the on-behalf header.
9. `feat(web): acting-as mode` — route, cookie, `getPageActor()` on Bookings pages, banner, menu, `proxy.ts`.
10. `feat(assistant-access): availability and full levels` — registry rows, `travelSchedules.update`, calendar toggle route, remaining pages, busy-time redaction, Calendar tab.
11. `feat(web): assistant activity and admin settings pages`, lock handler.
12. `feat(assistant-access): chat destination policy and safe delivery client`.
13. `feat(assistant-access): chat notifications` — preferences, sample message, tasks, formatters, booking-flow triggers.
14. `feat(assistant-access): action links` — service, page, POST route.
15. `feat(assistant-access): daily digest and cleanup`.
16. `test(e2e): assistant access`.

P1 stories (1, 2, 3) are complete after PR 8; P2 after PR 11; P3 after PR 15. PR 4 lands before any UI so that no screen exists without enforcement behind it.

## Risks

| Risk | Handling |
|------|----------|
| A delegable procedure returns a secret or external event detail | Human review of the registry (required before merge of PRs 4 and 10); invariant 9 test scans responses for known field names |
| A handler reads `ctx.session.user.id` instead of `ctx.user.id` and so acts on the assistant | The middleware replaces both `ctx.user` and `ctx.session`; each delegable mutation gets a test asserting which account changed |
| A delegable page's server code keeps using the session user | `getPageActor()` is the only way pages obtain the user; e2e checks the principal's data is shown |
| Booking history has no callers today, so wiring it may surface latent defects in the consumer | PR 7 adds an integration test from handler to stored entry before anything depends on it |
| Internal tasker is driven by a per-minute cron; if the instance has no cron, chat messages and digests do not go out | Same requirement as existing webhooks and reminders; stated on the admin page and in the docs; deliveries are recorded so the gap is visible |
| Client-supplied surface label (inbox vs acting-as) can be wrong | Recorded as informative only; both surfaces carry the same authority |
| Travel-schedule entry point on the Availability page is a small visible change for all users | Flagged for product review (research R11) |
| PRD owners have not confirmed the spec's departures from the PRD | Carried over from the spec; nothing in this plan widens them |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change and changes across packages without prior approval (G15, "ask first") | Delegations, links, activity and settings must be stored; the feature spans data, API and UI | No storage-free design exists. Nobody was available to ask; the schema is isolated in PR 1 so approval can be given there before anything else merges |
| Internal tasker instead of the Trigger.dev tasker pattern (G16) | Chat delivery and its retries must work on every self-hosted instance, where Trigger.dev is usually not configured | Trigger.dev-only would leave most instances without notifications. Delivery sits behind `AssistantNotificationService`, so a Trigger.dev tasker can be added later without changing callers |
| New destination check instead of `validateUrlForSSRF` | FR-036 needs an admin list for internal hosts, loopback always refused, checks on every redirect, and refusal on DNS failure | The existing helper allows all private addresses when self-hosted and allows on DNS failure; webhooks depend on that behaviour, so it cannot be tightened in place |
| Database-backed attempt counter beside the existing rate limiter | FR-007 and FR-038 must hold on instances without Unkey | The existing limiter allows everything when `UNKEY_ROOT_KEY` is absent |
| 16 PRs | Repository limit of 500 lines / 10 files per PR | One large PR is not allowed, and enforcement (PR 4) must be reviewable alone |
