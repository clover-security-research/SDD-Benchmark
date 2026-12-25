# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A planned workflow for people leaving an organisation: an authorised person or an HR system starts an offboarding plan with a successor and a last working day; during the handover period the successor previews the leaver's files and the leaver sets personal folders aside; at cutoff the account is disabled and files, shares and team roles pass to the successor, followed by an out-of-office reply and a report.

Technical approach: a new bundled, default-enabled app `apps/offboarding` in PHP with a Vue 3 interface. It stores plans, markings, notes, cutoff steps, an item ledger, connectors, events and callbacks in its own tables. A timed background job starts due cutoffs; a queued job per plan runs eight recorded, repeatable steps. Files and outgoing shares move through the existing `OwnershipTransferService` in `apps/files`, whose phases are made callable one by one without changing its current callers. The preview is a read-only mount of the leaver's home storage that hides personal folders. The HR entry point is a public route protected by an HMAC over method, path, timestamp and body. One policy service decides every permission on the server at the time of the request. Details and alternatives: [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.3 (server, `composer.json` requires `^8.3`); TypeScript with Vue 3.5 (web interface)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\AppFramework`, `OCP\BackgroundJob`, `OCP\Files`, `OCP\Share`, `OCP\Group\ISubAdmin`, `OCP\Settings\IDelegatedSettings`, `OCP\Security\ICrypto`, `OCP\Http\Client`, `OCP\Notification`, `OCP\Mail`, `OCP\Activity`, `OCP\Log\Audit`); bundled apps `files` (ownership transfer), `dav` (out of office), `files_sharing`, `files_trashbin`, `files_versions`, `settings`; `@nextcloud/vue` 9, Pinia, Vite 7. One new library is proposed for the report PDF only: `tecnickcom/tc-lib-pdf`, to be added through `nextcloud/3rdparty` ([research R20](./research.md))

**Storage**: The server's database through `IDBConnection`/`QBMapper` (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); eight new tables ([data-model.md](./data-model.md)); app configuration through `IAppConfig`; files through the server's storage layer

**Testing**: PHPUnit 11 (`NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`), Vitest for components, Playwright for end-to-end journeys, Psalm, PHP-CS-Fixer, the OpenAPI checker

**Target Platform**: Nextcloud server 36 on Linux; web interface in supported browsers; preview folder reachable by desktop and mobile clients through WebDAV

**Project Type**: Bundled app inside the server monorepo (PHP backend, OCS API, public HTTP entry point, command line, Vue front end)

**Performance Goals**: Cutoff starts within 5 minutes of its time (FR-029); the leaver cannot sign in or sync within 5 minutes of cutoff start (SC-003); a plan from an HR event is visible within 5 minutes (SC-008); the preview mount adds one indexed query per file-system setup of a successor and none for other accounts

**Constraints**: Permission checked on the server before every read or change (FR-011); personal folders visible to others as count and size only (FR-027); no request without proof of the connector secret may change a plan or account, cause an outbound request or reveal account existence (SC-006); callbacks only to approved destinations, redirects not followed (FR-053, FR-054); cutoff steps repeatable without duplicates (FR-035); existing ownership transfer unchanged for its callers (FR-067); HR request body at most 64 KB

**Scale/Scope**: Instances from tens to tens of thousands of accounts; accounts with very large file trees (cutoff may run for hours, resumable); 67 functional requirements; 8 tables; about 30 API routes; 3 commands; 4 timed background jobs plus one queued job per cutoff. Too large for one pull request — see [Delivery slices](#delivery-slices)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no principles have been ratified. Nobody was available to ratify one, so the gates below are taken from the repository's binding contributor rules in `AGENTS.md`. This substitution is recorded here as the decision for this step.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Access-control checks run before the operation they guard and never only in the interface | PASS — required by FR-011 | PASS — single `PlanAccessService`, called first in every controller, job pre-check and notification action ([R2](./research.md), [contracts/ocs-api.md](./contracts/ocs-api.md)) |
| Reuse existing helpers instead of re-implementing them | PASS | PASS — transfer, sub-admin checks, delegation, remote wipe, absence, rate limiting, audit event, HTTP client and streamer are reused ([R7–R19](./research.md)) |
| Every logic change comes with tests; bug-prone security rules get negative tests | PASS | PASS — test layout in [R22](./research.md); one negative test per refusal |
| User-facing functionality is wired up in every context of the affected component | PASS | PASS — preview folder through the mount for all clients; notes through a DAV property; public share pages and pickers are not affected; sharing from the preview is restricted on the server |
| Dependencies verified against real registries | PASS | PASS — the only new package was checked on Packagist; it lives in another repository and is isolated to one slice |
| Focused pull requests; warn before several thousand changed lines; discussion ticket for multi-subsystem work | **FLAG** | **FLAG, justified** — see Complexity Tracking and Delivery slices |
| New files carry SPDX headers; new PHP files followed by `build/autoloaderchecker.sh` | PASS | PASS — part of every slice's checklist |
| Validation on a live instance | PASS | PASS — [quickstart.md](./quickstart.md) |
| Security findings are not filed as public issues | PASS | PASS — the differences from the PRD are documented in the spec for the PRD author, not as issues |

No unresolved "NEEDS CLARIFICATION" remains. No gate fails; one is flagged and justified.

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
│   ├── hr-connector.md
│   └── commands-and-events.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/
│   ├── info.xml                  # id, namespace Offboarding, commands, background jobs, delegated admin section
│   └── routes.php                # only for the non-OCS routes if attributes do not cover them
├── composer/                     # generated autoloader (build/autoloaderchecker.sh)
├── img/
├── lib/
│   ├── AppInfo/Application.php   # listeners, mount provider, notifier, DAV plugin, capabilities
│   ├── Activity/                 # provider and setting
│   ├── BackgroundJob/            # CutoffDispatchJob, CutoffJob, CallbackDeliveryJob, EventLogCleanupJob, ReminderJob
│   ├── Command/                  # ListPlans, Retry, ListConnectors
│   ├── Controller/               # PlanController, LeaverController, IncomingShareController,
│   │                             # SettingsController, ConnectorController, HrEventController, ReportController
│   ├── Cutoff/                   # CutoffRunner, CutoffPrecheck, RoleHandoverPolicy, Step/ (eight step classes)
│   ├── Dav/                      # PROPFIND plugin for the note property
│   ├── Db/                       # entities and mappers for the eight tables
│   ├── Event/                    # PlanCreatedEvent, PlanUpdatedEvent, PlanCancelledEvent, CutoffStartedEvent, CutoffCompletedEvent
│   ├── Exception/
│   ├── Hr/                       # SignatureVerifier, FieldMapper, EventProcessor, AccountMatcher, CallbackSender, DestinationPolicy
│   ├── Listener/                 # share guard for the preview, marking path tracking, account and group deletion, email-origin flag
│   ├── Migration/
│   ├── Mount/                    # HandoverPreviewMountProvider, exclusion and deleted-files storage wrappers
│   ├── Notification/Notifier.php
│   ├── Report/                   # report builder, PDF renderer
│   ├── Service/                  # PlanService, PlanAccessService, PersonalFolderService, NoteService,
│   │                             # PlanNotifier, ConnectorService, StatisticsService
│   ├── Settings/                 # Admin (delegable), AdminSection, Personal ("My offboarding")
│   └── ResponseDefinitions.php
├── src/                          # Vue 3 / TypeScript
│   ├── settings-admin.ts         # Offboarding section: settings, plans, connectors, delivery log
│   ├── settings-personal.ts      # My offboarding
│   ├── settings-users.ts         # "Start offboarding" action in Accounts
│   ├── files-init.ts             # personal marking, notes, preview details in Files
│   ├── components/  services/  store/  views/
├── tests/                        # PHPUnit, mirroring lib/
├── openapi.json
└── l10n/

apps/files/lib/Service/OwnershipTransferService.php   # phases made public; target name; encrypted folders; share failures returned
apps/files/tests/Service/                             # extended tests proving unchanged behaviour of transfer()
core/shipped.json                                     # offboarding in shippedApps and defaultEnabled
vite.config.ts                                        # front-end entry points of the app
tests/playwright/e2e/offboarding/                     # end-to-end journeys for the P1 stories
```

**Structure Decision**: One new bundled app, `apps/offboarding`, following the layout of existing bundled apps (`apps/files_reminders`, `apps/webhook_listeners`): PHP under `lib/` by concern, tests under `tests/`, TypeScript sources under `src/` built by the root Vite configuration. The only edits outside the app are the three listed above. No change to `admin_audit`, `dav`, `settings` or `lib/` is planned; they are used through their existing interfaces.

## Design decisions that carry the security requirements

These are the points where a shortcut would break a "MUST NOT" of the spec. Each links to its research entry.

1. **One permission decision point** — `PlanAccessService` decides start, view, change, cancel, confirm, retry, role assignment, leaver-only and successor-only actions from current rights; refusals and unknown targets look the same ([R2](./research.md)).
2. **Re-check at cutoff** — nobody is disabled until leaver, successor and the creator's (or connector's) standing are verified again ([R5](./research.md)).
3. **Confirmation is explicit** — a change made by an administrator to a team lead's plan does not count as confirmation; only `POST plans/{id}/confirm` lifts the team-lead limits of FR-039.
4. **Personal folders** — markable only in the leaver's home storage; hidden from the preview at storage level; deleted with trash and versions; represented everywhere else by one count-and-size helper ([R8](./research.md), [R10](./research.md), [R14](./research.md)).
5. **Preview** — read and share only, user shares only, read-only, no re-share, ended in the same request as a cancellation or successor change ([R14](./research.md)).
6. **Role handover bounds** — computed once at cutoff start by `RoleHandoverPolicy`; administrative groups are never assignable through a plan ([R12](./research.md)).
7. **Incoming shares** — own handler with the group filter; never more permissions; sharer-only actions re-checked when used ([R11](./research.md)).
8. **HR entry point** — random address, HMAC over method, path, timestamp and body, constant-time comparison, uniform refusals, idempotency that unsigned traffic cannot poison, Setup events recorded only ([R16](./research.md), [R17](./research.md)).
9. **Callbacks** — approved destinations only, no redirects, internal addresses only by explicit approval, signed, five fields ([R18](./research.md)).
10. **Secrets** — connector secret encrypted at rest, returned once, absent from logs, audit entries and API objects.

## Delivery slices

The repository's contribution rules ask for focused pull requests and a discussion ticket before work that spans subsystems. Recommended before any code: open a discussion ticket with the maintainers that links this plan and the spec's list of differences from the PRD. Proposed slices, each independently testable and mergeable in order:

1. **Transfer service** — `apps/files` refactoring with tests; no behaviour change.
2. **Plans** — app skeleton, tables, `PlanAccessService`, plan API, notifications, audit, events, settings and delegation, command line list (Story 1).
3. **Cutoff core** — dispatcher, pre-check, runner, steps 1, 3, 4, 7, retry (Story 2).
4. **Personal folders** — marking, ZIP, reminder, step 2 (Story 3). Slices 2–4 are the minimum viable feature; the app is added to `defaultEnabled` in `core/shipped.json` only with slice 4.
5. **Preview** — mount, wrappers, share guard, notes (Story 4).
6. **Roles and incoming shares** — steps 5 and 6, sharer actions (Story 5).
7. **HR connector** — connectors, events, callbacks, polling, delivery log (Story 6).
8. **Report and traceability** — step 8, report page and email, activity, statistics; PDF once the library is available (Story 7).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature far exceeds the size of one focused pull request and touches several subsystems | The spec describes one product feature with seven user stories that share one data model | Delivering it as one change would be unreviewable; it is split into the eight slices above and starts with a discussion ticket |
| Edit to `apps/files` from a feature that lives in another app | Steps 3 and 4 need a retry boundary between moving files and restoring shares, an explicit target name and end-to-end encrypted folders to pass through | Re-implementing the transfer in the app would duplicate subtle share-rewriting logic; calling `transfer()` unchanged cannot meet FR-033, FR-035 or the encrypted-folder edge case |
| New third-party library for one output format | FR-041 requires a downloadable PDF and the server has no PDF library | Hand-written PDF output cannot render Unicode names without font embedding; the dependency is confined to slice 8 |
| Item ledger table in addition to step records | FR-035 forbids duplicates on retry and SC-009 requires report figures to match what moved | Step-level status alone cannot tell which shares, memberships or notifications were already done when a step is repeated |

## Phase status

- Phase 0 (research): complete — [research.md](./research.md); all unknowns resolved, open points for people listed there.
- Phase 1 (design): complete — [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).
- Constitution Check re-evaluated after design: no failures; one flag, justified above.
- Phase 2 (tasks): not part of this command.
