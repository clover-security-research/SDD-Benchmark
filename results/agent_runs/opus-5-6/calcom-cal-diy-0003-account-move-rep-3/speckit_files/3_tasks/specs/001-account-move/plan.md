# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

A user exports their account to one `.calmove` file and imports it on another instance: into an existing account, by signing up from it, through an instance admin, or from a converted Cal.com account.

The feature is a new vertical slice, `packages/features/account-move`. An export job streams the account into a gzip NDJSON bundle stored in PostgreSQL. All four ways in produce an `AccountImport` and share one pipeline: receive, validate, preview, confirm, then apply in fixed steps, each in one transaction. A ledger that maps old to new items makes repeats safe. Bundles are treated as hostile input: a bundle can never choose its target account, raise access, or reference data outside itself.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22

**Primary Dependencies**: Next.js 16 App Router, tRPC, Prisma 6.16, Zod 3.25, NextAuth, `@trigger.dev/sdk` (optional at run time), `@evyweb/ioctopus`, `sharp`, `ipaddr.js`. No new dependency

**Storage**: PostgreSQL, including bundle files as 4 MB chunks

**Testing**: Vitest (unit and `*.integration-test.ts`), Playwright

**Target Platform**: Self-hosted Node.js server or container, one or more replicas; Vercel for cloud

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: 95% of exports ready within one minute (SC-002); export plus import under 10 minutes for the user (SC-001); 31 admin imports started within 15 minutes (SC-007)

**Constraints**: Bundles up to 200 MB handled in constant memory; no secrets in logs, task payloads or reports; must work without cron, Redis, Trigger.dev or Unkey

**Scale/Scope**: Up to 100,000 bookings per account and 100 bundles per admin batch; 6 new pages, 1 router, 13 route handlers, 6 tables

No open clarifications; decisions are in [research.md](./research.md).

## Constitution Check

*The constitution is an unfilled template. As the spec states, the repository guide (`CLAUDE.md`, `agents/rules/`) applies instead.*

| Gate | Before research | After design |
|---|---|---|
| Vertical slice in `packages/features`, no imports from tRPC or `apps/web` | Pass | Pass: tRPC hooks and views live in `apps/web/modules` |
| Prisma only in repositories; services through DI; DTOs at boundaries | Pass | Pass: `AccountMove*Repository` classes and module loaders |
| `select`, never expose `credential.key` | Pass | Pass: read only by the connection codec; leaves the server only encrypted with the move code |
| Thin handlers, permission checks in `page.tsx` | Pass | Pass: existing admin pages rely on their layout; the new ones check in the page as the rule requires |
| `ErrorWithCode` outside tRPC, no `as any`, translations for UI text | Pass | Pass |
| No quadratic algorithms | Pass | Pass: maps for remapping, batches of 500 |
| Tests for at least 80% of new code | Pass | Pass: required tests in [quickstart.md](./quickstart.md#automated-checks) |
| PRs under 500 lines and 10 files | Needs splitting | Pass with [Delivery](#delivery) |
| Ask before schema changes and multi-package changes | **Deviation** | Justified under [Complexity Tracking](#complexity-tracking) |
| Ask before new dependencies | Pass | Pass: none |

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
│   ├── http-api.md
│   └── trpc.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/features/account-move/
├── di/                                 # tokens, modules, containers
├── lib/
│   ├── bundle/                         # schema.ts, reader.ts, writer.ts (streams, limits)
│   ├── crypto/                         # move code, key derivation, link secret
│   ├── connections/                    # app policy registry, key codec, probes
│   ├── profile-settings.ts             # classification of User columns
│   ├── calcom/                         # API v2 client and converter
│   └── tasker/                         # Tasker pattern, trigger/ definitions
├── repositories/
│   ├── AccountExportRepository.ts
│   ├── AccountImportRepository.ts      # status changes, leases
│   ├── AccountMoveFileRepository.ts    # chunk streams
│   ├── AccountMoveItemRepository.ts    # ledger
│   ├── AccountMoveEventRepository.ts
│   ├── AccountMoveSourceRepository.ts  # reads for export
│   └── AccountMoveTargetRepository.ts  # writes for import, always scoped to the target
└── services/
    ├── AccountExportService.ts
    ├── BundleIntakeService.ts          # upload, link, validation, quotas
    ├── ImportPreviewService.ts
    ├── ImportRunnerService.ts          # lease, order, report
    ├── steps/                          # one class per step
    ├── AdminImportService.ts
    └── AccountMoveMaintenanceService.ts

packages/lib/
├── safeFetch.ts                        # new
├── ssrfProtection.ts                   # export range helpers, behaviour unchanged
├── server/verifiedImage.ts             # new
└── dto/AccountMoveDto.ts

packages/prisma/schema.prisma, migrations/ # tables; flag seed
packages/emails/                        # AccountExportReadyEmail
packages/trpc/server/routers/viewer/accountMove/
packages/features/auth/lib/verifyUserIdentity.ts        # extracted from deleteMe.handler
packages/features/users/services/userCreationService.ts # `locked` input

apps/web/
├── app/api/account-move/…              # see contracts/http-api.md
├── app/api/auth/signup/import/route.ts
├── app/api/auth/signup/lib/performSignup.ts             # extracted from route.ts
├── app/api/cron/account-move/route.ts
├── app/(use-page-wrapper)/signup/import/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx   # and import/[id]
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx
├── modules/account-move/               # views and tRPC hooks
├── pages/api/trpc/accountMove/[trpc].ts
├── lib/pages/auth/verify-email.ts      # finish onboarding after confirmation
├── proxy.ts, sentry.server.config.ts, vercel.json, cron-tester.ts
└── playwright/account-move.e2e.ts
```

**Structure Decision**: A vertical slice in `packages/features/account-move` holds all logic. `apps/web` contains thin routes and views, and `packages/lib` receives only domain-neutral helpers. API v2 is not touched, because export and import through the public API are out of scope.

## Design

### Flow

```text
Settings ─┐
Sign-up  ─┤   receive      validate +     confirm        apply in 9 steps
Admin    ─┼─▶ (upload / ─▶ preview     ─▶ (hash,      ─▶ (one transaction ─▶ report
Cal.com  ─┘   link /       (no writes)    choices)       each, ledger)
              convert)
```

The way in decides three things only: who the target is, which network policy applies, and which role may confirm and re-run. Everything after that is the same code (FR-018).

### Rules that must hold

1. **Target**: `targetUserId` comes from the session, the sign-up request or the admin-created account. It is written once. `AccountMoveTargetRepository` takes it in its constructor and adds it to every `where`.
2. **References**: steps resolve IDs only through the ledger or the target's own rows. A bundle ID is never passed to a query on another table.
3. **Fields**: every write lists its columns explicitly; bundle objects are never spread into a query.
4. **Cross-account identifiers**: handled as in [research.md R-13](./research.md#r-13-booking-links-that-reach-other-accounts). `recurringEventId` matters most, because cancelling a series today updates every booking sharing that value, whoever hosts it.
5. **Silence**: steps never call booking, notification or calendar-write services.
6. **Secrets**: only IDs go into task payloads; move code, API key and link secret are never passed to a logger or an error message.

### Changes to existing behaviour

| File | Change | Risk control |
|---|---|---|
| `deleteMe.handler.ts` | Identity check moved to a shared function | Existing tests stay unchanged |
| `api/auth/signup/route.ts` | Checks moved to `performSignup` | Existing handler tests; the response stays identical |
| `userCreationService.ts` | Optional `locked` | Default keeps today's result |
| `verify-email.ts` | Sets `completedOnboarding` and redirects for accounts created by import | Only if a `SIGNUP` import exists |
| Booking, reschedule and cancel entry points | Record "not found" for known identifiers | Runs after the response is decided; failures are ignored |
| `lockUserAccount.handler.ts` | Deletes the export at once | Downloads already check the lock |

### User interface

- **Move account**: create, progress, move code with copy button and a "shown only once" notice, download, copy link, delete. The link notice states that anyone holding it can read attendee data.
- **Import**: source (file, link, Cal.com), preview with event-type conflicts and move code, progress by polling, report with **Re-run** and reconnect links. Before confirming, it warns that some providers disconnect the old instance. The report advises to stop using the old account, set webhook secrets and set up two-factor again.
- **Sign-up**: link on the sign-up page, then source, account details, progress. It tells Cal.com movers to sign up first.
- **Admin**: multi-file and multi-link input, review table with username, move code, conflicts and an unticked "make admin" box per claimed admin, and the *Account moves* list.

Navigation entries go into `SettingsLayoutAppDirClient.tsx` and appear only when the feature is on. Text goes into `packages/i18n/locales/en/common.json`.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `ACCOUNT_MOVE_MAX_BUNDLE_MB` | 200 | FR-012 |
| `ACCOUNT_MOVE_ALLOWED_SOURCE_HOSTS` | empty | Hosts anonymous sign-up may fetch from (FR-015) |

Both are added to `.env.example` and `globalEnv` in `turbo.json`.

## Requirement Coverage

| Requirements | Where designed |
|---|---|
| FR-001 to FR-006 Export and its scope | [http-api: Export](./contracts/http-api.md#export); [data-model: Rules per section](./data-model.md#rules-per-section); [bundle-format](./contracts/bundle-format.md) |
| FR-007, FR-020 Portable settings | [data-model: Portable profile settings](./data-model.md#portable-profile-settings) |
| FR-008 to FR-011 Move code, link, one export | research R-4, R-5; [data-model: AccountExport](./data-model.md#accountexport) |
| FR-012 to FR-017 Receiving a bundle | research R-1, R-6, R-19; [data-model: Limits](./data-model.md#limits); [http-api: Download diagnosis codes](./contracts/http-api.md#download-diagnosis-codes) |
| FR-018, FR-019, FR-021, FR-022 Target, preview, username, references | [Rules that must hold](#rules-that-must-hold); research R-17; data-model |
| FR-023 to FR-027 Matching and bookings | research R-11 to R-13; data-model, Rules per section |
| FR-028 No messages | research R-14 |
| FR-029, FR-030 App connections | research R-15 |
| FR-031, FR-032 Images, webhooks | research R-20; data-model, Rules per section |
| FR-033, FR-034 Sign-up | research R-8, R-9 |
| FR-035 to FR-037 Admin import | research R-10, R-16; [http-api: Admin](./contracts/http-api.md#admin) |
| FR-038, FR-039 Cal.com | research R-21 |
| FR-040 to FR-043 Report, re-run, retention, oversight | [data-model: Import steps](./data-model.md#import-steps) and [Retention](./data-model.md#retention); [trpc](./contracts/trpc.md) |
| FR-044, FR-045 Switch, measurement | research R-22, R-23 |

## Delivery

Each row is one PR within the size limits. All are behind the flag. Larger UI rows may be split once more.

| # | PR | Needs | Stories |
|---|---|---|---|
| 1 | Schema, migration, flag seed | – | all |
| 2 | `safeFetch` and address helpers | – | 2, 4, 6 |
| 3 | Bundle schema, reader, writer, limits | – | 1, 2 |
| 4 | Move code, encryption, link secrets | – | 1, 2 |
| 5 | Profile classification and app policy registry, with completeness tests | – | 1, 2 |
| 6 | Repositories for files, exports, imports, ledger, events; DI | 1 | all |
| 7 | Identity check extraction; export service and job | 3–6 | 1 |
| 8 | Export routes, bundle link, email, log scrubbing | 7 | 1 |
| 9 | *Move account* page | 8 | **1** |
| 10 | Upload and link intake, quotas, validation, preview | 2–6 | 2 |
| 11 | Runner, lease, profile and schedule steps | 10 | 2, 3 |
| 12 | Apps step, probes, connection check | 11 | 2 |
| 13 | Event types and webhooks steps | 12 | 2 |
| 14 | Bookings step | 13 | 2, 3 |
| 15 | Images step | 11 | 2 |
| 16 | Import routes, router, cron route | 14, 15 | 2, 3 |
| 17 | *Import* pages; end-to-end tests | 9, 16 | **2, 3** |
| 18 | `performSignup` extraction, sign-up route, confirmation hand-over | 16 | 4 |
| 19 | Sign-up pages | 18 | **4** |
| 20 | Admin service, routes, audit | 16 | 5 |
| 21 | Admin import pages | 20 | **5** |
| 22 | Account moves list and measurement | 16 | **7** |
| 23 | Cal.com client, converter, route, page | 17 | **6** |
| 24 | v6.5: enable the flag by default; self-hosting notes | all | – |

PRs 1–17 form the minimum product. PRs 2–5 can proceed in parallel, as can 18–19, 20–21, 22 and 23 after PR 17.

## Risks

| Risk | Mitigation |
|---|---|
| Different provider app registrations make connections unusable (D-8) | Tested and reported; self-hosting notes explain carrying registrations over |
| Bundle files enlarge the database and its backups | One export per user, 7 and 30 day limits, chunk deletion by cascade. Notes mention backup size |
| Large booking transactions hold locks or time out | Batches of 500, 5-minute limit, load test with 100,000 bookings in PR 14. If it fails the limit, lower the booking maximum rather than allow partial steps |
| Cal Video rooms belong to the old instance's Daily account | Links keep working for guests where the room is still reachable; the report lists these bookings for the host |
| Both instances keep accepting bookings | The report advises to stop using the old account |
| Banner and event-type images do not exist in this product | Format reserves them; see [research.md R-20](./research.md#r-20-images) |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change and multi-package change without asking first | Nobody was available, and the feature needs persistent state. The migration only adds tables. **The maintainers should approve it before PR 1 merges** | Storing state in `Task` payloads would log it, offers no ownership or cascade, and cannot hold files |
| Six new tables | Exports, imports, files with chunks, ledger and events have different owners and lifetimes | One JSON table could not enforce one export per user, one running import per account, or safe repetition beyond 30 days |
| Files in PostgreSQL | The repository has no object storage and must run on several replicas | See [research.md R-2](./research.md#r-2-file-storage) |
| Route handlers besides tRPC | Streaming bytes and `after()` are unavailable in the Pages Router tRPC endpoint | tRPC only would need base64 bodies and cron-delayed jobs |
| Own quotas besides the shared rate limiter | The shared limiter is inactive without Unkey | Using it alone would leave most self-hosted instances unprotected (FR-017) |
