# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

An organizer proposes times, people answer without an account, and the organizer books the winner. On a sign-up sheet, each person claims a time as their own booking.

The feature is a new vertical slice, `packages/features/polls`, with its own tRPC router and pages. Four choices carry most of the design:

1. **Bookings use the existing booking service.** A server-only context replaces the event type's rules with the poll's. Public requests cannot supply it.
2. **The booking and the claim (or finalized status) are written in one transaction** under row locks. Calendar, video and emails for claims follow from the scheduled job.
3. **The server decides who is asking, then builds only that viewer's data.** Typing an address never gives access to an existing row.
4. **Calendar links get their own fetcher**, which checks the address actually connected to, on every redirect.

Reasons and rejected options: [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22

**Primary Dependencies**: Next.js 16 (App Router pages, tRPC under `pages/api`), React 18, tRPC 11 beta, Prisma 6.16, Zod 3, `@evyweb/ioctopus` for dependency injection, `ical.js`, `ics`, `ipaddr.js`, `qrcode`. **No new packages.** `packages/features/polls` uses `ical.js` and `ipaddr.js` through helpers in `packages/lib`, which already declares them.

**Storage**: PostgreSQL through Prisma. Twelve new tables, one new column on `Booking`. Raw SQL only for row locks, one advisory lock and the rate-limit upsert, inside repositories.

**Testing**: Vitest (unit, and integration against PostgreSQL), Playwright (end to end), one load script

**Target Platform**: Self-hosted Node server or Docker, and Vercel. Nothing may rely on work continuing after a response.

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: 95% of claims answered in under 300 ms with 400 claims in two minutes (SC-005); calendar check within 10 seconds

**Constraints**: No place given out twice; privacy enforced in delivered data; limits must work without Unkey or Redis; existing bookings must behave as before; one scheduled job, already required today

**Scale/Scope**: Up to 500 participants and 50 or 100 times per poll, 50 open polls per user; 5 routes, 7 email types, 78 functional requirements

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: checked before Phase 0 and again after Phase 1.*

`.specify/memory/constitution.md` is still the unfilled template and sets no gates. The gates below come from the repository's rules (`CLAUDE.md`, `agents/rules/`).

| Gate | Before | After design | Notes |
|------|--------|--------------|-------|
| Vertical slice; no `features → trpc` or `lib → features` imports | Pass | Pass | Hooks and UI live in `apps/web/modules/polls` |
| Prisma only in repositories; `select`, no `include` | Pass | Pass | Services receive a transaction only to hand it to repositories |
| Data objects at boundaries, no database types in the UI | Pass | Pass | `packages/lib/dto/PollDto.ts`; separate type per viewer |
| Dependency injection by `moduleLoader` | Pass | Pass | |
| `ErrorWithCode` in services | Pass | Pass | |
| Permission checks in `page.tsx`, and in every procedure | Pass | Pass | |
| No breaking API or webhook change | Pass | Pass | Webhooks gain one optional field |
| No O(n²) work | Pass | Pass | Answers grouped with maps; busy times by sorted sweep |
| 80% coverage of new code | Pass | Pass | |
| UI strings translated; no `as any`; no credentials exposed | Pass | Pass | |
| Pull requests under 500 lines and 10 code files | At risk | Pass | Split as in [Delivery](#delivery) |
| **Ask first**: schema changes, several packages | Open | **Open** | No one was available. Needs approval in the review of PR 1 |

No gate fails. Deviations are listed under [Complexity Tracking](#complexity-tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── spec.md
├── plan.md                        # This file
├── research.md                    # Findings, decisions, risks
├── data-model.md
├── quickstart.md                  # Validation guide
├── contracts/
│   ├── trpc-api.md                # Procedures, viewers, data per viewer
│   ├── booking-integration.md     # Changes to existing booking code
│   ├── calendar-check.md
│   └── pages-and-emails.md
├── checklists/requirements.md
└── tasks.md                       # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/features/polls/
├── di/                            # tokens, modules, containers
├── repositories/                  # PrismaPoll…Repository.ts; the only Prisma and SQL
├── services/
│   ├── PollService.ts             # create, edit, close, duplicate, delete
│   ├── PollAccessService.ts       # resolves the viewer; every procedure starts here
│   ├── PollRecognitionService.ts  # browser cookie, personal links
│   ├── PollConfirmationService.ts # codes and held answers
│   ├── PollParticipantService.ts  # rows, answers, comments, roles
│   ├── PollInvitationService.ts
│   ├── PollBookingService.ts      # the only builder of the trusted booking context
│   ├── PollFinalizeService.ts     # manual and automatic
│   ├── PollClaimService.ts
│   ├── PollClaimFollowUpService.ts
│   ├── PollConflictService.ts
│   ├── PollBookingAuditService.ts
│   ├── PollRateLimitService.ts
│   ├── PollSettingsService.ts
│   └── PollScheduledWorkService.ts
├── calendar-check/                # address policy, fetcher, reader, service
├── lib/                           # pure: projection, poll state, winner, csv, invite parser
└── scripts/claim-load.ts

packages/lib/dto/PollDto.ts
packages/lib/ical/                 # ical.js wrapper for the reader
packages/trpc/server/routers/viewer/polls/     # _router.ts, *.schema.ts, *.handler.ts
packages/trpc/server/middlewares/sameOriginMiddleware.ts
packages/emails/{templates,src/templates}/     # seven poll emails
packages/prisma/{schema.prisma,migrations/}
packages/i18n/locales/en/common.json

apps/web/
├── app/(booking-page-wrapper)/poll/[uid]/{page.tsx,embed/page.tsx}
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/{page.tsx,new/page.tsx}
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
├── modules/polls/{views,components,hooks}/
├── pages/api/trpc/polls/[trpc].ts
└── playwright/poll-*.e2e.ts
```

**Changed existing code**: booking files listed in [booking-integration.md](./contracts/booking-integration.md); `packages/features/flags/config.ts`; `packages/features/tasker/api/cron.ts`; `packages/trpc/react/shared.ts` and `viewer/_router.tsx`; `apps/web/next.config.ts` (headers); the public profile page and its data loader; Bookings, event type and admin navigation; API v2 booking output.

**Structure Decision**: The business logic is one slice in `packages/features/polls`, following the repository's service, repository and `di` layout. tRPC handlers only parse input, resolve the viewer and call a service. All tRPC-dependent UI is in `apps/web/modules/polls`.

## Requirement Coverage

| Requirements | Where |
|--------------|-------|
| FR-001–009 Creating and managing | `PollService`, week view from `features/calendars/weeklyview`, `lib/csv` |
| FR-010–016 Access | `PollAccessService`, strict schemas, `sameOriginMiddleware` |
| FR-017–028 Recognition | `PollRecognitionService`, `PollConfirmationService`; R6, R7 |
| FR-029–037 Privacy | `lib/projection`, `PollConflictService`; R7 |
| FR-038–043 Inviting, email, limits | `PollInvitationService`, emails, `PollRateLimitService`; R9, R15 |
| FR-044–052 Finalizing | `lib/pollState`, `PollFinalizeService`, `PollBookingService`; R1, R2, R11 |
| FR-053–057 Sheets | `PollClaimService`, `PollClaimFollowUpService`; R2–R4 |
| FR-058–066 Calendar check | `calendar-check/`; R10 |
| FR-067–071 Discovery, embed, webhooks | Pages contract, booking contract; R13 |
| FR-072–077 Administration, history, measurement | `PollSettingsService`, `PollBookingAuditService`, `PollActivity`, `PollMetric`; R12, R16 |
| FR-078 Translation, accessibility | Pages contract; keyboard and screen-reader checks in Playwright |

## Delivery

Each step is one or more pull requests within the size limits. The `meeting-polls` flag is seeded **disabled** at first. The last step enables it by migration, so unfinished work is never visible on an instance that follows `main`.

| Step | Content | Depends on |
|------|---------|------------|
| 1 | Schema, migration, flag, settings, tokens | – |
| 2 | Booking core: idempotency key, transaction guard, trusted context, reschedule link transfer | 1 |
| 3 | Access, recognition, codes, rate limits, same-origin check, projection | 1 |
| 4 | Create, view, answer, return (US1, US2): API, emails, then UI | 3 |
| 5 | `attendeesHidden` on every surface, including API v2 | 2 |
| 6 | Finalize and scheduled work (US3) | 2, 4, 5 |
| 7 | Claims API, follow-up, **load test**, then sheet UI (US4) | 2, 4, 6 |
| 8 | Co-organizers (US5), invitations and privacy settings (US6) | 4, 6 |
| 9 | Calendar check (US7): address policy and fetcher, reader, then UI | 4 |
| 10 | Booking page, embed (US8); admin page, measurement (US9) | 4 |
| 11 | Access test matrix, end-to-end tests, setup notes, enable the flag | All |

Steps 2 and 5 change code that every booking uses. They ship without visible effect and are reviewed with the unmodified booking tests passing. Hidden and Anonymous polls stay unavailable until step 5 is complete.

**Tests that decide release**

- Every procedure × every viewer, including rows, times and claims of another poll (SC-008)
- Delivered data × visibility × surface against the view table (SC-007)
- Simultaneous claims, finalizing, limits and saves against PostgreSQL (SC-006)
- Every address class, directly and by redirect, with proof that no connection was made (SC-009)
- One test per surface that could expose attendees (FR-052)

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Transaction guard passed into the booking service | The booking and its claim must commit together (FR-049, FR-054, FR-055) | Booking first and claiming second leaves orphans after a crash and can double-book |
| Raw SQL for row locks, in repositories | Prisma has no row-lock API | Serializable transactions fail and retry in bulk when a sheet opens |
| A second rate limiter | The existing one does nothing without an external service | FR-043 would not hold on self-hosted installs, which are the design partners |
| A second calendar reader | Different rules on addresses, limits and free events, and open to people without accounts | Changing the ICS Feed app is out of scope and would change its users' availability |
| `Booking.attendeesHidden` on a central table | Later emails are built from the booking alone, even after the poll is deleted | Looking up the poll fails once it is gone; seats change other booking behaviour |
| Twelve tables | Links, codes, recognitions and claims have different lifetimes and must be revocable one by one | Fewer tables with JSON would lose the unique constraints that prevent duplicates |
