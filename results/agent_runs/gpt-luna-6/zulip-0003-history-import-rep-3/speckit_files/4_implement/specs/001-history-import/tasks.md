---

description: "Task list for importing history into an existing organization"
---

# Tasks: Import History into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/history-import-api.md

**Tests**: Include backend and web test tasks. The plan identifies these as implementation requirements, and quickstart.md defines the end-to-end scenarios.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the phase because it edits different files and has no dependency on incomplete work.
- **[Story]**: User story label from spec.md.
- Descriptions name the implementation or test file to change.

## Path Conventions

This is a Zulip Django application with a TypeScript web client. Paths are repository-root-relative and follow the structure in plan.md.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature's shared model module before adding lifecycle behavior.

- [X] T001 Create `zerver/models/history_import.py` and register its models from `zerver/models/__init__.py`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist realm-scoped import state and shared lifecycle primitives required by every story.

- [X] T002 Define the `HistoryImport` record and its lifecycle fields in `zerver/models/history_import.py`, following `data-model.md` for `HistoryImport.realm_id`, `HistoryImport.source_type`, `HistoryImport.status`, `HistoryImport.created_by_id`, `HistoryImport.created_at`, `HistoryImport.submitted_at`, `HistoryImport.approved_at`, `HistoryImport.started_at`, `HistoryImport.finished_at`, `HistoryImport.approver_id`, `HistoryImport.decision_at`, `HistoryImport.decision`, `HistoryImport.scheduled_at`, `HistoryImport.archive_kind`, `HistoryImport.archive_reference`, `HistoryImport.archive_fingerprint`, `HistoryImport.encrypted_source_credentials`, `HistoryImport.preview`, `HistoryImport.progress`, `HistoryImport.outcome`, `HistoryImport.failure_code`, `HistoryImport.failure_summary`, and `HistoryImport.version`.
- [X] T003 Define preview, source mapping, checkpoint, and attachment outcome records in `zerver/models/history_import.py`, following `data-model.md` for `ImportPreview.channel_merge_count`, `ImportPreview.channel_create_count`, `ImportPreview.people_match_count`, `ImportPreview.people_create_count`, `ImportPreview.unresolved_people_count`, `ImportPreview.message_count`, `ImportPreview.file_count`, `ImportPreview.date_range_start`, `ImportPreview.date_range_end`, `ImportPreview.channel_mappings`, `ImportPreview.person_mappings`, `ImportPreview.excluded_source_channel_ids`, `ImportPreview.archive_fingerprint`, `ImportPreview.parser_version`, `ImportPreview.created_at`, `SourcePersonMapping.source_person_id`, `SourcePersonMapping.source_email`, `SourcePersonMapping.destination_user_id`, `SourcePersonMapping.mapped_role`, `SourcePersonMapping.source_active`, `SourcePersonMapping.identity_details`, `SourceChannelMapping.source_channel_id`, `SourceChannelMapping.source_name`, `SourceChannelMapping.destination_channel_id`, `SourceChannelMapping.action`, `SourceChannelMapping.source_description`, `SourceChannelMapping.source_privacy`, `SourceChannelMapping.current_source_member_ids`, `Imported object checkpoint.import_id`, `Imported object checkpoint.object_type`, `Imported object checkpoint.source_object_id`, `Imported object checkpoint.destination_object_id`, `Imported object checkpoint.state`, `Attachment outcome.source_file_id`, `Attachment outcome.source_url`, `Attachment outcome.destination_attachment_id`, `Attachment outcome.attempt_count`, `Attachment outcome.state`, and `Attachment outcome.failure_summary`.
- [X] T004 Add `zerver/migrations/0819_history_import.py` for the history-import records, their realm-scoped uniqueness and lookup constraints, and the realm import-permission setting with Administrators as its default.
- [X] T005 Implement shared authorized access checks, version-checked lifecycle transitions, and safe lifecycle audit helpers in `zerver/actions/history_import.py`, following the transition and audit rules in `data-model.md` and `contracts/history-import-api.md`, including `Lifecycle audit entry.realm`, `Lifecycle audit entry.actor`, `Lifecycle audit entry.event_time`, `Lifecycle audit entry.import_id`, `Lifecycle audit entry.status_transition`, and `Lifecycle audit entry.summary_counts`.
- [ ] T006 Add the shared high-latency worker event handler and persisted-state claim/recovery entry point in `zerver/worker/history_import.py` so a queued import can be claimed once and resumed after redelivery.

**Checkpoint**: Persistent records, transition primitives, and worker entry point are ready for story implementation.

---

## Phase 3: User Story 1 - Set up and preview a history import (Priority: P1)

**Goal**: An owner or configured import manager can prepare, review, and submit an import into the existing organization, including linked archives and channel exclusions.

**Independent Test**: Prepare a representative Slack, Mattermost, or Teams export, inspect preview mappings and volume, exclude a channel, and submit it; verify unauthorized members cannot list or manage imports and no destination history has yet been written.

### Tests for User Story 1

- [ ] T007 [P] [US1] Add backend tests for import feature availability, owner/import-group authorization, source and archive validation, asynchronous preparation, preview contents, case-insensitive channel matching, unresolved identities, exclusions, refreshed same-content links, and safe responses in `zerver/tests/test_history_import.py`.
- [ ] T008 [P] [US1] Add settings-page tests for source selection, upload/link inputs, preview rendering, channel exclusion, permission-group configuration, and loading/error states in `web/tests/settings_history_import.test.ts`.

### Implementation for User Story 1

- [X] T009 [US1] Add the Cloud/self-hosted feature-availability setting and owner-managed history-import permission group, defaulting to Administrators, in `zerver/models/realms.py` and `zerver/actions/realm_settings.py`.
- [X] T010 [US1] Implement HTTPS archive retrieval and replacement-link fingerprint checks with bounded streaming, redirect/DNS destination revalidation, private-destination operator allowlisting, and private temporary storage in `zerver/lib/history_import.py`.
- [X] T011 [US1] Implement authenticated encryption and terminal-state deletion for source credentials and temporary archive material in `zerver/lib/history_import.py`; keep secrets out of API payloads, worker events, logs, previews, audit entries, and notifications.
- [ ] T012 [US1] Adapt Slack, Mattermost, and Microsoft Teams source readers to produce a normalized history-import preview input in `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py`, and `zerver/data_import/microsoft_teams.py`.
- [X] T013 [US1] Implement preview generation, case-insensitive channel/account matching, unresolved-person reporting, and persisted source mappings in `zerver/data_import/history_import.py`, following `data-model.md` for `ImportPreview.channel_mappings`, `ImportPreview.person_mappings`, `SourceChannelMapping.action`, `SourcePersonMapping.source_email`, and `SourcePersonMapping.mapped_role`.
- [X] T014 [US1] Implement realm-scoped list, create/prepare, detail, and reviewed-selection/archive-link update endpoints in `zerver/views/history_import.py` according to `contracts/history-import-api.md`.
- [X] T015 [US1] Register the authenticated history-import URL routes in `zproject/urls.py` and ensure the collection and detail endpoints recheck feature availability and current permission on every request.
- [X] T016 [US1] Add the organization-settings history-import panel, source/archive form, preview, channel selection, and permission-aware navigation in `web/src/settings_history_import.ts` and `web/src/settings_sections.ts`.

**Checkpoint**: A manager can prepare and review an import while the existing organization remains unchanged.

---

## Phase 4: User Story 2 - Approve and schedule an import (Priority: P1)

**Goal**: Owners can approve or decline non-owner submissions, and authorized managers can schedule or adjust an approved import before it starts.

**Independent Test**: Submit as a non-owner manager and verify each owner receives a decision request; exercise approval, decline, scheduling, rescheduling, cancellation before start, and rejection of cancellation after start.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add backend tests for submission approval rules, owner decisions, version conflicts, schedule changes, cancellation authorization, audit attribution, and duplicate queue delivery in `zerver/tests/test_history_import.py`.
- [ ] T018 [P] [US2] Add web tests for approval/decline actions, schedule editing, cancellation eligibility, and state-conflict feedback in `web/tests/settings_history_import.test.ts`.

### Implementation for User Story 2

- [X] T019 [US2] Implement submit, approve, decline, and cancel transitions with optimistic version checks and actor/time recording in `zerver/actions/history_import.py`, following `data-model.md` for `HistoryImport.status`, `HistoryImport.submitted_at`, `HistoryImport.approver_id`, `HistoryImport.approved_at`, `HistoryImport.decision_at`, `HistoryImport.decision`, `HistoryImport.scheduled_at`, and `HistoryImport.version`.
- [X] T020 [US2] Add submit, approve, decline, and cancel endpoints in `zerver/views/history_import.py` with owner-only decisions and contract-defined authorization/conflict responses.
- [X] T021 [US2] Send each owner an authenticated Notification Bot decision DM for non-owner submissions, and send safe decision messages without credentials or signed links in `zerver/actions/history_import.py`.
- [X] T022 [US2] Dispatch an approved immediate import and add durable due-time dispatch/recovery for scheduled imports in `zerver/management/commands/dispatch_scheduled_history_imports.py` and the supervised scheduled-message service.
- [X] T023 [US2] Add approval, decline, schedule, and pre-start cancellation controls with current-state feedback in `web/src/settings_history_import.ts`.

**Checkpoint**: Import requests are durably approved or declined, and approved work starts immediately or at its persisted scheduled time.

---

## Phase 5: User Story 3 - Find imported history in the existing organization (Priority: P1)

**Goal**: Apply source channels, people, conversations, messages, and supported state additively to the destination organization while preserving existing settings and normal use.

**Independent Test**: Import a fixture with matched and new channels/users, threads, DMs, reactions, and membership changes; verify correct destinations, attribution, source timestamps, access, preserved settings, and absence of normal message side effects.

### Tests for User Story 3

- [ ] T024 [P] [US3] Add backend integration tests for channel/account matches and creation, role mapping, deactivation, memberships, threads, DMs, timestamps, reactions, emoji conflicts, pinned/starred state, excluded channels, and suppressed message side effects in `zerver/tests/test_history_import.py`.
- [ ] T025 [P] [US3] Add regression tests for normalized source conversations and message conversion across the supported importers in `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py`, and `zerver/tests/test_microsoft_teams_importer.py`.

### Implementation for User Story 3

- [ ] T026 [US3] Implement case-insensitive account matching, creation without password/invitation, source role mapping, monotonic role updates, and deactivation-preserving behavior in `zerver/data_import/history_import.py`, following `data-model.md` for `SourcePersonMapping.source_email`, `SourcePersonMapping.destination_user_id`, `SourcePersonMapping.mapped_role`, `SourcePersonMapping.source_active`, and `SourcePersonMapping.identity_details`.
- [ ] T027 [US3] Implement case-insensitive channel merging, source channel creation, and current-member subscriptions while preserving existing channel settings in `zerver/data_import/history_import.py`, following `data-model.md` for `SourceChannelMapping.destination_channel_id`, `SourceChannelMapping.action`, `SourceChannelMapping.source_description`, `SourceChannelMapping.source_privacy`, and `SourceChannelMapping.current_source_member_ids`.
- [ ] T028 [US3] Implement additive channel, topic, direct-message, and group-DM message writes with mapped authors and original timestamps in `zerver/data_import/history_import.py`; bypass notifications, mention/unread creation, edit history, and imported-message labels.
- [ ] T029 [US3] Implement resumable, idempotent object checkpoints for users, channels, conversations, messages, reactions, emoji, and attachment references in `zerver/data_import/history_import.py`, following `data-model.md` for `Imported object checkpoint.import_id`, `Imported object checkpoint.object_type`, `Imported object checkpoint.source_object_id`, `Imported object checkpoint.destination_object_id`, and `Imported object checkpoint.state`.
- [ ] T030 [US3] Preserve supported reactions, custom emoji, and pinned/starred message state during the additive apply stage in `zerver/data_import/history_import.py`, preferring existing organization emoji on name conflicts.
- [ ] T031 [US3] Connect the worker claim loop to bounded apply batches and durable progress/checkpoint updates in `zerver/worker/history_import.py` and `zerver/data_import/history_import.py`.

**Checkpoint**: Source history appears in the existing organization with its source authors, timing, memberships, and supported conversation state.

---

## Phase 6: User Story 4 - Keep attached files and understand the outcome (Priority: P2)

**Goal**: Managers can follow progress and receive a complete outcome; available attachments are copied, and individual retrieval failures do not stop the import.

**Independent Test**: Run an import with retrievable and unavailable attachments; verify per-phase progress, working Zulip file copies, retained source links for failures, a correct outcome delivered to managers and owners, and audit records without an organization-wide announcement.

### Tests for User Story 4

- [ ] T032 [P] [US4] Add backend tests for authenticated file retrieval, bounded retries, private-host allowlisting, per-file failure continuation, safe progress/outcome fields, owner/manager summaries, audit events, and terminal cleanup in `zerver/tests/test_history_import.py`.
- [ ] T033 [P] [US4] Add web tests for phase progress, failure detail, terminal outcomes, and file-failure summaries in `web/tests/settings_history_import.test.ts`.

### Implementation for User Story 4

- [ ] T034 [US4] Implement Slack and Microsoft Teams attachment authentication plus secure retrieval from source-export and customer-hosted file locations in `zerver/data_import/history_import.py` and `zerver/lib/history_import.py`.
- [ ] T035 [US4] Store retrieved attachments through Zulip's configured upload backend, attribute copies to mapped senders, preserve the original message link on bounded-retry failures, and record each outcome in `zerver/data_import/history_import.py`, following `data-model.md` for `Attachment outcome.source_file_id`, `Attachment outcome.source_url`, `Attachment outcome.destination_attachment_id`, `Attachment outcome.attempt_count`, `Attachment outcome.state`, and `Attachment outcome.failure_summary`.
- [ ] T036 [US4] Update persisted worker progress by archive transfer, conversion, file retrieval, and history writing phase in `zerver/worker/history_import.py`, following `data-model.md` for `HistoryImport.progress`.
- [ ] T037 [US4] Record completion/failure summaries and lifecycle audit entries, then notify the import manager and all owners without notifying the full organization in `zerver/actions/history_import.py`, following `data-model.md` for `HistoryImport.outcome`, `HistoryImport.failure_code`, and `HistoryImport.failure_summary`.
- [ ] T038 [US4] Render phase counts, sanitized failures, and terminal outcome summaries in `web/src/settings_history_import.ts`.

**Checkpoint**: Managers and owners can monitor work and understand successful transfers and individual file failures.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Document the distinct existing-organization workflow and validate the integrated user journeys.

- [ ] T039 [P] Update the operational import guidance in `docs/production/export-and-import.md` to explain feature availability, secure-fetch configuration, and the distinction from full-realm restore.
- [ ] T040 [P] Update the Slack, Mattermost, and Teams import help articles in `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx`, and `starlight_help/src/content/docs/import-from-microsoft-teams.mdx` while retaining instructions for the existing new-organization flow.
- [ ] T041 Validate the end-to-end preparation, approval, scheduled execution, import, attachment, retry, and permission-revocation scenarios in `specs/001-history-import/quickstart.md` and fix any implementation gaps in the corresponding feature files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Creates the shared model module; no feature behavior depends on unrelated project setup.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories because the durable realm-scoped state, transition rules, and worker claim path are shared prerequisites.
- **User Stories (Phases 3–6)**: Start after Phase 2. US1 creates reviewable submissions; US2 depends on those submissions; US3 depends on approved work; US4 depends on the worker apply lifecycle and reports its outcomes.
- **Polish (Phase 7)**: Depends on the stories being implemented so docs and quickstart validation match delivered behavior.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P1)**: Depends on US1's ready preview and submission endpoint.
- **US3 (P1)**: Depends on US2's approved worker dispatch and the US1 archive preparation/mappings.
- **US4 (P2)**: Depends on the US3 worker apply path and attachment references.

### Within Each User Story

- Complete that story's backend and web tests alongside implementation; test tasks can be started in parallel with each other.
- Implement data preparation before exposing its endpoints or UI; implement apply behavior before progress and final reporting depend on it.
- Keep tasks sharing the same implementation file sequential unless they are explicitly independent.

### Parallel Opportunities

- T007 and T008, T017 and T018, T024 and T025, and T032 and T033 use distinct test files and can be started in parallel within their story phases.
- After Phase 2, the US1 security/archive work (T010–T011) can proceed alongside source reader adaptation (T012); endpoint and settings UI work follows their contract and can be split across backend and web files.
- In US2, web controls (T023) can proceed alongside backend transition work once the contract is stable.
- In US3, the test tasks T024 and T025 can proceed in parallel; channel/account/message application work shares the additive importer and should be integrated sequentially.
- In US4, web tests (T033) can proceed alongside backend attachment tests (T032); documentation tasks T039 and T040 are independent of each other once implementation behavior is stable.

## Parallel Example: User Story 1

```bash
# Once the API contract is settled, split independent backend and web work:
Task: "Add backend history-import preparation and authorization tests in zerver/tests/test_history_import.py"
Task: "Add history-import settings workflow tests in web/tests/settings_history_import.test.ts"
Task: "Implement secure archive retrieval in zerver/lib/history_import.py"
Task: "Implement settings workflow in web/src/settings_history_import.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Add approval and scheduling backend tests in zerver/tests/test_history_import.py"
Task: "Add approval and scheduling web tests in web/tests/settings_history_import.test.ts"
Task: "Add approval and cancellation controls in web/src/settings_history_import.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Add end-to-end apply tests in zerver/tests/test_history_import.py"
Task: "Add source importer regression tests in the three importer test modules under zerver/tests/"
```

## Parallel Example: User Story 4

```bash
Task: "Add attachment/progress backend tests in zerver/tests/test_history_import.py"
Task: "Add progress and outcome UI tests in web/tests/settings_history_import.test.ts"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 so an authorized manager can prepare, inspect, exclude, and submit a source archive.
3. Validate US1 independently: preview is complete and accurate, permissions are enforced, and no messages or destination changes are written before approval/execution.

### Incremental Delivery

1. Deliver US1 for secure preparation and review.
2. Add US2 for owner control and scheduled dispatch.
3. Add US3 for additive import of conversations and identities.
4. Add US4 for attachments, progress, and outcome reporting.
5. Complete documentation and run the quickstart scenarios after the stories are integrated.

### Parallel Team Strategy

1. Complete shared model, migration, transition, and worker prerequisites together.
2. Split independent backend test and web test work in each story.
3. Split UI work from backend service work after the browser contract is stable; integrate same-file importer and lifecycle changes sequentially.

## Independent Test Criteria

- **US1**: Prepare each supported source, view channel/person/volume/date preview, identify case-insensitive matches, exclude a channel, submit, and verify a non-manager cannot view or mutate it.
- **US2**: Submit as a manager and verify all owners can decide; verify owner submissions skip approval, schedule changes persist, pre-start cancellation works, and running imports cannot be marked cancelled.
- **US3**: Import matched and unmatched channels and people plus threads, DMs, reactions, and memberships; verify target placement, source attribution/time, retained existing settings, and no notification/unread/edit-history side effects.
- **US4**: Verify successful and unavailable files, progress phases, resumable reporting, terminal cleanup, owner/manager summaries, and audit history without a full-organization announcement.

## Notes

- `[P]` means the task can proceed independently because it uses different files and has no dependency on incomplete work.
- Story labels map directly to the four user stories in spec.md.
- `data-model.md` is canonical for model-field constraints; implementation tasks cite the exact constrained entity fields they implement.
- API endpoints are browser-facing session-authenticated JSON contracts; public API exposure requires separate review and documentation.
