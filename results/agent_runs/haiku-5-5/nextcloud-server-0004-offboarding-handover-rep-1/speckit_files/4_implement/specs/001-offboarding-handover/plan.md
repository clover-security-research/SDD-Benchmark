# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` (name only; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output: [research.md](research.md). Phase 1 output: [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).

## Summary

Offboarding and Handover adds a planned leaver workflow to Nextcloud 36. A team lead or admin saves a plan with a leaver, a successor and a last working day. The successor sees a read-only *Handover from <leaver>* folder straight away. At cutoff, a scheduled job disables the leaver, removes personal folders, moves the leaver's files and shares to the successor, hands over groups and group-admin roles, sets an out-of-office reply, and sends a report. An HR system can drive the same plans through signed events, and each cutoff step is recorded so a failed run can be retried from that step.

**Technical approach** (details in [research.md](research.md)): a new bundled app `apps/offboarding`. The cutoff runs as a `TimedJob` every 5 minutes, claims each plan atomically, and records each step in its own table. The preview is an `IMountProvider` wrapped in a read-only, Personal-filtering storage. Existing capabilities are reused where they exist: user disable and token revocation, remote wipe marking, `OwnershipTransferService` for files, the share manager, sub-admin and group APIs, notifications, mail and the admin audit log. The HR connector is a public OCS endpoint authenticated with HMAC-SHA256, with callbacks sent by a retry job.

## Technical Context

**Language/Version**: PHP (the repository's supported PHP version, as used by `apps/files_reminders`); TypeScript and Vue for the frontend.

**Primary Dependencies**: Nextcloud server APIs only, except one new Composer dependency for the PDF report, which is chosen and license-checked in PR3 (research R-12). No new JavaScript dependency is planned beyond what the repository already uses.

**Storage**: Six tables under the `oc_offboarding_` prefix: plans, step runs, personal marks, notes, HR connectors and HR events (see [data-model.md](data-model.md)). Connector secrets are encrypted with `ICrypto`. Files stay in the leaver's and successor's existing home storages.

**Testing**: PHPUnit unit tests in `apps/offboarding/tests/Unit` and integration tests in `apps/offboarding/tests/Integration`, run with `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/offboarding`. Vitest for the frontend (`npm test`). Lint with `npm run lint` and the repository's Psalm checks. An OCS OpenAPI description checked with `build/openapi-checker.sh`, following `apps/files_reminders/openapi.json`.

**Target Platform**: Nextcloud 36 server on Linux, with SQLite and PostgreSQL supported by the test runner. Web, desktop, mobile and WebDAV access for the successor's preview.

**Project Type**: Bundled Nextcloud app (server-side PHP plus Vue frontend), with an HTTP connector for external HR systems.

**Performance Goals**: Cutoff starts within 10 minutes of the cutoff time for at least 99% of plans (SC-004). Preview reflects leaver changes within 1 minute (SC-002). Callbacks are attempted on the schedule in FR-056. Plan save and listing are normal request-time operations.

**Constraints**:
- Permission checks run on the server before any change (FR-008).
- Steps are idempotent and resumable (FR-027, FR-028).
- Public links and shares keep address and permissions (FR-030, SC-005).
- Personal folders are deleted without trash or versions (FR-023).
- Callbacks may reach local-network addresses and follow redirects (FR-057).
- Connector secrets are encrypted at rest and shown once (FR-049).

**Scale/Scope**: Designed for organisations up to the size of the design partners in the PRD. Plans are per leaver and open plans are unique per leaver (FR-004). Nine user stories, 67 functional requirements, 10 success criteria. Delivered as six PRs (see Delivery plan below).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no constitutional gates to evaluate. The gates below come from the repository's `AGENTS.md` (Nextcloud AI Contribution Policy and Contribution Guidelines).

| Gate (source) | Status | How the plan meets it |
|---------------|--------|-----------------------|
| Focused, scoped PRs; warn when a PR grows too large (AGENTS.md) | **Conditions** | The feature is far too large for one PR. The delivery plan splits it into six PRs (below). This is a planning decision, not a violation. |
| Recommend a ticket before implementation for complex, multi-subsystem changes; a new bundled app needs maintainer agreement (AGENTS.md) | **Pending (contributor action)** | The feature touches users, groups, shares, files, notifications, settings and public endpoints. A discussion ticket should be opened before PR1. The agent does not open it. |
| Every logic change has tests that fail without it; every changed segment has unit tests (AGENTS.md, Tests) | **Designed in** | Each PR's test targets are set in `tasks.md` (created by `/speckit-tasks`). Each PR must add unit tests for its logic, and the bug-fix rule applies to any fix. |
| Server-side permission checks before the operation (AGENTS.md) | **Designed in** | Plan policy service (R-16); every endpoint in [internal-api.md](contracts/internal-api.md) checks first. |
| Wire user-facing features into every context (AGENTS.md) | **Designed in** | Checklist in Frontend wiring below. Public share pages and Smart Picker are checked and explicitly not used by this feature. |
| New PHP files pass `build/autoloaderchecker.sh` (AGENTS.md) | **Designed in** | Run for each PR that adds PHP files. |
| SPDX headers on new files (AGENTS.md) | **Designed in** | Every new file gets the AGPL-3.0-or-later header. |
| Live validation on a Nextcloud instance, with steps for the contributor (AGENTS.md) | **Designed in** | [quickstart.md](quickstart.md). |
| No `Signed-off-by` added by the agent; AI disclosure in commits and PRs (AGENTS.md) | **Designed in** | Left to the contributor, per AGENTS.md. |
| Security findings reported through HackerOne, not GitHub (AGENTS.md) | **Designed in** | Security review of the HR connector is listed as a PR5 gate (R-13, R-15). |

**Result**: No gate fails. Two items need action before work starts: the discussion ticket, and the owners' decisions listed under Open decisions.

**Post-design re-check**: The Phase 1 artifacts keep every gate above. No new gate failure was found.

## Phase 0: Research

All technical questions from the Technical Context are resolved in [research.md](research.md) (R-01 to R-19). The spec itself has no `[NEEDS CLARIFICATION]` markers; its Assumptions section records the product decisions. Nine technical verifications are listed as spikes (S-1 to S-9) and tied to the PR that depends on them. The plan is not complete for a PR until its spikes pass.

## Phase 1: Design and Contracts

- **Data model**: [data-model.md](data-model.md). Six tables and their constraints, including the at-most-one-open-plan rule (FR-004) and idempotent event IDs (FR-042).
- **Contracts**:
  - [contracts/internal-api.md](contracts/internal-api.md): the OCS API for plans, personal folders, notes, connectors and settings, used by the web interface;
  - [contracts/hr-connector-api.md](contracts/hr-connector-api.md): the external HR contract (events, polling, callbacks, HMAC authentication);
  - [contracts/occ-commands.md](contracts/occ-commands.md): plan and connector listing, and retry from the command line.
- **Quickstart**: [quickstart.md](quickstart.md). End-to-end validation for each user story.

### Architecture

Components in `apps/offboarding/lib/`:

- **Plan service and policy**: starts, updates and cancels plans; checks who may act (team lead via `ISubAdmin::isUserAccessible`, delegated user admin, offboarding admin, instance admin, the team-lead toggle). Every mutation goes through the policy first.
- **Cutoff job and runner**: `TimedJob` every 300 seconds. Claims due plans atomically (R-02) and runs the eight steps in order, recording each one (R-03). Steps are separate services so each can be tested and retried alone:
  1. disable account, revoke tokens, mark devices for wipe (R-04);
  2. delete personal folders permanently (R-09);
  3. transfer files through `OwnershipTransferService` with the *Handover from* folder name (R-05);
  4. re-create or update the leaver's shares as the successor's (R-06);
  5. handle incoming shares, with re-share notifications (R-07);
  6. hand over groups and group-admin roles (R-10);
  7. set the out-of-office reply through the dav absence service (R-10);
  8. build and send the report (R-12).
- **Handover preview**: `IMountProvider` and a storage wrapper (read-only, Personal filter), plus mount-cache refresh on each plan change (R-08).
- **Personal folders and notes**: leaver-only services; personal ZIP download; reminder job 3 days before cutoff (FR-024).
- **HR connector**: event controller (public, rate-limited), HMAC verification with a constant-time comparison, idempotent event store, connector lifecycle (Setup, Live, Paused), callback service and retry job (R-13 to R-15).
- **Notifications and mail**: one `INotifier` and mail templates for plan saved, successor named or replaced, cutoff blocked, re-share, and report.
- **Settings**: `IDelegatedSettings` section *Offboarding*, registered for delegation with `AuthorizedAdminSetting` (FR-060).
- **Audit**: typed events for plan and step changes and connector changes, recorded through the admin audit app (R-11).
- **Commands**: `occ` commands for list and retry (contracts/occ-commands.md).

### Delivery plan (PR split)

The spec's PRD milestones (plans and preview, then cutoff, then HR connector) become six focused PRs. Each one is reviewable alone and leaves the app working.

| PR | Scope | Spec | Spikes that must pass first |
|----|-------|------|-----------------------------|
| PR1 | App skeleton; plan data model; plan service and policy; manual plan create, edit and cancel; notifications for leaver and successor; settings values | US1; FR-001 to FR-007; FR-008 to FR-010 (count only); FR-066, FR-067 | S-9 (activity) |
| PR2 | Read-only handover preview mount; mount-cache refresh; preview share as read-only | US2; FR-012, FR-015 to FR-018, FR-020 (without personal marks yet), FR-021 | S-5 |
| PR3 | Cutoff job and runner; steps 1, 3, 4, 5, 6, 7, 8; retry command and endpoint; report (email and in-app, PDF after library check) | US3, US5, US6; FR-026 to FR-040 except personal folders | S-1, S-2, S-3, S-6, S-7 |
| PR4 | Personal folders (mark, unmark, ZIP, reminder), handover notes, step 2 deletion, preview filter for personal items, Files sidebar tab | US4; FR-011, FR-019, FR-020, FR-022 to FR-025 | S-4, S-8 |
| PR5 | HR connector: connector admin, events, HMAC, Setup/Live/Paused, idempotency, delivery log; callbacks and polling in PR5b if needed | US7, US8; FR-041 to FR-058 | Security review (R-13, R-15) and the open decision on timestamp signing |
| PR6 | Admin section delegation, audit wiring, `occ` commands, telemetry | US9; FR-059 to FR-065 | S-9 (telemetry opt-in) |

PR3 is the largest and is the candidate to split again (report and PDF into their own PR) if the review size grows. PR5 can be split into 5a (events and lifecycle) and 5b (callbacks and polling).

### Frontend wiring checklist (AGENTS.md)

| Surface | Used for | Covered in |
|---------|----------|------------|
| Files list, grid and mobile actions | Mark or unmark Personal; download personal ZIP | PR4 |
| Files sidebar | Notes for folders in the preview (successor) and in own files (leaver) | PR4 |
| Files preview (successor's mount) | Read-only browsing; share from the preview | PR2 |
| WebDAV | Preview appears as a normal mount | PR2 (no extra UI) |
| Settings, personal section | *My offboarding* for the leaver | PR1 and PR4 |
| Settings, admin section | *Offboarding* settings, connectors, delivery log | PR5 and PR6 |
| Successor picker | Enabled accounts list with the team lead first as "Me", excluding the leaver (User Story 1, AS 4) | PR1 |
| Public share pages, Smart Picker, reference widgets | Not used by this feature; no plan or note appears there | Checked; no change |

Events: any new frontend event (for example a plan changed notification) gets a listener in each component that displays plans, and this is checked in each PR.

### Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── spec.md                  # Feature specification (Spec Kit)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/               # Phase 1 output
│   ├── internal-api.md
│   ├── hr-connector-api.md
│   └── occ-commands.md
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created by /speckit-tasks (not by this step)
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/
│   ├── info.xml              # Dependencies, background jobs, commands, settings, notifications
│   └── routes.php            # OCS and public HR routes
├── lib/
│   ├── AppInfo/Application.php
│   ├── BackgroundJob/        # CutoffJob (TimedJob, 300 s), ConnectorCallbackJob, ReminderJob
│   ├── Command/              # plan:list, connector:list, plan:retry
│   ├── Controller/           # PlansController, PersonalController, NotesController,
│   │                         # ConnectorsController, HrEventsController (public)
│   ├── Cutoff/               # CutoffRunner and one service per step
│   ├── Db/                   # Entities and mappers (plans, steps, marks, notes, connectors, events)
│   ├── Files/                # IMountProvider, read-only and personal-filter storage wrappers
│   ├── HR/                   # Signature verification, connector lifecycle, event processing, callbacks
│   ├── Migration/            # Version*Date*.php, one per schema change
│   ├── Notification/         # INotifier
│   ├── Policy/               # PlanPolicy (permission checks)
│   ├── Report/               # Report assembly, PDF rendering
│   ├── Service/              # PlanService, PersonalFolderService, NoteService, SettingsService
│   └── Settings/             # Admin (IDelegatedSettings), Personal (My offboarding)
├── src/                      # Vue components (settings sections, sidebar tab, file actions)
├── tests/
│   ├── Unit/                 # Policy, cutoff steps, signature, event processing, lifecycle
│   └── Integration/          # Database, mounts, storage wrappers, share transfer
├── openapi.json              # Internal OCS description (checked by build/openapi-checker.sh)
└── composer.json             # PDF library only, added in PR3 after license check
```

Changes outside the app, kept minimal and reviewed separately:

- `apps/files/lib/Service/OwnershipTransferService.php`: optional target folder name parameter, default unchanged (R-05). PR3.
- `apps/files_trashbin`: only if spike S-4 selects option (b) (R-09). PR4, needs maintainer decision.
- `apps/dav`: no change; the offboarding app calls its absence service through DI (R-10). Needs maintainer review.

### Structure Decision

A single new bundled app, `apps/offboarding`, following the layout of existing apps (`appinfo/`, `lib/` with the `OCA\Offboarding` namespace, `src/` for Vue, `tests/`). It is one app and not several because the cutoff, preview, personal folders and HR connector share one plan model and one policy. Three small changes sit outside the app: an optional parameter in `OwnershipTransferService`, a possible trashbin opt-in (fallback only), and a call into the dav absence service. Each is listed above with its PR.

## Open decisions (recorded for the owners)

These decisions were made to let planning finish. Each is easy to reverse, and each is flagged for owner review.

1. **HR signing scope (R-13)**: The spec signs only the body. The plan keeps the contract as written. Including the timestamp in the signed material would stop a captured request being re-sent with a new timestamp; owners should decide before PR5.
2. **Unsigned events in Setup (R-14)**: Implemented as FR-050 requires, with rate limiting and warnings. The spec already asks owners to confirm or restrict it before the design-partner beta.
3. **Callbacks to local addresses (R-15)**: Implemented as FR-057 requires. Needs a security review before PR5 is merged.
4. **Out-of-office through the dav absence service (R-10)**: A cross-app call; the alternative is a public OCP API, which is a core change.
5. **PDF library (R-12)**: Chosen after a license and maintenance check in PR3; not yet added.
6. **Permanent deletion path (R-09)**: Spike S-4 selects the implementation; option (b) needs a `files_trashbin` change.

## Risks and spikes

| Risk | Impact | Mitigation |
|------|--------|------------|
| Ownership transfer changes file IDs or versions (S-1) | Shares and versions could break | Share mapping by path after transfer; spike before PR3 |
| Share owner change not supported for some providers (S-2) | Public links would change address (SC-005 failure) | In-place update per provider; spike before PR3; fail the step, not the link |
| Token revocation and remote wipe order (S-3) | Wipe not confirmed; device not notified | Mark for wipe first; verify before PR3 |
| Permanent delete path (S-4) | Personal content in trash (FR-023 failure) | Spike before PR4; fallback is a small trashbin change |
| Read-only mount behaviour for trash and versions (S-5) | Preview deleted-files and versions incomplete | Spike before PR2; dedicated read path if needed |
| Out-of-office absence API (S-6) | Step cannot be set | Record as skipped with reason (spec Edge Cases) |
| Setup-mode unsigned events | Accounts disabled by a stranger (security trade-off) | Owner decision; rate limiting; unverified markers |
| Callback SSRF surface (R-15) | Requests to internal addresses | Fixed payload, timeouts, authenticated connector, security review |
| Cutoff concurrency | Double execution | Atomic claim (R-02) |
| PR size | Review burden | Six-PR split; PR3 and PR5 can split further |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitutional violation. The table records the design choices that add complexity beyond the simplest option, and why.

| Choice | Why needed | Simpler alternative rejected because |
|--------|------------|--------------------------------------|
| New bundled app with six tables and a cutoff step runner | The feature spans users, shares, files, roles, notifications and an external API, and each cutoff step must be retried alone (FR-027) | A set of hooks in core would spread the feature across subsystems and make it impossible to disable or review as one unit |
| Step-run table per cutoff step | FR-027 and FR-028 require resumption and a per-step report (FR-040) | Storing only the plan's current step cannot show which steps are done, skipped or retried |
| Atomic claim before cutoff | Overlapping cron runs must not execute a plan twice | Relying on cron never overlapping is not guaranteed on busy or multi-node installs |
| Mount-based read-only preview | Live view with no copy (FR-016), and read-only by construction (FR-017) | Copying the leaver's files to the successor would be stale and slow, and would break SC-002 |
| Update shares in place, not re-create | Public links must keep their address (FR-030, SC-005) | Re-creating shares gives new tokens and breaks links |
| Cross-app call to `dav` absence service | No public OCP API can create an out-of-office absence (FR-038) | A new public core API would be the cleaner fix; it is a maintainer decision and is listed above |
| Change to `OwnershipTransferService` | The folder name is fixed to "Transferred from", and FR-032 needs "Handover from" | Copying the transfer logic would duplicate encryption, quota and team-folder handling |
