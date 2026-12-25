# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

History Import lets an owner-approved, one-time import bring a Slack,
Mattermost or Microsoft Teams workspace into an organization that already
exists, where today every import creates a new one.

Technical approach, from [research.md](./research.md):

- A `HistoryImport` row with an explicit state machine drives each import;
  one transition function enforces both the permission table and the valid
  states (R2, R13).
- Each converter gains a **source manifest** function. One plan builder turns
  a manifest plus the organization's current state into a **plan**: who maps
  to whom, which channels are created or merged, who is subscribed, and an
  itemised list of sensitive changes that are off unless an owner selects
  them (R7).
- Approval stores a digest of the plan's effects. Before writing anything,
  the run rebuilds the plan from the archive it actually obtained and
  refuses to proceed if the digest differs (R8).
- A new loader writes into the existing realm using Zulip's normal actions
  for accounts, channels, subscriptions and roles, and bulk inserts for
  messages, with no notifications, unreads or mentions (R4, R5). A
  provenance table records what each import created and makes retries
  idempotent (R6).
- Every outgoing request goes through one module that uses the server's
  outgoing proxy, refuses the server's own hosts, follows redirects itself,
  and attaches source credentials only to the source vendor's hosts (R10).
  Archives are validated before extraction (R11); credentials and links are
  encrypted at rest and deleted when the import ends (R12).
- A settings page modelled on Data exports, REST endpoints, one new event
  and a new realm group setting, `can_import_history_group` (R13, R19).

## Technical Context

**Language/Version**: Python 3.10+ (server, per `pyproject.toml`); TypeScript and Handlebars (web app)

**Primary Dependencies**: Django; `requests` through `zerver/lib/outgoing_http.py` (`OutgoingSession`, Smokescreen proxy); `cryptography` (Fernet, already a dependency); tusd (existing resumable uploads); RabbitMQ queue workers; existing converters in `zerver/data_import/`. No new third-party dependency.

**Storage**: PostgreSQL (one new `Realm` field, two new tables; no change to `zerver_message`); the configured upload backend (local or S3) for uploaded archives and imported files; `IMPORT_TMPFILE_DIRECTORY` as the working area

**Testing**: `./tools/test-backend` (Django test runner, `responses` for HTTP mocking), `./tools/test-js-with-node`, `./tools/test-js-with-puppeteer`, `./tools/test-migrations`, `./tools/test-api`, `./tools/lint` (ruff, mypy, eslint, tsc)

**Target Platform**: Linux server (Zulip Cloud and self-hosted Zulip Server 13.0); web app in current browsers. No mobile app changes; owners on mobile approve in the browser.

**Project Type**: Web application (Django backend and TypeScript frontend in one repository)

**Performance Goals**: Preview ready in under 2 minutes for a linked archive of any supported size; median run under 4 hours for 1 million messages; 3 million messages and 400,000 files within one weekend (SC-001, SC-002)

**Constraints**: Organization stays usable during a run (batched transactions, no long locks); at most 2 concurrent runs per server and 1 per organization; 8 parallel file downloads per run; disk and memory bounded by settings when reading untrusted archives; migrations must be safe with the previous release's code running (`docs/subsystems/schema-migrations.md`)

**Scale/Scope**: Archives up to about 120 GB, 2,300 people, 3.1 million messages, 410,000 files per import. Roughly 10 REST operations, 1 event type, 1 settings page, 3 management commands, 1 help center article.

No item is marked NEEDS CLARIFICATION; unknowns were resolved in
[research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it
defines no gates. The gates below are taken from the repository's own
contribution rules (`AGENTS.md` and `.claude/rules/`), which are the standards
this project actually enforces.

| Gate | Source | Before research | After design |
|------|--------|-----------------|--------------|
| Understand the existing code and docs before designing | `AGENTS.md` "Understand before coding" | Pass: findings table in research.md | Pass |
| Follow existing patterns; no duplicated access-control logic | `AGENTS.md` "Understand the Code Style" | Pass | Pass: one permission helper (R13), one outbound module (R10), one plan builder (R7), one role table |
| Minimal coherent commits; moves and refactors separate from behavior changes | `AGENTS.md` "Commit Discipline" | Pass | Pass: prep commits listed under "Commit sequence" |
| Independently useful fixes go in separate pull requests | `AGENTS.md` | Pass | Pass: two candidates named under "Found outside this feature" |
| Server changes come with tests; coverage stays complete | `AGENTS.md` "Testing Requirements" | Pass | Pass: R21, quickstart.md |
| API changes documented with the changelog system | `.claude/rules/api-changelog.md` | Pass | Pass: contracts/rest-api.md, R19 |
| User-facing change updates the help center | `AGENTS.md` "Help Center Documentation" | Pass | Pass: FR-058 work listed in the structure |
| UI changes verified visually | `.claude/rules/ui-testing.md` | Pass | Pass: quickstart.md "Visual checks" |
| No silent design or UX decisions | `AGENTS.md` "What Not To Do" | Pass with record | Pass with record: decisions are written in research.md; two need sign-off (below) |
| Pause and discuss: security-sensitive code, migrations, several subsystems, unspecified API or data model | `AGENTS.md` "When to Pause and Discuss" | **Triggered** | **Triggered, recorded** |

The last gate is triggered on every count: this feature is security-sensitive,
adds migrations, touches several subsystems and adds API. Nobody was available
to discuss, and the instructions for this step were to decide and record. That
is done in research.md, and the items a maintainer should confirm are collected
under [Decisions needing sign-off](#decisions-needing-sign-off). This is a
justified deviation, tracked in [Complexity Tracking](#complexity-tracking),
not a silent one. No gate fails without justification.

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
│   ├── events.md
│   └── operator-interface.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py            # NEW: HistoryImport, HistoryImportObject
│   ├── realms.py                     # can_import_history_group
│   └── realm_audit_logs.py           # new AuditLogEventType values
├── migrations/                       # add field (nullable), backfill, non-null; new tables
├── lib/
│   ├── history_import/               # NEW package
│   │   ├── access.py                 # who may do what; import lookup scoped to realm
│   │   ├── outbound.py               # the only place this feature makes HTTP requests
│   │   ├── archive.py                # safe archive reading; range-backed reader for links
│   │   ├── secrets.py                # encrypt/decrypt credentials and links
│   │   ├── manifest.py               # source manifest types
│   │   ├── roles.py                  # source role → Zulip role table
│   │   ├── plan.py                   # build_import_plan, effects digest, per-viewer serialisation
│   │   ├── loader.py                 # write a converted export into an existing realm
│   │   ├── run.py                    # phases, progress, run-start checks, failure handling
│   │   └── notifications.py          # Notification Bot messages, inert-text helper
│   ├── import_realm.py               # prep: extract helpers shared with loader.py
│   ├── event_types.py, event_schema.py, events.py   # history_import event; register fields
│   └── outgoing_http.py              # unchanged; used by outbound.py
├── data_import/
│   ├── slack.py, mattermost.py, microsoft_teams.py  # manifest functions; injectable HTTP/file functions
│   └── import_util.py                # download helpers accept an injected fetcher
├── actions/
│   ├── history_import.py             # NEW: create, submit, approve, decline, cancel, update, transitions
│   └── realm_settings.py             # group setting plumbing (existing pattern)
├── views/
│   ├── history_import.py             # NEW: REST endpoints
│   ├── tusd.py                       # hook branch for history import uploads
│   └── realm.py                      # can_import_history_group, owner-only
├── worker/
│   ├── history_import.py             # NEW: `history_import` queue (runs)
│   └── deferred_work_high_latency.py # preview job event
├── management/commands/
│   ├── start_scheduled_history_imports.py   # NEW
│   ├── history_import_info.py               # NEW
│   └── history_import_stats.py              # NEW
├── openapi/zulip.yaml                # endpoints, event, realm setting
└── tests/
    ├── test_history_import_outbound.py      # NEW
    ├── test_history_import_archive.py       # NEW
    ├── test_history_import_plan.py          # NEW
    ├── test_history_import_api.py           # NEW
    ├── test_history_import_run.py           # NEW
    ├── fixtures/history_import_fixtures/    # NEW small archives for access-control cases
    └── test_events.py, test_realm.py, test_slack_importer.py, …   # extended

zproject/
├── urls.py                           # history_imports routes
├── default_settings.py, prod_settings_template.py, dev_settings.py, computed_settings.py
scripts/setup/generate_secrets.py     # history_import_secrets_key
puppet/zulip/                         # queue worker; zulip-once program for the scheduling loop
api_docs/unmerged.d/ZF-*.md           # created with tools/create-api-changelog

web/
├── src/
│   ├── settings_history_import.ts    # NEW: list, setup dialog, preview, approval, progress, summary
│   ├── settings_sections.ts, admin.ts, hash_util.ts, settings_panel_menu.ts
│   ├── settings_org.ts, settings_components.ts   # Who can import history
│   ├── server_events_dispatch.js, state_data.ts
├── templates/settings/
│   ├── history_import_admin.hbs      # NEW (plus row, preview and dialog partials)
│   ├── admin_tab.hbs, organization_permissions_admin.hbs
├── templates/settings_overlay.hbs
├── styles/                           # reuse existing settings and banner styles
├── tests/                            # node tests for the new module and dispatch
└── e2e-tests/history-import.test.ts  # NEW

starlight_help/src/content/docs/
├── import-history-into-an-existing-organization.mdx   # NEW (FR-058)
├── import-from-slack.mdx, import-from-mattermost.mdx, import-from-microsoft-teams.mdx
starlight_help/astro.config.mjs       # sidebar entry
docs/production/
├── settings.md, export-and-import.md, deployment.md   # operator settings; outgoing proxy note
```

**Structure Decision**: The feature follows the repository's existing layout
for a server feature with a settings page, using Data exports as the model
(`zerver/models` → `zerver/actions` → `zerver/views` → queue worker →
`web/src/settings_*.ts`). Logic that is specific to History Import and is
security-relevant is grouped in the new package `zerver/lib/history_import/`
so it can be reviewed as a unit. Converters stay in `zerver/data_import/` and
are changed only to expose manifests and to accept injected HTTP functions.

## Design overview

### Flow

1. **Create** (`POST /history_imports` and optional tus upload): stores the
   source, encrypted credentials and the archive reference. Only syntax and
   the "is this server" check run in the request.
2. **Preview job** (high-latency deferred-work queue): reads the manifest
   through `outbound.py` and `archive.py`, calls `build_import_plan`, stores
   the plan, notifies the creator. Writes nothing to the organization.
3. **Submit / approve**: the client sends back the effects digest it showed
   and, for owners, the selected sensitive changes. The server checks the
   digest, the caller's right to select each item, and blocking checks.
4. **Scheduling loop** (`start_scheduled_history_imports`): enqueues approved
   imports that are due.
5. **Run** (`history_import` queue), in phases reported as progress:
   `downloading_archive` → `converting` → run-start checks (approver and
   creator still entitled, licences, plan rebuilt from the obtained archive
   equals the approved digest) → `downloading_files` → `writing`. A failed
   check sends the import back to awaiting approval before any write.
6. **Finish**: summary stored, audit log written, creator and owners
   notified, credentials, link, uploaded archive and working directory
   removed.

### Where each security rule is enforced

| Rule (spec) | Single enforcement point |
|-------------|--------------------------|
| Who may see or do what (FR-003 to FR-005) | `zerver/lib/history_import/access.py`, called by every view and the tus hook |
| Valid state for each operation; approve once | Transition function in `zerver/actions/history_import.py`, under a row lock |
| Feature availability (FR-006) | One helper checked by views, hook, workers and loop |
| Where requests may go; which hosts get credentials (FR-012 to FR-015) | `zerver/lib/history_import/outbound.py` |
| Untrusted archive handling (FR-049) | `zerver/lib/history_import/archive.py` |
| Who maps to whom; role, status, merge and subscription outcomes (FR-028 to FR-038) | `zerver/lib/history_import/plan.py`; the loader applies the plan and nothing else |
| What an owner may select (FR-023, FR-036) | Approval in `zerver/actions/history_import.py` |
| Run does what was approved (FR-026, FR-027) | Run-start checks in `zerver/lib/history_import/run.py` |
| What each viewer may see (FR-011, FR-019) | Per-viewer serialisation in `plan.py` |
| Archive text is inert (FR-055) | `notifications.py` helper; default template escaping in the web app |

### Commit sequence

Ordered so that each commit passes tests on its own and nothing is exposed
before its checks exist. The feature switch defaults to off until the last
step.

1. Prep, no behavior change: extract shared helpers from
   `zerver/lib/import_realm.py`; let converter download helpers accept an
   injected fetcher.
2. `can_import_history_group` realm setting: migrations, API, events, docs,
   settings UI.
3. Models and audit event types for imports; secrets helper and
   `generate_secrets.py` entry.
4. `outbound.py` and `archive.py` with their tests.
5. Source manifests per converter; role table; plan builder and digest.
6. REST endpoints, event, tus hook, preview job, access helpers
   (create → preview → submit → approve/decline/cancel), API docs.
7. Loader and run orchestration, queue worker, scheduling loop, puppet.
8. Notifications, summary, management commands, operator docs.
9. Web UI, node and Puppeteer tests.
10. Help center article and links; enable by default on Zulip Cloud.

## Known gaps

- **FR-041 / User Story 3 scenarios 4 and 5, in part** (research R3):
  imported messages cannot be interleaved by sent time with messages that
  already exist in the same topic or direct-message conversation, because
  Zulip orders feeds by message ID. They are correctly ordered among
  themselves and carry their original timestamps; in new channels, new
  topics and new direct-message conversations the requirement is met in
  full. The preview reports how many existing conversations are affected.
  Closing the gap needs a product-wide change to message ordering and
  should be decided by maintainers before release.
- **FR-050, clarified**: people already connected see new channels, people
  and subscriptions immediately through normal events. Imported messages
  appear when a conversation is next loaded; they are not pushed into
  already-open views, since that would require sending message events that
  FR-042 forbids.
- **Analytics**: imported messages are not back-filled into the
  `analytics` count tables in the first release.

## Decisions needing sign-off

Made here because nobody was available; each can be changed independently.

1. Message order in pre-existing conversations (R3, above).
2. Volume tolerance for FR-026: the larger of 25% and 1,000 (R8).
3. History Import requires the outgoing proxy on production servers and
   refuses to run without it (R10).
4. Microsoft Graph credentials are sent only to `graph.microsoft.com` and
   `login.microsoftonline.com`, not to tenant SharePoint hosts, unless
   operators list them (R10).
5. Rollout switch as server settings rather than a per-realm database field
   (R14).
6. Provenance in a separate table, consulted through a management command
   and the import's page, with no per-message field (R6).
7. The eight departures from the PRD listed in the spec's Assumptions.

## Found outside this feature

Worth separate pull requests, per `AGENTS.md`; not part of this work:

- `import_slack_data` in `zerver/actions/data_import.py` writes the Slack
  access token to the log.
- API calls in `zerver/data_import/slack.py` and
  `zerver/data_import/microsoft_teams.py` use `requests.get` directly and
  depend on proxy environment variables instead of `OutgoingSession`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Planning proceeded without the discussion that `AGENTS.md` asks for on security-sensitive code, migrations, multi-subsystem changes and new API | The step's instructions were to decide and record because nobody was available | Stopping would produce no plan; the decisions are listed for sign-off instead |
| A second loader beside `do_import_realm` | Importing into a live realm must go through normal actions for access-controlled objects and must never create or replace a realm | Adding a mode to `do_import_realm` would interleave two different safety models in one long function (R4) |
| New queue and a new long-running process | Runs last hours and must not block exports or previews; scheduled starts need something running when nobody is signed in | The shared deferred-work queue would stall other jobs; cron has no existing pattern for this (R2) |
| FR-041 only partly met | Feed order is by message ID throughout Zulip | Renumbering existing messages or changing feed ordering is a separate, product-wide project (R3) |
