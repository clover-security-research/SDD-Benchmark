---

description: "Task list for implementing Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec makes automated tests part of its success criteria (SC-002
"verified by automated tests covering every view, fetch, search, unread, notification and
real-time path", SC-010), quickstart.md lists the required automated scenarios, and the
project's rules (AGENTS.md "Testing Requirements", `.claude/rules/testing.md`) require tests
in the **same commit** as the code they cover. Test tasks are listed first in each story so
they can be written against the contract, but each one is committed together with the
implementation tasks it covers, never on its own.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested
independently. Constrained fields are cited as `data-model.md` `Entity.field`; data-model.md
is the canonical source for their types, defaults and limits.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US9 from spec.md)
- Include exact file paths in descriptions

## Path Conventions

Zulip monorepo (plan.md "Project Structure"): backend in `zerver/`, `zproject/`, `analytics/`,
`templates/`, `puppet/`; web app in `web/src/`, `web/templates/`, `web/styles/`, `web/tests/`,
`web/e2e-tests/`; docs in `starlight_help/`, `api_docs/`, `docs/`.

Run `./tools/lint <files>` and the relevant `./tools/test-backend` modules / `./tools/test-js-with-node`
before every commit (quickstart.md "Automated checks"). Use the `/commit-message` skill for every commit.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings and empty modules that every later phase imports.

- [X] T001 Add `MAX_PENDING_HELD_MESSAGES_PER_USER = 20` and `MESSAGE_REVIEW_ENABLED_REALM_SUBDOMAINS: list[str] | None = None` (None = enabled everywhere, R19) to `zproject/default_settings.py`, with a short comment next to each following the style of neighbouring settings
- [X] T002 Create `zerver/lib/message_review.py` containing `is_message_review_enabled_for_realm(realm: Realm) -> bool` that implements the R19 rule from `MESSAGE_REVIEW_ENABLED_REALM_SUBDOMAINS` (research.md R19); later tasks add the rest of this module
- [X] T003 [P] Create `zerver/actions/message_review.py` and `zerver/views/message_review.py` as empty modules with the standard imports used by `zerver/actions/scheduled_messages.py` / `zerver/views/scheduled_messages.py`, so later tasks in different stories can add functions without creating files

**Checkpoint**: Settings importable; `./tools/lint zproject/default_settings.py zerver/lib/message_review.py` passes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, access checks, serialization, errors and event plumbing that every user story depends on (plan.md slice 1).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Models and migrations

- [X] T004 Create `zerver/models/held_messages.py` with the `HeldMessage` model and its `IntegerChoices` enums for state, claim kind, resolved-by kind and resolved-via, implementing every field of `data-model.md` `HeldMessage` (`HeldMessage.realm`, `.stream`, `.recipient`, `.sender`, `.sending_client`, `.subject`, `.content`, `.rendered_content`, `.mentioned_user_ids`, `.mentioned_user_group_ids`, `.wildcard_mention`, `.has_attachment`, `.date_sent`, `.version`, `.last_edit_time`, `.state`, `.claimed_by`, `.claim_kind`, `.claimed_at`, `.claim_last_action_at`, `.handed_off_by`, `.hand_off_note`, `.classifier_verdict`, `.classifier_reason`, `.classifier_error`, `.classifier_version`, `.classifier_retry_at`, `.classifier_attempts`, `.resolved_at`, `.resolved_by`, `.resolved_by_kind`, `.resolved_via`, `.resolution_reason`, `.delivered_message`, `.sender_waiting_email_sent`, `.reviewer_email_notified`, `.content_purged`) and all five indexes listed under `data-model.md` "HeldMessage → Indexes"; add `topic_name()` / `set_topic_name()` like `ScheduledMessage` in `zerver/models/scheduled_jobs.py`
- [X] T005 Add the append-only `HeldMessageEvent` model with its event-type enum to `zerver/models/held_messages.py`, implementing `data-model.md` `HeldMessageEvent.held_message`, `HeldMessageEvent.event_type`, `HeldMessageEvent.event_time`, `HeldMessageEvent.acting_user`, `HeldMessageEvent.version` and `HeldMessageEvent.extra_data` (including the per-type `extra_data` shapes)
- [X] T006 Add the `HeldMessageActionToken` model with its role enum to `zerver/models/held_messages.py`, implementing `data-model.md` `HeldMessageActionToken.held_message`, `HeldMessageActionToken.recipient`, `HeldMessageActionToken.role`, `HeldMessageActionToken.token_hash`, `HeldMessageActionToken.email_version` and `HeldMessageActionToken.created_at`
- [X] T007 Add the `ReviewerNotificationState` model to `zerver/models/held_messages.py`, implementing `data-model.md` `ReviewerNotificationState.user_profile`, `ReviewerNotificationState.last_email_at` and `ReviewerNotificationState.last_push_at`
- [X] T008 [P] Add `StreamMessageReviewPolicyEnum` and `StreamMessageReviewClassifierModeEnum` and the fields `data-model.md` `Stream.message_review_policy`, `Stream.can_review_messages_group`, `Stream.can_skip_message_review_group`, `Stream.message_review_trusted_senders_group`, `Stream.message_review_classifier_mode` and `Stream.message_review_classifier_url` to `zerver/models/streams.py`; register `can_review_messages_group` and `can_skip_message_review_group` in `Stream.stream_permission_group_settings` with the `GroupPermissionSetting` arguments given for those two fields in data-model.md (research.md R4, R5)
- [X] T009 [P] Add `data-model.md` `Realm.message_review_classifier_url` to `zerver/models/realms.py` and to `Realm.property_types` as `str | None`
- [X] T010 [P] Add `data-model.md` `UserBaseSettings.enable_review_queue_push_notifications` and `UserBaseSettings.enable_review_queue_email_notifications` to `zerver/models/users.py` and to `UserBaseSettings.notification_setting_types`
- [X] T011 [P] Add `data-model.md` `Attachment.held_messages` (M2M to `HeldMessage`, modeled on `Attachment.scheduled_messages`) to `zerver/models/messages.py`, and make `Attachment.is_claimed()` return true when held references exist (research.md R20)
- [X] T012 [P] Add `data-model.md` `ScheduledMessage.held_message` to `zerver/models/scheduled_jobs.py` (research.md R2)
- [X] T013 [P] Add `data-model.md` `AuditLogEventType.HELD_MESSAGE_APPROVED`, `AuditLogEventType.HELD_MESSAGE_REJECTED`, `AuditLogEventType.HELD_MESSAGE_EXPIRED` and `AuditLogEventType.HELD_MESSAGE_AUTO_REJECTED` (values 1101–1104) to `zerver/models/realm_audit_logs.py`
- [X] T014 Export `HeldMessage`, `HeldMessageEvent`, `HeldMessageActionToken` and `ReviewerNotificationState` from `zerver/models/__init__.py`
- [X] T015 Generate the schema migration `zerver/migrations/0819_message_review.py` (`./manage.py makemigrations`), with `can_review_messages_group` and `can_skip_message_review_group` added as nullable first, following how earlier channel group settings were added (`git log --oneline -- zerver/migrations | grep -i group`); verify the partial indexes and `db_default` for `Stream.message_review_policy` are in the generated SQL (`./manage.py sqlmigrate zerver 0819`)
- [X] T016 Write the data migration `zerver/migrations/0820_backfill_stream_message_review_groups.py`: set `data-model.md` `Stream.can_review_messages_group` to a copy of `can_administer_channel_group` (same id for named groups; a new anonymous group with the same direct members and subgroups for anonymous groups) and `Stream.can_skip_message_review_group` to the realm's Nobody system group, batched by realm, with a no-op reverse (research.md R4)
- [X] T017 Write `zerver/migrations/0821_alter_stream_message_review_groups_not_null.py` making both group FKs non-null; run `./tools/test-migrations`
- [X] T018 Initialize `data-model.md` `Stream.can_review_messages_group` (copy of the channel's `can_administer_channel_group` value) and `Stream.can_skip_message_review_group` (Nobody) for newly created channels in `create_stream_if_needed` / `get_default_values_for_stream_permission_group_settings` in `zerver/lib/streams.py` (research.md R4)

### Access checks, serialization, errors

- [X] T019 Add access helpers to `zerver/lib/message_review.py`: `get_reviewed_stream_ids(user)`, `user_reviews_any_channel(user)`, `is_user_in_review_group(user, stream)` (recursive membership of `data-model.md` `Stream.can_review_messages_group`), `can_review_held_message(user, held_message)` implementing FR-028 and research.md R12 (review group member, or hand-off claimer per `data-model.md` `HeldMessage.claim_kind` who still reviews some channel and has `user_has_content_access` to the channel; never the sender), and `access_held_message_for_reviewer` / `access_held_message_for_sender` that raise a 404-style `JsonableError("Invalid held message")` for anyone else (contracts/rest-api.md "New endpoints: reviewers")
- [X] T020 Add serializers to `zerver/lib/message_review.py`: `held_message_for_sender_dict()` and `review_queue_item_dict(held_message, for_user)` producing exactly the `HeldMessageForSender` and `ReviewQueueItem` shapes from contracts/rest-api.md "Shared object definitions" (status `waiting`/`in_review` derived from `data-model.md` `HeldMessage.claimed_by`; the sender payload must never include claimer identity or classifier fields; `can_approve_and_trust` returns `False` until US5)
- [X] T021 [P] Add `ErrorCode` values `TOO_MANY_HELD_MESSAGES`, `HELD_MESSAGE_NOT_PENDING`, `HELD_MESSAGE_ALREADY_CLAIMED`, `HELD_MESSAGE_VERSION_MISMATCH`, `HAND_OFF_RECIPIENT_NOT_ALLOWED`, `APPROVE_AND_TRUST_NOT_ALLOWED`, `SENDER_CANNOT_POST`, `TOO_MANY_ITEMS` and `JsonableError` subclasses `HeldMessageAlreadyResolvedError` (data: `state`, `resolved_by_user_id`, `resolved_by_kind`, `resolved_at`), `HeldMessageAlreadyClaimedError` (`claimed_by_user_id`, `claimed_at`) and `HeldMessageVersionMismatchError` (`current_version`) to `zerver/lib/exceptions.py` (contracts/rest-api.md, research.md R8)

### Events and history plumbing

- [X] T022 [P] Add Pydantic event models for `held_messages` (ops `add`/`update`/`remove`) and `review_queue` (ops `add`/`update`/`remove`/`update_permissions`) to `zerver/lib/event_types.py`, matching contracts/events.md exactly
- [X] T023 Add to `zerver/actions/message_review.py`: `record_held_message_event(held_message, event_type, acting_user, extra_data)` writing `data-model.md` `HeldMessageEvent` rows; `send_held_message_event_to_sender(...)`; and `send_review_queue_event(...)` that computes recipients per contracts/events.md "Audience rules" (recursive review-group members minus the sender, plus the hand-off claimer) and sends per-recipient payloads with `send_event_on_commit`
- [X] T024 Add `held_messages` and `review_queue` to `fetch_initial_state_data` and `apply_event` in `zerver/lib/events.py` (register shapes from contracts/events.md "Register": items capped at 200, `has_more`, `can_review_any_channel`, `unclaimed_count`), and add `realm_message_review_enabled` and `max_pending_held_messages_per_user` to the realm register data
- [X] T025 [P] Write `zerver/tests/test_message_review_access.py` covering `can_review_held_message` (review-group member, guest exclusion, sender exclusion, hand-off claimer with and without content access to a private channel, user who reviews no channel), the 404 behavior of the access helpers, the serializer shapes (no reviewer-only fields in the sender payload), the channel-creation defaults from T018, and the migrated defaults from T016

**Checkpoint**: Migrations apply and reverse cleanly; `./tools/test-backend zerver.tests.test_message_review_access zerver.tests.test_events zerver.tests.test_subs` passes. Commit as plan.md slice 1 (models + migrations), then a second commit for the lib helpers and event plumbing.

---

## Phase 3: User Story 1 - Hold messages from selected senders until a reviewer approves them (Priority: P1) 🎯 MVP

**Goal**: Messages to a channel whose policy covers the sender are held, visible only to the sender and the channel's reviewers, and become ordinary messages only when a reviewer approves them; reject, expiry, limits and auto-reject work.

**Independent Test**: Set `guests` on a channel (directly on the model in tests; through the UI once US2 lands), send as a guest, confirm only the guest and reviewers see it anywhere (feeds, search, unreads, Inbox, Recent, `GET /messages`, events, notifications), approve as a reviewer and confirm exactly one delivered message with the guest as sender and the original timestamp; repeat with reject and confirm nobody else ever saw it (spec US1 "Independent Test"; quickstart.md scenarios 1–6, 10, 11, 17).

### Tests for User Story 1

- [X] T026 [P] [US1] Write policy-evaluation tests in `zerver/tests/test_message_review.py`: `off` unchanged apart from `held: false` (US1 AS1); `guests`; `new_members` with `waiting_period_threshold=7` and accounts aged 3 and 8 days (AS3); `everyone` with and without skip-review membership (AS4); owner/admin/moderator, review-group members and skip-review members never held (AS5, FR-006); bots evaluated through their owner; cross-realm/system bots and DMs never held
- [X] T027 [P] [US1] Write the visibility-matrix test class in `zerver/tests/test_message_review.py`: after a hold, a non-reviewer subscriber sees nothing in `GET /messages` (all narrows including search), `unread_msgs` in register, Inbox/Recent data, `message` events, `missedmessage_mobile_notifications`/`missedmessage_emails` queues or digests; the sender and reviewers see it only via `held_messages`/`review_queue` (US1 AS6, FR-010, SC-002)
- [X] T028 [P] [US1] Write approve/reject tests in `zerver/tests/test_message_review.py`: approve creates exactly one `Message` with the original sender, `date_sent` equal to `HeldMessage.date_sent`, and the approved version's content/topic/attachments, links `delivered_message`, clears held content, writes `HELD_MESSAGE_APPROVED`; reject with reason sends the sender a `remove` event with `rejection_reason`, writes `HELD_MESSAGE_REJECTED`, creates no `Message` (US1 AS7–8); approve fails with `SENDER_CANNOT_POST` when the sender was unsubscribed from a private channel or lost post permission and the item stays pending (FR-025)
- [X] T029 [P] [US1] Write limit, permission and lifecycle tests in `zerver/tests/test_message_review.py`: the 21st pending item fails with `TOO_MANY_HELD_MESSAGES` while withdrawn/resolved items don't count (AS10, FR-016); a user who can't post gets the existing error and no `HeldMessage` exists (AS11, FR-008); expiry after 14 days via `process_held_messages` with mocked time (AS9); sender deactivation and channel archiving auto-reject pending items with a reason and `HELD_MESSAGE_AUTO_REJECTED` (FR-027); webhook and email-gateway sends to a reviewed channel are held; a due scheduled message to a reviewed channel becomes a held item linked by `ScheduledMessage.held_message`
- [X] T030 [P] [US1] Write concurrency and version tests in `zerver/tests/test_message_review.py`: two resolves on the same item from two threads/connections, and resolve vs. expiry — exactly one succeeds, the other gets `HELD_MESSAGE_NOT_PENDING` naming the winner, and never two `Message`s (FR-023, SC-010); a resolve with a stale `version` gets `HELD_MESSAGE_VERSION_MISMATCH` (FR-020); the sender can never resolve their own item (FR-028)
- [X] T031 [P] [US1] Add `held_messages` and `review_queue` `add`/`remove` cases and the new register keys to `zerver/tests/test_events.py`
- [X] T032 [P] [US1] Write attachment-access tests in `zerver/tests/test_attachments.py`: a file uploaded with a held message is readable by the sender and reviewers only, follows normal rules after approval, and is not removed by `do_delete_old_unclaimed_attachments` while held (spec edge case "Attachments", research.md R20)

### Implementation for User Story 1

- [X] T033 [US1] Implement `should_hold_message(sender, stream) -> bool` in `zerver/lib/message_review.py` using the exemption order of research.md R3 and the policy values of `data-model.md` `Stream.message_review_policy`, exemptions from `data-model.md` `Stream.can_review_messages_group` and `Stream.can_skip_message_review_group`, and `is_provisional_member` for `new_members`; return `False` when `is_message_review_enabled_for_realm` is false
- [X] T034 [US1] In `zerver/actions/message_send.py`, evaluate `should_hold_message` in `check_message`'s channel branch after `access_stream_for_send_message`, the topic-creation check and content/topic validation (research.md R2), and return the hold decision on the result object so callers can branch; internal sends from bots without a human owner, DMs and archived-channel notices are never held
- [X] T035 [US1] Implement `do_hold_message(...)` in `zerver/actions/message_review.py`: enforce `settings.MAX_PENDING_HELD_MESSAGES_PER_USER` (raise `TOO_MANY_HELD_MESSAGES`), render Markdown into `data-model.md` `HeldMessage.rendered_content` without any mention/notification side effects, set `data-model.md` `HeldMessage.date_sent`, `HeldMessage.version`=1 and `HeldMessage.has_attachment`, link uploads via `data-model.md` `Attachment.held_messages` (modeled on `do_claim_attachments` for scheduled messages), record a `created` history event, and send `held_messages add` to the sender and `review_queue add` to reviewers on commit
- [X] T036 [US1] Branch on the hold decision in `send_message_backend` in `zerver/views/message_send.py`: return `{"held": true, "held_message_id": N}` with no `id`/`message_url`, and add `"held": false` to normal responses (contracts/rest-api.md "POST /messages", research.md R17)
- [X] T037 [P] [US1] Branch on the hold decision in `check_send_webhook_message` in `zerver/lib/webhooks/common.py` and in the email gateway in `zerver/lib/email_mirror.py`, calling `do_hold_message` and returning `held_message_id` where a response is returned (spec edge case "Webhook and API sends")
- [X] T038 [P] [US1] In `send_scheduled_message` in `zerver/actions/scheduled_messages.py`, hold instead of delivering when the decision says so, leave `delivered=False`, set `data-model.md` `ScheduledMessage.held_message`, and remove the item from the user's scheduled list with the existing `scheduled_messages remove` event (research.md R2)
- [X] T039 [US1] Implement `do_resolve_held_message(held_message_id, acting_user, action, version, reason, via)` for `approve` and `reject` in `zerver/actions/message_review.py` under `transaction.atomic(durable=True)` + `select_for_update` (research.md R8): check `data-model.md` `HeldMessage.state` is pending, the version matches `HeldMessage.version`, the actor passes `can_review_held_message` and is not the sender; on an unclaimed item record `claimed` then `resolved` events (FR-019); approve re-runs `check_message(..., forged=True, forged_timestamp=date_sent)` as the sender and `do_send_messages`, maps permission failures to `SENDER_CANNOT_POST`, sets `HeldMessage.delivered_message`, clears content; reject stores `data-model.md` `HeldMessage.resolution_reason` (task-specific: strip whitespace before applying the canonical length limit); set `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolved_by_kind`, `HeldMessage.resolved_via`; write the `data-model.md` `AuditLogEventType.HELD_MESSAGE_APPROVED`/`HELD_MESSAGE_REJECTED` entry with the `extra_data` given there; send `held_messages remove` and `review_queue remove` events
- [X] T040 [US1] Implement `do_auto_reject_held_messages(queryset, resolution_reason, audit_event_type)` and `do_expire_held_messages(now)` in `zerver/actions/message_review.py` (state `expired` with reason "Expired"; `rejected` with "Sender deactivated" / "Channel archived" and `resolved_via=automatic`, `resolved_by_kind=system`), each item under its own row lock
- [X] T041 [P] [US1] Call `do_auto_reject_held_messages` for the user's pending items from `do_deactivate_user` in `zerver/actions/users.py` (FR-027)
- [X] T042 [P] [US1] Call `do_auto_reject_held_messages` for the channel's pending items from `do_deactivate_stream` in `zerver/actions/streams.py` (FR-027, spec edge case "Channel deleted/archived")
- [X] T043 [US1] Create the management command `zerver/management/commands/process_held_messages.py`, modeled on `deliver_scheduled_messages`: a loop waking every 60 s (plus `--once` for tests) whose first step calls `do_expire_held_messages`; later stories add steps
- [X] T044 [P] [US1] Register `process_held_messages` in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb` and the dev process list in `tools/run-dev`, next to `deliver_scheduled_messages`
- [X] T045 [P] [US1] Extend `validate_attachment_request` in `zerver/lib/attachments.py` to allow paths referenced by `data-model.md` `Attachment.held_messages` for the sender and users passing `can_review_held_message`, and make `get_old_unclaimed_attachments` (in `zerver/lib/attachments.py` / `zerver/actions/uploads.py`) and `zerver/lib/retention.py` treat held references as claims (research.md R20)
- [X] T046 [US1] Add views to `zerver/views/message_review.py`: `GET /held_messages`, `GET /review_queue` (params `anchor_held_message_id`, `num_items` ≤100, `stream_id`; oldest first; returns `items`, `has_more`, `unclaimed_count`), `GET /review_queue/{held_message_id}`, and `POST /review_queue/{held_message_id}/resolve` accepting `approve`/`reject` (contracts/rest-api.md); `reason` is validated against `data-model.md` `HeldMessage.resolution_reason`
- [X] T047 [US1] Add `rest_path` entries for the T046 views to `zproject/urls.py`
- [X] T048 [US1] Document the `POST /messages` response change, `GET /held_messages`, `GET /review_queue`, `GET /review_queue/{held_message_id}`, `POST /review_queue/{held_message_id}/resolve`, the `held_messages` and `review_queue` events and the new register keys in `zerver/openapi/zulip.yaml`, and create the changelog entry with `tools/create-api-changelog` in `api_docs/unmerged.d/` (never edit `API_FEATURE_LEVEL`; follow `.claude/rules/api-changelog.md`)

### Web app for User Story 1 (separate commit after the backend commit)

- [X] T049 [P] [US1] Add Zod schemas for `HeldMessageForSender`, `ReviewQueueItem` and the new register keys in `web/src/state_data.ts`, and for the new events in `web/src/server_event_types.ts`
- [X] T050 [P] [US1] Create `web/src/held_messages.ts` (sender's pending items keyed by id, initialized from register, updated by `held_messages` events) and `web/src/review_queue.ts` (reviewer items, `unclaimed_count`, `can_review_any_channel`), modeled on `web/src/scheduled_messages.ts`
- [X] T051 [US1] Create `web/src/held_messages_feed_ui.ts` and `web/templates/held_message_feed.hbs`, modeled on `web/src/scheduled_messages_feed_ui.ts`, rendering the sender's pending items in the current conversation with a **Waiting for review** label, plus a dismissable "Your message to #<channel> was not approved" notice with the reason when a `remove` with `rejected`/`auto_rejected` arrives (research.md R16); styles in `web/styles/held_messages.css`
- [X] T052 [US1] In `web/src/echo.ts`, skip local echo when the client predicts the message will be held (same approach as the recent "Skip local echo for disallowed group mentions" change), and when the server responds `held: true` for an echoed message remove the echo and rely on the `held_messages add` event (research.md R16)
- [X] T053 [US1] Dispatch `held_messages` and `review_queue` events in `web/src/server_events_dispatch.js` to `held_messages.ts`/`review_queue.ts` and rerender the feed/queue UIs
- [X] T054 [US1] Create `web/src/review_queue_ui.ts` and `web/templates/review_queue.hbs` / `web/templates/review_queue_item.hbs`: the `#review-queue` view built like `web/src/inbox_ui.ts` / `web/src/recent_view_ui.ts`, listing items oldest first with channel, topic, sender, sent time, rendered content and attachments, and **Approve** / **Reject** (with optional reason) buttons that call `POST /review_queue/{id}/resolve` with the item's `version`, showing the version-mismatch and already-resolved errors; styles in `web/styles/review_queue.css`
- [X] T055 [US1] Add the `#review-queue` route to `web/src/hash_parser.ts` / `web/src/hashchange.ts`, and a **Review queue** left-sidebar entry with live `unclaimed_count` in `web/src/left_sidebar_navigation_area.ts` and its template, shown only when `can_review_any_channel` is true or the user holds an item
- [X] T056 [P] [US1] Write node tests `web/tests/held_messages.test.cjs` and `web/tests/review_queue.test.cjs` for the data modules, event handling and the echo branch
- [X] T057 [US1] Visually check the held label, rejection notice and Review queue view with the `visual-test` skill (light/dark, narrow width, long topic/content) per `.claude/rules/ui-testing.md`
- [X] T058 [US1] Create `starlight_help/src/content/docs/message-review.mdx` (following `docs/documentation/helpcenter.md`) covering what message review is, what senders see while a message waits, and approving/rejecting from the Review queue

**Checkpoint**: US1 independently testable (policy set directly on the model). `./tools/test-backend zerver.tests.test_message_review zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_message_send zerver.tests.test_attachments zerver.tests.test_scheduled_messages` and `./tools/test-js-with-node` pass.

---

## Phase 4: User Story 2 - Configure review for a channel (Priority: P1)

**Goal**: Channel and organization administrators can set the review policy, review group and skip-review group through the API and channel settings UI, with validation, audit and live updates.

**Independent Test**: As a channel administrator change each review setting through the UI and the API; confirm non-administrators are refused, invalid combinations (policy on + nobody review group) are refused, and each change writes an audit entry with old and new values and a `stream/update` event (spec US2 "Independent Test"; quickstart.md scenario 7).

### Tests for User Story 2

- [X] T059 [P] [US2] Write `zerver/tests/test_message_review_settings.py`: defaults on new and existing channels (AS1); setting `message_review_policy` via `PATCH /streams/{id}` and at creation via `POST /users/me/subscriptions` with audit old/new values and `stream/update` events (AS2, FR-007); refusal for users who can't administer the channel (AS3, FR-001); refusal of policy-on with a Nobody/empty anonymous review group, and of setting the review group to Nobody while a policy is on (AS4, FR-003); changes apply to the next send; turning policy `off` leaves pending items pending (AS7); policy can't be changed from `off` when `is_message_review_enabled_for_realm` is false (R19)
- [X] T060 [P] [US2] Add `stream/update` cases for `message_review_policy`, `can_review_messages_group` and `can_skip_message_review_group` to `zerver/tests/test_events.py`

### Implementation for User Story 2

- [X] T061 [US2] Add `validate_message_review_settings(stream, new_policy, new_review_group)` to `zerver/lib/message_review.py`, implementing the "possible members" rule under `data-model.md` "Stream → Validation" for `Stream.message_review_policy` and `Stream.can_review_messages_group`, plus the R19 feature-flag rule
- [X] T062 [US2] Add `do_change_stream_message_review_policy(stream, value, acting_user)` to `zerver/actions/streams.py` writing `CHANNEL_PROPERTY_CHANGED` with old/new values and a `stream/update` event (model on `do_change_stream_topics_policy`); make `do_change_stream_group_based_setting` call `validate_message_review_settings` for `can_review_messages_group` and send `review_queue update_permissions` to users whose review rights changed
- [X] T063 [US2] Accept `message_review_policy`, `can_review_messages_group` and `can_skip_message_review_group` in `update_stream_backend` in `zerver/views/streams.py` and in channel creation (`add_subscriptions_backend` / `zerver/lib/streams.py` creation path), with the permission rules of FR-001 and the API string names of `data-model.md` `Stream.message_review_policy`
- [X] T064 [US2] Add the three settings to `stream_to_dict` / `APIStreamDict` in `zerver/lib/streams.py` and `zerver/lib/types.py`, and the new `property` values to the `stream` update event model in `zerver/lib/event_types.py`
- [X] T065 [US2] Document the new channel parameters, stream object fields and `stream/update` properties in `zerver/openapi/zulip.yaml` and update the `api_docs/unmerged.d/` changelog entry
- [X] T066 [P] [US2] Add the new fields to the stream Zod schema in `web/src/stream_types.ts` and the policy dropdown values to `web/src/settings_config.ts`
- [X] T067 [US2] Add a "Message review" subsection to `web/templates/stream_settings/channel_permissions.hbs` with the policy dropdown and group-setting pills for the review and skip-review groups, wired in `web/src/stream_settings_components.ts` / `web/src/stream_settings_ui.ts` and `web/src/group_setting_pill.ts`; show "Only guests will be held until the organization sets a waiting period" when the policy is `new_members` and `realm_waiting_period_threshold` is 0 (AS5); hide the section when `realm_message_review_enabled` is false
- [X] T068 [US2] Handle the new `stream/update` properties in `web/src/server_events_dispatch.js` / `web/src/stream_events.ts` so open channel settings update live
- [X] T069 [P] [US2] Write `web/tests/stream_settings_message_review.test.cjs` covering the dropdown/pill wiring and the threshold-0 note
- [X] T070 [US2] Visually check the Message review subsection with the `visual-test` skill (light/dark, narrow width, long group names)
- [X] T071 [US2] Document the review settings in `starlight_help/src/content/docs/channel-permissions.mdx` and the configuration section of `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: MVP complete (US1 + US2). Review can be turned on from the UI and works end to end.

---

## Phase 5: User Story 3 - Senders edit, withdraw and follow their held messages (Priority: P2)

**Goal**: Senders edit content/topic/attachments of pending items, withdraw them (with restore to compose), see **Waiting for review**/**In review** live, and get one "waiting" email with view/withdraw links.

**Independent Test**: As a held sender edit content, topic and attachments several times and confirm the reviewer's queue updates live; withdraw and confirm the item disappears for everyone and is never delivered; confirm the label flips when a claim changes (needs US4 claim, or set `claimed_by` directly in tests) (spec US3 "Independent Test"; quickstart.md scenario 8, 14).

### Tests for User Story 3

- [X] T072 [P] [US3] Write edit/withdraw tests in `zerver/tests/test_message_review.py`: each edit bumps `version`, re-renders, records an `edited` history event (with `prev_topic` when the topic changes) and sends `held_messages update` / `review_queue update` (AS1, FR-012); withdraw returns `{content, topic, stream_id}`, clears content, deletes attachments used only by the item, sends `remove` events and never delivers (AS2, FR-013); edit/withdraw refused for non-pending items with `HELD_MESSAGE_NOT_PENDING` and for non-senders (including reviewers) with 404 (AS3, AS6, FR-014); resolve vs. withdraw race — exactly one wins (FR-023)
- [X] T073 [P] [US3] Write sender email tests in `zerver/tests/test_message_review_notifications.py`: exactly one `held_message_waiting` email after 15 minutes of sender inactivity while pending, none if active or resolved, links are sender-role tokens only (AS5, FR-015)
- [X] T074 [P] [US3] Write sender-link tests in `zerver/tests/test_message_review_links.py`: GET never changes state; `withdraw` POST withdraws as the sender with `via=email`; a sender token used with `action=approve` acts as `view`; only `token_hash` is stored and tokens are ≥256 bits; resolved items show only the outcome (FR-037–FR-039)

### Implementation for User Story 3

- [X] T075 [US3] Implement `do_edit_held_message(held_message, sender, content, topic)` in `zerver/actions/message_review.py` under a row lock: pending + sender only; reuse `normalize_body` / `check_stream_topic` (data-model.md `HeldMessage` validation rules); increment `data-model.md` `HeldMessage.version`, set `HeldMessage.last_edit_time`, re-render, relink `Attachment.held_messages`; record `edited`; send update events; keep any claim (data-model.md "Transition rules")
- [X] T076 [US3] Implement `do_withdraw_held_message(held_message, sender, via)` in `zerver/actions/message_review.py`: state `withdrawn`, record `withdrawn`, clear content and set `data-model.md` `HeldMessage.content_purged`, delete attachments referenced only by this item, send `remove` events; return the restore payload
- [X] T077 [US3] Make claim-state changes send `held_messages update` with the new `status` to the sender through one helper `notify_sender_of_status_change(held_message)` in `zerver/actions/message_review.py`, called by every claim-changing action (US4 calls it from claim, release, lapse and hand-off)
- [X] T078 [US3] Add `PATCH /held_messages/{held_message_id}` and `DELETE /held_messages/{held_message_id}` to `zerver/views/message_review.py` and `zproject/urls.py` (contracts/rest-api.md "New endpoints: sender")
- [X] T079 [US3] Add one-click token helpers to `zerver/lib/message_review.py`: `create_held_message_action_token(held_message, recipient, role) -> str` using `secrets.token_urlsafe(32)` and storing only the SHA-256 hex in `data-model.md` `HeldMessageActionToken.token_hash` with `HeldMessageActionToken.email_version` set to the current version, and `get_valid_action_token(raw_token)` implementing the validity rules under `data-model.md` "HeldMessageActionToken → Validity" for `HeldMessageActionToken.role` = sender
- [X] T080 [US3] Create `zerver/views/message_review_links.py` and `templates/zerver/message_review_action.html` with the unauthenticated `GET`/`POST /review/action/<token>/` page for sender tokens (`view`, `withdraw`), per contracts/one-click-links-and-notifications.md "One-click links": state-free GET, CSRF-protected POST, outcome-only page for non-pending items, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `X-Robots-Tag: noindex`, per-IP rate limiting like `/accounts/find`; add routes in `zproject/urls.py`
- [X] T081 [US3] Create `templates/zerver/emails/held_message_waiting.subject.txt`, `.txt` and `.html` per contracts/one-click-links-and-notifications.md "Sender waiting email", and add the step to `process_held_messages.py` that sends it using `UserPresence.last_active_time` and sets `data-model.md` `HeldMessage.sender_waiting_email_sent` (research.md R14)
- [X] T082 [US3] Document `PATCH`/`DELETE /held_messages/{held_message_id}` and `held_messages update` in `zerver/openapi/zulip.yaml` and update the `api_docs/unmerged.d/` changelog entry
- [X] T083 [US3] Add **Edit** and **Withdraw** actions to `web/src/held_messages_feed_ui.ts` / `web/templates/held_message_feed.hbs`: edit reuses the message-edit form markup in a held mode calling `PATCH /held_messages/{id}`; withdraw shows a confirm dialog, then a "Restore to compose box" banner that fills the compose box from the response; show **In review** when `status` is `in_review` (research.md R16)
- [X] T084 [P] [US3] Extend `web/tests/held_messages.test.cjs` with edit, withdraw/restore and status-label cases
- [X] T085 [US3] Visually check edit, withdraw dialog, restore banner and both labels with the `visual-test` skill
- [X] T086 [US3] Document editing, withdrawing and the waiting email in the sender section of `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: US3 independently testable on top of US1.

---

## Phase 6: User Story 4 - Reviewers work one shared queue as a team (Priority: P2)

**Goal**: Claim, release, 30-minute lapse, hand-off with note, bulk resolve of up to 50 items, live queue count, and rights-loss claim release.

**Independent Test**: With two reviewers, A claims and B sees A's name and can't resolve; the claim lapses after 30 minutes and B can claim; A hands an item to reviewer C who can access the channel and C resolves it; bulk approve 50 vs. 51 (spec US4 "Independent Test"; quickstart.md scenarios 9, 10).

### Tests for User Story 4

- [X] T087 [P] [US4] Write `zerver/tests/test_message_review_queue.py`: listing across three reviewed channels, oldest first, paginated (AS1, FR-017); claim shows claimer to others and blocks their claim/resolve with `HELD_MESSAGE_ALREADY_CLAIMED` (AS2); lapse at 30 minutes via `process_held_messages --once` with mocked time and a `lapsed` event (AS3); release by claimer and realm admin vs. refusal for others (AS4); two simultaneous claims — exactly one succeeds (AS6); hand-off to an allowed reviewer with note, refusal for a private-channel non-member and for a non-reviewer (AS7–8, FR-021, FR-028); bulk approve/reject of 50 items with per-item `processed`/`not_processed` and refusal of 51 with `TOO_MANY_ITEMS` (AS9, FR-022); no queue and all actions refused for non-reviewers (AS10); claim released when the claimer is demoted, removed from the review group, deactivated or (for hand-offs) unsubscribed from the private channel (spec edge cases, research.md R12)
- [X] T088 [P] [US4] Add `review_queue update` (claim/release/lapse/hand-off) and `update_permissions` cases, and `held_messages update` status flips, to `zerver/tests/test_events.py`

### Implementation for User Story 4

- [X] T089 [US4] Implement `do_claim_held_message`, `do_release_held_message_claim` (claimer or realm admin; `released` event with `by_admin`) and `do_lapse_held_message_claims(now)` in `zerver/actions/message_review.py`, using `data-model.md` `HeldMessage.claimed_by`, `HeldMessage.claim_kind`, `HeldMessage.claimed_at` and `HeldMessage.claim_last_action_at`, each under a row lock, each sending `review_queue update` and calling `notify_sender_of_status_change`
- [X] T090 [US4] Change `do_resolve_held_message` in `zerver/actions/message_review.py` so a claimed item can only be resolved by its claimer (others get `HELD_MESSAGE_ALREADY_CLAIMED`), and refresh `claim_last_action_at` on claimer actions
- [X] T091 [US4] Implement `do_hand_off_held_message(held_message, from_user, to_user, note)` in `zerver/actions/message_review.py`: claimer only; recipient active, reviews at least one channel and has content access (FR-028), otherwise `HAND_OFF_RECIPIENT_NOT_ALLOWED`; set `data-model.md` `HeldMessage.claim_kind`=hand_off, `HeldMessage.handed_off_by` and `HeldMessage.hand_off_note`; record `handed_off` with `{from_user_id, to_user_id, note}`; send `review_queue add` to the recipient if they weren't in the audience and `remove` to users who lose visibility (contracts/events.md)
- [X] T092 [US4] Implement `do_bulk_resolve_held_messages(user, items, action, reason)` in `zerver/actions/message_review.py`: 1–50 items, each in its own transaction via `do_resolve_held_message`, collecting per-item `processed`/`not_processed` results with error code and message
- [X] T093 [US4] Implement `release_invalid_held_message_claims(realm, user_ids)` in `zerver/actions/message_review.py` and call it from `do_change_user_role` and `do_deactivate_user` in `zerver/actions/users.py`, `bulk_remove_members_from_user_groups` in `zerver/actions/user_groups.py`, `do_change_stream_group_based_setting` for `can_review_messages_group` in `zerver/actions/streams.py`, and `bulk_remove_subscriptions` in `zerver/actions/streams.py`; also send `review_queue update_permissions` to affected users
- [X] T094 [US4] Add lapse and the `release_invalid_held_message_claims` safety-net sweep as steps in `zerver/management/commands/process_held_messages.py`
- [X] T095 [US4] Add `POST /review_queue/{held_message_id}/claim`, `/release`, `/hand_off` (params `user_id`, `note` validated against `data-model.md` `HeldMessage.hand_off_note`) and `POST /review_queue/bulk_resolve` to `zerver/views/message_review.py` and `zproject/urls.py`
- [X] T096 [US4] Document the claim, release, hand-off and bulk-resolve endpoints and the new `review_queue` ops in `zerver/openapi/zulip.yaml` and update the `api_docs/unmerged.d/` changelog entry
- [X] T097 [US4] Add to `web/src/review_queue_ui.ts` and its templates: **Claim** / **Release** buttons and claimer name; **Hand off** with a user picker (`web/src/user_pill.ts`/typeahead) and note field; row selection up to 50 with bulk **Approve**/**Reject** and a per-item result summary; live updates from `review_queue update` and refetch on `update_permissions`
- [X] T098 [P] [US4] Extend `web/tests/review_queue.test.cjs` with claim, hand-off, selection-limit and bulk-result cases
- [X] T099 [US4] Visually check claimed rows, the hand-off dialog and bulk selection with the `visual-test` skill
- [X] T100 [US4] Document claiming, hand-off and bulk actions in the reviewer section of `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: US4 independently testable on top of US1.

---

## Phase 7: User Story 5 - Approve & trust a sender (Priority: P2)

**Goal**: **Approve & trust** approves and adds the sender to the channel's skip-review group, creating the dedicated "<channel name> trusted senders" group when none is set, offered only under FR-024's rules.

**Independent Test**: In a channel with no skip-review group, use **Approve & trust** as a reviewer with no group permissions; confirm the dedicated group is created, the sender added with a membership audit entry, and their next send to that channel is delivered (spec US5 "Independent Test"; quickstart.md scenario 12).

### Tests for User Story 5

- [X] T101 [P] [US5] Write Approve & trust tests in `zerver/tests/test_message_review.py`: group creation with name, " (2)" suffix on collision, `can_manage_group`/`can_add_members_group` copies, channel setting updated with audit, sender added with `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` (AS1); any reviewer can use it for the dedicated group (AS2); existing named group with and without add-members permission (AS3); never for system or anonymous groups → `APPROVE_AND_TRUST_NOT_ALLOWED` (AS4); trust is per channel (AS5); `can_approve_and_trust` in `ReviewQueueItem` is computed per recipient

### Implementation for User Story 5

- [X] T102 [US5] Implement `can_approve_and_trust(user, stream)` in `zerver/lib/message_review.py` using the offer rule of research.md R5 over `data-model.md` `Stream.can_skip_message_review_group` and `Stream.message_review_trusted_senders_group`, and use it in `review_queue_item_dict`
- [X] T103 [US5] Implement `get_or_create_message_review_trusted_senders_group(stream, acting_user)` in `zerver/actions/message_review.py` per research.md R5, setting `data-model.md` `Stream.message_review_trusted_senders_group` and updating `Stream.can_skip_message_review_group` through `do_change_stream_group_based_setting`
- [X] T104 [US5] Add the `approve_and_trust` action to `do_resolve_held_message` in `zerver/actions/message_review.py` (approve, then `bulk_add_members_to_user_groups` with `acting_user`) and to the resolve view's accepted `action` values in `zerver/views/message_review.py`
- [X] T105 [US5] Document `approve_and_trust` and `can_approve_and_trust` in `zerver/openapi/zulip.yaml` and update the `api_docs/unmerged.d/` changelog entry
- [X] T106 [US5] Add an **Approve & trust** button to the queue item in `web/src/review_queue_ui.ts` / `web/templates/review_queue_item.hbs`, shown only when `can_approve_and_trust`; extend `web/tests/review_queue.test.cjs`
- [X] T107 [US5] Document Approve & trust and the trusted-senders group in `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: US5 independently testable on top of US1 (+ US4 claim semantics).

---

## Phase 8: User Story 6 - Act from email and mobile without signing in (Priority: P2)

**Goal**: Reviewers get throttled digest emails with Approve/Reject/Open links and content-free pushes; reviewer one-click links require one confirmation, show the current version, and are attributed to the recipient "via email".

**Independent Test**: Hold a message, trigger the digest, open **Approve** in a session-less browser, confirm, verify delivery and an audit entry naming the email's recipient with `via=email`; reopen and see "Already approved by … at …"; confirm a GET alone changes nothing (spec US6 "Independent Test"; quickstart.md scenarios 13, 14).

### Tests for User Story 6

- [X] T108 [P] [US6] Extend `zerver/tests/test_message_review_links.py` with reviewer tokens: GET is state-free (scanner simulation) (AS2); POST approve/reject/approve_and_trust as the recipient with `via=email` in audit and history (AS3, AS9, FR-040); alternative action on the same page (AS4); edited-since-email notice and stale-version POST reload (AS5); "Already approved by <name> at <time>" (AS6); links invalid after the recipient loses review rights (AS7); email vs. queue race — exactly one wins
- [X] T109 [P] [US6] Extend `zerver/tests/test_message_review_notifications.py`: at most one digest per 10 minutes per reviewer, only unclaimed items not yet emailed, at most 20 items with "and N more"; push payload contains only counts and channel names; both respect `enable_review_queue_*` settings (AS1, FR-034–035)

### Implementation for User Story 6

- [X] T110 [US6] Extend `get_valid_action_token` in `zerver/lib/message_review.py` for `data-model.md` `HeldMessageActionToken.role` = reviewer (validity via `can_review_held_message`; `approve_and_trust` only when `can_approve_and_trust`)
- [X] T111 [US6] Extend `zerver/views/message_review_links.py` and `templates/zerver/message_review_action.html` for reviewer actions per contracts/one-click-links-and-notifications.md: current rendered content, edited-since-email notice comparing `data-model.md` `HeldMessageActionToken.email_version`, "You are acting as <recipient>", confirm button, alternative action, optional reject reason, success page "Approved — delivered to #channel > topic" with a View link; POST calls `do_resolve_held_message(..., via=email)`
- [X] T112 [P] [US6] Accept `enable_review_queue_push_notifications` / `enable_review_queue_email_notifications` in `PATCH /settings` (`zerver/views/user_settings.py`), and document them plus the `user_settings` update in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/` changelog entry
- [X] T113 [US6] Create `templates/zerver/emails/review_queue_digest.subject.txt`, `.txt` and `.html` per contracts/one-click-links-and-notifications.md "Reviewer digest email"
- [X] T114 [US6] Add the reviewer-digest step to `zerver/management/commands/process_held_messages.py`: per reviewer with `enable_review_queue_email_notifications`, throttled by `data-model.md` `ReviewerNotificationState.last_email_at`, one reviewer token per item, then set `data-model.md` `HeldMessage.reviewer_email_notified` (research.md R15)
- [X] T115 [US6] Add the `review_queue` push payload to `zerver/lib/push_notifications.py` (including the E2EE path) and the push step to `process_held_messages.py`, throttled by `data-model.md` `ReviewerNotificationState.last_push_at`; document the payload in `api_docs/mobile-notifications.md`
- [X] T116 [P] [US6] Add the two reviewer notification settings to `web/src/settings_config.ts` / `web/src/settings_notifications.ts` and the notification settings template, shown only to users who can review
- [X] T117 [US6] Visually check the confirmation page, success/outcome pages and the digest email (`/emails/` in dev) on a narrow mobile width with the `visual-test` skill
- [X] T118 [US6] Document reviewer notifications and email actions in `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: US6 independently testable on top of US1 (+ US3 token infrastructure).

---

## Phase 9: User Story 7 - Use the organization's own classifier first (Priority: P3)

**Goal**: An organization (or channel) classifier is called through Smokescreen for each held version; `approve`/`reject` verdicts are applied when allowed, `review`/errors leave items for humans, and admins can **Test** an address.

**Independent Test**: With a mocked classifier, `review` shows its reason; `approve` delivers and records the classifier as resolver; a hang leaves the item queued with the error; **Test** shows status, time and ≤2,000 characters (spec US7 "Independent Test"; quickstart.md scenario 15).

### Tests for User Story 7

- [X] T119 [P] [US7] Write `zerver/tests/test_message_review_classifier.py` using `responses`: payload shape (contracts/classifier.md); `review` stores reason (AS1); `approve`/`reject` applied with `resolved_by_kind=classifier`, `via=classifier` (AS2); claimed → stored not applied (AS3); stale version ignored and new version classified (AS4); 5xx/connection error → one retry after 30 s, then error shown; timeout, 4xx, invalid JSON, unknown verdict → error shown (AS5, FR-031); reason truncation; proxy refusal reported (AS7); Test endpoint truncates to 2,000 characters and is realm-admin only (AS8); channel admins can set `inherit`/`off` but only realm admins can set URLs or `custom` (AS6, FR-005); resolve vs. classifier race — exactly one wins

### Implementation for User Story 7

- [X] T120 [US7] Add realm/channel classifier settings: `message_review_classifier_url` in `PATCH /realm` (`zerver/views/realm.py`, admin-only, `do_set_realm_property`) for `data-model.md` `Realm.message_review_classifier_url`; `message_review_classifier_mode` and `message_review_classifier_url` in `update_stream_backend` (`zerver/views/streams.py`) with a `do_change_stream_message_review_classifier` action in `zerver/actions/streams.py`, enforcing `data-model.md` `Stream.message_review_classifier_mode` and `Stream.message_review_classifier_url` validation (task-specific: URL scheme must be `https`, or `http` when `settings.DEVELOPMENT`, research.md R6); URL fields included in register/events/`stream_to_dict` for realm admins only
- [X] T121 [US7] Create `zerver/lib/message_review_classifier.py`: `get_classifier_url(stream)`, `build_classifier_payload(held_message | None, test)` per contracts/classifier.md, `call_classifier(url, payload)` via `OutgoingSession(role="message_review_classifier", timeout=10)`, and `parse_classifier_response()` truncating to the limit of `data-model.md` `HeldMessage.classifier_reason`
- [X] T122 [US7] Implement `do_apply_classifier_verdict(held_message_id, version, verdict, reason, error)` in `zerver/actions/message_review.py` per contracts/classifier.md "Applying a verdict", writing `data-model.md` `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_version`, `HeldMessage.classifier_retry_at` and `HeldMessage.classifier_attempts`, recording `classified`, and resolving through `do_resolve_held_message` with `resolved_by_kind=classifier`
- [X] T123 [US7] Create the queue worker `zerver/worker/message_review_classifier.py` (`@assign_queue("message_review_classifier")`, `QueueProcessingWorker`), and enqueue with `queue_event_on_commit` from `do_hold_message` and `do_edit_held_message` when a classifier applies
- [X] T124 [US7] Add the classifier-retry step (re-enqueue items whose `classifier_retry_at` is due) to `zerver/management/commands/process_held_messages.py`
- [X] T125 [US7] Add `POST /realm/message_review_classifier/test` to `zerver/views/message_review.py` and `zproject/urls.py`, returning `{status_code, elapsed_ms, response_body, error}` with "Refused by the server's outgoing proxy" for Smokescreen refusals (research.md R7)
- [X] T126 [US7] Document the classifier settings, Test endpoint and `classifier` item fields in `zerver/openapi/zulip.yaml` and the `api_docs/unmerged.d/` changelog entry; add the protocol page `api_docs/message-review-classifier.md` from contracts/classifier.md next to `api_docs/outgoing-webhook-payload.md`
- [X] T127 [P] [US7] Add the classifier dropdown (inherit/off, plus custom URL for realm admins) to the Message review subsection in `web/templates/stream_settings/channel_permissions.hbs` / `web/src/stream_settings_components.ts`, and the organization classifier URL field with a **Test** button and result display to Organization settings → Moderation (`web/src/settings_org.ts` and its template under `web/templates/settings/`)
- [X] T128 [US7] Show the classifier verdict, reason or error on queue items in `web/templates/review_queue_item.hbs`; extend `web/tests/review_queue.test.cjs`
- [X] T129 [P] [US7] Document allowing an internal classifier address via `[http_proxy] allow_addresses` in `docs/production/deployment.md` (FR-047)
- [X] T130 [US7] Document classifier configuration and the Test button in `starlight_help/src/content/docs/message-review.mdx`, linking the self-hosted proxy instructions

**Checkpoint**: US7 independently testable on top of US1.

---

## Phase 10: User Story 8 - Mentions in held messages (Priority: P3)

**Goal**: No mention, group mention, wildcard or alert-word signal reaches anyone while a message is held; normal notifications fire on approval; reviewers see who is mentioned.

**Independent Test**: Hold a message mentioning a user and a group; confirm no push/email/desktop/unread-mention while held; approve and confirm normal notifications; reject another and confirm nobody is notified (spec US8 "Independent Test"; quickstart.md scenario 4, 5).

### Tests for User Story 8

- [X] T131 [P] [US8] Add mention tests to `zerver/tests/test_message_review.py`: "@**on-call**" held → no notification queue events, no `mentioned` flags, queue item lists the group (AS1); approved → notifications per settings (AS2); rejected/withdrawn/expired → never (AS3); alert words and wildcard mentions likewise

### Implementation for User Story 8

- [X] T132 [US8] Populate `data-model.md` `HeldMessage.mentioned_user_ids`, `HeldMessage.mentioned_user_group_ids` and `HeldMessage.wildcard_mention` from the rendering result in `do_hold_message` and `do_edit_held_message` in `zerver/actions/message_review.py`, restricted to users and groups the reviewer could see mentioned in a delivered message
- [X] T133 [US8] Render mentioned users/groups (marked as mentions) on queue items in `web/templates/review_queue_item.hbs` / `web/src/review_queue_ui.ts`; extend `web/tests/review_queue.test.cjs`
- [X] T134 [US8] Document mention behavior in `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: US8 independently testable on top of US1.

---

## Phase 11: User Story 9 - Audit and measure review (Priority: P3)

**Goal**: Per-item History, complete audit coverage, analytics counts and median time, 30-day rejected-content purge, and export/import.

**Independent Test**: Perform each action type and confirm correctly attributed audit and history entries; run analytics over a fixture and check numbers; run the purge and confirm metadata remains (spec US9 "Independent Test"; quickstart.md scenarios 16, 18).

### Tests for User Story 9

- [X] T135 [P] [US9] Write history and purge tests in `zerver/tests/test_message_review.py`: `GET /review_queue/{id}/history` lists created, edited, claimed, released, lapsed, handed_off, classified, resolved, withdrawn in order (AS3), visible to reviewers and to realm admins for resolved items; every resolution has an audit entry with actor and via (AS2); purge after 30 days clears content, rendered content, mentions and only-used attachments, keeps topic and metadata (AS4)
- [X] T136 [P] [US9] Add analytics tests to `analytics/tests/test_counts.py` for `held_messages_created::day` and `held_messages_resolved::day` (subgroups `<action>:<via>`) and the median-time computation (FR-044)
- [X] T137 [P] [US9] Add realm export/import round-trip of `HeldMessage`, `HeldMessageEvent` and the attachment M2M, and exclusion of tokens and `ReviewerNotificationState`, to `zerver/tests/test_import_export.py`

### Implementation for User Story 9

- [X] T138 [US9] Add `GET /review_queue/{held_message_id}/history` to `zerver/views/message_review.py` and `zproject/urls.py` with the response shape from contracts/rest-api.md, and document it in `zerver/openapi/zulip.yaml`
- [X] T139 [US9] Add `LoggingCountStat("held_messages_created::day", RealmCount, CountStat.DAY)` and `LoggingCountStat("held_messages_resolved::day", RealmCount, CountStat.DAY)` to `analytics/lib/counts.py`, and `do_increment_logging_stat` calls in `do_hold_message` and `do_resolve_held_message` / expiry / auto-reject in `zerver/actions/message_review.py`
- [X] T140 [US9] Add a median-time-to-resolution computation over `data-model.md` `HeldMessage.date_sent` and `HeldMessage.resolved_at` and a message review panel on `/stats` (`analytics/views/stats.py` and the stats page in `web/src/stats/`)
- [X] T141 [US9] Create `zerver/management/commands/purge_held_message_content.py` implementing data-model.md "Retention" (rejected/expired 30 days after `resolved_at`; set `data-model.md` `HeldMessage.content_purged`), and register `zulip::cron { 'purge-held-message-content': }` in `puppet/zulip/manifests/app_frontend_once.pp`
- [X] T142 [P] [US9] Include `HeldMessage`, `HeldMessageEvent` and `Attachment.held_messages` in full realm exports and imports in `zerver/lib/export.py` and `zerver/lib/import_realm.py`, excluded from member exports; exclude tokens and `ReviewerNotificationState` (research.md R20)
- [X] T143 [US9] Add a History tab to the queue item details in `web/src/review_queue_ui.ts` and `web/templates/review_queue_history.hbs`; extend `web/tests/review_queue.test.cjs`
- [X] T144 [US9] Document review history and audit log entries in `starlight_help/src/content/docs/message-review.mdx`

**Checkpoint**: All user stories functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: FR-045, end-to-end tests, documentation completeness and final verification.

- [X] T145 Add the `message_review_suggestion` onboarding step to `zerver/lib/onboarding_steps.py` (realm admins, `invite_required` false, `new_stream_announcements_stream` with review `off`) and a one-time banner in `web/src/onboarding_steps.ts` whose **Turn on** sets that channel to `new_members` via `PATCH /streams/{id}` and whose **Dismiss** marks the step seen, with backend tests in `zerver/tests/test_onboarding_steps.py` and node tests (FR-045, research.md R18); as its own commit
- [X] T146 [P] Write the Puppeteer end-to-end test `web/e2e-tests/message_review.test.ts` covering quickstart.md manual walkthrough steps 1–6
- [X] T147 [P] Update `starlight_help/src/content/docs/moderating-open-organizations.mdx` to point to message review, and run `./tools/build-help-center` and `./tools/test-help-documentation`
- [X] T148 Run `./tools/test-backend --coverage` on all modules listed in quickstart.md and fix any missing lines in the new files (use the `fix-backend-coverage` skill)
- [X] T149 Run `./tools/lint`, `./tools/test-js-with-node`, `./tools/test-migrations` and `./tools/test-backend zerver.tests.test_openapi`, and confirm `API_FEATURE_LEVEL` was not edited by hand
- [X] T150 Run the full quickstart.md manual walkthrough (steps 1–9) in the dev environment, including the classifier stub and visual checks
- [X] T151 Run the `/self-review` skill checklist over the branch, and confirm with maintainers every research.md item marked **(confirm with maintainers)** before opening a PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks all user stories.
- **US1 (Phase 3)**: depends on Foundational. MVP core.
- **US2 (Phase 4)**: depends on Foundational; independent of US1 for backend (settings exist from Phase 2), but is only useful with US1. Ships with US1 as the MVP.
- **US3 (Phase 5)**: depends on US1 (held items exist). Its status-label flip (AS4) is exercised end to end once US4's claim lands; tests set the claim directly.
- **US4 (Phase 6)**: depends on US1; calls US3's `notify_sender_of_status_change` (T077). If US4 is built before US3, implement T077 first as part of US4.
- **US5 (Phase 7)**: depends on US1; uses US4 claim semantics if present.
- **US6 (Phase 8)**: depends on US1 and on US3's token and link-page infrastructure (T079, T080).
- **US7 (Phase 9)**: depends on US1; enqueues from US3's `do_edit_held_message` if present.
- **US8 (Phase 10)**: depends on US1 (and US3 for re-extraction on edit).
- **US9 (Phase 11)**: depends on US1; History lists events from whichever stories are present.
- **Polish (Phase 12)**: depends on all desired stories.

### Story Completion Order

```text
Setup → Foundational → US1 ─┬─> US2 (MVP together with US1)
                            ├─> US3 ─┬─> US6
                            │        └─> (US7, US8 edit paths)
                            ├─> US4 ──> US5
                            ├─> US7
                            ├─> US8
                            └─> US9
                                       → Polish
```

### Within Each User Story

- Tests are written first but committed together with the code they cover.
- Models/lib helpers → actions → views/URLs → OpenAPI + changelog → web app (separate commit) → help center (with the UI commit).
- `zerver/actions/message_review.py`, `zerver/views/message_review.py`, `zerver/openapi/zulip.yaml` and `process_held_messages.py` are shared files: tasks touching them are never [P] with each other.

### Parallel Opportunities

- Phase 2: T008–T013 (different model files) in parallel; T021, T022 and T025 in parallel once models exist.
- US1: all test tasks T026–T032 in parallel; T037, T038, T041, T042, T044, T045 in parallel after T035/T039; web T049–T050 in parallel.
- After US1: US2, US4, US7, US8 and US9 can be developed by different people in parallel (coordinate edits to shared files listed above).

---

## Parallel Example: User Story 1

```bash
# Tests (different test classes / files):
Task: "T027 visibility matrix in zerver/tests/test_message_review.py"
Task: "T031 event schemas in zerver/tests/test_events.py"
Task: "T032 attachment access in zerver/tests/test_attachments.py"

# After do_hold_message / do_resolve_held_message exist:
Task: "T037 webhook + email gateway hold branch"
Task: "T038 scheduled-message hold branch"
Task: "T041 auto-reject on user deactivation"
Task: "T042 auto-reject on channel archive"
Task: "T044 supervisor/logrotate/run-dev registration"
Task: "T045 attachment access + unclaimed-attachment exclusion"
```

## Parallel Example: User Story 2

```bash
Task: "T059 settings tests in zerver/tests/test_message_review_settings.py"
Task: "T060 stream/update cases in zerver/tests/test_events.py"
Task: "T066 stream_types.ts / settings_config.ts"
Task: "T069 web/tests/stream_settings_message_review.test.cjs"
```

## Parallel Example: User Story 4

```bash
Task: "T087 queue tests in zerver/tests/test_message_review_queue.py"
Task: "T088 event cases in zerver/tests/test_events.py"
Task: "T098 web/tests/review_queue.test.cjs"
```

## Parallel Example: User Story 6

```bash
Task: "T108 reviewer link tests in zerver/tests/test_message_review_links.py"
Task: "T109 digest/push tests in zerver/tests/test_message_review_notifications.py"
Task: "T112 PATCH /settings notification settings"
Task: "T116 web notification settings"
```

## Parallel Example: User Story 7

```bash
Task: "T119 classifier tests"
Task: "T127 channel + organization settings UI"
Task: "T129 docs/production/deployment.md"
```

---

## Implementation Strategy

### MVP First (US1 + US2)

1. Phase 1 Setup, Phase 2 Foundational (commit: models + migrations; commit: lib helpers + event plumbing).
2. Phase 3 US1 (backend commit(s), then web commit with help center page).
3. Phase 4 US2 (backend commit, then web commit with help center update).
4. **STOP and VALIDATE**: quickstart.md scenarios 1–7, 10, 11, 17 and walkthrough steps 1–3, 5–6.
5. Deployable behind `MESSAGE_REVIEW_ENABLED_REALM_SUBDOMAINS` on Zulip Cloud.

### Incremental Delivery

Each later story is one backend commit followed by one web commit (plan.md "Suggested commit and PR slices"):
US3 → US4 → US5 → US6 → US7 → US8 → US9 → FR-045 suggestion → Polish. Each is validated by its
"Independent Test" before moving on; no commit leaves Zulip worse than before.

### Parallel Team Strategy

After Foundational + US1: one developer on US2 + US5 (settings and groups), one on US3 + US6 (sender
flows, tokens and emails), one on US4 (queue), one on US7 (classifier); US8 and US9 follow.

---

## Notes

- Decisions made while generating these tasks (nobody was available to ask):
  - **Tests included**: required by SC-002/SC-010, quickstart.md and AGENTS.md.
  - **US1 before US2** (both P1): the Stream fields exist after Phase 2, so US1 is testable by setting
    them directly; turning review on in the UI arrives in US2, and the MVP is US1 + US2 together.
  - **Claim/release/lapse are in US4**, not US1; US1 resolves unclaimed items directly (claim + resolve in
    one step, FR-019), which is enough for its acceptance scenarios.
  - **Classifier settings (mode/URL) are in US7**, not US2, since only US7 uses them; the model fields are
    created in Phase 2.
  - **One-click token and link-page infrastructure starts in US3** (sender links), and US6 extends it to
    reviewer links.
  - **FR-045 (open sign-up suggestion)** is a separate Polish task/commit, as plan.md suggests.
- Tasks marked **[P]** = different files, no dependencies on incomplete tasks.
- Commit after each coherent slice, never a test-only or "fix earlier commit" commit (AGENTS.md "Commit Discipline").
- Stop at any checkpoint to validate the story independently.
