---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (rest-api.md, scope-catalog.md, rotation-hook.md, events.md), quickstart.md

**Tests**: Included. The spec requires a security test suite (SC-003, SC-004), zero regressions (SC-005), and the repository's `AGENTS.md` requires every server change to ship with tests **in the same commit** (~98% backend coverage). Test tasks are therefore listed before the implementation tasks of each story and land in the same commit as the code they cover; they are not a separate "tests first, then code" commit.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and reviewed as its own commit series (research R17).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Field constraints are canonical in `data-model.md`; tasks cite them as `data-model.md Entity.field` instead of restating them.

## Path Conventions

Zulip monorepo (plan.md "Project Structure"): backend under `zerver/` and `zproject/`, web app under `web/`, server-rendered pages under `templates/zerver/`, docs under `api_docs/`, `starlight_help/src/content/docs/` and `docs/`, production config under `puppet/`.

## Decisions recorded during task generation

Nobody was available for questions; these choices were made here and should be confirmed in review:

- **D1 — Revocation on deactivation/password change lands with US1**, not US5. US5-AS4 lists it, but shipping tokens without FR-040 would leave a security gap in the commits between US1 and US5 (AGENTS.md "Not make Zulip worse"). US5 only adds the profile view and test coverage for the "requested-only tokens stay" part.
- **D2 — Manual rotation (`POST /tokens/{id}/rotate`, including `revoke_previous_immediately`) lands with US1**, because US1's story text includes "rotate it". US6 adds automatic rotation, hooks, test delivery and best-effort hook delivery on manual rotation.
- **D3 — US1 creates only tokens that are not channel-limited** (`allowed_channel_ids` absent ⇒ `NULL`). The `allowed_channel_ids` parameter, all channel-limit enforcement and the Tornado channel filter land in US2. The dispatcher's second deny-by-default (channel-limited token requires `@api_token_channel_limit_enforced`) is foundational so it exists before any channel-limited token can.
- **D4 — Request version checking lands with US3; the app-facing `PATCH /api_token_requests/{id}` lands with US7.** US3/US4 tests exercise stale versions by bumping `version` directly.
- **D5 — All three new tables are created in one foundational migration** (data-model.md preamble), so later stories add no schema.
- **D6 — The periodic command `process_api_token_schedule` is introduced in US1** (expiry reminders, `USED` purge) and extended by US3 (request/unclaimed expiry) and US6 (rotations/retries).
- **D7 — API docs, help center and web UI for a story land in that story's phase** (AGENTS.md: API changes documented in the same commit), rather than in a final docs-only phase; plan.md's "phase 6" is distributed accordingly.
- **D8 — Modifying a request does not re-notify approvers**: `approvers_notified_at` is kept, so a later **Ask an administrator** on the modified request sends no second DM (spec Edge Case: at most one DM per request); approvers see the latest version in the **Requests** tab.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the branch and the small shared pieces every later phase imports.

- [X] T001 Create the feature branch from `upstream/main`, confirm the latest migration in `zerver/migrations/` (currently `0818_…`) so the new migrations are numbered `0819_api_tokens.py` and `0820_realm_api_token_settings.py`, and read `docs/subsystems/schema-migrations.md`, `.claude/rules/api-changelog.md` and `docs/documentation/helpcenter.md`
- [X] T002 [P] Add the server setting `API_TOKENS_ENABLED` (data-model.md §7 `API_TOKENS_ENABLED`) in `zproject/default_settings.py` and document it in `zproject/prod_settings_template.py`
- [X] T003 [P] Add `MissingScopeError` (code `MISSING_SCOPE`, HTTP 403, `required_scope` in the response, messages per contracts/rest-api.md "Authentication changes" and contracts/scope-catalog.md rule 2) and `RequestChangedError` (code `REQUEST_CHANGED`, HTTP 400) with their `ErrorCode` entries in `zerver/lib/exceptions.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the token library, authentication branch and the deny-by-default dispatcher. One reviewable commit series: models+migrations, then auth+enforcement (research R17).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 Create `zerver/lib/api_tokens.py` with `TokenScope(StrEnum)` (data-model.md §1 `TokenScope`, including the internal `TokenScope.ANY` marker that is never stored), the frozen `ApiTokenAccess` dataclass (research R3), secret generation `zt_` + 40 base62 via `secrets` (data-model.md `ApiToken.secret_hash`, `ApiToken.secret_last_four`; FR-005), poll-secret generation `zp_` + 40 base62 (data-model.md `ApiTokenConnectionRequest.poll_secret_hash`), `request_id` generation (data-model.md `ApiTokenConnectionRequest.public_id`), the SHA-256 hex hashing helper, and cache-key helpers derived from the hash (never the secret, research R2)
- [X] T005 Create `zerver/models/api_tokens.py` with `ApiToken` (data-model.md `ApiToken.realm`, `ApiToken.user`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.scopes`, `ApiToken.allowed_channel_ids`, `ApiToken.secret_hash`, `ApiToken.secret_last_four`, `ApiToken.previous_secret_hash`, `ApiToken.previous_secret_valid_until`, `ApiToken.date_created`, `ApiToken.expires_at`, `ApiToken.last_used_at`, `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.rotation_interval_days`, `ApiToken.rotation_hook_url`, `ApiToken.rotation_signing_secret`, `ApiToken.next_rotation_at`, `ApiToken.rotation_failed_attempts`, `ApiToken.requested_by`, `ApiToken.approved_by`, `ApiToken.expiry_reminder_7d_sent_at`, `ApiToken.expiry_reminder_1d_sent_at`), its indexes/check constraints and derived properties `is_active` / `secret_matches_previous` (data-model.md §2 "Indexes / constraints", "Derived properties")
- [X] T006 In `zerver/models/api_tokens.py`, add `ApiTokenConnectionRequest` (data-model.md `ApiTokenConnectionRequest.public_id`, `.realm`, `.app_name`, `.scopes`, `.allowed_channel_ids`, `.requested_expiry_days`, `.rotation_hook_url`, `.poll_secret_hash`, `.version`, `.status`, `.requester`, `.approver`, `.decided_by`, `.upgrade_of`, `.issued_token`, `.approvers_notified_at`, `.date_created`, `.date_updated`, `.date_approved`, `.source_ip`) with its `(realm, status)` index, and `ApiTokenEvent` (data-model.md `ApiTokenEvent.realm`, `.token`, `.token_name`, `.token_user`, `.event_type`, `.acting_user`, `.event_time`, `.ip_address`, `.endpoint`, `.extra_data`) with its three indexes (data-model.md §4 "Indexes")
- [X] T007 Re-export `ApiToken`, `ApiTokenConnectionRequest`, `ApiTokenEvent` from `zerver/models/__init__.py`
- [X] T008 Generate and hand-review `zerver/migrations/0819_api_tokens.py` for the three tables, partial unique indexes and check constraints from T005–T006 (`./manage.py makemigrations`, then review per `docs/subsystems/schema-migrations.md`)
- [X] T009 Add `can_create_api_tokens_group`, `can_approve_app_connections_group` and `api_token_max_lifetime_days` to `Realm` in `zerver/models/realms.py` (data-model.md `Realm.can_create_api_tokens_group`, `Realm.can_approve_app_connections_group`, `Realm.api_token_max_lifetime_days`), registering the two groups in `Realm.REALM_PERMISSION_GROUP_SETTINGS` and the lifetime in `Realm.property_types`; generate and review `zerver/migrations/0820_realm_api_token_settings.py` (including setting the system-group defaults for existing realms)
- [X] T010 Make `can_approve_app_connections_group` owner-only in `update_realm` in `zerver/views/realm.py` next to `can_manage_billing_group` (research R13), and add the realm-settings defaults/doc entries required by `zerver/lib/event_types.py`, `zerver/lib/events.py` (`realm_*` initial state) and `zerver/openapi/zulip.yaml` (`PATCH /realm`, `POST /register`, `realm`/`update_dict` event) with a `Changes` note
- [X] T011 [P] Add `API_TOKEN_CREATED`, `API_TOKEN_CONNECTION_APPROVED`, `API_TOKEN_ACCESS_INCREASED`, `API_TOKEN_ROTATION_HOOK_CHANGED`, `API_TOKEN_REVOKED` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` (data-model.md §5)
- [X] T012 [P] Add the three new tables to `NON_EXPORTED_TABLES` with the credentials comment from research R16 in `zerver/lib/export.py`
- [X] T013 [P] Add `api_token: ApiToken | None = None` to `RequestNotes` in `zerver/lib/request.py` (research R3)
- [X] T014 Implement `access_user_by_api_token(request, email, token)` in `zerver/lib/api_tokens.py`: cached lookup by hash on `secret_hash` OR `previous_secret_hash` (data-model.md `ApiToken.secret_hash`, `ApiToken.previous_secret_hash`), then per-request checks against now of `revoked_at`, `expires_at`, `previous_secret_valid_until` and unclaimed state (data-model.md `ApiToken.revoked_at`, `ApiToken.expires_at`, `ApiToken.previous_secret_valid_until`; "Derived properties"), email equality with the token's user, realm/subdomain validation as for the Full access key, `settings.API_TOKENS_ENABLED`; every failure raises the same `InvalidAPIKeyError` as a wrong key (FR-008); add `flush_api_token_cache(token)` that clears both hash keys in `transaction.on_commit`
- [X] T015 Add the `zt_` prefix branch to `access_user_by_api_key` in `zerver/decorator.py` (research R1): legacy `has_api_key_format` path byte-for-byte unchanged; `zt_` values go to `access_user_by_api_token` and set `RequestNotes.api_token`; verify the branch is reached from `authenticated_rest_api_view`, `authenticated_uploads_api_view` and `webhook_view`
- [X] T016 Implement `@api_token_scope(*scopes)`, `@api_token_channel_limit_enforced`, `require_api_token_scope(request, scope)` and the `API_TOKEN_FORBIDDEN_VIEWS` registry in `zerver/lib/api_tokens.py` (research R4; attributes survive `functools.wraps`)
- [X] T017 Enforce scopes in `rest_dispatch` in `zerver/lib/rest.py` after authentication when `RequestNotes.api_token` is set (contracts/scope-catalog.md "Rules" 1–4): undeclared view or missing scope ⇒ `MissingScopeError`; channel-limited token (data-model.md `ApiToken.allowed_channel_ids`) on a view without `@api_token_channel_limit_enforced` ⇒ `MissingScopeError`; `HEAD` follows `GET`
- [X] T018 [P] Write foundational tests in `zerver/tests/test_api_tokens.py`: secret format/hash/last-four, `zt_` vs legacy key routing, wrong email, expired, revoked, unclaimed, previous-secret window, `API_TOKENS_ENABLED = False`, cache never extending validity (`time_machine`), and identical `INVALID_API_KEY` bodies for each (FR-005, FR-007, FR-008)
- [X] T019 [P] Write dispatcher tests in `zerver/tests/test_api_token_scopes.py` using a test-only view: undeclared ⇒ 403 `MISSING_SCOPE`, declared-but-missing ⇒ 403, declared-and-held ⇒ OK, channel-limited token on unmarked view ⇒ 403, Full access key and session unaffected (FR-009, FR-053)

**Checkpoint**: Tokens can be stored and authenticated, and every endpoint refuses them. Full access key behaviour is unchanged (`./tools/test-backend zerver.tests.test_decorators` passes).

---

## Phase 3: User Story 1 - Create a scoped personal token (Priority: P1) 🎯 MVP

**Goal**: Members (and bot owners) create, list, rename, rotate and revoke scoped, expiring tokens that work in scripts for exactly the declared scopes.

**Independent Test**: quickstart.md Scenario 1 — a `messages:read` token can fetch messages, is refused with `MISSING_SCOPE` when sending, is refused with `INVALID_API_KEY` after revocation, and the Full access key keeps working throughout.

### Tests for User Story 1

- [X] T020 [P] [US1] Extend `zerver/tests/test_api_tokens.py` with CRUD tests: create (secret returned once, never again in list/`GET /tokens/me`/logs), guest and non-member of `can_create_api_tokens_group` refused, 50-token human / 10-token bot limits, expiry choices and organization maximum (US1-AS1, AS5, AS6; FR-001, FR-002, FR-006, FR-011, FR-043), rename, shorten-only expiry, manual rotate with and without `revoke_previous_immediately`, revoke idempotency, management endpoints refused with a token (FR-010), Full access key regeneration not affecting tokens and vice versa (US1-AS7, FR-053), revocation on deactivate/password change/realm deactivation (D1, FR-040), receipt email content without the secret (FR-049), expiry reminders and lifetime-shortening emails
- [X] T021 [P] [US1] Extend `zerver/tests/test_api_token_scopes.py` with the URL-walking test over every `rest_path` handler in `zproject/urls.py` (declared or in `API_TOKEN_FORBIDDEN_VIEWS`), one behaviour test per scope in contracts/scope-catalog.md, `users:manage` held by a non-admin refused like the web app (US1-AS3), and event-type filtering on `POST /register` / `GET /events` (contracts/events.md item 1)
- [X] T022 [P] [US1] Extend `zerver/tests/test_openapi.py` (or the existing OpenAPI consistency helper it uses) to assert that each view's `@api_token_scope` declaration matches `x-required-token-scope` in `zerver/openapi/zulip.yaml`

### Implementation for User Story 1

- [X] T023 [US1] Create `zerver/actions/api_tokens.py` with `do_create_api_token` (validates data-model.md `ApiToken.name`, `ApiToken.scopes`, `ApiToken.kind`, `ApiToken.expires_at`; enforces the active-token cap under `select_for_update` on the user row and the creator rules from data-model.md §2 "Validation rules"; bounds expiry by data-model.md `Realm.api_token_max_lifetime_days`), `do_rename_api_token`, `do_shorten_api_token_expiry`, `do_change_api_token_scopes`, `do_revoke_api_token` (sets data-model.md `ApiToken.revoked_at`, `ApiToken.revoked_by`), and `revoke_all_tokens_owned_by(user)`; each writes an `ApiTokenEvent` (data-model.md `ApiTokenEvent.event_type`, `ApiTokenEvent.token_name`, `ApiTokenEvent.token_user`, `ApiTokenEvent.acting_user`, `ApiTokenEvent.extra_data` — no secrets), the security-relevant subset of `RealmAuditLog` rows (FR-048, data-model.md §5) and calls `flush_api_token_cache`
- [X] T024 [US1] Add `do_rotate_api_token(token, *, revoke_previous_immediately, acting_user)` in `zerver/actions/api_tokens.py`: moves data-model.md `ApiToken.secret_hash` to `ApiToken.previous_secret_hash` with `ApiToken.previous_secret_valid_until` = now+24h (or now), drops the oldest secret during an overlap, never changes `ApiToken.expires_at`, records `ROTATED` (contracts/rotation-hook.md "Overlap semantics"; D2)
- [X] T025 [US1] Create `zerver/views/api_tokens.py` with `GET /tokens/me` (`TokenScope.ANY`; 400 with Full access key/session), `GET /tokens` (own tokens and owned bots' tokens only; admin listing comes in US5), `POST /tokens` (including `user_id` for an owned bot, mirroring `regenerate_bot_api_key` ownership rules in `zerver/views/users.py`), `PATCH /tokens/{id}` (`name`, `scopes`, `expires_at` shorten-only), `POST /tokens/{id}/rotate`, `DELETE /tokens/{id}` (token's user), and the token-object serializer per contracts/rest-api.md "Token object"; register the management views in `API_TOKEN_FORBIDDEN_VIEWS`
- [X] T026 [US1] Add the `/tokens` routes to `zproject/urls.py` (`rest_path`, available under `/api/v1/` and `/json/`)
- [X] T027 [US1] Call `revoke_all_tokens_owned_by` inside the transactions of `do_deactivate_user` in `zerver/actions/users.py`, `do_change_password` in `zerver/actions/user_settings.py` and `do_deactivate_realm` in `zerver/actions/realm_settings.py`, leaving `do_regenerate_api_key` untouched (research R14; D1)
- [X] T028 [US1] Implement lowering of `api_token_max_lifetime_days` (data-model.md `Realm.api_token_max_lifetime_days`) as a side effect in `do_set_realm_property` in `zerver/actions/realm_settings.py`: shorten tokens whose data-model.md `ApiToken.expires_at` exceeds the new maximum from now, record `EXPIRY_SHORTENED`, enqueue `api_token_lifetime_shortened` emails
- [X] T029 [P] [US1] Add `@api_token_scope(TokenScope.MESSAGES_READ / MESSAGES_SEND / MESSAGES_MANAGE)` declarations per contracts/scope-catalog.md to `zerver/views/message_fetch.py`, `zerver/views/message_send.py`, `zerver/views/message_edit.py` (content edits `messages:send`; moves call `require_api_token_scope(request, TokenScope.MESSAGES_MANAGE)`), `zerver/views/message_flags.py`, `zerver/views/read_receipts.py`, `zerver/views/reactions.py`, `zerver/views/typing.py`, `zerver/views/submessage.py`
- [X] T030 [P] [US1] Add `channels:read` / `channels:manage` declarations per contracts/scope-catalog.md to `zerver/views/streams.py`, `zerver/views/user_topics.py`, `zerver/views/channel_folders.py`
- [X] T031 [P] [US1] Add `users:read` / `users:manage` declarations per contracts/scope-catalog.md to `zerver/views/users.py`, `zerver/views/user_groups.py`, `zerver/views/presence.py` (including the own-presence heartbeat, FR-014), `zerver/views/custom_profile_fields.py`, `zerver/views/invite.py`
- [X] T032 [P] [US1] Add `organization:manage` declarations per contracts/scope-catalog.md to `zerver/views/realm.py`, `zerver/views/realm_domains.py`, `zerver/views/realm_emoji.py` (`GET /realm/emoji` is `TokenScope.ANY`), `zerver/views/realm_linkifiers.py`, `zerver/views/realm_playgrounds.py`, `zerver/views/realm_icon.py`, `zerver/views/realm_logo.py`, and default-stream writes in `zerver/views/streams.py`
- [X] T033 [P] [US1] Add `uploads:read` / `messages:send` declarations per contracts/scope-catalog.md to `zerver/views/upload.py`, `zerver/views/thumbnail.py`, `zerver/views/attachments.py` (list only; delete is forbidden), and `messages:send` to the shared incoming-webhook view path (`webhook_view` in `zerver/decorator.py`)
- [X] T034 [US1] Register every remaining view listed in contracts/scope-catalog.md "Never available to tokens in the beta" in `API_TOKEN_FORBIDDEN_VIEWS` (bots, own-account settings, exports, push/devices, calls, drafts, scheduled messages, reminders, alert words, etc.) in `zerver/lib/api_tokens.py`, until the URL-walking test in T021 passes with no unclassified route
- [X] T035 [US1] Add `EVENT_TYPE_REQUIRED_SCOPE` (contracts/events.md item 1) to `zerver/lib/api_tokens.py`; declare `POST /register` in `zerver/views/events_register.py` and `GET`/`DELETE /events` in `zerver/tornado/views.py` as `TokenScope.ANY`; intersect `event_types`/`fetch_event_types` with the token's scopes in `zerver/lib/events.py`; add `api_token_id` and `api_token_scopes` to `ClientDescriptor` (data-model.md `ClientDescriptor.api_token_id`, `ClientDescriptor.api_token_scopes`) with `to_dict`/`from_dict` and the `load_event_queues` compatibility shim in `zerver/tornado/event_queue.py`; add a test that every event type in `zerver/lib/event_types.py` has a mapping
- [X] T036 [US1] Add usage sampling in `zerver/lib/api_tokens.py` (cache key per token/endpoint/hour, enqueue `api_token_used` to `deferred_work`, research R11) called from `rest_dispatch` in `zerver/lib/rest.py`, and the `api_token_used` handler in `zerver/worker/deferred_work.py` that writes a `USED` event (data-model.md `ApiTokenEvent.endpoint`, `ApiTokenEvent.ip_address`) and bumps data-model.md `ApiToken.last_used_at`
- [X] T037 [P] [US1] Create `templates/zerver/emails/api_token_receipt.{subject.txt,html,txt}` (FR-049; `zuliprc` template with `key=<paste your token here>`), `templates/zerver/emails/api_token_expiry_reminder.{subject.txt,html,txt}` (FR-050) and `templates/zerver/emails/api_token_lifetime_shortened.{subject.txt,html,txt}`, and send the receipt from `do_create_api_token` in `zerver/actions/api_tokens.py`
- [X] T038 [US1] Create `zerver/management/commands/process_api_token_schedule.py` (D6) that sends 7-day and 1-day expiry reminders idempotently (data-model.md `ApiToken.expiry_reminder_7d_sent_at`, `ApiToken.expiry_reminder_1d_sent_at`; skipped for rotations) and deletes `USED` events older than 90 days (data-model.md §4 "Retention"), with tests in `zerver/tests/test_api_tokens.py`
- [X] T039 [US1] Add `zulip::cron { 'process-api-token-schedule': ... }` every 5 minutes in `puppet/zulip/manifests/app_frontend_once.pp`, following `promote-new-full-members`
- [X] T040 [US1] Return `api_tokens_enabled` from `GET /server_settings` in `zerver/views/auth.py` and from `POST /register` in `zerver/lib/events.py` (contracts/rest-api.md "Organization settings")
- [X] T041 [US1] Document `GET /tokens/me`, `GET/POST /tokens`, `PATCH/DELETE /tokens/{id}`, `POST /tokens/{id}/rotate`, `x-required-token-scope` on every declared endpoint, the `MISSING_SCOPE` error and `api_tokens_enabled` in `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).`, and create `api_docs/unmerged.d/ZF-<random>.md` per `.claude/rules/api-changelog.md`
- [X] T042 [P] [US1] Create `api_docs/api-tokens.md` (tokens and scopes sections), add it to `api_docs/sidebar_index.md`, explain Full access key vs tokens in `api_docs/api-keys.md`, and add `MISSING_SCOPE` to `api_docs/rest-error-handling.md`
- [X] T043 [P] [US1] Create `web/src/api_token_scopes.ts` with translatable plain-word descriptions from contracts/scope-catalog.md "Plain-word descriptions" (FR-013)
- [X] T044 [US1] Create `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens_settings.hbs`, `web/templates/settings/api_token_create_modal.hbs`, `web/templates/settings/api_token_secret_modal.hbs` for **Settings → Personal → API tokens & apps**: token list (name, scopes, last four, expiry, last used), **New token** modal (name per data-model.md `ApiToken.name`, scopes, expiry options bounded by `realm_api_token_max_lifetime_days`, bot picker), secret shown once with **Copy** and **Download zuliprc**, rename, rotate (with "Revoke old secret immediately"), revoke; hidden for guests, non-members of the group, or when `api_tokens_enabled` is false
- [X] T045 [US1] Wire the new section into `web/src/settings_sections.ts`, `web/src/settings.ts` and the personal settings sidebar template, and rename the existing key's label to "Full access key" in `web/templates/settings/account_settings.hbs`/`web/src/settings_account.ts` without changing its behaviour
- [X] T046 [US1] Add `can_create_api_tokens_group` and `api_token_max_lifetime_days` controls in `web/templates/settings/organization_permissions_admin.hbs` and `web/src/settings_org.ts` / `web/src/settings_components.ts` (data-model.md `Realm.can_create_api_tokens_group`, `Realm.api_token_max_lifetime_days`) with realm-state typing in `web/src/state_data.ts`
- [X] T047 [P] [US1] Add node tests in `web/tests/settings_api_tokens.test.cjs` and update `web/tests/settings_org.test.cjs` for the new realm settings
- [X] T048 [P] [US1] Write help center articles `starlight_help/src/content/docs/manage-api-tokens.mdx` and `starlight_help/src/content/docs/restrict-api-token-creation.mdx` per `docs/documentation/helpcenter.md`, and register them in the help center sidebar
- [X] T049 [US1] Run `/visual-test` on the personal section, creation modal and secret modal (light/dark, narrow widths, 60-character name) and fix issues in `web/styles/settings.css`

**Checkpoint**: User Story 1 is fully functional and testable on its own (quickstart Scenario 1).

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: A channel-limited token reads and sends only in its listed channels on every content path, never sees DMs, including on event queues registered without a narrow.

**Independent Test**: quickstart.md Scenario 2 — with a token limited to Denmark, history, single fetch, edit history, read receipts, search, narrow matching, event queues, uploads and sending all exclude other channels and DMs; emptying the list stops the open queue at once.

### Tests for User Story 2

- [X] T050 [P] [US2] Create `zerver/tests/test_api_token_channel_limits.py` covering every path in FR-016: `GET /messages` without narrow, `GET /messages/{id}`, `/history`, `/read_receipts`, `matches_narrow`, search, flags, reactions, edits, moves (source and destination), deletes, `mark_stream_as_read`/`mark_topic_as_read`, sending to unlisted channels and DMs, webhooks targeting unlisted channels and DM fallbacks, `GET /user_uploads` for files only shared elsewhere, `channels:read` responses filtered, empty list ⇒ nothing (FR-019), inaccessible channel at create refused (US2-AS7), user losing channel access (US2-AS8), channel archived removed from lists, expiry at a set date (US2-AS9)
- [X] T051 [P] [US2] Extend `zerver/tests/test_event_queue.py` and `zerver/tests/test_events.py` for channel-limited queues: DM and unlisted-channel events dropped, events without `stream_id` dropped, initial state filtered, `api_token_update` notice updating the list on open queues and deleting queues on revocation, descriptor serialization round-trip

### Implementation for User Story 2

- [X] T052 [US2] Accept `allowed_channel_ids` on create and edit in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py` (data-model.md `ApiToken.allowed_channel_ids`; task-specific narrowing from contracts/rest-api.md: `PATCH` with `null` is refused), validating each id with `access_stream_by_id` read semantics (US2-AS7), recording `SCOPES_CHANGED` and `API_TOKEN_ACCESS_INCREASED` when channels are added, flushing the cache
- [X] T053 [US2] Add `get_api_token_access(request) -> ApiTokenAccess | None` in `zerver/lib/api_tokens.py`, plus helpers `channel_allowed(access, stream_id)` and `recipient_ids_for_allowed_channels(access)` (data-model.md `ApiToken.allowed_channel_ids`)
- [X] T054 [US2] Add the server-side channel condition (listed channels' recipients, no DMs) in `fetch_messages`/`add_narrow_conditions` in `zerver/lib/narrow.py`, independent of the client narrow (research R6)
- [X] T055 [US2] Add an optional `api_token_access` argument to `access_message`, `access_message_and_usermessage`, `bulk_access_messages` and `has_message_access` in `zerver/lib/message.py`, raising the same "Invalid message(s)" error as a nonexistent message (US2-AS2), and pass it from `zerver/views/message_fetch.py`, `zerver/views/message_edit.py`, `zerver/views/read_receipts.py`, `zerver/views/reactions.py`, `zerver/views/message_flags.py`, `zerver/views/submessage.py`
- [X] T056 [US2] Restrict `validate_attachment_request` in `zerver/lib/attachments.py` for channel-limited tokens to messages in listed channels the user can access (never owner-of-upload or DMs) and pass the access from `zerver/views/upload.py` and `zerver/views/thumbnail.py` (US2-AS5)
- [X] T057 [US2] Refuse DMs and unlisted channels before `check_send_message` in `send_message_backend` in `zerver/views/message_send.py`, channel typing only in `zerver/views/typing.py`, and in `check_send_webhook_message` in `zerver/lib/webhooks/common.py` including DM-to-owner fallbacks (US2-AS4; spec Edge Case "Incoming webhook URLs")
- [X] T058 [US2] Filter `channels:read` responses to listed channels in `zerver/views/streams.py` and `zerver/views/user_topics.py`; enforce listed channel for `mark_stream_as_read`/`mark_topic_as_read` in `zerver/views/message_flags.py` and for moves/`delete_topic` in `zerver/views/message_edit.py` / `zerver/views/streams.py`
- [X] T059 [US2] Mark every view marked "CL ✔" in contracts/scope-catalog.md with `@api_token_channel_limit_enforced` (in the view files touched by T054–T058 plus `zerver/views/users.py`, `zerver/views/presence.py`, `zerver/views/events_register.py`, `zerver/tornado/views.py`, `zerver/views/api_tokens.py` for `GET /tokens/me`), and extend the URL-walking test in `zerver/tests/test_api_token_scopes.py` to list CL views explicitly
- [X] T060 [US2] Add `api_token_allowed_channel_ids` to `ClientDescriptor` (data-model.md `ClientDescriptor.api_token_allowed_channel_ids`) with `to_dict`/`from_dict`/`load_event_queues` shim, the channel filter in `accepts_event`, and handling of the internal `api_token_update` notice in `process_notification` in `zerver/tornado/event_queue.py` (contracts/events.md item 2)
- [X] T061 [US2] Send `api_token_update` notices on channel-list changes and on revocation (queues deleted) via `transaction.on_commit` from `zerver/actions/api_tokens.py` (FR-018, FR-041)
- [X] T062 [US2] Filter initial state for channel-limited queues in `fetch_initial_state_data` in `zerver/lib/events.py`: `unread_msgs` channel section only, `recent_private_conversations`/`drafts`/`scheduled_messages`/`starred_messages` empty, `subscriptions`/`unsubscribed`/`never_subscribed` filtered (contracts/events.md item 2)
- [X] T063 [US2] Remove archived channels from all token lists in the realm in `do_deactivate_stream` in `zerver/actions/streams.py` (data-model.md `ApiToken.allowed_channel_ids`; a list that becomes empty stays `[]`, not `NULL`), sending `api_token_update` notices
- [X] T064 [US2] Document `allowed_channel_ids` on `POST/PATCH /tokens` and in `GET /tokens/me`, and channel-limited behaviour of `GET /messages`, `POST /register` and `GET /events`, in `zerver/openapi/zulip.yaml`; add a "Channel-limited tokens" section to `api_docs/api-tokens.md` and update the `api_docs/unmerged.d/ZF-<random>.md` entry
- [X] T065 [US2] Add the channel picker (only channels the user can access) and channel display to the creation/edit UI in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_token_create_modal.hbs`, with node tests in `web/tests/settings_api_tokens.test.cjs`
- [X] T066 [P] [US2] Add a "Limit a token to specific channels" section to `starlight_help/src/content/docs/manage-api-tokens.mdx`
- [X] T067 [US2] Run `/visual-test` on the channel picker (many channels, long names, light/dark) and fix issues in `web/styles/settings.css`

**Checkpoint**: User Stories 1 and 2 both work independently (quickstart Scenarios 1–2).

---

## Phase 5: User Story 3 - Connect an app without copying keys (Priority: P2)

**Goal**: An app starts an unauthenticated request, the user clicks **Connect** on a server-rendered screen, and the app claims its token exactly once.

**Independent Test**: quickstart.md Scenario 3 steps 1–4 and 6 — start, open, Connect, claim once then `claimed`; wrong poll secret gives an identical 404; stale version refused; unclaimed after 1 hour ⇒ `expired`.

### Tests for User Story 3

- [X] T068 [P] [US3] Create `zerver/tests/test_api_token_connections.py` covering US3-AS1–AS7: start (unauthenticated, tokens disabled, invalid app names incl. >60 chars/empty/markup, scopes, unknown channel ids giving one uniform error), claim states, wrong secret vs unknown id identical, concurrent claims (one receives the secret), requester binding ("being reviewed by someone else"), self-approve only within own access, stale `version` (bumped directly in the test, D4) ⇒ `REQUEST_CHANGED`, decline, 24-hour pending expiry and 1-hour unclaimed revocation at read time and via `process_api_token_schedule`, per-IP/per-realm rate limits and the 100 open-request cap, Connected apps listing for requester and token's user (FR-032)

### Implementation for User Story 3

- [X] T069 [P] [US3] Add `api_token_requests_by_ip` and `api_token_requests_by_realm` `RateLimitedObject` domains in `zerver/lib/rate_limiter.py` and their rules in `RATE_LIMITING_RULES` in `zproject/default_settings.py` (FR-021)
- [X] T070 [US3] Add connection-request actions to `zerver/actions/api_tokens.py`: `do_create_connection_request` (validates data-model.md `ApiTokenConnectionRequest.app_name`, `.scopes`, `.allowed_channel_ids`, `.requested_expiry_days`, `.rotation_hook_url`; sets `.poll_secret_hash`, `.public_id`, `.source_ip`; enforces the open-request cap from data-model.md §3 "Validation rules"; records `REQUESTED`), `do_bind_requester` (data-model.md `ApiTokenConnectionRequest.requester`), `do_connect_request` (version match on data-model.md `ApiTokenConnectionRequest.version`; requester holds every scope/channel; creates an unclaimed `CONNECTION` token per data-model.md `ApiToken.kind`, `ApiToken.secret_hash` NULL, `ApiToken.requested_by`; sets `.approver`, `.decided_by`, `.date_approved`, `.issued_token`; expiry clamped to data-model.md `Realm.api_token_max_lifetime_days`), `do_decline_request`, and `do_claim_request` (under `select_for_update`; generates the secret at claim time; transitions per data-model.md §3 "State transitions" and `ApiTokenConnectionRequest.status`; records `CLAIMED`; sends the receipt email)
- [X] T071 [US3] Add read-time effective-status computation (pending >24h ⇒ `expired`; approved and unclaimed >1h ⇒ token revoked and `expired`) used by claims and screens, in `zerver/actions/api_tokens.py` (FR-022)
- [X] T072 [US3] Add views in `zerver/views/api_tokens.py`: unauthenticated `POST /api_token_requests` (realm from subdomain, rate limited, refused when `API_TOKENS_ENABLED` is false), unauthenticated `POST /api_token_requests/{id}/claim` (identical 404 for wrong secret/unknown id), session-only `POST /api_token_requests/{id}/connect` and `/decline` taking `version`, all per contracts/rest-api.md "Connection requests"; register authenticated ones in `API_TOKEN_FORBIDDEN_VIEWS`
- [X] T073 [US3] Add the `/connect-app/<request_id>` page view behind `zulip_login_required` in `zerver/views/api_tokens.py` and route it, plus the `/api_token_requests` routes (unauthenticated ones following the `server_settings` pattern), in `zproject/urls.py`
- [X] T074 [US3] Create `templates/zerver/connect_app.html` (escaped app name with "not verified by Zulip" warning, plain-word scopes, channels, expiry, hook URL, "will act as you", **Connect** / **Decline** posting `version` with CSRF; "being reviewed by someone else" and terminal-state pages) and minimal styles in `web/styles/portico/portico_modals.css` or a new portico stylesheet; share scope descriptions with `web/src/api_token_scopes.ts` via a Python-side translatable table in `zerver/lib/api_tokens.py`
- [X] T075 [US3] Extend `zerver/management/commands/process_api_token_schedule.py` to mark pending requests older than 24 hours `EXPIRED` and revoke tokens unclaimed 1 hour after data-model.md `ApiTokenConnectionRequest.date_approved` (D6)
- [X] T076 [US3] Include connections the viewer requested in `GET /tokens` in `zerver/views/api_tokens.py` with `requested_by_user_id`/`approved_by_user_id`, and allow the requester to `DELETE` (disconnect) them (FR-032, FR-039)
- [X] T077 [US3] Document `POST /api_token_requests`, `POST /api_token_requests/{id}/claim`, `/connect`, `/decline`, `REQUEST_CHANGED`, and the `/connect-app/<id>` flow in `zerver/openapi/zulip.yaml` and a "Connecting apps" section of `api_docs/api-tokens.md`; update `api_docs/unmerged.d/ZF-<random>.md`
- [X] T078 [US3] Add the **Connected apps** list (with **Disconnect**) to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens_settings.hbs`, with node tests in `web/tests/settings_api_tokens.test.cjs`
- [X] T079 [P] [US3] Write `starlight_help/src/content/docs/connect-an-app.mdx` and register it in the help center sidebar
- [X] T080 [US3] Run `/visual-test` on the connect screen (logged-out redirect, 60-character app name, markup in the name, light/dark, narrow widths) and the Connected apps list

**Checkpoint**: Self-service app connection works end to end (quickstart Scenario 3 steps 1–4, 6).

---

## Phase 6: User Story 4 - Ask an administrator for access I don't have (Priority: P2)

**Goal**: Requests beyond the requester's access go to approvers, who approve only what they personally hold; the token acts as the approver and the requester can only see and disconnect it.

**Independent Test**: quickstart.md Scenario 3 step 5 — Hamlet requests a private channel he is not in, Iago approves from **Requests**, the token acts as Iago and is limited to that channel, Hamlet sees "approved by Iago" and can disconnect but not rotate or edit.

### Tests for User Story 4

- [X] T081 [US4] Extend `zerver/tests/test_api_token_connections.py` with US4-AS1–AS7: "Needs approval" marking and no self-approval, one Notification Bot DM per approver per request with escaped app name, approver missing access cannot approve, approval creates an approver-owned token with `requested_by`/`approved_by`, requester `can_edit: false` and refused on rotate/edit/test delivery but allowed to disconnect (FR-028), stale approval refused, decline DMs, guests never approve (FR-043), owner-only change of `can_approve_app_connections_group`

### Implementation for User Story 4

- [X] T082 [US4] Add `do_ask_admin` (version match; moves data-model.md `ApiTokenConnectionRequest.status` to `NEEDS_APPROVAL`; DMs approvers once, guarded by data-model.md `ApiTokenConnectionRequest.approvers_notified_at`) and `do_approve_request` (approver in data-model.md `Realm.can_approve_app_connections_group`, not a guest, holds all requested access; token's user = approver, data-model.md `ApiToken.requested_by`, `ApiToken.approved_by`; records `APPROVED` and `API_TOKEN_CONNECTION_APPROVED`) in `zerver/actions/api_tokens.py`; extend `do_decline_request` to approvers
- [X] T083 [US4] Add the Notification Bot DMs from contracts/events.md "Notification Bot direct messages" (ask_admin, approved, declined) using `internal_send_private_message` in `zerver/actions/api_tokens.py`, rendering app-supplied text with an escaping helper in `zerver/lib/api_tokens.py` so no markdown, mentions, links or emoji render (FR-051)
- [X] T084 [US4] Add `GET /api_token_requests` (approvers: realm `needs_approval`; others: own; per-viewer `missing_scopes`/`missing_channel_ids`), `POST /api_token_requests/{id}/ask_admin` and `/approve` to `zerver/views/api_tokens.py` and `zproject/urls.py`, all in `API_TOKEN_FORBIDDEN_VIEWS`
- [X] T085 [US4] Enforce FR-028 in `zerver/views/api_tokens.py`: compute `can_edit` (false for requesters of approver-owned connections and for admins viewing others' tokens), refuse `PATCH`/`rotate` for non-owners, allow `DELETE` for requesters
- [X] T086 [US4] Update `templates/zerver/connect_app.html` and its view to mark **Needs approval** items and show **Ask an administrator** instead of **Connect** (US4-AS1)
- [X] T087 [US4] Document `GET /api_token_requests`, `/ask_admin`, `/approve` and `can_approve_app_connections_group` in `zerver/openapi/zulip.yaml` and `api_docs/api-tokens.md`; update `api_docs/unmerged.d/ZF-<random>.md`
- [X] T088 [US4] Add the **Requests** tab (app, requester, scopes, channels, expiry, hook URL, "will act as you", items you cannot grant marked, **Approve**/**Decline** with `version`) and the "approved by <name>" label on Connected apps in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_token_requests.hbs`, with node tests in `web/tests/settings_api_tokens.test.cjs`
- [X] T089 [US4] Add the `can_approve_app_connections_group` control (owners only) in `web/templates/settings/organization_permissions_admin.hbs` and `web/src/settings_org.ts` (data-model.md `Realm.can_approve_app_connections_group`)
- [X] T090 [P] [US4] Write `starlight_help/src/content/docs/approve-app-connections.mdx` and add an "Ask an administrator" section to `starlight_help/src/content/docs/connect-an-app.mdx`
- [X] T091 [US4] Run `/visual-test` on the Requests tab and the Needs-approval connect screen (light/dark, narrow widths, long names)

**Checkpoint**: Administrator approval works (quickstart Scenario 3 step 5).

---

## Phase 7: User Story 5 - Administrator visibility and revocation (Priority: P2)

**Goal**: Administrators see and revoke every token and connection, with an Activity log; history survives revocation.

**Independent Test**: quickstart.md Scenario 4 — Iago lists everyone's tokens, opens Activity, revokes one (refused next request, `API_TOKEN_REVOKED` audit row with Iago acting), deactivates Hamlet (Hamlet-owned tokens fail, requested-only tokens stay visible).

### Tests for User Story 5

- [X] T092 [US5] Extend `zerver/tests/test_api_tokens.py` with US5-AS1–AS6: admin list across users with `user_id` filter, non-admin visibility limits (US5-AS2), admin revoke with audit row and cache flush (also with a warm cache), Activity endpoint content and permissions, `include_revoked` 30-day window and connections hidden immediately, lifecycle events surviving token deletion (data-model.md `ApiTokenEvent.token` SET_NULL), requested-only tokens unaffected by requester deactivation

### Implementation for User Story 5

- [X] T093 [US5] Extend `GET /tokens` in `zerver/views/api_tokens.py` for administrators (all realm tokens; `user_id` for any realm user; bot owners for their bots) and `include_revoked` (connections hidden once revoked, other kinds for 30 days after data-model.md `ApiToken.revoked_at`) (FR-045, FR-047)
- [X] T094 [US5] Allow administrators to `DELETE /tokens/{id}` for any realm token in `zerver/views/api_tokens.py`, with `do_revoke_api_token` recording the administrator as data-model.md `ApiToken.revoked_by` and `ApiTokenEvent.acting_user`, and an `API_TOKEN_REVOKED` audit row when the actor is not the token's user (FR-048)
- [X] T095 [US5] Add `GET /tokens/{id}/activity` with `anchor`/`num_events` paging in `zerver/views/api_tokens.py` and `zproject/urls.py` (admins; token's user for own tokens), serializing data-model.md `ApiTokenEvent.event_type`, `.event_time`, `.acting_user`, `.ip_address`, `.endpoint`, `.extra_data`
- [X] T096 [US5] Document admin listing, `include_revoked` and `GET /tokens/{id}/activity` in `zerver/openapi/zulip.yaml`; update `api_docs/unmerged.d/ZF-<random>.md`
- [X] T097 [US5] Create `web/src/settings_org_api_tokens.ts` and `web/templates/settings/org_api_tokens_admin.hbs` for **Organization settings → API tokens & apps** (all tokens/connections with kind, token's user, requester, approver, scopes, channels, expiry, last used, **Revoke**, **Activity** tab), wiring in `web/src/admin.ts` and `web/src/settings_sections.ts`, with node tests in `web/tests/settings_org_api_tokens.test.cjs`
- [X] T098 [US5] Show a user's tokens and connections to administrators in the user profile modal in `web/src/user_profile.ts` and its template under `web/templates/`
- [X] T099 [P] [US5] Add an administrator section to `starlight_help/src/content/docs/manage-api-tokens.mdx` and cross-link from `starlight_help/src/content/docs/view-all-bots-in-your-organization.mdx` and `starlight_help/src/content/docs/manage-a-bot.mdx`
- [X] T100 [US5] Run `/visual-test` on the organization section, Activity tab and profile view (light/dark, narrow widths, many tokens)

**Checkpoint**: Administrator visibility and revocation work (quickstart Scenario 4).

---

## Phase 8: User Story 6 - Automatic rotation delivered to a secret store (Priority: P3)

**Goal**: Tokens rotate every N days and the new secret is POSTed, HMAC-signed, to an `https` hook through Smokescreen, with 24-hour overlap, retries and failure DMs.

**Independent Test**: quickstart.md Scenario 5 — enable rotation with a hook, force a due rotation, verify signature and 24-hour overlap; make the hook fail/redirect and verify retries and the final DM; `http://` and disallowed destinations refused.

### Tests for User Story 6

- [X] T101 [P] [US6] Create `zerver/tests/test_api_token_rotation.py` (mocking with `responses`, `time_machine`) covering US6-AS1–AS7: payload fields and `X-Zulip-Signature`, overlap and second rotation dropping the oldest secret, commit-on-delivery (failure leaves the old secret current), retry offsets +5/+15/+30/+30/+40 minutes and the DM after the last failure, non-`https` refused, Smokescreen denial ⇒ `destination_not_allowed`, redirect not followed, timeout, test delivery reporting status only, signing secret shown once, rotation never extending `expires_at` and no rotation scheduled past expiry, no expiry reminders for rotations

### Implementation for User Story 6

- [X] T102 [US6] Create `zerver/lib/api_token_hooks.py`: build the payload per contracts/rotation-hook.md "Request sent by Zulip", sign with HMAC-SHA256 using data-model.md `ApiToken.rotation_signing_secret`, POST via `OutgoingSession(role="api_token_rotation_hook", timeout=10)` with `allow_redirects=False`, and map results to `delivered`/`status_code`/error category (never response bodies or headers, FR-037)
- [X] T103 [US6] Extend `PATCH /tokens/{id}` handling in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py` for data-model.md `ApiToken.rotation_interval_days`, `ApiToken.rotation_hook_url` (`""` clears), generating data-model.md `ApiToken.rotation_signing_secret` once and returning it, setting data-model.md `ApiToken.next_rotation_at`, recording `HOOK_CHANGED` and `API_TOKEN_ROTATION_HOOK_CHANGED`; allow the same fields on `POST /tokens`
- [X] T104 [US6] Add `do_run_scheduled_rotation(token)` in `zerver/actions/api_tokens.py`: commit-on-delivery (research R9), success resets data-model.md `ApiToken.rotation_failed_attempts` and records `HOOK_DELIVERED` + `ROTATED` (actor NULL, no audit-log row); failure increments the counter, reschedules data-model.md `ApiToken.next_rotation_at` at the retry offsets, and after the 5th retry records `HOOK_FAILED`, sends the "rotation failed" Notification Bot DM from contracts/events.md and resets to the next regular interval
- [X] T105 [US6] Deliver to the hook best-effort (not gating the rotation) from `do_rotate_api_token` in `zerver/actions/api_tokens.py` when a hook is set (research R9)
- [X] T106 [US6] Add `POST /tokens/{id}/test_delivery` (token's user only; `zt_test_` placeholder) in `zerver/views/api_tokens.py` and `zproject/urls.py`, in `API_TOKEN_FORBIDDEN_VIEWS`
- [X] T107 [US6] Extend `zerver/management/commands/process_api_token_schedule.py` to run due rotations and retries (partial index on data-model.md `ApiToken.next_rotation_at`) (D6)
- [X] T108 [US6] Show a connection request's data-model.md `ApiTokenConnectionRequest.rotation_hook_url` on the connect/approval screens and apply it to the token only on approval in `zerver/actions/api_tokens.py` and `templates/zerver/connect_app.html` (FR-038)
- [X] T109 [US6] Document rotation fields, `signing_secret`, `POST /tokens/{id}/test_delivery` and the hook payload/signature in `zerver/openapi/zulip.yaml` and a "Rotation hooks" section of `api_docs/api-tokens.md` (with a signature-verification example); update `api_docs/unmerged.d/ZF-<random>.md`
- [X] T110 [P] [US6] Document `API_TOKENS_ENABLED` and allowlisting a secret store through `[http_proxy] allow_addresses`/`allow_ranges` in `docs/production/system-configuration.md` and `docs/production/deployment.md`
- [X] T111 [US6] Add rotation settings (hook URL first, then interval 1–90 days), signing-secret-once modal, **Send test delivery** with result and the `destination_not_allowed` hint, and the "Revoke old secret immediately" choice to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_token_rotation_modal.hbs`, with node tests in `web/tests/settings_api_tokens.test.cjs`
- [X] T112 [P] [US6] Add a "Rotate tokens automatically" section to `starlight_help/src/content/docs/manage-api-tokens.mdx`
- [X] T113 [US6] Run `/visual-test` on the rotation modal and test-delivery results (success, failure, destination not allowed; light/dark)

**Checkpoint**: Automatic rotation works (quickstart Scenario 5).

---

## Phase 9: User Story 7 - Apps that grow (Priority: P3)

**Goal**: Apps modify pending requests (invalidating earlier reviews) and upgrade existing connections while keeping their secret.

**Independent Test**: Patch a pending request and confirm the screen shows the new content and stale approvals are refused; send an upgrade with the connection's current token and confirm the same secret gains the new scope after approval.

### Tests for User Story 7

- [X] T114 [US7] Extend `zerver/tests/test_api_token_connections.py` with US7-AS1–AS4 and US4-AS6: patch advances version and returns `needs_approval` to `pending`, patch refused in terminal states and with a wrong poll secret, upgrade without/with an invalid `upgrade_token` refused (`401 INVALID_API_KEY`), upgrade approval by the token's user (self) or an approver holding the combined access changes scopes/channels without changing the secret, records `SCOPES_CHANGED` and `API_TOKEN_ACCESS_INCREASED`, sends an `api_token_update` notice, and claim returns `approved` with `token_id` and no secret

### Implementation for User Story 7

- [X] T115 [US7] Add `do_modify_connection_request` in `zerver/actions/api_tokens.py` (only while data-model.md `ApiTokenConnectionRequest.status` is `PENDING`/`NEEDS_APPROVAL`; increments data-model.md `ApiTokenConnectionRequest.version`; `NEEDS_APPROVAL` → `PENDING`; keeps data-model.md `ApiTokenConnectionRequest.approvers_notified_at` so approvers still get at most one DM per request (D8)) and the unauthenticated `PATCH /api_token_requests/{id}` view in `zerver/views/api_tokens.py` and `zproject/urls.py`
- [X] T116 [US7] Accept `upgrade_token` on `POST /api_token_requests` in `zerver/views/api_tokens.py`, resolving it with `access_user_by_api_token` to an active `CONNECTION` token in the realm (data-model.md `ApiTokenConnectionRequest.upgrade_of`), and in `do_connect_request`/`do_approve_request` in `zerver/actions/api_tokens.py` apply the combined access to the existing token, keep its secret, and move the request straight to `CLAIMED` (data-model.md §3 "State transitions")
- [X] T117 [US7] Show the current vs requested access for upgrades on `templates/zerver/connect_app.html` and the Requests tab in `web/src/settings_api_tokens.ts`
- [X] T118 [US7] Document `PATCH /api_token_requests/{id}`, `upgrade_token` and `upgrade_of_token_id` in `zerver/openapi/zulip.yaml` and `api_docs/api-tokens.md`; update `api_docs/unmerged.d/ZF-<random>.md`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification and review readiness.

- [X] T119 [P] Audit every new log, error message, email, notification and Sentry context in `zerver/lib/api_tokens.py`, `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py` and `zerver/lib/api_token_hooks.py` to confirm no secret, poll secret or signing secret can be emitted (FR-006), and that request logging in `zerver/middleware.py` does not record `api_key=zt_…` query parameters or `upgrade_token`/`poll_secret` values
- [X] T120 [P] Run `./tools/test-backend --coverage` for the five new modules and fix gaps with the `/fix-backend-coverage` skill in `zerver/tests/`
- [X] T121 Run the full `./tools/test-backend`, `./tools/test-js-with-node` and `./tools/lint` (SC-005), and the performance check that token-authenticated `GET /messages` stays within 5% median latency of the Full access key (SC-008) using `zerver/tests/test_api_tokens.py` query-count assertions
- [X] T122 Walk through every scenario in `specs/001-api-tokens-connected-apps/quickstart.md` in the development environment
- [X] T123 Arrange the work into the commit series from research R17 (models+migrations, auth+scope enforcement, US1, channel limits, connections, approvals, admin, rotation, growth), each passing lint/tests on its own, using the `/commit-message` skill
- [X] T124 Run the `/self-review` skill checklist (`.claude/skills/self-review/SKILL.md`) and flag for maintainers the "When to Pause" items recorded in plan.md "Complexity Tracking" (auth change, migrations, multiple subsystems)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational. Provides `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, scope declarations, the periodic command and the personal settings UI that later stories extend.
- **US2 (Phase 4)**: Depends on Foundational and US1 (create/edit actions and views, scope declarations, `ClientDescriptor` token fields).
- **US3 (Phase 5)**: Depends on US1 (token actions, receipt email, periodic command, settings UI). Uses US2 enforcement when a request lists channels, but its independent test also works with requests without channels.
- **US4 (Phase 6)**: Depends on US3 (requests, connect screen).
- **US5 (Phase 7)**: Depends on US1; independent of US2–US4 (admin views show connection fields when present).
- **US6 (Phase 8)**: Depends on US1 (manual rotation, periodic command). T108 depends on US3.
- **US7 (Phase 9)**: Depends on US3 and US4 (approval paths).
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─→ US2
                            ├─→ US3 ─→ US4 ─→ US7
                            ├─→ US5
                            └─→ US6 (T108 also needs US3)
```

### Within Each User Story

- Tests are written alongside the implementation and committed with it (AGENTS.md); they must fail without the implementation.
- Actions (`zerver/actions/api_tokens.py`) before views, views before routes, routes before OpenAPI docs, API before web UI, web UI before visual tests.
- Tasks touching `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, `web/src/settings_api_tokens.ts` or `zerver/tests/test_api_token_connections.py` are sequential within and across stories.

### Parallel Opportunities

- Setup: T002, T003.
- Foundational: T011, T012, T013 in parallel with T004–T010; T018 and T019 in parallel once T014–T017 are done.
- US1: T020–T022 in parallel; scope declarations T029–T033 in parallel (different view files); T037, T042, T043, T047, T048 in parallel with the backend chain.
- US2: T050 and T051 in parallel; T054, T056, T057 touch different files and can proceed in parallel after T053.
- After US1, US2, US3, US5 and US6 can be staffed in parallel (with care on shared files listed above).

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T020 CRUD/limits/expiry/revocation tests in zerver/tests/test_api_tokens.py"
Task: "T021 URL-walking and per-scope tests in zerver/tests/test_api_token_scopes.py"
Task: "T022 scope declaration vs x-required-token-scope test in zerver/tests/test_openapi.py"

# Scope declarations across view files together:
Task: "T029 messages:* declarations in zerver/views/message_*.py, reactions.py, typing.py, ..."
Task: "T030 channels:* declarations in zerver/views/streams.py, user_topics.py, channel_folders.py"
Task: "T031 users:* declarations in zerver/views/users.py, user_groups.py, presence.py, ..."
Task: "T032 organization:manage declarations in zerver/views/realm*.py"
Task: "T033 uploads:read declarations in zerver/views/upload.py, thumbnail.py, attachments.py"
```

## Parallel Example: User Story 2

```bash
Task: "T054 channel condition in zerver/lib/narrow.py"
Task: "T056 channel limit in validate_attachment_request in zerver/lib/attachments.py"
Task: "T057 send refusal in zerver/views/message_send.py and zerver/lib/webhooks/common.py"
```

## Parallel Example: User Stories 5 and 6 (after US1)

```bash
Task: "T093–T095 admin listing, revocation and Activity in zerver/views/api_tokens.py"   # sequential with other api_tokens.py work
Task: "T102 hook delivery in zerver/lib/api_token_hooks.py"                               # new file, independent
Task: "T110 production docs in docs/production/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: quickstart Scenario 1 and the full backend suite (SC-005).
5. Open for maintainer review as the first reviewable series.

### Incremental Delivery

1. Setup + Foundational → tokens authenticate but every endpoint refuses them (safe to merge).
2. + US1 → scoped tokens usable (MVP).
3. + US2 → channel limits (completes the P1 promise).
4. + US3 → one-click connection; + US4 → administrator approval.
5. + US5 → administrator visibility.
6. + US6 → automatic rotation; + US7 → growing apps.

Each increment adds value without breaking previous stories, and each can be reverted by dropping its commits.

### Parallel Team Strategy

1. Team completes Setup + Foundational + US1 together (shared files).
2. Then: Developer A on US2; Developer B on US3 → US4 → US7; Developer C on US5 then US6.
3. Coordinate edits to `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, `zerver/openapi/zulip.yaml` and `web/src/settings_api_tokens.ts`.


## Decisions recorded during implementation

Nobody was available for questions during `/speckit-implement`; these choices were made here and should be confirmed in review:

- **I1 — Requested channel IDs are not checked for existence when an app starts or modifies a request.** They are only deduplicated and sorted, so an unauthenticated caller cannot probe for private channel IDs. Channels the reviewer cannot access are listed as missing access on the connect screen.
- **I2 — Token emails are sent separately to each recipient**, and channel names are filtered to the channels that recipient can access, so an approval email never reveals a private channel name.
- **I3 — Usage events record the URL route** (for example `GET /messages`), not the concrete path, so IDs in paths don't create separate entries.
- **I4 — The token cache is flushed both immediately and on commit**, so a request served between the write and the commit can't cache stale data for the full timeout.
- **I5 — Emoji reactions require `messages:send`**, following contracts/scope-catalog.md.
- **I6 — Automatic rotation is never scheduled at or after the token's expiry**, since a rotation never extends `expires_at`.
- **I7 — `rotation_hook_url` is cleared with the empty string** on both `PATCH /tokens/{id}` and `PATCH /api_token_requests/{id}`, matching Zulip's convention for clearing optional string settings.

## Implementation notes

- T001: no branch was created and nothing was committed, because the implementation instructions required leaving changes uncommitted in the working tree. The migrations start at `0819`.
- T051: event-queue and register tests for channel-limited tokens are in `zerver/tests/test_api_token_channel_limits.py` and `zerver/tests/test_api_token_scopes.py`, next to the other token tests; `zerver/tests/test_events.py` was updated for the new realm settings.
- T049, T067, T080, T091, T100, T113: no browser was available in the implementation environment, so the `/visual-test` runs could not be done. The UI is covered by node tests and lint. These visual checks must still be run before the UI is merged.
- T122: the quickstart scenarios were checked by backend tests, not on a live development server.
- T123: the commit series was not created, because the instructions required uncommitted changes.
- T124: the self-review was done without a branch to diff against. Items from AGENTS.md "When to pause and discuss" apply and should be raised with reviewers: an authentication change, four migrations, and changes across several subsystems.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps each task to a user story for traceability.
- Every commit must pass `./tools/lint` and the relevant `./tools/test-backend` modules on its own.
- Never put a real token, poll secret or signing secret in tests' log assertions, fixtures committed to the repo, or docs examples (use obviously fake values).
- Stop at any checkpoint to validate a story independently.
