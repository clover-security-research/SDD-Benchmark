---

description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, events.md, classifier.md, email-links.md), quickstart.md

**Tests**: Included. Zulip requires tests with every backend/frontend change (AGENTS.md "Testing Requirements", plan.md Testing). Backend tests go in `zerver/tests/test_message_review*.py`; web tests in `web/tests/message_review*.test.cjs`.

**Organization**: Tasks are grouped by user story (US1–US8 from spec.md) so each story can be implemented and tested independently. Per AGENTS.md, each task group should land as minimal, coherent commits with its tests in the same commit; the API changelog and OpenAPI entries land with the endpoints they document.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US8)
- Field constraints are defined in `data-model.md`; tasks cite `data-model.md` `Entity.field` instead of restating them.

## Path Conventions

Single Zulip monorepo (plan.md "Project Structure"): backend under `zerver/` (`models/ → actions/ → lib/ → views/`), web app under `web/src`, `web/templates`, `web/styles`, `web/tests`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag, server settings, and scaffolding shared by all stories

- [X] T001 Add `MESSAGE_REVIEW_ENABLED` (default False; True in dev) and `MAX_PENDING_HELD_MESSAGES_PER_USER = 20` in `zproject/default_settings.py`, `zproject/dev_settings.py`, and document them in `zproject/prod_settings_template.py` and `docs/production/settings.md` (research.md R12)
- [ ] T002 [P] Add a Smokescreen/outgoing-proxy dev configuration permitting `localhost` classifier stubs only in `DEVELOPMENT` in `zproject/dev_settings.py` and the dev Smokescreen ACL file under `puppet/` or `scripts/` as already used by `OutgoingSession` (research.md R7)
- [X] T003 [P] Create empty module skeletons `zerver/models/message_review.py`, `zerver/actions/message_review.py`, `zerver/lib/message_review.py`, `zerver/views/message_review.py`, and register the models module in `zerver/models/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, audit types, access helpers, and event/queue plumbing that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `Stream` fields `review_policy`, `can_review_messages_group`, `can_skip_review_group`, `review_classifier_mode`, `review_classifier_url`, `review_trusted_senders_group` per data-model.md `Stream.review_policy`, `Stream.can_review_messages_group`, `Stream.can_skip_review_group`, `Stream.review_classifier_mode`, `Stream.review_classifier_url`, `Stream.review_trusted_senders_group` in `zerver/models/streams.py`, registering the two group settings in `GroupPermissionSetting` definitions (research.md R3)
- [X] T005 [P] Add `Realm.default_review_classifier_url` per data-model.md `Realm.default_review_classifier_url` in `zerver/models/realms.py`
- [X] T006 [P] Add `enable_review_notifications_email` and `enable_review_notifications_push` per data-model.md `UserBaseSettings.enable_review_notifications_email` and `UserBaseSettings.enable_review_notifications_push` to `UserBaseSettings` in `zerver/models/users.py` (also covers `RealmUserDefault`), and register in `UserProfile.notification_setting_types` / `RealmUserDefault` lists
- [X] T007 Define `HeldMessage` in `zerver/models/message_review.py` with all fields, indexes and the `delivered_message ⇔ approved` constraint per data-model.md `HeldMessage.state`, `HeldMessage.version`, `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_via_handoff`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_version`, `HeldMessage.resolution_route`, `HeldMessage.delivered_message`, `HeldMessage.content_purge_after`, `HeldMessage.attachments`
- [X] T008 [P] Define append-only `HeldMessageEvent` per data-model.md `HeldMessageEvent.type` and `HeldMessageEvent.route` in `zerver/models/message_review.py`
- [X] T009 [P] Define `HeldMessageEmailLink` per data-model.md `HeldMessageEmailLink.purpose`, `HeldMessageEmailLink.token_hash`, `HeldMessageEmailLink.expires_at` in `zerver/models/message_review.py`
- [X] T010 [P] Add `Attachment.held_messages` M2M reverse relation handling in `zerver/models/messages.py` (research.md R10)
- [X] T011 [P] Add new `AuditLogEventType` values (stream review settings changed, realm default classifier changed, held message resolved) in `zerver/models/realm_audit_logs.py`
- [X] T012 Generate the schema migration after `0818` for T004–T011 and a backfill of `Stream.can_review_messages_group` to channel administrators, following existing channel group-permission migrations, in `zerver/migrations/`; verify with `./tools/test-migrations` and `./manage.py makemigrations --check` (research.md R3; flag for maintainer sign-off per plan.md)
- [X] T013 Implement access and eligibility helpers in `zerver/lib/message_review.py`: `is_reviewer_of_stream`, `can_user_access_held_message` (sender, current reviewer, or claimer; item-scoped for hand-off), `get_reviewable_stream_ids`, returning the uniform "Invalid held message" error for inaccessible ids (FR-024, FR-045, research.md R4)
- [ ] T014 [P] Add held-message event types (`held_message` add/update/remove, `message_review_counts`) to `zerver/lib/event_schema.py` and the `zerver/openapi/` event definitions, per contracts/events.md
- [X] T015 [P] Implement event-recipient computation (sender, eligible reviewers, claimer; per-user payload shape) in `zerver/lib/message_review.py` and dispatch in `zerver/tornado/event_queue.py` / `zerver/lib/events.py` (contracts/events.md; research.md R9)
- [X] T016 [P] Backend test factory helpers (create held message, set review policy, make reviewer) in `zerver/lib/test_classes.py` and unit tests for T013 access helpers in `zerver/tests/test_message_review.py`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Hold a new member's message until a reviewer approves it (Priority: P1) 🎯 MVP

**Goal**: Messages covered by a channel's policy are held (not stored as `Message`), invisible to everyone but sender and reviewers, and delivered on approval with the original timestamp.

**Independent Test**: Enable "new members" on a channel, post as a new member, confirm only sender/reviewer see it, approve as reviewer, confirm all subscribers now see a normal message.

### Tests for User Story 1

- [X] T017 [P] [US1] Tests for `should_hold_message` across policies off/guests/new_members/everyone, skip group, admins/moderators never held, bots using `bot_owner`, DMs untouched, flag off, in `zerver/tests/test_message_review.py`
- [X] T018 [P] [US1] Tests that a held message never appears in search, unread counts, `GET /messages`, export, notifications or attachment access for non-sender/non-reviewers (SC-003) in `zerver/tests/test_message_review.py`
- [X] T019 [P] [US1] Tests for approve delivery (original `date_sent`, latest content/topic/attachments, sender revalidation, mentions notified only at approval) and approve/approve concurrency yielding one message (FR-025, FR-029, FR-036) in `zerver/tests/test_message_review.py`

### Implementation for User Story 1

- [X] T020 [US1] Implement `should_hold_message(sender, stream)` in `zerver/lib/message_review.py` using `UserProfile.is_provisional_member` and `Stream.review_policy` / `Stream.can_skip_review_group` (data-model.md), returning not-held when `settings.MESSAGE_REVIEW_ENABLED` is False
- [X] T021 [US1] Implement `do_hold_message` in `zerver/actions/message_review.py` (create `HeldMessage` state pending, render content, link attachments, record `created` event, enforce `settings.MAX_PENDING_HELD_MESSAGES_PER_USER` with `TOO_MANY_HELD_MESSAGES`) (FR-010, FR-015)
- [X] T022 [US1] Hook the policy check into the send flow after existing sender/stream permission checks in `zerver/actions/message_send.py` (`check_message`), and return `{"held": true, "held_message_id": ...}` without `id` from `send_message_backend` in `zerver/views/message_send.py` (FR-009, research.md R2)
- [X] T023 [US1] Implement `do_resolve_held_message(..., action="approve")` in `zerver/actions/message_review.py`: `transaction.atomic()` + `select_for_update()`, re-check pending state/eligibility/sender-can-post, deliver via `check_message` + `do_send_messages` with original `date_sent`, set `HeldMessage.delivered_message` and attachments, record events and `RealmAuditLog` held-message-resolved entry (FR-025, FR-029, FR-030; research.md R5)
- [X] T024 [US1] Update `access_upload_file` handling so pending attachments are accessible only to sender and current reviewers and transfer to the new `Message` on approval in `zerver/lib/attachments.py` / `zerver/views/upload.py` (research.md R10)
- [X] T025 [US1] Add `POST /review/items/{id}/resolve` (approve only for now) and `GET /review/items/{id}` in `zerver/views/message_review.py` and routes in `zproject/urls.py` (contracts/rest-api.md)
- [X] T026 [US1] Emit `held_message` add/remove events from hold and approve in `zerver/actions/message_review.py`
- [X] T027 [P] [US1] Document `POST /messages` held response, `TOO_MANY_HELD_MESSAGES`, and the resolve/detail endpoints in `zerver/openapi/zulip.yaml`; create the changelog entry with `tools/create-api-changelog` in `api_docs/unmerged.d/` (`.claude/rules/api-changelog.md`)
- [ ] T028 [US1] Sender-side web rendering of held messages as "Waiting for review" rows (never inserted into `message_store`), including the notice that mentions apply only after approval, in `web/src/message_review_data.ts`, `web/src/message_review_ui.ts`, `web/src/echo.ts`, `web/templates/message_review/` and `web/styles/message_review.css` (FR-010, FR-012, research.md R10)
- [ ] T029 [P] [US1] Web node tests for `message_review_data` / sender rendering in `web/tests/message_review.test.cjs` (100% coverage rule)

**Checkpoint**: US1 is functional and independently testable (approve via API; sender label in web app)

---

## Phase 4: User Story 2 - Sender waits, edits, withdraws and is informed (Priority: P1)

**Goal**: Held senders can edit, withdraw (with restore to compose), see claim state, and learn outcomes.

**Independent Test**: Post held message, edit twice, confirm reviewers see the latest version, claim flips label to "In review", withdraw a second message, confirm nobody else sees it.

### Tests for User Story 2

- [X] T030 [P] [US2] Tests for sender edit (content/topic/attachments, `HeldMessage.version` increment), withdraw (returns restorable content/topic), refusal after resolution, pending cap, rejection reason visibility, and expiry notification in `zerver/tests/test_message_review.py`
- [X] T031 [P] [US2] Tests for sender 15-minute offline email sent exactly once, skipped if resolved or sender online, in `zerver/tests/test_message_review_notifications.py`

### Implementation for User Story 2

- [X] T032 [US2] Implement `do_edit_held_message` and `do_withdraw_held_message` in `zerver/actions/message_review.py` taking the same row lock as resolution (per data-model.md `HeldMessage.state`, `HeldMessage.version`; FR-013, research.md R5)
- [X] T033 [US2] Add `GET /held_messages`, `PATCH /held_messages/{id}`, `DELETE /held_messages/{id}` in `zerver/views/message_review.py` and `zproject/urls.py` (contracts/rest-api.md)
- [X] T034 [US2] Implement reject-path sender notification (event with `reject_reason`) and send "Your message to #channel was not approved" / "Expired" informational email in `zerver/actions/message_review.py` and `templates/zerver/emails/held_message_rejected.*` (FR-027, FR-038)
- [X] T035 [US2] Implement the sender 15-minute offline email via a delayed job reusing the missed-message presence check in `zerver/worker/missedmessage_emails.py`, with template `templates/zerver/emails/held_message_waiting.*` (FR-014, research.md R8)
- [ ] T036 [P] [US2] Add `register` initial state `held_messages` (sender's own pending items) in `zerver/lib/events.py` and the `held_messages` client capability (FR-044, research.md R9)
- [ ] T037 [P] [US2] Document the sender endpoints and `register` state in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`
- [ ] T038 [US2] Web: live label flip Waiting/In review, edit, withdraw with "Restore to compose box", rejection and expiry notices in `web/src/message_review_ui.ts`, `web/src/message_review_events.ts`, `web/src/server_events_dispatch.js` (or `.ts`) and templates in `web/templates/message_review/`
- [ ] T039 [P] [US2] Web node tests for sender events and withdraw/restore in `web/tests/message_review_events.test.cjs`

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Reviewer queue with claim, hand-off and resolve (Priority: P1)

**Goal**: One oldest-first queue across channels with claim, release, hand-off, approve, reject, bulk, history and expiry.

**Independent Test**: Two reviewers, three channels: combined queue, claim visibility and blocking, hand-off to a reviewer of another channel, approve/reject, bulk of 50 (51 refused).

### Tests for User Story 3

- [X] T040 [P] [US3] Tests for queue listing/pagination/ordering, per-channel scoping, sender prior counts, hand-off item-scoped access, hand-off refused to non-reviewers, claim lapse after 30 minutes, admin release, deactivated reviewer's claims released, in `zerver/tests/test_message_review.py`
- [X] T041 [P] [US3] Tests for reject, own-message resolve refusal (`CANNOT_REVIEW_OWN_MESSAGE`), `CLAIMED_BY_OTHER`, `NOT_PENDING`, bulk resolve (≤ 50, skipped list), concurrent claim/resolve race, and re-check on lost reviewer status or deactivated sender, in `zerver/tests/test_message_review.py`
- [X] T042 [P] [US3] Tests for 14-day expiry, claim-lapse sweep events, and 30-day `HeldMessage.content_purge_after` purge in `zerver/tests/test_message_review_retention.py`

### Implementation for User Story 3

- [X] T043 [US3] Implement queue queries (channels the user reviews ∪ items claimed by user; oldest first; anchored pagination; sender prior approved/rejected counts) in `zerver/lib/message_review.py` (FR-016, research.md R4)
- [X] T044 [US3] Implement `do_claim_held_message` (conditional UPDATE, lapse evaluated at read/act time using `HeldMessage.claimed_at`), `do_release_held_message`, `do_hand_off_held_message` (sets `HeldMessage.claimed_by`, `HeldMessage.claim_via_handoff`; recipient must review at least one channel) in `zerver/actions/message_review.py` (FR-017–FR-020)
- [X] T045 [US3] Extend `do_resolve_held_message` with reject (reason, `resolution_reason`), claim-and-resolve in one step, own-message refusal, and claimer enforcement in `zerver/actions/message_review.py` (FR-019, FR-024, FR-027)
- [X] T046 [US3] Implement `do_bulk_resolve_held_messages` (≤ 50, per-item skip reasons) in `zerver/actions/message_review.py` (FR-021)
- [X] T047 [US3] Add `GET /review/queue`, `POST /review/items/{id}/claim|release|hand_off`, `POST /review/bulk_resolve` and history in `GET /review/items/{id}` in `zerver/views/message_review.py` and `zproject/urls.py` (contracts/rest-api.md)
- [X] T048 [US3] Implement cron-driven `expire_held_messages`, claim-lapse sweep emitting events, and `purge_held_messages` in `zerver/lib/message_review.py` and `zerver/lib/cron.py`/`puppet` cron entries (FR-028, research.md R11); handle channel archival/deletion and realm/user deletion cascades
- [ ] T049 [US3] Emit `held_message` update/remove and `message_review_counts` events from claim/release/hand-off/resolve/expiry in `zerver/actions/message_review.py`; add `message_review_counts` to `register` in `zerver/lib/events.py`
- [ ] T050 [P] [US3] Document queue, claim, release, hand-off, resolve, bulk endpoints and events in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`
- [ ] T051 [US3] Web Review view: left-sidebar/navigation entry with live count (hidden for non-reviewers), queue list, item detail with history, claim/release/hand-off/approve/reject, bulk select, in `web/src/message_review_ui.ts`, `web/src/message_review_data.ts`, `web/src/message_review_events.ts`, `web/src/hashchange.ts`, `web/src/navigate.ts`, `web/templates/message_review/*.hbs`, `web/styles/message_review.css`
- [ ] T052 [P] [US3] Web node tests for queue data/events/bulk selection in `web/tests/message_review_queue.test.cjs`
- [ ] T053 [US3] Visually verify the Review view (light/dark themes, narrow widths, long text/RTL, empty and error states) per `.claude/skills/visual-test/SKILL.md` and `.claude/rules/ui-testing.md`

**Checkpoint**: P1 stories (US1–US3) complete — MVP deliverable behind the flag

---

## Phase 6: User Story 4 - Approve and reject from email without signing in (Priority: P2)

**Goal**: Reviewer digest emails with per-recipient, purpose-scoped, confirm-on-POST links.

**Independent Test**: Trigger a reviewer email, open an Approve link with no session (no state change on GET), confirm via button, verify attribution "via email"; second reviewer sees "Already approved by…".

### Tests for User Story 4

- [X] T054 [P] [US4] Tests for token creation/verification (hashed per `HeldMessageEmailLink.token_hash`, expiry per `HeldMessageEmailLink.expires_at`, purpose per `HeldMessageEmailLink.purpose`), GET never mutates, sender token cannot approve/reject, reviewer token cannot withdraw, tampered/expired/ineligible give identical generic page, per-IP rate limiting, and cache/referrer/robots headers, in `zerver/tests/test_message_review_links.py`
- [X] T055 [P] [US4] Tests for digest cadence (≤ 1 per 10 minutes, none when nothing unclaimed, respects `enable_review_notifications_email`), and email content listing channel/topic/sender/content, in `zerver/tests/test_message_review_notifications.py`

### Implementation for User Story 4

- [X] T056 [US4] Implement token generation (256-bit, stored SHA-256 hashed), verification, invalidation on resolution, and IP rate limiting via `rate_limiter` in `zerver/lib/message_review_links.py` (research.md R6, contracts/email-links.md)
- [X] T057 [US4] Implement `GET`/`POST /message-review/link/<token>` views with the required headers, action allow-list per purpose, eligibility recheck, attribution to recipient with route `email`, "Already resolved by <name> at <time>" and "Changed your mind?" flows in `zerver/views/message_review_links.py`, route in `zproject/urls.py`, and template `templates/zerver/message_review_link.html`
- [X] T058 [US4] Allow the resolve actions to accept route `email` and actor-recipient attribution (history and `RealmAuditLog`) in `zerver/actions/message_review.py` (FR-042, FR-030)
- [X] T059 [US4] Create sender-email links (view/withdraw) in the T035 email and reviewer digest emails with Approve/Reject/Open links; add reviewer digest template `templates/zerver/emails/message_review_digest.*` and the once-a-minute digest check with `last_review_digest_sent` state in `zerver/lib/message_review.py` and `zerver/worker/` / cron (FR-037, research.md R8)
- [ ] T060 [US4] Verify dev email preview at `/emails` for new templates in `zerver/lib/email_notifications.py`/`zerver/views/development/email_log.py` registry as needed

**Checkpoint**: US4 works independently, using US1–US3 actions

---

## Phase 7: User Story 5 - Approve & trust so good senders stop being reviewed (Priority: P2)

**Goal**: One-step approve and add to the channel's trusted-senders group, without group-management rights.

**Independent Test**: Approve & trust in a channel without skip group; group "<channel> trusted senders" created; next post delivered; still held in other review channels.

### Tests for User Story 5

- [X] T061 [P] [US5] Tests for first-trust group creation and naming, administration by channel administrators, `Stream.review_trusted_senders_group` linkage, refusal with `TRUST_NOT_ALLOWED` for shared/system skip groups (API and email), trust without group-management rights, audit entries (`USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` attributed to reviewer), next post delivered, in `zerver/tests/test_message_review.py`

### Implementation for User Story 5

- [X] T062 [US5] Implement `can_trust_sender` (allowed iff `Stream.can_skip_review_group` is nobody/unset or equals `Stream.review_trusted_senders_group` per data-model.md) in `zerver/lib/message_review.py`, exposed as `can_trust` on queue items (FR-026)
- [X] T063 [US5] Implement approve-and-trust in `do_resolve_held_message`: auto-create the trusted-senders group (setting `Stream.review_trusted_senders_group` and `Stream.can_skip_review_group`), add only that sender, bounded exception to group-management permission, record `trusted` event and audit log, in `zerver/actions/message_review.py` (FR-005, FR-026, FR-030)
- [ ] T064 [US5] Hide/refuse Approve & trust in queue UI and email when `can_trust` is false in `web/src/message_review_ui.ts`, `web/templates/message_review/` and `templates/zerver/message_review_link.html`
- [X] T065 [P] [US5] Document `approve_and_trust` and `TRUST_NOT_ALLOWED` in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`; web node test for hidden-when-disallowed in `web/tests/message_review_queue.test.cjs`

**Checkpoint**: US5 works independently

---

## Phase 8: User Story 6 - Configure review for a channel (Priority: P2)

**Goal**: Channel/org admins configure policy, review group, skip group, classifier mode in channel permissions, audit-logged.

**Independent Test**: As channel admin set policy/groups; validation rejects nobody review group; non-admins cannot change; audit entries have old/new values.

### Tests for User Story 6

- [X] T066 [P] [US6] Tests for `POST /streams` and `PATCH /streams/{id}` review params: permissions, nobody-group rejection when `Stream.review_policy` ≠ off, flag-off rejection of non-off policy, default off, any group incl. system groups for `Stream.can_skip_review_group`, `RealmAuditLog` old/new values, `PATCH /realm` `default_review_classifier_url` audit, claim lapse when review group changes (except hand-off), pending items remain reviewable after policy off, in `zerver/tests/test_message_review_settings.py`
- [ ] T067 [P] [US6] Tests for `stream op=update` events carrying review properties, and `PATCH /settings`, `/realm/user_settings_defaults` for `UserBaseSettings.enable_review_notifications_email` / `UserBaseSettings.enable_review_notifications_push`, in `zerver/tests/test_message_review_settings.py` and `zerver/tests/test_events.py`

### Implementation for User Story 6

- [X] T068 [US6] Implement review-setting changes with validation and `RealmAuditLog` old/new values in `zerver/actions/streams.py` using `do_change_stream_group_based_setting` for `Stream.can_review_messages_group` / `Stream.can_skip_review_group`, and policy/classifier fields for `Stream.review_policy`, `Stream.review_classifier_mode`, `Stream.review_classifier_url` (FR-001–FR-004, FR-008)
- [X] T069 [US6] Accept the new params in `zerver/views/streams.py` (create and patch), validate classifier URL format, and add `default_review_classifier_url` to `zerver/views/realm.py` and `zerver/actions/realm_settings.py`
- [X] T070 [US6] Add the notification settings endpoints/validators for the two review settings in `zerver/views/user_settings.py`, `zerver/views/realm_user_settings_defaults.py`, and `zerver/lib/user_settings.py`/`events.py` initial state
- [ ] T071 [US6] Propagate review properties in stream events/initial state and `stream_data` in `zerver/lib/events.py`, `zerver/lib/streams.py`, `zerver/lib/event_schema.py`
- [X] T072 [P] [US6] Document stream/realm/settings params and event properties in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`
- [ ] T073 [US6] Web Review section in channel permissions settings (policy, review group, skip group, classifier mode/URL; read-only for non-admins) in `web/src/stream_settings_ui.ts`, `web/src/stream_settings_data.ts`, `web/templates/stream_settings/stream_permissions.hbs`, and notification settings in `web/src/settings_notifications.ts` / `web/templates/settings/notification_settings.hbs`
- [ ] T074 [P] [US6] Web node tests for settings data in `web/tests/message_review_settings.test.cjs`
- [ ] T075 [US6] Realm onboarding suggestion for open-signup organizations to enable review for new members in the general channel using `OnboardingStep` in `zerver/lib/onboarding_steps.py`, `zerver/lib/events.py`, `web/src/onboarding_steps.ts` and a banner template (FR-047) with tests in `zerver/tests/test_onboarding_steps.py`
- [ ] T076 [US6] Visually verify the channel permissions Review section (themes, narrow widths, disabled states) per `.claude/skills/visual-test/SKILL.md`

**Checkpoint**: US6 works independently

---

## Phase 9: User Story 7 - Automatic classifier first, humans second (Priority: P3)

**Goal**: Optional classifier auto-approves/rejects clear cases; failures leave items for humans.

**Independent Test**: Stub classifier returns each verdict; approve/reject resolve automatically as route classifier; review/errors leave queued.

### Tests for User Story 7

- [X] T077 [P] [US7] Tests for request payload exactness (only FR-033 fields), strict response validation (verdict set, reason ≤ 500 chars), verdict handling, stale `HeldMessage.version`/non-pending discard, timeout/non-200/invalid JSON leave item queued with `HeldMessage.classifier_error`, single retry after 30 s for connection/5xx only, inheritance of realm default and mode off per `Stream.review_classifier_mode`, blocked-destination message, in `zerver/tests/test_message_review_classifier.py`
- [X] T078 [P] [US7] Tests for the Test endpoint: channel-administrator-only, output limited to status/elapsed/2,000 chars, blocked destinations reveal nothing, in `zerver/tests/test_message_review_classifier.py`

### Implementation for User Story 7

- [X] T079 [US7] Implement payload building, effective-URL resolution (`Stream.review_classifier_mode`, `Stream.review_classifier_url`, `Realm.default_review_classifier_url`), strict response validation and Smokescreen-denial mapping in `zerver/lib/message_review_classifier.py` (contracts/classifier.md, research.md R7)
- [X] T080 [US7] Implement the `message_review_classifier` queue worker using `OutgoingSession(role="message_review_classifier", timeout=10)`, row-locked version-checked result application, resolution with route `classifier`, and one delayed retry, in `zerver/worker/message_review_classifier.py`; register the queue in `zerver/lib/queue.py`/`zproject/settings` queue lists and `scripts/` supervisor/puppet configuration
- [X] T081 [US7] Enqueue classification on hold (T021) and on each sender edit (T032) in `zerver/actions/message_review.py`; record `classified` history events
- [X] T082 [US7] Implement `POST /streams/{id}/review/test_classifier` (synchronous, channel administrators only, `DESTINATION_NOT_PERMITTED` error) in `zerver/views/message_review.py` and `zproject/urls.py`
- [X] T083 [P] [US7] Document the Test endpoint and classifier fields in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`; document classifier contract and operator Smokescreen allow-list in `docs/production/` (e.g. `docs/production/security-model.md`)
- [ ] T084 [US7] Web: classifier mode/URL controls with Test button and result display, and classifier verdict/reason/error in the queue item, in `web/src/stream_settings_ui.ts`, `web/src/message_review_ui.ts`, `web/templates/message_review/` with node tests in `web/tests/message_review_settings.test.cjs`

**Checkpoint**: US7 works independently

---

## Phase 10: User Story 8 - Reviewer notifications (Priority: P3)

**Goal**: Live badge, privacy-preserving push, and rate-limited digest per notification settings.

**Independent Test**: Hold messages; badge updates live; push has only counts and channel names; digests ≤ 1 per 10 minutes and stop when nothing is unclaimed.

### Tests for User Story 8

- [X] T085 [P] [US8] Tests that reviewer push payloads contain only counts and channel names (no content/sender), respect `UserBaseSettings.enable_review_notifications_push`, and that held content never appears in logs, in `zerver/tests/test_message_review_notifications.py`

### Implementation for User Story 8

- [X] T086 [US8] Add the reviewer push payload type (counts and channel names only) via the `missedmessage_mobile_notifications` queue plumbing in `zerver/lib/push_notifications.py` and `zerver/worker/missedmessage_mobile_notifications.py` (FR-037, research.md R8); document in `docs/subsystems/mobile-push-notifications.md` or equivalent push docs
- [ ] T087 [US8] Ensure live badge updates and counts for reviewers/claimers within 5 s via `message_review_counts` in `web/src/message_review_events.ts` and `web/src/message_review_ui.ts` (SC-010); node tests in `web/tests/message_review_events.test.cjs`
- [ ] T088 [P] [US8] Add `CountStat` for held messages per day and query helpers for median resolution time, approve/reject ratio, classifier and email shares in `analytics/lib/counts.py` and `analytics/views/` support (FR-048), with tests in `analytics/tests/test_counts.py`

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, hardening and validation across stories

- [X] T089 [P] Write help center article `starlight_help/src/content/docs/message-review.mdx` and update `starlight_help/src/content/docs/channel-permissions.mdx` and `starlight_help/src/content/docs/moderating-open-organizations.mdx`, after reading `docs/documentation/helpcenter.md` (FR-049)
- [X] T090 [P] Add developer docs `docs/subsystems/message-review.md` (data model, lifecycle, email-link security, classifier SSRF model) and link from `docs/index.md`
- [ ] T091 [P] Security review pass for email links, classifier SSRF, access checks and logs (no held content in logs/analytics/push) in `zerver/lib/message_review*.py`, `zerver/views/message_review*.py`; add regression tests to `zerver/tests/test_message_review*.py`
- [ ] T092 Verify default-off invariance (SC-009): sending a non-held message adds no extra queries (`assert_database_query_count` in `zerver/tests/test_message_send.py`) and behaviour is unchanged with the flag off
- [X] T093 Run `./tools/lint`, `./tools/test-backend zerver.tests.test_message_review zerver.tests.test_message_review_links zerver.tests.test_message_review_classifier zerver.tests.test_message_review_settings zerver.tests.test_message_review_notifications zerver.tests.test_message_review_retention zerver.tests.test_openapi zerver.tests.test_event_system`, and `./tools/test-js-with-node` (full), fixing coverage gaps via `.claude/skills/fix-backend-coverage/SKILL.md` and `.claude/skills/debug-node-coverage/SKILL.md`
- [ ] T094 Run the `quickstart.md` manual scenarios 1–8 on `./tools/run-dev` and complete `.claude/skills/self-review/SKILL.md` checklist before proposing a PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational completion
- **Polish (Phase 11)**: Depends on all desired stories

### User Story Dependencies

- **US1 (P1)**: After Foundational; no story dependencies (MVP)
- **US2 (P1)**: After Foundational; touches the same `zerver/actions/message_review.py` as US1 so sequence after US1 in practice; independently testable
- **US3 (P1)**: After Foundational; extends `do_resolve_held_message` from US1 (T045 depends on T023)
- **US4 (P2)**: Needs resolve actions (T023, T045) and the sender email (T035)
- **US5 (P2)**: Extends resolve (T063 depends on T023/T045); queue UI changes depend on T051
- **US6 (P2)**: Backend settings (T068–T071) are independent of US1; web settings UI independent of Review view. US1 tests may set the model fields directly until US6 lands
- **US7 (P3)**: Hooks into hold (T021) and edit (T032); settings fields come from T004/T005, UI from US6 (T073)
- **US8 (P3)**: Uses `message_review_counts` from T049 and digest from T059

### Within Each Story

- Tests are written first and must fail before implementation
- Models (Foundational) → actions → lib → views → OpenAPI/changelog → web
- Each commit contains its tests; the API changelog lands with its endpoints

### Parallel Opportunities

- Phase 1: T002, T003 in parallel
- Phase 2: T005, T006, T008–T011, T014–T016 in parallel after T004/T007 where noted
- Within each story, all `[P]` test tasks run in parallel (different test files/functions), as do OpenAPI doc tasks and web node tests
- After Foundational, US6 backend (T066–T072) can proceed in parallel with US1–US3 by a different developer

---

## Parallel Example: User Story 1

```bash
# Launch US1 tests together:
Task: "T017 Tests for should_hold_message in zerver/tests/test_message_review.py"
Task: "T018 Visibility/leak tests in zerver/tests/test_message_review.py"
Task: "T019 Approve delivery tests in zerver/tests/test_message_review.py"

# Then docs and web tests alongside implementation:
Task: "T027 OpenAPI + changelog in zerver/openapi/zulip.yaml"
Task: "T029 Web node tests in web/tests/message_review.test.cjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational — includes the migration, flagged for maintainer sign-off)
2. Complete Phase 3 (US1) → STOP and VALIDATE with quickstart scenario 1
3. Because US1 alone has no reviewer UI, treat US1–US3 together as the first shippable increment behind `MESSAGE_REVIEW_ENABLED`

### Incremental Delivery

1. Setup + Foundational → US1 → US2 → US3 (P1 increment, demoable)
2. Add US4, US5, US6 (P2), each independently tested
3. Add US7, US8 (P3)
4. Polish: docs, security pass, full lint/test runs

### Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Pause for maintainer discussion before merging: security-sensitive code, migrations, multi-subsystem change (plan.md Constitution Check)
- Never edit `API_FEATURE_LEVEL` by hand; use `tools/create-api-changelog`
- Do not reference line numbers in comments or commit messages
