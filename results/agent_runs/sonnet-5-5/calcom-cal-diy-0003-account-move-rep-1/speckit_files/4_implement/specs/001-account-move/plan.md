# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Account Move packs one user's account into a `.calmove` zip bundle (export) and unpacks it on another instance through four ways in (import into my account, sign up by import, admin import, Cal.com import), all driven by **one shared, step-wise, idempotent import pipeline**. The technical approach, built in the existing Cal.diy monorepo:

- A new vertical slice `packages/features/account-move/` holds services, repositories, DI modules, a Trigger.dev-style tasker (async with sync fallback) and the bundle codec. Only repositories touch Prisma.
- Two new Prisma models (`AccountExport`, `AccountImport`) plus a blob table for bundle bytes; no changes to existing tables.
- One hardened outbound fetcher (`SafeFetcher`) that wraps the existing `packages/lib/ssrfProtection.ts` policy, re-validates every redirect hop (max 5), and pins validation to the connected IP.
- tRPC router `viewer.accountMove` for authenticated flows, one unauthenticated Next.js route handler for the bundle link, and a dedicated sign-up-by-import server route.
- Web UI in `apps/web/modules/account-move/` and settings/admin pages under `apps/web/app/(use-page-wrapper)/settings/`.
- Gated by a new `account-move` feature flag (seeded off by migration) and `ACCOUNT_MOVE_MAX_BUNDLE_MB`.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; React 18 / Next.js App Router in `apps/web`

**Primary Dependencies**: Prisma, tRPC, Zod, `@evyweb/ioctopus` (DI), `@trigger.dev/sdk` (tasker), `ipaddr.js` (already used by `ssrfProtection.ts`), existing `symmetricEncrypt`/keyring helpers, existing email templates (`ForgotPasswordEmail`) and `passwordResetRequest`. **One new dependency proposed**: a streaming zip reader/writer with entry-size accounting (`fflate`; fallback `yauzl` + `archiver`). CLAUDE.md says to ask before adding dependencies and nobody is available, so this is recorded as a decision in `research.md` R-02 with a no-new-dependency fallback (store-only zip writer/reader in-house) if the reviewer rejects it.

**Storage**: PostgreSQL via Prisma. Bundle bytes are kept in a dedicated `AccountMoveBlob` table (`Bytes`), behind a `BundleStorage` interface so an object store can replace it later. Images are stored with the existing `uploadAvatar`/`uploadLogo` helpers (`packages/lib/server/avatar.ts`, `Avatar` table).

**Testing**: Vitest (unit, `TZ=UTC yarn test`), Vitest integration tests (`*.integration-test.ts`) for repositories and the pipeline, Playwright E2E for the four flows (opt-in `ready-for-e2e`)

**Target Platform**: Linux server (Next.js web app, Trigger.dev workers); self-hosted and hosted Cal.diy

**Project Type**: Web application (monorepo: `packages/features` + `packages/trpc` + `apps/web`)

**Performance Goals**: Export under 1 minute for typical account (~40 event types, ~1 year bookings; SC-010); import of the same size finishes in minutes, each step committed in batches; no O(n²) matching (use Maps keyed by slug/uid)

**Constraints**: Bundle ≤ `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200) compressed and decompressed; bounded entry count; 5 redirects max; 60 s per outbound request; no secrets in logs/reports/browser responses; imports never emit emails/SMS/webhooks/workflows/calendar events

**Scale/Scope**: Per-user bundles up to 200 MB; admin batches of dozens of bundles processed independently; 7-day export and 30-day retained-bundle retention

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it imposes no gates. The binding rules for this repo are `CLAUDE.md` and `agents/rules/*`; those are used as the gates:

| Gate (source) | Status | How the design satisfies it |
|---|---|---|
| Vertical slice under `packages/features/<domain>` (architecture-vertical-slices) | PASS | `packages/features/account-move/` |
| No `@calcom/trpc` import in `packages/features` (architecture-features-modules, circular-dependencies) | PASS | tRPC router in `packages/trpc`, hooks in `apps/web/modules/account-move/hooks` |
| Prisma only in repositories; no business logic in repositories (data-repository-pattern) | PASS | `AccountExportRepository`, `AccountImportRepository`, `AccountMoveBlobRepository`, `AccountMoveSourceRepository` (reads); services hold logic |
| `select` not `include`; never expose `credential.key` (data-prefer-select-over-include) | PASS with care | Credential keys are read only inside the export builder and written into the bundle; never returned from tRPC, never logged; preview/report DTOs carry app slug and status only |
| DI via moduleLoader (patterns-dependency-injection) | PASS | `di/` tokens, `.module.ts`, `.container.ts` |
| `ErrorWithCode` outside tRPC (quality-error-handling) | PASS | Services throw `ErrorWithCode`; router relies on `errorConversionMiddleware` |
| Tasker pattern for Trigger.dev (patterns-trigger-dev) | PASS | `lib/tasker/` mirrors `calendars/lib/tasker` incl. `schemaTask`, config, sync fallback |
| DTOs through Zod at boundaries (data-dto-boundaries) | PASS | Zod schemas for every bundle file and every API response |
| No breaking API changes; v1 has no public API (api-no-breaking-changes) | PASS | Web-only (tRPC + one route handler) per spec assumption |
| Avoid O(n²) (performance-avoid-quadratic) | PASS | Map-based matching of slugs, uids, attendees |
| Schema change needs confirmation (CLAUDE.md "ask first") | **Deviation, justified** | Required by FR-005/FR-019/FR-029; additive only, see Complexity Tracking |
| New dependency needs confirmation (CLAUDE.md) | **Deviation, justified** | See R-02; fallback documented |
| PR ≤ 500 lines / ≤ 10 code files | **Not achievable as one PR** | Delivery is split into the PR sequence below |
| Translations in `packages/i18n/locales/en/common.json`; Biome; no `as any`; direct imports | PASS | Applied in every phase |

Post-design re-check: no new violations; the two deviations above remain the only ones.

## Delivery Split (PR sequence)

1. **PR 1 — Schema + flag**: Prisma models, migration, `account-move` flag seed, flag type.
2. **PR 2 — Safe fetcher**: `SafeFetcher` plus tests (reused by Cal.com and image fetch).
3. **PR 3 — Bundle codec**: zip reader/writer with limits, Zod schemas for the seven files, tests.
4. **PR 4 — Export**: builder service, tasker, bundle-link route, cleanup cron, export tRPC procedures.
5. **PR 5 — Import pipeline + import into my account**: planner (preview), step runners, report, re-run, tRPC procedures, settings UI.
6. **PR 6 — Sign up by import** and **PR 7 — Admin import + Account moves list**.
7. **PR 8 — Cal.com converter**.
8. **PR 9 — Retention cron, metrics, E2E**.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── bundle-format.md
│   ├── trpc-account-move.md
│   └── http-routes.md
└── tasks.md              # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AccountExport, AccountImport, AccountMoveBlob, enums
└── migrations/<ts>_add_account_move/migration.sql  # tables + seed 'account-move' Feature row (OPERATIONAL, disabled)

packages/lib/
└── safeFetch.ts (SafeFetcher)                      # wraps ssrfProtection; per-hop validation, IP-pinned connect, size/time caps

packages/features/flags/config.ts                   # + "account-move": boolean

packages/features/account-move/
├── constants.ts                                    # limits, retention days, step names
├── dto/                                            # Zod schemas: bundle files, preview, report, list items
├── bundle/
│   ├── BundleWriter.ts / BundleReader.ts           # zip with entry-count + inflate-size caps
│   └── schemas/                                    # manifest, profile, schedules, eventTypes, apps, bookings, webhooks
├── repositories/
│   ├── AccountExportRepository.ts
│   ├── AccountImportRepository.ts
│   ├── AccountMoveBlobRepository.ts
│   └── AccountMoveSourceRepository.ts              # select-only reads of the exporter's own records
├── services/
│   ├── AccountExportService.ts                     # create/replace/delete/validate link
│   ├── BundleBuilderService.ts                     # collects owner-scoped data -> bundle
│   ├── ImportPlannerService.ts                     # validate + preview (no writes)
│   ├── ImportRunnerService.ts                      # ordered idempotent steps + report + lock
│   ├── steps/ (Profile, Schedules, EventTypes, Apps, Bookings, Images, Webhooks)
│   ├── ProfileFieldPolicy.ts                       # allowlist / admin-only / never-from-bundle
│   ├── SignupByImportService.ts
│   ├── AdminImportService.ts
│   ├── CalComConverterService.ts
│   ├── AccountMoveRetentionService.ts
│   └── AccountMoveMetrics.ts
├── lib/tasker/                                     # types, AccountMoveTasker, Trigger/Sync taskers, TaskService, trigger/{config,schema,*.ts}
├── di/                                             # tokens, *.module.ts, *.container.ts
└── emails/                                         # export ready/failed email wiring (template in packages/emails)

packages/emails/src/templates/AccountExportReadyEmail.tsx (+ failed variant)

packages/trpc/server/routers/viewer/accountMove/
├── _router.ts
└── *.handler.ts / *.schema.ts

apps/web/
├── app/api/account-move/bundle/[exportId]/[secret]/route.ts   # unauthenticated bundle link
├── app/api/cron/account-move-cleanup/route.ts                  # retention sweep (+ vercel.json cron entry)
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/import/page.tsx
├── modules/account-move/{views,components,hooks}/              # tRPC-using UI lives here
└── modules/signup-view.tsx                                     # + "Sign up by import" entry (flag + sign-up open)

packages/i18n/locales/en/common.json                            # all new strings

tests: colocated *.test.ts for units; *.integration-test.ts for repositories/pipeline;
       apps/web/playwright/account-move.e2e.ts
```

**Structure Decision**: Cal.diy's existing layering (feature slice in `packages/features`, tRPC in `packages/trpc`, tRPC-coupled UI in `apps/web/modules`). Permission checks (flag, session, admin) live in each `page.tsx`, never in layouts.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New Prisma models + migration (CLAUDE.md "ask first") | Exports need status/expiry/secret hash; imports need per-step report, retained source, owner, lock (FR-005, FR-019, FR-026, FR-029) | Storing state in `User.metadata` cannot be queried for the admin list, cannot be swept by expiry and has no row-level lock |
| New zip dependency | Bundles must be read with entry-count and inflate-size caps (FR-009); the repo has no zip library | Hand-rolled zip parsing is a security-sensitive surface; fallback only if the dependency is rejected |
| Multi-PR delivery | Feature far exceeds 500 lines / 10 files | A single PR is unreviewable |
