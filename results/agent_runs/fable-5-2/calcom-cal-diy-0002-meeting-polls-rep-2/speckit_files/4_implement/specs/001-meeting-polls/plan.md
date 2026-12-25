# Implementation Plan: Meeting Polls — find a time with a group

**Branch**: `001-meeting-polls` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Signed-in users create polls (group polls or sign-up sheets) under Bookings → Polls.
Anyone with a poll's unguessable link answers without an account; organizers book the
winning time, and sign-up participants claim a time as their own booking.

Technical approach, with the reasoning in [research.md](./research.md):

- **A new vertical slice** `packages/features/polls` (repositories, services, pure
  libraries, DI modules), a tRPC sub-router `viewer.polls`, pages and views in
  `apps/web`, seven new Prisma tables and one feature flag. No new npm dependency.
- **Bookings** are written by a `PollBookingService` in the same database transaction
  as the finalize or the claim (accepted, no event type attached, poll title and
  details), and the existing post-acceptance pipeline `handleConfirmation` then does
  calendar, conferencing, emails and webhooks. This gives "exactly one booking",
  "claim and booking succeed or fail together" and the 300 ms claim target, which the
  public booking service cannot (R1, R2, R3).
- **Identity** is decided in one function for every request: owner by session,
  participant or co-organizer by a signed, versioned, HttpOnly cookie obtained by
  creating a row or by opening an emailed personal link. Typing an email address never
  grants access to an existing row (R6, R7, R8).
- **Personal links** carry their secret in the URL fragment and are exchanged by
  `POST`, so the secret never reaches server logs; they are derived with HMAC, so
  nothing secret is stored and a link can be re-sent without being rotated (R6).
- **Per-viewer payloads** come from one pure function with a strict output schema per
  role, so visibility is enforced on what is delivered (R9).
- **Calendar check** uses a new fetcher that only reaches public addresses or
  admin-allowed hosts, pins the checked address for the connection, re-checks each
  redirect, bounds time, size and parsing, and returns only Yes/No or a fixed reason
  code (R11).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22, React 18.2

**Primary Dependencies**: Next.js 16 (App Router pages; tRPC served from the Pages API), tRPC, Prisma 6.16, Zod 3.25, next-auth, `@evyweb/ioctopus` (DI), `@calcom/ui`, Tailwind CSS, `ical.js`, `ipaddr.js`, `qrcode`, `cookie` (all already in the repository)

**Storage**: PostgreSQL through Prisma. New tables `Poll`, `PollTimeOption`, `PollParticipant`, `PollAnswer`, `PollClaim`, `PollActivity`, `PollSettings`; one new `Feature` row; one new `BookingAuditSource` value. See [data-model.md](./data-model.md)

**Testing**: Vitest unit tests beside sources, `*.integration-test.ts` against a real database (`VITEST_MODE=integration`), Playwright E2E in `apps/web/playwright` including the embed suite

**Target Platform**: Self-hosted Cal.diy web application (Node server or serverless), modern desktop and mobile browsers

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` plus shared packages)

**Performance Goals**: 95% of sign-up claims answered in under 300 ms under 400 claims in two minutes (SC-005); poll page payload for 500 participants × 30 times built in linear time

**Constraints**: capacity and single-finalize invariants hold under concurrent requests; nothing a viewer may not see is delivered to them; personal-link secrets never in logs; calendar check never contacts non-public destinations unless allow-listed, 10 s / 5 MB / 3 redirects; no new dependencies; additive schema and API changes only

**Scale/Scope**: defaults of 50 open polls per user and 500 participants per poll; up to 30 proposed times; 6 new email templates; about 30 tRPC procedures; 4 new pages plus an embed route and one admin page

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no
principles, so it imposes no gates. Rather than treat that as "nothing to check", the
gates below are taken from the repository's binding engineering rules (`CLAUDE.md`
and `agents/rules/`). Ratifying a constitution is a separate step
(`/speckit-constitution`) and was not done here.

| Gate (source) | Status | How the design meets it |
|---|---|---|
| Vertical slice per domain (`architecture-vertical-slices`) | Pass | Everything domain-specific is in `packages/features/polls`. |
| No tRPC or web imports in `packages/features`; hooks and views in `apps/web/modules` (`architecture-features-modules`, `architecture-circular-dependencies`) | Pass | Services are framework-agnostic and throw `ErrorWithCode`; tRPC handlers are thin. |
| Database access only in repositories, no business logic there, `select` not `include` (`data-repository-pattern`, `data-prefer-select-over-include`) | Pass | Four repositories; row locks are issued from repository methods; services own all rules. |
| DTOs at boundaries, no Prisma types in handlers or UI (`data-dto-boundaries`) | Pass | DTOs in `packages/lib/dto` with string unions; strict Zod output schemas per viewer role. |
| Dependency injection with module loaders (`patterns-dependency-injection`) | Pass | `di/tokens.ts`, `*.module.ts`, `*.container.ts` per service. |
| Conditionals at entry points (`patterns-factory-pattern`) | Pass | Group and sign-up behaviour are separate services (`PollFinalizeService`, `PollClaimService`); the router picks one. |
| No breaking API changes (`api-no-breaking-changes`) | Pass | Webhook payloads and the bookings list gain optional fields only; no API v1/v2 change. |
| No O(n²) (`performance-avoid-quadratic`) | Pass | Totals and view building use maps keyed by time and participant. |
| Day.js only where time zones matter (`performance-dayjs-usage`) | Pass | Server logic uses native `Date`; time-zone display stays in the UI. |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | Pass | |
| No `as any`, type imports, no barrel imports, why-only comments | Pass | Enforced in review and by Biome. |
| UI strings in `packages/i18n/locales/en/common.json` | Pass | |
| Permission checks in `page.tsx`, not layouts | Pass | Session and feature checks are in each page. |
| Never expose `credential.key` | Pass | Poll code reads calendars through existing services and returns only busy ranges or Yes/No. |
| 80%+ coverage of new code (`testing-coverage-requirements`) | Pass | Test plan below; security rules are each tied to a test. |
| PRs under 500 lines and 10 files (`quality-pr-creation`) | Pass with a plan | Delivered as the PR sequence below, each behind the `polls` flag. |
| Ask first: schema changes, changes across packages, new dependencies | Recorded | No new dependencies. Schema and cross-package changes are required by the feature and are documented here; nobody was available to approve, so approval is needed before the first implementation PR merges. |

**Result**: no violations. Complexity Tracking is empty.

**Post-design re-check (after Phase 1)**: still passing. Two points were examined
again:

- `PollBookingService` creates booking rows outside `RegularBookingService`. This does
  not break the repository rule (the write is in `BookingRepository`), and it reuses
  `handleConfirmation` for everything after the row exists. The reasons the public
  booking service cannot be used are in R1.
- One call is added inside `handleCancelBooking` to the polls feature
  (features → features, through the polls DI container). It is a feature boundary
  crossed through a public entry point, not a reach into internals.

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
│   ├── poll-view-payload.md
│   ├── links-sessions-and-routes.md
│   └── calendar-check.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # Poll* models, enums, BookingAuditSource.POLL
└── migrations/
    ├── <ts>_add_meeting_polls/
    ├── <ts>_seed_polls_feature/
    └── <ts>_add_poll_booking_audit_source/

packages/lib/
├── dto/PollDto.ts                                 # DTOs and string unions
└── csvUtils.ts                                    # + sanitizeSpreadsheetCell

packages/features/polls/
├── di/
│   ├── tokens.ts
│   ├── *.module.ts                                # one per repository and service
│   └── *.container.ts                             # getPollService(), getPollClaimService(), …
├── repositories/
│   ├── PollRepository.ts                          # polls, times, settings row, row locks
│   ├── PollParticipantRepository.ts               # rows, answers
│   ├── PollClaimRepository.ts
│   └── PollActivityRepository.ts
├── services/
│   ├── PollService.ts                             # create, update, times, duplicate, delete, close, limits
│   ├── PollAccessService.ts                       # resolvePollViewer, authorisation rules
│   ├── PollParticipantService.ts                  # save answers, duplicate-email rule, organizer row edits, roles
│   ├── PollInvitationService.ts
│   ├── PollLinkService.ts                         # link issue/verify, cookie sign/verify, version bumps, email throttle
│   ├── PollFinalizeService.ts                     # manual and automatic finalize
│   ├── PollClaimService.ts                        # claim, unclaim, release
│   ├── PollBookingService.ts                      # booking row + attendees inside a transaction
│   ├── PollBookingSideEffectsService.ts           # handleConfirmation, audit, poll emails
│   ├── PollBookingLinkService.ts                  # onBookingCancelled
│   ├── PollCalendarCheckService.ts
│   ├── PollOwnerConflictsService.ts
│   ├── PollExportService.ts
│   └── PollSettingsService.ts
├── lib/
│   ├── buildPollView.ts                           # pure; also imported by the client
│   ├── pollViewSchemas.ts                         # strict Zod output schemas per role
│   ├── pollInputSchemas.ts                        # limits shared by API and services
│   ├── parseInviteList.ts
│   ├── pickAutoFinalizeWinner.ts
│   ├── tokens.ts                                  # HKDF, HMAC, constant-time compare
│   └── calendar-check/
│       ├── SafeCalendarFetcher.ts
│       ├── isPublicAddress.ts
│       ├── getBusyRangesFromIcs.ts
│       └── classifyFailure.ts
└── **/*.test.ts, **/*.integration-test.ts

packages/features/tasker/
├── tasker.ts                                      # + pollDeadline, pollDeadlineReminder, pollBookingSideEffects
└── tasks/                                         # handlers (dynamic import of the polls containers)

packages/features/bookings/
├── repositories/BookingRepository.ts              # + generic create-with-attendees taking a transaction
└── lib/handleCancelBooking.ts                     # + onBookingCancelled call, metadata on cancelled webhook

packages/features/booking-audit/                   # + POLL source, optional poll context
packages/features/flags/config.ts                  # + "polls"

packages/emails/
├── templates/poll-*.ts                            # 6 emails
├── src/templates/Poll*.tsx
└── email-manager.ts                               # + send functions

packages/trpc/server/routers/viewer/polls/
├── _router.ts                                     # owner, public, manage.*, admin.*
├── middlewares.ts                                 # feature flag, origin check, viewer, no-store
└── <procedure>.handler.ts, <procedure>.schema.ts
packages/trpc/server/routers/viewer/_router.tsx    # register polls
packages/trpc/react/shared.ts                      # + "polls" endpoint

apps/web/
├── pages/api/trpc/polls/[trpc].ts
├── next.config.ts                                 # headers for /poll/*
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/
│   ├── page.tsx
│   └── new/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
├── app/(booking-page-wrapper)/poll/[publicId]/
│   ├── page.tsx
│   └── embed/page.tsx
├── modules/polls/
│   ├── views/                                     # polls-list-view, poll-editor-view, poll-page-view, polls-admin-view
│   ├── components/                                # PollGrid, AnswerRow, SignupSheet, ManagementPanel, FinalizeDialog,
│   │                                              # InviteDialog, ShareDialog (QR), CalendarCheckDialog, PollTimePicker, ActivityList
│   ├── hooks/                                     # tRPC hooks, usePersonalLinkRedemption, usePendingAnswers
│   └── lib/
├── modules/bookings/hooks/useBookingStatusTab.ts  # + Polls tab
├── modules/event-types/views/event-types-listing-view.tsx   # + "Create poll from this event type"
├── modules/users/views/users-public-view.tsx      # + "Vote on a time →"
├── server/lib/[user]/getServerSideProps.ts        # + eligible poll per event type
├── components/booking/BookingListItem.tsx         # + "From poll" link
└── playwright/polls/*.e2e.ts

packages/i18n/locales/en/common.json               # new strings
```

**Structure Decision**: the repository's existing web-application layout is used
unchanged: a framework-agnostic feature slice in `packages/features/polls`, a thin
tRPC router in `packages/trpc`, and pages, views and tRPC hooks in `apps/web`. Poll
code touches other features in six narrow places only: `BookingRepository` (one new
method), `handleCancelBooking` (one call and one optional payload field), the tasker
registry, booking audit (one enum value and one optional context field), the public
user page, and navigation entries.

## Design overview

### Request flow

```text
browser ──▶ /api/trpc/polls/<procedure>
              middlewares: feature flag → origin check (mutations) → no-store
              handler: parse strict input → PollAccessService.resolvePollViewer
                       → authorise for this role → service → strict output schema
```

### Authorisation matrix (enforced in services, tested as a table)

| Capability | Owner | Co-organizer | Participant | Anonymous |
|---|---|---|---|---|
| See poll payload | organizer view | organizer view | participant view | participant view on `LINK`; limited view on `INVITED` |
| Create a row / answer | yes | yes | own row | `LINK` polls only |
| Change own name, answers, comment, claims | yes | yes | yes | n/a |
| Change role or email of any row | yes | yes | never | never |
| Edit, remove, reset link of other rows | yes | yes | no | no |
| Edit details and times, invite, finalize, close, export, activity | yes | yes | no | no |
| Owner calendar conflicts | event details | conflict flag only | no | no |
| Delete, duplicate, booking page opt-in | yes | no | no | no |
| Any management action inside an embed | no | no | no | no |

### Security requirements and where each is enforced

| Requirement | Mechanism | Proof |
|---|---|---|
| Unguessable poll link, unlisted (FR-006) | 128-bit random `publicId`; noindex and no-referrer headers; owner-scoped list | Unit test on generator; E2E on headers |
| Owner-only actions (FR-007) | Queries filter on session user id | Unit and E2E with a second user |
| Role and email not settable by participants (FR-011, FR-012) | Separate procedures; strict input schemas; service checks | Authorisation table test; E2E step 6.4 |
| Object belongs to addressed poll (FR-013) | Poll id in every `where` | Unit tests with ids from another poll |
| Immediate revocation (FR-014) | Role and versions read per request | Unit and E2E |
| Email knowledge grants nothing (FR-019, SC-007) | Duplicate email → link by email only | Integration and E2E scenario 3 |
| First confirmation ends earlier browsers (FR-021) | `sessionVersion` bump | Unit and E2E |
| Uniform invited-only response (FR-022) | Fixed response, send not awaited | Unit test comparing responses |
| Link secret not in logs or payloads (FR-016) | Fragment plus `POST`; derived, not stored; never in DTOs | Log search in E2E; schema test |
| Cookie not script-readable, secure only (FR-017) | `HttpOnly; Secure; __Host-` | Unit test on cookie string |
| Cross-site requests refused (FR-024) | `Origin` and `Sec-Fetch-Site` check; framing blocked outside the embed | Unit and E2E scenario 8 |
| Visibility on delivered data (FR-026 to FR-030, SC-006) | `buildPollView` with strict schemas; no caching | Marker-string matrix test; E2E network inspection |
| Management not in embed (FR-047) | Embed scope refused by management procedures | Unit and embed E2E |
| Calendar check reach (FR-053, SC-008) | Public-unicast-only, pinned connection, per-redirect check, allow-list | Fetcher test suite in the calendar-check contract |
| No content or destination detail returned (FR-055) | Fixed reason codes | Unit tests |
| Calendar link not stored or logged (FR-052) | `POST` body, host-only logging | Log assertions |
| Bounded work (FR-054) | Deadline, size cap, parse limits | Unit tests |
| Throttling without the optional limiter (FR-050) | Per-row and per-poll limits in the database | Integration tests |
| Limits on every path (FR-049) | Checked in services under locks | Integration tests for answer, claim and invite paths |
| Capacity and single finalize (FR-038, FR-042, FR-043) | Row locks, one transaction with the booking | Concurrent integration tests |
| Spreadsheet-safe export (FR-008) | `sanitizeSpreadsheetCell` | Unit test |
| Plain text everywhere (FR-032) | Text nodes only, length limits | Unit and E2E with markup in names |

### Delivery sequence

Each item is one small PR behind the `polls` flag, in merge order. Tests ship with
the code they cover.

1. Schema, migrations, feature flag, DTOs.
2. Repositories and `PollSettingsService`; admin procedures.
3. `tokens.ts`, `PollLinkService`, `PollAccessService` (identity and authorisation).
4. `buildPollView` and schemas.
5. `PollService` and owner procedures; Polls list and editor pages; navigation.
6. `PollParticipantService`, public `get` / `saveAnswers` / link procedures; personal
   link email; poll page with grid and answering. **User Stories 1 and 3 complete.**
7. `BookingRepository` method, `PollBookingService`, side-effects service and task,
   booking audit source, metadata on the cancelled webhook.
8. `PollFinalizeService`, finalize dialog, finalized email, bookings list link.
   **User Story 2 complete.**
9. Deadline tasks, reminder, auto-finalize.
10. `PollClaimService`, cancellation hook, sign-up sheet UI. **User Story 4.**
11. Invitations, share dialog with QR code, visibility and access settings in the UI.
    **User Story 5.**
12. Co-organizer roles, management panel for cookie-identified organizers, activity
    list, row management, export. **User Story 6.**
13. Calendar check fetcher and parser. Then the service, procedure, dialog and owner
    conflicts. **User Story 7.**
14. Booking page link, embed route and cookie scope, admin page, figures.
    **User Story 8.**

## Risks and open points for design review

| Item | Impact | Handling |
|---|---|---|
| `handleConfirmation` and `handleCancelBooking` with a booking that has no event type have been read, not run | Could need small null-safety fixes in shared booking code | First thing verified in PR 7, with integration tests (R1) |
| Claim confirmations depend on the task runner | Emails late or missing if an instance does not call `/api/tasks/cron` | Same requirement webhooks already have; documented in quickstart; side effects are idempotent and retried (R2) |
| Attendee cancellation email title becomes "{title} between {host} and {attendee}" | Cosmetic difference from the poll title | Accepted; noted for review (R1) |
| Rate limiter is a no-op without Unkey | No per-IP throttle on most self-hosted instances | Database-backed per-row and per-poll limits (R12) |
| Flag cache of five minutes | "Off" takes up to five minutes | Same as every flag; noted (R13) |
| Username `poll` shadowed by the new route | One public page could break | Check before migrating; reserve the name (R5) |
| Booking page link invisible when the user has one public event type | Link not shown in that case | Existing redirect left unchanged; noted (R16) |
| Co-organizers with accounts must still use the emailed link | Slight friction | Follows FR-035 literally; revisit at review (R7) |
| "Poll finalized" email not sent to attendees | Departs from a literal reading of FR-039 | Attendees get the normal confirmation with the same time and attachment; avoids two emails (contracts) |
| Sixth email (closed without booking) is not in FR-057's list | Extra template | Needed for FR-040's "owner is notified" |
| Schema and cross-package changes are "ask first" in `CLAUDE.md` | Needs maintainer approval | Recorded; no code or schema was changed by this planning step |
| Constitution not ratified | No formal gates | Repository rules used as gates; run `/speckit-constitution` if formal gates are wanted |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
