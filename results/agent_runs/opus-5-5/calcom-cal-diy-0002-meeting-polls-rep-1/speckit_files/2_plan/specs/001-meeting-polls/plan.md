# Implementation Plan: Meeting Polls — find a time with a group

**Branch**: `001-meeting-polls` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organizers create polls (group polls or sign-up sheets) with 1–30 proposed times. Participants answer through an unlisted `/poll/<uid>` page without an account. They are identified by a secret personal token, which is held in an HttpOnly cookie. Group polls are finalized into one normal booking, and each sign-up claim becomes its own booking. Optional features: co-organizers without accounts, invitations, an SSRF-safe "Check against my calendar", deadlines with auto-finalize, a "Vote on a time →" link on the booking page (opt-in), CSV export and embedding.

Technical approach:

- **New vertical slice** `packages/features/polls`, with repositories, services, DTOs and DI modules. It has 7 new Prisma models plus one single-row settings model.
- **API**: a `viewer.polls` tRPC router served at its own non-cached endpoint. Actors are resolved per request: owner session, co-organizer or participant by token, or anonymous.
- **Visibility**: filtering happens on the server through viewer-specific DTOs.
- **Bookings**: created through the existing `RegularBookingService`, with a server-only `pollOverrides` meta field. It forces accepted status, no payment and no availability or limit checks, and keeps every other side effect.
- **Concurrency**:
  - Finalize-once uses a compare-and-set status transition.
  - Sign-up capacity uses a reserve-then-book pattern under `SELECT … FOR UPDATE`.
- **Calendar check**: a new DNS-pinned, redirect-revalidating fetcher in `packages/lib`, with an admin allowlist.
- **Deadlines**: handled by the existing DB tasker.
- **Rollout**: the whole feature sits behind the instance flag `meeting-polls`, which is on by default.

All design decisions are recorded in [research.md](./research.md) (R1–R23).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22

**Primary Dependencies**:
- Next.js 16 (App Router plus Pages API for tRPC), React 18
- tRPC 11, Prisma 6.16, Zod 3.25
- `@evyweb/ioctopus` DI, react-hook-form, Tailwind with `@calcom/ui`
- Libraries already in the repo:
  - `ical.js` 1.5 (ICS parsing)
  - `ics` (ICS generation for emails)
  - `qrcode` 1.5 (share QR)
  - `cookie` (Set-Cookie)
  - `ipaddr.js` (IP classification)
- **No new dependencies.**

**Storage**: PostgreSQL through Prisma. New models are `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollComment`, `PollActivity` and `PollInstanceSettings`. Back-relations are added on `User`, `EventType` and `Booking`. Two migrations: the schema, and the `Feature` seed row for `meeting-polls`.

**Testing**:
- Vitest unit tests (`*.test.ts`, run with `TZ=UTC`).
- Vitest integration tests against a real DB (`*.integration-test.ts`, `VITEST_MODE=integration`).
- Playwright E2E (`apps/web/playwright/polls.e2e.ts`).

**Target Platform**: Self-hosted and hosted Cal.diy web app (Linux server, modern browsers including mobile). Embeds run in third-party iframes.

**Project Type**: Web application inside the existing Yarn/Turbo monorepo: `apps/web` plus `packages/*`.

**Performance Goals**:
- Sign-up claims: p95 ≤ 300 ms under 400 participants claiming within 2 minutes, measured with stubbed calendar and video providers (SC-005, R7).
- Poll page payload stays bounded at ≤ 500 participants × 30 times.

**Constraints**:
- Never over-fill a time or exceed a participant's claim limit.
- Finalize at most once.
- Visibility is enforced on the server.
- No owner calendar data reaches participants.
- The calendar check fetches at most 10 s / 5 MB / 5 redirects and never reaches internal addresses unless they are allowlisted.
- Emails sent by unauthenticated actions are rate-limited, and there is a DB-level fallback when Unkey isn't configured.
- Poll responses are `private, no-store`.
- No O(n²) over participants × times: totals are computed in a single pass, and conflicts are found with a sort-and-sweep.

**Scale/Scope**:
- Defaults: 50 open polls per user and 500 participants per poll, both admin-configurable. Up to 30 times per poll.
- 10 user stories and 55 functional requirements.
- About 60 code files across ~14 PRs (see Delivery sequence).

No `NEEDS CLARIFICATION` items remain. Every unknown was resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. The binding rules are `CLAUDE.md` plus `agents/rules/*` (research R1), and the gates below come from those.

| # | Gate (source) | Pre-design | Post-design | How the design complies |
|---|---------------|:---------:|:-----------:|--------------------------|
| G1 | Vertical slice by domain (`architecture-vertical-slices`) | ✅ | ✅ | Everything poll-specific lives in `packages/features/polls` and `apps/web/modules/polls`. |
| G2 | Dependency direction lib → app-store → features → trpc → web; no `@calcom/trpc` in features (`architecture-circular-dependencies`, `architecture-features-modules`) | ✅ | ✅ | The safe fetcher and webcal helper go in `packages/lib`. The ICS parser goes in app-store. Services go in features. Hooks go in `apps/web/modules/polls`. |
| G3 | Prisma only in repositories; DI with moduleLoader; no static-method repos (`data-repository-pattern`, `patterns-dependency-injection`) | ✅ | ✅ | `PrismaPollRepository`, `PrismaPollParticipantRepository`, `PrismaPollAnswerRepository`, `PrismaPollActivityRepository` and `PrismaPollInstanceSettingsRepository` are injected into services through `packages/features/polls/di/*`. Locking SQL (`FOR UPDATE`) stays inside repository methods. |
| G4 | No business logic in repositories; generic method names (`data-repository-methods`) | ✅ | ✅ | Examples: `findByUidIncludeTimes`, `countActiveClaimsByTimeIdForUpdate`, `updateStatusIfCurrent`. Limits and decisions live in services. |
| G5 | DTOs at boundaries, Zod-validated, string-literal unions (`data-dto-boundaries`) | ✅ | ✅ | `packages/features/polls/dto/*`. Viewer DTOs have explicit output schemas. *Deviation*: DTOs are placed in the feature slice rather than `packages/lib/dto/`, so poll DTOs aren't imported by lower layers. See Complexity Tracking. |
| G6 | `select` not `include`; never expose `credential.key` (`data-prefer-select-over-include`) | ✅ | ✅ | All repository queries use explicit `select`. Tokens (hash and encrypted) are never selected for view queries. |
| G7 | `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | ✅ | ✅ | Poll error codes are added to `packages/lib/errorCodes.ts` ([contracts/trpc-polls.md](./contracts/trpc-polls.md)). |
| G8 | Permission checks in `page.tsx`, not layouts | ✅ | ✅ | See [contracts/web-routes-and-ui.md](./contracts/web-routes-and-ui.md). |
| G9 | i18n for all UI and email strings | ✅ | ✅ | `packages/i18n/locales/en/common.json`. Answer labels are translation keys (FR-055). |
| G10 | No O(n²) (`performance-avoid-quadratic`) | ✅ | ✅ | Totals use a single pass with a Map keyed by timeId. Conflicts and ICS overlap use sort-and-sweep. Invite dedupe uses a Set. |
| G11 | Day.js only where TZ needed (`performance-dayjs-usage`) | ✅ | ✅ | Services use native `Date` and date-fns. Day.js is used only in the UI timezone switcher and in email time formatting. |
| G12 | 80%+ coverage for new code (`testing-coverage-requirements`) | ✅ | ✅ | Unit, integration and E2E plan in R22 and [quickstart.md](./quickstart.md). |
| G13 | PRs < 500 lines and < 10 code files; conventional commits; draft PRs (`CLAUDE.md`) | ✅ | ✅ | ~14 sequenced PRs (below). |
| G14 | No breaking API changes (`api-no-breaking-changes`) | ✅ | ✅ | Only additive: a new router, a new optional `CreateBookingMeta.pollOverrides`, a new optional ICS-parser export, and `webcal://` acceptance in ICS Feed. No API v2 endpoints (spec non-goal). |
| G15 | "Ask first" items: schema change, multi-package change | ⚠️ | ⚠️ | Both are unavoidable for this feature. No stakeholder is available, so they are recorded here as planner decisions (R23). Reviewers must approve the schema PR explicitly. |
| G16 | Security: no secrets in logs, tokens unguessable, SSRF safe | ✅ | ✅ | R8, R12, R13 and [contracts/calendar-check.md](./contracts/calendar-check.md). |

**Result**: PASS. G15 is a documented approval point, not a violation.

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
│   ├── calendar-check.md
│   └── web-routes-and-ui.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + Poll* models, enums, back-relations
└── migrations/
    ├── <ts>_add_meeting_polls/migration.sql
    └── <ts>_seed_meeting_polls_feature/migration.sql

packages/lib/
├── safeFetch/fetchPublicUrl.ts (+ .test.ts)        # DNS-pinned, redirect-revalidating fetch (R12)
├── webcal.ts (+ .test.ts)                          # webcal:// → https://
└── errorCodes.ts                                   # + Poll* codes

packages/app-store/ics-feedcalendar/lib/
├── parseIcsBusyTimes.ts (+ .test.ts)               # extracted from CalendarService.ts
└── CalendarService.ts                              # uses parseIcsBusyTimes + normalizeCalendarUrl

packages/features/
├── flags/config.ts                                 # + "meeting-polls"
├── tasker/tasker.ts, tasks/index.ts                # + pollDeadline, pollDeadlineReminder
├── bookings/lib/dto/types.d.ts                     # + CreateBookingMeta.pollOverrides
├── bookings/lib/service/RegularBookingService.ts   # apply pollOverrides to loaded event type
└── polls/
    ├── di/                                         # tokens.ts, *.module.ts, *.container.ts
    ├── dto/                                        # PollSummaryDto, PollOrganizerViewDto, PollParticipantViewDto, …
    ├── lib/
    │   ├── pollView.ts                             # isomorphic viewer projection (FR-022/026)
    │   ├── normalizeEmail.ts, parseInviteLines.ts, csv.ts
    │   ├── pickAutoFinalizeTime.ts, overlap.ts
    │   └── tokens.ts                               # generate/hash/encrypt personal tokens
    ├── repositories/
    │   ├── PrismaPollRepository.ts
    │   ├── PrismaPollParticipantRepository.ts
    │   ├── PrismaPollAnswerRepository.ts
    │   ├── PrismaPollActivityRepository.ts
    │   └── PrismaPollInstanceSettingsRepository.ts
    ├── services/
    │   ├── PollService.ts                          # create/update/close/reopen/duplicate/delete, limits
    │   ├── PollViewService.ts                      # actor → DTO (+ owner conflicts)
    │   ├── PollIdentityService.ts                  # token/cookie/session resolution, FR-015 pending flow
    │   ├── PollAnswerService.ts                    # saveAnswers, comments, invited-only gate
    │   ├── PollInviteService.ts
    │   ├── PollOrganizerService.ts                 # rows, roles, export, activity
    │   ├── PollBookingService.ts                   # wraps RegularBookingService / BookingCancelService + audit
    │   ├── PollFinalizeService.ts                  # CAS finalize, auto-finalize
    │   ├── PollClaimService.ts                     # reserve-then-book claims
    │   ├── PollCalendarCheckService.ts
    │   ├── PollConflictService.ts
    │   └── PollNotificationService.ts              # email + task scheduling facade
    └── tasks/
        ├── pollDeadline.ts
        └── pollDeadlineReminder.ts

packages/emails/
├── templates/poll-*.ts                             # BaseEmail subclasses
├── src/templates/Poll*.tsx                         # React templates (+ index export)
└── poll-email-service.ts

packages/trpc/
├── react/shared.ts                                 # + "polls" endpoint
└── server/routers/viewer/
    ├── _router.tsx                                 # + polls
    └── polls/
        ├── _router.tsx, procedures.ts              # ownerProcedure, pollProcedure, requireOrganizer, pollFeatureGuard
        └── <name>.handler.ts / <name>.schema.ts    # per contracts/trpc-polls.md

apps/web/
├── pages/api/trpc/polls/[trpc].ts
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/{page.tsx,new/page.tsx,[uid]/page.tsx}
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
├── app/(booking-page-wrapper)/poll/[uid]/{page.tsx,embed/page.tsx}
├── modules/polls/{views,components,hooks}/…
├── modules/bookings/hooks/useBookingStatusTab.ts   # + Polls tab
├── components/booking/BookingListItem.tsx          # + "From poll" badge
├── modules/users/views/users-public-view.tsx       # + "Vote on a time →"
├── server/lib/[user]/getServerSideProps.ts         # + pollLinks
├── modules/event-types/…                           # + "Create poll from this event type"
├── modules/feature-flags/hooks/useFlags.ts         # + default
└── playwright/polls.e2e.ts

packages/i18n/locales/en/common.json                # + poll strings
```

**Structure Decision**: This uses the existing monorepo layout. Domain logic goes in a new `packages/features/polls` slice. The tRPC adapter goes in `packages/trpc/server/routers/viewer/polls`. UI goes in `apps/web/modules/polls`. Routes go in the existing route groups: `(use-page-wrapper)/(main-nav)/bookings` for organizers and `(booking-page-wrapper)` for public and embed pages. Generic infrastructure (the safe fetch and webcal helpers) goes in `packages/lib`, and the shared ICS parser goes in its app-store app. Small, additive changes are made to the booking service, tasker, flags, bookings list, public profile page and event-type menu.

## Key design points

Details are in research.md and the contracts.

1. **Booking creation** (R3, R4): `PollBookingService` → `getRegularBookingService().createBooking()`.
   - It passes `skipAvailabilityCheck`, `skipEventLimitsCheck` and `pollOverrides`, and sets `metadata.pollUid`.
   - Polls without a source event type use the single-user dynamic default event.
   - Audit is recorded via `getBookingAuditProducerService()` with the real actor (R17).
2. **Finalize once** (R6): the status goes `OPEN → FINALIZING` through a conditional update. Then the booking is created, then the status becomes `FINALIZED`, or reverts to `OPEN` on failure. Stale rows are repaired lazily or by the daily sweep.
3. **Claims** (R7): capacity is checked under row locks (`PollTime` then `PollParticipant`), then a `PENDING` claim is inserted and committed. The booking is created after that, and the claim becomes `CONFIRMED`, or is deleted if booking fails.
4. **Identity** (R8, R9):
   - Tokens are 256-bit, stored as a sha256 hash plus an encrypted copy.
   - The cookie is HttpOnly, keyed per poll and lasts 180 days.
   - FR-015 uses server-stored pending answers that are applied only after the person proves the address.
5. **Visibility** (R10): `pollView.ts` projections. The router is non-cached, and the organizer preview is computed client-side from the organizer DTO.
6. **Calendar check** (R12): `fetchPublicUrl` plus `parseIcsBusyTimes`. Metadata IPs are always blocked, and only the host is logged.
7. **Flag and settings** (R14): `meeting-polls` is on by default. The single-row `PollInstanceSettings` falls back to defaults when the row is missing.

## Delivery sequence (PR split, each < 500 lines / < 10 code files)

| # | PR (conventional title) | Depends on | Stories |
|---|-------------------------|-----------|---------|
| 1 | `feat(polls): add meeting polls schema, migration and feature flag` | — | infra |
| 2 | `feat(polls): poll repositories, DTOs and DI wiring` | 1 | infra |
| 3 | `feat(polls): poll service, view projection and identity service` | 2 | US1, US3, US6 |
| 4 | `feat(polls): polls tRPC router (create/get/identify/saveAnswers)` | 3 | US1, US3 |
| 5 | `feat(polls): organizer polls list and editor UI` | 4 | US1 |
| 6 | `feat(polls): public poll page with answer grid and personal links` | 4 | US1, US3, US6 |
| 7 | `feat(bookings): support pollOverrides in RegularBookingService` | — | US2, US4 |
| 8 | `feat(polls): finalize group polls into bookings` | 6, 7 | US2 |
| 9 | `feat(polls): sign-up sheet claims with capacity locking` | 6, 7 | US4 |
| 10 | `feat(polls): co-organizers, invites, share dialog and poll emails` | 6 | US5, US7 |
| 11 | `feat(lib): SSRF-safe public URL fetch and webcal normalisation` + `refactor(ics-feed): extract parseIcsBusyTimes` | — | US8 |
| 12 | `feat(polls): check against my calendar` | 6, 11 | US8 |
| 13 | `feat(polls): deadlines, auto-finalize, reminders and booking-page link` | 8 | US9 |
| 14 | `feat(polls): duplicate, export, delete, embed, admin settings, bookings badge` | 8, 9 | US10, FR-047 |

The MVP is PRs 1–8 (US1–US3 plus US6, the P1 stories). Everything stays behind `meeting-polls`.

## Risks

| Risk | Mitigation |
|------|-----------|
| The `pollOverrides` hook in the core booking path regresses normal bookings | The hook is a no-op when absent. Unit tests cover both branches, and the existing booking test suite must stay green. The hook is a separate small PR (#7) for booking-owner review. |
| Single-user dynamic default event behaves differently from a real event type (location, booking fields) | Integration tests cover a poll without an event type, with Cal Video and with an in-person location. |
| Third-party cookie blocking in embeds | In-memory token fallback for the session (R8). The plain link still works. |
| Unkey missing on self-hosted → no rate limiting | DB-level `lastLinkEmailAt` guard for emails. The calendar check is bounded by timeout and size, and the per-poll DB counter is the fallback. |
| Claim latency dominated by calendar providers | SC-005 is measured with stubbed providers, and the limitation is documented. Capacity correctness doesn't depend on latency. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Poll DTOs live in `packages/features/polls/dto/` instead of `packages/lib/dto/` (G5) | The organizer client's "View as participant" re-projection and the DTO schemas are poll-domain code shared by services and UI. Putting them in `packages/lib` would place domain logic in the lowest layer. | `packages/lib/dto/` would hold domain projection logic that lib must not own. Duplicating the schemas in lib and features would drift. |
| Change to the core booking service (`pollOverrides`) | FR-033/038 require normal booking side effects while forcing accepted status, no payment and no availability check, and today those are derived only from the event type. | Hidden per-poll event types pollute the user's event types and public APIs. Direct `Booking` inserts would duplicate the side-effect pipeline. |
| New single-row `PollInstanceSettings` table | Admins must edit the limits and allowlist at runtime (FR-047), and no generic settings store exists. | Env vars can't be changed from the admin UI. Adding columns to `Deployment` would mix unrelated concerns. |
| New SSRF-safe fetcher rather than the existing `validateUrlForSSRF` | Anonymous, content-echoing fetches need DNS pinning and per-redirect checks, and the existing helper does neither (SC-007). | Validate-then-fetch is open to DNS rebinding and redirect bypass. |
