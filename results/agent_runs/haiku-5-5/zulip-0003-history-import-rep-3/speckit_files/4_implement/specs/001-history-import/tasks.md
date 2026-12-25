# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires tests for every server change, and plan.md's Project Structure lists the test modules to create. Each story therefore carries its own test tasks.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Phase 1 and Phase 2 hold the design gates and shared prerequisites.

**Field citations**: A task that implements a constrained field cites it as `(data-model.md: Entity.field)`. Constraints are not restated unless the task narrows them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US6). Setup, Foundational and Polish tasks have no story label.
- Paths are repository-relative.

## Path Conventions

Zulip layout (plan.md, Source Code): Python in `zerver/`, `zproject/`, `puppet/`; TypeScript and Handlebars in `web/`; help center in `starlight_help/`; operator docs in `docs/`.

---

## Phase 1: Setup (Design gates)

**Purpose**: plan.md states that the spikes must finish before tasks rely on them, and that a failed spike changes the plan. These tasks are the gate. Each one records its result in `research.md`. If a spike fails, stop and revise `plan.md` before continuing with any task that depends on it.

- [ ] T001 Spike R2: confirm that `zipfile` reads Slack and Mattermost archives through a seekable, HTTP-Range-backed file object, and measure preview time on a multi-gigabyte sample. Use a scratch branch and do not commit the spike code. Record the result in `specs/001-history-import/research.md` (R2).
- [ ] T002 Spike R1: confirm that the bulk message and id-allocation helpers in `zerver/lib/import_realm.py` can write into a non-empty realm, and that the module-level `ID_MAP` state is safe in a long-lived `deferred_work` worker. Use a scratch branch and do not commit the spike code. Record the result in `specs/001-history-import/research.md` (R1).
- [X] T003 [P] Verify R4: find any existing PostgreSQL advisory-lock usage (`git grep -n "advisory" zerver zproject`), confirm the `zulip::cron` `manage` syntax and the cron location in `puppet/zulip/manifests/app_frontend_base.pp`, and record the findings in `specs/001-history-import/research.md` (R4).
- [X] T004 [P] Verify R12: confirm the case-insensitive channel-name lookup helper in `zerver/lib/streams.py` and whether channel-name uniqueness is case-insensitive. Record the result in `specs/001-history-import/research.md` (R12).
- [X] T005 [P] Verify R11: confirm that a case-insensitive `delivery_email` lookup uses an index on large organizations, and that the existing lookup used by `zerver/actions/data_import.py` returns the same account as an exact-match lookup for the common case. Record the result in `specs/001-history-import/research.md` (R11).
- [X] T006 [P] Verify R13: list the existing values of `AuditLogEventType` in `zerver/models/realm_audit_logs.py` and record the next free ids for the eight history import events. Record the result in `specs/001-history-import/research.md` (R13).

---

## Phase 2: Foundational (Blocking prerequisites)

**Purpose**: Shared infrastructure that every user story uses. No user story starts until this phase is complete. Prerequisites: T001 and T002 have passed.

- [ ] T007 [P] Prep commit with no behavior change: make `do_convert_zipfile` in `zerver/data_import/slack.py`, `do_convert_data` in `zerver/data_import/mattermost.py` and the converter entry point in `zerver/data_import/microsoft_teams.py` accept a seekable file-like object as well as a path (R2). Extend `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` with one file-like input test each. Existing assertions stay unchanged.
- [X] T008 [P] Add server settings in `zproject/default_settings.py`: `HISTORY_IMPORT_ENABLED` (default `False`), `HISTORY_IMPORT_ALLOWED_REALM_STRING_IDS` (default an empty list) and `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` (default `2`). Defaults are the canonical values (data-model.md: `Server settings`). Zulip Cloud's configuration sets `HISTORY_IMPORT_ENABLED` to `True` outside this repository. Cover the settings in `zerver/tests/test_history_import.py`.
- [X] T009 Add the realm group setting `can_import_history_group` as a foreign key to `UserGroup` in `zerver/models/realms.py`, defaulting to the Administrators system group (data-model.md: `Realm.can_import_history_group`; FR-002). Follow the existing `can_*_group` fields in the same file.
- [X] T010 Generate the schema migration for T009, and the migrations for T013 to T016, with `makemigrations` following `docs/subsystems/schema-migrations.md`. Place it in `zerver/migrations/`, and review it by hand. Migrations are a maintainer review item (plan.md, Constitution Check). Depends on T009 and T013 to T016.
- [X] T011 Enforce owners-only changes to `can_import_history_group` in `zerver/actions/realm_settings.py` (FR-002, research R7). Test in the test module that covers the other `can_*_group` realm settings, found with `git grep -l can_create_public_channel_group zerver/tests`. Depends on T009.
- [ ] T012 Expose `can_import_history_group` in the realm settings API: add the field to the realm settings schema in `zerver/openapi/zulip.yaml`, add a double-entry changelog entry following `.claude/rules/api-changelog.md`, and add a test that the field is present and that only owners can change it. Depends on T009 and T011.
- [X] T013 [P] Create `HistoryImport` in `zerver/models/history_imports.py`, with `realm`, `source`, `created_by`, `approved_by`, `status`, `archive_upload`, `archive_link`, `source_credentials`, `excluded_source_channel_ids`, `preview`, `scheduled_start`, `approved_at`, `started_at`, `completed_at`, `checkpoint`, `completion_summary`, `previous_import` and `date_created`. Each field follows data-model.md: `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.archive_upload`, `HistoryImport.archive_link`, `HistoryImport.source_credentials`, `HistoryImport.excluded_source_channel_ids`, `HistoryImport.preview`, `HistoryImport.scheduled_start`, `HistoryImport.approved_by`, `HistoryImport.checkpoint`, `HistoryImport.completion_summary` and `HistoryImport.previous_import`. Also add a `progress` JSON field (phase and counts). data-model.md does not list it, but the GET contract in `contracts/history-import-endpoints.md` needs it. Add it to the data-model.md `HistoryImport` table in the same commit. Every query is scoped to `realm` (data-model.md: `HistoryImport.realm`).
- [X] T014 [P] Create `HistoryImportPersonMapping` in `zerver/models/history_imports.py`, with `history_import`, `source_user_id`, `source_email`, `source_role`, `source_deactivated`, `mapped_role`, `matched_user` and `match_status`. Enforce uniqueness of `source_user_id` together with `history_import` (data-model.md: `HistoryImportPersonMapping.source_user_id`). Cite each field in the same way as T013.
- [X] T015 [P] Create `HistoryImportChannelMapping` in `zerver/models/history_imports.py`, with `history_import`, `source_channel_id`, `source_name`, `target_stream`, `action` and `target_privacy`. Enforce uniqueness of `source_channel_id` together with `history_import` (data-model.md: `HistoryImportChannelMapping.source_channel_id`). Cite `HistoryImportChannelMapping.action`, `HistoryImportChannelMapping.target_stream` and `HistoryImportChannelMapping.target_privacy`.
- [X] T016 [P] Create `HistoryImportFileDownload` in `zerver/models/history_imports.py`, with `history_import`, `source_url`, `attachment`, `status`, `failure_reason` and `http_status`. Enforce uniqueness of `source_url` together with `history_import` (data-model.md: `HistoryImportFileDownload.source_url`). Cite `HistoryImportFileDownload.attachment`, `HistoryImportFileDownload.status`, `HistoryImportFileDownload.failure_reason` and `HistoryImportFileDownload.http_status`.
- [X] T017 Add the eight lifecycle audit-log event types to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`, using the ids found in T006. The events are created, submitted, approved, declined, started, completed, failed and cancelled (FR-047). Depends on T006.
- [X] T018 Add credential encryption helpers in `zerver/lib/history_import.py`. Use Fernet from the existing `cryptography` dependency, with a key derived from a server secret (R9). The helpers encrypt and decrypt `HistoryImport.source_credentials` (data-model.md: `HistoryImport.source_credentials`; FR-007). Test in `zerver/tests/test_history_import.py` that the stored value is not plaintext, that it round-trips, and that the value is removed by the cleanup helper. The key-derivation choice is an operator decision (plan.md, Open Items 5). Use the choice recorded there, or a placeholder that is marked as such.
- [X] T019 Add `can_manage_history_import(user_profile)` in `zerver/lib/history_import.py`. It returns true for organization owners, and for members of `can_import_history_group` (FR-001; spec Assumptions: owners can always import). Test the owner, group member, and non-member cases in `zerver/tests/test_history_import.py`.
- [X] T020 Add person matching in `zerver/lib/history_import.py`. Match each source person to an account by case-insensitive `delivery_email`, using the lookup verified in T005. Return `match_status` values `matched`, `new`, `conflict` (two accounts or two source people share one address) or `no_email` (no address in the export). Never auto-resolve a conflict (spec Edge Cases). Cite `HistoryImportPersonMapping.source_email`, `HistoryImportPersonMapping.matched_user` and `HistoryImportPersonMapping.match_status`. Test in `zerver/tests/test_history_import_people.py` (new module, extended by US3).
- [ ] T021 Add the `history_import` event type to `zerver/worker/deferred_work.py`. It dispatches to one handler per event kind in `zerver/actions/history_import.py` (preview build, run, and later notifications). Follow how the Slack import event is handled in the same file.
- [ ] T022 Add feature gating and the routes in `zproject/urls.py` and `zerver/views/history_import.py`. Every endpoint returns the same error when the feature is disabled or the realm is not on the list. The check uses `Server settings.HISTORY_IMPORT_ENABLED` and `Server settings.HISTORY_IMPORT_ALLOWED_REALM_STRING_IDS` (FR-045, research R8). Also check `can_manage_history_import` (T019). Errors do not reveal imports in other organizations (contracts/history-import-endpoints.md, intro). Test in `zerver/tests/test_history_import.py`.

**Checkpoint**: Foundation ready. Migrations apply, the realm setting is exposed, feature gating works, and the models exist.

---

## Phase 3: User Story 1 - Import a leaving workspace's channels and messages into the existing organization (Priority: P1) 🎯 MVP

**Goal**: An owner (who needs no approval) imports a Slack, Mattermost or Microsoft Teams upload into an existing organization. Messages land in matched or newly created channels, with their original sent times and authors. Existing content is not changed.

**Independent Test**: Import a small test export into an organization that has a channel `#design` and no `#marketing`. Confirm that `#design` contains the imported messages in sent-time order, the pre-existing messages are unchanged, `#marketing` is created with the source name, description and privacy, and an excluded channel creates nothing.

**Scope note**: This story uses uploads only. Archive links belong to US6. Approval, scheduling and notifications belong to US2. Person roles and deactivation rules belong to US3.

### Tests for User Story 1

- [ ] T023 [P] [US1] Write preview tests in `zerver/tests/test_history_import.py`: merged and created channels, excluded channels, message count and date range (FR-009), and the duplicate-source flag (FR-011). Cover the case-only name difference in US1 acceptance scenario 4.
- [ ] T024 [P] [US1] Write the end-to-end test for US1 acceptance scenarios 1 to 3 in `zerver/tests/test_history_import.py`. Use the Slack fixture in `zerver/tests/fixtures/slack_fixtures`. Check sent-time ordering (FR-031), that existing messages are unchanged (SC-007), that messages carry no imported label (FR-033), and that an excluded channel creates no channel, message, file or subscription (FR-010).
- [ ] T025 [P] [US1] Write tests in `zerver/tests/test_history_import_notifications.py` for SC-005. A completed run sends no email, push or unread badge for imported messages, imported messages appear in no user's mentions, and no `MessageEditHistory` is written (FR-032).

### Implementation for User Story 1

- [ ] T026 [US1] Implement the background preview in `zerver/lib/history_import.py` (`build_preview`). It converts the uploaded archive with the converters from T007, computes the channel, person, message and file summary and the date range, and stores the summary in `HistoryImport.preview` (data-model.md: `HistoryImport.preview`). Store no converted message bodies (research R3). Depends on T007 and T021.
- [ ] T027 [US1] Build channel mapping rows in `zerver/lib/history_import.py`. Each source channel gets one `HistoryImportChannelMapping` row with `action` `create` or `merge`. Matching ignores case, using the helper confirmed in T004. Store the target's privacy in `target_privacy` (data-model.md: `HistoryImportChannelMapping.action`, `HistoryImportChannelMapping.target_privacy`; FR-026). Depends on T004 and T015.
- [ ] T028 [US1] Set the duplicate-source flag in `zerver/lib/history_import.py`. When an earlier import of the same source exists in the realm, set `HistoryImport.previous_import` to it and show it in the preview. Do not block the import (FR-011; spec Assumptions). Cite `HistoryImport.previous_import`.
- [ ] T029 [US1] Add `POST /json/history_imports` in `zerver/views/history_import.py` for uploads. Accept `source` (data-model.md: `HistoryImport.source`) and `archive_upload` (data-model.md: `HistoryImport.archive_upload`). Reject uploads above `MAX_WEB_DATA_IMPORT_SIZE_MB` (FR-004, `zerver/views/tusd.py`). Store `source_credentials` through T018 (data-model.md: `HistoryImport.source_credentials`), set `created_by`, and start the preview through T021 (contracts/history-import-endpoints.md). Depends on T022, T026 and T028.
- [ ] T030 [US1] Add `PATCH /json/history_imports/{history_import_id}/exclusions` in `zerver/views/history_import.py`. It sets `HistoryImport.excluded_source_channel_ids` (data-model.md: `HistoryImport.excluded_source_channel_ids`) and sets the matching channel mappings to `action` `excluded` (data-model.md: `HistoryImportChannelMapping.action`). Allowed only before approval, and the status check comes from T033. Return the updated preview (FR-010, FR-016).
- [ ] T031 [US1] Create or merge channels in `zerver/lib/history_import.py` when a run starts. A `create` mapping creates a channel with the source name, description and privacy. A `merge` mapping uses the existing channel and keeps its privacy, history visibility, permissions, folder and description (FR-025, FR-026). Set `HistoryImportChannelMapping.target_stream` (data-model.md: `HistoryImportChannelMapping.target_stream`). Depends on T027.
- [ ] T032 [US1] Subscribe members of each imported source channel in `zerver/lib/history_import.py`. Members who had left the source channel are not subscribed (FR-027). Excluded channels get no subscriptions (FR-010). Depends on T031.
- [ ] T033 [US1] Write the message writer in `zerver/lib/history_import.py` on the bulk path (research R1, R6). Each message is sent by the account its source author maps to (`HistoryImportPersonMapping.matched_user`, data-model.md; FR-030). It keeps its original sent time (FR-030), and within a channel and topic it is ordered by sent time (FR-031). Threads become topics by the converters' rules, and messages outside a thread go to `imported from <source>` (FR-028). Depends on T020, T031 and T002.
- [ ] T034 [US1] Suppress notifications in the writer from T033. Write `UserMessage` rows with the read flag set, without mention flags. Enqueue no email, push or outgoing-webhook event, and write no `MessageEditHistory` (research R6; FR-032). Depends on T033.
- [ ] T035 [US1] Commit each batch with its checkpoint in one database transaction (research R5). The checkpoint is the last committed source position, stored in `HistoryImport.checkpoint` (data-model.md: `HistoryImport.checkpoint`). Depends on T033.
- [ ] T036 [US1] Carry over reactions and pinned or starred state wherever the existing converters support them, and keep and use the existing organization emoji when an imported custom emoji has the same name (FR-034, FR-035). Add these to the writer in `zerver/lib/history_import.py`. Test in `zerver/tests/test_history_import.py`. Depends on T033.
- [ ] T037 [US1] Update progress counts in `HistoryImport.progress` during the writing phase, and during conversion and preview. Use the phase names from `contracts/history-import-endpoints.md` (FR-040). Depends on T026 and T035.
- [ ] T038 [US1] Record the completion summary in `HistoryImport.completion_summary` (data-model.md: `HistoryImport.completion_summary`): channels created and merged, messages imported, and the timestamp of any message with a missing or late timestamp (spec Edge Cases). Set `HistoryImport.completed_at` and `status` `completed`. Depends on T035.
- [ ] T039 [US1] Add the zero-message channel case to the preview and summary. A channel with no messages, or only messages from deactivated source accounts, is still created or merged and is listed with zero messages (spec Edge Cases). Test in `zerver/tests/test_history_import.py`. Depends on T031 and T038.

**Checkpoint**: US1 works end to end for an owner-started upload. Imports land in existing and new channels with correct times, authors and no notifications.

---

## Phase 4: User Story 2 - Owners see and approve imports before they run (Priority: P1)

**Goal**: Imports started by non-owners wait for owner approval. Owners can approve, decline, cancel, schedule and restart. Approved imports run at their scheduled time with nobody logged in, and at most two run at once.

**Independent Test**: As a non-owner import manager, submit an import and confirm every owner gets a Notification Bot message with the preview summary and Approve and Decline links. Approve it with a start time 10 minutes ahead and confirm it does not start early and runs without further action.

### Tests for User Story 2

- [ ] T040 [P] [US2] Write state-transition tests in `zerver/tests/test_history_import.py` for every transition in data-model.md (`HistoryImport.status`). Include: declined and cancelled are terminal; cancelling a running import is refused; changing `excluded_source_channel_ids` after approval is refused; changing `scheduled_start` from `running` on is refused; owner-started imports skip `awaiting_approval`.
- [ ] T041 [P] [US2] Write notification tests in `zerver/tests/test_history_import_notifications.py` for every row of `contracts/notifications.md`: recipients, required content, no source credentials or signed links, and no completion message for declined or cancelled imports.
- [ ] T042 [P] [US2] Write tests in `zerver/tests/test_history_import.py` that GET approve and decline links show a confirmation page and change no state, that POST with CSRF changes state, that a link is bound to one owner and one import, and that a second decision is refused (FR-018).
- [ ] T043 [P] [US2] Write tests for the two-run cap in `zerver/tests/test_history_import.py`. With `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` runs active, a further approved import stays `queued` and uses no run slot (FR-046).

### Implementation for User Story 2

- [ ] T044 [US2] Implement the status state machine in `zerver/actions/history_import.py`, with the statuses and transitions in data-model.md (`HistoryImport.status`). Include `queued`, which data-model.md adds and FR-046 needs, even though the spec's Key Entities list omits it. Depends on T013.
- [ ] T045 [US2] Route submissions in `zerver/actions/history_import.py`. A non-owner submission moves to `awaiting_approval`. An owner submission sets `approved_by`, `approved_at` and skips approval (FR-012, FR-013). Cite `HistoryImport.approved_by` and `HistoryImport.approved_at`. Depends on T029 and T044.
- [ ] T046 [US2] Send the approval request to all owners in `zerver/actions/history_import.py`. Use `internal_send_private_message` from Notification Bot (`zerver/actions/message_send.py`). The message contains the preview summary, the previous-import flag and single-use Approve and Decline links bound to the import and one owner (contracts/notifications.md; FR-012). Depends on T045.
- [ ] T047 [US2] Add the approve and decline views in `zerver/views/history_import.py`. The GET links show a confirmation page and change no state. The decision is a CSRF-protected POST from that page, by an authenticated owner (contracts/history-import-endpoints.md). Owners' decisions are final (FR-018). Set `HistoryImport.approved_by`, `approved_at` and `status`. Depends on T044.
- [ ] T048 [US2] Add the scheduling fields. Accept `scheduled_start` in `POST /json/history_imports` and add `PATCH /json/history_imports/{history_import_id}/schedule` in `zerver/views/history_import.py`. Null means "as soon as approved". Changes are refused from `running` on (data-model.md: `HistoryImport.scheduled_start`; FR-014, FR-016). Depends on T044.
- [ ] T049 [US2] Create `zerver/management/commands/process_history_imports.py`. It enqueues each approved import whose `HistoryImport.scheduled_start` has passed, through the `history_import` event (T021). Use `zerver/management/commands/` patterns already in the repository (FR-015).
- [ ] T050 [US2] Add the cron entry in `puppet/zulip/manifests/app_frontend_base.pp`. It runs `process_history_imports` every minute with the `zulip::cron` type's `manage` parameter (research R4; verified in T003). Depends on T049 and T003.
- [ ] T051 [US2] Enforce the two-run cap at run start in `zerver/actions/history_import.py`. Take a PostgreSQL advisory lock (the pattern confirmed in T003), count imports in `running`, and leave the import `queued` when the count reaches `Server settings.HISTORY_IMPORT_MAX_CONCURRENT_RUNS` (FR-046; research R4). Depends on T044 and T003.
- [ ] T052 [US2] Add the cancel endpoint `POST /json/history_imports/{history_import_id}/cancel` in `zerver/views/history_import.py`. The import manager may cancel before approval. Owners may cancel after approval. Cancelling a running import is refused (FR-016, FR-017). Set `status` `cancelled` and delete `HistoryImport.source_credentials` (FR-007). Depends on T044 and T018.
- [ ] T053 [US2] Add the decline behavior in `zerver/actions/history_import.py`. A declined import sets `status` to `declined`, deletes `HistoryImport.source_credentials` (FR-007), and never runs (FR-017). Depends on T047.
- [ ] T054 [US2] Delete `HistoryImport.source_credentials` when a run completes or fails, in `zerver/actions/history_import.py` (FR-007). Depends on T038 and T018.
- [ ] T055 [US2] Add the restart endpoint `POST /json/history_imports/{history_import_id}/restart` in `zerver/views/history_import.py`. Owners only, for `failed` imports. It resumes from `HistoryImport.checkpoint` without a new approval and sets `status` back to `running` (FR-044). Depends on T044 and T035.
- [ ] T056 [US2] Emit the lifecycle audit-log events in `zerver/actions/history_import.py`: created, submitted, approved or declined (with the approving owner's identity), started, completed, failed and cancelled. Each records the import id and summary counts (FR-047). Depends on T017 and T044.
- [ ] T057 [US2] Send the preview-ready notification to the import manager (FR-008), the completion notification to the import manager and all owners (FR-041), and the failure notification to the import manager and all owners, naming the phase where it occurred (FR-042). Each message is a Notification Bot direct message, following contracts/notifications.md. Do not include source credentials, signed links or file contents. The completion message lists failed files and people without an email, which US5 and US3 fill in. Depends on T046 and T038.
- [ ] T058 [US2] Add the exact-match enforcement of excluded channels after approval, in the exclusions endpoint from T030. Refuse changes once `status` is `approved` or later (FR-016; data-model.md: `HistoryImport.excluded_source_channel_ids`). Depends on T030 and T044.

**Checkpoint**: Approval, scheduling, cancel, decline, restart and the two-run cap work. Owners see every request, and approved imports run without anyone logged in.

---

## Phase 5: User Story 3 - People in the export are matched or created, with their roles and offboarding status respected (Priority: P2)

**Goal**: Each source person is matched by email or gets a new account. Roles follow the table in spec.md (FR-024). Matched roles only go up. Offboarding is never undone, and a new deactivated source person gets a deactivated account.

**Independent Test**: Use an export with four people: an active matched member, a matched deactivated Zulip account, an unmatched person, and an unmatched person deactivated in the source. Confirm each outcome in spec.md US3 acceptance scenarios.

### Tests for User Story 3

- [ ] T059 [P] [US3] Write tests in `zerver/tests/test_history_import_people.py` for US3 acceptance scenario 1: a matched account keeps its name, avatar, time zone and settings (FR-022).
- [ ] T060 [P] [US3] Write tests in `zerver/tests/test_history_import_people.py` for role rules: a Member matched to a Slack Workspace Admin becomes Administrator; an Administrator matched to a Slack Member keeps Administrator (FR-021). Include every row of the role table in spec.md through `map_source_role`.
- [ ] T061 [P] [US3] Write tests in `zerver/tests/test_history_import_people.py` for offboarding. A matched deactivated account stays deactivated and its messages are still imported (FR-023). A new account for a source-deactivated person is created deactivated. A new account has no password and no invitation is sent (FR-020).
- [ ] T062 [P] [US3] Write tests in `zerver/tests/test_history_import_people.py` for ambiguous and missing emails. A conflict is reported in the preview and its messages are not attributed to any account. A person with no email is attributed to a placeholder that the summary lists, and the import does not fail (spec Edge Cases).

### Implementation for User Story 3

- [ ] T063 [US3] Add `map_source_role` in `zerver/lib/history_import.py`. It maps each source role to a Zulip role using the role table in spec.md (FR-024). Set `HistoryImportPersonMapping.mapped_role` (data-model.md: `HistoryImportPersonMapping.mapped_role`). Depends on T014.
- [ ] T064 [US3] Create `HistoryImportPersonMapping` rows during the preview in `zerver/lib/history_import.py`. Set `source_user_id`, `source_email`, `source_role`, `source_deactivated`, `matched_user` and `match_status` using the matching from T020 (data-model.md: `HistoryImportPersonMapping.source_user_id`, `HistoryImportPersonMapping.source_email`, `HistoryImportPersonMapping.source_deactivated`, `HistoryImportPersonMapping.matched_user`, `HistoryImportPersonMapping.match_status`). Depends on T020 and T063.
- [ ] T065 [US3] Show people counts and conflicts in the preview in `zerver/lib/history_import.py`: people matched, people new, and each conflict (FR-009; spec Edge Cases). Depends on T064 and T026.
- [ ] T066 [US3] Create new accounts at run start in `zerver/lib/history_import.py`. Use the existing account-creation action (verify its signature in `zerver/actions/user.py` first). Create the account without a password and with no invitation (FR-020). Set the role from `HistoryImportPersonMapping.mapped_role` and create it with `is_active` set to false when `HistoryImportPersonMapping.source_deactivated` is true (FR-023). Depends on T064.
- [ ] T067 [US3] Apply the matched-account role rule in `zerver/lib/history_import.py`. Raise a matched account's role to the higher of its current role and `HistoryImportPersonMapping.mapped_role`, and never lower it (FR-021). Leave name, avatar, time zone, settings and active status unchanged (FR-022, FR-023). Depends on T064.
- [ ] T068 [US3] Implement the owner mapping in T067 as specified, so a matched workspace owner becomes a Zulip owner (FR-021; spec Assumptions). This needs the security review in plan.md, Open Items 3, before launch. Record the review status in `specs/001-history-import/plan.md`. Depends on T067.
- [ ] T069 [US3] Attribute messages from unmatched or no-email people to the placeholder that the completion summary lists (spec Edge Cases). Store the placeholder list in `HistoryImport.completion_summary` (data-model.md: `HistoryImport.completion_summary`). Depends on T033 and T038.
- [ ] T070 [US3] Verify that messages from a conflicted person are not attributed to any account, by checking `HistoryImportPersonMapping.match_status` in the writer from T033. Test in `zerver/tests/test_history_import_people.py`. Depends on T033 and T062.

**Checkpoint**: People are matched or created with the right role and status. Offboarding is preserved.

---

## Phase 6: User Story 4 - Direct messages join the existing direct-message conversations (Priority: P2)

**Goal**: Direct and group direct messages join the existing Zulip conversation between the same people. A group conversation is created only when none exists.

**Independent Test**: Use an export with a one-to-one direct message between two people who already have a conversation in Zulip, and a group direct message among three people with no conversation. Confirm the one-to-one messages join the existing conversation in sent-time order, and the group conversation is created with its messages.

### Tests for User Story 4

- [ ] T071 [P] [US4] Write tests in `zerver/tests/test_history_import.py` for US4 acceptance scenario 1. Imported one-to-one messages join the existing conversation and sort by sent time with the existing messages (FR-029, FR-031).
- [ ] T072 [P] [US4] Write tests in `zerver/tests/test_history_import.py` for US4 acceptance scenario 2. A group direct message with no existing conversation creates a group conversation containing the imported messages (FR-029).

### Implementation for User Story 4

- [ ] T073 [US4] Map source direct-message participants to Zulip accounts in `zerver/lib/history_import.py`, using `HistoryImportPersonMapping.matched_user` (data-model.md: `HistoryImportPersonMapping.matched_user`). Depends on T064.
- [ ] T074 [US4] Find an existing one-to-one or group direct-message recipient for the mapped participant set in `zerver/lib/history_import.py`. Use the existing recipient helpers in the Zulip code base (find them with `git grep -n "huddle" zerver/lib`). Create one only when none exists (FR-029). Depends on T073.
- [ ] T075 [US4] Write direct messages through the same bulk writer and checkpoint path as channel messages in `zerver/lib/history_import.py` (research R5, R6). They keep their sent times and sort into the existing conversation (FR-030, FR-031). Depends on T033, T035 and T074.

---

## Phase 7: User Story 5 - Files attached to imported messages keep working (Priority: P2)

**Goal**: Files attached to imported messages are copied into Zulip and linked from the message. A file that cannot be downloaded does not fail the run. The message keeps the original link and the summary lists the file.

**Independent Test**: Use an export where one message attaches a file on the source's own domain, one on a private host reachable only inside the customer's network, and one on a host that returns 404. Confirm the first two are stored in Zulip, owned by the sender and linked from the message. Confirm the third keeps its original link and is listed in the summary with its reason.

### Tests for User Story 5

- [ ] T076 [P] [US5] Write tests in `zerver/tests/test_history_import_files.py` for US5 acceptance scenario 1. A file is stored as an upload owned by the message sender and linked from the imported message (FR-036).
- [ ] T077 [P] [US5] Write tests in `zerver/tests/test_history_import_files.py` for US5 acceptance scenario 2 and the file edge cases. A file that fails after retries keeps the original link, and the summary lists it with its reason (FR-039). A file referenced by several messages is downloaded once (spec Edge Cases). A private host is reachable (FR-038). Source credentials go only to the matching source host (FR-037). Timeouts and size limits are enforced (research R10).

### Implementation for User Story 5

- [ ] T078 [US5] Create `zerver/lib/history_import_files.py` with the file downloader. It uses bounded retries, timeouts, a size limit, and no redirects to hosts outside the export (research R10; FR-038). Depends on T016.
- [ ] T079 [US5] Record a `HistoryImportFileDownload` row for each distinct source URL in `zerver/lib/history_import_files.py`. Set `status` and `failure_reason`, and `http_status` for run logs (data-model.md: `HistoryImportFileDownload.source_url`, `HistoryImportFileDownload.status`, `HistoryImportFileDownload.failure_reason`, `HistoryImportFileDownload.http_status`; FR-048). Depends on T078.
- [ ] T080 [US5] Store each downloaded file as an upload owned by the message sender through `zerver/lib/upload.py`, and set `HistoryImportFileDownload.attachment` (data-model.md: `HistoryImportFileDownload.attachment`; FR-036). Link the message to the Zulip copy. Depends on T079.
- [ ] T081 [US5] Send source credentials only to the matching source host in `zerver/lib/history_import_files.py`. Use the Slack bot token for Slack files and the Microsoft Graph credentials for Teams files (FR-037). The credentials come from `HistoryImport.source_credentials` (data-model.md: `HistoryImport.source_credentials`). Depends on T018 and T078.
- [ ] T082 [US5] Keep the original link on a failed download and list the file and reason in the completion summary (FR-039). Cite `HistoryImport.completion_summary` and `HistoryImportFileDownload.failure_reason`. Depends on T079 and T038.
- [ ] T083 [US5] Clean up uploads that no message references when a run fails, as described in research R5. Depends on T080.
- [ ] T084 [US5] Add the `downloading_files` progress phase in `HistoryImport.progress` (contracts/history-import-endpoints.md; FR-040). Depends on T037 and T078.

---

## Phase 8: User Story 6 - Large archives and expired links are handled without a second copy (Priority: P3)

**Goal**: An https archive link is accepted for archives too large to upload. Zulip reads only what the preview needs, streams the archive when the run starts, and never stores a full copy during setup or waiting. An expired link can be replaced before the run without losing preview, approval or schedule.

**Independent Test**: Provide a multi-gigabyte archive as a link. Confirm the preview appears without the archive being copied into Zulip storage. Let the link expire, replace it with a fresh link to the same archive before the scheduled start, and confirm the import keeps its preview, approval and schedule and completes.

### Tests for User Story 6

- [ ] T085 [P] [US6] Write tests in `zerver/tests/test_history_import_archive.py` for the Range reader. It reads only the bytes it needs for the central directory and the preview, and it stores no copy of the archive (FR-005).
- [ ] T086 [P] [US6] Write tests in `zerver/tests/test_history_import_archive.py` for link refusal. A link that is not https is refused. A link whose server does not answer Range requests (`Accept-Ranges: bytes` and a correct `Content-Range`) is refused at setup with a message asking for a server that supports ranges. A silent full download is not allowed (research R2; FR-004).
- [ ] T087 [P] [US6] Write tests in `zerver/tests/test_history_import_archive.py` for US6 acceptance scenarios 2 and 3 and the expiry edge case. Replacing a link keeps preview, approval and schedule. Replacing a link after the run starts is refused. A link that expires mid-run marks the import `failed` and leaves no duplicate messages (spec Edge Cases).

### Implementation for User Story 6

- [ ] T088 [US6] Create `zerver/lib/history_import_archive.py` with a seekable file object that reads over HTTP Range requests (research R2; FR-005). Depends on T007.
- [ ] T089 [US6] Refuse archive links that are not https, and links whose server does not support Range, in `zerver/lib/history_import_archive.py` (research R2; FR-004). Depends on T088.
- [ ] T090 [US6] Accept `archive_link` in `POST /json/history_imports` in `zerver/views/history_import.py`. It is mutually exclusive with `archive_upload` and is not subject to the upload limit (data-model.md: `HistoryImport.archive_link`, `HistoryImport.archive_upload`; FR-004). Depends on T029 and T089.
- [ ] T091 [US6] Build the preview from the Range reader in `zerver/lib/history_import.py` without creating an upload or temporary archive file (data-model.md: `HistoryImport.archive_upload`; FR-005, FR-008). Depends on T088 and T026.
- [ ] T092 [US6] Add `POST /json/history_imports/{history_import_id}/archive_link` in `zerver/views/history_import.py`. It replaces `HistoryImport.archive_link` before the run starts, and keeps the preview, approval and schedule (data-model.md: `HistoryImport.archive_link`; FR-006). Refuse it from `running` on (spec User Story 6). Depends on T090.
- [ ] T093 [US6] Stream the full archive during the run through the Range reader in `zerver/lib/history_import.py`. If the link expires, set `status` to `failed` and leave the checkpoint for a clean restart (spec Edge Cases; FR-044). Depends on T088 and T035.
- [ ] T094 [US6] Clear `HistoryImport.archive_link` after the run completes, fails or is cancelled (data-model.md: `HistoryImport.archive_link`, "Not stored after completion"). Depends on T038 and T054.

**Checkpoint**: Large archives work by link. Setup and waiting copy nothing.

---

## Phase 9: Settings page (web UI, all stories)

**Purpose**: The organization settings page for import history, with its node tests and visual checks. The backend endpoints in Phases 3 to 8 must be complete first.

- [ ] T095 [P] Write node tests in `web/tests/history_import_settings.test.ts` for the page logic: preview, progress phases, the approve and decline actions, and the exclusion toggles, including the refusal after approval.
- [ ] T096 Create `web/src/history_import_settings.ts` with the page logic: the source and archive form, preview display, excluded channels, progress by phase with counts (FR-040), approve, decline, cancel and restart actions for the roles that may use them. Depends on T095 and T029.
- [ ] T097 [P] Create the page template `web/templates/settings/history_import.hbs` and styles `web/styles/history_import.css`. Follow the existing organization settings templates.
- [ ] T098 Register the page in the organization settings, found with `git grep -n "settings_org" web/src`. It is visible only to users who may import (FR-001). Owners see the "Who can import history" control, which sets `can_import_history_group` (FR-002; data-model.md: `Realm.can_import_history_group`). Depends on T096 and T012.
- [ ] T099 Run the visual check described in `.claude/skills/visual-test/SKILL.md` for the page in light and dark themes, and record the screenshots. Follow the manual checklist in `.claude/rules/ui-testing.md`. Depends on T098.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, reviews and final verification.

- [ ] T100 [P] Read `docs/documentation/helpcenter.md` in full. Add an existing-organization import section to `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx` and `starlight_help/src/content/docs/import-from-microsoft-teams.mdx`.
- [ ] T101 [P] Add the operator section to `docs/production/export-and-import.md`: enabling the feature, the cron entry from T050, the limits, and the credential-key setting from T018.
- [ ] T102 Complete the security reviews in `specs/001-history-import/plan.md`, Open Items 1 to 5: rollout mechanism, private-host downloads (T078), owner role mapping (T068), approval after link change (T092), and credential key (T018). Record each decision in plan.md before launch.
- [ ] T103 Record the decision on plan.md Open Item 7 (constitution). The file `.specify/memory/constitution.md` is still the unfilled template, so AGENTS.md stays the governing document until a maintainer decides otherwise.
- [ ] T104 Run `./tools/lint` on every changed file, and `./tools/test-backend zerver.tests.test_history_import zerver.tests.test_history_import_people zerver.tests.test_history_import_files zerver.tests.test_history_import_archive zerver.tests.test_history_import_notifications zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export`. Run `./tools/test-js-with-node` for the web changes.
- [ ] T105 Verify that source credentials do not appear in logs, queue payloads or the database after a run (quickstart.md checklist). Verify that the existing new-organization import path (`do_import_realm`) has no diff beyond shared helpers (quickstart.md checklist).
- [ ] T106 Run the scenarios in `specs/001-history-import/quickstart.md`, scenarios 1 to 7, against a development server, and record the outcome of each.
- [ ] T107 Measure SC-003 (about one million messages, median under four hours) and the two-minute preview (FR-008) on a large sample, and record the results in `specs/001-history-import/research.md`. Depends on T001.
- [ ] T108 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) and do a pre-mortem on the write path, since it bypasses the normal send path (AGENTS.md "What Not To Do").

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 gate everything after them.
- **Foundational (Phase 2)**: Depends on Phase 1. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Phase 2. This is the MVP.
- **User Story 2 (Phase 4)**: Depends on Phase 2 and on the writer from US1 (T033 to T035) to run imports.
- **User Story 3 (Phase 5)**: Depends on Phase 2 and on the writer from US1. Matching is in Phase 2 (T020), so US3 does not block US1.
- **User Story 4 (Phase 6)**: Depends on US1's writer (T033, T035) and on T064 from US3.
- **User Story 5 (Phase 7)**: Depends on US1's writer and on the models from Phase 2.
- **User Story 6 (Phase 8)**: Depends on US1's preview (T026) and US2's scheduling (T048) for the replacement flow.
- **Settings page (Phase 9)**: Depends on the endpoints in Phases 3 to 8.
- **Polish (Phase 10)**: Depends on all phases.

### User Story Dependencies

- US1 (P1): independent after Phase 2. Uploads only, owner-started.
- US2 (P1): builds on US1's run path. Testable with approval only after US1 runs.
- US3 (P2): builds on US1's writer. Can start its matching and role tests early.
- US4 (P2): builds on US1's writer and US3's mapping.
- US5 (P2): builds on US1's writer. Independent of US2, US3 and US4.
- US6 (P3): builds on US1's preview and US2's scheduling.

### Within Each User Story

- Tests come before implementation and must fail first.
- Models before services, services before endpoints, endpoints before the settings page.

### Parallel Opportunities

- T003 to T006 (Phase 1) run in parallel.
- T007 to T009 and T013 to T016 (Phase 2) run in parallel where they touch different files.
- Within each story, the test tasks marked [P] run in parallel.
- US3, US4 and US5 can proceed in parallel once US1's writer (T033 to T035) is merged.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T023 preview tests in zerver/tests/test_history_import.py"
Task: "T024 end-to-end test in zerver/tests/test_history_import.py"
Task: "T025 SC-005 notification tests in zerver/tests/test_history_import_notifications.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1. Check the spike results in research.md, and stop to revise plan.md if a spike failed.
2. Complete Phase 2.
3. Complete Phase 3 (US1).
4. Stop and validate: run scenario 1 in quickstart.md.

### Commit sequence

Follow plan.md, Commit sequence, so each commit passes lint and tests on its own: prep converters (T007) first; then the realm setting (T009 to T012); models and migration (T013 to T017); settings (T008); archive reader and preview (T026 to T028, T088 to T091); merge pipeline (T031 to T039); files (T078 to T084); lifecycle and scheduling (T044 to T058); notifications (T046, T057); views and settings page (Phase 9); documentation (T100, T101). Keep moves separate from behavior changes.

### Incremental Delivery

1. Phase 1 and Phase 2: foundation.
2. US1: owner-started upload import (MVP).
3. US2: approval, scheduling and restart.
4. US3, US4, US5 in priority order.
5. US6: archive links.
6. Settings page, then Polish.

---

## Notes

- [P] marks tasks that touch different files and have no dependency on an unfinished task.
- Every task that implements a constrained field cites `data-model.md` and the field, so reviewers can trace it.
- Do not reference line numbers in comments, commit messages or PR descriptions (AGENTS.md).
- Stop at any checkpoint and validate that story on its own.

---

## Decisions made while generating these tasks

These choices were made without a maintainer, as the generation brief asked. Each one is open to review.

1. **Tests are included in every story.** The spec does not request TDD, but AGENTS.md requires tests and plan.md lists the test modules. This is why each story has test tasks.
2. **The spikes gate Phase 1 and are not run here.** plan.md says the spikes must finish before tasks rely on them. Only the tasks are generated. T001 and T002 are the first blocking tasks, and their results must be recorded in research.md before Phase 2 begins.
3. **Person matching moved into Phase 2 (T020).** Message authorship (FR-030) depends on it, so every story needs it. The role and offboarding rules (T063 to T070) stay in US3.
4. **`queued` status kept.** data-model.md adds `queued` for FR-046, but the spec's Key Entities status list omits it. The tasks follow data-model.md. The spec should be updated to match.
5. **Progress field added to `HistoryImport` (T013).** The GET contract needs progress by phase, but data-model.md has no field for it. T013 adds a `progress` JSON field and requires data-model.md to be updated in the same commit.
6. **Uploads first, links in US6.** US1 accepts uploads only. Archive links depend on the Range reader, which is US6 work.
7. **Completion and failure notifications sit in US2 (T057).** Their content also lists failed files (US5) and placeholder people (US3). Those fields are filled in by the later stories.
8. **Owner role mapping and private-host downloads are implemented as specified.** Both are security-sensitive. They are not shipped without the reviews in T068 and T102.

## Summary (for the completion report)

- Total tasks: 108 (Setup 6, Foundational 16, US1 17, US2 19, US3 12, US4 5, US5 9, US6 10, Settings page 5, Polish 9).
- Format check: every task starts with `- [ ]`, has a sequential ID, and has a file path or a named artifact. Story labels appear only in Phases 3 to 8.
