---

description: "Task list for history import into an existing organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md`, the plan's gates and research R15 require them.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task belongs to
- "R1" to "R15" are sections of [research.md](research.md); "G1" to "G4" are gates in [plan.md](plan.md)

## Rules for every task

- **Tests ship with the code.** Test tasks come first in each story so that they can be seen to fail, but each commit contains its own tests and passes alone. Split a task into several commits where that makes review easier; never mix two tasks in one commit.
- **Shared files are never parallel**: `zerver/openapi/zulip.yaml`, `zerver/lib/history_import/apply.py` and `zerver/actions/history_import.py`. `zerver/tests/test_history_import.py` and `zerver/tests/test_message_order.py` are the exception: tasks marked [P] may each add their own test class there, and are rebased when merged.
- **API changes** include `zulip.yaml`, a changelog fragment from `tools/create-api-changelog`, and entries in `zerver/openapi/curl_param_value_generators.py` where the documentation tests need them.
- **Migrations** use the next free number (0819 onwards) and must be safe while the previous release is running.
- **Field constraints** are defined only in [data-model.md](data-model.md). Tasks cite fields as `Model.field`.
- Until the feature is launched, `HISTORY_IMPORT_ENABLED` stays off in production.

---

## Phase 1: Setup

**Purpose**: Settings and scaffolding, plus one independent fix

- [X] T001 [P] Stop logging `event["slack_access_token"]` in `import_slack_data` in `zerver/actions/data_import.py`, with a test in `zerver/tests/test_slack_importer.py` asserting the exact log line. This is an independent bug fix: submit it as its own PR (plan stage 0)
- [X] T002 Add `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_REALM_ALLOWLIST`, `HISTORY_IMPORT_TEAMS_CREDENTIAL_HOSTS` and `HISTORY_IMPORT_PROCESSES` to `zproject/default_settings.py`, with defaults from `contracts/operator-interface.md`. Resolve `None` to `CORPORATE_ENABLED` in `zproject/computed_settings.py`, enable the feature in `zproject/dev_settings.py`, and add commented entries to `zproject/prod_settings_template.py` (FR-005, R13)
- [X] T003 [P] Generate `history_import_encryption_key` in `scripts/setup/generate_secrets.py` for new installs, upgrades and development, and read it in `zproject/computed_settings.py` (R7)
- [X] T004 Add a system check to `zerver/checks.py`, registered beside the existing ones, that rejects a non-empty `HISTORY_IMPORT_TEAMS_CREDENTIAL_HOSTS` when `CORPORATE_ENABLED`. Test both cases in `zerver/tests/test_checks.py` (FR-014; depends on T002)
- [X] T005 [P] Create the package `zerver/lib/history_import/__init__.py`. Add a `history_import` logger in `zproject/computed_settings.py` writing to `/var/log/zulip/history_import.log`, and add that file to `puppet/zulip/templates/logrotate/zulip.template.erb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, access, secrets, outgoing connections, archive validation, state transitions and the daemon

**⚠️ CRITICAL**: No user story can be completed until this phase is done. G2 requires a maintainer security review of T014, T013, T015 and T016 before they merge.

### Data model

- [X] T006 Add `Realm.has_imported_history` and `Realm.first_visible_message_date_sent` to `zerver/models/realms.py` as defined in data-model.md, with a migration in `zerver/migrations/`
- [X] T007 Add `Realm.can_import_history_group` (constraints in data-model.md, `Realm.can_import_history_group`) to `zerver/models/realms.py` with its `GroupPermissionSetting`, following `can_manage_billing_group`, and the three migrations in `zerver/migrations/`. In the same change, accept it in `zerver/views/realm.py` for owners only, and update `zerver/lib/event_types.py`, `zerver/openapi/zulip.yaml`, `zerver/tests/test_home.py`, `zerver/tests/test_events.py` and `zerver/tests/test_realm.py` (FR-001, R14)
- [X] T008 Add `UserProfile.can_import_history()` to `zerver/models/users.py`: true for owners; otherwise requires the group and not being a guest. Test owner, administrator, custom-group member, guest in the group, and administrator outside the group in `zerver/tests/test_history_import.py` (FR-001; depends on T007)
- [X] T009 [P] Add the `HISTORY_IMPORT_*` event types to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`, in a new 1100 block as listed in data-model.md, with the migration the `event_type` choices need, if any (FR-068)
- [X] T010 Create `HistoryImport` in `zerver/models/history_imports.py` and export it from `zerver/models/__init__.py`. Follow data-model.md for the enums, nullability, partial unique constraint and check constraint of these fields:
  - ownership and state: `HistoryImport.realm`, `HistoryImport.import_manager`, `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.status_reason`
  - archive: `HistoryImport.archive_kind`, `HistoryImport.upload_path_id`, `HistoryImport.upload_file_name`, `HistoryImport.link_host`, `HistoryImport.link_expires_at`, `HistoryImport.archive_identity`, `HistoryImport.archive_sample`, `HistoryImport.archive_sha256`, `HistoryImport.source_workspace_id`
  - preview and approval: `HistoryImport.preview_summary`, `HistoryImport.preview_digest`, `HistoryImport.submitted_at`, `HistoryImport.approver`, `HistoryImport.approved_at`, `HistoryImport.approved_digest`, `HistoryImport.scheduled_for`
  - run: `HistoryImport.phase`, `HistoryImport.progress`, `HistoryImport.lease_token`, `HistoryImport.lease_expires_at`, `HistoryImport.completion_summary`
  - dates: `HistoryImport.date_created`, `HistoryImport.last_changed`, `HistoryImport.started_at`, `HistoryImport.finished_at`
- [X] T011 Add the remaining models to `zerver/models/history_imports.py`, with constraints from data-model.md, then create one migration for all six tables in `zerver/migrations/` (depends on T010):
  - `HistoryImportSecret.encrypted_payload`, `HistoryImportSecret.key_id`
  - `HistoryImportPerson.source_user_id`, `HistoryImportPerson.full_name`, `HistoryImportPerson.email`, `HistoryImportPerson.kind`, `HistoryImportPerson.matched_user`, `HistoryImportPerson.resolved_user`, `HistoryImportPerson.current_role`, `HistoryImportPerson.approved_role`, `HistoryImportPerson.active_when_created`, `HistoryImportPerson.outcome_reason`
  - `HistoryImportChannel.source_channel_id`, `HistoryImportChannel.source_name`, `HistoryImportChannel.description`, `HistoryImportChannel.is_private`, `HistoryImportChannel.is_archived`, `HistoryImportChannel.excluded`, `HistoryImportChannel.action`, `HistoryImportChannel.reason`, `HistoryImportChannel.target_stream`, `HistoryImportChannel.result_name`, `HistoryImportChannel.separate_name`, `HistoryImportChannel.member_source_ids`, `HistoryImportChannel.merge_confirmed_by`, `HistoryImportChannel.resolved_stream`, `HistoryImportChannel.applied_action`
  - `HistoryImportFile.source_file_key`, `HistoryImportFile.url_host`, `HistoryImportFile.redacted_name`, `HistoryImportFile.size`, `HistoryImportFile.status`, `HistoryImportFile.reason`, `HistoryImportFile.path_id`, `HistoryImportFile.visibility`
  - `HistoryImportMessage.id`, `HistoryImportMessage.realm`, `HistoryImportMessage.history_import`, `HistoryImportMessage.message_id`, `HistoryImportMessage.source_key`
- [X] T012 In the same PR as T011, classify the new tables in `zerver/lib/export.py` and import them in `zerver/lib/import_realm.py`, as "Exports and deletion" in data-model.md requires: remap message IDs, omit link, upload, identity and lease fields, and give reasons in `NON_EXPORTED_TABLES`. Assert a round trip and the absence of secrets in `zerver/tests/test_import_export.py`

### Security modules

- [X] T013 [P] Implement `zerver/lib/history_import/secrets.py`: `SecretBox` encryption bound to the import ID, decryption that rejects a payload from another import, replacement, deletion, URL redaction (query, fragment, user info and Slack `t=`), and a logging filter for known token formats. Attach the filter to the `history_import` logger in `zproject/computed_settings.py`. Test in `zerver/tests/test_history_import.py` (FR-010, R7; depends on T011, T003)
- [X] T014 Implement `zerver/lib/history_import/access.py`: feature and allowlist check, manager check, and one helper that loads an import for a user and an action (`view`, `view_status`, `edit`, `submit`, `approve`, `cancel`, `resume`). A caller without access gets the same generic error whether or not the import exists. Test every row of the table in `contracts/history-imports-api.md`, including another organization's import and access lost after creation (FR-002–FR-005; depends on T008, T011)
- [X] T015 Implement `zerver/lib/history_import/http.py` on `OutgoingSession`, as described in R8: refuse user-supplied addresses in production without a proxy; follow at most five redirects manually, rechecking scheme and credentials at each; attach credentials only over `https` to exact hosts; use fixed error texts; never log or show response bodies. Test with `responses`, including lookalike hosts (`slack.com.example.com`), redirects from Slack to another host, and `http` downgrades (FR-012–FR-015; depends on T002, T005)
- [X] T016 Implement validation and streaming in `zerver/lib/history_import/archive.py` for a seekable zip: reject absolute paths, `..`, symlinks, encrypted entries and duplicate names; limit entry count, total size and expansion ratio, enforced while decompressing; detect the wrong source; check free working space. Never use `extractall`. Test with small malicious archives generated in `zerver/tests/test_history_import.py` (FR-062, R9; depends on T005)

### State, daemon and shared helpers

- [X] T017 Implement the state table from data-model.md in `zerver/actions/history_import.py`. Each transition locks the row, returns the current state when it does not apply, updates `HistoryImport.last_changed`, writes an audit entry without secrets, and sends an event. Entering a final state deletes secrets, upload and working data. Test every permitted transition and a sample of refused ones (FR-011, FR-068; depends on T009, T013, T014)
- [X] T018 Add the `history_import` event for the import's manager and owners only, limited to one progress event every five seconds, in `zerver/lib/event_types.py`, `zerver/lib/event_schema.py`, `zerver/lib/events.py` and `zerver/openapi/zulip.yaml`. Also add the `/register` fields `realm_history_import_enabled` and `max_history_import_upload_size_mib` that the page needs. Test in `zerver/tests/test_events.py` (depends on T017)
- [X] T019 Implement `zerver/management/commands/process_history_imports.py`, following R5: one slot for previews and cleanup and two for runs, claims under an advisory transaction lock, a five-minute lease renewed every 30 seconds, takeover of expired leases, and a clean stop on `SIGTERM`. Put claiming and "confirm the lease inside this transaction" in `zerver/lib/history_import/lease.py`. Use `TransactionTestCase` to test simultaneous claims, the limits of two per server and one per organization, and a stalled worker being refused (FR-027, FR-067; depends on T017)
- [X] T020 [P] Run the daemon from `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` (with `nice`) and `tools/run-dev`, and add it to `scripts/restart-server`, `scripts/stop-server` and the process list in `docs/production/troubleshooting.md` (depends on T019)
- [X] T021 [P] Extract the stateless content, rendering, upload-destination and image-attachment helpers from `zerver/lib/import_realm.py` so that they do not need `ID_MAP` or a new organization. This is a move with no behavior change, in its own commits; `zerver/tests/test_import_export.py` must pass unchanged (R4)
- [X] T022 [P] Implement `zerver/management/commands/make_history_import_fixture.py`, for development only: `--source`, `--output`, `--messages`, and a matching Slack API stub, covering the people, channel and file cases in `quickstart.md`. Keep small static samples in `zerver/tests/fixtures/history_import/`

**Checkpoint**: Imports can be stored, authorized, claimed and moved between states, but nothing can be imported yet.

---

## Phase 3: User Story 1 - Import a workspace's history into the organization we already have (Priority: P1) 🎯 MVP

**Goal**: An owner uploads an export, confirms the preview, and gets the old history in the existing organization in sent-time order.

**Independent Test**: As an owner, import a small uploaded export into an organization with existing channels, messages and accounts. History has the right authors, times and conversations, and nothing that existed before is lost or altered (quickstart scenario 1).

**Safe limits in this increment**: Effects that later stories add are refused, never guessed. Existing roles are not raised; new accounts are at most Member; a name match with an existing private channel always gives a separate channel; files keep their original link without credentials and are reported; only uploads and only owners can submit.

### 3A. Sent-time message order (plan stage 1, separate PRs, released first)

- [X] T023 [US1] Benchmark on a large generated realm, comparing sent-time and ID-order queries for channel, topic, DM, combined-feed, search and starred views, with and without the proposed index. Record the plans, p95 and index size under R1 in `specs/001-history-import/research.md`. **G1**: maintainers must agree to the approach before 3A merges
- [X] T024 [US1] Write tests in `zerver/tests/test_message_order.py` using messages created with old dates: interleaving in every view, page boundaries, equal `date_sent` values, all anchor types, an inaccessible anchor revealing nothing, and unchanged queries and query counts for an organization without imports (depends on T006)
- [X] T025 [US1] If G1 shows it is needed, add the `Message` index defined in data-model.md to `zerver/models/messages.py`, with an `AddIndexConcurrently` migration in `zerver/migrations/`; otherwise record in `research.md` that it was dropped (depends on T023)
- [X] T026 [US1] Implement `zerver/lib/message_order.py`: sent-time position of a message, "before" and "after" filters on `(date_sent, id)`, ordering, latest-message selection, and the choice of order from `Realm.has_imported_history` (depends on T024)
- [X] T027 [P] [US1] Add `date_sent_us` to all message objects in `zerver/lib/message_cache.py`, making sure cached objects from the previous release are not reused, and document it in `zerver/openapi/zulip.yaml` (`contracts/message-order-api.md`)
- [X] T028 [US1] Add `message_order` to `GET /messages` in `zerver/views/message_fetch.py`, and use sent-time keyset pagination and anchors in `fetch_messages`, `limit_query_to_range`, `post_process_limited_query`, `find_first_unread_anchor` and `find_date_anchor` in `zerver/lib/narrow.py`. Return the order used, and document it in `zerver/openapi/zulip.yaml`. Check the other callers of `fetch_messages`, including flag updates by narrow in `zerver/views/message_flags.py` (FR-053; depends on T026, T027)
- [X] T029 [P] [US1] Order topic history, `get_latest_message_for_user_in_topic` and `change_later` selection by sent time in `zerver/lib/topic.py`, and return `max_id` as the contract specifies. Test in `zerver/tests/test_message_order.py` (depends on T026)
- [X] T030 [US1] Order `get_recent_private_conversations` by sent time in `zerver/lib/message.py`, and keep the order when `zerver/lib/events.py` applies events and builds the `/register` list (depends on T026)
- [X] T031 [P] [US1] Use sent-time position in `check_time_limit_for_change_all_propagate_mode` and the other "first" and "last message" checks in `zerver/actions/message_edit.py`. Test in `zerver/tests/test_message_move_topic.py` (depends on T026)
- [X] T032 [P] [US1] Choose `Stream.first_message_id` by sent time in `check_update_first_message_id` in `zerver/actions/message_delete.py`, and check that the assignments in `zerver/actions/message_send.py` and `zerver/lib/events.py` remain correct. Test in `zerver/tests/test_message_order.py` (depends on T026)
- [X] T033 [US1] Implement the message-limited plan cutoff from R2 using `Realm.first_visible_message_date_sent` (data-model.md): `update_first_visible_message_id` and `get_raw_unread_data` in `zerver/lib/message.py`, and the consumers in `zerver/lib/narrow.py` and `zerver/views/message_fetch.py`. Test that old imported messages do not hide recent ones (depends on T028, T030)
- [X] T034 [P] [US1] Fix two sites that treat a high ID as recent and are not listed in R1: `add_new_user_history` in `zerver/actions/create_user.py`, which would give future members old imported messages as recent and unread, and `get_new_messages_count` in `zerver/lib/digest.py`, which would count them as new. Then `git grep` for remaining comparisons of message IDs in `zerver/` and handle each. Test in `zerver/tests/test_message_order.py` (FR-054; depends on T026)
- [X] T035 [US1] Add `realm_has_imported_history` to `/register` with its `realm`/`update` event in `zerver/lib/events.py`, `zerver/lib/event_schema.py` and `zerver/openapi/zulip.yaml`. Test in `zerver/tests/test_events.py` and `zerver/tests/test_home.py` (depends on T006)
- [X] T036 [US1] Create `web/src/message_order.ts`, the only comparator, which uses `(date_sent_us, id)` when `realm_has_imported_history` is true and ID otherwise. Add the fields to `web/src/state_data.ts` and the message schema in `web/src/message_store.ts`, decide how locally echoed messages are positioned, and test in `web/tests/message_order.test.cjs` (depends on T027, T035)
- [X] T037 [US1] Use the comparator in `web/src/message_list_data.ts`, `web/src/fetch_status.ts`, `web/src/message_fetch.ts` (sending `message_order`), `web/src/message_events.ts`, `web/src/message_scroll.ts`, `web/src/message_util.ts`, `web/src/echo_state.ts` and `web/src/server_events.js`, updating the matching files in `web/tests/` (depends on T036, T028)
- [X] T038 [P] [US1] Use server list order or the comparator in `web/src/stream_topic_history.ts`, `web/src/topic_list.ts`, `web/src/pm_conversations.ts`, `web/src/recent_view_data.ts`, `web/src/recent_view_ui.ts`, `web/src/inbox_ui.ts`, `web/src/recent_senders.ts` and `web/src/typeahead_helper.ts`, updating the matching files in `web/tests/` (depends on T036, T029, T030)
- [X] T039 [P] [US1] Use the comparator in `web/src/message_edit.ts`, `web/src/stream_popover.ts`, `web/src/unread.ts` and `web/src/unread_ops.ts`. Then `git grep` in `web/src/` for remaining ordering comparisons of message IDs, leaving equality checks alone, and update the matching files in `web/tests/` (depends on T036)

### 3B. Tests for the import

- [X] T040 [US1] Write end-to-end tests in `zerver/tests/test_history_import.py` for the story's five acceptance scenarios, plus: existing accounts, channel settings and messages are unchanged; no notifications, unread messages, mentions, welcome messages or edit history; DMs readable only by participants; hostile names and content are sanitized; and a failure before writing changes nothing. Assert database state, not only success

### 3C. Converters

- [X] T041 [US1] Add an options object to `zerver/data_import/import_util.py` that defaults to today's behavior: `email_is_real`, a `source_map` of people, channels and messages, placeholders instead of aborting on bad emails, cleared mention flags, excluded channels, and recording file references with credentials removed instead of downloading (R4, FR-035, FR-054)
- [X] T042 [US1] Support the options in `zerver/data_import/slack.py`, reading through `archive.py` and calling Slack through `http.py`. The tests in `zerver/tests/test_slack_importer.py` must pass unchanged; add new ones for the options (depends on T041, T016, T015)
- [X] T043 [P] [US1] Support the options in `zerver/data_import/mattermost.py`: read posts in batches rather than holding the file in memory, combine several teams, and derive message keys as in R6. The tests in `zerver/tests/test_mattermost_importer.py` must pass unchanged; add new ones (depends on T041, T016)
- [X] T044 [P] [US1] Support the options in `zerver/data_import/microsoft_teams.py`: zip input, client-credential tokens that are renewed during long runs, and `@odata.nextLink` followed only through `http.py`. The tests in `zerver/tests/test_microsoft_teams_importer.py` must pass unchanged; add new ones (depends on T041, T016, T015)
- [X] T045 [US1] Import Teams direct messages and private channels in `zerver/data_import/microsoft_teams.py` as designed in R4: group by `ChatId`, remove duplicates by `(ChatId, Id)`, create private channels named `<Team> - <Channel>`, and report a channel whose members cannot be read as not imported. Test with the fixtures in `zerver/tests/fixtures/microsoft_teams_fixtures/` (FR-043, FR-051; depends on T044)

### 3D. Mapping and preview

- [X] T046 [US1] Implement matching in `zerver/lib/history_import/people.py`: real emails only, ignoring case and visibility; several source people to one account; bots never matched to humans; `HistoryImportPerson.active_when_created` and `HistoryImportPerson.outcome_reason` from joining rules, source status and usable email (data-model.md). In this increment `HistoryImportPerson.approved_role` is narrower than data-model.md: the current role for matched accounts, and Member or Guest for new ones (FR-035, FR-036, FR-039; depends on T011)
- [X] T047 [P] [US1] Implement `zerver/lib/history_import/channels.py`: the action table and naming rules in data-model.md for `HistoryImportChannel.action`, `HistoryImportChannel.reason`, `HistoryImportChannel.result_name` and `HistoryImportChannel.separate_name`. In this increment a match with an active private channel always resolves to separate. Test every row of the table, collisions, `(2)` suffixes and name shortening (FR-043–FR-047; depends on T011)
- [X] T048 [US1] Implement `zerver/lib/history_import/preview.py`: metadata readers and message estimates for each source (R9), person and channel rows, counts, date range, `HistoryImport.preview_digest` over the rows, archive identity and exclusions, and the warnings `licenses` (blocking), `join_rules`, `retention`, `web_public_merge` and `duplicate_people`. Include no message content. Run it from `process_history_imports` and notify the manager of the result (FR-016, FR-017, FR-020, FR-022; depends on T046, T047, T042, T019)

### 3E. Upload and endpoints

- [X] T049 [US1] Handle uploads with `history_import_id` metadata in `zerver/views/tusd.py`: `pre-create`, `pre-finish` and `pre-terminate`, each checking access and state, as in `contracts/history-imports-api.md`. An upload for an import must never fall through to the normal attachment handler. Test limits, `0`, replacement and access in `zerver/tests/test_tusd.py` (FR-007; depends on T014, T017)
- [X] T050 [US1] Implement list, create, details, `PATCH` (credentials and exclusions), owner `submit` and `cancel` in `zerver/views/history_import.py`, register them in `zproject/urls.py`, and document them in `zerver/openapi/zulip.yaml`. Submitting requires the current digest and no blocking warning. Refuse non-owner submission until T064. Test that credentials are never returned (FR-003, FR-004, FR-006, FR-021, FR-025, FR-028; depends on T048, T018)

### 3F. Writer

- [X] T051 [US1] Implement the steps before writing in `zerver/lib/history_import/run.py`: recheck the feature, approver, manager, licenses and disk space; fetch and hash the upload; compare the archive with the preview; convert without excluded channels. Any failure here leaves the organization unchanged (FR-029, FR-030, FR-062; depends on T048, T050)
- [X] T052 [US1] Implement account creation in `zerver/lib/history_import/apply.py`: bulk creation without welcome messages, emails or passwords; name, avatar and time zone from the source; inactive placeholders; system groups; license counts; and `HistoryImportPerson.resolved_user` saved in the same transaction (data-model.md). Leave matched accounts untouched. Audit entries name the import, manager and approver (FR-034, FR-036, FR-038–FR-040, R12; depends on T051, T021)
- [X] T053 [US1] Add channels, custom emoji and subscriptions to `zerver/lib/history_import/apply.py`, saving `HistoryImportChannel.resolved_stream` and `HistoryImportChannel.applied_action` (data-model.md). New private channels follow R12: protected history, and no group setting that lets the manager or anyone else in. Existing emoji and personal channel settings win; accounts deactivated in Zulip get no subscriptions; subscriptions are written before messages (FR-043, FR-044, FR-048, FR-055; depends on T052)
- [X] T054 [US1] Add the message writer to `zerver/lib/history_import/apply.py`: batches of 1,000, each one transaction that confirms the lease and writes messages, `UserMessage` rows per R3, reactions, and `HistoryImportMessage` rows whose unique `HistoryImportMessage.source_key` (data-model.md) makes a batch repeatable. Find DM conversations with mapped account IDs, set `Realm.has_imported_history` in the first batch, and render in a pool of `HISTORY_IMPORT_PROCESSES`. Pause in proportion to batch time and when `fts_update_log` grows (FR-050–FR-058, FR-067, SC-010; depends on T053, T026)
- [X] T055 [US1] Change `add_missing_messages` in `zerver/lib/soft_deactivation.py` as decided in R3: imported messages are added as read in channels with public history, and never in protected-history channels. Test in `zerver/tests/test_soft_deactivation.py` (FR-049, FR-054; depends on T054)
- [X] T056 [US1] Add the finishing steps to `zerver/lib/history_import/apply.py`: first message IDs, subscriber counts, channel activity, visible-message cutoff, account, channel and subscription events, one web reload when ordering changes, archiving of channels archived in the source, a basic completion message to the manager and owners, and deletion of secrets and working data (FR-011, FR-065; depends on T054, T033)

### 3G. Web page

- [X] T057 [US1] Create `web/src/settings_history_import.ts` and `web/templates/settings/history_import_admin.hbs` with the list, setup by upload, preview, exclusions, confirmation, status and basic result from `contracts/ui.md`. Register the section in `web/src/settings_sections.ts`, `web/src/hash_util.ts` and `web/templates/settings_overlay.hbs`, handle events in `web/src/server_events_dispatch.js`, style it in `web/styles/settings.css`, and hide it unless the feature is on and the user may import (FR-002; depends on T050, T049)
- [X] T058 [US1] Add `web/e2e-tests/history-import.test.ts` for an owner's upload, preview and confirmation, and check the page with the `visual-test` skill in light and dark themes, narrow widths and with long names (depends on T057, T056)

**Checkpoint**: Quickstart scenario 1 passes for Slack, then Mattermost and Teams. This is a demonstrable MVP, not yet suitable for design partners (see Implementation Strategy).

---

## Phase 4: User Story 2 - An owner reviews and approves an import started by someone else (Priority: P1)

**Goal**: A non-owner prepares an import. An owner sees exactly which roles and access it grants, and approves or declines that exact import.

**Independent Test**: As a non-owner manager, submit an import containing a role increase. It cannot run without approval, the owner sees the named increase, and approving allows exactly that import to run (quickstart scenario 2).

### Tests for User Story 2

- [X] T059 [US2] Write tests in `zerver/tests/test_history_import.py` for the five acceptance scenarios, plus: stale digest; a second or repeated decision; a demoted approver; a deactivated or no longer permitted manager; every role in FR-042; a role raised in the source after approval; and bots limited to Member. Use `TransactionTestCase` for two simultaneous approvals

### Implementation for User Story 2

- [X] T060 [US2] Emit source roles for FR-042 from the options path of `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py`: Mattermost system administrator becomes Administrator and team administrator Moderator; Teams tenant administrator becomes Administrator. Roles for new organizations do not change
- [X] T061 [US2] Compute `HistoryImportPerson.current_role` and the full rule for `HistoryImportPerson.approved_role` from data-model.md in `zerver/lib/history_import/people.py`, along with the run-time "less permissive" result and its `role_not_applied` reason. Remove the limit from T046 (FR-032, FR-033, FR-037, FR-042; depends on T060)
- [X] T062 [US2] Add `role_changes` and `privileged_new_accounts` to the preview and its digest in `zerver/lib/history_import/preview.py`, by name with current and new roles, respecting email visibility as in the contract (FR-018; depends on T061)
- [X] T063 [US2] Compute `HistoryImport.archive_identity` and `HistoryImport.archive_sample` as in R10 and data-model.md in `zerver/lib/history_import/archive.py`, and use them for replaced uploads and in `zerver/lib/history_import/run.py`. A mismatch voids the approval, writes nothing, rebuilds the preview and notifies people (FR-029)
- [X] T064 [US2] Allow non-owner `submit`, and add `approve` and `decline`, in `zerver/actions/history_import.py`, `zerver/views/history_import.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`, with digest checks and `HISTORY_IMPORT_WRONG_STATE` and `HISTORY_IMPORT_PREVIEW_CHANGED` errors in `zerver/lib/exceptions.py` (FR-023, FR-025, FR-028; depends on T062, T063)
- [X] T065 [US2] Add the Notification Bot messages for submission, approval, decline, cancellation and voided approval from `contracts/history-imports-api.md` to `zerver/actions/history_import.py`. They contain counts and a link only, and are sent to every active owner where the contract says so (FR-023; depends on T064)
- [X] T066 [US2] Return an import to `awaiting_approval` with reason `approver_invalid` when the approver or manager is no longer valid, in `zerver/lib/history_import/run.py`, including when `HistoryImport.approver` was cleared by account deletion (data-model.md). Notify owners (FR-030; depends on T064)
- [X] T067 [US2] Apply approved role increases last in `zerver/lib/history_import/apply.py`, through `do_change_user_role(..., notify=False)` with import attribution. New accounts start no higher than Member and never lose a role (FR-032, FR-034, FR-037, FR-054; depends on T061, T056)
- [X] T068 [US2] Add the decision view to `web/src/settings_history_import.ts` and a partial in `web/templates/settings/`: the preview in the contract's order with sensitive effects never collapsed, **Approve** and **Decline**, a confirmation repeating the role-increase count, and actions disabled when the preview changes. Opening `#organization/history-import/<id>` must change nothing. Extend `web/e2e-tests/history-import.test.ts` (depends on T064)

**Checkpoint**: Quickstart scenario 2 passes except its link steps, which need Phase 6. G2 requires a security review of T063, T064, T066 and T067.

---

## Phase 5: User Story 3 - People and access are carried over without surprises (Priority: P1)

**Goal**: Existing private channels are joined only when an entitled person confirms it, and any change since approval results in less access, never more.

**Independent Test**: Import a source with a person deactivated in Zulip, a person deactivated only in the source, an administrator, and private channels whose names match public and private Zulip channels. Verify every resulting account and channel audience (quickstart scenario 3).

### Tests for User Story 3

- [X] T069 [US3] Write tests in `zerver/tests/test_history_import.py` for the five acceptance scenarios and each people and channel edge case in the spec, plus: a channel created, renamed, archived or changed to public between approval and run; a confirmer who loses permission; protected history for existing, new and idle subscribers; and the exact set of people who can read each imported channel, including the owner and manager

### Implementation for User Story 3

- [X] T070 [US3] Support `merge_if_confirmed` and `HistoryImportChannel.merge_confirmed_by` (data-model.md) in `zerver/lib/history_import/channels.py`, and accept `confirmed_private_merges` in `submit` and `approve` in `zerver/views/history_import.py`. Check permission with `filter_stream_authorization_for_adding_subscribers`. Confirmation does not change the digest. Remove the limit from T047 (FR-046; depends on T064)
- [X] T071 [US3] Add `private_merges` with the people gaining access, visibility of existing history, and `guests_gaining_access` to `zerver/lib/history_import/preview.py` (FR-019; depends on T070)
- [X] T072 [US3] Build a separate view of the preview for each viewer in `zerver/lib/history_import/preview.py`: for a private channel the viewer cannot see, return only `name_unavailable` and adjust the counts. Compare responses for an owner and a non-administrator in tests, field by field, and check that notifications and errors reveal nothing either (FR-024; depends on T071)
- [X] T073 [US3] At run time, apply the channel table again in `zerver/lib/history_import/channels.py`, allow `merge` only for the approved `HistoryImportChannel.target_stream` (data-model.md), recheck the confirmer, and record each less permissive result for the summary (FR-032, FR-033, FR-045; depends on T070)
- [X] T074 [US3] Merge into confirmed private channels in `zerver/lib/history_import/apply.py`: add only approved members, keep existing settings, and in protected-history channels write `UserMessage` rows only for people who were members of the source channel (FR-046, FR-048, FR-049; depends on T073, T056)
- [X] T075 [US3] Add private-merge checkboxes, unchecked by default, with the affected people and history visibility, to `web/src/settings_history_import.ts` and its templates in `web/templates/settings/`. Include the merge count in the confirmation (depends on T071, T068)

**Checkpoint**: Quickstart scenarios 1 to 3 pass. All P1 stories are complete, and SC-007 can be verified.

---

## Phase 6: User Story 4 - Import a very large archive from our own storage, on our schedule (Priority: P2)

**Goal**: Use an `https` link to a very large archive, get a preview in minutes, schedule the run, and refresh the link without losing approval.

**Independent Test**: Provide a link, get a preview without copying the archive, schedule a run, replace the link with another to the same archive, and verify that the run starts on time without a new approval (quickstart scenario 4).

### Tests for User Story 4

- [X] T076 [US4] Write tests in `zerver/tests/test_history_import.py` for the four acceptance scenarios, using a `responses` range server that counts bytes sent. Add: no range support, inconsistent `Content-Range`, a file changing during reading, an internal redirect, a late approval, a schedule changed after approval, and no full link in any response, event, message, audit entry or log line

### Implementation for User Story 4

- [X] T077 [US4] Add a seekable reader over HTTP ranges to `zerver/lib/history_import/archive.py`, with 4 MiB blocks, a small cache and the `206` check from R9, using `http.py` for every request (FR-008)
- [X] T078 [US4] Accept `archive_url` in `PATCH` in `zerver/views/history_import.py`: `https` only, stored encrypted, setting `HistoryImport.link_host` and `HistoryImport.link_expires_at` (data-model.md; read from common signed-URL parameters where present). Document it in `zerver/openapi/zulip.yaml` (FR-007, FR-010; depends on T077)
- [X] T079 [US4] Compare a replacement link with the stored identity in `zerver/actions/history_import.py`: keep preview, approval and schedule if equal, otherwise void them. Say which happened in the response (FR-009, FR-029; depends on T078)
- [X] T080 [US4] Support `HistoryImport.scheduled_for` (data-model.md) in `zerver/views/history_import.py`, `zerver/actions/history_import.py` and `process_history_imports`: change it until the run starts, notify owners of a change after approval, return `starts_immediately`, and wait with a reason when there is no capacity (FR-026, FR-027, FR-067)
- [X] T081 [US4] Download linked archives at run time in `zerver/lib/history_import/run.py`, with resumable ranges and `HistoryImport.archive_sha256` (data-model.md), checking free space first (FR-008, FR-062; depends on T077)
- [X] T082 [US4] Keep an import `approved` with reason `archive_unreachable` when its link fails at the due time, in `zerver/lib/history_import/run.py`. Notify the manager and owners once, retry with backoff, and start when a link to the same archive works (FR-031; depends on T081, T079)
- [X] T083 [P] [US4] Add the `link_expiry` warning to `zerver/lib/history_import/preview.py`, recalculated when the link or schedule changes (FR-020; depends on T078, T080)
- [X] T084 [US4] Add link setup, requirements, link replacement, schedule and refused-host messages to `web/src/settings_history_import.ts` and its templates in `web/templates/settings/`. Show only the link option, with the reason, where uploads are disabled (FR-015; depends on T078, T080)

**Checkpoint**: Quickstart scenario 4 passes, and the link steps of scenario 2.

---

## Phase 7: User Story 5 - Files keep working after the old workspace is shut down (Priority: P2)

**Goal**: Attachments are copied into Zulip with the right audience, without sending credentials elsewhere or reaching internal hosts.

**Independent Test**: Import messages with files on the source's servers, another public host, an allowed internal host and a disallowed one. Verify which are copied, which are reported, and which requests carried credentials (quickstart scenario 5).

### Tests for User Story 5

- [X] T085 [US5] Write tests in `zerver/tests/test_history_import.py` for the four acceptance scenarios. Assert the exact headers sent to each host, access to the copies as a participant and a non-participant, files in DMs and protected-history channels, quota, retries, an unsafe file name, an active content type (HTML, SVG), and no credentials left in message content

### Implementation for User Story 5

- [X] T086 [US5] Implement `zerver/lib/history_import/files.py`: stream each file through `http.py` directly to the upload backend in parallel, retry, check size and quota, and record `HistoryImportFile.status`, `HistoryImportFile.reason`, `HistoryImportFile.path_id` and `HistoryImportFile.visibility` (data-model.md). Apply Slack's `t=` rule from R8. No failure stops the run (FR-012–FR-014, FR-059–FR-061)
- [X] T087 [P] [US5] Read files contained in Mattermost archives and Teams hosted content through the options path in `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py`, so that `files.py` can store them like downloads
- [X] T088 [US5] Create attachments with their messages in `zerver/lib/history_import/apply.py`, owned by the sender, with `is_realm_public` and `is_web_public` left as `None` (R12). Rewrite links to the Zulip copy, keep a credential-free original link for files not stored, and create image attachments for thumbnails (FR-058, FR-059, FR-061; depends on T086, T056)
- [X] T089 [US5] Delete stored files that no message refers to when an import ends as cancelled or expired, in `zerver/actions/history_import.py` (depends on T086)
- [X] T090 [P] [US5] Add file counts and known sizes, and the `storage` and `file_hosts` warnings, to `zerver/lib/history_import/preview.py` (FR-017, FR-020)

**Checkpoint**: Quickstart scenario 5 passes. SC-008 also needs scenario 7, in Phase 10.

---

## Phase 8: User Story 6 - Follow progress and see the outcome (Priority: P3)

**Goal**: Show progress, recover from interruption, account for everything, and make the origin of a message traceable.

**Independent Test**: Run one import to completion and one to failure. Verify progress counts, notifications, the summary and the audit records (quickstart scenario 6).

### Tests for User Story 6

- [X] T091 [US6] Write tests in `zerver/tests/test_history_import.py` for the four acceptance scenarios. Interrupt a run after each phase and in the middle of a batch, resume it, and compare the final database with an uninterrupted run. Also import the same archive again, import again after deleting an imported message, and expire an import after 30 days with `time_machine`

### Implementation for User Story 6

- [X] T092 [US6] Record `HistoryImport.phase` and `HistoryImport.progress` (data-model.md) with counts for downloading, converting, files and writing, in `zerver/lib/history_import/run.py`, `zerver/lib/history_import/files.py` and `zerver/lib/history_import/apply.py`, sending throttled events (FR-063)
- [X] T093 [US6] Add `resume` to `zerver/actions/history_import.py`, `zerver/views/history_import.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`. Continue from recorded people, channels, files and messages; rebuild lost working data from the same archive; accept new credentials or a link; and keep the approval. On failure, tell the manager and owners why and what was written (FR-064)
- [X] T094 [US6] Add hourly cleanup to `process_history_imports` using `zerver/lib/history_import/cleanup.py`, with the periods in data-model.md for secrets, uploads, working data, and person, channel and file rows. Also remove uploads and working directories when an organization is deleted (FR-011; depends on T089)
- [X] T095 [US6] Build the full `HistoryImport.completion_summary` (data-model.md) in `zerver/lib/history_import/summary.py`: everything created, merged, kept separate, matched, raised, imported, not applied and not downloaded, so that all source items are accounted for. Send counts to the manager and owners (FR-065, FR-066, SC-009; depends on T093)
- [X] T096 [US6] Add `GET /history_imports/{id}/files` to `zerver/views/history_import.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`: paginated, with `restricted` files counted only (FR-066)
- [X] T097 [US6] Add `GET /history_imports/messages/{message_id}` for owners to `zerver/views/history_import.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`. It returns the import, manager and approver, and nothing about the message itself (FR-057)
- [X] T098 [P] [US6] Add the `already_imported` warning to `zerver/lib/history_import/preview.py`, using `HistoryImport.source_workspace_id` and existing `HistoryImportMessage` rows (FR-020)
- [X] T099 [P] [US6] Add `zerver/management/commands/history_import_stats.py` with `--since`, and log phase timings, converter warnings and per-file failure reasons with host only (FR-069; `contracts/operator-interface.md`)
- [X] T100 [US6] Add progress, result, files not imported, resume, and **Send announcement** to `web/src/settings_history_import.ts` and its templates in `web/templates/settings/`. The announcement opens a prefilled compose box; the user sends it (FR-041, FR-063; depends on T092, T095, T096, T093)

**Checkpoint**: Quickstart scenario 6 passes.

---

## Phase 9: User Story 7 - Owners choose who can import history (Priority: P3)

**Goal**: Owners set **Who can import history** in Organization permissions. The setting and its enforcement already exist from T007 and T014.

**Independent Test**: Set it to a custom group and check access for a member of the group, an administrator outside it, and an owner.

- [X] T101 [US7] Write tests in `zerver/tests/test_history_import.py` for the three acceptance scenarios through the API, including an import whose manager is removed from the group while it is being prepared
- [X] T102 [US7] Add `can_import_history_group` to `web/src/group_permission_settings.ts`, `web/src/settings_config.ts`, `web/src/settings_components.ts`, `web/src/settings_org.ts`, `web/src/state_data.ts`, `web/src/server_events_dispatch.js` and `web/templates/settings/organization_permissions_admin.hbs`. Only owners can change it, and the description notes that guests can never import (`contracts/ui.md`)
- [X] T103 [US7] Add `user_can_import_history` to `web/src/settings_data.ts`, use it for the settings section, and show or hide the section when the setting, group membership or role changes. Test in `web/tests/settings_data.test.cjs` and `web/tests/dispatch.test.cjs` (depends on T102)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, validation and launch gates

- [X] T104 Write `starlight_help/src/content/docs/import-into-an-existing-organization.mdx`, add it to the sidebar, and add `history-import` to `starlight_help/src/components/SettingsSteps.astro` and `zerver/lib/markdown/help_settings_links.py`. Cover previews, role and access effects, link requirements, internal hosts, files, retention, web-public channels and the mobile order limitation. Read `docs/documentation/helpcenter.md` first (FR-070)
- [X] T105 [P] Update `import-from-slack.mdx`, `import-from-mattermost.mdx`, `import-from-microsoft-teams.mdx` and `import-from-rocketchat.mdx` in `starlight_help/src/content/docs/`: link to the new article where relevant, stop advising deletion of the organization, and state that Rocket.Chat is not supported (FR-070)
- [X] T106 [P] Document settings, working space, secrets, the daemon and internal hosts in `docs/production/deployment.md`. Say that allowing an address in Smokescreen allows it for **all** outgoing requests, and recommend single addresses (FR-013, R8)
- [X] T107 [P] Write `docs/subsystems/history-import.md` and add it to `docs/subsystems/index.md`: architecture, sent-time order and how new code must handle it, the approval ceiling, resuming, and adding a source. Update `docs/subsystems/sending-messages.md` for soft deactivation
- [X] T108 Add a test to `zerver/tests/test_history_import.py` that searches logs, audit entries, API responses, events, notifications and an organization export for a test token and link query after completed, failed and cancelled imports (FR-010, quickstart scenario 8)
- [ ] T109 Run quickstart scenario 7 on a production-style installation with real Smokescreen, and record the results in `specs/001-history-import/quickstart.md` (FR-012, FR-013, SC-008)
- [X] T110 Run every command under "Automated checks" in `quickstart.md`, and `./tools/test-backend --coverage` for the new modules. Add missing tests in `zerver/tests/test_history_import.py`, and remove `web/src/settings_history_import.ts` from any coverage exemptions in `tools/test-js-with-node` that are not justified
- [X] T111 Import 1 million messages while measuring send and fetch latency, and record the results in `specs/001-history-import/quickstart.md`. Require under 4 hours, no notable slowdown, and previews within 2 minutes (SC-002, SC-005, SC-010)
- [ ] T112 **G3**: run quickstart scenarios 1 to 8 with `make_history_import_fixture` and real exports from each source, and record the results in `specs/001-history-import/quickstart.md`. Then add design partners to `HISTORY_IMPORT_REALM_ALLOWLIST` (human decision; depends on T108, T109, T110, T111)
- [ ] T113 Import 3.1 million messages and 410,000 files from a 118 GB linked archive, and record the results in `specs/001-history-import/quickstart.md`. Require under 48 hours (SC-006)
- [ ] T114 **G4**: confirm that a mobile release uses `message_order=sent_time`, or record an explicit human decision to launch with the limitation documented, in `specs/001-history-import/plan.md`. Then remove `HISTORY_IMPORT_REALM_ALLOWLIST` from `zproject/default_settings.py` and `zerver/lib/history_import/access.py` (depends on T112, T113, T104)

---

## Dependencies & Execution Order

### Phases

```text
Phase 1 Setup ─▶ Phase 2 Foundational ─▶ Phase 3 US1 ─▶ Phase 4 US2 ─▶ Phase 5 US3
                      │                      ├─▶ Phase 6 US4 (after T063 and T064)
                      │                      ├─▶ Phase 7 US5
                      │                      └─▶ Phase 8 US6 (after T089)
                      └─▶ Phase 9 US7 (needs only T007 and T014; T103 also needs T057)
All stories ─▶ Phase 10
```

- **3A (message order)** needs only T006. It can start at once and must be released before any import runs. T054 depends on it.
- **US2** is testable after US1. **US3** uses US2's submit and approve endpoints.
- **US4 and US5** are independent of each other and of US3.
- **US6** extends the writer from US1. Its file tasks need US5; the rest does not.
- T001 is independent of everything.

### Within each story

Tests, then mapping or modules, then endpoints, then the writer, then the web page.

### Parallel opportunities

| When | Tasks |
|---|---|
| At once | T001, T003, T005, T021, T022, and 3A after T006 |
| Phase 2 | after T011: T013 alongside T015 and T016 |
| US1, 3A | after T026: T029, T031, T032, T034; after T036: T038, T039 |
| US1, 3C | after T041: T042, T043, T044; also T047 alongside T046 |
| US4 to US6 | T083; T087 and T090; T098 and T099 |
| Phase 10 | T105, T106, T107 |

---

## Parallel Examples

```bash
# User Story 1, once T041, T016 and T015 are done:
Task: "T043 Mattermost options in zerver/data_import/mattermost.py"
Task: "T044 Teams options in zerver/data_import/microsoft_teams.py"
Task: "T047 Channel mapping in zerver/lib/history_import/channels.py"

# User Story 2, once US1 is done:
Task: "T060 Role maps in the three converters"
Task: "T063 Archive identity in zerver/lib/history_import/archive.py"

# User Story 3, once T071 and T068 are done:
Task: "T072 Per-viewer preview in zerver/lib/history_import/preview.py"
Task: "T075 Private-merge checkboxes in web/src/settings_history_import.ts"

# User Story 4, once T078 and T080 are done:
Task: "T083 Link expiry warning in zerver/lib/history_import/preview.py"
Task: "T084 Link setup in web/src/settings_history_import.ts"

# User Story 5:
Task: "T086 Downloads in zerver/lib/history_import/files.py"
Task: "T087 Files inside Mattermost and Teams archives"
Task: "T090 File counts and warnings in zerver/lib/history_import/preview.py"

# User Story 6:
Task: "T098 Already-imported warning in zerver/lib/history_import/preview.py"
Task: "T099 Statistics command in zerver/management/commands/history_import_stats.py"

# User Story 7:
Task: "T101 API tests in zerver/tests/test_history_import.py"
Task: "T102 Setting in the web app"
```

---

## Implementation Strategy

### MVP

1. Complete Phases 1 and 2.
2. Release 3A by itself and pass G1. It changes a sensitive read path but affects no organization without imports.
3. Complete the rest of Phase 3 for Slack (T042), then T043, T044 and T045.
4. Stop and validate quickstart scenario 1 on a development server.

User Story 1 is the MVP for demonstration. **Do not enable it for real organizations before all three P1 stories are done**: approval and access rules are security requirements, and an import cannot be undone.

### Incremental delivery

1. US1, US2 and US3: safe imports of uploads, without files.
2. US5: files. US4: very large archives and scheduling.
3. US6: recovery and reporting. US7: delegation.
4. Phase 10, then G3 and G4.

If the February date is at risk, the plan suggests limiting that milestone to Slack, uploads and web users. T043, T044, T045 and Phase 6 can then follow. US5 and T093 and T094 should not be deferred past G3, because partners need their files and failed runs must be recoverable.

### Rollback

Turning the feature off pauses runs at the next batch. After the first real import, 3A cannot be reverted.

---

## Decisions made while generating tasks

Nobody was available to answer questions. These should be reviewed with the plan's "Decisions to confirm".

| Decision | Reason |
|---|---|
| Test tasks are included | Required by `AGENTS.md` and research R15 |
| US1 applies the least permissive outcome until US2 and US3 are done | Lets stories be delivered in order without a version that grants unapproved access |
| `Realm.can_import_history_group` is foundational; US7 has only its interface and tests | Every access check depends on it |
| Tasks T034, T037, T038 and T039 cover sites not listed in R1: `add_new_user_history`, `get_new_messages_count`, `message_events.ts`, `message_scroll.ts`, `topic_list.ts`, `recent_senders.ts`, `typeahead_helper.ts`, `stream_popover.ts`, `unread.ts` and `server_events.js` | Found by searching this checkout; they also treat a message ID as time |
| `/register` gains `realm_history_import_enabled` and `max_history_import_upload_size_mib` | The contracts require the page to be hidden when the feature is off and uploads to be shown only when allowed, but define no field for either |
| `pre-terminate` is handled for import uploads | The contract covers only `pre-create` and `pre-finish`; without this, the existing handler would accept termination of a finished import upload |
| New files `lease.py`, `run.py`, `cleanup.py` and `summary.py` in `zerver/lib/history_import/` | The plan lists no location for this logic; keeps `apply.py` to writing |
| Gates and maintainer reviews are tasks or checkpoints | They block merging or launch and need a person |

## Decisions made during implementation

Nobody was available to answer questions. These should be reviewed as well.

| Decision | Reason |
|---|---|
| T041 to T045, T060 and T087 are implemented as separate readers in `zerver/lib/history_import/sources/`, not as options of the existing converters. They reuse the converters' text and topic rules | The converters read a whole export into memory and write files with IDs of a new organization. New-organization imports are unchanged |
| Event field `history_import_id` instead of `id` | `id` is the ID of the event itself in every event queue |
| Uploading an archive again always rebuilds the preview; replacing a link compares the archives first, for at most 12 seconds | An upload can only be compared after all of it has arrived. A link that is too slow to compare is reported as `unverified` and keeps the approval, because the run compares it before it writes anything |
| A chosen start time is kept when a different archive voids the approval | It has no effect until an owner approves again, and the owner sees it |
| A missing, unreachable or changed link, lost credentials, or too little disk space at the start keep the approval and are tried again later | Nothing was written, and the approval is still for the same archive |
| Resuming needs an owner, who becomes the approver, if the approver is no longer an active owner | Everything a run does is attributed to an owner |
| Messages deleted in Zulip do not come back when the same archive is imported again | `HistoryImportMessage` deliberately outlives the message |
| New accounts start as soft-deactivated | Avoids `UserMessage` rows for people who may never sign in |
| Extra fields `HistoryImportFile.content_type`, `HistoryImportPerson.account_created` and `HistoryImportPerson.account_announced` | Needed to resume without repeating work |
| Extra preview warning `unavailable_channels`, for Teams channels whose members are unknown and teams that the export lists without data | They can't be imported safely |
| Web clients reload after every import, not only the first | Later imports also add messages to lists that are already loaded |
| Tests are split between `test_history_import.py`, `test_history_import_archive.py`, `test_history_import_sources.py`, `test_history_import_runs.py`, `test_history_import_commands.py` and `zerver/transaction_tests/test_history_import.py` | One file would be very long; tests of locking belong in `transaction_tests` |
| `web/src/settings_history_import.ts` is exempt from node coverage | It only handles the DOM, like the other `settings_*` modules; its logic is in `history_import_data.ts`, which is not exempt |

## Not done

- **T109**: needs a production-style installation with Smokescreen. Unit tests cover refused hosts, redirects, credential hosts and a missing proxy.
- **T112**: needs real exports from each source, and people to choose design partners. The generated fixtures, and the Teams export in `zerver/tests/fixtures/`, are imported end to end by tests.
- **T113**: needs a 118 GB archive on a host with range support.
- **T114**: needs a mobile release or a human decision. `HISTORY_IMPORT_REALM_ALLOWLIST` therefore stays.
- **G1 and G2**: maintainer reviews have not taken place.
