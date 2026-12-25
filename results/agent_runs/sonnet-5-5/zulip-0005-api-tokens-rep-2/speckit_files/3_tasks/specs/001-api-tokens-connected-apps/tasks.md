---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, contracts/hook-delivery.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires every backend/API change to ship with tests (and the plan lists the test modules). Test tasks sit next to the code they cover and belong in the same commit as that code.

**Organization**: Grouped by user story. Zulip requires minimal coherent commits that each pass lint/tests; the plan's suggested commit order is reflected in the phase order, and each phase's tasks should be committed as one or a few commits (never a "fix" commit for an earlier one).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1–US8) for story-phase tasks only
- Constrained fields cite `data-model.md` as `Entity.field`; the canonical constraint lives there and is not repeated here.

## Path Conventions

Single Zulip repository (Django backend + TypeScript web app). Paths are relative to the repository root, as in plan.md "Source Code".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, scaffolding, and the scope catalog everything else depends on

- [ ] T001 Add the `API_TOKENS_ENABLED` server switch (default on) and the operator hook-destination allowlist setting in `zproject/default_settings.py` and `zproject/computed_settings.py`; document both in `docs/production/` settings docs
- [ ] T002 [P] Create the scope catalog (the nine scopes in `data-model.md` "Scope catalog") and endpoint→scope declaration helpers in `zerver/lib/api_token_scopes.py`
- [ ] T003 [P] Create empty module skeletons `zerver/lib/api_tokens.py`, `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, `zerver/views/api_token_connect.py`, `zerver/lib/api_token_hooks.py` and register `zerver/models/api_tokens.py` in `zerver/models/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, secret handling, authentication hook, and deny-by-default scope enforcement. No user story can start before this is complete.

**⚠️ CRITICAL**: Security-sensitive and migration work: pause for human review per AGENTS.md before merging.

- [ ] T004 Define `APIToken` in `zerver/models/api_tokens.py`, implementing the fields and constraints of `data-model.md` `APIToken.kind`, `APIToken.name`, `APIToken.scopes`, `APIToken.channel_ids`, `APIToken.secret_hash`, `APIToken.last_four`, `APIToken.previous_secret_hash`, `APIToken.previous_secret_valid_until`, `APIToken.expires_at`, `APIToken.rotation_interval_days`, `APIToken.hook_url`, `APIToken.hook_signing_secret`, `APIToken.hook_pending_approval`, `APIToken.revoked_at`, `APIToken.removed_at`, and the reminder flags
- [ ] T005 Define `APITokenConnectionRequest` in `zerver/models/api_tokens.py` per `data-model.md` `APITokenConnectionRequest.public_id`, `.polling_secret_hash`, `.app_name`, `.scopes`, `.channel_ids`, `.status`, `.version`, `.pending_secret_encrypted`, `.expires_at`, including its transitions
- [ ] T006 Define `APITokenEvent` in `zerver/models/api_tokens.py` per `data-model.md` `APITokenEvent.event_type`, `APITokenEvent.token` (nullable after removal), and the two listed indexes
- [ ] T007 Add realm fields per `data-model.md` "Realm additions" (`Realm.can_create_api_tokens_group`, `Realm.can_approve_api_token_connections_group`, `Realm.api_token_max_lifetime_days`) using `GroupPermissionSetting` in `zerver/models/realms.py`, with defaults from research R9
- [ ] T008 Generate the table migration `zerver/migrations/08xx_api_tokens.py` and, as a separate migration, the realm-field migration (with backfill of group defaults), following `docs/subsystems/schema-migrations.md`
- [ ] T009 Implement secret generation (`zt_` + 40 base62 characters), SHA-256 hashing, and `last_four` in `zerver/lib/api_tokens.py` for `APIToken.secret_hash` and `APIToken.last_four` (research R2)
- [ ] T010 Implement cached token lookup (memcached keyed by hash, synchronously invalidated on every change) and validity checks for current/previous secret, `APIToken.expires_at`, `APIToken.revoked_at` in `zerver/lib/api_tokens.py` and `zerver/lib/cache.py`
- [ ] T011 Hook the `zt_` branch into `access_user_by_api_key` and `validate_api_key` in `zerver/decorator.py` before `has_api_key_format`, storing the token in `RequestNotes.api_token` (`zerver/lib/request.py`); every failure raises `InvalidAPIKeyError`; legacy path unchanged
- [ ] T012 Implement deny-by-default scope enforcement in `rest_dispatch` (`zerver/lib/rest.py`) reading a `scope=` entry from `rest_path` flags; refuse tokens on undeclared endpoints and tokens on session-only endpoints
- [ ] T013 Implement effective-scope checks and the `last_used_at` (≤ once/minute) and sampled-use event guards (research R12) in `zerver/lib/api_tokens.py`
- [ ] T014 [P] Tests for hashing, lookup, cache invalidation, `InvalidAPIKeyError` uniformity, and legacy-key unchanged behavior in `zerver/tests/test_api_tokens.py` and `zerver/tests/test_decorators.py`
- [ ] T015 [P] Test that walks `zproject/urls.py` asserting every URL pattern is scope-declared or explicitly token-denied in `zerver/tests/test_api_token_scopes.py`
- [ ] T016 Declare a scope (or token-denied) for every existing REST endpoint across `zproject/urls.py` and `zerver/views/*.py` (~300 views, grouped by scope family), so T015 passes
- [ ] T017 Add the `x-token-scope` OpenAPI extension to `zerver/openapi/zulip.yaml` for existing endpoints and validate it in `zerver/tests/test_openapi.py`

**Checkpoint**: A manually inserted token authenticates and is scope-gated; legacy keys unaffected.

---

## Phase 3: User Story 1 - Create a scoped personal token (Priority: P1) 🎯 MVP

**Goal**: Members (and bot owners) create, list, rename, rotate manually, and revoke tokens; tokens authenticate anywhere an API key is accepted, within scopes ∩ user abilities.

**Independent Test**: Create a `messages:read` token; read succeeds, send refused; expired/revoked/rotated-out secrets fail like a wrong key.

- [ ] T018 [US1] Implement create/rename/edit/rotate/revoke actions in `zerver/actions/api_tokens.py`, enforcing the limits (50/user, 10/bot under a user row lock), `APIToken.name`, `APIToken.scopes`, `APIToken.expires_at` (realm max lifetime, FR-012), guest and group-permission checks (FR-011), `API_TOKENS_ENABLED`, and the 24-hour grace via `APIToken.previous_secret_hash` / `APIToken.previous_secret_valid_until`
- [ ] T019 [US1] Add `APITokenEvent` writes (`created`, `rotated`, `revoked`) from the actions in `zerver/actions/api_tokens.py`
- [ ] T020 [US1] Implement `GET/POST /api/v1/api_tokens`, `PATCH/DELETE /api/v1/api_tokens/{id}`, `POST .../rotate` in `zerver/views/api_tokens.py`, session-or-full-key only (tokens cannot manage tokens), returning the secret once, per `contracts/rest-api.md`; add routes in `zproject/urls.py`
- [ ] T021 [US1] Extend `GET /api/v1/users/me` with the `api_token` object when called with a token, in `zerver/views/users.py`
- [ ] T022 [P] [US1] Tests for all US1 acceptance scenarios (creation, limits, scope refusal, owner-ability intersection, expiry/revoke/rotate failures, guests, disabled server, max lifetime, bot tokens) in `zerver/tests/test_api_tokens.py`
- [ ] T023 [P] [US1] Document the endpoints in `zerver/openapi/zulip.yaml` (with `x-token-scope`), add `api_docs/changelog.md` entry, bump `API_FEATURE_LEVEL` in `version.py` per `.claude/rules/api-changelog.md`, and update `api_docs/api-keys.md`
- [ ] T024 [US1] Add `can_create_api_tokens_group` and `api_token_max_lifetime_days` to realm update events, `zerver/lib/events.py`, `zerver/actions/realm_settings.py`, and `PATCH /realm` in `zerver/views/realm.py`, with tests in `zerver/tests/test_events.py` and `zerver/tests/test_realm.py`
- [ ] T025 [US1] Build the personal settings "API tokens" section (list, create form with scope picker and allowed expiry options, one-time secret screen with copy and downloadable client config file, rename, rotate, revoke; legacy key labeled "Full access key") in `web/src/settings_api_tokens.ts`, `web/templates/settings/api_tokens_settings.hbs`, `web/src/settings_config.ts`, `web/styles/settings.css`
- [ ] T026 [P] [US1] Node tests for the new settings module in `web/tests/settings_api_tokens.test.cjs`, and a Puppeteer test in `web/e2e-tests/`
- [ ] T027 [US1] Visually verify the settings UI per `.claude/skills/visual-test/SKILL.md` (themes, narrow widths, long names)
- [ ] T028 [P] [US1] Help center article `starlight_help/src/content/docs/api-tokens.mdx` (create, scopes, expiry), following `docs/documentation/helpcenter.md`

**Checkpoint**: US1 fully functional and testable alone (MVP).

---

## Phase 4: User Story 2 - Channel-limited tokens (Priority: P1)

**Goal**: Server-enforced channel limits across all message operations and live events.

**Independent Test**: A two-channel token returns/sends/streams only for those channels and never DMs.

- [ ] T029 [US2] Implement `api_token_channel_filter(request)` in `zerver/lib/api_tokens.py` based on `APIToken.channel_ids`, read from the cached row, and validate creation-time access to listed channels (FR-015) in `zerver/actions/api_tokens.py`
- [ ] T030 [US2] Enforce the filter in narrow construction (forced recipient restriction, DMs excluded, applies to search, anchors, `found_*`, history, `messages/matches_narrow`) in `zerver/lib/narrow.py` and `zerver/views/message_fetch.py`
- [ ] T031 [US2] Enforce on single-message access (`access_message*`) and all message-related operations: reactions, flags/read state, edits, deletions, read receipts, uploads, in `zerver/lib/message.py`, `zerver/views/message_flags.py`, `zerver/views/reactions.py`, `zerver/views/message_edit.py`, `zerver/views/upload.py`
- [ ] T032 [US2] Enforce on the send path (channels only, allowed ones only) in `zerver/views/message_send.py` and `zerver/lib/streams.py`
- [ ] T033 [US2] Restrict event queues: record the token's channel set in `client_descriptor` and filter events in `zerver/tornado/event_queue.py`, `zerver/tornado/views.py`, and `zerver/lib/events.py` for any narrow or none
- [ ] T034 [P] [US2] Leak-exhaustive tests per read operation, send, uploads, flags, and event queues, plus channel removal on next request, deleted/archived channels, in `zerver/tests/test_api_token_channels.py` and `zerver/tests/test_events.py`
- [ ] T035 [US2] Add channel picker to the token form in `web/src/settings_api_tokens.ts` with tests in `web/tests/settings_api_tokens.test.cjs`
- [ ] T036 [P] [US2] Document channel limits and live-feed behavior in `zerver/openapi/zulip.yaml`, `api_docs/api-keys.md`, `api_docs/changelog.md`, and the help center article from T028

**Checkpoint**: US1 and US2 work independently and together.

---

## Phase 5: User Story 3 - Connect an app with one click (Priority: P2)

**Goal**: Unauthenticated app starts a request; user approves; app polls and receives the token once.

**Independent Test**: Start, open link as a user, Connect, poll twice: token once, then `claimed`.

- [ ] T037 [US3] Implement request creation (`APITokenConnectionRequest.public_id`, `.polling_secret_hash`, `.app_name`, `.scopes`, `.channel_ids`, validation of unknown scopes and invalid channels), update with `.version` increment, expiry (`.expires_at`, 24h), and status transitions in `zerver/actions/api_tokens.py`
- [ ] T038 [US3] Implement self-approval, decline, and claim under `select_for_update` (single winner, `.version` match, `.pending_secret_encrypted` cleared at claim, secret returned exactly once) in `zerver/actions/api_tokens.py`
- [ ] T039 [US3] Implement extra-access requests (`existing_token`) extending scopes without changing the secret, logging `scopes_changed`, in `zerver/actions/api_tokens.py`
- [ ] T040 [US3] Implement unauthenticated `POST /api/v1/api_token_requests`, `PATCH .../{id}`, `POST .../{id}/poll` with polling-secret checks and IP rate limits and the per-realm outstanding cap (FR-036) in `zerver/views/api_token_connect.py`, `zerver/lib/rate_limiter.py`, `zproject/urls.py`
- [ ] T041 [US3] Implement the session endpoints `GET /connect/{id}` (Django-rendered page, app name shown as unverified untrusted text, scopes in plain words, channels, expiry), `POST /json/api_token_requests/{id}/approve` and `.../decline` in `zerver/views/api_token_connect.py`; template in `templates/zerver/api_token_connect.html` with styles in `web/styles/`
- [ ] T042 [US3] "Connected apps" list (rename, rotate, disconnect) in `web/src/settings_connected_apps.ts` and `web/templates/settings/connected_apps_settings.hbs`; disconnect revokes and removes the connection from all lists (`zerver/actions/api_tokens.py`)
- [ ] T043 [P] [US3] Tests for all US3 scenarios (incl. wrong polling secret, 24h expiry, claimed-once, concurrent decisions, rate limiting) in `zerver/tests/test_api_token_requests.py`
- [ ] T044 [P] [US3] OpenAPI, changelog, and help center ("Connect an app") updates in `zerver/openapi/zulip.yaml`, `api_docs/changelog.md`, `starlight_help/src/content/docs/connected-apps.mdx`
- [ ] T045 [US3] Visually verify the connect page and Connected apps list per `.claude/skills/visual-test/SKILL.md`; node tests in `web/tests/settings_connected_apps.test.cjs`

---

## Phase 6: User Story 4 - Ask an administrator (Priority: P2)

**Goal**: Over-scope requests are marked "Needs approval" and routed to approvers; approval issues the token to the approver as user.

**Independent Test**: Non-admin asks for a private channel; approver is notified, approves; token owner/requester recorded; app receives it.

- [ ] T046 [US4] Compute per-item "Needs approval" (scopes/channels exceeding the user's abilities) in `zerver/lib/api_tokens.py`, shown on the connect page (`templates/zerver/api_token_connect.html`)
- [ ] T047 [US4] Implement `ask_admin` (status `needs_approval`, approver DMs sent once per ask via the notification bot, research R11) and approver approval with optional shortened expiry, stale-version rejection (`APITokenConnectionRequest.version`), `requested_by`/`approved_by` recording, approver-as-user token, and requester notifications in `zerver/actions/api_tokens.py`
- [ ] T048 [US4] Add `can_approve_api_token_connections_group` to realm settings events/API (`zerver/lib/events.py`, `zerver/views/realm.py`) and `GET /json/api_token_requests` plus `POST .../ask_admin` in `zerver/views/api_token_connect.py`
- [ ] T049 [US4] Organization "API tokens" page Requests tab (review with plain statement of delegation to approver, approve/decline) in `web/src/admin_api_tokens.ts`, `web/templates/settings/admin_api_tokens_requests.hbs`
- [ ] T050 [P] [US4] Tests for all US4 scenarios (including approver-as-user limits, stale approval, requester-vs-approver race, notification counts) in `zerver/tests/test_api_token_requests.py`
- [ ] T051 [P] [US4] Document in OpenAPI/changelog and help center (`starlight_help/src/content/docs/connected-apps.mdx`), node tests in `web/tests/admin_api_tokens.test.cjs`

---

## Phase 7: User Story 5 - Automatic rotation with hook delivery (Priority: P2)

**Goal**: Rotation every N days with signed HTTPS hook delivery, safe against SSRF.

**Independent Test**: Receiver gets a signed delivery, old secret valid 24h, retries then DM; internal destinations refused.

- [ ] T052 [US5] Implement hook URL validation (https only, `APIToken.hook_url`), signing with `APIToken.hook_signing_secret` (shown once), and delivery via `OutgoingSession` (10s timeout, ≤3 re-validated redirects, 2 KiB truncated body) per `contracts/hook-delivery.md` in `zerver/lib/api_token_hooks.py`; add the dev-environment resolver check (research R6)
- [ ] T053 [US5] Support `APIToken.rotation_interval_days` and `next_rotation_at` in create/edit actions and the `PATCH` view; apply `hook_pending_approval` activation on approval (FR-027) in `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`
- [ ] T054 [US5] Implement the `api_token_hook_delivery` queue worker with retry backoff (1, 5, 15, 30, 60 min) and final DM in `zerver/worker/api_token_hook_delivery.py`; register in `zerver/lib/queue.py` and `zproject/computed_settings.py`
- [ ] T055 [US5] Implement `process_api_tokens` (due rotations with `select_for_update(skip_locked=True)`, publish after commit, run every minute, `--once` flag) in `zerver/management/commands/process_api_tokens.py`; add the supervisor program under `puppet/zulip/templates/supervisor/` and manifest entries
- [ ] T056 [US5] Add `POST /api/v1/api_tokens/{id}/test_hook` (status and truncated body returned only to the hook editor) in `zerver/views/api_tokens.py`
- [ ] T057 [US5] Add Smokescreen default `deny_ranges` for loopback/link-local/metadata in `puppet/zulip/` configuration and docs under `docs/production/`
- [ ] T058 [P] [US5] Tests: signature, grace expiry, second rotation within 24h, retries, final DM, http refused, redirect re-validation, loopback/link-local/metadata refused (SC-010) in `zerver/tests/test_api_token_hooks.py`
- [ ] T059 [US5] Rotation and hook fields plus "Send test delivery" in the token form and Connected apps (`web/src/settings_api_tokens.ts`, `web/src/settings_connected_apps.ts`); OpenAPI, changelog, help center updates; visual check
- [ ] T060 [P] [US5] Node test for the hook UI in `web/tests/settings_api_tokens.test.cjs`

---

## Phase 8: User Story 6 - Administrator visibility and revocation (Priority: P2)

**Goal**: Org-wide listing, Activity, revocation, max lifetime setting.

**Independent Test**: Admin lists all tokens, opens Activity, revokes; token fails at once.

- [ ] T061 [US6] Implement `GET /json/api_tokens/all` (`?user_id=`), `GET /api/v1/api_tokens/{id}/events`, and admin revoke with permission checks (non-admins see only their own) in `zerver/views/api_tokens.py`
- [ ] T062 [US6] Write sampled `used` events (once per token/endpoint/hour with IP) from `rest_dispatch` using the research R12 guard in `zerver/lib/rest.py`, `zerver/lib/api_tokens.py`
- [ ] T063 [US6] Organization "API tokens" admin page (all tokens, Activity view, revoke, max lifetime dropdown) in `web/src/admin_api_tokens.ts`, `web/templates/settings/admin_api_tokens.hbs`
- [ ] T064 [P] [US6] Tests for visibility, no-secret listing, sampling frequency, revoke immediacy, non-admin denial in `zerver/tests/test_api_tokens.py`
- [ ] T065 [P] [US6] OpenAPI/changelog, help center admin article `starlight_help/src/content/docs/manage-api-tokens.mdx`; node tests and visual check

---

## Phase 9: User Story 7 - Lifecycle (Priority: P3)

**Goal**: Deactivation and password change revoke tokens; admins see them on profiles; revoked tokens are purged.

**Independent Test**: Deactivate a user with tokens; all fail instantly and appear on the profile.

- [ ] T066 [US7] Implement `revoke_all_user_tokens` (with cache invalidation) in `zerver/actions/api_tokens.py` and call it from `do_deactivate_user` (`zerver/actions/users.py`) and password change/reset paths (`zerver/actions/create_user.py`, `zerver/views/auth.py`, `zerver/forms.py`); regenerating the legacy key does not touch tokens
- [ ] T067 [US7] Retention in `process_api_tokens`: remove revoked non-connection tokens after 30 days, disconnected connections immediately, purge sampled events after 90 days, keep approval/revocation events one year, per `data-model.md` "State" and `APITokenEvent.token`, in `zerver/management/commands/process_api_tokens.py`
- [ ] T068 [US7] Admin view of a user's tokens and connected apps on the user profile modal in `web/src/user_profile.ts`, `web/templates/user_profile_modal.hbs`
- [ ] T069 [P] [US7] Tests: deactivation, password change, guest-role reduction, disconnect, retention purge in `zerver/tests/test_api_tokens.py`, `zerver/tests/test_users.py`

---

## Phase 10: User Story 8 - Notifications and receipts (Priority: P3)

**Goal**: Receipt email and 7-day/1-day expiry reminders.

**Independent Test**: Token expiring in 8 days yields reminders at 7 and 1 days.

- [ ] T070 [P] [US8] Email templates for receipt (no secret) and reminders in `templates/zerver/emails/api_token_receipt.*` and `templates/zerver/emails/api_token_expiry_reminder.*`
- [ ] T071 [US8] Send the receipt on creation/approval in `zerver/actions/api_tokens.py`; idempotent reminders using `reminder_7d_sent`/`reminder_1d_sent` to the token's user and requester in `process_api_tokens`
- [ ] T072 [P] [US8] Tests for email content (no secret), once-only reminders, and recipients in `zerver/tests/test_api_token_emails.py`; add the templates to email preview/tests registry in `zerver/tests/test_email_log.py` if required

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T073 [P] Final consistency pass on docs: `api_docs/api-keys.md`, `docs/subsystems/` developer notes on the scope declaration convention
- [ ] T074 Ensure `zerver/tests/test_openapi.py` covers every new endpoint and every event/field change; run `./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_decorators zerver.tests.test_events zerver.tests.test_openapi`
- [ ] T075 Run `./tools/lint`, `./tools/test-js-with-node`, and backend coverage (`fix-backend-coverage` skill) for all new files
- [ ] T076 Performance check for SC-006 (one cached lookup per request) on a key-authenticated endpoint
- [ ] T077 Walk through `quickstart.md` scenarios 2–7 end to end
- [ ] T078 Run `/self-review` and a security-focused review (hashing, SSRF, enumeration, rate limits) before proposing a PR

---

## Dependencies & Execution Order

- Setup (1) → Foundational (2) → stories. Within Foundational: T004–T008 → T009–T013 → T014–T017.
- US1 and US2 (P1): US2 depends on US1's actions/views; T029 can start once T018 exists.
- US3 depends on US1/US2; US4 depends on US3; US5 depends on US1 (and US3/US4 for the pending-hook activation); US6 depends on US1 (T062 needs T013); US7 depends on US1 and US6's retention hooks in `process_api_tokens` (created in US5, T055); US8 depends on US1 and `process_api_tokens` (T055).
- Stories not listed as dependencies of each other may proceed in parallel once their prerequisites are complete.

## Parallel Opportunities

- Setup: T002 and T003. Foundational tests T014 and T015 in parallel after T013.
- Per story, the `[P]` test/docs tasks run alongside the frontend work (e.g. US1: T022, T023, T026, T028).
- After US1 and US2: US3→US4 (one developer) in parallel with US5 and US6 (others).

## Implementation Strategy

- **MVP**: Phases 1–3 (US1) deliver scoped, expiring tokens with the web UI; add Phase 4 (US2) to complete the P1 channel limit before any release.
- **Incremental**: then US3→US4 (connect flow), US5 (rotation), US6 (admin), then US7/US8. Each phase is a separately testable and committable increment; the migration commits stay separate from logic commits.
- Pause for human review after Phase 2 (security-sensitive auth path and migrations).
