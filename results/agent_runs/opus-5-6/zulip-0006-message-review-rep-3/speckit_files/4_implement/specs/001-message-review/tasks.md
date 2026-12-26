---

description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan and `AGENTS.md` require tests with every change. Write a story's tests first and see them fail, then commit them together with the code that makes them pass; every commit must pass on its own.

**Organization**: Tasks are grouped by user story, in the plan's [delivery order](./plan.md#delivery-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US7)
- "R4" means that section of research.md; "FR-013" that requirement in spec.md. `Entity.field` names refer to their canonical definition in data-model.md, which holds all field constraints

## Rules for every task

- **API changes**: run `tools/create-api-changelog`, fill in the generated `api_docs/unmerged.d/ZF-*.md`, and use that ID in the **Changes** notes in `zerver/openapi/zulip.yaml`. Never edit `API_FEATURE_LEVEL`. New endpoints also need an entry in `api_docs/include/rest-endpoints.md`, and an example in `zerver/openapi/python_examples.py` or `zerver/openapi/curl_param_value_generators.py`.
- **Web app changes**: translate all strings and go through `.claude/rules/ui-testing.md`, using the `visual-test` skill.
- **Access**: call `zerver/lib/message_review.py`; never repeat an access rule elsewhere.
- **Commits**: use the `commit-message` skill, and run `./tools/lint` and the relevant tests before each commit.

## Decisions made while generating tasks

Nobody was available to ask. These choices fill gaps in the plan or settle its order.

1. **Review is switched on in its own phase** (Phase 5), after stories 1 and 2. The plan requires that messages can be held, reviewed and withdrawn before anyone can turn review on. Until then, tests set `review_policy` directly.
2. **Trust (US5) comes before email (US4)**. Both are P2, and the email page offers **Approve & trust**.
3. **Two parts of US2 arrive later**: changing the label by claiming needs US3, and the sender's email needs the link credentials of US4. Their tasks carry the US2 label in those phases.
4. **Resolutions are written to the audit log from US1 on**, not from step 10, so that no early decision goes unrecorded (SC-012). Step 10 adds only the view.
5. **Help center articles start in Phase 5** and grow with each story, because `AGENTS.md` wants documentation delivered with user-facing changes.
6. **Concurrency tests go in `zerver/transaction_tests/`**, where the repository keeps tests that need real transactions. `tools/test-backend` runs that directory only in full runs with `--coverage` or `--include-transaction-tests`, or when named.
7. **Scrubbing an organization must delete held content** (`do_scrub_realm`). The plan doesn't mention it; without it, held messages would survive.
8. **The setup suggestion uses `realm.new_stream_announcements_stream` as "the general channel"**, since `do_create_realm` points it at the initial general channel and names can change.
9. **Turning review on is refused where the feature isn't available** (R17). Otherwise administrators could choose a policy that silently does nothing.

---

## Phase 1: Setup

**Purpose**: A working environment and the settings everything reads

- [X] T001 Provision with `./tools/provision`, and confirm a clean baseline by running `./tools/test-backend zerver.tests.test_message_send zerver.tests.test_scheduled_messages zerver.tests.test_channel_permissions` and `./tools/test-js-with-node`
- [X] T002 Add `MESSAGE_REVIEW_REALMS` (R17) and `MAX_WAITING_HELD_MESSAGES_PER_USER` (FR-016) to `zproject/default_settings.py`, each with a comment on who would change it

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, access rules and serialization shared by all stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. A maintainer should review the schema and access rules first; the plan marks them as needing human review.

### Schema

- [X] T003 Create `HeldMessage` and `HeldMessageEvent` in `zerver/models/held_messages.py` and export them from `zerver/models/__init__.py`, with the states, constraints and partial indexes in data-model.md. Fields, each as defined in data-model.md:
  - message: `HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.sender`, `HeldMessage.responsible_user`, `HeldMessage.sending_client`, `HeldMessage.subject`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.widget_content`, `HeldMessage.has_attachment`, `HeldMessage.read_by_sender`, `HeldMessage.skip_stream_access_check`, `HeldMessage.date_sent`, `HeldMessage.position_message_id`, `HeldMessage.version`, `HeldMessage.state`
  - claim: `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.claimed_by_hand_off`
  - classifier: `HeldMessage.classifier_state`, `HeldMessage.classifier_attempts`, `HeldMessage.classifier_next_attempt_at`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`
  - resolution: `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolution_route`, `HeldMessage.rejection_reason`, `HeldMessage.automatic_reason`, `HeldMessage.delivered_message`, `HeldMessage.dismissed_by_sender`, `HeldMessage.sender_emailed_at`, `HeldMessage.content_purged_at`
  - history: `HeldMessageEvent.held_message`, `HeldMessageEvent.event_type`, `HeldMessageEvent.actor`, `HeldMessageEvent.event_time`, `HeldMessageEvent.version`, `HeldMessageEvent.extra_data`
- [X] T004 Add the remaining models to `zerver/models/held_messages.py`, as defined in data-model.md: `HeldMessageEmailCredential.held_message`, `HeldMessageEmailCredential.user`, `HeldMessageEmailCredential.role`, `HeldMessageEmailCredential.token_hash`, `HeldMessageEmailCredential.date_created`; `HeldMessageNotification.held_message`, `HeldMessageNotification.user`, `HeldMessageNotification.kind`, `HeldMessageNotification.sent_at`; `MessageReviewClassifier.realm`, `MessageReviewClassifier.stream`, `MessageReviewClassifier.mode`, `MessageReviewClassifier.url` (depends on T003)
- [X] T005 [P] Add `Stream.review_policy`, `Stream.can_review_messages_group`, `Stream.can_skip_review_group` and `Stream.trusted_senders_group` (see data-model.md) to `zerver/models/streams.py`. Make the group columns nullable for now (R21). Don't add them to `Stream.API_FIELDS` or `stream_permission_group_settings` yet; that would expose them
- [X] T006 [P] Add `UserBaseSettings.enable_review_queue_push_notifications` and `UserBaseSettings.enable_review_queue_email_notifications` (see data-model.md) as columns only in `zerver/models/users.py`; T087 exposes them
- [X] T007 [P] Add `Attachment.held_messages` (see data-model.md) in `zerver/models/messages.py`, following `scheduled_messages`
- [X] T008 [P] Add the three event types listed under "Audit log event types" in data-model.md to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`
- [X] T009 Generate one migration for T003 to T008 in `zerver/migrations/`, numbered after `0818`, with `db_default` for the new scalar columns (R21). Run `./tools/test-migrations`
- [X] T010 In the same commit as T009, write the three group columns whenever a channel is created: `create_stream_if_needed` and `get_default_values_for_stream_permission_group_settings` in `zerver/lib/streams.py`, `zerver/lib/bulk_create.py`, and imports in `zerver/lib/import_realm.py` (remap group IDs; use the defaults when an export lacks the fields, as in imports from other products). `can_review_messages_group` gets its own copy when the source group is anonymous, never a shared one (R7). Test in `zerver/tests/test_channel_permissions.py` and `zerver/tests/test_import_export.py`
- [X] T011 [P] In the same commit as T009, register the five tables and the attachment relation's table in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES`, and drop `held_messages` from exported attachment rows, in `zerver/lib/export.py` (R19). Extend `zerver/tests/test_import_export.py` to check that held content is in no export
- [X] T012 Backfill the three group columns in batches, then make them `NOT NULL`, in separate migrations in `zerver/migrations/` and with `zerver/models/streams.py` updated (R21). Say in the commit message that it must be deployed only after T010 is in production. No earlier code may read the columns

### Access rules and serialization

- [X] T013 Write tests in `zerver/tests/test_message_review_access.py` for every row of "Access rules" in data-model.md and every rule in R3 and R6: provisional members, bots judged by their owner, system bots, email addresses with and without a creator, 30-minute claims, claimers who lost access, hand-offs in a channel that becomes private, own and own bots' items, bots and guests as reviewers
- [X] T014 Create `zerver/lib/message_review.py` with `message_review_available(realm)` (R17), `message_requires_review` (R3) and the six functions under "Access rules" in data-model.md. With `Stream.review_policy` off, `message_requires_review` must return without a query (SC-011)
- [X] T015 Add the sender and reviewer views from contracts/rest-api.md to `zerver/lib/message_review.py`, plus a query for all items a user can see. The sender view reports `in_review` for an effective claim but nothing about who claimed. A reviewer's own item omits claim, classifier and history. Test in `zerver/tests/test_message_review_access.py` (depends on T014)
- [X] T016 [P] Add the error codes in contracts/rest-api.md to `ErrorCode`, with exception classes carrying their extra data, in `zerver/lib/exceptions.py`. "Invalid held message" must be the same error for missing and inaccessible items (FR-059)

**Checkpoint**: Schema in place, access rules tested, no visible change for users

---

## Phase 3: User Story 1 - Hold and review messages in a channel (Priority: P1)

**Goal**: Messages the policy applies to are held; the channel's reviewers approve or reject them; nobody else learns that they exist.

**Independent Test**: With `review_policy` set directly, post as a new member and check as a subscriber, a mentioned user and a reviewer that only the reviewer sees the message before approval, and everyone sees it afterwards.

### Tests for User Story 1 ⚠️

- [X] T017 [US1] Write tests in `zerver/tests/test_message_review.py` that hold a message through each sending path in the R2 table, that failed posting checks still give the usual error and hold nothing (AS7), that `do_send_messages` rejects a request with `review_required`, that the waiting limit counts bots' messages, and that sending with review off adds no queries (SC-011)
- [X] T018 [US1] Write tests in `zerver/tests/test_message_review.py` for approval (delivered once, unread, at the end, original time; mentions, alert words and followed topics notified only now), rejection, version mismatch, own messages, a sender who lost permission (FR-034), and final states (FR-036)
- [X] T019 [P] [US1] Write the disclosure test described in quickstart.md in `zerver/tests/test_message_review_access.py`, covering every surface listed in FR-013
- [X] T020 [P] [US1] Write threaded tests in `zerver/transaction_tests/test_message_review.py`, running approval in parallel with approval, rejection and expiry: exactly one wins and at most one `Message` exists (SC-006)

### Holding

- [X] T021 [US1] Add `review_required` to `SendMessageRequest` in `zerver/lib/message.py`. In `zerver/actions/message_send.py`, set it as the last step of `check_message`, add the parameters `skip_review`, `responsible_user` and `date_sent`, and assert in `do_send_messages` that it is false (R2, R4)
- [X] T022 [US1] Create `zerver/actions/held_messages.py` with `send_or_hold_message()`. Holding locks the responsible user's row, enforces the limit (FR-016), and in one transaction stores the `HeldMessage` with everything approval needs, claims attachments, adds the `created` event and sends the events of T032. It must not queue link previews or notifications. A bot's waiting messages count towards its owner's limit
- [X] T023 [US1] Use `send_or_hold_message` in `check_send_message`, `check_send_stream_message`, `check_send_stream_message_by_id`, `internal_send_stream_message` and `internal_send_stream_message_by_name` in `zerver/actions/message_send.py`. Update callers that use the returned message ID (find them with `git grep`), including `zerver/lib/webhooks/common.py` and `zerver/lib/bot_lib.py`
- [X] T024 [US1] Pass the creator of the channel email address as `responsible_user` from `zerver/lib/email_mirror.py`. An address without a creator is held whenever the policy isn't off (R3). Test in `zerver/tests/test_email_mirror.py`
- [X] T025 [US1] Judge scheduled messages when due, in `send_scheduled_message` in `zerver/actions/scheduled_messages.py`. If held, delete the `ScheduledMessage` row, keep its files through the held message, and send the usual removal event (R9). Test in `zerver/tests/test_scheduled_messages.py`
- [X] T026 [US1] Return `id: 0`, `held_message_id` and `held_message_version` for a held message from `zerver/views/message_send.py`, and document this and `HELD_MESSAGE_LIMIT_REACHED` in `zerver/openapi/zulip.yaml` (R15)

### Attachments

- [X] T027 [US1] Support held messages in `claim_attachment` in `zerver/lib/upload/__init__.py` and `do_claim_attachments` in `zerver/actions/uploads.py`, without ever setting `is_realm_public` or `is_web_public` (R9)
- [X] T028 [US1] In `zerver/lib/attachments.py`, let current viewers of a held message open its files in `validate_attachment_request`, and count held references as uses in `get_old_unclaimed_attachments`. Do the same in both attachment queries in `zerver/lib/retention.py`. Test in `zerver/tests/test_attachments.py`, `zerver/tests/test_upload.py` and `zerver/tests/test_retention.py`
- [X] T029 [P] [US1] Update `HeldMessage.rendered_content` when a thumbnail is ready, without changing the version, in `zerver/worker/thumbnail.py`

### Resolving

- [X] T030 [US1] Implement `resolve_held_message()` in `zerver/actions/held_messages.py` as in R4 and R5: lock the held row first; check state, permission, claim and version; approve through `check_message` and `do_send_messages`, or reject; move files to the delivered message; clear the held copy; add the `resolved` event. Write `HELD_MESSAGE_RESOLVED` to `RealmAuditLog` with only the data allowed in data-model.md. This is the only function that may resolve an item
- [X] T031 [US1] Implement purging in `zerver/actions/held_messages.py` following "Content after resolution" in data-model.md: clear all free text, including hand-off notes in history, delete files with no other use (R9), and keep the row (FR-037)
- [X] T032 [US1] Send the `held_message` and `message_review` events of contracts/events.md on commit from `zerver/actions/held_messages.py`, computing recipients at the time of the change. Add them to `zerver/lib/event_types.py`, `zerver/lib/event_schema.py` and `zerver/openapi/zulip.yaml`. Reviewer events must never carry content, topic or notes (R14)
- [X] T033 [US1] Return `held_messages`, `review_queue` and `realm_message_review_available` from `/register` and apply the new events in `zerver/lib/events.py`, with tests in `zerver/tests/test_events.py` and updates to `zerver/tests/test_home.py`. Document them in `zerver/openapi/zulip.yaml`
- [X] T034 [US1] Send `refresh` to affected users when review access changes: group membership and subgroups in `zerver/actions/user_groups.py`, role changes, deactivation and reactivation in `zerver/actions/users.py`, privacy, group and policy changes in `zerver/actions/streams.py`. Test in `zerver/tests/test_events.py`

### API

- [X] T035 [US1] Add `GET /held_messages`, `GET /held_messages/{id}` and `POST /held_messages/{id}/dismiss` in `zerver/views/held_messages.py` and `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml` (contracts/rest-api.md)
- [X] T036 [US1] Add `GET /message_reviews`, `GET /message_reviews/{id}` and `POST /message_reviews/{id}/resolve` (without `approve_and_trust`, which T079 adds) in `zerver/views/message_reviews.py` and `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml`. Bots are refused

### Bypasses and automatic resolution

- [X] T037 [US1] Refuse the edits and moves in R16 with `REVIEW_REQUIRED_FOR_EDIT` in `check_update_message` in `zerver/actions/message_edit.py`, still allowing pure resolve and unresolve. Document it in `zerver/openapi/zulip.yaml` and test in `zerver/tests/test_message_edit.py` and `zerver/tests/test_message_move_stream.py` (FR-039)
- [X] T038 [US1] Create `zerver/management/commands/process_held_messages.py` as in R10, with the passes that reject items of deactivated users and archived channels, expire items after 14 days (FR-038), and purge after 30 days. Use `skip_locked`, and make one failing item not stop the others. Test with `time_machine` in `zerver/tests/test_message_review.py`
- [X] T039 [P] [US1] Run the command wherever `deliver_scheduled_messages` runs: `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `scripts/restart-server`, `scripts/stop-server`, `tools/run-dev`, `zproject/computed_settings.py` and the process list in `docs/production/troubleshooting.md`
- [X] T040 [US1] Queue automatic rejection after commit from `do_deactivate_user` in `zerver/actions/users.py` and `do_deactivate_stream` in `zerver/actions/streams.py`, and handle it in `zerver/worker/deferred_work.py`. Never lock held rows inside those transactions (R4)
- [X] T041 [US1] Delete held messages, with their history and files, in `do_scrub_realm` in `zerver/actions/realm_settings.py`. Test in `zerver/tests/test_realm.py`

### Web app

- [X] T042 [US1] Create `web/src/held_messages.ts`, a store fed by initial state and events, with types in `web/src/state_data.ts` and `web/src/server_event_types.ts`, dispatch in `web/src/server_events_dispatch.js`, and tests in `web/tests/held_messages.test.cjs`, `web/tests/dispatch.test.cjs` and `web/tests/lib/events.cjs`
- [X] T043 [US1] Handle the held response in `web/src/echo.ts` and `web/src/compose.ts`: replace the local echo with the held message, whether the response or the event comes first. At the limit, show the error banner and keep the text in the box. Test in `web/tests/echo.test.cjs` and `web/tests/compose.test.cjs`
- [X] T044 [US1] Show held messages in the feed as in R20, positioned by `position_message_id`, through `web/src/held_messages_ui.ts` and `web/src/message_list_view.ts` with templates in `web/templates/` and styles in `web/styles/message_row.css`: the **Waiting for review** label, and after rejection the notice, reason and **Dismiss** (FR-017, FR-021). They must not affect unread counts, topic lists, *Recent conversations* or *Inbox*. Test in `web/tests/held_messages_ui.test.cjs`
- [X] T045 [P] [US1] Create `web/src/review_queue_data.ts`: load items from the API, apply `message_review` events, refetch displayed items whose version changed, handle `refresh`, and compute the count defined in contracts/events.md. Test in `web/tests/review_queue_data.test.cjs`
- [X] T046 [US1] Create the Review queue view in `web/src/review_queue_ui.ts` with templates in `web/templates/review_queue/` and `web/styles/review_queue.css`: items as in FR-024, **Approve**, **Reject** with an optional reason, a notice when an item was replaced by a newer version, and the **Recently rejected** filter. Own items have no actions. Test in `web/tests/review_queue_ui.test.cjs` (depends on T045)
- [X] T047 [US1] Add the `#review` route in `web/src/hashchange.ts` and the sidebar entry with its live count in `web/src/navigation_views.ts`, `web/src/left_sidebar_navigation_area.ts` and `web/templates/left_sidebar.hbs`, shown only as described in contracts/web-ui.md (depends on T046)

**Checkpoint**: Holding, approving and rejecting work for channels whose policy was set directly

---

## Phase 4: User Story 2 - See, fix or withdraw a waiting message (Priority: P1)

**Goal**: Senders can edit or withdraw a waiting message and see its state.

**Independent Test**: As a held sender, post, edit and withdraw, and check what the sender and a reviewer see at each step. The feed label (AS1) comes from T044; claiming (AS5) and the email (AS6) are completed by T067 and T091.

### Tests for User Story 2 ⚠️

- [X] T048 [US2] Write tests in `zerver/tests/test_message_review.py` for editing (all checks of a new message, version, attachments added and removed, rate limit, no change of channel, not by others), approving an old version (AS3), withdrawing (content, history and files gone, shared files kept, text returned once), and `in_review` without a name for a claim set directly
- [X] T049 [P] [US2] Extend `zerver/transaction_tests/test_message_review.py` with approval in parallel with an edit and with a withdrawal (SC-006)

### Implementation for User Story 2

- [X] T050 [US2] Implement editing in `zerver/actions/held_messages.py`: lock the row, run `check_message` with `skip_review`, render, reclaim attachments, increment `HeldMessage.version`, add the `edited` event without earlier text (FR-057), and send events. An edited message stays held even if its sender would no longer be
- [X] T051 [US2] Implement withdrawal in `zerver/actions/held_messages.py` through `resolve_held_message()`, purging at once and returning the data in contracts/rest-api.md (FR-019)
- [X] T052 [US2] Add `PATCH` and `DELETE /held_messages/{id}` in `zerver/views/held_messages.py` and `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml`. Rate limit edits through a new rule in `zproject/default_settings.py` and `zerver/lib/rate_limiter.py`
- [X] T053 [US2] Add editing of content, topic and attachments for waiting messages in `web/src/held_messages_ui.ts` and `web/src/message_edit.ts`. If the message was resolved meanwhile, say so and keep the text available. Test in `web/tests/held_messages_ui.test.cjs`
- [X] T054 [US2] Add **Withdraw** and the **Restore to compose box** banner in `web/src/held_messages_ui.ts` and `web/templates/compose_banner/`. Remove links to deleted files from the restored text and ask to attach them again (R9)
- [X] T055 [US2] Show **In review**, and the notice that mentioned people will be notified after approval (FR-015), in `web/src/held_messages_ui.ts`

**Checkpoint**: Senders and reviewers have complete basic flows; review still can't be turned on

---

## Phase 5: Turning Review On (User Stories 1 and 2, Priority: P1) 🎯 MVP

**Goal**: Administrators can turn review on for a channel. This ends the MVP.

**Independent Test**: Turn on review through the channel settings in under two minutes (SC-010), then run quickstart scenarios 1, 2, 3, 5, 6 and 11.

**⚠️ CRITICAL**: Don't merge this phase before Phases 3 and 4 are complete.

- [X] T056 [US1] Write tests in `zerver/tests/test_message_review_settings.py` for who may change each setting (including private channels, FR-004), refused review groups (nobody, no active eligible member, *Everyone* directly or inside an anonymous group), policy and group changed in one request, guests as skip-review members, and groups in use that can't be deactivated
- [X] T057 [US1] In `zerver/models/streams.py`, add `Stream.review_policy`, `Stream.can_review_messages_group` and `Stream.can_skip_review_group` to `Stream.API_FIELDS`, register both groups in `stream_permission_group_settings` with the configuration in R7, and require content access for the review group. Extend `zerver/lib/types.py`, `zerver/lib/streams.py`, `zerver/lib/subscription_info.py` and `zerver/lib/event_schema.py`, replacing the special handling from T010 for both groups
- [X] T058 [US1] Add `validate_review_settings()` to `zerver/lib/message_review.py`, implementing the validation under "Stream" in data-model.md
- [X] T059 [US1] Accept `review_policy`, `can_review_messages_group` and `can_skip_review_group` when creating and updating channels in `zerver/views/streams.py`, and log changes in `zerver/actions/streams.py`. Validate the complete proposed state before applying anything (R7). Document parameters, fields and `INVALID_REVIEW_GROUP` in `zerver/openapi/zulip.yaml`. Where the organization doesn't have the feature, refuse turning it on
- [X] T060 [US1] Add the **Review** section (policy, review group, skip-review group, and the note for a waiting period of 0 days) to `web/templates/stream_settings/channel_permissions.hbs`, `web/src/stream_types.ts`, `web/src/stream_data.ts`, `web/src/stream_events.ts`, `web/src/stream_settings_components.ts`, `web/src/stream_ui_updates.ts`, `web/src/settings_components.ts`, `web/src/stream_create.ts`, `web/src/group_permission_settings.ts` and `web/src/settings_config.ts`, only where the feature is available. Test in `web/tests/dispatch_subs.test.cjs` and `web/tests/stream_data.test.cjs`
- [X] T061 [US1] Compute in `web/src/stream_data.ts` whether the current user would be held, and use it to disable editing content and topic, and moving messages into the channel, with an explanatory tooltip in `web/src/message_edit.ts` and the topic move dialog in `web/src/stream_popover.ts` (R16). Test in `web/tests/message_edit.test.cjs`
- [X] T062 [US1] Following `docs/documentation/helpcenter.md`, add three articles for senders, reviewers and administrators to `starlight_help/src/content/docs/` (`messages-waiting-for-review.mdx`, `review-messages.mdx`, `configure-message-review.mdx`), list them in `starlight_help/astro.config.mjs`, and link them from `moderating-open-organizations.mdx` and `channel-permissions.mdx`. Explain that the original send time affects edit limits and retention (R4)
- [X] T063 [US1] Run quickstart scenarios 1, 2, 3, 5, 6 and 11 from `specs/001-message-review/quickstart.md`, and fix what fails

**Checkpoint**: MVP. Review can be used in production by small teams

---

## Phase 6: User Story 3 - Work one queue as a team (Priority: P2)

**Goal**: Several reviewers share a queue through claims, hand-offs and bulk actions.

**Independent Test**: With two channels and three reviewers, claim, release, hand off and bulk-resolve items, checking what each reviewer sees and may do.

### Tests for User Story 3 ⚠️

- [X] T064 [US3] Write tests in `zerver/tests/test_message_review.py` for claiming, releasing, lapsing (with `time_machine`), claimers losing access, resolving another's claim by each route, and bulk actions with partly changed items (AS7)
- [X] T065 [P] [US3] Write tests in `zerver/tests/test_message_review_access.py` for hand-offs: public and private channels, recipients who can't read the channel, are guests, inactive, or the sender; access to exactly one item, ending when it is released, handed on, lapsed, resolved, or the channel becomes private (AS5, AS6)
- [X] T066 [P] [US3] Extend `zerver/transaction_tests/test_message_review.py` with approval in parallel with a claim, and two simultaneous claims (AS3)

### Implementation for User Story 3

- [X] T067 [US3] Implement claim and release in `zerver/actions/held_messages.py`, locking the row, setting `HeldMessage.claimed_by` and `HeldMessage.claimed_at` together, recording history, and updating reviewers and the sender's label. An administrator's release writes `HELD_MESSAGE_CLAIM_RELEASED_BY_ADMIN` to the audit log (FR-025 to FR-027)
- [X] T068 [US3] Implement hand-off and the list of eligible recipients in `zerver/actions/held_messages.py` and `zerver/lib/message_review.py` (FR-030), storing the note as defined for `HeldMessageEvent.extra_data` in data-model.md and sending `remove` to a recipient whose access ends
- [X] T069 [US3] Clear lapsed and invalid claims, with history and events, in `zerver/management/commands/process_held_messages.py`; release claims at once when a claimer is deactivated or removed from the review group, using the hooks from T034
- [X] T070 [US3] Add the claim, release, `hand_off_recipients`, `hand_off` and bulk `resolve` endpoints in `zerver/views/message_reviews.py` and `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml`. Bulk resolution uses one transaction per item (FR-031)
- [X] T071 [US3] Add `GET /streams/{id}/message_review` with `has_active_reviewers` and `claims` in `zerver/views/message_review_settings.py` and `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml`. It must not reveal how many messages wait. Test in `zerver/tests/test_message_review_settings.py`
- [X] T072 [US3] Add **Claim**, **Release** and **Hand off** (recipient and note), the claimer's name, history and lapse at `claim_expires_at` to `web/src/review_queue_ui.ts`, `web/src/review_queue_data.ts` and `web/templates/review_queue/`. Test in `web/tests/review_queue_ui.test.cjs`
- [X] T073 [US3] Add selection of up to 50 items, bulk approve and reject, and the banner listing what wasn't resolved and why to `web/src/review_queue_ui.ts`, keyboard accessible
- [X] T074 [US3] Show organization administrators the claimer, age and **Release** for each claim in the channel's **Review** section, in `web/src/stream_ui_updates.ts` and `web/templates/stream_settings/channel_permissions.hbs`
- [X] T075 [P] [US3] Document claims, hand-offs and bulk actions in `starlight_help/src/content/docs/review-messages.mdx`

**Checkpoint**: Quickstart scenario 4 passes. The mobile team can build against the API

---

## Phase 7: User Story 5 - Stop reviewing people who have earned trust (Priority: P2)

**Goal**: **Approve & trust** exempts a sender in one channel and grants nothing else.

**Independent Test**: As a reviewer with no group permissions, trust a sender; their next message isn't held there, is still held elsewhere, and they gained no other permission.

### Tests for User Story 5 ⚠️

- [X] T076 [US5] Write tests in `zerver/tests/test_message_review.py` for AS1 to AS4, simultaneous first trusts, failed approval trusting nobody, hand-off recipients and Email Gateway messages refused, trusting a bot but not its owner, and the group being anonymous and invisible to users without metadata access (SC-007)

### Implementation for User Story 5

- [X] T077 [US5] Create `zerver/actions/message_review_settings.py` with functions to add and set trusted senders under a lock on the `Stream` row, creating an anonymous group as defined for `Stream.trusted_senders_group` in data-model.md (R8), sending the channel update event and writing the audit log entry
- [X] T078 [US5] Register `Stream.trusted_senders_group` in `Stream.API_FIELDS` and `stream_permission_group_settings` in `zerver/models/streams.py` as in R7, and accept it in `PATCH /streams/{stream_id}` in `zerver/views/streams.py` with direct members only, through T077. Update `zerver/lib/types.py`, `zerver/lib/subscription_info.py`, `zerver/lib/event_schema.py`, `zerver/lib/import_realm.py` and `zerver/openapi/zulip.yaml`. Test in `zerver/tests/test_message_review_settings.py`
- [X] T079 [US5] Support `approve_and_trust` in `resolve_held_message()` in `zerver/actions/held_messages.py` and in `zerver/views/message_reviews.py`: trust only after successful approval, in the same transaction, checking `can_trust`; take the `Stream` lock after the held row's (R4)
- [X] T080 [US5] Add **Approve & trust** to `web/src/review_queue_ui.ts` where `can_trust` is true, and the trusted senders list to the channel's **Review** section, accepting users but not groups, in `web/src/stream_settings_components.ts` and `web/templates/stream_settings/channel_permissions.hbs`
- [X] T081 [P] [US5] Document trusted senders in `starlight_help/src/content/docs/review-messages.mdx` and `starlight_help/src/content/docs/configure-message-review.mdx`

**Checkpoint**: Quickstart scenario 10 passes

---

## Phase 8: User Story 4 - Act from an email without signing in (Priority: P2)

**Goal**: Reviewers are notified, and can decide from an email with one confirmation. Senders who are offline hear that their message waits.

**Independent Test**: Trigger a reviewer email, open its links without a session, and check the outcome, the recorded actor, and repeated, expired and altered links.

### Tests for User Story 4 ⚠️

- [X] T082 [US4] Write tests in `zerver/tests/test_message_review_email.py` for the page and both `POST` endpoints: opening changes nothing (SC-005), each `status` in contracts/email-links.md, sender credentials limited to their role, lost access and deactivation, claims by others, version mismatch, required sign-in as the same user when content is off, response headers, rate limit, audit log entries naming the recipient, and tokens absent from logs
- [X] T083 [US4] Write tests in `zerver/tests/test_message_review_email.py` for the rules in R13: the 10-minute window per kind, combined channels, no repeats after edits, own and claimed items, items the classifier is still judging, hand-offs, disabled settings, and push payloads with only counts and channel names

### Reviewer notifications and links

- [X] T084 [US4] Create `zerver/lib/held_message_email.py` with creation and lookup of credentials (R12), storing only what data-model.md defines for `HeldMessageEmailCredential.token_hash` and taking the role from `HeldMessageEmailCredential.role`
- [X] T085 [US4] Add the page and the `view` and `act` endpoints in `zerver/views/message_review_email.py` and `zproject/urls.py`, resolving through `resolve_held_message()` with route `email`. Add the rate limit rule to `zproject/default_settings.py` and `zerver/lib/rate_limiter.py`, and `credential` to `zerver/filters.py` with a test in `zerver/tests/test_exception_filter.py`
- [X] T086 [US4] Build the page in `templates/zerver/message_review_email.html`, `web/src/portico/message_review_email.ts` and `web/styles/portico/`, with an entry in `web/webpack.assets.json`: read the credential from the fragment, show the states in contracts/email-links.md, preselect the action, confirm in one tap, and link to the Review queue if the fragment is missing. Test in `web/tests/message_review_email.test.cjs`
- [X] T087 [US4] Expose both reviewer notification settings from data-model.md (`UserBaseSettings.enable_review_queue_push_notifications`, `UserBaseSettings.enable_review_queue_email_notifications`) in `property_types` in `zerver/models/users.py`, `zerver/views/user_settings.py`, `zerver/views/realm.py`, `zerver/openapi/zulip.yaml`, `web/src/settings_config.ts` and `web/src/user_settings.ts`
- [X] T088 [US4] Write the reviewer email in `templates/zerver/emails/review_queue.html`, `.txt` and `.subject.txt`, and its sending in `zerver/lib/held_message_email.py`, leaving out content and topic where FR-047 applies. Add its unsubscribe link in `zerver/views/unsubscribe.py`
- [X] T089 [US4] Add the `message_review` push notification to `zerver/lib/push_notifications.py` (R13), document its payload in `zerver/openapi/zulip.yaml` and `api_docs/mobile-notifications.md`, and test in `zerver/tests/test_push_notifications.py` and `zerver/tests/test_e2ee_push_notifications.py`
- [X] T090 [US4] Choose recipients and items as in R13 and send both kinds from `zerver/management/commands/process_held_messages.py`, recording each in `HeldMessageNotification.kind` and `HeldMessageNotification.sent_at` (see data-model.md) (depends on T088, T089)

### Completing User Story 2

- [X] T091 [US2] Send the sender's waiting email once, after 15 minutes offline (FR-022, R13), from `zerver/management/commands/process_held_messages.py`, with templates `templates/zerver/emails/held_message_waiting.html`, `.txt` and `.subject.txt` and sender credentials, setting `HeldMessage.sender_emailed_at` (see data-model.md). Skip bots. Test in `zerver/tests/test_message_review_email.py`
- [X] T092 [P] [US4] Document emails, one-click links, forwarding and notification settings in `starlight_help/src/content/docs/review-messages.mdx` and `starlight_help/src/content/docs/messages-waiting-for-review.mdx`

**Checkpoint**: Quickstart scenarios 7, 8, 9 and 14 pass

---

## Phase 9: User Story 6 - Ask our own classifier first (Priority: P3)

**Goal**: An organization's classifier resolves clear cases, and people see the rest.

**Independent Test**: Connect a stub classifier that returns each verdict, errors and delays, and check the outcome for each.

### Tests for User Story 6 ⚠️

- [X] T093 [US6] Write tests in `zerver/tests/test_message_review_classifier.py`, using `responses`, for each result in contracts/classifier.md, outdated versions, claimed items, one retry after 30 seconds, the total deadline for slow answers, oversized answers, and errors whose text contains the address being neither stored nor logged
- [X] T094 [P] [US6] Write tests in `zerver/tests/test_message_review_settings.py` for inheritance, who may edit and see addresses (FR-004, FR-010), raw responses for organization administrators only, and test rate limits

### Implementation for User Story 6

- [X] T095 [US6] Create `zerver/lib/held_message_classifier.py`: choose the classifier in effect, build the payload, send it through `OutgoingSession` with the limits in R11, and turn the answer into a verdict or error code (FR-051)
- [X] T096 [US6] Create `zerver/worker/held_message_classifier.py`. It makes the request outside any transaction, then applies the verdict through `resolve_held_message()` or records it, setting `HeldMessage.classifier_state`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason` and `HeldMessage.classifier_error` as defined in data-model.md
- [X] T097 [P] [US6] Register the `held_message_classifier` queue in `puppet/zulip/manifests/app_frontend_base.pp` and `scripts/lib/check_rabbitmq_queue.py`, and check that `tools/run-dev` starts its worker
- [X] T098 [US6] Queue a request after holding and after each edit, resetting the attempt fields, in `zerver/actions/held_messages.py`. Queue retries and unfinished attempts from `HeldMessage.classifier_attempts` and `HeldMessage.classifier_next_attempt_at` (see data-model.md) in `zerver/management/commands/process_held_messages.py`
- [X] T099 [US6] Add setting and testing of channel and organization classifiers from contracts/rest-api.md in `zerver/actions/message_review_settings.py`, `zerver/views/message_review_settings.py` and `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml`, and return `classifier_mode` and `classifier_url` from T071. Validate `MessageReviewClassifier.url` and `MessageReviewClassifier.mode` as in data-model.md, log changes with scheme, host and port only, and add the test rate limit to `zproject/default_settings.py` and `zerver/lib/rate_limiter.py`
- [X] T100 [US6] Add the classifier choice and **Test** to the channel's **Review** section in `web/src/stream_ui_updates.ts` and `web/templates/stream_settings/channel_permissions.hbs`, saying when the organization default applies, and show verdict, reason and error in `web/src/review_queue_ui.ts`. Show raw responses as plain text
- [X] T101 [US6] Create the **Message review** panel in organization settings, with the default classifier, **Test** and the warning about private channels: `web/src/settings_message_review.ts`, `web/templates/settings/message_review_admin.hbs`, `web/templates/settings/admin_tab.hbs`, `web/src/admin.ts`, `web/src/settings_sections.ts` and `web/src/settings_panel_menu.ts`
- [X] T102 [P] [US6] Explain allowing an internal classifier address in `docs/production/deployment.md`, describe the request and answer in a new `api_docs/message-review-classifier.md` linked from `api_docs/sidebar_index.md`, and update `starlight_help/src/content/docs/configure-message-review.mdx`

**Checkpoint**: Quickstart scenarios 12 and 13 pass

---

## Phase 10: User Story 7 - Set up and oversee review (Priority: P3)

**Goal**: Administrators can see who decided what, how review performs, and what needs their attention.

**Independent Test**: Change each setting as each role, checking who is allowed, which combinations are refused and what is logged.

### Tests for User Story 7 ⚠️

- [X] T103 [US7] Write tests in `zerver/tests/test_message_review_settings.py` that every setting change, resolution route, administrator release and trust change appears in the audit view with actor and old and new values, without content or credentials (FR-056); that others are refused; that statistics are correct, including after purging; and that existing channels are unchanged (AS1)

### Implementation for User Story 7

- [X] T104 [US7] Add the audit log and statistics endpoints of contracts/rest-api.md in `zerver/views/message_review_settings.py` and `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml`. The log contains only review entries, including review-related changes among the existing channel event types; statistics come from `HeldMessage` rows (R18)
- [X] T105 [US7] Add the audit log and statistics to `web/src/settings_message_review.ts` and `web/templates/settings/message_review_admin.hbs`, with empty and loading states
- [X] T106 [P] [US7] Warn in the channel's **Review** section when `has_active_reviewers` is false, in `web/src/stream_ui_updates.ts` and `web/templates/stream_settings/channel_permissions.hbs`
- [X] T107 [US7] Add the onboarding step `suggest_message_review` in `zerver/lib/onboarding_steps.py`, `realm_message_review_suggested_channel_id` in `zerver/lib/events.py` and `zerver/openapi/zulip.yaml`, and the banner in `web/src/navbar_alerts.ts`, under the conditions in contracts/web-ui.md (FR-061). Test in `zerver/tests/test_onboarding_steps.py` and `zerver/tests/test_events.py`
- [X] T108 [P] [US7] Document the audit log, statistics, and what export and import leave out (R19) in `starlight_help/src/content/docs/configure-message-review.mdx`

**Checkpoint**: All stories complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T109 [P] Write `docs/subsystems/message-review.md` (flow, lock order, the security properties in plan.md, how to add a sending path) and link it from `docs/subsystems/index.md` and `docs/subsystems/sending-messages.md`
- [X] T110 Check each of the plan's "Security properties to preserve" against the finished code, starting with every use of `HeldMessage` outside `zerver/lib/message_review.py`. Extend `zerver/tests/test_message_review_access.py` for any surface not yet covered, including emails, push and classifier (SC-002)
- [X] T111 Check all new views with the `visual-test` skill and `.claude/rules/ui-testing.md`: both themes, phone widths, keyboard use, long translations. Fix problems in `web/styles/review_queue.css` and the other files concerned
- [X] T112 Run all commands under "Automated checks" in `specs/001-message-review/quickstart.md`, plus `./tools/test-backend --include-transaction-tests` and coverage of the new modules
- [ ] T113 Run all 14 scenarios in `specs/001-message-review/quickstart.md`, and time scenario 7 against SC-004 and live updates against SC-008. **Partly done**: scenario 13 needs a production-like installation with Smokescreen, and SC-004 needs people and a real mail provider; see "Validation record" in plan.md
- [X] T114 Collect the open points under "Decisions to confirm" in `specs/001-message-review/plan.md` and the decisions above for the maintainers, then go through the `self-review` skill before suggesting a pull request

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup -> Foundational -> US1 -> US2 -> Turning review on (MVP)
                                              |
                                              +--> US3 (team) --> US5 (trust) --> US4 (email)
                                              |        |
                                              |        +--> US6 (classifier) --> US7 (oversight)
                                              |
Polish: after all wanted stories
```

- **Foundational** blocks everything. T012 is a separate deployment, after T010 is in production.
- **US2** needs US1's holding, resolving and feed (T022, T030, T044).
- **US3** needs the MVP. Claims already exist in the schema and access rules, so nothing in US1 changes.
- **US5** needs the MVP; the case of a hand-off recipient who can't trust also needs US3.
- **US4** needs US5 for **Approve & trust** on the page, and US3 for "in review" links. Without US5, that button is simply not offered.
- **US6** needs the MVP, and US3 for claimed items and T071. The rule that reviewers aren't notified while the classifier is judging takes effect when both US4 and US6 exist.
- **US7** needs T071 (US3) and the panel from T101 (US6), and covers events from all other stories.

### Within Each Story

Tests first, then actions and library code, API, web app and documentation. Tasks naming the same file run in the listed order.

### Shared files

`zerver/actions/held_messages.py`, `zerver/openapi/zulip.yaml`, `zproject/urls.py`, `web/src/review_queue_ui.ts`, `process_held_messages.py` and `channel_permissions.hbs` are changed by several stories. People working on stories in parallel should agree on who merges first.

## Requirement Coverage

| Requirement | Tasks |
|---|---|
| FR-001 | T059, T060 |
| FR-002 | T005, T014 |
| FR-003 | T010, T058 |
| FR-004 | T056, T057 |
| FR-005 | T056, T057 |
| FR-006 | T077, T078 |
| FR-007 | T076, T077 |
| FR-008 | T099, T101 |
| FR-009 | T013, T014 |
| FR-010 | T094, T099 |
| FR-011 | T021, T023, T024, T025 |
| FR-012 | T026, T043 |
| FR-013 | T011, T015, T019, T032, T110 |
| FR-014 | T027, T028 |
| FR-015 | T022, T030, T055 |
| FR-016 | T022, T026 |
| FR-017 | T044, T055 |
| FR-018 | T050, T052, T053 |
| FR-019 | T051, T054 |
| FR-020 | T015, T032 |
| FR-021 | T035, T044 |
| FR-022 | T091 |
| FR-023 | T045, T047 |
| FR-024 | T036, T046 |
| FR-025 | T067, T072 |
| FR-026 | T014, T030, T069 |
| FR-027 | T067, T074 |
| FR-028 | T030, T046 |
| FR-029 | T014, T067, T068 |
| FR-030 | T065, T068 |
| FR-031 | T070, T073 |
| FR-032 | T030, T046 |
| FR-033 | T018, T030 |
| FR-034 | T018, T030 |
| FR-035 | T079, T080 |
| FR-036 | T018, T030 |
| FR-037 | T031, T038 |
| FR-038 | T038 |
| FR-039 | T037, T061 |
| FR-040 | T086, T088 |
| FR-041 | T084, T085 |
| FR-042 | T085, T086 |
| FR-043 | T082, T085 |
| FR-044 | T082, T085 |
| FR-045 | T082, T085 |
| FR-046 | T085, T086 |
| FR-047 | T085, T088, T091 |
| FR-048 | T095, T098 |
| FR-049 | T093, T096 |
| FR-050 | T096, T098 |
| FR-051 | T095, T102 |
| FR-052 | T099, T100, T101 |
| FR-053 | T087 |
| FR-054 | T083, T090 |
| FR-055 | T083, T089 |
| FR-056 | T030, T067, T077, T099, T104 |
| FR-057 | T003, T030, T050, T067 |
| FR-058 | T104, T105 |
| FR-059 | T033, T035, T036, T070 |
| FR-060 | T002, T014 |
| FR-061 | T107 |
| FR-062 | T062, T102 |

---

## Parallel Opportunities

- **Foundational**: T005, T006, T007 and T008 while T003 is written; T016 at any time
- **US1**: T019 with T020; later T029, T039 and T045
- **US2**: T049 alongside the other tests
- **US3**: T065 with T066; T075
- **US5 and US4**: help articles (T081, T092)
- **US6**: T094, T097 and T102
- **US7**: T106 with T108
- **Between stories**: after US3, one person can take US5 and US4 while another takes US6

### Examples

```bash
# Foundational: independent model files
Task T005: "Add the review fields to zerver/models/streams.py"
Task T006: "Add the notification setting columns to zerver/models/users.py"
Task T007: "Add Attachment.held_messages to zerver/models/messages.py"
Task T008: "Add event types to zerver/models/realm_audit_logs.py"

# US1: tests in separate files
Task T019: "Disclosure test in zerver/tests/test_message_review_access.py"
Task T020: "Concurrency tests in zerver/transaction_tests/test_message_review.py"

# US2: tests in separate files
Task T048: "Edit and withdrawal tests in zerver/tests/test_message_review.py"
Task T049: "Concurrency tests in zerver/transaction_tests/test_message_review.py"

# US3: tests in separate files
Task T065: "Hand-off tests in zerver/tests/test_message_review_access.py"
Task T066: "Claim races in zerver/transaction_tests/test_message_review.py"

# US5: independent of the code
Task T080: "Approve & trust in web/src/review_queue_ui.ts"
Task T081: "Trusted senders in the help center"

# US4: after the emails and links work
Task T091: "Sender's waiting email"
Task T092: "Emails and links in the help center"

# US6: independent of the worker's code
Task T097: "Register the queue in puppet and scripts"
Task T102: "Classifier documentation"

# US7
Task T106: "Warning in the channel's Review section"
Task T108: "Oversight in the help center"
```

---

## Implementation Strategy

### MVP First

The MVP is Phases 1 to 5: US1 and US2 together. US1 alone isn't enough, because the spec makes both P1 and the plan forbids turning review on before senders can withdraw. Stop after T063 and validate with a design partner before going on.

### Incremental Delivery

1. **MVP**: hold, review, edit, withdraw, settings
2. **US3**: teams with several reviewers
3. **US5**: less review work over time
4. **US4**: notifications and email, needed by Lakeshore and for the ten-minute goal (SC-001)
5. **US6**: organizations with a classifier
6. **US7**: oversight, statistics, setup suggestion

Each step can be deployed alone. Until US4, reviewers aren't notified and have to watch the queue's count.

### Where a maintainer should look first

T009 and T012 (migrations), T014 (access), T030 (delivery), T026 (`id: 0`, costly to change later) and T085 (acting without signing in).
