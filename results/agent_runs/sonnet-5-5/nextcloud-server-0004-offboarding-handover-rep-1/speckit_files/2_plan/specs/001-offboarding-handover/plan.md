# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

## Summary

Deliver offboarding as a new bundled app `apps/offboarding` (namespace `OCA\Offboarding`, enabled by default, Nextcloud 36). The app stores plans, personal marks, notes, HR connectors and HR events in its own tables. A plan state machine is driven by a timed background job that runs the eight cutoff steps through a resumable step runner. Steps reuse existing server capabilities instead of re-implementing them:

- `OCA\Files\Service\OwnershipTransferService` for files and shares (it keeps share tokens, passwords and expiry).
- `IProvider::invalidateTokensOfUser` and the remote-wipe flow for sessions and devices.
- `IManager` (shares) and `IGroupManager` for group and share handling.
- The DAV `AbsenceService` for out-of-office.
- `INotificationManager`, `IMailer`, the activity app and `admin_audit` for notifications, mail, activity and audit.

The handover preview is a read-only mount provided by an `IMountProvider`, backed by the leaver's storage wrapped in a filter. The filter hides personal folders, their trash and their versions. The HR connector is an OCS controller with HMAC verification, an event log, an outbound callback queue (retrying background job) and an allow-listed HTTP client. The UI is a Vue 3 and TypeScript front end (admin section, account-list action, **My offboarding** page, Files sidebar tab).

## Technical Context

**Language/Version**: PHP 8.2+ (as required by the server on the `master` branch), TypeScript with Vue 3 for the front end

**Primary Dependencies**: Nextcloud server OCP APIs (`IMountProvider`, `TimedJob`/`QueuedJob`, `INotifier`, `IMailer`, `IManager` shares, `IGroupManager`, `IClientService`, `ICrypto`, `IDelegatedSettings`, `IEventDispatcher`); `@nextcloud/vue`, `@nextcloud/files`, `@nextcloud/axios`, `@nextcloud/router` for the UI. No new third-party packages. PDF report uses an already-bundled library, if one is available (see research R9).

**Storage**: Nextcloud database through `OCP\DB` and Doctrine migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle). Tables are prefixed `offboarding_`. Connector secrets are stored through `ICrypto`. Admin settings use `IAppConfig`.

**Testing**: PHPUnit (`apps/offboarding/tests`, run with `./autotest.sh sqlite apps/offboarding/tests`, also `pgsql`), the Behat integration suites in `build/integration` for OCS and WebDAV flows, and Vitest for front-end units.

**Target Platform**: Nextcloud 36 server on Linux, with web, desktop, mobile and WebDAV clients

**Project Type**: Web application (a bundled server app with PHP back end and Vue front end)

**Performance Goals**: Cutoff starts within 5 minutes of the cutoff time for 99% of plans. HR events are acknowledged in 5 seconds and a plan appears within 1 minute. The preview appears within 1 minute of save.

**Constraints**: All state is resumable between runs. Steps must not depend on a signed-in user. No secrets in logs or audit. Personal data must never be revealed through the plan API. Existing ownership transfer behaviour is unchanged (FR-060).

**Scale/Scope**: Hundreds of plans per instance. 500 events retained per connector. Leaver storage may be very large, so the file step is resumable.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no enforceable principles. The binding project rules are in `AGENTS.md`, and the gates below are derived from them.

| Gate (source: AGENTS.md) | Status | Notes |
|---|---|---|
| Reuse existing helpers instead of re-implementing | Pass | Ownership transfer, token invalidation, absence service, notifications, audit |
| Permission checks run before the guarded operation, on the server | Pass | A `PlanPermissionService` is called first in every controller and step. The UI only hides actions |
| Tests for every logic change | Pass | Unit tests per service and step, plus Behat for OCS, WebDAV and HR flows |
| New PHP files: SPDX headers, run `build/autoloaderchecker.sh` | Pass | Recorded as a task requirement |
| Wire up all contexts (default view, public share pages, embedded) | Pass | See Structure Decision: the preview mount is a normal mount, so it works in every client. Public share pages are not affected |
| Focused scope, warn when large | **Warning** | The feature is large (about 8 user stories). Recommend splitting delivery into PRs along the story priorities (see below) |
| Open a ticket before complex multi-subsystem work | **Warning** | The feature touches mounts, sharing, auth tokens, DAV and the HTTP client. A design ticket should be opened by the contributor before implementation |
| No `Signed-off-by`, `Assisted-by` trailer on commits | Pass | Commit-time rule, noted in tasks |
| Live-instance validation | Pass | `quickstart.md` gives the steps |

**Suggested PR split** (for the contributor to confirm): (1) app skeleton, plans, permissions, notifications, admin settings; (2) cutoff runner and steps, role handover, report; (3) personal folders, notes and preview mount; (4) HR connector events and signature; (5) callbacks, polling, delivery log; (6) CLI, audit and telemetry.

**Post-design re-check**: Pass, with the same two warnings. The design adds no new dependency and no change to core ownership transfer. Two core-adjacent touch points need maintainer review: a storage wrapper hook for the preview filter and a "delete without trash/versions" path for personal folders (R4, R5).

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── hr-connector-api.md
│   ├── plans-api.md
│   └── events-and-cli.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/
│   ├── info.xml                 # id offboarding, namespace Offboarding, nextcloud 36, background jobs, commands, settings
│   └── routes.php               # page routes (My offboarding) only; OCS routes use attributes
├── composer/                    # generated autoloader (build/autoloaderchecker.sh)
├── lib/
│   ├── AppInfo/Application.php  # IBootstrap: listeners, notifier, mount provider, capabilities
│   ├── BackgroundJob/           # CutoffJob (TimedJob 1 min), ReminderJob, CallbackJob, EventLogPruneJob
│   ├── Command/                 # ListPlans, RetryPlan, ListConnectors
│   ├── Controller/              # PlanController, PersonalController, NoteController, ConnectorController, HrEventController, ReportController, SettingsController
│   ├── Cutoff/                  # CutoffRunner and Step/{Disable,DeletePersonal,TransferFiles,TransferShares,IncomingShares,RoleHandover,OutOfOffice,Report}Step
│   ├── Db/                      # Plan, PersonalMark, Note, Connector, HrEvent, CallbackAttempt entities and mappers
│   ├── Event/                   # PlanCreated/Updated/Cancelled, CutoffStarted/Completed events
│   ├── Hr/                      # SignatureVerifier, EventProcessor, CallbackClient (host allow-list), FieldMapper
│   ├── Listener/                # audit, activity, user-disabled/deleted watchers
│   ├── Migration/               # Version0001Date2026...php
│   ├── Notification/Notifier.php
│   ├── Preview/                 # HandoverMountProvider, PersonalFilterWrapper
│   ├── Report/                  # ReportBuilder, PdfRenderer
│   ├── Service/                 # PlanService, PlanPermissionService, PersonalFolderService, NoteService, SuccessorValidator, ConnectorService
│   ├── Settings/                # Admin section and delegated settings
│   └── Activity/                # Provider, Setting, Filter
├── src/                         # Vue 3 + TS: admin settings, start dialog, My offboarding, sidebar tab
├── templates/
├── tests/
│   ├── Unit/                    # mirrors lib/
│   └── Integration/             # DB-backed mapper and runner tests
├── openapi.json
└── l10n/

apps/admin_audit/lib/Actions/Offboarding.php   # audit action class listening to the plan events
build/integration/features/offboarding*.feature
```

**Structure Decision**: Web application inside a single new bundled app, following the layout of existing apps such as `files_reminders` (`appinfo/`, `lib/`, `src/`, `tests/`, `composer/`). Core changes stay minimal. The only edits outside the app are the audit action in `admin_audit`, the bundled-app registration (`core/shipped.json`, default-enabled list, the root autoloader class map), and a possible small hook in files storage (R4, R5).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Preview implemented as a filtered live mount | FR-014 requires live content, including trash and versions, with no copy | Copying or syncing files would be delayed, would duplicate large data and would break FR-014 |
| Custom resumable step runner | FR-031 requires retry from the failed step without repeating steps | A single transaction or job cannot cover a long file transfer |
| Dedicated callback queue and job | FR-052 requires per-event retry schedules for 24 hours | Reusing the webhook_listeners app does not support signed polling, allow-listing or per-event retry schedules |
