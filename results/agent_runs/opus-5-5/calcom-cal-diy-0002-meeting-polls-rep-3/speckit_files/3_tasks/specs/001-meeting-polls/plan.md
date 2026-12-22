# Implementation Plan: Meeting Polls — find a time with a group

**Branch**: `001-meeting-polls` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add Meeting Polls to Cal.diy. A signed-in owner proposes 1–10 times. Participants without an account answer Yes / If need be / No, and the owner (or a co-organizer without an account) books the winning time as a normal Cal.diy booking. Sign-up sheets turn each participant's claim into its own booking, with exact per-time and per-participant limits under concurrency. Participants can pre-fill answers from a calendar subscription link.

Technical approach (details in [research.md](./research.md)):

- **New vertical slice** `packages/features/polls` (repositories, services, pure lib, DI modules, tasker tasks), a **new tRPC router** `viewer.polls`, **App Router pages** `/bookings/polls/*` and `/poll/[uid]` (+ `/embed`), and new Prisma models `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollClaim`, `PollComment`, `PollActivity`, `PollInstanceSettings` and `PollRateLimit`.
- **Bookings come from the existing `RegularBookingService`**, through a small typed `pollBooking` meta context (forced accepted, no payment, availability and limits skipped, poll title, named guests, `metadata.pollUid`). Unclaim uses the existing `BookingCancelService`.
- **The spec's security deviations from the PRD are built into the design**:
  - Identity is proven only by personal-link token, remembered-browser cookie or a verified session.
  - Visibility is enforced by a pure per-viewer projector over the data.
  - Owner conflicts go only to organizers.
  - Caching is per snapshot version, never per projected payload.
  - Calendar checks use a new strict SSRF-safe fetcher (validation at the socket on every redirect hop, plus an admin allowlist), because the existing `validateUrlForSSRF` allows private networks on self-hosted instances.
  - Finalize uses an idempotent conditional status transition, and claims use row-locked reservation.
  - Rate limits are DB-backed, so they work without Unkey.
  - The audit records the real actor.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js 22; React 18.2 and Next.js 16 (App Router for new pages)

**Primary Dependencies**: Prisma (PostgreSQL), tRPC, zod, next-auth session, `ical.js` 1.5.0 (existing), `ipaddr.js` 2.3.0 (existing), `qrcode` 1.5.1 (existing, apps/web), `@evyweb/ioctopus` DI (existing), existing legacy Tasker, `@calcom/emails`, `@calcom/embed-core`. **No new npm dependencies.**

**Storage**: PostgreSQL through Prisma. One schema migration (9 models, 9 enums) and one feature-flag seed migration. Optional Redis (existing `RedisService`) for a 10 s snapshot cache.

**Testing**: Vitest unit and service tests (`TZ=UTC yarn test`), Vitest DB integration tests (`VITEST_MODE=integration yarn test`, `*.integration-test.ts`), Playwright E2E (`apps/web/playwright/polls.e2e.ts`), and a load script for SC-004.

**Target Platform**: Self-hosted and hosted Cal.diy web app (Linux server, Node 22). Participant UI on modern desktop and mobile browsers, including inside third-party iframes (embed).

**Project Type**: Web application inside an existing Yarn/Turbo monorepo (`apps/web` + `packages/*`).

**Performance Goals**: Claim p95 under 300 ms with about 400 claimants in 2 minutes on one instance (SC-004). Poll page data at most 10 s stale and fresh after every save (FR-023). Projection and conflict matching O(n log n) or better (no O(n²) over participants × times beyond the inherent answer grid).

**Constraints**: Zero over-allocation of claims; exactly one booking per finalize; tokens of at least 128 bits, never logged or exported; calendar check at most 10 s, 5 MB and 5 redirects, no private/loopback/metadata destinations unless allowlisted; inputs limited (name ≤ 100, email ≤ 254, comment ≤ 2,000, description ≤ 5,000); polls unlisted and `noindex`; PRs under 500 lines and 10 code files each.

**Scale/Scope**: Defaults of 50 open polls per user and 500 participants per poll (admin-configurable), 1–10 times per poll, 10 user stories, 50 functional requirements, about 6 email templates, about 25 tRPC procedures, about 7 pages and views.

No `NEEDS CLARIFICATION` items remain. Every unknown was resolved in [research.md](./research.md) (R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an **unratified template** (placeholders only), so no constitution principles can be violated. Per research R1, the gates below are the repository's binding rules from `CLAUDE.md` and `agents/rules/`.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---------------|:-----------:|:-----------:|----------|
| G1 | Vertical slices; features must not import trpc or web (`architecture-vertical-slices`, `architecture-features-modules`, `architecture-circular-dependencies`) | PASS | PASS | All domain code in `packages/features/polls`; tRPC hooks only in `apps/web/modules/polls`; `packages/lib/safeFetch` imports nothing from features or app-store; `features → app-store` (shared ICS parser) is an allowed direction |
| G2 | Repositories are the only Prisma users and hold no business logic; DI with `moduleLoader`; no static repository methods (`data-repository-pattern`, `patterns-dependency-injection`) | PASS | PASS | `Prisma*Repository` classes + `di/*.module.ts` + `*.container.ts`; rules live in services and pure lib |
| G3 | DTOs in `packages/lib/dto`, string-literal unions, no Prisma types in the UI (`data-dto-boundaries`) | PASS | PASS | `PollDto.ts`; [contracts/poll-view-dto.md](./contracts/poll-view-dto.md) |
| G4 | `select` over `include`; never expose `credential.key` | PASS | PASS | Repository methods `select` explicit fields; conflict lookup reuses `CalendarManager` (credentials stay server-side) |
| G5 | `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS | New `ErrorCode` members listed in [contracts/trpc-polls-router.md](./contracts/trpc-polls-router.md) |
| G6 | No `as any`, `import type`, no barrel imports, Biome | PASS | PASS | Enforced in review and CI |
| G7 | Performance: no O(n²), date-fns or native Date in hot paths (`performance-*`) | PASS | PASS | Sweep-based overlap matching; Map-based projection; one `DISTINCT ON` query for FR-041 |
| G8 | Security: unguessable ids and tokens, SSRF protection, rate limits, escaping, CSV injection (spec SC-005/SC-006) | PASS | PASS | Research R6, R7, R9, R11, R19 |
| G9 | Tests: 80%+ coverage for new code (`testing-coverage-requirements`) | PASS | PASS | Research R22, [quickstart.md](./quickstart.md) |
| G10 | i18n for all UI strings; permission checks in `page.tsx` | PASS | PASS | `poll_*` keys in `en/common.json`; flag and owner checks in each `page.tsx` |
| G11 | Ask first for schema changes, cross-package changes and new dependencies (`CLAUDE.md` Boundaries) | ⚠ JUSTIFIED | ⚠ JUSTIFIED | Nobody is available to ask. The spec requires new persistent entities and integration with bookings, emails, embeds and the app store. No new dependencies are added. See Complexity Tracking |
| G12 | PR size under 500 lines and 10 code files (`CLAUDE.md`) | ⚠ PLAN REQUIRED | PASS (via split) | The feature is far larger than one PR; it is delivered as the ordered PR stack below |
| G13 | No breaking API changes (`api-no-breaking-changes`) | PASS | PASS | Only additive: optional `CreateBookingMeta.pollBooking`, optional `BookingAuditContext.pollUid`, new router, new flag. API v2 out of scope (spec non-goal) |

**Result**: the gates pass. G11 and G12 are handled through the justification and the PR stack below; there are no unjustified violations.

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
│   ├── calendar-check.md
│   └── web-routes-embed-emails.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + Poll* models/enums, back-relations on User, EventType, Booking
└── migrations/
    ├── <ts>_add_meeting_polls/migration.sql
    └── <ts>_seed_meeting_polls_feature/migration.sql

packages/lib/
├── dto/PollDto.ts                                  # all poll DTOs (string-literal unions)
├── errorCodes.ts                                   # + Poll* error codes
├── ssrfProtection.ts                               # export isPrivateIP/isBlockedHostname/isCloudMetadataEndpoint (reuse)
└── safeFetch/
    ├── fetchUntrustedUrl.ts                        # strict fetcher: socket-level IP check, manual redirects, limits
    ├── allowlist.ts                                # hostname / *.suffix / CIDR matching
    └── fetchUntrustedUrl.test.ts

packages/app-store/ics-feedcalendar/lib/
├── parseIcsBusyTimes.ts                            # extracted from CalendarService.getAvailability (shared, FR-025)
├── parseIcsBusyTimes.test.ts
└── CalendarService.ts                              # now delegates parsing to parseIcsBusyTimes

packages/features/polls/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaPollRepository.ts                     # poll + times + snapshot read, FINALIZING transition, FR-041 query
│   ├── PrismaPollParticipantRepository.ts
│   ├── PrismaPollClaimRepository.ts                # FOR UPDATE reservation tx
│   ├── PrismaPollCommentRepository.ts
│   ├── PrismaPollActivityRepository.ts
│   ├── PrismaPollSettingsRepository.ts
│   └── PrismaPollRateLimitRepository.ts
├── services/
│   ├── PollService.ts                              # create/update/close/duplicate/delete, limits, deadline tasks
│   ├── PollAccessService.ts                        # resolveViewer (session / token / cookie / verified email)
│   ├── PollViewService.ts                          # snapshot (cached by version) → projector
│   ├── PollParticipationService.ts                 # saveRow rule set, requestLink, invite, setRole, resetLink, comments
│   ├── PollFinalizationService.ts                  # finalize, autoFinalize
│   ├── PollSignupService.ts                        # claim / unclaim
│   ├── PollBookingAdapter.ts                       # RegularBookingService / BookingCancelService + audit actor
│   ├── PollConflictService.ts                      # owner conflicts (organizers only)
│   ├── PollCalendarCheckService.ts                 # link + connected-calendar checks
│   ├── PollExportService.ts
│   └── PollNotificationService.ts                  # wraps poll-email-service
├── lib/                                            # pure, unit-tested, browser-safe where noted
│   ├── projectPollForViewer.ts                     # (browser-safe) FR-020/021
│   ├── rowSaveRules.ts
│   ├── parseInviteList.ts
│   ├── selectAutoFinalizeTime.ts
│   ├── claimLimits.ts
│   ├── pollTokens.ts                               # generate / hash / encrypt; cookie name
│   ├── buildPollCsv.ts                             # formula neutralisation
│   └── classifyNonCalendar.ts
└── tasker/
    ├── pollDeadline.ts
    └── pollDeadlineReminder.ts

packages/features/bookings/lib/
├── dto/types.d.ts                                  # + CreateBookingMeta.pollBooking (optional)
└── service/RegularBookingService.ts                # honour pollBooking (accepted, no payment, title, guest names, metadata)

packages/features/booking-audit/lib/dto/types.ts    # + BookingAuditContext.pollUid (optional)
packages/features/flags/config.ts                   # + "meeting-polls"
packages/features/tasker/{tasker.ts,tasks/index.ts} # + pollDeadline, pollDeadlineReminder

packages/emails/
├── poll-email-service.ts
├── templates/poll-*.ts                             # 6 BaseEmail classes
└── src/templates/Poll*Email.tsx                    # React bodies

packages/trpc/server/routers/viewer/
├── polls/_router.tsx + <procedure>.handler.ts/.schema.ts + middlewares (feature, viewer, organizer, owner)
├── admin/_router.ts                                # + pollSettings.get/update
└── _router.tsx                                     # mount polls
packages/trpc/react/shared.ts                       # + "polls" endpoint
apps/web/pages/api/trpc/polls/[trpc].ts

apps/web/app/
├── (use-page-wrapper)/(main-nav)/bookings/polls/{page.tsx,new/page.tsx,[uid]/page.tsx}
├── (use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx
└── (booking-page-wrapper)/poll/[uid]/{page.tsx,embed/page.tsx}
apps/web/modules/polls/{views,components,hooks}/…
apps/web/modules/bookings/…                         # "Polls" tab + "From poll" badge
apps/web/modules/users/views/users-public-view.tsx  # "Vote on a time →"
apps/web/server/lib/[user]/getServerSideProps.ts    # FR-041 lookup
apps/web/modules/event-types/…                      # "Create poll from this event type" menu item
apps/web/playwright/polls.e2e.ts

packages/embeds/embed-core/src/embed.ts             # + <cal-poll> custom element
packages/i18n/locales/en/common.json                # + poll_* strings
```

**Structure Decision**: Use the existing monorepo layout without new packages. Domain logic goes in a new `packages/features/polls` slice, web-only code in `apps/web/modules/polls` and `apps/web/app`, the strict fetcher in `packages/lib/safeFetch` (domain-agnostic, reusable), and the shared ICS parser in the ICS Feed app it was extracted from.

## Delivery plan: PR stack (G12)

Each PR stays under about 500 changed code lines and 10 code files, is mergeable on its own, and is hidden behind the `meeting-polls` flag until PR 13. Order follows dependencies:

1. **Schema**: Prisma models, enums, migration, flag seed, `AppFlags` entry.
2. **Safe fetch**: `packages/lib/safeFetch/*` + tests; export helpers from `ssrfProtection.ts`.
3. **ICS parser extraction**: `parseIcsBusyTimes` + ICS Feed app refactor + tests (no behaviour change).
4. **Repositories and DI**: all `Prisma*Repository` classes, DI modules, rate-limit upsert, integration tests.
5. **Pure lib**: projector, row-save rules, invite parsing, CSV, auto-finalize selection, claim limits, tokens + unit tests; `PollDto.ts`.
6. **Booking integration**: `CreateBookingMeta.pollBooking` in `RegularBookingService`, `BookingAuditContext.pollUid`, `PollBookingAdapter` + tests.
7. **Core services**: `PollService`, `PollAccessService`, `PollViewService`, `PollParticipationService` + tests.
8. **Finalize and sign-up**: `PollFinalizationService`, `PollSignupService`, concurrency integration tests, tasker tasks.
9. **Calendar features**: `PollCalendarCheckService`, `PollConflictService`, `PollExportService`.
10. **Emails**: `poll-email-service`, 6 templates, `PollNotificationService`.
11. **tRPC**: `viewer.polls` router + middlewares + admin `pollSettings` + endpoint registration.
12. **Organizer UI**: list, editor (week view), management panel, finalize, invite, share/QR, admin settings page.
13. **Participant UI**: poll page, sign-up sheet, calendar-check dialog, comments, View as participant, i18n.
14. **Integrations**: bookings tab and badge, `/<username>` link, event-type menu item, `<cal-poll>` embed, E2E.

If a PR goes over the limit during implementation, split it by sub-component, never by bundling unrelated work.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G11: schema change without asking first (9 models) | The spec's entities (Poll, Proposed Time, Participant, Answer, Comment, Activity, Instance Settings) need persistence. `PollClaim` gives atomic sign-up limits and `PollRateLimit` gives rate limits that work without Unkey | Storing polls as JSON on `Booking`/`EventType` cannot enforce uniqueness (one row per email), row locks or indexes; Unkey-only rate limits are a no-op on most self-hosted instances |
| G11: cross-package changes (bookings, booking-audit, app-store, embeds, emails, lib) | FR-034/039/044/045 require the **normal** booking process, emails, webhooks and audit; FR-025 requires ICS-parser parity; FR-048 requires the existing embed | A separate booking writer would duplicate EventManager, emails and webhooks and drift from them; a separate ICS parser would break "a link working in one works in the other" |
| New strict fetcher next to `validateUrlForSSRF` | The existing helper allows private IPs and HTTP on self-hosted instances, allows requests on DNS failure, and validates DNS separately from the connection (rebinding). An anonymous-facing fetcher needs stricter, socket-level checks plus an allowlist | Changing `validateUrlForSSRF` globally would break self-hosted internal webhooks that rely on the permissive behaviour |
| G12: feature larger than one PR | Scope is set by an approved PRD with 50 FRs | Handled by the 14-PR stack above rather than by cutting scope |
