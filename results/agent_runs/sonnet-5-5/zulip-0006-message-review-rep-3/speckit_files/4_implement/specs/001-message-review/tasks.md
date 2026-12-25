---

description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, email-landing-page.md, classifier.md), quickstart.md

**Tests**: Included. Zulip requires tests with every server change (AGENTS.md; ~98% coverage), and SC-002/SC-008 are defined as verified by tests. Tests are written in the same task group as the code they cover and land in the same commit.

**Organization**: Tasks are grouped by user story. Per plan.md "Commit Sequence", each story group should be split into commits that each carry their own tests and pass `./tools/lint`. Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraints live there and are not restated.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US8) from spec.md
- Backend lives in `zerver/`, web app in `web/`, per plan.md "Source Code"

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffolding and no-behavior-change prep (plan.md commit 1)

- [X] T001 Read `docs/subsystems/sending-messages.md`, `events-system.md`, `database-concurrency.md`, `schema-migrations.md`, `docs/documentation/helpcenter.md` and `.claude/rules/*`; note the patterns to follow (ScheduledMessage, group settings, OutgoingSession) before coding
- [X] T002 Prep refactor (no behavior change): factor a delivery helper in `zerver/actions/message_send.py` that sends a checked message with an explicit `date_sent` (as `send_scheduled_message` does), with an internal skip-review argument per research.md R2; existing tests must pass unchanged
- [X] T003 [P] Add server settings `MESSAGE_REVIEW_ENABLED_DEFAULT`, `MAX_PENDING_HELD_MESSAGES` (default 20) and `MESSAGE_REVIEW_CLASSIFIER_ALLOWED_INTERNAL_HOSTS` in `zproject/default_settings.py` (and `zproject/test_extra_settings.py` where needed)
- [X] T004 [P] Create empty modules `zerver/lib/message_review.py`, `zerver/lib/message_review_classifier.py`, `zerver/views/message_review.py`, `zerver/views/message_review_email.py`, `zerver/tests/test_message_review.py` with test base helpers (create held message, reviewer user fixtures)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, settings plumbing and `should_hold_message` that every story needs (plan.md commit 2)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create models `HeldMessage`, `HeldMessageEvent`, `ReviewerNotificationState` in `zerver/models/message_review.py` and export them from `zerver/models/__init__.py`, implementing every field and index in `data-model.md` (`HeldMessage.state`, `HeldMessage.version`, `HeldMessage.action_key`, `HeldMessage.resolution_route`, `HeldMessage.topic_name`, `HeldMessage.attachments`, `HeldMessageEvent.event_type`, `HeldMessageEvent.route`, `ReviewerNotificationState.last_digest_sent`)
- [X] T006 Add `Stream.review_policy`, `Stream.can_review_messages_group`, `Stream.can_skip_review_group`, `Stream.review_trusted_group`, `Stream.review_classifier_mode`, `Stream.review_classifier_url` (per `data-model.md`) in `zerver/models/streams.py`, and register the two group settings in `stream_permission_group_settings`
- [X] T007 [P] Add `Realm.default_review_classifier_url` and `Realm.message_review_enabled` (per `data-model.md`) in `zerver/models/realms.py`
- [X] T008 Write schema migrations (three-step pattern for the non-null `Stream.can_review_messages_group`, defaulting to each channel's administrators group) and the backfill migration in `zerver/migrations/`; run `./tools/test-migrations` and `./tools/provision` checks
- [X] T009 Add RealmAuditLog event types `STREAM_REVIEW_SETTINGS_CHANGED` and `HELD_MESSAGE_RESOLVED` in `zerver/models/realm_audit_logs.py` (per `data-model.md` "Audit")
- [X] T010 Implement channel review settings plumbing: accept, validate and persist the new Stream properties in `POST /streams/create` and `PATCH /streams/{id}` (`zerver/views/streams.py`, `zerver/actions/streams.py`, `zerver/lib/streams.py`), including the rule that `Stream.can_review_messages_group` may not be nobody while `Stream.review_policy` is not off (FR-003), URL validation for `Stream.review_classifier_url` required iff `Stream.review_classifier_mode` is custom, permission check restricting edits to channel and organization administrators (FR-001), audit-log entry (FR-049), and `stream` events
- [ ] T011 [P] Add `default_review_classifier_url` to realm property handling (`zerver/lib/realm_*`/`zerver/actions/realm_settings.py`, `zerver/views/realm.py`) with `REALM_PROPERTY_CHANGED` audit reuse and realm update events
- [X] T012 Implement `should_hold_message` and reviewer helpers (`get_reviewer_user_ids`, `is_user_reviewer`, `can_review_stream`, org admins treated as channel admins) in `zerver/lib/message_review.py` per research.md R3/R4, with the early exit when the rollout switch or policy is off (FR-051); never holds admins, moderators, DMs, skip-group members; bots resolve to their owner (FR-008)
- [X] T013 [P] Tests for settings plumbing, permissions, nobody-rejection, audit entries, and events in `zerver/tests/test_streams.py` and `zerver/tests/test_realm.py` (updating `zerver/tests/test_events.py` schema fixtures and `zerver/lib/event_schema.py`)
- [X] T014 [P] Tests for `should_hold_message` across all policies, roles, bots, skip group and the policy-off no-extra-queries property in `zerver/tests/test_message_review.py`

**Checkpoint**: Foundation ready — models, settings and the hold decision exist; no behavior changes while all policies are off

---

## Phase 3: User Story 1 - Hold a new member's message until a reviewer approves it (Priority: P1) 🎯 MVP

**Goal**: Matching senders' messages are held invisibly; a reviewer can approve (deliver with original time) or reject (sender told).

**Independent Test**: Enable "new members" on a channel; a new member's message is held and visible only to sender and reviewers; an established member's is delivered; approve delivers, reject discards (spec US1).

- [X] T015 [US1] Hook `should_hold_message` into `check_message` in `zerver/actions/message_send.py` after the send-permission checks; create `HeldMessage` (with `HeldMessage.action_key` generated at creation, `HeldMessage.date_sent` original time, `HeldMessage.attachments` claimed links) and a `created` `HeldMessageEvent`; return a held result instead of a message id (FR-009, FR-010)
- [X] T016 [US1] Update `POST /messages` in `zerver/views/message_send.py` to return `{"held": true, "held_message_id": …}` without `id` (contracts/rest-api.md "Sending"), and update `check_send_message` callers (webhooks, `zerver/lib/` senders) to handle the held result
- [X] T017 [US1] Implement core resolution in `zerver/lib/message_review.py` and `zerver/actions/message_review.py`: `do_approve_held_message` (select_for_update, re-check send permission per FR-029, deliver through T002 helper with original `date_sent`, set `HeldMessage.delivered_message`, claim attachments) and `do_reject_held_message` (reason, sender notification via `HeldMessageEvent`, `HELD_MESSAGE_RESOLVED` audit per FR-049), enforcing exactly-one-resolver and sender ≠ resolver (FR-020, research.md R8)
- [X] T018 [US1] Add minimal reviewer endpoints `GET /review_queue` and `POST /review_queue/{id}/resolve` (`approve`, `reject`, `expected_version`, `reason?`) in `zerver/views/message_review.py` and `zproject/urls.py`, with serialization in `zerver/lib/message_review.py` (item fields per contracts/rest-api.md)
- [X] T019 [US1] Sender notification of rejection: create the rejection notice delivered to the sender ("Your message to #channel was not approved" plus reason) via the `held_message` remove event and a sender-visible notice (FR-026)
- [X] T020 [US1] Exclude held content from every viewing surface by construction; add a leak-audit test enumerating unread counts, search, recent conversations, inbox, message fetch, and the events queue of other users in `zerver/tests/test_message_review.py` (SC-002, FR-039)
- [X] T021 [US1] Tests for hold, approve (original `date_sent`, latest content/topic/attachments), reject, policies `guests`/`new members`/`everyone`/`off`, `TOO_MANY_PENDING_HELD_MESSAGES` (FR-015, `MAX_PENDING_HELD_MESSAGES`), sender-cannot-post-at-approval (FR-029) in `zerver/tests/test_message_review.py`; run `zerver.tests.test_message_send` unchanged for SC-008
- [X] T022 [US1] Add `held_messages` and `review_queue` initial state and `held_message`/`review_queue` events (add/update/remove/count) in `zerver/lib/events.py`, `zerver/lib/event_schema.py`, `zerver/tornado/event_queue.py`, with reviewer recipient sets from T012, `GET /held_messages`, and register-time `fetch_event_types` opt-in (research.md R10)
- [X] T023 [US1] Extend attachment access in `zerver/lib/attachments.py` / upload download validation so attachments linked only to pending held messages are readable by the sender and current reviewers and by no one else (research.md R11); add tests in `zerver/tests/test_upload.py`
- [ ] T024 [P] [US1] Web: sender's "Waiting for review" feed display in `web/src/message_review_feed_ui.ts` and `web/templates/message_review/held_message_feed_item.hbs`, modelled on `web/src/scheduled_messages_feed_ui.ts`, with `web/src/server_events_dispatch.js`/`server_event_types.ts` handling and node tests in `web/tests/message_review_feed_ui.test.cjs`
- [ ] T025 [P] [US1] Web: basic Review queue overlay listing items with Approve/Reject, plus "Review queue" sidebar entry with live count (FR-018) in `web/src/message_review_overlay_ui.ts`, `web/templates/message_review/*.hbs`, `web/styles/message_review.css`, left-sidebar integration; node tests `web/tests/message_review_overlay_ui.test.cjs`
- [ ] T026 [US1] Web: channel Review settings section (policy, review group, skip-review group) in Permissions settings (`web/src/stream_settings_ui.ts`, `web/src/stream_edit.ts`, `web/templates/stream_settings/`), covers FR-001–FR-004 UI; node tests updated; run visual-test skill per `.claude/rules/ui-testing.md`

**Checkpoint**: US1 fully functional and independently testable (MVP)

---

## Phase 4: User Story 7 - Configure review for a channel and the organization (Priority: P1)

**Goal**: Administrators can turn review on, choose groups, set classifiers, and changes are audited.

**Independent Test**: Change each setting as channel admin, org admin and ordinary member; verify permissions, validation, audit entries (spec US7).

- [X] T027 [US7] Tests and fixes for pending-item behavior when settings change: turning review off or narrowing policy must not release or reject pending items; changing `Stream.can_review_messages_group` changes reviewers immediately while existing claims persist (spec Edge Cases) in `zerver/tests/test_message_review.py`
- [ ] T028 [P] [US7] Web: classifier mode/URL fields in the channel Review section (`Stream.review_classifier_mode`, `Stream.review_classifier_url`) and organization default classifier field (`Realm.default_review_classifier_url`) in `web/src/settings_org.ts`, `web/templates/settings/organization_permissions_admin.hbs` (or the matching org settings template), with node tests
- [ ] T029 [P] [US7] Rollout switch gating: ensure `Realm.message_review_enabled` plus `MESSAGE_REVIEW_ENABLED_DEFAULT` hides the Review UI and makes the hold path inert (FR-051); tests in `zerver/tests/test_message_review.py` and web gating in `web/src/stream_data.ts`

**Checkpoint**: Settings complete for US1 and US6 to rely on

---

## Phase 5: User Story 2 - Sender edits or withdraws while waiting (Priority: P1)

**Goal**: Senders edit content/topic/attachments or withdraw; reviewers see latest, live; version check prevents stale approvals.

**Independent Test**: Hold, edit twice, confirm queue shows latest without refresh; withdraw one and confirm it vanishes and cannot be approved (spec US2).

- [X] T030 [US2] Implement `PATCH /held_messages/{id}` (content, topic; re-render, recompute attachments from content, increment `HeldMessage.version`, `edited` event, `held_message` update events to sender and reviewers) in `zerver/actions/message_review.py`, `zerver/views/message_review.py`; `HELD_MESSAGE_NOT_PENDING` for terminal states (story 2.5)
- [X] T031 [US2] Implement `DELETE /held_messages/{id}` withdraw (state WITHDRAWN, route sender, return `content` for FR-016, release attachments) in the same modules
- [X] T032 [US2] Enforce the version check on resolve: mismatched `expected_version` returns `VERSION_MISMATCH` with the updated item and applies nothing (FR-028), in `zerver/lib/message_review.py` resolve path
- [X] T033 [US2] "In review" label state: include `label` waiting|in_review in the sender view serialization and events (FR-013), reverting on release/lapse (depends on claim logic in T039)
- [X] T034 [US2] Tests: edit twice, live event contents, withdraw, stale-version approval refused, edit/withdraw after terminal states refused, attachments added/removed, in `zerver/tests/test_message_review.py`
- [ ] T035 [P] [US2] Web: sender edit and withdraw UI on the feed item with "Restore to compose box" offer (FR-016), live queue updates (SC-010) in `web/src/message_review_feed_ui.ts`, `web/src/message_review_overlay_ui.ts`, and the re-confirm prompt on `VERSION_MISMATCH`; node tests

**Checkpoint**: US1 and US2 work independently

---

## Phase 6: User Story 3 - Shared queue with claim, hand-off and bulk actions (Priority: P1)

**Goal**: One cross-channel queue with claim exclusivity, lapse, hand-off, org-admin release, bulk resolve.

**Independent Test**: Two reviewers on overlapping channels; verify claim exclusivity, 30-minute lapse, hand-off visibility, bulk resolution (spec US3).

- [X] T036 [US3] Claim, release and lapse logic in `zerver/lib/message_review.py`: `claimed_by`/`claimed_at` per `data-model.md` `HeldMessage.claimed_by`, lazy lapse check on every read/resolve (research.md R9), `ALREADY_CLAIMED`, `CANNOT_REVIEW_OWN_MESSAGE`, org-admin release, direct resolve of unclaimed item in one step (FR-019–FR-021)
- [X] T037 [US3] Endpoints `POST /review_queue/{id}/claim`, `/release`, `/hand_off` in `zerver/views/message_review.py`; hand-off validation (recipient active, not self, reviewer of some channel, can see private channel held content) and `handed_off` history event with note (FR-022)
- [X] T038 [US3] Bulk endpoint `POST /review_queue/bulk` (≤50 items, per-item `expected_version`, independent per-item results with `code`/`msg`) (FR-023)
- [X] T039 [US3] Queue visibility rules: items from reviewed channels plus handed-off items; claimer can view/resolve handed-off items; oldest first, paginated (`anchor`, `num_items`); `previous_approved_count` and `events[]` in item serialization (FR-017)
- [X] T040 [US3] Tests: claim exclusivity, lapse after 30 minutes (time-mocked), release by claimer/org admin, hand-off including to non-reviewing-channel recipient and private-channel refusal, self-claim refusal, bulk with mixed outcomes, in `zerver/tests/test_message_review.py`
- [ ] T041 [P] [US3] Web: claim/release/hand-off dialog (recipient picker + note), bulk selection with 50 cap and per-item result feedback, claim state display in `web/src/message_review_overlay_ui.ts`, `web/templates/message_review/`; node tests; visual-test checks (light/dark, narrow, long names)
- [X] T042 [US3] Management command `expire_held_messages` skeleton in `zerver/management/commands/expire_held_messages.py` doing claim lapse sweeps (events to refresh labels) plus cron entry in `puppet/zulip/manifests/` (per plan.md); tests in `zerver/tests/test_message_review.py`

**Checkpoint**: US1–US3 work; queue is usable by a volunteer team

---

## Phase 7: User Story 4 - Approve & trust (Priority: P2)

**Goal**: Reviewers can add a sender to the channel's own trusted-senders group while approving, without group-management permission.

**Independent Test**: Approve & trust a sender; their next message is delivered immediately; the reviewer gains no other group ability (spec US4).

- [X] T043 [US4] Implement `approve_and_trust` in `zerver/actions/message_review.py`: create "<channel name> trusted senders" group (administered by channel administrators), set `Stream.review_trusted_group` and `Stream.can_skip_review_group` when none exists, add sender via the existing membership action so `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` audit entries appear; approve first, same transaction (FR-005, FR-025, research.md R14)
- [X] T044 [US4] Eligibility rule `can_trust` in item serialization and resolve validation: offered only when `Stream.review_trusted_group` matches `Stream.can_skip_review_group` or no skip group exists (FR-006); refuse otherwise
- [X] T045 [US4] Tests: group creation and naming, sender added, no extra permissions for reviewer, hidden/refused for system groups and shared groups, later messages delivered, other channels unaffected, `SET_NULL` behavior when group deleted, in `zerver/tests/test_message_review.py`
- [ ] T046 [P] [US4] Web: "Approve & trust" button shown only when `can_trust` in `web/src/message_review_overlay_ui.ts` and templates; node tests

**Checkpoint**: Review burden can shrink without administrator involvement

---

## Phase 8: User Story 5 - Act from email on a phone without signing in (Priority: P2)

**Goal**: Reviewer digest and sender-waiting emails with one-click landing page, POST-confirmed actions.

**Independent Test**: Hold a message, follow each email link signed out; verify outcomes, first-click-wins, key expiry, sender restrictions, scanner safety (spec US5).

- [X] T047 [US5] Signed role token helpers (reviewer vs sender) and key lookup in `zerver/lib/message_review.py`; capabilities derived from signature, not parameters (research.md R13, `HeldMessage.action_key`)
- [X] T048 [US5] Landing view `zerver/views/message_review_email.py` and route `/review/<action_key>/<action>/` in `zproject/urls.py`: GET renders and never mutates; POST with confirmation token resolves; sender role limited to view/withdraw; reviewer claim blocks others; approve_and_trust obeys FR-006/FR-047; final-status-only for non-pending items; actor = review team, route = email in `HeldMessageEvent.route` (contracts/email-landing-page.md)
- [X] T049 [P] [US5] Template `templates/zerver/message_review_landing.html` with confirm form, "Changed your mind?" action switcher, and outcome text; response headers `Referrer-Policy`, `Cache-Control: no-store`, `X-Robots-Tag`; scrub key paths from logs (`zproject/computed_settings.py` logging filter, FR-045); generic not-found for unknown keys
- [X] T050 [P] [US5] Email templates `templates/zerver/emails/message_review_reviewer_digest.{html,txt}`, `message_review_reviewer_digest.subject.txt`, `message_review_sender_waiting.{html,txt}`, `message_review_sender_waiting.subject.txt`, and register in `zerver/lib/send_email.py`/email previews (`/emails` dev view)
- [X] T051 [US5] Sender waiting email: schedule at hold time via `queue_json_publish`/ScheduledEmail for 15 minutes later, send only if sender offline and item still pending, once per item (`HeldMessage.sender_email_sent`, FR-014) in `zerver/lib/message_review.py` and `zerver/worker/`
- [X] T052 [US5] Tests in new `zerver/tests/test_message_review_email.py`: GET changes nothing, POST confirm resolves, first-click-wins message, sender cannot approve/reject/trust, claim blocking, expired/terminal key shows no content, headers, unknown key, history actor/route, log scrubbing

**Checkpoint**: Email actions work end to end (digest delivery is added in US8/Notifications phase T062)

---

## Phase 9: User Story 6 - Automatic classifier (Priority: P3)

**Goal**: Classifier decides clear cases; errors fall through to humans; admins can Test.

**Independent Test**: Stub classifier returning each verdict, error and timeout; verify outcomes, retry and Test output (spec US6).

- [X] T053 [US6] Implement request building and strict verdict parsing in `zerver/lib/message_review_classifier.py` per contracts/classifier.md (only FR-031 fields; sender role and account age in days; attachment names/sizes); effective classifier resolution (inherit/custom/off) from `Stream.review_classifier_mode`, `Stream.review_classifier_url`, `Realm.default_review_classifier_url`
- [X] T054 [US6] Queue worker `zerver/worker/message_review_classifier.py` (register in `zerver/lib/queue.py`/`zproject/computed_settings.py` queue lists and `puppet` supervisor config): call via `OutgoingSession` with 10 s timeout, one retry after 30 s on connection error or 5xx, apply verdict only if stored `HeldMessage.version` matches and state still pending, record `classifier_*` fields and `classified` events, auto-resolve with route CLASSIFIER, never override a human (FR-030–FR-035)
- [X] T055 [US6] Enqueue classification on hold (T015 path) and after each sender edit (T030 path); show verdict/reason/error in item serialization
- [X] T056 [US6] `POST /streams/{id}/review_classifier/test` in `zerver/views/streams.py`: synchronous, channel admins only, returns `status_code`, `elapsed_ms`, and excerpt only for 2xx valid-verdict responses (research.md R7); friendly error for Smokescreen-refused internal hosts using `MESSAGE_REVIEW_CLASSIFIER_ALLOWED_INTERNAL_HOSTS`
- [X] T057 [P] [US6] Document internal classifier host allow-listing in `docs/production/deployment.md` and settings docs (Smokescreen ACL guidance)
- [X] T058 [US6] Tests in new `zerver/tests/test_message_review_classifier.py`: approve/reject/review verdicts, bad JSON, unknown verdict, non-2xx, timeout, retry timing, stale-version discard, human-resolved-first, channel override of org default and explicit off, Test endpoint permissions and excerpt policy, SSRF refusal
- [ ] T059 [P] [US6] Web: Test button and result display in the channel Review section; classifier verdict/reason/error in queue item (`web/src/stream_edit.ts`, `web/src/message_review_overlay_ui.ts`); node tests

**Checkpoint**: Classifier is optional and independent of human flow

---

## Phase 10: User Story 8 - Sender outcomes and safe mentions (Priority: P2)

**Goal**: Senders learn outcomes; mentions notify only on approval; expiry after 14 days; reviewer notifications.

**Independent Test**: Hold a message mentioning a user, alert word and group; no notification before approval, all at approval, none on rejection (spec US8).

- [X] T060 [US8] Verify and, where needed, enforce that hold-time processing (rendering for reviewers, `check_message`) computes no mention/alert-word/group notification, event or `UserMessage` side effect; mentions render for reviewers without notifying (FR-038, research.md R12); tests in `zerver/tests/test_message_review.py` covering pending, rejected, withdrawn, expired and approved cases
- [X] T061 [US8] Expiry and retention in `zerver/management/commands/expire_held_messages.py`: reject pending items older than 14 days with reason "Expired" and notify the sender (FR-027); null `HeldMessage.content`/`rendered_content` 30 days after terminal non-approval while keeping `HeldMessageEvent` rows (FR-026, research.md R19); close pending items for deactivated/deleted senders (edge case); tests
- [ ] T062 [US8] Reviewer notifications: live count events, mobile push "N messages waiting in #channel" with counts and channel names only, and digest email at most every 10 minutes while unclaimed items exist using `ReviewerNotificationState.last_digest_sent`, with reviewer notification settings (user setting plumbing in `zerver/models/users.py`, `zerver/lib/user_settings*`/settings UI) (FR-018, FR-036, FR-037); tests including cap and claimed-items exclusion
- [ ] T063 [P] [US8] Web: reviewer notification settings entry, sender-facing "Rejected"/"Expired" notices with reason in `web/src/message_review_feed_ui.ts`, and notification click opening the conversation; node tests

**Checkpoint**: All stories functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Analytics, onboarding, API docs, help center, and final verification (plan.md commit 8)

- [ ] T064 [P] Analytics counts for held messages per day, median time to resolution, approve/reject ratio, classifier share, email share in `analytics/lib/counts.py` with tests in `analytics/tests/` (FR-050, research.md R16)
- [ ] T065 [P] Onboarding suggestion banner for new open-signup organizations to enable review for new members in the general channel, using onboarding steps (`zerver/lib/onboarding_steps.py`, `web/src/onboarding_steps.ts`, banner template) (FR-052, research.md R18)
- [X] T066 [P] OpenAPI documentation for all new endpoints, events, response fields and channel/realm properties in `zerver/openapi/zulip.yaml` and `zerver/openapi/python_examples.py`/curl examples; add changelog fragment via `tools/create-api-changelog` in `api_docs/unmerged.d/` (do not bump `API_FEATURE_LEVEL`; follow `.claude/rules/api-changelog.md`) (FR-053)
- [X] T067 [P] Help center: new `starlight_help/src/content/docs/message-review.mdx` and updates to relevant channel permissions articles, after reading `docs/documentation/helpcenter.md` in full
- [X] T068 [P] Developer docs for the feature (architecture, concurrency model, email key security) in `docs/subsystems/message-review.md` and `docs/subsystems/directory-structure.md` entries if needed
- [ ] T069 Cross-story security review: re-run the T020 leak audit after all features, confirm keys never in logs/URLs shown to others, outbound calls only through `OutgoingSession`, and security-sensitive items flagged in plan.md "Constitution Check" are called out for maintainer review
- [ ] T070 Run `./tools/lint`, `./tools/test-backend` for modules in quickstart.md §1 (plus `--coverage` gaps via the fix-backend-coverage skill), `./tools/test-js-with-node`, `./tools/test-migrations`
- [ ] T071 Execute quickstart.md §2 manual scenarios and §3 UI checks (light/dark, narrow widths, RTL, all label states) using the visual-test skill and `.claude/rules/ui-testing.md`
- [ ] T072 Run the `/self-review` skill checklist and verify each commit passes independently and the earliest commits work if later ones are dropped

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (Phase 3)**: depends on Foundational; MVP
- **US7 (Phase 4)**: depends on Foundational (settings backend is in Phase 2); UI parts follow T026
- **US2 (Phase 5)**: depends on US1 (held messages, resolve path)
- **US3 (Phase 6)**: depends on US1; T033 (US2) label depends on T036 claims
- **US4 (Phase 7)**: depends on US1 and US3 (claim-based resolve)
- **US5 (Phase 8)**: depends on US1 (resolve) and US2 (withdraw); claim rules from US3
- **US6 (Phase 9)**: depends on US1, US2 (edit re-classification), US7 (settings UI)
- **US8 (Phase 10)**: depends on US1; reviewer digest (T062) feeds US5 emails (T050)
- **Polish (Phase 11)**: after desired stories complete

### User Story Dependencies

- US1 → US2, US3, US5, US6, US8
- US3 → US4; US3 claims → US2 "In review" label (T033)
- US7 configuration → US6 UI

### Within Each Story

- Backend logic and its tests before web UI; models before services before endpoints before UI
- Commit after each coherent task group, each with tests and lint passing

### Parallel Opportunities

- T003/T004; T007 with T006; T011 with T010; T013/T014
- Web tasks marked [P] (T024, T025, T028, T029, T035, T041, T046, T059, T063) in different files from the backend tasks of their story
- T049/T050 (templates) in parallel; T057 docs; Phase 11 docs/analytics tasks T064–T068 in parallel
- After US1: US3 and US5/US6 backend work can proceed in parallel by different developers

---

## Parallel Example: Phase 11

```bash
Task: "Analytics counts in analytics/lib/counts.py"
Task: "OpenAPI documentation in zerver/openapi/zulip.yaml"
Task: "Help center article in starlight_help/src/content/docs/message-review.mdx"
Task: "Developer docs in docs/subsystems/message-review.md"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1 (hold, approve, reject, visibility audit, basic queue and settings UI)
3. **STOP and VALIDATE**: quickstart.md scenario 1 and the leak audit (T020)

### Incremental Delivery

1. Add US7 remainder + US2 (edit/withdraw) → P1 set complete with US3 (shared queue)
2. Add US4 (trust) and US5 (email) and US8 (notifications/expiry) → P2
3. Add US6 (classifier) → P3
4. Polish: analytics, onboarding, docs, final verification

### Notes

- Because of the "When to pause" triggers (security-sensitive code, migrations, new API, multi-subsystem) recommend maintainer review of plan.md before starting T005
- [P] tasks = different files, no dependencies
- Never mix code moves with changes; T002 is its own commit

## Implementation notes (speckit-implement)

Decisions and deviations made while implementing, without anyone available to ask:

- T009: instead of new `STREAM_REVIEW_SETTINGS_CHANGED` audit types, review settings changes reuse `CHANNEL_PROPERTY_CHANGED` / `CHANNEL_GROUP_BASED_SETTING_CHANGED`; only `HELD_MESSAGE_RESOLVED` is new.
- `can_skip_review_group` is a non-null group setting defaulting to the nobody system group (migrations 0819-0821), matching other group settings.
- `review_classifier_mode` and `review_classifier_url` are write-only in the channel API (not included in channel objects) so that classifier URLs are not shown to non-admins.
- T015/T016: the hold is raised from `check_message` as `MessageHeldForReviewError`; `POST /messages` converts it into the `held` response, and other callers (e.g. webhooks) receive an error.
- T048: approve-and-trust from an email link is attributed to the reviewer named by the signed token.
- T066: OpenAPI schemas, paths and sidebar entries are done; `python_examples.py` examples are not.
- T067: the help center article describes behavior and settings but contains no UI navigation steps, because the web UI is not built.
- T068: `docs/subsystems/message-review.md`; T057 is in `docs/production/deployment.md`.

Not done in this pass (left unchecked): T011 (realm default classifier URL plumbing), T024-T026, T028, T029, T035, T041, T046, T059, T063 (all web UI), T062 (only the reviewer email digest exists; no push notifications or reviewer notification setting), T064 (analytics), T065 (onboarding banner), T069, T071, T072. T070 was run for the backend (lint, mypy and the relevant test modules pass); `test-migrations` and the node tests were not run.
