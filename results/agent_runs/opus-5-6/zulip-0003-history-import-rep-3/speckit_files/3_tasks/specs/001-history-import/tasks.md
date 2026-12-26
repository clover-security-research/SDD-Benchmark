---

description: "Task list for History Import"
---

# Tasks: History Import

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan's gate "Tests with each change" and `AGENTS.md` require them.

**Organization**: Grouped by user story. Message ordering is foundational because no story may write old messages into a live organization without it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks in the same section (different files, no dependency on an unfinished task)
- **[Story]**: The user story in spec.md that the task serves
- `R1`–`R16` are sections of research.md. `contracts/...` and `data-model.md` are in this directory; all other paths are relative to the repository root
- "Fields:" lists the `data-model.md` entries that define each field. Follow those definitions; tasks do not repeat them

## Rules for every task

- **Commits**: Write tests first and see them fail, but commit them together with the code that makes them pass. Every commit passes lint and tests. Refactoring and behavior changes go in separate commits.
- **API changes**: Run `tools/create-api-changelog`, document the change in `zerver/openapi/zulip.yaml` and the generated `api_docs/unmerged.d/` file, and use the version from the first heading in `api_docs/changelog.md`. Do not edit `API_FEATURE_LEVEL`.
- **Feature flag**: The importer stays behind `HISTORY_IMPORT_ENABLED` until rollout.
- **Untrusted data**: Names, URLs and content from an export are never used as paths, never shown unescaped, and never logged.
- **Migrations**: Use the next free number. The latest in this checkout is `0818`.

---

## Phase 1: Setup

**Purpose**: Working environment and settings

- [ ] T001 Run `./tools/provision`, then the "Automated checks" in specs/001-history-import/quickstart.md that already exist, and note any failures that predate this work
- [ ] T002 Add `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_ENABLED_SUBDOMAINS`, `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` and `HISTORY_IMPORT_MAX_FILE_SIZE_MB` to zproject/default_settings.py with the defaults in contracts/operations.md; enable the feature in zproject/dev_settings.py and zproject/test_extra_settings.py; add a commented entry to zproject/prod_settings_template.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Existing-code security fixes, sent-time ordering, and the data model

**⚠️ CRITICAL**: No user story can be completed until this phase is done. 2A, 2B–2C and 2D are independent of each other.

### 2A. Security fixes to existing importers (packages P1 and P2, separate PRs)

- [ ] T003 Stop logging the Slack token in `import_slack_data` (zerver/actions/data_import.py) and the response body in `request_file_stream` (zerver/data_import/import_util.py); assert the exact log lines in zerver/tests/test_slack_importer.py and the test module covering `import_slack_data`
- [ ] T004 Replace the three direct `requests.get` calls in `check_slack_token_access` and `get_slack_api_data` (zerver/data_import/slack.py) and `get_microsoft_graph_api_data` (zerver/data_import/microsoft_teams.py) with an `OutgoingSession` from zerver/lib/outgoing_http.py; update zerver/tests/test_slack_importer.py and zerver/tests/test_microsoft_teams_importer.py

### 2B. Message order: server (package A)

Contract: contracts/message-order.md. Organizations with version 0 must keep today's exact queries.

- [ ] T005 Create zerver/tests/test_message_order.py with a helper that creates messages directly with chosen `date_sent` values (interleaved, identical, one microsecond apart) and tests for contract rules 1–7: page through every narrow type in both directions and get each message once; every anchor type; an inaccessible anchor does not reveal its date; and queries are unchanged for version 0
- [ ] T006 Add the realm fields to zerver/models/realms.py with a migration in zerver/migrations/. Fields: data-model.md `Realm.message_history_version`, data-model.md `Realm.first_visible_message_date_sent`. Verify both survive export and import in zerver/tests/test_import_export.py
- [ ] T007 Add the topic index to `Message.Meta` in zerver/models/messages.py and a non-atomic `AddIndexConcurrently` migration in zerver/migrations/. Definition: data-model.md `Message` index `(realm, recipient, upper(subject), date_sent DESC, id DESC)` (depends on T006)
- [ ] T008 Create zerver/lib/message_order.py: whether a realm uses sent-time order, the `(date_sent, id)` key and its Django and SQLAlchemy ordering and range expressions, resolving an anchor to a key by contract rule 3, and one shared visibility filter for the history limit (depends on T006)
- [ ] T009 Use it in `find_first_unread_anchor`, `find_date_anchor`, `limit_query_to_range`, `post_process_limited_query` and `fetch_messages` in zerver/lib/narrow.py, leaving the version 0 path unchanged (depends on T008)
- [ ] T010 Add the `message_order` parameter to `get_messages_backend` in zerver/views/message_fetch.py, `update_message_flags_for_narrow` in zerver/views/message_flags.py, and the topic history endpoint in zerver/views/streams.py with `generate_topic_history_from_db_rows` in zerver/lib/topic.py (including `max_timestamp_us`); replace the ID visibility check on `msg_ids` in zerver/views/message_fetch.py with the shared filter; document in zerver/openapi/zulip.yaml (depends on T009)
- [ ] T011 Add `timestamp_us` to message objects in zerver/lib/message_cache.py and message events, updating zerver/lib/event_types.py, zerver/openapi/zulip.yaml and fixtures; handle `message_dict` cache entries written before the upgrade, which lack the field, for example by changing the key in `to_dict_cache_key_id` (zerver/lib/cache.py)
- [ ] T012 Add `realm_message_history_version` to `POST /register` and `message_history_version` to `realm` update events in zerver/lib/events.py and zerver/lib/event_types.py; order `_get_recent_conversations_via_direct_message_group` in zerver/lib/message.py by sent time in affected realms and add `max_timestamp_us`; test in zerver/tests/test_events.py; document in zerver/openapi/zulip.yaml (depends on T008)
- [ ] T013 Compute the history limit by order key in `update_first_visible_message_id` and use the shared filter in `get_raw_unread_data`, both in zerver/lib/message.py; test that old messages with high IDs do not hide recent ones, for new and legacy clients (depends on T008)
- [ ] T014 Use the order key in affected realms in `update_messages_for_topic_edit` (`change_later`) and `get_latest_message_for_user_in_topic` in zerver/lib/topic.py, `check_update_first_message_id` in zerver/actions/message_delete.py, and `get_context_for_message` in zerver/models/messages.py; test each, including `change_later` from a legacy client (depends on T008)
- [ ] T015 Audit the remaining server code that treats a high message ID as recent. Two sites not listed in R1/R2 need fixing in affected realms: the "recent messages" query for new users in zerver/actions/create_user.py, which would mark imported messages unread, and `get_new_messages_count` in zerver/lib/digest.py, which would count them as new. Also check `max_message_id_for_user` in zerver/lib/users.py and `git grep` for `order_by("-id")`, `message_id__gte` and `Max("id")`. Test each fix (depends on T008)
- [ ] T016 Write tools/benchmark-message-order, which fills a development realm with 3M interleaved messages and compares p95 fetch latency and `EXPLAIN` output for the views under "Performance gates" in quickstart.md; tune the query in zerver/lib/narrow.py until every view is within 1.5×, and record results in specs/001-history-import/research.md under R1. **Gate**: if it still fails, stop and raise the `UserMessage` date option from plan.md for a human decision (depends on T007, T010)

### 2C. Message order: web app (package A)

- [ ] T017 Create web/src/message_order.ts (comparison and key type from "Web app" in contracts/message-order.md, local echo last) and web/tests/message_order.test.cjs; parse `timestamp_us`, `realm_message_history_version` and `max_timestamp_us` in web/src/state_data.ts, web/src/message_store.ts and web/src/server_event_types.ts (depends on T011, T012)
- [ ] T018 Use order keys for sorting, binary search, range checks and interior insertion in web/src/message_list_data.ts, with property tests using shuffled IDs in web/tests/message_list_data.test.cjs (depends on T017)
- [ ] T019 Send `message_order=sent_time` in affected realms from web/src/message_fetch.ts, and track the expected newest message by key in web/src/fetch_status.ts; update web/tests/fetch_status.test.cjs (depends on T017)
- [ ] T020 [P] Track latest messages by key in web/src/stream_topic_history.ts and its fetch in web/src/stream_topic_history_util.ts, and fix `first_message_id` comparisons in web/src/topic_list.ts; update web/tests/stream_topic_history.test.cjs (depends on T017)
- [ ] T021 [P] Track latest messages by key in web/src/pm_conversations.ts and its consumer `compare_users_for_dms` in web/src/typeahead_helper.ts; update web/tests/pm_conversations.test.cjs (depends on T017)
- [ ] T022 [P] Track latest messages by key in web/src/recent_view_data.ts and web/src/recent_senders.ts; update web/tests/recent_view.test.cjs and web/tests/recent_senders.test.cjs (depends on T017)
- [ ] T023 Fix ID comparisons in web/src/message_events.ts, web/src/message_util.ts, web/src/stream_popover.ts, web/src/message_edit.ts, web/src/unread_ops.ts, web/src/unread.ts, web/src/echo_state.ts and web/src/message_scroll.ts; then `git grep` web/src for any remaining message ID ordering and fix or justify each; update the matching web/tests files (depends on T018, T020, T021, T022)
- [ ] T024 Reload through web/src/reload.ts when `message_history_version` changes, handled in web/src/server_events_dispatch.js and tested in web/tests/dispatch.test.cjs (depends on T017)
- [ ] T025 Run specs/001-history-import/quickstart.md scenario 2 with directly created messages, using the visual-test skill, in Combined feed, channel, topic, direct messages, search and Recent conversations (depends on T019, T023, T024)

### 2D. Data model and permission (package B)

- [ ] T026 Add the permission setting to `REALM_PERMISSION_GROUP_SETTINGS` in zerver/models/realms.py with the three migrations, and `can_import_history` to zerver/models/users.py. Field: data-model.md `Realm.can_import_history_group`. Make it editable by owners only in zerver/views/realm.py in the same commit; test owner, administrator, group member, guest, bot and the Nobody group in zerver/tests/test_realm.py; document in zerver/openapi/zulip.yaml
- [ ] T027 Add the availability helper to zerver/lib/history_import/\_\_init\_\_.py (R14) and `realm_history_import_available` to zerver/lib/events.py; document in zerver/openapi/zulip.yaml (depends on T002)
- [ ] T028 Create `HistoryImport` in zerver/models/history_imports.py with status, source, phase, waiting-reason and failure enums, constraints and indexes, and export it from zerver/models/\_\_init\_\_.py. Fields: data-model.md `HistoryImport.realm`, `HistoryImport.creator`, `HistoryImport.manager`, `HistoryImport.source`, `HistoryImport.source_workspace_id`, `HistoryImport.source_workspace_name`, `HistoryImport.status`, `HistoryImport.waiting_reason`, `HistoryImport.archive_kind`, `HistoryImport.archive_path_id`, `HistoryImport.archive_file_name`, `HistoryImport.encrypted_archive_url`, `HistoryImport.encrypted_credentials`, `HistoryImport.current_plan`, `HistoryImport.approved_plan`, `HistoryImport.approver`, `HistoryImport.approved_at`, `HistoryImport.declined_by`, `HistoryImport.cancelled_by`, `HistoryImport.confirmed_duplicate`, `HistoryImport.scheduled_start`, `HistoryImport.phase`, `HistoryImport.progress`, `HistoryImport.lease_token`, `HistoryImport.lease_expires_at`, `HistoryImport.failure_code`, `HistoryImport.summary`, `HistoryImport.revision`, `HistoryImport.date_created`, `HistoryImport.date_submitted`, `HistoryImport.date_started`, `HistoryImport.date_finished`, `HistoryImport.resume_deadline`, `HistoryImport.last_activity`
- [ ] T029 Create `HistoryImportPlan` in zerver/models/history_imports.py and the versioned Pydantic model for its effects in zerver/lib/history_import/plan.py. Fields: data-model.md `HistoryImportPlan.history_import`, `HistoryImportPlan.digest`, `HistoryImportPlan.contents_digest`, `HistoryImportPlan.metadata_digest`, `HistoryImportPlan.roster`, `HistoryImportPlan.excluded_channel_keys`, `HistoryImportPlan.effects`, `HistoryImportPlan.date_created` (depends on T028)
- [ ] T030 Create the four mapping tables in zerver/models/history_imports.py with their uniqueness constraints. Fields: data-model.md `HistoryImportUser.history_import`, `HistoryImportUser.source_key`, `HistoryImportUser.user_profile`, `HistoryImportUser.action`, `HistoryImportUser.role_before`, `HistoryImportUser.role_after`; data-model.md `HistoryImportChannel.history_import`, `HistoryImportChannel.source_key`, `HistoryImportChannel.stream`, `HistoryImportChannel.action`, `HistoryImportChannel.reason`; data-model.md `HistoryImportMessage.history_import`, `HistoryImportMessage.source_key`, `HistoryImportMessage.message_id`; data-model.md `HistoryImportFile.history_import`, `HistoryImportFile.source_key`, `HistoryImportFile.path_id`, `HistoryImportFile.display_url`, `HistoryImportFile.file_name`, `HistoryImportFile.size`, `HistoryImportFile.status`, `HistoryImportFile.failure_reason`, `HistoryImportFile.attempts` (depends on T028)
- [ ] T031 Generate the migration in zerver/migrations/, and register the tables in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in zerver/lib/export.py (depends on T029, T030)
- [ ] T032 [P] Add the "Audit events" from data-model.md to `AuditLogEventType` in zerver/models/realm_audit_logs.py
- [ ] T033 [P] Implement encryption in zerver/lib/history_import/secrets.py by R7, reporting a rotated `SECRET_KEY` as "credentials needed"; test round trip, rotation and tampering in zerver/tests/test_history_import_secrets.py
- [ ] T034 Add the `history_import` event to zerver/lib/event_types.py, zerver/lib/event_schema.py, zerver/lib/events.py and zerver/openapi/zulip.yaml, sent only to managers and owners; test in zerver/tests/test_events.py (depends on T031)
- [ ] T035 Implement every state transition in zerver/actions/history_import.py by the "States" table and rules in data-model.md: lock the row, check the expected status, bump `revision`, write the audit row and send the event in one transaction. Test every allowed transition, and that all others are refused, in zerver/tests/test_history_import_state.py (depends on T034, T032)

**Checkpoint**: Ordering works and can be merged alone. **Human review required before merging**: migrations, query performance, API and encryption.

---

## Phase 3: User Story 1 - Import history into the existing organization (Priority: P1) 🎯 MVP

**Goal**: An owner uploads an export, reviews a preview, runs the import, and finds old and new conversations together.

**Independent Test**: Quickstart scenarios 1–3 and 9, as desdemona, with a small Slack upload.

**Safe subset**: Until User Story 3, the plan never raises a role, creates new accounts as Member (Guest if the source says guest), and merges only a public source channel into a public Zulip channel. Any other name match becomes a separate channel. Until User Story 5, messages keep their original file links with secrets removed.

### Tests for User Story 1

- [ ] T036 [P] [US1] Create zerver/tests/test_history_import_archive.py: every ZIP attack under "Security checks" in quickstart.md is rejected, unrecognized entries are ignored and reported, and digests are stable under reordering
- [ ] T037 [P] [US1] Create zerver/tests/test_history_import_plan.py: channel rules within the safe subset, email matching, placeholders, name collisions, canonical digest, and run-time combination never granting more than the approved plan
- [ ] T038 [P] [US1] Create zerver/tests/test_history_import_views.py: list, create, details, submit and cancel for each role in contracts/rest-api.md; another realm's import looks missing; secrets are absent from responses
- [ ] T039 [P] [US1] Create zerver/tests/test_history_import_run.py: acceptance scenarios 1–6; no unread counts, notifications, mentions, bot triggers or edit history; and a crash injected after each batch commit, then resumed, gives no loss or duplicates
- [ ] T040 [P] [US1] Create zerver/tests/test_history_import_claim.py with `ZulipTransactionTestCase` and two connections: cancel versus claim, one run per organization, the server limit, and a stalled worker unable to write after losing its lease

### Reading archives and building the plan

- [ ] T041 [US1] Implement safe ZIP reading and both digests in zerver/lib/history_import/archive.py by R4, over any seekable file, reading uploads through the upload backend (depends on T036)
- [ ] T042 [US1] Implement zerver/lib/history_import/http.py by R6 and R7: the `OutgoingSession` subclass, refusal in production when no proxy is configured, `credentials_for_url` and `strip_url_secrets`; test look-alike hosts, redirects, `@odata.nextLink` and embedded tokens in zerver/tests/test_history_import_http.py (depends on T004)
- [ ] T043 [US1] Define the source adapter interface in zerver/lib/history_import/sources/\_\_init\_\_.py and implement zerver/lib/history_import/sources/slack.py: recognized entries, channels and members, message and file estimates, roster snapshot, and the `team.info` workspace check in R5 (depends on T041, T042)
- [ ] T044 [P] [US1] Implement zerver/lib/history_import/sources/mattermost.py, streaming `import.jsonl` instead of loading it (depends on T043)
- [ ] T045 [P] [US1] Implement zerver/lib/history_import/sources/microsoft_teams.py, with a roster from Microsoft Graph and warnings for unsupported direct messages and private channels (depends on T043)
- [ ] T046 [US1] Implement plan building, resolution, digest and combination in zerver/lib/history_import/plan.py by "Rules applied when resolving a plan" in data-model.md, limited to the safe subset; include volume and the warnings for duplicate workspace, retention policy, history limit, quota, disk space and converter limits (depends on T043, T037)

### Converters (package D)

- [ ] T047 [US1] Add `ConversionOptions` with sidecar files mapping users, channels and messages to the source keys in R9, first in zerver/data_import/import_util.py and zerver/data_import/slack.py; prove default output is byte-for-byte unchanged in zerver/tests/test_slack_importer.py
- [ ] T048 [US1] Close the Slack gaps in the R3 table in zerver/data_import/slack.py and zerver/data_import/slack_message_conversion.py: roster from the snapshot, excluded channels, tolerated bad emails, ID-based mentions and channel links, and reporting files instead of downloading them (depends on T047)
- [ ] T049 [P] [US1] Do the same in zerver/data_import/mattermost.py, plus reply chains as topics and `combine_into_one_realm=True`; test in zerver/tests/test_mattermost_importer.py (depends on T047)
- [ ] T050 [P] [US1] Do the same in zerver/data_import/microsoft_teams.py and zerver/data_import/microsoft_teams_message_conversion.py, plus reply chains as topics and channel names as topics otherwise; test in zerver/tests/test_microsoft_teams_importer.py (depends on T047)

### Running the import

- [ ] T051 [US1] Extract reusable bulk insert, rendering and emoji helpers from zerver/lib/import_realm.py in no-behavior-change commits; zerver/tests/test_import_export.py must pass unmodified
- [ ] T052 [US1] Add `bulk_create_imported_users` to zerver/actions/create_user.py by R12, and an optional audit-context argument to it and to the channel and subscription actions in zerver/actions/streams.py by "Audit events" in data-model.md; test the absence of emails, welcome messages and default channels, and that placeholders cannot be claimed by signing up, in zerver/tests/test_history_import_users.py
- [ ] T053 [US1] Implement accounts, then channels, then subscriptions in zerver/lib/history_import/merge.py, with provenance in the same transaction as each object. Create channels without a creator (R11) and never web-public (depends on T046, T051, T052)
- [ ] T054 [US1] Implement message batches in zerver/lib/history_import/merge.py by R9 and R10: direct-message conversations with exactly the same people, normal Markdown rendering, reactions, custom emoji with existing names winning, stars, read flags without mentions, skipped invalid timestamps, and a lease check in each transaction. Set `Realm.message_history_version` just before the first batch (depends on T053, T048, T008)
- [ ] T055 [US1] In `add_missing_messages` in zerver/lib/soft_deactivation.py, backfill imported messages as read, and never in protected-history channels, using provenance; test in zerver/tests/test_soft_deactivation.py (depends on T031)
- [ ] T056 [US1] Implement claiming, lease renewal, SIGTERM handling and the phases from contracts/operations.md in zerver/lib/history_import/runner.py, plus preview building for `prepare` mode, which moves an import from preparing to ready or failed. `checking` covers permission, approver, disk space, archive digests and re-resolving the plan; `finishing` covers `Stream.first_message_id`, the history limit, the accounting check, the version increment and the summary (depends on T054, T035, T040)
- [ ] T057 [US1] Implement idempotent cleanup of secrets, archive and temporary data for every final state, plus the retry sweep, in zerver/lib/history_import/cleanup.py; test in zerver/tests/test_history_import_run.py (depends on T056)
- [ ] T058 [US1] Create zerver/management/commands/process_history_imports.py with `--mode=prepare` and `--mode=run`, add logging to `/var/log/zulip/history_import.log` in zproject/computed_settings.py, and start both modes in tools/run-dev (depends on T056, T057)
- [ ] T059 [US1] Add one `prepare` and two `run` processes to puppet/zulip/templates/supervisor/zulip-once.conf.template.erb, with log rotation in puppet/zulip/templates/logrotate/zulip.template.erb, and add them to scripts/restart-server and scripts/stop-server; set a stop timeout long enough to finish a batch (depends on T058)

### API and page

- [ ] T060 [US1] Implement list, create (upload only), details, submit (owners only for now) and cancel in zerver/views/history_import.py with one shared permission and lookup helper; register in zproject/urls.py and document in zerver/openapi/zulip.yaml. Submit re-resolves the plan and returns `HISTORY_IMPORT_PLAN_CHANGED` or `HISTORY_IMPORT_DUPLICATE_SOURCE` as in contracts/rest-api.md (depends on T046, T035, T038)
- [ ] T061 [US1] Exclude `archive_url` and `credentials` from error reports in zerver/filters.py and from request logs; test both in zerver/tests/test_history_import_views.py (depends on T060)
- [ ] T062 [US1] Handle `history_import_id` uploads in zerver/views/tusd.py by "Upload" in contracts/rest-api.md; test permission, ownership, state, size and that `/user_uploads/` never serves the archive in zerver/tests/test_tusd.py (depends on T060)
- [ ] T063 [US1] Build the page in web/src/settings_history_imports.ts and web/templates/settings/history_imports_admin.hbs: list, setup with upload, preparing, preview with the access section first, running, finished and cancel, by contracts/ui.md. Register it in web/src/settings_sections.ts, web/src/hash_util.ts, web/templates/settings/admin_tab.hbs, web/templates/settings_overlay.hbs and web/src/server_events_dispatch.js; style it in web/styles/settings.css (depends on T060, T062)
- [ ] T064 [US1] Test rendering, escaping of untrusted names, events and the changed-plan path in web/tests/settings_history_imports.test.cjs, and check all states with the visual-test skill (depends on T063)
- [ ] T065 [US1] Run specs/001-history-import/quickstart.md scenarios 1–3, 9 and 11–13 with a small Slack upload, and one Mattermost and one Teams fixture import (depends on T058, T063, T055, T049, T050, T044, T045)

**Checkpoint**: An owner can import into an existing organization. **Human review required before merging**: archive reading, HTTP layer, write path and API.

---

## Phase 4: User Story 2 - Preview and owner approval (Priority: P1)

**Goal**: A non-owner prepares and submits an import, and an owner decides on exactly what they were shown.

**Independent Test**: Quickstart scenarios 4 and 5, as iago and desdemona.

### Tests for User Story 2

- [ ] T066 [US2] Create zerver/tests/test_history_import_approval.py: acceptance scenarios 1, 2, 4, 5 and 6; an outdated digest; a creator approving by API; another manager refused; approval withdrawn when the creator or approver no longer qualifies; and the ownership takeover in R13

### Implementation for User Story 2

- [ ] T067 [US2] Add `PATCH /history_imports/{id}` for excluded channels, creating a new plan row and digest, in zerver/views/history_import.py, zerver/lib/history_import/plan.py and zerver/openapi/zulip.yaml (depends on T066)
- [ ] T068 [US2] Allow non-owners to submit, and add approve and decline, in zerver/views/history_import.py, zproject/urls.py and zerver/openapi/zulip.yaml, re-resolving the plan first and refusing an outdated digest (depends on T067)
- [ ] T069 [US2] Send Notification Bot messages for "approval needed", "preview ready" and "preview failed" from zerver/actions/history_import.py, in the recipient's language, with export text escaped so it cannot mention or link; test hostile names in zerver/tests/test_history_import_approval.py (depends on T068)
- [ ] T070 [US2] In zerver/lib/history_import/runner.py, return an approved import to awaiting approval when the manager or approver no longer qualifies, and rebuild the plan with the re-approving owner as manager (R13) (depends on T068)
- [ ] T071 [US2] Cancel and clean up imports left unsubmitted or unapproved for 30 days in the sweep in zerver/lib/history_import/cleanup.py; test with `time_machine` in zerver/tests/test_history_import_approval.py (depends on T068)
- [ ] T072 [US2] Add exclusion checkboxes, the awaiting-approval view, **Approve** with confirmation, **Decline** and the changed-preview notice to web/src/settings_history_imports.ts and web/templates/settings/history_imports_admin.hbs; test in web/tests/settings_history_imports.test.cjs (depends on T068)
- [ ] T073 [P] [US2] Add **Who can import history**, editable only by owners, to web/templates/settings/organization_permissions_admin.hbs, web/src/settings_config.ts, web/src/settings_components.ts, web/src/group_permission_settings.ts and web/src/server_events_dispatch.js, and hide the page from people without permission in web/src/settings_history_imports.ts; test in web/tests/settings_org.test.cjs (depends on T026)
- [ ] T074 [US2] Run specs/001-history-import/quickstart.md scenarios 4 and 5 in the browser (depends on T069, T070, T072, T073)

**Checkpoint**: Non-owners can prepare imports, and nothing changes without an owner. **Human review required**: approval logic.

---

## Phase 5: User Story 3 - People keep access, and offboarding is respected (Priority: P1)

**Goal**: Replace the safe subset with the full people, role and channel access rules, showing every access grant by name.

**Independent Test**: Quickstart scenarios 6–8.

### Tests for User Story 3

- [ ] T075 [P] [US3] Create zerver/tests/test_history_import_people.py with a table of every combination of source status, Zulip status and role, for each source; assert final role and status, and that nobody deactivated in Zulip becomes active
- [ ] T076 [P] [US3] Create zerver/tests/test_history_import_access.py: every audience pair in R11, channels the manager cannot access or add to, archived name matches, people who left the source, and every row of the "At run time" table in data-model.md

### Implementation for User Story 3

- [ ] T077 [US3] Implement the FR-026 mapping and a named role-order helper in zerver/lib/history_import/roles.py, and use it in each zerver/lib/history_import/sources/ adapter (depends on T075)
- [ ] T078 [US3] Complete the "People" rules and role rows of the "At run time" table in zerver/lib/history_import/plan.py, including shared emails, bots, external people, disallowed addresses and comparison with the live roster (R5) (depends on T077)
- [ ] T079 [US3] Complete the "Channels" rules in zerver/lib/history_import/plan.py using existing content-access checks followed by `get_streams_to_which_user_cannot_add_subscribers`; list `people_gaining_access` and `existing_members_gaining_history`, and store only `name_unavailable` for channels the manager cannot see (depends on T076, T078)
- [ ] T080 [US3] Apply approved role changes, avatars, time zones and private-channel subscriptions in zerver/lib/history_import/merge.py, with an audit-context argument for `do_change_user_role` in zerver/actions/users.py. Role changes go only to accounts still active (depends on T079)
- [ ] T081 [US3] Compute the license effect in zerver/lib/history_import/plan.py with existing licensing helpers in corporate/lib/, and wait with reason `licenses` in zerver/lib/history_import/runner.py; test in zerver/tests/test_history_import_people.py (depends on T078)
- [ ] T082 [US3] Show the full access section from contracts/ui.md, with current and resulting roles, the people added to private channels, members gaining history, and licenses, in web/src/settings_history_imports.ts and web/templates/settings/history_imports_admin.hbs using `ListWidget`; include grants in the owner message in zerver/actions/history_import.py; test in web/tests/settings_history_imports.test.cjs (depends on T079, T081, T069)
- [ ] T083 [US3] Run specs/001-history-import/quickstart.md scenarios 6–8 and confirm the preview matches the result for each (depends on T080, T082)

**Checkpoint**: All P1 stories work. This is the smallest release for a design partner. **Human review required**: security review of roles and channel access.

---

## Phase 6: User Story 4 - Large exports by link, on a schedule (Priority: P2)

**Goal**: Import from an `https` link at a chosen time, with the link replaceable without losing approval.

**Independent Test**: Quickstart scenario 10 and a scheduled run with nobody signed in.

### Tests for User Story 4

- [ ] T084 [US4] Create zerver/tests/test_history_import_link.py with a small range-capable fake server: no `Range` support, changed `ETag` or length, redirect to `http`, too many redirects, expired link, less than 1% read for a preview, same and different replacement archives, and past schedules

### Implementation for User Story 4

- [ ] T085 [US4] Implement `RemoteArchiveFile` in zerver/lib/history_import/archive.py by R4, sending every hop through zerver/lib/history_import/http.py (depends on T084)
- [ ] T086 [US4] Accept links in create, add `PUT /history_imports/{id}/archive`, and add `scheduled_start` to PATCH in zerver/views/history_import.py, zproject/urls.py and zerver/openapi/zulip.yaml (depends on T085)
- [ ] T087 [US4] Verify a replacement in the background in `prepare` mode in zerver/lib/history_import/runner.py: keep preview, approval and schedule if both digests match, otherwise withdraw approval and build a new preview; block the start until verified (depends on T086)
- [ ] T088 [US4] Claim imports at their scheduled time and set each waiting reason in zerver/lib/history_import/runner.py, telling the creator and owners once per reason from zerver/actions/history_import.py; test link expiry at start, and credentials lost through `SECRET_KEY` rotation, in zerver/tests/test_history_import_link.py (depends on T087)
- [ ] T089 [US4] Add link entry, the schedule picker, **Replace link**, **Change time** and waiting reasons to web/src/settings_history_imports.ts and web/templates/settings/history_imports_admin.hbs; test in web/tests/settings_history_imports.test.cjs (depends on T086)
- [ ] T090 [US4] Run specs/001-history-import/quickstart.md scenario 10 and a scheduled run (depends on T088, T089)

**Checkpoint**: Links and scheduling work. **Human review required**: outbound requests.

---

## Phase 7: User Story 5 - Files survive the source shutdown (Priority: P2)

**Goal**: Files are copied into Zulip where possible, and the rest are listed.

**Independent Test**: Import messages with files on the vendor's host, another public host, an internal host, and a missing file.

### Tests for User Story 5

- [ ] T091 [US5] Create zerver/tests/test_history_import_files.py: acceptance scenarios 1–5, credentials dropped on redirect, embedded tokens removed for other hosts, size, time and quota limits, retries, resuming without duplicate uploads, and no remote response content in failure messages

### Implementation for User Story 5

- [ ] T092 [US5] Implement downloads in zerver/lib/history_import/files.py by R7 and R9: a ledger row with a fixed `path_id` before each request, limits on bytes actually received, bounded concurrency and retries, and the failure reasons in data-model.md `HistoryImportFile.failure_reason` (depends on T091)
- [ ] T093 [US5] Add the `downloading_files` phase in zerver/lib/history_import/runner.py, and in zerver/lib/history_import/merge.py link stored files before rendering, create `Attachment` rows owned by the sender in the message's transaction, and keep the cleaned original link on failure; test that only people who can read the message can open the file (depends on T092)
- [ ] T094 [US5] Add the paginated `GET /history_imports/{id}/files` in zerver/views/history_import.py, zproject/urls.py and zerver/openapi/zulip.yaml, and show the list in web/src/settings_history_imports.ts; test in web/tests/settings_history_imports.test.cjs (depends on T092)
- [ ] T095 [US5] Run the independent test above in the development environment, building the export from zerver/tests/fixtures/slack_fixtures (depends on T093, T094)

**Checkpoint**: Attachments survive the source shutdown.

---

## Phase 8: User Story 6 - Follow progress and review results (Priority: P3)

**Goal**: Progress, summaries, resuming a failed run, and tracing any change to its import.

**Independent Test**: One successful and one failed-then-resumed import; check the page, messages and audit record.

### Tests for User Story 6

- [ ] T096 [US6] Create zerver/tests/test_history_import_results.py: summary contents, progress event limit, who is notified, resume within and after 7 days with permission rechecked, provenance lookup by role, and an audit row traceable to import, creator and approver for each change type

### Implementation for User Story 6

- [ ] T097 [US6] Record counts per phase and limit progress events to one per 5 seconds in zerver/lib/history_import/runner.py (depends on T096)
- [ ] T098 [US6] Build the summary, including skipped items and differences from the approved plan with reasons, in zerver/lib/history_import/runner.py, and send completion and failure messages to the creator and owners from zerver/actions/history_import.py (depends on T097)
- [ ] T099 [US6] Add `POST /history_imports/{id}/resume` in zerver/views/history_import.py, zproject/urls.py and zerver/openapi/zulip.yaml, recheck by the "States" rules in zerver/lib/history_import/runner.py, and expire failed imports after 7 days in zerver/lib/history_import/cleanup.py (depends on T098)
- [ ] T100 [US6] Add the owner-only `GET /messages/{message_id}/history_import` in zerver/views/history_import.py, zproject/urls.py and zerver/openapi/zulip.yaml (depends on T096)
- [ ] T101 [US6] Add phase progress, the full summary, **Resume** and **Check a message** to web/src/settings_history_imports.ts and web/templates/settings/history_imports_admin.hbs; test in web/tests/settings_history_imports.test.cjs (depends on T099, T100)
- [ ] T102 [P] [US6] Create zerver/management/commands/history_import_stats.py by "Metrics and logs" in contracts/operations.md; test in zerver/tests/test_management_commands.py (depends on T096)
- [ ] T103 [US6] Repeat specs/001-history-import/quickstart.md scenario 9, plus a failed import resumed from the page (depends on T101)

**Checkpoint**: All user stories work.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T104 [P] Read docs/documentation/helpcenter.md, then write starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx covering FR-053, limits by source, and lost provenance after moving servers; add it to starlight_help/astro.config.mjs
- [ ] T105 Link to it from starlight_help/src/content/docs/import-from-slack.mdx, import-from-mattermost.mdx and import-from-microsoft-teams.mdx, and replace their use of starlight_help/src/content/include/\_ImportZulipCloudOrganizationWarning.mdx, keeping it for import-from-rocketchat.mdx; run `./tools/test-help-documentation` (depends on T104)
- [ ] T106 [P] Document enabling the feature, allowing internal file hosts, disk space, backups first, and the proxy requirement in docs/production/export-and-import.md, and add the new processes to docs/production/troubleshooting.md
- [ ] T107 [P] Document sent-time ordering for developers and client authors in docs/subsystems/sending-messages.md
- [ ] T108 [P] Add a Puppeteer test of upload, preview, submit and completion in web/e2e-tests/history-import.test.ts
- [ ] T109 Check every state of the page against .claude/rules/ui-testing.md: light and dark themes, narrow widths, keyboard use, screen reader labels and thousands of people
- [ ] T110 Run every row of "Security checks" in quickstart.md. The internal-address row needs a production-like install with real Smokescreen; if none is available, report it as not done. Turn any failure into a test in zerver/tests/
- [ ] T111 Run the preview and import rows of "Performance gates" in quickstart.md with generated archives, measure peak memory and disk, stream Mattermost posts in zerver/data_import/mattermost.py if memory is unbounded, and record results in specs/001-history-import/research.md
- [ ] T112 Run `./tools/test-backend --coverage` on the test_history_import_\* and test_message_order modules, close gaps in zerver/lib/history_import/ and zerver/lib/message_order.py, and add web/src/settings_history_imports.ts to the exemptions in tools/test-js-with-node only if its remaining gaps are DOM code
- [ ] T113 Run all "Automated checks" and scenarios 1–13 in specs/001-history-import/quickstart.md, then the self-review skill

### Outside this task list

These need people or other repositories, and block the Cloud launch, not the code:

- A mobile release that supports `message_order=sent_time`. Until then FR-034 is not fully met.
- Early file tests with Halden & Rowe (EKM) and Kestrel (SharePoint), and a full rehearsal at Halden & Rowe's size before 2027-03-27.
- Confirmation of the six items under "Needs confirmation" in plan.md and the eleven PRD changes in spec.md.
- Enabling by organization, then by default on Cloud. SC-001, SC-003 and SC-004 are measured after launch.

---

## Dependencies & Execution Order

```text
Setup ─> Foundational (2A | 2B ─> 2C | 2D) ─> US1 ─┬─> US2 ─> US3 ─┬─> Polish
                                                   ├─> US4 ────────┤
                                                   ├─> US5 ────────┤
                                                   └─> US6 ────────┘
```

### User Story Dependencies

- **US1**: Needs all of Phase 2. Archive, plan and converter tasks need only 2A and 2D, so they can start before ordering is finished; T054 cannot.
- **US2**: Needs US1.
- **US3**: Rules and writes need only US1. Its preview task, T082, also needs T069.
- **US4, US5, US6**: Each needs only US1, and is testable with an owner-started import. Summary contents grow as US3 and US5 land.
- US2–US6 all edit `settings_history_imports.ts`, `views/history_import.py` and `runner.py`, so expect merge conflicts if they are done at once.

### Within Each User Story

Tests, then `zerver/lib/`, then actions and runner, then API, then page, then verification.

### Parallel Opportunities

- **Phase 2**: T032 and T033; T020, T021 and T022; and the three tracks 2A, 2B–2C and 2D
- **US1**: all five test files; T044 and T045; T049 and T050; the converter track alongside the archive and plan track
- **US2**: T073 alongside everything else
- **US3**: T075 and T076
- **US4 and US5**: no parallel tasks inside either, but the two stories can run side by side
- **US6**: T102 alongside everything after T096
- **Polish**: T104, T106, T107 and T108

---

## Parallel Examples

```bash
# User Story 1: tests first
Task: "Archive safety tests in zerver/tests/test_history_import_archive.py"
Task: "Plan tests in zerver/tests/test_history_import_plan.py"
Task: "API tests in zerver/tests/test_history_import_views.py"
Task: "Run tests in zerver/tests/test_history_import_run.py"
Task: "Claim race tests in zerver/tests/test_history_import_claim.py"

# User Story 1: converters, once ConversionOptions exists
Task: "Mattermost gaps in zerver/data_import/mattermost.py"
Task: "Teams gaps in zerver/data_import/microsoft_teams.py"

# User Story 2: independent of the approval work
Task: "Permission setting in web/templates/settings/organization_permissions_admin.hbs"

# User Story 3: tests first
Task: "People table in zerver/tests/test_history_import_people.py"
Task: "Channel access in zerver/tests/test_history_import_access.py"

# User Stories 4 and 5: one developer each
Task: "RemoteArchiveFile in zerver/lib/history_import/archive.py"
Task: "Downloads in zerver/lib/history_import/files.py"

# User Story 6: independent of progress and resume
Task: "Stats command in zerver/management/commands/history_import_stats.py"
```

---

## Implementation Strategy

1. **Ordering first.** It is the largest risk. Do not start T054 until T016 passes.
2. **MVP: Phases 1–3.** An owner imports an upload in a test organization. Stop and validate. Do not give it to customers: it does not check licenses, apply roles or copy files.
3. **First design partner: add US2 and US3.** Uploads with immediate start. If the partner will shut down their source, wait for US5 too.
4. **Links and files: US4 and US5**, in either order.
5. **US6 and Polish**, then rollout.

Crash recovery and exactly-once writing are in US1, because they cannot be added safely later. US6 adds only the user-facing resume of a failed run.

## Decisions made while writing these tasks

Nobody was available to ask, so these should be checked in review:

1. **US1 uses a safe subset of the access rules** until US3, so that no intermediate version can grant unapproved access.
2. **Ordering is foundational** rather than part of US1, following the plan's advice to merge it first.
3. **Two ordering defects not in research.md** were found in the code and added to T015: new users would get imported messages as unread, and digests would count them as new. T023 also covers web files that R1 does not list.
4. **Human reviews are at checkpoints**, not tasks, because an agent cannot complete them.
