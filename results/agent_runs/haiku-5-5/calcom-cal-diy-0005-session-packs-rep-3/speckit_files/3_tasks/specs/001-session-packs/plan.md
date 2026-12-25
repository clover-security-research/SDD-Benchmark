# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-session-packs/spec.md`

## Summary

Hosts sell a fixed number of sessions (a "pack") at one price, valid for a period, across one or more covered event types. Buyers pay once on a public sales page with the host's existing payment method, then book covered event types by entering only their email. Each booking claims exactly one session from the purchase; cancellations and host "request reschedule" return it; reschedules carry it over.

Technical approach (details in [research.md](./research.md)):

- **Data**: new Prisma models for packs, covered event types, purchases, members and session uses. Purely additive (FR-039).
- **Concurrency**: a session is claimed by a conditional atomic update (`sessionsUsed < sessionsSold`, active, unexpired) inside the same database transaction that creates the booking. A rollback therefore returns the claim, and sessions used can never exceed sessions sold (FR-013, SC-003).
- **Return once**: a session return only happens on a `USED -> RETURNED` status transition; repeated cancellations are no-ops (FR-024, FR-027).
- **Domain code**: a vertical slice in `packages/features/session-packs/` with repositories, services, DI modules and tokens, following `patterns-dependency-injection`.
- **Integration points**: a small, optional pack branch in the existing booking create, cancel, reschedule, request-reschedule, recurring and seated-booking paths. Event-type settings continue to apply (FR-020).
- **Payments**: a purchase is created as `PENDING_PAYMENT`, checked out through the host's installed payment app, and activated by the existing payment-success handling (FR-009, FR-010). This is the highest-risk integration and is spiked first (see research.md R-2).
- **Rollout**: a single `Feature` row (`session-packs`), off by default (FR-037).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version pinned by the monorepo (`.nvmrc`/`engines`)

**Primary Dependencies**: Next.js 13+ App Router (`apps/web`), tRPC (`packages/trpc`), Prisma ORM, `@evyweb/ioctopus` DI (`packages/features/di`), Zod, React with Tailwind and `@calcom/ui`, existing email templates (`packages/emails`), Trigger.dev via the Tasker pattern (`patterns-trigger-dev`)

**Storage**: PostgreSQL via Prisma. New tables only (see [data-model.md](./data-model.md)). Migrations in `packages/prisma/migrations/`.

**Testing**: Vitest for unit and integration tests (`vitest.config.mts`, `*.integration-test.ts` naming as used in `packages/features/flags`), run with `TZ=UTC yarn test`. Concurrency tests run against a real PostgreSQL (SC-003). Playwright for the booking-form flow only if the `ready-for-e2e` label is used.

**Target Platform**: Web application and booking embed (spec: out of scope for platform atoms and the public API in v1)

**Project Type**: Monorepo feature across `packages/prisma`, `packages/features`, `packages/trpc`, `packages/emails`, `packages/i18n` and `apps/web`

**Performance Goals**: Email lookup in the booking form is one indexed query on the normalized email (p95 under 200 ms on the booker's lookup, consistent with the existing slot endpoints). Claim and return are single-row conditional updates. No per-slot or per-busy-time loops over purchases (`performance-avoid-quadratic`).

**Constraints**:
- No `credential.key` in any response or query (`CLAUDE.md`).
- The manage code is a secret: stored only as a hash, never returned by lookups or public pages (FR-038).
- Lookups disclose only title, host name, sessions left and expiry (FR-015, SC-005).
- Existing booking, event type and payment records are not altered (FR-039).
- Feature is off unless the `session-packs` flag is enabled (FR-037).

**Scale/Scope**: Per host, tens of packs; per pack, many purchases; per purchase, up to 5 members (FR-029) and up to 100 sessions (FR-002). Multi-practitioner instances with several hundred covered event types at most.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles only), so it defines no gates. The gates below are taken from the repository's `CLAUDE.md` and `agents/rules/`. This is recorded as decision D-1 in research.md.

| Gate | Source | Status | Notes |
|------|--------|--------|-------|
| Vertical slice under `packages/features/session-packs/` | `architecture-vertical-slices` | PASS | Domain code lives in one feature folder. |
| No barrel imports | `quality-avoid-barrel-imports` | PASS | Direct source-file imports only. |
| Repositories hold data access only; no business logic | `data-repository-pattern`, `data-repository-methods` | PASS | Claim, return and lifecycle rules live in services. Repository names have no entity prefix (`findById`, `findByEmailIncludeMembers`). |
| Prisma use via `select`, never `include` | `data-prefer-select-over-include` | PASS (to enforce) | Every query in the plan uses explicit `select`. |
| DI via `bindModuleToClassOnToken` and containers | `patterns-dependency-injection` | PASS | Tokens, modules and containers are planned for each service. |
| Errors: `ErrorWithCode` outside tRPC, `TRPCError` only in routers | `quality-error-handling` | PASS | Services throw `ErrorWithCode`; tRPC handlers rely on `errorConversionMiddleware`. |
| `features` does not import `@calcom/trpc` | `architecture-features-modules` | PASS | tRPC hooks live in `apps/web/modules/session-packs/`. |
| No circular package dependencies | `architecture-circular-dependencies` | PASS | `features` depends on `lib`, `prisma` and `app-store`. `trpc` and `web` depend on `features`. Booking code calls into the new session-packs service, which does not import booking internals. |
| Feature behind a flag, no breaking API changes | `api-no-breaking-changes`, `data-prisma-feature-flags` | PASS | Booking input gets only an optional field. Feature seed migration created. |
| Migrations additive | FR-039 | PASS | Only new tables and an insert into `Feature`. |
| Schema change needs approval | `CLAUDE.md` "Ask first" | GATE OPEN | Approval is required before implementing T-phase work on `schema.prisma`. The plan is complete without it, but implementation must not start on the schema until approved. See D-5. |
| Test coverage near 80%+ for new code | `testing-coverage-requirements` | PLANNED | Unit tests for services and lib, integration tests for claim/return concurrency. |
| Small PRs (under 500 lines and 10 files) | `CLAUDE.md`, `quality-pr-creation` | GATE OPEN | The full feature is far larger than one PR. Delivery is split into six ordered PRs in the Phasing section below. |
| Biome, type-check before push | `CLAUDE.md` | PLANNED | `yarn type-check:ci --force` and `yarn biome check --write .` per PR. |
| Translations for UI strings | `CLAUDE.md` | PLANNED | All new strings go to `packages/i18n/locales/en/common.json`. |
| Permission checks in `page.tsx`, not `layout.tsx` | `CLAUDE.md` | PLANNED | Host pages and manage page check ownership or the manage code in `page.tsx`. |
| Comments explain why only | `quality-code-comments` | PLANNED | Applies to all new code. |

**Result**: No unjustified violations. Two gates stay open by design (schema approval, PR size), and both are handled in the Phasing section and D-5.

**Re-check after Phase 1 design**: PASS. The data model and contracts keep all reads on `select`, keep the manage code hashed, keep the lookup response to the four allowed fields, and place tRPC hooks in `apps/web`.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions D-1..D-n and spikes R-1..R-n
├── data-model.md        # Phase 1 output: entities, fields, indexes, state transitions
├── quickstart.md        # Phase 1 output: how to run and validate end to end
├── contracts/           # Phase 1 output
│   ├── trpc-session-packs.md          # Host (viewer) tRPC procedures
│   ├── public-session-packs.md        # Public sales page, checkout, lookup, manage
│   └── booking-input-session-pack.md  # Additive field on booking create input and webhook payload
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, NOT by /speckit-plan
```

### Source Code (repository root)

Single-feature monorepo change. The layers below follow the repository's existing structure.

```text
packages/prisma/
├── schema.prisma                                    # + SessionPack*, enums, Feature seed via migration (GATED, see D-5)
└── migrations/<ts>_add_session_packs/migration.sql  # tables and indexes
└── migrations/<ts>_seed_session_packs_feature/migration.sql  # INSERT Feature 'session-packs' enabled=false

packages/features/session-packs/                     # vertical slice, framework-agnostic
├── di/
│   ├── tokens.ts
│   ├── SessionPackRepository.module.ts
│   ├── SessionPackPurchaseRepository.module.ts
│   ├── SessionPackSessionUseRepository.module.ts
│   ├── SessionPackService.module.ts
│   ├── SessionPackPurchaseService.module.ts
│   ├── SessionPackBookingService.module.ts          # claim / return / lookup used by booking flows
│   ├── SessionPackService.container.ts
│   ├── SessionPackPurchaseService.container.ts
│   └── SessionPackBookingService.container.ts
├── repositories/
│   ├── PrismaSessionPackRepository.ts
│   ├── PrismaSessionPackPurchaseRepository.ts
│   └── PrismaSessionPackSessionUseRepository.ts
├── services/
│   ├── SessionPackService.ts                        # host CRUD, archive, delete-if-no-purchases, Valid-for changes
│   ├── SessionPackPurchaseService.ts                # create pending, activate, manual add, close, adjust, members
│   ├── SessionPackBookingService.ts                 # lookup by email, claim, return, carry-over
│   └── SessionPackNotificationService.ts            # purchased / running-low / expiring email dispatch
├── lib/
│   ├── normalizeEmail.ts
│   ├── manageCode.ts                                # generate (>=16 chars) and hash
│   ├── sessionsLeft.ts
│   └── tasker/                                      # Tasker pattern per patterns-trigger-dev
│       ├── types.ts
│       ├── SessionPackTasker.ts
│       ├── SessionPackTriggerTasker.ts
│       ├── SessionPackSyncTasker.ts
│       ├── SessionPackTaskService.ts
│       └── trigger/{config.ts,schema.ts,expiring-and-low-balance.ts}
├── components/                                      # Booker "Your sessions" panel (no tRPC imports)
│   └── SessionPackPanel.tsx
├── dto/                                             # SessionPackDto, SessionPackPurchaseDto, lookup DTOs (packages/lib/dto/ per data-dto-boundaries)
└── types.ts

packages/lib/dto/
└── SessionPackDto.ts                                # Shared DTOs and string-literal status unions

packages/features/bookings/
├── lib/bookingCreateBodySchema.ts                   # + optional sessionPackPurchaseId
├── lib/service/RegularBookingService.ts             # pack branch: claim inside the booking transaction, carry-over on reschedule
├── lib/service/RecurringBookingService.ts           # cap occurrences at balance; claim per occurrence
├── lib/handleCancelBooking.ts                       # return session once on cancel (client, host, system)
├── lib/handleSeats/create/createNewSeat.ts          # claim per seat inside existing FOR UPDATE transaction
├── lib/handleSeats/cancel/cancelAttendeeSeat.ts     # return session for seat cancellation (if seat used a pack)
└── di/*                                             # no new booking-internal DI; consume SessionPackBookingService via its container

packages/features/bookings/lib/payment/
└── sessionPackPayment.ts                            # only if R-2 spike says the existing payment service needs a purchase-level entry point

packages/trpc/server/routers/viewer/sessionPacks/
├── _router.tsx
├── list.handler.ts, create.handler.ts, update.handler.ts, archive.handler.ts, delete.handler.ts
├── purchases.handler.ts, addManualPurchase.handler.ts, closePurchase.handler.ts, adjustSessions.handler.ts
└── schemas/*.schema.ts

packages/trpc/server/routers/publicViewer/sessionPacks/   # or equivalent public router (sales page, checkout start, lookup)
├── _router.tsx
└── getSalesPage.handler.ts, startCheckout.handler.ts, lookupByEmail.handler.ts, getManagePage.handler.ts, addMember.handler.ts, removeMember.handler.ts

packages/emails/templates/
├── session-pack-purchased-email.ts
├── session-pack-running-low-email.ts
├── session-pack-expiring-email.ts
└── booking emails                                   # "Paid with pack" block replaces payment block for pack bookings

packages/i18n/locales/en/common.json                 # all new UI strings

apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx   # public sales page (permission/visibility check here)
apps/web/app/(booking-page-wrapper)/packs/manage/[code]/page.tsx   # manage page; code verified in page.tsx
apps/web/app/(use-page-wrapper)/packs/page.tsx                    # host Packs area list (feature flag check in page.tsx)
apps/web/app/(use-page-wrapper)/packs/[id]/page.tsx               # editor
apps/web/app/(use-page-wrapper)/packs/[id]/holders/page.tsx       # Holders view

apps/web/modules/session-packs/
├── hooks/                                           # all tRPC hooks live here, not in packages/features
├── views/                                           # PacksListView, PackEditorView, ValidForPicker, HoldersView, ManageView
└── components/                                      # web-only UI
```

**Structure Decision**: Vertical slice in `packages/features/session-packs/` for all domain logic, with thin integration hooks in `packages/features/bookings/` (the only existing code that changes behaviour), tRPC routers in `packages/trpc/`, React views and hooks in `apps/web/modules/session-packs/`, and route files in `apps/web/app/`. The repository layer is the only place that touches Prisma for pack data. This matches the existing `packages/features/calendars` and `packages/features/bookings` layouts.

## Phasing and PR split

The full feature exceeds the PR limits in `CLAUDE.md` (500 lines, 10 code files). It ships as six ordered PRs, each merged behind the `session-packs` flag (off by default).

| PR | Scope | Depends on |
|----|-------|-----------|
| 1 | Schema, migrations (tables + flag seed), `normalizeEmail`, `manageCode`, repositories and the claim/return primitives, with integration tests for concurrency (SC-003, SC-004). **Requires schema approval (D-5).** | none |
| 2 | Host management: `SessionPackService`, tRPC `viewer/sessionPacks`, Packs list and editor, Valid-for picker (FR-001..008) | 1 |
| 3 | Purchase path: pending purchase, checkout via payment app (R-2), activation on payment success, manual add, "pack purchased" email, sales page (FR-009..011, FR-034, FR-005) | 1, 2 |
| 4 | Booking with a pack: lookup, "Your sessions" panel, claim in create, pack branch for seats and recurring (FR-014..022) | 1, 3 |
| 5 | Cancel, reschedule, request-reschedule return and carry-over, booking-email "Paid with pack" block, webhook field (FR-023..028, FR-035) | 4 |
| 6 | Members and manage page, host Holders view, adjustments and closure, running-low and expiring jobs (FR-012, FR-029..032, FR-036) | 3, 4 |

The spike R-2 (payment flow) and the concurrency test in PR 1 are done first, because they can change the design.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New domain package with a Repository, Service and DI modules for each entity | Pack state changes under concurrency from several booking paths. The claim rule has to live in one place, not be copied into each booking path. | Inline checks in `RegularBookingService` (already 2,692 lines) would spread the claim rule across create, seats and recurring paths and make the FR-013 guarantee hard to test. |
| Separate Tasker for jobs | Running-low, expiring and purchased emails must not block booking or checkout, and the repository already uses Trigger.dev with a sync fallback. | Sending the emails inline would add latency and failure modes to the booking transaction. |
| Schema change to `schema.prisma` | Feature needs new persistent entities. No existing table can express a pack or a session use without overloading `Payment` or `Booking`. | Overloading `Payment` (which requires `bookingId`) would make a pack purchase look like a booking payment and would break the existing payment queries. |
