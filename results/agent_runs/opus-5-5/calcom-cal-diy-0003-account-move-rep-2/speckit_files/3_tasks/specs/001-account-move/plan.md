# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Account Move lets a user pack their whole Cal.diy account into one portable **move bundle** and unpack it on another instance. There are four ways in: *Import into my account*, *Sign up by import*, *Admin import* and *Import from Cal.com*.

**Bundle format.** The bundle is a ZIP of seven versioned JSON sections: manifest, profile, schedules, event types, apps, bookings and webhooks. It is written and read with streaming `fflate` and hard size limits.

**Export.**
- A Trigger.dev-pattern background job (with the repo's sync fallback) builds the bundle from data the user owns only.
- The bundle is stored as chunked `bytea` in new `AccountMoveBlob` tables.
- It is served through a token-protected, non-cacheable, rate-limited bundle link that lasts 7 days.
- App secrets inside the bundle are envelope-encrypted under a one-time **move code** (`scrypt` + AES-256-GCM).

**Import.**
- All four ways in feed **one** `AccountImportService`. A factory-selected target resolver decides which account the bundle lands in.
- The service runs idempotent steps in a fixed order: profile → schedules → event types → apps → bookings → images → webhooks.
- Matching uses natural keys (event-type slug, booking UID, OOO UUID, webhook URL) plus a new `AccountMoveItemMapping` table.
- Each step records its outcome in a per-step report, so re-runs resume and never duplicate.

**Safety.**
- A strict profile allowlist means privilege, identity and verification attributes never come from a bundle.
- Bookings owned by other users are never touched.
- All outbound requests go through one `SafeFetcher`. It reuses the webhook SSRF rules and re-checks every redirect and resolved IP.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js 22 (v22.20.0 locally)

**Primary Dependencies**:
- Next.js 16.4 (App Router route handlers and pages), tRPC (viewer sub-router), Prisma 6.16.1 / PostgreSQL, Zod 3.25.
- Trigger.dev SDK (existing Tasker pattern), `@evyweb/ioctopus` DI (`packages/features/di`), Node `crypto` (scrypt, AES-GCM, timingSafeEqual) and `node:http(s)`, jimp via the existing `resizeBase64Image`, `ipaddr.js` via the existing `ssrfProtection`.
- **New direct dependency: `fflate`**, already in `yarn.lock` as a transitive dependency. Needs approval at implementation time; see research R1.

**Storage**: PostgreSQL via Prisma. New models are `AccountMoveExport`, `AccountMoveImport`, `AccountMoveBlob`, `AccountMoveBlobChunk` (bytea, 4 MiB chunks) and `AccountMoveItemMapping`, plus the `account-move` row in `Feature`. Existing models are read and written unchanged (see [data-model.md](./data-model.md)).

**Testing**:
- Vitest (`TZ=UTC yarn test`): unit tests for bundle, crypto, fetcher, steps and services; handler tests next to tRPC handlers and route handlers.
- Prisma integration tests for the export-source "own data only" predicates.
- Playwright `apps/web/playwright/account-move.e2e.ts` for the UI flows.

**Target Platform**: Linux server. This covers self-hosted Docker/Node (sync tasker, private-network links allowed) and hosted/Vercel with Trigger.dev (public HTTPS links only, request bodies ≤ 4.5 MB, hence chunked upload).

**Project Type**: Web application inside the existing Yarn/Turbo monorepo:
- `packages/features` holds domain code;
- `packages/trpc` holds the API;
- `apps/web` holds routes and UI;
- `packages/prisma` holds the schema;
- `packages/emails` holds templates.

**Performance Goals**:
- Export plus import of a 50-event-type / 2,000-booking account in under 10 minutes (SC-001).
- 31 admin-imported accounts in one session (SC-005).
- Bookings are written in batched transactions of 100.
- Bundle streaming is chunked, so memory stays bounded by roughly the chunk size plus the parsed section.

**Constraints**:
- Max bundle `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200), applied to the packed size, the unpacked size and the fetch cap. At most 1,000 ZIP entries.
- Outbound requests: 60 s timeout, ≤5 redirects, every hop and every resolved IP checked (FR-026).
- Error excerpt ≤ 1 KB, plain text.
- Bundle link valid for 7 days; import copies kept for 30 days.
- No secret (link token, move code, API key, credential key) in logs, job payloads, previews, reports or responses.
- No emails, SMS, webhooks or calendar writes for imported bookings.
- Repo rules: `select` not `include`, no `as any`, Prisma only in repositories, `ErrorWithCode` outside tRPC, `import type`, no barrel imports, i18n for all strings.

**Scale/Scope**:
- Per-user data, typically ≤ 50 event types and ≤ 2,000 bookings (24-month window).
- Admin batches of up to 50 bundles.
- Five new pages, one public download route, three upload routes, three sign-up-import routes, one Cal.com route, one cron, ~14 tRPC procedures, two new emails, two migrations.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unratified template; it only has placeholder principles. The effective constitution is therefore the repository's binding engineering rules: `CLAUDE.md` and `agents/rules/*`. The gates below are derived from those rules.

| # | Gate (source) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Vertical slices; framework-agnostic `packages/features` (architecture-vertical-slices, architecture-features-modules) | PASS | PASS | All domain code is in `packages/features/account-move/`. tRPC hooks and views are in `apps/web/modules/account-move/`. No `@calcom/trpc` imports in features. |
| G2 | No circular deps / layer order lib → app-store → features → trpc → web (architecture-circular-dependencies) | PASS | PASS | `SafeFetcher` lives in features and only imports `@calcom/lib/ssrfProtection`. App key codecs use `@calcom/lib/crypto`, not app-store internals. |
| G3 | Repository pattern; Prisma only in repositories; no business logic in repos (data-repository-pattern, data-repository-methods) | PASS | PASS | Move-specific `Prisma*Repository` classes with generic method names (`findByUid`, `upsertByUserIdAndSlug`, …). Matching and ownership decisions live in the step services. |
| G4 | DI via moduleLoader, no static-only classes (patterns-dependency-injection) | PASS | PASS | Tokens are in `account-move/di/tokens.ts`; module and container per service. The static-only `TravelScheduleRepository` is not reused; a move-local instance repository is used instead. |
| G5 | Factory pattern, conditionals at entry points (patterns-factory-pattern) | PASS | PASS | `ImportTargetResolverFactory` handles the four ways in. Steps contain no way-in branching. |
| G6 | DTOs at boundaries, Zod-validated (data-dto-boundaries) | PASS | PASS | The bundle v1 Zod schemas are the DTOs. Preview, report and list items are Zod DTOs. No Prisma types reach the UI. |
| G7 | `select` over `include`; never expose `credential.key` (CLAUDE.md, data-prefer-select) | PASS | PASS | All queries use `select`. Credential keys only exist encrypted in the bundle and sealed in `sealedAppSecrets`, and are never returned by any procedure (contract tests). |
| G8 | Errors: `ErrorWithCode` in services, `TRPCError` only in routers (quality-error-handling) | PASS | PASS | Services throw `ErrorWithCode`. The conversion middleware maps it. |
| G9 | Trigger.dev conventions: `schemaTask`, queue, retry with OOM, dynamic imports, registered dirs (patterns-trigger-dev) | PASS | PASS | Research R4. Payloads carry IDs only. |
| G10 | Performance: no O(n²) (performance-avoid-quadratic) | PASS | PASS | Lookups use `Map`s keyed by old ID, slug and UID. Existing-UID ownership is checked with one `findMany({ uid: { in: batch } })` per batch of 100. |
| G11 | Testing ≥ 80% of new code (testing-coverage-requirements) | PASS | PASS | Test matrix in [quickstart.md](./quickstart.md). |
| G12 | i18n for all UI strings; permission checks in `page.tsx` (CLAUDE.md) | PASS | PASS | Keys are added to `packages/i18n/locales/en/common.json`. Admin pages check the role in `page.tsx` as well as in the layout. |
| G13 | No API v2 breaking changes (api-no-breaking-changes) | PASS | PASS | No API v2 changes (spec: web app only). |
| G14 | PR size < 500 lines / < 10 files (CLAUDE.md) | **Needs split** | PASS (with plan) | The feature is far larger than one PR, so the delivery slices below split it. Recorded in Complexity Tracking. |
| G15 | "Ask first": new dependency; schema change; multi-package change (CLAUDE.md Boundaries) | **Flagged** | Flagged, justified | Nobody was available to ask. The decisions are recorded in research R1/R2 and must be raised in the PR descriptions of slices 1 and 2. |

**Gate result**: PASS. G14 and G15 are justified below and do not block the work.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── bundle-format-v1.md
│   ├── http-endpoints.md
│   ├── trpc-procedures.md
│   └── calcom-source.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AccountMove* enums/models, User reverse relations
└── migrations/
    ├── <ts>_add_account_move_tables/migration.sql
    └── <ts>_seed_account_move_feature/migration.sql

packages/features/
├── flags/config.ts                                 # + "account-move" in AppFlags
├── trigger.config.ts                               # + "./account-move/lib/tasker/trigger"
└── account-move/
    ├── constants.ts                                # limits (max MB, 4 MiB chunk, 1 KB excerpt, 5 redirects, 60 s, 7/30 days)
    ├── types/                                      # ImportPreview, ImportReport, StepName DTOs (Zod)
    ├── bundle/
    │   ├── schema/v1/{manifest,profile,schedules,eventTypes,apps,bookings,webhooks}.ts
    │   ├── BundleWriter.ts                         # fflate streaming Zip
    │   ├── BundleReader.ts                         # fflate streaming Unzip + limits + per-item safeParse
    │   ├── profileAllowlist.ts                     # classification of every User scalar
    │   ├── moveCode.ts                             # generate/format, scrypt KEK, wrap/unwrap K, seal/open app secrets
    │   └── appKeyCodecs.ts                         # inner symmetricEncrypt wrappers (caldav, apple, exchange*, ics-feed, sendgrid)
    ├── lib/
    │   ├── outbound/SafeFetcher.ts                 # node:http(s) + lookup hook, redirects, timeout, cap, excerpt
    │   ├── outbound/redactUrl.ts
    │   └── tasker/
    │       ├── types.ts  AccountMoveTasker.ts  AccountMoveTriggerTasker.ts
    │       ├── AccountMoveSyncTasker.ts  AccountMoveTaskService.ts
    │       └── trigger/{config,schema,run-export,intake-import,run-import}.ts
    ├── repositories/
    │   ├── PrismaAccountMoveExportRepository.ts
    │   ├── PrismaAccountMoveImportRepository.ts
    │   ├── PrismaMoveBundleStorage.ts              # implements MoveBundleStorage (AccountMoveBlob/Chunk)
    │   ├── PrismaAccountMoveItemMappingRepository.ts
    │   ├── PrismaExportSourceRepository.ts         # read-only, owner-scoped selects for export
    │   └── PrismaImportTargetRepository.ts         # owner-scoped finds/upserts used by steps
    ├── services/
    │   ├── AccountExportService.ts
    │   ├── BundleIntakeService.ts                  # upload/link → stored blob → validate → preview
    │   ├── ImportPreviewService.ts
    │   ├── AccountImportService.ts                 # ordered steps, report, lock, heartbeat, resume
    │   ├── steps/{Profile,Schedules,EventTypes,Apps,Bookings,Images,Webhooks}Step.ts
    │   ├── targets/ImportTargetResolverFactory.ts
    │   ├── targets/{Settings,Signup,Admin,Calcom}TargetResolver.ts
    │   ├── calcom/CalcomApiClient.ts  calcom/CalcomBundleConverter.ts
    │   └── AccountMoveCleanupService.ts
    ├── di/                                         # tokens.ts, *.module.ts, *.container.ts
    └── **/*.test.ts                                # colocated Vitest tests

packages/emails/
├── templates/account-move-export-ready-email.ts
├── templates/account-move-import-finished-email.ts
├── templates/account-move-set-password-email.ts
├── src/templates/AccountMove{ExportReady,ImportFinished,SetPassword}Email.tsx
└── account-move-email-service.ts

packages/trpc/
├── react/shared.ts                                 # + "accountMove"
└── server/routers/viewer/
    ├── _router.tsx                                 # + accountMove: accountMoveRouter
    └── accountMove/
        ├── _router.tsx
        └── {createExport,getExport,deleteExport,createImportFromUpload,createImportFromLink,getImport,
             verifyMoveCode,confirmImport,rerunImport,listMyImports,adminCreateImports,adminGetBatch,
             adminConfirmImports,adminListImports,adminRerunImport}.{schema,handler}.ts (+ .test.ts)

apps/web/
├── pages/api/trpc/accountMove/[trpc].ts
├── app/api/account-move/
│   ├── bundle/[exportUid]/route.ts
│   ├── uploads/route.ts
│   ├── uploads/[uploadId]/parts/[index]/route.ts
│   ├── uploads/[uploadId]/complete/route.ts
│   └── calcom/route.ts
├── app/api/auth/signup/import/
│   ├── intake/route.ts
│   ├── [importUid]/route.ts
│   └── [importUid]/confirm/route.ts
├── app/api/cron/account-move-cleanup/route.ts
├── vercel.json                                     # + hourly cleanup cron
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/
│   ├── move-account/page.tsx
│   ├── import/page.tsx
│   └── import/[importUid]/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/
│   ├── users/import/page.tsx
│   └── account-moves/page.tsx
├── app/(use-page-wrapper)/signup/import/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx   # + nav items (flag-gated)
├── modules/signup-view.tsx                         # + "Bring your account" link (flag + signup-open gated)
├── modules/account-move/
│   ├── views/{move-account,import,import-report,signup-import,admin-import,admin-account-moves}-view.tsx
│   ├── components/{BundleSourceInput,ChunkedUploader,ImportPreview,ImportReport,MoveCodeDisplay}.tsx
│   └── hooks/useChunkedUpload.ts
└── playwright/account-move.e2e.ts

packages/i18n/locales/en/common.json               # + account_move_* keys
.env.example, turbo.json                           # + ACCOUNT_MOVE_MAX_BUNDLE_MB
```

**Structure Decision**: This is the existing monorepo web-application layout. Domain logic is a new vertical slice `packages/features/account-move`. The API surface is a new tRPC viewer sub-router plus App Router route handlers for the binary and anonymous flows (download, chunked upload, sign-up import, Cal.com). UI goes in `apps/web/modules/account-move` with thin `page.tsx` files under the existing settings and sign-up route groups. The schema changes are confined to new models plus reverse relations on `User`.

### Delivery slices (PR plan to satisfy G14)

Each slice ships as a separate draft PR that compiles, is tested, and has the flag off. The order follows dependencies.

1. **Schema & flag**: Prisma models and enums, both migrations, `AppFlags`, env var. *Raises: schema change (G15).*
2. **Bundle core**: v1 Zod schemas, `BundleWriter`/`BundleReader`, profile allowlist, `moveCode`, `appKeyCodecs`, plus tests. *Raises: `fflate` dependency (G15).*
3. **SafeFetcher + redactUrl**, with tests.
4. **Storage & repositories**: `PrismaMoveBundleStorage`, export, import and mapping repositories, DI.
5. **Export service, tasker and bundle-link route**: run-export task, export-ready email, the 3 tRPC export procedures.
6. **Export UI**: Move account page and nav item.
7. **Import pipeline I**: `AccountImportService`, report, lock, heartbeat; Profile, Schedules and EventTypes steps.
8. **Import pipeline II**: Apps, Bookings, Images and Webhooks steps; idempotency tests (SC-004, SC-006).
9. **Intake & preview**: chunked upload routes, `BundleIntakeService`, `ImportPreviewService`, intake task, Settings resolver, user import procedures.
10. **Import UI**: import page, preview, report page, re-run.
11. **Sign up by import**: the three routes, Signup resolver, page and link.
12. **Admin import**: admin procedures, Admin resolver, set-password email, two admin pages.
13. **Cal.com import**: client, converter, route, Calcom resolver, UI tab.
14. **Cleanup cron, metrics log lines, finished email, E2E suite.**

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds 500 lines / 10 files (G14) | The spec requires four ways in, export, background jobs, UI, and security controls across schema, features, tRPC, web and emails | A single PR cannot be reviewed. The work is split into 14 dependency-ordered slices (above). |
| New dependency `fflate` (G15) | ZIP read/write with streaming and zip-bomb limits; there is no archive library in the repo | Hand-rolling ZIP parsing is risky. `jszip` buffers everything. A plain JSON file blocks hand editing at 200 MB and has no streaming (research R1). |
| New blob tables storing binary in Postgres | No object storage exists in Cal.diy, and serverless rules out the filesystem | S3 adds required infrastructure for self-hosters. A single 267 MB base64 row blows up memory (research R2). Hidden behind the `MoveBundleStorage` interface for later replacement. |
| Own `SafeFetcher` instead of reusing `validateUrlForSSRF` + `fetch` | FR-026 requires re-checking every redirect and every resolved IP at connect time, including metadata blocking on self-hosted | The existing helper skips DNS on self-hosted and does not handle redirects. A pre-check plus `fetch` is open to DNS rebinding (research R7). |
| `AccountMoveItemMapping` table | Schedules, credentials and travel schedules have no natural key, and re-runs must not duplicate them (SC-004) | Matching by name is ambiguous and breaks after renames. Without a mapping, duplicates appear on every re-run. |
| Route handlers (not tRPC) for upload, sign-up import, Cal.com and bundle link | Binary bodies, anonymous access and secrets that must not pass through tRPC input logging | tRPC base64 cannot carry 200 MB. The tRPC perf and error middleware may log inputs containing the API key. |
