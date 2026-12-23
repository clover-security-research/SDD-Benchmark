# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Build a versioned, validated account bundle and an Account Move feature module. Use explicit owner-scoped Prisma projections for export; durable object storage and background tasks for bundle creation, expiry, and import; tRPC for authenticated preview, confirmation, reports, and admin workflows; and streaming Next.js route handlers for large uploads and public token downloads. Notify users when exports are ready. Import records in idempotent, resumable category transactions and bypass ordinary booking orchestration so no booking notifications, webhooks, or calendar writes are emitted. A source adapter converts Cal.com API v2 data to the same internal bundle representation.

## Technical Context

**Language/Version**: TypeScript 5.9, Node.js 20 (repository toolchain)

**Primary Dependencies**: Next.js App Router route handlers, tRPC, Prisma 6/PostgreSQL, Zod, Trigger.dev tasker (`@trigger.dev/sdk`); S3-compatible object storage for staged and exported archives (no generic large-file storage adapter was found; implementation must add provider configuration/adapter and review dependency requirements before coding it).

**Storage**: PostgreSQL for export/import metadata, status, and bounded reports; S3-compatible object storage for versioned archive bytes and 30-day retry sources; existing Cal.diy image storage for newly imported images. Never store up to 200 MB archives in Prisma rows.

**Testing**: Vitest for schema, service, repository, and router tests; Playwright for account/admin UI flows; validation commands follow repository conventions. This plan does not run tests.

**Target Platform**: Cal.diy self-hosted and hosted web instances using the existing Next.js/Node runtime and PostgreSQL, with configured object storage and Trigger.dev workers.

**Project Type**: TypeScript monorepo web application (Next.js frontend + tRPC backend + shared feature packages).

**Performance Goals**: Accept up to 200 MB by default with an administrator-configurable cap; support a group of at least 31 bundles; keep upload/download streaming; process imports asynchronously in bounded batches; return a category-level report after each task.

**Constraints**: Seven-day public export links; one active export per user; 30-day retained import source/report; supported booking history up to 24 months; no authentication secrets in bundles; existing-account email is immutable; credentials must be re-encrypted with the destination instance key; uploads and remote fetches must enforce the configured byte cap; remote URL fetch must follow no more than five validated redirects and permit explicitly requested RFC1918 sources while blocking loopback, link-local, and cloud metadata addresses.

**Scale/Scope**: Per-user exports/imports plus admin batch onboarding (at least 31 accounts); categories are profile/preferences, schedules and availability, event types and translations, app credentials/calendar selections, images, bookings/attendees/answers/references, and webhooks.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders, so it defines no ratified principles or gates. Apply the supplied Cal.diy development guide: TypeScript safety, explicit Prisma `select`, service-owned business logic, direct source imports, feature tests in implementation, and no exposure of `Credential.key` in API responses. The proposal passes these gates. The required Prisma models and flag registration touch multiple packages and require a storage adapter; this is necessary for durable export/retry behavior at the specified size and is tracked in Complexity Tracking. No new dependency is added as part of this planning step.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── account-move-api.md
```

### Source Code (repository root)

```text
packages/features/account-move/
├── schemas/                 # Versioned bundle Zod schemas and source adapters
├── services/                # Export, preview, import, report, retention services
├── repositories/            # Owner-scoped Prisma queries and import persistence
└── tasker/                  # Trigger.dev export/import/cleanup tasks

packages/prisma/schema.prisma # Export, import batch, and import status records
packages/features/flags/      # Account Move feature-flag registration
packages/trpc/server/routers/viewer/accountMove/
                              # Signed-in and admin control-plane procedures
apps/web/app/api/account-move/
├── bundles/route.ts          # Authenticated streaming bundle upload
└── exports/[token]/route.ts  # Anonymous time-limited archive download
apps/web/modules/account-move/ # User export/import and admin onboarding UI
packages/i18n/locales/en/common.json # UI strings
```

**Structure Decision**: Follow the existing feature-package, viewer-router, App Router route-handler, and `apps/web/modules` layout. Keep business logic in `packages/features/account-move`; route handlers stream bytes and delegate authorization/storage work; tRPC procedures call the same services. Use a dedicated import persistence path rather than booking creation services because normal booking orchestration triggers communications, webhooks, and calendar work.

## Complexity Tracking

| Violation / complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| Cross-package change and Prisma migration | Account Move crosses feature services, auth/admin API, upload/download routes, UI, flags, and persisted retry/report state. | A single UI/router implementation cannot safely handle 200 MB archives, asynchronous work, or durable retry reporting. |
| S3-compatible storage adapter/configuration | Archives and retry sources exceed reasonable database-row storage and need durability across workers and restarts. | PostgreSQL `Bytes`, process memory, and ephemeral local disk fail size, operational durability, or horizontal-worker requirements. |
| Dedicated booking persistence path | Imports must retain UIDs and avoid all booking side effects. | Existing booking creation orchestration sends communications and queues calendar/webhook work. |

Implementation should be delivered as reviewable slices (export and bundle format; existing-account import; account creation/admin batch; Cal.com adapter/UI), while keeping each code change within the repository PR size guidance.
