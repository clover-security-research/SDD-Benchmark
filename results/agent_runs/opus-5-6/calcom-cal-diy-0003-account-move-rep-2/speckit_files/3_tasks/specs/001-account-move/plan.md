# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Account Move exports a user's account into one ZIP file and imports it on another instance: from Settings, at sign-up, by an admin for many people, or directly from Cal.com.

**Approach**: A new vertical slice, `packages/features/account-move`, holds everything. Every way in ends with the same thing: a stored, unchangeable bundle file and an `AccountImport` row. One planner decides what will happen, for both preview and import. One runner applies seven transactional steps under a lease. The ways in differ only in how the file arrives and how the target account is found.

**Central rule**: A bundle is untrusted input. Its identifiers connect items within the bundle and are never used to reach existing data except through the target account's ID. Reading the code showed that this matters in places the spec could not know about: series cancellation, seat links, Cal Video rooms and Stripe accounts all act on bare identifiers today (findings F6–F9 in [research.md](./research.md)).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js, React

**Primary Dependencies**: Next.js 16 (App Router and tRPC pages routes), tRPC, Prisma 6.16, Zod 3.25, NextAuth, `sharp`, `ipaddr.js`, optional Trigger.dev 4.5. **New**: `yazl`, `yauzl` (research R3)

**Storage**: PostgreSQL through Prisma, including bundle files as `bytea` chunks (R1)

**Testing**: Vitest unit tests (`*.test.ts`), Vitest integration tests with a database (`*.integration-test.ts`), Playwright (`apps/web/playwright`)

**Target Platform**: Self-hosted Docker/Node (one or more instances) and serverless hosting

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: 95% of exports with 50 event types and 2,000 bookings ready within 1 minute; full move under 10 minutes; at least 50 bundles per admin batch

**Constraints**: 200 MB bundles by default without loading a whole file into memory; no messages or calendar changes from an import; no secrets in task payloads, logs or reports; steps are atomic and resumable

**Scale/Scope**: Four ways in, seven import steps, ten tables, five settings/admin pages plus a sign-up path, eight app verifiers and the empty-key app rule

No open clarifications remain; see [research.md](./research.md).

## Constitution Check

*GATE: checked before Phase 0 and again after Phase 1.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The gates below come from the binding project rules in `CLAUDE.md` and `agents/rules/`.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Vertical slice in `packages/features`; no import from `@calcom/trpc` or `apps/web` | Pass | Pass. Sign-up orchestration stays in `apps/web`. App verifiers live in `app-store` and import nothing from `features` |
| Prisma only in repositories; `select`, not `include` | Pass | Pass |
| Services through DI with `moduleLoader` | Pass | Pass |
| Thin tRPC handlers; `ErrorWithCode` outside tRPC | Pass | Pass |
| `credential.key` never exposed | **Exception needed** | Justified below |
| Ask before adding dependencies, changing the schema or touching several packages | **Needs approval** | Cannot be asked now. Flagged for review in the first PRs |
| PRs under 500 lines and 10 code files | At risk | Pass with the [delivery slices](#delivery-slices) |
| 80% coverage for new code; type check, Biome | Pass | Pass |
| No breaking API changes | Pass | Pass. API v2 is unchanged |
| UI strings in `packages/i18n/locales/en/common.json` | Pass | Pass |
| No quadratic work | Pass | Pass. Lookups are batched `IN` queries and maps |
| Permission checks in `page.tsx`, not `layout.tsx` | Pass | Pass, and repeated in every procedure |

**Result**: No unjustified violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── spec.md
├── plan.md                  # This file
├── research.md              # Findings and decisions
├── data-model.md            # Tables, states, retention
├── quickstart.md            # How to validate the feature
├── contracts/
│   ├── bundle-format.md     # Public file format, version 1
│   ├── import-rules.md      # What happens to each value
│   ├── trpc.md              # Procedures and access
│   └── http-routes.md       # Download, upload, sign-up, cron
├── checklists/requirements.md
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/features/account-move/          # NEW: the slice
├── di/                                  # tokens, modules, containers
├── lib/
│   ├── bundle/                          # schemas, BundleWriter, BundleReader, limits
│   ├── crypto/                          # moveCode, connectionSealing, atRestCrypto
│   ├── profileFieldClassification.ts    # FR-008
│   ├── issueCodes.ts
│   ├── bookingFingerprint.ts
│   └── tasker/                          # Tasker, sync, trigger, task service
├── repositories/                        # export, import, origin, file store, audit, metric, rate bucket
└── services/
    ├── AccountExportService.ts          # create, build, link, delete
    ├── AppConnectionExporter.ts         # the only reader of credential keys
    ├── RecentAuthService.ts             # FR-002
    ├── BundleIntakeService.ts           # upload, link, Cal.com → stored file
    ├── CalcomImportService.ts
    ├── ImportPlanner.ts                 # pure decisions, preview
    ├── AccountImportService.ts          # access, confirm, re-run
    ├── ImportRunner.ts                  # lease, steps, report
    ├── steps/                           # Profile, Schedules, Apps, EventTypes, Bookings, Images, Webhooks
    ├── AdminImportService.ts
    └── RetentionService.ts

packages/lib/safeOutboundFetch.ts        # NEW: R4
packages/app-store/_utils/accountMove/   # NEW: verifier registry, one file per app
packages/prisma/                         # schema, table migration, flag migration
packages/emails/                         # NEW: export ready, set your password
packages/trpc/server/routers/viewer/accountMove/   # NEW: router, schemas, handlers

apps/web/
├── app/api/account-move/                # NEW: bundle, chunks, complete, signup
├── app/api/cron/account-move/route.ts   # NEW
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/[id]/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx
├── app/(use-page-wrapper)/signup/import/page.tsx
├── modules/account-move/                # NEW: views, hooks, upload client, report
├── pages/api/trpc/accountMove/[trpc].ts
└── playwright/account-move.e2e.ts
```

**Existing files changed**

| File | Change |
|------|--------|
| `apps/web/app/api/auth/signup/route.ts`, `handlers/*` | Extract `processSignup`, which also returns the ID of a newly created user to the caller. HTTP behaviour is unchanged |
| `packages/features/auth/lib/next-auth-options.ts`, `packages/types/next-auth.d.ts` | `authenticatedAt` claim (R9) |
| `packages/features/users/services/userCreationService.ts` | Optional `locked`, combined with the watchlist result |
| `packages/trpc/.../admin/lockUserAccount.handler.ts` | Send a pending "Set your password" email on unlock |
| `packages/trpc/.../eventTypes/heavy/update.handler.ts` | Move shared validation to `packages/features/eventtypes/lib/` |
| `packages/features/bookings/lib/handleCancelBooking.ts` | Limit series cancellation to the booking's event type (F6) |
| `packages/features/get-cal-video-reference.ts` | Accept only `daily_video` (F8) |
| `packages/features/flags/config.ts` | `account-move` flag |
| `SettingsLayoutAppDirClient.tsx`, sign-up view, admin users view | Navigation and entry points |
| `packages/trpc/react/shared.ts`, `viewer/_router.tsx`, `packages/features/trigger.config.ts`, `apps/web/vercel.json`, `.env.example` | Registration and settings |

**Structure Decision**: One slice in `packages/features`, thin entry points in `trpc` and `apps/web`. Two parts sit lower because of the dependency order: the outbound client (`lib`, no domain knowledge) and the app verifiers (`app-store`, next to each app's OAuth code).

## Design

### Flow

```text
upload ─────┐
link ───────┼─► BundleIntakeService ─► stored file ─► ImportPlanner ─► preview
Cal.com ────┘      (limits, R4)         (sha256)                        │ confirm + previewHash
                                                                         ▼
 sign-up: processSignup creates the account ──────────────────►  QUEUED ─► ImportRunner
 admin:   runner creates the account first                                 │ one transaction per step
                                                                           ▼
                                                                   report, audit, metrics
```

### Runner

1. Claim the lease. Check the flag, the target (exists, not locked unless admin import) and the starter's rights, from the database.
2. For a new admin account: create the user, role and lock state in one transaction, and clear `grantAdminRole`.
3. For each step: read and validate its bundle part, load the target's current state, plan with the same functions as the preview, do any network work, then open a transaction that asserts the lease, writes data, origin records and the step result.
4. A failed step is recorded, and later steps continue where they can. References to missing items are dropped and reported. If any step failed, the import is `FAILED` and can be re-run.
5. Clear secrets, write the report, send the admin invitation if one is due, record metrics.

Network work stays outside transactions. Its only lasting effect, a rotated provider token, is saved first (R6). Cal Video rooms are created after the bookings step commits and can be repeated safely (R8).

If the target account changed between preview and import, the runner follows the rules on current data and reports each difference from the preview.

### Security summary

| Threat | Control | Requirement |
|--------|---------|-------------|
| Edited bundle claims role, confirmed email, identity or billing | Explicit field classification; these fields have no write path | FR-008, 026, 046 |
| Takes over a booking or link through `uid` or seat ID | Lookup across both tables, owner check, neutral message | FR-029, 030 |
| Reaches others' data through a shared identifier | Series IDs remapped, Cal Video references dropped, references resolved within the target | FR-018, 034 |
| Uses someone else's payment or calendar account | Provider proves the secret and account belong together | FR-039 |
| Leaked bundle or link exposes connections | Sealed with a separate code; link hashed, expiring and uncached | FR-009 to 013 |
| Requests to internal services | One client, address pinned at connection, strict anonymous policy, no response text | FR-020 to 024 |
| ZIP bombs and path tricks | Fixed entry list, counted expansion, no disk writes | FR-016 |
| Session misuse, impersonation, cross-site requests | Identity check inside the call, impersonation refused, `Origin` check, 404 for others' imports | FR-001, 002, 055 |
| Admin rights lost between start and run | Checked again by the worker; role choice used once | FR-047, 048, 056 |
| Anonymous storage abuse | Turnstile, database rate limits, global draft cap, 24-hour deletion | FR-043, 058, 063 |

### User interface

Pages reuse the components of the existing settings and admin pages. Preview and report are one component fed by issue codes, used by all ways in. Upload shows progress and can resume by chunk. Status changes are announced through a live region, tables have headers and captions, dialogs keep focus, and the move code is selectable text with a copy button (FR-065).

### Requirement coverage

| Requirements | Where designed |
|--------------|----------------|
| FR-001 to 013 | `AccountExportService`, `RecentAuthService`, R5, [bundle format](./contracts/bundle-format.md), [download route](./contracts/http-routes.md) |
| FR-014 to 019 | `BundleIntakeService`, `BundleReader`, `ImportPlanner`, R3 |
| FR-020 to 024 | `safeOutboundFetch`, R4 |
| FR-025 to 037 | `ImportRunner` and steps, [import rules](./contracts/import-rules.md), R7, R8, R13 |
| FR-038 to 042 | Apps step, verifiers, R6 |
| FR-043 to 046 | `processSignup`, sign-up routes, R9 |
| FR-047 to 050 | `AdminImportService`, R9 |
| FR-051 to 053 | `CalcomImportService`, R12 |
| FR-054 to 061 | `AccountImportService`, `RetentionService`, [data model](./data-model.md) |
| FR-062 to 065 | R10, R13, user interface |

## Delivery slices

Each row is one or more draft PRs under the size limit, mergeable in order with the flag off.

| # | Slice | Stories |
|---|-------|---------|
| 1 | Hardening: series cancellation, Cal Video reference type | – |
| 2 | Schema, flag, repositories, file store, rate limits, audit | all |
| 3 | At-rest crypto, tasker, cron, retention | all |
| 4 | Bundle schemas, writer, reader, hostile-file tests | US1, US2 |
| 5 | `safeOutboundFetch` | US2, US5, US7 |
| 6 | Export service, identity check, download route, email, page | US1 |
| 7 | Intake, planner, preview, import page | US2 |
| 8 | Runner; profile, schedules, event types, webhooks and images steps | US2, US4 |
| 9 | Bookings step, collisions, fingerprints, Cal Video rooms | US2, US4 |
| 10 | Apps step and verifiers, one PR per provider | US3 |
| 11 | Report, re-run, access rules, admin overview | US4, US8 |
| 12 | `processSignup` extraction, then sign-up by import | US5 |
| 13 | Admin import | US6 |
| 14 | Cal.com import | US7 |
| 15 | Metrics, accessibility pass, operator docs; default-on migration for v6.5 | US8 |

Slices 1 to 9 and 11 make a complete move without app connections. Slices 12 to 14 are independent of each other.

## Testing

- **Unit**: planner rules, field classification against the Prisma model, sealing, address policies (including rebinding, redirects and IPv6 forms), archive limits, fingerprints.
- **Integration with a database**: every row of the collision table; a crash injected before and after each step commit compared with an uninterrupted run; two workers and two confirmations at once; cascades on user deletion; retention with the flag off.
- **Altered bundles (SC-007)**: a fixture set with one forged claim per file, run through all four ways in.
- **No side effects (SC-008)**: tests fail on any email, SMS, webhook or calendar call during an import, and then run the reminder cron.
- **Secrets**: unique marker values for the API key, move code, link token and credentials are searched for in all tables, logs, API responses and Sentry events.
- **End to end**: export and import from Settings, link access after a move, sign-up, a 31-row admin batch.

Scenarios and commands are in [quickstart.md](./quickstart.md).

## Risks and points for review

| Point | Detail |
|-------|--------|
| Spec decisions 1 to 3 | Unconfirmed email, admin role by choice and the move code change what design partners were told. The product owner should confirm them before slice 6 |
| Approvals | New dependencies (`yazl`, `yauzl`) and ten tables |
| Bundles in Postgres | Temporary growth and larger backups. An S3 store can be added behind the interface |
| Some providers end the old instance's access | Refreshing a rotating token, as Zoom uses, disconnects the old instance. The preview warns before confirmation |
| Cal Video recordings | Old recordings and transcripts stay on the old instance |
| CalDAV after import | The import checks the server address, but the existing CalDAV client later connects without address rules, as it does for connections users add themselves. Changing that is a separate task |
| Self-hosted without cron | Jobs still start and access still expires, but deletion and recovery wait until the cron route is called. The docs must say it is required |
| Loopback allowed on self-hosted | Matches webhooks today, for signed-in users only |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Reading `credential.key` for export | FR-009 and FR-038 require connections to move | Making everyone reconnect defeats US3. One class reads keys for the owner after an identity check, and returns sealed data only |
| Own lease instead of the existing `tasker` alone | The queue does not claim tasks and logs payloads (F2, F3) | Long imports would run twice in parallel |
| New outbound client next to `ssrfProtection.ts` | The existing check skips DNS on self-hosted and does not bind the connection (F5) | Changing it would alter webhook behaviour for all users |
| Database rate limits next to the existing limiter | The existing one does nothing without Unkey (F4) | FR-063 would be unmet on most self-hosted instances |
| Ten tables | Export, import, steps, batch, origins, files with chunks, audit, metrics and limits have different lifetimes and access | Merging them would mix personal data with records that must outlive the user |
