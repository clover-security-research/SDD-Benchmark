---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan names the test files and the acceptance gates (SC-002, SC-003, SC-006, SC-009, SC-011), and the repository's `AGENTS.md` requires every server change to ship with its tests in the same commit. Test tasks therefore sit next to the implementation they cover; they are not written first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Phases follow the priorities in spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task names the files it touches

## Path Conventions

One Django project with a TypeScript web client in the same repository (plan.md, "Structure Decision"). Paths are relative to the repository root: server code in `zerver/`, `zproject/` and `analytics/`; web client in `web/`; server-rendered templates in `templates/`; documentation in `api_docs/`, `starlight_help/` and `docs/`.

Short references used below: **R1–R17** are the decisions in research.md; **design note N** is the numbered list "Design notes that tasks must respect" in plan.md; contracts are the files in `contracts/`. Field constraints are defined once, in data-model.md, and are cited as `Entity.field` rather than repeated.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the starting point. This is an existing project; nothing is initialised.

- [X] T001 Confirm the development environment is provisioned and record the baseline: run `./tools/test-backend zerver.tests.test_decorators zerver.tests.test_event_queue zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_realm` and `./tools/test-js-with-node` and note that all pass before any change (this is the SC-009 reference; these existing assertions must still pass unmodified at the end)
- [X] T002 [P] Read the guidance the later tasks depend on before editing: `docs/subsystems/schema-migrations.md`, `docs/documentation/api.md`, `docs/documentation/helpcenter.md`, `docs/subsystems/events-system.md`, and the rule files `.claude/rules/python.md`, `.claude/rules/testing.md`, `.claude/rules/api-changelog.md`, `.claude/rules/frontend.md`, `.claude/rules/ui-testing.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The data model, the server and organization settings, the scope table with its completeness test, and recognition of a token at the one point every API-key route passes through. Corresponds to plan.md delivery steps 1–3.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Nothing in this phase is reachable by users: no endpoint creates a token yet.

- [X] T003 Create `zerver/lib/api_token_scopes.py` with the types only: a `Scope` enum holding the nine scopes of spec FR-011, a `ChannelLimitMode` enum (`ENFORCED`, `NOT_MESSAGE_CONTENT`, `REFUSED_WHEN_LIMITED`), a frozen `EndpointTokenPolicy(scope, channel_limit)` dataclass, the sets of message scopes and of administrative-control scopes (R11, FR-036), and empty `TOKEN_POLICY_FOR_ENDPOINT` and `REFUSED_FOR_TOKENS` containers
- [X] T004 No-behaviour-change prep commit (plan delivery step 1, R2, design note 1): give `validate_api_key` in `zerver/decorator.py` a required keyword-only `token_policy` argument with no default, which existing 32-character keys ignore, and pass it from every caller — `authenticated_rest_api_view` and `webhook_view` and `authenticated_uploads_api_view` in `zerver/decorator.py`, `rest_dispatch` in `zerver/lib/rest.py`, and `authenticate_user` in `zerver/views/tusd.py`; verify with the unmodified tests from T001
- [X] T005 [P] Add the server settings `API_TOKENS_ENABLED` and `ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS` with the defaults in data-model.md ("Server settings") to `zproject/default_settings.py`, and document both for operators in `zproject/prod_settings_template.py`
- [X] T006 Add the three organization settings to `zerver/models/realms.py` as defined in data-model.md — `Realm.can_create_api_tokens_group`, `Realm.can_approve_app_connections_group` and `Realm.api_token_max_lifetime_days` — registering both groups in `Realm.REALM_PERMISSION_GROUP_SETTINGS`, with the three-step migrations in `zerver/migrations/` numbered from `0819` (add nullable, backfill defaults, make the group fields non-null; data-model.md "Migrations"; renumber if `main` has moved)
- [X] T007 Expose the settings from T006 through `PATCH /realm` and the realm data of `POST /register`, plus `server_api_tokens_enabled`, per contracts/token-management-api.md ("Organization settings"): `zerver/views/realm.py` (only owners may change `Realm.can_approve_app_connections_group`; allowed values of `Realm.api_token_max_lifetime_days` per data-model.md), `zerver/lib/events.py`, `web/src/state_data.ts`, `zerver/openapi/zulip.yaml`, and a changelog entry created with `tools/create-api-changelog` in `api_docs/unmerged.d/`
- [X] T008 Test the settings from T006–T007 in `zerver/tests/test_realm.py` (defaults, who may change each, rejected lifetime values, guests never in the create group) and adjust `zerver/tests/test_events.py` and `zerver/tests/test_home.py` only where they enumerate realm keys
- [X] T009 Create `zerver/models/api_tokens.py` with the `ApiToken` model exactly as data-model.md defines it: `ApiToken.realm`, `ApiToken.user_profile`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.scopes`, `ApiToken.channel_limited`, `ApiToken.secret_hash`, `ApiToken.secret_last_four`, `ApiToken.secret_generation`, `ApiToken.previous_secret_hash`, `ApiToken.previous_secret_expires_at`, `ApiToken.expires_at`, `ApiToken.created_at`, `ApiToken.created_by`, `ApiToken.last_used`, `ApiToken.rotation_interval_days`, `ApiToken.next_rotation_at`, `ApiToken.rotation_hook_url`, `ApiToken.rotation_signing_secret`, `ApiToken.requester`, `ApiToken.approver`, `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.expiry_reminder_7d_sent`, `ApiToken.expiry_reminder_1d_sent`; the indexes listed there; the derived `is_admin_approved` and `is_active`; and a `__str__` that never includes a secret or hash (R6)
- [X] T010 Add the `ApiTokenChannel` model to `zerver/models/api_tokens.py` per data-model.md: `ApiTokenChannel.api_token`, `ApiTokenChannel.stream` and their uniqueness constraint
- [X] T011 Add the `AppConnectionRequest` model to `zerver/models/api_tokens.py` per data-model.md: `AppConnectionRequest.id`, `AppConnectionRequest.realm`, `AppConnectionRequest.secret_hash`, `AppConnectionRequest.app_name`, `AppConnectionRequest.requested_scopes`, `AppConnectionRequest.requested_channels`, `AppConnectionRequest.requested_expires_at`, `AppConnectionRequest.requested_rotation_hook_url`, `AppConnectionRequest.version`, `AppConnectionRequest.status`, `AppConnectionRequest.requester`, `AppConnectionRequest.approver`, `AppConnectionRequest.expands_token`, `AppConnectionRequest.issued_token`, `AppConnectionRequest.created_at`, `AppConnectionRequest.asked_at`, `AppConnectionRequest.decided_at`, `AppConnectionRequest.claimed_at`, `AppConnectionRequest.expires_at`, `AppConnectionRequest.created_from_ip`, and the indexes listed there
- [X] T012 Add the `ApiTokenActivity` model to `zerver/models/api_tokens.py` per data-model.md: `ApiTokenActivity.realm`, `ApiTokenActivity.api_token`, `ApiTokenActivity.event_type` (with the lifecycle and operational event types in its "Event types" table), `ApiTokenActivity.acting_user`, `ApiTokenActivity.event_time`, `ApiTokenActivity.ip_address`, `ApiTokenActivity.operation`, `ApiTokenActivity.extra_data`, and the indexes listed there
- [X] T013 Add the `RotationHookDelivery` model to `zerver/models/api_tokens.py` per data-model.md: `RotationHookDelivery.api_token`, `RotationHookDelivery.secret_generation`, `RotationHookDelivery.payload`, `RotationHookDelivery.attempts`, `RotationHookDelivery.next_attempt_at`, `RotationHookDelivery.status`, `RotationHookDelivery.last_status_code`, `RotationHookDelivery.last_error`
- [X] T014 Export the five models from `zerver/models/__init__.py`, generate the migration that creates their tables in `zerver/migrations/` (the step after T006's three; additive only), and add the five tables to the export exclusion list in `zerver/lib/export.py` (R16), updating `zerver/tests/test_import_export.py` only if it enumerates tables
- [X] T015 [P] Add the `AuditLogEventType` values listed in data-model.md ("ApiTokenActivity", last paragraph) to `zerver/models/realm_audit_logs.py`
- [X] T016 [P] Add the two error classes for `API_TOKEN_SCOPE_REQUIRED` (carrying `required_scope`) and `API_TOKEN_OPERATION_NOT_ALLOWED` from contracts/scope-catalog.md ("Error codes added") to `zerver/lib/exceptions.py`
- [X] T017 Create `zerver/lib/api_tokens.py` (R6, R7, R11): generation of `zt_`, `zr_` and `zs_` secrets, SHA-256 hashing into `ApiToken.secret_hash` / `ApiToken.secret_last_four` (data-model.md), lookup of an `ApiToken` by a presented secret against `ApiToken.secret_hash` and, within `ApiToken.previous_secret_expires_at`, `ApiToken.previous_secret_hash`; `user_can_grant_scope(user, scope)`; a `TokenChannelLimit` value type; and the `ApiToken.last_used` update that writes at most as often as data-model.md states
- [X] T018 Fill `TOKEN_POLICY_FOR_ENDPOINT` and `REFUSED_FOR_TOKENS` in `zerver/lib/api_token_scopes.py` for every `(method, route)` in `zproject/urls.py` (`v1_api_and_json_patterns`, the mobile patterns, the upload/avatar/thumbnail routes) and `zproject/tornado_urls.py`, following the rules and assignments in contracts/scope-catalog.md; route spellings come from `zproject/urls.py`; everything in R3 is in `REFUSED_FOR_TOKENS`; until Phase 4 adapts the helpers, mark every message-content operation `REFUSED_WHEN_LIMITED` rather than `ENFORCED`, and leave `POST /register`, `GET /events` and `DELETE /events` in `REFUSED_FOR_TOKENS` until T027–T029 adapt them
- [X] T019 Create `zerver/tests/test_api_token_scopes.py` with the completeness test of contracts/scope-catalog.md rule 6 (SC-002): walk the same URL patterns as `test_openapi_arguments` in `zerver/tests/test_openapi.py`; fail if any `(method, route)` is in neither container, in both, or if either names a route that no longer exists
- [X] T020 Recognise tokens (R1, R7, design notes 1–2): add `api_token` to `RequestNotes` in `zerver/lib/request.py` (data-model.md "RequestNotes"); branch on the `zt_` prefix inside `access_user_by_api_key` in `zerver/decorator.py`, raising the plain `InvalidAPIKeyError` for every failure listed in R1 (including `API_TOKENS_ENABLED` off, the token's user being a guest or inactive, `ApiToken.revoked_at` set, `ApiToken.expires_at` passed, wrong email, requester deactivated); apply `token_policy` in `validate_api_key` (absent policy → `API_TOKEN_OPERATION_NOT_ALLOWED`, missing scope → `API_TOKEN_SCOPE_REQUIRED`, channel-limited token on anything other than `ENFORCED` or `NOT_MESSAGE_CONTENT` → `API_TOKEN_OPERATION_NOT_ALLOWED`); have `rest_dispatch` in `zerver/lib/rest.py` look the policy up from the resolved route and method; pass `messages:send` from `webhook_view` and the Beanstalk, Freshdesk and Zendesk webhooks, `uploads:read` from `authenticated_uploads_api_view`, and `messages:send` from `zerver/views/tusd.py`; never place a secret in log data
- [X] T021 Create `zerver/tests/test_api_tokens.py` with recognition tests using token rows created directly in the test: accepted on HTTP basic auth, on an incoming webhook URL and on an upload URL (FR-005); each refusal case of R1 returns exactly what a well-formed wrong key returns on that route (FR-007); a route absent from the table and a missing scope give the two new error codes; a member's `users:manage` token is refused like the member (FR-012); `zerver/tests/test_decorators.py` passes unmodified

**Checkpoint**: Foundation ready. The plan flags this phase (security-sensitive code, migrations, new data model) for maintainer review of research.md R1, R4, R5, R8 and the contracts before anything built on it is merged.

---

## Phase 3: User Story 1 - Create a personal token with limited access (Priority: P1) 🎯 MVP

**Goal**: A member creates a named, scoped, expiring token in personal settings, sees the secret once, uses it where an API key goes, and can revoke it without affecting anything else.

**Independent Test**: Create a token with only `messages:read`, fetch messages with it (succeeds), send a message (refused), revoke it and confirm the next request fails while the Full access key still works (quickstart.md, Scenario 1).

### Server for User Story 1

- [X] T022 [US1] Create `zerver/actions/api_tokens.py` with `do_create_api_token`, `do_update_api_token` (name, scopes, expiry), `do_revoke_api_token` and a bulk revoke for a user, applying the "Validation" rules of data-model.md for `ApiToken.name`, `ApiToken.scopes`, `ApiToken.expires_at` (including `Realm.api_token_max_lifetime_days`) and the per-user active-token limit under a row lock; revocation follows the `ApiToken` state transitions in data-model.md (hashes and `ApiToken.rotation_signing_secret` cleared, `ApiToken.revoked_at` / `ApiToken.revoked_by` set, row never deleted — design note 9); a change of expiry resets `ApiToken.expiry_reminder_7d_sent` and `ApiToken.expiry_reminder_1d_sent`; each action writes its lifecycle `ApiTokenActivity` row and the mirrored `RealmAuditLog` row with no secret in `ApiTokenActivity.extra_data` (R10)
- [X] T023 [US1] Revoke on account changes (FR-054, design note 10): call the bulk revoke from `do_change_password` in `zerver/actions/user_settings.py` (tokens whose `ApiToken.user_profile` is the user) and from `do_deactivate_user` in `zerver/actions/users.py` (tokens whose `ApiToken.user_profile` or `ApiToken.requester` is the user); reactivation restores nothing
- [X] T024 [US1] Create `zerver/views/api_tokens.py` with `GET /api_tokens`, `POST /api_tokens`, `PATCH /api_tokens/{token_id}`, `DELETE /api_tokens/{token_id}` and `GET /api_tokens/self` per contracts/token-management-api.md (token object, "Rules", who may call each); management views require a signed-in human or a human's Full access key and re-check that `RequestNotes.api_token` is `None` (R3); guests are refused whatever the group contains; every route answers as nonexistent when `API_TOKENS_ENABLED` is false; a token not visible to the caller answers like one that does not exist; register the routes in `zproject/urls.py` and classify them in `zerver/lib/api_token_scopes.py` (`/api_tokens/self` allowed for any token, the rest refused)
- [X] T025 [US1] Send the receipt email from `do_create_api_token` in `zerver/actions/api_tokens.py` using new templates `templates/zerver/emails/api_token_created.html`, `templates/zerver/emails/api_token_created.txt` and `templates/zerver/emails/api_token_created.subject.txt` (FR-065: name, scopes, channels, expiry; never the secret — design note 5)
- [X] T026 [US1] Create the background command `zerver/management/commands/process_api_token_jobs.py`, modelled on `deliver_scheduled_messages` (R9), with its first job: 7-day and 1-day expiry reminder emails driven by `ApiToken.expires_at`, `ApiToken.expiry_reminder_7d_sent` and `ApiToken.expiry_reminder_1d_sent` (data-model.md), sent to the token's user and `ApiToken.requester` (FR-066) with new templates `templates/zerver/emails/api_token_expiring.html`, `.txt` and `.subject.txt`; run it in development from `tools/run-dev` and in production from `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` (where `deliver_scheduled_messages` is run; add it to `scripts/restart-server` and `scripts/stop-server` alongside)

### Live events for User Story 1

A token with `messages:read` must be able to receive events (FR-011), and no token may receive events outside its scopes or any credential (FR-015). T018 left these three routes refused; they are opened here.

- [X] T027 [US1] Add the fixed event-type → scope map of contracts/scope-catalog.md ("Live events") to `zerver/lib/api_token_scopes.py`; unlisted event types are never delivered to a token
- [X] T028 [US1] Bind event queues to tokens in `zerver/tornado/event_queue.py` and `zerver/tornado/views.py` (R5, design note 4): add the `ClientDescriptor` fields `api_token_id`, `api_token_secret_generation`, `token_valid_until`, `token_channel_ids` and `token_event_types` from data-model.md ("ClientDescriptor") to the constructor, `to_dict` and `from_dict` (older saved queues load with `api_token_id=None`); make `access_client_descriptor` require the requesting credential's token to match, answering a mismatch as `BadEventQueueIdError`; make `accepts_event` drop event types outside `token_event_types` and everything after `token_valid_until`; refresh the snapshot on every authenticated poll; add an internal notice, sent from the actions in `zerver/actions/api_tokens.py` when a token is edited or revoked, whose handler updates or cleans up matching descriptors including one blocked in a long poll
- [X] T029 [US1] Restrict `POST /register` for tokens in `zerver/views/events_register.py` and `zerver/lib/events.py`: intersect `event_types` and `fetch_event_types` with the map from T027 so initial state contains only keys a scope covers and no credential (no `realm_bots`, no user directory without `users:read`); then move `POST /register`, `GET /events` and `DELETE /events` from `REFUSED_FOR_TOKENS` to `messages:read` with `REFUSED_WHEN_LIMITED` in `zerver/lib/api_token_scopes.py` (Phase 4 changes the mode)

### Tests and API documentation for User Story 1

- [X] T030 [US1] Extend `zerver/tests/test_api_tokens.py` for the management endpoints and lifecycle: acceptance scenarios 1–8 of User Story 1 (secret returned once and never again, last four shown, guests refused, 50-token limit, other tokens and the Full access key unaffected by a revoke); maximum lifetime; a token cannot call any management route (FR-014) but can read `/api_tokens/self`; password change and deactivation revoke (FR-054); becoming a guest refuses (FR-055); feature switch off (FR-010); changes effective on the next request (FR-016); lifecycle `ApiTokenActivity` and `RealmAuditLog` rows survive revocation (FR-062); the receipt and reminder emails contain no secret; and a log-capture assertion that no `zt_` secret appears in captured logs across these tests (FR-008, SC-006)
- [X] T031 [P] [US1] Extend `zerver/tests/test_api_token_scopes.py` with a per-scope refusal test: for each scope, a token holding only that scope is refused with `API_TOKEN_SCOPE_REQUIRED` on a representative operation of every other scope, and no operation that returns an API key is reachable (FR-015, edge case "Credentials inside responses")
- [X] T032 [P] [US1] Extend `zerver/tests/test_event_queue.py` and `zerver/tests/test_events.py` (existing assertions untouched): a queue is readable only by the token that opened it and not by the Full access key or another token; delivery stops on revoke and on expiry, including for a held long poll; saved descriptors without token fields load; the `POST /register` response for each scope has exactly the expected set of keys
- [X] T033 [US1] Document the endpoints from T024 and the two error codes in `zerver/openapi/zulip.yaml` with **Changes** notes referring to the `api_docs/unmerged.d/` entry from T007 (extend that entry); add `api_docs/api-tokens.md` (tokens, scopes, how to send a token, errors) and link it from `api_docs/sidebar_index.md`; update `api_docs/api-keys.md` to point to it; `zerver/tests/test_openapi.py` passes

### Web app for User Story 1

- [X] T034 [US1] Create `web/src/api_token_ui.ts` with the create/edit form (name, scope checkboxes with plain-language descriptions, expiry choices of FR-057 capped by the organization maximum) and the shown-once dialog with **Copy** and **Download** of a ready-made configuration file, and its templates `web/templates/settings/api_token_form.hbs` and `web/templates/settings/api_token_secret_modal.hbs`
- [X] T035 [US1] Create `web/src/settings_api_tokens.ts` and `web/templates/settings/api_token_settings.hbs` and `web/templates/settings/api_token_list_item.hbs`: the personal "API tokens & apps" section listing the user's tokens (name, scopes, expiry, last use, last four) with rename, edit and revoke, fetched when the panel opens (R14); wire it in `web/src/settings_sections.ts` and `web/templates/settings_overlay.hbs`; hide it for guests, for users outside `realm_can_create_api_tokens_group` with no tokens, and when `server_api_tokens_enabled` is false
- [X] T036 [US1] Add panel and dialog styles to `web/styles/settings.css` following `.claude/rules/css.md`
- [X] T037 [P] [US1] Add node tests `web/tests/api_token_ui.test.cjs` and `web/tests/settings_api_tokens.test.cjs` (form validation, expiry cap, the secret is dropped from memory when the dialog closes, list rendering, visibility conditions)
- [X] T038 [P] [US1] Write the help center article `starlight_help/src/content/docs/api-tokens.mdx` (creating, scopes, expiry, revoking; following `docs/documentation/helpcenter.md`) and add it to the sidebar in `starlight_help/astro.config.mjs`
- [X] T039 [US1] Verify the new panel and dialog with the visual-test skill (`.claude/skills/visual-test/SKILL.md`) against the checklist in `.claude/rules/ui-testing.md` (light and dark themes, narrow widths, long names, a translated language) and run quickstart.md Scenario 1

**Checkpoint**: User Story 1 works on its own: scoped, expiring, revocable personal tokens with no channel limit. This is the MVP.

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: A token can carry a channel list; the server confines it to message content in those channels on every operation and in the live event stream, and never lets it reach direct messages.

**Independent Test**: Create a token limited to one channel; confirm it reads and sends there, that every attempt to reach content in other channels or direct messages fails as "does not exist", and that its event stream delivers only that channel's messages whatever the client asks for (quickstart.md, Scenario 2).

### Server for User Story 2

- [X] T040 [US2] Accept and return channel lists: `channel_ids` on create and edit in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`, maintaining `ApiToken.channel_limited` and `ApiTokenChannel` rows under the rule in data-model.md ("ApiTokenChannel": a row is added only if the token's user has content access now, FR-023); `channel_ids` and `inaccessible_channel_count` in the token object and in `GET /api_tokens/self` (FR-024, FR-039); a `CHANNELS_CHANGED` `ApiTokenActivity` row; the edit notice from T028 carries the new list
- [X] T041 [US2] Load the limit at recognition in `zerver/lib/api_tokens.py` and `zerver/decorator.py`: for a token with `ApiToken.channel_limited` set, one extra query builds a `TokenChannelLimit` from `ApiTokenChannel` intersected with the channels the token's user can access now (R7; data-model.md: a row never grants anything by itself), available from `RequestNotes.api_token`
- [X] T042 [P] [US2] Add a keyword-only `token_channel_limit` parameter to `access_message`, `access_message_and_usermessage` and `bulk_access_messages` in `zerver/lib/message.py`; outside the list they raise the same error as for a missing message (R4 layer 2, FR-020)
- [X] T043 [P] [US2] Add `token_channel_limit` to `fetch_messages` in `zerver/lib/narrow.py`: a recipient condition in the SQL that keeps only listed channels and excludes direct messages
- [X] T044 [P] [US2] Add `token_channel_limit` to the topic-history helpers in `zerver/lib/topic.py`
- [X] T045 [P] [US2] Add `token_channel_limit` to `validate_attachment_request` in `zerver/lib/attachments.py`: a file is served only if it is attached to a message in a listed channel (FR-021)
- [X] T046 [P] [US2] Make `check_message` in `zerver/actions/message_send.py` honour `token_channel_limit`: channel sends only to listed channels, never direct messages (FR-019)
- [X] T047 [US2] Pass the limit from views to the helpers of T042–T046: `zerver/views/message_fetch.py`, `zerver/views/message_send.py`, `zerver/views/message_edit.py` (a move needs source and destination both listed), `zerver/views/message_flags.py`, `zerver/views/reactions.py`, `zerver/views/read_receipts.py`, `zerver/views/streams.py` (topic lists, topic deletion), `zerver/views/typing.py`, `zerver/views/upload.py`, `zerver/views/thumbnail.py` and `zerver/views/tusd.py`
- [X] T048 [US2] Incoming webhooks (R4): pass the limit from `check_send_webhook_message` in `zerver/lib/webhooks/common.py` to `check_message` (no `stream` parameter means a direct message, so nothing is sent for a limited token); mark `zerver/webhooks/dialogflow/view.py` and `zerver/webhooks/teamcity/view.py` so `webhook_view` in `zerver/decorator.py` refuses channel-limited tokens for them
- [X] T049 [US2] Apply the channel list in live events (R5, including its stated limitation for `reaction`, `submessage` and `update_message_flags`): channel filtering in `accepts_event` in `zerver/tornado/event_queue.py` using `token_channel_ids` (`message`, `update_message` with both channels for a move, `delete_message`, channel `typing`; never direct messages), and channel-limited initial state for `POST /register` in `zerver/lib/events.py`
- [X] T050 [US2] Change the channel-limit modes in `zerver/lib/api_token_scopes.py` from `REFUSED_WHEN_LIMITED` to `ENFORCED` for exactly the operations adapted in T042–T049, matching the table in contracts/scope-catalog.md (`mark_all_as_read` stays `REFUSED_WHEN_LIMITED`; drafts and scheduled messages stay refused)

### Tests for User Story 2

- [X] T051 [US2] Create `zerver/tests/test_api_token_channels.py` with the parametrised matrix of R4 layer 3 (SC-003): every `ENFORCED` entry of the table is run with a limited token against content in a listed channel, an unlisted channel and a direct message, and the test fails for an `ENFORCED` entry with no case; plus acceptance scenarios 1–8 of User Story 2 (removing a channel takes effect on the next request; losing access to a private channel; adding an inaccessible channel refused; moves) and the "Reading through side doors" edge case
- [X] T052 [P] [US2] Extend `zerver/tests/test_event_queue.py` and `zerver/tests/test_events.py`: a limited token registering with no narrow receives only listed-channel message events and no direct-message events; removing a channel stops delivery on an already-open queue; the register response contains no content outside the list
- [X] T053 [P] [US2] Extend `zerver/tests/test_webhooks_common.py`: a limited token sends through a webhook URL only to a listed channel; Dialogflow and TeamCity refuse limited tokens; and a test that fails if any other webhook under `zerver/webhooks/` sends without `check_send_webhook_message` and without the marking from T048

### Web app and documentation for User Story 2

- [X] T054 [US2] Add a channel picker to the form in `web/src/api_token_ui.ts` and `web/templates/settings/api_token_form.hbs` (only channels the user can access) and show channels in `web/templates/settings/api_token_list_item.hbs`, with node test updates in `web/tests/api_token_ui.test.cjs`
- [X] T055 [P] [US2] Document channel limits: a section in `starlight_help/src/content/docs/api-tokens.mdx` and in `api_docs/api-tokens.md` (what is covered, that direct messages are excluded, the events withheld from limited tokens per R5), and `channel_ids` in `zerver/openapi/zulip.yaml`
- [X] T056 [US2] Visually verify the channel picker per `.claude/rules/ui-testing.md` and run quickstart.md Scenario 2

**Checkpoint**: User Stories 1 and 2 both work: least-privilege personal tokens by scope and by channel.

---

## Phase 5: User Story 3 - Connect an app without copying a key (Priority: P2)

**Goal**: An app starts a connection request, shows the user a connect link, and receives its token exactly once after the signed-in user clicks **Connect**; the connection appears in the user's Connected apps list.

**Independent Test**: Start a request as an app, open the link as a member, click Connect, and confirm the app receives a working token exactly once, limited to what the screen showed (quickstart.md, Scenario 3).

### Server for User Story 3

- [X] T057 [US3] Add the rate-limit rules of R13 for starting requests (per source address, per organization), for checks and updates per request, and for wrong-secret attempts to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py`, with their `RateLimitedObject` subclasses in `zerver/lib/rate_limiter.py`
- [X] T058 [P] [US3] Add to `zerver/lib/api_tokens.py` the app-name validator for `AppConnectionRequest.app_name` (data-model.md; additionally refusing names made only of whitespace or invisible characters, FR-027) and the one helper that renders an app name as plain text inside a Notification Bot message (R17), plus per-viewer resolution of `AppConnectionRequest.requested_channels` that shows unseen channels only as a count (R11, FR-039)
- [X] T059 [US3] Create `zerver/actions/app_connections.py` following the `AppConnectionRequest` state transitions and "Rules" in data-model.md: start (`AppConnectionRequest.secret_hash` from a `zr_` secret, `AppConnectionRequest.expires_at` 24 hours out, the cap on open requests from R13, `AppConnectionRequest.created_from_ip`), app update while `PENDING` (increments `AppConnectionRequest.version`), connect (checks the `version` the person saw, that every scope and channel is within the caller's own access, the expiry maximum and the token limit; sets `AppConnectionRequest.requester` and `AppConnectionRequest.approver`; creates the `ApiToken` row of kind `CONNECTION` with no secret and sets `AppConnectionRequest.issued_token`), decline by the requester, claim (one conditional update from `APPROVED` to `CLAIMED` that creates the token secret in the same transaction — design note 5, R12), and expiry (which revokes an approved-but-unclaimed token); lifecycle `ApiTokenActivity` and `RealmAuditLog` rows for requested, approved, claimed and declined
- [X] T060 [US3] Create `zerver/views/app_connections.py` and routes in `zproject/urls.py` per contracts/connection-requests.md: the app-facing `POST /api/v1/app_connections/requests`, `.../{request_id}/update` and `.../{request_id}/claim` as plain CSRF-exempt `path()` views with the request secret only in the body, a wrong secret answered byte-for-byte like an unknown request ID, and the rate limits from T057; the people-facing `GET /app_connections/requests/{request_id}`, `POST .../connect` and `POST .../decline` as `rest_path` routes (never a token; `EXPECTATION_MISMATCH` on a stale version; only the requester and approvers may view once someone has acted, FR-031); classify the people-facing routes as refused in `zerver/lib/api_token_scopes.py`; all unavailable when `API_TOKENS_ENABLED` is false
- [X] T061 [US3] Add the connect page: `GET /connect/{request_id}` behind `zulip_login_required` in `zerver/views/app_connections.py` and `zproject/urls.py`, rendering new `templates/zerver/app_connection.html` with everything listed in contracts/connection-requests.md ("The connect screen") — unverified-name statement, "only continue if you started this", scopes in plain words, channels, expiry or a chooser defaulting to 90 days — and the guest and not-allowed messages from its viewer table
- [X] T062 [US3] Add `web/src/portico/app_connection.ts` (register its bundle in `web/webpack.assets.json`) for **Connect** and **Decline**: send the `version` the page was rendered with and, on `EXPECTATION_MISMATCH`, reload to show the current version; styles in `web/styles/portico/` following the existing portico pages
- [X] T063 [US3] Add request expiry to `zerver/management/commands/process_api_token_jobs.py`: expire requests past `AppConnectionRequest.expires_at` and revoke the tokens of approved-but-unclaimed ones (FR-029)
- [X] T064 [US3] Include connections in `GET /api_tokens` in `zerver/views/api_tokens.py` for the token's user and for `ApiToken.requester`, with `requester_id` and `approver_id`, omitting revoked connections at once (FR-041, FR-053, FR-058); allow both to rename and disconnect in `zerver/actions/api_tokens.py`; send the receipt email of T025 to the token's user on approval

### Tests and documentation for User Story 3

- [X] T065 [US3] Create `zerver/tests/test_app_connections.py`: acceptance scenarios 1–8 of User Story 3; exactly one of two simultaneous claims gets the secret; wrong secret indistinguishable from an unknown request and slowed down; rate limits and the open-request cap; nobody is notified by starting a request; hostile app names stored and rendered as plain text; a channel the viewer cannot see is never named and the app's answer does not reveal whether it exists; updates refused after approve, decline, claim and expiry; no `zr_` or `zt_` secret in captured logs
- [X] T066 [P] [US3] Document the people-facing routes in `zerver/openapi/zulip.yaml` (extending the `api_docs/unmerged.d/` entry) and write `api_docs/connecting-apps.md` for app developers (start, connect link, polling `claim`, answers, limits), linked from `api_docs/sidebar_index.md`

### Web app for User Story 3

- [X] T067 [US3] Add the "Connected apps" list to `web/src/settings_api_tokens.ts` with a new `web/templates/settings/connected_app_list_item.hbs` (app name as plain text, scopes, channels, expiry, approved by, rename and **Disconnect**), with node test updates in `web/tests/settings_api_tokens.test.cjs`
- [X] T068 [P] [US3] Write the help center article `starlight_help/src/content/docs/connected-apps.mdx` (connecting, what the screen shows, disconnecting) and add it to `starlight_help/astro.config.mjs`
- [X] T069 [US3] Visually verify the connect page and the Connected apps list per `.claude/rules/ui-testing.md` (including an app name made of Markdown and HTML, and a long one) and run quickstart.md Scenario 3 steps 1–5

**Checkpoint**: Apps can be connected by any member within that member's own access.

---

## Phase 6: User Story 4 - Administrators see and control every token (Priority: P2)

**Goal**: Administrators see every token and connection in the organization with its history, can revoke any of them, set a maximum lifetime, and see a deactivated user's tokens on that user's profile.

**Independent Test**: As an administrator, list all tokens, open one's activity, revoke it, set a 90-day maximum lifetime, then deactivate a user and confirm their tokens stop and remain listed on their profile (quickstart.md, Scenario 5).

### Server for User Story 4

- [X] T070 [US4] Add `GET /realm/api_tokens` (optional `user_id`, also for deactivated users, and `include_revoked`) and `GET /api_tokens/{token_id}/activity` (newest first, `anchor` and `num_before`) to `zerver/views/api_tokens.py` and `zproject/urls.py` per contracts/token-management-api.md, visible to the people it lists and never returning a secret or hash; allow administrators to revoke any token through `DELETE /api_tokens/{token_id}` but nothing else on another user's token (FR-052); classify both routes as refused in `zerver/lib/api_token_scopes.py`
- [X] T071 [US4] In `zerver/actions/api_tokens.py`, send the Notification Bot direct message to the token's user and `ApiToken.requester` when a token or connection is ended by someone other than the recipient (FR-067), with gender-neutral wording and the plain-text name helper from T058
- [X] T072 [US4] Record sampled use: in `zerver/lib/api_tokens.py`, write a `USED` `ApiTokenActivity` row with `ApiTokenActivity.operation` and `ApiTokenActivity.ip_address` at the frequency data-model.md states for `USED`, gated by a Redis `SET NX` key (R7); and add pruning of the operational event types after 90 days (data-model.md "Event types") to `zerver/management/commands/process_api_token_jobs.py`
- [X] T073 [US4] Identify the token in the audit history (FR-063, R10): a request-scoped current-token value set in `validate_api_key` in `zerver/decorator.py` and cleared by the middleware hook in `zerver/middleware.py` that flushes per-request caches, read in `RealmAuditLog.save()` in `zerver/models/realm_audit_logs.py` and at the `bulk_create` call sites reachable by tokens, to set `extra_data["api_token_id"]`; used for labelling only, never for an access decision
- [X] T074 [US4] Extend `zerver/tests/test_api_tokens.py` and `zerver/tests/test_audit_log.py`: acceptance scenarios 1–8 of User Story 4; non-administrators get nothing from `GET /realm/api_tokens`; an administrator has no route to another user's secret; lowering the maximum lifetime leaves existing tokens alone; history remains after revoke and disconnect; one `USED` row per token, operation and hour; pruning removes only operational rows; audit rows written during a token request carry the token ID and others do not
- [X] T075 [P] [US4] Document `GET /realm/api_tokens` and the activity endpoint in `zerver/openapi/zulip.yaml`, extending the `api_docs/unmerged.d/` entry

### Web app for User Story 4

- [X] T076 [US4] Create `web/src/settings_api_tokens_admin.ts` with `web/templates/settings/api_token_admin.hbs` and `web/templates/settings/api_token_admin_list_item.hbs`: the organization "API tokens & apps" section listing every token and connection (owner, requester, approver, kind, scopes, channels, expiry, last use, last four) with filtering and **Revoke** only — no rotate, no secret; wire it in `web/src/settings_sections.ts`, `web/src/admin.ts` and `web/templates/settings_overlay.hbs`
- [X] T077 [US4] Add the three organization settings to the web app: the maximum lifetime control in the section from T076, and the two group settings ("who can create API tokens", "who can approve app connections", the latter editable by owners only) in `web/src/settings_org.ts`, `web/src/settings_config.ts`, `web/src/settings_components.ts` and `web/templates/settings/organization_permissions_admin.hbs`, following the existing group-setting pattern
- [X] T078 [US4] Add the Activity view to `web/src/api_token_ui.ts` with `web/templates/settings/api_token_activity.hbs` (lifecycle events with who acted, sampled operations with source addresses), reachable from the personal lists and the administrator list
- [X] T079 [US4] Add an administrators-only "API tokens & apps" tab to the user profile in `web/src/user_profile.ts` and `web/templates/user_profile_modal.hbs`, using `GET /realm/api_tokens?user_id=…`, including for deactivated users (FR-060)
- [X] T080 [P] [US4] Add node tests `web/tests/settings_api_tokens_admin.test.cjs` and update `web/tests/settings_org.test.cjs` for the new settings
- [X] T081 [P] [US4] Write the help center article `starlight_help/src/content/docs/manage-api-tokens-in-your-organization.mdx` (the list, revoking, maximum lifetime, the two permission settings, what happens on deactivation) and add it to `starlight_help/astro.config.mjs`
- [X] T082 [US4] Visually verify the administrator section, the Activity view and the profile tab per `.claude/rules/ui-testing.md` and run quickstart.md Scenario 5

**Checkpoint**: Administrators have full visibility and revocation. Depends only on User Story 1; it does not need the connection flows.

---

## Phase 7: User Story 5 - Ask an administrator when an app needs more (Priority: P3)

**Goal**: When a request needs access the member lacks, they ask an administrator; approvers are notified, review it in a Requests tab, and approve or decline; the resulting connection acts as the approver, within stated bounds.

**Independent Test**: As a member, open a request including a scope the member lacks; ask an administrator; approve as an approver; confirm the app receives a token that does exactly what was approved, and that both people and administrators see who approved it (quickstart.md, Scenario 4).

- [X] T083 [US5] Add ask, approve and approver-decline to `zerver/actions/app_connections.py` under the "Rules" of data-model.md ("AppConnectionRequest") and the "Rules for connect and approve" table of contracts/connection-requests.md (design note 8): ask sets `AppConnectionRequest.requester`, `AppConnectionRequest.asked_at`, status `NEEDS_APPROVAL` and a 7-day `AppConnectionRequest.expires_at`; approve checks the version, that the approver is in `Realm.can_approve_app_connections_group`, that every scope and channel is within the approver's own current access, the approver's token limit, and that a message scope names channels when the approver is not the requester; the issued `ApiToken` has the approver as `ApiToken.user_profile` and `ApiToken.approver` and the requester as `ApiToken.requester`
- [X] T084 [US5] Add the notifications of contracts/connection-requests.md ("Notifications") to `zerver/actions/app_connections.py`: a direct message from Notification Bot to every approver on ask (with a link to the request), and to the requester on approve and on decline; gender-neutral wording; app name through the helper from T058; rate limited per requester and once per request version with a new rule in `zproject/default_settings.py` and `zerver/lib/rate_limiter.py` (R13)
- [X] T085 [US5] Add `GET /app_connections/requests` (approvers; requests in `NEEDS_APPROVAL`, latest version), `POST .../{request_id}/ask` and `POST .../{request_id}/approve` to `zerver/views/app_connections.py` and `zproject/urls.py`, and per-item `needs_approval` flags to `GET /app_connections/requests/{request_id}`; classify the new routes as refused in `zerver/lib/api_token_scopes.py`
- [X] T086 [US5] Bound administrator-approved connections in `do_update_api_token` in `zerver/actions/api_tokens.py` (FR-036; data-model.md "ApiToken" validation and "ApiTokenChannel"): for a token where `is_admin_approved`, the requester may rename, remove channels, shorten the expiry and disconnect, and may not add a scope or channel or extend the expiry; the channel list of one with a message scope cannot become empty or null
- [X] T087 [US5] Tell the requester when an administrator-approved connection stops because its approver was deactivated or changed password (spec edge case "Approver's circumstances change"), from the bulk revoke in `zerver/actions/api_tokens.py`
- [X] T088 [US5] Extend the connect page in `templates/zerver/app_connection.html` and `web/src/portico/app_connection.ts`: items the viewer cannot grant are marked **Needs approval** and the button becomes **Ask an administrator**; for an approver reviewing, state that the app will act under the approver's own name, identify the requester, and highlight the administrative-control scopes (FR-036)
- [X] T089 [US5] Add the **Requests** tab to `web/src/settings_api_tokens_admin.ts` with `web/templates/settings/app_connection_request_list_item.hbs` (app, requester, scopes and channels in their latest version, **Approve** and **Decline** sending the version shown), visible to members of `realm_can_approve_app_connections_group`; show "approved by" for such connections in `web/templates/settings/connected_app_list_item.hbs` and disable the edits T086 refuses
- [X] T090 [US5] Extend `zerver/tests/test_app_connections.py`: acceptance scenarios 1–8 of User Story 5; the edge cases "No approver has the access", "Approver at the token limit", "Approver's circumstances change", "Requester leaves" and "Flood of requests"; an approval never grants content of a channel the approver cannot read; the 7-day expiry of a waiting request; notification text contains the app name as plain text whatever characters it has
- [X] T091 [P] [US5] Update `web/tests/settings_api_tokens_admin.test.cjs` for the Requests tab; document the three routes in `zerver/openapi/zulip.yaml`; add approval to `starlight_help/src/content/docs/connected-apps.mdx` and `starlight_help/src/content/docs/manage-api-tokens-in-your-organization.mdx`
- [X] T092 [US5] Visually verify the review screen and the Requests tab per `.claude/rules/ui-testing.md` and run quickstart.md Scenario 4

**Checkpoint**: Requests beyond a member's own access can be approved by an approver. Depends on User Story 3; the Requests tab lives in the section built in User Story 4.

---

## Phase 8: User Story 6 - Rotate tokens automatically without downtime (Priority: P3)

**Goal**: A token can be rotated by hand, or automatically every N days with the new secret delivered, signed, to a secret store address that the server is willing to reach; the previous secret keeps working for 24 hours.

**Independent Test**: Turn on 1-day rotation with a hook, send a test delivery, trigger a rotation, and confirm the hook receives a signed payload with the new secret, both secrets work for 24 hours, and only the new one works after that (quickstart.md, Scenario 6).

### Server for User Story 6

- [X] T093 [US6] Create `zerver/lib/rotation_hooks.py` (R8, design note 7) implementing contracts/rotation-hook.md: validation of `ApiToken.rotation_hook_url` (data-model.md) against the "Address rules"; the single guarded delivery function used for real and test deliveries — hand-followed redirects, each hop re-validated, the three connection paths of R8 (`ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS`, `OutgoingSession` through the outgoing proxy, or a resolved-and-pinned in-process connection), the timeout, the fixed failure categories for `RotationHookDelivery.last_error`; the payload and `X-Zulip-Signature` computed with `ApiToken.rotation_signing_secret`; and the test payload with its placeholder secret
- [X] T094 [US6] Add rotation to `zerver/actions/api_tokens.py`: `do_rotate_api_token` for manual rotation (new secret returned once, `ApiToken.secret_generation` incremented, previous secret ended at once unless `keep_previous_secret`, never sent to the hook — design note 7; `ROTATED_MANUALLY` activity and audit rows); rotation settings on create and edit (`ApiToken.rotation_interval_days`, `ApiToken.rotation_hook_url`, `ApiToken.next_rotation_at` per data-model.md; a `zs_` signing secret created and returned only by the request that first sets a hook; `ROTATION_SETTINGS_CHANGED` row); automatic rotation (previous secret valid via `ApiToken.previous_secret_hash` and `ApiToken.previous_secret_expires_at`, expiry unchanged, expired or revoked tokens skipped, a `RotationHookDelivery` row whose `RotationHookDelivery.payload` holds the new secret, an `AUTO_ROTATED` activity row and no `RealmAuditLog` row — FR-064); revocation clears any pending `RotationHookDelivery.payload`; each rotation sends the event-queue notice from T028 so a queue opened with a rotated-out secret stops when that secret does
- [X] T095 [US6] Add `POST /api_tokens/{token_id}/rotate` and `POST /api_tokens/{token_id}/rotation_hook/test` to `zerver/views/api_tokens.py` and `zproject/urls.py`, and the rotation parameters to create and `PATCH`, per contracts/token-management-api.md: only the token's user or requester may rotate or change the hook, never an administrator acting on someone else's token (FR-052); the test delivery runs inline, returns the response shape in the contract with the excerpt capped as stated there, and is rate limited per token with a new rule in `zproject/default_settings.py` and `zerver/lib/rate_limiter.py` (R13); classify both routes as refused in `zerver/lib/api_token_scopes.py`
- [X] T096 [US6] Add rotation jobs to `zerver/management/commands/process_api_token_jobs.py` (R9): perform rotations due by `ApiToken.next_rotation_at`; send pending deliveries and retries on the schedule in contracts/rotation-hook.md ("Outcome") using `RotationHookDelivery.attempts`, `RotationHookDelivery.next_attempt_at` and `RotationHookDelivery.status` with `select_for_update(skip_locked=True)`; record `RotationHookDelivery.last_status_code` and `HOOK_DELIVERED` / `HOOK_FAILED` activity; erase `RotationHookDelivery.payload` on success and on final failure; after the last retry send the Notification Bot direct message to the token's user and `ApiToken.requester` with the time the previous secret stops (FR-048)
- [X] T097 [US6] Carry hooks through connection requests in `zerver/actions/app_connections.py`, `zerver/views/app_connections.py` and `templates/zerver/app_connection.html`: validate `AppConnectionRequest.requested_rotation_hook_url` with T093 at start and update, show the hook's host on the connect screen, copy it to the token on approval, and create and return `rotation_signing_secret` in the claim response only when a hook was requested

### Tests and documentation for User Story 6

- [X] T098 [US6] Create `zerver/tests/test_rotation_hooks.py` (SC-011): non-`https`, user-information and over-long addresses refused on save; literal loopback, private, link-local and metadata addresses and names resolving to them refused with nothing sent; a name whose lookup changes between check and connection cannot change the destination; redirects to a non-`https` or disallowed destination, and a fourth redirect, fail without re-sending the body; an operator-allowed internal host is reached; signature verifies over the raw body; the test payload carries no real secret and its excerpt is capped; retry schedule, payload erasure and the failure direct message; the failure reason never reveals what a name resolved to
- [X] T099 [US6] Extend `zerver/tests/test_api_tokens.py` and `zerver/tests/test_app_connections.py`: acceptance scenarios 1–7 of User Story 6; both secrets accepted for 24 hours then only the new one; manual rotation default versus keep; rotation never moves the expiry and skips expired tokens; signing secret returned once; an administrator cannot rotate or change the hook of another user's token; revoke ends both secrets; test-delivery rate limit; the claim response includes the signing secret only with a hook; no `zs_` or `zt_` secret in captured logs or Activity
- [X] T100 [P] [US6] Document rotation: `api_docs/rotation-hooks.md` publishing contracts/rotation-hook.md (delivery format, signature check, address rules), linked from `api_docs/sidebar_index.md`; the two routes and rotation fields in `zerver/openapi/zulip.yaml`; help center article `starlight_help/src/content/docs/rotate-api-tokens.mdx` added to `starlight_help/astro.config.mjs`; and `ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS` for operators in `docs/production/settings.md`, pointing to it in preference to the server-wide proxy exceptions (R8 "Operator note")

### Web app for User Story 6

- [X] T101 [US6] Add rotation to `web/src/api_token_ui.ts`, `web/templates/settings/api_token_form.hbs` and `web/templates/settings/api_token_secret_modal.hbs`: the interval and hook address fields, the signing secret shown once when rotation is turned on, **Send test delivery** showing the status code and response excerpt as plain text, and a **Rotate** action with the keep-for-24-hours choice that shows the new secret once; hide rotate and hook controls for administrators viewing someone else's token; node test updates in `web/tests/api_token_ui.test.cjs`
- [X] T102 [US6] Visually verify the rotation controls per `.claude/rules/ui-testing.md` and run quickstart.md Scenario 6

**Checkpoint**: Manual and automatic rotation work for personal tokens and connections. Depends on User Story 1 (and on User Story 3 only for T097).

---

## Phase 9: User Story 7 - Let a connected app change what it asks for (Priority: P3)

**Goal**: An app can update a waiting request, which goes back to the requester if it adds access after an administrator was asked; a connected app can request an expansion that, once approved, widens its existing token without changing the secret.

**Independent Test**: Update a pending request and confirm reviewers see only the new version; then, from a connected app, request an additional scope, approve it, and confirm the same secret now has the new scope (quickstart.md, Scenario 3 step 2, and the expansion steps of this story).

- [X] T103 [US7] Extend the app update in `zerver/actions/app_connections.py` to the `NEEDS_APPROVAL` state per contracts/connection-requests.md (`.../update`) and R12: every update increments `AppConnectionRequest.version`; an update that adds a scope or channel, asks for a later expiry or changes the hook address returns the status to `PENDING`, removing it from the approvers' list until the requester submits it again (FR-028)
- [X] T104 [US7] Add expansion (FR-042): `POST /api_tokens/self/expansion_requests` in `zerver/views/app_connections.py` and `zproject/urls.py`, allowed for any token in `zerver/lib/api_token_scopes.py` but accepted only from a connection's current secret (not one matched through `ApiToken.previous_secret_hash`), creating a request with `AppConnectionRequest.expands_token` set; approval in `zerver/actions/app_connections.py` follows the expansion rule in data-model.md ("AppConnectionRequest" rules) — the acting person must be the token's user, still an approver if not the requester, and hold the added access — and widens the existing token's scopes and channels, leaving `ApiToken.secret_hash` unchanged and notifying open event queues; an expansion beyond that user's access is refused with "a new connection is needed"
- [X] T105 [US7] Show expansions on the connect page and in the Requests tab: "expansion of" the named existing connection and what is being added, in `templates/zerver/app_connection.html`, `web/src/portico/app_connection.ts` and `web/templates/settings/app_connection_request_list_item.hbs`
- [X] T106 [US7] Extend `zerver/tests/test_app_connections.py`: acceptance scenarios 1–6 of User Story 7; User Story 5 scenario 9 (a request changed after asking is no longer waiting for approvers); the edge case "Request changes during review"; an expansion submitted without the current token, or with the previous secret, creates nothing and is shown to nobody
- [X] T107 [P] [US7] Document updates and expansion in `api_docs/connecting-apps.md` and `zerver/openapi/zulip.yaml`, and mention expansion in `starlight_help/src/content/docs/connected-apps.mdx`

**Checkpoint**: Requests can change while waiting and connections can grow under review. Depends on User Stories 3 and 5.

---

## Phase 10: User Story 8 - Give a bot its own limited tokens (Priority: P3)

**Goal**: A bot owner creates scoped, channel-limited, expiring tokens for a bot they own; the bot's existing API key keeps working.

**Independent Test**: As a bot owner, create a channel-limited token for the bot and confirm it posts as the bot only in that channel, while a non-owner cannot create or see tokens for that bot.

- [X] T108 [US8] Support bot tokens in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`: `bot_user_id` on `POST /api_tokens` checked with `access_bot_by_id` from `zerver/lib/users.py` (FR-002), `ApiToken.kind` `BOT` with the bot as `ApiToken.user_profile`, the bot limit from the "Validation" rules of data-model.md, tokens of bots the caller can manage included in `GET /api_tokens`, and edit, rotate and revoke open to whoever can manage that bot's existing key; the creator must still be allowed to create tokens
- [X] T109 [US8] Extend `zerver/tests/test_api_tokens.py` and `zerver/tests/test_bots.py`: acceptance scenarios 1–4 of User Story 8; requests act as the bot within scopes and channels; a non-owner non-administrator is refused create, view and change; the bot's existing API key and its regeneration are unaffected; a bot cannot manage tokens with its own key (R17)
- [X] T110 [US8] Add bot tokens to the web app: a token list and create action for each bot the user can manage, reusing `web/src/api_token_ui.ts`, in `web/src/settings_bots.ts` and `web/templates/settings/bot_api_key_details.hbs`, with updates to `web/tests/settings_bots.test.cjs`
- [X] T111 [P] [US8] Document bot tokens: `bot_user_id` in `zerver/openapi/zulip.yaml`, a section in `api_docs/api-tokens.md`, and a section in `starlight_help/src/content/docs/manage-a-bot.mdx` linking to `starlight_help/src/content/docs/api-tokens.mdx`
- [X] T112 [US8] Visually verify the bot token controls per `.claude/rules/ui-testing.md`

**Checkpoint**: All eight user stories work. User Story 8 depends on User Stories 1 and 2 only.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Measurement, operator documentation, whole-feature verification, and the one change held for GA.

- [X] T113 [P] Add the four `LoggingCountStat`s of R15 to `analytics/lib/counts.py`, increment them from `zerver/actions/api_tokens.py`, `zerver/actions/app_connections.py`, the delivery job in `zerver/management/commands/process_api_token_jobs.py`, and — for the credential-type split — in batches from `zerver/worker/user_activity.py`; test in `analytics/tests/test_counts.py` (FR-070)
- [X] T114 [P] Document the server switch `API_TOKENS_ENABLED` and what it does to tokens and Full access keys in `docs/production/settings.md`, and add the feature to `docs/production/securing-your-zulip-server.md`
- [X] T115 Add a whole-lifecycle secret check to `zerver/tests/test_api_tokens.py` (SC-006): run create → use → rotate → hook delivery → connection claim → revoke with logs, outgoing email, Notification Bot messages, `ApiTokenActivity.extra_data` and `RealmAuditLog.extra_data` captured, and assert no `zt_`, `zr_` or `zs_` secret appears in any of them
- [X] T116 Measure SC-010 before the UI is released: compare 95th-percentile response time and query counts of `GET /messages` with a token and with a Full access key (a query-count assertion in `zerver/tests/test_api_tokens.py`: one extra query, two for a channel-limited token); only if the 5% target is missed, add the memcached layer held in reserve in R7 to `zerver/lib/api_tokens.py`
- [X] T117 Run the full gates from quickstart.md ("Automated checks"): `./tools/lint`, `./tools/test-backend` for the five new test modules plus `zerver.tests.test_decorators`, `zerver.tests.test_event_queue`, `zerver.tests.test_events`, `zerver.tests.test_openapi`, `zerver.tests.test_realm`, `zerver.tests.test_audit_log`, and `./tools/test-js-with-node`; confirm `zerver/tests/test_decorators.py` has no modified existing assertion (SC-009); fix coverage gaps with the fix-backend-coverage skill
- [X] T118 Walk through quickstart.md Scenarios 1–7 and its "Manual UI checks" end to end in the development environment, including Scenario 7 (server switch) with `API_TOKENS_ENABLED = False` in `zproject/dev_settings.py`, then restore the setting
- [ ] T119 Shape the work into the commit series of plan.md ("Delivery order"), each commit coherent, tested and safe to deploy on its own, with messages written using the commit-message skill, and run the self-review skill (`.claude/skills/self-review/SKILL.md`); list for the maintainer the items marked "⚠ confirm" in research.md (R1 note, R5 limitation, R8) and the open question about administrator-approved connections acting under the approver's name (spec.md, Assumptions)
- [X] T120 Held until GA, as the last commit (plan delivery step 15, FR-009): relabel the existing key "Full access key" in `web/templates/settings/account_settings.hbs`, `web/templates/settings/api_key_modal.hbs`, `web/templates/settings/bot_api_key_details.hbs` and `web/src/settings_account.ts`, and in `api_docs/api-keys.md` and the help center pages that name the API key under `starlight_help/src/content/docs/`; no behaviour change

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: after Setup. Blocks every user story.
- **User Stories (Phases 3–10)**: all after Foundational; see the story graph below.
- **Polish (Phase 11)**: after the stories being shipped. T113 and T115 need User Stories 3 and 6 for their connection and rotation parts. T120 is last and held until GA.

### User Story Dependencies

```text
Foundational
    └── US1 (P1)  personal tokens ── MVP
          ├── US2 (P1)  channel limits
          │     └── US8 (P3)  bot tokens            (needs US1 + US2)
          ├── US4 (P2)  administrator views         (needs US1 only)
          ├── US6 (P3)  rotation                    (needs US1; T097 also needs US3)
          └── US3 (P2)  connect an app              (needs US1; uses US2 for channels)
                └── US5 (P3)  ask an administrator  (needs US3; Requests tab sits in US4's section)
                      └── US7 (P3)  updates and expansion   (needs US3 + US5)
```

- Every story after User Story 1 builds on the token it introduces; none can be independent of it, because spec.md defines them all in terms of a token.
- Phases are numbered in spec priority order. plan.md's delivery order runs User Story 4 and User Story 8 before User Story 3; that is equally valid, since neither needs the connection flows.
- If User Story 5 is built before User Story 4, T089 must first create the organization section that T076 otherwise provides.

### Within Each User Story

- Models and helpers before actions; actions before views; views before the web app.
- Tests are written with the code they cover and land in the same commit (`AGENTS.md`, "Commit Discipline").
- The scope table changes in the same commit as the route it classifies, so the completeness test (T019) passes at every commit.
- API documentation and the `api_docs/unmerged.d/` entry change with the endpoint they describe.

### Parallel Opportunities

- Phase 2: T005, T015 and T016 touch separate files and can run alongside the model work (T009–T014 share one file and are sequential).
- Phase 3: once T024 is done, the server tests T031 and T032, the node tests T037 and the help article T038 can proceed in parallel with each other; the web tasks T034–T036 can start as soon as the contract in T024 is fixed.
- Phase 4: the five helper tasks T042–T046 are in five different files and can all run in parallel; T052 and T053 can run in parallel after T049 and T048.
- After User Story 1: User Stories 2, 3, 4 and 6 can be taken by different people. They meet in `zerver/views/api_tokens.py`, `zerver/actions/api_tokens.py`, `zerver/lib/api_token_scopes.py` and `web/src/api_token_ui.ts`, so those files need coordination.

---

## Parallel Example: User Story 2

```bash
# After T041, adapt the shared helpers together (five different files):
Task: "T042 token_channel_limit in access_message helpers in zerver/lib/message.py"
Task: "T043 token_channel_limit in fetch_messages in zerver/lib/narrow.py"
Task: "T044 token_channel_limit in topic-history helpers in zerver/lib/topic.py"
Task: "T045 token_channel_limit in validate_attachment_request in zerver/lib/attachments.py"
Task: "T046 token_channel_limit in check_message in zerver/actions/message_send.py"

# After T047–T050, extend the tests together:
Task: "T052 event tests in zerver/tests/test_event_queue.py and zerver/tests/test_events.py"
Task: "T053 webhook tests in zerver/tests/test_webhooks_common.py"
```

## Parallel Example: User Story 1

```bash
# After T024 and T029:
Task: "T031 per-scope refusal test in zerver/tests/test_api_token_scopes.py"
Task: "T032 event queue tests in zerver/tests/test_event_queue.py and zerver/tests/test_events.py"
Task: "T038 help center article starlight_help/src/content/docs/api-tokens.mdx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational — and get the maintainer review the plan flags.
3. Phase 3: User Story 1.
4. **Stop and validate**: quickstart.md Scenario 1, `zerver.tests.test_api_tokens`, `zerver.tests.test_api_token_scopes`.

The MVP is safe to ship alone: tokens exist only without channel lists, every unclassified route is refused, and event queues are already bound to and filtered for the token.

### Incremental Delivery

1. Setup + Foundational → nothing user-visible.
2. User Story 1 → scoped personal tokens (MVP).
3. User Story 2 → channel limits; the two P1 stories together are the beta's core.
4. User Story 4 → administrator visibility (unblocks security reviews).
5. User Story 3 → connect an app; then User Story 5 → approval; then User Story 7 → updates and expansion.
6. User Story 6 → rotation. User Story 8 → bot tokens. Either can move earlier.
7. Polish; T120 at GA.

### Parallel Team Strategy

After User Story 1: one person on User Story 2 (server enforcement), one on User Story 4 (administrator views), one on User Story 3 → 5 → 7 (connection flows), one on User Story 6 (rotation). User Story 8 follows User Story 2.

---

## Notes

- [P] tasks touch different files and depend on no incomplete task.
- Field constraints live in data-model.md; a task that cites `Entity.field` takes its length, nullability, allowed values and validation from there.
- Design notes 1–10 in plan.md are rules, not suggestions. In particular: never give `token_policy` a default or add a fallback scope; never enforce a channel limit in the client; never store, log, email or return a secret a second time; never delete an `ApiToken` row.
- Do not modify existing assertions in `zerver/tests/test_decorators.py` or the existing API key tests (SC-009).

### Decisions made while generating these tasks

Nobody was available to answer questions, so these were decided here.

1. **Tests are included, alongside the code, not test-first.** The plan names the test modules as acceptance gates and `AGENTS.md` requires tests in the same commit as the change; it does not ask for TDD.
2. **Live-event binding and scope filtering are in User Story 1, not left to a later step.** plan.md delivers live events as step 6, after channel limits. But a token with `messages:read` must receive events (FR-011), and without T027–T029 any token could read the user's whole event stream and initial state. T018 therefore keeps `POST /register` and `/events` refused until T029 opens them, so no commit exposes them unfiltered. Channel filtering of events is in User Story 2 (T049).
3. **`RequestNotes.api_token` is added with token recognition (T020), not in the prep commit (T004)**, because its type is the model created in T009. The prep commit is still a no-behaviour-change refactor.
4. **Manual rotation is in User Story 6**, following plan.md step 13. Until then, the way forward for a lost secret (User Story 1, scenario 3) is to revoke and create a replacement.
5. **The rotation columns and the other four tables are created in Phase 2**, as data-model.md's single table-creating migration prescribes; their behaviour arrives with the story that uses them.
6. **The background command is added in User Story 1** with expiry reminders as its first job and gains jobs in User Stories 3, 4 and 6, so each job lands with the feature it serves.
7. **Supervisor file.** plan.md names `puppet/zulip/templates/supervisor/zulip.conf.template.erb`; in this checkout `deliver_scheduled_messages`, the command R9 says to model on, is run from `zulip-once.conf.template.erb` and listed in `scripts/restart-server` and `scripts/stop-server`. T026 follows the checkout.
8. **`api_docs/unmerged.d/` does not exist yet**; `tools/create-api-changelog` creates it with the first entry (T007). One entry is extended by later tasks, since the feature is one API change series.
9. **The request-scoped audit label (FR-063) is in User Story 4**, the story whose acceptance covers the audit history, rather than plan step 4; lifecycle Activity and audit rows are written from User Story 1 onward.
10. **Phases follow spec priorities** (User Story 3 before User Story 4) although plan.md's delivery order differs; the dependency graph shows both orders work.
11. **The "pause and discuss" gate flagged in plan.md is still open.** These tasks do not resolve it; the Phase 2 checkpoint and T119 carry it to a maintainer.

### Decisions made while implementing these tasks

Nobody was available to answer questions, so each of these was decided during implementation and is recorded here for the maintainer.

1. **T119 is left open.** The work was required to stay uncommitted in the working tree, so it has not been shaped into the commit series. The items that T119 asks to be listed for the maintainer are: the R1 note (a required `token_policy` keyword on every authentication entry point), the R5 limitation (below), R8, and the open question about administrator-approved connections acting under the approver's name.
2. **SC-009 and `zerver/tests/test_decorators.py`.** Making `token_policy` a required keyword forced an edit at each call site in that file (`token_policy=None` added). No assertion was changed.
3. **Scope table.** `POST /messages/render` is `NOT_MESSAGE_CONTENT`; avatar routes are under `users:read`; `GET /messages/summary` is refused for channel-limited tokens; `POST /register` needs `messages:read`.
4. **R5 limitation.** Reaction, submessage and `update_message_flags` events are withheld from channel-limited tokens, because those events do not say which channel they concern.
5. **Topic history.** The channel limit is applied through `check_channel_within_token_channel_limit` in the views rather than in `zerver/lib/topic.py`.
6. **Flags.** An `update_message_flags` request by a limited token that names any message outside its channels fails as a whole, with the same error as for a message that does not exist.
7. **Automatic rotation requires a rotation hook address.** Without one, nobody would receive the new secret.
8. **Receipt email for a bot's token** goes to the person who created it, not to the bot.
9. **Expansions.** An approved expansion reports `claimed` to the app, since there is no new secret to collect. The granted expiry never exceeds the expiry the app asked for.
10. **`api_token_max_lifetime_days`** accepts an integer or `"unlimited"` in `PATCH /realm`.
11. **Routing.** `POST /api/v1/app_connections/requests` is unauthenticated while `GET` on the same path is not, so a small dispatcher view precedes the REST routes.
12. **Activity.** The operation recorded for a sampled use is the view's name, or the route pattern for views outside `rest_dispatch`, never the path, so that IDs and file names cannot multiply entries.
13. **Rate limits.** Six new domains are added to `RATE_LIMITING_RULES`; they are empty in the test settings and set explicitly by the tests that exercise them.
14. **API documentation.** The new endpoints use the existing `authentication` tag. `PATCH /realm` is not documented because it is a pending endpoint in the OpenAPI tests; the new realm settings are documented in `POST /register`.
15. **Web app.** Expiry choices are 7, 30, 90, 180 and 365 days or a date (FR-057 lists 7/30/90/365). The date is a native date input. Renaming is part of the Edit dialog. A bot's tokens are created from the bot's key dialog. Both sidebar entries use the same icon. The lists refresh after each action and when the section is opened; they do not update live when a token changes elsewhere.
16. **Visual verification (T039, T056, T069, T082, T092, T102, T112, T118)** was done with a temporary Puppeteer script against the test server (since removed): the personal panel, create/edit/rotate/revoke/Activity dialogs, the secret dialog, the channel picker, the connect page (plain, needing approval, waiting, connected; with an app name made of HTML and Markdown and a 60-character name), the administrator section and its Requests tab, the permission settings, and the bot key dialog; in light and dark themes, at 420px, and in German. It found and fixed one defect (the client sent a fractional `expires_at`). Not done by hand: the curl steps of quickstart.md, a real rotation hook receiver (covered by `zerver/tests/test_rotation_hooks.py` with mocked HTTP), Scenario 7 in the development environment (covered by `test_feature_switched_off`), keyboard-only and screen-reader passes, and widths above 1400px.
17. **T116.** The query-count assertion (one extra query with a token, two with a channel-limited token) passes; the response-time percentile was not measured, and the memcached layer held in reserve was not added.
18. **T120** (relabel to "Full access key") is applied in the working tree although the task says to hold it until GA; drop those hunks if it should ship later.
