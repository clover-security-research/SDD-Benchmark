---
description: "Task list for API Tokens and Connected Apps"
---

# Tasks: API Tokens and Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, quickstart.md

**Tests**: Include focused backend, frontend, auth, event, worker, and browser tests described by the implementation plan and quickstart validation scenarios.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches different files and has no dependency on unfinished tasks.
- **[Story]**: User story this task belongs to (US1–US5).
- Include repository paths in every task description.

## Phase 1: Setup

**Purpose**: Add the server-side rollout gate required before any token feature is exposed.

- [x] T001 Add the default-off `ENABLE_API_TOKENS` setting in `zproject/default_settings.py`.

---

## Phase 2: Foundational

**Purpose**: Add the shared policy and authentication foundations required by token creation and authorization.

- [x] T002 Add the Realm token policy fields and migration in `zerver/models/` and `zerver/migrations/`, implementing the canonical definitions for Organization token policy.token_creation_policy, Organization token policy.connection_approval_policy, and Organization token policy.maximum_token_lifetime_days in `specs/001-api-tokens-connected-apps/data-model.md`.
- [x] T003 Extend API-key credential resolution in `zerver/decorator.py` to recognize token credentials and attach request-scoped token context while preserving the existing `UserProfile.api_key` authentication and regeneration behavior.
- [x] T004 Add fail-closed scope-to-operation checks for all nine scopes in FR-003 and live user/channel permission helpers in `zerver/lib/api_tokens.py`; use them to enforce the feature gate, role policies, maximum lifetime, and channel-limit semantics from `specs/001-api-tokens-connected-apps/spec.md`.
- [x] T005 Add focused tests for the rollout gate, policy defaults/role cutoffs, legacy-key compatibility, and token request context in `zerver/tests/test_server_settings.py` and `zerver/tests/test_decorators.py`.

**Checkpoint**: Shared policy and credential-resolution foundations are ready; legacy key behavior remains covered before story work begins.

---

## Phase 3: User Story 1 - Create a least-privilege token (Priority: P1) 🎯 MVP

**Goal**: Let an eligible member or bot owner issue and manage a named token whose scopes, channels, expiry, and secret lifecycle are enforced on every authenticated path.

**Independent Test**: Create a limited token, verify its secret is returned once, confirm permitted actions work, confirm out-of-scope/channel/DM actions and events are denied, remove the owner's channel access and retry, and verify account limits and expiry policy.

### Tests for User Story 1

- [x] T006 [P] [US1] Add backend tests for token creation, one-time secret display, limits, expiry caps, scope enforcement, selected-channel access, direct-message denial, and immediate permission changes in `zerver/tests/test_api_tokens.py`.
- [x] T007 [P] [US1] Add regression tests for token-authenticated message delivery, event registration/filtering, upload access, and unchanged full-access API-key behavior in `zerver/tests/test_messages.py`, `zerver/tests/test_events.py`, `zerver/tests/test_upload.py`, and `zerver/tests/test_decorators.py`.
- [x] T008 [P] [US1] Add account-settings browser and frontend tests for creating, listing, renaming, editing, rotating, and revoking tokens in `web/e2e-tests/settings.test.ts` and `web/tests/settings_account.test.cjs`.

### Implementation for User Story 1

- [x] T009 [US1] Add the API token model and migration in `zerver/models/api_tokens.py` and `zerver/migrations/`, implementing the canonical definitions for API token.id, API token.realm, API token.user_profile, API token.name, API token.secret_digest, API token.previous_secret_digest, API token.previous_secret_valid_until, API token.scopes, API token.channels, API token.created_at, API token.expires_at, API token.revoked_at, API token.rotation_interval_days, API token.delivery_destination, API token.delivery_signing_key_ciphertext, API token.next_rotation_at, and API token.created_by in `specs/001-api-tokens-connected-apps/data-model.md`.
- [x] T010 [US1] Implement transactional token creation, metadata updates, revocation, and manual rotation in `zerver/actions/api_tokens.py`, including high-entropy digest-only secrets, human/bot active-token limits, owner and guest checks, channel membership validation, 7/30/90/365-day or selected-date expiry choices, current policy expiry caps, and revocation of both active and overlap credentials.
- [x] T011 [US1] Implement token list/create/get/update/revoke/rotate REST handlers in `zerver/views/api_tokens.py` and register their routes in `zproject/urls.py`, returning token secrets only at creation or rotation.
- [x] T012 [US1] Apply scope and channel-ceiling authorization to message, history/search, upload, channel, user, organization, webhook, and real-time event paths in `zerver/views/`, `zerver/lib/events.py`, and `zerver/tornado/event_queue.py`; ensure limited tokens cannot read or send direct messages and use current owner permissions on each request.
- [x] T013 [US1] Add the separate Connected apps/token management panel to `web/templates/settings/account_settings.hbs` and implement its create, safe metadata list/detail, update, rotate, and revoke interactions in `web/src/settings_account.ts`.

**Checkpoint**: User Story 1 works independently through REST and account settings, and legacy API-key calls still pass their regression coverage.

---

## Phase 4: User Story 2 - Connect an app (Priority: P1)

**Goal**: Let an app request organization access, let a signed-in user review or route the request for approval, and let the app claim the approved credential once.

**Independent Test**: Create and update an app request, approve an in-permission request in a browser, route elevated access to an approver, verify only the latest access can be approved, claim once, reject a second claim, and verify unresolved requests expire after 24 hours.

### Tests for User Story 2

- [x] T014 [P] [US2] Add backend tests for request creation/update/status, pending and declined outcomes, latest-version approval, elevated approval ownership, 24-hour expiry, invalid app secrets, concurrent approval/claim, and one-time credential disclosure in `zerver/tests/test_connected_apps.py`.
- [x] T015 [P] [US2] Add browser tests for the signed-in approval page, current request details, explicit CSRF-protected approve/decline actions, and pending approval notifications in `web/e2e-tests/connected_apps.test.ts`.

### Implementation for User Story 2

- [x] T016 [US2] Add connected-app, connection-request, and credential-delivery-envelope models and migrations in `zerver/models/api_tokens.py` and `zerver/migrations/`, implementing the canonical definitions for Connected app.id, Connected app.realm, Connected app.app_name, Connected app.requester, Connected app.credential_owner, Connected app.approver, Connected app.token, Connected app.created_at, Connected app.disconnected_at; Connection request.id, Connection request.public_id, Connection request.app_secret_digest, Connection request.realm, Connection request.app_name, Connection request.requester, Connection request.requested_scopes, Connection request.requested_channels, Connection request.requested_expires_at, Connection request.rotation_interval_days, Connection request.delivery_destination, Connection request.state, Connection request.created_at, Connection request.updated_at, Connection request.expires_at, Connection request.connection, Connection request.approver, Connection request.decision_at, Connection request.claimed_at, Connection request.delivery_envelope; and Credential delivery envelope.id, Credential delivery envelope.token, Credential delivery envelope.connection_request, Credential delivery envelope.ciphertext, Credential delivery envelope.purpose, Credential delivery envelope.created_at, Credential delivery envelope.expires_at, Credential delivery envelope.attempt_count, Credential delivery envelope.next_attempt_at, Credential delivery envelope.delivered_at, and Credential delivery envelope.consumed_at in `specs/001-api-tokens-connected-apps/data-model.md`.
- [x] T017 [US2] Implement transactional app request creation, mutation, approval/decline routing, initial connection creation, one-time claim, expiry, and approved additional-access requests in `zerver/actions/connected_apps.py`; use row locks or conditional state transitions and keep the app-held request secret as a digest.
- [x] T018 [US2] Implement app request create/update/status/claim REST operations in `zerver/views/connected_apps.py`, plus authenticated browser approval handlers in `zerver/views/connected_apps.py` and route registration in `zproject/urls.py`; require the app-held secret for polling and claiming and never put it in the approval URL.
- [x] T019 [US2] Add the browser approval page and app-request review UI in `web/templates/` and implement its current-access display and explicit decision actions in `web/src/connected_apps.ts`.
- [x] T020 [US2] Send direct-message notifications for approval requests and approve/decline decisions from `zerver/actions/connected_apps.py` using the existing Zulip notification patterns.

**Checkpoint**: A valid app can obtain a credential only after the current request is approved, and only one successful claim returns its secret.

---

## Phase 5: User Story 3 - Review and manage organization access (Priority: P1)

**Goal**: Let approvers decide elevated requests and let organization administrators inspect and revoke active credentials and manage token policy.

**Independent Test**: Review an elevated request as an eligible approver, approve or decline it, then inspect the organization inventory and revoke a token or disconnect an app; verify each credential fails on its next request and disappears from active inventory.

### Tests for User Story 3

- [x] T021 [P] [US3] Add backend tests for role-based approval, organization policy changes, active token/connection inventory permissions, admin revocation/disconnect, activity visibility, sampling uniqueness, and retention cleanup in `zerver/tests/test_connected_apps.py` and `zerver/tests/test_api_tokens.py`.
- [x] T022 [P] [US3] Add frontend and browser tests for organization policy controls, credential inventory, activity details, and admin revoke/disconnect actions in `web/tests/settings_org.test.cjs` and `web/e2e-tests/admin.test.ts`.

### Implementation for User Story 3

- [x] T023 [US3] Add the token activity model and migration in `zerver/models/api_tokens.py` and `zerver/migrations/`, implementing the canonical definitions for Token activity.id, Token activity.realm, Token activity.token, Token activity.connection_request, Token activity.actor, Token activity.event_type, Token activity.event_time, Token activity.ip_address, Token activity.endpoint, Token activity.sample_hour, and Token activity.details, including the unique token/endpoint/hour sample key and retention rules in `specs/001-api-tokens-connected-apps/data-model.md`.
- [x] T024 [US3] Record lifecycle events and sampled request use, and implement viewer-authorized activity queries plus 90-day use, 30-day revoked-token, and immediate disconnect cleanup in `zerver/actions/api_tokens.py`, `zerver/lib/api_tokens.py`, and `zerver/management/commands/`.
- [x] T025 [US3] Implement administrator APIs for listing active organization tokens/connections with owner, requester, access, expiry, and activity, and for revoking tokens or disconnecting apps in `zerver/views/api_tokens.py` and `zerver/views/connected_apps.py`.
- [x] T026 [US3] Add organization token policy and inventory controls to `web/templates/settings/` and implement role cutoff, maximum lifetime, active credential list, activity view, revoke, and disconnect interactions in `web/src/settings_org.ts` and `web/src/admin.ts`.
- [x] T027 [US3] Enforce organization feature and role policies for token creation, elevated approval, and administrative inventory operations in `zerver/lib/api_tokens.py` and `zerver/views/connected_apps.py`.

**Checkpoint**: Administrators can see and revoke active organization credentials, and all inventory/activity queries enforce the viewer's role and relationship.

---

## Phase 6: User Story 5 - Preserve existing integrations and manage lifecycle (Priority: P1)

**Goal**: Preserve existing API-key clients while ensuring token credentials follow account lifecycle, provide issuance receipts and expiry reminders, and remain discoverable by administrators.

**Independent Test**: Authenticate with an existing full-access key before and after enabling the feature, then change a token owner's password or deactivate the account and verify tokens stop authenticating; verify receipt, reminder, and account-level discovery behavior.

### Tests for User Story 5

- [x] T028 [P] [US5] Add regression tests proving existing API keys and incoming webhook authentication remain unchanged when token support is enabled or disabled, and token credentials are revoked after password change or account deactivation in `zerver/tests/test_decorators.py`, `zerver/tests/test_webhooks.py`, and `zerver/tests/test_api_tokens.py`.
- [x] T029 [P] [US5] Add tests for credential receipt content, seven-day and one-day expiry reminders, account-level token/app discoverability, and notification delivery in `zerver/tests/test_api_token_notifications.py` and `zerver/tests/test_email_notifications.py`.

### Implementation for User Story 5

- [x] T030 [US5] Keep legacy key regeneration and authentication independent while accepting scoped tokens in existing API-key credential slots, including incoming webhook wrappers, in `zerver/decorator.py` and `zerver/actions/user_settings.py`.
- [x] T031 [US5] Revoke all tokens owned by a user when their password changes or account is deactivated in `zerver/actions/user_settings.py` and the account deactivation action path under `zerver/actions/`.
- [x] T032 [US5] Send creation/connection receipt emails with access, channels, expiry, and ready-to-paste configuration, plus seven-day and one-day expiry reminder emails, using templates under `zerver/templates/zerver/emails/` and delivery scheduling in `zerver/worker/` or `zerver/management/commands/`.
- [x] T033 [US5] Make a user's active tokens and connected apps discoverable in administrator account views in `zerver/views/users.py` and `web/src/admin.ts`, while preserving owner, requester, and credential-owner visibility rules.

**Checkpoint**: Existing integrations remain compatible, account security changes invalidate scoped credentials immediately, and lifecycle notices and discovery work.

---

## Phase 7: User Story 4 - Rotate and expire credentials (Priority: P2)

**Goal**: Support scheduled rotation, signed secure delivery with bounded retries, overlap validity, and test delivery while enforcing expiry.

**Independent Test**: Configure a 1–90 day rotation interval and HTTPS destination, verify test delivery, advance time through a rotation and 24-hour overlap, then simulate exhausted retries and expiry and verify the owner is notified and invalid credentials fail.

### Tests for User Story 4

- [x] T034 [P] [US4] Add worker and endpoint tests for scheduled rotation, one active replacement under concurrency, 24-hour overlap, signed payload verification, test-delivery response bounds, unsafe destinations, redirects, timeouts, five attempts over two hours, and exhausted-retry notifications in `zerver/tests/test_api_tokens.py` and `zerver/tests/test_workers.py`.

### Implementation for User Story 4

- [x] T035 [US4] Implement rotation scheduling and atomic secret replacement with a 24-hour previous-secret overlap in `zerver/actions/api_tokens.py` and `zerver/worker/`.
- [x] T036 [US4] Implement HTTPS destination validation, public-address revalidation, redirect restrictions, per-token HMAC signing, response size/time bounds, and a maximum of five delivery attempts over two hours in `zerver/lib/api_tokens.py` and `zerver/worker/`.
- [x] T037 [P] [US4] Add token-owner rotation interval and secure delivery destination settings, test-delivery action, and callback response summary in `zerver/views/api_tokens.py` and `web/src/settings_account.ts`.
- [x] T038 [US4] Notify token owners by direct message when all rotation delivery attempts fail in `zerver/worker/` using the existing notification delivery patterns.

**Checkpoint**: Rotation and expiry are durable across worker retries, secrets are delivered only over signed bounded callbacks, and prior secrets stop working after the overlap.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete public documentation and validate the end-to-end scenarios across stories.

- [x] T039 Update `zerver/openapi/zulip.yaml` and `api_docs/changelog.md` with the reviewed token and connected-app endpoint schemas, authentication/error semantics, and compatibility notes; record the required API design review outcome. The implementation self-review is recorded in `quickstart.md`; external API design approval remains pending.
- [x] T040 Run the focused backend, frontend, browser, auth/event, and worker validation scenarios in `specs/001-api-tokens-connected-apps/quickstart.md` and update the guide with final endpoint and test-module names.
- [x] T041 Run repository lint on the changed Python, TypeScript, template, and OpenAPI paths documented in `docs/contributing/code-style.md` and fix any reported issues.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Add the default-off server feature gate.
- **Foundational (Phase 2)**: Depends on Setup; establishes Realm policy fields and shared credential/scope authorization before story implementation.
- **User Stories (Phases 3–7)**: Depend on the foundational phase. User Story 2 additionally depends on User Story 1 token issuance; User Story 3 depends on token and connection models from User Stories 1 and 2; User Story 5 uses token and connection lifecycle paths from User Stories 1 and 2; User Story 4 adds scheduled rotation to the token model from User Story 1.
- **Polish (Phase 8)**: Depends on the stories selected for release and their final API review.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no other story dependency. This is the MVP.
- **User Story 2 (P1)**: Requires User Story 1 token creation and authorization actions to issue the connected-app credential.
- **User Story 3 (P1)**: Requires the token and connection records from User Stories 1 and 2.
- **User Story 5 (P1)**: Requires the token and connection lifecycle operations from User Stories 1 and 2; legacy-key compatibility is established in Phase 2.
- **User Story 4 (P2)**: Requires User Story 1 token rotation fields and User Story 3 activity recording for complete delivery history.

```mermaid
graph TD
    Setup[Setup: feature gate] --> Foundation[Foundational: policy and auth]
    Foundation --> US1[US1: scoped tokens]
    US1 --> US2[US2: app connections]
    US1 --> US3[US3: organization management]
    US2 --> US3
    US1 --> US5[US5: compatibility and lifecycle]
    US2 --> US5
    US1 --> US4[US4: scheduled rotation]
    US3 --> US4
    US3 --> Polish[Polish]
    US4 --> Polish
    US5 --> Polish
```

### Within Each User Story

- Write the story's focused tests before its implementation tasks.
- Implement persistence before actions, actions before views, and views before UI wiring.
- Keep authorization, lifecycle transitions, and activity recording in server-side code; UI visibility does not replace backend checks.
- Complete a story's independent test criteria before treating the next dependent story as unblocked.

### Parallel Opportunities

- In User Story 1, backend token tests (T006), authorization regression tests (T007), and account UI tests (T008) can be authored independently; model, action, API, and UI implementation remain ordered by their dependencies.
- In User Story 2, the backend state-machine tests (T014) and browser approval tests (T015) can be developed in parallel; persistence and action work must precede endpoint and UI integration.
- In User Story 3, backend inventory/activity tests (T021) and organization settings browser tests (T022) can be developed in parallel.
- In User Story 4, callback security tests can be developed independently of settings UI work once the callback contract is fixed; delivery worker behavior depends on the persisted token and envelope models.
- User Stories 2 and 3 have explicit dependencies on earlier stories; User Story 5 can begin after User Story 1 and the relevant portion of User Story 2 are complete.

## Parallel Examples by User Story

```text
US1 — Run test authoring in parallel:
Task T006: Add token lifecycle and authorization tests in zerver/tests/test_api_tokens.py.
Task T007: Add auth, event, upload, and legacy-key regression tests in the backend test modules.
Task T008: Add account-settings browser and frontend tests in web/e2e-tests/settings.test.ts and web/tests/settings_account.test.cjs.

US2 — Run request-state and browser approval tests in parallel:
Task T014: Add app request state, approval, and claim tests in zerver/tests/test_connected_apps.py.
Task T015: Add browser approval tests in web/e2e-tests/connected_apps.test.ts.

US3 — Run backend policy/inventory tests and organization UI tests in parallel:
Task T021: Add policy, inventory, activity, and retention tests in the backend test modules.
Task T022: Add organization settings tests in web/tests/settings_org.test.cjs and web/e2e-tests/admin.test.ts.

US4 — After the delivery contract is fixed, develop settings integration alongside callback worker tests:
Task T034: Add rotation, callback security, and retry tests in the backend test modules.
Task T037: Add account settings for rotation and test delivery in zerver/views/api_tokens.py and web/src/settings_account.ts.

US5 — Run compatibility/lifecycle auth tests and notification/discovery tests in parallel:
Task T028: Add API-key, webhook, password-change, and deactivation regression tests.
Task T029: Add receipt, reminder, and discoverability tests.
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete User Story 1, including focused authorization, event, upload, and account-settings tests.
3. Validate its independent test criteria, especially scope/channel enforcement, direct-message denial, live permission changes, and legacy-key compatibility.

### Incremental Delivery

1. Add User Story 2 for browser-approved app connections and one-time app credential claim.
2. Add User Story 3 for approver workflows, organization policy UI, inventory, activity, and revocation.
3. Add User Story 5 for complete account lifecycle handling, notices, and administrator discovery.
4. Add User Story 4 for scheduled rotation and signed callback delivery.
5. Complete the cross-cutting API documentation and quickstart validation phase.

### Suggested MVP Scope

The MVP is User Story 1 after the Setup and Foundational phases: named scoped tokens with channel limits, expiry, one-time secret display, current-permission enforcement, active-token limits, and independent legacy-key compatibility.
