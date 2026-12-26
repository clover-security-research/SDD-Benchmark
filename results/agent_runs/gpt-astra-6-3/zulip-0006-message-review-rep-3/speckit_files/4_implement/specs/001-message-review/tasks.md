# Tasks: Message Review

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [client](contracts/client.md), [classifier](contracts/classifier.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. Design links are relative to this file. Each field following a data-model.md citation belongs to that definition. The model uses prose, so snake_case names below map directly to the described attributes. [P] marks independent work within the indicated wave. Write acceptance checks first and ship them with the behavior. Keep activation gated through integration.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 [P] Inventory user, scheduled, integration, batch and internal callers of do_send_messages against zerver/actions/message_send.py and docs/subsystems/sending-messages.md and map each to admission or explicit system provenance.
- [ ] T002 [P] Prepare disposable PostgreSQL, workers, mail and push sinks and synthetic HTTP fixtures per specs/001-message-review/quickstart.md and establish the baseline with tools/test-backend and tools/test-js-with-node.

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T003 Define configuration and protected selector generations in zerver/models/message_review.py per [data-model.md](data-model.md#configuration) ChannelReviewSettings.stream, ChannelReviewSettings.mode, ChannelReviewSettings.reviewer_selector, ChannelReviewSettings.skip_group, ChannelReviewSettings.classifier_mode, ChannelReviewSettings.custom_url, ChannelReviewSettings.generation, RealmReviewSettings.realm, RealmReviewSettings.default_url, RealmReviewSettings.generation, RealmReviewSettings.pending_limit and Realm.waiting_period_threshold.
- [X] T004 Add indexed lifecycle and claim invariants in zerver/models/message_review.py per [data-model.md](data-model.md#submission) HeldMessage.id, HeldMessage.realm, HeldMessage.stream, HeldMessage.assignment_generation, HeldMessage.sender, HeldMessage.client, HeldMessage.submitted_at, HeldMessage.expiry, HeldMessage.revision, HeldMessage.sequence, HeldMessage.status, HeldMessage.claimant, HeldMessage.assigned_at, HeldMessage.last_activity_at, HeldMessage.handoff, HeldMessage.classifier_generation, HeldMessage.attempt, HeldMessage.state, HeldMessage.verdict, HeldMessage.reason and HeldMessage.safe_error.
- [X] T005 Model disposable payloads and storage ownership in zerver/models/message_review.py per [data-model.md](data-model.md#submission) HeldContent.hold, HeldContent.topic, HeldContent.source, HeldContent.rendered_content, HeldContent.delivery_options, HeldFile.content, HeldFile.storage, HeldFile.filename, HeldFile.size and HeldFile.variants.
- [X] T006 Add immutable history, erasable details and terminal uniqueness in zerver/models/message_review.py per [data-model.md](data-model.md#submission) ReviewEvent.hold, ReviewEvent.sequence, ReviewEvent.timestamp, ReviewEvent.kind, ReviewEvent.actor, ReviewEvent.route, ReviewEvent.revision, ReviewEvent.from_participant, ReviewEvent.to_participant, ReviewEvent.outcome, ReviewEvent.note, ReviewEvent.reason, Decision.hold, Decision.outcome, Decision.time, Decision.actor, Decision.route, Decision.message, Decision.delivery_id and Decision.trust_group_id.
- [X] T007 Add durable scheduling and alert deduplication in zerver/models/message_review.py per [data-model.md](data-model.md#submission) ReviewWork.kind, ReviewWork.due_time, ReviewWork.hold, ReviewWork.revision, ReviewWork.configuration_generation, ReviewWork.attempt, ReviewWork.operation_key, AlertReceipt.hold, AlertReceipt.recipient, AlertReceipt.medium, AlertReceipt.trigger_set, AlertReceipt.dispatch_state, HeldMessage.offline_since and HeldMessage.sent_at.
- [X] T008 Add mail grants and dormant preferences in zerver/models/message_review.py per [data-model.md](data-model.md#submission) Invitation.token_digest, Invitation.hold, Invitation.realm, Invitation.recipient, Invitation.role, Invitation.revision, Invitation.granted_actions, Invitation.trust_target_generation, Invitation.expiry and Invitation.revocation_time and [data-model.md](data-model.md#configuration) ReviewerPreference.user, ReviewerPreference.push, ReviewerPreference.digest and ReviewerPreference.last_digest_time.
- [ ] T009 Export models in zerver/models/__init__.py and generate and migrate zerver/migrations/0819_message_review.py against populated and empty databases. Verify additive rollout, indexes, deletion policies and unchanged Message and UserMessage tables.
- [X] T010 [P] Implement realm-scoped access and role projections in zerver/lib/message_review.py for authors, live nested reviewers, frozen cohorts and item-only specialists. Apply read deadlines and exclude audit-only access.
- [ ] T011 [P] Implement deduplicated after-commit dispatch, due-work recovery and retry in zerver/worker/message_review.py and zerver/management/commands/process_message_review.py and schedule recovery via puppet/zulip/manifests/app_frontend_once.pp.
- [ ] T012 Build shared transaction helpers in zerver/actions/message_review.py locking configuration, hold then groups, rechecking rights, deadlines, versions and ownership, sequencing events and committing one outcome with claim cleanup, work cancellation and redacted RealmAuditLog records.
- [ ] T013 Build targeted on-commit invalidations and capability-filtered snapshot replay in zerver/lib/events.py and zerver/lib/message_review_events.py for own_pending, counts, eligibility, preferences and all client contract operations. Refetch protected details under current rights.

## Phase 3: User Story 1 - Choose whose posts need review (Priority: P1) 🎯 MVP

**Goal** Apply channel policy after normal validation. **Independent test** Run quickstart check 1 with a seven-day boundary and verify private hold IDs against delivered IDs.

### Tests

- [ ] T014 [P] [US1] Cover client settings and send envelopes, mode matrix, group validation, bot owners, denied sends, DM bypass, legacy opt-in, mixed batches and concurrent cap enforcement in zerver/tests/test_message_review.py.
- [ ] T015 [P] [US1] Cover admin visibility, effective settings, shared-group warnings and failed atomic saves in web/tests/message_review_settings.test.cjs.

### Implementation

- [X] T016 [US1] Implement absent defaults, admin scopes, atomic selector validation, shared-use disclosure, URL redaction, active reassignment, disable snapshots, separate reactivation and settings audit in zerver/actions/message_review_settings.py.
- [X] T017 [US1] Add realm and stream GET/PATCH handlers in zerver/views/message_review.py and zproject/urls.py with the client contract errors and existing waiting-period authority.
- [X] T018 [P] [US1] Implement mode and exemption evaluation in zerver/lib/message_review.py including strict age, dynamic channel admins, actual bot owner policy and conservative orphan handling.
- [X] T019 [P] [US1] Implement verified fresh reservations and isolated reused copies in zerver/lib/message_review_files.py and exclude reserved files and variants from ordinary access, exports and cleanup in zerver/views/upload.py, zerver/lib/export.py and zerver/actions/uploads.py.
- [ ] T020 [US1] Separate validated preparation from publication in zerver/actions/message_send.py. Route T001 callers through admission, lock the actual sender for cap and insert, reserve files, persist private content and creation event, schedule expiry and defer all ordinary fan-out.
- [X] T021 [US1] Negotiate registration capability and explicit send opt-in in zerver/views/events_register.py and zerver/views/message_send.py. Preserve correlation and ordinary success, return waiting or REVIEW_LIMIT and refuse unsupported holds before persistence.
- [ ] T022 [US1] Build localized Permissions and realm controls in web/src/stream_edit.ts, web/src/settings_org.ts and web/templates/message_review_settings.hbs for policy, groups, threshold, cap and effective classifier choice with shared-group confirmation. Integrate Test in US5.
- [X] T023 [US1] Document settings, capability and send union in zerver/openapi/zulip.yaml and generate matching feature-level and changelog entries with tools/create-api-changelog. Repeat this documentation step with each subsequent API or event change.

## Phase 4: User Story 2 - Correct or withdraw a private submission (Priority: P1)

**Goal** Keep pending work private and editable. **Independent test** Compare sender, seeded claimant and subscriber through two edits and withdrawal in quickstart checks 2–3. Use a seeded claim until US3.

### Tests

- [ ] T024 [P] [US2] Exercise mine, history, edit, withdrawal and file contracts across realms, variants, range requests, revoked rights, ordinary surfaces, generic alert payloads and preference combinations in zerver/tests/test_message_review_privacy.py.
- [ ] T025 [P] [US2] Cover optimistic correlation, stale replay, removal watermarks, claim status, unlimited edits and opt-in restore without drafts in web/tests/message_review_sender.test.cjs.

### Implementation

- [ ] T026 [US2] Implement pending sender revision checks, topic/source/file replacement, rerendering, grant invalidation, classification reset and withdrawal during claims in zerver/actions/message_review.py. Preserve original time and claim on edit, revoke withdrawn access immediately and retry obsolete copy deletion after commit.
- [ ] T027 [US2] Route mine pagination, role-filtered detail/history, PATCH, DELETE and authenticated no-store file streaming including previews through zerver/views/message_review.py and zproject/urls.py.
- [ ] T028 [P] [US2] Evaluate eligible personal/group mentions and alert words during preparation in zerver/actions/message_send.py and dispatch generic channel-only desktop, push and email alerts with live access, preference and receipt checks in zerver/worker/message_review_alerts.py.
- [X] T029 [P] [US2] Add typed registration and event handling in web/src/server_event_types.ts, web/src/server_events_dispatch.js and web/src/message_review_store.ts with authorized refetch, reconnect, sequence watermarks and cache eviction.
- [ ] T030 [US2] Opt in capable web sends in web/src/compose_actions.ts and reconcile local echoes into a time-ordered sender-only overlay outside message caches in web/src/message_review_sender.ts and web/templates/message_review_sender.hbs. Render live Waiting for review and In review labels.
- [ ] T031 [US2] Reuse web/src/message_edit.ts controls for pending topic, text and uploads without published limits and implement withdrawal with immediate optional compose restoration in web/src/message_review_sender.ts.

## Phase 5: User Story 3 - Decide together across channels (Priority: P1)

**Goal** Resolve each item once with current authority. **Independent test** Run quickstart checks 3–5 with two channels, competing reviewers and a specialist. Verify one winner, latest delivery and all 50 ordered results.

### Tests

- [ ] T032 [P] [US3] Exercise queue, action and bulk contracts in zerver/tests/test_message_review_decisions.py with separate PostgreSQL connections, duplicate jobs, permission changes, concurrent first trust, mixed 50 and rejected 51, expiry and purge clocks.
- [ ] T033 [P] [US3] Cover overlapping assignments, stale selections, focus, badge replay, trust visibility and both delivery event orders in web/tests/message_review_queue.test.cjs.

### Implementation

- [ ] T034 [US3] Implement claim, explicit renewal, owner/admin release, inactive timeout and chained specialist transfers with private notes in zerver/actions/message_review.py. Hook account, group, role and channel changes into zerver/lib/message_review.py to serialize revocation, release invalid claims, revoke grants and evict former viewers.
- [ ] T035 [US3] Build oldest-first deduplicated queue queries, bounded cursor pagination, absolute counts, allowed actions and chronological reviewer detail in zerver/lib/message_review.py and zerver/views/message_review.py. Measure queries for overlapping assignments.
- [X] T036 [US3] Implement rejection, distinct day-14 expiry including late sweeps, sender outcome text and day-30 post-decision private purge in zerver/actions/message_review.py and zerver/worker/message_review.py including files, notes and diagnostics while preserving body-free metadata.
- [ ] T037 [US3] Revalidate and publish latest content once in zerver/actions/message_send.py and zerver/lib/message_review_files.py with promoted links, fresh rendering, original author/client/time, durable delivery link and duplicate cleanup. Recompute triggers and suppress dispatched pairs while preserving ordinary flags. Leave posting failures pending with safe errors.
- [ ] T038 [US3] Couple delegated trust atomically to approval in zerver/actions/message_review.py. Reconfirm target generation and shared effects, forbid role groups and ownerless bots, target bot owners, serialize first channel-admin-managed trusted group creation, reject collisions and audit membership without granting management.
- [X] T039 [US3] Expose actions and bulk in zerver/views/message_review.py and zproject/urls.py including implicit claims, authorized repeat outcomes before version checks, indistinguishable inaccessible errors, distinct-entry prevalidation and ordered per-item transactions per contracts/client.md.
- [ ] T040 [US3] Build localized Review queue navigation, live badge, history, files, classification, claim and transfer controls in web/src/message_review_queue.ts, web/templates/message_review_queue.hbs and web/styles/message_review.css. Preserve focus and evict inaccessible selections.
- [ ] T041 [US3] Add single decisions, shared trust confirmation, optional reasons and cross-channel selection with per-item results in web/src/message_review_queue.ts. Reconcile approval and rejection in web/src/message_review_sender.ts without duplicate rows regardless of event order.

## Phase 6: User Story 4 - Review from a phone (Priority: P2)

**Goal** Enable timely role-limited remote actions. **Independent test** Run quickstart check 6 with two signed-out reviewers and a sender. Expect a single badge decrement, outcome-only repeat and sender-only controls.

### Tests

- [ ] T042 [P] [US4] Test preferences, payload minimization, offline resets, digest spacing, stale grants, inert previews, CSRF, role isolation and repeat outcomes in zerver/tests/test_message_review_email.py.
- [ ] T043 [P] [US4] Exercise capability, push, badge and reconnect parity using mobile integration fixtures in zerver/tests/fixtures/message_review_mobile.json and web/tests/message_review_preferences.test.cjs.

### Implementation

- [X] T044 [US4] Add reviewer-only preference GET/PATCH and registration in zerver/views/message_review.py, zproject/urls.py and zerver/lib/events.py with eligibility-aware controls in web/src/settings_notifications.ts.
- [X] T045 [US4] Issue random recipient-specific grants and validate current principal, realm, role, revision, claim, action intersection, trust generation and lifetime in zerver/lib/message_review_invitations.py. Retain only repeat lookup data on resolution.
- [ ] T046 [US4] Implement inert signed-out GET and explicit CSRF-protected POST in zerver/views/message_review_email.py and zproject/urls.py with responsive templates/zerver/message_review.html. Support action switching, optional reasons, destination, generic unavailable and repeat states, team attribution and restricted principal audit. Exclude tokens from logs, referrers, caches and third-party requests.
- [X] T047 [US4] Track continuous offline time across edits and activity in zerver/lib/presence.py and send one still-pending waiting mail after 15 minutes with View and Withdraw in zerver/worker/message_review_mail.py and templates/zerver/emails/message_review_waiting.html.
- [ ] T048 [US4] Dispatch count-and-channel pushes and ten-minute-spaced unclaimed digests in zerver/worker/message_review_mail.py and templates/zerver/emails/message_review_digest.html with current snapshots, permitted links, plain-text counterparts and last-moment eligibility checks. Verify fixtures with the mobile team.

## Phase 7: User Story 5 - Route uncertain cases to people (Priority: P2)

**Goal** Automate applicable decisions while preserving human fallback. **Independent test** Run quickstart check 7 with synthetic verdicts, delayed responses and outages. Confirm stale results have no effect and failure permits manual review.

### Tests

- [ ] T049 [P] [US5] Exercise specs/001-message-review/contracts/classifier.md and client Test endpoints in zerver/tests/test_message_review_classifier.py including exact payloads, destination policy, limits, retry timing, duplicate dispatch and edit/configuration/claim/terminal races.
- [ ] T050 [P] [US5] Cover inherited, overridden and disabled choices, escaped Test output and reviewer-only fallback diagnostics in web/tests/message_review_classifier.test.cjs.

### Implementation

- [X] T051 [US5] Build isolated POST transport and payload serializers in zerver/lib/message_review_classifier.py per classifier contract with connection-time egress validation, operator-approved internal exceptions, no redirects, ambient credentials or body logging, ten-second deadline, 64 KiB bound and strict verdict parsing.
- [X] T052 [US5] Implement authorized realm and channel Test routes in zerver/views/message_review.py and zproject/urls.py using one synthetic attempt without persistence. Display elapsed time, nullable status, bounded plain text and safe errors in web/src/stream_edit.ts and web/src/settings_org.ts.
- [X] T053 [US5] Schedule classification after commit for creation, edits and effective address changes in zerver/actions/message_review.py and zerver/actions/message_review_settings.py. Invalidate obsolete work, keep sender visibility immediate and defer human requests until first result or failure, bypassing automation when disabled.
- [X] T054 [US5] Dispatch outside locks in zerver/worker/message_review_classifier.py with pending, revision, generation and attempt checks before and after I/O. Expose uncertainty or safe failure immediately and retry only connection failures and 5xx once after 30 seconds.
- [X] T055 [US5] Route applicable automatic verdicts through shared decisions in zerver/actions/message_review.py with classifier attribution and reason. Defer during claims, revalidate on release and emit reviewer history and live updates.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T056 [P] Capture moderator deletions before removal in zerver/actions/message_delete.py and implement body-free daily reports in analytics/lib/counts.py using quickstart check 9 timestamps, ratios, route shares, separate withdrawals/expirations and unavailable zero denominators. Verify seeded totals and audit redaction in zerver/tests/test_message_review_metrics.py.
- [X] T057 [P] Implement release and enrollment gates in zerver/lib/message_review_availability.py and one-time suggestion in web/src/onboarding_steps.ts for new open-signup realm admins in #general. Verify Cloud partners February 1, Cloud and self-hosted 12.0 beta March 8 and GA target May 17, 2027 in zerver/tests/test_message_review_availability.py with channels always initially Off.
- [X] T058 [P] Document policy, delegated permissions, forwarded email risk, private submissions and review workflows in starlight_help/src/content/docs/message-review.md following docs/documentation/helpcenter.md and publish compatibility notes in docs/overview/changelog.md.
- [ ] T059 Verify endpoint, event and feature-level coverage in zerver/openapi/zulip.yaml and run all new backend modules plus regression, OpenAPI, Node and lint commands in specs/001-message-review/quickstart.md. Repeat checks 1–7 including automatic races, file isolation and normal post-approval behavior. Require SC-03, SC-04 and SC-06.
- [ ] T060 Run specs/001-message-review/quickstart.md check 8 across themes, widths, keyboard, translations and mobile with five volunteers. Record independent completions and ownership explanations against SC-05.
- [ ] T061 Rehearse schema and readers before writers and rollback in specs/001-message-review/quickstart.md after schema, trust, email authority and compatibility review. Stop activation and automation while maintaining active enforcement, resolution and cleanup. Track per-partner working-hours median approval under ten minutes and moderator deletions below 1% through GA per check 9.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → (US4 and US5) → Polish. US3 uses US2 file access, alert receipts and synchronization. US4 and US5 share decision APIs but can use separate workers. Serialize shared route, action, OpenAPI and migration edits. Run each story's tests before implementation and rerun at its checkpoint. T010 and T011 can overlap after migration. T056–T058 can overlap after integration.

## Parallel examples by user story

| Story | Independent work |
| --- | --- |
| US1 | T014 and T015 together, then T018 and T019 after settings |
| US2 | T024 and T025 together, then T028 and T029 after item routes |
| US3 | T032 decision races alongside T033 queue replay |
| US4 | T042 mail checks alongside T043 mobile fixtures |
| US5 | T049 HTTP contract checks alongside T050 settings checks |

## Implementation Strategy

Use US1 as the internal policy MVP with disposable submissions. Keep it disabled for users until sender controls and human resolution are available. Validate US2 with seeded claims and repeat with live US3 actions. US1–US3 form the smallest end-to-end pilot candidate. Integrate phone and classifier work independently against the same decision contract, then run the full gates before rollout. Native app implementation remains with the mobile team.
