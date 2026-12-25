# Implementation Plan: Account Move

**Branch**: `001-account-move` (no git branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A signed-in user exports their account as a **move bundle** (a zip archive of JSON data files, a manifest and images) and imports it on another Cal.diy instance, either into their own account, through sign-up, by admin import of several bundles, or from a Cal.com API key. All four entry points share one import pipeline that runs in the background as ordered, resumable steps (profile, schedules, event types, apps, bookings, images, webhooks). Bookings keep their `uid`, so reschedule and cancel links sent before the move keep working on the same domain.

Technical approach (details in [research.md](./research.md)):

- New vertical slice in `packages/features/account-move/` (repositories, services, DI modules, tasker). Prisma is used only inside repository files.
- tRPC procedures in `packages/trpc/server/routers/viewer/accountMove/` for the web app (no API v2 exposure, FR-057).
- Binary transfer through Next.js App Router route handlers (`apps/web/app/api/account-move/...`): multipart upload and the public bundle-link download. tRPC carries JSON only.
- Background work through the existing Tasker pattern (`@trigger.dev/sdk` `schemaTask`, with the sync fallback when `ENABLE_ASYNC_TASKER` is `"false"`).
- An ID map table per target account gives idempotent re-runs without reusing source identifiers as internal keys (FR-017, FR-047).
- Feature flag `account-move`, seeded off by default through a migration (FR-053).

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js, the version pinned by the monorepo. Next.js 13+ with App Router for route handlers and pages.

**Primary Dependencies**: Existing: tRPC (`@trpc/server`), Prisma (`@calcom/prisma`), Zod, `@evyweb/ioctopus` DI via `@calcom/features/di`, `@trigger.dev/sdk` via the Tasker pattern, `@calcom/lib/crypto` (`symmetricEncrypt`/`symmetricDecrypt`), `@calcom/lib/ssrfProtection`, `@calcom/lib/server/avatar` (`uploadAvatar`, `uploadLogo`), `@calcom/emails` (templates), `@calcom/lib/logger`, `@calcom/lib/errors` (`ErrorWithCode`). **New (needs approval, see Open Approvals)**: one zip library for reading and writing archives. Candidate: `fflate` (pure JavaScript, no native code). Node's built-in `zlib` does not read zip containers, so a library is needed.

**Storage**: PostgreSQL via Prisma. New tables: `AccountMoveExport`, `AccountMoveImport`, `AccountMoveImportStep`, `AccountMoveIdMap` (see [data-model.md](./data-model.md)). Bundle files and uploaded bundles are kept on the instance's existing file storage path (same mechanism as avatars and logos, through `packages/lib/server/avatar.ts`), encrypted at rest with `CALENDSO_ENCRYPTION_KEY`. Temporary upload staging uses the same storage with a 30-day retention for re-runs (FR-049).

**Testing**: Vitest (`vitest.config.mts`, `vitest.workspace.ts`) for unit and integration tests, run as `TZ=UTC yarn test` or `TZ=UTC yarn vitest run <path>`. Repository integration tests follow the existing `*.integration-test.ts` pattern (see `packages/features/flags/features.repository.integration-test.ts`). Playwright E2E only for the sign-up and admin flows, and only when the `ready-for-e2e` label is set (CI rule).

**Target Platform**: Self-hosted and hosted Cal.diy web servers (Node.js). Browser: the existing web app.

**Project Type**: Web application inside a Yarn/Turbo monorepo. Changes span `packages/prisma`, `packages/features`, `packages/trpc`, `packages/emails`, `packages/i18n`, and `apps/web`.

**Performance Goals**: An import of 50 event types and two years of bookings finishes in a background run well under the 10-minute active-time budget (SC-001). The active time is the user's own work, not the run time. Export and import steps stream records in batches of 200 with `createMany` or `upsert` per batch. No O(n²) matching (use a `Map` keyed by source ID or uid, per the performance rules).

**Constraints**:
- Bundle download and upload size limit: 200 MB default, configurable (FR-054). Decompressed limit fixed at 1 GB, and the compressed-to-uncompressed ratio is checked before extraction (zip-bomb guard, FR-012).
- Every outbound request (bundle link, images, Cal.com) goes through the SSRF rules in `packages/lib/ssrfProtection.ts`. Redirects are re-checked, at most 5, with a 60-second timeout (FR-031 to FR-033).
- Credentials, bundle links and Cal.com API keys never appear in logs, reports or non-owner responses (FR-027, FR-045, FR-055).
- No Prisma `include`; use `select` (CLAUDE.md).
- Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md).
- Import never sends emails or webhooks to attendees and never creates calendar events (FR-024).
- Imports never change the old instance (FR-056).

**Scale/Scope**: Up to 31 accounts per admin operation (SC-006), up to 50 event types and two years of bookings per account (SC-001). Expected concurrency: a few imports at a time per instance. Per-user concurrency is limited to one running import per target account (FR-015).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status of the constitution**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no ratified principles, so no constitution gate can be evaluated. As a substitute, the gates below use the repository rules in `CLAUDE.md` and `agents/rules/`. The constitution should be filled in separately, and this plan should be re-checked against it then.

Gate evaluation against repository rules:

| Rule | Status | Note |
|------|--------|------|
| Vertical slice in `packages/features`, no tRPC import there (`architecture-vertical-slices`, `architecture-features-modules`) | PASS | Services and repositories in `packages/features/account-move/`; tRPC handlers in `packages/trpc`; the React hooks and pages in `apps/web/modules/account-move/`. |
| Prisma only in repositories; no business logic in repositories (`data-repository-pattern`, `data-dto-boundaries`) | PASS | Repository files are the only Prisma users; DTOs in `packages/lib/dto/` or the feature's `types.ts`. |
| DI via ioctopus module loaders, no static classes, no manual instantiation (`patterns-dependency-injection`) | PASS | One `.module.ts` and `.container.ts` per service, tokens in `di/tokens.ts`. |
| Tasker pattern with `schemaTask`, Zod payloads, explicit queue and retry config (`patterns-trigger-dev`) | PASS | Tasks: `account-move.export-bundle`, `account-move.import-bundle`, `account-move.expire-artifacts` (scheduled). |
| `select` not `include`; `credential.key` never returned (`data-prefer-select-over-include`, `quality-review-checklist`) | PASS (plan) | Enforced in repositories; reviewed in the security pass. |
| `ErrorWithCode` outside tRPC; `TRPCError` only in routers (`quality-error-handling`) | PASS | Services throw `ErrorWithCode`; routers map to `TRPCError`. |
| Feature flag seeded by migration (`data-prisma-feature-flags`) | PASS | Migration inserts `account-move` with `enabled = false`, type `OPERATIONAL`, as the rule describes. |
| No breaking API change; no public API surface (`api-no-breaking-changes`, FR-057) | PASS | No API v2 or v1 changes. |
| No barrel imports (`quality-avoid-barrel-imports`) | PASS (plan) | Direct source-file imports only. |
| Only the "why" comments (`quality-code-comments`) | PASS (plan) | Applies at implementation. |
| Translations for UI strings in `packages/i18n/locales/en/common.json` | PASS (plan) | All UI strings in this feature are added there. |
| Day.js avoided in loops; use native `Date` or `date-fns` (`performance-dayjs-usage`) | PASS (plan) | Import mapping uses native `Date`; `Date` values stored as UTC. |
| No O(n²) in backend (`performance-avoid-quadratic`) | PASS (plan) | Maps keyed by source id or uid for matching. |
| PR size: under 500 lines and under 10 code files per PR (`CLAUDE.md`, `quality-review-checklist`) | GATE: split required | See PR Split below. A single PR would exceed both limits. |
| Ask first: new dependencies, `schema.prisma` changes, multi-package changes, deleting files (`CLAUDE.md` Boundaries) | OPEN | Needs approval before tasks run. See Open Approvals. |

**Result**: No ERROR for design. Three items are open: the zip dependency, the Prisma schema change, and the PR split (the PR split is a plan requirement, not a violation). Implementation must not start until the two approvals are given.

### PR Split (required by the size rules)

Each PR is a draft (CLAUDE.md), under 500 changed lines and under 10 code files where the change allows it. Steps 1 to 3 need approval first.

1. `feat(account-move): add schema and feature flag seed` (schema, migration, flag seed; no runtime use)
2. `feat(account-move): add bundle format, validation and zip reader/writer` (pure library code and unit tests, no DB)
3. `feat(account-move): add export pipeline and bundle link route` (repositories, export service, tasker, route handler, export page)
4. `feat(account-move): add import pipeline with own-account entry point` (ID map, step services, report, preview)
5. `feat(account-move): add sign-up by import` (sign-up entry point, email confirmation reuse)
6. `feat(account-move): add admin import and Account moves page`
7. `feat(account-move): add Cal.com importer`

These are in dependency order. The split is refined in tasks.md.

## Open Approvals

These need sign-off before tasks run (CLAUDE.md "Ask first"). They are recorded here, not assumed.

1. **New dependency: zip library** (candidate `fflate`). Needed for reading and writing move bundles. Alternative considered: a hand-written zip reader. Rejected because zip parsing with safe limits is a security-sensitive surface that should not be hand-rolled.
2. **Prisma schema changes**: four new models and an enum set listed in data-model.md, plus the `account-move` flag seed migration.
3. **Security review of credential handling** (spec Assumptions, FR-026/027). The spec requires it before beta. This plan adds the design notes in research.md, but the review is separate.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── bundle-format.md     # Move bundle file format (zip layout, JSON files, manifest)
│   └── web-interface.md     # tRPC procedures and HTTP route handlers (web app only)
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AccountMoveExport, AccountMoveImport,
│                                                   #   AccountMoveImportStep, AccountMoveIdMap, enums
└── migrations/<timestamp>_add_account_move/        # tables + seed of the account-move feature flag

packages/features/account-move/
├── types.ts                                        # Bundle DTOs, step names, report types
├── tokens.ts (or di/tokens.ts)                     # DI tokens
├── bundle/
│   ├── BundleReader.ts                             # zip open, path checks, size/ratio limits, schema validation
│   ├── BundleWriter.ts                             # zip build from DTOs
│   └── bundleSchemas.ts                            # Zod schemas per file
├── export/
│   ├── AccountMoveExportService.ts                 # build bundle for one user (read-only)
│   └── ExportRepository.ts                         # AccountMoveExport CRUD, token hash, expiry
├── import/
│   ├── AccountMoveImportService.ts                 # orchestrates steps, lock, resume
│   ├── steps/                                      # profile, schedules, eventTypes, apps, bookings, images, webhooks
│   ├── ImportPreviewService.ts                     # counts per category and conflicts (FR-011)
│   ├── ImportReportService.ts                      # per-step counts, warnings, download failures (FR-034)
│   ├── IdMapRepository.ts                          # AccountMoveIdMap
│   └── ImportRepository.ts                         # AccountMoveImport, AccountMoveImportStep, lock
├── entry/
│   ├── IntoMyAccountService.ts                     # FR-016
│   ├── SignUpByImportService.ts                    # FR-018, FR-036 to FR-038
│   ├── AdminImportService.ts                       # FR-039 to FR-042
│   └── CalComImportService.ts                      # FR-043 to FR-046 (reads Cal.com, builds bundle in memory)
├── http/
│   ├── SafeFetch.ts                                # wraps packages/lib/ssrfProtection.ts; redirects, timeout, size, excerpt
│   └── ...
├── tasker/
│   ├── AccountMoveTasker.ts                        # Tasker subclass (dispatches async or sync)
│   ├── AccountMoveTriggerTasker.ts                 # calls .trigger()
│   ├── AccountMoveSyncTasker.ts                    # inline fallback
│   ├── AccountMoveTaskService.ts                   # business logic consumed by both
│   └── trigger/
│       ├── config.ts                               # queue, retry, machine
│       ├── schema.ts                               # Zod payloads
│       ├── export-bundle.ts
│       ├── import-bundle.ts
│       └── expire-artifacts.ts                     # schedules.task, daily cron
├── di/
│   ├── tokens.ts
│   ├── *.module.ts and *.container.ts              # one pair per service
└── __tests__/ (or *.test.ts next to source)        # unit and integration tests

packages/features/di/tokens.ts                      # re-export ACCOUNT_MOVE tokens (one line)

packages/trpc/server/routers/viewer/accountMove/
├── _router.ts
├── export.schema.ts / export.handler.ts            # create, status, delete, get link
├── import.schema.ts / import.handler.ts            # preview, start, rerun, get report
└── adminImport.schema.ts / adminImport.handler.ts  # admin-only

packages/emails/src/templates/
├── AccountMoveExportReadyEmail.tsx                 # FR-005
└── (set-password reuses forgot-password-email.ts)  # FR-042

packages/i18n/locales/en/common.json                # all new UI strings

apps/web/app/api/account-move/
├── uploads/route.ts                                # POST multipart upload (size limit before reading body)
└── bundles/[token]/route.ts                        # GET bundle download, same 404 for wrong/expired

apps/web/modules/account-move/
├── views/ExportView.tsx                            # export page content (FR-008 notice)
├── views/ImportView.tsx                            # import entry, preview, confirm
├── views/ImportReportView.tsx                      # report, re-run
├── views/SignUpImportSection.tsx                   # FR-035 copy below sign-up form
├── views/AdminAccountMovesView.tsx                 # FR-051
└── hooks/useAccountMove*.ts                       # tRPC hooks (web-only)

apps/web/app/(use-page-wrapper)/settings/my-account/account-move/
├── export/page.tsx                                 # permission checks here (page.tsx, not layout)
└── import/page.tsx

apps/web/app/(use-page-wrapper)/settings/admin/account-moves/page.tsx   # admin check in page.tsx
```

Test locations:

```text
packages/features/account-move/**/*.test.ts         # bundle reader/writer, id map, step logic, SafeFetch
packages/features/account-move/**/*.integration-test.ts   # repository and import against a test DB
packages/trpc/server/routers/viewer/accountMove/**/*.test.ts   # authorization and ownership (SC-004)
apps/web/app/api/account-move/**/*.test.ts          # 404 for wrong/expired, size limits
apps/web/e2e/account-move.e2e.ts                    # later PR, label ready-for-e2e
```

**Structure Decision**: Web application inside the existing monorepo, following the vertical-slice layout the repository already uses (`packages/features/calendars/lib/tasker/`, `packages/features/webhooks/lib/tasker/`, `packages/features/flags/`). Business logic lives in `packages/features/account-move`. Routers in `packages/trpc` only translate between the web app and services. Route handlers in `apps/web/app/api/` only handle binary transfer, because tRPC is JSON-only and the bundle can be up to 200 MB. Nothing is added to `apps/api/v2` (FR-057).

## Key Design Decisions

These are the decisions the plan takes. Each has a longer note in [research.md](./research.md).

1. **Bundle format**: a zip with `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`, and an `images/` folder. Every file has a `schemaVersion`. Unknown fields are kept in an `unknownFields` list for the report (FR-014).
2. **Bundle link**: a 256-bit random token, returned once. The database stores only its SHA-256 hash (FR-006). Link lookup is by hash. Wrong, expired and missing links return the same `404`.
3. **Expiry**: export and link expire 7 days after creation (FR-007). Uploaded bundles and bundle-link imports are kept 30 days (FR-049). A daily scheduled task deletes expired files and rows.
4. **Upload path**: multipart upload through `POST /api/account-move/uploads`. The size limit is checked against `Content-Length` before the body is read and again while streaming. The file is stored, and a row records its ID for later steps.
5. **Idempotency**: `AccountMoveIdMap (targetUserId, entity, sourceId) → targetId` is unique. Event types match by slug within the account (FR-019). Bookings match by `uid` within the account (FR-022). Schedules match by source ID through the map, then by name as a fallback.
6. **Booking ownership**: a booking whose `uid` belongs to another user is never changed. A warning is written (FR-023). The lookup is one indexed `findMany` by uid for the whole batch, not one query per booking.
7. **Step order and resume**: steps run in FR-013 order. Each step writes one `AccountMoveImportStep` row with its status and counts. A re-run starts at the first step that is not `SUCCEEDED` (FR-047). Steps are idempotent, so repeating a completed step is safe.
8. **Concurrency lock**: starting an import is an atomic compare-and-set. Inside one transaction the target user's row is locked (`SELECT ... FOR UPDATE`), then the service checks for an `AccountMoveImport` in `QUEUED` or `RUNNING` for that user. If one exists, the new start is refused with a message (FR-015).
9. **Images**: fetched through `SafeFetch`, stored through the existing avatar and logo helpers, and the URL is rewritten to the new location. A failed download leaves the field empty and writes a warning with the HTTP status and first 1 KB of the body (FR-029, FR-030, FR-034).
10. **Apps and credentials**: credentials are re-encrypted with the target instance key (`symmetricEncrypt`). Credential values are never written to logs or reports. The app must be enabled on the target instance (FR-028).
11. **Sign-up by import**: creates the user with `emailVerified = null`, `role = USER`, `locked = false`. The normal verify-email flow runs (FR-036 to FR-037).
12. **Admin import**: creates one account per bundle with `role` and `locked` from the bundle (FR-040). Set-password email uses the existing forgot-password email template (FR-042). Bundles whose email already exists are skipped with a reason (FR-041).
13. **Cal.com import**: the API key is held in memory for the run, passed only to `SafeFetch`, and never stored. The converter produces the same bundle DTOs, so the rest of the pipeline is the same (FR-044, FR-045).
14. **Tasks**: `account-move.export-bundle` and `account-move.import-bundle` run through the Tasker. The sync fallback runs the same `AccountMoveTaskService` inline when `ENABLE_ASYNC_TASKER` is `"false"`.
15. **Webhooks**: always imported with `active = false` (FR-021). Their URLs are not called until a user re-enables them.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds 500 lines and 10 files per PR | Export, import, admin, sign-up and Cal.com together are one feature | Splitting into 7 ordered PRs (see PR Split), which is the repository's stated rule, not a violation of it |
| Zip dependency (pending approval) | Spec requires zip bundles with path, size and ratio checks | Hand-written zip parser: security-sensitive and error-prone |
| Multiple tasks plus sync fallback | Repository standard for background work; the sync path keeps local and self-hosted instances without Trigger.dev working | Sync-only execution: a 200 MB import would block a web request |
