---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but plan.md's gates ("Server changes come with tests; ~98% coverage kept", "each commit passes tests") and `AGENTS.md` require tests in the same commit as the code they cover. Test tasks therefore sit next to the implementation they cover; they are not "write first and watch fail" tasks.

**Organization**: Tasks are grouped by user story. The three P1 stories are ordered Story 2 → Story 3 → Story 1, following plan.md "Delivery order", because a run (Story 1) executes an approved plan and so needs the preview (Story 2) and the approval step (Story 3) to exist.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Zulip's single-repository layout, as fixed in plan.md "Project Structure": Django code under `zerver/`, settings under `zproject/`, deployment under `puppet/` and `scripts/`, the web client under `web/`, documentation under `api_docs/`, `starlight_help/` and `docs/`. All paths below are relative to the repository root.

## Conventions that apply to every task

- Design references: research decisions are cited as `research R<n>`, contracts by file name under `specs/001-history-import/contracts/`, and fields as `data-model.md` `Entity.field`. Field types, nullability and allowed values are defined there and are not repeated here.
- A task that adds or changes an endpoint, event or `/register` field also updates `zerver/openapi/zulip.yaml`, `api_docs/changelog.md` and `API_FEATURE_LEVEL` in `version.py` in the same commit, following `.claude/rules/api-changelog.md`. API notes say "New in Zulip 14.0" (research R16).
- Each task is one or more commits that pass `./tools/lint` and the relevant tests on their own; no-op moves and refactors are separate prep commits (`AGENTS.md`, "Commit Discipline").
- Tasks that change `web/` are checked with the `visual-test` skill per `.claude/rules/ui-testing.md` (light and dark themes, narrow widths). All new strings are translatable.
- No secret (source credential, archive link, URL query string) may appear in any response, event, audit row, queue event, notification or log line (FR-011, FR-067). Queue events carry only the import ID.
- The feature stays off by default (`HISTORY_IMPORT_ENABLED = False`), so every phase can be merged on its own.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, secret, package and fixtures that everything else builds on

- [X] T001 Add the `HISTORY_IMPORT_*` settings with the types and defaults in contracts/server-configuration.md to `zproject/default_settings.py` (choose and record a finite default for `HISTORY_IMPORT_MAX_WORKING_SPACE_MB`), and set `HISTORY_IMPORT_ENABLED = True` in `zproject/dev_settings.py` and `zproject/test_extra_settings.py`
- [X] T002 [P] Add the `history_import_encryption_key` secret: generate it on install and upgrade in `scripts/setup/generate_secrets.py` and read it in `zproject/computed_settings.py`, where the `zulip.history_import` logger is also configured (contracts/server-configuration.md "Secret", "Logging")
- [X] T003 [P] Create the package `zerver/lib/history_import/__init__.py` (empty apart from the package docstring pattern used by neighbouring packages)
- [X] T004 [P] Create base fixture exports for the three sources under `zerver/tests/fixtures/history_import/` (small Slack, Mattermost and Teams zip exports derived from `zerver/tests/fixtures/slack_fixtures`, `mattermost_fixtures` and `microsoft_teams_fixtures`), plus a test base class with helpers to load them and to create an import in a given state in `zerver/lib/test_classes.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Prep refactors, security primitives, the permission setting, the models, the lifecycle core, the base API and the settings panel. Covers Story 1 scenarios 1, 6 and 7 (create, list, refusal) because every story needs them.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prep refactors (no behavior change; existing importer tests pass unmodified, FR-069)

- [X] T005 Make outbound HTTP in the Slack converter injectable: replace module-level `requests.get` and the `_data_import_session` default with a session and fetch callback passed in, defaulting to today's behavior, in `zerver/data_import/import_util.py` and `zerver/data_import/slack.py` (research R1 change 1)
- [X] T006 [P] Make outbound HTTP in the Teams converter injectable in `zerver/data_import/microsoft_teams.py`, including the request that attaches the Graph token to `hosted_content_api_url`, so a caller can decide per URL whether the token is attached (research R1 changes 1 and 5)
- [X] T007 Add the deferred-file-download seam: a converter option that records an `UploadFileRequest`, the original URL and the owning message instead of downloading, in `zerver/data_import/import_util.py`, `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py` (research R1 change 2; default off)
- [X] T008 [P] Factor the user-creation core out of `do_create_user` in `zerver/actions/create_user.py` so a caller can create an active or deactivated human user with an unusable password and without `process_new_human_user`, welcome emails, announcements or default-channel subscriptions; `do_create_user` keeps its behavior (research R10)

### Security primitives

- [X] T009 [P] Implement AES-GCM encrypt/decrypt for credentials and archive links, keyed from `history_import_encryption_key` with the import ID as associated data, in `zerver/lib/history_import/secrets.py`, with tests in `zerver/tests/test_history_import_secrets.py` (research R6)
- [X] T010 Implement in `zerver/lib/history_import/outbound.py`: the URL sanitizing helper (drops userinfo, query string and fragment), the destination check (public address, or inside `HISTORY_IMPORT_ALLOWED_INTERNAL_DESTINATIONS`), and the untrusted-destination session built on `OutgoingSession` that checks every resolved address, connects to the checked address, re-validates each redirect hop under a hop limit, enforces the scheme allowlist, rejects embedded credentials, never attaches credentials and caps response size (research R3 item 1; FR-053, FR-054, FR-056)
- [X] T011 Implement the vendor session in `zerver/lib/history_import/outbound.py`: carries the source credential, connects only to the fixed per-source host set, and never follows a redirect to another host (research R3 item 2; FR-055)
- [X] T012 Add `zerver/tests/test_history_import_outbound.py` covering loopback, link-local, private and metadata addresses, hostnames resolving to them, multi-address DNS answers, redirects to them, the allowlist (hostname and CIDR), proxy and no-proxy configurations, refused schemes and userinfo, vendor host pinning and cross-host redirects (SC-010)
- [X] T013 [P] Implement the safe zip extractor and working-space accounting in `zerver/lib/history_import/archive.py` (rejects absolute paths, `..`, symlinks and special files; counts bytes against `HISTORY_IMPORT_MAX_WORKING_SPACE_MB`; zip only), with tests in `zerver/tests/test_history_import_archive.py` (research R14; FR-058)

### "Who can import history" permission

- [X] T014 Add the group setting defined in data-model.md `Realm.can_import_history_group` to `REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py`, with the three-step migration in `zerver/migrations/` (next free numbers) and a migration test in `zerver/tests/test_migrations.py`
- [X] T015 Accept `can_import_history_group` in `PATCH /realm` as an owner-only setting in `zerver/views/realm.py`, expose `realm_can_import_history_group` through `zerver/lib/events.py` and the realm `update_dict` event, document it in `zerver/openapi/zulip.yaml`, and test it in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` (research R15; FR-002)
- [X] T016 Add the "Who can import history" picker, editable by owners only, to `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/group_permission_settings.ts`, `web/src/state_data.ts` and `web/src/admin.ts`, with node test updates in `web/tests/`

### Models

- [X] T017 Create the `HistoryImport` model in `zerver/models/history_imports.py`, exported from `zerver/models/__init__.py`, implementing every field as defined in data-model.md: `HistoryImport.realm`, `HistoryImport.source`, `HistoryImport.status`, `HistoryImport.creator`, `HistoryImport.date_created`, `HistoryImport.archive_kind`, `HistoryImport.uploaded_archive_path_id`, `HistoryImport.uploaded_archive_filename`, `HistoryImport.encrypted_archive_url`, `HistoryImport.archive_url_host`, `HistoryImport.encrypted_source_credentials`, `HistoryImport.channel_exclusions`, `HistoryImport.conflict_resolutions`, `HistoryImport.plan`, `HistoryImport.plan_digest`, `HistoryImport.archive_fingerprint`, `HistoryImport.people_fingerprint`, `HistoryImport.preview_failure_reason`, `HistoryImport.submitted_by`, `HistoryImport.date_submitted`, `HistoryImport.approved_by`, `HistoryImport.date_approved`, `HistoryImport.approved_plan_digest`, `HistoryImport.declined_by`, `HistoryImport.date_declined`, `HistoryImport.cancelled_by`, `HistoryImport.date_cancelled`, `HistoryImport.scheduled_start`, `HistoryImport.date_started`, `HistoryImport.date_completed`, `HistoryImport.date_failed`, `HistoryImport.last_heartbeat`, `HistoryImport.progress`, `HistoryImport.failure_reason`, `HistoryImport.is_resumable` and `HistoryImport.summary`, together with the indexes, check constraint and partial unique index in data-model.md "Constraints and indexes"
- [X] T018 Create the `HistoryImportObject` model in `zerver/models/history_imports.py` implementing data-model.md `HistoryImportObject.history_import`, `HistoryImportObject.realm`, `HistoryImportObject.kind`, `HistoryImportObject.source_key`, `HistoryImportObject.object_id` and `HistoryImportObject.extra_data` with its unique constraint and index, and add the migration for both new tables in `zerver/migrations/`
- [X] T019 [P] Add the lifecycle event types listed in data-model.md "Changed: `AuditLogEventType`" (`AuditLogEventType.HISTORY_IMPORT_CREATED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`, `_STARTED`, `_COMPLETED`, `_FAILED`, `_CANCELLED`, `_RETURNED_TO_SETUP`) to `zerver/models/realm_audit_logs.py`
- [X] T020 Add both new tables to the realm export configuration in `zerver/lib/export.py` (excluding data-model.md `HistoryImport.encrypted_archive_url`, `HistoryImport.encrypted_source_credentials` and `HistoryImport.uploaded_archive_path_id`) or list them as intentionally not exported, and update `zerver/tests/test_import_export.py` accordingly

### Access, lifecycle core, base API

- [X] T021 Implement the single availability and permission check in `zerver/lib/history_import/access.py`: enabled for this server and organization (`HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_REALM_ALLOWLIST`), lookup by `(realm, id)`, and the view/create, modify, approve/decline, cancel and resume capabilities in contracts/rest-api.md rule 3, evaluated from the user's current role and group membership; tests in `zerver/tests/test_history_import_access.py` (research R15; FR-001, FR-003 to FR-006)
- [X] T022 Implement `serialize_history_import` (the "Serialized import" in contracts/rest-api.md, without `plan` for now) in `zerver/lib/history_import/plan.py`
- [X] T023 Add the `history_import` client event (contracts/notifications-and-events.md "Client events") to `zerver/lib/event_types.py`, `zerver/lib/event_schema.py` and `zerver/lib/events.py`, sent to the users who may currently view imports, and document it in `zerver/openapi/zulip.yaml`
- [X] T024 Implement in `zerver/actions/history_imports.py`: the one transition helper (row lock, state check per data-model.md "State machine", audit-log row with `history_import_id`, client event on commit), `do_create_history_import` (stores data-model.md `HistoryImport.encrypted_source_credentials` through `secrets.py`), `do_cancel_history_import`, `do_record_uploaded_archive`, and the terminal-state cleanup that clears credentials and deletes the uploaded archive and working directory (FR-011, FR-024, FR-065)
- [X] T025 Implement `GET /history_imports`, `POST /history_imports` (for `archive_kind=upload`; validates the source's credentials through the vendor session and refuses upload when `MAX_WEB_DATA_IMPORT_SIZE_MB` is `0`), `GET /history_imports/{id}` and `POST /history_imports/{id}/cancel` in `zerver/views/history_imports.py`, registered in `zproject/urls.py` and documented in `zerver/openapi/zulip.yaml` (contracts/rest-api.md; FR-007, FR-008)
- [X] T026 Add the History Import branch to the tus hooks in `zerver/views/tusd.py` (access check for modify, state, `archive_kind`, size limit, unguessable path under the import's prefix, replace previous upload, call `do_record_uploaded_archive`), with tests in `zerver/tests/test_tusd.py` (contracts/rest-api.md "Archive upload (tus)")
- [X] T027 Add `server_history_import_enabled` and `max_history_import_upload_size_mib` to `/register` in `zerver/lib/events.py` and `zerver/openapi/zulip.yaml`, with tests in `zerver/tests/test_events.py` and `zerver/tests/test_home.py`
- [X] T028 Add `zerver/tests/test_history_import_api.py` covering create, list, detail and cancel: members, guests and non-member bots refused; another organization's import ID indistinguishable from a missing one; every endpoint refuses when the feature is off or the organization is not on the allowlist; credentials never echoed; audit rows written (Story 1 scenarios 1, 6, 7)

### Settings panel

- [X] T029 [P] Add the client data store for imports and its event handling in `web/src/history_import_data.ts`, `web/src/state_data.ts` and `web/src/server_events_dispatch.js`, with node tests in `web/tests/history_import_data.test.cjs` and `web/tests/dispatch.test.cjs`
- [X] T030 Add the **Import history** settings panel modelled on Export organization: `web/src/settings_history_imports.ts`, `web/templates/settings/history_imports_admin.hbs`, `web/templates/settings/history_import_row.hbs`, the section entry in `web/src/settings_sections.ts`, `web/src/admin.ts` and `web/templates/settings_overlay.hbs`, and styles in `web/styles/settings.css`; shown only when `server_history_import_enabled` and the user is an owner or import manager (FR-059)
- [X] T031 Add the start-import dialog in `web/src/history_import_start_dialog.ts` and `web/templates/settings/history_import_start_dialog.hbs`: source, write-only credential inputs for that source, and a tus upload with progress using the tus client already used by the new-organization import upload (find it with `git grep -i tus -- web/`); the upload option is hidden when uploads are unavailable
- [X] T032 Add the import page shell at `#organization/import-history/<id>` in `web/src/settings_history_imports.ts`, `web/templates/settings/history_import_page.hbs` and `web/src/hashchange.ts`: status, source, archive filename, "credentials provided", and a Cancel button shown per the capability table; opening the page makes no state-changing request (FR-020)

**Checkpoint**: An import manager can create, see and cancel an import by upload; everyone else is refused; nothing is previewed or run yet

---

## Phase 3: User Story 2 - See exactly what an import will do before it happens (Priority: P1)

**Goal**: A stored, digest-identified plan is built in the background and shown per viewer; channels can be excluded and conflicts must be resolved before submission.

**Independent Test**: Build a preview from an export with matching and non-matching channels and people, a source administrator who is a Zulip member, and a private source channel matching a public Zulip channel; each appears in the right part of the preview and the plan is not submittable until the conflict is resolved (quickstart scenario 1, steps 1 to 4).

### Implementation for User Story 2

- [X] T033 [P] [US2] Add a metadata scan entry point to `zerver/data_import/slack.py` returning people, channels, memberships, direct-message conversations, message-count estimate, file count and date range without converting messages (research R1 change 4)
- [X] T034 [P] [US2] Add the same metadata scan entry point to `zerver/data_import/mattermost.py`
- [X] T035 [P] [US2] Add the same metadata scan entry point to `zerver/data_import/microsoft_teams.py`
- [X] T036 [US2] Implement the per-source adapters over the scans and the source-role-to-Zulip-role table of FR-034 in `zerver/lib/history_import/sources.py`, using the vendor session for Slack and Graph calls
- [X] T037 [US2] Implement the upload archive fingerprint and the people fingerprint (research R4 layers 1 and 2) in `zerver/lib/history_import/archive.py` and `zerver/lib/history_import/sources.py`, stored in data-model.md `HistoryImport.archive_fingerprint` and `HistoryImport.people_fingerprint` (FR-025)
- [X] T038 [US2] Implement the versioned plan structure of data-model.md "Plan (preview) structure" in `zerver/lib/history_import/plan.py`: typed structure, canonical form, SHA-256 digest stored in data-model.md `HistoryImport.plan_digest`, recomputation of counts from the stored plan when exclusions or resolutions change, and `check_plan_submittable` (plan present, every conflict resolved)
- [X] T039 [US2] Implement plan building in `zerver/lib/history_import/preview.py`: people matched on `delivery_email` ignoring case, excluding bots and system bots, otherwise `create_active` or `create_deactivated`; channels classified as `create`, `merge` (public into public) or `conflict` (`privacy_mismatch`, `private_involved`); `role_changes` listed individually; `new_subscriber_user_keys` and `guest_subscriptions`; estimates; and the warnings for a duplicate archive, topics that already contain Zulip messages (research R2) and message retention (research R12) (FR-013 to FR-015, FR-028)
- [X] T040 [US2] Add the `history_import_preview` queue worker in `zerver/worker/history_import_preview.py` and register the queue in `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py` and `tools/tests/test_check_rabbitmq_queue.py`
- [X] T041 [US2] Add the preview transitions to `zerver/actions/history_imports.py` (`SETUP` → `PREVIEWING` → `SETUP` with plan, or `PREVIEW_FAILED` with data-model.md `HistoryImport.preview_failure_reason`), queue the preview from `do_record_uploaded_archive`, and send the creator the "preview ready or failed" Notification Bot message (FR-012; Story 2 scenario 6)
- [X] T042 [US2] Implement per-viewer plan serialization in `zerver/lib/history_import/plan.py` and include `plan` in `GET /history_imports/{id}` in `zerver/views/history_imports.py` (contracts/rest-api.md "Serialized import" viewer rules; FR-018)
- [X] T043 [US2] Implement `PATCH /history_imports/{id}` for `channel_exclusions`, `conflict_resolutions` and replacement credentials in `zerver/views/history_imports.py` and `zerver/actions/history_imports.py`, writing data-model.md `HistoryImport.channel_exclusions` and `HistoryImport.conflict_resolutions` only in `SETUP`; `separate` validates `new_name` as a unique channel name; `merge` into an existing private channel requires that the requester can see it (FR-016, FR-017)
- [X] T044 [US2] Add `zerver/tests/test_history_import_preview.py` for scans, role table, fingerprints, plan building, digest stability, exclusion recount and viewer filtering for all three sources, extending fixtures in `zerver/tests/fixtures/history_import/`; add PATCH and detail tests, including refusal after submission, to `zerver/tests/test_history_import_api.py`
- [X] T045 [US2] Render the preview on the import page in `web/src/history_import_preview.ts` and `web/templates/settings/history_import_preview.hbs`: channels to create, merges, conflicts with the exposure stated, people matched and created, role changes listed individually, access changes, estimates and warnings; node tests in `web/tests/history_import_preview.test.cjs`
- [X] T046 [US2] Add channel exclusion checkboxes and conflict resolution controls (merge, separate with name, exclude; merge not offered for a channel the viewer cannot see) to `web/src/history_import_preview.ts` and `web/templates/settings/history_import_preview.hbs`, saving through `PATCH` and updating counts

**Checkpoint**: A preview is built, shown, adjustable and fails clearly on a bad archive or credentials

---

## Phase 4: User Story 3 - Owners approve imports they did not start (Priority: P1)

**Goal**: Submission, owner notification, explicit approve and decline, and the single gate that decides whether an approved import may start.

**Independent Test**: As a non-owner import manager, submit; every owner gets the Notification Bot message; nothing is queued until an owner approves on the import's page; declining deletes credentials; a non-owner cannot approve (quickstart scenario 1, steps 5 to 7). Scenarios 5 to 7 of this story need Story 1's run and are verified there.

### Implementation for User Story 3

- [X] T047 [US3] Implement `do_submit_history_import`, `do_approve_history_import`, `do_decline_history_import` and `do_return_history_import_to_setup` in `zerver/actions/history_imports.py`, writing data-model.md `HistoryImport.submitted_by`, `HistoryImport.date_submitted`, `HistoryImport.approved_by`, `HistoryImport.date_approved`, `HistoryImport.approved_plan_digest`, `HistoryImport.declined_by` and `HistoryImport.date_declined`; an owner's submission is recorded as approved by them; decline runs the terminal cleanup (FR-017, FR-021, FR-024)
- [X] T048 [US3] Implement `POST /history_imports/{id}/submit`, `/approve`, `/decline` and `/return_to_setup` in `zerver/views/history_imports.py` and `zproject/urls.py`; `submit` and `approve` require `plan_digest` to equal the current digest and `check_plan_submittable` to pass (contracts/rest-api.md; FR-005, FR-020)
- [X] T049 [US3] Send the Notification Bot messages for "submitted by a non-owner" (to every active human owner, with the counts of role changes, new accounts and channel access changes and the link `#organization/import-history/<id>`) and "declined" (to the creator) from `zerver/actions/history_imports.py`, in each recipient's language (contracts/notifications-and-events.md; FR-019)
- [X] T050 [US3] Add the scheduler `zerver/management/commands/deliver_scheduled_history_imports.py`, modelled on `deliver_scheduled_messages.py`: takes `APPROVED` imports that are due, oldest approval first; re-checks feature enabled, creator still permitted and approver still an owner; applies `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` and one run per organization under a realm row lock; moves the import to `QUEUED` and enqueues its ID (research R7; FR-023, FR-064)
- [X] T051 [US3] Handle failed gate checks in `zerver/actions/history_imports.py`: creator not permitted or feature off leaves the import `APPROVED` and sends the "run did not start" message to owners once per reason (recorded in data-model.md `HistoryImport.failure_reason`); approver no longer an owner clears the approval and returns the import to `AWAITING_APPROVAL` (data-model.md "State machine")
- [X] T052 [US3] Run the scheduler as a supervisor program alongside `deliver_scheduled_messages` in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `scripts/restart-server`, `scripts/stop-server` and `tools/run-dev`
- [X] T053 [US3] Add submit, approve, decline and return-to-setup tests to `zerver/tests/test_history_import_api.py` (Story 3 scenarios 1 to 4 and 8; stale digest refused; opening detail changes nothing) and scheduler gate tests to `zerver/tests/test_history_import_run.py` (scenario 7; approver demoted; concurrency limits; queue order)
- [X] T054 [US3] Add Submit, Approve, Decline and Return to setup buttons with confirmation dialogs to the import page in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_page.hbs`, shown per the capability table, and the "approved by" column to `web/templates/settings/history_import_row.hbs`

**Checkpoint**: An import can reach `QUEUED` only through an owner's explicit approval of the current plan

---

## Phase 5: User Story 1 - Import a legacy workspace into the organization we already use (Priority: P1) 🎯 MVP

**Goal**: An approved import of an uploaded archive runs in the background and writes accounts, channels and channel messages into the existing organization, with nothing notified and nothing changed beyond the approved plan.

**Independent Test**: In an organization with existing channels, users and messages, an owner runs an import of a small uploaded export; existing content is untouched, imported messages have the right authors, timestamps, channels and topics, and nobody is notified (quickstart scenario 1, steps 8 and 9).

### Implementation for User Story 1

- [X] T055 [US1] Move the helpers the writer needs that do not assume an empty realm (`allocate_ids`, the ID remapping helpers, `fix_message_content_attributes`, `validate_and_resolve_relative_path`) so they are importable without side effects, as a no-op prep commit in `zerver/lib/import_realm.py`; skip any that are already importable as they are (research R1)
- [X] T056 [US1] Add the `history_import_run` queue worker in `zerver/worker/history_import_run.py`: claims the import under a row lock (`QUEUED` → `RUNNING`), writes data-model.md `HistoryImport.last_heartbeat` and `HistoryImport.date_started`, and ignores a redelivered or duplicate event; register the queue, with process count following `HISTORY_IMPORT_MAX_CONCURRENT_RUNS`, in `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py` and `tools/tests/test_check_rabbitmq_queue.py`
- [X] T057 [US1] Implement the run phases before writing in `zerver/lib/history_import/run.py`: per-import working directory under `IMPORT_TMPFILE_DIRECTORY`; fetch the uploaded archive and verify it against data-model.md `HistoryImport.archive_fingerprint`; safe extraction; conversion through `sources.py` with file downloads deferred and all HTTP through the guarded sessions; verify data-model.md `HistoryImport.people_fingerprint`; recompute the plan and compare it with the approved plan (plan.md "Run phases" 2 and 3; research R4)
- [X] T058 [US1] On any fingerprint or plan mismatch, write nothing, return the import to `SETUP` with the approval cleared and send the "returned for a new preview" message to the creator and owners, in `zerver/actions/history_imports.py` and `zerver/lib/history_import/run.py` (FR-026, FR-027; Story 3 scenarios 5 and 6)
- [X] T059 [US1] Implement account and channel application in `zerver/lib/history_import/writer.py`: create the accounts the approved plan lists through the user-creation core (unusable password, no onboarding, `acting_user` the creator), create new channels with `create_stream_if_needed`, apply each channel's plan action and conflict resolution (`merge` writes into the existing channel, which is left unmodified; `separate` creates a channel with `final_name` and the source privacy; `exclude` skips the channel, its messages and its files), create custom emoji through the existing path skipping name clashes; each step idempotent by a data-model.md `HistoryImportObject.source_key` row of the matching `HistoryImportObject.kind` written in the same transaction (research R8, R9, R10; FR-031, FR-032, FR-036 to FR-039, FR-049, FR-066)
- [X] T060 [US1] Implement channel message writing in `zerver/lib/history_import/writer.py`: IDs allocated ascending by `date_sent` across the import, content rendered with the standard Markdown renderer for the mapped sender, bulk insert in batches of `HISTORY_IMPORT_MESSAGE_BATCH_SIZE` with one transaction per batch covering messages, reactions and `MESSAGE` provenance rows keyed as in research R8; no `edit_history`, no send path, `mentioned` and wildcard-mention flags dropped (research R2, R11; FR-043, FR-045 as limited by research R2, FR-046, FR-047, FR-050)
- [X] T061 [US1] Implement completion and failure in `zerver/lib/history_import/run.py` and `zerver/actions/history_imports.py`: `COMPLETED` with data-model.md `HistoryImport.summary` and `HistoryImport.date_completed`, or `FAILED` with `HistoryImport.failure_reason`, `HistoryImport.date_failed` and `HistoryImport.is_resumable`; audit rows with summary counts; terminal cleanup; phase timings and converter warnings logged to `zulip.history_import` (FR-065, FR-067)
- [X] T062 [P] [US1] Add `zerver/management/commands/history_import_report.py` listing what an import added from the provenance table (FR-048; contracts/server-configuration.md "Processes")
- [X] T063 [US1] Add `zerver/tests/test_history_import_run.py` cases for all three sources: pre-existing channels, messages, settings, groups and emoji unchanged; author, sent time, channel and topic of every imported message, including `imported from <source>`; no new `UserMessage` unread or mention rows, no outbox email, no push or message events; excluded channel absent; mismatch returns to setup with nothing written; duplicate queue event runs once; report command output (Story 1 scenarios 2 to 5; SC-007, SC-008)
- [X] T064 [US1] Show `queued`, `running`, `completed` and `failed` states with the failure reason on the import page and list in `web/src/settings_history_imports.ts`, `web/templates/settings/history_import_page.hbs` and `web/templates/settings/history_import_row.hbs`

**Checkpoint**: Stories 1 to 3 work end to end for an uploaded archive: this is the MVP

---

## Phase 6: User Story 4 - People are matched, created and given roles predictably (Priority: P2)

**Goal**: The full people rules: deactivated stays deactivated, restricted addresses become deactivated accounts, roles are only raised and only as approved, licence limits are respected.

**Independent Test**: Import the people fixture of quickstart scenario 2 and verify the resulting accounts, statuses and roles.

### Implementation for User Story 4

- [X] T065 [US4] Extend people planning in `zerver/lib/history_import/preview.py`: `create_deactivated` with `deactivated_reason` for source-deactivated or deleted people, duplicate or missing email (placeholder address as the converters do) and addresses `email_allowed_for_realm` rejects; matched deactivated Zulip accounts get no role change and no subscriptions (FR-030, FR-031, FR-033; spec edge case on duplicate emails)
- [X] T066 [US4] Add the licence check for new active accounts at preview (`warnings.licence_shortfall`), at submit (`check_plan_submittable` in `zerver/lib/history_import/plan.py`) and before the run writes anything (`zerver/lib/history_import/run.py`), using `check_spare_licenses_available` when billing is enabled (research R10; FR-033)
- [X] T067 [US4] Apply role raises in `zerver/lib/history_import/writer.py` with `do_change_user_role`: only accounts in the approved plan's `role_changes` that are still active, resulting role the higher of current and mapped, `acting_user` the creator, with a `USER_ROLE_RAISED` provenance row whose data-model.md `HistoryImportObject.extra_data` holds the previous and new role (FR-035, FR-066)
- [X] T068 [US4] Set the source name, avatar (fetched through the untrusted-destination session) and time zone on new accounts, and leave name, avatar, time zone, settings and active status of matched accounts untouched, in `zerver/lib/history_import/writer.py` (FR-029, FR-031)
- [X] T069 [US4] Add people tests to `zerver/tests/test_history_import_preview.py` and `zerver/tests/test_history_import_run.py` with a fixture in `zerver/tests/fixtures/history_import/`: Story 4 scenarios 1 to 4 and 6 to 8; SC-009; role mapping for every source role in FR-034; no email sent; and, for scenario 5, that password reset and each enabled authentication backend require control of the email address for an active account with an unusable password (research R10 "Unverified")
- [X] T070 [US4] Show deactivated-account reasons and the licence shortfall (which disables Submit) in `web/src/history_import_preview.ts` and `web/templates/settings/history_import_preview.hbs`

**Checkpoint**: Accounts and roles after an import are exactly those the approved preview listed

---

## Phase 7: User Story 5 - Channels merge by name and people keep the access they had (Priority: P2)

**Goal**: Subscriptions bounded by the approved plan, the remaining conflict kinds, and the second-owner rule.

**Independent Test**: Import the channel fixture of quickstart scenario 3; verify merges, the created channel, subscriptions, and that nobody gained access to the private channel beyond what was approved.

### Implementation for User Story 5

- [X] T071 [US5] Extend channel planning in `zerver/lib/history_import/preview.py` with the `archived_match`, `invalid_name` and `case_duplicate` conflict kinds, adjusted unique `final_name` values, and `requires_second_owner` for a merge that would subscribe the creator to a private channel they cannot read (FR-037, FR-041; spec edge cases on channel names)
- [X] T072 [US5] Enforce the second-owner rule in `zerver/actions/history_imports.py` and `zerver/lib/history_import/access.py`: an owner's own submission of such a plan goes to `AWAITING_APPROVAL`, the creator cannot approve it, and the owner message goes to every owner except the creator (FR-041; contracts/rest-api.md capability table)
- [X] T073 [US5] Intersect the approved plan's channel access changes with the organization's current state before applying them in `zerver/lib/history_import/writer.py`: skip people deactivated in Zulip since approval, and return the import to `SETUP` with nothing written if a merge target has since been archived, renamed or changed privacy (research R4 layer 3; FR-027, FR-030)
- [X] T074 [US5] Add subscriptions in `zerver/lib/history_import/writer.py` with `bulk_add_subscriptions`: current source members who map to active accounts; for existing channels only the people in the approved plan's `new_subscriber_user_keys` and `guest_subscriptions`; `SUBSCRIPTION_ADDED` provenance rows; no Notification Bot subscription message (research R11; FR-040 to FR-042)
- [X] T075 [US5] Create `UserMessage` rows (`read`, never `mentioned`) for mapped source members in private channels with protected history, inside the message batch transaction in `zerver/lib/history_import/writer.py` (research R11)
- [X] T076 [US5] Add channel tests to `zerver/tests/test_history_import_preview.py`, `zerver/tests/test_history_import_api.py` and `zerver/tests/test_history_import_run.py` with a fixture in `zerver/tests/fixtures/history_import/`: Story 5 scenarios 1 to 6; merged channel settings unchanged; second-owner refusal; guests subscribed only where listed; a test pinning that `bulk_add_subscriptions` sends no subscription notice
- [X] T077 [US5] Show adjusted names, archived-match conflicts and the "needs a different owner's approval" state in `web/src/history_import_preview.ts`, `web/templates/settings/history_import_preview.hbs` and `web/templates/settings/history_import_page.hbs`

**Checkpoint**: Channel access after an import is exactly what the approved preview listed

---

## Phase 8: User Story 6 - Direct-message history comes along (Priority: P2)

**Goal**: Source direct and group direct messages land in the Zulip conversation among the same people, visible only to participants.

**Independent Test**: Import a 1:1 DM between two people with an existing Zulip conversation and a group DM among three without one; verify one conversation for the pair, a new one for the group, and no access for anyone else (quickstart scenario 9).

### Implementation for User Story 6

- [X] T078 [US6] Add the `direct_messages` section (`conversations`, `with_existing_zulip_messages`) and the direct-message retention warning to plan building in `zerver/lib/history_import/preview.py` (research R2, R12)
- [X] T079 [US6] Write direct messages in `zerver/lib/history_import/writer.py`: resolve the recipient for the mapped participants (`get_or_create_direct_message_group`, reusing an existing conversation), create `UserMessage` rows for participants only with `read` and `is_private`, and key provenance rows by conversation as in research R8 (FR-044, FR-046)
- [X] T080 [US6] Add direct-message tests to `zerver/tests/test_history_import_preview.py` and `zerver/tests/test_history_import_run.py` with a fixture in `zerver/tests/fixtures/history_import/`: Story 6 scenarios 2 and 3; for scenario 1, one conversation with imported messages after the existing ones, each keeping its original date (the documented limit of research R2); administrators and owners cannot see others' imported DMs
- [X] T081 [US6] Show the direct-message counts, including conversations that already have Zulip messages and how they will be ordered, in `web/src/history_import_preview.ts` and `web/templates/settings/history_import_preview.hbs`

**Checkpoint**: Direct-message history is imported for participants only

---

## Phase 9: User Story 7 - Files survive the source being shut down (Priority: P2)

**Goal**: Files referenced by imported messages are downloaded through the guarded session and stored as the sender's uploads; failures never fail the run and are listed.

**Independent Test**: Import an export referencing a vendor-hosted file, a file on another public host, a file at an internal address and a file that errors; the first two are stored and linked, the last two stay as links and are listed, and nothing is requested from the internal address (quickstart scenarios 5 and 6).

### Implementation for User Story 7

- [X] T082 [US7] Add the opt-in flag that makes the Slack converter queue files on hosts other than `files.slack.com` for deferred download in `zerver/data_import/slack.py`, default off, with a test in `zerver/tests/test_slack_importer.py` (research R1 change 3; FR-052)
- [X] T083 [US7] Implement the file download phase in `zerver/lib/history_import/files.py`: deferred requests minus excluded channels; `HISTORY_IMPORT_FILE_DOWNLOAD_PARALLELISM`, `_RETRIES` and `_TIMEOUT_SECONDS`; every request through the untrusted-destination session with no credentials (Graph-hosted content through the vendor session only when the host is Microsoft Graph); size checked against `MAX_FILE_UPLOAD_SIZE` while streaming, against the organization quota with `check_upload_within_quota`, and against the working-space bound; each failure recorded with sanitized URL and reason and logged (research R13; FR-051 to FR-057)
- [X] T084 [US7] Store downloaded files and link them in `zerver/lib/history_import/writer.py`: upload backend object plus `Attachment` (and `ImageAttachment` where applicable) owned by the mapped sender, attached to the message in its batch transaction, message content pointing at the Zulip copy, `ATTACHMENT` provenance rows; messages whose file failed keep the original link
- [X] T085 [US7] Run the file phase between conversion and writing in `zerver/lib/history_import/run.py` and add files imported and files not downloaded (sanitized URL, reason) to data-model.md `HistoryImport.summary`
- [X] T086 [US7] Add file tests to `zerver/tests/test_history_import_run.py` and `zerver/tests/test_history_import_outbound.py` with a fixture in `zerver/tests/fixtures/history_import/`: Story 7 scenarios 1 to 5; no request reaches loopback, link-local, private or metadata addresses directly, by name resolution or by redirect; allowlisted internal host downloaded (SC-012); no `Authorization` header to non-vendor hosts; oversize, erroring and over-quota files skipped and listed; attachment access follows the conversation
- [X] T087 [US7] List files that were not downloaded (host and path only, reason) on the import page in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_page.hbs`

**Checkpoint**: Imported files open from Zulip links with the source unreachable (SC-011)

---

## Phase 10: User Story 8 - Large archives by link, scheduled runs, progress and completion (Priority: P3)

**Goal**: Archive links read by range for the preview and fetched at run time, scheduled starts, progress by phase, completion and failure messages, and resume.

**Independent Test**: Create an import from a link with a scheduled start; replace the link with a fresh one for the same archive (preview, approval and schedule kept); replace it with a different archive (run refuses, returns to setup); let a run complete and check progress and the completion message (quickstart scenarios 4 and 7).

### Implementation for User Story 8

- [X] T088 [US8] Implement the seekable ranged zip reader over the untrusted-destination session and the link fingerprint (size, central directory digest, digests of entries read in full) in `zerver/lib/history_import/archive.py`, with tests in `zerver/tests/test_history_import_archive.py`, including a host that does not honor `Range` (research R4, R5; FR-009)
- [X] T089 [US8] Accept `archive_kind=link` in `POST /history_imports` and `archive_url` in `PATCH /history_imports/{id}` in `zerver/views/history_imports.py` and `zerver/actions/history_imports.py`: `https` only, no embedded credentials, destination check with nothing fetched on refusal; stored in data-model.md `HistoryImport.encrypted_archive_url` with `HistoryImport.archive_url_host` for display; replacing the link before `RUNNING` keeps preview, approval and schedule (FR-008, FR-010, FR-056; Story 8 scenarios 2 and 3)
- [X] T090 [US8] Build the preview for a linked archive from ranged reads in `zerver/lib/history_import/preview.py` and `zerver/lib/history_import/sources.py`: metadata entries only, message and date estimates from entry sizes and names or a bounded sample of the Mattermost `import.jsonl`, no local copy of the archive (research R5; SC-006)
- [X] T091 [US8] Add the archive download phase for links to `zerver/lib/history_import/run.py`: bounded by the working-space limit, verified against the link fingerprint; an unusable link writes nothing, returns the import to `APPROVED` with a failure note, keeps the approval and sends the "archive link could not be fetched" message with the host only (FR-026; Story 8 scenarios 4 and 6)
- [X] T092 [US8] Accept `scheduled_start` in `PATCH /history_imports/{id}` in `zerver/views/history_imports.py` (in the future; any state before `RUNNING`), writing data-model.md `HistoryImport.scheduled_start`, which the scheduler already honors (FR-022; Story 8 scenario 5)
- [X] T093 [US8] Record progress by phase with counts in data-model.md `HistoryImport.progress` from `zerver/lib/history_import/run.py`, `files.py` and `writer.py`, sending rate-limited `history_import` update events (FR-060)
- [X] T094 [US8] Send the "completed" and "failed" Notification Bot messages to the creator and active human owners from `zerver/actions/history_imports.py`, with the contents in contracts/notifications-and-events.md (FR-061, FR-062)
- [X] T095 [US8] Implement resume: the scheduler marks `RUNNING` imports with a stale data-model.md `HistoryImport.last_heartbeat` as `FAILED` and resumable in `zerver/management/commands/deliver_scheduled_history_imports.py`; `POST /history_imports/{id}/resume` in `zerver/views/history_imports.py` requires the approval to still be valid and moves the import to `QUEUED`; `zerver/lib/history_import/run.py` and `writer.py` skip everything already recorded by provenance key, continue from `last_written_batch`, and fetch and convert again when the working directory is missing (research R8; FR-062)
- [X] T096 [US8] Add tests to `zerver/tests/test_history_import_api.py` and `zerver/tests/test_history_import_run.py`: Story 8 scenarios 1 to 9; a worker killed during writing resumes to the same message, account, channel and file counts as a clean run; link and schedule changes refused once `RUNNING`; progress events rate-limited
- [X] T097 [US8] Add the archive link input to the start dialog and link replacement (write-only, host shown) and the schedule control to the import page in `web/src/history_import_start_dialog.ts`, `web/src/settings_history_imports.ts` and their templates in `web/templates/settings/`
- [X] T098 [US8] Show progress by phase with counts, the queued state, the scheduled time column and the Resume button in `web/src/settings_history_imports.ts`, `web/templates/settings/history_import_page.hbs` and `web/templates/settings/history_import_row.hbs`

**Checkpoint**: All user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, cross-cutting security tests, measurement and final validation

- [X] T099 [P] Write the help center article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` (after reading `docs/documentation/helpcenter.md`), including the ordering behavior of research R2, retention, and how new accounts sign in, and add it to the help center sidebar (FR-068)
- [X] T100 [P] Replace the advice to ask support to delete the organization with a link to the new article in `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx` and `import-from-microsoft-teams.mdx` (FR-068)
- [X] T101 [P] Document the `HISTORY_IMPORT_*` settings, the secret and the internal-destination allowlist in `zproject/prod_settings_template.py` and `docs/production/settings.md`
- [X] T102 [P] Add developer documentation `docs/subsystems/history-import.md` (lifecycle, plan as the boundary of a run, outbound sessions, provenance and resume) and link it from `docs/subsystems/index.md`
- [X] T103 Add a secrets-leak test to `zerver/tests/test_history_import_run.py` that runs a full upload import and a full link import and searches captured logs, client events, audit-log rows, queue events, API responses and Notification Bot messages for the fixture token, Graph credentials and link query string (plan.md "Risks": secrets leak)
- [X] T104 Close backend coverage gaps for `zerver/lib/history_import/`, `zerver/actions/history_imports.py`, `zerver/views/history_imports.py`, the two workers and the two management commands using `./tools/test-backend --coverage`
- [X] T105 Measure preview time, link setup time and run time on a large generated fixture against SC-003 and SC-006 and record the results in `specs/001-history-import/quickstart.md`; tune batch size and parallelism defaults in `zproject/default_settings.py` if needed
- [X] T106 Run the automated checks and scenarios 1 to 10 of `specs/001-history-import/quickstart.md`, including the unchanged existing importer suites (FR-069), `./tools/test-migrations`, `./tools/test-js-with-node` and the `visual-test` checks
- [X] T107 Go through the `/self-review` checklist and bring the eight open items in `specs/001-history-import/research.md` ("Open items for the PM and engineering lead") to maintainers before any pull request is opened, as plan.md's flagged "pause for discussion" gate requires

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US2 Preview (Phase 3)**: Depends on Foundational
- **US3 Approval (Phase 4)**: Depends on US2 (approval is of a plan digest)
- **US1 Run (Phase 5)**: Depends on US2 and US3 (a run executes an approved plan and is started by the scheduler)
- **US4, US5, US6, US7 (Phases 6 to 9)**: Each depends on US1; independent of one another
- **US8 (Phase 10)**: Depends on US1; its file-progress and summary counts build on US7 where US7 is present
- **Polish (Phase 11)**: Depends on all stories being delivered

### User Story Dependencies

```text
Setup → Foundational → US2 → US3 → US1 ─┬─→ US4 ─┐
                                        ├─→ US5 ─┤
                                        ├─→ US6 ─┼─→ Polish
                                        ├─→ US7 ─┤
                                        └─→ US8 ─┘
```

The stories are not fully independent, and this is inherent in the feature: the spec defines Story 1 as running "after the import has been previewed and approved (Stories 2 and 3)". Story 3 scenarios 5 to 7 are implemented by T050, T051, T057 and T058 and can only be verified once Phase 5 is complete.

### Within Each User Story

- Converter and model changes before `zerver/lib/history_import/` logic
- Library logic before actions, actions before views, views before web UI
- Tests land in the same commit as the code they cover
- Tasks touching the same file (`writer.py`, `preview.py`, `actions/history_imports.py`, `views/history_imports.py`, `settings_history_imports.ts`) run in sequence

### Parallel Opportunities

- Phase 1: T002, T003, T004 alongside T001
- Phase 2: T006 and T008 alongside T005; T009 and T013 alongside T010; T019 alongside T017; T029 once T023 has landed; the permission setting (T014 to T016) alongside the models (T017 to T020)
- US2: T033, T034, T035 together
- After US1: US4, US5, US6 and US7 can be staffed in parallel, coordinating edits to `writer.py` and `preview.py`
- Polish: T099 to T102 together

---

## Parallel Example: User Story 2

```bash
# Launch the three converter metadata scans together:
Task: "Add a metadata scan entry point to zerver/data_import/slack.py"
Task: "Add the same metadata scan entry point to zerver/data_import/mattermost.py"
Task: "Add the same metadata scan entry point to zerver/data_import/microsoft_teams.py"
```

## Parallel Example: Foundational

```bash
# Independent prep refactors and primitives:
Task: "Make outbound HTTP in the Teams converter injectable in zerver/data_import/microsoft_teams.py"
Task: "Factor the user-creation core out of do_create_user in zerver/actions/create_user.py"
Task: "Implement AES-GCM encrypt/decrypt in zerver/lib/history_import/secrets.py"
Task: "Implement the safe zip extractor in zerver/lib/history_import/archive.py"
```

---

## Implementation Strategy

### MVP First (the three P1 stories)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3 (US2), Phase 4 (US3) and Phase 5 (US1)
4. **STOP and VALIDATE**: quickstart scenario 1 end to end with an uploaded archive
5. The MVP is all three P1 stories, not Story 1 alone: a run without preview and owner approval would create accounts, raise roles and open channels with no review, which the spec rules out. In the MVP, people are matched or created and role changes are listed but not yet applied, channels are created and merged but nobody is subscribed by the import, direct messages and files are not imported, and only uploads are accepted. Keep `HISTORY_IMPORT_ENABLED` off outside development until the P2 stories land.

### Incremental Delivery

Each step is a pull request series that is mergeable with the feature off (plan.md "Delivery order"):

1. Prep refactors (T005 to T008)
2. Outbound sessions and archive handling (T009 to T013), reviewed on their own as security-sensitive
3. Permission setting (T014 to T016)
4. Models, lifecycle, base API, tus branch, events, panel (T017 to T032)
5. US2 → US3 → US1 (MVP)
6. US4, US5, US6, US7, then US8
7. Polish

### Parallel Team Strategy

1. One developer takes the converter and user-creation prep refactors, one the security primitives, one the permission setting; then the models and API together.
2. US2, US3 and US1 are sequential on the backend; the web UI for each can proceed alongside once its endpoints are specified in contracts/rest-api.md.
3. After US1: one developer each on US4 + US5 (people and channels share plan logic), US6, US7, US8.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- FR-045's interleaving of imported messages with existing ones in the same conversation is knowingly not delivered (research R2, plan.md "Complexity Tracking"); T039, T078, T080, T081 and T099 make the actual behavior visible and tested. This needs a product decision before launch.
- Decisions made while generating these tasks, with nobody available to confirm them:
  - Tests are included alongside implementation (see **Tests** above).
  - The P1 stories are ordered US2, US3, US1, and the MVP is all three.
  - Create, list, detail, cancel and the settings panel shell are Foundational although they cover Story 1 scenarios 1, 6 and 7, because every story needs them.
  - `test_history_import_secrets.py` is added beyond the test modules named in plan.md.
  - "Owners told" when a due import cannot start (T051) is sent once per reason, using `HistoryImport.failure_reason` as the note, so the scheduler does not repeat the message on every pass.
  - Run-time integrity checks (T057, T058) are placed in Story 1's phase, where the run is built, although their acceptance scenarios are in Story 3.
- plan.md's "pause for discussion" gate is flagged, not waived: this feature is security-sensitive, adds migrations and a new API. T107 exists so that review happens before anything is proposed for merging.
- Follow `AGENTS.md` commit discipline and use the `commit-message` skill for every commit.
- Decisions made while implementing these tasks (`/speckit-implement`), with nobody available to confirm them:
  - **People.** Bots, people deleted in the source, people who appear only as message senders, and people whose address is a duplicate, belongs to a Zulip bot, is invalid or is not permitted by the organization's rules all get deactivated non-bot accounts, with a role of Member or Guest only. When the address itself cannot be used (duplicate, bot's address, invalid) the account gets the placeholder address `imported-<hash>@<fake email domain>`. The Slack converter merges people who share an address, so `duplicate_email` only arises for the other sources. An export whose addresses the converters reject outright fails at preview with a message naming them.
  - **Roles.** Roles are only raised, never lowered, and only for accounts that are active on both sides; new active accounts above Member are listed with the role changes.
  - **Bots as import managers.** A bot is an import manager only through `can_import_history_group` (including by role-based system groups); it is never an approver.
  - **Channels.** Archived source channels are imported as ordinary channels. `invalid_name` and `case_duplicate` names are adjusted automatically and do not block; `privacy_mismatch`, `private_involved` and `archived_match` need a decision, and an archived Zulip channel can only be imported separately or excluded. Merging into a private channel requires the person choosing it to be subscribed to that channel. Administrators see the existence of every private channel in a preview, as elsewhere in Zulip; other import managers see only "name taken".
  - **Mattermost.** Exports with more than one team are refused at preview. Files come from inside the archive.
  - **Direct messages.** All direct messages use `DirectMessageGroup`, as this version of Zulip does for one-to-one conversations too.
  - **Ordering (FR-045).** Imported messages get new, ascending message IDs in date order; a resumed run allocates a new block for the remaining messages. Interleaving with existing messages is not delivered (see above).
  - **Approval.** `approved_by` is `SET_NULL`, so the database check constraint allows an approved import without an approver; the scheduler gate treats that as an invalid approval. An owner who created an import that needs a second owner can cancel it but not approve or decline it. Cancelling is not offered for a failed import.
  - **Scheduler.** One pass every 10 seconds. A run with no heartbeat for 2 hours is marked failed and resumable. A gate failure is told once per reason via `HistoryImport.failure_reason`. An archive link that cannot be fetched leaves the import approved with `failure_reason="archive_link_unusable"` until the link is replaced. The number of `history_import_run` worker processes follows the existing `history_import_run_workers` setting in `zulip.conf` (puppet cannot read `HISTORY_IMPORT_MAX_CONCURRENT_RUNS`); the production documentation says to set both.
  - **Resume.** A resumed run whose working directory is intact reuses the conversion made when the run started; otherwise the source is read again and checked. If a resumed run that has already written something no longer matches the approval, it fails and stays resumable instead of returning to setup, because what was written cannot be taken back.
  - **API.** `PATCH /history_imports/{id}` applies all of its changes or none. `scheduled_start` uses the internal sentinel `-1` for "not given". Credentials of the wrong kind for the import's source are refused. `microsoft_graph_credentials` is `{"api_token": ...}`. The `history_import` event is not part of `/register` state. An invalid or foreign import ID gives HTTP 404.
  - **Storage.** Both new tables are in `NON_EXPORTED_TABLES`. `HISTORY_IMPORT_MAX_WORKING_SPACE_MB` defaults to 20 GiB. Uploads use `MAX_WEB_DATA_IMPORT_SIZE_MB`, which is 0 on self-hosted servers by default, so those servers offer links only until it is raised. Files are uploaded before the batch transaction and claimed inside it; a file that could not be downloaded leaves a link to its source URL without the query string.
  - **T055** needed no change: `allocate_ids` and the other helpers the writer uses are importable from `zerver/lib/import_realm.py` as they are.
  - **T056**: `tools/tests/test_check_rabbitmq_queue.py` gained a case for a long run with another import waiting.
  - **T104**: after the tests added here, the remaining uncovered lines are mostly in code run by the file download thread pool (which the coverage tool does not trace), the Microsoft Graph file path, custom emoji download failures and a few defensive branches; see the completion report.
  - **T105**: measured with a generated 50,000-message Mattermost export; results and what was not measured are in `quickstart.md`.
  - **T106**: backend suites, migration tests, the node suite and lint were run; the quickstart scenarios were exercised through automated tests, not by hand in a browser.
  - **T107**: the self-review found nothing that changes the plan's "pause for discussion" gate. The eight open items in research.md still need to go to maintainers; nothing was posted anywhere, and no pull request was opened.
