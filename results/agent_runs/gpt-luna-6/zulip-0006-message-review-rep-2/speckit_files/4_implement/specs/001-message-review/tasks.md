---
description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/message-review-api.md`, `research.md`, and `quickstart.md`

**Tests**: Focused backend and frontend test tasks are included because the repository contribution requirements require tests for server and UI changes.

**Organization**: Tasks are grouped by user story. The shared persistence and atomic-transition foundation is completed first.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they touch independent files and have no unfinished dependencies.
- **[Story]**: User story label for story-specific work.
- Tasks name the implementation files or directories to change.

## Phase 1: Setup (Shared Persistence)

**Purpose**: Create the durable review records shared across sender, reviewer, trust, and classifier workflows.

- [X] T001 Implement `ChannelReviewSettings`, `MessageReviewClassifier`, `HeldMessage`, `MessageReviewHistory`, and `MessageReviewActionLink` in `zerver/models/message_review.py`. Follow the canonical field definitions for `ChannelReviewSettings.stream`, `ChannelReviewSettings.review_policy`, `ChannelReviewSettings.reviewer_group`, `ChannelReviewSettings.skip_review_group`, `ChannelReviewSettings.classifier_mode`, `ChannelReviewSettings.classifier`, `ChannelReviewSettings.updated_at`, `MessageReviewClassifier.realm`, `MessageReviewClassifier.name`, `MessageReviewClassifier.endpoint_url`, `MessageReviewClassifier.credential`, `MessageReviewClassifier.created_by`, `MessageReviewClassifier.updated_at`, `HeldMessage.id`, `HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.sender`, `HeldMessage.content`, `HeldMessage.topic`, `HeldMessage.attachment_path_ids`, `HeldMessage.date_sent`, `HeldMessage.state`, `HeldMessage.claimant`, `HeldMessage.claim_expires_at`, `HeldMessage.content_version`, `HeldMessage.classifier`, `HeldMessage.classifier_version`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.state_changed_at`, `HeldMessage.expires_at`, `HeldMessage.resolved_message`, `HeldMessage.resolution_reason`, `HeldMessage.reminder_sent_at`, `HeldMessage.rejected_content_delete_at`, `MessageReviewHistory.held_message`, `MessageReviewHistory.actor`, `MessageReviewHistory.event_type`, `MessageReviewHistory.source`, `MessageReviewHistory.from_user`, `MessageReviewHistory.to_user`, `MessageReviewHistory.note`, `MessageReviewHistory.created_at`, `MessageReviewActionLink.held_message`, `MessageReviewActionLink.token_digest`, `MessageReviewActionLink.allowed_actions`, `MessageReviewActionLink.created_at`, `MessageReviewActionLink.expires_at`, and `MessageReviewActionLink.revoked_at` in `data-model.md`; keep validation in the model/action layer consistent with that document.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Integrate organization-wide settings and audit events, install the schema, and establish shared permission-safe atomic transitions before story work.

- [X] T002 Extend `Realm` in `zerver/models/realms.py` with `Realm.message_review_default_classifier` and `Realm.message_review_pending_item_limit` as specified in the Realm integration section of `data-model.md`; add the review audit event types in `zerver/models/realm_audit_logs.py`, recording action metadata without held content or credentials.
- [X] T003 Create the database migration under `zerver/migrations/` for the review models, Realm settings, audit event types, foreign keys, and documented queue/lifecycle indexes; preserve effective review-off behavior for existing and new channels and create no pending rows.
- [X] T004 Implement shared authorization-safe item lookup, row-locked terminal transitions, content-version checks, review-history writes, and audit-log helper functions in `zerver/actions/message_review.py` and `zerver/lib/message_review.py` so all human, email, classifier, withdrawal, and expiry actions use the same atomic lifecycle.
- [X] T005 Add focused tests for model constraints, authorization boundaries, and exactly-once/version-checked shared transitions in `zerver/tests/test_message_review.py`.

**Checkpoint**: Persistence, organization settings, audit types, and shared transition primitives are ready for story implementation.

---

## Phase 3: User Story 1 - Configure channel review (Priority: P1)

**Goal**: Let channel and organization administrators configure review policies, reviewer/skip-review groups, and channel classifier inheritance or overrides.

**Independent Test**: Configure two channels with different policies and reviewer groups; verify their settings persist independently, policy evaluation selects the expected sender populations and reviewers, and an enabled policy with no effective reviewer is rejected.

### Tests for User Story 1

- [X] T006 [US1] Add backend tests for policy choices and sender-population evaluation, default-off behavior, administrator/moderator/bot-owner exemptions, same-organization group/classifier validation, empty reviewer rejection, effective administrator-group defaults, and settings audit snapshots in `zerver/tests/test_message_review.py`.
- [X] T007 [P] [US1] Add frontend tests for channel review settings controls, inherited/selected/disabled classifier modes, and invalid reviewer configuration in `web/tests/stream_settings_ui.test.cjs`.

### Implementation for User Story 1

- [X] T008 [US1] Implement channel policy evaluation and effective reviewer/skip-review group resolution, including administrator/moderator exemptions, bot-owner policy, new-member age threshold, and system-role group handling in `zerver/lib/message_review.py`.
- [X] T009 [US1] Add channel and organization settings actions with atomic validation and before/after audit snapshots in `zerver/actions/streams.py` and `zerver/actions/realm_settings.py`.
- [X] T010 [US1] Expose channel review settings through the existing stream settings endpoints and schemas in `zerver/views/streams.py`, `zerver/views/realm.py`, and `zerver/openapi/zulip.yaml`; preserve omitted-field behavior and reject invalid updates without partial writes.
- [X] T011 [US1] Add channel review policy, reviewer group, skip-review group, and classifier-mode controls to `web/src/stream_settings_components.ts`, `web/src/stream_settings_data.ts`, `web/src/stream_settings_api.ts`, and `web/src/stream_settings_ui.ts`.

**Checkpoint**: Administrators can configure distinct, valid review policies per channel and audit changes.

---

## Phase 4: User Story 2 - Send and manage a waiting message (Priority: P1)

**Goal**: Hold eligible sends after normal validation, expose status/content only to the sender and authorized reviewers, and allow sender edits and withdrawal.

**Independent Test**: Send as a covered user and verify a waiting item is returned and visible to its sender; verify an unrelated channel member cannot retrieve its content from ordinary message surfaces; edit and withdraw the item; confirm existing send permission failures still fail normally.

### Tests for User Story 2

- [X] T012 [US2] Add backend tests for hold-after-validation ordering, policy exemptions, pending cap, sender-only status/edit/withdraw, content-version increments, attachment handling, and ordinary-feed privacy in `zerver/tests/test_message_review.py`.
- [X] T013 [P] [US2] Add frontend tests for held-send responses, waiting/in-review status, sender edit and withdrawal controls, and content-free status events in `web/tests/message_review.test.cjs`.

### Implementation for User Story 2

- [X] T014 [US2] Integrate review policy evaluation after existing access, posting-permission, and content validation in `zerver/actions/message_send.py`; create a `HeldMessage` rather than a `Message` for covered sends, apply the pending-item limit, and preserve normal send behavior otherwise.
- [X] T015 [US2] Implement sender list/detail/edit/withdraw endpoints and attachment-reference updates in `zerver/views/message_review.py` and `zerver/actions/message_review.py`; increment `content_version` on edits and requeue assessment hooks without making pending content an ordinary message.
- [X] T016 [US2] Return the documented review item identifier and waiting status for held `POST /messages` responses, and emit sender-scoped `message_review` events for waiting/in-review status changes in `zerver/views/message_send.py`, `zerver/lib/events.py`, and `zerver/actions/message_review.py`.
- [ ] T017 [US2] Ensure mention, group-mention, alert-word, push, and status notifications can indicate that a message is waiting without exposing its content, and ensure pending items remain absent from ordinary fetch, search, unread, recent-conversation, inbox, and email-digest paths in `zerver/lib/message.py`, `zerver/lib/user_message.py`, `zerver/lib/push_notifications.py`, `zerver/lib/digest.py`, `zerver/actions/push_notifications.py`, `zerver/worker/digest_emails.py`, `zerver/views/message_fetch.py`, and `zerver/views/message_send.py`. Content-free server events and browser desktop notifications are implemented; offline mobile push remains unintegrated because this repository has no Message Review mobile push event/client contract.
- [X] T018 [US2] Implement the single 15-minute sender reminder worker and its view/withdraw action links using `zerver/worker/message_review.py`, `zerver/actions/message_review.py`, and `templates/zerver/emails/message_review_reminder.txt`.
- [X] T019 [US2] Add sender waiting-item views, status updates, edit/withdraw actions, and authorized content rendering in `web/src/message_review.ts`, `web/src/message_review_ui.ts`, and `web/src/message_events.ts`.
- [X] T020 [US2] Document the held-send response and sender lifecycle endpoints in `zerver/openapi/zulip.yaml` and add the user-facing sender workflow to `starlight_help/src/content/docs/channel-posting-policy.mdx`.

**Checkpoint**: Covered sends stay out of ordinary delivery and are manageable by their sender while pending.

---

## Phase 5: User Story 3 - Review, coordinate, and resolve messages (Priority: P1)

**Goal**: Give reviewers one authorized queue with claim, handoff, resolution, email, bulk, notification, expiry, retention, and audit workflows.

**Independent Test**: Place pending items in multiple channels; verify authorized queue ordering and claim state, hand off an item, approve one and reject another, and confirm original send metadata is preserved on approval and no rejected content is delivered.

### Tests for User Story 3

- [X] T021 [US3] Add backend tests for queue authorization/order/pagination, claims and lapse, handoff, direct unclaimed resolution, approval/rejection, email-link idempotency, bulk per-item outcomes, expiry, retention, audit history, and reviewer notifications in `zerver/tests/test_message_review.py`.
- [X] T022 [P] [US3] Add frontend tests for queue rendering, claims, handoff, approval/rejection, bulk selection, and event-driven updates in `web/tests/message_review_queue.test.cjs`.

### Implementation for User Story 3

- [X] T023 [US3] Implement the shared cross-channel reviewer queue and item-detail endpoint with oldest-first ordering, stable pagination, handed-item visibility, claim/classifier/history fields, and per-item authorization in `zerver/views/message_review.py` and `zerver/lib/message_review.py`.
- [X] T024 [US3] Implement claim, release, claimant-only handoff, active organization-reviewer validation, claim refresh, and 30-minute claim lapse processing in `zerver/actions/message_review.py` and `zerver/worker/message_review.py`.
- [X] T025 [US3] Implement atomic approve/reject resolution for claimed items and direct resolution of unclaimed items; revalidate current channel/content, deliver latest content/topic/attachments with original sender and send time through the normal delivery action, and apply rejection retention in `zerver/actions/message_review.py`.
- [X] T026 [US3] Implement bulk approval/rejection for up to 50 IDs with independent authorization and terminal-state outcomes in `zerver/views/message_review.py` and `zerver/actions/message_review.py`.
- [X] T027 [US3] Implement digest and reviewer email action links with hashed purpose-scoped tokens, POST-only mutations, safe confirmation GETs, revocation, team attribution, and idempotent completed outcomes in `zerver/actions/message_review.py`, `zerver/views/message_review.py`, `zerver/worker/message_review.py`, `templates/zerver/emails/message_review_digest.txt`, and `templates/zerver/emails/message_review_digest.subject.txt`.
- [X] T028 [US3] Implement 14-day unresolved-item expiry as rejection with reason `Expired`, 30-day rejected-content/history deletion, and matching audit events in `zerver/worker/message_review.py` and `zerver/actions/message_review.py`.
- [ ] T029 [US3] Add reviewer queue badges and configured mobile/email notifications, enforcing a minimum 10-minute digest interval in `zerver/actions/message_review.py` and `zerver/worker/message_review.py`. Queue badges and rate-limited email digests are implemented; offline mobile push remains unintegrated because this repository has no Message Review mobile push event/client contract.
- [X] T030 [US3] Build the cross-channel Review queue, item detail, claim/handoff/resolution controls, bulk actions, pagination, and authorized queue event handling in `web/src/message_review_queue.ts`, `web/src/message_review_ui.ts`, and `web/src/message_events.ts`.
- [X] T031 [US3] Document reviewer queue, claim, handoff, resolution, bulk, and email action request/response schemas in `zerver/openapi/zulip.yaml` and add the endpoint routes to `api_docs/zulip-urls.md` following the existing API documentation workflow.

**Checkpoint**: Reviewers can coordinate and resolve authorized items through the queue or email without duplicate delivery.

---

## Phase 6: User Story 4 - Build trust through review (Priority: P2)

**Goal**: Allow an authorized reviewer to approve the current item and trust its sender for that channel in the same action.

**Independent Test**: Approve and trust a sender in one channel, then verify their next message bypasses review only in channels whose skip-review group includes them; verify system-role groups do not offer trust.

### Tests for User Story 4

- [X] T032 [US4] Add backend tests for approve-and-trust atomicity, channel-scoped membership, existing skip-review groups, and system-role restrictions in `zerver/tests/test_message_review.py`.

### Implementation for User Story 4

- [X] T033 [US4] Implement `approve_and_trust` in `zerver/actions/message_review.py`, adding the sender to the channel's eligible skip-review group and approving the current held item atomically; reject the trust action for system-role groups.
- [X] T034 [US4] Expose approve-and-trust in authenticated and email resolution schemas and show the action only when the configured skip-review group supports membership changes in `zerver/views/message_review.py`, `zerver/openapi/zulip.yaml`, and `web/src/message_review_ui.ts`.

**Checkpoint**: A successful trust action delivers the current item and bypasses future review only for the configured channel group.

---

## Phase 7: User Story 5 - Use an organization's classifier (Priority: P2)

**Goal**: Configure and test an organization classifier, assess held versions asynchronously, automatically apply clear verdicts, and leave uncertain or failed items for people.

**Independent Test**: Configure a classifier to return approve, reject, review, malformed output, timeout, and stale-version results; verify only current clear verdicts resolve items and all other outcomes remain visible to human reviewers.

### Tests for User Story 5

- [X] T035 [US5] Add backend tests for classifier CRUD/default selection, write-only credentials, endpoint safety, test response timing/sample, verdict validation, timeout/error fallback, stale versions, and audit outcomes in `zerver/tests/test_message_review.py`.
- [X] T036 [P] [US5] Add frontend tests for classifier configuration, connectivity test results, and channel inheritance/override presentation in `web/tests/message_review_classifier.test.cjs`.

### Implementation for User Story 5

- [X] T037 [US5] Implement organization classifier create/update/delete, default selection, pending-item cap settings, write-only credential handling, and non-mutating classifier test endpoint in `zerver/actions/realm_settings.py` and `zerver/views/message_review.py`.
- [X] T038 [US5] Implement the asynchronous classifier worker and safe HTTPS request validation, including DNS-resolved destination checks, private/loopback/link-local rejection, disabled redirects, 10-second timeout, bounded response size/schema, and current-content-version persistence in `zerver/lib/message_review_classifier.py` and `zerver/worker/message_review.py`.
- [X] T039 [US5] Apply current-version approve/reject verdicts through the shared locked transition, retain `review` and error verdicts for human reviewers, and record classifier history/audit outcomes in `zerver/actions/message_review.py` and `zerver/worker/message_review.py`.
- [X] T040 [US5] Add organization classifier management and test-result controls, plus channel default/override status, in `web/src/settings_org.ts`, `web/src/message_review_classifier.ts`, and `web/src/stream_settings_components.ts`.
- [X] T041 [US5] Document classifier administration and classifier-related API schemas in `starlight_help/src/content/docs/customize-organization-settings.mdx` and `zerver/openapi/zulip.yaml`.

**Checkpoint**: Classifier verdicts are asynchronous, version-safe, auditable, and fall back to human review on uncertainty or failure.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-story documentation and run the feature validation scenarios.

- [X] T042 [P] Update `specs/001-message-review/quickstart.md` with final implementation paths and commands after the API and UI are complete.
- [X] T043 Review held-content access boundaries across sender, reviewer, normal message, email, search, unread, inbox, export, and notification paths against `specs/001-message-review/quickstart.md` and fix any gaps in the affected modules.
- [X] T044 Run the backend, frontend, lint, and manual browser checks listed in `specs/001-message-review/quickstart.md` and record any implementation follow-up in the relevant story task. Backend, Node, lint, OpenAPI, Django, migration, and targeted desktop/mobile browser checks pass.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Creates the shared review models; no user story can use pending items before this is complete.
- **Foundational (Phase 2)**: Depends on Setup; installs Realm/audit schema and shared atomic lifecycle helpers and blocks all user stories.
- **User Stories (Phase 3+)**: US1 must precede US2 because sending depends on configured policy. US2 must precede US3 because the queue requires pending items. US4 uses US3's resolution action. US5 requires US1 classifier configuration and US2 held items; its worker can proceed independently of the reviewer queue after those prerequisites.
- **Polish (Phase 8)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes channel policy and reviewer configuration.
- **US2 (P1)**: Starts after US1; creates and exposes held messages.
- **US3 (P1)**: Starts after US2; provides human queue, actions, email, and retention workflows.
- **US4 (P2)**: Starts after US3; extends the resolution action with trust.
- **US5 (P2)**: Starts after US1 and US2; can be developed alongside US3/US4 after those prerequisites because classifier resolution uses the shared transition foundation.

### Within Each User Story

- Backend and frontend tests use separate files and may be prepared in parallel when marked `[P]`.
- Implementations follow the data flow: policy/configuration, endpoint/action, event/client integration, then cross-cutting notification or documentation work.
- Do not expose pending content through normal message delivery or notification paths; approval alone enters the existing delivery action.

### Parallel Opportunities

- **US1**: T007 frontend tests can run alongside T006 backend tests; UI work follows the API contract in T010.
- **US2**: T013 frontend tests can run alongside T012 backend tests; sender UI work can proceed against the contract after T015/T016 are agreed.
- **US3**: T022 queue UI tests can run alongside T021 backend tests; queue UI implementation can proceed independently from worker and lifecycle implementation once the endpoint contract is settled.
- **US5**: T036 frontend tests can run alongside T035 backend tests; organization settings UI can proceed independently from classifier worker code once the API contract is settled.
- **Cross-story**: US5 backend and UI work can run alongside US3/US4 after US1 and US2 are complete.

---

## Parallel Example: User Story 3

```text
Task: T021 Add backend tests for queue, claims, resolution, email, bulk, expiry, and audit in zerver/tests/test_message_review.py
Task: T022 Add frontend tests for queue rendering and actions in web/tests/message_review_queue.test.cjs

After the contracts are settled, separate contributors can work on:
Task: T024 Implement claims, handoff, and claim lapse in zerver/actions/message_review.py and zerver/worker/message_review.py
Task: T027 Implement email action-link and reviewer digest delivery in zerver/views/message_review.py, zerver/worker/message_review.py, and templates/zerver/emails/
Task: T030 Build the queue UI in web/src/message_review_queue.ts and web/src/message_review_ui.ts
```

---

## Implementation Strategy

### First Usable MVP (User Stories 1–3)

1. Complete Phase 1 and Phase 2 so configuration and item transitions are stored and audited safely.
2. Complete US1 to configure channel policies, then US2 to hold and expose eligible sends safely.
3. Complete US3 so reviewers can resolve held messages and senders are not left waiting indefinitely.
4. Validate the MVP across two channels, including one approval, one rejection, and the ordinary-message privacy boundary.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Add US1 configuration, US2 sender hold/status/edit/withdraw behavior, and US3 human reviewer queue/resolution for the first usable release.
3. Add US4 channel-scoped trust and US5 classifier automation after their dependencies are available.
4. Complete Phase 8 privacy review and quickstart validation.

### Parallel Team Strategy

1. Complete shared persistence and lifecycle primitives together.
2. After US1 and US2, split US3 queue/client work from worker/email work where contracts and files do not conflict.
3. Start US5 classifier API/worker/UI work alongside US3/US4 once US1 and US2 are complete.

## Notes

- `[P]` marks tasks on independent files with no unfinished dependency.
- `[US1]` through `[US5]` map directly to the feature specification's user stories.
- Field-level constraints are sourced from `specs/001-message-review/data-model.md`; tasks reference the canonical `Entity.field` entries instead of duplicating their constraint prose.
- The tasks define work only; run the commands and browser scenarios in `quickstart.md` when implementing and verifying the feature.
