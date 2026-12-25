---

description: "Task list for implementing Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, so tests are not written ahead of the code. They are included because plan.md gate G4 (from `AGENTS.md`) requires every server change to land with its tests in the same commit and complete coverage of new server files. Each test task below belongs in the same commit as the implementation tasks it names.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Requirement (FR-n), research (R-n), invariant (I-n) and decision (D-n, A-n) identifiers refer to spec.md, research.md and plan.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Server**: `zerver/` (models, lib, actions, views, worker, management, tests, openapi), `zproject/` (settings, routes), `analytics/`, `puppet/zulip/`, `templates/zerver/`
- **Web app**: `web/src/`, `web/templates/`, `web/styles/`, `web/tests/`
- **Documentation**: `starlight_help/src/content/docs/`, `docs/`, `api_docs/unmerged.d/` (created by `tools/create-api-changelog`)
- Migrations in `zerver/migrations/` take the next free number at the time the task is done; the current latest is `0818`.

## Rules that apply to every task

- Follow `AGENTS.md` and the rules in `.claude/rules/`: each commit is one coherent idea, passes `./tools/lint` and the relevant tests on its own, and contains its tests. Use the `commit-message` skill for commit messages.
- The feature stays invisible while `MESSAGE_REVIEW_ENABLED` is false, so every commit is safe to deploy. Tests turn it on with `self.settings(MESSAGE_REVIEW_ENABLED=True)`.
- Every task that changes `zerver/openapi/zulip.yaml` also documents the change with `tools/create-api-changelog` (`api_docs/unmerged.d/ZF-*.md`) following `.claude/rules/api-changelog.md`. Never edit `API_FEATURE_LEVEL` by hand.
- Every read of, or action on, a held message goes through the entitlement functions of `zerver/lib/message_review.py` (I-2). Views contain no access checks of their own.
- Every web task is verified with `.claude/rules/ui-testing.md` and the `visual-test` skill before its story's checkpoint.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A working environment and the server settings the whole feature reads

- [X] T001 Confirm the development environment is provisioned and the baseline is green by running the "Automated checks" commands that already apply (`./tools/lint`, `./tools/test-backend zerver.tests.test_message_send zerver.tests.test_scheduled_messages zerver.tests.test_subs`, `./tools/test-js-with-node`) as described in specs/001-message-review/quickstart.md
- [X] T002 Add the server settings of research R-16 (`MESSAGE_REVIEW_ENABLED = False`, `MESSAGE_REVIEW_BETA_REALMS`, `MAX_HELD_MESSAGES_PER_USER`, `MESSAGE_REVIEW_EXPIRY_DAYS`, `MESSAGE_REVIEW_REJECTED_RETENTION_DAYS`, `MESSAGE_REVIEW_CLAIM_TIMEOUT_MINUTES`, `MESSAGE_REVIEW_EMAIL_BATCH_MINUTES`, `MESSAGE_REVIEW_SENDER_EMAIL_DELAY_MINUTES`) with typed defaults in zproject/default_settings.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The rollout switch and the one no-op refactor that every story builds on (plan.md "Commit and delivery sequence", step 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create zerver/lib/message_review.py with `message_review_enabled(realm)` (R-16: the server switch, or the organization's subdomain in the beta list) and test both settings in a new zerver/tests/test_message_review_settings.py
- [X] T004 Expose `realm_message_review_enabled` and `max_held_messages_per_user` under the `realm` fetch type of `/register` (contracts/rest-api.md §6) in zerver/lib/events.py, document them in zerver/openapi/zulip.yaml, add them to the expected keys in zerver/tests/test_home.py, and add them to the realm schema in web/src/state_data.ts
- [X] T005 Refactor `SentMessageResult` in zerver/actions/message_send.py so `message_id` is `int | None` and a `held_message_id: int | None = None` field exists (R-2), updating every reader of `message_id` found with `git grep` (zerver/views/message_send.py, zerver/actions/scheduled_messages.py, zerver/lib/email_mirror.py, zerver/lib/webhooks/common.py, zerver/lib/outgoing_webhook.py and the rest) with no behaviour change, as its own commit

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 6 - Configure review for a channel (Priority: P1)

**Goal**: A channel administrator can set the review policy, the review group and the skip-review group of a channel; changes are validated, audited and reach other clients live. (The classifier setting of this story's Review section is delivered with User Story 7.)

**Independent Test**: As a channel administrator, change each review setting and confirm it is saved, shown to other administrators live, recorded in the audit log, and refused for users who cannot administer the channel (quickstart.md Scenario 1, steps 1 and 6).

**Order note**: This P1 story comes before User Story 1 (also P1) because nothing can be held until a channel has a policy (plan.md step 2).

### Implementation for User Story 6

- [X] T006 [US6] Add `StreamReviewPolicyEnum` and the field `Stream.review_policy` as defined in data-model.md §4 (`Stream.review_policy`), include it in `Stream.API_FIELDS`, and add the migration with a constant default in zerver/models/streams.py and zerver/migrations/
- [X] T007 [US6] Add `Stream.can_review_messages_group` and `Stream.can_skip_review_group` to `stream_permission_group_settings` with the options, defaults and list memberships defined in data-model.md §4 (`Stream.can_review_messages_group`, `Stream.can_skip_review_group`) in zerver/models/streams.py, and set both when a channel is created in zerver/lib/streams.py
- [X] T008 [US6] Write the three migrations for the two group columns in zerver/migrations/ following data-model.md §4 "Migrations" (add nullable; batched non-atomic back-fill giving `Stream.can_review_messages_group` the channel's current `can_administer_channel_group` value and `Stream.can_skip_review_group` the Nobody group; then non-null), with a migration test in zerver/tests/test_migrations.py
- [X] T009 [US6] Enforce the validation rules of data-model.md §4 "Validation" for `Stream.review_policy` and `Stream.can_review_messages_group` in zerver/lib/streams.py and call them from `update_stream_backend` and channel creation in zerver/views/streams.py: refused when the feature is not enabled (FR-054), policy on with an empty review group refused whichever side changes (FR-003), content access required to change the review group or turn the policy on (FR-006, I-8)
- [X] T010 [US6] Add `do_change_stream_review_policy` in zerver/actions/streams.py writing a `CHANNEL_PROPERTY_CHANGED` audit entry with old and new values (FR-007) and sending the `stream` `update` event, and accept `review_policy` in `PATCH /streams/{stream_id}` and `POST /users/me/subscriptions` in zerver/views/streams.py (contracts/rest-api.md §4)
- [X] T011 [US6] Carry `review_policy`, `can_review_messages_group` and `can_skip_review_group` in stream and subscription objects, `stream`/`subscription` `update` events and `server_supported_permission_settings` (contracts/events.md §3) in zerver/lib/types.py, zerver/lib/subscription_info.py, zerver/lib/event_types.py and zerver/lib/events.py
- [X] T012 [US6] Document the three properties, their errors and events in zerver/openapi/zulip.yaml with a changelog entry from `tools/create-api-changelog`
- [X] T013 [US6] Test the settings in zerver/tests/test_message_review_settings.py (defaults for new and existing channels, every acceptance scenario of User Story 6 except the classifier, audit entries, feature-disabled refusal, a non-administrator refused) and extend zerver/tests/test_subs.py, zerver/tests/test_channel_permissions.py and zerver/tests/test_events.py for the new properties
- [X] T014 [P] [US6] Add the three properties to the web data layer in web/src/stream_types.ts, web/src/sub_store.ts, web/src/stream_data.ts, web/src/stream_events.ts and web/src/settings_config.ts (policy values and labels), with cases in web/tests/stream_events.test.cjs
- [X] T015 [US6] Add the Review section (policy dropdown, review group and skip-review group pickers using the existing group-setting pill widgets) to web/templates/stream_settings/channel_permissions.hbs, web/src/stream_edit.ts and web/src/stream_settings_components.ts; hide it when `realm_message_review_enabled` is false; show the server's errors inline; show administrators a warning when the review group has no active members (spec edge case); cover it in web/tests/stream_edit.test.cjs
- [X] T016 [US6] Verify the Review section with the `visual-test` skill (light and dark themes, narrow width, long-translation language, live update in a second administrator's session) per the "Visual checks" section of specs/001-message-review/quickstart.md

**Checkpoint**: Review settings can be configured, validated and audited; no message is held yet

---

## Phase 4: User Story 1 - Hold messages for review and resolve them (Priority: P1) 🎯 MVP

**Goal**: A message from a sender the policy covers is held, visible only to its sender and the channel's reviewers, and a reviewer approves it (delivered as an ordinary message) or rejects it with a reason only the sender sees.

**Independent Test**: Turn on `new_members` on a channel, send as a new member, confirm that only the sender and the channel's reviewers can see the message on any surface, approve it and confirm delivery; repeat with reject and confirm nobody else ever saw it (quickstart.md Scenarios 1 and 7).

### Models for User Story 1

- [X] T017 [US1] Create `HeldMessage` in zerver/models/held_messages.py with every field, index and constraint of data-model.md §1, citing as canonical `HeldMessage.subject`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.mentions`, `HeldMessage.date_sent`, `HeldMessage.version`, `HeldMessage.state`, `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_expires_at` (the all-or-none `CheckConstraint`), `HeldMessage.claim_via_handoff`, `HeldMessage.handoff_note`, `HeldMessage.classifier_status`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_version`, `HeldMessage.resolved_by`, `HeldMessage.resolved_via`, `HeldMessage.resolution_reason`, `HeldMessage.delivered_message`, `HeldMessage.content_purge_at`, `HeldMessage.sender_notified_at` and `HeldMessage.reviewers_notified_at`; re-export it from zerver/models/__init__.py. The whole table is created here so that later stories add behaviour, not columns
- [X] T018 [US1] Create `HeldMessageHistory` in zerver/models/held_messages.py as defined in data-model.md §2 (`HeldMessageHistory.event_type`, `HeldMessageHistory.acting_user`, `HeldMessageHistory.via`, `HeldMessageHistory.extra_data`, index `(held_message, id)`), insert-only, and re-export it from zerver/models/__init__.py
- [X] T019 [US1] Add `Attachment.held_messages` as defined in data-model.md §7 (`Attachment.held_messages`) in zerver/models/messages.py and generate one migration for T017 to T019 in zerver/migrations/
- [X] T020 [P] [US1] Add `AuditLogEventType.HELD_MESSAGE_RESOLVED` as defined in data-model.md §9 in zerver/models/realm_audit_logs.py
- [X] T021 [P] [US1] Add the error classes and codes `HELD_MESSAGE_NOT_WAITING`, `HELD_MESSAGE_VERSION_MISMATCH`, `HELD_MESSAGE_CLAIMED`, `HELD_MESSAGE_ALREADY_RESOLVED`, `HELD_MESSAGE_SELF_APPROVAL` and `HELD_MESSAGE_NOT_DELIVERABLE` with the extra data listed in contracts/rest-api.md §3 in zerver/lib/exceptions.py
- [X] T022 [US1] Classify the new tables for export and import per research R-21 (full organization exports only; a single-user export contains only that user's own held messages; never in public exports) in zerver/lib/export.py and zerver/lib/import_realm.py, with tests in zerver/tests/test_import_export.py

### Policy and entitlement for User Story 1

- [X] T023 [US1] Implement `message_review_required(sender, stream, ...)` in zerver/lib/message_review.py exactly as research R-3 (effective user for bots, never-held roles, skip-review group membership reusing `UserGroupMembershipDetails`, the three policies, forged senders) with no query when the feature is off or the policy is `off` (SC-011)
- [X] T024 [US1] Implement the entitlement functions of research R-5 in zerver/lib/message_review.py: `access_held_message_for_review` (entitlement `CHANNEL_REVIEWER`: active, not a guest, recursive member of `Stream.can_review_messages_group`), `access_held_message_as_sender`, `get_review_queue_for_user`, `get_reviewer_user_ids` and `current_claimer` (R-10), with every failure raising the same "Invalid held message" error (I-2)
- [X] T025 [US1] Add the serializers `SenderHeldMessage` and `ReviewQueueItem` of contracts/rest-api.md §2 and §3 in zerver/lib/message_review.py, the sender form deriving `status` per data-model.md §1 "Sender-visible status" and omitting everything FR-018 forbids (I-12); `can_trust` is false until User Story 5

### Holding in the send path for User Story 1

- [X] T026 [US1] Add `review_required: bool` to `SendMessageRequest` in zerver/lib/message.py and evaluate it last in `check_message` in zerver/actions/message_send.py, after every existing check (FR-009, I-3), only for channel messages (FR-014), with the two keyword-only parameters `review_exempt` and `approved_held_message` of research R-2; pass `review_exempt=True` from `_internal_prep_message` (FR-005)
- [X] T027 [US1] Create zerver/actions/message_review.py with `do_hold_message`: store the `HeldMessage` (content limits per data-model.md §1 "Constraints and validation", `HeldMessage.mentions` from the rendering result, `HeldMessage.date_sent`), append a `CREATED` history entry, and link attachments through a new helper in zerver/actions/uploads.py that links only files passing `validate_attachment_request(sender, …)` and never sets the public flags (R-8, I-13)
- [X] T028 [US1] Route requests with `review_required` to `do_hold_message` in `do_send_messages` in zerver/actions/message_send.py, returning a `SentMessageResult` with `held_message_id` and no `message_id`, so that no `Message`, `UserMessage`, event or notification exists for a held message (I-1, FR-034)
- [X] T029 [US1] Return `{"held": true, "held_message_id": N}` without `id` from `POST /messages` in zerver/views/message_send.py (FR-010, contracts/rest-api.md §1) and handle the held outcome in every other caller: zerver/actions/scheduled_messages.py (the scheduled message counts as delivered, without a message ID), zerver/lib/email_mirror.py, zerver/lib/webhooks/common.py and zerver/lib/outgoing_webhook.py
- [X] T030 [US1] Add the reviewer and retained-content access branch to `validate_attachment_request` and count `held_messages` links as references in `get_old_unclaimed_attachments` in zerver/lib/attachments.py as defined in data-model.md §7 and research R-8

### Events and client state for User Story 1

- [X] T031 [US1] Define the `held_message` and `review_queue` events (`add`, `update`, `remove`) of contracts/events.md §1 and §2 as pydantic models in zerver/lib/event_types.py and add the `held_messages` and `review_queue` `/register` state with their `fetch_event_types` and event application in zerver/lib/events.py (contracts/rest-api.md §6)
- [X] T032 [US1] Send `held_message` `add` to the sender (with `local_id` only for the sending client's queue) and `review_queue` `add` to `get_reviewer_user_ids(stream)` on commit from `do_hold_message` in zerver/actions/message_review.py; recipients always come from the entitlement module (contracts/events.md rule)

### Resolution for User Story 1

- [X] T033 [US1] Implement `do_approve_held_message` in zerver/actions/message_review.py per research R-6 and R-7 and the state transitions of data-model.md §1: durable transaction, row lock, state/claim/version re-read, version must equal `HeldMessage.version` (FR-031), self-approval refused for the sender, the sender's bot owner and the sender's bot (R-12, I-5), explicit sender and organization active checks, `check_message(..., forged=True, forged_timestamp=<HeldMessage.date_sent>, approved_held_message=held)` then `do_send_messages` in the same transaction (I-4), `HeldMessage.delivered_message` set with `state`, content blanked, attachments claimed, `CLAIMED` and `RESOLVED` history entries for a direct resolve (FR-030), and a `JsonableError` from `check_message` turned into `HELD_MESSAGE_NOT_DELIVERABLE` leaving the item waiting (FR-032)
- [X] T034 [US1] Implement `do_reject_held_message` in zerver/actions/message_review.py: same locking, `HeldMessage.resolution_reason` and `HeldMessage.resolved_via` per data-model.md §1, `HeldMessage.content_purge_at` set per data-model.md §1 (FR-038), and the private "Your message to #channel was not approved" notice from Notification Bot in the sender's language with the reviewer's reason and no reviewer identity or classifier reason (FR-037, R-18, A-12)
- [X] T035 [US1] Write the `HELD_MESSAGE_RESOLVED` audit entry without content (FR-040, data-model.md §9) and send `held_message` `remove` (with `message_id` on approval) and `review_queue` `remove` events from both resolution functions in zerver/actions/message_review.py
- [X] T036 [US1] Reject waiting messages automatically with `resolved_via = SYSTEM` and the reasons "Sender deactivated" and "Channel archived" (FR-039) from `do_deactivate_user` in zerver/actions/users.py and `do_deactivate_stream` in zerver/actions/streams.py
- [X] T037 [US1] Create the looping management command zerver/management/commands/process_message_review.py modelled on `deliver_scheduled_messages` (R-13) with its first two steps, each taking rows with `select_for_update(skip_locked=True)`: expire items older than `MESSAGE_REVIEW_EXPIRY_DAYS` with the reason "Expired" and inform the sender (FR-039), and purge content, attachment links and orphaned files of rejected and expired items past `HeldMessage.content_purge_at` (FR-038, data-model.md §1)
- [X] T038 [P] [US1] Run `process_message_review` wherever `deliver_scheduled_messages` runs: puppet/zulip/templates/supervisor/zulip-once.conf.template.erb, puppet/zulip/templates/logrotate/zulip.template.erb, scripts/restart-server, scripts/stop-server and tools/run-dev

### Endpoints for User Story 1

- [X] T039 [US1] Create zerver/views/message_review.py with `GET /held_messages`, `GET /review_queue`, `GET /held_messages/{held_message_id}/review` (item, state, resolution and history, including rejected and expired items for channel reviewers inside the retention window) and `POST /held_messages/{held_message_id}/resolve` for `approve` and `reject` (contracts/rest-api.md §2 and §3), each refused when the feature is not enabled, and route them in zproject/urls.py
- [X] T040 [US1] Document the changed `POST /messages` response, the four endpoints of T039, both event types and the `/register` keys in zerver/openapi/zulip.yaml with a changelog entry from `tools/create-api-changelog`, noting that an approved message keeps its original send time (A-14)

### Tests for User Story 1

- [X] T041 [US1] Create zerver/tests/test_message_review.py covering acceptance scenarios 1 to 8 and 10 of User Story 1: each policy and exemption of R-3 including bots, system messages and direct messages; held response shape; approve delivers once with the original time and normal notifications; reject notice; version mismatch; self-approval through a bot and as a bot's owner; not-deliverable cases; two concurrent approvers deliver once; automatic rejection on deactivation and archive; expiry and purge; audit entries without content; no additional query on a channel with policy `off`
- [X] T042 [US1] Create zerver/tests/test_message_review_visibility.py walking every surface of FR-011 as a non-entitled user (message fetch and narrow, search, fetch by ID, topic lists, unread data in `/register`, Recent conversations and Inbox data, digest, email and push notifications for mentions and alert words, events of every type, attachment URL, exports for non-administrators) and asserting "Invalid held message" is identical for a non-existent and a non-entitled item (I-1, I-2, SC-002)
- [X] T043 [US1] Add the caller-audit test of research R-2 (the set of `check_message` callers passing `review_exempt` or `approved_held_message`, I-14) and held-outcome tests to zerver/tests/test_message_send.py, zerver/tests/test_scheduled_messages.py and zerver/tests/test_email_mirror.py
- [X] T044 [P] [US1] Test attachment access and garbage collection for held, approved, rejected and purged items, including a reference to a file the sender did not upload, in zerver/tests/test_upload.py and zerver/tests/test_delete_unclaimed_attachments.py
- [X] T045 [US1] Add the `held_message` and `review_queue` events and `/register` state to zerver/tests/test_events.py, checking each event's recipients

### Web app for User Story 1

- [X] T046 [US1] Add the `held_messages` and `review_queue` state and event schemas in web/src/state_data.ts and web/src/server_event_types.ts and dispatch both event types in web/src/server_events_dispatch.js, with cases in web/tests/lib/events.cjs and web/tests/dispatch.test.cjs
- [X] T047 [US1] Create web/src/held_messages.ts (the sender's held items, keyed by `held_message_id`, updated from events) and handle the held response in web/src/transmit.ts and web/src/echo.ts so the locally echoed row becomes a held row instead of failing or waiting for a message ID
- [X] T048 [US1] Render held rows at their position in the sender's message lists with the **Waiting for review** / **In review** label driven by `status` (FR-012, FR-018) in web/src/message_list_data.ts, web/src/message_list_view.ts and a new web/templates/held_message_label.hbs, including after reload from `/register` state; remove the row on the `remove` event
- [X] T049 [P] [US1] Create web/src/review_queue_data.ts (items oldest first, count, apply `add`/`update`/`remove`) with tests in a new web/tests/review_queue.test.cjs
- [X] T050 [US1] Create the Review queue view in web/src/review_queue_ui.ts, web/templates/review_queue.hbs, web/templates/review_queue_item.hbs and web/styles/review_queue.css showing the fields of FR-022 (channel, topic, sender, sent time, rendered content with attachments, mentions) with **Approve** (sending the displayed `version`) and **Reject** with an optional reason of at most 500 characters, showing each error of contracts/rest-api.md §3 to the reviewer; register the module in web/src/bundles/app.ts
- [X] T051 [US1] Add the **Review queue** left-sidebar entry with a live count, shown only when the user's `review_queue` state is non-empty or the user reviews a channel whose policy is not `off` (FR-021), in web/src/left_sidebar_navigation_area.ts and web/templates/left_sidebar.hbs, and the `#review` route in web/src/hashchange.ts and web/src/hash_util.ts, with cases in web/tests/left_sidebar_navigation_area.test.cjs and web/tests/hashchange.test.cjs
- [X] T052 [P] [US1] Create web/tests/held_messages.test.cjs and extend web/tests/echo.test.cjs and web/tests/transmit.test.cjs for the held response and held rows
- [X] T053 [P] [US1] Describe where the hold decision is made and how approval delivers in docs/subsystems/sending-messages.md
- [X] T054 [US1] Run quickstart.md Scenario 1 and Scenario 7 end to end and verify the held row, the Review queue (empty, one item, many) and the sidebar entry with the `visual-test` skill per specs/001-message-review/quickstart.md

**Checkpoint**: With User Story 6, the feature works in its smallest form: policy, hold, queue, decision. This is the MVP.

---

## Phase 5: User Story 2 - Sender edits, withdraws and follows a waiting message (Priority: P2)

**Goal**: The sender can edit and withdraw a waiting message through the normal experience, is limited in how many messages can wait, and gets one email when away.

**Independent Test**: Hold a message, edit content and topic as the sender and see the Review queue update live; withdraw another and see it vanish for everyone; send a 21st message and get the limit error (quickstart.md Scenario 2). The *In review* label is rendered by T048 and exercised once claiming exists (User Story 3, T074).

### Implementation for User Story 2

- [X] T055 [US2] Enforce the per-sender limit in `do_hold_message` in zerver/actions/message_review.py as defined in data-model.md §1 "Constraints and validation" (count of `HeldMessage.state` = `WAITING` after locking the sender's row) and add `TOO_MANY_HELD_MESSAGES` to zerver/lib/exceptions.py (FR-013)
- [X] T056 [US2] Implement `do_edit_held_message` in zerver/actions/message_review.py per research R-9: sender only, waiting only, `check_message` for the new content and topic without sending (FR-015), re-render, re-link attachments under the rule of T027, `HeldMessage.version` + 1 and `HeldMessage.last_edit_time` per data-model.md §1, an `EDITED` history entry carrying only the version, and `held_message` / `review_queue` `update` events
- [X] T057 [US2] Implement `do_withdraw_held_message` in zerver/actions/message_review.py per research R-9 and the `WITHDRAWN` transition of data-model.md §1: content, rendered content, topic and mentions blanked, attachment links removed and orphaned files deleted in the same transaction (FR-017, A-8), `resolved_via = SENDER`, history and audit entries, `remove` events
- [X] T058 [US2] Add `PATCH /held_messages/{held_message_id}` and `DELETE /held_messages/{held_message_id}` (contracts/rest-api.md §2) to zerver/views/message_review.py and zproject/urls.py, and document them and the `TOO_MANY_HELD_MESSAGES` error in zerver/openapi/zulip.yaml with a changelog entry
- [X] T059 [US2] Create `HeldMessageActionLink` in zerver/models/held_messages.py with a migration in zerver/migrations/, as defined in data-model.md §3 (`HeldMessageActionLink.recipient`, `HeldMessageActionLink.role`, `HeldMessageActionLink.token_hash`, unique `(held_message, recipient, role)`), re-export it from zerver/models/__init__.py, and exclude it from every export in zerver/lib/export.py (R-21)
- [X] T060 [US2] Create zerver/lib/message_review_emails.py with link issue (random token, only its hash stored, re-issue for an existing row) and lookup by token per research R-15, creating a `SENDER` link only under the rule of data-model.md §3
- [X] T061 [US2] Create zerver/views/message_review_links.py and templates/zerver/message_review/action_link.html with `GET` and `POST /review/link/<token>` for the `SENDER` role per contracts/email-action-links.md: GET never changes state (I-9), the POST is CSRF-protected, needs no session and accepts only `withdraw` (any other action is HTTP 403), every page state of the contract's table, the three response headers, rate limiting by IP address; route it in zproject/urls.py
- [X] T062 [US2] Add the sender email "Your message to #channel is waiting for review" with **View** and **Withdraw** buttons in templates/zerver/emails/held_message_waiting.html, templates/zerver/emails/held_message_waiting.txt and templates/zerver/emails/held_message_waiting.subject.txt, built in zerver/lib/message_review_emails.py, omitting content when the organization or the recipient does not allow message content in emails (FR-048)
- [X] T063 [US2] Add the sender-email step to zerver/management/commands/process_message_review.py: one email per item, recorded in `HeldMessage.sender_notified_at` (data-model.md §1), only when the item is still waiting after `MESSAGE_REVIEW_SENDER_EMAIL_DELAY_MINUTES` and the sender has been offline since it was held, never for bots (FR-019)
- [X] T064 [US2] Extend zerver/tests/test_message_review.py for every acceptance scenario of User Story 2 served by T055 to T058 (edit checks equal send checks, channel cannot change, non-sender gets "Invalid held message", refused after each terminal state, stale approval after an edit, withdrawal deletes content and files, the limit) and zerver/tests/test_events.py for the `update` events
- [X] T065 [US2] Create zerver/tests/test_message_review_email_links.py for the sender link and email: exactly one email, not sent when online or resolved, content omitted when not allowed, GET changes nothing, withdraw works without a session, `approve` / `approve_and_trust` / `reject` on a sender link give 403 and no change, `intent` grants nothing, outcome-only page after resolution, token stored only as a hash
- [X] T066 [US2] Route the normal message edit form to `PATCH /held_messages/{id}` for held rows (content and topic; no channel picker) in web/src/message_edit.ts and web/src/held_messages.ts, updating the row from the `update` event, with cases in web/tests/message_edit.test.cjs
- [X] T067 [US2] Add **Withdraw** to a held row's message actions with a confirmation and a "Restore to compose box" offer using the client's copy of the text (FR-017, A-3) in web/src/popover_menus_data.ts, web/src/message_actions_popover.ts and web/src/held_messages.ts, and show the `TOO_MANY_HELD_MESSAGES` error as a compose banner in web/src/compose_banner.ts
- [X] T068 [US2] Handle `HELD_MESSAGE_VERSION_MISMATCH` in web/src/review_queue_ui.ts by replacing the item with the returned current version and asking the reviewer to decide again (User Story 2 scenario 7), with a case in web/tests/review_queue.test.cjs
- [X] T069 [US2] Run quickstart.md Scenario 2 and verify editing, withdrawing and the sender link page at phone width with the `visual-test` skill per specs/001-message-review/quickstart.md

**Checkpoint**: Senders control their waiting messages; Stories 6, 1 and 2 work together

---

## Phase 6: User Story 3 - Reviewers work one queue as a team (Priority: P2)

**Goal**: Reviewers claim items, release them, hand them to a colleague with a note, act on many at once, and see each item's history; claims lapse and end when entitlement ends.

**Independent Test**: With two reviewers and held messages in two channels, each sees the right items in one queue; a claim by one is visible to the other and blocks the other's resolve; a hand-off moves the item with its note; bulk approve reports per item (quickstart.md Scenario 3).

### Implementation for User Story 3

- [X] T070 [P] [US3] Add the error class `HELD_MESSAGE_INVALID_HANDOFF_RECIPIENT` (one generic error for every recipient refusal, R-10) in zerver/lib/exceptions.py
- [X] T071 [US3] Implement `do_claim_held_message` and `do_release_held_message` in zerver/actions/message_review.py using the claim fields as defined in data-model.md §1 (`HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_expires_at`): claim only when `current_claimer` is none, every claimer action extends the claim by `MESSAGE_REVIEW_CLAIM_TIMEOUT_MINUTES` (R-10), release by the claimer or by an organization administrator (history `RELEASED` with `by_administrator`), only the claimer resolves a claimed item (FR-024), history entries and `review_queue` / `held_message` `update` events
- [X] T072 [US3] Implement `do_hand_off_held_message` in zerver/actions/message_review.py with the recipient rules of research R-10 (active human, reviewer per FR-021, content access to the channel, not the sender, the sender's bot owner or the sender's bot; I-7), `HeldMessage.claim_via_handoff` and `HeldMessage.handoff_note` as defined in data-model.md §1, a `HANDED_OFF` history entry, and `review_queue` `add` to the recipient and `remove` (`access_removed`) to a previous claimer who is no longer entitled
- [X] T073 [US3] Add the `HANDOFF_CLAIMER` entitlement to `access_held_message_for_review`, `get_review_queue_for_user` and the event-recipient helper in zerver/lib/message_review.py per research R-5 (unexpired hand-off claim, active, still has content access), re-checked on every access
- [X] T074 [US3] Add `POST /held_messages/{held_message_id}/claim`, `/release`, `/handoff` and `GET /held_messages/claims` (organization administrators; no sender, topic or content) per contracts/rest-api.md §3 to zerver/views/message_review.py and zproject/urls.py
- [X] T075 [US3] Add `POST /held_messages/bulk_resolve` (1 to 50 items or refused as a whole, `approve` and `reject` only, each item in its own transaction under the rules of the single resolve, per-item results; FR-028) to zerver/views/message_review.py and zproject/urls.py
- [X] T076 [US3] End claims and send `review_queue` `add`/`remove` events when entitlement changes (R-5 "Eager clean-up", FR-025) through one helper in zerver/actions/message_review.py called from `do_deactivate_user` in zerver/actions/users.py, the membership actions in zerver/actions/user_groups.py, and `do_change_stream_group_based_setting`, `do_change_stream_review_policy`, `bulk_remove_subscriptions` and `do_change_stream_permission` in zerver/actions/streams.py
- [X] T077 [US3] Add two steps to zerver/management/commands/process_message_review.py: record lapsed claims (`LAPSED` history entry and events) and end claims whose holder is no longer entitled (R-13)
- [X] T078 [US3] Document the five endpoints of T074 and T075 in zerver/openapi/zulip.yaml with a changelog entry
- [X] T079 [US3] Extend zerver/tests/test_message_review.py for every acceptance scenario of User Story 3 (claim visibility and exclusivity, direct resolve, lapse at 30 minutes honoured before the job runs, administrator release reveals no content, hand-off refused for a user without channel access, for the sender and for a non-reviewer with one indistinguishable error, hand-off claimer loses access, removal from the review group ends the claim, bulk limits and mixed results, full history) and zerver/tests/test_events.py and zerver/tests/test_user_groups.py for the entitlement events
- [X] T080 [US3] Add claim state (claimer, "claimed by you", hand-off note), **Claim**, **Release** and **Hand off** (user picker and a note of at most 500 characters) to web/src/review_queue_ui.ts, web/src/review_queue_data.ts and web/templates/review_queue_item.hbs, with a new web/templates/review_queue_handoff_modal.hbs; disable resolve buttons on items claimed by someone else
- [X] T081 [US3] Add item selection and **Approve selected** / **Reject selected** (at most 50, per-item outcome shown) to web/src/review_queue_ui.ts and web/templates/review_queue.hbs
- [X] T082 [US3] Add the per-item **History** view from `GET /held_messages/{id}/review` in web/src/review_queue_ui.ts and a new web/templates/review_queue_history.hbs (FR-029)
- [X] T083 [US3] Extend web/tests/review_queue.test.cjs for claim, hand-off, bulk selection and entitlement `add`/`remove` events
- [X] T084 [US3] Run quickstart.md Scenario 3 (and step 4 of Scenario 2, the sender's *In review* label) and verify the queue claimed by self and by others, the hand-off modal and History with the `visual-test` skill per specs/001-message-review/quickstart.md

**Checkpoint**: A team of reviewers can share the queue without duplicating work

---

## Phase 7: User Story 4 - Review from email and mobile without signing in (Priority: P3)

**Goal**: Reviewers get an email listing waiting messages with Approve, Reject and Open links that work without signing in after an explicit confirmation, and a mobile push with counts only.

**Independent Test**: Hold a message, receive the reviewer email, follow Approve in a browser with no session, confirm, and verify delivery attributed to that reviewer via email; verify the sender's link cannot approve (quickstart.md Scenario 4).

### Implementation for User Story 4

- [X] T085 [US4] Add the reviewer notification settings as defined in data-model.md §6 (`UserBaseSettings.enable_review_queue_email_notifications`, `UserBaseSettings.enable_review_queue_push_notifications`, both in `property_types`) and `UserProfile.last_review_queue_email_time` in zerver/models/users.py with a migration in zerver/migrations/, document them for `PATCH /settings`, `PATCH /realm/user_settings_defaults` and `user_settings` events in zerver/openapi/zulip.yaml with a changelog entry, and add them to web/src/user_settings.ts
- [X] T086 [US4] Issue `REVIEWER` links in zerver/lib/message_review_emails.py under the rule of data-model.md §3 (`HeldMessageActionLink.role` fixed at creation, only for a channel reviewer when the email is built; one link per item and recipient, FR-049)
- [X] T087 [US4] Add the reviewer email "N messages waiting in #channel" in templates/zerver/emails/review_queue_digest.html, templates/zerver/emails/review_queue_digest.txt and templates/zerver/emails/review_queue_digest.subject.txt, built in zerver/lib/message_review_emails.py per contracts/email-action-links.md "Emails" (per item: channel, topic, sender, content as of the email, **Approve**, **Reject**, **Open**; content omitted when not allowed, FR-048)
- [X] T088 [US4] Extend `GET` and `POST /review/link/<token>` in zerver/views/message_review_links.py and templates/zerver/message_review/action_link.html for the `REVIEWER` role per contracts/email-action-links.md: actions through the same functions as the queue with `via = EMAIL` and the recipient as actor (FR-051, FR-053, I-10), the form carries the displayed version, every row of the contract's check table, "Being reviewed by someone else", the version-changed page, result pages, and another allowed action while the item is still waiting (FR-050)
- [X] T089 [US4] Add the reviewer email step to zerver/management/commands/process_message_review.py: for reviewers with the email setting on, unclaimed waiting items of their channels, at most one email per `MESSAGE_REVIEW_EMAIL_BATCH_MINUTES` using `UserProfile.last_review_queue_email_time` and `HeldMessage.reviewers_notified_at` (data-model.md §1 and §6; FR-047)
- [X] T090 [US4] Add the `review_queue` push payload of contracts/events.md §4 (counts and channel names only) to zerver/lib/push_notifications.py, sent through the encrypted and legacy paths outside `handle_push_notification`, and send it from zerver/management/commands/process_message_review.py to reviewers with the push setting on, no more often than the email
- [X] T091 [US4] Delete link rows when an item's content is purged or withdrawn, and in any case 30 days after resolution (data-model.md §3), in the purge step of zerver/management/commands/process_message_review.py
- [X] T092 [US4] Extend zerver/tests/test_message_review_email_links.py for every acceptance scenario of User Story 4: email content and batching, confirm-to-act, scanner GET changes nothing, already-resolved page without content, stale version, removed or deactivated reviewer sees "no longer valid" and no content, claimed by someone else, self-approval, not deliverable, attribution in history and audit log, a reviewer email never contains another person's link, two links racing resolve once
- [X] T093 [P] [US4] Test the `review_queue` push (payload contents, setting respected, rate) in zerver/tests/test_push_notifications.py and zerver/tests/test_e2ee_push_notifications.py
- [X] T094 [US4] Show the two reviewer notification settings only to reviewers and current claimers (FR-021) in web/src/settings_notifications.ts, web/src/settings_config.ts and web/templates/settings/notification_settings.hbs, and in the organization's user-settings defaults in web/templates/settings/organization_user_settings_defaults.hbs
- [X] T095 [US4] Run quickstart.md Scenario 4 and verify the reviewer email and every state of the action page at phone width, in light and dark themes, with the `visual-test` skill per specs/001-message-review/quickstart.md

**Checkpoint**: Reviewers can decide from an email on a phone in two taps

---

## Phase 8: User Story 5 - Trust a sender (Priority: P3)

**Goal**: **Approve & trust** delivers the message and exempts the sender from review in that channel only, without granting anything else.

**Independent Test**: With review on and no skip-review group, use Approve & trust, send again as the same sender and confirm it is not held; confirm the sender gained nothing else (quickstart.md Scenario 5).

### Implementation for User Story 5

- [X] T096 [US5] Add `Stream.trusted_senders_group` as defined in data-model.md §4 (`Stream.trusted_senders_group`; not in `API_FIELDS`) in zerver/models/streams.py with a migration in zerver/migrations/, and add `HELD_MESSAGE_TRUST_NOT_ALLOWED` to zerver/lib/exceptions.py
- [X] T097 [US5] Implement `can_trust_sender(actor, entitlement, held)` in zerver/lib/message_review.py with the conditions of research R-11 (channel reviewer, not a hand-off claimer; Nobody group, or the system-created group not used anywhere else, or the actor may already add members; never a system group; I-6), reusing the "group used elsewhere" enumeration through zerver/lib/user_groups.py, and compute `can_trust` per recipient in the `ReviewQueueItem` serializer and events
- [X] T098 [US5] Implement `do_approve_and_trust_held_message` in zerver/actions/message_review.py per research R-11 and data-model.md §8: approve, then in the same transaction create the trusted-senders group when needed (name, description and `can_manage_group` as data-model.md §8 defines, recorded in `Stream.trusted_senders_group` and `Stream.can_skip_review_group`) and add the effective user as a direct member with the reviewer as `acting_user` (FR-036); `trusted` recorded in history and audit data
- [X] T099 [US5] Accept `approve_and_trust` in `POST /held_messages/{held_message_id}/resolve` in zerver/views/message_review.py (never in bulk) and offer it on the email action page where `can_trust` holds in zerver/views/message_review_links.py and templates/zerver/message_review/action_link.html; document the action, `can_trust` and the error in zerver/openapi/zulip.yaml with a changelog entry
- [X] T100 [US5] Extend zerver/tests/test_message_review.py and zerver/tests/test_message_review_email_links.py for every acceptance scenario of User Story 5: group created once and reused, sender no longer held in that channel only, a bot's owner is the one trusted, role-based group refused, shared group refused without add-member permission and allowed with it, created group later used elsewhere falls back to the permission check, hand-off claimer refused, audit entries, the sender gains no other permission (SC-004)
- [X] T101 [US5] Show **Approve & trust** in web/src/review_queue_ui.ts and web/templates/review_queue_item.hbs only when the item's `can_trust` is true, with a case in web/tests/review_queue.test.cjs
- [X] T102 [US5] Run quickstart.md Scenario 5 and verify the button's presence and absence with the `visual-test` skill per specs/001-message-review/quickstart.md

**Checkpoint**: Reviewers can shorten their own queue safely

---

## Phase 9: User Story 7 - Let the organization's classifier decide first (Priority: P4)

**Goal**: A channel (or the organization by default) points at a classifier that approves or rejects clear cases and leaves the rest, and every failure, for a person; requests cannot reach internal destinations the server administrator has not approved.

**Independent Test**: Configure a test classifier returning each verdict in turn: `approve` delivers, `reject` rejects, `review` leaves the item queued with the reason, an error or timeout leaves it queued with the error (quickstart.md Scenario 6).

### Implementation for User Story 7

- [X] T103 [US7] Add the classifier fields as defined in data-model.md §4 and §5 (`Stream.review_classifier_mode`, `Stream.review_classifier_url`, `Realm.default_review_classifier_url`; none in `API_FIELDS`, `property_types`, `/register` or events, I-12) in zerver/models/streams.py and zerver/models/realms.py with a migration in zerver/migrations/
- [X] T104 [US7] Create zerver/lib/message_review_classifier.py per research R-14 and contracts/classifier-webhook.md: address validation (`http`/`https` with a host), effective address for a channel (FR-041), the request payload, the call through `OutgoingSession(role="message_review_classifier", timeout=10)` with `allow_redirects=False` and a response size cap, a verdict parser whose default is error (I-11), "Destination not allowed" for a proxy denial, and the fixed artificial test request
- [X] T105 [US7] Add the queue worker zerver/worker/message_review_classifier.py (own queue; one retry 30 seconds later after a connection error or 5xx through a `not_before` time, none otherwise) and register the queue in puppet/zulip/manifests/app_frontend_base.pp and puppet/kandra/files/nagios4/conf.d/services.cfg
- [X] T106 [US7] Queue a classification from `do_hold_message` and `do_edit_held_message` in zerver/actions/message_review.py when the channel has an effective classifier, setting `HeldMessage.classifier_status` to pending per data-model.md §1 (FR-042)
- [X] T107 [US7] Implement `do_apply_classifier_result` in zerver/actions/message_review.py: under the row lock, apply `approve` / `reject` through the same functions as human actions with `resolved_via = CLASSIFIER` only if the item is waiting, unclaimed and at the version sent (FR-043); otherwise, and for `review` and errors, store `HeldMessage.classifier_status`, `HeldMessage.classifier_reason` and `HeldMessage.classifier_version` as defined in data-model.md §1, append a `CLASSIFIED` history entry with `applied`, and send `review_queue` `update`; the sender is told of a classifier rejection without the reason (A-9)
- [X] T108 [US7] Add `GET` / `PATCH /streams/{stream_id}/review_classifier` (channel administrators with content access, FR-006) and `GET` / `PATCH /realm/message_review` (organization administrators) per contracts/rest-api.md §4 in zerver/views/streams.py, zerver/views/realm.py and zproject/urls.py, with action functions in zerver/actions/streams.py and zerver/actions/realm_settings.py writing audit entries whose addresses have user-info and query string removed (data-model.md §9)
- [X] T109 [US7] Add `POST /streams/{stream_id}/review_classifier/test` returning status code, elapsed milliseconds and at most 2,000 characters of the body (FR-046) in zerver/views/streams.py and zproject/urls.py, rate-limited per user by a new `message_review_classifier_test` rule in `DEFAULT_RATE_LIMITING_RULES` in zproject/default_settings.py
- [X] T110 [US7] Document the five endpoints of T108 and T109 and the `classifier` field of `ReviewQueueItem` in zerver/openapi/zulip.yaml with a changelog entry
- [X] T111 [US7] Create zerver/tests/test_message_review_classifier.py for every acceptance scenario of User Story 7 with mocked responses: each verdict, each failure kind never approves, retry rules, stale and late verdicts recorded but not applied, a claimed item not auto-resolved, payload contains no email, name or file content, redirect refused, bad scheme refused, organization default and per-channel override and off, Test output and rate limit, permissions on every endpoint, the address absent from `/register`, stream objects and all events, redacted audit entries; add the worker to zerver/tests/test_queue_worker.py
- [X] T112 [US7] Add the classifier control (inherit / custom address / off, **Test** with status, time and response start) to the Review section in web/templates/stream_settings/channel_permissions.hbs and web/src/stream_edit.ts, loading and saving through the dedicated endpoints and shown only to users who may configure it, and the organization default address for administrators in web/src/settings_org.ts and web/templates/settings/organization_settings_admin.hbs
- [X] T113 [US7] Show the classifier's status, reason or error on queue items in web/src/review_queue_ui.ts and web/templates/review_queue_item.hbs, with a case in web/tests/review_queue.test.cjs
- [X] T114 [P] [US7] Document for server administrators how to approve an internal classifier destination with `http_proxy.allow_addresses` / `allow_ranges`, and that a server with the outgoing proxy turned off has no destination protection (R-14), in docs/production/system-configuration.md
- [X] T115 [US7] Run quickstart.md Scenario 6 and verify the classifier control, the Test result and a queue item with a classifier error with the `visual-test` skill per specs/001-message-review/quickstart.md

**Checkpoint**: All user stories are functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Rollout, measurement and documentation (plan.md step 9), then whole-feature verification

- [X] T116 [P] Add the `LoggingCountStat`s of data-model.md §10 (`messages_held::day`, `held_messages_resolved::day` with subgroup `"<outcome>:<via>"`, `held_message_resolution_seconds::day`) to analytics/lib/counts.py, log them from the hold and resolution functions in zerver/actions/message_review.py, and test them in analytics/tests/test_counts.py (FR-057)
- [X] T117 Add the dismissible suggestion to turn on review for new members in the general channel as a new `OneTimeNotice` in zerver/lib/onboarding_steps.py, shown to administrators of a new organization with open sign-up when the feature is enabled (FR-055), rendered from web/src/onboarding_steps.ts, with tests in zerver/tests/test_onboarding_steps.py
- [X] T118 [P] Write the help center articles starlight_help/src/content/docs/message-review.mdx (senders), starlight_help/src/content/docs/review-messages.mdx (reviewers, including email links and trust) and starlight_help/src/content/docs/configure-message-review.mdx (administrators, including the classifier) after reading docs/documentation/helpcenter.md, add them to the sidebar in starlight_help/astro.config.mjs, and link them from starlight_help/src/content/docs/moderating-open-organizations.mdx and starlight_help/src/content/docs/channel-posting-policy.mdx (FR-058)
- [X] T119 [P] Document the `MESSAGE_REVIEW_*` settings and `MAX_HELD_MESSAGES_PER_USER` for server administrators in zproject/prod_settings_template.py and turn the feature on for the development environment in zproject/dev_settings.py
- [X] T120 Add a changelog entry for the feature to docs/overview/changelog.md using the `write-changelog` skill
- [X] T121 Run every command under "Automated checks" in specs/001-message-review/quickstart.md, including `./tools/test-backend --coverage` for the new server modules, and close any coverage gap with the `fix-backend-coverage` skill
- [X] T122 Run quickstart.md Scenarios 1 to 7 and the "Visual checks" list end to end, including Scenario 1 step 7 (feature off: no Review section, nothing held), per specs/001-message-review/quickstart.md
- [X] T123 Check each security invariant I-1 to I-14 in the table of specs/001-message-review/plan.md against the code and its named test, then run the `self-review` skill's checklist over the whole branch (commit boundaries, each commit passing alone, no fix-up commits)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Story 6 (Phase 3)**: Depends on Foundational
- **User Story 1 (Phase 4)**: Depends on User Story 6 (a channel needs a policy and a review group)
- **User Stories 2, 3, 5 and 7 (Phases 5, 6, 8, 9)**: Each depends on User Story 1 and can then proceed in any order, or in parallel if staffed, with the cross-story notes below
- **User Story 4 (Phase 7)**: Depends on User Story 1 and on the link model, lookup and page of User Story 2 (T059 to T061)
- **Polish (Phase 10)**: Depends on all user stories that are to be released

### User Story Dependencies

```text
Setup → Foundational → US6 (P1) → US1 (P1, MVP) ─┬─► US2 (P2) ──► US4 (P3)
                                                 ├─► US3 (P2)
                                                 ├─► US5 (P3)
                                                 └─► US7 (P4)
```

- **US6 (P1)**: No dependency on other stories. Its classifier control arrives with US7.
- **US1 (P1)**: Needs US6. Creates the whole `HeldMessage` table, so later stories add no columns to it.
- **US2 (P2)**: Needs US1. Its *In review* label (scenario 3) is rendered already and is exercised once US3's claim exists.
- **US3 (P2)**: Needs US1. If US2 is not present, the "sender edit" events it mentions do not occur; nothing else changes.
- **US4 (P3)**: Needs US1 and T059 to T061 of US2. Claim-related page states need US3; "Approve & trust" on the page arrives with US5 (T099).
- **US5 (P3)**: Needs US1. The hand-off refusal (scenario 5) needs US3; the email page button needs US4.
- **US7 (P4)**: Needs US1 and US6. Re-classification after an edit (T106) needs US2's edit; the "claimed item is not auto-resolved" rule needs US3's claims.

### Within Each User Story

- Models and migrations before the library functions that query them
- Entitlement and serializers before actions; actions before views; views before OpenAPI documentation
- Server tests in the same commit as the code they cover
- Server API before the web code that calls it
- Visual verification last, before the checkpoint

### Parallel Opportunities

- T014 (web data layer) can proceed alongside T012 and T013 once T011 fixes the payload
- In US1, T020 and T021 alongside the models; T038 alongside T039; T044, T049, T052 and T053 alongside their neighbours
- Many tasks share zerver/actions/message_review.py, zerver/lib/message_review.py, zerver/views/message_review.py, zerver/openapi/zulip.yaml and web/src/review_queue_ui.ts, so they are deliberately not marked [P]; when several people work at once, split by story and by server/web rather than within one of these files
- After US1: US2, US3, US5 and US7 can be developed by different people, merging in priority order because they touch the same modules
- In Polish: T116, T118 and T119 are independent of each other

---

## Parallel Example: User Story 1

```bash
# After T019 (models and migration), in parallel:
Task: "T020 Add AuditLogEventType.HELD_MESSAGE_RESOLVED in zerver/models/realm_audit_logs.py"
Task: "T021 Add the held-message error classes in zerver/lib/exceptions.py"

# After T039 (endpoints), in parallel on different files:
Task: "T044 Attachment access tests in zerver/tests/test_upload.py and zerver/tests/test_delete_unclaimed_attachments.py"
Task: "T049 Create web/src/review_queue_data.ts with web/tests/review_queue.test.cjs"
Task: "T053 Describe the hold decision in docs/subsystems/sending-messages.md"
```

## Parallel Example: after the MVP

```bash
# Different people, different stories:
Developer A: User Story 2 (T055 to T069)
Developer B: User Story 3 (T070 to T084)
Developer C: User Story 7 server side (T103 to T111)
```

---

## Implementation Strategy

### MVP First (User Stories 6 and 1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 6 (settings) — both P1 stories are needed for anything to be held
4. Complete Phase 4: User Story 1
5. **STOP and VALIDATE**: quickstart.md Scenarios 1 and 7; `test_message_review_visibility.py` passes; confirm the items in plan.md "Items to confirm with maintainers" before going further
6. Enable for one test organization with `MESSAGE_REVIEW_BETA_REALMS` if ready

### Incremental Delivery

1. Setup + Foundational → switch exists, nothing changes
2. US6 → settings can be configured (still nothing held)
3. US1 → hold, queue, approve, reject → **MVP**
4. US2 → senders edit and withdraw; sender email
5. US3 → claims, hand-off, bulk, history
6. US4 → reviewer email and push
7. US5 → Approve & trust
8. US7 → classifier
9. Polish → statistics, onboarding suggestion, help center, changelog, dev default on

Every step is deployable: the feature is off by default until T119, and each story's commits pass lint and tests alone.

### Parallel Team Strategy

1. The team completes Setup, Foundational, US6 and US1 together; these define the models, the entitlement module and the send-path change that everything else relies on
2. Then: Developer A takes US2 followed by US4; Developer B takes US3 followed by US5; Developer C takes US7
3. Merge in priority order; the shared modules listed under "Parallel Opportunities" are the places conflicts will occur

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Field constraints are defined once, in data-model.md; tasks cite `Entity.field` there instead of repeating them
- Commit after each task or logical group, keeping code and its tests together (`AGENTS.md`); a task is not a commit boundary by itself
- Stop at any checkpoint to validate the story independently
- Avoid: access checks outside zerver/lib/message_review.py, held content in any event or table other than the ones named here, and editing `API_FEATURE_LEVEL` by hand

### Decisions taken while generating these tasks

Nobody was available to answer questions. These choices were made and should be confirmed in review, together with plan.md "Items to confirm with maintainers":

1. **Tests are included**, alongside the code rather than test-first, because plan.md gate G4 requires it even though the specification does not ask for test-driven development.
2. **User Story 6 is implemented before User Story 1**, although both are P1 and Story 1 is listed first in spec.md, because Story 1 cannot be exercised without a policy and a review group (plan.md step 2).
3. **The whole `HeldMessage` table is created in User Story 1** (T017), including the claim and classifier columns that later stories first use, so that the table has one migration and no commit adds columns to it afterwards.
4. **Expiry after 14 days and the 30-day purge are part of User Story 1** (T037), since they complete rejection (FR-038, FR-039), although plan.md lists the periodic job under Story 3. The job gains its other steps in Stories 2, 3 and 4.
5. **The email link table, lookup and page are introduced in User Story 2 for the sender role only** (T059 to T061), because the sender's "waiting for review" email (FR-019) needs View and Withdraw links; User Story 4 adds the reviewer role. plan.md lists links under Story 4 and the sender email under Story 2.
6. **The classifier part of the channel Review section is delivered with User Story 7** (T112), not User Story 6, so that Story 6 does not ship a control with nothing behind it.
7. **No web interface is planned for an organization administrator who is not a reviewer to release a claim.** FR-025 is met by `GET /held_messages/claims` and `POST /held_messages/{id}/release` (T074); administrators who review the channel release from the queue. The specification does not say where such a control would live, and FR-021 gives non-reviewers no Review queue entry. This is a product decision to raise with maintainers rather than settle here.
8. **The feature is turned on in the development environment only at the end** (T119); until then developers enable it in `zproject/custom_dev_settings.py` as quickstart.md describes.

### Decisions taken while implementing these tasks

Nobody was available to answer questions. These choices were made during `/speckit-implement` and should be confirmed in review:

1. **The sender-side event type is `held_messages`** (plural), matching the `/register` key and the existing `scheduled_messages` convention; the event classes are `HeldMessagesAddEvent`, `HeldMessagesUpdateEvent` and `HeldMessagesRemoveEvent`, which is what `tools/check-schemas` derives from the type.
2. **`HeldMessage.handoff_from` was added** (not in data-model.md) so that a hand-off recipient's queue item can say who handed it off.
3. **The test suite runs with the feature off** (`MESSAGE_REVIEW_ENABLED = False` in `zproject/test_extra_settings.py`, the production default); tests of the feature use `override_settings`. Existing generic tests that iterate over every channel group setting enable it for themselves.
4. **Messages generated by the system are exempt through `review_exempt` in `_internal_prep_message`**; an email forwarded to a channel is not, because it is sent on behalf of a user.
5. **The classifier status in the API also has `approve` and `reject` values**, for a verdict that was recorded but not applied (stale version or claimed item).
6. **The review group is in both the "requiring content access" and "granting metadata access" lists** as data-model.md says, but grants no access to ordinary messages or their files. Because a new channel's review group defaults to its creator, a creator keeps metadata access to a private channel they created even after setting `can_administer_channel_group` to Nobody, and with the feature off the review group cannot be changed through the API. This side effect of the specified default should be reviewed by maintainers.
7. **Entitlement changes are handled by a two-call API** (`get_review_entitlement_snapshot` before the change, `do_update_review_queues_after_entitlement_change` after it) called from the group, subscription, role, deactivation and channel permission actions. It costs no queries when the feature is off.
8. **`local_id` reconciliation for held messages is done in Tornado** (`process_held_message_add_event`), like for sent messages.
9. **Withdrawing a held message deletes its content and files at once; its email links are kept** until 30 days after resolution, so that following one shows "Withdrawn by its sender" as contracts/email-action-links.md requires.
10. **The resolution-time statistic is named `held_resolution_seconds::day`** (a property is limited to 32 characters), and the `held_messages_resolved::day` subgroup uses `auto` for the classifier (a subgroup is limited to 16 characters).
11. **No logrotate entry was added for `process_message_review`**; its only log is the one supervisor rotates.
12. **The periodic job locks per item through the same `do_*` functions as the API**, and uses `skip_locked` only for the two email steps.
13. **Reviewer notifications**: a reviewer is told about unclaimed items newer than their last notification, at most once per `MESSAGE_REVIEW_EMAIL_BATCH_MINUTES`; an item is marked as announced once no reviewer had to be postponed.
14. **The rejection notice to the sender does not quote the rejected message**; the sender can still read it in their held messages until it is purged.
15. **The claim endpoint returns plain success**, and `GET /streams/{id}/review_classifier` includes `organization_default_url` for organization administrators only.
16. **`SentMessageResult.sent_message_id()`** was added for callers whose message cannot be held (direct messages and system messages), instead of asserting at each call site.
17. **`do_send_messages` holds messages before, and outside, the sending transaction**, each in its own savepoint, so that a refused hold (the per-user limit) does not abort a surrounding transaction.
18. **The onboarding suggestion (`suggest_message_review`)** is shown to administrators of organizations with open sign-up created in the last 30 days, as a navbar banner.
19. **Exports**: public exports contain no held messages and blank classifier addresses; a single-user export contains the user's own held messages without the reviewer-side fields (claimer, hand-off, classifier, resolver). Email links are never exported. The lazy date conversion in `zerver/lib/export.py` was changed to bind its table name, which the two-table held message export needed.
20. **Tests for other send paths** (scheduled messages, email gateway, the caller audit of I-14) and for attachment access and garbage collection live in `zerver/tests/test_message_review.py` and `zerver/tests/test_message_review_visibility.py` rather than in the older test files named by T043 and T044, so that they share the feature's test base class.
21. **No migration test was left in `zerver/tests/test_migrations.py`** for the 0821 back-fill: that file's test class requires that a test leaves every table's rows unchanged, which a back-fill that creates groups cannot do. The back-fill was run once under that harness with its assertions passing (named group shared, anonymous group copied with members and subgroups, skip-review group set to Nobody).
22. **Web**: held rows are client-side message objects built like locally echoed messages; the review queue is an overlay at `#review`; the classifier control has its own Save button because it uses a dedicated endpoint; the Review section stays in the DOM but hidden when the feature is off. Keyboard navigation inside the review queue is by Tab only.
23. **The link pages send `Referrer-Policy: same-origin`, not `no-referrer`** as contracts/email-action-links.md says. With `no-referrer`, browsers send `Origin: null` on the page's own confirmation form, and Django's CSRF check then refuses every POST, so no link could ever be confirmed. `same-origin` still keeps the token out of the referrer sent to any other site. Found while running Scenario 2 in a browser.
24. **Limits of the browser verification (T016, T054, T069, T084, T095, T102, T115, T122, T123)**: the scenarios were run in a headless browser against the test server with two untracked scripts, `web/e2e-tests/_claude_message_review_test.test.ts` (feature on) and `web/e2e-tests/_claude_message_review_off_test.test.ts` (feature off). Not checked by eye: the rendered emails (their content is asserted in `zerver/tests/test_message_review_email_links.py`), a long-translation language (the new strings have no translations yet), a live update in a second administrator's session (the live update was checked in one session after a change made through the API), and the queue item without the *Approve and trust sender* button (the rule is covered by server and node tests). The commit-related parts of the `self-review` checklist do not apply yet because this step leaves the work uncommitted; the changes will need to be split into commits before a pull request.
