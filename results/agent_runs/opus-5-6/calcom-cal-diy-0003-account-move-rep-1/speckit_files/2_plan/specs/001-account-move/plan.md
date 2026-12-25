# Implementation Plan: Account Move

**Branch**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-account-move/spec.md`

## Summary

Account Move exports one person's account as a ZIP file (the move bundle) and imports it on another instance in four ways: into my account, sign up by import, admin import, and from Cal.com.

The code is a new vertical slice, `packages/features/account-move`, with thin route handlers, a tRPC router and pages in `apps/web`. All four ways in lead to one validated bundle, one preview and one step-by-step importer. The way in decides only the target account and a short, fixed list of differences.

Main choices, with reasons in [research.md](./research.md):

- Bundles are stored as encrypted chunks in PostgreSQL (R1, R2).
- The database rows are the work queue, started by `after()` and a cron route (R4).
- A new outbound client applies the address rules to each redirect and to the address actually connected to (R5).
- Trust, role and lock claims in a bundle are read in one function only.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node 22

**Primary Dependencies**: Next.js 16.4.3 (App Router), React 18.2, tRPC 11 (next-beta), Prisma 6.16, Zod 3.25, `sharp`, `ipaddr.js`, `@evyweb/ioctopus`. **New**: `fflate` ^0.8.2 in `packages/features` (R3)

**Storage**: PostgreSQL through Prisma. Eight new tables, no changes to existing columns ([data-model.md](./data-model.md))

**Testing**: Vitest (unit, and `VITEST_MODE=integration` with a real database), Playwright

**Target Platform**: Self-hosted Linux/Docker, possibly several copies, and Vercel

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Export and import of 50 event types and 2,000 bookings within 5 minutes of machine time, leaving room for the 10 minutes in SC-001. 31 accounts in one submission

**Constraints**: 200 MB bundles without holding a whole bundle in memory. Requests limited to 60 seconds and 5 redirects. Works without cron, Redis, Unkey or Trigger.dev. No secrets in logs, errors or reports

**Scale/Scope**: 55 functional requirements, 5 new pages, 1 tRPC router, about 10 route handlers

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template. As the spec states, the gates come from `CLAUDE.md` and `agents/rules/`.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice, and dependency order lib → app-store → features → trpc → web | Pass | Pass. `features/account-move` does not import tRPC or web. Hooks and views are in `apps/web/modules` |
| Prisma only in repositories, `select` and never `include`, no business logic in repositories | Pass | Pass. Selects are built from the classification tables (R8) |
| DTOs at boundaries, `credential.key` never exposed | Pass | Pass. Only `CredentialExportRepository` reads `key`, and only the bundle writer uses it. See note 1 |
| Dependency injection with `moduleLoader` | Pass | Pass |
| `ErrorWithCode` outside tRPC, no `as any`, no barrel imports | Pass | Pass |
| All UI text in `common.json` | Pass | Pass. Reports store codes, not sentences |
| Permission checks in `page.tsx` | Pass | Pass. Repeated in every handler |
| No quadratic work | Pass | Pass. Identifier checks run once per 100 bookings |
| Tests for 80% or more of new code | Pass | Planned per PR |
| PRs under 500 lines and 10 files | Needs a split | Pass with the [delivery order](#delivery-order) below |
| "Ask first": schema, dependency, several packages | Needs approval | **Open**. Reviewers must approve in PRs 1, 2 and 3. Nobody was available during planning |
| Trigger.dev pattern for background work | Deviation | Justified under Complexity Tracking |

**Note 1**: Repository rules say that `credential.key` must never be returned by APIs. A bundle contains app connections by product decision (PRD, and "Accepted risk" in the spec). The exposure is limited to bundle delivery, and no tRPC procedure returns connection data.

**Result**: No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-account-move/
├── spec.md
├── plan.md                  # This file
├── research.md              # Decisions R1–R19
├── data-model.md
├── quickstart.md            # Validation guide
├── contracts/
│   ├── bundle-format.md     # Move bundle, version 1
│   ├── import-rules.md      # Rules P, S, A, E, B, W
│   ├── http-api.md          # Route handlers
│   └── trpc-api.md          # viewer.accountMove
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # 8 tables and their enums
└── migrations/                                     # tables + partial index; flag seed; v6.5 flag switch

packages/lib/
├── outbound/safeOutboundFetch.ts                   # R5, with addressRules.ts
├── server/imageUtils.ts                            # + re-encode to PNG with limits
└── dto/AccountMoveDto.ts

packages/features/account-move/
├── di/                                             # tokens, modules, containers
├── repositories/                                   # exports, imports, blobs, origins, trusted sources,
│                                                   # metrics, reads for export, writes per import step
├── bundle/                                         # Zod schemas, field classification, ZIP reader/writer
├── services/
│   ├── AccountExportService.ts                     # create, build, deliver, delete
│   ├── BundleIntakeService.ts                      # upload, link, trust decision
│   ├── ImportPreviewService.ts
│   ├── ImportRunner.ts                             # lease, steps, resume
│   ├── AccountImportAccessService.ts
│   ├── AdminImportService.ts
│   ├── SignupImportService.ts
│   └── AccountMoveMaintenanceService.ts            # clean-up, metrics
├── steps/                                          # profile, schedules, apps, eventTypes, bookings, webhooks, checks
├── calcom/                                         # API v2 reader and converter
└── lib/                                            # blob crypto, resolveAccountClaims, rate limit, flag check

packages/app-store/_utils/credentialPortability.ts  # R10, plus a test that covers every app
packages/features/flags/config.ts                   # + "account-move"
packages/features/users/services/userCreationService.ts   # + optional locked
packages/features/auth/lib/passwordResetRequest.ts  # + "set-password" variant
packages/emails/                                    # export ready, export failed, set-password variant
packages/trpc/server/routers/viewer/accountMove/    # router, schemas, handlers
packages/trpc/react/shared.ts                       # + endpoint
packages/i18n/locales/en/common.json

apps/web/
├── app/api/account-move/                           # bundles, export/download, imports
├── app/api/auth/signup/                            # shared guards, handler options, import routes
├── app/api/cron/account-move/route.ts
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/{move,import}/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/{users/import,account-moves}/page.tsx
├── app/(use-page-wrapper)/signup/import/page.tsx
├── modules/account-move/                           # views, hooks, upload client, report
├── pages/api/trpc/accountMove/[trpc].ts
├── proxy.ts, vercel.json, sentry.*.config.ts, instrumentation-client.ts
└── playwright/account-move*.e2e.ts

apps/docs/content/                                  # move guide for admins and movers
```

**Structure Decision**: One feature package, because export, import and the four ways in share the bundle format and rules. Files, links and API keys go through route handlers, and everything else through tRPC. API v2 is not touched.

## Design

### Flow

```text
upload ─┐
link ───┼→ encrypted blob → validate → preview → confirm → steps → report
Cal.com ┘                                 ↑                   │
                                          └──── run again ────┘
```

1. **Intake** stores the bundle and its SHA-256. For a link it also decides, on the server, whether the source is trusted.
2. **Validation** reads the stored copy and checks every document before anything changes.
3. **Preview** compares the bundle with the target account. Its digest covers bundle, target, conflicts and rule version.
4. **Confirm** accepts only the current digest, so what is applied is what was shown. For sign-up and admin import, the account is created here.
5. **Steps** run in the order profile, schedules, apps, event types, bookings (groups of 100), webhooks, checks. Images are downloaded and connections are checked outside transactions.
6. **Report** is built from the step rows.

### Security controls

| Risk | Control | Where |
|---|---|---|
| Edited bundle grants a role, unlocks an account or confirms an email | `resolveAccountClaims` is the only reader of claims. Role needs a recorded approval and applies only on creation | import-rules P2–P4 |
| Someone claims another person's email | Trusted origin **and** exact bundle path on every hop, email not editable | R13 |
| Bundle identifiers reach another host's bookings, rooms or payments | Checks on uid, seat uid, series, reschedule link, video room and Stripe account | R9, R10, B1–B5, A3 |
| Server is used to reach internal addresses | Checks on each hop and on the connected address, stricter for visitors, also for URLs inside app connections | R5, A4 |
| Bundle or link leaks | Encryption, hashed tokens, no caching, monitoring scrub, codes instead of remote content | R2, R6, R12 |
| Oversized or malformed archives | Fixed entry names, limits counted while reading | R3 |
| Visitors fill the storage | Turnstile, rate limit, quotas, 30-minute lifetime | R13, R14 |
| Another site sends requests with the user's session | `Origin` check and content type rules | R7 |
| Impersonating admin takes a bundle | Export, link and download refused while impersonating | trpc-api, http-api |

### Requirement coverage

| Requirements | Covered by |
|---|---|
| FR-001–003 | `AccountExportService`; unique `userId`; impersonation check |
| FR-004–009 | bundle-format, field classification (R8), export repositories |
| FR-010–014 | R6, R14, blob encryption (R2) |
| FR-015–020 | import-rules "General", preview digest, R3 |
| FR-021–024 | import-rules P1–P7, `AccountMoveTrustedSource`, R13 |
| FR-025–030 | `AccountMoveOrigin` (R11), rules E and B, R15 |
| FR-031–034 | R10, rules A, P7 and W |
| FR-035–039 | R5, R12 |
| FR-040–045 | `AccountImport`, `AccountImportStep`, R4, R14, access table in trpc-api |
| FR-046–047 | R13, R14 |
| FR-048–049 | `AdminImportService`, R17 |
| FR-050–052 | R16 |
| FR-053–055 | R19, R18, `common.json` |

### Planning decisions to confirm

The spec's D1 to D13 still need confirmation. These were added during planning:

| # | Decision | Why |
|---|---|---|
| T1 | A connection registered differently here is not stored. After reconnecting, the mover runs the import again to link calendars and event types | A stored connection could never work, and later code would treat it as real |
| T2 | Connections that cannot be tested safely read "Working", with the note that they were not tested | FR-032 allows two states only. The note keeps the report honest |
| T3 | Secondary emails are listed, not created | Creating them would reserve addresses that nobody has confirmed |
| T4 | Admin import suggests another username if one is taken | There is no "current username" to fall back to |
| T5 | Items deleted here are created again by a later import, and shown as such in the preview | The bundle says that they exist. Tracking deletions would add state for a rare case |
| T6 | Imported OAuth tokens are stored as unencrypted as any other connection in this codebase | FR-013 cannot be fully met for them without changing all apps (R2) |
| T7 | The password email reuses the reset mechanism, with new wording and its 6-hour limit | The email named in the spec does not exist here (R17) |

## Delivery Order

Each PR stays within the size limits. Larger ones, marked *, will need a further split in `tasks.md`. Everything is behind the flag.

| # | PR | Needed by |
|---|---|---|
| 1 | Schema, migrations, flag (**ask first**) | all |
| 2 | `safeOutboundFetch` in `packages/lib` | 7 |
| 3 | Blob encryption and storage, ZIP reader and writer, bundle schemas (**ask first**: `fflate`) * | 5–8 |
| 4 | Field classification and app portability registry with completeness tests | 5, 8 |
| 5 | Export service, runner and lease, cron, delivery route, Sentry scrub * | 6 |
| 6 | Export page, emails, tRPC → **Story 1** | |
| 7 | Intake by upload and link, validation, preview * | 8 |
| 8 | Import steps: profile and schedules; apps; event types; bookings; webhooks and checks (one PR each) * | 9 |
| 9 | Import page, report, re-run → **Stories 2 and 3** | 10–13 |
| 10 | Sign-up guards and handler options (refactor), then sign up by import → **Story 4** * | |
| 11 | Trusted sources, admin import → **Story 5** * | |
| 12 | Cal.com import → **Story 6** * | |
| 13 | Admin overview, metrics → **Story 7** | |
| 14 | Move guide, then the flag switch with v6.5 | GA |

Stories 1 to 3 are the smallest complete move. PRs 2, 3 and 4 can proceed in parallel after PR 1, and so can 10 to 13 after PR 9. PR 11 supplies the trusted-source list that PR 10 reads. Until then the list is empty, and sign-up always asks for confirmation.

## Test Strategy

- **Unit**: address rules, archive limits, schemas, claims, conversion, access table, report codes. Completeness tests for fields and apps.
- **Integration (real database)**: export and import of a full account, repeat import, resume after a stop at every step, lease take-over, one import at a time, deletion cascades, and each altered bundle in [quickstart.md](./quickstart.md#altered-bundles).
- **End to end**: Stories 1, 2, 4 and 5, with the feature on and off.
- **No-message test**: email, SMS, webhook, task and calendar modules fail the test if called during an import (SC-004).
- **Leak test**: a known marker in every secret field must not appear in logs, reports, task rows or tRPC answers.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own row-based queue instead of `Tasker` or Trigger.dev | Imports run for minutes, must resume at a step, and must never run twice at once | `TaskProcessor` starts a running task again each minute and logs payloads. Trigger.dev is optional, and without it work runs inside the request (R4) |
| Own encryption helper beside `crypto.ts` and `keyring.ts` | Large binary data with an integrity check, on every instance | One has no integrity check. The other needs variables that many instances lack (R2) |
| Own outbound client instead of `fetch` | Must control the connected address and each redirect | A check before `fetch` can be bypassed by redirects and DNS changes (R5) |
| New dependency `fflate` | Node cannot read or write ZIP files | A hand-written parser for untrusted archives is riskier (R3) |
| Bundles in PostgreSQL | The only storage that every instance has and all copies share | Local disk fails with several copies, and object storage would be a new requirement (R1) |
