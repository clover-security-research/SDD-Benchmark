# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. Test tasks are not explicitly requested in spec.md, but AGENTS.md requires tests for all server changes, and plan.md's Testing section names the test modules this feature must add and run unmodified regression modules (SC-008). Each story's tests are written with its implementation tasks.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) after a Setup and a Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Paths are repository-relative. `(new)` marks files that do not exist yet.
- Constrained fields cite `data-model.md` by `Entity.field`. Constraint prose is not repeated here.

## Decisions made without a reviewer

These were chosen because no one was available to answer. Each one is a candidate for design review.

1. **Tests are included** (see the note above).
2. **Operator switch off (FR-060)**: when the switch is off, `zt_` secrets are refused with the same error as an unknown key. Full-access keys are unaffected. Tokens and connections already issued are not deleted, but they stop working until the switch is turned on again. The spec does not say this directly; it follows from "existing API keys keep working" and "the switch disables creation and connection requests", and it is the safer reading.
3. **Self-connect has no approver**: when a user with access connects a request themselves (US3), `ApiToken.approver` stays null. The Connected apps view shows "approved by" only when it is set.
4. **Reminder idempotency (US6)**: `data-model.md` has no reminder field. Reminder sends are recorded under cache keys per token and threshold (7 and 1 day), so a reminder is sent once per threshold.
5. **Operator switch and `GET /api/v1/tokens/me`**: this endpoint must accept any valid token, so it gets a third declared marker in addition to "a scope" and "full-access only" (see T029).
6. **PATCH for pending requests is in US8** (FR-028), not US3. US3 needs only start, check, connect, and claim.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Resolve the "Verify during implementation" items in research.md that block later phases, and make the one prep commit that needs no behavior change.

- [ ] T001 Check whether `cryptography` is installed by the provisioned environment (`tools/provision`, the requirements files, or as a transitive dependency). Record the result in `specs/001-api-tokens-connected-apps/research.md` R8. If it is not available, stop before Phase 7 and raise it with the maintainers; do not add the dependency silently.
- [ ] T002 [P] Read the Smokescreen egress configuration in the repository (`git grep -i smokescreen`) and check whether it blocks private address ranges for the deployment role. Record the result in `specs/001-api-tokens-connected-apps/research.md` R10. If private ranges are blocked, the PRD requirement conflicts with the egress control and must go back to design review before Phase 7.
- [ ] T003 [P] Confirm how `can_create_bots_group` restricts who may change group settings, by reading `zerver/models/realms.py` and `zerver/actions/realm_settings.py`. Record the mechanism in `specs/001-api-tokens-connected-apps/research.md` R13, for the owner-only and admin-only settings in T012 and T100.
- [ ] T004 [P] Prep commit with no behavior change: in `zerver/lib/utils.py`, factor the alphanumeric check used by `has_api_key_format` into a helper that `has_token_format` (T016) can reuse. The existing tests for `has_api_key_format` must pass unmodified.
- [ ] T005 [P] Decide the event-type allow-list for token-restricted real-time queues (FR-024, research R11). Default: message-related events only. Record the decision in `specs/001-api-tokens-connected-apps/research.md` R11.
- [ ] T006 [P] Set the anonymous connection request rate limit and the per-realm pending-request cap (research R7). Record the values in `specs/001-api-tokens-connected-apps/quickstart.md` under Prerequisites.
- [ ] T007 [P] Confirm the response-body bound for test deliveries (512 bytes, `contracts/rotation-hook.md`). Record the decision in `specs/001-api-tokens-connected-apps/contracts/rotation-hook.md`.

**Checkpoint**: The cryptography and Smokescreen questions are answered in writing. Phase 7 cannot start until T001 and T002 are resolved.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, the single token path in `validate_api_key`, and fail-closed scope enforcement. No user story can be built until this phase is complete. Plan.md commit steps 2 to 4 are in this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Data model (plan step 2)

- [ ] T008 Create `zerver/models/api_tokens.py` with the `ApiToken` model, fields and indexes as in data-model.md "ApiToken". Constrained fields: `ApiToken.name` (varchar(60)), `ApiToken.kind` (personal, bot, connection), `ApiToken.secret_hash` (char(64), unique), `ApiToken.rotation_interval_days` (1 to 90, or null), `ApiToken.rotation_hook_url` (HTTPS only, or null), and `ApiToken.expires_at`. Also cover the constraint that at most 50 non-revoked personal tokens and 10 non-revoked bot tokens exist per user, enforced in the action (T033).
- [ ] T009 Add `ApiTokenScope` (`ApiTokenScope.scope`, one of the nine FR-011 values; unique on `(token, scope)`) and `ApiTokenChannel` (`ApiTokenChannel.stream`, a channel and never a direct message; unique on `(token, stream)`) to `zerver/models/api_tokens.py`.
- [ ] T010 Add `ApiTokenActivityEvent` to `zerver/models/api_tokens.py`. Constrained field: `ApiTokenActivityEvent.event_type` (the ten FR-052 values). Index `event_time` with `token_id`.
- [ ] T011 Create `zerver/models/connection_requests.py` with `ConnectionRequest`. Constrained fields: `ConnectionRequest.app_name` (varchar(60)), `ConnectionRequest.status` (pending, needs_approval, approved, declined, claimed, expired), `ConnectionRequest.check_secret_hash` (char(64)), `ConnectionRequest.rotation_hook_url`, `ConnectionRequest.rotation_interval_days`, and `ConnectionRequest.expires_at` (created_at + 24 hours). The random `ConnectionRequest.id` is not sequential.
- [ ] T012 Add the four realm fields to `zerver/models/realms.py`, following the `can_create_bots_group` pattern confirmed in T003: `Realm.can_create_api_tokens_group` (default Members), `Realm.can_approve_connection_requests_group` (default Administrators), `Realm.max_api_token_lifetime_days` (null, 30, 90, 180 or 365), and `Realm.max_api_token_lifetime_set_at`.
- [ ] T013 Create the expand-only migration `zerver/migrations/0819_api_tokens_connected_apps.py` (new). It creates the new tables and realm columns with no backfill and no locking change to existing tables. Follow `docs/subsystems/schema-migrations.md`. Depends on T008 to T012.
- [ ] T014 Add model-level tests in `zerver/tests/test_api_tokens.py` (new) for uniqueness of `ApiToken.secret_hash`, `ApiTokenScope` and `ApiTokenChannel`, the `ApiToken.name` length limit, the `ApiToken.rotation_interval_days` range, and the `ApiToken.rotation_hook_url` HTTPS rule. Depends on T013.

### Feature switch and secret format (plan step 3)

- [ ] T015 Add the server operator switch (FR-060, default off) to `zproject/default_settings.py`, following the existing server setting pattern. Assumption 2 in "Decisions" applies: when off, `zt_` secrets are refused.
- [ ] T016 [P] Add `generate_token_secret` and `has_token_format` to `zerver/lib/utils.py`, next to `has_api_key_format`, using `zt_` plus 40 characters from `[A-Za-z0-9]` drawn with `secrets.choice` (FR-006, research R2). Depends on T004.
- [ ] T017 [P] Create `zerver/lib/api_tokens.py` (new). It holds the nine-scope catalog from FR-011 as one constant with a plain-words label per scope (used by the connect screen, FR-030), and the SHA-256 hashing helper for secrets. Constrained field: `ApiTokenScope.scope`.

### Token resolution (plan step 3)

- [ ] T018 Extend `zerver/lib/api_tokens.py` with token resolution by `ApiToken.secret_hash`, the effective expiry rule (the earlier of `ApiToken.expires_at` and `Realm.max_api_token_lifetime_set_at` plus `Realm.max_api_token_lifetime_days`, research R12), and effective access (token scopes intersected with what the user can do now, FR-005). Cache entries are keyed by hash only and invalidated on any change (FR-050, research R3). Depends on T008, T017.
- [ ] T019 Change `validate_api_key` in `zerver/decorator.py` so that a key starting with `zt_` is resolved as a token, and any other key takes the existing legacy path unchanged. A refused token gets the same error as an unknown API key (FR-008). A token request carries its scopes and allowed channels in `RequestNotes` (research R3). Depends on T015, T018.
- [ ] T020 Add a `required_scope` argument to `authenticated_rest_api_view`, `webhook_view` and `authenticated_uploads_api_view` in `zerver/decorator.py`. A token lacking the scope is refused before the view body runs, and an endpoint with no declared scope refuses every token (FR-018, research R4). Depends on T019.
- [ ] T021 Confirm in `zerver/decorator.py` that token requests use the existing `rate_limit_user(..., domain="api_by_user")` call unchanged, so tokens share the key limit (FR-065). Add the assertion to the tests in T022.
- [ ] T022 Add token routing tests in `zerver/tests/test_api_tokens.py`: a `zt_` key is accepted; an unknown, expired or revoked one gets the unknown-key error; with the switch off, `zt_` is refused; a full-access key carries every scope (FR-019); the legacy key path is unaffected. Depends on T019, T021.

### Scope coverage (plan step 4)

- [ ] T023 Create `zerver/tests/test_api_token_scope_coverage.py` (new). It walks every registered REST endpoint and fails if an endpoint has neither a declared `required_scope` nor a full-access-only marker (research R4). It passes once T024 to T029 are complete.
- [ ] T024 [P] Declare `required_scope` on the message endpoints in `zerver/views/message_fetch.py`, `zerver/views/message_send.py`, `zerver/views/reactions.py` and the message-edit and flag views under `zerver/views/`: `messages:read` (FR-012), `messages:send` (FR-013) or `messages:manage` (FR-014).
- [ ] T025 [P] Declare `required_scope` on the channel endpoints in `zerver/views/streams.py`: `channels:read` for listing channels, subscribers and topics; `channels:manage` for creating channels and changing settings or subscriptions (FR-015).
- [ ] T026 [P] Declare `required_scope` on the user, profile and presence endpoints under `zerver/views/` (including `zerver/views/users.py`): `users:read` for listing, profiles and presence; `users:manage` for deactivation, reactivation, roles and user groups (FR-016).
- [ ] T027 [P] Declare `required_scope` on the organization endpoints in `zerver/views/realm.py` and the custom emoji, linkifier and playground views under `zerver/views/`: `organization:manage` (FR-017).
- [ ] T028 [P] Declare `required_scope` in `zerver/views/upload.py` (`messages:send`, uploading, FR-013) and `zerver/views/tusd.py` (`uploads:read` for downloads, FR-017; upload and download are separate endpoints where the code separates them).
- [ ] T029 Declare the remaining authenticated endpoints found by the coverage test in T023 under `zerver/views/`. Use the full-access-only marker where no scope fits (for example, regenerating the full-access key). Use a third marker, "any valid token", for `GET /api/v1/tokens/me` (contracts/tokens-api.md). Depends on T024 to T028.
- [ ] T030 Add enforcement tests in `zerver/tests/test_api_tokens.py`: a token lacking a scope is refused before the view runs, and no change is made (FR-018, SC-004). Depends on T020.

**Checkpoint**: Foundation ready. The coverage test passes, the legacy key path is unchanged, and user story work can begin.

---

## Phase 3: User Story 1 - Create a scoped, channel-limited personal or bot token (Priority: P1) 🎯 MVP

**Goal**: A member creates a token with scopes, optional channels and an expiry. The secret is shown once. The token can read and send only within its scopes and channels, and never receives direct messages.

**Independent Test**: A member creates a token with only `messages:read`, limited to `#fleet-alerts`, with an expiry. With it, the member reads only `#fleet-alerts` messages, gets nothing from other channels or DMs, and is refused any send. The secret is not shown again after the creation screen closes.

### Tests for User Story 1

- [ ] T031 [P] [US1] Add creation tests to `zerver/tests/test_api_tokens.py`: name, scopes, channels, expiry, the 50 personal and 10 bot limits with a message naming tokens to revoke, guests refused, creation-group checks, a bot token created only by the bot's owner, and the secret absent from later GET responses (FR-007).
- [ ] T032 [P] [US1] Create `zerver/tests/test_api_token_channel_limits.py` (new) for the channel-limited token: history reads, search, single-message fetch, DM exclusion, a channel the user has since lost, a deleted or archived channel, send to a channel outside the list and DM send both refused with nothing written (FR-020, FR-021, SC-003).
- [ ] T033 [P] [US1] Add real-time tests to `zerver/tests/test_api_token_channel_limits.py`: a token-restricted queue receives only its channels' events; a narrow reaching DMs is refused at registration; event types outside the T005 allow-list are not delivered (FR-024, SC-003).
- [ ] T034 [P] [US1] Add a test to `zerver/tests/test_api_tokens.py` that the owner's rename, channel change and expiry change take effect on the next request, and that a channel change that adds a channel the user cannot access is refused (FR-022, FR-023).

### Implementation for User Story 1

- [ ] T035 [US1] Create `zerver/actions/api_tokens.py` (new) with `do_create_api_token`. It checks the creation group (`Realm.can_create_api_tokens_group`) and that the user is not a guest (FR-058). It enforces the 50 and 10 limits under a row lock on the owning user (`ApiToken.kind`), checks `ApiToken.name`, requires at least one `ApiTokenScope.scope`, requires that each `ApiTokenChannel.stream` be accessible to the user, and caps `ApiToken.expires_at` at `Realm.max_api_token_lifetime_days`, reporting when it caps. It stores only the hash of the secret, writes a `created` event (`ApiTokenActivityEvent.event_type`), and returns the plaintext once. Depends on T008 to T018.
- [ ] T036 [US1] Add `do_edit_api_token` to `zerver/actions/api_tokens.py` for rename, channel list, expiry and scopes. A channel change requires the user to have access (FR-022). A scope change writes a `scopes_changed` event (`ApiTokenActivityEvent.event_type`). Depends on T035.
- [ ] T037 [US1] Add `do_revoke_api_token` to `zerver/actions/api_tokens.py`. It sets `ApiToken.revoked_at`, writes a `revoked` event, and invalidates the cache entry (FR-046, FR-050). It is reused by US7. Depends on T035.
- [ ] T038 [US1] Add the channel-check helper to `zerver/lib/api_tokens.py`. It reads `allowed_channel_ids` from `RequestNotes`, treats a deleted or archived channel as absent (`ApiTokenChannel.stream`), and never allows a direct message (FR-021). Depends on T018.
- [ ] T039 [US1] Apply the channel restriction in `zerver/lib/narrow.py` for message reads and search: restrict to the allowed channels and exclude all direct messages (FR-020, FR-021, research R11). Depends on T038.
- [ ] T040 [US1] Apply the restriction before the query in `zerver/views/message_fetch.py` for history, search and single-message fetch. Enumerate every content path returned by the message fetch views and record the list in `specs/001-api-tokens-connected-apps/research.md` R11 (research R11, SC-003). Depends on T039.
- [ ] T041 [US1] Refuse a channel outside the allowed list, and any direct message, in `zerver/views/message_send.py` and `zerver/actions/message_send.py`. Refuse before any write (FR-018, FR-020, FR-021). Depends on T038.
- [ ] T042 [US1] Apply the channel check to reactions in `zerver/views/reactions.py` and `zerver/actions/reactions.py`, so a reaction by a channel-limited token is allowed only on messages in its allowed channels. Depends on T038.
- [ ] T043 [US1] Add token-restricted queue registration to `zerver/lib/events.py` and `zerver/lib/narrow_predicate.py`. Channel restriction is ANDed into the narrow, a narrow reaching direct messages is refused, and the T005 allow-list applies (FR-024, research R11). Find the events registration view with `git grep "def get_events"` and update it to match. Depends on T038, T005.
- [ ] T044 [US1] Create `zerver/views/api_tokens.py` (new) with `GET /json/api_tokens` (the user's own tokens and connections) and `POST /json/api_tokens` (create; the response includes the secret once and the zuliprc text, FR-009). Follow `contracts/tokens-api.md`. Depends on T035.
- [ ] T045 [US1] Add `PATCH /json/api_tokens/<id>` and `DELETE /json/api_tokens/<id>` to `zerver/views/api_tokens.py`, for the token's user or the connection requester (FR-010, FR-046). Depends on T036, T037.
- [ ] T046 [US1] Add `GET /api/v1/tokens/me` to `zerver/views/api_tokens.py`. It returns scopes, `channel_ids` (null when unlimited) and `expires_at`, with the "any valid token" marker from T029 (FR-024, `contracts/tokens-api.md`). Depends on T029, T018.
- [ ] T047 [US1] Register the routes for `/json/api_tokens`, `/json/api_tokens/<id>` and `/api/v1/tokens/me` in `zerver/urls.py`. Depends on T044 to T046.
- [ ] T048 [US1] Create `web/src/settings_api_tokens.ts` (new): the token list with scopes, channels and expiry; the create form (name, scopes, channels, expiry); the show-once dialog with Copy and Download zuliprc actions (FR-007, FR-009); and rename, channel, expiry and revoke controls. Depends on T044 to T045.
- [ ] T049 [US1] Create `web/templates/settings/api_tokens.hbs` (new) and add the "Connected apps" section next to the Full access key in `web/src/settings_account.ts` (research R16). Depends on T048.
- [ ] T050 [US1] Add `GET /api/v1/tokens/me` to `zerver/openapi/zulip.yaml` with its changelog entries, following `.claude/rules/api-changelog.md`. Describe token authentication and the scope requirement (FR-006). Depends on T046.
- [ ] T051 [P] [US1] Add JavaScript tests in `web/tests/settings_api_tokens.test.cjs` (new) for the zuliprc text builder and the client-side channel and name validation in `web/src/settings_api_tokens.ts`.
- [ ] T052 [US1] Visually verify the create-token dialog and the token list with the `visual-test` skill, in light and dark themes and at narrow widths (`.claude/rules/ui-testing.md`). Depends on T049.

**Checkpoint**: User Story 1 is independently testable. A member can create a limited token, use it within its scope, and see that the secret is not shown again.

---

## Phase 4: User Story 2 - Existing API keys keep working unchanged (Priority: P1)

**Goal**: The Full access key path, the web app and every existing integration behave as before. Regenerating a Full access key affects only that key.

**Independent Test**: A pre-existing API key and bot key make representative calls (send, read, events, upload) with the same results as before. Regenerating a user's Full access key leaves their tokens active.

### Tests for User Story 2

- [ ] T053 [P] [US2] Add a test to `zerver/tests/test_api_tokens.py` that regenerating the Full access key leaves that user's tokens active, and that the old key is refused as before (FR-064, US2 scenario 2).
- [ ] T054 [P] [US2] Add a test to `zerver/tests/test_api_tokens.py` that a `zt_` token is accepted as HTTP Basic credentials, as the `api_key` parameter of `webhook_view`, and as the `api_key` parameter of `authenticated_uploads_api_view` (FR-006).

### Verification for User Story 2

- [ ] T055 [US2] Run the existing regression modules without modification: `zerver.tests.test_decorators`, `zerver.tests.test_auth_backends`, `zerver.tests.test_rate_limiter`, `zerver.tests.test_bots` and `zerver.tests.test_settings`. Confirm with `git diff` that none of them changed. Any failure blocks the feature (SC-008). Depends on T019 to T022.
- [ ] T056 [US2] Confirm with `git diff` that `do_regenerate_api_key` in `zerver/actions/user_settings.py` and the legacy branch of `validate_api_key` in `zerver/decorator.py` are unchanged except for the routing added in T019 (research R3). Depends on T019.

**Checkpoint**: The legacy path is verified unchanged by existing tests.

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P1)

**Goal**: An app requests a connection without authenticating and gets a request ID, a check secret and a connect link. A signed-in user with access clicks Connect. The app's next check receives its token exactly once.

**Independent Test**: An app with a request for access the user already has is connected end to end. The user clicks Connect once, and the app receives its token on its next check, without the user handling a secret.

### Tests for User Story 3

- [ ] T057 [P] [US3] Create `zerver/tests/test_connection_requests.py` (new) with tests for the anonymous start: `ConnectionRequest.app_name` length, scope values from the catalog, channels that exist, `ConnectionRequest.rotation_hook_url` HTTPS only, `ConnectionRequest.rotation_interval_days` in range, the per-IP rate limit and pending cap returning `TOO_MANY_REQUESTS`, and refusal with the switch off (FR-025, FR-026, FR-060).
- [ ] T058 [P] [US3] Add tests to `zerver/tests/test_connection_requests.py` for check responses: pending before approval, claimed on the first check after approval, claimed with no secret on later checks, expired after 24 hours (FR-029, FR-033), and a wrong check secret getting the same error as an unknown request ID.
- [ ] T059 [P] [US3] Add a test to `zerver/tests/test_connection_requests.py` that the claim is exactly once under concurrent checks, using the conditional update on `ConnectionRequest.status` (research R5).
- [ ] T060 [P] [US3] Add an end-to-end test to `zerver/tests/test_connection_requests.py`: a member with access clicks Connect; the app receives one token; the connection appears in the member's Connected apps list (FR-035).

### Implementation for User Story 3

- [ ] T061 [US3] Create `zerver/lib/connection_requests.py` (new) with the random request ID, check-secret generation and hashing into `ConnectionRequest.check_secret_hash` (research R5), the 24-hour `ConnectionRequest.expires_at`, and the status transitions as conditional updates on `ConnectionRequest.status`. Depends on T011, T016.
- [ ] T062 [US3] Create `zerver/actions/connection_requests.py` (new) with `do_start_connection_request`. It writes a `requested` event, enforces the realm pending cap from T006, and refuses if the switch is off. Depends on T061, T015.
- [ ] T063 [US3] Add a per-IP rate-limit domain for anonymous connection requests to `zerver/lib/rate_limiter.py`, using `rate_limit_request_by_ip` with the values from T006 (research R7). Depends on T006.
- [ ] T064 [US3] Create `zerver/views/connection_requests.py` (new) with `POST /api/v1/connection_requests` (no authentication), returning `request_id`, `check_secret` (once), `connect_url` and `expires_at` (`contracts/connection-requests-api.md`). Depends on T062, T063.
- [ ] T065 [US3] Add `GET /api/v1/connection_requests/<request_id>` to `zerver/views/connection_requests.py`. It checks with the Bearer check secret and returns the status. On the first check after approval, it mints the token secret and moves the request to `claimed` in one conditional update, so the secret is returned once and never stored in plaintext (FR-032, FR-033, research R5). It sets `ApiToken.secret_hash`. Depends on T061.
- [ ] T066 [US3] Add `do_connect_connection_request` to `zerver/actions/connection_requests.py`, for a user who may create connections and has all requested access. It moves the request to `approved` (conditional update), creates the connection token with `ApiToken.kind` set to `connection`, sets `ApiToken.requester`, and leaves `ApiToken.approver` null (decision 3). It writes an `approved` event. Depends on T062, T035.
- [ ] T067 [US3] Add `POST /json/connection_requests/<request_id>/connect` to `zerver/views/connection_requests.py` (`contracts/connection-requests-api.md`). It re-checks the caller's permission on the server (FR-001). Depends on T066.
- [ ] T068 [US3] Add `GET /connect/<request_id>` to `zerver/views/connection_requests.py`. It shows the app name, scopes in plain words, channels, expiry and the rotation hook URL (FR-030). It redirects a signed-out user to log in first. It offers Connect only when all access is within the user's own access (FR-031), and explains why a user outside the creation group cannot connect (FR-059). Depends on T066.
- [ ] T069 [US3] Create the connect page templates under `web/templates/connect/` (new) for T068, with any small JavaScript needed for the Connect button in `web/src/connect_screen.ts` (new). Depends on T068.
- [ ] T070 [US3] Register the routes for `/connect/<request_id>`, `/api/v1/connection_requests` (POST) and `/api/v1/connection_requests/<request_id>` (GET) in `zerver/urls.py`, and `/json/connection_requests/<request_id>/connect`. Depends on T064 to T069.
- [ ] T071 [US3] Show "requested by" and "approved by" (when set) for connections in `web/src/settings_api_tokens.ts`, and in the connections list returned by T044 (FR-035). Depends on T048.
- [ ] T072 [US3] Add `POST /api/v1/connection_requests` (start) and `GET /api/v1/connection_requests/<request_id>` (check) to `zerver/openapi/zulip.yaml`, with changelog entries (`.claude/rules/api-changelog.md`). Depends on T064, T065.
- [ ] T073 [US3] Visually verify the connect page (signed in and signed out, the login redirect, Connect and the explanation) in light and dark themes and at narrow widths with the `visual-test` skill. Depends on T069.

**Checkpoint**: The one-click flow works end to end for a user with access.

---

## Phase 6: User Story 4 - Ask an administrator for access the user does not have (Priority: P2)

**Goal**: Parts of a request the user cannot grant are marked Needs approval. Approvers are notified and can approve or decline from the Requests tab. The issued token acts as the approver and is limited to the approver's access.

**Independent Test**: A member requests a connection that includes a private channel they are not in. The request is marked Needs approval, an approver sees it in the Requests tab, and after approval the app receives a token. The connection shows "approved by" the approver and "requested by" the member.

### Tests for User Story 4

- [ ] T074 [P] [US4] Add tests to `zerver/tests/test_connection_requests.py` for Ask an administrator: the request moves to `needs_approval`; a user outside the creation group is refused with an explanation; each approver receives a Notification Bot direct message with a link (FR-036, FR-059, FR-063).
- [ ] T075 [P] [US4] Add tests to `zerver/tests/test_connection_requests.py` for approval and decline: the token's `ApiToken.user` is the approver and limited to the approver's access (FR-034); the requester is recorded; the requester gets a direct message (FR-037); decline issues no token; a user without the approval group is refused (FR-057).

### Implementation for User Story 4

- [ ] T076 [US4] Add `do_ask_admin_for_connection_request` to `zerver/actions/connection_requests.py`. It moves `ConnectionRequest.status` from `pending` to `needs_approval` (conditional update) only when some scope or channel is outside the requester's access, and sends a Notification Bot direct message to each approver via `internal_send_private_message` in `zerver/actions/message_send.py` (FR-036, FR-063). Depends on T062.
- [ ] T077 [US4] Add `do_approve_connection_request` to `zerver/actions/connection_requests.py`. It moves `needs_approval` to `approved` (conditional update), sets `ApiToken.user` to the approver where access was missing (FR-034), limits effective access to the approver's rights, records the requester and approver, copies the request's `rotation_hook_url` and `rotation_interval_days` to the token for US5, and sends the requester a direct message (FR-037, FR-063). Depends on T076.
- [ ] T078 [US4] Add `do_decline_connection_request` to `zerver/actions/connection_requests.py`. It moves `needs_approval` to `declined` (conditional update) and sends the requester a direct message (FR-037, FR-063). Depends on T076.
- [ ] T079 [US4] Add `GET /json/connection_requests?status=needs_approval`, and the ask-admin, approve and decline endpoints, to `zerver/views/connection_requests.py`. Check approval rights against `Realm.can_approve_connection_requests_group` on the server (FR-057, `contracts/connection-requests-api.md`). Depends on T076 to T078.
- [ ] T080 [US4] Create `web/src/settings_connection_requests.ts` (new) and `web/templates/settings/connection_requests.hbs` (new): the Requests tab with app name, requester, scopes, channels, expiry, rotation hook URL and Approve or Decline. Show the parts the approver cannot grant (US4 scenario 6). Depends on T079.
- [ ] T081 [US4] Update the connect page in `web/templates/connect/` and `web/src/connect_screen.ts` to mark parts as Needs approval and show the Ask an administrator button (FR-031). Depends on T069, T076.
- [ ] T082 [US4] Visually verify the Requests tab and the Needs approval state on the connect page in light and dark themes and at narrow widths. Depends on T080, T081.

**Checkpoint**: Approval works, and both the requester and the approver are recorded.

---

## Phase 7: User Story 5 - Automatic rotation into a secret store (Priority: P2)

**Goal**: A token rotates on a schedule. The new secret is delivered to an HTTPS hook, with a signature and retries. The old secret stays valid for 24 hours. The owner can send a test delivery.

**Gate**: Do not merge this phase until T001 is resolved and the security team has approved the rotation hook and private-network delivery (plan step 9, research R10).

**Independent Test**: With rotation set to 1 day and a hook that accepts writes, the token rotates. The hook receives the new secret with a valid signature. The old secret works for 24 hours, then stops. A test delivery shows the status code and body.

### Tests for User Story 5

- [ ] T083 [P] [US5] Create `zerver/tests/test_api_token_rotation.py` (new) with tests for turning rotation on: `ApiToken.rotation_interval_days` must be in range, `ApiToken.rotation_hook_url` must be HTTPS and is refused with an explanation otherwise, and the HTTPS rule applies again on each redirect (FR-039, research R9, US5 scenario 3). The signing secret is shown once (FR-041).
- [ ] T084 [P] [US5] Add tests to `zerver/tests/test_api_token_rotation.py` for rotation: a new secret is created; `ApiToken.previous_secret_hash` remains valid until `ApiToken.previous_secret_valid_until` (24 hours) and then is refused (FR-040, FR-008, SC-005); the hook body and headers match `contracts/rotation-hook.md`, with a valid `X-Zulip-Signature`.
- [ ] T085 [P] [US5] Add tests to `zerver/tests/test_api_token_rotation.py` for delivery: 10-second timeout; redirects followed, and a redirect to a non-HTTPS URL fails; any 2xx on the final response succeeds; failures retry at 5, 10, 20, 30 and 50 minutes; after the last failure a Notification Bot direct message goes to the token's user (FR-042, FR-043, FR-063).
- [ ] T086 [P] [US5] Add tests to `zerver/tests/test_api_token_rotation.py` for test delivery: it uses the same code path with `"test": true`, does not change the token (FR-045), shows the status code and at most 512 bytes of body (T007), and records a `hook_delivered` or `hook_failed` event (`ApiTokenActivityEvent.event_type`).

### Implementation for User Story 5

- [ ] T087 [US5] Create `zerver/lib/api_token_crypto.py` (new): authenticated encryption keyed from `settings.SECRET_KEY`, with a per-value nonce (research R8). Gated on T001. It stores `ApiToken.rotation_signing_secret_encrypted` and `ApiToken.pending_delivery_secret_encrypted`.
- [ ] T088 [US5] Create `zerver/lib/api_token_rotation.py` (new): generate the per-token signing secret (shown once, FR-041), build the body with the FR-041 fields, sign with HMAC-SHA256 over `timestamp.raw_body`, and validate `ApiToken.rotation_hook_url` as HTTPS (`contracts/rotation-hook.md`). Depends on T087.
- [ ] T089 [US5] Add `do_enable_rotation` to `zerver/actions/api_tokens.py`. It sets `ApiToken.rotation_interval_days`, `ApiToken.rotation_hook_url`, `ApiToken.next_rotation_at`, and the encrypted signing secret, and returns the signing secret once. Depends on T088.
- [ ] T090 [US5] Add `do_rotate_api_token` to `zerver/actions/api_tokens.py`. It creates a new secret, moves the current hash to `ApiToken.previous_secret_hash` with `ApiToken.previous_secret_valid_until` 24 hours out, stores the pending secret encrypted when a hook is set, writes a `rotated` event, and queues delivery. Depends on T089.
- [ ] T091 [US5] Make the token path in `zerver/lib/api_tokens.py` accept `ApiToken.previous_secret_hash` while `ApiToken.previous_secret_valid_until` is in the future (FR-040). Depends on T090, T018.
- [ ] T092 [US5] Add the rotation delivery job to `zerver/worker/deferred_work.py`. Each attempt uses `OutgoingSession` (`zerver/lib/outgoing_http.py`) with a 10-second timeout, follows redirects, and refuses non-HTTPS targets. It retries at 5, 10, 20, 30 and 50 minutes, sends a Notification Bot direct message after the last failure (FR-042), and clears the pending secret on success or abandonment (research R9). Depends on T090.
- [ ] T093 [US5] Add the scheduled rotation job to `zerver/worker/deferred_work.py`. It finds tokens whose `ApiToken.next_rotation_at` is due, using the partial index from T013, and calls `do_rotate_api_token`. Depends on T090, T013.
- [ ] T094 [US5] Add `POST /json/api_tokens/<id>/rotate`, `POST /json/api_tokens/<id>/rotation/signing_secret` and `POST /json/api_tokens/<id>/rotation/test` to `zerver/views/api_tokens.py`, for the token's user or requester (`contracts/tokens-api.md`). The test endpoint uses the T092 code path with `test` set to true (FR-044, FR-045). Depends on T089 to T092.
- [ ] T095 [US5] Add a rotation section to `web/src/settings_api_tokens.ts` and its template: interval, HTTPS hook URL, the show-once signing secret, and Send test delivery showing the status code and body (FR-044). Depends on T094.
- [ ] T096 [US5] Visually verify the rotation section, the show-once signing secret and the test delivery result in light and dark themes and at narrow widths. Depends on T095.

**Checkpoint**: Rotation runs on schedule, retries, and overlaps safely. The security gate is cleared before this phase merges.

---

## Phase 8: User Story 6 - Contractor access that expires (Priority: P2)

**Goal**: A token stops at its expiry. Reminders are sent 7 and 1 days before. The organization maximum lifetime caps expiries.

**Independent Test**: A token with a near expiry stops at that moment. Reminders go out 7 and 1 days before. Before expiry, the token works only for its channels.

### Tests for User Story 6

- [ ] T097 [P] [US6] Add tests to `zerver/tests/test_api_tokens.py` that a token is refused as an invalid key at its `ApiToken.expires_at` (FR-008, US6 scenario 1).
- [ ] T098 [P] [US6] Add tests to `zerver/tests/test_api_tokens.py` for the organization maximum: the expiry is capped on create and edit and the user is told; lowering the maximum does not extend existing tokens; a token with no expiry expires at the new maximum counted from `Realm.max_api_token_lifetime_set_at` (FR-049, research R12).
- [ ] T099 [P] [US6] Add tests to `zerver/tests/test_api_tokens.py` for reminders: sent 7 and 1 days before expiry to the token's user and the requester when set (FR-062), and not sent twice for one threshold (decision 4).

### Implementation for User Story 6

- [ ] T100 [US6] Add `do_change_api_token_max_lifetime` to `zerver/actions/realm_settings.py`. It accepts only null, 30, 90, 180 or 365 for `Realm.max_api_token_lifetime_days`, sets `Realm.max_api_token_lifetime_set_at`, and is restricted to administrators (FR-049, research R13). Depends on T003, T012.
- [ ] T101 [US6] Accept the new realm fields in `PATCH /json/realm` in `zerver/views/realm.py`: administrators for `Realm.max_api_token_lifetime_days`, owners for `Realm.can_approve_connection_requests_group` (`contracts/tokens-api.md`). Depends on T100.
- [ ] T102 [US6] Show the capped-expiry notice in `web/src/settings_api_tokens.ts` when the server reports a cap (US6 scenario 3). Depends on T035, T048.
- [ ] T103 [US6] Add the expiry reminder job to `zerver/worker/deferred_work.py`: 7 and 1 days before `ApiToken.expires_at`, to the token's user and `ApiToken.requester` when set, with each threshold recorded in the cache (decision 4). Depends on T018.
- [ ] T104 [US6] Create the expiry reminder email templates under `templates/zerver/emails/` (new) and send them with `zerver/lib/send_email.py` (FR-062). Depends on T103.
- [ ] T105 [US6] Add the two organization settings to the organization settings UI in `web/src/admin.ts` and the realm settings templates: the maximum lifetime (administrators) and the approval group (owners). Also show the creation group setting (FR-056). Depends on T101.
- [ ] T106 [P] [US6] Add a contractor-scenario test to `zerver/tests/test_api_token_channel_limits.py`: a `messages:read` token limited to two channels reads only those channels before expiry, and is refused after expiry (US6 independent test). Depends on T040.

**Checkpoint**: Expiry, caps and reminders work for the contractor scenario.

---

## Phase 9: User Story 7 - Administrators see and revoke everything (Priority: P2)

**Goal**: Administrators see and revoke every token and connection. Deactivation and password change revoke all tokens. Each token has an Activity view.

**Independent Test**: An administrator lists all tokens, opens one's Activity tab, and revokes it, after which its requests are refused. Deactivating a user stops all their tokens and lists them on the user's profile.

### Tests for User Story 7

- [ ] T107 [P] [US7] Add tests to `zerver/tests/test_api_tokens.py` for the administrator list: every token and connection with owner, requester, approver, scopes, channels and expiry; non-administrators refused (FR-051).
- [ ] T108 [P] [US7] Add tests to `zerver/tests/test_api_tokens.py` for revocation: the token's user, requester and administrators can revoke (FR-046); the next request is refused (FR-050); disconnect revokes and removes the connection from lists (FR-047).
- [ ] T109 [P] [US7] Add tests to `zerver/tests/test_api_tokens.py` for lifecycle: deactivating a user revokes all their tokens immediately (FR-048), a password change revokes them (FR-048), and an approver's deactivation stops their connection tokens (spec edge case).
- [ ] T110 [P] [US7] Add tests to `zerver/tests/test_api_tokens.py` for activity: lifecycle events are recorded; `api_call` rows are written at most once per token per 5 minutes with endpoint, IP and time (FR-052, research R15); token actions appear in `RealmAuditLog` as the token's user (FR-054).
- [ ] T111 [P] [US7] Add tests to `zerver/tests/test_api_tokens.py` for retention: revoked tokens and their activity are deleted 30 days after `ApiToken.revoked_at` (FR-055), and expired connection requests are deleted (research R7).

### Implementation for User Story 7

- [ ] T112 [US7] Add `do_disconnect_connection` to `zerver/actions/api_tokens.py`. It revokes the connection's token and removes it from lists (FR-047), reusing `do_revoke_api_token` from T037. Depends on T037.
- [ ] T113 [US7] Make `do_deactivate_user` in `zerver/actions/users.py` revoke all of the user's tokens and write `revoked` events (FR-048). Depends on T037.
- [ ] T114 [US7] Make `do_change_password` in `zerver/actions/user_settings.py` revoke all of the user's tokens (FR-048; research notes it is the single place a password changes). Depends on T037.
- [ ] T115 [US7] Add sampled `api_call` recording to `zerver/lib/api_tokens.py`, called from the token path in `zerver/decorator.py`. It uses a cache key per token with a 5-minute expiry, writes at most one `api_call` event, and updates `ApiToken.last_used_at` on the same cadence (research R15, FR-052). Depends on T018, T019.
- [ ] T116 [US7] Add `GET /json/api_tokens/<id>/activity` to `zerver/views/api_tokens.py`, for the token's user, requester and administrators (`contracts/tokens-api.md`). Depends on T115.
- [ ] T117 [US7] Add `GET /json/admin/api_tokens`, `DELETE /json/admin/api_tokens/<id>` and `GET /json/users/<user_id>/api_tokens` to `zerver/views/api_tokens.py`, administrator only (`contracts/tokens-api.md`). Depends on T037.
- [ ] T118 [US7] Add the retention job to `zerver/worker/deferred_work.py`: delete revoked tokens and their activity 30 days after revocation (FR-055), and delete expired connection requests (research R7). Depends on T037.
- [ ] T119 [US7] Create the organization API tokens page in `web/src/admin.ts` with `web/templates/settings/admin_api_tokens.hbs` (new): owner, requester, approver, scopes, channels, expiry and revoke (FR-051). Depends on T117.
- [ ] T120 [US7] Show the user's tokens and connections on the profile in `web/src/user_profile.ts` and its template, for administrators (FR-053, SC-007). Depends on T117.
- [ ] T121 [US7] Add the Activity tab to `web/src/settings_api_tokens.ts`: lifecycle events and the sampled calls with IP addresses (FR-052). Depends on T116.
- [ ] T122 [US7] Visually verify the administrator page, the profile list and the Activity tab in light and dark themes and at narrow widths. Depends on T119 to T121.

**Checkpoint**: Administrators have full visibility, and every revocation path is tested.

---

## Phase 10: User Story 8 - Apps update their request and grow over time (Priority: P3)

**Goal**: A pending request can be changed. A connected app can request more access, which an approval adds to the existing secret.

**Independent Test**: An app edits a pending request by adding a scope, and the connect screen shows the update. After connecting, the app asks for more access; once approved, its existing secret works for the new scope.

### Tests for User Story 8

- [ ] T123 [P] [US8] Add tests to `zerver/tests/test_connection_requests.py` for editing a pending request: scopes and channels change, the connect screen and Requests tab show the latest version, and edits after approval, claim, decline or expiry are refused (FR-028, US8 scenarios 1 and 2).
- [ ] T124 [P] [US8] Add tests to `zerver/tests/test_connection_requests.py` for extra access: only a `connection` token may start one; approval adds `ApiTokenScope` rows and keeps `ApiToken.secret_hash` unchanged (FR-038); decline leaves the access unchanged (US8 scenario 4).

### Implementation for User Story 8

- [ ] T125 [US8] Add `PATCH /api/v1/connection_requests/<request_id>` to `zerver/views/connection_requests.py`, using the Bearer check secret. It applies only while `ConnectionRequest.status` is `pending` or `needs_approval` (FR-028, `contracts/connection-requests-api.md`), and adds `do_edit_connection_request` to `zerver/actions/connection_requests.py`. Depends on T062.
- [ ] T126 [US8] Support `POST /api/v1/connection_requests` authenticated with a connection token in `zerver/views/connection_requests.py`. It links the request through `ConnectionRequest.parent_token`, and refuses any token that is not of kind `connection` (FR-038, research R3). Depends on T064.
- [ ] T127 [US8] On approval of a request with `ConnectionRequest.parent_token`, add the new `ApiTokenScope` rows to the existing token and write a `scopes_changed` event, keeping `ApiToken.secret_hash` unchanged (FR-038). Update `do_approve_connection_request` in `zerver/actions/connection_requests.py`. Depends on T077, T126.
- [ ] T128 [US8] Make the connect page and Requests tab show the latest version of an edited request (`web/templates/connect/`, `web/src/settings_connection_requests.ts`). Depends on T125, T080.

**Checkpoint**: Requests can be edited while pending, and a connection grows without a new secret.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Receipts, documentation, API docs and the full verification pass.

- [ ] T129 [P] Add the connection receipt email (FR-061) under `templates/zerver/emails/` (new), sent on token creation and on connection approval through `zerver/lib/send_email.py`. It lists name, scopes, channels and expiry, with a zuliprc template whose secret is a placeholder (spec Assumptions). Add tests to `zerver/tests/test_api_tokens.py` that it contains no usable secret.
- [ ] T130 [P] Add help center articles `starlight_help/src/content/docs/api-tokens.mdx` and `starlight_help/src/content/docs/connected-apps.mdx` (new), following `docs/documentation/helpcenter.md`. Use the "Full access key" name (spec Assumptions). Also update the existing API key help article if it describes API keys as the only credential.
- [ ] T131 [P] Update `api_docs/api-keys.md` to cover tokens: the `zt_` prefix, scopes, channel limits, expiry and rotation, and that the full-access key is unchanged (research R17).
- [ ] T132 Verify `zerver/openapi/zulip.yaml` has an entry and changelog entries for every new public endpoint (`/api/v1/tokens/me`, `/api/v1/connection_requests` start, check and update), and run `zerver/tests/test_openapi.py`.
- [ ] T133 Re-run the channel-path audit: confirm each content path listed in `specs/001-api-tokens-connected-apps/research.md` R11 (T040) has a test in `zerver/tests/test_api_token_channel_limits.py` (SC-003).
- [ ] T134 Verify the defaults and switch: the feature is off by default (T015), `Realm.can_create_api_tokens_group` defaults to Members, and `Realm.can_approve_connection_requests_group` defaults to Administrators (FR-056, FR-057, FR-060). Add tests if they are missing.
- [ ] T135 Run `./tools/lint` on the changed files, including mypy. Run `./tools/test-backend` for `zerver.tests.test_api_tokens`, `zerver.tests.test_connection_requests`, `zerver.tests.test_api_token_rotation`, `zerver.tests.test_api_token_channel_limits` and `zerver.tests.test_api_token_scope_coverage`. Run the regression modules from T055 unmodified. Run `./tools/test-js-with-node`. Record the output.
- [ ] T136 Run the `self-review` checklist before any PR. Split commits as in plan.md "Commit and delivery sequence", each one passing lint and tests on its own.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 gate Phase 7.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User stories (Phases 3 to 10)**: Depend on Foundational. P1 stories (US1, US2, US3) first. US2 is a verification gate. US4 depends on US3. US5 depends on US1 and US3, and is gated by the security review. US6 and US7 depend on US1. US8 depends on US3 and US4.
- **Polish (Final Phase)**: Depends on the stories it documents.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories. This is the MVP.
- **US2 (P1)**: After Foundational. It checks the legacy path, so it runs alongside US1.
- **US3 (P1)**: After Foundational. It uses `do_create`-style helpers from US1 (T035, T037), so it follows US1.
- **US4 (P2)**: After US3, which provides the request flow.
- **US5 (P2)**: After US1 (tokens) and US3 (connections). Gated by T001 and the security review.
- **US6 (P2)**: After US1.
- **US7 (P2)**: After US1 (revocation, T037).
- **US8 (P3)**: After US3 and US4.

### Within Each Story

Tests first (they fail until the implementation lands), then actions, then views, then routes, then web, then OpenAPI and visual checks.

## Parallel Opportunities

- Setup: T002, T003, T004, T005, T006 and T007 touch different files.
- Foundational: T016 and T017 are different files. T024 to T028 touch different view modules.
- Stories: once Foundational is done, US1 and US2 can run in parallel. The test tasks marked [P] in each story touch distinct test concerns in `zerver/tests/` and can be written in parallel.

### Example: User Story 1 (tests in parallel)

```text
T031 Creation tests in zerver/tests/test_api_tokens.py
T032 Channel-limit tests in zerver/tests/test_api_token_channel_limits.py
T051 JavaScript tests in web/tests/settings_api_tokens.test.cjs
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational. The coverage test and the legacy path must pass.
2. Complete US1 and run its tests.
3. Stop and validate: a member can create a limited token, use it, and see that its secret is never shown again.
4. Keep the feature behind the operator switch (off by default) until US2 passes and the security review is in place.

### Incremental Delivery

1. Foundational, then US1 (MVP). Ships behind the switch.
2. US2 (verification gate), then US3 (one-click connect).
3. US4 (approval) and US6 and US7 (expiry, visibility and revocation).
4. US5 (rotation) only after the security review in T001 and T002 is approved.
5. US8 last. It is not needed for the connection flow to work.

Each story adds value without breaking the earlier ones, and each commit must pass lint and tests on its own (AGENTS.md "Commit Discipline").

---

## Notes

- Tasks marked [P] touch different files or independent test concerns.
- Each user story is independently testable at its checkpoint.
- Do not modify the existing regression modules in T055. If one fails, the change is wrong, not the test.
- Do not reference line numbers in comments, commit messages or PR descriptions.
