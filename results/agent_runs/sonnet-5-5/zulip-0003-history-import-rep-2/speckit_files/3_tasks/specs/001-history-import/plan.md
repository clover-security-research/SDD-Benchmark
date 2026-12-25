# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Let an organization that already uses Zulip merge Slack, Mattermost or Microsoft Teams history into itself. The existing converters (`zerver/data_import/{slack,mattermost,microsoft_teams}.py`) are reused to turn a source archive into Zulip's export format. A new import engine then merges that converted data into the live realm instead of creating a new one as `do_import_realm` does.

The design has these parts:

- A new `HistoryImport` model with a status state machine, owner approval, scheduling and a resumable per-batch checkpoint.
- A new realm group setting, `can_import_history_group`.
- REST endpoints and an Organization settings panel.
- Background work on the `deferred_work_high_latency` queue, plus a cron-driven dispatcher for scheduled starts.
- A guarded outbound downloader for archives and files. It adds private-network refusal with an operator allowlist, redirect checks and vendor-scoped credentials.
- Audit-log event types, Notification Bot DMs, help-center and API docs, and a changelog entry.

Why the existing realm-import code can't simply be reused: `do_import_realm` assumes an empty target realm (fresh ids, no name matching, no role rules). The merge engine therefore adds its own mapping layer (users by email, channels by name, DM groups by member set) and reuses lower-level helpers where they fit, such as `bulk_import_user_message_data` and the attachment helpers.

## Technical Context

**Language/Version**: Python 3.12+ (Django 5.x, mypy-strict) for the backend; TypeScript with Handlebars templates for the web settings UI.

**Primary Dependencies**: Django, `requests` through `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen proxy), PyNaCl `SecretBox` (already used in `zerver/lib/push_notifications.py`) for credential encryption, and RabbitMQ queue workers (`zerver/worker/`). Reused: the existing converters, `zerver/lib/upload`, and the group-permission settings framework (`GroupPermissionSetting`).

**Storage**: PostgreSQL, with one new table and one new `Realm` foreign-key column (schema migrations). Archive uploads go through the existing upload backend, either local files or S3. Converted data goes to `settings.IMPORT_TMPFILE_DIRECTORY` and is deleted afterwards.

**Testing**: `./tools/test-backend` (new `zerver/tests/test_history_import*.py` modules, using the existing Slack, Mattermost and Teams fixtures), `./tools/test-js-with-node` for the settings UI, the Puppeteer suite for the end-to-end UI flow, and `./tools/lint`, including mypy and openapi validation.

**Target Platform**: Zulip Server 13.0 and Zulip Cloud (Linux, Postgres, RabbitMQ).

**Project Type**: Web application (Django backend plus a TypeScript/Handlebars frontend in one repository).

**Performance Goals**: A 1M-message import finishes in under 4 hours (SC-002). Commits are batched at 5,000 messages. Preview is ready in about 2 minutes. A 100+ GB link archive is ready for preview in under 10 minutes, because the preview reads only the table of contents and metadata (FR-004).

**Constraints**:
- Nothing is written to the realm before approval.
- Imports must never notify, and must never reactivate or deactivate accounts.
- Credentials are never persisted after a terminal state.
- No outbound reach to internal addresses.
- At most two concurrent imports per server and eight parallel file downloads per import.
- Resume after a crash with no duplicates.

**Scale/Scope**: Archives of 100+ GB and about 1M messages. Roughly 6 new endpoints plus 1 settings panel. One new model, one new realm setting, and about 7 new audit-log event types.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project-specific gates. The binding rules for this repository are `AGENTS.md` and `.claude/rules/*`, which this plan treats as the constitution:

| Rule (AGENTS.md) | Status |
|---|---|
| Understand → propose → implement → verify | PASS. Research and design are done here, and nothing is implemented. |
| Minimal coherent commits, tests in the same commit | PASS. See the commit sequencing in "Project Structure". |
| Backend change needs tests, double-entry API docs and changelog | PASS. Planned in the contracts and the commit sequence. |
| Help center updates for user-facing changes | PASS. FR-037. |
| Security-sensitive code, migrations and API design: pause and discuss | FLAGGED. This feature has all three (SSRF and credentials, a migration, new endpoints). Nobody is available to discuss, so every decision is recorded in `research.md`. The migration and the SSRF allowlist design should get maintainer review before merge. |
| No silent UX decisions | PASS. UX choices follow the spec. Open items are listed in `research.md`. |

Re-check after Phase 1: PASS. No unjustified violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── history-import-api.md
└── tasks.md             # Created later by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
zerver/models/history_imports.py        # HistoryImport model, status constants
zerver/models/realms.py                 # can_import_history_group (+ GroupPermissionSetting)
zerver/models/realm_audit_logs.py       # HISTORY_IMPORT_* event types (231-237)
zerver/migrations/08xx_*.py             # table + realm group column + default-group backfill
zerver/lib/history_import/
├── __init__.py
├── archive.py          # link/upload handling, TOC reads, archive identity (FR-004, FR-012)
├── safe_download.py    # guarded downloader: IP checks, redirects, vendor-scoped creds (FR-024..027)
├── credentials.py      # SecretBox encrypt/decrypt/wipe (FR-030)
├── preview.py          # preview builder (FR-007..009, 016, 018)
├── people.py           # email matching, role mapping and elevation, placeholders (FR-014..017)
├── channels.py         # name matching, privacy rules, subscriptions (FR-018, 019)
├── merge.py            # batched, checkpointed insertion of messages/DMs/reactions/files (FR-020..023, 028)
└── summary.py          # completion/failure summary and DMs (FR-029)
zerver/actions/history_import.py        # state transitions, audit logs, approval, notifications, scheduling
zerver/views/history_import.py          # REST endpoints (FR-033)
zerver/worker/deferred_work_high_latency.py   # new event types: history_import_preview / history_import_run
zerver/worker/deferred_work.py          # same event types when the dedicated queue is off
zerver/management/commands/start_due_history_imports.py   # cron dispatcher for scheduled starts (FR-011)
zerver/lib/exceptions.py                # typed errors
zerver/lib/events.py, event_types.py    # realm setting in register/update events
zerver/views/realm.py                   # PATCH /realm: can_import_history_group (owner only)
zerver/openapi/zulip.yaml, api_docs/changelog.md, version.py   # API docs + feature level bump
zproject/default_settings.py, computed_settings.py             # HISTORY_IMPORT_ENABLED, allowlist, limits
zproject/urls.py
web/src/settings_history_import.ts, settings_org.ts, settings_config.ts,
  group_permission_settings.ts, settings_components.ts, settings_data.ts,
  state_data.ts, server_events_dispatch.js
web/templates/settings/history_import_admin.hbs, organization_permissions_admin.hbs
web/styles/settings.css
starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx
starlight_help/src/content/docs/import-from-{slack,mattermost,microsoft-teams,rocketchat}.mdx   # link updates
docs/production/ (settings reference for operator allowlist)
zerver/tests/test_history_import_{views,actions,people,channels,merge,downloads,worker}.py
web/tests/settings_history_import.test.cjs
web/e2e-tests/history-import.test.ts
```

**Structure Decision**: Follow Zulip's existing layout of models, actions, views, workers and tests. Put the engine under a new `zerver/lib/history_import/` package, so the large `import_realm.py` is untouched and FR-038 (existing imports unchanged) is easy to verify. Any shared helper extracted from `import_realm.py` or `import_util.py`, for example the file download code, goes into its own no-behavior-change prep commit.

**Commit sequence** (each commit passes tests and lint on its own):

1. Prep: factor the file download and credential header logic in `import_util.py` so a host policy can be injected. No behavior change.
2. `can_import_history_group` realm setting. This is the migration, backend, events, PATCH, openapi and changelog.
3. `HistoryImport` model, migration and audit-log event types.
4. Guarded downloader, with SSRF tests.
5. Archive handling and preview.
6. People, channel and merge engine, checkpointing and resume.
7. Actions: approval, scheduling, notifications, worker and cron dispatcher.
8. REST API, openapi and changelog.
9. Settings UI, plus node and puppeteer tests.
10. Help-center article and links, and operator docs.

## Complexity Tracking

No constitution violations to justify.
