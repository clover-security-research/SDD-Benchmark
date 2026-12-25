# Tasks: API Tokens & Connected Apps

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/api.md) and [acceptance guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. New module names are proposed. [P] marks independent work within the indicated batch. For prose fields in data-model.md, citations use snake_case for the corresponding phrase in the named table row, splitting paired entities. Use the atomic transitions below that table for all writes.

Start each slice with failing coverage for its specified scenarios. Pair each API change with examples, feature level and both changelog entries via `tools/create-api-changelog` in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`. Run focused tests and lint before each coherent commit. Keep issuance disabled in deployment through enforcement and worker rollout.

## Phase 1: Setup

- [ ] T001 [P] Inventory direct key consumers, format checks and resolved method/parameter variants from zproject/urls.py, zerver/decorator.py and zerver/lib/utils.py in the coverage matrix in zerver/tests/test_api_token_routes.py.
- [ ] T002 [P] Build reusable two-realm fixtures, role and channel combinations, controlled clock and concurrent transaction helpers from quickstart.md in zerver/tests/api_token_helpers.py.

## Phase 2: Foundational prerequisites

- [ ] T003 Cover group defaults, guest exclusion, policy authority, shutdown races and disabled-mode revocation in zerver/tests/test_api_token_policy.py.
- [X] T004 Register API_TOKENS_ENABLED and shared enablement checks in zproject/default_settings.py and zerver/lib/api_tokens.py. Implement group settings and cap permissions in zerver/models/realms.py and zerver/views/realm.py per data-model.md `RealmPolicy.creation_group`, `RealmPolicy.review_group`, `RealmPolicy.maximum_days`.
- [X] T005 Define grants, indexes and account relations in zerver/models/api_tokens.py per data-model.md `ApiToken.id`, `ApiToken.realm`, `ApiToken.acting_user_profile`, `ApiToken.creator`, `ApiToken.name`, `ApiToken.scopes`, `ApiToken.restricted`, `ApiToken.issued_at`, `ApiToken.expires_at`, `ApiToken.revoked_at`, `ApiToken.revision`, `ApiToken.current_generation`, `ApiToken.last_used_minute`.
- [X] T006 Add channel and version constraints in zerver/models/api_tokens.py per data-model.md `TokenChannel.token`, `TokenChannel.stream`, `TokenVersion.token`, `TokenVersion.generation`, `TokenVersion.digest`, `TokenVersion.suffix`, `TokenVersion.activated_at`, `TokenVersion.valid_until`. Export in zerver/models/__init__.py and generate additive migrations in zerver/migrations/ without changing existing keys.
- [X] T007 Implement shared grant validation, UTC cutoff resolution including invalid local boundaries, prospective cap checks, ownership, account locks, reservation counts and revision checks in zerver/actions/api_tokens.py.
- [ ] T008 Implement atomic retirement and post-commit invalidation in zerver/actions/api_tokens.py. Wire password changes, resets and deactivation through zerver/actions/user_settings.py and zerver/actions/users.py. Prevent restoration on reactivation.
- [ ] T009 Enforce session and CSRF management boundaries, sensitive response no-store and request, exception, proxy and analytics redaction per contracts/api.md in zerver/decorator.py, zerver/middleware.py and puppet/zulip/templates/nginx/.

**Checkpoint** Verify additive migration on existing accounts and shutdown serialization before any story.

## Phase 3: User Story 1 - Give a contractor or bot limited access (P1, MVP)

**Goal** Issue usable human and bot grants with immediate limits.
**Independent test** Run SC-001/002 with A/B reporting, builds-only CI and full-key controls. Require working zuliprc, correct attribution and zero leaks through expiry or membership loss.

### Tests

- [ ] T010 [P] [US1] Test management and current-token contracts, one-time disclosure, last-slot races, expiry edits, invalid identities, key regeneration and webhook compatibility in zerver/tests/test_api_tokens.py.
- [ ] T011 [P] [US1] Complete the route matrix in zerver/tests/test_api_token_routes.py with all nine scopes, compound actions, hidden objects, bulk writes, both move directions, DM exclusion and default denial.
- [ ] T012 [P] [US1] Cover registration, replay, cross-token reuse, permission loss during pending polls and cutoff wakeups in zerver/tests/test_event_queue.py and zerver/tests/test_events.py.
- [ ] T013 [P] [US1] Cover uploader, direct URL, previews and mixed references on local and object storage in zerver/tests/test_upload.py.
- [ ] T014 [P] [US1] Test policy controls, empty selections, cutoff preview, Copy, local download and close-time clearing in web/tests/settings_api_tokens.test.cjs.

### Implementation

- [ ] T015 [US1] Dispatch prefixed secrets across Basic, key-only webhook and upload inputs in zerver/decorator.py and zerver/lib/utils.py. Validate live identity and version, preserve incorrect-key responses and attach immutable context to zerver/lib/request.py.
- [ ] T016 [US1] Enforce the resolved route matrix from contracts/api.md in zerver/lib/api_tokens.py and zerver/decorator.py alongside current permissions and rate limits. Deny credential administration and reserve scope-independent access for current-token inspection.
- [ ] T017 [P] [US1] Apply shared membership intersection before pagination, search and matches in zerver/lib/narrow.py and zerver/views/message_fetch.py. Filter single reads, counts and embedded metadata.
- [ ] T018 [P] [US1] Validate every target before sends, webhook posts, edits, moves, deletes, reactions and receipts in zerver/actions/message_send.py, zerver/actions/message_edit.py and zerver/views/message_flags.py. Preserve account attribution.
- [X] T019 [P] [US1] Restrict channel details, subscribers, topics, settings and subscription batches in zerver/views/streams.py and zerver/actions/streams.py. Block restricted creation and preserve empty restrictions.
- [X] T020 [P] [US1] Proxy scoped files and previews through current in-grant message reference checks in zerver/views/upload.py for both storage backends.
- [ ] T021 [US1] Filter initial state, replay and mixed events in zerver/lib/events.py. Persist credential and generation on ClientDescriptor in zerver/tornado/event_queue.py, verify queue ownership and batch rechecks off-loop at fetch and completion. Wake on changes and deadlines, discarding stale or failed reads.
- [X] T022 [US1] Implement locked issuance, version creation, safe listing, edits and revocation in zerver/actions/api_tokens.py. Expose current and personal token routes under both contract prefixes in zerver/views/api_tokens.py and zproject/urls.py with single disclosure.
- [ ] T023 [US1] Add creation, approval and lifetime policy controls to web/src/settings_org.ts and personal settings navigation to web/src/settings_account.ts and web/src/settings_bots.ts.
- [ ] T024 [US1] Build localized accessible forms and inventory in web/src/settings_api_tokens.ts, web/templates/settings/api_tokens.hbs and web/styles/settings.css with explicit powers, bot selection, channel limits, preset/custom expiry preview, suffix, edits, revoke and one-time Copy and zuliprc download.
- [ ] T025 [US1] Document setup, limits, loss recovery and compatibility in api_docs/api-keys.md and starlight_help/src/content/docs/api-tokens.md. Verify SC-001/002 and legacy client cases from specs/001-api-tokens-apps/quickstart.md.

## Phase 4: User Story 2 - Connect an app with informed consent (P1)

**Goal** Bind app access to the exact reviewed grant and acting account.
**Independent test** Run SC-003 with self and reviewer-only channels. Require one-click self-consent, correct sponsor, one winning claim and unchanged identity after expansion.

### Tests

- [ ] T026 [P] [US2] Exercise every handshake and participant route, error code, throttling, privacy, stale revisions, claim races, abandoned reservations, expansion and disconnect in zerver/tests/test_connections.py.
- [ ] T027 [P] [US2] Test mobile handoff, masking, live revisions, reviewer links and participant controls in web/tests/connected_apps.test.cjs.

### Implementation

- [X] T028 [US2] Add connection relations in zerver/models/api_tokens.py per data-model.md `Connection.id`, `Connection.token`, `Connection.requester`, `Connection.approver`, `Connection.approved_recipient_reference`.
- [X] T029 [US2] Add indexed proposals in zerver/models/api_tokens.py and migrate in zerver/migrations/ per data-model.md `ConnectionRequest.realm`, `ConnectionRequest.id`, `ConnectionRequest.polling_proof_digest`, `ConnectionRequest.bound_requester`, `ConnectionRequest.proposed_fields`, `ConnectionRequest.channel_ids`, `ConnectionRequest.existing_connection`, `ConnectionRequest.base_revision`, `ConnectionRequest.proposal_revision`, `ConnectionRequest.created_at`, `ConnectionRequest.deadline`, `ConnectionRequest.status`, `ConnectionRequest.decision_actor`, `ConnectionRequest.decision_time`, `ConnectionRequest.approved_token`.
- [X] T030 [US2] Implement realm-specific submission, public link, eligible first binding, proof-only revisions and fixed deadline in zerver/actions/connections.py. Verify existing secret and base revision for expansion.
- [ ] T031 [US2] Lock decisions in zerver/actions/connections.py, recheck every power and reviewer, allow shortening and decline, reserve capacity and apply holder-approved expansion once. Stage delegated widening, extension and recipient changes for fresh consent.
- [X] T032 [US2] Implement transactional first-claim generation, terminal polling, timeout release and invalidation in zerver/actions/connections.py. Preserve existing versions and expiry on expansion and avoid redisclosure.
- [ ] T033 [US2] Expose typed handshake, review and participant inventory routes in zerver/views/connections.py and zproject/urls.py with contract limits, statuses and masking. Authorize rename and disconnect in zerver/actions/api_tokens.py with immediate linked deletion and requester-only departure protection.
- [ ] T034 [US2] Send Notification Bot links to all approvers and outcome DMs to requester in zerver/actions/connections.py. Publish safe participant refreshes after commit and invalidate stale views in web/src/server_events_dispatch.ts.
- [ ] T035 [US2] Implement sign-in return, automatic binding, localized grant summary and diff, Needs approval, Requests and both Connected apps lists in web/src/connected_apps.ts and web/templates/settings/connected_apps.hbs. Show acting identity, attribution and reviewed recipient.
- [ ] T036 [US2] Document proposal, polling, lost responses and sponsorship in api_docs/connected-apps.md and starlight_help/src/content/docs/connected-apps.md. Run SC-003 from specs/001-api-tokens-apps/quickstart.md.

## Phase 5: User Story 3 - Control access during staff changes (P1)

**Goal** Support inventory, immediate shutdown and limited handoff.
**Independent test** Run SC-005 on two holders. Identify affected integrations in under five minutes, deny next use and preserve unrelated grants.

### Tests

- [ ] T037 [P] [US3] Test realm and profile contracts, pagination, disabled revocation, sampled activity, retention, notices, metrics and departure races in zerver/tests/test_api_token_activity.py.
- [X] T038 [P] [US3] Test administrative visibility, revocation and inactive profile summaries in web/tests/api_token_activity.test.cjs.

### Implementation

- [X] T039 [US3] Add indexed lifecycle records in zerver/models/api_tokens.py per data-model.md `Activity.realm`, `Activity.request`, `Activity.token`, `Activity.operation`, `Activity.actor`, `Activity.timestamp`, `Activity.source_ip`, `Activity.safe_outcome`, `Activity.use_hour`.
- [X] T040 [US3] Add notice and independent summary storage in zerver/models/api_tokens.py and migrate in zerver/migrations/ per data-model.md `Reminder.token`, `Reminder.expiry`, `Reminder.milestone`, `Reminder.recipient`, `Handoff.affected_names`, `Handoff.responsible_people`, `Handoff.purge_deadline`.
- [ ] T041 [US3] Record FR-022 lifecycle transitions in zerver/actions/api_tokens.py and zerver/actions/connections.py. Capture authenticated usage before sampling in zerver/decorator.py with conditional minute updates and separate audit attribution. Aggregate realm creation, traffic share, decision rate and elapsed time in zerver/lib/api_token_metrics.py.
- [X] T042 [US3] Snapshot handoff before deactivation in zerver/actions/users.py. Cascade disconnected history immediately and implement retirement, reservation release and 30/90-day cleanup in zerver/actions/api_tokens.py.
- [X] T043 [US3] Send post-commit creation and approval receipts with blank-key setup and deduplicated crossed-milestone reminders in zerver/lib/api_token_email.py and templates/zerver/emails/api_token.html. Resolve current recipients including bot owners and leave digests unchanged.
- [X] T044 [US3] Run cleanup and reminders independently in a supervised minute loop in zerver/management/commands/process_api_tokens.py and puppet/zulip/templates/supervisor/zulip.conf.template.erb for Cloud and Server.
- [X] T045 [US3] Add admin and owner inventory, account filtering, cursor activity, inactive handoff and realm revocation in zerver/views/api_tokens.py and zproject/urls.py. Exclude inactive grants from live lists.
- [ ] T046 [US3] Integrate organization inventory and profile Activity with live revocation updates in web/src/settings_api_tokens.ts and web/src/user_profile.ts. Document offboarding in starlight_help/src/content/docs/api-tokens.md and run SC-005 in specs/001-api-tokens-apps/quickstart.md.

## Phase 6: User Story 4 - Rotate without interruption (P2)

**Goal** Deliver replacements safely and recover from failure.
**Independent test** Run SC-004 with a controlled receiver for 30 daily rotations, cutoff checks, six failed attempts and mid-retry revocation.

### Tests

- [ ] T047 [P] [US4] Test manual, scheduled, draft and active delivery contracts, signatures, redirect policy, timeouts, overlap, lease recovery, retries, cancellation and delegated recipients in zerver/tests/test_api_token_rotation.py.
- [ ] T048 [P] [US4] Test interval validation, holder consent, signing key disclosure, sanitized results and recovery controls in web/tests/api_token_rotation.test.cjs.

### Implementation

- [X] T049 [US4] Add scheduling fields in zerver/models/api_tokens.py per data-model.md `RotationConfig.token`, `RotationConfig.protected_destination`, `RotationConfig.encrypted_signing_key`, `RotationConfig.key_id`, `RotationConfig.approved_revision`, `RotationConfig.interval`, `RotationConfig.next_due`.
- [X] T050 [US4] Add indexed jobs in zerver/models/api_tokens.py and migrate in zerver/migrations/ per data-model.md `Delivery.token`, `Delivery.generation`, `Delivery.encrypted_payload`, `Delivery.cutoff`, `Delivery.attempts`, `Delivery.next_attempt`, `Delivery.lease`, `Delivery.terminal_state`, `Delivery.sanitized_status`.
- [X] T051 [US4] Configure deployment-managed authenticated encryption, key IDs, rewrapping and internal destination policy in zproject/default_settings.py and zerver/lib/api_token_delivery.py.
- [X] T052 [US4] Implement locked manual and scheduled replacement in zerver/actions/api_tokens.py, preserving lifetime, bounding predecessor overlap, retiring older generations and cancelling stale work. Require approved recipient setup for apps and disclose activation material once through issuance or claim in zerver/actions/connections.py.
- [ ] T053 [US4] Implement exact signed JSON and inert tests in zerver/lib/api_token_delivery.py using OutgoingSession, certificate and per-hop egress checks, contract redirect restrictions, total deadline and bounded sanitized response handling.
- [X] T054 [US4] Claim due rows with skip-locked recoverable leases in zerver/management/commands/process_api_tokens.py. Enqueue IDs after commit and register zerver/worker/api_token_delivery.py with puppet/zulip/templates/supervisor/zulip.conf.template.erb.
- [ ] T055 [US4] Revalidate generation, destination, enablement and lifetime before each attempt in zerver/worker/api_token_delivery.py. Deduplicate, refresh signatures, follow contract retries without rollback, erase terminal ciphertext, record activity and distinct real outcomes, and DM holder on exhaustion.
- [ ] T056 [US4] Wire draft and existing tests, configuration, rotation and participant authority through zerver/views/api_tokens.py and zproject/urls.py. Add controls wherever destinations appear in web/src/settings_api_tokens.ts and web/src/connected_apps.ts including holder review and safe results.
- [ ] T057 [US4] Document receiver freshness, idempotency, ordering and recovery in api_docs/connected-apps.md and starlight_help/src/content/docs/api-tokens.md. Run SC-004 from specs/001-api-tokens-apps/quickstart.md.

## Phase 7: Polish and cross-cutting concerns

- [ ] T058 [P] Measure query counts, busy queue latency, due lag and attempt duration in zerver/tests/test_api_tokens.py and zerver/tests/test_event_queue.py. Verify aggregate denominators against known traffic including retries and tests.
- [ ] T059 [P] Exercise mobile handoff, keyboard focus, narrow layouts, long translations and themes in web/e2e-tests/api_tokens.test.ts. Apply GA Full access key labels in web/src/settings_account.ts and web/src/settings_bots.ts and recommend scoped integrations in api_docs/api-keys.md.
- [X] T060 [P] Document operator configuration, staged rollout, key ring, monitoring, disablement, queue invalidation, draining and safe resume in docs/production/api-tokens.md using the release targets in specs/001-api-tokens-apps/plan.md.
- [ ] T061 Run all suites and SC-001 through SC-006 in specs/001-api-tokens-apps/quickstart.md including new modules, OpenAPI, Node, Puppeteer, visual review and lint. Verify disabled and resumed operation on Cloud and Server before release.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US2 uses US1 enforcement. US3 integrates both issuance paths. US4 uses consent, lifecycle records and the supervised loop. Manual issuance and self-consent are independently demonstrable before automated delivery. Defer rotation controls and activation until US4 and reject unsupported rotation fields until then.

Within each story run tests first, then storage, actions, endpoints and UI in order. Serialize migrations and API changelog updates. Parallel batches start only after preceding prerequisites.

## Parallel examples by story

- US1 — T010–T014 cover separate suites. After T016 run T017–T020 together.
- US2 — T026 and T027 cover handshake and browser behavior independently.
- US3 — T037 and T038 cover lifecycle and profile behavior independently.
- US4 — T047 and T048 cover delivery and settings independently.
- After US4 run T058–T060 together before T061.

## Implementation strategy

Demonstrate US1 in isolation as the MVP. Validate each subsequent story against its fixtures before integrating the next. Keep the MVP internal until the remaining P1 controls and release checks pass. Deploy schema, compatible readers, workers and UI in that order. Enable issuance only after all serving processes enforce grants.
