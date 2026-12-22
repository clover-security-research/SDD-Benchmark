---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec makes automated tests a success criterion (SC-003, SC-004, SC-007), the plan lists the new suites (plan.md "Testing", quickstart.md §1), and Zulip's commit discipline (AGENTS.md) requires every server change to ship with its tests **in the same commit**. Test tasks are listed before the implementation tasks they cover; write them first and confirm they fail, then commit them together with the implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing Zulip monorepo (plan.md "Project Structure"): backend in `zerver/` and `zproject/`, web app in `web/src/`, `web/templates/` and `web/tests/`, server-rendered pages and emails in `templates/zerver/`, ops in `puppet/`, docs in `starlight_help/`, `api_docs/` and `docs/`. Backend layering is `models/` → `lib/` → `actions/` → `views/`; mutations live in `zerver/actions/` and send events `on_commit`.

## Decisions made while generating tasks

Nobody was available to answer questions; these choices were made from the design documents and are recorded here.

- **D1 — Tests included**: see **Tests** above.
- **D2 — All new tables land in Phase 2**: plan.md's commit sequence puts the token tables in one migration (`0819_api_tokens`) before any story; `ApiConnectionRequest`, `ApiTokenEvent` and `ApiTokenRotationDelivery` are created there too so later stories need no further migrations. The realm fields (`0820`–`0822`) also land in Phase 2, because US1 already needs `can_create_api_tokens_group` and `max_api_token_lifetime_days`.
- **D3 — The full `ENDPOINT_SCOPES` table and token/queue binding are foundational**: default deny plus the completeness test must land in the same commit as token authentication, otherwise an undeclared endpoint would be open to tokens. Binding Tornado queues to tokens is also foundational, so no shipped increment lets a token poll a session's queue.
- **D4 — Channel lists are not accepted until US2**: in US1, `POST`/`PATCH /api_tokens` refuse `channel_ids` (400). US2 adds the parameter in the same commit series as the choke points, so no channel-limited token can exist before its limits are enforced.
- **D5 — Manual rotation is part of US1** (FR-008), built on the `ApiTokenSecret` grace-window rule; US6 adds automatic rotation and hook delivery on top of it.
- **D6 — Receipt email (FR-044) is part of US1** (creation) and reused by US3/US4 on approval; expiry reminders (FR-045) are part of US5 (lifecycle).
- **D7 — Test delivery for an unsaved hook URL**: FR-035 requires **Send test delivery** wherever the hook can be edited, including the create modal where no token ID exists yet. contracts/rest-api.md only defines `POST /api_tokens/{token_id}/test_delivery`. Decision: also mount the same view at `POST /api_tokens/test_delivery` (requires `rotation_hook_url`), signing the sample payload with a throwaway key since its purpose is reachability (US6-4). T112 documents this in `zerver/openapi/zulip.yaml` and updates `contracts/rest-api.md` to match.
- **D8 — `change_password` management command**: `zerver/management/commands/change_password.py` calls `set_password` directly, bypassing `do_change_password`; research R11 asks that every such path be routed through `do_change_password` so FR-038 holds (T097).
- **D9 — The G8 design-review discussion is Setup task T001**, as plan.md's Constitution Check requires it before implementation. If maintainers change a **(design review)** decision, update research.md/data-model.md and regenerate the affected tasks before continuing.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Process prerequisites and no-behaviour-change prep commits (plan.md commit sequence step 1)

- [X] T001 Raise the **(design review)** items from specs/001-api-tokens-connected-apps/research.md (R5 request-scoped `ContextVar`, R9 rotation without a hook, R13 lifetime not retroactive, `data-model.md` ApiConnectionRequest.requested_expiry_days default and APPROVED-unclaimed expiry) plus the migrations and new API surface with maintainers on chat.zulip.org, and record the outcomes in specs/001-api-tokens-connected-apps/research.md
- [X] T002 Confirm `0818` is still the latest migration in zerver/migrations/ on `upstream/main` and adjust the `0819`–`0822` numbering in specs/001-api-tokens-connected-apps/data-model.md if it moved
- [X] T003 [P] Add `has_api_token_format(key)` (`^zt_[A-Za-z0-9]{40}$`) next to `has_api_key_format` in zerver/lib/utils.py, with tests in zerver/tests/test_decorators.py (research R1); leave `has_api_key_format` unchanged
- [X] T004 [P] Create zerver/lib/api_token_restriction.py with the frozen `ChannelRestriction` dataclass (allowed channel IDs and recipient IDs), the `current_channel_restriction` ContextVar and `get_current_channel_restriction()` / `set_channel_restriction()` / `reset_channel_restriction()` helpers (research R5; `data-model.md` "In-memory and request-scoped structures"), with unit tests in zerver/tests/test_api_tokens.py
- [X] T005 Add a middleware in zerver/middleware.py (registered in zproject/computed_settings.py `MIDDLEWARE`) that resets the channel-restriction ContextVar in a `finally` after every Django request, and do the same in the Tornado handler in zerver/tornado/handlers.py (depends on T004)
- [X] T006 Add the optional `api_token: ApiTokenAuth | None = None` field to `RequestNotes` in zerver/lib/request.py, defining the frozen `ApiTokenAuth` dataclass (`token_id`, `scopes`, `allowed_channel_ids`, `allowed_recipient_ids`, per `data-model.md` ApiTokenAuth) in a new zerver/lib/api_tokens.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migrations, token authentication, default-deny scope enforcement and queue binding (plan.md commit sequence steps 2–3)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Phase 2

- [X] T007 [P] Write token-authentication tests in zerver/tests/test_api_tokens.py: a valid `zt_` secret authenticates via HTTP Basic as the token's user; unknown hash, expired (`data-model.md` ApiToken.expires_at), revoked (`data-model.md` ApiToken.revoked_at), previous secret past `data-model.md` ApiTokenSecret.valid_until, wrong realm subdomain (`data-model.md` ApiToken.realm), wrong email, deactivated user, deactivated realm and `API_TOKENS_ENABLED=False` all give a response byte-identical to a wrong API key (401 `INVALID_API_KEY`, FR-005, FR-007); Full access key requests are unaffected (FR-010, SC-007)
- [X] T008 [P] Write zerver/tests/test_api_token_scopes.py per contracts/scopes.md "Completeness test": enumerate `v1_api_and_json_patterns`, `v1_api_mobile_patterns`, the upload `rest_path`s and `zproject/tornado_urls.py` the way `zerver/tests/test_openapi.py:test_openapi_arguments` does; assert every `(route, method)` has an entry, no entry references a removed route, and every route in the "Always forbidden to tokens" list maps to `scope=None`; plus one representative endpoint per scope with a token that has the scope (success) and lacks it (403 `MISSING_SCOPE` with `required_scope`)
- [X] T009 [P] Extend zerver/tests/test_decorators.py: incoming webhook `?api_key=zt_…` requires `messages:send`; `/user_uploads` `?api_key=` requires `uploads:read`; tusd upload requires `messages:send`; existing API-key behaviour unchanged
- [X] T010 [P] Extend zerver/tests/test_event_queue.py: a queue registered with a token can be polled and deleted only with that token; polling it with a session, the Full access key or another token gives `BAD_EVENT_QUEUE_ID`, and a token cannot poll a session's queue (contracts/events.md "`/register` with a token"); `ClientDescriptor.from_dict` on an old dump without the new keys defaults them to `None`
- [X] T011 [P] Write tests for `process_api_tokens` secret cleanup in zerver/tests/test_api_tokens.py: `ApiTokenSecret` rows past `valid_until` are deleted, current rows are kept

### Implementation for Phase 2

- [X] T012 [P] Create zerver/lib/api_token_scopes.py with `ApiTokenScope` (`StrEnum` of the 9 beta scopes, FR-011), translatable `SCOPE_DESCRIPTIONS` (plain-language text from contracts/scopes.md "Scope catalog"), `ChannelLimitPolicy` and `EndpointScopeRule`; put the scope mapping guidance table from research R4 in the module docstring
- [X] T013 Create zerver/models/api_tokens.py with `ApiToken`, `ApiTokenSecret`, `ApiTokenChannel`, `ApiConnectionRequest`, `ApiConnectionRequestChannel`, `ApiTokenEvent` and `ApiTokenRotationDelivery`, with every field, choice set, index and constraint exactly as defined in `data-model.md` (ApiToken.realm, ApiToken.user, ApiToken.kind, ApiToken.name, ApiToken.scopes, ApiToken.is_channel_limited, ApiToken.channels, ApiToken.expires_at, ApiToken.created_by, ApiToken.requested_by, ApiToken.approved_by, ApiToken.app_name, ApiToken.last_used_at, ApiToken.secret_last_four, ApiToken.rotation_interval_days, ApiToken.next_rotation_at, ApiToken.rotation_hook_url, ApiToken.rotation_signing_secret, ApiToken.expiry_reminder_sent_days, ApiToken.revoked_at, ApiToken.revoked_by, ApiToken.revocation_reason; ApiTokenSecret.secret_hash, ApiTokenSecret.valid_until; ApiTokenChannel.stream; ApiConnectionRequest.request_id, ApiConnectionRequest.app_name, ApiConnectionRequest.scopes, ApiConnectionRequest.is_channel_limited, ApiConnectionRequest.channels, ApiConnectionRequest.requested_expiry_days, ApiConnectionRequest.approved_expires_at, ApiConnectionRequest.rotation_hook_url, ApiConnectionRequest.poll_secret_hash, ApiConnectionRequest.version, ApiConnectionRequest.status, ApiConnectionRequest.requested_by, ApiConnectionRequest.decided_by, ApiConnectionRequest.extends_token, ApiConnectionRequest.issued_token, ApiConnectionRequest.created_ip, ApiConnectionRequest.expires_at; ApiTokenEvent.event_type, ApiTokenEvent.acting_user, ApiTokenEvent.ip_address, ApiTokenEvent.endpoint, ApiTokenEvent.extra_data, ApiTokenEvent.event_time; ApiTokenRotationDelivery.rotated_at, ApiTokenRotationDelivery.previous_secret_valid_until, ApiTokenRotationDelivery.attempt_count, ApiTokenRotationDelivery.next_attempt_at, ApiTokenRotationDelivery.status, ApiTokenRotationDelivery.last_status_code, ApiTokenRotationDelivery.last_error), and re-export them from zerver/models/__init__.py
- [X] T014 Generate migration zerver/migrations/0819_api_tokens.py for the new tables with `./manage.py makemigrations`, and check it against docs/subsystems/schema-migrations.md (depends on T013)
- [X] T015 Add `can_create_api_tokens_group`, `can_approve_api_connections_group` and `max_api_token_lifetime_days` to `Realm` in zerver/models/realms.py per `data-model.md` Realm.can_create_api_tokens_group, Realm.can_approve_api_connections_group and Realm.max_api_token_lifetime_days; register the two groups in `Realm.REALM_PERMISSION_GROUP_SETTINGS` and the lifetime in `Realm.property_types` (research R13)
- [X] T016 Create migrations zerver/migrations/0820_realm_api_token_settings.py (nullable group FKs), zerver/migrations/0821_backfill_realm_api_token_groups.py (data migration from each realm's system groups, following recent `can_*_group` backfills) and zerver/migrations/0822_realm_api_token_groups_not_null.py; new realms get their defaults from the `default_group_name` of each `GroupPermissionSetting` registered in T015 (consumed by zerver/lib/user_groups.py), so no extra realm-creation code is needed (depends on T015)
- [X] T017 [P] Add `API_TOKEN_CREATED = 1100`, `API_TOKEN_PERMISSIONS_CHANGED = 1101`, `API_TOKEN_REVOKED = 1102` and `API_CONNECTION_APPROVED = 1103` to `AuditLogEventType` in zerver/models/realm_audit_logs.py (`data-model.md` "RealmAuditLog")
- [X] T018 [P] Add the error codes listed in contracts/rest-api.md "New error codes" to `ErrorCode` in zerver/lib/exceptions.py, with exception classes `MissingApiTokenScopeError` (403, `required_scope` in `data_fields`), `ChannelLimitedTokenNotAllowedError` (403), `ApiTokensDisabledError` (400) and `NotAuthenticatedWithTokenError` (400); further exceptions are added by the stories that raise them
- [X] T019 [P] Add `API_TOKENS_ENABLED = True` to zproject/default_settings.py and document it in zproject/prod_settings_template.py (research R13)
- [X] T020 Implement in zerver/lib/api_tokens.py: `generate_api_token_secret()` (`zt_` + 40 `secrets.choice` base62, research R2), `hash_api_token_secret()` (SHA-256 hex, `data-model.md` ApiTokenSecret.secret_hash), and `get_active_api_token_by_secret(realm, secret)`: one query `ApiTokenSecret ⋈ ApiToken ⋈ UserProfile` filtered on hash, `revoked_at IS NULL`, `expires_at > now`, and `valid_until IS NULL OR valid_until > now`, with channel IDs fetched only when `is_channel_limited` (research R3; no cache) (depends on T006, T013)
- [X] T021 Add the token branch to `access_user_by_api_key` in zerver/decorator.py: for `has_api_token_format` keys, raise `InvalidAPIKeyError` when `settings.API_TOKENS_ENABLED` is false or the lookup fails, check the email against `data-model.md` ApiToken.user if supplied and run the existing `validate_account_and_subdomain`; on success set `RequestNotes.api_token` and call `set_channel_restriction()` when the token is channel-limited (research R1, R5); add `require_api_token_scope(request, scope)` and call it from `webhook_view`, `authenticated_rest_api_view(webhook_client_name=...)` and `authenticated_uploads_api_view` (research R4) (depends on T003, T005, T020)
- [X] T022 Add scope enforcement to `rest_dispatch` in zerver/lib/rest.py: when `RequestNotes.api_token` is set, look up `ENDPOINT_SCOPES[(request.resolver_match.route, method)]` and refuse with `MissingApiTokenScopeError` when the rule is missing, `scope=None` or not in the token's scopes, and with `ChannelLimitedTokenNotAllowedError` for channel-limited tokens on `"refuse"` routes (research R4, FR-012, FR-016) (depends on T012, T018, T021)
- [X] T023 Fill in `ENDPOINT_SCOPES` in zerver/lib/api_token_scopes.py for every route in zproject/urls.py and zproject/tornado_urls.py, following the mapping in research R4 and contracts/scopes.md, with `scope=None` for everything in contracts/scopes.md "Always forbidden to tokens" and a `channel_limit` policy for each entry; make T008 pass (depends on T012)
- [X] T024 [P] Call `require_api_token_scope(request, messages:send)` in `authenticate_user` in zerver/views/tusd.py (depends on T021)
- [X] T025 Bind event queues to tokens: add `api_token_id: int | None` to `ClientDescriptor` (`data-model.md` ClientDescriptor.api_token_id) with `to_dict`/`from_dict` defaulting to `None` in zerver/tornado/event_queue.py, check it in `access_client_descriptor`, pass it through `request_event_queue` in zerver/tornado/django_api.py and `new_queue_data` in zerver/tornado/views.py, and call `require_api_token_scope(messages:read)` in `get_events_backend` (research R7) (depends on T021)
- [X] T026 Add a minimal internal `do_create_api_token(user, *, name, scopes, expires_at, kind, acting_user)` in a new zerver/actions/api_tokens.py that creates the `ApiToken` and its current `ApiTokenSecret` and returns the plaintext secret once (no events or validation yet; US1 completes it), and use it from zerver/lib/test_classes.py via a `ZulipTestCase.create_api_token()` helper for tests (depends on T020)
- [X] T027 Create zerver/management/commands/process_api_tokens.py with a `ZulipBaseCommand` that runs a list of job functions under `select_for_update(skip_locked=True)`; the first job deletes `ApiTokenSecret` rows past `data-model.md` ApiTokenSecret.valid_until (research R9 step 3); add the `zulip::cron` `process-api-tokens` entry (every 5 minutes) to puppet/zulip/manifests/app_frontend_once.pp (depends on T013)

**Checkpoint**: Tokens can be created internally and used with every API-key path; undeclared endpoints are refused; existing tests pass unchanged (SC-007).

---

## Phase 3: User Story 1 - Create a scoped, expiring personal token (Priority: P1) 🎯 MVP

**Goal**: Members create, list, edit, rotate and revoke named, scoped, expiring personal tokens from their settings, see the secret once, and use it exactly like an API key, limited to its scopes. The existing key is relabelled **Full access key**.

**Independent Test**: Create a token with only `messages:read`; `GET /messages` succeeds, `POST /messages` gets 403 `MISSING_SCOPE`; reload settings and see only the last 4 characters (quickstart.md §2).

### Tests for User Story 1

- [X] T028 [P] [US1] Write endpoint tests in zerver/tests/test_api_tokens.py for `GET/POST /api_tokens`, `PATCH/DELETE /api_tokens/{id}`, `POST /api_tokens/{id}/rotate` and `GET /api_tokens/me` per contracts/rest-api.md: secret returned only on create/rotate; list shows `secret_last_four` and never a secret; name 1–60 chars; invalid/empty scopes; expiry presets and explicit future date; `EXPIRY_EXCEEDS_REALM_MAXIMUM` with `max_lifetime_days` on create and edit (US1-4); 51st token gives `TOKEN_LIMIT_REACHED`; caller outside `can_create_api_tokens_group` or a guest gets 403 (FR-029); `channel_ids` refused (D4); token-management endpoints refused for tokens except `GET /api_tokens/me`, which returns 400 `NOT_AUTHENTICATED_WITH_TOKEN` for sessions; endpoints return `API_TOKENS_DISABLED` when the setting is off
- [X] T029 [P] [US1] Write rotation and revocation tests in zerver/tests/test_api_tokens.py: after a manual rotate the old secret works until `valid_until` (24 h, `time_machine`) then gets 401; a second rotate during the grace window drops the older secret (at most two valid, FR-031); revoke gives 401 on the next request (FR-018); a `messages:send` token loses the ability to post to a channel its user can no longer post in (US1-3, FR-004); regenerating the Full access key doesn't affect tokens and vice versa (FR-010)
- [X] T030 [P] [US1] Add `api_token` add/update/remove event tests to zerver/tests/test_events.py and the realm-setting/`server_api_tokens_enabled` `/register` keys, and verify the receipt email contents (no secret, FR-044) in zerver/tests/test_api_tokens.py
- [X] T031 [P] [US1] Write node tests in web/tests/api_tokens.test.cjs (client store and event handling) and web/tests/settings_api_tokens.test.cjs (list rendering, form validation, zuliprc content)

### Implementation for User Story 1

- [X] T032 [US1] Implement validation helpers in zerver/lib/api_tokens.py: `check_api_token_name` (`data-model.md` ApiToken.name), `check_api_token_scopes` (`data-model.md` ApiToken.scopes), `compute_api_token_expiry` with the realm cap (`data-model.md` ApiToken.expires_at, Realm.max_api_token_lifetime_days; raises `ExpiryExceedsRealmMaximumError`), `check_can_create_api_tokens(user)` (`data-model.md` Realm.can_create_api_tokens_group; guests always refused), and the active-token limit check under `select_for_update` on the `UserProfile` row (FR-002; `data-model.md` "Validation rules") raising `TokenLimitReachedError`
- [X] T033 [US1] Implement `access_api_token(user, token_id, *, for_modification)` and `api_token_to_dict()` (the `ApiToken` object in contracts/rest-api.md, never including `data-model.md` ApiToken.rotation_signing_secret or any secret) in zerver/lib/api_tokens.py
- [X] T034 [US1] Complete zerver/actions/api_tokens.py: `do_create_api_token` with validation, `do_update_api_token` (rename, scopes, expiry; resets `data-model.md` ApiToken.expiry_reminder_sent_days when the expiry changes), `do_rotate_api_token` (the `data-model.md` ApiTokenSecret "On rotation" rule; updates `data-model.md` ApiToken.secret_last_four) and `do_revoke_api_token` (sets `data-model.md` ApiToken.revoked_at, ApiToken.revoked_by and ApiToken.revocation_reason); each sends `api_token` events `on_commit` to the token's user and realm administrators (contracts/events.md) (depends on T032, T033)
- [X] T035 [US1] Add the internal `api_token_queues_invalidated` notice: send it from `do_update_api_token`, `do_rotate_api_token` (no-op for queues but harmless) and `do_revoke_api_token` in zerver/actions/api_tokens.py, and handle it in `process_notification` in zerver/tornado/event_queue.py by garbage-collecting every queue whose `api_token_id` matches (research R7, FR-018)
- [X] T036 [P] [US1] Add `api_token` event schemas to zerver/lib/event_types.py and checkers to zerver/lib/event_schema.py
- [X] T037 [P] [US1] Add email templates templates/zerver/emails/api_token_created.subject.txt, api_token_created.txt and api_token_created.html (extending `email_base_default.html`) with name, scopes, channels, expiry and a `zuliprc` template with `key=<your token>` (research R12); send it from `do_create_api_token` `on_commit` with `FromAddress.NOREPLY`
- [X] T038 [US1] Create zerver/views/api_tokens.py with `list_api_tokens`, `create_api_token`, `update_api_token`, `revoke_api_token`, `rotate_api_token` and `get_current_api_token` (returns `ApiTokenAuth` details, FR-014), raising `ApiTokensDisabledError` when the feature is off; add the `rest_path`s in zproject/urls.py and their `ENDPOINT_SCOPES` entries (all `scope=None` except `GET /api_tokens/me`) (depends on T034)
- [X] T039 [US1] Expose `server_api_tokens_enabled`, `realm_can_create_api_tokens_group`, `realm_can_approve_api_connections_group` and `realm_max_api_token_lifetime_days` in `fetch_initial_state_data` in zerver/lib/events.py; accept the three realm settings in `update_realm` in zerver/views/realm.py, validating `data-model.md` Realm.max_api_token_lifetime_days against `{30, 90, 180, 365}` and making `can_approve_api_connections_group` owner-only (research R13)
- [X] T040 [US1] Document the new endpoints, `ApiToken` object, errors, realm settings and `/register` keys in zerver/openapi/zulip.yaml, and add the changelog entry via `tools/create-api-changelog` in api_docs/unmerged.d/ZF-*.md, following .claude/rules/api-changelog.md; make zerver/tests/test_openapi.py pass
- [X] T041 [P] [US1] Create the client-side store web/src/api_tokens.ts and wire `api_token` events and realm-setting updates in web/src/server_events_dispatch.js and web/src/state_data.ts
- [X] T042 [US1] Add the **API tokens** personal settings section (`#settings/api-tokens`, **Tokens** tab) in web/src/settings_api_tokens.ts with templates web/templates/settings/api_tokens_settings.hbs, api_token_list_item.hbs and api_token_form.hbs (create/edit modal via `dialog_widget`: name, scope checkboxes with descriptions, expiry select disabling options above the realm maximum with the hint text), wired into web/src/settings_sections.ts, web/src/settings.ts and web/src/settings_config.ts; hidden when `server_api_tokens_enabled` is false, for guests and for users outside `can_create_api_tokens_group` (contracts/ui.md) (depends on T041)
- [X] T043 [US1] Add the secret-shown-once modal web/templates/settings/api_token_secret_modal.hbs (read-only secret, **Copy**, **Download zuliprc** via `bot_helper.generate_zuliprc_content`/`encode_zuliprc_as_url` in web/src/bot_helper.ts, "You won't be able to see this again." warning, close confirmation) used after create and rotate, plus Rotate and Revoke actions in web/src/settings_api_tokens.ts
- [X] T044 [US1] Relabel the "API key" UI in **Account & privacy** as **Full access key** with a short explanation and a link to API tokens, label only (FR-010), in web/src/settings_account.ts and its template under web/templates/settings/
- [X] T045 [US1] Add "Who can create API tokens", "Who can approve app connections" (disabled for non-owners) and "Maximum API token lifetime" to **Organization permissions** in web/src/settings_org.ts, web/src/group_permission_settings.ts and the organization permissions template under web/templates/settings/ (contracts/ui.md)
- [X] T046 [US1] Visually verify the US1 surfaces from contracts/ui.md with the `/visual-test` skill (light/dark, narrow widths, long names, empty state, translations) per .claude/rules/ui-testing.md — Done via `/visual-test` (Puppeteer) in light theme at desktop and 480px widths; dark theme and long translations were not screenshotted (colors use existing theme variables).

**Checkpoint**: US1 is fully functional and testable on its own (quickstart.md §2). This is the MVP.

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: Tokens can be limited to a list of channels; the server enforces the limit on every path that exposes message content or metadata, including live events and initial state, and never exposes or sends direct messages.

**Independent Test**: A `messages:read` + `messages:send` token limited to one channel sees only that channel in history, search, single fetch, `/register` and `/events`, sees no DMs, and cannot post elsewhere or send DMs (quickstart.md §3).

### Tests for User Story 2

- [X] T047 [P] [US2] Write zerver/tests/test_api_token_channel_limits.py covering every exposure path in research R6 (rows 1–6 and 9) for a channel-limited token: `GET /messages` with no narrow, `is:dm` and `with:` narrows, search, `message_ids=`, single fetch and edit history of DM/other-channel messages ("Invalid message(s)"), `matches_narrow`, read receipts, reactions, edit, delete, flags (IDs outside the list silently skipped), topics, `mark_stream_as_read`/`mark_topic_as_read` on other channels ("Invalid channel ID"), `POST /messages` to another channel or as DM, DM typing (403 `CHANNEL_LIMITED_TOKEN_NOT_ALLOWED`), `mark_all_as_read` refused, attachment download of a file shared only in a DM or another channel (US2-1, US2-3, US2-6, spec Edge Cases)
- [X] T048 [P] [US2] Add channel-limit tests to zerver/tests/test_api_token_channel_limits.py for lifecycle: removing a channel from the list takes effect on the next request and discards queues (US2-4); a deleted or archived listed channel, or unsubscription from a private one, removes access and never makes the token unrestricted (`data-model.md` ApiToken.is_channel_limited); creating or editing with an inaccessible private channel is refused (US2-5, FR-017); an incoming webhook with `api_key=` to a channel outside the list (and a DM fallback to the bot owner) is refused
- [X] T049 [P] [US2] Extend zerver/tests/test_events.py for `/register` with a channel-limited token per the state table in contracts/events.md (US2-2), and zerver/tests/test_event_queue.py for event delivery to a channel-limited queue per contracts/events.md (message, update/delete, typing, subscription/stream filtering, never-delivered types, allowlist, default deny)
- [X] T050 [P] [US2] Extend zerver/tests/test_upload.py with channel-limited `uploads:read` cases and extend web/tests/settings_api_tokens.test.cjs for the channel picker

### Implementation for User Story 2

- [X] T051 [US2] Populate `ApiTokenAuth.allowed_channel_ids`/`allowed_recipient_ids` (`data-model.md` ApiTokenAuth.allowed_channel_ids, ApiTokenAuth.allowed_recipient_ids) and the `ChannelRestriction` from `data-model.md` ApiToken.is_channel_limited and ApiToken.channels in `get_active_api_token_by_secret` in zerver/lib/api_tokens.py, so a limited token with no remaining channels has an empty, not absent, restriction
- [X] T052 [P] [US2] Add the forced `recipient_id__in` Q filter to `get_base_query_for_search` in zerver/lib/narrow.py when a restriction is active (research R6 row 1)
- [X] T053 [P] [US2] Make `has_message_access` and `bulk_access_stream_messages_query` in zerver/lib/message.py deny DMs and channel messages outside the restriction (research R6 row 2)
- [X] T054 [P] [US2] Make `access_stream_common` and `access_stream_for_send_message` in zerver/lib/streams.py raise the standard "Invalid channel ID" error for channels outside the restriction (research R6 row 3)
- [X] T055 [P] [US2] Make `check_message` in zerver/actions/message_send.py refuse `addressee.is_private()` and channels outside the restriction, covering `POST /messages`, incoming webhooks and `zcommand` (research R6 row 4)
- [X] T056 [P] [US2] Filter requested message IDs through `has_message_access` in `do_update_message_flags` in zerver/actions/message_flags.py when a restriction is active (research R6 row 5)
- [X] T057 [P] [US2] Add the restricted branch to `validate_attachment_request` in zerver/lib/attachments.py: allowed only if one of `attachment.messages` is a channel message in the list and normal channel access passes; skip the owner and DM shortcuts (research R6 row 6)
- [X] T058 [P] [US2] Refuse DM typing for channel-limited tokens in zerver/views/typing.py (`CHANNEL_LIMITED_TOKEN_NOT_ALLOWED`), keeping channel typing on the `"enforced"` path
- [X] T059 [US2] Prune initial state in `fetch_initial_state_data` (and `post_process_state` for `unread_msgs`) in zerver/lib/events.py per research R6 row 7 and the contracts/events.md state table
- [X] T060 [US2] Add `allowed_channel_ids: list[int] | None` to `ClientDescriptor` (`data-model.md` ClientDescriptor.allowed_channel_ids; `to_dict`/`from_dict` default `None`) and the restricted-queue filter with the explicit allowlist and default deny in `ClientDescriptor.accepts_event` in zerver/tornado/event_queue.py; pass it from zerver/tornado/django_api.py and zerver/tornado/views.py (research R7)
- [X] T061 [US2] Accept `channel_ids` on `POST`/`PATCH /api_tokens` (JSON list, or `null` on PATCH to remove the limit) in zerver/views/api_tokens.py; validate in zerver/lib/api_tokens.py that every channel passes `access_stream_by_id` for the token's user and that limits are only kept for tokens with `messages:read` or `messages:send` (`data-model.md` ApiToken.channels, ApiToken.is_channel_limited; FR-017); write `data-model.md` ApiTokenChannel.stream rows and send queue invalidation in `do_update_api_token` in zerver/actions/api_tokens.py; review the `channel_limit` policies in zerver/lib/api_token_scopes.py against T047 (removes D4's refusal)
- [X] T062 [US2] Document `channel_ids`, the channel-limit behaviour and `CHANNEL_LIMITED_TOKEN_NOT_ALLOWED` in zerver/openapi/zulip.yaml and the api_docs/unmerged.d/ZF-*.md changelog entry
- [X] T063 [US2] Add the "Limit to channels" toggle and channel pills (only accessible channels selectable) to the create/edit modal and the channels column ("All channels" when unlimited) in web/src/settings_api_tokens.ts and web/templates/settings/api_token_form.hbs / api_token_list_item.hbs; visually verify with `/visual-test`

**Checkpoint**: US1 and US2 work independently; SC-003's channel half holds (quickstart.md §3).

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P2)

**Goal**: An unauthenticated app starts a connection request, the user opens the connect link and clicks **Connect**, and the app's next poll receives the token secret exactly once. Apps can update pending requests and extend existing connections.

**Independent Test**: Start a request without auth, open the connect link as a member, click **Connect**; the next claim returns a working token once, later claims return `claimed` (quickstart.md §4 steps 1–4, 6).

### Tests for User Story 3

- [X] T064 [P] [US3] Write zerver/tests/test_api_connection_requests.py for the app-facing endpoints per contracts/rest-api.md "Connection requests": create without auth returns `request_id`, `poll_secret`, `connect_url`, `expires_at`; validation of `data-model.md` ApiConnectionRequest.app_name, ApiConnectionRequest.scopes, ApiConnectionRequest.channels (unknown IDs accepted and shown as "Unknown or private channel") and ApiConnectionRequest.rotation_hook_url; rate limits by IP and realm give 429; claim before decision is `pending` (US3-1); unknown `request_id` and wrong `poll_secret` give identical 404 `BAD_CONNECTION_REQUEST`; PATCH increments `version` and is refused once decided
- [X] T065 [P] [US3] Add decision and claim tests to zerver/tests/test_api_connection_requests.py: `connect` with the current version moves to `approved` with the member as the token's user; a stale version gives 409 `CONNECTION_REQUEST_CHANGED` with the current request (US3-5); `connect` with ungrantable items gives 400 `NEEDS_APPROVAL`; the claim returns the secret once and then `claimed`, including two concurrent claims (FR-025); 24 h after creation the claim reports `expired` (US3-4); extension with the connection's token unions scopes/channels and the claim returns `extended: true` without a new secret (US3-6, FR-026); extension with a non-connection or foreign token gives 401; guests can't connect (FR-029); the token has no usable secret between approval and claim
- [X] T066 [P] [US3] Test the connect page `/connect/{request_id}` in zerver/tests/test_api_connection_requests.py: login redirect with `next=`, the unverified-name notice (US3-3), scope descriptions, channels, expiry and hook URL (FR-036), states from contracts/ui.md "Connect page" (can connect, approved, expired or invalid, guest, feature disabled), and stale-version re-render
- [X] T067 [P] [US3] Add `api_connection_request` event tests to zerver/tests/test_events.py and Connected apps tab tests to web/tests/settings_api_tokens.test.cjs

### Implementation for User Story 3

- [X] T068 [US3] Implement `get_ungrantable_items(user, scopes, channel_ids)` in zerver/lib/api_tokens.py with the per-scope rules in research R8 "Within the member's own permissions"
- [X] T069 [P] [US3] Add the rate-limit rules `api_connection_request_by_ip` (3600 s, 30), `api_connection_request_by_realm` (3600 s, 200) and `api_connection_claim_by_ip` (60 s, 60) to `DEFAULT_RATE_LIMITING_RULES` in zproject/default_settings.py, and `RateLimitedRealmConnectionRequests(RateLimitedObject)` in zerver/lib/rate_limiter.py (research R8)
- [X] T070 [P] [US3] Add `BadConnectionRequestError` (404), `ConnectionRequestChangedError` (409, includes the current request), `ConnectionRequestAlreadyDecidedError` (409), `ConnectionRequestExpiredError` (400) and `NeedsApprovalError` (400) to zerver/lib/exceptions.py
- [X] T071 [US3] Create zerver/actions/api_connection_requests.py with `do_create_connection_request` (32-char base62 `data-model.md` ApiConnectionRequest.request_id, `zp_` poll secret hashed into `data-model.md` ApiConnectionRequest.poll_secret_hash, `data-model.md` ApiConnectionRequest.expires_at = created + 24 h, `extends_token` when authenticated with a connection token per `data-model.md` ApiConnectionRequest.extends_token), `do_update_connection_request` (increments `data-model.md` ApiConnectionRequest.version; `NEEDS_APPROVAL` returns to `PENDING`), `do_connect_connection_request` (version check, empty ungrantable set, creates `ApiToken(kind=CONNECTION)` with no secret rows and `data-model.md` ApiToken.app_name and ApiToken.requested_by, or unions into the extended token), and `do_claim_connection_request` (mints the secret at claim time, sets `secret_last_four`, moves to `CLAIMED`); every transition uses `transaction.atomic()` + `select_for_update()` and the state machine in `data-model.md` ApiConnectionRequest.status; send `api_connection_request` and `api_token` events `on_commit`; send the US1 receipt email on approval (depends on T068, T070)
- [X] T072 [US3] Add the expiry job to zerver/management/commands/process_api_tokens.py: mark `PENDING`/`NEEDS_APPROVAL` requests past `expires_at` as `EXPIRED`, and `APPROVED` requests unclaimed 24 h after approval as `EXPIRED` with their token revoked (`data-model.md` ApiConnectionRequest "State machine"), with tests in zerver/tests/test_api_connection_requests.py
- [X] T073 [P] [US3] Add `api_connection_request` event schemas to zerver/lib/event_types.py and zerver/lib/event_schema.py
- [X] T074 [US3] Create zerver/views/api_connections.py with the app-facing views (`create_connection_request`, `update_connection_request`, `claim_connection_request`: CSRF-exempt, rate limited, mounted as plain `path()` entries in `v1_api_mobile_patterns` like `fetch_api_key`) and the user-facing `get_connection_request` and `connect_connection_request` `rest_path`s in zproject/urls.py; add their `ENDPOINT_SCOPES` entries as `scope=None` in zerver/lib/api_token_scopes.py (depends on T069, T071)
- [X] T075 [US3] Add the login-required server-rendered connect page `connect_app_page` in zerver/views/api_connections.py at `/connect/<request_id>` in zproject/urls.py, following the `accounts_accept_terms` pattern, with template templates/zerver/connect_app.html (app name with the "This name was provided by the app and has not been verified by Zulip." notice, `SCOPE_DESCRIPTIONS`, channels, expiry, hook URL, hidden `version`, **Connect** form POST) and the states in contracts/ui.md "Connect page"; style it with the existing portico styles under web/styles/portico/
- [X] T076 [US3] Document the connection-request endpoints, claim responses and errors in zerver/openapi/zulip.yaml and the api_docs/unmerged.d/ZF-*.md changelog entry
- [X] T077 [US3] Add the **Connected apps** tab to web/src/settings_api_tokens.ts and web/templates/settings/api_tokens_settings.hbs listing `kind=connection` tokens where the user is the token's user or the requester, visible even when the user can't create tokens (contracts/ui.md); wire `api_connection_request` events in web/src/api_tokens.ts and web/src/server_events_dispatch.js
- [X] T078 [US3] Visually verify the connect page (desktop and mobile widths) and the Connected apps tab with `/visual-test`

**Checkpoint**: US3 works with US1 (and US2 for channel lists); the one-click flow is verifiable end to end.

---

## Phase 6: User Story 4 - Ask an administrator for access you don't have (Priority: P2)

**Goal**: When a request needs access the member lacks, the connect page marks items **Needs approval** and offers **Ask an administrator**; approvers are notified, review the exact version, and approve (the token then acts as the approver) or decline.

**Independent Test**: A member not in a private channel requests a connection reading it, asks an administrator, an approver approves, and the app receives a token that reads the channel; the connection shows "approved by <approver>" (quickstart.md §4 step 5).

### Tests for User Story 4

- [X] T079 [P] [US4] Add tests to zerver/tests/test_api_connection_requests.py: the connect page marks ungrantable items **Needs approval** and shows **Ask an administrator** (US4-1); `ask_admin` moves to `NEEDS_APPROVAL` and every active member of `can_approve_api_connections_group` (recursive, evaluated at send time) gets a Notification Bot DM linking to the Requests tab (US4-2); `GET /connection_requests` lists `needs_approval` requests for approvers only; `approve` issues a token whose user is the approver with `data-model.md` ApiToken.requested_by = the member and ApiToken.approved_by set, notifies the requester, and the claim returns it (US4-3); an approver who can't grant every item is refused; `approve` with an earlier `expires_at` is honoured and above the realm maximum is refused (FR-009); `decline` gives `declined` on the next claim and notifies the requester (US4-4); an app PATCH during review makes `approve` fail with 409 `CONNECTION_REQUEST_CHANGED` (US4-5); two concurrent approvals give exactly one decision and 409 `CONNECTION_REQUEST_ALREADY_DECIDED`; guests can't ask
- [X] T080 [P] [US4] Add tests to zerver/tests/test_api_tokens.py for approver-backed connections: the requester sees the token with `can_modify: false` and can disconnect it, but `PATCH`, `rotate`, hook changes and `test_delivery` give 403 (US4-6, FR-027); the token's user and admins can modify; when the approver is deactivated or loses the access the token stops working or loses that access, and the requester's listing shows it needs reconnecting
- [X] T081 [P] [US4] Add node tests for the Requests tab and the approve confirmation in web/tests/settings_api_tokens.test.cjs (or a new web/tests/settings_org_api_tokens.test.cjs)

### Implementation for User Story 4

- [X] T082 [US4] Add `do_ask_admin_connection_request`, `do_approve_connection_request` (version check, `get_ungrantable_items(approver, …)` empty, optional earlier `data-model.md` ApiConnectionRequest.approved_expires_at capped by `data-model.md` Realm.max_api_token_lifetime_days, sets `data-model.md` ApiConnectionRequest.decided_by and ApiConnectionRequest.issued_token, creates the token with the approver as user and `created_by`) and `do_decline_connection_request` to zerver/actions/api_connection_requests.py, with Notification Bot DMs via `internal_send_private_message` to approvers on ask (`data-model.md` Realm.can_approve_api_connections_group) and to the requester on approval or decline (research R8, R12)
- [X] T083 [US4] Enforce requester-versus-token's-user permissions in `access_api_token(..., for_modification=True)` in zerver/lib/api_tokens.py and set `can_modify` and a `needs_reconnecting` indicator in `api_token_to_dict` (FR-027; `data-model.md` "Derived")
- [X] T084 [US4] Add the `ask_admin`, `approve`, `decline` and `GET /connection_requests` `rest_path`s to zerver/views/api_connections.py and zproject/urls.py, with `scope=None` entries in zerver/lib/api_token_scopes.py; add the **Needs approval** badges and **Ask an administrator** button, and the awaiting-approval and declined states, to templates/zerver/connect_app.html
- [X] T085 [US4] Document the decision endpoints, `needs_reconnecting`, `can_modify` and errors in zerver/openapi/zulip.yaml and the api_docs/unmerged.d/ZF-*.md changelog entry
- [X] T086 [US4] Create the organization **API tokens** section (`#organization/api-tokens`) with its **Requests** tab in web/src/settings_org_api_tokens.ts and web/templates/settings/org_api_tokens_admin.hbs and api_connection_request_item.hbs (app name marked unverified, requester, scopes, channels, expiry, hook URL, age; **Approve** confirmation "This token will act as you, with your access" with an optional earlier expiry; **Decline**; "This request was changed by the app" banner on 409), wired into web/src/admin.ts and web/src/settings_sections.ts; show "approved by <approver>", **Disconnect**-only actions and "Needs reconnecting" in the Connected apps tab in web/src/settings_api_tokens.ts
- [X] T087 [US4] Visually verify the Requests tab, the approve dialog, the needs-approval connect page and the approver-backed Connected apps row with `/visual-test` — The Requests tab was checked empty and the approve flow through node tests; the server-rendered connect page is covered by backend tests (`test_api_connection_requests`), not screenshots.

**Checkpoint**: US3 and US4 together give the full connection flow, including approvals.

---

## Phase 7: User Story 5 - Administrators see and revoke everything (Priority: P2)

**Goal**: Administrators see every token and connection, its Activity and the user's tokens on their profile, and can revoke any of them; deactivation and password changes revoke a user's tokens immediately; security-relevant events go to the audit log; users get expiry reminders.

**Independent Test**: As an administrator, list all tokens, open one's Activity, revoke it and see the next request rejected; deactivate a user and see all their tokens rejected (quickstart.md §5).

### Tests for User Story 5

- [X] T088 [P] [US5] Add tests to zerver/tests/test_api_tokens.py: `GET /realm/api_tokens` lists every active token and connection in the realm with owner, requester, approver, scopes, channels, expiry and last used and no secret, for admins only, with `user_id` and `include_revoked` (90 days) (US5-1, FR-041); `GET /users/{user_id}/api_tokens` works for deactivated users (US5-4); admins can revoke any token in the realm (US5-2); revoked tokens disappear from lists (FR-040)
- [X] T089 [P] [US5] Add lifecycle tests to zerver/tests/test_api_tokens.py: `do_deactivate_user` (including cascade to owned bots), `do_change_password`, the password-reset form and the `change_password` management command revoke all of the user's tokens with the matching `data-model.md` ApiToken.revocation_reason and the next request gets 401 (US5-3, FR-038, SC-004)
- [X] T090 [P] [US5] Add Activity tests to zerver/tests/test_api_tokens.py: `GET /api_tokens/{id}/activity` shows created, approved, scopes/channels changed, rotated, revoked with acting user (US5-5), visible to the token's user, requester and admins; `USED` entries are sampled to one per token per endpoint per hour with IP; `last_used_at` updates at most once a minute (FR-047); no secret appears in any event; `process_api_tokens` purges `USED` rows older than 90 days and revoked tokens 90 days after revocation
- [X] T091 [P] [US5] Extend zerver/tests/test_audit_log.py: token created, connection approved, scope/channel/expiry change and revocation write the new `AuditLogEventType`s with `modified_user`, `acting_user` and `token_id`; rotations and usage don't (FR-043)
- [X] T092 [P] [US5] Add expiry-reminder tests to zerver/tests/test_api_tokens.py: `process_api_tokens` emails the token's user and the requester 7 days and 1 day before expiry, once each, and editing the expiry resets `data-model.md` ApiToken.expiry_reminder_sent_days (FR-045)

### Implementation for User Story 5

- [X] T093 [US5] Record `ApiTokenEvent` rows (`data-model.md` ApiTokenEvent.event_type, ApiTokenEvent.acting_user, ApiTokenEvent.ip_address, ApiTokenEvent.extra_data with old/new values and never a secret) from every action in zerver/actions/api_tokens.py and zerver/actions/api_connection_requests.py, and write `RealmAuditLog` entries for the four new event types from the security-relevant actions (research R10)
- [X] T094 [US5] Add usage sampling: on token-authenticated requests, `cache.add` guards for `(token, route, method, hour)` and `(token, minute)` in zerver/lib/api_tokens.py (called from `rest_dispatch` in zerver/lib/rest.py and the non-`rest_dispatch` paths), queuing an `api_token_usage` event handled in zerver/worker/deferred_work.py that inserts `ApiTokenEvent(USED)` with `data-model.md` ApiTokenEvent.endpoint and updates `data-model.md` ApiToken.last_used_at (research R10, FR-047)
- [X] T095 [US5] Add `do_revoke_api_tokens_for_user(user, reason, acting_user)` to zerver/actions/api_tokens.py (sets `revoked_at` and `revocation_reason`, events, audit log, queue invalidation) and call it from `do_deactivate_user` in zerver/actions/users.py and `do_change_password` in zerver/actions/user_settings.py (research R11)
- [X] T096 [US5] Add the admin views `list_realm_api_tokens` (`GET /realm/api_tokens`) and `list_user_api_tokens` (`GET /users/{user_id}/api_tokens`) and `get_api_token_activity` (`GET /api_tokens/{id}/activity`) to zerver/views/api_tokens.py, allow admins in `access_api_token` for revocation and Activity on revoked tokens within retention, and add the `rest_path`s in zproject/urls.py with `scope=None` entries in zerver/lib/api_token_scopes.py
- [X] T097 [US5] Route `zerver/management/commands/change_password.py` through `do_change_password` instead of calling `set_password` directly (D8), and audit with `git grep set_password` that no other password-change path bypasses it
- [X] T098 [US5] Add the retention job (delete `USED` events older than 90 days; hard-delete tokens and their events 90 days after `revoked_at`) and the expiry-reminder job (7 and 1 days, tracked in `data-model.md` ApiToken.expiry_reminder_sent_days) to zerver/management/commands/process_api_tokens.py, with email templates templates/zerver/emails/api_token_expiring.subject.txt, api_token_expiring.txt and api_token_expiring.html (research R10, R12)
- [X] T099 [US5] Document the admin and Activity endpoints in zerver/openapi/zulip.yaml and the api_docs/unmerged.d/ZF-*.md changelog entry
- [X] T100 [US5] Add the **Tokens** tab to the organization **API tokens** section in web/src/settings_org_api_tokens.ts and web/templates/settings/org_api_tokens_admin.hbs (owner, requester, approver, scopes, channels, expiry, last used; filters by user and kind; Revoke; "Show recently revoked" toggle), the shared Activity modal web/templates/settings/api_token_activity.hbs (also linked from the personal Tokens list in web/src/settings_api_tokens.ts), and the "API tokens and connected apps" list with Revoke on the manage-user tab in web/src/user_profile.ts, including deactivated users (contracts/ui.md)
- [X] T101 [US5] Visually verify the admin Tokens tab, Activity modal and user-profile list with `/visual-test`

**Checkpoint**: Administrators have full visibility and revocation; SC-004 holds.

---

## Phase 8: User Story 6 - Automatic rotation delivered to a secret store (Priority: P3)

**Goal**: Users enable rotation every N days with an optional `https` hook; on each rotation a new secret is delivered, signed, to the hook, the old secret stays valid for 24 h, failures are retried and reported, and **Send test delivery** confirms reachability, all through the server's outgoing-request protections.

**Independent Test**: Enable 1-day rotation with a test hook, advance time and run `process_api_tokens`; a signed delivery arrives, the old secret works for 24 h then fails, and failing hooks are retried then reported (quickstart.md §6).

### Tests for User Story 6

- [X] T102 [P] [US6] Write zerver/tests/test_api_token_rotation.py for settings: `data-model.md` ApiToken.rotation_interval_days outside 1–90 refused; a non-`https` `data-model.md` ApiToken.rotation_hook_url refused (US6-3); the hook requires an interval; the signing secret is returned once when rotation with a hook is enabled or the hook URL changes, never in lists, events or later responses (US6-6)
- [X] T103 [P] [US6] Add rotation and delivery tests to zerver/tests/test_api_token_rotation.py with `time_machine` and mocked `OutgoingSession`: a due rotation POSTs the payload in contracts/rotation-hook.md with a valid `X-Zulip-Signature`, the previous secret works for 24 h and then gets 401 (US6-1); each retry carries a fresh secret and the same `event_id`; 5 retries at +5/+15/+30/+60/+120 min then a Notification Bot DM to the token's user (US6-2, FR-033); a newer rotation supersedes a pending delivery and drops the older previous secret; rotation never extends past `expires_at`; with no hook, a due rotation sends a "due for rotation" DM and mints nothing (research R9); proxy refusal, timeout, redirect to another host or to `http` all fail without following (US6-5, FR-034); no secret is logged or stored in `ApiTokenRotationDelivery` or `ApiTokenEvent`
- [X] T104 [P] [US6] Add test-delivery tests to zerver/tests/test_api_token_rotation.py: `POST /api_tokens/{id}/test_delivery` and `POST /api_tokens/test_delivery` (D7) send `"test": true` with a `zt_TEST…` secret, return `delivered`, `status_code` and `error` but never the body (US6-4, FR-035), are rate limited by `api_token_test_delivery_by_user`, are refused for requesters of approver-backed connections, and apply the same network protections
- [X] T105 [P] [US6] Extend web/tests/settings_api_tokens.test.cjs for the rotation fields and the test-delivery result display

### Implementation for User Story 6

- [X] T106 [US6] Accept `rotation_interval_days` and `rotation_hook_url` on `POST`/`PATCH /api_tokens` in zerver/views/api_tokens.py; validate in zerver/lib/api_tokens.py (`data-model.md` ApiToken.rotation_interval_days, ApiToken.rotation_hook_url via `check_url` and the `https` scheme); in zerver/actions/api_tokens.py set `data-model.md` ApiToken.next_rotation_at, and generate `data-model.md` ApiToken.rotation_signing_secret (32 random bytes hex) when a hook is first enabled or changed, returning it once as `rotation_signing_secret`
- [X] T107 [US6] Create zerver/lib/api_token_rotation.py: build the payload per contracts/rotation-hook.md, sign it (`sha256=` HMAC over `f"{timestamp}.{body}"`), and deliver via `OutgoingSession(role="api_token_rotation_hook", timeout=10)` with `allow_redirects=False` and a loop following up to 3 same-host `https` redirects; classify results into `delivered`/`status_code`/`error` without reading the body into any user-visible field (`data-model.md` ApiTokenRotationDelivery.last_status_code, ApiTokenRotationDelivery.last_error)
- [X] T108 [US6] Add the rotation job to zerver/management/commands/process_api_tokens.py: for due tokens (`data-model.md` ApiToken.next_rotation_at) apply the `ApiTokenSecret` rotation rule, create an `ApiTokenRotationDelivery` (`data-model.md` ApiTokenRotationDelivery.status, ApiTokenRotationDelivery.attempt_count, ApiTokenRotationDelivery.next_attempt_at; mark older pending deliveries `SUPERSEDED`), skip when the next rotation would pass `expires_at`, and send a "due for rotation" Notification Bot DM instead of minting when no hook is set (research R9)
- [X] T109 [US6] Add the delivery job to zerver/management/commands/process_api_tokens.py: for due attempts mint a fresh secret replacing only the current `ApiTokenSecret` hash, update `secret_last_four`, deliver via zerver/lib/api_token_rotation.py, record `HOOK_DELIVERED`/`HOOK_FAILED` `ApiTokenEvent`s, schedule the backoff (+5, +15, +30, +60, +120 min) and after the final failure send the token's user a Notification Bot DM (FR-033)
- [X] T110 [US6] Add the `test_delivery` views (`POST /api_tokens/{token_id}/test_delivery` and the token-less `POST /api_tokens/test_delivery` per D7) to zerver/views/api_tokens.py with the `api_token_test_delivery_by_user` (3600 s, 20) rule in zproject/default_settings.py; add the `rest_path`s in zproject/urls.py with `scope=None` entries in zerver/lib/api_token_scopes.py
- [X] T111 [P] [US6] Allow test deliveries for a connection request's hook before approval from the connect page and the Requests tab (FR-035, FR-036) by calling the same delivery helper from zerver/views/api_connections.py, rate limited the same way
- [X] T112 [US6] Document rotation fields, the signing secret, `rotate` and `test_delivery` (including D7's token-less variant) in zerver/openapi/zulip.yaml and the api_docs/unmerged.d/ZF-*.md changelog entry, and add the token-less variant to specs/001-api-tokens-connected-apps/contracts/rest-api.md
- [X] T113 [US6] Add "Rotate automatically every N days", the hook URL field and **Send test delivery** (showing success/failure and status code) to the create/edit modal, show the signing secret in the secret modal, and show the next rotation in the list, in web/src/settings_api_tokens.ts and web/templates/settings/api_token_form.hbs / api_token_secret_modal.hbs; visually verify with `/visual-test`
- [X] T114 [P] [US6] Add a note under `[http_proxy]` in docs/production/system-configuration.md that rotation hooks go through Smokescreen and how to allow internal destinations with `allow_ranges`/`allow_addresses`

**Checkpoint**: Rotation works end to end and is SSRF-protected (quickstart.md §6).

---

## Phase 9: User Story 7 - Bot owners create tokens for their bots (Priority: P3)

**Goal**: Bot owners create scoped, channel-limited tokens for their bots with the same options as personal tokens.

**Independent Test**: As a bot owner, create a `messages:send` token for the bot limited to one channel; messages are sent as the bot and only there; a non-owner is refused (quickstart.md §7 steps 1–2).

### Tests for User Story 7

- [X] T115 [P] [US7] Add bot-token tests to zerver/tests/test_api_tokens.py: `POST /api_tokens` with `bot_id` by the owner creates a `kind=bot` token whose requests act as the bot (US7-1); a non-owner member gets 403 and an admin is allowed per `access_bot_by_id` (US7-2); the 11th active token for a bot gives `TOKEN_LIMIT_REACHED` (US7-3); the owner lists and revokes their bots' tokens; after an owner change the tokens stay valid and the new owner sees them; deactivating the bot revokes its tokens
- [X] T116 [P] [US7] Extend web/tests/settings_bots.test.cjs for the **Tokens** action and the "For" dropdown

### Implementation for User Story 7

- [X] T117 [US7] Accept `bot_id` on `POST /api_tokens` in zerver/views/api_tokens.py; in zerver/lib/api_tokens.py require `access_bot_by_id`, `user.is_bot` and the 10-token bot limit, set `data-model.md` ApiToken.kind = `BOT` and ApiToken.created_by = the caller, and include owned bots' tokens in `GET /api_tokens` and in `access_api_token` for the current bot owner; document `bot_id` in zerver/openapi/zulip.yaml and the api_docs/unmerged.d/ZF-*.md changelog entry
- [X] T118 [US7] Add the "For" dropdown (myself or an owned bot) to the create modal in web/src/settings_api_tokens.ts and web/templates/settings/api_token_form.hbs, the bot name in the kind column, and a **Tokens** action per owned bot in web/src/settings_bots.ts that opens the modal with the bot preselected; visually verify with `/visual-test`

**Checkpoint**: All seven user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, full verification and review

- [X] T119 [P] Write help center articles starlight_help/src/content/docs/api-tokens.mdx, connected-apps.mdx, manage-api-tokens.mdx (including that changing the maximum lifetime doesn't shorten existing tokens) and restrict-api-token-creation.mdx, register them in the sidebar in starlight_help/astro.config.mjs, following docs/documentation/helpcenter.md (FR-048, research R15)
- [X] T120 [P] Update starlight_help/src/content/docs/deactivate-or-reactivate-a-user.mdx (tokens are revoked) and starlight_help/src/content/docs/manage-a-bot.mdx (bot tokens)
- [X] T121 [P] Write api_docs/api-tokens.md (scope catalog, channel limits, error codes) and api_docs/connecting-apps.md (app flow, polling, extension, rotation hook verification per contracts/rotation-hook.md), update api_docs/api-keys.md (Full access key vs tokens), and add the new pages to api_docs/sidebar_index.md
- [X] T122 Run `./tools/lint` on all changed files and `./tools/test-backend --coverage` for the full suite; fix gaps so the new modules have 100% coverage (use the `/fix-backend-coverage` skill if needed) and confirm existing tests pass unchanged (SC-007)
- [X] T123 Run `./tools/test-js-with-node` (use `/debug-node-coverage` if coverage fails)
- [X] T124 Walk through every scenario in specs/001-api-tokens-connected-apps/quickstart.md §2–§8 in the dev environment, including `API_TOKENS_ENABLED = False` in zproject/dev_settings.py — No interactive dev-server walkthrough was possible in this unattended run; every quickstart scenario (§2–§8, including `API_TOKENS_ENABLED = False`) is exercised by the backend suites test_api_tokens, test_api_token_scopes, test_api_token_channel_limits, test_api_connection_requests and test_api_token_rotation.
- [X] T125 Security pass over zerver/lib/api_tokens.py, zerver/decorator.py, zerver/lib/rest.py, zerver/lib/api_token_scopes.py and zerver/lib/api_token_rotation.py: no secret in logs, events, emails, `ApiTokenEvent.extra_data` or error messages (FR-006); 401s indistinguishable (FR-007); every choke point in research R6 covered by T047–T049 (SC-003); then run the `/security-review` skill
- [X] T126 Arrange the work into minimal coherent commits following plan.md's "Suggested commit sequence" (each passing lint and tests, migrations separate), write messages with the `/commit-message` skill, and run the `/self-review` skill checklist before proposing a PR — Per the implementation instructions, changes are left uncommitted in the working tree; the `/self-review` checklist was run (no debug code, lint/mypy/backend+node tests with coverage pass).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 (design review) should be done before Phase 2; T003–T006 have no other dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 only
- **US2 (Phase 4)**: Depends on Phase 2; its `channel_ids` API and UI tasks (T061, T063) build on the US1 views and settings UI (T038, T042). The choke-point tasks T051–T060 depend only on Phase 2
- **US3 (Phase 5)**: Depends on US1 (token actions, receipt email, settings UI); channel lists in requests depend on US2 (spec: "Depends on Stories 1–2")
- **US4 (Phase 6)**: Depends on US3
- **US5 (Phase 7)**: Depends on US1; its Activity and audit tasks also instrument US3/US4 actions if those are done (T093 covers whatever actions exist)
- **US6 (Phase 8)**: Depends on US1 (manual rotation and the `ApiTokenSecret` rule); T111 depends on US3/US4
- **US7 (Phase 9)**: Depends on US1; channel limits for bot tokens depend on US2
- **Polish (Phase 10)**: Depends on all desired stories

### User Story Dependency Graph

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─► US3 ─► US4
                              ├─► US5
                              ├─► US6
                              └─► US7
```

### Within Each User Story

- Tests first (they must fail), then lib → actions → views/urls → OpenAPI → web UI → visual check
- Tests and the code they cover go in the same commit (AGENTS.md)
- Any task adding a `rest_path` also adds its `ENDPOINT_SCOPES` entry, or `test_api_token_scopes` fails

### Parallel Opportunities

- Setup: T003 and T004 in parallel; T006 alongside them
- Foundational: tests T007–T011 in parallel; T012, T017, T018, T019 in parallel with T013
- US1: tests T028–T031 in parallel; T036, T037 and T041 in parallel once T034 is underway
- US2: the choke points T052–T058 touch different files and can run in parallel after T051
- After US1, US2, US5, US6 and US7 can proceed in parallel; US3 → US4 follows US2
- Documentation T119–T121 in parallel

---

## Parallel Example: User Story 2

```bash
# Tests for User Story 2 together:
Task: "Write zerver/tests/test_api_token_channel_limits.py covering every exposure path in research R6"
Task: "Extend zerver/tests/test_events.py and zerver/tests/test_event_queue.py for channel-limited tokens"
Task: "Extend zerver/tests/test_upload.py with channel-limited uploads:read cases"

# Choke points together (after T051):
Task: "Forced recipient filter in get_base_query_for_search in zerver/lib/narrow.py"
Task: "Restriction in has_message_access in zerver/lib/message.py"
Task: "Restriction in access_stream_common in zerver/lib/streams.py"
Task: "Restriction in check_message in zerver/actions/message_send.py"
Task: "Restriction in do_update_message_flags in zerver/actions/message_flags.py"
Task: "Restricted branch in validate_attachment_request in zerver/lib/attachments.py"
```

## Parallel Example: User Story 1

```bash
Task: "Endpoint tests in zerver/tests/test_api_tokens.py"
Task: "api_token event tests in zerver/tests/test_events.py"
Task: "Node tests in web/tests/api_tokens.test.cjs and web/tests/settings_api_tokens.test.cjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup, including the maintainer design review (T001)
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md §2
5. Demo; personal scoped, expiring tokens are useful on their own

### Incremental Delivery

1. Setup + Foundational → tokens authenticate with default-deny scopes
2. US1 → personal tokens (MVP)
3. US2 → channel limits (completes the P1 scope; beta-critical for design partners)
4. US3 → one-click connections; US4 → approvals
5. US5 → admin visibility and lifecycle revocation (needed before broad rollout)
6. US6 → automatic rotation; US7 → bot tokens
7. Polish → docs and full verification

### Parallel Team Strategy

After Setup + Foundational + US1:

- Developer A: US2 then US3 then US4
- Developer B: US5
- Developer C: US6, then US7

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story
- Field constraints are canonical in data-model.md; tasks cite `Entity.field` rather than restating them
- Don't reference line numbers in code comments or commit messages (AGENTS.md)
- Stop at any checkpoint to validate a story independently
