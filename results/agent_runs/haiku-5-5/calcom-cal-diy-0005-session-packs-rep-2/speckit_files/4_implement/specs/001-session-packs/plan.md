# Implementation Plan: Session Packs

**Branch**: `001-session-packs` (spec directory name; no git branch is created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-session-packs/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 output is in [research.md](./research.md), Phase 1 output in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Session Packs let a host sell a fixed number of sessions (1 to 100) for a price, valid for 30 to 730 days (or no expiry), that can be spent on booking any of a set of covered event types. A buyer books by entering their email on the booking form, with no account or code. Each booking uses exactly one session (or one per seat or recurring occurrence) through an atomic, conditional decrement on the purchase row.

Technical approach, in one paragraph: a new vertical slice `packages/features/session-packs/` holds repositories, services and DI modules, following the existing `packages/features/*` pattern. Purchase and redemption state is kept in new Prisma tables, linked to `Booking` but not to `Payment` (whose `bookingId` is required). Session consumption is a single `UPDATE ... WHERE sessionsUsed < sessionsTotal AND status = 'ACTIVE' AND expiresAt > now() RETURNING` statement, which satisfies FR-022 and SC-003 without explicit locks. Checkout reuses each payment app's existing credentials and amount, with a payment reference stored on the purchase. Host and booker surfaces go through tRPC routers in `packages/trpc/server/routers/viewer/sessionPacks/` and UI in `apps/web/modules/session-packs/`. The whole feature is gated by a `session-packs` row in the `Feature` table, seeded by migration and off until GA. Emails use the existing `packages/emails` templates. Expiry and low-balance reminders run as a Trigger.dev scheduled task using the Tasker pattern.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version as pinned in the repo root `package.json`

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), `@evyweb/ioctopus` DI (`packages/features/di`), Trigger.dev (`@trigger.dev/sdk`) for scheduled tasks, Zod for payload validation, existing payment apps (`packages/app-store/stripepayment`, `paypal`, `alby`, `hitpay`, `btcpayserver`). No new dependencies are planned.

**Storage**: PostgreSQL via Prisma. Four new tables (see data-model.md) plus additive columns or metadata on `Booking`. No changes to existing table semantics.

**Testing**: Vitest for unit and integration tests (`TZ=UTC yarn test`, with `*.integration-test.ts` for DB-backed tests such as the atomic-consumption race), Playwright for the booking-form and sales-page E2E flows (`apps/web/playwright`, run only with the `ready-for-e2e` label per CI rules).

**Target Platform**: Web application and embed (`apps/web`, `packages/embeds`). Server-side Node runtime for tRPC and Trigger.dev tasks.

**Project Type**: Web application inside a Yarn/Turbo monorepo (feature package + tRPC router + Next.js UI).

**Performance Goals**: Email lookup for the "Your sessions" panel is one indexed query (by normalized email) returning a bounded number of purchases (at most 20 per email). The panel must not add a visible delay to the booking form. Pack consumption is one round trip inside the booking transaction.

**Constraints**:
- FR-021 and FR-022: acceptance and consumption are atomic; no purchase can exceed `sessionsTotal`.
- FR-024 and SC-007: pack bookkeeping failure after booking creation must not fail the booking; it is logged and flagged for the host.
- FR-018 and SC-005: the lookup returns no links and nothing about non-matching purchases.
- FR-039: every purchase-level state change produces an audit entry.
- FR-047: flows that do not use packs must be unchanged.
- Repository rules: no Prisma in services or tRPC handlers beyond repositories; `select` not `include`; `ErrorWithCode` in `packages/features`; no `credential.key` in any response.

**Scale/Scope**: Design partners at beta (four named customers). Per-instance: hundreds of packs, tens of thousands of purchases, up to 100 sessions per purchase, up to six or more covered event types per purchase (SC-006). Covered event types per pack are bounded by the host's selection.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles are ratified, so there are no constitutional gates to evaluate. In its place, the gates below are taken from the repository's own rules (`CLAUDE.md`, `agents/rules/`). This is a recorded decision, not a waiver.

| Gate | Source | Status |
|------|--------|--------|
| Business logic in `packages/features` service, Prisma only in repositories | `architecture-vertical-slices`, `data-repository-pattern` | PASS (design) |
| No `@calcom/trpc` import in `packages/features/**` | `architecture-features-modules`, `quality-error-handling` | PASS (design): tRPC handlers live in `packages/trpc`; features use `ErrorWithCode` |
| Dependency direction lib → app-store → features → trpc → web | `architecture-circular-dependencies` | PASS: feature package imports `lib`, `app-store` (payment apps), `emails`; no reverse import |
| DTOs at boundaries, no Prisma types to the client | `data-dto-boundaries` | PASS (design): DTOs in `packages/lib/dto/` or the feature's `dto/`; no `credential.key` |
| `select` not `include` | `data-prefer-select-over-include` | PASS (design, enforce in review) |
| DI via `moduleLoader` for services and repositories | `patterns-dependency-injection` | PASS (design): tokens, modules and containers under `packages/features/session-packs/di/` |
| Feature flag seeded via a migration with `ON CONFLICT DO NOTHING` | `data-prisma-feature-flags` | PASS (design) |
| No breaking API changes; new fields optional | `api-no-breaking-changes`, `quality-review-checklist` | PASS: additive metadata only; API v2 and atoms are out of scope (FR-046) |
| Address all nits, early returns, no `as any`, conventional commits, draft PRs | `quality-thorough-code-review`, `CLAUDE.md` | PASS (process) |
| Schema change to `packages/prisma/schema.prisma` requires approval | `CLAUDE.md` "Ask first" | **CONDITIONAL**: the Prisma change is part of this plan. It must be explicitly approved before tasks that touch `schema.prisma` are implemented. Nobody was available to approve during this run, so no schema edit is made in this step. |
| Changes affecting multiple packages require approval | `CLAUDE.md` "Ask first" | **CONDITIONAL**: the plan touches `packages/prisma`, `packages/features`, `packages/trpc`, `packages/emails`, `packages/app-store` and `apps/web`. Approval is needed for the whole plan before implementation. |
| PR size: under 500 lines and under 10 code files per PR | `CLAUDE.md` PR size guidelines | PASS only with the split below. The full feature is far larger than one PR. |

**Result**: No unjustified violations. Two conditional gates (schema and multi-package changes) must be cleared before implementation. This is a process gate, not a design defect.

**Proposed PR split** (each PR is a draft, under 500 lines and under 10 code files, in dependency order):

1. `feat(session-packs): add schema, feature flag seed and repositories`
2. `feat(session-packs): add pack and purchase services with atomic session consumption`
3. `feat(session-packs): add host tRPC routers and Packs area`
4. `feat(session-packs): add public sales page and checkout`
5. `feat(session-packs): add Your sessions panel and pack booking`
6. `feat(session-packs): record redemptions on cancel, reschedule and request-reschedule`
7. `feat(session-packs): add members, manage page and holder operations`
8. `feat(session-packs): add pack emails and expiry reminder task`

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/               # Phase 1 output
│   ├── trpc-session-packs.md
│   ├── booking-form-and-public-routes.md
│   └── booking-metadata-and-webhooks.md
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + SessionPack, SessionPackCoveredEventType,
│                                                   #   SessionPackPurchase, SessionPackMember,
│                                                   #   SessionPackRedemption, SessionPackAuditEntry
└── migrations/<ts>_add_session_packs/migration.sql # tables + indexes
└── migrations/<ts>_seed_session_packs_feature/migration.sql  # INSERT into Feature

packages/features/session-packs/                    # vertical slice (framework-agnostic)
├── types.ts                                        # status enums as string-literal unions (DTO-safe)
├── dto/                                            # SessionPackDto, PurchaseDto, PanelPurchaseDto
├── repositories/
│   ├── PrismaSessionPackRepository.ts
│   ├── PrismaSessionPackPurchaseRepository.ts      # atomic consume / return / adjust
│   ├── PrismaSessionPackRedemptionRepository.ts
│   └── PrismaSessionPackAuditRepository.ts
├── services/
│   ├── SessionPackService.ts                       # definitions, covered event types, pack CRUD rules
│   ├── SessionPackPurchaseService.ts               # pending -> active, manual record, closure, adjust
│   ├── SessionPackBookingService.ts                # email lookup, eligibility, consume, return
│   ├── SessionPackMemberService.ts                 # add/remove members, case-insensitive rules
│   └── SessionPackEmailService.ts                  # builds email payloads for packages/emails
├── lib/
│   ├── normalizeEmail.ts
│   ├── eligibility.ts                              # pure FR-021 checks, unit-testable
│   └── tasker/                                     # Tasker pattern (see patterns-trigger-dev)
│       ├── SessionPackTasker.ts
│       ├── SessionPackTriggerTasker.ts
│       ├── SessionPackSyncTasker.ts
│       ├── SessionPackTaskService.ts               # expiry + low-balance reminders
│       └── trigger/{config.ts,schema.ts,expiry-reminders.ts}
└── di/
    ├── tokens.ts
    ├── SessionPackService.module.ts
    ├── SessionPackBookingService.module.ts
    ├── SessionPack*Repository.module.ts
    └── SessionPack.container.ts

packages/features/di/tokens.ts                      # + spread SESSION_PACK_DI_TOKENS

packages/trpc/server/routers/viewer/sessionPacks/
├── _router.ts                                      # host operations (auth: owner or team admin)
├── public.ts                                       # sales page read, checkout start (no auth)
├── panel.ts                                        # Your sessions lookup by email (rate-limited)
├── manage.ts                                       # buyer manage page via manage code
└── *.handler.ts                                    # one handler per procedure (repo convention)

packages/trpc/server/routers/viewer/_router.tsx     # + sessionPacks sub-router

packages/app-store/<payment-app>/...                # checkout-for-pack hook only where a payment
                                                    # app's PaymentService needs a booking-less path
                                                    # (see research.md R-2)

packages/emails/templates/
├── session-pack-purchased.ts
├── session-pack-running-low.ts
├── session-pack-expiring.ts
└── booking-paid-with-pack-block.ts                 # used inside booking confirmation email

apps/web/modules/session-packs/                     # web-only UI using tRPC
├── hooks/                                          # tRPC hooks
├── views/
│   ├── pack-list-view.tsx                          # Packs area (host)
│   ├── pack-form-view.tsx                          # create/edit, Valid for selector
│   ├── pack-holders-view.tsx                       # Holders, adjust, close
│   ├── sales-page-view.tsx                         # public sales page
│   ├── your-sessions-panel.tsx                     # booking form panel
│   └── manage-view.tsx                             # buyer manage page, members, bookings
└── components/

apps/web/app/
├── (use-page-wrapper)/[user]/packs/page.tsx                # Packs tab on public profile
├── (use-page-wrapper)/[user]/packs/[slug]/page.tsx         # sales page (permissions in page.tsx)
├── (use-page-wrapper)/packs/page.tsx                       # host "Packs" area (FR-001); owner/admin check in page.tsx
├── (use-page-wrapper)/packs/manage/[code]/page.tsx         # buyer manage page
└── (use-page-wrapper)/packs/checkout/return/page.tsx       # post-payment return page

packages/features/bookings/lib/
├── bookingCreateBodySchema.ts                      # + optional sessionPackPurchaseId (nullable)
├── RegularBookingService.ts                        # + pack eligibility + consume after create
├── create-recurring-booking.ts                     # + cap occurrences to sessions left
├── handleCancelBooking.ts                          # + return session exactly once
├── reschedule/                                     # + carry redemption to new booking
└── requestReschedule handler                       # + return session on host request
```

**Structure Decision**: Single web application within the existing monorepo. Business logic goes in a new vertical slice under `packages/features/session-packs/`, which keeps it framework-agnostic and reusable, as `architecture-features-modules` requires. Routing and tRPC handlers live in `packages/trpc`, and presentation lives in `apps/web/modules/session-packs/`. Booking integration is implemented as small, optional hooks in the existing `packages/features/bookings` pipeline so non-pack flows are unchanged (FR-047). API v2 and Platform atoms are not touched (FR-046).

## Complexity Tracking

> Filled because the feature adds a new slice and cross-cutting hooks. Each entry has a justification.

| Violation / Complexity | Why Needed | Simpler Alternative Rejected Because |
|------------------------|------------|-------------------------------------|
| Six new Prisma models | Purchase, redemption, members and the audit trail each have different lifecycles; FR-037 and FR-039 need explicit history | Storing balances on `Booking` or in `metadata` cannot enforce FR-015 or FR-022 atomically |
| Separate audit table (not `BookingAudit`) | Purchase-level events (sale, manual adjustment, closure) have no booking; `BookingAudit` is booking-scoped | Forcing non-booking events into `BookingAudit` would distort its `bookingUid` model |
| Payment reference stored on the purchase, not `Payment` | `Payment.bookingId` is required; a pack purchase precedes any booking | Making `bookingId` optional on `Payment` would touch every payment flow (violates FR-047) |
| Trigger.dev scheduled task for reminders | Expiry and low-balance reminders are time-based and must run without a booking | Ad hoc checks on read would miss the "7 days before expiry" email entirely |

## Phase 0: Research

Output: [research.md](./research.md). All NEEDS CLARIFICATION items from Technical Context are resolved there. One item (R-2, payment-app checkout without a booking) is resolved as a decision with a verification step that must pass before the checkout PR is merged.

## Phase 1: Design & Contracts

Outputs:

- [data-model.md](./data-model.md): entities, fields, indexes, state transitions and validation rules.
- [contracts/trpc-session-packs.md](./contracts/trpc-session-packs.md): host, public and panel procedures.
- [contracts/booking-form-and-public-routes.md](./contracts/booking-form-and-public-routes.md): booking-form field, panel behaviour, public URLs.
- [contracts/booking-metadata-and-webhooks.md](./contracts/booking-metadata-and-webhooks.md): booking metadata key and webhook payload addition (additive only).
- [quickstart.md](./quickstart.md): runnable validation scenarios.

## Constitution Check (post-design)

Re-checked after Phase 1. The design still passes every repository gate listed above. The data model puts all Prisma access in repositories, the contracts keep tRPC out of `packages/features`, and the webhook change is additive. The two conditional gates (schema change and multi-package change) remain open and are recorded in the Decisions section of research.md. No new violations.

## Decisions Made Without a Human (this run)

Nobody was available to answer during this run. These choices were made and are recorded here so they can be reversed:

1. Constitution is unfilled; repository rules in `CLAUDE.md` and `agents/rules/` are used as gates instead.
2. The spec's deviations (no booking links in the panel; members cannot manage membership) are kept as written in the spec's Assumptions, which were already flagged for confirmation. They are not changed here.
3. Purchase-level audit uses a dedicated table, not `BookingAudit`.
4. Pack payment reference is stored on the purchase; `Payment` is not modified.
5. The feature flag slug is `session-packs`, seeded `enabled = false`, with `type = OPERATIONAL` (per the flag seeding rule).
6. The schema and multi-package conditional gates are not cleared by this step; implementation of schema-touching tasks waits for approval.

## Gate Approvals (implementation run, T001)

Recorded by the implementing agent during `/speckit-implement`. **This is not a sign-off by a named reviewer.** The user asked for all tasks to be completed and said no one was available to answer, so the schema change (`packages/prisma/schema.prisma`) and the multi-package changes (`packages/features`, `packages/prisma`, `packages/features/di`, `packages/features/flags`) were made on that instruction. Nothing is committed. A human must review these gates before any PR is opened.

| Gate | Tasks | Status |
|------|-------|--------|
| Schema change to `packages/prisma/schema.prisma` | T010 to T015 | Applied in the working tree, validated and generated. Migrations are hand-written SQL, not generated against a database. |
| Multi-package change | T026, T062 | DI tokens spread into `packages/features/di/tokens.ts` (done). T062 (embed) not done. |
| Payment app booking-less checkout | T035, T036 | Not done. Verified that none of the five apps supports it (research.md R-2). |
| Email templates | T102, T103 | Not done. |
