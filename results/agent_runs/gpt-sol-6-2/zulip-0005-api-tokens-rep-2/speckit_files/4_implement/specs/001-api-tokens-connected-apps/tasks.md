---
description: "Implementation tasks for API Tokens & Connected Apps"
---

# Tasks · API Tokens & Connected Apps

**Inputs** · [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), contracts and [quickstart](quickstart.md).

**Format** · Sequential IDs, [P] for independent work on distinct files, and [US1]–[US4] for story tasks. Use Zulip's targeted test runners.

**Decision** · The specification explicitly gives manual rotation the same overlap as automatic rotation. T001 reconciles the immediate cutoff wording in the data model with that requirement. The first delivery increment includes manual rotation and usable revocation. Scheduled delivery and administrator offboarding surfaces follow in their own stories.

## Phase 1 · Setup

- [X] T001 Reconcile manual rotation in `specs/001-api-tokens-connected-apps/data-model.md` with the overlap assumption in `specs/001-api-tokens-connected-apps/spec.md`, preserving existing cutoff promises and expiry/revocation precedence.
- [X] T002 Provision the existing development environment with `tools/provision` and prepare the disposable realm, actors, channels and receiver from `specs/001-api-tokens-connected-apps/quickstart.md`.

## Phase 2 · Foundational prerequisites

- [X] T003 [P] Define the nine-scope catalog, explicit per-operation mapping and typed scoped request identity in `zerver/lib/api_token_scopes.py` and `zerver/lib/request.py`; default to denial and account for mixed-scope responses.
- [X] T004 [P] Define runtime kill switch, realm destination allowlist and encryption configuration in `zproject/default_settings.py` per `data-model.md` (Realm and deployment policy.deployment kill switch, Realm and deployment policy.destination allowlist, Realm and deployment policy.encryption key material).
- [X] T005 Add models and additive PostgreSQL migrations in `zerver/models/api_tokens.py`, `zerver/models/__init__.py`, `zerver/models/realms.py` and `zerver/migrations/`. Implement the canonical API token fields from `data-model.md` (API token.stable ID, API token.realm, API token.token user, API token.issuer, API token.name, API token.scope set, API token.channel restriction flag, API token.channel relations, API token.issued timestamp, API token.expiry timestamp, API token.revoked timestamp, API token.revocation reason, API token.permission revision, API token.last used, API token.current secret version). Implement the canonical Secret version fields from `data-model.md` (Secret version.public selector, Secret version.token FK, Secret version.verifier digest, Secret version.last four characters, Secret version.issued date, Secret version.status, Secret version.cutoff). Add realm policy fields from `data-model.md` (Realm and deployment policy.realm creation group reference, Realm and deployment policy.realm approver group reference, Realm and deployment policy.nullable lifetime cap) with system group defaults.
- [X] T006 Add shared transactional grant, quota, expiry and authority checks in `zerver/actions/api_tokens.py` and `zerver/lib/api_tokens.py`; serialize per owner, include app reservations, validate live channel access and distinguish omitted, null and empty grants.
- [X] T007 Add shared lifecycle, sampled usage and committed notification intents in `zerver/models/api_token_activity.py`, `zerver/models/__init__.py`, `zerver/migrations/` and `zerver/actions/api_token_activity.py`. Implement canonical fields in `data-model.md` (Token activity and usage.token FK, Token activity and usage.timestamp, Token activity and usage.event type, Token activity and usage.optional actor, Token activity and usage.safe typed details, Token activity and usage.canonical endpoint, Token activity and usage.UTC hour, Token activity and usage.trusted request IP). Enforce bounded sampling and last-used writes, and exclude credential material.
- [X] T008 Implement the shared rotation destination authorization policy in `zerver/lib/api_token_destinations.py` for proposals, configuration and connection-time checks against the deployment policy in `contracts/rotation.md`.

## Phase 3 · US1 Issue a scoped credential (P1)

**Goal** · Issue channel-limited personal and bot credentials with one-time reveal and enforce them across HTTP and live events.

**Independent test** · Issue a read-only token and a send-only bot token. Verify allowed channel reads/events and webhook posts, denial of out-of-scope operations and exclusion of DMs and unrelated channels.

- [X] T009 [P] [US1] Add management and self-inspection contract coverage in `zerver/tests/test_api_tokens.py` for issuance, one-time reveal, metadata, quota, expiry, manual rotation, restricted empty grants and realm/bot ownership.
- [X] T010 [P] [US1] Add enforcement regressions in `zerver/tests/test_events.py`, `zerver/tests/test_message_fetch.py`, `zerver/tests/test_upload.py` and `zerver/tests/test_webhooks_common.py` for filtering, queue reuse and invalidation, scoped attachments and destination checks.
- [X] T011 [P] [US1] Add settings tests for channel selection and one-time reveal in `web/tests/settings_api_tokens.test.cjs`.
- [X] T012 [US1] Implement create, list, detail, edit, self-inspection, manual rotation and revoke in `zerver/views/api_tokens.py`, `zerver/actions/api_tokens.py` and `zproject/urls.py` per `contracts/api.md`; enforce session/CSRF, pagination, one-time no-store responses and existing permissions.
- [X] T013 [US1] Integrate scoped Basic and webhook authorization plus canonical usage tracking in `zerver/decorator.py`, `zerver/lib/webhooks/common.py` and `zerver/views/tusd.py`; audit all direct key validators and preserve legacy auth behavior and attribution.
- [X] T014 [US1] Enforce channel limits before pagination, on individual retrieval, mutations and both ends of moves in `zerver/views/message_fetch.py`, `zerver/lib/message.py`, `zerver/views/messages.py` and `zerver/lib/streams.py`. Apply the channel boundary to metadata, subscriptions and administration, with creation reserved for unrestricted grants.
- [X] T015 [US1] Apply attachment association checks and scoped delivery to uploads and downloads in `zerver/views/upload.py` and `zerver/views/tusd.py`; require a verifiable permitted association and avoid independently reusable access.
- [X] T016 [US1] Filter initial and incremental state in `zerver/views/events_register.py`, `zerver/lib/events.py` and `zerver/tornado/event_queue.py`; bind queues to the live token, verify poll/delete, and clear or invalidate buffered delivery on grant or authority changes.
- [X] T017 [US1] Wire immediate credential and queue revocation into password change/reset and human/bot deactivation, including management commands, via `zerver/actions/users.py` and `zerver/actions/api_tokens.py`. Keep Full access key regeneration independent.
- [X] T018 [US1] Add realm policy mutations in `zerver/views/realm.py` and controls in `web/src/settings_org.ts` and `web/templates/settings/organization-settings.hbs`; enforce admin and owner boundaries and beta guest exclusion.
- [X] T019 [US1] Build personal and bot token management and reveal UI in `web/src/settings_api_tokens.ts`, `web/src/settings_sections.ts`, `web/src/settings_bots.ts` and `web/templates/settings/api_tokens.hbs`. Cover translated scopes, expiry, channel limits, copy, zuliprc download, and destructive confirmation.
- [X] T020 [US1] Send issuance receipts from committed intents using `zerver/lib/send_email.py` and `templates/zerver/emails/api_token_receipt.txt`; render permissions, expiry and a credential placeholder.

## Phase 4 · US2 Connect and expand an app (P2)

**Goal** · Support versioned consent, elevated review, atomic claim and expansion with stable token identity.

**Independent test** · Connect and claim once directly, approve an elevated request after refreshing a stale review, and expand while keeping the working credential.

- [X] T021 [P] [US2] Add proposal, poll/edit, consent/review, claim, connection and expansion contract tests in `zerver/tests/test_app_connections.py` and quota/claim concurrency coverage in `zerver/transaction_tests/test_app_connections.py`.
- [X] T022 [P] [US2] Add consent, stale review and connection settings tests in `web/tests/settings_connected_apps.test.cjs`.
- [X] T023 [US2] Add proposal and connection persistence in `zerver/models/app_connections.py`, `zerver/models/__init__.py` and `zerver/migrations/`. Implement canonical fields in `data-model.md` (Connection request.opaque ID, Connection request.realm, Connection request.initial or expansion type, Connection request.optional connection FK, Connection request.claim credential digest, Connection request.app name, Connection request.requested scopes, Connection request.requested channels, Connection request.requested expiry, Connection request.requested destination, Connection request.revision, Connection request.requester, Connection request.approver, Connection request.state, Connection request.creation timestamp, Connection request.deadline, Connection request.decision timestamp, Connection request.claim timestamp, Connected app.one-to-one API token, Connected app.initial request reference, Connected app.requester, Connected app.approving subject, Connected app.expansion proof digest).
- [X] T024 [US2] Implement versioned proposal, review, claim and expansion transitions in `zerver/actions/app_connections.py`. Recheck revision, quota, current permissions and destination in the transaction; reserve on initial approval, claim only once before deadline and preserve token subject, expiry and secret on expansion.
- [X] T025 [US2] Expose app proposal/edit/status/claim, review/decision and connection management endpoints in `zerver/views/app_connections.py` and `zproject/urls.py`. Apply realm binding, throttling, protected claim proof, uniform unavailable response and manager authorization. Implement atomic disconnect, cancelling associated work and preserving terminal polling status separately.
- [X] T026 [US2] Dispatch escalation and decision Notification Bot messages and initial approval receipts from committed intents in `zerver/actions/app_connections.py` and `zerver/lib/send_email.py`; associate pre-issuance activity with issued tokens.
- [X] T027 [US2] Build same-realm connect and review pages and Connected apps/Requests tabs in `web/src/settings_connected_apps.ts`, `web/src/settings_sections.ts` and `web/templates/settings/connected_apps.hbs`; show current revision and actors, authorized actions, actionable conflicts and both managers' controls.

## Phase 5 · US3 Rotate without interrupting integrations (P3)

**Goal** · Deliver signed replacements with durable retry, verifiable outcomes and promised overlap.

**Independent test** · Send a signed synthetic test, advance a scheduled rotation and verify overlap, cutoff, destination policy and terminal failure behavior.

- [X] T028 [P] [US3] Add configuration/test contract and production due-work tests in `zerver/tests/test_api_token_rotation.py` and concurrency tests in `zerver/transaction_tests/test_api_token_rotation.py`; cover timing, stable IDs, prior cutoffs, retry/exhaustion, policy changes, redirects and cancellation.
- [X] T029 [P] [US3] Add rotation editor and sanitized diagnostic tests in `web/tests/settings_api_token_rotation.test.cjs`.
- [X] T030 [US3] Add durable configuration and delivery records in `zerver/models/api_token_rotation.py`, `zerver/models/__init__.py` and `zerver/migrations/`. Implement canonical fields in `data-model.md` (Rotation settings and delivery.token FK, Rotation settings and delivery.operator-authorized destination, Rotation settings and delivery.interval, Rotation settings and delivery.encrypted signing secret, Rotation settings and delivery.next due date, Rotation settings and delivery.configuration revision, Rotation settings and delivery.stable ID, Rotation settings and delivery.prior version reference, Rotation settings and delivery.candidate version reference, Rotation settings and delivery.promised cutoff, Rotation settings and delivery.encrypted transient payload, Rotation settings and delivery.attempt data, Rotation settings and delivery.lease data, Rotation settings and delivery.sanitized result).
- [X] T031 [US3] Implement signed live and synthetic POSTs in `zerver/lib/api_token_rotation.py` and `zerver/lib/outgoing_http.py`, enforcing connection-time destination/address checks, authorized method-preserving redirects, TLS and the shared attempt timeout from `contracts/rotation.md`.
- [X] T032 [US3] Implement indexed due selection, candidate creation, configuration fencing, durable retries and terminal cleanup in `zerver/actions/api_token_rotation.py`, `zerver/management/commands/process_api_token_rotations.py`, `zerver/worker/queue_processors.py` and `puppet/zulip/templates/supervisor/api-token-rotation.conf.template`. Follow the delivery contract for overlap, stable payload, cutoffs, dispatch cadence, retry exhaustion and one failure notification. Queue only record identifiers.
- [X] T033 [US3] Expose rotation configuration and test routes in `zerver/views/api_tokens.py` and `zproject/urls.py`; enforce both app manager relationships, one-time signing-secret reveal and conflicts with manual rotation while live delivery is unresolved.
- [X] T034 [US3] Add the shared editor and test outcome to personal, bot and app management in `web/src/settings_api_token_rotation.ts` and `web/templates/settings/api_token_rotation.hbs`; surface sanitized outcomes and discard revealed signing secrets on close.

## Phase 6 · US4 Review and revoke credentials (P3)

**Goal** · Give administrators organization-wide inventory, activity and retained offboarding context.

**Independent test** · Revoke a credential with overlapping versions and deactivate a separate user. Verify immediate access and queue invalidation, retained profile entries, activity visibility and legacy-key compatibility.

- [X] T035 [P] [US4] Add admin inventory, activity and revocation/offboarding coverage in `zerver/tests/test_api_token_admin.py`; exercise overlapping versions, pending queue delivery, retention, notifications, sampling and legacy key regeneration.
- [X] T036 [P] [US4] Add activity and offboarding presentation tests in `web/tests/settings_api_token_admin.test.cjs`.
- [X] T037 [US4] Add authorized paginated organization token/app inventory and token Activity routes in `zerver/views/api_tokens.py` and `zproject/urls.py`. Support subject and offboarding filters, safe typed details and read/revoke-only administration unless separately authorized as manager.
- [X] T038 [US4] Add admin lists, profile offboarding and shared Activity rendering in `web/src/settings_org.ts`, `web/src/user_profile.ts` and `web/templates/settings/api_token_activity.hbs`. Confirm revoke/disconnect, refresh results and show lifecycle actors, timestamps and sampled endpoint/IP.
- [X] T039 [US4] Add bounded expiry, retention and reminder processing in `zerver/management/commands/process_api_token_retention.py`, `zerver/actions/api_tokens.py`, `zerver/lib/send_email.py` and `templates/zerver/emails/api_token_expiry.txt`. Cover unclaimed reservations, terminal polling, usage and offboarding windows and revision-keyed reminder idempotency from `data-model.md`.

## Phase 7 · Polish and cross-cutting work

- [X] T040 [P] Record creation counts, scoped traffic share, approval rate/latency and rotation success in `analytics/lib/counts.py` and the feature lifecycle hooks; exclude sensitive labels and payloads.
- [X] T041 [P] Review export and backup handling in `zerver/lib/export.py` and `docs/production/export-and-import.md`; keep verifiers, recoverable secrets and usage IPs out of ordinary organization exports.
- [X] T042 [P] Publish contracts and feature-level changes in `zerver/openapi/zulip.yaml`, `api_docs/changelog.md`, `api_docs/api-keys.md` and `api_docs/connected-apps.md`; document management, compatibility, discovery and rotation receiver behavior using the double-entry changelog.
- [X] T043 [P] Document management, consent, offboarding and the GA Full access key label in `starlight_help/src/content/docs/api-tokens-and-connected-apps.md`; document deployment allowlists, staged enablement and rollback in `docs/production/api-token-policy.md`.
- [ ] T044 Coordinate discovery and automatic queue filtering in the separately released Python and JavaScript bindings using `specs/001-api-tokens-connected-apps/contracts/api.md` and record release verification in `specs/001-api-tokens-connected-apps/quickstart.md`. Cover rediscovery and fallback for older servers.
- [X] T045 Apply the GA legacy key label and scoped-credential recommendation in `web/templates/settings/account_settings.hbs` and `web/src/settings_bots.ts` at the documented rollout stage.
- [ ] T046 Run lint, focused backend/transaction/event tests, Node, OpenAPI and browser checks from `specs/001-api-tokens-connected-apps/quickstart.md`. Record usability and legacy-client compatibility results, mixed-version and kill-switch checks, and binding/release gates for design-partner review, dogfood, beta and GA.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → US4 → Integrated verification
```

US2 needs the shared grant lifecycle and scoped credential enforcement from US1. US3 needs manager relationships and app destination handling from US2. US4 can start after US2 using fixtures for overlapping versions, with its integrated revoke and offboarding checkpoint after US3. Complete each story's test tasks before its implementation and exercise that story's independent test at its checkpoint.

### Parallel examples

- Foundation · T003 and T004 cover distinct files and can start together.
- US1 · T009, T010 and T011 can run together after foundation.
- US2 · T021 and T022 can run together after US1.
- US3 · T028 and T029 can run together after US2.
- US4 · T035 and T036 can run together after US2.
- Polish · T040–T043 can be split after the story implementations. Schedule shared file edits after the relevant story work.

## Implementation strategy

1. Build and validate US1 as the MVP with setup and foundation. Keep production enablement behind the rollout gate until all request and event processes can enforce the grant.
2. Add US2 and validate both consent paths and stable expansion. Add US3 and validate cutoff promises and recovery. Add US4 and validate administrator offboarding.
3. Complete cross-cutting checks and binding verification before the applicable rollout gates.
