---

description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan's Test Strategy and `AGENTS.md` require tests with every behavior change.

**Organization**: Tasks are grouped by user story so that each can be implemented, tested and delivered as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighboring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story in spec.md that the task serves
- "research §N" means a numbered section of research.md. Field constraints are cited from data-model.md, not repeated

## Decisions Made While Generating Tasks

Nobody was available to confirm these.

1. **Phase order**: US6 comes first among the P1 stories, because US1 cannot be used without its settings. US8 comes before US4 among the P2 stories, because action links are delivered in US8's emails. This matches the plan's Delivery Order.
2. **Migrations are split**: nullable columns and new tables come in Phase 2. The backfill and non-null steps come in US6, after channel creation sets the new groups; otherwise channels created in between would have no value.
3. **Availability flag**: the `message_review` default is an empty list (unavailable) until T053, then `None` (everyone). Development and test settings enable it from the start.
4. **Circular import**: `zerver/actions/held_messages.py` needs `do_send_messages`, while the posting functions in `zerver/actions/message_send.py` need `send_or_hold_message`. The posting functions import it inside the function body.
5. **Channel creation**: new channels get the default review settings. The creation form does not show them, because the contracts only cover changing an existing channel.

## Rules for Every Task

- **Commits**: tests, OpenAPI changes and the changelog entry ship in the same commit as the behavior they cover, even where they are separate tasks below. Within a story, write the test first and see it fail. Do not commit failing tests.
- **API changes**: follow `.claude/rules/api-changelog.md`. T001 creates the changelog file; later tasks extend it. Never edit `API_FEATURE_LEVEL`.
- **Web changes**: follow `.claude/rules/frontend.md`, `.claude/rules/css.md` and `.claude/rules/ui-testing.md`, and check the result with the `visual-test` skill.
- **Before each commit**: run `./tools/lint` on changed files and the test modules concerned.

---

## Phase 1: Setup

**Purpose**: A working baseline and the shared switches for the feature

- [X] T001 Run `./tools/provision`, confirm that `zerver.tests.test_message_send`, `zerver.tests.test_scheduled_messages` and `./tools/test-js-with-node` pass, then run `tools/create-api-changelog` to create `api_docs/unmerged.d/ZF-*.md`
- [X] T002 [P] Add `REALM_FEATURE_FLAGS` (key `message_review`: empty list for now, see decision 3; a missing key or `None` means every organization, a list means those subdomains) and `MESSAGE_REVIEW_MAX_HELD_PER_USER = 20` to `zproject/default_settings.py`, and enable the flag in `zproject/dev_settings.py` and `zproject/test_extra_settings.py` (research §17)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage and shared helpers used by every story. No user-visible change

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create the `HeldMessage` model with its indexes and check constraints in `zerver/models/held_messages.py`, following the canonical definitions in data-model.md for `HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.sender`, `HeldMessage.review_subject`, `HeldMessage.sending_client`, `HeldMessage.topic_name`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.has_attachment`, `HeldMessage.date_sent`, `HeldMessage.anchor_message_id`, `HeldMessage.version`, `HeldMessage.last_edited_at`, `HeldMessage.read_by_sender`, `HeldMessage.email_gateway`, `HeldMessage.no_previews`, `HeldMessage.skip_stream_access_check`, `HeldMessage.widget_content`, `HeldMessage.state`, `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claim_is_hand_off`, `HeldMessage.classifier_status`, `HeldMessage.classifier_version`, `HeldMessage.classifier_retry_at`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.ready_for_review_at`, `HeldMessage.sender_emailed_at`, `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolution_source`, `HeldMessage.resolution_reason` and `HeldMessage.delivered_message`
- [X] T004 Add the three supporting models to `zerver/models/held_messages.py` and export all four from `zerver/models/__init__.py`, following data-model.md for `HeldMessageEvent.held_message`, `HeldMessageEvent.event_type`, `HeldMessageEvent.acting_user`, `HeldMessageEvent.event_time`, `HeldMessageEvent.to_user`, `HeldMessageEvent.note`, `HeldMessageEvent.extra_data`; data-model.md `HeldMessageActionKey.held_message`, `HeldMessageActionKey.user`, `HeldMessageActionKey.role`, `HeldMessageActionKey.key`, `HeldMessageActionKey.emailed_version`, `HeldMessageActionKey.emailed_at`; and data-model.md `HeldMessageReviewerNotification.user`, `HeldMessageReviewerNotification.last_email_at`, `HeldMessageReviewerNotification.last_push_at`
- [X] T005 [P] Add the columns to `zerver/models/streams.py` (data-model.md `Stream.review_policy`, `Stream.can_review_messages_group`, `Stream.skip_review_group`, `Stream.trusted_senders_group`, `Stream.review_classifier_url`), keeping the two required group columns temporarily nullable (decision 2) and not registering them as settings yet
- [X] T006 [P] Add the columns and enum values to `zerver/models/realms.py` (data-model.md `Realm.default_review_classifier_url`), `zerver/models/users.py` (data-model.md `UserBaseSettings.enable_review_push_notifications` and `UserBaseSettings.enable_review_email_notifications`) and `zerver/models/realm_audit_logs.py` (data-model.md `AuditLogEventType.CHANNEL_REVIEW_SETTINGS_CHANGED` and `AuditLogEventType.HELD_MESSAGE_RESOLVED`), without exposing them in any API yet
- [X] T007 Add `Attachment.held_messages` (data-model.md `Attachment.held_messages`) and include it in `is_claimed` in `zerver/models/messages.py`
- [X] T008 Generate the schema migration for T003 to T007 in `zerver/migrations/`, with database defaults for new columns on existing tables so that no table is rewritten (data-model.md, "Migrations", step 1); check it with `./tools/test-migrations`
- [X] T009 [P] Treat attachments linked to held messages as used in every remaining place listed in research §14: both queries in `get_old_unclaimed_attachments` in `zerver/lib/attachments.py`, and both deletions in `zerver/lib/retention.py`; cover each in `zerver/tests/test_attachments.py` and `zerver/tests/test_retention.py`
- [X] T010 [P] Exclude the four new tables and `zerver_attachment_held_messages` from exports in `zerver/lib/export.py`, with a comment giving the reason in research §17; cover it in `zerver/tests/test_import_export.py`
- [X] T011 [P] Delete held messages, with their unused attachments, when a user is deleted in `zerver/actions/users.py` (beside `ScheduledMessage` in `fks_to_delete`) and when an organization is scrubbed in `do_scrub_realm` in `zerver/actions/realm_settings.py`; cover both in `zerver/tests/test_held_messages.py`
- [X] T012 No-op refactor: let the result of `check_send_message`, `check_send_stream_message` and `check_send_stream_message_by_id` in `zerver/actions/message_send.py` represent "held" as well as "sent" (`SentMessageResult`), and update callers in `zerver/views/message_send.py`, `zerver/lib/webhooks/common.py`, `zerver/lib/outgoing_webhook.py`, `zerver/lib/email_mirror.py` and `zerver/lib/test_classes.py`
- [X] T013 Create `zerver/lib/held_messages.py` with `is_message_review_available(realm)` (reads the flag from T002), `is_reviewer` and a bulk "reviewer IDs for a channel" helper (research §8), and `get_effective_claim` (data-model.md, "Effective claim"); cover guests, deactivated users, missing content access and stale claims in `zerver/tests/test_held_messages.py`

**Checkpoint**: Schema and helpers exist; sending behaves exactly as before

---

## Phase 3: User Story 6 - Configure review on a channel (Priority: P1)

**Goal**: Channel and organization administrators can set the review policy, review group and skip-review group, with server-side validation, warnings and audit entries. The classifier setting ships with US7

**Independent Test**: Change each setting as a channel administrator, an organization administrator and an ordinary member; check the outcome, the refusals for *Nobody* and the audit log

### Tests for User Story 6

- [X] T014 [P] [US6] Write `zerver/tests/test_channel_review_settings.py`: defaults for existing and new channels; who may change each setting; *Nobody* refused in both orders and when both values change in one request; *Everyone* refused as review group; ad hoc groups refused as skip-review group; each warning; audit rows with old and new values; settings refused when the feature is unavailable; review group membership does not reveal a private channel
- [X] T015 [P] [US6] Write node tests for the Review section and `stream` update events in `web/tests/stream_review_settings.test.cjs` and `web/tests/stream_events.test.cjs`

### Implementation for User Story 6

- [X] T016 [US6] Add the `require_named_group` option to `GroupPermissionSetting` in `zerver/lib/types.py` and enforce it where group setting values are validated in `zerver/lib/user_groups.py` (research §12)
- [X] T017 [US6] Register `can_review_messages_group` and `skip_review_group` in `Stream.stream_permission_group_settings` in `zerver/models/streams.py`, leaving both out of `stream_permission_group_settings_granting_metadata_access`, and implement the `channel_administrators` default in `zerver/lib/streams.py`, `zerver/lib/bulk_create.py` and `zerver/lib/import_realm.py` (including imports whose data lacks the new fields)
- [X] T018 [US6] Add the batched backfill migration, then the non-null migration, for `Stream.can_review_messages_group` and `Stream.skip_review_group` in `zerver/migrations/` (data-model.md, "Migrations", steps 2 and 3); test the review group values for administrator groups of *Nobody*, *Administrators*, a named group and an anonymous group in `zerver/tests/test_migrations.py`
- [X] T019 [US6] Accept `review_policy`, `can_review_messages_group` and `skip_review_group` in `update_stream_backend` in `zerver/views/streams.py`: lock the `Stream` row and validate the final combination before writing anything, and refuse with `REVIEW_GROUP_REQUIRED` (new in `zerver/lib/exceptions.py`) as in contracts/rest-api.md
- [X] T020 [US6] Apply the changes in `zerver/actions/streams.py`, writing `CHANNEL_REVIEW_SETTINGS_CHANGED` audit rows with old and new values and sending `stream` update events
- [X] T021 [US6] Expose the three settings in channel objects and events, and `realm_message_review_available` in the initial state, in `zerver/lib/streams.py`, `zerver/lib/subscription_info.py`, `zerver/lib/types.py`, `zerver/lib/event_types.py`, `zerver/lib/event_schema.py` and `zerver/lib/events.py`; extend `zerver/tests/test_events.py`
- [X] T022 [US6] Add `GET /streams/{id}/review` returning `warnings` in `zerver/views/streams.py` and `zproject/urls.py`, restricted to people who administer the channel; compute the three warnings of contracts/rest-api.md in `zerver/lib/held_messages.py`
- [X] T023 [US6] Document the settings, events, error and endpoint of T019 to T022 in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file
- [X] T024 [P] [US6] Add the settings to `web/src/stream_types.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_config.ts`, `web/src/settings_components.ts`, `web/src/stream_settings_components.ts`, `web/src/stream_events.ts` and `web/src/state_data.ts`
- [X] T025 [US6] Build the *Review* section with policy dropdown, two group pickers and live warnings in `web/src/stream_review_settings.ts`, `web/templates/stream_settings/channel_permissions.hbs` and `web/src/stream_edit.ts`; hide it when the feature is unavailable and in the channel creation form (decision 5)

**Checkpoint**: Settings can be changed and audited. Nothing is held yet

---

## Phase 4: User Story 1 - Hold messages and approve or reject them (Priority: P1) 🎯 MVP

**Goal**: Messages matching the policy are held invisibly, and a reviewer can approve or reject each one from a queue

**Independent Test**: Enable review on one channel, send as a new member, confirm that a third user sees no trace of the message, then approve one message and reject another and check what each person sees

### Tests for User Story 1

- [X] T026 [P] [US1] Write policy and sending tests in `zerver/tests/test_held_messages.py`: every role, policy, exemption, bot (including no active owner) and channel email combination (FR-002, FR-004, FR-011); all five posting paths of research §2; scheduled messages judged when due; per-sender limit; unavailable feature; the held send response; and the guard that compares callers of `do_send_messages` and `internal_send_stream_message*` with an allowlist
- [X] T027 [P] [US1] Write `zerver/tests/test_held_message_confidentiality.py`: hold a message with user, group and wildcard mentions, an alert word, a new topic and an attachment, then check every place in FR-015 as a bystander, in public, private and protected-history channels, while pending and for each final state available so far; assert the exact keys of the sender view (FR-017) and the disjoint recipients of sender and reviewer events
- [X] T028 [P] [US1] Write resolution tests in `zerver/tests/test_held_message_resolution.py`: delivery with original sender and time; notifications at approval only; refusal for an old version, own message, own bot's message, deactivated sender, lost permission, archived channel and locked topic, each leaving the item pending; rejection reason; expiry; deactivation; purging; audit rows without content; and `ZulipTransactionTestCase` races of approve against approve, reject and expiry
- [X] T029 [P] [US1] Write node tests in `web/tests/held_messages.test.cjs`, `web/tests/echo.test.cjs` and `web/tests/dispatch.test.cjs`: events before and after the send response; undoing the local echo with its topic and conversation; fractional IDs; exclusion from unread counts, topic history and recent conversations

### Implementation for User Story 1

**Holding**

- [X] T030 [US1] Implement `get_review_subject` and `should_hold_message` in `zerver/lib/held_messages.py` with the check order of research §3; with policy `off` it must return after one comparison and no query (SC-010). The trusted senders check is added in US5
- [X] T031 [US1] Implement `send_or_hold_message` in `zerver/actions/held_messages.py`: evaluate the policy on a checked `SendMessageRequest`, then deliver, or create the row with its `created` history entry and all replay inputs of research §4. Enforce the limit in data-model.md, "Validation when holding or editing", raising `HELD_MESSAGE_LIMIT_REACHED` (new in `zerver/lib/exceptions.py`). Set data-model.md `HeldMessage.ready_for_review_at` immediately; US7 changes this for channels with a classifier
- [X] T032 [US1] Switch the posting paths of research §2 to `send_or_hold_message`: `check_send_message`, `check_send_stream_message` and `check_send_stream_message_by_id` in `zerver/actions/message_send.py` (decision 4), `send_scheduled_message` in `zerver/actions/scheduled_messages.py`, `send_zulip` in `zerver/lib/email_mirror.py` (passing the address creator as review subject), and `EmbeddedBotHandler.send_message` in `zerver/lib/bot_lib.py`; a held scheduled message counts as sent
- [X] T033 [US1] Return `held`, `held_message_id` and the `id: 0` placeholder from `POST /messages` in `zerver/views/message_send.py`, omitting the fields listed in contracts/rest-api.md
- [X] T034 [US1] Refuse to move messages into a channel where the moving user would be held, using `should_hold_message` in `check_update_message` in `zerver/actions/message_edit.py`, with `MESSAGE_REVIEW_REQUIRED` in `zerver/lib/exceptions.py` (FR-012); test in `zerver/tests/test_message_move_stream.py`
- [X] T035 [US1] Link attachments to held messages in `zerver/actions/uploads.py` and `claim_attachment` in `zerver/lib/upload/__init__.py` without making them public; let only the item's reviewers, besides existing access, pass `validate_attachment_request` in `zerver/lib/attachments.py`; refresh `HeldMessage.rendered_content` when thumbnails finish in `zerver/worker/thumbnail.py` (research §14); add an `erase_held_content` helper to `zerver/actions/held_messages.py` that removes content and files used nowhere else

**Viewing and resolving**

- [X] T036 [US1] Write separate sender and reviewer serializers in `zerver/lib/held_messages.py` with exactly the fields of contracts/rest-api.md. A sender who is also a reviewer gets only the sender view, and `can_approve_and_trust` is false until US5
- [X] T037 [US1] Send `held_message` events (`add`, `update`, `remove`) on commit to disjoint sender and reviewer audiences from `zerver/actions/held_messages.py`; add the types to `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`; add `held_messages` with `sent` and `review_queue` to the initial state and `apply_event` in `zerver/lib/events.py`, following contracts/events-and-state.md; extend `zerver/tests/test_events.py`
- [X] T038 [US1] Implement `resolve_held_message` in `zerver/actions/held_messages.py` as the only way to approve or reject: lock the row; check state, version, effective claim, reviewer status and FR-030; for approval repeat `check_message` (and `check_access_for_channel_email_address` for channel email) and call `do_send_messages` in the same transaction, rolling back to a savepoint on failure (research §4). Follow data-model.md "States" and data-model.md `HeldMessage.state`, `HeldMessage.version`, `HeldMessage.resolution_source` and `HeldMessage.resolution_reason`. On approval empty the held content and remove its attachment links. Record history and a `HELD_MESSAGE_RESOLVED` audit row
- [X] T039 [US1] Tell the sender about rejection and expiry by a Notification Bot direct message with the reason in a quote block (FR-024, research §16) from `zerver/actions/held_messages.py`
- [X] T040 [US1] Add `GET /held_messages`, `GET /held_messages/{id}` (with `history` for reviewers) and `POST /held_messages/{id}/resolve` for `approve` and `reject` in `zerver/views/held_messages.py` and `zproject/urls.py`, with the resolution errors of contracts/rest-api.md in `zerver/lib/exceptions.py` and one identical error for unknown and inaccessible items; add endpoint tests to `zerver/tests/test_held_messages.py`
- [X] T041 [US1] Close pending items as rejected, source `automatic`, when their sender or review subject is deactivated, in `zerver/actions/users.py` (FR-037, data-model.md "States")
- [X] T042 [US1] Document the endpoints, errors, events, initial state and changed send and move behavior in `zerver/openapi/zulip.yaml`, `zerver/openapi/python_examples.py`, `zerver/openapi/curl_param_value_generators.py`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file

**Timers**

- [X] T043 [US1] Create `zerver/management/commands/process_held_messages.py`: a 10-second loop whose steps have separate exception handling, use partial indexes and `skip_locked`, and live in `zerver/actions/held_messages.py` (research §9). Add steps for expiry after 14 days and purging 30 days after `HeldMessage.resolved_at` with `erase_held_content`; these keep running when the feature is made unavailable (FR-057)
- [X] T044 [P] [US1] Run the command everywhere `deliver_scheduled_messages` runs: `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `scripts/restart-server` (`scripts/start-server` shares it), `scripts/stop-server`, `tools/run-dev` and the log path in `zproject/computed_settings.py`

**Web app**

- [X] T045 [US1] Create `web/src/held_messages.ts` with zod schemas, state for sent items and the review queue, and API calls; initialize it from `web/src/state_data.ts` and `web/src/ui_init.js`, and dispatch `held_message` events in `web/src/server_events_dispatch.js`
- [X] T046 [US1] Handle a held send response in `web/src/echo.ts` and `web/src/compose.ts`: remove the local echo and everything it added to topic and conversation data, and match by `held_message_id` whichever of response and event arrives first
- [X] T047 [US1] Show the sender's held messages in the feed with *Waiting for review* and *In review* labels and the outcome with reason, in `web/src/held_messages_feed_ui.ts`, `web/templates/held_message_row.hbs` and `web/styles/message_row.css`, using the fractional IDs and exclusions of research §18; replace the row when the delivered message arrives
- [X] T048 [US1] Build the Review queue overlay at `#review` on `messages_overlay_ui` in `web/src/review_queue_overlay_ui.ts`, `web/templates/review_queue_overlay.hbs`, `web/templates/review_queue_item.hbs` and `web/styles/review_queue.css` (imported in `web/src/bundles/app.ts`): the item fields of FR-025, Approve, Reject with optional reason, a view of rejected items, the version-mismatch flow of FR-033, and a debounced refetch when access changes
- [X] T049 [US1] Make the queue reachable from the left sidebar, for people with a `review_queue` entry only, in `web/src/navigation_views.ts`, `web/src/left_sidebar_navigation_area.ts`, `web/src/hashchange.ts`, `web/src/overlays.ts` and `web/src/hotkey.ts`; cover it in `web/tests/hashchange.test.cjs` and `web/tests/hotkey.test.cjs`

**Checkpoint**: MVP. A message can be held, approved, rejected or expired, and bystanders see no trace

---

## Phase 5: User Story 2 - Edit or withdraw while waiting (Priority: P1)

**Goal**: Senders can edit or withdraw a waiting message; reviewers can only approve the version they were shown

**Independent Test**: Hold a message, edit it with the queue open in another session, then try to approve the version that was on screen before the edit

### Tests for User Story 2

- [X] T050 [P] [US2] Write `zerver/tests/test_held_message_edit.py`: editing content, topic and attachments; each send check applied to edits (including wildcard mentions); policy not evaluated again; claim kept; refusal after resolution; rate limit; withdrawal while claimed erasing content and unused files but keeping files used elsewhere; and `ZulipTransactionTestCase` races of approve against edit and withdraw. Add the withdrawn state to `zerver/tests/test_held_message_confidentiality.py`

### Implementation for User Story 2

- [X] T051 [US2] Implement editing and withdrawing under the row lock in `zerver/actions/held_messages.py`, following data-model.md "Validation when holding or editing" and data-model.md `HeldMessage.version`, `HeldMessage.last_edited_at` and `HeldMessage.widget_content`; update attachment links with `check_attachment_reference_change` in `zerver/actions/uploads.py`; add the `PATCH` and `DELETE /held_messages/{id}` endpoints in `zerver/views/held_messages.py` and `zproject/urls.py`, with the edit rate limit in `zerver/lib/rate_limiter.py` and `zproject/default_settings.py`; document them in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/ZF-*.md` file
- [X] T052 [US2] Offer edit and withdraw on held rows through the normal edit interface in `web/src/message_edit.ts` and `web/src/held_messages_feed_ui.ts`; after withdrawal offer *Restore to compose box* and say when deleted attachments must be uploaded again (research §14); show the new version in open queues in `web/src/review_queue_overlay_ui.ts`; cover all of this in `web/tests/held_messages.test.cjs` and `web/tests/message_edit.test.cjs`
- [X] T053 [US2] After US6, US1 and US2 pass quickstart.md scenarios 1 to 5, 10 and 12, change the `message_review` default to `None` in `zproject/default_settings.py`, and add an end-to-end test (hold, edit, approve, reject) in `web/e2e-tests/message-review.test.ts`

**Checkpoint**: All P1 stories work, and the feature is available to every organization unless restricted

---

## Phase 6: User Story 3 - Work the queue as a team (Priority: P2)

**Goal**: Reviewers can claim, release, hand off and bulk-resolve items without conflicts

**Independent Test**: With two reviewers and two channels, claim, release, let a claim lapse, hand off an item, and bulk-resolve a selection

### Tests for User Story 3

- [X] T054 [P] [US3] Write `zerver/tests/test_held_message_claims.py`: simultaneous claims; only the claimer resolves; release by claimer and by an administrator without content access; lapse at 30 minutes with `time_machine`; claim ending on each loss of qualification in research §7; hand-off eligibility (FR-028) and own-message refusals (FR-030); access gained by hand-off ending with the claim; sender never seeing hand-offs or names; bulk resolution of 50 with two failures and refusal of 51

### Implementation for User Story 3

- [X] T055 [US3] Implement claim, release and hand-off under the row lock in `zerver/actions/held_messages.py`, using data-model.md `HeldMessage.claimed_by`, `HeldMessage.claimed_at` and `HeldMessage.claim_is_hand_off` and data-model.md `HeldMessageEvent.to_user` and `HeldMessageEvent.note`; send the Notification Bot hand-off notice without item details (research §7) and the hand-off events of contracts/events-and-state.md
- [X] T056 [US3] Add the lapse step to the timer loop in `zerver/actions/held_messages.py` and `zerver/management/commands/process_held_messages.py`: clear claims that are no longer effective, add `lapsed` or `released` history and send events
- [X] T057 [US3] Add the `claim`, `release`, `hand_off` and bulk `POST /held_messages/resolve` endpoints in `zerver/views/held_messages.py` and `zproject/urls.py`, with one transaction per bulk item, and document them in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file
- [X] T058 [US3] Add claim, release, hand-off (person picker and note), claimer names, history and bulk selection with per-item failures to `web/src/review_queue_overlay_ui.ts`, `web/src/held_messages.ts`, `web/templates/review_queue_item.hbs`, `web/templates/review_queue_hand_off_modal.hbs` and `web/styles/review_queue.css`; cover state changes in `web/tests/held_messages.test.cjs`

**Checkpoint**: Several reviewers can share the queue

---

## Phase 7: User Story 5 - Trust a sender in one step (Priority: P2)

**Goal**: *Approve & trust* delivers the message and exempts its sender in this channel, granting nothing else

**Independent Test**: Trust a sender as a reviewer with no group permissions, send again as that sender, and check that their other permissions, visible group memberships and channel access are unchanged

### Tests for User Story 5

- [X] T059 [P] [US5] Write `zerver/tests/test_held_message_trust.py`: next message not held; other channels unaffected; skip-review group never changed; failed approval trusts nobody; the bot, not its owner, is trusted; unavailable for role-based skip-review groups and the email gateway bot; group hidden from group lists, events and mentions; refused as setting value, subgroup or supergroup; renaming, deactivation and permission changes refused; members managed only by people who administer the channel; membership audit row naming the reviewer

### Implementation for User Story 5

- [X] T060 [US5] Create the group on first use, with the unique name of FR-005 and *Nobody* for all its permissions, and link it through data-model.md `Stream.trusted_senders_group`, in `zerver/actions/held_messages.py`; add the exemption for the subject or the bot itself to `should_hold_message` in `zerver/lib/held_messages.py`
- [X] T061 [US5] Enforce the restrictions of research §13 in `zerver/lib/user_groups.py`, `zerver/actions/user_groups.py` and `zerver/views/user_groups.py`: refuse use as a value, subgroup or supergroup; hide from general group data, events and mentions (`zerver/lib/events.py`, `zerver/lib/mention.py`); and require administering the channel to change members
- [X] T062 [US5] Add `approve_and_trust` to `resolve_held_message` in `zerver/actions/held_messages.py`, adding the member in the approval transaction with the reviewer as acting user and keeping the lock order of research §4; compute `can_approve_and_trust` in `zerver/lib/held_messages.py`; accept the action for single items in `zerver/views/held_messages.py`; add `trusted_senders_group_id` and `trusted_sender_ids` to `GET /streams/{id}/review` in `zerver/views/streams.py`; document all of it in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/ZF-*.md` file
- [X] T063 [US5] Add the *Approve & trust* button to `web/src/review_queue_overlay_ui.ts` and `web/templates/review_queue_item.hbs`, and a trusted senders list with add and remove to `web/src/stream_review_settings.ts` and `web/templates/stream_settings/channel_permissions.hbs`; cover them in `web/tests/stream_review_settings.test.cjs`

**Checkpoint**: Trusting a sender lowers the review load without granting anything else

---

## Phase 8: User Story 8 - Know when something is waiting (Priority: P2)

**Goal**: Reviewers get a live count, push and periodic email; an offline sender gets one email

**Independent Test**: Hold several messages and check the badge, push content, email frequency and the effect of each notification setting

### Tests for User Story 8

- [X] T064 [P] [US8] Write `zerver/tests/test_held_message_notifications.py` with `time_machine`: email at most every 10 minutes, only with a new ready item and unclaimed items, listing at most 50; push at most once a minute with only the fields of contracts/email-and-push.md, for legacy and E2EE devices; both settings; the unsubscribe link; organization and personal settings that hide content; exactly one sender email after 15 minutes offline and none after resolution or for bots; no notification about items the reviewer cannot act on; none in deactivated organizations

### Implementation for User Story 8

- [X] T065 [US8] Expose the two settings (data-model.md `UserBaseSettings.enable_review_push_notifications` and `UserBaseSettings.enable_review_email_notifications`) through `property_types` in `zerver/models/users.py`, `zerver/views/user_settings.py` and the user defaults endpoint in `zerver/views/realm.py`, and document them in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/ZF-*.md` file
- [X] T066 [P] [US8] Create the templates `templates/zerver/emails/message_review_reviewer.{html,txt,subject.txt}` and `templates/zerver/emails/message_review_sender.{html,txt,subject.txt}`, with a variant without content, topic and sender names; until US4 the only button is **Open**, and the sender email links to the message in the app
- [X] T067 [US8] Build the emails and push payload in `zerver/lib/message_review_notifications.py`, enforcing intervals with data-model.md `HeldMessageReviewerNotification.last_email_at` and `HeldMessageReviewerNotification.last_push_at` and choosing new items by data-model.md `HeldMessage.ready_for_review_at`; send push through `prepare_payload_and_send_push_notifications` in `zerver/lib/push_notifications.py` with type `review_queue`; add email unsubscribing in `zerver/views/unsubscribe.py`
- [X] T068 [US8] Add reviewer batch and sender email steps to `zerver/management/commands/process_held_messages.py`, enqueuing by ID only and sending from `zerver/worker/deferred_work.py` and `zerver/worker/missedmessage_mobile_notifications.py`; use data-model.md `HeldMessage.sender_emailed_at` to guarantee a single sender email; include a review push on hand-off
- [X] T069 [P] [US8] Show the live count on the Review queue entry in `web/src/left_sidebar_navigation_area.ts` and `web/src/left_sidebar_tooltips.ts`, and the two settings in `web/src/settings_config.ts` and `web/src/settings_notifications.ts`; cover the count for add, claim by self or others, release and remove in `web/tests/held_messages.test.cjs`

**Checkpoint**: Reviewers learn about waiting items without having the queue open

---

## Phase 9: User Story 4 - Act from email without signing in (Priority: P2)

**Goal**: Email recipients can act on one item through a page that needs one confirmation and no sign-in, and that scanners cannot trigger

**Independent Test**: Open the links of a review email in a signed-out browser and act. Separately, fetch every link with an automated client and confirm that nothing changes

### Tests for User Story 4

- [X] T070 [P] [US4] Write `zerver/tests/test_held_message_action_links.py`: every action and role combination by GET, HEAD and POST; altered parameters; CSRF; every situation in the table of contracts/email-and-push.md; own-message refusals; edit after the email; file sub-route; response headers and referrer tag; rate limit; public "via email" attribution with the individual only in the audit log; key absent from request logs, slow-query output, error reports, queue events, API, events and history

### Implementation for User Story 4

- [X] T071 [US4] Hide action keys before any page uses them: replace them in `LogRequests` output, including profiling and slow-query lines, in `zerver/middleware.py`; in error reports in `zerver/logging_handlers.py` and `zproject/sentry.py`; and add a location with `access_log off` in `puppet/zulip/files/nginx/zulip-include-frontend/app` (research §15)
- [X] T072 [US4] Create or reuse keys while an email is being built in the worker, in `zerver/lib/message_review_notifications.py`, following data-model.md `HeldMessageActionKey.key`, `HeldMessageActionKey.role`, `HeldMessageActionKey.emailed_version` and `HeldMessageActionKey.emailed_at`; send with `send_immediate_email` so that keys never enter a queue
- [X] T073 [US4] Implement the landing page in `zerver/views/message_review_action.py`, `templates/zerver/message_review_action.html` and `zproject/urls.py` as in contracts/email-and-push.md: read-only GET and HEAD, POST through `resolve_held_message` or withdrawal with source `email`, eligibility checked on every use, the required protections, the file sub-route, and the rate limit by IP address in `zerver/lib/rate_limiter.py`
- [X] T074 [US4] Show reviewers "the #channel review team, via email" instead of the actor for these actions, in history and events in `zerver/lib/held_messages.py`, and record the individual in the `HELD_MESSAGE_RESOLVED` audit row in `zerver/actions/held_messages.py` (FR-053)
- [X] T075 [US4] Add **Approve**, **Approve & trust** (where available), **Reject** and **Open** to the review email and **View** and **Withdraw** to the sender email in `templates/zerver/emails/message_review_reviewer.html`, `templates/zerver/emails/message_review_reviewer.txt`, `templates/zerver/emails/message_review_sender.html` and `templates/zerver/emails/message_review_sender.txt`; update `zerver/tests/test_held_message_notifications.py`

**Checkpoint**: A reviewer can deliver a message from an email in two taps

---

## Phase 10: User Story 7 - Let a classifier decide first (Priority: P3)

**Goal**: An organization's classifier can resolve items automatically, and never approves by failing

**Independent Test**: Run a stub classifier returning each verdict, an error, an invalid answer and no answer, and observe the queue

### Tests for User Story 7

- [X] T076 [P] [US7] Write `zerver/tests/test_held_message_classifier.py` with `responses`: exact request fields; every outcome in contracts/classifier-protocol.md; verdicts on old versions and claimed items; one retry after 30 seconds; slow-drip and oversized bodies; redirects not followed; both forms of blocked response with no other detail; reviewer notification delayed until answered or failed; sender never seeing classifier data; URL visibility and content access (FR-008); inherit, own and off; Test never sending real content; nothing sensitive in logs; and races of a verdict against edit, claim and approval

### Implementation for User Story 7

- [X] T077 [US7] Create `zerver/lib/message_review_classifier.py`: `MessageReviewClassifierSession` based on `OutgoingSession` with the deadline, size limit and redirect rule of research §10, request building, strict response parsing (data-model.md `HeldMessage.classifier_reason` and `HeldMessage.classifier_error`), and error categories without exception text
- [X] T078 [US7] Create the worker `zerver/worker/held_message_classifier.py`, whose events hold only the item ID and version, and register its queue in `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py` and `puppet/kandra/files/nagios4/conf.d/services.cfg`
- [X] T079 [US7] Enqueue classification after each hold and edit in `zerver/actions/held_messages.py`, and apply verdicts through `resolve_held_message` with source `classifier`, only when pending, unclaimed and at the judged version. Follow data-model.md `HeldMessage.classifier_status`, `HeldMessage.classifier_version`, `HeldMessage.classifier_verdict` and `HeldMessage.ready_for_review_at`. A classifier rejection must not give the sender its reason or origin
- [X] T080 [US7] Add the retry step to `zerver/management/commands/process_held_messages.py`, using data-model.md `HeldMessage.classifier_retry_at`; items whose job was lost must also end up ready for a person
- [X] T081 [US7] Add `review_classifier_url` to `PATCH /streams/{id}` and `GET /streams/{id}/review`, `has_default_classifier`, and `POST /streams/{id}/review/classifier_test` with its rate limit, in `zerver/views/streams.py`, `zerver/actions/streams.py`, `zerver/lib/rate_limiter.py` and `zproject/urls.py`, following data-model.md `Stream.review_classifier_url`, data-model.md "Rules across settings" and research §11; keep the URL out of channel objects and events
- [X] T082 [US7] Add `default_review_classifier_url` (data-model.md `Realm.default_review_classifier_url`) for organization administrators only, outside `Realm.property_types`, in `zerver/views/realm.py`, `zerver/actions/realm_settings.py`, `zerver/lib/events.py` and `zerver/lib/event_types.py`, with an audit row; extend `zerver/tests/test_events.py`
- [X] T083 [US7] Document T081 and T082 in `zerver/openapi/zulip.yaml`, `api_docs/include/rest-endpoints.md` and the `api_docs/unmerged.d/ZF-*.md` file, and describe the classifier protocol in `api_docs/message-review-classifier.md`, linked from `api_docs/sidebar_index.md`
- [X] T084 [US7] Add the classifier choice, URL field and **Test** result to `web/src/stream_review_settings.ts` and `web/templates/stream_settings/channel_permissions.hbs`, the organization default to `web/src/settings_org.ts`, and verdict, reason and error to `web/templates/review_queue_item.hbs`, all shown as plain text (FR-043); cover escaping in `web/tests/stream_review_settings.test.cjs`

**Checkpoint**: All user stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Analytics, onboarding, documentation and final verification

- [X] T085 [P] Add the counts and median of FR-056 (research §16) in `analytics/lib/counts.py`, `analytics/views/stats.py`, `templates/analytics/stats.html` and `web/src/stats/stats.ts`; test in `analytics/tests/test_counts.py` and `analytics/tests/test_stats_views.py`
- [X] T086 [P] Add the dismissible suggestion of FR-058 for the audience in research §17 in `zerver/lib/onboarding_steps.py`, `web/src/onboarding_steps.ts` and `web/src/navbar_alerts.ts`; test in `zerver/tests/test_onboarding_steps.py` and `web/tests/navbar_alerts.test.cjs`
- [X] T087 [P] Write `starlight_help/src/content/docs/message-review.mdx` after reading `docs/documentation/helpcenter.md`, add it to `starlight_help/astro.config.mjs`, and update `channel-permissions.mdx`, `moderating-open-organizations.mdx`, `restrict-permissions-of-new-members.mdx`, `email-notifications.mdx`, `mobile-notifications.mdx` and `analytics.mdx` in the same directory; include the limits under "Accepted behavior and limits" in spec.md
- [X] T088 [P] Write `docs/subsystems/message-review.md` (linked from `docs/subsystems/index.md`), and update `docs/subsystems/sending-messages.md`, `docs/production/deployment.md` (allowing an internal classifier address, and the risk of disabling the proxy) and `docs/production/export-and-import.md` (pending items are not exported)
- [X] T089 Check that sending with review off adds no queries in `zerver/tests/test_message_send.py` (SC-010), measure that changes reach open queues within 2 seconds with thousands of subscribers (SC-007), and review the queue and timer queries with `EXPLAIN`
- [X] T090 Complete `zerver/tests/test_held_message_confidentiality.py` for all final states, sources and audiences now that every story exists (SC-002), and run the race tests repeatedly as in quickstart.md
- [X] T091 Run all automated checks and scenarios 1 to 12 in `specs/001-message-review/quickstart.md`, plus the test modules these tasks add beyond its list (`test_held_message_resolution`, `test_held_message_edit`, `test_held_message_claims`, `test_held_message_trust` in `zerver/tests/`), and the UI checklist in `.claude/rules/ui-testing.md` for queue, feed rows, settings, emails and landing page
- [ ] T092 Run the checks in "Checks that need more than the development server" in `specs/001-message-review/quickstart.md`, including `id: 0` with released mobile and terminal apps; report any that could not be run instead of marking this done
- [X] T093 Run the `self-review` skill (`.claude/skills/self-review/SKILL.md`), and list the plan's "Decisions to Confirm" and the decisions above for maintainers, who should review the security-sensitive code, migrations and API design before merging

---

## Implementation Notes

Decisions made while implementing. Nobody was available to confirm these.

**Server and API**

- `HeldMessage` has an extra `held_at` field, so that a forged send time cannot affect expiry, and `NamedUserGroup` has `is_trusted_senders_group`. A claim time without a claimer is allowed, because claimers' accounts can be deleted.
- `classifier_retry_at` is also the deadline for jobs that were lost.
- `POST /streams/{id}/review/classifier_test` returns `outcome` instead of the contract's `result`, which every Zulip response already uses.
- `review_queue` in the initial state only lists channels that have review turned on or still have held messages.
- Rejecting does not require the current version, since nothing unseen can be published by it. Withdrawals are also written to the audit log.
- Items that have waited for more than a day no longer count as new for notifications.
- Trusted senders groups are refused in other settings with the generic "Invalid user group" error.
- The availability flag was set to every organization directly, since the whole feature is delivered together.
- Creating a channel needs six more queries, to set up its default review group.

**Web app**

- Rejected, expired and withdrawn messages stay in the sender's feed until dismissed or until the app is reloaded.
- Trusted senders can only be added in the settings once a reviewer has trusted someone, because the group does not exist before.
- The delete key does nothing in the review queue, and bulk approval has no confirmation step.
- The hand-off list only offers people known to review some channel; the server has the final say.
- Message review statistics cover the last 30 days and are hidden if there are none. The median leaves out withdrawn messages.
- The suggestion banner is shown to administrators of organizations that anyone can join and that are less than 30 days old. It refers to the channel for new channel announcements, and does not replace other banners.

**Measurements (T089)**: With 5,000 subscribers and 40,000 stored items of which 2,000 were waiting, holding took about 60 ms, resolving 60 ms and listing the queue 90 ms on the server. Events only go to the sender and reviewers. All queue and timer queries on held messages use the partial indexes. The test that no queries are added with review off is in `zerver/tests/test_held_messages.py`.

**Not done (T092)**: These checks need a production-like installation or released apps, and must be done before beta: a blocked classifier address with the real outgoing proxy, searching the nginx and server logs for action keys, and sending to a reviewed channel (`id: 0`) from released mobile and terminal apps. The repeated race tests from the same list were run (20 runs, no failures).

**For maintainers (T093)**: Please review the action links, attachment access, classifier requests and migrations with extra care, and confirm the API design, the plan's "Decisions to Confirm" and the decisions above before merging.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US6 ─► US1 ─► US2 (T053 turns the feature on)
                                 ├───► US3
                                 ├───► US5
                                 ├───► US8 ─► US4
                                 └───► US7
                                              all stories ─► Polish
```

### User Story Dependencies

| Story | Needs | Why |
|-------|-------|-----|
| US6 (P1) | Foundational | |
| US1 (P1) | US6 | Policy and review group |
| US2 (P1) | US1 | Edits held items |
| US3 (P2) | US1 | The claim rule is already in `resolve_held_message`; US3 adds ways to claim |
| US5 (P2) | US1 | Extends approval |
| US8 (P2) | US1 | Hand-off push also needs US3 |
| US4 (P2) | US8, US2 | Emails carry the links; the sender link withdraws. **Approve & trust** also needs US5 |
| US7 (P3) | US1 | Classification after edits also needs US2; notification delay also needs US8 |

Where a story finishes before one it only partly needs, the later of the two adds the connection and its test.

### Within Each User Story

- Tests before implementation, committed together
- Library helpers → actions → views → API documentation → web app
- Tasks without [P] run in the order listed

### Parallel Opportunities

- **Foundational**: T005 and T006 alongside T003; then T009, T010 and T011 after T008
- **Test files**: the [P] test tasks of a story are in different files
- **Stories**: after US2, US3, US5, US8 and US7 can be developed at the same time, but all change `zerver/actions/held_messages.py`, `zerver/openapi/zulip.yaml` and, except US8, the queue interface, so expect to merge carefully
- **Polish**: T085 to T088

---

## Parallel Examples

```bash
# User Story 6
Task: "T014 Backend settings tests in zerver/tests/test_channel_review_settings.py"
Task: "T015 Node tests in web/tests/stream_review_settings.test.cjs"

# User Story 1: tests
Task: "T026 Policy and sending tests in zerver/tests/test_held_messages.py"
Task: "T027 Confidentiality tests in zerver/tests/test_held_message_confidentiality.py"
Task: "T028 Resolution tests in zerver/tests/test_held_message_resolution.py"
Task: "T029 Node tests in web/tests/held_messages.test.cjs"

# User Story 1: after T043
Task: "T044 Supervisor, scripts and run-dev"
Task: "T045 Web app state in web/src/held_messages.ts"

# User Story 2, 3, 5, 4 and 7: one test file each, written while the first
# implementation task of the same story is being designed
Task: "T050 zerver/tests/test_held_message_edit.py"
Task: "T054 zerver/tests/test_held_message_claims.py"
Task: "T059 zerver/tests/test_held_message_trust.py"
Task: "T070 zerver/tests/test_held_message_action_links.py"
Task: "T076 zerver/tests/test_held_message_classifier.py"

# User Story 8
Task: "T064 Notification tests in zerver/tests/test_held_message_notifications.py"
Task: "T066 Email templates in templates/zerver/emails/"
Task: "T069 Sidebar count and settings in web/src/"
```

---

## Implementation Strategy

### MVP First

1. Complete Setup, Foundational, US6 and US1 (T001 to T049).
2. **Stop and validate** with the independent test of US1 and quickstart.md scenarios 1, 2, 4, 5, 10 and 12.
3. Demonstrate with the flag enabled for chosen organizations. Do not make it generally available yet: senders cannot correct or withdraw messages until US2.

### Incremental Delivery

1. US2 completes the P1 scope, and T053 turns the feature on.
2. Add US3, US5, US8 and US4 in that order; each can be deployed alone.
3. Add US7, then Polish.

Every phase leaves the server deployable.

### Pull Requests

Open each phase as its own pull request, or several for US1 (holding, resolving, timers, web app). Until T053 the flag keeps partial work unavailable in production.
