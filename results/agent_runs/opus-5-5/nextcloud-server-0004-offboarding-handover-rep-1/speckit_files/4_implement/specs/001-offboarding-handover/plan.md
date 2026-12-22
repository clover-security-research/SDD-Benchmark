# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add planned offboarding to Nextcloud server. An authorised person (instance admin, offboarding admin, delegated user admin, or team lead) creates one plan per leaver with a successor and a last working day. From that moment the successor gets a live, read-only **handover preview** of the leaver's non-personal files, deleted files, versions and notes. The leaver can mark **personal folders** that nobody else ever sees and that are purged at cutoff. At the cutoff time a background job runs eight resumable, audited steps:

1. disable the account, sign out and remote-wipe
2. purge personal folders
3. transfer files
4. transfer outgoing shares
5. handle incoming shares
6. hand over roles
7. set out-of-office
8. send the report

An **HR connector** drives the same plans from HMAC-signed events, with idempotency, safe Setup/Live/Paused states, and SSRF-restricted callbacks plus signed polling.

Technical approach (details in [research.md](./research.md)):

- **App**: a new bundled app `apps/offboarding` (PHP 8.3, AppFramework, OCS, QBMapper, background jobs, Vue 3 frontend). It reuses core facilities: `OwnershipTransferService` (extended in a backward-compatible way so steps can resume and the handover folder name can be set), `ISubAdmin`, `AuthorizedGroupMapper`/`IDelegatedSettings`, token provider and `RemoteWipe`, dav `AbsenceService`, `IShareManager`, `ITrashManager`/`IVersionManager`, notifications, mail, activity, and `CriticalActionPerformedEvent` for the admin audit log.
- **Preview**: an `IMountProvider` mounts the leaver's home through `Jail` → `PersonalFilterWrapper` (new, storage + cache filtering of personal subtrees) → `PermissionsMask` (read + share). A `BeforeShareCreatedEvent` guard limits sharing from the preview to internal, read-only shares.
- **Cutoff**: a 5-minute `TimedJob` claims due plans with an atomic conditional update, then queues one `QueuedJob` per plan. A step table with JSON resume state makes retries continue at the failed step.

## Technical Context

**Language/Version**: PHP 8.3+ (server requires `^8.3`, `declare(strict_types=1)`, `#[\Override]`); TypeScript + Vue 3.5 for the frontend.

**Primary Dependencies**: Nextcloud server 36 AppFramework and OCP APIs; `apps/files` (`OwnershipTransferService`), `apps/dav` (`AbsenceService`), `apps/files_trashbin` (`ITrashManager`, `MoveToTrashEvent`), `apps/files_versions` (`IVersionManager`), `apps/settings` (Users page `registerAction`, `BeforeTemplateRenderedEvent`), `apps/admin_audit` (consumer only); frontend `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/files`, `@nextcloud/l10n`, all already in `package.json`. **No new third-party dependencies** (the PDF is produced by an in-app minimal writer, R12).

**Storage**: Nextcloud database through `IDBConnection`/QBMapper (SQLite, MySQL/MariaDB, PostgreSQL, Oracle). There are 11 new `oc_offboarding_*` tables (see [data-model.md](./data-model.md)). App config goes through `IAppConfig` with a config lexicon. Files go through the Files API and storage wrappers.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/offboarding/tests`), Behat integration (`build/integration/offboarding_features`), Vitest (`npm run test`), `build/autoloaderchecker.sh`, OpenAPI regeneration check, Psalm (`composer run psalm`), and php-cs (`composer run cs:check`).

**Target Platform**: Linux server running Nextcloud 36 with system cron (or a background-job worker). Clients: web UI, desktop and mobile sync clients, and WebDAV.

**Project Type**: Web application. This is a bundled server app with a PHP backend (OCS + public JSON endpoints + background jobs + occ) and a Vue frontend integrated into Files, Settings → Users, Personal settings and Administration settings.

**Performance Goals**: The preview is visible within 1 minute of saving (SC-003; it is immediate on the next listing). Cutoff starts within 5 minutes of `cutoff_at` for ≥ 99% of plans (SC-004). HR events are reflected within 1 minute (SC-006; processed synchronously). The preview filter adds at most O(#personal marks) path-prefix checks per storage call.

**Constraints**:

- Cutoff runs without a user session and survives interruption (per-step state, heartbeat, re-claim).
- No double execution (FR-028).
- Personal-folder data is never exposed (SC-005).
- Constant-time signature comparison and ±300 s timestamp window.
- Callbacks only to allow-listed hosts, with no redirects.
- Manual ownership transfer keeps its behaviour.
- All authorisation is checked on the server before the action.

**Scale/Scope**: Homes with hundreds of thousands of files and multiple terabytes (transfer is a storage-level move, as in the existing service). Tens of plans per month per instance. Up to 500 log entries per connector. Five user stories, 57 functional requirements.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The binding rules for this repository are in `AGENTS.md`/`CLAUDE.md`, and the plan uses them as the gates:

| Gate (AGENTS.md) | Pre-research | Post-design | How the design satisfies it |
|---|---|---|---|
| Use the existing languages, frameworks, structure and conventions | ✅ | ✅ | Bundled app layout like `files_reminders`/`webhook_listeners`; AppFramework, OCS, QBMapper, migrations, `info.xml` jobs and commands; root `vite.config.ts` |
| Reuse existing helpers; no duplicated logic | ✅ | ✅ | `OwnershipTransferService` is extended, not copied (R6). Permission logic follows `provisioning_api` (R2). `OC\Streamer` for ZIP, `AbsenceService`, `RemoteWipe` |
| Permission checks before the operation, never only in the UI | ✅ | ✅ | `PermissionService` is called by every controller, job entry and listener. The UI only hides actions (R2, R13). FR-012 re-check on every change |
| Wire up every context where the component is used | ✅ | ✅ | Web, WebDAV, desktop and mobile through the mount provider. Files UI integrations. Users page action. There is no Smart Picker, reference widget or public-share surface to wire (R13) |
| Every logic change has tests that would fail if it broke | ✅ | ✅ | PHPUnit per service and listener, DB tests for races, Behat for HTTP/WebDAV/cutoff, Vitest for plain-text notes, plus new tests for the `OwnershipTransferService` changes (R19) |
| SPDX headers on new files; `build/autoloaderchecker.sh` for new PHP files | ✅ | ✅ | Listed in the project structure and the quickstart. Composer autoload under `apps/offboarding/composer/` |
| Verify dependencies against registries; no hallucinated packages | ✅ | ✅ | No new packages. Frontend libraries are already in `package.json` |
| Security: verify access control and avoid vulnerable patterns | ✅ | ✅ | HMAC over timestamp + body, `hash_equals`, brute-force and rate limits, encrypted secret shown once, SSRF limits (R14–R16). The spec's deviations from the PRD are kept |
| Focused PR; warn when it grows too large | ⚠️ | ⚠️ | The feature is large (likely more than 10k lines including the frontend). **Recommendation**: open a design ticket first and deliver it as a sequence of PRs (see *Delivery slicing*). This is recorded under Complexity Tracking |
| Conventional Commits with `Assisted-by` trailer; no agent `Signed-off-by` | n/a | n/a | Applies at commit time, not in planning |

**Result**: PASS. The only flagged item (PR size) is justified and mitigated by slicing.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── hr-connector-api.md
│   ├── occ-commands.md
│   └── events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/offboarding/                              # NEW bundled app (OCA\Offboarding)
├── appinfo/
│   └── info.xml                               # id, deps nextcloud 36, background-jobs, commands, settings (admin + personal)
├── composer/                                  # generated composer autoload (like files_reminders)
├── img/app.svg, img/app-dark.svg
├── l10n/                                      # transifex-managed
├── openapi.json                               # generated
├── lib/
│   ├── AppInfo/Application.php                # IBootstrap: listeners, mount provider, notifier, config lexicon
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php                # Psalm types for OpenAPI
│   ├── Activity/{Provider,Setting}.php
│   ├── BackgroundJob/
│   │   ├── CutoffSchedulerJob.php             # TimedJob 300s: claim due plans, crash recovery, successor availability
│   │   ├── CutoffRunJob.php                   # QueuedJob(planId)
│   │   ├── PersonalReminderJob.php            # TimedJob 1h
│   │   ├── CallbackDispatchJob.php            # TimedJob 60s
│   │   └── EventLogCleanupJob.php             # TimedJob daily
│   ├── Command/{ListPlans,RetryPlan,ListConnectors,Stats}.php
│   ├── Controller/
│   │   ├── PlanController.php                 # OCS plans + retry + report
│   │   ├── MeController.php                   # OCS leaver: plan, personal, notes
│   │   ├── PreviewController.php              # OCS successor: notes, trash, versions
│   │   ├── ReshareController.php              # OCS re-share requests
│   │   ├── AdminController.php                # OCS settings + connectors + log (AuthorizedAdminSetting)
│   │   ├── DownloadController.php             # personal ZIP, preview trash/version downloads, report PDF
│   │   └── HrEndpointController.php           # public signed endpoints (PublicPage, BruteForce, AnonRateLimit)
│   ├── Cutoff/
│   │   ├── CutoffRunner.php                   # ordered steps, claim token, heartbeat, resume
│   │   ├── IStep.php
│   │   └── Step/{DisableAccount,PurgePersonal,TransferFiles,TransferOutgoingShares,
│   │             HandleIncomingShares,HandOverRoles,SetOutOfOffice,SendReport}Step.php
│   ├── Db/                                    # Entities + QBMappers (see data-model.md)
│   ├── Event/{APlanEvent,PlanCreated,PlanUpdated,PlanCancelled,CutoffStarted,CutoffCompleted,PlanStatusChanged}Event.php
│   ├── Exception/
│   ├── Http/RawBodyReader.php
│   ├── Listener/                              # see contracts/events.md
│   ├── Migration/Version1000Date20261212000000.php
│   ├── Mount/{PreviewMountProvider,PreviewMount}.php
│   ├── Notification/Notifier.php
│   ├── Sections/{AdminSection,PersonalSection}.php
│   ├── Service/
│   │   ├── PermissionService.php              # single authorisation point (R2)
│   │   ├── PlanService.php                    # create/update/cancel, state machine, notifications, audit
│   │   ├── PersonalFolderService.php          # marks, aggregates, ZIP
│   │   ├── NoteService.php
│   │   ├── PreviewService.php                 # trash/version filtering, preview shares
│   │   ├── ReportService.php + ReportPdfRenderer.php
│   │   ├── ConnectorService.php               # CRUD, secret (ICrypto), rotation, presets
│   │   ├── SignatureService.php               # HMAC sign/verify, timestamp window
│   │   ├── HrEventProcessor.php               # mapping, validation, matching, plan ops
│   │   ├── AccountMatcher.php                 # trusted-email matching (R15)
│   │   ├── CallbackService.php                # enqueue, host policy, send, backoff
│   │   ├── AuditLogger.php                    # CriticalActionPerformedEvent wrapper
│   │   ├── MailService.php
│   │   └── StatisticsService.php
│   ├── Settings/{Admin,Personal}.php          # Admin implements IDelegatedSettings
│   └── Storage/{PersonalFilterWrapper,PersonalFilterCache}.php
├── src/                                       # Vue 3 + TS
│   ├── settings-users.ts                      # registerAction "Start offboarding"
│   ├── personal-settings.ts                   # My offboarding
│   ├── admin-settings.ts                      # Offboarding admin section
│   ├── files-init.ts                          # file action, sidebar tab, deleted-files view
│   ├── components/ views/ services/ types.ts
│   └── **/*.spec.ts                           # Vitest
├── templates/{admin,personal}.php
└── tests/                                     # PHPUnit (OCA\Offboarding\Tests\…)
    ├── bootstrap.php
    ├── Service/ Cutoff/ Controller/ Storage/ Listener/ Db/ BackgroundJob/ Command/

apps/files/lib/Service/OwnershipTransferService.php   # EXTEND: optional target folder name, resumable phases,
                                                      #         public share collection/restore/incoming helpers
apps/files/tests/Service/OwnershipTransferServiceTest.php  # new cases; existing cases unchanged

build/integration/offboarding_features/              # Behat features + context
build/integration/features/bootstrap/OffboardingContext.php
core/shipped.json                                    # add "offboarding" to shippedApps + defaultEnabled
.gitignore                                           # allow-list /apps/offboarding
vite.config.ts                                       # add offboarding entry points
```

**Structure Decision**: A single new bundled app in `apps/offboarding`, following the structure of `apps/files_reminders` and `apps/webhook_listeners`. Changes outside the app are limited to the backward-compatible extension of `apps/files/lib/Service/OwnershipTransferService.php` (needed for resumable steps and the spec's folder name) and the standard registration points (`core/shipped.json`, `.gitignore`, `vite.config.ts`, `build/integration`). `admin_audit`, `settings` and `dav` are consumed through existing events and services and do not change.

## Key design points (by requirement area)

| Area | FRs | Design | Ref |
|---|---|---|---|
| Plans and state machine | 001–007 | `PlanService` + `offboarding_plans` with `open_leaver_uid` unique index; transitions in data-model | R3, data-model |
| Authorisation | 008–012 | `PermissionService`; 404 for invisible plans; re-check on each change; protected-account rule | R2 |
| Preview | 013–020 | Mount provider + filter wrapper/cache + permission mask; share guard; OCS trash, versions and notes | R7, R8 |
| Personal folders | 021–024 | Marks by file ID; aggregates only; `OC\Streamer` ZIP; reminder job; step 2 purge without trash | R6, R9 |
| Cutoff engine | 025–031 | Scheduler claim + queued run, step table, heartbeat, resume; extended ownership transfer | R4–R6 |
| Roles, OOO, report | 032–036 | Group and sub-admin handover with scope and admin-rights exclusions; dav absence; report JSON, notifications, mail, PDF | R10–R12 |
| HR connector | 037–051 | Signed public endpoints; state machine; idempotency; trusted-email matching; callbacks with host allow-list | R14–R17 |
| Admin, events, audit | 052–057 | Delegatable admin section; occ; typed events; `CriticalActionPerformedEvent`; activity; aggregate stats | R13, R18 |

## Delivery slicing (recommended PR sequence)

AGENTS.md asks for focused PRs and a design ticket for cross-subsystem work. Recommended order (each PR has its own tests):

1. **Design ticket** describing the app, the `OwnershipTransferService` extension, and the security deviations from the PRD.
2. `refactor(files)`: `OwnershipTransferService` gets an optional target name, resumable phases and public helpers, with tests. There is no behaviour change for existing callers.
3. `feat(offboarding)`: app skeleton, migration, plans, `PermissionService`, OCS plan API, occ list, admin settings, audit and events (US1 without cutoff).
4. `feat(offboarding)`: cutoff engine and steps 1, 3–8, retry, report (US1 complete).
5. `feat(offboarding)`: personal folders, step 2, ZIP, reminder (US3).
6. `feat(offboarding)`: handover preview mount, filters, share guard, trash, versions and notes (US2).
7. `feat(offboarding)`: HR connector, signed endpoints, callbacks, delivery log (US4).
8. `feat(offboarding)`: frontend for Users action, My offboarding, admin section and Files integration (this may be split per surface).

Note: US2 depends on US3's marks being enforced, so PR 6 must not be released without PR 5 (it is safe to merge after it).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Large overall change (well beyond a "focused PR") | The spec defines one feature across files, users, groups, sharing, absence and an external API | One giant PR would be unreviewable. It is mitigated by the 8-PR slicing above and a design ticket first |
| Change outside the new app (`OwnershipTransferService`) | FR-029/FR-030 require the existing transfer behaviour, while FR-025/FR-027 require separate, resumable steps and a specific folder name | Copying the transfer logic into the app would duplicate a complex, security-relevant code path. Calling `transfer()` once cannot resume per step and transfers all incoming shares |
| Custom storage wrapper + cache wrapper | FR-015 requires personal subtrees to be unreachable by listing, search, path, file ID, preview and download in every client | Share-based or UI-only filtering cannot hide subtrees from WebDAV/sync clients or search |
| In-app minimal PDF writer | FR-036 requires a PDF. No PDF library is a declared server dependency | Adding a third-party PDF library brings a dependency, licence and security review for a one-page text report |
