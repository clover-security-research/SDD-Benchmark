# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Import managers will be able to bring Slack, Mattermost and Microsoft
Teams history into an **existing** Zulip organization:

- They provide the archive as an upload or as an https link that's read
  with range requests.
- They get a preview built from the archive's metadata, and can exclude
  channels.
- Non-owner submissions need owner approval.
- An approved import starts at its scheduled time, through a
  once-per-deployment scheduler and a dedicated `history_imports` queue
  worker (at most 2 per server, 1 per organization).

The run reuses the existing converters (`zerver/data_import/`) to produce
Zulip export-format data. A new **merge writer**
(`zerver/lib/history_import/`) then writes that data into the live realm
in resumable, idempotent batches:

- It matches people by real email, never deactivates or reactivates
  anyone, and raises roles only up to Administrator.
- It merges channels only when privacy rules allow (FR-023).
- It bulk-inserts messages as read, with no notifications.
- It records mapping rows for tracing.

Every outbound request goes through Smokescreen, using a session that
attaches source credentials only for the vendor's hosts. Credentials are
stored encrypted with a new server secret and deleted when the import
reaches a final status. The feature is exposed through new REST endpoints,
`history_import` events, Notification Bot DMs, audit log entries, a new
realm group-permission setting `can_import_history_group`, and a new
**Organization settings → Import history** page.

## Technical Context

**Language/Version**: Python 3.10+ (the server's supported range; Django
5.x as pinned in `uv.lock`), and TypeScript for the web app.

**Primary Dependencies**:

- Django and PostgreSQL ORM; RabbitMQ queue workers (`zerver/worker/`);
- tusd for resumable uploads (`zerver/views/tusd.py`);
- Smokescreen outgoing proxy (`zerver/lib/outgoing_http.py:OutgoingSession`);
- `requests` + `urllib3.Retry`; stdlib `zipfile`; PyNaCl (`nacl.secret.SecretBox`, already a dependency);
- the existing converters in `zerver/data_import/`;
- web: Handlebars templates, jQuery, Uppy + tus, flatpickr.

No new third-party dependencies.

**Storage**:

- PostgreSQL: new tables `HistoryImport`, `HistoryImportUser`,
  `HistoryImportChannel`, `HistoryImportMessage` and
  `HistoryImportFileFailure`, plus the new FK
  `Realm.can_import_history_group`.
- The upload backend (local or S3) for uploaded archives and imported
  files.
- A local working directory, `IMPORT_TMPFILE_DIRECTORY`, during a run.

**Testing**:

- `./tools/test-backend` (Django `ZulipTestCase`, `responses` for HTTP
  mocks, `zerver/tests/fixtures/*_fixtures/`);
- `./tools/test-js-with-node` for web modules;
- `zerver/tests/test_events.py` for event schemas;
- `zerver/openapi` validation;
- the `visual-test` skill for the UI.

**Target Platform**: Linux servers running Zulip Server 13.0 (self-hosted)
and Zulip Cloud. Supervisor and puppet manage processes.

**Project Type**: Web service (Django monolith) with a single-page web
client in the same repository.

**Performance Goals**:

- Preview of a link to a 100 GB archive in under 10 minutes, fetching
  only the central directory and metadata entries (SC-005).
- 1 M messages in under 4 hours, end to end (SC-002). The write phase uses
  batches of 1000 messages; file downloads use the existing parallel
  download approach.

**Constraints**:

- No archive copy stored before the run (FR-006).
- All egress through the outgoing proxy (FR-032).
- No notifications, unreads or mentions for imported messages (FR-028).
- Resumable without duplicates (FR-037).
- At most 2 concurrent runs per server and 1 per organization.
- Message display order is defined by `Message.id` (research R1).

**Scale/Scope**:

- Exports up to about 120 GB and millions of messages.
- Organizations with thousands of users.
- About 20 to 100 Cloud imports in the first month (SC-003).
- About 25 new backend modules or files, 5 migrations, 1 settings page,
  and 1 help center article plus edits.

There are no unresolved `NEEDS CLARIFICATION` items. Every unknown was
decided in [research.md](./research.md) (R1 to R23). R1 and R5 are
flagged ⚠ for stakeholder confirmation.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template,
with no ratified principles. The project's real governing rules are in
`AGENTS.md` and the files it points to (`.claude/rules/*.md`,
`docs/contributing/*.md`). They're used as the gates below.

| # | Gate (source) | Pre-research | Post-design | Notes |
|---|---------------|--------------|-------------|-------|
| G1 | Understand before coding: read the existing code and docs (AGENTS.md "Understand before coding") | PASS | PASS | Converters, `import_realm.py`, `outgoing_http.py`, tusd, realm group settings, `RealmExport`, the scheduled-message loop, and puppet queues were read. See the research findings. |
| G2 | Reuse existing patterns, no duplicated access control (AGENTS.md "Code Style") | PASS | PASS | Converters, `OutgoingSession`, `do_change_user_role`, `bulk_add_subscriptions`, `create_stream_if_needed`, group-permission settings, and the `realm_export` event pattern are reused. Permissions are in one module (R15). |
| G3 | Security-sensitive work flagged for discussion (AGENTS.md "When to Pause") | FLAG | FLAG | SSRF, credential handling, role elevation and privacy of merged channels. These are covered by the spec's Assumptions and research R5, R6, R10 and R11. Security review is needed before merge. |
| G4 | Database migrations flagged (AGENTS.md "When to Pause"; `docs/subsystems/schema-migrations.md`) | FLAG | FLAG | 5 migrations (see Migrations). The backfill follows previous group-setting additions. |
| G5 | API changes documented with the double-entry changelog (`.claude/rules/api-changelog.md`) | PASS | PASS | New endpoints, events and realm setting. Covered by `zerver/openapi/zulip.yaml` plus `api_docs/unmerged.d/ZF-*.md`. See [contracts/rest-api.md](./contracts/rest-api.md). |
| G6 | Tests with every change; ~98% backend coverage (AGENTS.md "Testing Requirements") | PASS | PASS | One test module per area, with a test for each SC-008 security outcome ([quickstart.md](./quickstart.md)). |
| G7 | Minimal coherent commits, with refactors separate from behavior changes (AGENTS.md "Commit Discipline") | PASS | PASS | Commit and PR order below. Converter refactors (session injection, `source_role`, ID-map parameterization) come first, as no-op prep commits. |
| G8 | User-facing docs updated (AGENTS.md "Help Center Documentation") | PASS | PASS | R23: new article, `import-from-*` edits, permissions pages, production docs. |
| G9 | No silent design or UX decisions (AGENTS.md "What Not To Do") | FLAG | FLAG | R1 narrows FR-027 for conversations that already have messages. R5 requires the proxy in production. Three statuses are added (`preview_ready`, `preview_failed`, `queued`). All are recorded for stakeholder confirmation. None is applied silently. |
| G10 | UI verified visually (`.claude/rules/ui-testing.md`, `visual-test` skill) | PASS | PASS | Planned in quickstart §3. |
| G11 | Change spans several subsystems (AGENTS.md "When to Pause") | FLAG | FLAG | Backend, worker, puppet, web and docs. This is inherent to the feature. Split into separately reviewable PRs below. |

**Gate result**: there are no unjustified violations. The FLAG rows are
the "pause and discuss" items that AGENTS.md requires to be raised. They
don't block planning, but they must be confirmed by maintainers and
security before implementation merges. They're recorded in Complexity
Tracking and in research.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── events-and-notifications.md
│   └── operator-settings.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py           # NEW: HistoryImport + mapping/failure models
│   ├── realms.py                    # + can_import_history_group, REALM_PERMISSION_GROUP_SETTINGS entry
│   ├── realm_audit_logs.py          # + HISTORY_IMPORT_* event types
│   └── __init__.py                  # re-export new models
├── migrations/                      # NEW: 5 migrations (see below)
├── lib/
│   ├── history_import/              # NEW package
│   │   ├── __init__.py
│   │   ├── outgoing.py              # HistoryImportSession, credential host policy, redirect checks (R5)
│   │   ├── remote_archive.py        # RangeRequestFile, link validation (R3)
│   │   ├── fingerprint.py           # central-directory fingerprint (R4)
│   │   ├── credentials.py           # SecretBox encrypt/decrypt (R6)
│   │   ├── sources.py               # per-source metadata readers for preview + converter invocation
│   │   ├── roles.py                 # SOURCE_ROLE_TO_ZULIP_ROLE (spec role table) (R10)
│   │   ├── people.py                # matching + account plan (R10)
│   │   ├── channels.py              # plan_channel_mappings (R11)
│   │   ├── preview.py               # builds preview document
│   │   ├── merge.py                 # merge writer: batches, mapping rows, resume (R2, R8, R9)
│   │   ├── run.py                   # phase orchestration, start-time checks (R15, R17)
│   │   ├── notifications.py         # Notification Bot DM texts (R20)
│   │   └── permissions.py           # FR-033 matrix (R15)
│   ├── import_realm.py              # prep refactor: ID-map-parameterized helpers reused by merge.py
│   ├── event_types.py               # + history_import event schema
│   └── outgoing_http.py             # unchanged (subclassed)
├── data_import/
│   ├── import_util.py               # prep: session injection; no auth headers in UploadFileRequest
│   ├── slack.py                     # prep: session injection; emit source_role
│   ├── mattermost.py                # prep: emit source_role
│   └── microsoft_teams.py           # prep: session injection; emit source_role
├── actions/
│   └── history_imports.py           # NEW: do_create/submit/approve/decline/cancel/update/set_status
├── views/
│   ├── history_imports.py           # NEW: REST endpoints (contracts/rest-api.md)
│   ├── realm.py                     # + can_import_history_group (owner-only)
│   └── tusd.py                      # + history import upload kind (R12)
├── worker/
│   └── history_imports.py           # NEW: @assign_queue("history_imports")
├── management/commands/
│   └── deliver_scheduled_history_imports.py   # NEW scheduler loop (R7)
├── checks.py                        # + proxy-required system check (R5)
├── openapi/zulip.yaml               # + endpoints, events, realm setting
└── tests/
    ├── test_history_import_*.py     # NEW (see quickstart.md)
    └── fixtures/{slack,mattermost,microsoft_teams}_fixtures/history_import/

zproject/
├── urls.py                          # + rest_path("realm/history_imports", ...)
├── default_settings.py              # + HISTORY_IMPORT_* settings
├── computed_settings.py             # + HISTORY_IMPORT_CREDENTIALS_KEY from secrets
└── prod_settings_template.py        # + documentation

scripts/setup/generate_secrets.py    # + history_import_credentials_key
puppet/zulip/manifests/app_frontend_base.pp                   # + 'history_imports' in $base_queues
puppet/zulip/templates/supervisor/zulip.conf.template.erb     # default 2 workers for history_imports
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb # + deliver_scheduled_history_imports
puppet/zulip/templates/logrotate/zulip.template.erb           # + history_imports logs

web/src/
├── settings_history_imports.ts      # NEW: list/detail/preview/actions
├── settings_sections.ts, admin.ts   # register section
├── server_events_dispatch.js        # + history_import events
├── settings_config.ts / settings_org.ts  # can_import_history_group widget
└── state_data.ts                    # + realm_can_import_history_group, realm_history_import_enabled
web/templates/settings/
├── history_imports_admin.hbs        # NEW
├── history_import_preview.hbs       # NEW
└── organization_permissions_admin.hbs  # + Who can import history
web/tests/settings_history_imports.test.cjs   # NEW

starlight_help/src/content/docs/
├── import-history-into-existing-organization.mdx   # NEW
├── import-from-slack.mdx, import-from-mattermost.mdx, import-from-microsoft-teams.mdx  # link to it
└── (roles-and-permissions pages)    # new permission
docs/production/ (settings / deployment docs)       # proxy requirement, allow_addresses
api_docs/unmerged.d/ZF-*.md          # API changelog
```

**Structure Decision**: Zulip's existing monolith layout. Backend logic is
in the `zerver/lib/history_import/` package, with thin `actions/` and
`views/` layers, following `zerver/actions/realm_export.py` and
`zerver/views/realm_export.py`. The worker and scheduler follow
`zerver/worker/` and `deliver_scheduled_messages`. The web UI is a new
organization-settings section next to data exports. The converters stay
the only parsers of source formats.

## Design Overview

### Request flow

```text
Web/API ──▶ views/history_imports.py ──▶ lib/history_import/permissions.py (every call)
                                     └─▶ actions/history_imports.py ──▶ models + audit log + events + DMs
                                                    │
     preview: deferred_work queue ("history_import_preview") ──▶ preview.py ──▶ remote_archive/sources
                                                    │
 deliver_scheduled_history_imports (zulip-once, 1/min) ──▶ status approved→queued (limits) ──▶ history_imports queue
                                                    │
 worker/history_imports.py ──▶ run.py: start checks → download → fingerprint → convert (existing converters,
                               HistoryImportSession) → merge.py batches → summary → final status
```

Building the preview is short work (at most a few minutes), so it runs on
the existing `deferred_work` queue, as a new event type
`history_import_preview`. Runs use the dedicated queue (R7).

### Security invariants and where each is enforced

| Invariant (SC-008) | Enforced in | Test |
|--------------------|-------------|------|
| Never grants owner | `roles.py` table plus `people.py` cap | the table assertion, and a Slack primary owner fixture |
| Never deactivates or reactivates an existing account | `merge.py` never writes `is_active` for `MATCHED` | deleted-in-source and deactivated-in-Zulip fixtures |
| Private history never goes to a public channel; no adding people to a private channel the creator can't administer | `channels.py:plan_channel_mappings`, re-run at start | `legal`/`hr` fixtures |
| Runs only the approved archive | `fingerprint.py` on link update and at run start, plus zip CRC | test that changes the archive after approval |
| No private-network egress | `outgoing.py` (proxy required in production) | proxy-refusal tests, system check test |
| Credentials only to vendor hosts | `outgoing.py:credentials_for_url` | customer-domain file test |
| Credentials deleted at a final status | `actions/history_imports.py:do_set_history_import_status` | one test per final status |

### Migrations

1. `zerver/migrations/0819_realm_can_import_history_group.py`: add a
   nullable FK.
2. `0820_set_default_value_for_can_import_history_group.py`: `RunPython`
   that sets each realm's Administrators system group, batched by realm.
3. `0821_alter_realm_can_import_history_group.py`: make it non-null.
4. `0822_historyimport_and_mapping_tables.py`: the new models and indexes,
   including the partial unique index on `(realm)` for
   `status IN (queued, running)`.
5. Squash 1–3 only if reviewers prefer it. This follows the
   `can_set_topics_policy_group` precedent.

The numbers will be adjusted to whatever is current at implementation
time.

### Suggested PR and commit sequence

Each PR is reviewable on its own and leaves `main` working. Each commit
passes lint and tests.

1. **PR A: converter preparation (no behavior change)**
   - `data_import: Route converter HTTP requests through OutgoingSession.`
     This also fixes existing raw `requests.get` calls.
   - `data_import: Attach source credentials at request time, not in UploadFileRequest.`
   - `data_import: Record source_role on converted users.`
   - `import_realm: Factor ID-map remapping helpers to take explicit maps.`
2. **PR B: models, permission setting, settings and secret**
   - realm setting `can_import_history_group` (migrations 1–3, API docs,
     web settings widget);
   - `HistoryImport` models (migration 4) and audit log types;
   - secret, settings and proxy system check.
3. **PR C: archive access and preview**
   - `outgoing.py`, `remote_archive.py`, `fingerprint.py`, `sources.py`,
     `preview.py`, tusd upload kind;
   - create, get and patch endpoints, preview DMs, events.
4. **PR D: submission, approval and scheduling**
   - submit, approve, decline and cancel endpoints, approval DMs;
   - scheduler command and puppet.
5. **PR E: run**
   - `people.py`, `channels.py`, `merge.py`, `run.py`, worker, summary
     DMs, resume.
6. **PR F: web UI** (Import history page) and **help center** docs.

## Post-design Constitution Re-check

The design artifacts in [data-model.md](./data-model.md),
[contracts/](./contracts/) and [quickstart.md](./quickstart.md) keep every
gate's status from the pre-research check:

- No new third-party dependencies.
- All permission logic is in one module.
- Every security outcome in SC-008 has a named enforcement point and a
  test.
- The API surface is documented for OpenAPI and the changelog.
- The flagged items (G3, G4, G9, G11) are unchanged and listed below for
  stakeholder sign-off.

**Result: PASS, with flags for discussion.**

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation / flagged item | Why Needed | Simpler Alternative Rejected Because |
|--------------------------|------------|-------------------------------------|
| FR-027 narrowed: imported messages are shown after existing messages in conversations that already have messages (R1) | Zulip's message order is `Message.id` from a server-wide sequence. Existing organizations have no free ID range before "now". | Renumbering existing messages breaks links, caches and clients. Ordering by `date_sent` changes every client and the fetch API. Negative IDs collide with sentinels and local echo. |
| Proxy required in production (R5) | FR-032 and SC-008 need SSRF protection for user-supplied URLs. Without Smokescreen there is none. | In-process IP filtering duplicates Smokescreen and is open to DNS rebinding. Allowing imports without a proxy breaks the spec's security decision. |
| New queue plus a new supervisor process (R7) | Runs take hours, and need a server-wide limit of 2 and a scheduled start | `deferred_work_high_latency` would block exports and serialize runs. Cron has no once-per-minute loop pattern. |
| New server secret (R6) | FR-007 requires encrypted credentials | Deriving from `SECRET_KEY` ties key rotation together. Plaintext fails FR-007. |
| Mapping table with a row per imported message (R8, R13) | Exactly-once resume (FR-037) and traceability (FR-030) | Marking messages would make them visible or need a `Message` schema change. ID ranges aren't contiguous under concurrent sends. |
| Three extra statuses (`preview_ready`, `preview_failed`, `queued`) | Needed to tell apart "preview built, not submitted", a preview failure, and "picked by the scheduler" for the limits | Overloading `previewing` or `approved` makes the FR-017 and FR-037 checks ambiguous. |
