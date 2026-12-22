# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let import managers (owners, plus members of a new **Who can import history**
group setting) import a Slack, Mattermost or Microsoft Teams export into their
**existing** Zulip organization, with a preview, owner approval, scheduling,
progress reporting and a completion summary.

Technical approach (details in [research.md](./research.md)):

- A new `HistoryImport` model with a strict state machine
  (previewing → ready → awaiting approval → approved → running → completed / failed / cancelled / declined), plus
  actions, REST endpoints, Notification Bot DMs and audit-log entries.
- **Preview without copying**: a seekable HTTP-`Range` reader lets `zipfile` read
  only the archive's central directory and metadata members. The archive's
  identity (size + SHA-256 of the central directory) guards link updates and the
  run start.
- **Run**: a scheduler daemon (`run_history_imports`, at most 2 running per
  server) enqueues a new `history_import` queue worker. That worker downloads
  and safely unpacks the archive, runs the **existing converters** into the
  standard export layout, and then a **new merge writer** maps that output onto
  the existing realm: users matched by email, channels by name, DMs into
  existing conversations. Messages are written in transactional 1000-message
  batches with a checkpoint for resume. No events, notifications, unread or
  mention flags are created.
- **Security**: every request goes through the existing Smokescreen-backed
  `OutgoingSession`. Credentials are AES-GCM encrypted at rest and attached only
  to vendor hosts. Archives are unpacked safely. Matched accounts' status is never
  changed and roles are never lowered. Nobody gains access to existing private
  channels.

**One spec deviation needs product sign-off**: Zulip orders conversations by
message ID, so imported messages are ordered by sent time among themselves but
appear *after* pre-existing messages in the same conversation (research R2,
FR-028 / US1-AS2 / US1-AS4).

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) backend; TypeScript + Handlebars web client.

**Primary Dependencies**: Django ORM, `requests`/`urllib3` via `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen proxy), `cryptography` (AES-GCM), stdlib `zipfile`, RabbitMQ queue workers (`zerver/worker/`), existing converters in `zerver/data_import/`, tusd uploads, supervisor/puppet.

**Storage**: PostgreSQL (one new table `zerver_historyimport`, one new `Realm` column); upload backend (local or S3) for the uploaded archive and imported attachments; local working directory under `IMPORT_TMPFILE_DIRECTORY`.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, `responses` for HTTP mocks, `test_events.py`, OpenAPI validation), `./tools/test-js-with-node`, `./tools/test-migrations`, `/visual-test` Puppeteer checks; 100% backend coverage for new files.

**Target Platform**: Zulip server on Linux (Zulip Cloud and self-hosted), web app in browsers; API consumed by web client (mobile clients unaffected).

**Project Type**: Web service + web client inside the existing Zulip monorepo.

**Performance Goals**: 1M-message workspace imports in < 4 h median (SC-002); link preview ready < 2 min for 90% (SC-005); batch writes of 1000 messages per transaction; ≤ 2 concurrent runs/server.

**Constraints**: No full archive copy before run (FR-008); credentials never returned or sent off-vendor (FR-009, FR-035); all outbound via Smokescreen (FR-036); no notifications/unreads/mentions (FR-029); messages indistinguishable from others (FR-030); no rollback; resume without duplicates (FR-032).

**Scale/Scope**: Archives up to ~120 GB, ~1M+ messages, tens of thousands of files, thousands of people and channels per import; preview/mapping JSON sized by people/channels, not messages.

All Technical Context unknowns were resolved in [research.md](./research.md); no `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so the gates
below come from the repository's binding guidelines, `AGENTS.md` and
`docs/contributing/*`.

| Gate | Source | Pre-design | Post-design |
|------|--------|-----------|-------------|
| Follow existing patterns (group settings, actions/views split, queue workers, OutgoingSession, tusd, Notification Bot, RealmAuditLog) | AGENTS.md "Be consistent" | ✅ | ✅ Every subsystem reuses an existing pattern (research R6, R8, R9, R14, R16). |
| No silent design/UX/API decisions; pause on security-sensitive code, migrations, multi-subsystem changes | AGENTS.md "When to Pause" | ⚠️ All apply | ⚠️ **Justified** (see Complexity Tracking). Each decision is recorded in research.md, and R2 is flagged as a spec deviation for sign-off. Migrations follow `docs/subsystems/schema-migrations.md`. |
| API changes documented with double-entry changelog, feature level bump | `.claude/rules/api-changelog.md` | ✅ planned | ✅ contracts/rest-api.md. `zulip.yaml` + `api_docs/changelog.md` + `API_FEATURE_LEVEL` in the API commit. |
| Tests with every change; ~100% backend coverage; node tests; visual tests for UI | AGENTS.md "Testing Requirements", `.claude/rules/testing.md` | ✅ planned | ✅ quickstart.md maps every acceptance scenario to a test. |
| Minimal coherent commits; prep refactors separate; moves separate from changes | AGENTS.md "Commit Discipline" | ✅ | ✅ Commit sequence below. Prep commits (shared `safe_extract_zip`, converters using `OutgoingSession`, credential-scoped downloads) are independently useful and can be split into a separate PR. |
| Help center + developer docs for user-facing change | AGENTS.md "Help Center Documentation" | ✅ planned | ✅ research R18. |
| Security: no SSRF bypass, secrets never exposed, access control not duplicated | AGENTS.md "well factored… access control" | ✅ | ✅ One access helper (`can_import_history`), one credential-scope helper, one outbound session. |

**Result**: PASS with justified exceptions. No unjustified violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md              # This file
├── research.md          # Phase 0 decisions (R1–R18)
├── data-model.md        # HistoryImport model, state machine, JSON shapes, audit, settings
├── quickstart.md        # Validation scenarios mapped to acceptance criteria
├── contracts/
│   ├── rest-api.md      # Endpoints, events, tusd upload, realm setting
│   ├── notifications.md # Notification Bot DMs
│   └── ui.md            # Settings UI states
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py            # NEW HistoryImport model (+ export in __init__.py)
│   ├── realms.py                     # + can_import_history_group setting
│   ├── realm_audit_logs.py           # + HISTORY_IMPORT_* event types
│   └── users.py                      # + UserProfile.can_import_history()
├── migrations/                       # NEW: setting column (3-step) + historyimport table
├── lib/history_import/               # NEW package
│   ├── __init__.py                   # is_history_import_enabled()
│   ├── archive.py                    # RemoteArchiveFile (Range), fingerprint, open_archive()
│   ├── preview.py                    # per-source metadata readers → preview/person/channel mapping
│   ├── credentials.py                # AES-GCM encrypt/decrypt, credential_headers_for_url()
│   ├── roles.py                      # FR-022 role tables, more_privileged()
│   ├── downloads.py                  # history_import_session, failure classification
│   ├── merge.py                      # merge writer: users, channels, subs, emoji, batched messages
│   ├── run.py                        # run orchestration: download → convert → write, heartbeat, progress
│   └── notifications.py              # Notification Bot DM rendering
├── actions/
│   ├── history_imports.py            # NEW create/edit/submit/approve/decline/cancel/resume/start/complete/fail
│   ├── create_user.py                # + history_import kwarg (no signup notices, audit link)
│   └── realm_settings.py             # (existing group-setting machinery handles new setting)
├── views/
│   ├── history_imports.py            # NEW REST endpoints
│   └── tusd.py                       # + history-import upload hooks
├── worker/history_import.py          # NEW HistoryImportWorker (build_preview, run_import)
├── management/commands/run_history_imports.py  # NEW scheduler daemon
├── data_import/
│   ├── import_util.py                # + safe_extract_zip, failed-download collector, credential-scoped headers
│   ├── slack.py / mattermost.py / microsoft_teams.py  # use shared helpers; default_topic_name; raw source roles
├── openapi/zulip.yaml                # endpoints, event, realm setting
└── tests/
    ├── test_history_import.py        # NEW actions/views/permissions/state machine/scheduler
    ├── test_history_import_archive.py# NEW range reader, fingerprint, safe extract
    ├── test_history_import_merge.py  # NEW merge writer
    └── fixtures/history_import/      # NEW small zipped exports
zproject/
├── default_settings.py / prod_settings_template.py / computed_settings.py  # HISTORY_IMPORT_* settings, secret
└── urls.py                           # routes
scripts/setup/generate_secrets.py     # + history_import_credentials_key
puppet/zulip/
├── manifests/app_frontend_base.pp    # + history_import queue
└── templates/supervisor/zulip-once.conf.template.erb  # + run_history_imports daemon
web/
├── src/settings_history_imports.ts   # NEW
├── src/admin.ts / settings_sections.ts / server_events_dispatch.js / settings_org.ts  # wiring + group setting
├── templates/settings/history_imports_admin.hbs, history_import_*.hbs  # NEW
└── tests/settings_history_imports.test.cjs  # NEW
starlight_help/src/content/docs/
├── import-history-into-an-existing-organization.mdx  # NEW
└── import-from-{slack,mattermost,microsoft-teams}.mdx  # updated links
api_docs/changelog.md, docs/production/settings.md, docs/subsystems/queuing.md
```

**Structure Decision**: Everything lives in the existing Zulip monorepo layout.
Backend logic goes in a new `zerver/lib/history_import/` package, because the
feature has several cohesive modules, as `zerver/lib/upload/` does. State changes
go in `zerver/actions/history_imports.py` and HTTP handlers in
`zerver/views/history_imports.py`, following the actions/views split used by
`realm_export`. The frontend settings section follows `settings_exports.ts`.

### Planned commit sequence (for tasks.md)

1. **Prep (could be a separate PR)**: `data_import`: route Slack/Teams API calls through `OutgoingSession`.
2. **Prep**: `data_import`: extract `safe_extract_zip` from `slack.do_convert_zipfile` (no behavior change).
3. **Prep**: `data_import`: attach credentials only to vendor hosts, and record failed file downloads.
4. **Prep**: converters: `default_topic_name` parameter and raw source roles in user output.
5. `models`: add `can_import_history_group` realm setting (migrations, API, web settings UI, tests).
6. `models`: add `HistoryImport` model, audit event types, server settings, secret.
7. `history_import`: archive reader, fingerprint, and preview builders (+ tests).
8. `history_import`: actions, state machine, Notification Bot DMs, REST API, tusd hook, events, OpenAPI, and changelog.
9. `history_import`: merge writer (people, channels, DMs, messages, files, emoji) + run orchestration, worker, scheduler, puppet.
10. `web`: Import history settings section.
11. `help`: help center article and "import from" article updates, plus production docs.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Security-sensitive code (SSRF surface, stored third-party credentials, untrusted archives, role increases, private-channel access) | Inherent to the feature (FR-009, FR-034–FR-036, FR-020, FR-025) | Leaving it out means not building the feature. Risk is contained by reusing Smokescreen, a single credential-scope helper, the shared safe-extract helper, and preview-visible role increases. Needs security review before merge. |
| Database migrations (new table, new realm group setting) | Persistent import state and a group-based permission (FR-001, Key Entities) | A settings-file-only permission can't be per-organization. Keeping state only in queue events can't survive restarts, approval or scheduling. |
| Changes span several subsystems (data import, users, streams, messages, uploads, queue, puppet, web, docs) | Importing into a live realm necessarily touches each | Splitting into separate features would ship an unusable intermediate state. Commits are ordered so each one is deployable. |
| **Spec deviation R2**: imported messages appear after existing messages in merged conversations | Zulip's message ordering is by ID across server, API and all clients | Ordering by `date_sent` server- and client-wide is an API-incompatible change far beyond this feature. Must be confirmed with the product owner, and spec FR-028/US1-AS2/US1-AS4 amended. |
| Feature ships in Zulip 14.0, not 13.0 as the spec says | This checkout is `14.0-dev` | Not a design choice. Release notes and help center use 14.0. |
