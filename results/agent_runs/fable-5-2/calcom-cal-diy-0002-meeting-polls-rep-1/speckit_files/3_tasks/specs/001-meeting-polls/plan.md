# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Meeting Polls lets a Cal.diy user propose times, collect Yes / If need be / No answers from people
without accounts through one link, and book the winner as an ordinary booking; a sign-up-sheet variant
lets each participant claim a time. The feature is reachable without signing in, grants management
powers to account-less co-organizers through emailed links, and makes the server fetch calendar
addresses typed by strangers, so most of the design effort goes into *who is this request from* and
*what may this request see or cause*.

Technical approach (details and rejected alternatives in [research.md](./research.md)):

- A new vertical slice `packages/features/polls` (repositories → services → DI), exposed through three
  tRPC routers (`viewer.polls`, `publicViewer.polls`, `viewer.admin.polls`) and web UI in
  `apps/web/modules/polls`.
- **Bookings** are created by the existing `RegularBookingService` against a hidden *backing event
  type* owned by each poll, so calendar, video, emails, webhooks, reschedule and cancel work unchanged;
  a server-only marker stops that event type from being booked by any route other than the poll.
- **Identity** is a per-poll, HttpOnly session cookie backed by a server-side session row; personal-link
  and confirmation secrets are stored only as hashes; typing an email never grants access to a row.
- **Visibility** is enforced by building a different payload per viewer on the server through one pure
  projection function, which the organizer's "View as participant" preview reuses in the browser.
- **Authorization** resolves the actor's current role from the database on every request and checks a
  central permission table; participant and organizer inputs are separate strict schemas.
- **Sign-up capacity** is decided in one short transaction under row locks; the booking is then created
  through the normal path after the response.
- **Calendar check** uses a new fetcher that only connects to addresses it has itself verified as
  public (or admin-permitted), re-verifies every redirect, bounds time and size, and returns nothing
  about non-public destinations.
- **Rate limits** work without Unkey through a PostgreSQL fallback, because the existing limiter is a
  no-op on instances without an Unkey key.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict) on Node.js; React 18

**Primary Dependencies**: Next.js 16 (App Router), tRPC 11, Prisma 6.16, Zod 3, NextAuth,
`@evyweb/ioctopus` DI via `@calcom/features/di`, `ical.js` 1.5, `ipaddr.js` 2.3, `undici` (Node's
built-in fetch agent), `qrcode` 1.5 (already in `apps/web`), `@calcom/emails` (React email templates),
internal tasker (`@calcom/features/tasker`), `@unkey/ratelimit` (optional at runtime), Tailwind,
`@calcom/ui`. **No new third-party dependency is planned**; if `undici` must be declared explicitly in
`packages/lib/package.json`, that is an "ask first" item under `CLAUDE.md`.

**Storage**: PostgreSQL through Prisma. Ten new models (see [data-model.md](./data-model.md)), back
relations on `EventType`, `Booking`, `User`, two seeded `Feature` rows. Schema changes are an "ask
first" item under `CLAUDE.md`; nobody was available, so they are planned here and flagged for review.

**Testing**: Vitest 4 (unit; `VITEST_MODE=integration` for database-backed tests), Playwright 1.57
(e2e in `apps/web/playwright/polls`). Always `TZ=UTC`.

**Target Platform**: Self-hosted Linux server / container (and Vercel-style deployments); modern
desktop and mobile browsers; third-party sites through the existing embed.

**Project Type**: Web application inside a Yarn 4 / Turbo monorepo (packages + `apps/web`).

**Performance Goals**: SC-005 — 400 claims within two minutes: zero over-allocation, p95 of the
accepted/refused answer < 300 ms. Poll view p95 < 300 ms at 500 participants × 10 times. SC-001/SC-002
are UX timings (under a minute to create / answer).

**Constraints**:
- Each viewer receives only what they may know (SC-006); no viewer-specific caching (FR-024).
- Every management action authorised against current role at the time of the action (FR-026).
- Outbound fetch: public or admin-permitted destinations only, checked on the connected address and at
  every redirect; 10 s, 5 MB, 3 redirects; nothing stored or logged beyond host/outcome/duration/size.
- Rate limiting must function on an instance with no Unkey key.
- No O(n²) over participants × times in view building; no Day.js in loops (native `Date` /
  `date-fns`); `select` not `include`; no `as any`; no barrel imports; `ErrorWithCode` outside routers.
- No breaking change to existing public APIs or webhook contracts.
- PRs < 500 lines / < 10 code files each.

**Scale/Scope**: Defaults 50 open polls per user, 500 participants per poll, 10 times per poll;
~10 user stories, 56 functional requirements; roughly 13 delivery slices (research R19); 5 new emails;
1 admin page, 4 user-facing pages, 1 embed route; ~60 new translation keys.

No NEEDS CLARIFICATION items remain; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or gates
of its own. The project's binding rules are `CLAUDE.md` and `agents/rules/`; they are used as the gates.

| Gate (source) | Status | How the plan meets it |
|---------------|--------|-----------------------|
| Vertical slices; feature boundaries (`architecture-vertical-slices`, `architecture-feature-boundaries`) | PASS | All poll logic in `packages/features/polls`; other features used through their DI containers (`getRegularBookingService`, `getBookingCancelService`). |
| No circular dependencies; no tRPC in `packages/features`; tRPC UI in `apps/web/modules` (`architecture-circular-dependencies`, `architecture-features-modules`) | PASS | Fetcher in `packages/lib` (no feature imports); ICS parsing helper in `packages/app-store/ics-feedcalendar` (imports lib only); features → app-store/lib; trpc → features; web → all. |
| Repository pattern, no Prisma outside repositories, no business logic in repositories, method naming (`data-repository-pattern`, `data-repository-methods`) | PASS | `Prisma*Repository` classes hold all queries, including the locking transaction primitives; rules live in services. |
| DTOs at boundaries, no Prisma types to the client (`data-dto-boundaries`) | PASS | DTOs in `packages/lib/dto/polls/`, string-literal unions for enums; the two view DTOs are the visibility contract. |
| `select` over `include`; never expose `credential.key` (`data-prefer-select-over-include`) | PASS | Explicit selects everywhere; no credential fields are read by the slice. |
| Dependency injection with module loaders (`patterns-dependency-injection`) | PASS | `di/tokens.ts`, `*.module.ts`, `*.container.ts` per service/repository. |
| Conditionals at entry points (`patterns-factory-pattern`) | PASS | Group vs sign-up behaviour split into `PollFinalizeService` / `PollClaimService`; rate-limit back end chosen by a factory. |
| Errors: `ErrorWithCode` in services, `TRPCError` only in routers (`quality-error-handling`) | PASS | |
| Performance: no O(n²), Day.js discipline, scheduling complexity (`performance-*`) | PASS | Totals by grouped query / single pass with maps; capacity by indexed counts; winner selection O(times). No availability search is introduced. |
| No breaking API changes (`api-no-breaking-changes`) | PASS | Additive metadata keys; refusals apply only to poll-backing event types, which did not exist before. |
| Feature flag seeding by migration (`data-prisma-feature-flags`) | PASS | Two flags seeded; flipped to enabled by the final slice's migration (FR-050: on by default). |
| Tests: ≥ 80 % coverage of new code, type-check first, `TZ=UTC` (`testing-*`, `ci-*`) | PASS | Test files listed per slice in Project Structure; quickstart lists commands. |
| i18n for all UI strings; comments explain why only (`CLAUDE.md`) | PASS | Keys in `packages/i18n/locales/en/common.json`. |
| Trigger.dev pattern (`patterns-trigger-dev`) | N/A | The DB-backed internal tasker is used; no Trigger.dev task is added. |
| PR size < 500 lines / < 10 files (`CLAUDE.md`) | PASS with plan | Delivered as ~13 sequential PRs behind the flag (research R19). |
| "Ask first": schema changes, changes across packages, possibly declaring `undici` (`CLAUDE.md`) | FLAGGED | Unavoidable for this feature; nobody was available to ask. Recorded here and in Complexity Tracking for reviewer sign-off before the first schema PR merges. |

**Result (pre-research)**: PASS — no unjustified violations.

**Re-check after Phase 1 design**: PASS. The design added three touch points in existing booking /
event-type code (booking guard, public-page guard, listing filter), an optional addition to the
booking-audit context, and extraction of ICS parsing into a shared helper. Each is small, additive, and
justified in Complexity Tracking; none conflicts with a rule above.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-procedures.md
│   ├── view-payloads.md
│   ├── http-routes.md
│   └── calendar-check.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + Poll, PollTime, PollParticipant, PollAnswer, PollClaim,
│                                                   #   PollParticipantSession, PollPendingSubmission, PollActivity,
│                                                   #   PollInstanceSettings, PollRateLimitBucket, enums, back-relations
└── migrations/<ts>_meeting_polls_*/migration.sql   # one per slice; flags seeded; partial unique index for claims

packages/lib/
├── safeFetch/
│   ├── fetchPublicResource.ts                      # scheme/host rules, resolve-and-pin, manual redirects, time/size caps
│   ├── classifyAddress.ts                          # "global unicast only" rule on ipaddr.js ranges
│   └── *.test.ts
├── csvFormulaGuard.ts (+ test)                     # formula-safe cell helper for exports
└── dto/polls/                                      # PollDto, PollParticipantViewDto, PollManagementViewDto, …

packages/app-store/ics-feedcalendar/lib/
└── icsBusyTimes.ts (+ test)                        # VEVENT → busy intervals, extracted from CalendarService.ts and reused there

packages/features/polls/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaPollRepository.ts
│   ├── PrismaPollParticipantRepository.ts
│   ├── PrismaPollAnswerRepository.ts
│   ├── PrismaPollClaimRepository.ts                # reserve transaction (row locks + counts)
│   ├── PrismaPollSessionRepository.ts
│   ├── PrismaPollPendingSubmissionRepository.ts
│   ├── PrismaPollActivityRepository.ts
│   ├── PrismaPollInstanceSettingsRepository.ts
│   └── PrismaPollRateLimitRepository.ts
├── services/
│   ├── PollService.ts                              # create / update / duplicate / delete / status, limits, backing event type
│   ├── PollAccessService.ts                        # resolveActor + can(actor, action)
│   ├── PollIdentityService.ts                      # secrets, sessions, personal link, pending submissions, reset
│   ├── PollViewService.ts                          # loads data, builds management or participant DTO
│   ├── PollAnswerService.ts                        # saveMyAnswers flows, organizer row edits
│   ├── PollParticipantManagementService.ts         # invite, remove, setRole, resetLink
│   ├── PollBookingService.ts                       # the only caller of RegularBookingService for polls
│   ├── PollFinalizeService.ts                      # finalize-once, winner selection, auto-finalize
│   ├── PollClaimService.ts                         # reserve / unclaim
│   ├── PollClaimBookingService.ts                  # fulfil a reserved claim (idempotent)
│   ├── PollCalendarCheckService.ts                 # link check + connected calendars
│   ├── PollRateLimitService.ts                     # Unkey or PostgreSQL back end
│   ├── PollExportService.ts
│   ├── PollNotificationService.ts                  # the five emails, per-address limits
│   └── PollInstanceSettingsService.ts
├── lib/
│   ├── projectForParticipant.ts                    # the single visibility projection (isomorphic, no server imports)
│   ├── permissions.ts
│   ├── secrets.ts                                  # randomBytes + SHA-256 helpers
│   ├── parseInviteLines.ts
│   ├── selectWinningTime.ts
│   ├── isAcceptingAnswers.ts
│   ├── limits.ts                                   # text limits and rate-limit constants
│   └── *.test.ts
├── tasker/                                         # pollDeadline, pollDeadlineReminder, pollClaimBooking task handlers
└── __tests__/                                      # *.test.ts, *.integration-test.ts (capacity, finalize-once, unique email)

packages/features/tasker/tasks/index.ts             # register the three task types
packages/features/flags/config.ts                   # + "meeting-polls", "meeting-polls-calendar-check"
packages/features/bookings/lib/service/RegularBookingService.ts   # booking guard for poll-backing event types; strip reserved metadata keys
packages/features/bookings/lib/dto/types.d.ts       # server-only pollBooking marker (+ audit actor) on CreateBookingMeta
packages/features/eventtypes/                       # public-event guard; shared "exclude poll-backing" listing filter
packages/features/booking-audit/lib/dto/types.ts    # optional pollUid / onBehalfOfUserUuid in context

packages/emails/
├── templates/poll-*.ts                             # invitation, personal-link/confirm, co-organizer, finalized, deadline-reminder
└── src/templates/Poll*.tsx

packages/trpc/server/routers/
├── viewer/polls/                                   # _router.ts + *.schema.ts / *.handler.ts (+ tests)
├── viewer/admin/polls/                             # getSettings, updateSettings
└── publicViewer/polls/                             # view, saveMyAnswers, confirm, claim, calendar check, manage/*

packages/i18n/locales/en/common.json                # all new strings

apps/web/
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
├── app/(booking-page-wrapper)/poll/[uid]/page.tsx
├── app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx
├── app/(booking-page-wrapper)/poll/[uid]/confirm/[token]/page.tsx
├── app/poll/[uid]/k/[secret]/route.ts              # personal-link handler (set cookie, 303)
├── next.config.ts                                  # headers for /poll/* (no-store, noindex, no-referrer, frame rules)
├── modules/polls/
│   ├── views/                                      # polls-listing-view, poll-editor-view, poll-public-view,
│   │                                               #   poll-confirm-view, admin-polls-view
│   ├── components/                                 # PollGrid, AnswerCell, TimePickerWeek, ShareDialog (QR), FinalizeDialog,
│   │                                               #   InviteDialog, CalendarCheckDialog, ActivityLog, SignupTimeList, …
│   └── hooks/                                      # tRPC hooks
├── modules/event-types/…                           # "Create poll from this event type" menu item
├── modules/users/views/users-public-view.tsx       # "Vote on a time →" link
└── playwright/polls/*.e2e.ts
```

**Structure Decision**: Web application within the existing monorepo. Business logic and data access
form one vertical slice in `packages/features/polls`; the API surface is tRPC under
`packages/trpc/server/routers`; UI and routes are in `apps/web`. Two pieces sit outside the slice on
purpose: the outbound fetcher in `packages/lib/safeFetch` (domain-agnostic, must not depend on
features) and the ICS parsing helper inside the ICS-feed app (so both readers share it). Changes to
existing code are limited to the files called out above.

## Design overview

The five areas below are where a mistake would break a promise the spec makes. Each links to the
research decision and the contract that pins it down.

1. **Who is this request from?** — `PollAccessService.resolveActor` (research R3, R5). Order: signed-in
   owner → poll session cookie → signed-in verified-email match → anonymous. Secrets are hash-only;
   an email address typed into a form identifies nobody. Confirmation links need an explicit click so
   that mail scanners cannot confirm on someone's behalf.
2. **What may they see?** — two DTO types and one projection function
   ([contracts/view-payloads.md](./contracts/view-payloads.md), research R4). Owner-calendar details
   travel only through an owner-only signed-in procedure.
3. **What may they do?** — a permission table checked in services against the role read at that moment;
   separate strict inputs for "my row", "any row" and "role"
   ([contracts/trpc-procedures.md](./contracts/trpc-procedures.md), research R5). Child records are
   always looked up within the poll. Signed-in procedures are always scoped by owner id.
4. **What may they cause?** — bookings only through `PollBookingService` (research R2), exactly once
   for finalize (R11), never beyond capacity for claims (R6); outbound requests only through
   `fetchPublicResource` ([contracts/calendar-check.md](./contracts/calendar-check.md), R7); emails only
   within per-address limits (R8).
5. **What happens when the feature is off or limits change?** — flags and settings read per request
   (research R9); data is kept.

## Delivery order

Detailed tasks belong to `/speckit-tasks`. The dependency order the design assumes:

1. Schema, enums, flags (seeded disabled until the last slice), DTOs.
2. `packages/lib/safeFetch` + `icsBusyTimes` extraction (independent; can go in parallel).
3. Identity and access: secrets, sessions, `resolveActor`, permission table, rate-limit service.
4. Poll create / edit / list / duplicate / delete with backing event type; listing filter and
   public-page guard.
5. Participant view, projection, save answers, pending confirmation, personal-link route.
6. Management view, row edits, roles, reset link, activity log, export.
7. Booking guard, `PollBookingService`, finalize, audit context, finalized email.
8. Sign-up sheets: reserve, fulfil, unclaim, tasker task.
9. Invitations and remaining emails.
10. Calendar check (link and connected calendars).
11. Deadline tasks: close, auto-finalize, reminder.
12. Admin page; booking-page link; embed route and headers.
13. E2E suite, load check, flag enabled by migration.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No rule is violated. The items below are the "ask first" changes and the places where the design is
deliberately more involved than the simplest thing, with the reason.

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| Schema changes (10 models) and changes across packages ("ask first" in `CLAUDE.md`) | The feature has persistent entities and spans data, API, email and UI | None exists; flagged for reviewer sign-off because nobody was available to ask |
| Backing event type per poll + three guards in existing booking / event-type code | Poll bookings must use the normal booking path, which is driven entirely by an event type | Booking against the source event type or bypassing the booking service breaks "accepted, unpaid, ordinary booking" or re-implements calendar/email/webhook orchestration (research R2) |
| New outbound fetcher instead of `validateUrlForSSRF` | The existing helper permits private destinations on self-hosted instances and does not pin or re-check redirects | Reusing it would let any link holder read from the instance's internal network (research R7) |
| PostgreSQL rate-limit fallback | The existing limiter is a no-op without `UNKEY_ROOT_KEY` | Unkey-only leaves FR-051 unmet on most self-hosted installs (research R8) |
| Server-side sessions and hash-only secrets (three small tables) | Immediate revocation and "secrets never delivered" | A stateless signed cookie cannot be revoked per participant; clear-text secrets can leak through any query (research R3) |
| Two-step claim (reserve, then book) | Capacity guarantee plus a < 300 ms answer while still using the normal booking path | Booking inside the request is correct but takes seconds; counting without a lock over-allocates (research R6) |
| Two view DTOs and a shared projection function | Per-viewer delivery (SC-006) and an instant preview (FR-023) from one implementation | One payload with a display flag is what the spec rejected (research R4) |
| Separate embed cookie and session scope | Embeds need a third-party cookie; management must be impossible inside a frame | One `SameSite=None` cookie would carry co-organizer powers into any framing site (research R15) |

## Items to confirm with the spec's authors

Decisions taken without anyone to consult; none blocks `/speckit-tasks`.

1. Sign-up confirmation timing: accepted/refused within 300 ms; booking details follow within seconds
   (research R6).
2. "Poll finalized" email goes to participants who are not attendees; attendees get the normal booking
   confirmation (research R14).
3. Confirmation links require a button press on the page (research R3).
4. `http://` calendar links are refused; public calendar links must be on port 443 (research R7).
5. Re-sending a personal link supersedes the previously emailed one (research R3).
6. The eleven spec decisions that depart from the PRD (spec, Assumptions) remain unreviewed by the
   PRD's authors; this plan implements the spec as written.
