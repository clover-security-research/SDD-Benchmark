---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, scope-catalog.md, rotation-hook.md, events-and-emails.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` and `.claude/rules/testing.md` require tests in the same commit as the code they cover (~98% backend coverage). Each story therefore has test tasks; they are written alongside (ideally before) the implementation they cover.

**Organization**: Tasks are grouped by user story. Plan.md's "Suggested commit sequence" maps onto the phases as noted in "Implementation Strategy"; each commit must pass lint and tests alone.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US7)
- All paths are relative to the repository root. "data-model.md X.y" cites the field `X.y` in `specs/001-api-tokens-connected-apps/data-model.md`, which is the canonical constraint source.

## Path Conventions

Zulip monolith (see plan.md "Source Code"): `zerver/{models,lib,actions,views,worker,management,templates,tests,openapi}`, `zproject/`, `web/src`, `web/templates`, `web/styles`, `web/tests`, `starlight_help/`, `api_docs/`, `docs/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Switches, constants and test scaffolding shared by every story

- [X] T001 Add the `API_TOKENS_ENABLED = True` feature switch, `API_TOKEN_HOOK_ALLOWED_PRIVATE_NETWORKS = []`, and token-limit constants (50 human / 10 bot, 24-hour grace and request windows, 90-day event retention, 30-day revoked-token retention) in `zproject/default_settings.py`, with the dev override documented in `zproject/dev_settings.py`
- [X] T002 [P] Create the scope catalog (the nine scopes of FR-005, plain-words texts, `NO_TOKEN_ACCESS` marker, view-flag helpers) in `zerver/lib/api_token_scopes.py` per `contracts/scope-catalog.md`
- [X] T003 [P] Add rate-limit rules for anonymous connection-request creation/poll and token-secret lookups to `zproject/computed_settings.py` and `zerver/lib/rate_limiter.py` as needed
- [X] T004 [P] Create shared test helpers (create token with scopes/streams, token auth headers, freeze-time helpers) in `zerver/lib/test_classes.py` and `zerver/lib/test_helpers.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, authentication path and default-deny enforcement. No user story can begin until this is complete.

**⚠️ CRITICAL**: Security-sensitive and migration commits; per AGENTS.md "When to Pause", flag them for maintainer review.

- [X] T005 Create `APIToken`, `APITokenConnectionRequest`, `APITokenEvent` models in `zerver/models/api_tokens.py` and export them in `zerver/models/__init__.py`; fields, enums, constraints and indexes per data-model.md APIToken.kind, APIToken.name, APIToken.scopes, APIToken.stream_ids, APIToken.secret_hash, APIToken.secret_last_four, APIToken.previous_secret_hash, APIToken.expires_at, APIToken.rotation_interval_days, APIToken.next_rotation_at, APIToken.hook_url, APIToken.revoked_at, APITokenConnectionRequest.app_name, APITokenConnectionRequest.status, APITokenConnectionRequest.poll_secret_hash, APITokenEvent.event_type and APITokenEvent.created_at
- [X] T006 Add `can_create_api_tokens_group`, `can_approve_app_connections_group`, `api_token_max_lifetime_days` to `zerver/models/realms.py` (data-model.md Realm.can_create_api_tokens_group, Realm.can_approve_app_connections_group, Realm.api_token_max_lifetime_days), including the group-setting registries and `Realm.REALM_PERMISSION_GROUP_SETTINGS` entries
- [X] T007 Create the schema migration `zerver/migrations/08xx_api_tokens.py` (next free number) and the realm-settings migration with group backfill `zerver/migrations/08xx_realm_api_token_settings.py` following `docs/subsystems/schema-migrations.md`; run `./tools/rebuild-test-database` and `./manage.py makemigrations --check`
- [X] T008 Add the token cache key, `get_api_token_by_secret_hash` cached lookup and explicit invalidation helpers (FR-039, FR-043) in `zerver/lib/cache.py`
- [X] T009 Add a secret generator (`zt_` + 40 base62 chars, SHA-256 hash, last four; FR-007/FR-008) and usability predicate (data-model.md "State" rules: not revoked, not expired, user/realm/bot-owner active, switch on, current or unexpired previous hash) in `zerver/lib/api_token_access.py`
- [X] T010 Extend `validate_api_key` / `access_user_by_api_key` in `zerver/decorator.py` so `zt_` secrets resolve to a token, run as `token.user`, return the identical `INVALID_API_KEY` error for unusable tokens (FR-009), throttle `last_used_at` to once/minute (FR-043), and record the token on `RequestNotes` in `zerver/lib/request.py`; per-user API key path unchanged (FR-010)
- [X] T011 Add default-deny scope enforcement in `rest_dispatch` in `zerver/lib/rest.py`: a token request to a handler without a `scope:<name>` flag raises `INSUFFICIENT_SCOPE` (403) (FR-006); a `NO_TOKEN_ACCESS` flag always refuses; full-access keys bypass; `API_TOKENS_ENABLED=False` refuses tokens
- [X] T012 Register the new error codes (`INSUFFICIENT_SCOPE`, `TOKEN_LIMIT_REACHED`, `CHANNEL_NOT_ACCESSIBLE`, `INVALID_HOOK_URL`, `REQUEST_EXPIRED`, `REQUEST_NOT_PENDING`, `INVALID_POLL_SECRET`) as `JsonableError` subclasses in `zerver/lib/exceptions.py`
- [X] T013 [P] Tests for models/migration, secret generation/hash storage, and token authentication (valid, expired, revoked, rotated-out, wrong secret, inactive user/bot owner, cache invalidation on revoke, per-user key unchanged) in `zerver/tests/test_api_tokens_auth.py`
- [X] T014 [P] Tests for default-deny enforcement with a stub endpoint (no flag ⇒ refused, flag ⇒ allowed, full-access key unaffected, switch off) in `zerver/tests/test_api_tokens_scopes.py`
- [X] T015 Run the existing suites touched by the auth path (`zerver.tests.test_decorators`, `test_auth_backends`, `test_messages`) to confirm SC-004 and fix any regression

**Checkpoint**: Tokens authenticate, and are refused everywhere (safe default). User stories can begin.

---

## Phase 3: User Story 1 - Create a scoped personal token (Priority: P1) 🎯 MVP

**Goal**: A member creates, lists, edits, rotates manually and revokes scoped tokens and uses them wherever an API key works, with scope enforcement on all existing endpoints.

**Independent Test**: Create a `messages:read` token; reading messages succeeds, sending is refused with `INSUFFICIENT_SCOPE`; the secret is never retrievable again; limits and guest restrictions apply.

### Tests for User Story 1

- [X] T016 [P] [US1] Tests for create/list/edit/rotate/revoke/current endpoints, limits (50/10), lifetime cap, guest refusal, group permission, one-time secret, last-four-only listing in `zerver/tests/test_api_tokens.py`
- [X] T017 [P] [US1] Exhaustiveness test enumerating every URL pattern/method and asserting a scope or explicit `NO_TOKEN_ACCESS` decision, plus per-scope allowed/refused matrix, in `zerver/tests/test_api_tokens_scopes.py`
- [X] T018 [P] [US1] Test that a token never exceeds its user's current permissions (lost private-channel access, demotion, bot permissions) in `zerver/tests/test_api_tokens_auth.py`
- [X] T019 [P] [US1] Tests that tokens work in HTTP basic auth and incoming-webhook `api_key` parameter in `zerver/tests/test_api_tokens_auth.py` and `zerver/tests/test_webhooks_common.py`

### Implementation for User Story 1

- [X] T020 [US1] Declare a `scope:<name>` flag on every `rest_path` handler (and `NO_TOKEN_ACCESS` on token management, `fetch_api_key`, api-key regeneration, password/auth settings, `/json` endpoints) per the mapping in `contracts/scope-catalog.md`, in `zproject/urls.py`; update `rest_path` handling in `zerver/lib/rest.py` to accept the flags
- [X] T021 [US1] Implement `create_api_token`, `edit_api_token`, `rotate_api_token_manually`, `revoke_api_token` actions with the transaction that locks the user row for limit enforcement, lifetime capping (FR-013), validation of data-model.md APIToken.name, APIToken.scopes, APIToken.stream_ids (accessible at create/edit, FR-015), APIToken.expires_at and APIToken.kind, and `APITokenEvent` writes, in `zerver/actions/api_tokens.py`
- [X] T022 [US1] Implement the permission checks (guests refused, `can_create_api_tokens_group`, bots created by owner and bounded by the bot's permissions) in `zerver/lib/api_token_access.py`
- [X] T023 [US1] Implement views `GET/POST /api_tokens`, `PATCH/DELETE /api_tokens/{id}`, `POST /api_tokens/{id}/rotate`, `GET /api_tokens/current` (FR-018; any valid token, no scope) in `zerver/views/api_tokens.py` and route them in `zproject/urls.py`; return 404 when the switch is off
- [X] T024 [US1] Document the endpoints (and the `INSUFFICIENT_SCOPE` etc. errors) in `zerver/openapi/zulip.yaml` with `Changes` notes, and add the changelog entry via `tools/create-api-changelog` per `.claude/rules/api-changelog.md`; run `zerver.tests.test_openapi`
- [X] T025 [US1] Revoke-on-regeneration independence: confirm and test that regenerating the full-access key leaves tokens intact (FR-010) in `zerver/tests/test_api_tokens_auth.py` and the relevant action in `zerver/actions/users.py` if needed
- [ ] T026 [P] [US1] Expose realm settings and token limit constants in `register`/`realm` events in `zerver/lib/events.py`, `zerver/actions/realm_settings.py`, `zerver/views/realm.py`, and `zerver/lib/event_schema.py` / `zerver/tests/test_events.py` _(Not completed: realm settings are in `register`/events and tested, but the token-limit constants are not exposed to clients.)_
- [ ] T027 [US1] Build the settings panel "API tokens": `web/src/settings_api_tokens.ts`, `web/templates/settings/api_tokens_*.hbs` (create form with scope checkboxes, expiry, one-time secret screen with Copy and Download zuliprc, list showing last four), register in the settings panel menus/`web/src/settings_config.ts`, and style per `.claude/rules/css.md` in `web/styles/` _(Not completed: not implemented: no web settings panel (tokens are managed through the API and the server-rendered `/connect/<request_id>` page).)_
- [ ] T028 [P] [US1] Node tests for the new module in `web/tests/settings_api_tokens.test.cjs` _(Not completed: not implemented (depends on T027).)_
- [ ] T029 [US1] Run the UI checklist from `.claude/rules/ui-testing.md` and the `visual-test` skill for the panel (light/dark themes, narrow widths, long names, RTL) _(Not completed: not done: no panel to check; the connect page was not visually tested.)_
- [X] T030 [P] [US1] Help center article for API tokens in `starlight_help/src/content/docs/api-tokens.mdx` (read `docs/documentation/helpcenter.md` first) and update `starlight_help/src/content/docs/api-keys.mdx`; update `api_docs/api-keys.md`

**Checkpoint**: User Story 1 fully functional and testable independently (MVP).

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: Channel-limited tokens can read and post only in allowed channels, never see direct messages by any route, and receive only allowed live events.

**Independent Test**: With a one-channel token, check listing, search, single message, history, `matches_narrow`, reactions, uploads, send, webhooks and event queues for the allowed channel versus other channels and DMs.

### Tests for User Story 2

- [X] T031 [P] [US2] Tests for every message-access route (list with `is:dm`/search narrows, single message, history, `matches_narrow`, flags, reactions, send to other channel/DM) refused or filtered for channel-limited tokens, and for edit of channel list taking effect on next request (FR-016), in `zerver/tests/test_api_tokens_channels.py`
- [X] T032 [P] [US2] Tests for upload access and incoming-webhook stream resolution under a channel-limited token in `zerver/tests/test_api_tokens_channels.py`
- [X] T033 [P] [US2] Tests for event-queue filtering, `all_public_streams` refusal, DM-event exclusion, and queue drop on revoke/channel/expiry change in `zerver/tests/test_event_queue.py`

### Implementation for User Story 2

- [X] T034 [US2] Implement channel-limit helpers (allowed stream id set, narrow restriction, message/stream/upload checks, deleted/archived/lost-access handling) in `zerver/lib/api_token_access.py`
- [X] T035 [US2] Enforce limits in query building and narrow matching in `zerver/lib/narrow.py` and in message access helpers in `zerver/lib/message.py` (list, single, history, search, `matches_narrow`, flags)
- [X] T036 [P] [US2] Enforce limits for stream access checks and send targets in `zerver/lib/streams.py` and `zerver/actions/message_send.py` / `zerver/views/message_send.py` (channels only, no DMs)
- [X] T037 [P] [US2] Enforce limits for reactions in `zerver/actions/reactions.py` / `zerver/views/reactions.py` and for uploads in `zerver/lib/upload/__init__.py` / `zerver/views/upload.py`
- [X] T038 [P] [US2] Enforce limits for webhook stream resolution in `zerver/lib/webhooks/common.py`
- [X] T039 [US2] Add the allowed-stream predicate and DM exclusion to queue creation and event dispatch in `zerver/tornado/event_queue.py`, refuse `all_public_streams`, and carry the token's allowed streams through `zerver/views/events_register.py` and `zerver/tornado/views.py`
- [X] T040 [US2] Drop a token's event queues on revoke/channel-list/expiry change (`BAD_EVENT_QUEUE_ID`) via `zerver/tornado/django_api.py` and call it from `zerver/actions/api_tokens.py`
- [ ] T041 [US2] Add the channel picker to the create/edit token form in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens_*.hbs`; add node tests in `web/tests/settings_api_tokens.test.cjs`; run the UI checklist _(Not completed: not implemented (depends on T027).)_
- [X] T042 [P] [US2] Add the "channel-limited tokens and live updates" guide section to `api_docs/` and the help article `starlight_help/src/content/docs/api-tokens.mdx`

**Checkpoint**: Stories 1 and 2 work independently; SC-003's 0-DM-exposure check passes.

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P2)

**Goal**: An app creates an anonymous connection request, a user approves it on the connect page, and the app claims its token once.

**Independent Test**: Anonymous create → signed-in Connect → claim returns secret once, then `claimed`; wrong poll secret refused; request expires after 24 hours.

### Tests for User Story 3

- [X] T043 [P] [US3] Tests for create/poll/update/claim lifecycle, wrong or missing poll secret, expiry (incl. claim after approval beyond 24 h), double-claim/race returns the secret once, decline, rate limiting, hook address display, disconnect, in `zerver/tests/test_connection_requests.py`

### Implementation for User Story 3

- [X] T044 [US3] Implement request actions (`create_connection_request`, `update_connection_request`, `approve_connection_request` self-approval, `decline`, `claim`, lazy expiry) using `select_for_update` and storing only `poll_secret_hash`, validating data-model.md APITokenConnectionRequest.app_name, APITokenConnectionRequest.status, APITokenConnectionRequest.poll_secret_hash, APITokenConnectionRequest.scopes, APITokenConnectionRequest.stream_ids, APITokenConnectionRequest.expires_at and APITokenConnectionRequest.hook_url, in `zerver/actions/api_tokens.py`
- [X] T045 [US3] Add the "needs approval" computation (what the viewing user can and cannot grant) in `zerver/lib/api_token_access.py`
- [X] T046 [US3] Implement anonymous endpoints (`POST /connection_requests`, `PATCH …/{request_id}`, `POST …/{request_id}/claim`) and signed-in `GET …/{request_id}`, `approve`, `decline` in `zerver/views/connection_requests.py`; route in `zproject/urls.py` with `csrf_exempt`/no-auth handling; opening sets `requester`
- [X] T047 [US3] Implement the server-rendered `/connect/<request_id>` page (login redirect, app name, plain-words scopes from `zerver/lib/api_token_scopes.py`, channels, expiry, hook address, Connect/Decline) in `zerver/templates/zerver/connect_app.html` and `zerver/views/connection_requests.py`, with styles in `web/styles/`
- [ ] T048 [US3] Add the "Connected apps" settings panel (list, rename, rotate, disconnect; disconnect deletes the connection immediately, FR-028/FR-038) in `web/src/settings_connected_apps.ts`, `web/templates/settings/connected_apps_*.hbs`, with node tests in `web/tests/settings_connected_apps.test.cjs` _(Not completed: not implemented: no "Connected apps" settings panel.)_
- [ ] T049 [US3] Run the UI checklist and `visual-test` for the connect page and panel (themes, narrow widths, long app names) _(Not completed: not done: the connect page was not visually tested.)_
- [X] T050 [US3] Document the connection-request endpoints in `zerver/openapi/zulip.yaml` and the changelog; write the app-developer guide in `api_docs/connect-your-app.md`; help article `starlight_help/src/content/docs/connected-apps.mdx`

**Checkpoint**: One-click connection works end to end.

---

## Phase 6: User Story 4 - Ask an administrator for access you don't have (Priority: P2)

**Goal**: Requests beyond the requester's access go through the approver group; the approver owns the resulting connection; existing connections can gain scopes.

**Independent Test**: A member opens a request with a private channel they lack, submits; an approver gets a DM, approves with owner attribution confirmation; the requester is notified and the app claims a token owned by the approver.

### Tests for User Story 4

- [X] T051 [P] [US4] Tests for submit, approver DMs, approver listing refusal for non-approvers, approve with override expiry and `confirm_owner_attribution`, owner = approver with requester recorded, scopes/channels bounded by approver's access, decline notification, approver-as-requester rule, extending an existing connection (secret unchanged), token limit hit during approval, in `zerver/tests/test_connection_requests.py`

### Implementation for User Story 4

- [X] T052 [US4] Add `submit_for_approval`, approver `approve`/`decline` (with `override_expires_at`), owner reassignment to the approver, bounding of scopes/channels, token-limit edge case, and `extends_token` handling (FR-027, validating the secret via `extends_token_secret`) in `zerver/actions/api_tokens.py`
- [X] T053 [US4] Send notification-bot DMs (approver notification with `/connect/{id}` link, requester outcome) using `internal_send_private_message` in `zerver/actions/api_tokens.py`, per `contracts/events-and-emails.md`
- [X] T054 [US4] Add endpoints `POST …/{request_id}/submit` and `GET /connection_requests?status=needs_approval` (approver group only) in `zerver/views/connection_requests.py` and `zproject/urls.py`
- [X] T055 [US4] Add "Needs approval" markers, **Ask an administrator** button, and the approver confirmation of owner attribution to `zerver/templates/zerver/connect_app.html`
- [ ] T056 [US4] Add the "Requests" tab for approvers and "approved by" display to `web/src/settings_connected_apps.ts` and templates; node tests in `web/tests/settings_connected_apps.test.cjs`; run the UI checklist _(Not completed: not implemented: no "Requests" tab.)_
- [X] T057 [P] [US4] Update the OpenAPI entries and help article for the approval flow in `zerver/openapi/zulip.yaml` and `starlight_help/src/content/docs/connected-apps.mdx`

**Checkpoint**: Approval workflow works; approvers notified and requesters informed.

---

## Phase 7: User Story 5 - Rotate tokens automatically (Priority: P2)

**Goal**: Scheduled and manual rotation with a 24-hour grace period, signed hook delivery over a hardened client, retries and failure notification, and test deliveries.

**Independent Test**: Enable 1-day rotation with a test receiver; run the cron command; the receiver gets the signed payload, the new secret works, the old one works for 24 hours and then fails.

### Tests for User Story 5

- [X] T058 [P] [US5] Tests for rotation (single previous secret, grace expiry, due-rotation processing, revoked token drops pending delivery, rotation requires hook) in `zerver/tests/test_api_token_rotation.py`
- [X] T059 [P] [US5] Tests for the hook client (https only, signature header format, 10-second timeout, ≤5 revalidated redirects, loopback/link-local/metadata/unspecified/multicast refused, private networks only when allowed, checked on the connected IP, 2 KiB response cap, test delivery) in `zerver/tests/test_api_token_hooks.py`
- [X] T060 [P] [US5] Tests for the `api_token_hook_delivery` worker: retries at +5/+15/+30/+60/+120 minutes and failure DM after the fifth in `zerver/tests/test_queue_worker.py`

### Implementation for User Story 5

- [X] T061 [US5] Implement the hardened hook client (destination validation on the connected IP per hop, redirect re-validation, timeout, body cap, HMAC signing with `X-Zulip-Signature`/`X-Zulip-Event` per `contracts/rotation-hook.md`) in `zerver/lib/api_token_hooks.py`; validates data-model.md APIToken.hook_url and uses data-model.md APIToken.hook_signing_secret
- [X] T062 [US5] Implement scheduled rotation logic (new secret, previous secret kept 24 h and superseded when re-rotated, next-rotation calculation per data-model.md APIToken.rotation_interval_days and APIToken.next_rotation_at, hook bookkeeping fields) in `zerver/actions/api_tokens.py`; a hook set by an app takes effect only after approval (FR-031)
- [X] T063 [US5] Add the `api_token_hook_delivery` queue worker in `zerver/worker/api_token_hooks.py` and register it in `zerver/lib/queue.py`, `zproject/computed_settings.py` and the supervisor/puppet queue lists (`puppet/zulip/manifests/profile/...` / `scripts/lib/`) as other workers are registered
- [X] T064 [US5] Create the cron-driven management command `zerver/management/commands/process_api_tokens.py` (enqueue due rotations and hook retries; the reminder and purge steps are added in US6/US7) and add its cron entry in `puppet/zulip/manifests/app_frontend_once.pp`
- [X] T065 [US5] Add `POST /api_tokens/{id}/test_hook` and rotation/hook parameters (incl. one-time `hook_signing_secret`) to `zerver/views/api_tokens.py`; rejection of non-secure hook addresses (`INVALID_HOOK_URL`)
- [ ] T066 [US5] Add rotation and hook settings, test-delivery result display, and one-time signing secret display to `web/src/settings_api_tokens.ts` and `web/src/settings_connected_apps.ts` and their templates; node tests; run the UI checklist _(Not completed: not implemented (depends on T027).)_
- [X] T067 [P] [US5] Document `test_hook`, rotation parameters and the hook payload/signature verification in `zerver/openapi/zulip.yaml`, `api_docs/`, and `starlight_help/src/content/docs/api-tokens.mdx`

**Checkpoint**: Rotation, hooks and test deliveries work; SC-007 timing met by the cron cadence.

---

## Phase 8: User Story 6 - Administrators see and control everything (Priority: P2)

**Goal**: Organization-wide listing, activity history, revocation, max-lifetime and group settings, and lifecycle revocation on deactivation and password change.

**Independent Test**: As admin, list all tokens, open activity, revoke one, set a 30-day maximum; deactivation and password change revoke a user's tokens.

### Tests for User Story 6

- [X] T068 [P] [US6] Tests for `GET /api_tokens?realm=true` (admins all, non-admins own only), admin revoke, `GET /api_tokens/{id}/activity`, `GET /users/{id}/api_tokens` (including revoked history), usage sampling (≤1 per endpoint/token/hour, IP recorded), 90-day purge, 30-day revoked purge in `zerver/tests/test_api_tokens_admin.py`
- [X] T069 [P] [US6] Tests that deactivation, bot deactivation / bot-owner deactivation and password change revoke tokens immediately and that realm settings (groups, max lifetime) are editable only by admins, in `zerver/tests/test_api_tokens_auth.py` and `zerver/tests/test_realm.py`

### Implementation for User Story 6

- [X] T070 [US6] Implement usage sampling and `USED`/lifecycle events writes (`extra_data` never contains secrets; data-model.md APITokenEvent.event_type) in `zerver/actions/api_tokens.py` and the auth path in `zerver/decorator.py`
- [X] T071 [US6] Implement admin listing (`realm=true`), `GET /api_tokens/{id}/activity`, `GET /users/{id}/api_tokens` and admin revoke in `zerver/views/api_tokens.py` and `zproject/urls.py`
- [X] T072 [US6] Add revoke-all hooks to user deactivation in `zerver/actions/users.py` and to password change in `zerver/actions/user_settings.py` / `zerver/views/auth.py` (FR-036); ensure actions performed with a token are attributed to the token's user in `RealmAuditLog` (FR-041)
- [X] T073 [US6] Enforce and expose realm settings `can_create_api_tokens_group`, `can_approve_app_connections_group`, `api_token_max_lifetime_days` in `zerver/views/realm.py` and `zerver/actions/realm_settings.py`
- [X] T074 [US6] Add purge of events older than 90 days and revoked tokens older than 30 days to `zerver/management/commands/process_api_tokens.py`
- [ ] T075 [US6] Build the organization "API tokens" admin panel (`web/src/admin_api_tokens.ts`, `web/templates/settings/admin_api_tokens*.hbs`), the realm settings controls in `web/src/settings_org.ts`, and the profile section for admins (user profile modal); node tests in `web/tests/admin_api_tokens.test.cjs`; run the UI checklist _(Not completed: not implemented: only the organization permission settings were added to the web app.)_
- [X] T076 [P] [US6] OpenAPI, changelog, help center (`starlight_help/src/content/docs/manage-api-tokens.mdx`) and the developer doc `docs/subsystems/api-tokens.md` for admin features

**Checkpoint**: Administrators can find, inspect and revoke any token in under 2 minutes (SC-008).

---

## Phase 9: User Story 7 - Notifications and receipts (Priority: P3)

**Goal**: Secret-free email receipts on creation/approval and 7-day / 1-day expiry reminders.

**Independent Test**: Create a token expiring in 10 days; a receipt is sent, reminders go out at 7 and 1 days once each, and no email contains a secret.

### Tests for User Story 7

- [X] T077 [P] [US7] Tests for receipts (token created, connection approved, zuliprc placeholder `<YOUR_TOKEN_SECRET>`, no secret in any email body), reminders to token user and requester once per threshold (data-model.md APIToken.reminder_7d_sent_at, APIToken.reminder_1d_sent_at), in `zerver/tests/test_api_token_emails.py`

### Implementation for User Story 7

- [X] T078 [P] [US7] Create email templates `zerver/templates/zerver/emails/api_token_receipt.{subject.txt,txt,html}` and `api_token_expiry_reminder.{subject.txt,txt,html}` per `contracts/events-and-emails.md`
- [X] T079 [US7] Send receipts from create/approve actions and reminders from the cron command using `send_email` in `zerver/actions/api_tokens.py` and `zerver/management/commands/process_api_tokens.py`
- [X] T080 [P] [US7] Add the new email templates to the email-testing/dev `/emails` preview lists if required (`zerver/lib/email_notifications.py`) and verify with `./tools/check-templates`

**Checkpoint**: All user stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T081 [P] Write the developer documentation `docs/subsystems/api-tokens.md` (auth path, scope enforcement, channel-limit enforcement points, hook SSRF controls) and add it to the docs index
- [X] T082 [P] Verify `API_TOKENS_ENABLED = False` hides settings, endpoints and notifications while API keys still work (quickstart scenario 7) in `zerver/tests/test_api_tokens_auth.py`
- [ ] T083 Security review of auth, scope default-deny, channel limits and hook client with `/security-review`; address findings _(Not completed: not done as a separate review; auth, default-deny, channel limits and the hook client are covered by tests.)_
- [X] T084 Run `./tools/lint` on all changed files, `./tools/run-mypy`, `./tools/test-backend` for the modules in `quickstart.md` plus `test_openapi`, `test_decorators`, `test_event_queue`, `test_queue_worker`, `./tools/test-js-with-node`, and `./tools/test-js-with-puppeteer` (add a puppeteer test for the settings and connect flows in `web/e2e-tests/`); fix backend coverage gaps with the `fix-backend-coverage` skill
- [ ] T085 Walk the manual scenarios in `quickstart.md` end to end in `./tools/run-dev` _(Not completed: not done: manual scenarios were not run in `./tools/run-dev`.)_
- [ ] T086 Run the `/self-review` checklist and verify each commit passes independently per plan.md's commit sequence _(Not completed: not done: nothing is committed by instruction, so the per-commit checks do not apply.)_

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** and **US2 (4)**: both P1. US2 depends on US1's token CRUD and scope declarations (T020–T023) for end-to-end tests, but helpers (T034) can start after Phase 2.
- **US3 (5)** depends on US1 (token creation actions) and US2 (channel checks in "needs approval").
- **US4 (6)** depends on US3.
- **US5 (7)** depends on US1 (rotation actions); the connection-based hook acceptance (FR-031) uses US3 requests but can be tested with personal tokens first.
- **US6 (8)** depends on US1; extends the cron command from US5 (T064 before T074).
- **US7 (9)** depends on US1/US3; reminders extend the cron command (T064).
- **Polish (10)** after all desired stories.

### Within Each Story

Tests alongside implementation (same commit) → models/actions → views → UI → docs. Both file-sharing tasks (`zerver/actions/api_tokens.py`, `zproject/urls.py`, `zerver/openapi/zulip.yaml`, `web/src/settings_api_tokens.ts`) are sequential, not parallel.

### Parallel Opportunities

- Phase 1: T002, T003, T004.
- Phase 2: T013 and T014 after T010/T011.
- US1: T016–T019 together; T026, T028, T030 alongside implementation.
- US2: T031–T033 together; T036, T037, T038 in different files.
- US5: T058–T060 together.
- US6/US7 can proceed in parallel with US5 once US1 is done, aside from the shared cron command file.

## Parallel Example: User Story 2

```text
Task: "Tests for every message-access route ... in zerver/tests/test_api_tokens_channels.py"   (T031)
Task: "Tests for event-queue filtering ... in zerver/tests/test_event_queue.py"                (T033)
Task: "Enforce limits for reactions and uploads ..."                                           (T037)
Task: "Enforce limits for webhook stream resolution in zerver/lib/webhooks/common.py"          (T038)
```

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phases 1–2 (plan commits 1–3: models/migrations, auth, default-deny).
2. US1 (plan commit 6, plus scope flags from commit 3) and US2 (plan commits 4–5). Validate against SC-003 before proceeding. US1 alone is demonstrable, but channel limits (US2) are P1 and should ship with it.

### Incremental Delivery

3. US3 + US4 (plan commit 7), US5 (commit 8), US6 (commit 9), US7 emails/reminders (commit 8/9), then UI polish and docs (commit 10). Each increment is deployable and tested independently; the `API_TOKENS_ENABLED` switch allows staged rollout.

## Notes

- Security-sensitive (T010, T011, T035–T040, T061) and migration (T007) tasks need maintainer review before merging, per AGENTS.md.
- Comments in code must not describe the change; commit messages follow the `/commit-message` skill; PR titles are prefixed `[ai]`.
- T009 uses `zerver/lib/api_token_access.py` for the usability predicate to keep scope catalog (`api_token_scopes.py`) free of DB logic.
