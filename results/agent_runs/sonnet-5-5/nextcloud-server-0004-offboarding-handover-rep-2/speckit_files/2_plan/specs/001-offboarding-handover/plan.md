# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

## Summary

Add a new bundled app `apps/offboarding` (PHP, OCP/AppFramework, Vue 3 frontend) that owns plans, personal markers, notes, HR connectors and HR events. A background job drives a resumable, step-recorded cutoff state machine that reuses existing capabilities: `OCA\Files\Service\OwnershipTransferService` (file move), `OCP\Share\IManager` (share re-creation), `OCP\IUser::setEnabled` plus `OCP\Authentication\Token\IProvider` (account lockout and session revocation), `OCA\DAV\Service\AbsenceService` (out-of-office), `OCP\IGroupManager`/`ISubAdmin` (roles), `OCP\Notification`, `OCP\Activity` and the audit log. The handover preview is an `IMountProvider` that mounts the leaver's home read-only (minus personal markers) under the successor's root. The HR connector is an unauthenticated-route OCS/AppFramework controller verifying HMAC-signed bodies, with an outgoing callback queue using `OCP\Http\Client\IClientService` with an allowed-hosts policy.

## Technical Context

**Language/Version**: PHP 8.2+ (as the server requires), TypeScript/Vue 3 for the frontend

**Primary Dependencies**: Nextcloud server OCP APIs (AppFramework, `OCP\Share\IManager`, `OCP\Files\Config\IMountProvider`, `OCP\BackgroundJob`, `OCP\Notification`, `OCP\Activity`, `OCP\Mail`, `OCP\Http\Client`, `OCP\Security\ICrypto`, `OCP\Settings\IDelegatedSettings`, `OCP\Files\Events`), `OCA\Files\Service\OwnershipTransferService`, `OCA\DAV\Service\AbsenceService`, `@nextcloud/vue`, `@nextcloud/axios`. No new third-party packages; PDF output reuses a library already in `vendor/` if one exists, otherwise a print-optimised HTML download is the documented fallback (see research.md R10).

**Storage**: Nextcloud database via migrations (tables `offboarding_plans`, `offboarding_markers`, `offboarding_notes`, `offboarding_steps`, `offboarding_connectors`, `offboarding_events`, `offboarding_reports`); app config via `IAppConfig` (secrets encrypted with `ICrypto`); files stay in existing storages.

**Testing**: PHPUnit unit tests under `apps/offboarding/tests/Unit` (run through `./autotest.sh sqlite|pgsql <path>`), PHPUnit database tests for mappers and cutoff, Behat/integration scenarios under `build/integration` for HR endpoint and preview over WebDAV, Vitest for frontend components.

**Target Platform**: Linux server running Nextcloud 36 (dev); web, desktop, mobile and WebDAV clients consume the preview through the regular filesystem.

**Project Type**: Web application (Nextcloud server app: PHP backend + Vue frontend + OCS/DAV API + occ commands).

**Performance Goals**: Cutoff starts within 10 minutes of cutoff time for 95% of plans and finishes within 30 minutes for 50 GB / 1,000 shares (SC-005); preview visible within 1 minute (SC-003); callbacks within 1 minute for 95% of status changes (SC-008).

**Constraints**: Cutoff must be resumable and idempotent per step; one run per plan (database lock via status compare-and-set); authorisation before any mutation; no personal folder name or content in any log, notification, audit entry or report; constant-time signature compare; request size and rate limits on the HR endpoint; AGPL SPDX headers on every new file; run `build/autoloaderchecker.sh` after adding PHP files.

**Scale/Scope**: Organisational instances (thousands of accounts); tens of concurrent plans; 500-event log per connector.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template (placeholders only), so it defines no ratified principles. The binding project rules are those in `AGENTS.md`/`CLAUDE.md`, used as the gate instead:

| Rule (AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Tests for every logic change | Pass | Unit + integration tests per service; see quickstart.md |
| Authorisation before the guarded operation | Pass | `PlanPermissionService` called first in every controller/service entry point |
| Reuse existing helpers | Pass | Ownership transfer, share manager, AbsenceService, token provider reused; no re-implementation |
| Focused scope / one concern | Watch | Feature is large and multi-subsystem; delivered as phased PRs (see Delivery Phasing). Recommend a discussion ticket before implementation |
| New PHP file → autoloader check | Pass | Task: run `build/autoloaderchecker.sh` |
| SPDX headers, Conventional Commits, `Assisted-by` trailer, no `Signed-off-by` | Pass | Applied at implementation/commit time |
| Wire up in all contexts (public share pages, etc.) | Pass | Preview is a mount, so all clients get it; the Files sidebar note tab is registered through the Files sidebar API, which also loads in the viewer |
| Security findings go to HackerOne | N/A | |

**Post-design re-check**: Pass. No complexity violations beyond the size warning, tracked below.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── hr-events.md
│   ├── plans-ocs-api.md
│   └── occ-commands.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/{info.xml,routes.php}
├── composer/                      # generated by build/autoloaderchecker.sh
├── lib/
│   ├── AppInfo/Application.php
│   ├── BackgroundJob/{CutoffJob,CallbackRetryJob,SetupExpiryJob,ReminderJob,EventLogPruneJob}.php
│   ├── Command/{ListPlans,RetryPlan,ListConnectors}.php
│   ├── Controller/{PlanController,MarkerController,NoteController,ConnectorController,HrEventController,ReportController}.php
│   ├── Cutoff/{CutoffRunner,StepInterface}.php and Cutoff/Step/{DisableAccount,DeletePersonal,TransferFiles,RecreateShares,IncomingShares,HandoverRoles,OutOfOffice,SendReport}.php
│   ├── Db/{Plan,PlanMapper,Marker,MarkerMapper,Note,NoteMapper,StepRecord,StepRecordMapper,Connector,ConnectorMapper,HrEvent,HrEventMapper}.php
│   ├── Hr/{SignatureVerifier,EventProcessor,CallbackDispatcher,CallbackHostPolicy,FieldMapper}.php
│   ├── Listener/{UserDeletedListener,UserChangedListener,NodeEventsListener}.php
│   ├── Migration/Version1000Date20261224000000.php
│   ├── Mount/{HandoverMountProvider,PreviewStorageWrapper}.php
│   ├── Notification/Notifier.php
│   ├── Activity/{Provider,Setting,Filter}.php
│   ├── Settings/{Admin,AdminSection}.php          # IDelegatedSettings
│   └── Service/{PlanService,PlanPermissionService,PersonalFolderService,ReportService,AuditService}.php
├── src/                           # Vue: MyOffboarding, StartOffboardingDialog, admin settings, Files sidebar notes tab
├── templates/
└── tests/{Unit,Integration}/

apps/admin_audit/lib/Listener/OffboardingEventListener.php   # new audit actions
build/integration/features/offboarding*.feature
```

**Structure Decision**: One new bundled app `apps/offboarding`, following the layout of `apps/files_reminders` (AppInfo, BackgroundJob, Command, Controller, Db, Listener, Migration, Notification, Service). It depends on `files`, `dav` and optionally `admin_audit`/`notifications`/`activity` through public events so core stays untouched; the only cross-app edit is a small audit listener in `admin_audit`.

## Delivery Phasing

Because the feature touches many subsystems, the plan recommends discussing it in a ticket first and shipping in focused PRs: (1) schema, plans, permissions, notifications; (2) preview mount, markers, notes; (3) cutoff runner and report; (4) HR connector and callbacks; (5) admin UI, occ, audit, telemetry.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New app with ~7 tables | Spec entities (plans, markers, notes, connectors, events, steps, reports) have independent lifecycles | Overloading `preferences`/`appconfig` cannot hold per-step state, a 500-event log or unique-open-plan constraints |
| Custom mount provider for preview | Must work in all clients without sync (FR-009) | Share-based preview needs a sync job and shows up as a share with different semantics |
