---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, notifications.md, ui.md), quickstart.md

**Tests**: Included. The spec doesn't ask for test-first development, but the repository's binding rules (`AGENTS.md` "Testing Requirements", plan.md Constitution Check) require tests in the same commit as every server change, 100% backend coverage for new files, node tests for new web modules, and `/visual-test` checks for UI. Within each story, test tasks are listed first; write them alongside the implementation and commit them together.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Plan.md's "Planned commit sequence" is noted on phases so tasks can be grouped into minimal coherent commits.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names its exact file path(s)
- Field constraints are not repeated here: tasks cite `data-model.md` `Entity.field`, which is the canonical definition

## Decisions recorded during task generation

Nobody was available to answer questions, so these decisions were made here:

1. **API feature level**: plan.md says to bump `API_FEATURE_LEVEL`. `version.py` and `.claude/rules/api-changelog.md` say it must never be bumped by hand. Tasks therefore use `tools/create-api-changelog` (one `api_docs/unmerged.d/ZF-*.md` file) and `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).` notes in `zerver/openapi/zulip.yaml`. Contracts' "feature level 527" is the expected value after merge, not something to write.
2. **Credential-scope helper location**: plan.md lists `credential_headers_for_url()` in `zerver/lib/history_import/credentials.py`, and also lists "credential-scoped headers" in `zerver/data_import/import_util.py` as a prep commit. To keep the prep commit independent of the new package (and avoid two copies of an access-control helper), it lives only in `zerver/data_import/import_util.py`. `credentials.py` contains only encryption and decryption.
3. **Test archives**: fixture exports are stored as directories under `zerver/tests/fixtures/history_import/` and zipped at test time by a shared helper. Malicious archives (path traversal, symlink, ratio bomb) are built in code, so no binary or harmful files are checked in.
4. **Story boundaries**: US1 can't be tested without creating, previewing and auto-approving an import, so the shared import lifecycle (model, access check, archive reader, person/channel mapping, create/owner-submit/cancel, scheduler, worker, events) is in Phase 2. US1 adds the merge writer and run. Until US4 lands, US1 uses the spec's "conservative defaults" (US4 "Why this priority"): new accounts get the Member role and matched accounts are never changed.
5. **Owner-only enforcement for `can_import_history_group`** is in Phase 2, not US7, so no commit lets non-owner administrators change it. US7 adds the settings UI.
6. **Message ordering (research R2)** is implemented as research.md decides: imported messages are in sent-time order among themselves and appear after messages that already existed in the same conversation. This is a spec deviation. T083 tracks product sign-off and the spec amendment.
7. **Completion and failure DMs** are in US6. US5's "notified" check (US5-AS3) is covered by US6's tests. US5's own tests check the status and failure reason.
8. **Resume** (research R10): batch checkpointing and redelivery-safe writing are in US1 (FR-032). The user-facing Resume action, endpoint and button are in US6, with the other failure handling.
9. **Version**: the feature ships in Zulip 14.0 (this checkout is `14.0-dev`), not 13.0 as the spec says (plan.md Complexity Tracking).
10. **Migration numbers**: tasks use `0819`–`0822`, following `0818_usersetting_web_right_click_opens_message_actions_menu.py`. Renumber if `main` has moved.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons, configuration, secrets and test fixtures used by every story

- [X] T001 Create the package `zerver/lib/history_import/` with an empty `__init__.py`, and the empty test modules `zerver/tests/test_history_import.py`, `zerver/tests/test_history_import_archive.py` and `zerver/tests/test_history_import_merge.py` (each with a `ZulipTestCase` subclass), as laid out in plan.md "Source Code"
- [X] T002 [P] Add the server settings `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_ENABLED_REALMS`, `HISTORY_IMPORT_MAX_CONCURRENT_RUNS`, `HISTORY_IMPORT_MAX_UNCOMPRESSED_BYTES`, `HISTORY_IMPORT_MAX_ARCHIVE_MEMBERS` and `HISTORY_IMPORT_RESUME_RETENTION_DAYS` with the defaults in data-model.md §10 to `zproject/default_settings.py`, document `HISTORY_IMPORT_ENABLED` for self-hosted servers in `zproject/prod_settings_template.py`, and set `HISTORY_IMPORT_ENABLED = True` in `zproject/dev_settings.py` and `zproject/test_extra_settings.py` (research R15)
- [X] T003 [P] Add the secret `history_import_credentials_key` (256-bit, base64) to `scripts/setup/generate_secrets.py` so provisioning writes it to `zproject/dev-secrets.conf` and production writes it to `zulip-secrets.conf` (research R8, data-model.md §10)
- [X] T004 [P] Add fixture export directories under `zerver/tests/fixtures/history_import/`: `slack_overlap/` (Slack export with channels `design` and `announcements`, a thread, a DM between two users that already have a Zulip DM in the test database, a person `Ana@Example.com`, a no-email bot, a file reference to `files.slack.com` and one to `files.example.com`), `mattermost_minimal/` and `microsoft_teams_minimal/` (built from the layouts in `zerver/tests/fixtures/mattermost_fixtures/` and `zerver/tests/fixtures/microsoft_teams_fixtures/`), and `not_an_export/` (quickstart.md "Prerequisites")
- [X] T005 Add test helpers `build_history_import_zip(fixture_name)` (zips a fixture directory from T004 into a temporary file) and `build_malicious_zip(kind)` (`kind` ∈ `traversal`, `symlink`, `ratio_bomb`, `too_many_members`, built in memory) to `zerver/lib/test_helpers.py`, plus a `responses` callback `mock_range_capable_archive(url, path)` that serves a file with `Range`/`206 Partial Content` and records the requested byte ranges
- [X] T006 Run `tools/create-api-changelog` to create and stage `api_docs/unmerged.d/ZF-XXXXXX.md`. Later API tasks add bullets to this one file (decision 1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Prep refactors of the converters (plan commits 1–4), the permission setting and model (commits 5–6), and the import lifecycle that every story depends on (parts of commits 7–9)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prep commits for the existing converters (could be a separate PR, plan commits 1–4)

- [X] T007 [P] Replace the direct `requests.get` calls in `get_slack_api_data` and `check_token_access` in `zerver/data_import/slack.py`, and the Graph API calls in `zerver/data_import/microsoft_teams.py`, with the data-import `OutgoingSession` from `zerver/lib/outgoing_http.py`. Update mocks in `zerver/tests/test_slack_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` (research R6 item 3)
- [X] T008 [P] Extract the zip safety checks from `slack.do_convert_zipfile` into `safe_extract_zip(zip_file, dest_dir, *, member_filter)` in `zerver/data_import/import_util.py`, and call it from `zerver/data_import/slack.py` with no behavior change. Move or add the matching tests to `zerver/tests/test_slack_importer.py` (research R5, plan commit 2)
- [X] T009 Add `credential_headers_for_url(source, url, credentials)` to `zerver/data_import/import_util.py` (auth headers only for `https` URLs whose host is in that source's vendor allowlist in research R6 item 2; none for Mattermost), add manual redirect following that re-applies the helper on each hop, and add a `failed_downloads` collector to the file-download path in `run_parallel(..., catch=True)` that records `{source_url, message_source_key, reason}` with `reason` ∈ `http_error`, `timeout`, `blocked_host` (Smokescreen 407 with `X-Smokescreen-Error`), `too_large`, plus a `zulip_path_id → original_url` map. Switch `UploadFileRequest.headers` users in `zerver/data_import/slack.py` and `zerver/data_import/microsoft_teams.py` to the helper. Tests in `zerver/tests/test_slack_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` cover a Slack URL, a third-party URL, a Slack→third-party redirect, and each failure reason (research R6, R7, quickstart #16; depends on T007)
- [X] T010 [P] Add a `default_topic_name` parameter (default: the current realm-import topic) to `do_convert_directory` in `zerver/data_import/slack.py`, `do_convert_data` in `zerver/data_import/mattermost.py` and `do_convert_directory` in `zerver/data_import/microsoft_teams.py`, and add the raw source role (Slack primary owner / owner / org owner / admin / org admin / member / guests; Mattermost `system_admin`, `team_admin`, `system_user`, `system_guest`; Teams owner / member / guest) as a `source_role` field in each converter's user output. Extend `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` (research R11, R13; plan commit 4)

### `can_import_history_group` realm setting (plan commit 5)

- [X] T011 Add `Realm.can_import_history_group` to `zerver/models/realms.py` and register it in `Realm.REALM_PERMISSION_GROUP_SETTINGS` as defined in data-model.md `Realm.can_import_history_group` (§9), with the migrations `zerver/migrations/0819_realm_can_import_history_group.py` (nullable column), `zerver/migrations/0820_set_default_value_for_can_import_history_group.py` (data migration setting each realm's Administrators system group) and `zerver/migrations/0821_alter_realm_can_import_history_group.py` (non-null), following prior `can_*_group` additions and `docs/subsystems/schema-migrations.md` (research R14)
- [X] T012 Add `UserProfile.can_import_history()` to `zerver/models/users.py` (owners always; otherwise `user_has_permission_for_group_setting` on data-model.md `Realm.can_import_history_group`), make the setting owner-only to change in `zerver/views/realm.py` using the same mechanism as other owner-only group settings, and include `realm_can_import_history_group` in `register` and `realm op: update_dict` events via `zerver/lib/events.py` and `zerver/lib/event_types.py` (research R14, contracts/rest-api.md "Realm setting"; depends on T011)
- [X] T013 Document `can_import_history_group` in `PATCH /realm`, `register` and `realm` events in `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).`, add a bullet to `api_docs/unmerged.d/ZF-XXXXXX.md`, and add tests to `zerver/tests/test_realm.py` (default is Administrators, owner can change, non-owner administrator gets an error) and `zerver/tests/test_events.py` (depends on T006, T012)

### `HistoryImport` model and server plumbing (plan commit 6)

- [X] T014 Create the `HistoryImport` model in `zerver/models/history_imports.py` with the fields, indexes and check constraints of data-model.md §1 (`HistoryImport.id`, `HistoryImport.realm`, `HistoryImport.created_by`, `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.failure_reason`, `HistoryImport.failure_details`, `HistoryImport.archive_url`, `HistoryImport.archive_path_id`, `HistoryImport.archive_filename`, `HistoryImport.archive_size`, `HistoryImport.archive_fingerprint`, `HistoryImport.encrypted_credentials`, `HistoryImport.excluded_source_channel_ids`, `HistoryImport.preview`, `HistoryImport.person_mapping`, `HistoryImport.channel_mapping`, `HistoryImport.start_as_soon_as_approved`, `HistoryImport.scheduled_start_time`, `HistoryImport.date_created`, `HistoryImport.date_submitted`, `HistoryImport.submitted_by`, `HistoryImport.approved_by`, `HistoryImport.date_approved`, `HistoryImport.declined_by`, `HistoryImport.cancelled_by`, `HistoryImport.date_started`, `HistoryImport.date_ended`, `HistoryImport.last_heartbeat`, `HistoryImport.progress`, `HistoryImport.summary`, `HistoryImport.working_directory`, `HistoryImport.resumable_until`), the `Source`, `Status` (data-model.md §2.1) and `FailureReason` (§2.3) choice classes with API string names, and the migration `zerver/migrations/0822_historyimport.py`. Export the model from `zerver/models/__init__.py`
- [X] T015 [P] Add `HISTORY_IMPORT_CREATED`, `HISTORY_IMPORT_SUBMITTED`, `HISTORY_IMPORT_APPROVED`, `HISTORY_IMPORT_DECLINED`, `HISTORY_IMPORT_STARTED`, `HISTORY_IMPORT_COMPLETED`, `HISTORY_IMPORT_FAILED` and `HISTORY_IMPORT_CANCELLED` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` in an unused numeric block (data-model.md §8)
- [X] T016 [P] Implement `is_history_import_enabled(realm)` in `zerver/lib/history_import/__init__.py`, combining `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_ENABLED_REALMS` (data-model.md §10) and the presence of `history_import_credentials_key` (research R8, R15), and expose `realm_history_import_enabled` in `register` via `zerver/lib/events.py`
- [X] T017 [P] Implement AES-GCM `encrypt_credentials(history_import, credentials)` and `decrypt_credentials(history_import)` in `zerver/lib/history_import/credentials.py` for data-model.md `HistoryImport.encrypted_credentials` (associated data `f"{realm_id}:{id}"`), using `get_secret("history_import_credentials_key")`. Tests in `zerver/tests/test_history_import.py`: round trip, and ciphertext moved to another row fails to decrypt (research R8)
- [X] T018 [P] Implement `history_import_session` (an `OutgoingSession(role="history_import", ...)` with the timeout and retry policy in research R6 item 1) and `classify_download_failure(exception_or_response)` (returning the reasons from T009) in `zerver/lib/history_import/downloads.py`

### Archive reading and mapping (shared by preview and run)

- [X] T019 Implement `RemoteArchiveFile` (seekable, read-only, HTTP `Range` reads through `history_import_session`, 1 MiB read-ahead, `HEAD`/`Range: bytes=0-0` probe that raises a `FailureReason.ARCHIVE_LINK_NO_RANGE_SUPPORT` error when ranges aren't supported), `open_archive(history_import)` (link → `RemoteArchiveFile`, upload → stored file via `zerver/lib/upload/`), and `compute_archive_fingerprint(file)` (size + SHA-256 of the central-directory bytes) in `zerver/lib/history_import/archive.py`, setting data-model.md `HistoryImport.archive_size` and `HistoryImport.archive_fingerprint` (research R3, R4; depends on T018)
- [X] T020 Extend `safe_extract_zip` in `zerver/data_import/import_util.py` with keyword-only limits used by History Import: reject symlinks and non-regular entries, count actual decompressed bytes against `HISTORY_IMPORT_MAX_UNCOMPRESSED_BYTES`, and reject more than `HISTORY_IMPORT_MAX_ARCHIVE_MEMBERS` members (data-model.md §10), raising an error mapped to `FailureReason.ARCHIVE_UNSAFE` (research R5; depends on T008)
- [X] T021 Write tests in `zerver/tests/test_history_import_archive.py`: the range reader reads only the central directory and named members (assert requested byte ranges with T005's mock), a server without range support, fingerprint stability and change detection, and each malicious archive from `build_malicious_zip` is rejected with nothing written outside the destination directory (quickstart #5, #7; depends on T019, T020)
- [X] T022 Implement per-source metadata readers in `zerver/lib/history_import/preview.py` (`read_slack_metadata`, `read_mattermost_metadata`, `read_microsoft_teams_metadata`, reading only the members listed in research R3's table), and `build_person_mapping(realm, people)` and `build_channel_mapping(realm, channels)`. People are matched by `delivery_email__iexact` including deactivated users and excluding bots; people without an email become `placeholder`; case-insensitive duplicates map to one account. Channels are normalized with the converter's rules and matched with `name__iexact` including archived channels. Output follows data-model.md `HistoryImport.person_mapping` (§4) and `HistoryImport.channel_mapping` (§5). Raise errors mapped to `FailureReason.ARCHIVE_UNREADABLE` and `FailureReason.ARCHIVE_WRONG_SOURCE` (research R11, R12; depends on T019)

### Import lifecycle: actions, events, worker, scheduler, API

- [X] T023 Implement in `zerver/actions/history_imports.py`, each transition in `transaction.atomic` with `select_for_update` and the audit entry from data-model.md §8 (`acting_user` = human or `None`): `do_create_history_import` (→ `PREVIEWING`, store data-model.md `HistoryImport.encrypted_credentials` via T017, enqueue `build_preview`), `do_complete_history_import_preview` (→ `PREVIEW_READY`, store mappings and fingerprint) and `do_fail_history_import` (from `PREVIEWING` or `RUNNING`; sets data-model.md `HistoryImport.failure_reason` and `HistoryImport.failure_details`), `do_submit_history_import` (owner path only: → `APPROVED` with `approved_by=self`, data-model.md `HistoryImport.date_submitted`, `HistoryImport.submitted_by`, `HistoryImport.approved_by`, `HistoryImport.date_approved`), `do_cancel_history_import` (creator from `PREVIEWING`/`PREVIEW_READY`/`AWAITING_APPROVAL`, owner also from `APPROVED`; sets data-model.md `HistoryImport.cancelled_by`), `do_start_history_import` (system, `APPROVED` → `RUNNING`, `HistoryImport.date_started`), `do_complete_history_import` (→ `COMPLETED`, `HistoryImport.date_ended`, delete the working directory), and a shared `purge_history_import_secrets` that clears data-model.md `HistoryImport.encrypted_credentials` and `HistoryImport.archive_url`, deletes the stored archive and clears `HistoryImport.archive_path_id` at every terminal transition (FR-009; depends on T014, T015, T017)
- [X] T024 Add the `history_import` event (`op: add | update`) with the serializer `history_import_to_dict(history_import, user)` in `zerver/lib/history_import/__init__.py` (never includes credentials; returns `archive.host`/`archive.path` without query string for data-model.md `HistoryImport.archive_url`; `has_credentials`; `can_resume`; timestamps in UNIX seconds), send it from every transition in `zerver/actions/history_imports.py` to owners and members of `can_import_history_group`, and add the event schema to `zerver/lib/event_types.py` (contracts/rest-api.md "HistoryImport object", "Events"; depends on T023)
- [X] T025 Create `HistoryImportWorker` in `zerver/worker/history_import.py` (`@assign_queue("history_import")`, `MAX_CONSUME_SECONDS = None`) handling `build_preview` (open archive, fingerprint, metadata readers, mappings, then `do_complete_history_import_preview` or `do_fail_history_import`) and `run_import` (calls `run_history_import` from `zerver/lib/history_import/run.py`, a stub that raises until US1). Add `history_import` to `$base_queues` in `puppet/zulip/manifests/app_frontend_base.pp`, and document the queue in `docs/subsystems/queuing.md` (research R9; depends on T022, T023)
- [X] T026 Create the management command `zerver/management/commands/run_history_imports.py` (loop every 60 s, `--once` flag for tests): in one transaction with `select_for_update(skip_locked=True)`, count `RUNNING` imports server-wide and, while fewer than `HISTORY_IMPORT_MAX_CONCURRENT_RUNS`, claim the earliest-due `APPROVED` import (data-model.md `HistoryImport.scheduled_start_time`, `NULL` scheduled time when `HistoryImport.start_as_soon_as_approved`) with `do_start_history_import` and enqueue `run_import` with `queue_event_on_commit`. Skip realms where `is_history_import_enabled` is false. Add the supervisor program `zulip_run_history_imports` to `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` next to `zulip_deliver_scheduled_messages` (research R9, FR-017; depends on T023)
- [X] T027 Create `zerver/views/history_imports.py` with `list_history_imports` (`GET /realm/history_imports`, newest first, preview reduced to top-level counts), `get_history_import` (`GET /realm/history_imports/{import_id}`), `create_history_import` (`POST /realm/history_imports`; validates `source`, `https`-only `archive_url` up to 4096 chars per data-model.md `HistoryImport.archive_url`, credentials shape per source and validity with `slack.check_token_access` / a Graph token fetch before saving), `submit_history_import` and `cancel_history_import`. Every view checks `is_history_import_enabled` and `can_import_history()`, returns `404 "Invalid import ID"` across realms, and enforces creator-only for non-owners. Register routes in `zproject/urls.py` (contracts/rest-api.md; depends on T012, T016, T023, T024)
- [X] T028 Document the endpoints from T027, the `HistoryImport` object, `realm_history_import_enabled` and the `history_import` event in `zerver/openapi/zulip.yaml` with the ZF placeholder note, and add bullets to `api_docs/unmerged.d/ZF-XXXXXX.md` (depends on T006, T027)
- [X] T029 Write lifecycle tests in `zerver/tests/test_history_import.py`: create with each source (valid and invalid credentials, non-`https` link), preview success and failure through the worker, owner submit auto-approves, cancel rules by role and status, purge clears credentials and archive at each terminal state, cross-realm `404`, the feature gate (quickstart #18: endpoints return 400, scheduler skips), and the scheduler's 2-run cap and queueing of a third due import (quickstart #14). Add `history_import` event cases to `zerver/tests/test_events.py` (depends on T025–T028)

**Checkpoint**: An owner can create an import through the API, get a preview, submit it (auto-approved), and the scheduler claims it. The run itself is still a stub.

---

## Phase 3: User Story 1 - Import a workspace's history into the existing organization (Priority: P1) 🎯 MVP

**Goal**: An approved import downloads, unpacks and converts the export, then merges channels, DMs, people, messages and files into the existing organization silently and resumably (plan commit 9, plus the upload hook and the first part of the web section from commits 8 and 10).

**Independent Test**: In an organization with existing channels, users and messages, an owner starts a Slack import from `slack_overlap` with "start as soon as approved", runs `./manage.py run_history_imports --once` and processes the queue. Imported channels, messages, DMs, accounts and files appear with correct senders and timestamps, and existing data is untouched (quickstart #1–#4).

### Tests for User Story 1

- [X] T030 [P] [US1] Write merge-writer tests in `zerver/tests/test_history_import_merge.py`: US1-AS1 (`design` merged with settings unchanged, `announcements` created with source name, description and privacy), US1-AS2 (sender is the matched account, original `date_sent`; ordering among imported messages by `(date_sent, source key)`, and after pre-existing messages per research R2), US1-AS3 (thread topics; other messages in `imported from Slack`), US1-AS4 (DMs land in the existing DM recipient), US1-AS5 (all `UserMessage` rows `read`, no mention flags, empty mail outbox, nothing queued for push, no edit history), current vs. former members subscribed, private-channel merge subscribes nobody new and records `not_subscribed_to_private_channels` (quickstart #17), custom emoji whose name exists keeps the existing emoji, and reactions/starred carry over
- [X] T031 [P] [US1] Write file and run tests in `zerver/tests/test_history_import_merge.py`: US1-AS6 (`Attachment` owned by the sender and linked from the message), US1-AS7 (a host returning 500 on every attempt and a Smokescreen 407 keep the original link and appear in `summary.failed_files` with reasons `http_error` and `blocked_host`), credentials sent only to Slack hosts during a run (quickstart #16), a resumed run after an exception in batch N writes exactly the fixture's message count with no duplicates (quickstart #15), and a run whose archive fingerprint changed after approval fails with `archive_changed` before writing anything
- [X] T032 [P] [US1] Write tusd tests in `zerver/tests/test_tusd.py`: pre-create with `history_import: "1"` metadata requires `can_import_history()`, rejects `Upload-Length` above `MAX_WEB_DATA_IMPORT_SIZE_MB` with the message in contracts/rest-api.md that points to archive links, and the finish hook returns an `uploaded_archive_id` accepted by `POST /realm/history_imports`

### Implementation for User Story 1

- [X] T033 [US1] Add a keyword-only `history_import: HistoryImport | None = None` parameter to `do_create_user` in `zerver/actions/create_user.py` that skips signup notifications and adds `{"history_import_id": id}` to the `USER_CREATED` audit `extra_data` (research R11, data-model.md §8)
- [X] T034 [US1] Implement user and channel steps of the merge writer in `zerver/lib/history_import/merge.py`: `merge_users` (resolve `matched` from data-model.md `HistoryImport.person_mapping`; create `created` accounts with `do_create_user(password=None, acting_user=None, role=UserProfile.ROLE_MEMBER, add_initial_stream_subscriptions=False, history_import=...)` using source name, avatar and time zone; create `placeholder` accounts as deactivated mirror dummies following `zerver/data_import/user_handler.py`; write Zulip IDs back to the mapping so the step is idempotent; never write matched accounts), `merge_channels` (create channels with `create_stream_if_needed(..., acting_user=None)` and source name, description and privacy, store the stream ID in data-model.md `HistoryImport.channel_mapping`; leave merged channels untouched per FR-024), `merge_subscriptions` (`bulk_add_subscriptions(acting_user=None)` for current members; for merges into existing private channels, record would-be subscribers without access instead) and `merge_emoji` (skip names that already exist; `author=None`). Record completion flags in data-model.md `HistoryImport.progress` (research R11–R13; depends on T033)
- [X] T035 [US1] Implement message writing in `zerver/lib/history_import/merge.py`: sort converted messages by `(date_sent, source key)`, cut into 1000-message batches, and in one transaction per batch allocate IDs, render Markdown with the realm's processor, resolve DM recipients with `get_recipient_for_direct_messages` / `get_or_create_direct_message_group` from `zerver/lib/recipient_users.py`, bulk-insert `Message` (sending client `ZulipDataImport`, no edit history), `UserMessage` (subscribers of the target channel at write time and DM participants, `read` set, mention flags never set, `starred` when provided), `Reaction` and `Attachment` rows (owned by the sender), replace links to failed files with the original URL and skip their `Attachment`, and update `progress["last_committed_batch"]` in data-model.md `HistoryImport.progress`. Skip batches `<= last_committed_batch`. After the last batch, update `Stream.first_message_id` for affected channels and flush message caches (research R2, R10, R13; FR-026–FR-033; depends on T034)
- [X] T036 [US1] Implement `run_history_import(history_import)` in `zerver/lib/history_import/run.py`: create data-model.md `HistoryImport.working_directory` under `IMPORT_TMPFILE_DIRECTORY/history-import-<id>/`, download the archive through `history_import_session`, re-verify `compute_archive_fingerprint` against data-model.md `HistoryImport.archive_fingerprint` (fail with `ARCHIVE_CHANGED`), unpack with `safe_extract_zip` and the History Import limits, run the source's converter with `default_topic_name=f"imported from {source}"`, decrypted credentials and T009's `failed_downloads` collector, then call the merge steps from T034–T035 and `do_complete_history_import` with a summary (data-model.md `HistoryImport.summary`, §7) including failed files without query strings. On error call `do_fail_history_import`; set data-model.md `HistoryImport.resumable_until` (now + `HISTORY_IMPORT_RESUME_RETENTION_DAYS`) and keep the working directory only when the failure was in the writing phase. Wire it into `run_import` in `zerver/worker/history_import.py` (research R1, R5, R7, R10; depends on T035)
- [X] T037 [P] [US1] Add a History Import branch to the tusd pre-create and finish hooks in `zerver/views/tusd.py` for authenticated users with `can_import_history()`: enforce `MAX_WEB_DATA_IMPORT_SIZE_MB` with the error text in contracts/rest-api.md, set `path_id = history-import/<realm_id>/<random>/archive.zip`, return a signed `uploaded_archive_id` valid 24 h, and accept it in `create_history_import` in `zerver/views/history_imports.py` to set data-model.md `HistoryImport.archive_path_id` and `HistoryImport.archive_filename`. Make sure the existing upload cleanup removes unattached uploads under the prefix after 24 h (research R16)
- [X] T038 [US1] Add the Import history settings section: `web/src/settings_history_imports.ts` (modeled on `web/src/settings_exports.ts`: list with `ListWidget`, create modal with source radio, source-dependent credential fields linking to the "import from" help articles, **Upload file** via Uppy/tus or **Link** (`https` only) with inline validation, and a detail page at `#organization/import-history/<id>` showing `previewing` and a basic `ready` state with an owner **Start import** button), templates `web/templates/settings/history_imports_admin.hbs`, `web/templates/settings/history_import_create_modal.hbs` and `web/templates/settings/history_import_detail.hbs`, wiring in `web/src/admin.ts` and `web/src/settings_sections.ts`, `history_import` event handling in `web/src/server_events_dispatch.js`, and `realm_history_import_enabled` / `realm_can_import_history_group` in `web/src/state_data.ts`. Hide the section when the feature is disabled or the user lacks access (contracts/ui.md items 1–3)
- [X] T039 [P] [US1] Add node tests for the pure functions of `web/src/settings_history_imports.ts` (status labels, list row data, link validation) in `web/tests/settings_history_imports.test.cjs`
- [X] T040 [US1] Add the `uploaded_archive_id` parameter and the tusd `history_import` metadata to `zerver/openapi/zulip.yaml`, add a bullet to `api_docs/unmerged.d/ZF-XXXXXX.md`, and run `/visual-test` on the list, create modal (each source, upload and link) and previewing states in light and dark themes and at narrow widths (depends on T037, T038)

**Checkpoint**: An owner can import a Slack, Mattermost or Teams export end to end from the UI or API. MVP complete.

---

## Phase 4: User Story 2 - Preview what an import will do and exclude channels (Priority: P1)

**Goal**: The preview shows channel, people and volume counts, merges and warnings. Channels can be excluded before submitting. The creator is notified when the preview is ready or has failed (plan commits 7–8).

**Independent Test**: Create an import from a range-capable mocked link to `slack_overlap`. The preview counts match the fixture, `design` shows as a merge into existing `#design`, only central-directory and metadata ranges are requested, and an excluded channel is skipped entirely by the run (quickstart #5–#7).

### Tests for User Story 2

- [X] T041 [P] [US2] Write preview tests in `zerver/tests/test_history_import.py`: preview counts, merges, estimates and date range match `slack_overlap`, `mattermost_minimal` and `microsoft_teams_minimal` (US2-AS1); each warning type in data-model.md §3; a private merge appears with `zulip_stream_id: null` for an import manager without access and with the name for owners; a non-export zip, a wrong-source zip and an unreadable link fail with the matching failure reason and can't be submitted (US2-AS4); the creator gets the preview-ready and preview-failed DMs
- [X] T042 [P] [US2] Write an exclusion test in `zerver/tests/test_history_import_merge.py`: an excluded source channel creates no stream, messages, attachments or subscriptions (US2-AS2, quickstart #6), and `PATCH` with an unknown channel ID returns `400 "Unknown channel: C99"`

### Implementation for User Story 2

- [X] T043 [US2] Implement `build_preview_document(realm, metadata, person_mapping, channel_mapping)` in `zerver/lib/history_import/preview.py` producing data-model.md `HistoryImport.preview` (§3): `channels_to_create`, `channel_merges` (with `invite_only`, `is_archived`, and `topics_with_existing_messages`), people counts, `estimated_message_count`, `estimated_file_count` and `date_range` from central-directory estimates (research R3), `dm_conversations_with_existing_messages`, and warnings `email_collision`, `email_not_allowed` (realm sign-up restrictions), `seat_limit` (only when `corporate` billing is enabled), `previous_import` (completed import of the same `source_workspace.id`) and `renamed_channel`. Call it from `build_preview` in `zerver/worker/history_import.py`
- [X] T044 [US2] Redact `channel_merges[*]` for private channels the viewer can't access (`zulip_stream_id: null`, `invite_only: true`) in `history_import_to_dict` in `zerver/lib/history_import/__init__.py`, using the existing stream-metadata access helpers in `zerver/lib/streams.py` (research R12)
- [X] T045 [US2] Add `excluded_source_channel_ids` editing to a new `update_history_import` view (`PATCH /realm/history_imports/{import_id}`, allowed only in `ready`) in `zerver/views/history_imports.py` and a `do_update_history_import_exclusions` action in `zerver/actions/history_imports.py` validating IDs against the preview (data-model.md `HistoryImport.excluded_source_channel_ids`). At submission, mark excluded channels `action: "exclude"` in data-model.md `HistoryImport.channel_mapping`, and make `zerver/lib/history_import/merge.py` and the converter input skip excluded channels' messages, files and memberships (FR-012)
- [X] T046 [US2] Implement the preview-ready and preview-failed Notification Bot DMs to the creator in `zerver/lib/history_import/notifications.py` (`internal_send_private_message` from Notification Bot, `override_language(recipient.default_language)`, link to `#organization/import-history/<id>`, failure-reason text for each data-model.md `HistoryImport.failure_reason` code; contracts/notifications.md) and send them from `do_complete_history_import_preview` and `do_fail_history_import` in `zerver/actions/history_imports.py`
- [X] T047 [US2] Document `PATCH /realm/history_imports/{import_id}` (`excluded_source_channel_ids`) and the full preview schema in `zerver/openapi/zulip.yaml`, and add a bullet to `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T048 [US2] Render the `ready` state in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_detail.hbs`: counts after exclusions (derived client-side from `excluded_source_channel_ids`), the merge list as "`#design` → existing channel `#design`" with the 🔒 marker and "an existing private channel" for redacted merges, the "imported messages will appear after existing messages" label (research R2), estimates labelled as estimates, warnings, per-channel include checkboxes, and the failure reason for failed previews. Add tests for the derived counts to `web/tests/settings_history_imports.test.cjs`, and run `/visual-test` on the `ready` state with long channel and workspace names, warnings, a German locale, light and dark themes, and narrow widths (contracts/ui.md item 3)

**Checkpoint**: US1 and US2 work independently: imports show an accurate preview and respect exclusions.

---

## Phase 5: User Story 3 - Owner approval and scheduling (Priority: P1)

**Goal**: Non-owner import managers submit for approval. Every owner gets a DM to approve or decline. Imports start at the chosen time. Running imports are locked.

**Independent Test**: `iago` (administrator, not owner) submits a fixture import scheduled 1 hour ahead. Every owner gets a DM, the import doesn't run before approval, approval queues it, it starts at the scheduled time, and declining ends it with credentials and archive purged (quickstart #8–#9).

### Tests for User Story 3

- [X] T049 [P] [US3] Write approval tests in `zerver/tests/test_history_import.py` for US3-AS1 through US3-AS7: every active owner gets the DM; scheduler doesn't start an `awaiting_approval` import; approve records the owner and time and starts at the scheduled time (use `time_machine`); decline purges and DMs the creator; an owner's submit skips approval; schedule change keeps approval; owner cancel of an approved import; non-owner cancel of an approved import is rejected; `PATCH`/cancel while `running` returns the contracts' 400 errors; approve/decline by a non-owner returns `400 "Must be an organization owner"`; audit entries for submit, approve and decline

### Implementation for User Story 3

- [X] T050 [US3] Extend `do_submit_history_import` in `zerver/actions/history_imports.py` with the non-owner path (→ `AWAITING_APPROVAL`) and add `do_approve_history_import` and `do_decline_history_import` (owners only, from `AWAITING_APPROVAL`; set data-model.md `HistoryImport.approved_by`, `HistoryImport.date_approved`, `HistoryImport.declined_by`, `HistoryImport.date_ended`; decline purges secrets), with audit entries per data-model.md §8
- [X] T051 [US3] Add `do_update_history_import_schedule` in `zerver/actions/history_imports.py` for `ready`, `awaiting_approval` and `approved` (keeps approval; validates data-model.md `HistoryImport.start_as_soon_as_approved` and `HistoryImport.scheduled_start_time`), and accept `start_as_soon_as_approved` and `scheduled_start_time` in `update_history_import` in `zerver/views/history_imports.py`. Return `400 "This import can no longer be changed."` from `running` and terminal states
- [X] T052 [US3] Add `approve_history_import` and `decline_history_import` views (`POST .../approve`, `POST .../decline`) to `zerver/views/history_imports.py` with routes in `zproject/urls.py`, and return `400 "This import is not awaiting approval."` from other statuses (contracts/rest-api.md)
- [X] T053 [US3] Add the approval-request DM to every active owner (preview summary block with channel counts, merges with private-channel marking and redaction, people counts, estimates and warnings; start time with `<time:…>`), and the approved, declined and cancelled DMs, to `zerver/lib/history_import/notifications.py` with silent mentions (`@_**name**`), and send them from the actions in `zerver/actions/history_imports.py` (contracts/notifications.md)
- [X] T054 [US3] Document `submit`, `approve`, `decline`, `cancel` and the schedule parameters of `PATCH` in `zerver/openapi/zulip.yaml`, and add a bullet to `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T055 [US3] Add the start choice ("Start as soon as approved" or a `flatpickr` date-time picker, as for scheduled messages), **Submit for approval** vs. **Start import**, the `awaiting_approval` state (**Approve**/**Decline** for owners, "Waiting for approval from an organization owner" for the creator), and the `approved` state (**Edit schedule**, **Cancel** for owners) to `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_detail.hbs`. Run `/visual-test` on both roles' views in light and dark themes and at narrow widths (contracts/ui.md item 3)

**Checkpoint**: All P1 stories are complete. Non-owners can run imports with owner approval.

---

## Phase 6: User Story 4 - People and roles carry over safely (Priority: P2)

**Goal**: Source roles map to Zulip roles per FR-022; matched accounts' roles only increase and their status never changes; unmatched people get mapped roles and source status; owners see every role increase.

**Independent Test**: Import a fixture with a matched member who was a source admin, a Zulip-deactivated/source-active match, a Zulip-active/source-deactivated match, an unmatched person and a no-email bot. Check each account's resulting role and status (quickstart #10).

### Tests for User Story 4

- [X] T056 [P] [US4] Write one test per row of the FR-022 role table and tests of `more_privileged()` in `zerver/tests/test_history_import.py`
- [X] T057 [P] [US4] Write people tests in `zerver/tests/test_history_import_merge.py` for US4-AS1 through US4-AS5 (attribution keeps name, avatar, time zone and settings; Member→Administrator raised; Administrator stays Administrator when source maps to Member; deactivated stays deactivated; active stays active; unmatched account has the mapped role, source status, no password and no email sent; placeholder deactivated), and check that role changes, creations and deactivations have `acting_user=None` and `history_import_id` in audit `extra_data`. Add a preview and approval-DM test for US4-AS6 in `zerver/tests/test_history_import.py`

### Implementation for User Story 4

- [X] T058 [US4] Implement the FR-022 role tables (one dict per source, keyed by the converters' `source_role` from T010) and `more_privileged(role_a, role_b)` (lower `UserProfile.ROLE_*` value is more privileged) in `zerver/lib/history_import/roles.py` (research R11)
- [X] T059 [US4] Fill `source_role`, `mapped_role`, `resulting_role`, `source_active` and `resulting_active` in `build_person_mapping` in `zerver/lib/history_import/preview.py` with the matched-account invariants of data-model.md `HistoryImport.person_mapping` (§4), and add `role_increases` (every increase, with current and new role) and `people_created_active` to data-model.md `HistoryImport.preview` in `build_preview_document` (depends on T058)
- [X] T060 [US4] In `merge_users` in `zerver/lib/history_import/merge.py`, create unmatched accounts with `mapped_role` instead of Member, deactivate source-deactivated or deleted unmatched accounts with `do_deactivate_user(acting_user=None)` without notifications, and raise matched accounts' roles with `do_change_user_role(acting_user=None)`, adding `history_import_id` to those audit entries in `zerver/actions/users.py` and `zerver/actions/create_user.py` as needed. Never write matched accounts' name, avatar, time zone, settings or active status (FR-019–FR-021, data-model.md §8; depends on T059)
- [X] T061 [US4] List each role increase to Administrator or Organization owner by name in the approval-request preview summary in `zerver/lib/history_import/notifications.py` (US4-AS6, contracts/notifications.md)
- [X] T062 [US4] Add the role-increases table (owner and administrator increases highlighted) to the `ready` and `awaiting_approval` states in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_detail.hbs`, and run `/visual-test` on it with many rows and long names

**Checkpoint**: Roles and statuses follow FR-018–FR-022 and SC-007.

---

## Phase 7: User Story 5 - Archive links that expire (Priority: P2)

**Goal**: Until the run starts, the archive link can be replaced by one serving the same archive without losing preview, approval or schedule. An expired link at start fails clearly.

**Independent Test**: Approve a link import, `PATCH` a URL serving the same archive (approval kept), then a URL serving a different archive (400), then let a scheduled run start against an expired URL (`failed` with `archive_link_invalid`) (quickstart #11).

### Tests for User Story 5

- [X] T063 [P] [US5] Write link-update tests in `zerver/tests/test_history_import.py`: same-archive URL keeps preview, approval and schedule (US5-AS1); different-archive URL returns `400 "This link serves a different archive than the one that was previewed."` and nothing changes (US5-AS2); an unreachable or non-range URL returns `400 "The archive link is not valid: <reason>"`; link updates are rejected for uploaded archives and while `running`; a 403 at run start fails the import with `archive_link_invalid` (US5-AS3)

### Implementation for User Story 5

- [X] T064 [US5] Add `do_update_history_import_archive_url` in `zerver/actions/history_imports.py` for `ready`, `awaiting_approval` and `approved` link imports: probe the new URL with `RemoteArchiveFile` and `compute_archive_fingerprint`, and replace data-model.md `HistoryImport.archive_url` only when size and data-model.md `HistoryImport.archive_fingerprint` match; otherwise reject (research R4, decision: reject rather than reset approval). Accept `archive_url` in `update_history_import` in `zerver/views/history_imports.py`
- [X] T065 [US5] Classify 4xx responses and expired pre-signed links when downloading the archive in `run_history_import` in `zerver/lib/history_import/run.py` as `FailureReason.ARCHIVE_LINK_INVALID`, and Smokescreen-blocked archive hosts as `FailureReason.ARCHIVE_HOST_BLOCKED` (data-model.md `HistoryImport.failure_reason`), with a `failure_details` that never contains the query string (data-model.md `HistoryImport.failure_details`)
- [X] T066 [US5] Document the `archive_url` parameter of `PATCH` in `zerver/openapi/zulip.yaml` and add a bullet to `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T067 [US5] Add **Update archive link** (link imports in `ready`, `awaiting_approval` and `approved`) with inline errors to `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_detail.hbs`, and run `/visual-test` on the dialog and its error state

**Checkpoint**: Expiring pre-signed links no longer cause failed weekend runs, and an approval never applies to different content.

---

## Phase 8: User Story 6 - Follow progress and get a completion summary (Priority: P3)

**Goal**: The page shows the current phase and counts while running. The creator and every owner get a summary DM on completion or failure. Failed writing-phase runs can be resumed.

**Independent Test**: Run a fixture import and check that `progress.phase` passes through every phase with counts, and that the completion DM to the creator and owners lists all summary counts. Force a writing failure and resume it (quickstart #12, #15).

### Tests for User Story 6

- [X] T068 [P] [US6] Write progress and notification tests in `zerver/tests/test_history_import.py`: phases `downloading_archive` → `converting` → `downloading_files` → `writing` with counts (US6-AS1); progress `update` events throttled to one per 30 s; completion DM to the creator and every active owner with every summary count, the first 20 failed files plus "and N more", the `blocked_host` note and people not added to private channels (US6-AS2); failure DM with reason, phase reached and counts so far, sent for an `archive_link_invalid` start failure too (US6-AS3, US5-AS3); a stale heartbeat marks the import `failed` with `worker_stalled`; Resume from `failed` only within `resumable_until`, by the creator or an owner, writes no duplicates; `failed_files` is capped at 10,000 with `failed_files_truncated`

### Implementation for User Story 6

- [X] T069 [US6] Add a progress callback to `run_history_import` in `zerver/lib/history_import/run.py` (and through the converters' download loop via `zerver/data_import/import_util.py`) that updates data-model.md `HistoryImport.progress` phase and counts (§6) and data-model.md `HistoryImport.last_heartbeat` at least every 5 minutes, and sends a throttled `history_import` `update` event (at most once per 30 s) via `zerver/actions/history_imports.py` (research R9, contracts/rest-api.md "Events")
- [X] T070 [US6] Make the scheduler in `zerver/management/commands/run_history_imports.py` fail `RUNNING` imports whose data-model.md `HistoryImport.last_heartbeat` is older than 30 minutes with `FailureReason.WORKER_STALLED` (research R9)
- [X] T071 [US6] Assemble the completion summary in `zerver/lib/history_import/run.py` exactly as data-model.md `HistoryImport.summary` (§7), including the partial summary and `phase_reached` on failure, and implement the completion and failure DMs to the creator and every active owner in `zerver/lib/history_import/notifications.py`, sent from `do_complete_history_import` and `do_fail_history_import` in `zerver/actions/history_imports.py` (FR-040, contracts/notifications.md)
- [X] T072 [US6] Add `do_resume_history_import` in `zerver/actions/history_imports.py` (`FAILED` with data-model.md `HistoryImport.resumable_until` in the future → `RUNNING`, writing phase only, audit `HISTORY_IMPORT_STARTED` with `{"resumed": true}`), a `resume_history_import` view (`POST .../resume`) in `zerver/views/history_imports.py` with a route in `zproject/urls.py`, `can_resume` in the serializer, and a cleanup step in the scheduler that deletes expired working directories (research R10)
- [X] T073 [US6] Document `progress`, `summary`, `can_resume` and `POST .../resume` in `zerver/openapi/zulip.yaml` and add a bullet to `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T074 [US6] Render the `running` state (phase and counts, live-updated from `history_import` events) and the terminal states (summary or failure reason, **Resume** when `can_resume`) in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_detail.hbs`, add node tests for phase and count formatting to `web/tests/settings_history_imports.test.cjs`, and run `/visual-test` on running, completed (with many failed files) and failed states in light and dark themes, at narrow widths and in a German locale

**Checkpoint**: Operators can follow multi-hour runs and recover from writing-phase failures.

---

## Phase 9: User Story 7 - Control who can import history (Priority: P3)

**Goal**: Owners pick the **Who can import history** group in Organization permissions. The backend setting and owner-only check already exist from Phase 2.

**Independent Test**: An owner changes the setting to a custom group. Members of that group see the page and can create imports; administrators outside the group can't; a non-owner administrator can't change the setting (quickstart #13).

### Tests for User Story 7

- [X] T075 [P] [US7] Write access tests in `zerver/tests/test_history_import.py`: with the default setting an administrator can list and create and a member gets `400 "Insufficient permission"` (US7-AS1); with a custom group, its non-admin members can, and an administrator outside it can't; owners always can

### Implementation for User Story 7

- [X] T076 [US7] Add the **Who can import history** group-setting picker next to the other owner-only settings in `web/templates/settings/organization_permissions_admin.hbs`, register it in `web/src/settings_config.ts` / `web/src/settings_org.ts` / `web/src/settings_components.ts` using the existing group-setting pill widget, show it only when `realm_history_import_enabled`, disable it for non-owners with the standard tooltip, and show or hide the Import history section live when the user's access changes. Add node tests in the existing settings test files under `web/tests/`, and run `/visual-test` as owner and as a non-owner administrator

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, full validation, security review, and the spec deviation sign-off

- [X] T077 [P] Write the help center article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` following `docs/documentation/helpcenter.md` (permissions, starting an import, preview, approval and scheduling, updating links, progress and summary, ordering of imported messages in existing conversations, what isn't imported), and add it to the sidebar in `starlight_help/astro.config.mjs` if articles are listed there (research R18)
- [X] T078 [P] Update `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx` and `starlight_help/src/content/docs/import-from-microsoft-teams.mdx` to link to the new article instead of telling customers to email support to delete their organization (Rocket.Chat unchanged)
- [X] T079 [P] Document `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_ENABLED_REALMS` and the other settings from data-model.md §10 in `docs/production/settings.md`, and the `[http_proxy] allow_addresses` / `allow_ranges` guidance for internal file hosts in `docs/production/deployment.md` (research R6, R18)
- [X] T080 Run `./tools/lint` on all changed files, `./tools/test-backend --coverage zerver.tests.test_history_import zerver.tests.test_history_import_merge zerver.tests.test_history_import_archive` (100% coverage of `zerver/lib/history_import/`), the converter, import/export, events, OpenAPI and realm suites listed in quickstart.md, `./tools/test-js-with-node` and `./tools/test-migrations`
- [X] T081 Walk through every scenario in `specs/001-history-import/quickstart.md` manually in `./tools/run-dev` as `desdemona@zulip.com` and `iago@zulip.com`, and run `/visual-test` over every state in `specs/001-history-import/contracts/ui.md` (light/dark, narrow/wide, long names, non-English locale)
- [X] T082 Run `/security-review` over the branch, focusing on the SSRF surface (`zerver/lib/history_import/downloads.py`, `zerver/lib/history_import/archive.py`), credential storage and scoping (`zerver/lib/history_import/credentials.py`, `credential_headers_for_url` in `zerver/data_import/import_util.py`), archive unpacking (`safe_extract_zip`), role increases and private-channel access (`zerver/lib/history_import/merge.py`), and confirm no API response, log line or `failure_details` contains credentials or pre-signed query strings
- [X] T083 Get product sign-off on spec deviation R2 (imported messages appear after existing messages in merged conversations) and amend FR-028, US1-AS2 and US1-AS4 in `specs/001-history-import/spec.md`. Do not merge until this is resolved (plan.md Complexity Tracking)
- [X] T084 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) and split the prep commits from T007–T010 into their own PR as plan.md suggests

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. Inside it: prep T007–T010 → setting T011–T013 → model T014–T018 → archive/mapping T019–T022 → lifecycle T023–T029.
- **US1 (Phase 3)**: Depends on Phase 2.
- **US2 (Phase 4)**: Depends on Phase 2. T045's merge-writer skip touches `zerver/lib/history_import/merge.py`, so do it after T035 if US1 is in progress. Its UI task T048 extends the detail page from T038.
- **US3 (Phase 5)**: Depends on Phase 2. Shares `zerver/actions/history_imports.py`, `zerver/views/history_imports.py` and the detail template with US2, so don't edit those in parallel. The approval DM's preview summary uses T043's preview document when present.
- **US4 (Phase 6)**: Depends on US1 (T034 `merge_users`). T061 extends T053's approval DM.
- **US5 (Phase 7)**: Depends on Phase 2 and on US1's `run.py` (T036) for T065. The failure DM in US5-AS3 comes from US6 (decision 7).
- **US6 (Phase 8)**: Depends on US1 (T036 `run.py`).
- **US7 (Phase 9)**: Depends only on Phase 2 (T011–T013) and on T038 for hiding the section live.
- **Polish (Phase 10)**: Depends on all stories.

### User Story Dependencies

```text
Phase 1 → Phase 2 ─┬─► US1 (MVP) ─┬─► US4
                   │              ├─► US5 (run-start part)
                   │              └─► US6
                   ├─► US2 ──(shared files)──► US3
                   └─► US7
```

### Within Each User Story

- Write tests together with the implementation and commit them in the same commit.
- Models → lib → actions → views → OpenAPI/changelog → web UI → visual check.
- A story is complete before the next one of lower priority starts.

### Parallel Opportunities

- Setup: T002, T003, T004 in parallel.
- Phase 2: prep T007, T008, T010 in parallel; T015, T016, T017, T018 in parallel after T014.
- US1: T030, T031, T032 (tests) in parallel; T037 (tusd) and T039 (node tests) in parallel with the merge writer T034–T036.
- US2: T041 and T042 in parallel. US2 backend work (T043, T044) can proceed while US1's merge writer is built.
- US4 tests T056/T057, US5 test T063, US6 test T068 and US7 test T075 can each start as soon as their story starts.
- US7 (T075–T076) is independent of US2–US6 and can be done by a separate developer after Phase 2.
- Polish docs T077, T078, T079 in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write merge-writer tests in zerver/tests/test_history_import_merge.py (US1-AS1..AS5)"
Task: "Write file and run tests in zerver/tests/test_history_import_merge.py (US1-AS6/AS7, resume, credential scope)"
Task: "Write tusd tests in zerver/tests/test_tusd.py"

# While the merge writer (T034 → T035 → T036) is built:
Task: "Add a History Import branch to the tusd hooks in zerver/views/tusd.py"
Task: "Add node tests in web/tests/settings_history_imports.test.cjs"
```

## Parallel Example: Phase 2 prep

```bash
Task: "Route Slack/Teams API calls through OutgoingSession in zerver/data_import/slack.py and microsoft_teams.py"
Task: "Extract safe_extract_zip into zerver/data_import/import_util.py"
Task: "Add default_topic_name and source_role to the three converters"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (prep commits, setting, model, lifecycle).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run quickstart scenarios #1–#4 and #14–#16 as an owner.
5. The MVP is owner-only in practice (non-owners can't submit until US3) and uses conservative role defaults (until US4).

### Incremental Delivery

1. Setup + Foundational → lifecycle works through the API.
2. US1 → end-to-end import (MVP).
3. US2 → informative preview and exclusions.
4. US3 → non-owner import managers with owner approval and scheduling. All P1 stories done; this is the minimum for the design-partner rollout.
5. US4 → role carry-over.
6. US5 → link updates for large exports.
7. US6 → progress, summary DMs, resume.
8. US7 → permission picker UI.
9. Polish → docs, full validation, security review, R2 sign-off.

### Commit Grouping

Map tasks onto plan.md's commit sequence: commits 1–4 = T007–T010; commit 5 = T011–T013 (+ T076 if the UI ships with the setting); commit 6 = T014–T018; commit 7 = T019–T022, T043–T044; commit 8 = T023–T029, T037, T045–T047, T050–T054, T064, T066, T072–T073; commit 9 = T033–T036, T058–T061, T065, T069–T071; commit 10 = T038–T040, T048, T055, T062, T067, T074; commit 11 = T077–T079. Each commit includes its tests and passes lint and tests on its own.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- Don't hand-edit `API_FEATURE_LEVEL` (decision 1).
- Run `./tools/` commands inside the dev container if the environment uses one.
- Avoid: vague tasks, editing the same file in parallel, cross-story dependencies that break independence.

## Implementation Notes

Decisions made during `/speckit-implement` (no one was available for clarification):

- Source roles are read through per-converter helpers; `default_topic_name` applies only to Mattermost exports (Slack and Teams have no channel-level default topic).
- Failed downloads are recorded as `{source_url, path_id, reason}`. Because the converters scrub failed downloads from `attachment.json`, the merge finds them by scanning message content for `/user_uploads/` links and replaces those links with the source URL.
- The merge matches imported users to existing accounts by email at run time; a role raise is applied only to the account that the preview matched (same `user_id`), never to a different account that later took the email.
- Channel and user exclusions are applied during the merge, not by rewriting the converted export.
- `zerver_historyimport` is listed in `NON_EXPORTED_TABLES` in `zerver/lib/export.py`: its rows hold encrypted credentials and server-specific archive links. The imported messages are exported like any others.
- Mattermost and Teams test fixtures reuse the existing converter fixtures; custom emoji are attributed to the import's creator.
- `history_import` events are sent per user, so preview data can be redacted for users who lack access to private channels.
- No client-side upload size limit: the tus server's rejection message shows the server limit.
- T081: validated with a Puppeteer visual test against mocked API responses for every import state, plus backend end-to-end tests. There was no manual `run-dev` walkthrough with real exports.
- T082: focused manual security review. Token-bearing error messages are never stored, failed-file records keep host and path only, and no new log lines contain archive URLs. The review found the role-raise-by-email issue above, which is now fixed.
- T083: spec.md US1-AS2, US1-AS4 and FR-028 now describe the R2 ordering (imported messages are in sent-time order among themselves and come after existing messages). Product sign-off could not be obtained in this session and is still outstanding.
- T084: self-review checklist done. Splitting into the commits planned in plan.md is left for PR preparation, since this step leaves its changes uncommitted.
