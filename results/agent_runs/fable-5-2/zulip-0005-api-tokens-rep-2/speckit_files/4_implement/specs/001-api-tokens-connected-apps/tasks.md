---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks ARE included. The specification does not ask for TDD, but plan.md names the test modules, quickstart.md makes the automated checks the definition of done, and the repository rules (`AGENTS.md`, `.claude/rules/testing.md`) require tests in the same commit as every server change with complete backend coverage. Test tasks are therefore listed after the implementation tasks they cover and are committed together with them, not written first.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root. References such as "R5" are sections of [research.md](./research.md); "FR-…" and "US… scenario …" are in [spec.md](./spec.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are included in every description

## Path Conventions

Existing Zulip monorepo (plan.md "Project Structure"): server in `zerver/` and `zproject/`, web client in `web/`, server-rendered templates in `templates/zerver/`, deployment in `puppet/zulip/`, documentation in `starlight_help/`, `api_docs/` and `docs/`. No new top-level directory.

## Rules that apply to every task

- Follow `AGENTS.md` and the rule files under `.claude/rules/` (Python, frontend, CSS, testing, UI testing, API changelog). Each commit is one minimal coherent idea, passes `./tools/lint` and its tests, and is safe to deploy alone. Use the `/commit-message` skill for every commit message.
- Every new or changed endpoint, event and realm setting is documented in `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX)` and the `api_docs/unmerged.d/` entry created in T003 (research R15), in the same commit as the code.
- No token secret, poll secret or signing secret is ever assigned to a model field (other than `ApiToken.rotation_hook_signing_secret`), queued, logged, or written to an audit or activity row (FR-008, research R2/R3).
- **Merge gate**: this feature is security-sensitive, adds migrations and API surface, and spans several subsystems. Per plan.md "Complexity Tracking", nothing is merged before maintainers have reviewed the seven decisions in research.md "Decisions to confirm with maintainers" and the decisions recorded at the end of this file.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm a clean starting point and add the server switch and changelog file every later task uses

- [X] T001 Confirm the development environment is provisioned (`./tools/provision` if a tool reports it outdated) and record a passing baseline of `./tools/test-backend zerver.tests.test_decorators zerver.tests.test_event_queue zerver.tests.test_events zerver.tests.test_audit_log zerver.tests.test_realm zerver.tests.test_users zerver.tests.test_outgoing_http` before any change to `zerver/`
- [X] T002 [P] Add `API_TOKENS_ENABLED = True` to `zproject/default_settings.py` and a commented entry describing it to `zproject/prod_settings_template.py` (research R12, FR-048)
- [X] T003 [P] Run `tools/create-api-changelog` to create the feature's `api_docs/unmerged.d/ZF-*.md` file and use its `ZF-` identifier in every `**Changes**` note added by later tasks, per `.claude/rules/api-changelog.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: No-op preparation, the token tables, the realm settings and the shared types that every user story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Nothing in this phase changes behaviour for existing credentials.

- [X] T004 Pass the per-route view flags from `rest_dispatch` in `zerver/lib/rest.py` into `authenticated_rest_api_view` in `zerver/decorator.py` as an unused keyword argument (plan.md Implementation Sequence step 1); verify as a no-op with a test in `zerver/tests/test_decorators.py`
- [X] T005 [P] Create `zerver/lib/api_tokens.py` with the frozen dataclasses `ChannelLimit` (`permits_channel`, `permits_message`, `recipient_ids`) and `ApiTokenContext` as defined in data-model.md "Non-persistent types", plus `generate_api_token_secret()` (`zt_` + 40 characters from `secrets`), `hash_api_token_secret()` (hex SHA-256), `has_api_token_format()` and the last-four helper (research R2, FR-007); unit tests in new `zerver/tests/test_api_tokens.py`
- [X] T006 Add `api_token: ApiTokenContext | None = None` to `RequestNotes` in `zerver/lib/request.py` and `get_api_token_channel_limit(request)` to `zerver/lib/api_tokens.py`, returning `None` when the request was not made with a token (depends on T005)
- [X] T007 [P] Add `ApiTokenScopeRequiredError` (403, `API_TOKEN_SCOPE_REQUIRED`, optional `required_scope`) and `ApiTokenChannelNotAllowedError` (403, `API_TOKEN_CHANNEL_NOT_ALLOWED`) with their `ErrorCode` members to `zerver/lib/exceptions.py`, with the messages in contracts/rest-api.md "Errors"
- [X] T008 [P] Create `zerver/lib/api_token_scopes.py` with the nine-scope catalog of FR-012, translatable plain-word descriptions for each scope (FR-013), a `check_scopes_in_catalog` validator, and the event-type-to-scope map from contracts/scope-catalog.md "Real-time event types by scope"; unit tests in new `zerver/tests/test_api_token_scopes.py`
- [X] T009 Create the `ApiToken` model in new `zerver/models/api_tokens.py` implementing every field as defined in data-model.md: `ApiToken.id`, `ApiToken.realm`, `ApiToken.user_profile`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.scopes`, `ApiToken.channel_limited`, `ApiToken.secret_hash`, `ApiToken.secret_last_four`, `ApiToken.previous_secret_hash`, `ApiToken.previous_secret_valid_until`, `ApiToken.pending_secret_hash`, `ApiToken.expires_at`, `ApiToken.created_at`, `ApiToken.created_by`, `ApiToken.last_used_at`, `ApiToken.rotation_interval_days`, `ApiToken.next_rotation_at`, `ApiToken.rotation_hook_url`, `ApiToken.rotation_hook_signing_secret`, `ApiToken.requester`, `ApiToken.approver`, `ApiToken.app_name`, `ApiToken.expiry_reminders_sent`, `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.revocation_reason`, with the indexes, unique constraints and check constraints of data-model.md "ApiToken → Indexes and constraints" and the derived `is_active`, `is_elevated` and `manager` properties of "Derived values"
- [X] T010 Add the `ApiTokenChannel` model (data-model.md `ApiTokenChannel.api_token`, `ApiTokenChannel.stream`, unique together) and the `ApiTokenActivity` model (data-model.md `ApiTokenActivity.api_token`, `ApiTokenActivity.realm`, `ApiTokenActivity.event_type`, `ApiTokenActivity.acting_user`, `ApiTokenActivity.event_time`, `ApiTokenActivity.capability`, `ApiTokenActivity.ip_address`, `ApiTokenActivity.extra_data`, index `(api_token, event_time)`) to `zerver/models/api_tokens.py`
- [X] T011 Export the three models from `zerver/models/__init__.py`, generate the migration creating their tables in `zerver/migrations/` (next number after the current latest), register the tables in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`, and run `./tools/test-migrations` and `./tools/test-backend zerver.tests.test_import_export`
- [X] T012 [P] Add the `AuditLogEventType` values `API_TOKEN_CREATED`, `API_TOKEN_APPROVED`, `API_TOKEN_ACCESS_CHANGED`, `API_TOKEN_ROTATED` and `API_TOKEN_REVOKED` to `zerver/models/realm_audit_logs.py` (data-model.md "Changes to existing models → RealmAuditLog", research R9)
- [X] T013 Add data-model.md `Realm.can_create_api_tokens_group`, `Realm.can_approve_app_connections_group` and `Realm.max_api_token_lifetime_days` to `zerver/models/realms.py` (both groups registered in `REALM_PERMISSION_GROUP_SETTINGS`, the lifetime in `property_types`), with the add-nullable / backfill / make-non-null migrations in `zerver/migrations/` following the `can_create_bots_group` precedent, and realm-creation defaults in `zerver/actions/create_realm.py`
- [X] T014 Expose the three settings of T013: `PATCH realm` parameters in `zerver/views/realm.py` (`can_approve_app_connections_group` owner-only; lifetime restricted to the values in data-model.md `Realm.max_api_token_lifetime_days`), `realm_*` keys and `server_api_tokens_enabled` in `fetch_initial_state_data` and realm update events in `zerver/lib/events.py` and `zerver/lib/event_schema.py`, documentation in `zerver/openapi/zulip.yaml`, and tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` (contracts/rest-api.md "Organization settings", contracts/events.md "Initial state")
- [X] T015 [P] Add `realm_can_create_api_tokens_group`, `realm_can_approve_app_connections_group`, `realm_max_api_token_lifetime_days` and `server_api_tokens_enabled` to the schemas in `web/src/state_data.ts` and to the page-parameter fixtures used by `web/tests/` so `./tools/test-js-with-node` passes (depends on T014)

**Checkpoint**: Foundation ready. Existing API-key, realm and event tests pass unchanged; no token can yet authenticate.

---

## Phase 3: User Story 1 - Create a scoped, expiring personal token (Priority: P1) 🎯 MVP

**Goal**: A member creates a named, scoped, expiring token for themselves or a bot they own, sees the secret once, and a script using it can do only what its scopes and its user's permissions allow. The Full access key is untouched.

**Independent Test**: quickstart.md Scenario 1. Create a token with only `messages:read` and a 7-day expiry; it reads messages, is refused with `API_TOKEN_SCOPE_REQUIRED` when sending or managing tokens, fails exactly like a wrong key after revocation or expiry, and the Full access key works throughout.

**Scope note**: Tokens created in this phase have no channel list (the `channel_ids` parameter arrives in US2), and `POST register` / `GET events` / `DELETE events` stay undeclared, and therefore refused for tokens, until server-side event filtering lands in US2. `check_api_token_request` nevertheless implements the channel-limited refusal from the start so the system is fail-closed.

### Implementation for User Story 1

- [X] T016 [US1] Add the `api_token_by_secret_hash` cache key and its flush helper to `zerver/lib/cache.py`, and `access_api_token_by_secret(realm, email, secret)` to `zerver/lib/api_tokens.py`: lookup by data-model.md `ApiToken.secret_hash` through memcached, clock comparison against `ApiToken.expires_at` and `ApiToken.revoked_at` on every call, email and realm match, active user, `API_TOKENS_ENABLED`; every failure raises `InvalidAPIKeyError` (research R1, R2; FR-009)
- [X] T017 [US1] Branch in `access_user_by_api_key` in `zerver/decorator.py`: a `zt_`-shaped credential is resolved with T016, sets `RequestNotes.api_token` and returns the token's user; every other credential follows the existing code path unchanged (FR-007, FR-067)
- [X] T018 [US1] Implement `check_api_token_request(request, view_flags)` in `zerver/lib/api_token_scopes.py` with the three refusal rules of research R4 (no `token_scope:*`/`token_self` flag; scope not held; channel-limited token on a route without `token_channel_aware`)
- [X] T019 [US1] Call `check_api_token_request` after token authentication in `authenticated_rest_api_view`, `webhook_view` (requires `messages:send`) and `authenticated_uploads_api_view` in `zerver/decorator.py`, and in `authenticate_user` in `zerver/views/tusd.py` (requires `messages:send`), so every entry point enforces identically (FR-007); existing rate limiting and failed-authentication limits apply to the token's user (FR-011)
- [X] T020 [US1] Declare `token_scope:<scope>` view flags on every existing route in `zproject/urls.py` exactly as assigned in contracts/scope-catalog.md "Assignment", except `register` and `events` (declared in US2); add no `token_channel_aware` flag yet
- [X] T021 [US1] Add the route-walking test to `zerver/tests/test_api_token_scopes.py`: every method of every `rest_path` and every API-key-authenticated `path()` in `zproject/urls.py` has a `token_scope:*`/`token_self` flag or appears in an explicit never-available list matching contracts/scope-catalog.md "Never available to tokens"; plus one allow and one deny test per scope and a test that every never-available route returns `API_TOKEN_SCOPE_REQUIRED` (FR-005, FR-006, US1 scenarios 2–4)
- [X] T022 [US1] Refuse a `PATCH realm` made with a token when it changes `can_create_api_tokens_group`, `can_approve_app_connections_group` or `max_api_token_lifetime_days` in `zerver/views/realm.py` (contracts/scope-catalog.md "organization:manage"), with a test in `zerver/tests/test_api_token_scopes.py`
- [X] T023 [US1] Create `zerver/actions/api_tokens.py` with `do_create_api_token` enforcing data-model.md "ApiToken → Validation rules" for creator eligibility, bot ownership, the 50/10 active-token limits and expiry against data-model.md `Realm.max_api_token_lifetime_days`, validating `ApiToken.name` per research R13 and `ApiToken.scopes` against the catalog, setting `ApiToken.kind`, `ApiToken.created_by`, `ApiToken.secret_hash` and `ApiToken.secret_last_four`, and returning the plaintext secret to the caller only
- [X] T024 [US1] Add `do_update_api_token` (name and `ApiToken.expires_at` within the maximum; never scopes, FR-043; clears `ApiToken.expiry_reminders_sent` when expiry moves later) and `do_revoke_api_token` (sets `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.revocation_reason`; clears the three hash columns and signing secret; flushes the cache) to `zerver/actions/api_tokens.py`, per data-model.md "ApiToken → State transitions"
- [X] T025 [US1] Write `RealmAuditLog` rows with the self-contained snapshot of research R9 (`API_TOKEN_CREATED`, `API_TOKEN_ACCESS_CHANGED`, `API_TOKEN_REVOKED` with reason) and matching `ApiTokenActivity` rows (`CREATED`, `RENAMED`, `ACCESS_CHANGED`, `REVOKED`) from the actions in `zerver/actions/api_tokens.py`; no secret or hash in `extra_data` (FR-060)
- [X] T026 [US1] Add `do_revoke_api_tokens_for_user(user, reason)` to `zerver/actions/api_tokens.py` and call it from `do_deactivate_user` in `zerver/actions/users.py` (reason `USER_DEACTIVATED`, also for bots) and from `do_change_password` in `zerver/actions/user_settings.py` including password resets (reason `PASSWORD_CHANGED`); reactivation does not restore (FR-045); tests in `zerver/tests/test_users.py` and `zerver/tests/test_api_tokens.py`
- [X] T027 [US1] Add token serialisation (the Token object of contracts/rest-api.md, shaped per viewer, never a secret or hash) to `zerver/lib/api_tokens.py`, and the `api_token` add/update/remove events of contracts/events.md to `zerver/actions/api_tokens.py`, `zerver/lib/events.py`, `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`, excluded from token-opened queues
- [X] T028 [US1] Create `zerver/views/api_tokens.py` with `GET api_tokens`, `POST api_tokens` (`name`, `scopes`, `expires_at`/`expires_in_days`, `bot_id`), `PATCH api_tokens/{id}` (`name`, `expires_at`), `DELETE api_tokens/{id}` (token's user or the bot's current owner) and `GET api_tokens/{id}/activity` (paginated, newest first), human users only and unavailable when `API_TOKENS_ENABLED` is false; register them in `v1_api_and_json_patterns` in `zproject/urls.py` with no token flag (research R11)
- [X] T029 [US1] Add `GET api_tokens/me` to `zerver/views/api_tokens.py` and `zproject/urls.py` flagged `token_self`, returning only name, scopes, `allowed_channel_ids` and expiry (FR-006, contracts/rest-api.md "Token self-description")
- [X] T030 [US1] Record usage in the token branch of the auth wrappers in `zerver/decorator.py`: one `cache.add` keyed by token, view name and hour that enqueues an `ApiTokenActivity` `USED` row (data-model.md `ApiTokenActivity.capability`, `ApiTokenActivity.ip_address`) on the deferred-work queue in `zerver/worker/deferred_work.py`, and a once-a-minute update of data-model.md `ApiToken.last_used_at` the same way (research R10, FR-059, SC-012)
- [X] T031 [US1] Document the token endpoints, the `api_token` event and the two new error responses in `zerver/openapi/zulip.yaml`, add the changelog text to the `api_docs/unmerged.d/` file from T003, add examples to `zerver/openapi/python_examples.py` or the curl examples so `./tools/test-api` passes, and extend `zerver/tests/test_openapi.py` exclusions only where an endpoint cannot be exercised generically
- [X] T032 [P] [US1] Create `web/src/api_token_data.ts` with zod schemas for the Token object, scope descriptions matching T008, expiry choices (7, 30, 90, 365 days or a date, capped by `realm_max_api_token_lifetime_days`) and in-memory state updated from `api_token` events
- [X] T033 [US1] Create the personal panel `web/src/settings_api_tokens.ts` with templates `web/templates/settings/api_tokens_settings.hbs` and `web/templates/settings/api_token_row.hbs` (name, scopes, expiry, last use, last four; rename, change expiry, revoke), wired into `web/src/settings_sections.ts`, `web/src/settings_panel_menu.ts` and `web/templates/settings_overlay.hbs` as **Settings → Personal → API tokens & apps**; creation controls hidden for guests and people outside `realm_can_create_api_tokens_group` and the whole panel absent when `server_api_tokens_enabled` is false (US1 scenario 8)
- [X] T034 [US1] Create `web/src/api_token_ui.ts` with `web/templates/settings/new_api_token_modal.hbs` (name, "for me / a bot I own" selector, scope checkboxes in plain words, expiry with the organization maximum explained) and `web/templates/settings/api_token_secret_modal.hbs` (secret shown once with **Copy** and **Download zuliprc**), plus `web/templates/settings/api_token_activity.hbs` for the Activity view; names rendered with escaping only (FR-065)
- [X] T035 [US1] Handle `api_token` events in `web/src/server_events_dispatch.js` and add styles for the new panel and modals to `web/styles/settings.css` following `.claude/rules/css.md`
- [X] T036 [P] [US1] Relabel the existing API key as **Full access key** with guidance to prefer scoped tokens in `web/templates/settings/api_key_modal.hbs`, `web/templates/settings/bot_api_key_details.hbs`, `web/src/settings_bots.ts` and `web/src/bot_helper.ts` (FR-068); no behaviour change to the key itself
- [X] T037 [US1] Add the "Who can create API tokens" group setting to the organization permissions panel in `web/src/settings_config.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_components.ts`, `web/src/settings_org.ts` and `web/templates/settings/organization_permissions_admin.hbs`, following the `can_create_bots_group` precedent (FR-047)

### Tests for User Story 1

- [X] T038 [US1] Extend `zerver/tests/test_api_tokens.py`: creation rules and limits (US1 scenarios 1, 6, 7, 8), bot tokens managed by the current owner, authentication on basic auth, webhook URL and upload URL entry points, responses for expired / revoked / wrong-email / wrong-realm / deactivated-user / feature-off tokens byte-identical to a wrong 32-character API key (scenario 5), demoted administrator refused as in the web app (scenario 3), no secret in any list, event, audit or activity row, and token usage counted by the existing rate limiter
- [X] T039 [US1] Add regression tests to `zerver/tests/test_decorators.py` proving every existing API-key test passes unmodified and that regenerating the Full access key does not affect tokens (FR-067, US1 scenario 9)
- [X] T040 [P] [US1] Add `web/tests/api_token_data.test.cjs` and `web/tests/settings_api_tokens.test.cjs`, and `api_token` cases to `web/tests/dispatch.test.cjs` with fixtures in `web/tests/lib/events.cjs`
- [X] T041 [US1] Verify the personal panel, new-token modal, secret reveal and Activity view with the `/visual-test` skill per `.claude/rules/ui-testing.md` (light and dark themes, narrow widths, a 60-character name containing Markdown and HTML characters, a translated language), fixing anything found in `web/styles/settings.css` and the templates under `web/templates/settings/`

**Checkpoint**: User Story 1 is functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: A token can carry a channel list that the server enforces on every route by which message content can be reached or changed, including real-time events and their initial state. Real-time events become available to tokens, filtered by scope.

**Independent Test**: quickstart.md Scenario 2 and the leak matrix: with a token limited to one channel, every message-related capability returns nothing from, and changes nothing in, any other channel or direct message; the same operations inside the listed channel succeed; removing the channel takes effect within 5 seconds on new requests and open queues.

**Depends on**: US1.

### Implementation for User Story 2

- [X] T042 [US2] Add an optional, unused `channel_limit: ChannelLimit | None = None` keyword parameter to `access_message`, `access_message_and_usermessage`, `has_message_access`, `bulk_access_messages` in `zerver/lib/message.py`, `fetch_messages` in `zerver/lib/narrow.py`, `access_stream_by_id`, `access_stream_by_name`, `access_stream_for_send_message`, `get_streams_for_user` in `zerver/lib/streams.py`, and `validate_attachment_request` in `zerver/lib/attachments.py`, as a no-op prep commit (plan.md Implementation Sequence step 1)
- [X] T043 [US2] Accept `channel_ids` on `POST api_tokens` and `PATCH api_tokens/{id}` in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`: present (even empty) sets data-model.md `ApiToken.channel_limited` and writes `ApiTokenChannel` rows; every added channel must be accessible to the token's user at that moment (FR-020); changes write `API_TOKEN_ACCESS_CHANGED`, flush the cache and send the `api_token` update event; serialise `channel_ids` and `allowed_channel_ids`
- [X] T044 [US2] Build the effective `ChannelLimit` in `access_api_token_by_secret` in `zerver/lib/api_tokens.py`: the listed channels re-intersected with what the token's user can currently access on every request; an empty list is an empty set, never `None`; archived or deleted channels reach nothing (FR-020, FR-021, research R5)
- [X] T045 [US2] Enforce the limit in `fetch_messages` in `zerver/lib/narrow.py` (a `recipient_id IN (...)` condition ANDed after the narrow) and in `access_message`, `access_message_and_usermessage`, `has_message_access` and `bulk_access_messages` in `zerver/lib/message.py` (outside the list raises the same error as a nonexistent message)
- [X] T046 [US2] Enforce the limit in `access_stream_by_id`, `access_stream_by_name`, `access_stream_for_send_message` and `get_streams_for_user` in `zerver/lib/streams.py` (unlisted is the same error as an inaccessible channel) and in `validate_attachment_request` in `zerver/lib/attachments.py` (authorised only through a message in a listed, accessible channel; ownership alone is not enough)
- [X] T047 [US2] Make the `messages:read` routes channel-aware: pass `get_api_token_channel_limit(request)` down in `zerver/views/message_fetch.py`, `zerver/views/message_flags.py` and `zerver/views/read_receipts.py` (and message edit history in `zerver/views/message_edit.py`), flag them `token_channel_aware` in `zproject/urls.py` per the CL column of contracts/scope-catalog.md, leaving `messages/render` and `mark_all_as_read` unflagged
- [X] T048 [US2] Make the `messages:send` routes channel-aware in `zerver/views/message_send.py`, `zerver/views/scheduled_messages.py`, `zerver/views/reactions.py`, `zerver/views/submessage.py` and `zerver/views/typing.py` (target must be a listed channel; direct messages refused with `API_TOKEN_CHANNEL_NOT_ALLOWED`; scheduled-message list filtered), flag them in `zproject/urls.py`, leaving `reminders` unflagged
- [X] T049 [US2] Apply the limit in `check_send_webhook_message` in `zerver/lib/webhooks/common.py` from the request it receives, so every incoming webhook integration is covered at one point (FR-017, US2 scenario 3)
- [X] T050 [US2] Make the `messages:manage` routes channel-aware in `zerver/views/message_edit.py` and the delete-topic view in `zerver/views/streams.py` (message and, for moves, destination channel must both be listed), flag them in `zproject/urls.py` (US2 scenario 6)
- [X] T051 [US2] Make the `channels:read` and `channels:manage` routes channel-aware in `zerver/views/streams.py` (lists filtered to listed channels; subscription changes only for listed, existing channels; channel creation refused), flag them in `zproject/urls.py` per contracts/scope-catalog.md, leaving `users/{id}/channels`, `streams/{id}/email_address`, `channel_folders`, `default_streams` and `default_stream_groups` unflagged (FR-019)
- [X] T052 [US2] Make the upload and download routes channel-aware in `zerver/views/upload.py`, `zerver/views/thumbnail.py` and `zerver/views/tusd.py`, flag them in `zproject/urls.py`, leaving `GET attachments` unflagged (US2 scenario 5)
- [X] T053 [US2] Flag the `users:read`, `users:manage` and `organization:manage` routes marked CL in contracts/scope-catalog.md as `token_channel_aware` in `zproject/urls.py` (they expose no message or channel content), and extend the route-walking test in `zerver/tests/test_api_token_scopes.py` to require a leak-matrix entry for every `token_channel_aware` route
- [X] T054 [US2] Add the data-model.md "Non-persistent types" `ClientDescriptor` fields `api_token_id`, `api_token_scopes`, `api_token_channel_ids` and `api_token_expires_at` to `zerver/tornado/event_queue.py`, in `to_dict`/`from_dict` with the `load_event_queues` compatibility default of `None`, and pass them through `request_event_queue` in `zerver/tornado/django_api.py` and `do_events_register` in `zerver/lib/events.py` from `zerver/views/events_register.py`
- [X] T055 [US2] Implement `ClientDescriptor.api_token_permits_event(event)` in `zerver/tornado/event_queue.py` as the allowlist of research R6 (scope map from T008; for channel-limited queues only the event types with a readable, listed channel id; expiry checked on delivery; token-management events never delivered) and call it from `accepts_event` and from every `process_*_event` function that bypasses it (FR-014, FR-016, FR-018)
- [X] T056 [US2] Require the requesting credential's token id to equal the queue's `api_token_id` in `access_client_descriptor` in `zerver/tornado/event_queue.py` and the `GET events` / `DELETE events` handlers in `zerver/tornado/views.py` (both `None` for non-token requests) (FR-022)
- [X] T057 [US2] Add the internal `api_token_update` notice: sent with `send_event_on_commit` from revoke, expiry, channel, scope and expiry changes in `zerver/actions/api_tokens.py`, handled in `process_notification` in `zerver/tornado/event_queue.py` (clean up the token's queues, or update their descriptors in place) (FR-021, SC-004)
- [X] T058 [US2] Filter initial state for token requests in `fetch_initial_state_data` in `zerver/lib/events.py`: `fetch_event_types` intersected with the scope map; for channel-limited tokens remove unread, recent-conversation and direct-message keys and filter channel and subscription lists to the listed channels (US2 scenario 4)
- [X] T059 [US2] Declare `POST register`, `GET events` and `DELETE events` with `token_scope:messages:read` and `token_channel_aware` in `zproject/urls.py`, and document token event delivery in `zerver/openapi/zulip.yaml` (contracts/events.md "Event delivery to token queues")
- [X] T060 [US2] Add the channel picker (limited to channels the token's user can access; an explicit "no channels" state distinct from "all channels") to `web/templates/settings/new_api_token_modal.hbs` and `web/src/api_token_ui.ts`, channel editing and display to `web/templates/settings/api_token_row.hbs` and `web/src/settings_api_tokens.ts`, with node tests in `web/tests/settings_api_tokens.test.cjs`

### Tests for User Story 2

- [X] T061 [US2] Create `zerver/tests/test_api_token_channel_limits.py` with the leak matrix: for every `token_channel_aware` route, a channel-limited token obtains or changes nothing in an unlisted channel or a direct message and succeeds in the listed channel; by-id lookups return the body returned for a nonexistent id; every narrow operator, `anchor` and `message_ids` form is covered for `GET messages`; webhook URL sends; file downloads; moves out of a listed channel; an emptied list reaches nothing; channel removal and loss of the user's access apply on the next request (US2 scenarios 1–3, 5–10; SC-003)
- [X] T062 [US2] Extend `zerver/tests/test_event_queue.py` and `zerver/tests/test_events.py`: a test enumerating every event type against a scoped queue and a channel-limited queue through every delivery path, queue ownership by token, descriptor round-trip and restore of pre-upgrade queues, the `api_token_update` notice narrowing and closing open queues, and filtered initial state (US2 scenarios 4, 7; FR-014, FR-022)

**Checkpoint**: User Stories 1 and 2 work; a channel-limited token is safe on every route available to tokens.

---

## Phase 5: User Story 3 - Connect an app in one click (Priority: P2)

**Goal**: An app starts a connection request without credentials, a signed-in member whose own access covers it clicks **Connect**, and the app's next poll receives the token exactly once.

**Independent Test**: quickstart.md Scenario 3. Start a request, open the link signed out then signed in, Connect, poll (`approved` with a secret, then `claimed`), wrong secret and unknown id indistinguishable, and a stale screen issues nothing.

**Depends on**: US1; US2 for requests that name channels. Rotation hooks on requests are added in US6; upgrades in US7.

### Implementation for User Story 3

- [X] T063 [US3] Add the `AppConnectionRequest` model to `zerver/models/api_tokens.py` implementing every field as defined in data-model.md: `AppConnectionRequest.id`, `AppConnectionRequest.public_id`, `AppConnectionRequest.realm`, `AppConnectionRequest.poll_secret_hash`, `AppConnectionRequest.app_name`, `AppConnectionRequest.scopes`, `AppConnectionRequest.channel_limited`, `AppConnectionRequest.channel_ids`, `AppConnectionRequest.requested_expires_at`, `AppConnectionRequest.rotation_hook_url`, `AppConnectionRequest.version`, `AppConnectionRequest.status`, `AppConnectionRequest.requester`, `AppConnectionRequest.requester_confirmed_version`, `AppConnectionRequest.approver`, `AppConnectionRequest.upgrade_of`, `AppConnectionRequest.issued_token`, `AppConnectionRequest.created_at`, `AppConnectionRequest.sent_for_approval_at`, `AppConnectionRequest.decided_at`, `AppConnectionRequest.claimed_at`, `AppConnectionRequest.created_from_ip`; export it from `zerver/models/__init__.py`, add its migration in `zerver/migrations/` and register the table in `zerver/lib/export.py` as in T011
- [X] T064 [P] [US3] Add `AppConnectionRequestChangedError` (400, `APP_CONNECTION_REQUEST_CHANGED`, carrying the current request object) to `zerver/lib/exceptions.py`, and the rate-limit domains `app_connection_request_create_by_ip` and `app_connection_request_poll_by_ip` to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` (research R12, FR-024)
- [X] T065 [US3] Implement `ungrantable_items(user, scopes, channels)` in `zerver/lib/api_token_scopes.py` as the single definition of "within a person's own access" in data-model.md "AppConnectionRequest → Rules", with unit tests in `zerver/tests/test_api_token_scopes.py`
- [X] T066 [US3] Create `zerver/lib/app_connections.py`: public id and poll secret generation, hashing and constant-time comparison against data-model.md `AppConnectionRequest.poll_secret_hash`, lookup that treats unknown id and wrong secret identically, lazy expiry against the clock (24 hours untouched; 24 hours approved-unclaimed), viewer eligibility and requester binding (FR-025), and the people-facing Request object of contracts/rest-api.md (`needs_approval`, `can_connect`, `can_ask`, `name: null` for channels the viewer cannot access)
- [X] T067 [US3] Create `zerver/actions/app_connections.py` with `do_create_app_connection_request`, `do_update_app_connection_request` (allowed only in the states of data-model.md "AppConnectionRequest → Rules"; increments `AppConnectionRequest.version`, clears `AppConnectionRequest.requester_confirmed_version`, returns to `PENDING`), `do_connect_app` (version must match or `AppConnectionRequestChangedError`; refuses unless `ungrantable_items` is empty; creates the `ApiToken` with `kind = CONNECTION`, the caller as user, `ApiToken.requester`, `ApiToken.app_name` and a null `ApiToken.secret_hash`; 90-day default expiry capped by the realm maximum), `do_decline_app_connection_request` for the requester, and `do_expire_app_connection_request` (revokes an unclaimed token with reason `UNCLAIMED`)
- [X] T068 [US3] Add `do_claim_app_connection` to `zerver/actions/app_connections.py`: under `select_for_update` on the request row, generate the secret at claim time, set the token's `ApiToken.secret_hash` and `ApiToken.secret_last_four`, mark the request `CLAIMED`, and return the secret in that response only (research R3, FR-035); write `API_TOKEN_APPROVED` audit and `APPROVED`/`CLAIMED` activity rows
- [X] T069 [US3] Create `zerver/views/app_connections.py` with the unauthenticated, IP-rate-limited `path()` views `POST /api/v1/app_connections/requests`, `POST …/{request_id}/poll` and `PATCH …/{request_id}` (poll secret in the body; `rotation_hook_url` not yet accepted), organization from the subdomain, unavailable when `API_TOKENS_ENABLED` is false; register them in `zproject/urls.py` and in the never-available list of the route-walking test (contracts/rest-api.md "Connection requests: app-facing")
- [X] T070 [US3] Add the session-only routes `GET /json/app_connections/requests/{request_id}`, `POST …/connect` and `POST …/decline` (requester) to `zerver/views/app_connections.py`, registered outside `v1_api_and_json_patterns` in `zproject/urls.py` so no API key or token can reach them (research R11, FR-032)
- [X] T071 [US3] Add the connect page `GET /connect/{request_id}` behind `zulip_login_required` in `zerver/views/app_connections.py` and `zproject/urls.py`, rendering new `templates/zerver/app_connection_request.html` (Jinja2 autoescaping; app name as literal text labelled supplied by the app and unverified; scopes in plain words; channels; expiry; who the token will act as; advice to continue only if the person started the connection; an explanation and no actions for guests and ineligible members) (FR-026)
- [X] T072 [US3] Create `web/src/portico/app_connection.ts`, register its bundle in `web/webpack.assets.json`, and load it from `templates/zerver/app_connection_request.html`: posts **Connect** and **Decline** with the displayed `version`, and on `APP_CONNECTION_REQUEST_CHANGED` re-renders the latest version for review without issuing anything (US3 scenario 8)
- [X] T073 [US3] Add the `app_connection_request` add/update/remove events of contracts/events.md (to the bound requester) in `zerver/actions/app_connections.py`, `zerver/lib/events.py`, `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`
- [X] T074 [US3] Create `zerver/management/commands/process_api_token_schedule.py` (skipped when `API_TOKENS_ENABLED` is false; bounded batches) expiring requests untouched for 24 hours and cancelling approved-unclaimed ones after 24 hours, and schedule it every minute with `zulip::cron` in `puppet/zulip/manifests/app_frontend_once.pp` (research R8, FR-036)
- [X] T075 [US3] Add a **Connected apps** section to `web/templates/settings/api_tokens_settings.hbs` and `web/src/settings_api_tokens.ts` listing `kind = connection` tokens with **Disconnect**, and update `web/src/api_token_data.ts`
- [X] T076 [US3] Document the app-facing endpoints and the `app_connection_request` event in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/` file, with `./tools/test-api` examples

### Tests for User Story 3

- [X] T077 [US3] Create `zerver/tests/test_app_connections.py`: request creation grants nothing, sign-in redirect returns to the screen, Connect within own access issues a token carrying exactly the displayed scopes and channels, self-approval refused by the server when anything is ungrantable, poll `pending` → `approved` once → `claimed` with concurrent polls, 24-hour expiry of untouched and unclaimed requests, update resets confirmations and stale `version` issues nothing, unknown id and wrong poll secret return identical bodies, rate limits on create, poll and update, a bound request closed to other members, and literal rendering of hostile app names (US3 scenarios 1–9)
- [X] T078 [US3] Verify the connect screen with the `/visual-test` skill per `.claude/rules/ui-testing.md` (signed-out redirect, eligible member, guest, long and hostile app names, narrow width, dark theme), fixing `templates/zerver/app_connection_request.html` and its styles in `web/styles/portico/`

**Checkpoint**: An app can be connected without anyone copying a key.

---

## Phase 6: User Story 4 - Ask an administrator for access the requester lacks (Priority: P2)

**Goal**: A member who cannot grant everything a request needs asks an approver; an approver who holds that access approves or declines; the token acts as the approver, limited to what was approved, and the requester cannot widen it.

**Independent Test**: quickstart.md Scenario 4. Self-approval impossible, approvers notified, approval only by an approver holding the access, token limited to exactly what was approved, requester limited to view / rename / disconnect.

**Depends on**: US3 (and US2 for channel lists).

### Implementation for User Story 4

- [X] T079 [P] [US4] Add `markdown_literal()` (a code span whose backtick fence is longer than any backtick run in the text) to `zerver/lib/api_tokens.py` for names in Notification Bot messages, with tests using names containing mentions, links, backticks and HTML (research R13, FR-065)
- [X] T080 [US4] Add `do_ask_for_app_connection_approval` to `zerver/actions/app_connections.py`: version check, binds `AppConnectionRequest.requester`, sets `AppConnectionRequest.requester_confirmed_version` and `AppConnectionRequest.sent_for_approval_at`, moves to `AWAITING_APPROVAL`, refuses a request with any `messages:*` scope and no channel list (FR-031), and sends each member of `can_approve_app_connections_group` the Notification Bot direct message of contracts/events.md; asking again for an unchanged version does not notify again
- [X] T081 [US4] Add `do_approve_app_connection_request` and extend `do_decline_app_connection_request` in `zerver/actions/app_connections.py`: approval requires `AWAITING_APPROVAL`, a matching shown `version` and `requester_confirmed_version = version`, refuses naming the items when `ungrantable_items` for the approver is non-empty, may only shorten expiry, issues the token with the approver as `ApiToken.user_profile` and `ApiToken.approver` and the requester in `ApiToken.requester`, counts against the approver's token limit, and notifies the requester on approve and decline (FR-029, FR-030, FR-034, FR-037)
- [X] T082 [US4] Add the session-only routes `POST /json/app_connections/requests/{request_id}/ask` (rate limited with new domain `app_connection_ask_admin_by_user` in `zproject/default_settings.py`), `GET /json/app_connections/requests` (approvers; each with `ungrantable_by_me`), `POST …/approve` and approver access to `POST …/decline` in `zerver/views/app_connections.py` and `zproject/urls.py`; non-approvers are refused (US4 scenario 10)
- [X] T083 [US4] Enforce the requester's limits on elevated connections in `zerver/views/api_tokens.py` and `zerver/lib/api_tokens.py`: `PATCH` accepts `name` only, `DELETE` is allowed, everything else is refused; the serialised token has `can_edit: false` and `rotation_hook_url` reduced to its host; both requester and token's user receive it in `GET api_tokens` and `api_token` events with `approver_id` (FR-038, FR-041, US4 scenario 9)
- [X] T084 [US4] Revoke connections a deactivated user requested (reason `REQUESTER_DEACTIVATED`) from `do_deactivate_user` in `zerver/actions/users.py` via `zerver/actions/api_tokens.py` (FR-045)
- [X] T085 [US4] Extend `zerver/management/commands/process_api_token_schedule.py` to expire requests 7 days after `AppConnectionRequest.sent_for_approval_at` and notify the requester by Notification Bot (FR-036, FR-037)
- [X] T086 [US4] Send `app_connection_request` events to approvers for requests awaiting approval in `zerver/actions/app_connections.py`, and show **Needs approval** markers and **Ask an administrator** (in place of **Connect**) with the "app must name the channels it needs" explanation in `templates/zerver/app_connection_request.html` and `web/src/portico/app_connection.ts`
- [X] T087 [US4] Create the organization panel `web/src/settings_api_tokens_admin.ts` with `web/templates/settings/api_tokens_admin.hbs` and `web/templates/settings/app_connection_request_row.hbs`: a **Requests** tab visible to approvers showing app name (unverified), requester, scopes, channels, expiry, the statement that the app will act as the approver within those limits, items the approver cannot grant, and **Approve** / **Decline** bound to the displayed `version`; wire into `web/src/admin.ts`, `web/src/settings_sections.ts`, `web/src/settings_panel_menu.ts`, `web/templates/settings_overlay.hbs` and `web/src/server_events_dispatch.js`
- [X] T088 [US4] Add the owner-only "Who can approve app connections" group setting to `web/src/settings_config.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_components.ts`, `web/src/settings_org.ts` and `web/templates/settings/organization_permissions_admin.hbs`, and show "approved by …" on connection rows in `web/templates/settings/api_token_row.hbs`

### Tests for User Story 4

- [X] T089 [US4] Extend `zerver/tests/test_app_connections.py`: Connect refused and Ask offered when anything is ungrantable, every approver notified once with literal names, approver lacking an item refused with the items named, elevated token acts as the approver with the requester recorded and never reaches direct messages, message scope without channels cannot be sent for approval, app update after Ask returns the request to `PENDING` and a stale approval issues nothing, decline and 7-day expiry reported to app and requester, requester limited to view / rename / disconnect, non-approvers refused, approve and decline unreachable with an API key or token, Ask rate limit, and requester deactivation revoking the connection (US4 scenarios 1–10)
- [X] T090 [US4] Add node tests for the Requests tab to `web/tests/settings_api_tokens.test.cjs` and `web/tests/dispatch.test.cjs`, and verify the Requests tab and the Needs-approval connect screen with the `/visual-test` skill per `.claude/rules/ui-testing.md`, fixing `web/templates/settings/api_tokens_admin.hbs` and `web/styles/settings.css`

**Checkpoint**: Elevated connections work with their guardrails.

---

## Phase 7: User Story 5 - Administrators see and revoke everything (Priority: P2)

**Goal**: Administrators list every token and connection, revoke any of them, set the maximum lifetime, see a deactivated user's tokens on their profile, and can answer who created, approved and revoked a token after it is gone.

**Independent Test**: quickstart.md Scenario 5.

**Depends on**: US1. Requester and approver columns are populated once US3/US4 exist.

### Implementation for User Story 5

- [X] T091 [US5] Add `GET realm/api_tokens` (administrators; `user_id` filter covering tokens belonging to or requested by a user; `include_revoked` with `revoked_at`, `revoked_by_id`, `revocation_reason`) to `zerver/views/api_tokens.py` and `zproject/urls.py`, and allow administrators to call `DELETE api_tokens/{id}` and `GET api_tokens/{id}/activity` for any token while still refusing `PATCH`, rotate and any secret (FR-042, US5 scenarios 1, 3)
- [X] T092 [US5] On revocation by someone other than the token's user, send the Notification Bot direct message of contracts/events.md to the token's user (and requester if different) from `do_revoke_api_token` in `zerver/actions/api_tokens.py`, and send `api_token` events to administrators (US5 scenario 2)
- [X] T093 [US5] Add `do_shorten_api_tokens_for_max_lifetime` to `zerver/actions/api_tokens.py` and call it in the same transaction as a lowered `max_api_token_lifetime_days` in `zerver/actions/realm_settings.py`; write one `API_TOKEN_ACCESS_CHANGED` row per shortened token, notify open queues, and return `api_tokens_shortened_count` from `PATCH realm` in `zerver/views/realm.py` (FR-046, US5 scenario 8)
- [X] T094 [US5] Add the `acting_api_token(token_id)` context manager around a `ContextVar` to `zerver/lib/api_tokens.py`, run the view inside it in the three API-key wrappers in `zerver/decorator.py` and in `zerver/views/tusd.py`, and have the `RealmAuditLog` manager in `zerver/models/realm_audit_logs.py` add `extra_data["api_token_id"]` in `create` and `bulk_create` when it is set (data-model.md "Changes to existing models → RealmAuditLog", research R9, FR-061)
- [X] T095 [US5] Extend `zerver/management/commands/process_api_token_schedule.py`: mark expired tokens revoked with reason `EXPIRED` (audit row, queue notice), delete revoked tokens with their activity 30 days after `ApiToken.revoked_at` while leaving `RealmAuditLog` rows, and delete `USED` activity older than 90 days (FR-060, FR-062)
- [X] T096 [US5] Add the token list to the organization panel in `web/src/settings_api_tokens_admin.ts` and `web/templates/settings/api_tokens_admin.hbs` (owner, requester, approver, scopes, channels, expiry, last use, **Activity**, **Revoke**; no rotate or edit for other people's tokens), creating the panel and its wiring as in T087 if US4 has not been built
- [X] T097 [US5] Add the maximum token lifetime setting (none, 30, 90, 180, 365 days) to `web/src/settings_org.ts`, `web/src/settings_components.ts` and `web/templates/settings/organization_permissions_admin.hbs`, with a confirmation that reports how many tokens were shortened
- [X] T098 [US5] Show a user's tokens and connected apps, including those revoked by deactivation, to administrators in `web/src/user_profile.ts` and its template under `web/templates/`, using `GET realm/api_tokens?user_id=…&include_revoked=true` (FR-049)
- [X] T099 [US5] Document `GET realm/api_tokens` and `api_tokens_shortened_count` in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/` file

### Tests for User Story 5

- [X] T100 [US5] Add tests to `zerver/tests/test_api_tokens.py`, `zerver/tests/test_audit_log.py`, `zerver/tests/test_realm.py` and `zerver/tests/test_users.py`: administrator list never contains a secret, revoke stops the next request and the open queue and notifies, administrators cannot rotate or edit others' tokens, deactivation and password change refuse the user's tokens, lifetime lowering shortens and counts, audit rows carry `api_token_id` for a setting changed with a token, lifecycle rows survive pruning with creator, approver, access, changes, revoker and reason, and pruning timing (US5 scenarios 1–8, SC-006)
- [X] T101 [US5] Add node tests for the organization list and lifetime setting to `web/tests/settings_api_tokens.test.cjs`, and verify the organization list, Activity view and profile tab with the `/visual-test` skill per `.claude/rules/ui-testing.md`, fixing `web/templates/settings/api_tokens_admin.hbs` and `web/styles/settings.css`

**Checkpoint**: Administrators have full oversight and a durable record.

---

## Phase 8: User Story 6 - Rotate tokens without downtime (Priority: P3)

**Goal**: Manual rotation, automatic rotation every N days with a 24-hour overlap, signed delivery to a rotation hook through the server's outbound protections, test delivery, retries and failure notification.

**Independent Test**: quickstart.md Scenario 6.

**Depends on**: US1. The connection-request hook (T113) also needs US3.

### Implementation for User Story 6

- [X] T102 [US6] Add the `ApiTokenRotationDelivery` model to `zerver/models/api_tokens.py` implementing data-model.md `ApiTokenRotationDelivery.api_token`, `ApiTokenRotationDelivery.trigger`, `ApiTokenRotationDelivery.attempts`, `ApiTokenRotationDelivery.next_attempt_at`, `ApiTokenRotationDelivery.status`, `ApiTokenRotationDelivery.last_outcome`, `ApiTokenRotationDelivery.created_at` and `ApiTokenRotationDelivery.finished_at`; export it from `zerver/models/__init__.py`, add its migration in `zerver/migrations/` and register the table in `zerver/lib/export.py` as in T011
- [X] T103 [US6] Accept the overlap and pending secrets in `access_api_token_by_secret` in `zerver/lib/api_tokens.py`: data-model.md `ApiToken.previous_secret_hash` until `ApiToken.previous_secret_valid_until` by the clock, and `ApiToken.pending_secret_hash`, whose first use promotes it (research R3); cache entries for all hashes flushed on every change
- [X] T104 [US6] Add `do_rotate_api_token` (manual; `keep_previous` default false; refused for expired or revoked tokens; never changes `ApiToken.expires_at`; `API_TOKEN_ROTATED` audit and `ROTATED` activity; queue notice ending long-polls authenticated by a rotated-out secret) to `zerver/actions/api_tokens.py`, and `POST api_tokens/{id}/rotate` for the token's user or bot owner only to `zerver/views/api_tokens.py` and `zproject/urls.py` (FR-051, FR-058)
- [X] T105 [US6] Create `zerver/lib/api_token_rotation.py` with `validate_rotation_hook_url` (the static checks of research R7 step 1), the payload builder and `v1=` HMAC-SHA256 signing of contracts/rotation-hook.md, and the test-delivery payload with the placeholder secret
- [X] T106 [US6] Add `RotationHookSession(OutgoingSession)` and `PinnedAddressAdapter` to `zerver/lib/api_token_rotation.py` per research R7: proxy-enforced or pinned-address check at contact time honouring the `[http_proxy]` allow lists, `allow_redirects=False` with at most 3 hand-followed hops each fully re-checked before the body is sent, 10-second timeout, no `urllib3` retries, capped response read, and outcome codes limited to those of data-model.md `ApiTokenRotationDelivery.last_outcome` (FR-053 – FR-055)
- [X] T107 [US6] Accept `rotation_interval_days` and `rotation_hook_url` on `POST api_tokens` and `PATCH api_tokens/{id}` in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py` (token's user or bot owner only), validating against data-model.md `ApiToken.rotation_interval_days` and `ApiToken.rotation_hook_url`, setting `ApiToken.next_rotation_at`, generating `ApiToken.rotation_hook_signing_secret` and returning it once when a new hook is set, and recording hook changes as `API_TOKEN_ACCESS_CHANGED` with the hook host only
- [X] T108 [US6] Add `POST api_tokens/{id}/rotation_hook/test` to `zerver/views/api_tokens.py` and `zproject/urls.py`, rate limited with new domain `rotation_hook_test_by_user` in `zproject/default_settings.py`, returning `outcome`, `status_code` and a 1024-character control-character-free `response_excerpt`, or only `destination_not_allowed` (FR-056)
- [X] T109 [US6] Create `ApiTokenRotationWorker` in `zerver/worker/api_token_rotation.py` on a new `api_token_rotation` queue whose events carry only ids: one attempt per event, candidate secret generated at attempt time with only its hash stored, promotion on 2xx, clearing on definite failure, kept on ambiguous failure (research R3); updates `ApiTokenRotationDelivery`, writes `DELIVERY_SUCCEEDED` / `DELIVERY_FAILED` activity without the payload, and after the fifth failed retry sends the Notification Bot message of contracts/events.md; register the worker in `puppet/zulip/manifests/app_frontend_base.pp`
- [X] T110 [US6] Extend `zerver/management/commands/process_api_token_schedule.py`: enqueue tokens whose `ApiToken.next_rotation_at` is due (never expired or revoked ones) and deliveries whose `ApiTokenRotationDelivery.next_attempt_at` has passed with the 2/5/15/30/60-minute schedule, clear ended overlaps, keep the next automatic rotation scheduled after failures, and add the `--force-rotate <token id>` option used by quickstart.md
- [X] T111 [US6] Deliver a manual rotation to the hook once, synchronously within the rotate request, recording a `MANUAL` `ApiTokenRotationDelivery` and showing a failure to the person, in `zerver/actions/api_tokens.py` (contracts/rotation-hook.md "Manual rotation")
- [X] T112 [US6] Cancel pending deliveries on revocation in `do_revoke_api_token` in `zerver/actions/api_tokens.py`, and confirm revocation during an overlap refuses both secrets (FR-044, US6 scenario 9)
- [X] T113 [US6] Accept `rotation_hook_url` on connection requests in `zerver/views/app_connections.py` and `zerver/actions/app_connections.py` (validated at submission; shown as a destination on `templates/zerver/app_connection_request.html` and in the Requests tab; copied to the token on approval; signing secret generated and returned once at claim; a request never turns on automatic rotation) (FR-052, FR-053)
- [X] T114 [US6] Add rotation controls to `web/src/api_token_ui.ts`, `web/src/settings_api_tokens.ts` and `web/templates/settings/api_token_row.hbs`: **Rotate** with the explicit keep-for-24-hours choice and one-time secret display, **Rotate automatically every N days**, hook URL, one-time signing secret display, and **Send test delivery** showing the status code and a plain-text excerpt; hidden where `can_edit` is false
- [X] T115 [US6] Document rotate, test delivery and the rotation parameters in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/` file

### Tests for User Story 6

- [X] T116 [US6] Create `zerver/tests/test_api_token_rotation.py` and extend `zerver/tests/test_outgoing_http.py`: signed payload and signature verification, overlap validity and end, manual rotation with and without overlap, signing secret shown once, `http` URLs refused at save and in requests, loopback / link-local / metadata / private / own-host destinations refused with nothing sent and only `destination_not_allowed` reported, allow-listed private destination reached, redirect hops re-checked and the secret never sent to a failing hop, DNS answers checked at connect time, test delivery carries no real secret and a bounded sanitised excerpt, retry schedule then notification, pending-hash promotion on first use, rotation never extending expiry, expired and revoked tokens not rotated, revocation cancelling deliveries, no secret in any queue event or row (US6 scenarios 1–9, SC-009)
- [X] T117 [US6] Add node tests for the rotation controls to `web/tests/settings_api_tokens.test.cjs` and verify them with the `/visual-test` skill per `.claude/rules/ui-testing.md`, fixing `web/templates/settings/api_token_row.hbs` and `web/styles/settings.css`

**Checkpoint**: Tokens rotate without downtime and hooks cannot reach disallowed destinations.

---

## Phase 9: User Story 7 - A connected app asks for more later (Priority: P3)

**Goal**: An app with an existing connection proves possession of its secret, requests additional access, and after approval by the connection's token's user the same secret carries the added access.

**Independent Test**: quickstart.md Scenario 7.

**Depends on**: US3 (and US4 where the connection is elevated).

### Implementation for User Story 7

- [X] T118 [US7] Accept `POST /api/v1/app_connections/requests` with HTTP basic auth using a connection's own token as an upgrade request in `zerver/views/app_connections.py`, flagged `token_self` in `zproject/urls.py`: sets data-model.md `AppConnectionRequest.upgrade_of`, ignores `app_name`, treats `scopes` and `channel_ids` as additions; any other way of naming a connection is refused (FR-039, US7 scenario 3)
- [X] T119 [US7] Handle upgrades in `zerver/actions/app_connections.py`: only `upgrade_of.user_profile` may Connect or Approve and only for access `ungrantable_items` allows; approval adds the scopes and `ApiTokenChannel` rows to the existing token without touching its secret, writes `API_TOKEN_ACCESS_CHANGED` audit and `ACCESS_CHANGED` activity rows, flushes the cache and sends the `api_token_update` notice; the poll returns `approved` without a `secret`
- [X] T120 [US7] Show what an upgrade would add to the existing access in the Request object in `zerver/lib/app_connections.py` (`upgrade_of_api_token_id`), on `templates/zerver/app_connection_request.html` with `web/src/portico/app_connection.ts`, and in `web/templates/settings/app_connection_request_row.hbs`
- [X] T121 [US7] Document upgrade requests in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/` file

### Tests for User Story 7

- [X] T122 [US7] Extend `zerver/tests/test_app_connections.py`: updates accepted only while waiting and refused once approved, declined, claimed or expired; upgrade requires the connection's current secret; only the token's user can approve and only within their own access; a different approver is refused; the same secret gains exactly the added access and nothing else changes; activity and audit record the change (US7 scenarios 1–5)

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Emails, measurement, documentation and whole-feature verification (plan.md Implementation Sequence step 11)

- [X] T123 [P] Add the `api_token_created` email (`templates/zerver/emails/api_token_created.html`, `.txt`, `.subject.txt`) sent to the token's user from `do_create_api_token` and connection approval in `zerver/actions/api_tokens.py` and `zerver/actions/app_connections.py`: name, scopes in plain words, channels, expiry, manage link, and for connections the unverified app name and requester; never the secret (FR-063); tests in `zerver/tests/test_api_tokens.py`
- [X] T124 Add the `api_token_expiring` email (`templates/zerver/emails/api_token_expiring.html`, `.txt`, `.subject.txt`) and the 7-day and 1-day reminders to the token's user and requester in `zerver/management/commands/process_api_token_schedule.py`, tracked in data-model.md `ApiToken.expiry_reminders_sent` (FR-064); tests in `zerver/tests/test_api_tokens.py`
- [X] T125 [P] Add the `LoggingCountStat`s `api_tokens_created::day`, `api_requests_by_credential::day` (batched through `zerver/worker/user_activity.py`) and `rotation_hook_deliveries::day` to `analytics/lib/counts.py` with their increments, and tests in `analytics/tests/test_counts.py` (research R14, FR-066)
- [X] T126 [P] Write the help center pages `starlight_help/src/content/docs/api-tokens.mdx`, `connect-an-app.mdx` and `manage-api-tokens-in-your-organization.mdx`, add them to the help sidebar, and reword existing API-key and bot pages (including `starlight_help/src/content/include/_ChangePasswordAndAPIKey.mdx`) to "Full access key", after reading `docs/documentation/helpcenter.md` in full (FR-069)
- [X] T127 [P] Write `api_docs/api-tokens.md` and `api_docs/rotation-hooks.md`, link them from `api_docs/sidebar_index.md`, and update `api_docs/api-keys.md`, `api_docs/real-time-events.md` and `api_docs/rest-error-handling.md`; finalise the `api_docs/unmerged.d/` entry so it lists every endpoint, event, error and realm setting added (FR-069)
- [X] T128 [P] Document `API_TOKENS_ENABLED` in `docs/production/settings.md`, and rotation hook destinations, the `[http_proxy]` `allow_addresses`/`allow_ranges` allowance and the `deny_addresses` advice of research R7 "Residual risk" in `docs/production/system-configuration.md` and `docs/production/deployment.md`
- [X] T129 [P] Write `docs/subsystems/api-tokens.md` (how recognition, scope flags, channel limits and event filtering work; how to assign a new endpoint or event type to a scope and add its leak test) and link it from `docs/subsystems/index.md`
- [X] T130 Add `web/e2e-tests/api-tokens.test.ts`: create a token, see the secret once, revoke it; connect an app end to end through the connect screen
- [X] T131 Add feature-switch tests to `zerver/tests/test_api_tokens.py` and `zerver/tests/test_app_connections.py`: with `API_TOKENS_ENABLED = False` every new endpoint reports the feature unavailable, token authentication fails as an invalid key, scheduled work is skipped, Full access keys are unaffected, and switching back restores unexpired, unrevoked tokens (FR-048, quickstart.md Scenario 8)
- [X] T132 Run `./tools/test-backend --coverage` for the modules in quickstart.md "Automated checks" and close any gap in the new files under `zerver/` using the `/fix-backend-coverage` skill; run `./tools/lint`, `./tools/test-migrations`, `./tools/test-js-with-node`, `./tools/test-js-with-puppeteer api-tokens` and `./tools/test-api`
- [X] T133 Run every scenario and the visual checks in `specs/001-api-tokens-connected-apps/quickstart.md` against `./tools/run-dev` and fix what they find
- [X] T134 Audit SC-005 across the finished feature: grep server logs, `RealmAuditLog.extra_data`, `ApiTokenActivity.extra_data`, queue payloads, emails and error reports produced by the test suite for `zt_` secrets, poll secrets and signing secrets, adding assertions to `zerver/tests/test_api_tokens.py` for anything not already covered
- [X] T135 Run the `/self-review` skill checklist over the branch and prepare the maintainer-review summary of the decisions in research.md "Decisions to confirm with maintainers" and "Decisions made while generating tasks" below, for the pull request description (written with the `/pr-description` skill)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks every user story.
- **US1 (Phase 3)**: depends on Foundational. MVP.
- **US2 (Phase 4)**: depends on US1 (tokens must exist and authenticate).
- **US3 (Phase 5)**: depends on US1; uses US2 for requests that name channels.
- **US4 (Phase 6)**: depends on US3.
- **US5 (Phase 7)**: depends on US1; independent of US3/US4/US6/US7 (T096 creates the organization panel itself if US4 is absent).
- **US6 (Phase 8)**: depends on US1; T113 additionally needs US3.
- **US7 (Phase 9)**: depends on US3.
- **Polish (Phase 10)**: depends on the stories being shipped; T123–T125 can follow US1, T126–T129 are written once the stories they describe exist.

```text
Setup → Foundational → US1 ─┬─► US2 ─┐
                            ├─► US3 ─┼─► US4
                            │        └─► US7
                            ├─► US5
                            └─► US6 (T113 after US3)
                                              all ─► Polish
```

### User Story Dependencies

The spec states that every other story builds on the token of US1, so the stories are not mutually independent of US1; beyond that, US2, US5 and US6 can proceed in parallel after US1, and US4 and US7 after US3.

### Within Each User Story

- Models before library code, library code before actions, actions before views, views before routes and documentation, backend before the web UI that calls it.
- Test tasks are committed with the code they cover; a `token_scope` or `token_channel_aware` flag is never added to a route before the enforcement and its test exist.
- `zproject/urls.py`, `zerver/decorator.py`, `zerver/lib/api_tokens.py`, `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py` and `zerver/openapi/zulip.yaml` are touched by many tasks: those tasks are sequential even across stories.

### Parallel Opportunities

- Phase 1: T002 and T003.
- Phase 2: T005, T007, T008 and T012 (four different files); T015 after T014.
- US1: T032 and T036 (web files with no backend dependency beyond the contract) alongside the backend chain T016 → T031; T040 alongside T038/T039.
- US3: T064 alongside T063.
- US4: T079 alongside T080.
- After US1, three tracks can run with separate developers: US2; US3 → US4 → US7; US5 and US6 — coordinating on the shared files listed above.
- Polish: T123, T125, T126, T127, T128 and T129.

---

## Parallel Example: Foundational

```bash
Task: "T005 Create zerver/lib/api_tokens.py with ChannelLimit, ApiTokenContext and secret helpers"
Task: "T007 Add ApiTokenScopeRequiredError and ApiTokenChannelNotAllowedError to zerver/lib/exceptions.py"
Task: "T008 Create zerver/lib/api_token_scopes.py with the scope catalog and event-type map"
Task: "T012 Add API_TOKEN_* event types to zerver/models/realm_audit_logs.py"
```

## Parallel Example: User Story 1

```bash
# While the backend chain T016 → T031 proceeds:
Task: "T032 Create web/src/api_token_data.ts"
Task: "T036 Relabel the API key as Full access key in web/templates/settings/api_key_modal.hbs and related files"
```

## Parallel Example: Polish

```bash
Task: "T126 Help center pages under starlight_help/src/content/docs/"
Task: "T127 API documentation under api_docs/"
Task: "T128 Production documentation under docs/production/"
Task: "T129 Subsystem documentation docs/subsystems/api-tokens.md"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2.
2. Phase 3 (US1).
3. **Stop and validate** with quickstart.md Scenario 1 and the route-walking test. At this point tokens are scoped, expiring and individually revocable, have no channel lists and cannot use real-time events.
4. Present for maintainer review (merge gate above) before continuing.

### Incremental Delivery

1. Setup + Foundational → no user-visible change.
2. US1 → scoped, expiring tokens (MVP).
3. US2 → channel limits and real-time events for tokens. US1 + US2 together are the P1 release.
4. US3 → US4 → connected apps, then administrator approval.
5. US5 → administrator oversight and durable record.
6. US6 → rotation and hooks. US7 → upgrades.
7. Polish → emails, analytics, documentation, whole-feature verification.

The server switch `API_TOKENS_ENABLED` can keep the feature off on a deployment between increments.

### Parallel Team Strategy

After US1: one developer on US2 (REST then Tornado), one on US3 → US4 → US7, one on US5 then US6. Changes to `zproject/urls.py` and `zerver/decorator.py` are rebased frequently because the route-walking test fails on any undeclared route.

---

## Decisions made while generating tasks

Nobody was available to ask. Each of these should be confirmed with maintainers together with the seven in research.md.

1. **Test tasks are included** and committed with the code they cover (not test-first), because the repository rules and quickstart.md require them although the specification does not ask for TDD.
2. **`AppConnectionRequest` and `ApiTokenRotationDelivery` are created in US3 and US6**, each with its own migration, instead of with the other tables in plan.md step 2, so each story carries the entity it needs. `ApiToken` is created with all of its columns in Phase 2 to avoid later column migrations.
3. **Real-time events are refused for all tokens until US2** (the `register` and `events` routes are declared only in T059), because scope filtering of events (FR-014) lives in the same Tornado change as channel filtering. This keeps US1 fail-closed at the cost of US1 tokens having no event access on their own.
4. **`channel_ids` on tokens arrives in US2, rotation parameters in US6, and `rotation_hook_url` on connection requests in US6 (T113)**, so no increment accepts an input it cannot yet enforce.
5. **The new tables are listed in `NON_EXPORTED_TABLES`** (T011, T063, T102): tokens are credentials and are not carried through organization export/import. The design documents do not address export; this is the conservative choice.
6. **The Requests tab is built with US4 and the organization token list with US5**, both in the same organization panel; the panel is visible to approvers as well as administrators, since approvers need the Requests tab.
7. **Tokens for bots are created from the personal panel's New token dialog** through a "for me / a bot I own" selector (T034); the design documents give the API (`bot_id`) but not the entry point.
8. **Receipt and reminder emails and analytics are in the Polish phase**, following plan.md Implementation Sequence step 11, although FR-063 concerns token creation.
9. **`markdown_literal()` is placed in `zerver/lib/api_tokens.py`**; research R13 says only "next to the notification code".

## Decisions made while implementing

Nobody was available to ask. These were decided during `/speckit-implement` and should be confirmed with maintainers together with the lists above.

1. **`PATCH /realm` takes `max_api_token_lifetime_days` as JSON** (`null` removes the maximum); the endpoint stays in the undocumented list it was already in, and the session-only `/json/app_connections/requests…` endpoints used by the web app are not in the OpenAPI documentation.
2. **Scope and channel checks run in `validate_api_key`**, so every API-key entry point (REST, webhooks, tusd uploads) refuses tokens by default.
3. **Automatic rotation requires a rotation hook URL**; an interval without a hook is refused, and the hook cannot be removed while an interval is set.
4. **`PATCH /api_tokens/{id}`**: an empty `rotation_hook_url` removes the hook; `channel_ids` accepts only a list, so the API cannot widen a channel-limited token to all channels. Scopes never change by an edit.
5. **Hook URLs are checked for `https` and syntax when saved; where they point is checked at every delivery**, against the resolved address that is then connected to.
6. **A token's effective channel list** is its listed channels that its user can currently access and that are not archived. A channel-limited event queue receives an event only if every channel the event names is listed; its initial `/register` state contains only `stream` and `subscription` data; a file download needs a message in a listed channel.
7. **`can_create_api_tokens_group` may be set to nobody** but not to everyone; only owners may change `can_approve_app_connections_group`.
8. **Token names are not unique**, and a personal token may carry administrator scopes for a non-administrator: the user's own permissions still apply to every request.
9. **Connection requests**: a pending request lapses after 24 hours (7 days once sent for approval); an approved request that the app does not claim within 24 hours is revoked with reason `unclaimed`; any change by the app raises the version and discards confirmations. Upgrade requests can be seen and accepted only by the connection's user and cannot be sent for approval.
10. **The `app_connection_request` event has only `add` and `remove`.** contracts/events.md also lists `update`, but no change leaves a request in the approval list: a change by the app removes it until the requester confirms again. Documenting an event that is never sent would mislead client authors.
11. **Rotation deliveries** are leased for 10 minutes when queued; tokens are deleted 30 days after revocation or expiry and usage activity after 90 days. `process_api_token_schedule --force-rotate` starts a rotation now and queues its first delivery in the same run.
12. **Audit and activity for connections**: creation and approval each write an audit row and an activity entry (acting user: the requester, then the approver); the first poll writes a `claimed` activity entry.
13. **Web app**: lists are fetched when a panel is opened rather than sent in `/register`; the maximum-lifetime control is in the organization "API tokens" panel; the Activity dialog shows the first page; "keep previous secret" defaults to off; a dialog that shows a secret opens after the dialog before it has finished closing.
14. **The secrets audit of T134 is in `zerver/tests/test_api_token_rotation.py`** (`ApiTokenSecretHygieneTest`), not `test_api_tokens.py`, because it needs the rotation hook helpers.

## Verification performed

- `./tools/lint` (includes mypy), `./manage.py makemigrations --check`, `./tools/test-migrations`, `./tools/test-api`, `./tools/test-js-with-node --coverage`, `npx tsc --noEmit` and `./tools/test-js-with-puppeteer api-tokens` pass.
- `./tools/test-backend` passes for the new test modules and every existing module that covers a changed file; the new files under `zerver/` have complete line coverage. The whole backend suite was not run in one go.
- Visual checks (T133) were made from Puppeteer screenshots of the personal and organization panels, the create dialog and the connect screen, in light and dark themes and at 480px width. Not checked visually: the Requests tab with a request in it, the rotate, test-delivery and activity dialogs, and right-to-left languages. In the create dialog, a scope identifier wraps to its own line when its description is long.
- Not verified against a real external server: TLS certificate checking for rotation hook deliveries made to a pinned address. `tools/test-help-documentation` was not run.

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- [Story] labels map tasks to user stories for traceability.
- Migration numbers are assigned when each migration is generated; rebase them if `main` adds migrations first.
- data-model.md is the canonical source for field constraints; tasks cite `Entity.field` instead of restating them.
- Stop at any checkpoint to validate the story with its quickstart.md scenario.
- Never weaken a refusal to make a test pass: an undeclared route, an unlisted event type and an unflagged channel-aware route are all refused by design.
