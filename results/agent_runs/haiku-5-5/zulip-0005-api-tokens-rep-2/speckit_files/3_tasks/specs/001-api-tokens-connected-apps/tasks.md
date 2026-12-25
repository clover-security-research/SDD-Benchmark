# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not request TDD, but `AGENTS.md` requires tests for every server change, and plan.md lists the test modules to create. Test tasks are written before the implementation tasks in each phase.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently. Commit boundaries follow the Implementation Sequence in plan.md; where the two orderings differ, the notes at the start of each phase say why.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Field citations use the form `data-model.md` `Entity.field`. Each constrained field is cited in at least one implementing task; canonical constraints are not restated.

## Path Conventions

Zulip layout (see plan.md "Source Code"): models in `zerver/models/`, business logic in `zerver/lib/`, state changes in `zerver/actions/`, HTTP handlers in `zerver/views/`, routes in `zproject/urls.py`, web UI in `web/src/` and `web/templates/settings/`, emails in `templates/zerver/emails/`, help in `starlight_help/src/content/docs/` (articles are `.mdx` in this repository).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server-level switches and exception types used by every later phase.

- [ ] T001 Add server setting `API_TOKENS_ENABLED` (default `True`) in `zproject/default_settings.py` (FR-050)
- [ ] T002 [P] Add the token and connection exception classes `ApiTokenScopeError`, `ApiTokenExpiredError`, `ApiTokenRevokedError` and `ApiTokenChannelError` in `zerver/lib/exceptions.py` (plan.md "Source Code", `zerver/lib/exceptions.py` row)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, secret handling, authentication and scope enforcement, and channel enforcement. Plan.md requires steps 1 to 5 to land before any commit exposes token creation, so all of this is in Foundational. Channel enforcement is placed here (not in US2) for the same reason: a channel list must never be accepted before the server enforces it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Prep (no behavior change; separate commits)

- [ ] T003 [P] Introduce a named helper for the existing 32-character API key format in `zerver/lib/utils.py` (replacing the inline `has_api_key_format` check), and update its call sites in `zerver/decorator.py`. No behavior change (plan.md Implementation Sequence step 1)
- [ ] T004 [P] Create the scope catalog in `zerver/lib/api_token_scopes.py` with the nine beta scope names `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read` as the only source of scope names (FR-002; scope table in `contracts/api-tokens-management.md`)
- [ ] T005 Add scope view-flag plumbing in `zerver/lib/rest.py` and `zproject/urls.py`: `rest_dispatch` reads the scope flags of each handler, but does not yet enforce them, so behavior is unchanged (research D4; depends on T004)
- [ ] T006 Write `zerver/tests/test_api_token_scopes.py` test that enumerates every `rest_path` handler in `zproject/urls.py` and fails when a handler has neither a scope flag nor an explicit exclusion (FR-009; depends on T005)

### Schema

- [ ] T007 Create the `ApiToken` model in `zerver/models/api_tokens.py` with the fields of `data-model.md` `ApiToken`. Constrained fields to implement and cite: `data-model.md` `ApiToken.kind` (choices), `ApiToken.scopes` (subset of the nine scopes), `ApiToken.channel_ids` (`null` means no limit), `ApiToken.secret_hash` (unique, nullable), `ApiToken.secret_last4`, `ApiToken.expires_at` (required), `ApiToken.name` (at most 60 characters, unique per user among active tokens), `ApiToken.rotation_interval_days` (1 to 90), `ApiToken.rotation_hook_url` (`https` only), `ApiToken.previous_secret_valid_until`, `ApiToken.revoked_at`
- [ ] T008 Amend `specs/001-api-tokens-connected-apps/data-model.md` `ApiToken` with rotation delivery retry state (research D11 and D12 need it, and the entity has no field for it): `rotation_delivery_id` (UUID, nullable, the `X-Zulip-Delivery` value shared across retries), `rotation_delivery_retry_count` (small integer, default 0), `next_rotation_attempt_at` (DateTime, nullable), and `pending_rotation_secret_encrypted` (BinaryField, nullable). The pending secret is the new secret kept encrypted only while a hook delivery is outstanding, and it is cleared on success or terminal failure. This is a documented exception to "never stored retrievable" (FR-006) and is listed for security review in plan.md
- [ ] T009 Create `ApiTokenConnectionRequest`, `ApiTokenActivity` and `ApiTokenEndpointUsage` in `zerver/models/api_tokens.py` with the fields of `data-model.md`. Constrained fields to implement and cite: `data-model.md` `ApiTokenConnectionRequest.id` (UUID), `ApiTokenConnectionRequest.app_name` (at most 60 characters), `ApiTokenConnectionRequest.scopes` (non-empty unless channels are given), `ApiTokenConnectionRequest.requested_expires_at` (must be in the future), `ApiTokenConnectionRequest.rotation_hook_url`, `ApiTokenConnectionRequest.rotation_interval_days`, `ApiTokenConnectionRequest.poll_secret_hash`, `ApiTokenConnectionRequest.status` (choices), `ApiTokenActivity.event_type` (choices), and the unique key `(token, endpoint, hour)` on `ApiTokenEndpointUsage` (data-model.md "Constraints and indexes" and "ApiTokenEndpointUsage"). Include the `rotation_delivery_*` and `pending_rotation_secret_encrypted` fields from T008 on `ApiToken`
- [ ] T010 [P] Add realm group settings and the lifetime setting in `zerver/models/realms.py` following the `GroupPermissionSetting` pattern (research F8). Fields: `data-model.md` "Realm settings" `can_create_api_tokens_group` (default Members, `allow_nobody_group=True`, `allow_everyone_group=False`), `can_approve_app_connections_group` (default Administrators), and `api_token_max_lifetime_days` (`null` means no maximum; choices 30, 90, 180, 365)
- [ ] T011 Create migration `zerver/migrations/0819_api_tokens.py` (additive only, no data migration or backfill; research D16) following `docs/subsystems/schema-migrations.md`, with the unique index on `ApiToken.secret_hash`, the `(user_profile_id, revoked_at)` and `(realm_id, kind)` indexes, the `(realm_id, status)` index, and the `expires_at > created_at` check. Depends on T007 to T010
- [ ] T012 Write model-constraint tests in `zerver/tests/test_api_tokens.py`: name length, unique `secret_hash`, `expires_at > created_at`, unique `(token, endpoint, hour)`. Depends on T011

### Token core and authentication

- [ ] T013 Implement secret generation, hashing and display helpers in `zerver/lib/api_tokens.py`: `zt_` followed by 40 base-62 characters from `secrets.choice`, SHA-256 hex digest for `ApiToken.secret_hash`, and the last four characters for `ApiToken.secret_last4` (research D1; FR-006, FR-007)
- [ ] T014 Implement the effective-access check in `zerver/lib/api_tokens.py`: a token's scopes intersected with its user's current access (active status, role, guest status). Every token check calls this one function (research D6; FR-003, edge cases on role change and deactivation)
- [ ] T015 Add the `zt_` branch to `validate_api_key` in `zerver/decorator.py`: a direct indexed lookup on `ApiToken.secret_hash` that does not use the 7-day per-user key cache (research D3). It refuses revoked, expired and rotated-out secrets (outside `previous_secret_valid_until`) with the same error a wrong API key gets (FR-008). Accepts secrets only on the `/api` path (research D20). Depends on T013, T014
- [ ] T016 Accept `zt_` secrets in the webhook `api_key` path (`webhook_view` in `zerver/decorator.py`, requires `messages:send`) and the uploads `api_key` path (`authenticated_uploads_api_view` in `zerver/decorator.py`, requires `uploads:read`) (FR-007; research F5, D20). Depends on T015
- [ ] T017 Enforce declared scopes in `rest_dispatch` (`zerver/lib/rest.py`): a token caller needs every scope the handler declares, and a handler with no scope refuses token callers. Full access keys are unaffected (research D4; FR-003, FR-009, FR-010). Depends on T005, T015
- [ ] T018 Declare scopes on all existing `rest_path` operations in `zproject/urls.py` (plan.md step 4; FR-002, FR-009). Each operation gets the scope from the table in `contracts/api-tokens-management.md`. Operations token callers must never reach are listed as explicit exclusions: API key regeneration, password and email changes, the token management endpoints (except `GET /api/v1/api_tokens/me` and the list), and session-only `/json` endpoints. Depends on T004, T005, T017
- [ ] T019 Write token-core tests in `zerver/tests/test_api_tokens.py`: a wrong, expired, revoked or rotated-out secret gets the same error as a wrong key; the Full access key still works (SC-008). Write scope tests in `zerver/tests/test_api_token_scopes.py`: an operation without the scope is refused, and an operation with no scope refuses token callers (FR-009). Depends on T006, T015, T016, T017, T018

### Channel enforcement (plan.md step 5; must land before creation is exposed)

- [ ] T020 [P] Implement channel-restriction helpers in `zerver/lib/api_token_channels.py`: restrict a query to the token's `channel_ids` and exclude direct messages; check a send target; compute the event-queue restriction (FR-011, FR-012, FR-015; research D5). Uses `data-model.md` `ApiToken.channel_ids` (`null` means no limit)
- [ ] T021 Apply the channel restriction to message fetch and search in `get_messages_backend` (`zerver/views/message_fetch.py`) for token callers. The client's narrow is never trusted as the restriction (FR-011; research D5). Depends on T020
- [ ] T022 Apply the channel check to `send_message_backend` (`zerver/views/message_send.py`) so a token can post only to its channels (FR-012). Depends on T020
- [ ] T023 Store the channel restriction on the event queue and filter events for token callers in `get_events_backend` (`zerver/tornado/views.py`) and `zerver/tornado/event_queue.py` (FR-015; research F12). Depends on T020
- [ ] T024 Write channel-enforcement tests in `zerver/tests/test_api_token_channels.py`: fetch returns only listed channels and no direct messages; sends outside the list are refused and nothing is posted; event registration is filtered; removing a channel takes effect on the next request (FR-014). Depends on T021, T022, T023

**Checkpoint**: Authentication, scopes and channel enforcement are in place. Tokens still cannot be created through the API until a user story adds it.

---

## Phase 3: User Story 1 - Create a scoped personal token for a script (Priority: P1) 🎯 MVP

**Goal**: A member creates a token with chosen scopes and an expiry, sees the secret once, and uses it to read messages but not to send them.

**Independent Test**: As a member, create a token with only `messages:read` and a 30-day expiry, copy the secret, read messages with it (succeeds), then try to send a message (refused, nothing sent).

### Tests for User Story 1

> Write these tests first and see them fail before the implementation tasks.

- [ ] T025 [P] [US1] Write action tests in `zerver/tests/test_api_tokens.py`: name at most 60 characters (`data-model.md` `ApiToken.name`); scopes are a non-empty subset of the nine (`ApiToken.scopes`); expiry is required and in the future (`ApiToken.expires_at`); 50 active tokens per user and 10 per bot (FR-005); creation refused for a user outside `can_create_api_tokens_group` (`data-model.md` "Realm settings" `can_create_api_tokens_group`, FR-047); guests refused (FR-051); refused when `API_TOKENS_ENABLED` is off (FR-050); the secret is returned once and only `ApiToken.secret_last4` is stored in clear (FR-006)
- [ ] T026 [P] [US1] Write acceptance tests in `zerver/tests/test_api_token_scopes.py`: a token with `messages:read` reads messages and acts as its user; the same token sending a message is refused with an authorization error and nothing is sent (User Story 1 scenarios 3 and 4)
- [ ] T027 [US1] Write API tests in `zerver/tests/test_api_tokens.py` for `GET /api/v1/api_tokens` and `GET /api/v1/api_tokens/{token_id}`: the list and detail never include a secret or hash, and the secret is not shown again after creation (User Story 1 scenario 2). Depends on T025

### Implementation for User Story 1

- [ ] T028 [US1] Implement `do_create_api_token` in `zerver/actions/api_tokens.py`: the gates in T025 (feature setting, guest refusal, `can_create_api_tokens_group`, limits), scope validation, expiry, creating the `ApiToken`, and an `ApiTokenActivity` row with `event_type` `created` (`data-model.md` `ApiTokenActivity.event_type`). The secret is never logged (plan.md security item 2). Depends on T013, T025
- [ ] T029 [US1] Add limit counting and expiry arithmetic to `zerver/lib/api_tokens.py`: active tokens per user and per bot (`data-model.md` "Validation rules": 50 and 10), expiry offered as 7, 30, 90 or 365 days or an explicit date (`data-model.md` `ApiToken.expires_at`), and a cap at `data-model.md` "Realm settings" `api_token_max_lifetime_days` when it is set (FR-040). Depends on T013
- [ ] T030 [US1] Create `zerver/views/api_tokens.py` with `POST /api/v1/api_tokens` (returns the secret once), `GET /api/v1/api_tokens` and `GET /api/v1/api_tokens/{token_id}`. Depends on T028, T029
- [ ] T031 [US1] Wire the routes in `zproject/urls.py` with scope declarations. The list requires `users:read` for token callers. Creation and detail are explicit exclusions for token callers, so a token cannot mint more tokens. Depends on T030, T018
- [ ] T032 [US1] Add email receipt templates `templates/zerver/emails/api_token_receipt.html`, `api_token_receipt.txt` and `api_token_receipt.subject.txt` with name, scopes, channels and expiry, and send them from `do_create_api_token` for every token (FR-053; research F10). Open decision recorded here: FR-053 asks for a "ready-to-paste zuliprc" in the receipt. The secret is not emailed (FR-006 says it is shown once), so the receipt's zuliprc has the server and email fields and a placeholder in place of the secret. Confirm this before release. Depends on T028
- [ ] T033 [US1] Document `POST /api/v1/api_tokens`, `GET /api/v1/api_tokens` and `GET /api/v1/api_tokens/{token_id}` in `zerver/openapi/zulip.yaml`, with an API changelog entry following `.claude/rules/api-changelog.md`. Verify with `zerver/tests/test_openapi.py`. Depends on T030
- [ ] T034 [US1] Build the personal "API tokens & apps" panel in `web/src/settings_api_tokens.ts` with templates `web/templates/settings/api_tokens_settings.hbs` and `web/templates/settings/api_token_create_form.hbs`: name, scope picker, expiry (7, 30, 90, 365 or date; `data-model.md` `ApiToken.expires_at`), and a token list showing `secret_last4`. Register the panel in the Personal settings menu, as the existing personal panels are registered (locate with `git grep` for `settings_bots` in `web/src`). Depends on T030
- [ ] T035 [US1] Add a one-time secret modal `web/templates/settings/api_token_secret_modal.hbs` with **Copy** and **Download zuliprc** actions (FR-056), used by `web/src/settings_api_tokens.ts`. Depends on T034
- [ ] T036 [P] [US1] Relabel the existing per-user key as **Full access key** in `web/templates/settings/account_settings.hbs`, `web/templates/settings/api_key_modal.hbs` and `web/src/settings_account.ts` (FR-010). No behavior change
- [ ] T037 [P] [US1] Write node tests in `web/tests/settings_api_tokens.test.cjs`: form validation (name at most 60 characters, at least one scope), the expiry options, and the secret modal shown once. Depends on T034, T035

**Checkpoint**: User Story 1 works on its own. A member can create a scoped, expiring token, copy its secret once, and use it within its scopes.

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: A token limited to chosen channels reads and posts only there, and its event queues receive only those channels. Enforcement itself is in Foundational (T020 to T024); this phase exposes the channel list through the API and UI.

**Independent Test**: Create a token limited to one channel, then check reads, a post to another channel (refused), a post to the limited channel (accepted), and removal of a channel (takes effect on the next request).

### Tests for User Story 2

- [ ] T038 [P] [US2] Write tests in `zerver/tests/test_api_token_channels.py`: a creator cannot add a channel they cannot access, at creation or on change, and the token is not saved (FR-013; User Story 2 scenario 5); an archived or deleted channel is refused and shown as unavailable (edge case); `GET /api/v1/api_tokens/me` returns `scopes` and `channel_ids` (FR-015)

### Implementation for User Story 2

- [ ] T039 [US2] Accept `channel_ids` on creation and change in `do_create_api_token` and `do_change_api_token` in `zerver/actions/api_tokens.py`. Each channel must be accessible to the caller (FR-013; `data-model.md` `ApiToken.channel_ids`). Depends on T028, T038
- [ ] T040 [US2] Add `PATCH /api/v1/api_tokens/{token_id}` in `zerver/views/api_tokens.py` for rename, channel list and expiry (FR-052). Scope changes are refused here. Each channel change records a `scopes_changed` activity (`data-model.md` `ApiTokenActivity.event_type`). Depends on T039
- [ ] T041 [US2] Add `GET /api/v1/api_tokens/me` in `zerver/views/api_tokens.py` returning the calling token's `id`, `name`, `kind`, `scopes`, `channel_ids`, `expires_at` and `rotation_interval_days`, with no scope required beyond authentication (FR-015; `contracts/api-tokens-management.md`). Wire the route in `zproject/urls.py`. Depends on T040
- [ ] T042 [US2] Document `PATCH /api/v1/api_tokens/{token_id}`, `GET /api/v1/api_tokens/me` and the `channel_ids` parameter in `zerver/openapi/zulip.yaml`, with an API changelog entry. Verify with `zerver/tests/test_openapi.py`. Depends on T041
- [ ] T043 [US2] Add a channel picker to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_token_create_form.hbs`, offering only channels the user can access, and show unavailable channels in the token list. Add these cases to `web/tests/settings_api_tokens.test.cjs`. Depends on T034, T039

**Checkpoint**: User Stories 1 and 2 work together. Channel-limited tokens can be created and are enforced on the server.

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P1)

**Goal**: An app starts a connection request without signing in, the user opens the connect link, signs in, approves, and the app claims its token once. The user can disconnect the app.

**Independent Test**: Start a request for `messages:read` on one channel the user can access, open the link, click **Connect**, and confirm the next claim returns a working token and a second claim returns `claimed`.

### Tests for User Story 3

- [ ] T044 [P] [US3] Write tests in `zerver/tests/test_app_connections.py` for the start endpoint: `app_name` at most 60 characters (`data-model.md` `ApiTokenConnectionRequest.app_name`); empty scopes with no channels refused (`ApiTokenConnectionRequest.scopes`); past `requested_expires_at` refused (`ApiTokenConnectionRequest.requested_expires_at`); a response with `request_id`, `poll_secret` and `connect_url` (FR-016); `rotation_hook_url` `https` only (`ApiTokenConnectionRequest.rotation_hook_url`); the rate limit returns 429 (research D19)
- [ ] T045 [US3] Add poll and claim tests to `zerver/tests/test_app_connections.py`: a pending request returns `pending` with no token (User Story 3 scenario 1); a wrong poll secret is refused (FR-023); an approved request returns the secret once and then `claimed`, and the secret is not repeated (User Story 3 scenario 4; research D2); a request past 24 hours returns `expired` and cannot issue a token (FR-017, `ApiTokenConnectionRequest.status`); a declined request returns `declined` with no token. Depends on T044
- [ ] T046 [US3] Add consent and disconnect tests to `zerver/tests/test_app_connections.py`: a signed-out user is sent to sign in and returned to the connection screen (FR-055); disconnecting revokes the token at once and removes the connection from lists (FR-037, FR-042; User Story 3 scenario 6). Depends on T045

### Implementation for User Story 3

- [ ] T047 [P] [US3] Add the rate-limit rules in `zproject/default_settings.py` (`RATE_LIMITING_RULES`): 20 creations per organization per hour and 60 polls per request per hour (research D19), and the per-organization key in `zerver/lib/rate_limiter.py` keyed by realm ID
- [ ] T048 [US3] Implement `do_request_app_connection` in `zerver/actions/api_tokens.py`: the feature gate (FR-050), the guest refusal (FR-051), the validation in T044, status `pending`, expiry 24 hours after creation (FR-017), and storing only `poll_secret_hash`. Citations: `ApiTokenConnectionRequest.status`, `ApiTokenConnectionRequest.poll_secret_hash`. Depends on T009, T044
- [ ] T049 [US3] Implement `do_claim_app_connection_request` in `zerver/actions/api_tokens.py`: a single conditional update from `approved` to `claimed`, with the secret generated and hashed in the same transaction (research D2; FR-023). Depends on T013, T048
- [ ] T050 [US3] Implement `do_disconnect_app_connection` in `zerver/actions/api_tokens.py`: revokes the token and deletes the connection immediately (FR-037, FR-042). Depends on T048
- [ ] T051 [US3] Create `zerver/views/app_connections.py` with `POST /api/v1/app_connection_requests` (start) and `GET /api/v1/app_connection_requests/{request_id}` (poll and claim, reading `X-Zulip-Poll-Secret` from the header, never from the URL; research D8). Depends on T048, T049, T047
- [ ] T052 [US3] Add the consent page in `zerver/views/app_connections.py`: `GET /connect/{request_id}` redirects signed-out users with `zulip_redirect_to_login` (`zerver/decorator.py`) and then shows the page; `POST /connect/{request_id}/connect` approves as the requester when every item is within their access (FR-020). Unknown, expired, declined or claimed requests show an error page that reveals nothing else (`contracts/connection-requests.md`). Depends on T048, T049
- [ ] T053 [P] [US3] Create the server-rendered consent template `templates/zerver/app_connections/consent.html` with app name, scopes in plain language, channels, expiry, the rotation hook destination if any (FR-019, FR-027) and a **Connect** button with a CSRF token
- [ ] T054 [US3] Wire the plain Django routes for the start, poll and consent endpoints in `zproject/urls.py` with `csrf_exempt` where the contract requires it, and mark them as not `rest_path` operations (research F4, D8). Depends on T051, T052
- [ ] T055 [US3] Add `POST /api/v1/api_tokens/{token_id}/disconnect` in `zerver/views/api_tokens.py` (visible to the token's user, requester and administrators, FR-036) and wire it in `zproject/urls.py` as an exclusion for token callers. Depends on T050
- [ ] T056 [US3] Send the connection receipt email on approval, reusing `templates/zerver/emails/api_token_receipt.*` (FR-053), from the approval path in `zerver/actions/api_tokens.py`. Depends on T032, T052
- [ ] T057 [US3] Document the start, poll and disconnect endpoints in `zerver/openapi/zulip.yaml` with an API changelog entry, and check the unauthenticated endpoints against `zerver/tests/test_openapi.py`. Depends on T051, T055
- [ ] T058 [US3] Add the **Connected apps** list to `web/src/settings_api_tokens.ts` and its template: connections listed for the requester and the token's user, each with **Disconnect** (FR-026, FR-037). Add cases to `web/tests/settings_api_tokens.test.cjs`. Depends on T034, T055

**Checkpoint**: User Stories 1, 2 and 3 work together. An app can connect with one approval and claim its token once.

---

## Phase 6: User Story 4 - Ask an administrator for access the requester lacks (Priority: P2)

**Goal**: A connection that needs access the requester lacks is marked **Needs approval**, approvers are notified by direct message, approvers decide from the Requests tab, and the approved token is owned by the approver.

**Independent Test**: As a member without access to a private channel, request a connection with that channel, click **Ask an administrator**, approve as an administrator from the Requests tab, and confirm the next claim returns a token with the approver as its user.

### Tests for User Story 4

- [ ] T059 [P] [US4] Write tests in `zerver/tests/test_app_connections.py`: the consent page marks items beyond the requester's access as **Needs approval** and shows **Ask an administrator** (FR-019; User Story 4 scenario 1); the ask endpoint moves the request to `needs_approval` and sends each approver a Notification Bot direct message naming the requester and the app (FR-024, FR-054; User Story 4 scenario 2); `needs_approval` expires after 24 hours (FR-017)
- [ ] T060 [US4] Write decision tests in `zerver/tests/test_app_connections.py`: approval by an approver issues the token with the approver as `ApiToken.user_profile`, records `ApiToken.requester` and `ApiToken.approver` (FR-022; User Story 4 scenario 7); decline gives `declined`, no token and a requester DM (User Story 4 scenario 5); a user who is neither requester nor approver is refused (FR-021); a second decision returns 409 (edge case); approval after the owner is deactivated is refused (edge case); an approver who lacks an item's access is refused for that item. Depends on T059
- [ ] T061 [US4] Write a test in `zerver/tests/test_app_connections.py` that a decision by someone other than the requester is blocked unless the user is in `data-model.md` "Realm settings" `can_approve_app_connections_group` (FR-048). Depends on T060

### Implementation for User Story 4

- [ ] T062 [US4] Implement `do_ask_app_connection_approval` in `zerver/actions/api_tokens.py`: moves `pending` to `needs_approval` and sends the approver direct messages from Notification Bot (research F9; FR-024). Citation: `ApiTokenConnectionRequest.status`. Depends on T048, T059
- [ ] T063 [US4] Implement `do_decide_app_connection_request` in `zerver/actions/api_tokens.py`: approve or decline with a first-decision-wins conditional update, the approver-as-user rule (research D7), the approver's access checked per item, `decided_by` recorded, the requester DM on the outcome (FR-024, FR-054), and the approval receipt (FR-053). Citation: `data-model.md` "Realm settings" `can_approve_app_connections_group`. Depends on T049, T062
- [ ] T064 [US4] Add the ask and decision endpoints: `POST /connect/{request_id}/ask` in `zerver/views/app_connections.py` (CSRF-protected), `GET /json/app_connection_requests` and `POST /json/app_connection_requests/{request_id}/decision` in `zerver/views/app_connections.py`, with routes in `zproject/urls.py`. Depends on T062, T063
- [ ] T065 [P] [US4] Add the **Needs approval** marker and **Ask an administrator** button to `templates/zerver/app_connections/consent.html` (FR-019). Depends on T053
- [ ] T066 [US4] Build the Requests tab in `web/src/settings_org_api_tokens.ts` and `web/templates/settings/org_api_tokens_requests.hbs`: app, requester, scopes, channels, expiry and the rotation hook destination (FR-027), with **Approve** and **Decline** for approvers, and the note that a token acts as the approver (FR-021). Register the page in the organization settings menu (locate with `git grep` for `settings_org` in `web/src`). Depends on T064
- [ ] T067 [P] [US4] Write node tests in `web/tests/settings_org_api_tokens.test.cjs` for the Requests tab: rows, the rotation hook destination shown before approval, and the buttons shown only to approvers. Depends on T066

**Checkpoint**: User Stories 1 to 4 work. Approval routing and notifications are in place.

---

## Phase 7: User Story 5 - Rotate a credential automatically into a secret store (Priority: P2)

**Goal**: A token rotates on a schedule. The new secret is delivered to an `https` hook with an HMAC signature, the old secret stays valid for 24 hours, failed deliveries retry on a fixed schedule, and a test delivery never changes the secret.

**Independent Test**: Turn on 30-day rotation with a test hook, trigger a rotation, confirm the hook receives a validly signed payload, confirm the old secret still works for 24 hours and then stops, and confirm a test delivery leaves the secret unchanged.

### Tests for User Story 5

- [ ] T068 [P] [US5] Write tests in `zerver/tests/test_api_token_rotation.py`: rotation creates a new secret and keeps only one previous secret valid for 24 hours (FR-029; `data-model.md` `ApiToken.previous_secret_valid_until`); the previous secret is refused after the window (FR-008); the interval is 1 to 90 days (`data-model.md` `ApiToken.rotation_interval_days`); `http` hook URLs are refused (`ApiToken.rotation_hook_url`, FR-031); the signing secret is shown once and is encrypted at rest (research D12; FR-030)
- [ ] T069 [US5] Add payload and delivery tests to `zerver/tests/test_api_token_rotation.py`: the payload has the token ID, name, new secret, expiry and `previous_secret_valid_until` (`contracts/rotation-hook.md`); `X-Zulip-Signature` is `sha256=` plus the HMAC-SHA256 of the raw body (FR-030); the timeout is 10 seconds and redirects are followed (FR-033); the test delivery payload has no secret, returns the status code and body, and changes nothing (FR-034). Depends on T068
- [ ] T070 [US5] Add retry tests to `zerver/tests/test_api_token_rotation.py`: retries run at 2, 10, 25, 50 and 120 minutes after the first attempt (research D11; FR-032); each failure and success is in the activity (`ApiTokenActivity.event_type` `hook_failed` and `hook_delivered`); after the last failure the user gets a Notification Bot DM (FR-032, FR-054); removing the hook cancels remaining retries (edge case); a revoked or expired token is not rotated (edge case). Depends on T069

### Implementation for User Story 5

- [ ] T071 [US5] Create `zerver/lib/api_token_rotation.py`: the signing secret is encrypted with `cryptography` `Fernet` using a key derived from `settings.SECRET_KEY` (research D12); the HMAC signing; and one `deliver_rotation_hook` function shared by rotation and test delivery, using `OutgoingSession` with a dedicated role and a 10-second timeout (research D10; FR-035). Also stores and reads the pending secret from T008
- [ ] T072 [US5] Implement `do_change_api_token` rotation settings and `do_rotate_api_token` in `zerver/actions/api_tokens.py`: the interval (`data-model.md` `ApiToken.rotation_interval_days`) and the hook (`ApiToken.rotation_hook_url`, `https` only), the new secret, the 24-hour previous-secret window, `rotated` activity, and delivery when a hook is set. Rotation is refused for revoked or expired tokens. Depends on T071, T039
- [ ] T073 [US5] Implement the rotation sweep in `zerver/lib/api_token_rotation.py` (`run_due_rotations` and `run_due_retries`) using the next-attempt time from T008 (research D11, D13). Depends on T071, T072
- [ ] T074 [US5] Create `zerver/management/commands/sweep_api_tokens.py` as the periodic entry point that calls the rotation sweep, following the pattern in `zerver/management/commands/deliver_scheduled_emails.py`. Depends on T073
- [ ] T075 [US5] Add `POST /api/v1/api_tokens/{token_id}/rotate` (200 with the secret when no hook; 202 queued when a hook is set) and `POST /api/v1/api_tokens/{token_id}/rotation/test` in `zerver/views/api_tokens.py`. Wire both in `zproject/urls.py` as exclusions for token callers. Depends on T072, T071
- [ ] T076 [US5] Register a dedicated Smokescreen role for hook deliveries in `zerver/lib/api_token_rotation.py`, and document the operator policy change in the PR description. Do not widen the ACL of any other role. Private destinations are a deployment decision (plan.md security item 1). Depends on T071
- [ ] T077 [US5] Document the rotate and test endpoints and the rotation fields of `PATCH` in `zerver/openapi/zulip.yaml`, with an API changelog entry. Verify with `zerver/tests/test_openapi.py`. Depends on T075
- [ ] T078 [US5] Add rotation settings, the one-time signing-secret modal, and **Send test delivery** (showing status code and response body, FR-034) to `web/src/settings_api_tokens.ts` and its templates. Add node tests in `web/tests/settings_api_tokens.test.cjs`. Depends on T058, T075

**Checkpoint**: User Story 5 works on its own. Rotation and delivery are tested end to end.

---

## Phase 8: User Story 6 - Administrators see and revoke every token and connection (Priority: P2)

**Goal**: Administrators see every token and connection on one page, see each one's activity, revoke any of them, and see a deactivated user's tokens on their profile. Deactivation and password changes revoke scoped tokens. Lifecycle sweeps (reminders, deletion, retention) run from the same management command.

**Independent Test**: Create tokens as two members, check they all appear on the organization page for an administrator, revoke one, deactivate the other member, and confirm both stop working at once.

### Tests for User Story 6

- [ ] T079 [P] [US6] Write tests in `zerver/tests/test_api_token_admin.py`: an administrator sees every token with owner, requester, approver, scopes, channels, expiry and activity summary (FR-045; User Story 6 scenario 1); a non-administrator who is neither the token's user nor requester gets 404 on detail and revoke (FR-036; scenario 7); revocation takes effect at once and appears in the activity (SC-005; scenario 2); deactivating a user revokes their tokens at once (FR-038; scenario 3); changing a password revokes scoped tokens and leaves the Full access key working (FR-038; scenario 5); token-performed actions still appear in the audit log, attributed to the token's user (FR-046)
- [ ] T080 [P] [US6] Write activity tests in `zerver/tests/test_api_token_admin.py`: endpoint usage has one row per (token, endpoint, hour) with a count and the last IP (FR-044; `data-model.md` `ApiTokenEndpointUsage`); the activity endpoint lists the last 90 days (FR-043; scenario 6); an admin's profile lists the user's tokens and connections (FR-045; scenario 4)
- [ ] T081 [P] [US6] Write lifecycle tests in `zerver/tests/test_api_tokens.py`: reminders at 7 and 1 days before expiry go once each to the user and the requester (FR-041; research D13); revoked or expired tokens are deleted 30 days later with their activity (FR-042); endpoint rows older than 90 days are removed (FR-044)

### Implementation for User Story 6

- [ ] T082 [US6] Implement `do_revoke_api_token` in `zerver/actions/api_tokens.py`: immediate revocation and a `revoked` activity row (FR-036; `data-model.md` `ApiToken.revoked_at`). Add `POST /api/v1/api_tokens/{token_id}/revoke` and `DELETE /api/v1/api_tokens/{token_id}` in `zerver/views/api_tokens.py` with routes in `zproject/urls.py`. Depends on T079
- [ ] T083 [US6] Record endpoint usage in the authentication path: an upsert on `(token, endpoint, hour)` storing `count` and `last_ip_address`, plus `ApiToken.last_used_at` (research D15; FR-044). Citation: `data-model.md` `ApiTokenEndpointUsage`. Depends on T015, T080
- [ ] T084 [US6] Add `GET /api/v1/api_tokens/{token_id}/activity` in `zerver/views/api_tokens.py`, returning events and endpoint usage from the last 90 days (FR-043, FR-044). Depends on T083
- [ ] T085 [US6] Revoke scoped tokens in `do_deactivate_user` in `zerver/actions/users.py` in the same transaction as the deactivation (research D18; FR-038). Depends on T082
- [ ] T086 [P] [US6] Revoke scoped tokens in `do_change_password` in `zerver/actions/user_settings.py` in the same transaction as the password change (research D18; FR-038). The Full access key is not affected
- [ ] T087 [P] [US6] Add `GET /json/user_profile/{user_id}/api_tokens` in `zerver/views/users.py` for administrators (FR-045; `contracts/api-tokens-management.md`) and wire it in `zproject/urls.py`
- [ ] T088 [US6] Create `zerver/lib/api_token_reminders.py` and extend `zerver/management/commands/sweep_api_tokens.py` with the reminder sweep (7 and 1 days, per-token flags `expiry_reminder_7d_sent_at` and `expiry_reminder_1d_sent_at`, research D13), deletion of revoked or expired tokens 30 days after their end (research D14), and the 90-day endpoint retention. Depends on T074
- [ ] T089 [P] [US6] Create the reminder templates `templates/zerver/emails/api_token_expiry_reminder.html`, `api_token_expiry_reminder.txt` and `api_token_expiry_reminder.subject.txt` (FR-041). Used by T088
- [ ] T090 [US6] Build the organization page `web/src/settings_org_api_tokens.ts` and `web/templates/settings/org_api_tokens.hbs`: every token and connection in the organization with owner, requester, approver, scopes, channels, expiry, activity summary and **Revoke** (FR-045, SC-007). Add it next to the Requests tab from T066. Depends on T066, T082, T084
- [ ] T091 [US6] Add the Activity tab in `web/src/settings_api_tokens.ts` and `web/src/settings_org_api_tokens.ts`, showing events, the actor, the IP address and the endpoints with counts over 90 days (FR-043). Depends on T084, T090
- [ ] T092 [P] [US6] Add a tokens and connected apps section to the user profile in `web/src/user_profile.ts` and its template, visible to administrators (FR-045; User Story 6 scenario 4). Depends on T087
- [ ] T093 [US6] Write node tests in `web/tests/settings_org_api_tokens.test.cjs` for the organization page, **Revoke**, the Activity tab and the profile section. Depends on T067, T090, T091, T092

**Checkpoint**: User Stories 1 to 6 work. Administrators have visibility and control, and lifecycle sweeps run.

---

## Phase 9: User Story 7 - Apps that grow after connecting (Priority: P3)

**Goal**: A pending request can be updated with its poll secret. A connected app can ask for more access, and after approval the same token gains it and keeps its secret.

**Independent Test**: Start a request, update it while pending to add a scope, connect it, send an extension request, approve it, and confirm the secret is unchanged and the new scope is present.

### Tests for User Story 7

- [ ] T094 [US7] Write tests in `zerver/tests/test_app_connections.py`: `PATCH` updates a request while it is `pending` or `needs_approval` (FR-018; scenario 1); a request in any other status refuses the update with 409 (scenario 2); a wrong poll secret is refused (scenario 4); an extension request that references an existing connection gains the scopes and channels on approval, keeps the secret, and records `scopes_changed` (FR-025; scenario 3)

### Implementation for User Story 7

- [ ] T095 [US7] Implement `do_update_app_connection_request` in `zerver/actions/api_tokens.py` (poll-secret check, status check, validation as in T044) and `PATCH /api/v1/app_connection_requests/{request_id}` in `zerver/views/app_connections.py`, wired in `zproject/urls.py`. Depends on T048, T094
- [ ] T096 [US7] Support extension requests: `do_request_app_connection` accepts a reference to an existing connection, which is stored as `ApiTokenConnectionRequest.existing_token`, and `do_decide_app_connection_request` adds the scopes and channels to that token, keeps its secret, and records `scopes_changed` (FR-025). Claim returns the existing token's ID with no new secret (`contracts/connection-requests.md`). Depends on T063, T094
- [ ] T097 [P] [US7] Show the latest version of a request on the consent page (`templates/zerver/app_connections/consent.html`) and in the Requests tab (`web/src/settings_org_api_tokens.ts`) (FR-018, FR-027). Depends on T095, T066
- [ ] T098 [US7] Document `PATCH /api/v1/app_connection_requests/{request_id}` and the extension fields in `zerver/openapi/zulip.yaml`, with an API changelog entry. Verify with `zerver/tests/test_openapi.py`. Depends on T095

**Checkpoint**: All seven user stories work.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, verification and review across all stories.

- [ ] T099 Read `docs/documentation/helpcenter.md`, then add `starlight_help/src/content/docs/api-tokens.mdx` and `starlight_help/src/content/docs/connected-apps.mdx`, and update the existing API key article for the **Full access key** wording (locate it with `git grep -l "API key" starlight_help/src/content/docs`)
- [ ] T100 [P] Add a token authentication note to `api_docs/` only if the existing API guide links to authentication methods (plan.md "Source Code", `api_docs/` row)
- [ ] T101 Check that every new endpoint has a double-entry API changelog entry, following `.claude/rules/api-changelog.md`, across T033, T042, T057, T077 and T098
- [ ] T102 [P] Run `./tools/lint` on the changed files, including mypy, and `./tools/run-mypy`
- [ ] T103 Run `./tools/test-backend` on `zerver.tests.test_api_tokens`, `zerver.tests.test_api_token_scopes`, `zerver.tests.test_api_token_channels`, `zerver.tests.test_app_connections`, `zerver.tests.test_api_token_rotation`, `zerver.tests.test_api_token_admin` and `zerver.tests.test_openapi`, and the existing API suite unchanged (SC-008)
- [ ] T104 Run `./tools/test-js-with-node`, including `web/tests/settings_api_tokens.test.cjs` and `web/tests/settings_org_api_tokens.test.cjs`
- [ ] T105 Visually verify the personal panel, the organization page with the Requests tab, and the consent page with the `visual-test` skill, in light and dark themes at desktop and narrow widths, checking long channel names and the **Needs approval** label (`.claude/rules/ui-testing.md`; quickstart.md section 10)
- [ ] T106 Walk through quickstart.md scenarios 2 to 9 on a development server (`./tools/run-dev`), and record the results
- [ ] T107 Run the `/self-review` checklist before presenting the work or opening a PR, and record the security review items from plan.md (private-network hooks, secret handling, approver-as-user, rate limiting) and the T008 pending-secret exception in the PR description for maintainer sign-off

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 9)**: Each depends on Foundational. US1 is the MVP. US2 depends on US1 (it extends `do_create_api_token`). US3 depends on US1 (it reuses the receipt and the token model). US4 depends on US3. US5 depends on US1 and US2. US6 depends on US1 and US3. US7 depends on US3 and US4
- **Polish (Final Phase)**: Depends on the user stories being complete

### User Story Dependencies

- **US1 (P1)**: Foundational only
- **US2 (P1)**: US1 (channel input on the creation action and the change endpoint)
- **US3 (P1)**: US1 (receipt and token model). Independent of US2
- **US4 (P2)**: US3 (connection requests)
- **US5 (P2)**: US1 and US2 (rotation settings on tokens; channel-aware change path)
- **US6 (P2)**: US1 and US3 (token and connection lists). Activity from Foundational
- **US7 (P3)**: US3 and US4 (extends requests and their decisions)

### Within Each User Story

- Tests first, and they must fail before the implementation
- Actions before views; views before routes; routes before OpenAPI documentation
- Server work before the web app for the same story

### Parallel Opportunities

- Setup: T002 runs alongside T001
- Foundational: T003, T004 run together; T020 runs alongside T007 to T019; T010 runs alongside T007 to T009
- US1: T025 and T026 run together; T036 runs alongside the server work
- US2 to US7: each story's tests marked [P] run together, and independent web-app and template tasks run together
- US6: T079, T080 and T081 run together; T086, T087, T089 and T092 run alongside other work

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T025 Write action tests in zerver/tests/test_api_tokens.py"
Task: "T026 Write acceptance tests in zerver/tests/test_api_token_scopes.py"

# Independent web work:
Task: "T036 Relabel the existing per-user key as Full access key"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md section 2 (scenario 1)
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: the foundation is ready (no token is creatable through the API yet)
2. US1 (MVP): create scoped tokens
3. US2: add channel limits
4. US3: one-click connections
5. US4: administrator approval
6. US5: rotation
7. US6: administrator visibility, revocation and lifecycle
8. US7: extensions
9. Polish: documentation, verification, self-review

---

## Decisions Recorded in This File

- **Tests included** (T012, T019, T025 to T027, T038, T044 to T046, T059 to T061, T068 to T070, T079 to T081, T094): the spec does not request TDD, but `AGENTS.md` requires tests and plan.md lists the test modules.
- **Channel enforcement in Foundational** (T020 to T024): plan.md requires it before token creation is exposed, so it is not placed in US2.
- **Data model amended** (T008): `ApiToken` gains rotation retry fields, because research D11 needs a stored next-attempt time and a retry needs the pending secret. The pending secret is encrypted and kept only while a delivery is outstanding. This is an exception to "never stored retrievable" and is flagged for security review.
- **Token callers cannot manage tokens** (T031, T055, T075): creation, detail, revoke, disconnect and rotation are explicit exclusions, so a token cannot mint or rotate other tokens. The list and `GET /api_tokens/me` are the only management reads a token can make.
- **Receipt zuliprc has no secret** (T032): FR-053 asks for a ready-to-paste zuliprc, but the secret is shown once (FR-006) and is not emailed. Confirm before release.
- **Help articles use `.mdx`** (T099): the repository's help center uses `.mdx`, so the plan's `.md` names are not used.

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task
- Each user story is a separate set of commits, and each commit must pass lint and tests (AGENTS.md)
- Stop at each checkpoint to validate the story independently
