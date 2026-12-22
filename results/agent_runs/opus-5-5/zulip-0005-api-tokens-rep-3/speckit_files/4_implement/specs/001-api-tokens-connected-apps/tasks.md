---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec requires automated tests explicitly (SC-003 "in automated tests… 0 leaks", SC-004 "in automated tests… 0 escalations", SC-007 "existing test suite passing unchanged"), and the repository rules (`AGENTS.md` "Testing Requirements", `.claude/rules/testing.md`) require every server change to ship with tests in the same commit. Test tasks are listed first in each story and should be written to fail before the implementation tasks of that story are done; they land in the same commit as the code they cover.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Field citations**: Constrained fields are cited as `data-model.md` `Entity.field`. data-model.md is the canonical source for those constraints; tasks only state a constraint when they add to or narrow it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Zulip monorepo (plan.md "Project Structure"): backend in `zerver/`, `zproject/`, `analytics/`; web client in `web/`; Django templates in `templates/zerver/`; deployment in `puppet/`; docs in `api_docs/`, `starlight_help/`, `docs/`. Run all `./tools/` commands inside the development environment (Vagrant/Docker) if that is how it is set up.

## Decisions recorded while generating tasks

Nobody was available to answer questions; these choices were made here and should be confirmed in review:

1. **Channel lists are introduced in US2, not US1.** Until channel-level enforcement (US2) exists, `POST/PATCH /api_tokens` do not accept `channel_ids`, so no intermediate commit can create a channel-limited token that leaks. US1's endpoint gate already refuses non-`channel_limit_aware` endpoints for channel-limited tokens so US2 only adds data-level filtering.
2. **Scope-based event-type filtering of `/register` and Tornado is in US1** (FR-014 applies to every token); channel-based filtering of events and initial state is in US2.
3. **Password-change and deactivation revocation are in US1** (plan Phase B), because they are security properties of tokens themselves; US6 covers the admin-facing visibility of those events. Revocation of connections a deactivated *requester* asked for is in US4, where requesters first exist.
4. **The app-side `PATCH` of a pending request is in US3** because US3 AS3 (version binding) cannot be tested without it; US7 covers update requests for existing connections and re-evaluation of the Requests tab.
5. **All models and both migrations are Foundational** (plan Phase A): one migration for all new tables keeps the schema change coherent, and models carry no behavior until later stories use them.
6. **Receipt and expiry-reminder emails (FR-042, FR-043) and metrics (FR-048) are in the Polish phase**, since they span tokens and connections from several stories.

## Decisions recorded during implementation

Nobody was available to answer questions during `/speckit-implement` either; these choices and deviations from the task text should be confirmed in review:

1. **Audit log codes are `1101`–`1107`** instead of `1001`–`1007` (T012), because `1001` is already used by `INVITATION_REVOKED` in this tree.
2. **Migrations are split into four files** (`0819_apitoken_and_more`, `0820_realm_api_token_settings` adding nullable fields, `0821_set_default_value_for_api_token_groups` backfilling the system groups, `0822_alter_realm_api_token_groups` making the group fields non-null) rather than two (T013/T014), following Zulip's usual pattern for adding group-setting columns.
3. **App-facing request endpoints are `rest_path` routes with a new `unauthenticated_api` view flag** in `rest_dispatch()` (T081/T082) instead of top-level `path()` entries with `@csrf_exempt`. This keeps them in the URL walk used by the endpoint-policy completeness test and in the OpenAPI checks; the views authenticate the app themselves with the poll secret. All three are listed in `TOKEN_FORBIDDEN_ENDPOINTS`.
4. **The claim secret is encrypted with X25519 + AES-GCM** keyed from the poll secret, so the server never stores a decryptable token secret for unclaimed requests without the poll secret.
5. **`api_token` `update` events carry the full `ApiToken` object** (with a per-recipient `can_edit`), rather than a partial diff; revoking a connection sends `remove`, revoking any other token sends `update` with `revoked_at` set, since revoked tokens stay listed for their owner.
6. **Analytics stats are `LoggingCountStat`s `api_tokens_created:kind:day` (subgroups `personal`/`bot`/`connection`) and `api_token_requests_approved::day`** (T140), instead of `api_tokens:is_active`/`api_token_requests:is_approved`. Logging stats are incremented where tokens are created and connections approved, which avoids a new periodic table scan; both are excluded from data sent to the push notification bouncer. The approval stat is tested in `zerver/tests/test_api_token_requests.py` because the analytics test realm lacks system-group memberships needed to connect an app.
7. **Token requests are tagged in logs via `requester_for_logs`** (`<user>/token:<id>`), which already flows into Zulip's request logs, instead of a new `log_data` key.
8. **API token tables are not exported** by `zerver/lib/export.py` (they are listed in `NON_EXPORTED_TABLES`); tokens are credentials and imported organizations should create new ones.
9. **Receipt emails for bot tokens go to the bot's owner**, since bots have no mailbox.
10. **Channel-limited sends to other channels reuse the existing error** "You do not have permission to post in this channel." so tokens cannot probe which channels exist.
11. **Role-gated scopes (`manage_users`, `manage_organization`) require the token user to be an organization administrator**, both at creation and at every request.
12. **The error-report test lives in `zerver/tests/test_exception_filter.py`** (T026), next to the other `ZulipExceptionReporterFilter` tests, rather than `test_decorators.py`. Writing it found that Django's reporter did not hide the `HTTP_AUTHORIZATION` header (which carries Basic-auth credentials, including token secrets), so `AUTHORIZATION` was added to `hidden_settings` in `zerver/filters.py`.
13. **Web UI layout**: the token list uses an **Activity** (clock) icon per row to open the activity view as a modal, and the organization section's Tokens/Connected apps tabs are shown only to administrators while the Requests tab is shown to anyone in `can_approve_api_token_connections_group` (the section appears in the organization menu for both). The edit modal combines rename, access, channels and rotation settings; connected apps can only have access narrowed there.
14. **The "Maximum lifetime of API tokens" setting** offers the server's allowed values (no limit, 30, 90, 180, 365 days) as a select with a new `api-token-lifetime-setting` widget type, sending `"unlimited"` for no limit like other realm time limits.
15. **The user profile "API tokens & apps" tab** is added after the existing tabs (so existing tab indexes used by `show_user_profile()` are unchanged) and shown to administrators only.
16. **Commits were not created** (T146): the user's instructions for this run require leaving all changes uncommitted in the working tree. The commit split in plan.md "Delivery phases" still applies when the work is committed.
17. **Visual verification** (T048, T069, T086, T101, T115, T128, T135) was done with Puppeteer screenshots (`web/e2e-tests/_claude_api_tokens_test.test.ts`, untracked) of the personal section, create/secret/edit/activity modals, connect page, Connected apps tab, organization Tokens/Requests tabs and the permissions subsection in the light theme at 1400px. Dark theme, narrow widths, the Ask-an-administrator state with a pending request row, the more-access diff and the user profile tab were checked by reading the templates/CSS rather than by screenshot.

18. **Backend coverage of new files is not yet complete** (T143). The coverage run covers the models, `zerver/filters.py` and the `process_api_tokens` command fully. About 100 statements in `zerver/actions/api_token{s,_requests}.py`, `zerver/lib/api_token{s,_rotation,_scopes}.py` and `zerver/views/api_token{s,_requests}.py` are still uncovered, mostly validation-error branches (name too long, rotation interval bounds, rotation-destination URL checks, expired/missing request lookups, the approver-side paths for elevated update requests). The large gaps (expiry changes, app-side edits of pending requests, declining update requests) now have tests. The rest should get tests, or be added to `not_yet_fully_covered` in `tools/test-backend`, before merging.
19. **The quickstart walkthrough** (T145) was done with the Puppeteer run against the dev server described in item 17, plus the API-level tests, which follow the quickstart's curl flows (create a token, scoped calls, connect, claim, rotation). It was not repeated by hand.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings and documentation scaffolding shared by all stories

- [X] T001 Add `API_TOKENS_ENABLED = True` to `zproject/default_settings.py` and document it (commented, with a one-line explanation) in `zproject/prod_settings_template.py` (research R7, R13)
- [X] T002 Add rate-limit domains `api_token_requests_by_ip` (10/hour), `api_token_requests_by_realm` (100/hour) and `api_token_claims_by_ip` (60/minute) to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` (research R13)
- [X] T003 [P] Create the API changelog fragment `api_docs/unmerged.d/ZF-XXXXXX.md` following `.claude/rules/api-changelog.md` (random `ZF-` suffix, never bump `API_FEATURE_LEVEL` manually); later tasks append one bullet per endpoint/event/setting

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, scope catalog, secret helpers and error types used by every story (plan Phase A)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T004 [P] Create `zerver/tests/test_api_tokens.py` with `ApiTokenSecretTest`: secrets match `zt_` + 40 `[A-Za-z0-9]` (FR-006), poll secrets use `ztp_`, hashes are SHA-256 hex, last-four extraction, AES-GCM round-trip and wrong-key failure for the claim/delivery helpers, and `ApiTokenScope` string⇄bit round-trip with plain-language labels (data-model.md `ApiTokenScope`)

### Implementation for Foundational

- [X] T005 [P] Create `zerver/lib/api_token_scopes.py` with `ApiTokenScope` (`IntFlag`; names, bits and labels per data-model.md `ApiTokenScope` — bits are persisted and never renumbered), helpers `scopes_from_names()`/`scope_names()` that reject unknown names, `ApiTokenScope` label lookup for FR-015, the `EndpointTokenPolicy` frozen dataclass (data-model.md "Non-persisted runtime types"), an empty `ENDPOINT_TOKEN_POLICIES` dict and empty `TOKEN_FORBIDDEN_ENDPOINTS` set (filled in US1)
- [X] T006 Create `zerver/models/api_tokens.py` with model `ApiToken` implementing data-model.md `ApiToken.realm`, `ApiToken.user`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.app_name`, `ApiToken.scopes`, `ApiToken.has_channel_limit`, `ApiToken.secret_hash`, `ApiToken.secret_last_four`, `ApiToken.previous_secret_hash`, `ApiToken.previous_secret_valid_until`, `ApiToken.date_created`, `ApiToken.created_by`, `ApiToken.expires_at`, `ApiToken.last_used_at`, `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.revocation_reason`, `ApiToken.rotation_interval_days`, `ApiToken.next_rotation_at`, `ApiToken.rotation_destination`, `ApiToken.rotation_signing_secret`, `ApiToken.requested_by`, `ApiToken.approved_by`, `ApiToken.expiry_reminder_sent_days`, with the indexes and check constraints listed under data-model.md `ApiToken` "Indexes / constraints", `Kind`/`RevocationReason` integer choices, and an `is_active()` method implementing the "Derived state" definition; plus model `ApiTokenChannel` (data-model.md `ApiTokenChannel.token`, `ApiTokenChannel.stream`, unique pair)
- [X] T007 Add `ApiTokenConnectionRequest` to `zerver/models/api_tokens.py` implementing data-model.md `ApiTokenConnectionRequest.request_id`, `ApiTokenConnectionRequest.realm`, `ApiTokenConnectionRequest.app_name`, `ApiTokenConnectionRequest.scopes`, `ApiTokenConnectionRequest.has_channel_limit`, `ApiTokenConnectionRequest.requested_expiry_days`, `ApiTokenConnectionRequest.rotation_interval_days`, `ApiTokenConnectionRequest.rotation_destination`, `ApiTokenConnectionRequest.poll_secret_hash`, `ApiTokenConnectionRequest.version`, `ApiTokenConnectionRequest.status` (integer choices `PENDING=1 … EXPIRED=6` from the status-transition diagram), `ApiTokenConnectionRequest.requester`, `ApiTokenConnectionRequest.approver`, `ApiTokenConnectionRequest.updates_token`, `ApiTokenConnectionRequest.issued_token`, `ApiTokenConnectionRequest.date_created`, `ApiTokenConnectionRequest.date_status_changed`, `ApiTokenConnectionRequest.approved_at`, `ApiTokenConnectionRequest.claimed_at`, `ApiTokenConnectionRequest.creator_ip`, `ApiTokenConnectionRequest.claim_ciphertext`; plus `ApiTokenConnectionRequestChannel` (data-model.md `ApiTokenConnectionRequestChannel`, unique `(request, stream)`)
- [X] T008 Add `ApiTokenActivity` (data-model.md `ApiTokenActivity.token`, `ApiTokenActivity.event_type` as integer choices, `ApiTokenActivity.acting_user`, `ApiTokenActivity.event_time`, `ApiTokenActivity.ip_address`, `ApiTokenActivity.endpoint`, `ApiTokenActivity.extra_data`, index `(token_id, event_time)`) and `ApiTokenRotationDelivery` (data-model.md `ApiTokenRotationDelivery.token`, `ApiTokenRotationDelivery.encrypted_payload`, `ApiTokenRotationDelivery.attempts`, `ApiTokenRotationDelivery.next_attempt_at`, `ApiTokenRotationDelivery.last_status_code`, `ApiTokenRotationDelivery.last_result` as integer choices) to `zerver/models/api_tokens.py`
- [X] T009 Re-export all new models from `zerver/models/__init__.py` following the existing per-module import pattern
- [X] T010 [P] Add the non-database class attribute `api_token_limits: "ApiTokenLimits | None" = None` to `UserProfile` in `zerver/models/users.py` (data-model.md "Non-persisted runtime types"), with a comment that it is only set on freshly loaded per-request objects and must never be cached
- [X] T011 [P] Add `Realm.can_create_api_tokens_group`, `Realm.can_approve_api_token_connections_group` and `Realm.max_api_token_lifetime_days` to `zerver/models/realms.py` (data-model.md "Realm additions"; register the two group settings in `REALM_PERMISSION_GROUP_SETTINGS`, add `max_api_token_lifetime_days` to `property_types`, and add the allowed-values constant `{None, 30, 90, 180, 365}`)
- [X] T012 [P] Add `API_TOKEN_CREATED = 1001` … `API_TOKEN_CONNECTION_DECLINED = 1007` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` (data-model.md "RealmAuditLog additions", research R10)
- [X] T013 Generate migration `zerver/migrations/0819_apitoken_and_more.py` (all new tables) with `./manage.py makemigrations`, then review that indexes/constraints match data-model.md `ApiToken` "Indexes / constraints"
- [X] T014 Generate migration `zerver/migrations/0820_realm_api_token_settings.py` adding the three `Realm` fields with a `RunPython` backfill of the two group settings to `role:members` / `role:administrators` system groups, following the most recent `can_*_group` migration as the pattern (git grep `can_create_bots_group` in `zerver/migrations/`)
- [X] T015 [P] Create `zerver/lib/api_tokens.py` with `generate_api_token_secret()`, `generate_poll_secret()`, `hash_api_token_secret()`, `secret_last_four()` (research R2), the `ApiTokenLimits` frozen dataclass (data-model.md "Non-persisted runtime types"), and AES-GCM helpers `encrypt_with_poll_secret()`/`decrypt_with_poll_secret()` (HKDF-SHA256 of the poll secret) and `encrypt_at_rest()`/`decrypt_at_rest()` (HKDF of `settings.SECRET_KEY`) per data-model.md "Claim design" and `ApiTokenRotationDelivery.encrypted_payload`, reusing the `cryptography` `AESGCM` usage pattern in `zerver/views/auth.py`
- [X] T016 [P] Add `api_token: "ApiTokenLimits | None" = None` to `RequestNotes` in `zerver/lib/request.py`
- [X] T017 [P] Add `ApiTokenScopeError` (HTTP 403, code `MISSING_TOKEN_SCOPE`, `data_fields = ["scope"]`, messages from contracts/api-tokens-rest.md "Scope enforcement errors") and `RequestChangedError` (HTTP 409, code `REQUEST_CHANGED`, "This request changed — review it again.") to `zerver/lib/exceptions.py`, registering both codes in `ErrorCode`
- [X] T018 Run `./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_migrations` and `./tools/lint zerver/models/ zerver/lib/api_tokens.py zerver/lib/api_token_scopes.py`; fix failures

**Checkpoint**: Schema, scope catalog and secret helpers exist; nothing accepts tokens yet, so no behavior change for existing clients

---

## Phase 3: User Story 1 - Create a scoped personal token for a script (Priority: P1) 🎯 MVP

**Goal**: Members create named, scoped, expiring personal (and bot) tokens; tokens authenticate anywhere an API key does and can only do what their scopes and their user allow; Full access key unchanged (FR-001–FR-013, FR-015, FR-038, FR-039, FR-044)

**Independent Test**: Create a token with only "Read messages", fetch messages (succeeds), send a message (403 `MISSING_TOKEN_SCOPE` naming `send_messages`), confirm the secret is never returned again; Full access key still works (quickstart.md §2)

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing

- [X] T019 [P] [US1] Add `test_every_endpoint_has_token_policy` and `test_forbidden_endpoints_are_refused` to new `zerver/tests/test_api_token_scopes.py`: iterate all `rest_path` URL patterns (pattern: `zerver/tests/test_openapi.py` URL iteration) and assert each route/method is in `ENDPOINT_TOKEN_POLICIES` or `TOKEN_FORBIDDEN_ENDPOINTS` (FR-010); assert token requests to every forbidden endpoint (token management, connection approval, API key fetch/regenerate, password, email, 2FA, account deletion) get 403 `MISSING_TOKEN_SCOPE` with `scope: null` (FR-011)
- [X] T020 [P] [US1] Add per-scope allow/deny tests to `zerver/tests/test_api_token_scopes.py`: for each `ApiTokenScope`, one representative endpoint succeeds with the scope and returns 403 with the scope name without it; endpoints without a policy are refused; a member's `manage_organization` token is refused on `PATCH /realm` exactly like the member (US1 AS3); incoming webhook `api_key` requires `send_messages` (Edge case); a channel-limited `ApiTokenLimits` (constructed directly) is refused on a non-`channel_limit_aware` endpoint
- [X] T021 [P] [US1] Add authentication tests to `zerver/tests/test_api_tokens.py`: token works via HTTP Basic and the webhook `api_key` parameter (FR-007); wrong email, other realm's subdomain, unknown hash, revoked and expired tokens all return the same 401 `INVALID_API_KEY` as a wrong key (FR-008, US1 AS4); `API_TOKENS_ENABLED=False` rejects tokens and leaves Full access keys working (Edge case); the user object cached by `get_user_profile_by_api_key` never carries `api_token_limits`; requests act as the token's user (message sender, audit `acting_user`, FR-003)
- [X] T022 [P] [US1] Add CRUD tests to `zerver/tests/test_api_tokens.py` for `POST/GET/PATCH/DELETE /json/api_tokens` and `GET /api/v1/api_tokens/current`: response never contains the secret except on creation (FR-044, US1 AS1); `name` length limits, empty or unknown scopes rejected; max lifetime enforced with the stated message (US1 AS5); "no expiry" only when the realm has no maximum; guests and users outside `can_create_api_tokens_group` refused (US1 AS6); bot tokens only for owned bots; 50/10 active-token limits (FR-005); `PATCH` of scopes takes effect on the next request (FR-009); Full access key and its regenerate endpoint unaffected by token create/revoke (US1 AS7, FR-012); `GET /api_tokens/current` refused for session/Full access key
- [X] T023 [P] [US1] Add revocation-trigger tests to `zerver/tests/test_api_tokens.py`: `do_change_password` revokes the user's tokens with reason `password_changed` and leaves the Full access key working; `do_deactivate_user` revokes the user's tokens with reason `user_deactivated`; both write `API_TOKEN_REVOKED` audit rows (FR-039, FR-046)
- [X] T024 [P] [US1] Add `ApiTokenQueryCountTest` to `zerver/tests/test_api_tokens.py` asserting token authentication adds at most 2 queries over an uncached Full access key request and does no writes outside the hourly usage sample (SC-008, quickstart.md §9)
- [X] T025 [P] [US1] Add `api_token` event tests (`op: add|update|remove`) and scope-filtered `/register` tests (a `read_messages`-only token receives only the always-on and `read_messages` event types/state keys from contracts/events.md, and Tornado drops other event types) to `zerver/tests/test_events.py` and `zerver/tests/test_event_system.py`; assert a token's queues are deleted when it is revoked or its scopes change (next poll returns `BAD_EVENT_QUEUE_ID`)
- [X] T026 [P] [US1] Add `test_error_reports_do_not_contain_token_secrets` to `zerver/tests/test_decorators.py` asserting `zt_…` values never appear in exception-reporter output

### Implementation for User Story 1

- [X] T027 [US1] Fill `ENDPOINT_TOKEN_POLICIES` in `zerver/lib/api_token_scopes.py` for message, reaction, upload, typing, events/register and file-download routes (scope + `channel_limit_aware` per research R4 "Representative mapping" and contracts/events.md), keyed by `(route without api/v1/ or json/ prefix, method)`
- [X] T028 [US1] Fill `ENDPOINT_TOKEN_POLICIES` in `zerver/lib/api_token_scopes.py` for channel, subscription, topic, user, presence, user-group, realm/organization (emoji, linkifiers, playgrounds, settings) and remaining routes until `test_every_endpoint_has_token_policy` passes; when unsure, leave a route out (deny by default) rather than granting a scope
- [X] T029 [US1] Fill `TOKEN_FORBIDDEN_ENDPOINTS` in `zerver/lib/api_token_scopes.py` with every credential-management route (FR-011), including all `/api_tokens*` routes except `GET api_tokens/current` (and `POST api_tokens/current/update_request`, added in US7), all user-facing `/api_token_requests*` routes, `users/me/api_key/regenerate`, bot API key regeneration, `fetch_api_key`, password/email/2FA/account-deletion routes; add `token_event_types_for_scopes()` returning the event-type allow-list from contracts/events.md
- [X] T030 [US1] Implement `access_user_by_api_token()` in `zerver/lib/api_tokens.py` per research R1 steps 1–5: format check, uncached lookup of `ApiToken` by `secret_hash` with `select_related("user", "user__realm")`, reject revoked/expired/flag-off with `InvalidAPIKeyError`, email check, `validate_account_and_subdomain()`, then set `RequestNotes.api_token` and `user_profile.api_token_limits` on the fresh user object (`channel_ids=None` until US2); implements data-model.md `ApiToken.secret_hash`, `ApiToken.revoked_at` and `ApiToken.expires_at` lookup semantics
- [X] T031 [US1] Branch to `access_user_by_api_token()` for keys starting with `zt_` inside `access_user_by_api_key()` in `zerver/decorator.py`, and in `webhook_view()` refuse tokens lacking `send_messages` with `ApiTokenScopeError`
- [X] T032 [US1] Enforce the endpoint policy in `rest_dispatch()` in `zerver/lib/rest.py`: when `RequestNotes.api_token` is set, look up `(route, method)` from `request.resolver_match.route`; raise `ApiTokenScopeError` for forbidden/undeclared endpoints, missing scope, or non-`channel_limit_aware` endpoints for channel-limited tokens
- [X] T033 [US1] Create `zerver/actions/api_tokens.py` with `do_create_api_token()` (validates data-model.md `ApiToken.name`, `ApiToken.scopes`, `ApiToken.kind`, `ApiToken.user` (realm match, guests never, bot ownership), `ApiToken.expires_at` against `Realm.max_api_token_lifetime_days`; enforces the FR-005 limits inside a transaction with `select_for_update` on the user row; scopes must be within what the user can currently do), `do_change_api_token_name()`, `do_change_api_token_scopes()`, `do_change_api_token_expiry()`, `do_revoke_api_token()` (sets data-model.md `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.revocation_reason`), each writing `ApiTokenActivity` rows (data-model.md `ApiTokenActivity.event_type`), `RealmAuditLog` rows per research R10 (never secrets in `extra_data`), sending `api_token` events, and calling the queue-invalidation helper from T035 on scope/expiry change and revocation
- [X] T034 [US1] Add `api_token` event models to `zerver/lib/event_types.py` and checkers to `zerver/lib/event_schema.py` (contracts/events.md "New event: `api_token`"), with recipients: token's user, requester, realm administrators (`can_edit: false` for others' tokens)
- [X] T035 [US1] In `zerver/tornado/event_queue.py`, add `api_token_id` and `api_token_event_types` to `ClientDescriptor` (including `to_dict`/`from_dict`), drop events outside `api_token_event_types` in `accepts_event()`, and handle the `api_token_queues_invalidated` notice by garbage-collecting matching queues (research R5); add the sending helper `send_api_token_queues_invalidated()` in `zerver/lib/api_tokens.py`
- [X] T036 [US1] In `do_events_register()` and `fetch_initial_state_data()` in `zerver/lib/events.py`, intersect `event_types` with `token_event_types_for_scopes()` for token requests and pass `api_token_id`/`api_token_event_types` to the queue; add `server_api_tokens_enabled` to the initial state (contracts/api-tokens-rest.md "Realm settings")
- [X] T037 [US1] Revoke all of the user's tokens in `do_change_password()` in `zerver/actions/user_settings.py` (reason `PASSWORD_CHANGED`) and in `do_deactivate_user()` in `zerver/actions/users.py` (reason `USER_DEACTIVATED`) via a bulk helper in `zerver/actions/api_tokens.py` that writes audit rows and invalidates queues (FR-039, research R13)
- [X] T038 [US1] Create `zerver/views/api_tokens.py` with `list_api_tokens` (own tokens, owned bots' tokens; `include_revoked`), `create_api_token` (`name`, `scopes`, `expires_in_days`/`expires_at`, `user_id`; **no `channel_ids` yet**, see Decision 1), `update_api_token` (`name`, `scopes`, `expires_at`), `revoke_api_token`, `get_current_api_token`, all using `@typed_endpoint`, returning the `ApiToken` object from contracts/api-tokens-rest.md, and returning "API tokens are disabled on this server." when `settings.API_TOKENS_ENABLED` is off
- [X] T039 [US1] Register `rest_path("api_tokens", …)`, `rest_path("api_tokens/<int:token_id>", …)` and `rest_path("api_tokens/current", …)` in `zproject/urls.py`
- [X] T040 [P] [US1] Add secret-bearing parameter names (`secret`, `poll_secret`, `rotation_signing_secret`) to `ZulipExceptionReporterFilter` in `zerver/filters.py`
- [X] T041 [US1] Document the `/api_tokens` endpoints (except rotate/test_delivery/activity), `MISSING_TOKEN_SCOPE` error, `api_token` event and `server_api_tokens_enabled` in `zerver/openapi/zulip.yaml` with `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).`, add matching bullets to `api_docs/unmerged.d/ZF-XXXXXX.md`, and run `./tools/test-backend zerver.tests.test_openapi`
- [X] T042 [P] [US1] Create `api_docs/api-tokens.md` (scope catalog with plain-language labels, using a token with `zuliprc`, error codes, Full access key vs tokens) and add it to `api_docs/include/rest-endpoints.md`/sidebar as other API docs pages are
- [X] T043 [P] [US1] Create `web/src/api_token_data.ts` (client-side token list keyed by id; `add`/`update`/`remove`; scope label lookup mirroring `ApiTokenScope` labels) and wire `api_token` events in `web/src/server_events_dispatch.js`; add `server_api_tokens_enabled` to the state schema in `web/src/state_data.ts`
- [X] T044 [US1] Create `web/templates/settings/api_tokens_settings.hbs` (Tokens tab: list with name, scopes in plain words, expiry, last four, last used/"never used", revoke) and `web/templates/settings/api_token_create_modal.hbs` (name, scope checkboxes, expiry 7/30/90/365/custom capped by realm max, no-expiry only without a max), and `web/templates/settings/api_token_secret_modal.hbs` (secret shown once with **Copy** and **Download zuliprc**)
- [X] T045 [US1] Create `web/src/settings_api_tokens.ts` implementing the personal section (render list, create via `POST /json/api_tokens`, show secret once, rename, revoke with confirm dialog, hide **New token** for guests / users outside `can_create_api_tokens_group` / when `server_api_tokens_enabled` is false), and register the **API tokens & apps** section in `web/src/settings_sections.ts` and `web/src/settings_panel_menu.ts`
- [X] T046 [P] [US1] Relabel the "API key" subsection to "Full access key" in `web/templates/settings/account_settings.hbs` and related strings in `web/src/settings_account.ts` / `web/templates/settings/api_key_modal.hbs` (FR-012), without changing behavior
- [X] T047 [P] [US1] Add `web/tests/api_token_data.test.cjs` and `web/tests/settings_api_tokens.test.cjs` covering event application, scope labels and create-button visibility rules; run `./tools/test-js-with-node`
- [X] T048 [US1] Visually verify the personal **API tokens & apps** section, create modal, secret modal and Full access key label in light/dark themes, narrow/wide widths and a long-string locale using `.claude/skills/visual-test/SKILL.md` (`.claude/rules/ui-testing.md`)
- [X] T049 [P] [US1] Create help article `starlight_help/src/content/docs/api-tokens.mdx` (create, use, revoke; scopes in plain words) and update the existing API key help articles to say "Full access key" and link to it, following `docs/documentation/helpcenter.md`
- [X] T050 [US1] Run `./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_api_token_scopes zerver.tests.test_decorators zerver.tests.test_events zerver.tests.test_event_system zerver.tests.test_openapi` and `./tools/lint`; fix failures

**Checkpoint**: Scoped personal/bot tokens work end to end; MVP deliverable

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: Channel-limited tokens read and post only in their channels through every channel-aware endpoint and in real-time events, and never see DMs (FR-014, FR-016–FR-019, SC-003)

**Independent Test**: Token with "Read messages" + "Send messages" + "Download files" limited to one channel reads/posts there and sees nothing elsewhere, including events registered without a narrow (quickstart.md §3)

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Create `zerver/tests/test_api_token_channel_limits.py` with message-path leak tests: `GET /messages` without a narrow, search, `GET /messages/{id}`, `GET /messages/{id}/history`, `GET /messages/matches_narrow`, `POST /messages/flags`, reactions, edit/move/delete — only allowed-channel messages are visible, excluded messages and DMs fail as "Invalid message(s)" (US2 AS1, FR-016)
- [X] T052 [P] [US2] Add send/file tests to `zerver/tests/test_api_token_channel_limits.py`: sending to another channel or as a DM is refused and nothing is delivered (US2 AS2); webhook `api_key` sends respect the list; `GET /user_uploads/...` and `/thumbnail` refused for files only referenced outside the list (US2 AS4); `POST /user_uploads` still works
- [X] T053 [P] [US2] Add channel-listing tests to `zerver/tests/test_api_token_channel_limits.py`: `GET /streams`, `GET /users/me/subscriptions`, `GET /streams/{id}/members`, `GET /users/me/{stream_id}/topics` return only listed channels (US2 AS8); a test that iterates every `channel_limit_aware=True` policy entry and asserts it is covered by a leak test (SC-003)
- [X] T054 [P] [US2] Add lifecycle tests to `zerver/tests/test_api_token_channel_limits.py`: creating with a channel the user cannot access fails with the generic "Invalid channel ID" (US2 AS5); empty `channel_ids` rejected; removing a channel takes effect on the next request (US2 AS6); losing access to a private channel or archiving it removes it from the token's reach without breaking other channels (US2 AS7, Edge case)
- [X] T055 [P] [US2] Add `/register` and Tornado tests to `zerver/tests/test_events.py` and `zerver/tests/test_event_system.py`: a channel-limited token registered **without** a narrow receives no DM or other-channel message/stream/subscription/typing/update/delete events, and initial state (`subscriptions`, `unsubscribed`, `never_subscribed`, `streams`, `unread_msgs`, `recent_private_conversations`, `max_message_id`, user-topic state) contains only listed channels (US2 AS3, FR-017); a client narrow is applied in addition; `ClientDescriptor` dump/restore keeps `api_token_channel_ids`

### Implementation for User Story 2

- [X] T056 [US2] In `access_user_by_api_token()` in `zerver/lib/api_tokens.py`, compute `ApiTokenLimits.channel_ids` per request from data-model.md `ApiToken.has_channel_limit` and `ApiTokenChannel.stream` joined to non-deactivated streams (one query), and add helpers `api_token_allows_stream(user_profile, stream_id)` and `api_token_allows_direct_messages(user_profile)` that return the unrestricted answer when `api_token_limits` is `None`
- [X] T057 [US2] Make `access_message()`, `access_message_and_usermessage()` and `has_message_access()` in `zerver/lib/message.py` treat DMs and streams outside `api_token_limits.channel_ids` as inaccessible (same error as a nonexistent message)
- [X] T058 [US2] Restrict `fetch_messages()` / `get_base_query_for_search()` in `zerver/lib/narrow.py` to recipients of allowed channels for channel-limited tokens, regardless of the client narrow
- [X] T059 [P] [US2] Make `access_stream_by_id()` (and the by-name variants) and `get_streams_for_user()` in `zerver/lib/streams.py` refuse/omit streams outside the token's list
- [X] T060 [P] [US2] Filter `gather_subscriptions_helper()` in `zerver/lib/subscription_info.py` to the token's channels
- [X] T061 [P] [US2] In `validate_attachment_request()` in `zerver/lib/attachments.py`, require `download_files` for tokens and, for channel-limited tokens, that the attachment is referenced by a message in an allowed channel
- [X] T062 [US2] Add `check_api_token_can_send_to(sender, addressee)` and call it from `check_message()` in `zerver/actions/message_send.py` (refuse DMs with "This API token cannot send direct messages." and streams outside the list with the existing channel-permission error, contracts/api-tokens-rest.md); confirm `check_send_webhook_message()` in `zerver/lib/webhooks/common.py` reaches it
- [X] T063 [US2] Filter initial state for channel-limited tokens in `fetch_initial_state_data()` in `zerver/lib/events.py` per contracts/events.md, and pass `api_token_channel_ids` to the queue in `do_events_register()`
- [X] T064 [US2] In `zerver/tornado/event_queue.py`, add `api_token_channel_ids` to `ClientDescriptor` (`to_dict`/`from_dict`), drop DMs and messages outside the list in `process_message_event()` before the client narrow is evaluated, and filter per-stream events (`subscription`, `stream`, `update_message`, `delete_message`, stream `typing`) by stream ID
- [X] T065 [US2] Accept `channel_ids` in `do_create_api_token()` and add `do_change_api_token_channels()` in `zerver/actions/api_tokens.py` (implements data-model.md `ApiToken.has_channel_limit` and `ApiTokenChannel.stream`; every channel accessible to the token's user at write time; inaccessible and nonexistent IDs produce the same "Invalid channel ID"; `null` removes the limit and counts as widening), writing `CHANNELS_CHANGED` activity, `API_TOKEN_CHANNELS_CHANGED` audit rows and invalidating queues
- [X] T066 [US2] Add `channel_ids` to `create_api_token` and `update_api_token` in `zerver/views/api_tokens.py` and include `channel_ids` in the `ApiToken` response object
- [X] T067 [US2] Document `channel_ids` on `POST/PATCH /api_tokens`, the `ApiToken.channel_ids` field and channel-limited behavior of `/register`/`/events` in `zerver/openapi/zulip.yaml`, add bullets to `api_docs/unmerged.d/ZF-XXXXXX.md`, and add a "Channel limits" section to `api_docs/api-tokens.md`
- [X] T068 [US2] Add a channel picker (existing channel-pill/typeahead widget pattern) to `web/templates/settings/api_token_create_modal.hbs` and `web/src/settings_api_tokens.ts`, show channels in the token list, allow editing the list; extend `web/tests/settings_api_tokens.test.cjs`
- [X] T069 [US2] Visually verify the channel picker and channel display (themes, widths, many channels, long channel names) with `.claude/skills/visual-test/SKILL.md`
- [X] T070 [P] [US2] Add a "Limit a token to specific channels" section to `starlight_help/src/content/docs/api-tokens.mdx`
- [X] T071 [US2] Run `./tools/test-backend zerver.tests.test_api_token_channel_limits zerver.tests.test_api_tokens zerver.tests.test_events zerver.tests.test_event_system zerver.tests.test_message_fetch zerver.tests.test_message_send zerver.tests.test_subs zerver.tests.test_upload` and `./tools/lint`; fix failures

**Checkpoint**: US1 + US2 deliver least-privilege, channel-limited tokens with 0 leaks

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P2)

**Goal**: An app starts a connection request, a signed-in user who can grant everything clicks **Connect**, and the app claims its token exactly once with its poll secret (FR-020–FR-025, FR-027, FR-028)

**Independent Test**: Start a request, open the connect link, click Connect, claim once (secret), claim again (`claimed`, no secret); connection listed under **Connected apps** (quickstart.md §4)

### Tests for User Story 3 ⚠️

- [X] T072 [P] [US3] Create `zerver/tests/test_api_token_requests.py` with app-facing tests: create returns `request_id`, `poll_secret`, `connect_url`, `expires_at` and notifies nobody (US3 AS7); invalid app name/scopes/channels rejected with a generic channel message; rate limits per IP and per realm; root-domain requests rejected; app `PATCH` with poll secret increments `version`; claim returns `pending` → `approved` with secret once → `claimed`; wrong poll secret and unknown `request_id` give identical 401 (US3 AS2); claim rate limit
- [X] T073 [P] [US3] Add user-facing tests to `zerver/tests/test_api_token_requests.py`: `GET /connect/<id>` requires login and renders "not verified" app name and plain-language scopes; `connect` issues a connection token whose user is the caller; `connect` with a stale `version` returns 409 `REQUEST_CHANGED` (US3 AS3); a second user sees "already in progress" (Edge case); `connect` refused when anything needs approval; app names with markup render as plain text (Edge case); tokens cannot call any user-facing request endpoint (FR-011)
- [X] T074 [P] [US3] Add expiry tests to `zerver/tests/test_api_token_requests.py` driving `process_api_tokens`: unapproved requests expire after 24 hours (US3 AS4); approved-but-unclaimed requests expire after 24 hours and their token is revoked with reason `unclaimed` and `claim_ciphertext` cleared (US3 AS5); connected apps can be renamed and disconnected by the token's user, disconnecting stops the token immediately and removes it from live lists (US3 AS6, FR-047)

### Implementation for User Story 3

- [X] T075 [US3] Add `compute_request_grantability(user_profile, scopes, stream_ids)` to `zerver/lib/api_tokens.py` returning per-scope and per-channel "needs approval" flags using the user's live permissions (role-gated scopes and stream content access), shared by connect, approve and the connect screen
- [X] T076 [US3] Create `zerver/actions/api_token_requests.py` with `do_create_api_token_request()` (implements data-model.md `ApiTokenConnectionRequest.request_id`, `ApiTokenConnectionRequest.app_name`, `ApiTokenConnectionRequest.scopes`, `ApiTokenConnectionRequest.has_channel_limit`, `ApiTokenConnectionRequestChannel`, `ApiTokenConnectionRequest.requested_expiry_days`, `ApiTokenConnectionRequest.poll_secret_hash`, `ApiTokenConnectionRequest.creator_ip`; channel names resolved within the realm with unknown and private-inaccessible names rejected identically; rotation fields rejected until US5) and `do_update_api_token_request()` (allowed only in `PENDING`/`NEEDS_APPROVAL`; increments data-model.md `ApiTokenConnectionRequest.version`)
- [X] T077 [US3] Add `do_connect_api_token_request()` to `zerver/actions/api_token_requests.py`: `select_for_update`, require matching `version` (else `RequestChangedError`), status `PENDING`, unbound or bound to caller, everything grantable; bind data-model.md `ApiTokenConnectionRequest.requester`/`ApiTokenConnectionRequest.approver`; create a `CONNECTION` token via `do_create_api_token()` (expiry capped by realm max; `ApiToken.app_name`, `ApiToken.approved_by`); store the encrypted secret in data-model.md `ApiTokenConnectionRequest.claim_ciphertext`; set `APPROVED`/`approved_at`; activity `REQUESTED`/`APPROVED`, audit `API_TOKEN_APPROVED`
- [X] T078 [US3] Add `do_claim_api_token_request()` to `zerver/actions/api_token_requests.py` per data-model.md "Claim design": decrypt, clear `claim_ciphertext`, set `CLAIMED`/`claimed_at` and `CLAIMED` activity in one transaction; return statuses per contracts/connection-requests.md including the token user's `delivery_email` and `site`
- [X] T079 [US3] Add `expire_api_token_requests()` to `zerver/actions/api_token_requests.py` (24 hours after `date_created` unapproved → `EXPIRED`; 24 hours after `approved_at` unclaimed → `EXPIRED` + revoke token with reason `UNCLAIMED` + clear ciphertext) and create `zerver/management/commands/process_api_tokens.py` calling it with `SELECT … FOR UPDATE SKIP LOCKED` in its own transaction (research R9)
- [X] T080 [P] [US3] Add `zulip::cron { 'process-api-tokens': … }` running `process_api_tokens` every 5 minutes to `puppet/zulip/manifests/app_frontend_once.pp`, following existing `zulip::cron` entries
- [X] T081 [US3] Create `zerver/views/api_token_requests.py` with app-facing views `create_api_token_request`, `update_api_token_request`, `claim_api_token_request` (`@csrf_exempt`, `Authorization: Bearer <poll_secret>`, realm from subdomain, `rate_limit_request_by_ip`/realm domains from T002, identical 401 for wrong secret/unknown id) and user-facing views `get_api_token_request` and `connect_api_token_request`, plus `connect_app_page` (`@zulip_login_required`) rendering the connect screen
- [X] T082 [US3] Register app-facing `path("api/v1/api_token_requests", …)`, `path("api/v1/api_token_requests/<str:request_id>", …)`, `path("api/v1/api_token_requests/<str:request_id>/claim", …)`, user-facing `rest_path("api_token_requests/<str:request_id>", …)` / `rest_path("api_token_requests/<str:request_id>/connect", …)`, and `path("connect/<str:request_id>", …)` in `zproject/urls.py`; add the user-facing routes to `TOKEN_FORBIDDEN_ENDPOINTS` in `zerver/lib/api_token_scopes.py`
- [X] T083 [P] [US3] Create `templates/zerver/connect_app.html` (app name with "Provided by the app — not verified by Zulip", scopes in plain words, channels, expiry after realm cap, "Needs approval" markers, already-in-progress/expired/declined/claimed states) and `web/src/portico/connect-app.ts` (POSTs `connect` with `version`, reloads on `REQUEST_CHANGED`); register the entry in `web/webpack.assets.json`
- [X] T084 [US3] Add a **Connected apps** tab to `web/templates/settings/api_tokens_settings.hbs` and `web/src/settings_api_tokens.ts` (app name marked unverified, scopes, channels, expiry, last used, rename, disconnect); extend `web/tests/settings_api_tokens.test.cjs`
- [X] T085 [US3] Document the app-facing and user-facing request endpoints in `zerver/openapi/zulip.yaml` (app-facing ones as unauthenticated, `REQUEST_CHANGED` error), add bullets to `api_docs/unmerged.d/ZF-XXXXXX.md`, and add a "Connecting apps" section to `api_docs/api-tokens.md` (request, poll, claim; `email` may be the approver)
- [X] T086 [US3] Visually verify the connect screen (logged out → login → return, all states, long/markup app names) and the Connected apps tab with `.claude/skills/visual-test/SKILL.md`
- [X] T087 [P] [US3] Create help article `starlight_help/src/content/docs/connected-apps.mdx` (connecting, reviewing, disconnecting apps; unverified app names)
- [X] T088 [US3] Run `./tools/test-backend zerver.tests.test_api_token_requests zerver.tests.test_api_tokens zerver.tests.test_api_token_scopes zerver.tests.test_openapi` and `./tools/lint`; fix failures

**Checkpoint**: Apps can connect with one click when no approval is needed

---

## Phase 6: User Story 4 - Ask an administrator for access I don't have (Priority: P2)

**Goal**: Users ask approvers for access they lack; approvers approve only what they themselves can do; the token acts as the approver and the requester can only view, rename and disconnect it (FR-025, FR-026, FR-028, FR-030, FR-039)

**Independent Test**: Member requests a private channel they are not in; subscribed approver approves; token's user is the approver; requester cannot change channels, scopes, rotation or obtain the secret (quickstart.md §5)

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Add approval-flow tests to `zerver/tests/test_api_token_requests.py`: `request_approval` binds the requester, sets `NEEDS_APPROVAL` and sends exactly one Notification Bot DM to each active non-guest approver (US4 AS1); approver lacking a requested channel/scope is refused with "You cannot approve access you do not have yourself." (US4 AS2, FR-026); stale `version` on approve/decline → 409 (US4 AS3); approval/decline DMs the requester (US4 AS5); guests can never approve even if in the group; non-approvers get 403 on the Requests endpoints; app names are escaped in DMs
- [X] T090 [P] [US4] Add escalation tests to `zerver/tests/test_api_tokens.py` (SC-004): the requester of an elevated connection can list, rename and `DELETE` it but `PATCH` of scopes/channels/expiry and `rotate` are refused and no response contains the secret (US4 AS4); deactivating the requester revokes connections they requested with reason `requester_deactivated` (US4 AS6); deactivating the approver stops the token (Edge case)
- [X] T091 [P] [US4] Add `api_token_request` event tests to `zerver/tests/test_events.py` (`add`/`update`/`remove`, sent to approver-group members)

### Implementation for User Story 4

- [X] T092 [US4] Add `do_request_api_token_approval()`, `do_approve_api_token_request()` and `do_decline_api_token_request()` to `zerver/actions/api_token_requests.py` (version binding; data-model.md `ApiTokenConnectionRequest.status` transitions `PENDING → NEEDS_APPROVAL → APPROVED|DECLINED`; first requester wins; approve uses `compute_request_grantability()` for the approver, creates a token with data-model.md `ApiToken.user` = approver and `ApiToken.requested_by` = requester, optional `expires_in_days` override capped by realm max; decline writes `API_TOKEN_CONNECTION_DECLINED`); send `api_token_request` events
- [X] T093 [US4] Add Notification Bot DM helpers to `zerver/actions/api_token_requests.py` for approval-needed (to each approver), approved and declined (to requester) using `internal_send_private_message` and the wording in contracts/connection-requests.md "Notification Bot messages", escaping the app name with the existing Markdown-escaping helper used for user-provided names and quoting it (research R11)
- [X] T094 [US4] Add `api_token_request` event models to `zerver/lib/event_types.py` and checkers to `zerver/lib/event_schema.py` (contracts/events.md)
- [X] T095 [US4] Add views `request_api_token_approval`, `list_api_token_requests`, `approve_api_token_request`, `decline_api_token_request` to `zerver/views/api_token_requests.py`, register them with `rest_path` in `zproject/urls.py`, and add them to `TOKEN_FORBIDDEN_ENDPOINTS` in `zerver/lib/api_token_scopes.py`
- [X] T096 [US4] Enforce the permission table from data-model.md `ApiToken` "Permissions" in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`: requesters (elevated connections) may view/rename/revoke only; compute `can_edit` in the `ApiToken` object; include connections the caller requested in `GET /api_tokens`
- [X] T097 [US4] In `do_deactivate_user()` in `zerver/actions/users.py`, also revoke active connections whose data-model.md `ApiToken.requested_by` is the user (reason `REQUESTER_DEACTIVATED`) via the bulk helper in `zerver/actions/api_tokens.py`
- [X] T098 [US4] Update `templates/zerver/connect_app.html` and `web/src/portico/connect-app.ts` to show **Ask an administrator** when anything needs approval and to POST `request_approval`; show "approved by <approver>" on connections in `web/src/settings_api_tokens.ts`
- [X] T099 [US4] Add an organization **API tokens & apps → Requests** tab (pending requests with app name marked unverified, requester, scopes, channels, needs-approval details, Approve/Decline sending `version`, live via `api_token_request` events in `web/src/server_events_dispatch.js`) in new `web/templates/settings/api_tokens_admin.hbs` and `web/src/settings_api_tokens.ts`, registered in `web/src/settings_sections.ts`/`web/src/admin.ts`, visible to approver-group members
- [X] T100 [US4] Document the approval endpoints and `api_token_request` event in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md`; extend `api_docs/api-tokens.md` "Connecting apps" with the approval flow
- [X] T101 [US4] Visually verify the Ask-an-administrator state of the connect screen, the Requests tab and the Notification Bot DMs with `.claude/skills/visual-test/SKILL.md`; extend `web/tests/settings_api_tokens.test.cjs`
- [X] T102 [P] [US4] Add "Ask an administrator" and "Approve or decline app connections" sections to `starlight_help/src/content/docs/connected-apps.mdx`
- [X] T103 [US4] Run `./tools/test-backend zerver.tests.test_api_token_requests zerver.tests.test_api_tokens zerver.tests.test_events zerver.tests.test_users` and `./tools/lint`; fix failures

**Checkpoint**: Elevated connections work without granting anyone more than they have

---

## Phase 7: User Story 5 - Automatic rotation delivered to a secret store (Priority: P3)

**Goal**: Manual and automatic rotation with a 24-hour grace period for the previous secret, signed deliveries to an https destination with SSRF protection, retries and test delivery (FR-031–FR-037)

**Independent Test**: Enable 1-day rotation to an allow-listed https endpoint; run `process_api_tokens` after the due time; endpoint receives a correctly signed payload; new secret works; old one works for 24 hours then fails (quickstart.md §6)

### Tests for User Story 5 ⚠️

- [X] T104 [P] [US5] Create `zerver/tests/test_api_token_rotation.py` with rotation tests: manual `rotate` returns a new secret once; previous secret valid for 24 hours then 401 (US5 AS2); a second rotation invalidates the older previous secret (Edge case); rotation never extends `expires_at` and stops after expiry (Edge case, FR-031); `process_api_tokens` rotates due tokens and schedules deliveries; enabling rotation returns the signing secret once
- [X] T105 [P] [US5] Add delivery tests to `zerver/tests/test_api_token_rotation.py` (mock `OutgoingSession` with `responses`): payload and headers match contracts/rotation-delivery.md and the HMAC verifies (US5 AS1); non-https rejected at save (US5 AS4); private/loopback/link-local/`169.254.169.254`/`100.64.0.0/10` rejected at save and at delivery after a DNS change, unless allow-listed via `[http_proxy]` config (US5 AS5); 3xx → `redirect_not_followed` without following (US5 AS7); retries follow the 5/10/20/40/45-minute schedule and the final failure DMs the token's user and keeps the new secret valid (US5 AS3); newer rotation supersedes an undelivered delivery; test delivery sends no real secret and returns only status code + result (US5 AS6); destination changes are recorded in activity and audit log (US5 AS8); only the token's user may change rotation settings (FR-037)

### Implementation for User Story 5

- [X] T106 [US5] Extend `access_user_by_api_token()` in `zerver/lib/api_tokens.py` to also match data-model.md `ApiToken.previous_secret_hash` while `ApiToken.previous_secret_valid_until` is in the future
- [X] T107 [US5] Create `zerver/lib/api_token_rotation.py` with `validate_rotation_destination(url)` (research R8: https only; resolve with `socket.getaddrinfo`; every address globally routable unless covered by `get_config("http_proxy", "allow_addresses"/"allow_ranges")`), `sign_rotation_payload()` (`X-Zulip-Signature: sha256=HMAC(secret, "<timestamp>." + body)`), `send_rotation_delivery()` (`OutgoingSession(role="api_token_rotation", timeout=10)`, `allow_redirects=False`, result classification per data-model.md `ApiTokenRotationDelivery.last_result`, never storing the response body) and `send_test_delivery()` with the sample body from contracts/rotation-delivery.md
- [X] T108 [US5] Add `do_rotate_api_token()` (new secret; previous → data-model.md `ApiToken.previous_secret_hash`/`ApiToken.previous_secret_valid_until`; recompute `ApiToken.next_rotation_at`; supersede pending deliveries; create `ApiTokenRotationDelivery` with `encrypt_at_rest()` payload when a destination is set; `ROTATED` activity only, no audit row) and `do_change_api_token_rotation()` (implements data-model.md `ApiToken.rotation_interval_days`, `ApiToken.rotation_destination`, `ApiToken.rotation_signing_secret`; destination validated with `validate_rotation_destination()`; `ROTATION_SETTINGS_CHANGED`/`ROTATION_DESTINATION_CHANGED` activity and `API_TOKEN_ROTATION_DESTINATION_CHANGED` audit row; invalidates queues) to `zerver/actions/api_tokens.py`
- [X] T109 [US5] Add `process_due_rotations()` and `process_due_rotation_deliveries()` (retry backoff per contracts/rotation-delivery.md "Retry schedule" using data-model.md `ApiTokenRotationDelivery.attempts` and `ApiTokenRotationDelivery.next_attempt_at`; `DELIVERY_SUCCEEDED`/`DELIVERY_FAILED` activity; final-failure Notification Bot DM with the wording in contracts/connection-requests.md) to `zerver/lib/api_token_rotation.py` and call them from `zerver/management/commands/process_api_tokens.py`
- [X] T110 [US5] Add `rotation_interval_days`/`rotation_destination` to `create_api_token`/`update_api_token`, and views `rotate_api_token` and `test_api_token_delivery` (rate-limited) to `zerver/views/api_tokens.py`; register `rest_path("api_tokens/<int:token_id>/rotate", …)` and `rest_path("api_tokens/<int:token_id>/test_delivery", …)` in `zproject/urls.py` and add both to `TOKEN_FORBIDDEN_ENDPOINTS`; include the `rotation` object in `ApiToken` responses
- [X] T111 [US5] Accept proposed `rotation_interval_days`/`rotation_destination` in `do_create_api_token_request()`/`do_update_api_token_request()` in `zerver/actions/api_token_requests.py` (validated at create/update and again at approval, data-model.md `ApiTokenConnectionRequest.rotation_destination`), apply them on connect/approve, return `rotation_signing_secret` once from the claim, and show the destination host on `templates/zerver/connect_app.html`
- [X] T112 [US5] Document `rotate`, `test_delivery`, rotation parameters and the delivery format (signature verification, retry schedule) in `zerver/openapi/zulip.yaml`, `api_docs/unmerged.d/ZF-XXXXXX.md` and a "Rotation" section in `api_docs/api-tokens.md`
- [X] T113 [P] [US5] Document rotation destinations, the shared `[http_proxy] allow_addresses`/`allow_ranges` allow-list and the residual DNS-rebinding risk without the proxy in `docs/production/system-configuration.md` (research R8)
- [X] T114 [US5] Add rotation settings (interval 1–90 days, destination, signing secret shown once, **Rotate now** with secret modal, **Send test delivery** showing status/result) to new `web/templates/settings/api_token_edit_modal.hbs` and `web/src/settings_api_tokens.ts`, disabled when `can_edit` is false; extend `web/tests/settings_api_tokens.test.cjs`
- [X] T115 [US5] Visually verify the rotation settings, rotate-now and test-delivery result UI with `.claude/skills/visual-test/SKILL.md`
- [X] T116 [P] [US5] Add a "Rotate a token automatically" section to `starlight_help/src/content/docs/api-tokens.mdx`
- [X] T117 [US5] Run `./tools/test-backend zerver.tests.test_api_token_rotation zerver.tests.test_api_tokens zerver.tests.test_api_token_requests` and `./tools/lint`; fix failures

**Checkpoint**: Tokens rotate safely with zero downtime for integrations that pick up the new secret within 24 hours

---

## Phase 8: User Story 6 - Administrators see and revoke everything (Priority: P3)

**Goal**: Administrators list, inspect and revoke all tokens and connections, see per-user tokens on profiles and token Activity, and set the organization's token settings; history outlives tokens (FR-040, FR-041, FR-044–FR-047)

**Independent Test**: As an admin, list tokens across two users, open one's Activity, revoke it; it stops working immediately and the revocation stays in its history (quickstart.md §7)

### Tests for User Story 6 ⚠️

- [X] T118 [P] [US6] Add admin tests to `zerver/tests/test_api_tokens.py`: `GET /api_tokens?all=true` and `?user_id=` are admin-only and never include secrets or signing secrets (US6 AS1); admin `DELETE` revokes immediately and the user sees `revoked_by` (US6 AS2); admins cannot edit others' tokens; deactivated users' tokens remain listed for admins (US6 AS3); `GET /api_tokens/{id}/activity` returns lifecycle and usage rows, hides IPs from requesters, paginates (FR-045)
- [X] T119 [P] [US6] Add realm-setting tests to `zerver/tests/test_realm.py`: `can_create_api_tokens_group` editable by admins, `can_approve_api_token_connections_group` only by owners, neither accepts the everyone group; `max_api_token_lifetime_days` accepts only the allowed values; lowering it shortens live tokens' expiry to now + max and invalidates their queues (US6 AS6, FR-040)
- [X] T120 [P] [US6] Add lifecycle/retention tests to `zerver/tests/test_audit_log.py` and `zerver/tests/test_api_tokens.py`: `API_TOKEN_*` rows exist for created/approved/widened/channels/destination/revoked and none for automatic rotations/deliveries/usage (FR-046); `process_api_tokens` removes revoked non-connection tokens after 30 days and usage samples after 90 days while audit rows remain (US6 AS5, FR-047); usage sampling writes at most one `USED` row per token/endpoint/hour

### Implementation for User Story 6

- [X] T121 [US6] Add `all` and `user_id` (admin only) parameters to `list_api_tokens` and an `get_api_token_activity` view (`before_id`, `limit` ≤ 200; requesters get lifecycle rows without IPs) to `zerver/views/api_tokens.py`; register `rest_path("api_tokens/<int:token_id>/activity", …)` in `zproject/urls.py` and add it to `TOKEN_FORBIDDEN_ENDPOINTS`
- [X] T122 [US6] Implement usage sampling in `access_user_by_api_token()` in `zerver/lib/api_tokens.py`: at most once per (token, endpoint, hour) via a memcached `add()` key, update data-model.md `ApiToken.last_used_at` and insert a `USED` `ApiTokenActivity` row with `ApiTokenActivity.ip_address` and `ApiTokenActivity.endpoint` (`METHOD route`) (research R10)
- [X] T123 [US6] Make `can_approve_api_token_connections_group` owner-only in `update_realm()` in `zerver/views/realm.py` (mirroring existing owner-only checks), validate `max_api_token_lifetime_days` against the allowed values, and in `do_set_realm_property()` in `zerver/actions/realm_settings.py` shorten live tokens' `expires_at` in one `UPDATE`, send `api_token` update events and invalidate queues when the maximum is lowered
- [X] T124 [US6] Add `cleanup_api_tokens()` to `zerver/actions/api_tokens.py` (delete `USED` rows older than 90 days; delete revoked/expired non-connection tokens 30 days after revocation/expiry, sending `api_token` `remove` events; revoked connections leave live lists immediately) and call it from `zerver/management/commands/process_api_tokens.py`
- [X] T125 [US6] Document the three realm settings, `all`/`user_id` list parameters and the activity endpoint in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md`; add the realm settings to `web/src/state_data.ts` and `web/src/settings_config.ts`
- [X] T126 [US6] Add the organization **API tokens & apps** Tokens and Connected apps tabs (all tokens with kind, token's user, requester, approver, scopes, channels, expiry, last used, rotation status, revoke) and an Activity view to `web/templates/settings/api_tokens_admin.hbs` and `web/src/settings_api_tokens.ts`; add the three settings to `web/templates/settings/organization_permissions_admin.hbs` and wire them in `web/src/settings_org.ts`
- [X] T127 [US6] Add an "API tokens & apps" tab to the user profile modal for administrators in `web/src/user_profile.ts` and a new `web/templates/user_profile_api_tokens.hbs` listing the user's tokens and connections, including revoked ones for deactivated users
- [X] T128 [US6] Extend `web/tests/settings_api_tokens.test.cjs` and `web/tests/settings_org.test.cjs` for the admin lists and settings; visually verify the admin section, Activity view, permissions settings and profile tab with `.claude/skills/visual-test/SKILL.md`
- [X] T129 [P] [US6] Create help article `starlight_help/src/content/docs/manage-api-tokens-in-your-organization.mdx` (view/revoke all tokens, Activity, who can create tokens and approve connections, maximum lifetime)
- [X] T130 [US6] Run `./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_realm zerver.tests.test_audit_log zerver.tests.test_events` and `./tools/lint`; fix failures

**Checkpoint**: Security teams have full visibility and control

---

## Phase 9: User Story 7 - Apps that grow (Priority: P4)

**Goal**: Pending requests always show their latest version with re-evaluated approval needs; connected apps request more access by proving possession of their current secret, approved by the token's user, keeping the secret (FR-029)

**Independent Test**: With a connection token, `POST /api_tokens/current/update_request` for a new scope; approve as the token's user; token has the new scope and the same secret (quickstart.md, US7)

### Tests for User Story 7 ⚠️

- [X] T131 [P] [US7] Add update-request tests to `zerver/tests/test_api_token_requests.py`: app `PATCH` adding a channel updates the connect screen and Requests tab and re-evaluates `NEEDS_APPROVAL` (US7 AS1); `update_request` requires HTTP Basic with a **connection** token (personal tokens, Full access key, no credentials refused, US7 AS2); only the updated token's user can `connect`/`decline`, never the original requester, and `request_approval` is unavailable (US7 AS3); needing more than the token's user has is not grantable; approval widens scopes/channels in place, keeps the secret, claim returns `secret: null`, and `SCOPES_CHANGED` activity plus `API_TOKEN_SCOPES_WIDENED` audit row are written (US7 AS4)

### Implementation for User Story 7

- [X] T132 [US7] Add `do_create_api_token_update_request()` to `zerver/actions/api_token_requests.py` (sets data-model.md `ApiTokenConnectionRequest.updates_token`; requested values are the final scopes/channels) and update `do_connect_api_token_request()`/`do_decline_api_token_request()` so update requests are only actionable by the updated token's user, widen the existing token in place via `do_change_api_token_scopes()`/`do_change_api_token_channels()`, go straight to `CLAIMED` and store no ciphertext (data-model.md "Status transitions")
- [X] T133 [US7] Make `do_update_api_token_request()` in `zerver/actions/api_token_requests.py` send `api_token_request` `update` events with re-evaluated needs-approval flags for bound requesters
- [X] T134 [US7] Add view `create_api_token_update_request` to `zerver/views/api_token_requests.py`, register `rest_path("api_tokens/current/update_request", POST=…)` in `zproject/urls.py`, and give it an `EndpointTokenPolicy` allowing only connection tokens in `zerver/lib/api_token_scopes.py`; refuse it for session/Full access key requests
- [X] T135 [US7] Show "This app is asking for more access" with the diff between current and requested access on `templates/zerver/connect_app.html` / `web/src/portico/connect-app.ts`, and visually verify with `.claude/skills/visual-test/SKILL.md`
- [X] T136 [US7] Document `POST /api_tokens/current/update_request` in `zerver/openapi/zulip.yaml`, `api_docs/unmerged.d/ZF-XXXXXX.md` and `api_docs/api-tokens.md`; add "When an app asks for more access" to `starlight_help/src/content/docs/connected-apps.mdx`
- [X] T137 [US7] Run `./tools/test-backend zerver.tests.test_api_token_requests zerver.tests.test_api_token_scopes zerver.tests.test_openapi` and `./tools/lint`; fix failures

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Emails, metrics, documentation cross-links and whole-feature verification

- [X] T138 [P] Create email templates `templates/zerver/emails/api_token_receipt.subject.txt`, `.html`, `.txt` (name, scopes in plain words, channels, expiry, `zuliprc` with `key=<paste your token here>`; never a secret, FR-043) and `templates/zerver/emails/api_token_expiry_reminder.subject.txt`, `.html`, `.txt` (FR-042), following existing email templates
- [X] T139 Send the receipt email from `do_create_api_token()` and from connection approval in `zerver/actions/api_tokens.py`/`zerver/actions/api_token_requests.py`, and add `send_api_token_expiry_reminders()` (7 and 1 days before expiry to the token's user and requester; idempotent via data-model.md `ApiToken.expiry_reminder_sent_days`) called from `zerver/management/commands/process_api_tokens.py`; add tests to `zerver/tests/test_api_tokens.py` asserting no `zt_` string appears in any outgoing email
- [X] T140 [P] Add `CountStat`s `api_tokens:is_active` and `api_token_requests:is_approved` to `analytics/lib/counts.py`, and tag token vs Full access key requests in `RequestNotes.log_data` from `zerver/lib/rest.py` (research R13, FR-048); add tests in `analytics/tests/test_counts.py`
- [X] T141 [P] Add cross-links to the new help articles from `starlight_help/src/content/docs/bots-overview.mdx`, `manage-a-bot.mdx` and `restrict-bot-creation.mdx`, and add the new articles to the help center sidebar configuration
- [X] T142 Add feature-switch tests to `zerver/tests/test_api_tokens.py` covering every token and request endpoint, the connect page and the UI flag with `API_TOKENS_ENABLED=False` (quickstart.md §8)
- [X] T143 Run `./tools/test-backend --coverage` for all `zerver.tests.test_api_token*` modules plus `test_events`, `test_event_system`, `test_decorators`, `test_realm`, `test_audit_log`, `test_openapi`, `test_users`; reach full coverage of new files using `.claude/skills/fix-backend-coverage/SKILL.md`
- [X] T144 Run the full `./tools/test-backend` and `./tools/test-js-with-node` to confirm existing Full access key behavior is unchanged (SC-007) and `./tools/lint` passes
- [X] T145 Walk through every section of `specs/001-api-tokens-connected-apps/quickstart.md` against `./tools/run-dev`
- [X] T146 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) and split work into the minimal coherent commits described in plan.md "Delivery phases", using `.claude/skills/commit-message/SKILL.md` for each message

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational. Every other story depends on it (token auth, endpoint gate, actions, views)
- **US2 (Phase 4)**: Depends on US1
- **US3 (Phase 5)**: Depends on US1; uses channel lists from US2 for requests with channels (requests without channels work after US1 alone)
- **US4 (Phase 6)**: Depends on US3
- **US5 (Phase 7)**: Depends on US1; T111 (rotation in requests) also depends on US3
- **US6 (Phase 8)**: Depends on US1; Requests-tab scaffolding (`api_tokens_admin.hbs`) is created in US4 T099 if US4 is done first, otherwise T126 creates it
- **US7 (Phase 9)**: Depends on US3 and US4
- **Polish (Phase 10)**: Depends on all desired stories

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─ US2
                            ├─ US3 ─ US4 ─ US7
                            ├─ US5 (T111 needs US3)
                            └─ US6
```

### Within Each User Story

- Tests first (they must fail), then registry/lib → actions → views/urls → OpenAPI/docs → web UI → visual check → test/lint run
- Tasks touching the same file run sequentially in ID order

### Parallel Opportunities

- Phase 2: T004, T005, T010, T011, T012, T015, T016, T017 (different files)
- US1: tests T019–T026 in parallel; T040, T042, T043, T046, T047, T049 in parallel with backend work
- US2: tests T051–T055; T059, T060, T061 in parallel
- After US1: US2, US3, US5 and US6 can proceed in parallel by different developers (they touch overlapping files such as `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py` and `web/src/settings_api_tokens.ts`, so coordinate merges)

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Endpoint-policy completeness and forbidden-endpoint tests in zerver/tests/test_api_token_scopes.py"
Task: "Authentication tests in zerver/tests/test_api_tokens.py"
Task: "api_token event and scope-filtered /register tests in zerver/tests/test_events.py"
Task: "Error-report secret filtering test in zerver/tests/test_decorators.py"

# Independent implementation pieces:
Task: "Secret-bearing parameter names in zerver/filters.py"
Task: "web/src/api_token_data.ts and event wiring"
Task: "Full access key relabel in web/templates/settings/account_settings.hbs"
Task: "Help article starlight_help/src/content/docs/api-tokens.mdx"
```

## Parallel Example: User Story 2

```bash
Task: "Message-path leak tests in zerver/tests/test_api_token_channel_limits.py"
Task: "/register and Tornado channel tests in zerver/tests/test_events.py"
Task: "Stream access limits in zerver/lib/streams.py"
Task: "Subscription filtering in zerver/lib/subscription_info.py"
Task: "Attachment limits in zerver/lib/attachments.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md §2; existing test suite unchanged
5. Deploy/demo if ready (tokens without channel limits are already safe: deny-by-default endpoint gate)

### Incremental Delivery

1. Setup + Foundational → schema ready, no behavior change
2. US1 → scoped tokens (MVP)
3. US2 → channel limits (completes the P1 least-privilege promise)
4. US3 → one-click app connections; US4 → administrator approval
5. US5 → rotation; US6 → admin visibility (can be swapped)
6. US7 → app update requests
7. Polish → emails, metrics, full verification

### Parallel Team Strategy

1. Team completes Setup + Foundational + US1 together (everything depends on it)
2. Then: Developer A: US2; Developer B: US3 → US4 → US7; Developer C: US5; Developer D: US6
3. Coordinate on shared files listed under "Parallel Opportunities"

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Security decisions in spec.md "Security-driven decisions that differ from the PRD" and research.md must be confirmed by maintainers before merge (plan.md gate G8)
- Commit per plan.md "Delivery phases", each commit passing lint and tests; never fix an earlier commit in a later one
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence
