# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Add host-owned session pack offers and purchases, public sales pages, email-based shared entitlements, and pack redemption to web and embedded booking flows. Implement pack domain logic in a feature package with Prisma persistence and tRPC/UI adapters. Keep pack purchases independent from booking payment rows, activate them only through an idempotent pack checkout callback, and debit or return sessions through an auditable ledger in the booking and cancellation transaction boundaries. A globally disabled-by-default feature flag gates all server and client entry points.

## Technical Context

**Language/Version**: TypeScript, using the repository's configured Node.js and TypeScript versions

**Primary Dependencies**: Next.js App Router and existing booking pages, React, tRPC, Zod, Prisma, PostgreSQL, existing payment app services/adapters, feature flags, tasker/email infrastructure, and `date-fns`/native `Date`

**Storage**: PostgreSQL through Prisma; add pack offers, purchases, eligible event links, members, session ledger/redemptions, and notification-deduplication state through a migration

**Testing**: Vitest unit and integration tests following feature-package conventions; targeted Playwright coverage for public, booking, embedded, and management journeys

**Target Platform**: Cal.diy web application and embedded booking flows; server-side Next.js/tRPC services

**Project Type**: Yarn/Turbo TypeScript monorepo web application

**Performance Goals**: Keep pack lookup to indexed email, active purchase, event eligibility, and member queries; add no serial work to ordinary booking requests when no pack is selected. Preserve normal booking latency apart from a single transactional balance validation/debit for selected packs.

**Constraints**: Session accounting must be atomic and idempotent under concurrent booking attempts. Do not expose payment credential keys or raw management tokens. Preserve existing confirmation, verification, booking limits, seat rules, and payment paths for bookings that do not use a pack. Offer edits change event eligibility for existing purchases, while quantity and validity are snapshotted at purchase time. Public sales and pack lookup must be gated server-side by the global feature flag.

**Scale/Scope**: A practice offer can cover public event types across at least six practitioners; a purchase supports the holder and up to five members sharing one balance. V1 covers browser and embedded booking; developer platform integrations are excluded.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only unfilled template placeholders, so it establishes no ratified principles or gates. This plan applies the active repository development guide: TypeScript types and explicit Prisma `select`s, service-layer business logic, repository persistence, server-side authorization, existing payment/booking conventions, i18n for UI strings, and small reviewable implementation slices.

**Gate result**: PASS. The plan uses existing packages and application layers. The required Prisma schema/migration change is a planned implementation dependency; the repository's ask-first rule applies before making that schema change, not to this documentation-only planning step. Because this feature crosses schema, payment, booking, email, and UI layers, implementation should be split into dependency-ordered, reviewable changes in line with the repository's PR size guidance.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── pack-interfaces.md
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/<timestamp>_session_packs/

packages/features/session-packs/
├── services/             # Offer, purchase, membership, redemption, and notification rules
├── repositories/         # Prisma access with explicit selects
├── payment/              # Pack checkout adapter/callback integration
└── emails/               # Pack-specific message data/builders where appropriate

packages/features/flags/
└── config.ts             # Globally disabled-by-default session-packs flag

packages/trpc/server/routers/
├── viewer/               # Authenticated host offer and purchase administration
└── publicViewer/          # Public offer, checkout, booking lookup, and bearer-link operations

apps/web/app/
├── (booking-page-wrapper)/ # Public pack sales pages and profile listing
└── (use-page-wrapper)/     # Host pack management surfaces

apps/web/modules/           # Booking flow and embedded-flow pack selection UI
packages/embeds/            # Verify iframe/embed behavior and integration coverage
packages/i18n/locales/en/common.json
```

**Structure Decision**: Keep domain rules and persistence under a dedicated `packages/features/session-packs` package following existing feature service/repository conventions. Integrate the new service at the current booking, cancellation, reschedule, and email boundaries. Use the existing tRPC router split for authenticated host operations versus public operations, and existing web route groups for public and signed-in pages. Do not add a new API v2 surface because the spec excludes platform integrations.

## Constitution Check (Post-Design)

The design keeps business rules in feature services, database access behind repositories, and public/private operations separate. Sensitive tokens are hashed at rest, payment credentials are selected only as needed and never returned, and session changes are recorded transactionally. Schema expansion is limited to entities required by the specified offer, entitlement, membership, accounting, and notification behaviors. No constitution violation is identified; the repository's schema-change authorization requirement remains for implementation.

## Complexity Tracking

No constitution gate violations require justification. The multiple feature-layer integrations are required by the existing booking/payment architecture and the feature's independent host, buyer, and booking journeys.
