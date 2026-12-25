# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

Add group polls and sign-up sheets to Cal.diy. Organizers propose times; participants answer without an account via an unguessable per-participant token; the owner (or a co-organizer) finalizes into one accepted booking, and sheet claims each create a booking immediately. The work is one new vertical slice, `packages/features/polls`, that uses the existing booking, cancellation, email, webhook, rate-limit, SSRF and feature-flag infrastructure.

Key technical approach (details in [research.md](./research.md)):

- **Identity**: random 256-bit participant tokens, stored hashed, carried in a `httpOnly` cookie and personal link. One central `PollAccessService` resolves every request to an actor (owner / co-organizer / participant / anonymous visitor).
- **Privacy**: role-specific DTOs built server-side. Hidden/Anonymous polls never serialize other people's data, and there is no shared response cache.
- **Concurrency**: sheet claims reserve capacity in one short DB transaction using row locks on `PollTime` and `PollParticipant`, and only then create the booking.
- **Bookings**: finalize and claim call the existing `RegularBookingService` with a narrow new "poll booking" option (skip availability check, force accepted). Cancellation uses `handleCancelBooking`.
- **Calendar check**: a hardened fetcher built on `packages/lib/ssrfProtection.ts`, with an admin allow-list, per-hop re-validation and DNS pinning. Parsing reuses the ICS Feed integration's `ical.js` logic.
- **Transport**: authenticated owner management goes through tRPC (`viewer.polls`). Everything the poll page does (view/answer/claim/co-organizer actions) goes through Next route handlers under `/api/polls/[uid]/*`. These need cookie handling and the lowest latency, and they accept either the owner's session or a participant token.

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, React 18 / Next.js App Router

**Primary Dependencies**: Prisma, tRPC, Zod, `@evyweb/ioctopus` (DI), `ical.js`, `ipaddr.js`, react-email templates in `packages/emails`, existing `@calcom/lib/rateLimit`. QR code rendering: reuse an existing dependency if present, else a small QR library (new dependency, flagged for approval in tasks).

**Storage**: PostgreSQL via Prisma. New tables `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollComment`, `PollActivity` (see [data-model.md](./data-model.md)). Feature flag row `meeting-polls` seeded by migration.

**Testing**: Vitest (`TZ=UTC yarn test`), integration tests (`*.integration-test.ts`) for the concurrency and DB-level guarantees, a k6/vitest load script for SC-004, and a small Playwright E2E for the two P1 journeys.

**Target Platform**: Self-hosted or hosted Cal.diy web app (`apps/web`), Vercel-style cron.

**Project Type**: Web application (Next.js monorepo).

**Performance Goals**: claim p95 under 300 ms at about 400 claims in 2 minutes (about 3.3/s average, bursty). Poll view is a handful of indexed queries.

**Constraints**: no `include` in Prisma (use `select`); Prisma only in repositories; `packages/features` must not import `@calcom/trpc`; no barrel imports; `ErrorWithCode` outside tRPC; all UI strings in `packages/i18n/locales/en/common.json`; no API v1/v2 change (A6).

**Scale/Scope**: up to 500 participants and 10 times per poll (50 open polls per user by default). Sheets have up to 50 places per time.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below are the binding project rules from `CLAUDE.md` and `agents/rules/*`.

| Gate | Status | How the plan satisfies it |
|---|---|---|
| Vertical slice in `packages/features` | PASS | `packages/features/polls/{repositories,services,di,lib,emails-data}`. |
| Repository pattern, Prisma only in repositories, no business logic there | PASS | `PrismaPoll*Repository` classes only; rules live in services. |
| DI via moduleLoader, no static-method services | PASS | `polls/di/*.module.ts`, `*.container.ts`, tokens in `polls/di/tokens.ts`. |
| `select` not `include` | PASS | Enforced in all repositories. |
| DTOs at boundaries, Zod validated | PASS | `packages/lib/dto/Poll*Dto.ts` with string-literal unions (no Prisma enums); role-specific view DTOs. |
| No circular deps (features must not import trpc/web) | PASS | tRPC router in `packages/trpc`, web hooks and views in `apps/web/modules/polls`; route handlers in `apps/web/app/api/polls`. |
| `ErrorWithCode` outside tRPC | PASS | Services throw `ErrorWithCode`; tRPC conversion is automatic. |
| No O(n²) | PASS | Participant/answer/time joins use `Map` lookups. Auto-finalize tallies in one pass. Calendar-check overlap uses sorted busy intervals with early exit. |
| Schema change needs approval | NOTE | Required by the feature. Nobody can be asked, so it is recorded as a decision in research.md (D1), isolated in its own first PR. |
| New dependency needs approval | NOTE | Only a QR renderer, and only if none exists (D12). Everything else is already in the monorepo. |
| i18n for all strings | PASS | New keys in `en/common.json`; emails use `t`. |
| Tests / 80% coverage on new code | PASS | Unit tests per service, integration tests for races, E2E for P1 flows. |
| PR size (<500 lines, <10 code files) | NOTE | Delivered as the ordered PR series in "Delivery slices" below. |
| No API v1/v2 breaking changes | PASS | No public API additions (A6). `metadata.pollId` on bookings is additive. |

**Post-design re-check (after Phase 1)**: all gates still PASS. The one structural addition, the `skipConfirmationRequirement` option in booking meta, is additive and optional.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── poll-http-api.md        # /api/polls/[uid]/* route handlers
│   ├── poll-trpc-router.md     # viewer.polls.* (owner, signed in)
│   ├── poll-view-dtos.md       # role-specific payloads and visibility matrix
│   └── emails-webhooks-audit.md
├── checklists/
└── tasks.md                    # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + Poll* models/enums
└── migrations/<ts>_add_meeting_polls/             # tables
└── migrations/<ts>_seed_meeting_polls_feature/    # Feature row, enabled=true

packages/lib/
├── dto/PollDto.ts, PollViewDto.ts                 # Zod DTOs + string-literal unions
├── ssrfProtection.ts                              # extended: allow-list aware validator (additive)
└── polls/constants.ts                             # limits, cookie names, reserved defaults

packages/features/polls/
├── repositories/
│   ├── PrismaPollRepository.ts
│   ├── PrismaPollTimeRepository.ts
│   ├── PrismaPollParticipantRepository.ts
│   ├── PrismaPollAnswerRepository.ts              # incl. locked claim reservation
│   └── PrismaPollActivityRepository.ts            # comments + activity
├── services/
│   ├── PollService.ts                             # create/edit/close/duplicate/delete/limits
│   ├── PollAccessService.ts                       # token/session -> actor, permission checks
│   ├── PollViewService.ts                         # role-specific DTO assembly
│   ├── PollAnswerService.ts                       # answer/upsert-by-email, comments, invited-only
│   ├── PollInviteService.ts                       # parse, dedupe, invite, co-organizer role
│   ├── PollFinalizeService.ts                     # finalize, auto-finalize, idempotency
│   ├── PollSheetService.ts                        # claim/unclaim with capacity guarantees
│   ├── PollBookingService.ts                      # adapter over RegularBookingService/cancel
│   ├── PollCalendarCheckService.ts                # fetch + parse + busy/free mapping
│   ├── PollExportService.ts                       # CSV with formula neutralisation
│   └── PollDeadlineService.ts                     # cron: close, auto-finalize, reminders
├── lib/
│   ├── safeCalendarFetch.ts                       # redirect/DNS/size/time-limited fetch
│   ├── participantToken.ts                        # generate, hash, constant-time compare
│   ├── parseInviteList.ts
│   └── csv.ts
├── di/                                            # tokens.ts + *.module.ts + *.container.ts
└── **/*.test.ts, *.integration-test.ts

packages/emails/
├── templates/poll-invitation-email.ts (+ participant-link, co-organizer, finalized, deadline-reminder)
└── src/templates/Poll*Email.tsx

packages/trpc/server/routers/viewer/polls/
├── _router.ts, create/update/list/get/close/duplicate/delete/export/settings handlers + schemas

packages/features/flags/config.ts                  # + "meeting-polls"
packages/features/bookings/lib/dto/types.d.ts      # + skipConfirmationRequirement (additive)

apps/web/
├── app/(booking-page-wrapper)/poll/[uid]/page.tsx             # public poll page (+ embed variant)
├── app/(use-page-wrapper)/polls/{page,new/page,[uid]/edit/page}.tsx   # owner area
├── app/api/polls/[uid]/**/route.ts                            # participant/co-org transport
├── app/api/cron/polls-deadline/route.ts                       # + vercel.json cron entry
├── modules/polls/{components,hooks,views}/                    # grid, editor, share dialog, QR, calendar-check dialog
└── modules/event-types/...                                    # "Create poll from this event type" action
packages/features/eventtypes (or booker user page loader)      # "Vote on a time ->" link data
packages/embeds/embed-core                                     # poll embed element
packages/i18n/locales/en/common.json                           # new strings
.env.example                                                   # POLLS_* admin settings
```

**Structure Decision**: One vertical slice in `packages/features/polls`, plus the tRPC router in `packages/trpc`, web code in `apps/web/modules/polls` and `apps/web/app`, DTOs in `packages/lib/dto`, and emails in `packages/emails`. This follows the dependency direction lib → app-store → features → trpc → web.

## Delivery slices (PR sequence, each under about 500 lines or 10 code files)

1. **Schema**: Prisma models, enums, migrations (tables and flag seed), flag type. Needs maintainer approval.
2. **Core backend**: DTOs, repositories, DI, `PollService`, `PollAccessService`, `PollViewService`, `PollAnswerService` with tests.
3. **Invites, co-organizers, emails**: `PollInviteService`, email templates, activity log.
4. **Booking integration**: `PollBookingService`, `skipConfirmationRequirement`, `PollFinalizeService`, `PollSheetService` (locking), integration and load tests.
5. **Calendar check**: `safeCalendarFetch`, ssrf allow-list extension, `PollCalendarCheckService`, rate limits.
6. **Transports**: tRPC router and `/api/polls` handlers, cron and deadline service.
7. **Owner UI**: list, editor with week view, share dialog and QR, export, duplicate.
8. **Participant UI**: grid, answers, sheet, calendar-check dialog, View-as-participant.
9. **Integrations**: event-type action, public page link, Bookings-list link, embed, E2E.

## Complexity Tracking

No constitution violations. The only deliberate complexity is the locked claim transaction. It is required by FR-023, and a plain count-then-insert cannot satisfy it.
