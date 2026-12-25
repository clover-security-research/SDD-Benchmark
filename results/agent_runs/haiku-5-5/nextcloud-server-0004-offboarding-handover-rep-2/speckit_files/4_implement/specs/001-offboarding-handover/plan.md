# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` (name from the Spec Kit setup script; no git branch has been created, and the checkout is on `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-offboarding-handover/spec.md`

**Note**: This plan was produced by the `/speckit-plan` step. Companion artifacts: [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).

## Summary

Offboarding and Handover adds a planned leaver process to Nextcloud 36. A team lead or offboarding admin records a leaver, a successor and a last working day. From the moment the plan is saved, the successor sees a read-only "Handover from <leaver>" folder in their Files. At cutoff, a background job disables the leaver, deletes personal folders, moves files, re-creates shares from the successor, hands over group roles, sets an out-of-office reply and sends a report. An HR connector can drive plans through signed events.

**Technical approach** (details and alternatives in [research.md](research.md)):

- A new bundled app, `apps/offboarding`, reusing existing services: `OwnershipTransferService` (files), `AbsenceService` (dav), `IProvider` tokens, `ISubAdmin` and `IGroupManager`, `IShareManager`, notifications, mail, and audit events consumed by `admin_audit`.
- The preview is an `IMountProvider` mount of the leaver's storage with a permission mask that removes write and delete rights, so read-only is enforced in the storage layer.
- Cutoff is a timed job that selects due plans and runs each one as a queued job. The job records progress per step and per item, so a retry resumes from the failed step and never repeats a completed item.
- The HR connector is a per-connector HMAC-SHA256 endpoint with a 5-minute replay window and event-ID deduplication, plus outbound callbacks with the retry schedule from the spec.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`: `"php": "^8.3"`) for the server; TypeScript with Vue 3.5 for the frontend (`package.json`: `vue ^3.5.46`)

**Primary Dependencies**: Nextcloud server OCP APIs: AppFramework (controllers, `#[ApiRoute]`, OCS), `Files` (`IMountProvider`, `IRootFolder`, `ISetupManager`), `Share` (`IManager`, `IShare`), `Group` (`IGroupManager`, `ISubAdmin`), `User` (`IUserManager`, `IUser::setEnabled`), `Authentication\Token\IProvider`, `BackgroundJob` (`TimedJob`, `QueuedJob`), `Notification`, `Mail` (`IMailer`), `Settings` (`ISettings`, `IDelegatedSettings`), `Log\Audit`, `EventDispatcher`, `Security\ICrypto`, `Http\Client\IClientService`. Other bundled apps: `files` (`OwnershipTransferService`), `dav` (`AbsenceService`), `admin_audit` (consumer). Frontend: `@nextcloud/vue ^9.15.0`, `@nextcloud/files ^4.1.1`.

**Storage**: Nextcloud database, new tables `oc_offboarding_*` (see [data-model.md](data-model.md)). File contents stay in the existing Nextcloud storage; the spec forbids a new storage engine.

**Testing**: PHPUnit unit and integration tests under `apps/offboarding/tests`, run with `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/offboarding`. Frontend tests with the repository's existing JS test setup (to be confirmed when the frontend slice starts). Live validation on a Nextcloud instance per [quickstart.md](quickstart.md).

**Target Platform**: Nextcloud 36 server (Linux, PHP-FPM or Apache), with cron running the background jobs. Database: SQLite and PostgreSQL for the test runs in quickstart.md, plus the other databases Nextcloud supports.

**Project Type**: Bundled Nextcloud app: server-side web service (OCS and public HTTP endpoints), Vue admin and personal UI, background jobs, and `occ` commands.

**Performance Goals**: A complete plan can be started in under 2 minutes (SC-001). The preview shows current files within 1 minute of save (SC-002). A cutoff finishes within 10 minutes of its scheduled time for a leaver with up to 10,000 files (SC-005). Callbacks follow the retry schedule of 1, 5, 15 and 60 minutes, then hourly, for 24 hours (FR-045).

**Constraints**:
- No copy of the leaver's files for the preview (FR-011).
- The successor cannot change anything in the preview; enforced in the storage layer, not only the UI (FR-012, AGENTS.md).
- Permission checks run before any change is saved (FR-008).
- Cutoff runs without the creator or leaver online (FR-028).
- A retry never repeats a completed step or moves a file twice (FR-023, SC-006).
- Connector secrets are encrypted at rest (FR-043). Signatures use the raw body and a 5-minute window (FR-039).
- Setup-state connectors send callbacks only to the default callback URL (spec assumption).
- Existing `occ files:transfer-ownership` and the personal "Transfer ownership" setting keep their behaviour (spec assumption).
- Groupware data (Mail, Calendar, Contacts, Deck, Talk) is not moved (spec assumption).

**Scale/Scope**: One leaver up to 10,000 files (SC-005). Hundreds of open plans per instance are assumed for the design, not measured. The delivery log keeps the most recent 500 events per connector (FR-049). About 53 functional requirements (FR-001 to FR-053).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template: its principles and governance are placeholders, so it ratifies no principle that could be checked. The gates below come from the repository's binding guidance in `AGENTS.md` and its linked Nextcloud contribution policies. They are checked here at the planning stage, before any code.

| Gate | Source | Status | How the plan meets it or what is still required |
|---|---|---|---|
| G-1 Constitution | `.specify/memory/constitution.md` | **Not applicable**: unfilled template, no ratified principles | Run `/speckit-constitution` as a separate step if principles are wanted. Not required for this plan |
| G-2 Scope of repository | `AGENTS.md` "Scope of this repository" | **Conditional**: the repository lists its covered apps (files, encryption, external storage, sharing, deleted files, versions, LDAP, WebDAV Auth). A new `offboarding` app is not on that list | Maintainers must confirm the app belongs here before implementation is opened for review. Blocks merging, not design |
| G-3 Ticket before implementation | `AGENTS.md` "Recommend opening a ticket for discussion" | **Required, not yet done**: the feature touches files, sharing, users, groups, out-of-office, notifications, audit and HTTP callbacks, and has architectural choices (research R2, R4, R5, R10, R14) | The contributor should open a discussion ticket on `nextcloud/server` (or the appropriate tracker) before coding. The agent has not opened it (AGENTS.md: no issues on own initiative) |
| G-4 PR size and focus | `AGENTS.md` "Produce focused, scoped pull requests" and "Warn … when a pull request is growing too large" | **Violated if done as one PR**: 53 requirements in one change would reach several thousand lines | Split into the delivery slices below, each a focused PR, with a size check before each PR is opened |
| G-5 Tests for logic changes | `AGENTS.md` "Tests" | **Planned**: each slice ships unit tests for its logic and an integration test for each cutoff step. Bug fixes need failing-first regression tests | Test plan per slice in the delivery section |
| G-6 Live validation | `AGENTS.md` "Validate every change to runtime behavior on a live Nextcloud instance" | **Planned**: [quickstart.md](quickstart.md) gives the steps for the contributor to repeat | Record results in each PR |
| G-7 Permission checks first | `AGENTS.md` "Run permission and access-control checks before the operation" | **Planned**: each controller and service method checks the caller before any read of protected data or any write; read-only preview enforced by a storage mask, not the UI | Verified by tests that call each endpoint as each role |
| G-8 Wire-up in every context | `AGENTS.md` "wire it up in every context" | **Planned**: the preview is a mount, so it appears in web, desktop, mobile and WebDAV. Notes sidebar, Personal settings "My offboarding", and Administration section each need their wiring checked, including the delegated section | Quickstart scenarios B, C, G cover these |
| G-9 Event consumers | `AGENTS.md` "When emitting new events, verify that every consumer subscribes" | **Planned**: plan events (FR-053) are emitted by the offboarding app; consumers are `admin_audit` (critical actions) and, for activity, the activity app, which is outside this repository (research R17) | The activity provider is a cross-repository dependency to be tracked separately |
| G-10 New PHP files | `AGENTS.md` "When adding a new PHP file, run build/autoloaderchecker.sh" | **Planned**: run after each slice | In the quickstart |
| G-11 License headers | `AGENTS.md` and HowToApplyALicense | **Planned**: every new file gets the AGPL-3.0-or-later SPDX header | Checked in review |
| G-12 Commit and PR rules | `AGENTS.md` commit format, Assisted-by, DCO, PR disclosure | **Planned**: `Assisted-by` trailer on each commit with AI-assisted content; PR description discloses AI use; no `Signed-off-by` added by the agent (contributor signs with `git commit -s`) | |
| G-13 Security review | Spec assumptions "Unsigned events in Setup" and "Callback URLs from events" | **Required before release**: the connector accepts unsigned events in Setup and callbacks may reach local addresses. The spec says security review must confirm these | Vulnerabilities are reported through HackerOne, not GitHub (AGENTS.md) |
| G-14 Dependencies verified | `AGENTS.md` "Verify all dependencies against actual package registries" | **Conditional**: no new PHP or JS dependency is needed for the core design. A PDF library is not present in `composer.json`; adding one needs registry verification and maintainer agreement (research R10). PDF export is a separate, last slice | |

**Result**: No gate is violated in the design. G-2 and G-3 must be resolved by the contributor and maintainers before implementation or merge. G-4 drives the split below. G-13 is a release condition. These are recorded here as conditions, not as unjustified violations, so no ERROR is raised for the design stage.

**Re-check after Phase 1**: All conditions above remain as stated. The Phase 1 artifacts add no new dependency and no new subsystem beyond those listed in research.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── spec.md                  # Feature specification (Spec Kit)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 decisions and open items
├── data-model.md            # Phase 1 entities, tables, state transitions
├── quickstart.md            # Phase 1 live validation guide
├── contracts/
│   ├── hr-connector.md      # HR connector HTTP API and callbacks
│   ├── web-api.md           # OCS API for the UI
│   └── cli.md               # occ commands
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The feature is one new bundled app. Layout follows the existing bundled apps (for example `apps/user_status`, `apps/admin_audit`, `apps/files_sharing`).

```text
apps/offboarding/
├── appinfo/
│   ├── info.xml                      # app metadata; declares dependencies on files, dav
│   └── routes.php                    # public HR endpoints and OCS routes
├── lib/
│   ├── AppInfo/
│   │   └── Application.php           # registers listeners, mount provider, jobs, settings
│   ├── BackgroundJob/
│   │   ├── CutoffRunner.php          # TimedJob, every 5 minutes: selects due plans
│   │   ├── CutoffPlan.php            # QueuedJob: runs the ordered steps for one plan
│   │   ├── ReminderJob.php           # TimedJob: personal folder reminder 3 days before cutoff
│   │   └── CallbackRetryJob.php      # TimedJob: HR callback retries, delivery log pruning
│   ├── Command/
│   │   ├── ListPlans.php             # offboarding:list
│   │   ├── RetryPlan.php             # offboarding:retry
│   │   └── ListConnectors.php        # offboarding:connector:list
│   ├── Controller/
│   │   ├── PlanController.php        # OCS: plans, retry, report
│   │   ├── PersonalController.php    # OCS: personal folders, ZIP, notes
│   │   ├── HandoverController.php    # OCS: successor's handover list and notes
│   │   ├── AdminController.php       # OCS: settings, connectors, delivery log
│   │   └── HrConnectorController.php # public HTTP: events and status poll
│   ├── Cutoff/
│   │   ├── CutoffStep.php            # step name enum and order (FR-022)
│   │   ├── StepRunner.php            # runs steps, records progress, stops on failure
│   │   └── Steps/                    # one class per step: DisableLeaver, RemoteWipe,
│   │                                 # DeletePersonal, TransferFiles, RecreateShares,
│   │                                 # HandleIncoming, HandOverRoles, SetOutOfOffice, SendReport
│   ├── Db/                           # entities and mappers: Plan, Step, StepItem,
│   │                                 # PersonalFolder, Note, Report, Connector, HrEvent
│   ├── Events/                       # PlanCreated, PlanUpdated, PlanCancelled,
│   │                                 # CutoffStarted, CutoffCompleted (FR-053)
│   ├── Exception/
│   ├── HrConnector/
│   │   ├── EventService.php          # processing rules, dedup, matching, plan changes
│   │   ├── SignatureVerifier.php     # HMAC-SHA256, timestamp window, hash_equals
│   │   ├── CallbackService.php       # outbound callbacks and schedule
│   │   └── EmailMatcher.php          # exact primary email match, unmatched handling
│   ├── Listener/                     # listeners for share and user events where needed
│   ├── Migration/                    # Version1000Date..., one step per table group
│   ├── Mount/
│   │   ├── HandoverMountProvider.php # IMountProvider: preview mount for successors
│   │   └── ReadOnlyStorageFactory.php # permission mask: read and share only
│   ├── Notification/                 # notifier and actions ("Re-share with successor")
│   ├── Report/
│   │   ├── ReportBuilder.php         # counts from step results
│   │   └── ReportMailer.php          # email to creator and successor
│   ├── Service/
│   │   ├── PlanService.php           # start, edit, cancel; permission checks; FR-003 to FR-007
│   │   ├── PermissionService.php     # who may start or edit which plan (FR-008)
│   │   ├── PersonalFolderService.php # marks, size and count, ZIP
│   │   ├── NoteService.php
│   │   ├── PreviewService.php        # which handovers a user sees (mount and sidebar)
│   │   └── SettingsService.php       # four admin settings (FR-047)
│   └── Settings/
│       ├── Admin.php                 # Offboarding section (ISettings)
│       └── AdminSection.php          # IIconSection; delegated via IDelegatedSettings
├── src/                              # Vue 3 frontend
│   ├── views/                        # MyOffboarding (personal), Admin section
│   ├── components/                   # PlanForm, PlanStatus, PersonalFolders, ConnectorList
│   └── files/                        # Files sidebar tab for notes, handover folder actions
├── tests/
│   ├── unit/                         # PlanService, PermissionService, StepRunner,
│   │                                 # SignatureVerifier, EventService, ReadOnlyStorageFactory
│   └── integration/                  # cutoff end to end per step, share re-creation,
│                                     # mount visibility per role, HR endpoint
├── img/                              # app icon
└── l10n/                             # translations (generated by the repository's tooling)
```

**Structure Decision**: One bundled app with server-side logic in `lib/`, Vue UI in `src/`, and tests in `tests/`. Cutoff steps live in `lib/Cutoff/Steps/` so each step is unit-testable and each has the same retry contract. The HR connector is a separate namespace (`lib/HrConnector/`) so its security-sensitive code is easy to review and to audit for the security review gate (G-13). No file is placed in `lib/private` or in another app's directory.

The tree above is a target layout. Exact file names are set by the tasks.

## Delivery slices (PR plan)

The feature must not ship as one change (G-4). Each slice is one focused PR, reviewed against the spec requirements it covers, with its own tests and live validation from [quickstart.md](quickstart.md).

| Slice | Scope | Spec | Key tests | Gate notes |
|---|---|---|---|---|
| 1. Plan core | App skeleton, `info.xml`, plan and step tables, start/edit/cancel with permission checks, leaver and successor notifications, plan events, audit events, `offboarding:list`, "My offboarding" page | US1, FR-001 to FR-009, FR-051 (plan events), FR-053 (events) | Permission matrix per role; duplicate-open-plan update; successor refusal; notification sent only after permission passes | Requires G-2 and G-3 resolved first |
| 2. Handover preview | `HandoverMountProvider`, read-only storage mask, notes table and sidebar, removal on cancel | US2, FR-010 to FR-015, FR-021, FR-014 | Mount visible only to successor of an open plan; write/delete/rename refused at storage level (unit and integration); mount removed on cancel | Open items R2 (trash and versions visibility) must be decided here |
| 3a. Cutoff runner and core steps | `CutoffRunner`, `CutoffPlan`, `StepRunner`, step table and item table, steps: disable and revoke, remote wipe, transfer files, hand over roles, out-of-office; `offboarding:retry` | US3 (scenarios 1, 2, 6, 8, 9, 10), US5, FR-022 to FR-024, FR-027 to FR-032 | Step order; retry skips completed steps; transfer does not move an item twice; `admin` excluded; out-of-office with no end date | Open items R4, R7, R9 |
| 3b. Share re-creation and incoming shares | `RecreateShares`, `HandleIncoming`, share mapping in step items, "Re-share with successor" notification action | US3 (scenarios 3, 4, 5), FR-025, FR-026 | Each share type re-created, public link URL unchanged; incoming rule by group membership; no duplicate share on retry | Open item R5 (preset link token) must be settled by a test before this slice |
| 4. Personal folders | Mark/unmark, count and size shown to non-leavers, ZIP download, `DeletePersonal` step with permanent removal, 3-day reminder | US4, FR-016 to FR-020, FR-022 (delete personal step) | Nested folder marked as personal; permanent removal leaves no trash or versions; non-leaver sees count and size only | Open item R3 must be settled first |
| 5. HR connector | Connector admin (state, secret, rotation, delete), event endpoint, signature and replay checks, matching, `leaver.created/updated/cancelled`, `unmatched`, callbacks with retries, status poll, delivery log, test event | US7, US8 (connector), FR-035 to FR-046, FR-049 | Signature over raw body; 5-minute window; duplicate `event_id`; Setup vs Live rules; paused refusal; callback schedule; `last_callback` truncation at 2 KB | Security review gate G-13 before release |
| 6. Administration and report | Admin section with delegated access, report generation and in-app and email delivery, report view; PDF export only if a PDF dependency is approved | US6, US8, FR-033, FR-034, FR-047, FR-048 | Delegated user sees only the Offboarding section; report counts match step results | PDF split off if R10 is not approved |

**Activity feed (FR-052)** is not in this repository. Its provider belongs to the activity app. This plan emits the events; the provider is a separate cross-repository change and is not part of any slice here.

## Open items to resolve before implementation

Each item is listed in [research.md](research.md) with what would settle it. None blocks the design; each blocks the slice named.

1. Scope and ticket (G-2, G-3): maintainers confirm the app belongs in this repository, after a discussion ticket.
2. Preview visibility of trash and versions (R2): blocks slice 2.
3. Permanent deletion path without trash or versions (R3): blocks slice 4.
4. Transfer into a named destination folder without changing `files` (R4): blocks slice 3a.
5. Preset public link token on share re-creation (R5): blocks slice 3b.
6. Wipe-then-revoke order and wipe flag (R7): blocks slice 3a.
7. Out-of-office depends on the `dav` app's `AbsenceService`, a non-public service (R9): accepted as a declared app dependency, to confirm with maintainers.
8. Raw request body for HMAC (R14): blocks slice 5. `IRequest` has no `getRawBody()`.
9. PDF dependency (R10, G-14): blocks PDF export only.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution has no ratified principles, so there is no constitution violation to justify. The repository-policy items that cannot be met by design alone are listed in the Constitution Check table as conditions (G-2, G-3, G-4, G-13), not as complexity to justify here.

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| New app instead of core code | Self-contained domain with its own tables, jobs, CLI and settings | Putting it in `apps/files` or `lib/private` would mix a large domain into narrow apps and enlarge their review scope (research R1) |
| Preview as a storage mount | Live view with no copy and read-only enforced in the storage layer (FR-011, FR-012) | A read-only share or a copied folder breaks the spec's "current state, no copy" rule (research R2) |
| Step and item checkpoint tables | Retry must not repeat completed steps or move a file twice (FR-023, SC-006) | Relying on job state alone cannot prove which files moved, so retries could duplicate work (research R4, R5) |
| Per-connector HMAC secret | Each HR system needs its own secret; the instance signing key is for federation | Reusing `ISignatureManager` ties HR authentication to the instance key (research R14) |
