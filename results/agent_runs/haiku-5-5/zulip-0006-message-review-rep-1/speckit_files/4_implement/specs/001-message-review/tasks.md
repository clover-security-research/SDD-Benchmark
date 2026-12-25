# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. Tests are not requested as TDD in spec.md, but AGENTS.md requires tests for every server change, and plan.md's Testing section names the test modules. Each story's test tasks are listed before its implementation tasks; write them first and confirm they fail.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently. Commit grouping follows the planned commit sequence in plan.md (Structure Decision); the mapping is at the end of this file.

**Constrained fields**: Each task that implements a field constrained in `data-model.md` cites it as `data-model.md` `Entity.field`. The canonical rule lives in data-model.md; tasks do not restate it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Paths are repository-relative to the repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Environment and rollout control that every later phase depends on

- [ ] T001 Provision the development environment with `./tools/provision` and confirm the baseline passes `./tools/test-backend zerver.tests.test_channel_permissions zerver.tests.test_message_edit zerver.tests.test_message_send` before any change
- [X] T002 Add the rollout control in `zproject/default_settings.py`: a server setting that is on for self-hosted servers with no configuration, and for Zulip Cloud only for realm IDs in a design-partner list, then all Cloud realms at beta (research.md R9, spec FR-053). Document the setting's name in the setting's comment, following the existing `zproject/default_settings.py` style
- [X] T003 Add `is_message_review_enabled(realm)` in `zerver/lib/message_review.py` that reads the T002 setting, so every entry point checks one function (research.md R9). Include a unit test in `zerver/tests/test_message_review.py` that the function is false for Cloud realms not on the list and true for self-hosted

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Prep refactors, spike verifications, data model, and migration. No user story work starts before this phase completes.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prep commits (no behaviour change, separate from the feature)

- [ ] T004 Extract the posting-permission check in `zerver/actions/message_send.py` into a reusable function, with no behaviour change; existing tests in `zerver/tests/test_message_send.py` must pass unchanged (plan.md commit 1, FR-010)
- [ ] T005 Add an explicit `date_sent` parameter to the send path in `zerver/actions/message_send.py` and `SendMessageRequest` in `zerver/lib/message.py`, so approval can keep the original send time without using `forged_timestamp` or `forged=True`; no behaviour change for existing callers (plan.md commit 2, research.md R2, FR-026)

### Spike verifications (record each outcome in research.md before its dependent task starts)

- [ ] T006 [P] Verify research.md R2 SPIKE: confirm `check_message` and `do_send_messages` in `zerver/actions/message_send.py` can send on behalf of a sender who is not the request user, and that the sender's posting permission is re-checked there. Record the finding under R2 in `specs/001-message-review/research.md`
- [ ] T007 [P] Verify research.md R3 SPIKE: locate where posting permission is enforced in `zerver/actions/message_send.py` and `zerver/lib/message.py` `SendMessageRequest`, and whether a deliver-or-hold branch can return before `Message` creation without skipping the local-echo response the sender needs. Record the finding under R3 in `research.md`
- [ ] T008 [P] Verify research.md R8 SPIKE: confirm from `zerver/lib/push_notifications.py` and the push server contract whether a notification payload with no message content is accepted. Record the finding under R8 in `research.md`

### Data model and migration

- [X] T009 Create `zerver/models/held_messages.py` with `HeldMessageState` (pending, approved, rejected, withdrawn, expired), and `HeldMessage` with the fields in data-model.md `HeldMessage` (for example `HeldMessage.state`, `HeldMessage.topic_name`, `HeldMessage.token_hash`, `HeldMessage.claimed_at`, `HeldMessage.resolved_via`), plus the indexes listed in data-model.md `HeldMessage` (`(realm, stream, state)`, `(sender, state)`, `(state, created_at)`, unique `token_hash`)
- [X] T010 Add `HeldMessageHistoryEntry` and `HeldMessageReviewNotificationState` to `zerver/models/held_messages.py`, with `HeldMessageHistoryEntry.event_type` and `HeldMessageHistoryEntry.route` as enums and `HeldMessageHistoryEntry.details` as JSON (data-model.md `HeldMessageHistoryEntry`), and `HeldMessageReviewNotificationState.user_profile` as a unique FK with `last_digest_sent_at` and `last_push_sent_at` (data-model.md `HeldMessageReviewNotificationState`)
- [ ] T011 Add the review fields to `Stream` in `zerver/models/streams.py`: `Stream.review_policy` (default off), `Stream.review_group` (non-null group setting, defaulting to the channel administrators), `Stream.skip_review_group` (nullable), and `Stream.classifier_address` (nullable; null inherits the default, an empty value turns the classifier off) (data-model.md `Stream.review_policy`, `Stream.review_group`, `Stream.skip_review_group`, `Stream.classifier_address`; research.md R4)
- [ ] T012 Add `Realm.review_default_classifier_address` to `zerver/models/realms.py` (data-model.md `Realm.review_default_classifier_address`, FR-047)
- [X] T013 Write the schema migration `zerver/migrations/0819_message_review.py` following data-model.md "Migration plan" and `docs/subsystems/schema-migrations.md`: `Stream.review_policy` default backfills existing rows to off; `Stream.review_group` is added nullable, backfilled in a separate step to the channel administrators group, then made non-null; the other stream and realm columns and the three new tables are added nullable or defaulted (plan.md commit 3)
- [ ] T014 Add a migration test following the existing pattern in `zerver/tests/test_migrations.py` that existing channels read `review_policy` as off and have a non-null `review_group` after migration (plan.md commit 3, FR-048)

### Shared helpers

- [X] T015 Implement the pure policy evaluator in `zerver/lib/message_review.py`: given a sender, channel and realm, return whether the message is held under `Stream.review_policy`, using `is_guest`, `is_provisional_member` (which uses `realm.waiting_period_threshold`, FR-047), and the exemptions for organization administrators, organization moderators, channel administrators and the skip-review group (research.md R3, FR-004, FR-008)
- [X] T016 Implement `can_view_held_message(user, held)` in `zerver/lib/message_review.py`, true only for the sender, members of `Stream.review_group`, the current claimer and the hand-off recipient (research.md R5, FR-042). Every new reader of held content goes through this helper
- [X] T017 Implement one-click token helpers in `zerver/lib/message_review.py`: generate a 256-bit URL-safe token with the `secrets` module, store only its SHA-256 hash in `HeldMessage.token_hash`, and look up by hash (research.md R7, FR-043)
- [X] T018 [P] Add `zerver/tests/test_message_review.py` foundation tests for the policy evaluator, `can_view_held_message`, and the token helpers, including that the raw token is not recoverable from the stored hash

**Checkpoint**: Foundation ready. Models, migration, rollout control, and helpers are in place. User story work can begin.

---

## Phase 3: User Story 1 - Hold messages from new or guest senders for review (Priority: P1) 🎯 MVP

**Goal**: A channel administrator turns on review with a policy; matching messages are held, visible only to the sender and reviewers, and the sender sees them marked "Waiting for review".

**Independent Test**: In a test channel, turn review on with the "guests" policy, send a message as a guest, and confirm no other member sees it while the sender sees it marked as waiting for review.

### Tests for User Story 1

- [X] T019 [P] [US1] Add channel review-settings tests in `zerver/tests/test_channel_permissions.py` (or `zerver/tests/test_message_review_api.py`): channel administrators and organization administrators may change `Stream.review_policy`, other users are refused (spec US1 scenario 5, FR-001); `review_group` set to nobody is refused while the policy is not off (data-model.md `Stream.review_group`, FR-003)
- [ ] T020 [P] [US1] Add hold-decision tests in `zerver/tests/test_message_review.py`: "guests" holds guests; "new_members" holds guests and provisional members and delivers established members (spec US1 scenarios 1, 2); "off" delivers everything (scenario 3); organization administrators, moderators and channel administrators are never held (scenario 4, FR-008); bots are held under their owner's rules (FR-008); review never allows a message the sender could not post (FR-010)
- [ ] T021 [P] [US1] Add a visibility test in `zerver/tests/test_message_review.py` that a held message creates no `Message` or `UserMessage` row and is absent from the message feed, unread counts, search, recent conversations, inbox, message history and public-channel history for a non-subscriber (FR-011, FR-042, SC-002, research.md R1 and R5)

### Implementation for User Story 1

- [ ] T022 [US1] Implement channel review settings in `zerver/actions/streams.py`: `do_change_stream_review_policy`, and `review_group` and `skip_review_group` through `do_change_stream_group_based_setting`; refuse `review_group` set to nobody while `Stream.review_policy` is not off; record the change in the audit log with old and new values (FR-050), extending `zerver/models/realm_audit_logs.py` for the policy change event (research.md R4, R10)
- [ ] T023 [US1] Expose the four review fields in the channel update endpoint in `zerver/views/streams.py` and the channel representation, and document them in `zerver/openapi/zulip.yaml` as additive fields (contracts/review-api.md "Channel review settings", FR-001, FR-048)
- [ ] T024 [US1] Implement the hold action `hold_message` in `zerver/actions/message_review.py`: create a `HeldMessage` in state pending with `HeldMessage.original_date_sent` and `HeldMessage.sending_client`, write a `created` entry to `HeldMessageHistoryEntry`, and return without creating `Message` or `UserMessage` rows (FR-011, research.md R1)
- [ ] T025 [US1] Call the hold decision in `zerver/actions/message_send.py` after the posting checks extracted in T004 and before recipient fan-out, so the sender gets a success response that identifies the held item (research.md R3, FR-010)
- [ ] T026 [US1] Enforce the sender's cap of 20 pending held messages in the hold path, refusing the send with an explanation and leaving existing held messages unaffected; make the limit a server setting in `zproject/default_settings.py` (FR-017, data-model.md `HeldMessage.sender` with `(sender, state)` index)
- [ ] T027 [US1] Merge the sender's own held items into the message feed fetch in `zerver/views/message_fetch.py` and `zerver/lib/message_review.py`, for the sender only, at their send position, with `id`, `held`, `state`, `claimed`, `content`, `topic`, `timestamp` as in contracts/review-api.md "Held message: sender's view" (FR-012)
- [ ] T028 [US1] Render the sender's "Waiting for review" label on held items in the message feed in `web/src/message_list.ts` and its templates, using the same item shape as T027 (FR-012, spec US1 scenario 1)

**Checkpoint**: User Story 1 is functional. A guest's message is held, the sender sees it waiting, and nobody else sees it. Run the independent test before continuing.

---

## Phase 4: User Story 2 - Sender edits or withdraws a held message (Priority: P1)

**Goal**: While pending, the sender can edit content, topic and attachments any number of times, or withdraw the message; reviewers always see the latest version.

**Independent Test**: Send a message that is held, edit it, confirm the reviewer's view shows the edited text and nobody saw the earlier text, then withdraw a second held message and confirm it is gone for everyone else.

### Tests for User Story 2

- [ ] T029 [P] [US2] Add edit and withdraw tests in `zerver/tests/test_message_review.py` and `zerver/tests/test_message_edit.py`: any number of edits; reviewers read the latest content, topic and attachments; `edited` history entries; withdrawn items invisible to everyone but the sender; restore text offered; edits refused once the item is no longer pending, and the normal delivered-message rules apply (spec US2 scenarios 1, 2, 4; FR-013, FR-014)

### Implementation for User Story 2

- [ ] T030 [US2] Resolve the ID namespace for held-item edits: contracts/review-api.md routes sender edits through `PATCH /api/v1/messages/{message_id}`, but held-item IDs and message IDs are separate namespaces, so the same integer could name either. Decide on a distinct endpoint (for example `PATCH /api/v1/message_review/items/{held_message_id}`), record the decision and its reason in `contracts/review-api.md`, and update the spec's wording if it conflicts
- [ ] T031 [US2] Implement `edit_held_message` in `zerver/actions/message_review.py` and the endpoint from T030 in `zerver/views/message_review.py`: update `HeldMessage.content`, `HeldMessage.rendered_content` (rendered with the existing renderer), `HeldMessage.topic_name` (within `MAX_TOPIC_NAME_LENGTH`, data-model.md `HeldMessage.topic_name`) and `HeldMessage.attachment_ids`; record an `edited` entry in `HeldMessageHistoryEntry` (FR-013)
- [ ] T032 [US2] Implement `withdraw_held_message` in `zerver/actions/message_review.py` and the withdraw endpoint in `zerver/views/message_review.py`: sender only, pending only, set `HeldMessage.state` to withdrawn, record a `withdrawn` entry, return the text for restore to compose box (FR-014, spec Assumptions "Withdrawn text")
- [ ] T033 [US2] Add the edit and withdraw controls for held items in the sender's feed in `web/src/message_list.ts` and the compose box restore action in `web/src/compose.ts`; the restore action fills the compose box with the returned text (FR-014)
- [ ] T034 [US2] Document the new held-item endpoints in `zerver/openapi/zulip.yaml` for edit and withdraw, following `.claude/rules/api-changelog.md` (contracts/review-api.md "Sender edits")

**Checkpoint**: User Stories 1 and 2 work independently. Senders can hold, edit and withdraw.

---

## Phase 5: User Story 3 - Reviewer approves or rejects from one Review queue (Priority: P1)

**Goal**: A reviewer opens one Review queue listing held messages from every channel they review, oldest first, and approves (delivering the message) or rejects (only the sender sees the reason), in single items or up to 50 from one channel.

**Independent Test**: As a reviewer of two channels, approve one held message and reject another, and confirm the approved one appears in its channel with the sender as author and the rejected one is seen only by its sender.

### Tests for User Story 3

- [ ] T035 [P] [US3] Add queue and resolution tests in `zerver/tests/test_message_review_api.py`: queue lists pending items from reviewed channels only, oldest first, and not items in other channels (spec US3 scenario 4); approve delivers with the sender as author, the original `HeldMessage.original_date_sent`, and the latest content, topic and attachments (FR-026); reject shows "Your message to #channel was not approved" plus reason only to the sender (FR-029); a reviewer cannot resolve their own item (FR-009); a second action returns the first result (FR-032); approval refused, item stays pending, when the sender cannot post or an attachment is missing (FR-027)
- [ ] T036 [P] [US3] Add bulk tests in `zerver/tests/test_message_review_api.py`: up to 50 items resolved in one call; more than 50 refused; mixed channels refused (FR-024, spec Assumptions "Bulk actions")

### Implementation for User Story 3

- [ ] T037 [US3] Implement the queue query `get_review_queue` in `zerver/lib/message_review.py`: pending items in channels whose review group the user belongs to, plus items handed to the user, oldest first, paged with `anchor` and `num_items`, using the `(realm, stream, state)` index (contracts/review-api.md "Reviewer queue", FR-019, plan.md Performance)
- [ ] T038 [US3] Implement `GET /api/v1/message_review/queue` in `zerver/views/message_review.py` with `stream_id` filter, paging, and the per-item fields in contracts/review-api.md (content, rendered content, attachments, classifier, claim, handed-to, history URL) and `waiting_count`; register the route in `zproject/urls.py`; document in `zerver/openapi/zulip.yaml`
- [ ] T039 [US3] Implement `approve_held_message` in `zerver/actions/message_review.py`: lock the `HeldMessage` row, transition pending to approved, re-check the sender can post and that attachments exist (FR-027), deliver through `check_message` and `do_send_messages` with the explicit `date_sent` from T005, set `HeldMessage.delivered_message`, `HeldMessage.resolved_by`, `HeldMessage.resolved_via` (queue) and `HeldMessage.resolved_at`, and clear `HeldMessage.content`, `HeldMessage.rendered_content` and attachment links after delivery (data-model.md Retention)
- [ ] T040 [US3] Implement `reject_held_message` in `zerver/actions/message_review.py`: lock the row, transition pending to rejected, store `HeldMessage.resolution_reason`, keep content for the 30-day audit window (FR-030, purge in T082), record a `resolved` entry in `HeldMessageHistoryEntry` (FR-029)
- [ ] T041 [US3] Implement the one-step resolve for unclaimed items in `zerver/actions/message_review.py`: a reviewer of the channel resolves an unclaimed item, which claims and resolves it in one transaction (FR-022); enforce FR-009 (the sender cannot resolve their own item) and FR-032 (first resolution wins; later calls return the existing result with who and when)
- [ ] T042 [US3] Implement `POST /api/v1/message_review/items/{id}/resolve` and `POST /api/v1/message_review/items/bulk_resolve` in `zerver/views/message_review.py`: the bulk endpoint takes up to 50 `held_message_ids` from one channel and returns per-item results (FR-024, contracts/review-api.md "Actions"); document both in `zerver/openapi/zulip.yaml`
- [ ] T043 [US3] Add the Review queue entry in the left sidebar in `web/src/left_sidebar_navigation_area.ts`, shown only to users who review at least one channel (FR-018, contracts/review-events.md "Initial state" `review_enabled`), and the queue view in `web/src/message_review_ui.ts` with a new module `web/src/message_review.ts` for queue state and actions, listing channel, topic, sender, sent time, content, classifier verdict, claim state and history (FR-019, FR-052 web)
- [ ] T044 [US3] Add approve, reject and bulk approve or reject controls to the queue in `web/src/message_review_ui.ts`, with bulk limited to one channel and 50 items (FR-024); Handlebars templates under `web/templates/` for the queue item and reject-reason prompt

**Checkpoint**: User Stories 1 to 3 form the minimum review loop. Hold, edit, withdraw, approve and reject all work end to end. This is the MVP increment; see Implementation Strategy.

---

## Phase 6: User Story 4 - Reviewers share the work: claim, hand off, release (Priority: P2)

**Goal**: Reviewers claim items so nobody else works on them, hand them to a colleague with a note (even one who does not normally review that channel), release or let claims lapse, and read a full History tab.

**Independent Test**: Reviewer A claims an item, hands it to reviewer B with a note, and confirms that B sees it as claimed by B, that a third reviewer cannot claim it, and that the history shows each step.

### Tests for User Story 4

- [ ] T045 [P] [US4] Add claim, release, lapse and hand-off tests in `zerver/tests/test_message_review.py` and `zerver/tests/test_message_review_api.py`: a second reviewer cannot claim a claimed item (spec US4 scenario 1); a claim lapses after 30 minutes without action and the sender's label returns to "Waiting for review" (scenario 2, FR-021); hand-off to a non-reviewer is refused (scenario 4, FR-023); a hand-off target who later loses review rights keeps the item but cannot receive a new hand-off (spec edge case); an organization administrator releases a claim and the release is recorded (scenario 5); History lists creation, edits, claims, releases, hand-offs with from, to and note, classifier results, resolution and withdrawal in order (scenario 6, FR-025)

### Implementation for User Story 4

- [ ] T046 [US4] Implement `claim_held_message`, `release_held_message` and the lapse path in `zerver/actions/message_review.py`: set and clear `HeldMessage.claimed_by` and `HeldMessage.claimed_at` on pending items only (data-model.md "Claims are a separate axis"); a claim by someone else is refused with the claimer's name; organization administrators may release any claim (FR-020, FR-021); record `claimed`, `released` and `lapsed` entries in `HeldMessageHistoryEntry.event_type`
- [ ] T047 [US4] Add the 30-minute claim lapse as a periodic job in `zerver/worker/deferred_work.py` (or the scheduled-job path used by `zerver/actions/scheduled_messages.py`), clearing `HeldMessage.claimed_by` where `claimed_at` is older than 30 minutes and recording a `lapsed` entry with a null actor (FR-021, data-model.md `HeldMessageHistoryEntry.actor`)
- [ ] T048 [US4] Implement `handoff_held_message` in `zerver/actions/message_review.py`: only the claimer may hand off; the target must be a reviewer of at least one channel at hand-off time, checked with `is_user_in_group` in `zerver/lib/user_groups.py`; set `HeldMessage.handed_to`; record a `handed_off` entry whose `HeldMessageHistoryEntry.details` holds `from`, `to` and `note` (FR-023, data-model.md "Validation rules")
- [ ] T049 [US4] Implement the claim, release, hand-off and history endpoints in `zerver/views/message_review.py` (`POST .../claim`, `.../release`, `.../handoff`, `GET .../history`) per contracts/review-api.md, and document them in `zerver/openapi/zulip.yaml`
- [ ] T050 [US4] Add the sender's "In review" and "Waiting for review" labels in `web/src/message_list.ts`, driven by the `claimed` field returned by T027 (FR-015); extend `zerver/lib/message_review.py` so the sender's `claimed` value reflects `HeldMessage.claimed_by` (spec US2 scenario 3)
- [ ] T051 [US4] Add the claim, release and hand-off controls and the History tab to the queue in `web/src/message_review_ui.ts` and `web/src/message_review.ts`, with the hand-off note field (FR-023, FR-025)

**Checkpoint**: User Story 4 works. Multiple reviewers can share the queue without duplicate work.

---

## Phase 7: User Story 5 - Approve and trust a sender so later messages are not held (Priority: P2)

**Goal**: "Approve & trust" delivers the message and adds the sender to the channel's skip-review group, creating "<channel name> trusted senders" when none is set, without requiring group-management rights.

**Independent Test**: As a reviewer with no group-management rights, choose "Approve & trust" for a held message and confirm the sender's next message in that channel is delivered immediately.

### Tests for User Story 5

- [ ] T052 [P] [US5] Add approve-and-trust tests in `zerver/tests/test_message_review.py`: the message is delivered and the sender is added to the skip-review group; the next message is delivered unheld (spec US5 scenario 1, SC-006); with no skip-review group, "<channel name> trusted senders" is created, owned by the channel's administrators, and the sender is added (scenario 2, FR-004); a role-based group such as "Moderators" hides the option and the action is refused (scenario 3, FR-005); removing the sender from the group makes the next qualifying message held again (scenario 4); a reviewer with no group-management permission succeeds (FR-028)

### Implementation for User Story 5

- [ ] T053 [US5] Implement the `approve_and_trust` action in `zerver/actions/message_review.py`: approve through the same path as T039, then add the sender to `Stream.skip_review_group` (creating the named group through `zerver/actions/user_groups.py` owned by the channel administrators when `Stream.skip_review_group` is null, data-model.md `Stream.skip_review_group`, and writing it through `zerver/actions/streams.py`); refuse with an explanation when the group is role-based (FR-005, FR-028, FR-050 group audit entries)
- [ ] T054 [US5] Make the policy evaluator in `zerver/lib/message_review.py` (T015) read skip-review membership at hold time so trusted senders are never held in that channel (FR-004)
- [ ] T055 [US5] Show "Approve & trust" in `web/src/message_review_ui.ts` only when the channel's `Stream.skip_review_group` is not a role-based group, and add the resolve option to the API in `zerver/views/message_review.py` (contracts/review-api.md `resolve` action `approve_and_trust`)

**Checkpoint**: User Story 5 works. Trusted senders are no longer held.

---

## Phase 8: User Story 6 - Act from email on a phone without signing in (Priority: P2)

**Goal**: Reviewer emails list waiting messages with Approve, Reject and Open buttons. The one-click page works without a session, shows the held message and the result, and refuses to act twice.

**Independent Test**: From a reviewer's email on a phone with no session, tap Approve, confirm the result page, then tap Approve in a second copy of the email and confirm it shows the earlier action instead of acting again.

### Tests for User Story 6

- [ ] T056 [P] [US6] Create `zerver/tests/test_message_review_email.py`: `GET .../view` works with no session and changes nothing; state-changing actions use POST; the result page reads "Approved — delivered to #channel > topic"; "Changed your mind? Reject instead" rejects the same item only; a resolved item shows who and when and changes nothing; withdrawn or expired items offer no state-changing action; an unknown token gives the generic not-found page (spec US6 scenarios 1 to 4; contracts/one-click-email.md Responses); the actor is the channel's review group and the route is `email` (FR-046)
- [ ] T057 [P] [US6] Add header and logging tests in `zerver/tests/test_message_review_email.py`: responses set `Referrer-Policy: no-referrer` and `Cache-Control: no-store`; the token segment does not appear in request logs (contracts/one-click-email.md "Constraints", research.md R7)

### Implementation for User Story 6

- [ ] T058 [US6] Implement the unauthenticated one-click view in `zerver/views/message_review_email.py` at `GET /message_review/<token>/<action>` (no session, no login redirect), with `view` shown by GET and state changes by POST, the item looked up by the hash from T017, and the page response headers from contracts/one-click-email.md; register the URL in `zproject/urls.py`
- [ ] T059 [US6] Run each one-click state change in a transaction that locks the `HeldMessage` row, reusing the resolve, withdraw and approve-and-trust actions from `zerver/actions/message_review.py`, recording the channel's review group as actor and route `email` (FR-032, FR-046)
- [ ] T060 [US6] Strip the token path segment from request logging in `zerver/middleware.py` for `/message_review/` paths, so tokens never reach logs (contracts/one-click-email.md Constraints, research.md R7)
- [ ] T061 [US6] Add the reviewer email template in `templates/zerver/emails/` listing each waiting message with channel, topic, sender, content as of the email, and Approve, Reject and Open links that all use the single per-item token, and send it through the existing email stack in `zerver/lib/email_notifications.py` (FR-040, FR-043)
- [ ] T062 [US6] Add the sender's "waiting for review" email in `zerver/lib/email_notifications.py` with View and Withdraw links, sent only when the sender has had no active session for 15 minutes after the hold, once per held item (FR-016, spec Edge Cases)
- [ ] T063 [US6] Build the one-click page in `web/src/` or as a server-rendered template in `templates/zerver/`, with no third-party scripts or resources, mobile layout usable in one tap, and the "Changed your mind?" link (contracts/one-click-email.md; SC-004). Verify with the visual test skill, see T090

**Checkpoint**: User Story 6 works. A reviewer can act from email on a phone without signing in.

---

## Phase 9: User Story 7 - Reviewers are told when messages are waiting (Priority: P2)

**Goal**: A reviewer sees a live waiting count on the Review queue entry, and receives push and at most one digest email per 10 minutes while unclaimed items exist, according to notification settings.

**Independent Test**: Hold two messages in a channel, confirm the badge count updates immediately, confirm the push text contains only counts and channel names, and confirm the email digest arrives no more than once in 10 minutes.

### Tests for User Story 7

- [ ] T064 [P] [US7] Add event tests in `zerver/tests/test_events.py`: `held_message_added` goes to the sender and channel reviewers only; `held_message_updated` and `held_message_resolved` go to the recipient sets in contracts/review-events.md; `review_queue_count` carries only a number and goes only to the affected reviewer; a non-recipient receives no event (SC-002, contracts/review-events.md "Privacy checks"); initial state carries `review_queue_count` and `review_enabled`
- [ ] T065 [P] [US7] Add push and digest tests in `zerver/tests/test_push_notifications.py` and `zerver/tests/test_digest.py`: the push text names counts and channels only (FR-038); a reviewer with notifications off gets no push or email but still sees the badge (spec US7 scenario 4); at most one digest per 10 minutes per user via `HeldMessageReviewNotificationState.last_digest_sent_at` (FR-039, data-model.md); the push throttle uses `HeldMessageReviewNotificationState.last_push_sent_at`

### Implementation for User Story 7

- [ ] T066 [US7] Add `held_message_added`, `held_message_updated`, `held_message_resolved` and `review_queue_count` to `zerver/lib/event_types.py`, and their initial-state fields (including `review_enabled`) to `zerver/lib/events.py`, following contracts/review-events.md
- [ ] T067 [US7] Emit the review events from each transition in `zerver/actions/message_review.py` with `send_event_on_commit`, sent only to the recipient sets in contracts/review-events.md (research.md R11)
- [ ] T068 [US7] Show the live Review queue count in `web/src/left_sidebar_navigation_area.ts` and update it from `review_queue_count` in `web/src/message_review.ts`, without a page reload (FR-037)
- [ ] T069 [US7] Add the counts-only push payload in `zerver/lib/push_notifications.py` and the review digest section in `zerver/lib/digest.py` and `zerver/worker/digest_emails.py` (also `zerver/lib/email_notifications.py` if needed), honouring each user's notification settings and throttled by `HeldMessageReviewNotificationState` (FR-038, FR-039)

**Checkpoint**: User Story 7 works. Badge, push and digest reach reviewers without content.

---

## Phase 10: User Story 8 - Mentions still reach people while a message waits (Priority: P2)

**Goal**: Mentions, group mentions and alert words in a held message notify their recipients immediately, without the message text, and the notification opens the conversation where the message is not yet shown.

**Independent Test**: Hold a message that mentions a group, confirm that group members are notified at once with no message text, and confirm that the message appears in the conversation only after approval.

### Tests for User Story 8

- [ ] T070 [P] [US8] Add mention tests in `zerver/tests/test_message_review.py` and `zerver/tests/test_push_notifications.py`: a held message mentioning `@on-call` notifies the group members at once per their settings with no message text (spec US8 scenario 1, SC-008); the notification opens the conversation and the held message is not returned to the recipient there (scenario 2); a rejected held message sends no further notification (scenario 3, FR-041)

### Implementation for User Story 8

- [ ] T071 [US8] In the hold path in `zerver/actions/message_review.py`, compute mention, group-mention and alert-word recipients with the existing helpers in `zerver/lib/mention.py` and `zerver/lib/notification_data.py`, without creating `UserMessage` rows for the held message (research.md R8, FR-041)
- [ ] T072 [US8] Send the held-message notifications through the push and email paths in `zerver/lib/push_notifications.py` and `zerver/lib/email_notifications.py` using a payload with no message text that links to the conversation, following the outcome of T008 (research.md R8 SPIKE)

**Checkpoint**: User Story 8 works. Time-sensitive pings are not delayed and no content leaks.

---

## Phase 11: User Story 9 - An automatic classifier handles clear cases (Priority: P3)

**Goal**: A classifier service judges each held message; clear approvals and rejections are applied automatically, unclear items or failures reach a human, and an administrator can press Test.

**Independent Test**: With a test classifier that returns "approve" for one message, "reject" for another and "review" for a third, confirm the first is delivered, the second is rejected with the classifier's reason, and the third waits in the queue with that reason shown.

### Tests for User Story 9

- [ ] T073 [P] [US9] Create `zerver/tests/test_message_review_classifier.py`: approve delivers and records resolution by the classifier; reject rejects, records classifier resolution and shows the reason to the sender; review leaves the item with the reason shown; unreadable answer, timeout over 10 seconds and failure leave the item in the queue with the error on the item (FR-034, FR-035, spec US9 scenarios 2 to 5); one retry 30 seconds later only for connection failures and server errors; an edit re-classifies before the verdict is current (spec Edge Cases); Test shows status, time taken and the first 2,000 characters whether or not the response was usable (FR-036); a classifier address pointing at a redirect is not followed (research.md R6)

### Implementation for User Story 9

- [ ] T074 [US9] Implement the classifier client in `zerver/lib/message_review_classifier.py` using `OutgoingSession` from `zerver/lib/outgoing_http.py` with a role name such as `message_review_classifier` (never plain `requests`), a fixed 10 second timeout, no redirect following, and verdict parsing into approve, reject or review (research.md R6, FR-033)
- [ ] T075 [US9] Implement the classifier worker in `zerver/worker/message_review_classifier.py`, registered in `zerver/lib/queue.py`, enqueued when a message is held and after each sender edit; one retry 30 seconds later for connection and server errors (FR-033, FR-035); apply verdicts through `zerver/actions/message_review.py` with route `classifier`, recording a `classified` or `classifier_failed` history entry (data-model.md `HeldMessageHistoryEntry.event_type`)
- [ ] T076 [US9] Implement classifier settings in `zerver/actions/streams.py` for `Stream.classifier_address` (data-model.md `Stream.classifier_address`: empty value turns it off, null inherits) and in `zerver/actions/realm_settings.py` for `Realm.review_default_classifier_address` (organization administrators only); validate `http` or `https` URLs without credentials (research.md R6, FR-006, FR-047). Expose both in `zerver/views/streams.py` and `zerver/views/realm.py`, and document in `zerver/openapi/zulip.yaml`
- [ ] T077 [US9] Implement the Test action in `zerver/views/message_review.py` for channel administrators: send a sample held message to the configured address and return response status, elapsed time and the first 2,000 characters of the response (FR-007, FR-036)
- [ ] T078 [US9] Add the classifier settings and Test result UI in `web/src/stream_settings_ui.ts` and the organization settings page, with a Handlebars template under `web/templates/`, and show the classifier verdict and reason on queue items in `web/src/message_review_ui.ts` (FR-034, FR-036)

**Checkpoint**: User Story 9 works. The classifier resolves clear cases and failures fall back to humans.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Lifecycle rules, analytics, documentation, and final verification across all stories

### Lifecycle and retention

- [ ] T079 Implement the 14-day expiry job in `zerver/worker/deferred_work.py` (or the scheduled-job path used by `zerver/actions/scheduled_messages.py`): reject pending items older than 14 days with reason "Expired", set `HeldMessage.state` to expired, invalidate the token, and record an `expired` entry (FR-031, data-model.md `HeldMessage.state`)
- [ ] T080 Handle channel archive and delete in `zerver/actions/streams.py` `do_deactivate_stream` and the archive path: archived channels reject pending items with reason "Channel archived"; deleted channels remove them with nothing delivered; record `archive` or `delete` in `HeldMessage.resolved_via` (spec Edge Cases, research.md R12)
- [ ] T081 Handle channel rename so pending items show the channel's current name, reading the name at render time from `HeldMessage.stream` (data-model.md `HeldMessage.stream`); add a test in `zerver/tests/test_message_review_api.py`
- [ ] T082 Add the 30-day purge job in `zerver/worker/deferred_work.py` that clears `HeldMessage.content` and `HeldMessage.rendered_content` for rejected items older than 30 days and records a `purged` entry, keeping the history rows (FR-030, data-model.md Retention)
- [ ] T083 Add tests for the lifecycle jobs in `zerver/tests/test_message_review.py`: expiry at 14 days (FR-031), purge at 30 days (FR-030), archive and delete outcomes, and that a deactivated sender's items stay visible to reviewers until resolved or expired (spec Assumptions)

### Analytics, audit, and rollout

- [ ] T084 Add daily logging counts for held messages, median time to resolution, approve-to-reject ratio, classifier share and email share in `analytics/lib/counts.py` with tests in the analytics test module (FR-051, research.md R10)
- [ ] T085 Record each resolution in the audit log with the item identifier, action, actor and route (FR-050, research.md R10) in `zerver/actions/message_review.py` and `zerver/models/realm_audit_logs.py`
- [ ] T086 Show the one-time suggestion to organization administrators to turn on review for new members in the general channel for open sign-up organizations, in the admin UI under `web/src/` (FR-049)

### Documentation

- [ ] T087 Write the help center article `starlight_help/src/content/docs/message-review.md` following `docs/documentation/helpcenter.md` (read it in full first), covering the Review queue, one-click actions, classifier settings, and the "Message review" name (spec Assumptions)
- [ ] T088 Write the developer documentation `docs/subsystems/message-review.md` covering the storage separation, visibility helper, and event recipients
- [ ] T089 Add the API changelog entry under `api_docs/unmerged.d/` using `tools/create-api-changelog`, following `.claude/rules/api-changelog.md`, covering all endpoints and channel and realm fields added in this feature

### Verification

- [ ] T090 [P] Run visual tests with the `visual-test` skill for the Review queue, the sender's "Waiting for review" and "In review" labels, the one-click page on a phone-sized viewport, and the channel review settings (`.claude/rules/ui-testing.md`, AGENTS.md "Manual Testing for UI Changes")
- [ ] T091 [P] Run `./tools/lint` and `./tools/test-js-with-node`, and `./tools/test-backend` for every test module listed in plan.md Technical Context, and fix all failures
- [ ] T092 Run the quickstart.md scenarios 1 to 7 against the development server with `./tools/run-dev` and record results
- [ ] T093 Run the `/self-review` checklist on the branch before opening a PR, and confirm the open security items in plan.md "Open items for review before beta" are listed in the PR description for the product and security owners

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 must finish first; T002 and T003 follow
- **Foundational (Phase 2)**: Depends on Setup. T004 and T005 are prep commits and must land before any dependent task. T006 to T008 are spikes that gate T025, T071 and T072. BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational. US1 to US3 are P1; US4 to US8 are P2; US9 is P3
- **Polish (Phase N)**: Depends on the stories it covers; T079 to T083 depend on US3, T084 to T086 on US3 and US4, documentation and verification on everything

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories
- **US2 (P1)**: Depends on US1 (holding must exist to edit or withdraw)
- **US3 (P1)**: Depends on US1 (held items must exist). It can run alongside US2 once US1's hold path exists
- **US4 (P2)**: Depends on US3 (claims and hand-offs act on queue items)
- **US5 (P2)**: Depends on US3 (approve-and-trust is a resolve action); can run alongside US4
- **US6 (P2)**: Depends on US3 (one-click uses the same resolve and withdraw actions) and US5 for the trust action
- **US7 (P2)**: Depends on US3 (events and counts describe queue items); can run alongside US4 to US6
- **US8 (P2)**: Depends on US1 (hold path) and T008 (push contract)
- **US9 (P3)**: Depends on US3 (verdicts apply through resolve actions) and US2 (re-classify after edit)

### Within Each User Story

- Tests first, and confirm they fail before implementation
- Models and lib helpers before actions
- Actions before views
- Views and OpenAPI before web UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Spikes T006, T007, T008 can run in parallel
- Test tasks marked [P] within a story can be written in parallel
- After Foundational, US1 must come first; then US2 and US3 can run in parallel by different developers
- After US3, US4, US5, US6, US7 and US8 can run in parallel by different developers, because they touch different files except for shared `zerver/actions/message_review.py`, which needs coordinated commits

---

## Parallel Example: User Story 3

```bash
# Launch the tests for User Story 3 together:
Task: "Add queue and resolution tests in zerver/tests/test_message_review_api.py (T035)"
Task: "Add bulk tests in zerver/tests/test_message_review_api.py (T036)"

# After tests fail, implement the queue and resolution paths in sequence (same action module):
Task: "Implement get_review_queue in zerver/lib/message_review.py (T037)"
Task: "Implement the queue endpoint in zerver/views/message_review.py (T038)"
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1 (hold)
4. Complete Phase 4: User Story 2 (edit and withdraw)
5. Complete Phase 5: User Story 3 (queue, approve, reject)
6. **STOP and VALIDATE**: Run the independent tests for US1 to US3 and quickstart scenarios 1 and 2

Per plan.md, held messages without a reviewer queue are a dead end, so US1 must not ship to users without US3 (plan.md Structure Decision). MVP scope therefore means US1 to US3 together, behind the rollout control from T002.

### Incremental Delivery

1. Foundation plus US1 to US3: the minimum review loop (behind the rollout control)
2. Add US4 (claim and hand-off) and US5 (approve and trust): shared work and sustainable trust
3. Add US6 (one-click email) and US7 (badge, push, digest): reviewers act from phones and are told
4. Add US8 (mentions): time-sensitive pings
5. Add US9 (classifier): optional automation
6. Polish: lifecycle, analytics, documentation, verification

### Open decisions recorded for review

- T030 decides the held-item endpoint shape (the ID namespace conflict in contracts/review-api.md)
- Security items in plan.md "Open items for review before beta" (email links, classifier private networks, mention existence leak) are decided as in research.md R6 to R8 and must be signed off before beta; they are not blocking for implementation behind the rollout control

---

## Commit Mapping (plan.md Structure Decision)

| Plan commit | Tasks |
|---|---|
| 1. Prep: posting-permission extraction | T004 |
| 2. Prep: explicit `date_sent` | T005 |
| 3. Models and migration | T009 to T014 (with T006 to T008 spikes recorded in research.md) |
| 4. Channel review settings | T019, T022, T023 |
| 5. Hold path in send | T015, T016, T017, T018, T020, T021, T024 to T028 |
| 6. Sender edit, withdraw, restore | T029 to T034 |
| 7. Reviewer lifecycle | T035 to T044, T045 to T051 |
| 8. Approve & trust | T052 to T055 |
| 9. Expiry, archive, delete, deactivation | T079 to T083 |
| 10. Mention notifications | T070 to T072 |
| 11. Events and web queue UI | T064, T066 to T068 |
| 12. One-click email and reviewer and sender emails | T056 to T063 |
| 13. Reviewer push and digest | T065, T069 |
| 14. Classifier | T073 to T078 |
| 15. Analytics, rollout, help center, API changelog | T084 to T089 |

Commit 4 through 8 each depend on the commit before them. Commit 7 (reviewer lifecycle) must land before commit 5 is exposed to users (plan.md). Rollout control T002 keeps every commit off by default until commit 15.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Each user story is independently testable at its checkpoint
- Verify tests fail before implementing
- Commit after each task or logical group, following plan.md's commit sequence and AGENTS.md commit discipline
- Mobile work (FR-052) is in the separate `zulip-flutter` repository and has no tasks here; plan.md covers the server API it consumes
- Avoid: vague tasks, same-file conflicts without sequencing, and cross-story dependencies beyond those listed above
