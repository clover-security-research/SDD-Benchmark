# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Account Move lets one person pack their account into a move bundle (`.calmove`) on one instance and unpack it on another, through four ways in: import into an existing account, sign-up by import, admin batch import, and conversion from a Cal.com account.

Technical approach:

- A new vertical slice `packages/features/account-move` holds the bundle format (Zod schemas, ZIP reader and writer), an export service, **one** import pipeline shared by all four ways in, and the repositories for the new tables. The way in supplies only the target account and a small policy object; the pipeline never reads the target, a role, a locked state or a verified state from a bundle.
- Bundles are untrusted input: closed set of archive entries, expansion limits, schema validation per file, the same validation as the hand-made equivalent per item, and relations resolved only through id maps built by the import itself and provenance scoped to the target account.
- A new outbound fetcher in `packages/lib` enforces the spec's outbound rules on the address actually connected to, per redirect hop, with a time and size budget. The existing URL check is not reused because it allows private addresses on self-hosted instances.
- Background work runs on the existing database task queue, one task per import step, each step in one transaction.
- Bundles at rest are stored as encrypted chunks in Postgres; the bundle-link secret and sign-up draft tokens are stored only as hashes.
- UI is added under the existing settings, admin and sign-up areas in `apps/web`, behind a new instance flag `account-move`.

Details and the reasoning for each choice: [research.md](./research.md). Data: [data-model.md](./data-model.md). Interfaces: [contracts/](./contracts/). Validation guide: [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22

**Primary Dependencies**: Next.js 16 (App Router), React 18, tRPC 11, Prisma 6.16, Zod 3.25, NextAuth 4, `@evyweb/ioctopus` (DI), `ipaddr.js` and `sharp` (already in `packages/lib`), `fflate` 0.8 (new direct dependency of `@calcom/features`, already in the lockfile — needs sign-off, research R1)

**Storage**: PostgreSQL through Prisma. Nine new tables (`AccountExport`, `AccountImport`, `AccountMoveBlob`, `AccountMoveBlobChunk`, `AccountMoveProvenance`, `AccountMoveTrustedSource`, `AccountMoveSettings`, `AccountMoveThrottle`, `AccountMoveEvent`), one partial unique index, one new `Feature` row, one new `CreationSource` value. No file or object store is introduced.

**Testing**: Vitest for unit and integration tests (`*.test.ts`, `*.integration-test.ts`, run with `TZ=UTC`), Playwright for end-to-end (`apps/web/playwright/account-move/`). A dedicated abuse suite covers SC-007.

**Target Platform**: Linux server or serverless Node runtime running `apps/web`; self-hosted instances are the primary audience. Route handlers that stream bundles use the Node runtime, not Edge.

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` + shared packages)

**Performance Goals**: Typical account (≤ 50 event types, 24 months of bookings) from export to finished import in under 10 minutes (SC-001); most exports built within one queue cycle (about a minute); 31-account admin batch completes without manual intervention (SC-006)

**Constraints**: Bundle ≤ 200 MB compressed by default (admin-configurable), ≤ 100 MB per file and ≤ 400 MB total expanded; 60 s and ≤ 5 redirects per outbound request; one import per target account at a time; no email, SMS, webhook, calendar or payment side effect from importing bookings; no secret (link secret, API key, app connection) in logs, reports, previews, task payloads or admin screens; every background unit short enough for a serverless invocation

**Scale/Scope**: Per bundle up to 1 000 event types, 100 schedules, 100 app connections, 50 000 bookings, 100 webhooks. About 6 new pages, 2 tRPC routers (≈ 22 procedures), 8 route handlers, 3 task types, 2 new emails. Delivered as a sequence of small pull requests (see Delivery slices).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to check against. The gates below are taken from the documents the repository does treat as binding: `CLAUDE.md` and `agents/rules/*`. Running `/speckit-constitution` would formalise them; it is outside this step.

| # | Gate (source) | Status | How the design meets it |
|---|---------------|--------|-------------------------|
| G1 | Vertical slice; feature code in `packages/features/<domain>` (architecture-vertical-slices) | Pass | Everything domain-specific is in `packages/features/account-move`. |
| G2 | Dependency direction lib → app-store → features → trpc → web; `packages/features` never imports `@calcom/trpc` (architecture-circular-dependencies, architecture-features-modules) | Pass | `safeOutboundFetch` in `packages/lib` has no feature imports; services throw `ErrorWithCode`; tRPC hooks and views are in `apps/web/modules/account-move`. |
| G3 | Database access only in repositories; no business logic in repositories; `select`, never `include` (data-repository-pattern, data-prefer-select-over-include) | Pass | Each new table has a repository; writes to existing models go through existing repositories where a fitting method exists, otherwise through narrowly named new methods. Policy (ownership, conflict, newer-wins) is in services. |
| G4 | DTOs at boundaries; no Prisma types past the service layer (data-dto-boundaries) | Pass | DTOs in `packages/lib/dto/AccountMove*.ts`, string-literal unions; see contracts/trpc-api.md. |
| G5 | Dependency injection with module loaders; no static service classes (patterns-dependency-injection) | Pass | `packages/features/account-move/di/` with tokens, modules and containers. |
| G6 | Conditionals at the entry point, not scattered (patterns-factory-pattern) | Pass | Way-in differences are one `ImportPolicy` object chosen by `ImportPolicyFactory`; pipeline steps contain no `if (wayIn === …)`. |
| G7 | Never expose `credential.key` in API responses or queries (CLAUDE.md "Never do") | **Justified exception** | The export must write the owner's own connections into their own bundle (spec, Assumptions). See Complexity Tracking. No tRPC or JSON response ever carries a key. |
| G8 | Schema changes, new dependencies and multi-package changes are "ask first" (CLAUDE.md) | **Open — needs sign-off** | Nobody was available. The choices are recorded in research.md (R1, R3, R7–R9, R16, R17) and flagged for the engineering lead. Implementation of those parts should not merge before sign-off. |
| G9 | No breaking API changes (api-no-breaking-changes) | Pass | No public API (v1/v2) is touched. `/api/auth/signup` and `/api/auth/verify-email` keep their contracts; the latter gains an internal side effect only. |
| G10 | PRs under 500 lines and 10 code files (CLAUDE.md, quality-pr-creation) | Pass by plan | The feature is cut into the slices listed below; `/speckit-tasks` should keep tasks aligned to them. |
| G11 | 80 %+ coverage for new code; type check and Biome before pushing (testing-coverage-requirements, ci-type-check-first) | Pass by plan | Each slice ships with its tests; the abuse suite is a merge gate. |
| G12 | All UI strings through `t()` and `packages/i18n/locales/en/common.json`; permission checks in `page.tsx` (CLAUDE.md) | Pass | See contracts/http-routes.md, Pages. |
| G13 | No `as any`; `import type`; no barrel imports; early returns; comments explain why (CLAUDE.md) | Pass | Coding rules for every slice. |
| G14 | Avoid O(n²) (performance-avoid-quadratic) | Pass | Imports resolve relations and existing rows through maps built from batched `IN` queries; no per-item scans of lists. |
| G15 | Trigger.dev tasker pattern for async tasks (patterns-trigger-dev) | **Justified deviation** | The database task queue is used instead. See Complexity Tracking. |

**Result before Phase 0**: no unjustified violation. Two justified items (G7, G15) and one open sign-off (G8) are carried in Complexity Tracking and research.md.

**Re-check after Phase 1 design**: unchanged. The data model and contracts introduced no further exceptions: no contract returns secrets, no relation is taken from bundle identifiers, admin procedures all sit behind `authedAdminProcedure`, and the public bundle route has a single uniform failure response.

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
│   ├── http-routes.md
│   └── trpc-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # new models, enums, CreationSource value
└── migrations/
    ├── <ts>_account_move_tables/                   # tables + partial unique index (raw SQL)
    ├── <ts>_seed_account_move_feature/             # Feature row, disabled
    └── <ts>_enable_account_move_feature/           # shipped with v6.5

packages/lib/
├── server/
│   ├── safeOutboundFetch.ts                        # outbound rules, pinned DNS, redirects, budgets
│   ├── safeOutboundFetch.test.ts
│   ├── outboundAddressPolicy.ts                    # address classification (pure)
│   └── outboundAddressPolicy.test.ts
└── dto/
    ├── AccountExportDto.ts
    └── AccountImportDto.ts

packages/features/flags/config.ts                   # + "account-move"

packages/features/account-move/
├── bundle/
│   ├── schemas/                                    # manifest, profile, schedules, eventTypes, apps, bookings, webhooks
│   ├── BundleReader.ts                             # ZIP → validated sections, with limits
│   ├── BundleWriter.ts
│   └── *.test.ts
├── lib/
│   ├── limits.ts                                   # sizes, item caps, time budgets
│   ├── linkSecret.ts                               # generate, hash, constant-time compare
│   ├── blobCrypto.ts                               # HKDF key, AES-256-GCM per chunk
│   ├── redact.ts                                   # secrets out of excerpts and errors
│   ├── slugSuffix.ts                               # next free "-2", "-3", …
│   └── *.test.ts
├── repositories/
│   ├── PrismaAccountExportRepository.ts
│   ├── PrismaAccountImportRepository.ts
│   ├── PrismaBundleBlobRepository.ts
│   ├── PrismaAccountMoveProvenanceRepository.ts
│   ├── PrismaAccountMoveSettingsRepository.ts      # settings + trusted sources
│   ├── PrismaAccountMoveThrottleRepository.ts
│   ├── PrismaAccountMoveEventRepository.ts
│   ├── PrismaAccountMoveExportDataRepository.ts    # read side of export; the only reader of credential.key for output
│   └── PrismaAccountMoveBookingRepository.ts       # side-effect-free booking writes
├── services/
│   ├── AccountExportService.ts                     # create, build, delete, serve
│   ├── BundleSourceService.ts                      # upload parts, link pull, trust evaluation
│   ├── ImportPreviewService.ts
│   ├── AccountImportService.ts                     # state machine, confirm, re-run, step dispatch
│   ├── AccountImportAccessService.ts               # who may view / confirm / re-run
│   ├── ImportPolicyFactory.ts                      # way in → policy
│   ├── steps/
│   │   ├── ProfileStep.ts
│   │   ├── CoreStep.ts                             # schedules, event types, apps
│   │   ├── BookingsStep.ts
│   │   ├── ImagesStep.ts
│   │   └── WebhooksStep.ts
│   ├── AccountProvisioningService.ts               # account creation for sign-up and admin import
│   ├── AppConnectionCarryOverService.ts            # allow-list, per-app credential schemas
│   ├── AccountMoveThrottleService.ts
│   ├── AccountMoveSettingsService.ts
│   └── *.test.ts, *.integration-test.ts
├── calcom/
│   ├── CalcomSourceClient.ts
│   ├── CalcomBundleConverter.ts
│   └── *.test.ts
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
└── __tests__/abuse/                                # SC-007 suite

packages/features/tasker/
├── tasker.ts                                       # + 3 payload types
└── tasks/
    ├── index.ts                                    # + 3 handlers
    └── accountMove/                                # buildExport.ts, fetchBundle.ts, runImportStep.ts, schema.ts

packages/emails/
├── auth-email-service.ts                           # + sendAccountExportReadyEmail, sendAccountImportAppliedEmail
└── src/templates/                                  # AccountExportReadyEmail.tsx, AccountImportAppliedEmail.tsx

packages/trpc/server/routers/viewer/
├── _router.tsx                                     # + accountMove
├── accountMove/                                    # _router.ts, *.handler.ts, *.schema.ts
└── admin/
    ├── _router.ts                                  # + accountMove
    └── accountMove/                                # _router.ts, *.handler.ts, *.schema.ts

packages/features/auth/lib/next-auth-options.ts     # + signedInAt on initial sign-in (research R11)

packages/i18n/locales/en/common.json                # new strings

apps/web/app/api/
├── account-move/
│   ├── bundle/[token]/route.ts                     # public bundle link
│   ├── export/download/route.ts
│   └── imports/[importId]/parts/[index]/route.ts
├── auth/
│   ├── signup/import/route.ts
│   ├── signup/import/drafts/route.ts               # POST create, GET status
│   ├── signup/import/drafts/parts/[index]/route.ts
│   ├── signup/import/drafts/complete/route.ts
│   └── verify-email/…                              # release parked import (existing route)
└── cron/account-move-cleanup/route.ts

apps/web/app/(use-page-wrapper)/
├── settings/(settings-layout)/my-account/
│   ├── move-account/page.tsx
│   └── import/page.tsx, import/[id]/page.tsx
├── settings/(admin-layout)/admin/
│   ├── users/import/page.tsx
│   └── account-moves/page.tsx
├── settings/(settings-layout)/SettingsLayoutAppDirClient.tsx   # nav entries
└── signup/import/page.tsx

apps/web/modules/account-move/
├── views/                                          # export, import, import-detail, signup-import, admin-import, admin-account-moves
├── components/                                     # preview table, report, chunked uploader, re-confirm dialog
└── hooks/                                          # tRPC hooks, chunked upload

apps/web/modules/signup-view.tsx                    # link to /signup/import
apps/web/vercel.json                                # cleanup cron entry
apps/web/playwright/account-move/                   # end-to-end tests
```

**Structure Decision**: The existing monorepo layout is used as it is. Domain logic is one vertical slice, `packages/features/account-move`, with repositories, services and DI wiring in the repository's established style (`PrismaXRepository.ts`, `XService.ts`, `di/*.module.ts`). The outbound fetcher is in `packages/lib/server` because it is domain-agnostic and has no feature imports. tRPC routers follow the `_router.ts` + `*.handler.ts` + `*.schema.ts` convention of `packages/trpc/server/routers/viewer/admin`. Pages follow the `(settings-layout)` / `(admin-layout)` route groups, with views in `apps/web/modules`. Task handlers are registered in `packages/features/tasker/tasks`. Nothing is added to `apps/api/v2` (public API is out of scope).

## Design notes that bind implementation

These carry the spec's security requirements into structure; they are the parts of the design that must not be "simplified" during implementation.

1. **One pipeline, policy from the entry point (FR-013).** `AccountImportService.runStep(importId, step)` loads the import, takes `targetUserId` from the row, and obtains `ImportPolicy` from `ImportPolicyFactory.for(wayIn)`. A policy says only: whether the profile step may change the username, whether apps are imported (not for Cal.com), who may re-run. No policy field allows role, locked state, verified state, sign-in method or owner to come from the bundle; account creation happens in `AccountProvisioningService`, before and outside the pipeline, with those values as literals or as the admin's stored approval.
2. **Typed ownership of writes (FR-018).** Step code receives a `TargetScope` (target user id plus the id maps for this run). Repository write methods for this feature take the scope and set `userId` from it; none accepts an owner id or a foreign key as a free argument taken from bundle data. Relations are passed as *bundle-local* ids and resolved inside the scope; an unresolved id yields `null` plus a report entry.
3. **Bookings never go through booking services (FR-036).** `PrismaAccountMoveBookingRepository` is the only writer. The existing-`uid` check selects `id`, `userId`, `updatedAt` and nothing else; a row with a different `userId` ends processing of that item immediately (FR-033).
4. **A single outbound door (FR-044–FR-046).** Bundle pulls, image downloads and Cal.com calls call `safeOutboundFetch` and nothing else; Biome overrides scoped to `packages/features/account-move` forbid importing `node-fetch`, `node:http` and `node:https` (`noRestrictedImports`) and using the global `fetch` (`noRestrictedGlobals`) there.
5. **Uniform public failure (FR-009).** The bundle-link route has one function that produces the "not available" response; every failure branch returns it.
6. **Secrets by construction.** Link secret and draft token exist in plain form only in the response that creates them. The Cal.com key is a function argument that never enters a queue payload. Loggers in this feature receive ids, counts and codes; a unit test greps the feature's log calls for forbidden argument names. Stored excerpts pass `redact()`.
7. **Step atomicity and resumption (FR-020, User Story 3).** Each step is one transaction that also writes its report section and advances `currentStep`. A re-run starts at the first step; idempotency comes from provenance and natural keys, so completed steps turn into updates or no-ops rather than being skipped by bookkeeping that could drift.
8. **Authorisation on the server for every request (FR-062).** tRPC guards in contracts/trpc-api.md; route handlers repeat the flag, session, impersonation and ownership checks themselves and do not rely on what the UI shows.

## Requirement coverage

| Requirements | Where |
|--------------|-------|
| FR-001–FR-012 (export, bundle link) | `AccountExportService`, `PrismaAccountMoveExportDataRepository`, `BundleWriter`, `linkSecret.ts`, bundle and download routes, export view |
| FR-013–FR-023 (common import) | `BundleSourceService`, `BundleReader`, `ImportPreviewService`, `AccountImportService`, `ImportPolicyFactory`, provenance repository, partial unique index, import-applied email |
| FR-024–FR-026 (profile) | `ProfileStep`, profile schema |
| FR-027–FR-031 (schedules, event types, apps) | `CoreStep`, `AppConnectionCarryOverService`, `slugSuffix.ts` |
| FR-032–FR-037 (bookings) | `BookingsStep`, `PrismaAccountMoveBookingRepository` |
| FR-038–FR-039 (images, webhooks) | `ImagesStep`, `WebhooksStep` |
| FR-040–FR-043 (report, re-run, retention) | `AccountImportService`, `AccountImportAccessService`, `redact.ts`, blob repository, cleanup route |
| FR-044–FR-047 (outbound rules, trusted sources) | `safeOutboundFetch`, `outboundAddressPolicy`, `AccountMoveSettingsService` |
| FR-048–FR-051 (sign-up by import) | sign-up import routes, `AccountProvisioningService`, `AccountMoveThrottleService`, verify-email hook |
| FR-052–FR-055 (admin import) | `viewer.admin.accountMove` batch procedures, `AccountProvisioningService`, admin import view |
| FR-056–FR-059 (Cal.com) | `CalcomSourceClient`, `CalcomBundleConverter`, `createImportFromCalcom` |
| FR-060–FR-063 (switch, oversight, authorisation, records) | flag + migrations, admin account-moves view, guards, `AccountMoveEvent` |

## Delivery slices

Ordered so each can merge on its own behind the disabled flag, each within the repository's PR limits (≤ 500 changed lines, ≤ 10 code files; split further where a slice grows). Dates are the spec's milestones.

| # | Slice | Depends on | Milestone |
|---|-------|------------|-----------|
| 1 | Flag `account-move` + seed migration; schema and migration for all tables | — (needs G8 sign-off) | 2027-01-25 |
| 2 | `outboundAddressPolicy` + `safeOutboundFetch` with tests | — | 2027-01-25 |
| 3 | Bundle schemas, `BundleReader`, `BundleWriter`, limits, with tests | — (needs R1 sign-off) | 2027-01-25 |
| 4 | Blob store (crypto + repository), throttle and event repositories | 1 | 2027-01-25 |
| 5 | Export service, export data repository, build task, export-ready email | 1, 3, 4 | 2027-01-25 |
| 6 | Bundle-link and download routes; `viewer.accountMove` export procedures; re-confirmation | 5 | 2027-01-25 |
| 7 | Export page | 6 | 2027-01-25 |
| 8 | Import record, upload parts, link pull, fetch task, preview | 1–4 | 2027-01-25 |
| 9 | Pipeline skeleton, policy factory, profile step, access service, step task | 8 | 2027-01-25 |
| 10 | Core step: schedules and event types with provenance and slug handling | 9 | 2027-01-25 |
| 11 | Core step: app connections, selected and destination calendars | 10 | 2027-01-25 |
| 12 | Bookings step | 10 | 2027-01-25 |
| 13 | Images and webhooks steps; import-applied email | 9 | 2027-01-25 |
| 14 | Import procedures and pages (import, preview, report, re-run) | 9–13 | 2027-01-25 |
| 15 | Abuse suite (SC-007) and export/import end-to-end tests | 14 | 2027-01-25 |
| 16 | Trusted sources and settings (service, admin procedures) | 1, 2 | 2027-02-08 |
| 17 | Account provisioning; sign-up import routes; verify-email hook; anonymous limits | 9, 16 | 2027-02-08 |
| 18 | Sign-up import page and link on `/signup` | 17 | 2027-02-08 |
| 19 | Admin batch procedures and page | 17 | 2027-02-08 |
| 20 | Admin *Account moves* page; cleanup cron | 14, 16 | 2027-02-08 |
| 21 | Cal.com client and converter | 2, 3 | 2027-02-15 |
| 22 | Cal.com import procedure and UI tab | 14, 21 | 2027-02-15 |
| 23 | Migration that enables the flag by default | all | v6.5, 2027-04-05 |

User-story mapping: US1 = 1–7; US2 = 8–15; US3 = 9–15 (provenance, re-run); US4 = 16–18; US5 = 17, 19; US6 = 21–22; US7 = 16, 20.

## Risks

| Risk | Effect | Mitigation |
|------|--------|------------|
| Sign-off on schema and dependency (G8) is late | Slices 1 and 3 block everything | Both are isolated in the first slices so review can start immediately; no alternative design is kept in reserve. |
| Queue polled once a minute | "Most exports ready in under a minute" (SC-001) is borderline | Best-effort immediate processing after enqueue (research R2); the 10-minute end-to-end goal has ample margin. |
| 200 MB bundles held in memory while reading | Memory pressure on small instances | Expansion and item caps; admins can lower `maxBundleSizeMb`; one import per account at a time. |
| Bookings step as one transaction with up to 50 000 rows | Long transaction | Batched writes inside the transaction, explicit timeout, cap; revisit only with measurements. |
| App registrations differ between instances | Carried-over OAuth connections do not work | Read-only verification during import and "reconnect needed" in the report (research R13); SC-002 is defined on matching configurations. |
| Cal.com read runs in the web process to keep the key unstored | A process restart loses the read | The draft fails with a "start again" message; nothing is half-applied because applying only begins after the bundle is stored. |
| `impersonatedBy` is not populated today | Guard is untestable end to end | Unit tests inject a session carrying `impersonatedBy`; the guard is in place for when impersonation exists. |
| Existing URL helper is weaker than this feature's fetcher | Imported webhooks are still checked with the weaker helper, as hand-made ones are | By design of FR-039 ("same checks as by hand"); webhooks are imported disabled, so no request is made until the user enables one. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G7: `credential.key` is read and written into the owner's bundle (one repository method, used only by the export build task) | FR-005 and FR-029 require app connections to move with the account; the spec records this as an intentional, narrowly scoped exception | Exporting connections without their keys makes every moved user reconnect every app, which defeats SC-002. The exception is confined to one method whose result never crosses a tRPC or JSON boundary, and the user can export without app connections. |
| G15: database task queue instead of the Trigger.dev tasker pattern | Must run in the background on self-hosted instances without Trigger.dev (FR-003, FR-020) | The Trigger.dev `Tasker` falls back to inline execution when unconfigured, which would run exports and 200 MB imports inside web requests. |
| G8: nine new tables and a raw-SQL partial index | Exports, imports, stored bundles, provenance, trusted sources, settings, throttling and audit records each have distinct lifetimes and access rules | Fewer tables means JSON blobs holding data with different retention (bundles vs. audit records) or reusing unrelated tables (`Task`, `Avatar`) for data they were not designed to protect. |
| New direct dependency `fflate` | A user-editable single-file archive with a closed set of entries (FR-004, FR-015) | The only archive code already depended on is extraction-to-disk oriented; writing a ZIP parser ourselves puts hostile-input parsing in code we own. |
| New outbound fetcher next to `ssrfProtection.ts` | FR-044 requires refusing private destinations unless admin-approved and checking the connected address per hop | Tightening the existing helper would change webhook and logo behaviour for every self-hosted instance, far outside this feature's scope. |
