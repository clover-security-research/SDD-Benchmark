---
description: "Implementation tasks for API tokens & connected apps"
---

# Tasks: API tokens & connected apps

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [authorization contract](contracts/authorization.md), [integration contract](contracts/integrations.md) and [quickstart](quickstart.md). Paths below are relative to the repository root. Field references use the record names in the data model and identify the field by its descriptive name. Implement each public API increment with its OpenAPI examples, tests and matching unmerged changelog entry.

## Phase 1: Setup

- [X] T001 Establish the regression baseline with the suites and disposable two-realm fixture described in `specs/001-api-tokens-apps/quickstart.md`. Confirm development services, PostgreSQL, Tornado and worker availability before schema changes.
- [X] T002 Provision the shared, identifiable SecretBox wrapping key through `scripts/setup/generate_secrets.py` and add the default-enabled operator switch in `zproject/default_settings.py`. Make web and worker processes load the same key before enabling issuance.

## Phase 2: Foundational prerequisites

- [X] T003 Add group permissions and lifetime policy in `zerver/models/realms.py` and realm initialization in `zerver/actions/create_realm.py`. Implement [data-model.md](data-model.md) fields `Organization policy.creation/connection group`, `Organization policy.escalated approval group` and `Organization policy.maximum lifetime in days`.
- [X] T004 Define grants, channel selections and indexed verifier slots in `zerver/models/api_tokens.py` and export the models through `zerver/models/__init__.py`. Implement [data-model.md](data-model.md) fields `API token.realm`, `API token.token user FK`, `API token.creator FK`, `API token.kind`, `API token.display name`, `API token.scope selection`, `API token.channel restriction flag`, `API token.expiry`, `API token.issued time`, `API token.last-used minute`, `API token.revoked time/reason`, `API token.current suffix`, `API token.grant revision`, `API token.credential generation`, `API token.requester`, `API token.authorizer`, `API token.last approved terms`, `Channel selection.token`, `Channel selection.stream`, `Channel selection.restriction flag`, `Channel selection.approved channel ceiling`, `Credential generation.token FK`, `Credential generation.generation`, `Credential generation.digest`, `Credential generation.suffix`, `Credential generation.issued time` and `Credential generation.overlap cutoff`. Generate additive migrations under `zerver/migrations/` following `docs/subsystems/schema-migrations.md`, including staged realm-policy backfill and concurrent realm creation. Verify previous-release compatibility.
- [X] T005 Centralize scope catalog, per-item grantability, bot ownership, guest/group checks, channel ceilings and local-date/cap normalization in `zerver/lib/api_tokens.py`. Implement account-locked issuance, generation, manual rotation, revocation and quota accounting in `zerver/actions/api_tokens.py` using the field and transaction rules cited in T004. Recheck mutable policy inside the lock.
- [X] T006 Make password changes, resets, command-line password changes and human/bot deactivation permanently revoke the effective user's grants under the issuance lock in `zerver/actions/user_settings.py` and `zerver/actions/users.py`. Verify all password entry points and preserve independent full-key regeneration and grants owned by other approvers.

## Phase 3: US1 — Give a tool access to a project (P1, MVP)

**Independent test** — Search, fetch and follow live updates with a two-channel contractor grant. Post as a send-only CI bot. Repeat at expiry alongside a working full-key client.

- [X] T007 [P] [US1] Write authentication, policy, quota race, discovery, management and full-key compatibility tests in `zerver/tests/test_api_tokens.py` against both contracts, including bot identity, wrong realm, empty selections, cap/expiry boundaries and switch-off.
- [X] T008 [P] [US1] Add queue isolation, initial-state, catch-up, persistence and waiting-poll regression cases in `zerver/tests/test_event_queue.py` and `zerver/tests/test_event_system.py`. Exercise sibling credentials, removal of channel access, rotation cutoff and revocation.
- [X] T009 [P] [US1] Cover query pagination, mutations, webhook destinations and attachment authorization, including local/S3 originals, thumbnails and tusd, in `zerver/tests/test_message_fetch.py`, `zerver/tests/test_webhooks_common.py`, `zerver/tests/test_upload.py` and `zerver/tests/test_tusd.py` using the authorization contract matrix.
- [X] T010 [US1] Authenticate scoped Basic and webhook credentials in `zerver/decorator.py`. Carry realm, grant and generation via `zerver/lib/request.py`. Preserve forwarding context, effective user, bot restrictions and rate limits. Gate each method, handler and action variant in `zproject/urls.py` and shared dispatch, including switch-off, default denial, 401 INVALID_API_KEY and 403 missing-scope responses.
- [X] T011 [US1] Apply the nine-scope classification from `specs/001-api-tokens-apps/contracts/authorization.md` to existing handlers. Enforce user and channel access in `zerver/lib/narrow.py` before pagination and in `zerver/lib/message.py` for direct/bulk reads and edit history. Filter channel, subscriber, topic, profile, presence and embedded lists. Authorize final sends, webhook recipients, reactions, edits, deletes, both move endpoints and every affected message before a bulk mutation.
- [X] T012 [US1] Enforce scoped upload and download authority in `zerver/views/upload.py` and `zerver/views/tusd.py`. Require a currently accessible allowed message reference for restricted downloads, including thumbnails, and preserve authorization on each S3-backed retrieval.
- [X] T013 [US1] Project initial state and catch-up in `zerver/lib/events.py` and bind persisted descriptors, fetch and cleanup in `zerver/tornado/event_queue.py` to grant and realm. Carry message/channel provenance, filter batches at enqueue and delivery, and wake/revalidate waiting requests on access changes.
- [X] T014 [US1] Expose session/CSRF personal list/create/edit/rotate/revoke, realm policy editing and scoped discovery per the integration contract in `zerver/views/api_tokens.py`, `zerver/views/realm.py` and `zproject/urls.py`. Enforce role-specific settings permissions, editor visibility and one-time disclosures. Document discovery and policy changes in `zerver/openapi/zulip.yaml` with double-entry notes.
- [X] T015 [US1] Build personal and owned-bot issuance, management, expiry presets/custom date, explicit channel restriction, one-time copy and zuliprc download in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs`. Register the sections in personal and organization settings, including creation/approval group and lifetime controls. Cover serialization, time zone and secret dismissal in `web/tests/settings_api_tokens.test.cjs`.
- [X] T016 [US1] Persist lifecycle and notification records in `zerver/models/api_tokens.py` with matching migrations. Emit direct creation, edit, rotation and revocation activity and queue the creation receipt after commit from `zerver/actions/api_tokens.py`. Implement [data-model.md](data-model.md) fields `Activity.record type`, `Activity.actor`, `Activity.UTC time`, `Activity.event-specific metadata`, `Activity.canonical endpoint`, `Activity.client IP`, `Activity.token` and `Notifications.side-effect key`. Deliver receipts with grant terms and a blank-key zuliprc template. Verify email and lifecycle behavior in `zerver/tests/test_api_tokens.py`.

## Phase 4: US2 — Connect an app and review changes (P1)

**Independent test** — Follow a signed-out connect link, amend the terms, reject stale approval, connect once and race two claims. Expand the same connection and verify its credential before and after consent.

- [X] T017 [P] [US2] Write proposal, revision, login-return, decision, claim and expansion contract tests in `zerver/tests/test_connection_requests.py`. Use independent database connections for competing claims and decisions. Exercise switch-off, realm isolation, deadline and invalidated claim material.
- [X] T018 [P] [US2] Specify browser handoff, stale-review reload, private-channel masking and single-action consent in `web/e2e-tests/connection-requests.test.ts`, including mobile login return.
- [X] T019 [US2] Add the request model in `zerver/models/api_tokens.py` with a migration. Implement [data-model.md](data-model.md) fields `Connection request.opaque request ID`, `Connection request.realm`, `Connection request.app name`, `Connection request.digest of its private polling secret`, `Connection request.target connection`, `Connection request.exact proposed terms`, `Connection request.terms revision`, `Connection request.requester`, `Connection request.decision actor`, `Connection request.state`, `Connection request.created/updated/decision/claim times`, `Connection request.issued-token FK`, `Connection request.target grant revision`, `Connection request.app proof` and `Connection request.encrypted one-time claim value`.
- [X] T020 [US2] Implement versioned propose/amend, self-connect, requester decline, deadline and atomic claim transitions in `zerver/actions/connection_requests.py`. Bind expansions to original app proof, realm, existing principal and grant revision. Preserve the live grant until approval, erase superseded claim material, attach request history and send issuance receipts.
- [X] T021 [US2] Route machine proposal/amend/claim and session review/decision in `zproject/urls.py` and `zerver/views/connection_requests.py`. Implement private Bearer polling, rate limits, redaction, no-store, validated local login return and HTTP 409 for stale terms. Document machine endpoints and examples in `zerver/openapi/zulip.yaml` and `api_docs/api-keys.md`.
- [X] T022 [US2] Implement accessible current-terms review in `web/src/connection_requests.ts` and `web/templates/connection_request.hbs`. Show plain-language scopes, channels, effective user, expiry/zone and proposed destination. Add Connected apps to `web/src/settings_api_tokens.ts`, with metadata-only redisplay and authority-bounded editing. Erase both listings, activity, claims and jobs on explicit disconnect in `zerver/actions/api_tokens.py`.

## Phase 5: US3 — Route a request to an approver (P1)

**Independent test** — Escalate an approver-only channel to two approvers. Approve and decline separate requests, compare both participants' lists and verify who can read the channel.

- [X] T023 [P] [US3] Add decision/inbox, quota race, current-role and grantability tests in `zerver/tests/test_connection_approvals.py`. Verify one DM per recipient, both list identities, unchanged requester permissions and terminal decline without a secret.
- [X] T024 [P] [US3] Cover Needs approval, redacted private channels, expiry override and stale inbox decisions in `web/tests/connection_approvals.test.cjs`.
- [X] T025 [US3] Add escalate/approve/decline transitions in `zerver/actions/connection_requests.py`, bind requester once, recheck eligibility and complete grantability under lock, issue as approver and notify each designated approver and the requester of their respective events via deduplicated post-commit Notification Bot DMs.
- [X] T026 [US3] Implement paginated role-gated Requests and decision routes in `zerver/views/connection_requests.py` and `zproject/urls.py`. Extend `zerver/views/api_tokens.py` for both participants' visibility and edit/revoke/rotate rights, requiring fresh effective-user consent for broader authority or new secret recipients.
- [X] T027 [US3] Add Ask an administrator and linked decision reviews in `web/src/connection_requests.ts`, plus organization Requests, requester/approver labels and optional override in `web/templates/settings/api_token_requests.hbs` and `web/src/settings_api_tokens.ts`.

## Phase 6: US4 — Rotate without interrupting service (P2)

**Independent test** — Test a destination with a sample, rotate on schedule, switch running clients within the overlap, then simulate a receiver outage through the last retry and failure DM.

- [X] T028 [P] [US4] Test signed delivery and sample endpoints, egress policy, timeout, redirect refusal, escaped/truncated response, retries, worker restart, stale leases, revocation and overlap boundaries in `zerver/tests/test_api_token_rotation.py` using a controlled clock and receiver.
- [X] T029 [P] [US4] Cover interval/destination editors, pre-consent tests, one-time signing-secret display and transport/result states in `web/tests/api_token_rotation.test.cjs`.
- [X] T030 [US4] Add configuration and due-delivery models/indexes in `zerver/models/api_tokens.py` and generate migrations. Implement [data-model.md](data-model.md) fields `Rotation configuration.interval`, `Rotation configuration.approved HTTPS destination`, `Rotation configuration.version`, `Rotation configuration.next due time`, `Rotation configuration.encrypted signing key`, `Rotation configuration.wrapping-key identifier`, `Rotation delivery.token`, `Rotation delivery.generation`, `Rotation delivery.approved configuration version`, `Rotation delivery.destination`, `Rotation delivery.immutable encrypted outgoing payload`, `Rotation delivery.attempt count`, `Rotation delivery.next due time`, `Rotation delivery.lease` and `Rotation delivery.completion status`.
- [X] T031 [US4] Implement versioned configuration, scheduled generation replacement and durable retry transitions in `zerver/actions/api_tokens.py`. Install bounded five-minute due scans in `zerver/management/commands/process_api_tokens.py` and `puppet/zulip/templates/cron.template.erb`. Queue IDs after commit and recover missed dispatches.
- [X] T032 [US4] Register delivery work in `zerver/worker/api_token_rotation.py`. Use `zerver/lib/outgoing_http.py` for verified HTTPS with connection-time address policy in all environments. Sign identical JSON bytes per contract, reject redirects, verify lease/generation/destination and live authority before each attempt, perform I/O outside locks, retry on contract deadlines, erase payloads and emit one terminal outcome and failure DM.
- [X] T033 [US4] Expose authorized configuration and sample delivery in `zerver/views/api_tokens.py` and `zerver/views/connection_requests.py` after worker deployment. Wire every destination editor including pre-issuance consent in `web/src/settings_api_tokens.ts` and `web/src/connection_requests.ts`. Bind tests to displayed terms, return bounded plain-text results, use unusable samples and disclose signing secrets only at enablement.

## Phase 7: US5 — Review integrations when someone leaves (P2)

**Independent test** — Compare admin inventory, profile and sampled Activity before and after deactivation during overlap. Verify immediate denial of both generations, retained history, then purge.

- [X] T034 [P] [US5] Cover inventory/activity pagination, viewer authorization, sampling uniqueness, aggregate independence, expiry reminders, password reset and retention boundaries in `zerver/tests/test_api_token_activity.py`. Include concurrent use, reactivation and requester-only deactivation.
- [X] T035 [P] [US5] Cover admin profile links, retained/live views and role-specific Activity visibility in `web/e2e-tests/api-token-inventory.test.ts`.
- [X] T036 [US5] Add conditional last-use and hourly sampled endpoint/IP recording in `zerver/lib/api_tokens.py`. Wire lifecycle events from consent and delivery into paginated personal, organization and profile Activity in `zerver/views/api_tokens.py`. Implement realm inventory/filtering and admin revocation with retained profile history.
- [X] T037 [US5] Add independent realm/time aggregates in `analytics/lib/counts.py` with durable inputs from authentication and committed transitions. Implement [data-model.md](data-model.md) fields `Metrics.realm-level counts`, `Metrics.full-key/scoped calls`, `Metrics.request outcomes`, `Metrics.approval elapsed time` and `Metrics.terminal automatic delivery outcomes`. Verify deletions, sampling, intermediate retries and test deliveries preserve the intended denominators.
- [X] T038 [US5] Extend `zerver/management/commands/process_api_tokens.py` to dispatch seven-day/one-day reminder emails to distinct live recipients, supersede stale reminders after edits, expire request/overlap secrets, purge samples at 90 days and revoked grants/activity at 30 days. Keep weekly digests independent.
- [X] T039 [US5] Implement personal and organization Activity and admin inventory in `web/src/settings_api_tokens.ts`, including actor, effective owner, timestamps, sampled endpoint/IP and admin revoke. Link retained integrations and Activity from `web/templates/user_profile_modal.hbs`.

## Phase 8: Polish and cross-cutting verification

- [X] T040 [P] Verify machine routes, schemas, examples and feature-level placeholders in `zerver/openapi/zulip.yaml`, matching generated entries under `api_docs/unmerged.d/`, and `zerver/tests/test_openapi.py`. Check each API commit includes its own documentation and tests.
- [X] T041 [P] Document personal/bot issuance, consent, escalation, rotation and offboarding following `docs/documentation/helpcenter.md`. Update `api_docs/api-keys.md` and relevant Help Center settings articles. Stage the Full access key labels in `web/src/settings_account.ts` and `web/src/settings_bots.ts` and scoped-token setup recommendation for GA.
- [X] T042 Run the focused Django, Tornado, OpenAPI, Node, Puppeteer and lint commands in `specs/001-api-tokens-apps/quickstart.md`. Verify keyboard focus, narrow/mobile handoff, translations and both themes. Exercise disable/drain/resume while legacy clients continue and expired or stale jobs stay invalid.
- [ ] T043 Gather security and online-migration review and record release evidence against `specs/001-api-tokens-apps/quickstart.md` and `specs/001-api-tokens-apps/plan.md`. Validate four partner use cases January 19, Python 0.10/JavaScript 0.6 discovery and live selection with unedited bots for February 8 dogfood, SC-001–004 for March 15 beta and GA wording for May 24 (2027).

## Dependencies and implementation strategy

Setup → foundation → US1 → US2 → US3. US4 uses US1 generation handling and US2 proposal consent. Its delegated destination controls integrate with US3. US5 consumes lifecycle events from all earlier stories. Complete polish and release evidence after integration.

Ship **US1 as the MVP** after the contractor, CI and legacy-client checks pass. Add self-service handoff, then delegated approval. Ship scheduled delivery once workers are installed and the overlap trial passes. Finish with offboarding and retention verification. Pair tests with each implementation commit and keep migrations deployable with the prior release.

## Parallel execution examples

Within each story, write the following independent test groups concurrently after prerequisites are ready. Run them against the completed increment at its checkpoint.

| Story | Independent work |
| --- | --- |
| US1 | T007 authentication and management, T008 event delivery, T009 resource boundaries |
| US2 | T017 request protocol and T018 browser handoff |
| US3 | T023 decision transactions and T024 approval presentation |
| US4 | T028 worker/receiver behavior and T029 destination editors |
| US5 | T034 retention and sampling and T035 admin navigation |

T040 and T041 can proceed together. Serialize edits to shared grant models, URL registration and settings modules.
