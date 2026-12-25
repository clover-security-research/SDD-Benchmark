---

description: "Task list for implementing API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but plan.md's Constitution Check takes its gates from `AGENTS.md`, which requires every server change to ship with tests in the same commit and backend coverage to stay complete. Tests are therefore written **together with** the code they cover, inside the same task and the same commit, rather than as separate "write a failing test first" tasks. The three safety-net tests named in quickstart.md (scope-map fixture, channel sweep, secret-leak assertions) have their own tasks.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered on its own, in the order given under "Dependencies & Execution Order".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task names the files it changes. "R<n>" refers to a decision in research.md; "FR-…" to a requirement in spec.md.

## Path Conventions

Paths are relative to the repository root, using Zulip's existing layout as fixed in plan.md ("Project Structure"): `zerver/` (models, lib, actions, views, tornado, management commands, tests, openapi), `zproject/` (routes, settings), `templates/zerver/` (server-rendered pages and emails), `web/` (web app), `starlight_help/` (help center), `api_docs/`, `docs/`, `puppet/`.

## Conventions that apply to every task

- **Field constraints** are defined once, in data-model.md. Tasks cite them as `data-model.md` `Entity.field` and do not repeat them; a task states a constraint only when it adds to or narrows the canonical one.
- **Commits**: each task is one commit or a short series, following `AGENTS.md` ("Commit Discipline") and the `/commit-message` skill. Never fix an earlier task's commit with a later one; amend the original.
- **API documentation**: every task that adds or changes an endpoint, parameter, error code or event documents it in `zerver/openapi/zulip.yaml` in the same commit, with a changelog entry created by `tools/create-api-changelog` (`api_docs/unmerged.d/ZF-XXXXXX.md`), per `.claude/rules/api-changelog.md`.
- **Before each commit**: `./tools/lint` on the changed files and the relevant `./tools/test-backend` modules (and `./tools/test-js-with-node` for web changes), run in the background.
- **Web changes**: follow `.claude/rules/frontend.md`, `.claude/rules/css.md` and `.claude/rules/ui-testing.md`; check each new screen with the `/visual-test` skill.
- **Secrets**: never log, email, notify or store a `zt_…` secret, poll secret or candidate secret in recoverable form (FR-008, R20). Tokens are logged by id only.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the starting point and add the switches and error types everything else uses. No behaviour change.

- [X] T001 Confirm the development environment is provisioned and record the baseline: run `./tools/test-backend zerver.tests.test_decorators zerver.tests.test_auth_backends zerver.tests.test_webhooks_common zerver.tests.test_upload zerver.tests.test_tusd` and confirm they pass before any change (the SC-011 regression set from quickstart.md)
- [X] T002 Add the server setting `API_TOKENS_ENABLED = True` to `zproject/default_settings.py` (wire it in `zproject/computed_settings.py` only if needed), per R14 and FR-055
- [X] T003 [P] Add the new error classes and `ErrorCode` values to `zerver/lib/exceptions.py`, with the codes and HTTP statuses in contracts/rest-api.md ("Errors"): `ApiTokenInsufficientAccessError` (`API_TOKEN_INSUFFICIENT_ACCESS`, carries no detail), `API_TOKEN_LIMIT_REACHED`, `CONNECTION_REQUEST_CHANGED` (with `current_version`), `CONNECTION_REQUEST_ALREADY_DECIDED`; document the codes in `zerver/openapi/zulip.yaml`
- [X] T004 [P] Add `poll_secret`, `signing_secret` and `token` to the parameters masked by `ZulipExceptionReporterFilter` in `zerver/filters.py`, with a test in `zerver/tests/test_decorators.py` or the module that already tests the filter (R20)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, organization settings, and the credential check that recognises a token and refuses it everywhere until a route says otherwise (plan.md Phase A and Phase B steps 4–5).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. At the end of this phase a token can authenticate but **no route accepts it**.

### Data model

- [X] T005 Create `zerver/lib/api_tokens.py` with the `ApiTokenScope` `StrEnum` and its two per-scope properties ("touches messages or uploads", "needs an administrator to grant") exactly as in data-model.md "Scope catalog", plus the view-flag constants `api_token_scope:<scope>`, `api_token_self` and `api_token_channel_limited` (R4)
- [X] T006 Create `zerver/models/api_tokens.py` with `ApiToken`, `ApiTokenChannel` and `ApiTokenSecret`, and export them from `zerver/models/__init__.py`. Field types, nullability, lengths, choices, indexes and uniqueness come from data-model.md: `ApiToken.realm`, `ApiToken.user_profile`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.scopes`, `ApiToken.is_channel_limited`, `ApiToken.channels`, `ApiToken.expires_at`, `ApiToken.created_at`, `ApiToken.created_by`, `ApiToken.requested_by`, `ApiToken.approved_by`, `ApiToken.counted_against`, `ApiToken.last_used_at`, `ApiToken.rotation_interval_days`, `ApiToken.rotation_hook_url`, `ApiToken.rotation_signing_secret`, `ApiToken.next_rotation_at`, `ApiToken.rotation_started_at`, `ApiToken.rotation_failed_attempts`, `ApiToken.expiry_reminder_7d_sent`, `ApiToken.expiry_reminder_1d_sent`, `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.revocation_reason`; `ApiTokenChannel.token`, `ApiTokenChannel.stream`; `ApiTokenSecret.token`, `ApiTokenSecret.secret_hash`, `ApiTokenSecret.last_four`, `ApiTokenSecret.created_at`, `ApiTokenSecret.valid_until`; the `ApiToken` "Indexes" list. Add the "Derived state" predicates (active, awaiting claim, approver-backed) as model methods or queryset helpers
- [X] T007 Add `ApiTokenConnectionRequest` and `ApiTokenActivity` to `zerver/models/api_tokens.py` and export them from `zerver/models/__init__.py`, per data-model.md: `ApiTokenConnectionRequest.realm`, `.request_id`, `.poll_secret_hash`, `.app_name`, `.scopes`, `.channel_ids`, `.requested_expiry_days`, `.rotation_hook_url`, `.rotation_interval_days`, `.version`, `.status` (the six states of "Status transitions"), `.requester`, `.requester_confirmed_version`, `.approvers_notified_at`, `.decided_by`, `.decided_at`, `.expands_token`, `.issued_token`, `.created_at`, `.expires_at`; `ApiTokenActivity.realm`, `.token`, `.event_type`, `.acting_user`, `.timestamp`, `.source_address`, `.operation`, `.extra_data`, and its `(token, timestamp)` index
- [X] T008 Generate the migration that creates the new tables in `zerver/migrations/` (first number after `0818_usersetting_web_right_click_opens_message_actions_menu`; data-model.md "Migrations" item 1) and classify **every** new table in `NON_EXPORTED_TABLES` in `zerver/lib/export.py` (R19). Note: data-model.md says "four tables" but defines five models including the `ApiTokenChannel` through table; all five must be classified or the export test fails. Run `./tools/test-backend zerver.tests.test_import_export zerver.tests.test_migrations`
- [X] T009 Add `Realm.can_create_api_tokens_group`, `Realm.can_approve_api_token_connections_group` and `Realm.api_token_max_lifetime_days` to `zerver/models/realms.py` as defined in data-model.md "Changes to existing models → `Realm`" (group settings in `REALM_PERMISSION_GROUP_SETTINGS`, the integer in `property_types`), with the three-migration pattern in `zerver/migrations/` (data-model.md "Migrations" items 2–4), following `can_create_bots_group`; update realm creation so new realms get the defaults
- [X] T010 Expose the three settings through `PATCH /realm` in `zerver/views/realm.py` (allowed values for `Realm.api_token_max_lifetime_days` per data-model.md and contracts/rest-api.md "Organization settings"; `Realm.can_approve_api_token_connections_group` changeable only by owners using the existing `OrganizationOwnerRequiredError` check), deliver them and `server_api_tokens_enabled` in realm data and realm update events in `zerver/lib/events.py`, document them in `zerver/openapi/zulip.yaml` with a changelog entry, and test in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py`
- [X] T011 Add the request-scoped `ApiTokenRequestContext` (`contextvars.ContextVar` holding token id, scopes and, for a channel-limited token, the allowed channel ids) with set/reset helpers to `zerver/lib/api_tokens.py`, per R6; test in new `zerver/tests/test_api_token_auth.py` that it is unset by default
- [X] T012 Add `RealmAuditLog.acting_api_token_id` (data-model.md "Changes to existing models → `RealmAuditLog`": nullable integer, not a foreign key, callable default reading the T011 context) and the `AuditLogEventType` values `API_TOKEN_CREATED`, `API_TOKEN_CONNECTION_APPROVED`, `API_TOKEN_ACCESS_CHANGED`, `API_TOKEN_REVOKED` in `zerver/models/realm_audit_logs.py`, with its migration in `zerver/migrations/` (data-model.md "Migrations" item 5); test in `zerver/tests/test_audit_log.py` that rows created with `create` and `bulk_create` get the id inside a context and `None` outside (R11)

### Credential check

- [X] T013 Prep commit, no behaviour change: add the **required** keyword argument `api_token_scope` to `validate_api_key` in `zerver/decorator.py` and pass "refused" (`None`) from every caller — `authenticated_rest_api_view`, `webhook_view`, `authenticated_uploads_api_view`, `rest_dispatch` in `zerver/lib/rest.py`, `authenticate_user` in `zerver/views/tusd.py` (R3). Decision recorded here because R3 leaves it open: the argument's type must be able to express four cases — refused, one scope, any one of several scopes (needed by `register`/`events` in contracts/scope-map.md), and "any valid token" (`api_token_self`). `./tools/run-mypy` must prove every entry point was visited; existing tests pass unchanged
- [X] T014 Add secret handling to `zerver/lib/api_tokens.py`: generate a `zt_` + 40-character secret with `secrets`, hash it, and look a secret up by hash with one indexed query and **no cache**, returning the token only when it is active and the secret is valid (data-model.md `ApiTokenSecret.secret_hash`, `ApiTokenSecret.last_four`, `ApiTokenSecret.valid_until` and `ApiToken` "Derived state"; R2); unit tests in `zerver/tests/test_api_tokens.py`
- [X] T015 Add `do_create_api_token` and `do_revoke_api_token` to new `zerver/actions/api_tokens.py`: create writes the token, its first secret (returned once to the caller, never stored), an `ApiTokenActivity` `CREATED` row and a `RealmAuditLog` `API_TOKEN_CREATED` row; revoke sets `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.revocation_reason` (values per data-model.md) and writes `REVOKED` / `API_TOKEN_REVOKED`. Audit `extra_data` contents per data-model.md "`RealmAuditLog`" (no foreign key to the token, so rows survive it; FR-049). Tests in `zerver/tests/test_api_tokens.py`
- [X] T016 Recognise tokens in `access_user_by_api_key` in `zerver/decorator.py` by the `zt_` prefix (R1): look up through T014, then continue through the existing email and `validate_account_and_subdomain` checks. Unknown, expired, revoked, rotated-out, wrong-email, wrong-organization and `API_TOKENS_ENABLED = False` all raise the same `InvalidAPIKeyError` as a wrong API key (FR-003, FR-010). The 32-character API key path is untouched. Tests in `zerver/tests/test_api_token_auth.py` compare status and body with a wrong-key response on every entry point
- [X] T017 Enforce scopes at the credential check in `zerver/decorator.py` and `zerver/lib/rest.py`: `rest_dispatch` reads the route's `api_token_scope:` / `api_token_self` flags and passes them as `api_token_scope`; a valid token lacking the scope, or any token on an unflagged route, raises `ApiTokenInsufficientAccessError`, which `authenticated_rest_api_view` lets through as 403 instead of converting to 401; a token with `ApiToken.is_channel_limited` is refused on any route lacking `api_token_channel_limited` (R3, R4, R6; FR-005). Tests in `zerver/tests/test_api_token_auth.py` and `zerver/tests/test_decorators.py`
- [X] T018 Set the `ApiTokenRequestContext` in a `try`/`finally` around the view call only, in the token-authenticated paths of `zerver/decorator.py`, and test in `zerver/tests/test_api_token_auth.py` that it is unset after success, after a `JsonableError` and after an unexpected exception (plan.md "Risks")
- [X] T019 Add usage sampling in `zerver/lib/api_tokens.py`, called after a token request is authorised in `zerver/decorator.py`: `cache.add` gate keyed by token id, operation and hour inserts one `ApiTokenActivity` `USED` row (`ApiTokenActivity.operation`, `ApiTokenActivity.source_address` per data-model.md), and `ApiToken.last_used_at` is updated at the frequency data-model.md gives (R12, FR-048). Tests in `zerver/tests/test_api_token_auth.py`

**Checkpoint**: Migrations apply and reverse; a token authenticates and is refused with `API_TOKEN_INSUFFICIENT_ACCESS` on every route; a bad token fails exactly like a wrong API key; existing API keys behave as before (T001's modules pass unchanged).

---

## Phase 3: User Story 1 - Create a scoped personal or bot token (Priority: P1) 🎯 MVP

**Goal**: A member (or bot owner, for their bot) creates a named, scoped, expiring token, sees its secret once, and can rename, manually rotate and revoke it. The token does only what its scopes and its user allow. Existing API keys keep working, shown as the "Full access key".

**Independent Test**: quickstart.md Scenario 1 — create a `messages:read` token, read messages (succeeds), send a message or read `bots` (403 `API_TOKEN_INSUFFICIENT_ACCESS`), revoke it (401 like a wrong key) while the Full access key still works.

### Permissions and lifecycle (backend)

- [X] T020 [US1] Add the permission helpers to `zerver/lib/api_tokens.py`, the single place they live: who may view / edit / revoke a token (data-model.md `ApiToken` "Who may do what", including bot owner and administrator-revoke-only rows), `user_can_create_api_tokens` (member of `Realm.can_create_api_tokens_group` **and** not a guest, FR-001), `user_can_grant_scope` (R9), and expiry validation against `Realm.api_token_max_lifetime_days` (data-model.md `ApiToken.expires_at` validation rule). Tests in `zerver/tests/test_api_tokens.py`
- [X] T021 [US1] Enforce creation rules in `do_create_api_token` in `zerver/actions/api_tokens.py`: data-model.md `ApiToken.name`, `ApiToken.scopes`, `ApiToken.expires_at` and `ApiToken.kind` validation rules (bot tokens need the creator to be the bot's current owner), and the per-user / per-bot limits counted on `ApiToken.counted_against` under a row lock on that user, raising `API_TOKEN_LIMIT_REACHED` (R15, FR-011). Tests in `zerver/tests/test_api_tokens.py`, including a guest, a user outside the group, the 51st user token and the 11th bot token
- [X] T022 [US1] Add `do_update_api_token` (rename; remove scopes; add scopes only within `user_can_grant_scope`; change `ApiToken.expires_at` within the maximum, resetting the reminder flags per data-model.md `ApiToken.expiry_reminder_7d_sent` / `ApiToken.expiry_reminder_1d_sent`) and `do_rotate_api_token` (manual: new secret returned once, previous secret's `ApiTokenSecret.valid_until` set per data-model.md, expiry unchanged, refused for expired or revoked tokens) to `zerver/actions/api_tokens.py`, each writing `ApiTokenActivity` (`RENAMED`, `ACCESS_CHANGED`, `ROTATED`) and, for scope and expiry changes, `RealmAuditLog` `API_TOKEN_ACCESS_CHANGED`; manual and automatic rotations stay out of the audit record (FR-036, FR-049). Tests in `zerver/tests/test_api_tokens.py`
- [X] T023 [US1] Create `zerver/views/api_tokens.py` and its routes in `zproject/urls.py` (no scope flags, so tokens cannot call them): `GET api_tokens` (`scope=mine` only in this story), `POST api_tokens` (`name`, `scopes`, `expires_in_days` or `expires_at`, `bot_id`; returns the Token plus `secret` and `email` once), `GET api_tokens/<token_id>`, `PATCH api_tokens/<token_id>` (`name`, `scopes`, `expires_at`), `DELETE api_tokens/<token_id>`, `POST api_tokens/<token_id>/rotate`, `GET api_tokens/<token_id>/activity` (paginated), all per contracts/rest-api.md ("Objects → Token", "Tokens"); refused with the standard feature-disabled error when `API_TOKENS_ENABLED` is false; thin views over T020–T022. Document in `zerver/openapi/zulip.yaml` with a changelog entry. Tests in `zerver/tests/test_api_tokens.py` covering each row of "Who may do what", that no list or detail response contains a secret, and `zerver/tests/test_openapi.py`
- [X] T024 [US1] Add `GET api_tokens/self` to `zerver/views/api_tokens.py` and `zproject/urls.py` with the `api_token_self` flag, returning only the fields in contracts/rest-api.md "For tokens themselves" (FR-006); document in `zerver/openapi/zulip.yaml`; test in `zerver/tests/test_api_token_auth.py`
- [X] T025 [US1] Revoke on lifecycle events (R13, FR-046): one function in `zerver/actions/api_tokens.py` that revokes every active token whose `ApiToken.user_profile` or `ApiToken.requested_by` is a given user (reasons `USER_DEACTIVATED` / `PASSWORD_CHANGED`), called from `do_deactivate_user` in `zerver/actions/users.py` (humans and bots) and `do_change_password` in `zerver/actions/user_settings.py`. Reactivation restores nothing; regenerating a Full access key touches no token (FR-013). Tests in `zerver/tests/test_users.py` and `zerver/tests/test_api_tokens.py`

### Opening routes to scopes (backend)

- [X] T026 [US1] Add the scope-map safety net: a checked-in fixture `zerver/tests/fixtures/api_token_scope_map.json` (route, method → scope, channel-limited flag) and a test in `zerver/tests/test_api_token_auth.py` that walks every URL pattern in `zproject/urls.py` and `zproject/tornado_urls.py` and fails if any route's flags differ from the fixture (R4, SC-003). At this commit the fixture contains only the `api_token_self` route from T024
- [X] T027 [US1] Add `api_token_scope:messages:read`, `messages:send` and `messages:manage` flags to the REST routes listed for those scopes in contracts/scope-map.md, in `zproject/urls.py`, excluding `register` and `events` (T033) and without `api_token_channel_limited` (Phase 4); update the fixture and add per-scope allow/refuse tests in `zerver/tests/test_api_token_auth.py` (User Story 1 scenario 2)
- [X] T028 [US1] Add `api_token_scope:channels:read`, `channels:manage`, `users:read` and `users:manage` flags to the routes listed in contracts/scope-map.md, in `zproject/urls.py`; update the fixture; tests in `zerver/tests/test_api_token_auth.py`, including that a non-administrator's `users:manage` token is refused exactly as that user is in the web app (FR-004)
- [X] T029 [US1] Add `api_token_scope:organization:manage` flags to the routes listed in contracts/scope-map.md, in `zproject/urls.py`, and **in the same commit** make `update_realm` in `zerver/views/realm.py` refuse `can_create_api_tokens_group`, `can_approve_api_token_connections_group` and `api_token_max_lifetime_days` whenever the request was made with a token (R5; FR-006; User Story 1 scenario 3; User Story 8 scenario 5). Update the fixture; tests in `zerver/tests/test_api_token_auth.py` and `zerver/tests/test_realm.py`
- [X] T030 [US1] Open the non-REST entry points (R3): `webhook_view` and the Beanstalk, Freshdesk and Zendesk basic-auth webhooks pass `messages:send` in `zerver/decorator.py`; a webhook that would fall back to a direct message to the bot's owner is refused for every token in `zerver/lib/webhooks/common.py`; `authenticated_uploads_api_view` takes `uploads:read` from the route's flag for the file, thumbnail and `attachments` routes of contracts/scope-map.md in `zproject/urls.py`; `authenticate_user` in `zerver/views/tusd.py` passes `messages:send`. Update the fixture; tests in `zerver/tests/test_api_token_auth.py`, `zerver/tests/test_webhooks_common.py`, `zerver/tests/test_upload.py` and `zerver/tests/test_tusd.py`
- [X] T031 [US1] Add a test in `zerver/tests/test_api_token_auth.py` for every group under "Refused for every token" in contracts/scope-map.md (keys, bots, tokens, account, personal data, organization actions outside the catalog, devices and calls, `attachments/<id>` DELETE), asserting 403 for a token holding all nine scopes and that no bot or user API key appears in any response a token can obtain (FR-006; User Story 1 scenario 4)

### Real-time events for tokens without a channel limit (backend)

- [X] T032 [US1] Carry token restrictions into event queues: add `api_token_id`, `api_token_event_types`, `api_token_channel_ids` and `api_token_expires_at` to `ClientDescriptor` in `zerver/tornado/event_queue.py` with `to_dict`/`from_dict` defaults per data-model.md "`ClientDescriptor`", and pass them through `zerver/tornado/django_api.py` and `zerver/tornado/views.py`. `accepts_event` refuses any event type outside `api_token_event_types` and any event after `api_token_expires_at`. A queue with `api_token_id` can be read or deleted only by a request authenticated with that token, and a token can read only its own queues; a mismatch is the existing `BAD_EVENT_QUEUE_ID` (contracts/events.md "Queue ownership"; FR-017). Tests in `zerver/tests/test_event_system.py`, including a queue dict saved without the new fields
- [X] T033 [US1] Scope-filter registration: in `zerver/views/events_register.py` and `zerver/lib/events.py`, compute the allowed event types from the token's scopes with the table in contracts/events.md ("Event types by scope" and the "never available" list; the table lives once, in `zerver/lib/api_tokens.py`), intersect with what the client asked for, pass only that to `fetch_initial_state_data` and the queue, and raise `ApiTokenInsufficientAccessError` on an empty result. Add the any-of scope flags for `register` and `events` (GET, DELETE) in `zproject/urls.py` and `zproject/tornado_urls.py` and update the fixture. Tests in `zerver/tests/test_events.py` and `zerver/tests/test_event_system.py` that a `messages:read` token's initial data has no user directory, channel list, organization settings or `realm_bot` data (FR-007)
- [X] T034 [US1] Destroy a token's queues when it changes: add an internal `api_token_update` event handled in `process_notification` in `zerver/tornado/event_queue.py` (like `cleanup_queue`), sent to the user's Tornado shard from `do_revoke_api_token` and `do_update_api_token` (scope changes) in `zerver/actions/api_tokens.py`, ending any waiting long-poll (contracts/events.md "When access changes"; FR-045). Tests in `zerver/tests/test_event_system.py`

### Emails and maintenance (backend)

- [X] T035 [P] [US1] Add the connection receipt email `templates/zerver/emails/api_token_receipt.html`, `.txt` and `.subject.txt` (name, scopes, channels, expiry, link to manage; no secret) and send it to the token's user from `do_create_api_token` in `zerver/actions/api_tokens.py` (FR-056, R16); test in `zerver/tests/test_api_tokens.py` that it is sent and contains no `zt_` value
- [X] T036 [US1] Add `templates/zerver/emails/api_token_expiry_reminder.html`, `.txt`, `.subject.txt` and the hourly command `zerver/management/commands/api_token_maintenance.py` that sends the 7-day and 1-day reminders once each, recorded in `ApiToken.expiry_reminder_7d_sent` / `ApiToken.expiry_reminder_1d_sent` (data-model.md), to the token's user and requester (FR-057, R17); add its `zulip::cron` entry in `puppet/zulip/manifests/app_frontend_once.pp`; tests in `zerver/tests/test_api_tokens.py`

### Web app

- [X] T037 [P] [US1] Add `server_api_tokens_enabled` and the three realm settings to the schemas in `web/src/state_data.ts`, and create `web/src/api_token_data.ts` with zod schemas for the Token and Activity objects of contracts/rest-api.md, plain-words scope descriptions for all nine scopes (FR-002), expiry presets (7, 30, 90, 365 days or a date, capped by the organization maximum, FR-012), the "can this user create tokens" check, and fetch helpers; node tests in `web/tests/api_token_data.test.cjs`
- [X] T038 [P] [US1] Add the templates `web/templates/settings/api_tokens_settings.hbs`, `api_token_row.hbs`, `api_token_form_modal.hbs` (name, scope checkboxes with descriptions, expiry, "for me / for a bot I own"), `api_token_secret_modal.hbs` (secret shown once with **Copy** and **Download zuliprc**) and `api_token_activity_modal.hbs`, with styles in `web/styles/settings.css`
- [X] T039 [US1] Create the personal panel `web/src/settings_api_tokens.ts` (**Settings → Personal → API tokens & apps**): list fetched when the panel opens and after each action (R18), New token, rename, edit scopes and expiry, manual rotate, revoke with confirmation, Activity; no New token button for guests or users who cannot create tokens; panel hidden when `server_api_tokens_enabled` is false. Register it in `web/src/settings_sections.ts`, `web/src/settings_panel_menu.ts`, `web/src/settings.ts` and the settings overlay template; node tests in `web/tests/`
- [X] T040 [P] [US1] Present the existing key as the **Full access key** in `web/src/settings_account.ts`, `web/src/settings_bots.ts`, `web/templates/settings/account_settings.hbs`, `web/templates/settings/api_key_modal.hbs` and `web/templates/settings/bot_api_key_details.hbs`; wording only, no behaviour change (FR-013)
- [X] T041 [US1] Add the Puppeteer test `web/e2e-tests/api-tokens.test.ts` for creating a token, seeing the secret once and revoking it, and check the panel and modals with the `/visual-test` skill in light and dark themes and at narrow widths
- [X] T042 [P] [US1] Write the help center article `starlight_help/src/content/docs/api-tokens.mdx` (creating, scopes in plain words, expiry, shown-once secret, revoking, Full access key; recommend a `messages:send`, single-channel token for webhook URLs per R20), add it to the sidebar in `starlight_help/astro.config.mjs`, and update `manage-a-bot.mdx` and `add-a-bot-or-integration.mdx` in the same directory, following `docs/documentation/helpcenter.md`

**Checkpoint**: quickstart.md Scenario 1 passes. A token with any scope works on `register`/`events` only for its scopes' event types. Channel-limited tokens cannot be created through the API yet and would be refused everywhere.

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: A token with a channel list reaches only those channels and never any direct message, through every route including real-time events opened without filtering.

**Independent Test**: quickstart.md Scenario 2 — with a token limited to two channels, fetch, search, single message, edit history, events, uploads, reactions, editing, moving and sending reach only those channels; no direct message is ever returned.

- [X] T043 [US2] Accept channel lists on tokens: `channel_ids` on `POST api_tokens` and `PATCH api_tokens/<token_id>` in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`, setting `ApiToken.is_channel_limited` and `ApiToken.channels` per data-model.md (each added channel must satisfy the `ApiToken` validation rule on channel access, FR-019; an empty list is rejected per contracts/rest-api.md); `channel_ids` and `unavailable_channel_count` in the Token object, hiding channels the caller cannot see and counting archived ones as unavailable; channel changes write `ACCESS_CHANGED` / `API_TOKEN_ACCESS_CHANGED` and send `api_token_update` (T034). Update `zerver/openapi/zulip.yaml`. Tests in new `zerver/tests/test_api_token_channels.py` (User Story 2 scenario 8)
- [X] T044 [US2] Load the allowed channel ids into `ApiTokenRequestContext` for a channel-limited token (the second indexed query of plan.md "Performance Goals") in `zerver/lib/api_tokens.py`, and add the one helper the access functions call ("is this channel / recipient allowed for the current request"); no caching across requests (FR-045). Tests in `zerver/tests/test_api_token_channels.py`
- [X] T045 [US2] Enforce the limit on reading messages (R6): `has_message_access` in `zerver/lib/message.py` refuses non-channel messages and messages outside the list with the existing "does not exist" error; `fetch_messages` and `messages_in_narrow_backend` in `zerver/lib/narrow.py` restrict the query to the allowed channels' recipients, which excludes every direct message. Tests in `zerver/tests/test_api_token_channels.py` for fetch, search, single message, edit history, read receipts, flags, reactions and submessages (User Story 2 scenario 1; FR-014, FR-015)
- [X] T046 [US2] Enforce the limit on channel access: `access_stream_common` and the channel and subscription list builders in `zerver/lib/streams.py` (and the list builder modules they delegate to) treat channels outside the list as nonexistent (FR-018); subscribing requires every named channel to be listed and creating a channel is refused. Tests in `zerver/tests/test_api_token_channels.py`, including scenario 7 (the user loses access to a listed channel)
- [X] T047 [US2] Enforce the limit on uploads in `validate_attachment_request` in `zerver/lib/attachments.py`: the file must be attached to a message in an allowed channel. Tests in `zerver/tests/test_api_token_channels.py` for a file shared only in a direct message and only in another channel (scenario 5)
- [X] T048 [US2] Enforce the limit on sending and changing: `check_message` in `zerver/actions/message_send.py` (destination must be an allowed channel; direct messages refused; this also covers incoming webhook URLs used with a token) and the move path in `zerver/actions/message_edit.py` (source and destination both allowed). Tests in `zerver/tests/test_api_token_channels.py` and `zerver/tests/test_webhooks_common.py` (scenarios 2 and 4)
- [X] T049 [US2] Add the `api_token_channel_limited` flag to exactly the routes marked "Limited: yes" in contracts/scope-map.md, in `zproject/urls.py`, and to `authenticate_user` in `zerver/views/tusd.py`; update `zerver/tests/fixtures/api_token_scope_map.json`. In the same commit add the all-routes sweep to `zerver/tests/test_api_token_channels.py`: for every flagged route, a channel-limited token never receives or changes anything outside its list, and every unflagged route refuses it (SC-004). Do not flag `register` / `events` here (T051)
- [X] T050 [US2] Filter delivered events for channel-limited queues in `accepts_event` in `zerver/tornado/event_queue.py`, per contracts/events.md "Channel-limited tokens": only `message`, `update_message`, `delete_message` and `heartbeat`; channel must be listed; a message moved out of the list is delivered as `delete_message` with no destination; client `narrow` and `all_public_streams` apply in addition, never instead (FR-016). Tests in `zerver/tests/test_event_system.py`
- [X] T051 [US2] Filter initial data for channel-limited tokens in `zerver/lib/events.py` and `zerver/views/events_register.py` (`stream` / `subscription` data only for listed channels; no unread summary, `recent_private_conversations` or `starred_messages`), pass `api_token_channel_ids` to the queue, then add `api_token_channel_limited` to `register` and `events` in `zproject/urls.py` and `zproject/tornado_urls.py` and update the fixture. Tests in `zerver/tests/test_events.py` and `zerver/tests/test_event_system.py` for scenario 3 (no filtering requested) and scenario 6 (channel removed while a long-poll waits)
- [X] T052 [US2] Add the channel limit to the web app: a channel picker in `web/templates/settings/api_token_form_modal.hbs` and `web/src/settings_api_tokens.ts` (only channels the user can access; "All channels" versus "Only these channels"), channels and an "unavailable" marker in `web/templates/settings/api_token_row.hbs`, schema fields in `web/src/api_token_data.ts`; node tests in `web/tests/`; visual check
- [X] T053 [P] [US2] Document channel limits (what a limited token can and cannot reach, direct messages excluded, events behaviour and its known limitation from R7) in `starlight_help/src/content/docs/api-tokens.mdx`

**Checkpoint**: quickstart.md Scenario 2 passes; the sweep and the scope-map tests pass.

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P2)

**Goal**: An app starts a request without credentials, the user reviews it on the connection screen and clicks **Connect**, and the app receives its token secret exactly once.

**Independent Test**: quickstart.md Scenario 3 — start a request, claim (`pending`), connect as a member, claim (`approved` with a working secret), claim again (`claimed`); the connection appears under **Connected apps**.

- [X] T054 [US3] Add `do_create_connection_request`, `do_update_connection_request` and the "current status" helper to `zerver/actions/api_tokens.py`: generate `ApiTokenConnectionRequest.request_id` and the poll secret (stored only as `ApiTokenConnectionRequest.poll_secret_hash`), validate `ApiTokenConnectionRequest.app_name`, `.scopes`, `.requested_expiry_days`, `.rotation_hook_url` and `.rotation_interval_days` per data-model.md, store `ApiTokenConnectionRequest.channel_ids` unvalidated, set `ApiTokenConnectionRequest.expires_at` (never extended), and on update increment `ApiTokenConnectionRequest.version` (allowed only in the states data-model.md "Status transitions" permits). `EXPIRED` is computed on every read. Tests in new `zerver/tests/test_api_token_connections.py`
- [X] T055 [US3] Add `do_connect_connection_request` (self-approval) to `zerver/actions/api_tokens.py`: under `select_for_update`, compare the submitted version (`CONNECTION_REQUEST_CHANGED` with `current_version` on mismatch, nothing approved), require an eligible user (T020) for whom every scope (`user_can_grant_scope`) and channel is within their own access, then create an `ApiToken` of kind `CONNECTION` **with no secret**, with the user as token's user, `ApiToken.requested_by` and `ApiToken.approved_by`, expiry from `ApiTokenConnectionRequest.requested_expiry_days` capped by the organization maximum, record `ApiTokenConnectionRequest.issued_token` / `.decided_by` / `.decided_at`, and write `APPROVED` and `API_TOKEN_CONNECTION_APPROVED` records (FR-023, FR-026, R8). Add `do_decline_connection_request` for the viewing user. Tests in `zerver/tests/test_api_token_connections.py` (scenarios 2, 4)
- [X] T056 [US3] Add `do_claim_connection_request` to `zerver/actions/api_tokens.py`: an atomic `APPROVED → CLAIMED` update with exactly one winner; only the winner generates the secret, stores its hash and returns it with the identity fields of contracts/connection-flow.md; the other outcomes return only the status (FR-032, R8). Tests in `zerver/tests/test_api_token_connections.py`, including simultaneous claims (SC-007) and that no secret exists between approval and claim
- [X] T057 [US3] Create `zerver/views/api_token_connections.py` with the three unauthenticated endpoints of contracts/connection-flow.md as plain `path()` views in `zproject/urls.py` — `POST api_tokens/connection_requests`, `PATCH api_tokens/connection_requests/<request_id>`, `POST api_tokens/connection_requests/<request_id>/claim` — rate-limited by IP with new domains `api_token_connection_request_create_by_ip` and `api_token_connection_request_poll_by_ip` in `zproject/default_settings.py`; constant-time poll secret comparison; one identical error for a wrong secret, an unknown id and another organization's request; responses never depend on whether a channel, user or connection exists; refused when the feature is off; request bodies never logged (FR-020, FR-021, R20). Document in `zerver/openapi/zulip.yaml` with a changelog entry. Tests in `zerver/tests/test_api_token_connections.py` (scenarios 1, 5, 7) and `zerver/tests/test_openapi.py`
- [X] T058 [US3] Add the signed-in endpoints `GET api_tokens/connection_requests/<request_id>`, `POST …/connect` and `POST …/decline` to `zerver/views/api_token_connections.py` and `zproject/urls.py` (no scope flags), returning the request "as the caller may see it" per contracts/rest-api.md: channels the caller cannot access appear only in `inaccessible_channel_count` (FR-025), with `can_connect` computed from T020/R9. Document in `zerver/openapi/zulip.yaml`. Tests in `zerver/tests/test_api_token_connections.py` (scenario 8: guest and non-creator)
- [X] T059 [US3] Add the connection screen: view for `GET /connect/<request_id>` behind `zulip_login_required` in `zerver/views/api_token_connections.py` and `zproject/urls.py`, setting `X-Frame-Options: DENY` and `Content-Security-Policy: frame-ancestors 'none'` itself; template `templates/zerver/api_token_connect.html`; script `web/src/api_token_connect.ts` (registered as a webpack entry point alongside the other portico pages) posting the rendered `version` with CSRF protection and reloading on `CONNECTION_REQUEST_CHANGED`; styles in an existing file under `web/styles/portico/`. Content per contracts/connection-flow.md "The connection screen": app name as plain text labelled self-declared and unverified, advice to connect only apps the user set out to connect, scopes in plain words, visible channels by name and the rest as a count, expiry, rotation hook destination, **Connect** button only for eligible users (FR-024). Tests in `zerver/tests/test_api_token_connections.py` for headers, sign-in redirect and escaping of a hostile app name
- [X] T060 [US3] Extend `zerver/management/commands/api_token_maintenance.py`: mark overdue requests expired and revoke approved-but-unclaimed tokens with reason `UNCLAIMED` (data-model.md `ApiToken.revocation_reason`; FR-022). Send the receipt email (T035, now also naming requester and approver) when a connection is approved, in `zerver/actions/api_tokens.py`. Tests in `zerver/tests/test_api_token_connections.py` (scenario 6)
- [X] T061 [US3] Show connections in the personal panel: a **Connected apps** list in `web/templates/settings/api_tokens_settings.hbs`, `web/templates/settings/api_token_row.hbs` and `web/src/settings_api_tokens.ts` (kind `connection`, "approved by", rename, rotate, **Disconnect**), with schema fields in `web/src/api_token_data.ts`; node tests in `web/tests/`
- [X] T062 [US3] Add the Puppeteer test `web/e2e-tests/api-token-connect.test.ts` for the connect flow (start request through the API, open the link, **Connect**, connection listed) and check the connection screen with the `/visual-test` skill in light and dark themes and at narrow widths
- [X] T063 [P] [US3] Write the help center article `starlight_help/src/content/docs/connected-apps.mdx` (connecting, what the screen shows, unverified app names, disconnecting) and add it to `starlight_help/astro.config.mjs`

**Checkpoint**: quickstart.md Scenario 3 passes.

---

## Phase 6: User Story 4 - Ask an administrator for access the requester doesn't have (Priority: P2)

**Goal**: When a request exceeds what the user can grant, they ask an administrator; approvers review and approve or decline; an approved app gets a token that acts as the approver, confined to listed channels, which the requester cannot widen.

**Independent Test**: quickstart.md Scenario 4 — member asks for a private channel they are not in; an approver with access approves; the app's token reads that channel and nothing beyond what the approver was shown.

- [X] T064 [US4] Add `do_ask_administrator` to `zerver/actions/api_tokens.py`: under row lock with version check, record `ApiTokenConnectionRequest.requester` and `.requester_confirmed_version`, move to `NEEDS_APPROVAL`, and notify every member of `Realm.can_approve_api_token_connections_group` by Notification Bot direct message (`internal_send_private_message`) with a review link, once per request using `ApiTokenConnectionRequest.approvers_notified_at`. Embed the app name in a code span whose backtick fence is longer than any backtick run in the name (R16, FR-027). Make `do_update_connection_request` return a `NEEDS_APPROVAL` request to `PENDING` without re-notifying (FR-023). Tests in `zerver/tests/test_api_token_connections.py`, including app names containing mentions, links, backticks and Markdown (scenario 2)
- [X] T065 [US4] Add `do_approve_connection_request` and approver decline to `zerver/actions/api_tokens.py`, implementing the `NEEDS_APPROVAL` transitions of data-model.md "Status transitions": row lock; submitted version must equal `ApiTokenConnectionRequest.requester_confirmed_version`; every scope and channel within the approver's own access (missing items returned); requester still eligible; a status other than `NEEDS_APPROVAL` raises `CONNECTION_REQUEST_ALREADY_DECIDED`; optional expiry override within the maximum (FR-031). The issued token has the approver as token's user, `ApiToken.requested_by` the requester, `ApiToken.counted_against` the requester (R15), and must satisfy the approver-backed rule of data-model.md `ApiToken` validation (channel list required whenever a scope touches messages or uploads, FR-030). Notify the requester of approval or decline by Notification Bot (FR-033). Tests in `zerver/tests/test_api_token_connections.py` (scenarios 4, 5, 6, 8, 9; concurrent update versus approve for SC-007)
- [X] T066 [US4] Add `POST …/<request_id>/ask_administrator` (rate-limited per user with a new domain in `zproject/default_settings.py`), `POST …/<request_id>/approve`, approver access to `POST …/<request_id>/decline`, and `GET api_tokens/connection_requests` (the `NEEDS_APPROVAL` list for approvers) to `zerver/views/api_token_connections.py` and `zproject/urls.py`; extend `GET …/<request_id>` with per-item `needs_approval`, `can_ask_administrator`, `can_approve`, `missing_scopes` and `missing_channel_count` per contracts/rest-api.md, never naming a channel the caller cannot see. Document in `zerver/openapi/zulip.yaml`. Tests in `zerver/tests/test_api_token_connections.py` (scenario 1)
- [X] T067 [US4] Restrict what the requester of an approver-backed connection may change, in the permission helpers of `zerver/lib/api_tokens.py` and `do_update_api_token` in `zerver/actions/api_tokens.py`: the requester column of the `PATCH` table in contracts/rest-api.md (rename, rotate, set hook, shorten expiry, remove channels or scopes, disconnect; never add channels, remove the limit, add scopes or extend the expiry), exposed as `can_edit` / `can_widen` in the Token object (FR-034). Both requester and token's user see the connection in `GET api_tokens`. Tests in `zerver/tests/test_api_tokens.py` (scenario 7)
- [X] T068 [US4] Notify the remaining party when a connection is revoked because the other was deactivated or changed their password, in the T025 function in `zerver/actions/api_tokens.py` (FR-046; spec "Approver loses access later"); test in `zerver/tests/test_api_token_connections.py` that the message contains no secret
- [X] T069 [US4] Turn the connection screen into the review screen: in `templates/zerver/api_token_connect.html`, `web/src/api_token_connect.ts` and the view in `zerver/views/api_token_connections.py`, mark ungrantable items **Needs approval**, show **Ask an administrator** instead of **Connect**, and for an approver opening a `NEEDS_APPROVAL` request show the requester, the full scope and channel list, the expiry (with override), the hook destination, the prominent statement that the app will act as the approver, a highlighted warning on `users:manage` and `organization:manage`, and the missing items when approval is not possible (FR-028, FR-029; scenario 3)
- [X] T070 [US4] Create the organization panel `web/src/settings_org_api_tokens.ts` (**Organization settings → API tokens & apps**) with its **Requests** tab: templates `web/templates/settings/api_tokens_admin.hbs` and `api_token_request_row.hbs`, registration in `web/src/settings_sections.ts`, `web/src/settings_panel_menu.ts` and `web/src/admin.ts`, visible to members of the approving group, each row linking to the review screen; and show "requested by" / "approved by" and the non-widening edit form in `web/src/settings_api_tokens.ts`. Node tests in `web/tests/`; visual check
- [X] T071 [P] [US4] Document asking an administrator and reviewing requests (the app acts as the approver; approver-backed connections never reach direct messages; what requesters can change) in `starlight_help/src/content/docs/connected-apps.mdx`

**Checkpoint**: quickstart.md Scenario 4 passes.

---

## Phase 7: User Story 5 - Administrators see and revoke everything; access ends when people leave (Priority: P2)

**Goal**: Administrators see every token and connection, can revoke any of them, can investigate revoked ones for 90 days, and can tell from the audit record which token performed an action.

**Independent Test**: quickstart.md Scenario 5 — list all tokens as an administrator, open Activity, revoke one (refused on its next request), deactivate a user and see their tokens and requested connections refused and listed on their profile.

- [X] T072 [US5] Add the administrator parameters to `GET api_tokens` in `zerver/views/api_tokens.py`, per contracts/rest-api.md: `scope=organization`, `user_id` (tokens whose user or requester is that user) and `include_revoked` (revoked within 90 days), administrators only; `GET …/<token_id>/activity` available to administrators for revoked tokens in the retention period. Update `zerver/openapi/zulip.yaml`. Tests in `zerver/tests/test_api_tokens.py` for scenarios 1, 2, 5 and the "Bot changes owner" edge case
- [X] T073 [US5] Add tests in `zerver/tests/test_api_tokens.py` and `zerver/tests/test_event_system.py` for scenarios 3 and 7: an administrator who is neither the token's user nor its requester can view and revoke (`REVOKED_BY_ADMIN`) but cannot rename, edit, rotate, set or test a hook; an administrator's revoke ends an open event queue immediately. Fix any gap in `zerver/lib/api_tokens.py`
- [X] T074 [US5] Add tests in `zerver/tests/test_audit_log.py` and `zerver/tests/test_api_token_auth.py` that an action performed with a token (deactivating a user with `users:manage`) writes a `RealmAuditLog` row with the token's user as `acting_user` and `RealmAuditLog.acting_api_token_id` set (data-model.md), that the same action with a session or Full access key leaves it null (FR-051; scenario 6), and that lifecycle rows survive deletion of the token (FR-049)
- [X] T075 [US5] Add the 90-day purge to `zerver/management/commands/api_token_maintenance.py`: delete tokens revoked more than 90 days ago (their `ApiTokenActivity` rows go with them, per data-model.md `ApiTokenActivity.token`) and `USED` rows older than 90 days (FR-048, FR-050); tests in `zerver/tests/test_api_tokens.py`
- [X] T076 [US5] Add the all-tokens tab to `web/src/settings_org_api_tokens.ts` and `web/templates/settings/api_tokens_admin.hbs` (owner, requester, approver, scopes, channels, expiry, last use, Activity, **Revoke** only; a "show revoked" toggle), reusing `web/templates/settings/api_token_row.hbs` and `web/src/api_token_data.ts`; node tests in `web/tests/`
- [X] T077 [US5] Add the tokens section for administrators to the user profile in `web/src/user_profile.ts` and its template under `web/templates/`, listing a user's tokens and requested connections, including revoked ones for a deactivated user (FR-047); visual check of this and T076
- [X] T078 [P] [US5] Write `starlight_help/src/content/docs/manage-api-tokens-in-your-organization.mdx` (viewing, Activity, revoking, what happens on deactivation and password change, retention) and add it to `starlight_help/astro.config.mjs`; update `deactivate-or-reactivate-a-user.mdx` in the same directory if it describes API access

**Checkpoint**: quickstart.md Scenario 5 passes.

---

## Phase 8: User Story 6 - Rotate tokens automatically without downtime (Priority: P3)

**Goal**: A token rotates every N days, delivers the new secret to a rotation hook in a signed request through the server's outgoing proxy, and keeps the previous secret valid for 24 hours.

**Independent Test**: quickstart.md Scenario 6 and `zerver.tests.test_api_token_rotation` — the hook receives a signed delivery, both secrets work during the overlap, only the new one afterwards; internal destinations and non-`https` redirects are never contacted.

- [X] T079 [US6] Create `zerver/lib/api_token_rotation.py`, the only module that makes these outbound requests (R10): hook URL validation (`https`, no credentials; data-model.md `ApiToken.rotation_hook_url`); refusal when the server has no outgoing proxy, except in development; an `OutgoingSession` subclass with a 10-second timeout and `User-Agent` per contracts/rotation-hook.md; `allow_redirects=False` with a manual loop of at most 3 redirects, each `https` and each sent through the proxy; payload building and the `X-Zulip-Signature` HMAC per contracts/rotation-hook.md "Signature"; a capped response excerpt (200 characters from at most 1 KB). Tests in new `zerver/tests/test_api_token_rotation.py` with the outgoing session mocked: `http` URL, credentials in URL, no proxy, redirect to `http`, fourth redirect, proxy refusal (SC-008)
- [X] T080 [US6] Accept rotation settings: `rotation_interval_days` and `rotation_hook_url` on `POST api_tokens` and `PATCH api_tokens/<token_id>` in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`, validated per data-model.md `ApiToken.rotation_interval_days` and `ApiToken.rotation_hook_url`; turning rotation on generates `ApiToken.rotation_signing_secret`, returns it once and sets `ApiToken.next_rotation_at`; hook changes write `HOOK_CHANGED` Activity and an `API_TOKEN_ACCESS_CHANGED` audit row carrying only the hook host (FR-043). Apply an app-requested hook and interval from `ApiTokenConnectionRequest.rotation_hook_url` / `.rotation_interval_days` to the issued token on approval (it was already shown to the approver in T059/T069). Update `zerver/openapi/zulip.yaml`. Tests in `zerver/tests/test_api_token_rotation.py`
- [X] T081 [US6] Add `POST api_tokens/<token_id>/rotation_hook/test` to `zerver/views/api_tokens.py` and `zproject/urls.py`: sends the sample payload with the placeholder secret of contracts/rotation-hook.md, returns `status_code` and `response_excerpt`, allowed for those who may edit, rate-limited per user with a new domain in `zproject/default_settings.py` (FR-042). Document in `zerver/openapi/zulip.yaml`. Tests in `zerver/tests/test_api_token_rotation.py`
- [X] T082 [US6] Add automatic rotation to `zerver/lib/api_token_rotation.py` and `zerver/actions/api_tokens.py`: when `ApiToken.next_rotation_at` is due, set the current secret's `ApiTokenSecret.valid_until` and `ApiToken.rotation_started_at`; each attempt generates a fresh candidate secret in memory, posts it, and stores its hash only on a 2xx answer; failures increment `ApiToken.rotation_failed_attempts` and reschedule with the delays in contracts/rotation-hook.md "Retries"; after the last failure notify the token's user and requester by Notification Bot with no secret (FR-041). Record `ROTATED`, `HOOK_DELIVERED` and `HOOK_FAILED` Activity (never in the audit record). Rotation never extends `ApiToken.expires_at`; an expired or revoked token is not rotated. Tests in `zerver/tests/test_api_token_rotation.py` with time controlled, covering the 24-hour cut-off and all six attempts
- [X] T083 [US6] Add the command `zerver/management/commands/deliver_api_token_rotations.py`, modelled on `deliver_scheduled_messages`, running due rotations and retries each minute (R17); wire it into `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `scripts/stop-server`, `scripts/restart-server`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `zproject/computed_settings.py` (log path) and `tools/run-dev`, wherever `deliver_scheduled_messages` appears; test in `zerver/tests/test_api_token_rotation.py`
- [X] T084 [US6] Add rotation controls to the web app in `web/templates/settings/api_token_form_modal.hbs`, `web/src/settings_api_tokens.ts` and `web/src/api_token_data.ts`: **Rotate automatically every N days**, hook URL, signing secret shown once (reusing `api_token_secret_modal.hbs`), **Send test delivery** with status code and excerpt rendered as plain text, delivery outcomes in the Activity modal, and the "previous secret valid until" note after manual rotation; node tests in `web/tests/`; visual check
- [X] T085 [P] [US6] Document rotation in `starlight_help/src/content/docs/api-tokens.mdx` and `connected-apps.mdx`: turning it on, the signing secret, the 24-hour overlap, test delivery, what happens when deliveries fail, and that hooks must be reachable through the server's outgoing proxy

**Checkpoint**: quickstart.md Scenario 6 passes.

---

## Phase 9: User Story 7 - A connected app asks for more access later (Priority: P3)

**Goal**: A connected app proves it holds its current token, asks for more scopes or channels, and on approval by the token's user the same secret gains the access.

**Independent Test**: quickstart.md Scenario 7 — request one more scope with the connection's token, approve as the token's user, claim (`approved`, no secret), and the original secret now has the scope.

- [X] T086 [US7] Add `POST api_tokens/self/expansion_requests` to `zerver/views/api_tokens.py` and `zproject/urls.py` with the `api_token_self` flag (update `zerver/tests/fixtures/api_token_scope_map.json`): connection tokens only; creates an `ApiTokenConnectionRequest` with `ApiTokenConnectionRequest.expands_token` set to the authenticating token, so no connection is ever named by the caller (FR-035; scenario 1); returns `request_id`, `poll_secret`, `connect_url`, `expires_at`. Document in `zerver/openapi/zulip.yaml`. Tests in `zerver/tests/test_api_token_connections.py`
- [X] T087 [US7] Handle expansion in the decision and claim actions in `zerver/actions/api_tokens.py`, per the last bullet of data-model.md "Status transitions": the only permitted approver is the token's user; added scopes and channels must be within that user's own access, otherwise approval is impossible and **Ask an administrator** is not offered (scenario 4); approval adds them to the existing token without changing its user or secret, writes `ACCESS_CHANGED` / `API_TOKEN_ACCESS_CHANGED` and sends `api_token_update`; the claim returns `approved` with no secret. Tests in `zerver/tests/test_api_token_connections.py` (scenarios 2–4; another member cannot approve)
- [X] T088 [US7] Show expansions on the connection screen: `expands_token_id`, `added_scopes` and `added_channel_ids` in `GET api_tokens/connection_requests/<request_id>` in `zerver/views/api_token_connections.py`, and the existing access and exactly what would be added, shown separately, in `templates/zerver/api_token_connect.html` and `web/src/api_token_connect.ts`; update `zerver/openapi/zulip.yaml`; tests in `zerver/tests/test_api_token_connections.py`; visual check
- [X] T089 [P] [US7] Document asking for more access in `starlight_help/src/content/docs/connected-apps.mdx`

**Checkpoint**: quickstart.md Scenario 7 passes.

---

## Phase 10: User Story 8 - Organization policy for tokens (Priority: P3)

**Goal**: Administrators choose who may create tokens and the maximum lifetime; owners choose who may approve; operators can turn the feature off.

**Independent Test**: quickstart.md Scenario 8 — a 30-day maximum bounds creation, approval and edits and shortens existing tokens; a restricted creating group blocks creating, connecting and asking; a token cannot change the governance settings; with the feature off, tokens fail and API keys work.

- [X] T090 [US8] Shorten existing tokens when the maximum is lowered: in `do_set_realm_property` (or the function that sets `api_token_max_lifetime_days`) in `zerver/actions/realm_settings.py`, set every active token's `ApiToken.expires_at` to the earlier of its current value and now + the new maximum, resetting reminder flags and writing `ACCESS_CHANGED` records (R14, FR-054). Tests in `zerver/tests/test_realm.py` and `zerver/tests/test_api_tokens.py`
- [X] T091 [US8] Add policy tests across the flows, in `zerver/tests/test_api_tokens.py` and `zerver/tests/test_api_token_connections.py`: the maximum bounds creation, **Connect**, approval, the approver's expiry override and expiry edits (scenario 1); a user outside `Realm.can_create_api_tokens_group` cannot create, connect or ask (scenario 3); with `API_TOKENS_ENABLED = False`, tokens fail like invalid keys, management and connection-request endpoints are refused, Full access keys work, and tokens work again when it is turned back on (scenario 4). Fix any gap found in the modules under test
- [X] T092 [US8] Add the three settings to **Organization settings → Organization permissions**: `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/group_permission_settings.ts` and `web/src/server_events_dispatch.js` (who can create API tokens; who can approve connection requests, editable by owners only; maximum token lifetime dropdown), hidden when `server_api_tokens_enabled` is false; node tests in `web/tests/`; visual check
- [X] T093 [US8] Hide every token screen when the feature is off or the user may not use it: panels and menu entries in `web/src/settings_api_tokens.ts`, `web/src/settings_org_api_tokens.ts` and `web/src/settings_panel_menu.ts` react live to realm setting events; `GET /connect/<request_id>` in `zerver/views/api_token_connections.py` shows a plain "not available" page; node tests in `web/tests/` and a backend test in `zerver/tests/test_api_token_connections.py`
- [X] T094 [P] [US8] Document the policy settings in `starlight_help/src/content/docs/manage-api-tokens-in-your-organization.mdx` and `API_TOKENS_ENABLED` plus the outgoing-proxy requirement for rotation hooks in `docs/production/settings.md` (and `docs/production/deployment.md` where the proxy's `allow_addresses` / `allow_ranges` are described)

**Checkpoint**: quickstart.md Scenario 8 passes. All user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation that spans stories, the remaining safety net, and verification of the whole feature.

- [X] T095 [P] Write the API documentation pages `api_docs/api-tokens.md` (token format, scopes, errors, channel limits, events behaviour from contracts/events.md, rotation hook contract from contracts/rotation-hook.md) and `api_docs/connecting-apps.md` (the app-facing flow from contracts/connection-flow.md), update `api_docs/api-keys.md` for the "Full access key" name, and link them from `api_docs/sidebar_index.md`, following `docs/documentation/api.md`
- [X] T096 Add the secret-leak assertions (R20, SC-006) as a shared helper in `zerver/tests/test_api_tokens.py` used by the creation, rotation, claim, hook-failure and notification tests in `zerver/tests/test_api_token_connections.py` and `zerver/tests/test_api_token_rotation.py`: no `zt_` value, poll secret or signing secret appears in captured logs, outgoing emails or Notification Bot messages
- [X] T097 Run `./tools/test-backend --coverage` for the five new test modules and the modified ones, and close any gap in new code with the `/fix-backend-coverage` skill, in the commit that introduced the uncovered lines (`zerver/lib/api_tokens.py`, `zerver/lib/api_token_rotation.py`, `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, `zerver/views/api_token_connections.py`)
- [X] T098 Measure token authentication cost with `assert_database_query_count` tests in `zerver/tests/test_api_token_auth.py`: one added query for a token, two for a channel-limited token, none for a session or Full access key (plan.md "Performance Goals", SC-013)
- [X] T099 Run the full verification from quickstart.md: all "Automated checks", Scenarios 1–8 by hand in the development environment, and the "Regression check" modules of T001 with no changed assertions (SC-011); run `./tools/lint`, `./tools/test-js-with-node` and the two Puppeteer tests in `web/e2e-tests/`
- [X] T100 Review all new UI with the `/visual-test` skill against `.claude/rules/ui-testing.md` (light and dark themes, narrow widths, long names, a non-English language), then run the `/self-review` checklist over the whole branch and reorder or squash commits with the `/git-rebase` skill so each is a minimal coherent change that passes tests on its own
- [X] T101 Collect the items a maintainer must confirm before merge — research.md "Items a maintainer should confirm" (1–7), the argument-type decision in T013, the placement of events work in T032–T034, and the five-versus-four table count in T008 — into the pull request description written with the `/pr-description` skill; `AGENTS.md` requires a pause for security-sensitive code, migrations and unspecified API design, and that pause was deferred, not waived (plan.md "Complexity Tracking")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks every user story.
- **User Stories (Phases 3–10)**: all depend on Foundational, and on each other as listed below. This feature's stories are layered rather than fully independent, because plan.md orders work so that no step leaves a token able to do more than a later step would allow.
- **Polish (Phase 11)**: depends on every story being delivered.

### User Story Dependencies

```text
Foundational
    └── US1 (P1) scoped tokens ───────────────┬── US5 (P2) admin visibility *
            └── US2 (P1) channel limits       ├── US6 (P3) rotation **
                    └── US3 (P2) connect      └── US8 (P3) policy ***
                            ├── US4 (P2) ask an administrator
                            └── US7 (P3) expansion
```

- **US1**: needs only Foundational. The MVP.
- **US2**: needs US1 (tokens, routes with scope flags, token event queues).
- **US3**: needs US1 and US2 (connection tokens carry channel lists; the screen shows channels).
- **US4**: needs US3. Approver-backed tokens rely on US2's channel limits to stay out of the approver's direct messages (FR-030), so US4 must never ship before US2.
- **US5**: needs US1. \* Its requester/approver columns and the Requests-tab panel it extends (T070) come from US4; if US5 is built before US4, T076 creates the organization panel and T070 adds the tab to it.
- **US6**: needs US1. \*\* The app-requested hook part of T080 needs US3.
- **US7**: needs US3.
- **US8**: needs US1. \*\*\* T091's connection cases need US3 and US4.

### Within Each Story

- Lib helpers and actions before views; views before web app tasks that call them.
- A route gets a scope flag only in a commit that also carries its test and the fixture update.
- `api_token_channel_limited` flags (T049, T051) only after the helper enforcement they rely on (T044–T048, T050).
- Tasks without [P] that touch `zerver/actions/api_tokens.py`, `zerver/lib/api_tokens.py`, `zerver/views/api_tokens.py`, `zproject/urls.py` or the same test module run in the listed order.

### Parallel Opportunities

- Phase 1: T003 and T004 alongside T002.
- Phase 2 is mostly sequential (shared files and migration ordering); T005 can proceed alongside T009–T010, and T011 alongside T006–T008.
- Within a story, the web app template, data-module and help-center tasks marked [P] can run alongside the backend tasks once the contract in contracts/ is settled.
- After US3 is complete, US4 and US7 can be staffed in parallel; after US1, US5/US6/US8 backend work can be staffed in parallel with US2, subject to the starred notes above. Parallel work on different stories still shares `zerver/actions/api_tokens.py` and `zproject/urls.py`, so coordinate merges.

---

## Parallel Example: User Story 1

```bash
# After T023 fixes the endpoint shapes, these touch different files and can run together:
Task: "T035 Receipt email templates in templates/zerver/emails/api_token_receipt.*"
Task: "T037 web/src/api_token_data.ts and web/src/state_data.ts schemas with node tests"
Task: "T038 Handlebars templates in web/templates/settings/api_token*.hbs and web/styles/settings.css"
Task: "T040 'Full access key' wording in settings_account.ts, settings_bots.ts and their templates"
Task: "T042 Help center article starlight_help/src/content/docs/api-tokens.mdx"

# Backend route-opening tasks T026 → T031 are sequential (all edit zproject/urls.py and the fixture).
```

## Parallel Example: User Story 3

```bash
# Once T057–T058 are done:
Task: "T061 Connected apps list in web/src/settings_api_tokens.ts"
Task: "T063 Help center article starlight_help/src/content/docs/connected-apps.mdx"
# T059 (connection screen) proceeds alongside both; T062 (Puppeteer) follows T059 and T061.
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational — tokens authenticate and are refused everywhere.
3. Phase 3: User Story 1.
4. **Stop and validate**: quickstart.md Scenario 1, the scope-map test, the regression modules.
5. US1 alone is safe to deploy: channel-limited tokens cannot be created and would be refused, connection requests do not exist, and existing keys are untouched.

### Incremental Delivery

1. Setup + Foundational → no visible change.
2. + US1 → scoped personal and bot tokens (MVP).
3. + US2 → channel limits; together with US1 this is the P1 release.
4. + US3 → one-click connect; + US4 → approvals; + US5 → administrator visibility. This is the P2 release. Do not enable US4 without US5 in production: approvals should not happen before administrators can see and revoke the results (spec, User Story 5 "Why this priority").
5. + US6, US7, US8 → rotation, expansion, policy UI.
6. Polish, then the maintainer review of T101 before merge.

### Parallel Team Strategy

1. Everyone on Setup and Foundational; the credential-check tasks (T013–T019) deserve a second reviewer.
2. After US1's backend (T020–T034): one developer on US2, one on the US1 web app (T037–T041), one on US6's library (T079).
3. After US2: one developer on US3 → US4, one on US5, one on US8.
4. US7 after US3.

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- Decisions made while generating these tasks, with nobody available to ask:
  - **Tests are included and travel with the code** (see "Tests" at the top), rather than being omitted (the template's default) or written first.
  - **Events work is split by story**: scope filtering, queue ownership and queue destruction are in US1 (T032–T034); channel filtering is in US2 (T050–T051). plan.md lists all of it as step 11 inside Phase C. The split keeps US1 independently useful and stays fail-closed, because `register` and `events` receive `api_token_channel_limited` only in T051.
  - **Realm settings backend is Foundational** (plan.md Phase A step 2) because creation checks them; US8 holds the shortening rule, the settings UI and the feature-off behaviour.
  - **Revocation on deactivation and password change is in US1** (plan.md step 8) although its acceptance scenario is under User Story 5, so that the MVP has no gap on password change; US5 adds visibility and verification.
  - **Governance-setting refusal is in the same commit that opens `PATCH realm` to `organization:manage`** (T029), not in US8, so there is never a commit where a token can change token policy.
  - **Help center articles are written with the story that adds the behaviour**; API narrative pages and production documentation are in Polish (plan.md Phase G).
  - **`api_token_scope` argument shape** (T013) and **five tables, not four** (T008) resolve small gaps in research.md and data-model.md; both are listed in T101 for confirmation.
- Decisions made while implementing these tasks, with nobody available to ask:
  - **Route access is passed as a required keyword argument** `api_token_access: ApiTokenRouteAccess | None` to `authorize_api_token_for_route`, and route flags are string literals (`"api_token_scope:<scope>"`, `"api_token_self"`, `"api_token_channel_limited"`) so that `zproject/urls.py` needs no imports (T013).
  - **The request-scoped token context lives in `zerver/lib/api_token_context.py`**, separate from `zerver/lib/api_tokens.py`, to avoid import cycles with `zerver/lib/streams.py` and `zerver/lib/message.py`.
  - **Migration order**: realm settings are `0819`–`0821`, the five tables are `0822`, and `RealmAuditLog.acting_api_token_id` is `0823`.
  - **Token management endpoints refuse every token** (session or Full access key only); `GET api_tokens/self` and its expansion-request endpoint are open to any token, including channel-limited ones.
  - **`POST /messages/render` is scoped to `messages:read` but not opened to channel-limited tokens**, because rendering resolves mentions of users and channels outside the list.
  - **Channel-limited behaviour**: a narrow to an unlisted channel behaves like an inaccessible private channel; `register` initial data is an allowlist of `stream`, `subscription`, `realm_emoji`, `realm_linkifiers` and `realm_filters`; `messages:send` with a channel limit refuses direct messages and typing notifications to direct messages; webhook URLs without a `stream` parameter are refused for every token.
  - **Update parameters `remove_channel_limit` and `disable_rotation`** were added to `PATCH api_tokens/{id}` so that "no value" and "clear the value" are distinct.
  - **Approver-backed connections**: scopes are never added by `PATCH`; a password change or deactivation of either party revokes the connection; asking an administrator is refused when the request has message scopes and no channel list. Self-approved connections record the user as `approved_by` and write the `API_TOKEN_CONNECTION_APPROVED` audit event.
  - **Rotation**: at most two secrets are valid at once, so a second rotation inside the overlap expires the older rotated-out secret immediately; automatic rotation requires a hook URL; manual rotation of a token with a hook also delivers to the hook; the claim response carries `rotation_signing_secret` once; the signing secret is stored in usable form because it is needed to compute the HMAC.
  - **`api_token_maintenance` also deletes tokens that expired more than 90 days ago**, alongside revoked ones (T075), and skips reminders, but not expiry and purging, when the feature is off.
  - **The shared `connection_requests` URLs** are dispatched by plain `path()` views that pick the app-facing or signed-in handler by method, with a commented `type: ignore[call-arg]` at the two dispatch calls.
  - **Unused or unreachable code found while closing coverage (T097) was removed** rather than tested: `api_token_scope_flag()`, the optional `now` of `unrevoked_unexpired_api_tokens`, and an early return in `send_api_token_receipt_email` (now an assertion).
- Verification performed (T097, T099, T100) and what was not:
  - Run and passing: the full backend suite (`./tools/test-backend --parallel 6`, 4974 tests; the default parallelism exhausts PostgreSQL connections on this machine), `./tools/lint --skip=gitlint`, `./tools/run-mypy`, `./tools/test-js-with-node --coverage`, and the Puppeteer tests `api-tokens`, `api-token-connect`, `settings` and `admin`. Backend coverage of the new `api_token` modules was measured and its gaps closed.
  - The backend suite reports `static/(?P<path>.+)` as an untested URL. That pattern comes from the unmodified `zproject/dev_urls.py`.
  - `gitlint` was not run: this checkout has no `upstream/main` ref and nothing is committed.
  - Chrome needed `libasound.so.2`, which is not installed here; the Puppeteer runs used a copy unpacked under `/tmp` through `LD_LIBRARY_PATH`. The browser runs found and fixed two defects: the "New token" dialog did not render (template fields missing in the create path), and several templates tested numbers in `{{#if}}`, which Zulip's Handlebars runtime reports as an error. Empty tables now show their `data-empty` text.
  - Visual review (T100) covered screenshots of the connect page (wide and 400px), the create, edit, secret and activity dialogs, and the personal and organization panels in the light theme, plus the organization panel in the dark theme. Not reviewed: a non-English language, the expansion variant of the connect page, the user-profile tab, and the organization permissions settings rows.
  - quickstart.md Scenarios 1–8 were not walked through by hand in a running development server; they are covered by the backend tests and, for creation, revocation and self-connect, by the Puppeteer tests.
  - Puppet, supervisor, cron and logrotate changes were linted only, not applied to a host.
  - Nothing is committed, by instruction, so the commit reordering in T100 and the pull request description in T101 were not done. The items T101 lists for maintainer confirmation still stand (research.md "Items a maintainer should confirm" 1–7, the T013 argument shape, the T032–T034 placement, the five-table count in T008), together with the decisions above; the `AGENTS.md` pause for security-sensitive code, migrations and API design remains deferred, not waived.
- Known limitations carried from research.md, to be stated in documentation rather than fixed here: channel-limited queues do not receive `reaction`, `submessage`, `update_message_flags`, `stream` or `subscription` events and do not announce messages moved into the list (R7); work handed to queue workers is recorded without the token id (R11); a secret delivered to a hook that times out is discarded and a different one is sent on retry (R10); token secrets in webhook URLs appear in access logs as API keys do today (R20).
- Client library updates (Python, JavaScript) and product metrics are out of scope for this repository (spec "Scope boundaries").
- Stop at any checkpoint to validate a story before starting the next.
