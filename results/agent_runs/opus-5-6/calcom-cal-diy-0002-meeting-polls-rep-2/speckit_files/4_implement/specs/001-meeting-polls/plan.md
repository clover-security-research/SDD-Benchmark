# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

Owners propose times, participants answer without an account, and a manager books the winner. A sign-up sheet variant books each claimed time immediately.

The feature is a new slice, `packages/features/polls`, with a `viewer.polls` tRPC router and pages in `apps/web`. Four choices carry most of the risk:

1. **Bookings are inserted in the same transaction as the claim or finalization**, under row locks. Calendar, video, email and webhook work follows from a durable task. This gives exact limits and fast claims.
2. **Participant data goes through one projection function** on the server before delivery. Managers' "View as participant" uses the same function in the browser.
3. **Identity is based on proof of control of an address**: a personal link, an emailed code or a verified account. Roles are read from the database on every request.
4. **The calendar check has its own network client**, which connects only to addresses it has checked. The existing SSRF helper allows private addresses on self-hosted instances.

## Technical Context

**Language/Version**: TypeScript (strict), React 18.2, Node.js as used by the repository

**Primary Dependencies**: Next.js 16.4 (App Router pages, tRPC under `pages/api`), tRPC 11 beta, Prisma with the `pg` adapter, NextAuth 4.24, Zod 3.25, Tailwind CSS, `@calcom/ui`, `@evyweb/ioctopus` for dependency injection. Already in the repository and reused: `ical.js` 1.5, `ipaddr.js` 2.3, `qrcode` 1.5, `p-limit` 6.2, `windows-iana`

**Storage**: PostgreSQL. 12 new tables, one new `Booking` column and one feature row. Redis is not required

**Testing**: Vitest (unit, and integration with PostgreSQL), Playwright (E2E), and a Node load-test script

**Target Platform**: Self-hosted Node.js server or Docker, and Vercel. Current desktop and mobile browsers

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: 95% of claims answered in under 300 ms with 400 families in two minutes. Calendar checks finish within 10 seconds. External booking work normally finishes within one minute

**Constraints**: Works without Redis, Unkey or Trigger.dev. No shared caching of poll data. 5 MB and 10 seconds per calendar check. PRs under 500 lines and 10 code files

**Scale/Scope**: Up to 500 participants and 200 times per poll, 50 open polls per user, 76 functional requirements, 6 routes

No item is marked NEEDS CLARIFICATION. See [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no rules. As the spec states, the repository's engineering rules (`AGENTS.md`, `agents/rules/`) are used as gates.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice, no circular imports, no tRPC in `packages/features` | Pass | Pass. Bookings code calls polls in one place, and polls call bookings. See Complexity Tracking |
| Prisma only in repositories, `select` only, no business rules in repositories | Pass | Pass. Locking queries are repository methods, and limits are decided in services |
| DTOs at boundaries | Pass | Pass. Strict schemas in `packages/lib/dto` |
| Services wired through DI containers | Pass | Pass |
| `ErrorWithCode` in services, `TRPCError` only in routers | Pass | Pass. Expected refusals are typed results, not errors |
| Permission checks in `page.tsx` and on the server | Pass | Pass. Checked on every request |
| No breaking API changes | Pass | Pass. API v2 output changes only for bookings with the new flag |
| No quadratic work | Pass | Pass. Projection and overlap checks use maps and sorted ranges |
| Translations for all text | Pass | Pass |
| At least 80% coverage of new code | Pass | Planned for each PR |
| PR size | At risk | Pass with the split below |
| "Ask first" items: schema, several packages | **Needs approval** | **Needs approval** before merging the first PR |

No gate fails. Approval could not be requested during planning, so it is recorded as an open action.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md                         # This file
├── research.md                     # Findings and decisions
├── data-model.md                   # Tables, states and transactions
├── quickstart.md                   # Validation guide
├── contracts/
│   ├── trpc-polls.md               # Endpoints, access and abuse limits
│   ├── poll-view.md                # What each viewer may receive
│   ├── calendar-check.md           # Fetch, parsing and results
│   ├── booking-integration.md      # Booking fields, existing code changes, emails
│   └── pages-and-embed.md          # Routes, headers, cookie and embed element
└── tasks.md                        # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # New models and Booking.guestListHidden
├── migrations/<timestamp>_add_meeting_polls/
└── extensions/booking-idempotency-key.ts          # Keep supplied keys

packages/features/polls/                           # NEW
├── di/                                            # Tokens, modules, containers
├── repositories/                                  # PrismaPoll*, claims, identity, settings, rate limits
├── services/
│   ├── PollService.ts                             # Create, edit, close, reopen, duplicate, delete
│   ├── PollAccessService.ts                       # Who is the viewer and what may they do
│   ├── PollIdentityService.ts                     # Links, browsers, codes
│   ├── PollParticipantService.ts                  # Rows, answers, invitations, roles
│   ├── PollViewService.ts                         # Loads and projects poll data
│   ├── PollConflictService.ts
│   ├── PollClaimService.ts
│   ├── PollFinalizeService.ts                     # Manual and automatic
│   ├── PollBookingService.ts                      # Builds and inserts the booking
│   ├── PollBookingFulfilmentService.ts            # External work, with retries
│   ├── PollRateLimitService.ts
│   ├── PollNotificationService.ts
│   ├── PollExportService.ts
│   └── CalendarCheckService.ts
├── lib/
│   ├── projectPollForParticipant.ts               # Shared by server and browser
│   ├── getPollPhase.ts, tallyPoll.ts, constants.ts, pollTokens.ts
│   └── calendar-check/                            # SafeCalendarFetcher, address rules, icsBusyParser
└── tasks/                                         # Four task handlers

packages/lib/dto/                                  # Poll DTOs and strict schemas
packages/trpc/server/routers/viewer/polls/         # Router, schemas, handlers
packages/trpc/server/middlewares/                  # Same-origin check
packages/emails/templates/, src/templates/         # Poll emails
packages/embeds/embed-core/src/                    # <cal-poll>
packages/i18n/locales/en/common.json

apps/web/
├── app/(booking-page-wrapper)/poll/[uid]/         # page.tsx and embed/page.tsx
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx
├── app/(use-page-wrapper)/polls/                  # new/ and [uid]/edit/
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
├── modules/polls/                                 # Views, components, hooks
├── pages/api/trpc/polls/[trpc].ts
├── next.config.ts                                 # Poll page headers
└── playwright/polls.e2e.ts

apps/web/scripts/polls-load-test.ts
docker-compose.yml                                 # Optional cron service
```

Smaller edits to booking, calendar, audit, task and API v2 code are listed in [booking-integration.md](./contracts/booking-integration.md#changes-to-existing-code).

**Structure Decision**: Domain logic lives in `packages/features/polls`, so tRPC, tasks and pages share it without depending on each other. Anything that uses tRPC hooks lives in `apps/web/modules/polls`. The week view reuses `apps/web/modules/calendars/weeklyview`.

## Requirement Coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-009 | `PollService`, editor, [data model](./data-model.md) |
| FR-010 to FR-021 | `PollAccessService`, `PollIdentityService`, research R7 and R8 |
| FR-022 to FR-026 | `PollParticipantService`, strict inputs, phases |
| FR-027 to FR-033 | [poll-view.md](./contracts/poll-view.md), research R10, R12 and R19 |
| FR-034 to FR-036 | Page headers, research R16 |
| FR-037 to FR-040 | `PollNotificationService`, [poll emails](./contracts/booking-integration.md#poll-emails) |
| FR-041 to FR-046 | `PollFinalizeService`, research R2, R3, R6 and R13 |
| FR-047 to FR-053 | `PollClaimService`, [claim transaction](./data-model.md#claim-transaction), research R4 and R5 |
| FR-054 to FR-063 | [calendar-check.md](./contracts/calendar-check.md) |
| FR-064, FR-065 | [pages-and-embed.md](./contracts/pages-and-embed.md) |
| FR-066 to FR-068, FR-070 | Research R9 and R17, [abuse limits](./contracts/trpc-polls.md#abuse-limits), load test |
| FR-069, FR-071 to FR-076 | Research R14, R15 and R21, `PollActivity`, bookings link, translations |

## Delivery Order

Each line is at least one PR within the size limit. The `meeting-polls` flag stays **off** in the migration until the last step, so unfinished parts are not exposed. The final PR switches it on for new and upgraded instances.

| Milestone | PRs, in order |
|---|---|
| Foundation | Schema and migration · DTOs, phases and projection with tests · settings, flag and rate limits · identity and origin check |
| Answering, 2027-01-29 | Poll service and router · poll page · editor and list · invitations and emails · conflicts panel · visibility matrix tests |
| Finalizing and co-organizers, 2027-02-19 | Booking key and reschedule link · booking and fulfilment services · hidden guest lists (emails, then calendars, then pages and API v2) · finalize and auto-finalize · roles · booking history and webhooks |
| Sign-up sheets, calendar check and embed, 2027-03-12 | Claim service with concurrency tests · sheet UI · safe fetcher · parser and dialog · embed element · booking page link · export and duplicate · admin page and measures |
| Load test, 2027-03-26 | Load script · tuning · cron service and documentation |
| Beta 2027-04-05, GA 2027-05-10 | Security review of identity, visibility and fetcher · switch on by default |

Hidden guest lists must ship before finalizing is available for Hidden and Anonymous polls.

## Main Risks

| Risk | Response |
|---|---|
| A field leaks to participants later | Strict output schema and marker tests across all viewers |
| Poll bookings drift from normal bookings | Parity test against `RegularBookingService` output |
| Many claims on one time queue on its lock | Nothing external inside the transaction. Raise the wait limit for a connection, and measure in the load test |
| Self-hosters have no scheduler | Work starts in-process and on page visits. Compose service and documentation for the rest |
| Slow or huge calendar files delay other requests | Global budget, batching and a limit of 4 checks per process |
| Guest names leak through an overlooked email or page | Test every attendee template and booking read with a hidden booking |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Second path that creates bookings, beside `RegularBookingService` | Claim and booking must commit together, and polls may have no event type | Bypass flags in the existing service would not make it atomic (research R2) |
| Bookings code calls polls when a booking is rescheduled | The link must move in the same transaction | A later update could be lost, leaving a wrong place count. The call is one repository method that takes the transaction |
| Own rate-limit table | The existing limiter does nothing without Unkey | FR-068 would not hold on most self-hosted instances (research R9) |
| Own network client | Existing helper allows private addresses when self-hosted | FR-056 to FR-061 would fail (research R11) |
| Raw SQL for locks and one partial index | Prisma has no API for either | Application checks alone allow overbooking |
