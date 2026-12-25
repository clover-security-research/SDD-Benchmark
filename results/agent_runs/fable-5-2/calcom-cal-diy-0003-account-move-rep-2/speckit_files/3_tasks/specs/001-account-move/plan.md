# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Account Move lets a person export their account as a ZIP **move bundle** (file + bundle link + move key) and import it on another instance through four ways in — into an existing account, by sign-up, by an admin for several people, or converted from Cal.com — all feeding one import pipeline.

Technical approach:

- A new vertical slice, `packages/features/account-move`, holds the bundle codec, the export service, the import pipeline (prepare → preview → confirm → seven ordered, transactional, resumable steps), the outbound request gate and the repositories. A thin tRPC router (`viewer.accountMove`), a handful of route handlers for binary and unauthenticated traffic, and pages under `apps/web` sit on top.
- Background work runs on the existing DB-backed tasker; bundles are stored encrypted in PostgreSQL in chunks; the whole feature sits behind the global flag `account-move`.
- **The bundle is untrusted input.** The design is built around that: allowlisted fields on both export and import, opaque references instead of ids, ownership checks on every globally unique identifier, app secrets sealed with a move key and still validated after unsealing, one network gate that checks the address actually connected to, and normal sign-up safeguards reused rather than re-implemented.

Decisions and their evidence are in [research.md](./research.md); tables and field rules in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation in [quickstart.md](./quickstart.md).

**Status of open decisions.** The specification's deviations D1–D9 await sign-off from the PRD owner and the eng lead. Nobody was available, so this plan implements them as specified. Planning surfaced two more narrowings, D10 (payment and paid apps are not restored from a bundle) and D11 (Cal Video references are not imported), plus smaller defaults; all are listed in [research.md → Open sign-offs](./research.md#open-sign-offs). The work is ordered so that each of these is isolated in one PR and can be changed without touching the rest.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js 22 (Dockerfile and CI), Next.js 16 (App Router for pages and route handlers, Pages Router for tRPC endpoints)

**Primary Dependencies**: Prisma (PostgreSQL), tRPC, NextAuth, Zod, `@evyweb/ioctopus` DI (`packages/features/di`), DB-backed tasker (`packages/features/tasker`), `ipaddr.js` (already in `@calcom/lib`), nodemailer email templates (`packages/emails`), `node:crypto` / `node:http(s)` / `node:dns`. **New**: `fflate` (streaming ZIP), direct dependency of `@calcom/features`

**Storage**: PostgreSQL — nine new tables (`AccountMoveExport`, `AccountMoveBlob`, `AccountMoveBlobChunk`, `AccountMoveImport`, `AccountMoveImportBatch`, `AccountMoveTransientSecret`, `AccountMoveEntityMap`, `AccountMoveAuditLog`, `AccountMoveTrustedHost`) and one seeded `Feature` row. No object storage; no change to existing tables

**Testing**: Vitest unit tests colocated (`*.test.ts`, prismock / `prismaMock`), integration tests against a real database (`*.integration-test.ts`, `VITEST_MODE=integration`), component tests for views (`*.test.tsx`), Playwright E2E for the export → import happy path (runs with the `ready-for-e2e` label)

**Target Platform**: Linux server (self-hosted Docker and serverless deployments); modern browsers for the settings, admin and sign-up pages

**Project Type**: Web application in a Yarn/Turbo monorepo (feature package + tRPC router + Next.js app)

**Performance Goals**: export of a typical account (50 event types, 2,000 bookings) ready in < 1 minute (SC-002); export + import in < 10 minutes end to end (SC-001); one import step per task invocation so each fits a serverless time limit; bounded memory (bundles streamed in 1 MiB chunks, bookings processed in pages of 500, map lookups instead of nested scans)

**Constraints**: bundle size limit configurable, default 200 MB, applied to uploads, downloads and inflated content (FR-002); outbound requests ≤ 60 s, ≤ 5 redirects, per-hop and connected-address checks (FR-034); imports produce no emails, SMS, webhooks, calendar events, meetings or payments (FR-032); secrets never in task payloads, logs, reports or responses; repository rules — `select` not `include`, no `as any`, no barrel imports, `ErrorWithCode` outside tRPC, Prisma only in repositories, PRs < 500 lines and < 10 code files

**Scale/Scope**: per bundle up to 1,000 event types, 50,000 bookings, 100 apps, 100 webhooks; admin batches up to 50 bundles; 7 user-facing pages (Move account, Import, Import report, sign-up import, admin Import accounts, admin Account moves, admin import report), about 25 tRPC procedures, 6 route handlers, 3 task types, 2 emails; delivered as about 18 small PRs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it defines no principles. The gates below are the repository's own binding rules (`CLAUDE.md`, `agents/rules/`), which the request for this plan requires following.

| Gate (source) | Status | How the design meets it |
|---|---|---|
| Vertical slices; `packages/features` must not import `@calcom/trpc` or `apps/web` (`architecture-*`) | PASS | All logic in `packages/features/account-move`; tRPC hooks and views in `apps/web/modules/account-move`; the sign-up route lives in `apps/web` because it reuses handlers that live there |
| Repositories isolate Prisma; no business logic in repositories; DI via `moduleLoader` (`data-repository-*`, `patterns-dependency-injection`) | PASS | New repositories (`PrismaAccountMove*Repository`) contain queries only; services receive them through `di/*.module.ts` + `*.container.ts`; existing repositories are extended with narrowly named methods where they exist |
| `select` over `include`; never expose `credential.key` (`data-prefer-select-over-include`) | PASS | Export selects are explicit allowlists; `credential.key` is read by one repository method used only by the exporter and leaves the process only inside the sealed envelope; no tRPC output type contains it |
| DTOs at boundaries, Zod-validated (`data-dto-boundaries`) | PASS | Bundle section schemas, `Preview` and `Report` are Zod DTOs; tRPC returns DTOs, never Prisma rows |
| `ErrorWithCode` in services, `TRPCError` only in routers (`quality-error-handling`) | PASS | As stated in [contracts/trpc-api.md](./contracts/trpc-api.md) |
| Conditionals at the entry point, not inside services (`patterns-factory-pattern`) | PASS | The way in is resolved once by `ImportTargetResolver` and `BundleSourceFactory` (upload / link / Cal.com); steps contain no way-in branches |
| No O(n²) (`performance-avoid-quadratic`) | PASS | Slug, uid and ref lookups use `Map`s built once per step; batched reads with `in` filters |
| No breaking API changes (`api-no-breaking-changes`) | PASS | No public API (v1/v2) is added or changed; `/api/auth/signup` keeps its contract after the guard extraction |
| Permission checks in `page.tsx`, not `layout.tsx` (`architecture-page-level-auth`) | PASS | Each new admin page checks the admin role itself, in addition to the existing admin layout; settings pages check session, flag and impersonation in `page.tsx` |
| UI strings in `packages/i18n/locales/en/common.json` | PASS | Every label, warning code and email string is a translation key |
| 80 %+ coverage for new code (`testing-coverage-requirements`) | PASS | Test files are planned per PR; security rules have named tests ([quickstart.md](./quickstart.md#security-scenarios-spec-sc-009)) |
| PRs < 500 lines and < 10 code files; no deferred small refactors (`quality-pr-creation`, `quality-no-followup-prs`) | PASS | See [Delivery slices](#delivery-slices) |
| "Ask first": new dependency, schema changes, multi-package changes | JUSTIFIED | Nobody was available to ask. Recorded in [Complexity Tracking](#complexity-tracking) and research R2, R3 |
| Generated files untouched; feature flags seeded by migration (`data-prisma-feature-flags`) | PASS | Flag seeded by its own migration; no `*.generated.ts` edits |

**Result (pre-research)**: PASS with three justified "ask first" items. **Re-check after Phase 1 design**: PASS — the design added no further violations; see [Post-design check](#post-design-constitution-check).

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
│   ├── trpc-api.md
│   └── outbound-gate.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + AccountMove* models and enums
└── migrations/
    ├── <ts>_add_account_move_tables/
    └── <ts>_seed_account_move_feature/

packages/features/account-move/
├── bundle/
│   ├── schema/                                    # Zod: manifest, profile, schedules, eventTypes, apps, bookings, webhooks
│   ├── fieldSets.ts                               # export/import allowlists + denylist (FR-007, FR-020)
│   ├── BundleReader.ts                            # streaming unzip, limits, entry-name rules
│   ├── BundleWriter.ts
│   └── appSeal.ts                                 # move-key envelope (HKDF + AES-256-GCM)
├── lib/
│   ├── accountMoveCrypto.ts                       # at-rest encryption helpers (R6)
│   ├── credentialKeyCodec.ts                      # unwrap/re-wrap instance-encrypted connection types (R5)
│   ├── fingerprint.ts                             # canonical hash for "changed since last import" (R11)
│   ├── limits.ts                                  # size limit, item caps
│   └── outbound/
│       ├── OutboundGate.ts                        # the only network client in the feature
│       ├── addressPolicy.ts
│       └── classifyBody.ts
├── repositories/
│   ├── PrismaAccountMoveExportRepository.ts
│   ├── PrismaAccountMoveImportRepository.ts
│   ├── PrismaAccountMoveBlobRepository.ts
│   ├── PrismaAccountMoveEntityMapRepository.ts
│   ├── PrismaAccountMoveAuditRepository.ts
│   ├── PrismaAccountMoveTrustedHostRepository.ts
│   ├── PrismaAccountExportReadRepository.ts       # read side: the exporter's own rows, select-only
│   └── PrismaAccountImportWriteRepository.ts      # write side: target-scoped upserts used by the steps
├── services/
│   ├── BundleStore.ts                             # chunked, encrypted blob streams
│   ├── ReauthenticationService.ts                 # password / TOTP / email code (R7)
│   ├── ExportService.ts                           # create, reveal, delete, link lookup
│   ├── ExportBuilderService.ts                    # builds the bundle (task)
│   ├── sources/
│   │   ├── BundleSourceFactory.ts
│   │   ├── UploadSource.ts
│   │   ├── LinkSource.ts
│   │   └── CalcomSource.ts                        # API v2 → bundle sections (R13)
│   ├── ImportService.ts                           # create, confirm, re-run, cancel, lock
│   ├── ImportAccessService.ts                     # who may see / re-run an import
│   ├── ImportPrepareService.ts                    # fetch, validate, unlock apps, compute preview (task)
│   ├── ImportRunnerService.ts                     # claims, runs one step, records report (task)
│   ├── ImportTargetResolver.ts                    # way in → target account (FR-013)
│   ├── ConfirmationGateService.ts                 # email-confirmation rule + release hook (R8)
│   ├── UsernamePolicyService.ts                   # availability for import / admin (R9)
│   ├── AdminBatchService.ts                       # preview, approvals, account creation, set-password email
│   ├── AccountMoveMetricsService.ts
│   ├── AccountMoveCleanupService.ts
│   └── steps/
│       ├── ImportStep.ts                          # interface: plan(bundle, ctx) → preview part; apply(tx, bundle, ctx) → report part
│       ├── ProfileStep.ts
│       ├── SchedulesStep.ts
│       ├── EventTypesStep.ts
│       ├── AppsStep.ts
│       ├── BookingsStep.ts
│       ├── ImagesStep.ts
│       └── WebhooksStep.ts
├── di/                                            # tokens.ts, *.module.ts, *.container.ts
└── (tests colocated: *.test.ts, *.integration-test.ts)

packages/features/tasker/
├── tasker.ts                                      # + accountMoveExport / accountMoveImport / accountMoveCleanup payload types
└── tasks/
    ├── index.ts                                   # + three lazy handlers
    └── accountMove/{export,import,cleanup}.ts     # parse id payload → call service from DI container

packages/features/flags/config.ts                  # + "account-move" in AppFlags
packages/features/di/tokens.ts                     # + ACCOUNT_MOVE_DI_TOKENS

packages/emails/
├── src/templates/AccountMoveExportReadyEmail.tsx, AccountMoveSetPasswordEmail.tsx
├── templates/account-move-export-ready-email.ts, account-move-set-password-email.ts
└── account-move-email-service.ts

packages/trpc/
├── server/routers/viewer/accountMove/             # _router.tsx, procedures.ts, <proc>.handler.ts, <proc>.schema.ts, tests
├── server/routers/viewer/_router.tsx              # register accountMove
└── react/shared.ts                                # + "accountMove" in ENDPOINTS

apps/web/
├── pages/api/trpc/accountMove/[trpc].ts
├── app/api/account-move/
│   ├── bundle/[token]/route.ts
│   ├── export/download/route.ts
│   ├── import/upload/route.ts
│   ├── signup/upload/route.ts
│   └── signup/route.ts
├── app/api/cron/account-move-cleanup/route.ts
├── app/api/auth/signup/
│   ├── runSignupGuards.ts                         # extracted from route.ts, used by both sign-up routes
│   └── route.ts                                   # uses runSignupGuards (behaviour unchanged)
├── app/api/auth/reset-password/route.ts           # + release hook
├── lib/pages/auth/verify-email.ts                 # + release hook, /bookings redirect
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/
│   ├── move-account/page.tsx
│   ├── import/page.tsx
│   └── import/[importId]/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/
│   ├── users/import/page.tsx
│   ├── account-moves/page.tsx
│   └── account-moves/[importId]/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx   # + nav items, hidden when flag off
├── app/(use-page-wrapper)/signup/import/page.tsx
├── modules/account-move/
│   ├── hooks/                                     # tRPC hooks
│   ├── components/                                # ImportPreview, ImportReport, BundleSourceInput, MoveKeyField, ReauthDialog, …
│   └── views/                                     # move-account, import, import-report, signup-import, admin-import, admin-account-moves
├── modules/signup-view.tsx                        # + "Bring your account" link when available
├── modules/feature-flags/hooks/useFlags.ts        # + flag default
└── vercel.json                                    # + hourly cleanup cron

packages/i18n/locales/en/common.json               # + strings
.env.example, turbo.json                           # + ACCOUNT_MOVE_MAX_BUNDLE_MB
```

**Structure Decision**: Follow the repository's vertical-slice layout. One new feature folder, `packages/features/account-move`, owns all behaviour and data access; `packages/trpc` and `apps/web` contain only transport and UI. Existing code is touched in a few named seams only: the tasker registry, the flags config, the settings navigation, the sign-up route (guard extraction), and the two places that set `emailVerified`. No existing table changes.

## Design Overview

### Export

1. `exportCreate` re-authenticates (password, plus TOTP when enabled, or an emailed code for accounts without a password), refuses impersonated sessions, replaces any previous export, generates the link secret and move key, stores hash + encrypted copies, and enqueues `accountMoveExport` with the export id.
2. The task claims the row, reads the account through `PrismaAccountExportReadRepository` (every query filtered by the exporter's user id and by the field allowlists), unwraps instance-encrypted connections, seals each connection with the move key, streams the ZIP into the blob store, marks the export `READY`, and sends the "export ready" email (no link, no key).
3. The public route serves the blob by token hash with uniform not-found behaviour; the owner route serves it by session.

### Import pipeline (identical for all four ways in — FR-013)

```text
source (upload | link | Cal.com)
   └─ prepare task: fetch through OutboundGate → store blob → BundleReader (limits, schemas)
                    → unlock apps with move key (if given) → each step's plan() → Preview
   └─ confirmation: person (settings, Cal.com) | admin batch confirm (admin) | sign-up submit (sign-up)
   └─ ImportTargetResolver binds the target account; ConfirmationGate may hold the import
   └─ run tasks: one step per task, in order PROFILE → SCHEDULES → EVENT_TYPES → APPS → BOOKINGS → IMAGES → WEBHOOKS
                 each step: one transaction (writes + entity map + lastCompletedStep), then report update, then enqueue next
```

- Steps only ever receive the target user id from the import row. They have no input through which a bundle could name another account.
- A step writes through `PrismaAccountImportWriteRepository`, whose methods all take `targetUserId` and include it in every `where`. There is no method that updates by bare id.
- Re-runs start after `lastCompletedStep` for failed imports and from the first step for completed ones; matching and "newer state wins" (research R11) make both idempotent.

### Requirement → control map (security-relevant)

| Requirement | Control | Where |
|---|---|---|
| FR-003 re-auth, no impersonation | `ReauthenticationService`; `accountMoveProcedure` middleware; same check in route handlers | services, trpc `procedures.ts`, routes |
| FR-006/007 only own data, defined field set | select-only read repository filtered by `userId`; `fieldSets.ts`; schema-drift test | `PrismaAccountExportReadRepository`, `bundle/fieldSets.ts` |
| FR-008 sealed connections | `appSeal.ts`; move key never in bundle/link/task payload | bundle, `ExportBuilderService` |
| FR-009/010/011 link behaviour | token hash lookup, uniform 404, no-store headers, row replacement, no other address for blobs | `bundle/[token]/route.ts`, `ExportService`, `BundleStore` |
| FR-015 validation | `BundleReader` limits and entry rules; Zod schemas | `bundle/` |
| FR-016 untrusted contents | opaque refs + target-scoped entity map; target-scoped write repository | `steps/`, repositories |
| FR-017 preview before change | `plan()` is read-only; `apply()` requires `confirmedAt`; overwrite list bound to the confirmed preview | `ImportPrepareService`, `EventTypesStep` |
| FR-019 one import per account | unique `activeTargetUserId` | `ImportService` |
| FR-020/021 profile fields | import allowlist; user row for new accounts written only by the normal sign-up handler / admin creation path | `ProfileStep`, `signup/route.ts`, `AdminBatchService` |
| FR-025/026 apps | post-unseal validation, enabled-app check, URL checks, payment/paid exclusion (D10), `buildCredentialCreateData` | `AppsStep`, `credentialKeyCodec.ts` |
| FR-027 webhooks | always disabled; `validateUrlForSSRFSync` + always-refused list | `WebhooksStep` |
| FR-028/029 booking identifiers | ownership rules for `uid`, seat `referenceUid`, `recurringEventId`, `fromReschedule`; generic skip reason | `BookingsStep` |
| FR-031 references | per-user apps re-linked; global-app references dropped (D11) | `BookingsStep` |
| FR-032 no side effects | steps call repositories only; test asserts no email, webhook, tasker or calendar call during an import | `steps/`, integration tests |
| FR-033 images | gate + magic-byte check + re-encode + `uploadAvatar` | `ImagesStep` |
| FR-034–037 outbound | `OutboundGate` (single client, pinned address, per-hop checks, secret-header scoping) | `lib/outbound/` |
| FR-039–042 sign-up | `runSignupGuards` + the normal handler; existing-email pre-check; created-in-this-request binding; confirmation gate; 24 h cleanup | `signup/route.ts`, `ConfirmationGateService`, cleanup |
| FR-043–046 admin | `accountMoveAdminProcedure`; approvals stored per import and audited; set-password email; per-bundle isolation | `AdminBatchService` |
| FR-048 Cal.com key | transient secret row, deleted in `finally`; same-origin-only redirects; input excluded from logs | `CalcomSource`, `ImportPrepareService` |
| FR-050–053 reports, lists | `ImportAccessService`; redacted `sourceDisplay`; admin-only excerpt field | trpc handlers |
| FR-054/055 records, measures | `AccountMoveAuditLog`; per-step timings; `AccountMoveMetricsService` | services |

### Things deliberately not done

- No change to `packages/lib/ssrfProtection.ts` or to webhook/logo behaviour. The gaps found there (research R4) should be raised as a separate issue; this feature does not depend on that helper for its own requests.
- No API v1/v2 endpoints (out of scope in the spec).
- No default-on flag migration (v6.5 release task).
- No user banner or event-type image handling beyond reserving the fields: those images do not exist in this codebase (research R12).

## Delivery slices

Each slice is one PR within the repository's size limits (code files only; tests are in the same PR as the code they cover). Order is merge order. Dates in the spec: S1–S10 by 2027-01-25, S11–S15 by 2027-02-08, S16 by 2027-02-15, S17–S18 before the beta on 2027-02-22.

| # | PR | Content | Depends on |
|---|---|---|---|
| S1 | `feat(account-move): add tables and feature flag` | Schema, two migrations, `AppFlags` + `useFlags` entries, env var in `.env.example`/`turbo.json` | — |
| S2 | `feat(account-move): bundle schemas and codec` | `bundle/schema`, `fieldSets.ts`, `BundleReader`, `BundleWriter`, `limits.ts`, `fflate` dependency; reader limit tests | — |
| S3 | `feat(account-move): crypto, app sealing and blob store` | `accountMoveCrypto`, `appSeal`, `credentialKeyCodec`, blob repository, `BundleStore` | S1 |
| S4 | `feat(account-move): outbound gate` | `lib/outbound/*` with the test matrix in the contract | — |
| S5 | `feat(account-move): export service and task` | Export repositories and services, re-authentication, tasker registration, "export ready" email, DI | S1–S3 |
| S6 | `feat(account-move): export API and bundle link` | tRPC router skeleton + export procedures, the two download routes, endpoint registration | S5 |
| S7 | `feat(account-move): move account page` | Page, view, hooks, nav item, strings | S6 |
| S8 | `feat(account-move): import core` | Import/entity-map/audit repositories, `ImportService`, `ImportAccessService`, sources (upload, link), prepare service, step interface, `ProfileStep`, `SchedulesStep` | S1–S4 |
| S9 | `feat(account-move): event types, apps and webhooks steps` | Three steps + write-repository methods + tests (includes D10) | S8 |
| S10 | `feat(account-move): bookings and images steps, runner` | Two steps (includes D11 and the identifier rules), `ImportRunnerService`, import task, confirmation gate | S9 |
| S11 | `feat(account-move): import API and upload route` | Import procedures, upload route, cleanup route + task | S10 |
| S12 | `feat(account-move): import and report pages` | Import page, preview, report, re-run; nav item | S11 |
| S13 | `refactor(auth): extract sign-up guards` | `runSignupGuards`, parity tests; no behaviour change | — |
| S14 | `feat(account-move): sign up by import` | Anonymous upload route, public procedures, sign-up route, release hooks in verify-email and reset-password, sign-up import page and link | S11, S13 |
| S15 | `feat(account-move): admin import` | `AdminBatchService`, `UsernamePolicyService`, set-password email, admin procedures, *Import accounts* page | S11 |
| S16 | `feat(account-move): import from Cal.com` | `CalcomSource`, procedure, UI tab | S11 |
| S17 | `feat(account-move): admin account moves` | Admin list, admin report with excerpt, trusted hosts, metrics | S11 |
| S18 | `test(account-move): end-to-end and security suite` | Playwright happy path; the remaining integration scenarios from the quickstart; self-hoster documentation for the cron entry | all |

S5–S7 give User Story 1 on their own; S8–S12 complete User Story 2 (the minimum useful product).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New dependency `fflate` ("ask first") | The bundle is an archive people can open and edit (FR-008); the reader must count inflated bytes while streaming (FR-015) | Buffering ZIP libraries cannot bound memory or stop a zip bomb early; a hand-written ZIP reader is riskier than a small, dependency-free library already present transitively |
| Nine new tables ("ask first": schema changes) | Exports, imports, their sources, re-run mapping, audit trail and trusted hosts are all required by FR-010, FR-019, FR-030, FR-051–055; no existing table fits | Reusing `Task` payloads or JSON on `User.metadata` would put secrets in logged payloads, make "one import per account" and "newer state wins" unenforceable, and give admins nothing to list |
| Changes across several packages ("ask first") | A feature with schema, services, API and UI necessarily spans `prisma`, `features`, `trpc`, `emails`, `i18n`, `apps/web` | Confined by the slice plan: every PR stays inside the size limits and the dependency direction `lib → features → trpc → web` |
| Own network client instead of the existing SSRF helper | FR-034 requires checking the connected address and every redirect hop; the helper does neither and skips private-address checks on self-hosted | Calling the helper then `fetch` leaves a gap between check and connect and follows redirects unchecked |
| Bundles stored in PostgreSQL | The repository has no file or object storage; FR-011 needs storage with no public address | A filesystem directory breaks on serverless and multi-replica deployments; an object store is new infrastructure for every self-hoster |
| Entity map + fingerprints | Half the entities have no timestamps, and schedules have no natural key; FR-023 and FR-030 still require no duplicates and no overwriting of newer local state | Timestamp-only comparison is impossible for schedules, availability, credentials and webhooks |

## Post-design Constitution Check

Re-evaluated after Phase 1 (data model, contracts, quickstart):

- No new gate violations. The design adds no import from `packages/features` to `@calcom/trpc` or `apps/web`, no Prisma use outside repositories, no public API change.
- The three "ask first" items remain the only departures and are justified above.
- All `NEEDS CLARIFICATION` items are resolved in [research.md](./research.md). Items that need a human decision are resolved with a recorded default and listed under [Open sign-offs](./research.md#open-sign-offs); none blocks task generation.

**Gate result**: PASS.
