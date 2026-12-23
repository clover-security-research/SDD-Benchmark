# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Add a feature-gated account move workflow to Cal.diy for exporting a user's supported account data, importing a versioned bundle or supported Cal.com account, and reviewing/retrying results. The implementation will use a dedicated feature module with service-owned business logic, Prisma-backed jobs/reports and owner-scoped repositories, the existing tasker for long-running work, tRPC for authenticated operations, and App Router handlers for streaming bundle upload/download and public bearer links. Imports will write validated records in idempotent category transactions without invoking ordinary booking side-effect paths.

## Technical Context

**Language/Version**: TypeScript, current repository toolchain; Node.js server runtime for streaming and background processing.

**Primary Dependencies**: Next.js App Router, tRPC, Prisma, Zod, existing tasker, Node streams and `node:zlib`; no new archive dependency is required for the version 1 newline-delimited JSON gzip format.

**Storage**: PostgreSQL for export/import state, reports and mappings; a private persistent filesystem location configured by `ACCOUNT_MOVE_STORAGE_DIR` for bundle artifacts and staged uploads. Deployments must provide a durable shared volume to every app/task worker that needs the artifacts. Store only opaque object keys in the database.

**Testing**: Vitest conventions in `packages/features` and `packages/trpc`; route and flow coverage under `apps/web`. Validation should cover service/repository ownership, migrations, bundle codec limits, import side-effect isolation, route contracts, and browser flows.

**Target Platform**: Self-hosted Cal.diy web application and task workers, including supported Cal.com source instances reachable from the destination deployment.

**Project Type**: TypeScript monorepo web application (Next.js frontend, tRPC/API, shared feature packages, Prisma/PostgreSQL).

**Performance Goals**: Meet the spec's under-10-minutes active-work target for supported account moves; process large transfers asynchronously and report progress. Accept bundles up to the configurable 200 MB compressed default, with a separate configurable decompressed limit to prevent archive expansion abuse.

**Constraints**: Export only the source user's data and their hosted bookings from the prior 24 months; exclude passwords, MFA secrets, backup codes, API keys and unrelated users' data. Export links expire after seven days; imports and source artifacts are retained for at most 30 days. A user's destination email remains unchanged in self-service imports. Signup may skip destination email confirmation only when the source manifest's verified-email claim is signed by an issuer trusted by the destination; untrusted sources follow ordinary email-verification policy. Booking upserts must preserve UID and references without notifications, webhook deliveries, or new calendar events. Webhook subscriptions are imported inactive. Enforce an instance-level `account-move` flag on every UI and server entry point.

**Scale/Scope**: Individual exports/imports, bundle-based signup, Cal.com API imports and admin group imports in the web application. A group request creates a separate import/report per bundle. No ongoing sync, deleting the old account, or migration of API keys/OAuth clients.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an uncustomized template and contains no ratified project principles or gates. Apply the repository development guide supplied for this task:

- **Architecture and ownership**: Business logic belongs in account-move services; repositories remain data-access-only. Every user-facing read/write is scoped to the actor or target account, with separate instance-admin authorization for cross-account operations.
- **Data access and secrets**: Use Prisma `select` projections and explicit allowlists. Never return `credential.key`, password material, MFA data, or API keys in application responses. A dedicated bundle serializer may place supported connected-app material into the downloadable migration bundle; it must not expose it through preview/report APIs or logs.
- **Types and errors**: Use type-only imports, Zod input validation, early returns, `ErrorWithCode` outside tRPC routers and `TRPCError` in routers. Avoid `any` casts and barrel imports.
- **UI**: Add user-visible text to `packages/i18n/locales/en/common.json`; enforce authorization in route/page handlers as well as protected layouts.
- **Database and packages**: The spec requires persisted export/import/report state and a global feature flag, so Prisma models and migrations are justified. Keep the implementation in existing `packages/features`, `packages/trpc`, `packages/prisma`, and `apps/web` areas; do not create a new top-level project or add dependencies for bundle encoding.

**Gate result**: Pass for planning. No ratified constitution gate is available; design follows the supplied repository guide. Schema changes are a necessary part of this feature and remain subject to the repository's implementation-time schema review boundary.

**Post-design re-check**: Pass. The design adds only focused account-move models/services/routes to existing projects, uses explicit owner scopes, and has no unjustified architecture exception.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── account-move-api.md
└── tasks.md               # Phase 2; not generated by this plan
```

### Source Code (repository root)

```text
packages/features/account-move/
├── services/               # Export/import orchestration, preview, apply, retry, cleanup
├── repositories/           # Owner-scoped export/import/report persistence
├── bundle/                 # Versioned NDJSON+gzip codec and allowlisted DTO schemas
├── sources/                # Cal.com API adapter and source URL validation
└── tasks/                  # Tasker payloads and export/import task handlers

packages/prisma/
├── schema.prisma           # Export, Import, category result and source/target mapping records
└── migrations/             # Account-move persistence and global flag seed

packages/features/flags/
└── config.ts               # Typed `account-move` global flag

packages/trpc/server/routers/viewer/accountMove/
└── ...                     # Authenticated self-service and admin procedures

apps/web/app/(use-page-wrapper)/settings/(settings-layout)/account-move/
└── ...                     # Export, import preview, progress, report and retry UI
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-move/
└── ...                     # Group import and cross-instance report UI
apps/web/app/api/account-move/
└── ...                     # Streaming upload/download, bearer-link and task callback routes
```

**Structure Decision**: This feature crosses the existing Next.js app, tRPC, feature-service, feature-flag, and Prisma layers. Put business rules and reusable schemas in `packages/features/account-move`, keep persistence in repositories, expose authenticated operations through a focused viewer router, and use App Router handlers only where streaming or unauthenticated bearer-link semantics require them. Signup integration belongs in the existing signup page/handler path rather than a new application.

## Complexity Tracking

No constitution violations require a complexity exception. The new persisted state and mappings are required for seven-day exports, 30-day retry sources, per-category reporting, idempotency, and progress recovery.
