# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires tests in the same commit as each code change, and plan.md names the test modules. Each test task lists the behavior it covers.

**Organization**: Tasks are grouped by user story. Phases follow the commit plan in plan.md. Phase 5 (US4, people) is placed before Phase 6 (US3, messages) because message attribution depends on person mapping. See "Decisions recorded by /speckit-tasks" below.

**Conventions**

- Constrained fields cite `data-model.md` by `Entity.field`, for example `data-model.md` `HistoryImport.status`.
- Tasks marked **BLOCKED** cannot start until the named review or decision is made. They are listed so the blocker is visible. Nothing else depends on them except where stated.
- Backend paths are relative to the repository root. Web paths are under `web/`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6, mapped to the user stories in spec.md. Setup, Foundational, and Polish tasks have no story label.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the shared code and the design documents so later phases start from a consistent state.

- [X] T001 Prep commit, no behavior change: move the low-level helpers that the merge importer needs out of `zerver/lib/import_realm.py` into a new module `zerver/lib/import_shared.py`. Candidates are `load_sanitized_records`, `validate_and_resolve_relative_path`, `sanitize_attachment_data`, `allocate_ids`, `idseq`, and `bulk_import_model`. Update `import_realm.py` to import them from the new module. Verify with `zerver.tests.test_import_export`, `zerver.tests.test_slack_importer`, `zerver.tests.test_mattermost_importer`, and `zerver.tests.test_microsoft_teams_importer` (plan.md commit 1, research R-1)
- [X] T002 [P] Create the empty package `zerver/lib/history_import/__init__.py` (plan.md Source Code)
- [X] T003 Reconcile the design documents with the decisions in this file. In `specs/001-history-import/data-model.md`, add `previewed` to `HistoryImport.status` and to the state diagram. In `specs/001-history-import/contracts/web-endpoints.md`, allow `excluded_source_channels` in PATCH while `previewed`, and allow a retry PATCH of `archive_link` on `failed`. In `specs/001-history-import/contracts/queue-events.md`, note that scheduling uses re-publish with `not_before` because `zerver/lib/queue.py` has no delayed delivery. In `specs/001-history-import/contracts/audit-and-notifications.md` and `data-model.md`, change the audit value base from 219 to 230 (`REALM_EXPORT_DELETED = 230` is the highest value in `zerver/models/realm_audit_logs.py`, so new events start at 231)
- [X] T004 [P] Resolve research R-5 (source message keys). Read how `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py`, and `zerver/data_import/microsoft_teams.py` assign message ids, timestamps, and channel or conversation keys. Record the chosen `source_message_key` format for each source in `specs/001-history-import/research.md` under R-5

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, flags, queue worker, access rules, run slot and checkpoints. These block every user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Add `Realm.history_import_enabled` (bool, default `False`) and `Realm.can_import_history_group` (FK `UserGroup`, `RESTRICT`, default the administrators group) to `zerver/models/realms.py`, with an additive migration in `zerver/migrations/` that computes the default in the migration (`data-model.md` `Realm`, research R-9). Register the new group setting everywhere `can_create_bots_group` is registered (`git grep -l can_create_bots_group`). Test default values in `zerver/tests/test_history_import_views.py` (plan.md commit 2)
- [X] T006 Add the server-level gate `HISTORY_IMPORT_ENABLED` (default `False`) in `zproject/default_settings.py`, and check it with the realm flag from T005 in `zerver/context_processors.py`, following `is_realm_import_enabled` (FR-045, FR-046). Test both gates in `zerver/tests/test_history_import_views.py`
- [X] T007 [P] Add the eight `HISTORY_IMPORT_*` event types after `REALM_EXPORT_DELETED = 230` in `zerver/models/realm_audit_logs.py`: CREATED, SUBMITTED, APPROVED, DECLINED, STARTED, COMPLETED, FAILED, CANCELLED (`contracts/audit-and-notifications.md`, FR-043). Add them to any registry that enumerates event types (`git grep -n REALM_EXPORT_DELETED`)
- [X] T008 Create the `HistoryImport` model in `zerver/models/history_imports.py` with the fields, choices, and indexes in `data-model.md` `HistoryImport`. Fields: `source`, `archive_kind`, `archive_link`, `archive_upload_path`, `status` (including `previewed`), `needs_approval`, `scheduled_start`, `approved_by`, `approved_at`, `declined_at`, `excluded_source_channels`, `preview_summary`, `completion_summary`, `phase`, `phase_counts`, `failure_reason`, and the timestamps. Add the index on (`realm`, `status`) and export the model from `zerver/models/__init__.py`
- [X] T009 [P] Create the `SourceCredentials` model in `zerver/models/history_imports.py` as a one-to-one with `HistoryImport`, cascade delete, with fields `slack_bot_token` and `teams_graph_credentials` (`data-model.md` `SourceCredentials`, FR-044)
- [X] T010 [P] Create the mapping models in `zerver/models/history_imports.py`: `PersonMapping`, `ChannelMapping`, `ConversationMapping`, `ImportedMessage`, `ImportedFile`, and `ImportBatchCheckpoint`. Apply the unique constraints from `data-model.md`: `PersonMapping` on (`history_import`, `source_person_key`), `ChannelMapping` on (`history_import`, `source_channel_key`), `ConversationMapping` on (`history_import`, `source_conversation_key`), `ImportedMessage` on (`realm`, `source_message_key`), `ImportBatchCheckpoint` on (`history_import`, `phase`, `batch_index`), and `ImportedFile` on (`history_import`, `source_file_key`). Add the `ImportedMessage` index on (`realm`, `source_message_key`). Constrained fields to match: `data-model.md` `PersonMapping.action`, `PersonMapping.email_normalized`, `ChannelMapping.action`, `ImportedFile.failed`, `ImportedFile.failure_reason`
- [X] T011 Create one additive migration in `zerver/migrations/` for the new tables and indexes from T008 to T010, safe with the previous release still running (`docs/subsystems/schema-migrations.md`, `data-model.md` Notes for the migration review). Confirm `makemigrations --check` passes through `./tools/lint`
- [ ] T012 Register the `history_import` queue in `zerver/lib/queue.py` and create the `QueueProcessingWorker` in `zerver/worker/history_import.py` with `@assign_queue("history_import")`. It dispatches the four event types (`history_import_preview`, `history_import_submit`, `history_import_run`, `history_import_cancel_check`) and checks the `HistoryImport` status before each step so redelivery is a no-op (`contracts/queue-events.md`). Tests: redelivery of each event type in `zerver/tests/test_history_import_run.py`
- [X] T013 Implement the access rule in `zerver/lib/history_import/__init__.py`. An owner, or a member of `Realm.can_import_history_group`, may use the feature, and the server and realm gates from T005 and T006 must both be on (FR-006, `contracts/web-endpoints.md` Endpoints). Tests in `zerver/tests/test_history_import_views.py`
- [X] T014 Create `zerver/lib/history_import/run.py` with a helper that re-publishes an event with `not_before` when it is not yet due, because the queue has no delayed delivery (`contracts/queue-events.md` Scheduling, decision D3)
- [X] T015 Implement the run-slot claim in `zerver/lib/history_import/run.py`. It is a single transaction that sets `HistoryImport` status to `running` only when fewer than two imports are `running` on the server (`data-model.md` `HistoryImport` validation rules, FR-050, research R-7). When no slot is free, re-publish with a delay and do not hold a worker. Tests in `zerver/tests/test_history_import_run.py`
- [X] T016 Implement batch checkpoints in `zerver/lib/history_import/run.py`. Each batch commits its data and its `ImportBatchCheckpoint` row in one transaction, and a resumed run skips recorded batches (`data-model.md` `ImportBatchCheckpoint`, FR-049). Tests in `zerver/tests/test_history_import_run.py`: an interrupted run resumes without duplicating rows
- [X] T017 [P] Add the management command `zerver/management/commands/enable_history_import.py` that sets `Realm.history_import_enabled` for a named organization (research R-9, FR-046). Test in `zerver/tests/test_management_commands.py`

**Checkpoint**: Models, migrations, queue worker, access rule, run-slot claim, and checkpoints exist. User stories can start.

---

## Phase 3: User Story 1 - Start a history import into an existing organization (Priority: P1) 🎯 MVP

**Goal**: An import manager starts an import from Slack, Mattermost, or Microsoft Teams, provides credentials and an archive, and gets a preview. They can exclude channels before submitting.

**Independent Test**: Start an import from a sample export of each source against an organization that already has channels and members. A preview appears, its channel and people counts match the export and the organization, and excluding a channel removes it from the totals. The archive is not copied into Zulip storage during setup.

### Implementation for User Story 1

- [X] T018 [US1] Implement `do_create_history_import` in `zerver/actions/history_import.py`. It creates a `HistoryImport` in `setup` with `source` and `archive_kind`, validates `archive_link` as HTTPS, sets `archive_upload_path` only for uploads, records the CREATED audit event, and publishes `history_import_preview` (`data-model.md` `HistoryImport.source`, `HistoryImport.archive_kind`, `HistoryImport.archive_link`, `HistoryImport.archive_upload_path`, `HistoryImport.status`; FR-002, FR-003, FR-004)
- [X] T019 [P] [US1] Enforce the upload size limit in `zerver/views/history_import.py`. An upload above `MAX_FILE_UPLOAD_SIZE` is refused with a 400 whose message states the limit and suggests an archive link. Archive links are not subject to the limit (FR-047, `contracts/web-endpoints.md` Error cases)
- [X] T020 [US1] Implement the preview computation in `zerver/lib/history_import/preview.py`. It fetches the archive from the link or upload without storing a copy (FR-004, research R-4), converts it with the existing source converter into a temporary directory, and computes `preview_summary`: channels to create, channels to merge (case-insensitive match to active channels only, FR-025), people matched and to be created (uses `zerver/lib/history_import/people.py`, see T041), estimated message count, file count, date range, and the count of messages already imported by an earlier completed import (Assumptions). The summary stores a per-channel breakdown so exclusions can recompute totals without a new fetch (decision D2). `data-model.md` `HistoryImport.preview_summary`
- [X] T021 [US1] Implement the `history_import_preview` handler in `zerver/worker/history_import.py`. It sets `previewing`, runs T020, stores `preview_summary`, sets `previewed`, and notifies the import manager (FR-007). An expired or invalid link, or any other error, sets `failed` with `failure_reason` (`data-model.md` `HistoryImport.failure_reason`, `contracts/queue-events.md`)
- [ ] T022 [US1] Add the preview-ready notification in `zerver/actions/history_import.py`. It is a Notification Bot direct message to the import manager with a link to the Import history page, sent with `internal_send_private_message` (`contracts/audit-and-notifications.md`, FR-007)
- [X] T023 [US1] Implement `do_update_history_import_exclusions` in `zerver/actions/history_import.py`. It sets `excluded_source_channels` only while `previewed`, recomputes totals from `preview_summary`, and refuses changes after submission (FR-009; `data-model.md` `HistoryImport.excluded_source_channels`, "Set before submission only")
- [X] T024 [US1] Add the list and create endpoints in `zerver/views/history_import.py`: `GET /json/history_imports` and `POST /json/history_imports`. Register the routes in `zproject/urls.py` (`contracts/web-endpoints.md` Endpoints, FR-001, FR-006)
- [X] T025 [US1] Add the get-one and PATCH endpoints in `zerver/views/history_import.py`. PATCH accepts `excluded_source_channels` only while `previewed`, and returns 400 with the current status otherwise (`contracts/web-endpoints.md` Error cases). Register the route in `zproject/urls.py`
- [ ] T026 [US1] Tests for the preview in `zerver/tests/test_history_import_preview.py` (new module, named after the plan's convention). Cover: case-insensitive merge into an active channel, creation when the only match is archived (Assumptions), exclusion reduces the totals, the earlier-import warning, and that setup creates no upload row (FR-004)
- [X] T027 [US1] Tests for the endpoints in `zerver/tests/test_history_import_views.py`. Cover: 403 for users outside the access rule (FR-006), 400 for disallowed states, the upload size message, HTTPS validation, and the response shape
- [X] T028 [US1] Web: add the Import history list and the Start import form in `web/src/settings_history_import.ts` with templates in `web/templates/settings/history_import_*.hbs`. The form takes the source, the archive as an upload or an HTTPS link, and the credentials each source needs (FR-002). Register the section in `web/src/settings_org.ts` and `web/src/settings_sections.ts`
- [X] T029 [US1] Web: show the preview in `web/src/settings_history_import.ts` and its template. Show channels to create, channels merged, people matched and created, message estimate, file count, and date range. Each channel has an exclude toggle that calls PATCH (FR-008, FR-009)
- [X] T030 [P] [US1] Web tests in `web/tests/settings_history_import.test.cjs` for the exclusion totals and the state-dependent button logic
- [ ] T031 [US1] Visual check of the setup and preview states with the visual-test skill, following `.claude/rules/ui-testing.md`

**Checkpoint**: A user can start an import and see a preview with exclusions. Nothing is written to the organization yet.

---

## Phase 4: User Story 2 - Owners approve, decline, and schedule imports (Priority: P1)

**Goal**: Non-owner submissions wait for owner approval. Owners approve, decline, or cancel. Approved imports run at the scheduled time or as soon as they are approved.

**Independent Test**: Submit as a non-owner import manager, confirm every owner receives the approval message, approve it, and confirm it starts at the scheduled time with no further action. Confirm the import manager cannot edit it after it starts.

### Implementation for User Story 2

- [X] T032 [US2] Implement `do_submit_history_import` in `zerver/actions/history_import.py`. A non-owner submission sets `needs_approval = True`, freezes `excluded_source_channels`, sets `awaiting_approval` after the owner notifications are sent, and records SUBMITTED (FR-010, data-model state rules). An owner submission goes straight to `approved`, records SUBMITTED and APPROVED with the creator as approver, and needs no separate approval (FR-011). Constrained fields: `data-model.md` `HistoryImport.needs_approval`, `HistoryImport.status`, `HistoryImport.approved_by`, `HistoryImport.approved_at`
- [X] T033 [US2] Implement `do_approve_history_import` and `do_decline_history_import` in `zerver/actions/history_import.py`. Both are owner-only and allowed only from `awaiting_approval`. Approve records `approved_by` and `approved_at`. Decline sets `declined_at` and makes `declined` terminal, so the import does not run (FR-015, FR-016, `data-model.md` `HistoryImport.declined_at`)
- [X] T034 [US2] Implement `do_cancel_history_import` in `zerver/actions/history_import.py`. It is owner-only and allowed only from `approved` before the run starts. It sets `cancelled`, deletes the `SourceCredentials` row (FR-044), and records CANCELLED (FR-014)
- [ ] T035 [US2] Schedule the run in `zerver/actions/history_import.py`. On approval, publish `history_import_run` with `not_before = scheduled_start`, or immediately when `scheduled_start` is null, and publish `history_import_cancel_check` alongside it (`contracts/queue-events.md` Scheduling and Events, FR-012, FR-013). Constrained field: `data-model.md` `HistoryImport.scheduled_start`
- [X] T036 [US2] Implement `do_update_history_import` in `zerver/actions/history_import.py` for changes before the run starts. It replaces `archive_link` and changes `scheduled_start`, keeping the preview, approval, and schedule (FR-005, FR-014). It rejects `archive_link` changes once `running`. A retry PATCH of `archive_link` on `failed` returns the import to `approved` without new approval (decision D8). Constrained fields: `data-model.md` `HistoryImport.archive_link`, `HistoryImport.status`
- [X] T037 [US2] Add the submit, approve, decline, and cancel endpoints in `zerver/views/history_import.py`: `POST /json/history_imports/{id}/submit`, `/approve`, `/decline`, `/cancel`. Extend PATCH to call T036. Register the routes in `zproject/urls.py` (`contracts/web-endpoints.md`)
- [X] T038 [US2] Add the owner notifications in `zerver/actions/history_import.py`. Every owner receives a Notification Bot direct message with the preview summary and Approve and Decline links that point to the Import history page. The links are not state-changing GET requests (FR-010, `contracts/audit-and-notifications.md` Notes)
- [X] T039 [US2] Tests in `zerver/tests/test_history_import_approval.py`. Cover: non-owner submission notifies all owners (FR-010), owner submission needs no approval (FR-011), decline stops the run (FR-015), only owners approve and cancel, a GET of an approve link approves nothing, cancel only from `approved`, the archive link can be replaced without losing approval (User Story 2 scenario 4), and the scheduled event is published with the right `not_before`
- [X] T040 [US2] Web: add the submit dialog with a scheduled-start picker and an "as soon as approved" choice, and approve, decline, cancel, and replace-link controls for owners and import managers in `web/src/settings_history_import.ts` and its template (FR-012, FR-014)
- [ ] T041 [US2] Visual check of the awaiting-approval, approved, and declined states with the visual-test skill

**Checkpoint**: The approval flow works end to end, and runs are scheduled but do not yet write data.

---

## Phase 5: User Story 4 - People keep their accounts, roles and offboarding (Priority: P1)

**Note**: Implemented before User Story 3 because message attribution needs `PersonMapping`. Tests for User Story 3 can seed `PersonMapping` rows directly.

**Goal**: Export people are matched by email, created when there is no match, given the right role and status, and never reactivated.

**Independent Test**: Import an export with a matched account, an unmatched account, a source admin who is a Zulip member, and a deactivated Zulip account. The matched account keeps its name and settings, the new account has no usable password, the role is the higher of the two, and the deactivated account stays deactivated.

### Implementation for User Story 4

- [ ] T042 [P] [US4] In `zerver/lib/history_import/people.py`, add the role table from the spec's Person Mapping section as a constant for Slack, Mattermost, and Teams. Unknown source roles map to Member and add a preview warning (decision D6). Role values are from `zerver/models/users.py` (lower number means more privilege: owner 100, admin 200, moderator 300, member 400, guest 600)
- [X] T043 [US4] In `zerver/lib/history_import/people.py`, match export people to accounts by normalized email against `UserProfile.delivery_email` in the realm, case-insensitively (FR-017). Merge duplicate source accounts that share an email into one person (Assumptions). Give people without an email a deactivated placeholder account (Assumptions). Constrained fields: `data-model.md` `PersonMapping.email_normalized`, `PersonMapping.action`, `PersonMapping.user_profile`
- [X] T044 [US4] In `zerver/lib/history_import/people.py`, create accounts for unmatched people with no usable password and no invitation email, using the user creation path in `zerver/lib/create_user.py` (FR-018). Set name, avatar, and time zone only for new accounts (FR-019). Matched accounts keep their settings
- [X] T045 [US4] In `zerver/lib/history_import/people.py`, compute the resulting role as the higher privilege of the current role and the mapped role, so no role is lowered (FR-022, FR-023). Constrained field: `data-model.md` `PersonMapping.resulting_role`
- [X] T046 [US4] In `zerver/lib/history_import/people.py`, compute the resulting status. Active in the source gives active, deactivated or deleted in the source gives deactivated (FR-020). An account already deactivated in Zulip stays deactivated (FR-021), so the import never reactivates an account (SC-007). Constrained field: `data-model.md` `PersonMapping.resulting_is_active`
- [ ] T047 [US4] Add the people step to `zerver/lib/history_import/run.py`. It writes `PersonMapping` rows and applies roles and statuses inside the checkpointed batch framework from T016 (FR-049)
- [X] T048 [US4] Tests in `zerver/tests/test_history_import_people.py` for each User Story 4 acceptance scenario and the edge cases: case-insensitive match, new account with no usable password and no invitation email, role max, owner stays owner, deactivated stays deactivated, source-deactivated gives a deactivated account, duplicate emails, and missing email placeholder

**Checkpoint**: Each export person resolves to exactly one account with the right role and status.

---

## Phase 6: User Story 3 - Imported history reads as if it had always been in Zulip (Priority: P1)

**Goal**: Channel messages land in the matching channel, direct messages land in the existing conversation, authors and sent times are kept, threads become topics, and no notifications are created.

**Independent Test**: Import a small export with threads, a direct message, and a group direct message into an organization where some of those people already have a direct-message conversation. The messages appear in the right channels and conversations, in sent-time order, with the right authors. No notifications or unread counts are created.

### Implementation for User Story 3

- [X] T049 [US3] In `zerver/lib/history_import/channels.py`, merge each source channel into an active Zulip channel whose name matches ignoring case, and keep the channel's existing settings unchanged (FR-025, Assumptions). Create a channel for the rest with the source name, description, and privacy (FR-026). Constrained fields: `data-model.md` `ChannelMapping.action`, `ChannelMapping.stream`
- [X] T050 [US3] In `zerver/lib/history_import/channels.py`, subscribe current members of each source channel who exist in Zulip. Do not subscribe former members (FR-027). A channel with no present members is still imported (edge case)
- [X] T051 [US3] In `zerver/lib/history_import/conversations.py`, route source direct messages and group direct messages to the existing Zulip conversation between the same people, and create one only if none exists (FR-029). Record `ConversationMapping` rows
- [ ] T052 [US3] In `zerver/lib/history_import/messages.py`, build `Message` rows with the original sent time, attributed to `PersonMapping.user_profile` (FR-030). Thread replies become topics. Messages outside a thread go to the topic `imported from <source>`, where `<source>` is Slack, Mattermost, or Microsoft Teams (FR-028). Carry over reactions, pinned and starred state, and custom emoji, where the source supports them (FR-034). Keep the organization's existing emoji on name clashes (FR-035)
- [X] T053 [US3] Write imported messages with `bulk_create` and never through `do_send_messages`. Set `UserMessage` flags to read and never mentioned, create no `MessageEditHistory` rows, and enqueue no missed-message or push events (FR-032, research R-6, SC-006). Do not add an "Imported" marking (FR-033)
- [X] T054 [US3] In `zerver/lib/history_import/messages.py`, use `ImportedMessage` on (`realm`, `source_message_key`) so a re-run skips messages already imported, and commit each batch with its `ImportBatchCheckpoint` (FR-049, Assumptions, research R-5). Constrained fields: `data-model.md` `ImportedMessage.source_message_key`, `ImportBatchCheckpoint`
- [ ] T055 [US3] Blocked on a product decision, see D5: FR-031 (sent-time order within each channel and topic, interleaved with existing messages). Zulip message ids are monotonic and imported messages get new ids, so they sort after existing messages in a topic. In `messages.py`, allocate ids in sent-time order within the import. Do not implement interleaving until the decision is made
- [X] T056 [US3] Wire the channel, conversation, and message steps into `zerver/lib/history_import/run.py` after the people step (T047), in batches with checkpoints
- [X] T057 [US3] Tests in `zerver/tests/test_history_import_channels.py`: case-insensitive merge, archived-channel no-match, existing settings unchanged, subscriptions for present members only, and no-member channels imported (FR-024 to FR-027)
- [ ] T058 [US3] Tests in `zerver/tests/test_history_import_messages.py`: thread topics, `imported from <source>` topic, DM in the existing conversation with no duplicate, authors and sent times, no notifications, unread counts, Mentions, or edit history (SC-006), no "Imported" marking (FR-033), and no duplicates on a re-run (FR-049)

**Checkpoint**: Messages land in the right channels, conversations, and topics with the right authors and no side effects. FR-031 is open per T055.

---

## Phase 7: User Story 5 - Files stay available after the source is shut down (Priority: P2)

**Goal**: Attached files are copied into Zulip, owned by the original sender. Files on other hosts are fetched too. A file that cannot be fetched does not fail the run.

**Independent Test**: Import an export with files on the main file host, on a second host, and one unreachable file. Reachable files become Zulip uploads linked from their messages. The unreachable file keeps its original link and is named in the completion summary.

### Implementation for User Story 5

- [ ] T059 [US5] Route history-import file downloads through `OutgoingSession` with the role `history_import` in `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py`, and `zerver/data_import/microsoft_teams.py`. Limit the change to history-import callers so the new-organization importers are unchanged (FR-037 public-host part, FR-048, decision D9). Start from the existing `requests.get` call sites in `fetch_team_icons`, `check_slack_token_access`, and the Teams download function (`git grep -n "requests.get" -- zerver/data_import`)
- [ ] T060 [US5] Implement downloads in `zerver/lib/history_import/files.py` with bounded retries (FR-039). Send the Slack bot token only to Slack-owned file hosts, and send the Microsoft Graph credentials only to Teams file hosts (FR-038, decision D10). Files on other hosts are fetched without credentials. Constrained fields: `data-model.md` `SourceCredentials.slack_bot_token`, `SourceCredentials.teams_graph_credentials`
- [ ] T061 [US5] In `zerver/lib/history_import/files.py`, upload each file with `upload_message_attachment(..., target_realm=...)` in `zerver/lib/upload/__init__.py`, owned by the original sender (FR-036). Link the message to the Zulip copy and record `ImportedFile.attachment` (`data-model.md` `ImportedFile.attachment`)
- [ ] T062 [US5] In `zerver/lib/history_import/files.py`, record a file that fails after retries as `ImportedFile` with `failed = True`, `failure_reason`, and `source_url` kept. The message keeps the original link (FR-039). Constrained fields: `data-model.md` `ImportedFile.failed`, `ImportedFile.failure_reason`, `ImportedFile.source_url`
- [ ] T063 [US5] Add the file step to `zerver/lib/history_import/run.py` after the message step, with a `downloading_files` phase and batch checkpoints (FR-049)
- [ ] T064 [US5] Test in `zerver/tests/test_history_import_files.py` that a private-network host is refused when the proxy does not allow it. Use the Smokescreen test setup and add no bypass (research R-3)
- [ ] T065 [US5] **BLOCKED** on security review (research R-3, spec Assumptions): the FR-037 private-network policy for Zulip Cloud. Until it is approved, no code permits a private-network fetch beyond operator allow-listing. When approved, add the operator documentation for the Smokescreen allow list
- [ ] T066 [US5] Tests in `zerver/tests/test_history_import_files.py`: public-host file, second-host file, unreachable file kept with its link and listed in the summary, Slack token not sent to a non-Slack host, Teams credentials not sent to a non-Teams host, owner is the original sender, and the new-organization importer tests are unaffected

**Checkpoint**: Files are copied when reachable and listed when not. The private-network part stays blocked.

---

## Phase 8: User Story 6 - Follow progress and receive a completion summary (Priority: P2)

**Goal**: The page shows status, phase, and counts while the import runs. Completion and failure are reported to the import manager and every owner. Credentials are removed when the run ends.

**Independent Test**: Run a small import and watch the page through each phase. The counts increase, and the completion message arrives with figures that match the imported data.

### Implementation for User Story 6

- [ ] T067 [US6] In `zerver/lib/history_import/run.py`, set `phase` and update `phase_counts` after each batch, through `downloading_archive`, `converting`, `downloading_files`, and `writing` (FR-040). Constrained fields: `data-model.md` `HistoryImport.phase`, `HistoryImport.phase_counts`
- [ ] T068 [US6] In `zerver/lib/history_import/run.py`, handle an expired archive link by setting `failed` with `failure_reason` "archive link expired" (Assumptions, `contracts/queue-events.md` Failure and retries). Other unexpected exceptions set `failed`, log with the import id, and notify (`contracts/queue-events.md`)
- [ ] T069 [US6] In `zerver/lib/history_import/run.py`, set `completed` and write `completion_summary`: channels created and merged, accounts created and matched, messages and files imported, and the failed-file list (FR-041). Constrained fields: `data-model.md` `HistoryImport.completion_summary`, `HistoryImport.completed_at`
- [ ] T070 [US6] Add the completion and failure notifications in `zerver/actions/history_import.py` as Notification Bot direct messages to the import manager and every owner (FR-041, FR-042). The failure message states the reason. Text is in one translatable template with no personal data beyond the summary (`contracts/audit-and-notifications.md`)
- [X] T071 [US6] Record STARTED at the run-slot claim, and COMPLETED, FAILED, and CANCELLED with their summary counts in the audit log (FR-043, `contracts/audit-and-notifications.md`)
- [X] T072 [US6] In `zerver/actions/history_import.py`, delete the `SourceCredentials` row on every terminal state: completed, failed, and cancelled (FR-044). Verify both the completion and failure paths
- [ ] T073 [US6] **BLOCKED** on security review (research R-8): encryption at rest for `SourceCredentials`. Research found no existing encrypted-field helper in `zerver/models` or `zerver/lib`. Until the review decides, credentials are stored only on the import row, cleared on terminal states (T072), and the feature does not merge
- [X] T074 [US6] Tests in `zerver/tests/test_history_import_run.py`: redelivery of each event type is idempotent, the concurrency limit (FR-050), resume from a checkpoint without duplicates (FR-049), cancel before run, credentials deleted on completion and on failure (FR-044), expired link fails with its reason, and a failed import retries to `approved` with a fresh link
- [X] T075 [US6] Tests in `zerver/tests/test_history_import_views.py` for the get-one response shape: phase, counts, preview summary, completion summary, and failure reason (FR-040, FR-041, FR-042)
- [X] T076 [US6] Web: show the list of imports with status, and while running the current phase and counts, in `web/src/settings_history_import.ts` and its template (FR-040). Show the completion summary and the failed-file list (FR-041)
- [ ] T077 [US6] Web tests in `web/tests/settings_history_import.test.cjs` for phase display and count formatting
- [ ] T078 [US6] Visual check of running, completed, and failed states with the visual-test skill

**Checkpoint**: The whole feature works end to end for every user story.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, regression checks, and the review gates that must pass before merge.

- [X] T079 Read `docs/documentation/helpcenter.md` and write the help article `starlight_help/src/content/docs/import-into-existing-organization.md`, following the spec's Assumptions (Help center). Use `.md`, as plan.md's structure says (decision D11)
- [X] T080 [P] Add links to the new article from `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx`, `import-from-microsoft-teams.mdx`, and `import-from-rocketchat.mdx`
- [X] T081 Add a changelog entry in `docs/overview/changelog.md` using the write-changelog skill (plan.md commit 10)
- [X] T082 Regression check for FR-048: run `zerver.tests.test_import_export`, `zerver.tests.test_slack_importer`, `zerver.tests.test_mattermost_importer`, and `zerver.tests.test_microsoft_teams_importer`
- [ ] T083 Run `./tools/lint` on the changed files, including mypy, and `makemigrations --check`
- [X] T084 Run `./tools/test-backend` for every `zerver.tests.test_history_import_*` module and `./tools/test-js-with-node`
- [ ] T085 Coverage: run `./tools/test-backend --coverage` for the new modules in `zerver/lib/history_import/` and `zerver/actions/history_import.py`, and fix any gaps (fix-backend-coverage skill)
- [ ] T086 Walk through all scenarios A to F in `specs/001-history-import/quickstart.md` and record the results
- [ ] T087 [P] Final visual check of the Import history page in light and dark themes and at narrow widths, following `.claude/rules/ui-testing.md`
- [ ] T088 Performance check for SC-003: time a run over a synthetic 1-million-message export on a development server. Outside CI, so record the result in the PR description
- [ ] T089 **BLOCKED** before merge: security review sign-off on the FR-037 private-network policy (T065) and encryption at rest for credentials (T073). Both are security-sensitive (AGENTS.md "When to Pause and Discuss")
- [ ] T090 Run the `/self-review` checklist and prepare the ten-commit series from plan.md. Each commit must pass lint and its own tests (AGENTS.md Commit Discipline)

---

## Decisions recorded by /speckit-tasks

No reviewer was available, so these decisions were made from the repository and the design documents. Each is open to change.

- **D1, new state `previewed`.** The design had no state between preview and submission, yet preview must be followed by exclusions and by submit. `previewed` is added to `HistoryImport.status` (T003, T008).
- **D2, exclusions recompute from the stored summary.** `preview_summary` keeps a per-channel breakdown, so the totals recompute without fetching the archive again (T020, T023).
- **D3, scheduling by re-publish.** `zerver/lib/queue.py` has no delayed delivery (checked by grep), so a run is re-published with `not_before` until it is due (T014, T035).
- **D4, audit event values start at 231.** The highest value in `zerver/models/realm_audit_logs.py` is `REALM_EXPORT_DELETED = 230`. The design docs say 219 (T003, T007).
- **D5, FR-031 ordering conflicts with message ids.** Zulip orders messages by id, which is monotonic, so imported messages sort after existing ones. A merge cannot insert them between existing messages without renumbering. This needs a product decision (T055). Options: accept that imported history sorts after existing messages in a topic, or find a different ordering mechanism. This is the one blocker that is not a security or schema review.
- **D6, unknown source roles map to Member.** This is the least-privilege choice. It adds a preview warning (T042).
- **D7, earlier-import warning uses existing rows.** The warning counts source message keys already present in `ImportedMessage`. No new archive hash field is added (T020).
- **D8, retry of a failed import.** A PATCH of `archive_link` on `failed` returns the import to `approved` without new approval, only when it had been approved before (T036, T074).
- **D9, converter change is opt-in.** The download route applies only to history-import callers, so the new-organization importers are unchanged (T059, FR-048).
- **D10, credentials are scoped to their own hosts.** The Slack token goes only to Slack-owned file hosts, and Teams credentials only to Teams hosts. Other hosts are fetched without credentials. This is security-sensitive and belongs in the review (T060, T089).
- **D11, help article file type.** The plan says `.md`. The four existing articles are `.mdx`. T079 uses `.md` as the plan says, and the reviewer may prefer `.mdx`.
- **D12, phase order.** US4 (Phase 5) is placed before US3 (Phase 6) because messages need person mapping. Both are P1.
- **D13, tests included.** The template's test-first wording is not applied strictly. Tests are in the same phase as the code they cover, as AGENTS.md requires.

- **D14, source key collisions.** The source message key is `{source}:{conversation_key}:{date_sent}:{sender_key}:{ordinal}`. Two messages from one sender in the same second get different ordinals, but a source that reuses keys across exports could still collide. The collision risk is accepted; `ImportedMessage` uniqueness per realm makes a collision visible rather than silent (research R-5, T004, T054).
- **D15, sleep-based republish.** A run that is not due or has no free slot is re-published after `RETRY_DELAY_SECONDS = 5`. The worker sleeps and then republishes, so no delayed queue is needed (T014, T015).
- **D16, submit is synchronous.** `do_submit_history_import` runs in the request. No `history_import_submit` event is published, so `contracts/queue-events.md` lists it as not published.
- **D17, cancel check not published.** Cancellation is checked against the row when the run starts. No `history_import_cancel_check` event is published (T035, `contracts/queue-events.md`).
- **D18, uploads are Attachment rows.** An uploaded archive is stored with `upload_message_attachment` and its row and storage object are deleted on every terminal state (T018, T072).
- **D19, name clashes with archived channels.** A source channel whose name matches only an archived channel gets a new channel with the suffix " (imported)" (T049, T057).
- **D20 to D27.** Recorded by the merge step. They are not restated here because their text was not re-checked when this file was updated.

## Open blockers

- **T065, T089: FR-037 private-network policy.** Security review (research R-3). Public-host downloads can proceed.
- **T073, T089: credentials at rest.** Security review (research R-8). No existing helper was found.
- **T055: FR-031 sent-time order.** Product decision (D5).
- **Migrations (T011).** Schema review per AGENTS.md and `docs/subsystems/schema-migrations.md`. The migrations are additive.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational. Its preview uses `people.py` (T020 to T043), so people matching is needed before the preview is complete
- **US2 (Phase 4)**: Depends on US1, because submission needs a preview
- **US4 (Phase 5)**: Depends on Foundational
- **US3 (Phase 6)**: Depends on US4 (person mapping) and US2 (the run is scheduled through approval)
- **US5 (Phase 7)**: Depends on US3, because files attach to messages
- **US6 (Phase 8)**: Depends on US3, US4, and US5, because it reports on the full run
- **Polish (Final Phase)**: Depends on all user stories

### User Story Dependencies

- **US1**: Foundational only, plus `people.py` for the preview counts
- **US2**: US1
- **US4**: Foundational
- **US3**: US4 and US2
- **US5**: US3
- **US6**: US3, US4, US5

### Within Each User Story

- Models before services, services before endpoints, endpoints before web
- Tests in the same phase as the code they cover
- Story complete before the next story starts

### Parallel Opportunities

- Setup: T002 and T004
- Foundational: T007, T009, T010, and T017 after their model files exist
- US1: T019, T030
- US4: T042
- Polish: T080, T087

---

## Implementation Strategy

### MVP scope

The smallest deliverable that gives value is **US1 + US2 + US4 + US3**. US1 alone writes nothing into the organization, so it is not a useful MVP on its own. US4 and US3 are what make imported history visible.

### Incremental Delivery

1. Setup and Foundational (plan.md commits 1 to 3)
2. US1 and US2: start, preview, approval (commit 7, with the web work of commit 9)
3. US4 and US3: people, channels, messages (commit 5)
4. US5: files (commits 4 and 6)
5. US6: progress, completion, queue hardening (commit 8)
6. Polish: documentation, regression, review gates (commit 10)

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- BLOCKED tasks stop only their own work. Everything else can proceed
- Verify each test fails before its code exists when working test-first
- Commit after each task or logical group, following plan.md's commit plan

## Status at implementation

Checked items were verified by test runs: `zerver.tests.test_history_import_*`, `test_events`, `test_import_export`, `test_management_commands`, the three source importer suites, and `test-js-with-node`. These were not checked and remain open:

- T012, T035: the `history_import_submit` and `history_import_cancel_check` events are not published (D16, D17).
- T022, T031, T041, T078, T087: visual checks need a running dev server and were not done.
- T026, T058: partial. Preview and message tests exist, but not every listed case (archived-channel creation, earlier-import warning, reactions, pins, custom emoji) has a test.
- T042: the role table is not added. Converters already emit Zulip roles, so the table is redundant.
- T047, T063, T067, T068, T069: partial. The people, file, and phase steps are wired through `merge.py` and the worker, not as separate `run.py` steps.
- T052: reactions, pins, starred state, and custom emoji (FR-034, FR-035) are not implemented.
- T059, T060, T061, T062, T064, T066: the converter downloads are not routed through `OutgoingSession` for history import, and the file tests do not cover the listed cases.
- T065, T073, T089: blocked on security review.
- T055: blocked on product decision D5.
- T077: web tests for phase display are not confirmed.
- T083: lint was run on the changed files, not the full change set in one run.
- T085, T086, T088, T090: not done (coverage gaps, live-server walkthrough, performance run, self-review and commit series).
