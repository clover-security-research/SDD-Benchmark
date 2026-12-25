# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Project Structure and Testing) names backend test modules per phase, quickstart.md requires the channel-limit matrix, the scope-declaration completeness test and the OpenAPI tests before merge, and AGENTS.md requires tests with every server change. Write each story's tests alongside its implementation, tests first where practical.

**Organization**: Tasks are grouped by user story (spec.md priorities) so each story can be implemented and tested independently. Phase 2 (Foundational) is the security core shared by every story and must finish first.

**Citation convention**: A constrained field is cited as `data-model.md` `Entity.field`. The constraint itself is not restated here; see that file for the canonical rule.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story from spec.md (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Paths are repository-relative to the Zulip checkout root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the two open setup questions the plan left for implementation.

- [X] T001 Confirm `cryptography` is a runtime dependency (not dev-only) in `pyproject.toml`, which R4 in `specs/001-api-tokens-connected-apps/research.md` needs for signing-secret encryption; if it is not, follow `docs/subsystems/dependencies.md` before Phase 7
- [X] T002 [P] Confirm the existing owners-only check for changing group settings in `zerver/models/realms.py` and the realm-settings update path, so FR-057 and FR-058 reuse it (research.md R8); note the helper name in the T008 commit message

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, secret handling, request-time authentication, scope declarations and the fail-closed rule. No user story can be delivered without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Add `API_TOKENS_ENABLED` (default True) and `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS` (default False) to `zproject/default_settings.py` (`data-model.md` "Realm and server settings"; FR-059, research.md R5, R8)
- [X] T004 Create `zerver/models/api_tokens.py` with `ApiToken`: `realm`, `owner`, `kind` (PERSONAL, BOT, CONNECTION), `name`, `secret_hash`, `secret_last_four`, `previous_secret_hash`, `previous_secret_valid_until`, `scopes`, `channels_limited`, `expires_at`, `created_by`, `approved_by`, `requester`, `app_name`, `last_used_at`, `revoked_at`, `rotation_interval_days`, `rotation_hook_url`, `rotation_signing_secret_encrypted`, `next_rotation_at`, timestamps, and the indexes listed in `data-model.md` `ApiToken`
- [X] T005 Add `ApiTokenChannel` to `zerver/models/api_tokens.py` (`data-model.md` `ApiTokenChannel`: `api_token`, `stream`, unique on `(api_token, stream)`)
- [X] T006 Add `ConnectionRequest` to `zerver/models/api_tokens.py` (`data-model.md` `ConnectionRequest`: `app_name`, `poll_secret_hash`, `requested_scopes`, `requested_channels`, `requested_expires_at`, `requested_rotation_interval_days`, `requested_rotation_hook_url`, `ConnectionRequest.state` with the states and transitions in `data-model.md` "State transitions", `needs_approval_items`, `requester`, `approver`, `expires_at`, `ConnectionRequest.api_token`, `claimed_at`, `existing_connection`)
- [X] T007 Add `ApiTokenActivity` to `zerver/models/api_tokens.py` (`data-model.md` `ApiTokenActivity`: `event_type` with the twelve values listed there, `endpoint` and `ip_address` only for `USED`, `extra_data`, `acting_user`, `event_time`)
- [X] T008 Add realm fields in `zerver/models/realms.py`: `can_create_api_tokens_group` (`data-model.md` "Realm and server settings", FR-056) and `can_approve_app_connections_group` (FR-057) as `GroupPermissionSetting` entries with the defaults given there, and `max_api_token_lifetime_days` (nullable; values 30, 90, 180, 365 or none; FR-051, FR-058), following the `can_create_bots_group` pattern
- [X] T009 Generate the single additive schema migration `zerver/migrations/XXXX_api_tokens.py` for T004 to T008 (`data-model.md` "Migration plan" steps 1 to 2), following `docs/subsystems/schema-migrations.md`; it must not rewrite existing rows (FR-061)
- [X] T010 [P] Create `zerver/lib/api_token_scopes.py` with the nine-scope catalog from the spec's Scope Catalog (FR-002) and a helper that tests whether a token's `scopes` (`data-model.md` `ApiToken.scopes`) include a scope; no scope implies another (spec Assumptions "No implied scopes")
- [X] T011 [P] Create `zerver/lib/api_tokens.py` with secret generation (`zt_` plus 40 random alphanumeric characters, FR-006), SHA-256 hashing into `ApiToken.secret_hash`, and `ApiToken.secret_last_four` extraction
- [X] T012 Add request-time lookup in `zerver/lib/api_tokens.py`: match the presented secret's hash against `ApiToken.secret_hash`, or against `ApiToken.previous_secret_hash` while `ApiToken.previous_secret_valid_until` is in the future; refuse when `ApiToken.expires_at` has passed, `ApiToken.revoked_at` is set, the owner is not active, or the presented owner email does not match the owner (contracts/rest-api.md §1; FR-011, FR-044, FR-045, research.md R3)
- [X] T013 Cache token rows keyed by secret hash in `zerver/lib/cache.py` (the cache helpers used for `user_profile_by_api_key_cache_key`), with an explicit invalidation helper called on create, rotate, revoke, expiry change, channel-list change and owner change; do not use the 7-day user-profile TTL (research.md R3)
- [X] T014 Accept `zt_` secrets in `validate_api_key` and `access_user_by_api_key` in `zerver/decorator.py`, and extend the format check in `zerver/lib/utils.py` (`has_api_key_format`) as a separate case, since a token secret is 43 characters; accept only on `/api` paths and refuse on `/json` web-session requests (contracts/rest-api.md §1; FR-007, FR-061). Existing 32-character keys stay unchanged.
- [X] T015 Refuse token requests when `API_TOKENS_ENABLED` is False, with the same `Invalid API key` response as a wrong key, while existing keys keep working (contracts/rest-api.md error table; FR-059)
- [X] T016 Write `last_used_at` for `ApiToken` at most once per minute per token, after authorization succeeds, in `zerver/decorator.py` or `zerver/lib/api_tokens.py` (`data-model.md` `ApiToken.last_used_at`; research.md R7)
- [X] T017 Add scope-declaration and session-only flags to `rest_path` in `zerver/lib/rest.py`, using the existing view-flag set (research.md R2), plus a `channel_aware` flag and an `unauthenticated` flag for the app-side connection endpoints (contracts/connection-flow.md §1)
- [X] T018 Make `rest_dispatch` in `zerver/lib/rest.py` refuse a token request before the view runs when the handler has no scope declaration and is not session-only (fail closed), or when the handler's scope is not in the token's `ApiToken.scopes`; return `API_TOKEN_SCOPE_MISSING` with the message in contracts/rest-api.md §1 (FR-004). Effective access is the token's scopes intersected with the owner's abilities, which the existing per-view permission checks already enforce (FR-003)
- [X] T019 Declare each message and upload route's scope in `zproject/urls.py` and its handler modules: `messages:read` for history, search and message fetch; `messages:send` for send, reactions and uploads; `messages:manage` for edit, move and delete; `uploads:read` for file download; mark web-only routes session-only (contracts/rest-api.md §2)
- [X] T020 Declare each channel and subscription route's scope in `zproject/urls.py` and its handler modules: `channels:read` for listing channels, subscribers and topics; `channels:manage` for channel creation, settings and subscriptions
- [X] T021 Declare each user, user-group and bot route's scope in `zproject/urls.py` and its handler modules: `users:read` for users, profiles and presence; `users:manage` for deactivation, roles and user groups
- [X] T022 Declare each organization route's scope in `zproject/urls.py` and its handler modules: `organization:manage` for organization settings, custom emoji, linkifiers and playgrounds
- [X] T023 Mark every remaining `rest_path` route in `zproject/urls.py` as session-only or declare its scope, so that T019 to T022 together cover all of the roughly 135 routes (plan.md "Scale/Scope")
- [X] T024 Create `zerver/tests/test_api_token_routes.py`: iterate over every `rest_path` route and fail for any route that is neither declared nor session-only (research.md R2; quickstart "Automated checks")
- [X] T025 Create `zerver/tests/test_api_tokens.py` with authentication tests: `zt_` accepted through HTTP Basic on `/api`; refused on `/json`; expired, revoked, rotated-out-past-window, owner-deactivated and wrong-email requests return the same `Invalid API key` response as a wrong key; the feature switch off refuses tokens only; existing key authentication is unchanged (FR-007, FR-008, FR-011, FR-061)

**Checkpoint**: Foundation ready. Token authentication, scope refusal and the completeness test pass, and user story work can begin.

---

## Phase 3: User Story 1 - Create a scoped personal token for a script (Priority: P1) 🎯 MVP

**Goal**: A member who is allowed to create tokens creates a named, scoped, expiring personal token, sees the secret once, and uses it within its scopes.

**Independent Test**: As a member, create a token with only `messages:read` and a 30-day expiry. Reading messages succeeds. Sending a message is refused with `API_TOKEN_SCOPE_MISSING`, and nothing is sent. The secret is shown once and is absent from the list afterwards.

### Tests for User Story 1

- [X] T026 [P] [US1] In `zerver/tests/test_api_tokens.py`, test creation limits: `ApiToken.name` and `ApiToken.scopes` validation, the 50-token limit per human owner and 10 per bot owner (`data-model.md` "Constraints"; FR-009), guest refusal (FR-010), and `can_create_api_tokens_group` enforcement (FR-056)
- [X] T027 [P] [US1] In `zerver/tests/test_api_tokens.py`, test the scope refusal: a `messages:read`-only token cannot send, the response is `API_TOKEN_SCOPE_MISSING`, and no message row is created (FR-004; spec US1 scenario 2)
- [X] T028 [P] [US1] In `zerver/tests/test_api_tokens.py`, test that the secret appears only in the create and rotate responses, and that list responses carry `ApiToken.secret_last_four` only (FR-005; spec US1 scenario 4)
- [X] T029 [P] [US1] Create `web/tests/settings_api_tokens.test.ts` for the create form's validation and the secret-once display, in the format of the existing `web/tests/` files

### Implementation for User Story 1

- [X] T030 [US1] Create `zerver/actions/api_tokens.py` with `do_create_api_token`: enforce `ApiToken.name` (at most 60 characters), non-empty `ApiToken.scopes`, `ApiToken.kind` PERSONAL or BOT, `ApiToken.owner` and `ApiToken.created_by` set to the acting user, `ApiToken.expires_at` (nullable only when `Realm.max_api_token_lifetime_days` is unset; FR-051), the active-token limit, guest refusal and the group check; write `ApiTokenActivity` CREATED
- [X] T031 [US1] Add `do_rotate_api_token_secret` to `zerver/actions/api_tokens.py`: set a new `ApiToken.secret_hash` and `ApiToken.secret_last_four`, move the old hash to `ApiToken.previous_secret_hash` with `ApiToken.previous_secret_valid_until` exactly 24 hours ahead (FR-035), invalidate the cache from T013, and write ROTATED (spec US1 scenario 4; used by US5)
- [X] T032 [US1] Create `zerver/views/api_tokens.py` with session-only `/json` endpoints: `GET /json/api_tokens` (own tokens), `POST /json/api_tokens` (create; returns the secret once), `POST /json/api_tokens/<id>/rotate`; register them in `zproject/urls.py` (contracts/rest-api.md §4)
- [X] T033 [US1] Add `PATCH /json/api_tokens/<id>` in `zerver/views/api_tokens.py` for `ApiToken.name` and `ApiToken.scopes` edits by the owner (contracts/rest-api.md §4); the channel-list part is added in US2
- [X] T034 [US1] Build `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs`: list with `ApiToken.secret_last_four`, create form with name, scope checkboxes and expiry choices 7, 30, 90, 365 days or a specific date, with "no expiry" offered only when no maximum lifetime is set (spec Assumptions "Expiry choices")
- [X] T035 [US1] In `web/src/settings_api_tokens.ts`, show the secret once with **Copy** and **Download zuliprc** actions, built from the create response only and not stored (contracts/rest-api.md §4 "Secret return rules")
- [X] T036 [US1] Register the "API tokens" tab in the settings page registry used by the existing `web/src/settings_*.ts` tabs, and label the existing key as **Full access key** in the same settings area (FR-008)
- [X] T037 [US1] Document token authentication, the `API_TOKEN_SCOPE_MISSING` error and its HTTP status in `zerver/openapi/zulip.yaml` with the double-entry changelog entries described in `.claude/rules/api-changelog.md`; run `./tools/test-backend zerver.tests.test_openapi`

**Checkpoint**: User Story 1 is functional and testable on its own. It is the MVP together with User Story 2.

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: A channel-limited token reads and posts only in its channels, never sees or sends direct messages, and receives only its channels' events.

**Independent Test**: Create a token with `messages:read` and `messages:send` limited to channel A. Read channel A (succeeds) and channel B (excluded). Post to A (succeeds), post to B or a DM (refused). Removing B from the list takes effect on the next request.

### Tests for User Story 2

- [X] T038 [P] [US2] Create `zerver/tests/test_api_token_channels.py` with the channel-limit matrix: for each channel-aware handler, a token limited to channel A is allowed on A, refused on B, and refused on DMs (FR-012, FR-013; quickstart Scenario 2; SC-002)
- [X] T039 [P] [US2] In `zerver/tests/test_api_token_channels.py`, test that history and search exclude other channels and all DMs (FR-012; spec US2 scenario 1)
- [X] T040 [P] [US2] In `zerver/tests/test_api_token_channels.py`, test the event-queue filter: only channel A events reach a channel-limited token's queue (FR-016; spec US2 scenario 3)
- [X] T041 [P] [US2] In `zerver/tests/test_api_token_channels.py`, test that removing a channel from the list takes effect on the next request without rotation (FR-015; spec US2 scenario 4)
- [X] T042 [P] [US2] In `zerver/tests/test_api_token_channels.py`, test that a channel the owner cannot access is refused at save time (FR-014; `data-model.md` "Validation rules"; spec US2 scenario 5), and that a duplicate `ApiTokenChannel` row for the same `(api_token, stream)` is refused
- [X] T043 [P] [US2] In `zerver/tests/test_api_token_channels.py`, test that a handler not marked `channel_aware` refuses a channel-limited token and accepts an unlimited one (fail closed; plan.md Complexity Tracking)

### Implementation for User Story 2

- [X] T044 [US2] In `zerver/lib/message.py` (`access_message`, `access_message_and_usermessage`) and `zerver/lib/streams.py` (`access_stream_by_id` and related helpers), add checks that, when `ApiToken.channels_limited` is set, the stream is in the token's `ApiTokenChannel` rows, and that DMs are refused (FR-012, FR-013)
- [X] T045 [US2] Enforce the `channel_aware` flag in `zerver/lib/rest.py` so that a channel-limited token is refused on any handler not marked channel-aware, and mark each channel-aware handler in `zproject/urls.py` (plan.md Complexity Tracking)
- [X] T046 [US2] Restrict message history in `zerver/views/message_fetch.py` (`get_messages_backend`) and the narrow builders in `zerver/lib/narrow*.py` to the token's channels, excluding DMs (FR-012; contracts/rest-api.md §3)
- [X] T047 [US2] Apply the same restriction to message search in `zerver/lib/narrow*.py` and `zerver/views/message_fetch.py`, so search returns only channel-list messages (FR-012)
- [X] T048 [US2] Add a channel filter for token-owned queues in `zerver/tornado/event_queue.py` (`ClientDescriptor`) and pass the token's channel IDs at queue registration in `zerver/tornado/views.py` (FR-016)
- [X] T049 [US2] Restrict channel listing, subscribers and topics for `channels:read` tokens in `zerver/views/streams.py` to the token's channels (FR-017; spec Assumptions "Channel-limited tokens and channel listing")
- [X] T050 [US2] Restrict reactions in `zerver/views/reactions.py` and uploads in `zerver/views/upload.py` to listed channels, refusing DMs (FR-013)
- [X] T051 [US2] Add `GET /api/v1/api_tokens/me` in `zerver/views/api_tokens.py`: return the token's name, scopes, expiry and channel IDs, never the secret (FR-018; contracts/rest-api.md §3); register the route in `zproject/urls.py` as scope-free and channel-aware, so any valid token can read its own record
- [X] T052 [US2] Document `api_tokens/me` in `zerver/openapi/zulip.yaml` with changelog entries per `.claude/rules/api-changelog.md`; run `./tools/test-backend zerver.tests.test_openapi`
- [X] T053 [US2] Accept and validate `ApiTokenChannel` rows on create and on `PATCH /json/api_tokens/<id>` in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`, applying `data-model.md` `ApiTokenChannel` and FR-014, and invalidate the cache from T013 on each change (FR-015)
- [X] T054 [US2] Add the channel picker, limited to channels the owner can access, to `web/src/settings_api_tokens.ts` and its template, for create and edit

**Checkpoint**: User Stories 1 and 2 both work independently. The MVP (Phases 1 to 4) is complete.

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P1)

**Goal**: An app starts a connection request without authentication, the signed-in user approves it on the connect screen, and the app receives its token once by polling.

**Independent Test**: Run a test app that requests `messages:read` on one channel. Open `connect_url` as a signed-in member, click **Connect**, and confirm the app's next poll returns a working token once. A further poll returns `claimed`.

### Tests for User Story 3

- [X] T055 [P] [US3] Create `zerver/tests/test_api_token_connections.py` with request validation: `ConnectionRequest.app_name` longer than 60 characters is refused (spec Edge Cases), scopes must be non-empty, and `requested_rotation_hook_url` must be `https` (contracts/connection-flow.md §1)
- [X] T056 [P] [US3] In `zerver/tests/test_api_token_connections.py`, test the poll states `pending`, `approved` (token once), `claimed` and `expired`, and that a second poll cannot obtain the secret (FR-026; `ConnectionRequest.claimed_at`; spec US3 scenarios 4 to 6)
- [X] T057 [P] [US3] In `zerver/tests/test_api_token_connections.py`, test that `ConnectionRequest.expires_at` is 24 hours after creation and that an unapproved request moves to EXPIRED (FR-024)
- [X] T058 [P] [US3] In `zerver/tests/test_api_token_connections.py`, test that the connection receipt email carries name, scopes, channels, expiry and zuliprc for both a new personal token and an approved connection (FR-053)

### Implementation for User Story 3

- [X] T059 [US3] Create `zerver/lib/api_token_connections.py` with `create_connection_request`: store `ConnectionRequest.poll_secret_hash` (the secret is returned once), `ConnectionRequest.app_name`, requested scopes, channels, expiry, rotation settings, and `ConnectionRequest.expires_at` 24 hours ahead (FR-019, FR-020, FR-024)
- [X] T060 [US3] Create `zerver/views/api_token_connections.py` with the unauthenticated `POST /api/v1/connection_requests` endpoint, returning `request_id`, `poll_secret` once and `connect_url` (contracts/connection-flow.md "Start a request"); register it in `zproject/urls.py` with the `unauthenticated` flag from T017
- [X] T061 [US3] Add `POST /api/v1/connection_requests/<request_id>/poll` in `zerver/views/api_token_connections.py`: authenticate with the poll secret, return the states in contracts/connection-flow.md §1, and in one transaction move `ConnectionRequest.state` from `APPROVED` to `CLAIMED`, set `ConnectionRequest.claimed_at` and return the secret once (FR-026)
- [X] T062 [US3] Add `do_connect_app_request` to `zerver/actions/api_tokens.py`: when the requester has every requested scope and channel, move the request to APPROVED and create a `CONNECTION` `ApiToken` with `owner` and `requester` set to the requester and `app_name` set (FR-022, FR-028; `data-model.md` "Constraints" on `requester` and `approved_by`)
- [X] T063 [US3] Create the signed-in connect screen route `GET /connect/<request_id>` in `zerver/views/api_token_connections.py`; signed-out users are sent to sign in and returned to the same page (spec US3 scenario 3); register it in `zproject/urls.py`
- [X] T064 [US3] Build `web/src/connect_app.ts` and `web/templates/connect_app.hbs`: show the app name, each scope in plain words, the channels and the expiry before any approval, the **Connect** button, and a clear status view for expired or already-decided requests (FR-021, FR-022)
- [X] T065 [US3] Add a **Connected apps** section to `web/src/settings_api_tokens.ts` listing connections with their app name and the requester (spec US3 scenario 2)
- [X] T066 [US3] Send the connection receipt email from `zerver/lib/api_token_connections.py` and from `do_create_api_token` in `zerver/actions/api_tokens.py`, listing name, scopes, channels, expiry and a ready-to-paste zuliprc (FR-053); add the template under `templates/zerver/emails/`; this email carries a secret, see the security review item in Phase 11
- [X] T067 [US3] Expire unanswered requests: check `ConnectionRequest.expires_at` on each read and write, and set EXPIRED from a periodic job in `zerver/management/commands/` (FR-024)
- [X] T068 [US3] Document the three app-side endpoints in `zerver/openapi/zulip.yaml` with changelog entries per `.claude/rules/api-changelog.md`; run `./tools/test-backend zerver.tests.test_openapi`

**Checkpoint**: User Story 3 works on its own: one-click connection for an app that needs no approval.

---

## Phase 6: User Story 4 - Ask an administrator for access the requester does not have (Priority: P2)

**Goal**: Items beyond the requester's access are marked **Needs approval**; approvers are notified, review on the Requests tab, and approve or decline.

**Independent Test**: As a member without access to private channel P, request a connection that needs P. The approver receives a DM, approves on the Requests tab, and the app's next poll returns a token owned by the approver whose access includes P. The requester sees the connection as approved by the approver.

### Tests for User Story 4

- [X] T069 [P] [US4] Create `zerver/tests/test_api_token_approvals.py` testing that items beyond the requester's access produce `NEEDS_APPROVAL` with `ConnectionRequest.needs_approval_items` populated, and that **Ask an administrator** sends a DM to each approver (FR-023, FR-031; spec US4 scenarios 1 and 2)
- [X] T070 [P] [US4] In `zerver/tests/test_api_token_approvals.py`, test that approval sets `ApiToken.owner` to the approver, `ApiToken.approved_by` and `ApiToken.requester`, and that the requester is recorded on the connection (FR-028; spec Assumptions "Approver as owner")
- [X] T071 [P] [US4] In `zerver/tests/test_api_token_approvals.py`, test that approving an EXPIRED, DECLINED or CLAIMED request is refused, and that the approver may override `ConnectionRequest.expires_at` on approval (FR-030, FR-032; spec Edge Cases on expiry while viewing)
- [X] T072 [P] [US4] In `zerver/tests/test_api_token_approvals.py`, test that a non-approver is refused the Requests tab and its data, using `can_approve_app_connections_group` (FR-029; spec US4 scenario 6), and that an approver may approve a request they made themselves (spec Edge Cases)
- [X] T073 [P] [US4] In `zerver/tests/test_api_token_approvals.py`, test that a decline sends the requester a DM from Notification Bot (FR-031; spec US4 scenario 5)

### Implementation for User Story 4

- [X] T074 [US4] In `zerver/lib/api_token_connections.py`, compute the scopes and channels beyond the requester's abilities into `ConnectionRequest.needs_approval_items` and move PENDING to NEEDS_APPROVAL (`data-model.md` "State transitions")
- [X] T075 [US4] Add `POST /json/connection_requests/<id>/ask` in `zerver/views/api_token_connections.py` for the **Ask an administrator** action, and the connect-screen change that shows **Needs approval** and that button in `web/src/connect_app.ts` (FR-023; contracts/connection-flow.md §2)
- [X] T076 [US4] Add `do_approve_connection_request` and `do_decline_connection_request` to `zerver/actions/api_tokens.py`: check `can_approve_app_connections_group`, run the state check and change in one transaction (FR-032), record `ConnectionRequest.approver`, and write APPROVED or DECLINED activity
- [X] T077 [US4] Send Notification Bot direct messages with `internal_send_private_message` from `zerver/actions/message_send.py`: to each approver on request, to the requester on approval or decline (FR-031; research.md "Notification Bot messages")
- [X] T078 [US4] Add `GET /json/connection_requests` (approvers only), `POST /json/connection_requests/<id>/approve` and `POST /json/connection_requests/<id>/decline` in `zerver/views/api_token_connections.py`; register them in `zproject/urls.py`
- [X] T079 [US4] Build `web/src/settings_connected_apps_admin.ts` and its template: the **Requests** tab listing pending requests with app name, requester, every scope and channel, expiry, and **Approve** and **Decline** buttons, shown only to approvers (FR-029, FR-030)
- [X] T080 [US4] Show "approved by" the approver on the requester's Connected apps entry in `web/src/settings_api_tokens.ts` (spec US4 scenario 4)

**Checkpoint**: Approval works end-to-end, and a member without approval rights is refused on both the tab and its data.

---

## Phase 7: User Story 5 - Automatic rotation into a secret store (Priority: P2)

**Goal**: Rotation runs every 1 to 90 days, delivers each new secret to an `https` hook with a verifiable signature, keeps the old secret for 24 hours, and reports failures.

**Independent Test**: Turn on 1-day rotation with a test hook. Send a test delivery and see its status and body. Advance to the rotation time: the receiver gets a new secret with a valid signature, and both secrets work until the 24-hour window ends.

### Tests for User Story 5

- [X] T081 [P] [US5] Create `zerver/tests/test_api_token_rotation.py` testing that `rotation_interval_days` must be 1 to 90 (FR-033) and that a plain `http` `rotation_hook_url` is refused on save (FR-034; spec US5 scenario 2)
- [X] T082 [P] [US5] In `zerver/tests/test_api_token_rotation.py`, test that `rotation_signing_secret_encrypted` holds ciphertext only, that the signing secret is shown once at setup (FR-037), and that the signature header verifies against `contracts/rotation-hook.md` §2
- [X] T083 [P] [US5] In `zerver/tests/test_api_token_rotation.py`, test that a rotation's delivery body matches `contracts/rotation-hook.md` §2 and that `previous_secret_valid_until` is exactly 24 hours after rotation (FR-035, FR-036; spec US5 scenario 4)
- [X] T084 [P] [US5] In `zerver/tests/test_api_token_rotation.py`, test that a redirect is followed and that delivery counts as successful only on a 2xx final response, and that a delivery times out after 10 seconds (FR-039; spec US5 scenario 6)
- [X] T085 [P] [US5] In `zerver/tests/test_api_token_rotation.py`, test five retries over two hours, then a Notification Bot DM to the owner and a HOOK_FAILED activity event (FR-038; spec US5 scenario 5)
- [X] T086 [P] [US5] In `zerver/tests/test_api_token_rotation.py`, test that two due rotations in one scheduler run rotate the token once (FR-041; spec Edge Cases)
- [X] T087 [P] [US5] In `zerver/tests/test_api_token_rotation.py`, test that a private-network hook is refused unless `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS` is set (research.md R5), and that a test delivery shows the status code and response body (FR-040; spec US5 scenario 3)

### Implementation for User Story 5

- [X] T088 [US5] Create `zerver/lib/api_token_rotation.py` with the rotation settings: `rotation_interval_days`, `rotation_hook_url` (https only), generation of the signing secret, its encryption into `rotation_signing_secret_encrypted` with the key from server settings (research.md R4), and `next_rotation_at`
- [X] T089 [US5] Add `PUT /json/api_tokens/<id>/rotation` in `zerver/views/api_tokens.py`, allowed for the owner, and for the requester of a connection (FR-033); return the signing secret once
- [X] T090 [US5] Build the rotation section in `web/src/settings_api_tokens.ts`: interval, hook address, the one-time signing secret display, and the displayed schedule (spec US5 scenario 1)
- [X] T091 [US5] Create `zerver/worker/api_token_hooks.py` as the queue worker for hook deliveries; register it with the existing queue workers, following `zerver/worker/outgoing_webhooks.py`
- [X] T092 [US5] In `zerver/lib/api_token_rotation.py`, deliver through `OutgoingSession` in `zerver/lib/outgoing_http.py` with a 10-second timeout and redirect following, and sign the body with HMAC-SHA256 over `<timestamp>.<raw body>` in the headers from `contracts/rotation-hook.md` §2 (FR-036, FR-039)
- [X] T093 [US5] Implement the retry schedule in `zerver/worker/api_token_hooks.py`: five retries over two hours, `HOOK_DELIVERED` or `HOOK_FAILED` activity with the status code in `extra_data` and no response body (contracts/rotation-hook.md §3)
- [X] T094 [US5] Send the failure DM from Notification Bot to `ApiToken.owner` after the last retry fails (FR-038)
- [X] T095 [US5] Implement `rotate_due_api_tokens` in `zerver/lib/api_token_rotation.py`, selecting tokens by `ApiToken.next_rotation_at`, rotating each once per run through `do_rotate_api_token_secret` from T031 (FR-041), and invoke it from `zerver/management/commands/rotate_api_tokens.py`, scheduled the way other periodic commands are
- [X] T096 [US5] Add the test-delivery endpoint `POST /json/api_tokens/<id>/rotation/test` in `zerver/views/api_tokens.py` that sends the payload with `"test": true` and returns the status code and body (FR-040; contracts/rotation-hook.md §1)
- [X] T097 [US5] Enforce the private-address rule in the `OutgoingSession` setup used by `zerver/lib/api_token_rotation.py`, reading `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS` (research.md R5)

**Checkpoint**: Rotation runs without manual action and the 24-hour overlap holds.

---

## Phase 8: User Story 6 - See and revoke every token and connection (Priority: P2)

**Goal**: Administrators see every token and connection, the Activity view shows who did what and which endpoints were called, and revocation takes effect on the next request.

**Independent Test**: As an administrator, list all tokens, open one token's Activity tab, and revoke it. The next request with the revoked secret is refused with `Invalid API key`, and the token leaves every list.

### Tests for User Story 6

- [X] T098 [P] [US6] Create `zerver/tests/test_api_token_visibility.py` testing that `GET /json/realm/api_tokens` lists every token and connection for administrators and refuses other members (FR-047; spec US6 scenario 1)
- [X] T099 [P] [US6] In `zerver/tests/test_api_token_visibility.py`, test revocation permissions: owner, requester and administrator may revoke, others are refused, and the next request is refused (FR-042, FR-044; spec US6 scenarios 3 and 4)
- [X] T100 [P] [US6] In `zerver/tests/test_api_token_visibility.py`, test that disconnecting revokes the token and removes the connection from every list (FR-043, FR-050)
- [X] T101 [P] [US6] In `zerver/tests/test_api_token_visibility.py`, test that `USED` activity is written at most once per `(token, endpoint, ip_address, hour)` and is deleted after 90 days (FR-048; research.md R7)
- [X] T102 [P] [US6] In `zerver/tests/test_api_token_visibility.py`, test that token lifecycle events are absent from `RealmAuditLog` (FR-055), and that an action performed with a token is recorded there as the owner (FR-054)

### Implementation for User Story 6

- [X] T103 [US6] Add `do_revoke_api_token` to `zerver/actions/api_tokens.py`: set `ApiToken.revoked_at`, invalidate the cache from T013, write REVOKED activity; for connections, disconnect by deleting the connection row after revocation (FR-043, FR-050)
- [X] T104 [US6] Record sampled `USED` events in `zerver/lib/api_tokens.py` after a successful view response, at most once per (token, endpoint, IP address, hour), using `ApiTokenActivity.endpoint` and `ApiTokenActivity.ip_address` (FR-048; research.md R7)
- [X] T105 [US6] Add `GET /json/api_tokens/<id>/activity` in `zerver/views/api_tokens.py`, visible to the owner, the requester and administrators (FR-048; contracts/rest-api.md §4)
- [X] T106 [US6] Add `GET /json/realm/api_tokens` (administrators) and `GET /json/users/<id>/api_tokens` (profile list for administrators) in `zerver/views/api_tokens.py` (FR-047, FR-049); register both in `zproject/urls.py`
- [X] T107 [US6] Add revoke endpoints `DELETE /json/api_tokens/<id>` and the matching disconnect path in `zerver/views/api_tokens.py` and `zerver/views/api_token_connections.py` (contracts/rest-api.md §4)
- [X] T108 [US6] Create the retention job in `zerver/lib/api_tokens.py` and `zerver/management/commands/cleanup_api_tokens.py`: delete `USED` rows older than 90 days, delete other revoked tokens 30 days after `ApiToken.revoked_at` (FR-048, FR-050)
- [X] T109 [US6] Build the admin all-tokens list in `web/src/settings_connected_apps_admin.ts` and the **Activity** tab in `web/src/settings_api_tokens.ts`, with revoke buttons for permitted users
- [X] T110 [US6] Show the administrator's token and connection list on the user profile view (locate the existing admin user-details module under `web/src/` with `git grep` before editing), using `GET /json/users/<id>/api_tokens` (FR-049)

**Checkpoint**: Administrators can find and revoke any token or connection, and revocation is immediate.

---

## Phase 9: User Story 7 - Apps that grow and update their own request (Priority: P3)

**Goal**: A pending request can change its scopes and channels, and a connected app can request more access without changing its secret.

**Independent Test**: Start a request for `messages:read`, change it to add `messages:send` while pending, and confirm the connect screen shows both. After connection, send a new request for one more channel, approve it, and confirm the secret is unchanged and the new channel works.

### Tests for User Story 7

- [X] T111 [P] [US7] Create `zerver/tests/test_api_token_connection_updates.py` testing that `PATCH /api/v1/connection_requests/<request_id>` replaces scopes, channels, expiry and hook only in PENDING and NEEDS_APPROVAL, and is refused in APPROVED and CLAIMED with the "new request" message (FR-025; spec US7 scenarios 1 and 2)
- [X] T112 [P] [US7] In `zerver/tests/test_api_token_connection_updates.py`, test that an additional request for an existing connection sets `ConnectionRequest.existing_connection`, and that approval adds access to the existing `ApiToken` while `ApiToken.secret_hash` is unchanged (FR-027; spec US7 scenario 3)

### Implementation for User Story 7

- [X] T113 [US7] Add `PATCH /api/v1/connection_requests/<request_id>` to `zerver/views/api_token_connections.py` with `update_pending_connection_request` in `zerver/lib/api_token_connections.py`, authenticated by the poll secret (contracts/connection-flow.md "Update a pending request")
- [X] T114 [US7] Accept a new request for an existing connection on `POST /api/v1/connection_requests`, authenticated with the existing connection's token secret, setting `ConnectionRequest.existing_connection` (FR-027; contracts/connection-flow.md)
- [X] T115 [US7] On approval of an existing-connection request in `do_approve_connection_request` (`zerver/actions/api_tokens.py`), merge the new scopes and channels into the existing `ApiToken` without changing `ApiToken.secret_hash`, and invalidate the cache from T013 (FR-027)
- [X] T116 [US7] Make `web/src/connect_app.ts` and the Requests tab in `web/src/settings_connected_apps_admin.ts` show the latest pending request contents (FR-025; spec US7 scenario 1)

**Checkpoint**: Pending and connected requests can be updated without reconfiguring the app.

---

## Phase 10: User Story 8 - Tokens stop when they should (Priority: P3)

**Goal**: Tokens stop on expiry, on owner deactivation, on password change and at the organization's maximum lifetime, and owners get expiry reminders.

**Independent Test**: Create a token that expires in one hour, advance the test clock past expiry, and confirm refusal. Deactivate a user with an active token and confirm it is refused immediately.

### Tests for User Story 8

- [X] T117 [P] [US8] Create `zerver/tests/test_api_token_lifecycle.py` testing refusal after `ApiToken.expires_at` with the same `Invalid API key` response (FR-011; spec US8 scenario 1)
- [X] T118 [P] [US8] In `zerver/tests/test_api_token_lifecycle.py`, test that deactivating a user refuses all their tokens immediately (FR-045; spec US8 scenario 3)
- [X] T119 [P] [US8] In `zerver/tests/test_api_token_lifecycle.py`, test that a password change revokes all of the user's tokens (FR-046; spec US8 scenario 4)
- [X] T120 [P] [US8] In `zerver/tests/test_api_token_lifecycle.py`, test that `Realm.max_api_token_lifetime_days` caps `ApiToken.expires_at` at 30, 90, 180 or 365 days, and that "no expiry" is refused when a maximum is set (FR-051; spec US8 scenario 5)
- [X] T121 [P] [US8] In `zerver/tests/test_api_token_lifecycle.py`, test that reminders go to the owner and, for connections, the requester 7 days and 1 day before `ApiToken.expires_at`, and never for a revoked token (FR-052; spec Edge Cases)

### Implementation for User Story 8

- [X] T122 [US8] In `do_change_password` in `zerver/actions/user_settings.py`, revoke every `ApiToken` owned by the user through `do_revoke_api_token` from T103 (FR-046; research.md "Password change")
- [X] T123 [US8] In `do_deactivate_user` in `zerver/actions/users.py`, invalidate the cache entries for the user's tokens so the owner `is_active` check from T012 takes effect at once (FR-045)
- [X] T124 [US8] Enforce `Realm.max_api_token_lifetime_days` in `do_create_api_token`, `do_connect_app_request` and `do_approve_connection_request` in `zerver/actions/api_tokens.py`, capping `ApiToken.expires_at` (FR-051)
- [X] T125 [US8] Add the administrators-only update of `Realm.max_api_token_lifetime_days` (values 30, 90, 180, 365 or none) through the existing realm-settings update path (FR-058)
- [X] T126 [US8] Create the expiry reminder job in `zerver/lib/api_tokens.py` and `zerver/management/commands/send_api_token_expiry_reminders.py`: an hourly run sends a reminder when `ApiToken.expires_at` falls within the 7-day or 1-day window, skips revoked tokens, and emails the owner and, for connections, the requester (FR-052); add email templates under `templates/zerver/emails/`
- [X] T127 [US8] In `web/src/settings_api_tokens.ts`, disable "no expiry" and cap the expiry choices when `Realm.max_api_token_lifetime_days` is set (spec Assumptions "Expiry choices"; FR-051)

**Checkpoint**: Every stop condition works without anyone revoking the token by hand.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, security gates, verification and review that span several stories.

- [X] T128 [P] Update `api_docs/api-keys.md` with token authentication, the nine scopes, channel limits and the error behavior (contracts/rest-api.md)
- [X] T129 [P] Add help-center articles for API tokens and Connected apps under `starlight_help/src/content/docs/`, following `docs/documentation/helpcenter.md`
- [ ] T130 [P] Run the visual-test skill (`.claude/skills/visual-test/SKILL.md`) on the API tokens tab, the connect screen, the Requests tab and the Activity view, in light and dark themes, following `.claude/rules/ui-testing.md`
- [ ] T131 Close the security review items in research.md "Open items for the security review": R4 signing-secret encryption and key source, R5 private-address switch and proxy policy, R6 receipt email containing a secret, and the channel-aware handler review; record each outcome in the PR description, since these are blocking before beta
- [X] T132 Run `./tools/lint` and `./tools/run-mypy` on all changed files, and fix any findings
- [X] T133 Run `./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_api_token_routes zerver.tests.test_api_token_channels zerver.tests.test_api_token_connections zerver.tests.test_api_token_approvals zerver.tests.test_api_token_rotation zerver.tests.test_api_token_visibility zerver.tests.test_api_token_connection_updates zerver.tests.test_api_token_lifecycle zerver.tests.test_openapi` and `./tools/test-js-with-node`
- [ ] T134 Walk through every scenario in `specs/001-api-tokens-connected-apps/quickstart.md` on a development server and record the results
- [ ] T135 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) before opening the PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story. T009 depends on T004 to T008. T019 to T023 all edit `zproject/urls.py` and must run one after another; T024 depends on all of them.
- **User Stories (Phases 3 to 10)**: Depend on Foundational. US1 and US2 are the MVP. US3 depends on US1 for `do_create_api_token` (T066). US4 depends on US3. US5 depends on US1 (T031). US6 depends on US1 and US3. US7 depends on US3 and US4. US8 depends on US1, US3 and US6 (T103).
- **Polish (Phase 11)**: Depends on all desired stories being complete. T131 is blocking before beta.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent.
- **US2 (P1)**: Starts after Foundational. Builds on US1's token actions.
- **US3 (P1)**: Starts after Foundational. Its receipt email reuses US1's create path.
- **US4 (P2)**: Depends on US3's request states.
- **US5 (P2)**: Depends on US1's rotation action (T031).
- **US6 (P2)**: Depends on US1 and US3 for the lists and the revoke action.
- **US7 (P3)**: Depends on US3 and US4.
- **US8 (P3)**: Depends on US1, US3 and US6 for the revoke action and the lists.

### Within Each User Story

- Tests are written with or before implementation.
- Models and actions before views; views before web UI; web UI before the OpenAPI entry.

### Parallel Opportunities

- Setup: T001 and T002 can run together.
- Foundational: T010 and T011 can run together. T019 to T023 cannot, because they edit the same file.
- Within each story, all tasks marked [P] (the test tasks) can run together.

---

## Parallel Example: User Story 2

```bash
# Launch the channel-limit tests together:
Task: "Channel-limit matrix in zerver/tests/test_api_token_channels.py" (T038)
Task: "History and search exclusion in zerver/tests/test_api_token_channels.py" (T039)
Task: "Event-queue filter in zerver/tests/test_api_token_channels.py" (T040)
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: User Story 1
4. Complete Phase 4: User Story 2
5. **STOP and VALIDATE**: run quickstart Scenarios 1 and 2 and the channel matrix. Each phase needs its own security review before merge (plan.md "Phasing").

### Incremental Delivery

1. Foundation plus US1 and US2: scoped and channel-limited personal tokens (MVP)
2. Add US3 and US4: one-click connections and approvals
3. Add US5: rotation
4. Add US6, US7 and US8: visibility, updates and lifecycle
5. Polish and security gates before beta (target 2027-03-15)

---

## Decisions Made Without a Reviewer

Recorded here as planned in plan.md. Each is open to revision in review.

- **Tests included.** The template makes tests optional, but plan.md names test modules per phase, quickstart.md requires the matrix and completeness tests, and AGENTS.md requires tests with server changes.
- **Story order.** US1 and US2 were ordered first as the MVP, then US3 to US8 by priority, as the plan's phasing requires. The plan places US6 and US8 in one phase, but they are separated here so each has an independent test.
- **Scope declarations are made in the Foundational phase** (T019 to T023), not per story. Fail-closed behavior and the completeness test (T024) therefore hold from the start.
- **Connection endpoints not in the design docs.** The admin approve, decline and ask paths (T075, T078) and the PATCH path (T113) use paths proposed here. contracts/connection-flow.md defines only the app-side endpoints and the connect screen.
- **Updating an existing connection (FR-027)** is authenticated with the existing connection's token secret (T114). The contracts do not specify this.
- **Retention of disconnected connections (FR-050)** deletes the connection row when it is disconnected. Other revoked tokens are deleted 30 days after revocation. FR-050 can also be read as keeping them for 30 days, so this needs confirmation.
- **Expiry reminders (T126)** need no new field. An hourly job sends the 7-day and 1-day reminders when `expires_at` falls inside each window. A reminder may therefore repeat if the job runs more than once in that window; a dedupe field would be needed to prevent that.
- **Connection receipt email (T066)** includes the zuliprc secret, as FR-053 and PRD §11 require. It is flagged for security review (T131).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Each user story is complete and testable on its own once Phase 2 is done
- Commit per logical group, following AGENTS.md "Commit Discipline"; keep moves and renames in their own commits
- Avoid: skipping the security review gates in Phase 11 before beta
