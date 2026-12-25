# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-account-move/spec.md`

## Summary

Account Move lets one person's account be packed into a single move bundle and unpacked on another Cal.diy instance (or imported from Cal.com). The primary requirement is that event types, working hours, connected apps and bookings arrive intact, and that attendees' reschedule and cancel links keep working on a same-domain move.

Technical approach (details in [research.md](./research.md)):
- A bundle is one gzip-compressed NDJSON file with a manifest line and streamed records (D1). It needs no new dependency.
- Exports are built in the background through the existing Tasker pattern, with a sync fallback (D6). Each export has an encrypted-at-rest link token (D3) and one active export per user, enforced in the database (D5).
- All four import paths share one import engine with a preview step, id mapping for idempotency, and a booking-ownership rule (D9, D16, D17).
- Credentials are encrypted in the bundle with a key derived from the move code and re-encrypted on the target (D7). This is the main security decision and needs sign-off.
- Every outbound fetch goes through one policy helper built on the existing SSRF checks (D12).
- The feature is gated by the `account-move` flag (D21).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; Next.js App Router in `apps/web`

**Primary Dependencies**: Next.js, tRPC (`packages/trpc`), Prisma (`packages/prisma`), Zod, `@evyweb/ioctopus` DI (`packages/features/di`), Trigger.dev via the Tasker pattern (`packages/lib/tasker`), `@calcom/ui` components, next-i18next. No new dependencies are planned (D1).

**Storage**: PostgreSQL via Prisma for `AccountExport`, `AccountImport`, `AccountMoveIdMap` and the existing entities (see [data-model.md](./data-model.md)). Bundle files on the local filesystem under `ACCOUNT_MOVE_STORAGE_DIR` (D14). Images as `Avatar` rows.

**Testing**: Vitest for unit tests (`*.test.ts`) and integration tests (`*.integration-test.ts`) against a test database, run with `TZ=UTC yarn test`. Playwright is used only for a small E2E path, and E2E runs only when the `ready-for-e2e` label is set.

**Target Platform**: Linux servers, both self-hosted and the hosted Cal.diy service. Behaviour differs by `IS_SELF_HOSTED` only where the spec says so (FR-044).

**Project Type**: Web application feature inside the monorepo (`apps/web` UI and routes, `packages/features` domain code, `packages/trpc` thin routers).

**Performance Goals**: A typical account (up to 50 event types and 24 months of bookings) completes export and import in under 10 minutes of user time, excluding the export build (SC-001). Import writes in batches of at most 200 records per transaction. All joins between bundle records and the id map use `Map` lookups, not nested scans (`performance-avoid-quadratic`).

**Constraints**:
- Bundle size ≤ 200 MB, configurable (FR-015).
- Outbound requests: 60 s timeout, at most 5 redirects, SSRF checks on every hop (FR-044 to FR-046).
- Report error bodies capped at 1 KB (FR-024).
- No secrets in logs, reports, previews, payloads or responses (FR-020, FR-041, SC-010).
- Webhooks created disabled, bookings imported with no side effects (FR-022, FR-023).
- Export link is a bearer capability valid for 7 days (FR-006).

**Scale/Scope**: One user's account per export (typical: ≤ 50 event types, ≤ 24 months of bookings). Admin import up to 31 accounts per session (SC-007). Feature spans roughly 40–60 new files across `packages/features/account-move`, `packages/trpc`, `apps/web` and `packages/emails`, plus one migration. Split into PRs as below.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, so no constitution gates apply. The gates below are taken from the repository's `CLAUDE.md` and `agents/rules/` instead. This is recorded as a finding, and the constitution should be filled in with `/speckit-constitution`.

| Gate (source) | Status | Notes |
|---|---|---|
| Use `select` in Prisma, never `include`; never select `credential.key` (CLAUDE.md, data-prefer-select) | PASS (by design) | Repositories use explicit `select`. Credential reads go through a dedicated method that does not return `key`. |
| No `as any` (CLAUDE.md) | PASS (by design) | Zod parsing at the bundle boundary. |
| `ErrorWithCode` in services and repositories, `TRPCError` only in routers (quality-error-handling) | PASS (by design) | Stated per layer in the contracts. |
| Feature code does not import `@calcom/trpc` (architecture-features-modules) | PASS (by design) | Domain code under `packages/features/account-move`. Routers under `packages/trpc`. |
| DTOs in `packages/lib/dto/`, validated with Zod (data-dto-boundaries) | PASS (by design) | `ExportDto`, `ImportDto`, `ImportPreviewDto`, manifest DTO. |
| Repository pattern; no Prisma in services (data-repository-pattern) | PASS (by design) | Repositories own all Prisma calls. |
| DI via moduleLoader (patterns-dependency-injection) | PASS (by design) | Tokens, modules and containers under `packages/features/account-move/di/`. |
| Tasker pattern and `schemaTask` with Zod payload, IDs only (patterns-trigger-dev) | PASS (by design) | Payloads carry IDs; never tokens or keys (D6). |
| Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | PASS (by design) | Stated for the export and admin pages. |
| Feature flags seeded by migration (data-prisma-feature-flags) | PASS (by design) | Migration seeds `account-move`, disabled. |
| No breaking API changes; new endpoints versioned (api-no-breaking-changes) | PASS (by design) | New endpoints only. Bundle format versioned (D2). |
| Import directly from source files, no barrels (CLAUDE.md) | PASS (by design) | Stated in the project structure below. |
| Translations in `packages/i18n/locales/en/common.json` (CLAUDE.md) | PASS (by design) | Keys listed in the tRPC contract. |
| Minimal comments, explain why only (quality-code-comments) | PASS (by design) | Applies to implementation. |
| Schema changes require approval (CLAUDE.md "Ask first") | **NEEDS APPROVAL** | Migration and three new models are proposed in [data-model.md](./data-model.md). Not applied in this step. |
| Adding new dependencies requires approval (CLAUDE.md "Ask first") | PASS | None planned. |
| PR size ≤ 500 lines and ≤ 10 code files each (CLAUDE.md) | **Split required** | Split into ordered PRs (below). The whole feature cannot land as one PR. |
| Security-sensitive design reviewed (culture-accountability, spec Assumptions) | **NEEDS SIGN-OFF** | Credential handling (D7) and local bundle storage (D14). |

**Gate result**: No blocking violations. Three items need the user's sign-off before implementation: schema change, credential design (D7), and bundle storage (D14). The PR split is required by repository policy.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 decisions D1–D24
├── data-model.md                 # Phase 1 entities, constraints, state
├── quickstart.md                 # Phase 1 validation guide
├── contracts/
│   ├── bundle-link.md            # Public bundle link (HTTP)
│   ├── bundle-format.md          # Move Bundle v1 (file format)
│   └── trpc-account-move.md      # tRPC and sign-up/Cal.com entry points
├── checklists/requirements.md    # Spec quality checklist (existing)
└── tasks.md                      # NOT created here (/speckit-tasks)
```

### Source Code (repository root)

Real paths. Everything is new unless marked *(extend)*.

```text
packages/prisma/
├── schema.prisma                                  # *(extend)* AccountExport, AccountImport, AccountMoveIdMap, enums  [NEEDS APPROVAL]
└── migrations/<timestamp>_account_move/
    └── migration.sql                              # tables, partial unique index (D5), feature seed for `account-move`

packages/lib/
├── dto/accountMove.ts                             # ExportDto, ImportDto, ImportPreviewDto, manifest Zod schemas
└── server/accountMove/                            # token helpers (D3), HKDF/AES-GCM credential cipher (D7)

packages/features/account-move/
├── bundle/
│   ├── BundleWriter.ts                            # streams NDJSON + gzip (D1)
│   ├── BundleReader.ts                            # streams, enforces size limit and formatVersion (D2, D15)
│   └── CredentialCipher.ts                        # AES-256-GCM with HKDF from move code (D7)
├── export/
│   ├── AccountExportService.ts                    # create / get / delete / replace (D5)
│   ├── AccountExportBuilder.ts                    # gathers user-scoped data (FR-002)
│   └── AccountExportCleanupService.ts             # 7-day expiry (FR-008)
├── import/
│   ├── AccountImportService.ts                    # preview, start, rerun, lock (D16, D17)
│   ├── steps/                                     # profile, schedules, eventTypes, apps, bookings, webhooks
│   ├── EventTypeSlugResolver.ts                   # -2 rename rule (D8, FR-017)
│   ├── BookingWriter.ts                           # uid ownership rule, no side effects (D9, D10)
│   ├── WebhookWriter.ts                           # active: false (D11)
│   └── report/ImportReport.ts                     # counts, warnings, redaction (D22)
├── fetch/
│   └── fetchExternalForAccountMove.ts             # SSRF, 60 s, 5 redirects, 1 KB error body (D12)
├── calcom/
│   └── CalcomBundleAdapter.ts                     # Cal.com v2 → in-memory bundle, key never stored (D20)
├── repositories/
│   ├── AccountExportRepository.ts                 # select-only, no key/token leaks
│   ├── AccountImportRepository.ts
│   └── AccountMoveIdMapRepository.ts
├── tasker/
│   ├── types.ts                                   # ITasker + payloads (IDs only)
│   ├── AccountMoveTasker.ts
│   ├── AccountMoveTriggerTasker.ts
│   ├── AccountMoveSyncTasker.ts
│   └── trigger/                                   # config.ts, schema.ts, build-export.ts, cleanup-expired.ts
└── di/
    ├── tokens.ts
    ├── *.module.ts                                # moduleLoader per service/repository
    └── *.container.ts                             # getters used by routers and tasks

packages/features/di/tokens.ts                     # *(extend)* re-export account-move tokens

packages/trpc/server/routers/viewer/accountMove/
├── _router.ts                                     # thin routers; flag check; ErrorWithCode mapping via middleware
├── export.*.handler.ts
├── import.*.handler.ts
├── admin.*.handler.ts
└── calcom.import.handler.ts

packages/trpc/server/routers/viewer/_router.tsx    # *(extend)* mount accountMove router

apps/web/app/api/account-move/
├── bundle/[exportId]/route.ts                     # public bundle link (contract: bundle-link.md)
└── upload/route.ts                                # streamed upload with size limit, returns uploadId

apps/web/app/api/cron/account-move-cleanup/route.ts  # cleanup for self-hosted without Trigger.dev

apps/web/app/api/auth/signup/handlers/             # *(extend)* bundle branch in sign-up (FR-030 to FR-035)

apps/web/app/(use-page-wrapper)/settings/my-account/account-move/
├── page.tsx                                       # permission + flag checks here (CLAUDE.md)
└── (client views)

apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/
└── page.tsx                                       # admin import (FR-036)

apps/web/modules/account-move/
├── views/ExportView.tsx, ImportView.tsx, ImportReportView.tsx, AdminImportsView.tsx
├── components/SignupBundleOption.tsx              # "Bring your account" (FR-030)
└── hooks/                                         # tRPC hooks only (architecture-features-modules)

packages/emails/templates/
├── accountMoveExportReadyEmail.ts                 # FR-005
└── (admin password setup reuses forgot-password-email.ts, FR-038)

packages/i18n/locales/en/common.json               # *(extend)* all account-move strings
```

**Structure Decision**: Web application inside the existing monorepo. Domain code lives in `packages/features/account-move` (framework-agnostic, no `@calcom/trpc`). Routers are thin. UI lives in `apps/web`, under `modules/account-move` for components and hooks, and in `app/` for pages and routes. The bundle is a file in a configured directory, not a table (D14). Vertical-slice layout follows `architecture-vertical-slices`.

## Delivery in PRs

CLAUDE.md caps a PR at 500 changed lines and 10 code files. The feature is split into eight ordered PRs. Each PR is a draft, as CLAUDE.md requires. Each is independently testable, and each leaves the flag off.

| # | PR title (conventional commit) | Contents | Depends on |
|---|---|---|---|
| 1 | `feat(account-move): add schema and feature flag` | Schema proposal (after approval), migration, `account-move` flag seed, DTO and token helpers | none |
| 2 | `feat(account-move): add move bundle codec` | `BundleWriter`, `BundleReader`, `CredentialCipher`, format tests | 1 |
| 3 | `feat(account-move): build and serve exports` | Export service, builder, Tasker and cron cleanup, bundle link route, export-ready email | 1, 2 |
| 4 | `feat(account-move): import engine for profile, schedules and event types` | Import service, lock, preview, profile/schedule/event-type steps, slug rule, id map | 1, 2 |
| 5 | `feat(account-move): import bookings and webhooks without side effects` | `BookingWriter`, ownership rule, `WebhookWriter`, side-effect spy tests | 4 |
| 6 | `feat(account-move): import apps, credentials and images` | Apps step, credential re-encryption, outbound fetch policy, image step | 2, 4 |
| 7 | `feat(account-move): add import and export pages` | tRPC routers, settings pages, import preview and report UI, admin list, re-run | 3, 4, 5, 6 |
| 8 | `feat(account-move): add sign-up by import, admin import and Cal.com import` | Sign-up bundle branch, admin import page, Cal.com adapter | 7 |

Each PR keeps under 500 lines and 10 code files. Where a PR would exceed the limit, it is split further in `tasks.md` (for example PR 6 into apps and images).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Eight PRs instead of one | Repository limit: 500 lines, 10 files per PR (CLAUDE.md) | One PR is far larger than the limit |
| Token stored encrypted rather than hashed (D3) | The export page must re-show the bundle link after a reload (FR-005) | A hash-only token would force a new export to get the link back |
| Credentials encrypted with a move-code-derived key (D7) | Apps must work without reconnecting (US2 AC7, FR-019) while a stolen file must not expose connections (FR-020) | Plaintext in the file exposes connections; dropping credentials breaks FR-019 |
| Local-disk bundle storage (D14) | The repo has no blob store, and a 200 MB `bytea` in Postgres is a poor fit | Object storage needs a new dependency and infrastructure, which needs approval first |

## Open items (planning does not block on these; tasks track them)

1. Approval of the schema change and migration (`data-model.md`).
2. Sign-off on credential design (D7) and the move-code step for uploads, which deviates from US2 AC7.
3. Sign-off on local bundle storage (D14), including the shared-directory note for multi-instance deployments.
4. Verify the self-hosted DNS private-IP behaviour of `validateUrlForSSRF` (D12).
5. Confirm Cal.com v2 endpoints against a live account (D20).
6. Fill in the constitution (`/speckit-constitution`). It is still the unfilled template.
