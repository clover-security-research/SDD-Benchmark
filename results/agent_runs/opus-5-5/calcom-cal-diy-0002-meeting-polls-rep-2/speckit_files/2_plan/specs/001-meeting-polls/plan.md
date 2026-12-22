# Implementation Plan: Meeting Polls — find a time with a group

**Branch**: `001-meeting-polls` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Meeting Polls lets a Cal.diy user propose up to 10 times, share an unguessable `/poll/<uid>` link and collect Yes / If need be / No answers from people without accounts. The poll then becomes a normal booking: the organizer finalizes a group poll, or participants claim places on a sign-up sheet. Co-organizers without accounts can manage polls. Participants can pre-fill answers from a calendar link.

**Technical approach**:
- **Feature slice**: a new `packages/features/polls` slice (repositories, services and DI modules, pure helpers).
- **API**: a non-public-cached `viewer.polls` tRPC namespace whose `pollActorMiddleware` resolves owner, co-organizer, participant or visitor from the session and an HttpOnly per-poll cookie.
- **Visibility**: enforced by **server-side projection** into strict Zod DTOs. The organizer's "View as participant" toggle reuses the same pure projection on the client.
- **Bookings**: created through the existing `RegularBookingService` with a narrow, server-only `internalOverrides` (force accepted, skip payment, title/description/length) plus the existing `skipAvailabilityCheck`. Cancellations go through `BookingCancelService`.
- **Exactly-once guarantees**: a compare-and-set status transition for finalize, and row locks with a two-phase reservation for sign-up claims.
- **Calendar check**: a new `strictPublicFetch` (DNS-pinned, per-hop redirect checks, 10 s / 5 MB caps, admin allow-list) and an ICS parser extracted from the ICS Feed app.
- **Deadlines**: auto-finalize and reminders run as `scheduledAt` tasker jobs.
- **Rollout**: instance settings live in a single-row `MeetingPollSettings` table, behind the `meeting-polls` flag (on by default).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict) on Node.js 22

**Primary Dependencies**: Next.js 16 (App Router plus `pages/api` for tRPC), tRPC 11, Prisma 6.16 (PostgreSQL), Zod 3.25, React / Tailwind / `@calcom/ui`, `@evyweb/ioctopus` DI, `ical.js` 1.5 (already in `packages/lib`), `ipaddr.js` 2.3 (already in `packages/lib`), `qrcode` 1.5 (already in `apps/web`). **No new dependencies.**

**Storage**: PostgreSQL via Prisma. Nine new models, one enum value added to `CreationSource` and two seed migrations ([data-model.md](./data-model.md)).

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), Prisma-backed integration tests (`*.integration-test.ts`) for concurrency, Playwright E2E for the P1 journeys (run with the `ready-for-e2e` label), and a k6 load test for SC-005.

**Target Platform**: Self-hosted and hosted Cal.diy web app (Linux server, modern browsers on desktop and mobile), plus third-party embeds.

**Project Type**: Web application inside the existing Yarn/Turbo monorepo.

**Performance Goals**:
- SC-005: claim p95 < 300 ms at about 400 claims in 2 minutes (scope in research R9).
- FR-028: changes are visible to other viewers within 10 s (`refetchInterval` 10 s, no shared cache).
- `polls.view` p95 < 200 ms without owner conflicts and < 1 s with them (owner calendars memoised 60 s).

**Constraints**:
- Visibility is enforced on the server (SC-006), and personal tokens are never in DTOs (FR-017).
- Outbound fetch: public addresses only unless allow-listed, 10 s / 5 MB / 5 redirects (FR-046).
- Rate limits are enforced even when Unkey is not configured, through a database email guard (R10).
- Each PR must stay under 500 lines and 10 code files (CLAUDE.md).

**Scale/Scope**: Up to 50 open polls per user and 500 participants per poll by default, 10 times per poll, 50 places per time. Seven user stories, 57 FRs. About 15 new screens or dialogs and 7 email templates.

No **NEEDS CLARIFICATION** items remain. All are resolved in [research.md](./research.md) (R1–R20).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and has no ratified principles. **Decision**: the repository's binding engineering rules (`CLAUDE.md` and `agents/rules/*.md`) serve as the constitution for this gate. Each row lists the governing rule and how the design complies.

| # | Gate (source) | Status (pre-research) | Status (post-design) | How the design complies |
|---|---|---|---|---|
| G1 | Vertical slices, features vs web modules (`architecture-vertical-slices`, `architecture-features-modules`) | PASS | PASS | Domain code is in `packages/features/polls`. tRPC hooks and UI are in `apps/web/modules/polls`. `packages/features` never imports `@calcom/trpc`. |
| G2 | No circular dependencies (`architecture-circular-dependencies`) | PASS | PASS | `strictPublicFetch` and `parseIcsBusyTimes` live in `packages/lib` and are domain-agnostic, importing nothing above lib. The features package uses lib, bookings, calendars and tasker; trpc uses features. |
| G3 | Repository pattern, no business logic in repos, `select` only (`data-repository-pattern`, `data-repository-methods`, `data-prefer-select-over-include`) | PASS | PASS | Prisma appears only in `packages/features/polls/repositories/*Repository.ts`. Default selects omit `tokenHash` and `tokenEncrypted`. Rules live in services or `lib/`. |
| G4 | DTOs at boundaries, validated with Zod, no Prisma enums in DTOs (`data-dto-boundaries`) | PASS | PASS | `packages/lib/dto/poll/*` uses `.strict()` schemas with string-literal unions ([poll-view-dto.md](./contracts/poll-view-dto.md)). |
| G5 | DI with moduleLoader (`patterns-dependency-injection`) | PASS | PASS | `packages/features/polls/di/` holds tokens, modules and containers, with tokens merged into `packages/features/di/tokens.ts`. |
| G6 | Push conditionals to entry points (`patterns-factory-pattern`) | PASS | PASS | Group and sign-up behaviour are split into `PollFinalizeService` and `PollClaimService`. Role decisions happen once in `pollActorMiddleware`. |
| G7 | Errors: `ErrorWithCode` outside tRPC (`quality-error-handling`) | PASS | PASS | New `ErrorCode` members are mapped in [trpc-polls-router.md](./contracts/trpc-polls-router.md). |
| G8 | No O(n²) (`performance-avoid-quadratic`) | PASS | PASS | Overlap uses sort and binary search. Totals and projection use Maps keyed by `timeId` and `participantId`. Bookings-list poll titles are batched in one query. |
| G9 | Day.js only where timezone matters (`performance-dayjs-usage`) | PASS | PASS | Server math uses native `Date` and `date-fns`. Day.js is used only in UI time-zone display, as the booker already does. |
| G10 | No breaking API changes (`api-no-breaking-changes`) | PASS | PASS | Only additive changes: optional `internalOverrides`, a new `CreationSource` value, `metadata` added to the cancel webhook payload, optional audit `pollUid`. No API v1/v2 changes, since API v2 is out of scope per the spec. |
| G11 | Security: never expose secrets, never `as any`, plain-text rendering | PASS | PASS | Tokens are hashed or encrypted and never in DTOs. Calendar URLs are never stored or logged. Outbound fetch is strict. User text is rendered as text (FR-044). CSV export guards against formula injection. |
| G12 | i18n for all strings (CLAUDE.md) | PASS | PASS | All UI and email strings are keys in `packages/i18n/locales/en/common.json`, including "If need be". |
| G13 | Permission checks in `page.tsx`, not layouts (CLAUDE.md) | PASS | PASS | Flag, session and owner checks are in each `page.tsx`. |
| G14 | Tests ≥ 80% of new code (`testing-coverage-requirements`) | PASS | PASS | Unit tests for every service and pure helper. Integration tests for the claim and finalize concurrency. E2E for P1 stories ([quickstart.md](./quickstart.md)). |
| G15 | PR size < 500 lines and < 10 files (CLAUDE.md) | **CONDITIONAL** | PASS (by slicing) | The feature as a whole is far larger, so it ships as the dependency-ordered stack in *Delivery slices*, with each slice behind the flag. |
| G16 | "Ask first": schema changes, multi-package changes, new deps (CLAUDE.md) | **CONDITIONAL** | **CONDITIONAL** | No new dependencies. A schema change and multi-package edits are unavoidable. Nobody was available to ask, so they are isolated in slice 1 (schema) and slice 4 (booking overrides) for explicit maintainer sign-off before later slices merge. Recorded in Complexity Tracking. |

**Gate result**: PASS with two recorded conditions (G15, G16). There are no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-polls-router.md
│   ├── poll-view-dto.md
│   ├── http-routes-and-pages.md
│   └── emails-and-tasks.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + Poll, PollTime, PollParticipant, PollAnswer, PollClaim,
│                                                  #   PollComment, PollIdentityConfirmation, PollActivity,
│                                                  #   MeetingPollSettings; CreationSource.POLL; back-relations
└── migrations/
    ├── <ts>_add_meeting_polls/migration.sql
    └── <ts>_seed_meeting_polls_feature/migration.sql

packages/lib/
├── strictPublicFetch.ts (+ .test.ts)              # R11 DNS-pinned, per-hop checked fetch
├── ics/parseIcsBusyTimes.ts (+ .test.ts)          # R12 pure ICS → busy intervals
├── dto/poll/                                      # Zod DTOs: PollViewDto, PollListItemDto,
│                                                  #   PollActivityEntryDto, MeetingPollSettingsDto
└── errorCodes.ts                                  # + Poll* error codes

packages/features/polls/
├── repositories/
│   ├── PollRepository.ts
│   ├── PollParticipantRepository.ts
│   ├── PollAnswerRepository.ts
│   ├── PollClaimRepository.ts                     # FOR UPDATE reserve (R9)
│   ├── PollCommentRepository.ts
│   ├── PollActivityRepository.ts
│   ├── PollIdentityConfirmationRepository.ts
│   └── MeetingPollSettingsRepository.ts
├── services/
│   ├── PollService.ts                             # create/update/close/reopen/duplicate/delete, limits, tasks
│   ├── PollViewService.ts                         # actor → DTO (R5)
│   ├── PollParticipationService.ts                # save answers, identity, confirm, comments, roles, rows
│   ├── PollInviteService.ts                       # FR-008 parsing + invites
│   ├── PollFinalizeService.ts                     # CAS finalize, auto-finalize (R8)
│   ├── PollClaimService.ts                        # claim/unclaim (R9)
│   ├── PollBookingService.ts                      # RegularBookingService / BookingCancelService + audit (R7, R14)
│   ├── PollConflictService.ts                     # owner conflicts + availability (R13)
│   ├── PollCalendarCheckService.ts                # strictPublicFetch + parse / connected calendars (R11, R12)
│   ├── PollEmailThrottle.ts                       # DB email guard (R10)
│   └── PollExportService.ts                       # CSV
├── lib/
│   ├── projection.ts                              # pure, shared with client (R5)
│   ├── winner.ts  overlap.ts  normalizeEmail.ts  parseInviteLines.ts  csv.ts  pollToken.ts
│   └── *.test.ts
├── tasks/
│   ├── pollDeadline.ts                            # registered in packages/features/tasker/tasks/index.ts
│   └── pollDeadlineReminder.ts
├── di/  tokens.ts, *.module.ts, *.container.ts
└── types/PollActor.ts

packages/features/bookings/lib/
├── dto/types.d.ts                                 # + InternalBookingOverrides on CreateBookingMeta
├── service/RegularBookingService.ts               # honour overrides at 3 points (R7)
└── handleCancelBooking.ts                         # + metadata in cancel webhook payload (R14)

packages/features/booking-audit/lib/dto/types.ts   # + optional pollUid in BookingAuditContextSchema
packages/features/flags/config.ts                  # + "meeting-polls"
packages/features/tasker/{tasker.ts,tasks/index.ts}# + pollDeadline, pollDeadlineReminder
packages/app-store/ics-feedcalendar/lib/CalendarService.ts  # delegate to parseIcsBusyTimes

packages/trpc/
├── server/routers/viewer/_router.tsx              # + polls
├── server/routers/viewer/polls/
│   ├── _router.tsx
│   ├── middleware/{pollsFeatureGate,pollActorMiddleware}.ts
│   ├── <procedure>.schema.ts / <procedure>.handler.ts   # per contracts/trpc-polls-router.md
│   └── admin/{getSettings,updateSettings}.*
└── react/shared.ts                                # + "polls" in ENDPOINTS

packages/emails/
├── templates/poll-*.ts                            # 7 BaseEmail subclasses
├── src/templates/Poll*.tsx (+ index.ts exports)
└── poll-email-service.ts

packages/i18n/locales/en/common.json               # all new strings

apps/web/
├── pages/api/trpc/polls/[trpc].ts
├── app/(booking-page-wrapper)/poll/[uid]/
│   ├── page.tsx  embed/page.tsx  confirm/page.tsx
│   └── access/route.ts
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/
│   ├── page.tsx  new/page.tsx  [uid]/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/meeting-polls/page.tsx
├── modules/polls/
│   ├── views/        poll-list-view.tsx, poll-editor-view.tsx, poll-public-view.tsx, poll-confirm-view.tsx
│   ├── components/   TimePickerWeek, PollGrid, AnswerRow, SignupTimes, ManagementPanel, FinalizeDialog,
│   │                 InviteDialog, CalendarCheckDialog, ShareDialog (QR), ActivityLog, CommentsPanel
│   ├── hooks/        usePollView.ts (tRPC, 10 s refetch), usePollMutations.ts
│   └── admin/        meeting-polls-settings-view.tsx
├── modules/bookings/hooks/useBookingStatusTab.ts  # + Polls tab
├── modules/bookings/components/BookingListItem.tsx# "From poll" link
├── modules/booking-audit/components/BookingHistory.tsx # "via poll"
├── modules/event-types/…                          # "Create poll from this event type" menu item
├── modules/users/views/users-public-view.tsx      # "Vote on a time →"
├── server/lib/[user]/getServerSideProps.ts        # load poll links; skip single-type redirect when a link exists
└── playwright/polls/*.e2e.ts                      # P1 journeys
```

**Structure decision**: follow the existing monorepo layout. Domain logic is a new vertical slice in `packages/features/polls`. Domain-agnostic utilities go in `packages/lib`. The API is a new `viewer.polls` tRPC namespace. Routes, views and tRPC hooks live in `apps/web`. Existing packages receive only small, additive integration edits (bookings, booking-audit, flags, tasker, ICS feed, emails, i18n).

## Key design decisions (details in research.md)

1. **Identity**: a 32-byte token per participant, stored as a SHA-256 hash (lookup) plus an encrypted copy (re-sending emails only). It lives in an HttpOnly cookie `cal_poll_<uid>` for 180 days, SameSite=None;Secure on https so embeds work. The personal-link landing route sets the cookie and 303-redirects to a clean URL (R3, R6).
2. **Returning email on a new device**: there is no takeover. A one-time confirmation link is emailed, and its GET only renders a "Confirm it's me" button, so link scanners can't consume it. The submitted answers are held server-side for 24 h. A verified signed-in email match skips the step (R4).
3. **Visibility** is a server projection into strict DTOs, and organizers' preview uses the same pure function client-side (R5).
4. **Bookings** go through the real pipeline with server-only overrides. Without a source event type, the owner's dynamic default event is used. Poll reference: `metadata.pollUid`, `CreationSource.POLL`, and the audit context `pollUid` (R7, R14).
5. **Concurrency**: finalize uses a status CAS (`OPEN → FINALIZING`) with stale recovery. Claims use `FOR UPDATE` on time and then participant, with a RESERVED → CONFIRMED two-phase flow. Cancelled bookings stop counting through a join, with no hook into cancellation (R8, R9).
6. **Calendar check**: a stricter fetcher than the instance's webhook SSRF guard, because anonymous visitors can reach it. It is DNS-pinned, re-checks every redirect hop and uses an admin allow-list (R11).
7. **Abuse**: Unkey limits follow the instance convention, plus a database email guard (one per address per poll per 10 minutes, 100 per poll per hour) that works on self-hosted instances without Unkey (R10).
8. **Deadlines**: tasker jobs with `scheduledAt` and `referenceUid`. Answer-closing is enforced by time checks, not by the job (R15).
9. **Public page link**: opt-in, never for Hidden or invite-only polls. A single-event-type user isn't auto-redirected when a poll link exists (R17).

## Delivery slices (PR stack, each < 500 lines and < 10 code files, all behind `meeting-polls`)

| # | Slice | Depends on | Stories |
|---|---|---|---|
| 1 | Prisma models, enums, migrations, flag seed, `AppFlags` entry **(maintainer sign-off: schema)** | — | all |
| 2 | `packages/lib`: `strictPublicFetch` + tests | — | US6 |
| 3 | `packages/lib`: `parseIcsBusyTimes` + ICS feed refactor + tests | — | US6 |
| 4 | Bookings: `internalOverrides`, cancel-payload `metadata`, audit-context `pollUid` **(maintainer sign-off: booking pipeline)** | — | US3, US4 |
| 5 | Polls repositories + DI + `MeetingPollSettingsRepository` | 1 | all |
| 6 | Pure helpers (projection, winner, overlap, CSV, invite parsing, token) + DTO schemas + tests | 1 | all |
| 7 | `PollService` + `PollViewService` + `PollConflictService` + tests | 5, 6 | US1, US7 |
| 8 | `PollParticipationService` + `PollEmailThrottle` + `PollInviteService` + emails (personal link, confirmation, invitation, co-organizer) | 7 | US2, US5 |
| 9 | `PollBookingService` + `PollFinalizeService` + deadline tasks + emails (finalized, no-winner, reminder) | 4, 7 | US3 |
| 10 | `PollClaimService` + integration concurrency tests | 4, 7 | US4 |
| 11 | `PollCalendarCheckService` + `PollExportService` | 2, 3, 7 | US6, FR-006 |
| 12 | tRPC `viewer.polls` router, middleware, owner and admin procedures | 7 | US1, US8 |
| 13 | tRPC participant and organizer procedures | 8–12 | US2–US7 |
| 14 | Web: Bookings → Polls list, editor, share/QR, event-type entry point | 12 | US1 |
| 15 | Web: `/poll/[uid]` page, embed, access route, confirm page, grid and answering | 13 | US2, US7 |
| 16 | Web: management panel (finalize, invite, rows, roles, activity, view-as-participant) | 15 | US3, US5, US7 |
| 17 | Web: sign-up UI, calendar-check dialog | 15 | US4, US6 |
| 18 | Web: admin settings page, public-page link, bookings "From poll", history "via poll"; E2E | 12–17 | US7, US8 |

MVP = slices 1, 4–9, 12–16 (US1–US3). The remaining slices add P2 and P3 functionality.

## Risks

| Risk | Mitigation |
|---|---|
| Booking-pipeline edits regress normal bookings | Overrides are optional and server-only, with tests asserting that defaults are unchanged. Slice 4 is reviewed alone. |
| External calendar latency breaks SC-005 if measured end to end | The SC-005 scope is documented (R9). Reservation is fast and correct regardless. |
| Tasker cron not running on some self-hosted instances | Answer-closing doesn't depend on it. Admin docs note the cron requirement for auto-finalize and reminders. |
| Guest names lost for extra finalize attendees (`responses.guests` is emails only) | Recorded limitation (R7). Names are kept in poll activity. |
| Third-party cookie blocking in embeds | The personal link and email confirmation always work (spec Assumptions). |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| G16: Prisma schema change without prior "ask first" approval | The feature needs persistent polls, participants, answers, claims, comments, confirmations, activity and instance settings | Nothing existing can hold them: JSON on `Booking` or `Deployment` can't enforce uniqueness (FR-012) or concurrency limits (FR-040). Isolated in slice 1 for explicit sign-off. |
| G16: Edits across many packages (bookings, booking-audit, tasker, flags, ICS feed, emails, trpc, web) | FR-033/039/054 require real bookings, audit and webhooks. FR-036/037 require scheduled jobs. FR-045 requires ICS parsing. | A forked booking pipeline or copied ICS parser would duplicate critical code and drift (R7, R12) |
| G15: Feature total far exceeds 500 lines / 10 files | 57 FRs across 7 stories | Delivered as 18 slices of compliant size behind a flag. A single PR is not allowed. |
| Second outbound-URL guard (`strictPublicFetch`) next to `ssrfProtection.ts` | The calendar check is reachable anonymously and must refuse private addresses on self-hosted instances, re-check redirects and pin DNS | Tightening `validateUrlForSSRF` globally would break self-hosted webhooks to internal hosts, which admins configure on purpose |
| Two-phase claim (RESERVED → CONFIRMED) instead of one transaction | Booking creation calls external calendar and video providers and can't hold row locks | A single transaction would hold locks across network I/O and collapse under the launch rush |
| SC-005 measured without external calendar providers | Provider latency is outside the instance's control | Measuring end to end would make the criterion depend on Google/Microsoft latency, not on our design |
