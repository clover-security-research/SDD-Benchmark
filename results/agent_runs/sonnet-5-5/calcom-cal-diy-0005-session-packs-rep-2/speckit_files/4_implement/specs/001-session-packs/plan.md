# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Hosts sell bundles of sessions ("packs") through an installed payment app. Clients spend a session when they book, identified by email (proven once per device), with no account. The plan adds a new vertical slice `packages/features/packs` (repositories, services, DI), new Prisma models, a feature flag `session-packs`, tRPC routers for host tools, public routes for the sales page and Manage pack, and a Booker panel. The riskiest requirements shape the design:

- **Atomic session claim (FR-015)**: the session is claimed inside the same DB transaction that creates the booking, with a guarded conditional `UPDATE` (`sessionsUsed < sessionsTotal`) plus a unique redemption row per booking or seat.
- **Return exactly once on every cancel route (FR-020)**: rather than patching each of the ~10 code paths that set `CANCELLED`/`REJECTED`, redemptions are returned through one idempotent `PackRedemptionService.releaseForBookings()`, called from the shared cancel and decline paths. A reconciliation sweep (cron) heals any route that is missed.
- **Reschedule carry-over (FR-021)**: the old redemption is re-pointed at the new booking in the same transaction, so the old booking's cancellation finds nothing to return.
- **Privacy of email lookup (FR-014)**: a one-time emailed code yields a device-bound signed token; the lookup returns an identical shape until a valid token is presented.
- **Payment outside a booking**: today's `Payment` row requires a `bookingId` and the payment services are booking-centric, so packs use their own `PackPurchase` payment reference and a dedicated checkout and webhook path (see research.md R2).

## Technical Context

**Language/Version**: TypeScript (strict), Node per repo `.nvmrc`

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma + PostgreSQL, Zod, `@evyweb/ioctopus` DI, React Email templates in `packages/emails`, existing payment apps in `packages/app-store` (Stripe first), `@unkey/ratelimit` via `packages/lib/rateLimit.ts`. No new third-party dependencies are planned.

**Storage**: PostgreSQL. New tables: `Pack`, `PackEventType`, `PackPurchase`, `PackMember`, `PackRedemption`, `PackAuditEntry`, `PackEmailProof`. New nullable column `Booking.packRedemption` relation (no column on `Booking` itself). The host consent setting is stored in `User.metadata` (JSON, zod-extended) to avoid a column on `User`.

**Testing**: Vitest (`TZ=UTC yarn test`), prismock/integration tests for concurrency and cancel routes, Playwright E2E for the Booker panel and buy → book → cancel cycle (gated by `ready-for-e2e`).

**Target Platform**: Web app and embed only (FR-033). Public API v1/v2 and platform atoms are untouched, but they share the booking handlers, so the handlers must refuse or ignore `packId` when it arrives from them (see contracts/booking-create.md).

**Project Type**: Web application (Yarn/Turbo monorepo).

**Performance Goals**: Lookup visible within 1 s in 95% of cases (SC-010); one indexed query on `lower(email)`. Claim is one conditional `UPDATE`.

**Constraints**: Zero overspend (SC-003); balance invariant across all cancel routes (SC-004); lookup responses indistinguishable before proof (SC-005); no manage link outside buyer emails (SC-006); idempotent webhook (SC-007); no O(n²) in holder lists (use maps and a single grouped query).

**Scale/Scope**: Tens of packs per host, thousands of purchases per instance; holder list paginated (default 25).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules are `CLAUDE.md` and `agents/rules/`, which serve as the constitution for this plan.

| Rule | Status | How the plan complies |
|---|---|---|
| Vertical slices, features in `packages/features/<domain>` | Pass | New `packages/features/packs` |
| No circular deps (lib ← app-store ← features ← trpc ← web) | Pass | `packages/features/packs` imports lib, prisma and app-store only. The Stripe checkout and webhook live in the Stripe app (app-store) behind an interface owned by `packs`. The booking handlers (features) import the packs public service |
| Repositories hold the only Prisma access, no business logic in them | Pass | `Prisma*Repository` classes with `select` only. Atomic claim is a repository primitive taking a transaction client, and the rules live in the services |
| Dependency injection via `moduleLoader` | Pass | tokens, `.module.ts` and `.container.ts` under `packages/features/packs/di` |
| `select` not `include`; never expose `credential.key` | Pass | All queries use `select`. The payment-app lookup selects only `id`, `appId` and `type` |
| DTOs through Zod at boundaries, in `packages/lib/dto` | Pass | `PackDto`, `PackPurchaseForHolderDto` and others, with string-literal status unions |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers | Pass | Services throw `ErrorWithCode`. The generic Booker refusal maps to the spec text |
| No tRPC imports in `packages/features` | Pass | tRPC routers in `packages/trpc`, React hooks in `apps/web/modules/packs` |
| Trigger.dev Tasker pattern for async work | Pass (decision) | Pack emails and reminders use a `PackTasker` with sync fallback. Details in research.md R9 |
| Translations in `en/common.json` | Pass | All strings, including the 4 pack emails |
| No breaking API changes | Pass | `packId` is an optional new field. v1/v2 ignore or reject it (contract) |
| Avoid barrel imports, no `as any`, early returns | Pass | Enforced in review |
| PR size ≤500 lines/≤10 code files | **Violation, justified** | The feature is far larger. It is delivered as a stack of PRs (see Delivery Slices) |
| Schema changes need approval ("Ask first") | Flagged | `schema.prisma` and migration are slice 1 and need maintainer sign-off before merge |
| 80% coverage on new code | Pass | Test tasks per slice |

**Post-design re-check**: unchanged. The only violation is PR size, which the delivery slicing handles.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── booking-create.md
│   ├── pack-lookup-and-proof.md
│   ├── host-trpc.md
│   ├── public-routes.md
│   └── payment-webhook.md
├── checklists/requirements.md
└── tasks.md              # produced by /speckit-tasks, not this step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # + Pack* models, enums
└── migrations/<ts>_add_session_packs/    # + seed of `session-packs` feature flag (OPERATIONAL, disabled)

packages/lib/dto/
└── pack.ts                               # Pack*Dto + zod schemas (string-literal enums)

packages/features/packs/
├── di/                                   # tokens, *.module.ts, *.container.ts
├── repositories/                         # PrismaPackRepository, PrismaPackPurchaseRepository,
│                                         # PrismaPackRedemptionRepository, PrismaPackEmailProofRepository
├── services/
│   ├── PackService.ts                    # CRUD, archive, duplicate, validation, consent checks
│   ├── PackPurchaseService.ts            # checkout start, activation, manual add, close, adjust, members
│   ├── PackRedemptionService.ts          # claim, release, carry-over, reconcile
│   ├── PackLookupService.ts              # proof-gated lookup
│   ├── PackEmailProofService.ts          # code issue/verify, device token
│   └── PackNotificationService.ts        # purchased / low / expiring
├── lib/
│   ├── tasker/                           # PackTasker, Trigger/Sync taskers (email dispatch)
│   ├── manageToken.ts                    # hashed manage-code generation and compare
│   └── constants.ts
└── components/                           # pack-agnostic UI used by web modules

packages/features/flags/config.ts         # + "session-packs"
packages/features/bookings/lib/
├── handleNewBooking/                     # claim inside createBooking transaction
├── handleSeats/                          # per-seat claim and release
├── handleCancelBooking.ts                # release
├── handleConfirmation.ts                 # decline path release
└── create-recurring-booking.ts           # whole-series pre-check

packages/emails/templates/                # pack-purchased-email, pack-running-low-email,
                                          # pack-expiring-email, pack-email-proof-email,
                                          # + "Paid with pack" block in booking templates
packages/app-store/stripepayment/         # pack checkout session + webhook branch
packages/trpc/server/routers/viewer/packs/   # host tools; public router for lookup/proof/purchase/manage
packages/i18n/locales/en/common.json

apps/web/
├── app/(use-page-wrapper)/(main-nav)/packs/            # host: list, edit, holders
├── app/(booking-page-wrapper)/[user]/packs/[slug]/     # sales page
├── app/(booking-page-wrapper)/pack/manage/[code]/      # Manage pack
├── app/api/cron/packs/                                 # expiring reminders + reconciliation
└── modules/packs/                                      # tRPC hooks and views

packages/features/bookings/Booker/components/YourSessions*  # Booker panel (embed-safe)
```

**Structure Decision**: One new vertical slice, `packages/features/packs`, owns all pack domain logic. The existing booking handlers call only its public services (`PackRedemptionService`, `PackLookupService`). Web-only concerns (tRPC hooks, pages) go in `apps/web`, as `agents/rules/architecture-features-modules.md` requires.

## Delivery Slices (PR stack, each ≤500 lines/≤10 code files where possible)

1. Schema, migration, feature flag, DTOs
2. Pack repositories, services and DI (CRUD, consent), host tRPC and tests
3. Host UI: Packs list and editor, event-type picker extension, consent setting
4. Purchase: sales page, Stripe checkout and webhook, manual add, purchase email
5. Email proof and lookup, rate limiting, privacy tests
6. Booking claim: single, confirmation-required, atomic claim, Booker panel
7. Release, carry-over and reconciliation across all cancel, decline and reschedule routes
8. Recurring and seats
9. Manage pack and members; holders list, close and adjust
10. Reminders, running-low emails, "Paid with pack" email blocks, audit entries, metrics

Slices 6 and 7 must ship together before the flag is enabled for anyone, since claiming without releasing loses clients' sessions.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Stack of ~10 PRs against the 500-line limit | Feature spans schema, booking core, payments, email, UI | One PR would be unreviewable and risky for the booking path |
| Own checkout/webhook path instead of reusing `Payment` | `Payment.bookingId` is required and payment services are booking-centric | Making `bookingId` nullable touches every payment consumer and refund flow |
| Reconciliation cron in addition to inline release | A missed cancel route would silently strand sessions | Relying on every route being patched cannot be proven by tests alone |
