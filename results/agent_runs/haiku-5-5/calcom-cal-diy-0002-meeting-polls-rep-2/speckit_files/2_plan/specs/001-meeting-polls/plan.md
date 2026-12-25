# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions taken without a human answer are recorded in [research.md](./research.md) (R1 to R16). Each one can be changed in review.

## Summary

Add unlisted **group polls** (one time for everyone) and **sign-up sheets** (each participant claims a place) to Cal.diy. An owner creates a poll with 2 to 10 proposed times and shares `/poll/<id>`. Participants answer without an account, keyed by email (case-insensitive, one row per email), and come back through a personal link or a remembered browser. The owner, or a co-organizer, finalizes one time, which creates exactly one booking through the existing booking pipeline. Sign-up claims create one booking each, enforced by a database-level capacity and limit check.

The server decides what each viewer receives (visibility, privacy). The "Check against my calendar" option reads a participant's calendar subscription link server-side under explicit SSRF controls. Deadlines and auto-finalize run on the existing Trigger.dev tasker, with a lazy check on access as a fallback.

Approach: a new vertical slice at `packages/features/meeting-polls/`, tRPC routers in `packages/trpc/server/routers/viewer/meetingPolls/` (owner) and `publicViewer` (participant), Next.js App Router pages under `apps/web/app/`, and UI in `apps/web/modules/meeting-polls/`. The feature is gated by the existing `Feature` table.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the monorepo

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), Zod 3.25, `@evyweb/ioctopus` DI (`packages/features/di`), `ical.js` 1.5.0 and `ics` 2.37 (already used by `packages/lib/CalendarService.ts` and `packages/app-store/ics-feedcalendar`), `ipaddr.js` (SSRF helper), `qrcode` 1.5.1 (already present), `@unkey/ratelimit` (`packages/lib/rateLimit.ts`), Trigger.dev via `ENABLE_ASYNC_TASKER`

**Storage**: PostgreSQL through Prisma. Five new tables and eight new enums, plus Feature seed rows (see [data-model.md](./data-model.md)). One optional JSON key (`Booking.metadata.meetingPollId`), with no column change on `Booking`.

**Testing**: Vitest for unit and integration tests (`TZ=UTC yarn test`), Playwright for E2E (only with the `ready-for-e2e` label), `yarn type-check:ci --force`, `yarn biome check --write .`

**Target Platform**: Cal.diy web instance (self-hosted and SaaS). Participants use modern desktop and mobile browsers without an account.

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` plus `packages/*`)

**Performance Goals**: SC-006: 95% of claim responses under 300 ms with about 400 claimers in two minutes. Planning target for poll read: p95 under 500 ms for a poll with 500 participants and 10 times. Calendar check bounded at 10 s (FR-058).

**Constraints**:
- No viewer receives data their role does not allow (FR-025 to FR-029). Enforced server-side in the DTO builders, not in the UI.
- Poll ids are 122-bit random values. Missing and forbidden polls return the same response (FR-031).
- Calendar check: no link stored, no credentials forwarded, redirects revalidated per hop, 10 s and 5 MB caps, private-network reads only when the instance admin enables it (FR-061, S1, S2, FR-056).
- Deleting a poll never cancels its bookings (FR-034, D12).
- Schema changes to `packages/prisma/schema.prisma` need human approval under CLAUDE.md "Ask first". See the gate in Constitution Check.
- Each PR under 500 changed lines and 10 code files (CLAUDE.md). See the PR split below.

**Scale/Scope**: At most 500 participants per poll and 50 open polls per user by default (FR-069). Between 2 and 10 times per poll. Sign-up capacity 1 to 50 per time, claims 1 to 10 per participant (FR-007).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It ratifies no principles, so there is nothing to gate against. The governing rules used here are the repository's `CLAUDE.md` and `agents/rules/*.md`. Those rules are the project's de facto constitution.

| Rule (source) | Status | How this plan meets it |
|---|---|---|
| Vertical slice in `packages/features` (architecture-vertical-slices) | PASS | All domain code under `packages/features/meeting-polls/` |
| Dependency direction lib, app-store, features, trpc, web (architecture-circular-dependencies) | PASS | Features import from lib and app-store only. tRPC imports features. Web imports tRPC and features. Nothing in features imports `@calcom/trpc` |
| Prisma only in repositories (data-repository-pattern) | PASS | `Prisma*Repository.ts` files are the only Prisma users. Services take repositories through DI |
| No business logic in repositories (data-repository-methods) | PASS | Claim, finalize and visibility logic live in services and pure `lib/` functions |
| DTOs in `packages/lib/dto/` and Zod-validated (data-dto-boundaries) | PASS | Separate owner and participant DTO schemas. Participant schema has no email field |
| `select` instead of `include` (data-prefer-select-over-include) | PASS | Repositories use explicit `select`. Review checklist: no `include` |
| DI via ioctopus modules and containers (patterns-dependency-injection) | PASS | `di/tokens.ts`, `*.module.ts`, `*.container.ts` |
| `ErrorWithCode` in services, `TRPCError` only in routers (quality-error-handling) | PASS | Same split as the existing features code |
| No barrel imports (quality-avoid-barrel-imports) | PASS | Direct file imports only |
| Translations in `packages/i18n/locales/en/common.json` | PASS | Every UI string, including the exact refusal and "not found" strings in the spec |
| No O(n²) in backend (performance-avoid-quadratic) | PASS | Calendar overlap uses sort and sweep, O(n log n + m log m). Totals use one aggregate query |
| Day.js only where timezone-aware (performance-dayjs-usage) | PASS | UTC storage. Viewer rendering uses `Intl` and `date-fns`. No Day.js in loops |
| Feature gating (data-prisma-feature-flags) | PASS | Two `Feature` seed rows via a migration, with `ON CONFLICT DO NOTHING` |
| API non-breaking (api-no-breaking-changes) | PASS | Only additive endpoints. Booking metadata gets a new optional key |
| Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | PASS | Poll and management pages check access in `page.tsx` |
| Draft PRs, split under 500 lines and 10 files (CLAUDE.md, quality-pr-creation) | PASS with split | 10 PRs, see PR split below |
| 80% coverage on new code (testing-coverage-requirements) | PLANNED | Pure-function unit tests, DB integration tests for races, contract tests for privacy |
| Schema change needs approval (CLAUDE.md "Ask first") | **OPEN GATE** | PR 1 changes `schema.prisma`. A human must approve before PR 1 is implemented. Phase 0 and Phase 1 are not blocked |

**Result**: No unjustified violations. One gate is open: the schema change needs human approval before implementation begins. The complexity entries below are justified.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output (decisions R1 to R16)
├── data-model.md            # Phase 1 output (entities, invariants, migration)
├── quickstart.md            # Phase 1 output (validation guide)
├── contracts/
│   ├── owner-api.md         # viewer.meetingPolls tRPC procedures (owner, co-organizer)
│   └── participant-api.md   # publicViewer.meetingPolls, /poll routes, calendar check
├── checklists/
│   └── requirements.md      # Existing spec checklist
└── tasks.md                 # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

Single web application in a monorepo. Paths below are the real locations in this repository. Files marked *new* do not exist yet.

```text
packages/prisma/
├── schema.prisma                                   # new enums and models (PR 1, needs approval)
└── migrations/<ts>_meeting_polls/migration.sql     # tables, CHECKs, Feature seed rows (new)

packages/lib/dto/
└── meetingPoll.ts                                  # owner and participant DTO schemas (new)

packages/features/meeting-polls/                    # vertical slice (new)
├── repositories/
│   ├── PrismaMeetingPollRepository.ts
│   ├── PrismaMeetingPollTimeRepository.ts
│   ├── PrismaMeetingPollParticipantRepository.ts
│   ├── PrismaMeetingPollAnswerRepository.ts
│   └── PrismaMeetingPollActivityRepository.ts
├── services/
│   ├── MeetingPollService.ts                       # create, update, duplicate, close, delete
│   ├── MeetingPollInviteService.ts                 # invite list, CSV parse, dedupe
│   ├── MeetingPollAnswerService.ts                 # save answers, identity, remembered browser
│   ├── MeetingPollCoOrganizerService.ts            # grant and revoke, management checks
│   ├── MeetingPollFinalizeService.ts               # group finalize, auto-finalize winner
│   ├── MeetingPollClaimService.ts                  # sign-up claim and unclaim
│   ├── MeetingPollViewService.ts                   # per-viewer read model
│   ├── MeetingPollCalendarCheckService.ts          # pre-fill from calendar link
│   └── MeetingPollDeadlineService.ts               # close expired polls, run auto-finalize
├── lib/
│   ├── visibility.ts                               # pure: viewer role + poll -> allowed fields
│   ├── tokens.ts                                   # random token, sha256 hash
│   ├── normalizeEmail.ts
│   ├── pickAutoFinalizeTime.ts                     # pure: most Yes, earliest on tie
│   ├── overlap.ts                                  # pure: sort and sweep busy intervals
│   ├── parseInviteList.ts                          # pure: lines and CSV
│   └── calendarCheck/
│       ├── fetchCalendarSafely.ts                  # SSRF-safe fetch with pinned IP, redirects, caps
│       ├── isAllowedCalendarAddress.ts             # private-range policy
│       └── readBusyIntervals.ts                    # ical.js parse for the poll window
├── tasker/
│   ├── MeetingPollTasker.ts                        # dispatch async or sync
│   ├── MeetingPollTriggerTasker.ts
│   ├── MeetingPollSyncTasker.ts
│   ├── MeetingPollTaskService.ts
│   └── trigger/                                    # config.ts, schema.ts, deadline-sweep.ts
├── di/
│   ├── tokens.ts
│   ├── *.module.ts
│   └── *.container.ts
└── tests/                                          # unit, integration, contract tests

packages/trpc/server/routers/viewer/meetingPolls/   # owner and co-organizer procedures (new)
packages/trpc/server/routers/publicViewer/meetingPolls/   # participant procedures (new)

packages/emails/templates/meeting-poll-*.ts          # invitation, personal link, co-organizer,
                                                     # finalized (with ICS), owner reminder (new)

packages/i18n/locales/en/common.json                 # all UI strings (edit)

apps/web/app/(booking-page-wrapper)/poll/[pollId]/page.tsx     # public poll page (new; access check here)
apps/web/app/(use-page-wrapper)/polls/                          # owner list, new, manage (new)
apps/web/modules/meeting-polls/                                 # views, grid, dialogs, hooks (new)
apps/web/modules/bookings/...                                   # "Polls" tab and poll link on a booking (edit)
apps/web/modules/...event-type booking page...                  # "Vote on a time" link, opt-in (edit)
```

**Structure Decision**: Web application inside the existing monorepo. Domain logic goes into one vertical slice, `packages/features/meeting-polls`, which imports only lib, app-store, and Prisma through repositories. Owner and participant APIs are tRPC routers, each thin and calling services. Public pages are App Router server components that call the read service directly, so per-viewer data is computed on the server before it reaches the client. Final route group for the public page is confirmed in tasks, because the wrapper choice depends on the layout used by the existing public booking pages.

### PR split (each draft, under 500 lines and 10 code files)

1. Schema, migration, Feature seed rows, DTO schemas (needs approval)
2. Domain: repositories, `lib/*` pure functions, token and email helpers, unit tests
3. Services: create, update, duplicate, close, delete, invite, co-organizer, answers, activity log, tests
4. Owner tRPC router and owner pages (list, create, manage)
5. Public poll page, answering, "Edit my answers", remembered browser, visibility contract tests
6. Finalize (group) through the booking pipeline, auto-finalize, deadline sweep, emails
7. Sign-up claims and unclaim, with the booking-core option for skipping availability
8. Calendar check: SSRF-safe fetcher, parser, dialog, admin switch
9. Share dialog, QR, CSV export, CSV invite import
10. Booking-page "Vote on a time" link, bookings list link, embed route

PRs 4 to 10 depend on 1 to 3. PRs 5 and 6 can run in parallel after 4.

## Complexity Tracking

> Filled because Constitution Check records justified deviations from the simplest option.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| One hidden internal `EventType` per poll (R3) | FR-041 requires finalize and claim to use the normal booking path, which needs an event type for destination calendar, conferencing, emails, webhooks and confirmation rules | Writing `Booking` rows directly bypasses the pipeline the spec requires. Reusing the owner's event type would apply its limits, price, and confirmation rules to a poll booking |
| Custom fetcher that pins the resolved IP and revalidates each redirect (R6) | S1 and FR-061 need private-network reads on demand, and the existing `validateUrlForSSRF` checks DNS and then fetches, which allows rebinding. It also fails open on DNS errors | The existing helper is unsafe for a public, unauthenticated fetch. Bypassing it entirely would be worse |
| Two-phase claim (reserve in DB, then create booking, then confirm) (R4) | A booking creation spans calendar and email I/O. That cannot sit inside a single DB transaction, but capacity must hold under concurrency | A single transaction over the booking pipeline would hold row locks across network calls. Booking without reservation would over-allocate under SC-005 |

## Phase 0: Outline and Research

All Technical Context unknowns are resolved by decisions in [research.md](./research.md). The main ones are:

- Route and wrapper for the public page, and the owner UI (R1)
- Identity and privacy model, email keying, tokens, remembered browser (R2, R8)
- Finalize and claim through the booking pipeline, with a hidden internal event type (R3)
- Claim concurrency and finalize idempotency (R4, R5)
- Deadline and auto-finalize scheduling, with a lazy fallback (R7)
- Calendar check design (R6, R9)
- Feature flags, instance limits, and emails (R10, R11)
- Visibility enforcement, activity log, and booking metadata (R12, R13)
- Rate limiting, time zones, and testing strategy (R14, R15, R16)

Output: [research.md](./research.md)

## Phase 1: Design and Contracts

- Entities, fields, indexes, invariants, state transitions: [data-model.md](./data-model.md)
- Owner API (tRPC): [contracts/owner-api.md](./contracts/owner-api.md)
- Participant API, public routes, calendar check, error states: [contracts/participant-api.md](./contracts/participant-api.md)
- Validation guide: [quickstart.md](./quickstart.md)

### Post-design Constitution re-check

The design keeps the same status for every row above. The data model adds `FINALIZING` and `RESERVED` states. The contracts make the participant output schema field-complete and email-free, so privacy holds structurally. The schema gate remains open until a human approves PR 1.

**Result**: PASS, with one open approval gate (schema change).

## Open items for the tasks phase

These are implementation checks, not open product questions. Each one is listed in research.md with its fallback:

1. Confirm `RegularBookingService` can take a narrow "skip owner availability" option for sign-up claims without changing other paths (R4).
2. Confirm `bookingMetadataSchema` accepts an extra `meetingPollId` key (R12).
3. Confirm the event-type `hidden` flag hides internal poll event types from listings and public pages (R3).
4. Confirm the public-page route group that matches the existing booking pages (R1).
