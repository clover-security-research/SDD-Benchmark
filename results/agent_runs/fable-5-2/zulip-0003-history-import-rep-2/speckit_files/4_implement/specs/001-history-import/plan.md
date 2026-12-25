# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

History Import lets an organization that already uses Zulip bring a Slack, Mattermost or Microsoft Teams workspace's channels, direct messages, people and files into itself, behind a preview, an owner approval and a scheduled background run.

Technical approach (details in [research.md](./research.md)):

- The existing converters in `zerver/data_import/` produce their usual converted directory from a local copy of the archive. A new package, `zerver/lib/history_import/`, computes an **import plan** from that data and the organization's current state, shows it as the preview, and later applies it.
- A new `HistoryImport` model records each import, its status, preview, approved plan, schedule, progress and summary. A new realm group setting, `can_import_history_group`, names who may import.
- People, channels, subscriptions and role changes are applied through existing action functions; messages, reactions and uploads are bulk-loaded by code extracted from `zerver/lib/import_realm.py`, so imported messages produce no notifications, unreads or Mentions entries.
- The run is bound to what the owner approved: it downloads the archive once, recomputes the plan from that copy, and stops before writing if the plan exceeds the approved one.
- Every request to an archive link or to a URL named in an export goes through one outbound module that permits only public destinations (plus an administrator allowlist), re-checks on every redirect, and attaches source credentials only to the source service's own hosts.
- Source credentials and archive links are stored encrypted, never returned or logged, and deleted when the import ends.
- Previews run on the `deferred_work` queue; runs are claimed from the database by a supervisor-managed `process_history_imports` command, which also provides scheduling and the server-wide concurrency limit.
- The web app gains an "Import history" settings section modeled on the Export organization page, and a "Who can import history" permission control.

One requirement is only partly met and needs a product decision: imported messages cannot be interleaved by sent time with messages **already present** in the same conversation (research R2). Seven items in total are listed for confirmation at the end of [research.md](./research.md).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server); TypeScript (web app); Handlebars templates; MDX (help center)

**Primary Dependencies**: Django 5.2; `requests` / `urllib3` (via `zerver/lib/outgoing_http.py`); `cryptography` (already a dependency) for encrypting stored credentials; tusd for archive uploads; RabbitMQ queue workers; supervisor; Smokescreen outgoing proxy in production. No new third-party dependencies.

**Storage**: PostgreSQL (one new table, one new `Realm` foreign key, new audit-log event types); the existing upload backends (local or S3) for uploaded archives and imported files; `IMPORT_TMPFILE_DIRECTORY` for working space

**Testing**: `./tools/test-backend` (Django test classes, with the `responses` library and mocked name resolution for outbound tests); `./tools/test-js-with-node`; `./tools/test-api` for OpenAPI documentation; `./tools/lint` including mypy; visual checks per `.claude/skills/visual-test/SKILL.md`

**Target Platform**: Zulip server on Linux (Zulip Cloud and self-hosted); web app in supported browsers. No mobile or desktop app changes; notification links open the web app.

**Project Type**: Web application (Django backend plus TypeScript frontend in one repository)

**Performance Goals**: Preview ready within 2 minutes for 90% of imports, including linked archives over 100 GB (SC-005); median run under 4 hours for one million messages (SC-002); organization stays responsive during a run (SC-011)

**Constraints**: Linked archives are not copied at setup (FR-008); no organization write before owner approval and a passing plan comparison (FR-020, FR-021); outbound requests limited to permitted destinations and credentials to their own service (FR-041, FR-042); no notifications or unread changes (FR-035); existing new-organization import flow unchanged (FR-053); at most 2 concurrent runs server-wide and 8 parallel file downloads by default

**Scale/Scope**: Workspaces up to millions of messages and archives over 100 GB; roughly 1 model, 2–3 migrations, 8 endpoints, 1 event type, 1 management command, 1 settings section, 1 help article plus edits to 3 existing ones

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. Rather than treat that as "no rules", this plan is held to the repository's own contribution rules in `AGENTS.md`, which the project instructions make binding. Gates derived from them:

| Gate (source: `AGENTS.md`) | Status before research | Status after design |
|----------------------------|------------------------|---------------------|
| Understand existing code and docs before proposing | Pass — see "What exists today" in research.md | Pass |
| Reuse existing patterns; no duplicated logic where access control or correctness is subtle | Pass — one permission helper, one outbound module, one plan function, existing action functions and loaders | Pass |
| Commits are minimal and coherent; moves and refactors separate from behavior changes | Pass — see "Commit sequence" below | Pass |
| Server changes ship with tests; API changes are documented with changelog and feature level | Pass — planned per commit | Pass |
| User-facing changes update the help center | Pass — FR-052 work planned | Pass |
| Pause-and-discuss triggers: security-sensitive code, migrations, several subsystems, unspecified API or data model | **Triggered, justified** — see Complexity Tracking | **Triggered, justified** |
| No silent design decisions | Pass — every decision is in research.md; seven are flagged for confirmation | Pass |

No unjustified violations. No unresolved NEEDS CLARIFICATION items remain; the confirmation items are decisions already made and recorded, not blockers.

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
│   └── server-settings.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py            # NEW: HistoryImport
│   ├── realms.py                     # can_import_history_group
│   └── realm_audit_logs.py           # new AuditLogEventType values
├── migrations/                       # NEW: table, realm group setting (+ backfill)
├── lib/
│   ├── history_import/               # NEW package
│   │   ├── permissions.py            # feature availability, import-manager and per-import checks
│   │   ├── outbound.py               # destination policy, pinned connections, redirect and credential rules
│   │   ├── secrets.py                # encrypt / decrypt / clear stored credentials and links
│   │   ├── archive.py                # zip validation, ranged listing, download, fingerprint, hash
│   │   ├── roles.py                  # source role → Zulip role table
│   │   ├── plan.py                   # compute plan; compare actual with approved
│   │   ├── preview.py                # preview job
│   │   ├── apply.py                  # people, channels, subscriptions, roles
│   │   ├── messages.py               # bulk load of messages, reactions, attachments
│   │   ├── files.py                  # file fetch callable for converters
│   │   ├── run.py                    # phases, progress, failure handling
│   │   └── notifications.py          # Notification Bot messages
│   ├── import_realm.py               # extract reusable loaders (no behavior change)
│   ├── export.py                     # register table as not exported
│   ├── events.py, event_types.py     # realm_history_import event, initial state
│   └── outgoing_http.py              # unchanged; used by outbound.py
├── data_import/
│   ├── import_util.py                # optional file-fetch callable
│   ├── slack.py, mattermost.py, microsoft_teams.py   # opt-in hooks; source role exposure
├── actions/
│   ├── history_import.py             # NEW: create, update, submit, approve, decline, cancel
│   ├── create_user.py, users.py, streams.py   # optional history_import_id for audit rows
│   └── realm_settings.py             # cancel pending imports on deactivation
├── views/
│   ├── history_import.py             # NEW: endpoints
│   ├── tusd.py                       # authenticated archive upload hooks
│   └── realm.py                      # owner-only can_import_history_group
├── worker/deferred_work.py           # history_import_preview event
├── management/commands/process_history_imports.py   # NEW
├── openapi/zulip.yaml
└── tests/
    ├── test_history_import_outbound.py   # NEW
    ├── test_history_import_plan.py       # NEW
    ├── test_history_import_views.py      # NEW
    ├── test_history_import_run.py        # NEW
    └── fixtures/history_import/          # NEW

zproject/
├── default_settings.py, dev_settings.py, prod_settings_template.py, computed_settings.py
└── urls.py

scripts/setup/generate_secrets.py
puppet/zulip/templates/supervisor/      # process_history_imports program
tools/run-dev                           # start the processor in development

web/
├── src/
│   ├── settings_history_imports.ts     # NEW
│   ├── settings_sections.ts, admin.ts, settings_org.ts, settings_components.ts
│   ├── server_events_dispatch.js, state_data.ts
├── templates/settings/                 # NEW: section, table row, setup modal, preview, summary
├── styles/
└── tests/                              # NEW node tests

starlight_help/src/content/
├── docs/import-history-into-an-existing-organization.mdx   # NEW
├── docs/import-from-slack.mdx, import-from-mattermost.mdx, import-from-microsoft-teams.mdx
└── include/                            # shared import includes

api_docs/changelog.md, version.py, docs/production/, docs/overview/changelog.md
```

**Structure Decision**: The repository's existing layout is used as is: models, actions, views, lib, worker and management command under `zerver/`; settings under `zproject/`; the web app under `web/`; help under `starlight_help/`. All new server logic that is specific to this feature lives in the new package `zerver/lib/history_import/`, so that the security-relevant pieces (permissions, outbound requests, secrets, plan comparison) each have exactly one home.

## Design Notes

These summarize the decisions that shape the tasks. Rationale and alternatives are in research.md.

### Control points

Each safeguard the spec asks for has a single implementation that every path goes through:

| Concern | Single point | Requirements |
|---------|--------------|--------------|
| Who may do what | `permissions.py`: availability, import manager, creator-or-owner, owner; called by every view, the tusd hooks and the run | FR-001 to FR-005 |
| Where the server connects | `outbound.py`; the converters receive a fetch callable and make no direct requests to export-supplied URLs on this path | FR-040 to FR-044 |
| Where credentials go | Decided in `outbound.py` per request by exact hostname | FR-041 |
| Credential lifetime | `secrets.py` plus database check constraint on terminal statuses | FR-010 |
| What a run may change | `plan.py` comparison, then application driven by the approved plan | FR-020, FR-021 |
| Status changes | Transition functions in `zerver/actions/history_import.py`, each writing its audit row | FR-049 |

### Run sequence

1. Claim: re-check feature availability, organization active, creator still an active import manager, approval present (FR-005, FR-020).
2. Download archive once (link) or read the stored upload; validate; hash (research R7, R14). If the link cannot be fetched: notify, leave approved without a start time (User Story 7 scenario 4).
3. Convert with the existing converter, passing the History Import file-fetch callable; files download here with bounded parallelism (research R13).
4. Compute the actual plan and compare it with the approved plan. Excess: stop, return to awaiting approval, notify.
5. Write people, channels, subscriptions and roles in one transaction that re-checks affected rows; then emoji, messages, reactions, attachments and uploads in batches (research R10 to R12, R15).
6. Record summary, clear secrets, delete archive and working files, notify.

### Commit sequence

Each line is one or a few commits that pass tests on their own, in this order:

1. Prep, no behavior change: extract reusable loaders from `import_realm.py`; add the optional file-fetch callable and source-role fields to the converters; add the optional `history_import_id` audit keyword to the action functions.
2. `can_import_history_group` realm setting: model, migrations, API, events, docs, permission UI.
3. Server settings, secret, and the `outbound.py` module with its tests.
4. `HistoryImport` model, audit event types, permissions helper, `secrets.py`.
5. Archive handling and plan computation; preview job; create/list/detail/update/cancel endpoints, upload hooks and event, with API docs.
6. Submit, approve, decline and notifications.
7. Run: processor command, apply, bulk load, files, plan comparison, summary, supervisor configuration.
8. Web app section.
9. Help center and production documentation, changelog.

The feature is unreachable until `HISTORY_IMPORT_ENABLED` is set, so intermediate commits are safe to deploy.

### Testing approach

- **Outbound**: table-driven tests of the destination policy with mocked resolution: private, loopback, link-local and metadata addresses in IPv4, IPv6 and embedded forms; names resolving to several addresses; a name whose resolution changes between calls; redirects to each of those; `https` to `http` redirects; allowlist hits and the never-permitted ranges inside an allowlist; credentials present only for the exact source hosts and dropped on cross-host redirects; byte caps. These back SC-010.
- **Plan**: matching (case, bots, placeholders, duplicates, no email), role table and "only raise", deactivated accounts, merges and privacy combinations, exclusions, conflicts, and every branch of the plan comparison.
- **Views**: every endpoint for owner, non-owner manager (creator and not), administrator outside the group, member, guest, bot and another organization's user; identical refusals for existing and non-existing IDs; stale `preview_id`; state-machine refusals; secrets absent from every response and event.
- **Run**: one end-to-end test per source into an organization with existing channels, people and messages, asserting the User Story 3 to 5 scenarios, the absence of notifications, unread and mention flags, audit rows, credential deletion, and failure at each phase.
- **Unchanged flow**: the existing importer and import/export suites.
- **Web app**: node tests for the new module; visual checks in light and dark themes and narrow widths.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution defines no principles, so there are no constitution violations. The table records the `AGENTS.md` "pause and discuss" triggers this feature hits and why the plan proceeds: nobody is available to discuss, and the instruction for this step is to decide and record.

| Trigger | Why Needed | Simpler Alternative Rejected Because |
|---------|------------|-------------------------------------|
| Security-sensitive code (server-side requests to user-supplied URLs, stored third-party credentials, role elevation, access to private channels) | It is the feature: FR-010, FR-021, FR-041, FR-042 | Each is confined to one module with dedicated tests; relying on the proxy alone or on plaintext storage does not meet the requirements (research R3, R5) |
| Database migrations (new table; new realm group setting with backfill) | Imports need durable state across approval and scheduling; the permission is a spec requirement | Storing imports in an existing table (for example `RealmExport` or `PreregistrationRealm.data_import_metadata`) would overload unrelated models; the group setting follows the established migration pattern |
| Several subsystems change (converters, import loader, actions, settings, web app, help) | The spec spans them | Changes outside the new package are limited to opt-in parameters, extractions without behavior change, and registrations |
| API and data model were not specified by the spec | Left to planning by the spec | Defined in `contracts/` and `data-model.md`; flagged for review |
| Supervisor-managed processor instead of the existing queue | Hours-long, scheduled, concurrency-limited jobs | Queue redelivery and consumer timeouts make long jobs fragile (research R8) |
| FR-034 partly unmet for conversations that already contain messages | Message order is by ID server-wide | Renumbering existing messages or changing feed ordering is outside any safe scope (research R2); needs a product decision |
