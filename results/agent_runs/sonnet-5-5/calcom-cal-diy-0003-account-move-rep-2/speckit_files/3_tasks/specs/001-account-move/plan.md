# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Add an "Account Move" feature: a user packs their account into a `.calmove` zip bundle (export) and any of four ways in (settings import, sign-up by import, admin bulk import, Cal.com API import) unpacks it through **one shared, resumable, idempotent import pipeline**. Technically: a new vertical slice `packages/features/account-move/` (services, repositories, DI, Trigger.dev taskers), two new Prisma models (`AccountExport`, `AccountImport`), a single hardened outbound fetcher built on `packages/lib/ssrfProtection.ts`, tRPC routers under `viewer/accountMove` and `viewer/admin`, one public bundle-download route handler, and web UI under `apps/web/modules/account-move/`. The bundle is treated as untrusted input throughout: field allow-lists on import, ownership checks on every write, and secrets excluded on export.

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, Next.js App Router
**Primary Dependencies**: Prisma, tRPC, Zod, `@trigger.dev/sdk` (Tasker pattern), `@evyweb/ioctopus` DI, `ipaddr.js` (via `ssrfProtection`), a streaming zip library (`fflate`/`yazl`+`yauzl`; see research R3 — new dependency, needs approval per CLAUDE.md)
**Storage**: PostgreSQL via Prisma. Bundle files: Postgres `bytea` chunks vs. object storage resolved in research R2 (decision: pluggable `BundleStorage` interface; default DB-backed table, since the repo has no generic blob store beyond `Avatar.data`)
**Testing**: Vitest (`TZ=UTC yarn test`); integration tests via `*.integration-test.ts`; Playwright E2E only for the happy path
**Target Platform**: Web app (`apps/web`) on cloud and self-hosted; no `apps/api/v2` endpoints (spec Assumptions)
**Project Type**: Monorepo web application (Yarn/Turbo)
**Performance Goals**: Typical export <1 min (SC-008); import streams bundle entries, never holding the 200 MB bundle fully in memory
**Constraints**: Bundle ≤ `ACCOUNT_MOVE_MAX_BUNDLE_MB` (200); decompressed size bounded (zip-bomb guard); 60 s / 5-redirect outbound fetch; no emails/SMS/webhooks during import; secrets never in logs/reports
**Scale/Scope**: Admin import of ~31+ bundles per session; accounts with up to 24 months of bookings

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so it imposes no gates. The binding gates are therefore the repository rules in `CLAUDE.md` and `agents/rules/`:

| Gate | Status | How the plan satisfies it |
|------|--------|---------------------------|
| Vertical slice under `packages/features/<domain>` | PASS | `packages/features/account-move/` |
| No `@calcom/trpc` import in `packages/features` | PASS | tRPC routers in `packages/trpc`; hooks in `apps/web/modules/account-move` |
| Prisma only in repositories; DI via moduleLoader | PASS | `AccountExportRepository`, `AccountImportRepository`, per-entity writer repositories; services via `.module.ts`/`.container.ts` |
| `select` not `include`; never expose `credential.key` | PASS | Explicit selects; the exported profile uses a *deny-list-over-select* (see research R5); credentials only handled in `AppsStep`, re-encrypted, never returned |
| `ErrorWithCode` outside tRPC | PASS | Services throw `ErrorWithCode` |
| Trigger.dev Tasker pattern (`schemaTask`, config, dynamic import) | PASS | `AccountMoveTasker` modelled on `calendars/lib/tasker` |
| No circular deps / no barrel imports | PASS | Direct imports only; `lib` has no feature imports (fetcher lives in `features/account-move`) |
| Schema change needs approval | FLAGGED | Two new models + one Feature seed migration; documented in data-model.md. New zip dependency also flagged |
| PR size (<500 lines / <10 files) | FLAGGED | Feature far exceeds one PR; see "Delivery slicing" below |
| Translations in `en/common.json`; tests ≥80% on new code | PASS | Required in tasks |

Post-design re-check: unchanged; the two flags are recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── trpc-account-move.md
│   ├── bundle-download-route.md
│   └── bundle-format.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + AccountExport, AccountImport, enums
└── migrations/<ts>_add_account_move/              # tables
└── migrations/<ts>_seed_account_move_feature/     # Feature row 'account-move' (enabled=false)

packages/features/flags/config.ts                  # + "account-move" in AppFlags

packages/features/account-move/
├── di/                                            # tokens.ts, *.module.ts, *.container.ts
├── repositories/                                  # AccountExportRepository, AccountImportRepository,
│                                                  # AccountMoveProfileRepository, ... (Prisma lives here)
├── services/
│   ├── AccountExportService.ts                    # build bundle, enforce single active export
│   ├── AccountImportService.ts                    # orchestrates ordered steps, resume, locking
│   ├── BundleReader.ts / BundleWriter.ts          # streaming zip, size + path guards, manifest
│   ├── OutboundFetcher.ts                         # the one fetch component (FR-023..025)
│   ├── CalComConverter.ts                         # Cal.com API v2 → bundle (FR-022)
│   ├── steps/                                     # ProfileStep, SchedulesStep, EventTypesStep,
│   │                                              # AppsStep, BookingsStep, ImagesStep, WebhooksStep
│   └── AccountProvisioner.ts                      # new-account creation for sign-up/admin
├── lib/
│   ├── schemas/                                   # Zod per bundle file (allow-lists)
│   ├── profileFields.ts                           # secret deny-list + import allow-list
│   └── tasker/                                    # AccountMoveTasker/Trigger/Sync/TaskService, trigger/{config,schema,export,import}.ts
└── **/*.test.ts

packages/trpc/server/routers/viewer/accountMove/   # _router, export/import/preview/rerun handlers+schemas
packages/trpc/server/routers/viewer/admin/         # + importAccounts, listAccountMoves handlers
packages/emails/                                   # account-export-ready template (reuse email infra)

apps/web/app/api/account-move/bundle/[token]/route.ts   # public, tokenised download
apps/web/app/api/account-move/signup/route.ts           # sign-up by import (multipart)
apps/web/app/api/account-move/upload/route.ts           # multipart bundle upload (size-capped)
apps/web/app/api/cron/account-move-cleanup/route.ts     # 7-day exports / 30-day sources
apps/web/modules/account-move/                          # views + hooks (settings, report, admin, signup)
apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx
packages/i18n/locales/en/common.json                    # strings
```

**Structure Decision**: Single vertical slice in `packages/features/account-move` with framework-agnostic services; web-only (tRPC hooks, multipart routes, pages) in `apps/web`. Permission checks live in `page.tsx`, never `layout.tsx`.

## Delivery slicing (PR size rule)

1. Schema + flag + migrations. 2. `OutboundFetcher` + bundle format/zip I/O + schemas. 3. Export service/tasker/route/UI. 4. Import pipeline steps (profile→webhooks) + report. 5. Settings import UI + re-run + cleanup cron. 6. Sign-up by import. 7. Admin import + Account moves list. 8. Cal.com converter. `/speckit-tasks` should preserve this order.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| New Prisma models | Need durable export/import state, report, resume point, locks | Reusing `Task` table can't hold per-step reports or ownership/retention |
| New zip dependency | Streaming zip needed for 200 MB bundles | Hand-rolled zip is a security risk; buffering in memory exceeds task machine limits |
| Large multi-PR feature | Spec spans 4 ways in | Slicing above keeps each PR reviewable |
