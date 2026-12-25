# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for tests explicitly, but AGENTS.md requires tests for every server change, and plan.md's Testing section names the test modules. Each story therefore has test tasks that are written before its implementation tasks.

**Organization**: Tasks are grouped by user story in spec priority order: P1 (US1, US2, US3), then P2 (US4, US5, US6, US7, US9), then P3 (US8). Each story is an independently testable increment, with the dependencies stated in "Dependencies & Execution Order".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US9). Setup, Foundational, and Polish tasks have no story label.
- Every task names the file it changes. Constrained fields cite `data-model.md` and `Entity.field`.

## Task generation decisions

These decisions were made without stakeholder input, as the run required. Each one can be changed by the product owner or reviewer.

- **D-T1 Constitution gate**: `.specify/memory/constitution.md` is still the unfilled template. The gates come from AGENTS.md and CONTRIBUTING.md, as plan.md and research.md record.
- **D-T2 Tests included**: AGENTS.md requires tests for server changes, so test tasks are included even though spec.md does not ask for them.
- **D-T3 Story order**: P1 stories first (US1, US2, US3), then P2 in spec number order (US4, US5, US6, US7, US9), then P3 (US8).
- **D-T4 Hold path in US1**: The hold path (policy check, `HeldMessage` write, one-click key creation) is what US1 delivers, because "messages that match the policy wait for review". US2 and US3 cannot be tested without it. The hold path is therefore a US1 task, not a foundational one.
- **D-T5 Digest throttle**: A nullable `UserProfile.last_message_review_digest_time` field. The data model leaves this open, and a nullable column is the smallest additive change. A separate per-user table was rejected as more schema for one timestamp.
- **D-T6 Analytics (FR-041)**: Metrics are query functions in `zerver/lib/message_review.py`, computed from `HeldMessage` and `HeldMessageEvent`. No analytics count stats or analytics UI are added in this release. Research D18 allows this, and the product owner should confirm it.
- **D-T7 Pending limit**: Server setting `MESSAGE_REVIEW_MAX_PENDING_PER_SENDER`, default 20 (research item 4).
- **D-T8 Fixed values**: The fixed values in spec assumptions (30-minute claim, 14-day expiry, 30-day purge, 50-item bulk limit, 10-second timeout, 30-second retry, 2,000-character preview, 10-minute digest, 15-minute offline delay) are named constants in `zerver/lib/message_review.py`.
- **D-T9 Migrations**: This change ships phase 1 only: additive tables and nullable or defaulted columns. The phase-2 backfill and constraints are a later release (research D22).
- **D-T10 Realm default flag**: `MESSAGE_REVIEW_DEFAULT_ENABLED` defaults to `True`, as research D17 says. Zulip Cloud deployments must set it to `False` and enable realms one by one. This is a deployment decision the product owner must confirm, because a `True` default otherwise turns the feature on for every new Cloud realm.
- **D-T11 Reviewer one-click links**: The reviewer email is the digest (US9). The digest carries the Approve, Reject, and Open links built by the US4 URL builder.
- **D-T12 Mention marker**: `has_mention` is computed from the rendered content when the message is held (research D15).
- **D-T13 No public API**: The review routes are web-app-internal (research D21), so there is no `zerver/openapi/zulip.yaml` or API changelog task.
- **D-T14 Nobody refusal applies to everyone**: FR-003 says the review group "MUST NOT be set to nobody while the policy is not off". US1-4 only mentions a non-organization-administrator. T018 refuses "nobody" for every user while the policy is not off, which is the stricter reading of FR-003.
- **D-T15 FR-043 suggestion placement**: plan.md has no file for the new-organization suggestion. T097 places it in the Review section of the `general` channel's settings, shown only to realms with open sign-up where no channel has review on. Product should confirm the placement.
- **D-T16 Approval of deactivated senders**: The spec says approval still posts the message as the sender's message after the sender is deactivated (edge case). T046 allows that path, and the normal send path still refuses inactive senders.

## Data-model field coverage

Each constrained field in data-model.md is cited in at least one implementing task below:

| Entity.field | Implementing tasks |
|---|---|
| `Stream.review_policy` | T005, T018 |
| `Stream.can_review_messages_group` | T005, T018 |
| `Stream.can_skip_message_review_group` | T005, T063 |
| `Stream.message_classifier_url` | T005, T018, T073 |
| `Realm.message_review_enabled` | T006, T017 |
| `Realm.default_message_classifier_url` | T006, T076 |
| `HeldMessage.state` | T007, T029, T092 |
| `HeldMessage.resolved_via` | T007, T046, T075 |
| `HeldMessage.classifier_verdict` | T007, T073, T075 |
| `HeldMessage.key_hash` | T007, T012 |
| `HeldMessage.topic_name` | T007, T046 |
| `HeldMessage.stream` | T007, T050 |
| `HeldMessage.content` | T029 |
| `HeldMessage.version` | T029, T075 |
| `HeldMessage.has_mention` | T020 |
| `HeldMessage.sent_time` | T046 |
| `HeldMessage.claimed_at` | T045 |
| `HeldMessage.rejection_reason` | T047 |
| `HeldMessage.delivered_message` | T046 |
| `HeldMessage.attachments` | T046 |
| `HeldMessage.resolved_by_group` | T058 |
| `HeldMessage.handed_off_by` | T068 |
| `HeldMessage.offline_notice_sent` | T038 |
| `HeldMessageEvent.event_type` | T007, T075, T092 |
| `HeldMessageEvent.via` | T007, T045 |
| `HeldMessageEvent.handed_off_to` | T007, T068 |
| `HeldMessageEvent.note` | T007, T068 |
| `HeldMessageEvent.version` | T007, T029, T075 |
| `HeldMessageEvent.actor_group` | T007, T058 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish a green baseline and read the conventions the feature must follow. No feature code.

- [ ] T001 Read `docs/subsystems/schema-migrations.md`, `docs/subsystems/sending-messages.md`, `docs/subsystems/events-system.md`, `docs/documentation/helpcenter.md`, and `.claude/rules/ui-testing.md`. If one of them changes a task below, update that task in `specs/001-message-review/tasks.md` before implementing it.
- [ ] T002 Verify the dev environment. Run `./tools/provision` if it reports the environment is out of date, then run `./tools/test-backend zerver.tests.test_scheduled_messages` and `./tools/test-js-with-node` to record the baseline. Make no code changes.
- [ ] T003 [P] Read `zerver/models/scheduled_jobs.py`, `zerver/actions/scheduled_messages.py`, `zerver/lib/scheduled_messages.py`, and `zerver/management/commands/deliver_scheduled_messages.py`. They are the module-layout reference (plan.md "Structure Decision").

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, settings, pure policy logic, and key helpers that every story uses. None of this changes behaviour: realm flags and channel policies default to off.

**Commit boundaries**: T004 is a prep commit with no behaviour change. T005 to T009 form the schema commit. T010 to T014 are the foundation commit or commits.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 Prep commit, no behaviour change: add a keyword-only `send_time: datetime | None = None` parameter to `check_message` in `zerver/actions/message_send.py`. Thread it to the place where the message's `date_sent` is set in the message build path, so that `None` keeps today's behaviour. Do not use `forged_timestamp` (research D2). Test in `zerver/tests/test_message_send.py`: a supplied `send_time` is stored as `Message.date_sent`, and omitting it is unchanged.
- [ ] T005 Add the four channel review fields to `Stream` in `zerver/models/streams.py`, per the "Stream review fields" table in data-model.md. `review_policy` is an integer choice with `OFF` as the default (data-model.md `Stream.review_policy`). `can_review_messages_group` is a `GroupPermissionSetting` foreign key with `on_delete=RESTRICT`, defaulting to channel administrators (data-model.md `Stream.can_review_messages_group`). `can_skip_message_review_group` is a nullable group setting (data-model.md `Stream.can_skip_message_review_group`). `message_classifier_url` is a nullable text field where `NULL` inherits the realm default and `""` means off for the channel (data-model.md `Stream.message_classifier_url`). Register the two group settings in the existing group-setting map in the same file.
- [X] T006 [P] Add `Realm.message_review_enabled` (boolean, default `False`, data-model.md `Realm.message_review_enabled`) and `Realm.default_message_classifier_url` (nullable text, data-model.md `Realm.default_message_classifier_url`) in `zerver/models/realms.py`. Add `UserProfile.last_message_review_digest_time` (nullable datetime, decision D-T5) in `zerver/models/users.py`.
- [X] T007 [P] Add the models `HeldMessage`, `HeldMessageAttachment`, and `HeldMessageEvent` in `zerver/models/messages.py`, with the fields, indexes, and deletion rules in data-model.md. Include these constrained fields exactly as the data model defines them: choices for `HeldMessage.state` (data-model.md `HeldMessage.state`) and `HeldMessage.resolved_via` (data-model.md `HeldMessage.resolved_via`); `HeldMessage.classifier_verdict` with values `approve`, `reject`, `review`, `error` (data-model.md `HeldMessage.classifier_verdict`); `HeldMessage.key_hash` as a unique 64-character field (data-model.md `HeldMessage.key_hash`); `HeldMessage.topic_name` sized by `MAX_TOPIC_NAME_LENGTH` (data-model.md `HeldMessage.topic_name`); `HeldMessage.stream` as a foreign key with `on_delete=RESTRICT` (data-model.md `HeldMessage.stream`); choices for `HeldMessageEvent.event_type` (data-model.md `HeldMessageEvent.event_type`) and `HeldMessageEvent.via` (data-model.md `HeldMessageEvent.via`); `HeldMessageEvent.handed_off_to` (data-model.md `HeldMessageEvent.handed_off_to`); `HeldMessageEvent.note` (data-model.md `HeldMessageEvent.note`); `HeldMessageEvent.version` (data-model.md `HeldMessageEvent.version`); `HeldMessageEvent.actor_group` (data-model.md `HeldMessageEvent.actor_group`). Add the three partial indexes and the unique `key_hash` index listed under "Indexes" in data-model.md.
- [X] T008 [P] Add the five `AuditLogEventType` values in `zerver/models/realm_audit_logs.py`: `CHANNEL_MESSAGE_REVIEW_POLICY_CHANGED`, `CHANNEL_MESSAGE_CLASSIFIER_URL_CHANGED`, `REALM_MESSAGE_REVIEW_ENABLED_CHANGED`, `REALM_DEFAULT_MESSAGE_CLASSIFIER_URL_CHANGED`, and `HELD_MESSAGE_RESOLVED` (plan.md data model; data-model.md "Audit event types"). Group-setting changes reuse `CHANNEL_GROUP_BASED_SETTING_CHANGED`.
- [ ] T009 Generate the phase-1 migration in `zerver/migrations/` for T005 to T008 with `./manage.py makemigrations zerver`. Follow `docs/subsystems/schema-migrations.md`. Keep it additive: nullable or defaulted columns and new tables only, with no constraint that old code could violate. Existing channels must read `review_policy` as `OFF` after migration (spec US1-5, FR-043). Check on a development database that an existing channel reads `OFF`, and that the previous release's code still runs against the new schema.
- [X] T010 [P] Add `MESSAGE_REVIEW_MAX_PENDING_PER_SENDER = 20` (spec FR-014) and `MESSAGE_REVIEW_DEFAULT_ENABLED = True` (research D17, decision D-T10) in `zproject/default_settings.py`.
- [X] T011 [P] Create `zerver/lib/message_review.py` (new file). Define the named constants for the fixed values in decision D-T8. Add a pure policy function that implements research D4 rules 1 to 6 in order: policy `OFF` never holds; administrators and moderators are never held; members of the skip-review group are never held; `GUESTS` holds guests; `NEW_MEMBERS` holds guests and members whose account is younger than `Realm.waiting_period_threshold` days; `EVERYONE` holds everyone else. Bots take their owner's decision (FR-006). Test every rule in `zerver/tests/test_message_review.py` (new file). Cite data-model.md `Stream.review_policy` in the function.
- [X] T012 Add the one-click key helpers to `zerver/lib/message_review.py`. Generate the raw key with `secrets.token_urlsafe(32)` (research D9). Store only the SHA-256 hex digest (data-model.md `HeldMessage.key_hash`), and provide a lookup by digest. Test in `zerver/tests/test_message_review.py` that the raw key is not stored, that digests match, and that two keys differ. This task edits the same file as T011, so it runs after T011.
- [X] T013 [P] Add the held-message event types to `zerver/lib/event_types.py` and their checkers to `zerver/lib/event_schema.py`: `held_message` with ops `add` and `update`, and `held_message_count` (contracts/events.md). Add the matching TypeScript types to `web/src/server_event_types.ts`, or regenerate them as `docs/subsystems/events-system.md` describes. Test in `zerver/tests/test_events.py` that the checkers accept the example payload in contracts/events.md.
- [X] T014 Create the maintenance command `zerver/management/commands/message_review_maintenance.py` (new file), modelled on `deliver_scheduled_messages`. It runs an ordered list of job functions, each bounded per run and idempotent (research D16). The list is empty in this task. Later tasks add jobs. Test that the command runs with no pending items.

**Checkpoint**: The schema, models, settings, policy function, key helpers, and event checkers exist. Behaviour is unchanged, because the realm flag and every channel policy default to off.

---

## Phase 3: User Story 1 - Turn on review for a channel (Priority: P1) 🎯 MVP foundation

**Goal**: A channel administrator can turn on review for a channel and choose which messages are held. Matching messages wait; others post as before.

**Independent Test**: As a channel administrator, set the policy to "guests", send one message as a guest and one as a full member. Confirm that only the guest's message is held.

### Tests for User Story 1

- [ ] T015 [P] [US1] Write channel review settings tests in `zerver/tests/test_message_review_settings.py` (new file). Cover: the default `review_policy` is `OFF` for existing and new channels (data-model.md `Stream.review_policy`; US1-5). A channel administrator who is not an organization administrator cannot set `can_review_messages_group` to nobody while the policy is not off (data-model.md `Stream.can_review_messages_group`; US1-4). Nobody is refused for everyone while the policy is not off (decision D-T14). `message_classifier_url` accepts an http or https URL with a host, an empty string, or null, and refuses anything else (data-model.md `Stream.message_classifier_url`). Each change writes an audit row with old and new values (FR-039).
- [ ] T016 [US1] Write hold-path tests in `zerver/tests/test_message_review.py`. Cover: a guest's message is held under `GUESTS`, and a full member's is not (US1-1). `NEW_MEMBERS` holds a member younger than the threshold and not an older member (US1-2). `EVERYONE` holds members outside the skip-review group and not members inside it (US1-3). Administrators and moderators are never held (FR-006). A bot is held under its owner's rule (FR-006). Policy `OFF` never holds. A message that fails an existing permission check is not held (FR-007, research D3). `has_mention` is set from rendered content (decision D-T12, FR-033). Nothing is held when `Realm.message_review_enabled` is false (data-model.md `Realm.message_review_enabled`).

### Implementation for User Story 1

- [ ] T017 [US1] In `zerver/actions/create_realm.py`, set `Realm.message_review_enabled` from `settings.MESSAGE_REVIEW_DEFAULT_ENABLED` when a realm is created (data-model.md `Realm.message_review_enabled`; research D17). Test in `zerver/tests/test_message_review_settings.py` that a new realm follows the setting.
- [ ] T018 [US1] Add validation and updates for review settings in `zerver/actions/streams.py`. Refuse nobody for `can_review_messages_group` while the policy is not off, for every user (decision D-T14; FR-003). Refuse a non-organization-administrator who sets nobody (US1-4). Validate `message_classifier_url` as data-model.md `Stream.message_classifier_url` requires. Change `can_review_messages_group` and `can_skip_message_review_group` through the existing group-setting change path so that `CHANNEL_GROUP_BASED_SETTING_CHANGED` is recorded. Record policy and URL changes with `CHANNEL_MESSAGE_REVIEW_POLICY_CHANGED` and `CHANNEL_MESSAGE_CLASSIFIER_URL_CHANGED` (FR-039).
- [ ] T019 [US1] Extend the channel update endpoint in `zerver/views/streams.py` (`PATCH /json/streams/<stream_id>`) to accept `review_policy`, `can_review_messages_group`, `can_skip_message_review_group`, and `message_classifier_url`, and to return them in the serialized channel (contracts/review-api.md "Channel and realm settings"). Editing is allowed to channel administrators and organization administrators (FR-001).
- [ ] T020 [US1] Add the hold path. Create `zerver/actions/message_review.py` (new file) with `hold_message_if_reviewed`. Call it from `check_message` in `zerver/actions/message_send.py` after `access_stream_for_send_message` and the existing content checks, so that a message the sender could not post is never held (research D3, FR-007). When the policy holds the message, do all of the following in one transaction: write `HeldMessage`, the `HeldMessageAttachment` rows, and a `CREATED` `HeldMessageEvent`; set `has_mention` from rendered content (D-T12); create the one-click key with the T012 helper and store its `key_hash`. Then return without calling `do_send_messages`. Add `sender` and `state` as data-model.md `HeldMessage.state` requires. Send the `held_message` add event on commit to the sender and the channel's reviewers (contracts/events.md). Test in `zerver/tests/test_message_review.py` that no `Message` or `UserMessage` row is created for a held message.
- [ ] T021 [US1] Add the Review section to the channel permission settings in `web/src/stream_edit.ts` (FR-001). It has a policy selector (Off, Guests, New members, Everyone), the review-group picker using the existing group-setting widget, and the classifier URL field, which shows "Inherit organization default", "Off", or a custom URL. Use the existing permission-section patterns in that file.
- [ ] T022 [P] [US1] Create `web/src/message_review.ts` (new file) for pure logic. It disables the nobody option in the review-group picker when the policy is not off (FR-003). Create `web/tests/message_review.test.ts` (new file) with node tests for that rule.
- [ ] T023 [US1] Update `starlight_help/src/content/docs/channel-permissions.mdx` with a Review section, following `docs/documentation/helpcenter.md`.
- [ ] T024 [US1] Visual check of the channel settings Review section with the visual-test skill (`.claude/skills/visual-test/SKILL.md`). Check light and dark themes, a narrow width, and each policy state. Use `.claude/rules/ui-testing.md` as the checklist.

**Checkpoint**: US1 works alone. A channel can be put under review, and matching messages are held. Nothing can leave the queue yet, because US3 provides that.

---

## Phase 4: User Story 2 - Sender sees, edits, and withdraws a held message (Priority: P1)

**Goal**: The sender sees the held message at its send position with a "Waiting for review" label, visible only to them. They can edit it, withdraw it, or restore it to the compose box.

**Independent Test**: Send a message to a held channel, edit it twice, confirm the label, then withdraw it and confirm that no one else ever sees it.

### Tests for User Story 2

- [ ] T025 [US2] Write feed and visibility tests in `zerver/tests/test_message_review.py`. The send response for a held message includes `held_message_id` (FR-009). The sender's feed shows the item at its send position (FR-009). Another user gets 404 from the items endpoint for the held item (contracts/review-api.md, "GET items"). A reviewer gets it.
- [ ] T026 [US2] Write edit tests in `zerver/tests/test_message_review.py`. Text, topic, and attachments can be changed. Each edit increments `HeldMessage.version` (data-model.md `HeldMessage.version`) and writes an `EDITED` event with `HeldMessageEvent.version` (data-model.md `HeldMessageEvent.version`). An edit after approval, rejection, withdrawal, or expiry is refused with "no longer waiting" (US2-4). Attachments must belong to the sender. A deactivated sender cannot edit or withdraw (edge case).
- [ ] T027 [US2] Write withdraw and limit tests in `zerver/tests/test_message_review.py`. A withdrawn item has `HeldMessage.state` set to `WITHDRAWN` (data-model.md `HeldMessage.state`), and its content, rendered content, and attachments are cleared (data-model.md "Withdrawal"). The response returns the content for "Restore to compose box" (FR-011). No one else gets an event (contracts/events.md). A send beyond `MESSAGE_REVIEW_MAX_PENDING_PER_SENDER` pending items fails with an explanation (FR-014, US2-5).
- [ ] T028 [US2] Write exclusion tests in `zerver/tests/test_message_review.py`. Held messages appear only in the sender's feed for narrows that include their channel. They do not appear in another user's channel feed, in search, in unread counts (`get_raw_unread_data` in `zerver/lib/message.py`), in recent conversations, or in message fetch (FR-008, SC-002). Reviewers see them only through the queue.

### Implementation for User Story 2

- [ ] T029 [US2] Add `edit_held_message` and `withdraw_held_message` to `zerver/actions/message_review.py`. Lock the row with `select_for_update()` (research D11). The edit re-renders content with the same rendering `check_message` uses, increments `version`, and writes `EDITED`. It only succeeds while `HeldMessage.state` is `PENDING`. US7 adds the classifier re-check call here. Withdraw clears `content` (data-model.md `HeldMessage.content`), sets `WITHDRAWN`, writes `WITHDRAWN`, and returns the content for restore. Send the `held_message` update event on commit (contracts/events.md).
- [ ] T030 [US2] In the hold path in `zerver/actions/message_review.py`, check the sender's pending count before any write. Count `PENDING` items with the `(sender, state)` partial index (data-model.md "Validation rules"), and compare with `MESSAGE_REVIEW_MAX_PENDING_PER_SENDER` (D-T7). Raise the explanation error before anything is written (FR-014).
- [ ] T031 [US2] Create the sender endpoints in `zerver/views/message_review.py` (new file). They are `GET /json/message_review/items/<held_message_id>`, which returns the sender's label "Waiting for review" or "In review" and returns 404 to anyone who is neither the sender nor a reviewer; `POST .../edit`; `POST .../withdraw` with `restore_to_compose`; and `GET /json/message_review/status` (contracts/review-api.md). Register the routes under `/json/message_review/` in `zerver/urls.py`.
- [ ] T032 [US2] In `zerver/views/message_send.py`, return `held_message_id` in the send response when the message was held. Do not add it to any public API documentation (decision D-T13).
- [ ] T033 [US2] Inject the sender's own pending held items into feeds in `zerver/lib/narrow.py` (`fetch_messages`). Include them only for the narrows that include their channel, meaning channel, topic, and the all-messages narrow. Each item carries a `held` marker and its state. They are never injected for other users, and search and other narrows exclude them (research D8, FR-008, FR-009). Make the tests from T025 and T028 pass.
- [ ] T034 [US2] Handle `held_message` events in `web/src/server_events_dispatch.js`. Merge them in `web/src/message_review.ts`, ignoring any event with a lower `version` for the same `held_message_id` (contracts/events.md, "Ordering and freshness").
- [ ] T035 [P] [US2] Create `web/src/message_review_feed_ui.ts` (new file). It renders the "Waiting for review" and "In review" labels at the held item's send position (FR-009, FR-012), and only for the sender.
- [ ] T036 [US2] In `web/src/message_review_feed_ui.ts`, add the sender's Edit and Withdraw controls, shown only while the state is `PENDING` (US2-4). Withdraw offers "Restore to compose box", which puts the returned content into the compose box (FR-011, US2-3).
- [ ] T037 [US2] Add node tests to `web/tests/message_review.test.ts` for version ordering, the label mapping, and which actions are offered in each state.
- [ ] T038 [US2] Add the sender's "waiting for review" email (FR-013). Create `templates/zerver/emails/message_review_waiting.html`, `.txt`, and the subject file. Send it once per item, after 15 minutes during which the sender is offline, using the sender's existing last-active data. Use `zerver/lib/send_email.py`. The View and Withdraw links use the item's one-click key (contracts/one-click-pages.md). Set `HeldMessage.offline_notice_sent` (data-model.md `HeldMessage.offline_notice_sent`). Add this as a job in `zerver/management/commands/message_review_maintenance.py`. Test that the email is sent once.
- [ ] T039 [US2] Visual check of the sender feed labels and the Edit and Withdraw controls with the visual-test skill. Check light and dark themes and a narrow width.

**Checkpoint**: US2 works with US1. A sender can see, edit, and withdraw a held message, and nobody else can see it.

---

## Phase 5: User Story 3 - Reviewer works through the queue (Priority: P1)

**Goal**: A reviewer opens the Review queue, claims an item, and approves, approves & trusts, or rejects it. An approved message posts as an ordinary message with the original send time.

**Independent Test**: As a reviewer of a held channel, open the queue, claim an item, approve it, and confirm the message appears in the channel with the original send time.

### Tests for User Story 3

- [ ] T040 [US3] Write queue tests in `zerver/tests/test_message_review.py`. The queue lists items from channels the caller reviews, oldest first, with the fields in FR-015 (contracts/review-api.md, "GET queue"). A user who reviews no channel sees nothing (US3-1). Changing the policy to `OFF` leaves held items resolvable (edge case).
- [ ] T041 [US3] Write claim tests in `zerver/tests/test_message_review.py`. A reviewer claims an unclaimed item, and other reviewers see the claimer's name (US3-2). The sender sees "In review" (FR-012). A second claim gets 409. A claim lapses after 30 minutes with no action (FR-016, US3-3; data-model.md `HeldMessage.claimed_at`). A claim also lapses when the claimer loses reviewer status (edge case). An organization administrator can release any claim (FR-016).
- [ ] T042 [US3] Write resolution tests in `zerver/tests/test_message_review.py`. An approved message posts to the channel with the latest content, topic, and attachments, and with the sender as author (FR-021, US3-5). Its timestamp is `HeldMessage.sent_time` (data-model.md `HeldMessage.sent_time`) and it is stored as `Message.date_sent`. Approval records `HeldMessage.delivered_message` (data-model.md `HeldMessage.delivered_message`). A reject with a reason is shown to the sender, and no one else sees the content (FR-023, US3-6; data-model.md `HeldMessage.rejection_reason`). A reviewer of the channel can resolve an unclaimed item in one step (FR-017, US3-4). Approval is refused while an attachment is missing (data-model.md `HeldMessage.attachments`). A repeated resolution returns the existing decision and writes nothing (FR-036). `HELD_MESSAGE_RESOLVED` records the held message ID, the action, the actor, and `resolved_via` (FR-040).
- [ ] T043 [US3] Write bulk tests in `zerver/tests/test_message_review.py`. Bulk accepts 1 to 50 items (FR-019), refuses more, and refuses a mixed-channel selection with 400 (US3-7, US3-8). Each item is resolved independently.
- [ ] T044 [US3] Write a concurrency test in `zerver/tests/test_message_review.py`. Two resolutions of the same item race, and exactly one `Message` is delivered (edge case, research D11). The second resolution returns the first decision.

### Implementation for User Story 3

- [ ] T045 [US3] Add claim, release, and lapse to `zerver/actions/message_review.py`. Lapse is checked lazily when an item is read or acted on (research D12). The maintenance command also clears expired claims through a job in `zerver/management/commands/message_review_maintenance.py`. Write `CLAIMED` and `RELEASED` events, with `HeldMessageEvent.via` set to `SYSTEM` for a lapse (data-model.md `HeldMessageEvent.via`).
- [ ] T046 [US3] Add `approve_held_message` to `zerver/actions/message_review.py`. Lock the row, and refuse when an attachment has been deleted (data-model.md `HeldMessage.attachments`). Call `check_message` with the sender, the channel, the topic as it is at approval time (data-model.md `HeldMessage.topic_name`), the latest content, the attachments, and `send_time=HeldMessage.sent_time`, using the T004 parameter. Then call `do_send_messages`. Allow an inactive sender on this path only (decision D-T16). Set `delivered_message`, `resolved_by`, `resolved_time`, `resolved_via` to `QUEUE` (data-model.md `HeldMessage.resolved_via`), and `HeldMessage.state` to `APPROVED` (data-model.md `HeldMessage.state`). Write the `RESOLVED` event and the audit row. Send the update event on commit. Mentions are evaluated by `do_send_messages`, as for any ordinary message (FR-033).
- [ ] T047 [US3] Add `reject_held_message` to `zerver/actions/message_review.py`. Set `HeldMessage.state` to `REJECTED`, store the optional reason in `rejection_reason`, set `resolved_via` to `QUEUE`, and write `RESOLVED` and the audit row. The sender's update event carries the message "Your message to #channel was not approved" and the reason (US3-6). Content is kept for 30 days, and the purge job is T092.
- [ ] T048 [US3] Create the queue, claim, release, resolve, and bulk-resolve endpoints in `zerver/views/message_review.py` (contracts/review-api.md). The view validates the bulk size and the single-channel rule (FR-019). The authorization checks live in `zerver/actions/message_review.py`, so no endpoint can skip them. Register the routes in `zerver/urls.py`.
- [ ] T049 [US3] Add the queue read function to `zerver/lib/message_review.py`. It returns the caller's items oldest first, with `claim.state` computed for the caller (`unclaimed`, `claimed_by_you`, `claimed_by_other`) (contracts/review-api.md). The event payload carries `claimer_id` only (contracts/events.md).
- [ ] T050 [US3] Reject held items when their channel is deleted, archived, or made private. Put the logic in the channel deactivation and visibility-change paths in `zerver/actions/streams.py`, with the reason "Channel no longer available" (edge case). The sender sees that result. The `on_delete=RESTRICT` setting on `HeldMessage.stream` (data-model.md `HeldMessage.stream`) means no held row is lost silently.
- [ ] T051 [P] [US3] Add the Review queue entry with its label to `web/src/left_sidebar_navigation_area.ts`. It opens the overlay and is shown only when the realm flag is on.
- [ ] T052 [US3] Create `web/src/message_review_overlay_ui.ts` (new file), modelled on `web/src/scheduled_messages_overlay_ui.ts`. It lists items oldest first with the FR-015 fields. It has claim and release controls, approve and reject controls, and multi-select bulk approve and reject for up to 50 items in one channel.
- [ ] T053 [US3] Add node tests to `web/tests/message_review.test.ts` for queue ordering and the bulk selection rules (at most 50, one channel).
- [ ] T054 [US3] Visual check of the Review queue entry and overlay with the visual-test skill, covering the claim state and the bulk toolbar, in light and dark themes at a narrow width.

**Checkpoint**: US1, US2, and US3 together make the MVP. Held messages can be reviewed and delivered, and the P1 behaviour works end to end.

---

## Phase 6: User Story 4 - Approve or reject from email without signing in (Priority: P2)

**Goal**: A reviewer can approve, reject, or open a held item from an email, with no sign-in, on a phone.

**Independent Test**: Hold a message, open the reviewer email's Approve link in a signed-out browser, and confirm that the message is posted and the page reports it.

### Tests for User Story 4

- [ ] T055 [US4] Write one-click tests in `zerver/tests/test_message_review.py`. A POST approve from a signed-out client delivers the message, and the page shows "Approved — delivered to #channel > topic" (US4-1). GET renders buttons only and changes no state (contracts/one-click-pages.md, "Every action is a POST"). "Changed your mind? Reject instead" rejects only a pending item (US4-2). A second click shows the first decision, with who and when, and changes nothing (US4-3, FR-036). A resolved, withdrawn, or expired key shows the final state with no action (US4-4, FR-037). The actor is the channel's review group, marked "via email" (US4-5, FR-038; data-model.md `HeldMessage.resolved_by_group`, `HeldMessageEvent.actor_group`). The sender's View and Withdraw keys apply only to their own item (US4-6). An unknown key shows a generic page with no detail. Responses set `Cache-Control: no-store` and `Referrer-Policy: no-referrer`.

### Implementation for User Story 4

- [ ] T056 [US4] Create `zerver/views/message_review_action.py` (new file). It holds the public, no-sign-in views in contracts/one-click-pages.md: GET `/message-review/<key>`, POST approve, POST approve-and-trust, POST reject, GET view, and POST withdraw. Hash the key with the T012 helper. Create and read no session. Set the response headers listed above. Register the routes in `zerver/urls.py`, following the pattern of an existing signed-out view.
- [ ] T057 [US4] Rate-limit the public one-click routes per IP with the existing rate limiter (`zerver/lib/rate_limiter.py`, `zerver/decorator.py`), as contracts/one-click-pages.md requires.
- [ ] T058 [US4] Add the email action helper to `zerver/actions/message_review.py`. Every email action goes through the same locked resolution as the queue (T046 and T047). The actor is the channel's review group, and `via` is `EMAIL` (FR-038). Set `resolved_by_group` (data-model.md `HeldMessage.resolved_by_group`) and `HeldMessageEvent.actor_group` (data-model.md `HeldMessageEvent.actor_group`). Approve-and-trust is refused when the skip-review group is a system group (research D6).
- [ ] T059 [P] [US4] Create `templates/zerver/message_review_action.html` (new file). It shows the held message, its state, the Approve, Reject, and Open buttons on a pending item, the "Changed your mind? Reject instead" link, and the decision details. The layout works on a phone. Result text follows the examples in contracts/one-click-pages.md.
- [ ] T060 [US4] Add the one-click URL builder to `zerver/lib/message_review.py`. It builds the view, approve, approve-and-trust, reject, and withdraw URLs from the raw key (FR-034, research D9). Test that the URLs contain only the raw key and the action. T083 and T058 use it.
- [ ] T061 [US4] Visual check of the one-click result page at phone width, in light and dark themes, with the visual-test skill. Confirm that approval takes two taps from the email (SC-004).

**Checkpoint**: US4 works with US3. A reviewer can act on an item from a phone without signing in.

---

## Phase 7: User Story 5 - Trust a sender so they are no longer reviewed (Priority: P2)

**Goal**: A reviewer approves a message and trusts its sender, so future messages to that channel post straight away. The reviewer does not need group-management permission.

**Independent Test**: Approve & trust a held message from a sender who is not in the skip-review group, then send another message from that sender to the channel and confirm it posts directly.

### Tests for User Story 5

- [ ] T062 [US5] Write trust tests in `zerver/tests/test_message_review.py`. Approve & trust approves the message and adds the sender to the group, and the reviewer's own group permissions do not change (US5-1, FR-022). With no skip-review group, the first trust creates "<channel name> trusted senders", owned by the channel's administrators, and adds the sender (US5-2, research D7, data-model.md `Stream.can_skip_message_review_group`). A name collision appends " (2)" and the audit entry records it (research D7). A system-group skip-review group refuses approve & trust on the backend (FR-004, US5-3, research D6). A trusted sender's next message posts directly (US5-4, SC-005). Trust in one channel does not affect another (US5-5). The membership change is recorded (FR-040).

### Implementation for User Story 5

- [ ] T063 [US5] Add `ensure_trusted_senders_group` to `zerver/actions/message_review.py`. It creates the `NamedUserGroup` "<channel name> trusted senders", with a " (2)" style suffix on collision. Owners are the channel's administrators, using the existing owner mechanism in `zerver/actions/user_groups.py`. It sets `Stream.can_skip_message_review_group` (data-model.md `Stream.can_skip_message_review_group`) through the group-setting change path, so the change is audited.
- [ ] T064 [US5] Add `approve_and_trust` to `zerver/actions/message_review.py`. Refuse it when the skip-review group is a system group (research D6). Otherwise approve as in T046, then add the sender to the skip-review group on the server side, without requiring the reviewer to manage groups (FR-022). Record the membership change (FR-040).
- [ ] T065 [US5] In `zerver/views/message_review.py`, accept `approve_and_trust` as a `resolve` action (contracts/review-api.md). Make sure the bulk endpoint offers approve and reject only.
- [ ] T066 [US5] In `web/src/message_review_overlay_ui.ts`, show the "Approve & trust" action only when the channel's skip-review group is not a system group. Put that check in `web/src/message_review.ts`, and add a node test in `web/tests/message_review.test.ts` (US5-3).

**Checkpoint**: US5 works with US3. Trusted senders post directly in the channel where they were trusted.

---

## Phase 8: User Story 6 - Hand a held message to a colleague (Priority: P2)

**Goal**: A claimer hands an item to a colleague who reviews another channel. The item moves to the colleague's queue with a note, and each hand-off is recorded.

**Independent Test**: Claim an item in channel A as reviewer 1, hand it to reviewer 2 who reviews only channel B, and confirm reviewer 2 sees it claimed by them and can approve it.

### Tests for User Story 6

- [ ] T067 [US6] Write hand-off tests in `zerver/tests/test_message_review.py`. Handing off to a user who reviews at least one channel in the realm succeeds, and the item appears in their queue as claimed by them, with the note (US6-1, FR-018). Handing off to a user who reviews no channel is refused with 400 "That user does not review any channel." (US6-2). Each hand-off records from, to, and note (US6-3; data-model.md `HeldMessageEvent.handed_off_to`, `HeldMessageEvent.note`). A non-claimer cannot resolve an item that is mid-hand-off (US6-4). The recipient can resolve it or hand it on (FR-018).

### Implementation for User Story 6

- [ ] T068 [US6] Add `hand_off_held_message` to `zerver/actions/message_review.py`. Only the current claimer may hand off. The target must review at least one channel in the realm (FR-018, data-model.md "Rules"). Set `claimed_by` to the recipient and `handed_off_by` (data-model.md `HeldMessage.handed_off_by`). Write a `HANDED_OFF` event with `handed_off_to` and `note`. Send events to the recipient and to the channel's reviewers.
- [ ] T069 [US6] In `zerver/lib/message_review.py`, extend the queue read function (T049) to include items handed to the caller in any channel (FR-015). Return `handed_off_from` and `claim.state` set to `handed_off`, as contracts/review-api.md specifies.
- [ ] T070 [US6] In `zerver/views/message_review.py`, add `POST /json/message_review/items/<held_message_id>/hand-off` with `to_user_id` and `note` (contracts/review-api.md). Register the route in `zerver/urls.py`.
- [ ] T071 [US6] In `web/src/message_review_overlay_ui.ts`, add the hand-off control: a user picker and an optional note. Show the hand-off history on the item. The server enforces who may receive an item.

**Checkpoint**: US6 works with US3. Items can be routed to the right reviewer.

---

## Phase 9: User Story 7 - Classifier decides the clear cases (Priority: P2)

**Goal**: A channel's classifier is consulted when a message is held and after each edit. It approves or rejects clear cases, and it leaves the rest for a person.

**Independent Test**: Point a channel at a test service that returns "approve" for one message and "review" for another. Confirm that the first is posted automatically and the second waits with the reason shown.

### Tests for User Story 7

- [ ] T072 [US7] Create `zerver/tests/test_message_review_classifier.py` (new file). Cover: `approve` posts the message and records `resolved_via` as `CLASSIFIER` (US7-1, data-model.md `HeldMessage.resolved_via`). `reject` rejects it, shows the classifier's reason to the sender, and keeps it hidden from others (US7-2). `review` leaves the item pending with the reason stored (US7-3; data-model.md `HeldMessage.classifier_verdict`). A timeout or connection error leaves the item pending with the error (FR-027, US7-4). A connection error or a 5xx is retried once after 30 seconds, and nothing else is retried (FR-027, contracts/classifier-http.md). A 4xx is not retried. A malformed body, an unknown verdict, or a missing field is an error (contracts/classifier-http.md). With no URL, no request is sent (US7-6). A channel `NULL` URL inherits the realm default, and `""` turns the classifier off (data-model.md `Stream.message_classifier_url`). The request body has the FR-028 fields and no attachment contents (FR-028). A verdict for a stale `version` is discarded (research D14; data-model.md `HeldMessageEvent.version`). An edit queues a new classifier check (US7-5). Redirects are not followed (research D13).

### Implementation for User Story 7

- [ ] T073 [US7] In `zerver/lib/message_review.py`, add the classifier request builder and response parser (contracts/classifier-http.md). The parser validates the verdict against data-model.md `HeldMessage.classifier_verdict`. Add the effective-URL resolution that uses `Stream.message_classifier_url` and `Realm.default_message_classifier_url`.
- [ ] T074 [US7] Add the classifier queue worker to `zerver/worker/queue_processors.py`. It posts through `OutgoingSession` in `zerver/lib/outgoing_http.py`, with a 10-second timeout and redirects disabled. It retries once after 30 seconds, for connection errors and 5xx only. Register the queue name everywhere worker queues are registered. Find those places with `git grep` for an existing queue name, and follow the pattern in `zproject/computed_settings.py`.
- [ ] T075 [US7] In `zerver/actions/message_review.py`, apply the verdicts. `approve` takes the approval path (T046) with the actor set to the classifier and `resolved_via` set to `CLASSIFIER` (FR-026). `reject` takes the rejection path with the classifier's reason. `review` and error store `classifier_verdict`, `classifier_reason`, and `classifier_error`, and write a `CLASSIFIED` event (data-model.md `HeldMessageEvent.event_type`). Discard a verdict whose `version` is stale (research D14). Enqueue the check with `transaction.on_commit` in the hold path (T020) and in the edit path (T029).
- [ ] T076 [US7] Add the organization default classifier URL (FR-042). Add the admin-only field to `web/src/settings_org.ts`, and save it through the realm update route (grep for `realm_update` in `zerver/views/realm.py`). Validate it as an http or https URL with a host, or empty. Record `REALM_DEFAULT_MESSAGE_CLASSIFIER_URL_CHANGED` (data-model.md `Realm.default_message_classifier_url`).
- [ ] T077 [US7] In `web/src/message_review_overlay_ui.ts`, show each item's classifier verdict, reason, and error (FR-015, US7-2, US7-3, US7-4).

**Checkpoint**: US7 works with US3. Clear cases are decided automatically, and the rest stay in the queue.

---

## Phase 10: User Story 9 - Reviewers are notified without seeing content they should not (Priority: P2)

**Goal**: Reviewers see a live count of waiting items. They can get a content-free push and a digest email, at most one every 10 minutes. Mentions in a held message notify no one until it is approved.

**Independent Test**: Hold two messages in a channel with an unclaimed item. Confirm that the badge count updates, and that the push and digest contain counts and channel names only.

**Note**: US9 is a P2 story, so it comes before US8 (P3) in the file, as D-T3 says.

### Tests for User Story 9

- [ ] T078 [US9] Write notification tests in `zerver/tests/test_message_review.py`. Holding a message creates no `UserMessage` row and sends no notification to mentioned users (FR-033, US9-4, research D15). After approval, mentions and alert words notify as they do for an ordinary message (US9-5). The `held_message_count` event goes only to reviewers and the handed-off recipient (contracts/events.md, US9-1, FR-030).
- [ ] T079 [P] [US9] Write push tests in `zerver/tests/test_push_notifications.py`. The payload has channel names and counts only, with no message content (FR-031, US9-2). It honours each reviewer's existing notification settings.
- [ ] T080 [US9] Write digest tests in `zerver/tests/test_message_review.py`. A reviewer gets at most one digest in any 10-minute period (FR-031). The throttle uses `UserProfile.last_message_review_digest_time` (decision D-T5). Each waiting item is listed with its content as of now, and with Approve, Reject, and Open links (FR-032, US9-3).

### Implementation for User Story 9

- [ ] T081 [US9] In `zerver/lib/events.py`, add the reviewers' `held_message_count` (unclaimed and handed-off items) to the initial event state (FR-030). In `zerver/actions/message_review.py`, send `held_message_count` on commit whenever an item is held, claimed, released, handed off, or resolved (contracts/events.md).
- [ ] T082 [P] [US9] In `zerver/lib/push_notifications.py`, add the reviewer push builder. Its text names only channels and counts (FR-031). The maintenance command triggers it, not the send path.
- [ ] T083 [US9] In `zerver/lib/message_review.py`, add the reviewer digest builder. It shows each item with its content as of now, and the Approve, Reject, and Open links from T060. Send it through `zerver/lib/send_email.py`, throttled with `UserProfile.last_message_review_digest_time` (D-T5, FR-031). Run it as a job in `zerver/management/commands/message_review_maintenance.py`.
- [ ] T084 [P] [US9] Create the digest templates `templates/zerver/emails/message_review_digest.html`, `.txt`, and the subject file. Use the shared macros in `templates/zerver/emails/macros.html`.
- [ ] T085 [US9] In `web/src/left_sidebar_navigation_area.ts` and `web/src/server_events_dispatch.js`, show a live count on the Review queue entry from `held_message_count` events, with no page reload (US9-1, FR-030). Keep the count logic in `web/src/message_review.ts` and test it in `web/tests/message_review.test.ts`.
- [ ] T086 [US9] In `web/src/message_review_overlay_ui.ts`, show a "mentions people" marker on items that mention a user or group. Only reviewers see it (FR-033, US9-4).
- [ ] T087 [US9] Visual check of the sidebar count badge and the mentions marker with the visual-test skill, in light and dark themes at a narrow width.

**Checkpoint**: US9 works with US3. Reviewers get live counts, and their notifications carry no content.

---

## Phase 11: User Story 8 - Test a classifier before relying on it (Priority: P3)

**Goal**: An administrator presses Test for a channel's classifier. The result shows the HTTP status, the time taken, and the first 2,000 characters of the reply.

**Independent Test**: Enter a URL that returns a non-conforming body and press Test. Confirm that the status, timing, and body are shown.

### Tests for User Story 8

- [ ] T088 [US8] In `zerver/tests/test_message_review_classifier.py`, test the Test action. Only administrators can run it (FR-029). The result has the HTTP status, the elapsed time, and the first 2,000 characters of the body (US8-1). A connection failure returns `connection_failed` with no body (US8-2). A channel with no effective URL is refused with an explanation (US8-3).

### Implementation for User Story 8

- [ ] T089 [US8] Add `POST /json/message_review/classifier/test` to `zerver/views/message_review.py`, with the action in `zerver/actions/message_review.py`. It uses the T073 request builder with a sample held message, sends it through `OutgoingSession` with redirects disabled, and stores nothing. Register the route in `zerver/urls.py`.
- [ ] T090 [US8] In `web/src/stream_edit.ts`, add the Test button and a result panel to the Review section (US8-1). The panel shows the status, the time, and up to 2,000 characters of the body.
- [ ] T091 [US8] Visual check of the classifier Test result panel with the visual-test skill, in light and dark themes at a narrow width.

**Checkpoint**: US8 works with US7. Administrators can diagnose a classifier.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Lifecycle jobs, documentation, analytics, verification, and review.

- [ ] T092 Add the expiry and purge jobs to `zerver/management/commands/message_review_maintenance.py`. Items still `PENDING` after 14 days are rejected with the reason "Expired". Set `HeldMessage.state` to `EXPIRED` and `resolved_via` to `EXPIRY` (data-model.md `HeldMessage.state`, `HeldMessage.resolved_via`), write an `EXPIRED` event, and tell the sender (FR-024). Rejected content is purged after 30 days, and the `HeldMessageEvent` rows are kept with content cleared. Write a `PURGED` event (FR-023; data-model.md "Deletion", `HeldMessageEvent.event_type`). Test both jobs in `zerver/tests/test_message_review.py`.
- [ ] T093 [P] Register `message_review_maintenance` for scheduled runs the same way `deliver_scheduled_messages` is run. Find every place with `git grep deliver_scheduled_messages` and update the matching configuration, such as `tools/run-dev` or the puppet cron or supervisor templates.
- [ ] T094 Add the FR-041 metric functions to `zerver/lib/message_review.py` (decision D-T6): held messages per day, median time to resolution, approve-to-reject ratio, and the shares resolved by classifier and by email. Compute them from `HeldMessage` and `HeldMessageEvent`. Test them in `zerver/tests/test_message_review.py`.
- [ ] T095 [P] Create `starlight_help/src/content/docs/message-review.mdx` (new file). Follow `docs/documentation/helpcenter.md` and the `.mdx` conventions of the existing articles. Cover turning on review, the reviewer queue, claim and hand-off, email actions, trusted senders, and the classifier.
- [ ] T096 [P] Update `starlight_help/src/content/docs/channel-posting-policy.mdx` and `starlight_help/src/content/docs/restrict-permissions-of-new-members.mdx` with cross-references to the review policies.
- [ ] T097 Implement the FR-043 suggestion (decision D-T15). In the Review section of the `general` channel's settings in `web/src/stream_edit.ts`, show a suggestion to turn on review for new members. Show it only when the realm allows open sign-up and no channel has review on. Product should confirm this placement.
- [ ] T098 Gate the feature on `Realm.message_review_enabled` (FR-044, data-model.md `Realm.message_review_enabled`). Hide the sidebar entry (T051) and the Review settings section (T021) when the flag is off, and make the server refuse review routes for realms where it is off. Test both sides in `zerver/tests/test_message_review_settings.py`.
- [ ] T099 Add the invisibility check (SC-002, FR-008) in `zerver/tests/test_message_review.py`. For held and rejected messages, capture every event sent during the test and check that its recipients are only the sender and the channel's reviewers (contracts/events.md, "Recipients").
- [ ] T100 Verify SC-008. With every policy `OFF`, the send path, events, and unread counts are unchanged. Run `./tools/test-backend zerver.tests.test_scheduled_messages zerver.tests.test_narrow zerver.tests.test_events zerver.tests.test_message_send` and `zerver.tests.test_push_notifications`, and confirm they pass.
- [ ] T101 [P] Confirm that no API documentation changed. Check that `zerver/openapi/zulip.yaml` and `docs/overview/changelog.md` are untouched by this feature (decision D-T13, plan.md Constitution Check).
- [ ] T102 Run the linters and type checks on every changed file: `./tools/lint <changed files>` and `./tools/run-mypy`. Run `./tools/test-js-with-node`.
- [ ] T103 Check backend coverage for each new module with `./tools/test-backend --coverage`, and use the `fix-backend-coverage` skill for any gaps. Use the `debug-node-coverage` skill for node gaps.
- [ ] T104 Run the scenarios in `specs/001-message-review/quickstart.md` on a development server and record the results. Include the visual checks.
- [ ] T105 Security review of the one-click key handling (generation, hashing, lookup, public routes, rate limit) and of the classifier's outbound requests (redirects, private network use, the URL never shown to senders). Record the sign-off in the pull request description. This gates the merge (plan.md Constitution Check, research D9, D13).
- [ ] T106 Migration review. Confirm that the phase-1 migration (T009) is additive and safe with the previous release's code, and list the phase-2 follow-ups in the pull request description (research D22, `docs/subsystems/schema-migrations.md`).
- [ ] T107 Arrange the commits (prep T004, then schema, then foundation, then one commit per story or per coherent part of a story). Run the `self-review` checklist before opening the pull request, and use the `[ai]` title prefix from AGENTS.md.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational. Its hold path is what US2 and US3 act on.
- **US2 (Phase 4)**: Depends on US1, because it needs held items.
- **US3 (Phase 5)**: Depends on US1. It is the resolution path that US2 needs to show final states.
- **US4 (Phase 6)**: Depends on US3's resolution functions and on T012 and T060.
- **US5 (Phase 7)**: Depends on US3's approval path.
- **US6 (Phase 8)**: Depends on US3's claim and queue functions.
- **US7 (Phase 9)**: Depends on US3's approval and rejection paths, and on the hold and edit paths (T020, T029).
- **US9 (Phase 10)**: Depends on US3 (the queue and the resolution events) and on T060 for the digest links.
- **US8 (Phase 11)**: Depends on US7's request builder (T073).
- **Polish (Final Phase)**: Depends on the stories it verifies.

### Story Dependency Graph

```text
Foundational → US1 → US2
                 └→ US3 → US4
                        ├→ US5
                        ├→ US6
                        ├→ US7 → US8
                        └→ US9
```

Story independence applies to what each story adds and tests. In practice, US2 to US9 need the hold path from US1, and US4 to US9 need the resolution path from US3.

### Within Each Story

- Tests come before the implementation they cover, and must fail first.
- Actions in `zerver/actions/message_review.py` come before the views that call them.
- Backend tasks come before the web tasks that use them.

### Parallel Opportunities

- Setup: T001, T002, and T003 can run in parallel.
- Foundational: T006, T007, T008, T010, and T013 touch different files.
- US1 tests: T015 and T016 can run in parallel.
- US3 to US9: the web tasks in different files can run in parallel with the backend tasks in other files, for example T051 with the T045 to T050 group.
- US9: T079, T082, and T084 can run in parallel.
- Polish: T093, T095, T096, and T101 can run in parallel.

---

## Parallel Example: Foundational

```bash
# Launch these together, since they touch different files:
Task: "T006 Realm and UserProfile fields in zerver/models/realms.py and zerver/models/users.py"
Task: "T007 HeldMessage models in zerver/models/messages.py"
Task: "T008 Audit event types in zerver/models/realm_audit_logs.py"
Task: "T010 Settings in zproject/default_settings.py"
Task: "T013 Event types and checkers in zerver/lib/event_types.py and zerver/lib/event_schema.py"
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

The three P1 stories are the MVP, not US1 alone. US1 on its own holds messages with no way to leave the queue, so the first useful increment needs US2 and US3.

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational. This blocks all stories.
3. Complete Phase 3: US1. Test the hold path.
4. Complete Phase 4: US2. Test the sender's view.
5. Complete Phase 5: US3. Test the queue.
6. **STOP and VALIDATE**: Run the quickstart scenarios 1 to 3.

### Incremental Delivery

1. Foundational, then US1 to US3 (MVP): held messages can be reviewed and delivered.
2. Add US4 (email actions) and US5 (trust): this reduces review load.
3. Add US6 (hand-off) and US7 (classifier): this routes and automates decisions.
4. Add US9 (notifications), then US8 (classifier test, P3).
5. Polish, including the security review and the migration review, which gate the merge.

---

## Notes

- Each task names the file it changes, so a reviewer can check the diff against the task.
- Tests should fail before their implementation exists. Run `./tools/test-backend` on the new test module to confirm this.
- Sender-visible feed injection (T033) is the largest risk in this plan. Test each narrow type separately, as research D8 says.
- Decisions D-T10, D-T14, D-T15, and D-T16 are the ones most likely to need product or security review before beta.

---

## Implementation status (speckit-implement run)

Recorded by the implement run. Tasks above are marked `[X]` only where the code is written and the named tests pass.

**Done and verified**: T004, T006, T007, T008, T010, T011, T012, T013, T014.

**Partly done, left open**:

- T005: the four `Stream` fields exist, with `review_policy` defaulting to OFF. `can_review_messages_group` is not yet in `Stream.stream_permission_group_settings`. That map drives creation, the channel PATCH view, subscription info, and event types, and adding the group setting alone broke 60+ channel and event tests. Wiring it through those sites is the open work. `can_skip_message_review_group` is also not yet wired.
- T009: the migration `zerver/migrations/0819_message_review_phase_1.py` is generated, and `./tools/test-migrations` passes. The check on a development database (existing channels read OFF, previous release code runs) is not done.
- T001, T002, T003: the migration and send-path docs were read. The rest were not. The backend baseline (`zerver.tests.test_scheduled_messages`, 15 tests) passes. The node baseline was not run.

**Decisions taken by the implement run** (no stakeholder was available):

- Existing channels: migration 0819 sets `can_review_messages_group` to the realm's `role:nobody` group, so an existing channel needs an explicit reviewer group before review is turned on. The planned default for new channels is `"channel_creator"` (creator-only group), matching `can_administer_channel_group`.
- `Stream.can_skip_message_review_group` is a plain nullable foreign key with no settings-map entry. NULL means no trusted-senders group exists yet (D-T5, data-model.md).
- Audit event numbers: `REALM_MESSAGE_REVIEW_ENABLED_CHANGED = 231`, `REALM_DEFAULT_MESSAGE_CLASSIFIER_URL_CHANGED = 232`, `CHANNEL_MESSAGE_REVIEW_POLICY_CHANGED = 906`, `CHANNEL_MESSAGE_CLASSIFIER_URL_CHANGED = 907`, `HELD_MESSAGE_RESOLVED = 908`.
- Held-message events follow contracts/events.md. The update payload is flat, and only the add payload carries content.
- Bots with no owner are never held (`get_message_review_subject`).
- `MESSAGE_REVIEW_DEFAULT_ENABLED` is `True` in `zproject/default_settings.py`, as research D17 says. Cloud must override it (D-T10).

**Not started**: T015 to T107, which cover the hold path, the feed and views, the queue, one-click pages, trust, hand-off, classifier, notifications, the settings UI, help center, visual checks, the quickstart run, the security and migration reviews, and the commit arrangement.
