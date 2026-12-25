# Tasks: Message Review

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contract](contracts/message-review.md) and [validation guide](quickstart.md).

Paths start at the repository root. [P] marks independent work within the indicated batch. Run each story's contract checks before implementation to establish failures, then repeat at its checkpoint. Keep tests and matching API documentation with each change.

## Phase 1: Setup

- [ ] T001 Prepare the disposable realm, controlled clock, actors, mail, push and classifier fixtures described in specs/001-message-review/quickstart.md using tools/provision and tools/run-dev.
- [X] T002 Trace validated sends and delivered-ID consumers from zerver/actions/message_send.py and zerver/actions/scheduled_messages.py through bot, mirror, batch and web callers. Map each to the success alternatives in specs/001-message-review/contracts/message-review.md.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Implement Stream storage and validation in zerver/models/streams.py following data-model.md for `Stream.review mode`, `Stream.reviewer group`, `Stream.skip group`, `Stream.classifier mode`, `Stream.URL`.
- [X] T004 [P] Implement Realm storage and validation in zerver/models/realms.py following data-model.md for `Realm.default classifier URL`, `Realm.pending limit`, `Realm.waiting period`.
- [X] T005 [P] Implement UserProfile storage and validation in zerver/models/users.py following data-model.md for `UserProfile.push switch`, `UserProfile.email switch`.
- [X] T006 Implement HeldSubmission storage and validation in zerver/models/message_review.py following data-model.md for `HeldSubmission.Realm`, `HeldSubmission.Stream`, `HeldSubmission.sender`, `HeldSubmission.Client`, `HeldSubmission.submitted time`, `HeldSubmission.feed anchor`, `HeldSubmission.topic`, `HeldSubmission.source`, `HeldSubmission.rendered HTML`, `HeldSubmission.revision`, `HeldSubmission.state`, `HeldSubmission.classifier status`, `HeldSubmission.classifier reason`, `HeldSubmission.attempt generation`, `HeldSubmission.claim owner`, `HeldSubmission.claim start`, `HeldSubmission.last activity`, `HeldSubmission.authority generation`, `HeldSubmission.waiting mail eligibility`, `HeldSubmission.decision actor`, `HeldSubmission.decision route`, `HeldSubmission.decision reason`, `HeldSubmission.decision time`, `HeldSubmission.delivered ID`.
- [X] T007 Implement ReviewAttachment storage and validation in zerver/models/message_review.py following data-model.md for `ReviewAttachment.submission`, `ReviewAttachment.Attachment`.
- [X] T008 Implement ReviewEvent storage and validation in zerver/models/message_review.py following data-model.md for `ReviewEvent.Submission`, `ReviewEvent.sequence`, `ReviewEvent.revision`, `ReviewEvent.timestamp`, `ReviewEvent.action`, `ReviewEvent.actor kind`, `ReviewEvent.actor ID`, `ReviewEvent.route`, `ReviewEvent.from participant`, `ReviewEvent.to participant`, `ReviewEvent.private note`, `ReviewEvent.reason`.
- [X] T009 Implement EmailPermission storage and validation in zerver/models/message_review.py following data-model.md for `EmailPermission.token digest`, `EmailPermission.item`, `EmailPermission.recipient`, `EmailPermission.scope`, `EmailPermission.allowed actions`, `EmailPermission.revision`, `EmailPermission.authority generation`, `EmailPermission.expiry`.
- [X] T010 Implement ReviewDispatch storage and validation in zerver/models/message_review.py following data-model.md for `ReviewDispatch.Due time`, `ReviewDispatch.kind`, `ReviewDispatch.item`, `ReviewDispatch.revision`, `ReviewDispatch.recipient`, `ReviewDispatch.route`, `ReviewDispatch.attempt`, `ReviewDispatch.completion`, `ReviewDispatch.deduplication key`.
- [X] T011 Register models in zerver/models/__init__.py, generate additive migrations under zerver/migrations/ and verify existing rows, realm isolation, uniqueness and all pending, purge and dispatch indexes against data-model.md on PostgreSQL.
- [X] T012 Centralize recursive membership, item visibility, allowed actions and deadline checks in zerver/lib/message_review.py. Conceal inaccessible items and separate admin release authority from content access.
- [X] T013 Build shared transitions in zerver/actions/message_review.py with consistent sender, stream and item locking, synchronized membership changes, current revision and generation checks, contract conflict codes, append-only history and content-free audit entries via zerver/models/realm_audit_logs.py.
- [ ] T014 Persist work with mutations in zerver/actions/message_review.py, enqueue after commit and implement idempotent due-job recovery in zerver/worker/message_review.py and zerver/management/commands/process_message_review.py. Keep network calls outside locks.
- [X] T015 Define shared authenticated routing and response helpers in zproject/urls.py and zerver/views/message_review.py. Advertise support in zerver/lib/events.py and maintain zerver/openapi/zulip.yaml Changes and matching api_docs/unmerged.d/ entries via tools/create-api-changelog for each API increment.

**Checkpoint** Verify migration and transaction behavior before story work. Keep configuration gated in production.

## Phase 3: User Story 1 - Choose who waits (P1, MVP)

**Goal and independent test** Compare #help with Off at seven days. Only guests and six-day members wait under New members. Invalid settings and denied sends leave state unchanged.

### Tests

- [ ] T016 [P] [US1] Cover settings PATCH and POST /messages in zerver/tests/test_message_review.py including all modes, nested groups, owner threshold, bots, exemptions, reviewer nonexemption, Nobody, disabled assignments, concurrent quota and ordinary sends at capacity.
- [X] T017 [P] [US1] Verify validation creates no holds and scheduled execution evaluates live policy in zerver/tests/test_scheduled_messages.py.
- [ ] T018 [P] [US1] Check held success, local echo reconciliation and REVIEW_LIMIT input preservation in web/tests/message_review_compose.test.cjs.

### Implementation

- [X] T019 [US1] Implement atomic administrator settings, dynamic channel-admin default, unresolved assignment protection and old/new audit in zerver/actions/streams.py, zerver/views/streams.py and zerver/views/realm.py using existing group actions and owner threshold permissions.
- [X] T020 [US1] Implement FR-02–05 eligibility in zerver/lib/message_review.py and private creation in zerver/actions/message_review.py. Lock before counting qualifying holds across channels, save rendered source, anchor and creation history and bypass ordinary fanout.
- [X] T021 [US1] Route validated channel sends from T002 through policy between check_message and do_send_messages in zerver/actions/message_send.py and zerver/actions/scheduled_messages.py. Adapt all callers and zerver/views/message_send.py to held_message_id without delivery links, including legacy clients. Preserve DMs and published edits.
- [X] T022 [P] [US1] Add localized Review controls under Permissions with group pickers, threshold guidance and inline errors in web/src/stream_settings_ui.ts and web/templates/message_review_settings.hbs.
- [X] T023 [P] [US1] Handle both send results and quota errors in web/src/compose.ts and web/src/echo.ts without publishing private echoes or losing failed compositions.

## Phase 4: User Story 2 - Correct or withdraw a private submission (P1)

**Goal and independent test** Seed a claimed hold. Edit twice, reconnect and withdraw. Only authorized profiles see current files, the subscriber gets generic activity and continuous absence yields one waiting email.

### Tests

- [ ] T024 [P] [US2] Exercise own list, detail, PATCH, withdrawal, stale edits, private history, every ordinary retrieval surface and original/preview/thumbnail isolation in zerver/tests/test_message_review_privacy.py.
- [ ] T025 [P] [US2] Check register races, revoked viewers, raw alert payloads, route deduplication and 15/75-minute presence scenarios in zerver/tests/test_events.py.
- [ ] T026 [P] [US2] Check anchored rendering, claim labels, repeated edits, reconnect and draft-free restore in web/tests/message_review_sender.test.cjs.

### Implementation

- [X] T027 [US2] Validate independent file access, track current references and release unused files on replacement or cleanup in zerver/actions/uploads.py. Stream protected variants with live checks in zerver/views/upload.py without reusable redirects.
- [X] T028 [US2] Implement own pagination, filtered detail/history, atomic edits preserving claim and deadlines, job/link invalidation and withdrawal with immediate erasure and quota release in zerver/views/message_review.py and zerver/actions/message_review.py.
- [X] T029 [US2] Register own rows, capability and counts, apply opt-in targeted invalidations after commit and clear former viewers on membership changes in zerver/lib/events.py, zerver/lib/event_schema.py and zerver/lib/event_types.py.
- [ ] T030 [US2] Resolve mentions, groups and alert words at submission in zerver/actions/message_review.py. Dispatch preference-aware generic desktop, push and email alerts with authorized channel targets and record notified routes in zerver/worker/message_review.py.
- [ ] T031 [US2] Implement scoped sender grants and passive HTTPS View and Withdraw pages in zerver/views/message_review_email.py and zproject/urls.py using the contract's same-origin action-bound POST challenge, expiry, revocation, terminal lookup and cache, log and referrer protections.
- [X] T032 [US2] Cancel waiting eligibility on intervening presence and recheck pending status before mailing once in zerver/worker/message_review.py with channel and T031 links in templates/zerver/emails/message_review_waiting.html.
- [X] T033 [US2] Replace private state on register and reconnect, refetch authorized changes and purge revoked rows in web/src/message_review.ts and web/src/server_events_dispatch.js.
- [ ] T034 [US2] Integrate anchored sender rows with timestamp fallback, both claim labels, normal edits, withdrawal and immediate optional local Restore to compose box in web/src/message_list_view.ts and web/templates/message_review_sender.hbs. Recheck alert access on open.

## Phase 5: User Story 3 - Decide together (P1)

**Goal and independent test** Use two items and disjoint reviewers. Transfer one privately, race approvals on the other and verify one correctly attributed delivery. Repeat with rejection and channel-specific trust.

### Tests

- [ ] T035 [P] [US3] Test queue cursors, counts, query budgets, history filtering, claim, heartbeat, admin release, chained transfer, role loss and reinstatement in zerver/tests/test_message_review_queue.py.
- [ ] T036 [P] [US3] Race independent PostgreSQL decisions against approval, edit, revocation, withdrawal and expiry in zerver/tests/test_message_review.py. Cover failed posting, trust variants, alert suppression, ordinary message operations and timed purge.
- [ ] T037 [P] [US3] Verify reviewer-only navigation, live counts, ownership controls, conflicts and shared-group warning in web/tests/message_review_queue.test.cjs.

### Implementation

- [X] T038 [US3] Add oldest-first cursor queue, batched files and memberships, assigned and delegated counts, current detail and private History to zerver/views/message_review.py per contract.
- [X] T039 [US3] Wire claim, authenticated item heartbeat, release and transfer with private note in zerver/actions/message_review.py and zerver/views/message_review.py. Revoke stale grants and delegated access on ownership or eligibility changes and sweep idle claims in zerver/worker/message_review.py.
- [ ] T040 [US3] Implement owner or direct decisions in zerver/actions/message_review.py. Revalidate latest posting through zerver/actions/message_send.py, publish once without recursion using original author, client and time, suppress only alerted routes, preserve unread semantics and roll back posting failures.
- [X] T041 [US3] Implement narrowly authorized trust in a post-delivery savepoint in zerver/actions/message_review.py including managed group creation, bot owner, role-group refusal, membership audit and separate trust errors.
- [X] T042 [US3] Expose resolution actions in zerver/views/message_review.py. Finalize approval, rejection and expiry in zerver/actions/message_review.py with linked audit, claim and job cancellation, private sender notices and indexed retention cleanup in zerver/worker/message_review.py per data-model.md lifecycle.
- [X] T043 [US3] Build live reviewer-only sidebar and queue in web/src/message_review_queue.ts, web/templates/message_review_queue.hbs and web/styles/message_review.css with FR-10 detail, History, hand-off, claim and decision controls, shared-group warning, conflict refresh and no approval counts. Render rejection reason or Expired in web/src/message_review.ts.

## Phase 6: User Story 4 - Review away from the desk (P2)

**Goal and independent test** Open a three-item digest signed out on a phone. Preview safely, approve once and replay for outcome and time only. Process 50 cross-channel selections and refuse 51 before writes.

### Tests

- [ ] T044 [P] [US4] Test preference PATCH, independent route throttles, snapshot freshness, sender scope, preview safety, changed actions, revoked grants, attribution and replay in zerver/tests/test_message_review_email.py.
- [ ] T045 [P] [US4] Test bulk ordering, duplicate IDs, bounds, concurrent conflict isolation and individual sender notices in zerver/tests/test_message_review_bulk.py.

### Implementation

- [X] T046 [US4] Expose reviewer push and email preferences in zerver/views/user_settings.py and web/src/settings_notifications.ts only for eligible reviewers.
- [ ] T047 [US4] Extend T031 in zerver/views/message_review_email.py and templates/zerver/message_review_email.html with individual reviewer grants, authorized alternatives, intentional one-tap POST and manual fallback, team attribution, permitted destination and outcome-only replay.
- [X] T048 [US4] Recompute ready unclaimed items at dispatch in zerver/worker/message_review.py, enforce independent ten-minute limits and send counts and channels only by push plus current snapshots and eligible links in templates/zerver/emails/message_review_digest.html.
- [X] T049 [US4] Validate bulk selection before writes in zerver/views/message_review.py, resolve each row separately through T040–T042 and display ordered successes and conflicts with bounded selection in web/src/message_review_queue.ts.
- [ ] T050 [US4] Verify responsive layouts in web/styles/message_review.css and coordinate external native client parity for settings, held sends, sender controls, queue, actions, notifications and reconnect using specs/001-message-review/contracts/message-review.md. Record supported builds and phone results in specs/001-message-review/quickstart.md before enablement.

## Phase 7: User Story 5 - Delegate routine decisions to a classifier (P2)

**Goal and independent test** Use synthetic and live fixtures for every verdict, timeout and malformed response. Humans can decide after uncertainty and a late answer cannot resolve an edited item.

### Tests

- [ ] T051 [P] [US5] Cover administrator scopes, settings inheritance, blocked destinations, synthetic POST, exact live payload, response truncation, retries, stale results and competing decisions in zerver/tests/test_message_review_classifier.py.
- [ ] T052 [P] [US5] Check inherited, disabled and custom controls, plain-text diagnostic rendering and processing state in web/tests/message_review_classifier.test.cjs.

### Implementation

- [ ] T053 [US5] Implement operator destination policy for settings, tests and dispatch in zerver/lib/message_review_classifier.py using OutgoingSession, matching proxy rules, explicit internal opt-in, no redirects or library retries and the total contract timeout.
- [X] T054 [US5] Wire realm and channel classifier settings and test-classifier in zerver/views/realm.py, zerver/views/streams.py and zerver/views/message_review.py with shared contract serialization, fictitious samples and bounded status, timing, text or connection errors.
- [X] T055 [US5] Start classification on creation and every edit in zerver/actions/message_review.py. Gate human decisions and reviewer solicitation until ready, leaving generic activity alerts intact.
- [ ] T056 [US5] Dispatch current versions outside transactions in zerver/worker/message_review.py. Recheck generation and state on return, route valid automatic decisions through T040–T042 with classifier attribution, expose sanitized uncertainty or failures immediately and retry only connection or 5xx failures once after 30 seconds without blocking humans.
- [X] T057 [US5] Add localized default, override, disable and Test controls with safe diagnostics in web/src/message_review_settings.ts and web/templates/message_review_settings.hbs. Refresh processing, verdict and fallback actions in web/src/message_review_queue.ts.

## Phase 8: Polish and cross-cutting concerns

- [ ] T058 [P] Implement content-free daily metrics in analytics/lib/counts.py and correlate moderator deletions before removal in zerver/actions/message_delete.py. Verify ratios including zero denominator, route shares, medians and partner calendars against specs/001-message-review/quickstart.md.
- [X] T059 [P] Complete examples, capability negotiation, event opt-in and legacy upgrade guidance in api_docs/send-message.md and zerver/openapi/zulip.yaml. Verify matching ZF entries and publish release notes in docs/overview/changelog.md.
- [X] T060 [P] Follow docs/documentation/helpcenter.md to document setup, privacy, review, trust, email and classification in starlight_help/src/content/docs/message-review.mdx.
- [X] T061 Implement FR-28 partner and date gates and rollback preserving existing decisions and cleanup in zerver/lib/message_review.py. Add the optional #general suggestion for new open-sign-up admins in web/src/message_review_settings.ts. Verify simulated dates and automatic Server worker setup against plan.md.
- [ ] T062 Run specs/001-message-review/quickstart.md including backend, Node, lint, OpenAPI, visual accessibility and phone checks. Record SC-01–06 evidence as available and require schema, security, API and mobile review before rollout. Evaluate pilot targets at GA.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → (US4 and US5) → polish.
US2 supplies shared event, file and sender state for US3. Seed claim state for US2 checks. US3 supplies the common decision transaction for both P2 stories. Use a disabled classifier for US4 and direct API decisions for US5. Serialize edits to shared worker, view and queue files.

## Parallel examples

- US1 runs T016–T018 together, then T022 and T023 together after T021.
- US2 runs T024–T026 together using the same actor definitions in separate fixtures.
- US3 runs T035–T037 together before queue implementation.
- US4 runs T044 and T045 together before endpoint changes.
- US5 runs T051 and T052 together before integration.
- T003–T005 and later T058–T060 are independent within their phases.

## Implementation strategy

Use US1 as the gated MVP for policy and send validation. Add sender control and human resolution before an end-to-end pilot. Integrate both P2 stories and repeat each independent check after shared changes. Native implementation belongs in the mobile repository. Treat coordination and verified builds as release prerequisites.
