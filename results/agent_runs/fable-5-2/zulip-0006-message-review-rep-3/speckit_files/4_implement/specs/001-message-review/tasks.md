---

description: "Task list for implementing Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Constitution Check takes its gates from `AGENTS.md`, which requires tests in the same commit as the code they cover and complete backend coverage for new files; plan.md and quickstart.md name the test files. Tests are therefore not written first as a separate step: each test task belongs to the same commit as the implementation tasks it names.

**Organization**: Tasks are grouped by user story. Within a story they follow plan.md's "Implementation sequence", so that nothing can be held before it can be decided.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Every task names the files it changes

## Path Conventions

Paths are relative to the repository root. Server code is in `zerver/`, `zproject/`, `analytics/`, `templates/`, `puppet/`; the web app in `web/`; documentation in `api_docs/`, `starlight_help/`, `docs/`. Design documents are cited as `research.md` R1 to R13, `data-model.md` `Entity.field`, and `contracts/<file>.md`.

## Rules for every task

- Follow `AGENTS.md` and the files under `.claude/rules/` that apply to the files being edited.
- Field constraints are defined in `data-model.md` and are not repeated here. A task that names `Entity.field` implements that field exactly as defined there.
- Every API change in `zerver/openapi/zulip.yaml` gets a changelog entry made with `tools/create-api-changelog` in `api_docs/unmerged.d/` (`.claude/rules/api-changelog.md`); new endpoints are added to `api_docs/sidebar_index.md`.
- Every user-facing string is translatable.
- Every web task is checked with the `visual-test` skill and `.claude/rules/ui-testing.md` (light and dark theme, narrow widths, long names, long content, a non-English language, empty states).
- Before each commit: `./tools/lint` on the changed files and the test commands listed in quickstart.md, "Automated checks", for the area.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A working environment and the reading that `AGENTS.md` requires before code is written. No new dependency or directory is needed (plan.md, "Structure Decision").

- [X] T001 Confirm the development environment is provisioned (`./tools/provision` if a tool reports it outdated; never `--skip-provision-check`) and that the baseline passes: `./tools/test-backend zerver.tests.test_message_send zerver.tests.test_subs zerver.tests.test_events` and `./tools/test-js-with-node`
- [X] T002 [P] Read `docs/subsystems/sending-messages.md`, `docs/subsystems/events-system.md`, `docs/subsystems/schema-migrations.md`, `docs/subsystems/database-concurrency.md`, `docs/processes/api-design.md` and `.claude/rules/api-changelog.md`, together with the code that research.md R2, R5, R7 and R10 name (`check_message` and `do_send_messages` in `zerver/actions/message_send.py`, `update_stream_backend` in `zerver/views/streams.py`, `zerver/lib/attachments.py`, the `scheduled_messages` handling in `zerver/lib/events.py`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan step 1, "Settings and models, inert": the organization switch, the channel review settings with their API, the tables, the error codes. Nothing evaluates the policy yet, so behaviour does not change.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Organization switch (FR-053)

- [X] T003 Add `data-model.md` `Realm.message_review_enabled` to `zerver/models/realms.py` with a migration in `zerver/migrations/` (next number after `0818`)
- [X] T004 Add `do_change_realm_message_review_enabled` to `zerver/actions/realm_settings.py` (audit log entry and `realm` update event, as other realm properties) and expose the value read-only as `realm_message_review_enabled` in `zerver/lib/events.py`, `zerver/lib/event_schema.py`, `zerver/lib/event_types.py` and `zerver/openapi/zulip.yaml`; it must not be accepted by `PATCH /realm` in `zerver/views/realm.py` (research.md R12); read it in the web app in `web/src/state_data.ts` and `web/src/server_events_dispatch.js`
- [X] T005 Tests for T003 and T004 in `zerver/tests/test_realm.py` (action, audit entry, `PATCH /realm` refuses the property) and `zerver/tests/test_events.py`

### Channel review settings, server side (FR-001 to FR-005)

- [X] T006 Add `StreamReviewPolicyEnum` and `data-model.md` `Stream.review_policy`, `Stream.can_review_messages_group` and `Stream.can_skip_message_review_group` to `zerver/models/streams.py`: entries in `Stream.stream_permission_group_settings` with the `allow_*` values of research.md R5, both groups in `stream_permission_group_settings_requiring_content_access`, the review group in `stream_permission_group_settings_granting_metadata_access`; migrations in `zerver/migrations/` in the three steps `data-model.md` gives for `Stream` (nullable, backfill with the realm's Nobody group, non-null)
- [X] T007 Include the three settings in channel objects and creation defaults in `zerver/lib/streams.py` (`stream_to_dict` and channel creation), `zerver/lib/subscription_info.py`, `zerver/lib/types.py` and `zerver/lib/event_schema.py` / `zerver/lib/event_types.py` (depends on T006)
- [X] T008 Accept `review_policy` and the two groups in `update_stream_backend` and the two groups at channel creation in `zerver/views/streams.py`, with `do_change_stream_review_policy` in `zerver/actions/streams.py` following the `topics_policy` pattern (`CHANNEL_PROPERTY_CHANGED` audit entry with old and new value, `stream` update event). Enforce the rules of `data-model.md` `Stream` and contracts/rest-api.md "`PATCH /streams/{stream_id}`": content access required for all three (FR-002), refused while `Realm.message_review_enabled` is false, policy other than `off` with review group Nobody refused in either order and when both arrive in one request (FR-004) (depends on T004, T007)
- [X] T009 Document the three channel properties in `zerver/openapi/zulip.yaml` (channel objects, `PATCH /streams/{stream_id}`, `POST /users/me/subscriptions`, `stream` events, `POST /register`) with a changelog entry in `api_docs/unmerged.d/`, and store them in the web app in `web/src/stream_types.ts` and `web/src/stream_events.ts` (depends on T008)
- [X] T010 Tests for T006 to T009 in `zerver/tests/test_subs.py` (who may change each setting; "Channel content access is required." for an administrator without content access on a private channel; Nobody rule; Everyone refused as review group; refused while review is off for the organization; audit entries with old and new values), `zerver/tests/test_events.py`, and `./tools/test-migrations`

### Tables, audit types, error codes, export

- [X] T011 Create `zerver/models/held_messages.py` with `HeldMessage`, `HeldMessageEvent` and `ChannelTrustedSender`, export them from `zerver/models/__init__.py`, and add one migration in `zerver/migrations/`. Fields, enum values, `on_delete` rules, defaults, length limits, uniqueness and indexes are those of `data-model.md`: `HeldMessage.id`, `HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.sender`, `HeldMessage.review_subject`, `HeldMessage.sending_client`, `HeldMessage.topic_name`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.widget_content`, `HeldMessage.has_attachment`, `HeldMessage.mentions_users`, `HeldMessage.date_sent`, `HeldMessage.position_message_id`, `HeldMessage.version`, `HeldMessage.state`, `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_expires_at`, `HeldMessage.claim_is_handoff`, `HeldMessage.handoff_note`, `HeldMessage.classifier_status`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_version`, `HeldMessage.classifier_retry_at`, `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolved_via`, `HeldMessage.resolution_reason`, `HeldMessage.delivered_message_id`, `HeldMessage.sender_email_sent` and the indexes listed under `HeldMessage`; `HeldMessageEvent.held_message`, `HeldMessageEvent.event_type`, `HeldMessageEvent.actor`, `HeldMessageEvent.event_time`, `HeldMessageEvent.extra_data`; `ChannelTrustedSender.realm`, `ChannelTrustedSender.stream`, `ChannelTrustedSender.user`, `ChannelTrustedSender.added_by`, `ChannelTrustedSender.date_added` with the unique constraint on `(stream, user)`
- [X] T012 Add `data-model.md` `Attachment.held_messages` to `zerver/models/messages.py` in the same migration as T011, and make `get_old_unclaimed_attachments` in `zerver/lib/attachments.py` also require `held_messages=None` (research.md R7) (depends on T011)
- [X] T013 [P] Add the `AuditLogEventType` values `CHANNEL_HELD_MESSAGE_RESOLVED`, `CHANNEL_TRUSTED_SENDER_ADDED` and `CHANNEL_TRUSTED_SENDER_REMOVED` of `data-model.md` `RealmAuditLog` to `zerver/models/realm_audit_logs.py`
- [X] T014 [P] Add the error codes `HELD_MESSAGE_VERSION_MISMATCH`, `HELD_MESSAGE_ALREADY_RESOLVED`, `HELD_MESSAGE_CLAIMED` and `HELD_MESSAGE_LIMIT_REACHED` with their exception classes and extra fields (contracts/rest-api.md, "New error codes") to `zerver/lib/exceptions.py`
- [X] T015 Register the new tables in `zerver/lib/export.py` (research.md R12): `HeldMessage`, `HeldMessageEvent` and the `Attachment.held_messages` join table in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES`, `held_messages` emptied in exported attachment rows as for `scheduled_messages`; `ChannelTrustedSender` and the new `Stream` columns exported with the channel and re-mapped in `zerver/lib/import_realm.py` (see Decisions, D3) (depends on T011, T012)
- [X] T016 Tests for T011 to T015 in `zerver/tests/test_import_export.py` (a pending held message and its attachment link are in no export; trusted senders and review settings survive export and import) and `zerver/tests/test_upload.py` (an attachment linked only to a held message is not an old unclaimed attachment)

**Checkpoint**: Review settings can be stored and read through the API by people entitled to change them; no message is held.

---

## Phase 3: User Story 1 - Hold messages and decide on them (Priority: P1) 🎯 MVP

**Goal**: A message from a sender the channel's policy covers is stored as a held message that only its sender and the channel's reviewers can see; a reviewer approves it into an ordinary message or rejects it with a reason. No sending route goes around review.

**Independent Test**: quickstart.md scenarios 1 and 8. Turn on review for a channel, send as a user the policy covers, confirm that no other user can find the message or its file anywhere, approve it as a reviewer and confirm delivery with notifications at that moment; repeat with a rejection.

### Access, serialization and events (plan step 2)

- [X] T017 [US1] Create `zerver/lib/message_review.py` with `get_review_hold_decision(sender, stream, review_subject)` and the review-subject resolution for bots and channel email addresses exactly as research.md R2, "Who is evaluated", including the fail-closed rule for ownerless bots and the lookup of `ChannelTrustedSender`; no query when `Stream.review_policy` is `off` (plan.md, Performance Goals)
- [X] T018 [US1] Add `access_held_message(user, held_message_id, for_action)` to `zerver/lib/message_review.py` as the only way to obtain a `HeldMessage`, implementing the rows "sender-side principal", "member of the channel's review group" and "anyone else" of the table in research.md R6 with the single "Invalid held message ID" error for missing, other-organization and not-visible rows; add the helpers that compute a channel's active reviewers and the channels a user reviews, and a helper that says whether a claim is in force (expired claims and claims of reviewers who left the group count as absent, R6 "Claims") (depends on T017)
- [X] T019 [US1] Add the two serializations of contracts/rest-api.md, "Held message object", to `zerver/lib/message_review.py`: sender view (never reviewer identity, hand-off note, classifier data or history) and reviewer view with `history` from `HeldMessageEvent`; bulk-load so that 1,000 items take a bounded number of queries (depends on T018)
- [X] T020 [US1] Add `held_messages` to the `POST /register` state and the `held_message` event (`add`, `update`, `remove`) to `zerver/lib/events.py`, `zerver/lib/event_types.py` and `zerver/lib/event_schema.py` as contracts/events.md specifies, with a send helper in the new file `zerver/actions/held_messages.py` that computes recipients at send time (sender view to the sender-side principal, reviewer view to active reviewers) (depends on T019)
- [X] T021 [US1] Maintain `Attachment.held_messages` in `do_claim_attachments` in `zerver/actions/uploads.py` under the existing "sender must have access" rule, and let `validate_attachment_request` in `zerver/lib/attachments.py` grant access through a held message only to users who pass `access_held_message` for viewing (research.md R7) (depends on T018)

### Actions (plan step 2)

- [X] T022 [US1] Add `do_hold_message` to `zerver/actions/held_messages.py`: creates a `HeldMessage` from a `SendMessageRequest` that passed `check_message` under the validation rules of `data-model.md` `HeldMessage` (channel messages only, `review_subject`, `position_message_id`, `mentions_users`, rendering without side effects or link previews, pending limit `MAX_PENDING_HELD_MESSAGES_PER_USER` added to `zproject/default_settings.py` with error `HELD_MESSAGE_LIMIT_REACHED`), links attachments, writes the `CREATED` history row and sends the `add` event (depends on T020, T021)
- [X] T023 [US1] Add `do_approve_held_message(held_message, acting_user, expected_version, via)` to `zerver/actions/held_messages.py` following research.md R3 and R6 "Concurrency": durable transaction with the row locked; then state, version (`HELD_MESSAGE_VERSION_MISMATCH` with the current item), claim rule (`HELD_MESSAGE_CLAIMED`), FR-030 (not the sender, the sender's bot owner or the review subject), sender active; delivery through `check_message(..., forged=True, forged_timestamp=<date_sent>, review_approved=True)` and `do_send_messages`; then resolution fields of `data-model.md` `HeldMessage` (`state`, `resolved_at`, `resolved_by`, `resolved_via`, `delivered_message_id`), content emptied, held attachment link removed, history row, `CHANNEL_HELD_MESSAGE_RESOLVED` audit entry without content (contracts/events.md, "Audit log"), `remove` events with `outcome` and, for the sender, `message_id` (depends on T022, T027)
- [X] T024 [US1] Add `do_reject_held_message(held_message, acting_user, expected_version, reason, via)` to `zerver/actions/held_messages.py` with the same locking and checks except the approval-only ones; it records `data-model.md` `HeldMessage.resolution_reason`, keeps content for retention, sends the Notification Bot notice of contracts/events.md ("was not approved", reason, no reviewer name, no content; to a bot's owner for bots), audit entry and `remove` events. Add the system variant used for a deactivated sender or archived channel, which sends no notice (research.md R12) (depends on T022)
- [X] T025 [US1] Send `remove` and `add` events when the audience of pending items changes without the items changing (research.md R10): review group setting changed in `zerver/actions/streams.py`, group membership or subgroup changes in `zerver/actions/user_groups.py`, role change and deactivation in `zerver/actions/users.py`; compute the difference only for channels that have pending items (depends on T020)
- [X] T026 [US1] Close pending items without delivery when their sender is deactivated (`zerver/actions/users.py`) or their channel is archived (`zerver/actions/streams.py`), using the system rejection of T024 (depends on T024)

### Hold in the send path (plan step 3)

- [X] T027 [US1] Prep change with no behaviour change in `zerver/actions/message_send.py`: add `review_hold` to `SendMessageRequest`, the keyword-only `review_approved` argument to `check_message`, and the fail-closed guard in `do_send_messages` that raises when a request carries a hold decision and did not come from the approval path (research.md R2, items 1, 2 and 4). The policy is not yet evaluated, so the guard never triggers
- [X] T028 [US1] Evaluate `get_review_hold_decision` in `check_message` in `zerver/actions/message_send.py` after every existing posting check (FR-008) and for channel messages only, and add `do_send_or_hold_message` returning `SentMessageResult | HeldMessageResult` to `zerver/actions/held_messages.py` (research.md R2, item 3) (depends on T017, T022, T027)
- [X] T029 [US1] Use `do_send_or_hold_message` in `zerver/views/message_send.py` and add the `allow_held_message` parameter with the four responses of contracts/rest-api.md "`POST /messages`", including the Notification Bot "waiting for review" notice whose ID is returned as `id` when the parameter is absent (research.md R4); document parameter and responses in `zerver/openapi/zulip.yaml` with a changelog entry in `api_docs/unmerged.d/` (depends on T028)
- [X] T030 [P] [US1] Make delivery of scheduled messages hold-aware in `zerver/actions/scheduled_messages.py`: a scheduled message that comes due and should be held becomes a held message and the scheduled message counts as delivered (depends on T028)
- [X] T031 [P] [US1] Make the email gateway hold-aware in `zerver/lib/email_mirror.py`: channel email addresses use `ChannelEmailAddress.creator` as review subject, replies to missed-message emails use the replying user (research.md R2) (depends on T028)
- [X] T032 [P] [US1] Make bot routes hold-aware in `zerver/lib/webhooks/common.py` (incoming webhooks return their usual success response), `zerver/lib/outgoing_webhook.py` and `zerver/lib/bot_lib.py`, with the bot's owner as review subject; resolve every remaining mypy error caused by the union return type (for example `zerver/actions/reminders.py`) (depends on T028)
- [X] T033 [US1] Refuse, for a user whose new messages to the channel would be held, the routes of FR-034 and research.md R2 "Other ways to put text in front of a channel": in `check_update_message` in `zerver/actions/message_edit.py` content edits of delivered messages there, topic renames there (resolving and unresolving stay allowed) and moves of messages or topics into that channel; in `zerver/views/submessage.py` every submessage type that is not on an allowlist of text-free types (depends on T017)

### REST endpoints and periodic job (plan steps 2 and 4)

- [X] T034 [US1] Create `zerver/views/held_messages.py` with `GET /held_messages` (including `include_resolved`), `GET /held_messages/{held_message_id}` and `POST /held_messages/{held_message_id}/resolve` for `approve` and `reject` with required `version` and optional `reason`, per contracts/rest-api.md; register them in `zproject/urls.py`; document them and the held message object, the `held_message` event and `held_messages` in `POST /register` in `zerver/openapi/zulip.yaml`, with `api_docs/sidebar_index.md` and a changelog entry in `api_docs/unmerged.d/` (depends on T023, T024)
- [X] T035 [US1] Create the management command `zerver/management/commands/process_held_messages.py` (with `--once`, quickstart.md) that rejects pending items older than `HELD_MESSAGE_EXPIRY_DAYS` (14) with the reason "Expired" and the notice of contracts/events.md, and after `HELD_MESSAGE_RETENTION_DAYS` (30) removes content, topic, attachment links and the rows of rejected and expired items and the rows of approved and withdrawn ones (FR-037, FR-038, research.md R11); add both settings to `zproject/default_settings.py`; run it like `deliver_scheduled_messages` in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `scripts/stop-server`, `scripts/restart-server` and `tools/run-dev` (depends on T024)

### Tests for User Story 1 (same commits as the code they cover)

- [X] T036 [US1] Create `zerver/tests/test_message_review.py` with the hold-decision matrix for T017: every policy against guest, provisional member, full member, moderator, administrator, reviewer, skip-review group member, trusted sender, bot with each kind of owner, ownerless bot, system bot, organization switch off; query count unchanged for policy `off`
- [X] T037 [US1] Add to `zerver/tests/test_message_review.py` the confidentiality tests for T018 to T022 (SC-002, SC-003): as a member who is neither sender nor reviewer, and as an organization administrator outside the review group, the held message is absent from `GET /messages` (including search), unread and recent-conversation data in `POST /register`, digests, and `GET /held_messages`; `GET /held_messages/{id}`, `resolve` and the attachment URL answer exactly as for an identifier that does not exist; no `UserMessage`, notification or event reaches anyone else, also when the content has user, group and wildcard mentions and alert words
- [X] T038 [US1] Add to `zerver/tests/test_message_review.py` the resolution tests for T023 to T026 and T034: approval delivers from the sender with the original `date_sent` and notifies at that moment; rejection notice content; version mismatch; already resolved; two simultaneous decisions; no approval of one's own, one's bot's or one's emailed-in message; approval refused when the sender is deactivated, lost permission to post or the channel is archived; items closed on deactivation and archiving; audit entries without content; audience-change events
- [X] T039 [P] [US1] Tests for T027 to T029 in `zerver/tests/test_message_send.py`: guard refuses a held request from a route that is not hold-aware; posting refusals are unchanged and create nothing (FR-008); direct messages are never held; both `allow_held_message` responses; pending limit
- [X] T040 [P] [US1] Tests for T030 to T033 in `zerver/tests/test_scheduled_messages.py`, `zerver/tests/test_email_mirror.py`, `zerver/tests/test_webhooks_common.py`, `zerver/tests/test_embedded_bot_system.py`, `zerver/tests/test_message_edit.py` and `zerver/tests/test_submessage.py`, one per route of quickstart.md scenario 8
- [X] T041 [P] [US1] Tests for T020, T021 and T035 in `zerver/tests/test_events.py` (state after events equals a fresh register, both views), `zerver/tests/test_upload.py` (attachment access for sender and reviewer only; file of a rejected message stays unreachable and is deleted after retention) and `zerver/tests/test_management_commands.py` (expiry and purge)

### Web app (plan step 5, the part User Story 1 needs)

- [X] T042 [US1] Create `web/src/held_messages.ts` (store of both views, lookup, count of items the user may review) fed from `web/src/state_data.ts` and from `held_message` events in `web/src/server_events_dispatch.js` and `web/src/server_event_types.ts`
- [X] T043 [US1] Send `allow_held_message=true` and handle a held response in `web/src/transmit.ts`, `web/src/echo.ts` and `web/src/compose.ts`: the locally echoed message becomes the sender's held message instead of failing, and `HELD_MESSAGE_LIMIT_REACHED` is shown as a compose error (depends on T042)
- [X] T044 [US1] Render the sender's own held messages in the feed at `position_message_id` with the label **Waiting for review** in `web/src/message_list_view.ts`, the message row template under `web/templates/` and `web/styles/message_row.css`; on a `remove` event drop the row (approval delivers the real message through the ordinary `message` event) (depends on T043)
- [X] T045 [US1] Create the review queue overlay at `#review` in `web/src/review_queue_ui.ts`, `web/templates/review_queue_overlay.hbs`, `web/templates/review_queue_item.hbs` and a new `web/styles/review_queue.css`: items oldest first with channel, topic, sender, time, rendered content with attachments and a "mentions people" marker; **Approve**, and **Reject** with an optional reason; a version-mismatch or already-resolved answer refreshes the item and says why; live updates from the store; empty state (depends on T042)
- [X] T046 [US1] Add the review queue entry with live count to the left sidebar for users who review at least one channel, and the route, in `web/src/left_sidebar_navigation_area.ts`, `web/templates/left_sidebar.hbs`, `web/src/hashchange.ts`, `web/src/hash_parser.ts` and `web/src/overlays.ts` (depends on T045)
- [X] T047 [US1] Node tests in the new `web/tests/held_messages.test.cjs` and updates to `web/tests/dispatch.test.cjs` and `web/tests/echo.test.cjs`; then check T043 to T046 with the `visual-test` skill

**Checkpoint**: quickstart.md scenarios 1 and 8 pass. The feature works end to end for organizations that have it switched on, with settings applied through the API.

---

## Phase 4: User Story 2 - Sender edits, withdraws and follows progress (Priority: P2)

**Goal**: The sender of a pending message can change its content, topic and attachments, withdraw it and get the text back, and sees **In review** while a reviewer holds it.

**Independent Test**: quickstart.md scenario 2, steps 1 to 3 (step 4 needs claiming from User Story 3 or a claim set directly in a test; step 5 is delivered with User Story 6, see Decisions, D1).

### Implementation for User Story 2

- [X] T048 [US2] Add `do_edit_held_message` to `zerver/actions/held_messages.py`: sender-side principal and pending only; validated by running `check_message` again for the same channel (`data-model.md` `HeldMessage` validation rules); increments `data-model.md` `HeldMessage.version`; re-renders, recomputes `mentions_users`, re-links attachments under the T021 rule; `EDITED` history row; `update` events in both views
- [X] T049 [US2] Add `do_withdraw_held_message` to `zerver/actions/held_messages.py`: sender-side principal and pending only; state `WITHDRAWN`, content deleted and attachment links removed at once, history row, audit entry with `via: sender`, `remove` events; returns content and topic to the caller (FR-012)
- [X] T050 [US2] Add `PATCH /held_messages/{held_message_id}` and `DELETE /held_messages/{held_message_id}` to `zerver/views/held_messages.py` and `zproject/urls.py` per contracts/rest-api.md, documented in `zerver/openapi/zulip.yaml`, `api_docs/sidebar_index.md` and `api_docs/unmerged.d/` (depends on T048, T049)
- [X] T051 [US2] Tests in `zerver/tests/test_message_review.py` and `zerver/tests/test_events.py`: only the sender-side principal may edit or withdraw; the channel cannot be changed; an edit that the sender could not post is refused; a reviewer's decision with the earlier version is refused and a second one succeeds; a withdrawn item cannot be resolved and its file is unreachable; sender-view events never name the reviewer
- [X] T052 [US2] Sender actions on a held row in `web/src/message_list_view.ts`, `web/src/message_edit.ts` and `web/src/held_messages.ts`: edit content and topic through `PATCH /held_messages/{id}`; **Withdraw** through `DELETE`, putting the returned text and topic back in the compose box (`web/src/compose.ts`) without saving a draft (depends on T050)
- [X] T053 [US2] Show **In review** instead of **Waiting for review** from `review_state` on `update` events in `web/src/message_list_view.ts`, and update open review queue items in place on `update` events in `web/src/review_queue_ui.ts`
- [X] T054 [US2] Node tests in `web/tests/held_messages.test.cjs`; check T052 and T053 with the `visual-test` skill

**Checkpoint**: Senders can correct and withdraw waiting messages; reviewers always decide on the version they see.

---

## Phase 5: User Story 3 - Review as a team (Priority: P2)

**Goal**: Reviewers claim items, release them, hand them to an eligible colleague with a note, and approve or reject up to 50 at once; claims lapse after 30 minutes; an organization administrator can release a claim without seeing the message.

**Independent Test**: quickstart.md scenario 3.

### Implementation for User Story 3

- [X] T055 [US3] Add `do_claim_held_message` and `do_release_held_message_claim` to `zerver/actions/held_messages.py` using `data-model.md` `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_expires_at` and `HeldMessage.claim_is_handoff`: claim only by a member of the item's own channel's review group (FR-023) who is not the sender, the sender's bot owner or the review subject; duration `HELD_MESSAGE_CLAIM_DURATION_MINUTES` (30) added to `zproject/default_settings.py`, pushed forward by each action of the claimer; release by the claimer or an organization administrator; history rows; `update` events (the sender's view changes `review_state` only)
- [X] T056 [US3] Add `do_hand_off_held_message` to `zerver/actions/held_messages.py` with `data-model.md` `HeldMessage.handoff_note`: caller holds the claim; recipient eligibility of FR-026 and research.md R6, refused with one generic error; `HANDED_OFF` history row with recipient and note; `add` event to a recipient who gains access (depends on T055)
- [X] T057 [US3] Extend `access_held_message` in `zerver/lib/message_review.py` with the rows "holder of an active hand-off claim" (view, approve, reject, release, hand on; eligibility re-checked on every action; no trust) and "organization administrator outside the review group" (release only) of research.md R6; a hand-off holder loses access and gets a `remove` event when the claim ends (FR-027) (depends on T056)
- [X] T058 [US3] Add claim lapse to `zerver/management/commands/process_held_messages.py`: clear claims past `claim_expires_at` and claims of reviewers who lost the right to review, with `CLAIM_LAPSED` history rows and events (FR-024, spec edge case "Reviewer loses the right to review while holding a claim") (depends on T055)
- [X] T059 [US3] Add to `zerver/views/held_messages.py` and `zproject/urls.py`, per contracts/rest-api.md: `POST` and `DELETE /held_messages/{held_message_id}/claim`, `POST /held_messages/{held_message_id}/handoff`, `POST /held_messages/resolve` (bulk; at most `MAX_HELD_MESSAGES_PER_BULK_ACTION` (50) added to `zproject/default_settings.py`; each item in its own transaction with per-item results, an unseen item reported exactly like a missing one) and `GET /realm/held_message_claims` (administrators; identifiers, claimer and time only); document them in `zerver/openapi/zulip.yaml`, `api_docs/sidebar_index.md` and `api_docs/unmerged.d/` (depends on T057)
- [X] T060 [US3] Tests in `zerver/tests/test_message_review.py`, `zerver/tests/test_events.py` and `zerver/tests/test_management_commands.py`: a reviewer of other channels cannot claim; a claimed item cannot be resolved by another reviewer; lapse; every refused hand-off recipient of FR-026; hand-off holder can approve and reject but not trust, and loses access when the claim ends; bulk results with mixed outcomes and the 50 limit; administrator release reveals nothing and `GET /held_messages/{id}` still fails for the administrator
- [X] T061 [US3] Claim, release and hand-off in `web/src/review_queue_ui.ts` and `web/templates/review_queue_item.hbs`: "claimed by" display, actions disabled while someone else holds the claim, hand-off dialog with a user picker and note (`web/src/dialog_widget.ts`), the hand-off note, and the item history (depends on T059)
- [X] T062 [US3] Bulk selection in `web/src/review_queue_ui.ts` and `web/templates/review_queue_overlay.hbs`: select up to 50 items across channels, approve or reject them in one step, and list which items were not decided and why (depends on T061)
- [X] T063 [US3] Node tests in `web/tests/held_messages.test.cjs`; check T061 and T062 with the `visual-test` skill

**Checkpoint**: quickstart.md scenario 3 passes; scenario 2 step 4 can now be exercised through the UI.

---

## Phase 6: User Story 4 - Configure review for a channel (Priority: P2)

**Goal**: A channel administrator sets the review policy, the review group and the skip-review group in a **Review** section of the channel's permission settings. The server side is in Phase 2.

**Independent Test**: quickstart.md scenario 4; and SC-007 (review turned on in under a minute without documentation).

### Implementation for User Story 4

- [X] T064 [US4] Add the **Review** section to `web/templates/stream_settings/channel_permissions.hbs` with a policy dropdown (values in `web/src/settings_config.ts`) and group pickers for the review group and skip-review group wired through `web/src/stream_edit.ts`, `web/src/stream_settings_components.ts`, `web/src/stream_settings_data.ts` and `web/src/group_setting_pill.ts`; the section is absent when `realm_message_review_enabled` is false, and disabled with the existing explanation when the user lacks content access or may not administer the channel
- [X] T065 [US4] In `web/src/stream_edit.ts`, pre-fill the review group with the channel's current `can_administer_channel_group` value when the policy is changed from off while the review group is Nobody, saved together in one request (research.md R5); show the server's refusal for a Nobody review group next to the control (depends on T064)
- [X] T066 [US4] Show a warning in the Review section when the policy is not off and the review group has no active members, in `web/src/stream_edit.ts` and `web/templates/stream_settings/channel_permissions.hbs` (spec edge case "Review group ends up with no active members") (depends on T064)
- [X] T067 [US4] Node tests in `web/tests/stream_settings_ui.test.cjs` or the existing stream settings test file that covers the changed code; check T064 to T066 with the `visual-test` skill

**Checkpoint**: The whole of User Stories 1 to 4 can be operated from the web app.

---

## Phase 7: User Story 5 - Trust a sender (Priority: P3)

**Goal**: **Approve & trust** delivers the message and exempts the sender from review in that channel only, without touching any group; channel administrators can see and shorten the list.

**Independent Test**: quickstart.md scenario 5.

### Implementation for User Story 5

- [X] T068 [US5] Add `do_add_channel_trusted_sender` and `do_remove_channel_trusted_sender` to `zerver/actions/held_messages.py`, writing `data-model.md` `ChannelTrustedSender.user` (the review subject of the approved message), `ChannelTrustedSender.added_by` and `ChannelTrustedSender.date_added`, with `CHANNEL_TRUSTED_SENDER_ADDED` / `CHANNEL_TRUSTED_SENDER_REMOVED` audit entries (`modified_user`, `modified_stream`); no `UserGroup` is read or written
- [X] T069 [US5] Add the `approve_and_trust` action to `do_approve_held_message` in `zerver/actions/held_messages.py` and to `POST /held_messages/{held_message_id}/resolve` in `zerver/views/held_messages.py`, in the same transaction as the approval, allowed only for members of the channel's review group (FR-035, FR-036); set `can_trust_sender` in the reviewer view in `zerver/lib/message_review.py`; update `zerver/openapi/zulip.yaml` (depends on T068)
- [X] T070 [US5] Add `GET /streams/{stream_id}/trusted_senders` and `DELETE /streams/{stream_id}/trusted_senders/{user_id}` for channel administrators to `zerver/views/streams.py` and `zproject/urls.py` per contracts/rest-api.md, documented in `zerver/openapi/zulip.yaml`, `api_docs/sidebar_index.md` and `api_docs/unmerged.d/` (depends on T068)
- [X] T071 [US5] Tests in `zerver/tests/test_message_review.py` and `zerver/tests/test_subs.py`: trusted in one channel, still held in another; with an existing group as skip-review group its membership and `USER_GROUP_*` audit entries are unchanged; hand-off holder refused; removal makes the next message held; both audit entries; a bot's approval trusts its owner; nobody but channel administrators reads or changes the list
- [X] T072 [US5] Add **Approve & trust** to `web/src/review_queue_ui.ts` and `web/templates/review_queue_item.hbs`, offered only when `can_trust_sender` is true (depends on T069)
- [X] T073 [US5] Add the trusted senders list with **Remove** to the Review section in `web/templates/stream_settings/channel_permissions.hbs` and `web/src/stream_edit.ts`, loaded on demand from the endpoint of T070 (depends on T070)
- [X] T074 [US5] Node tests for T072 and T073 in `web/tests/held_messages.test.cjs`; check both with the `visual-test` skill

**Checkpoint**: quickstart.md scenario 5 passes.

---

## Phase 8: User Story 6 - Act from email and phone (Priority: P3)

**Goal**: Reviewers get an email listing waiting messages with per-recipient links that work without signing in and act only after a confirmation; senders get one "still waiting" email with view and withdraw links; reviewers can enable push notifications with counts only.

**Independent Test**: quickstart.md scenario 6 and scenario 2 step 5.

### Implementation for User Story 6

- [X] T075 [US6] Add `data-model.md` `UserBaseSettings.enable_message_review_email_notifications` and `UserBaseSettings.enable_message_review_push_notifications` to `zerver/models/users.py` through the existing notification-settings framework, and `last_message_review_email_time` on `UserProfile` (`data-model.md`, "UserBaseSettings"), with a migration in `zerver/migrations/`; document both settings in `zerver/openapi/zulip.yaml` (`POST /register`, `PATCH /settings`, `PATCH /realm/user_settings_defaults`, events) with a changelog entry in `api_docs/unmerged.d/`; test in `zerver/tests/test_settings.py` and `zerver/tests/test_events.py`
- [X] T076 [P] [US6] Add both settings to the notification settings panel in `web/src/settings_config.ts`, `web/src/settings_notifications.ts`, `web/src/user_settings.ts` and `web/templates/settings/notification_settings.hbs`, shown when `realm_message_review_enabled` is true; check with the `visual-test` skill (depends on T075)
- [X] T077 [US6] Add `HeldMessageActionLink` to `zerver/models/held_messages.py` with `data-model.md` `HeldMessageActionLink.held_message`, `HeldMessageActionLink.recipient`, `HeldMessageActionLink.audience`, `HeldMessageActionLink.token_hash`, `HeldMessageActionLink.date_created` and the unique constraint on `(held_message, recipient, audience)`; migration in `zerver/migrations/`; register the table in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`
- [X] T078 [US6] Add to `zerver/lib/message_review.py` the creation of a link (256-bit `secrets.token_urlsafe` token, only its SHA-256 stored) and its resolution from a token: organization and recipient active, reviewer still in the channel's review group, permitted actions taken from the audience and the recipient's rights at that moment and never from the URL (research.md R8) (depends on T077)
- [X] T079 [US6] Create `zerver/views/held_message_email.py` with `GET` and `POST /review/email/<token>` and the template `templates/zerver/held_message_email_action.html`, registered in `zproject/urls.py`, implementing every row of contracts/email-action-links.md: `GET` changes nothing; one "This link is no longer valid" page for unknown token, lost rights and deactivation; current content and choice of permitted actions while pending; outcome only after resolution (reviewer's name on reviewer links only); `POST` with CSRF token, `action`, `version` and `reason` through `do_approve_held_message`, `do_reject_held_message` or `do_withdraw_held_message` as the recipient with `via=email`; the three response headers; no session; no third-party resources; works without JavaScript; rate limited by IP with a new rule in `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` (depends on T078)
- [X] T080 [US6] Create the email templates `templates/zerver/emails/held_message_waiting.html`, `.txt`, `.subject.txt` and `templates/zerver/emails/held_messages_for_review.html`, `.txt`, `.subject.txt` per contracts/events.md, "Emails"; reviewer emails include content only when the existing email-content settings of the organization and the recipient allow it (research.md R8)
- [X] T081 [US6] Send both emails from `zerver/management/commands/process_held_messages.py` (research.md R11): the sender's once per held message after 15 minutes without sender activity, recorded in `data-model.md` `HeldMessage.sender_email_sent`; each reviewer's at most every 10 minutes while unclaimed items they may review exist and at least one has no `HeldMessageActionLink` for them yet, respecting `enable_message_review_email_notifications` (depends on T079, T080)
- [X] T082 [US6] Add the `message_review` push payload of contracts/events.md, "Push notifications" (per channel: ID, name, count; never topic, sender or content) to `zerver/lib/push_notifications.py` and send it from `zerver/management/commands/process_held_messages.py` to reviewers with `enable_message_review_push_notifications` (depends on T075)
- [X] T083 [US6] Create `zerver/tests/test_held_message_email_links.py` covering quickstart.md scenario 6 and SC-006: a plain `GET` changes nothing; approval without a session is attributed to the recipient with `via: email` in the audit log; a second reviewer sees the outcome and no content; a sender link cannot approve whatever `action` is in the URL or form; removed and deactivated reviewers and random tokens get the identical page; version mismatch after a sender edit; claim and self-approval rules; token not stored in clear; headers; rate limit
- [X] T084 [US6] Tests for T081 and T082 in `zerver/tests/test_management_commands.py` and `zerver/tests/test_push_notifications.py`: exactly one sender email; reviewer email spacing and content setting; no email for claimed items; push payload contains no topic, sender or content; then view both emails and the confirmation page (pending, claimed, resolved, invalid; narrow phone width; dark mode where the portico supports it) with the `visual-test` skill

**Checkpoint**: quickstart.md scenario 6 and scenario 2 step 5 pass.

---

## Phase 9: User Story 7 - Let a classifier decide the clear cases (Priority: P4)

**Goal**: A channel, or the organization by default, names a classifier address; held messages are sent there outside the send request, clear verdicts are applied automatically, and failures leave the item with people. Requests can only go where the server's outgoing proxy allows.

**Independent Test**: quickstart.md scenario 7.

### Implementation for User Story 7

- [X] T085 [US7] Add `data-model.md` `Stream.review_classifier_policy` and `Stream.review_classifier_url` to `zerver/models/streams.py` and `data-model.md` `Realm.default_review_classifier_url` to `zerver/models/realms.py`, with a migration in `zerver/migrations/` that sets the policy of existing private channels to `disabled`; apply the same default at channel creation in `zerver/lib/streams.py`; include `review_classifier_policy`, and never the address, in channel objects and `stream` events (`zerver/lib/streams.py`, `zerver/lib/subscription_info.py`, `zerver/lib/types.py`, `zerver/lib/event_schema.py`, `zerver/lib/export.py`)
- [X] T086 [US7] Create `zerver/lib/message_review_classifier.py` per research.md R9 and contracts/classifier.md: address validation (scheme, hostname, no user-info, maximum length); resolution of the address a channel uses; `ClassifierSession(OutgoingSession)` with role `message_review_classifier`, 10-second timeout and no redirects; no request at all when production has no outgoing proxy; request payload; response read up to 64 KiB and parsed into verdict and reason cut to `data-model.md` `HeldMessage.classifier_reason`'s limit; classification of failures into retryable and final; add `CLASSIFIER_DESTINATION_NOT_ALLOWED` to `zerver/lib/exceptions.py`
- [X] T087 [US7] Add to `zerver/views/streams.py`, `zerver/views/realm.py` and `zproject/urls.py`, per contracts/rest-api.md: `GET` and `PATCH /streams/{stream_id}/review_classifier` (channel administrators with content access; refused while review is off for the organization), `POST /streams/{stream_id}/review_classifier/test` (fixed sample payload with `"test": true`, response status, duration and first 2,000 characters as text; rate limited per user with a new rule in `zproject/default_settings.py`), `GET` and `PATCH /realm/review_classifier` (organization administrators); accept `review_classifier_policy` in `PATCH /streams/{stream_id}`; audit entries for each change; document all in `zerver/openapi/zulip.yaml`, `api_docs/sidebar_index.md` and `api_docs/unmerged.d/` (depends on T085, T086)
- [X] T088 [US7] Add `do_apply_classifier_result` to `zerver/actions/held_messages.py` using `data-model.md` `HeldMessage.classifier_status`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_version` and `HeldMessage.classifier_retry_at`: under the row lock, ignore a result unless the item is pending and its version equals the version sent (FR-047); `approve` and `reject` through `do_approve_held_message` / `do_reject_held_message` with no acting user and `via=classifier` (a failed posting re-check leaves the item pending and marked failed); `review` and failures recorded with `CLASSIFIED` / `CLASSIFIER_FAILED` history rows and `update` events to reviewers only; the classifier's reason is never sent to the sender (depends on T086)
- [X] T089 [US7] Create the queue worker `zerver/worker/held_message_classifier.py` (registered in `puppet/zulip/manifests/app_frontend_base.pp` alongside the other queue workers) that sends one held message version to the classifier and calls T088; enqueue from `do_hold_message` and `do_edit_held_message` in `zerver/actions/held_messages.py` when the channel has a classifier, never inside the send request; schedule the single retry 30 seconds later through `classifier_retry_at` and enqueue due retries from `zerver/management/commands/process_held_messages.py` (depends on T088)
- [X] T090 [US7] Create `zerver/tests/test_message_review_classifier.py` covering quickstart.md scenario 7 with a mocked session: each verdict; late verdict for an older version ignored; timeout, connection failure and 5xx retried once, then failed; 3xx, 4xx, non-JSON, unknown verdict and oversized body failed without retry; with production settings no request is made without a proxy, and loopback, link-local, metadata and private addresses and redirects to them yield "destination not allowed" or a failure; Test sends no real content and is rate limited; a private channel does not use the organization default until someone with content access selects it; the address appears in no channel object or event; reason stored as plain text and cut to length
- [X] T091 [US7] Add classifier controls to the Review section in `web/templates/stream_settings/channel_permissions.hbs` and `web/src/stream_edit.ts` (policy: organization default, custom address, off; address loaded from the separate endpoint; **Test** button showing status, time and the start of the response as text), and the organization default address to the organization settings in `web/src/settings_org.ts` and its template under `web/templates/settings/` (depends on T087)
- [X] T092 [US7] Show classifier status, reason and failure on queue items in `web/templates/review_queue_item.hbs` and `web/src/review_queue_ui.ts` as escaped plain text of limited length (FR-051); node test with a reason containing HTML and Markdown in `web/tests/held_messages.test.cjs`; check T091 and T092 with the `visual-test` skill

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Requirements that belong to no single story (FR-054, FR-055), documentation, and validation of the whole.

- [X] T093 [P] Add the three `LoggingCountStat`s of research.md R12 (`held_messages_created::day`, `held_messages_resolved::day` with outcome-and-route subgroup, `held_message_resolution_seconds::day`) to `analytics/lib/counts.py`, record them from `zerver/actions/held_messages.py`, and test in `analytics/tests/test_counts.py` (FR-055; no content, FR-020)
- [X] T094 [P] Add a `OneTimeNotice` for the suggestion to turn on review for new members in the default channel to `zerver/lib/onboarding_steps.py`, and show the dismissible banner to administrators of organizations with review enabled and open sign-up in `web/src/onboarding_steps.ts` and a banner template under `web/templates/`; tests in `zerver/tests/test_onboarding_steps.py` and the matching node test (FR-054)
- [X] T095 [P] Write the help center article `starlight_help/src/content/docs/message-review.mdx` (after reading `docs/documentation/helpcenter.md` in full), add it to the sidebar in `starlight_help/astro.config.mjs`, and update `starlight_help/src/content/docs/channel-permissions.mdx`, `moderating-open-organizations.mdx`, `email-notifications.mdx` and `mobile-notifications.mdx`
- [X] T096 [P] Document in `docs/production/deployment.md`, next to `allow_addresses`, that classifiers use the outgoing proxy, are not called without one, and what permitting an internal address exposes (research.md R9, "Risk that remains"); document the hold decision and the `do_send_messages` guard in `docs/subsystems/sending-messages.md`
- [X] T097 Run `./tools/test-backend --coverage` and bring `zerver/lib/message_review.py`, `zerver/lib/message_review_classifier.py`, `zerver/actions/held_messages.py`, `zerver/views/held_messages.py`, `zerver/views/held_message_email.py` and `zerver/worker/held_message_classifier.py` to complete coverage with tests in the files named above (use the `fix-backend-coverage` skill)
- [X] T098 Run the full checks of quickstart.md, "Automated checks": `./tools/lint`, `./tools/test-backend`, `./tools/test-js-with-node`, `./tools/test-api`, `./tools/test-migrations`
- [X] T099 Walk through quickstart.md scenarios 1 to 8 and "UI checks" in the development environment and fix what fails in the file responsible
- [X] T100 Run the `self-review` skill on the branch, and carry the list "Decisions to confirm" of research.md and the Decisions section of this file into the pull request description (`pr-description` skill) so that maintainers can confirm them before merge

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: after Setup. Blocks every user story.
- **User Story 1 (Phase 3)**: after Foundational. Blocks every other story, because they all act on held messages.
- **User Stories 2, 3, 5, 6, 7 (Phases 4, 5, 7, 8, 9)**: each after User Story 1.
- **User Story 4 (Phase 6)**: after Foundational only (web settings on top of the Phase 2 API); it can be built in parallel with User Story 1.
- **Polish (Phase 10)**: T093 after User Story 1; T094 after User Story 4; T095 and T096 after the stories they describe; T097 to T100 last.

### User Story Dependencies

```text
Setup → Foundational ─┬→ US1 (P1) ─┬→ US2 (P2)
                      │            ├→ US3 (P2)
                      │            ├→ US5 (P3) ← trusted list UI (T073) also needs US4
                      │            ├→ US6 (P3) ← withdraw link needs US2 (T049)
                      │            └→ US7 (P4) ← re-classification on edit needs US2 (T048); UI (T091) needs US4
                      └→ US4 (P2)
```

- **US2**: needs US1. The **In review** label (T053) can only be seen through the UI once US3 exists; tests set the claim directly.
- **US3**: needs US1. Independent of US2.
- **US5**: server side needs US1; T073 needs the Review section of US4.
- **US6**: needs US1; the sender's withdraw link needs `do_withdraw_held_message` (US2); the reviewer's Approve & trust choice on the confirmation page needs US5 and is omitted from the page until US5 exists.
- **US7**: needs US1; T089 hooks into `do_edit_held_message` (US2) if present; T091 needs US4.

### Within Each User Story

- Models, then `zerver/lib/` access logic, then `zerver/actions/`, then `zerver/views/` with API documentation, then the web app.
- Test tasks are completed together with the implementation tasks they name and go into the same commits.
- T027 is a separate prep commit and comes before T023 and T028.
- Tasks that edit `zerver/actions/held_messages.py`, `zerver/lib/message_review.py`, `zerver/views/held_messages.py`, `zerver/tests/test_message_review.py`, `zerver/management/commands/process_held_messages.py`, `zerver/openapi/zulip.yaml` or `web/src/review_queue_ui.ts` are sequential with each other, which is why few tasks carry [P].
- Migrations are numbered in the order their tasks are merged; two branches with migrations must be rebased onto each other.

### Parallel Opportunities

- Phase 1: T002 alongside T001.
- Phase 2: T013 and T014 alongside everything else; the organization switch (T003 to T005), the channel settings (T006 to T010) and the tables (T011, T012, T015, T016) are three tracks that only meet in T008 (needs T004) and in migration numbering.
- Phase 3: T030, T031 and T032 together once T028 is done; T039, T040 and T041 together; the web track T042 to T047 alongside the server track once T020, T029 and T034 fix the API.
- After Phase 3: US2, US3 and US4 can be worked on by different people; within US6, T076 alongside T077 to T079; in Polish, T093 to T096 together.

---

## Parallel Example: User Story 1

```bash
# After T028 (decision in check_message and do_send_or_hold_message), the hold-aware routes:
Task: "T030 Make delivery of scheduled messages hold-aware in zerver/actions/scheduled_messages.py"
Task: "T031 Make the email gateway hold-aware in zerver/lib/email_mirror.py"
Task: "T032 Make bot routes hold-aware in zerver/lib/webhooks/common.py, zerver/lib/outgoing_webhook.py and zerver/lib/bot_lib.py"

# Tests in separate files:
Task: "T039 Tests for the send path in zerver/tests/test_message_send.py"
Task: "T040 Tests for the other routes in zerver/tests/test_scheduled_messages.py, test_email_mirror.py, ..."
Task: "T041 Tests in zerver/tests/test_events.py, test_upload.py and test_management_commands.py"
```

## Parallel Example: after User Story 1

```bash
Task: "US2: T048 to T054 (sender edit and withdraw)"
Task: "US3: T055 to T063 (claims, hand-off, bulk)"   # coordinate edits to zerver/actions/held_messages.py
Task: "US4: T064 to T067 (Review section in channel settings)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational. Deployable alone: settings exist, nothing is held.
3. Phase 3: User Story 1, in the order of its subsections. T017 to T026 are reachable only by tests until T028 lands, so no organization can end up with held messages it cannot decide.
4. **Stop and validate**: quickstart.md scenarios 1 and 8, and the confidentiality tests of T037.
5. `Realm.message_review_enabled` stays false everywhere except design-partner organizations (FR-053).

### Incremental Delivery

1. Setup + Foundational → settings in the API.
2. User Story 1 → hold, approve, reject through API and web app (MVP).
3. User Story 4 → settings in the web app (may come before or with step 2).
4. User Stories 2 and 3 → sender comfort and team work.
5. User Story 5 → trust.
6. User Story 6 → email and push. This adds actions without sign-in; ask for a security review of T077 to T079 before merge.
7. User Story 7 → classifier. This adds outbound requests to configured addresses; ask for a security review of T086 and T087 before merge.
8. Polish.

Each step is one or more pull requests of minimal coherent commits (`AGENTS.md`, "Commit Discipline"): a task is roughly a commit, test tasks are folded into the commits of the code they cover, and prep refactoring such as T027 is its own commit.

### Parallel Team Strategy

1. Everyone on Setup and Foundational.
2. One person on User Story 1's server track, one on its web track (T042 to T047) and User Story 4.
3. Afterwards one person each on US2, US3 and US6 or US7, agreeing on the order of edits to the shared files listed under "Within Each User Story".

---

## Decisions

Nobody was available to answer questions while this task list was generated. These points were decided here; they are in addition to "Decisions to confirm" in research.md and the Assumptions in spec.md, all of which still await confirmation.

- **D1. The sender's "still waiting" email (FR-013, User Story 2 scenario 5) is built in User Story 6** (T080, T081), not User Story 2. Its withdraw link needs the action-link model and the confirmation page, which plan.md places in step 7 with the other email work; building a second, earlier link mechanism for it was rejected. User Story 2 is therefore complete only for scenarios 1 to 4 until User Story 6 lands.
- **D2. The server side of channel review settings is Foundational, and User Story 4 is its web interface.** plan.md step 1 builds the settings first, and spec.md says User Story 1 is demonstrated "with settings applied by any means"; the Phase 2 API is that means.
- **D3. `ChannelTrustedSender` and the channel review settings are exported and imported with the channel; held messages, their history and their action links are in no export** (T015, T077). research.md R12 says this; data-model.md's shorter line "new tables registered as not exported" is read as referring to the held-message tables only.
- **D4. The classifier columns on `Stream` and `Realm` are added in User Story 7** (T085), not with the other settings in Phase 2, so that no unused column or API property ships before the feature that reads it. plan.md step 1 does not name them explicitly.
- **D5. Releasing a claim as an organization administrator (User Story 3 scenario 7) is available through the API only** (`GET /realm/held_message_claims`, `DELETE …/claim`, T059). plan.md lists no web interface for it and quickstart.md validates it through the API. A web interface needs a design decision and is not part of this task list.
- **D6. The review settings are not offered in the channel creation form.** The API accepts the two groups at creation (contracts/rest-api.md); the policy can only be set afterwards, so the web app offers the whole Review section in the channel's settings after creation.
- **D7. Measurement (FR-055) and the onboarding suggestion (FR-054) are in the Polish phase**, because they belong to no user story.
- **D8. Test tasks are included and are not written first.** The feature's governing rules (`AGENTS.md`, cited by plan.md's Constitution Check) require tests in the same commit as the code.
- **D9. Names introduced here** and not in the design documents are proposals: the settings `HELD_MESSAGE_CLAIM_DURATION_MINUTES`, `HELD_MESSAGE_EXPIRY_DAYS`, `HELD_MESSAGE_RETENTION_DAYS`, `MAX_HELD_MESSAGES_PER_BULK_ACTION`; the functions `do_change_stream_review_policy`, `do_edit_held_message`, `do_claim_held_message`, `do_release_held_message_claim`, `do_hand_off_held_message`, `do_add_channel_trusted_sender`, `do_remove_channel_trusted_sender`, `do_apply_classifier_result`; the file `web/styles/review_queue.css`.

### Decisions made during implementation

Nobody was available during implementation either. These points were decided then and also await confirmation.

- **I1. The classifier policy and address of a channel are changed through `PATCH /streams/{stream_id}/review_classifier`**, next to the `GET` that returns the address, and not through `PATCH /streams/{stream_id}`. This keeps the address out of the code path that builds `stream` events.
- **I2. A public channel that is made private stops using the organization's default classifier** (its policy changes from `organization_default` to `disabled`, with an audit log entry and a `stream` update event). Otherwise converting a channel would send its held messages to an address chosen by someone without access to its content (research.md R9).
- **I3. Sender-side principals** are the review subject, the sending account if it belongs to the same organization, and the owner of a sending bot. The limit on pending held messages is counted per review subject.
- **I4. Hand-off recipients who ask to approve and trust** get the error "Only reviewers of this channel can trust its senders." rather than "Invalid held message ID", since they can already see the item.
- **I5. A classifier's verdict overrides a reviewer's claim**, and a rejection by the classifier sends the sender the usual notice without a reason.
- **I6. Withdrawal through an email link is recorded with `via: sender`**; approval and rejection through one with `via: email`.
- **I7. A reviewer's email lists only the items that are new to that reviewer** and counts the others, so that links in earlier emails stay valid. `UserProfile.last_message_review_email_time` spaces both the emails and the push notifications.
- **I8. `enable_message_review_push_notifications` defaults to off and `enable_message_review_email_notifications` to on.**
- **I9. Statistics**: the third statistic is named `held_message_resolve_secs::day`, because `RealmCount.property` holds 32 characters, and the route of classifier decisions is `auto` in the subgroup of `held_messages_resolved::day`, because `subgroup` holds 16. The three statistics are not sent to the push bouncer.
- **I10. In the web app, the sender's held messages are shown in a block below the message list of the matching channel or topic view** (not as rows inside the message list), and are edited in a dialog. The review queue has no view of resolved items and no keyboard shortcuts.
- **I11. The lint rule against `subject` as a name** (`tools/linter_lib/custom_check.py`) now exempts `review_subject`, the name data-model.md gives the field.
- **I12. Checks that were not possible**: `tools/test-js-with-puppeteer` was used to check the review queue (light, dark, narrow), the Review section of the channel settings and the sender's flow in the message view; the two emails and the page behind their links were checked by tests only, not viewed, and no non-English language or right-to-left layout was viewed. No pull request was opened, so the pull request description of T100 remains to be written.

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task.
- The [Story] label maps a task to its user story; Setup, Foundational and Polish tasks have none.
- The "pause and discuss" conditions of `AGENTS.md` apply to this feature (plan.md, Complexity Tracking): security-sensitive code, migrations, several subsystems, API design. They are not waived by this task list; T100 puts the open decisions in front of maintainers.
- Commit only when asked to; when committing, use the `commit-message` skill.
- Stop at any checkpoint to validate the stories completed so far with the matching quickstart.md scenarios.
