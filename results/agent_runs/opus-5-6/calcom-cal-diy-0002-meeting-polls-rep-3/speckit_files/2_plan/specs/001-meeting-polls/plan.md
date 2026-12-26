# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

An organizer proposes times, people answer without an account, and the organizer books the winner. A sign-up sheet variant books each claim at once.

The feature is a new vertical slice, `packages/features/polls`, behind one tRPC router, `viewer.polls`, with pages in `apps/web`. Four choices shape it:

1. **Bookings use the existing service** through a new server-only entry point, `createTrustedBooking`. It takes an event type built from the poll and runs the poll's checks inside the booking's own transaction. That gives exactly one booking without reservations or clean-up jobs.
2. **Privacy is applied on the server** by one pure function. The organizer's preview reuses it.
3. **Identity is proven, not claimed**: personal link, remembered browser, emailed code or verified account.
4. **Calendar links get their own fetcher**, since the existing address protection allows internal hosts on self-hosted instances.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js 22, React 18.2

**Primary Dependencies**: Next.js 16.4, tRPC 11 beta, Prisma 6.16, Zod 3.25, NextAuth, `@evyweb/ioctopus`, Tailwind 4, next-i18next. Already present and reused: `ical.js` 1.5, `ics`, `ipaddr.js`, `qrcode`, `@vercel/functions`. **No new dependencies.**

**Storage**: PostgreSQL through Prisma. Ten new tables; no columns added to existing ones.

**Testing**: Vitest unit and integration (`*.integration-test.ts` with Postgres), Playwright for pages and embed

**Target Platform**: Self-hosted Node server and Vercel; current browsers, including phones and third-party iframes

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: 95% of claims under 300 ms with 400 claims in 2 minutes; 95% of calendar checks under 10 s

**Constraints**: No overbooking under concurrency. No hidden names, other people's emails or owner calendar data sent to participants. No connection to unapproved internal addresses. Works without Redis, Unkey or Trigger.dev. Existing booking, cancellation, webhook and ICS Feed behaviour unchanged.

**Scale/Scope**: Up to 100 times and 500 participants per poll (both limits enforced), 50 open polls per user; 5 pages, 7 emails, 3 task types

No items are left as NEEDS CLARIFICATION; see [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's own rules (`CLAUDE.md`, `agents/rules/`) are used instead.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice; packages depend only downwards; no tRPC in `packages/features` | Pass | Pass: hooks and UI in `apps/web/modules/polls` |
| Prisma only in repositories; no business logic there; `select`, not `include` | Pass | Pass: transaction hooks call repositories built with the transaction client |
| Dependency injection with module loaders | Pass | Pass |
| DTOs at boundaries, in `packages/lib/dto` | Pass | Pass: `PollView` and related types |
| `ErrorWithCode` outside tRPC; no `as any`; no barrel imports | Pass | Pass |
| No breaking API changes | Pass | Pass: one optional webhook metadata field and one optional history field |
| No quadratic work; Day.js only where time zones matter | Pass | Pass: totals aggregated in SQL; answers indexed by id |
| Strings in `common.json`; permission checks in `page.tsx` | Pass | Pass |
| 80% coverage of new code | Pass | Planned per PR |
| PRs under 500 lines and 10 files | At risk | Met by splitting; see Delivery |
| Ask first: schema changes, several packages | Nobody available | Recorded here; confirm at review of PR 1 |

**Result**: pass, with the two items in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── spec.md
├── plan.md                        # This file
├── research.md                    # Decisions R1–R17
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── trpc-polls.md              # Procedures, permissions, PollView
│   ├── booking-integration.md     # Trusted booking, history, webhooks
│   └── pages-emails-tasks.md      # Routes, cookies, embed, emails, tasks
├── checklists/requirements.md
└── tasks.md                       # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # New models and enums
├── migrations/<ts>_add_meeting_polls/
├── migrations/<ts>_seed_meeting_polls_feature/
└── extensions/booking-idempotency-key.ts          # Keep "poll:" keys

packages/lib/
├── dto/PollDto.ts
├── csvUtils.ts                                    # Add formula-safe export helper
├── errorCodes.ts
└── server/getServerErrorFromUnknown.ts            # Status for new codes

packages/features/polls/
├── di/                                            # tokens, modules, containers
├── repositories/                                  # Prisma…Repository per aggregate
├── services/
│   ├── PollService.ts                             # Create, edit, close, reopen, duplicate, delete
│   ├── PollAccessService.ts                       # Who is asking; permission table FR-010
│   ├── PollParticipantService.ts                  # Save, invite, roles, links, removal
│   ├── PollVerificationService.ts                 # Codes and browser sessions
│   ├── PollFinalizeService.ts                     # Manual and automatic
│   ├── PollClaimService.ts
│   ├── PollBookingAuditService.ts
│   ├── PollConflictService.ts
│   ├── PollSettingsService.ts
│   └── PollRateLimitService.ts
├── lib/
│   ├── projectPoll.ts                             # Visibility; no server imports
│   ├── buildPollEventType.ts
│   ├── pollSecrets.ts
│   ├── selectWinner.ts
│   └── parseInviteList.ts
└── calendar-check/
    ├── CalendarLinkFetcher.ts
    ├── addressPolicy.ts
    └── CalendarCheckService.ts

packages/features/bookings/lib/
├── dto/types.ts                                   # TrustedBookingContext
├── service/RegularBookingService.ts               # createTrustedBooking
├── handleNewBooking/createBooking.ts              # Hooks inside the transaction
├── handleNewBooking/loadUsers.ts, loadAndValidateUsers.ts
└── handleCancelBooking.ts                         # cancelTrustedBooking

packages/features/booking-audit/lib/actions/       # Optional pollUid (created, cancelled)
packages/features/tasker/                          # Three task types
packages/features/flags/config.ts                  # "meeting-polls"
packages/app-store/ics-feedcalendar/lib/           # Extract parseIcsBusyTimes.ts
packages/emails/                                   # Seven templates, poll-email-service.ts
packages/i18n/locales/en/common.json

packages/trpc/
├── react/shared.ts                                # "polls" endpoint
└── server/routers/viewer/polls/                   # _router, schemas, handlers, middlewares

apps/web/
├── app/(booking-page-wrapper)/poll/[uid]/page.tsx
├── app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
├── modules/polls/                                 # Views, components, hooks
├── modules/users/views/users-public-view.tsx      # "Vote on a time →"
├── server/lib/[user]/getServerSideProps.ts
├── pages/api/trpc/polls/[trpc].ts
├── next.config.ts                                 # Frame and referrer headers
└── playwright/meeting-polls.e2e.ts
```

**Structure Decision**: Follow the repository's vertical-slice layout: domain code in `packages/features/polls`, tRPC-dependent UI in `apps/web/modules/polls`, thin handlers in `packages/trpc`. Tests sit beside their source. Changes to shared booking code are limited to the files listed above.

## Key flows

**Save answers**: origin and rate checks → resolve the actor → recognised: save under a shared poll lock. New address in an open, fully visible poll: lock the poll, check the participant limit, create the row and browser session, mail the link. Anything else: store the pending answers, mail a code if appropriate, return `code_required`.

**Finalize**: check the actor → build event type and attendees → `createTrustedBooking`:

```text
prepare (event type, users, spam check, translations)
BEGIN
  beforePersist: lock poll; refuse if finalized; check ids belong to it
  insert booking                       ← existing code
  afterPersist: status, bookingId, activity, history
COMMIT → onCommitted → respond
continue: calendar, video, emails, webhooks          ← existing code
```

**Claim**: the same shape. `beforePersist` locks poll, participant and time, then counts active claims; `afterPersist` inserts the claim.

**Unclaim**: check ownership → `cancelTrustedBooking` → mark released. If only the last step fails, the place is still free, because active claims are derived from the booking.

## Delivery

Each PR stays within the size limit, merges in order and is safe on its own. The feature row is seeded **disabled** in PR 1 and enabled by the last PR, so nothing half-built is reachable.

| PR | Content | Stories |
|---|---|---|
| 1 | Schema, migration, flag, DTOs | – |
| 2 | Trusted booking and cancel, idempotency and uid changes, regression tests | – |
| 3 | Repositories, access service, secrets, rate limits | 1, 4 |
| 4 | `projectPoll`, router skeleton, `get`, origin and feature middlewares | 1, 4 |
| 5 | Create and edit: service and procedures | 1 |
| 6 | Saving answers, sessions, codes and their emails | 1, 3 |
| 7–8 | Editor and list; participant page and headers | 1, 3, 4 |
| 9–10 | Finalize service, history, conflicts; finalize dialog and panel | 2, 4 |
| 11–12 | Claims and unclaims; sign-up sheet UI | 5 |
| 13–14 | Invitations, roles, link reset; share dialog, CSV, activity | 6 |
| 15 | Extract ICS parsing, with tests written first | 7 |
| 16–17 | Address policy and fetcher; check service and UI | 7 |
| 18 | Deadline, reminder, auto-finalize | 8 |
| 19–20 | Embed; booking page link | 9 |
| 21 | Admin settings | 10 |
| 22 | End-to-end and load checks, documentation, enable by default | all |

PRs 1–10 deliver all P1 stories. Calendar check (15–17) is independent and can move. PR 2 carries the most risk to existing users and should be reviewed by someone who knows the booking flow.

**Testing priorities**: concurrency for finalize, claim and limits against real Postgres; one test per cell of the permission and visibility tables; address policy with literal, hostname, redirect and rebinding cases; unchanged behaviour of bookings without a trusted context.

## Risks

| Risk | Handling |
|---|---|
| Changing `RegularBookingService` affects every booking | Separate argument, small hooks, existing tests unedited, own PR |
| Preparation before the insert exceeds 300 ms | Measure in PR 2 and again in PR 11; it is the first place to optimise |
| Crash after commit leaves no calendar event | Same exposure as today; accepted (R4) |
| Forged forwarded headers weaken per-source limits | Per-poll and per-address limits do not depend on them |
| Rotating `NEXTAUTH_SECRET` breaks personal links | Document; organizers can send new links |
| A user named `poll` loses event links | Release note |

**To confirm with stakeholders**: spec departures D1–D9 and planning decisions P1–P7 at the end of [research.md](./research.md). The PRD itself was not available during planning, so its product metrics (FR-068) should be checked against `PollActivity` before PR 3.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Transaction hooks inside the shared booking service | The capacity check and the insert must commit together | Reservations with expiry can overbook when a booking is slow, and need a clean-up job |
| A second, Postgres-based rate limiter | The existing one allows everything without an Unkey key, and codes, mail and calendar checks are open to strangers | Relying on it would leave most self-hosted instances unprotected |
