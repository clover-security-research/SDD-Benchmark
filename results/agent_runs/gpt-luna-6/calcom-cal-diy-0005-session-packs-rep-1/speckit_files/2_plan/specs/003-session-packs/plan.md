# Implementation Plan: Session Packs

**Branch**: `003-session-packs` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-session-packs/spec.md`

## Summary

Add prepaid session packs to the Cal.diy web application. Store pack offers, purchases, member access, booking redemptions, and an append-only balance activity trail in PostgreSQL. Implement owner and holder flows through feature-scoped services and tRPC, public sale and management pages in the Next.js application, and booking integration at the regular, recurring, seated, cancellation, and reschedule lifecycle boundaries. Paid purchases use an app-store payment adapter bound to the owner's installed payment credential and become active only after verified, idempotent payment confirmation. A global feature flag gates public and authenticated surfaces.

## Technical Context

**Language/Version**: TypeScript (strict mode), current repository Yarn workspace toolchain

**Primary Dependencies**: Next.js/React, tRPC, Zod, Prisma, PostgreSQL, Cal.diy app-store payment services, `@calcom/emails`, existing booking tasker and cron patterns

**Storage**: PostgreSQL via Prisma; new pack, purchase, membership, redemption, balance activity, and reminder records

**Testing**: Vitest unit and integration tests; focused database-backed tests for transaction, idempotency, and lifecycle behavior; Playwright only if later requested for full end-to-end coverage

**Target Platform**: Cal.diy web application and embedded web booking; API v2 and Platform atoms are excluded

**Project Type**: TypeScript monorepo web application

**Performance Goals**: The spec sets no latency SLO. Preserve interactive lookup performance with indexed owner, normalized email, event eligibility, purchase status/expiry, and booking relations; validate the spec's 95% correct pack lookup outcome and no-overspend concurrency outcome.

**Constraints**: Feature disabled by default during beta; payment credentials remain server-only; email matching is case-insensitive; booking rules remain in force; pending payment is not redeemable; purchase totals are snapshots; event eligibility changes apply immediately to existing purchases; no API v2, atoms, coupons, subscriptions, partial provider refunds, cash balances, or per-member caps.

**Scale/Scope**: One feature spanning Prisma, a feature module, tRPC, Next.js public/owner/holder and booking experiences, app-store payment integration, email, reminder scheduling, translations, and focused tests. The spec does not give a deployment volume target.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template and establishes no project-specific principles or gates. The supplied repository development guide is therefore used for this design: keep business logic in feature services, use explicit Prisma `select`s, keep payment credentials private, use type-only imports, use the existing app-store/Next.js/tRPC conventions, add translations for UI text, and add a Prisma migration rather than editing generated files. The feature necessarily touches multiple packages and adds persistent models because its required user flows span payments, bookings, public pages, and notifications; this is required by the specification and the codebase's boundaries. No avoidable architectural gate violation is identified.

**Pre-design gate**: PASS, subject to implementing balance mutation and redemption atomically and idempotently.

## Project Structure

### Documentation (this feature)

```text
specs/003-session-packs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── session-packs.md
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/<timestamp>_session_packs/migration.sql

packages/features/session-packs/
├── repositories/
├── services/
├── lib/
└── types.ts

packages/app-store/<supported-payment-app>/ # checkout adapter and verified fulfillment hook

packages/trpc/server/routers/
├── viewer/sessionPacks/
└── public/sessionPacks/                 # or the existing public router location

apps/web/app/
├── (booking-page-wrapper)/[user]/       # profile Packs tab
├── (booking-page-wrapper)/[user]/packs/[slug]/ # public sales page
├── (use-page-wrapper)/manage-pack/[token]/ # private holder page
└── api/cron/session-pack-reminders/     # idempotent reminder dispatch

packages/features/bookings/lib/service/  # regular/recurring booking integration
packages/features/bookings/lib/handleSeats/ # seat redemption integration
packages/features/bookings/lib/handleCancelBooking.ts
packages/emails/src/templates/           # purchase, booking, and reminder emails
packages/features/flags/config.ts        # typed global flag
packages/prisma/migrations/             # seed `session-packs` disabled by default
packages/i18n/locales/en/common.json
```

**Structure Decision**: Use a dedicated `packages/features/session-packs` feature module for persistence access and business rules, tRPC routers for authenticated owner/holder and narrowly scoped public operations, and the existing Next.js app for pages and booking surfaces. Keep integration points in the existing booking, app-store, feature-flag, email, and cron packages. Do not add API v2 or Platform atoms in this release. The exact public-router registration path should follow the current router registry during implementation.

## Design Decisions

- Represent each purchase separately from the existing `Payment` model. Existing provider payment services and `Payment` records are booking-bound; a pack purchase has no booking. A pack-specific adapter must initiate checkout and verify the provider result using the owner's selected installed payment credential.
- Treat provider completion callbacks/webhooks as untrusted input until verified server-side. Enforce unique provider references and an idempotent pending-to-active transition. A browser redirect alone must not activate a purchase.
- Persist a mutable balance for atomic availability checks and append-only activity rows carrying balance-before, balance-after, actor, action, and optional booking. Apply each mutation and its activity record in one transaction. Give each occurrence or seated attendee a unique redemption identity.
- Reserve a session when a pack booking is accepted into the Cal.diy booking flow, including bookings pending host confirmation. Release it if the booking is declined or cancelled under the pre-start cancellation rule. This prevents concurrent bookings from spending the same last session. A reschedule transfers the redemption to the replacement booking atomically; host-requested rescheduling releases it.
- Snapshot session total, price, currency, and validity on purchase. Resolve current event eligibility from the pack's current event-type links so edits take effect for existing purchases.
- Give every purchase a cryptographically random private management token; store its hash for verification and keep only server-encrypted token material needed for confirmation-email retries/reissue. Treat the possession link as a bearer credential, scope holder/member actions to their allowed capabilities, and never expose payment credential JSON.
- Use normalized email columns for buyer/member lookup, with case-insensitive uniqueness constraints per purchase where supported, and enforce the five-member cap in the service transaction.
- Use persisted reminder delivery keys so cron retries cannot send a reminder twice for the same qualifying balance transition or expiry event.

## Post-design Constitution Check

**GATE: PASS.** The design keeps business rules in feature services, uses narrow repository projections, gives balance and payment transitions explicit transactional/idempotent boundaries, and isolates the feature within established packages. The database migration is necessary for the required durable audit and concurrency guarantees. Cross-package integration is inherent in the specified workflows and remains within the existing monorepo architecture. No additional constitution violation is introduced.

## Complexity Tracking

No constitution violations require an exception. The dedicated feature module and new tables are warranted by durable ownership, access control, payment state, concurrency-safe redemption, and auditable balance management requirements.
