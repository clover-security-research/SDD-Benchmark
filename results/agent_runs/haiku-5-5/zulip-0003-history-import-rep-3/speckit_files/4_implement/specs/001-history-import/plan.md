# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

**Companion artifacts**: [research.md](research.md) (decisions R1 to R14), [data-model.md](data-model.md),
[contracts/](contracts/) (internal endpoints and notifications), [quickstart.md](quickstart.md).

## Summary

Let an organization import Slack, Mattermost or Microsoft Teams history into the Zulip
organization it already uses, instead of into a new one. The import manager provides the source
credentials and the archive (an upload, or an https link for archives too large to upload). Zulip
builds a background preview, owners approve imports they did not start, and an approved import
runs at its scheduled time with no one logged in. Imported messages keep their original sent
times and authors, join existing channels and direct-message conversations, add people and roles
without weakening offboarding, and send no notifications.

Technical approach (details and rejected alternatives in [research.md](research.md)):

- Reuse the existing converters (`zerver/data_import/`) to produce the export-style directory.
- Write a new merge pipeline (`zerver/lib/history_import.py`) that maps ids onto the existing
  organization, not onto a new realm. `do_import_realm` is not changed (R1).
- Read archive links through HTTP Range requests, so nothing is stored in full (R2).
- Commit each message batch with its checkpoint in one transaction, so a failed run can resume
  without duplicates (R5).
- Run approved imports on the `deferred_work` queue and a per-minute cron command, capped at two
  concurrent runs (R4).
- Gate the feature with a server setting that is off by default on self-hosted servers and on
  for Zulip Cloud (R8).

## Technical Context

**Language/Version**: Python 3 (Django backend, version as pinned in `pyproject.toml`); TypeScript and Handlebars for the web app.

**Primary Dependencies**: Django; the existing converters in `zerver/data_import/` (Slack, Mattermost, Microsoft Teams); the queue machinery in `zerver/lib/queue.py` and the `deferred_work` worker; `cryptography`, already a dependency, for credential encryption (R9); Puppeteer for visual checks.

**Storage**: PostgreSQL. Four new tables (see [data-model.md](data-model.md)), one realm group-setting column, new audit-log event types. Uploaded attachments go through existing upload storage (`zerver/lib/upload.py`). Archive contents are never stored in full (FR-005).

**Testing**: `./tools/test-backend` (Django test runner) for backend; `./tools/test-js-with-node` for frontend logic; visual checks with `.claude/skills/visual-test/SKILL.md`; manual checklist in `.claude/rules/ui-testing.md`.

**Target Platform**: Linux servers: Zulip Cloud and self-hosted Zulip (self-hosted off by default, FR-045).

**Project Type**: Web application: Django server with a TypeScript web app and background queue workers.

**Performance Goals**: Preview usually within two minutes (FR-008). A run of about one million messages completes in a median under four hours (SC-003). At most two runs at a time per server (FR-046).

**Constraints**: No full archive copy stored during setup or waiting (FR-005). Imported messages send no notifications, create no mentions, unread state or edit history (FR-032). No existing channel or message is changed (SC-007). Source credentials are encrypted and deleted at the end of a run (FR-007). Downloads reach any host the export references, including private networks (FR-038). Failed runs must not duplicate messages on restart (FR-044).

**Scale/Scope**: Archives from 64 GB to 118 GB, roughly one million messages per workspace. Each organization can have several imports over time, including repeated imports from one source (FR-011).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Constitution status**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template
(placeholders such as `[PRINCIPLE_1_NAME]`). It defines no ratified principles, so no
constitution gate can be evaluated. The repository's `AGENTS.md` and its "When to Pause and
Discuss" list are used as the governing gates instead. This is recorded as an open item below.

| Gate (source: AGENTS.md) | Status | Notes |
|--------------------------|--------|-------|
| Understand before coding: docs and existing code read | PASS | Converters, `import_realm.py`, `deferred_work`, Notification Bot, realm group settings, tests and help center were read (research.md, "Existing code"). |
| Security-sensitive code: pause for discussion | REVIEW REQUIRED | Credential storage (R9), server-side fetches to private hosts (R10), owner approval links (contracts), and owner role mapping (FR-021) all qualify. Recorded as pre-merge reviews, not blocking, because no maintainer is available now. |
| Database migrations: pause for discussion | REVIEW REQUIRED | Four new tables, one realm column, and new audit-log event types. Needs `docs/subsystems/schema-migrations.md` steps and maintainer review. |
| Changes in several subsystems at once: pause | REVIEW REQUIRED | Touches imports, realm settings, permissions, queues, cron, notifications, web UI and docs. Mitigated by separate commits (see Commit sequence). |
| API changes must be compatible (`docs/processes/api-design.md`) | PASS | The only public change is an additive realm setting. Import endpoints are internal `/json/` endpoints (contracts). |
| Performance implications unclear | REVIEW REQUIRED | SC-003 and the two-minute preview need a measured spike on a large sample before the design is considered proven. |
| Feature design fully specified | PASS with open items | Spec has resolved its open questions; the open items below remain. |
| No code without tests and verification (AGENTS.md "Testing Requirements") | PLANNED | Test modules listed under Project Structure. |

**Result**: No gate is violated outright. Four gates are marked REVIEW REQUIRED. Each must be
reviewed before merge, and the spikes must finish before task generation relies on them.

**Post-design re-check**: Same result. The design resolved the open technical questions in
research.md. The REVIEW REQUIRED gates depend on maintainer decisions, not on further design work.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R1 to R14
├── data-model.md        # Phase 1 output: entities, transitions, settings
├── quickstart.md        # Phase 1 output: validation scenarios
├── contracts/
│   ├── history-import-endpoints.md   # Internal endpoints and realm setting
│   └── notifications.md              # Notification Bot messages
├── checklists/
│   └── requirements.md  # Existing spec quality checklist
└── tasks.md             # Produced by /speckit-tasks, not by this step
```

### Source Code (repository root)

This is a Django and TypeScript web application, so the layout follows the existing Zulip
structure. Paths marked "(new)" do not exist yet; "(extend)" marks existing files that change.

```text
zerver/
├── lib/
│   ├── history_import.py          (new) merge pipeline: preview, person and channel
│   │                               mapping, batch commit with checkpoint, credential encryption
│   ├── history_import_archive.py  (new) https Range-backed seekable archive reader, link checks
│   ├── history_import_files.py    (new) file download with retries, limits and per-URL records
│   └── import_realm.py            (extend, only shared helpers if the R1 spike needs them)
├── data_import/
│   ├── slack.py                   (extend) accept a seekable archive, not only a path
│   ├── mattermost.py              (extend) same
│   └── microsoft_teams.py         (extend) same
├── actions/
│   ├── history_import.py          (new) state transitions, approve, decline, cancel, restart,
│   │                               audit log events, Notification Bot messages
│   └── realm_settings.py          (extend) can_import_history_group, owners only
├── models/
│   ├── history_imports.py         (new) HistoryImport, person, channel and file-download models
│   ├── realms.py                  (extend) can_import_history_group
│   └── realm_audit_logs.py        (extend) history import lifecycle event types
├── migrations/
│   └── NNNN_history_import.py     (new) generated by makemigrations; reviewed by a maintainer
├── management/commands/
│   └── process_history_imports.py (new) starts approved imports whose scheduled time has passed
├── views/
│   └── history_import.py          (new) JSON endpoints in contracts/
├── worker/
│   └── deferred_work.py           (extend) history_import event type
├── openapi/
│   └── zulip.yaml                 (extend) realm setting field; API changelog entry
└── tests/
    ├── test_history_import.py            (new) end-to-end and state transitions
    ├── test_history_import_archive.py    (new) Range reader and link refusal
    ├── test_history_import_files.py      (new) downloads, retries, private hosts, failures
    ├── test_history_import_people.py     (new) matching, roles, deactivation rules
    ├── test_history_import_notifications.py (new) SC-005 assertions
    └── test_slack_importer.py, test_mattermost_importer.py,
        test_microsoft_teams_importer.py  (extend) seekable-archive input, behavior unchanged

zproject/
└── default_settings.py            (extend) HISTORY_IMPORT_ENABLED, HISTORY_IMPORT_ALLOWED_REALM_STRING_IDS,
                                    HISTORY_IMPORT_MAX_CONCURRENT_RUNS

puppet/zulip/manifests/
└── app_frontend_base.pp           (extend) zulip::cron entry running process_history_imports every minute

web/
├── src/history_import_settings.ts (new) settings page logic: preview, progress, actions
├── templates/settings/history_import.hbs (new) settings page template
├── styles/history_import.css      (new) page styles
├── tests/history_import_settings.test.ts (new) node tests for the page logic
└── src/ settings page registration (extend), following the existing organization settings pages

starlight_help/src/content/docs/
├── import-from-slack.mdx          (extend) existing-organization import section
├── import-from-mattermost.mdx     (extend) same
└── import-from-microsoft-teams.mdx (extend) same

docs/production/export-and-import.md (extend) operator section: enabling the feature, cron, limits
```

**Structure Decision**: Extend the existing importer and action patterns instead of creating a
separate service. The new merge pipeline sits beside `import_realm.py` rather than inside it,
because `do_import_realm` creates a realm and asserts one does not exist (research R1). The
action module follows `zerver/actions/data_import.py`. The worker follows `deferred_work.py`.
Setting, permission and API changes follow the `can_*_group` pattern in `zerver/models/realms.py`.
Frontend work follows the existing organization settings pages.

## Commit sequence

Each commit is a coherent step that passes lint and tests on its own (AGENTS.md "Commit
Discipline"). Moves are separate from behavior changes. Maintainers can review and drop feature
commits independently.

1. **Prep: converters accept a seekable archive.** Change `do_convert_zipfile`, `do_convert_data`
   and the Teams converter to accept a file-like object as well as a path. No behavior change;
   existing importer tests unchanged. (R2)
2. **Prep (only if needed by the R1 spike): extract shared import helpers** from `import_realm.py`
   with no change in behavior.
3. **Realm setting `can_import_history_group`**: model field, migration, owners-only change,
   realm settings API field, `zulip.yaml`, API changelog. (R7)
4. **Models and migration** for `HistoryImport` and its three related tables; audit-log event
   types. (data-model.md)
5. **Server settings** `HISTORY_IMPORT_*` with the off-by-default self-hosted behavior. (R8)
6. **Archive reader and preview build**: Range reader, link refusal, background preview, person and
   channel mapping. (R2, R3, R11, R12)
7. **Merge pipeline**: channels, people, messages, direct messages, batch commit with checkpoint,
   notification suppression. (R1, R5, R6)
8. **File downloads**: per-URL records, retries, limits, credentials per host, failure listing.
   (R10, FR-036 to FR-039)
9. **Lifecycle actions and scheduling**: approve, decline, cancel, restart, link replacement,
   `deferred_work` event, `process_history_imports` command, cron entry, two-run advisory-lock cap.
   (R4, FR-012 to FR-018, FR-044, FR-046)
10. **Notifications**: approval request, preview, completion, failure messages. (contracts/notifications.md)
11. **Views and settings page**: endpoints, settings UI, node tests, visual checks. (contracts/)
12. **Documentation**: help-center sections and the operator section. (R14)

## Open Items

These are decisions for maintainers. Each has a recommendation that the design already follows, so
work can proceed, but each must be confirmed before launch.

1. **Per-organization rollout mechanism** (R8). Recommended: the server-side allowlist setting.
   Alternative: a `Realm` boolean column, which needs a migration and outlives the design-partner
   phase.
2. **Private-host file downloads** (R10, FR-038). The requirement is explicit, but it allows the
   server to request private-network addresses. Needs security review and a decision on whether
   the allowed hosts are only those referenced in the export.
3. **Owner role mapping** (FR-021, spec Assumptions). A matched workspace owner becomes a Zulip
   owner. Needs security review.
4. **Approval kept after an archive-link change** (FR-006, spec Assumptions). The new link is not
   verified against the approved preview. Needs a decision on whether to check a content
   fingerprint from the zip central directory.
5. **Credential encryption key** (R9). Which server secret derives the Fernet key, and how it is
   rotated, needs an operator decision.
   *Implementation choice (pending maintainer confirmation):* the Fernet key is the SHA-256 of a
   fixed purpose label and `settings.SECRET_KEY` (`zerver/lib/history_import.py`). Rotating
   `SECRET_KEY` makes stored credentials unreadable; they are deleted when a run ends, so the
   exposure is limited to in-flight imports.
6. **Spike results** (R1, R2, R4, R12). The bulk-write path against a non-empty realm and the
   converters reading through Range requests are unverified. If either fails, this plan changes
   before tasks are generated.
7. **Constitution.** The constitution file is an unfilled template. A maintainer should decide
   whether to fill it or to continue using AGENTS.md as the governing document.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No gate is violated outright. The table records the design choices that add complexity, so
reviewers can see what each one costs and what it replaces.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four new tables (HistoryImport, person, channel, file download) | Approval, scheduling, resume and per-URL dedupe need durable, indexed state | One JSON blob per import is unindexed and grows to thousands of rows; it cannot give the per-URL download guarantee cheaply |
| Merge pipeline beside `do_import_realm` instead of reusing it unchanged | `do_import_realm` creates a realm and asserts none exists; the spec forbids changing the new-organization import | Reusing it unchanged is impossible; changing it risks the new-organization import |
| Advisory lock for the two-run cap | Two workers must not both claim the last slot | Counting running rows without a lock is racy |
| Per-minute cron command | Scheduled starts must run with nobody logged in (FR-015) | A long-sleeping worker can hold a run slot while it waits |
| Range-backed archive reader | FR-005 forbids a stored full copy during setup | Downloading to a temporary file during setup is a full copy, which FR-005 forbids |
| Server-side fetches to private hosts | FR-038 requires it | None within the spec; mitigated by limiting fetches to URLs in the export (R10) |
| Credential encryption helper | FR-007 requires encrypted storage, and no helper exists | Plain storage violates FR-007 |
| Realm group setting | FR-002 requires owners to change the group | A server-wide setting cannot be changed per organization |
