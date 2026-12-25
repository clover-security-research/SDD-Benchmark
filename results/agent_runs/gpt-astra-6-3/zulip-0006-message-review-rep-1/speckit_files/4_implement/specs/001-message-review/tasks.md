---
description: "Implementation tasks for Message review"
---

# Tasks: Message review

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within a ready batch. US labels follow the specification. The model describes several fields in prose. The snake_case names below map those descriptions to proposed Django fields. Use the model's constraints and transaction rules throughout.

## Phase 1: Setup

- [X] T001 Trace check_message and do_send_messages callers from zerver/actions/message_send.py through scheduled, bot, integration and internal paths. Map capability handling and explicit system exemptions against specs/001-message-review/research.md.
- [X] T002 [P] Prepare the disposable provisioned environment and controlled clock, mail, worker and independent PostgreSQL connection fixtures in zerver/tests/test_message_review.py following specs/001-message-review/quickstart.md.

## Phase 2: Foundational prerequisites

- [X] T003 Add a default-closed enablement check in zerver/lib/message_review.py and define policy settings in zerver/models/realms.py and zerver/models/streams.py per data-model.md Configuration — Realm.pending_limit, Realm.waiting_period_threshold, Stream.review_policy, Stream.reviewer_group and Stream.skip_group. Register group settings and deletion guards in zerver/lib/user_groups.py.
- [X] T004 Define indexed records in zerver/models/message_review.py per data-model.md Records and indexes — ReviewSubmission.id, ReviewSubmission.realm, ReviewSubmission.stream, ReviewSubmission.sender, ReviewSubmission.client, ReviewSubmission.submitted_at, ReviewSubmission.expires_at, ReviewSubmission.state, ReviewSubmission.revision, ReviewSubmission.version, ReviewSubmission.holder, ReviewSubmission.delegated, ReviewSubmission.holder_activity_at, ReviewSubmission.claim_generation, ReviewSubmission.resolved_at, ReviewSubmission.route, ReviewSubmission.actor, ReviewSubmission.message, ReviewContent.submission, ReviewContent.topic, ReviewContent.source, ReviewContent.rendered_content, ReviewContent.rendering_version, ReviewContent.rejection_reason, ReviewAttachment.submission and ReviewAttachment.attachment.
- [X] T005 Add history and job indexes in zerver/models/message_review.py per data-model.md Records and indexes — ReviewHistory.submission, ReviewHistory.version, ReviewHistory.event_type, ReviewHistory.time, ReviewHistory.actor_kind, ReviewHistory.actor_id, ReviewHistory.route, ReviewHistory.prior_holder, ReviewHistory.next_holder, ReviewHistory.note, ReviewHistory.public_reason, ReviewDelivery.key, ReviewDelivery.recipient, ReviewDelivery.transport, ReviewDelivery.due_at, ReviewDelivery.attempt, ReviewDelivery.sent_at and ReviewDelivery.offline_since. Register models in zerver/models/__init__.py and generate and verify additive migrations under zerver/migrations/.
- [X] T006 Implement live same-realm authorization and role projections in zerver/lib/message_review.py. Separate sender, channel reviewer, item delegate and metadata-only admin rights. Exclude private payloads from exports and logs in zerver/lib/export.py and zerver/lib/message_review.py.
- [X] T007 Build atomic mutation helpers in zerver/actions/message_review.py and audit types in zerver/models/realm_audit_logs.py. Lock, evaluate deadlines, recheck authority and version, append history, retain published IDs after deletion, clear claims on closure and schedule targeted invalidations after commit.
- [X] T008 [P] Reserve and release authorized uploads in zerver/actions/uploads.py and zerver/lib/attachments.py. Protect held originals, downloads and derivatives through live authenticated streaming in zerver/views/upload.py on local and S3 storage. Preserve independent references and prevent premature cleanup.
- [X] T009 Wire bounded due-job scans in zerver/management/commands/process_message_review.py and RabbitMQ handlers in zerver/worker/message_review.py. Register recurring execution in puppet/zulip/templates/cron.template.erb, recheck locked state, deduplicate retries and keep network calls outside transactions.

**Checkpoint** Verify migrations, authorization boundaries and durable scheduling before enabling any story in fixtures.

## Phase 3: US1 — Open a channel to newcomers (P1, internal MVP)

**Goal and independent test** Configure two channels with a seven-day threshold. Compare guest, six-day and seven-day sends, trusted users and denied posts. Invalid reviewer settings must roll back.

### Tests

- [ ] T010 [P] [US1] Cover settings and send contracts in zerver/tests/test_message_review.py including all policies, nested groups, dependent Nobody changes, bot owners, exempt roles, age boundaries, denied posts, old clients, ordinary DMs and concurrent last-slot sends.
- [ ] T011 [P] [US1] Exercise scheduled and integration paths in zerver/tests/test_message_send.py and private file access, reuse and cleanup in zerver/tests/test_upload.py. Check foreign realms and unrelated admins.

### Implementation

- [X] T012 [US1] Implement channel and realm settings reads and atomic writes in zerver/views/message_review.py and zproject/urls.py with existing waiting-period permissions, admin checks, effective group validation on dependent changes and audited before/after values in zerver/actions/message_review.py.
- [X] T013 [US1] Route T001 callers via zerver/actions/message_send.py and zerver/actions/scheduled_messages.py after ordinary validation. Evaluate policy against effective owner, lock actual sender for cross-channel quota, render privately without previews and atomically reserve files, create history and enqueue jobs without ordinary delivery.
- [X] T014 [US1] Expose supports_message_review and ordinary versus held responses in zerver/views/message_send.py including pre-insert upgrade refusal and actionable limit errors. Document send and settings in zerver/openapi/zulip.yaml and api_docs/send-message.md.
- [X] T015 [P] [US1] Add translated Review controls to Channel settings → Permissions in web/src/stream_edit.ts and web/templates/message_review_settings.hbs using existing group pickers. Expose the organization limit in web/src/settings_org.ts and surface validation failures without losing prior values.

**Checkpoint** Run quickstart scenario 1 with fixtures. Keep production enablement closed.

## Phase 4: US2 — Correct or withdraw a private submission (P1)

**Goal and independent test** Use three sessions and a seeded claim. Edit twice, reconnect, withdraw and restore locally. Only authorized sessions see changes and no delivery or draft survives.

### Tests

- [ ] T016 [P] [US2] Test mine, detail, history, PATCH, withdrawal, stale versions, quota recovery, hidden notes and exclusion from retrieval, search, unread, Inbox, Recent conversations and digests in zerver/tests/test_message_review.py.
- [ ] T017 [P] [US2] Test opt-in initial pages, targeted events, replay, resets and revocation in zerver/tests/test_events.py and HTTP/event ordering, claim labels and restore in web/tests/message_review_store.test.cjs.
- [ ] T018 [P] [US2] Test generic mention and alert-word transport preferences, opaque destinations, duplicate jobs and publication suppression in zerver/tests/test_message_review_alerts.py.

### Implementation

- [X] T019 [US2] Implement sender-only repeated edits and withdrawal in zerver/actions/message_review.py. Revalidate topic, source and files, swap reservations, preserve claim clock and expiry, invalidate obsolete decisions, reschedule classification and erase withdrawn payload immediately.
- [X] T020 [US2] Implement scoped list, detail, history, edit and withdrawal routes in zerver/views/message_review.py and zproject/urls.py with authorized cursor pagination, full distinct counts, terminal redaction and contract errors. Document in zerver/openapi/zulip.yaml.
- [X] T021 [US2] Implement opt-in registration, versioned upsert/remove/reset replay and local_id reconciliation in zerver/lib/events.py and zerver/lib/event_schema.py. Target current and revoked viewers appropriately from zerver/actions/message_review.py.
- [X] T022 [P] [US2] Resolve personal and group mentions and alert words at submission in zerver/actions/message_send.py. Deliver generic preference-aware desktop, push and mail alerts in zerver/worker/message_review.py with opaque ordinary-history links via zerver/views/message_review.py and per-recipient transport receipts.
- [X] T023 [US2] Build separate pending state in web/src/message_review_store.ts and web/src/server_events_dispatch.js with idempotent replay, reconnect refetch and immediate eviction. Handle held success before numeric ID and notification-link logic in web/src/compose.ts.
- [X] T024 [US2] Merge sender-only placeholders by original time into relevant feeds in web/src/message_review.ts and web/templates/message_review_pending.hbs. Add Waiting for review and In review labels, private list, history, ordinary edit controls with review saves and immediate optional Restore to compose box from local state.

**Checkpoint** Verify quickstart scenarios 2–3 using fixture claim transitions until US3.

## Phase 5: US3 — Decide as a team (P1)

**Goal and independent test** Transfer one of two posts across channels, verify isolated access, race approvals and privately reject another post. Expect one ordinary delivery and no rejected payload disclosure.

### Tests

- [ ] T025 [P] [US3] Test queue, metadata-only release, claim, onward transfer, eligibility loss, lease and expiry boundaries, purge and mixed bulk sizes 1/50/51 in zerver/tests/test_message_review.py.
- [ ] T026 [P] [US3] Race independent approvals, edits and withdrawal in zerver/tests/test_message_review_transactions.py. Verify posting failure rollback, policy disablement, fresh IDs, sync, unread, alert deduplication and subsequent reaction, reply, edit, move and deletion.
- [ ] T027 [P] [US3] Cover badge, counts, selection, skipped outcomes and live access loss in web/tests/message_review_queue.test.cjs and multi-session flows in web/e2e-tests/message_review.ts.

### Implementation

- [X] T028 [US3] Implement claim, transfer with private note, holder activity, admin or holder release and synchronous plus scheduled lease checks in zerver/actions/message_review.py and zerver/worker/message_review.py. Invalidate delegation on role, group and deactivation changes via zerver/actions/users.py and zerver/actions/user_groups.py.
- [X] T029 [US3] Implement direct or holder-only atomic approval in zerver/actions/message_review.py and zerver/actions/message_send.py. Revalidate latest reviewed revision, author rights, topic and files, preserve client and send time, transfer reservations and suppress only previously delivered alerts. Leave failures pending with actionable errors.
- [X] T030 [US3] Implement rejection and automatic Expired resolution in zerver/actions/message_review.py. Send the specified private notice with optional reason and schedule restricted retention and purge of content, private files, derivatives, notes and diagnostics in zerver/worker/message_review.py.
- [X] T031 [US3] Complete queue and admin scopes, individual actions and ordered mixed-channel bulk results in zerver/views/message_review.py, zproject/urls.py and zerver/openapi/zulip.yaml. Validate entire selection before per-item transactions and expose outcome and time on competing decisions.
- [X] T032 [US3] Build eligible Review queue navigation in web/src/left_sidebar_navigation_area.ts and web/src/message_review_queue.ts with live all-pending badge, per-channel totals, oldest-first pagination and deduplicated delegated items.
- [X] T033 [US3] Render current role-specific details, files, holder, private History, transfer, release, direct and bulk controls in web/templates/message_review_queue.hbs and web/src/message_review_queue.ts. Show stale refresh and individual failures. Style responsive rows in web/styles/message_review.css.

**Checkpoint** Run quickstart scenarios 3–4 and the expiry and purge portion of scenario 6.

## Phase 6: US4 — Decide from email and trust a sender (P2)

**Goal and independent test** Open captured mail signed out on a phone. Preview without mutation, trust once, verify future bypass, sender-only withdrawal and status-only replay.

### Tests

- [ ] T034 [P] [US4] Test preferences, offline resets, grouped cadence, claimed exclusions, previews, switched actions, stale snapshots, revoked grants and competing POSTs in zerver/tests/test_message_review_email.py.
- [ ] T035 [P] [US4] Test trust target changes, shared and system groups, naming collisions, bot owners, concurrent creation and approval rollback in zerver/tests/test_message_review_trust.py.

### Implementation

- [X] T036 [US4] Add preferences in zerver/models/users.py and grants and recipient cadence in zerver/models/message_review.py with migrations under zerver/migrations/ per data-model.md — UserProfile.review_push, UserProfile.review_digest, ReviewEmailGrant.token_digest, ReviewEmailGrant.submission, ReviewEmailGrant.recipient, ReviewEmailGrant.role, ReviewEmailGrant.revision, ReviewEmailGrant.allowed_actions, ReviewEmailGrant.authority_generation, ReviewEmailGrant.expires_at, ReviewEmailGrant.revoked_at and ReviewEmailGrant.terminal_status.
- [X] T037 [US4] Implement confirmed trust in zerver/actions/message_review.py and zerver/views/message_review.py. Lock stream then group, verify target, create channel-admin-managed trusted senders group when needed and audit scoped effective-sender membership atomically with approval. Expose eligible targets and shared-use warnings in web/src/message_review_queue.ts.
- [X] T038 [US4] Issue and revoke grants on authority and state changes in zerver/actions/message_review.py. Implement read-only token GET and explicit CSRF-protected POST in zerver/views/message_review_email.py and zproject/urls.py with redacted logging, no-store and no-referrer, live role and revision checks, route attribution and bounded receipts.
- [X] T039 [P] [US4] Build translated signed-out phone confirmation and outcome views in templates/zerver/message_review_email.html without third-party assets. Support action switching, latest snapshot reconfirmation, authorized destination and status-only revisits.
- [X] T040 [US4] Implement preference PATCH and sync in zerver/views/user_settings.py and zerver/lib/events.py and eligible reviewer controls in web/src/settings_notifications.ts. Document settings and trust contracts in zerver/openapi/zulip.yaml.
- [X] T041 [US4] Track continuous offline intervals in zerver/worker/message_review.py. Send one pending sender reminder after 15 minutes and regroup unclaimed reviewer work at most once per ten minutes per recipient. Deliver count-only push and current digest snapshots with role-specific links in templates/zerver/emails/message_review.html and templates/zerver/emails/message_review.txt.

**Checkpoint** Run quickstart scenario 5 with captured mail and a signed-out mobile browser.

## Phase 7: US5 — Route uncertain posts to people (P2)

**Goal and independent test** Test synthetic input and mock each verdict, timeout and delayed response after an edit. Only current eligible decisions apply and exceptions remain actionable.

### Tests

- [ ] T042 [P] [US5] Test service authorization, settings combinations, synthetic preview, exact outbound schema, malformed responses, deadlines, retry timing and obsolete results after edit, claim, release or closure in zerver/tests/test_message_review_classifier.py.
- [ ] T043 [P] [US5] Test safe preview display, inherited settings and live fallback reasons in web/tests/message_review_classifier.test.cjs.

### Implementation

- [X] T044 [US5] Add service registry in zerver/models/message_review.py and references in zerver/models/realms.py and zerver/models/streams.py with migrations under zerver/migrations/ per data-model.md — ReviewService.realm, ReviewService.display_name, ReviewService.endpoint, Realm.default_classifier, Stream.classifier_mode and Stream.service.
- [X] T045 [US5] Persist attempts in zerver/models/message_review.py with migration under zerver/migrations/ per data-model.md — ReviewClassification.submission, ReviewClassification.revision, ReviewClassification.service, ReviewClassification.claim_generation, ReviewClassification.attempt, ReviewClassification.deadline, ReviewClassification.verdict, ReviewClassification.reason and ReviewClassification.error.
- [X] T046 [US5] Implement the shared synthetic and real request schema in zerver/lib/message_review_classifier.py via OutgoingSession with deployment-approved proxy destinations, no redirects or automatic retries, total deadline and strict verdict parsing. Send only file metadata.
- [X] T047 [US5] Add audited registry, default, channel selection and authorized synthetic test routes in zerver/views/message_review.py, zproject/urls.py and zerver/openapi/zulip.yaml. Return status, elapsed time and plain-text preview capped at 2,000 characters even on invalid verdicts.
- [X] T048 [US5] Dispatch on hold and edit before reminders in zerver/worker/message_review.py. Retry only connection failures and 5xx once after 30 seconds. Recheck deadline, revision, claim generation and pending unclaimed state before applying attributed decisions via zerver/actions/message_review.py or emitting sanitized human fallback.
- [X] T049 [US5] Add translated organization service and default controls in web/src/settings_org.ts, channel modes and synthetic preview in web/src/stream_edit.ts and live reviewer-only verdicts, reasons and errors in web/src/message_review_queue.ts.

**Checkpoint** Run quickstart scenario 6 with mocked services and verify normal human review without configuration.

## Phase 8: Polish & cross-cutting concerns

- [X] T050 [P] Implement metadata-only daily UTC metrics in analytics/lib/counts.py and verify creation versus resolution dates, median elapsed time, ratio with undefined zero denominator, expiry, withdrawals and classifier/email shares against audit fixtures in analytics/tests/test_message_review.py.
- [X] T051 [P] Implement date and partner gating in zerver/lib/message_review.py and admin-only suggestion for new open-signup organizations in web/src/message_review.ts. Test Cloud partners from 2027-02-01, Cloud and Server 12.0-beta1 beta from 2027-03-08, GA target 2027-05-17, Off defaults and pause preserving enforcement and draining in zerver/tests/test_message_review_rollout.py.
- [X] T052 [P] Complete opt-in registration, event, compatibility and endpoint examples in api_docs/real-time-events.md, api_docs/send-message.md and zerver/openapi/zulip.yaml. Run tools/create-api-changelog and pair each public change with its unmerged ZF Changes entry per docs/documentation/api.md.
- [X] T053 [P] Write translated-interface guidance for admins, senders and reviewers in starlight_help/src/content/docs/message-review.md per docs/documentation/helpcenter.md. Cover privacy, shared trust, email authority, fallback and retention.
- [ ] T054 Verify migration and worker deployment, bounded scans and indexed counts, rollback and drain procedures in docs/subsystems/message-review.md. Run provision, migrations, backend suites including all new modules, Node, API, Puppeteer and lint commands per specs/001-message-review/quickstart.md.
- [ ] T055 Execute specs/001-message-review/quickstart.md scenarios 1–7 in multiple sessions, keyboard, RTL, light and dark themes and narrow screens. Coordinate external native client parity and record privacy, concurrency and unaided partner outcomes against SC-03–05 before rollout.
- [X] T056 Implement the GA report in analytics/management/commands/message_review_report.py and validate with analytics/tests/test_message_review.py against specs/001-message-review/plan.md. At cutoff apply the 30-day partner schedules, report outstanding counts, check each working-hours approval median under ten minutes and pooled moderator deletion rate below 1% before GA.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → (US4 and US5) → polish and release checks.

T001 and T002 can overlap. T008 can overlap T007 after T006. Within stories write the listed tests first, then implement in order except independent batches below. Run focused checks at each checkpoint. US2 uses fixture claims until US3. US4 and US5 reuse US3 decisions and may proceed independently with serialized edits to shared models, workers, API files and migrations. T050–T053 can overlap. Complete release checks before opening the gate.

## Parallel examples by story

| Story | Independent tasks |
| --- | --- |
| US1 | T010 and T011, then T014 and T015 after T013 |
| US2 | T016–T018, then T021 and T022 after T020 |
| US3 | T025–T027 across separate suites |
| US4 | T034 and T035, then T038 and T039 after T037 |
| US5 | T042 and T043 across backend and web |

## Implementation strategy

Validate US1 privately as the smallest policy and hold increment. Add sender controls and team decisions for the complete P1 workflow. Integrate mail and classification separately before rollout. Keep tests, API changes and their changelog entries together in each coherent increment using T052 throughout. Coordinate native releases outside this checkout. Partner sign-off and measured GA results require real participants and elapsed observation time.

## Implementation and verification notes

The Help Center uses MDX here. Recurring processing uses the single frontend
Puppet class. New open-signup organizations see the suggestion during their
first seven days. Service endpoints require an operator HTTPS allowlist.
The rollout remains closed by default.

Provisioning, migration consistency, focused Django tests, the Node suite,
API tests and OpenAPI validation ran locally. The browser fixture uses a real
login and an intercepted queue response. It cannot establish multi-session
delivery or native client parity. The independent database race covers
rejection versus withdrawal. Remaining test tasks require broader coverage
than these checks provide. Repository-wide gitlint lacks upstream/main.
External native and unaided partner acceptance remain unverified.
