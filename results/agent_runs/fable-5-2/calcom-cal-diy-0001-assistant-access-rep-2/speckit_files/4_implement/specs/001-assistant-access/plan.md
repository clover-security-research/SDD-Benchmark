# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A Cal.diy user (principal) delegates management of their calendar to another user on the same instance
(assistant) at one of three levels. Assistants work from a combined inbox, can switch into "acting as" a
principal, and receive chat notifications and a daily digest with Accept / Decline links.

Technical approach, from [research.md](./research.md):

- **One authorisation decision, made on every request from current database state.** A single service turns
  "A is signed in" into "A may do X for B": delegation active, both accounts unlocked, feature on, effective
  level (capped by the instance maximum) includes the capability. Inbox, acting-as, chat/digest links, digest
  generation and notification delivery all call it. Nothing about a delegation is put in the session token.
- **Acting-as never changes who is signed in.** A cookie only *selects* a delegation. The tRPC authentication
  middleware then refuses every procedure that has not been explicitly assigned a capability (procedure
  metadata), and runs assigned ones with the principal as the effective user. Un-annotated code paths —
  including every future procedure — fail toward the assistant's own account.
- **Existing booking handlers are reused** behind a delegated context that carries the assistant's identity, so
  attribution (booking history, attendee e-mails, Assistant activity) is produced in one place.
- **New, self-contained infrastructure where the existing pieces cannot meet the requirements**: an outbound
  HTTP sender that validates and pins the address actually contacted; a database-backed attempt limiter; a
  stateless signed token for one-click links.

The feature is a new vertical slice, `packages/features/assistant-access`, a new tRPC sub-router, a handful of
pages, and targeted changes to the tRPC middleware and to the existing procedures that become available to
assistants.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js per the repository `engines`; React 18.2

**Primary Dependencies**: Next.js 16 (App Router pages; Pages Router for tRPC and booking API routes), tRPC 11
(`@trpc/server` 11.0.0-next-beta.222), Prisma 6.16 with Kysely types, next-auth 4.24 (JWT sessions), zod 3.25,
`@evyweb/ioctopus` DI (moduleLoader pattern), nodemailer + React e-mail templates, `ipaddr.js` (already in
`packages/lib`), Node core `crypto` / `dns` / `http(s)`. **No new dependencies.**

**Storage**: PostgreSQL. Five new tables (`AssistantDelegation`, `AssistantNotificationPreference`,
`AssistantActivity`, `AssistantAccessSettings`, `AssistantThrottleEvent`), one seeded `Feature` row, two new
optional keys in existing JSON columns. See [data-model.md](./data-model.md).

**Testing**: Vitest 4 (unit, co-located `*.test.ts`; `*.integration-test.ts` against a real database with
`VITEST_MODE=integration`), Playwright E2E in `apps/web/playwright`. Always `TZ=UTC`.

**Target Platform**: Self-hosted Cal.diy web application (Node server or serverless), scheduled HTTP cron
routes, database-backed tasker.

**Project Type**: Web application in a Yarn 4 / Turbo monorepo.

**Performance Goals**: Inbox usable within 2 s for an assistant with 14 principals (SC-002) — one indexed query
for all principals. Delegated requests add at most three small indexed reads. Chat notification delivered
within 1 minute for 95 % of events (SC-009) — see Constraints.

**Constraints**:

- Revocation, level change, lock and feature-off take effect on the very next request by every route (FR-016);
  therefore no caching of delegation state, and the four `unstable_cache` pages bypass their cache in
  acting-as mode.
- Deny by default: a procedure is unavailable to assistants until assigned to a level (FR-021).
- External-calendar details never reach an assistant (FR-023).
- Outbound requests only to permitted destinations, checked at the address contacted, at save and at every
  delivery (FR-043, FR-044).
- Limits must hold without optional services: the shared rate limiter allows everything when Unkey is not
  configured, so attempt limits are counted in the database.
- Link secrets, join codes, action tokens and chat addresses never appear in logs or in tasker payloads.
- The tasker runs once a minute by default, so SC-009 is borderline without a tighter schedule
  ([research.md](./research.md) § 8).
- Repository rules: `select` not `include`; repositories hold all Prisma access; DTOs at boundaries;
  `ErrorWithCode` outside tRPC routers; no `@calcom/trpc` imports in `packages/features`; no barrel imports;
  all UI strings in `packages/i18n/locales/en/common.json`; PRs under 500 lines / 10 code files.

**Scale/Scope**: Per principal up to 10 assistants by default (configurable to 100); an assistant may serve
many principals. ~40 new tRPC procedures, ~45 existing procedures annotated, 6 new pages, 2 new HTTP routes,
3 existing HTTP routes extended, 6 new e-mails, 7 chat formatters.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles. The
gates below are taken from the rules the repository does enforce: `CLAUDE.md` and `agents/rules/*`.

| Gate (source) | Pre-research | Post-design | How the design complies |
|---|---|---|---|
| Vertical slice per domain (`architecture-vertical-slices`) | PASS | PASS | All domain code in `packages/features/assistant-access/`. |
| No circular dependencies; `features` must not import `trpc` or `apps/web` (`architecture-circular-dependencies`, `architecture-features-modules`) | PASS | PASS | Services and repositories in `features`; routers in `packages/trpc`; hooks and components in `apps/web/modules/assistant-access`. The tRPC middleware imports the feature's container, not the reverse. The outbound sender lives in `packages/lib` and imports nothing above it. |
| Repository pattern; no business logic in repositories; Prisma only in repositories (`data-repository-pattern`, `data-repository-methods`) | PASS | PASS | One repository per table; services hold all rules. Method names without entity prefix. |
| DTOs at boundaries, string-literal unions for enums (`data-dto-boundaries`) | PASS | PASS | DTOs in `packages/lib/dto/`; routers return DTOs only. |
| `select` over `include`; never expose `credential.key` (`data-prefer-select-over-include`) | PASS | PASS | Projections named in [contracts/authorization.md](./contracts/authorization.md); encrypted chat URL never selected by read queries. |
| Dependency injection via moduleLoader (`patterns-dependency-injection`) | PASS | PASS | `di/tokens.ts`, `*.module.ts`, `*.container.ts` per service. |
| Conditionals at entry points (`patterns-factory-pattern`) | PASS | PASS | Chat formatters are chosen by a factory keyed on product; the delegated/own-account decision is made once in middleware, not inside handlers. |
| Error handling (`quality-error-handling`) | PASS | PASS | `ErrorWithCode` in services; `TRPCError` only in routers and middleware. |
| No breaking API changes (`api-no-breaking-changes`) | PASS | PASS | New optional inputs and fields only. API v2 untouched. |
| Avoid O(n²); Day.js only where time-zone-aware (`performance-*`) | PASS | PASS | Inbox is one `IN` query; destination grouping uses a map; digest window uses `Intl`. |
| 80 %+ coverage of new code; type-check before tests (`testing-coverage-requirements`, `ci-type-check-first`) | PASS | PASS | Test plan below; contract tests in [contracts/authorization.md](./contracts/authorization.md) § 7. |
| Feature flag seeded by migration (`data-prisma-feature-flags`) | PASS | PASS | `assistant-access`, `OPERATIONAL`, disabled. |
| PR size < 500 lines / < 10 code files (`CLAUDE.md`) | PASS | PASS | Delivered as the ordered slices in "Delivery slices"; each slice is one or more small PRs. |
| Never modify generated files; no secrets committed | PASS | PASS | None touched. |
| **Ask first**: schema changes, changes across multiple packages, new dependencies, deleting files, full E2E runs | NOTED | NOTED | Schema change and multi-package change are inherent to the feature — see Complexity Tracking. No new dependency, no file deletion. Full E2E is listed as "ask before running". |

**Result**: no unjustified violations before research or after design. No `NEEDS CLARIFICATION` remains;
open product points have defaults and are listed in [research.md](./research.md) § 14.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── authorization.md     # capabilities, levels, per-procedure assignment, guards
│   ├── trpc-api.md          # viewer.assistantAccess router
│   ├── http-routes.md       # pages, HTTP routes, e-mails
│   └── chat-messages.md     # destination policy and message payloads
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # 5 models, 6 enums, User back-relations
├── migrations/<ts>_add_assistant_access/           # tables, partial unique indexes, check constraint, feature seed
└── zod-utils.ts                                    # bookingFields: includeInAssistantNotifications

packages/lib/
├── dto/AssistantAccess*.ts                         # delegation, invitation, inbox item, preference, activity DTOs
├── server/safeOutboundRequest.ts (+ .test.ts)      # destination policy, pinned connection, redirect re-validation
└── server/signedToken.ts (+ .test.ts)              # HMAC helpers with purpose-separated keys

packages/features/assistant-access/                 # NEW vertical slice
├── lib/
│   ├── capabilities.ts                             # capability list, level → capability sets, level ordering
│   ├── eventTypeFieldAllowList.ts
│   ├── secrets.ts                                  # link secret, join code, action token
│   └── chat/                                       # ChatFormatter interface, 7 formatters, factory
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantNotificationPreferenceRepository.ts
│   ├── PrismaAssistantActivityRepository.ts
│   ├── PrismaAssistantAccessSettingsRepository.ts
│   ├── PrismaAssistantThrottleRepository.ts
│   └── PrismaAssistantInboxRepository.ts           # cross-principal booking query
├── services/
│   ├── DelegationAccessService.ts                  # the resolver (contracts/authorization.md § 1)
│   ├── DelegationService.ts                        # invite, resend, cancel, accept, level, label, end
│   ├── JoinCodeService.ts
│   ├── AttemptThrottleService.ts
│   ├── AssistantInboxService.ts
│   ├── AssistantCalendarService.ts                 # busy-only week view
│   ├── AssistantActivityRecorder.ts                # AssistantActivity + BookingAudit writes
│   ├── NotificationPreferenceService.ts
│   ├── AssistantNotificationService.ts             # onBookingEvent → enqueue; delivery; retries
│   ├── BookingActionLinkService.ts                 # issue / verify / perform
│   ├── AssistantDigestService.ts
│   └── AssistantAccessSettingsService.ts
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
└── **/__tests__ or co-located *.test.ts, *.integration-test.ts

packages/features/  (existing files changed)
├── auth/lib/userFromSessionUtils.ts                # extract "build session user by id" for reuse
├── flags/config.ts                                 # AppFlags: "assistant-access"
├── tasker/tasker.ts, tasker/tasks/index.ts, tasker/tasks/assistantChatNotification.ts
├── booking-audit/lib/dto/types.ts                  # context.assistant
├── booking-audit/lib/service/*ViewerService.ts, ActorStrategies.ts   # render assistant attribution
├── bookings/lib/service/RegularBookingService.ts   # notify on requested / rescheduled; delegated reschedule
├── bookings/lib/handleBookingRequested.ts, handleCancelBooking.ts, handleConfirmation.ts
├── handleMarkNoShow.ts
├── api-keys-legacy/api-keys/lib/autoLock.ts, users/repositories/UserRepository.ts   # end delegations on lock
└── schedules|travelSchedule/…                      # travel-schedule write extracted into a service

packages/types/Calendar.d.ts                        # CalendarEvent.assistantAttribution

packages/emails/
├── assistant-access-email-service.ts
├── templates/assistant-*.ts                        # 6 e-mail classes
└── src/templates/Assistant*.tsx, BaseScheduledEmail.tsx (attribution line), index.ts

packages/trpc/server/
├── trpc.ts                                         # procedure metadata type
├── middlewares/sessionMiddleware.ts                # acting-as resolution, default deny
├── middlewares/assistantActivityMiddleware.ts      # records delegated mutations
├── routers/viewer/_router.tsx                      # mount assistantAccess
├── routers/viewer/assistantAccess/                 # _router.ts + delegations, invitations, join, assisting,
│                                                   #   actingAs, inbox, preferences, activity, admin
│                                                   #   (*.schema.ts, *.handler.ts, *.test.ts)
├── routers/viewer/{bookings,availability,ooo,holidays,travelSchedules,eventTypes,calendars,apps,me}/…
│                                                   # .meta({ assistant }) + guards per contracts/authorization.md § 4
├── routers/loggedInViewer/_router.tsx              # markNoShow, eventTypeOrder metadata + guards
└── routers/viewer/admin/lockUserAccount.handler.ts # end delegations on lock
packages/trpc/react/shared.ts                       # ENDPOINTS += "assistantAccess"

apps/web/
├── pages/api/trpc/assistantAccess/[trpc].ts
├── pages/api/book/event.ts                         # delegated reschedule
├── app/api/cancel/route.ts                         # delegated cancel
├── app/api/availability/calendar/route.ts          # delegated selected calendars
├── app/api/assistant-access/booking-action/route.ts
├── app/api/cron/assistant-access/route.ts
├── app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx
├── app/(use-page-wrapper)/assistants/join/page.tsx
├── app/(booking-page-wrapper)/assistants/booking-action/{page.tsx,done/page.tsx}
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/{page.tsx,activity/page.tsx}
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx
├── app/(use-page-wrapper)/…/{event-types,availability}/page.tsx, event-types/[type]/page.tsx   # cache bypass
├── modules/assistant-access/                       # views, components, hooks (tRPC hooks live here)
├── modules/shell/                                  # nav entry, "Act as" menu, banner, route guard
├── modules/booking-audit/components/BookingHistory.tsx
├── modules/event-types/components/tabs/advanced/FormBuilder.tsx   # per-question toggle
├── modules/feature-flags/hooks/useFlags.ts
├── proxy.ts                                        # clear selector cookie on logout
├── vercel.json                                     # cron entry
└── playwright/assistant-access.e2e.ts

packages/i18n/locales/en/common.json                # all new strings
```

**Structure Decision**: The repository's existing web-application layout is used as is: a new vertical slice
`packages/features/assistant-access` (repositories, services, DI), exposed through a new tRPC sub-router in
`packages/trpc/server/routers/viewer/assistantAccess`, with web-only code in
`apps/web/modules/assistant-access` and pages under `apps/web/app`. Cross-cutting, domain-agnostic helpers
(outbound sender, signed tokens, DTOs) go in `packages/lib`. Dependency direction stays
`lib → features → trpc → apps/web`.

## Design overview

Detail is in the Phase 0/1 documents; this section records how the pieces fit and the order of work.

### Request flow

```text
                           ┌────────────────────────── selects a delegation ──────────────────────────┐
 Acting-as (cookie) ───────┤                                                                          │
 Inbox (delegationId) ─────┤──►  DelegationAccessService.resolve(capability)  ──►  delegated context  │
 Chat / digest link (token)┤        flag on · ACTIVE · caller is assistant ·        { principal,      │
 Digest / delivery jobs ───┘        both unlocked · capability ∈ min(level, max)      assistant,      │
                                                                                      level, route }  │
                                     refused ──► 403 + stable code (cookie cleared)                   │
                                                                                                      ▼
                                   ownership / input / output guards  ──►  existing handler (ctx.user = principal)
                                                                                                      │
                                   AssistantActivityRecorder ◄────────────────────────────────────────┘
                                     AssistantActivity · BookingAudit(context.assistant) · e-mail attribution
```

### Requirement coverage

| Requirements | Design element | Document |
|---|---|---|
| FR-001–FR-012 | `DelegationService`, `JoinCodeService`, `AttemptThrottleService`; hashed secrets; two-step accept | research § 5; data-model; trpc-api (`delegations`, `invitations`, `join`) |
| FR-013–FR-018 | `delegations.*`, `assisting.*`; ending is a status change read on every request; lock hooks + resolver backstop; cascade on delete | research § 11 |
| FR-019–FR-024 | `DelegationAccessService`; capability sets; procedure metadata + default deny; ownership and field guards | research §§ 2–3; authorization |
| FR-025–FR-029 | `inbox.*`; single cross-principal query; busy-only calendar | research § 4; trpc-api (`inbox`) |
| FR-030–FR-034 | Selector cookie; `actingAs.*`; banner and route guard; impersonation refusal | research § 3; authorization §§ 3, 6 |
| FR-035–FR-039 | `AssistantActivityRecorder`; `BookingAudit.context.assistant`; `CalendarEvent.assistantAttribution`; structured logs without secrets | research § 6 |
| FR-040–FR-045 | `NotificationPreferenceService`; `safeOutboundRequest`; encrypted + masked URL; sample message | research § 7; chat-messages |
| FR-046–FR-049 | `AssistantNotificationService`; tasker job per destination; handler-scheduled retries | research § 8; chat-messages |
| FR-048 | `BookingActionLinkService`; confirmation page + POST route | research § 9; http-routes |
| FR-050–FR-051 | `AssistantDigestService`; cron route; e-mail classes on the existing base | research § 10; http-routes |
| FR-052–FR-055 | `assistant-access` flag; `AssistantAccessSettings`; admin page | research § 12 |
| FR-056 | `includeInAssistantNotifications` on booking fields; not writable by assistants | research § 13 |

### Delivery slices

Each slice is independently reviewable and is to be split into PRs within the repository's size limits
(schema → backend → UI). Slices 1–4 deliver the P1 stories; everything stays behind the disabled flag until
enabled.

1. **Foundation** — schema and migration, feature flag, DTOs, capabilities, repositories, settings service,
   `DelegationAccessService` with its level-matrix tests.
2. **Delegations and joining (US1, US3, US5)** — `DelegationService`, join codes, throttle, e-mails, Settings →
   Assistants, invitation page, lock hooks.
3. **Delegated context and attribution** — tRPC metadata, `isAuthed` changes (inert until a selector exists),
   activity recorder, booking-history context, e-mail attribution line, ownership guards. Ships with the
   allow-list snapshot and default-deny tests.
4. **Assistant Inbox (US2)** — inbox router and page, busy-only calendar, delegated cancel and reschedule in
   the REST routes.
5. **Acting-as (US4)** — `actingAs.*`, banner, menu, route guard, cache bypass; procedure assignments level by
   level (Bookings → Bookings & availability → Full), each with its guards; travel-schedule procedure.
6. **Chat notifications (US6)** — `safeOutboundRequest`, preferences, formatters, notification service and
   task, action-link page and route, booking-question opt-in.
7. **Digest and activity view (US7)** — cron route, digest e-mail, Assistant activity page.
8. **Administration (US8)** — admin page and procedures. (The flag and settings table already exist from
   slice 1, so earlier slices are testable with defaults.)

### Test strategy

| Level | Focus |
|---|---|
| Unit (Vitest) | Capability matrix; `DelegationAccessService` for every refusal cause; delegation state machine and concurrency of accept; join-code throttling ceilings; token sign/verify and expiry; destination policy (private ranges, IPv4-mapped IPv6, metadata, own host, allow-list, redirects, rebinding via pinned lookup, size and time limits); each chat formatter incl. escaping; event-type field allow-list; busy-item sanitising; digest window arithmetic across time zones and DST. |
| Contract (Vitest) | The seven tests in [contracts/authorization.md](./contracts/authorization.md) § 7, notably the allow-list snapshot and default deny. |
| Integration (real DB) | Partial unique indexes and check constraint; atomic single-use acceptance; inbox query scope and plan with 14 principals; cascade on user deletion; immediacy of revoke / level change / lock / flag-off across inbox, acting-as, link and job routes. |
| E2E (Playwright) | The scenarios in [quickstart.md](./quickstart.md): invite and join, inbox confirm with attribution, revoke with an open inbox, acting-as navigation and banner, chat Accept link. |
| Privacy / leakage | No external titles in any assistant response; no secret values in logs or task payloads (assert on captured logger and on created `Task.payload`). |

### Risks

| Risk | Mitigation |
|---|---|
| A procedure is made available to assistants without its guard | Metadata sits beside the procedure; the snapshot test fails on any change to the assigned set; guards are specified per procedure in the contract. |
| An allow-listed handler reads the session itself instead of `ctx.user` | It then acts on the assistant's own account (safe direction). Slice 5 reviews each assigned handler for direct session reads. |
| Server components cached for an hour serve a revoked assistant | Cache bypass whenever the selector cookie is present; integration test. |
| Booking history depends on a dormant subsystem | Assistant actions are written directly through the existing repository; the history entry point is additionally enabled by this feature's flag. `AssistantActivity` is the independent record of truth. |
| SC-009 with a one-minute tasker schedule | Documented operational requirement (≤ 30 s schedule or async tasker); delivery duration is logged for measurement. |
| Six-digit code guessing across many accounts | Per-account, per-origin and instance-wide limits; 30-minute, on-demand codes; principal is told who joined; immediate removal. Residual risk recorded in research § 14. |
| Client-reported network origin (`x-forwarded-for`) can be forged | The per-account limit is the primary control; the origin limit is additional. |
| Pre-existing weak checks on cancel / reschedule / no-show | Delegated paths assert ownership themselves and never rely on those checks; the weaknesses are listed for the maintainers in research § 14. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No rule is violated. Three "ask first" items from `CLAUDE.md` could not be asked (nobody was available) and are
recorded here with their justification.

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Schema change: 5 new tables, 6 enums | Delegations, preferences, activity, instance limits and attempt counters are new persistent facts with their own lifecycles and constraints (partial unique indexes, cascades). | Storing them in `User.metadata` JSON cannot enforce "one active delegation per pair" or be queried across principals for the inbox, and would put assistant-owned data on the principal's row. |
| Changes across `prisma`, `lib`, `features`, `emails`, `trpc`, `apps/web` | The feature is a full vertical slice plus one cross-cutting change (the tRPC authentication middleware). | Confining it to one package would require `features` to import `trpc` or pages to hold business logic, both prohibited. Work is split into the slices above to keep each PR small. |
| Own outbound sender and own attempt limiter instead of the existing helpers | Existing SSRF validation allows every address on self-hosted instances and cannot pin or re-validate redirects; the existing rate limiter allows everything without Unkey. FR-009, FR-043 and FR-044 are unconditional. | Reusing them would make the requirements hold only on deployments with optional services configured. Both new pieces are small, dependency-free and unit-tested. |
