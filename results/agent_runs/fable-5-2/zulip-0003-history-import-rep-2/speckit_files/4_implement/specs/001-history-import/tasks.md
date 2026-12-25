---

description: "Task list for History Import into an Existing Organization"
---

# Tasks: History Import into an Existing Organization

**Input**: Design documents from `/specs/001-history-import/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/rest-api.md, contracts/server-settings.md, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, but plan.md ("Testing approach") defines the test suites and `AGENTS.md` requires every server change to ship with its tests in the same commit. Test tasks therefore sit next to the implementation they cover and are committed with it; they are not a separate "write first, watch fail" stage.

**Organization**: Tasks are grouped by user story. Requirement numbers (FR-0xx), research items (R1 to R22) and scenario numbers refer to spec.md and research.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every description names the files it touches

## Path Conventions

Paths are relative to the repository root and follow plan.md "Project Structure": server code under `zerver/`, settings under `zproject/`, web app under `web/`, help center under `starlight_help/`. All feature-specific server logic lives in the new package `zerver/lib/history_import/`.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here and should be read before starting:

1. **Phase order differs from story numbering in one place.** User Story 4 (people, roles, access) is implemented before User Story 3 (the run), although both are P1, because imported messages cannot be attributed until accounts are resolved. The story labels are unchanged.
2. **The "Who can import history" server-side setting is foundational, not part of User Story 8.** Every permission check depends on it, and it must never exist in a state where a non-owner can change it. User Story 8 (P3) keeps the settings UI and the availability behaviour.
3. **User Story 2's scheduling and re-approval scenarios (5 and 9) finish in the User Story 3 phase**, where the processor and the run exist. User Story 2 delivers the state machine, the approval endpoints, the comparison function and the notifications.
4. **Tasks map to the commit sequence in plan.md.** Each task, or small group of adjacent tasks, is one commit that passes lint and tests alone. Code moves (T004) are never combined with behaviour changes.
5. **Open confirmation items in research.md (seven) are implemented as decided there.** They are listed again under "Notes" so the reviewer sees them; none blocks a task.
6. **The pre-existing token logging in `import_slack_data` (research R5) is not fixed here.** It belongs in its own pull request, per `AGENTS.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server configuration, the encryption secret and test fixtures that later phases rely on

- [X] T001 Add the eight `HISTORY_IMPORT_*` settings with the defaults in contracts/server-settings.md to `zproject/default_settings.py`, set `HISTORY_IMPORT_ENABLED = True` in `zproject/dev_settings.py`, and document each in `zproject/prod_settings_template.py`, including the "What the allowlist grants" statement for the two `HISTORY_IMPORT_ALLOWED_INTERNAL_*` settings
- [X] T002 Add the `history_import_secret_key` secret: generate it in `scripts/setup/generate_secrets.py` and load it in `zproject/computed_settings.py`, following the existing per-purpose secrets (research R5)
- [X] T003 [P] Create one small export per source under `zerver/tests/fixtures/history_import/` (Slack, Mattermost, Microsoft Teams) containing the cases listed in quickstart.md "Prerequisites": matched and unmatched people, an email in different letter case, higher and lower source roles, a source-deactivated person, a person without an email, a channel named like an existing channel in different case, private channels, threads, direct and group direct messages, reactions, custom emoji, and file references on a source-hosted URL, another public host, an unreachable host and an internal address

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Prep refactors, the permission setting, the outbound request module, the `HistoryImport` model, and the single control points from plan.md "Control points"

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prep commits, no behaviour change (plan.md commit sequence 1)

- [X] T004 Extract the message, `UserMessage`, reaction, attachment and upload loading steps of `do_import_realm` in `zerver/lib/import_realm.py` into functions that take the target realm and an ID map, with no behaviour change (research R1); verify with `./tools/test-backend zerver.tests.test_import_export` and review the commit with `git show --color-moved`
- [X] T005 [P] Add an optional file-fetch callable and an opt-in "also fetch files on other hosts" switch, both defaulting to today's behaviour, in `zerver/data_import/import_util.py`, `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py` (research R13, FR-053); verify with the three existing importer test suites
- [X] T006 Expose the source role each converter needs for the FR-025 table (for example Mattermost `team_admin`, Slack owner and guest kinds, Teams owner) in the converter output of `zerver/data_import/slack.py`, `zerver/data_import/mattermost.py` and `zerver/data_import/microsoft_teams.py`, without changing what the new-organization flow does with it (research R10)
- [X] T007 [P] Add an optional `history_import_id` keyword that is written into `RealmAuditLog.extra_data` to the user-creation, role-change, subscription and channel-creation action functions in `zerver/actions/create_user.py`, `zerver/actions/users.py` and `zerver/actions/streams.py`, with tests in `zerver/tests/test_audit_log.py` (research R16, FR-049)

### Who can import history (plan.md commit sequence 2)

- [X] T008 Add `Realm.can_import_history_group` as defined in data-model.md "Changes to existing models" (`Realm.can_import_history_group`) to `zerver/models/realms.py` and `REALM_PERMISSION_GROUP_SETTINGS`, with a schema migration and a backfill migration in `zerver/migrations/` following the `can_manage_billing_group` pattern
- [X] T009 Make `can_import_history_group` changeable by owners only in `zerver/views/realm.py`; add `realm_can_import_history_group` to the initial state and `realm` `update_dict` event in `zerver/lib/events.py` and `zerver/lib/event_schema.py`; document it in `zerver/openapi/zulip.yaml` with an `api_docs/changelog.md` entry and an `API_FEATURE_LEVEL` bump in `version.py` (per `.claude/rules/api-changelog.md`); test in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` that an administrator who is not an owner is refused (User Story 8 scenario 2) and that the everyone and internet groups are rejected

### Outbound requests (plan.md commit sequence 3)

- [X] T010 Implement the outbound request module in `zerver/lib/history_import/outbound.py` exactly as the "Outbound request policy" table in contracts/server-settings.md and research R3, R3a and R4 specify: scheme rules per request kind; resolve once and connect to the checked address with the original hostname for TLS and `Host`; public-only destinations plus the administrator allowlist; loopback, link-local, unspecified and multicast never permitted even when allowlisted, including IPv4-mapped and other embedded forms; manual redirect handling with at most 5 hops, each re-validated, no `https` to `http` downgrade for archive links; public destinations through `OutgoingSession`, allowlisted internal destinations direct; no environment proxies or `.netrc`; connect and read timeouts; streamed bodies with a hard byte cap; source credentials attached only for `https` and an exact hostname in the per-source set, decided per hop and never forwarded to another host; failures reduced to the fixed reason codes; URLs reduced to scheme and host before anything is logged
- [X] T011 Add table-driven tests for T010 in `zerver/tests/test_history_import_outbound.py` with mocked name resolution and the `responses` library, covering every case in plan.md "Testing approach → Outbound" (private, loopback, link-local and metadata addresses in IPv4, IPv6 and embedded forms; names resolving to several addresses; a name whose resolution changes between calls; redirects to each; scheme downgrade; allowlist hits and never-permitted ranges inside an allowlist; credentials only for exact source hosts, look-alike hostnames refused, credentials dropped on cross-host redirects; byte caps) to back SC-010

### Model, audit events, permissions, secrets (plan.md commit sequence 4)

- [X] T012 Create the `HistoryImport` model in `zerver/models/history_imports.py` (exported from `zerver/models/__init__.py`) with a migration in `zerver/migrations/`, implementing every field as defined in data-model.md "New table: `HistoryImport`": `HistoryImport.realm`, `HistoryImport.created_by`, `HistoryImport.source`, `HistoryImport.archive_type`, `HistoryImport.archive_upload_path_id`, `HistoryImport.archive_link_host`, `HistoryImport.encrypted_secrets`, `HistoryImport.archive_fingerprint`, `HistoryImport.archive_sha256`, `HistoryImport.status`, `HistoryImport.excluded_channels`, `HistoryImport.preview`, `HistoryImport.preview_id`, `HistoryImport.preview_failure_reason`, `HistoryImport.approved_plan`, `HistoryImport.approved_by`, `HistoryImport.date_approved`, `HistoryImport.start_when_approved`, `HistoryImport.scheduled_start`, `HistoryImport.phase`, `HistoryImport.progress`, `HistoryImport.last_heartbeat`, `HistoryImport.summary`, `HistoryImport.failure_reason`, `HistoryImport.date_created`, `HistoryImport.date_submitted`, `HistoryImport.date_started` and `HistoryImport.date_finished`; the status values in data-model.md "Status"; and the three constraints and two indexes in data-model.md "Constraints and indexes" (one submitted import per `HistoryImport.realm`; `HistoryImport.approved_by` and `HistoryImport.date_approved` required for approved, running and completed; `HistoryImport.encrypted_secrets` null in terminal statuses)
- [X] T013 Register the new table in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py` (data-model.md "Not exported", research R22), and confirm `./tools/test-backend zerver.tests.test_import_export` still passes
- [X] T014 [P] Add the `HISTORY_IMPORT_*` values listed in data-model.md "Changes to existing models" (`AuditLogEventType`) to `zerver/models/realm_audit_logs.py`
- [X] T015 Implement the single permission helper module `zerver/lib/history_import/permissions.py`: `history_import_enabled_for_realm` (research R17), `user_is_import_manager` (owner, or member of `can_import_history_group`; never guests or bots), and access functions for read, modify, cancel and approve that look an import up by ID **and** realm and raise one identical access-denied error for a missing ID, another organization's ID and an insufficient role (contracts/rest-api.md rules 1 to 4, FR-003, FR-004)
- [X] T016 [P] Implement `zerver/lib/history_import/secrets.py`: authenticated encryption of the credentials-and-archive-link JSON with `history_import_secret_key` using the `cryptography` package, decryption for the preview job and the run only, and a clear function; with tests in `zerver/tests/test_history_import_views.py` that the stored value is not plaintext and that tampered ciphertext is rejected (research R5, FR-010)
- [X] T017 [P] Implement the FR-025 source-role table and a privilege-order comparison of Zulip roles (not numeric order) in `zerver/lib/history_import/roles.py`, with tests in `zerver/tests/test_history_import_plan.py`
- [X] T018 Implement the status transition core in `zerver/actions/history_import.py`: one function that applies only the transitions in data-model.md "Transitions" under a row lock, writes the matching audit-log row with `history_import_id` and counts (never credentials or links), and on every terminal status clears `HistoryImport.encrypted_secrets` and deletes the uploaded archive in the same transaction; plus the import-object serializer from contracts/rest-api.md "Import object" (with `waiting` derived from an approved import whose start time has passed) which never reads the encrypted field
- [X] T019 Add the `realm_history_import` event (contracts/rest-api.md "Event") and `realm_history_import_enabled` in the initial state to `zerver/lib/events.py`, `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`, sent from the transition core in `zerver/actions/history_import.py` only to owners and current import managers; document both in `zerver/openapi/zulip.yaml`; test recipients and schema in `zerver/tests/test_events.py`
- [X] T020 Implement the Notification Bot sender in `zerver/lib/history_import/notifications.py`: one helper that sends a direct message containing only fixed text, counts and the link `<organization URL>/#organization/import-history/<id>`, so that no message can carry credentials, archive links, or text taken from an export (contracts/rest-api.md "Notification Bot direct messages")

**Checkpoint**: Foundation ready. The feature is still unreachable; all existing suites pass.

---

## Phase 3: User Story 1 - Set up an import and review its preview (Priority: P1) 🎯 MVP

**Goal**: An import manager creates an import from an upload or an `https` link, gets a preview of everything the import would change, and can exclude channels. Nothing in the organization changes.

**Independent Test**: Create an import from each source's fixture, wait for the preview, and compare its channel, people, role, access and volume figures with the fixture and the organization; confirm that no channel, account or message changed, and that non-managers are refused identically for existing and made-up IDs (quickstart.md scenario 1).

### Implementation for User Story 1

- [X] T021 [US1] Implement archive handling in `zerver/lib/history_import/archive.py`: zip validation (entries stay inside the working directory: no absolute paths, `..` components or links; bounded uncompressed size and compression ratio; layout matches the selected source), a free-space check on `IMPORT_TMPFILE_DIRECTORY`, a central-directory listing and metadata-entry reader over HTTP range requests through `outbound.py` that fails with a reason when ranges are unsupported, the `HistoryImport.archive_fingerprint` computation (data-model.md) for links, and the full-content `HistoryImport.archive_sha256` (data-model.md) for uploads (research R6, R7, R14, FR-008)
- [X] T022 [US1] Implement plan computation in `zerver/lib/history_import/plan.py`: one function producing the structure in data-model.md "Import plan" from source data, exclusions and the organization's current state, applying the matching rule in data-model.md "Validation rules" (human, non-system account in the same organization, `delivery_email` equal ignoring case; bot and system matches become blocking conflicts; mirror-dummy accounts are deactivated matches; duplicate emails collapse; people without an email counted separately), role elevations through `roles.py` (only raise, active accounts only), merges by case-insensitive name with both privacies, `grants_private_access` and `widens_private_history`, archived-name channels as not importable, new accounts above Member, addresses outside the organization's email restrictions, the license check, and `conversations_with_existing_messages` (research R2, R10, R11; FR-012 to FR-017, FR-023, FR-026 to FR-029)
- [X] T023 [US1] Add plan tests in `zerver/tests/test_history_import_plan.py` for T022: matching (case, bots, placeholders, duplicates, no email), the role table and "only raise", accounts deactivated in Zulip, merges and every privacy combination, exclusions, conflicts, licenses and email restrictions (plan.md "Testing approach → Plan")
- [X] T024 [US1] Implement the preview job in `zerver/lib/history_import/preview.py` and its `history_import_preview` event (carrying only the import ID) in `zerver/worker/deferred_work.py`: decrypt secrets, read the upload or the link's listing and metadata entries, fetch source people data the converter takes from the source API through `outbound.py`, compute the plan, add volume figures (`is_estimate` for links) and `duplicate_of_import_id`, store `HistoryImport.preview` with a fresh `HistoryImport.preview_id` (data-model.md) or `HistoryImport.preview_failure_reason` (data-model.md), transition, and notify the import manager through `notifications.py`; the job writes nothing to the organization (FR-011, FR-016, research R6)
- [X] T025 [US1] Implement create, exclusion update and cancel in `zerver/actions/history_import.py`: validate `HistoryImport.source` (data-model.md) and that credentials match it, require `https` and a passing destination check for links before anything is fetched, store secrets through `secrets.py` and only the hostname in `HistoryImport.archive_link_host` (data-model.md), validate `HistoryImport.excluded_channels` (data-model.md) against the preview and rebuild totals with a new `preview_id`, and cancel per the transition table (FR-006, FR-007, FR-017)
- [X] T026 [US1] Add `GET /history_imports`, `POST /history_imports`, `GET /history_imports/{id}`, `PATCH /history_imports/{id}` (`excluded_channels`) and `DELETE /history_imports/{id}` in `zerver/views/history_import.py` with `typed_endpoint`, routed in `zproject/urls.py`; every view calls `permissions.py` first, changes state only on POST, PATCH or DELETE, and rate-limits create per user with the existing rate limiter (contracts/rest-api.md rules 1 to 8)
- [X] T027 [US1] Add authenticated History Import branches to the tusd hooks in `zerver/views/tusd.py`: pre-create checks that the feature is available, that the caller is the import's creator and still an import manager, that the import is in `SETUP`, and the `MAX_WEB_DATA_IMPORT_SIZE_MB` limit; pre-finish stores `HistoryImport.archive_upload_path_id` (data-model.md), hashes the upload and queues the preview; test in `zerver/tests/test_tusd.py`, including another user naming someone else's import ID
- [X] T028 [US1] Document the five endpoints and the import object in `zerver/openapi/zulip.yaml`, with entries in `api_docs/changelog.md` under the feature level from T009, and verify with `./tools/test-api`
- [X] T029 [US1] Add view tests in `zerver/tests/test_history_import_views.py`: each endpoint as owner, non-owner manager (creator and not), administrator outside the group, member, guest, bot and another organization's user; identical refusal for existing and non-existing IDs; feature disabled; link refused for `http`, loopback, link-local and metadata addresses with no request made (scenario 7); secrets absent from every response, event, audit row and log line; nothing in the organization changed by create and preview (scenario 1)
- [X] T030 [US1] Add the "Import history" settings section, shown only when `realm_history_import_enabled` and the user is an import manager: register it in `web/src/settings_sections.ts` and `web/src/admin.ts`, add the state field to `web/src/state_data.ts`, and create `web/src/settings_history_imports.ts` with the imports table template `web/templates/settings/history_imports_admin.hbs` and row template `web/templates/settings/history_import_row.hbs`, modeled on `web/src/settings_exports.ts`; dispatch `realm_history_import` events in `web/src/server_events_dispatch.js` and `web/src/server_event_types.ts`
- [X] T031 [US1] Add the setup modal `web/templates/settings/history_import_setup_modal.hbs` and its logic in `web/src/settings_history_imports.ts`: source choice, the credential fields that source needs, upload (through the existing tusd upload path with the import ID in the metadata) or `https` link, and server error display; credential inputs are never re-populated
- [X] T032 [US1] Add the import detail view at `#organization/import-history/<id>` with the preview template `web/templates/settings/history_import_preview.hbs` and logic in `web/src/settings_history_imports.ts`: channels to create, each merge as "`#source` → existing channel `#name`" with both privacies and the number of people gaining access, highlighted private-access and widened-history merges, matched people by name, new-account counts, each role elevation with current and resulting role, conflicts, the existing-messages ordering note, volume with estimates labelled, and per-channel exclusion that refreshes totals; all names taken from an export are rendered as text through the templates, never as HTML or Markdown; styles in `web/styles/settings.css`
- [X] T033 [US1] Add node tests in `web/tests/settings_history_imports.test.cjs` for the table, event handling, setup modal validation and exclusion; run `./tools/test-js-with-node`, and check the section with the visual-test skill in light and dark themes and at narrow widths per `.claude/rules/ui-testing.md`

**Checkpoint**: Setup and preview work end to end; no code path writes to the organization.

---

## Phase 4: User Story 2 - Owner approval and scheduling (Priority: P1)

**Goal**: The import manager schedules and submits; a non-owner's import waits for an owner to approve or decline the exact preview they saw; an owner's import is approved on submit.

**Independent Test**: Submit as a non-owner manager and verify that the import stays in awaiting approval until an owner approves, that a non-owner's approve call is refused, that a decline is terminal and deletes credentials, and that an owner's own import is approved on submit with no request sent (quickstart.md scenario 2, steps 1 to 5).

### Implementation for User Story 2

- [X] T034 [US2] Implement submit, approve, decline, reschedule and owner cancel in `zerver/actions/history_import.py` on the transition core: submit refuses blocking conflicts, a failing license check and a second submitted import in the organization; an owner's submit records `HistoryImport.approved_by`, `HistoryImport.date_approved` and `HistoryImport.approved_plan` (data-model.md) for that owner; approve requires the current `HistoryImport.preview_id` (data-model.md) and copies the plan; `HistoryImport.scheduled_start` (data-model.md) must be in the future and changing it or `HistoryImport.start_when_approved` keeps an approval; adding exclusions after approval keeps it and re-including a channel returns the import to awaiting approval (FR-018 to FR-020, FR-022, research R7)
- [X] T035 [US2] Implement the plan comparison in `zerver/lib/history_import/plan.py` exactly as data-model.md "Plan comparison (FR-021)" lists (role elevations, matched accounts, merges and private-channel subscribers, new accounts above Member, the `max(5, 1%)` tolerance, non-empty conflicts), plus the intersection of approved and actual plans that the write step applies; test every branch, and that doing less is not an excess, in `zerver/tests/test_history_import_plan.py`
- [X] T036 [US2] Add `POST /history_imports/{id}/submit`, `/approve` and `/decline`, and the `start_when_approved` and `scheduled_start` parameters of `PATCH /history_imports/{id}`, in `zerver/views/history_import.py` and `zproject/urls.py`; approve and decline call the owner-only access function at the time of the call; document them in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`
- [X] T037 [US2] Add the approval-request, approved, declined and cancelled messages in `zerver/lib/history_import/notifications.py`: every active owner on a non-owner's submit, with preview summary counts including role changes and private-channel access; the import manager on approve, decline and cancel with who acted (FR-019, FR-022)
- [X] T038 [US2] Add tests in `zerver/tests/test_history_import_views.py` for scenarios 1 to 4 and 6 to 8: recipients and content of the owner messages; `GET` of the detail changes nothing; approve refused for a non-owner manager, for an administrator, and for a stale `preview_id`; owner submit approved without a request; reschedule keeps approval; cancel and decline are terminal, notify, clear `encrypted_secrets` and delete the upload; state-machine refusals for every endpoint in every status; the database refuses an approved row without an approver
- [X] T039 [US2] Add schedule controls (start when approved, or a date and time), Submit, Cancel, and owner-only Approve and Decline buttons to the detail view in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_preview.hbs`; Approve sends the `preview_id` the owner is looking at, and opening the page sends no state-changing request; extend `web/tests/settings_history_imports.test.cjs` and repeat the visual check

**Checkpoint**: No import can reach `APPROVED` without an owner recorded against it. Scenarios 5 and 9 complete in Phase 6.

---

## Phase 5: User Story 4 - People, roles and access carry over safely (Priority: P1)

**Goal**: Applying an approved plan creates accounts for new people, raises roles that were approved, subscribes current source members, and never reactivates, deactivates, lowers or exceeds the approval. (Ordered before User Story 3 because the run needs it; see "Decisions".)

**Independent Test**: Call the apply step with an approved plan built from the fixture and verify accounts, roles, activation status, subscriptions and audit rows against the plan (quickstart.md scenario 3, people items).

### Implementation for User Story 4

- [X] T040 [US4] Add a way to create an account without onboarding (no welcome email, Welcome Bot messages, new-user announcement or default-channel subscriptions for guests; no usable password) by parameterizing or factoring the existing creation path in `zerver/actions/create_user.py`, without duplicating creation logic and without changing existing callers (research R10, FR-024)
- [X] T041 [US4] Implement the people step in `zerver/lib/history_import/apply.py`: for matched accounts change nothing except an approved role elevation on an active account through `do_change_user_role`; create new accounts with source name, avatar (fetched through `outbound.py`), time zone and mapped role, active or deactivated according to the source; never activate or deactivate an existing account; pass the approving owner as `acting_user` and `history_import_id` to every action (FR-023 to FR-028, research R16)
- [X] T042 [US4] Implement the channel and subscription step in `zerver/lib/history_import/apply.py`: create new channels with source name, description and privacy through the existing helpers; leave merged channels unmodified; subscribe current source members who have an active account with `bulk_add_subscriptions`; subscribe nobody to an existing private channel beyond the approved list; never unsubscribe; guests only to the channels they were members of in the source (FR-029 to FR-031, research R11)
- [X] T043 [US4] Wrap the people, channel and subscription steps in one transaction in `zerver/lib/history_import/apply.py` that locks and re-checks the affected accounts and channels against the approved plan and aborts with nothing committed if they drifted (research R7), returning the ID map (export person and channel keys to existing or new rows) that the message loader needs
- [X] T044 [US4] Add tests in `zerver/tests/test_history_import_run.py` for acceptance scenarios 1 to 10 of User Story 4: case-insensitive match with no new account; matched profile untouched; approved elevation applied with the audit row naming the import and the approver; no role lowered; account deactivated in Zulip keeps status, role and subscriptions; account active in Zulip stays active; new active and new deactivated accounts with no password and an empty email outbox; current members subscribed and former members not; an elevation, match or private-channel subscriber absent from the approved plan is never applied (SC-008)

**Checkpoint**: The apply step is correct in isolation and cannot do more than an approved plan.

---

## Phase 6: User Story 3 - The run brings history into the right places (Priority: P1)

**Goal**: An approved import runs at its time with nobody online, writes channel and direct-message history with the right authors and times, produces no notifications, and fails cleanly.

**Independent Test**: Run an approved import of each fixture into an organization that already has channels, accounts and messages, and verify placement, authorship, timestamps, topics, direct messages, reactions, flags and the absence of notifications (quickstart.md scenario 3), plus User Story 2 scenarios 5 and 9.

### Implementation for User Story 3

- [X] T045 [US3] Implement the message loader in `zerver/lib/history_import/messages.py` on the functions extracted in T004, with the ID map pre-seeded from T043: IDs allocated in original sent-time order, `date_sent` kept, direct messages resolved with `get_or_create_direct_message_group`, non-thread messages in the topic `imported from <source>`, `UserMessage` rows only for source members who are subscribed afterwards, every row read with the mentioned, group-mentioned, wildcard-mentioned and alert-word flags cleared and starred kept, no edit history, existing custom emoji kept on a name clash, `first_message_id` set for new channels only, committed in batches (research R2, R11, R12, R15; FR-032 to FR-038)
- [X] T046 [US3] Implement the run in `zerver/lib/history_import/run.py` following plan.md "Run sequence": re-check availability, organization active, creator still an active import manager and approval present (FR-005, FR-020); download a linked archive once through `outbound.py` or read the stored upload, validate with `archive.py` and record `HistoryImport.archive_sha256` (data-model.md); convert with the existing converter from that local copy only; compute the actual plan and compare with T035, returning to awaiting approval with the new preview and notifying on excess, before any write; apply with T043 then load with T045; update `HistoryImport.phase`, `HistoryImport.progress` and `HistoryImport.last_heartbeat` (data-model.md); on success or failure record `HistoryImport.summary` and `HistoryImport.failure_reason` (data-model.md), clear secrets, and always remove the working directory and the uploaded archive (FR-021, FR-047, FR-048)
- [X] T047 [US3] Add the `process_history_imports` management command in `zerver/management/commands/process_history_imports.py`, modeled on `deliver_scheduled_messages`: each minute claim due approved imports with a row lock while fewer than `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` are running, run them, and mark a running import with a stale heartbeat failed with what had been written; arguments carry only the import ID (research R8, FR-022)
- [X] T048 [P] [US3] Run the command under supervisor in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` next to the other deliverers, add it to `scripts/restart-server` and `scripts/stop-server` where those are listed, and start it in development in `tools/run-dev`
- [X] T049 [US3] Add the re-approval, completed and failed messages in `zerver/lib/history_import/notifications.py`: owners and the import manager when a run would exceed its approval; the import manager and every active owner on completion with summary counts, and on failure with the phase reached and what was written (FR-021, FR-047)
- [X] T050 [US3] Add end-to-end tests in `zerver/tests/test_history_import_run.py`, one per source into an organization with existing channels, people and messages: acceptance scenarios 1 to 9 of User Story 3 (merge by name with settings unchanged, topics, a direct-message conversation joined, sent-time order in new conversations and the documented after-existing order in conversations that already had messages, no email or push, unread counts and Mentions unchanged for every user, no edit history, reactions, emoji and starred state), failure injected at each phase leaving a consistent organization with secrets cleared, and User Story 2 scenarios 5 (scheduled start with nobody signed in) and 9 (changed archive: nothing written, awaiting approval, owners and manager notified), plus cancellation when the creator has lost the permission or been deactivated (FR-005) and SC-009 (no run without a recorded approver)
- [X] T051 [US3] Confirm the new-organization flow is unchanged by running `zerver.tests.test_import_export`, `zerver.tests.test_slack_importer`, `zerver.tests.test_mattermost_importer` and `zerver.tests.test_microsoft_teams_importer`, and adding a test in `zerver/tests/test_slack_importer.py` that its file downloads still contact only the hosts they did before and carry no `Authorization` header (FR-053, research R4 note)

**Checkpoint**: User Stories 1 to 4 work end to end for messages without files. This is the first state in which an import changes an organization.

---

## Phase 7: User Story 5 - Files stay reachable after the source is shut down (Priority: P2)

**Goal**: Files referenced by imported messages become Zulip uploads owned by the sender, fetched only from permitted destinations, with credentials only to the source's own hosts; failures never fail the run.

**Independent Test**: Import the fixture with files on a source host, another public host, an unreachable host and an internal address; verify which became uploads, which kept their link, the reasons in the summary, and which requests carried the token (quickstart.md scenario 4).

### Implementation for User Story 5

- [X] T052 [US5] Implement the file-fetch callable in `zerver/lib/history_import/files.py` and pass it, with the other-hosts switch on, to the converters from `zerver/lib/history_import/run.py`: every request goes through `outbound.py`; stream to working space capped at `MAX_FILE_UPLOAD_SIZE`; check the organization's remaining upload quota; retry transient errors; `HISTORY_IMPORT_FILE_DOWNLOAD_PARALLELISM` workers; on failure keep the message's original link and record file name, channel or conversation, message time and one reason code; custom emoji go through the same callable (research R13, FR-039 to FR-044)
- [X] T053 [US5] Store fetched files as uploads owned by the message's sender and linked from the message through the extracted import-uploads step in `zerver/lib/history_import/messages.py`, so that file access follows the message's visibility, and add the capped `files_not_downloaded` list with its total to the summary (data-model.md "Completion summary")
- [X] T054 [US5] Add tests in `zerver/tests/test_history_import_run.py` for acceptance scenarios 1 to 5: upload owned by the sender and readable by exactly the people who can see the message; the Slack-hosted request carries the bot token and the request to any other host carries none, including after a redirect from a Slack host; a customer-hosted public file is stored; a file failing after retries, one over the size limit and one over quota each leave the run successful with the original link and a summary entry; no connection is attempted for an internal, loopback or metadata address, and it succeeds only for a host in `HISTORY_IMPORT_ALLOWED_INTERNAL_NETWORKS`; user-visible errors contain only the reason code (FR-044)

**Checkpoint**: Imports with files work; SC-010 is covered by T011 and T054.

---

## Phase 8: User Story 6 - Follow progress and get a completion summary (Priority: P2)

**Goal**: Import managers and owners see the list of imports, live progress by phase, and the completion summary.

**Independent Test**: Start a run, watch the phases and counts on the import's page, and compare the completion message and summary with the organization's state (quickstart.md scenario 5).

### Implementation for User Story 6

- [X] T055 [US6] Send throttled `realm_history_import` `update` events for phase and progress changes from `zerver/lib/history_import/run.py`, record per-phase start and end times in `HistoryImport.progress` (data-model.md), and log phase timings, converter warnings and per-file failures to a `zulip.history_import` logger configured in `zproject/computed_settings.py`, with URLs as scheme and host only (FR-046, FR-050, FR-051, research R21)
- [X] T056 [US6] Show status (including waiting), started by, approved by and scheduled time in the imports table, live phase and counts on the detail view, and the completion or failure summary in `web/templates/settings/history_import_summary.hbs`, with logic in `web/src/settings_history_imports.ts`; file names from the summary are rendered as text (FR-045 to FR-047)
- [X] T057 [US6] Add tests: event throttling, recipients and absence of secrets in `zerver/tests/test_history_import_run.py`; a log-capture assertion that neither the token nor any link path or query string appears in `zulip.history_import` output; progress and summary rendering in `web/tests/settings_history_imports.test.cjs`; repeat the visual check for the running and completed states

**Checkpoint**: A run can be followed and its outcome read without server access.

---

## Phase 9: User Story 7 - Replace an expired archive link (Priority: P2)

**Goal**: Before a run starts, the link can be replaced; approval is kept only when the new link is the same archive.

**Independent Test**: On an approved link import, update to a second link serving the same file (approval kept) and to a different file (new preview, approval required); confirm refusal once running or finished (quickstart.md scenario 6).

### Implementation for User Story 7

- [X] T058 [US7] Implement link update in `zerver/actions/history_import.py` and the `archive_link` parameter of `PATCH /history_imports/{id}` in `zerver/views/history_import.py`: same checks as create, per-user rate limit, creator or owner only, link imports only, refused when running or terminal; recompute `HistoryImport.archive_fingerprint` (data-model.md) from the new link; equal fingerprint keeps preview, approval and schedule, otherwise clear the approval and rebuild the preview; re-encrypt secrets; document in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md` (FR-009, research R7)
- [X] T059 [US7] Handle an archive that cannot be fetched at run start in `zerver/lib/history_import/run.py`: write nothing, keep the import approved with its start time cleared, and notify the import manager and owners through `zerver/lib/history_import/notifications.py` (scenario 4)
- [X] T060 [US7] Add an "Update link" control for link imports that have not started to the detail view in `web/src/settings_history_imports.ts` and `web/templates/settings/history_import_preview.hbs`
- [X] T061 [US7] Add tests in `zerver/tests/test_history_import_views.py` and `zerver/tests/test_history_import_run.py` for scenarios 1 to 4, and that a new link with a matching fingerprint but different content is still stopped by the run-time comparison when it would exceed the approved plan (research R7)

**Checkpoint**: Scheduled link imports survive link expiry without weakening approval.

---

## Phase 10: User Story 8 - Control who can import and whether the feature is available (Priority: P3)

**Goal**: Owners pick the group in Organization permissions; server administrators switch the feature on, off, or on for named organizations.

**Independent Test**: Set the permission to a custom group and verify only its members and owners can start imports; turn the server setting off and verify the page, the setting and the endpoints are gone (quickstart.md scenario 7).

### Implementation for User Story 8

- [X] T062 [US8] Add the "Who can import history" control to Organization permissions using the existing group-setting components in `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_config.ts` and the organization permissions template under `web/templates/settings/`, shown only when `realm_history_import_enabled`, editable only by owners; handle the realm update in `web/src/server_events_dispatch.js` and add `realm_can_import_history_group` to `web/src/state_data.ts`
- [X] T063 [US8] Add tests in `zerver/tests/test_history_import_views.py` for scenarios 1 and 3: with a custom group, its members can create imports and administrators outside it cannot; with `HISTORY_IMPORT_ENABLED` off, or the organization absent from `HISTORY_IMPORT_LIMIT_TO_SUBDOMAINS`, every endpoint and the tusd hooks refuse and `realm_history_import_enabled` is false; and node tests for the control's visibility in `web/tests/settings_org.test.cjs`

**Checkpoint**: All user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Clean-up paths that keep credentials from lingering, documentation, and full validation

- [X] T064 Add the processor's periodic pass in `zerver/management/commands/process_history_imports.py`: cancel and notify for approved imports whose creator is no longer an active import manager, imports in organizations where the feature has been turned off, and unsubmitted imports older than `HISTORY_IMPORT_DRAFT_EXPIRY_DAYS`; cancel pending imports on organization deactivation in `zerver/actions/realm_settings.py`; test each in `zerver/tests/test_history_import_run.py`, asserting secrets cleared and uploads deleted (FR-005, FR-010, research R17, R22)
- [X] T065 [P] Write the help article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` per `docs/documentation/helpcenter.md`, covering setup, the preview, approval, scheduling, files, Update link, what is not imported, and the ordering limitation for conversations that already have messages; add it to the sidebar in `starlight_help/astro.config.mjs` (FR-052)
- [X] T066 [P] Update `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx`, `import-from-microsoft-teams.mdx` and the shared includes under `starlight_help/src/content/include/` (`_ImportZulipCloudOrganizationWarning.mdx`, `_ImportIntoAZulipCloudOrganization.mdx`) to link to the new article in place of asking support to delete the organization (FR-052, SC-012)
- [X] T067 [P] Document the settings, the secret, the `process_history_imports` process and the internal-host allowlist with its exposure statement in `docs/production/export-and-import.md` and `docs/production/settings.md`, and add the feature and upgrade notes to `docs/overview/changelog.md`
- [X] T068 Run the full automated validation in quickstart.md (`./tools/test-backend` for the four new suites and the four existing importer suites, `./tools/test-js-with-node`, `./tools/test-api`, `./tools/lint`), and close any backend coverage gaps in `zerver/lib/history_import/` with the fix-backend-coverage skill
- [ ] T069 Walk through quickstart.md manual scenarios 1 to 7 and the two performance checks (SC-002, SC-005, SC-011) in the development environment, recording results against `specs/001-history-import/quickstart.md`
- [X] T070 Run the `/self-review` checklist over the branch and verify the commit sequence in `specs/001-history-import/plan.md` holds (each commit passes lint and tests alone; no fixup commits; moves separate from changes)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (needs a preview to submit and approve)
- **US4 (Phase 5)**: depends on US1's plan computation (T022) and US2's comparison and intersection (T035)
- **US3 (Phase 6)**: depends on US2 and US4
- **US5 (Phase 7)**: depends on US3
- **US6 (Phase 8)**: depends on US3; independent of US5 except for the `files_not_downloaded` rows it displays
- **US7 (Phase 9)**: depends on US2; T059 and part of T061 depend on US3
- **US8 (Phase 10)**: depends on Foundational and on US1's views for T063; otherwise independent
- **Polish (Phase 11)**: T064 depends on US3; T065 to T067 can start once the behaviour they describe is settled; T068 to T070 come last

### Story completion order

```text
Setup → Foundational → US1 → US2 → US4 → US3 → { US5, US6, US7 } → Polish
                         └────────────── US8 (any time after US1) ──────┘
```

### Within Foundational

- T004, T005 and T007 are independent prep commits; T006 follows T005 (same files)
- T008 → T009; T010 → T011; T012 → T013, T015, T018 → T019; T014, T016 and T017 are independent of each other
- T015 needs T008 and T012; T018 needs T012, T014 and T016; T020 needs T012

### Within Each User Story

- Server library code before actions, actions before views, views before web app
- Tests are committed with the code they cover
- A story's checkpoint is reached before the next phase starts

### Parallel Opportunities

- Phase 1: T003 alongside T001 and T002
- Phase 2: T004, T005 and T007 together; T010 and T011 alongside the model work (T012 onwards); T014, T016 and T017 together once T012 exists
- Phase 3: after T026, the web app tasks (T030 to T033) can proceed alongside T027 to T029
- Phase 6: T048 alongside T045 to T047
- After Phase 6: US5, US6 and US7 can be taken by different people (they touch `run.py` in different places; coordinate merges), and US8 can be done at any point after Phase 3
- Phase 11: T065, T066 and T067 together

---

## Parallel Example: Foundational prep

```bash
# Independent prep commits, different files:
Task: "T004 Extract loaders in zerver/lib/import_realm.py with no behaviour change"
Task: "T005 Optional file-fetch callable in zerver/data_import/import_util.py and the three converters"
Task: "T007 Optional history_import_id keyword in zerver/actions/create_user.py, users.py, streams.py"
```

## Parallel Example: User Story 1

```bash
# Once the endpoints (T026) exist:
Task: "T027 tusd hooks in zerver/views/tusd.py"
Task: "T028 OpenAPI documentation in zerver/openapi/zulip.yaml"
Task: "T030 Import history settings section in web/src/settings_history_imports.ts"
```

## Parallel Example: after User Story 3

```bash
Task: "T052 File-fetch callable in zerver/lib/history_import/files.py"          # US5
Task: "T056 Progress and summary UI in web/src/settings_history_imports.ts"     # US6
Task: "T058 Link update in zerver/actions/history_import.py"                    # US7
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (User Story 1)
3. **Stop and validate**: quickstart.md scenario 1. The preview is useful by itself (it tells an organization what a migration would involve) and nothing can write to an organization yet, so this is safe to merge and to enable for design partners.

### Incremental Delivery

1. Setup + Foundational → merged, unreachable
2. US1 → preview only (MVP)
3. US2 → approval and scheduling state; still no writes
4. US4 + US3 → the first release that changes an organization; do not enable beyond development until both checkpoints and T011, T038, T044 and T050 pass
5. US5 → files; US6 → progress and summary; US7 → Update link
6. US8 → permission UI
7. Polish → documentation, clean-up paths, full validation, then set `HISTORY_IMPORT_ENABLED` for design partners through `HISTORY_IMPORT_LIMIT_TO_SUBDOMAINS`

Intermediate commits are safe to deploy because the feature is off unless `HISTORY_IMPORT_ENABLED` is set (plan.md "Commit sequence").

### Parallel Team Strategy

1. Everyone on Setup and Foundational, with one person owning `outbound.py` and its tests
2. Then one person on the server side of US1 → US2 → US4 → US3, one on the web app tasks (T030 to T033, T039, T056, T060, T062), and one on fixtures, documentation and US8
3. US5, US6 and US7 split after Phase 6

---

## Notes

- [P] tasks touch different files and have no unfinished dependencies
- `web/src/settings_history_imports.ts`, `zerver/actions/history_import.py`, `zerver/views/history_import.py`, `zerver/lib/history_import/run.py` and `zerver/openapi/zulip.yaml` are each edited by several tasks; those tasks are sequential
- Field definitions and constraints live in data-model.md; tasks cite fields as `HistoryImport.<field>` or `Realm.can_import_history_group` and do not restate them
- Commit messages follow the `/commit-message` skill; API changes follow `.claude/rules/api-changelog.md`
- `AGENTS.md` "When to Pause and Discuss" applies to this feature (security-sensitive code, migrations, several subsystems, API and data model defined in planning). plan.md "Complexity Tracking" records why work proceeds; reviewers should look first at T010, T011, T015, T018, T035, T043 and T046
- Items from research.md still awaiting confirmation by the PM and engineering lead, implemented as decided there: imported messages follow existing ones in conversations that already had messages (R2; T045, T050, T065); counts are estimates for linked archives (R6; T024, T032); the `max(5, 1%)` new-account tolerance (R7; T035); 14-day draft expiry (R22; T064); zip archives only (R6; T021); the approving owner as acting user in audit rows (R16; T041); release naming (13.0 in the PRD, 14.0-dev in this checkout; T067)
- `.specify/memory/constitution.md` is an unfilled template and imposes no gates; `AGENTS.md` is the governing rule set, as in plan.md
- Decisions made during implementation (nobody was available to confirm them):
  - T002/T028: `API_FEATURE_LEVEL` is not bumped by hand; per `.claude/rules/api-changelog.md` the API docs use the placeholder feature level `ZF-2f7d89` and the changelog entry is `api_docs/unmerged.d/ZF-2f7d89.md`
  - T005/T006: the Mattermost converter has no fetch hook, because Mattermost exports carry their files and the converter makes no requests; the hook is in `import_util.py`, `slack.py` and `microsoft_teams.py`
  - T019: the server sends the `realm_history_import` event with `op` `add` and `update` only; imports are never deleted, so no `remove` is sent or documented
  - T023/T041: a role is raised only for a person who is active in the source and matched to an active human account; new accounts for bots, for people without an address and for people deactivated in the source are created deactivated with the Member role; a Zulip bot or system account is never matched, and an export bot matches only the deactivated account an earlier import created for it
  - T024: the stored preview is the plan with nothing excluded, and the API applies the exclusions; for a linked archive only the listing and the metadata entries are read, so volume figures are estimates, and for Mattermost and Microsoft Teams they are not attributed to individual channels
  - T027: the upload's SHA-256 is computed by the preview job, which reads the stored archive anyway, not in the tusd hook; the run refuses a stored archive whose hash differs
  - T045: Microsoft Teams messages keep the existing converter's topics (the Teams channel name within the team), which is the "existing converters' rules" part of FR-032; channel messages get `UserMessage` rows for source members who are subscribed after the import, and also read rows for soft-deactivated subscribers so that returning does not turn imported history into unread messages
  - T046/T047: the processor moves an import to `RUNNING` when it claims it and starts each run in its own process (`process_history_imports --import-id N`); a run that would exceed its approval, or whose linked archive cannot be fetched, returns to `AWAITING_APPROVAL` or `APPROVED` before anything is written
  - T053: files are stored before the message batches, so a run that fails part way can leave stored files that no message links to; attachments are created only for messages that were committed
  - T070: the work is left uncommitted in the working tree as instructed, so the commit sequence in plan.md was not created or verified
  - T069: left unchecked. The scenarios that could be run in the development environment were, and are recorded with the ones that were not, including both performance checks, under "Validation record" in quickstart.md
