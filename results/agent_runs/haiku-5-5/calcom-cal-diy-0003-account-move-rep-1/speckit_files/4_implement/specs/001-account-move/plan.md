# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Research decisions are in [research.md](./research.md). Entities are in [data-model.md](./data-model.md). External interfaces are in [contracts/](./contracts/). The quickstart is [quickstart.md](./quickstart.md).

## Summary

Account Move lets a user pack a whole account into one **move bundle** (a zip of seven JSON files plus optional images), export it from the old instance, and import it into a new one. Four entry points (import into my account, sign up by import, admin import, import from Cal.com) all run one import pipeline. The pipeline validates the bundle, shows a preview, then applies profile, schedules, event types, apps, bookings and webhooks in steps. Each step writes a report entry so re-runs are safe and create no duplicates.

Technical approach, from research:

- Bundle format is versioned Zod schemas, validated before any write (research §2).
- Connection data is wrapped with a per-export bundle key so it is readable only with the link fragment or the move code (research §3). This is a deviation the spec does not mention.
- All fetches (bundle links, images, Cal.com API) go through one `SafeFetcher` that checks every redirect hop (research §5).
- A `AccountMoveLink` table records what each import created, so re-runs map by source id, not by guessing (research §9).
- A partial unique index enforces one running import per account (research §8).
- Export and import run as Tasker jobs with the repo's sync fallback (research §11).
- Sign-up by import keeps the confirmation email. This is a deviation from FR-033 and is recorded in research §7.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; Next.js App Router in `apps/web`.

**Primary Dependencies**: Prisma (PostgreSQL), tRPC (`packages/trpc`), Zod, `@trigger.dev/sdk` (Tasker pattern), `@evyweb/ioctopus` (DI via moduleLoader), existing `packages/lib/ssrfProtection.ts`, `packages/lib/crypto.ts`. **New, needs approval**: `fflate` for zip read and write (research §1).

**Storage**: PostgreSQL through Prisma for the four new models and the feature row. Bundle files on local disk under `ACCOUNT_MOVE_STORAGE_DIR`, behind an `AccountMoveFileStore` interface (research §6).

**Testing**: Vitest for unit tests (`TZ=UTC yarn test`), Vitest integration tests against Prisma for the import pipeline and idempotency (pattern: `features.repository.integration-test.ts`). Playwright E2E only with the `ready-for-e2e` label. The Playwright suite is not run in full without approval (CLAUDE.md).

**Target Platform**: Linux server running the web app; modern browsers for the settings, import and admin screens.

**Project Type**: Feature inside a web application monorepo (`packages/features`, `packages/trpc`, `apps/web`). Not an API v2 feature (FR-045).

**Performance Goals**: A typical account (50 event types, 1 year of bookings, 3 apps) moves in under 10 minutes of user time (SC-001). Import matching uses `Map` lookups by slug, uid and source id, never nested scans, so a 200 MB bundle stays O(n log n) or O(n) (CLAUDE.md performance rule). Bundle reading and fetching stream.

**Constraints**: Bundle at most 200 MB. Each fetch 60 s, at most 5 redirects, every hop SSRF-checked. Error bodies at most 1 KB, token redacted. No secret, token or bundle key in logs, reports or API responses. Export deleted after 7 days; import sources kept 30 days. Feature off by default for the beta (FR-042).

**Scale/Scope**: Per-admin batch of up to 31 accounts (SC-006). Typical account as above. Beta customers: four named organisations (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It defines no ratified principles, so there are no constitution gates to evaluate. The repo's `CLAUDE.md` and `agents/rules/` are applied as the working gates instead.

| Rule (source) | Status | How the plan meets it |
|---------------|--------|-----------------------|
| Features contain no tRPC imports (`architecture-features-modules`, `architecture-circular-dependencies`) | Pass | Services and repositories live in `packages/features/account-move/`. tRPC handlers live in `packages/trpc`. |
| Repositories only do data access; business logic in services (`data-repository-pattern`, `data-repository-methods`) | Pass | `Prisma*Repository` classes only query. Matching and rules live in services. |
| DTOs at boundaries, Zod-validated, no Prisma types out (`data-dto-boundaries`) | Pass | DTOs in `packages/lib/dto/accountMove/`. Bundle schemas are Zod. |
| `select` not `include`; never return `credential.key` (`data-prefer-select-over-include`) | Pass | Every query has a `select`. Credential reads select explicit columns; keys are never selected for API output. |
| `ErrorWithCode` in non-tRPC files; `TRPCError` only in routers (`quality-error-handling`) | Pass | Services throw `ErrorWithCode`. Routers rely on `errorConversionMiddleware`. |
| DI via moduleLoader, no static or manual `new` (`patterns-dependency-injection`) | Pass | Tokens in `di/tokens.ts`, one `*.module.ts` per service, one `*.container.ts` getter per entry point. |
| Tasker pattern with `schemaTask`, config file, sync fallback (`patterns-trigger-dev`) | Pass | `export/tasker/` and `import/tasker/` follow `calendars/lib/tasker`. |
| No O(n²) in backend (`performance-avoid-quadratic`) | Pass | Maps keyed by slug, uid and source id. |
| Direct imports, no barrels (`quality-avoid-barrel-imports`) | Pass | No `index.ts` is created in the new package. |
| Translations for UI strings (CLAUDE.md) | Pass | All strings go to `packages/i18n/locales/en/common.json` under `account_move_*`. |
| Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | Pass | Admin and owner checks sit in the page files. |
| Date handling without Day.js in new code where timezone isn't needed (CLAUDE.md) | Pass | Expiry math uses native `Date` and `date-fns`. |
| Conventional commits and draft PRs (CLAUDE.md) | Pass | Each delivery PR is a `feat:` draft. |
| Ask before adding dependencies (CLAUDE.md *Ask first*) | **Needs approval** | `fflate` is required. The first implementation task asks for approval before any code uses it. |
| Ask before schema changes to `schema.prisma` (CLAUDE.md *Ask first*) | **Needs approval** | Four models, four enums and one partial index. Requested in the first delivery PR. |
| Ask before changes spanning several packages (CLAUDE.md *Ask first*) | **Needs approval** | The feature touches `packages/prisma`, `packages/features`, `packages/trpc`, `packages/lib`, `packages/i18n`, `apps/web`. Approval is requested together with the schema approval. |
| PR size under 500 lines and 10 code files (CLAUDE.md) | **Requires split** | The feature is split into seven PRs (see Delivery below). No single PR meets the limit for the whole feature. |
| Test coverage near 80% for new code (`testing-coverage-requirements`) | Pass (planned) | Unit tests for schemas, reader, fetcher, key wrapping, matching; integration tests for idempotency and the lock. |

**Gate result**: No gate fails. Items marked *Needs approval* or *Requires split* are actions, not violations, and they are listed for the user.

**Post-design re-check**: Still passes. The design uses no new patterns beyond those listed, and the one new dependency is named.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── spec.md              # Feature specification (input)
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── move-bundle-format.md
│   ├── bundle-link-endpoint.md
│   └── web-procedures.md
├── checklists/
│   └── requirements.md  # Existing
└── tasks.md             # Created by /speckit-tasks, not by this plan
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # +4 models, +enums, +User relations (approval needed)
└── migrations/
    ├── <ts>_account_move_tables/migration.sql      # generated by prisma migrate dev --create-only
    ├── <ts>_account_move_running_import_index/migration.sql   # hand-written partial unique index
    └── <ts>_seed_account_move_feature/migration.sql           # Feature row, enabled = false

packages/lib/dto/accountMove/                       # DTOs for procedures and UI (no Prisma types)
├── AccountExportDto.ts
├── ImportPreviewDto.ts
├── ImportReportDto.ts
└── AccountImportListItemDto.ts

packages/features/account-move/                     # Vertical slice, framework-agnostic
├── bundle/
│   ├── schemas/                                    # Zod schemas per file, manifest, format v1
│   ├── BundleWriter.ts                             # builds the zip from DTOs
│   ├── BundleReader.ts                             # validates and reads the zip
│   └── bundleLimits.ts                             # size caps, read from env
├── lib/
│   ├── fetch/SafeFetcher.ts                        # redirects, timeout, size cap, SSRF (research §5)
│   ├── fetch/redactBundleUrl.ts                    # token and fragment redaction
│   ├── crypto/bundleKey.ts                         # wrap/unwrap per-export key (research §3)
│   ├── crypto/linkToken.ts                         # token, digest, ciphertext (research §4)
│   ├── storage/AccountMoveFileStore.ts             # interface + local disk adapter
│   └── calcom/CalComSourceReader.ts                # US5 conversion to bundle DTOs
├── export/
│   ├── AccountExportService.ts                     # create, replace, delete, mark ready
│   ├── collectAccountData.ts                       # reads only the user's own data (FR-001, SC-005)
│   ├── repositories/PrismaAccountExportRepository.ts
│   ├── tasker/AccountMoveExportTasker.ts
│   ├── tasker/AccountMoveExportTriggerTasker.ts
│   ├── tasker/AccountMoveExportSyncTasker.ts
│   └── tasker/trigger/{config.ts,schema.ts,export-account.ts}
├── import/
│   ├── AccountImportService.ts                     # preview, start, rerun, lock
│   ├── preview/buildImportPreview.ts               # what will be created, updated, renamed, skipped
│   ├── steps/                                      # one file per step, each writes its AttemptRecord
│   │   ├── applyProfile.ts
│   │   ├── applySchedules.ts
│   │   ├── applyEventTypes.ts                      # slug rules, -2 suffix (FR-014)
│   │   ├── applyApps.ts                            # disconnected state on rejection (FR-020)
│   │   ├── applyBookings.ts                        # uid ownership, no side effects (FR-017, FR-022)
│   │   ├── applyWebhooks.ts                        # always disabled (FR-023)
│   │   └── downloadImages.ts                       # failures become warnings (FR-021)
│   ├── repositories/PrismaAccountImportRepository.ts
│   ├── repositories/PrismaAccountMoveLinkRepository.ts
│   ├── repositories/PrismaAccountImportAttemptRepository.ts
│   ├── tasker/AccountMoveImportTasker.ts           # + TriggerTasker, SyncTasker, trigger/*
│   └── signup/createAccountFromBundle.ts           # US3, confirmation kept (research §7)
├── cleanup/
│   └── purgeExpiredAccountMove.ts                  # exports at 7 days, sources at 30 days (FR-005, FR-027)
├── di/
│   ├── tokens.ts                                   # ACCOUNT_MOVE_DI_TOKENS
│   ├── AccountExportService.module.ts
│   ├── AccountImportService.module.ts
│   ├── AccountExportService.container.ts
│   ├── AccountImportService.container.ts
│   └── AccountMoveCleanup.container.ts
└── tests/                                          # unit and integration tests (co-located alternative: *.test.ts beside source)

packages/trpc/server/routers/viewer/accountMove/
├── _router.ts                                      # export, import, admin sub-routers
├── export.get.handler.ts  export.create.handler.ts  export.delete.handler.ts  export.getBundleLink.handler.ts
├── import.previewUpload.handler.ts  import.previewLink.handler.ts  import.start.handler.ts
├── import.rerun.handler.ts  import.getReport.handler.ts  import.cancelPreview.handler.ts  import.fromCalCom.handler.ts
├── admin.previewBatch.handler.ts  admin.startBatch.handler.ts  admin.listImports.handler.ts
└── *.schema.ts                                     # Zod input schemas, one per handler

packages/trpc/server/routers/viewer/_router.tsx     # register accountMove router (one line)

apps/web/app/api/account-move/bundles/[exportId]/[token]/route.ts   # bundle link GET (contract)
apps/web/app/api/cron/account-move-cleanup/route.ts                  # purge job, same pattern as existing cron routes

apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/
├── page.tsx                                        # permission check here
└── import/[importId]/page.tsx

apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-move/page.tsx

apps/web/modules/account-move/                      # tRPC hooks and views (architecture-features-modules)
├── hooks/                                          # useAccountExport, useImportPreview, ...
└── views/                                          # ExportCard, ImportPreview, ImportReport, AdminBatchImport, CalComImportForm

apps/web/modules/auth/ (existing sign-up view; exact file to be located in PR 5)   # add the "Bring your account" link (FR-032)

packages/i18n/locales/en/common.json                # account_move_* keys
```

**Structure Decision**: The feature is a vertical slice under `packages/features/account-move/`, following `calendars` and `webhooks`. Services, repositories and the bundle code live in the package and have no tRPC or Next.js imports. Thin tRPC handlers and web pages sit in the existing `packages/trpc` and `apps/web` locations. Apps and cron routes follow the existing layout. No `index.ts` barrels are added.

## Delivery: PR split

Per CLAUDE.md, the whole feature cannot be one PR. Each PR below is a draft, stays under 500 changed lines and under 10 code files where possible, and is merged in order. Tests ship with each PR.

| PR | Scope | Depends on | Spec coverage |
|----|-------|------------|---------------|
| 1 | Schema, migrations (tables, partial index, Feature seed), DTOs, bundle schemas, `BundleReader` and `BundleWriter`, limits | none | FR-002, FR-009 (format), FR-010 |
| 2 | Export: service, repository, Tasker, bundle-link route, cron purge, export settings UI, email notification | PR 1 | US1, FR-001 to FR-008 |
| 3 | Import core: `SafeFetcher`, link and upload preview, import service, lock, report, steps for profile, schedules, event types, images; "import into my account" UI | PR 1, PR 2 | US2 (part), FR-009, FR-010, FR-012, FR-014, FR-015, FR-021, FR-024 to FR-031 |
| 4 | Import steps for apps (encrypted, disconnected on rejection), bookings (uid ownership, no side effects), webhooks (disabled), re-run from report | PR 3 | US2 (rest), FR-016 to FR-020, FR-022, FR-023, FR-025 |
| 5 | Sign-up by import and the sign-up link | PR 3, PR 4 | US3, FR-032 to FR-034 |
| 6 | Admin import: batch preview and start, admin list, role and locked handling | PR 3, PR 4 | US4, FR-013, FR-035 to FR-037, FR-041 |
| 7 | Cal.com import: `CalComSourceReader`, API key handling, reconnect list | PR 3, PR 4 | US5, FR-038 to FR-040 |

The feature switch (FR-042) is seeded in PR 1 and checked by every procedure and by the bundle-link route. It stays off for the beta.

## Phase 0: Research

Complete. See [research.md](./research.md). No `NEEDS CLARIFICATION` items remain. The decisions that change the spec are research §3 (move code for connection data), §4 (token storage), §7 (sign-up confirmation kept).

## Phase 1: Design and Contracts

Complete. Artifacts:

- [data-model.md](./data-model.md): four new models, seven enums, one partial unique index, the `AccountMoveLink` mapping, step records, state transitions.
- [contracts/move-bundle-format.md](./contracts/move-bundle-format.md): the version-1 zip and JSON contract between instances.
- [contracts/bundle-link-endpoint.md](./contracts/bundle-link-endpoint.md): the HTTP route and the client-side fetch rules.
- [contracts/web-procedures.md](./contracts/web-procedures.md): tRPC procedures, page routes and permission placement.
- [quickstart.md](./quickstart.md): how to run and check each entry point.

## Decisions and deviations

These need product sign-off before the beta. Each is also recorded in research.md.

1. **Move code for connection data** (research §3). A downloaded bundle needs a short code to decrypt apps. The spec does not mention this step.
2. **Sign-up confirmation kept** (research §7). FR-033, US3-3 and SC-007 are not met in the beta. The confirmation email is sent regardless.
3. **Private-network sources as an environment setting** (research §5). Off by default.
4. **Local-disk bundle storage** (research §6). Cloud deployments with several app servers need shared storage before enabling the switch.
5. **Cal.com API version** (research §12). Chosen during PR 7 to match the existing code.

## Risks

- **Bundle trust**: unsigned bundles. Mitigated by decision 2 and by the rule that only admin import sets role and locked state (FR-013).
- **Storage on multi-server deployments**: decision 4.
- **Booking uid collisions with other accounts**: handled by the ownership check (FR-017), which is tested with a crafted bundle.
- **Cal.com API drift**: isolated in `CalComSourceReader`, covered by recorded fixtures.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Seven PRs for one feature (CLAUDE.md size limit) | The feature spans schema, export, import, admin, sign-up and Cal.com. One PR would exceed 500 lines and 10 files by a wide margin | A single PR would be unreviewable and would violate the repo's PR size rule |
| `AccountMoveLink` mapping table | Re-runs must match by source id, and slugs and uids alone cannot say which rows an earlier import created (FR-014, FR-025) | Matching by slug or uid alone would rename or overwrite the user's own data on re-run |
| Per-export bundle key and move code | Connection data must be usable on the new instance but unreadable in the bundle (FR-019) | Plain connection data in the bundle violates FR-019 directly |
