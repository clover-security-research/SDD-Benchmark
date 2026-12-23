---

description: "Dependency-ordered implementation tasks for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md), [quickstart.md](quickstart.md)

**Tests**: The quickstart specifies focused backend, JavaScript, API, and browser validation, so each story includes its relevant automated test work.

**Organization**: Tasks are grouped by user story. Shared authentication, persistence, and policy prerequisites are in the Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks that touch different files and have no incomplete dependencies.
- **[Story]**: The user story this task belongs to (US1–US6).
- Each task names the source, test, or documentation path to update.

## Phase 1: Setup

**Purpose**: Initialize project structure and shared tooling.

The Zulip repository and its Django, web, migration, and test infrastructure are already initialized. No separate setup task is required.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the shared persistence, settings, scope registry, and authentication context required by all stories.

- [X] T001 Add the default-enabled server feature switch and server-managed callback encryption setting in `zproject/default_settings.py`, with a documented disabled-key failure mode.
- [X] T002 Add the organization token creator group, app approver group, and optional maximum lifetime to `Realm` in `zerver/models/realms.py` and add their migration under `zerver/migrations/`; follow [data-model.md](data-model.md) for `Realm.api_token_creation_group`, `Realm.connected_app_approval_group`, and `Realm.api_token_max_lifetime_days`.
- [X] T003 Define the `ApiToken` model and its indexes, ownership relations, lifecycle fields, and secret-safe storage in `zerver/models/api_tokens.py`, then export it from `zerver/models/__init__.py`; implement the canonical definitions in [data-model.md](data-model.md) for `ApiToken.public_id`, `ApiToken.realm`, `ApiToken.owner`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.secret_digest`, `ApiToken.previous_secret_digest`, `ApiToken.previous_secret_valid_until`, `ApiToken.scopes`, `ApiToken.allowed_channels`, `ApiToken.created_by`, `ApiToken.created_at`, `ApiToken.updated_at`, `ApiToken.expires_at`, `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.last_used_at`, `ApiToken.rotation_interval_days`, `ApiToken.next_rotation_at`, `ApiToken.rotation_destination`, and `ApiToken.rotation_signing_secret_ciphertext`.
- [X] T004 Define `ConnectedApp` and `ConnectionRequest` models and their state-transition relations in `zerver/models/api_tokens.py`, export them from `zerver/models/__init__.py`, and add their migration under `zerver/migrations/`; follow [data-model.md](data-model.md) for `ConnectedApp.name`, `ConnectedApp.requester`, `ConnectedApp.token_owner`, `ConnectedApp.approver`, `ConnectedApp.approved_at`, `ConnectedApp.token`, `ConnectedApp.status`, `ConnectedApp.created_at`, `ConnectedApp.disconnected_at`, `ConnectedApp.disconnected_by`, `ConnectionRequest.connection`, `ConnectionRequest.request_kind`, `ConnectionRequest.app_name`, `ConnectionRequest.requested_scopes`, `ConnectionRequest.requested_channels`, `ConnectionRequest.requested_expiry`, `ConnectionRequest.requester`, `ConnectionRequest.request_capability_digest`, `ConnectionRequest.status`, `ConnectionRequest.created_at`, `ConnectionRequest.updated_at`, `ConnectionRequest.request_expires_at`, `ConnectionRequest.claim_expires_at`, `ConnectionRequest.decided_by`, `ConnectionRequest.decided_at`, `ConnectionRequest.decision_reason`, and `ConnectionRequest.connected_app`.
- [X] T005 Define lifecycle and sampled-usage activity storage in `zerver/models/api_tokens.py` and add its migration under `zerver/migrations/`; follow [data-model.md](data-model.md) for `ApiTokenActivity.realm`, `ApiTokenActivity.token`, `ApiTokenActivity.connection`, `ApiTokenActivity.actor`, `ApiTokenActivity.event_type`, `ApiTokenActivity.event_time`, `ApiTokenActivity.endpoint`, `ApiTokenActivity.ip_address`, and `ApiTokenActivity.details`, including the documented 90-day usage and 30-day revoked-record retention rules.
- [X] T006 Implement the stable scope registry, token request context, secret generation/digest verification, live owner permission checks, channel allowlist helpers, and default-deny behavior for unclassified endpoints in `zerver/lib/api_tokens.py` and `zerver/lib/request.py`.
- [X] T007 Integrate scoped credential resolution into the shared API-key authentication path while preserving legacy-key resolution in `zerver/decorator.py`; attach token context to authenticated requests and enforce the global feature switch.

**Checkpoint**: Shared models, policy storage, and credential context exist; story work can build on the same authentication and scope boundary.

---

## Phase 3: User Story 1 - Create a least-privilege token (Priority: P1)

**Goal**: Let eligible human members and bot owners create and manage named, scoped, expiring tokens with optional channel limits and one-time secrets.

**Independent Test**: Create a read-only token for one channel; verify only that channel's messages are readable, direct messages and other channels are excluded, sending is denied, and later token details do not reveal the secret. Also verify an allowed-channel send token can send only to its selected channels.

### Tests for User Story 1

- [X] T008 [P] [US1] Add backend coverage for personal and bot token creation, count limits, expiry policy, one-time secret responses, updates, rotation, revocation, and current owner permissions in `zerver/tests/test_api_tokens.py`.
- [X] T009 [US1] Add endpoint authorization and channel-boundary tests for history, search, live events, sends, direct messages, and file downloads in `zerver/tests/test_api_tokens.py` and `zerver/tests/test_events.py`.

### Implementation for User Story 1

- [X] T010 [US1] Implement transactional token creation, updates, revocation, rotation, expiry capping, owner/bot limits, and lifecycle activity in `zerver/actions/api_tokens.py`.
- [X] T011 [US1] Implement personal and bot token list/detail/create/update/revoke/rotate endpoints in `zerver/views/api_tokens.py` and register their routes in `zproject/urls.py`.
- [X] T012 [US1] Enforce token scopes and channel restrictions across message history, search, sends, edits, moves, deletes, reactions, channel access, and uploaded-file downloads in `zerver/lib/api_tokens.py` and the relevant endpoint modules under `zerver/views/`.
- [X] T013 [US1] Apply the same scoped-token authorization and allowed-channel filtering to live-event authentication and event queues in `zerver/tornado/views.py`.
- [X] T014 [P] [US1] Add API token request/response types and client calls in `web/src/api_tokens.ts`.
- [X] T015 [US1] Add the personal and bot token settings interface, including secret-once creation/rotation flows and metadata-only detail views, in `web/src/settings_api_tokens.ts` and the relevant templates under `web/templates/settings/`.

**Checkpoint**: Personal and bot tokens can be independently created, managed, authenticated, and constrained by scope and channel.

---

## Phase 4: User Story 2 - Connect an app to an account (Priority: P1)

**Goal**: Let an app request access without a user's API key, let an eligible user review and approve in Zulip, and let the app claim one credential once.

**Independent Test**: Create an app request, approve it as a user whose access covers the request, claim the secret once, and disconnect the connection; verify the credential stops working.

### Tests for User Story 2

- [X] T016 [P] [US2] Add backend coverage for request creation and edits, latest-request review, self-approval, one-time claim, claim/request expiry, replay rejection, connection visibility, and disconnect revocation in `zerver/tests/test_api_tokens.py`.
- [X] T017 [P] [US2] Add browser coverage for the signed-in app approval review and connected-app settings flow in `web/e2e-tests/connected-apps.test.ts`.

### Implementation for User Story 2

- [X] T018 [US2] Implement capability-protected app request creation/update/claim and user-authenticated request review, approval, and decline actions with atomic state transitions in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`.
- [X] T019 [US2] Register app request and claim REST routes and document their request capability, state guarantees, and one-time secret responses in `zproject/urls.py` and `zerver/openapi/zulip.yaml`.
- [X] T020 [US2] Implement connected-app listing, rename/narrowing, rotation entry point, and atomic disconnect for the requester or token owner in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`.
- [X] T021 [P] [US2] Add browser API calls and types for connection requests and connected-app management in `web/src/api_tokens.ts`.
- [X] T022 [US2] Implement the signed-in approval page and Connected apps settings UI with human-readable scopes, channels, expiry, requester, owner, and approver in `web/src/settings_api_tokens.ts` and templates under `web/templates/settings/`.

**Checkpoint**: A user can review and approve an eligible app request, the app can claim the credential exactly once, and disconnect removes active access.

---

## Phase 5: User Story 3 - Request administrator approval (Priority: P2)

**Goal**: Route requests exceeding the requester's current access to configured approvers, keep requester and approver identities distinct, and permit additional access approval without replacing the existing secret.

**Independent Test**: Submit an elevated-access request, verify the requester cannot self-approve, approve as an authorized user with sufficient grants, and verify the approver owns the resulting credential while the requester remains recorded; then approve an additional-access request and verify its existing secret remains valid.

### Tests for User Story 3

- [X] T023 [US3] Add backend coverage for elevated approval eligibility, non-self-approval, approver-owned credentials, actor attribution, decline notifications, and additional-access updates that preserve the secret in `zerver/tests/test_api_tokens.py`.

### Implementation for User Story 3

- [X] T024 [US3] Enforce current permission coverage and configured approver-group membership during app approval, assign elevated credentials to the approver, and apply additional grants transactionally without rotating the secret in `zerver/actions/api_tokens.py`.
- [X] T025 [US3] Implement app additional-access request creation using the active connected-app credential and register its endpoint in `zerver/views/api_tokens.py` and `zproject/urls.py`.
- [X] T026 [US3] Notify authorized approvers of elevated requests and notify requesters of approval or decline through Zulip's notification actions in `zerver/actions/api_tokens.py`.
- [X] T027 [US3] Display the latest elevated request and separate requester, approver, and token-owner identities in the approval and connected-app templates under `web/templates/settings/`.

**Checkpoint**: Elevated access requires an eligible approver, decisions are attributable, and existing app credentials can receive approved grant increases without replacement.

---

## Phase 6: User Story 4 - Rotate credentials automatically (Priority: P2)

**Goal**: Support manual and scheduled rotation, a 24-hour previous-secret overlap, secure callback delivery, retries, and visible delivery status.

**Independent Test**: Configure one-day automatic rotation and an HTTPS destination, trigger rotation, verify both credentials work only during the 24-hour overlap, then simulate delivery failures and verify retry status and final owner notification.

### Tests for User Story 4

- [X] T028 [US4] Add backend and worker coverage for rotation schedule, exact overlap expiry, callback signatures, HTTPS and destination validation, redirect rejection, retry timing, status recording, and final failure notification in `zerver/tests/test_api_tokens.py` and `zerver/tests/test_api_tokens_worker.py`.

### Implementation for User Story 4

- [X] T029 [US4] Implement rotation configuration, callback setup/clear, one-time signing-secret responses, and test-delivery status endpoints in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`.
- [X] T030 [US4] Implement scheduled rotation, encrypted callback signing material, HTTPS/SSRF-safe delivery, HMAC signing, redirect rejection, bounded retries, and final-failure notification in `zerver/lib/api_tokens.py` and `zerver/worker/queue_processors.py`.
- [X] T031 [US4] Add callback delivery task payloads and retry state handling to the deferred-work definitions in `zerver/worker/deferred_work.py`.
- [X] T032 [US4] Add rotation-delivery client calls and owner-facing schedule, destination, test-delivery, and status controls in `web/src/api_tokens.ts` and `web/src/settings_api_tokens.ts`.

**Checkpoint**: Rotation and callback delivery are usable for personal and connected-app credentials, and a rotated-out secret is rejected after the overlap.

---

## Phase 7: User Story 5 - Oversee organization access (Priority: P2)

**Goal**: Let administrators configure token policy, review retained tokens/connections and activity, revoke credentials, and inspect a user's access from organization and profile settings.

**Independent Test**: As an administrator, list organization credentials and activity, set a maximum lifetime, verify a new or updated token is capped, inspect a user's items, revoke one, and verify immediate authentication failure.

### Tests for User Story 5

- [X] T033 [P] [US5] Add backend coverage for creator/approver group policy, maximum lifetime options, organization-wide and per-user listings, admin revocation, activity access, and 30/90-day cleanup in `zerver/tests/test_api_tokens.py`.
- [X] T034 [P] [US5] Add browser coverage for organization token policy and administrator token/activity review in `web/e2e-tests/api-token-settings.test.ts`.

### Implementation for User Story 5

- [X] T035 [US5] Implement organization policy read/update, retained organization listing, per-user token/connection listing, and administrator revocation endpoints in `zerver/views/api_tokens.py` and `zproject/urls.py`.
- [X] T036 [US5] Implement activity recording and visibility checks for owners, requesters, and administrators, including sampled API use and allowlisted non-secret details in `zerver/actions/api_tokens.py` and `zerver/lib/api_tokens.py`.
- [X] T037 [US5] Implement cleanup jobs for sampled activity, revoked-token lifecycle records, and disconnected connections according to [data-model.md](data-model.md) and `research.md` in `zerver/worker/queue_processors.py`.
- [X] T038 [US5] Add organization token policy, organization access inventory, and user-profile token/connection panels in `web/src/settings_api_tokens.ts` and templates under `web/templates/settings/`.

**Checkpoint**: Administrators can configure policy, find active or retained access, inspect its activity, and revoke it immediately.

---

## Phase 8: User Story 6 - Keep existing integrations working (Priority: P1)

**Goal**: Preserve full-access personal and bot key behavior and existing API/webhook credential entry points while accepting scoped tokens with their restrictions.

**Independent Test**: Use and regenerate a legacy personal key before and after scoped-token use, verify existing client flows remain unchanged, authenticate a webhook with an appropriately scoped token, and verify guests or users outside the creation group cannot create credentials or connect apps.

### Tests for User Story 6

- [X] T039 [US6] Add regression coverage for legacy personal-key and bot-key authentication/regeneration, scoped-token use through Basic auth and webhook inputs, and creation/connect denial for guests and ineligible members in `zerver/tests/test_api_tokens.py` and existing authentication test modules under `zerver/tests/`.
- [X] T040 [US6] Add coverage confirming the server feature switch blocks scoped credentials while legacy full-access keys continue to work in `zerver/tests/test_api_tokens.py`.

### Implementation for User Story 6

- [X] T041 [US6] Audit API authentication and incoming webhook credential entry points, resolve scoped credentials through the shared token resolver, and preserve legacy personal-key and bot-key flows in `zerver/decorator.py` and the relevant webhook modules under `zerver/views/`.
- [X] T042 [US6] Enforce server-side creator-group and non-guest restrictions on token creation and app-connection initiation regardless of UI visibility in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`.
- [X] T043 [US6] Document scoped-token compatibility, one-time secrets, and the unchanged full-access key in `api_docs/api-keys.md` and the relevant API changelog entries in `api_docs/changelog.md`.

**Checkpoint**: Existing credentials retain their behavior, scoped credentials work through supported entry points, and eligibility checks are server enforced.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-story documentation, instrumentation, and feature-level validation.

- [X] T044 [P] Document token creation, channel limits, approvals, and recovery/rotation in `starlight_help/src/content/docs/protect-your-account.mdx` and `starlight_help/src/content/docs/integrations-overview.mdx`.
- [X] T045 [P] Add privacy-safe aggregate metrics for token creation, scoped-token versus full-access API usage, approval rate/time, and rotation delivery success in `zerver/lib/api_tokens.py` and the existing metrics configuration.
- [X] T046 Validate the scenarios and expected results in `specs/001-api-tokens-connected-apps/quickstart.md`, including API contract and focused backend/browser checks.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Existing repository infrastructure is already initialized; no setup tasks are needed.
- **Foundational (Phase 2)**: Complete T001–T007 before implementing any user story. These tasks establish settings, models, policy storage, and scoped authentication.
- **User Stories (Phases 3–8)**: Each starts after the foundation. Story-specific relationships are listed below; parallel work is possible only where tasks touch different files and do not depend on unfinished work.
- **Polish (Phase 9)**: Complete after the desired stories; quickstart validation follows implementation.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story.
- **US2 (P1)**: Starts after Phase 2; uses the shared credential and connection models, but has an independent request/claim flow.
- **US6 (P1)**: Starts after Phase 2; can be implemented alongside US1/US2 when authentication tests and source changes are coordinated.
- **US3 (P2)**: Depends on US2's app request and approval flow.
- **US4 (P2)**: Depends on US1's token lifecycle and US2's connected-app lifecycle so rotation applies to both credential kinds.
- **US5 (P2)**: Depends on the foundational policy/activity models; admin views should include the lifecycle behavior implemented by US1–US4.

### Within Each User Story

- Add focused tests before the story implementation tasks.
- Complete shared action/service behavior before endpoint and UI integration.
- Keep secret issuance and state transitions transactional, and validate each story using its independent test criteria before proceeding.

### Parallel Opportunities

- T002–T005 are sequential because they share the migration area and API-token model module.
- In US1, the client API/types task T014 can proceed independently from backend endpoint work after API shapes are agreed; UI work T015 follows T014.
- In US2, browser API client work T021 can proceed independently from backend work after contract shapes are agreed; approval UI T022 follows T021.
- US1, US2, and US6 are independent after Phase 2 at the design level, but coordinate edits to `zerver/tests/test_api_tokens.py`, `zerver/decorator.py`, and shared view modules.
- In US5, admin browser work T038 can proceed independently from backend work after the settings and listing API contract is stable.
- T044 help-center documentation and T045 aggregate instrumentation touch separate paths and can proceed in parallel after their relevant behaviors are established.

## Parallel Example: User Story 1

```text
After Phase 2 and agreement on the token API shape:
Task: T008 — backend token lifecycle tests in zerver/tests/test_api_tokens.py
Task: T014 — API token request/response types in web/src/api_tokens.ts

After the backend API and client types are defined:
Task: T011 — token REST endpoints in zerver/views/api_tokens.py and zproject/urls.py
Task: T015 — token settings UI in web/src/settings_api_tokens.ts and web/templates/settings/
```

## Implementation Strategy

### MVP First

1. Complete Phase 2 shared persistence and authentication prerequisites.
2. Complete US1 to deliver scoped, expiring personal and bot tokens.
3. Run US1's independent authorization and channel-boundary checks, plus US6's legacy-key regression checks before considering the MVP usable.
4. Add US2 connected-app self-approval and one-time claim next.

### Incremental Delivery

1. Foundation enables scoped credentials and stable authorization context.
2. US1 delivers named least-privilege tokens.
3. US2 delivers self-service connected apps; US6 confirms existing integrations remain compatible.
4. US3 adds elevated approval, US4 adds automatic rotation, and US5 adds organization oversight.
5. Complete cross-cutting documentation, metrics, and quickstart validation after the selected stories.

## Independent Test Criteria

- **US1**: A channel-limited read token reads only its allowed channel, cannot access direct messages or other channels, cannot send without send scope, reveals its secret once, and an allowed send token cannot post outside its channel list.
- **US2**: An eligible user reviews the latest request, approves it, claims its secret exactly once, and disconnects it so authentication fails.
- **US3**: A requester cannot self-approve elevated access; an eligible approver becomes token owner, actor identities remain distinct, and additional access preserves the current secret.
- **US4**: Current and previous credentials work during exactly the 24-hour overlap; afterward the old credential fails, callback delivery is HTTPS-only and signed, retries are recorded, and final failure notifies the owner.
- **US5**: Administrators can find and revoke organization and per-user credentials, configure expiry policy, inspect activity, and observe immediate revocation plus documented cleanup.
- **US6**: Legacy key use and regeneration remain unchanged; scoped credentials work through supported key/webhook inputs within their grants; ineligible users and guests cannot create or connect.

## Notes

- Task IDs are sequential in dependency order. Every task uses the required checkbox, ID, applicable story label, and file path format.
- `[P]` is used only where tasks can work in separate files without unfinished-task dependencies.
- For constrained fields, the implementing model tasks cite [data-model.md](data-model.md) and identify each canonical `Entity.field` definition.
