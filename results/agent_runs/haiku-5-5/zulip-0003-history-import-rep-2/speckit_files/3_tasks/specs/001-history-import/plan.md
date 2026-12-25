# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Add a way for an organization that already exists in Zulip to import Slack,
Mattermost, or Microsoft Teams history into it. The existing importers only
create a brand-new realm (`zerver/lib/import_realm.py::do_import_realm`, driven
by `zerver/actions/data_import.py::import_slack_data` for the self-serve flow).
This feature instead merges a converted export into a live realm: it matches
people by email, merges channels by case-insensitive name, routes direct
messages into existing one-to-one and group conversations, and writes messages
without notifications, Mentions, unread counts, or edit history.

The technical approach (details in [research.md](./research.md)):

1. Reuse the existing source converters (`zerver/data_import/slack.py`,
   `mattermost.py`, `microsoft_teams.py`) to turn each export into the Zulip
   intermediate dump format, unchanged except for the file-download change
   required by FR-037.
2. Add a new **merge importer** that reads that intermediate dump and writes
   into an existing realm. It resolves users and channels to existing rows
   instead of creating a realm, and it writes messages with the same bulk
   technique as `import_realm.py` but without notification or edit-history side
   effects.
3. Run the work as a two-phase job (preview, then run) on a dedicated deferred
   queue, with an approval state machine, batch checkpoints for resumable runs,
   and a per-server concurrency limit of two.
4. Expose it through a new **Import history** section in Organization settings
   (`web/src/settings_org.ts`, `web/templates/settings/`), gated by a new
   per-organization flag and a "Who can import history" group setting.

## Technical Context

**Language/Version**: Python (Django backend, version as pinned in the repo's
`requirements/`), TypeScript (web app under `web/src/`).

**Primary Dependencies**: Django ORM, the existing `zerver.lib.import_realm`
and `zerver.data_import` modules, RabbitMQ queues via `zerver/lib/queue.py`
and `zerver/worker/`, `requests` through `zerver/lib/outgoing_http.py`
(`OutgoingSession`), Smokescreen HTTP proxy for outgoing requests.

**Storage**: PostgreSQL (new tables for import runs, mappings, and checkpoints;
migrations required). Archive uploads go through `zerver/lib/upload/`
(local or S3 backend) only for the upload path; archive links are never copied
into Zulip storage (FR-004). Downloaded message files are stored via the
normal upload backend (`upload_message_attachment` in
`zerver/lib/upload/__init__.py`).

**Testing**: `./tools/test-backend zerver.tests.test_<module>` for backend
(Django `ZulipTestCase`, see `docs/testing/testing-with-django.md`);
`./tools/test-js-with-node` for frontend logic; `./tools/lint` (includes mypy);
visual check of the new settings page per `.claude/rules/ui-testing.md` and the
visual-test skill.

**Target Platform**: Zulip server (self-hosted) and Zulip Cloud. Feature
enabled per organization (FR-046) and per server by operator (FR-045).

**Project Type**: Web application: Django monolith with a TypeScript frontend
and background queue workers.

**Performance Goals**: SC-003: median under 4 hours for a 1-million-message
workspace. Preview should finish within a few minutes for a link-based archive
(Acceptance Scenario 1 of User Story 1).

**Constraints**:
- No copy of link-based archives into Zulip storage during setup, approval, or
  scheduling (FR-004).
- No notifications, Mentions, unread counts, or edit history from imported
  messages (FR-032, SC-006).
- Batch commits with resumable checkpoints; no duplicate messages on resume or
  re-run of a completed archive (FR-049, Assumptions).
- At most two imports running at once per server (FR-050).
- Source credentials deleted when the run completes (FR-044).
- Outgoing file fetches must go through Smokescreen; the private-network
  requirement (FR-037) is security-sensitive and gated (see Constitution Check).
- Existing new-organization import flow unchanged (FR-048).

**Scale/Scope**: Up to roughly 1 million messages per import, one or more
channels and direct-message conversations per source, and file downloads from
several hosts. Two concurrent imports per server.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: every
principle is a placeholder (`[PRINCIPLE_1_NAME]` and so on). It defines no
gates. The plan therefore checks against the project's own rules in
`AGENTS.md` and the spec's own gates instead. Recorded decision: **no
constitution-based gate was applied; the project rules below are used
instead.** The constitution should be filled in separately.

| Gate | Status | Notes |
|------|--------|-------|
| AGENTS.md: understand before coding (docs, existing code read) | PASS | Import subsystem, Smokescreen docs, queue and upload code reviewed (see research.md). |
| AGENTS.md: security-sensitive code requires discussion | **OPEN (blocking for FR-037 private-network part)** | The spec's own assumption requires security-owner review before planning is final. See research.md, decision R-3. Public-host file fetch can proceed. |
| AGENTS.md: database migrations need discussion (`docs/subsystems/schema-migrations.md`) | **OPEN (plan for review)** | New tables and a Realm column and group setting need migrations. Migrations must be backward compatible with the previous release. See data-model.md. |
| AGENTS.md: API change compatibility | PASS | Endpoints are internal web-app endpoints (under `/json/`, not in `zerver/openapi/zulip.yaml`), so no public API compatibility review applies. See contracts/. Revisit if a public API is added. |
| AGENTS.md: changes span several subsystems | **Noted** | Touches import, queues, settings UI, audit log, notifications, upload, and docs. Covered by staged commits (see Project Structure). |
| Spec: user-facing change needs help center updates | PLANNED | New help center article and links from the four existing import articles (spec Assumptions). Tasks phase. |
| Spec: 2 concurrent imports per server (FR-050) | PLANNED | Enforced in the run claim, with a test. |

**Result**: No unjustified violations. Two items remain open for review, not
resolved by this plan: FR-037 private-network fetch (security) and the
migrations (schema review). They are listed in research.md and must be
resolved before the tasks that depend on them are started.

**Post-design re-check (after Phase 1)**: The design in data-model.md and
contracts/ adds no new violations. It keeps the Smokescreen proxy in place for
all file fetches (R-3), adds no public API (R-10), and uses additive-only
migrations (data-model.md). The two open items above are unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── web-endpoints.md
│   ├── queue-events.md
│   └── audit-and-notifications.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command, not created here)
```

### Source Code (repository root)

Single Django project with a TypeScript frontend. The import code already lives
in `zerver/data_import/`, `zerver/lib/import_realm.py`, and
`zerver/actions/data_import.py`.

```text
zerver/
├── data_import/
│   ├── slack.py                  # existing converter; file-download change only (FR-037)
│   ├── mattermost.py             # existing converter; file-download change only (FR-037)
│   ├── microsoft_teams.py        # existing converter; file-download change only (FR-037)
│   └── import_util.py            # shared converter helpers (reused)
├── lib/
│   ├── import_realm.py           # existing new-realm importer; shared helpers extracted (see below)
│   ├── history_import/           # NEW package: merge importer
│   │   ├── __init__.py
│   │   ├── people.py             # email matching, role max(), status rules (FR-017 to FR-023)
│   │   ├── channels.py           # case-insensitive merge, subscriptions (FR-024 to FR-027)
│   │   ├── conversations.py      # DM and group-DM routing (FR-029)
│   │   ├── messages.py           # batch writes, sent-time order, no-notify flags (FR-030 to FR-034)
│   │   ├── files.py              # download via OutgoingSession, upload, fallback link (FR-036 to FR-039)
│   │   ├── preview.py            # preview computation (FR-007, FR-008)
│   │   └── run.py                # run state machine, checkpoints, concurrency (FR-013, FR-049, FR-050)
│   └── upload/                   # existing; reused
├── actions/
│   └── history_import.py         # NEW: do_* actions (create, submit, approve, decline, cancel, edit schedule/link), audit + notifications
├── models/
│   ├── history_imports.py        # NEW: HistoryImport and mapping models (see data-model.md)
│   └── realms.py                 # existing; new per-org flag (see data-model.md)
├── views/
│   └── history_import.py         # NEW: internal JSON endpoints (see contracts/web-endpoints.md)
├── worker/
│   └── history_import.py         # NEW: queue workers for preview and run (see contracts/queue-events.md)
├── migrations/                   # NEW migration(s) for the new tables, Realm flag, group setting
└── tests/
    ├── test_history_import_people.py
    ├── test_history_import_channels.py
    ├── test_history_import_messages.py
    ├── test_history_import_files.py
    ├── test_history_import_run.py
    ├── test_history_import_views.py
    └── test_history_import_approval.py

web/
├── src/
│   ├── settings_history_import.ts   # NEW: Import history section (list, start, preview, status)
│   ├── settings_org.ts              # existing; register the new section
│   └── settings_sections.ts         # existing; section wiring
├── templates/settings/
│   └── history_import_*.hbs         # NEW templates
└── tests/
    └── settings_history_import.test.cjs  # NEW (if logic is non-trivial)

starlight_help/src/content/docs/
├── import-into-existing-organization.md  # NEW help center article
└── (links added to the four existing import articles)
```

**Structure Decision**: Put the merge importer in a new `zerver/lib/history_import/`
package and leave `import_realm.py` for the new-organization flow (FR-048). The
new package reuses the converters and helpers in `zerver/data_import/` and
`zerver/lib/upload/`. Shared low-level helpers are extracted from
`import_realm.py` in a no-op prep commit before the feature commits, rather
than duplicated. The reason for a separate package: `do_import_realm` assumes it
creates an empty realm (it allocates realm, user, and stream ids and bulk-loads
everything), and reusing it wholesale would risk changing the new-organization
flow.

### Commit plan (for the implementation phase)

Each commit is self-contained and passes lint and tests on its own (AGENTS.md):

1. Prep: extract shared helpers out of `import_realm.py` with no behavior change.
2. Flag and group setting (migration, Realm field, `can_import_history_group`), with tests.
3. Models and migration for history imports and mappings, with tests.
4. Converter change: file downloads through `OutgoingSession` with a history-import role (FR-037 public-host part only). Gated per the research R-3 decision.
5. Merge importer core: people, channels, conversations, messages, with tests.
6. Files: download, upload, fallback, with tests.
7. Actions, approval state machine, audit log, notifications, with tests.
8. Queue workers and concurrency limit, with tests.
9. Settings UI (web endpoints plus TypeScript and templates), with tests and visual check.
10. Help center article and links, plus changelog entry.

## Complexity Tracking

> Constitution Check has no unjustified violations. The table below records the
> two complexity choices that a reviewer should see.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate merge importer package instead of extending `do_import_realm` | Merging into a live realm needs id resolution to existing users and channels, and message writes that never trigger side effects. `do_import_realm` assumes an empty realm. | Extending `do_import_realm` with a "merge" flag would mix two lifecycles in one 1,000-plus-line function and put the new-organization flow at risk (FR-048). |
| Mapping tables for imported messages and files | Required for idempotent resume and for "no duplicates on re-run" (FR-049, Assumptions). | Deduplicating by content or timestamp is not reliable across converters and could drop real messages. |
