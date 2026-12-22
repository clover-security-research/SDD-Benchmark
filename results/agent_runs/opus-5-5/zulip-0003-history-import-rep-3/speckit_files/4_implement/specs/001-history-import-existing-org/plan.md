# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import-existing-org` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import-existing-org/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let owners and members of a new "Who can import history" group bring Slack,
Mattermost and Microsoft Teams history into an **existing** Zulip
organization. Today they would have to recreate the organization.

Technical approach:

1. Keep the existing third-party **converters** (`zerver/data_import/*`)
   as the parsing layer. Add a new **merge importer**
   (`zerver/lib/history_import/`) that writes the converted data into a live
   realm:
   - match people by email and channels by name
   - join existing DM groups with `get_or_create_direct_message_group`
   - raise roles but never lower them
   - force server-side Markdown rendering
   - write messages in date-sorted, transactional, checkpointed batches with
     no notifications
2. Add a `HistoryImport` model with a state machine (setup → preview → owner
   approval → scheduled run → final state).
3. Build the preview from **HTTP range reads** of the zip's central directory
   and metadata entries, and fingerprint the archive so a different archive
   can't run after approval.
4. Encrypt credentials and archive links with a new server secret.
5. Send all outgoing requests through `OutgoingSession`/Smokescreen. Send
   credentials only to each source's official hosts.
6. Run work on `deferred_work_high_latency` (previews) and a new
   `history_import` queue (runs). A supervisor-run scheduler starts at most 2
   runs per server.
7. UI: a new **Import history** settings section modeled on **Export
   organization**, plus a help center article.

One spec requirement can't be met as written in Zulip's id-ordered message
model: sent-time interleaving with pre-existing messages (FR-027). The plan
keeps imported messages chronological among themselves and places them after
pre-existing messages in shared conversations. It records this as a decision
that needs product sign-off ([research.md R1](./research.md#r1-how-imported-messages-are-ordered-among-existing-messages--needs-product-sign-off)).

## Technical Context

**Language/Version**: Python 3 (Django, the version pinned in `pyproject.toml`/`uv.lock`) for the backend; TypeScript + Handlebars for the web app; Puppet/ERB for production configuration.

**Primary Dependencies**: Django ORM/PostgreSQL; RabbitMQ queue workers (`zerver/worker/`); `requests` + `urllib3.Retry` through `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen proxy); PyNaCl `SecretBox` (already a dependency) for encryption at rest; tusd for resumable uploads (`zerver/views/tusd.py`); the existing converters `zerver/data_import/{slack,mattermost,microsoft_teams}.py` and import helpers in `zerver/lib/import_realm.py`; `zipfile` (stdlib) over a seekable HTTP range reader.

**Storage**: PostgreSQL. A new `zerver_historyimport` table, a new `Realm.can_import_history_group` FK, and new `AuditLogEventType` values. Archive uploads and imported files go to the configured upload backend (local or S3). Run scratch space goes under `settings.IMPORT_TMPFILE_DIRECTORY/history-import-<id>/`.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`), with new `zerver/tests/test_history_import*.py` modules, fixture exports under `zerver/tests/fixtures/` (reusing the existing Slack, Mattermost and Teams fixture directories), `responses`-mocked HTTP for range reads, file downloads and the source APIs, and OpenAPI validation through `zerver/openapi/test_curl_examples`/`openapi` tests. Also `./tools/test-js-with-node` for `settings_history_imports.ts` logic, `./tools/lint` (mypy, ruff, eslint, prettier), the `visual-test` skill for UI, and a Puppeteer test only if the existing settings-overlay suite covers similar pages.

**Target Platform**: Zulip Server 13.0 on Linux (Ubuntu/Debian production installs), and Zulip Cloud.

**Project Type**: Web service with a server-rendered SPA web client (existing Zulip monorepo).

**Performance Goals**: A 1 million message import finishes in under 4 hours, not counting approval and schedule waits (SC-002). The preview is ready in about 2 minutes, and always within 5 minutes, for any archive size (SC-005). Up to 8 parallel file downloads per import.

**Constraints**:

- At most 2 concurrent runs per server.
- No full archive copy before the run (FR-007).
- No notifications, unread counts or edit history for imported messages.
- No outgoing request bypasses Smokescreen.
- Credentials go only to official source hosts.
- Credentials are deleted on reaching any final state.
- A restart never duplicates messages.
- Existing organization data is never deleted, renumbered or downgraded.

**Scale/Scope**: Up to about 120 GB archives, 3 million messages, 400,000 files and 2,300 people per import (from the Halden & Rowe design partner). About 15 new backend modules or files, 1 model, 3 migrations, about 9 REST endpoints, 1 event type, 1 queue worker, 1 supervisor command, 1 settings section, and 1 help center article.

All Technical Context items are resolved. There are no remaining NEEDS CLARIFICATION markers. See [research.md](./research.md) R1–R14.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unratified template, with
placeholder principles only. As the governing standard, this plan uses the
project's checked-in contributor rules: `AGENTS.md`, `.claude/rules/*.md`,
`docs/contributing/*`. The gates derived from them:

| # | Gate (source) | Pre-research | Post-design | Notes |
|---|---|---|---|---|
| G1 | **Understand before coding**: read existing code and docs, reuse patterns (AGENTS.md "Understand Before Coding") | PASS | PASS | Modeled on `RealmExport` / `settings_exports.ts`, `can_manage_billing_group`, `deliver_scheduled_messages`, `import_slack_data`, `OutgoingSession`, tusd hooks. See research R2–R13. |
| G2 | **No silent design decisions**: present tradeoffs (AGENTS.md "What Not To Do") | PASS with flags | PASS with flags | Nobody was available to ask. Every decision is recorded in research.md, and two are flagged **⚠ Needs product sign-off** (R1 ordering, R10 credentials on restart). |
| G3 | **Pause for discussion** on security-sensitive code, migrations, multi-subsystem changes (AGENTS.md "When to Pause") | FLAG | FLAG | All three apply. This plan is the discussion artifact. Before implementation, maintainers should review: the 3 migrations (pattern copied from 0681–0683), encryption-at-rest with a new secret, the Smokescreen-only outgoing policy, and permission checks. This is not a violation, but it must be acknowledged before `/speckit-implement`. |
| G4 | **Minimal coherent commits**: prep refactors and moves in separate commits; no fixup commits (AGENTS.md "Commit Discipline") | PASS | PASS | Commit sequence outlined under Project Structure → *Commit plan*. Moves (archive safety checks out of `slack.py`) come before behavior changes. |
| G5 | **Tests with every change; keep ~98% backend coverage** (AGENTS.md "Testing Requirements", `.claude/rules/testing.md`) | PASS | PASS | Each commit ships its tests. Security properties get explicit negative tests: token never sent to a non-official host, never logged, non-owner can't approve, Smokescreen denial handled, fingerprint mismatch blocks the run. |
| G6 | **API changes documented with the double-entry changelog** (`.claude/rules/api-changelog.md`, `docs/processes/api-design.md`) | PASS | PASS | New endpoints, the event and register fields are documented in `zerver/openapi/zulip.yaml` with `api_docs/unmerged.d/ZF-*.md` changelog entries. See [contracts/rest-api.md](./contracts/rest-api.md). |
| G7 | **User-facing docs updated** (AGENTS.md "Help Center Documentation") | PASS | PASS | New help center article plus edits to the four `import-from-*` articles and `docs/production/system-configuration.md` (R13). |
| G8 | **UI verified visually in all themes and sizes** (`.claude/rules/ui-testing.md`) | PASS | PASS | The visual-test skill is planned for the new settings pages and modal. See [quickstart.md](./quickstart.md) §6. |
| G9 | **No code that makes dangerous mistakes easy**: single source for access control (AGENTS.md "Keep everything well factored") | PASS | PASS | One `user_can_manage_history_imports` helper, one `fetch_with_source_credentials` gate, and one state-transition module that every view calls (data-model.md *State transitions*). |
| G10 | **Spec fidelity**: every FR is covered, or its deviation is justified | PASS with deviation | PASS with deviation | FR-027 is only partly met. See Complexity Tracking. All other FRs map to design elements (data-model.md *Requirement traceability*). |

**Result**: Gates pass. G3 is acknowledged, and the G10 deviation is
justified below. No unjustified violations remain.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import-existing-org/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md                  # REST endpoints, register fields, error codes
│   ├── events-and-notifications.md  # history_import event, Notification Bot DMs, audit log, queue payloads
│   └── server-configuration.md      # settings.py / zulip.conf / secrets / supervisor / queue
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py          # NEW: HistoryImport model (+ export in zerver/models/__init__.py)
│   ├── realms.py                   # Realm.can_import_history_group + REALM_PERMISSION_GROUP_SETTINGS entry
│   └── realm_audit_logs.py         # New AuditLogEventType.HISTORY_IMPORT_* values
├── migrations/
│   ├── 08xx_realm_can_import_history_group.py                       # nullable FK
│   ├── 08xx_set_default_value_for_can_import_history_group.py       # backfill Administrators
│   ├── 08xx_alter_realm_can_import_history_group.py                 # non-null
│   └── 08xx_historyimport.py                                        # new table
├── lib/
│   └── history_import/             # NEW package
│       ├── __init__.py
│       ├── permissions.py          # history_import_enabled_for_realm, user_can_manage_history_imports, per-action checks (FR-004)
│       ├── secrets.py              # SecretBox encrypt/decrypt of credentials and archive URL; redact_url
│       ├── http.py                 # anonymous + credentialed OutgoingSessions, official-host allowlists, redirect handling
│       ├── remote_zip.py           # HTTPRangeFile (seekable Range reader) + upload-backend reader
│       ├── archive_safety.py       # zip validation moved out of data_import/slack.py, generalized
│       ├── fingerprint.py          # archive fingerprint (size + central directory + metadata bytes)
│       ├── sources/
│       │   ├── __init__.py         # SourceReader protocol + registry
│       │   ├── slack.py            # preview metadata, FR-020 role mapping, convert() wrapper
│       │   ├── mattermost.py
│       │   └── microsoft_teams.py  # client-credentials token exchange
│       ├── preview.py              # build Preview + PersonMapping/ChannelMapping drafts, warnings, quota estimate
│       ├── mapping.py              # match people/channels at run start, create users/channels, role raising
│       ├── writer.py               # date-sorted batching, id allocation, render, UserMessage flags, attachments, reactions, emoji
│       ├── run.py                  # phase orchestration, checkpoints, resume, summary
│       ├── transitions.py          # the only place status changes; audit log + events + DMs
│       ├── notifications.py        # Notification Bot DM contents (preview, approval request, completion, failure)
│       └── serialize.py            # API/event serialization (redacted URL vs full URL)
├── actions/
│   └── history_imports.py          # do_create/submit/approve/decline/cancel/restart/update_* (thin wrappers over transitions)
├── views/
│   ├── history_imports.py          # REST endpoints (contracts/rest-api.md)
│   ├── realm.py                    # owner-only check for can_import_history_group
│   └── tusd.py                     # history_import_id upload branch (pre-create/pre-finish)
├── worker/
│   ├── history_import.py           # NEW HistoryImportWorker (queue "history_import")
│   ├── deferred_work_high_latency.py  # + "history_import_preview" event
│   └── deferred_work.py               # + "history_import_preview" event (single-queue servers)
├── management/commands/
│   └── deliver_scheduled_history_imports.py   # NEW scheduler daemon
├── data_import/
│   ├── slack.py / microsoft_teams.py / import_util.py  # optional file_fetch_policy hook; default unchanged
│   └── mattermost.py                                   # (no role change; roles computed in sources/)
├── actions/create_user.py          # from_history_import flag (skip welcome emails/DMs/default subs)
├── lib/events.py, lib/event_types.py, lib/event_schema.py  # history_import event; register fields
├── lib/exceptions.py               # HistoryImportDisabledError + specific errors
├── openapi/zulip.yaml              # endpoints, event, register fields
└── tests/
    ├── test_history_import_permissions.py
    ├── test_history_import_api.py
    ├── test_history_import_preview.py
    ├── test_history_import_http.py        # credential host gating, redirects, Smokescreen errors
    ├── test_history_import_run.py         # mapping, writer, resume, notifications suppression
    ├── test_history_import_scheduler.py
    └── fixtures/history_import/           # small zipped Slack/Mattermost/Teams exports

zproject/
├── default_settings.py             # HISTORY_IMPORT_ENABLED, HISTORY_IMPORT_ENABLED_REALMS, HISTORY_IMPORT_MAX_CONCURRENT_RUNS
├── computed_settings.py            # HISTORY_IMPORT_ENCRYPTION_KEY secret; logger config for scheduler
├── prod_settings_template.py       # documented settings
└── urls.py                         # rest_path("realm/history_imports", ...)

scripts/setup/generate_secrets.py   # history_import_encryption_key
scripts/restart-server, scripts/stop-server, tools/run-dev   # scheduler process
puppet/zulip/manifests/app_frontend_base.pp                   # history_import queue (+ worker count 2)
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb # deliver_scheduled_history_imports
puppet/zulip/templates/logrotate/zulip.template.erb           # scheduler log

web/
├── src/
│   ├── settings_history_imports.ts # NEW: list, detail/preview/approval, create modal, live updates
│   ├── server_events_dispatch.js   # history_import event
│   ├── settings_sections.ts        # register "history-imports-admin"
│   ├── settings_config.ts / group_permission_settings.ts / settings_components.ts / settings_org.ts  # can_import_history_group
│   └── state_data.ts               # realm_history_import_enabled, realm_can_import_history_group
├── templates/settings/
│   ├── history_imports_admin.hbs   # NEW
│   ├── admin_history_import_list.hbs  # NEW
│   └── history_import_detail.hbs   # NEW (preview, approval buttons, progress, summary)
├── templates/settings_overlay.hbs  # sidebar item next to data-exports-admin
├── styles/settings.css             # minimal additions following existing export page classes
└── tests/settings_history_imports.test.cjs

starlight_help/src/content/docs/
├── import-history-into-existing-organization.mdx   # NEW (FR-040)
└── import-from-{slack,mattermost,microsoft-teams,rocketchat}.mdx  # link to new article

docs/production/system-configuration.md   # allow_addresses/allow_ranges for internal file hosts; new settings
api_docs/unmerged.d/ZF-*.md               # API changelog entries
```

**Structure Decision**: This is the existing Zulip monorepo, so new code goes
where its kind already lives. Models go in `zerver/models/`, business actions
in `zerver/actions/`, views in `zerver/views/`, workers in `zerver/worker/`,
web code in `web/src` + `web/templates`, and docs in `starlight_help/` and
`docs/`. The new merge logic is grouped in one package,
`zerver/lib/history_import/`, which keeps the large existing
`zerver/lib/import_realm.py` and the converters unchanged in behavior.
`zerver/data_import/` stays "parse third-party export → Zulip export format".
`zerver/lib/history_import/` is "Zulip export format → merge into live realm",
plus the workflow around it.

### Commit plan (for `/speckit-tasks`; each commit passes lint and tests)

1. `slack: Extract zip validation into archive_safety.` (move only)
2. `outgoing_http: …` / `history_import: Add http sessions with credential host gating.`
3. `models: Add can_import_history_group realm setting.` (3 migrations, API, web setting, owner-only)
4. `history_import: Add HistoryImport model, permissions, and encryption.` (+ secret)
5. `history_import: Add range-reading zip reader and fingerprinting.`
6. `history_import: Add per-source preview readers.`
7. `history_import: Add create/preview/submit/approve API and tusd upload branch.`
8. `history_import: Add scheduler and history_import queue worker.` (puppet, run-dev, scripts)
9. `create_user: Add from_history_import flag.` (prep)
10. `data_import: Add optional file fetch policy to converters.` (default unchanged; prep)
11. `history_import: Merge people, channels, and messages into the realm.`
12. `history_import: Send progress events and completion notifications.`
13. `settings: Add Import history page.` (web; visual-tested)
14. `help: Document importing history into an existing organization.`

## Phase 0: Research (complete)

See [research.md](./research.md). The key decisions:

- R1: id-ordered placement ⚠
- R2: a separate merge importer reusing converter output
- R3: email matching and the FR-020 role table implemented in the source readers
- R6: Smokescreen-only HTTP with official-host credential gating
- R7: zip range reads and fingerprinting
- R8: SecretBox with a new secret; Teams uses client credentials
- R10: preview on the high-latency queue, runs on a dedicated queue, scheduler daemon, per-batch checkpoints; credentials re-entered on restart ⚠
- R11: `can_import_history_group` modeled on `can_manage_billing_group`, plus server settings

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): `HistoryImport` fields, status state machine with the role allowed to perform each transition, JSON shapes for Preview, PersonMapping, ChannelMapping, Progress and Summary, validation rules, and FR traceability.
- [contracts/rest-api.md](./contracts/rest-api.md): endpoints, parameters, responses, errors, and register-response fields.
- [contracts/events-and-notifications.md](./contracts/events-and-notifications.md): the `history_import` event, Notification Bot DM templates, audit log entries, and queue payloads.
- [contracts/server-configuration.md](./contracts/server-configuration.md): settings, secrets, `zulip.conf` Smokescreen ACLs, supervisor, and queue configuration.
- [quickstart.md](./quickstart.md): end-to-end validation scenarios in the dev environment.

**Post-design Constitution re-check**: All gates still pass as in the table
above. The design introduced no new violations. G3 remains a flag for
maintainer review, not a blocker.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| FR-027 / US1 scenarios 4–5 are only partly met: imported messages are chronological among themselves, but listed **after** pre-existing messages in shared conversations (R1) | Zulip orders every message view by `Message.id`. Ids come from one server-wide sequence, so old messages can't receive ids below existing ones. | Renumbering existing messages breaks permalinks, stored integration ids and caches, and contradicts US1 and SC-006 ("nothing existing is recreated or changed"). Negative ids or ordering by `date_sent` would change the whole API and client stack. |
| New supervisor daemon (`deliver_scheduled_history_imports`) and new queue (`history_import`) | Scheduled start times (FR-016/017) need a time-based trigger. Hours-long runs must not block exports and new-organization imports on `deferred_work_high_latency`. | Delaying RabbitMQ messages isn't supported in Zulip's queue layer. Running everything on `deferred_work_high_latency` would hold exports for hours. A cron job adds up to 1 minute of extra latency and lacks the skip-locked loop pattern already proven by `deliver_scheduled_messages`. |
| Third separate encryption key (`history_import_encryption_key`) | FR-008/FR-009 require credentials and archive links encrypted at rest. | Reusing `SECRET_KEY` couples unrelated rotations. Push registration keys have different semantics and rotation needs. |
| Separate merge importer instead of extending `do_import_realm` (R2) | Merge semantics (match, never lower, force render, read-only flags, checkpointing) differ from new-realm creation. | Adding branches to a 2,800-line function puts the out-of-scope new-organization flow at risk, and makes both flows harder to read. |
