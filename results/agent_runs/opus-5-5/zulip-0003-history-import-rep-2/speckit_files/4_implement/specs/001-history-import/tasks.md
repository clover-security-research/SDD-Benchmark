---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, events-and-notifications.md, operator-settings.md), quickstart.md

**Tests**: Included. `AGENTS.md` ("Testing Requirements", "Each Commit Must: Pass tests") requires tests with every server change, and quickstart.md §1 names the test modules and one test per SC-008 security outcome. Following Zulip's commit discipline, each test task goes in the **same commit** as the implementation task it covers. Tests are listed first in each story so the expected behavior is pinned down before coding. They don't need to be committed separately as failing tests.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US8 from spec.md)
- Every task names exact file paths. Code references use symbol names, not line numbers (`AGENTS.md`).
- `data-model.md Entity.field` citations point to the canonical field definitions and constraints. Constraints aren't repeated here unless a task narrows them.

## Path Conventions

Zulip's Django monolith at the repository root: backend in `zerver/`, `zproject/`, `puppet/`, `scripts/`; web client in `web/src/`, `web/templates/`, `web/tests/`; docs in `starlight_help/`, `docs/`, `api_docs/` (see plan.md "Project Structure").

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here:

1. **Shared planning modules go in Foundational.** `roles.py`, `people.py` (`plan_person_mappings`) and `channels.py` (`plan_channel_mappings`) are pure functions used by both the preview (US2) and the run (US1). They carry the SC-008 safety rules (no owner role, no activation changes, privacy-safe merging). Splitting those rules across later stories would leave commits with unsafe intermediate behavior. US4 and US5 add the write-side behavior specific to them (role raises, guest filtering, re-planning at run start) and the end-to-end security tests.
2. **All FR-018 run-start checks are implemented together in US3**, including the fingerprint check that US7 scenario 3 describes. US7 covers **Update link**.
3. **Re-uploading an archive** is accepted in every status that data-model.md "What can be changed in each status" allows for "Update link / re-upload". This widens research R12, whose tusd pre-create check allowed only `setup`. data-model.md is treated as canonical.
4. **MVP scope is US1 + US2 + US3**, since all three are P1 in spec.md and owner approval is the control that makes imports safe. The feature stays behind `HISTORY_IMPORT_ENABLED` (default `False`) until those three are done.
5. **Commit and PR order follows plan.md "Suggested PR and commit sequence"** (PR A converter prep → PR B models → … → PR F web and help). The phases below group work by story. A story's backend tasks can land in the PR that plan.md assigns them to.
6. `check_token_access` in research R6 is `check_slack_token_access` in `zerver/data_import/slack.py`. `api_docs/unmerged.d/` doesn't exist yet. The first API task creates it as `.claude/rules/api-changelog.md` describes.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings, secret, logger, package skeleton, and test fixtures

- [X] T001 Add `HISTORY_IMPORT_ENABLED = False`, `HISTORY_IMPORT_ENABLED_REALM_IDS: set[int] | None = None` and `HISTORY_IMPORT_MAX_CONCURRENT_RUNS = 2` to `zproject/default_settings.py`, and document them in `zproject/prod_settings_template.py`, including the outgoing-proxy requirement (contracts/operator-settings.md "Django settings", research R14). Set `HISTORY_IMPORT_ENABLED = True` in `zproject/test_extra_settings.py` so tests exercise the feature.
- [X] T002 [P] Add the `history_import_credentials_key` secret (32 random bytes, base64) to `scripts/setup/generate_secrets.py` for new installs and upgrades, following `push_registration_encryption_keys`. Expose it as `settings.HISTORY_IMPORT_CREDENTIALS_KEY` in `zproject/computed_settings.py`, with a fixed test value for `zproject/test_extra_settings.py` (research R6, contracts/operator-settings.md "Secret").
- [X] T003 Add the `zulip.history_import` logger, writing `/var/log/zulip/history_imports.log`, to `LOGGING` in `zproject/computed_settings.py`. Add the log file to `puppet/zulip/templates/logrotate/zulip.template.erb` (contracts/operator-settings.md "Logs").
- [X] T004 [P] Create the package `zerver/lib/history_import/__init__.py` (empty) per plan.md "Source Code".
- [X] T005 [P] Create small export fixtures in `zerver/tests/fixtures/slack_fixtures/history_import/`, `zerver/tests/fixtures/mattermost_fixtures/history_import/` and `zerver/tests/fixtures/microsoft_teams_fixtures/history_import/`, with every case listed in quickstart.md "Prerequisites": `design` matching `#design`, a new `ops`, a private `legal` vs public `#legal`, an `hr` channel for the private `#hr` case, `random` for exclusion, the iago email in different capitalization, a deactivated-user match, a source-deleted person matching an active user, a person with no match, a person with no email, one person per source role, a former channel member, a thread, a DM, a group DM, a reaction, a custom emoji whose name clashes with a dev realm emoji, and files on the vendor host, a public customer host, an erroring host and a private-network host.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Converter preparation (no-op refactors), data model, permission setting, security primitives, permission matrix, shared planning functions, status helper, events, DMs and read endpoints. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Converter preparation (plan.md PR A, no behavior change)

- [X] T006 Make the converters take a `requests.Session` argument, defaulting to `_data_import_session`, instead of calling `requests.get` directly. Change `get_slack_api_data` and `check_slack_token_access` in `zerver/data_import/slack.py`, the Graph pagination in `zerver/data_import/microsoft_teams.py`, and the download helpers in `zerver/data_import/import_util.py`. Update mocks in `zerver/tests/test_slack_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` (research R5 point 2). The only behavior change is that these calls now go through the outgoing proxy. Say so in the commit message.
- [X] T007 Stop storing `Authorization` headers in `UploadFileRequest` in `zerver/data_import/import_util.py`. Add a per-request credential callback parameter to the file download path, and have `zerver/data_import/microsoft_teams.py` pass a callback that attaches the Graph token only for `hosted_content_api_url` (graph.microsoft.com), so the command-line converter behaves as before. Cover this in `zerver/tests/test_microsoft_teams_importer.py` (research R5 point 3).
- [X] T008 Write an optional `source_role` key on each converted user record, using the spec's role-table names (for example `slack_primary_owner`, `mattermost_team_admin`, `teams_guest`), in `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py`. Assert the key in `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py` and `zerver/tests/test_microsoft_teams_importer.py`. The command-line import must ignore the key (research R10).
- [X] T009 Factor the helpers in `zerver/lib/import_realm.py` that depend on the module-level `ID_MAP` (`fix_upload_links`, `fix_message_content_attributes`, `re_map_realm_emoji_codes`, and the rendering in `import_message_data`/`_process_message_file`) so that they take ID maps as explicit arguments. Keep existing callers equivalent. `zerver/tests/test_import_export.py` must pass unchanged (research R2).

### Permission setting and data model (plan.md PR B)

- [X] T010 Add `Realm.can_import_history_group` (data-model.md `Realm.can_import_history_group`) and its `GroupPermissionSetting` entry in `REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py`. Add migrations `zerver/migrations/0819_realm_can_import_history_group.py`, `0820_set_default_value_for_can_import_history_group.py` and `0821_alter_realm_can_import_history_group.py`, following `0714`–`0716` (`can_set_topics_policy_group`) and `docs/subsystems/schema-migrations.md`. Renumber them if `main` has moved.
- [X] T011 Allow only owners to change `can_import_history_group` in `zerver/views/realm.py`, like `can_manage_billing_group`, returning "Must be an organization owner". Document the `PATCH /realm` parameter, the `/register` `realm_can_import_history_group` field and the `realm update_dict` event in `zerver/openapi/zulip.yaml`. Create `api_docs/unmerged.d/ZF-history-import.md` per `.claude/rules/api-changelog.md`. Add tests to `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` (FR-001, contracts/rest-api.md "Changes to existing endpoints").
- [X] T012 [P] Add the **Who can import history** group-setting widget, read-only for non-owners, to `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_config.ts`, `web/src/settings_org.ts` and `web/src/state_data.ts` (`realm_can_import_history_group`), using the existing `group_setting_pill` pattern (research R22). Extend the relevant node tests in `web/tests/`.
- [X] T013 [P] Add the `HISTORY_IMPORT_CREATED` (1001) through `HISTORY_IMPORT_SCHEDULE_CHANGED` (1010) values to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` (research R13, data-model.md "AuditLogEventType").
- [X] T014 Create `HistoryImport`, `HistoryImportUser`, `HistoryImportChannel`, `HistoryImportMessage` and `HistoryImportFileFailure` in `zerver/models/history_imports.py`, and re-export them from `zerver/models/__init__.py`. Define every field exactly as in data-model.md:
  - `HistoryImport.realm`, `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.archive_kind`, `HistoryImport.archive_url`, `HistoryImport.archive_upload_path_id`, `HistoryImport.archive_size`, `HistoryImport.archive_fingerprint`, `HistoryImport.encrypted_credentials`, `HistoryImport.source_workspace_id`, `HistoryImport.excluded_source_channel_ids`, `HistoryImport.preview`, `HistoryImport.failure_reason`, `HistoryImport.progress`, `HistoryImport.summary`, `HistoryImport.created_by`, `HistoryImport.date_created`, `HistoryImport.submitted_at`, `HistoryImport.submitted_by_owner`, `HistoryImport.approved_by`, `HistoryImport.approved_at`, `HistoryImport.declined_by`, `HistoryImport.cancelled_by`, `HistoryImport.scheduled_start`, `HistoryImport.started_at`, `HistoryImport.ended_at`, `HistoryImport.last_progress_at`;
  - `HistoryImportUser.history_import`, `HistoryImportUser.source_user_key`, `HistoryImportUser.user_profile`, `HistoryImportUser.action`, `HistoryImportUser.role_before`, `HistoryImportUser.role_after`;
  - `HistoryImportChannel.history_import`, `HistoryImportChannel.source_channel_key`, `HistoryImportChannel.stream`, `HistoryImportChannel.action`, `HistoryImportChannel.subscribed_count`;
  - `HistoryImportMessage.history_import`, `HistoryImportMessage.source_message_key`, `HistoryImportMessage.message`;
  - `HistoryImportFileFailure.history_import`, `HistoryImportFileFailure.message`, `HistoryImportFileFailure.url`, `HistoryImportFileFailure.reason`.

  Status choices must include all 12 states from the data-model.md "State machine" section. Also add the unique constraints on `(history_import, source_*_key)`, the partial unique index on `realm` where `status IN (queued, running)`, and the `(status, scheduled_start)` index (data-model.md "Constraints and indexes").
- [X] T015 Generate `zerver/migrations/0822_historyimport_and_mapping_tables.py` for T014 with `./manage.py makemigrations`, and check that the partial unique index and indexes are in it.
- [X] T016 [P] Write `zerver/tests/test_history_import_models.py`. It should check: the unique `(history_import, source_user_key)`, `(history_import, source_channel_key)` and `(history_import, source_message_key)` constraints; that the partial index rejects a second `queued`/`running` import in the same realm but allows one in another realm; and that `HistoryImportFileFailure.message` is set to null when its message is deleted.

### Security primitives

- [X] T017 [P] Implement `encrypt_credentials(dict) -> bytes` and `decrypt_credentials(bytes) -> dict` with `nacl.secret.SecretBox` and `settings.HISTORY_IMPORT_CREDENTIALS_KEY` in `zerver/lib/history_import/credentials.py`, for storage in `HistoryImport.encrypted_credentials` (data-model.md `HistoryImport.encrypted_credentials`; research R6). Decrypting with a rotated key raises a typed error that callers map to the "Credentials must be entered again" failure. Add tests in `zerver/tests/test_history_import_outgoing.py`.
- [X] T018 [P] Implement `HistoryImportSession` in `zerver/lib/history_import/outgoing.py`, a subclass of `OutgoingSession` with `role="history_import"` and the data-import `Retry` policy (research R5):
  - automatic redirects are off; up to 5 redirects are followed manually, with an optional `require_https` and the credential policy re-applied at each hop;
  - `credentials_for_url(source, url, credentials)` returns headers only for https URLs whose host is exactly one of the vendor's hosts (Slack: `slack.com`, `files.slack.com`, `*.slack.com`; Microsoft: `graph.microsoft.com`; Mattermost: none);
  - when `settings.PRODUCTION` is true and no outgoing proxy is configured, every request is refused.

  Tests in `zerver/tests/test_history_import_outgoing.py` cover: a customer-domain URL gets no `Authorization` header and no token query; a redirect from a vendor host to another host drops credentials; more than 5 redirects fail; the session refuses requests in production with no proxy (SC-008).
- [X] T019 Add a Django system check to `zerver/checks.py` that reports an error ("History import requires the outgoing HTTP proxy") when `PRODUCTION` and `HISTORY_IMPORT_ENABLED` are set but no proxy is configured. Test it in `zerver/tests/test_checks.py` (research R5 point 4, contracts/operator-settings.md).
- [X] T020 [P] Implement `RangeRequestFile(io.RawIOBase)`, a seekable read-only file with a small block cache that reads through `HistoryImportSession`, in `zerver/lib/history_import/remote_archive.py`. Also add:
  - `validate_archive_link(url)`, which sends HEAD then `GET bytes=0-0`, requires `206` with a `Content-Range` total and https after every redirect, and raises the exact error strings from contracts/rest-api.md `POST /realm/history_imports`;
  - `open_archive(history_import)`, which returns a file object for link mode, or for upload mode (local file or S3 range GETs on the upload backend);
  - a `bytes_fetched` counter.

  Validate links against data-model.md `HistoryImport.archive_url` and record their size in `HistoryImport.archive_size` (research R3). Add tests with `responses` in `zerver/tests/test_history_import_preview.py`: non-https link, unreachable link, no range support, redirect to http, and a zip read that fetches only the tail.
- [X] T021 [P] Implement `compute_fingerprint(zipfile.ZipFile, total_length) -> str` in `zerver/lib/history_import/fingerprint.py`. It's SHA-256 over entries sorted by name (name, CRC-32, compressed size, uncompressed size) plus the total length, stored in data-model.md `HistoryImport.archive_fingerprint` (research R4). Tests in `zerver/tests/test_history_import_preview.py` check that the same zip at two URLs gives the same fingerprint, and that one changed entry gives a different one.

### Permissions, feature gate, planning functions

- [X] T022 Implement `zerver/lib/history_import/permissions.py` (research R15):
  - `history_import_enabled_for_realm(realm)`, which checks `HISTORY_IMPORT_ENABLED` and `HISTORY_IMPORT_ENABLED_REALM_IDS`;
  - `can_view_history_imports`, `can_create_history_import`, `can_edit_pending_history_import`, `can_submit_history_import`, `can_approve_history_import` and `can_cancel_history_import`. Each is a pure function of (user, import) that encodes the FR-033 table and contracts/rest-api.md "Permission matrix", using `user_has_permission_for_group_setting(realm.can_import_history_group, …)` and `is_realm_owner`;
  - a `require_*` helper per function that raises the standard "Insufficient permission" `JsonableError`, and one that raises "History import is not enabled on this server."

  Write a table-driven test covering every cell of FR-033, including guests and non-group members, in `zerver/tests/test_history_import_permissions.py`.
- [X] T023 [P] Implement `SOURCE_ROLE_TO_ZULIP_ROLE`, the spec's "Role mapping" table, and `mapped_role(source_role)` in `zerver/lib/history_import/roles.py`. Unknown roles map to Member. Add a test in `zerver/tests/test_history_import_permissions.py` asserting that no value is `UserProfile.ROLE_REALM_OWNER` (research R10, SC-008).
- [X] T024 Define normalized `SourcePerson` (key, email, full name, avatar URL, time zone, is_active, source_role, is_bot) and `SourceChannel` (key, name, description, is_private, current member keys, estimated message count) dataclasses in `zerver/lib/history_import/sources.py`. The preview (US2) and the run (US1) both produce these.
- [X] T025 Implement `plan_person_mappings(realm, persons)` in `zerver/lib/history_import/people.py`, a pure function used by both preview and run. It matches on `delivery_email__iexact` and maps emails that differ only in case to one account. People with no email, bots and mirror dummies always get `CREATED`, deactivated. New accounts are active or inactive from the source. Matched accounts get a role raise to the higher of current and `mapped_role`. Nothing ever becomes owner, and nothing about a matched account other than its role is planned. Its output is the values written later to data-model.md `HistoryImportUser.source_user_key`, `HistoryImportUser.action`, `HistoryImportUser.role_before` and `HistoryImportUser.role_after` (FR-019–FR-021, research R10). Add unit tests in `zerver/tests/test_history_import_preview.py`.
- [X] T026 Implement `plan_channel_mappings(realm, creator, channels, excluded_keys)` in `zerver/lib/history_import/channels.py`, a pure function used by both preview and run (FR-022, FR-023, research R11):
  - names are normalized with the converters' rule;
  - a channel merges only into an active stream that matches `name__iexact` and passes both FR-023 conditions (owner or `is_user_in_can_administer_channel_group` for private targets);
  - otherwise it gets a free `"<name> (imported)"`/`"(imported N)"` name, truncated to `Stream.MAX_NAME_LENGTH` with the suffix kept, and checked case-insensitively against archived streams too;
  - it records `not_merged_reason`;
  - excluded channels are left out.

  Its output feeds data-model.md `HistoryImportChannel.source_channel_key` and `HistoryImportChannel.action`. Add unit tests in `zerver/tests/test_history_import_preview.py`, including names that differ only in case and suffix truncation.

### Status helper, events, DMs, read endpoints

- [X] T027 Create `zerver/actions/history_imports.py` (research R6, R21; data-model.md "State machine") with:
  - `history_import_to_dict(history_import)`, which builds the `HistoryImportObject` from contracts/rest-api.md. It never includes credentials (`has_credentials` only), and uses API string names for `HistoryImport.source`, `HistoryImport.status` and `HistoryImport.archive_kind`;
  - `notify_history_import_event(history_import, op, data)`, which uses `send_event_on_commit` to reach owners and members of `can_import_history_group`;
  - `do_set_history_import_status(history_import, status, *, acting_user, reason=None)`. On entering a final status, in one transaction, it: nulls `HistoryImport.encrypted_credentials` and `HistoryImport.archive_url`; schedules deletion of the file at `HistoryImport.archive_upload_path_id` and of the working directory; sets `HistoryImport.ended_at`; sets `HistoryImport.failure_reason` when given; writes the matching `HISTORY_IMPORT_*` audit entry; and sends the `update` event.

  Add the `history_import` event schema (`add`/`update`) to `zerver/lib/event_types.py`, with tests in `zerver/tests/test_events.py`. Add one test per final status asserting `encrypted_credentials IS NULL` and `archive_url IS NULL` in `zerver/tests/test_history_import_models.py` (SC-008).
- [X] T028 [P] Implement `send_history_import_dm(history_import, recipients, render)` in `zerver/lib/history_import/notifications.py` (research R20, contracts/events-and-notifications.md "Notification Bot direct messages"). It uses `internal_send_private_message` from `get_system_bot(settings.NOTIFICATION_BOT, realm.id)`, renders under `override_language(user.default_language)`, deduplicates recipients, always links `/#organization/import-history/<id>`, and has a `cap_list(items, 20)` helper that adds "and N more". Message templates are added by the stories that send them. No text may include credentials or the archive URL.
- [X] T029 Add `GET /realm/history_imports` (newest first) and `GET /realm/history_imports/{history_import_id}` to `zerver/views/history_imports.py`, routed in `zproject/urls.py` with `rest_path`. Both call `permissions.py`. Document them in `zerver/openapi/zulip.yaml` under a new `history_imports` tag, add to `api_docs/unmerged.d/ZF-history-import.md`, and test them in `zerver/tests/test_history_import_api.py` (feature off, no permission, response has no credential keys).
- [X] T030 Add `realm_history_import_enabled` (all clients) and `history_imports` (only when `history_import` is in `fetch_event_types`, the user can view imports, and the feature is enabled) to `fetch_initial_state_data`, and handle `history_import` events in `apply_event`, in `zerver/lib/events.py`. Document them in `zerver/openapi/zulip.yaml` and test them in `zerver/tests/test_events.py` and `zerver/tests/test_home.py` (contracts/rest-api.md "Changes to existing endpoints").

**Checkpoint**: Foundation ready. Permission setting, models, security primitives, planning functions and read API exist. User story work can begin.

---

## Phase 3: User Story 1 - Import a workspace's history into the organization already in use (Priority: P1) 🎯 MVP

**Goal**: An import manager creates an import from Slack, Mattermost or Teams with an uploaded archive or an https link. An approved import runs and writes channels, DMs, people and messages into the existing organization, without notifications and without deleting or resetting anything.

**Independent Test**: For each of the three fixtures, put an import in `approved` with a fingerprint, run it through the `history_imports` worker, and check spec US1 scenarios 1–6 against the realm. Separately, create an import through `POST /realm/history_imports` with a link and with a tus upload (scenario 7).

### Tests for User Story 1

- [X] T031 [P] [US1] Write end-to-end run tests in `zerver/tests/test_history_import_run.py`, one class per source fixture, for spec US1 scenarios 1–6:
  - `design` merged into `#design` with settings unchanged, and `#ops` created with source name and description;
  - thread to topic with the original `date_sent`;
  - a non-thread message in `imported from Slack` (and Mattermost, Microsoft Teams);
  - DM history joins an existing DM conversation, with imported messages in sent-time order among themselves (narrowed per research R1);
  - no unread counts, no `mentioned`/wildcard flags, no `has_alert_word`, no emails in `django.core.mail.outbox`, no push or missed-message queue events, no edit history;
  - `UserMessage` rows exist for long-term-idle recipients.
- [X] T032 [P] [US1] Write create-endpoint tests in `zerver/tests/test_history_import_api.py` (every contracts/rest-api.md `POST /realm/history_imports` error, missing Slack scopes, credentials never echoed, `CREATED` audit entry, `add` event). Write tusd upload-kind tests in `zerver/tests/test_tusd.py` (permission, status, size limit, `MAX_WEB_DATA_IMPORT_SIZE_MB == 0` refusal, path recorded).

### Implementation for User Story 1

- [X] T033 [US1] Implement `do_create_history_import(realm, creator, source, credentials, archive_url)` in `zerver/actions/history_imports.py`. It validates the source and credentials (data-model.md `HistoryImport.source`, `HistoryImport.encrypted_credentials`; the Slack token is checked with `check_slack_token_access` and `SLACK_IMPORT_TOKEN_SCOPES` through `HistoryImportSession`), validates the link with `validate_archive_link` (data-model.md `HistoryImport.archive_url`, `HistoryImport.archive_size`), and sets `HistoryImport.archive_kind`. It creates the row in `setup` with `HistoryImport.created_by` and `HistoryImport.date_created`, writes `HISTORY_IMPORT_CREATED` with `{history_import_id, source, archive_kind}`, and sends the `add` event. In link mode it then moves to `previewing` and enqueues the `history_import_preview` `deferred_work` event; the handler is added in US2 (T053).
- [X] T034 [US1] Add `POST /realm/history_imports` to `zerver/views/history_imports.py` and route it in `zproject/urls.py`. The response is `{history_import, upload_url}`. Document it in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-history-import.md` (contracts/rest-api.md).
- [X] T035 [US1] Add the `history_import_id` upload kind to `handle_tusd_hook` in `zerver/views/tusd.py` (research R12). The pre-create hook authenticates the logged-in user, requires `can_edit_pending_history_import`, an allowed status, and size ≤ `MAX_WEB_DATA_IMPORT_SIZE_MB`, and uses the path `history_import/<realm_id>/<import_id>/<random>/archive.zip`. The pre-finish hook records data-model.md `HistoryImport.archive_upload_path_id` and `HistoryImport.archive_size`, moves the import to `previewing`, and enqueues `history_import_preview`.
- [X] T036 [US1] Add `run_converter(history_import, archive_path, output_dir, session)` to `zerver/lib/history_import/sources.py`. It calls `do_convert_zipfile`/`do_convert_directory` (Slack), `do_convert_data` (Mattermost) or `do_convert_directory` (Teams) with the injected `HistoryImportSession` and the `credentials_for_url` callback. Also add `read_converted_people(output_dir)` and `read_converted_channels(output_dir)`, which build `SourcePerson`/`SourceChannel` from the converter output, including `source_role`.
- [X] T037 [US1] Create `zerver/lib/history_import/merge.py` with a `MergeContext` holding the converter-to-realm ID maps used with the factored `import_realm.py` helpers (T009). Add the **users** step: apply `plan_person_mappings` and, for each person without an existing mapping row, in one `transaction.atomic()`, write a `HistoryImportUser` row (data-model.md `HistoryImportUser.source_user_key`, `HistoryImportUser.user_profile`, `HistoryImportUser.action`).
  - `CREATED` accounts: use `create_user_profile` with an unusable password, source full name and time zone, active or inactive from the plan, and `RealmUserDefault` settings. Add them to system groups with `add_users_to_system_user_groups`. Send no `ScheduledEmail` or invitation. Write `USER_CREATED` with `extra_data.history_import_id` and send a `realm_user` `add` event.
  - `MATCHED` accounts: never write `is_active`, name, avatar, time zone or settings.
- [X] T038 [US1] Add the **channels** and **subscriptions** steps to `zerver/lib/history_import/merge.py` (research R11):
  - planned new channels are created with `create_stream_if_needed`, using source name, description and privacy, with no announcement message; merged streams aren't modified;
  - current members are subscribed with `bulk_add_subscriptions` (`acting_user=None`, `history_import_id` in the audit `extra_data`), and deactivated accounts get `is_user_active=False`;
  - write a `HistoryImportChannel` row (data-model.md `HistoryImportChannel.source_channel_key`, `HistoryImportChannel.stream`, `HistoryImportChannel.action`, `HistoryImportChannel.subscribed_count`) in the same transaction.
- [X] T039 [US1] Add the **DM groups** step (every DM and group DM through `get_or_create_direct_message_group`) and the **emoji** step (insert `RealmEmoji`, skipping names that already exist and are active, per research R18; `REALM_EMOJI_ADDED` audit entries carry `history_import_id`) to `zerver/lib/history_import/merge.py`.
- [X] T040 [US1] Add the **messages** step to `zerver/lib/history_import/merge.py` (research R1, R8, R9; FR-025–FR-029):
  - process messages in sent-time order, in batches of 1000 sorted by `(date_sent, source order)`, skipping source keys that already have a mapping row;
  - keep the converters' thread topics, and put other channel messages in `imported from <Source>`;
  - render with the factored helpers;
  - bulk-insert `Message`, and `UserMessage` with `read` (plus `starred` and `is_private` where they apply) and never mention, wildcard or alert-word flags. Create rows for long-term-idle users too;
  - insert reactions, remapping clashing emoji to the existing realm emoji;
  - set no edit history;
  - in the same transaction: write `HistoryImportMessage` rows (data-model.md `HistoryImportMessage.source_message_key`, `HistoryImportMessage.message`), update `HistoryImport.progress` (`writing.step`, `writing.last_batch`), and update `HistoryImport.last_progress_at`.
- [X] T041 [US1] Add a post-write step to `zerver/lib/history_import/merge.py` that updates `Stream.first_message_id` and subscriber counts for affected streams and clears the per-realm message caches that are affected (research R9).
- [X] T042 [US1] Implement `run_history_import(history_import_id)` in `zerver/lib/history_import/run.py`:
  - ignore imports in a final status; resume imports already `running`; otherwise move `queued` → `running`, setting `HistoryImport.started_at` and writing `HISTORY_IMPORT_STARTED`;
  - set phase `downloading_archive`: stream the whole archive through `HistoryImportSession` into `<IMPORT_TMPFILE_DIRECTORY>/history_import/<id>/`;
  - set phase `converting` (`run_converter`), then phase `writing` (the merge steps in the research R8 order);
  - if the worker restarts before `writing`, delete the working directory and restart that phase;
  - on success call `do_set_history_import_status(..., completed)`. On an exception, log to `zulip.history_import` (no credentials, no URL query strings) and call `do_set_history_import_status(..., failed, reason=…)`.
- [X] T043 [US1] Create the queue worker `zerver/worker/history_imports.py` (`@assign_queue("history_imports")`, which calls `run_history_import`), following the redelivery handling in `zerver/actions/data_import.py:import_slack_data`. Add a worker test in `zerver/tests/test_history_import_run.py`.
- [X] T044 [P] [US1] Add `history_imports` to `$base_queues` in `puppet/zulip/manifests/app_frontend_base.pp`, and default `history_imports_workers` to 2 in `puppet/zulip/templates/supervisor/zulip.conf.template.erb` (research R7, contracts/operator-settings.md "Processes").
- [X] T045 [US1] Add a resume test to `zerver/tests/test_history_import_run.py`: interrupt after the first message batch by raising inside the second batch, run again, and assert that message, account and subscription counts equal the export's, with no duplicate `HistoryImportMessage` keys (FR-037, edge case "The run is interrupted").
- [X] T046 [P] [US1] Create the **Organization settings → Import history** section in `web/src/settings_history_imports.ts` and `web/templates/settings/history_imports_admin.hbs`, and register it in `web/src/settings_sections.ts` and `web/src/admin.ts` like `settings_exports.ts`. Show it only when `realm_history_import_enabled` is true and the user can view imports. The list shows status, started by, approved by and scheduled time (FR-034). Handle `history_import` `add`/`update` in `web/src/server_events_dispatch.js`. Add tests in `web/tests/settings_history_imports.test.cjs`.
- [X] T047 [US1] Add the **Start import** form to `web/src/settings_history_imports.ts` and `web/templates/settings/history_imports_admin.hbs`: the source picker, credential fields per source (cleared after submit and never pre-filled), and an archive link field or Uppy/tus upload reusing the setup in `web/src/portico/slack-import.ts`. Hide the upload option when uploads are disabled. Extend `web/tests/settings_history_imports.test.cjs`.
- [X] T048 [US1] Visually check the list and Start import form with the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`), following `.claude/rules/ui-testing.md`: light and dark themes, narrow width, long names, and error states.

**Checkpoint**: An approved import runs end to end for all three sources, and imports can be created by link or upload.

---

## Phase 4: User Story 2 - Preview what the import will do, and exclude channels (Priority: P1)

**Goal**: After setup, a preview is built in the background from the archive's metadata only. It shows creates, merges, people, role raises, counts and warnings. The import manager can exclude channels before submitting.

**Independent Test**: Create an import from a fixture link, wait for `preview_ready`, compare each preview field to the fixture and realm state (spec US2 scenarios 1–4), exclude `random`, run, and check that nothing from `random` was written (scenario 5).

### Tests for User Story 2

- [X] T049 [P] [US2] Write preview tests in `zerver/tests/test_history_import_preview.py` for each source:
  - counts, merge lines and `new_subscriber_count` match the fixture;
  - 40-matched/10-new style counts;
  - an existing Member raised to Administrator is listed in `role_raises`;
  - `legal` shows `private_source_public_target` with `legal (imported)`;
  - an invalid archive for the chosen source gives `preview_failed` with a clear reason;
  - a message dated after the preview build time gives `preview_failed` (research R17);
  - `previous_import_from_same_workspace` and `seat_limit_exceeded` warnings appear when they should;
  - `bytes_fetched` stays bounded (no full download, FR-006);
  - the ready and failed DMs reach the creator.
- [X] T050 [P] [US2] Write exclusion tests in `zerver/tests/test_history_import_run.py` (an excluded `random` creates or changes no messages, subscriptions, files or channel) and in `zerver/tests/test_history_import_api.py` (PATCH exclusions: allowed in `preview_ready`, unknown keys rejected).

### Implementation for User Story 2

- [X] T051 [US2] Add per-source metadata readers to `zerver/lib/history_import/sources.py` that work on a `zipfile.ZipFile` over `RangeRequestFile` (research R3):
  - Slack: `users.json`, `channels.json`, `groups.json`, `dms.json`, `mpims.json`, and per-day file sizes calibrated with a bounded sample;
  - Mattermost: stream `import.jsonl`, parsing only `user`/`team`/`channel`/`direct_channel` lines, counting posts, and taking the `create_at` range;
  - Teams: `users/usersList.json` and the `teams/` metadata.

  Each returns `SourcePerson`/`SourceChannel` lists, the date range, the file count, and the workspace ID for data-model.md `HistoryImport.source_workspace_id` (research R19).
- [X] T052 [US2] Implement `build_preview(history_import)` in `zerver/lib/history_import/preview.py`. It opens the archive, computes the fingerprint (T021), runs the metadata reader, `plan_person_mappings` and `plan_channel_mappings`, and fills the preview document exactly as specified for data-model.md `HistoryImport.preview`: `existing_conversations_with_earlier_messages` (research R1); `seat_limit` through `check_spare_licenses_available` when `settings.CORPORATE_ENABLED` (research R10); `warnings`; and failure when any timestamp is after the build time (research R17). It stores data-model.md `HistoryImport.archive_fingerprint` and `HistoryImport.source_workspace_id`.
- [X] T053 [US2] Handle the `history_import_preview` event in `zerver/worker/deferred_work.py`. It calls `build_preview` and moves `previewing` → `preview_ready`, or → `preview_failed` with data-model.md `HistoryImport.failure_reason`. It sends the `update` event and the "Preview ready"/"Preview failed" DMs, whose templates go in `zerver/lib/history_import/notifications.py` (contracts/events-and-notifications.md).
- [X] T054 [US2] Implement `do_update_history_import_exclusions` in `zerver/actions/history_imports.py`, for data-model.md `HistoryImport.excluded_source_channel_ids`. This task narrows the canonical rule: edits are accepted only in `preview_ready`. Every other status returns "Excluded channels can't be changed after submission." (research R16). Add the `excluded_source_channel_ids` parameter of `PATCH /realm/history_imports/{history_import_id}` to `zerver/views/history_imports.py`, and document it in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-history-import.md`.
- [X] T055 [US2] Make `zerver/lib/history_import/run.py` and `zerver/lib/history_import/merge.py` honor exclusions: pass `excluded_source_channel_ids` to `plan_channel_mappings`, and skip excluded channels' messages, reactions, subscriptions and file downloads (FR-010).
- [X] T056 [P] [US2] Create the preview panel `web/templates/settings/history_import_preview.hbs`. It shows channels to create, the "source → existing" merges with new-subscriber counts, channels not merged with reason and new name, matched and new people, role raises by name with current and resulting role, new accounts by role, estimated messages, files, date range, the R1 counter, and warnings. Add per-channel exclusion checkboxes, which send PATCH, wired in `web/src/settings_history_imports.ts`. Extend `web/tests/settings_history_imports.test.cjs`.
- [X] T057 [US2] Visually check the preview panel (`web/templates/settings/history_import_preview.hbs`) with the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`): many channels, long channel names, empty role-raise list, warnings, preview failed state, both themes, narrow width.

**Checkpoint**: Imports produce an accurate preview, and exclusions are honored by the run.

---

## Phase 5: User Story 3 - Owner approval and scheduling (Priority: P1)

**Goal**: Non-owner submissions need an owner to approve them, and owners are notified by DM. Owner submissions are approved straight away. Approved imports start at their scheduled time through the scheduler, within the concurrency limits, after the run-start checks.

**Independent Test**: As a non-owner, submit with a scheduled time. Check the owner DMs, that nothing runs before approval or before the time, and that after approval `deliver_scheduled_history_imports` queues it at the time and the worker runs it. Repeat as an owner and check that there's no approval step.

### Tests for User Story 3

- [X] T058 [P] [US3] Write API tests in `zerver/tests/test_history_import_api.py` for spec US3 scenarios 1, 2 and 4–7:
  - non-owner submit → `awaiting_approval` plus a DM to every active owner, with role raises listed by name;
  - owner submit → `approved` with `approved_by = creator` and no DM;
  - decline → `declined` plus a DM to the creator;
  - changing the schedule keeps approval;
  - cancel follows the permission matrix, and is refused once `queued`/`running` with "This import has already started.";
  - exclusions are refused after submission;
  - submit is blocked by `seat_limit_exceeded`;
  - one audit entry per action.
- [X] T059 [P] [US3] Write scheduler and start-check tests in `zerver/tests/test_history_import_scheduler.py`:
  - waits until `scheduled_start`; a null or past time starts on the next pass (edge case "An owner approves after the scheduled time has passed");
  - at most `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` across the server and 1 per realm;
  - oldest approval first;
  - feature off → nothing is queued and pending imports stay pending;
  - a stale `running` heartbeat (over 30 minutes) is re-enqueued;
  - creator deactivated or removed from the group → `cancelled` with `creator_lost_permission` plus DMs;
  - archive central directory changed after approval → `failed` with `archive_changed`, no messages written, DMs (spec US7 scenario 3, SC-008);
  - a timestamp after `submitted_at` → `failed` before writing (research R17).

### Implementation for User Story 3

- [X] T060 [US3] Implement `do_submit_history_import(history_import, acting_user, scheduled_start)` in `zerver/actions/history_imports.py`. It's allowed only from `preview_ready` with no preview error or `seat_limit_exceeded`, and sets data-model.md `HistoryImport.submitted_at` and `HistoryImport.submitted_by_owner`.
  - An owner: → `approved`, with data-model.md `HistoryImport.approved_by` set to the creator and `HistoryImport.approved_at`, and `HISTORY_IMPORT_SUBMITTED` plus `HISTORY_IMPORT_APPROVED` audit entries.
  - A non-owner: → `awaiting_approval`, `HISTORY_IMPORT_SUBMITTED` with `preview_counts`, and the approval DM to every active owner.
- [X] T061 [US3] Add the approval-request DM template to `zerver/lib/history_import/notifications.py`. It includes the submitter, source, schedule, merges ("→" list), channels not merged and why, matched and new counts, **every role raise by name**, messages, files, date range and warnings. Lists are capped at 20 with "and N more", and it ends with "Review and approve or decline: <link>". Also add the Approved, Declined and Cancelled templates (contracts/events-and-notifications.md).
- [X] T062 [US3] Implement `do_approve_history_import` (owners only, from `awaiting_approval`; sets data-model.md `HistoryImport.approved_by` and `HistoryImport.approved_at`; DM to the creator), `do_decline_history_import` (sets data-model.md `HistoryImport.declined_by`; final status through `do_set_history_import_status`; DM to the creator) and `do_cancel_history_import` (permission matrix; refused in `queued`/`running`; sets data-model.md `HistoryImport.cancelled_by`; DM to the creator and owners) in `zerver/actions/history_imports.py`.
- [X] T063 [US3] Add `POST /realm/history_imports/{history_import_id}/submit`, `/approve`, `/decline` and `/cancel` to `zerver/views/history_imports.py` and `zproject/urls.py`. Document them in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-history-import.md` (contracts/rest-api.md).
- [X] T064 [US3] Implement `do_change_history_import_schedule` in `zerver/actions/history_imports.py`. It validates data-model.md `HistoryImport.scheduled_start`, is allowed in the statuses that data-model.md "What can be changed in each status" lists for Schedule, keeps approval, and writes `HISTORY_IMPORT_SCHEDULE_CHANGED` with old and new values. Add the `scheduled_start` parameter to PATCH and submit in `zerver/views/history_imports.py`, and document it in `zerver/openapi/zulip.yaml`.
- [X] T065 [US3] Create the management command `zerver/management/commands/deliver_scheduled_history_imports.py`, following `deliver_scheduled_messages` (research R7). It loops once a minute and returns early when `HISTORY_IMPORT_ENABLED` is off. Each pass, in one transaction, it:
  - locks eligible `approved` rows (data-model.md `HistoryImport.scheduled_start` null or ≤ now) with `select_for_update()`;
  - counts `queued`/`running` imports against `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` and the per-realm limit of 1;
  - moves imports to `queued`, oldest data-model.md `HistoryImport.approved_at` first, skipping realms that are disabled through `HISTORY_IMPORT_ENABLED_REALM_IDS`;
  - enqueues them with `queue_event_on_commit` on `history_imports`;
  - re-enqueues `running` imports whose data-model.md `HistoryImport.last_progress_at` is more than 30 minutes old (research R8).
- [X] T066 [P] [US3] Add `zulip_deliver_scheduled_history_imports` to `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` (contracts/operator-settings.md "Processes").
- [X] T067 [US3] Add `check_history_import_can_start(history_import)` to `zerver/lib/history_import/run.py` and call it in `run_history_import` before anything is written (FR-018, research R15, R17). Checks, in order:
  1. the feature is enabled for the realm;
  2. data-model.md `HistoryImport.created_by` is active and is an owner or in `can_import_history_group`; otherwise → `cancelled` with `creator_lost_permission`;
  3. an approval exists (data-model.md `HistoryImport.approved_by` set, or `HistoryImport.submitted_by_owner`);
  4. after the download, the recomputed fingerprint equals data-model.md `HistoryImport.archive_fingerprint`; otherwise → `failed` with `archive_changed`;
  5. no converted message is dated after data-model.md `HistoryImport.submitted_at`;
  6. seat limits still hold (research R10).

  Add the Failed DM template to `zerver/lib/history_import/notifications.py`. Failures and cancellations DM the creator and owners.
- [X] T068 [US3] Add Submit (with **Start as soon as approved** or a flatpickr scheduled time in the viewer's time zone, sent as a UTC timestamp), Approve and Decline (owners, with `confirm_dialog`), Cancel (per the permission matrix) and Change schedule to `web/src/settings_history_imports.ts` and `web/templates/settings/history_imports_admin.hbs`. Support the deep link `#organization/import-history/<id>`, opening the import detail, in the settings hash routing in `web/src/hashchange.ts`/`web/src/admin.ts`. Extend `web/tests/settings_history_imports.test.cjs`.
- [X] T069 [US3] Visually check the submit, approval, decline, cancel and schedule states in `web/templates/settings/history_imports_admin.hbs` with the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`) (both themes, narrow width, owner vs non-owner view).

**Checkpoint**: MVP complete (US1 + US2 + US3). The full flow works: create → preview → exclude → submit → approve → scheduled run.

---

## Phase 6: User Story 4 - People and roles carry over safely (Priority: P2)

**Goal**: Matched accounts can only have their role raised (never to owner) and are otherwise untouched. New accounts get source profile data, and are deactivated when the source says so.

**Independent Test**: Run the fixture with a case-different email, a deactivated-Zulip match, a source-deleted active match, an unmatched person, a no-email person and every source role. Check name, avatar, activation and role against spec US4 scenarios 1–8.

### Tests for User Story 4

- [X] T070 [P] [US4] Write people and role security tests in `zerver/tests/test_history_import_run.py` for spec US4 scenarios 1–8 and the matching SC-008 rows in quickstart.md:
  - a case-different email maps to the existing account, with name, avatar, time zone and settings unchanged;
  - a new account has no usable password and no emails;
  - a deactivated Zulip user stays deactivated, and messages are attributed to them;
  - a source-deleted active owner stays active;
  - a source-deactivated unmatched person is created deactivated;
  - an Administrator mapped to Member stays Administrator;
  - a Member mapped to `team_admin` becomes Moderator;
  - a Slack Primary Owner becomes Administrator, and no `ROLE_REALM_OWNER` is assigned;
  - a no-email person gets a new deactivated account;
  - two case-different source emails map to one account;
  - `USER_CREATED`/`USER_ROLE_CHANGED` audit entries carry `history_import_id`.

### Implementation for User Story 4

- [X] T071 [US4] Add an optional `extra_audit_data` parameter to `do_change_user_role` in `zerver/actions/users.py`, merged into the `USER_ROLE_CHANGED` `extra_data`, as a separate no-op prep commit, with a test in `zerver/tests/test_users.py`.
- [X] T072 [US4] Add the **role changes** step to `zerver/lib/history_import/merge.py`, run after the users step and before channels (research R8 order). For each `MATCHED` mapping with a planned raise, call `do_change_user_role(user, role_after, acting_user=None, extra_audit_data={"history_import_id": id})` and record data-model.md `HistoryImportUser.role_before` and `HistoryImportUser.role_after` in the same transaction. Before writing, assert that the resulting role is never `ROLE_REALM_OWNER`. Never call `do_deactivate_user` or `do_reactivate_user`.
- [X] T073 [US4] Download avatars for `CREATED` accounts through `HistoryImportSession` (with `credentials_for_url`) and store them with the existing avatar upload helpers, in the users step of `zerver/lib/history_import/merge.py`. A failed avatar download leaves the default avatar and doesn't fail the run.

**Checkpoint**: People and role invariants hold, and are covered by the security tests.

---

## Phase 7: User Story 5 - Channel access is kept, and private conversations stay private (Priority: P2)

**Goal**: Current members keep access. Guests are subscribed only where the organization's rules allow. Former members aren't subscribed. Merging can never expose private history or add people to a private channel the creator couldn't administer, even if the realm changed after the preview.

**Independent Test**: Run the fixture with public→public `design`, private→public `legal`, `hr` vs a private `#hr` the creator can't administer, a former member and a guest. Check where each history went and who was subscribed (spec US5 scenarios 1–5).

### Tests for User Story 5

- [X] T074 [P] [US5] Write channel privacy tests in `zerver/tests/test_history_import_run.py`:
  - current members A and B are subscribed and former member C isn't;
  - private `legal` creates private `legal (imported)` and `#legal` is unchanged;
  - `hr` creates a new channel and nobody is added to `#hr`;
  - the merged channel's privacy, history visibility, permissions, folder and description are unchanged;
  - names that differ only in case are treated as the same channel;
  - a guest in a merged channel the creator can't subscribe them to isn't subscribed and is listed in `guests_not_subscribed`;
  - a merge target archived, or made private, between preview and run switches to "create" and is recorded in `summary.merge_plan_changes`.
- [X] T075 [P] [US5] Add assertions to `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` that `zerver_subscription` lists only current members of each source channel (research R11).

### Implementation for User Story 5

- [X] T076 [US5] Add guest filtering to `plan_channel_mappings` in `zerver/lib/history_import/channels.py`, by evaluating each would-be subscriber with `filter_stream_authorization_for_adding_subscribers` as the creator. It fills `guests_not_subscribed` and leaves those users out of `new_subscriber_count`. Make the subscriptions step in `zerver/lib/history_import/merge.py` use the filtered member list (FR-024, edge case "matched person who is a guest").
- [X] T077 [US5] Re-run `plan_channel_mappings` at run start in `zerver/lib/history_import/run.py`, before the channels step. Compare it with the stored preview, and record each changed channel in data-model.md `HistoryImport.summary` (`merge_plan_changes`). The run uses the new plan, which can only switch "merge" to "create", so `HistoryImportChannel.action` is never weaker than what was previewed.
- [X] T078 [US5] Show `not_merged_reason`, in readable text, and `guests_not_subscribed`, as a list of names, in `web/templates/settings/history_import_preview.hbs`, and include them in the approval DM template in `zerver/lib/history_import/notifications.py`. Extend `web/tests/settings_history_imports.test.cjs`.

**Checkpoint**: Privacy invariants hold, and are covered by the security tests.

---

## Phase 8: User Story 6 - Files keep working after the source workspace is shut down (Priority: P2)

**Goal**: Attached files on any reachable host become Zulip uploads owned by the sender. Credentials go only to vendor hosts. Blocked or failing files keep their original link and are listed in the summary.

**Independent Test**: Run the fixture with files on the vendor host, a public customer host, an erroring host and a private-network host. Check which became uploads, which kept their links, the recorded failures, and the request headers (spec US6 scenarios 1–5).

### Tests for User Story 6

- [X] T079 [P] [US6] Write file tests in `zerver/tests/test_history_import_run.py`:
  - a Slack vendor-host file becomes an upload owned by the sender and was fetched with the bot token;
  - a customer-domain file becomes an upload with no `Authorization` header;
  - an erroring host is retried, the message keeps its original link, and a failure (`http_503_after_retries`) is recorded;
  - a private-network or metadata address (mocked `ProxyError`, standing in for Smokescreen refusing) gets `blocked_by_outgoing_proxy` and the run still completes;
  - an allowlisted private host, simulated by the proxy mock allowing it, is downloaded.

  Write `file_failures` endpoint tests (pagination, permissions) in `zerver/tests/test_history_import_api.py`.

### Implementation for User Story 6

- [X] T080 [US6] Add the `downloading_files` phase to `zerver/lib/history_import/run.py`, between `converting` and `writing`. It downloads every file the converter output references through the converters' parallel downloader, with `HistoryImportSession` and the `credentials_for_url` callback, and keeps the outcome per file (downloaded path, or failure reason), counted in `HistoryImport.progress` (`files_done`/`files_total`).
- [X] T081 [US6] Add attachment handling to the messages step in `zerver/lib/history_import/merge.py` (FR-031, research R8):
  - before each batch transaction, write downloaded files to storage under a path built from the import ID and source key, so a retry overwrites the same file;
  - in the batch transaction, create `Attachment` rows owned by the sender, linked to their messages, and rewrite links with `fix_upload_links`;
  - leave original URLs in place for failed files and write `HistoryImportFileFailure` rows (data-model.md `HistoryImportFileFailure.url`, `HistoryImportFileFailure.reason`, `HistoryImportFileFailure.message`).
- [X] T082 [US6] Add `GET /realm/history_imports/{history_import_id}/file_failures` (`anchor`/`num` pagination, default 1000, returns `found_newest`) to `zerver/views/history_imports.py` and `zproject/urls.py`. Document it in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-history-import.md`.

**Checkpoint**: Files are imported safely, and failures are traceable.

---

## Phase 9: User Story 7 - Keep a pending import valid until it runs (Priority: P3)

**Goal**: **Update link** replaces an expiring link. A link to the same archive keeps the preview, approval and schedule. A different archive resets approval. Changes are refused once the run starts.

**Independent Test**: Approve an import, update to a different URL serving the same zip (approval kept), then to a different zip (back to `previewing`, approval cleared, owners notified). Check that updates are refused in `queued`, `running` and final statuses (spec US7 scenarios 1, 2 and 4; scenario 3 is tested in T059).

### Tests for User Story 7

- [X] T083 [P] [US7] Write Update link tests in `zerver/tests/test_history_import_api.py`:
  - same archive at a new URL → `archive_unchanged: true`, status, approval and schedule kept;
  - different archive → `archive_unchanged: false`, `previewing`, approval and submission cleared, exclusions pruned to keys still present, DMs to the creator and owners;
  - an owner-submitted import needs submission again;
  - refused in `queued`/`running`/final statuses;
  - `HISTORY_IMPORT_LINK_UPDATED` written with `archive_unchanged`.

  Write tests for re-uploading in an allowed status in `zerver/tests/test_tusd.py`. Write a test in `zerver/tests/test_history_import_run.py` that an expired link at run start fails before writing, with a reason that mentions **Update link**.

### Implementation for User Story 7

- [X] T084 [US7] Implement `do_update_history_import_archive(history_import, acting_user, archive_url=None, upload_path_id=None)` in `zerver/actions/history_imports.py`. It validates the link (data-model.md `HistoryImport.archive_url`), is allowed in the statuses that data-model.md "What can be changed in each status" lists for Update link, and fingerprints the new archive through `RangeRequestFile`.
  - If the fingerprint equals data-model.md `HistoryImport.archive_fingerprint`: store the new location and keep everything else.
  - Otherwise: move to `previewing`; clear `HistoryImport.approved_by`, `HistoryImport.approved_at`, `HistoryImport.submitted_at` and `HistoryImport.submitted_by_owner`; prune `HistoryImport.excluded_source_channel_ids` to keys still present after the new preview; enqueue `history_import_preview`; send the "Approval was reset" DM, whose template goes in `zerver/lib/history_import/notifications.py`, to the creator and owners.

  In both cases, write `HISTORY_IMPORT_LINK_UPDATED` with `archive_unchanged` and send the `update` event (FR-016, research R4, R16).
- [X] T085 [US7] Add the `archive_url` parameter of PATCH, with `archive_unchanged` in the response, to `zerver/views/history_imports.py`, and document it in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-history-import.md`.
- [X] T086 [US7] Allow tus re-upload in `zerver/views/tusd.py` in the statuses where data-model.md allows Update link. The pre-finish hook calls `do_update_history_import_archive(upload_path_id=…)` instead of starting a fresh preview when a fingerprint already exists.
- [X] T087 [US7] In the `downloading_archive` phase of `zerver/lib/history_import/run.py`, map HTTP 403/404/410 and signature-expiry responses to a `failed` status with an `archive_link_expired` reason that says to use **Update link**, before anything is written (spec edge case "Archive link fails").
- [X] T088 [US7] Add an **Update link** dialog (and re-upload for upload-mode imports) to `web/src/settings_history_imports.ts` and `web/templates/settings/history_imports_admin.hbs`. It shows whether approval was kept or reset. Extend `web/tests/settings_history_imports.test.cjs`, and check it visually with the `visual-test` skill.

**Checkpoint**: Pending imports can be kept valid without weakening approval.

---

## Phase 10: User Story 8 - Follow progress and get a completion summary (Priority: P3)

**Goal**: The import page shows the phase and counts during a run. At the end, the creator and owners each get one DM with the summary, or with the failure reason.

**Independent Test**: Run an import, watch `progress` events update the page by phase, and compare the completion DM's numbers with the realm data and `HistoryImport.summary` (spec US8 scenarios 1–3).

### Tests for User Story 8

- [X] T089 [P] [US8] Write progress and summary tests in `zerver/tests/test_history_import_run.py`:
  - phases appear in order with counts;
  - `update` events for progress are at most one per 10 seconds per import (mock time);
  - summary counts equal the mapping-table counts;
  - exactly one completion DM per recipient, deduplicated when the creator is an owner, with failed-file URLs capped at 20 and a link to the full list;
  - a failed run sends the failure-reason DM and has status `failed`;
  - `HISTORY_IMPORT_COMPLETED` carries summary counts.

### Implementation for User Story 8

- [X] T090 [US8] Add `report_progress(history_import, phase, counts)` to `zerver/lib/history_import/run.py`. It writes data-model.md `HistoryImport.progress` and `HistoryImport.last_progress_at`, and sends a throttled `update` event (at most once every 10 s per import). Call it from every phase, including `bytes_downloaded`/`bytes_total` during the archive download.
- [X] T091 [US8] Build data-model.md `HistoryImport.summary` (`channels_created`, `channels_merged`, `accounts_created`, `accounts_matched`, `roles_raised`, `messages_imported`, `files_imported`, `files_failed_count`, plus the `merge_plan_changes` from T077) from the mapping tables at the end of `writing`, in `zerver/lib/history_import/run.py`. Pass the summary counts to the `HISTORY_IMPORT_COMPLETED` audit entry through `do_set_history_import_status` in `zerver/actions/history_imports.py`.
- [X] T092 [US8] Add the Completed DM template (FR-035) to `zerver/lib/history_import/notifications.py`, sent to the creator and all owners, and make sure the Failed DM gives the reason. Send both from `run_history_import` in `zerver/lib/history_import/run.py`.
- [X] T093 [US8] Show the current phase with counts, or a progress bar where a total is known, the summary, and the paginated list of failed files (through `file_failures`) in `web/src/settings_history_imports.ts` and `web/templates/settings/history_imports_admin.hbs`, updated live from `history_import` `update` events. Extend `web/tests/settings_history_imports.test.cjs`, and check the running, completed and failed states visually with the `visual-test` skill.

**Checkpoint**: All user stories work on their own.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, performance validation, coverage and review

- [X] T094 [P] Write `starlight_help/src/content/docs/import-history-into-existing-organization.mdx`, following `docs/documentation/helpcenter.md` in full. Update `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx` and `import-from-microsoft-teams.mdx` to link to it instead of telling people to email support. Add **Who can import history** to the roles and permissions pages under `starlight_help/src/content/docs/` (research R23).
- [X] T095 [P] Document `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_MAX_CONCURRENT_RUNS`, the outgoing proxy requirement, `[http_proxy] allow_addresses`/`allow_ranges` for private file hosts, the new secret, and the new process and log in `docs/production/` (settings and deployment pages). Add an upgrade note on the proxy requirement in `docs/overview/changelog.md`'s upcoming-release section (contracts/operator-settings.md).
- [X] T096 Review `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-history-import.md` together: every endpoint, event and parameter has `**Changes**: New in Zulip 13.0 (feature level ZF-…)`, per `.claude/rules/api-changelog.md`. Run `./tools/test-backend zerver.tests.test_openapi`.
- [X] T097 [P] Add the development-only synthetic export generator `zerver/tests/fixtures/history_import/generate_large_export.py`. Run the performance checks in quickstart.md §4 (preview of a link to a 100 GB sparse zip in under 10 minutes with bounded `bytes_fetched`; 1 M messages in under 4 hours) and record the results in the PR description.
- [X] T098 Run `./tools/test-backend --coverage` on all modules in quickstart.md §1, and close the gaps in `zerver/lib/history_import/`, `zerver/actions/history_imports.py`, `zerver/views/history_imports.py`, `zerver/worker/history_imports.py` and `zerver/management/commands/deliver_scheduled_history_imports.py`, using the `fix-backend-coverage` skill.
- [X] T099 Run `./tools/lint` and `./tools/test-js-with-node`, plus every test command in quickstart.md §1, and fix failures in the files that each failure points to.
- [X] T100 Walk through quickstart.md §2 steps 1–9 in `./tools/run-dev`, and quickstart.md §3 UI checks with the `visual-test` skill, recording anything that doesn't match `specs/001-history-import/quickstart.md`.
- [X] T101 Run the `/self-review` skill (`.claude/skills/self-review/SKILL.md`) and a security review of the flagged items (plan.md Constitution Check G3, G4, G9, G11). List R1 (the narrowed FR-027 ordering) and R5 (proxy required in production) for stakeholder confirmation in the PR description, per `specs/001-history-import/research.md`.

---

## Decisions made during implementation

Nobody was available to answer questions, so these were decided while implementing. Where the code differs from a design document, the code's behavior is listed here and documented in `zerver/openapi/zulip.yaml`.

1. **Audit log codes** are `HISTORY_IMPORT_CREATED` (1101) through `HISTORY_IMPORT_SCHEDULE_CHANGED` (1110), not 1001–1010 (T013). The 1000 block belongs to invitation events (`INVITATION_REVOKED = 1001`), so history imports get their own block.
2. **API version**: every new endpoint, event and field says "New in Zulip 14.0 (feature level ZF-a1b2c3)", since `main` is 14.0-dev. The changelog entry is `api_docs/unmerged.d/ZF-a1b2c3.md`.
3. **No HEAD request** when validating an archive link (T020). `validate_archive_link` sends a one-byte ranged GET, because pre-signed object storage links are usually signed for GET only.
4. **Upload-mode previews** copy the uploaded archive to a temporary file (`open_archive`), which works the same for local and S3 storage. Uploads are bounded by `MAX_WEB_DATA_IMPORT_SIZE_MB`. Link-mode previews use `RangeRequestFile`.
5. **Mattermost exports must contain exactly one team**, in both the preview reader and `run_converter`, because the converter writes one realm per team.
6. **Source keys**: a person's key is the converter's `source_key`. A Teams channel's key is the team ID, because the Teams converter makes one channel per team. Converted message keys are `converted:{id}` (`source_message_key`), so a resumed run skips messages it already wrote.
7. **`history_imports` in `/register`** is present whenever the feature is enabled and `history_import` is requested. It is an empty list for users who can't view imports, so clients don't need a presence check. It is recomputed on role changes.
8. **`update` events** carry the current value of every field that can change (including `archive_kind`), not only the changed ones. **`failure_reason`** is a machine code, optionally followed by `": "` and details that are safe to show (`invalid_export: …`).
9. **Slack token errors** from `check_slack_token_access` (missing scopes, invalid token) are passed through to the create endpoint's error message.
10. **The approval-reset DM** is sent only when an import that had been submitted or approved goes back to `previewing` because its archive changed.
11. **`realm_history_import_max_upload_size_mb`** is sent in `/register` (from `MAX_WEB_DATA_IMPORT_SIZE_MB`: `0` means uploads are disabled, `null` means no limit), so the web app can choose between upload and link.
12. **No separate `downloading_files` phase** (T080). Files are downloaded inside the converters' own parallel downloader during `converting`, through `HistoryImportSession` and `credentials_for_url`. Failures are recorded in `uploads/download_failures.json` (Slack and Teams) and become `HistoryImportFileFailure` rows during `writing`. Progress phases are `downloading_archive`, `converting` and `writing`; the `writing` counts are `messages_written`, `messages_total` and `files_done`, and previews report `bytes_fetched`.
13. **The scheduler process** (`deliver_scheduled_history_imports`) keeps looping when `HISTORY_IMPORT_ENABLED` is off and does nothing, because supervisor would otherwise keep restarting it. Imports that were pending when the feature was turned off fail with the `history_import_disabled` reason if they reach the worker.
14. **All direct messages**, including 1:1 conversations, are written through `get_or_create_direct_message_group`, matching how the importers now store DMs.
15. **`file_failures` pagination** uses the last failure's `id` as `anchor`, and each item includes its `id`.
16. **Role raises** use `do_change_user_role(..., notify=True)` with `extra_audit_data={"history_import_id": …}`, so clients and the user are updated as for any role change.
17. **Custom emoji name clashes** keep the realm's existing emoji, and reactions with that name use it. An emoji whose image is missing or broken is skipped and logged.
18. **`approved_by` when an owner submits** is the submitting owner, not the creator (data-model.md `HistoryImport.approved_by`). Owners can submit another manager's import, and the audit trail should name the owner who approved it.
19. **The summary** is filled in completely only when the import completes. During the run it holds only `merge_plan_changes`, and a failed run keeps that partial summary.
20. **Test fixtures (T005)**: Mattermost has a new archive fixture, `zerver/tests/fixtures/mattermost_fixtures/history_import/`, that exercises the whole pipeline. Slack and Teams reuse the existing importer fixtures for the preview readers and converter changes. Their write-side cases (files, failed downloads, emoji, reactions, avatars, guests) are covered by a hand-built converted export in `ConvertedHistoryImportRunTest`, which avoids recording Slack and Graph API traffic.
21. **The placeholders** `https://` and `xoxb-…` were dropped from the archive-link and Slack token fields, because the template linter requires translatable placeholders and the field hints already say the same.
22. **The synthetic export generator (T097)** is `tools/generate-history-import-export`, not `zerver/tests/fixtures/history_import/generate_large_export.py`. Development scripts live in `tools/`, and the linters reject Python files under the fixtures directory, which holds only data.

## Verification results

- **Backend tests**: all `zerver.tests.test_history_import_*` modules, plus `test_events`, `test_openapi`, `test_realm`, `test_home`, `test_tusd`, `test_users`, `test_signup`, `test_subs`, `test_realm_emoji`, `test_import_export`, the three importer test modules, `test_checks`, `test_docs`, `test_migrations`, `test_audit_log`, `test_queue_worker` and `test_management_commands`: 1,177 tests, all passing.
- **Coverage (T098)**: 100% for `zerver/lib/history_import/`, `zerver/actions/history_imports.py`, `zerver/views/history_imports.py`, `zerver/worker/history_imports.py` and the history import parts of `zerver/views/tusd.py`. Node tests pass with the enforced 100% coverage.
- **Migrations** 0819–0822 applied to the development database, and every existing realm's **Who can import history** defaulted to Administrators.
- **Performance (T097, quickstart.md §4)**, from `tools/generate-history-import-export` on the development machine:
  - Preview of a link to a 100 GB sparse archive (1,000 messages plus a 100 GB stored entry): fingerprint and metadata read in 0.01 s, 290 KB fetched in 2 range requests.
  - Full run of 50,000 messages into the development realm: 6 s converting and 193 s writing (about 260 messages per second in 1,000-message batches), which extrapolates to about 65 minutes for 1 million messages, within the 4-hour target.
- **Walkthrough (T100)**: quickstart.md §2 was exercised as follows:
  - Steps 1–9 are automated in the test modules above.
  - Steps 5–6 also ran for real against the development database, through `run_history_import`.
  - §3 used the `visual-test` Puppeteer harness against a test server with seeded imports in every status. It covered light and dark themes, a 480 px width, and long channel names and URLs. The harness found six UI problems, which were fixed.
  - Not run interactively in `./tools/run-dev`: creating an import from a real https link, and live event updates. A link-mode import needs a local https range server.
- **Self-review (T101)**: the items for stakeholders are R1 (the narrowed FR-027 ordering: imported messages appear after a merged conversation's existing messages) and R5 (production requires the outgoing proxy). Security-relevant code to review: `credentials.py` (SecretBox), `outgoing.py` (credentials only to vendor hosts, https re-checked on every redirect), `permissions.py`, `people.py` and `roles.py` (never owner, never activation changes), and `channels.py` (privacy-safe merging, guest filtering).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** Within it: T006–T009 (converter prep) are independent of T010–T016 (models). T017–T021 need T001–T004. T022 needs T010. T025–T026 need T024. T027 needs T013–T015. T029–T030 need T022 and T027.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational. T053 needs T033/T035 (they enqueue the preview event). T055 needs T040.
- **US3 (Phase 5)**: Depends on Foundational and US2 (submit needs `preview_ready`). T067 needs T042.
- **US4 (Phase 6)**: Depends on US1 (T037 users step).
- **US5 (Phase 7)**: Depends on US1 (T038). T078 needs T056 and T061.
- **US6 (Phase 8)**: Depends on US1 (T040, T042).
- **US7 (Phase 9)**: Depends on US2 (fingerprint and preview) and US3 (approval state).
- **US8 (Phase 10)**: Depends on US1. T091 uses T077 (US5) if present, and otherwise leaves `merge_plan_changes` empty.
- **Polish (Phase 11)**: Depends on all stories in scope.

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 ─┬─▶ US4
                       │        ├─▶ US5
                       │        ├─▶ US6
                       │        └─▶ US8
                       └─▶ US2 ─▶ US3 ─▶ US7
                 (MVP = US1 + US2 + US3)
```

### Within Each User Story

- Test tasks are written first and committed **with** the implementation they cover (Zulip commit discipline).
- Actions before views. Views include their OpenAPI docs in the same commit, because `test_openapi` enforces it.
- Backend before web UI. Each UI task is followed by a visual check.
- `merge.py` steps follow the research R8 write order: users → roles → channels → subscriptions → DM groups → emoji → messages (with reactions and attachments).

### Parallel Opportunities

- Setup: T002, T004 and T005 in parallel. T001 and T003 can run in parallel with them, but T003 edits `zproject/computed_settings.py` after T002.
- Foundational: the converter prep chain (T006→T007→T008→T009) can run alongside the models chain (T010→T011, T013→T014→T015→T016) and the security primitives (T017, T018, T020, T021 are separate files). T012 (web widget) and T023 (roles) run in parallel with everything after T010.
- Within stories, the test tasks marked [P] can be drafted in parallel, and web tasks marked [P] (T046, T056) can proceed alongside backend tasks.
- After US1, US4, US5, US6 and US8 can run in parallel with each other. They all touch `merge.py`/`run.py`, so coordinate by step or function, or work through them one after another.

---

## Parallel Example: User Story 1

```bash
# Draft the tests together:
Task: "T031 [US1] end-to-end run tests in zerver/tests/test_history_import_run.py"
Task: "T032 [US1] create-endpoint and tusd tests in zerver/tests/test_history_import_api.py and zerver/tests/test_tusd.py"

# Independent files that can proceed together once Foundational is done:
Task: "T044 [US1] puppet queue and supervisor worker count"
Task: "T046 [US1] Import history settings section in web/src/settings_history_imports.ts"
Task: "T036 [US1] run_converter in zerver/lib/history_import/sources.py"
```

## Parallel Example: Foundational security primitives

```bash
Task: "T017 credentials.py (SecretBox)"
Task: "T018 outgoing.py (HistoryImportSession, credentials_for_url)"
Task: "T020 remote_archive.py (RangeRequestFile)"
Task: "T021 fingerprint.py"
```

---

## Implementation Strategy

### MVP First (User Stories 1–3, all P1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL: blocks all stories)
3. Complete Phase 3: US1 (run pipeline, create, upload)
4. Complete Phase 4: US2 (preview, exclusions)
5. Complete Phase 5: US3 (submission, approval, scheduler, run-start checks)
6. **STOP and VALIDATE**: quickstart.md §2 steps 1–6, plus the SC-008 tests that exist so far
7. Only after this point may `HISTORY_IMPORT_ENABLED` be turned on for design partners (`HISTORY_IMPORT_ENABLED_REALM_IDS`)

### Incremental Delivery

1. Setup + Foundational → foundation ready (plan.md PR A and PR B)
2. US1 + US2 + US3 → MVP (plan.md PR C, D and E, plus the PR F UI pieces)
3. US4 + US5 → people and privacy hardening with the full SC-008 security tests (required before general availability)
4. US6 → files
5. US7 → Update link
6. US8 → progress and summary
7. Polish → help center, production docs, performance, coverage, self-review

### Parallel Team Strategy

1. The team completes Setup + Foundational together (converter prep, models and security primitives in parallel).
2. Then:
   - Developer A: US1 (run pipeline)
   - Developer B: US2 then US3 (preview, approval, scheduler)
   - Developer C: web UI tasks across stories
3. After US1: split US4, US5, US6 and US8, coordinating edits to `merge.py`/`run.py` by step.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- The [Story] label maps each task to a user story in spec.md, for traceability
- Each commit must pass `./tools/lint` and the relevant tests (`AGENTS.md`). Never add something in one commit only to fix it in a later one
- Database migrations (T010, T015) and the security-sensitive work (T017–T019, T022, T025, T026, T067, T072) are "pause and discuss" items under `AGENTS.md`. Raise them for review
- Use the `/commit-message` skill for every commit and the `/pr-description` skill for PRs, with titles prefixed `[ai]`
