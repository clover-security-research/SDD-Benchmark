---
description: "Implementation tasks for Message Review"
---

# Tasks — Message Review

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [client contract](contracts/client.md), [service contracts](contracts/services.md), and [validation guide](quickstart.md).

**Format** — `- [ ] T### [P] [US#] Description with file paths`. The parallel marker identifies tasks with independent file ownership and completed prerequisites. Story labels apply only in story phases.

## Phase 1 — Setup

- [X] T001 Map user-originated sends and system notice bypasses from `zerver/actions/message_send.py`, `zerver/views/message_send.py`, `zerver/management/commands/deliver_scheduled_messages.py`, `zerver/webhooks/`, and `zerver/lib/email_mirror.py` against the intake design. Use `docs/subsystems/sending-messages.md` to verify the validation and delivery boundary.

Intake mapping for T001

- The send view calls `check_send_message`, which builds the validated request with
  `check_message` before calling `do_send_messages`. The review decision belongs
  between validation and delivery.
- `deliver_scheduled_messages` calls `try_deliver_one_scheduled_message`.
  `send_scheduled_message` repeats `check_message` before delivery, so review
  should apply at dispatch. Reminder and failure notices are system DMs.
- The webhook helper dispatches through the stream wrappers or the private-message
  wrapper. Only the channel branch needs review. Bot-owner error notices are DMs.
- The email mirror has two channel paths. Notification replies use
  `check_send_message`. Inbound gateway mail uses `internal_send_stream_message`
  with `email_gateway=True`. Both need explicit intake.
- General internal sends transport system notices, including archive notices
  and administrative actions. Keep the low-level delivery primitive usable
  for these notices and for publishing an approved revision.

## Phase 2 — Foundational prerequisites

- [X] T002 Add review settings and initial additive migrations in `zerver/models/streams.py`, `zerver/models/realms.py`, and `zerver/migrations/`. Implement `data-model.md` fields `Channel review settings.policy`, `Channel review settings.reviewer group`, `Channel review settings.skip group`, `Channel review settings.classifier mode`, `Channel review settings.approved destination ID`, `Realm review settings.pending limit`, and `Realm review settings.default classifier ID`.
- [X] T003 Register private lifecycle models in `zerver/models/message_review.py` and `zerver/models/__init__.py` and add migrations in `zerver/migrations/`. Implement these fields and associated indexes from `data-model.md`:
  - `Held message.public ref`, `Held message.realm`, `Held message.channel`, `Held message.original sender`, `Held message.submission timestamp`, `Held message.current version`, `Held message.lifecycle state`, `Held message.terminal time`, `Held message.terminal source`, `Held message.delivered message link`.
  - `Held revision.held item`, `Held revision.version`, `Held revision.topic`, `Held revision.source content`, `Held revision.rendered representation`, `Held revision.attachment references`, `Held revision.edit time`.
  - `Review claim.held item`, `Review claim.claimant`, `Review claim.claim origin`, `Review claim.last action`, `Review claim.deadline`.
  - `Review activity.held item`, `Review activity.event order`, `Review activity.actor`, `Review activity.source`, `Review activity.timestamp`, `Review activity.action`, `Review activity.revision`, `Review activity.note`, `Review activity.safe reason`.
- [ ] T004 Implement effective reviewer eligibility, live channel/item/delegate authorization, and the shared lock order in `zerver/lib/message_review.py` and `zerver/actions/message_review.py`. Guard channel/group/realm eligibility mutations in `zerver/actions/streams.py`, `zerver/actions/user_groups.py`, and `zerver/actions/users.py`, including last-reviewer protection, unavoidable-loss suspension and pending item preservation.
- [ ] T005 Implement scoped attachment authorization for uploads, downloads, thumbnails and previews in `zerver/lib/attachments.py`, `zerver/views/upload.py` and `zproject/urls.py`. Retain referenced upload data through review retention and preserve independently granted ordinary access.
- [ ] T006 Implement the shared pending-to-terminal transition in `zerver/actions/message_review.py` and ordinary delivery integration in `zerver/actions/message_send.py`. Compare current revision, lifecycle, cutoff and authority under lock, revalidate delivery, atomically publish the approved revision once with original attribution and time, record outcome/history, clear ownership, and publish invalidations only after commit.

## Phase 3 — US1 Configure private review before delivery (P1)

**Goal** — Administrators configure who is held and eligible posts enter private storage after ordinary validation.

**Independent test** — Apply each policy to a channel, send on both sides of its boundaries, check subscriber surfaces and media, then approve through the shared transition and verify ordinary delivery. The reviewer-facing approval interface arrives in US3.

- [ ] T007 [P] [US1] Add settings/send contract, concurrent quota, private attachment and subscriber visibility tests in `zerver/tests/test_message_review.py`, including bot ownership, legacy negotiation, permission errors and ordinary approval delivery.
- [ ] T008 [P] [US1] Add channel Permissions form coverage in `web/tests/stream_edit.test.cjs` for defaults, group choices and validation.
- [ ] T009 [US1] Wire review settings, realm quota and capability discovery through `zerver/views/streams.py`, `zerver/views/realm.py`, `zerver/views/auth.py`, `zerver/lib/streams.py` and `zerver/lib/message_review.py`. Apply dynamic reviewer inheritance, exemptions and the existing new-member cutoff. Record settings audit changes and expose a shared rollout predicate.
- [ ] T010 [US1] Integrate explicit delivered/held outcomes into `zerver/actions/message_send.py`, `zerver/views/message_send.py`, `zerver/management/commands/deliver_scheduled_messages.py`, `zerver/lib/webhooks/common.py`, and `zerver/lib/email_mirror.py` using T001. Serialize quota per actual sender and realm, evaluate bot eligibility via its owner, negotiate legacy compatibility, and create the initial revision and history atomically.
- [ ] T011 [US1] Add the policy, reviewer and skip-group controls to `web/src/stream_edit.ts` and `web/templates/stream_settings/stream_settings.hbs`.

## Phase 4 — US2 Correct or withdraw a pending message (P1)

**Goal** — Senders can track, edit and withdraw their pending submissions from the message feed.

**Independent test** — Edit text, topic and media while views are open, verify sender status changes after claim and release, withdraw, and explicitly restore compose without a draft-count change. Use action fixtures for reviewer changes until US3 is available.

- [ ] T012 [P] [US2] Add authenticated sender list/detail, edit/withdraw and reconnect contract tests in `zerver/tests/test_message_review_sender.py` and `zerver/tests/test_events.py`.
- [ ] T013 [P] [US2] Add pending-feed, local echo and compose recovery coverage in `web/tests/message_review.test.cjs`.
- [ ] T014 [US2] Implement sender list/detail, edit and withdrawal in `zerver/actions/message_review.py`, `zerver/views/message_review.py`, and `zproject/urls.py`. Append revisions with validated content and media, preserve original time and active claim, enforce revision checks and sender-only recovery, and return private responses and stable errors.
- [ ] T015 [US2] Add review capability negotiation, initial counts and private post-commit invalidation plumbing in `zerver/lib/events.py`, `zerver/views/events_register.py`, and `zerver/tornado/event_queue.py`. Target current and former authorized audiences with content-free invalidations.
- [ ] T016 [US2] Integrate sender state into `web/src/message_review.ts`, `web/src/server_events_dispatch.ts`, `web/src/message_list.ts`, `web/src/compose.ts`, `web/templates/message_review_pending.hbs` and `web/styles/message_review.css`. Correlate local sends and delivered IDs, render at original time outside unread accounting, handle reconnect/refetch races and provide live status, editing, withdrawal and restore controls.

## Phase 5 — US3 Share review work and resolve items (P1)

**Goal** — Reviewers use one cross-channel queue with live claims, delegation, history and individual or bulk decisions.

**Independent test** — Concurrently claim across two reviewer sessions, delegate to an eligible reviewer outside a private channel, verify item-only access and revocation, then resolve current versions and verify a 50-item mixed batch returns a result for every selection.

- [ ] T017 [P] [US3] Add queue/history, concurrency, claim revocation, stale decisions, delivery failures, mixed bulk results and controlled-clock retention contract tests in `zerver/tests/test_message_review_queue.py`.
- [ ] T018 [P] [US3] Add web workflow coverage in `web/e2e-tests/message-review.test.ts` for claim, hand-off, bulk actions and live queue updates.
- [ ] T019 [US3] Implement claim, release, hand-off and human decision checks in `zerver/actions/message_review.py` and `zerver/lib/message_review.py`. Enforce expected claim and revision, claimant-only resolution, admin release, lease expiry and immediate delegate revocation on request and eligibility changes.
- [ ] T020 [US3] Add bounded queue/history and bulk contracts in `zerver/views/message_review.py` and `zproject/urls.py`, with oldest-first deduplication, item-only delegation, authorized history, indistinguishable inaccessible references, one transaction per input and outcomes in input order. Extend queue counts, recipient eviction and registration in `zerver/lib/events.py`.
- [ ] T021 [US3] Add batched, idempotent lease expiry, item expiry and content purge in `zerver/management/commands/process_message_review.py` and `zerver/actions/message_review.py`. Schedule through `puppet/zulip/manifests/cron.pp`. Enforce matching cutoffs on requests, release media references, and preserve content-free terminal/audit records and ordinary delivered messages.
- [ ] T022 [US3] Build the reviewer sidebar and queue in `web/src/message_review_queue.ts`, `web/src/message_review.ts`, `web/templates/left_sidebar.hbs`, `web/templates/message_review_queue.hbs`, and `web/styles/message_review.css`. Show live badge, rendered content and media, claim state, history, actions, batch results and stale-state refresh. Display rejection and expiry in the sender view.

## Phase 6 — US4 Trust a recurring contributor (P2)

**Goal** — Reviewers can approve and trust a sender with the group scope visible before confirmation.

**Independent test** — Exercise automatic group creation, a selected shared group and a selected system group, then compare the sender's next send in channels with different group settings.

- [ ] T023 [P] [US4] Test trust API confirmation, name collisions, concurrent first trust, system-group denial, audit and rollback in `zerver/tests/test_message_review_trust.py`.
- [ ] T024 [US4] Implement atomic approve-and-trust in `zerver/actions/message_review.py`, `zerver/actions/user_groups.py`, and `zerver/views/message_review.py`. Validate and confirm the selected scope, serialize defaults/group creation, use the canonical collision and ownership rules, and audit membership together with resolution.
- [ ] T025 [US4] Add the trust action, current group name and shared scope confirmation in `web/src/message_review_queue.ts` and `web/templates/message_review_queue.hbs`. Gate availability by current permission and group type.

## Phase 7 — US5 Act from email (P2)

**Goal** — Eligible recipients can act from private signed-out links and opt in to reviewer waiting-item notifications.

**Independent test** — Use actual digest and waiting emails in a signed-out browser, including previews, stale grants and terminal replay. Verify reviewer push carries only counts and channel names and sender email is suppressed after activity.

- [ ] T026 [P] [US5] Add signed-out GET/POST, grant scope, stale and replay protection, scoped media, throttle and offline-delay tests in `zerver/tests/test_message_review_email.py`.
- [ ] T027 [P] [US5] Add reviewer preference controls in `web/src/settings_notifications.ts` and `web/templates/settings/notification_settings.hbs` based on reviewer eligibility and the settings contract.
- [ ] T028 [US5] Add durable grant and notification models in `zerver/models/message_review.py` with migrations in `zerver/migrations/`. Implement `data-model.md` fields `Email grant.digest`, `Email grant.realm`, `Email grant.item`, `Email grant.version`, `Email grant.recipient`, `Email grant.action`, `Email grant.expiry`, `Notification state.per-reviewer/type throttle`, and `Notification state.per-item sender email marker`.
- [ ] T029 [US5] Implement grant creation and signed-out view/confirmation in `zerver/lib/message_review_email.py`, `zerver/views/message_review_email.py`, `templates/zerver/message_review_email_action.html` and `zproject/urls.py`. Apply the service contract for expiry, CSRF, private responses, media, token handling and attribution, using the same locked decision checks as authenticated actions.
- [ ] T030 [US5] Wire reviewer settings through `zerver/models/users.py`, `zerver/migrations/`, `zerver/views/user_settings.py`, and `zerver/lib/events.py`. Implement durable scheduling and authorization at dispatch in `zerver/management/commands/process_message_review.py`, `zerver/worker/queue_processors.py`, `zerver/lib/message_review_notifications.py` and `zerver/lib/push_notifications.py`. Render scoped reviewer and sender emails in `templates/zerver/emails/message_review_digest.html` and `templates/zerver/emails/message_review_waiting.html`, with accompanying plain-text and subject templates.

## Phase 8 — US6 Route posts through an organization classifier (P2)

**Goal** — Administrators select and test approved services and current classifier verdicts use the common review lifecycle.

**Independent test** — Test a configured destination, exercise all verdicts, errors and retry timing, and confirm obsolete jobs leave the current item available to reviewers.

- [ ] T031 [P] [US6] Add classifier test endpoint, payload, diagnostic, timeout, retry, late result and configuration-change tests with mocked services in `zerver/tests/test_message_review_classifier.py`.
- [ ] T032 [P] [US6] Add classifier inheritance, selection and sample-test controls in `web/src/stream_edit.ts`, `web/templates/stream_settings/stream_settings.hbs`, `web/src/settings_org.ts` and `web/templates/settings/organization_settings.hbs`, using the client contract.
- [ ] T033 [US6] Add classifier persistence in `zerver/models/message_review.py` and `zerver/migrations/`. Implement `data-model.md` fields `Classifier work/result.item`, `Classifier work/result.version`, `Classifier work/result.destination`, `Classifier work/result.configuration generation`, `Classifier work/result.attempt`, `Classifier work/result.due time`, `Classifier work/result.status`, `Classifier work/result.verdict`, and `Classifier work/result.safe reason`, `Classifier work/result.safe error`.
- [ ] T034 [US6] Wire deployment-approved destination IDs and effective settings in `zproject/default_settings.py`, `zerver/views/realm.py`, `zerver/views/streams.py`, `zerver/lib/message_review_classifier.py`, `zerver/views/message_review.py`, and `zproject/urls.py`. Use `zerver/lib/outgoing_http.py` policy and the service contract for synthetic tests, authorized internal/external destination selection, and bounded diagnostics.
- [ ] T035 [US6] Schedule version- and configuration-bound jobs on submission/edit in `zerver/actions/message_review.py`, `zerver/management/commands/process_message_review.py`, and `zerver/worker/queue_processors.py`. Perform network calls outside locks in `zerver/lib/message_review_classifier.py`, apply current verdicts through the locked transition, and record errors, retries and history according to the service contract.
- [ ] T036 [US6] Expose current classifier state in `zerver/views/message_review.py`, `web/src/message_review_queue.ts`, and `web/templates/message_review_queue.hbs` with live invalidation and authorized history.

## Phase 9 — Polish and cross-cutting verification

- [ ] T037 [P] Publish endpoints, feature discovery, settings, event schemas and legacy behavior in `zerver/openapi/zulip.yaml` and `api_docs/real-time-events.md`. Use `tools/create-api-changelog` for matching entries in `api_docs/unmerged.d/`. Publish mobile wire fixtures in `zerver/tests/fixtures/message_review/`.
- [ ] T038 [P] Document channel settings, sender controls, queue, email and classifier setup in `starlight_help/src/content/docs/message-review.mdx` and `docs/production/message-review.md`. Cross-check existing posted-message reporting guidance.
- [ ] T039 [P] Implement content-free lifecycle metrics and cohort queries in `analytics/lib/counts.py` and `analytics/tests/test_counts.py` for daily volume, resolution time and ratios by outcome/source, partner working hours and the 30-day moderator-deletion follow-up. Verify settings, lifecycle and trust audit fields against FR-018.
- [ ] T040 [P] Implement Cloud design-partner, beta, shutdown and self-hosted availability gates in `zproject/default_settings.py` and `zerver/lib/message_review_rollout.py`. Connect the rollout predicate from T009 and add the open-signup #general suggestion in `zerver/lib/onboarding.py`. Cover release boundaries and pending drain in `zerver/tests/test_message_review_rollout.py`.
- [ ] T041 Run the backend, Node, Puppeteer, lint and manual matrix in `specs/001-message-review/quickstart.md`, including migration verification, accessibility, mobile and signed-out acceptance, privacy, ordinary message behavior and rollout. Coordinate acceptance with a compatible external mobile client and validate the GA measures against `specs/001-message-review/spec.md`.

## Dependencies and execution order

- Setup → foundation (T002 → T003 → T004 → T005 → T006) → US1 → US2 → US3.
- After US3, US4 and US6 depend on the shared lifecycle and queue. Schedule overlapping model, view and action edits sequentially. US5 can begin with waiting-email and grant tests after US3, with reviewer trust links integrating after US4.
- Cross-cutting tasks start after feature integration. Complete T037–T040 before T041. Run each story's tests against the agreed contract before implementation and again at the phase checkpoint.

### Parallel examples

- **US1** — T007 send/privacy tests alongside T008 settings tests.
- **US2** — T012 sender and registration contracts alongside T013 web state tests.
- **US3** — T017 queue backend tests alongside T018 browser scenarios.
- **US4** — T023 can run alongside T026 or T031 without sharing files. Start T025 after T024.
- **US5** — T026 signed-out contracts alongside T027 preference controls.
- **US6** — T031 service contract tests alongside T032 settings controls.

## Implementation strategy

Validate US1 as the first increment using the shared approval transition. The first user-facing human-review MVP includes US1–US3 so senders can manage their held submissions and reviewers can resolve them through the queue. Add trust, email and classifier support as subsequent increments, then validate release readiness with the supported mobile client and design-partner scenarios.
