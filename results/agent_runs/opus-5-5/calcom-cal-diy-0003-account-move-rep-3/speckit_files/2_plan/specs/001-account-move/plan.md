# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Account Move lets a user pack their own Cal.diy account into a single portable file (a `.calmove` ZIP of JSON sections) on the instance they are leaving. They then unpack it on another instance through one shared import pipeline, with four ways in: *Import into my account*, *Sign up by import*, *Admin import* and *Import from Cal.com*.

Technical approach, grounded in existing infrastructure:

- **New vertical slice** `packages/features/account-move/`, containing:
  - Zod bundle schemas and a streaming ZIP reader/writer (`fflate`)
  - repositories and services, wired through the existing `@evyweb/ioctopus` DI
  - a `safeFetch` outbound client built on `packages/lib/ssrfProtection.ts`
  - Tasker handlers
- **Background work** runs on the existing internal **Tasker** (`Task` table) with new task types `accountMoveExport`, `accountMoveImport` and `accountMoveCleanup`. Cleanups are scheduled at expiry, and expiry is also checked lazily on every access.
- **Storage**: export files and retained uploads are stored **encrypted and chunked in Postgres** (`AccountMoveBlob*`), because the repo has no object storage and many deployments are multi-node or ephemeral.
- **Secrets**:
  - Bundle-link tokens are 256-bit and stored only as SHA-256 hashes. Failed lookups get a uniform 404 and are rate-limited.
  - App connection details in the bundle are encrypted under an scrypt-derived key from a one-time **apps passphrase**. The `apps.json` ciphertext is built synchronously in the create-export mutation, so no passphrase-derived material is ever stored.
  - On import, credentials are re-protected with the instance's own `CREDENTIALS` keyring through `buildCredentialCreateData`.
- **Import pipeline**: steps run in a fixed order: profile → schedules → event types → apps → bookings → images → webhooks.
  - Each step is atomic and idempotent, using natural keys plus an `AccountMoveIdMap`.
  - Bookings keep their `uid` and are written straight through a repository, with no notification or calendar side effects. They never update another user's booking.
  - Imports are resumable through a per-step report, and a DB-level run lock allows one import per account at a time.
- **UI**:
  - App Router settings pages, with permission checks in `page.tsx` and views in `apps/web/modules/account-move/`.
  - tRPC routers in `packages/trpc/server/routers/viewer/accountMove/` and `viewer/admin/accountMove/`.
  - Two Route Handlers for binary streaming: the upload, and the unauthenticated bundle link.
  - One additive optional field on `POST /api/auth/signup`.
- **Gating**: everything sits behind the `account-move` global feature flag, seeded off by migration.

## Technical Context

**Language/Version**: TypeScript 5.x (strict), Node.js ≥ 18 (repo engines), React 18 / Next.js App Router (`apps/web`)

**Primary Dependencies**: Next.js, tRPC, Prisma (PostgreSQL), Zod, NextAuth, `@evyweb/ioctopus` DI, the internal Tasker (`packages/features/tasker`), `ipaddr.js` and `node:dns` (via `packages/lib/ssrfProtection.ts`), `undici` (Node fetch with a custom connect lookup), `sharp` (already in `packages/lib`), `node:crypto` (scrypt, AES-256-GCM, HKDF), **`fflate@^0.8.2`** (new *direct* dependency of `@calcom/features`; already in `yarn.lock` transitively; research R3)

**Storage**: PostgreSQL via Prisma. New models: `AccountExport`, `AccountExportDownload`, `AccountMoveBlob`, `AccountMoveBlobChunk`, `AccountImport`, `AccountMoveIdMap`, plus five enums, and a feature-flag seed row (data-model.md). Images are stored in the existing `Avatar` table.

**Testing**: Vitest unit tests (`TZ=UTC yarn vitest run …`), integration tests against a test DB (`*.integration-test.ts`, as in existing repositories), Playwright E2E for the Move account, Import and Sign-up paths (run only with the `ready-for-e2e` label)

**Target Platform**: Linux server, self-hosted Cal.diy (primary) and hosted Cal.diy (`IS_SELF_HOSTED` = false). Modern browsers for the UI.

**Project Type**: Web application inside a Yarn/Turbo monorepo (`apps/web` + `packages/*`)

**Performance Goals**: For a typical account (≤ 50 event types, ≤ 5,000 bookings, ≤ 10 apps): 95% of exports are ready in ≤ 1 min (SC-002), and export plus import end to end takes < 10 min (SC-001). Admin import must handle 30 bundles in one submission (SC-007). No O(n²) work: lookups go through `Map`/`Set`, bookings are processed in batches of 200 to 500 with cursor pagination, and existing uids are found with one `IN` query per batch.

**Constraints**:
- bundle ≤ 200 MB by default (`ACCOUNT_MOVE_MAX_BUNDLE_MB`)
- per-entry decompressed size ≤ 64 MB, 16 entries maximum
- outbound requests: 60 s timeout, 5 redirects maximum, address re-checked on every hop (FR-031)
- memory is bounded by streaming: 4 MB blob chunks, streamed JSON array parsing for bookings
- link and token validity 7 days; upload retention 30 days; sign-up staging 1 h
- no emails, SMS, webhooks, workflows or calendar writes during import

**Scale/Scope**: 7 user stories, 52 FRs. 14 stacked PRs (research R20). It touches `packages/prisma`, `packages/features`, `packages/trpc`, `packages/emails`, `packages/i18n` and `apps/web`.

All Technical Context unknowns are resolved in [research.md](./research.md) (R1–R20). No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; it contains no ratified principles. Following the user instruction to decide and record, the **binding gates are taken from the repository's checked-in engineering rules**: `CLAUDE.md` and `agents/rules/*`. These act as the de facto constitution.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Vertical slices; `packages/features` contains no tRPC or web imports (`architecture-vertical-slices`, `architecture-features-modules`, `architecture-circular-dependencies`) | PASS | PASS | All domain code is in `packages/features/account-move`. tRPC only in `packages/trpc`, hooks and views in `apps/web/modules/account-move`. `packages/lib` gains no feature imports |
| G2 | Prisma only in repositories; `select` not `include`; never expose `credential.key` (`data-repository-pattern`, `data-prefer-select-over-include`, CLAUDE.md) | PASS | PASS | Repositories: `AccountExportRepository`, `AccountImportRepository`, `AccountMoveBlobRepository`, `AccountMoveIdMapRepository`, `AccountMoveBookingRepository`, plus new methods on existing Credential/Webhook/Schedule/EventType repositories. The credential key is read only inside `AppsSectionExporter` and written only via `buildCredentialCreateData`. DTOs exclude it (contracts) |
| G3 | DTOs at boundaries; Zod validation; ORM-agnostic enums (`data-dto-boundaries`) | PASS | PASS | Bundle schemas, `ImportReport`, `ImportPreview` and `ExportDto` are Zod-validated string-literal unions. tRPC returns DTOs only |
| G4 | DI via moduleLoader; no static-only services; no manual instantiation (`patterns-dependency-injection`) | PASS | PASS | `packages/features/account-move/di/{tokens.ts, *.module.ts, *.container.ts}`. Tokens are registered in `packages/features/di/tokens.ts` |
| G5 | Conditionals at entry points (`patterns-factory-pattern`) | PASS | PASS | The way in only selects a `TargetAccountResolver` (Settings, Signup, Admin, CalcomConverter → Settings). `AccountImportService` itself has no way-in branches (FR-019) |
| G6 | Errors: `ErrorWithCode` in services, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS | Contracts list the codes |
| G7 | No O(n²); Day.js avoided in hot paths (`performance-*`) | PASS | PASS | Batch upserts with `Map` lookups; `Date` and `date-fns` for windows and expiry |
| G8 | API stability — no breaking changes (`api-no-breaking-changes`) | PASS | PASS | API v1 and v2 are untouched. `POST /api/auth/signup` gains an **optional** field only. The bundle format is versioned (`formatVersion: 1`) |
| G9 | i18n for all UI strings; permission checks in `page.tsx` (CLAUDE.md) | PASS | PASS | `contracts/ui-routes.md` |
| G10 | Tests: ~80% coverage of new code; `TZ=UTC` (`testing-coverage-requirements`) | PASS | PASS | Unit-test matrix in `quickstart.md` §1. Integration tests for repositories. E2E for US1, US2 and US4 |
| G11 | PR size < 500 lines and < 10 code files; draft PRs; conventional commits (CLAUDE.md) | **PASS with plan** | PASS with plan | The feature is far larger than one PR, so it is delivered as 14 dependency-ordered, flag-gated PRs (research R20) |
| G12 | "Ask first" items: new dependency, schema change, multi-package change (CLAUDE.md Boundaries) | **Decided without asking** | same | Nobody was available (user instruction). Decisions are recorded in Complexity Tracking. Each is the smallest option that satisfies the spec |
| G13 | Security: no secrets in responses or logs; SSRF rules (CLAUDE.md, `SECURITY.md`) | PASS | PASS | FR-015/016/031/047/050 are mapped to concrete mechanisms in research R5, R6, R10, R16 and data-model §2.2 |

**Result**: No unjustified violation. G11 and G12 are justified below. Re-checked after Phase 1 design: unchanged.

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
│   ├── http-routes.md
│   ├── trpc-account-move.md
│   └── ui-routes.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AccountExport, AccountExportDownload, AccountMoveBlob,
│                                                   #   AccountMoveBlobChunk, AccountImport, AccountMoveIdMap, enums
└── migrations/<ts>_add_account_move/migration.sql  # tables + INSERT Feature 'account-move' (enabled=false)

packages/features/flags/config.ts                   # + "account-move": boolean
packages/lib/constants.ts                           # + ACCOUNT_MOVE_MAX_BUNDLE_BYTES (env ACCOUNT_MOVE_MAX_BUNDLE_MB, default 200)

packages/features/account-move/
├── bundle/
│   ├── schemas/{manifest,profile,schedules,eventTypes,apps,bookings,webhooks}.ts   # Zod = contract
│   ├── BundleReader.ts            # streaming unzip, entry allow-list, size/entry caps, per-section validation
│   ├── BundleWriter.ts            # streaming zip into blob writer
│   └── privilegedFields.ts        # list reported as ignoredFields
├── lib/
│   ├── appsPassphrase.ts          # generate, scrypt KDF, AES-GCM seal/open
│   ├── bundleLinkToken.ts         # generate, hash, constant-time verify, redact
│   ├── blobCrypto.ts              # data-key wrap (HKDF of CALENDSO_ENCRYPTION_KEY), chunk AES-GCM
│   ├── safeFetch.ts               # FR-031 policies, pinned-IP connect, per-hop checks, caps, excerpt
│   ├── imageRehost.ts             # magic-byte sniff + sharp decode → existing avatar storage
│   └── calcom/{CalcomApiClient.ts, CalcomBundleConverter.ts}
├── repositories/
│   ├── AccountExportRepository.ts
│   ├── AccountImportRepository.ts
│   ├── AccountMoveBlobRepository.ts
│   ├── AccountMoveIdMapRepository.ts
│   └── AccountMoveBookingRepository.ts
├── services/
│   ├── AccountExportService.ts            # create/replace/delete, link verify, download log
│   ├── export/{Profile,Schedules,EventTypes,Apps,Bookings,Webhooks}SectionExporter.ts
│   ├── AccountImportService.ts            # stage → preview → confirm → run (shared by all ways in)
│   ├── ImportPreviewService.ts
│   ├── ImportReportBuilder.ts             # secret-free by construction
│   ├── import/{Profile,Schedules,EventTypes,Apps,Bookings,Images,Webhooks}StepImporter.ts
│   ├── targets/{Settings,Signup,Admin}TargetAccountResolver.ts
│   ├── AccountMoveSignupService.ts
│   └── AdminAccountImportService.ts
├── tasks/{accountMoveExport,accountMoveImport,accountMoveCleanup}.ts   # tasker handlers + Zod payloads
├── di/{tokens.ts, *.module.ts, *.container.ts}
└── __tests__/ …                                                         # unit + integration

packages/features/tasker/{tasker.ts, tasks/index.ts}  # + 3 task types
packages/features/credentials/repositories/CredentialRepository.ts      # + createForUser / findPersonalByUserIdForExport
packages/features/selectedCalendar/repositories/SelectedCalendarRepository.ts  # + upsertMany for user
packages/features/webhooks/lib/repository/WebhookRepository.ts         # + upsertDisabledForUser / findPersonalByUserId
packages/features/auth/lib/sendPasswordResetForUser.ts                  # extracted from admin/sendPasswordReset.handler.ts (reused)

packages/trpc/server/routers/viewer/accountMove/
├── _router.ts
├── export/{get,create,delete}.{schema,handler}.ts
├── import/{stage,confirm,get,list,rerun}.{schema,handler}.ts
├── calcom/convert.{schema,handler}.ts
└── public/{signupAvailability,stageSignupFromLink,getStagedSignup}.{schema,handler}.ts
packages/trpc/server/routers/viewer/admin/accountMove/{_router,stage,confirm,list,get,rerun}.*
packages/trpc/server/routers/viewer/_router.tsx      # + accountMove
packages/trpc/server/routers/viewer/admin/_router.ts # + accountMove

packages/emails/templates/account-export-ready-email.ts (+ src/templates/AccountExportReadyEmail.tsx)
packages/i18n/locales/en/common.json                 # + account_move_* keys

apps/web/app/api/account-move/
├── bundle/[exportUid]/[token]/route.ts               # unauthenticated bundle link
├── exports/current/download/route.ts
└── uploads/route.ts
apps/web/app/api/auth/signup/handlers/{selfHostedHandler,calcomSignupHandler}.ts  # optional staging token
apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx
apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx
apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/[importId]/page.tsx
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx
apps/web/modules/account-move/
├── views/{move-account-view,import-view,import-report-view,admin-import-view,admin-account-moves-view}.tsx
├── components/{BundleSourcePicker,ImportPreviewTable,ImportReportSteps,OneTimeSecretPanel,SignupBundleStep}.tsx
└── hooks/useBundleUpload.ts
apps/web/modules/signup-view.tsx                     # + "Bring your account" entry
apps/web/playwright/account-move.e2e.ts
.env.example                                          # + ACCOUNT_MOVE_MAX_BUNDLE_MB
```

**Structure Decision**: Use the existing monorepo layout: a new vertical slice in `packages/features/account-move`, thin tRPC handlers, App Router pages with views under `apps/web/modules`, and the schema in `packages/prisma`. No new package or app is created. API v2 (`apps/api/v2`) is untouched because public endpoints are out of scope.

## Delivery Plan (PR slicing, research R20)

Each PR is a draft, uses conventional commits, stays under 500 lines and 10 code files, and is inert behind the flag until US entry points land.

| # | PR | Covers |
|---|---|---|
| 1 | `feat(account-move): schema, migration and feature flag` | data-model §1, FR-001/002 |
| 2 | `feat(account-move): bundle v1 schemas and streaming reader/writer` | contracts/bundle-format-v1, FR-006/007/021 |
| 3 | `feat(account-move): crypto helpers (link token, passphrase, blob)` | FR-015/016/034 |
| 4 | `feat(account-move): safeFetch with per-hop address policy` | FR-031 |
| 5 | `feat(account-move): export service, task and bundle-link route` | US1 backend, FR-003–FR-018, FR-052 |
| 6 | `feat(account-move): Move account page and ready email` | US1 UI, FR-005 |
| 7 | `feat(account-move): import staging, preview, profile/schedules/event types` | US2, FR-019–FR-024 |
| 8 | `feat(account-move): apps import with passphrase` | US3, FR-027 |
| 9 | `feat(account-move): bookings and webhooks import` | US2, FR-025/026/028/030 |
| 10 | `feat(account-move): image re-hosting` | FR-029 |
| 11 | `feat(account-move): import UI, report and re-run` | US2 UI, FR-032/049 |
| 12 | `feat(account-move): sign up by import` | US4, FR-035–FR-039 |
| 13 | `feat(account-move): admin import and Account moves list` | US5, US7, FR-040–FR-044 |
| 14 | `feat(account-move): import from Cal.com` | US6, FR-045–FR-048 |

Milestones from the spec: PRs 1–11 → 2027-01-25 (export plus import), 12–13 → 2027-02-08, 14 → 2027-02-15, beta 2027-02-22. A v6.5 follow-up migration flips the default flag state (research R12).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds the PR size limits (G11) | 52 FRs across export, four import paths, admin and converter | It cannot be delivered as one PR. Splitting into 14 dependency-ordered, flag-gated PRs satisfies the rule's intent |
| New direct dependency `fflate` without asking (G12) | Streaming unzip with byte accounting is required to reject zip bombs before full inflation (FR-021) | `jszip` buffers whole archives; hand-rolling ZIP parsing is risky. `fflate` is already in `yarn.lock`, so it adds no new supply-chain surface |
| Schema change without asking (G12) | Exports, imports, retained blobs, the run lock and id maps need persistence (FR-004/014/032/033/034, SC-005) | Reusing `Task.payload` or JSON on `User.metadata` cannot enforce uniqueness or locking, and would mix secrets into unrelated records |
| Bundle bytes stored in Postgres (chunked, encrypted) | Multi-node and serverless deployments have no shared filesystem, and the repo has no object storage client | The local filesystem breaks across nodes. Adding S3 means a new dependency and operator config. A `BundleStorage` interface keeps S3 possible later |
| Bundle link shown only once (not retrievable later) | FR-015 requires the token to be stored only in non-reversible form | Storing it encrypted would make it recoverable, which contradicts FR-015. The UI explains that a lost link means "create a new export" |
| App secrets transiently re-encrypted on the new instance (`AccountImport.appSecretsEnvelope`) | The apps step runs in the background after the user typed the passphrase (FR-022/027) | Keeping the passphrase or derived key in a task payload would store user-secret material. The envelope uses the same keyring as `Credential.encryptedKey` and is deleted once the apps step succeeds |
| Cal.com conversion runs inline, not as a background task | FR-047 forbids storing the API key, and task payloads are persisted | Encrypting the key into a payload would still be "stored". A 120 s ceiling covers the typical account size |
| Additive change to `POST /api/auth/signup` | Reuses existing password, watchlist, verification and rate-limit rules (FR-035–FR-037) | A separate sign-up endpoint would duplicate security-sensitive logic |
