# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Hosts define a **session pack** (N sessions, price, currency, validity, payment app, covered event types). Clients buy it from a public sales page through the host's existing payment app connection. Once the purchase is paid, the buyer (and any members they add) can book covered event types by entering their verified email. The booking is accepted without a payment step, and one session is claimed per booking, occurrence or seat.

Technical approach, grounded in the existing code:

- **Vertical slice** in `packages/features/session-packs/` (repositories, services, DI modules, tasker), following `agents/rules/architecture-vertical-slices.md` and the Tasker pattern in `agents/rules/patterns-trigger-dev.md`.
- **Persistence**: new Prisma models and one migration. No existing table is altered and no existing row is back-filled (FR-043). A booking is linked to a pack only through a `SessionPackSessionUse` row, so `Booking` itself is untouched.
- **Session claim** is a single conditional `UPDATE ... WHERE sessionsUsed < total AND status = ACTIVE AND (expiresAt IS NULL OR expiresAt > now())`, run in the same database transaction as the booking insert (FR-019, SC-003). Postgres row locking serialises concurrent claims on the last session.
- **Purchase payments** cannot reuse the `Payment` table, because `Payment.bookingId` is required. Purchases get their own `SessionPackPurchase` table, and the payment app's checkout and webhook are reached through the existing payment-app service interface. This is the main integration risk; see `research.md` (R-2).
- **Email verification** reuses `verifyCodeUnAuthenticated` (stateless TOTP, 900 s step, rate-limited) and the existing booker email verification flow. Pack details are only returned after a valid code.
- **Feature flag**: a `Feature` row with slug `session-packs`, seeded disabled by migration. Checked with `FeaturesRepository.checkIfFeatureIsEnabledGlobally` (FR-040).
- **Notifications and audit** run after the booking is accepted, through the tasker (async with sync fallback). Failures are logged and never fail the booking (FR-039).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version as pinned by the monorepo root `package.json`

**Primary Dependencies**: Next.js App Router (`apps/web/app/`) with Pages Router pieces where the booking flow lives; tRPC (`packages/trpc`); Prisma (`packages/prisma`); `@evyweb/ioctopus` DI via `packages/features/di`; Zod; `@trigger.dev/sdk` via the Tasker pattern; `date-fns` or native `Date` for expiry arithmetic; `@calcom/emails` templates; existing payment apps under `packages/app-store` (`stripepayment`, `paypal`, `alby`, `hitpay`, `btcpayserver`).

**Storage**: PostgreSQL via Prisma. New tables only, plus one `Feature` seed row in a migration.

**Testing**: Vitest for unit tests (`TZ=UTC yarn test`). Integration tests use the `*.integration-test.ts` convention, which covers the concurrency claim against a real Postgres. Playwright E2E (`apps/web/playwright/`) for the booking flow, run only with the `ready-for-e2e` label.

**Target Platform**: Web application (`apps/web`) and embeds. Public API v2 and Platform atoms are out of scope for this release (FR-041).

**Project Type**: Web application inside the Yarn/Turbo monorepo. Feature slice spans `packages/prisma`, `packages/features`, `packages/trpc`, `packages/emails`, `packages/i18n` and `apps/web`.

**Performance Goals**: The Your sessions panel appears within 1 s of a valid email being entered on a covered event type (SC-008). Pack lookup is a single indexed query on `(buyerEmailLower)` or member email, not a scan. The claim is one row-locked UPDATE.

**Constraints**:
- No session may be claimed when none is left. The count of used sessions never exceeds the total, and never goes below zero (FR-019, SC-003).
- A purchase is unusable until its payment is confirmed (FR-009).
- Pack details are never disclosed before email verification (FR-010, SC-004).
- Notification or audit failures never fail an accepted booking (FR-039).
- Flag off means no visible UI and no accepted pack booking (FR-040).
- Repository rules apply: `select` not `include` in Prisma (`agents/rules/data-prefer-select-over-include.md`), no Prisma outside repositories (`agents/rules/data-repository-pattern.md`), `ErrorWithCode` in non-tRPC code (`agents/rules/quality-error-handling.md`), no `as any`, no barrel imports, and no `credential.key` in any response.

**Scale/Scope**: Instance-level feature. Up to 100 sessions per pack, up to 5 members per purchase, up to 730-day validity. Per-host and per-instance volumes are moderate, but the claim path is hot during booking spikes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template. It contains no ratified principles, so there are no constitutional gates to evaluate. As a substitute, the repository's own rules in `CLAUDE.md` and `agents/rules/` are applied as gates:

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Use `select`, not `include` (CLAUDE.md, data-prefer-select-over-include) | PASS | Every repository query in the design uses `select` |
| Prisma only in repositories; no business logic in repositories (data-repository-pattern, data-repository-methods) | PASS | Services own rules, repositories own queries |
| `ErrorWithCode` outside tRPC; `TRPCError` only in routers (quality-error-handling) | PASS | Services throw `ErrorWithCode`; routers map errors |
| `packages/features` must not import `@calcom/trpc` (architecture-features-modules) | PASS | tRPC handlers live in `packages/trpc`; domain code stays in `packages/features/session-packs` |
| DI via moduleLoader, no static or manual instantiation (patterns-dependency-injection) | PASS | Modules and containers defined in `session-packs/di/` |
| DTOs at boundaries, Zod-validated (data-dto-boundaries) | PASS | DTOs in `packages/lib/dto/` or the feature's `dto/` (see Project Structure) |
| No breaking API changes (api-no-breaking-changes) | PASS | Booking create input gains optional fields only; webhook payload gains an optional field |
| Feature flag seeded via migration (data-prisma-feature-flags) | PASS | Migration inserts `session-packs` with `enabled = false` |
| Async work via Tasker with sync fallback (patterns-trigger-dev) | PASS | Notifications follow the `calendars/lib/tasker` layout |
| Translations for UI strings (CLAUDE.md) | PASS (planned) | All new strings added to `packages/i18n/locales/en/common.json` |
| No schema change without confirmation (CLAUDE.md Boundaries, Ask first) | FLAGGED | Schema change is required by the spec. It is proposed here and must be confirmed before implementation starts. See Complexity Tracking. |
| PR size under 500 lines and 10 code files (CLAUDE.md) | VIOLATED by the full feature | Split into the PR sequence in the Delivery Plan below. Each PR must stay under the limits. |

**Result**: No gate fails in the design. Two items need action: the schema-change confirmation and the PR split. Both are recorded in Complexity Tracking.

## Delivery Plan (PR sequence)

The full feature is far larger than the 500-line and 10-file limit in CLAUDE.md. It ships as a sequence of draft PRs, each mergeable on its own behind the disabled `session-packs` flag:

1. **PR 1 - Schema and flag**: Prisma models, migration, `session-packs` feature seed. Generated types only. (Schema change, needs confirmation.)
2. **PR 2 - Domain core**: repositories, services for pack definitions, purchase state machine, atomic claim, unit and integration tests.
3. **PR 3 - Host packs area**: tRPC router for packs CRUD, covered event type picker (public, not hidden), Packs list and editor pages in `apps/web`.
4. **PR 4 - Purchase and payment**: sales page, checkout through the payment app, payment confirmation handling, "Pack purchased" email (depends on R-2 spike).
5. **PR 5 - Booking with a pack**: Your sessions panel, verification, booking request extension, skipped payment step, confirmation and email "Paid with pack" block, claim inside booking transaction.
6. **PR 6 - Manage pack page**: buyer manage link, members, sessions list, Book with this pack.
7. **PR 7 - Reschedule, cancel, return**: return and carry-over handling, host reject and request-reschedule hooks.
8. **PR 8 - Holders and adjustments**: host Holders view, manual purchases, closure, adjustments, archive and delete rules.
9. **PR 9 - Notifications and recurring/seated**: low-balance and expiry emails (scheduled task), recurring cap, seat usage.

Each PR should be split further if it exceeds the limits. The plan does not claim the sizes are met; each PR is checked when it is opened.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── session-packs-trpc.md
│   ├── booking-create-extension.md
│   └── manage-pack-links.md
├── checklists/          # Created earlier by /speckit-checklist
└── tasks.md             # Created by /speckit-tasks (not by this step)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + SessionPack* models, Feature enum unchanged
└── migrations/<timestamp>_add_session_packs/
    └── migration.sql                               # tables, indexes, CHECK constraints, Feature seed

packages/features/session-packs/
├── di/
│   ├── tokens.ts
│   ├── SessionPackRepository.module.ts
│   ├── SessionPackPurchaseRepository.module.ts
│   ├── SessionPackService.module.ts
│   ├── SessionPackClaimService.module.ts
│   ├── SessionPackNotificationTasker.module.ts
│   └── SessionPack.container.ts
├── repositories/
│   ├── SessionPackRepository.ts                    # packs + covered event types
│   ├── SessionPackPurchaseRepository.ts            # purchases, members, adjustments
│   ├── SessionPackSessionUseRepository.ts          # claim, return, carry-over
│   └── SessionPackAuditRepository.ts
├── services/
│   ├── SessionPackService.ts                       # host CRUD rules (FR-001..007)
│   ├── SessionPackPurchaseService.ts               # purchase state machine (FR-008..013)
│   ├── SessionPackBookingService.ts                # eligibility and panel data (FR-014..018)
│   ├── SessionPackClaimService.ts                  # atomic claim/return (FR-019, FR-024..028)
│   ├── SessionPackMemberService.ts                 # FR-030..032
│   ├── SessionPackHolderService.ts                 # FR-033..035
│   └── SessionPackAuditService.ts                  # FR-038
├── lib/
│   ├── normalizeEmail.ts
│   ├── resolveSessionPackPurchase.ts               # shared booking-side resolution
│   └── tasker/
│       ├── types.ts
│       ├── SessionPackTasker.ts
│       ├── SessionPackTriggerTasker.ts
│       ├── SessionPackSyncTasker.ts
│       ├── SessionPackTaskService.ts
│       └── trigger/
│           ├── config.ts
│           ├── schema.ts
│           └── send-low-balance-and-expiry.ts      # schedules.task
├── dto/                                            # re-exported via packages/lib/dto when shared
└── tests/                                          # unit tests; *.integration-test.ts for Postgres claim

packages/features/bookings/lib/service/
├── RegularBookingService.ts                        # + pack branch: skip payment, claim in transaction
└── RecurringBookingService.ts                      # + one claim per occurrence, capped at balance

packages/features/bookings/lib/handleSeats/         # + one session use per seat

packages/trpc/server/routers/viewer/sessionPacks/   # host procedures (packs, holders, purchases)
packages/trpc/server/routers/publicViewer/          # sessionPacksPublic.* (verified-email panel, manage link)
packages/trpc/server/routers/viewer/bookings/       # reschedule/cancel hooks only if they are routed here

packages/emails/src/templates/
├── SessionPackPurchased.tsx
├── SessionPackLowBalance.tsx
├── SessionPackExpiring.tsx
└── (booking email "Paid with pack" block in existing booking templates)

packages/i18n/locales/en/common.json                # all new UI strings

apps/web/modules/session-packs/
├── views/                                          # host Packs area, Holders, sales page, manage page
├── components/                                     # Your sessions panel, Pack picker
└── hooks/                                          # tRPC hooks (kept out of packages/features)

apps/web/app/(use-page-wrapper)/packs/              # host Packs area (permission check in page.tsx)
apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/   # public sales page
apps/web/app/(use-page-wrapper)/packs/manage/[token]/      # manage link (token is a secret, see contracts)

packages/features/bookings/Booker/                  # Your sessions panel wiring into the booking form
```

**Structure Decision**: Web application inside the existing monorepo. Domain logic and persistence live in a new vertical slice under `packages/features/session-packs/`, which has no tRPC or Next.js imports. tRPC procedures live in `packages/trpc`. UI lives in `apps/web/modules/session-packs/`, with tRPC hooks kept in `apps/web` as required by `architecture-features-modules.md`. The booking pipeline is extended in place, not forked, so existing behaviour is untouched when no pack is used (FR-042).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change in `packages/prisma/schema.prisma` (CLAUDE.md "Ask first") | The spec requires durable purchases, members, session uses and audit entries (FR-033..038). None of these fit existing models without altering them, which FR-043 forbids. | Reusing `Payment` or `BookingSeat` for purchases fails because `Payment.bookingId` is required and seats are per booking. A JSON column on `User` would not give the atomic claim in FR-019. Confirmation is required before PR 1. |
| Nine-PR delivery instead of one feature PR (CLAUDE.md size limits) | The feature spans schema, domain, host UI, sales page, booking pipeline, manage page and notifications. A single PR would exceed 500 lines and 10 files by an order of magnitude. | One large PR would be hard to review and could not be merged behind the flag in stages. |
| Separate purchase table and payment-app adapter instead of reusing `Payment` | `Payment` is keyed to a booking, and pack purchases exist before any booking. | Forcing a placeholder booking per purchase would pollute the Bookings list and reporting. |

## Open items carried into research.md

- R-2 (payment app checkout and webhook without a booking) is a spike that must finish before PR 4.
- R-4 (whether `RegularBookingService` runs inside a database transaction) decides where the claim goes.
- Covering other hosts' event types without consent is a product decision recorded in the spec (Assumptions). It is not changed here.
