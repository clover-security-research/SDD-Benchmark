# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Let an organization that already uses Zulip merge Slack, Mattermost or
Microsoft Teams history into itself. The existing converters in
`zerver/data_import/` keep producing the standard Zulip export directory;
a new "merge" importer (`zerver/lib/history_import/`) replaces the
new-realm assumptions of `zerver/lib/import_realm.py` with: email-based
person matching, channel merge by case-insensitive name, DM-conversation
joining, raise-only role mapping, and message insertion that is silent
(read, no notifications, no mentions) and chronologically placed.

A new `HistoryImport` model drives a state machine
(setup → previewing → awaiting approval → approved → running →
completed/failed/cancelled/declined) with owner approval, scheduling, link
renewal and audit logging. Heavy work (preview, run) executes in a new
`history_import` queue worker. Setup/management is exposed through
`/json/history_imports` REST endpoints (documented in OpenAPI) and a new
"Import history" settings panel modeled on "Export organization".
A dedicated hardened outbound HTTP path handles archive links and file
downloads, since the Smokescreen-backed `OutgoingSession` blocks
private-network hosts.

Design decisions with alternatives are in [research.md](research.md); the
riskiest (message ordering, R1) is flagged for maintainer sign-off before
implementation, per AGENTS.md "When to Pause and Discuss".

## Technical Context

**Language/Version**: Python 3.12+ / Django (backend), TypeScript + Handlebars (web app), as in the repo

**Primary Dependencies**: Django, `requests` (via `zerver.lib.outgoing_http`), existing `zerver.data_import` converters, `zerver.lib.import_realm` helpers, RabbitMQ queue workers, `remote-zip`-style HTTP range reading via `zipfile` on a seekable range-request file wrapper (stdlib only; no new dependency)

**Storage**: PostgreSQL (new `HistoryImport` table + 1 realm group setting + audit-log event types); S3/local uploads for uploaded archives and imported files; credentials encrypted at rest

**Testing**: `./tools/test-backend` (new `zerver/tests/test_history_import*.py`, OpenAPI coverage tests), `./tools/test-js-with-node` (settings panel), puppeteer/visual check for the new panel

**Target Platform**: Zulip server (Linux), web app

**Project Type**: web-service (Django backend + TypeScript web frontend)

**Performance Goals**: preview < 2 min regardless of archive size; 1M messages < 4 h; 3.1M msgs / 410k files / 118 GB ≈ 11 h; 8 parallel file downloads per import

**Constraints**: no downtime or degraded chat for live users (batched commits, small transactions, no long table locks); at most 1 active import per realm and 2 per server; never copy link archives during setup; credentials never sent to non-source hosts

**Scale/Scope**: 3.1M messages, 410k files, 2,300 people in a single import

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified
principles). In its absence the gates are the project's binding rules in
`AGENTS.md` and `.claude/rules/*`:

| Gate | Status |
|------|--------|
| Understand before coding; docs read (export-and-import, schema-migrations, api docs) | Pass |
| Tests for all server changes, ~100% coverage, TDD-friendly tasks | Pass (planned in quickstart/tasks) |
| Minimal coherent commits; code moves separate | Pass (see Commit Structure in research.md R12) |
| Double-entry API changelog + OpenAPI | Pass (contracts/rest-api.md) |
| Help center + docs updates (FR-045) | Pass |
| Migrations / security-sensitive / multi-subsystem → pause and discuss | **Triggered**: adds a migration, SSRF-sensitive code, credentials storage, and message-ID renumbering. Recorded as the open review items in research.md "Items needing maintainer sign-off". Not a violation; a required discussion point. |
| No silent UX decisions | Pass: UX choices (privacy-mismatch resolution, link-mismatch policy) are explicit in the spec; none invented here |

Post-design re-check (after Phase 1): same result; no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── rest-api.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/history_imports.py          # HistoryImport model (+ re-export in models/__init__.py)
zerver/migrations/08xx_historyimport.py   # table + Realm.can_import_history_group + audit event types
zerver/lib/history_import/
├── __init__.py
├── fetch.py            # hardened outbound HTTP (SSRF checks, https-only, redirect checks, pinned IP), remote zip reader
├── archive.py          # ArchiveSource (upload | link), TOC + metadata reads, archive fingerprint
├── preview.py          # builds Preview JSON from converter metadata + realm state
├── matching.py         # people (email), channels (name, privacy flags), DM recipients
├── merge.py            # the run: users, channels, subscriptions, messages, files, in resumable batches
├── ordering.py         # chronological ID placement (research R1)
├── files.py            # file download with token scoping, retries, 8 workers
└── credentials.py      # encrypt/decrypt/delete source credentials
zerver/actions/history_import.py          # state transitions, approval, audit logging, notifications
zerver/views/history_import.py            # REST endpoints
zerver/worker/history_import.py           # queue worker (preview + run), 2-per-server cap
zerver/lib/queue.py, zproject/computed_settings.py   # queue registration
zproject/default_settings.py              # HISTORY_IMPORT_ENABLED etc.
zerver/data_import/{slack,mattermost,microsoft_teams}.py  # only: accept pluggable file fetcher + metadata-only entry points
zerver/lib/realm_audit_log / models/realm_audit_logs.py   # new event types
zerver/openapi/zulip.yaml, api_docs/unmerged.d/ZF-*.md    # docs
web/src/history_import_ui.ts, web/templates/settings/{admin_history_import_list,history_import_*}.hbs, web/src/settings_config.ts, settings_org.ts  # panel + group setting
starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx (+ 4 existing import-from-* edits)
docs/subsystems/export-and-import.md      # developer docs
zerver/tests/test_history_import*.py, web/tests/*                     # tests
```

**Structure Decision**: Web-service layout already used by Zulip. New logic
lives in a `zerver/lib/history_import/` package (like other multi-module
subsystems) with thin action/view/worker layers following `realm_export`.
Existing converters are reused unchanged except for two narrow hooks
(pluggable file fetcher; metadata-only scan).

## Complexity Tracking

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|--------------------------------------|
| Separate hardened HTTP client (`fetch.py`) | FR-035: private-network hosts must work, which Smokescreen proxy blocks | Using `OutgoingSession` fails the pilot case; disabling the proxy globally removes SSRF protection for all features |
| Renumbering existing message IDs (R1) | FR-029 chronological order; Zulip orders strictly by message ID | Appending with new IDs breaks chronology; a new sort key touches every narrow/anchor/unread path |
| Own merge importer instead of extending `do_import_realm` | `do_import_realm` creates a realm and remaps all IDs for an empty target | Retrofitting merge into it risks the new-org flow (explicitly out of scope) |
