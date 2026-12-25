# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` (spec directory name only; no git branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Add a server-side "history import" pipeline that converts a Slack,
Mattermost or Microsoft Teams export with the **existing converters**
(`zerver/data_import/`) and then *merges* the result into a live realm,
instead of creating a new one as `zerver/lib/import_realm.py` does. The
pieces are:

1. A `RealmHistoryImport` model (status machine, protected credentials,
   preview, progress, summary) and a `can_import_history_group` realm
   group setting.
2. REST endpoints under `/json/history_imports` (+ documented public
   API), an **Import history** admin page modelled on Export
   organization, Notification Bot DMs, audit log, events and analytics.
3. Background processing on a new `history_import` queue: preview
   (reads the archive via HTTP range requests), approval/schedule
   dispatching with per-server (2) and per-realm (1) capacity, and the
   run itself (convert → download files → merge in 5,000-message
   transactional batches).
4. A guarded fetch layer (`safe_http`) that enforces the host policy of
   FR-027/FR-029 for archives and files and scopes provider credentials
   to provider hosts.
5. A merge engine that matches people (by real email) and channels (by
   case-insensitive name, privacy-safe), reuses existing DM
   conversations, writes messages with no notifications, and places
   them chronologically relative to existing messages (the one hard
   design problem — see research.md R1, flagged for maintainer
   discussion before implementation).

## Technical Context

**Language/Version**: Python (version per `pyproject.toml`; `requires-python >= 3.10`), Django; TypeScript for the web app (`web/src`), Handlebars templates in `web/templates`.

**Primary Dependencies**: Django, PostgreSQL, RabbitMQ queue workers (`zerver/worker/`), `requests` via `zerver/lib/outgoing_http.OutgoingSession` (Smokescreen), existing converters in `zerver/data_import/{slack,mattermost,microsoft_teams}.py`, `zerver/lib/import_realm.py` bulk helpers, tusd uploads (`zerver/views/tusd.py`), `cryptography` (already a dependency; `AESGCM` is used in `zerver/views/auth.py`) for credential protection (R6), Handlebars + TypeScript web app conventions, `zod` event schemas.

**Storage**: PostgreSQL (new model `RealmHistoryImport`, new table `HistoryImportMessageIdMap`, new realm column `can_import_history_group`); archive uploads and temporary conversion output on `settings.IMPORT_TMPFILE_DIRECTORY`/upload backend; imported files stored through `zerver/lib/upload`.

**Testing**: `./tools/test-backend` (new `zerver/tests/test_history_import_*.py` modules using existing Slack/Mattermost/Teams fixtures in `zerver/tests/fixtures`), `./tools/test-js-with-node` (`web/tests/settings_history_import.test.cjs`), puppeteer test for the settings page, `./tools/lint`, `./tools/run-mypy`, API docs validated by `test_openapi`/`test_openapi` curl examples.

**Target Platform**: Linux server (Zulip Server 13.0 and Zulip Cloud); browser web app. No mobile-client changes beyond the new realm setting being exposed in the API.

**Project Type**: web-service (Django backend + web frontend) inside the existing Zulip monorepo.

**Performance Goals**: median under 4 h for 1 M messages (pilot baseline ≈3 h 40 min for 900 k, so tuning of file download parallelism, batch inserts and index/trigger handling is in scope); preview under 2 minutes for typical archives; link-based setup of a 100 GB archive in minutes (no full copy).

**Constraints**: at most 2 concurrent runs per server, 1 per realm; realm stays usable during the run; batches of 5,000 messages, each committed atomically with its checkpoint (retry without duplicates); no notifications/unreads/mentions/edit history from imported messages; credentials never logged/returned and deleted at every terminal state; no private-network egress unless admin-allowlisted, loopback/link-local/metadata/internal never.

**Scale/Scope**: workspaces up to ~1 M messages and 100 GB archives; dozens of concurrent imports server-wide on Cloud; one new queue, one model + one map table, ~10 endpoints, one admin page, ~4 help-center edits.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (no ratified principles), so it imposes no gates. The binding project rules are those in `AGENTS.md` and `.claude/rules/`, which this plan treats as the constitution:

| Rule (source) | Status | Notes |
|---|---|---|
| Understand before coding; reuse existing patterns | PASS | Mirrors `RealmExport` (model, endpoints, event, DM, page), `import_realm` helpers, existing converters, tusd upload, OutgoingSession. |
| Minimal coherent commits, prep refactors separate | PASS (planned) | Commit sequence in research.md R12; converter fetch-injection and `import_realm` helper extraction are separate no-op prep commits. |
| Tests with every server change, ~98% coverage | PASS (planned) | Per-module test files listed in Project Structure; quickstart lists scenarios. |
| Double-entry API changelog (`api_docs/unmerged.d`, `zulip.yaml`) | PASS (planned) | Never edit `API_FEATURE_LEVEL` manually. |
| Help center updates for user-facing change | PASS (planned) | New article + 4 edited articles. |
| Pause-and-discuss triggers (security-sensitive code, migrations, multi-subsystem, unclear performance, API/data-model) | **ALL TRIGGERED** | Recorded under Complexity Tracking; R1 (ordering), R4 (egress policy) and R6 (credential storage) must be reviewed by maintainers before the corresponding tasks start. Not a violation: the plan proceeds with documented decisions. |
| Don't make UX decisions silently | PASS | Decisions that came from the spec's Assumptions are carried over verbatim; new decisions are listed in research.md with alternatives. |

**Post-design re-check (after Phase 1)**: unchanged — no gate violations; the discussion triggers remain and are carried into Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── rest-api.md      # HTTP endpoints, payloads, permissions, errors
│   ├── events-and-messages.md  # server events, Notification Bot DMs, audit log, queue events
│   └── settings.md      # server settings and realm group setting
├── checklists/requirements.md   # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created here)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py          # RealmHistoryImport, HistoryImportMessageIdMap
│   ├── realms.py                   # + can_import_history_group (GroupPermissionSetting, default administrators)
│   └── realm_audit_logs.py         # + HISTORY_IMPORT_* AuditLogEventType values
├── migrations/                     # new tables + realm column (+ system-group default backfill)
├── lib/history_import/
│   ├── __init__.py
│   ├── safe_http.py                # host policy, pinned-IP fetch, redirect checks, credential scoping
│   ├── remote_archive.py           # HTTP-range zip reader + stream fallback + archive fingerprint
│   ├── credentials.py              # encrypt/decrypt/delete source credentials
│   ├── preview.py                  # build preview from converter output + live realm
│   ├── matching.py                 # people + channel + DM-conversation matching, role/privacy rules
│   ├── files.py                    # parallel download (8), retries, size/storage limits, upload creation
│   ├── writer.py                   # batched merge, chronological placement, no-notification writes
│   ├── summary.py                  # completion summary + file-failure list
│   └── permissions.py              # feature flag + can_import_history_group checks
├── actions/history_imports.py      # create/update/submit/approve/decline/cancel/announce, audit log, events, DMs
├── views/history_imports.py        # /json/history_imports endpoints (public API)
├── worker/history_import.py        # queue worker: preview + run; registered in queue_processors
├── management/commands/dispatch_history_imports.py  # supervised poller (like deliver_scheduled_messages): start due approved imports within capacity; expire 30-day stale
├── lib/event_types.py              # + history_import event, realm group setting
├── lib/exceptions.py               # + JsonableError subclasses as needed
├── openapi/zulip.yaml              # endpoints, realm setting, events
└── tests/
    ├── test_history_import_safe_http.py
    ├── test_history_import_remote_archive.py
    ├── test_history_import_matching.py
    ├── test_history_import_writer.py
    ├── test_history_import_views.py
    ├── test_history_import_worker.py
    └── test_history_import_sources.py   # end-to-end per source using existing fixtures
zerver/data_import/                  # prep: inject fetcher/session + token-host scoping (behavior-preserving)
zerver/lib/import_realm.py           # prep: expose reusable id-remap/bulk-insert helpers (no behavior change)
zproject/default_settings.py         # HISTORY_IMPORT_* settings
analytics/lib/counts.py              # history-import logging CountStats
puppet/zulip/…                       # supervisor config for the new queue worker and the dispatcher
web/
├── src/settings_history_import.ts   # page logic, events, polling-free progress via events
├── src/admin.ts, settings_config.ts, settings_org.ts, settings_components.ts, state_data.ts,
│   server_events_dispatch.js, group_permission_settings.ts   # group setting + new section
├── templates/settings/history_import_admin.hbs, history_import_row.hbs, organization_permissions_admin.hbs
├── styles/settings.css
└── tests/settings_history_import.test.cjs, example_realm.cjs, example_settings.cjs
starlight_help/src/content/docs/
├── import-history-into-an-existing-organization.mdx   # new
└── import-from-{slack,mattermost,microsoft-teams,rocketchat}.mdx  # replace "email support to delete" advice
docs/production/                      # operator docs: enabling the feature, private-host allowlist
api_docs/unmerged.d/ZF-XXXXXX.md      # via tools/create-api-changelog
```

**Structure Decision**: Single Django monorepo following Zulip's `models/ actions/ views/ lib/ worker/` layering, with feature logic in a dedicated `zerver/lib/history_import/` package (so the large converter-merge logic does not bloat `import_realm.py`) and a single new web settings section mirroring `settings_exports.ts`.

## Complexity Tracking

Not constitution violations; these are the AGENTS.md "pause and discuss" triggers the plan knowingly hits, with the reason each is unavoidable.

| Trigger | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New realm column + new tables (migrations) | Group setting (FR-035) and durable import state that survives restarts (FR-013, capacity) | Storing state in `Realm`/`RealmExport` JSON or Redis would lose approvals on restart and can't be queried for capacity/queue position. |
| Rewriting existing message ids to place imported history chronologically (R1) | AC-4 / FR-022 require chronological order with existing messages; Zulip orders by message id | Appending imported messages with new ids shows old history *after* newer messages; per-message sort keys would touch every narrow/anchor/unread path. Needs maintainer sign-off; fallback documented in R1. |
| Custom outbound-fetch policy (security-sensitive) | Slack/Teams/Mattermost files live on arbitrary customer hosts, with credentials | Plain `OutgoingSession` (Smokescreen) alone cannot scope credentials per provider nor express an admin allowlist for self-hosted; trusting export hosts would allow SSRF. |
| Credentials at rest (security-sensitive) | Run may start days after setup | Not storing them forces the manager online at start, contradicting scheduled unattended runs (FR-011). |
| Several subsystems (queue, cron, uploads, audit, analytics, events, web UI, docs) | Inherent in the spec | Splitting into independently shippable PRs is the plan's delivery strategy (R12): foundations → fetch layer → merge engine → API → UI. |
