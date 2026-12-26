# Tasks: API Tokens & Connected Apps

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [HTTP contracts](contracts/api.md) and [validation](quickstart.md).

Paths start at the repository root. New modules are proposed alongside existing integration points. [P] marks independent work within the indicated batch. Field citations use the record and descriptive field labels in the model table. Apply its transaction boundaries throughout.

## Phase 1: Setup

- [X] T001 Provision the disposable environment with `tools/provision` and establish the legacy client baseline and fixtures from `specs/001-api-tokens-apps/quickstart.md`.
- [X] T002 Inventory key consumers from `zerver/decorator.py`, webhook dispatch and tusd through `zproject/urls.py`, mapping resolved operations to FR-05 or denial in `zerver/lib/api_token_scopes.py`.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Configure independent enablement and versioned external encryption keys in `zproject/default_settings.py` and authenticated encryption bound to realm, record and purpose in `zerver/lib/api_token_crypto.py` per data-model.md `Realm policy.Server enable switch`.
- [X] T004 [P] Define group settings and validators in `zerver/models/realms.py` per data-model.md `Realm policy.Creation`, `Realm policy.approval`, `Realm policy.ceiling in days`.
- [X] T005 Define grant, stream join and credential constraints in `zerver/models/api_tokens.py` per data-model.md `ApiToken.Realm`, `ApiToken.acting UserProfile`, `ApiToken.creator`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.scope`, `ApiToken.restricted`, `ApiToken.issued`, `ApiToken.expires`, `ApiToken.revoked`, `ApiToken.last_used`, `ApiToken.revision`, `ApiToken.token/channel`, `ApiToken.Stream`, `CredentialVersion.Token`, `CredentialVersion.generation`, `CredentialVersion.digest`, `CredentialVersion.suffix`, `CredentialVersion.created`, `CredentialVersion.valid_until`.
- [X] T006 Add indexed history, snapshot and aggregate records in `zerver/models/api_tokens.py` per data-model.md `Activity.Realm`, `Activity.request`, `Activity.token`, `Activity.time`, `Activity.actor or app/system attribution`, `Activity.IP`, `Activity.operation`, `Activity.safe change details`, `Activity.UTC hour`, `Departure.Realm`, `Departure.deactivated profile`, `Departure.name`, `Departure.kind`, `Departure.deletion deadline`, `Reporting and notices.Realm/day counters`, `Reporting and notices.approval duration sum/count`, `Reporting and notices.grant`, `Reporting and notices.expiry`, `Reporting and notices.offset`, `Reporting and notices.recipient`.
- [X] T007 Add consent records and deadline indexes in `zerver/models/api_tokens.py` per data-model.md `Connection.token`, `Connection.requester`, `Connection.approver`, `Connection.app proof digest`, `ConnectionRequest.Realm`, `ConnectionRequest.proof digest`, `ConnectionRequest.bound requester`, `ConnectionRequest.existing connection`, `ConnectionRequest.normalized proposed terms`, `ConnectionRequest.timezone`, `ConnectionRequest.destination`, `ConnectionRequest.revision`, `ConnectionRequest.confirmed revision`, `ConnectionRequest.state`, `ConnectionRequest.created`, `ConnectionRequest.deadline`, `ConnectionRequest.decision time`, `ConnectionRequest.reviewer`, `ConnectionRequest.resulting grant`, `ConnectionRequest.encrypted claim`.
- [X] T008 Add scheduled work constraints and due indexes in `zerver/models/api_tokens.py` per data-model.md `Rotation.token`, `Rotation.interval`, `Rotation.approved HTTPS URL`, `Rotation.encrypted signing key`, `Rotation.next_due`, `Rotation.configuration revision`, `Delivery.token`, `Delivery.generation`, `Delivery.destination revision`, `Delivery.encrypted payload`, `Delivery.attempt count`, `Delivery.next attempt`, `Delivery.lease`, `Delivery.terminal outcome`, `Delivery.alert marker`.
- [X] T009 Export records in `zerver/models/__init__.py`, generate additive migrations with `manage.py makemigrations zerver` under `zerver/migrations/`, initialize policy for existing and new realms and verify forward migration preserves keys.
- [X] T010 Implement ordered locks, realm and revision checks, role and switch guards, lifecycle recording, atomic counter updates and invalidation of versions, claims and work in `zerver/actions/api_tokens.py`.
- [X] T011 Establish session-only CSRF management, sensitive parameter redaction, no-store responses and contract errors in `zerver/views/api_tokens.py` and `zerver/lib/request.py`. Carry grant and generation IDs in RequestNotes.

**Checkpoint** Apply schema before consumers. Keep public routes closed until their enforcement and tests land.

## Phase 3: US1 — Give each integration limited access (P1, MVP)

**Goal** Issue and withdraw personal and owned-bot access independently.
**Independent test** Run SC-01/02 with two project channels and a bot webhook. Verify complete allowed results, zero unrelated data and unaffected bot and legacy clients after withdrawal.

### Tests

- [ ] T012 [P] [US1] Cover Grants CRUD, current, rotate, disclosure, errors, date boundaries, concurrent caps and switch behavior in `zerver/tests/test_api_tokens.py`.
- [ ] T013 [P] [US1] Exercise every FR-05 mapping, combined actions, wrong realm/identity, bot attribution, restricted-empty, nested reads, files and write boundaries in `zerver/tests/test_api_token_scopes.py`.
- [ ] T014 [P] [US1] Cover persisted, buffered and held polls across permission loss, channel removal, revocation and idle expiry in `zerver/tests/test_event_queue.py`.
- [ ] T015 [P] [US1] Cover personal and bot forms, policy dates, one-time downloads and lost-secret replacement in `web/tests/settings_api_tokens.test.cjs`.

### Implementation

- [X] T016 [US1] Implement FR-02/03 validation, expiry arithmetic, concurrent capacity checks, digest issuance, amendments, manual rotation with bounded overlap and revocation in `zerver/actions/api_tokens.py`.
- [X] T017 [US1] Wire password changes, resets and individual and bulk deactivation to atomic actor invalidation and pre-deletion snapshots in `zerver/actions/user_settings.py` and `zerver/actions/users.py`.
- [X] T018 [US1] Resolve scoped Basic and webhook credentials before legacy validation in `zerver/decorator.py`. Preserve account checks, enforce fresh versions and default-deny combined scopes via `zerver/lib/api_token_scopes.py`, exempting only current-grant inspection from scope requirements.
- [X] T019 [US1] Implement shared actor and channel intersection in `zerver/lib/api_token_scopes.py`, excluding DMs under restrictions and preserving restricted-empty after stream deletion.
- [X] T020 [P] [US1] Apply predicates before search, pagination, counts, matches and single reads in `zerver/views/message_fetch.py` and `zerver/lib/narrow.py`. Filter topics, subscribers and nested channel data in `zerver/views/streams.py`.
- [X] T021 [US1] Check resolved webhook sends, reaction parents, edits, deletes, both move endpoints and subscription batches in `zerver/actions/message_send.py`, `zerver/views/reactions.py`, `zerver/views/message_edit.py` and `zerver/views/streams.py`. Block restricted creation and preserve actor audits and receipts.
- [X] T022 [P] [US1] Bind tusd callbacks to original realm and authorize uploads, permitted attachment references, previews and redirects before bytes in `zerver/views/upload.py` and `zerver/lib/upload/__init__.py`.
- [ ] T023 [P] [US1] Filter registration state and events in `zerver/lib/events.py`, persist grant/version in `zerver/tornado/descriptors.py` and revalidate before dequeue and held responses in `zerver/tornado/event_queue.py` and `zerver/tornado/handlers.py`. Wake on reductions and deadlines and require fresh registration.
- [X] T024 [US1] Expose current, list, create, edit, delete and manual rotate in `zerver/views/api_tokens.py` and `zproject/urls.py` with participant visibility, suffix-only lists and one-time responses.
- [X] T025 [US1] Register Personal settings in `web/src/settings_sections.ts` and `web/src/settings_panel_menu.ts`. Build translated forms, restricted-empty display, local zuliprc generation, Copy, edit, rotate and revoke in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs`.

## Phase 4: US2 — Connect an app with informed consent (P1)

**Goal** Connect directly or through review while preserving acting identity.
**Independent test** Run SC-03 from a signed-out browser. Verify one-action consent, one winning claim, revised review and notifications, decline, timeout and an upgrade retaining the credential.

### Tests

- [ ] T026 [P] [US2] Exercise every App handoff and confirm route, proof isolation, competing binds, claims and decisions, stale reviews, reviewer authority, delegated changes and upgrade continuity in `zerver/tests/test_token_requests.py`.
- [ ] T027 [P] [US2] Cover signed-out return, unavailable terms, refresh, attribution and both participant lists in `web/tests/token_requests.test.cjs`.

### Implementation

- [X] T028 [US2] Implement proposal, proof generation, first eligible binding, deadline, edit, reconfirmation, decline and locked approval with encrypted single claim in `zerver/actions/token_requests.py`. Recheck capacity, policy and reviewer rights.
- [X] T029 [US2] Implement serialized polling, durable app proof, additions-only actor-approved upgrades and stale base rejection in `zerver/actions/token_requests.py`. Gate requester expansions and delegated replacement display on actor confirmation and cascade disconnect in `zerver/actions/api_tokens.py`.
- [X] T030 [US2] Register proposal, detail, review list, bind, edit, decide, poll and confirm in `zerver/views/token_requests.py` and `zproject/urls.py`. Rate-limit anonymous and proof calls, conceal private metadata and keep proofs out of links.
- [X] T031 [US2] Send Notification Bot review links to every approver and outcomes to requesters, publish authorized invalidations after commit in `zerver/actions/token_requests.py` and handle refresh in `web/src/server_events_dispatch.js`.
- [X] T032 [US2] Implement realm login return and automatic POST binding, translated terms, Needs approval, Connect, Ask an administrator, decline and revision-aware review in `web/src/token_requests.ts` and `web/templates/settings/token_requests.hbs`. Show proposed destinations without activating delivery.
- [X] T033 [US2] Register Organization Requests and participant Connected apps in `web/src/settings_sections.ts` and `web/src/settings_api_tokens.ts`, including approver identity, expiry override, confirmations and disconnect.

## Phase 5: US4 — Oversee access and offboard users (P1)

**Goal** Give administrators control and time-limited history.
**Independent test** Run SC-05 with two profiles. Identify all affected integrations within five minutes, verify unrelated access survives and check history deletion against the controlled clock.

### Tests

- [ ] T034 [P] [US4] Test policy, list, activity and departure contracts, role boundaries, account resets, bulk departure, requester-only departure and retention in `zerver/tests/test_api_token_activity.py`.
- [ ] T035 [P] [US4] Verify notice recipients, placeholder receipts, expiry edits, sampling boundaries, deduplication and FR-19 denominators in `zerver/tests/test_api_token_jobs.py`.

### Implementation

- [X] T036 [US4] Add realm policy GET/PATCH, admin inspection and revocation, cursor activity by grant, organization and profile and admin-only departure routes in `zerver/views/api_tokens.py` and `zproject/urls.py`. Apply read-time retention and owner-only approval policy edits.
- [X] T037 [US4] Count authenticated legacy and scoped traffic before sampling in `zerver/decorator.py`, coalesce last use and hourly samples in `zerver/actions/api_tokens.py` and expose plan metrics from aggregates in `zerver/management/commands/report_api_tokens.py`.
- [X] T038 [US4] Schedule indexed locked minute batches in `zerver/management/commands/process_api_tokens.py` using zulip::cron in `puppet/zulip/manifests/app_frontend_once.pp`. Expire proposals and versions, retain expired grant metadata and enforce model cleanup deadlines.
- [X] T039 [US4] Enqueue creation and approval receipts after commit in `zerver/actions/api_tokens.py`. Implement ID-only reminder jobs with current recipient and expiry rechecks in `zerver/worker/api_tokens.py` and placeholder terms in `templates/zerver/emails/api_token.txt` and `templates/zerver/emails/api_token.html`, leaving digests unchanged.
- [X] T040 [US4] Add translated policy controls, organization grant management and paged Activity to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs`. Integrate profile activity and admin departure summaries in `web/src/user_profile.ts`.

## Phase 6: US3 — Rotate without downtime (P2)

**Goal** Deliver approved replacements reliably within the overlap.
**Independent test** Run SC-04 across 100 cycles. Check ten-minute starts, uninterrupted switching, fixed deadlines, six failed attempts yielding one alert and cancellation on revoke.

### Tests

- [ ] T041 [P] [US3] Test sample and live Delivery contracts, signatures, private routes, redirects, time and response bounds and redaction in `zerver/tests/test_api_token_delivery.py`.
- [ ] T042 [P] [US3] Test schedule and edit races, delegated activation, restart, duplicate jobs, retry timing, overlap, disablement, password reset and departure mid-cycle in `zerver/tests/test_api_token_rotation.py`.

### Implementation

- [X] T043 [US3] Extend `zerver/actions/api_tokens.py` and `zerver/actions/token_requests.py` for interval selection, actor-approved destinations, revision cancellation, one-time signing key activation or app claim and delegated delivery to approved recipients.
- [X] T044 [US3] Implement contract JSON and timestamped HMAC, stable delivery IDs, dummy samples and bounded sanitized responses in `zerver/lib/api_token_delivery.py`. Use OutgoingSession without transport retries, Smokescreen and explicit per-hop operator policy in `zproject/default_settings.py`.
- [X] T045 [US3] Claim due rotations in `zerver/management/commands/process_api_tokens.py`, atomically rotate and persist encrypted replacement and fixed overlap in `zerver/actions/api_tokens.py`. Dispatch IDs only.
- [X] T046 [US3] Lease deliveries in `zerver/worker/api_tokens.py`, recheck switch, grant, version and destination before each send, follow contract retry offsets, record attempts, wipe terminal payloads, count cycles once and DM contact once on exhaustion.
- [X] T047 [US3] Wire test POST, creation, amendment, confirmation, claim and schedule responses in `zerver/views/api_tokens.py`, `zerver/views/token_requests.py` and `zproject/urls.py`.
- [X] T048 [US3] Add interval and destination controls to issuance, editing and consent in `web/src/settings_api_tokens.ts` and `web/src/token_requests.ts`. Render test results as text and signing keys once in `web/templates/settings/api_tokens.hbs`.

## Phase 7: Polish & cross-cutting concerns

- [ ] T049 [P] Complete browser coverage in `web/e2e-tests/settings.test.ts` across roles, mobile handoff, rotation and offboarding. Check translated layouts, keyboard and both themes per `.claude/rules/ui-testing.md`.
- [X] T050 [P] Verify cumulative OpenAPI examples and double-entry changes in `zerver/openapi/zulip.yaml` and `version.py`. Document client flows, signatures and compatibility in `api_docs/api-tokens.md`.
- [X] T051 Follow `docs/documentation/helpcenter.md` for `starlight_help/src/content/docs/api-tokens.md`. At GA label the legacy option Full access key in `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs` and recommend scoped integrations in `api_docs/api-tokens.md`.
- [ ] T052 Run all commands and SC-01–06 in `specs/001-api-tokens-apps/quickstart.md`. Compare query counts and event latency at capacity, check leakage, regeneration and login compatibility and record results before rollout.
- [X] T053 Document security and migration review, key setup, egress, worker readiness, staged 2027 milestones and disablement rollback preserving revocations in `docs/production/api-tokens.md`. Exercise schema-first deployment and rollback per `specs/001-api-tokens-apps/plan.md`.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US4 → US3 → final validation. US4 uses US2 participant history. US3 uses US2 consent and US4 scheduling. Fixtures let each story run its acceptance check without later stories. Repeat departure checks during automatic overlap in US3.

Within each story write the listed tests first, then services, routes and UI. Include matching OpenAPI entries, feature level and double-entry changelog with each API change following `.claude/rules/api-changelog.md`. Run focused tests and lint before each coherent commit. T050 checks the combined result.

## Parallel examples

- US1 runs T012–T015 together. After T019 run T020, T022 and T023 together. Serialize T021 after T020 for shared stream views.
- US2 runs T026 alongside T027.
- US4 runs T034 alongside T035.
- US3 runs T041 alongside T042.
- Run T049 with T050, then T051 after T050 for shared API documentation.

## Implementation strategy

Validate US1 first as an internal MVP with manual replacement. Add consent and oversight in P1 order before activating P2 delivery. Keep incomplete flows unavailable outside the development environment. Use the plan milestones for release and keep GA wording separate from beta. External client updates are optional conveniences.

## Implementation verification

The additive migration applied to the development database and the migration
drift check found no changes. The combined Django run passed 180 tests.
A subsequent 13-test run included two additional cases for retry exhaustion
and schema-preserving rollback. The controlled clock covered 100 daily
rotations on a 365-day grant. Mock delivery confirmed stable retries, one
failure alert and payload cleanup. The rollback test verified legacy Basic
access during disablement and persistent revocation after re-enabling.

The Node suite, settings and token browser tests, TypeScript and mypy passed.
Changed-file lint passed with type checks run separately and gitlint omitted
because upstream/main was unavailable. OpenAPI tests passed. ZF-8e51f5
reserves the feature level for merge tooling. Realm policy uses a separate
table and delivery requires operator approval of each exact destination.

Unchecked items retain outstanding coverage or implementation work. Held
polls revalidate on response, but immediate wakeup on a reduction or deadline
has not been established. The simulated rotation run does not measure live
scheduler latency. Human timing, capacity races, external HTTPS delivery,
live client compatibility and the full visual matrix remain unverified.
