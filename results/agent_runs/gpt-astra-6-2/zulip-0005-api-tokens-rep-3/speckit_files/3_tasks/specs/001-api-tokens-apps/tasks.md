---
description: "Implementation tasks for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

Use [spec.md](spec.md) for acceptance criteria, [plan.md](plan.md) and [research.md](research.md) for implementation decisions, [data-model.md](data-model.md) for invariants, [contracts/api.md](contracts/api.md) for wire behavior and [quickstart.md](quickstart.md) for verification. Paths in tasks are repository-relative. Field citations use the entity and field descriptions in the data model's table. New module and migration names below are proposed for this checkout.

## Phase 1 — Setup

- [ ] T001 Provision using `tools/provision`, check the PostgreSQL migration head, and establish the legacy Basic, webhook and event baseline using the focused suites in `specs/001-api-tokens-apps/quickstart.md`.

## Phase 2 — Shared credential foundation

- [ ] T002 Implement credential storage in `zerver/models/api_tokens.py` and export it in `zerver/models/__init__.py`. Implement [data-model.md](data-model.md) fields Scoped token.ID, Scoped token.realm, Scoped token.acting UserProfile, Scoped token.name, Scoped token.scope set, Scoped token.channel-restricted boolean, Scoped token.consented expiry ceiling, Scoped token.effective expiry, Scoped token.created/revoked/last-used times, Scoped token.rotation interval, Scoped token.next due time, Token channel.token/stream pair, Credential generation.Token, Credential generation.generation, Credential generation.digest, Credential generation.display suffix, Credential generation.activation and Credential generation.acceptance deadline with the specified relationships and indexes.
- [ ] T003 Define shared lifecycle storage in `zerver/models/api_tokens.py` per [data-model.md](data-model.md) fields Connection.token, Connection.requester, Connection.approver, Connection.approval time, Connection.consented terms, Proposal.public ID, Proposal.polling-secret digest, Proposal.realm, Proposal.app name, Proposal.terms, Proposal.target connection, Proposal.revision, Proposal.requester, Proposal.decider, Proposal.created/decision/claim times, Proposal.status, Proposal.resulting token, Proposal.approved terms and revision, Proposal.deadline, Activity.Realm, Activity.proposal or token foreign key, Activity.actor, Activity.operation ID, Activity.source IP, Activity.event type, Activity.timestamp and Activity.nonsecret metadata. Implement the sample uniqueness, retention indexes, reservation links and deletion behavior.
- [ ] T004 Define job storage in `zerver/models/api_tokens.py` per [data-model.md](data-model.md) fields Rotation configuration and delivery.Token, Rotation configuration and delivery.destination, Rotation configuration and delivery.consented recipient, Rotation configuration and delivery.encrypted signing key, Rotation configuration and delivery.schedule, Rotation configuration and delivery.configuration version, Rotation configuration and delivery.token/generation, Rotation configuration and delivery.encrypted serialized payload, Rotation configuration and delivery.retry count, Rotation configuration and delivery.due time, Rotation configuration and delivery.lease, Rotation configuration and delivery.outcome, Reminder.token, Reminder.effective expiry, Reminder.offset and Reminder.recipient. Include due indexes and deduplication constraints.
- [ ] T005 Implement [data-model.md](data-model.md) fields Policy and counts.creation and approval groups, Policy and counts.lifetime cap and Policy and counts.server setting in `zerver/models/realms.py` and `zproject/default_settings.py`; integrate group defaults for existing and new realms. Generate and exercise additive migrations starting at `zerver/migrations/0819_api_tokens.py`, with no legacy-key backfill.
- [ ] T006 Build shared permission, reservation, lifecycle activity and generation actions in `zerver/actions/api_tokens.py`: enforce same-realm relationships, current account rights, guest/group policy, expiry and locked human/bot quotas including approved reservations. Implement issuance, bounded predecessor overlap, narrowing, revoke/disconnect cleanup and switch checks. Tie password change and acting-user deactivation to revocation in their existing transactions. Preserve active approver ownership if the requester leaves.

## Phase 3 — US1 · Give a script just the access it needs (P1, MVP)

**Independent test.** Download a two-channel read credential from settings. Compare search, history and live results with seeded messages, remove channels during a poll, attempt a forbidden send, then expire it. Verify a separately issued bot credential still posts as the bot only in builds.

- [ ] T007 [P] [US1] Specify personal/bot management, intrinsic inspection, rotation, credential format, quota races on separate connections and policy/legacy authentication contracts in `zerver/tests/test_api_tokens.py`. Cover missing versus empty channels, no-store/redaction, session CSRF and foreign users, bots and realms.
- [ ] T008 [P] [US1] Add scoped query, attachment and mutation regressions in `zerver/tests/test_message_fetch.py`, `zerver/tests/test_upload.py` and `zerver/tests/test_message_send.py`; cover pagination, direct IDs, DMs, both move endpoints, previews and membership loss.
- [ ] T009 [P] [US1] Cover serialized queues, cross-token fetch/delete, initial state, held polls, historical and mixed-resource events in `zerver/tests/test_event_queue.py`. Check scope, membership, expiry, disablement and revocation at delivery.
- [ ] T010 [US1] Resolve scoped keys in `zerver/decorator.py`, carry identity in RequestNotes and classify each resolved method, webhook alias and multiplexed operation in `zproject/urls.py` against FR-004 or an intrinsic operation. Default deny. Preserve Basic identity, bot type, uploads/tusd and account checks, legacy regeneration and INVALID_API_KEY behavior. Generate and verify secrets using the plan's format.
- [ ] T011 [US1] Apply shared recipient predicates before selection, counting and pagination in `zerver/views/message_fetch.py` and `zerver/lib/narrow.py`; enforce them on direct reads, channel/topic/subscriber listings and authorized attachment associations, previews and redirects in `zerver/views/upload.py`.
- [ ] T012 [US1] Enforce final destination on send and uploads used in messages, reactions, edits, deletes and both ends of moves through `zerver/actions/message_send.py` and the corresponding mutation handlers. Enforce channel settings/subscription limits, deny restricted channel creation and preserve normal user authorship and audit attribution.
- [ ] T013 [US1] Scope registration and initial state in `zerver/lib/events.py`; persist credential identity in `zerver/tornado/event_queue.py`, bind queue operations, wake invalidated polls and recheck authority before delivery. Project bulk/move/update events with trusted routing metadata, suppress ambiguous payloads and preserve binding callback shapes.
- [ ] T014 [US1] Wire personal and owned-bot list/create, PATCH/DELETE, manual rotate and current-token inspection in `zerver/views/api_tokens.py` and `zproject/urls.py` per the contract. Separate inspection and session management authority, protect secrets in responses/logging and preserve omission semantics on edits.
- [ ] T015 [US1] Register the personal panel in `web/src/settings_sections.ts` and `web/src/settings_panel_menu.ts`; build `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens.hbs` with owned-bot selection, translated scopes, channels, policy-bounded presets/custom local date, one-time copy/download, suffix-only list, rename, narrow, rotate and revoke. Verify form state and secret dismissal in `web/tests/settings_api_tokens.test.cjs`.

## Phase 4 — US2 · Connect an app in the browser (P1)

**Independent test.** Propose while signed out, follow the review link through sign-in, approve once and race two claims. Expand the grant with fresh consent and exercise the original credential.

- [ ] T016 [P] [US2] Cover anonymous proposal, authenticated expansion, edit, self-approval and claim contracts in `zerver/tests/test_connection_requests.py`. Test polling authority versus public link, stale revision, 24-hour expiry after edits or unclaimed approval, reservation release and concurrent claims on independent connections.
- [ ] T017 [P] [US2] Exercise signed-out return path, exact displayed grant and deadline, mobile handoff and one-click consent in `web/e2e-tests/connection-consent.test.ts`.
- [ ] T018 [US2] Implement rate-limited proposal, polling-secret edits, versioned approval and atomic claim in `zerver/actions/connection_requests.py`, `zerver/views/connection_requests.py` and `zproject/urls.py`. Snapshot terms and reserve at approval, mint only on winning claim, link activity transactionally and expire outstanding reservations. Bind expansion to proven existing connection, recheck reviewer and immutable actor rights and preserve secret on approval.
- [ ] T019 [US2] Implement organization-local sign-in return and translated consent in `templates/zerver/connection_consent.html` and `zerver/views/connection_requests.py`; render latest terms including actor, destination and exact expiry, refresh on 409 and protect session decisions with CSRF. Integrate shared connection editing and disconnect in `web/src/settings_api_tokens.ts`.

## Phase 5 — US3 · Refer a request to an approver (P1)

**Independent test.** Refer a private-channel proposal, revise it during review and submit the old revision. Approve the refreshed terms with shorter expiry, check acting identity in both lists, then repeat with decline.

- [ ] T020 [P] [US3] Test restricted requester visibility, referral fanout, organization review/decision authority, stale revision and notifications on commit in `zerver/tests/test_connection_referral.py`; verify pending polls, both participants' edit/disconnect rights and expiry versus approval.
- [ ] T021 [P] [US3] Cover Requests list, Needs approval indicators and refreshed terms after conflict in `web/tests/settings_connection_requests.test.cjs`.
- [ ] T022 [US3] Add referral, organization requests, approve and decline to `zerver/views/connection_requests.py` and `zerver/actions/connection_requests.py`. Bind requester, hide private names, check latest terms under lock, permit shortening and reserve under approver identity. Notify every eligible approver after referral commits and requester after decision via Notification Bot.
- [ ] T023 [US3] Add Ask an administrator and per-grant Needs approval to `templates/zerver/connection_consent.html`; register organization Requests and implement latest revision review/decision in `web/src/settings_connection_requests.ts`. Show requester, terms and approver identity where appropriate on both management surfaces.

## Phase 6 — US4 · Rotate a running integration (P2)

**Independent test.** Verify sample response and signature, then run continuous reads across a scheduled credential change. Check predecessor cutoff, restart during retries and revoke during backoff.

- [ ] T024 [P] [US4] Test production/sample raw-byte signatures, payload, bounded feedback, deadline, TLS and realm-authorized redirects/internal destinations in `zerver/tests/test_token_delivery.py` against the hook contract.
- [ ] T025 [P] [US4] Test scheduling, overlap, duplicate jobs, abandoned leases, exact retries, terminal DM and obsolete work cancellation in `zerver/tests/test_token_rotation.py` using a controllable clock.
- [ ] T026 [US4] Implement editor rotation configuration, one-time signing secret and acting-user recipient consent in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`. Support app-proposed settings at consent. Encrypt recoverable material with PyNaCl and a separately provisioned deployment key.
- [ ] T027 [US4] Build one HTTPS delivery path in `zerver/lib/token_delivery.py` using `zerver/lib/outgoing_http.py`: authorize recipient and resolved address at connection on each POST-preserving hop, validate TLS, sign exact serialized body and enforce total timeout. Implement test-delivery endpoint with non-authenticating sample and bounded feedback.
- [ ] T028 [US4] Supervise due scans at least every ten minutes via `zerver/management/commands/scan_api_tokens.py` and `puppet/zulip/templates/supervisor/zulip.conf.template.erb`. In `zerver/worker/token_delivery.py` commit activation and durable job together, enqueue IDs after commit, recover leases and reuse the generation/payload. Revalidate switch, consent, version, generation and token state per attempt; apply contract backoff, erase retry material, record one terminal outcome and notify on exhaustion.
- [ ] T029 [US4] Add optional rotation interval, destination, signing-key reveal, recipient approval and sample delivery controls to `web/src/settings_api_tokens.ts` and `templates/zerver/connection_consent.html` wherever destination is editable. Show escaped bounded response and status or error.

## Phase 7 — US5 · Account for access when someone leaves (P2)

**Independent test.** Exercise two users' credentials, inspect activity, then deactivate one with an open poll and overlapping generations. Verify immediate denial and profile impact through retention. Disconnect a separate connection from each participant in turn.

- [ ] T030 [P] [US5] Test inventory, paginated activity, realm policy PATCH, profile authorization, disconnect, password change, deactivation and retention in `zerver/tests/test_token_inventory.py`. Cover admin inspect/revoke versus editor authority and server disablement with inventory still available.
- [ ] T031 [P] [US5] Test receipt contents, distinct-recipient reminder timing/deduplication, expiry edits, usage sampling and aggregate denominators in `zerver/tests/test_token_accountability.py` with known traffic and clock.
- [ ] T032 [US5] Wire organization listing, actor filter, activity pagination, authorized source IP, revocation and restricted deactivation impact in `zerver/views/api_tokens.py`; extend `zerver/views/realm.py` with admin creation group/lifetime and owner approval group controls per contract.
- [ ] T033 [US5] Add organization inventory, activity and policy controls in `web/src/settings_api_tokens.ts` and profile drilldown, revocation and departure impact in `web/src/user_profile.ts`; verify visibility and navigation in `web/tests/settings_api_tokens.test.cjs`.
- [ ] T034 [US5] Populate token Activity for all proposal, claim, change, delivery, rotation and revocation transitions in `zerver/actions/api_tokens.py` and `zerver/actions/connection_requests.py`; capture actor/source/operation, coalesce minute last-use writes and hourly samples on successful use. Purge samples at 90 days and revoked inventory at 30 days via `zerver/management/commands/scan_api_tokens.py`; preserve normal organization audit entries.
- [ ] T035 [US5] Dispatch creation/approval receipts and seven-/one-day reminders from `zerver/actions/api_tokens.py` and `zerver/management/commands/scan_api_tokens.py` using localized templates under `templates/zerver/emails/api_token_receipt.source.html` and matching text/reminder templates. Include grant and placeholder zuliprc, deduplicate recipients and invalidate stale jobs; leave digest scheduling intact.
- [ ] T036 [US5] Implement [data-model.md](data-model.md) field Policy and counts.aggregate traffic and outcomes in `analytics/lib/counts.py` and its reporting consumers. Count creations by realm, successful authentications by kind, proposal cohorts and approval latency, and terminal scheduled generation outcomes. Demonstrate rates exclude retries and samples and survive individual token deletion.

## Phase 8 — Polish and release verification

- [ ] T037 Verify every operation classification, new endpoint, example and feature-level annotation in `zerver/openapi/zulip.yaml`; use `tools/create-api-changelog` for the matching unmerged entry. Include operation documentation and tests with the corresponding API implementation commits.
- [ ] T038 Update `api_docs/api-keys.md`, add `starlight_help/src/content/docs/api-tokens-and-apps.md` following the help center guide, and document switch, internal destinations, key provisioning, delivery recovery, retention and migration-first rollout in `docs/production/api-tokens.md`. Distinguish Full access key, scoped zuliprc and Connected apps.
- [ ] T039 Execute `specs/001-api-tokens-apps/quickstart.md`, focused backend, API, node, help and lint suites. Exercise existing mobile/terminal/webhook clients and regeneration, restored queues and migration order; inspect query plans/counts for lookup, fetch, sampling and due scans. Verify keyboard, narrow viewport, translations and themes on all new surfaces.
- [ ] T040 Validate SC-006 using `specs/001-api-tokens-apps/quickstart.md` with four partner responses on actor, access and deadline at Jan 19 review. Track Python 0.10 and JavaScript 0.6 automatic channel selection as external gates for Feb 8 dogfood/bindings, Mar 15 Cloud/Server beta and May 24 GA.

## Dependencies and parallel execution

Setup → foundation → US1. US1 → US2 → US3. US4 uses US1 generation management and US2 recipient consent. US5 inventory uses the shared foundation; its end-to-end checks and reporting consume US1–US4 events. All stories feed release verification. Serialize edits to shared views, settings, scanner and actions. Keep endpoint tests and double-entry API documentation in the same reviewable increment as each endpoint.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T007, T008 and T009 cover separate contract, query and queue suites. |
| US2 | T016 and T017 cover server races and browser handoff independently. |
| US3 | T020 and T021 cover server decisions and settings state. |
| US4 | T024 and T025 cover transport and durable scheduling. |
| US5 | T030 and T031 cover access control and accountability. |

## Implementation strategy

Validate each story against its independent test before integrating the next increment. Use phases 1–3 as the first internal MVP for contractor reporting and bot posting. Add self-consent, then delegated consent, then scheduled rotation and administrative reporting. Run the corresponding negative, concurrency and compatibility checks with each increment. Use the final phase for integrated release evidence.
