# Implementation Plan: Session Packs

**Branch**: `001-session-packs` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

## Summary

Add owner-managed, publicly purchasable session bundles that can be redeemed in the shared web and embedded booking flows. Implement pack offers, purchases, members, payment records, booking allocations, and audit history as a feature domain under `packages/features/` with Prisma persistence. Reuse configured payment credentials and payment-app integrations through a purchase-specific checkout contract; do not attach pack sales to the booking-only `Payment` model. Validate and allocate each session in the existing transactional booking path, with an idempotent usage record for cancellation and reschedule behavior. Add host, public sales, management, profile, and Booker surfaces, plus confirmation/reminder emails and an instance-wide feature flag.

## Technical Context

**Language/Version**: TypeScript 5.9.3; React/Next.js application in the Yarn 4.12.0 monorepo.

**Primary Dependencies**: Next.js, tRPC, Prisma, PostgreSQL, Cal.diy app-store payment integrations, shared Booker, Tasker, React Email, and the existing i18n system.

**Storage**: PostgreSQL via Prisma. Add normalized pack, purchase, membership, event eligibility, payment, booking allocation, and audit records. The existing `Payment` table is booking-specific and is not the pack checkout record.

**Testing**: Vitest for service/repository and booking lifecycle coverage; app-level tests for UI behavior; targeted Playwright coverage for web and embed end-to-end flows. Test commands and scenarios are in [quickstart.md](quickstart.md).

**Target Platform**: Cal.diy web application, including public booking pages and embedded Booker. Platform API v2 and platform booking atoms are excluded by the feature specification.

**Project Type**: TypeScript monorepo web application with shared feature, API, persistence, email, task, and UI packages.

**Performance Goals**: No numeric latency target is stated in the specification. Keep email-based pack lookup indexed and limited to the matching email; keep entitlement checks and allocation inside the booking transaction; avoid external payment calls while holding a database lock.

**Constraints**: 1–100 sessions per pack; validity is absent or 30–730 days; up to five members per purchase; only public event types are eligible; each occurrence or seat consumes one session; an instance-level flag defaults off for beta and on at GA. Payment success and booking/session state transitions must be idempotent. Existing booking confirmation, email verification, and event rules continue to apply.

**Scale/Scope**: An instance-wide offer can cover public events across practitioners. Email identity is case-insensitive and does not require a Cal.diy account. Support public sales, a private bearer-link management page, host management, standard web booking, and embedded booking.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template; it defines no ratified principles or gates. Apply the repository engineering rules supplied for this checkout:

- Keep persistence access in repositories and business rules in feature services; use Prisma `select` projections and type-only imports.
- Use tRPC errors only at tRPC boundaries and `ErrorWithCode` in services/repositories; do not use `any`.
- Add English UI strings to `packages/i18n/locales/en/common.json` and follow existing package/import conventions.
- Protect private purchase and credential data; never expose `credential.key`.
- Use a Prisma migration for the schema and global feature-flag seed. Generated Prisma artifacts are produced by generators, not edited directly.

**Pre-design gate**: PASS. The plan follows the repository stack. Cross-package work and a database migration are required by the specified end-to-end flows; this plan does not make those code or schema changes.

**Post-design gate**: PASS. The design keeps purchase/payment state separate from booking payments, allocates sessions transactionally with booking state, and applies authorization at server/API boundaries. No ratified constitution violations or unjustified architecture additions were found.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── session-packs.md
└── tasks.md                 # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/              # Session pack tables and session-packs feature seed

packages/features/session-packs/
├── repositories/            # Prisma persistence and selected projections
├── services/                # Offer, checkout, purchase, membership, and entitlement rules
├── schemas/                 # Shared input validation
└── lib/                     # Payment callbacks and domain helpers

packages/features/bookings/
├── lib/handleNewBooking/    # Transactional entitlement validation/allocation
├── lib/handleCancelBooking/ # Idempotent session return
└── lib/service/             # Pack payment bypass and existing booking-rule integration

packages/trpc/server/routers/
├── viewer/sessionPacks/     # Authenticated owner operations
└── public/sessionPacks/     # Public sales, lookup, and holder-capability operations

apps/web/
├── modules/session-packs/   # Host dashboard, editor, sales, and manage views
├── modules/bookings/        # Shared Booker pack selection and summary
└── app/(booking-page-wrapper)/ # Public sales and manage routes

packages/emails/src/templates/       # Purchase and pack-specific booking email content
packages/features/tasker/tasks/     # Expiry reminders and low-balance dispatch
packages/i18n/locales/en/common.json # New UI translations
```

**Structure Decision**: Implement one feature domain in `packages/features/session-packs/`, with persistence in `packages/prisma`, tRPC transport in `packages/trpc`, and UI in `apps/web`. Extend shared booking lifecycle and Booker modules rather than creating a second booking engine so the web and embed flows enforce the same rules. Use the existing email and Tasker systems for notifications.

