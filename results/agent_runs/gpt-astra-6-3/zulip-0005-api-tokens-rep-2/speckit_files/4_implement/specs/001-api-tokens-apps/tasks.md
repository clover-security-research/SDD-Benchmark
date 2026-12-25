# Tasks: API Tokens & Connected Apps

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/api.md), [validation guide](quickstart.md).

**Format** Sequential IDs in execution order. [P] indicates independent work within the stated group. Paths start at repository root. Story numbers retain specification order even when priorities differ. Write mandatory scenario tests first and include them with the corresponding implementation. For each API increment update operation IDs, examples and Changes in `zerver/openapi/zulip.yaml` and generate the matching unmerged entry with `tools/create-api-changelog` before completing the increment.

**Model citation key** [data-model.md](data-model.md) uses prose. Below, snake_case names identify the corresponding phrases in each paragraph. TokenStream denotes unique membership rows, PendingChange denotes versioned sponsored changes, DeliveryConfig denotes delivery configuration, Inventory denotes the deactivation snapshot, Notification denotes unique send keys and Metric denotes realm/day aggregates. These are logical names for planning.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Inventory key consumers from `zerver/decorator.py`, `zproject/urls.py` and `zerver/models/users.py` in a method/subaction coverage table in `zerver/tests/test_api_tokens.py` including webhook and legacy baselines.
- [X] T002 [P] Prepare two-realm, bot, guest, reviewer and private conversation fixtures in `zerver/tests/api_token_fixtures.py` per quickstart.md.
- [X] T003 [P] Map schema, enforcement, worker and control deployment gates and rollback to the existing provisioned services in `docs/subsystems/api-tokens.md` following research.md.

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T004 Add the operator switch in `zproject/default_settings.py` and realm policy in `zerver/models/realms.py` with system group configuration and staged backfill in `zerver/migrations/` per data-model.md §Policy and grants (Realm.creation_group, Realm.review_group, Realm.lifetime_ceiling, Server.enabled).
- [X] T005 Define grants and membership in `zerver/models/api_tokens.py` per data-model.md §Policy and grants (ApiToken.realm, ApiToken.acting_user, ApiToken.kind, ApiToken.name, ApiToken.scopes, ApiToken.restricted, ApiToken.issued_at, ApiToken.expires_at, ApiToken.revoked_at, ApiToken.last_used_minute, ApiToken.revision, ApiToken.next_rotation_at, TokenStream.token, TokenStream.stream). Index expiry and schedule scans.
- [X] T006 Add indexed credential storage to `zerver/models/api_tokens.py` per data-model.md §Policy and grants (Credential.token, Credential.generation, Credential.digest, Credential.last_four, Credential.valid_until). Export models in `zerver/models/__init__.py` and generate additive migrations in `zerver/migrations/`.
- [X] T007 Add shared history, snapshot, send deduplication and counters in `zerver/models/api_tokens.py` with migrations in `zerver/migrations/` per data-model.md §Delivery, activity and retention (Activity.token, Activity.utc_hour, Activity.timestamp, Activity.actor, Activity.source_ip, Activity.operation, Activity.outcome, Inventory.user, Inventory.name, Inventory.owner, Inventory.expires_at, Notification.token, Notification.expiry_version, Notification.recipient, Notification.milestone, Metric.realm, Metric.day, Metric.counts). Include hourly uniqueness.
- [X] T008 [P] Implement primary database lookup, secure issuance with collision retry, immutable grant context and common policy/term checks in `zerver/lib/api_tokens.py` including realm consistency, beta exclusion, ownership, scope vocabulary, time zone conversion and original-issuance cap.
- [X] T009 [P] Implement lifecycle recording, hourly upsert, monotonic minute updates and independent aggregate increments in `zerver/lib/api_token_activity.py` without sensitive labels.
- [X] T010 [P] Filter query keys, headers, proof, configuration and payloads across proxy templates in `puppet/zulip/templates/`, `zerver/lib/request.py`, error reporting and webhook logs. Assert redaction in `zerver/tests/test_api_tokens.py`.
- [X] T011 Centralize account-first locks, capacity, current revisions, revocation, inventory snapshot and post-commit invalidation in `zerver/actions/api_tokens.py`. Wire password reset/change, deferred saves and human/bot deactivation in `zerver/actions/user_settings.py` and `zerver/actions/users.py` before enabling issuance.

**Checkpoint** Verify migrations on existing and new realms and keep issuance inaccessible until enforcement is complete.

## Phase 3: User Story 1 - Limit a script or bot (P1, MVP)

**Goal and independent test** Create a dated two-channel reader and a builds-only bot alongside a legacy client. Verify live and historical isolation, sender identity, one-time configuration and independent termination.

- [ ] T012 [P] [US1] Test Basic, webhook, current grant, list/create/edit/delete, CSRF, cache headers, contract errors, concurrent limits, policy, date boundaries, lost responses and legacy independence in `zerver/tests/test_api_tokens.py`.
- [ ] T013 [P] [US1] Cover search, matches, counts, broad filters, empty sets, channel identity and cross-channel mutations in `zerver/tests/test_message_fetch.py` and webhook attribution in `zerver/tests/test_webhooks_common.py`.
- [ ] T014 [P] [US1] Exercise local and remote attachment reads and upload reuse against current visibility in `zerver/tests/test_upload.py`.
- [ ] T015 [P] [US1] Test snapshot, replay, restored queues, waiting handlers and permission changes in `zerver/tests/test_events.py` and `zerver/tests/test_event_queue.py`.
- [X] T016 [US1] Resolve all key transports before legacy validation in `zerver/decorator.py`, propagate RequestNotes in `zerver/lib/request.py` and enforce the T001 matrix in `zerver/lib/api_tokens.py`. Count authenticated traffic before sampling. Deny unmapped and indirect credential operations and preserve normal actor checks.
- [X] T017 [P] [US1] Intersect mandatory channel IDs before matching, pagination and counts in `zerver/lib/narrow.py` and `zerver/views/message_fetch.py`. Check single objects and exclude restricted DMs.
- [ ] T018 [P] [US1] Enforce actual subactions at final handlers under `zerver/views/` and `zerver/actions/` for sends including webhooks, reactions, edits, both move ends, deletion, channel creation/settings, subscriptions, topics, profiles, presence, roles, groups and organization operations. Exercise every FR-07 allow/deny pair in `zerver/tests/test_api_tokens.py`.
- [X] T019 [P] [US1] Recheck attachment visibility and send rights in `zerver/views/upload.py` and `zerver/lib/upload/` and proxy restricted storage responses without reusable redirects.
- [X] T020 [P] [US1] Filter initial state and replay in `zerver/lib/events.py`. Persist grant/generation ownership in `zerver/tornado/event_queue.py`, check descriptor access and enqueue, batch revalidate both return paths, wake on invalidation and enforce clock deadlines or require registration again.
- [X] T021 [US1] Implement locked personal and owned-bot issuance, metadata edits, active projections, revoke and placeholder configuration receipts in `zerver/actions/api_tokens.py` and `templates/zerver/emails/api_token_created.html`, `templates/zerver/emails/api_token_created.txt` and `templates/zerver/emails/api_token_created.subject.txt`. Record issuance and activity atomically.
- [X] T022 [US1] Expose current introspection and session-only CRUD per contracts/api.md in `zerver/views/api_tokens.py` and `zproject/urls.py` with explicit projections, no-store and one-time email/site/secret output. Document in `zerver/openapi/zulip.yaml`.
- [X] T023 [US1] Build localized Personal settings and owned bot controls in `web/src/settings_account.ts`, `web/src/settings_bots.ts`, `web/src/settings_api_tokens.ts`, `web/templates/settings/api_tokens.hbs` and `web/styles/settings.css`. Include scope, channel and expiry choices, Copy, local zuliprc, dialog clearing, suffix lists and revoke confirmation. Cover in `web/tests/settings_api_tokens.test.cjs`.

**Checkpoint** Run quickstart.md scenarios 1–2 and the legacy baseline before enabling this slice internally.

## Phase 4: User Story 2 - Connect and review an app (P1)

**Goal and independent test** Complete signed-out ordinary and sponsored handoffs. Check both lists, reviewer messages, stale terms, single claim and expansion without redisclosure.

- [ ] T024 [P] [US2] Test all browser handoff operations, anonymous throttles, proof/realm isolation, concurrent binding, edits, decisions, claims, deadlines, continuity and disconnect in `zerver/tests/test_app_requests.py`.
- [ ] T025 [P] [US2] Test login return, rights gaps, refreshed reviews and correct actor displays in `web/tests/app_requests.test.cjs`.
- [X] T026 [US2] Model proposal transitions and history in `zerver/models/api_tokens.py` per data-model.md §Applications and §Delivery, activity and retention (ConnectionRequest.realm, ConnectionRequest.handle_digest, ConnectionRequest.proof_digest, ConnectionRequest.requester, ConnectionRequest.proposed_grant, ConnectionRequest.destination, ConnectionRequest.revision, ConnectionRequest.created_at, ConnectionRequest.first_submission_at, ConnectionRequest.decision_at, ConnectionRequest.reviewer, ConnectionRequest.outcome, ConnectionRequest.target_connection, ConnectionRequest.target_revision, Activity.request).
- [X] T027 [US2] Add relations and terminal records in `zerver/models/api_tokens.py` and migrate in `zerver/migrations/` per data-model.md §Applications (Connection.token, Connection.requester, Connection.approver, Connection.initial_request, Connection.continuity_digest, Connection.claimed, PendingChange.target_connection, PendingChange.target_revision, PendingChange.acting_account, PendingChange.revision, PendingChange.terms, TerminalProof.digest, TerminalProof.status, TerminalProof.expires_at).
- [X] T028 [US2] Implement anonymous creation, independent handle and proof, one-time binding, proof edits, deadline checks, current review listing and secret-free refresh in `zerver/actions/app_requests.py`. Validate proposed destinations before display and defer delivery to US3.
- [X] T029 [US2] Serialize account/request/token decisions in `zerver/actions/app_requests.py`. Recompute displayed terms, eligibility, capacity and rights, support shortening and decline, reserve grants at approval, link history, record review counts and latency once and send reviewer links, requester outcomes and receipts after commit.
- [X] T030 [US2] Implement authorized claim, proof continuity, actor-bound expansion and sponsored edit consent in `zerver/actions/app_requests.py`. Extend `zerver/actions/api_tokens.py` for participant projections, immediate reductions, rename and disconnect with cascade and terminal polling.
- [X] T031 [US2] Route submit, open, list, decision, patch and claim per contracts/api.md in `zerver/views/api_tokens.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`. Apply realm/IP throttles, session CSRF, body-only proof and indistinguishable errors.
- [ ] T032 [US2] Preserve handoff through login and mobile browser routing in `web/src/hashchange.ts`. Build localized consent, gap labels, actor and term comparisons, Requests, decline, current revision reload and dual Connected apps lists in `web/src/app_requests.ts`, `web/src/settings_api_tokens.ts` and `web/templates/settings/app_requests.hbs`.

**Checkpoint** Run quickstart.md scenario 3 including a lost claim response.

## Phase 5: User Story 4 - Govern and retire integrations (P1)

**Goal and independent test** Compare two owners through password change, deactivation and reactivation. Verify admin inventory, Activity, selective revoke and immediate bilateral disconnect.

- [ ] T033 [P] [US4] Test realm settings permissions, filtered inventory, cursor Activity, administrator revoke-only rights, offboarding, reminders, aggregate counts and retention in `zerver/tests/test_api_token_governance.py`.
- [ ] T034 [P] [US4] Cover participant, reviewer, administrator and owner control visibility in `web/tests/api_token_governance.test.cjs`.
- [X] T035 [US4] Wire admin creation group and ceiling and owner reviewer settings through `zerver/views/realm.py` and `zerver/lib/events.py`. Expose authorized realm/user lists, inventory, revoke and newest-first Activity in `zerver/views/api_tokens.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`.
- [X] T036 [US4] Implement minute scans in `zerver/management/commands/process_api_tokens.py` and `puppet/zulip/templates/cron.template.erb` for distinct seven/one-day reminders, missed-window skipping, terminal proof, proposal, snapshot, revoked grant and sample cleanup. Preserve digests and independent aggregate history.
- [X] T037 [US4] Report realm creation counts, scoped traffic share, decided-review rate and submission latency in `zerver/lib/api_token_activity.py` and verify denominators after deletion.
- [X] T038 [US4] Add localized organization policy, admin inventory, profile reconnection details, shared Activity and selective revoke in `web/src/settings_api_tokens.ts`, `web/src/user_profile.ts` and `web/templates/settings/api_token_activity.hbs`.

**Checkpoint** Run quickstart.md scenario 5 for non-rotation cases. Confirm another account remains operational.

## Phase 6: User Story 3 - Rotate without interruption (P2)

**Goal and independent test** Use a controlled HTTPS store for synthetic, successful and exhausted deliveries. Verify continuous access, overlap cutoff and timely warning.

- [ ] T039 [P] [US3] Test rotation and test-delivery HTTP contracts, sponsored recipient restrictions, signatures, synthetic results, network policy and timeouts in `zerver/tests/test_api_token_delivery.py`.
- [ ] T040 [P] [US3] Test competing leases, repeated rotation, overdue work, unclaimed connections, cancellation, retries, exhaustion and generation counts with frozen clocks in `zerver/tests/test_api_token_rotation.py`.
- [X] T041 [US3] Add indexed storage in `zerver/models/api_tokens.py` and migrations in `zerver/migrations/` per data-model.md §Delivery, activity and retention (DeliveryConfig.token, DeliveryConfig.url, DeliveryConfig.revision, DeliveryConfig.signing_key, DeliveryConfig.interval_days, Delivery.token, Delivery.generation, Delivery.destination_revision, Delivery.replacement, Delivery.attempt_count, Delivery.due_at, Delivery.lease_expiry, Delivery.outcome, Notification.delivery, Notification.exhaustion).
- [X] T042 [P] [US3] Provision separate versioned AEAD keys and explicit internal store policy in `zproject/default_settings.py` and `puppet/zulip/manifests/`. Bind ciphertext to purpose, realm, token and version in `zerver/lib/api_token_crypto.py` and preserve manual fallback.
- [X] T043 [P] [US3] Implement the exact signed JSON contract and synthetic diagnostic projection in `zerver/lib/api_token_delivery.py` using `zerver/lib/outgoing_http.py`. Enforce approved origin/path, DNS, connected address, TLS, no redirects/userinfo/auth forwarding, total deadline and bounded sanitized responses on every attempt.
- [X] T044 [US3] Implement consent-aware enablement, signing key reveal, manual and scheduled replacement in `zerver/actions/api_tokens.py` and `zerver/actions/app_requests.py`. Apply data-model.md §Policy and grants (Credential.generation, Credential.valid_until, ApiToken.next_rotation_at) without extending expiry. Cancel obsolete jobs and erase payloads on termination or supersession.
- [X] T045 [US3] Extend `zerver/management/commands/process_api_tokens.py` for skip-locked leases, claim gating, recovery and ID-only dispatch. Register a dedicated consumer in `zerver/worker/api_token_delivery.py` and configure its queue and lag monitoring under `puppet/zulip/`.
- [X] T046 [US3] Revalidate authority, destination and generation immediately before sending in `zerver/worker/api_token_delivery.py`. Retry the same replacement at elapsed 5/15/35/70/120 minutes, erase terminal payloads, DM acting user once on exhaustion and record activity and scheduled success share per generation in `zerver/lib/api_token_activity.py`.
- [X] T047 [US3] Complete creation, proposal, edit, rotate and test_delivery endpoints in `zerver/views/api_tokens.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml` including pending changes and acting-only sponsored delivery.
- [X] T048 [US3] Add interval, approved destination, one-time secret dialogs, consent and synthetic test status to every applicable editor in `web/src/settings_api_tokens.ts`, `web/src/app_requests.ts` and `web/templates/settings/api_tokens.hbs`. Test clearing and recipient restrictions in `web/tests/settings_api_tokens.test.cjs`.

**Checkpoint** Run quickstart.md scenario 4 and repeat offboarding during overlap and queued retries.

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T049 [P] Document configuration, browser flow, recovery, signature freshness and delivery deduplication in `api_docs/api-keys.md` and `starlight_help/src/content/docs/api-tokens.md` following `docs/documentation/helpcenter.md`. Coordinate GA Full access key wording and scoped recommendations in `web/src/settings_account.ts` and `web/src/settings_bots.ts`.
- [ ] T050 [P] Automate browser journeys in `web/e2e-tests/api_tokens.test.ts` and run visual checks across keyboard, translations, widths and themes using `.claude/skills/visual-test/SKILL.md`.
- [ ] T051 [P] Benchmark indexed lookup, query counts, long-poll fanout and backlog against legacy traffic. Document ten-minute start and 130-minute warning monitoring, migration, security and API review gates and rollback rehearsal in `docs/subsystems/api-tokens.md`.
- [ ] T052 Run all commands and scenarios in `specs/001-api-tokens-apps/quickstart.md` plus new backend modules T024/T033/T039/T040. Verify OpenAPI double entries, Python/JS filtering, mobile, terminal, bot, webhook, login and regeneration with switch on/off. Record SC-01–05 trial results against `specs/001-api-tokens-apps/spec.md` before rollout.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US4 → US3 → Polish. US4 policy work can start after US1, but disconnect and inventory checks require US2. US3 uses US2 consent and US4 scanning. Run unmarked tasks in order. Join each parallel group before its dependent work. Integrate edits to shared files sequentially, including API documentation.

## Parallel examples by user story

- US1 pairs T012–T015, then T017–T020 after T016. Reserve message fetch and upload paths for T017 and T019.
- US2 pairs HTTP races T024 with browser state T025.
- US4 pairs lifecycle tests T033 with role display tests T034.
- US3 pairs T039 with T040, then T042 with T043 after storage.

## Implementation Strategy

Validate US1 as an internal MVP with shared offboarding protections. Add consent, governance and delivery incrementally, repeating previous checkpoints. Keep incomplete controls unavailable. Deploy schema before readers and workers and verify enforcement across every process before issuance. Follow plan.md milestones and disable scoped operations and invalidate queues on rollback while preserving records and legacy access.

## Local verification and remaining rollout evidence

- SC-01. The keyboard-driven browser journey created a token and verified one-time disclosure. The timed member study remains open.
- SC-02. Automated checks covered restricted message reads, direct-message denial, queue binding and local attachment access. The full transport and live permission-change matrix remains open.
- SC-03. HTTP handoff, stale decisions, single disclosure and terminal proof isolation passed. The twenty signed-out connection trials remain open.
- SC-04. Mocked delivery checked signatures, redirect rejection and retry reuse. The thirty-day controlled store trial remains open.
- SC-05. Inventory and reminder tests passed. The timed administrator study remains open.

A PostgreSQL temporary table with the credential indexes and 100,000 synthetic rows used an index scan for one digest lookup (0.036 ms execution in one local EXPLAIN ANALYZE). This excludes authentication, request handling and worker load. Comparative fanout and backlog measurements remain open.
