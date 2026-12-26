# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let an organization that already uses Zulip import the channels, direct
messages, people and files of a Slack, Mattermost or Microsoft Teams
workspace, with a preview that an organization owner approves before anything
is written.

Technical approach (details in [research.md](./research.md)):

- The existing converters in `zerver/data_import/` stay the only code that
  understands source formats. A new package `zerver/lib/history_import/`
  builds a preview (a stored, digest-identified plan), and later writes the
  converted data into the existing organization. `do_import_realm` and the
  new-organization flows are not changed in behavior.
- A new `HistoryImport` model carries the lifecycle (setup, preview, approval,
  schedule, run, completion); a `HistoryImportObject` table records what each
  run wrote, which is both the administrators' provenance record and the
  idempotency key for resume.
- The run executes the **approved plan**: accounts created, roles raised,
  channels merged and people subscribed to existing channels are taken from
  what was approved, and the run refuses to write if the archive, the people
  list or the recomputed plan differs.
- Every outbound request made from a user- or archive-supplied address goes
  through a guarded session that checks the address actually connected to on
  every hop; source credentials travel only in a separate session pinned to
  the vendor's hosts.
- Accounts, roles, channels and subscriptions are changed through Zulip's
  standard actions, so clients and the audit log see them as usual; messages
  are bulk-inserted outside the send path, so nothing is notified.
- A new owner-controlled group permission, a REST API, a settings panel
  modelled on Export organization, two queue workers and a scheduler command
  complete it.

**One spec requirement cannot be met as written**: interleaving imported
messages by sent time with messages already in the same conversation
(FR-045). Zulip orders messages by ID. See research R2 and
[Complexity Tracking](#complexity-tracking).

## Technical Context

**Language/Version**: Python 3.10+ (server), TypeScript (web app), Handlebars templates, CSS

**Primary Dependencies**: Django 5.2, PostgreSQL, RabbitMQ queue workers, `requests`/`urllib3` via `zerver/lib/outgoing_http.py`, `cryptography` (AES-GCM, already used), tusd resumable uploads (`zerver/views/tusd.py`), existing converters in `zerver/data_import/`. No new third-party dependency is planned.

**Storage**: PostgreSQL (two new tables, one new `Realm` column, new audit-log event types); the configured upload backend (local disk or S3) for uploaded archives and imported files; local disk under `IMPORT_TMPFILE_DIRECTORY` for per-import working data

**Testing**: `./tools/test-backend` (Django test classes in `zerver/tests/`), `./tools/test-js-with-node`, `./tools/test-migrations`, `./tools/lint` (ruff, mypy, eslint, tsc), OpenAPI validation in `zerver/tests/test_openapi.py`, Puppeteer visual checks via the `visual-test` skill

**Target Platform**: Zulip server on Linux (Zulip Cloud and self-hosted), web app in current browsers. No mobile, desktop or terminal client work.

**Project Type**: Web application (Django backend and TypeScript frontend in one repository)

**Performance Goals**: Preview for a typical export within 2 minutes; setup with a link to a 100 GB+ archive in minutes (SC-006); median run under 4 hours for one million messages (SC-003); organization stays fully usable during a run (FR-063). These are targets to measure during implementation; no measurement exists yet.

**Constraints**: No downtime and no long transactions (messages written in batches of 5,000); at most 2 runs per server and 1 per organization by default; per-import working-space bound; no outbound request to a non-public address unless the server administrator allowlisted it; secrets encrypted at rest and never logged; full backend test coverage for new code; existing import flows unchanged (FR-069)

**Scale/Scope**: Imports up to millions of messages and 100 GB+ archives; roughly 69 functional requirements across 8 user stories; about 10 new REST endpoints, 1 new client event type, 1 new settings panel with an import page, 1 new permission setting, 1 help center article and 3 edited ones

No item is left as NEEDS CLARIFICATION. Questions that arose were decided in
[research.md](./research.md) and are listed there under "Open items for the PM
and engineering lead" because nobody was available to confirm them.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it
contains placeholders and no principles, so it defines no gates. As the spec's
assumptions already state, the repository's contribution guidelines
(`AGENTS.md`, `.claude/rules/`, `docs/contributing/`) are used as the gates
instead.

| Gate (source) | Pre-research | Post-design |
|---|---|---|
| Understand existing code and docs before designing (`AGENTS.md`, "Understand before coding") | Pass: converters, `import_realm.py`, export feature, outbound HTTP, group settings, tus upload and queue workers were read | Pass |
| Each commit a minimal coherent idea; moves and no-op refactors in separate prep commits | Pass: plan separates prep refactors from behavior | Pass: see "Delivery order" |
| Server changes come with tests; ~98% coverage kept | Pass: test modules planned per area | Pass |
| API changes documented with feature level and changelog (`.claude/rules/api-changelog.md`) | Pass | Pass: [contracts/rest-api.md](./contracts/rest-api.md) |
| User-facing change updates the help center | Pass | Pass: FR-068 article and three edits planned |
| Pause for discussion on security-sensitive code, migrations, unclear performance, unspecified API or data model (`AGENTS.md`, "When to Pause and Discuss") | **Flagged**: this feature is all of these | **Flagged, not waived**: nobody was available, so decisions were made and recorded in research.md. They must be reviewed by maintainers before implementation is merged |
| Don't make design or UX decisions silently | Pass: each is recorded with alternatives | Pass |
| No behavior change to existing features unless discussed | Pass: FR-069; converter changes are opt-in seams | Pass |
| Don't claim what isn't verified | Pass | Pass: R2 states FR-045 is not met; unverified items are labelled |

Result: no unjustified violation. One spec requirement is knowingly unmet and
is tracked in Complexity Tracking and research open item 1.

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
│   ├── notifications-and-events.md
│   └── server-configuration.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py            # NEW: HistoryImport, HistoryImportObject
│   ├── realms.py                     # can_import_history_group setting
│   └── realm_audit_logs.py           # new AuditLogEventType values
├── migrations/                       # NEW: tables; three-step group-setting migration
├── lib/history_import/               # NEW package
│   ├── access.py                     # the one permission/availability check
│   ├── secrets.py                    # AES-GCM for credentials and links
│   ├── outbound.py                   # guarded sessions, URL sanitizing
│   ├── archive.py                    # safe extraction, ranged zip reader, fingerprints
│   ├── sources.py                    # per-source adapters over the converters; role table
│   ├── plan.py                       # plan structure, digest, per-viewer serialization
│   ├── preview.py                    # build the plan from a metadata scan + realm state
│   ├── files.py                      # file download phase
│   ├── writer.py                     # apply approved plan; batch message writes
│   └── run.py                        # phases, checkpoints, resume, summary
├── actions/history_imports.py        # NEW: state transitions, audit rows, events, bot DMs
├── views/history_imports.py          # NEW: REST endpoints
├── views/tusd.py                     # History Import upload branch
├── views/realm.py                    # can_import_history_group (owner only)
├── worker/
│   ├── history_import_preview.py     # NEW queue worker
│   └── history_import_run.py         # NEW queue worker
├── management/commands/
│   ├── deliver_scheduled_history_imports.py   # NEW scheduler
│   └── history_import_report.py               # NEW provenance report
├── data_import/                      # prep refactors only: injectable HTTP/session,
│   ├── import_util.py                #   deferred file downloads, metadata scan,
│   ├── slack.py                      #   opt-in non-vendor file hosts
│   ├── mattermost.py
│   └── microsoft_teams.py
├── actions/create_user.py            # prep: user-creation core without onboarding
├── lib/events.py, lib/event_types.py, lib/event_schema.py   # register data, new event
├── lib/export.py                     # new tables in export config
├── openapi/zulip.yaml                # endpoints, event, register fields
└── tests/
    ├── test_history_import_access.py / _api.py
    ├── test_history_import_outbound.py
    ├── test_history_import_archive.py
    ├── test_history_import_preview.py
    ├── test_history_import_run.py
    └── fixtures/history_import/

zproject/
├── default_settings.py, prod_settings_template.py   # HISTORY_IMPORT_* settings
├── computed_settings.py / config                    # encryption key secret
└── urls.py                                          # routes

scripts/setup/generate_secrets.py     # history_import_encryption_key
puppet/zulip/                         # supervisor: two workers, scheduler program

web/
├── src/settings_history_imports.ts   # NEW panel + import page (modelled on settings_exports.ts)
├── src/history_import_*.ts           # NEW: data store, start dialog, preview rendering
├── src/settings_sections.ts, admin.ts, settings_org.ts, settings_components.ts,
│   group_permission_settings.ts, state_data.ts, server_events_dispatch.js
├── templates/settings/history_import_*.hbs   # NEW
├── styles/                           # panel styles
└── tests/                            # node tests for new modules

api_docs/                             # changelog entry; endpoint index
starlight_help/src/content/docs/
├── import-history-into-an-existing-organization.mdx   # NEW
└── import-from-slack.mdx, import-from-mattermost.mdx, import-from-microsoft-teams.mdx
docs/production/settings.md, docs/subsystems/       # operator and developer documentation
```

**Structure Decision**: Zulip's existing single-repository web application
layout is used as it is: Django code under `zerver/` (models, `lib`,
`actions`, `views`, `worker`, `management/commands`, `tests`), settings under
`zproject/`, deployment under `puppet/`, the web client under `web/`, and
documentation under `api_docs/`, `starlight_help/` and `docs/`. The only new
directory is the `zerver/lib/history_import/` package, which keeps the
feature's logic out of `import_realm.py` and `data_import/`.

## Design overview

Each area is specified in the linked artifact; this is the map.

| Area | Requirements | Where specified |
|---|---|---|
| Availability and permission | FR-001 to FR-006 | research R15; [contracts/rest-api.md](./contracts/rest-api.md) capability table |
| Setup, upload, link, secrets | FR-007 to FR-011 | research R5, R6; data model `HistoryImport` |
| Preview | FR-012 to FR-018 | research R5; data model "Plan structure" |
| Approval, schedule | FR-019 to FR-024 | research R7; state machine |
| Integrity between approval and run | FR-025 to FR-027 | research R4 |
| People | FR-028 to FR-035 | research R10 |
| Channels, subscriptions | FR-036 to FR-042 | research R11 |
| Messages, direct messages | FR-043 to FR-050 | research R2, R9, R11 |
| Files, outbound requests, archives | FR-051 to FR-058 | research R3, R13, R14; [contracts/server-configuration.md](./contracts/server-configuration.md) |
| Progress, completion, failure | FR-059 to FR-064 | research R7, R8; [contracts/notifications-and-events.md](./contracts/notifications-and-events.md) |
| Audit, logging, docs | FR-065 to FR-069 | research R9; contracts |

### Run phases

1. **Gate** (scheduler): feature enabled, creator permitted, approver an
   owner, run slot free.
2. **Download archive** into the working area, bounded; verify the archive
   fingerprint.
3. **Convert** with the source's converter (file downloads deferred); verify
   the people fingerprint; recompute the plan and compare with the approved
   plan. Any mismatch up to here ends the run with nothing written.
4. **Download files** through the guarded session; record failures.
5. **Write**: accounts, role raises, channels, subscriptions, emoji; then
   messages in batches with their per-user rows, reactions and attachments,
   each batch in one transaction with its provenance rows.
6. **Complete**: summary, audit row, Notification Bot messages, delete
   credentials, uploaded archive and working data.

### Delivery order

The work is large; to keep it reviewable under Zulip's commit discipline it
is planned as a series of pull requests, each independently mergeable with
the feature disabled by default:

1. Prep refactors in `zerver/data_import/` and `zerver/actions/create_user.py`
   (no behavior change, existing tests unchanged).
2. Guarded outbound sessions and safe archive handling, with tests
   (security-sensitive; reviewed on their own).
3. `can_import_history_group` setting (model, migration, API, settings UI).
4. Models, lifecycle actions, REST API, tus branch, events (no worker yet:
   imports can be created and cancelled).
5. Preview: metadata scans, plan, per-viewer serialization, UI import page
   (delivers Story 2).
6. Submit, approve, decline, schedule and the scheduler (Story 3).
7. Run: writer for people, channels, subscriptions, channel messages
   (Stories 1, 4, 5), then direct messages (Story 6), files (Story 7), link
   archives, progress and resume (Story 8).
8. Help center, operator documentation, changelog.

## Risks and pre-mortem

| Risk | What would go wrong | Mitigation in this plan |
|---|---|---|
| Message ordering (R2) | Imported messages follow existing ones in shared conversations; FR-045 unmet | Stated in preview, help center and here; needs a product decision |
| Server-side request forgery | Server fetches internal addresses on behalf of an import manager | R3: connect-time address check on every hop, feature-scoped allowlist, separate credential session; dedicated test module; SC-010 scenario |
| Privilege gained through an import | Unreviewed owner role, account or private-channel access | R4 layer 3: writer executes only the approved plan; second-owner rule; tests assert SC-008 exactly |
| Reactivating offboarded people | Deactivated account becomes active or subscribed | Matched accounts are never modified except an approved role raise on an active account; SC-009 test |
| Onboarding side effects | New accounts trigger announcements, Welcome Bot or emails | Prep refactor of user creation; tests assert the outbox and message tables are unchanged |
| Notifications from imported messages | Unreads, mentions, emails, push | Send path not used; `mentioned` flags dropped; tests assert SC-007 |
| Secrets leak | Token or pre-signed link in logs, events, audit log or queue | R6; a test greps captured logs, events and audit rows for the fixture secrets |
| Disk exhaustion or archive bombs | Server disk filled | R14 bound and safe extractor |
| Long runs harm the server | Lock contention, queue starvation | Batched transactions; dedicated queues; concurrency limits; performance measured on a large fixture before launch |
| Duplicates after a crash | Double messages or accounts | R8 provenance keys written in the same transaction |
| Retention deletes imported history | Customer loses what was just imported | R12 warning; open item |
| Regression in existing imports | New-organization import changes | Converter changes are opt-in; existing importer tests run unchanged |
| Multi-host deployments | Working directory absent on the resuming host | R8: re-fetch and re-convert; provenance keys independent of converter IDs |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution defines no principles, so there are no constitution
violations. The rows below record where this plan departs from the spec or
adds weight beyond the simplest design, so reviewers can find them.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| FR-045 interleaving by sent time is not delivered (research R2) | Zulip orders messages by server-wide message ID; an import cannot give new rows IDs below existing ones | Reordering the message API by date, or renumbering existing messages, is a separate cross-client project and unsafe to fold into this feature |
| Per-message provenance table (research R9) | FR-048 and FR-062 need a durable record of what each import wrote, and resume needs an idempotency key | A column on `Message` touches Zulip's largest table; no record at all fails FR-048 and makes resume unsafe |
| In-process destination checks in addition to Smokescreen (research R3) | FR-053 must hold where no proxy is deployed, and FR-054 needs an exception scoped to History Import | Smokescreen's allowlist is global to all features and absent on some installs |
| New writer instead of reusing `do_import_realm` (research R1) | Merging into a live organization differs from creating an empty one | A merge mode inside `do_import_realm` would endanger FR-069 |
| Two new queues and a scheduler process (research R7) | Hours-long runs must not block exports; previews must not wait behind runs; one place for FR-023 checks | Reusing `deferred_work_high_latency` blocks other work and cannot enforce the concurrency limits |
