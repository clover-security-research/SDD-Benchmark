# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A new bundled, default-enabled app `apps/offboarding` adds a planned offboarding workflow: a plan (leaver, successor, last working day), a read-only handover preview for the successor, personal folders and notes for the leaver, an automated eight-step cutoff, a handover report, and a signed HR connector.

Technical approach, in one paragraph: plans and their step records live in the app's own tables; every action is authorised by one service that evaluates the actor's current rights against the leaver, mirroring the checks the provisioning API makes before disabling an account. The preview is a mount of the leaver's home storage in the successor's files, wrapped read-only and filtered so personal folders do not exist in it; deleted files and versions come through the trash and versions backend extension points. The cutoff is claimed by a 5-minute timed job that disables the account at once and queues the long-running steps, each of which works from a persisted list so a retry never repeats work. File and share transfer reuse the existing ownership-transfer service after a behaviour-preserving refactor. Role handover is capped by the current rights of whoever last named the successor. The HR connector is a public JSON endpoint authenticated by an HMAC over timestamp, method, target and body; unsigned Setup samples are only recorded; callbacks go only to admin-approved origins with redirects disabled.

Decisions and their reasons are in [research.md](./research.md) (R-01 – R-34). Five of them interpret or depend on something outside the specification and are marked **⚠ confirm** there: PR split and discussion ticket (R-02), refactor of the ownership-transfer service (R-18), PDF library (R-24), telemetry transport (R-25), out-of-office end date (R-34).

## Technical Context

**Language/Version**: PHP ^8.3 (server and app back end); TypeScript with Vue 3.5 (front end); Node ^24 for the build

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\AppFramework`, `OCP\Files`, `OCP\Share`, `OCP\Group`, `OCP\BackgroundJob`, `OCP\Notification`, `OCP\Activity`, `OCP\Mail`, `OCP\Security\ICrypto`/`ISecureRandom`, `OCP\Http\Client`, `OCP\Log\Audit`); bundled apps `files` (ownership transfer), `files_sharing`, `files_trashbin`, `files_versions`, `dav` (absence), `settings` (delegation, account list); `@nextcloud/vue` 9, `@nextcloud/files`, `@nextcloud/axios`, Pinia. One possible new PHP dependency for PDF output, not yet verified (research R-24); no other new dependencies

**Storage**: The instance database through `OCP\IDBConnection` / `QBMapper` (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); ten new tables prefixed `offb_` ([data-model.md](./data-model.md)); three app-config values; no files written to user storage except the transfer itself

**Testing**: PHPUnit via `./autotest.sh <db> apps/offboarding` (unit and `DB` group); Vitest for front-end units; Playwright for end-to-end (`tests/playwright/e2e/offboarding`); Psalm and the OpenAPI checker in CI; manual validation on a live instance per [quickstart.md](./quickstart.md)

**Target Platform**: Nextcloud server 36 on Linux; all supported databases; web UI plus existing desktop, mobile and WebDAV clients without client changes

**Project Type**: Bundled Nextcloud app (PHP back end + Vue front end) inside the server monorepo, with one small refactor in `apps/files`

**Performance Goals**: Account unusable within 10 minutes of cutoff time (SC-002); preview visible within 1 minute of saving a plan and always current (SC-005); HR event acknowledged immediately and processed within 5 minutes (SC-009); HR endpoint answers without database writes for unknown connectors

**Constraints**: Background jobs must run by cron at least every 5 minutes; cutoff steps must be resumable and idempotent; personal-folder names must never leave the leaver's own API responses; no request without a valid connector signature may change state; outgoing callbacks only to approved origins; table/column/index names within Nextcloud's length limits; all user-visible strings translatable (`IL10N`, `@nextcloud/l10n`)

**Scale/Scope**: Instances from tens to hundreds of thousands of accounts; leavers with up to millions of files and thousands of shares (work lists are processed row by row, never loaded whole); up to 500 delivery-log entries per connector; about 7 user stories, 71 functional requirements; estimated well over 10 000 changed lines, to be delivered as 7 pull requests (research R-02)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The binding rules for this repository are in `AGENTS.md`; they are used as the gates here.

| Gate (source: AGENTS.md) | Status | How the plan meets it |
|---|---|---|
| Access checks run before the operation they guard, on the server, never only in the UI | PASS | Single `PlanAuthorization` service called first in every controller method, command, job and HR processor (R-03). UI visibility is cosmetic (R-32). |
| Every logic change has tests that fail if the logic breaks; security rules verified | PASS | Test layout in R-33; each authorisation, signature, callback-destination, role-cap and personal-folder rule gets a negative test. |
| Reuse existing helpers instead of re-implementing | PASS | Ownership transfer (R-18), absence service (R-34), share manager, trash/version backends (R-14), notifications, activity, audit event (R-22), delegated settings (R-04). |
| User-facing functionality wired in every context the component is used | PASS | Preview works through the mount layer for web, sync clients and WebDAV; Files sidebar tab and file action registered through the public Files API. Public share pages: preview shares cannot be public links, so no public-page surface. |
| Dependencies verified against registries | OPEN, non-blocking | Only candidate is a PDF library; the plan forbids adding it until verified in `nextcloud/3rdparty` / Packagist (R-24). Everything else uses what is already in the repository. |
| Focused pull requests; warn when large; ticket before complex work | PASS with action for the contributor | Split into 7 PRs; contributor to open a discussion ticket first (R-02). The agent does not open tickets or PRs itself. |
| New files carry SPDX headers; new PHP files → `build/autoloaderchecker.sh` | PASS | Listed in the quality steps below. |
| Conventional commits with `Assisted-by` trailer, no `Signed-off-by` by the agent | PASS | Applies at implementation time. |
| Runtime behaviour validated on a live instance | PASS | [quickstart.md](./quickstart.md) gives the steps for the contributor. |
| Security findings are not filed as public issues | PASS | The spec's "Decisions that tighten the PRD" are design decisions, handled in this plan. |

**Result before Phase 0**: no violations. **Re-check after Phase 1**: no violations; the one open item (PDF library) is isolated behind a single endpoint and does not block the other stories.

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
apps/offboarding/
├── appinfo/
│   ├── info.xml                 # id, namespace, commands, background jobs, settings,
│   │                            # trash/versions backends, activity
│   └── routes.php               # the two public HR routes; OCS routes via attributes
├── composer/                    # generated autoloader (build/autoloaderchecker.sh)
├── img/                         # app.svg, app-dark.svg
├── lib/
│   ├── AppInfo/Application.php  # listeners, notifier, mount provider, setup check
│   ├── Activity/                # provider, setting
│   ├── BackgroundJob/           # CutoffSchedulerJob, RunCutoffJob, ReminderJob,
│   │                            # ProcessHrEventJob, SendCallbackJob, CleanupJob
│   ├── Command/                 # ListPlans, RetryPlan, ListConnectors, Stats
│   ├── Controller/              # PlanController, LeaverController, NotesController,
│   │                            # ReshareController, SettingsController,
│   │                            # ConnectorController (OCS); HrController (public)
│   ├── Cutoff/                  # CutoffRunner + one class per step (Step1Disable … Step8Report)
│   ├── Db/                      # entities and mappers for the offb_* tables
│   ├── Events/                  # PlanCreatedEvent, … (contracts/events.md)
│   ├── Exception/
│   ├── Files/                   # HandoverPreviewMountProvider, HandoverPreviewMount,
│   │                            # PersonalFolderFilter (storage + cache wrapper),
│   │                            # PreviewTrashBackend, PreviewVersionsBackend
│   ├── Hr/                      # SignatureVerifier, FieldMapper, AccountMatcher,
│   │                            # CallbackDestinationPolicy, EventProcessor, presets/
│   ├── Listener/                # user, share, node, template-rendered listeners
│   ├── Migration/               # Version1000Date… schema
│   ├── Notification/Notifier.php
│   ├── Report/                  # ReportBuilder, mail template, PDF renderer
│   ├── Service/                 # PlanService, PlanAuthorization, OffboardingAdmins,
│   │                            # PersonalFolderService, NoteService, PreviewShareService,
│   │                            # RoleHandoverPolicy, ConnectorService, StatisticsService
│   ├── Settings/                # Admin (IDelegatedSettings), AdminSection, Personal, PersonalSection
│   ├── SetupChecks/             # cron interval check
│   └── ResponseDefinitions.php
├── src/
│   ├── settings-admin.ts        # settings, connectors, delivery log, plans
│   ├── settings-personal.ts     # My offboarding
│   ├── settings-users.ts        # "Start offboarding" action + dialog in the account list
│   ├── files-init.ts            # personal-folder action and marker, notes sidebar tab
│   ├── components/  views/  services/  store/
├── tests/                       # PHPUnit, mirroring lib/
├── l10n/                        # managed by Transifex
└── openapi.json                 # generated

apps/files/lib/Service/OwnershipTransferService.php   # behaviour-preserving refactor (R-18)
apps/files/tests/Service/OwnershipTransferServiceTest.php

tests/playwright/e2e/offboarding/                     # end-to-end specs

# registration of the new bundled app
core/shipped.json            .gitignore             psalm.xml
REUSE.toml                   .tx/config             .github/CODEOWNERS
vite.config.ts               openapi.json           build/integration/features/provisioning-v1.feature
```

**Structure Decision**: One new bundled app following the layout of `apps/webhook_listeners` (PHP in `lib/` by responsibility, tests mirroring it, generated composer autoloader) with its front end built by the repository's root Vite configuration like every other bundled app. The only production code outside the app is the refactor of `apps/files/lib/Service/OwnershipTransferService.php`; `admin_audit`, `settings`, `dav`, `files_trashbin` and `files_versions` are used through their existing extension points and are not modified.

## Design Overview

Details are in the Phase 0/1 documents; this section ties them to the stories.

### Components and requirement coverage

| Area | Main classes | Requirements | Research |
|---|---|---|---|
| Plans | `PlanService`, `PlanAuthorization`, `PlanController`, `Notifier`, listeners for user deletion/disable | FR-001 – FR-013 | R-03 – R-08 |
| Preview | `HandoverPreviewMountProvider`, `PersonalFolderFilter`, trash and versions backends, `PreviewShareService`, share listeners | FR-014 – FR-022 | R-13 – R-15, R-17 |
| Personal folders | `PersonalFolderService`, `LeaverController`, `ReminderJob`, node-deletion listener | FR-023 – FR-029 | R-16 |
| Cutoff | `CutoffSchedulerJob`, `RunCutoffJob`, `CutoffRunner`, `Step1…Step8` | FR-030 – FR-040 | R-09 – R-12, R-18, R-19, R-34 |
| Roles | `RoleHandoverPolicy`, `Step6Roles` | FR-041 – FR-044 | R-20 |
| Report | `ReportBuilder`, PDF renderer | FR-045, FR-046 | R-24 |
| HR connector | `HrController`, `SignatureVerifier`, `EventProcessor`, `CallbackDestinationPolicy`, `SendCallbackJob`, `ConnectorController` | FR-047 – FR-065 | R-26 – R-31 |
| Admin, audit, metrics | `Settings\Admin`, commands, audit events, activity provider, `StatisticsService` | FR-066 – FR-071 | R-04, R-21, R-22, R-25 |

### Security-relevant design rules

These follow from the specification's requirements and "Decisions that tighten the PRD"; each must have a test that fails when the rule is removed.

1. **No trust in the client or in stored rights.** Every endpoint resolves the plan, then calls `PlanAuthorization` with the current user; rights at creation time are not stored or reused (FR-003). A refused view is indistinguishable from "not found".
2. **Leaver identity is never an authorisation to manage.** The leaver endpoints check `plan.leaver_uid === current user` and plan state; manager endpoints refuse when the actor is the leaver (FR-004, FR-023).
3. **Instance-admin leavers** are manageable by instance admins only, on every path including HR events and Setup-sample apply (FR-004, FR-058).
4. **Role handover cannot exceed the namer's rights**, computed at cutoff, with "no rights left" meaning nothing is granted; `admin` is never granted (FR-041/042, SC-007).
5. **The preview is read-only and filtered below the API layer** (storage and cache wrappers), so WebDAV, search, previews and direct file-ID access behave the same; the mount exists only for the current successor of an `in_handover` plan (FR-014 – FR-017).
6. **Preview shares** are limited to internal, read-only, non-reshareable shares in the share-creation hook, and are removed on cancel, successor change and personal marking (FR-018/019).
7. **Personal-folder data** (names, paths, file IDs) is returned only by the leaver endpoints; reports, notifications, audit entries, callbacks and statistics are built from counts and sizes (FR-027). Deletion bypasses the trash and removes recorded trash entries and versions; foreign content is detached, never deleted (FR-026).
8. **HR endpoint**: constant response for all unauthenticated failures; HMAC over timestamp, method, target and body with constant-time comparison; 5-minute window; event-ID idempotency; body limit; brute-force and rate limiting; unsigned Setup samples are stored but never queued for processing (FR-049 – FR-055, FR-064).
9. **Connector secret** is generated server-side, returned once, stored encrypted, excluded from serialisation and logs (FR-048).
10. **Callbacks**: destination must match an admin-approved origin; local addresses only where an admin flagged the origin; redirects disabled; stored response capped at 2 KiB; payload from a fixed vocabulary (FR-060 – FR-063).
11. **Plain text everywhere**: manager message, notes, out-of-office template placeholders and display names are inserted as text, validated for length on the server, and rendered without HTML interpretation (FR-011, FR-020, FR-038). Folder names derived from display names are sanitised and made unique (FR-022, FR-035).
12. **One run per plan** through an atomic claim; steps are idempotent through persisted work lists (FR-031/032).
13. **Sharing policy is not bypassed** when incoming shares move: new shares are created through the share manager as the original sharer (FR-037).

### Delivery order

Matches the priorities in the specification and the PR split in R-02.

1. **Foundation + Story 1 (P1)**: app skeleton and registration as bundled app, migrations for plans and steps, authorisation, plan API, account-list action, *My offboarding* (read-only), notifications, e-mail, activity, audit, events, `plans:list`.
2. **Story 2 (P1)**: scheduler and runner, steps 1, 3, 4, 7, 8, refactor of the ownership-transfer service, report (web, notification, e-mail), retry (web and `occ`), setup check.
3. **Story 3 (P2)**: preview mount, filter wrapper, trash and versions backends, preview shares, notes read path.
4. **Story 4 (P2)**: personal folders (mark, unmark, ZIP, reminder), notes write path, step 2.
5. **Story 5 (P2)**: step 5 with re-share requests, step 6 with role caps.
6. **Story 6 (P3)**: connectors, HR endpoints, processing, callbacks, delivery log, test event, Setup-sample apply.
7. **Story 7 (P3)**: remaining admin UI, `connectors:list`, statistics, PDF download once the dependency question (R-24) is settled.

Steps that a PR does not yet implement are recorded as `skipped` with reason `not_available`, so the cutoff is usable from PR 2 on.

### Quality steps for every PR

- SPDX header on every new file; `bash build/autoloaderchecker.sh` after adding PHP files; `bash build/openapi-checker.sh` after changing controllers.
- `composer run cs:check`, `composer run psalm`, `npm run lint`, `npm run stylelint`.
- `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` (and `pgsql` before review); `npm run test`; relevant Playwright specs.
- Manual validation of the PR's stories on a live instance following [quickstart.md](./quickstart.md); the contributor repeats it.
- Commits in Conventional Commits format with scope `offboarding` (or `files` for the refactor) and the `Assisted-by` trailer; the contributor adds the sign-off.

## Open Items for the Contributor

None of these block starting PR 1.

| Item | Needed before | Reference |
|---|---|---|
| Open a discussion ticket in `nextcloud/server` describing the feature and the PR split; confirm the spec's "Decisions that tighten the PRD" with the PRD author | PR 1 is submitted | R-02 |
| Agree to the refactor of `OwnershipTransferService` with the Files maintainers | PR 2 | R-18 |
| Check `nextcloud/3rdparty` for a PDF library; if none, verify and propose one there | PR 7 | R-24 |
| Follow-up in the `survey_client` repository for telemetry reporting | after PR 7 | R-25 |
| Confirm far-future end date for the out-of-office record | PR 2 | R-34 |
| HR product presets named in the PRD (not part of the specification) | PR 6 | R-30 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The constitution file defines no principles; the repository's agent guidelines used as gates are all met or have an explicit action for the contributor.
