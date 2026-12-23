---
description: "Task list for API tokens and connected apps"
---

# Tasks: API Tokens and Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md and spec.md; data-model.md, research.md, contracts/connected-apps-api.md, and quickstart.md inform the tasks.

**Tests**: Include focused backend, frontend, and browser tests because the plan specifies them and the feature's acceptance criteria depend on them.

**Organization**: Tasks are grouped by user story. Stories follow their priority order in spec.md; US6 is the final P1 story listed before the P2 stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches separate files and has no incomplete-task dependency.
- **[Story]**: User story label for story-phase tasks.
- Task descriptions identify the implementation or test file.

## Phase 1: Setup

**Purpose**: Add the feature-wide operator switch and establish the Django model module used by later phases.

- [ ] T001 [P] Add the default-on API-token issuance setting and operator override in `zproject/default_settings.py` and `zproject/prod_settings_template.py`.
- [ ] T002 [P] Create `zerver/models/api_tokens.py` and register it in `zerver/models/__init__.py` for feature model discovery.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement the shared credential record, secret handling, and authentication enforcement needed by the user stories.

- [ ] T003 [P] Implement the canonical scope catalog, secret generation/digest helpers, expiry checks, and owner/channel validation in `zerver/lib/api_tokens.py`.
- [ ] T004 Implement the `APIToken` model in `zerver/models/api_tokens.py`, using the canonical constraints in `data-model.md` for `API token.id`, `API token.realm`, `API token.owner`, `API token.name`, `API token.secret_digest`, `API token.credential_type`, `API token.scopes`, `API token.allowed_streams`, `API token.created_by`, `API token.created_at`, `API token.last_used_at`, `API token.expires_at`, `API token.revoked_at`, `API token.previous_secret_digest`, `API token.previous_secret_valid_until`, `API token.rotation_interval_days`, `API token.rotation_destination`, `API token.encrypted_rotation_signing_secret`, and `API token.encrypted_pending_secret`.
- [ ] T005 Add the additive `APIToken` schema migration in `zerver/migrations/0819_api_tokens.py`, including the indexed digest lookup and uniqueness constraints required by `data-model.md` API token fields `realm`, `owner`, `secret_digest`, `created_at`, `last_used_at`, `expires_at`, and `revoked_at`.
- [ ] T006 Resolve scoped credentials in the shared authentication path in `zerver/decorator.py`, preserve legacy `UserProfile.api_key` resolution, and reject wrong, expired, revoked, deactivated-owner, and password-change-invalidated credentials through `zerver/lib/api_tokens.py`.
- [ ] T007 Enforce catalog scopes and optional channel restrictions as additive, default-deny checks for every supported API action, including REST, uploads, events, query-string credentials, and incoming webhooks, in `zerver/lib/api_tokens.py`, `zerver/decorator.py`, `zerver/lib/events.py`, `zerver/tornado/event_queue.py`, `zerver/views/upload.py`, and each applicable `zerver/webhooks/*/view.py`.
- [ ] T008 Add shared auth-boundary coverage for indexed token lookup, legacy-key passthrough, default-deny unmapped actions, channel limits, and immediate expiry/revocation in `zerver/tests/test_api_tokens.py`.

**Checkpoint**: Scoped credentials resolve through the existing authentication inputs and cannot increase the owner's current permissions; all user-story work can now begin.

---

## Phase 3: User Story 1 - Create a least-privilege token (Priority: P1) 🎯 MVP

**Goal**: Let eligible users and bot owners create, view, rotate, and revoke individually scoped credentials with a one-time secret display.

**Independent Test**: Create a channel-limited read token, verify allowed reads work and sends, direct messages, other channels, and unmapped actions are denied; verify list/detail never reveal its secret and revoked/expired credentials fail.

### Tests for User Story 1

- [ ] T009 [P] [US1] Add backend tests for personal and bot token creation, supported expiry choices, channel selection, active-token limits, one-time secret return, listing, and revocation in `zerver/tests/test_api_tokens.py`.
- [ ] T010 [P] [US1] Add browser coverage for creating, copying, downloading, listing, and revoking a personal token in `web/e2e-tests/settings_api_tokens.test.ts`.

### Implementation for User Story 1

- [ ] T011 [US1] Implement transactional personal/bot token creation, supported expiry validation, per-owner active limits, list/update/revoke actions, and lifecycle activity calls in `zerver/actions/api_tokens.py`.
- [ ] T012 [US1] Implement authenticated self-service token endpoints with server-wide issuance gating in `zerver/views/api_tokens.py` and register their routes in `zerver/urls.py`.
- [ ] T013 [US1] Add token management state and interactions to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs`, including one-time secret copy/download and secret-free list/detail rendering.
- [ ] T014 [US1] Add the API-token section entry and feature availability gating to `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs`.
- [ ] T015 [US1] Add the bot-owner token management entry point to `web/src/settings_bots.ts` and `web/templates/settings/bot_api_key_details.hbs`.

**Checkpoint**: A user can independently create and manage a scoped token, and the secret is available only at creation or explicit rotation.

---

## Phase 4: User Story 2 - Connect an app to an account (Priority: P1)

**Goal**: Let an app start a private, updateable connection request and let a signed-in user review, approve, and claim it.

**Independent Test**: Start a connection request, review and approve it in a browser, claim once to receive a working scoped credential, and confirm repeat claims disclose no secret.

### Tests for User Story 2

- [ ] T016 [P] [US2] Add backend tests for request creation/update, claim-credential authentication, request expiry, status polling, atomic one-time claim, and response secrecy in `zerver/tests/test_api_tokens.py`.
- [ ] T017 [P] [US2] Add browser tests for opening an approval URL, reviewing the latest request, approving within the user's access, and completing a mobile-originated browser flow in `web/e2e-tests/settings_api_tokens.test.ts`.

### Implementation for User Story 2

- [ ] T018 [US2] Implement `ConnectedApp` and `ConnectionRequest` in `zerver/models/api_tokens.py`, using `data-model.md` constraints for `Connected app.realm`, `Connected app.name`, `Connected app.requester`, `Connected app.token`, `Connected app.approver`, `Connected app.connected_at`, `Connected app.disconnected_at`, `Connection request.id`, `Connection request.realm`, `Connection request.connected_app`, `Connection request.requester`, `Connection request.app_name`, `Connection request.requested_scopes`, `Connection request.requested_streams`, `Connection request.requested_expires_at`, `Connection request.requested_rotation_interval_days`, `Connection request.requested_rotation_destination`, `Connection request.claim_secret_digest`, `Connection request.request_version`, `Connection request.approval_state`, `Connection request.claim_state`, `Connection request.created_at`, `Connection request.expires_at`, `Connection request.claimed_at`, and `Connection request.reviewed_version`.
- [ ] T019 [US2] Add the additive connected-app/request schema migration in `zerver/migrations/0820_connected_apps.py`, including the one-to-one token relation and unique indexed claim digest required by `data-model.md` `Connected app.token` and `Connection request.claim_secret_digest`.
- [ ] T020 [US2] Implement transactional start/update/status/claim, connected-app rename, and disconnect actions with row locking, 24-hour expiry, version increments, request validation, one-time secret delivery, and immediate revocation on disconnect in `zerver/actions/api_tokens.py`.
- [ ] T021 [US2] Implement the server-gated unauthenticated app request and claim API plus signed-in approval page endpoints in `zerver/views/api_tokens.py`; register paths in `zerver/urls.py` and document the request/update/status/claim schemas in `zerver/openapi/zulip.yaml` and `api_docs/connected-apps.md`.
- [ ] T022 [US2] Implement the connected-app approval and self-service list/manage interface in `web/src/settings_api_tokens.ts` and `web/templates/settings/connected_apps.hbs`.

**Checkpoint**: New app requests can be approved and claimed once; request and claim capabilities cannot be used as Zulip API credentials.

---

## Phase 5: User Story 3 - Request administrator approval (Priority: P1)

**Goal**: Route requests beyond the requester's current access to authorized approvers and ensure approval applies to the exact version reviewed.

**Independent Test**: Submit a request for inaccessible scopes or channels, verify approvers see the full current request, approve the displayed version, and confirm the approver owns the resulting credential while the requester remains recorded; stale approval and decline issue no credential.

### Tests for User Story 3

- [ ] T023 [US3] Add backend tests for approval-group authorization, requester notification, approver notification, expected-version conflicts, decline, inaccessible channels, and approver-owned credentials in `zerver/tests/test_api_tokens.py`.

### Implementation for User Story 3

- [ ] T024 [US3] Implement approval/decline state transitions against `request_version`, compute the required approver and token owner from current scope/channel access, and preserve requester attribution in `zerver/actions/api_tokens.py`.
- [ ] T025 [US3] Add approver review, ask-an-administrator, decline, and outcome notifications to `zerver/views/api_tokens.py`, `web/src/settings_api_tokens.ts`, and `web/templates/settings/connected_apps.hbs`.

**Checkpoint**: Elevated requests are all-or-nothing, approved by an authorized person, and tied to the exact request version reviewed.

---

## Phase 6: User Story 6 - Keep existing integrations working (Priority: P1)

**Goal**: Preserve existing Full access key behavior, client authentication inputs, and regeneration semantics while scoped tokens are enabled.

**Independent Test**: Run existing Full access key scenarios and verify their behavior remains unchanged, then regenerate a Full access key and confirm independently created scoped tokens remain valid.

### Tests for User Story 6

- [ ] T026 [US6] Add regression coverage for Basic auth, supported alternate credential inputs, mobile/push behavior, incoming webhooks, legacy key cache invalidation, and independent token survival after Full access key regeneration in `zerver/tests/test_api_tokens.py` and the existing API authentication tests.

### Implementation for User Story 6

- [ ] T027 [US6] Audit and adjust only integration points needed to preserve legacy API-key lookup, caching, push-device invalidation, and regeneration in `zerver/decorator.py`, `zerver/models/users.py`, and `zerver/actions/user_settings.py`.

**Checkpoint**: Existing Full access keys and clients continue to use their established behavior without migration or forced rotation.

---

## Phase 7: User Story 4 - Rotate credentials and manage expiry (Priority: P2)

**Goal**: Support manual replacement, scheduled automatic rotation, secure callback delivery, overlap, expiry, and retry reporting.

**Independent Test**: Configure and test-deliver to an accepted HTTPS destination, trigger automatic rotation, verify signed delivery and 24-hour overlap, then verify retries, final failure notification, and expiry boundaries.

### Tests for User Story 4

- [ ] T028 [US4] Add backend tests for manual rotation, destination validation, callback signing, redirect rejection, fixed retry candidate, five-attempt/two-hour retry behavior, overlap expiry, and test-delivery response sanitization in `zerver/tests/test_api_tokens.py`.

### Implementation for User Story 4

- [ ] T029 [US4] Implement persisted `RotationDelivery` state in `zerver/models/api_tokens.py`, using `data-model.md` constraints for `Rotation delivery.id`, `Rotation delivery.token`, `Rotation delivery.delivery_type`, `Rotation delivery.candidate_digest`, `Rotation delivery.attempt_count`, `Rotation delivery.next_attempt_at`, `Rotation delivery.state`, `Rotation delivery.last_status_code`, `Rotation delivery.last_response_body`, `Rotation delivery.created_at`, and `Rotation delivery.completed_at`.
- [ ] T030 [US4] Add the additive rotation delivery migration in `zerver/migrations/0821_api_token_rotation_delivery.py`, including indexes and bounded attempt/result fields from `data-model.md` `Rotation delivery`.
- [ ] T031 [US4] Implement manual rotation, test delivery without a live credential, HTTPS/public-address validation, signing-secret encryption, callback signing, bounded HTTP requests, same-candidate retries, activation-after-delivery, and overlap invalidation in `zerver/actions/api_tokens.py` and `zerver/lib/api_tokens.py`.
- [ ] T032 [US4] Implement durable due-rotation processing, callback retries, and pending-delivery cancellation with execution-time status checks in `zerver/worker/api_tokens.py` and `zerver/management/commands/process_api_token_jobs.py`.
- [ ] T033 [US4] Add rotation configuration, test delivery, expiry display, and replacement-secret UX to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs`.
- [ ] T034 [US4] Document rotation options and the connected-app callback contract in `zerver/openapi/zulip.yaml` and `api_docs/connected-apps.md`.

**Checkpoint**: Rotation never activates an undelivered replacement, retries reuse one candidate, and expiry/revocation invalidates all credentials immediately.

---

## Phase 8: User Story 5 - See and control organization credentials (Priority: P2)

**Goal**: Give users and administrators credential inventory, activity, revocation, organization policy, retention, and expiry reminders.

**Independent Test**: As an administrator, locate a credential, inspect owner/requester/access/activity, change policy, revoke it, and verify immediate rejection and removal from active views.

### Tests for User Story 5

- [ ] T035 [P] [US5] Add backend tests for organization inventory visibility, per-user profile inventory, administrator revocation, policy group/max-lifetime enforcement, guest denial, audit activity sampling/retention, expiry reminders, and connection receipts in `zerver/tests/test_api_tokens.py`.
- [ ] T036 [P] [US5] Add browser coverage for organization inventory filters, credential detail/activity, policy editing, and administrator revocation in `web/e2e-tests/settings_api_tokens.test.ts`.

### Implementation for User Story 5

- [ ] T037 [US5] Implement `TokenActivity` in `zerver/models/api_tokens.py`, using `data-model.md` constraints for `Token activity.id`, `Token activity.realm`, `Token activity.token`, `Token activity.connected_app`, `Token activity.connection_request`, `Token activity.actor`, `Token activity.action`, `Token activity.occurred_at`, `Token activity.ip_address`, and `Token activity.details`.
- [ ] T038 [US5] Add the additive activity and organization-policy migration in `zerver/migrations/0822_api_token_activity_and_policy.py`, including `data-model.md` `Organization token policy.token-creation group`, `Organization token policy.connected-app approval group`, and `Organization token policy.maximum token lifetime` defaults and allowed values.
- [ ] T039 [US5] Add Realm token-creation group, app-approval group, and maximum-lifetime settings with validation, permission-group registration, and `RealmAuditLog` updates in `zerver/models/realms.py` and `zerver/actions/realm_settings.py`.
- [ ] T040 [US5] Implement lifecycle and sampled-use activity writes, creation/approval policy enforcement, authorized inventory queries, administrator/profile views, revocation, 30-day credential and 90-day activity cleanup, seven-day/one-day expiry reminders, and approval/receipt email notifications in `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, and `zerver/worker/api_tokens.py`.
- [ ] T041 [US5] Add organization credential inventory and policy controls to `web/src/settings_org.ts`, `web/src/settings_api_tokens.ts`, and `web/templates/settings/api_tokens_admin.hbs`.
- [ ] T042 [US5] Add token and connected-app inventory to the user's admin profile view in `web/src/settings_users.ts` and `web/templates/settings/active_user_list_admin.hbs`.

**Checkpoint**: Users and authorized administrators can identify, manage, and revoke credentials; policy, notification, audit, and retention rules are enforced.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete documentation, operator visibility, security review, and focused end-to-end validation across stories.

- [ ] T043 Add API token and connected-app help, expiry, and security guidance following `docs/documentation/helpcenter.md` in `starlight_help/src/content/docs/api-tokens.mdx` and update the API key guide in `api_docs/api-keys.md`.
- [ ] T044 Add beta usage and lifecycle metrics for token creation, scoped-token share, approval rate/time, and rotation delivery results in `zerver/actions/api_tokens.py` and `zerver/lib/api_tokens.py`.
- [ ] T045 Verify no token, claim, signing secret, pending secret, or authorization header reaches logs; complete the focused auth-scope, request-race, and outbound-request security review in `zerver/tests/test_api_tokens.py` and `zerver/lib/api_tokens.py`.
- [ ] T046 Run `./tools/test-backend zerver.tests.test_api_tokens`, `./tools/test-js-with-node`, `./tools/test-js-with-puppeteer web/e2e-tests/settings_api_tokens.test.ts`, and the scenarios in `specs/001-api-tokens-connected-apps/quickstart.md`; resolve any failures in the affected implementation and test files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the operator switch and model module.
- **Foundational (Phase 2)**: Depends on Setup and blocks every user story because scoped credentials share its model and authentication enforcement.
- **User Stories (Phases 3–8)**: Start after Phase 2. Their order follows spec priority; app approval depends on the request lifecycle from US2, and rotation and organization controls build on the credential lifecycle.
- **Polish (Phase 9)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2 only; independently deliverable as the MVP.
- **US2 (P1)**: Depends on Phase 2 and US1's token creation/action primitives.
- **US3 (P1)**: Depends on US2's request and approval page lifecycle.
- **US6 (P1)**: Depends on Phase 2 auth integration; regression validation can proceed independently from app lifecycle work.
- **US4 (P2)**: Depends on US1's token lifecycle and US2's connected-app credential support.
- **US5 (P2)**: Depends on credential and connection records from US1–US4 for complete organization inventory and audit.

### Parallel Opportunities

- In Phase 2, T003 can proceed alongside T004; authentication and mapping work follows the model/library interfaces.
- Within US1, test authoring (T009–T010) can proceed in parallel with one another; backend actions and frontend work have separate files once the endpoint contract is settled.
- Within US2, browser work and backend lifecycle tests touch separate files; OpenAPI documentation can proceed alongside endpoint implementation once the contract is stable.
- US6 regression tests can proceed in parallel with US2 and US3 after foundational auth behavior exists.
- US4 callback worker and user-interface work use separate files after the delivery model and action interface are agreed.
- US5 backend activity/policy work and browser inventory work can proceed in parallel after the relevant endpoint shapes are established.

### Parallel Example: User Story 1

```text
Task T009: Add backend token lifecycle tests in zerver/tests/test_api_tokens.py
Task T010: Add token management browser tests in web/e2e-tests/settings_api_tokens.test.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1).
3. Validate the independent test criteria for US1, including the shared auth boundaries.
4. The MVP scope is personal/bot scoped tokens, least-privilege enforcement, expiry, and self-service revoke; connected-app approval and rotation can follow incrementally.

### Incremental Delivery

1. Deliver US1 token creation and management.
2. Add US2 app connection and one-time claim.
3. Add US3 elevated approval and US6 legacy compatibility verification.
4. Add US4 rotation and expiry lifecycle.
5. Add US5 organization-wide inventory, policy, notifications, and audit.

### Parallel Team Strategy

After Phase 2, backend, browser, and documentation tasks can proceed in parallel where listed above. Keep changes to shared model/action files serialized by their task dependencies.
