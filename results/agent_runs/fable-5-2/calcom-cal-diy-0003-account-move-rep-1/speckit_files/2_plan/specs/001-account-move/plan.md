# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Account Move lets a user pack their account into one file (a `.calmove` move bundle) on one instance and unpack it on another through four ways in: import into my account, sign up by import, admin import and import from Cal.com.

Technical approach (details and alternatives in [research.md](./research.md)):

- A new vertical slice `packages/features/account-move` holds everything that is not transport or UI: the bundle format (gzip + tar, seven JSON parts, strict streaming reader), an export service, **one** import pipeline of seven ordered steps, a per-way-in target policy chosen by a factory at the entry point, a pinned-address HTTP client for all outbound requests, encrypted bundle storage and a Cal.com reader/converter.
- Bundles are untrusted. Import applies explicit allow-lists, never uses bundle identifiers to address instance data, re-points links inside the bundle to the target account's own new records, and keeps a booking's public identifier only when it is free or already hosted by the target.
- Export and import run as background jobs on the repository's Tasker pattern (Trigger.dev, with the DB-backed internal task queue as fallback). Each import step is one transaction and writes its report row with it, which makes re-runs resume cleanly.
- Thin tRPC routers (`viewer.accountMove`, `viewer.admin.accountMove`) and four route handlers (bundle link, own download, upload, sign-up by import) plus a clean-up cron expose it. UI lives in `apps/web/modules/account-move`.
- One global feature flag, `account-move`, off by default.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js (version pinned by the repository), React 18.2

**Primary Dependencies**: Next.js 16 (App Router), tRPC 11, Prisma 6.16, Zod 3.25, NextAuth 4, `@trigger.dev/sdk` 4.5, `@evyweb/ioctopus` (DI), `sharp`, `ipaddr.js`, Node built-ins `zlib`, `crypto`, `http`/`https`, `dns`. **No new dependencies.**

**Storage**: PostgreSQL through Prisma. Six new tables (`AccountMoveExport`, `AccountMoveImport`, `AccountMoveImportStep`, `AccountMoveRecordMap`, `AccountMoveBlob`, `AccountMoveBlobChunk`), one partial unique index, one feature-flag seed. Bundles are stored as encrypted chunks in the database. No changes to existing tables.

**Testing**: Vitest (unit, and `*.integration-test.ts` against a database), Playwright for end-to-end (run on request only). `TZ=UTC`.

**Target Platform**: The Cal.diy web app (`apps/web`) on Linux/Node, self-hosted first; also serverless deployments. Background work on Trigger.dev or the internal task cron.

**Project Type**: Web application inside a Yarn/Turbo monorepo (feature package + tRPC routers + Next.js routes and UI).

**Performance Goals**: SC-001 — 50 event types and 5,000 bookings from export to finished report in under 10 minutes. SC-002 — 90% of exports ready within 1 minute (on cron-only deployments the queue adds up to one minute; see research D5). Bookings are written in batches of 500; all lookups inside steps use maps, no nested scans.

**Constraints**: Bundle limit 200 MB by default (configurable), expanded limit 4×; outbound requests: 60-second deadline, at most 5 redirects, policy re-checked per hop and at connect time; bundle links valid 7 days; import sources kept 30 days; streamed reads and writes (a bundle is never held whole in memory apart from individual JSON parts); no credential key, link secret or API key in any response, report or log.

**Scale/Scope**: Per account up to roughly 50 event types and 5,000 bookings; admin batches of up to 50 bundles per submission (SC-008 needs 31). Surface: 1 feature package, 2 tRPC routers (17 procedures), 5 route handlers, 6 pages, 2 e-mails, about 60 translation strings. Delivered as a stack of small pull requests (see Complexity Tracking).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles. The gates below are taken from the repository's binding rules instead (`CLAUDE.md` / `AGENTS.md` and `agents/rules/`).

| # | Gate (source) | Before research | After design |
|---|---------------|-----------------|--------------|
| G1 | Vertical slice; `features` does not import `trpc` or `web`; tRPC hooks only in `apps/web/modules` (architecture rules) | PASS | PASS — see Project Structure |
| G2 | Database access only in repositories; no business logic in repositories; services via DI module loaders (data, patterns rules) | PASS | PASS — six repositories, services injected |
| G3 | `select` instead of `include`; DTOs at boundaries in `packages/lib/dto`; no Prisma types in tRPC outputs or UI | PASS | PASS — DTOs in [contracts/trpc-api.md](./contracts/trpc-api.md) |
| G4 | Never expose `credential.key` in API responses or queries | **JUSTIFIED EXCEPTION** | **JUSTIFIED EXCEPTION** — the bundle file must carry connections (spec FR-023, accepted risk). Confined to one export repository and one import repository; no API response, report or log contains it (FR-024). See Complexity Tracking |
| G5 | `ErrorWithCode` outside tRPC; `TRPCError` only in routers | PASS | PASS |
| G6 | Conditionals at entry points via factories | PASS | PASS — `TargetPolicyFactory` picks the way-in policy; steps have no way-in branches |
| G7 | No O(n²) in backend code | PASS | PASS — map-based matching, batched writes |
| G8 | No breaking API changes | PASS | PASS — additions only; no API v1/v2 change |
| G9 | Trigger.dev tasks: `schemaTask`, shared config, dynamic imports in `run` | PASS | PASS |
| G10 | Feature flag seeded through a migration | PASS | PASS |
| G11 | UI strings through `t()` and `packages/i18n/locales/en/common.json`; permission checks in `page.tsx` | PASS | PASS |
| G12 | ≥ 80% coverage of new code; no `as any`; why-only comments | PASS | PASS — test approach in research D20 |
| G13 | "Ask first": schema changes, changes across several packages, new dependencies | **NEEDS SIGN-OFF** | **NEEDS SIGN-OFF** — schema change and multi-package change are unavoidable for this feature; nobody was available, so they are recorded here and in research "Open points". No new dependency is added |
| G14 | Pull requests under 500 lines / 10 files | **JUSTIFIED** | **JUSTIFIED** — met by splitting delivery into a stack of pull requests; see Complexity Tracking |

Result: no unjustified violation. G4, G13 and G14 are tracked below.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── bundle-format.md
│   ├── http-endpoints.md
│   └── trpc-api.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AccountMove* models and enums
└── migrations/
    ├── <ts>_add_account_move_tables/               # tables + partial unique index (raw SQL)
    └── <ts>_seed_account_move_feature/             # Feature row, disabled

packages/lib/
├── ssrfProtection.ts                               # + isCloudMetadataIP, createPolicyLookup (existing exports unchanged)
└── dto/
    └── AccountMoveDto.ts                           # DTOs from contracts/trpc-api.md

packages/features/flags/config.ts                   # + "account-move"

packages/features/account-move/
├── lib/
│   ├── archive/                                    # TarGzReader.ts, TarGzWriter.ts
│   ├── bundle/                                     # schemas per part (Zod), BundleReader.ts, BundleWriter.ts, limits.ts
│   ├── http/                                       # SafeHttpClient.ts, excerpt.ts
│   ├── crypto/                                     # linkToken.ts, blobCipher.ts, maskLink.ts
│   └── tasker/                                     # types.ts, AccountMoveTasker.ts, AccountMoveTriggerTasker.ts,
│       │                                           # AccountMoveQueueTasker.ts, AccountMoveTaskService.ts
│       └── trigger/                                # config.ts, schema.ts, build-export.ts, run-import.ts
├── services/
│   ├── AccountMoveFeatureGuard.ts                  # flag + impersonation checks
│   ├── ExportService.ts                            # create / replace / delete / build / link
│   ├── ImportStagingService.ts                     # upload, pull, validate, preview
│   ├── ImportOrchestrator.ts                       # ordered steps, resume, report
│   ├── ImportAccessService.ts                      # who may read / re-run
│   ├── AdminImportService.ts                       # batches
│   ├── SignupImportService.ts                      # account creation from a bundle
│   ├── steps/                                      # ProfileStep.ts, SchedulesStep.ts, EventTypesStep.ts, AppsStep.ts,
│   │                                               # BookingsStep.ts, ImagesStep.ts, WebhooksStep.ts, ImportStep.ts (interface)
│   ├── policy/                                     # TargetPolicy.ts, SettingsTargetPolicy.ts, SignupTargetPolicy.ts,
│   │                                               # AdminTargetPolicy.ts, TargetPolicyFactory.ts
│   └── calcom/                                     # CalcomApiClient.ts, CalcomBundleConverter.ts
├── repositories/
│   ├── PrismaAccountMoveExportRepository.ts        # export row + source data reads (the only reader of credential keys)
│   ├── PrismaAccountMoveImportRepository.ts        # imports, steps, record map
│   ├── PrismaAccountMoveBundleStore.ts             # blob + chunks
│   ├── PrismaAccountMoveSchedulingRepository.ts    # schedules, availability, travel, out-of-office, event types, webhooks
│   ├── PrismaAccountMoveCredentialRepository.ts    # credentials, selected / destination calendars (the only writer of keys)
│   └── PrismaAccountMoveBookingRepository.ts       # bookings, attendees, references, seats
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── __fixtures__/                                   # valid and tampered bundles for tests
└── (tests next to sources: *.test.ts, *.integration-test.ts)

packages/features/tasker/                           # + task types accountMoveBuildExport, accountMoveRunImport
packages/features/trigger.config.ts                 # + "./account-move/lib/tasker/trigger"
packages/features/di/tokens.ts                      # + account-move tokens

packages/emails/
├── templates/account-move-export-ready-email.ts
└── auth-email-service.ts                           # + sendAccountMoveExportReadyEmail; "Set your password" variant of the reset e-mail

packages/trpc/server/routers/viewer/
├── accountMove/                                    # _router.ts, *.schema.ts, *.handler.ts
├── admin/accountMove/                              # _router.ts, *.schema.ts, *.handler.ts
├── admin/_router.ts                                # mount
└── _router.tsx                                     # mount

apps/web/app/api/
├── account-move/bundles/[exportUid]/[file]/route.ts   # bundle link
├── account-move/exports/download/route.ts
├── account-move/imports/upload/route.ts
├── auth/signup/import/route.ts                        # + shared gate helpers extracted from ../route.ts
├── cron/account-move-cleanup/route.ts
└── cron/bookingReminder/route.ts                      # exclude imported bookings (research D9)

apps/web/app/(use-page-wrapper)/settings/
├── (settings-layout)/my-account/move-account/page.tsx
├── (settings-layout)/my-account/import/page.tsx
├── (settings-layout)/my-account/import/calcom/page.tsx
├── (settings-layout)/my-account/import/[importUid]/page.tsx      # preview, progress, report
├── (settings-layout)/SettingsLayoutAppDirClient.tsx              # navigation entries
├── (admin-layout)/admin/users/import/page.tsx
└── (admin-layout)/admin/account-moves/page.tsx

apps/web/modules/account-move/
├── hooks/                                          # tRPC hooks
├── components/                                     # ExportCard, BundleSourceInput, ImportPreview, ImportReport, FailureExcerpt
└── views/                                          # move-account-view, import-view, import-calcom-view, import-report-view,
                                                    # admin-import-accounts-view, admin-account-moves-view
apps/web/modules/signup-view.tsx                    # "Bring your account" option
apps/web/vercel.json                                # + clean-up cron
packages/i18n/locales/en/common.json                # strings
.env.example                                        # ACCOUNT_MOVE_MAX_BUNDLE_MB
```

**Structure Decision**: Feature logic in the new slice `packages/features/account-move`; transport in `packages/trpc` (thin handlers) and `apps/web/app/api` (binary and unauthenticated routes); UI in `apps/web/modules/account-move` with pages under the existing settings and admin layouts. This follows the repository's layering (`lib → features → trpc → web`) and keeps the security-relevant rules (allow-lists, identifier handling, outbound policy, secret handling) in one package with one test suite.

## Design notes that bind the implementation

These carry the spec's trust rules into code structure. Each is a review and test point.

1. **One pipeline** (FR-010): sign-up, admin, settings and Cal.com all end in `ImportOrchestrator.run(importId)`. No way in has its own write path.
2. **Allow-lists, not block-lists** (FR-018 to FR-020): `ProfileStep` writes only fields the `TargetPolicy` returns. A field added to `User` later is ignored until someone adds it to a policy.
3. **Bundle ids never address instance data** (FR-016, FR-017): repositories of the feature take `targetUserId` as a required argument and include it in every `where`. No repository method accepts a bundle-supplied primary key. The only bundle value used in a lookup is `Booking.uid`, and its three outcomes are fixed (research D9).
4. **Role and locked state** come from a bundle only in `AdminTargetPolicy`; `SignupTargetPolicy` and `SettingsTargetPolicy` have no code path that reads them (FR-020, SC-007).
5. **Outbound requests** go through `SafeHttpClient` only. A lint-level test asserts that `packages/features/account-move` does not call `fetch` directly (FR-029 to FR-031).
6. **Secrets**: credential keys are read in one repository and written in another; the API key lives in request memory only; link tokens are derived, not stored; excerpts are plain text and never recorded for image downloads or shown on the sign-up page (FR-024, FR-032, FR-044).
7. **No side effects from bookings** (FR-026): `BookingsStep` depends on its repository and nothing else. The booking-reminder cron is adjusted to ignore imported bookings.
8. **Feature flag** is checked in `AccountMoveFeatureGuard`, which every entry point and job calls first (FR-050).
9. **Impersonation**: export creation/download and import start are refused in impersonated sessions (FR-001).

## Delivery order

Mapped to the spec's milestones; each line is one or more small pull requests.

| # | Slice | Stories | Milestone |
|---|-------|---------|-----------|
| 1 | Schema, migration, flag, DTOs | all | 2027-01-25 |
| 2 | Archive reader/writer, part schemas, bundle store, link token | 1, 2 | 2027-01-25 |
| 3 | Export service, job, e-mail, bundle-link and download routes, export page | 1 | 2027-01-25 |
| 4 | `SafeHttpClient` and the `ssrfProtection` addition | 2, 4, 5, 6 | 2027-01-25 |
| 5 | Staging, preview, orchestrator, target policy (settings) | 2 | 2027-01-25 |
| 6 | Steps: profile, schedules, event types | 2 | 2027-01-25 |
| 7 | Steps: apps, bookings (and cron exclusion) | 2 | 2027-01-25 |
| 8 | Steps: images, webhooks; import job; upload route | 2 | 2027-01-25 |
| 9 | Import pages: source input, preview, report; re-run | 2, 3 | 2027-01-25 |
| 10 | Sign-up by import (route, policy, sign-up page option) | 4 | 2027-02-08 |
| 11 | Admin import (batch service, router, page, password e-mail) | 5 | 2027-02-08 |
| 12 | Cal.com client, converter, page | 6 | 2027-02-15 |
| 13 | Admin list, clean-up cron, telemetry events, documentation | 7 | 2027-02-22 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G4 — credential keys are read for export and written on import | FR-023 and SC-003 require apps to keep working after a move without reconnecting; the bundle is the only carrier | Exporting apps without connections would force every moved user to reconnect everything, which is the problem the feature exists to remove. Exposure is limited to the bundle file; two repositories are the only code touching keys, and a test asserts no API output contains them |
| G13 — schema change and changes in several packages without prior sign-off | The feature needs durable exports, imports, reports and stored bundles, and spans data, service, API and UI layers | Reusing existing tables (`Task`, `Avatar`, user `metadata`) would mix unrelated data, cannot enforce one-import-at-a-time, and cannot cascade or expire cleanly. Sign-off is requested through this plan before the first pull request merges |
| G14 — total change far above 500 lines / 10 files | Seven user stories across four layers | A single pull request is not reviewable. The work is delivered as the stack in "Delivery order", each pull request within the size limits, all behind the `account-move` flag (off) so partial delivery is safe |
| Six new tables, including a bundle blob store in Postgres | Bundles up to 200 MB must be readable by web, cron and worker processes for 7 / 30 days, encrypted and unreachable through the product (FR-048) | The repository has no shared file or object storage; a local directory fails on serverless and split deployments; an object store needs a new dependency and new mandatory configuration. The `BundleStore` port keeps both open |
| Own tar reader/writer and own HTTP client | Strict archive validation (FR-012) and policy at connect time and on every redirect (FR-030) | No archive library is a direct dependency and new dependencies need approval; plain `fetch` re-resolves host names after validation and follows redirects without re-checking |

## Open points carried from the spec

Kept as specified, with the mitigations in research; each needs an owner's decision before its milestone:

- Sign-up by import skips e-mail confirmation on the word of an unsigned bundle (FR-036).
- Bundle links are unauthenticated and carry working app connections for 7 days (FR-006).
- On self-hosted instances signed-in users can make the server request private addresses and see a 1 KB excerpt (FR-029, FR-032).
- Admin import can create instance admins from bundle content (FR-040).
