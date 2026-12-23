# Implementation Plan: Import History into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Add an asynchronous, reviewable history-import workflow to an existing Zulip organization. Reuse the Slack, Mattermost, and Microsoft Teams source parsers and conversion logic in `zerver/data_import/`, but do not use the full-realm restore path in `zerver/lib/import_realm.py` to apply data to a live organization. Add an additive target-realm importer that resolves source identities and channels against the destination, writes messages and related records in resumable batches without normal message side effects, and records durable preview, approval, schedule, progress, audit, and outcome state.

The UI belongs in organization settings and follows the data-export settings patterns. Session-authenticated web endpoints provide the UI contract; import runs use the high-latency worker queue. A persisted scheduled time is dispatched when due, since RabbitMQ queue events provide immediate work dispatch rather than durable future scheduling.

## Technical Context

**Language/Version**: Python 3.12 (Django backend), TypeScript (web client), PostgreSQL; use the repository's pinned toolchain.

**Primary Dependencies**: Existing Zulip models/actions, `zerver/data_import/{slack,mattermost,microsoft_teams}.py`, Django typed endpoints, Zulip event/queue infrastructure, and existing upload/file-storage abstractions. No new runtime framework is proposed.

**Storage**: PostgreSQL for import lifecycle, preview, mapping, progress, and audit references; Zulip's configured upload storage for retained attachments; private temporary storage for archives and conversion output. Source credentials are stored only as authenticated encrypted data derived from the deployment secret and are erased with temporary material after terminal completion/cancellation/failure.

**Testing**: Existing backend Django test collections for importer, realm settings, permissions, audit, and file handling; TypeScript node tests and frontend UI tests for the settings workflow. Tests are part of implementation tasks; this planning step does not run them.

**Target Platform**: Zulip Cloud and self-hosted Zulip installations.

**Project Type**: Django web application with a TypeScript web client and background workers.

**Performance Goals**: Support a representative one-million-message import with a median end-to-end processing time under four hours, excluding approval and scheduled delay (SC-002). Process in bounded batches and report progress; attachment failures must not stop message import.

**Constraints**: Existing organizations remain available during import. Matching channel/account settings must be preserved. Imports must be resumable and idempotent across worker redelivery. Uploaded archives obey the existing upload limit; HTTPS-linked archives may be larger. Outbound archive and file retrieval must defend against SSRF, redirects to private addresses, unbounded downloads, and credential leakage. No ordinary message notifications, mentions, unread indicators, or edit history may be generated.

**Scale/Scope**: One-time import of Slack, Mattermost, and Microsoft Teams into one existing realm; large workspaces up to at least one million messages. No ongoing sync, rollback, Rocket.Chat, app/workflow/plugin import, or Huddles recordings.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template and defines no ratified principles or project-specific gates. No constitution gate can be evaluated from that file. This plan follows the repository contribution rules supplied in `AGENTS.md`: use existing patterns, keep the feature cohesive, test backend and frontend behavior, and document API or user-facing changes.

The implementation will require a database migration and touches permissions, import processing, background work, messaging, files, audit, and organization settings. Those are material review points for implementation; the design below keeps them in one feature and identifies the secure-fetch and live-message-write boundaries explicitly. No implementation work is part of this planning step.

**Gate result before research**: No defined constitution violations; repository-level design constraints are captured above.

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
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
zerver/
├── actions/history_import.py          # Lifecycle transitions, permissions, notifications, audit
├── data_import/                       # Existing source readers plus additive target-realm apply path
├── management/commands/               # Due-import dispatch/recovery command if required by scheduler integration
├── migrations/                        # Import records and realm permission/feature configuration
├── models/                            # HistoryImport state and related persisted data
├── views/history_import.py            # Session-authenticated JSON endpoints
└── worker/                            # High-latency import worker event handling

web/src/
├── settings_sections.ts               # Settings panel registration
└── settings_history_import.ts         # Preview, selection, approval, schedule, progress, and history UI

templates/                             # Organization settings markup following export settings patterns
zerver/tests/                           # Backend lifecycle, conversion/apply, permission, and file tests
web/tests/                              # Settings UI and client behavior tests
zerver/openapi/zulip.yaml               # Document endpoints if exposed as supported public API methods
starlight_help/src/content/docs/         # Update source import guidance for existing-organization flow
docs/production/export-and-import.md     # Document operational distinction and server configuration
```

**Structure Decision**: This is a Zulip feature spanning the existing Django application and web client. Keep source-format parsing in `zerver/data_import/`; add a distinct history-import lifecycle and target-realm application path instead of extending new-organization registration or full-realm restoration. The UI is an organization-settings section patterned after `web/src/settings_exports.ts` and `zerver/views/realm_export.py`.

## Constitution Check (post-design)

The constitution file remains an unfilled template. The design uses existing Django models, typed views, user-group permission settings, durable transactions for lifecycle transitions, `queue_event_on_commit` and the high-latency worker for long work, and Zulip audit/event conventions. It introduces no new framework. The necessary migration, live-realm writes, and guarded remote fetch are explicit implementation review points rather than unexplained exceptions.

**Gate result after design**: No defined constitution violations. Before implementation, maintainers should review migration and security-sensitive remote-fetch/write behavior as required by repository guidance.

## Complexity Tracking

No constitution violations require an exception. A separate additive importer and durable job lifecycle are required by the existing-realm behavior: the current `do_import_realm` path is designed to populate a new realm and has destructive cleanup and full-table ordering assumptions that are unsafe for an active organization.
