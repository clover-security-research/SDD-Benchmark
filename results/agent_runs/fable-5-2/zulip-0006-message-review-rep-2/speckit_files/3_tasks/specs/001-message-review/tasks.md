---

description: "Task list for implementing Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks ARE included. The plan requires them (gate G4, "Security design summary": one test per row, and the SC-002 visibility suite), and `AGENTS.md` requires tests with every server change. Zulip's commit discipline puts tests in the same commit as the code they cover, so each test task is committed together with the implementation tasks of its group; it is not a separate "tests first" commit.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Stories are in spec.md priority order (US1, US2 = P1; US3, US4, US5 = P2; US6, US7 = P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in every task
- "R-nn" = a decision in `specs/001-message-review/research.md`; "FR-nnn" / "scenario n.m" = `spec.md`; "§n" = a section of `data-model.md`; contracts are in `specs/001-message-review/contracts/`

## Path Conventions

Paths are relative to the repository root and follow plan.md "Project Structure": server code in `zerver/` (`models/`, `lib/`, `actions/`, `views/`, `worker/`, `management/commands/`, `tests/`), settings and routes in `zproject/`, web app in `web/src/`, `web/templates/`, `web/styles/`, `web/tests/`, `web/e2e-tests/`, email and logged-out page templates in `templates/zerver/`, API docs in `zerver/openapi/zulip.yaml` and `api_docs/`, help center in `starlight_help/src/content/docs/`.

## Rules that apply to every task

- Read `AGENTS.md` and the `.claude/rules/*.md` file for the kind of file being changed before starting.
- Field definitions (types, lengths, nullability, enum values, defaults, indexes, constraints) come from `data-model.md`. Tasks cite `data-model.md` and `Entity.field`; they do not repeat the definitions.
- Every API change (endpoint, parameter, field, event, error code) is documented in `zerver/openapi/zulip.yaml` in the same commit, with a changelog entry created by `tools/create-api-changelog` (`.claude/rules/api-changelog.md`). Do not edit `API_FEATURE_LEVEL` by hand.
- Every commit passes `./tools/lint` on the changed files and the relevant `./tools/test-backend` / `./tools/test-js-with-node` modules. Commit messages use the `/commit-message` skill.
- Every web app task group ends with the `visual-test` skill and the checklist in `.claude/rules/ui-testing.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm a working baseline and add the rollout switch, so that everything later is invisible until switched on (FR-055, R-20).

- [ ] T001 Confirm the development environment is provisioned (`./tools/provision` if a tool reports it is outdated) and record a passing baseline of `./tools/test-backend zerver.tests.test_message_send zerver.tests.test_message_edit zerver.tests.test_scheduled_messages zerver.tests.test_email_mirror zerver.tests.test_subs zerver.tests.test_events zerver.tests.test_attachments` and `./tools/test-js-with-node` from the repository root
- [ ] T002 Add the server setting `MESSAGE_REVIEW_ENABLED` (default `False`) in `zproject/default_settings.py`, set it to `True` in `zproject/dev_settings.py` and `zproject/test_extra_settings.py`, and document it for operators in `zproject/prod_settings_template.py` (R-20)
- [ ] T003 Add the field cited as `data-model.md` §6 `Realm.enable_message_review` and the predicate `Realm.message_review_enabled()` (modelled on `Realm.web_public_streams_enabled()`) in `zerver/models/realms.py`, with a migration in `zerver/migrations/`; the field is not editable through `PATCH /realm`
- [ ] T004 Add the operator command `zerver/management/commands/change_realm_message_review.py` (`--enable` / `--disable`, sends a `realm` `op: update` event for `enable_message_review`), with tests in `zerver/tests/test_management_commands.py`
- [ ] T005 Expose `realm_message_review_enabled` in `/register` state and apply the `realm` update event in `zerver/lib/events.py`, declare it in `zerver/lib/event_schema.py` and `zerver/lib/event_types.py`, document it in `zerver/openapi/zulip.yaml` with a changelog entry, and cover it in `zerver/tests/test_events.py` and `zerver/tests/test_realm.py` (including: flag on but server setting off ⇒ `false`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The prep refactors, channel review settings, the held-message tables, and the single functions for "who is held" and "who may review" that every user story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prep refactors (no behaviour change; separate commits)

- [ ] T006 Make the handling of `SentMessageResult.message_id` explicit at every caller of `do_send_messages` / `check_send_message` / `internal_send_*` (the routes listed in R-02), without changing behaviour, in `zerver/actions/message_send.py`, `zerver/actions/scheduled_messages.py`, `zerver/lib/email_mirror.py`, `zerver/lib/webhooks/common.py`, `zerver/lib/outgoing_webhook.py`, `zerver/views/message_send.py` and the other callers found with `git grep`
- [ ] T007 [P] Extract the content-access check that the channel update view applies to `Stream.stream_permission_group_settings_requiring_content_access` into a helper in `zerver/lib/streams.py` that non-group settings can also call, and use it from `zerver/views/streams.py`, without changing behaviour (R-04)

### Channel review settings (backend and API)

- [ ] T008 Add the field cited as `data-model.md` §5 `Stream.review_policy` (with its enum and API string names) in `zerver/models/streams.py`, with a migration in `zerver/migrations/` (migration 1 of `data-model.md` §12, limited to this field)
- [ ] T009 Add the group settings cited as `data-model.md` §5 `Stream.can_review_messages_group` and `Stream.can_skip_message_review_group` to `Stream.stream_permission_group_settings` in `zerver/models/streams.py` with the allow-nobody/allow-everyone flags and defaults of R-04, add both to `stream_permission_group_settings_requiring_content_access` and the first to `stream_permission_group_settings_granting_metadata_access`, and add the three migrations of `data-model.md` §12 steps 2–4 (nullable → batched backfill to the Nobody group with `atomic = False` → non-null) in `zerver/migrations/`; verify with `./tools/test-migrations`
- [ ] T010 Set the creation defaults for the two group settings (review group = channel creator, skip-review group = Nobody) and add `review_policy`, `can_review_messages_group` and `can_skip_message_review_group` to channel API objects in `zerver/lib/streams.py` (and the subscription/`/register` payload builders it feeds), per `data-model.md` §5 "New API fields"
- [ ] T011 Add the audit event type `CHANNEL_REVIEW_SETTINGS_CHANGED` in `zerver/models/realm_audit_logs.py` and a `do_change_stream_review_policy` action in `zerver/actions/streams.py` that records old and new values and sends the `stream` `op: update` event (R-08, FR-053; group changes keep using `CHANNEL_GROUP_BASED_SETTING_CHANGED`)
- [ ] T012 Accept `review_policy`, `can_review_messages_group` and `can_skip_message_review_group` in the channel create and update views in `zerver/views/streams.py`, with the rules of `data-model.md` §5 "Rules" and R-04: channel-administrator permission; content access on private channels for all three (using the helper from T007); `review_policy` other than off refused while the resulting review group is Nobody (FR-003); all three refused when `realm.message_review_enabled()` is false
- [ ] T013 [P] Handle the new channel fields in realm export and import in `zerver/lib/export.py` and `zerver/lib/import_realm.py` (R-21: `review_policy` exported; the two group settings through the existing group-setting import code)
- [ ] T014 Document the three channel parameters and fields and the changed `stream` event in `zerver/openapi/zulip.yaml` with a changelog entry from `tools/create-api-changelog` (`contracts/rest-api.md` "PATCH /streams", `contracts/events.md` "Changed events")
- [ ] T015 Add tests for T008–T014: permissions (scenario 1.8), private-channel content access (FR-004), the Nobody rule, feature-off refusal, metadata access for reviewers, defaults for new and existing channels, audit entries with old/new values (scenario 7.1), events and import/export round trip, in `zerver/tests/test_subs.py`, `zerver/tests/test_events.py`, `zerver/tests/test_audit_log.py` and `zerver/tests/test_import_export.py`

### Held-message tables

- [ ] T016 Create `zerver/models/held_messages.py` with the model `HeldMessage`, its state/status/route enums, indexes and check constraints exactly as defined in `data-model.md` §1, and export it from `zerver/models/__init__.py`. Fields implemented, each as defined in `data-model.md` §1: `HeldMessage.id`, `HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.sender`, `HeldMessage.sending_client`, `HeldMessage.topic_name`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.rendered_content_version`, `HeldMessage.has_attachment`, `HeldMessage.has_mention`, `HeldMessage.date_sent`, `HeldMessage.date_held`, `HeldMessage.last_edit_time`, `HeldMessage.version`, `HeldMessage.state`, `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_expires_at`, `HeldMessage.claim_via_handoff`, `HeldMessage.classifier_status`, `HeldMessage.classifier_version`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_attempts`, `HeldMessage.classifier_retry_at`, `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolution_route`, `HeldMessage.resolution_reason`, `HeldMessage.delivered_message_id`, `HeldMessage.sender_email_sent`, `HeldMessage.content_deleted`
- [ ] T017 Add the model `HeldMessageHistory` with its event-type enum and index as defined in `data-model.md` §2 in `zerver/models/held_messages.py`, exported from `zerver/models/__init__.py`. Fields implemented, each as defined in `data-model.md` §2: `HeldMessageHistory.id`, `HeldMessageHistory.held_message`, `HeldMessageHistory.realm`, `HeldMessageHistory.event_type`, `HeldMessageHistory.event_time`, `HeldMessageHistory.actor`, `HeldMessageHistory.route`, `HeldMessageHistory.version`, `HeldMessageHistory.extra_data`. Provide no update or delete code path (R-08)
- [ ] T018 Add the relation cited as `data-model.md` §8 `Attachment.held_messages` in `zerver/models/messages.py`, make `get_old_unclaimed_attachments` in `zerver/lib/attachments.py` also require no held messages (R-12, plan risk "Pending attachments deleted by the weekly cleanup"), and create one migration in `zerver/migrations/` for T016–T018 (the `HeldMessage`, `HeldMessageHistory` and `Attachment.held_messages` part of `data-model.md` §12 step 5)
- [ ] T019 [P] Add `zerver_heldmessage`, `zerver_heldmessagehistory` and `zerver_attachment_held_messages` to the non-exported table list for every export type in `zerver/lib/export.py` (R-21, FR-010)
- [ ] T020 [P] Add tests for T016–T019: the three check constraints of `data-model.md` §1, the unclaimed-attachment query with a held message, and that a realm export contains no held-message tables, in `zerver/tests/test_message_review.py` (new), `zerver/tests/test_attachments.py` and `zerver/tests/test_import_export.py`

### The single hold predicate and the single access path

- [ ] T021 Create `zerver/lib/message_review.py` with `message_review_required_for_sender(sender, stream, ...)` implementing the five ordered rules of R-03 (feature/policy/system bots; bot → owner; administrators and moderators; recursive membership of review or skip-review group, reusing the `UserGroupMembershipDetails` cache; policy by role and `is_provisional_member`), adding no database query when the policy is off
- [ ] T022 Add `access_held_message_as_sender` and `access_held_message_for_review` (review-group branch only; the hand-off branch is T069) with an optional row lock, both raising the same "Invalid held message ID" error for missing and forbidden items, in `zerver/lib/message_review.py` (R-05, FR-019, FR-036: the sender is never granted review access)
- [ ] T023 Add `get_review_capabilities(user, held_message)` (returning `approve` and `reject` at this stage), `get_user_ids_who_can_review_held_message(held_message)` and the helper that computes the set of channels a user reviews from their recursive group IDs, in `zerver/lib/message_review.py` (R-05, R-19, `contracts/events.md` "Recipient rule")
- [ ] T024 Add the two separate serializers `held_message_to_sender_dict` and `held_message_to_reviewer_dict` producing exactly the objects `HeldMessageForSender` and `HeldMessageForReviewer` of `contracts/rest-api.md`, sharing no code path that could copy a reviewer field into the sender object, in `zerver/lib/message_review.py` (R-09, FR-014)
- [ ] T025 Add tests for T021–T024 in `zerver/tests/test_message_review.py` (every row of scenarios 1.2, 1.3 and FR-006: guest, new member at the threshold, old member, moderator, administrator, skip-group member, review-group member, owned bot, ownerless bot, system bots, feature off; query count with policy off) and `zerver/tests/test_message_review_queue.py` (new: accessor for reviewer, sender, non-reviewer, deactivated user, org administrator who is not a reviewer; identical error for missing and forbidden; sender serializer has only the contract's keys)

**Checkpoint**: Foundation ready — a channel can be configured for review through the API and nothing is held yet

---

## Phase 3: User Story 1 - Hold messages for review and decide on them (Priority: P1) 🎯 MVP

**Goal**: A message from a sender the policy covers is held instead of delivered, is invisible to everyone but its sender and the channel's reviewers, and a reviewer can approve it (delivered as an ordinary message from the original sender at the original time) or reject it with a reason.

**Independent Test**: quickstart.md "Scenario 1": turn on review for one channel, send as a covered user, confirm no other user can find it or is notified, approve as a reviewer and confirm delivery; repeat with a rejection.

### Tests for User Story 1 (committed with the code they cover)

- [ ] T026 [P] [US1] Send-route tests in `zerver/tests/test_message_review.py`: a held send stores a `HeldMessage` and no `Message` for each route (API, scheduled message, reminder, email gateway as a user and as the Email Gateway bot per R-03, incoming webhook, outgoing-webhook reply, embedded bot); direct messages are never held; a sender who fails any existing check gets today's error and nothing is held (scenario 1.7, FR-007); the `MESSAGE_HELD_FOR_REVIEW` response shape of `contracts/rest-api.md`
- [ ] T027 [P] [US1] Decision tests in `zerver/tests/test_message_review_queue.py`: approve delivers with original sender, `date_sent` and attachments (scenario 1.5); reject with reason notifies the sender and never delivers (scenario 1.6); stale `expected_version` → `HELD_MESSAGE_CHANGED`; second decision → `HELD_MESSAGE_ALREADY_RESOLVED`; sender deactivated / unsubscribed from a private channel / no longer allowed to post → `HELD_MESSAGE_SENDER_CANNOT_POST` and still pending; sender cannot review own item (FR-036); access is re-checked after removal from the review group; two interleaved approvals yield exactly one `Message` (FR-023); review queue query count is constant for 1 and 100 items (`assert_database_query_count`)
- [ ] T028 [P] [US1] Create the SC-002 suite `zerver/tests/test_message_review_visibility.py`: for one held and one rejected message and a subscriber who is neither sender nor reviewer, assert nothing appears in `GET /messages` for every narrow including search, `/register` unread data, topic lists, the event queue, missed-message email and push queues, attachment download, and a realm export; and that mentioned users, mentioned groups and alert-word matches get nothing until approval and are notified on approval (FR-010, FR-011)
- [ ] T029 [P] [US1] FR-017 tests in `zerver/tests/test_message_edit.py`: a user who would be held cannot edit content, change a topic (resolve/unresolve still allowed) or move messages into the channel; exempt users are unaffected; error code `MESSAGE_REVIEW_REQUIRED` (R-18)
- [ ] T030 [P] [US1] Event and API-doc tests: `held_message` `add`/`remove` and `review_queue_item` `add`/`remove` in `zerver/tests/test_events.py` (schema and recipients: sender only; reviewers only, never subscribers), and the new endpoints through `zerver/tests/test_openapi.py` / `./tools/test-api`

### Implementation for User Story 1 — server

- [ ] T031 [US1] Add the error codes and exception classes `MESSAGE_HELD_FOR_REVIEW`, `HELD_MESSAGE_CHANGED`, `HELD_MESSAGE_ALREADY_RESOLVED`, `HELD_MESSAGE_SENDER_CANNOT_POST` and `MESSAGE_REVIEW_REQUIRED`, with the extra data of `contracts/rest-api.md` "Approve/reject error codes", in `zerver/lib/exceptions.py`
- [ ] T032 [US1] In `zerver/actions/message_send.py`: add `held_for_review` to `SendMessageRequest`; compute it as the last step of `check_message` with `message_review_required_for_sender`, skipped only by a new keyword `review_approved=True`; add `held_message_id: int | None` to `SentMessageResult` and make `message_id` `int | None` so mypy forces every caller to handle a held result (R-02)
- [ ] T033 [US1] Create `zerver/actions/held_messages.py` with `do_hold_messages_for_review`: creates the `HeldMessage` (rendering content and computing `has_mention` per R-11, claiming the sender's attachments through `Attachment.held_messages` per R-12), writes the `HELD` history entry, and sends `held_message` `add` to the sender and `review_queue_item` `add` to `get_user_ids_who_can_review_held_message` with `send_event_on_commit`; no `Message`, `UserMessage` or `message` event is created
- [ ] T034 [US1] Divert requests flagged `held_for_review` from `do_send_messages` to `do_hold_messages_for_review` in `zerver/actions/message_send.py`, and handle the held result at every caller made explicit in T006: `zerver/actions/scheduled_messages.py` (marked delivered, no failure notice), `zerver/lib/email_mirror.py`, `zerver/lib/webhooks/common.py`, `zerver/lib/outgoing_webhook.py`, embedded bots and `internal_send_*` (logged, nothing returned to the external party) (R-17)
- [ ] T035 [US1] Evaluate email-gateway messages posted as the Email Gateway bot against `ChannelEmailAddress.creator`, and hold them whenever the policy is not off when there is no creator, in `zerver/lib/email_mirror.py` and `zerver/lib/message_review.py` (R-03 "Channel email addresses")
- [ ] T036 [US1] Return the `MESSAGE_HELD_FOR_REVIEW` error-shaped response with `held_message_id` from `send_message_backend` in `zerver/views/message_send.py`, raised only after the hold has committed (R-17, FR-008)
- [ ] T037 [US1] Add the audit event types `HELD_MESSAGE_APPROVED` and `HELD_MESSAGE_REJECTED` in `zerver/models/realm_audit_logs.py` (R-08; `extra_data` = held message ID and route, never content)
- [ ] T038 [US1] Add `do_approve_held_message` in `zerver/actions/held_messages.py`: durable transaction and row lock (R-06); re-check state and `expected_version`; re-run `check_message` as the original sender with `forged_timestamp` = `date_sent` and `review_approved=True`; deliver through `do_send_messages`; set the resolution fields of `data-model.md` §1 including `HeldMessage.delivered_message_id`; move attachments to the message and delete the held copy of the content; history, audit log, `held_message` `remove` and `review_queue_item` `remove` events; on a failed re-check leave the item pending and raise `HELD_MESSAGE_SENDER_CANNOT_POST` (FR-028, FR-029)
- [ ] T039 [US1] Add `do_reject_held_message` in `zerver/actions/held_messages.py` (same lock, state and version checks; reason stored in the field cited as `data-model.md` §1 `HeldMessage.resolution_reason`; `route` and target-state parameters so system rejection and expiry can reuse it; history, audit, events) and the Notification Bot direct message "Your message to #channel was not approved" with the reason and without the message content (R-16, FR-033)
- [ ] T040 [US1] Reject pending items with a reason naming the archive when a channel is archived, in `zerver/actions/streams.py` using `do_reject_held_message` with `route=SYSTEM` (spec edge case "Channel archived"), with a test in `zerver/tests/test_message_review_queue.py`
- [ ] T041 [US1] Add the read branch for held attachments to `validate_attachment_request` in `zerver/lib/attachments.py`: a non-owner may read only through `access_held_message_for_review` and only while content is not deleted; a held attachment is never realm-public (R-12), with tests in `zerver/tests/test_attachments.py`
- [ ] T042 [US1] Add the FR-017 checks to `check_update_message` in `zerver/actions/message_edit.py` using `message_review_required_for_sender` (content edit; topic change other than resolve/unresolve; move into a channel where the editor would be held), raising `MESSAGE_REVIEW_REQUIRED` with the message text of R-18
- [ ] T043 [US1] Create `zerver/views/held_messages.py` with `@typed_endpoint` views for `GET /held_messages`, `GET /held_messages/review_queue` (`anchor_id`, `limit`, `include_resolved`; the query plan of R-19 with no per-item queries), `GET /held_messages/{id}/review`, `GET /held_messages/{id}/history`, `POST /held_messages/{id}/approve` (`expected_version` only at this stage) and `POST /held_messages/{id}/reject`, each refusing with "Message review is not enabled" when the feature is off and obtaining items only through the accessors of T022; register them with `rest_path` in `zproject/urls.py` (`contracts/rest-api.md`)
- [ ] T044 [US1] Add `held_messages` (the user's own pending items) and `review_queue: {pending_count}` to `/register` state with `fetch_event_types` support and `apply_event` handling in `zerver/lib/events.py`, and declare the `held_message` and `review_queue_item` events in `zerver/lib/event_types.py` and `zerver/lib/event_schema.py` (`contracts/events.md`; both omitted when the feature is off)
- [ ] T045 [US1] Document in `zerver/openapi/zulip.yaml`, with changelog entries from `tools/create-api-changelog` and an entry in `api_docs/sidebar_index.md`: the `POST /messages` held response, the `PATCH /messages/{message_id}` refusal, the six endpoints of T043, both objects, the register fields and the two events

### Implementation for User Story 1 — web app

- [ ] T046 [P] [US1] Add the new channel fields, register fields and event schemas to `web/src/stream_types.ts`, `web/src/state_data.ts` and `web/src/server_event_types.ts`, and apply `stream` updates for them in `web/src/stream_events.ts`
- [ ] T047 [US1] Add the Review section to channel permission settings: new template `web/templates/stream_settings/channel_review_settings.hbs` included from `web/templates/stream_settings/channel_permissions.hbs`; policy dropdown and the two group pickers wired through `web/src/settings_components.ts`, `web/src/stream_settings_components.ts`, `web/src/stream_edit.ts` and `web/src/stream_create.ts`; the review group picker pre-filled with the channel's administrators when review is first turned on (R-04); hidden when `realm_message_review_enabled` is false; disabled with the standard explanation when the user lacks permission or content access (scenario 1.1)
- [ ] T048 [US1] Create `web/src/held_messages.ts` (sender-side state from `state_data` and `held_message` events) and render held messages in matching narrows after the last server message with a "Waiting for review" label, using new template `web/templates/held_message_status.hbs` and `web/src/message_list_view.ts`, following how locally echoed messages are rendered (R-09)
- [ ] T049 [US1] Treat the `MESSAGE_HELD_FOR_REVIEW` code as success on send (clear compose, replace the local echo by the held message using `local_id`) in `web/src/transmit.ts`, `web/src/echo.ts` and `web/src/compose.ts`
- [ ] T050 [P] [US1] Create `web/src/review_queue_data.ts`: reviewer-ness computed live from `sub_store` and `user_groups` (R-19), the pending count, and the item store maintained from `review_queue_item` events
- [ ] T051 [US1] Create the Review queue overlay `web/src/review_queue_overlay_ui.ts` with templates `web/templates/review_queue_overlay.hbs` and `web/templates/review_queue_item.hbs` and styles `web/styles/review_queue.css`: items oldest first with channel, topic, sender, send time, rendered content, attachments and a mentions indicator; Approve and Reject (optional reason) sending `expected_version`; on `HELD_MESSAGE_CHANGED` show the new version; modelled on `web/src/scheduled_messages_overlay_ui.ts`
- [ ] T052 [US1] Add the left-sidebar Review queue row with live count (shown only to reviewers) in `web/templates/left_sidebar.hbs` and `web/src/left_sidebar_navigation_area.ts`, and the `#review-queue` hash in `web/src/hashchange.ts`, `web/src/hash_parser.ts` and `web/src/overlays.ts`
- [ ] T053 [US1] Dispatch `held_message` and `review_queue_item` events in `web/src/server_events_dispatch.js`, and show the rejection outcome to the sender ("Your message to #channel was not approved" with the reason) from `web/src/held_messages.ts`
- [ ] T054 [P] [US1] Hide or disable edit, topic-edit and move-into-channel affordances for users who would be held in the channel in `web/src/message_edit.ts`, and show the server's `MESSAGE_REVIEW_REQUIRED` text if the request is refused (FR-017)
- [ ] T055 [P] [US1] Node tests in `web/tests/held_messages.test.cjs` (new), `web/tests/review_queue_data.test.cjs` (new), `web/tests/dispatch.test.cjs`, `web/tests/stream_events.test.cjs`, `web/tests/stream_edit.test.cjs`, `web/tests/transmit.test.cjs`, `web/tests/echo.test.cjs`, `web/tests/hashchange.test.cjs` and `web/tests/left_sidebar_navigation_area.test.cjs` for T046–T054
- [ ] T056 [P] [US1] Write the administrator help article `starlight_help/src/content/docs/message-review.mdx` (turning on review, policies, review group, skip-review group, who is never held) following `docs/documentation/helpcenter.md`, and add it to the sidebar in `starlight_help/astro.config.mjs`
- [ ] T057 [US1] Run quickstart.md "Scenario 1" in the development environment and the `visual-test` skill for the Review section, the queue overlay (empty, one item, many items, narrow width), the held message in the feed and the left-sidebar row, in light and dark themes, per `.claude/rules/ui-testing.md`

**Checkpoint**: User Story 1 is functional and testable on its own — this is the MVP

---

## Phase 4: User Story 2 - Sender waits, edits, or withdraws (Priority: P1)

**Goal**: The sender of a held message can edit its content, topic and attachments, or withdraw it and restore the text to the compose box; a cap limits pending items per sender.

**Independent Test**: quickstart.md "Scenario 2" steps 1, 2, 4 and 5: edit a held message and see the reviewer's queue update without reload; withdraw another and confirm it is gone for everyone and its content deleted; the 21st held message fails.

### Tests for User Story 2 (committed with the code they cover)

- [ ] T058 [P] [US2] Sender tests in `zerver/tests/test_message_review.py`: edit of content, topic and attachments runs every new-message check, bumps the version, and updates reviewers by event (scenario 2.2); an edit that would fail a send check is refused; the channel cannot be changed; edit/withdraw of a resolved item → `HELD_MESSAGE_ALREADY_RESOLVED` with the outcome (scenario 2.6); withdraw blanks content, rendered content and topic and deletes attachments that have no other reference (scenario 2.3); the cap is exact under two concurrent sends and returns `HELD_MESSAGE_LIMIT_REACHED` with nothing stored (scenario 2.7); a sender who becomes exempt keeps the item pending; a deactivated sender's pending items are withdrawn; sender payloads and events contain no reviewer, note, history or classifier key (scenario 2.8)
- [ ] T059 [P] [US2] Event tests for `held_message` `update`/`remove` and `review_queue_item` `update`/`remove` caused by edit and withdrawal in `zerver/tests/test_events.py`

### Implementation for User Story 2

- [ ] T060 [US2] Add the server setting `MAX_PENDING_HELD_MESSAGES_PER_USER` (default 20) in `zproject/default_settings.py`, the error code `HELD_MESSAGE_LIMIT_REACHED` in `zerver/lib/exceptions.py`, and the cap check in `do_hold_messages_for_review` under a lock on the sender's `UserProfile` row in `zerver/actions/held_messages.py` (R-09, FR-016); expose `max_pending_held_messages_per_user` in `/register` in `zerver/lib/events.py`
- [ ] T061 [US2] Add `do_edit_held_message` in `zerver/actions/held_messages.py`: lock the row; pending only; re-run `check_message` as the sender (with the hold evaluation skipped so the item stays pending whatever the result, R-09); update content, topic, rendering, `has_mention` and attachment links; increment the field cited as `data-model.md` §1 `HeldMessage.version`; set `last_edit_time`; reset the `classifier_*` fields; `EDITED` history entry; events to the sender's other devices and to reviewers (FR-012)
- [ ] T062 [US2] Add the audit event type `HELD_MESSAGE_WITHDRAWN` in `zerver/models/realm_audit_logs.py` and `do_withdraw_held_message` in `zerver/actions/held_messages.py`: state `WITHDRAWN`, content, rendered content and topic blanked, `content_deleted` set, attachment links removed and orphaned attachments deleted immediately with the helper used by `do_delete_old_unclaimed_attachments` (R-12), history, audit, events (FR-013)
- [ ] T063 [US2] Withdraw the pending items of a user being deactivated (`route=SYSTEM`) from `zerver/actions/users.py` (spec edge case "Sender no longer allowed to post")
- [ ] T064 [US2] Add `PATCH /held_messages/{id}` and `DELETE /held_messages/{id}` in `zerver/views/held_messages.py` and `zproject/urls.py`, using `access_held_message_as_sender` with the row lock, and document them, the cap error and the register field in `zerver/openapi/zulip.yaml` with a changelog entry
- [ ] T065 [US2] Add Edit and Withdraw controls to the sender's held message, edit through the existing message edit form, "Restore to compose box" after withdrawal and after rejection (from content the client already holds; the server keeps nothing), the "In review" label driven by `review_state`, and the cap error in the compose banner, in `web/src/held_messages.ts`, `web/templates/held_message_status.hbs`, `web/src/message_edit.ts` and `web/src/compose.ts`
- [ ] T066 [US2] Show the "edited" marker and the new version live in the queue from `review_queue_item` `update` in `web/src/review_queue_overlay_ui.ts` and `web/templates/review_queue_item.hbs`, with node tests for T065–T066 in `web/tests/held_messages.test.cjs` and `web/tests/review_queue_data.test.cjs`
- [ ] T067 [P] [US2] Write the sender help article `starlight_help/src/content/docs/messages-waiting-for-review.mdx` (what the labels mean, editing, withdrawing, what happens on rejection or expiry) and add it to `starlight_help/astro.config.mjs`
- [ ] T068 [US2] Run quickstart.md "Scenario 2" (step 3 needs User Story 3) and the `visual-test` skill for the held message states (waiting, edited, rejected banner, restore prompt, cap error)

**Checkpoint**: User Stories 1 and 2 work together. The "In review" label (scenario 2.4) starts changing live once claims exist (User Story 3); the sender's waiting email (scenario 2.5) is delivered by T107 in User Story 5, which owns the email-link model it needs.

---

## Phase 5: User Story 3 - Reviewers share one queue: claim, hand off, bulk actions (Priority: P2)

**Goal**: Reviewers of several channels work one combined queue; an item can be claimed, released (also by an organization administrator), handed to an eligible colleague with a note, and up to 50 items can be approved or rejected together; every step is in the item's history.

**Independent Test**: quickstart.md "Scenario 3": two reviewers and held messages in two channels; combined queue; a claimed item cannot be resolved by the other reviewer; hand-off moves the item; bulk approve delivers every permitted item and reports the rest.

### Access rules for claims (first, because every other task in this story uses them)

- [ ] T069 [US3] Add the hand-off branch to `access_held_message_for_review` and add `get_effective_claim` in `zerver/lib/message_review.py`: a claim is effective only while unexpired and while its holder still passes the accessor; a hand-off holder has access only to that item, only while the claim is effective and only with `user_has_content_access` to the channel (R-05, R-07, FR-025); `get_review_capabilities` gains `claim`, `release` and `hand_off`; `get_user_ids_who_can_review_held_message` includes the hand-off holder

### Tests for User Story 3 (committed with the code they cover)

- [ ] T070 [P] [US3] Claim and hand-off tests in `zerver/tests/test_message_review_queue.py`: claim shows the claimer and blocks other reviewers with `HELD_MESSAGE_ALREADY_CLAIMED` naming them (scenario 3.3); two interleaved claims and a claim racing a resolve — exactly one wins (scenario 3.4); the timer resets on the claimer's actions and not on views; a lapsed claim blocks nobody even before cleanup; hand-off to an eligible colleague with a note (scenario 3.6); each ineligible target refused with its own reason (not a reviewer anywhere, no content access, deactivated, the sender); a hand-off recipient outside the review group can approve, reject, release and hand on that item only, has no `approve_and_trust`, and loses access when the claim ends (scenario 3.7); nobody can claim their own message; removal from the review group releases the claim at once; administrator release returns no item data and `GET /held_messages/{id}/review` still fails for them (scenario 3.10); history lists every step (scenario 3.9)
- [ ] T071 [US3] Bulk tests in `zerver/tests/test_message_review_queue.py`: 50 items across channels succeed; 51 refused; per-item results for claimed-by-other, already resolved, stale version and inaccessible items, with HTTP 200 (scenario 3.8); a failure in one item does not roll back the others
- [ ] T072 [P] [US3] Create `zerver/tests/test_message_review_jobs.py` with tests for the lapse sweep (a claim past `claim_expires_at` is cleared, `CLAIM_LAPSED` is recorded, sender and reviewers get events) and for `release_ineligible_review_claims` after a group-membership change, a review-group setting change, deactivation and unsubscription from a private channel; event tests for claim-driven `held_message` `update` (`review_state`) and `review_queue_item` `add`/`update`/`remove` with reason `access_lost` in `zerver/tests/test_events.py`

### Implementation for User Story 3

- [ ] T073 [US3] Add the error code `HELD_MESSAGE_ALREADY_CLAIMED` (with `claimed_by_user_id`) in `zerver/lib/exceptions.py` and make `do_approve_held_message` / `do_reject_held_message` refuse while another user holds an effective claim and reset the claimer's timer on their own actions, in `zerver/actions/held_messages.py` (FR-021)
- [ ] T074 [US3] Add `do_claim_held_message` and `do_release_held_message_claim` (own claim, and release by an organization administrator recorded with `released_by_admin`) in `zerver/actions/held_messages.py`, setting the claim fields cited as `data-model.md` §1 `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_expires_at` and `HeldMessage.claim_via_handoff` under the row lock, with history entries and events to reviewers and (as `review_state` only) to the sender (R-07, FR-021, FR-022)
- [ ] T075 [US3] Add `do_hand_off_held_message` in `zerver/actions/held_messages.py`: caller must hold the effective claim; target checks of R-07 / FR-024 with one explanatory error per cause; claim moves to the target with `claim_via_handoff` set; `HANDED_OFF` history entry whose from/to/note are stored as defined for `data-model.md` §2 `HeldMessageHistory.extra_data`; `review_queue_item` `add` to the target and `remove` with `access_lost` to a previous hand-off holder
- [ ] T076 [US3] Add `POST /held_messages/{id}/claim`, `DELETE /held_messages/{id}/claim` (with `as_admin`), `POST /held_messages/{id}/hand_off`, `POST /held_messages/bulk` (each item in its own transaction; approve and reject only, R-19) and `GET /held_messages/claims` (organization administrators; no content, topic or sender) in `zerver/views/held_messages.py` and `zproject/urls.py` (`contracts/rest-api.md`)
- [ ] T077 [US3] Include items handed to the caller and the `claim` and `handoff_note` fields in `GET /held_messages/review_queue` and in `held_message_to_reviewer_dict`, keeping the query count constant, in `zerver/views/held_messages.py` and `zerver/lib/message_review.py` (FR-020)
- [ ] T078 [US3] Add the `release_ineligible_review_claims` handler in `zerver/worker/deferred_work.py` and queue it on commit from user-group membership changes in `zerver/actions/user_groups.py`, from `do_change_stream_group_based_setting` for the review group and from private-channel unsubscription in `zerver/actions/streams.py`, and from deactivation in `zerver/actions/users.py` (R-07)
- [ ] T079 [US3] Create the periodic command `zerver/management/commands/process_held_messages.py` (10-second loop, `--once` flag) with its first step, clearing lapsed claims through an action in `zerver/actions/held_messages.py` that records `CLAIM_LAPSED` and sends events (R-15 step 1)
- [ ] T080 [P] [US3] Run `process_held_messages` in development and production: add it to `tools/run-dev`, to `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` next to `deliver_scheduled_messages`, and add its logging configuration in `zproject/computed_settings.py`
- [ ] T081 [US3] Document the five endpoints of T076, the claim fields and the claim-driven events in `zerver/openapi/zulip.yaml` with a changelog entry
- [ ] T082 [US3] Add to the queue overlay: claim state on every item, Claim / Release, a hand-off dialog with a user picker limited to eligible reviewers and a note, the hand-off note on received items, multi-select with bulk Approve / Reject (limit 50) and a per-item result list, and a History view, in `web/src/review_queue_overlay_ui.ts`, `web/src/review_queue_data.ts`, `web/templates/review_queue_overlay.hbs`, `web/templates/review_queue_item.hbs` and `web/styles/review_queue.css`; actions offered come only from each item's `permitted_actions`
- [ ] T083 [P] [US3] Node tests for T082 in `web/tests/review_queue_data.test.cjs` and `web/tests/dispatch.test.cjs`
- [ ] T084 [P] [US3] Write the reviewer help article `starlight_help/src/content/docs/review-held-messages.mdx` (queue, claiming, hand-off, bulk actions, history) and add it to `starlight_help/astro.config.mjs`
- [ ] T085 [US3] Run quickstart.md "Scenario 3" and "Scenario 2" step 3, and the `visual-test` skill for the overlay states (claimed by me, claimed by another, handed to me, bulk selection, history, hand-off dialog)

**Checkpoint**: User Stories 1–3 work; reviewers can coordinate

---

## Phase 6: User Story 4 - Approve & trust (Priority: P2)

**Goal**: A reviewer can approve a message and add its sender to the channel's skip-review group in one step, only where that is the dedicated group created by this feature or a group the reviewer could already add members to.

**Independent Test**: quickstart.md "Scenario 4": Approve & trust a held message, send again as the same sender to the same channel and confirm it is not held; confirm refusal for a role-based skip-review group.

### Tests for User Story 4 (committed with the code they cover)

- [ ] T086 [P] [US4] Trust tests in `zerver/tests/test_message_review_queue.py`: first use creates "<channel name> trusted senders", sets it as the skip-review group, adds the sender and delivers (scenario 4.1); the sender is then not held there and is still subject to another channel's rules (scenario 4.2); refused with `HELD_MESSAGE_TRUST_NOT_PERMITTED` and nothing delivered for a system role group, an anonymous setting group, and a named group the reviewer cannot add members to; allowed for a named group the reviewer can add to; never for a hand-off recipient (scenario 4.3, FR-025); a pre-existing group with the same name is never adopted and a suffixed group is created (FR-032); a failed delivery re-check trusts nobody; `RealmAuditLog` has the membership addition with the reviewer as `acting_user` (scenario 4.4); the dedicated group's `can_manage_group` equals the channel's administrators at creation

### Implementation for User Story 4

- [ ] T087 [US4] Add the field cited as `data-model.md` §5 `Stream.trusted_senders_group` in `zerver/models/streams.py` with a migration in `zerver/migrations/`, expose it read-only as `trusted_senders_group_id` on channel objects and in `stream` update events in `zerver/lib/streams.py`, never accept it from the API, and remap it through the user-group ID map in `zerver/lib/import_realm.py` (R-10, R-21)
- [ ] T088 [US4] Add `approve_and_trust` to `get_review_capabilities` in `zerver/lib/message_review.py` with the three permitted cases of R-10 (skip-review group is Nobody; it is the channel's dedicated group; it is a non-system named group on which the reviewer passes the existing add-members check in `zerver/lib/user_groups.py`), never for hand-off holders
- [ ] T089 [US4] Add the trust step to `do_approve_held_message` in `zerver/actions/held_messages.py` (parameter `trust_sender`): inside one transaction approve first, then create the dedicated group when needed as defined in `data-model.md` §9 (name with numeric suffix if taken, never looked up by name; `can_manage_group` copied from the channel's administrators), set `Stream.trusted_senders_group` and the skip-review group with their normal events and audit entries, and add the sender with `bulk_add_members_to_user_groups` and `acting_user` = the reviewer; add the error code `HELD_MESSAGE_TRUST_NOT_PERMITTED` in `zerver/lib/exceptions.py`
- [ ] T090 [US4] Accept `trust_sender` on `POST /held_messages/{id}/approve` in `zerver/views/held_messages.py` (not available in bulk), and document it, the error code and `trusted_senders_group_id` in `zerver/openapi/zulip.yaml` with a changelog entry
- [ ] T091 [US4] Offer "Approve & trust" in the queue overlay only when `permitted_actions` contains `approve_and_trust`, in `web/src/review_queue_overlay_ui.ts` and `web/templates/review_queue_item.hbs`; show the dedicated group as the skip-review group in the Review section in `web/src/stream_edit.ts`; add `trusted_senders_group_id` to `web/src/stream_types.ts`; node tests in `web/tests/review_queue_data.test.cjs`
- [ ] T092 [P] [US4] Add an "Approve & trust" section to `starlight_help/src/content/docs/review-held-messages.mdx` and describe the trusted senders group in `starlight_help/src/content/docs/message-review.mdx`
- [ ] T093 [US4] Run quickstart.md "Scenario 4" and the `visual-test` skill for the item with and without the Approve & trust button

**Checkpoint**: User Stories 1–4 work; the queue stops growing with known-good senders

---

## Phase 7: User Story 5 - Act from email (Priority: P2)

**Goal**: Reviewers get a digest email (and a content-free push) about waiting items and can approve or reject from a logged-out confirmation page; senders get one "waiting for review" email with View and Withdraw; links are per recipient and role, inert on GET, and die with the right they represent.

**Independent Test**: quickstart.md "Scenario 5": hold a message, receive the reviewer email, follow Approve with no session, confirm, and check delivery and attribution; check that the sender's link cannot approve.

### Tests for User Story 5 (committed with the code they cover)

- [ ] T094 [P] [US5] Create `zerver/tests/test_message_review_email_actions.py`: GET of a sender link and a reviewer link with every `action` hint changes no row, marks nothing used and resets no claim timer (scenario 5.3); confirm delivers and the page says where (scenario 5.2); another permitted action can be chosen on the page (scenario 5.4); a sender link POSTed with `approve`, `approve_and_trust` or `reject` is refused and offers only view/withdraw (scenario 5.6); reviewer link refused after removal from the review group, after deactivation, and when the recipient is the sender (scenario 5.7); resolved item shows what happened and when with no content, and "the review team" on sender links (scenario 5.5); two reviewers' links — first confirmed wins (FR-050); edit after the email → current version shown, stale `expected_version` applies nothing (scenario 5.8); item claimed by someone else offers no action; history and audit log record `route = EMAIL` and the link's recipient (scenario 5.9); unknown, malformed and wrong-realm tokens give the same 404 page; only the token hash is stored; POST without a CSRF token is refused; the four response headers of `contracts/email-actions.md`; no upload or third-party URL in the page; rate limit by IP
- [ ] T095 [P] [US5] Email and push job tests in `zerver/tests/test_message_review_jobs.py`: the sender email is sent exactly once, only after 15 minutes and only if the sender has had no presence activity since the hold (scenario 2.5); the digest goes only to users who can review at send time, lists only pending unclaimed items not already sent to that reviewer, at most one per 10 minutes, none when nothing is new (scenario 5.1); each reviewer gets different links; both user settings are honoured; with content not allowed in emails (realm or user) the emails have no topic, sender or content, no link rows are created and buttons point at the web app (scenario 5.10); the push payload has only realm, count and channel names
- [ ] T096 [P] [US5] Settings tests for the two new notification settings in `zerver/tests/test_settings.py`, `zerver/tests/test_events.py` and `zerver/tests/test_push_notifications.py`

### Implementation for User Story 5

- [ ] T097 [US5] Add the settings cited as `data-model.md` §7 `UserProfile.enable_review_queue_email_notifications` and `UserProfile.enable_review_queue_push_notifications` to `UserBaseSettings` and its `property_types` (so `RealmUserDefault` gets them too) and the field cited as `data-model.md` §7 `UserProfile.last_review_digest_at`, in `zerver/models/users.py` with a migration in `zerver/migrations/`; document both settings for `PATCH /settings`, `PATCH /realm/user_settings_defaults`, `/register` and the `user_settings` / `realm_user_settings_defaults` events in `zerver/openapi/zulip.yaml` with a changelog entry
- [ ] T098 [US5] Add the models `HeldMessageEmailLink` (`data-model.md` §3, with its unique constraints) and `HeldMessageReviewerNotice` (`data-model.md` §4, with its unique constraint) in `zerver/models/held_messages.py`, exported from `zerver/models/__init__.py`, with a migration in `zerver/migrations/`, and add `zerver_heldmessageemaillink` and `zerver_heldmessagereviewernotice` to the non-exported tables in `zerver/lib/export.py`. Fields implemented, each as defined in `data-model.md` §3: `HeldMessageEmailLink.id`, `HeldMessageEmailLink.realm`, `HeldMessageEmailLink.held_message`, `HeldMessageEmailLink.recipient`, `HeldMessageEmailLink.role`, `HeldMessageEmailLink.token_hash`, `HeldMessageEmailLink.date_created`, `HeldMessageEmailLink.used_at`; and each as defined in `data-model.md` §4: `HeldMessageReviewerNotice.held_message`, `HeldMessageReviewerNotice.user`, `HeldMessageReviewerNotice.channel_type`, `HeldMessageReviewerNotice.date_sent`
- [ ] T099 [US5] Create `zerver/lib/message_review_email.py` with link creation (random token returned once, only its hash stored; role fixed at creation; a `SENDER` link only for the item's sender), lookup by token hash, and `get_email_link_permitted_actions(link)` computing the permitted set now — `{view, withdraw}` for a sender link, `get_review_capabilities(link.recipient, held_message)` for a reviewer link, empty when the recipient is deactivated, no longer entitled, or is the sender (R-14, FR-047, FR-049)
- [ ] T100 [US5] Create the logged-out view `zerver/views/held_message_email.py` and the route `held_message/email/<token>` in `zproject/urls.py`: GET renders one of the pages in the `contracts/email-actions.md` table and never writes; POST re-runs every check, validates `action` against the permitted set (the URL hint grants nothing), and calls the same `do_approve_held_message` / `do_reject_held_message` / `do_withdraw_held_message` as the queue with `route=EMAIL`, the link's recipient as actor and `expected_version` from the form, then sets `used_at`; CSRF protection on; realm subdomain enforced; rate-limited by IP with a new domain `held_message_email_link_by_ip` in `zproject/default_settings.py`; the four response headers on every response
- [ ] T101 [US5] Create the page template `templates/zerver/held_message_email_action.html` (confirmation, result and status variants; radio group of permitted actions with the hinted one selected; optional reason; hidden `expected_version`; "edited since the email" notice; attachments and uploaded images shown as names and sizes only; no third-party resources) with its styles in `web/styles/portico/` (FR-048, FR-052)
- [ ] T102 [US5] Delete a held message's `HeldMessageEmailLink` rows whenever its content is deleted (approval, withdrawal) in `zerver/actions/held_messages.py` (`data-model.md` §3 "Lifetime")
- [ ] T103 [P] [US5] Create the sender email templates `templates/zerver/emails/held_message_waiting.html`, `.txt` and `.subject.txt` (View and Withdraw buttons; content-free variant)
- [ ] T104 [P] [US5] Create the reviewer digest templates `templates/zerver/emails/held_messages_review_digest.html`, `.txt` and `.subject.txt` (subject "N messages waiting in #channel" / "in N channels"; per item channel, topic, sender, content, Approve / Reject / Open; content-free variant)
- [ ] T105 [US5] Add the email context builders for both emails, including the content-free decision from `realm.message_content_allowed_in_email_notifications` and the recipient's `message_content_in_email_notifications` (no link rows; buttons to `/#review-queue` or the conversation), in `zerver/lib/message_review_email.py` (R-14, FR-046)
- [ ] T106 [US5] Add the review-queue push notification (counts and channel names only, honouring `enable_review_queue_push_notifications`, legacy and E2EE formats) in `zerver/lib/push_notifications.py` and document its payload in `api_docs/mobile-notifications.md` (R-15 "Push", FR-044)
- [ ] T107 [US5] Add the sender waiting-email step and the reviewer digest and push step to `zerver/management/commands/process_held_messages.py` (R-15 steps 3 and 4), with the sending logic in `zerver/actions/held_messages.py`: once-only tracking with `HeldMessage.sender_email_sent`, the 10-minute limit with `UserProfile.last_review_digest_at`, "already told" tracking through `HeldMessageEmailLink` or `HeldMessageReviewerNotice`, recipients computed at send time, and a `--ignore-digest-interval` flag for manual testing
- [ ] T108 [US5] Add the two reviewer notification settings to the notification settings panels (personal and organization defaults) in `web/src/settings_notifications.ts`, `web/src/settings_config.ts` and the user-settings types in `web/src/state_data.ts`, shown only when the feature is enabled, with node tests in `web/tests/`
- [ ] T109 [P] [US5] Document acting from email and the notification settings in `starlight_help/src/content/docs/review-held-messages.mdx`, and the waiting email in `starlight_help/src/content/docs/messages-waiting-for-review.mdx`
- [ ] T110 [US5] Run quickstart.md "Scenario 5" (including repeated `curl` GETs of an Approve link leaving the item pending) and the `visual-test` skill for the email action page (confirm, result, already resolved, link no longer works; phone width) and both emails at `/emails`

**Checkpoint**: User Stories 1–5 work; reviewers can act from a phone without signing in

---

## Phase 8: User Story 6 - Automatic classifier (Priority: P3)

**Goal**: A channel (or the organization, by default) can name a classifier that receives each held message; approve and reject verdicts are applied automatically, review verdicts and failures leave the item for a human; requests cannot reach destinations the operator has not approved.

**Independent Test**: quickstart.md "Scenario 6": with the sample classifier, send one message of each kind and confirm each outcome; make it fail and confirm the item waits with the error shown; confirm internal addresses are refused without a request.

### Tests for User Story 6 (committed with the code they cover)

- [ ] T111 [P] [US6] Create `zerver/tests/test_message_review_classifier.py` with destination tests: `http` refused except for operator-listed hosts; URL credentials, over-long and host-less URLs refused; loopback, RFC 1918, link-local, cloud-metadata and non-global IP-literal URLs refused at save and at test with an explanation and no request (scenario 6.6); a hostname resolving to an internal address refused at request time; a 3xx answer is an error and is not followed; refused when the outgoing proxy is disabled unless `MESSAGE_REVIEW_CLASSIFIER_ALLOW_WITHOUT_PROXY` is set
- [ ] T112 [US6] Verdict tests in `zerver/tests/test_message_review_classifier.py`: request body and headers equal `contracts/classifier-webhook.md`; approve delivers and reject rejects, both recorded with route classifier and no actor (scenario 6.1); review stores verdict and reason for reviewers only (scenario 6.2); timeout, 4xx, non-JSON, unknown verdict and oversized body are final errors; connection error and 5xx get one retry 30 seconds later, then fail (scenario 6.3); an edit re-queues and a verdict for an older version is discarded (scenario 6.4); a verdict on a claimed item is shown and resolves nothing (scenario 6.8); a failed approval re-check leaves the item pending; no failure ever delivers or rejects (FR-040); the sender never sees classifier fields
- [ ] T113 [US6] Settings and Test-endpoint tests in `zerver/tests/test_message_review_classifier.py`, `zerver/tests/test_subs.py` and `zerver/tests/test_realm.py`: effective classifier for custom / off / inherit on public and private channels with and without confirmation (scenario 6.7, FR-037); classifier settings on a private channel need content access; URL and token returned only to channel administrators, effective mode to others; realm default only to organization administrators; audit entries hold scheme and host only; Test returns `ok`, status, duration and at most 2,000 characters as a string (scenario 6.5); Test rate limit per user; classifier URL and token cleared on import

### Implementation for User Story 6

- [ ] T114 [US6] Add the fields cited as `data-model.md` §5 `Stream.message_review_classifier_mode`, `Stream.message_review_classifier_url`, `Stream.message_review_classifier_token` and `Stream.message_review_classifier_inherit_confirmed` in `zerver/models/streams.py`, and as `data-model.md` §6 `Realm.message_review_default_classifier_url` and `Realm.message_review_default_classifier_token` in `zerver/models/realms.py`, with a migration in `zerver/migrations/`
- [ ] T115 [US6] Add the operator settings `MESSAGE_REVIEW_CLASSIFIER_INTERNAL_HOSTS` and `MESSAGE_REVIEW_CLASSIFIER_ALLOW_WITHOUT_PROXY` and the rate-limit rules for domain `message_review_classifier_test` in `zproject/default_settings.py`, set `MESSAGE_REVIEW_CLASSIFIER_INTERNAL_HOSTS = ["localhost"]` in `zproject/dev_settings.py`, and document both settings in `zproject/prod_settings_template.py`
- [ ] T116 [US6] Create `zerver/lib/message_review_classifier.py` with `validate_classifier_url` (the save-time and use-time rules of R-13 and `contracts/classifier-webhook.md` "Destination rules", including fail-closed without the proxy and the in-process global-address check used when no proxy is configured in development) and `get_effective_classifier(stream)` (FR-037)
- [ ] T117 [US6] Add the request function in `zerver/lib/message_review_classifier.py`: `OutgoingSession` with role `message_review_classifier`, 10-second timeout, `allow_redirects=False`, token header, body built per `contracts/classifier-webhook.md` "Request" (no sender name or email, no attachment contents or URLs), response read capped at 64 KiB and parsed into verdict and reason or an error, with the reason stored as defined for `data-model.md` §1 `HeldMessage.classifier_reason`
- [ ] T118 [US6] Accept `message_review_classifier_mode` and `message_review_classifier_url` in the channel create and update views in `zerver/views/streams.py` with an action in `zerver/actions/streams.py` (validation by T116; content access on private channels; token generated per configuration and shown once; `message_review_classifier_inherit_confirmed` set only by a change that passed the content-access check; `CHANNEL_REVIEW_SETTINGS_CHANGED` audit entry with scheme and host only), and add `message_review_classifier_mode`, the computed `message_review_effective_classifier` and, for channel administrators only, `message_review_classifier_url` to channel objects and `stream` events in `zerver/lib/streams.py`
- [ ] T119 [US6] Accept `message_review_default_classifier_url` on `PATCH /realm` for organization administrators in `zerver/views/realm.py` with an action in `zerver/actions/realm_settings.py` (audit event type `REALM_MESSAGE_REVIEW_CLASSIFIER_CHANGED` added in `zerver/models/realm_audit_logs.py`; `realm` update event sent to administrators only) and register state in `zerver/lib/events.py`
- [ ] T120 [US6] Create the queue worker `zerver/worker/message_review_classifier.py` (modelled on `zerver/worker/outgoing_webhooks.py`; events carry held message ID, version and attempt) and register its queue where queues are listed in `zproject/computed_settings.py` and the puppet queue configuration
- [ ] T121 [US6] Add `do_apply_classifier_result` in `zerver/actions/held_messages.py`: lock the row; discard when the version differs; store verdict, reason or error in the `classifier_*` fields of `data-model.md` §1 with a `CLASSIFIED` or `CLASSIFIER_FAILED` history entry and a `review_queue_item` `update`; resolve through `do_approve_held_message` / `do_reject_held_message` with `route=CLASSIFIER` and no actor only when the item is pending, at that version and has no effective claim; schedule the single retry with `HeldMessage.classifier_retry_at` for connection errors and 5xx (FR-039, FR-040)
- [ ] T122 [US6] Enqueue classification on commit from `do_hold_messages_for_review` and `do_edit_held_message` when `get_effective_classifier` returns one, in `zerver/actions/held_messages.py`, and add the retry re-enqueue step to `zerver/management/commands/process_held_messages.py` (R-15 step 2)
- [ ] T123 [US6] Add `POST /streams/{stream_id}/message_review_classifier/test` in `zerver/views/streams.py` and `POST /realm/message_review_classifier/test` in `zerver/views/realm.py`, with routes in `zproject/urls.py`: fixed sample payload with `"test": true` through the function of T117, response `{ok, status_code, duration_ms, body_preview}`, rate-limited per user (FR-043)
- [ ] T124 [US6] Clear `message_review_classifier_url` and token (channel and realm) on import in `zerver/lib/import_realm.py` (R-21)
- [ ] T125 [US6] Document the classifier parameters, fields, events and both Test endpoints in `zerver/openapi/zulip.yaml` with a changelog entry
- [ ] T126 [US6] Add the classifier controls to the Review section (mode, URL, one-time token display, Test button whose result is inserted as text and never as HTML, the always-visible "which classifier receives this channel's held messages" line, the explicit opt-in for private channels) in `web/templates/stream_settings/channel_review_settings.hbs`, `web/src/stream_edit.ts`, `web/src/stream_create.ts` and `web/src/stream_types.ts`; the organization default with its Test button in `web/src/settings_org.ts` and the organization settings template; the classifier verdict, reason or "Classifier failed" on queue items in `web/templates/review_queue_item.hbs`; node tests in `web/tests/stream_edit.test.cjs`, `web/tests/settings_org.test.cjs` and `web/tests/review_queue_data.test.cjs`
- [ ] T127 [P] [US6] Create the sample classifier `tools/message-review-test-classifier` (answers approve / reject / review for content containing "ok" / "spam" / anything else, fails on "boom", `--port` option) for manual and end-to-end tests
- [ ] T128 [P] [US6] Document for operators how to approve internal classifier destinations (outgoing proxy `allow_addresses` / `allow_ranges`, the two settings) in `docs/production/deployment.md`, and for administrators what a classifier receives and how answers are used in `starlight_help/src/content/docs/message-review.mdx` (FR-058, `contracts/classifier-webhook.md`)
- [ ] T129 [US6] Run quickstart.md "Scenario 6" and the `visual-test` skill for the classifier controls (each mode, Test success and failure, refused address) and queue items with a verdict and with a failure

**Checkpoint**: User Stories 1–6 work; clear cases are resolved automatically

---

## Phase 9: User Story 7 - Oversight, limits and rollout (Priority: P3)

**Goal**: Stale items expire, rejected content is deleted after retention, administrators have complete audit entries and usage statistics, new open organizations get a suggestion, and with the switch off nothing of the feature is visible.

**Independent Test**: quickstart.md "Scenario 7": resolve items by each route and confirm audit entries; advance time and confirm expiry and deletion; disable the feature and confirm today's behaviour.

### Tests for User Story 7 (committed with the code they cover)

- [ ] T130 [P] [US7] Expiry and retention tests in `zerver/tests/test_message_review_jobs.py`: a pending item older than the expiry setting becomes `EXPIRED` with reason "Expired", route system, and the sender is told (scenario 7.3); rejected and expired items older than the retention setting lose content, rendered content, topic, classifier reason, attachments and email links while the row and history remain (scenario 7.4); pending items still expire and are cleaned while the feature is off; items stay pending when review is turned off or the sender becomes exempt
- [ ] T131 [P] [US7] Audit tests in `zerver/tests/test_audit_log.py`: one entry per resolution by queue, email, classifier and system with item, action, actor and route (scenario 7.2), and no entry's `extra_data` contains message content, topic or a classifier URL path
- [ ] T132 [P] [US7] Feature-off tests in `zerver/tests/test_message_review.py`: with the server setting off or the realm flag off, sends are delivered as today with unchanged query counts, every held-message endpoint returns "Message review is not enabled", `/register` omits `held_messages` and `review_queue`, and review parameters on channels are refused (scenario 7.5)
- [ ] T133 [P] [US7] Statistics tests in `analytics/tests/test_counts.py` and `analytics/tests/test_stats_views.py`, and onboarding-step tests in `zerver/tests/test_onboarding_steps.py`

### Implementation for User Story 7

- [ ] T134 [US7] Add the settings `HELD_MESSAGE_EXPIRY_DAYS` (14) and `HELD_MESSAGE_REJECTED_RETENTION_DAYS` (30) in `zproject/default_settings.py`, the audit event type `HELD_MESSAGE_EXPIRED` in `zerver/models/realm_audit_logs.py`, and the expiry and retention steps in `zerver/management/commands/process_held_messages.py` with their logic in `zerver/actions/held_messages.py` (R-15 steps 5 and 6; expiry through `do_reject_held_message` with state `EXPIRED`; retention deletes attachments with the helper of T062 and the item's email links) (FR-034, FR-035)
- [ ] T135 [US7] Add an explicit held-content scrub step to `do_scrub_realm` in `zerver/actions/realm_settings.py` (R-21), with a test in `zerver/tests/test_realm.py`
- [ ] T136 [US7] Add the `LoggingCountStat`s `held_messages::day` and `held_messages_resolved::day` (subgroup `<outcome>:<route>`) in `analytics/lib/counts.py` and increment them with `do_increment_logging_stat` from the hold and resolution actions in `zerver/actions/held_messages.py` (R-21, FR-054)
- [ ] T137 [US7] Add chart data for held per day, approve/reject ratio, classifier share, email share and median time to resolution (computed from `HeldMessage.date_held` and `HeldMessage.resolved_at`) for organization administrators in `analytics/views/stats.py`, and the chart in `web/src/stats/stats.ts` with its template
- [ ] T138 [US7] Add the one-time notice `intro_message_review_banner` in `zerver/lib/onboarding_steps.py` and show it, dismissibly, to administrators in channel settings for the realm's default new-user channel when sign-up is open and the feature is enabled, in `web/src/onboarding_steps.ts` and `web/src/stream_edit.ts`; document the new step in `zerver/openapi/zulip.yaml` with a changelog entry (FR-056)
- [ ] T139 [P] [US7] Document expiry, retention, the audit log entries and the statistics in `starlight_help/src/content/docs/message-review.mdx`
- [ ] T140 [US7] Run quickstart.md "Scenario 7" and the `visual-test` skill for the statistics chart and the suggestion banner

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, end-to-end coverage and the final checks that span stories.

- [ ] T141 [P] Describe the held-message branch of the send path (evaluation at the end of `check_message`, diversion in `do_send_messages`, approval re-running `check_message`) in `docs/subsystems/sending-messages.md`
- [ ] T142 [P] Cross-link the three help articles from the related existing articles (channel permissions, moderation, notification settings) under `starlight_help/src/content/docs/` and check them against `docs/documentation/helpcenter.md`
- [ ] T143 Add the Puppeteer test `web/e2e-tests/message-review.test.ts`: configure review, hold as a guest, approve from the queue, reject with a reason, edit and withdraw as the sender
- [ ] T144 Extend `zerver/tests/test_message_review_visibility.py` to the surfaces added after User Story 1 (claim and hand-off events, sender and reviewer emails and push, classifier events, statistics endpoint, `GET /held_messages/claims`) so SC-002 is asserted for the complete feature
- [ ] T145 Run `./tools/test-backend --coverage` on the modules listed in quickstart.md "Automated checks" and bring every new file under `zerver/` to full coverage (use the `fix-backend-coverage` skill for gaps); run `./tools/test-js-with-node --coverage` (use the `debug-node-coverage` skill for gaps)
- [ ] T146 Verify the performance goals of plan.md with tests: no added query on send when the policy is off and one cached lookup otherwise in `zerver/tests/test_message_send.py`; the queue with 1,000 pending items opens with a constant query count in `zerver/tests/test_message_review_queue.py` (SC-011)
- [ ] T147 Run the complete quickstart.md ("Automated checks", scenarios 1–7 and "Visual checks", including dark theme and a right-to-left or long-string language), `./tools/lint`, `./tools/test-migrations` and `./tools/test-api`
- [ ] T148 Verify the commit series against `AGENTS.md` "Commit Discipline" (each commit passes lint and tests and is deployable alone; prep refactors and migrations separate; no fix-up commits) using the `git-rebase` skill where needed, then run the `/self-review` skill
- [ ] T149 List the ten decisions of research.md R-22 and gate G9 of plan.md for maintainer review in the pull request description drafted with the `/pr-description` skill (title prefixed `[ai]`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 → T003 → T004, T005.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational only.
- **US2 (Phase 4)**: Depends on US1 (it edits and withdraws items that US1 creates, and extends files US1 creates).
- **US3 (Phase 5)**: Depends on US1. Independent of US2, except that the sender's "In review" label UI is in US2 (T065).
- **US4 (Phase 6)**: Depends on US1. Its hand-off exclusion test needs US3; without US3 that one case is not reachable.
- **US5 (Phase 7)**: Depends on US1; on US2 for Withdraw from the sender link (T062); on US3 for the periodic command (T079) and the "claimed by someone else" page; on US4 only for the optional approve & trust action on the page.
- **US6 (Phase 8)**: Depends on US1; on US2 for re-classification after edits (T061); on US3 for the periodic command (T079) and the claimed-item rule.
- **US7 (Phase 9)**: Depends on US1; on US3 for the periodic command (T079); retention of email links needs US5; classifier/email statistics subgroups need US5 and US6 to have data.
- **Polish (Phase 10)**: Depends on all stories that are being shipped.

### User Story Dependency Graph

```text
Setup ─► Foundational ─► US1 (MVP) ─┬─► US2 ─┬───────────────► US5 ─┐
                                    │        └─► (edits) ─► US6 ────┤
                                    ├─► US3 ─┬─► US5, US6, US7 ─────┼─► Polish
                                    │        └─► US4 (hand-off case)┤
                                    └─► US4 ────────────────────────┘
```

Recommended order for one developer: Setup → Foundational → US1 → US2 → US3 → US4 → US5 → US6 → US7 → Polish (the plan's "Implementation sequence").

### Within Each User Story

- Test tasks are written with, and committed with, the implementation they cover.
- Models and migrations → `zerver/lib/` helpers → `zerver/actions/` → `zerver/views/` and `zproject/urls.py` → events and `/register` → `zerver/openapi/zulip.yaml` and changelog → web app → help center → validation task.
- Tasks that touch the same file (`zerver/actions/held_messages.py`, `zerver/lib/message_review.py`, `zerver/views/held_messages.py`, `zerver/openapi/zulip.yaml`, `web/src/review_queue_overlay_ui.ts`) are sequential in ID order and are never marked [P] against each other.

### Parallel Opportunities

- Phase 2: T007 beside T006; T013 beside T014; T019 and T020 after T018.
- US1: the five test tasks T026–T030 are in different files; T046 and T050 (web data modules) beside the server work once T044 is settled; T054, T055, T056 beside T051–T053.
- US3: T070 and T072 (different test files), T080, T083 and T084 beside the main sequence; T071 follows T070 in the same file.
- US5: T103 and T104 (templates) beside T099–T102; T094–T096 are separate files.
- US6: T111–T113 share one new test file and are sequential; T127 and T128 beside everything.
- After US3, different developers can take US4, US5, US6 and US7 in parallel, coordinating edits to the shared files named above.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, each in its own file:
Task: "T026 Send-route tests in zerver/tests/test_message_review.py"
Task: "T027 Decision tests in zerver/tests/test_message_review_queue.py"
Task: "T028 SC-002 suite in zerver/tests/test_message_review_visibility.py"
Task: "T029 FR-017 tests in zerver/tests/test_message_edit.py"

# Web data modules, once the register fields and events of T044 are fixed:
Task: "T046 Types and schemas in web/src/stream_types.ts, web/src/state_data.ts, web/src/server_event_types.ts"
Task: "T050 Reviewer state in web/src/review_queue_data.ts"

# Documentation beside the web work:
Task: "T056 Help article starlight_help/src/content/docs/message-review.mdx"
```

## Parallel Example: User Story 5

```bash
Task: "T103 Sender email templates templates/zerver/emails/held_message_waiting.*"
Task: "T104 Digest templates templates/zerver/emails/held_messages_review_digest.*"
Task: "T094 Link tests in zerver/tests/test_message_review_email_actions.py"
Task: "T096 Settings tests in zerver/tests/test_settings.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (rollout switch).
2. Complete Phase 2: Foundational (channel settings, tables, the hold predicate and the access path).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: quickstart.md "Scenario 1" and `zerver.tests.test_message_review_visibility`.
5. The MVP can be enabled for a design-partner organization with `change_realm_message_review`; everywhere else nothing changes.

### Incremental Delivery

1. Setup + Foundational → channels can be configured; nothing is held.
2. US1 → hold, approve, reject (MVP).
3. US2 → senders can edit and withdraw; cap.
4. US3 → claims, hand-off, bulk; the periodic job exists.
5. US4 → Approve & trust.
6. US5 → email and push.
7. US6 → classifier.
8. US7 → expiry, retention, statistics, onboarding; then Polish.

Each step leaves the feature off by default and complete as far as it goes.

### Parallel Team Strategy

1. The team completes Setup, Foundational and US1 together (they share the send path and the new core files).
2. Then: Developer A — US2 followed by US5; Developer B — US3 followed by US7; Developer C — US4, then US6 once T061 and T079 exist.
3. The security-sensitive pieces (T022, T038, T069, T088, T099–T100, T116–T117) get a second reviewer before merge (plan.md gate G9).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps a task to its user story for traceability.
- A task is not necessarily one commit: follow `AGENTS.md` "Commit Discipline" — code, tests and API documentation for one coherent change go in one commit; refactors, moves and migrations that can stand alone go in their own.
- Stop at any checkpoint to validate the story on its own.
- If a task needs a design or UX decision that the design documents do not make, do not decide silently: record it beside research.md R-22 for maintainers.

### Decisions made while generating these tasks

Nobody was available to consult; these choices were made here and should be reviewed with the plan.

1. **Tests are included**, although the Spec Kit default is to leave them out, because plan.md (gate G4 and "Security design summary") and `AGENTS.md` require them. They are committed with the code rather than written first to fail, since Zulip requires every commit to pass.
2. **Migrations are split by user story** along plan.md "Implementation sequence" rather than exactly as the five steps of `data-model.md` §12: `Stream.trusted_senders_group` arrives with US4 (T087), the user settings and the two email models with US5 (T097, T098), and the classifier columns on `Stream` and `Realm` with US6 (T114). `HeldMessage` is created once with all its columns (T016), including claim and classifier columns that later stories start using, so the new table is not migrated repeatedly. The order of §12 is kept; only the grouping differs.
3. **Channel review settings (policy and the two groups) are in Foundational**, not in US1, because the hold predicate that every story uses reads them. Their web UI is in US1 (T047).
4. **The sender's "waiting for review" email (spec scenario 2.5, FR-015) is built in US5** (T103, T105, T107), because its View and Withdraw buttons need the email-link model and page, which plan.md places in step 8. US2 is complete without it except for that scenario.
5. **The periodic command is created in US3** (T079) with only the claim-lapse step, and each later story adds its own steps (US5 emails, US6 classifier retry, US7 expiry and retention), so no step exists before the code it drives.
6. **The pending-item cap is in US2** (T060), following plan.md step 4 and spec scenario 2.7. Until then the feature is behind the rollout switch.
7. **Error codes, audit event types and server settings are added by the task that first uses them**, not all at once, so that no commit adds unused code.
8. **The Spec Kit constitution is still the unfilled template**, so no constitution gates were applied; the binding rules used are `AGENTS.md` and `.claude/rules/`, as in plan.md.
