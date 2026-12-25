# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Account Move packs a user's account (profile, schedules, event types, apps, bookings, webhooks) into a `.calmove` zip on one instance and unpacks it on another through four entry points (import into my account, sign up by import, admin import, Cal.com import). Both directions share one pipeline: export builds the bundle in a background task; import parses and validates it into a typed in-memory model, shows a preview, then applies ordered, idempotent steps (profile → schedules/event types/apps → bookings → images → webhooks) in a background task and records a per-step report.

Technical approach (details in [research.md](./research.md)):

- New vertical slice `packages/features/account-move/` (repositories, services, bundle codec, Cal.com mapper, tasker, DI modules) following `agents/rules/architecture-vertical-slices.md`, `patterns-dependency-injection.md` and `patterns-trigger-dev.md`.
- Two small new tables plus one blob table (see [data-model.md](./data-model.md)); no change to existing tables.
- Everything gated by a new `account-move` flag in `AppFlags` + a seeding migration.
- Security-critical rules (FR-013/15/17/21) are implemented as pure, unit-tested functions: ID remapping, privileged-field stripping, booking-ownership check and a redirect-aware, SSRF-checked fetcher built on `packages/lib/ssrfProtection.ts`.
- Web UI under `apps/web/modules/account-move/` and routes in `apps/web/app/`; tRPC router `viewer.accountMove` for authenticated actions; two plain route handlers for the public bundle link and sign-up by import.

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, React 18 / Next.js App Router

**Primary Dependencies**: Prisma, tRPC, Zod, `@evyweb/ioctopus` (DI), Trigger.dev tasker (`packages/features/tasker` with async/sync fallback), `ipaddr.js` via `@calcom/lib/ssrfProtection`, `@calcom/lib/crypto` (`symmetricEncrypt/Decrypt`) and `@calcom/lib/crypto/keyring`, `@calcom/lib/server/avatar` (`uploadAvatar`, `uploadLogo`). New dependency for zip read/write with streaming and entry limits: one small zip library (`fflate`, already in `yarn.lock` as a transitive dependency; it becomes a direct dependency of `packages/features`, decision D-03 in research.md).

**Storage**: PostgreSQL via Prisma. Bundle bytes in a dedicated `AccountMoveBlob` table (no object store exists in the repo; bundles carry URLs, not image bytes, so they are small in practice and the 200 MB cap is a ceiling).

**Testing**: Vitest unit tests (`TZ=UTC yarn vitest run <file>`), Vitest integration tests for repositories (`*.integration-test.ts` pattern), Playwright E2E for the two P1 journeys (run only with `ready-for-e2e` label).

**Target Platform**: Cal.diy web app (`apps/web`) on Node server; background work via the existing Tasker (Trigger.dev when `ENABLE_ASYNC_TASKER`, otherwise in-process).

**Project Type**: Web application in a Yarn/Turbo monorepo (features package + tRPC + Next.js app).

**Performance Goals**: Typical account (≤50 event types, ≤5k bookings) exports and imports in a few minutes (SC-001: whole move < 10 min). All cross-referencing uses `Map` lookups (O(n)); DB writes are batched (`createMany` / chunked upserts); no O(n²) loops over bookings.

**Constraints**: Max bundle 200 MB default (`ACCOUNT_MOVE_MAX_BUNDLE_MB`), compressed and expanded; ≤ 5 redirects; 60 s per outbound request; zip entry count and expansion ratio limits; 7-day export TTL; 30-day import source retention; no secrets/tokens in logs.

**Scale/Scope**: Per-user data; admin import of ~30 bundles per session, processed one background task per bundle so one failure never blocks the rest.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no constitution gates to evaluate. In its place the plan is gated against the repository's binding rules in `CLAUDE.md` and `agents/rules/`:

| Gate | Status | How the plan satisfies it |
|------|--------|---------------------------|
| Vertical slice, no circular deps (`packages/features` must not import `@calcom/trpc`) | PASS | Logic in `packages/features/account-move`; tRPC router only in `packages/trpc`; hooks/UI in `apps/web/modules/account-move` |
| Prisma only in repositories; DI via moduleLoader; no static-method repos | PASS | `AccountMove*Repository` classes with injected Prisma; services get deps via `.module.ts` + `.container.ts` |
| `select` not `include` | PASS | All repository queries use `select`; `credential.key` is read only inside the export service and never returned by any API/tRPC/list (FR-018) |
| `ErrorWithCode` outside tRPC | PASS | Services throw `ErrorWithCode`; router relies on `errorConversionMiddleware` |
| DTO/Zod at boundaries | PASS | Bundle files, preview, report and API payloads defined as Zod schemas in `packages/lib/dto/` (types) and parsed on read |
| No breaking API changes; API v2 untouched | PASS | No existing endpoint changes; API endpoints for export/import are out of scope |
| i18n for all UI strings | PASS | Keys added to `packages/i18n/locales/en/common.json` |
| Trigger.dev tasker pattern (`schemaTask`, config, dynamic imports) | PASS | `packages/features/account-move/lib/tasker/` mirrors `calendars/lib/tasker` |
| Tests ≥80% of new code | PASS (planned) | Unit tests for every pure module; integration tests for repositories; E2E for P1 |
| PR size (<500 lines / <10 files) | **Deviation** | Feature is inherently large; delivered as the PR sequence in "Delivery slicing" below, each PR within limits |
| Schema change and new dependency are "ask first" | **Decision recorded** | No one is available to ask; decisions and rationale in research.md (D-02, D-03). Reviewers can veto at PR time |

Post-design re-check: same result; no unjustified violations (the only deviation is the PR-size one, resolved by slicing).

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── bundle-format.md        # .calmove archive layout and per-file schemas
│   ├── http-endpoints.md       # public bundle link + sign-up by import route handlers
│   └── trpc-router.md         # viewer.accountMove procedures
└── tasks.md                    # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AccountMoveExport, AccountMoveImport, AccountMoveBlob, enums
└── migrations/<ts>_add_account_move/migration.sql
└── migrations/<ts>_seed_account_move_feature/migration.sql   # Feature row, enabled=false

packages/lib/dto/
└── accountMove.ts                                  # Zod schemas + inferred types (manifest, bundle parts, preview, report)

packages/lib/
└── ssrfProtection.ts                               # reused unchanged

packages/features/flags/config.ts                   # + "account-move": boolean

packages/features/account-move/
├── di/ (tokens.ts, *.module.ts, *.container.ts)
├── repositories/
│   ├── PrismaAccountMoveExportRepository.ts
│   ├── PrismaAccountMoveImportRepository.ts
│   ├── PrismaAccountMoveBlobRepository.ts
│   └── PrismaAccountMoveSourceRepository.ts        # reads/writes user-owned rows for export and import (select-only)
├── lib/
│   ├── bundle/ (BundleWriter.ts, BundleReader.ts, zipLimits.ts, manifest.ts)
│   ├── credentials/ (credentialCodec.ts)           # decrypt-on-export, re-encrypt-on-import
│   ├── safeFetch.ts                                # redirect-aware SSRF-checked fetch with caps
│   ├── privilegedFields.ts                         # allow/deny lists per way in (FR-015)
│   ├── idMap.ts                                    # bundle-id → target-id cross references (FR-013)
│   ├── calcom/ (CalcomApiClient.ts, calcomToBundle.ts)
│   └── tasker/ (types.ts, AccountMoveTasker.ts, …TriggerTasker.ts, …SyncTasker.ts, AccountMoveTaskService.ts, trigger/{config,schema,export-account,import-account}.ts)
├── services/
│   ├── AccountMoveExportService.ts
│   ├── AccountMoveImportService.ts                 # preview + run orchestration, re-run, retention
│   ├── AccountMoveSignupService.ts                 # sign up by import (FR-025)
│   ├── AccountMoveAdminImportService.ts            # FR-026
│   └── steps/ (ProfileStep, SchedulesStep, EventTypesStep, AppsStep, BookingsStep, ImagesStep, WebhooksStep).ts
└── (tests alongside each file)

packages/emails/templates/ + packages/emails/src/templates/   # AccountMoveExportReadyEmail (reuse existing "set password" email for admin import)

packages/trpc/server/routers/viewer/accountMove/
├── _router.ts, *.handler.ts, *.schema.ts           # see contracts/trpc-router.md
└── registered in packages/trpc/server/routers/viewer/_router.tsx

apps/web/app/
├── api/account-move/bundle/[exportId]/route.ts     # public bundle link (GET)  -> contracts/http-endpoints.md
├── api/account-move/signup/route.ts                # sign up by import (POST)
├── api/cron/account-move-cleanup/route.ts          # expire exports (7 d), purge sources (30 d)
├── (use-page-wrapper)/settings/(settings-layout)/my-account/account-move/…/page.tsx   # export + import-into-my-account + report pages (permission/feature check in page.tsx)
├── (use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx             # admin list, admin import
└── (use-page-wrapper)/signup/ (extend page with "Sign up by import" entry when flag on)

apps/web/modules/account-move/                      # views, tRPC hooks, components
packages/i18n/locales/en/common.json                # new strings
```

**Structure Decision**: Web application inside the existing monorepo. Business logic and data access live in a new `packages/features/account-move` vertical slice; tRPC router in `packages/trpc`; UI and tRPC hooks in `apps/web/modules/account-move` (tRPC must not be imported from `packages/features`). Public/unauthenticated endpoints are Next.js route handlers (not tRPC) so they can stream bytes and be rate-limited by IP.

### Delivery slicing (each PR < 500 lines / < 10 code files)

1. Schema + migrations + feature flag + DTO schemas.
2. Safe primitives: zip limits, `safeFetch`, privileged fields, idMap, credential codec (+ unit tests).
3. Export: repositories, service, task, email, public bundle route, cleanup cron.
4. Import core: bundle reader, preview, steps 1–3 (profile, schedules, event types), report.
5. Import steps: apps, bookings, images, webhooks; re-run.
6. tRPC router + UI for export and import into my account (P1).
7. Sign up by import (P2).
8. Admin import + admin list (P2).
9. Cal.com import (P3) and report/re-run polish.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New tables (3) and a feature-flag migration | Exports/imports need durable state, a retained source for 30-day re-runs and a secret token | Reusing existing tables (e.g. `Task`) cannot hold per-step reports, ownership and expiry cleanly |
| Large feature (multi-PR) | Spec spans export, 4 imports, security rules | A single PR would breach size limits; slicing above keeps each PR reviewable |
| New zip dependency (if not present) | Safe reading requires per-entry size/ratio control | Hand-rolled zip parsing is riskier than a vetted library |
