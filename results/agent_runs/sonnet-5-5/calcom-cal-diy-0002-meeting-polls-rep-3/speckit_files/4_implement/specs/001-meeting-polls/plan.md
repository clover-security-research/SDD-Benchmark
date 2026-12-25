# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

Meeting Polls lets a signed-in organizer propose 3–10 times, collect Yes / If need be / No answers from account-less participants, and book the winner as a normal booking. A sign-up sheet variant lets each participant claim a limited place. The build adds one new vertical slice, `packages/features/polls`, backed by additive Prisma models. Owner-only calls go through tRPC. Everything an anonymous participant or account-less co-organizer can do goes through Next.js route handlers sharing the same service and one authorization policy. Bookings are created with the existing `RegularBookingService` using its `skipAvailabilityCheck` option. The security-sensitive parts are decided in [research.md](research.md): hashed personal tokens in 180-day httpOnly cookies, DB-level case-insensitive uniqueness, a reserve-then-book claim protocol under row locks, per-role server-side projection of poll data, and an SSRF-safe calendar fetch that is default-deny with an admin allowlist and shares ICS parsing with the existing ICS Feed integration.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo, React 18 / Next.js App Router

**Primary Dependencies**: Prisma, tRPC, NextAuth.js, Zod, `@evyweb/ioctopus` (DI), `ical.js` (already a dependency), `undici` for the pinned-address fetch (**new dependency if not already present in the lockfile; needs approval**, fallback is `node:http`/`node:https` with a custom `lookup`), Tailwind with `@calcom/ui`, an existing QR-code library if the repo has one (otherwise generate server-side SVG; choose during implementation and flag as a dependency if new)

**Storage**: PostgreSQL via Prisma; new tables `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollClaim`, `PollActivity`, `PollInstanceSettings`; one seeded `Feature` row (see [data-model.md](data-model.md))

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), Vitest integration tests with the real database for concurrency properties, Playwright E2E for the main journeys (run only with the `ready-for-e2e` label), a load script for the sign-up launch profile

**Target Platform**: Cal.diy web app, self-hosted and hosted, including embeds

**Project Type**: Web application in the existing Yarn/Turbo monorepo (`apps/web` plus `packages/*`)

**Performance Goals**: Claims answered in under 300 ms for 95% of requests at about 400 claimants in 2 minutes (FR-040, SC-006); poll data refreshed within 10 seconds (FR-022)

**Constraints**: No cross-viewer data leakage through caching; no Prisma access outside repositories; no `@calcom/trpc` imports in `packages/features`; calendar check limited to 10 s and 5 MB; PR slices under about 500 lines and 10 code files

**Scale/Scope**: Up to 500 participants per poll by default, 10 times per poll, 50 open polls per user; four design-partner profiles (see spec)

No item is left as NEEDS CLARIFICATION. The one open technical risk, the 300 ms claim latency against the booking path's cost, is tracked in research R5 with a measurement step in [quickstart.md](quickstart.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding standards are `CLAUDE.md` and `agents/rules/*`, which are used as the constitution for this check.

| Rule (source) | Status | How the design meets it |
|---|---|---|
| Vertical slice under `packages/features` (`architecture-vertical-slices`) | Pass | `packages/features/polls/{repositories,services,di,lib}` |
| No tRPC imports in `packages/features`; web/tRPC code in `apps/web/modules` and `packages/trpc` (`architecture-features-modules`) | Pass | tRPC router in `packages/trpc`; route handlers and UI in `apps/web` |
| No circular dependencies; `lib` must not import `features`/`app-store` (`architecture-circular-dependencies`) | Pass | `safeFetch` lives in `lib` and imports only `lib`; ICS parsing moves into `app-store/ics-feedcalendar` which `features` may import; poll DTOs in `lib/dto` |
| Repositories own all Prisma; no business logic there (`data-repository-pattern`, `data-repository-methods`) | Pass | `PrismaPollRepository`, `PrismaPollParticipantRepository`, `PrismaPollClaimRepository`; methods named without the entity (`findByPublicId`, `findByIdIncludeTimes`) |
| `select` not `include` (`data-prefer-select-over-include`) | Pass | All queries use `select`; never selects `tokenHash` except in token lookup |
| DTOs at boundaries, Zod-validated, in `packages/lib/dto` (`data-dto-boundaries`) | Pass | Role-specific strict DTOs; string-literal unions, no Prisma enums leaked |
| DI via moduleLoader, no static-method repos (`patterns-dependency-injection`) | Pass | `tokens.ts`, `*.module.ts`, `*.container.ts` per service and repository |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | Pass | See above |
| No breaking API changes (`api-no-breaking-changes`) | Pass | Only new tables, routes and one optional additional field on the booking page loader; existing booking and ICS Feed behaviour unchanged (ICS refactor is behaviour-preserving, covered by existing tests) |
| No O(n²) in backend logic (`performance-avoid-quadratic`) | Pass | Totals and ranking via grouped queries and `Map`s keyed by time id and participant id; CSV and view projection are single passes |
| Prefer native Date or date-fns over Day.js in hot paths (`performance-dayjs-usage`) | Pass | Overlap checks use `Date.valueOf()` comparisons; Day.js only for timezone display |
| UI strings via `t()` and `packages/i18n/locales/en/common.json` (CLAUDE.md, FR-053) | Pass | All strings under a `poll_` key prefix, including the "If need be" label |
| Tests for new code ≥ 80% (`testing-coverage-requirements`) | Planned | Unit and integration suites listed in quickstart |
| Small PRs (CLAUDE.md) | **Justified deviation** | Whole feature is far over 500 lines; delivered as slices S1–S9 below, each flag-safe and reviewable alone |
| Schema changes, new dependencies, multi-package change need approval (CLAUDE.md "Ask first") | **Justified deviation** | No one can answer; every such item is listed in Complexity Tracking so a reviewer can accept or veto before merge |

**Post-design re-check (after Phase 1)**: unchanged. Nothing in the data model or contracts introduced a new violation. The `tokenHash`-only credential storage and the role-specific strict DTOs strengthen the security-related rules.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── http-api.md      # Route handlers + page routes + role matrix
│   └── trpc-polls.md    # Owner-only tRPC procedures
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + Poll* models and enums
└── migrations/<ts>_add_meeting_polls/migration.sql # tables + seed Feature 'meeting-polls' enabled

packages/lib/
├── safeFetch/
│   ├── fetchWithSsrfGuard.ts                      # pinned-IP connect, per-hop validation, limits
│   └── fetchWithSsrfGuard.test.ts
├── csv/neutraliseCsvCell.ts (+ test)
└── dto/poll.ts                                    # Zod DTOs: summary, organizer view, participant views

packages/app-store/ics-feedcalendar/lib/
├── CalendarService.ts                             # now calls parseIcsBusyTimes (behaviour-preserving)
└── parseIcsBusyTimes.ts (+ test)

packages/features/flags/config.ts                  # + "meeting-polls" in AppFlags

packages/features/polls/
├── repositories/
│   ├── PrismaPollRepository.ts
│   ├── PrismaPollParticipantRepository.ts
│   ├── PrismaPollClaimRepository.ts
│   ├── PrismaPollActivityRepository.ts
│   └── PrismaPollSettingsRepository.ts
├── services/
│   ├── PollService.ts                             # create/update/duplicate/delete/close, limits
│   ├── PollParticipantService.ts                  # answer/merge/edit row/invite/role, one validator
│   ├── PollAuthorizationService.ts                # sole role/permission policy
│   ├── PollActorResolver.ts                       # session + cookie → Actor
│   ├── PollViewService.ts                         # role-specific projection
│   ├── PollClaimService.ts                        # reserve → book → confirm, unclaim
│   ├── PollFinalizeService.ts                     # compare-and-set, booking, auto-finalize
│   ├── PollBookingService.ts                      # wraps RegularBookingService, hidden event type
│   ├── PollCalendarCheckService.ts                # fetch + parse + overlap → pre-fill
│   ├── PollConflictService.ts                     # organizer-only owner-calendar conflicts
│   ├── PollCronService.ts                         # deadline close, auto-finalize, reminders, sweeps
│   ├── PollInviteParser.ts                        # pasted list / CSV parser
│   └── PollExportService.ts                       # CSV
├── di/                                            # tokens.ts, *.module.ts, *.container.ts
├── lib/ (tokens.ts, normalizeEmail.ts, publicId.ts, pollLogger.ts)
└── tests/ (unit, integration, load)

packages/emails/
├── templates/poll-*-email.ts                      # personal link, invitation, co-organizer, finalized, reminder, auto-finalize result
└── src/templates/ (React email components)         # following the existing template layout

packages/trpc/server/routers/viewer/polls/
├── _router.ts, list/get/create/update/duplicate/delete/prefillFromEventType/availabilityForWeek handlers
└── admin/getSettings, updateSettings

apps/web/app/
├── (booking-page-wrapper)/poll/[publicId]/page.tsx        # public poll page + token exchange + metadata
├── (use-page-wrapper)/(main-nav)/polls/{page,new,[publicId]/edit}
├── api/polls/[publicId]/... route.ts                      # per contracts/http-api.md
└── api/cron/polls/route.ts

apps/web/modules/polls/
├── views/ (PollView, PollListView, PollEditorView)
├── components/ (ResultsGrid, AnswerForm, ClaimGrid, ManagementPanel, FinalizeDialog, InviteDialog,
│                ShareDialog (link + QR), CalendarCheckDialog, ViewAsParticipantToggle, ActivityLog)
└── hooks/ (usePoll with 10 s refetch, useAnswerPoll, useClaim, ...)

packages/i18n/locales/en/common.json                   # poll_* keys
packages/features/eventtypes or event-type menu         # "Create poll from this event type" entry
apps/web booking-page loader                            # "Vote on a time →" link (FR-033)
```

**Structure Decision**: Single web application using the repo's existing layering (`lib` → `app-store` → `features` → `trpc` → `apps/web`). One new feature slice owns domain logic. UI and route handlers sit in `apps/web`. No new package or app is introduced.

## Delivery Slices

Each slice is flag-safe (the `meeting-polls` switch and unreachable UI mean partial merges are harmless) and sized to the PR limits. `/speckit-tasks` maps tasks to these.

| Slice | Scope | Stories / FRs |
|---|---|---|
| S1 | Schema, migration, flag seed, `AppFlags`, DTO types, repositories, DI wiring | foundation, FR-048 |
| S2 | `PollService` + owner tRPC (create/list/update/duplicate/delete), editor UI, share link | US1 create, FR-001–FR-006 |
| S3 | Participant identity: actor resolver, cookies, answer/merge, authorization, view projection, poll page, personal-link email | US1, US2, US8, FR-009–FR-019 |
| S4 | Finalize: booking wrapper, compare-and-set, attendee dialog, finalized email, audit | US3, FR-031–FR-032a, FR-044 |
| S5 | Sign-up sheets: claim protocol, unclaim, claim UI, rate limits, load test | US4, FR-035–FR-041, FR-051 |
| S6 | Invites, QR/share dialog, co-organizers, management panel, activity log, view-as-participant | US5, US7, FR-007, FR-008, FR-042, FR-043, FR-045, FR-023 |
| S7 | Calendar check: `fetchWithSsrfGuard`, ICS parse extraction, dialog, admin allowlist | US6, FR-024–FR-030 |
| S8 | Lifecycle: comments, close, CSV export, cron (deadline, auto-finalize, reminders, sweeps), time-removal warning | US9, FR-034 |
| S9 | Event-type entry point, booking-page link, embed, admin settings UI, logging and metrics, E2E | US10, US11, FR-033, FR-046–FR-049, FR-054 |

## Key Design Decisions (summary; reasoning in research.md)

1. **Identity**: hashed personal tokens, 180-day httpOnly cookie, token stripped from URL, referrer suppressed (R3).
2. **Duplicates**: unique `(pollId, emailNormalized)` with conflict-do-nothing upsert (R4).
3. **Over-allocation**: lock time then participant, reserve, book, confirm; stale reservations swept (R5).
4. **Single finalize**: compare-and-set on `status` (R6).
5. **Booking**: `RegularBookingService` with skip options and a lazily created hidden per-poll event type (R7).
6. **Privacy**: strict per-role DTO projection; organizer-only conflicts endpoint; client-side "view as participant" (R8).
7. **Freshness**: no shared caching of viewer data; 10 s client refetch (R9).
8. **Calendar SSRF**: pinned-IP fetch, per-hop checks, admin allowlist, metadata never allowed, shared ICS parser (R10).
9. **Scheduling**: one cron route like `bookingReminder`, with write-time deadline checks so the cron is never relied on for correctness (R12).

## Risks and Open Items

| Risk | Mitigation |
|---|---|
| Claim p95 > 300 ms because the booking path is heavy | Async email tasker, measure with the load profile, fall back to deferring non-essential side effects (R5) |
| Hidden per-poll event types appear in the owner's event-type list | Filter by `metadata.pollId` in the event-type listing repository; verify in S4 |
| Embed may need an embed-type registration | Check `packages/embeds` in S9 (R15) |
| `undici` or QR library not yet a dependency | Prefer what's already in the lockfile; otherwise list in the PR for approval |
| Public-page loader change touches a hot, shared page | Single batched query by event-type ids, covered by the `(eventTypeId, status, access)` index; behind the flag |

## Complexity Tracking

> Items needing human approval under CLAUDE.md "Ask first", recorded because nobody was available to ask.

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Schema change (7 tables, 8 enums) | Polls, participants, answers and claims need durable, constraint-backed storage | Reusing bookings or routing forms can't give DB-level uniqueness and capacity guarantees (SC-002, SC-005) |
| `PollInstanceSettings` table | Admin-editable numeric and list settings (FR-049) | `Feature` rows only hold booleans; env vars can't be changed by admins at runtime |
| New dependencies: none (T001 result) | `undici` is absent from `yarn.lock` (only `@opentelemetry/instrumentation-undici` appears), so connect-time IP pinning uses the `node:http`/`node:https` custom `lookup` fallback in `packages/lib/safeFetch/fetchWithSsrfGuard.ts`. `qrcode` 1.5.1 and `@types/qrcode` 1.4.3 are already in `apps/web/package.json`, so QR generation (FR-008) reuses them | Adding `undici` needs approval and offers nothing the built-in modules cannot do here; a hand-rolled QR encoder is more error-prone than the existing library |
| Change to existing ICS Feed service (extraction only) | FR-025 requires identical parsing | Duplicating the parser would let the two drift |
| Changes across several packages | The feature spans prisma, lib, app-store, features, trpc, emails, web, i18n | Cannot be split by package without leaving dead code; sliced delivery (S1–S9) contains the blast radius |
| Per-poll hidden `EventType` | The booking path requires an event type and must not enforce confirmation, price or limits | Reusing the source event type inherits those settings and doesn't exist for polls created from scratch |
