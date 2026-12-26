# Implementation Plan: Meeting Polls — find a time with a group

**Branch**: `001-meeting-polls` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

An organizer proposes times; people without accounts answer from one link (or claim a time on a sign-up
sheet); the organizer — or an appointed, possibly account-less co-organizer — books the result as a normal
Cal.diy booking on the owner's calendar.

Technical approach (details and alternatives in [research.md](./research.md)):

- A new vertical slice `packages/features/polls` (repositories, services, DI modules), a `polls` tRPC router,
  web UI in `apps/web/modules/polls`, new Prisma models, new email templates, one cron route.
- **Bookings** are created by the existing `RegularBookingService` against a hidden *backing event type*
  owned by each poll, with the availability and limit checks skipped; a guard in the booking handler stops
  anyone from booking that event type outside the poll (R1).
- **Who is acting** is decided on the server for every request by one resolver (signed-in owner /
  co-organizer row / participant row / visitor) and one pure policy table; requests never carry a role or an
  identity (R5). Account-less people are recognised only through a personal-link secret (stored hashed,
  carried in the URL fragment) or a revocable server-side session behind an HttpOnly cookie (R3). Typing an
  email that already has a row never grants access; held answers are applied after an explicit confirmation
  from that inbox, and organizer abilities require an inbox-proven session (R4).
- **What each viewer receives** is projected on the server into separate, strictly-typed DTOs for
  participants and organizers; owner calendar details go only to the signed-in owner (R6).
- **Sign-up claims** reserve a place under row locks in one short transaction and create the booking right
  after; **finalize** is a compare-and-set on the poll's state (R7, R8).
- **Calendar check** uses a purpose-built fetcher that only reaches public addresses plus admin-allowed
  hosts, re-validates every redirect, pins the connection to the validated address, and returns a content
  preview only for public destinations (R9).
- Instance switch as a feature flag (seeded on), limits and allowed hosts in a single-row settings table
  with an admin page (R12).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 20+ (`@types/node` ^20), React 18.2

**Primary Dependencies**: Next.js 16 (App Router pages; tRPC served from `pages/api/trpc`), tRPC, Prisma 6.16,
Zod 3.25, NextAuth, `@evyweb/ioctopus` DI (`packages/features/di`), Tailwind CSS 4, `@calcom/ui` / coss-ui,
`@calcom/dayjs` + `date-fns`, `ical.js` 1.5, `ics` 2.37, `ipaddr.js` 2.3, `qrcode` 1.5, nodemailer-based
`packages/emails`. **No new dependencies.**

**Storage**: PostgreSQL via Prisma — 11 new tables, 11 new enums, back-relations on `User`, `EventType`,
`Booking`; one seeded `Feature` row ([data-model.md](./data-model.md))

**Testing**: Vitest (unit; `VITEST_MODE=integration` for DB-backed tests), Playwright (E2E), always `TZ=UTC`

**Target Platform**: Linux server (self-hosted Node/Docker and Vercel-style serverless); modern desktop and
mobile browsers; third-party sites through the existing embed

**Project Type**: Web application inside the existing Yarn/Turbo monorepo (`apps/web` + `packages/*`)

**Performance Goals**: claim acknowledged (reserved/refused) p95 < 300 ms with 400 participants in two
minutes on one sheet (SC-005); other viewers see a change within 10 s (FR-027); create and answer flows
completable in under a minute (SC-001, SC-002)

**Constraints**: calendar check ≤ 10 s and ≤ 5 MB, public destinations only unless admin-allowed (FR-043–045);
hard guarantees on claim limits and single finalize under concurrency (FR-034, FR-038); per-viewer delivery
rules (FR-024/025); secrets never in URLs sent to the server, logs or storage in plain form (FR-012, FR-042,
FR-055); must work with no Redis, no Unkey and no Trigger.dev (self-hosted defaults)

**Scale/Scope**: defaults 50 open polls per user, 500 participants and 100 proposed times per poll, 50
attendees per finalize; ~30 tRPC procedures; 5 pages/routes; 6 email templates; 1 cron route; ~12 PRs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines
no principles. Nobody was available to ratify one, and writing it is a separate step
(`/speckit-constitution`); this plan therefore uses the repository's binding engineering rules
(`CLAUDE.md`, `agents/rules/*`) as the gates.

| Gate (source) | Status | How the design complies |
|---------------|--------|-------------------------|
| Vertical slices; features must not import tRPC or `apps/web` (`architecture-*`) | PASS | Domain code in `packages/features/polls`; router in `packages/trpc`; hooks/components in `apps/web/modules/polls` |
| Repository pattern, Prisma only in repositories, `select` not `include` (`data-repository-*`, `data-prefer-select-over-include`) | PASS | `Prisma*Repository` classes; services have no Prisma import; row locks live in repository methods |
| DTOs at boundaries, ORM-free unions (`data-dto-boundaries`) | PASS | DTOs in `packages/lib/dto`, strict Zod output schemas — also the mechanism for FR-024 |
| DI through `moduleLoader` (`patterns-dependency-injection`) | PASS | `packages/features/polls/di/*.module.ts` / `*.container.ts`, tokens merged into `DI_TOKENS` |
| `ErrorWithCode` in services, `TRPCError` only in routers (`quality-error-handling`) | PASS | Stable error codes listed in the tRPC contract |
| No O(n²) (`performance-avoid-quadratic`) | PASS | Totals by grouped query/map; overlap checks on sorted intervals; ≤ 500 × 100 bounded anyway |
| Day.js only where time-zone display needs it (`performance-dayjs-usage`) | PASS | UTC storage, native `Date`/`date-fns` on the server |
| No breaking API changes (`api-no-breaking-changes`) | PASS | No API v1/v2 surface added or changed; webhook payload gains an optional metadata key |
| i18n for all UI strings; no `as any`; type imports; no barrel imports | PASS | Enforced per PR |
| 80%+ coverage for new code (`testing-coverage-requirements`) | PASS | Test suites listed in [quickstart.md](./quickstart.md) are written with each PR |
| PRs < 500 lines / < 10 code files, draft, conventional commits (`quality-pr-creation`) | PASS with plan | Delivered as the PR sequence below |
| "Ask first": schema changes, changes across packages, new dependencies (`CLAUDE.md`) | JUSTIFIED | See Complexity Tracking; no new dependencies |
| Never expose `credential.key` | PASS | Connected-calendar checks go through `getBusyCalendarTimes`; no credential fields in any DTO |

**Result (pre-research)**: no unjustified violations.

**Re-check after Phase 1 design**: unchanged — the data model, contracts and structure below introduce no
further deviations. Two items remain flagged for product confirmation, not gate failures: the two-step claim
acknowledgement (research R7) and the facts marked **VERIFY** in research R1 and R4.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-polls.md
│   ├── viewer-projections.md
│   ├── calendar-check.md
│   └── routes-and-links.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # new Poll* models and enums, back-relations
└── migrations/<ts>_add_meeting_polls/ (PR 1), <ts>_seed_meeting_polls_feature/ (last PR)

packages/lib/
└── dto/Poll*.ts                                    # DTOs + Zod schemas (participant view, organizer view, list, settings)

packages/features/polls/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaPollRepository.ts                     # polls, times, CAS status change
│   ├── PrismaPollParticipantRepository.ts          # rows, answers, pending answers, sessions
│   ├── PrismaPollClaimRepository.ts                # reserve/confirm/release under row locks
│   ├── PrismaPollActivityRepository.ts             # activity + PollBooking
│   ├── PrismaPollSettingsRepository.ts
│   └── PrismaPollRateLimitRepository.ts
├── services/
│   ├── PollViewerService.ts                        # resolve owner / co-organizer / participant / visitor
│   ├── PollService.ts                              # create, update, duplicate, close, delete, backing event type
│   ├── PollParticipationService.ts                 # save answers, join, pending confirm, comments
│   ├── PollIdentityService.ts                      # link secrets, sessions, reset
│   ├── PollOrganizerService.ts                     # invite, row edits, roles
│   ├── PollViewService.ts                          # per-viewer projections
│   ├── PollFinalizeService.ts                      # manual + auto finalize
│   ├── PollClaimService.ts                         # sign-up claims and releases
│   ├── PollBookingService.ts                       # the only caller of RegularBookingService / cancel for polls
│   ├── PollCalendarCheckService.ts
│   ├── PollMaintenanceService.ts                   # cron work list
│   ├── PollRateLimitService.ts
│   ├── PollSettingsService.ts
│   └── PollExportService.ts
├── lib/
│   ├── pollPolicy.ts                               # pure (viewer, state, action) → allow/deny
│   ├── tokens.ts                                   # random ids/secrets, hashing, constant-time compare
│   ├── SafeCalendarFetcher.ts                      # destination rules, pinned lookup, redirects, limits
│   ├── icsBusyTimes.ts                             # ICS → busy intervals
│   ├── parseInviteLines.ts
│   ├── csv.ts                                      # export with formula neutralisation
│   └── anonymousOrder.ts
└── **/*.test.ts, **/*.integration-test.ts

packages/features/bookings/lib/
├── dto/types.d.ts                                  # CreateBookingMeta gains server-only `pollBooking`
├── handleNewBooking/getEventTypesFromDB.ts         # select poll back-relation
└── service/RegularBookingService.ts                # guard: backing event type bookable only with `pollBooking`

packages/features/eventtypes/                       # exclude backing event types from listings / public lookups
packages/features/booking-audit/lib/dto/types.ts    # optional `poll` in BookingAuditContextSchema
packages/features/flags/config.ts                   # `meeting-polls` in AppFlags

packages/trpc/
├── server/routers/viewer/polls/                    # _router.ts, pollProcedure.ts, *.handler.ts, *.schema.ts
├── server/routers/viewer/admin/                    # polls settings + stats procedures
└── react/shared.ts                                 # register "polls" endpoint

packages/emails/
├── templates/poll-*.ts                             # invitation, personal link, confirm answers, co-organizer, finalized, owner notice
└── src/templates/Poll*.tsx

packages/i18n/locales/en/common.json                # all new strings

apps/web/
├── pages/api/trpc/polls/[trpc].ts
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx, new/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
├── app/(booking-page-wrapper)/poll/[publicId]/page.tsx, embed/page.tsx
├── app/api/cron/polls/route.ts
├── modules/polls/                                  # views, components (grid, editor, share, book dialog, panel), hooks
├── modules/users/views/users-public-view.tsx       # "Vote on a time →"
├── modules/event-types/views/event-types-listing-view.tsx   # "Create poll from this event type"
├── modules/shell/navigation/                       # Polls entry under Bookings
├── next.config.ts                                  # headers for /poll/* (frame, referrer, robots, cache)
├── vercel.json                                     # cron schedule
└── playwright/polls/*.e2e.ts
```

**Structure Decision**: Extend the existing monorepo along its vertical-slice convention. All domain logic
and data access live in the new `packages/features/polls` slice; transport in
`packages/trpc/server/routers/viewer/polls`; everything React/tRPC-hook in `apps/web/modules/polls`; pages in
`apps/web/app`. Changes to existing code are limited to: the booking handler guard and its event-type
loader, event-type listing/lookup exclusions, one optional field in the booking-audit context schema, the
flags config, the public profile view, the event-types menu, navigation, `next.config.ts` headers and
`vercel.json`.

### Delivery sequence (each a draft PR within the size limits; order = dependency order)

| # | PR | Covers |
|---|----|--------|
| 1 | `feat(polls): schema and migration` | data model (tables and enums only; no flag row yet, so the feature is off) |
| 2 | `feat(polls): DTOs, tokens, policy, viewer resolution` | R3–R5, policy matrix tests |
| 3 | `feat(polls): backing event type + booking guard + listing exclusions` | R1 (may split guard / exclusions) |
| 4 | `feat(polls): create, list, edit, duplicate, close, delete (services + router)` | US1 backend |
| 5 | `feat(polls): participation, recognition, pending confirmation, emails` | US2 backend |
| 6 | `feat(polls): projections and get/getManagement` | US7, FR-024–027 |
| 7 | `feat(polls): polls list, editor and poll page UI` | US1/US2 UI (split list+editor / poll page) |
| 8 | `feat(polls): finalize, auto-finalize, cron, audit` | US3, R8, R10, R13 |
| 9 | `feat(polls): invitations, organizer row edits, co-organizers, activity` | US5, US6 |
| 10 | `feat(polls): sign-up sheets` | US4, R7 (split backend / UI) |
| 11 | `feat(polls): calendar check` | US8, R9 |
| 12 | `feat(polls): booking-page link, embed, admin settings, export, stats, flag seed` | US9, US10, FR-009, FR-054, FR-050 (split as needed) |

Until the last PR the `meeting-polls` flag row does not exist, which the flag lookup treats as off, so
half-built surfaces are never reachable; developers enable it locally. The seed migration that turns the
feature on by default (FR-050) ships with the last PR of the beta scope.

## Design notes that tasks must preserve

These are the points where a simpler implementation would silently break a requirement.

1. **No role, actor or "my participant id" in any request schema**; participant inputs are strict and contain
   no `role`/`email`-change fields (FR-019, FR-022).
2. **Email typed ≠ identity.** `saveAnswers`/`join` for an existing email returns `CONFIRMATION_SENT` and
   touches nothing; confirmation is a button press, not a link open (FR-015, R4).
3. **Organizer abilities need an inbox-proven session or the signed-in owner/verified account**; appointing a
   co-organizer rotates the link; embed sessions are participant-only (R4).
4. **Viewer and role are re-read from the database on every request** (FR-021, US6-3).
5. **Separate DTOs and procedures per audience**; calendar conflict details from an owner-only procedure
   (FR-024, FR-025).
6. **Secrets only in fragments and POST bodies**; only hashes stored; poll mutations check origin
   (FR-012, R3, R4-4).
7. **Open/deadline, limits and uniqueness are enforced in the write transaction** with database constraints
   and locks, not by UI state or pre-checks (FR-007, FR-014, FR-038).
8. **Poll bookings only through `PollBookingService`** → `RegularBookingService` with `pollBooking` meta;
   the backing event type is otherwise unbookable and unlisted (R1). Poll origin is decided from
   `PollBooking`, never from `Booking.metadata`.
9. **Calendar check uses `SafeCalendarFetcher` only** — not `fetch`, not `validateUrlForSSRF` (R9).
10. **Rate limits must work without Unkey** (R11).
11. **All user text is plain text** in UI, emails and CSV; CSV cells are formula-neutralised (FR-009, FR-028).

## Open items carried forward

| Item | Owner step | Default if unanswered |
|------|-----------|-----------------------|
| Claim acknowledgement is "place held" within 300 ms, booking shown shortly after (R7) vs. the spec's reading of SC-005 | product confirmation | proceed as planned; measure in the load check |
| `User.emailVerified` trustworthiness when email verification is off (R4-5) | implementation, PR 2 | fall back to the confirmation step for signed-in users |
| Complete inventory of event-type listing/lookup queries (R1) | implementation, PR 3 | guard in the booking handler is the hard stop regardless |
| `/poll/*` frame headers in `next.config.ts` (R4-3) | implementation, PR 7 | add explicit header rules |
| Project constitution is an unfilled template | `/speckit-constitution` | repository rules used as gates |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change in `packages/prisma/schema.prisma` ("ask first") | Polls, rows, answers, claims, sessions and settings are new persistent data | No existing model can hold them; storing in JSON on `User`/`EventType` cannot give the uniqueness and locking guarantees of FR-014/FR-038 |
| Changes across several packages ("ask first") | A user-facing feature spans schema, domain, API, emails and UI by the repo's own layering | Putting everything in `apps/web` would violate the vertical-slice and repository rules |
| Hidden backing event type per poll + guard in the booking handler | The booking pipeline cannot run without an event type; FR-033/037 require the normal path | A second booking path or direct `Booking` inserts would skip calendar, video, email and webhook behaviour; booking on the source event type would apply its confirmation, price and limits |
| Own Postgres-backed rate limiter | The existing limiter is a no-op without `UNKEY_ROOT_KEY`, the normal self-hosted case | Relying on it would leave FR-031/FR-045 unenforced on the instances this feature targets |
| Own remote fetcher instead of `ssrfProtection.ts` | That helper permits private destinations on self-hosted, does not pin DNS or re-check redirects | Using it would not meet FR-043/FR-044 |
| More than one PR (≈12) | Repository PR size limits | A single PR would exceed 500 lines / 10 files many times over |
