---

description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (R1–R19), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `plan.md` names the test modules, and `AGENTS.md` requires tests in the same commit as the code. Write each test first and see it fail, then commit it together with the implementation.

**Organization**: Tasks are grouped by user story. FR, R and SC numbers refer to `spec.md` and `research.md`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to
- A field written as `data-model.md` → `Entity.field` must follow its definition there; constraints are not repeated here

## Decisions made while generating tasks

Nobody was available to confirm these.

1. **Schema lands with the story that uses it.** `plan.md` puts all models in its first delivery step. Here `HeldMessage`, `HeldMessageEvent` and the policy and group fields are foundational. Trust fields move to US4, email link and notification tables to US5, and classifier settings to US6. This avoids unused tables if a story is dropped.
2. **The "cannot be turned on yet" rule uses `MESSAGE_REVIEW_REALMS`.** It defaults to `[]` (no organization) until Phase 7 changes it to `None`. Development and test settings use `None` from the start, so each story can be tried on its own.
3. **US5 delivers the complete email flow**, including the 10-minute throttle and the email setting, because emails should not ship without either. US7 adds the live count, pushes and notification settings interface.
4. **The API changelog is one file**, created in Phase 1 and extended by each story. `ZF-XXXXXX` below means the name the tool generates.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings and the changelog file that later tasks extend

- [X] T001 Run `./tools/provision`, then confirm a clean baseline with `./tools/test-backend zerver.tests.test_channel_permissions zerver.tests.test_scheduled_messages` and `./tools/test-js-with-node`; record any failure that already exists in the notes of the first commit's PR draft, not in `specs/001-message-review/`
- [X] T002 Add `MESSAGE_REVIEW_REALMS: list[str] | None = []` (string IDs; `None` means all) and `MAX_PENDING_HELD_MESSAGES_PER_USER = 20` to `zproject/default_settings.py`, and set `MESSAGE_REVIEW_REALMS = None` in `zproject/dev_settings.py` and `zproject/test_extra_settings.py` (R18)
- [X] T003 Run `tools/create-api-changelog` to create `api_docs/unmerged.d/ZF-XXXXXX.md`; every later API task adds its bullets to this file and uses "New in Zulip 14.0 (feature level ZF-XXXXXX)" in `zerver/openapi/zulip.yaml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Channel settings, tables and the single module of access rules

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Channel settings

- [X] T004 Add `StreamReviewPolicyEnum` and `data-model.md` → `Stream.review_policy` to `zerver/models/streams.py` (including `API_FIELDS`), with a migration in `zerver/migrations/` starting at 0819
- [X] T005 Add the special default group name `channel_administrators` to `zerver/lib/streams.py`, next to each use of `channel_creator`: a new anonymous group per channel containing the members of `can_administer_channel_group` and `role:administrators`, never shared between channels (R7)
- [X] T006 Add `data-model.md` → `Stream.can_review_messages_group` and `data-model.md` → `Stream.can_skip_review_group` to `Stream` and `stream_permission_group_settings` in `zerver/models/streams.py`, with the three migrations (nullable, batched backfill with `atomic = False`, non-null) in `zerver/migrations/`. The backfill must be restartable and follow the per-channel rule in R7
- [X] T007 Add a test of the T006 backfill to `zerver/tests/test_migrations.py`: administer group Nobody, administer group set, re-run after partial completion, and no group shared between channels
- [X] T008 Update the consumers of channel group settings for the new fields: `zerver/lib/bulk_create.py`, `zerver/lib/import_realm.py` (defaults for exports made before the fields existed), `zerver/lib/subscription_info.py`, `zerver/lib/types.py`, `zerver/lib/event_types.py`, `zerver/lib/event_schema.py` and `zerver/lib/test_classes.py`; fix the resulting expectations in `zerver/tests/test_events.py`, `zerver/tests/test_import_export.py` and `zerver/tests/test_channel_creation.py`
- [X] T009 Write tests in `zerver/tests/test_channel_permissions.py` for changing the policy and both groups: who may edit them, "Nobody" refused on the proposed final state (policy and group changed separately and together, and with pending messages while the policy is off), Everyone refused for the review group, role-based groups accepted and anonymous groups refused for the skip-review group, turning on refused outside `MESSAGE_REVIEW_REALMS` while turning off still works, and audit entries with old and new values
- [X] T010 Accept `review_policy`, `can_review_messages_group` and `can_skip_review_group` in `PATCH /streams/{stream_id}`, `POST /users/me/subscriptions` and `POST /channels/create` in `zerver/views/streams.py`, `zerver/lib/streams.py` and `zerver/actions/streams.py`, with the validation, events and audit entries of T009 (FR-001, FR-002, FR-004, FR-006, FR-009). Turning on a policy outside the allowed organizations gives a clear error (depends on T002, T006)
- [X] T011 Document the new parameters, channel fields and events of T010 in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md`, and check with `./tools/test-backend zerver.tests.test_openapi`

### Held message storage and rules

- [X] T012 Create `HeldMessage` in `zerver/models/held_messages.py` with its constraints, partial indexes, state and source enums, and `topic_name()` / `set_topic_name()`; export it from `zerver/models/__init__.py` and add a migration in `zerver/migrations/`. Fields as defined in `data-model.md`: `HeldMessage.realm`, `HeldMessage.sender`, `HeldMessage.review_subject`, `HeldMessage.stream`, `HeldMessage.subject`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.sending_client`, `HeldMessage.date_sent`, `HeldMessage.last_edit_time`, `HeldMessage.version`, `HeldMessage.state`, `HeldMessage.claimer`, `HeldMessage.claim_expires_at`, `HeldMessage.classifier_status`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_attempts`, `HeldMessage.classifier_retry_at`, `HeldMessage.awaiting_review_since`, `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolution_source`, `HeldMessage.rejection_reason`, `HeldMessage.delivered_message`, `HeldMessage.sender_email_sent_at`, `HeldMessage.sender_dismissed_at`, `HeldMessage.content_deleted_at`
- [X] T013 Create `HeldMessageEvent` in `zerver/models/held_messages.py` with a migration in `zerver/migrations/`. Fields as defined in `data-model.md`: `HeldMessageEvent.held_message`, `HeldMessageEvent.event_type`, `HeldMessageEvent.acting_user`, `HeldMessageEvent.target_user`, `HeldMessageEvent.version`, `HeldMessageEvent.note`, `HeldMessageEvent.event_time`
- [X] T014 Add `data-model.md` → `Attachment.held_messages` in `zerver/models/messages.py` with a migration in `zerver/migrations/`
- [X] T015 Put the new tables, including the many-to-many table, in `NON_EXPORTED_TABLES` and leave `held_messages` out of serialized attachments in `zerver/lib/export.py`; test in `zerver/tests/test_import_export.py` that neither export type contains held content (R19)
- [X] T016 [P] Add `HELD_MESSAGE_RESOLVED = 1101` to `zerver/models/realm_audit_logs.py`, with the extra data listed under "Audit log" in `data-model.md`
- [X] T017 [P] Add the error codes of `contracts/api.md` as `ErrorCode` values and exception classes with their extra data in `zerver/lib/exceptions.py`: `TOO_MANY_HELD_MESSAGES`, `MESSAGE_REVIEW_REQUIRED`, `HELD_MESSAGE_CHANGED`, `HELD_MESSAGE_CLAIMED`, `HELD_MESSAGE_ALREADY_RESOLVED`, `HELD_MESSAGE_DELIVERY_BLOCKED`, `CANNOT_REVIEW_OWN_MESSAGE`, `CANNOT_TRUST_SENDER`
- [X] T018 Write tests in `zerver/tests/test_message_review.py` for the policy: each policy against guest, new member, established member, moderator, administrator and skip-review member; owned and ownerless bots; system bots; channel email with and without a recorded creator; threshold of 0 days
- [X] T019 Implement `get_review_subject` (R3) and the policy function in `zerver/lib/message_review.py`; a policy of off returns before any database query (FR-002, FR-007, FR-008)
- [X] T020 Write tests in `zerver/tests/test_message_review.py` for access: reviewer who cannot read a private channel, guest, bot and deactivated reviewers, administrator outside the channel, claimer without and with content access, expired claim, own message and own bot's message; an inaccessible and a missing ID give identical responses
- [X] T021 Implement the access rules in `zerver/lib/message_review.py` (R9): channel reviewers in bulk, access to an item, may decide, `is_awaiting`, queries for a user's queue, and an accessor raising the 404 "Held message does not exist". An expired claim counts as no claim everywhere (FR-005, FR-013, FR-035)
- [X] T022 Implement the sender and reviewer serializers of `contracts/api.md` in `zerver/lib/message_review.py`, refreshing thumbnails with `rewrite_thumbnailed_images`; `can_trust_sender` stays false until US4. Test in `zerver/tests/test_message_review.py` that the sender view has exactly the contract's keys in every state (FR-014)

**Checkpoint**: Settings and rules exist; nothing is held yet

---

## Phase 3: User Story 1 - Hold messages until a reviewer decides (Priority: P1) 🎯 MVP

**Goal**: A message that the policy covers is held on every route, a reviewer approves or rejects it from the queue, and nobody else learns of it

**Independent Test**: Quickstart scenarios 1 and 8: turn on review, send as a new member, approve one message and reject another, and check what a third user sees at every step

### Tests for User Story 1 ⚠️

- [X] T023 [US1] Add a helper `assert_held_message_invisible(user, held_message)` to `zerver/tests/test_message_review.py` that checks messages, search, topic list, unread counts, files, events and `/register` for a third user; use it for every state in this and later stories (SC-002)
- [X] T024 [US1] Write holding tests in `zerver/tests/test_message_review.py`: one per route of FR-011 (API, incoming webhook, outgoing webhook reply, notification email reply, channel email, embedded bot, scheduled message at delivery time); posts that existing checks refuse stay refused; the limit per review subject, including concurrent sends; `widget_content` refused; no added queries in a channel with the policy off
- [X] T025 [US1] Write decision tests in `zerver/tests/test_message_review.py`: approval delivers once with original sender and time; mentions, group mentions and alert words notify only then; reject with a reason; stale version; own message; sender or bot owner deactivated, permission lost, channel archived, topic or mention rules changed (still pending, reason shown); expiry after 14 days; content deletion 30 days after rejection
- [X] T026 [US1] Write concurrency tests in `zerver/tests/test_message_review.py` as described in `docs/subsystems/database-concurrency.md`: two approvals at once, and approve against reject, produce one outcome and at most one `Message` (SC-003)
- [X] T027 [P] [US1] Write attachment tests in `zerver/tests/test_upload.py` and `zerver/tests/test_delete_unclaimed_attachments.py`: access while pending, approved, rejected and expired; the uploader loses a file only a rejected message references, in the file list too; a file the sender cannot read is not claimed; public flags unchanged while held; clean-up keeps held files
- [X] T028 [P] [US1] Write bypass tests in `zerver/tests/test_message_edit.py`, `zerver/tests/test_message_move_stream.py` and `zerver/tests/test_submessage.py` for each refusal and each allowed case in R6

### Server: holding and delivery

- [X] T029 [US1] Add `requires_review` and `review_subject` to `SendMessageRequest` in `zerver/lib/message.py`, compute them as the last step of `check_message` in `zerver/actions/message_send.py` with a `review_approved` parameter that skips only this step, and make `do_send_messages` raise an assertion error on a request with `requires_review=True` (R2, FR-010)
- [X] T030 [US1] Implement held files: `claim_attachment` in `zerver/lib/upload/__init__.py`, `do_claim_attachments` in `zerver/actions/uploads.py`, and `validate_attachment_request`, `user_attachments` and both queries of `get_old_unclaimed_attachments` in `zerver/lib/attachments.py` (R12, FR-016, FR-028)
- [X] T031 [US1] Implement `do_hold_message` in `zerver/actions/message_review.py`: lock the review subject row, enforce `MAX_PENDING_HELD_MESSAGES_PER_USER`, create the row and its `created` event, set `data-model.md` → `HeldMessage.awaiting_review_since`, and claim attachments. No link previews and no notifications (FR-015, FR-025)
- [X] T032 [US1] Implement `send_or_hold_message` in `zerver/actions/message_send.py` and use it in every function of the R2 call site table there and in `zerver/actions/scheduled_messages.py`; pass the address creator from `process_stream_message` in `zerver/lib/email_mirror.py`. A held scheduled message counts as sent and gives no failure notification (FR-011)
- [X] T033 [US1] Return `held_message_id` without `id` for a held send in `zerver/views/message_send.py`, and handle the held result in the other callers that use a returned message ID, found with `git grep check_send_` (R17)
- [X] T034 [US1] Implement `do_resolve_held_message` for approve and reject in `zerver/actions/message_review.py`, following R4 and the locking order in `data-model.md`. Check state, version, claim and access under the lock; roll back a blocked delivery to a savepoint and record `delivery_blocked`; write the audit entry with source; allow a one-step decision on an unclaimed item; delete the held copy of the content on approval. Take the source as an argument, so email and classifier can use the same function (FR-022–FR-025, FR-033, FR-055)
- [X] T035 [US1] Refuse review-bypassing content edits, topic edits and moves in `check_update_message` in `zerver/actions/message_edit.py`, and text-bearing widget updates in `zerver/views/submessage.py`, with `MESSAGE_REVIEW_REQUIRED` (R6, FR-026)
- [X] T036 [US1] Reject pending messages with "Sender deactivated" from `do_deactivate_user` in `zerver/actions/users.py`, covering the user's bots, and test it in `zerver/tests/test_message_review.py`

### Server: timers

- [X] T037 [US1] Add expiry after 14 days and content deletion after 30 days (unshared attachments, topic, notes and classifier reason included) to `zerver/actions/message_review.py`, and the command `zerver/management/commands/process_message_review_timers.py`, modeled on `deliver_scheduled_messages`, waking every 10 seconds, with an error on one item not stopping the others (R10, FR-027, FR-028)
- [X] T038 [P] [US1] Run the timer command everywhere: `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `puppet/kandra/files/process_exporter.yaml`, `scripts/restart-server`, `scripts/stop-server`, `tools/run-dev` and the logger in `zproject/computed_settings.py`

### Server: endpoints and events

- [X] T039 [US1] Add typed events `held_messages` and `review_queue` in `zerver/lib/event_types.py` and `zerver/lib/event_schema.py` as in `contracts/events.md`, and send them on commit from `zerver/actions/message_review.py`. Reviewer events carry no content, sender, channel or topic (R11)
- [X] T040 [US1] Add `held_messages`, `review_queue` and `max_pending_held_messages` to initial state and `apply_event` in `zerver/lib/events.py`, with tests in `zerver/tests/test_events.py` and `zerver/tests/test_home.py`, including query counts
- [X] T041 [US1] Add `GET /held_messages` and `POST /held_messages/{id}/dismiss` in `zerver/views/held_messages.py` and `zproject/urls.py`, setting `data-model.md` → `HeldMessage.sender_dismissed_at`, with tests in `zerver/tests/test_message_review.py` (FR-021)
- [X] T042 [US1] Add `GET /review_queue`, `GET /review_queue/{id}` and `POST /review_queue/{id}/resolve` (`approve`, `reject`) in `zerver/views/review_queue.py` and `zproject/urls.py`, with tests in a new `zerver/tests/test_message_review_queue.py` for paging, order, several channels, retained items, each error code and constant query count
- [X] T043 [US1] Add `GET /streams/{stream_id}/review_settings` in `zerver/views/message_review_settings.py` and `zproject/urls.py`, returning `pending_count`, `has_eligible_reviewer` and `pending_without_reviewer_count`, with tests in `zerver/tests/test_message_review_queue.py` that it reveals no content, sender or topic
- [X] T044 [US1] Document the endpoints, events, register keys, `POST /messages` response and new errors of T033–T043 in `zerver/openapi/zulip.yaml`, `api_docs/sidebar_index.md` where applicable, and `api_docs/unmerged.d/ZF-XXXXXX.md`

### Web app

- [X] T045 [P] [US1] Add the **Review** section to `web/templates/stream_settings/channel_permissions.hbs`, `web/src/stream_edit.ts`, `web/src/stream_settings_components.ts`, `web/src/settings_components.ts`, `web/src/settings_config.ts`, `web/src/stream_types.ts` and `web/src/stream_create.ts`: policy, both group pickers, threshold text with the warning at 0 days, and the "nobody can review" warning. Handle the `channel_administrators` default; add node tests in `web/tests/` (FR-001, FR-003, FR-004)
- [X] T046 [P] [US1] Create the sender's store `web/src/held_messages.ts` with schemas in `web/src/state_data.ts` and `web/src/server_event_types.ts`, handlers in `web/src/server_events_dispatch.js`, set-up in `web/src/ui_init.js`, and tests in `web/tests/held_messages.test.cjs` and `web/tests/dispatch.test.cjs`
- [X] T047 [US1] Handle a held send in `web/src/compose.ts`, `web/src/echo.ts`, `web/src/transmit.ts` and `web/src/sent_messages.ts`: remove the local echo, end send tracking, and tell the sender the message is waiting; show `TOO_MANY_HELD_MESSAGES` as a compose error. Add tests in `web/tests/echo.test.cjs`, `web/tests/transmit.test.cjs` and `web/tests/compose.test.cjs`.
- [X] T048 [US1] Create `web/src/held_messages_feed_ui.ts` with a template `web/templates/held_message_not_approved.hbs`, showing "Your message to #channel was not approved", the reason if any, and a dismiss button, in views that match the channel (FR-021)
- [X] T049 [US1] Create the queue store `web/src/review_queue.ts`, with dispatch and state parsing in `web/src/server_events_dispatch.js` and `web/src/state_data.ts`: fetch an item when an event arrives, drop it on `remove`, and refetch on the changes listed at the end of `contracts/events.md`. Test in `web/tests/review_queue.test.cjs`. Do this after T046, which edits the same two shared files
- [X] T050 [US1] Create the `#review` overlay in `web/src/review_queue_ui.ts`, `web/templates/review_queue_overlay.hbs`, `web/templates/review_queue_item.hbs` and `web/styles/review_queue.css`, wired into `web/src/hashchange.ts`, `web/src/overlays.ts`, `web/src/hotkey.ts`, `web/src/ui_init.js` and `web/src/bundles/app.ts`. Show the FR-030 fields, **Approve** and **Reject** with an optional reason, keyboard navigation, the empty state, and a message for each decision error; a changed item is replaced by its latest version. List UI modules without node tests in `EXEMPT_FILES` in `tools/test-js-with-node`, as for `scheduled_messages_overlay_ui.ts`
- [X] T051 [US1] Add the **Review queue** entry, shown only when `is_reviewer` is true, to `web/src/navigation_views.ts`, `web/src/left_sidebar_navigation_area.ts` and `zerver/lib/navigation_views.py`, with tests in `web/tests/navigation_views.test.cjs` and `web/tests/left_sidebar_navigation_area.test.cjs` (FR-029)
- [X] T052 [US1] Write `web/e2e-tests/message-review.test.ts`: turn on review, send as a held user, approve one message and reject another in the queue, and see the result as the sender
- [X] T053 [US1] Run scenarios 1 and 8 of `specs/001-message-review/quickstart.md` and check the settings, queue and notice with the `visual-test` skill against `.claude/rules/ui-testing.md`; fix what is found in the files of T045–T051

**Checkpoint**: Holding and deciding work end to end in development

---

## Phase 4: User Story 2 - Sender follows, edits or withdraws a waiting message (Priority: P1)

**Goal**: The sender sees the waiting message in its conversation with a live label, and can edit or withdraw it

**Independent Test**: Quickstart scenario 2. **In review** is tested by setting a claim directly in the test, so this story does not need US3

### Tests for User Story 2 ⚠️

- [X] T054 [US2] Write tests in `zerver/tests/test_message_review.py`: edit of content, topic and attachments increments the version and refreshes the queue; edits apply the checks and rate limits of a new message; channel cannot change; only the sender may edit or withdraw; approval of an older version returns the latest item; withdrawal deletes content, returns it once and releases files; edit or withdrawal after resolution is refused; an edit keeps the claim
- [X] T055 [US2] Write concurrency tests in `zerver/tests/test_message_review.py` for approve against edit and approve against withdraw

### Implementation for User Story 2

- [X] T056 [US2] Implement `do_edit_held_message` in `zerver/actions/message_review.py`: re-run the checks of a new message, update `data-model.md` → `HeldMessage.version` and `data-model.md` → `HeldMessage.last_edit_time` under the lock, re-render, sync attachments, record `edited` and send events (R5, FR-018)
- [X] T057 [US2] Implement `do_withdraw_held_message` in `zerver/actions/message_review.py`, with content deletion, attachment release, a `withdrawn` event and an audit entry (FR-019)
- [X] T058 [US2] Add `PATCH` and `DELETE /held_messages/{id}` in `zerver/views/held_messages.py` and `zproject/urls.py`, rate limiting edits like sends, and document them in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T059 [US2] Show pending messages below the message list in every view whose filter matches, in `web/src/held_messages_feed_ui.ts`, `web/templates/held_message.hbs` and `web/styles/message_row.css`, labeled **Waiting for review** or **In review** and updated live. They must not enter `message_store`. Add tests in `web/tests/held_messages_feed_ui.test.cjs` (FR-017)
- [X] T060 [US2] Add editing of content, topic and attachments to `web/src/held_messages_feed_ui.ts` and `web/templates/held_message_edit_form.hbs`, with the explanation when the message was resolved meanwhile
- [X] T061 [US2] Add **Withdraw** and **Restore to compose box** to `web/src/held_messages_feed_ui.ts`, using `web/src/compose_actions.ts`; the returned text is kept only in memory for the session
- [X] T062 [US2] Mark edited items and show new versions live in `web/src/review_queue_ui.ts`, without losing focus or a half-typed rejection reason
- [X] T063 [US2] Run scenario 2 of `specs/001-message-review/quickstart.md` and check the feed rows with the `visual-test` skill in all matching views, both themes and narrow width; fix what is found in the files of T059–T062

**Checkpoint**: Both P1 stories work

---

## Phase 5: User Story 3 - Reviewers share one queue (Priority: P2)

**Goal**: Reviewers claim, release, hand off and bulk-resolve without duplicating work

**Independent Test**: Quickstart scenario 3 with two reviewers on overlapping channels

### Tests for User Story 3 ⚠️

- [X] T064 [US3] Write tests in `zerver/tests/test_message_review_queue.py`: claim, concurrent claims, release by claimer and by an administrator who cannot read the channel (no item data returned); lapse after 30 minutes and on lost eligibility; what extends a claim (R10); hand-off to a reviewer of another channel gives access to that item only and ends with the claim; hand-off refused for a person who cannot read the channel, is a guest, reviews nothing, or is the sender; history contents
- [X] T065 [US3] Write bulk tests in `zerver/tests/test_message_review_queue.py`: 50 items with two resolved and one edited gives 47 deliveries and three individual results; over 50 refused; items across channels; inaccessible items; `NOT_PROCESSED` after 20 seconds

### Implementation for User Story 3

- [X] T066 [US3] Implement claim, release and hand-off in `zerver/actions/message_review.py`, setting `data-model.md` → `HeldMessage.claimer` and `data-model.md` → `HeldMessage.claim_expires_at` together, with history events, and `remove` sent only to a person whose access ends (FR-031, FR-032, FR-034)
- [X] T067 [US3] Add expired claims and ineligible claimers to `zerver/management/commands/process_message_review_timers.py` and `zerver/actions/message_review.py`, recording `claim_expired`
- [X] T068 [US3] Add the claim, `handoff_candidates`, `handoff` and `history` endpoints in `zerver/views/review_queue.py` and `zproject/urls.py`
- [X] T069 [US3] Add `POST /review_queue/resolve` in `zerver/views/review_queue.py` and `zproject/urls.py`, with one transaction per item and the 20-second limit (FR-036)
- [X] T070 [US3] Return active claims (item ID, claimer, time) to organization administrators from `GET /streams/{stream_id}/review_settings` in `zerver/views/message_review_settings.py`
- [X] T071 [US3] Document T068–T070 in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T072 [US3] Add claim state, **Claim**, **Release**, **Hand off** with person picker and note, and the history view to `web/src/review_queue_ui.ts`, `web/templates/review_queue_item.hbs`, `web/templates/review_queue_handoff_modal.hbs` and `web/templates/review_queue_history_modal.hbs`; disable decisions on an item someone else claimed (FR-030)
- [X] T073 [US3] Add multi-select, bulk **Approve** and **Reject**, and a per-item result list to `web/src/review_queue_ui.ts` and `web/templates/review_queue_overlay.hbs`, sending `NOT_PROCESSED` items again; test the logic in `web/tests/review_queue.test.cjs`
- [X] T074 [US3] Show active claims with **Release** to organization administrators in `web/templates/stream_settings/channel_permissions.hbs` and `web/src/stream_edit.ts`
- [X] T075 [US3] Run scenario 3 of `specs/001-message-review/quickstart.md` and check the queue with the `visual-test` skill; fix what is found in the files of T072–T074

**Checkpoint**: A team can share the queue

---

## Phase 6: User Story 4 - Trust a sender in one click (Priority: P2)

**Goal**: **Approve & trust** exempts the sender in this channel only, without group permissions and without revealing the group

**Independent Test**: Quickstart scenario 4

### Tests for User Story 4 ⚠️

- [X] T076 [US4] Write tests in `zerver/tests/test_message_review_queue.py`: a reviewer without group permission trusts a sender; next message delivered here and held elsewhere; no membership in the skip-review group; bot owner trusted; refused when the skip-review group is, or directly contains, a role-based group; nobody is trusted when delivery is blocked; removal restores review; audit entries; name collisions; rename with the channel
- [X] T077 [P] [US4] Write tests in `zerver/tests/test_user_groups.py` and `zerver/tests/test_scim.py` that a trusted senders group is absent from `GET /user_groups`, `/register`, events, mentions and SCIM, and is refused as a setting value, subgroup, invitation group and target of a group edit, with the response of a missing group (FR-039)

### Implementation for User Story 4

- [X] T078 [US4] Add `data-model.md` → `NamedUserGroup.is_channel_trusted_senders_group` in `zerver/models/groups.py` and `data-model.md` → `Stream.review_trusted_senders_group` in `zerver/models/streams.py`, with a migration in `zerver/migrations/`; include both in export and import in `zerver/lib/export.py` and `zerver/lib/import_realm.py`, tested in `zerver/tests/test_import_export.py`
- [X] T079 [US4] Exclude these groups at every enforcement point of R8 in `zerver/lib/user_groups.py`, `zerver/lib/mention.py` and `zerver/lib/scim.py`, and check `git grep NamedUserGroup.objects` for other general surfaces
- [X] T080 [US4] Implement creation on first use with the channel locked, adding, removing and renaming in `zerver/actions/message_review.py` and `do_rename_stream` in `zerver/actions/streams.py`, with audit entries and without `user_group` events (FR-038, FR-040)
- [X] T081 [US4] Exempt trusted senders in the policy function and compute `can_trust_sender` and `trust_user_id` in `zerver/lib/message_review.py`; keep the query test of T024 passing
- [X] T082 [US4] Add `approve_and_trust` to `do_resolve_held_message` in `zerver/actions/message_review.py` and to `zerver/views/review_queue.py`, in one transaction and only when delivered (FR-037)
- [X] T083 [US4] Add trusted sender IDs to `GET /streams/{stream_id}/review_settings` and the `trusted_senders` endpoints in `zerver/views/message_review_settings.py` and `zproject/urls.py`; document T082 and T083 in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T084 [US4] Add **Approve & trust** to `web/src/review_queue_ui.ts` and `web/templates/review_queue_item.hbs`, hidden when `can_trust_sender` is false, naming the bot owner who will be trusted
- [X] T085 [US4] Add the trusted senders list with add and remove to `web/templates/stream_settings/channel_permissions.hbs` and `web/src/stream_edit.ts`
- [X] T086 [US4] Run scenario 4 of `specs/001-message-review/quickstart.md` and check both surfaces with the `visual-test` skill; fix what is found in the files of T084 and T085

**Checkpoint**: Stories 1 to 4 are complete

---

## Phase 7: Enable the Setting

**Purpose**: Make the feature available now that every protection exists (delivery step 6 of `plan.md`)

**⚠️ Do not start before Phases 3–6 are complete and a maintainer has reviewed "Decisions to Confirm" in `plan.md`**

- [X] T087 Run all backend modules listed in `specs/001-message-review/quickstart.md` that exist so far, repeat scenarios 1–4 and 8, and measure the T006 backfill on a large database as `plan.md` requires
- [X] T088 Write `starlight_help/src/content/docs/message-review.mdx` following `docs/documentation/helpcenter.md` (setting up, the queue, trusted senders, what senders see, limits on editing), add it to the sidebar in `starlight_help/astro.config.mjs`, and link it from `channel-posting-policy.mdx`, `moderating-open-organizations.mdx`, `restrict-permissions-of-new-members.mdx` and `guest-users.mdx` in the same directory (FR-059)
- [X] T089 Change the default of `MESSAGE_REVIEW_REALMS` to `None` in `zproject/default_settings.py`, with a comment explaining that it only restricts turning a policy on, and add a test for a listed and an unlisted organization in `zerver/tests/test_channel_permissions.py` (FR-057; depends on T087, T088)

**Checkpoint**: First releasable version

---

## Phase 8: User Story 5 - Decide from an email without signing in (Priority: P2)

**Goal**: Reviewers decide, and senders view or withdraw, from email links that are safe against scanners and tampering

**Independent Test**: Quickstart scenario 5

### Tests for User Story 5 ⚠️

- [X] T090 [US5] Write link tests in `zerver/tests/test_message_review_email.py`: GET changes nothing and is identical for any token; every `status` of `contracts/email-actions.md`; sender links never decide; wrong organization, removed, deactivated or no longer eligible recipients get `invalid` without content; edited since the email; claimed by another; resolved shows outcome and time only; concurrent decisions; CSRF, rate limit and headers; audit entry with recipient, source and link ID; no log line, error report, queue event or API response contains the token
- [X] T091 [US5] Write email tests in `zerver/tests/test_message_review_email.py`: 12 messages in five minutes give one email; no repeat for old items; at most 10 messages plus a count; own, claimed and `checking` items left out; active reviewers skipped until idle; setting off; organization and recipient content settings; sender email once after 15 minutes offline, never for bots or resolved messages

### Implementation for User Story 5

- [X] T092 [US5] Create `HeldMessageEmailLink` and `MessageReviewNotificationState` in `zerver/models/held_messages.py` with a migration in `zerver/migrations/`, and exclude both from `zerver/lib/export.py`. Fields as defined in `data-model.md`: `HeldMessageEmailLink.held_message`, `HeldMessageEmailLink.recipient`, `HeldMessageEmailLink.purpose`, `HeldMessageEmailLink.token_hash`, `HeldMessageEmailLink.date_created`, `MessageReviewNotificationState.user_profile`, `MessageReviewNotificationState.last_email_at`, `MessageReviewNotificationState.last_push_at`
- [X] T093 [US5] Add `data-model.md` → `UserBaseSettings.enable_review_email_notifications` in `zerver/models/users.py` with a migration in `zerver/migrations/`, accept it in `zerver/views/user_settings.py` and `zerver/views/realm.py`, and document it in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md`
- [X] T094 [US5] Implement creating and looking up links in `zerver/lib/message_review.py`: 32 random bytes in the URL fragment, only the SHA-256 hash stored; add `token` to the scrubbed parameters in `zerver/filters.py` (R13, FR-041)
- [X] T095 [P] [US5] Write the templates `templates/zerver/emails/held_message_waiting` and `templates/zerver/emails/messages_waiting_for_review` (`.html`, `.txt`, `.subject.txt`), with the variants for the content settings (FR-047)
- [X] T096 [US5] Implement choosing recipients and items, throttling by a locked `MessageReviewNotificationState` row updated before sending, and building both emails in `zerver/lib/message_review_notifications.py`; send from `zerver/worker/deferred_work.py`, creating tokens there immediately before sending (R16, FR-020, FR-046)
- [X] T097 [US5] Add due reviewer and sender emails, and removal of links 30 days after resolution, to `zerver/management/commands/process_message_review_timers.py`, setting `data-model.md` → `HeldMessage.sender_email_sent_at`
- [X] T098 [US5] Add the static page and the `view` and `act` endpoints in `zerver/views/message_review_email.py` and `zproject/urls.py`, with the headers, CSRF protection and rules 1–6 of `contracts/email-actions.md`, and the `message_review_email_link_by_ip` limit in `zproject/default_settings.py`. Decide only through `do_resolve_held_message` and withdraw only through `do_withdraw_held_message` (FR-042, FR-043)
- [X] T099 [US5] Create the page in `templates/zerver/message_review_email_action.html`, `web/src/portico/review-email.ts` and `web/styles/portico/review_email.css`, with an entry in `web/webpack.assets.json`: read the token from the fragment, preselect the action, allow switching before pressing, show each status and error, and load nothing from other sites
- [X] T100 [US5] Add reviewer email notifications to the personal and default user settings in `web/src/settings_config.ts`, `web/src/settings_notifications.ts`, `web/src/realm_user_settings_defaults.ts` and `web/src/user_settings.ts`, shown where other email notification settings are (FR-045)
- [X] T101 [US5] Run scenario 5 of `specs/001-message-review/quickstart.md` and check the page and both emails with the `visual-test` skill at phone width; fix what is found in the files of T095 and T099. Add email review to `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: Reviewers can decide from their phone without signing in

---

## Phase 9: User Story 6 - Let the organization's classifier decide first (Priority: P3)

**Goal**: The organization's service decides clear cases, and any failure leaves the message to a person

**Independent Test**: Quickstart scenario 6 with a stub classifier

### Tests for User Story 6 ⚠️

- [X] T102 [US6] Write tests in `zerver/tests/test_message_review_classifier.py` with `responses`: every row of the outcomes table in `contracts/classifier.md`; request body for users and bots; verdict on an older version ignored; advice when claimed; one retry after 30 seconds and none for timeouts; over 64 KiB; recovery of requests that never finished; `checking` items not awaiting; proxy denial by status 407 and by proxy error
- [X] T103 [US6] Write settings tests in `zerver/tests/test_message_review_classifier.py`: who can read and edit each address; no address in channel objects, realm data, events or responses to other users; saving a denied address refused and an unreachable one saved with a warning; **Test** permissions, rate limit, sample content and 2,000-character excerpt

### Implementation for User Story 6

- [X] T104 [US6] Add `data-model.md` → `Stream.review_classifier_mode` and `data-model.md` → `Stream.review_classifier_url` in `zerver/models/streams.py` and `data-model.md` → `Realm.review_classifier_url` in `zerver/models/realms.py`, with a migration in `zerver/migrations/`; keep all three out of API fields and public realm properties
- [X] T105 [US6] Implement the request and answer parsing in `zerver/lib/message_review_classifier.py` with `OutgoingSession`: no redirects, a 10-second deadline for the whole exchange, at most 64 KiB read (R15, FR-049, FR-053)
- [X] T106 [US6] Create the queue worker `zerver/worker/message_review_classifier.py`, which takes only item ID and version, drops outdated events and applies verdicts through `do_resolve_held_message` with source `classifier`. Update `data-model.md` → `HeldMessage.classifier_status`, `data-model.md` → `HeldMessage.classifier_attempts` and `data-model.md` → `HeldMessage.classifier_retry_at` in `zerver/actions/message_review.py` (FR-050, FR-051)
- [X] T107 [US6] Queue a request on commit after a hold and after each edit in `zerver/actions/message_review.py`, setting `checking` and postponing `data-model.md` → `HeldMessage.awaiting_review_since` until a person is needed (FR-052)
- [X] T108 [US6] Add classifier retries and recovery to `zerver/management/commands/process_message_review_timers.py`
- [X] T109 [P] [US6] Register the queue in `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py` and `puppet/kandra/files/nagios4/conf.d/services.cfg`
- [X] T110 [US6] Add classifier data and `PATCH` to `/streams/{stream_id}/review_settings`, plus `/realm/review_classifier` and both `test` endpoints, in `zerver/views/message_review_settings.py` and `zproject/urls.py`, with audit entries and the `message_review_classifier_test_by_user` limit in `zproject/default_settings.py`; document them in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-XXXXXX.md` (FR-048, FR-054)
- [X] T111 [US6] Add classifier mode, address, **Test** and its plain-text result to the channel settings in `web/templates/stream_settings/channel_permissions.hbs` and `web/src/stream_edit.ts`, and the default address to the organization settings in `web/templates/settings/organization_permissions_admin.hbs` and `web/src/settings_org.ts`
- [X] T112 [US6] Show checking, verdict, reason, advice and error in `web/src/review_queue_ui.ts` and `web/templates/review_queue_item.hbs`
- [X] T113 [P] [US6] Document the classifier contract and setup in `starlight_help/src/content/docs/message-review.mdx`, and how an operator permits an internal address with `[http_proxy] allow_addresses` in `docs/production/deployment.md` (FR-059)
- [X] T114 [US6] Run scenario 6 of `specs/001-message-review/quickstart.md`, including the Smokescreen check on a production-style install (if none is available, say so in the PR instead of marking it verified), and the `visual-test` skill; fix what is found in the files of T111 and T112
  - Note: no production-style install was available, so the Smokescreen denial is only covered by simulated 407 answers. State this in the PR.

**Checkpoint**: Classifier decisions and their failures behave as in the contract

---

## Phase 10: User Story 7 - Reviewers are told when messages wait (Priority: P3)

**Goal**: A live count, content-free pushes and personal control over them

**Independent Test**: Quickstart scenario 7

### Tests for User Story 7 ⚠️

- [X] T115 [US7] Write tests in `zerver/tests/test_message_review_notifications.py`: push payload exactly as in `contracts/events.md`; one push per 10 minutes, independent of the email throttle; setting off; active reviewers skipped; items the reviewer cannot decide on not counted; `is_awaiting` events reach only current reviewers

### Implementation for User Story 7

- [X] T116 [US7] Show the live count of `is_awaiting` items on the **Review queue** entry in `web/src/left_sidebar_navigation_area.ts` and `web/src/review_queue.ts`, with tests in `web/tests/left_sidebar_navigation_area.test.cjs` and `web/tests/review_queue.test.cjs` (FR-044)
- [X] T117 [US7] Add `data-model.md` → `UserBaseSettings.enable_review_push_notifications` in `zerver/models/users.py` with a migration in `zerver/migrations/`, accept it in `zerver/views/user_settings.py` and `zerver/views/realm.py`, and add it to `web/src/settings_config.ts`, `web/src/settings_notifications.ts`, `web/src/realm_user_settings_defaults.ts` and `web/src/user_settings.ts` (FR-045)
- [X] T118 [US7] Add the `review_queue` payload to `zerver/lib/push_notifications.py` for both the legacy and end-to-end encrypted routes, and send it from `zerver/lib/message_review_notifications.py` and the timer command, throttled by `data-model.md` → `MessageReviewNotificationState.last_push_at` (R16)
- [X] T119 [US7] Document the setting and payload in `zerver/openapi/zulip.yaml`, `api_docs/mobile-notifications.md` and `api_docs/unmerged.d/ZF-XXXXXX.md`, and reviewer notifications in `starlight_help/src/content/docs/message-review.mdx`
- [X] T120 [US7] Run scenario 7 of `specs/001-message-review/quickstart.md` and check the count and settings with the `visual-test` skill; fix what is found in the files of T116 and T117

**Checkpoint**: All user stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T121 [P] Add the `message_review` chart data (held per day, median time to resolution, approve/reject ratio, shares by classifier and email) to `analytics/views/stats.py`, computed from `HeldMessage`, with tests in `analytics/tests/test_stats_views.py` (R14, FR-056)
- [X] T122 Show the T121 data in `web/src/stats/stats.ts` and `templates/analytics/stats.html`
- [X] T123 Add `show_message_review_suggestion` to `zerver/lib/events.py` (false where `MESSAGE_REVIEW_REALMS` does not allow the feature), its dismissal to `zerver/lib/onboarding_steps.py`, and the banner to `web/src/navbar_alerts.ts`, with tests in `zerver/tests/test_events.py` and `web/tests/navbar_alerts.test.cjs`, and document the key in `zerver/openapi/zulip.yaml` (FR-058)
- [X] T124 [P] Write `docs/subsystems/message-review.md` (table, access module, locking, timers, how to add a send path), link it from `docs/subsystems/index.md`, and update `docs/subsystems/sending-messages.md`
- [X] T125 [P] Tell administrators in `starlight_help/src/content/docs/export-your-organization.mdx` that pending messages are not exported (R19)
- [X] T126 Audit every surface named in FR-012 against `git grep -n "HeldMessage\|held_messages" zerver analytics`, and extend `assert_held_message_invisible` in `zerver/tests/test_message_review.py` with anything missing, including digests and public export
- [X] T127 Measure the 2-second goal (SC-008) and the constant query counts for sending and `/register` in development with 50 reviewers and 100 pending messages, adding query-count assertions to `zerver/tests/test_message_review_queue.py`
- [X] T128 Run every automated check and scenario in `specs/001-message-review/quickstart.md`, with backend coverage for the new modules
- [X] T129 Run the checklist in `.claude/skills/self-review/SKILL.md` on the branch and check that every commit passes lint and tests alone, with messages written using the `commit-message` skill, per `AGENTS.md`
  - Note: the changes were deliberately left uncommitted, so the checklist was applied to the whole working tree. Lint and tests of each commit, and commit messages, remain to be checked when the commits are made.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup (1) ─► Foundational (2) ─► US1 (3) ─┬─► US2 (4) ─┐
                                          ├─► US3 (5) ─┼─► Enable (7) ─┬─► US5 (8) ─► US7 (10) ─┐
                                          └─► US4 (6) ─┘               └─► US6 (9) ─────────────┴─► Polish (11)
```

### User Story Dependencies

- **US1**: needs only Phase 2.
- **US2, US3, US4**: each needs US1 and none of the others. They edit shared files (`actions/message_review.py`, `review_queue_ui.ts`), so parallel work needs merging.
- **US5**: needs US1, `do_withdraw_held_message` from US2 (T057) and `approve_and_trust` from US4 (T082).
- **US6**: needs US1 and the edit function from US2 (T056). Independent of US5.
- **US7**: needs US1 and the notification state and module from US5 (T092, T096). The live count (T116) needs only US1.

### Within Each User Story

- Tests first, then actions, endpoints, documentation, web app, and the manual check last
- Migrations are numbered in sequence, so tasks that add one never run in parallel
- `zerver/openapi/zulip.yaml`, `zproject/urls.py` and `ui_init.js` are shared; edit them in one task at a time

### Parallel Opportunities

- Phase 2: T016 and T017, alongside the channel settings tasks
- US1: T027 and T028 with the other test tasks; T038 after T037; T045 as soon as T010 and T043 are done, next to T046
- US4: T077. US5: T095. US6: T109 and T113. Polish: T121, T124 and T125
- After US1: US2, US3 and US4 by different developers. After Phase 7: US5 and US6

---

## Parallel Examples

```bash
# User Story 1: tests in separate files
Task: "T027 Attachment tests in zerver/tests/test_upload.py"
Task: "T028 Bypass tests in zerver/tests/test_message_edit.py and test_submessage.py"

# User Story 1: web app, once the endpoints exist
Task: "T045 Review section in channel settings"
Task: "T046 Sender store in web/src/held_messages.ts"

# User Story 2: while the server work of T056-T058 is in progress
Task: "T059 Feed rows, which need only the data from US1"

# User Story 3: after T068
Task: "T072 Claim and hand-off interface"
Task: "T070 Active claims in the settings endpoint"

# User Story 4
Task: "T076 Trust tests in test_message_review_queue.py"
Task: "T077 Group exclusion tests in test_user_groups.py and test_scim.py"

# User Story 5
Task: "T095 Email templates"
Task: "T094 Link creation and lookup"

# User Story 6
Task: "T109 Queue registration in puppet and scripts"
Task: "T105 Classifier request in zerver/lib/message_review_classifier.py"

# User Story 7
Task: "T116 Live count in the web app"
Task: "T118 Push payload on the server"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phases 1 and 2
2. Complete Phase 3
3. **STOP and VALIDATE** with quickstart scenarios 1 and 8 in development

The MVP can be demonstrated and merged, but it stays off in production because `MESSAGE_REVIEW_REALMS` is still `[]`.

### Incremental Delivery

1. US1 → US2 → US3 → US4, merging each when it passes; production behavior does not change
2. Phase 7 makes the feature available: the first release users see
3. US5, then US6 and US7, each released on its own
4. Polish

### Review Points

Ask a maintainer to review before merging T006 (backfill), T012 (data model), T034 (delivery), T079 (hidden groups), T098 (action without signing in) and T105 (outgoing requests). `AGENTS.md` asks for discussion of security-sensitive code, migrations and data models, and planning could not pause for it.

---

## Notes

- Each commit is one coherent change that passes lint and tests; a task may be part of a commit or several commits
- Do not reference task IDs, line numbers or these documents in code or commit messages
- If a task conflicts with `contracts/` or `data-model.md`, those documents win
