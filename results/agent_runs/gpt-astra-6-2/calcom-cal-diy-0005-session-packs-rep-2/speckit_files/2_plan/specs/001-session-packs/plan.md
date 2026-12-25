# Implementation Plan: Session Packs

**Feature** `001-session-packs` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Input** [Session Packs specification](spec.md)

## Summary

A coordinator sells one prepaid balance across multiple practitioners through their own payment account. The web and embedded Booker claim sessions against that balance in the transaction that accepts each booking or seat. Subsequent history, email and reporting work can retry independently. Ordinary booking permissions and event rules apply throughout.

## Technical Context

| Area | Choice |
|---|---|
| Runtime | Existing Yarn 4.12/Turbo workspace, TypeScript 5.9, Next.js 16 App Router, React, tRPC and Zod |
| Persistence | PostgreSQL and Prisma 6.16. Add indexed, relational pack records with transactional limits, balance claims and durable work delivery. Existing bookings need no conversion. |
| Delivery | Reuse installed app credentials, provider SDKs, email templates, English locale, tasker and instance feature administration. No new runtime dependency planned. |
| Validation | Vitest service and integration tests with real PostgreSQL for competing transactions, targeted Playwright web/embed journeys, provider sandbox contract fixtures, Biome and workspace type checks |
| Scale and performance | Instance-wide indexed email lookup, paginated public search and owner history. At most five additional members and 1–100 initial units. Keep provider, email and reporting calls outside booking transactions. |
| Acceptance | Timed publication under five minutes, at least 90% unaided beta bookings, exactly ten successful units on a ten-session pass, zero duplicate spends/returns and zero private access by unrelated users. |

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` is an unratified template. The checkout's AGENTS.md supplies actionable gates. Planning touches feature documents only.

**After design — pass.** Additive schema, server-side authority, Prisma field selection, direct typed imports, page-level access checks, localized strings and service-layer business logic fit the repository rules. At implementation time obtain the repository-required authorization for schema and cross-package changes. Split each integration below into reviewable PRs under 500 changed code lines and 10 code files. Apply Biome, relevant tests and type checking before push. No constitutional exception is required.

## Project Structure

| Root or integration point | Planned responsibility |
|---|---|
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Models, constraints, indexes and flag seed/default |
| `packages/features/session-packs/` (new) | Narrow repositories and services for catalogue, eligibility, checkout, claims, membership, history and reporting |
| `packages/trpc/server/routers/` | Public catalogue and verification procedures, verified purchase reads and owner-only mutations |
| `packages/app-store/`, `packages/types/PaymentService.d.ts` | Sibling pack-checkout contract, provider adapters and confirmation dispatch |
| `packages/features/bookings/lib/`, `packages/trpc/server/routers/viewer/bookings/` | Regular, seated and recurring create/change paths, paid projections and existing notification payload |
| `apps/web/app/(booking-page-wrapper)/`, `apps/web/app/(use-page-wrapper)/`, `apps/web/modules/bookings/components/` | Profile tab, sales, private management, owner Packs/Holders, shared Booker, confirmation and Bookings |
| `packages/features/flags/`, `packages/features/tasker/`, `packages/emails/`, `packages/i18n/locales/en/common.json` | Instance rollout, recovery and reminders, recipient-aware receipts, translations |

The feature directory contains [research.md](research.md), [data-model.md](data-model.md), [interface contracts](contracts/session-packs.md) and [quickstart.md](quickstart.md).

## Implementation sequence

1. Introduce storage and the instance flag, then implement catalogue CRUD and public listings (FR-001–004, FR-018). Keep schema rollout additive. Apply visibility and seller checks again on mutations.
2. Implement online settlement, manual activation and the owner Holders view (FR-005–006, FR-015). Land each provider adapter separately against the common contract. Exercise retries and simultaneous online/offline sales before enabling publication.
3. Establish verified private management, sharing, lookup and selection across web and embed (FR-007–010, FR-014). Make ordinary checkout available throughout discovery.
4. Integrate funding with regular bookings, then shared seats and recurrence (FR-010–012). Wire the lifecycle transitions through cancellation, rejection, seat moves and rescheduling before enabling redemption (FR-013, FR-016).
5. Deliver receipts, confirmation projections, reminders, audit, existing webhook enrichment and aggregate reporting (FR-017, FR-019–020). Validate P1 and P2 journeys, failure recovery and ordinary paid-booking regressions using the quickstart.
6. Target design-partner instances on 2027-02-22 with the beta default off. Target v6.5 GA on 2027-04-12 after acceptance checks. Change the default for installations without an explicit admin override and retain explicit choices. On disable, stop new offers/checkouts/spends while allowing in-flight settlement, private history, returns and paid reschedules. Monitor pending settlement age, unpublished claim work, retry failures and balance reconciliation.

API v2 and Platform atoms gain no public pack interfaces. Shared lifecycle services must still keep previously funded bookings consistent whichever existing caller changes them.
