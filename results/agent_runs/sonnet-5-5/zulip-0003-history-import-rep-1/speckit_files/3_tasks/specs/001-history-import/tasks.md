---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, events-and-messages.md, settings.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but AGENTS.md requires tests with every server change (~98% coverage) and plan.md lists the test modules. Within a story, write each test task before the implementation it covers and confirm it fails first.

**Organization**: Tasks are grouped by user story. Zulip commit discipline applies: each task (or small group) should become a minimal, self-contained commit that passes `./tools/lint` and its tests; prep refactors and file moves stay in separate commits (research.md R12).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story (US1–US7) from spec.md
- All paths are relative to the repository root

## Path Conventions

Single Django monorepo (see plan.md "Project Structure"): `zerver/{models,actions,views,lib/history_import,worker}`, `zerver/tests`, `web/{src,templates,styles,tests}`, `starlight_help/src/content/docs`, `docs/`, `puppet/`, `analytics/`.

## Pause-and-discuss gates (from plan.md Complexity Tracking)

Maintainer review is required before starting: **T015** (R6 credential storage), **T013–T014** (R4 egress policy), **T031** (R1 message-id displacement; fallback is append-with-new-ids, which needs a spec change). Database migrations (T006–T011) also need discussion per AGENTS.md.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, secrets and package skeleton.

- [ ] T001 Add `HISTORY_IMPORT_*` server settings (ENABLED, ENABLED_REALM_SUBDOMAINS, ALLOWED_PRIVATE_HOSTS, MAX_CONCURRENT_PER_SERVER, FILE_DOWNLOAD_PARALLELISM, FILE_TIMEOUT_SECONDS, FILE_RETRIES, BATCH_SIZE, UNSUBMITTED_EXPIRY_DAYS) with defaults per contracts/settings.md in `zproject/default_settings.py`; enable the feature for development in `zproject/dev_settings.py`
- [ ] T002 [P] Add the `history_import_credentials_key` secret: generate it in `scripts/setup/generate_secrets.py`, set a dev value in `zproject/dev-secrets.conf`, and load it as `HISTORY_IMPORT_CREDENTIALS_KEY` in `zproject/computed_settings.py`
- [ ] T003 [P] Create the package skeleton `zerver/lib/history_import/__init__.py` and the `zulip.history_import` logger with a redaction filter (strips `Authorization` values, tokens and URL query strings) in `zerver/lib/history_import/logging.py`, with tests in `zerver/tests/test_history_import_logging.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Behavior-preserving prep refactors, data model, fetch layer, credentials, permissions, queue plumbing. No user story can start before this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Prep refactors (no behavior change, separate commits)

- [ ] T004 Inject a fetcher/session (default = current behavior) into the Slack and Teams converters so credentials and downloads go through a caller-supplied fetcher, in `zerver/data_import/slack.py`, `zerver/data_import/microsoft_teams.py` and `zerver/data_import/import_util.py`; existing converter tests in `zerver/tests/test_slack_importer.py` and `zerver/tests/test_microsoft_teams_importer.py` must pass unchanged (FR-037)
- [ ] T005 [P] Extract reusable id-remap and bulk-insert helpers (`allocate_ids`, `re_map_foreign_keys`, `bulk_import_model`, `bulk_import_user_message_data`, `fix_upload_links`) from `zerver/lib/import_realm.py` so the merge writer can reuse them; no behavior change, covered by `zerver/tests/test_import_export.py`

### Data model

- [ ] T006 Add `RealmHistoryImport` with every field, enum, index and constraint from data-model.md in `zerver/models/history_imports.py`, citing `data-model.md` fields `RealmHistoryImport.source`, `RealmHistoryImport.status`, `RealmHistoryImport.archive_kind`, `RealmHistoryImport.phase`, `RealmHistoryImport.archive_url`, `RealmHistoryImport.archive_fingerprint`, `RealmHistoryImport.credentials_ciphertext`, `RealmHistoryImport.excluded_channels`, `RealmHistoryImport.batches_completed` and `RealmHistoryImport.scheduled_start` for their types, nullability, defaults and validation rules; export the model from `zerver/models/__init__.py`
- [ ] T007 [P] Add `HistoryImportMessageIdMap` per data-model.md in `zerver/models/history_imports.py`, citing `HistoryImportMessageIdMap.old_message_id` (indexed, unique per realm) and `HistoryImportMessageIdMap.new_message_id`
- [ ] T008 [P] Add the `HISTORY_IMPORT_CREATED/SUBMITTED/APPROVED/DECLINED/STARTED/COMPLETED/FAILED/CANCELLED` `AuditLogEventType` values (next free realm-range numbers) in `zerver/models/realm_audit_logs.py`
- [ ] T009 Add the `can_import_history_group` realm group setting (default system group Administrators; allowed groups per research R9; citing `data-model.md` `Realm.can_import_history_group`) to `Realm.REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py` and to the realm-creation / default-group helpers wherever `can_set_delete_message_policy_group` is wired (find with `git grep can_set_delete_message_policy_group`; backend files only)
- [ ] T010 Add the realm group setting to the server-side event/state plumbing: `zerver/lib/event_types.py`, `zerver/lib/events.py`, `zerver/actions/realm_settings.py`, and owners-only update handling in `zerver/views/realm.py`
- [ ] T011 Generate the migrations (new tables, partial unique index for one `RUNNING` per realm, dispatcher and expiry indexes, `Realm.can_import_history_group` column with system-group default backfill) in `zerver/migrations/`, following `docs/subsystems/schema-migrations.md`
- [ ] T012 [P] Add model/constraint tests (one running import per realm, credentials field excluded from default listing queries, group setting default and owners-only edit) in `zerver/tests/test_history_import_models.py`

### Fetch layer and credentials (security-sensitive; maintainer review first)

- [ ] T013 [P] Write failing tests for the host policy first in `zerver/tests/test_history_import_safe_http.py`: loopback, link-local/metadata, unspecified/multicast, Zulip-internal addresses always refused (including via redirect hops and DNS rebinding); RFC1918/ULA allowed only via `HISTORY_IMPORT_ALLOWED_PRIVATE_HOSTS`; non-https archive links refused; credentials sent only to provider hosts and stripped on cross-host redirects (FR-027, FR-029)
- [ ] T014 Implement `zerver/lib/history_import/safe_http.py`: resolve DNS, validate and pin the IP, follow redirects manually with a cap and re-validation per hop, per-source `provider_hosts` credential scoping, per-file 120 s timeout and 3 retries with backoff, public hosts via `OutgoingSession`
- [ ] T015 [P] Write failing tests in `zerver/tests/test_history_import_credentials.py` for AES-GCM encrypt/decrypt with AAD = import id, redaction in logs and serializers, and nulling on terminal states; then implement `zerver/lib/history_import/credentials.py` (HKDF-derived key from `HISTORY_IMPORT_CREDENTIALS_KEY`) citing `data-model.md` `RealmHistoryImport.credentials_ciphertext`
- [ ] T016 Wire the guarded fetcher from T014 into the converters through the injection points from T004, in `zerver/lib/history_import/converters.py` (a thin per-source adapter exposing convert, `provider_hosts` and `read_preview_inputs()`), with tests in `zerver/tests/test_history_import_sources.py` asserting the legacy flow is untouched

### Permissions and plumbing

- [ ] T017 [P] Implement `zerver/lib/history_import/permissions.py`: feature gate (`HISTORY_IMPORT_ENABLED` plus `HISTORY_IMPORT_ENABLED_REALM_SUBDOMAINS`), manager check (owner or member of `can_import_history_group`; guests and deactivated users never), own-import checks per the permission matrix; tests in `zerver/tests/test_history_import_permissions.py` covering owner / group-member admin / group-member non-admin / non-member / guest / deactivated / disabled
- [ ] T018 [P] Add `JsonableError` subclasses for the error codes in contracts/rest-api.md (`HISTORY_IMPORT_DISABLED`, `_INVALID_STATE`, `_ALREADY_DECIDED`, …) in `zerver/lib/exceptions.py`
- [ ] T019 Register the `history_import` queue and `zerver/worker/history_import.py` skeleton (events `history_import_preview` and `history_import_run`; idempotent, id-only payloads) in `zerver/worker/` queue registration and `zerver/lib/queue.py`; add the supervisor entries for the worker and for `dispatch_history_imports` under `puppet/zulip/`; update `docs/subsystems/queuing.md`
- [ ] T020 [P] Add an empty-shell `zerver/actions/history_imports.py` with the shared helpers every story uses: serialize an import to the "Import object" (masked `archive_url_masked`, `has_credentials`; never credentials), `send_event_on_commit` of the `history_import` event to owners and group members, and `RealmAuditLog` writing; tests in `zerver/tests/test_history_import_actions.py`
- [ ] T021 [P] Define the `history_import` event schema in `zerver/lib/event_types.py` and include `history_imports` in `/register` state for qualifying users (`fetch_event_types=["history_import"]`) in `zerver/lib/events.py`

**Checkpoint**: Foundation ready — user story work can begin.

---

## Phase 3: User Story 1 - Import a legacy workspace's history into my existing organization (Priority: P1) 🎯 MVP

**Goal**: An owner creates, submits and runs an import from Slack, Mattermost or Teams; legacy channels, DMs, people and messages are merged into the live realm chronologically, without notifications.

**Independent Test**: With a realm that already has channels/members/messages, create an import per source, put it in `approved` state (the preview step arrives in US2; tests may set the status directly), run it through the worker, and verify spec US1 scenarios 1–8 (no new realm, merge into `#design`, created channels, chronological order, threads, DM merge, no notifications/unreads/Mentions/edit history, reactions/emoji).

### Tests for User Story 1

- [ ] T022 [P] [US1] Matching tests (channel name case-insensitive merge, privacy-safe create, DM conversation reuse, bot handling, source-user → account basics) in `zerver/tests/test_history_import_matching.py`
- [ ] T023 [P] [US1] Writer tests in `zerver/tests/test_history_import_writer.py`: batches of `HISTORY_IMPORT_BATCH_SIZE`, checkpoint committed with each batch, resume without duplicates, no `UserMessage` unread/mention flags, no edit history, search index populated, reactions/pins/stars and custom emoji (existing realm emoji wins)
- [ ] T024 [P] [US1] Ordering tests in `zerver/tests/test_history_import_ordering.py` (R1): imported messages older than, newer than and interleaved with existing ones; displaced messages keep read state; `HistoryImportMessageIdMap` resolves old permalinks and `near`/`anchor`; a test enumerating `Message._meta.related_objects` that fails when a new FK is not covered
- [ ] T025 [P] [US1] Create/submit endpoint tests (owner path: upload archive, `submit` → `approved`, no approval needed; realm isolation → 404) in `zerver/tests/test_history_import_views.py`
- [ ] T026 [P] [US1] End-to-end run per source using existing fixtures (Slack, Mattermost, Teams) asserting scenarios 1–8 and that existing content is untouched, in `zerver/tests/test_history_import_sources.py`

### Implementation for User Story 1

- [ ] T027 [US1] Implement channel and DM-conversation matching (`Stream` `name__iexact`, private-source-never-into-non-private, created private channels get a distinguishable, de-duplicated name; `Recipient` reuse for the same user set) in `zerver/lib/history_import/matching.py` (R3, FR-018, FR-021)
- [ ] T028 [US1] Implement basic person mapping (match by `delivery_email`, case-insensitive; otherwise a new passwordless account with no invitation email; bots never matched) in `zerver/lib/history_import/matching.py` (FR-014, FR-015); role/deactivation rules are completed in US4
- [ ] T029 [US1] Run the existing converters into a temp directory from the worker (`CONVERTING` phase) via `zerver/lib/history_import/converters.py`; thread-to-topic rules reused, non-thread messages to `imported from <source>` (FR-020)
- [ ] T030 [US1] Implement the batched merge writer in `zerver/lib/history_import/writer.py`: direct `Message`/`UserMessage` writes (R2), all read, mention flags cleared, no edit history, no notification queue events, `Stream.first_message_id` and denormalized fields maintained, search vector populated, reactions/emoji/pins/stars (FR-022–FR-025)
- [ ] T031 [US1] Implement chronological placement with id displacement and `HistoryImportMessageIdMap` writes inside each batch transaction under a realm-scoped advisory lock in `zerver/lib/history_import/writer.py` (R1); **blocked on the R1 maintainer sign-off**
- [ ] T032 [US1] Resolve displaced ids in narrow/anchor/permalink handling (`near`, `id` operators, `anchor`) in `zerver/lib/narrow.py`, `zerver/lib/message.py` and the web permalink path as discovered by `git grep` (R1 step 3)
- [ ] T033 [US1] Implement the run orchestration in `zerver/worker/history_import.py`: lock and re-read status/checkpoint under `SELECT … FOR UPDATE`, phases `downloading_archive → converting → downloading_files → writing`, resume from `RealmHistoryImport.batches_completed`, terminal-state cleanup of the archive, temp dir and credentials, sanitized failure handling (R7, FR-025)
- [ ] T034 [US1] Implement `create_history_import` and `submit_history_import` (owner path → `approved`) in `zerver/actions/history_imports.py`, plus `POST /json/history_imports`, `POST /json/history_imports/{id}/submit` and `GET /json/history_imports[/{id}]` in `zerver/views/history_imports.py`, routed in `zproject/urls.py`; audit log `CREATED`/`SUBMITTED` (FR-033); `archive_url` must be `https` and `archive_upload_path` within `MAX_WEB_DATA_IMPORT_SIZE_MB`
- [ ] T035 [US1] Send a `history_import` event on completion that causes web clients to show the standard reload hint, in `zerver/actions/history_imports.py` and `web/src/server_events_dispatch.js` (events-and-messages.md; use an existing mechanism if one suffices)

**Checkpoint**: US1 complete — an owner-run import merges history for all three sources.

---

## Phase 4: User Story 2 - Preview the import and exclude channels before committing (Priority: P1)

**Goal**: A background preview shows what will happen and lets the manager exclude channels.

**Independent Test**: Create an import from a known archive, verify every preview number and list against the archive and live realm; exclude a channel and verify it is skipped; verify actionable errors for bad archives/credentials without creating a new import.

### Tests for User Story 2

- [ ] T036 [P] [US2] Remote archive tests (range-request zip reader, stream fallback without `Accept-Ranges`, fingerprint equality for the same archive and difference for a changed one) in `zerver/tests/test_history_import_remote_archive.py`
- [ ] T037 [P] [US2] Preview tests (channels to create, merges shown as `#design → existing #design`, people matched/new active/new deactivated, volume and date range, private-kept-separate, role promotions, duplicate detection, retention warnings) in `zerver/tests/test_history_import_preview.py`
- [ ] T038 [P] [US2] Setup-error tests (unreadable archive, wrong source format, invalid credentials, expired link, blocked host; correctable on the same import via `PATCH`) and exclusion tests in `zerver/tests/test_history_import_views.py`

### Implementation for User Story 2

- [ ] T039 [US2] Implement `zerver/lib/history_import/remote_archive.py` (seekable HTTP-range reader over `safe_http`, temp-stream fallback deleted afterwards, sha256 archive fingerprint per R5) citing `data-model.md` `RealmHistoryImport.archive_fingerprint`
- [ ] T040 [US2] Add per-source `read_preview_inputs()` adapters (Slack, Mattermost, Teams) and credential validation at setup in `zerver/lib/history_import/converters.py` (FR-002)
- [ ] T041 [US2] Implement `zerver/lib/history_import/preview.py` (build the Preview object defined in data-model.md from converter output and the live realm using the same functions as `matching.py`; includes `source_identifier` duplicate detection per R13 and `displaced_existing_messages`) and the `history_import_preview` queue handler in `zerver/worker/history_import.py`, moving the import `previewing → ready` or leaving it with an `error`
- [ ] T042 [US2] Send the "Preview ready" Notification Bot DM to the manager (translated with `override_language`) in `zerver/actions/history_imports.py`
- [ ] T043 [US2] Implement `PATCH /json/history_imports/{id}` for `excluded_channels` and credential fixes (statuses per data-model.md validation rules) and honor exclusions in matching/writer/files (memberships, messages and files skipped) in `zerver/views/history_imports.py`, `zerver/actions/history_imports.py`, `zerver/lib/history_import/writer.py`
- [ ] T044 [US2] Require `confirm_duplicate=true` on submit when `preview.duplicate_of` is set (`HISTORY_IMPORT_DUPLICATE_NOT_CONFIRMED`) in `zerver/actions/history_imports.py`

**Checkpoint**: US1 + US2 work; a created import now reaches `ready` on its own.

---

## Phase 5: User Story 3 - Owner approval and scheduled start (Priority: P1)

**Goal**: Non-owner submissions require owner approval; approved imports start unattended at a scheduled time within capacity.

**Independent Test**: As a non-owner administrator in the import-manager group, submit; verify owner DMs, owner-only first-wins decisions, scheduled unattended start, and the update-link and past-schedule rules.

### Tests for User Story 3

- [ ] T045 [P] [US3] Approval tests (non-owner submit → `awaiting_approval` and DM to every active owner; owner submit needs none; approve/decline owner-only; second decision → `409`/`HISTORY_IMPORT_ALREADY_DECIDED` with the existing decision; approval survives owner/manager permission loss) in `zerver/tests/test_history_import_views.py`
- [ ] T046 [P] [US3] Schedule and update-link tests (change time keeps approval; same-fingerprint link keeps preview/approval; different fingerprint → `previewing` and approval cleared; approval after `scheduled_start` sets `needs_new_schedule` and DMs the manager; cancel rules; `retry`) in `zerver/tests/test_history_import_views.py`
- [ ] T047 [P] [US3] Dispatcher tests (≤2 running per server, ≤1 per realm, `SKIP LOCKED`, due scheduled starts, start-when-approved, `needs_new_schedule` ignored, disabled feature starts nothing, 30-day expiry deletes archive and credentials and DMs the manager, restart safety, queue positions) in `zerver/tests/test_history_import_dispatcher.py`

### Implementation for User Story 3

- [ ] T048 [US3] Implement `approve`, `decline` (conditional `UPDATE … WHERE status='awaiting_approval'`, record approver and `decision_time`), non-owner `submit → awaiting_approval`, and `cancel`, with audit log entries, in `zerver/actions/history_imports.py`; endpoints `POST …/{id}/approve|decline|cancel` in `zerver/views/history_imports.py`
- [ ] T049 [US3] Send the approval-request DM (preview summary, explicit role promotions and new owners/administrators, Approve/Decline link `/#organization/history-import/<id>` which changes nothing), the decision DM to the manager, and the "approval arrived after scheduled time" DM in `zerver/actions/history_imports.py`
- [ ] T050 [US3] Implement scheduling and **Update link** in `PATCH /json/history_imports/{id}`: `scheduled_start` must be in the future, `start_when_approved`, fingerprint comparison from T039, revert to `previewing` on mismatch, in `zerver/actions/history_imports.py` and `zerver/views/history_imports.py`
- [ ] T051 [US3] Implement `retry` (`failed → approved`, resume at `batches_completed`) in `zerver/actions/history_imports.py` and `zerver/views/history_imports.py`
- [ ] T052 [US3] Implement the supervised poller `zerver/management/commands/dispatch_history_imports.py` (start due approved imports under capacity, expire stale imports per `HISTORY_IMPORT_UNSUBMITTED_EXPIRY_DAYS`, compute queue position), modelled on `deliver_scheduled_messages`

**Checkpoint**: US1–US3 deliver the full P1 workflow.

---

## Phase 6: User Story 4 - People are matched safely and keep their access (Priority: P2)

**Goal**: Safe person matching, role promotion rules and membership rules that never reactivate or widen access.

**Independent Test**: Run an import against a realm with deactivated users, a guest and a private channel and verify the US4 scenarios and SC-006.

### Tests for User Story 4

- [ ] T053 [P] [US4] Matching-rule tests: hidden-email match via `delivery_email`; matched account keeps name/avatar/timezone/settings; deactivated account stays deactivated, unchanged and unsubscribed but still authors messages; source-deactivated unmatched person → deactivated new account, never promotes; higher-of role using the spec's role table for all three sources; placeholders for missing or `email_allowed_for_realm`-disallowed emails; bots never email-matched in `zerver/tests/test_history_import_matching.py`
- [ ] T054 [P] [US4] Membership tests (public merge subscribes active members only; private merge subscribes nobody new and reports the unsubscribed count; created channels subscribe members; owner promotion appears in preview and approval DM; audit rows with `history_import_id` and `acting_user=None`) in `zerver/tests/test_history_import_matching.py` and `zerver/tests/test_history_import_sources.py`

### Implementation for User Story 4

- [ ] T055 [US4] Complete person mapping rules in `zerver/lib/history_import/matching.py`: role table and higher-of rule (FR-016), deactivated handling, placeholder accounts, re-evaluation against the live realm at run start (shared with preview)
- [ ] T056 [US4] Implement subscription decisions (active members only; existing private channels gain no subscribers) in `zerver/lib/history_import/matching.py` and `zerver/lib/history_import/writer.py` (FR-019)
- [ ] T057 [US4] Write `USER_CREATED`, `USER_ROLE_CHANGED` and `SUBSCRIPTION_CREATED` audit rows with `acting_user=None` and `extra_data["history_import_id"]` in `zerver/lib/history_import/writer.py` (FR-017)
- [ ] T058 [US4] Add `role_changes`, `new_owners_or_admins`, `private_merge_unsubscribed_members`, `people.placeholders` and seat-impact `new_active_accounts` to the preview in `zerver/lib/history_import/preview.py`, and the role-promotion section of the approval DM from T049

**Checkpoint**: People and access rules verified across all sources.

---

## Phase 7: User Story 5 - Files are preserved in Zulip (Priority: P2)

**Goal**: Files are copied into Zulip as uploads owned by the sender, with scoped credentials and guarded egress, and failures never fail the run.

**Independent Test**: Import an export with files on the provider host and on a customer host; make some unavailable, oversized or over storage limit; verify uploads, link rewriting, credential scoping and the failure list.

### Tests for User Story 5

- [ ] T059 [P] [US5] File tests in `zerver/tests/test_history_import_files.py`: upload owned by sender with channel/conversation visibility, token only sent to provider hosts (recording test server), customer-hosted files downloaded, retries and timeout, 8-way parallelism, failure/too-large/over-storage keeps the original link and is listed without query string
- [ ] T060 [P] [US5] Egress tests through the full run (archive and file URLs at loopback, `169.254.169.254`, redirects to either, an allowlisted private host) in `zerver/tests/test_history_import_safe_http.py`

### Implementation for User Story 5

- [ ] T061 [US5] Implement `zerver/lib/history_import/files.py`: parallel download (`HISTORY_IMPORT_FILE_DOWNLOAD_PARALLELISM`) through `safe_http`, size and storage limit checks, upload creation via `zerver/lib/upload`, message link rewriting with `fix_upload_links`
- [ ] T062 [US5] Integrate the `DOWNLOADING_FILES` phase into the run in `zerver/worker/history_import.py`, recording failures for the summary without failing the run (FR-030)

**Checkpoint**: Files verified; SC-007 satisfied.

---

## Phase 8: User Story 6 - Follow progress and receive a summary (Priority: P3)

**Goal**: Visible progress, completion/failure notifications, an optional manual announcement, audit and analytics.

**Independent Test**: Run an import and verify phase progress and queue position in events, the completion DM, the failure DM on a forced failure, retry without duplicates, and the announce action.

### Tests for User Story 6

- [ ] T063 [P] [US6] Tests for throttled progress events (≤1/s), queue position, completion DM to the manager and all owners, failure DM with sanitized reason and what was written, announce endpoint (never automatic), audit entries per transition, and analytics counts in `zerver/tests/test_history_import_worker.py` and `analytics/tests/test_counts.py`

### Implementation for User Story 6

- [ ] T064 [US6] Implement progress tracking (`RealmHistoryImport.phase`, `progress` JSON, throttled `history_import` events) in `zerver/worker/history_import.py` and `zerver/actions/history_imports.py`
- [ ] T065 [P] [US6] Implement `zerver/lib/history_import/summary.py` (Summary object per data-model.md) and the completion/failure DMs in `zerver/actions/history_imports.py`
- [ ] T066 [US6] Implement `POST /json/history_imports/{id}/announce` (`channel_id`, `topic`, optional `content`) in `zerver/actions/history_imports.py` and `zerver/views/history_imports.py`
- [ ] T067 [P] [US6] Add the `history_imports_started::day`, `history_imports_completed::day` and `history_import_messages::day` logging CountStats in `analytics/lib/counts.py` and write them from the run (FR-034); add an operator note on duration/failure-reason queries in `docs/production/`
- [ ] T068 [US6] Add `STARTED`/`COMPLETED`/`FAILED` audit entries with summary counts and ensure run logs record phase timings and converter warnings without secrets in `zerver/worker/history_import.py`

**Checkpoint**: Progress and notifications verified.

---

## Phase 9: User Story 7 - Configuration, permissions and web UI (Priority: P3)

**Goal**: The group setting UI, the Import history page and documentation, gated by feature flag and permissions.

**Independent Test**: As owner and administrator, change the group setting (owner only) and verify page and action access for owner, group member, non-member and with the feature disabled; check help-center links.

### Tests for User Story 7

- [ ] T069 [P] [US7] Backend permission-matrix tests across every endpoint (rest-api.md "Authorization checklist"), plus `PATCH /realm` owner-only change of `can_import_history_group`, in `zerver/tests/test_history_import_views.py` and `zerver/tests/test_realm.py`
- [ ] T070 [P] [US7] Node tests in `web/tests/settings_history_import.test.cjs`, with `web/tests/lib/example_realm.cjs` and `web/tests/lib/example_settings.cjs` updated; run `./tools/test-js-with-node`
- [ ] T071 [P] [US7] Puppeteer test of the Import history page, group-setting dropdown and start-import flow in `web/e2e-tests/`

### Implementation for User Story 7

- [ ] T072 [US7] Add **Who can import history** to Organization permissions: `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_components.ts`, `web/src/settings_org.ts`, `web/src/settings_config.ts`, `web/src/group_permission_settings.ts`, `web/src/state_data.ts`, `web/src/server_events_dispatch.js` (touchpoints per research R9)
- [ ] T073 [US7] Add the **Import history** section (visible only to qualifying users when the feature is enabled) in `web/src/admin.ts`, `web/src/settings_history_import.ts`, `web/templates/settings/history_import_admin.hbs`, `web/templates/settings/history_import_row.hbs` and `web/styles/settings.css`, laid out like Export organization (FR-001): list with status, started by, approved by, scheduled time in the viewer's time zone
- [ ] T074 [US7] Implement the **Start import** multi-step flow (source, archive upload via tusd or https link, credentials, preview, exclude channels, schedule/submit), masked links (FR-006), **Update link**, cancel, retry, announce, and Approve/Decline for owners on `/#organization/history-import/<id>`, in `web/src/settings_history_import.ts` and its templates; progress and queue position come from `history_import` events with no polling
- [ ] T075 [US7] Verify the UI with the visual-test skill and `.claude/rules/ui-testing.md`: light/dark, narrow widths, RTL, long channel names, empty/error states, masked link, time zone display, group dropdown
- [ ] T076 [US7] Document the REST endpoints, `can_import_history_group` and the `history_import` event in `zerver/openapi/zulip.yaml` and create the changelog entry with `tools/create-api-changelog` in `api_docs/unmerged.d/` (see `.claude/rules/api-changelog.md`); never edit `API_FEATURE_LEVEL` by hand; verify with `./tools/test-backend zerver.tests.test_openapi`
- [ ] T077 [P] [US7] Write the help article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` after reading `docs/documentation/helpcenter.md` in full
- [ ] T078 [P] [US7] Replace the "email support to delete your organization" advice with a link to the new article in `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx`, `import-from-microsoft-teams.mdx` and `import-from-rocketchat.mdx` (FR-038)
- [ ] T079 [P] [US7] Write operator docs (enabling the feature, `HISTORY_IMPORT_ALLOWED_PRIVATE_HOSTS` and the Smokescreen bypass caveat, `IMPORT_TMPFILE_DIRECTORY` disk sizing, credentials key rotation) in `docs/production/`

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T080 [P] Add a synthetic 1 M-message archive generator and benchmark script (required before GA, R14) in `tools/` and profile the run against SC-002
- [ ] T081 Tune file download overlap, bulk inserts and set-based displacement based on T080 results in `zerver/lib/history_import/writer.py` and `zerver/lib/history_import/files.py`
- [ ] T082 [P] Verify FR-037: the existing new-organization import flow is unchanged (`zerver/tests/test_import_export.py`, `zerver/tests/test_slack_importer.py`, `zerver/tests/test_mattermost_importer.py`, `zerver/tests/test_microsoft_teams_importer.py`)
- [ ] T083 [P] Add crash/restart and cleanup tests (kill between batches then retry with no duplicates; every terminal state nulls credentials and removes archive and temp dirs) in `zerver/tests/test_history_import_worker.py`
- [ ] T084 Run `./tools/lint` on all changed files, `./tools/run-mypy`, `./tools/test-backend --coverage` for the new modules (complete coverage required) and `./tools/test-js-with-node`; fix gaps with the fix-backend-coverage skill
- [ ] T085 Run the quickstart.md scenarios A–O and the docs validation (`./tools/test-help-documentation`)
- [ ] T086 Run the `/self-review` checklist and do the AGENTS.md pre-mortem before proposing a PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none; start immediately.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. Inside it: T004/T005 prep first; T006 → T007/T009 → T010 → T011; T013 before T014; T014 before T016; T019 before US worker tasks.
- **US1 (P1)**: depends on Foundational. MVP.
- **US2 (P1)**: depends on Foundational; reuses `matching.py` from US1 (T027/T028), so start after those.
- **US3 (P1)**: depends on US1 (run) and US2 (preview and fingerprint, T039/T041).
- **US4 (P2)**: extends `matching.py`/`writer.py` from US1; its preview additions (T058) need US2, and the DM section needs T049 from US3.
- **US5 (P2)**: depends on US1 run orchestration (T033) and Foundational T014.
- **US6 (P3)**: depends on US1 run (T033) and US3 DM plumbing.
- **US7 (P3)**: backend permission tests depend on Foundational; UI depends on the endpoints from US1–US3 and US6.
- **Polish**: after the desired stories.

### Within Each Story

Tests first (confirm they fail), then matching/lib, then actions, then views, then UI. Tasks touching the same file (e.g. `matching.py`, `views/history_imports.py`, `test_history_import_views.py`) are sequential.

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T005 alongside T004's follow-ups; T007/T008; T012; T013/T015; T017/T018/T020/T021.
- US1 tests T022–T026 together; US2 tests T036–T038; US3 tests T045–T047; US4 tests T053/T054.
- US5 (files) and US4 (people) can proceed in parallel after US1, since they touch different modules (`files.py` vs `matching.py`).
- Docs T077–T079 can proceed in parallel with UI work once endpoints are stable.

## Parallel Example: User Story 1

```text
Task: "Matching tests in zerver/tests/test_history_import_matching.py"           (T022)
Task: "Writer tests in zerver/tests/test_history_import_writer.py"               (T023)
Task: "Ordering tests in zerver/tests/test_history_import_ordering.py"           (T024)
Task: "Create/submit endpoint tests in zerver/tests/test_history_import_views.py" (T025)
Task: "End-to-end per-source tests in zerver/tests/test_history_import_sources.py" (T026)
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2, obtaining maintainer review of T014/T015/T031 designs.
2. Complete Phase 3 (US1) and validate with quickstart scenarios A and B and M.
3. Stop and validate; US1 alone is not releasable without US2/US3 (preview and approval gate owner safety), so treat **US1 + US2 + US3** as the releasable P1 increment.

### Incremental Delivery (matches research R12; each step droppable)

1. Prep (T004–T005) → fetch layer, credentials, settings (T013–T016) → models, migrations and group setting (T006–T012) → matching and preview (US2) → writer with R1 and files (US1, US5) → approval, scheduling, notifications (US3, US6) → web UI (US7) → help center and operator docs.
2. Each story adds value without breaking earlier ones; run its independent test before moving on.

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Do not reference line numbers in comments or commit messages; use symbol names.
- Use the `/commit-message` skill for every commit; commit after each task or small logical group.
- If maintainers reject R1 renumbering (T031/T032), stop and revisit the spec: the fallback (append with new ids) violates User Story 1 scenario 4.
