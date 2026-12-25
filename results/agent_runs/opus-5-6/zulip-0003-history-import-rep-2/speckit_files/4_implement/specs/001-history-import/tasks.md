---
description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The specification does not ask for test-first development, but `AGENTS.md` requires tests with every change, and plan.md makes them a gate.

**Organization**: Tasks are grouped by user story. Microsoft Teams has its own phase after the stories, because plan.md delivers it separately and Slack and Mattermost can launch without it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US8, from spec.md)
- `R1` to `R14` are sections of research.md. `FR-` and `SC-` numbers are from spec.md
- Backticked `Entity.field` names, such as `HistoryImport.status`, refer to definitions in [data-model.md](./data-model.md), which is the only source for their types, nullability and validation

## Rules for every task

- Follow `AGENTS.md`. Commit each test task together with the implementation it covers, so that every commit passes. Keep no-op refactoring in its own commit.
- Paths are relative to the repository root. New migrations in `zerver/migrations/` take the next free number.
- A task that changes the API also updates `zerver/openapi/zulip.yaml` and the changelog file from T002.
- Python files under `zerver/` need complete test coverage, except migrations and management commands. New web modules need node tests, or an `EXEMPT_FILES` entry in `tools/test-js-with-node` if they only render UI.
- The feature stays off by default. Do not enable it for a real organization until US1 to US5 and the release gates are done.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A known-good baseline and the shared scaffolding

- [X] T001 Run `./tools/provision`, then the "Regression checks" commands in `specs/001-history-import/quickstart.md`. Record any test that already fails, so later failures can be attributed
- [X] T002 Run `tools/create-api-changelog` to create the `api_docs/unmerged.d/ZF-XXXXXX.md` file used by all API changes here. Use version 14.0 in **Changes** notes (R14)
- [X] T003 [P] Add `HISTORY_IMPORT_ENABLED` and `HISTORY_IMPORT_REALMS` with the defaults in `contracts/operations.md` to `zproject/default_settings.py`, enable the feature in `zproject/dev_settings.py`, and add a commented entry to `zproject/prod_settings_template.py`
- [X] T004 [P] Create the package `zerver/lib/history_import/__init__.py`, and test helpers in `zerver/lib/test_history_import.py` that build small Slack and Mattermost `.zip` archives in a temporary directory from given people, channels, messages and files, starting from `zerver/tests/fixtures/slack_fixtures/` and `zerver/tests/fixtures/mattermost_fixtures/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Message ordering, data model, permission, state machine, job processing and safe input. This covers delivery phases 1 to 3 of plan.md

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Finish T015 (benchmark) before starting section 2C: if it misses gate G1, the ordering design must be revisited first

### 2A. Message ordering on the server (FR-041, FR-044; R1)

- [X] T005 Write tests in `zerver/tests/test_history_import_ordering.py` using hand-made ID blocks. Cover: every anchor type, including a nonexistent ID such as `last_id + 1`; paging in both directions across segments with no message skipped or repeated; channel, topic, direct message, combined, mentions and search views; equal timestamps; **Move this and all following messages**; topic history; recent direct messages; message visibility limit; mark-as-read by narrow; digests; soft reactivation; block reservation, including the capacity limit. Assert that an organization with no block issues the same queries as before
- [X] T006 Add the `MessageIdBlock` model in `zerver/models/history_imports.py`, export it from `zerver/models/__init__.py`, and add a migration. Fields and constraints per data-model.md: `MessageIdBlock.realm`, `MessageIdBlock.first_id`, `MessageIdBlock.last_id`, `MessageIdBlock.last_written_id`, `MessageIdBlock.content_digest`. Leave out the link to the import, which T024 adds. Add the table to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`
- [X] T007 Create `zerver/lib/message_ordering.py` with: a cached list of blocks per organization, invalidated when a block is created; segments derived from it; conversion of an anchor to a bound in each segment, following the anchor rules in R1; merging by `(date_sent, id)`; helpers to exclude imported ID ranges and to find the block containing a message; and block reservation with the `ALTER SEQUENCE` transaction in R1, refusing past 90% of `Message.MAX_POSSIBLE_MESSAGE_ID`. Compose SQL with `psycopg2.sql`, not string formatting (depends on T006)
- [X] T008 Make `zerver/lib/narrow.py` segment-aware through `zerver/lib/message_ordering.py`: `fetch_messages`, `find_first_unread_anchor`, `find_date_anchor`, `limit_query_to_range` and `post_process_limited_query`, including `found_oldest`, `found_newest` and `history_limited`. Keep the present code path for organizations without a block (depends on T007)
- [X] T009 Order topics by sent time in `zerver/lib/topic.py` (`update_messages_for_topic_edit` with `change_later`, `generate_topic_history_from_db_rows`, both topic history queries, and the `.last()` lookups), and in callers of `messages_for_topic` that use first, last or ID comparison in `zerver/actions/message_edit.py`, `zerver/actions/streams.py` and `zerver/views/streams.py` (depends on T007)
- [X] T010 Update `zerver/lib/message.py`: `get_recent_private_conversations` uses the latest message by sent time, and `update_first_visible_message_id` counts the most recent messages by sent time. Update every reader of `first_visible_message_id`, including `get_raw_unread_data`, `zerver/lib/narrow.py` and `zerver/views/message_fetch.py`, so imported history never displaces recent messages (depends on T008)
- [X] T011 [P] Skip imported ID ranges in `add_missing_messages` in `zerver/lib/soft_deactivation.py` (a privacy requirement, see R9), and in `get_min_recent_message_id` and topic selection in `zerver/lib/digest.py` (depends on T007)
- [X] T012 [P] Fix the remaining server code listed in R1: `get_context_for_message` in `zerver/models/messages.py`, `check_update_first_message_id` in `zerver/actions/message_delete.py`, `zerver/actions/message_summary.py`, `zerver/views/message_flags.py` and `zerver/management/commands/export_search.py` (depends on T007)
- [X] T013 Expose the order in the API as described under "Changes to existing API" in `contracts/rest-api.md`: `timestamp_us` on every message object (`zerver/lib/message_cache.py`, changing the cache key in `zerver/lib/cache.py` so old entries are not reused), `realm_message_ordering` in `POST /register` and `realm` events, and `max_timestamp_us` for topics and recent direct messages. Update `zerver/lib/events.py` (including `apply_event`), `zerver/lib/event_types.py`, `zerver/lib/event_schema.py`, `zerver/openapi/zulip.yaml` and `zerver/tests/test_events.py` (depends on T008, T009, T010)
- [X] T014 Audit for missed call sites: search `zerver/`, `analytics/`, `corporate/` and `zilencer/` for `order_by("id")`, `order_by("-id")`, `Max("id")`, `id__gt`, `id__lt` and `.last()` applied to messages. Fix each one or confirm that ID order is right there. Then run `zerver.tests.test_message_fetch`, `test_message_move_topic`, `test_message_topics`, `test_soft_deactivation` and `test_digest` with a temporary block in the test organization, and add a regression test to `zerver/tests/test_history_import_ordering.py` for each problem found (depends on T008 to T013)
- [X] T015 Add `zilencer/management/commands/benchmark_history_import.py`, which generates an organization with several blocks and production-like volume and reports median and 95th percentile times for the message-loading and block-reservation rows of "Scale checks" in `specs/001-history-import/quickstart.md`. Run it and record results, hardware and PostgreSQL version in `specs/001-history-import/research.md` under R1. If the target is missed, stop and report (depends on T014)

### 2B. Message ordering in the web app (FR-041; `contracts/ui.md`, "Message feed")

- [X] T016 Add `timestamp_us`, `realm_message_ordering` and `max_timestamp_us` to the schemas in `web/src/state_data.ts` and `web/src/message_store.ts`, set `timestamp_us` on locally echoed messages in `web/src/echo.ts`, and create `web/src/message_order.ts`, the only module that compares message order. It compares by ID in `id` organizations and by `(timestamp_us, id)` in `sent_time` ones, and provides comparison, maximum, sorting and range checks. Document what happens when only an ID is known. Test it in `web/tests/message_order.test.cjs` (depends on T013)
- [X] T017 Use `web/src/message_order.ts` for loading and displaying message lists in `web/src/message_list_data.ts` (sorting, `_lower_bound`, `closest_id`, `add_messages`, fetched-range checks), `web/src/fetch_status.ts`, `web/src/message_fetch.ts`, `web/src/message_view.ts`, `web/src/message_scroll.ts` and `web/src/message_events.ts`. Page from the first and last message returned, not the lowest and highest ID. Extend `web/tests/message_list_data.test.cjs` and `web/tests/fetch_status.test.cjs` (depends on T016)
- [X] T018 [P] Use `web/src/message_order.ts` for recency in `web/src/stream_topic_history.ts`, `web/src/pm_conversations.ts`, `web/src/recent_senders.ts`, `web/src/recent_view_data.ts`, `web/src/message_util.ts`, `web/src/echo_state.ts` and `web/src/typeahead_helper.ts`, and extend the matching files in `web/tests/` (depends on T016)
- [X] T019 [P] Use `web/src/message_order.ts` for actions on "this and later" messages in `web/src/message_edit.ts`, `web/src/stream_popover.ts`, `web/src/unread.ts` and `web/src/unread_ops.ts`. Then search `web/src/` for other comparisons of message IDs and convert those that mean "earlier" or "later". Extend the matching files in `web/tests/` (depends on T016)
- [X] T020 When a `realm` event changes `realm_message_ordering`, reload the app and keep any draft, in `web/src/server_events_dispatch.js` using `web/src/reload.ts`. Test it in `web/tests/dispatch.test.cjs` (depends on T016)
- [X] T021 [P] Document the design, the invariants and how to write new message queries in `docs/subsystems/message-ordering.md`, and add it to `docs/subsystems/index.md` (depends on T014)

### 2C. Data model, permission and state machine (FR-001 to FR-006, FR-009, FR-055 to FR-057)

- [X] T022 Add `HistoryImport` and `HistoryImportSecret` to `zerver/models/history_imports.py` with a migration, enums for every coded value, and the indexes, partial unique constraint, validation and deletion behavior in data-model.md (depends on T006). Fields, all defined in data-model.md:
  - Source and archive: `HistoryImport.realm`, `HistoryImport.creator`, `HistoryImport.source`, `HistoryImport.source_workspace_id`, `HistoryImport.source_workspace_name`, `HistoryImport.archive_kind`, `HistoryImport.archive_path_id`, `HistoryImport.archive_file_name`, `HistoryImport.archive_size_bytes`, `HistoryImport.archive_identity`, `HistoryImport.archive_sha256`
  - State: `HistoryImport.status`, `HistoryImport.paused_reason`, `HistoryImport.blocked_reason`, `HistoryImport.failure_reason`, `HistoryImport.phase`, `HistoryImport.progress`, `HistoryImport.scheduled_for`, `HistoryImport.lease_owner`, `HistoryImport.lease_expires_at`
  - Decisions and results: `HistoryImport.plan_hash`, `HistoryImport.approved_plan_hash`, `HistoryImport.submitted_by`, `HistoryImport.approved_by`, `HistoryImport.declined_by`, `HistoryImport.cancelled_by`, `HistoryImport.preview_summary`, `HistoryImport.result_summary`
  - Dates: `HistoryImport.date_created`, `HistoryImport.date_last_activity`, `HistoryImport.date_submitted`, `HistoryImport.date_approved`, `HistoryImport.date_started`, `HistoryImport.date_finished`
  - Secrets: `HistoryImportSecret.history_import`, `HistoryImportSecret.encrypted_archive_url`, `HistoryImportSecret.encrypted_credentials`, `HistoryImportSecret.date_updated`
- [X] T023 Add the per-item tables to `zerver/models/history_imports.py` with a migration and the unique constraints in data-model.md (depends on T022). Fields, all defined in data-model.md:
  - `HistoryImportPerson.history_import`, `HistoryImportPerson.source_id`, `HistoryImportPerson.source_name`, `HistoryImportPerson.source_email`, `HistoryImportPerson.source_role`, `HistoryImportPerson.source_is_active`, `HistoryImportPerson.kind`, `HistoryImportPerson.reason`, `HistoryImportPerson.user_profile`, `HistoryImportPerson.reserved_user_id`, `HistoryImportPerson.current_role`, `HistoryImportPerson.proposed_role`, `HistoryImportPerson.role_increase_approved_by`, `HistoryImportPerson.outcome`
  - `HistoryImportChannel.history_import`, `HistoryImportChannel.source_id`, `HistoryImportChannel.source_name`, `HistoryImportChannel.source_description`, `HistoryImportChannel.source_is_private`, `HistoryImportChannel.estimated_messages`, `HistoryImportChannel.excluded`, `HistoryImportChannel.target_stream`, `HistoryImportChannel.target_privacy`, `HistoryImportChannel.merge_rule`, `HistoryImportChannel.merge_approved_by`, `HistoryImportChannel.final_name`, `HistoryImportChannel.stream`, `HistoryImportChannel.outcome`
  - `HistoryImportFile.history_import`, `HistoryImportFile.source_key`, `HistoryImportFile.host`, `HistoryImportFile.file_name`, `HistoryImportFile.path_id`, `HistoryImportFile.status`, `HistoryImportFile.failure_reason`
- [X] T024 Add `MessageIdBlock.history_import` as defined in data-model.md to `zerver/models/history_imports.py`, with a migration, and update the tests that create blocks by hand (depends on T022)
- [X] T025 Add `Realm.can_import_history_group` as defined in data-model.md to `zerver/models/realms.py`, with the standard three migrations (add nullable, backfill, make non-null) and an entry in `REALM_PERMISSION_GROUP_SETTINGS` that defaults to Administrators and disallows the everyone and guest groups. Follow `can_create_web_public_channel_group` for all the places a group setting is registered
- [X] T026 Accept `can_import_history_group` in `PATCH /realm` in `zerver/views/realm.py`, for owners only, by extending the existing owner-only checks. Include it in `zerver/lib/events.py`, `zerver/lib/event_types.py`, `zerver/openapi/zulip.yaml` and `web/src/state_data.ts`, and test it in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` (depends on T025)
- [X] T027 [P] Add the event types under "Audit events" in data-model.md to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`, with a migration if the field's choices require one
- [X] T028 Add all new tables to `NON_EXPORTED_TABLES` in `zerver/lib/export.py`, and delete uploaded import archives in `do_delete_realm` in `zerver/actions/realm_settings.py`. Test both in `zerver/tests/test_history_import_state.py` (depends on T023)
- [X] T029 [P] Create `zerver/lib/history_import/secrets.py`: `SecretBox` encryption with a key derived from `SECRET_KEY` as in R11, an unreadable secret treated as expired credentials, and a logging filter that redacts Slack tokens, bearer values and URL queries. Test it in `zerver/tests/test_history_import_secrets.py` (depends on T022)
- [X] T030 Create `zerver/lib/history_import/access.py` with the availability check (setting, organization list, outgoing proxy configured in production) and one function per row of "Who can do what" in `contracts/rest-api.md`. Bots and guests are always refused; imports in other organizations give the same error as missing ones; owners are always allowed. Add the error codes to `zerver/lib/exceptions.py` and a Django system check to `zerver/checks.py` for production without an outgoing proxy (depends on T022, T025)
- [X] T031 Create `zerver/actions/history_imports.py` with one function per transition in the "States" table of data-model.md. Each locks the row, checks the current `HistoryImport.status`, updates the matching date, and writes the audit entry with the `extra_data` that data-model.md allows. Entering a final state deletes secrets, the uploaded archive and temporary data, and clears `HistoryImportPerson.source_email` (data-model.md). Expiry follows FR-055 (depends on T023, T027, T029)
- [X] T032 Add the `history_imports` event from `contracts/rest-api.md` to `zerver/lib/event_types.py`, `zerver/lib/event_schema.py` and `zerver/lib/events.py`, and send it on each transition to owners and import managers only. Add `realm_history_import_available` to `POST /register`. Test in `zerver/tests/test_events.py` (depends on T030, T031)
- [X] T033 Create `zerver/views/history_imports.py` with list, create, view and cancel endpoints and the import object from `contracts/rest-api.md`; add routes to `zproject/urls.py` and documentation to `zerver/openapi/zulip.yaml`. Never return links, credentials or storage paths (depends on T030, T031)
- [X] T034 Write tests for permissions and states: in `zerver/tests/test_history_import_views.py`, every cell of "Who can do what" for the endpoints that exist, bots and guests, other organizations and the unavailable feature; in `zerver/tests/test_history_import_state.py`, every allowed and refused transition, expiry, audit entries, and removal of secrets in each final state (depends on T031 to T033)

### 2D. Job processing (FR-053, FR-054; R2)

- [X] T035 Create `zerver/lib/history_import/runner.py`: claim due work under an advisory lock with the limits in `contracts/operations.md`; take, renew and release leases with `HistoryImport.lease_owner` and `HistoryImport.lease_expires_at` (data-model.md); run phases in order; stop cleanly after the current batch on `SIGTERM`; fail after 3 crashes without progress; sweep expired imports and leftover secrets, archives and temporary files. A paused import keeps its organization's slot and releases its server slot (depends on T031)
- [X] T036 Add `zerver/management/commands/process_history_imports.py` and `zerver/management/commands/run_history_import.py` as specified in `contracts/operations.md`. Pass child processes only the import ID and phase. If the feature is off, only clean up (depends on T035)
- [X] T037 Test claiming, limits, lease expiry and takeover, clean stopping, repeated crashes, the sweep, and an empty import passing through every state in `zerver/tests/test_history_import_runner.py` (depends on T036)
- [X] T038 [P] Deploy the command on all application servers: a Supervisor program in `puppet/zulip/templates/supervisor/zulip.conf.template.erb`, which must let running children stop cleanly; rotation in `puppet/zulip/templates/logrotate/zulip.template.erb`; `scripts/restart-server`, `scripts/stop-server` and `tools/run-dev`; and a logger for `/var/log/zulip/history_import.log` with the redaction filter in `zproject/computed_settings.py` (depends on T029, T036)

### 2E. Safe input (FR-007, FR-010, FR-011, FR-045 to FR-050; R4, R5)

- [X] T039 Write tests in `zerver/tests/test_history_import_outbound.py` with the `responses` library. Cover: credentials sent only to exact hosts in R5's table and never through a redirect; at most five redirects, with rules applied again at each; `https` required for archive links and requests with credentials; a refused address always giving the same message; timeouts and retries; size limits enforced while streaming; sign-in pages; removal of tokens from kept links; and logs containing only host names
- [X] T040 Create `zerver/lib/history_import/outbound.py`, built on `OutgoingSession`, as the only module that makes requests for imports, implementing R5 and the limits in `contracts/operations.md`. Errors are a fixed set of codes that never include proxy or response text (depends on T039)
- [X] T041 Write tests in `zerver/tests/test_history_import_archive.py` for each rejection in R4: corrupt, encrypted, wrong type, wrong source, absolute and `..` paths, symlinks, duplicate names, too many entries, expansion beyond limits when declared sizes are false, and oversized JSON. Also test identity: the same for identical archives, and different when any member or metadata changes
- [X] T042 Create `zerver/lib/history_import/archive.py` with `ArchiveReader` over a seekable file object, for local files and uploaded objects. Include validation, limits enforced on bytes actually produced, identity as defined in R4, and the disk space check. Read members directly from the zip; never extract to a path taken from it (depends on T041)
- [X] T043 Accept archive uploads in `zerver/views/tusd.py` when the metadata has `history_import_id`, with the checks under "Uploading an archive" in `contracts/rest-api.md` in both `pre-create` and `pre-finish`. Store under an unguessable `import/history/<id>/<random>/` path, create no `Attachment`, delete any replaced archive, and set `HistoryImport.archive_path_id`, `HistoryImport.archive_file_name` and `HistoryImport.archive_size_bytes` (data-model.md). Extend `zerver/tests/test_tusd.py` (depends on T030, T042)

**Checkpoint**: An empty import moves through every state, malicious archives and hosts are refused, and message ordering meets gate G1. User story work can begin

---

## Phase 3: User Story 1 - Import history into the organization we already have (Priority: P1) 🎯 MVP

**Goal**: An owner uploads a Slack or Mattermost export, reviews a preview and starts the import. Channels, direct messages, people and files appear in the existing organization in sent-time order.

**Independent Test**: [Quickstart scenario 1](./quickstart.md#1-basic-import-us1), with a small Slack upload, then the same with Mattermost.

**Safe defaults until later stories**: only public channels matching public channels are merged; other matches are imported separately; no role is raised; only owners can submit.

### Tests for User Story 1

- [X] T044 [P] [US1] Write end-to-end tests in `zerver/tests/test_history_import_run.py` for all six US1 acceptance scenarios, for both sources: upload, preview, submit, run. Assert that existing messages, IDs, read state, channel settings and account settings are unchanged, and that no email, push notification, unread count, mention, outgoing webhook, bot trigger or edit history results (SC-011)
- [X] T045 [P] [US1] Write tests in `zerver/tests/test_history_import_plan.py` for matching channels and people, separate names, and `plan_hash`: stable for the same plan, and different for each input listed in R6

### Converter changes for User Story 1

Each is a separate commit with no behavior change for current callers. Existing importer tests must pass unmodified, except where they mock `requests.get` (T050).

- [X] T046 [US1] Accept an attachment handler in `zerver/data_import/import_util.py`, `zerver/data_import/slack.py` and `zerver/data_import/mattermost.py`, defaulting to today's downloading or copying (R3, item 1)
- [X] T047 [US1] Write a sidecar file that maps converted IDs to source IDs for people, channels and conversations in `zerver/data_import/slack.py` and `zerver/data_import/mattermost.py` (R3, item 2) (depends on T046)
- [X] T048 [US1] Accept a mapping from source person to Zulip name and ID, and from source channel to Zulip channel, for mentions and channel links in `zerver/data_import/slack.py`, `zerver/data_import/slack_message_conversion.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/user_handler.py` (R3, item 3) (depends on T047)
- [X] T049 [US1] Keep source emails, roles and active status as data in the output of `zerver/data_import/slack.py` and `zerver/data_import/mattermost.py`, alongside the roles used by the existing importers (R3, item 5) (depends on T048)
- [X] T050 [US1] Send Slack API calls through `OutgoingSession` in `check_slack_token_access` and `get_slack_api_data` in `zerver/data_import/slack.py`, with timeouts, and update mocks in `zerver/tests/test_slack_importer.py` (R3, item 6) (depends on T049)

### Preview and submission for User Story 1

- [X] T051 [US1] Create `zerver/lib/history_import/sources.py` with a common adapter interface and Slack and Mattermost adapters. Preview side: read only the metadata members listed in R4, returning people, channels, memberships, message estimates, file estimates, date range and workspace identity. Run side: call the converters with the hooks from T046 to T049. Do not log or raise anything containing credentials, response bodies or message content (depends on T042, T050)
- [X] T052 [US1] Create `zerver/lib/history_import/plan.py`: match people as in R8 and FR-029; map roles with the table under FR-033; match channels as in FR-034 and FR-035, setting `HistoryImportChannel.merge_rule`, `HistoryImportChannel.target_stream` and `HistoryImportChannel.target_privacy` (data-model.md); choose `HistoryImportChannel.final_name` (data-model.md) for every channel that will be created, following R9, including names differing only by case and names invalid in Zulip; and compute `HistoryImport.plan_hash` (data-model.md) from the inputs in R6 (depends on T051)
- [X] T053 [US1] Add the preview phase to `zerver/lib/history_import/runner.py`: open the archive, set its identity, save people and channels, fill `HistoryImport.preview_summary` (data-model.md) with the FR-013 counts, and move to `ready_to_submit`, or back to `setup` with a reason. Change nothing else in the organization. Notify the import manager of the result from `zerver/actions/history_imports.py` (depends on T052)
- [X] T054 [US1] Add `POST /history_imports/{id}/submit` for owners, `GET .../people` and `GET .../channels` with paging and filters to `zerver/views/history_imports.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`. Refuse an out-of-date `plan_hash` with `HISTORY_IMPORT_PLAN_CHANGED`, and hide what FR-019 and R6 require from the start. Test in `zerver/tests/test_history_import_views.py` (depends on T053)

### Run for User Story 1

- [X] T055 [US1] Add the start checks from R6 to `zerver/lib/history_import/runner.py`, in the order given, then recompute the plan and reduce each effect to the lesser of what was approved and what now applies. Record skipped effects in `HistoryImport.result_summary` (data-model.md). License checks come in T081 (depends on T054)
- [X] T056 [US1] Add the download and convert phases to `zerver/lib/history_import/runner.py`: copy the archive to a working directory under `IMPORT_TMPFILE_DIRECTORY`, check its identity, set `HistoryImport.archive_sha256` (data-model.md), reserve account IDs in `HistoryImportPerson.reserved_user_id` (data-model.md), and convert (depends on T055)
- [X] T057 [US1] Create `zerver/lib/history_import/files.py`: save each attached file as a `HistoryImportFile` with a reserved `HistoryImportFile.path_id` (data-model.md), and store files from the archive or from the source's own hosts through `zerver/lib/history_import/outbound.py`. A failure sets `HistoryImportFile.failure_reason` (data-model.md) and keeps the original link without tokens (FR-050). Keep full URLs only in the working directory (depends on T040, T056)
- [X] T058 [US1] Add `do_create_imported_users` to `zerver/actions/create_user.py`, following R8: bulk creation with no emails, welcome messages, announcements or default channels, an unusable password, `is_imported_stub` set and `is_mirror_dummy` not set. Send the usual user events and write audit entries with `history_import_id`. Test in `zerver/tests/test_history_import_run.py` (depends on T023)
- [X] T059 [US1] Add an optional `history_import_id` for audit `extra_data` to `do_change_user_role` in `zerver/actions/users.py`, and to `bulk_add_subscriptions` and channel creation in `zerver/actions/streams.py` and `zerver/lib/streams.py` (R13). This is a separate commit with no behavior change
- [X] T060 [US1] Create `zerver/lib/history_import/writer.py` with the first writing steps, in batched transactions that also save progress: people; channels, with the administration groups and history setting in R9 and no creator; direct message groups, joining existing ones; and custom emoji, keeping the organization's emoji if the name exists. New accounts get the source avatar and time zone. Matched accounts' settings are not touched (depends on T057, T058, T059)
- [X] T061 [US1] Add message writing to `zerver/lib/history_import/writer.py`: sort by sent time, set `MessageIdBlock.content_digest` (data-model.md), reserve the block, then bulk-insert messages, reactions, attachments and `UserMessage` rows, updating `MessageIdBlock.last_written_id` (data-model.md) in the same transaction. Message *k* always has ID `first_id + k`. Reuse the rendering logic of `fix_message_content_attributes` in `zerver/lib/import_realm.py`, moved to a shared function in its own commit. All rows are read, with no mention or alert-word flags (depends on T007, T024, T060)
- [X] T062 [US1] Complete the writing phase in `zerver/lib/history_import/writer.py`: after all messages, subscribe current source members under FR-038, filtering out deactivated accounts and anyone with an inactive subscription before calling `bulk_add_subscriptions`; set `first_message_id` by sent time; and send the `realm` ordering events in R10 (depends on T061)
- [X] T063 [US1] Add the finish phase to `zerver/lib/history_import/runner.py`: save the FR-052 counts in `HistoryImport.result_summary` (data-model.md), move to `completed`, and clean up (depends on T062)
- [X] T064 [US1] Add `GET /messages/{message_id}/history_import` to `zerver/views/history_imports.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`, for owners and only for messages they can access (FR-044). Test in `zerver/tests/test_history_import_views.py` (depends on T061)

### Web interface for User Story 1

- [X] T065 [US1] Add the **Import history** page with its list, empty state and per-import address as in `contracts/ui.md`: `web/src/settings_history_imports.ts`, `web/templates/settings/history_imports_admin.hbs`, `web/templates/settings/history_import_list.hbs`, and registration in `web/templates/settings_overlay.hbs`, `web/src/settings_sections.ts`, `web/src/hash_util.ts` and `web/src/hashchange.ts`. Handle `history_imports` events in `web/src/server_events_dispatch.js`, with tests in `web/tests/dispatch.test.cjs` and `web/tests/hash_util.test.cjs` (depends on T033)
- [X] T066 [US1] Add setup to `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_setup.hbs`: choose Slack or Mattermost, enter write-only credentials, and upload a file through the existing tus client, with a clear message if uploads are off or the file is too large (depends on T043, T065)
- [X] T067 [US1] Add the review page for owners in `web/templates/settings/history_import_review.hbs` and `web/src/settings_history_imports.ts`: summary with estimates labelled, channels with their resulting names, the permanence statement (FR-060) above the final button, **Approve and start**, **Cancel import**, and reloading with an explanation if the plan changed (depends on T054, T066)
- [X] T068 [US1] Show owners the originating import in the read-only source view opened from the message actions menu, using the endpoint from T064. `contracts/ui.md` calls this **View message source**; the menu item is currently labelled "View original message" (`web/src/popover_menus_data.ts`), and the view is in `web/src/message_edit.ts`. Add no label to the message feed (depends on T064)

**Checkpoint**: An owner can import a small Slack or Mattermost export end to end

---

## Phase 4: User Story 2 - Understand and approve an import before it changes anything (Priority: P1)

**Goal**: A non-owner prepares an import; an owner sees every role increase and important effect and approves or declines. Only approved effects occur.

**Independent Test**: [Quickstart scenario 2](./quickstart.md#2-approval-us2).

### Tests for User Story 2

- [X] T069 [P] [US2] Write tests in `zerver/tests/test_history_import_approval.py` for all six US2 acceptance scenarios. Also cover: bots with the owner role refused; a guest becoming a member needing approval; each kind of change that withdraws approval and each that does not (FR-024); creator or approver no longer qualifying (FR-026); and every row of "Change since approval" in R6 that does not concern private channels
- [X] T070 [P] [US2] Write tests in `zerver/tests/test_history_import_disclosure.py` that an import manager who cannot see a private channel, an account's email or an account learns nothing about it from the API, events or Notification Bot messages (FR-019)

### Implementation for User Story 2

- [X] T071 [US2] Accept excluded source channel IDs in `zerver/data_import/slack.py` and `zerver/data_import/mattermost.py`, so their content is never converted. This is a separate commit with no change for current callers (R3, item 4) (depends on T049)
- [X] T072 [US2] Let non-owners submit, moving to `awaiting_approval`, and add the approve and decline endpoints to `zerver/views/history_imports.py`, `zerver/actions/history_imports.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`. Record `approved_role_increases` in `HistoryImportPerson.role_increase_approved_by` (data-model.md) and the decisions in the audit log. Only current human owners may approve or decline (depends on T054)
- [X] T073 [US2] Add `PATCH /history_imports/{id}` with `excluded_source_channel_ids` to `zerver/views/history_imports.py` and `zerver/openapi/zulip.yaml`. Set `HistoryImportChannel.excluded` (data-model.md), recompute the plan and withdraw approval, including when an owner makes the change while the import awaits approval. Pass exclusions to the converters through `zerver/lib/history_import/sources.py` (depends on T071, T072)
- [X] T074 [US2] Add preview warnings to `zerver/lib/history_import/plan.py`: message retention, message visibility limit, and an earlier import of the same `HistoryImport.source_workspace_id` (data-model.md), using the codes in `contracts/rest-api.md` (depends on T053)
- [X] T075 [US2] Apply approved role increases as the last writing step in `zerver/lib/history_import/writer.py`, with `do_change_user_role(notify=False)` and the approver as acting user. New accounts without approval are created as Member, or Guest if a guest in the source. Never lower a role (depends on T062, T072)
- [X] T076 [US2] Send the submission, approval, decline and approval-needed-again messages in `contracts/ui.md` from `zerver/actions/history_imports.py`, in each recipient's language and without private channel names. At the start checks, return an import to `awaiting_approval` if its creator or approver no longer qualifies (depends on T072)
- [X] T077 [US2] Extend `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_review.hbs`: people who would gain a role, by name with current and proposed role, with unchecked checkboxes for owners and a read-only list for others; warnings; channel exclusion; and the buttons for each viewer in `contracts/ui.md`. Opening the page must change nothing, and the page must update its buttons when a change withdraws approval. Check it in a narrow mobile layout (depends on T067, T073, T074)

**Checkpoint**: Imports prepared by non-owners are safe to approve

---

## Phase 5: User Story 3 - Import a very large workspace from a link, on a schedule (Priority: P1)

**Goal**: An archive is provided by link without storing a copy at setup, scheduled, and its link replaced without losing approval if the archive is the same.

**Independent Test**: [Quickstart scenario 3](./quickstart.md#3-links-us3).

### Tests for User Story 3

- [X] T078 [P] [US3] Write tests in `zerver/tests/test_history_import_links.py`, serving byte ranges with `responses` and controlling time with `time_machine`, for all five US3 acceptance scenarios. Also cover: a host without range support or with a wrong `Content-Range`; the link expiring during download, then resuming; a check that is pending or cannot be completed; schedule changes keeping approval; and a schedule that passes while awaiting approval

### Implementation for User Story 3

- [X] T079 [US3] Add a seekable file object over `https` range requests to `zerver/lib/history_import/archive.py`, through `zerver/lib/history_import/outbound.py`, so previews read only the central directory and needed members. Add resumable download for the run in `zerver/lib/history_import/runner.py`, comparing the full hash with `HistoryImport.archive_sha256` (data-model.md) when a run resumes (depends on T040, T042, T056)
- [X] T080 [US3] Accept `archive_url` on creation, and `archive_url`, `credentials` and `scheduled_for` in `PATCH /history_imports/{id}`, in `zerver/views/history_imports.py` and `zerver/openapi/zulip.yaml`, validated as data-model.md states for `HistoryImport.scheduled_for` and `HistoryImportSecret.encrypted_archive_url`. Check replacements in the background through `zerver/lib/history_import/runner.py`, showing `archive_check`. Keep approval for the same identity; otherwise withdraw it and build a new preview. Block starting while a check is pending (depends on T073, T079)
- [X] T081 [US3] In the start checks in `zerver/lib/history_import/runner.py`, stop if the archive changed behind an unchanged link and notify the import manager and owners; set `HistoryImport.blocked_reason` (data-model.md) when disk space or a free slot is missing, and retry; and if licenses are insufficient, block using `check_spare_licenses_available` from `corporate/lib/registration.py` when billing is enabled (depends on T055, T079)
- [X] T082 [US3] Extend `web/src/settings_history_imports.ts`, `web/templates/settings/history_import_setup.hbs` and `web/templates/settings/history_import_review.hbs`: link entry, clear link errors, replacing links and credentials, and choosing **Start as soon as approved** or a time with its time zone, with a notice when that time has passed (depends on T077, T080)

**Checkpoint**: Partner-sized archives can be previewed, scheduled and run from a link

---

## Phase 6: User Story 4 - Keep people, roles and offboarding correct (Priority: P1)

**Goal**: One account per person, deactivated people stay deactivated, nobody loses access, and new people can sign in normally.

**Independent Test**: [Quickstart scenario 4](./quickstart.md#4-people-us4).

### Tests for User Story 4

- [X] T083 [P] [US4] Write tests in `zerver/tests/test_history_import_people.py` for every combination of source and Zulip status, checking status, role, subscriptions, name, avatar, time zone and settings before and after (SC-007). Also cover: no email; an email shared by two source people; an email differing only by case; an email belonging to a bot; a hidden email matched by the real address; sign-up restrictions; licenses; a deactivated new account being unable to return through sign-up; and a new active account signing in through a normal method

### Implementation for User Story 4

- [X] T084 [US4] Complete the rules for people in `zerver/lib/history_import/plan.py`: placeholders for missing and shared emails, never matching bots, and new accounts outside sign-up restrictions created deactivated. Set `HistoryImportPerson.kind` and `HistoryImportPerson.reason` (data-model.md). Placeholder addresses use `get_fake_email_domain` (depends on T052)
- [X] T085 [US4] Add license and sign-up restriction warnings to the preview in `zerver/lib/history_import/plan.py`, with the number of licenses that would be added where they adjust automatically, using the codes in `contracts/rest-api.md` (depends on T074, T084)
- [X] T086 [US4] Enforce status rules in `zerver/lib/history_import/writer.py` and in the start checks in `zerver/lib/history_import/runner.py`: matched accounts deactivated since approval get no role or subscription; people who gained an account since approval are matched with no role increase; both are listed as skipped effects (depends on T075, T084)
- [X] T087 [US4] Show matched people, new active and deactivated accounts with reasons, and the license and restriction warnings in `web/templates/settings/history_import_review.hbs` and `web/src/settings_history_imports.ts` (depends on T082, T085)

**Checkpoint**: SC-007 holds for every combination

---

## Phase 7: User Story 5 - Keep private conversations private when channels merge (Priority: P1)

**Goal**: No name match exposes private history on either side without a decision by someone with the authority to make it.

**Independent Test**: [Quickstart scenario 5](./quickstart.md#5-private-channels-us5).

### Tests for User Story 5

- [X] T088 [P] [US5] Write tests in `zerver/tests/test_history_import_access.py` that record who can read each message, through message fetch, search and topic history, before and after an import (SC-008). Cover every combination of source and Zulip privacy (public, private with shared history, private with hidden history, web-public, archived), with and without an approved merge, all four US5 acceptance scenarios, a long-idle member before and after soft reactivation, and changes to the target between approval and run

### Implementation for User Story 5

- [X] T089 [US5] Accept `merge_decisions` in `PATCH /history_imports/{id}` in `zerver/views/history_imports.py` and `zerver/openapi/zulip.yaml`, setting `HistoryImportChannel.merge_approved_by` (data-model.md). For a private target, require that the acting user can add subscribers there, with the helper the subscription API uses in `zerver/lib/streams.py`; being an owner is not enough. Recompute the plan and withdraw approval (depends on T073)
- [X] T090 [US5] Compute `access_gained`, `needs_decision` and `can_decide` for channels in `zerver/lib/history_import/plan.py` and return them from `zerver/views/history_imports.py`, hiding them from viewers who cannot see the channel, as in `contracts/rest-api.md` (depends on T089)
- [X] T091 [US5] Carry out approved private and web-public merges in `zerver/lib/history_import/writer.py`: keep the target's settings, and in channels with hidden history give `UserMessage` rows for imported messages only to source members (FR-037, R9). Check the decision-maker's permission and the target's state again at the start in `zerver/lib/history_import/runner.py`, falling back to a separate channel and listing it as skipped (depends on T086, T089)
- [X] T092 [US5] Add channel decisions to `web/templates/settings/history_import_review.hbs` and `web/src/settings_history_imports.ts`: who gains access to which history, **Merge** or **Keep separate** with **Keep separate** as the default, and the reason when the viewer cannot decide (depends on T087, T090)

**Checkpoint**: All P1 stories are complete for Slack and Mattermost

---

## Phase 8: User Story 6 - Bring files across, including from the customer's own storage (Priority: P2)

**Goal**: Files on the source's hosts, customer domains and allowed internal hosts are stored in Zulip; others are listed.

**Independent Test**: [Quickstart scenario 6](./quickstart.md#6-files-us6-on-a-production-like-server).

### Tests for User Story 6

- [X] T093 [P] [US6] Write tests in `zerver/tests/test_history_import_files.py` for all four US6 acceptance scenarios, simulating the proxy's refusal for internal addresses. Also cover: a public host redirecting to an internal address; an organization at its upload limit; a file over the size limit; links in message text never fetched; avatars and emoji following the same rules; and access to a stored file matching access to its message

### Implementation for User Story 6

- [X] T094 [US6] Extend `zerver/lib/history_import/files.py` and `zerver/lib/history_import/sources.py` to treat every entry in a Slack message's `files` list as a file, whatever its host, and to fetch files on other hosts without credentials. Fetch avatars and custom emoji through `zerver/lib/history_import/outbound.py` too (depends on T057)
- [X] T095 [US6] Enforce limits in `zerver/lib/history_import/files.py`: Zulip's file size and `check_upload_within_quota`, retries, and time per file. If the organization reaches its own upload limit, continue and list the remaining files (R7). Set `HistoryImportFile.host`, `HistoryImportFile.status` and `HistoryImportFile.failure_reason` (data-model.md) (depends on T094)
- [X] T096 [US6] List file hosts in the preview in `zerver/lib/history_import/sources.py` and `zerver/lib/history_import/plan.py`, from a bounded sample of messages, marking those the server will not contact without revealing why. Show them in `web/templates/settings/history_import_review.hbs` (depends on T092, T095)

**Checkpoint**: Files arrive from every permitted host, and nothing reaches a disallowed one

---

## Phase 9: User Story 7 - Follow progress and see the outcome (Priority: P2)

**Goal**: Progress is visible throughout, interrupted runs resume without loss or duplicates, and the outcome is reported.

**Independent Test**: [Quickstart scenario 7](./quickstart.md#7-interruption-us7), with some broken files.

### Tests for User Story 7

- [X] T097 [P] [US7] Write tests in `zerver/tests/test_history_import_resume.py` that interrupt a run before and after every batch commit in each phase, resume it, and compare the result with an uninterrupted run (SC-012). Also cover: messages sent by members during the run staying outside the block; a lost working directory leading to conversion again, with a changed digest refused; and pausing for expired links, expired credentials, full disk and full upload storage
- [X] T098 [P] [US7] Write tests in `zerver/tests/test_history_import_notifications.py` for progress events, their rate limit and recipients, the completion and failure messages in `contracts/ui.md`, and the absence of links, tokens, message content and private channel names

### Implementation for User Story 7

- [X] T099 [US7] Save and send `HistoryImport.phase` and `HistoryImport.progress` (data-model.md) from `zerver/lib/history_import/runner.py`, at most every 5 seconds per import, using the phase names in `contracts/rest-api.md` (depends on T063)
- [X] T100 [US7] Complete resuming in `zerver/lib/history_import/runner.py` and `zerver/lib/history_import/writer.py` using the guards in R7, comparing with `MessageIdBlock.content_digest` (data-model.md) after a repeated conversion (depends on T091, T095)
- [X] T101 [US7] Add pausing to `zerver/lib/history_import/runner.py` and `zerver/actions/history_imports.py`, setting `HistoryImport.paused_reason` (data-model.md), releasing the server slot, resuming when the cause is resolved, and failing after 30 days. While paused, accept only `archive_url` and `credentials` in `PATCH`, and refuse a different archive, in `zerver/views/history_imports.py` (depends on T080, T100)
- [X] T102 [US7] Send the paused, blocked, archive-changed, completed and failed messages from `zerver/actions/history_imports.py`, with the FR-052 contents. On failure, include the reason and what was already imported (depends on T101)
- [X] T103 [US7] Add progress, queued, paused and result views in `web/templates/settings/history_import_progress.hbs` and `web/src/settings_history_imports.ts`: counts by phase, **Update link** and **Update credentials**, skipped effects with reasons, and files not downloaded (depends on T096, T099, T101)
- [X] T104 [US7] Add `zerver/management/commands/history_import_stats.py`, reporting the FR-058 measures (started and completed per week, duration, messages imported, failure reasons) from existing `HistoryImport` columns, with no identifying content (R13) (depends on T063)

**Checkpoint**: An interrupted run gives the same result as an uninterrupted one

---

## Phase 10: User Story 8 - Control who can import history (Priority: P3)

**Goal**: An owner can choose which group may prepare imports, and its members can reach the page without being administrators.

**Independent Test**: Change the setting as an owner, check who can see the page, and try the change as an administrator.

- [X] T105 [P] [US8] Extend `zerver/tests/test_history_import_views.py` for a non-administrator in a custom group: they can list and start imports, but cannot change or cancel others' imports. Ordinary members are refused, and members who leave the group lose access at once
- [X] T106 [US8] Add **Who can import history** to organization permissions, editable only by owners, in `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_config.ts`, `web/src/settings_components.ts`, `web/src/settings_org.ts`, `web/src/group_permission_settings.ts` and `web/src/server_events_dispatch.js`. Extend `web/tests/settings_org.test.cjs` (depends on T026)
- [X] T107 [US8] Show the **Import history** section to import managers who are not administrators, without exposing administrator-only sections, in `web/templates/settings_overlay.hbs`, `web/src/settings_data.ts`, `web/src/settings_panel_menu.ts` and `web/src/hash_util.ts`, updating it live when the permission changes. Extend `web/tests/settings_data.test.cjs` (depends on T065, T106)

**Checkpoint**: All user stories work for Slack and Mattermost, which can launch from here

---

## Phase 11: Microsoft Teams (extends US1, US3, US5 and US6)

**Purpose**: Delivery phase 6 of plan.md: app credentials, private channels, direct messages and files (R5, R10)

**Independent Test**: Quickstart scenarios 1, 5 and 6 with a Teams export, using mocked Graph responses.

- [X] T108 [P] [US1] Add fixtures for private channels, one-to-one and group chats, duplicated messages and Graph responses for chat and channel members, tokens and shared files under `zerver/tests/fixtures/microsoft_teams_fixtures/` and `zerver/tests/fixtures/microsoft_graph_api_response_fixtures/`, using invented data
- [X] T109 [US1] Write tests in `zerver/tests/test_history_import_teams.py` for: attribution and access of direct messages; a chat whose members cannot be determined being skipped and listed; messages found in several users' files imported once; private channels with members different from their team; token renewal during a long run; tenant ID validation; and files fetched without credentials after Graph's redirect (depends on T108)
- [X] T110 [US1] Send Graph calls through `OutgoingSession` in `get_microsoft_graph_api_data` in `zerver/data_import/microsoft_teams.py`, with timeouts, updating mocks in `zerver/tests/test_microsoft_teams_importer.py`. This is a separate commit
- [X] T111 [US1] Add the hooks from T046 to T049 and T071 to `zerver/data_import/microsoft_teams.py` and `zerver/data_import/microsoft_teams_message_conversion.py`, in separate commits with no change for current callers (depends on T071, T110)
- [X] T112 [US3] Accept Teams app credentials in `zerver/views/history_imports.py`, with a strict tenant ID pattern, stored in `HistoryImportSecret.encrypted_credentials` (data-model.md), and request and renew Graph tokens as needed in `zerver/lib/history_import/outbound.py` (depends on T080)
- [X] T113 [US1] Add the Teams adapter to `zerver/lib/history_import/sources.py`, for preview and run, with standard channels as topics as today. The converter's message content must not reach logs (depends on T111, T112)
- [X] T114 [US5] Convert private Teams channels to separate private channels named `<team> / <channel>`, with members from Graph, in `zerver/data_import/microsoft_teams.py` and `zerver/lib/history_import/sources.py`, only when History Import asks for it (depends on T113)
- [X] T115 [US5] Convert one-to-one and group chats in `zerver/data_import/microsoft_teams.py` and `zerver/lib/history_import/sources.py`, deduplicating on `(ChatId, Id)`. If members cannot be determined, skip the chat and list it; never guess (depends on T114)
- [X] T116 [US6] Fetch SharePoint and OneDrive files through Graph's shares endpoint in `zerver/lib/history_import/files.py`, following its redirect without credentials (depends on T095, T113)
- [X] T117 [US1] Add Microsoft Teams to the source choice and credential fields in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_setup.hbs`, naming the Graph permissions required. Mark that list as needing confirmation in a trial tenant (depends on T082, T112)

**Checkpoint**: All three sources work with mocked services. A trial tenant is still needed (gate G4)

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, verification across stories, and evidence for the release gates

- [X] T118 [P] Write the help center article **Import history into an existing organization** in `starlight_help/src/content/docs/import-history-into-existing-organization.mdx`, following `docs/documentation/helpcenter.md`, and add it to `starlight_help/astro.config.mjs`. Cover each source, links and uploads, re-packing Mattermost `.tar.gz` files as `.zip`, approval, roles, private channels, new accounts not joining default channels, permanence, and that import records are not part of organization exports
- [X] T119 [P] Link to that article from `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx` and `import-from-microsoft-teams.mdx`, and search `starlight_help/` and `templates/` for advice to delete or replace an existing organization in order to import, replacing it with the link (FR-059)
- [X] T120 [P] Write the operator guide in `docs/production/history-import.md` and add it to `docs/production/index.md`: enabling the feature, upload limit and links, working space, the proxy requirement, and allowing internal addresses with the three cautions in `contracts/operations.md`. Link it from `docs/production/export-and-import.md` and `docs/production/deployment.md`
- [X] T121 Complete `zerver/openapi/zulip.yaml` and the changelog file from T002 against `contracts/rest-api.md`, and run `./tools/test-api` and `./tools/test-backend zerver.tests.test_openapi`
- [X] T122 Extend `zerver/tests/test_history_import_secrets.py` with a check across the whole feature: run imports to each final state with recognizable tokens, links and message text, then search logs, audit entries, API responses, events, notifications, uploads and the working directory for them (quickstart scenario 8, FR-055, FR-056)
- [X] T123 Extend `zerver/tests/test_history_import_run.py` to assert that every account creation, role, channel and subscription change made by a run has an audit entry leading to its import, creator and approver, and that every role increase has a recorded approval (FR-057, SC-009)
- [X] T124 Check every state of the web interface with the `visual-test` skill and `.claude/rules/ui-testing.md`: light and dark themes, narrow widths, keyboard use, long names and long translations. Fix problems in `web/styles/settings.css`, `web/templates/settings/history_import*.hbs` and `web/src/settings_history_imports.ts`
- [X] T125 Extend `zilencer/management/commands/benchmark_history_import.py` to generate archives and measure previews and full runs against the remaining "Scale checks" in `specs/001-history-import/quickstart.md`. Run what the available hardware allows, and record results and anything not run in `specs/001-history-import/research.md`
- [X] T126 Prepare for security review (gate G3): check outbound requests, archive handling, secrets, approval limits and access changes against R4 to R6, R9 and R11, confirm with `git grep` that `zerver/lib/history_import/` makes requests only in `outbound.py`, and record open points in `specs/001-history-import/research.md`
- [X] T127 Run every command and scenario in `specs/001-history-import/quickstart.md` that the environment supports, with `./tools/lint` and `./tools/test-backend --coverage` for the new modules. Fix failures, correct the document where it is out of date, and list what was not run

---

## Release gates that need people

These are in plan.md but cannot be completed from this repository, so they have no task:

- **G2**: behavior of the mobile and terminal apps in `sent_time` organizations. Start once T013 is available.
- **G3**: the security review itself. T126 prepares for it.
- **G4**: trial runs with real exports, including Teams permissions and Halden & Rowe's file host.
- The eight [decisions to confirm](./research.md#decisions-to-confirm), and G1 on production-like hardware if T015 and T125 ran on less.

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: needs Setup, and blocks every story. 2A comes first; 2B needs T013. 2C needs T015 to pass. 2D and 2E need 2C, except T039 to T042, which need only Setup.
- **User stories (Phases 3 to 10)**: need Foundational. See below for dependencies between stories.
- **Microsoft Teams (Phase 11)**: needs US1, US2, US3, US5 and US6. T108 and T110 can start earlier.
- **Polish (Phase 12)**: needs the stories being released. T118 to T120 can be drafted once US5 is complete.

### User story dependencies

The stories refine one import pipeline, so they are testable separately but not independent to build.

```text
Foundational ──▶ US1 ──▶ US2 ──▶ US3 ──▶ US4 ──▶ US5 ──▶ US6 ──▶ US7
                  │                                       │
                  └──▶ US8 (T107 needs T065)              └──▶ Microsoft Teams
```

| Story | Needs | Reason |
|---|---|---|
| US1 | Foundational | Builds the pipeline |
| US2 | US1 | Adds approval to submission and roles to the run |
| US3 | US1, US2 | Link replacement must keep or withdraw approval |
| US4 | US1, US2 | Backend needs these; T087 follows US3's page changes |
| US5 | US2, US4 | Merge decisions use the same change and approval path; T091 follows T086 |
| US6 | US1 | Backend needs only this; T096 follows US5's page changes |
| US7 | US3, US5, US6 | Resuming and pausing cover all of their work |
| US8 | US1 | Needs the page to exist |

### Within each story

- Write the tests first and see them fail, then commit them with the code that makes them pass.
- Converter changes come before the code that uses them. Backend comes before the web interface.

### Parallel opportunities

- Phase 1: T003 and T004.
- Phase 2: T011 and T012 after T007; T018, T019 and T021 beside T017; T027 and T029 beside T023; T039 to T042 beside sections 2A and 2B.
- Across stories, after US2: the backend tasks of US3 (T079), US4 (T084) and US6 (T094) are in mostly separate files.
- US8 can proceed beside US2 to US7.
- `runner.py`, `writer.py`, `plan.py`, `settings_history_imports.ts` and `history_import_review.hbs` are shared by several stories. Tasks that touch the same one should not run at the same time.

---

## Parallel Examples

```bash
# Foundational, after T007
Task: "T011 Skip imported ID ranges in soft_deactivation.py and digest.py"
Task: "T012 Fix get_context_for_message, message_delete.py, message_summary.py, message_flags.py"

# User Story 1
Task: "T044 End-to-end tests in zerver/tests/test_history_import_run.py"
Task: "T045 Plan tests in zerver/tests/test_history_import_plan.py"
Task: "T059 Optional history_import_id in users.py and streams.py actions"

# User Story 2
Task: "T069 Approval tests in zerver/tests/test_history_import_approval.py"
Task: "T070 Disclosure tests in zerver/tests/test_history_import_disclosure.py"

# User Stories 3 to 6: write all their tests together
Task: "T078 Link tests in zerver/tests/test_history_import_links.py"
Task: "T083 People tests in zerver/tests/test_history_import_people.py"
Task: "T088 Access tests in zerver/tests/test_history_import_access.py"
Task: "T093 File tests in zerver/tests/test_history_import_files.py"

# User Story 7
Task: "T097 Resume tests in zerver/tests/test_history_import_resume.py"
Task: "T098 Notification tests in zerver/tests/test_history_import_notifications.py"

# User Story 8, beside any story after US1
Task: "T105 Permission tests in zerver/tests/test_history_import_views.py"
Task: "T106 Permission setting in the web app"
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, then sections 2A and 2B. **Stop at T015** and check the benchmark before building more.
2. Complete the rest of Foundational, then US1.
3. **Stop and validate**: quickstart scenario 1 in a development organization.

US1 is the MVP for demonstration only. It is not safe to release alone: approval (US2), account rules (US4) and private channel rules (US5) are all P1.

### Incremental delivery

1. **Message ordering** (2A, 2B): can be merged and deployed alone, with no visible change.
2. **Foundations and US1**: internal demonstration.
3. **US2 to US5**: the smallest set suitable for a pilot organization, with US7 strongly advised before large runs.
4. **US6 to US8**: ready to launch Slack and Mattermost once the release gates pass.
5. **Microsoft Teams**: when a trial tenant confirms permissions and export format.

### Decisions made while writing these tasks

- **Order of work**: plan.md groups work by delivery phase, and this list by story. Delivery phases 1 to 3 are Foundational, phases 4 and 5 are spread over the stories, and phases 6 and 7 are Phases 11 and 12.
- **Owner edits during approval**: data-model.md withdraws approval when decisions change, even if an owner makes the change. The owner then uses **Approve and schedule** from `ready_to_submit`, so no extra state is needed (T073, T077).
- **License check**: placed with the other start checks in US3 (T081), with its warnings in US4 (T085).
- **Existing token logging** in `import_slack_data` and the converters' logging of response bodies (R3) are bugs in the current flow. Per `AGENTS.md`, they belong in a separate pull request and have no task here.
