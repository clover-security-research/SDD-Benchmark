# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Account Move lets a user export their Cal.diy account on one instance as a **move bundle** (a versioned ZIP archive of JSON sections), share it as a file or as a 7-day sign-in-free **bundle link**, and import it on another instance through four ways in (Import into my account, Sign up by import, Admin import, Import from Cal.com). All four ways in share one import pipeline: **acquire → validate & analyse (preview) → confirm → run ordered, all-or-nothing steps → report**. Re-runs resume from the first incomplete step and are idempotent.

Technical approach (details in [research.md](./research.md)):

- A new vertical slice `packages/features/account-move/` with repositories (the only Prisma-aware code), services, a Zod-defined bundle format, a hardened outbound fetcher, and a Trigger.dev Tasker (`AccountMoveTasker`) with a synchronous fallback, wired via the existing `@evyweb/ioctopus` DI moduleLoader pattern.
- New Prisma models (`AccountExport`, `AccountExportDownload`, `AccountImport`, `AccountImportStep`, `AccountImportIdMap`, `AccountMoveFile`, `AccountMoveFileChunk`, `AccountMoveTrustedSource`) plus a seeded `account-move` feature flag. Bundles are stored in Postgres in 4 MB chunks, so no new storage infrastructure is needed.
- Untrusted-input handling at every boundary. Bundles are parsed with strict Zod schemas, and a profile **allowlist** is applied (D1). Booking updates require ownership (D4). App secrets are wrapped with a per-export **move code** using scrypt and AES-256-GCM (D7). Outbound fetches use DNS-pinned requests that re-check every redirect hop, and private networks are allowed only for admin-listed trusted sources (D5). Body excerpts are limited (D6), and tokens are masked (D9).
- Secrets never enter task payloads or logs. The `Tasker.dispatch` base class logs its arguments, so every task payload carries only IDs. Move codes are consumed synchronously at confirm time, and Cal.com API keys are consumed synchronously in the request that converts Cal.com data into a bundle.
- UI: new settings page *Settings → My account → Account move* (export plus import into my account, from bundle or Cal.com), an import report page, a sign-up entry point, and admin pages *Admin → Users → Import accounts* and *Admin → Account moves* (including the trusted move sources list). Server interactions use tRPC, plus App Router route handlers for streaming uploads and downloads and for anonymous sign-up.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict) on Node.js 22 (repo runtime v22.20.0)

**Primary Dependencies**: Next.js 16 (App Router, `apps/web`), tRPC 11 (`packages/trpc`), Prisma 6.16 (PostgreSQL), Zod 3.25, `@trigger.dev/sdk` 4.5 (Tasker pattern in `packages/lib/tasker/Tasker.ts`), `@evyweb/ioctopus` DI (`packages/features/di`), `ipaddr.js` (already used by `packages/lib/ssrfProtection.ts`), Node `crypto` (scrypt, AES-256-GCM, `timingSafeEqual`), Node `http`/`https` (DNS-pinned fetch), `next-i18next`. **New direct dependency**: `fflate` (already present transitively in `yarn.lock`) for streaming ZIP read/write with per-entry size control. See research R2.

**Storage**: PostgreSQL via Prisma. Bundle bytes are stored in `AccountMoveFile`/`AccountMoveFileChunk` (`bytea`, 4 MB chunks). Images are re-hosted through the existing `Avatar` table (`/api/avatar/{objectKey}.png`). Credential keys are stored as the instance already stores them (`Credential.key`).

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), including bundle parser fuzz/adversarial cases and the fetcher with a local test HTTP server. Vitest integration tests (`*.integration-test.ts`) against a real DB for repositories and the import pipeline. Playwright E2E (`apps/web/playwright/account-move.e2e.ts`) for export → import → attendee links, gated by the `ready-for-e2e` label.

**Target Platform**: Self-hosted Cal.diy instances (Linux, Docker/Kubernetes/VM) running `apps/web`. Background work runs on Trigger.dev when `ENABLE_ASYNC_TASKER` is configured and otherwise falls back to the in-process sync tasker.

**Project Type**: Web application inside a Yarn/Turbo monorepo (Next.js web app plus shared packages).

**Performance Goals**: Export plus import of ~50 event types and ~2,000 bookings in < 10 min end to end (SC-001). The import worker targets < 2 min for that size. Each step is a single DB transaction with batched `createMany`/`updateMany` writes and no O(n²) matching, using `Map` lookups by slug, uid and source id. 31+ bundles per admin import action (SC-006) are processed as independent tasks with bounded concurrency.

**Constraints**:
- Bundle ≤ 200 MB (configurable `ACCOUNT_MOVE_MAX_BUNDLE_BYTES`). Expanded size ≤ 4× the cap with ≤ 10,000 entries, and each JSON section ≤ 100 MB expanded.
- Outbound fetches: ≤ 5 redirects, 60 s per request, DNS pinned, with trusted-source rules (FR-031–FR-034).
- Bundle link: 7-day validity and 256-bit tokens that are stored hashed and compared in constant time.
- Retention: uploads, sources and import working data are kept for 30 days.
- No secrets (move code, Cal.com key, bundle token, credential keys) may appear in logs, task payloads or reports.
- Feature-flag gated (`account-move`).

**Scale/Scope**: Per-user data (tens of event types, thousands of bookings). 8 new tables, 1 feature flag, ~4 tRPC sub-routers, ~6 route handlers, ~6 UI views and ~120 new i18n keys. Delivered as a sequence of small PRs (see Complexity Tracking).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholder principles only. In its place, the gates below come from the repository's binding engineering rules (`CLAUDE.md` and `agents/rules/*`). This substitution is recorded in research R0.

| # | Gate (source) | Pre-design | Post-design | How the design complies |
|---|---------------|-----------|-------------|-------------------------|
| G1 | Vertical slices: domain code in `packages/features/<domain>` (architecture-vertical-slices) | PASS | PASS | All domain logic lives in `packages/features/account-move/`. Web-only hooks and views go in `apps/web/modules/account-move/`. |
| G2 | No circular deps (`lib` → `app-store` → `features` → `trpc` → `web`) (architecture-circular-dependencies) | PASS | PASS | `features/account-move` imports only `@calcom/lib`, `@calcom/prisma`, `@calcom/emails`, `@calcom/app-store` (app metadata) and `@calcom/features/*`. It never imports `@calcom/trpc` or `apps/web`. The only `packages/lib` change is one new export in `ssrfProtection.ts`. |
| G3 | Prisma only in repositories; `select`, not `include`; no `credential.key` exposure (data-repository-pattern, data-prefer-select, CLAUDE.md) | PASS | PASS | 7 repositories own every Prisma call and use explicit `select`. `credential.key` is read only by `AccountMoveExportRepository.findCredentialsForExport` inside the export task and is wrapped immediately with the move code. It is never returned over tRPC or HTTP. |
| G4 | DTOs at boundaries, Zod-validated (data-dto-boundaries) | PASS | PASS | Bundle sections are Zod schemas (`contracts/bundle-format.md`). tRPC outputs are DTOs in `packages/lib/dto/accountMove/` (string-literal unions, no Prisma enums). |
| G5 | No business logic in repositories; DI via moduleLoader; no static-method repos (data-repository-methods, patterns-dependency-injection) | PASS | PASS | Services take repositories through constructor deps. Tokens, modules and containers live in `account-move/di/`, and repository method names follow the conventions (`findByUid`, `findByOwnerIdIncludeChunks`, …). |
| G6 | Factory over scattered conditionals (patterns-factory-pattern) | PASS | PASS | `ImportTargetResolverFactory` picks the target strategy per way in (self, new sign-up, new admin-created). `BundleSourceFactory` picks upload, pull link or Cal.com. Step services contain no `wayIn` conditionals. |
| G7 | Errors: `ErrorWithCode` in features, `TRPCError` only in routers (quality-error-handling) | PASS | PASS | New `ErrorCode` entries (see contracts) are thrown from services and converted by `errorConversionMiddleware`. |
| G8 | Trigger.dev tasks via `schemaTask`, explicit queue/retry/OOM config, dynamic imports (patterns-trigger-dev) | PASS | PASS | `account-move/lib/tasker/trigger/{config,schema,build-export,analyze-import,run-import}.ts` plus the `cleanup` scheduled task. Payloads are ID-only. |
| G9 | Performance: no O(n²), Day.js avoided in loops (performance-*) | PASS | PASS | Matching uses `Map`/`Set`. Date math in steps uses native `Date`. Bookings are written in batches of 500 inside the step transaction. |
| G10 | Security: never expose secrets; untrusted input; SSRF protections (CLAUDE.md "Don't", spec D1–D9) | PASS | PASS | See research R5–R9 and the threat checklist in `data-model.md` §Validation. |
| G11 | i18n for all UI strings; permission checks in `page.tsx`, never `layout.tsx` | PASS | PASS | New keys are added to `packages/i18n/locales/en/common.json`. The admin pages check `role === "ADMIN"` in `page.tsx`, and every tRPC admin procedure uses `authedAdminProcedure`. |
| G12 | API stability: no breaking changes to API v1/v2 | PASS | PASS | No API v1/v2 changes (export/import over API v2 is out of scope). Additions to tRPC are additive. |
| G13 | Small PRs (< 500 lines, < 10 code files) | **VIOLATION (justified)** | **VIOLATION (justified)** | The whole feature is far larger than one PR. It is delivered as the ordered PR sequence in Complexity Tracking, where each PR respects the limit. |
| G14 | 80%+ coverage for new code (testing-coverage-requirements) | PASS | PASS | Each PR ships its own unit and integration tests (see quickstart). |
| G15 | "Ask first" items: schema changes, new dependencies, multi-package changes | NOTED | NOTED | Nobody was available, so these decisions were made and recorded: the schema (data-model.md), `fflate` (R2) and multi-package touchpoints (Project Structure). Reviewers must sign off on PR 1 (schema) and PR 2 (dependency). |

**Result**: Gates pass. The only violation, G13, is justified below.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── bundle-format.md     # Move bundle v1 (archive layout + section schemas + crypto envelope)
│   ├── http-routes.md       # App Router route handlers (upload, download, bundle link, sign-up)
│   ├── trpc-router.md       # viewer.accountMove.* and viewer.admin.accountMoves.* procedures
│   └── tasks-and-events.md  # Background tasks, emails, metrics/log events, error codes
├── checklists/
│   └── requirements.md  # Spec quality checklist (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AccountExport, AccountExportDownload, AccountImport,
│                                                   #   AccountImportStep, AccountImportIdMap, AccountMoveFile,
│                                                   #   AccountMoveFileChunk, AccountMoveTrustedSource, enums
└── migrations/
    ├── 2027XXXXXXXXXX_add_account_move/            # tables + enums
    └── 2027XXXXXXXXXX_seed_account_move_feature/   # INSERT "Feature" ('account-move', false, 'OPERATIONAL', …)

packages/lib/
├── ssrfProtection.ts                               # export isCloudMetadataAddress()/isCloudMetadataEndpoint (no behaviour change)
├── errorCodes.ts                                   # + AccountMove* error codes
└── dto/accountMove/                                # AccountExportDto, AccountImportDto, ImportPreviewDto,
                                                    # ImportReportDto, TrustedMoveSourceDto (string-literal unions)

packages/features/flags/config.ts                   # + "account-move": boolean

packages/features/account-move/
├── bundle/
│   ├── schema/                                     # Zod: manifest, profile, schedules, eventTypes, apps, bookings, webhooks
│   ├── profileAllowlist.ts                         # D1 allowlist (export pick + import apply)
│   ├── BundleWriter.ts                             # streaming ZIP (fflate) → AccountMoveFile chunks
│   ├── BundleReader.ts                             # bounded, path-safe ZIP reading + section parsing
│   └── moveCode.ts                                 # generate/format move code; scrypt + AES-256-GCM wrap/unwrap
├── fetch/
│   ├── MoveFetchService.ts                         # DNS-pinned http(s) GET, redirect re-check, caps, timeout
│   ├── destinationPolicy.ts                        # public / trusted-private / blocked decision (FR-031)
│   └── fetchDiagnostics.ts                         # status, content-type, classification, guarded 1 KB excerpt
├── repositories/
│   ├── AccountExportRepository.ts
│   ├── AccountImportRepository.ts                  # imports, steps, id-map
│   ├── AccountMoveFileRepository.ts                # chunked blob store
│   ├── AccountMoveTrustedSourceRepository.ts
│   ├── AccountMoveExportReadRepository.ts          # reads the owner's portable data (select-only)
│   ├── AccountMoveImportWriteRepository.ts         # step writes (transactional, ownership-scoped)
│   └── AccountMoveUserRepository.ts                # create user for sign-up/admin; username availability
├── services/
│   ├── AccountExportService.ts                     # create/replace/delete/build, move code, link issuance
│   ├── BundleLinkService.ts                        # token verify (timing-safe), download logging
│   ├── AccountImportService.ts                     # create draft, analyse, preview, confirm, re-run, concurrency
│   ├── ImportPreviewService.ts                     # diff bundle vs target → ImportPreviewDto
│   ├── ImportRunner.ts                             # ordered step execution + resume
│   ├── steps/                                      # ProfileStep, SchedulesStep, EventTypesStep, AppsStep,
│   │                                               # BookingsStep, ImagesStep, WebhooksStep (each all-or-nothing)
│   ├── targets/ImportTargetResolverFactory.ts      # SelfTarget, SignupTarget, AdminCreatedTarget
│   ├── sources/BundleSourceFactory.ts              # UploadSource, PullLinkSource, CalComSource
│   ├── calcom/CalComClient.ts                      # v2 API reader (key in memory only)
│   ├── calcom/CalComBundleConverter.ts             # Cal.com DTOs → bundle v1 (no apps section)
│   ├── SignupByImportService.ts
│   ├── AdminImportService.ts
│   └── AccountMoveRetentionService.ts              # 7-day export / 30-day import data purge
├── lib/tasker/                                     # AccountMoveTasker, *TriggerTasker, *SyncTasker, *TaskService, types
│   └── trigger/{config,schema,build-export,analyze-import,run-import,cleanup}.ts
├── emails/                                         # ExportReadyEmail, ExportFailedEmail, ImportFinishedEmail (via @calcom/emails)
└── di/                                             # tokens.ts, *.module.ts, *.container.ts
    (tests alongside: *.test.ts, *.integration-test.ts)

packages/features/di/tokens.ts                      # spread ACCOUNT_MOVE_DI_TOKENS

packages/emails/
├── templates/account-export-ready-email.ts         # + failed / import-finished variants
└── src/templates/AccountExport*Email.tsx

packages/trpc/server/routers/viewer/
├── accountMove/_router.ts                          # export.*, import.*, calcom.*, reports
│   └── *.handler.ts / *.schema.ts
├── admin/accountMoves/_router.ts                   # list, get, rerun, adminImport.*, trustedSources.*
└── _router.tsx / admin/_router.ts                  # mount sub-routers

apps/web/app/api/account-move/
├── bundle/[exportUid]/[token]/route.ts             # public bundle-link download (GET)
├── exports/[exportUid]/download/route.ts           # owner download (GET, session)
├── uploads/route.ts                                # streaming upload → AccountMoveFile (POST, session; admin batch)
├── signup/preview/route.ts                         # anonymous: upload/link → staged import + preview (POST)
├── signup/confirm/route.ts                         # anonymous: password + preview token → create + run (POST)
└── calcom/route.ts                                 # session: Cal.com API key → bundle → draft import (POST; key never stored)
apps/web/app/api/cron/account-move-cleanup/route.ts # retention for internal-cron deployments

apps/web/app/(use-page-wrapper)/
├── settings/(settings-layout)/my-account/account-move/page.tsx          # export + import entry
├── settings/(settings-layout)/my-account/account-move/imports/[uid]/page.tsx  # preview / report / re-run
├── settings/(admin-layout)/admin/users/import/page.tsx                 # Admin import (ADMIN check in page.tsx)
├── settings/(admin-layout)/admin/account-moves/page.tsx                # list + trusted sources
└── settings/(admin-layout)/admin/account-moves/[uid]/page.tsx          # report + re-run
apps/web/app/(use-page-wrapper)/signup/import/page.tsx                  # "Moving from another Cal.diy or Cal.com?" entry (linked from signup)

apps/web/modules/account-move/
├── views/ (account-move-view, import-preview-view, import-report-view, signup-import-view,
│           admin-import-view, admin-account-moves-view)
├── components/ (MoveCodePanel, BundleLinkCopy, DownloadHistory, PreviewTable, StepReport,
│               DiagnosticsPanel (plain-text <pre>), TrustedSourcesTable)
└── hooks/ (useImportPolling, useChunkedUpload)

packages/i18n/locales/en/common.json                # + account_move_* keys

apps/web/playwright/account-move.e2e.ts             # export → import → attendee links; re-run; admin import
```

**Structure Decision**: This is a monorepo web application. Business logic lives in a new vertical slice, `packages/features/account-move`, following the existing calendars and webhooks taskers and the DI pattern. The tRPC transport goes in `packages/trpc/server/routers/viewer/accountMove` and `…/admin/accountMoves`. Binary and anonymous endpoints use Next.js App Router route handlers under `apps/web/app/api/account-move`, because tRPC is unsuited to 200 MB streaming bodies and session-less downloads. Web-only views and hooks go in `apps/web/modules/account-move`. Schema changes are confined to `packages/prisma`. API v2 is untouched (out of scope).

## Phase 0 / Phase 1 Outputs

- [research.md](./research.md): R0–R16 decisions (constitution substitute, archive library, storage, crypto, fetch hardening, secret handling, idempotency, side-effect suppression, sign-up/admin flows, Cal.com mapping, observability, PR slicing).
- [data-model.md](./data-model.md): new tables, enums, state machines, validation rules and threat checklist.
- [contracts/bundle-format.md](./contracts/bundle-format.md): move bundle v1.
- [contracts/http-routes.md](./contracts/http-routes.md): route handlers.
- [contracts/trpc-router.md](./contracts/trpc-router.md): tRPC procedures.
- [contracts/tasks-and-events.md](./contracts/tasks-and-events.md): tasks, emails, metrics and error codes.
- [quickstart.md](./quickstart.md): runnable validation scenarios mapped to user stories and success criteria.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G13: total feature size far exceeds 500 lines / 10 files | The spec covers 7 user stories, 41 FRs and 4 ways in, with security-critical parsing, crypto and fetch code. | A single "Account Move" PR would be unreviewable, especially the security-sensitive parts. Instead the work ships as an ordered sequence of PRs, each < 500 lines and < 10 code files and each behind the `account-move` flag. **PR 1**: schema, migrations, flag seed and DTOs. **PR 2**: bundle format, `moveCode` and reader/writer, adding `fflate`. **PR 3**: `MoveFetchService` and destination policy. **PR 4**: export repositories, service and task. **PR 5**: bundle-link and owner download routes plus the export UI. **PR 6**: import draft, analyse and preview. **PR 7**: import steps (profile, schedules, event types). **PR 8**: apps step and move code at confirm. **PR 9**: bookings, images and webhooks steps. **PR 10**: report and re-run UI. **PR 11**: sign-up by import. **PR 12**: admin import. **PR 13**: admin Account moves page and trusted sources. **PR 14**: Cal.com import. **PR 15**: retention cron, metrics and E2E. |
| New Prisma tables (8) | State has to persist across background tasks and re-runs, so exports, imports, per-step outcomes, id maps, blobs and the trusted list are all stored. | Storing state as JSON blobs on `User.metadata` or in the existing `Task` table would mix untrusted data into core records, give up idempotent lookups (unique indexes) and make the 30-day purge unreliable. |
| Blob storage in Postgres | The repo has no object storage abstraction. Self-hosted instances already depend only on Postgres, as avatars do. | Adding S3 or filesystem storage would add a new infrastructure dependency for self-hosters and break on multi-replica Kubernetes without shared volumes. Chunking keeps rows at 4 MB and lets reads and writes stream. |
