---
description: "Implementation tasks for API Tokens & Connected Apps"
---

# Tasks — API Tokens & Connected Apps

**Input** — `specs/001-api-tokens-apps/`

**Prerequisites** — [Spec](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [REST contract](contracts/api.md), [browser contract](contracts/settings.md), and [quickstart](quickstart.md).

**Tests** — Use the specification's acceptance and success criteria and the quickstart matrix. Write story tests before implementation and verify that they fail for the expected reason.

**Format** — Sequential ID, optional `[P]` for work in distinct files with satisfied prerequisites, and `[USn]` for story tasks. Paths are repository-relative. Field citations use the entity and descriptive field names from the data-model table.

## Phase 1 — Setup

- [ ] T001 Verify the existing Zulip development environment using `tools/provision` and `tools/run-dev` and prepare the isolated realm, users, bot, channels, and controlled HTTPS receiver in `specs/001-api-tokens-apps/quickstart.md`.

## Phase 2 — Foundational

- [ ] T002 [P] Add default-enabled operator configuration in `zproject/default_settings.py` and document it in `zproject/prod_settings_template.py` for API ingress, settings, event queues, and workers (FR-023).
- [ ] T003 [P] Define the scope catalog and shared grant validation in new `zerver/lib/api_token_policy.py`, including current group and bot ownership, beta guest exclusion, subject channel access, and expiry defaults and edits per the spec and contracts (FR-001–003, FR-006–007).
- [ ] T004 Add realm policy settings in `zerver/models/realms.py`, `zerver/views/realm.py`, and an additive migration in `zerver/migrations/`; implement `data-model.md` fields `Realm policy.Creation group`, `Realm policy.approval group`, `Realm policy.nullable max lifetime`, and `Realm policy.realm time zone or deployment default`.
- [ ] T005 Add credential and generation models in new `zerver/models/api_tokens.py`, export them in `zerver/models/__init__.py`, and create additive migrations in `zerver/migrations/`. Implement `data-model.md` fields `API token.ID`, `API token.realm`, `API token.subject UserProfile`, `API token.name`, `API token.scope set`, `API token.channel restriction flag and channel IDs`, `API token.expiry`, `API token.created at/by`, `API token.revoked at/reason`, `API token.last use`, `API token.grant revision`, `API token.state`, `Credential generation.Token FK`, `Credential generation.indexed unique digest`, `Credential generation.suffix`, `Credential generation.generation ID`, `Credential generation.current/predecessor slot`, and `Credential generation.overlap deadline`. Deploy schema alongside existing keys without backfill.
- [ ] T006 Implement shared transactional issuance, subject quota, grant edits, generation validation, and revocation in new `zerver/actions/api_tokens.py`. Enforce `API token.subject UserProfile`, `API token.channel restriction flag and channel IDs`, and `Credential generation.indexed unique digest` per `data-model.md`, including credential generation format, one-time disclosure and consistent subject/token/request lock ordering. Use this path for later claims, rotation, and account lifecycle integration.

## Phase 3 — User Story 1 — Give a script limited access (P1)

**Goal** — Issue and use a scoped credential for a human or owned bot while preserving legacy keys.

**Independent test** — Configure a reporting client with a read-only two-channel zuliprc. Verify filtered history, search, attachments and live events, denied out-of-scope actions, bot send attribution, and unchanged legacy authentication.

- [ ] T007 [P] [US1] Write management and introspection contract tests and scoped and legacy authentication regressions in new `zerver/tests/test_api_tokens.py`, including concurrent quota allocation, immediate manual replacement, wrong subject/realm, expiry, revocation, and flag behavior.
- [ ] T008 [P] [US1] Cover initial state, mixed events, custom filters, parked polls, replay, generation invalidation, channel changes, and disabled-feature behavior in `zerver/tests/test_events.py`.
- [ ] T009 [P] [US1] Cover token forms, timezone cutoff, empty restrictions and one-time modal behavior in new `web/tests/settings_api_tokens.test.cjs`.
- [ ] T010 [US1] Implement session-only management, immediate rotation and current-token introspection from `specs/001-api-tokens-apps/contracts/api.md` in new `zerver/views/api_tokens.py` and `zproject/urls.py`. Enforce CSRF, manager checks, ownership removal, realm isolation, and no-store/redaction for secrets.
- [ ] T011 [US1] Carry scoped authentication context in `zerver/lib/request.py` and `zerver/decorator.py`, including Basic and incoming webhook authentication, invalid-key mapping, feature gating, and a default-deny method/operation allowlist in `zerver/lib/api_token_policy.py`. Apply the context to alternate callers in `zerver/views/tusd.py` and `zerver/tornado/views.py`.
- [ ] T012 [US1] Enforce scope and current channel access before lookup, filtering, counting or mutation in `zerver/lib/message.py`, `zerver/views/message_fetch.py`, `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/lib/streams.py`, and `zerver/views/reactions.py`. Include edit history, match checks, both sides of moves, restricted discovery, and bot attribution.
- [ ] T013 [US1] Enforce scoped upload ownership, destination binding and message provenance at attachment download and thumbnail fetch in `zerver/views/upload.py`, `zerver/views/tusd.py`, and `zerver/actions/message_send.py`. Prevent detached signed downloads from bypassing reevaluation.
- [ ] T014 [US1] Bind registration and persisted queues to token and credential generation in `zerver/lib/events.py`, `zerver/tornado/views.py`, and `zerver/tornado/event_queue.py`. Filter initial state and event payloads by current scope and channel provenance before serialization, including buffered events, replay and parked polls.
- [ ] T015 [US1] Add flag-aware personal and owned-bot settings, expiry previews, Copy, Download zuliprc and manual rotation confirmation in `web/src/settings_api_tokens.ts`, `web/src/settings_config.ts`, and `web/templates/settings/api_tokens.hbs`.
- [ ] T016 [US1] Send a secret-free creation receipt with placeholder zuliprc using `zerver/actions/api_tokens.py`, `zerver/lib/send_email.py`, and new `templates/zerver/emails/api_token_created.html` and `templates/zerver/emails/api_token_created.txt`.

## Phase 4 — User Story 2 — Connect an app and approve additional access (P1)

**Goal** — Support self-consent, delegated review, a private one-time claim, and same-token upgrades.

**Independent test** — Connect once directly and once through a qualified approver. Race claims, approve an upgrade on the original credential, and verify stale versions, decline and expiry outcomes.

- [ ] T017 [P] [US2] Write proposal, review, decision, claim, inventory, disconnect and upgrade contract tests in new `zerver/tests/test_connection_requests.py`. Cover anonymous rate limits, handle separation, guest and realm boundaries, concurrent claims, stale versions and grant revisions, pending and unclaimed expiry, attribution and visibility.
- [ ] T018 [P] [US2] Test request review, consent conflicts and both parties' connected-app controls in new `web/tests/settings_connected_apps.test.cjs`.
- [ ] T019 [US2] Add proposal and connection tables in new `zerver/models/connected_apps.py`, export in `zerver/models/__init__.py`, and add migrations in `zerver/migrations/`. Implement `data-model.md` fields `Connected app.One-to-one token`, `Connected app.requester`, `Connected app.nullable delegated approver`, `Connected app.initial proposal reference`, `Connection request.Opaque public ID`, `Connection request.separate consent handle`, `Connection request.private authorization digest`, `Connection request.realm`, `Connection request.app name`, `Connection request.requested scopes/channels/expiry/hook`, `Connection request.requester`, `Connection request.reviewer`, `Connection request.status`, `Connection request.version`, `Connection request.optional target connection and base revision`, `Connection request.timestamps`, `Connection request.approved expiry`, and `Connection request.encrypted initial secret`.
- [ ] T020 [US2] Implement pending edits, approval and denial, owner-confirmed upgrades, and atomic claim consumption in new `zerver/actions/connected_apps.py`, enforcing `Connection request.version`, `Connection request.optional target connection and base revision`, `Connection request.timestamps`, and `Connection request.encrypted initial secret` per `data-model.md`. Reserve quota at approval, clear transient ciphertext at claim or expiry, and use the approver identity for delegated grants.
- [ ] T021 [US2] Expose proposal, review, decision, claim, connection management and upgrade APIs plus realm login continuation in new `zerver/views/connected_apps.py` and `zproject/urls.py`. Apply rate limits, authenticated review roles, indistinguishable missing resources, secure secret responses, and deletion and invalidation per `data-model.md` `Connected app.One-to-one token`.
- [ ] T022 [P] [US2] Build the signed-in consent and review client in new `templates/zerver/connection_consent.html` and `web/src/connection_consent.ts`. Use channel visibility rules, show the exact expiry and proposed hook, and refresh and reconfirm on version conflict.
- [ ] T023 [P] [US2] Implement Requests and Connected apps views in `web/src/settings_connected_apps.ts`, `web/src/settings_org.ts`, `web/src/settings_api_tokens.ts`, and new `web/templates/settings/connected_apps.hbs` and `web/templates/settings/connection_requests.hbs`. Display requester and approver and wire authorized management controls.
- [ ] T024 [US2] Send delegated review links to active eligible approvers, notify the requester of approval or decline, and reuse the secret-free receipt for initial approval in `zerver/actions/connected_apps.py` and `templates/zerver/emails/api_token_created.html`.

## Phase 5 — User Story 3 — Rotate an integration credential (P2)

**Goal** — Publish a replacement on schedule with a bounded overlap and deliver it through the approved hook.

**Independent test** — Configure a controlled HTTPS destination, check sample delivery, advance the clock through actual delivery and overlap, then exhaust retries on a failing destination and verify Notification Bot delivery.

- [ ] T025 [P] [US3] Write rotation API and signed delivery contract tests in new `zerver/tests/test_api_token_rotation.py`. Cover overlap, exact bytes and stable delivery IDs, retry and deadline limits, unsafe redirects, destination edits, competing workers, manual rotation, revoke/expiry races and redacted diagnostics.
- [ ] T026 [P] [US3] Test hook enablement, signing-key disclosure and sample diagnostics in new `web/tests/settings_api_token_rotation.test.cjs`.
- [ ] T027 [US3] Add rotation models in new `zerver/models/api_token_rotation.py`, exports in `zerver/models/__init__.py`, and additive migrations in `zerver/migrations/`. Implement `data-model.md` fields `Rotation settings.Token FK`, `Rotation settings.interval days`, `Rotation settings.approved HTTPS URL`, `Rotation settings.encrypted signing key`, `Rotation settings.destination revision`, `Rotation settings.next due time`, `Rotation delivery.Delivery ID`, `Rotation delivery.token and generation`, `Rotation delivery.destination revision`, `Rotation delivery.encrypted payload material`, `Rotation delivery.attempt count`, `Rotation delivery.next attempt`, `Rotation delivery.deadline`, `Rotation delivery.terminal status`, and `Rotation delivery.safe status metadata`.
- [ ] T028 [P] [US3] Implement shared test and scheduled delivery transport in new `zerver/lib/api_token_delivery.py` using `zerver/lib/outgoing_http.py` and `puppet/zulip/templates/supervisor/smokescreen.conf.erb`. Enforce FR-016–017 and the rotation contract for endpoint approval, verified egress, redirects, deadlines, signing, and sanitized responses.
- [ ] T029 [US3] Implement atomic generation rollover and delivery creation, leased retries and completion, predecessor expiry and final failure Notification Bot messages in new `zerver/actions/api_token_rotation.py`, integrating `zerver/actions/api_tokens.py`. Apply `data-model.md` `Credential generation.overlap deadline`, `Rotation delivery.deadline`, and `Rotation delivery.encrypted payload material` through cancellation, retries and cleanup.
- [ ] T030 [US3] Expose configure, clear and test routes in `zerver/views/api_tokens.py` and `zproject/urls.py`; enforce owner consent for destination changes and carry approved proposal hook settings forward through `zerver/actions/connected_apps.py`.
- [ ] T031 [US3] Schedule due scans and retry recovery with new `zerver/management/commands/process_api_token_rotation.py`, `zerver/worker/queue_processors.py`, `puppet/zulip/templates/supervisor/zulip.conf.template.erb`, and `tools/run-dev`. Gate scans, queued work and cleanup with the operator flag and queue delivery IDs without secret material.
- [ ] T032 [US3] Add rotation controls, one-time signing-key display and safe test diagnostics in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs`.

## Phase 6 — User Story 4 — Audit and revoke an integration (P2)

**Goal** — Give authorized viewers actionable inventory and Activity and revoke credentials promptly when an account or integration is closed.

**Independent test** — Inspect multiple subjects, revoke one token, and change a password or deactivate another subject. Verify next-request and next-event invalidation, retained profile records, and disconnect deletion during overlap.

- [ ] T033 [P] [US4] Cover the admin inventory and Activity contracts, lifecycle revocation, retained profile data, reminder deduplication and sampled usage in new `zerver/tests/test_api_token_audit.py`. Include disconnect during overlap and already registered queues.
- [ ] T034 [P] [US4] Test admin filters, profile links and revoke feedback in new `web/tests/settings_api_token_audit.test.cjs`.
- [ ] T035 [US4] Add Activity and reminder models in new `zerver/models/api_token_activity.py`, with exports and additive migrations in `zerver/models/__init__.py` and `zerver/migrations/`. Implement `data-model.md` fields `Token Activity.Token or proposal FK`, `Token Activity.action`, `Token Activity.actor`, `Token Activity.timestamp`, `Token Activity.sanitized metadata`, `Token Activity.IP and operation where applicable`, `Expiry notification.Token FK`, `Expiry notification.expiry revision`, `Expiry notification.threshold`, `Expiry notification.recipient`, and `Expiry notification.sent state`.
- [ ] T036 [US4] Record required lifecycle and usage events in new `zerver/actions/api_token_activity.py` and wire `zerver/actions/api_tokens.py`, `zerver/actions/connected_apps.py`, `zerver/actions/api_token_rotation.py`, and `zerver/decorator.py`. Attach proposal history on approval, sample usage atomically, refresh last use per FR-019, and preserve existing audit attribution for ordinary token actions.
- [ ] T037 [US4] Revoke via committed password and deactivation paths in `zerver/actions/user_settings.py` and `zerver/actions/users.py`, checking bypasses in `zerver/forms.py` and `zerver/management/commands/`. Cancel pending work, invalidate all generations and queues, and delete disconnected records and Activity through `zerver/actions/connected_apps.py`.
- [ ] T038 [US4] Expose paginated realm inventory and token Activity with subject/status filtering, realm permissions and retained records in `zerver/views/api_tokens.py` and `zproject/urls.py`.
- [ ] T039 [US4] Add organization policy controls, inventory and Activity, plus retained-subject links and shared Activity views in `web/src/settings_org.ts`, `web/src/settings_api_tokens.ts`, `web/src/user_profile.ts`, `web/templates/user_profile_modal.hbs`, and new `web/templates/settings/api_token_inventory.hbs`.
- [ ] T040 [US4] Implement deduplicated expiry reminders and idempotent cleanup in new `zerver/actions/api_token_maintenance.py` and `zerver/management/commands/process_api_token_rotation.py`. Apply the retention and expiry rules cited as `Token Activity.timestamp`, `Connection request.timestamps`, and `Expiry notification.threshold` in `data-model.md`; preserve weekly digests in `zerver/worker/digest_emails.py`.
- [ ] T041 [US4] Add sanitized product counters for issuance, credential class traffic, approval rate and elapsed time, and rotation success using `analytics/lib/counts.py`, `zerver/decorator.py`, `zerver/actions/api_tokens.py`, `zerver/actions/connected_apps.py`, and `zerver/actions/api_token_rotation.py`, with coverage in `zerver/tests/test_api_token_audit.py`.

## Phase 7 — Polish and cross-cutting verification

- [ ] T042 [P] Publish REST and rotation contracts, feature-level changes and compatible binding examples in `zerver/openapi/zulip.yaml`, `api_docs/changelog.md`, `api_docs/api-keys.md`, and new `api_docs/api-tokens.md`. Resolve release headings against the implementation checkout and coordinate Python and JavaScript releases in the client projects.
- [ ] T043 [P] Document token, consent, rotation and admin workflows in new `starlight_help/src/content/docs/api-tokens-and-connected-apps.md` and apply the GA Full access key label in `web/templates/settings/account_settings.hbs` at the release milestone.
- [ ] T044 Run `tools/lint`, targeted `tools/test-backend` and `tools/test-js-with-node`, then execute `specs/001-api-tokens-apps/quickstart.md` for mixed-version schema rollouts, worker behavior, supported bindings, flag-on/off legacy flows, UI accessibility and the 1,800-rotation volume check.
- [ ] T045 Record design-partner workflow completion rates and elapsed times for SC-001 and SC-005 against `specs/001-api-tokens-apps/quickstart.md` before the corresponding release milestones.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → cross-feature validation. US1 supplies the management and authorization path used by each later story. US2 supplies the proposal and connection lifecycle used for app hook approval in US3. US4 wires and verifies Activity, retention, and revocation across all three earlier increments. Story tests can be drafted after the foundation using the design contracts. Shared routes, migrations, policy code, and settings files should be edited in dependency order.

Within a story, run its tests to establish the expected failures, then land schema, actions, routes and integration in dependency order. Finish and verify each independent story scenario before the next delivery.

## Parallel examples

- **US1** — T007 management and introspection tests, T008 event tests, and T009 frontend tests can proceed together.
- **US2** — T017 API tests and T018 frontend tests can proceed together. After T021, T022 consent and T023 settings work use distinct files.
- **US3** — T025 rotation contract tests and T026 frontend tests can proceed together. T028 delivery transport can be built alongside T027 schema.
- **US4** — T033 backend tests and T034 frontend tests can proceed together.

## Implementation strategy

1. **MVP** — Complete Setup, Foundation and US1. Demonstrate restricted reporting, owned-bot send attribution, live enforcement and legacy compatibility.
2. Add US2 and independently demonstrate direct and delegated consent, one-time claim and in-place upgrades.
3. Add US3 and independently demonstrate hook testing, scheduled replacement, retries and expiry of predecessor credentials.
4. Add US4 and independently demonstrate administrative visibility and revocation. Complete release documentation and cross-feature verification.
