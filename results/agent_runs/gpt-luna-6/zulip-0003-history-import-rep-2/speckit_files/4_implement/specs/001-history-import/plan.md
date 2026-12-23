# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Add a one-time Slack, Mattermost, and Microsoft Teams history import flow to Zulip's existing organization settings experience. Reuse the existing source parsers and converters, but introduce a target-organization mapping and persistence pipeline: the current `do_import_realm` path creates/restores a whole realm and cannot safely merge into an active one. Persist preview, approval, schedule, source mappings, progress, and outcomes; execute conversion, file retrieval, and message writes asynchronously in resumable batches. Use Zulip's group-based realm permission framework for import managers and owners for approval and organization-wide control.

## Technical Context

**Language/Version**: Python 3 (repository requires Python >=3.10), TypeScript/JavaScript for the web app.

**Primary Dependencies**: Django, PostgreSQL, RabbitMQ queue workers, Zulip's existing Slack/Mattermost/Teams converters and upload storage abstraction; no new dependency is planned.

**Storage**: PostgreSQL for import lifecycle, preview, mappings, checkpoint/progress, and summaries; temporary filesystem/object storage for staged archives and converted data; the configured Zulip uploads backend for retrieved message files.

**Testing**: `./tools/test-backend` for import lifecycle/converter/writer tests; `./tools/test-js-with-node` for web client tests; `./tools/lint` for changed Python and TypeScript. Manually exercise the settings flow in the development server.

**Target Platform**: Zulip Server and Zulip Cloud, Linux server; desktop/web application settings UI.

**Project Type**: Django web service with TypeScript/JavaScript web application.

**Performance Goals**: A 1-million-message import should meet the spec's median completion target of under four hours. Conversion and database writes must be batched and report durable phase counters; a failed worker delivery must resume without duplicate messages or accounts.

**Constraints**: Preserve existing organization and channel settings; preserve matched user profile data and never lower an existing role; historical writes must not trigger normal message notifications, unread state, mentions, bot triggers, or edit history. Imports are one-time; completed imports have no rollback. Archive URLs and source credentials are sensitive, and archive/file retrieval must be bounded and safe for server-side fetching.

**Scale/Scope**: Three source services, one import per submitted job, with archives that may contain at least 1 million messages; one target organization per import. No ongoing synchronization, Rocket.Chat merge, Slack apps/workflows/Huddles recordings, Mattermost plugin data, or completed-import rollback.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and no ratified principles or gates. There are therefore no constitution-specific violations to evaluate. This plan uses the repository's `AGENTS.md` rules and established Zulip patterns as its quality gates: preserve model/action/view/worker boundaries, use migrations for schema changes, batch long-running work, enforce authorization at every server endpoint, and add focused backend and frontend validation during implementation.

**Pre-design gate**: PASS, provisionally, because the supplied constitution defines no actionable constraints. Re-check after design against the same repository conventions.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── webapp-api.md
└── tasks.md             # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
zerver/
├── actions/history_import.py       # lifecycle transitions and write orchestration
├── data_import/                    # existing source converters, extended/adapted
├── lib/history_import.py           # staged source/target mappings and batched writer
├── models/history_import.py        # import, channel/person/message/file mapping records
├── views/history_import.py         # authorized webapp JSON operations
├── worker/deferred_work_high_latency.py  # dispatch persisted import work
├── migrations/                     # import models and Realm permission setting
└── tests/test_history_import.py    # lifecycle, permission, mapping, and end-to-end tests
web/
├── src/settings_history_import.ts  # settings page behavior and typed client schemas
├── templates/settings/history_imports_admin.hbs
├── templates/settings_overlay.hbs  # settings navigation integration
└── tests/                           # client-side tests
starlight_help/src/content/docs/
├── import-history-into-an-existing-organization.mdx
├── import-from-slack.mdx
├── import-from-mattermost.mdx
└── import-from-microsoft-teams.mdx
```

**Structure Decision**: Keep the feature in the existing Django application and settings UI. Put domain transitions and user-visible writes in `zerver/actions`, web authorization/validation in `zerver/views`, durable entities in `zerver/models`, source parsing alongside current `zerver/data_import` modules, and asynchronous dispatch through the established high-latency queue. Add a separate history-import service/helper for mapping and bulk writes rather than routing data through the full-realm restore function.

## Design Decisions

- Source conversion feeds a staged, target-aware import pipeline. Do not create a temporary or replacement realm to reuse `do_import_realm`.
- Persist each import's state, preview, exclusions, mapping decisions, source archive identity, checkpoint, counters, and result summary. Store message mappings by `(import, source message ID)` so batch retries are idempotent.
- Model import statuses and approval as explicit state transitions. Non-owner submissions require owner approval; owner submissions enter the approved state directly. Scheduled work is claimed atomically from persisted state.
- Use the existing RabbitMQ high-latency queue for conversion and writing, split into bounded resumable work units. Do not use a scheduled-message model for import scheduling.
- Match accounts by case-insensitive real email, and channels by case-insensitive name. Preserve existing account profile/settings and existing channel settings; apply source profile and channel attributes only when creating new records. Create unmatched accounts through Zulip's account-creation actions without a password or invitation email, using the organization's configured authentication methods. Existing roles only move upward. Source-inactive people map to deactivated Zulip accounts; the import never reactivates an already deactivated Zulip account.
- Insert historical messages in timestamp order using a dedicated batched writer. Reuse the historical `UserMessage` flags pattern; do not use normal `send_message` actions. Resolve existing direct-message recipients by canonical participant set before creating a conversation.
- Retrieve message files through the configured upload abstraction with bounded retries. Keep the original source URL in message content when retrieval fails and record the file outcome. Accept HTTPS archive links only; reject unsafe destinations and revalidate redirects and resolved addresses.
- Store Slack and Microsoft credentials only for the import's remaining work, encrypted at rest with a server-configured key; redact them from logs, progress events, responses, and audit summaries, then clear them after terminal completion/failure/cancellation. This is a new security boundary that implementation must cover with focused tests.
- Gate the full feature on a server-level setting. Enable it by default on Zulip Cloud; self-hosted servers default off, with the spec's rollout assumption of opt-in support beginning in Server 13.0 and the stated 13.1 availability milestone. Expose a configurable realm group permission defaulting to Administrators.
- The browser interface uses internal Zulip JSON endpoints. No new public API or OpenAPI contract is specified by this feature.

## Complexity Tracking

No constitution-defined gate is violated. The durable mapping and job records are justified by the million-message target, cross-process retries, approvals, and the requirement not to duplicate writes after worker redelivery.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | N/A | N/A |

**Post-design gate**: PASS, provisionally, for the same reason as the pre-design gate. The design follows existing Zulip model, permission, queue, and upload patterns; no constitution text supplies additional requirements.
