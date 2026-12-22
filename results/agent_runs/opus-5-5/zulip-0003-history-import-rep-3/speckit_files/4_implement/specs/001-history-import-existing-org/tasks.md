---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import-existing-org/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, events-and-notifications.md, server-configuration.md), quickstart.md

**Tests**: Included. The spec doesn't ask for TDD, but the repository's
contributor rules require tests in the same commit as the code they cover
(`AGENTS.md` "Testing Requirements", plan gate G5), with ~98% backend
coverage. Each story phase lists its tests first. Write them with the
implementation, in the same commit, and make sure they fail without it.

**Organization**: Tasks are grouped by user story, so each story can be
implemented and tested on its own. Paths are relative to the repository
root (the Zulip monorepo; see plan.md "Project Structure").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US8)
- `data-model.md` citations such as `HistoryImport.status` refer to the
  canonical field definitions in [data-model.md](./data-model.md). Constraints
  are not repeated here unless a task narrows them.

## Decisions made while generating tasks

Nobody was available to answer questions, so these decisions were made here:

1. **Tests are included** in every phase (see "Tests" above).
2. **Migration numbers**: The latest migration in this checkout is `0818_…`,
   so the new migrations are `0819`–`0822`. Renumber them if `main` has moved
   by the time they're written.
3. **Test archives** are built as zips at test time from the existing fixture
   directories (`zerver/tests/fixtures/slack_fixtures/`,
   `mattermost_fixtures/`, `microsoft_teams_fixtures/`) plus small JSON
   overrides in `zerver/tests/fixtures/history_import/`. No binary zips are
   checked in.
4. **Web setting placement**: The backend part of `can_import_history_group`
   is foundational because every permission check depends on it. The
   **Organization permissions** widget is US8. If lint or tests require the web
   registration in the same commit as the backend setting, move T120 into that
   commit.
5. **Shared channel classification**: The rule that decides "merge / create /
   create renamed" is written once in `mapping.py` (US1). The preview (US2)
   calls it, so the preview and the run can't disagree.
6. **Items flagged ⚠ in research.md are implemented as designed**: R1
   (imported messages are listed after pre-existing messages in shared
   conversations) and R10 (credentials are re-entered on restart). They still
   need product sign-off. If sign-off changes them, the affected tasks are
   T031 and T043 (ordering), T110 and T114 (restart) and T122 (help center
   wording).
7. **Plan gate G3** (security-sensitive code, migrations, multi-subsystem
   change) still applies: maintainers should review the design before
   implementation starts. This isn't a code task, so it is recorded here
   rather than as a checklist item.
8. **API version**: Endpoints are documented as "New in Zulip 14.0 (feature
   level ZF-…)", following contracts/rest-api.md, because the checkout is
   `14.0-dev`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings, the encryption secret, test-archive helpers and
the move-only prep commit (plan commit 1).

- [X] T001 Add `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_ENABLED_REALMS`, `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` and `HISTORY_IMPORT_MAX_PARALLEL_FILE_DOWNLOADS`, with the defaults in contracts/server-configuration.md §1, to zproject/default_settings.py, and set `HISTORY_IMPORT_ENABLED = True` in zproject/dev_settings.py and zproject/test_settings.py
- [X] T002 [P] Generate the `history_import_encryption_key` secret (32 random bytes, base64, also on upgrade) in scripts/setup/generate_secrets.py, and read it as `HISTORY_IMPORT_ENCRYPTION_KEY` (empty if missing) in zproject/computed_settings.py, alongside a `zulip.history_import` logger entry (research R8, contracts/server-configuration.md §2)
- [X] T003 [P] Document the new settings and the `IMPORT_TMPFILE_DIRECTORY` disk-space requirement in zproject/prod_settings_template.py
- [X] T004 [P] Add a test helper `make_history_import_archive(source, overrides=..., extra_entries=...)` that zips a fixture directory into a temporary file, with JSON overrides stored in zerver/tests/fixtures/history_import/ (for example a channel named like a dev-realm channel, a user with `othello@zulip.com` in mixed case, a private `denmark` channel), in zerver/lib/test_helpers.py
- [X] T005 Move the zip validation in `do_convert_zipfile` (`..` components, expansion-ratio limits, expected file-name patterns) out of zerver/data_import/slack.py into zerver/lib/history_import/archive_safety.py (new package with zerver/lib/history_import/__init__.py). Move only, with no behavior change; `zerver.tests.test_slack_importer` must pass unchanged (plan commit 1)

**Checkpoint**: Settings and secret exist; Slack converter behavior unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The permission setting, the model and state machine framework,
encryption, outgoing HTTP, and serialization/event plumbing that every story
uses (plan commits 2–4).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Realm permission setting (backend; plan commit 3)

- [X] T006 Add `Realm.can_import_history_group` and its `REALM_PERMISSION_GROUP_SETTINGS` entry per data-model.md `Realm.can_import_history_group`, next to `can_manage_billing_group`, in zerver/models/realms.py
- [X] T007 Add migrations zerver/migrations/0819_realm_can_import_history_group.py, zerver/migrations/0820_set_default_value_for_can_import_history_group.py and zerver/migrations/0821_alter_realm_can_import_history_group.py, copying the 0681–0683 `can_manage_billing_group` pattern (nullable FK, backfill Administrators, non-null)
- [X] T008 Add `can_import_history_group` to the owner-only settings that raise `OrganizationOwnerRequiredError` in `update_realm` in zerver/views/realm.py
- [X] T009 Send `realm_can_import_history_group` in the register response and `realm/update_dict` events in zerver/lib/events.py (and zerver/lib/event_types.py / zerver/lib/event_schema.py if the group-setting schema isn't generated from `REALM_PERMISSION_GROUP_SETTINGS`), and add it to the realm state schema in web/src/state_data.ts
- [X] T010 [P] Document `can_import_history_group` (`PATCH /realm`, register, `realm/update_dict`) in zerver/openapi/zulip.yaml, list it in api_docs/group-setting-values.md and api_docs/roles-and-permissions.md, and add a changelog entry in api_docs/unmerged.d/ZF-history-import-setting.md
- [X] T011 [P] Test the default (Administrators), owner-only change (an administrator gets "Must be an organization owner"), that the nobody/everyone groups are rejected, and the register/event shape, in zerver/tests/test_realm.py and zerver/tests/test_events.py

### Model, audit log and errors (plan commit 4)

- [X] T012 Create the `HistoryImport` model in zerver/models/history_imports.py and export it from zerver/models/__init__.py. Implement every field as defined in data-model.md: `HistoryImport.id`, `HistoryImport.realm`, `HistoryImport.created_by`, `HistoryImport.date_created`, `HistoryImport.source`, `HistoryImport.source_workspace_id`, `HistoryImport.archive_type`, `HistoryImport.archive_upload_path_id`, `HistoryImport.archive_upload_file_name`, `HistoryImport.encrypted_archive_url`, `HistoryImport.archive_url_redacted`, `HistoryImport.archive_size_bytes`, `HistoryImport.archive_fingerprint`, `HistoryImport.encrypted_credentials`, `HistoryImport.status`, `HistoryImport.failure_reason`, `HistoryImport.failure_code`, `HistoryImport.excluded_source_channel_ids`, `HistoryImport.preview`, `HistoryImport.person_mappings`, `HistoryImport.channel_mappings`, `HistoryImport.start_mode`, `HistoryImport.scheduled_start_time`, `HistoryImport.submitted_by`, `HistoryImport.date_submitted`, `HistoryImport.approved_by`, `HistoryImport.date_approved`, `HistoryImport.approver_was_owner`, `HistoryImport.declined_by`, `HistoryImport.date_declined`, `HistoryImport.cancelled_by`, `HistoryImport.date_cancelled`, `HistoryImport.date_queued`, `HistoryImport.date_started`, `HistoryImport.date_finished`, `HistoryImport.run_attempt`, `HistoryImport.progress` and `HistoryImport.summary`. Add the source, archive-type, start-mode and status constants, `FINAL_STATES` (data-model.md §2), and the indexes and check constraints from data-model.md §1
- [X] T013 Generate zerver/migrations/0822_historyimport.py for the new table, and add `zerver_historyimport` to the tables that are not exported (next to `RealmExport`) in zerver/lib/export.py
- [X] T014 [P] Add `HISTORY_IMPORT_CREATED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`, `_STARTED`, `_COMPLETED`, `_FAILED` and `_CANCELLED` to `AuditLogEventType` in unused realm-range values after `REALM_EXPORT_DELETED`, and list them with the realm-level types where `REALM_EXPORTED` is listed, in zerver/models/realm_audit_logs.py (data-model.md §5)
- [X] T015 [P] Add `HistoryImportDisabledError` (`HISTORY_IMPORT_DISABLED`, HTTP 400) and `HistoryImportInvalidStateError` (`HISTORY_IMPORT_INVALID_STATE`, message names the current status) to zerver/lib/exceptions.py, with their codes in the OpenAPI error-code list in zerver/openapi/zulip.yaml

### Access control, secrets and outgoing HTTP (plan commits 2 and 4)

- [X] T016 Implement `history_import_enabled_for_realm` (fails closed when `HISTORY_IMPORT_ENCRYPTION_KEY` is missing), `user_can_manage_history_imports` (owner, or non-guest member of `can_import_history_group`) and one check per FR-004 action (`can_view`, `can_create`, `can_edit`, `can_approve`, `can_cancel`, `can_restart`, taking the import's `HistoryImport.status` and `HistoryImport.created_by`) in zerver/lib/history_import/permissions.py
- [X] T017 [P] Implement `encrypt_json`/`decrypt_json` (PyNaCl `SecretBox`, one-byte version prefix) and `redact_url` (`scheme://host/path`, no userinfo, query or fragment) for `HistoryImport.encrypted_credentials`, `HistoryImport.encrypted_archive_url` and `HistoryImport.archive_url_redacted` in zerver/lib/history_import/secrets.py
- [X] T018 [P] Implement the anonymous (`history_import_file`) and credentialed (`history_import_source`) `OutgoingSession`s, the hard-coded official credential host allowlists (contracts/server-configuration.md §3), `fetch_with_source_credentials(url)` with the `https` and host check on every hop, manual redirects (at most 5, `allow_redirects=False`), the `urllib3.Retry` configuration from `_data_import_session`, and mapping Smokescreen denials to a `blocked_by_proxy` error, in zerver/lib/history_import/http.py (research R6)
- [X] T019 [P] Test the permission helpers (feature off server-wide, per-realm enablement, missing secret, guest in group refused, custom group, owner always allowed) and every FR-004 action check, in zerver/tests/test_history_import_permissions.py
- [X] T020 [P] Test encryption round-trips, version byte, wrong key failure and `redact_url`, in zerver/tests/test_history_import_secrets.py
- [X] T021 [P] Test with `responses` that credentials are sent only to allowlisted `https` hosts, a redirect from `files.slack.com` to another host drops `Authorization`, plain `http` is refused, more than 5 redirects fail, retries back off on 429/5xx, proxy denial maps to `blocked_by_proxy`, and the token never appears in captured logs, in zerver/tests/test_history_import_http.py

### State machine, serialization, events and notifications

- [X] T022 Implement the transition framework in zerver/lib/history_import/transitions.py: one helper that locks the row with `select_for_update()`, checks the allowed source states for `HistoryImport.status` (raising `HistoryImportInvalidStateError`), checks the actor with permissions.py, writes the `RealmAuditLog` entry with the `extra_data` from contracts/events-and-notifications.md §3, and sends the `history_import` event with `send_event_on_commit`. On entering a final state it sets `HistoryImport.encrypted_credentials` to null in the same transaction and deletes `HistoryImport.archive_upload_path_id` from storage on commit, except for FAILED (data-model.md §2). Add the `— → SETUP` transition (`create_history_import`) here
- [X] T023 [P] Implement `serialize_history_import(history_import, user, *, include_details)` in zerver/lib/history_import/serialize.py per contracts/rest-api.md "Serialized HistoryImport object": status/source/archive-type slugs, UNIX timestamps, `can_*` booleans from permissions.py, and the full archive URL (decrypted from `HistoryImport.encrypted_archive_url`) only when `include_details` is set and the user is the creator or an owner. Events and lists never include it
- [X] T024 Define the `history_import` event (`op: "update"`) in zerver/lib/event_types.py and zerver/lib/event_schema.py, document it under `/events` in zerver/openapi/zulip.yaml, and implement its recipient list (active owners plus active non-guest members of `can_import_history_group`, computed at send time) used by transitions.py (contracts/events-and-notifications.md §1)
- [X] T025 [P] Implement `send_history_import_notification(history_import, recipients, template, context)` that sends Notification Bot DMs with `internal_send_private_message`, rendered with `override_language` in each recipient's language, and links to `/#organization/history-imports/<id>`, in zerver/lib/history_import/notifications.py. The individual message templates are added by the stories that send them
- [X] T026 [P] Define the `SourceReader` protocol (source slug, display name used in `imported from <source>`, `read_preview_metadata`, `convert`, `map_role`) and the source registry in zerver/lib/history_import/sources/__init__.py
- [X] T027 Send `realm_history_import_enabled` (`history_import_enabled_for_realm`) in the register response in zerver/lib/events.py, document it in zerver/openapi/zulip.yaml with an api_docs/unmerged.d/ZF-history-import.md changelog entry, and add it to web/src/state_data.ts
- [X] T028 Test the transition framework (illegal source state, audit log entry, event recipients exclude guests and non-members, credentials wiped and upload deleted on final states but the upload kept on FAILED) and the serializer's archive-URL visibility, in zerver/tests/test_history_import_api.py and zerver/tests/test_events.py

**Checkpoint**: Foundation ready. User stories can now start.

---

## Phase 3: User Story 1 - Import a workspace's history into the organization we already use (Priority: P1) 🎯 MVP

**Goal**: An approved import with an uploaded archive is converted and merged
into the live organization: people matched by email, channels by name, DMs
joined, messages written in date-sorted, checkpointed batches with no
notifications.

**Independent Test**: In a test, create an `APPROVED` `HistoryImport` row
with a fixture Slack archive in the upload backend (T004 helper) for a realm
that already has channels, users and messages, call
`run_history_import(id)` through the worker, and check the US1 acceptance
scenarios. Pre-existing messages, channel settings and users are unchanged.
quickstart.md S6 is the manual version.

### Tests for User Story 1

- [X] T029 [P] [US1] Test `from_history_import=True` user creation: no welcome email, onboarding DMs, signup-channel announcement or default-channel subscriptions, but `USER_CREATED` audit log, system-group membership and `realm_user` events still happen, in zerver/tests/test_signup.py
- [X] T030 [P] [US1] Test channel merging and creation in zerver/tests/test_history_import_run.py: `design` merges into existing `#Design` (case-insensitive) with settings unchanged and no `#design-imported`; `roadmap` is created with source name, description and privacy; a private source channel matching a public Zulip channel becomes `<name> (imported from Slack)` (with numeric suffix on collision, truncated to `Stream.MAX_NAME_LENGTH`); archived channels are never merge targets; current source members are subscribed, people who left are not; no "you were subscribed" DMs
- [X] T031 [P] [US1] Test messages in zerver/tests/test_history_import_run.py: unthreaded messages land in `imported from Slack`; thread messages use the converter's thread topics; DMs and group DMs join existing `DirectMessageGroup` conversations; original `date_sent` is kept; imported ids increase with sent time and are greater than all pre-existing ids (research R1); `edit_history`/`last_edit_time` are null; pre-existing message ids and contents are unchanged
- [X] T032 [P] [US1] Test notification suppression and rendering in zerver/tests/test_history_import_run.py: no outbox emails, no `missedmessage_*` queue events, no unread counts, no `mentioned`/wildcard/alert-word flags, `starred` kept, archive `rendered_content` with `<script>` is discarded and re-rendered, a custom emoji name that already exists keeps the Zulip emoji, reactions carry over, and a `web_reload_client` event is sent on completion
- [X] T033 [P] [US1] Test batch checkpointing in zerver/tests/test_history_import_run.py: a failure injected inside batch N rolls back that batch only, a rerun resumes after `progress["last_written_batch"]`, and the final message count equals the source count with no duplicates (FR-036)
- [X] T034 [P] [US1] Test the same end-to-end merge with the Mattermost and Microsoft Teams fixtures (Teams Graph calls and token exchange mocked with `responses`) in zerver/tests/test_history_import_run.py
- [X] T035 [P] [US1] Test that `HistoryImportWorker` ignores events whose `run_attempt` doesn't match `HistoryImport.run_attempt` or whose status isn't `queued`/`running`, and resumes a `running` import with the same attempt, in zerver/tests/test_history_import_run.py

### Implementation for User Story 1

- [X] T036 [P] [US1] Add a keyword-only `from_history_import: bool = False` flag threaded through `do_create_user` → `process_new_human_user` that skips welcome emails, onboarding DMs, signup announcements and default-channel subscriptions, in zerver/actions/create_user.py (plan commit 9; research R9)
- [X] T037 [P] [US1] If the converters have no parameter for the non-thread topic name, add a keyword-only parameter defaulting to today's topic in zerver/data_import/slack.py, zerver/data_import/mattermost.py and zerver/data_import/microsoft_teams.py, as a separate no-op prep commit (converter tests unchanged)
- [X] T038 [P] [US1] Implement the Slack `convert()` wrapper in zerver/lib/history_import/sources/slack.py: extract into `IMPORT_TMPFILE_DIRECTORY/history-import-<id>/` after `archive_safety` checks (rejecting absolute paths and symlinks), run the Slack converter with thread conversion on and the topic `imported from Slack`, using the decrypted token, and write a `converted.ok` marker
- [X] T039 [P] [US1] Implement the Mattermost `convert()` wrapper (no credentials, topic `imported from Mattermost`) in zerver/lib/history_import/sources/mattermost.py
- [X] T040 [P] [US1] Implement the Microsoft Teams `convert()` wrapper with the OAuth2 client-credentials token exchange at `login.microsoftonline.com` through `fetch_with_source_credentials` (research R8), topic `imported from Microsoft Teams`, in zerver/lib/history_import/sources/microsoft_teams.py
- [X] T041 [US1] Implement person matching (same realm, `is_bot=False`, `is_mirror_dummy=False`, `delivery_email__iexact`) and new-account creation with `do_create_user(..., password=None, from_history_import=True)`, storing the result in `HistoryImport.person_mappings` (data-model.md §3.2) before any message batch is written, in zerver/lib/history_import/mapping.py. Matched accounts are never modified here (roles and deactivation rules are US4)
- [X] T042 [US1] Implement `classify_source_channels(realm, source_channels)` (pure: merge / create / create renamed, per FR-023 and research R4) and channel creation with `create_stream_if_needed`, subscriptions with `bulk_add_subscriptions(acting_user=<approver>)`, and DM recipient resolution with `get_or_create_direct_message_group`, storing `HistoryImport.channel_mappings` (data-model.md §3.3) before writing, in zerver/lib/history_import/mapping.py
- [X] T043 [US1] Implement the writer in zerver/lib/history_import/writer.py: sort converted messages by `date_sent` (source order as tie-breaker) into fixed-size batch files, allocate ids batch by batch with `allocate_ids`, set `rendered_content = None` before `fix_message_content_attributes`, bulk-insert `Message`/`UserMessage` (flags limited to read, is_private and starred; skip `long_term_idle` users), write uploads and `Attachment` rows owned by the sender, reactions, and `RealmEmoji` skipping names that already exist, all inside one transaction per batch that also stores `last_written_batch` in `HistoryImport.progress` (data-model.md §3.4). Batches at or below `last_written_batch` are skipped
- [X] T044 [US1] Implement `run_history_import(history_import_id, run_attempt)` in zerver/lib/history_import/run.py: copy an uploaded archive from the upload backend into the working directory, convert (skipped if `converted.ok` exists), map people and channels, write batches, build `HistoryImport.summary` counts (data-model.md §3.5), transition to COMPLETED, delete the working directory, and send `web_reload_client` (`immediate=False`) to the realm. On an unrecoverable error transition to FAILED with `HistoryImport.failure_code` and `HistoryImport.failure_reason`, never including secrets
- [X] T045 [US1] Add the `QUEUED → RUNNING` (audit `STARTED`, sets `HistoryImport.date_started`), `RUNNING → COMPLETED` and `RUNNING`/`QUEUED → FAILED` (sets `HistoryImport.date_finished`) transitions in zerver/lib/history_import/transitions.py
- [X] T046 [US1] Create `HistoryImportWorker` (`@assign_queue("history_import")`, `MAX_CONSUME_SECONDS = None`) with the `HistoryImport.run_attempt` idempotency check from contracts/events-and-notifications.md §4 in zerver/worker/history_import.py
- [X] T047 [P] [US1] Add the `history_import` queue to `$base_queues` with `@worker_counts['history_import'] = 2` in puppet/zulip/manifests/app_frontend_base.pp, and its thresholds in scripts/lib/check_rabbitmq_queue.py and puppet/kandra/files/nagios4/conf.d/services.cfg (contracts/server-configuration.md §4)

**Checkpoint**: An approved import runs and merges history correctly. This is
the MVP core, exercised from tests and the worker.

---

## Phase 4: User Story 2 - Preview what an import will do and exclude channels (Priority: P1)

**Goal**: An import manager creates an import by upload, gets a preview
within about 2 minutes (channels to create and merge, name conflicts, people
gaining access to private channels, people counts, volume, date range,
warnings), and can exclude channels.

**Independent Test**: Create an import through `POST /realm/history_imports`
and upload a fixture archive through tus. Wait for the "preview is ready" DM,
and check the preview counts against the archive. Exclude a channel with
`PATCH`, run the import (US1 path) and confirm the excluded channel and its
messages, files and subscriptions are absent. quickstart.md S2 and S3.

### Tests for User Story 2

- [X] T048 [P] [US2] Test `POST /realm/history_imports` (upload type) validation in zerver/tests/test_history_import_api.py: unknown source, missing or extra credentials per source, Slack token format and scopes (`check_slack_token_access` mocked), Teams UUID checks and token exchange (mocked), Mattermost rejects credentials; audit `HISTORY_IMPORT_CREATED`; credentials stored only encrypted; non-managers get 403; feature off gives `HISTORY_IMPORT_DISABLED`; other realms' imports give 404
- [X] T049 [P] [US2] Test the tusd branch in zerver/tests/test_tusd.py: `pre-create` refuses users who can't edit the import, imports not in `setup`, deferred sizes, and sizes over `MAX_WEB_DATA_IMPORT_SIZE_MB` (413 with the "Use an archive link" message, US6 scenario 5); uploads aren't charged to the quota; `pre-finish` records the path and moves the import to `previewing`
- [X] T050 [P] [US2] Test the preview in zerver/tests/test_history_import_preview.py for all three sources: create/merge/name-conflict lists, `users_gaining_access` for merges into private channels, matched/new counts, estimated message count and date range, `previous_imports_same_workspace`, the stored fingerprint and size, the "preview ready" DM to the creator, and that the preview reads only metadata entries
- [X] T051 [P] [US2] Test preview failures in zerver/tests/test_history_import_preview.py: non-zip file, a zip that isn't an export for the chosen source, path-traversal entry, absolute or symlink entry, expansion bomb, malformed metadata. Each ends in `failed` with a human-readable reason, a DM to the creator, and nothing written outside `history-import-<id>/`
- [X] T052 [P] [US2] Test `GET` list (newest first, no `preview`/`summary`/`archive_url`) and detail, and `PATCH excluded_source_channel_ids` (only IDs from the preview, only in `preview_ready`, only by the owner or creator) in zerver/tests/test_history_import_api.py; test that a run skips excluded channels, their messages and attachments, and subscriptions based only on them, in zerver/tests/test_history_import_run.py
- [X] T053 [P] [US2] Test the Import history list, create modal and preview panel rendering in web/tests/settings_history_imports.test.cjs, and the `history_import` event handler in web/tests/dispatch.test.cjs

### Implementation for User Story 2

- [X] T054 [P] [US2] Implement the archive fingerprint (sha256 over size, raw central-directory bytes and the preview's metadata entries in a fixed order) writing `HistoryImport.archive_fingerprint` and `HistoryImport.archive_size_bytes`, in zerver/lib/history_import/fingerprint.py (research R7)
- [X] T055 [P] [US2] Implement a seekable read-only file object over the upload backend (local file, or S3 range reads) for uploaded archives, in zerver/lib/history_import/remote_zip.py
- [X] T056 [P] [US2] Implement Slack `read_preview_metadata` (`users.json`, `channels.json`, `groups.json`, `dms.json`, `mpims.json`, team ID for `HistoryImport.source_workspace_id`, message-count and date-range estimates from the central directory) in zerver/lib/history_import/sources/slack.py
- [X] T057 [P] [US2] Implement Mattermost `read_preview_metadata` (stream the leading `version`/`team`/`channel`/`user`/`direct_channel` lines of `import.jsonl` until the first `post`; team name as workspace ID) in zerver/lib/history_import/sources/mattermost.py
- [X] T058 [P] [US2] Implement Microsoft Teams `read_preview_metadata` (`users/` and `teams/` metadata; tenant ID as workspace ID) in zerver/lib/history_import/sources/microsoft_teams.py
- [X] T059 [US2] Implement `build_preview` and `run_preview(history_import_id)` in zerver/lib/history_import/preview.py: run `archive_safety` checks on the central directory, call the source reader, classify channels with `mapping.classify_source_channels`, compute people counts and `users_gaining_access`, volume, date range and the previous-import warning, and store `HistoryImport.preview` (data-model.md §3.1). Role changes, email warnings and quota are added in US4/US5
- [X] T060 [US2] Handle the `history_import_preview` event by calling `run_preview` in zerver/worker/deferred_work_high_latency.py and zerver/worker/deferred_work.py, enqueued with `high_latency_queue_name()`
- [X] T061 [US2] Add the `SETUP → PREVIEWING`, `PREVIEWING → PREVIEW_READY` and `PREVIEWING → FAILED` transitions and the exclusion change (`PREVIEW_READY → PREVIEW_READY`, validating `HistoryImport.excluded_source_channel_ids` against the preview's IDs) in zerver/lib/history_import/transitions.py, with the "preview ready" and "preview failed" DM templates in zerver/lib/history_import/notifications.py
- [X] T062 [US2] Implement `do_create_history_import` and `do_update_history_import_exclusions` as thin wrappers over transitions.py in zerver/actions/history_imports.py, storing credentials in `HistoryImport.encrypted_credentials`
- [X] T063 [US2] Implement `GET /realm/history_imports`, `POST /realm/history_imports` (upload type and credential validation per data-model.md §6), `GET /realm/history_imports/{history_import_id}` and `PATCH` for `excluded_source_channel_ids` with `@typed_endpoint` in zerver/views/history_imports.py, and register them with `rest_path` in zproject/urls.py
- [X] T064 [US2] Add the `history_import_id` upload branch to `pre-create` and `pre-finish` in zerver/views/tusd.py: permission and `setup` status checks, the size limit with the archive-link message, path id `import/history/<realm_id>/<random>/archive.zip` stored in `HistoryImport.archive_upload_path_id` and the file name in `HistoryImport.archive_upload_file_name`, then the `SETUP → PREVIEWING` transition and preview enqueue
- [X] T065 [US2] Filter excluded channels out of the converted data before mapping and writing (channels, subscriptions, messages, attachments used only by excluded messages) in zerver/lib/history_import/run.py
- [X] T066 [US2] Document the list, create, detail and `PATCH` endpoints and the tus metadata in zerver/openapi/zulip.yaml, and extend api_docs/unmerged.d/ZF-history-import.md
- [X] T067 [P] [US2] Create templates web/templates/settings/history_imports_admin.hbs, web/templates/settings/admin_history_import_list.hbs and web/templates/settings/history_import_detail.hbs (preview sections and exclusion checkboxes), following data_exports_admin.hbs and admin_export_list.hbs
- [X] T068 [US2] Implement web/src/settings_history_imports.ts (list, create modal with source picker, credential fields and tus/Uppy upload, preview panel, exclusion saving, `#organization/history-imports/<id>` deep link) following web/src/settings_exports.ts; register the `history-imports-admin` section in web/src/settings_sections.ts and the sidebar item next to `data-exports-admin` in web/templates/settings_overlay.hbs, shown only to import managers when `realm_history_import_enabled` is set
- [X] T069 [US2] Handle the `history_import` event in web/src/server_events_dispatch.js by updating the list and refetching an open detail panel, and add only the styles the export page classes don't already cover in web/styles/settings.css
- [X] T070 [US2] Check the list, create modal and preview panel with the visual-test skill (.claude/skills/visual-test/SKILL.md) in light and dark themes, narrow and wide windows, and German

**Checkpoint**: Imports can be created, previewed and narrowed by excluding
channels. With US1, a full upload-based import works when the row is
approved by a test or the shell.

---

## Phase 5: User Story 3 - Owner approval and scheduling (Priority: P1)

**Goal**: Non-owner submissions need owner approval through a Notification
Bot DM and the approval page. Owner submissions are approved automatically.
Approved imports start at their scheduled time, at most 2 at a time.

**Independent Test**: As a non-owner import manager, submit with a start time
in the future. Confirm each active owner gets the DM, a non-owner can't
approve, approve as an owner, and confirm the scheduler queues the run only
when it is due. Repeat as an owner with no approval step. quickstart.md S3,
S4 and S11.

### Tests for User Story 3

- [X] T071 [P] [US3] Test submit in zerver/tests/test_history_import_api.py: non-owner → `awaiting_approval` with a DM to every active owner whose content has the preview counts and link but no archive link, token or full email; owner → `approved` with `approved_by` = submitter and `approver_was_owner`; `at_time` requires `scheduled_start_time`, which must be in the future and at most 90 days ahead; exclusions can't change after submit
- [X] T072 [P] [US3] Test approve and decline in zerver/tests/test_history_import_api.py: only logged-in owners of the same realm; an administrator and another realm's owner get errors; recorded actor and time; DMs to the creator; a declined import can't be submitted, approved or run; audit `HISTORY_IMPORT_APPROVED` (`auto_approved`) and `HISTORY_IMPORT_DECLINED`
- [X] T073 [P] [US3] Test cancel and schedule changes in zerver/tests/test_history_import_api.py: owners cancel until `approved`; the creator only before approval; nobody cancels `queued`/`running`; a schedule change keeps the approval; cancelled imports never run; credentials are wiped on cancel and decline
- [X] T074 [P] [US3] Test the scheduler loop in zerver/tests/test_history_import_scheduler.py: nothing is queued before `scheduled_start_time`; "when approved" imports are queued right away; at most `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` are `queued`+`running`; order is `(scheduled_start_time, date_approved, id)`; `run_attempt` increments; the publish happens on commit with an ID-only payload
- [X] T075 [P] [US3] Test the submit form, approve/decline/cancel buttons per `can_*` flag, and schedule editing in web/tests/settings_history_imports.test.cjs

### Implementation for User Story 3

- [X] T076 [US3] Add the submit transitions (`PREVIEW_READY → AWAITING_APPROVAL` for non-owners; `PREVIEW_READY → APPROVED` for owners, setting `HistoryImport.approved_by`, `HistoryImport.date_approved` and `HistoryImport.approver_was_owner`), recording `HistoryImport.submitted_by`, `HistoryImport.date_submitted`, `HistoryImport.start_mode` and `HistoryImport.scheduled_start_time`; the approve (`AWAITING_APPROVAL → APPROVED`, which snapshots `HistoryImport.approver_was_owner`) and decline (`HistoryImport.declined_by`, `HistoryImport.date_declined`) transitions; cancel (`HistoryImport.cancelled_by`, `HistoryImport.date_cancelled`) with the owner/creator rules from data-model.md §2; and schedule changes, in zerver/lib/history_import/transitions.py. The task narrows `HistoryImport.scheduled_start_time` to at most 90 days ahead (data-model.md §6)
- [X] T077 [US3] Add the approval-request, approved and declined DM templates (contracts/events-and-notifications.md §2) in zerver/lib/history_import/notifications.py
- [X] T078 [US3] Implement `do_submit_history_import`, `do_approve_history_import`, `do_decline_history_import`, `do_cancel_history_import` and `do_update_history_import_schedule` in zerver/actions/history_imports.py
- [X] T079 [US3] Implement `POST …/submit`, `POST …/approve`, `POST …/decline`, `POST …/cancel` and the `start_mode`/`scheduled_start_time` part of `PATCH` in zerver/views/history_imports.py, and register the routes in zproject/urls.py
- [X] T080 [US3] Implement the scheduler daemon in zerver/management/commands/deliver_scheduled_history_imports.py following `deliver_scheduled_messages`: every minute, in one `transaction.atomic` with `select_for_update(skip_locked=True)`, promote due `APPROVED` imports to `QUEUED` (setting `HistoryImport.date_queued` and incrementing `HistoryImport.run_attempt`) until `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` are queued or running, and publish `{"history_import_id", "run_attempt"}` to `history_import` on commit. Add the `APPROVED → QUEUED` transition to transitions.py
- [X] T081 [P] [US3] Run the scheduler under supervisor and in development: `[program:zulip_deliver_scheduled_history_imports]` in puppet/zulip/templates/supervisor/zulip-once.conf.template.erb, its log in puppet/zulip/templates/logrotate/zulip.template.erb, and the process in tools/run-dev, scripts/restart-server and scripts/stop-server
- [X] T082 [US3] Document submit, approve, decline, cancel and the schedule `PATCH` parameters in zerver/openapi/zulip.yaml and api_docs/unmerged.d/ZF-history-import.md
- [X] T083 [US3] Add the submit form ("Start as soon as approved" / date-time picker), Approve/Decline/Cancel buttons driven by the `can_*` flags, and schedule editing to web/src/settings_history_imports.ts and web/templates/settings/history_import_detail.hbs, and check them with the visual-test skill as owner, creator and another import manager

**Checkpoint**: US1–US3 together give the complete P1 flow for upload
archives: create → preview → submit → approve → scheduled run.

---

## Phase 6: User Story 4 - People and roles carry over safely (Priority: P2)

**Goal**: The FR-020 role table per source, roles that only go up, the Owner
role only with owner approval, deactivated accounts that stay deactivated,
source-deactivated new accounts, and placeholder accounts for missing or
shared emails, all reflected in the preview.

**Independent Test**: Import a fixture with: a mixed-case match of an active
Member, a source admin matching a Moderator, a match of a deactivated Zulip
account, an unmatched source-deactivated person, a new active person, a bot's
email, a shared email and a missing email. Check accounts, roles, active
states, audit log entries and the preview's role changes and warnings.
quickstart.md S7.

### Tests for User Story 4

- [X] T084 [P] [US4] Unit-test each source's FR-020 role mapping (Slack primary owner, owner, Grid owner/admin, admin, member, restricted/ultra-restricted; Mattermost `system_admin`/`team_admin`/`system_user`/`system_guest`; Teams owner/member/guest) and the role-rank `max_role` helper in zerver/tests/test_history_import_run.py
- [X] T085 [P] [US4] Test account outcomes in zerver/tests/test_history_import_run.py: Moderator → Administrator; an Administrator mapped to Member stays Administrator; Owner is granted only when `approver_was_owner`, otherwise Administrator; deactivated Zulip accounts stay deactivated, get no role change, and keep their attributed messages; matched active accounts stay active even if deactivated in the source; unmatched source-deactivated people are created deactivated; matched accounts keep name, avatar, time zone and settings; bots, mirror dummies and other realms' accounts never match; new accounts get the source name, avatar and time zone and no password; `USER_CREATED`, `USER_DEACTIVATED` and `USER_ROLE_CHANGED` audit entries exist
- [X] T086 [P] [US4] Test the preview's `role_changes`, `owner_role_requested`, `people.new_deactivated`, `warnings.shared_email` (redacted) and `warnings.missing_email` in zerver/tests/test_history_import_preview.py

### Implementation for User Story 4

- [X] T087 [P] [US4] Implement `map_role` from raw Slack user data (including Grid `enterprise_user`) per FR-020 in zerver/lib/history_import/sources/slack.py
- [X] T088 [P] [US4] Implement `map_role` from raw Mattermost user and team roles per FR-020 in zerver/lib/history_import/sources/mattermost.py
- [X] T089 [P] [US4] Implement `map_role` for Teams owner/member/guest per FR-020 in zerver/lib/history_import/sources/microsoft_teams.py
- [X] T090 [US4] Extend person mapping in zerver/lib/history_import/mapping.py: an explicit role-rank `max_role`; the Owner cap based on `HistoryImport.approver_was_owner`; `do_change_user_role(..., acting_user=<approver>, notify=False)` only for active matched accounts; never writing a matched account's name, avatar, time zone, settings or active state; new accounts for missing or later-duplicate emails with the converters' placeholder addresses on `get_domain_name_for_import()`; source-deactivated new accounts deactivated with `do_deactivate_user` in the same transaction; avatars through the existing avatar import helpers. Record the result in `HistoryImport.person_mappings` (`role`, `role_changed_from`, `is_active`)
- [X] T091 [US4] Add `role_changes`, `owner_role_requested`, `people.new_deactivated` and the `shared_email`/`missing_email` warnings to `HistoryImport.preview` in zerver/lib/history_import/preview.py, reusing the mapping.py rules so the preview and the run agree
- [X] T092 [US4] Show role changes (with "takes effect only if an owner approves" when `owner_role_requested`), deactivated-account counts and email warnings in web/templates/settings/history_import_detail.hbs and web/src/settings_history_imports.ts, with node tests in web/tests/settings_history_imports.test.cjs

**Checkpoint**: People and roles follow FR-019–FR-021, and owners see every
role increase before approving.

---

## Phase 7: User Story 5 - Files keep working after the source is shut down (Priority: P2)

**Goal**: Files on any reachable host are downloaded (credentials only to
official hosts), stored as uploads owned by the sender and linked. Failures,
blocked hosts and quota overruns keep the original link and are listed in the
summary.

**Independent Test**: Import a fixture whose messages reference a file on
`files.slack.com`, one on another allowed host, one returning 404 and one
blocked by the proxy, with the realm's quota nearly full. Check uploads,
links, `Authorization` headers and `summary.files_not_downloaded`.
quickstart.md S8.

### Tests for User Story 5

- [X] T093 [P] [US5] Test that the converters' default file fetch policy is unchanged (existing tests in zerver/tests/test_slack_importer.py and zerver/tests/test_microsoft_teams_importer.py pass) and that a custom policy is called for every file URL, in zerver/tests/test_slack_importer.py
- [X] T094 [P] [US5] Test file handling in zerver/tests/test_history_import_run.py with `responses`: the Slack file host gets the token, another host gets no token, Teams `hostedContents` get the Graph token, 404 → `http_404`, proxy denial → `blocked_by_proxy`, repeated 5xx → `too_many_retries`, quota exceeded → `quota`; each failure keeps the original link and is listed in `summary.files_not_downloaded` with a redacted URL; downloaded files are owned by the sender and linked to `/user_uploads/…`
- [X] T095 [P] [US5] Test the preview's `estimated_file_bytes` and `upload_quota_exceeded` warning in zerver/tests/test_history_import_preview.py

### Implementation for User Story 5

- [X] T096 [US5] Add an optional `file_fetch_policy` parameter whose default keeps today's behavior to the file download paths in zerver/data_import/import_util.py, zerver/data_import/slack.py and zerver/data_import/microsoft_teams.py, as its own prep commit (plan commit 10)
- [X] T097 [US5] Implement the history import file fetch policy in zerver/lib/history_import/http.py: credentialed fetch only through `fetch_with_source_credentials`, anonymous fetch for every other host, and `FileFailure(url_redacted, reason)` records instead of exceptions, with up to `HISTORY_IMPORT_MAX_PARALLEL_FILE_DOWNLOADS` parallel downloads; pass it from the `convert()` wrappers in zerver/lib/history_import/sources/slack.py and zerver/lib/history_import/sources/microsoft_teams.py
- [X] T098 [US5] Check `check_upload_within_quota(realm, size)` before writing each upload in zerver/lib/history_import/writer.py, keeping the original link and recording a `quota` failure, and add all failures to `HistoryImport.summary` (`files_not_downloaded`, data-model.md §3.5) in zerver/lib/history_import/run.py
- [X] T099 [US5] Add `volume.files`, `volume.estimated_file_bytes` and `volume.upload_quota_exceeded` to `HistoryImport.preview` in zerver/lib/history_import/preview.py and the source readers, and show the quota warning in web/templates/settings/history_import_detail.hbs

**Checkpoint**: Imported files survive the source shutdown, and no file
failure fails the run.

---

## Phase 8: User Story 6 - Use an archive link for very large exports and refresh expired links (Priority: P2)

**Goal**: `https` archive links are validated through the proxy, previewed
with range reads only, refreshable without losing approval when the archive
is the same, and re-verified at run start.

**Independent Test**: Create a link-based import against a `responses`-mocked
range-capable host. Confirm that only range requests are made and nothing is
stored before the run. Update the link to the same archive (approval stays)
and to a different one (back to `previewing`). Let a run start against a
changed archive and against an expired link. quickstart.md S9.

### Tests for User Story 6

- [X] T100 [P] [US6] Test link creation in zerver/tests/test_history_import_api.py: `http://` and other schemes rejected; userinfo and links over 8 KiB rejected; proxy-blocked and unreachable hosts give "Zulip can't reach this archive link."; hosts without byte-range support are rejected; a valid link stores only `encrypted_archive_url` and `archive_url_redacted` and moves to `previewing`
- [X] T101 [P] [US6] Test `HTTPRangeFile` and the link preview in zerver/tests/test_history_import_preview.py: only end-of-central-directory, central-directory and metadata ranges are requested; nothing is written to `IMPORT_TMPFILE_DIRECTORY` or the upload backend
- [X] T102 [P] [US6] Test link updates and run-start checks in zerver/tests/test_history_import_api.py and zerver/tests/test_history_import_run.py: same archive keeps status, approval and schedule; a different archive clears approval, keeps exclusions that still exist, and goes to `previewing`; an unreachable new link fails the request and keeps the old link; at run start a changed archive moves `RUNNING → PREVIEWING` before anything is written, with a DM to the creator and owners; an expired link fails with `link_expired` before writing; the full link is visible only to the creator and owners and never appears in DMs, audit entries or logs

### Implementation for User Story 6

- [X] T103 [US6] Implement `HTTPRangeFile` (seekable, read-only, `Range` requests through the anonymous session, rejecting servers that answer `200` or lack `Accept-Ranges: bytes`) and a link probe in zerver/lib/history_import/remote_zip.py
- [X] T104 [US6] Add the `url` archive type to `POST /realm/history_imports` (scheme, hostname, userinfo and length checks per data-model.md §6, probe through Smokescreen, store `HistoryImport.encrypted_archive_url` and `HistoryImport.archive_url_redacted`, then go straight to `PREVIEWING`) in zerver/views/history_imports.py and zerver/actions/history_imports.py, and read link archives through `HTTPRangeFile` in zerver/lib/history_import/preview.py
- [X] T105 [US6] Implement the archive-link update in zerver/lib/history_import/transitions.py and zerver/actions/history_imports.py: recompute the fingerprint with range reads (bounded to 60 s) before saving; if `HistoryImport.archive_fingerprint` matches, keep the status; otherwise clear the approval fields, keep exclusions whose IDs still exist and move to `PREVIEWING`. Expose it as the `archive_url` parameter of `PATCH` in zerver/views/history_imports.py
- [X] T106 [US6] Add the `downloading_archive` phase (stream the link to the working directory with byte progress in `HistoryImport.progress`) and the run-start fingerprint check for both archive types, with the `RUNNING → PREVIEWING` transition and the fingerprint-mismatch DM, and `link_expired` failures for 403/404/410 responses on a link that previously worked, in zerver/lib/history_import/run.py, zerver/lib/history_import/transitions.py and zerver/lib/history_import/notifications.py
- [X] T107 [US6] Document the `url` archive type and the `archive_url` `PATCH` parameter in zerver/openapi/zulip.yaml and api_docs/unmerged.d/ZF-history-import.md
- [X] T108 [US6] Add the archive-link option to the create modal and an "Update link" action (shown to the creator and owners) to web/src/settings_history_imports.ts and web/templates/settings/history_import_detail.hbs, with node tests in web/tests/settings_history_imports.test.cjs

**Checkpoint**: Archives of any size work through links, and no import runs
on an archive that differs from the previewed one.

---

## Phase 9: User Story 7 - Follow progress and receive a completion summary (Priority: P3)

**Goal**: Live phase progress on the import page, completion and failure DMs
to the creator and all active owners, and owner restarts of failed runs that
continue from the last written batch.

**Independent Test**: Run an import and watch the page update through
`history_import` events. Confirm the completion DM counts match
`HistoryImport.summary`. Make a run fail mid-way, restart it as an owner, and
confirm it resumes without duplicates. quickstart.md S5 and S10.

### Tests for User Story 7

- [X] T109 [P] [US7] Test progress and notifications in zerver/tests/test_history_import_run.py: progress events throttled to one every 5 s outside writing; per-batch progress in writing; completion DM to the creator and every owner active at send time (a deactivated approver gets none) with counts equal to `summary`; failure DM with the reason; audit `HISTORY_IMPORT_COMPLETED` (counts, no file list) and `HISTORY_IMPORT_FAILED` (`failure_code`)
- [X] T110 [P] [US7] Test `POST …/restart` in zerver/tests/test_history_import_api.py: owners only; only from `failed` after the run started; Slack and Teams require credentials, Mattermost doesn't; the result is `approved` with `start_mode="when_approved"`; the next run resumes after `last_written_batch`; an upload archive of a FAILED import is deleted by the daily cleanup after 7 days
- [X] T111 [P] [US7] Test progress and summary rendering, including a long `files_not_downloaded` list, in web/tests/settings_history_imports.test.cjs

### Implementation for User Story 7

- [X] T112 [US7] Update `HistoryImport.progress` (data-model.md §3.4) for each phase with throttled `history_import` events in zerver/lib/history_import/run.py and zerver/lib/history_import/transitions.py
- [X] T113 [US7] Add the completion and failure DM templates (counts plus a link; failed files as a count only) in zerver/lib/history_import/notifications.py, sent from the COMPLETED and FAILED transitions in zerver/lib/history_import/transitions.py
- [X] T114 [US7] Add the `FAILED → APPROVED` restart transition (owner only, re-encrypting credentials into `HistoryImport.encrypted_credentials`, clearing `HistoryImport.failure_code`/`HistoryImport.failure_reason`) and `do_restart_history_import` in zerver/lib/history_import/transitions.py and zerver/actions/history_imports.py, and `POST …/restart` in zerver/views/history_imports.py and zproject/urls.py
- [X] T115 [US7] Delete upload archives of imports that have been FAILED for more than 7 days in zerver/management/commands/delete_old_unclaimed_attachments.py (or the existing daily cleanup it runs with)
- [X] T116 [US7] Document `POST …/restart` and the `progress`/`summary` fields in zerver/openapi/zulip.yaml and api_docs/unmerged.d/ZF-history-import.md
- [X] T117 [US7] Render phase progress, the completion summary, the failure reason and a Restart button (owners) in web/templates/settings/history_import_detail.hbs and web/src/settings_history_imports.ts, and check running, completed and failed states with the visual-test skill

**Checkpoint**: Hours-long runs are observable, and failures can be resumed.

---

## Phase 10: User Story 8 - Control who can import history (Priority: P3)

**Goal**: Owners choose the "Who can import history" group in
**Organization permissions**. The page and setting are hidden when the server
has the feature off.

**Independent Test**: As an owner, set the group to "Migration team". Confirm
a member of that group sees **Import history** and can create an import, and
that an administrator outside the group can't, and can't change the setting.
Turn `HISTORY_IMPORT_ENABLED` off and confirm the page and setting disappear
and every endpoint returns `HISTORY_IMPORT_DISABLED`. quickstart.md S1.

### Tests for User Story 8

- [X] T118 [P] [US8] Test the FR-004 table end to end in zerver/tests/test_history_import_permissions.py: for owner, import manager (creator and not creator), administrator outside a custom group, guest inside the group and plain member, call every endpoint and the tusd hook and check the result; with the feature off, every endpoint and the tusd hook return `HISTORY_IMPORT_DISABLED`; per-realm enablement through `HISTORY_IMPORT_ENABLED_REALMS`
- [X] T119 [P] [US8] Test that the setting widget and the Import history sidebar item follow `realm_history_import_enabled`, the user's role and group membership, and update on `realm/update_dict` for `can_import_history_group`, in web/tests/settings_history_imports.test.cjs and web/tests/settings_org.test.cjs

### Implementation for User Story 8

- [X] T120 [US8] Add "Who can import history" to **Organization permissions** next to `can_manage_billing_group`, editable only by owners and hidden when `realm_history_import_enabled` is false, in web/src/settings_config.ts, web/src/group_permission_settings.ts, web/src/settings_components.ts and web/src/settings_org.ts
- [X] T121 [US8] Show or hide the Import history section when `can_import_history_group` or the user's role changes, in web/src/settings_history_imports.ts and web/src/settings_sections.ts, and check the setting with the visual-test skill

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, security verification and final validation.

- [X] T122 [P] Write the help center article starlight_help/src/content/docs/import-history-into-existing-organization.mdx per docs/documentation/helpcenter.md: who can import, sources and credentials, upload vs. link, preview and exclusions, approval and scheduling, how people, roles, channels and files are handled, that imported messages appear after messages that already existed in the same conversation (research R1), restarts, and a link to the internal-file-host server docs (FR-040)
- [X] T123 [P] Replace the "email support to delete your organization" guidance with a link to the new article in starlight_help/src/content/docs/import-from-slack.mdx, starlight_help/src/content/docs/import-from-mattermost.mdx and starlight_help/src/content/docs/import-from-microsoft-teams.mdx, and add a sentence to starlight_help/src/content/docs/import-from-rocketchat.mdx that History Import doesn't support Rocket.Chat
- [X] T124 [P] Document History Import settings and allowing internal file hosts with `[http_proxy] allow_addresses`/`allow_ranges` in docs/production/system-configuration.md, and the upgrade notes from contracts/server-configuration.md §5 in docs/overview/changelog.md
- [X] T125 Add a log-redaction test that runs a full Slack and a link-based import with `assertLogs` on `zulip.history_import` and the root logger and asserts that neither the token, the client secret nor the signed query string appear, in zerver/tests/test_history_import_run.py (quickstart.md S12)
- [X] T126 Run `./tools/test-backend --coverage` on the zerver.tests.test_history_import_* modules and fix any uncovered lines in zerver/lib/history_import/ (fix-backend-coverage skill)
- [X] T127 Run the automated checks in specs/001-history-import-existing-org/quickstart.md §1: `./tools/lint` on all changed files, `./tools/test-js-with-node`, and `zerver.tests.test_slack_importer`, `test_mattermost_importer`, `test_microsoft_teams_importer`, `test_import_export`, `test_events`, `test_realm` and `test_openapi`
- [X] T128 Walk through specs/001-history-import-existing-org/quickstart.md §3–§6 in the development environment and fix any differences
- [X] T129 Run the self-review skill checklist (.claude/skills/self-review/SKILL.md) and check that the commits follow the plan's commit plan

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T005 is a move-only commit and goes first.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational only. Tests create `APPROVED` rows directly.
- **US2 (Phase 4)**: Depends on Foundational. T059 reuses `classify_source_channels` from T042 (US1), and T065 edits run.py from T044 (US1), so in practice US2 follows US1.
- **US3 (Phase 5)**: Depends on US2 (submit needs a `preview_ready` import). The scheduler (T080) publishes to the worker from T046 (US1).
- **US4 (Phase 6)**: Depends on US1 (mapping.py) and US2 (preview.py).
- **US5 (Phase 7)**: Depends on US1 (writer.py, convert wrappers) and US2 (preview.py). Independent of US3 and US4.
- **US6 (Phase 8)**: Depends on US2 (create endpoint, preview, fingerprint). Its link-update rules for approved imports need US3.
- **US7 (Phase 9)**: Depends on US1 (run.py). The restart endpoint needs US3's transitions.
- **US8 (Phase 10)**: Depends on Foundational and on the settings page from US2.
- **Polish (Phase 11)**: Depends on all stories that ship.

### Story completion order

```text
Setup → Foundational → US1 → US2 → US3 ─┬→ US4
                                        ├→ US5
                                        ├→ US6
                                        ├→ US7
                                        └→ US8
```

US4–US8 can proceed in parallel after US3, as long as edits to the same file
(mapping.py, preview.py, transitions.py, settings_history_imports.ts,
history_import_detail.hbs) are merged one at a time.

### Within each user story

- Tests are written with the implementation, in the same commit, and must fail without it.
- Source readers and pure helpers before mapping/preview, mapping before writer, writer before run.
- transitions.py before actions, actions before views, views before OpenAPI docs and web UI.
- Every commit passes `./tools/lint` and its tests.

### Mapping to the plan's commit plan

| Plan commit | Tasks |
|---|---|
| 1. Extract zip validation | T005 |
| 2. HTTP sessions with credential host gating | T018, T021 |
| 3. `can_import_history_group` | T006–T011 (+ T120 if lint requires it) |
| 4. Model, permissions, encryption | T001–T004, T012–T017, T019–T020, T022–T028 |
| 5. Range-reading zip reader and fingerprinting | T054, T055, T103 |
| 6. Per-source preview readers | T056–T058 |
| 7. Create/preview/submit/approve API and tusd | T048–T052, T059–T066, T071–T073, T076–T079, T082 |
| 8. Scheduler and worker | T046, T047, T074, T080, T081 |
| 9. `from_history_import` flag | T029, T036 |
| 10. Converter file fetch policy | T037, T093, T096 |
| 11. Merge people, channels and messages | T030–T035, T038–T045, T065, T084–T085, T087–T090, T094, T097–T098 |
| 12. Progress events and completion notifications | T109–T116 |
| 13. Import history settings page | T053, T067–T070, T075, T083, T092, T099 (UI part), T108, T111, T117, T119–T121 |
| 14. Help center | T122–T124 |

The plan orders commits by layer, while this file orders tasks by story. Both
orders are valid. If you build story by story, split each story's work into
commits that each pass lint and tests on their own, with no fixup commits.

---

## Parallel Examples

### User Story 1

```bash
# Tests (different modules or independent test classes):
Task: "T029 from_history_import user creation tests in zerver/tests/test_signup.py"
Task: "T030–T035 merge tests in zerver/tests/test_history_import_run.py"

# Independent implementation files:
Task: "T036 from_history_import flag in zerver/actions/create_user.py"
Task: "T038 Slack convert() wrapper in zerver/lib/history_import/sources/slack.py"
Task: "T039 Mattermost convert() wrapper in zerver/lib/history_import/sources/mattermost.py"
Task: "T040 Teams convert() wrapper in zerver/lib/history_import/sources/microsoft_teams.py"
Task: "T047 Puppet and monitoring for the history_import queue"
```

### User Story 2

```bash
Task: "T054 fingerprint.py"
Task: "T055 upload-backend reader in remote_zip.py"
Task: "T056 Slack preview metadata reader"
Task: "T057 Mattermost preview metadata reader"
Task: "T058 Teams preview metadata reader"
Task: "T067 Import history templates"
```

### User Story 3

```bash
Task: "T074 scheduler tests in zerver/tests/test_history_import_scheduler.py"
Task: "T081 supervisor, logrotate, run-dev, restart-server, stop-server"
```

### User Story 4

```bash
Task: "T087 Slack map_role"
Task: "T088 Mattermost map_role"
Task: "T089 Teams map_role"
```

### User Stories 5–8

```bash
Task: "T093–T095 file tests"        # US5
Task: "T100–T102 archive link tests" # US6
Task: "T109–T111 progress tests"    # US7
Task: "T118–T119 permission tests"  # US8
```

---

## Implementation Strategy

### MVP first

US1 alone proves the merge engine but has no user-facing entry point. The
smallest **shippable** MVP is **US1 + US2 + US3**, which are all P1: upload an
archive, preview it, get owner approval, and run on a schedule.

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete US1 and validate it with the test suite (quickstart.md S6).
3. Complete US2 and US3, then validate quickstart.md S1–S6 with the feature
   enabled only for design-partner realms (`HISTORY_IMPORT_ENABLED_REALMS`).

### Incremental delivery

1. Setup + Foundational → foundation ready (nothing user-visible; the feature is off by default)
2. US1 → merge engine (tested)
3. US2 + US3 → P1 MVP for upload archives
4. US4 → safe role and account handling (should ship before any real customer import)
5. US5 → files kept after source shutdown
6. US6 → large archives through links
7. US7 → progress, summary and restart
8. US8 → custom permission group in the UI
9. Polish → help center, server docs, final validation

US4 and US5 are P2, but the design-partner phase should not run real imports
without them: US4 prevents role and deactivation mistakes, and US5 prevents
broken file links.

---

## Notes

- [P] tasks touch different files and don't depend on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Commit after each coherent group of tasks, following `AGENTS.md` "Commit Discipline" and the commit-message skill.
- No task may log, serialize or send credentials or full archive links outside the cases listed in contracts/rest-api.md.
- Avoid same-file conflicts between parallel stories (see "Story completion order").

## Decisions made during implementation

Nobody was available to answer questions during `/speckit-implement`, so these
decisions were made while implementing:

1. **T001 test settings**: `HISTORY_IMPORT_ENABLED = True` and a fixed
   `HISTORY_IMPORT_ENCRYPTION_KEY` went into zproject/test_extra_settings.py,
   which is where zproject/test_settings.py asks for new test settings.
2. **T037 converter topic**: No converter parameter was added. The converters
   keep their own default topic, and the writer renames each reader's
   `converter_default_topic` to `imported from <Source>`. Microsoft Teams has no
   such topic (its topics come from channel names).
3. **Mapping keys**: `person_mappings` is keyed by the converted user ID and
   `channel_mappings` by the source channel ID (or `name:<name>` when the
   converter's channel isn't in the preview), because the writer works on
   converted data. This narrows data-model.md §3.2/§3.3.
4. **Roles during the run** come from the source metadata matched by email,
   falling back to the converter's role, then capped by `approver_was_owner`.
5. **Integration bots** in the converted data become deactivated bots owned by
   the approver, so their messages keep a sender.
6. **Preview estimates**: Slack and Teams previews report `files: 0`, because
   file metadata lives in the message files the preview doesn't read;
   Mattermost reports no date range for the same reason.
7. **Cancel** is also allowed from `setup` (creator or owner).
8. **Avatars** of new accounts aren't imported (T090); matched accounts are
   never modified.
9. **File hosts**: which hosts are fetched stays the converter's choice; the
   fetch policy only decides where credentials go and how failures are
   recorded. Links to files that failed to download are restored to their
   original URLs in message content.
10. **Shared emails**: as in spec.md, the first source person with an email is
    matched and the rest get placeholder accounts.
11. **Permission errors** use the existing 400 "Insufficient permission"
    `JsonableError` pattern ("following existing permission errors" in
    contracts/rest-api.md) rather than a new 403 error.
12. **Progress in events** omits `files_not_downloaded`, which can be long; the
    full list is in `summary`.
13. **Failed-import cleanup (T115)**: `delete_old_unclaimed_attachments -f`
    also deletes the uploaded archives and working directories of imports that
    failed more than 7 days ago; such imports can't be restarted afterwards.
    `--clean-up-storage` skips files that belong to a history import.
14. **API changelog files** are api_docs/unmerged.d/ZF-1bfc51.md (setting) and
    ZF-f4c2be.md (endpoints and event): the merge tooling only accepts
    `ZF-` plus six hex characters. `PATCH /realm` isn't in zulip.yaml, so the
    setting is documented in the register response and `realm/update_dict`.
15. **Web permission widget (T120)**: "Who can import history" is under
    **Organization permissions → Other permissions**, as the help center
    article says, because `can_manage_billing_group` lives on a different
    page (Billing). The visual checks (T070, T083, T117, T121) used mocked API
    responses in light theme and English, at wide and 480px widths.
16. **Soft-deactivated users** get read `UserMessage` rows for imported
    channel messages, unlike research.md's "skip `long_term_idle` users":
    soft reactivation would otherwise add the imported history as unread,
    against FR-028. Soft reactivation skips messages that already have rows.
17. **T128 (quickstart walkthrough)** was covered by the automated end-to-end
    tests rather than a manual dev-server walkthrough; see the completion
    report.
