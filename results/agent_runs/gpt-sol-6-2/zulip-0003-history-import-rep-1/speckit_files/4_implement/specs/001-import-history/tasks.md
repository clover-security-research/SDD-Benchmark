---
description: "Implementation tasks for history import into an existing Zulip organization"
---

# History Import into an Existing Zulip Organization

**Input** — Design documents in `specs/001-import-history/`, including the specification, plan, research, data model, interface contract and quickstart.

**Format** — Tasks use sequential IDs. [P] marks work that can overlap once its prerequisites are complete. Story labels correspond to the specification.

## Phase 1 — Setup

- [X] T001 Add the isolated history-import queue and supervised process configuration in `zproject/config.py` and `puppet/zulip/templates/supervisor/zulip.conf.template.erb`, with ID-only job payloads and existing provisioning conventions.

## Phase 2 — Foundational prerequisites

- [X] T002 Add additive migrations and durable records in `zerver/models/history_import.py` and `zerver/migrations/`. Implement [data-model.md](data-model.md) fields `Realm settings.Realm enablement override`, `Realm settings.import permission group`, `History import.Realm`, `History import.initiator`, `History import.source`, `History import.archive descriptor`, `History import.state`, `History import.row version`, `History import.requested start UTC`, `History import.submitter and approver IDs`, `History import.decision and phase timestamps`, `History import.current preview revision` and `History import.optional run ID`.
- [X] T003 [P] Implement encrypted write-only archive and provider secrets with key IDs, redaction and terminal cleanup helpers in `zerver/lib/history_import_secrets.py`, with operator key configuration in `zproject/default_settings.py`.
- [X] T004 Wire realm-scoped access and the Administrators-default permission group into `zerver/lib/user_groups.py`, `zerver/views/realm.py` and `web/src/settings_org.ts`. Use current membership for each action and enforce owner-only group configuration.
- [X] T005 Add versioned lifecycle transition and audit helpers in `zerver/actions/history_import.py`, co-committing audit entries with transitions and persisting deduplicated notice delivery. Implement [data-model.md](data-model.md) fields `Audit and notice delivery.Realm audit events`, `Audit and notice delivery.import and actor IDs`, `Audit and notice delivery.phase timings`, `Audit and notice delivery.counts`, `Audit and notice delivery.failure category` and `Audit and notice delivery.recipient delivery keys`.
- [X] T006 Add durable claim, fencing, heartbeat and checkpoint storage in `zerver/models/history_import.py`. Implement [data-model.md](data-model.md) fields `Execution and progress.Job/run ID`, `Execution and progress.server slot`, `Execution and progress.lease generation`, `Execution and progress.heartbeat`, `Execution and progress.phase`, `Execution and progress.cursor`, `Execution and progress.applied counts`, `Execution and progress.sanitized failure reason`, `Import provenance.Run`, `Import provenance.source record key`, `Import provenance.entity kind`, `Import provenance.destination ID` and `Import provenance.committed batch`.
- [X] T007 Implement the due-job scanner, missed-dispatch reconciliation and isolated preview/run worker in `zerver/management/commands/process_history_imports.py` and `zerver/worker/queue_processors.py`. Lock claims against lifecycle edits, enforce server and realm capacity, and fence stale workers at write boundaries.

## Phase 3 — US1 Bring history into a live organization (P1)

**Goal** — An owner previews and imports supported uploads while members continue to use the organization.

**Independent test** — Import a small export from each source into a populated realm. Verify channel merges and exclusions, account status and role handling, exact DM membership, searchable chronological history and silence across badges, mentions and notifications.

- [X] T008 [P] [US1] Add upload/API contract and live-realm acceptance coverage in `zerver/tests/test_history_import.py`, including protected history, chronological pagination with ties and old anchors, archive changes, interrupted recovery and silent ingestion.
- [X] T009 [P] [US1] Add web ordering regression cases in `web/tests/message_list_data.test.cjs` for historical pages and live events arriving in a different order.
- [X] T010 [US1] Define the shared normalized source record interface in `zerver/data_import/history_import_records.py`. Capture source keys, roles, status, channel membership, threads, exact DM participants, timestamps, reactions, emoji, stars/pins and file references.
- [X] T011 [P] [US1] Adapt Slack preview and execution parsing in `zerver/data_import/slack.py`, including authorized roster lookup and legacy converter fixture regression coverage in `zerver/tests/test_slack_importer.py`.
- [X] T012 [P] [US1] Adapt Mattermost preview and execution parsing in `zerver/data_import/mattermost.py`, including bulk JSONL and legacy compressed tar upload support, with regression coverage in `zerver/tests/test_mattermost_importer.py`.
- [X] T013 [P] [US1] Adapt Teams preview and execution parsing in `zerver/data_import/microsoft_teams.py`, including Graph metadata and chat records from supported layouts, with regression coverage in `zerver/tests/test_microsoft_teams_importer.py`.
- [X] T014 [US1] Build protected upload ingestion and archive verification in `zerver/data_import/history_import_archive.py`, enforcing the configured upload cap and checking execution evidence before mutation. Implement [data-model.md](data-model.md) fields `Archive identity.Upload reference or protected HTTPS URL`, `Archive identity.archive format`, `Archive identity.immutable version or trusted digest`, `Archive identity.canonical indexed entry manifest` and `Archive identity.metadata fingerprint`; US3 adds the HTTPS path.
- [X] T015 [US1] Build preview person resolution and FR-010 role mapping in `zerver/data_import/history_import_people.py`. Implement [data-model.md](data-model.md) fields `Person mapping.Source user key`, `Person mapping.normalized real email`, `Person mapping.mapped user ID` and `Person mapping.current and proposed role and active state`.
- [X] T016 [US1] Compute channel merges, subscriber changes and private-history eligibility in `zerver/data_import/history_import_channels.py`. Implement [data-model.md](data-model.md) fields `Channel mapping.Source channel key`, `Channel mapping.case-insensitive name`, `Channel mapping.matched stream or planned create`, `Channel mapping.current source subscribers` and `Channel mapping.reviewed access effects`.
- [X] T017 [US1] Build immutable preview revisions, ready notices and exclusion/corrected-source rebuilds in `zerver/actions/history_import_preview.py`. Implement [data-model.md](data-model.md) fields `Preview revision.Archive identity`, `Preview revision.included and excluded source channels`, `Preview revision.source estimates`, `Preview revision.date range`, `Preview revision.unresolved users`, `Preview revision.person and channel decisions`, `Preview revision.destination preconditions` and `Preview revision.visibility disclosures`.
- [X] T018 [US1] Implement owner self-submission and disclosure confirmation in `zerver/actions/history_import.py`. Add create/list/detail/edit/submit routes in `zerver/views/history_import.py` and `zproject/urls.py` with sanitized responses, structured errors and revision/version checks.
- [X] T019 [US1] Add guarded account, channel and subscription writes in `zerver/data_import/history_import_writer.py`. Coordinate guards with ordinary user and channel mutations in `zerver/actions/users.py` and `zerver/actions/streams.py`. Recompute material effects before applying changes, return changed effects to review, preserve active ownership and use normal account actions without generating automatic invitations.
- [X] T020 [US1] Add the silent batched message writer in `zerver/data_import/history_import_writer.py` with ordinary recipients and protected-history access, exact DM participant resolution, source topic rules, original authors and times, read flags, supported reactions/stars/pins and destination emoji precedence. Keep search indexing and commit provenance with each batch.
- [X] T021 [US1] Wire preflight, staged execution phases and same-run recovery in `zerver/data_import/history_import_run.py` and `zerver/views/history_import.py`. Report committed history on failure, verify equivalent inputs and fresh secrets on recovery, resume committed mappings under a new lease and release staging/secrets at terminal transitions.
- [X] T022 [US1] Add opt-in chronological fetch with precise `(date_sent, id)` cursors and preserved numeric anchors in `zerver/views/message_fetch.py` and `zerver/lib/narrow.py`. Update topic and DM recency in `zerver/lib/topic.py` and `zerver/lib/message.py`, applying ordinary access filters per page.
- [X] T023 [US1] Integrate chronological fetch and targeted cache refresh into `web/src/message_list_data.ts`, `web/src/message_fetch.ts` and `web/src/recent_view_ui.ts`, preserving event IDs and unread bootstrap.
- [X] T024 [US1] Add export-style settings list and bookmarkable owner preview in `web/src/settings_history_import.ts`, `web/src/settings_org.ts`, `web/src/hashchange.ts` and `web/templates/settings/history_import.hbs`. Support upload, exclusions, ready/error/progress banners and owner confirmation through the authenticated API.

## Phase 4 — US2 Review and approve a delegated import (P2)

**Goal** — A manager prepares and schedules an import, and an owner controls the decision.

**Independent test** — Use a manager, two owners and an ordinary member to check mobile decision links, denial, approval, decline, cancellation, rescheduling and start races. Exercise equivalent link refresh with the linked-archive support in US3.

- [X] T025 [P] [US2] Add delegated-action contract and concurrency tests in `zerver/tests/test_history_import_review.py`, covering recipient dedupe, cross-realm access, changed permissions, stale versions, schedules and single-winner transitions. Stub archive equivalence at the action boundary until US3 supplies real links.
- [X] T026 [P] [US2] Add delegated decision and status rendering tests in `web/tests/settings_history_import.test.cjs`, covering version conflicts, responsive decision link navigation and available-action states.
- [X] T027 [US2] Implement scheduled submission, approval, decline, cancellation and pre-start logistics edits in `zerver/actions/history_import.py` and `zerver/views/history_import.py`. Bind approval to reviewed effects, retain it for verified equivalent links, and send each active owner one Notification Bot DM with a summary and read-only decision URL.
- [X] T028 [US2] Add schedule, decision, cancellation and link refresh controls to `web/src/settings_history_import.ts` and `web/templates/settings/history_import.hbs`. Use authorized polling and standard banners across mobile and desktop.

## Phase 5 — US3 Import a large archive and recover its attachments (P3)

**Goal** — Preview a linked archive with partial reads and preserve files that Zulip can copy.

**Independent test** — Use an HTTPS archive above the upload cap with byte counters and authorized provider/customer files. Verify partial reads, full retrieval only at execution, copied file access after source removal, original-link fallback, and recipient summaries.

- [X] T029 [P] [US3] Add linked-archive and file contract/integration tests in `zerver/tests/test_history_import_files.py` for range budgets, ZIP64, expiry before writes, equivalent vs changed links, destination policy, retries, concurrency, access, dedupe and interrupted object reconciliation.
- [X] T030 [US3] Implement operator-controlled HTTPS destination validation and provider-scoped authorization in `zerver/lib/history_import_http.py`. Apply policy to DNS resolution, connections and redirects for both archives and files. Reuse existing outgoing HTTP patterns and redact secrets and signed queries.
- [X] T031 [US3] Add indexed ZIP/ZIP64 preview with validated range responses and pinned validators, equivalent link proof and full streamed execution retrieval in `zerver/data_import/history_import_archive.py`. Wire HTTPS create/edit/recovery through `zerver/views/history_import.py` and the archive controls in `web/templates/settings/history_import.hbs`. Enforce the linked-path [data-model.md](data-model.md) rules for `Archive identity.Upload reference or protected HTTPS URL`, `Archive identity.canonical indexed entry manifest` and `Archive identity.metadata fingerprint`.
- [X] T032 [US3] Implement bounded downloads, transient retries, upload reconciliation and link rewriting in `zerver/data_import/history_import_files.py` and `zerver/models/history_import.py`, applying FR-015 and FR-016. Implement [data-model.md](data-model.md) fields `File result.File identity`, `File result.owning mapped author`, `File result.upload/object key`, `File result.affected message references`, `File result.terminal result` and `File result.sanitized exception`.
- [X] T033 [US3] Integrate file claims, phase counts, original-link fallback and completion summaries in `zerver/data_import/history_import_run.py` and `zerver/actions/history_import.py`. Notify the initiator and active owners once each with final totals and sanitized exceptions. Add the permission-checked, idempotent post-completion announcement action in `zerver/views/history_import.py` and wire it in `web/src/settings_history_import.ts`.

## Phase 6 — Polish and cross-cutting concerns

- [X] T034 [P] Document history-import operations and opt-in chronological fetch in `zerver/openapi/zulip.yaml` and add the linked feature-level placeholder and entry under `api_docs/unmerged.d/` using `tools/create-api-changelog`.
- [X] T035 [P] Add `starlight_help/src/content/docs/import-history.mdx` and link it from `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx`, `starlight_help/src/content/docs/import-from-microsoft-teams.mdx` and `starlight_help/src/content/docs/import-from-rocketchat.mdx`. Explain the Rocket.Chat new-organization path.
- [X] T036 [P] Add rollout telemetry in `analytics/lib/counts.py` for weekly starts and completions, executing duration, message counts, failure reasons and distinct completed realms. Document success-criterion measurement, including the support baseline and approved-run failure denominator, in `specs/001-import-history/quickstart.md`.
- [X] T037 Implement and verify rollout settings in `zproject/default_settings.py` and `zproject/prod_settings_template.py` using the per-realm override and FR-020 dates and release defaults. Add rollout regression coverage in `zerver/tests/test_history_import.py`.
- [ ] T038 Run the browser, recovery, legacy-import and instrumented partner-scale checks in `specs/001-import-history/quickstart.md`. Run focused backend and Node tests, scoped lint and `git diff --check`.

## Dependencies and execution order

```text
Setup → Foundation → US1 uploaded owner workflow
US1 → US2 delegated decisions and scheduling
US1 + US2 logistics interface → US3 linked archives and attachments
US1 + US2 + US3 → final integration and rollout validation
```

- Foundation order is T002 and T003, then T004–T006, then T007. T002 and T003 may overlap.
- Write and run story tests before implementing their corresponding behavior. Shared files and cross-story integration follow the graph.
- US1 parallel example — T008 and T009 can start together. After T010, T011–T013 can proceed together in independent source modules.
- US2 parallel example — T025 and T026 can proceed together. T028 integrates after the action contract is wired in T027.
- US3 parallel example — T029 can develop linked-archive tests alongside T025 after the US1 interface stabilizes. Run the linked tests before T030–T033. Link equivalence is validated end to end here.
- After the story interfaces stabilize, T034–T036 can proceed together. Finish rollout validation after T037.

## Implementation strategy

Deliver and verify US1 as the MVP on an enabled disposable realm. Add delegated approval and scheduling in US2, then complete linked archive refresh and resilient attachment copying in US3. Validate each increment through its story scenario and run the shared rollout checks before enablement.

## Validation status

The backend suites cover the upload, review, scheduling, recovery, chronological
fetch, and linked-archive workflows. The linked-archive tests include instrumented
sparse ZIP64 fixtures with directory offsets of 64 GB and 118 GB. Full execution
benchmarks using the partner exports are pending access to those exports.
