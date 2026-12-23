# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Add an organization-scoped history-import workflow for Slack, Mattermost, and Microsoft Teams. Reuse the existing source converters in `zerver/data_import/`, but implement a separate merge writer that maps converted people, channels, conversations, messages, reactions, and files into an existing `Realm`. Persist preview, approval, scheduling, progress, and outcome in a history-import record; run preparation and import work asynchronously through Zulip's high-latency worker pattern. Keep authorization and approval server-enforced, avoid normal message-send side effects, and give archive URL fetching and source credentials dedicated security handling.

## Technical Context

**Language/Version**: Python 3.10+ (repository requirement), JavaScript/TypeScript for the web app

**Primary Dependencies**: Django, PostgreSQL, RabbitMQ via Zulip's queue helpers, existing source conversion utilities and file-storage abstractions

**Storage**: PostgreSQL for import state and preview/progress metadata; restricted temporary storage for archive processing; configured local/S3 storage for imported message attachments; encrypted short-lived credentials and archive URLs in the import record

**Testing**: Django backend tests with `./tools/test-backend`; frontend unit tests with `./tools/test-js-with-node`; manual end-to-end verification in `./tools/run-dev`

**Target Platform**: Zulip web application and server on supported Linux deployments, including Zulip Cloud and self-hosted Server

**Project Type**: Django web service with JavaScript/TypeScript web client

**Performance Goals**: Median completion under four hours for one million source messages (SC-001); progress updates must remain visible while long-running work proceeds

**Constraints**: Import must merge into the existing realm; preserve current profile/channel settings on matches; never notify, create unread/Mentions state, or edit history for imported messages; tolerate worker redelivery and partial failure; stream or stage large archives without placing link-sourced archives in normal user-upload storage; bound and validate remote fetches; remove credentials after their final use; keep the default new-realm importer unchanged; implement Cloud/self-hosted rollout separately from the upload-size limit.

**Scale/Scope**: One-time migration of up to at least one million messages, across Slack, Mattermost, and Teams, with channels, users, direct conversations, reactions, and attachments; one or more concurrent import records per organization subject to operational rate limits

## Constitution Check

The repository's `.specify/memory/constitution.md` still contains template placeholders and no ratified project principles, so it defines no additional gates. The repository contribution instructions and local engineering conventions remain applicable.

| Gate | Status | Evidence / plan |
|---|---|---|
| Maintainability and reuse | PASS | Reuse the source converters and shared import utilities; keep existing full-realm restore separate from the new merge writer. |
| Data integrity and safety | PASS | Add persisted state, explicit transitions, per-batch checkpoints, and realm-scoped writes; design migrations for Zulip Cloud's rolling deploy model. |
| Security and permissions | PASS WITH REVIEW | The spec defines actor roles and credentials handling. The plan includes backend authorization on each transition, protected secrets, and SSRF defenses; review these security boundaries before implementation ships. |
| Verification | PASS | Plan targeted backend/frontend tests for permissions, state transitions, merge semantics, notifications, redelivery, failure recovery, and rollout configuration. |
| Scope | PASS | Limit this work to planning artifacts; the design does not change or remove the existing new-organization import flow. |

No active constitution violation is identified. The feature necessarily adds persistent schema and touches permissions, import processing, workers, settings, and the web app; migrations and security review are required implementation work rather than grounds to defer this design.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── history-import-http.md
```

### Source Code (repository root)

```text
zerver/
├── actions/history_import.py             # Authorized mutations and transition actions
├── data_import/history_import.py         # Existing-realm merge orchestration and import mapping
├── lib/history_import.py                  # Archive handling, preview, URL safety, helpers
├── migrations/                            # Import model and realm permission setting
├── models/history_import.py               # Persisted import lifecycle and summary
├── views/history_import.py                # Internal JSON endpoints
├── worker/deferred_work_high_latency.py   # Preparation and apply events
└── tests/test_history_import.py            # Backend tests
web/
├── src/settings_config.ts                 # History-import group setting
├── src/settings_data.ts                    # Permission setting state
├── src/history_import.ts                   # Import page and actions
└── tests/history_import.test.ts             # Frontend unit coverage
templates/zerver/
└── realm_history_import.html               # History-import page shell
zproject/
├── default_settings.py                     # Self-hosted default rollout switch
└── urls.py                                  # Internal JSON and page routes
```

The exact file split should follow neighboring modules when implementation begins. Existing source parsers remain in `zerver/data_import/slack.py`, `mattermost.py`, and `microsoft_teams.py`; this feature adapts their normalized output rather than changing their new-realm conversion contracts.

**Structure Decision**: Use Zulip's existing Django layout. Persist the workflow in a new model; put writes in `zerver/actions/`, request handling in `zerver/views/`, and conversion/merge work in the existing `zerver/data_import/` subsystem. The web app uses the current template plus JavaScript/TypeScript client patterns. Internal JSON routes are documented as an application contract but are not public Zulip API endpoints.

## Complexity Tracking

No constitution violations require an exception. The multi-part design is required by the feature's durable approval/scheduling lifecycle, existing-realm merge semantics, source-specific conversion, and large asynchronous workload. The main implementation risk is the merge writer's interaction with existing identity, channel, and message records; keep it isolated from `do_import_realm()` and verify its invariants with focused tests.

## Constitution Check (Post-Design)

The post-design gate remains clear. The proposed database fields and import-manager permission should be introduced with rolling-deploy-safe migrations; every state-changing endpoint must enforce the same actor rules as the UI; queue messages should contain only an import identifier and non-secret control data. Security review must cover URL validation/redirects, credential encryption and deletion, file handling, and multi-owner approval. The data model and contracts below encode the spec's decisions without adding a public API or ongoing synchronization.
