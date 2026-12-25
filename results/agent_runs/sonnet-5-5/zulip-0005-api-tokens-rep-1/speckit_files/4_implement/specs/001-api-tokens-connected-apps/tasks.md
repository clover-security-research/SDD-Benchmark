# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (public-api.md, management-api.md, rotation-delivery.md), quickstart.md

**Tests**: Included. The spec does not request TDD, but `AGENTS.md` and plan.md require tests with every server change (~98% coverage) and node tests for new `web/src` modules, so each story has test tasks. Write them alongside (or before) the implementation they cover.

**Organization**: Tasks are grouped by user story. Priorities: US1 (P1), US2 (P1), US3 (P2), US4 (P2), US6 (P2), US5 (P3). Phases are numbered in priority order, so US6 (Phase 7) comes before US5 (Phase 8).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US6)
- `data-model.md` citations are written `data-model.md Entity.field`; the canonical constraint lives there and is not restated here.

## Path Conventions

Existing Zulip monorepo (plan.md "Source Code"): backend under `zerver/`, web app under `web/src` and `web/templates`, help center under `starlight_help/src/content/docs/`, developer docs under `docs/`. Paths below are repository-relative. Each commit in plan.md's series must pass `./tools/lint` and its tests independently; use `/commit-message` for commit messages.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server switch, rate-limit configuration and module skeletons.

- [X] T001 Add the `API_TOKENS_ENABLED` server setting (default enabled in `zproject/default_settings.py`, overridable in `zproject/dev_settings.py`) and rate-limit rules for the unauthenticated request-submit and poll endpoints in `zproject/default_settings.py` (FR-026, FR-037)
- [X] T002 [P] Confirm `cryptography` is a direct dependency in `pyproject.toml` (plan.md Technical Context) and update the lock file with the repository's documented tooling if it is not
- [X] T003 [P] Create empty module skeletons with module docstrings: `zerver/lib/api_token_scopes.py`, `zerver/lib/api_tokens.py`, `zerver/lib/api_token_channels.py`, `zerver/lib/api_token_delivery.py`, `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, `zerver/views/api_token_requests.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, realm settings, secret handling, token authentication and fail-closed scope enforcement. Covers plan.md commits 1–3. No user story can start before this phase is complete.

**⚠️ CRITICAL**: Commit 2 (authentication branch) and commit 3 (scope enforcement) are security-critical and need human maintainer review (plan.md Constitution Check).

- [X] T004 Create `APIToken` in `zerver/models/api_tokens.py` implementing every field, constraint, index and the "active" definition from `data-model.md APIToken.id`, `APIToken.realm`, `APIToken.user`, `APIToken.requester`, `APIToken.approver`, `APIToken.name`, `APIToken.kind`, `APIToken.scopes`, `APIToken.channel_ids`, `APIToken.secret_hash`, `APIToken.secret_last_four`, `APIToken.previous_secret_hash`, `APIToken.previous_secret_valid_until`, `APIToken.expires_at`, `APIToken.revoked_at`, `APIToken.date_created`, `APIToken.last_used`, `APIToken.rotation_interval_days`, `APIToken.next_rotation_at`, `APIToken.rotation_destination_url`, `APIToken.signing_secret`, `APIToken.delivery_attempts`, `APIToken.delivery_next_attempt_at`, `APIToken.pending_delivery_secret`, `APIToken.reminder_7d_sent_at` and `APIToken.reminder_1d_sent_at`
- [X] T005 Create `APITokenConnectionRequest` in `zerver/models/api_tokens.py` implementing `data-model.md APITokenConnectionRequest.id`, `.public_id`, `.realm`, `.app_name`, `.scopes`, `.channel_ids`, `.expires_at` (requested expiry; choose one representation and record it in the model docstring), `.rotation_destination_url`, `.rotation_interval_days`, `.polling_secret_hash`, `.status`, `.version`, `.requester`, `.approver`, `.extends_token`, `.token`, `.encrypted_secret`, `.date_created`, `.date_decided` and `.submitter_ip` (depends on T004)
- [X] T006 Create `APITokenActivityEvent` in `zerver/models/api_tokens.py` implementing `data-model.md APITokenActivityEvent.id`, `.token`, `.event_type`, `.acting_user`, `.ip_address`, `.operation`, `.details` and `.date_created` (depends on T004)
- [X] T007 Add `can_create_api_tokens_group`, `can_approve_api_token_connections_group` and `api_token_max_lifetime_days` to `Realm` in `zerver/models/realms.py` per `data-model.md Realm additions` (field definitions: `can_create_api_tokens_group`, `can_approve_api_token_connections_group`, `api_token_max_lifetime_days`), registering the group settings in the existing group-permission-setting tables and realm property validators
- [X] T008 Add `api_token: APIToken | None` to `RequestNotes` in `zerver/lib/request.py` (per `data-model.md` "RequestNotes addition") and export the new models from `zerver/models/__init__.py` (depends on T004–T006)
- [X] T009 Generate migrations in `zerver/migrations/` for the three tables, and a separate one for the realm columns with the system-group backfill described in `data-model.md` "Migration notes"; follow `docs/subsystems/schema-migrations.md` (depends on T004–T007)
- [X] T010 [P] Implement the access-type enum (exactly the nine types of FR-007), plain-words descriptions and the "Full access key" representation in `zerver/lib/api_token_scopes.py`
- [X] T011 [P] Implement in `zerver/lib/api_tokens.py`: `zat_` + 40 alphanumeric secret generation, SHA-256 hashing and last-four extraction (`data-model.md APIToken.secret_hash`, `APIToken.secret_last_four`), cached lookup keyed by hash via `zerver.lib.cache` with deletion in `on_commit` on any change, previous-secret grace handling (`data-model.md APIToken.previous_secret_hash`, `APIToken.previous_secret_valid_until`), and an expiry check against the clock on every lookup (never baked into the cache TTL)
- [X] T012 In `zerver/lib/api_tokens.py` add the effective-ability helper: a token's permissions are the intersection of its scopes and what its user can currently do (FR-004), plus the `API_TOKENS_ENABLED` and guest checks (FR-011) (depends on T010, T011)
- [X] T013 Add the token branch to `access_user_by_api_key` in `zerver/decorator.py` so tokens authenticate through basic auth and incoming-webhook `api_key=`, attach the token to `RequestNotes`, return the same error as an invalid API key when expired/revoked/rotated-out (FR-005, FR-006), and leave the per-user key path unchanged (FR-043) (depends on T008, T011)
- [X] T014 Implement the fail-closed scope registry: pop `api_token_scope` / `api_token_channel_safe` route kwargs in `zerver/lib/rest.py`, enforce in `rest_dispatch` (undeclared route ⇒ `API_TOKEN_SCOPE` 403, FR-008), and add a session-only guard that refuses token-authenticated requests on management and key-regeneration routes (FR-009) (depends on T010, T013)
- [X] T015 Declare a scope (or explicit session-only marking) on every `rest_path` route in `zerver/urls.py`, assigning each of the nine access types per FR-007 and requiring `send_messages` for incoming-webhook URLs; mark channel-safe routes explicitly (depends on T014)
- [X] T016 [P] Add the `API_TOKEN_SCOPE`, `API_TOKEN_REQUEST_EXPIRED` and `API_TOKEN_REQUEST_CONFLICT` error codes to `zerver/lib/exceptions.py`
- [X] T017 [P] Add model/migration tests in `zerver/tests/test_api_tokens.py` (constraints per T004–T007, system-group backfill, no change for existing API keys) and extend `zerver/lib/test_classes.py` with a token-creating helper that tests across the feature reuse (depends on T009)
- [X] T018 [P] Add authentication tests in `zerver/tests/test_api_tokens.py` for basic auth, webhook `api_key=`, expired/revoked/previous-secret-after-grace tokens being rejected exactly like a wrong key, cache invalidation on revoke, and unchanged API-key behaviour (SC-004, SC-005) (depends on T013)
- [X] T019 [P] Add `zerver/tests/test_api_token_scopes.py` including a registry-completeness test that fails when any `rest_path` route lacks a scope declaration or session-only marking, and tests that a scoped token cannot call management or key-regeneration routes (depends on T015)

**Checkpoint**: Tokens (created directly as rows in tests) authenticate and are scope-checked on every route; ready for story work.

---

## Phase 3: User Story 1 - Create a scoped personal token (Priority: P1) 🎯 MVP

**Goal**: Members create, view, edit, rename, rotate manually and revoke named scoped tokens; the secret is shown once; the token can only do what its scopes and owner allow.

**Independent Test**: Create a token with only `read_messages`; reading messages succeeds, sending is refused; the secret is not retrievable after the creation dialog closes; the 51st token (11th for a bot) is refused; guests and a disabled server cannot create.

### Tests for User Story 1

- [X] T020 [P] [US1] Backend tests in `zerver/tests/test_api_tokens.py` for create/list/patch/rotate/revoke endpoints: secret returned once, only last four listed, 50/10 limits, guest and disabled-server refusal, expiry capping, a token calling these endpoints is refused, owner-loses-ability shrinks access (spec US1 scenarios 1–6)
- [X] T021 [P] [US1] Backend tests in `zerver/tests/test_api_token_scopes.py` for `GET /api/v1/api_tokens/current` and for the "token intersect owner abilities" rule (private channel not subscribed, FR-004)
- [X] T022 [P] [US1] Node tests in `web/tests/settings_api_tokens.test.cjs` for the Connected-apps panel logic (scope list, plain-words labels, expiry options, once-shown secret dialog, client-configuration download content)

### Implementation for User Story 1

- [X] T023 [US1] Implement create/edit/rotate/revoke actions in `zerver/actions/api_tokens.py` with the per-user lock-and-count limit (FR-002, `data-model.md APIToken.kind`), validation of `data-model.md APIToken.name`, `APIToken.scopes`, `APIToken.expires_at` (capped by `Realm.api_token_max_lifetime_days`), and `created`/`access_changed`/`rotated`/`revoked` activity events (FR-001, FR-010, FR-032, FR-036, FR-038) (depends on T011, T012)
- [X] T024 [US1] Implement `POST/GET /json/api_tokens`, `PATCH/DELETE /json/api_tokens/{id}` and `POST /json/api_tokens/{id}/rotate` in `zerver/views/api_tokens.py` per `contracts/management-api.md`, wired in `zerver/urls.py` as session-only (depends on T023)
- [X] T025 [US1] Implement `GET /api/v1/api_tokens/current` in `zerver/views/api_tokens.py` per `contracts/public-api.md` (full-access key returns all nine scopes) and wire it in `zerver/urls.py` with no required scope (FR-007, FR-015)
- [X] T026 [US1] Send the emailed connection receipt (name, access, channels, expiry, client configuration without the secret) on creation, with a template under `zerver/templates/zerver/emails/` and its registration for email-template tests (FR-040) in `zerver/actions/api_tokens.py`
- [X] T027 [US1] Document `GET /api/v1/api_tokens/current` in `zerver/openapi/zulip.yaml` (including `**Changes**` note and new error codes) and add `api_docs/unmerged.d/ZF-*.md` following `.claude/rules/api-changelog.md`; make `zerver/tests/test_openapi.py` pass
- [X] T028 [P] [US1] Build the "Connected apps" personal settings panel in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens_*.hbs`: create dialog, plain-words scopes, expiry selector, once-shown secret with Copy and Download client configuration, list with last four, edit/rotate/revoke; register the panel in the settings overlay modules
- [X] T029 [US1] Add the Realm-property UI to hide creation for guests and when the feature is off, using the realm properties from T007 and `web/src/` state initialization; extend `zerver/lib/events.py` / `zerver/lib/realm_settings` plumbing so the settings reach `/register`, realm update events and `PATCH /realm` (document in `zerver/openapi/zulip.yaml` per `contracts/public-api.md` "Realm properties")

**Checkpoint**: US1 independently functional and testable (MVP).

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: Channel-limited tokens read and send only in listed channels, never see DMs by any route, and receive live events only for those channels, enforced server-side.

**Independent Test**: A read-only token limited to two channels reads history and live messages from them, cannot reach other channels or DMs by any route, and removing a channel takes effect on the next request.

### Tests for User Story 2

- [X] T030 [P] [US2] Backend tests in `zerver/tests/test_api_token_scopes.py` (or a dedicated `zerver/tests/test_api_token_channels.py`) enumerating every message read path — fetch, single-message lookup, history, narrow matching, search, send, uploads, unread counts, read receipts — asserting 0 DM or unlisted-channel leakage (SC-003, FR-012)
- [X] T031 [P] [US2] Event tests in `zerver/tests/test_event_system.py` / `zerver/tests/test_events.py`: server-side narrowing with and without client filters, and channel removal taking effect on the next request (FR-014, spec US2 scenarios 3 and 6)
- [X] T032 [P] [US2] Tests in `zerver/tests/test_api_tokens.py` for creation-time channel accessibility, expiry-reminder behaviour hooks, and deleted/inaccessible channels granting nothing (`data-model.md APIToken.channel_ids`, FR-013)

### Implementation for User Story 2

- [X] T033 [US2] Implement shared channel-limit helpers (allowed-channel resolution at request time, DM exclusion, narrow rewriting) in `zerver/lib/api_token_channels.py` honouring `data-model.md APIToken.channel_ids` (null = unlimited; empty list invalid; inaccessible or deleted channels ignored)
- [X] T034 [US2] Enforce channel limits in message fetch, single-message lookup, history, narrow matching and search in `zerver/lib/message.py` and `zerver/views/message_fetch.py` (depends on T033)
- [X] T035 [US2] Enforce channel limits on send (listed channels only, never DMs) and reactions/uploads in `zerver/views/message_send.py`, `zerver/views/reactions.py` and `zerver/views/upload.py` (depends on T033)
- [X] T036 [US2] Enforce server-side event restriction in `zerver/tornado/event_queue.py`, `zerver/tornado/views.py` and `zerver/views/events_register.py` so channel-limited tokens only receive events for listed channels regardless of client filters (R5) (depends on T033)
- [X] T037 [US2] Refuse channel-limited tokens on every route not marked channel-safe (unread counts, read receipts and any other route that could reveal DM or other-channel content) by completing channel-safe markings in `zerver/urls.py` and the check in `zerver/lib/rest.py` (FR-008, edge cases) (depends on T034–T036)
- [X] T038 [US2] Accept and validate `channel_ids` in create/edit paths in `zerver/actions/api_tokens.py` (creator must access every channel, FR-013) and the channel picker in `web/src/settings_api_tokens.ts` / `web/templates/settings/api_tokens_*.hbs`
- [X] T039 [US2] Document channel-limit behaviour on affected endpoints and the `channel_ids` / `channels` fields of the self-description endpoint in `zerver/openapi/zulip.yaml`; extend `api_docs/unmerged.d/ZF-*.md`
- [X] T040 [P] [US2] Extend node tests in `web/tests/settings_api_tokens.test.cjs` for the channel picker

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P2)

**Goal**: Unauthenticated app submits a request, user approves on the connect screen, and the app's poll receives the token exactly once; apps can amend pending requests and extend existing connections.

**Independent Test**: Start a request unauthenticated, open the link signed in, click Connect, and confirm the next poll returns the token once, then `claimed`.

### Tests for User Story 3

- [X] T041 [P] [US3] Backend tests in `zerver/tests/test_api_token_requests.py` for submit/poll/amend per `contracts/public-api.md`: pending → approved → claimed, simultaneous claims yielding one token, wrong secret/unknown/other-realm id being indistinguishable, 24 h expiry for approve and claim, amend bumping `data-model.md APITokenConnectionRequest.version`, stale-version 409, rate limiting and duplicate collapsing (FR-016–FR-020, FR-023, FR-026)
- [X] T042 [P] [US3] Backend tests in `zerver/tests/test_api_token_requests.py` for extending an existing connection without changing its secret (FR-024) and disconnect removing it from lists (FR-025)
- [ ] T043 [P] [US3] Node tests in `web/tests/connect_app.test.cjs` for connect-screen rendering and Connect action state

### Implementation for User Story 3

- [X] T044 [US3] Implement request creation, polling and amendment in `zerver/actions/api_tokens.py` and `zerver/views/api_token_requests.py`: validate `data-model.md APITokenConnectionRequest.app_name`, `.scopes`, `.channel_ids`, `.rotation_destination_url`, `.rotation_interval_days`; generate `.public_id` and `.polling_secret_hash` (shown once); enforce the `.status` transitions and `.version` rules; never-reveal-existence errors (FR-017, FR-019, FR-023)
- [X] T045 [US3] Implement approval ("Connect") for requests the viewer can fully grant: issue the token (kind CONNECTION), hold `data-model.md APITokenConnectionRequest.encrypted_secret` only between approval and claim, atomic once-only claim that clears it, and `approved`/`claimed` activity events (R7, FR-021–FR-023) in `zerver/actions/api_tokens.py`
- [X] T046 [US3] Implement extend-existing approval that adds access to `data-model.md APITokenConnectionRequest.extends_token` without changing its secret (FR-024, R9) in `zerver/actions/api_tokens.py`
- [X] T047 [US3] Implement disconnect (revoke and remove from all lists) in `zerver/actions/api_tokens.py` and ensure `DELETE /json/api_tokens/{id}` uses it for kind CONNECTION (FR-025)
- [X] T048 [US3] Implement management endpoints `GET /json/api_token_requests/{public_id}` (per-item `needs_approval` markers and `version`) and `POST /json/api_token_requests/{public_id}/connect` in `zerver/views/api_tokens.py` and the unauthenticated `/api/v1/api_token_requests` endpoints in `zerver/views/api_token_requests.py`, wired in `zerver/urls.py` with the public ones exempt from scope enforcement and rate limited (FR-026)
- [X] T049 [US3] Implement the server-rendered `GET /connect/{public_id}` page in `zerver/views/api_token_requests.py` and `zerver/templates/zerver/connect_app.html` (login redirect, app name, plain-language access, channels, expiry, rotation destination)
- [X] T050 [P] [US3] Implement the connect screen in `web/src/connect_app.ts` (Connect button, version quoting, conflict/expired handling) and its styles per `.claude/rules/css.md`; verify with `.claude/skills/visual-test/SKILL.md`
- [X] T051 [US3] Expire stale requests and clear unclaimed approved secrets after 24 h in the cron command skeleton `zerver/management/commands/process_api_tokens.py` (data-model.md state transitions), with tests in `zerver/tests/test_api_token_requests.py`
- [X] T052 [US3] Document the public request/poll/amend endpoints in `zerver/openapi/zulip.yaml` (new `api_docs/` page only if required by `zerver/tests/test_openapi.py`) and extend `api_docs/unmerged.d/ZF-*.md`

**Checkpoint**: US3 works; self-approval flow is end to end.

---

## Phase 6: User Story 4 - Ask an administrator for access you don't have (Priority: P2)

**Goal**: Requests exceeding the connecting user's abilities are marked "Needs approval", approvers are notified, review in a Requests view, and approve or decline; the approver becomes the token's user and the requester is recorded.

**Independent Test**: As a member, request beyond your abilities, ask an administrator, approve as an approver, confirm notifications, token issuance to the app and "approved by" display.

### Tests for User Story 4

- [X] T053 [P] [US4] Backend tests in `zerver/tests/test_api_token_requests.py` for ask collapsing, DM to every approver, approve-with-shortened-expiry, decline, approval only applying to the reviewed version (stale → 409, or re-review on access-adding amendments), approver deactivated after approving, and token access never exceeding requested items (FR-019, FR-021, FR-022, spec US4 scenarios 1–6)
- [X] T054 [P] [US4] Node tests in `web/tests/admin_api_tokens.test.cjs` for the Requests view and needs-approval markers

### Implementation for User Story 4

- [X] T055 [US4] Implement ask-administrator, approver approve (token's user = approver, requester recorded per `data-model.md APIToken.requester`, `APIToken.approver`), decline, and the amendment re-review rule from `data-model.md` "State transitions" in `zerver/actions/api_tokens.py`, authorized by `can_approve_api_token_connections_group` (FR-021, FR-022; research R8 mitigations)
- [X] T056 [US4] Implement `POST .../ask_administrator`, `GET /json/api_token_requests`, `POST .../approve` and `POST .../decline` in `zerver/views/api_tokens.py` and `zerver/urls.py` per `contracts/management-api.md`
- [X] T057 [US4] Send notification-bot DMs for approval needed, approved and declined, using `internal_send_private_message` in `zerver/actions/api_tokens.py`, with message text kept in one place for tests (FR-040, SC-008)
- [X] T058 [P] [US4] Build the organization Requests view in `web/src/admin_api_tokens.ts` and `web/templates/settings/admin_api_tokens_*.hbs` (app, requester, access, channels, expiry, rotation destination; approve with optional shortened expiry, decline)
- [X] T059 [US4] Add the "Needs approval" markers and "Ask an administrator" action to `web/src/connect_app.ts` and `zerver/templates/zerver/connect_app.html`

**Checkpoint**: US3 and US4 flows both complete.

---

## Phase 7: User Story 6 - Administrators see and control everything (Priority: P2)

**Goal**: Administrators list, inspect and revoke all tokens and connections, see activity, set who may create and approve, cap lifetime, and see a deactivated user's tokens on their profile; deactivation and password change revoke tokens immediately.

**Independent Test**: Create tokens as several users; an administrator sees them all with owners and activity, revokes one, deactivates a user (tokens stop and appear on the profile).

### Tests for User Story 6

- [X] T060 [P] [US6] Backend tests in `zerver/tests/test_api_tokens.py` for admin `?all=true` pagination, non-admins seeing only owned/requested tokens, `GET /json/users/{user_id}/api_tokens`, activity listing and sampling (≤ 1 `used` row per token/operation/hour, last-used ≤ once/minute), 90-day activity purge, and revoked-token cleanup (30 days, connections immediately) (FR-033, FR-034, FR-038, FR-039, FR-042)
- [X] T061 [P] [US6] Backend tests in `zerver/tests/test_api_tokens.py` and `zerver/tests/test_users.py` / `zerver/tests/test_settings.py` for revocation on deactivation and password change (including approver deactivated) and the unchanged key-regeneration behaviour (FR-035, FR-043); and in `zerver/tests/test_realm.py` for the three realm settings and lifetime cap
- [X] T062 [P] [US6] Node tests in `web/tests/admin_api_tokens.test.cjs` for the admin list, activity view and profile-modal section

### Implementation for User Story 6

- [X] T063 [US6] Revoke all of a user's tokens on deactivation and password change in `zerver/actions/users.py` and `zerver/actions/user_settings.py` (FR-035)
- [X] T064 [US6] Implement admin listing, `GET /json/api_tokens/{id}/activity`, `GET /json/users/{user_id}/api_tokens` and admin revoke in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`
- [X] T065 [US6] Record sampled `used` activity (address, operation, ≤ 1 per token/operation/hour) and `last_used` (≤ once/minute) using memcached guards in `zerver/lib/api_tokens.py`, called from the authentication path (FR-038, FR-042); ensure actions appear in the organization audit log as the token's user (FR-003, FR-038)
- [X] T066 [US6] Add cleanup of revoked tokens after 30 days and activity older than 90 days to `zerver/management/commands/process_api_tokens.py` (FR-039)
- [X] T067 [US6] Add realm-setting handling (`can_create_api_tokens_group`, `can_approve_api_token_connections_group`, `api_token_max_lifetime_days` allowed values 30/90/180/365/none per `data-model.md Realm additions`) to `PATCH /realm` in `zerver/views/realm.py` and `zerver/actions/realm_settings.py`, enforce them in token creation/approval, and document in `zerver/openapi/zulip.yaml`
- [X] T068 [P] [US6] Build the organization "API tokens" panel (all tokens, filters, revoke, Activity view, settings controls) in `web/src/admin_api_tokens.ts` and `web/templates/settings/admin_api_tokens_*.hbs`
- [X] T069 [P] [US6] Add the user's tokens and connected apps section to the admin view of the user profile modal in `web/src/user_profile.ts` and its template under `web/templates/`
- [X] T070 [US6] Expiry reminders 7 days and 1 day before expiry to owner and requester, idempotent via `data-model.md APIToken.reminder_7d_sent_at` and `APIToken.reminder_1d_sent_at`, in `zerver/management/commands/process_api_tokens.py`, with email templates and tests in `zerver/tests/test_api_token_rotation.py` (FR-040, spec US2 scenario 7)
- [X] T071 [US6] Add the cron entry for `process_api_tokens` in `puppet/zulip/manifests/app_frontend_base.pp` (and the matching production cron documentation) so the command runs regularly

**Checkpoint**: Administration complete; stories 1–4 and 6 independently functional.

---

## Phase 8: User Story 5 - Automatic rotation delivered to a secret store (Priority: P3)

**Goal**: Tokens rotate every 1–90 days, new secrets are delivered signed over https to a permitted destination with retries, the previous secret lives 24 h, and a test delivery is available.

**Independent Test**: Enable rotation with a test destination, trigger rotation, verify the signed payload, both secrets valid 24 h then only the new one, and forced failures yielding retries and a final DM.

### Tests for User Story 5

- [X] T072 [P] [US5] Backend tests in `zerver/tests/test_api_token_rotation.py` for rotation timing, previous-secret grace (exactly 24 h) and overlapping rotations (older secret invalidated immediately), signature verification per `contracts/rotation-delivery.md`, retry schedule (T+0, +5, +15, +30, +60 min), final-failure DM, https-only and SSRF-denied destinations including redirect hops, 10 s timeout, and test-delivery payload without the real secret (FR-027–FR-032)
- [X] T073 [P] [US5] Node tests in `web/tests/settings_api_tokens.test.cjs` for the rotation controls and once-shown signing secret

### Implementation for User Story 5

- [X] T074 [US5] Implement signing and delivery through `OutgoingSession` in `zerver/lib/api_token_delivery.py` per `contracts/rotation-delivery.md` (headers, body, up to 3 re-checked https redirects, ≤ 1 KiB response excerpt, 10 s timeout), validating `data-model.md APIToken.rotation_destination_url` as https only and applying the operator allowlist decision from research.md R6
- [X] T075 [US5] Implement rotation scheduling and manual/automatic rotation in `zerver/actions/api_tokens.py` and `zerver/management/commands/process_api_tokens.py` using `data-model.md APIToken.rotation_interval_days`, `APIToken.next_rotation_at`, `APIToken.delivery_attempts`, `APIToken.delivery_next_attempt_at` and `APIToken.pending_delivery_secret` (encrypted until delivery succeeds or retries are exhausted), recording `rotated`, `delivery_succeeded` and `delivery_failed` activity (FR-027, FR-029)
- [X] T076 [US5] Implement per-token signing secret generation/reset (`data-model.md APIToken.signing_secret`, shown once) and `POST /json/api_tokens/{id}/rotation_signing_secret` and `POST /json/api_tokens/{id}/rotation_destination/test` in `zerver/views/api_tokens.py` and `zerver/urls.py` (FR-028, FR-031)
- [X] T077 [US5] Send the rotation-failure DM to the token's user after the fifth failed attempt in `zerver/actions/api_tokens.py` (FR-029, FR-040)
- [X] T078 [US5] Carry the rotation destination and interval from a connection request into the token on approval in `zerver/actions/api_tokens.py` (`data-model.md APITokenConnectionRequest.rotation_destination_url`, `.rotation_interval_days`) and show it in the connect screen (FR-018)
- [X] T079 [P] [US5] Add rotation settings, "Send test delivery" with status/response display, and once-shown signing secret to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens_*.hbs`
- [X] T080 [US5] Document the operator allowlist and the rotation delivery contract in `docs/production/` (the relevant Smokescreen/outgoing-proxy page) and extend `docs/subsystems/api-tokens.md`

**Checkpoint**: All six stories functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, hardening and validation across stories.

- [X] T081 [P] Write help center articles under `starlight_help/src/content/docs/` (connected apps/API tokens for members, administrator management, connection requests, rotation) after reading `docs/documentation/helpcenter.md`, and link them from the relevant settings pages and `starlight_help/src/content/docs/include/`
- [X] T082 [P] Write `docs/subsystems/api-tokens.md` (architecture, scope registry rules, channel-limit helpers, security notes) and add it to the docs index
- [X] T083 Finalize `api_docs/unmerged.d/ZF-*.md` and `**Changes**` notes for every new or changed public endpoint and realm property, per `.claude/rules/api-changelog.md`
- [X] T084 Security review pass over the authentication branch, scope enforcement, channel limits, approver-as-token-user semantics and SSRF handling (plan.md flags these for human review); record any findings as follow-up issues, not code comments
- [X] T085 Run `./tools/lint`, `./tools/test-backend` for `zerver.tests.test_api_tokens`, `zerver.tests.test_api_token_scopes`, `zerver.tests.test_api_token_requests`, `zerver.tests.test_api_token_rotation`, `zerver.tests.test_openapi` and touched existing modules (with `--coverage` for new `zerver/lib` and `zerver/actions` files), and `./tools/test-js-with-node`
- [ ] T086 Run the scenarios in `quickstart.md`, including the SC-005 regression check against API-key, mobile, terminal-client and webhook usage
- [ ] T087 Run `/self-review` and visually verify every new web UI surface in light and dark themes and narrow widths using `.claude/skills/visual-test/SKILL.md` and `.claude/rules/ui-testing.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none; start immediately.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories.
- **US1 (Phase 3)** and **US2 (Phase 4)**: depend only on Foundational. US2's UI task T038 extends US1's panel files, so run it after T028; T037 depends on T034–T036.
- **US3 (Phase 5)**: depends on Foundational and on the token actions in US1 (T023–T024); channel handling in requests reuses T033.
- **US4 (Phase 6)**: depends on US3 (approval machinery, connect screen).
- **US6 (Phase 7)**: depends on Foundational and US1; T067 and the Requests/approver settings integrate with US4.
- **US5 (Phase 8)**: depends on US1 (rotate action, T023) and on T066/T071 (cron command and entry); T078 depends on US3.
- **Polish (Phase 9)**: after the desired stories are complete.

### Within Each Story

Models/lib before actions, actions before views/URLs, views before UI; tests accompany each layer and must pass before the commit.

### Story completion order

Foundational → US1 → US2 → US3 → US4 → US6 → US5 (US2 and US6's backend can proceed in parallel with US3 once US1 is done).

### Commit mapping (plan.md)

1: T004–T009; 2: T010–T013, T018 (plus T063 if revocation hooks are kept in commit 2 per plan); 3: T014–T016, T019; 4: T030–T037; 5: T020–T029, T038, T060–T067; 6: T041–T059; 7: T070–T080 (rotation); 8: web tasks T028, T043, T050, T058, T068, T069, T079; 9: T081–T083.

## Parallel Opportunities

- Setup: T002 and T003.
- Foundational: T010, T011 and T016 together after models; tests T017–T019 together once their targets exist.
- US1: T020, T021, T022 together; T028 (web) parallel with backend T023–T027.
- US2: T030–T032 together; T034, T035, T036 touch different files and can run in parallel after T033.
- US3: T041–T043 together; T050 parallel with backend T044–T049.
- US4: T053 and T054 together; T058 parallel with T055–T057.
- US6: T068 and T069 together; T060–T062 together.
- US5: T072 and T073 together; T079 parallel with T074–T078.
- Polish: T081 and T082.

### Parallel Example: User Story 2

```text
Task: "Tests for every message read path in zerver/tests/test_api_token_channels.py"       (T030)
Task: "Event restriction tests in zerver/tests/test_event_system.py"                         (T031)
# After T033 (shared helpers):
Task: "Enforce channel limits in zerver/lib/message.py and zerver/views/message_fetch.py"  (T034)
Task: "Enforce channel limits on send in zerver/views/message_send.py"                     (T035)
Task: "Server-side event restriction in zerver/tornado/event_queue.py"                     (T036)
```

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup, then Phase 2 Foundational (security-critical; get review early).
2. Phase 3 (US1). **Stop and validate** with the US1 independent test and quickstart Scenario 1. Note that a token without US2 can be created with no channel limit only; do not expose channel-limit UI until US2 enforcement lands.

### Incremental Delivery

1. Foundation → US1 (scoped tokens) → US2 (channel limits; the other P1) → US3 → US4 → US6 → US5, validating each story independently against its quickstart scenario and the SC-005 regression check.
2. Each story ships as its own reviewable commit series per plan.md; the security-critical commits (authentication branch, scope enforcement, approval-by-someone-else) go to maintainers first.

## Notes

- [P] tasks touch different files and have no unmet dependencies.
- Decision recorded (no one available to ask): tests are included because repository rules require them; US6 is ordered before US5 because its priority (P2) is higher than rotation (P3).
- Decision recorded: revocation on deactivation/password change (T063) is grouped with US6 where the spec requires it; the plan's commit 2 may include it earlier without changing the task.
- Do not add comments describing the change; do not reference line numbers in comments or commit messages (AGENTS.md).

## Implementation notes

- T014/T015: the scope registry is central (`zerver/lib/api_token_scopes.py`, keyed by normalized route and method) instead of per-route kwargs in `zproject/urls.py`; completeness is enforced by `zerver/tests/test_api_token_scopes.py`.
- The management endpoints for connection requests live under `/json/api_token_connections` (not `/json/api_token_requests`), because `/json/X` is matched against the OpenAPI documentation of `/api/v1/X`, which now documents the public `api_token_requests` endpoints. The public endpoints use the new `allow_unauthenticated` view flag in `rest_dispatch`.
- T058/T068: the approver Requests view and the administrator list of all tokens are sections of the Connected apps panel (`web/src/settings_api_tokens.ts`), shown to those who may use them.
- Not done: T043 (no node test for `web/src/connect_app.ts`), T086 (quickstart scenarios were covered by backend tests, not run against a live server), T087 (no visual verification of the new web UI surfaces was possible here).
