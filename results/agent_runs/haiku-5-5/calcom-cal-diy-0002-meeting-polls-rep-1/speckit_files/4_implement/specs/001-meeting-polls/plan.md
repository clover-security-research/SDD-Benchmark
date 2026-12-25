# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Meeting Polls lets a Cal.diy user propose several times for a group, share one link, and let anyone answer Yes / If need be / No without an account. The owner (or a co-organizer) then books the winning time as one ordinary Cal.diy booking. A second mode, sign-up sheets, lets participants claim capacity-limited slots, each claim creating a booking. Participants can pre-fill answers from a calendar link. Visibility modes, invitations, co-organizers, deadlines with auto-finalize, and an instance on/off switch and limits round out the feature.

Technical approach (details in [research.md](./research.md)): a new `packages/features/meeting-polls` vertical slice holds repositories, services, DTO mappers and the calendar check. Four new Prisma models plus claims and activity tables store the data (see [data-model.md](./data-model.md)). Finalize and claim reuse the existing booking path through a hidden per-poll event type, so calendar sync, video, webhooks and emails behave as usual. Sign-up capacity uses reserve-then-confirm inside short row-locked transactions. Visibility is enforced by server-side mappers per viewer role. The public API is tRPC (`publicViewer`) and the owner API is tRPC (`viewer`), following the repo's existing layering. Deadlines, auto-finalize and reminders run in one idempotent sweep behind the Tasker pattern.

## Technical Context

**Language/Version**: TypeScript (strict), Node per repo `engines`; Yarn 4.12.0 (`packageManager`)

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC v11 beta (`@trpc/server` 11.0.0-next-beta.222), Prisma 6.16.1 (`@prisma/client`), Zod 3.25.76, `@evyweb/ioctopus` 1.2.0 for DI, `ical.js` 1.5.0 (calendar parsing, already in `packages/lib` and `apps/web`), `ics` 2.37.0 (attachments), `qrcode` 1.5.1 (share QR code), `date-fns` 3.6.0. No new dependencies are proposed; `ipaddr.js` is only used by the existing SSRF guard, which this feature does not reuse (research.md section 7).

**Storage**: PostgreSQL via Prisma. New tables: `MeetingPoll`, `MeetingPollTime`, `MeetingPollParticipant`, `MeetingPollAnswer`, `MeetingPollClaim`, `MeetingPollActivity` (see data-model.md). Two `Feature` rows seeded by migration.

**Testing**: Vitest (`TZ=UTC vitest run`), integration tests with real Postgres (`*.integration-test.ts`, existing pattern), Playwright E2E (`PLAYWRIGHT_HEADLESS=1 yarn e2e`, gated by the `ready-for-e2e` label).

**Target Platform**: Web app (desktop and mobile browsers, participants on phones per SC-002), embeddable iframe through the existing embed snippet; server runs as the existing Next.js deployment, with Trigger.dev or the synchronous fallback for the sweep.

**Project Type**: Web application feature inside an existing monorepo (`apps/web` plus `packages/*`), not a new service.

**Performance Goals**: Claim requests p95 under 300 ms at the Westbrook launch profile of about 400 families in two minutes (FR-055, SC-006). Concurrent claim correctness under 1,000 simultaneous attempts (SC-005). Calendar check bounded by the 10 s and 5 MB limits (FR-028). Visibility and claim paths avoid O(n²) work: sorted sweeps for busy overlap and auto-finalize tie-breaks (performance-avoid-quadratic).

**Constraints**: Participants never receive other participants' data in Hidden and Anonymous polls, or any owner calendar data beyond proposed times (FR-038, FR-039, FR-041). Calendar links are never stored or logged (FR-026). Personal links and cookies are bearer credentials, stored only as hashes (research.md section 4). Outbound calendar fetch is allowed to reach the instance's own network (FR-029), which conflicts with the generic SSRF guard; this is a gated security review item. Feature is switchable per instance (FR-063). Participant limit 500 and open-poll limit 50 per user by default (FR-064).

**Scale/Scope**: Per instance, many polls. Per poll: 3 to 10 proposed times for group polls (FR-001); capacity 1 to 50 and up to 10 claims per participant for sign-up sheets (FR-011); up to 500 participants by default (FR-064). Spec size: 72 functional requirements, 10 user stories, 10 success criteria. Delivered as about 11 stacked PRs (research.md section 16).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The constitution file at `.specify/memory/constitution.md` is still the unfilled template. It has no ratified principles, so there are no constitutional gates to evaluate. The gates below are taken from the repo's own rules in `CLAUDE.md` and `agents/rules/`, which are the binding standards for this codebase.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Vertical slices; features stay free of tRPC (`architecture-vertical-slices`, `architecture-features-modules`) | PASS | Domain in `packages/features/meeting-polls`; tRPC routers in `packages/trpc`; hooks and views in `apps/web/modules`. |
| Repositories own data access; services own logic; DI via ioctopus (`data-repository-pattern`, `patterns-dependency-injection`) | PASS | Repository per model; services take dependencies through modules in `di/`. Containers expose getters. |
| DTOs at each boundary, Zod-validated; no Prisma types in responses (`data-dto-boundaries`) | PASS | Mappers per viewer role with Zod output schemas (data-model, contracts). |
| `select` over `include` in Prisma (`data-prefer-select-over-include`) | PASS (to enforce) | Every query in the plan uses explicit `select`. Reviewed in tasks. |
| `ErrorWithCode` in services, `TRPCError` only in routers (`quality-error-handling`) | PASS | Contracts list `TRPCError` only at the router boundary. |
| No `as any`; no barrel imports; `import type` for types (`CLAUDE.md`) | PASS (to enforce) | Enforced in code review and Biome. |
| No circular package dependencies (`architecture-circular-dependencies`) | PASS | `packages/features` imports `lib` and `prisma` only; `apps/web` and `trpc` depend on features. Calendar parser uses `ical.js` (in `lib`), not the ICS app. |
| Feature boundaries through public APIs (`architecture-feature-boundaries`) | PASS | Booking path used through its exported entry point; no reach into booking internals. |
| Feature flags seeded by migration (`data-prisma-feature-flags`) | PASS | Two flags, seeded enabled (FR-065). |
| Translations for all UI strings (`CLAUDE.md`) | PASS (to enforce) | All strings in `packages/i18n/locales/en/common.json`. |
| Credentials never exposed; `credential.key` never selected (`CLAUDE.md`) | PASS | Tokens stored as hashes; output schema excludes them. |
| Use `date-fns` or native `Date` where timezone is not needed; avoid Day.js in loops (`performance-dayjs-usage`) | PASS | Sweep and overlap math use native `Date` and `date-fns`. |
| Tests: 80%+ coverage for new code; `TZ=UTC` (`testing-coverage-requirements`, `testing-timezone`) | PASS (to enforce) | Test plan in research.md section 15 and quickstart. |
| Small PRs: under 500 lines and 10 code files each (`CLAUDE.md`, `quality-pr-creation`) | PASS with split | Delivered as about 11 stacked PRs (research.md section 16). Tasks step must split further where a PR exceeds the limit. |
| Schema changes need approval (`CLAUDE.md` "Ask first") | OPEN | The migration is proposed here and must be approved before the implementation step edits `schema.prisma`. |
| Permission checks in `page.tsx`, not `layout.tsx` (`CLAUDE.md`) | PASS | Owner editor and public page perform checks in `page.tsx`. |

**Result**: No violations that need justification in Complexity Tracking. One item is open: approval of the schema change. A second item, the security review of the calendar fetch path, is a gating task before beta (spec Risks; research.md section 7).

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file
├── research.md                   # Phase 0 decisions and alternatives
├── data-model.md                 # Phase 1 entities, fields, rules, transitions
├── quickstart.md                 # Phase 1 validation guide
├── contracts/
│   ├── viewer-trpc.md            # Owner and co-organizer procedures
│   └── public-poll-trpc.md       # Public and participant procedures
├── checklists/
│   └── requirements.md           # Spec quality checklist
└── tasks.md                      # Created by /speckit-tasks (not by this step)
```

### Source Code (repository root)

Structure follows the existing monorepo layout. Only new and changed paths are listed.

```text
packages/prisma/
├── schema.prisma                            # +6 models, +6 enums, relation fields on User, EventType, Booking (needs approval)
└── migrations/
    ├── <ts>_add_meeting_polls/migration.sql # tables, indexes, enums
    └── <ts>_seed_meeting_polls_feature/migration.sql  # Feature rows (enabled = true)

packages/features/flags/
└── config.ts                                # +"meeting-polls", +"meeting-polls-calendar-check" in AppFlags

packages/lib/
├── constants.ts                             # +"poll" in reserved usernames
└── meetingPolls/
    └── limits.ts                            # env-driven instance limits (defaults 50, 500)

packages/features/meeting-polls/
├── di/
│   ├── tokens.ts                            # MEETING_POLLS_DI_TOKENS
│   ├── MeetingPollRepository.module.ts      # and one module per repository and service
│   ├── MeetingPollService.module.ts
│   └── MeetingPollService.container.ts      # getter used by tRPC routers
├── repositories/
│   ├── PrismaMeetingPollRepository.ts
│   ├── PrismaMeetingPollParticipantRepository.ts
│   ├── PrismaMeetingPollClaimRepository.ts  # capacity reservation (FOR UPDATE) lives here
│   └── PrismaMeetingPollActivityRepository.ts
├── services/
│   ├── MeetingPollService.ts                # create, edit, duplicate, delete, actor resolution
│   ├── MeetingPollAnswerService.ts          # save answers, invited-only, limits
│   ├── MeetingPollFinalizeService.ts        # finalize through booking path
│   ├── MeetingPollClaimService.ts           # reserve-then-confirm, unclaim
│   ├── MeetingPollInviteService.ts          # paste and CSV parsing, invitations
│   ├── MeetingPollCalendarCheckService.ts   # uses lib/calendarCheck
│   ├── MeetingPollSweepService.ts           # deadlines, auto-finalize, reminders
│   └── MeetingPollEmailService.ts           # calls packages/emails templates
├── lib/
│   ├── dto/                                 # owner, participant, anonymous DTOs + Zod schemas
│   ├── visibility/                          # mappers per viewer role (only participant-facing source)
│   ├── calendarCheck/
│   │   ├── fetchCalendar.ts                 # https only, 10 s, 5 MB, redirects, no credentials
│   │   ├── parseBusyTimes.ts                # ical.js, recurrence expansion
│   │   └── overlap.ts                       # sorted sweep, O(n log n)
│   ├── tieBreak.ts                          # earliest time wins ties (FR-057)
│   ├── tokens.ts                            # generate and hash personal link tokens
│   └── csv.ts                               # CSV export (FR-070)
└── tests/                                   # unit tests next to each file, integration in *.integration-test.ts

packages/trpc/server/routers/viewer/meetingPolls/
├── _router.ts
├── create.handler.ts  update.handler.ts  get.handler.ts  ...   # one file per procedure
└── *.schema.ts

packages/trpc/server/routers/publicViewer/meetingPolls/
├── _router.ts
├── get.handler.ts  saveAnswers.handler.ts  calendarCheck.handler.ts
├── claim.handler.ts  unclaim.handler.ts  ...
└── *.schema.ts

apps/web/modules/meeting-polls/
├── hooks/                                   # tRPC hooks (use-meeting-poll, use-save-answers, ...)
├── views/
│   ├── meeting-poll-editor-view.tsx
│   ├── meeting-poll-owner-view.tsx          # grid, totals, finalize dialog, activity, export
│   ├── meeting-poll-participant-view.tsx    # answers, calendar check, claim sheet
│   └── meeting-poll-invite-dialog.tsx
└── components/                              # grid, time chip, claim button, QR share

apps/web/app/
├── (use-page-wrapper)/polls/new/page.tsx            # editor, create from event type via ?eventTypeId=
├── (use-page-wrapper)/polls/[pollUid]/page.tsx      # owner view, permission check in page.tsx
├── poll/[pollUid]/page.tsx                          # public and participant view (+ embed flag)
└── poll/[pollUid]/layout.tsx                        # no permission logic here

apps/web/app/api/ (only if the embed route needs an HTTP entry; otherwise none)

packages/emails/
└── meeting-polls/                           # templates: invitation, personal link, co-organizer, finalized (+ .ics), deadline reminder

packages/i18n/locales/en/common.json         # all new UI strings

packages/features/bookings/lib/              # touched: booking creation options for finalize and claim (no behavior change for other callers)
```

**Structure Decision**: One domain slice in `packages/features/meeting-polls` with repositories, services and DI modules; routers split by layer across `packages/trpc` (owner and public); React views in `apps/web/modules/meeting-polls` and routes in `apps/web/app`. This matches the existing `calendar-subscription` and `bookings` slices and the architecture rules. Touch points in shared code are limited to the booking creation options (research.md section 6), the flags config, reserved usernames, the schema and the i18n file.

## Delivery sequence

Split into stacked PRs in this order (research.md section 16). Each is a draft, under 500 changed lines and 10 code files, and each leaves the feature hidden behind the `meeting-polls` flag until the UI PR lands.

1. Schema, migrations, flags and reserved username.
2. Repositories, DTOs and visibility mappers with unit and integration tests.
3. Owner create, edit and share (group polls; US1).
4. Participant answers, personal links and remembered browsers (US2).
5. Finalize through the booking path (US3).
6. Invitations, co-organizers and activity log (US4, US7).
7. Sign-up sheets with reserve-then-confirm (US5).
8. Calendar check with the dedicated fetcher and the admin switch (US6). Gated on the security review.
9. Visibility modes in UI and mapper coverage (US8).
10. Deadlines, auto-finalize, reminders and the sweep (US9).
11. Discoverability, embed, CSV export, duplicate (US10, FR-061, FR-070, FR-071).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No Constitution Check violations. The following choices are deliberate departures from the simplest option and are recorded here for review.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Reserve-then-confirm for sign-up claims (`PENDING` state) | Capacity must hold under concurrent claims (FR-051) and the booking path is too slow to run under a row lock (FR-055) | A lock held across the booking call makes p95 unachievable at launch load and risks deadlocks; a unique key cannot express capacity above 1 |
| One hidden event type per poll | The booking path needs an event type, and finalize and claim must bypass the source event type's availability and confirmation rules (FR-045, FR-048, FR-053) | Reusing the source event type would apply its availability and price rules to bookings the spec says must ignore them; writing `Booking` rows directly would skip calendar, video and webhook behavior (FR-044) |
| Separate `MeetingPollClaim` table instead of answer rows with booking ids | Keeps two state machines (answers and claims) apart, and gives capacity counts a simple indexed query | Mixing them would make group-poll queries carry sign-up fields |
| Calendar fetcher separate from the generic SSRF guard | FR-029 requires reading internal-network calendars, which the generic guard blocks by design | Relaxing the shared guard would weaken every other caller (logos, webhooks); the narrower fetcher limits the exception to one path |
| Hashed personal-link tokens with revocation | Personal links are bearer credentials that must be revocable (spec Risks) | Raw tokens leak working credentials from a database read; signed tokens cannot be revoked per row |

## Open items for the next steps

- **Schema approval** (CLAUDE.md "Ask first"): required before the first migration.
- **Security review of the calendar fetch path** (spec Risks): required before the calendar check PR merges to a beta branch.
- **Verify in implementation** (research.md): the booking path's options for finalize and claim (section 6); ical.js recurrence on the sample provider feeds (section 7); existing username `poll` (section 11); embed route (section 12); hidden event type filtering (data-model Relations).
