# Implementation Plan: Session Packs

**Branch identifier** `001-sell-session-packs` (Spec Kit selection, detached HEAD)  
**Date** 2026-12-09  
**Specification** [Session Packs](spec.md)

## Summary

Let sellers publish prepaid packs across practitioners, accept one-time payment, and give verified buyers and members a shared balance in the web and embedded Booker. Use PostgreSQL transactions at booking admission and lifecycle writes, with durable settlement, audit and email processing. Expose owner and buyer workflows through the existing Next.js and tRPC application.

## Technical Context

| Area | Decision |
| --- | --- |
| Language and tooling | TypeScript 5.9.3, React, Yarn 4.12.0, Turbo and Biome |
| Dependencies | Existing Next.js, tRPC, Zod, Prisma, payment app clients, tasker and email infrastructure |
| Storage | PostgreSQL additive migrations and transactional accounting |
| Testing | Vitest, real PostgreSQL concurrency tests, provider sandbox and Playwright web/embed |
| Target | Cal.diy web server, browsers and existing embed iframe |
| Performance | p95 eligible, verified lookup within two seconds after valid email entry. Page catalog and history, index identity and purchase queries, project only requested fields and debounce Booker lookup. |
| Scale and scope | Instance-wide coverage and discovery, up to 100 offered sessions and five shared members. Validate 100 concurrent booking attempts. Existing webhooks only. API v2, Platform atoms, subscriptions and integrated refunds are out of scope. |

## Constitution Check

The constitution contains unfilled template fields, so the planning gates use the repository's AGENTS.md guidance. Initial review found the existing stack and package boundaries fit the feature. The design needs an additive schema and cross-package implementation. This step records the design. Obtain the repository-required approvals when those changes or full E2E runs are proposed for execution.

Post-design review passes the planning gate. The design puts business rules in feature services, uses narrow Prisma selects and existing permission paths, enforces owner gates in pages and server procedures, localizes user-facing copy, and uses existing tooling. Split implementation into small reviewable slices by persistence, backend lifecycle and UI integration. Provider lifecycle coverage and exact-once email delivery are implementation acceptance gates described in [research](research.md).

## Project Structure

| Repository area | Responsibility |
| --- | --- |
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Add pack tables, keys and constraints. Existing bookings require no backfill. |
| `packages/features/session-packs/` (new) | Services, repository projections, identity, accounting, reconciliation and reporting. |
| `packages/trpc/server/routers/` | Protected owner procedures, public catalog and checkout, proof-gated buyer procedures. |
| `apps/web/app/`, `apps/web/modules/users/`, `apps/web/modules/bookings/`, `apps/web/modules/shell/navigation/` | Owner settings, public profile and sales pages, Manage pack and shared Booker. Update profile SSR in `apps/web/server/lib/[user]/getServerSideProps.ts`. |
| `packages/features/bookings/lib/`, `packages/trpc/server/routers/viewer/bookings/` | Booking and seat admission, recurring units, cancellation, rejection and carry-over. |
| `packages/app-store/`, `apps/web/app/api/`, `packages/features/tasker/` | Provider adapters, verified callbacks and retryable work. |
| `packages/features/webhooks/lib/factory/`, `packages/emails/`, `packages/i18n/locales/en/common.json` | Existing booking-created payloads, pack emails, booking confirmation presentation and translations. |
| `packages/features/flags/config.ts`, `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/flags/` | Operational flag and admin Features control. |

## Design and delivery sequence

1. Add persistence and transactional operation boundaries. Implement owner CRUD, public visibility and live coverage search, offer snapshots, archive and purchase-limit enforcement. Implement owner-only holders and offline activation.
2. Integrate seller checkout adapters and reconciliation with the purchase and notification transaction. Add sales/profile and return surfaces.
3. Establish verified email proof, proof-gated lookup and Manage pack with buyer-only membership editing. Bind preselection to current verified email and preserve normal booking access.
4. Integrate the accounting transaction into regular, recurring and seat admission plus all cancellation and reschedule paths. Apply pack funding at payment branching without skipping ordinary booking restrictions. Freeze the balance at acceptance for confirmations and extend both existing booking-created serializers, including seated dispatch.
5. Deliver reminders and aggregate reporting, wire the rollout flag, and validate failure recovery and usability. Beta default is off. Preserve admin overrides at GA. Milestones from the spec are design-partner review on 2027-01-14, partner beta on 2027-02-22 and GA on 2027-04-12.

## Design artifacts

[Research](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/session-packs.md) · [Validation guide](quickstart.md)
