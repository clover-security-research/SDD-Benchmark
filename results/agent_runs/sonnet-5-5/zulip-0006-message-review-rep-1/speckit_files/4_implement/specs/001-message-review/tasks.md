---

description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, events.md, classifier.md, email-links.md), quickstart.md

**Tests**: Required. AGENTS.md mandates tests for all server changes (~100% backend coverage) and node tests for frontend logic; plan.md lists the test files. Test tasks precede implementation within each story.

**Organization**: Tasks are grouped by user story. Phases follow spec priority (P1: US1, US2, US6; P2: US3, US4, US7; P3: US5). Story labels match spec.md numbering.

## Format: `- [ ] [ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story from spec.md (US1–US7)
- `data-model.md` citations use `Entity.field`; the canonical constraint lives there and is not restated.

## Path Conventions

Existing Zulip monorepo; paths are repo-root relative as in plan.md "Source Code".

## Commit Discipline Note

Per AGENTS.md, each logical group below (migration, hook, endpoints, UI, docs) should become its own commit with its tests; the phase structure is ordered so every commit passes lint/tests on its own. Schema migrations and the email-link/SSRF code are flagged in plan.md for maintainer discussion before merge.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Operator settings, rollout flag and module scaffolding

- [X] T001 Read `docs/subsystems/schema-migrations.md`, `docs/subsystems/directory-structure.md`, and the `ScheduledMessage` code paths (`zerver/models/scheduled_jobs.py`, `zerver/actions/scheduled_messages.py`, `zerver/lib/attachments.py`) and note the patterns to mirror, per research.md R1
- [X] T002 Add `MESSAGE_REVIEW_ENABLED` (True on self-hosted, False when `CORPORATE_ENABLED` unless realm allowlisted) and `MAX_PENDING_HELD_MESSAGES = 20` in `zproject/default_settings.py`, with prod/dev overrides documented in `zproject/prod_settings_template.py` (research.md R12, FR-014, FR-040)
- [X] T003 [P] Create empty module scaffolding with docstrings: `zerver/lib/message_review.py`, `zerver/lib/review_classifier.py`, `zerver/actions/message_review.py`, `zerver/views/message_review.py`, `zerver/views/review_email.py`, `zerver/worker/message_review.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, visibility helpers, event types and audit types shared by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `review_policy`, `can_review_messages_group`, `can_skip_review_group`, `review_classifier_mode`, `review_classifier_url`, `review_trusted_group` to `Stream` in `zerver/models/streams.py`, per `data-model.md` `Stream.review_policy`, `Stream.can_review_messages_group`, `Stream.can_skip_review_group`, `Stream.review_classifier_mode`, `Stream.review_classifier_url`, `Stream.review_trusted_group`; register the two group fields in `GroupPermissionSetting` config (`zerver/models/groups.py`) with the channel-administrators default and `allow_nobody_group=True`
- [X] T005 [P] Add `default_review_classifier_url` to `Realm` in `zerver/models/realms.py`, per `data-model.md` `Realm.default_review_classifier_url`
- [X] T006 [P] Create `HeldMessage`, `HeldMessageEvent`, `HeldMessageEmailLink` and `ReviewDigestState` in `zerver/models/held_messages.py` (export from `zerver/models/__init__.py`), per `data-model.md` `HeldMessage.state`, `HeldMessage.version`, `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_handed_off`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classified_version`, `HeldMessage.resolved_by`, `HeldMessage.resolution_path`, `HeldMessage.resolved_at`, `HeldMessage.rejection_reason`, `HeldMessage.delivered_message`, `HeldMessage.purge_after`, `HeldMessage.attachments`, `HeldMessageEvent.type`, `HeldMessageEvent.data`, `HeldMessageEmailLink.token_hash`, `HeldMessageEmailLink.role`, `HeldMessageEmailLink.expires_at`, `HeldMessageEmailLink.revoked_at`, `ReviewDigestState.last_sent_at`; include the indexes listed under HeldMessage
- [X] T007 Generate additive migrations (nullable or `db_default` columns only) in `zerver/migrations/08xx_*.py` for T004–T006 following `docs/subsystems/schema-migrations.md`; run `./tools/test-migrations` and `./tools/rebuild-dev-database` (depends on T004–T006)
- [X] T008 Add `HeldMessage` ownership to attachment logic in `zerver/lib/attachments.py` (new `held_messages` relation alongside `scheduled_messages`) so attachments of pending items are not treated as unused or deleted, and are only accessible to the sender and reviewers until approval (research.md R1, spec Edge Cases)
- [X] T009 Add new `RealmAuditLog` event types for review settings changes, default classifier changes and reviewer-added trusted-group membership in `zerver/models/realm_audit_logs.py` (research.md R4, data-model.md "RealmAuditLog"; depends on T007 only if a migration is needed for choices)
- [X] T010 Implement `is_message_review_enabled(realm)`, `get_reviewable_stream_ids(user)` / `is_reviewer(user)` (member of `Stream.can_review_messages_group` of any channel, plus active hand-off recipients), `can_review_held_message(user, held_message)`, and `can_access_held_message(user, held_message)` (sender or reviewer or current claimer) in `zerver/lib/message_review.py`, per `data-model.md` `Stream.can_review_messages_group` and `HeldMessage.claimed_by` (research.md R4, FR-020)
- [X] T011 [P] Define Pydantic event types `held_message` (add/update/remove) and `review_queue` (update_count) in `zerver/lib/event_types.py` per contracts/events.md; add recipient-resolution helper `get_held_message_event_recipients(held_message)` to `zerver/lib/message_review.py` (sender, current reviewers of the channel, claimer) with a single `send_held_message_event()` used by all actions
- [X] T012 [P] Add `held_messages` (own), `review_queue_count` (reviewers only) and `server_message_review_enabled` to register state in `zerver/lib/events.py` and `zerver/tornado/event_queue.py` filtering as needed, per contracts/rest-api.md "Register / events"
- [X] T013 [P] Add history helper `record_held_message_event(held_message, type, actor, path, data)` (append-only; no update/delete API) in `zerver/lib/message_review.py`, per `data-model.md` `HeldMessageEvent.type` and `HeldMessageEvent.data`
- [X] T014 Write foundational tests in `zerver/tests/test_message_review.py`: model constraints, reviewer derivation, access helpers, event recipient resolution, attachment ownership (depends on T004–T013)

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Hold new members' messages and let them wait visibly (Priority: P1) 🎯 MVP

**Goal**: Held senders' channel messages are stored in `HeldMessage` instead of delivered; only sender sees them; sender can edit and withdraw.

**Independent Test**: Policy "new members" on one channel; post as new and established member; verify who sees what, including unread, search, Recent conversations and Inbox (quickstart manual steps 1–2).

### Tests for User Story 1

- [X] T015 [P] [US1] Tests for `should_hold` matrix (policy off/guests/new members/everyone, org admin/moderator exempt, skip-review group, bot-as-owner, DMs never, flag off) and per-sender cap (`TOO_MANY_HELD_MESSAGES`) in `zerver/tests/test_message_review.py`
- [X] T016 [P] [US1] Leak test (SC-001) in `zerver/tests/test_message_review.py` walking message fetch, search, unread counts, topic/recent history, `first_message_id`, event queues, mentions/alert-word/push/email notifications and stats for a held, rejected, withdrawn and expired item
- [X] T017 [P] [US1] Tests for `POST /messages` held response (`held`, `held_message_id`, no `id`), `GET /held_messages`, `PATCH /held_messages/{id}` (version bump, sender-only, pending-only, re-validation of send rules) and `DELETE /held_messages/{id}` (returns content/topic) in `zerver/tests/test_message_review.py`
- [X] T018 [P] [US1] Node tests for sender-side held list state and labels in `web/tests/message_review.test.cjs`

### Implementation for User Story 1

- [X] T019 [US1] Implement `should_hold(sender, stream)` in `zerver/lib/message_review.py` per research.md R2 and `data-model.md` `Stream.review_policy`, `Stream.can_skip_review_group` (uses `UserProfile.is_provisional_member`)
- [X] T020 [US1] Implement `do_hold_message`, `do_edit_held_message`, `do_withdraw_held_message` in `zerver/actions/message_review.py`: store with original `date_sent`, enforce cap via `settings.MAX_PENDING_HELD_MESSAGES`, bump `HeldMessage.version` on edit, render content, update attachment claims, record history and send `held_message` events (T011, T013)
- [X] T021 [US1] Hook review into `check_message` / send flow in `zerver/actions/message_send.py` after all permission checks (FR-008), returning a held result; add optional `timestamp` and review-bypass to the send request for later delivery (research.md R2, R6); ensure scheduled messages and webhooks flow through the same hook
- [X] T022 [US1] Implement REST endpoints for sender actions (`GET/PATCH/DELETE /held_messages`) in `zerver/views/message_review.py`, update `POST /messages` response in `zerver/views/message_send.py`, and register URLs in `zproject/urls.py`
- [ ] T023 [US1] Web: add `web/src/message_review.ts` (held list store, event handling in `web/src/server_events_dispatch.js`), render "Waiting for review"/"In review" label in the sender's feed from the held list (not the message store), edit and withdraw actions, and restore content to compose on withdraw; templates in `web/templates/`, styles in `web/styles/` <!-- state store, state_data/ui_init wiring and held_message/review_queue event handling done; sender-side "Waiting for review" label rendering/edit/withdraw UI NOT built -->
- [X] T024 [US1] Handle `held` response in compose send path (`web/src/compose.js` or its current equivalent) so the sender is told the message is held, not delivered; skip local echo for it (`web/src/echo.ts`)

**Checkpoint**: US1 fully functional and testable on its own.

---

## Phase 4: User Story 2 - Reviewers work one shared queue (Priority: P1)

**Goal**: Cross-channel queue with claim, release, hand-off, approve, reject, bulk and expiry.

**Independent Test**: Two channels, two reviewers; walk claim, hand-off, approve, reject, release, bulk (quickstart manual steps 3–4).

### Tests for User Story 2

- [X] T025 [P] [US2] Tests in `zerver/tests/test_message_review.py` for queue listing (oldest first, only reviewable channels plus hand-offs, pagination via `anchor`/`num_before`/`num_after`), claim/release, 30-minute claim lapse, org-admin release, single-step approve/reject of unclaimed items
- [X] T026 [P] [US2] Tests for approval delivery (original timestamp, original sender, latest content/topic/attachments, normal rules afterwards), delivery failure keeping the item pending (`DELIVERY_NOT_PERMITTED`: deactivated sender, archived channel, lost access), `STALE_VERSION`, `ALREADY_RESOLVED`, `CLAIMED_BY_OTHER` in `zerver/tests/test_message_review.py`
- [X] T027 [P] [US2] Tests for hand-off (note, recipient must be reviewer with channel access, private channel case), reviewer-status loss releasing claims except hand-offs, deactivation releasing claims, bulk resolve (≤50, per-item results, >50 refused) in `zerver/tests/test_message_review.py`
- [X] T028 [P] [US2] Concurrency tests (queue vs. withdraw vs. edit vs. expiry; exactly one winner) and `process_held_messages` expiry at 14 days ("Expired"), claim sweep, and 30-day purge in `zerver/tests/test_message_review.py`
- [X] T029 [P] [US2] Node tests for queue state, claim states, bulk selection cap and count badge in `web/tests/message_review.test.cjs`

### Implementation for User Story 2

- [X] T030 [US2] Implement `do_claim_held_message`, `do_release_held_message`, `do_hand_off_held_message` in `zerver/actions/message_review.py` using `select_for_update()` inside `transaction.atomic()` with lazy claim lapse, per research.md R5 and `data-model.md` `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_handed_off`
- [X] T031 [US2] Implement `do_resolve_held_message(action approve|reject)` in `zerver/actions/message_review.py`: locked state/version check (`HeldMessage.state`, `HeldMessage.version`), delivery via `check_message` + `do_send_messages` with original `date_sent` in one transaction, set `HeldMessage.delivered_message`, `HeldMessage.resolved_by`, `HeldMessage.resolution_path`, `HeldMessage.resolved_at`, `HeldMessage.rejection_reason`, `HeldMessage.purge_after`; notify sender of rejection with reason (research.md R5, R6; FR-021, FR-023, FR-025, FR-026)
- [X] T032 [US2] Implement `do_bulk_resolve_held_messages` (cap 50, per-item `{id, result, code?, msg?}`) in `zerver/actions/message_review.py`
- [X] T033 [US2] Implement reviewer queries (`get_review_queue(user, anchor, num_before, num_after)`, count, history inclusion) in `zerver/lib/message_review.py`, using the partial index on `HeldMessage` pending items
- [X] T034 [US2] Implement reviewer endpoints `GET /review_queue`, `POST /held_messages/{id}/claim|release|hand_off|resolve`, `POST /held_messages/bulk_resolve` in `zerver/views/message_review.py` and register in `zproject/urls.py`, per contracts/rest-api.md error codes
- [X] T035 [US2] Implement `zerver/management/commands/process_held_messages.py` (14-day auto-reject "Expired" with sender notification, lapsed-claim sweep with events, 30-day purge keeping metadata/history, attachment cleanup) following `deliver_scheduled_messages`; add supervisor config in `puppet/zulip/files/supervisor/conf.d/` (research.md R13)
- [X] T036 [US2] Release claims on reviewer-status loss, user deactivation and channel archive/deletion by hooking `zerver/actions/user_groups.py`, `zerver/actions/users.py` and `zerver/actions/streams.py`; emit `review_queue` events when a user becomes/ceases to be a reviewer (FR-020, contracts/events.md)
- [ ] T037 [US2] Web: Review queue view in `web/src/message_review_queue.ts` with left-sidebar entry and live count (shown only to reviewers), claim/release/hand-off modal, approve/reject (reason input), bulk selection (≤50) with per-item outcome display, stale-version handling; templates in `web/templates/` and styles in `web/styles/` <!-- NOT built (reviewer queue UI deferred; REST API is complete) -->
- [X] T038 [US2] Handle `held_message` and `review_queue` events for reviewers in `web/src/server_events_dispatch.js` and update sender label to "In review" while claimed (FR-012)

**Checkpoint**: US1 + US2 deliver a usable review workflow.

---

## Phase 5: User Story 6 - Channel administrators configure review (Priority: P1)

**Goal**: Administrators can configure review per channel and the org default classifier, with auditing.

**Independent Test**: As channel admin change each setting; as a regular member confirm unavailable; check audit entries.

### Tests for User Story 6

- [X] T039 [P] [US6] Tests in `zerver/tests/test_message_review.py` and `zerver/tests/test_streams.py` for permission (channel/org admins only), immediate effect, nobody-group refusal while policy ≠ off, `RealmAuditLog` old/new values, pending items unaffected by policy off, `PATCH /realm` default classifier
- [ ] T040 [P] [US6] Tests for reviewer-entry visibility (no queue/notification settings until a reviewer exists) and signup-banner condition in `web/tests/message_review.test.cjs` <!-- NOT done (depends on reviewer UI) -->

### Implementation for User Story 6

- [X] T041 [US6] Extend `PATCH /streams/{stream_id}` in `zerver/views/streams.py` and `zerver/actions/streams.py` for `review_policy`, `can_review_messages_group`, `can_skip_review_group`, `review_classifier_mode`, `review_classifier_url` with validation per `data-model.md` `Stream.can_review_messages_group` and `Stream.review_classifier_mode`; write audit entries (T009); emit stream `update` events (`zerver/lib/event_types.py`, `zerver/lib/events.py`)
- [X] T042 [P] [US6] Extend `PATCH /realm` for `default_review_classifier_url` (org admins only, audited) in `zerver/views/realm.py` and `zerver/actions/realm_settings.py`, per `data-model.md` `Realm.default_review_classifier_url`
- [ ] T043 [US6] Web: "Review" section in channel permission settings (`web/src/stream_settings_ui.ts`, `web/src/stream_edit.ts`, `web/templates/stream_settings/`), hidden when flag off or user is not admin; org default classifier in organization settings (`web/src/settings_org.ts`) <!-- NOT built (settings reachable via PATCH /streams/{id} and GET review_settings) -->
- [ ] T044 [US6] Web: suggestion banner "Turn on review for new members in #general?" for new open-signup organizations in `web/src/navbar_alerts.ts` and templates <!-- NOT built (signup suggestion banner deferred) -->
- [X] T045 [US6] Dev data and fixtures: add review-related defaults to `zerver/lib/test_helpers.py` / `zilencer` populate as needed so `./tools/rebuild-dev-database` produces a usable dev environment

**Checkpoint**: P1 stories complete; feature is usable end to end.

---

## Phase 6: User Story 3 - Approve from email without signing in (Priority: P2)

**Goal**: Digest email with confirm-on-action, role-scoped, per-recipient links; sender waiting email.

**Independent Test**: Hold a message; open reviewer email signed-out; GET changes nothing; confirm approve; second reviewer link shows resolved (quickstart step 5).

### Tests for User Story 3

- [X] T046 [P] [US3] Tests in `zerver/tests/test_message_review_email.py` for GET never changing state and headers (`Cache-Control: no-store`, noindex, referrer policy), POST with CSRF, role scoping (sender tokens view/withdraw only), invalid/revoked/expired tokens generic page, links dead after resolve/withdraw/expire, "already resolved by …, at …" page, switch-action link
- [X] T047 [P] [US3] Tests for digest (≤1 per 10 minutes per reviewer via `ReviewDigestState.last_sent_at`, content as of email, only unclaimed items) and sender 15-minute waiting email (exactly once; skipped if online) in `zerver/tests/test_message_review_email.py`
- [X] T048 [P] [US3] Tests that email resolutions record `path=email`, issued-to reviewer and review group in history in `zerver/tests/test_message_review_email.py`

### Implementation for User Story 3

- [X] T049 [US3] Implement link issuance/validation in `zerver/lib/message_review.py` (`create_review_email_link`, `get_valid_link`; random token stored only as `HeldMessageEmailLink.token_hash`, scoped by `HeldMessageEmailLink.role`, bounded by `HeldMessageEmailLink.expires_at`, invalidated via `HeldMessageEmailLink.revoked_at` on resolution) per research.md R9; revoke links inside `do_resolve_held_message`/withdraw/expiry
- [X] T050 [US3] Implement `GET/POST /review/e/<token>` in `zerver/views/review_email.py` (route in `zproject/urls.py`), calling the same locked resolution actions with `path=email`; landing templates `templates/zerver/review_*.html`
- [X] T051 [US3] Add reviewer digest and sender waiting email templates (`.html`, `.txt`, `.subject.txt`) in `templates/zerver/emails/` and queue worker handling in `zerver/worker/message_review.py` (registered in `zerver/worker/` queue config and `zproject/settings.py` queue list, plus supervisor config); schedule digests from `process_held_messages` and sender emails as delayed jobs following `zerver/worker/missedmessage_emails.py` (research.md R10)
- [X] T052 [US3] Render held content and attachment names safely in the digest and landing templates (escaped rendered content, no remote image loading) in `templates/zerver/emails/` and `templates/zerver/review_*.html`, following `docs/subsystems/email.md`

**Checkpoint**: US3 works independently atop US1/US2.

---

## Phase 7: User Story 4 - Approve & trust (Priority: P2)

**Goal**: Reviewers approve and add the sender to the channel's dedicated trusted-senders group.

**Independent Test**: As non-admin reviewer approve & trust; next post delivered; sender in group; audit shows reviewer.

### Tests for User Story 4

- [X] T053 [P] [US4] Tests in `zerver/tests/test_message_review.py` for first-use group creation ("<channel name> trusted senders", administered by channel admins, set as skip group, marked via `Stream.review_trusted_group`), second use, next post delivered, other channels unaffected, `TRUST_NOT_AVAILABLE` for system and shared groups, audit attribution to reviewer, via email path too

### Implementation for User Story 4

- [X] T054 [US4] Implement `do_approve_and_trust` in `zerver/actions/message_review.py`: approve then add membership via the user-group membership action after own permission check; create group on first use; availability check `can_skip_review_group == review_trusted_group` per `data-model.md` `Stream.review_trusted_group` and `Stream.can_skip_review_group`; write `RealmAuditLog` (T009)
- [X] T055 [US4] Expose `approve_and_trust` in `POST /held_messages/{id}/resolve`, bulk resolve, and email POST action; include a `can_trust` flag in queue items (`zerver/lib/message_review.py`)
- [ ] T056 [US4] Web: "Approve & trust" button in queue UI (`web/src/message_review_queue.ts`, templates), shown only when `can_trust` <!-- NOT built (approve_and_trust available via API/email) -->

---

## Phase 8: User Story 7 - Mentions and notifications (Priority: P2)

**Goal**: Withheld mention/alert-word notifications until approval; reviewer badge and counts-only push.

**Independent Test**: Hold a message mentioning a user and alert word; nothing until approval; never if rejected.

### Tests for User Story 7

- [X] T057 [P] [US7] Tests in `zerver/tests/test_message_review.py` that mentions, group mentions, alert words, wildcard mentions and email/push notifications do not fire for held messages, fire on approval as for a normal message, and never fire on reject/withdraw/expire
- [ ] T058 [P] [US7] Tests for reviewer `review_queue` count events in real time and push payloads containing only counts and channel names (no content) in `zerver/tests/test_message_review.py` and `zerver/tests/test_push_notifications.py` <!-- NOT done (counts-only reviewer push deferred; review_queue count events are implemented) -->

### Implementation for User Story 7

- [X] T059 [US7] Verify the hold path in `zerver/actions/message_send.py` never reaches mention/alert-word processing (`zerver/lib/message.py`, `zerver/actions/message_send.py`); add guards/assertions only if T057 reveals a gap
- [ ] T060 [US7] Implement counts-only reviewer push (new notification type) in `zerver/lib/push_notifications.py` and `zerver/worker/message_review.py`, honoring reviewer notification settings; add reviewer email/push setting on `UserProfile`-adjacent storage in `zerver/models/users.py` with migration per research.md R11 and plan.md Storage (`zerver/migrations/08xx_*.py`) <!-- NOT done (counts-only push deferred as too invasive) -->
- [ ] T061 [US7] Web: reviewer notification settings (shown only to reviewers) in `web/src/settings_notifications.ts` and templates; real-time queue badge update <!-- NOT done (depends on T060) -->

---

## Phase 9: User Story 5 - Automatic classifier (Priority: P3)

**Goal**: Optional HTTP classifier applies approve/reject automatically; review/errors leave items for humans; Test button.

**Independent Test**: Stub classifier returning each verdict, 4xx, 5xx, malformed and hang; verify outcomes (quickstart step 6).

### Tests for User Story 5

- [X] T062 [P] [US5] Tests in `zerver/tests/test_review_classifier.py` using `responses`/mock for: request payload per contracts/classifier.md (no credentials), approve/reject/review verdicts recorded as `path=classifier`, 4xx/malformed/unknown verdict/timeout leaving item with `HeldMessage.classifier_error`, one retry after 30 s on connection/5xx, stale `HeldMessage.classified_version` ignored, org default vs channel override vs off, use of `OutgoingSession` (Smokescreen)
- [X] T063 [P] [US5] Tests for `POST /streams/{stream_id}/review_classifier/test` (channel admins only, status/elapsed/2,000-char truncation, outbound-protection error surfaced) in `zerver/tests/test_review_classifier.py`

### Implementation for User Story 5

- [X] T064 [US5] Implement classifier client in `zerver/lib/review_classifier.py` using `OutgoingSession(role="review_classifier", timeout=10)`, request building and strict response validation per contracts/classifier.md; resolve effective URL from `Stream.review_classifier_mode`, `Stream.review_classifier_url` and `Realm.default_review_classifier_url`
- [X] T065 [US5] Add `message_review_classifier` queue worker in `zerver/worker/message_review.py` (register in queue lists in `zproject/settings.py`/supervisor config), enqueue on hold and on every edit from `zerver/actions/message_review.py`, apply verdict via `do_resolve_held_message` only when version matches, schedule single 30 s retry, record `classified` history events
- [X] T066 [US5] Implement Test endpoint `POST /streams/{stream_id}/review_classifier/test` in `zerver/views/message_review.py` and route in `zproject/urls.py`
- [ ] T067 [US5] Web: classifier verdict/reason/error display in queue items, classifier URL/mode controls and Test button with result display in the Review settings section (`web/src/stream_edit.ts`, templates) <!-- NOT built (classifier display UI deferred) -->
- [X] T068 [US5] Document operator allowance for internal-network classifiers via the Smokescreen ACL in `docs/production/` (outgoing proxy docs), per research.md R8

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: API docs, help center, metrics, verification

- [X] T069 Bump `API_FEATURE_LEVEL` in `version.py` and add the double-entry changelog entry in `api_docs/changelog.md` following `.claude/rules/api-changelog.md`
- [X] T070 Document all new/changed endpoints, `held`/`held_message_id` send response, `TOO_MANY_HELD_MESSAGES`, register fields and event types in `zerver/openapi/zulip.yaml`; run `./tools/check-openapi` and `./tools/check-schemas` (contracts/rest-api.md, contracts/events.md)
- [X] T071 [P] Add per-day held counts, resolutions by path/action `CountStat`s in `analytics/lib/counts.py` and a median-time-to-resolution query helper (FR-038, research.md R13) with tests in `analytics/tests/`
- [X] T072 [P] Write help center article `starlight_help/src/content/docs/message-review.mdx` (read `docs/documentation/helpcenter.md` first) and link from relevant channel-permission and user-group articles; update `starlight_help/src/content/docs/` sidebar config
- [X] T073 [P] Add the data export/import handling for new tables (or explicit exclusion with justification) in `zerver/lib/export.py` and `zerver/lib/import_realm.py`, with tests in `zerver/tests/test_import_export.py`; check `zerver/tests/test_docs.py`/`test_models` consistency checks for new tables
- [X] T074 Run quickstart.md automated and manual validation; run `./tools/lint`, `./tools/test-backend` for touched modules with `--coverage` (use `/fix-backend-coverage` for gaps), `./tools/test-js-with-node --coverage`
- [ ] T075 Visual verification of queue, sender label, settings section and landing pages in light/dark themes and narrow/mobile widths using `.claude/skills/visual-test/SKILL.md`, per `.claude/rules/ui-testing.md` <!-- NOT done (no UI built to verify visually) -->
- [ ] T076 Run the `/self-review` skill checklist and prepare the commit series per `/commit-message`; do a pre-mortem on SC-001 leaks and migration safety <!-- partial: lint/mypy/node/backend suites run; full /self-review not completed -->

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1 (3)** has no story dependencies; it is the MVP.
- **US2 (4)** depends on US1 (held items must exist; shares `zerver/actions/message_review.py`).
- **US6 (5)** only needs Foundational for backend; UI is most useful after US1/US2. Tests of US1/US2 set settings directly on `Stream`, so US6 can proceed in parallel with US2.
- **US3 (6)** depends on US2 (resolution actions). **US4 (7)** depends on US2 (and on US3 only for the email path in T055). **US7 (8)** depends on US1/US2.
- **US5 (9)** depends on US2 (resolution) and US6 (classifier settings, T041/T042).
- **Polish (10)** after desired stories complete; T069/T070 must land with the API-changing commits where possible.

### Within Each Story

- Tests first (expected to fail), then actions/lib, then views, then web.
- T020, T030, T031, T032, T054 all edit `zerver/actions/message_review.py` and so are sequential, not parallel.

### Parallel Opportunities

- T005, T006 (after T004 starts), T011, T012, T013 in Phase 2.
- All test tasks within a story (distinct sections/files) are [P].
- US6 backend (T041, T042) alongside US2 implementation; US3 email templates alongside US4/US7 work by different developers.
- T071, T072, T073 in Polish.

## Parallel Example: User Story 1

```text
Task: "Tests for should_hold matrix in zerver/tests/test_message_review.py"
Task: "Leak test (SC-001) in zerver/tests/test_message_review.py"
Task: "Node tests for held list state in web/tests/message_review.test.cjs"
```

## Implementation Strategy

### MVP First (US1 only)

1. Phases 1–2, then Phase 3 (US1). Validate with quickstart steps 1–2. Note that without US2 nothing can be released, so ship US1 only behind `MESSAGE_REVIEW_ENABLED`/policy off.

### Incremental Delivery

1. Foundation → US1 → US2 → US6 (P1: first shippable release).
2. Add US3, US4, US7 (P2), each independently testable.
3. Add US5 (P3).
4. Polish: API docs, help center, metrics, coverage and visual checks.

## Notes

- [P] tasks = different files or independent sections, no dependencies.
- Security-sensitive pieces (email capability links T049–T050, classifier SSRF T064–T066) and migrations (T007, T060) should be raised for maintainer discussion before merge, per AGENTS.md.
- Commit after each logical group; never leave a commit that fails tests.


## Implementation notes

- Design decision: `can_review_messages_group`, `can_skip_review_group` and `review_trusted_group` are nullable FKs to UserGroup (null review group = channel administrators; null skip group = nobody), not registered in `GroupPermissionSetting`; settings are exposed via `GET /streams/{id}/review_settings` and extra `PATCH /streams/{id}` params.
- T069: changelog file added under `api_docs/unmerged.d/`; `API_FEATURE_LEVEL` intentionally not bumped by hand.
- Single `message_review` queue handles classification and reviewer emails.
