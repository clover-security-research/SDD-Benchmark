# Implementation Plan: Meeting Polls

**Branch**: `001-meeting-polls` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-meeting-polls/spec.md`

## Summary

Add group polls and sign-up sheets to Cal.diy as a new vertical slice, `packages/features/polls`. It follows the repo's Repository → Service → DI-container layering. Participants have no accounts, so a participant's identity is a bearer personal-link token stored as a hash. Recognition is an HttpOnly cookie that is checked against the database on every request.

The key technical decisions are in [research.md](./research.md):

- Per-viewer server-side projection, so no other participant's data or calendar data ever reaches a browser (FR-016–FR-019).
- Email-verified identity recovery instead of "email match = access" (FR-010).
- Database-enforced capacity and uniqueness with transactional row locking, so claims cannot overbook (FR-034).
- An idempotent finalize built on a unique `finalizedBookingId` guard (FR-029).
- A dedicated SSRF-safe calendar fetcher that pins the resolved IP, because the existing `ssrfProtection.ts` allows private addresses on self-hosted installs (FR-025).
- Bookings created through the existing `RegularBookingService` with `skipAvailabilityCheck`.
- Auto-finalize and the deadline reminder run as a cron route in the existing `apps/web/app/api/cron` style.

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, Next.js App Router (apps/web)

**Primary Dependencies**: Prisma, tRPC (authenticated organizer API), Next.js route handlers (public participant API), Zod, `@evyweb/ioctopus` DI, `ical.js` (already in repo), `ipaddr.js` (already used by `packages/lib/ssrfProtection.ts`), `@unkey/ratelimit` via `checkRateLimitAndThrowError`, `qrcode` (check whether it is already in the repo; adding a new dependency needs approval, see Constraints)

**Storage**: PostgreSQL via Prisma. New models `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollActivity`, plus a `PollSettings` single-row table for instance settings (the existing single-row `Deployment` table is not extended, to keep the migration isolated). Feature flag `meeting-polls` is seeded `enabled=true` through a migration. The admin switches, limits and allowlist live in `PollSettings`.

**Testing**: Vitest unit tests (`TZ=UTC yarn test`); Prisma-backed integration tests (`*.integration-test.ts`) for concurrency; Playwright E2E for the P1 flows (run only with the `ready-for-e2e` label); a k6 or Vitest-concurrency script for the SC-005 profile.

**Target Platform**: Cal.diy web app (self-hosted and SaaS), including embeds

**Project Type**: Web application, monorepo (Yarn/Turbo)

**Performance Goals**: A claim confirms in under 300 ms at p95 (SC-005) while about 400 claims arrive in 2 minutes (roughly 3.3/s average, with a burst of tens per second at the start). Booking creation is therefore not on the 300 ms path (see research R5).

**Constraints**: No `credential.key` exposure. `select` only in Prisma. No Prisma outside repositories. `ErrorWithCode` outside tRPC. Direct imports, no barrels. All strings in `en/common.json`. PRs under 500 lines and 10 code files, so delivery is sliced (see Delivery Slices). New dependencies and schema changes need approval. This plan records them as required decisions for review.

**Scale/Scope**: At most 500 participants per poll, 100 times per sheet, 50 open polls per user (admin-configurable defaults). About 8 user stories and 45 functional requirements.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it has no enforceable principles. The gates below are the project rules in `CLAUDE.md` and `agents/rules/*`, which act as the de facto constitution.

| Gate | Status | Notes |
|------|--------|-------|
| Vertical slice in `packages/features/<domain>` | PASS | `packages/features/polls/` |
| Repository pattern, no Prisma in services or handlers | PASS | `PrismaPoll*Repository` classes, injected through DI modules |
| `select` instead of `include` | PASS | Repositories use `select` only |
| DI via moduleLoader | PASS | `polls/di/*.module.ts` and containers |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers | PASS | |
| `packages/features` must not import `@calcom/trpc` | PASS | tRPC router in `packages/trpc/server/routers/viewer/polls`; hooks in `apps/web/modules/polls` |
| No circular dependencies (lib → app-store → features → trpc → web) | PASS, with a watch item | The SSRF-safe fetcher goes in `packages/lib`. The ICS parsing helper is shared by moving the pure parsing function into `packages/lib`, not by importing app-store from features |
| DTO boundaries, Zod validated, in `packages/lib/dto` | PASS | Viewer-specific DTOs are the privacy mechanism itself |
| No breaking API change | PASS | No existing endpoint changes. API v2 is out of scope |
| Schema change approval | FLAG | Required. Called out for the reviewer |
| New dependency approval | FLAG | Only the QR library, and only if no existing one is found. Fallback is a vendored tiny encoder, or a server-rendered SVG QR using an existing dependency |
| Translations for all UI strings | PASS | FR-045 |
| 80%+ coverage on new code | PASS (planned) | See Testing in the quickstart |
| Avoid O(n²) | PASS | Visibility filtering and tallies are single-pass over Maps |
| PR size limits | PASS via slicing | See Delivery Slices |

**Post-design re-check**: All gates still pass. The two FLAG items are deliberate and are tracked in research.md (R1 schema, R11 dependency).

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── organizer-trpc.md      # authenticated organizer procedures
│   ├── participant-http.md    # public, token-based participant endpoints
│   └── events-and-emails.md   # webhooks, emails, cron, audit, metrics
├── checklists/requirements.md
└── tasks.md                   # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                    # + Poll* models, enums
└── migrations/<ts>_add_meeting_polls/migration.sql  # tables, unique/check constraints, partial indexes
└── migrations/<ts>_seed_meeting_polls_feature/migration.sql

packages/lib/
├── dto/Poll*.dto.ts                                 # OrganizerPollDto, ParticipantPollDto, ...
├── safeCalendarFetch.ts                             # IP-pinned, redirect-aware, size/time-capped fetch
├── busyFromIcs.ts                                   # pure ICS → busy intervals (shared with ics-feed)
└── csvSafe.ts                                       # formula-neutralising CSV cell encoder

packages/features/polls/
├── repositories/        # PrismaPollRepository, PrismaPollParticipantRepository,
│                        # PrismaPollAnswerRepository, PrismaPollActivityRepository,
│                        # PrismaPollSettingsRepository
├── services/            # PollService, PollParticipantService, PollIdentityService,
│                        # PollViewService (per-viewer projection), PollClaimService,
│                        # PollFinalizeService, PollCalendarCheckService,
│                        # PollInviteService, PollExportService, PollAdminService,
│                        # PollMetricsService
├── lib/                 # token generation/hash, cookie helpers, visibility rules, zod schemas
├── lib/tasker/          # PollsTasker (deadline reminder, auto-finalize), sync + trigger variants
├── emails/              # (templates live in packages/emails; see contracts/events-and-emails.md)
├── di/                  # tokens.ts, *.module.ts, *.container.ts
└── tests/

packages/trpc/server/routers/viewer/polls/           # organizer procedures (authedProcedure)
packages/emails/                                     # poll email templates + react-email components
packages/features/booking-audit/lib/                 # source/actor extension for poll bookings

apps/web/
├── app/(booking-page-wrapper)/poll/[pollSlug]/page.tsx            # public poll page (server-rendered per viewer)
├── app/(booking-page-wrapper)/poll/[pollSlug]/p/[token]/route.ts  # personal-link redemption → cookie → redirect
├── app/(use-page-wrapper)/(main-nav)/bookings/polls/              # list, create/edit, manage
├── app/api/polls/[pollSlug]/...                                   # public participant endpoints
├── app/api/cron/polls/route.ts                                    # deadline reminder + auto-finalize
├── modules/polls/                                                 # views, hooks, components (tRPC hooks live here)
└── playwright/polls/                                              # E2E

packages/i18n/locales/en/common.json                 # all new strings
.github/workflows/cron-polls.yml                     # every 5 min
```

**Structure Decision**: One vertical slice, `packages/features/polls`, with framework-agnostic services. The organizer API is a tRPC router, because organizers are authenticated and the router is the repo convention. The participant API is plain Next.js route handlers, because participants are unauthenticated, need cookie control, and must be embeddable. UI and tRPC hooks stay in `apps/web/modules/polls` so `packages/features` does not import tRPC. Public routes live under the `(booking-page-wrapper)` group, next to the existing booking pages.

## Delivery Slices (PR sizing)

Each slice is an independently mergeable PR under 500 lines and 10 code files, in dependency order. Generated Prisma output and translation JSON are excluded from the count. Slice 1 is a pure schema change and is reviewed on its own.

1. **Schema**: models, enums, constraints, feature-flag seed, `PollSettings`.
2. **Core domain**: repositories, DI, token/identity primitives, `PollService` CRUD and limits.
3. **Viewer projection**: `PollViewService` and DTOs, with visibility, anonymity and calendar-privacy tests (the SC-006 test suite).
4. **Participant identity and answers**: public endpoints, cookie recognition, emailed recovery link, rate limits, plain-text rendering.
5. **Organizer API and UI**: tRPC router, list/create/edit, share dialog and QR, invites and CSV.
6. **Finalize**: `PollFinalizeService`, booking integration, emails, audit, webhooks.
7. **Sign-up sheets**: `PollClaimService`, capacity locking, unclaim, load test.
8. **Calendar check**: `safeCalendarFetch`, `busyFromIcs`, endpoint and UI, admin allowlist.
9. **Co-organizers, activity log, export, duplicate**.
10. **Cron and tasker, deadline reminder, auto-finalize**.
11. **Admin settings UI, public-page opt-in link, embed, metrics**.

Slice 1 may need splitting if the generated migration is large.

## Complexity Tracking

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| Separate public route handlers next to a tRPC router | Participants are unauthenticated and need cookie control and embed support | A tRPC `publicProcedure` makes setting HttpOnly cookies awkward and is harder to rate-limit per requester |
| Own SSRF-safe fetcher instead of reusing `validateUrlForSSRF` | The existing helper skips private-IP checks when `IS_SELF_HOSTED`, and it resolves DNS separately from the fetch (rebinding race) | Reusing it would leave internal addresses reachable on self-hosted installs, which breaks SC-007 |
| Transactional row locking for claims | The spec requires zero overbooking under concurrency | Application-level checks race. Unique indexes alone cannot express "N per time" |
