---
description: "Implementation tasks for API Tokens & Connected Apps"
---

# Tasks for API Tokens & Connected Apps

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [validation guide](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. A [P] task can run alongside the indicated work once its prerequisites are complete. Paths are repository-relative. New file names are proposed implementation locations. Field references to [data-model.md](data-model.md) use the entity names in its table.

## Phase 1 — Setup

- [ ] T001 Provision the existing checkout with `tools/provision` and establish the baseline for legacy authentication, message fetch, event queues, and upload access using `tools/test-backend` and the fixtures in `specs/001-api-tokens-apps/quickstart.md`.

## Phase 2 — Foundation

- [ ] T002 Add realm policy storage and the default-enabled deployment switch in `zerver/models/realms.py`, `zproject/default_settings.py`, and `zproject/prod_settings.pyi`. Implement the canonical fields in data-model.md: `Realm token policy.realm`, `Realm token policy.creation group`, `Realm token policy.approver group`, `Realm token policy.maximum lifetime`, and `Realm token policy.global feature switch`.
- [ ] T003 Define shared token, generation, and Activity models in `zerver/models/api_tokens.py` and export them from `zerver/models/__init__.py`. Implement data-model.md fields `Scoped token.ID`, `Scoped token.realm`, `Scoped token.token user`, `Scoped token.creator`, `Scoped token.name`, `Scoped token.scopes`, `Scoped token.channel-limit flag`, `Scoped token.channel relation`, `Scoped token.expiry`, `Scoped token.grant revision`, `Scoped token.status`, `Scoped token.revocation time`, `Scoped token.rotation interval`, `Scoped token.next due time`, `Scoped token.last use`, `Credential generation.token`, `Credential generation.selector`, `Credential generation.secret digest`, `Credential generation.suffix`, `Credential generation.issued time`, `Credential generation.retirement cutoff`, and `Credential generation.current/previous designation`. Implement data-model.md fields `Activity event.realm`, `Activity event.token`, `Activity event.event`, `Activity event.actor`, `Activity event.timestamp`, `Activity event.details`, `Activity event.endpoint`, `Activity event.IP`, and `Activity event.hourly bucket`, including inventory and Activity indexes. Add the pending-request relation in T023.
- [ ] T004 Generate and review the additive policy and shared model migrations with `manage.py` in `zerver/migrations/`, including existing-realm defaults, realm consistency, and generation and usage uniqueness.
- [ ] T005 Implement shared policy, capacity locking, credential generation and verification, grant revision, and atomic all-generation revocation in `zerver/lib/api_tokens.py` and `zerver/actions/api_tokens.py`. Use existing account and channel authority, keyed digest verification, and credential-free Activity serialization. Extend capacity checks with reservations in T024.
- [ ] T006 Wire shared revocation to durable password changes and account deactivation in `zerver/actions/user_settings.py`, `zerver/actions/users.py`, and `zerver/management/commands/change_password.py`. Preserve the legacy key lifecycle and ensure reactivation leaves scoped credentials revoked.
- [ ] T007 Add request-local grant context and scoped validation to `zerver/lib/request.py` and `zerver/decorator.py`. Preserve existing user and bot identity and invalid-key responses, honor switch and generation validity, deny unclassified operations by default, and keep scoped credentials out of session bootstrap and management.

## Phase 3 — US1 Give a script or bot limited access (P1, MVP)

**Goal** — Issue and manage an expiring personal or bot credential with scoped API access.

**Independent test** — Create a two-channel reporting token and export its configuration. Verify permitted history, search and live messages, denials for sends, DMs and excluded channels, and a bot send attributed to the bot in its allowed channel.

### Tests

- [ ] T008 [P] [US1] Write issuance, inventory, update and current-grant contract tests and scope/identity regressions in `zerver/tests/test_api_tokens.py`. Cover caps and concurrent issuance, guest and bot ownership checks, expiry defaults and custom date conversion, wrong realm, redaction, disabled switch and legacy authentication.
- [ ] T009 [P] [US1] Add resource regressions for channel-limited queries, mutations, metadata, uploads and queues in `zerver/tests/test_message_fetch.py`, `zerver/tests/test_event_queue.py`, and `zerver/tests/test_upload.py`. Include null versus empty limits, last-channel removal, both ends of a move, and permission changes during long polls.

### Implementation

- [ ] T010 [US1] Implement token issuance and authorized direct edits in `zerver/actions/api_tokens.py` and session-authenticated inventory, create and update routes plus scoped grant discovery in `zerver/views/api_tokens.py` and `zproject/urls.py`. Validate current eligibility and expiry, allow direct narrowing, resolve effective channel IDs, and return one-time secrets with no-store headers.
- [ ] T011 [P] [US1] Wire realm settings permissions and propagation in `zerver/views/realm.py`, `zerver/lib/events.py`, and `web/src/settings_org.ts` for administrator creation and lifetime changes and owner-only approver group changes. Apply lifetime changes prospectively.
- [ ] T012 [P] [US1] Classify existing API and incoming integration operations against the scope catalog in `zerver/lib/api_token_scopes.py` and `zerver/decorator.py`, including per-operation gates for mixed endpoints, incoming webhook sends, and default denial.
- [ ] T013 [US1] Apply scoped predicates before pagination, aggregation and serialization in `zerver/views/message_fetch.py`, `zerver/lib/message.py`, `zerver/lib/narrow.py`, and `zerver/views/streams.py`. Gate specific reads, matching queries, channel subscriptions, topics, subscribers and other channel-linked metadata by current access.
- [ ] T014 [P] [US1] Apply current grant checks to sends, edits, moves, deletes and reactions in `zerver/views/message_send.py`, `zerver/views/message_edit.py`, `zerver/views/reactions.py`, and `zerver/actions/message_send.py`, including checks at the shared webhook send path and on both channels of a move.
- [ ] T015 [P] [US1] Enforce grant and current attachment visibility across uploads, metadata, and immediate and delayed download paths in `zerver/views/upload.py` and `zerver/lib/upload/base.py`. Account for files linked to multiple messages and storage backends.
- [ ] T016 [US1] Bind queues to token and generation and filter registration snapshots, buffered events, and long-poll release using live grant checks in `zerver/views/events_register.py`, `zerver/lib/events.py`, and `zerver/tornado/event_queue.py`. Carry resource attribution through deletion or move events, and require re-registration when the credential generation changes.
- [ ] T017 [US1] Build personal API tokens & apps and managed-bot token creation in `web/src/settings_api_tokens.ts`, `web/src/settings_sections.ts`, `web/src/settings_bots.ts`, and `web/templates/settings/api_tokens.hbs`. Show the resolved expiration before submission, expose copy and usable zuliprc only at creation, and show suffixes on subsequent reads.
- [ ] T018 [P] [US1] Send a post-commit credential-free issuance receipt from `zerver/lib/api_token_notifications.py` using `templates/zerver/emails/api_token_created.html` and `templates/zerver/emails/api_token_created.txt`. Reuse the receipt for approval in T027.
- [ ] T019 [US1] Run the issuance and restricted-access scenarios in `specs/001-api-tokens-apps/quickstart.md` against `zerver/tests/test_api_tokens.py` and the personal/bot surfaces, including attribution and existing-client compatibility.

## Phase 4 — US2 Connect an app and review new access (P1)

**Goal** — Support versioned self-service and delegated review, one-time app claims, and consented expansion.

**Independent test** — Propose and claim one self-approved and one delegated connection, verify the issuing identities and notices, and expand a seeded connection while keeping its credential and identity.

### Tests

- [ ] T020 [P] [US2] Write proposal, edit, browser decision and claim contract tests in `zerver/tests/test_connection_requests.py` for rate limits, CSRF and actor permissions, generic wrong-realm and invalid-proof errors, stale reviews and grant revisions, reservations, concurrent claims, expiry, decline, consent and expansion.
- [ ] T021 [P] [US2] Add review and Requests UI scenarios in `web/e2e-tests/settings.test.ts` covering current terms, self-approval, approval escalation, stale terms, decline and approver attribution.

### Implementation

- [ ] T022 [US2] Model connections and proposals in `zerver/models/connection_requests.py` and register them in `zerver/models/__init__.py`. Implement data-model.md fields `Connected app.token`, `Connected app.realm`, `Connected app.app name`, `Connected app.requester`, `Connected app.approver`, `Connected app.app-control digest`, `Connection request.opaque ID`, `Connection request.realm`, `Connection request.app display name`, `Connection request.claim digest`, `Connection request.scopes`, `Connection request.channel restriction`, `Connection request.proposed expiry`, `Connection request.optional destination`, `Connection request.version`, `Connection request.requester`, `Connection request.reviewer`, `Connection request.exact approved version`, `Connection request.terms`, `Connection request.deadline`, `Connection request.state`, `Connection request.optional target connection`, and `Connection request.base grant revision`.
- [ ] T023 [US2] Add the proposal relation to `zerver/models/api_tokens.py` implementing data-model.md `Activity event.pending request`. Generate and review the additive connection and proposal migration with `manage.py` in `zerver/migrations/`.
- [ ] T024 [US2] Implement transactional proposal, decision and claim transitions in `zerver/actions/connection_requests.py` and extend shared capacity locking in `zerver/actions/api_tokens.py`. Reserve initial approvals, recheck policy at claim, create one grant atomically, and require app control, exact terms, current authority and token-user consent for expansion. Apply approved expansion in place and return credential-free confirmation.
- [ ] T025 [US2] Expose app proposal, edit and claim handlers plus session review, request listing and decisions in `zerver/views/connection_requests.py` and `zproject/urls.py`. Separate API proof from the review link and apply abuse limits using `zerver/lib/rate_limiter.py`.
- [ ] T026 [P] [US2] Build sign-in and review in `templates/zerver/connect_app.html` and `web/src/connect_app.ts`, plus the Requests and connected-app surfaces in `web/src/settings_connection_requests.ts` and `web/templates/settings/connection_requests.hbs`. Show plain-language current terms and exact consent, surface stale review conflicts, and expose both requester and approver attribution.
- [ ] T027 [US2] Record request, approval, claim and grant-change Activity in `zerver/actions/connection_requests.py`. Send committed Notification Bot review links to every approver on submission and outcomes to the requester on approval or decline. Send the token user the approval receipt via `zerver/lib/api_token_notifications.py`.
- [ ] T028 [US2] Integrate both parties' connection inventory and requester rename permissions in `zerver/views/api_tokens.py` and `web/src/settings_api_tokens.ts`. Verify self-service, delegated and expansion paths using `specs/001-api-tokens-apps/quickstart.md`.

## Phase 5 — US3 Rotate without interrupting service (P2)

**Goal** — Support immediate manual rotation and signed scheduled replacement delivery with overlap, retries and safe test delivery.

**Independent test** — Schedule daily rotation for a seeded token, verify a signed test and live delivery, and check both generations through the overlap cutoff and a separate final-failure retry sequence.

### Tests

- [ ] T029 [P] [US3] Write rotate, test-delivery and receiver contract tests in `zerver/tests/test_api_token_rotation.py`. Cover signing, egress and redirect controls, consent, protected previews, immediate retirement, overlap cutoff, stable retry payloads, final notification and fencing on disablement, revocation, expiry or destination changes.

### Implementation

- [ ] T030 [US3] Model rotation state in `zerver/models/api_token_rotation.py` and `zerver/models/__init__.py`. Implement data-model.md fields `Rotation destination.token`, `Rotation destination.authorized URL`, `Rotation destination.consent actor`, `Rotation destination.revision`, `Rotation destination.interval`, `Rotation destination.encrypted signing key`, `Rotation delivery.stable delivery ID`, `Rotation delivery.token`, `Rotation delivery.destination revision`, `Rotation delivery.optional generation`, `Rotation delivery.test/live kind`, `Rotation delivery.status`, `Rotation delivery.next attempt`, `Rotation delivery.lease`, `Rotation delivery.timestamps`, `Rotation delivery.encrypted live retry payload`, `Rotation delivery.outcome`, `Rotation delivery.status code`, and `Rotation delivery.test previews`. Generate and review additive indexed migrations with `manage.py` in `zerver/migrations/`.
- [ ] T031 [P] [US3] Implement shared test/live HTTPS egress and signed receiver protocol in `zerver/lib/api_token_delivery.py` using `zerver/lib/outgoing_http.py`. Enforce connection-time destination authorization, TLS verification, beta redirect rejection and explicit realm-isolated private destination policy. Return bounded, redacted editor-only test previews.
- [ ] T032 [US3] Implement manual replacement, destination activation and automatic generation transitions in `zerver/actions/api_token_rotation.py`. Authorize token users, current bot owners and connection requesters as specified, require token-user destination consent for app-proposed and delegated destination changes, rotate atomically without changing expiry, and fence work on replacement, clearing or revocation.
- [ ] T033 [US3] Schedule and execute due work via `zerver/management/commands/deliver_api_token_rotations.py`, `zerver/worker/queue_processors.py`, and `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`. Follow the supervised scheduler pattern in `zerver/management/commands/deliver_scheduled_messages.py`, use leases and revision checks, keep retry credentials stable, record Activity and send one final failure notice after the five retries.
- [ ] T034 [US3] Add rotation settings, one-time signing key and replacement responses, and test-delivery endpoints in `zerver/views/api_tokens.py` and `zproject/urls.py`. Activate app-proposed destinations only after recorded consent and authorized configuration through the review and claim flow in `zerver/actions/connection_requests.py`.
- [ ] T035 [P] [US3] Add rotation scheduling, activation, manual replacement and test-delivery controls in `web/src/settings_api_token_rotation.ts` and `web/templates/settings/api_token_rotation.hbs` against the documented settings contract.
- [ ] T036 [US3] Integrate the rotation controls into `web/src/settings_api_tokens.ts` and run controlled-clock delivery scenarios in `specs/001-api-tokens-apps/quickstart.md`, including the ten-minute first-attempt target and continued authentication during overlap.

## Phase 6 — US4 Review and revoke access (P2)

**Goal** — Give authorized managers inventory and Activity, and immediately close access on disconnect or revocation.

**Independent test** — Inspect seeded personal, bot and connected credentials in organization settings and a user profile. Disconnect or revoke them, validate both generations and existing queues on next use, then verify password change, deactivation and retention.

### Tests

- [ ] T037 [P] [US4] Write inventory, revoke and Activity contract and lifecycle tests in `zerver/tests/test_api_token_activity.py`. Cover actor permissions, profile visibility, both generations, live queue invalidation, password forms and command, deactivation/reactivation, disconnect purge, retention, reminders, sampling, attribution and 1,800 monthly rotations.
- [ ] T038 [P] [US4] Add organization and profile inventory, Activity pagination and requester disconnect scenarios in `web/e2e-tests/api_token_inventory.test.ts`.

### Implementation

- [ ] T039 [US4] Expose authorized realm/user inventory, paginated Activity and revoke/disconnect in `zerver/views/api_tokens.py` and `zproject/urls.py`. Implement atomic disconnect purge and list removal, token-user and bot-owner management, administrator revocation, and retention-aware Activity access in `zerver/actions/api_tokens.py`.
- [ ] T040 [P] [US4] After T039, implement throttled last use, hourly endpoint/IP sampling and bounded credential-free telemetry in `zerver/lib/api_token_telemetry.py`. Wire issuance and authentication, request approval, and rotation outcome metrics into `zerver/actions/api_tokens.py`, `zerver/decorator.py`, `zerver/actions/connection_requests.py`, and `zerver/lib/api_token_delivery.py`.
- [ ] T041 [P] [US4] Model reminders in `zerver/models/api_token_reminders.py` and `zerver/models/__init__.py`. Implement data-model.md fields `Expiry reminder.token`, `Expiry reminder.expiry revision`, `Expiry reminder.recipient`, `Expiry reminder.threshold`, and `Expiry reminder.sent state`. Generate and review the additive migration with `manage.py` in `zerver/migrations/`.
- [ ] T042 [US4] Implement scheduled reminder delivery and bounded cleanup in `zerver/management/commands/maintain_api_tokens.py` and `zerver/lib/api_token_notifications.py`. Recheck expiry revision and recipients, preserve weekly digests, prune revoked Activity and usage on their respective schedules, and clear terminal proposal secrets and rotation work.
- [ ] T043 [US4] Build organization inventory, profile access, Activity and disconnect/revoke controls in `web/src/settings_api_tokens.ts`, `web/src/settings_sections.ts`, `web/src/user_profile.ts`, and `web/templates/settings/api_token_activity.hbs`. Show account and actor attribution with credential-free details.
- [ ] T044 [US4] Run inventory, revocation, reminder and retention scenarios in `specs/001-api-tokens-apps/quickstart.md` and verify routine organization audit attribution and separate token Activity.

## Phase 7 — Polish and cross-cutting verification

- [ ] T045 [P] Publish additive interfaces, scope behavior, events, errors and rotation receiver documentation in `zerver/openapi/zulip.yaml`, `api_docs/api-tokens.md`, and `api_docs/unmerged.d/api-tokens.md`, using Zulip feature levels and matching changelog entries per API change.
- [ ] T046 [P] Document issuance, zuliprc, connected apps, safe rotation and inventory in `starlight_help/src/content/docs/api-tokens-and-connected-apps.md` and update `api_docs/api-keys.md`. At GA apply the Full access key label and recommendation in `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs`.
- [ ] T047 [P] Coordinate channel-discovery and queue-binding updates with the external Python and JavaScript clients using `api_docs/client-libraries.md` and record smoke-test outcomes in `specs/001-api-tokens-apps/quickstart.md`. Follow the design-partner, dogfood, beta and GA targets in `specs/001-api-tokens-apps/spec.md`.
- [ ] T048 Run targeted `tools/lint`, affected `tools/test-backend` suites, `tools/test-js-with-node`, OpenAPI validation and the full browser and release acceptance matrix in `specs/001-api-tokens-apps/quickstart.md`. Include feature-switch behavior, legacy key regeneration, mobile, terminal, bot and webhook compatibility, accessibility and layout checks, timed usability and rotation throughput.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 → US3 → US4 → Polish`

- US1 is the first deployable slice. Complete endpoint and queue authorization before exposing issuance.
- US2 reuses US1 issuance, grant discovery and inventory. Review and claim can be verified using app proposals independently of personal token creation in the UI.
- US3 can develop basic rotation against a seeded standalone token once US1 is complete. App destination activation in T034 depends on US2 review and consent.
- US4 inventory and revocation use the shared lifecycle and US1 management routes. Full connection purge and delivery fencing verification uses US2 and US3. Password and deactivation revocation already protect the MVP.
- In each story, write contract and regression tests first and confirm their expected failures before implementing. Land each increment with the corresponding API documentation and changelog before exposure, and use the final phase for consolidated release verification.

### Parallel examples

| Story | Work that can overlap |
| --- | --- |
| US1 | T008 and T009 test different surfaces. After operation classification, T014 and T015 can overlap. T011 finishes before T016 changes event state. |
| US2 | T020 backend contract coverage and T021 browser coverage can overlap. T026 review templates and modules can proceed against the contract while T024–T025 implement server behavior. |
| US3 | T031 transport can proceed alongside T030 storage. T035 settings controls can proceed against the contract alongside T032–T034. |
| US4 | T037 backend tests and T038 browser tests can overlap. After T039, T040 telemetry and T041 reminder storage can overlap, with scheduled reminder work following T041. |

## Implementation strategy

Validate setup and the foundation, then deliver US1 as the MVP with personal and bot issuance, one-time configuration export, grant discovery, and scoped requests and live events. Add US2 self-service and delegated connections, US3 rotation, and US4 administrative management in order, running each independent scenario before advancing. Use combined release validation to exercise cross-story behavior and external clients.
