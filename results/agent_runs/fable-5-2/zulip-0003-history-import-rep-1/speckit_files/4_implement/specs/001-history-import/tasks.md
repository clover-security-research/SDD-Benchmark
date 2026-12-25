---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first
development, but plan.md's Constitution Check takes its gates from `AGENTS.md`,
which requires server changes to come with tests in the same commit and
complete coverage (research R21). Each test task therefore sits beside the
code it covers; tests are not written ahead of the implementation.

**Organization**: Tasks are grouped by user story. The stories of this feature
form a pipeline (set up → approve → write → report), so most stories build on
earlier ones; the real dependencies are stated under
[Dependencies & Execution Order](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions
- **(commit N)** at the end of a task names the step of plan.md's
  "Commit sequence" the work belongs to; see [Notes](#notes)

## Path Conventions

Paths are relative to the repository root and follow plan.md's "Project
Structure": server code under `zerver/` and `zproject/`, the web app under
`web/`, help center under `starlight_help/`, operator documentation under
`docs/production/`. Design documents are referred to by file name
(`data-model.md`, `research.md`, `contracts/rest-api.md`, …) and live in
`specs/001-history-import/`. `R1`…`R21` are decisions in `research.md`;
`FR-…` and `SC-…` are items in `spec.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings, the new secret, the log file, and the two
refactors that later work builds on. Nothing here changes behavior.

- [X] T001 Add the server settings listed in data-model.md "Server settings (not database)" with their defaults to `zproject/default_settings.py`, document them as commented entries in `zproject/prod_settings_template.py`, and set `HISTORY_IMPORT_ENABLED = True` in `zproject/dev_settings.py` next to `MAX_WEB_DATA_IMPORT_SIZE_MB` (commit 3)
- [X] T002 [P] Generate the `history_import_secrets_key` secret in `scripts/setup/generate_secrets.py` so that it is created on install and on upgrade (R12) (commit 3)
- [X] T003 [P] Add the `zulip.history_import` logger writing to `history_import.log` in `zproject/computed_settings.py`, following the existing `*_LOG_PATH` entries, and add the file to `puppet/zulip/templates/logrotate/zulip.template.erb` (R20) (commit 3)
- [X] T004 Extract the helpers the new loader will reuse (`allocate_ids`, upload storage through `UploadDestination`, message rendering fix-ups) into separately callable functions in `zerver/lib/import_realm.py` with no behavior change, as a move-only commit; `./tools/test-backend zerver.tests.test_import_export` must pass unchanged (R4) (commit 1)
- [X] T005 [P] Let the converters' download and API helpers take an injected fetcher, defaulting to today's behavior, in `zerver/data_import/import_util.py`, `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py`, including a mode in which file references are recorded instead of downloaded during conversion (R10, R18); the existing importer tests in `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` must pass unchanged (commit 1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The permission setting's server side, the models, and the single
enforcement points from plan.md "Where each security rule is enforced". Every
story calls into these, and no endpoint may exist before they do.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Add the field defined as `Realm.can_import_history_group` in data-model.md to `zerver/models/realms.py`, declared in `Realm.REALM_PERMISSION_GROUP_SETTINGS`, with the three migrations data-model.md describes (add nullable, backfill, non-null) in `zerver/migrations/`; find every touch point by following an earlier realm group setting with `git log -S can_manage_billing_group`; verify with `./tools/test-migrations` (commit 2)
- [X] T007 Expose `can_import_history_group` per contracts/rest-api.md "Changes to existing endpoints": owner-only in `update_realm` in `zerver/views/realm.py`, the change path in `zerver/actions/realm_settings.py`, `realm_can_import_history_group` in the register response in `zerver/lib/events.py`, documentation in `zerver/openapi/zulip.yaml` with a changelog entry created by `tools/create-api-changelog` following `.claude/rules/api-changelog.md`, and tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` (owner can change it, administrator cannot, `role:everyone` and `role:internet` are rejected) (FR-002, R13) (commit 2)
- [X] T008 Create `zerver/models/history_imports.py` with the `HistoryImport` and `HistoryImportObject` models, their constraints and indexes, exported from `zerver/models/__init__.py`, with one migration in `zerver/migrations/` and the new tables classified in `zerver/lib/export.py` so that realm export's table checks pass. Field types, nullability, deletion behavior and choices are the canonical definitions in data-model.md for: `HistoryImport.id`, `HistoryImport.realm`, `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.creator`, `HistoryImport.approver`, `HistoryImport.archive_kind`, `HistoryImport.archive_upload_path_id`, `HistoryImport.archive_link_host`, `HistoryImport.encrypted_archive_link`, `HistoryImport.encrypted_credentials`, `HistoryImport.excluded_source_channel_ids`, `HistoryImport.start_when_approved`, `HistoryImport.scheduled_start`, `HistoryImport.plan`, `HistoryImport.approved_effects_digest`, `HistoryImport.sensitive_decisions`, `HistoryImport.phase`, `HistoryImport.progress`, `HistoryImport.summary`, `HistoryImport.failure_code`, `HistoryImport.failure_phase`, `HistoryImport.date_created`, `HistoryImport.date_submitted`, `HistoryImport.date_approved`, `HistoryImport.date_started`, `HistoryImport.date_finished`, `HistoryImport.last_progress`, `HistoryImportObject.history_import`, `HistoryImportObject.object_type`, `HistoryImportObject.object_id` and `HistoryImportObject.source_key`; the status values are those of data-model.md "Status state machine" (commit 3)
- [X] T009 [P] Add the `AuditLogEventType` values listed in data-model.md "`RealmAuditLog` (new event types only)" to `zerver/models/realm_audit_logs.py` (FR-056, R20) (commit 3)
- [X] T010 Implement Fernet encryption and decryption of credentials and archive links, keyed from `history_import_secrets_key`, in `zerver/lib/history_import/secrets.py`, producing the values stored in data-model.md `HistoryImport.encrypted_credentials` and `HistoryImport.encrypted_archive_link`; tests start `zerver/tests/test_history_import_api.py` (round trip, wrong key fails, ciphertext does not contain the plaintext) (FR-011, R12) (commit 3)
- [X] T011 Implement `zerver/lib/history_import/outbound.py`, the only place this feature makes HTTP requests, with the six behaviors of research R10 (proxy through `OutgoingSession` with refusal when a production server has no outgoing proxy, `https` and this-server checks, manual redirects re-checked per hop, per-hop credential table including `HISTORY_IMPORT_EXTRA_CREDENTIAL_HOSTS`, time, size and retry limits with streaming to disk, coarse outcomes and host-and-status-only logging), and cover it in new `zerver/tests/test_history_import_outbound.py` using `responses`, asserting destination host, presence or absence of credential headers, and behavior across redirects (FR-012 to FR-015, SC-008) (commit 4)
- [X] T012 Implement `zerver/lib/history_import/archive.py`: validation before extraction and streamed, counted extraction into `IMPORT_TMPFILE_DIRECTORY` per research R11; a range-backed seekable reader over `outbound.py` for reading a linked archive's table of contents and chosen entries per R9, failing with `link_no_range_support` when ranges are not honoured; zip input for Microsoft Teams; size and free-space checks against `HISTORY_IMPORT_MAX_ARCHIVE_SIZE_GB`. Add the hostile archives of quickstart.md scenario 7 under `zerver/tests/fixtures/history_import_fixtures/` and cover the module in new `zerver/tests/test_history_import_archive.py` (FR-009, FR-049) (commit 4)
- [X] T013 Implement the availability helper (R14: `HISTORY_IMPORT_ENABLED` or the realm's subdomain in `HISTORY_IMPORT_BETA_REALMS`), `access_history_import_manager` and `access_history_import_for_action` (R13: the FR-005 table, lookup scoped to the caller's realm, one "Invalid history import ID" error for missing, other-realm and not-visible imports, guests and bots always refused) in `zerver/lib/history_import/access.py`; send `realm_history_import_enabled` in the register response in `zerver/lib/events.py` and document it in `zerver/openapi/zulip.yaml`; test the full permission table in `zerver/tests/test_history_import_api.py` (FR-003 to FR-006) (commit 6)
- [X] T014 Implement the single transition function in `zerver/actions/history_import.py`: it takes a row lock, checks the caller and current status against the transition table in data-model.md "Status state machine", writes the audit log row for the transition with the `extra_data` rules of data-model.md, and on entering a final state clears data-model.md `HistoryImport.encrypted_credentials`, `HistoryImport.encrypted_archive_link` and `HistoryImport.archive_upload_path_id` and deletes the uploaded archive in the same transaction; test valid and invalid transitions and the final-state cleanup in `zerver/tests/test_history_import_api.py` (FR-005, FR-011, FR-056, R2) (commit 6)
- [X] T015 Add the `history_import` event per contracts/events.md: register it in `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`, make it a no-op on register state in `zerver/lib/events.py`, add the send helper (recipients computed at send time; payload serialised as for a non-creator import manager, without the plan) to `zerver/actions/history_import.py`, document it in `zerver/openapi/zulip.yaml`, and cover it in `zerver/tests/test_events.py` (R19) (commit 6)
- [X] T016 [P] Implement the inert-text helper of research R16 and the shared function that sends a Notification Bot direct message in each recipient's language in `zerver/lib/history_import/notifications.py`, with tests in new `zerver/tests/test_history_import_notifications.py` showing that names such as `@**all**`, `[x](https://example.com)` and names containing backticks or newlines produce no mention, link or formatting (FR-055) (commit 8)

**Checkpoint**: Foundation ready. The realm setting exists and is owner-only,
the tables exist, and the enforcement points for access, state, outgoing
requests, archives and secrets are tested. No History Import endpoint exists
yet.

---

## Phase 3: User Story 1 - Set up an import and review its preview (Priority: P1) 🎯 MVP

**Goal**: An import manager creates an import from an upload or a link, gets a
truthful preview that itemises every access-affecting change, and can exclude
channels. Nothing in the organization changes.

**Independent Test**: quickstart.md scenario 1, and the link rows of scenario
6: with a sample export for each source, create an import, wait for the
preview, compare every number and list with the known contents of the export
and of the organization, and confirm no channel, account or message was
created.

### Implementation for User Story 1

- [X] T017 [US1] Define the source manifest types (people with source-provided email, name, source role, status and is-bot; channels with name, description, privacy and current members; direct-message participant sets; volume figures; workspace identifier) in `zerver/lib/history_import/manifest.py` (R7) (commit 5)
- [X] T018 [P] [US1] Add a manifest function for Slack that reads only the entries named in research R9 and never converts messages, in `zerver/data_import/slack.py`, tested with the existing fixtures in `zerver/tests/test_slack_importer.py` (commit 5)
- [X] T019 [P] [US1] Add a manifest function for Mattermost that streams the JSONL export entry line by line and never reads attachment entries (R9), in `zerver/data_import/mattermost.py`, tested in `zerver/tests/test_mattermost_importer.py` (commit 5)
- [X] T020 [P] [US1] Add a manifest function for Microsoft Teams that reads the user, team, channel and chat index files (R9), in `zerver/data_import/microsoft_teams.py`, tested in `zerver/tests/test_microsoft_teams_importer.py` (commit 5)
- [X] T021 [P] [US1] Implement the source role → Zulip role table of spec.md FR-030 once, independent of the converters' own mappings, with the role order from spec.md "Other assumptions", in `zerver/lib/history_import/roles.py`; test every row in new `zerver/tests/test_history_import_plan.py` (commit 5)
- [X] T022 [US1] Implement `build_import_plan(realm, manifest, exclusions)` for people in `zerver/lib/history_import/plan.py`: the matching, existing-account and new-account rules of data-model.md "Rules encoded by the plan builder" and research R17, producing the `people` part of the plan; tests in `zerver/tests/test_history_import_plan.py` cover case-insensitive `delivery_email` matching, bots, mirror dummies and system accounts never matching, people without a real email, reserved addresses, addresses the realm's restrictions reject, deactivated-in-source people, and ambiguous or duplicate emails as blocking issues (FR-028 to FR-032) (commit 5)
- [X] T023 [US1] Extend `build_import_plan` in `zerver/lib/history_import/plan.py` with the `channels`, `subscriptions` and `direct_message_conversations` parts per data-model.md "Plan" and its channel and subscription rules: the four collision classes of spec.md FR-036, archived channels ignored, adjusted names for invalid or case-colliding source names and for `create_separately`, exclusions, guests and private-channel members listed as not subscribed unless the merge is selected, deactivated accounts never subscribed, participant sets stored as salted hashes; tests in `zerver/tests/test_history_import_plan.py` use small archives added under `zerver/tests/fixtures/history_import_fixtures/` (FR-034 to FR-038) (commit 5)
- [X] T024 [US1] Extend `build_import_plan` in `zerver/lib/history_import/plan.py` with the `sensitive_changes`, `volume` and `checks` parts per data-model.md "Plan": stable keys for role elevations, elevated new accounts and overridable channel merges; estimated counts, date range and the number of existing conversations that will receive messages (R3); licence headroom through the helpers named in research R17; overlap with a completed import by archive fingerprint; tests in `zerver/tests/test_history_import_plan.py` (FR-017, FR-018, FR-033) (commit 5)
- [X] T025 [US1] Implement the canonical serialisation and effects digest of research R8 in `zerver/lib/history_import/plan.py`, covering exactly the parts data-model.md "Plan" marks as covered plus the selected keys; tests in `zerver/tests/test_history_import_plan.py` show the digest is stable under reordering and changes when any person mapping, role, status, channel outcome, subscription set, conversation set or selection changes, and does not change with volume (FR-026) (commit 5)
- [X] T026 [US1] Implement per-viewer serialisation of an import and its plan in `zerver/lib/history_import/plan.py`, following data-model.md "Serialisation by viewer" and the `history_import` and `plan` objects of contracts/rest-api.md (`can_select` computed for the caller; no emails of existing accounts; nothing about an existing private channel beyond "name is taken" unless the owner has content access; no direct-message participants); tests in `zerver/tests/test_history_import_plan.py` compare the output for creator, other import manager, owner with and without access to the private channel (FR-011, FR-019) (commit 5)
- [X] T027 [US1] Implement creation and exclusion editing in `zerver/actions/history_import.py`: validate inputs against data-model.md "Validation rules" for `HistoryImport.source`, `HistoryImport.archive_kind`, `HistoryImport.encrypted_archive_link` and `HistoryImport.excluded_source_channel_ids`; store credentials and link only through `secrets.py` and the host in `HistoryImport.archive_link_host`; enforce the limit of five non-final imports per organization from contracts/rest-api.md; rebuild the plan from the stored manifest when exclusions change (FR-007, FR-008, FR-020) (commit 6)
- [X] T028 [US1] Implement the preview job in `zerver/lib/history_import/run.py` and its event handler in `zerver/worker/deferred_work_high_latency.py`: re-check availability and the creator's permission, read the manifest through `archive.py` and `outbound.py` without storing a linked archive, call `build_import_plan`, store the result in data-model.md `HistoryImport.plan`, move the import to `PREVIEW_READY` or to `PREVIEW_FAILED` with one of the `failure_code` values of contracts/rest-api.md, and notify the creator through `notifications.py` per contracts/events.md; start new `zerver/tests/test_history_import_run.py` with tests that the job writes nothing to the organization and that link failures expose no remote content (FR-009, FR-016, User Story 1 scenarios 4, 6, 7) (commit 6)
- [X] T029 [US1] Add `GET /history_imports`, `POST /history_imports`, `GET /history_imports/{import_id}`, the `excluded_source_channel_ids` parameter of `PATCH /history_imports/{import_id}`, and `POST /history_imports/{import_id}/retry` for `preview_failed` to new `zerver/views/history_import.py` using `typed_endpoint`, registered with `rest_path` in `zproject/urls.py`, each calling `access.py` first and applying the seven rules of contracts/rest-api.md "Rules that apply to every endpoint"; test them in `zerver/tests/test_history_import_api.py`, including every refusal for members, guests, bots, other realms and a disabled server, and that no response contains credentials (FR-001, FR-004, FR-005) (commit 6)
- [X] T030 [US1] Document the endpoints of T029 and the `history_import` and `plan` objects in `zerver/openapi/zulip.yaml`, extend the changelog entry under `api_docs/unmerged.d/` following `.claude/rules/api-changelog.md`, and verify with `./tools/test-backend zerver.tests.test_openapi` and `./tools/test-api` (R19) (commit 6)
- [X] T031 [US1] Add the history-import branch to the tus hooks in `zerver/views/tusd.py` per contracts/rest-api.md "Archive upload (tus)" and research R15 (availability, caller permission, import in `setup` and updatable by the caller, size within `MAX_WEB_DATA_IMPORT_SIZE_MB`, deferred sizes rejected, storage path under `import/history/`, recorded in data-model.md `HistoryImport.archive_upload_path_id`, preview job queued on completion), with tests in `zerver/tests/test_tusd.py` (FR-008) (commit 6)
- [X] T032 [US1] Register the Import history settings section, shown only when `realm_history_import_enabled` is true and the user is an owner or in `realm_can_import_history_group` and is not a guest: add both fields to `web/src/state_data.ts`, and wire the section through `web/src/settings_sections.ts`, `web/src/admin.ts`, `web/src/settings_panel_menu.ts`, `web/src/hash_util.ts`, `web/templates/settings/admin_tab.hbs` and `web/templates/settings_overlay.hbs`, following how the Data exports section is registered (FR-001, FR-006) (commit 9)
- [X] T033 [US1] Create `web/src/settings_history_import.ts` and `web/templates/settings/history_import_admin.hbs` with a row partial: the list of imports with status, started by, approved by and scheduled time, a Start import button, and the detail route `#organization/history-import/<id>`, modelled on `web/src/settings_exports.ts` and `web/templates/settings/data_exports_admin.hbs` and reusing existing settings and banner styles (FR-001) (commit 9)
- [X] T034 [US1] Add the setup dialog to `web/src/settings_history_import.ts` with a template partial under `web/templates/settings/`: source choice, the credential fields that source needs, and the archive as a resumable upload or an `https` link, with server errors shown from their error codes (FR-007, FR-008) (commit 9)
- [X] T035 [US1] Add the preview view to `web/src/settings_history_import.ts` with a template partial under `web/templates/settings/`: channels to create, merge (source → existing) and create separately; people matched and new; the itemised sensitive changes with their default outcome; volume, date range, the count of existing conversations affected and blocking checks; per-channel exclusion that updates counts; and the choice between starting when approved and a scheduled time. Archive-derived names are rendered only through Handlebars' default escaping (FR-017, FR-018, FR-020, FR-024, FR-055) (commit 9)
- [X] T036 [US1] Handle the `history_import` event in `web/src/server_events_dispatch.js` by updating the list and any open detail view in `web/src/settings_history_import.ts`; add node tests in `web/tests/dispatch.test.cjs` and new `web/tests/settings_history_import.test.cjs`; run `./tools/test-js-with-node` (commit 9)
- [X] T037 [US1] Verify the list, setup dialog and preview with the visual-test skill (`.claude/skills/visual-test/SKILL.md`) against `.claude/rules/ui-testing.md` in light and dark themes, at narrow widths and with long archive-derived names, fixing what it finds in `web/templates/settings/history_import_admin.hbs` and its partials (commit 9)

**Checkpoint**: An import manager can create an import and read a preview for
all three sources; members, guests and bots cannot see anything; the
organization is unchanged.

---

## Phase 4: User Story 2 - Owners approve, schedule and control imports (Priority: P1)

**Goal**: Owners approve or decline with explicit decisions on sensitive
changes; approved imports start on schedule; what runs is what was approved.

**Independent Test**: quickstart.md scenarios 2 and 5: submit as a non-owner,
confirm every owner is messaged and that opening the link changes nothing,
approve as an owner, see the run start at the scheduled time; verify each
refusal (non-owner approval, changed archive, changed permissions).

### Implementation for User Story 2

- [X] T038 [US2] Implement submit, approve and decline in `zerver/actions/history_import.py` on top of the transition function: the client's digest must equal the current plan's digest; blocking checks and licence headroom refuse; an owner's submission approves; selections are accepted only from an owner, must exist in the plan, and a merge into a private channel additionally requires content access and permission to add subscribers through the existing helpers in `zerver/lib/streams.py`; approval records data-model.md `HistoryImport.approver`, `HistoryImport.approved_effects_digest`, `HistoryImport.sensitive_decisions` and `HistoryImport.date_approved`, freezes `HistoryImport.excluded_source_channel_ids`, and writes the selected keys to the audit log (FR-020 to FR-023, FR-033, FR-036) (commit 6)
- [X] T039 [US2] Implement cancel, schedule change and link update in `zerver/actions/history_import.py`: data-model.md `HistoryImport.scheduled_start` and `HistoryImport.start_when_approved` validation, link syntax as at creation, approval, preview and schedule kept on link update, each change audited without link query strings (FR-010, FR-024, FR-025) (commit 6)
- [X] T040 [US2] Add the `start_when_approved`, `scheduled_start` and `archive_link` parameters of `PATCH /history_imports/{import_id}` and the `submit`, `approve`, `decline`, `cancel` and `retry` (for `failed`) endpoints to `zerver/views/history_import.py` and `zproject/urls.py` with the error codes of contracts/rest-api.md, documented in `zerver/openapi/zulip.yaml`; tests in `zerver/tests/test_history_import_api.py` cover every cell of the permission table, a non-owner sending selections, a stale digest, an unentitled private-channel merge selection, two concurrent approvals, and that `GET` requests never change state (FR-005, FR-022, User Story 2 scenarios 3 and 4) (commit 6)
- [X] T041 [US2] Send the Notification Bot messages of contracts/events.md for "submitted by a non-owner", "declined or cancelled" and "returned for approval" from `zerver/lib/history_import/notifications.py`, called from the actions; tests in `zerver/tests/test_history_import_notifications.py` check recipients (every active owner), counts, the link format and that archive names are inert (FR-021) (commit 8)
- [X] T042 [US2] Implement the run's start in `zerver/lib/history_import/run.py`: claim a server slot (`HISTORY_IMPORT_MAX_CONCURRENT_RUNS`) and the realm slot in the database; `DOWNLOADING_ARCHIVE` (stream a linked archive or read the upload into the working area through `archive.py`, with size and free-space checks); `CONVERTING` (run the source's converter with fetchers from `outbound.py` and file references recorded, not downloaded); heartbeat in data-model.md `HistoryImport.last_progress`; failure handling that records `HistoryImport.failure_code` and `HistoryImport.failure_phase`, never leaves the import running, and removes the working directory when the run ends (FR-049, FR-052, edge cases "link expires mid-run", "archive larger than free working space", "credentials rejected at run time") (commit 7)
- [X] T043 [US2] Implement the run-start checks in `zerver/lib/history_import/run.py`, applied before any write: approver is still an active owner; creator is still active and still an import manager; licence headroom; the plan rebuilt from the obtained archive and the organization's current state has the approved digest; volume within the tolerance of research R8. A failed check about people or effects returns the import to `AWAITING_APPROVAL` with the new plan, clears `HistoryImport.approver` and `HistoryImport.approved_effects_digest` as data-model.md's transition table states, audits `_RETURNED_FOR_APPROVAL` and notifies creator and owners; tests in `zerver/tests/test_history_import_run.py` cover a changed archive (one more administrator, a renamed channel, an added member), a changed organization (new colliding private channel, matched account deactivated), a demoted approver, a creator removed from the group, and assert nothing was written in each case (FR-026, FR-027, SC-009) (commit 7)
- [X] T044 [US2] Add the `history_import` queue worker in new `zerver/worker/history_import.py`, which checks availability and calls `run.py`, with its production configuration in `puppet/zulip/manifests/app_frontend_base.pp` and tests in `zerver/tests/test_queue_worker.py` (R2) (commit 7)
- [X] T045 [US2] Add the loop command `zerver/management/commands/start_scheduled_history_imports.py`, modelled on `deliver_scheduled_messages.py`: each minute enqueue approved imports that are due, fail runs whose heartbeat has stopped, and clear secrets and uploads of imports idle for `HISTORY_IMPORT_IDLE_EXPIRY_DAYS`; run it in development from `tools/run-dev` and in production from `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`; test its three duties in `zerver/tests/test_history_import_run.py` (FR-011, FR-024, edge case "server restart during a run") (commit 7)
- [X] T046 [US2] Add submit, approve and decline to the import's page in `web/src/settings_history_import.ts` and its preview partial under `web/templates/settings/`: each sensitive change is an unchecked control enabled only when `can_select` is true, with the access consequence stated beside it (how many people gain access, or who will be able to read the history); the page sends the digest it displayed; opening the page performs no request that changes state; non-owners see the decisions read-only (FR-022, FR-023, FR-036) (commit 9)
- [X] T047 [US2] Add cancel, change scheduled time and Update link to `web/src/settings_history_import.ts`, shown according to the permission table of contracts/rest-api.md, with node tests for T046 and T047 in `web/tests/settings_history_import.test.cjs` (FR-010, FR-024, FR-025) (commit 9)

**Checkpoint**: The full approval lifecycle works and is enforced on the
server. An approved import starts on schedule, obtains and converts its
archive, and either passes the run-start checks or returns for approval. The
writing phases are added by the next stories; until then a run that passes
its checks completes without writing.

---

## Phase 5: User Story 4 - People are matched or created without changing who can do what (Priority: P1)

**Goal**: The run creates accounts and applies exactly the role elevations an
owner selected; no existing account's activation status, name, avatar or
settings change.

**Independent Test**: quickstart.md scenario 3 (accounts) and scenario 4
(elevations): import an export with matches, new people, deactivated people,
higher and lower source roles and people without an email; compare every
affected account before and after.

### Implementation for User Story 4

- [X] T048 [US4] Create `zerver/lib/history_import/loader.py` with the loader's entry point, which takes the converter output directory and the approved plan, resolves every export person, channel and recipient only through the plan and refuses any row that is not in it, and records each created object in `HistoryImportObject` using data-model.md `HistoryImportObject.object_type` and `HistoryImportObject.source_key` as the idempotency key so a retried run skips what exists (R4, R6, FR-045, FR-051) (commit 7)
- [X] T049 [US4] Implement account creation in `zerver/lib/history_import/loader.py` through the `create_user_profile` path per research R4 and R17: the role and activation status the plan states, no usable password, source name, avatar and time zone, a placeholder address for people without a real email, no onboarding steps, welcome messages or emails, and `USER_CREATED` audit rows carrying the approver and `history_import_id` as data-model.md specifies; existing accounts are never written (FR-029, FR-031, FR-032) (commit 7)
- [X] T050 [US4] Apply selected role elevations in `zerver/lib/history_import/loader.py` through `do_change_user_role`, extending `zerver/actions/users.py` only as far as needed to attribute the audit row to the import and its approver, with a `ROLE_CHANGE` provenance row; roles are never lowered and deactivated matched accounts are never changed (FR-030, FR-056) (commit 7)
- [X] T051 [US4] Call the loader's account step from the `WRITING` phase in `zerver/lib/history_import/run.py`, and cover User Story 4 acceptance scenarios 1 to 11 in `zerver/tests/test_history_import_run.py` with an archive under `zerver/tests/fixtures/history_import_fixtures/`, comparing each affected account's role, `is_active`, name, avatar, settings and subscriptions before and after, and asserting that no email was sent (SC-007) (commit 7)

**Checkpoint**: A run creates the planned accounts and nothing else about
people changes unless an owner selected it.

---

## Phase 6: User Story 5 - Channel access is preserved, not widened (Priority: P1)

**Goal**: The run creates or merges channels and subscribes exactly the people
the plan lists; nobody gains access to existing content without an entitled
owner's per-channel approval.

**Independent Test**: quickstart.md scenarios 3 (channels) and 4 (merges):
import an export whose channel names collide with public, web-public, private
and archived channels, with members who are and are not subscribed and who are
guests; compare each channel's subscribers, settings and visible history
before and after.

### Implementation for User Story 5

- [X] T052 [US5] Implement channel creation and merging in `zerver/lib/history_import/loader.py` through `create_stream_if_needed`: `create` and `create_separately` use the plan's name with the source's description and privacy; `merge` only resolves the existing channel and changes none of its settings; `CHANNEL` provenance rows (FR-034 to FR-037) (commit 7)
- [X] T053 [US5] Implement subscriptions in `zerver/lib/history_import/loader.py` through `bulk_add_subscriptions` for exactly the user and channel pairs in the plan, with `SUBSCRIPTION` provenance rows, `SUBSCRIPTION_CREATED` audit rows attributed as data-model.md specifies, and the plan's not-subscribed people carried into the summary data (FR-038) (commit 7)
- [X] T054 [US5] Call the loader's channel and subscription steps from the `WRITING` phase in `zerver/lib/history_import/run.py`, and cover User Story 5 acceptance scenarios 1 to 8 in `zerver/tests/test_history_import_run.py`: for each collision class, with and without the merge selected, compare the existing channel's subscribers and settings before and after; a guest is not subscribed to a merged channel; an archived channel is never a merge target; a merge into a private channel selected by an owner without access is refused at approval (SC-007) (commit 7)

**Checkpoint**: Channels and subscriptions after a run are exactly those the
approved plan lists.

---

## Phase 7: User Story 3 - History appears in the right places (Priority: P1)

**Goal**: Imported messages are in the right channel, topic or direct-message
conversation, from the mapped sender at the original time, with reactions,
and cause no notification, unread, mention or automation.

**Independent Test**: quickstart.md scenario 3 (messages): run an approved
import of a small known export into an organization that already has
messages; compare channels, topics, conversations, senders, timestamps and
reactions with the export; confirm no notifications, unreads or mentions.

**Known gap**: per plan.md "Known gaps" and research R3, imported messages in
a topic or direct-message conversation that already has messages appear after
the existing ones. These tasks implement that decision; they do not change
feed ordering.

### Implementation for User Story 3

- [X] T055 [US3] Implement direct-message conversations in `zerver/lib/history_import/loader.py` through `get_or_create_direct_message_group` for the mapped participants, joining existing conversations, with `DIRECT_MESSAGE_GROUP` provenance rows (FR-040) (commit 7)
- [X] T056 [US3] Implement custom emoji in `zerver/lib/history_import/loader.py`: emoji used by imported content are added with `REALM_EMOJI` provenance rows, and where the name already exists the organization's emoji is kept (FR-043) (commit 7)
- [X] T057 [US3] Implement message writing in `zerver/lib/history_import/loader.py` using the helpers extracted in T004: one converter message file per transaction; IDs allocated in `date_sent` order; sender and recipient taken from the plan's mapping; messages dated in the future rejected; unthreaded channel messages in the topic `imported from <source>` and threads by the converters' rules; `UserMessage` rows with the flags research R5 allows and the mention, wildcard-mention and alert-word flags cleared; empty edit history; reactions and starred state where the converter emits them; `MESSAGE` provenance rows; no call into the message send path and no events (FR-039, FR-041 to FR-044, FR-050) (commit 7)
- [X] T058 [US3] Call the loader's conversation, emoji and message steps from the `WRITING` phase in `zerver/lib/history_import/run.py`, and cover User Story 3 acceptance scenarios 1 to 8 and User Story 5 scenario 9 in `zerver/tests/test_history_import_run.py` for all three sources: placement, sender, original time, order among imported messages, joined direct-message conversations readable only by their participants, and no events, outgoing emails, push notifications, unread rows, mention flags, edit history or bot and outgoing-webhook triggers (SC-006) (commit 7)
- [X] T059 [P] [US3] Add `zerver/management/commands/history_import_info.py` per contracts/operator-interface.md: an import's status and summary, or with `--message-id` which import created a message through the `HistoryImportObject` index, printing no secrets (FR-045) (commit 8)

**Checkpoint**: Stories 1 to 5 together deliver an approved, access-preserving
import of message history without files.

---

## Phase 8: User Story 6 - Files come along safely (Priority: P2)

**Goal**: Files referenced by imported messages become Zulip uploads owned by
the sender; files that cannot be fetched stay as links and never fail the run;
credentials go only to the source vendor's hosts.

**Independent Test**: quickstart.md scenario 6 (file rows): import an export
referencing files on the vendor's host, another public host, a redirecting
vendor URL, an internal address and a dead link; verify which become uploads,
which stay links, what the summary lists and which requests carried
credentials.

### Implementation for User Story 6

- [X] T060 [US6] Implement the `DOWNLOADING_FILES` phase in `zerver/lib/history_import/run.py` and `zerver/lib/history_import/loader.py` per research R18: build the file list from the references recorded during conversion (all hosts, not only the vendor's); fetch through `outbound.py` with `HISTORY_IMPORT_FILE_DOWNLOAD_CONCURRENCY` workers; check the per-file limit and remaining quota before and during each download; store through the normal upload backend under the sender's ownership with `ATTACHMENT` provenance rows; log failures as host and status to `zulip.history_import` (FR-046, FR-047, FR-057) (commit 7)
- [X] T061 [US6] Link stored files from their messages when messages are written in `zerver/lib/history_import/loader.py`, so access to a file follows access to its message, and leave the original link in the message for every file not downloaded, adding it to the summary data with the coarse outcome from `outbound.py` (FR-046, FR-048) (commit 7)
- [X] T062 [US6] Cover User Story 6 acceptance scenarios 1 to 6 in `zerver/tests/test_history_import_run.py` with `responses`: vendor-host file carries the token; other public host carries none; a vendor URL redirecting elsewhere carries none on the second request; Microsoft Graph credentials go only to the hosts of research R10; a not-allowed destination, a failed download, an oversized file and an over-quota file each leave the link, appear in the summary and do not fail the run (SC-008) (commit 7)

**Checkpoint**: Imports bring files along within the outgoing request rules.

---

## Phase 9: User Story 7 - Follow progress and get a completion summary (Priority: P2)

**Goal**: The creator and owners see the run's phase and counts, and get a
summary or a failure report; a failed run can be retried without duplicates.

**Independent Test**: quickstart.md scenario 8 and the progress part of
scenario 2: watch a run through each phase, compare the final direct message
and stored summary with the result, interrupt a run while writing, retry and
compare totals.

### Implementation for User Story 7

- [X] T063 [US7] Record counts per phase in data-model.md `HistoryImport.progress` and `HistoryImport.phase` from `zerver/lib/history_import/run.py`, sending the `history_import` event at the rate limit contracts/events.md states; test in `zerver/tests/test_history_import_run.py` (FR-053) (commit 7)
- [X] T064 [US7] Build and store the completion summary in data-model.md `HistoryImport.summary` from `zerver/lib/history_import/run.py` (channels created and merged, accounts created and matched, roles changed, messages and files imported, files not downloaded with reason, people not subscribed), write the `_COMPLETED` or `_FAILED` audit row with summary counts, and send the "completed" and "failed" Notification Bot messages of contracts/events.md from `zerver/lib/history_import/notifications.py`; tests in `zerver/tests/test_history_import_notifications.py` (FR-054, FR-056) (commit 8)
- [X] T065 [US7] Implement retry of a failed run in `zerver/actions/history_import.py` and `zerver/lib/history_import/run.py` per the `FAILED` → `RUNNING` row of data-model.md's transition table, and test in `zerver/tests/test_history_import_run.py` that a run interrupted in the writing phase and then retried produces no duplicate messages, accounts, channels, subscriptions or files, and that the failure report states the phase and what was written (FR-051, User Story 7 scenario 3) (commit 7)
- [X] T066 [US7] Add the progress view (phase and counts, updated from events) and the summary view (including files not downloaded and people not subscribed, as escaped text) to `web/src/settings_history_import.ts` with template partials under `web/templates/settings/`, a Retry control for failed imports, and node tests in `web/tests/settings_history_import.test.cjs` (FR-053, FR-055) (commit 9)

**Checkpoint**: A run can be followed and its outcome is reported to the
people responsible.

---

## Phase 10: User Story 8 - Owners decide who can import history (Priority: P3)

**Goal**: Owners choose the group that may start imports in Organization
permissions; server operators control availability.

**Independent Test**: quickstart.md scenario 9: set the group to a custom
group, confirm its members and owners (and nobody else) can start imports,
that a guest in the group still cannot, and that disabling the feature removes
the page and refuses every operation.

### Implementation for User Story 8

- [X] T067 [US8] Add the Who can import history setting to Organization permissions in `web/src/settings_org.ts`, `web/src/settings_components.ts` and `web/templates/settings/organization_permissions_admin.hbs`, following `realm_can_create_bots_group`: editable by owners only, never offering Everyone including guests or Everyone on the internet, and hidden when `realm_history_import_enabled` is false; node tests in `web/tests/settings_org.test.cjs` (FR-002, FR-003) (commit 2)
- [X] T068 [US8] Add end-to-end permission tests to `zerver/tests/test_history_import_api.py` for User Story 8 acceptance scenarios 2 to 4: a custom group's member can create an import while an administrator outside it cannot; a guest and a bot placed in the group are refused everywhere including the tus hook and receive no `history_import` event; with `HISTORY_IMPORT_ENABLED` false and the realm absent from `HISTORY_IMPORT_BETA_REALMS`, every endpoint, the hook, the worker and the loop refuse (FR-003, FR-006) (commit 6)
- [X] T069 [US8] Verify the new permission setting with the visual-test skill (`.claude/skills/visual-test/SKILL.md`) in light and dark themes and at narrow widths, fixing what it finds in `web/templates/settings/organization_permissions_admin.hbs` (commit 2)

**Checkpoint**: All user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, operator tooling, whole-feature verification and
release steps.

- [X] T070 [P] Write the help center article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` after reading `docs/documentation/helpcenter.md` in full: the flow, the sensitive changes that are off by default, the outgoing request limits and the operator step for internal file stores, and message order in pre-existing conversations (research R3); add it to the sidebar in `starlight_help/astro.config.mjs` (FR-058) (commit 10)
- [X] T071 [P] Replace the "ask support to delete your organization" guidance with links to the new article in `starlight_help/src/content/docs/import-from-slack.mdx`, `starlight_help/src/content/docs/import-from-mattermost.mdx` and `starlight_help/src/content/docs/import-from-microsoft-teams.mdx` (FR-058) (commit 10)
- [X] T072 [P] Document the operator interface of contracts/operator-interface.md in `docs/production/settings.md`, `docs/production/export-and-import.md` and `docs/production/deployment.md`: the settings, the two processes, the log file, the outgoing proxy requirement and how `allow_addresses` / `allow_ranges` admit an internal file store (FR-013) (commit 8)
- [X] T073 [P] Add `zerver/management/commands/history_import_stats.py` per contracts/operator-interface.md: imports started and completed per week, run durations, messages imported and failure reasons, from a query over `HistoryImport` (FR-057) (commit 8)
- [X] T074 Add the Puppeteer test `web/e2e-tests/history-import.test.ts` for the setup → preview → submit → approve path with a small fixture archive, run with `./tools/test-js-with-puppeteer history-import` (R21) (commit 9)
- [X] T075 Run `./tools/test-backend --coverage` and close any gap in the new server files with the fix-backend-coverage skill, adding tests to the relevant `zerver/tests/test_history_import_*.py` file rather than excluding lines; new files must not be added to `not_yet_fully_covered` in `tools/test-backend`
- [X] T076 Run every command under "Automated checks" in `specs/001-history-import/quickstart.md` (`./tools/lint`, the backend modules, `./tools/test-migrations`, `./tools/test-api`, `./tools/test-js-with-node`, the Puppeteer test) and fix failures in the commit that introduced them
- [ ] T077 Walk through manual scenarios 1 to 9 and the "Visual checks" section of `specs/001-history-import/quickstart.md` in the development environment and fix what they reveal in the commit that introduced it
- [ ] T078 Arrange the branch into the ten commits of plan.md "Commit sequence" using the git-rebase skill, each passing lint and its tests on its own, with messages written with the commit-message skill; run the self-review skill (`.claude/skills/self-review/SKILL.md`); and list plan.md "Decisions needing sign-off", "Known gaps" and "Found outside this feature" in the pull request description drafted with the pr-description skill, since `AGENTS.md` asks for discussion of security-sensitive code, migrations and new API before merge
- [X] T079 Turn the feature on for Zulip Cloud as the last change, per data-model.md "Server settings (not database)" (`HISTORY_IMPORT_ENABLED`), in `zproject/default_settings.py` if the Cloud default is expressed in this repository; if Cloud's settings are kept elsewhere, change nothing here and state the required deployment setting in the pull request description (FR-006) (commit 10)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational.
- **User Story 2 (Phase 4)**: Depends on User Story 1 (an import with a plan
  is what gets submitted and approved).
- **User Story 4 (Phase 5)** and **User Story 5 (Phase 6)**: Depend on User
  Story 2 (a run exists only for an approved import). User Story 5 needs the
  accounts written by User Story 4 to subscribe them.
- **User Story 3 (Phase 7)**: Depends on User Stories 4 and 5 (messages need
  their senders and channels).
- **User Story 6 (Phase 8)**: Depends on User Story 3.
- **User Story 7 (Phase 9)**: Depends on User Story 2 for the run; its summary
  is complete once User Stories 3 to 6 are in.
- **User Story 8 (Phase 10)**: Its server side is in Foundational (T006,
  T007, T013). T067 and T069 depend only on Foundational and can be done at
  any time after it; T068 needs the endpoints of User Stories 1 and 2.
- **Polish (Phase 11)**: Depends on all stories.

### Story order

```text
Setup → Foundational → US1 → US2 → US4 → US5 → US3 → US6 → US7 → Polish
                         └──────────── US8 (T067, T069 any time after Foundational)
```

User Stories 1 to 5 are all P1 in spec.md. Among equal priorities they are
ordered here by dependency, which is why User Story 3 follows User Stories 4
and 5.

### Within Each User Story

- Models before actions; actions before views; views before web UI.
- A test task or the tests named in a task land in the same commit as the
  code they cover.
- No endpoint is added before the check it relies on: `access.py`, the
  transition function, `outbound.py`, `archive.py` and the complete plan
  builder all precede T029.
- Tasks that edit the same file (`plan.py`, `loader.py`, `run.py`,
  `actions/history_import.py`, `settings_history_import.ts`,
  `zerver/openapi/zulip.yaml`) are sequential.

### Parallel Opportunities

- Setup: T002, T003 and T005 alongside T001 and T004.
- Foundational: T009 alongside T008; T016 alongside T010 to T015. T011 and
  T012 are independent of T006 and T007 and can be done by a second person.
- User Story 1: T018, T019, T020 and T021 together after T017. The web tasks
  T032 to T037 can proceed alongside T027 to T031 once the response shapes in
  contracts/rest-api.md are fixed.
- User Story 2: web tasks T046 and T047 alongside T042 to T045.
- User Story 3: T059 alongside T055 to T058.
- User Story 8: T067 and T069 alongside any story phase.
- Polish: T070 to T073 together.

---

## Parallel Example: User Story 1

```bash
# After T017 (manifest types), the three source manifests and the role table:
Task: "Add a manifest function for Slack in zerver/data_import/slack.py"
Task: "Add a manifest function for Mattermost in zerver/data_import/mattermost.py"
Task: "Add a manifest function for Microsoft Teams in zerver/data_import/microsoft_teams.py"
Task: "Implement the source role → Zulip role table in zerver/lib/history_import/roles.py"

# Server endpoints (T027 to T031) and web UI (T032 to T035) by two people.
```

## Parallel Example: Polish

```bash
Task: "Write the help center article import-history-into-an-existing-organization.mdx"
Task: "Update links in import-from-slack.mdx, import-from-mattermost.mdx, import-from-microsoft-teams.mdx"
Task: "Document the operator interface in docs/production/"
Task: "Add zerver/management/commands/history_import_stats.py"
```

---

## Implementation Strategy

### MVP First

User Story 1 alone is the first increment that can be demonstrated and
validated: it changes nothing in an organization and shows exactly what an
import would do. It is not a shippable product by itself.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1, and review the preview's
   contents and the security enforcement points with a maintainer

The first increment that delivers the product's value is User Stories 1, 2,
4, 5 and 3 together (all P1): an approved import of message history. The
feature stays off by default (`HISTORY_IMPORT_ENABLED`) until T079, so
intermediate increments can merge without exposing a partial feature.

### Incremental Delivery

1. Setup + Foundational → enforcement points tested, nothing exposed
2. User Story 1 → preview for all three sources (demo)
3. User Story 2 → approval lifecycle and run start (demo: approval bound to
   effects, quickstart.md scenario 5)
4. User Stories 4, 5, 3 → history is imported (quickstart.md scenarios 3, 4)
5. User Story 6 → files
6. User Story 7 → progress, summary, retry
7. User Story 8 → delegation to a custom group in the UI
8. Polish → documentation, coverage, commit arrangement, Cloud default

### Parallel Team Strategy

1. One person takes T006 and T007 (realm setting) while another takes T011
   and T012 (outbound and archive); both are needed before any endpoint.
2. From User Story 1 on, one person on the server tasks and one on the web
   tasks of the same story, working from contracts/rest-api.md.
3. T067 and T069, and the documentation tasks T070 to T072, can be picked up
   by anyone at any point after Foundational.

---

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps a task to its user story for traceability.
- **Tasks are units of work; commits follow plan.md.** The story order above
  is the order to build and validate in. The branch that is proposed for
  merge must follow plan.md "Commit sequence" (the `(commit N)` tags), which
  is ordered so that each commit passes tests alone and no endpoint lands
  before its checks. T078 does that arrangement. Never add a commit that
  fixes an earlier commit of this branch; amend the original.
- Run `./tools/lint` on changed files and the relevant test modules before
  each commit; do not use `--skip-provision-check`.
- Field types and constraints are defined once, in data-model.md; tasks cite
  the field and do not repeat the definition.
- Do not fix the two items in plan.md "Found outside this feature" on this
  branch; they are candidates for separate pull requests.
- This feature is security-sensitive, adds migrations and adds API. plan.md
  "Decisions needing sign-off" lists what a maintainer must confirm; those
  decisions do not block the tasks above, but they must be confirmed before
  merge.

### Decisions made while generating these tasks

Nobody was available to answer questions, so these were decided here.

1. **Tests are included**, beside the code they cover and not test-first,
   because the repository's rules require them (see "Tests" at the top).
2. **Story phases are ordered by dependency among the five P1 stories**
   (US1, US2, US4, US5, US3), because messages cannot be written before
   their senders and channels exist.
3. **The server side of User Story 8's setting is in Foundational**, because
   every access check in every other story reads
   `can_import_history_group`. User Story 8's phase keeps the settings UI
   and the end-to-end permission tests.
4. **The complete plan builder (people, channels, subscriptions, sensitive
   changes, digest, per-viewer output) is in User Story 1**, although its
   rules come from User Stories 4 and 5, because the preview must be
   truthful from the first moment it is shown and plan.md requires the
   rules to exist before the endpoints. User Stories 4 and 5 then cover
   applying the plan and verifying the outcome.
5. **Owner entitlement for selecting a merge into a private channel is
   enforced in User Story 2's approval task (T038)**, not deferred to User
   Story 5, so that approval never accepts a selection it has not checked.
6. **One test module was added to plan.md's list**:
   `zerver/tests/test_history_import_notifications.py`, for the inert-text
   helper and Notification Bot messages, which fit none of the five modules
   plan.md names.
7. **T079 is conditional**: the design documents say Zulip Cloud defaults to
   enabled but do not say where that default is set, and this was not
   confirmed in the repository.

### Decisions made while implementing these tasks

Nobody was available to answer questions, so these were decided here.

1. **T077 and T078 are left open.** T077: the manual scenarios were not
   walked through by hand in a development server. Their server side is
   exercised end to end by `zerver/tests/test_history_import_run.py` (Slack,
   Mattermost and Microsoft Teams archives), and the list, setup dialog,
   preview, progress, failure and summary views and the permission setting
   were checked in a real browser in light and dark themes at 1280px and
   480px with long names, against responses supplied by the check script
   rather than by a real import. T078: the instructions for this step were
   to leave the work uncommitted, so no commits were arranged and no pull
   request description was drafted.
2. **T079 changed nothing**: the Zulip Cloud default for
   `HISTORY_IMPORT_ENABLED` is not expressed in this repository. The
   deployment must set it.
3. **T074 covers a shorter path than its description.** The Puppeteer test
   server runs no upload service and can reach no archive, so
   `web/e2e-tests/history-import.test.ts` covers setup with a link, the
   failed preview, cancelling and the list. Preview, submission and
   approval are covered by the node tests and the backend tests. No binary
   archive fixture was added.
4. **The loader writes through the ordinary actions and upload backend.**
   Only the Markdown rendering helper was extracted from
   `zerver/lib/import_realm.py` (T004).
5. **The converters skip their own email validation when driven by
   hooks**; the plan decides what happens to a person without a usable
   address (a deactivated account).
6. **Senders the plan does not contain** (integrations, deleted accounts)
   get a deactivated account without a usable address, created only for
   attribution. A message whose sender or conversation cannot be mapped is
   skipped and counted.
7. **Run-start checks happen right after the archive is obtained.** A
   failing check returns the import to awaiting approval. An approved
   import is started by the scheduler loop, and a failed one is retried by
   setting `progress["retry_requested"]`.
8. **Messages get `UserMessage` rows only in direct-message conversations
   and channels with protected history**, marked as read and never as
   mentions.
9. **A failed preview or run keeps its archive and credentials** until it
   is cancelled or expires as idle, so that it can be retried.
10. **Archive uploads are limited by `MAX_WEB_DATA_IMPORT_SIZE_MB`**, whose
    default of 0 means a link is the only way to supply an archive until an
    operator raises it.
11. **Hostile archives are built by the tests**, not stored as fixtures.
12. **The `ambiguous_match` blocking check was removed.** The database
    already makes a person's address unique within an organization
    regardless of case, so the check could never fire.
13. **A role is raised under a row lock** after reading it again, so that an
    import never lowers a role that someone raised while it ran. A test
    found the earlier version doing that.
14. **The curl examples for submit, approve, decline and retry are not
    exercised** by `zerver/openapi/test_curl_examples.py`, because they need
    an import with a preview or a failure.
15. **The settings sidebar entry is not updated live** when the viewer's
    permission to import changes; it is correct after a reload.
16. **The help center was not built**, so the new article and the edited
    ones were not rendered.
17. **Notification Bot messages carry counts only**, so the inert-text
    helper currently has no archive-derived name to protect.
