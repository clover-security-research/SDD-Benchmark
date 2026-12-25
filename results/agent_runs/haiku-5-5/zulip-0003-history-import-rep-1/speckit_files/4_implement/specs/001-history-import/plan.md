# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` (feature directory name; no git branch was created by this step; the checkout is detached at `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

**Note**: Phase 0 output is in [research.md](research.md). Phase 1 outputs are in [data-model.md](data-model.md), [contracts/history-import-api.md](contracts/history-import-api.md) and [quickstart.md](quickstart.md).

## Summary

Let an import manager bring Slack, Mattermost or Microsoft Teams history into an organization that already exists. The existing self-serve importers only create new organizations, so this feature reuses their converters (source format to Zulip export records) and replaces the import step with a new one that writes into a live realm. The pipeline is: setup (upload or https archive link), background preview, owner approval, scheduled run in committed batches of 5,000 messages, and completion summary. Imported messages are ordinary messages with original `date_sent`, matched senders, and no notifications, mentions or edit history.

**Blocking design conflict (see research.md, D1)**: Zulip orders messages by `Message.id`, not `date_sent`. The spec requires imported messages to appear in time order among existing messages (US3 scenario 1, FR-033). That cannot be met by inserting rows without renumbering existing messages. This plan cannot be finalized for the message-write phase until the product decision in D1 is made. Everything else can proceed.

## Technical Context

**Language/Version**: Python 3.10+ (`requires-python = ">=3.10"` in `pyproject.toml`) for the server; TypeScript for the web app settings page.

**Primary Dependencies**: Django ORM and migrations; the existing Zulip converters in `zerver/data_import/` (Slack, Mattermost, Microsoft Teams); `requests` with the existing retrying session in `zerver/data_import/import_util.py`; the existing queue framework (`zerver/lib/queue.py`, `zerver/worker/`); the events system (`zerver/lib/events.py`, `docs/subsystems/events-system.md`); the group-permission-setting framework (`GroupPermissionSetting` in `zerver/models/realms.py`).

**Storage**: PostgreSQL, through new Django models and migrations (see data-model.md). Archives are never stored in Zulip's upload backend during setup or while waiting; a run downloads to a local temporary directory and deletes it on completion or failure. Source credentials are stored encrypted (FR-047).

**Testing**: Django backend tests (`./tools/test-backend zerver.tests.test_history_import_*`), with the existing importer test fixtures in `zerver/tests/test_slack_importer.py`, `test_mattermost_importer.py` and `test_microsoft_teams_importer.py` as the model. Web tests with `./tools/test-js-with-node`. Visual check of the settings page with the visual-test skill, and the manual checklist in `.claude/rules/ui-testing.md`.

**Target Platform**: Linux servers (Zulip Cloud and self-hosted). Runs execute in the existing `deferred_work_high_latency` worker so they do not delay latency-sensitive queues.

**Project Type**: Web service (Django monolith with queue workers and a TypeScript web app). Not a library or CLI.

**Performance Goals**: Preview ready within 2 minutes for an archive of up to 118 GB for at least 95% of imports (SC-001). Median run under 4 hours for 1 million messages (SC-002). Batch commits of 5,000 messages (FR-046).

**Constraints**:
- Never write through the per-message send path (`do_send_messages`); it generates notifications and edit history (FR-034). Bulk-insert `Message` and `UserMessage` rows with flags set so nothing is unread, mentioned or alerting.
- Never change existing messages, users or channels beyond what FR-024 to FR-030 allow. Matched channels keep their settings (FR-029).
- Outbound requests are https only and restricted as described in research.md D5, which is security-sensitive.
- Feature gated by `HISTORY_IMPORT_ENABLED` (FR-049), a per-organization flag for design partners (FR-051), and the "Who can import history" group setting (FR-050).

**Scale/Scope**: Up to 118 GB archives; up to 1 million messages in a typical run; at most 2 concurrent runs per server (FR-053).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, so there are no constitutional gates to evaluate. The gates applied here are the repository's rules in `AGENTS.md` and `docs/`:

| Rule (source) | Status | Note |
|---|---|---|
| Understand before coding; read docs and existing code (AGENTS.md "Understand Before Coding") | PASS | Read `zerver/lib/import_realm.py`, `zerver/actions/data_import.py`, `zerver/data_import/*.py`, `zerver/data_import/import_util.py`, `zerver/worker/deferred_work_high_latency.py`. |
| Security-sensitive changes need a discussion pause (AGENTS.md "When to Pause and Discuss") | FLAGGED | Outbound file and archive downloads (D5), role elevation (spec Assumptions), subscription changes to private channels. Planning continues; implementation of these parts requires security review, as the spec requires. |
| Database migrations need a documented plan (docs/subsystems/schema-migrations.md) | FLAGGED | New tables. Migration plan in data-model.md. |
| Pause for unclear performance implications (AGENTS.md) | FLAGGED | Message-id ordering (D1) and the message-map table size (data-model.md) are unresolved. |
| Public API changes need changelog and OpenAPI docs (AGENTS.md; `.claude/rules/api-changelog.md`) | PASS | The endpoints in the contract are internal web-app endpoints, not public REST API. No `zerver/openapi/zulip.yaml` change in this plan. Revisit if they are exposed publicly. |
| Help center docs for user-facing change (docs/documentation/helpcenter.md) | PLANNED | Part of rollout (spec Assumptions "Help center"), not a task of this plan's code phases. |

**Result**: No gate blocks Phase 0 or Phase 1. D1 blocks the message-write design and must be decided before implementation of that phase.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── spec.md
├── plan.md              # This file
├── research.md          # Phase 0 output (decisions D1 to D12)
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output (validation guide)
├── contracts/
│   └── history-import-api.md   # Phase 1 output: internal endpoints, events, audit
├── checklists/
│   └── requirements.md
└── tasks.md             # NOT created by this step (/speckit-tasks)
```

### Source Code (repository root)

Zulip is a Django monolith with a TypeScript web app. The layout below uses the existing directories. New files are marked NEW; changed files are marked CHANGED.

```text
zerver/
├── data_import/                         # Existing converters, reused
│   ├── slack.py                         # CHANGED: expose conversion as a function that returns
│   │                                    #   records without creating a realm (if not already)
│   ├── mattermost.py                    # CHANGED: same
│   ├── microsoft_teams.py               # CHANGED: same
│   ├── import_util.py                   # CHANGED: outbound file download restrictions (D5)
│   └── history_import_source.py         # NEW: archive fetch to temp dir, format detection,
│                                        #   source identity (source person / channel keys)
├── lib/
│   ├── history_import/                  # NEW package
│   │   ├── __init__.py
│   │   ├── preview.py                   # NEW: match people and channels, compute preview counts
│   │   ├── matching.py                  # NEW: email and channel-name matching rules (D6)
│   │   ├── write.py                     # NEW: batched bulk writes into an existing realm (D1, D7)
│   │   ├── files.py                     # NEW: file copy to Zulip storage, owned by sender (D5)
│   │   ├── outbound.py                  # NEW: https-only HTTP session, address checks (D5)
│   │   └── summary.py                   # NEW: completion summary and notifications
│   └── import_realm.py                  # UNCHANGED: self-serve new-organization path (FR-052)
├── actions/
│   └── history_import.py                # NEW: state transitions, approval, cancel, audit entries
├── models/
│   └── history_imports.py               # NEW: HistoryImport, HistoryImportBatch, HistoryImportSourceRecord
├── migrations/                          # NEW migration(s), per docs/subsystems/schema-migrations.md
├── views/
│   └── history_import.py                # NEW: JSON endpoints in contracts/
├── worker/
│   └── deferred_work_high_latency.py    # CHANGED: new event types for preview and run
├── lib/events.py                        # CHANGED: history_import event for admins and importers
├── lib/queue.py                         # CHANGED only if a dedicated queue is chosen (D8)
└── tests/
    ├── test_history_import_preview.py   # NEW
    ├── test_history_import_people.py    # NEW
    ├── test_history_import_channels.py  # NEW
    ├── test_history_import_write.py     # NEW
    ├── test_history_import_approval.py  # NEW
    ├── test_history_import_files.py     # NEW
    └── test_history_import_outbound.py  # NEW

zproject/
├── default_settings.py                  # CHANGED: HISTORY_IMPORT_ENABLED
├── urls.py                              # CHANGED: route JSON endpoints

web/src/
├── settings/
│   └── history_import.ts                # NEW: Organization settings → Import history page
├── server_events_dispatch.ts            # CHANGED: handle history_import events
└── ...                                  # Templates for the page as the settings framework requires

starlight_help/src/content/docs/
└── import-history.md                    # NEW help article (rollout, not a code task)
```

**Structure Decision**: Zulip is a Django monolith, so this is the "web application" case with the backend and frontend in one repository. The converters stay in `zerver/data_import/` and the new write path lives in a new `zerver/lib/history_import/` package. The self-serve path in `zerver/lib/import_realm.py` is left unchanged, which keeps FR-052 easy to verify. Putting the new writer beside it avoids mixing "create a realm" and "write into a realm" logic in one module.

## Phased delivery and commit plan

Each phase is a set of coherent commits, following AGENTS.md "Commit Discipline". Refactors that move code go in their own commits.

1. **Prep (no behavior change)**: Make the three converters return records in memory without creating a realm. Commit separately from any new behavior.
2. **Setup and preview** (User Stories 1, 5 partial): model, setup endpoints, archive fetch, matching, preview counts. No writes to messages.
3. **Approval and scheduling** (User Story 2): state machine, owner notifications, decline, cancel, schedule change, audit log.
4. **Message write** (User Stories 3, 4, 5): **blocked on D1**. Batched writes, subscriptions, roles, deactivation rules.
5. **Files** (User Story 6): https-only fetch with address restrictions (D5), copy to Zulip storage, failure summary.
6. **Progress and summary** (User Story 7): events, phase counts, completion and failure messages.
7. **Archive link replacement** (User Story 8).
8. **Rollout**: group setting, feature flags, help center article. Then the design-partner period.

Phase 2 and 3 can ship without Phase 4 only if the preview is clearly marked as "run not available yet". Phase 5 can follow Phase 4 as the spec allows (User Story 6 is P2).

## Complexity Tracking

> Constitution has no principles to violate. The items below are the justified complexity that the spec itself requires.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New write path beside `do_import_realm` | `do_import_realm` creates a new realm and rewrites all ids. The spec needs writes into a live realm (FR-052 forbids changing the self-serve flow). | Extending `do_import_realm` with a "merge" mode would couple two very different risk profiles and make the self-serve path harder to review (D2). |
| Persistent source-to-Zulip id map table | Resumable runs (FR-045, FR-046) and re-import detection need durable source keys. The existing importers hold ids in memory only. | In-memory maps lose progress on worker restart; deriving keys from message content is not reliable (D9). |
| Outbound network allowlist logic | FR-040 requires reaching private networks; the existing downloader has no restrictions. | Unrestricted fetch is the security risk the spec flags; a blanket block breaks FR-040 (D5). |
