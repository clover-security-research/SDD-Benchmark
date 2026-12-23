---
description: "Task list for Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/review-api.md`, and `quickstart.md`

**Tests**: Focused tests are included because the specification defines independent acceptance checks and the quickstart names backend, frontend, schema, and end-to-end checks.

**Organization**: Tasks are grouped by user story. Existing Zulip Django, worker, event, and web-app infrastructure is reused; no new project or dependency setup is required.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it uses a distinct file and has no incomplete-task dependency.
- **[Story]**: User story served by the task.
- Every task names its implementation or test file path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Reuse the existing Zulip project structure and tooling; there are no project initialization tasks for this feature.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence and authorization/event primitives required by the story implementations.

- [ ] T001 Define the message-review persistence models and online-safe schema migration in `zerver/models/message_review.py` and `zerver/migrations/`. Apply the canonical field constraints from `data-model.md` to **Channel review policy.stream**, **Channel review policy.policy**, **Channel review policy.review_group**, **Channel review policy.skip_review_group**, **Channel review policy.classifier_mode**, **Channel review policy.classifier**, **Channel review policy.updated_by**, **Channel review policy.updated_at**; **Organization review settings.realm**, **Organization review settings.default_classifier**; **Classifier configuration.realm**, **Classifier configuration.name**, **Classifier configuration.endpoint_url**, **Classifier configuration.credential**, **Classifier configuration.enabled**, **Classifier configuration.timestamps**; **Held message.sender**, **Held message.stream**, **Held message.realm**, **Held message.reserved_message_id**, **Held message.original_sent_at**, **Held message.created_at**, **Held message.attachments**, **Held message.content_revision**, **Held message.status**, **Held message.resolved_at**, **Held message.resolved_by**, **Held message.resolution_source**, **Held message.resolution_reason**, **Held message.claimer**, **Held message.claimed_at**, **Held message.last_claim_activity_at**, **Held message.handoff_recipient**, **Held message.delete_content_after**; **Review event.held_message**, **Review event.event_type**, **Review event.actor**, **Review event.action_source**, **Review event.created_at**, **Review event.details**; **Review notification state** scheduling guarantees; and **Review action link.held_message**, **Review action link.token_digest**, **Review action link.audience**, **Review action link.selected_action**, **Review action link.allowed_actions**, **Review action link.created_at**, **Review action link.expires_at**, **Review action link.revoked_at**, **Review action link.last_used_at**. Keep content and attachment bytes out of lifecycle events and secrets/tokens out of readable fields.
- [ ] T002 Implement shared held-item authorization and review-aware attachment access helpers in `zerver/lib/message_review.py` and `zerver/lib/attachments.py`, covering sender, channel reviewer, current hand-off recipient, and the limited administrator access described in `contracts/review-api.md`.
- [ ] T003 Implement review-event recipient calculation and safe event emission primitives in `zerver/actions/message_review.py`, ensuring content-bearing events reach only currently authorized users and hand-off access is updated before events are sent.

**Checkpoint**: Shared records, access checks, and event privacy boundaries are available to all user stories.

## Phase 3: User Story 1 - Hold messages for review (Priority: P1) 🎯 MVP

**Goal**: Let administrators set a basic channel review policy; let senders privately submit, edit, and withdraw held messages; and let reviewers approve the latest version into normal message delivery.

**Independent Test**: Set a channel to hold new members, send as a below-threshold account, and verify sender edit/withdraw, reviewer approval, original send time, and no ordinary history/search/event/attachment access for other channel members before approval.

### Tests for User Story 1

- [ ] T004 [P] [US1] Add backend tests for policy evaluation, send permissions, sender pending limit, held-message privacy, edit/withdraw, and approval in `zerver/tests/test_message_review.py`.
- [ ] T005 [P] [US1] Add client tests for held send responses, sender timeline status, edits, withdrawal restoration, and review events in `web/tests/message_review.test.ts`.
- [ ] T006 [P] [US1] Add browser end-to-end coverage for channel policy setup, held send, sender status, and approval in `web/e2e-tests/message-review.test.ts`.

### Implementation for User Story 1

- [ ] T007 [US1] Implement review-policy evaluation in `zerver/lib/message_review.py`, preserving ordinary send-permission checks, administrator/moderator exemptions, bot-owner eligibility, skip-group bypass, and the existing new-member threshold.
- [ ] T008 [US1] Integrate held submissions with the normal send action in `zerver/actions/message_send.py`, reserving a normal message ID, enforcing the concurrent 20-pending-item limit, and keeping held content out of `Message`, `UserMessage`, ordinary fanout, notifications, and retrieval.
- [ ] T009 [US1] Implement held-item creation, sender edit and withdrawal, and atomic approval in `zerver/actions/message_review.py`; approval must materialize the latest revision through the normal message path at the original send time, while withdrawal returns the latest draft and removes its held payload.
- [ ] T010 [US1] Add sender read, edit, and withdraw handlers in `zerver/views/message_review.py`, with per-request authorization and current pending-state checks.
- [ ] T011 [US1] Add the basic channel review-policy API and administrator setting controls in `zerver/views/message_review.py`, `web/src/stream_settings_ui.ts`, `web/src/message_review.ts`, and `web/templates/message_review/`; support off, guests, new members, and everyone, and require an eligible review group when enabled.
- [ ] T012 [US1] Integrate held attachment retrieval with the review authorization helpers in `zerver/lib/attachments.py`, and prevent direct attachment URLs from exposing pending or rejected content to unauthorized users.
- [ ] T013 [US1] Render the sender's private waiting/in-review timeline row, edit/withdraw controls, compose restoration, and approved normal-message transition in `web/src/message_review.ts` and `web/templates/message_review/`.
- [ ] T014 [US1] Document held-send response fields, client capability behavior, review REST operations, and review event schemas in `zerver/openapi/zulip.yaml`, `api_docs/`, and the corresponding double-entry API changelog files under `api_docs/changelog/`.

**Checkpoint**: A sender can use the feature end to end on a configured channel, and approval is the only path that puts content into ordinary message delivery.

## Phase 4: User Story 2 - Review as a team (Priority: P1)

**Goal**: Give reviewers a unified, oldest-first queue with claims, hand-offs, decisions, bulk actions, and organization-admin claim release.

**Independent Test**: Create pending items in two channels, verify queue contents/order, claim and lapse a claim, hand an item to a reviewer outside the normal group, resolve items, bulk act on up to 50, and release a claim as an organization administrator.

### Tests for User Story 2

- [ ] T015 [P] [US2] Add backend tests for queue authorization/order, claim ownership and lapse, hand-off access, per-item resolution, bulk limits/results, and administrator claim release in `zerver/tests/test_message_review.py`.
- [ ] T016 [P] [US2] Add client tests for queue pagination, claims, hand-off, bulk selection/results, live counts, and navigation in `web/tests/message_review.test.ts`.
- [ ] T017 [P] [US2] Add responsive browser end-to-end coverage for the reviewer queue, claim/hand-off actions, resolution, and bulk actions in `web/e2e-tests/message-review.test.ts`.

### Implementation for User Story 2

- [ ] T018 [US2] Implement oldest-first cursor-paginated queue and item-level reviewer APIs in `zerver/views/message_review.py`, returning only the fields and attachments authorized by the review policy or a current hand-off.
- [ ] T019 [US2] Implement atomic claim, claim lapse, admin release, hand-off, approve/reject, and up-to-50-item bulk actions with per-item outcomes in `zerver/actions/message_review.py` and `zerver/worker/message_review.py`.
- [ ] T020 [US2] Add queue navigation registration and queue/item client behavior in `web/src/navigation_views.ts` and `web/src/message_review.ts`.
- [ ] T021 [US2] Build queue, item details, claim state, hand-off controls, bulk result feedback, and responsive layouts in `web/templates/message_review/` and `web/styles/message_review.css`.
- [ ] T022 [US2] Add focused queue/event contract documentation and schemas for reviewer operations in `zerver/openapi/zulip.yaml` and `api_docs/`.

**Checkpoint**: Reviewers can process work across channels, and handed-off recipients gain access only to their assigned items.

## Phase 5: User Story 3 - Act from email (Priority: P2)

**Goal**: Notify senders and reviewers according to their settings, and allow secure view/action flows through expiring email capabilities without sign-in.

**Independent Test**: Leave a sender offline for 15 minutes, exercise sender withdrawal and reviewer approval links, verify the POST confirmation, first-resolution-wins behavior, final-state display, revocation, and reviewer digest throttling.

### Tests for User Story 3

- [ ] T023 [P] [US3] Add backend tests for delayed sender notices, reviewer notification preferences and digest throttling, token audience/actions, GET read-only behavior, POST resolution races, and revocation in `zerver/tests/test_message_review.py`.
- [ ] T024 [P] [US3] Add browser end-to-end coverage for sender/reviewer email action pages, alternate actions, confirmation, and already-resolved outcomes in `web/e2e-tests/message-review.test.ts`.

### Implementation for User Story 3

- [ ] T025 [US3] Implement delayed sender notices, reviewer digest scheduling, queue badge updates, and content-free mobile push payloads in `zerver/worker/message_review.py` using existing notification preferences and push delivery.
- [ ] T026 [US3] Add sender and reviewer email templates listing the required message details and available actions in `templates/zerver/emails/message_review_sender.html` and `templates/zerver/emails/message_review_reviewers.html`.
- [ ] T027 [US3] Implement opaque token creation, digest storage, audience-scoped allowed actions, expiry/revocation, and atomic email-sourced resolution in `zerver/actions/message_review.py` and `zerver/views/message_review.py`.
- [ ] T028 [US3] Implement the email action landing page and POST confirmation flow in `zerver/views/message_review.py` and `templates/zerver/message_review_email_action.html`; GET must remain read-only and resolved/revoked links must show a safe final status.
- [ ] T029 [US3] Document email action URLs, confirmation behavior, reviewer notification events, and client/push payloads in `zerver/openapi/zulip.yaml` and `api_docs/`.

**Checkpoint**: Email links expose only the bound item's permitted actions, and later visits cannot alter a resolved item.

## Phase 6: User Story 4 - Trust repeat senders and use an organization classifier (Priority: P2)

**Goal**: Let reviewers trust senders during approval and let administrators configure, test, and apply an optional classifier with human fallback.

**Independent Test**: Approve and trust a sender and verify later bypass; exercise classifier approve/reject/review, timeout, retry, stale-revision response, and configuration test result/error.

### Tests for User Story 4

- [ ] T030 [P] [US4] Add backend tests for trusted-sender group creation/membership, system-role restrictions, classifier verdicts, schema validation, timeout/retry, stale revisions, and safe credential handling in `zerver/tests/test_message_review.py`.
- [ ] T031 [P] [US4] Add client tests for approve-and-trust availability and classifier configuration/test feedback in `web/tests/message_review.test.ts`.

### Implementation for User Story 4

- [ ] T032 [US4] Implement approve-and-trust in `zerver/actions/message_review.py`, adding the sender through the narrow internal group-membership action and creating the channel trusted-senders group when needed.
- [ ] T033 [US4] Implement asynchronous classifier dispatch, strict response validation, 10-second timeout, one 30-second connection/server retry, revision checks, and human-fallback event generation in `zerver/worker/message_review.py` and `zerver/lib/message_review.py`.
- [ ] T034 [US4] Add authorized classifier configuration and test handlers in `zerver/views/message_review.py`, using shared outbound HTTP validation and never returning or logging credentials or raw response payloads.
- [ ] T035 [US4] Add classifier selection, configuration test results, verdict display, and approve-and-trust affordances in `web/src/stream_settings_ui.ts`, `web/src/message_review.ts`, and `web/templates/message_review/`.
- [ ] T036 [US4] Document classifier request/response schemas, timeout/retry behavior, and trust action contracts in `zerver/openapi/zulip.yaml` and `api_docs/`.

**Checkpoint**: Trust bypass is channel-scoped, and classifier failures or stale results cannot bypass human review for the current revision.

## Phase 7: User Story 5 - Configure and oversee review (Priority: P2)

**Goal**: Complete organization-wide classifier defaults, policy/group administration, audit visibility, and the open-signup setup suggestion.

**Independent Test**: Configure each channel policy and eligible review/skip group, exercise inherited/overridden/disabled organization classifier settings, then verify setting, trust-membership, and resolution audit records and the open-signup suggestion.

### Tests for User Story 5

- [ ] T037 [P] [US5] Add backend tests for group/org authorization, same-organization validation, active review-group requirements, classifier inheritance/override/off, audit records, and open-signup suggestion conditions in `zerver/tests/test_message_review.py`.
- [ ] T038 [P] [US5] Add client tests for policy/group settings, classifier inheritance controls, audit display, and the main-channel suggestion in `web/tests/message_review.test.ts`.

### Implementation for User Story 5

- [ ] T039 [US5] Complete channel and organization settings mutations in `zerver/actions/message_review.py` and `zerver/views/message_review.py`, validating group ownership, active reviewer eligibility, and inherited/off/channel classifier modes.
- [ ] T040 [US5] Record setting changes, resolutions, and trust-group membership changes in `zerver/models/realm_audit_logs.py` and `zerver/actions/message_review.py`, preserving action actor/source without copying message content into audit fields.
- [ ] T041 [US5] Add organization default classifier administration and authorized review audit-history retrieval in `zerver/views/message_review.py`.
- [ ] T042 [US5] Complete channel and organization review settings UI in `web/src/stream_settings_ui.ts`, `web/src/settings_org.ts`, and `web/templates/message_review/`.
- [ ] T043 [US5] Add the open-signup main-channel review suggestion in `web/src/settings_org.ts` and `web/src/message_review.ts`, shown only to eligible administrators in new open-signup organizations.

**Checkpoint**: Administrators can govern review settings and inspect attributable audit summaries without exposing held content through audit records.

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete retention, user-facing documentation, compatibility checks, and security review across the delivered stories.

- [ ] T044 Implement 14-day unresolved-item expiry, 30-day rejected-content/attachment cleanup, action-link revocation, and safe administrative summaries in `zerver/worker/message_review.py` and `zerver/actions/message_review.py`.
- [ ] T045 [P] Write the Message Review help-center article covering channel policy, sender status, reviewer workflow, email actions, and retention in `starlight_help/src/content/docs/message-review.mdx`.
- [ ] T046 Run the focused feature validation from `specs/001-message-review/quickstart.md`, including `zerver/tests/test_message_review.py`, `web/tests/message_review.test.ts`, `web/e2e-tests/message-review.test.ts`, schema checks for `zerver/openapi/zulip.yaml`, and manual responsive/privacy checks for `web/styles/message_review.css` and `web/templates/message_review/`.
- [ ] T047 Complete a security-focused review of item/attachment authorization, event recipient selection, classifier egress/secrets, email capabilities, normal message retrieval, and retention in `zerver/lib/message_review.py`, `zerver/lib/attachments.py`, `zerver/actions/message_review.py`, and `zerver/views/message_review.py`.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Existing Zulip project structure and dependencies are reused; no setup tasks are required.
- **Foundational (Phase 2)**: No additional initialization dependency; complete T001-T003 before story work because every story relies on the shared models, access checks, and event boundaries.
- **User Stories (Phase 3+)**: Complete in priority order for incremental delivery. US2, US3, US4, and US5 build on the held-item lifecycle from US1; email, classifier, and administration capabilities also use the shared review models.
- **Polish (Phase 8)**: Complete after the desired user stories; expiry/cleanup and security review depend on the lifecycle and action paths being present.

### User Story Dependencies

- **US1 (P1)**: Starts after foundational work. It provides the held-item lifecycle and basic channel policy needed for later stories.
- **US2 (P1)**: Starts after foundational work and US1's held-item creation; it can be developed independently against seeded pending items after that boundary.
- **US3 (P2)**: Depends on US1 resolution/withdrawal and US2 reviewer actions so email capabilities can invoke the same atomic transitions.
- **US4 (P2)**: Depends on US1 policy/lifecycle and US2 approval actions; classifier and trust paths can be tested independently with seeded items.
- **US5 (P2)**: Builds on the channel policy and classifier configuration surfaces from US1/US4 to add organization governance and audit visibility.

### Within Each User Story

- Write the story's backend/client/e2e tests before its implementation tasks.
- Keep changes to shared test files ordered by story phase; separate test files can be prepared in parallel.
- Implement persistence and action logic before adding views and client integration.
- Complete each phase's independent test criteria before starting the next incremental delivery checkpoint.

### Parallel Opportunities

- T004, T005, and T006 use separate test files and can be prepared in parallel; T007-T014 follow their implementation dependencies.
- T015, T016, and T017 can be prepared in parallel; queue APIs/actions, client behavior, and responsive presentation follow in order.
- T023 and T024 can be prepared in parallel; notification/email action server work precedes the final client page validation.
- T030 and T031 can be prepared in parallel; trust/classifier server work and client settings work can proceed across separate files after US2 actions exist.
- T037 and T038 can be prepared in parallel; administration mutations, audit retrieval, and UI integration follow.
- T045 can be written alongside retention implementation once the user-visible behavior is stable; T046 and T047 require the feature implementation to be complete.

## Parallel Examples

### User Story 1

```text
Task: T004 backend tests in zerver/tests/test_message_review.py
Task: T005 client tests in web/tests/message_review.test.ts
Task: T006 browser tests in web/e2e-tests/message-review.test.ts
```

### User Story 2

```text
Task: T015 backend tests in zerver/tests/test_message_review.py
Task: T016 client tests in web/tests/message_review.test.ts
Task: T017 browser tests in web/e2e-tests/message-review.test.ts
```

### User Story 3

```text
Task: T023 backend tests in zerver/tests/test_message_review.py
Task: T024 browser tests in web/e2e-tests/message-review.test.ts
```

### User Story 4

```text
Task: T030 backend tests in zerver/tests/test_message_review.py
Task: T031 client tests in web/tests/message_review.test.ts
```

### User Story 5

```text
Task: T037 backend tests in zerver/tests/test_message_review.py
Task: T038 client tests in web/tests/message_review.test.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T003 for shared schema, authorization, and event boundaries.
2. Complete User Story 1 for basic policy configuration, private sender lifecycle, and reviewer approval.
3. Validate its independent test criteria, especially that held content never enters ordinary retrieval or fanout before approval.
4. Deliver the core message-review workflow as the MVP; add team queue, email, classifier, and organization oversight incrementally.

### Incremental Delivery

1. Add US2 for team queue and review operations, validating each action against item-level authorization.
2. Add US3 for notification and email action flows, verifying GET remains read-only and first resolution wins.
3. Add US4 for trusted senders and classifier decisions, validating timeout and stale-revision fallback.
4. Add US5 for organization governance and audit visibility.
5. Complete retention, documentation, schema, responsive, and security checks in Phase 8.

### Parallel Team Strategy

1. Complete shared models, access checks, and event primitives together.
2. After US1's held-item API/action boundary is stable, prepare separate story test files and develop the queue, email, classifier, and administration layers against it.
3. Keep edits to shared feature files ordered by phase; parallelize work only across distinct test or implementation files without pending dependencies.

## Notes

- `[P]` marks work in distinct files that has no dependency on incomplete tasks.
- Story labels trace implementation tasks to the corresponding prioritized user story.
- `data-model.md` is canonical for field constraints; T001 cites each constrained field by entity and field name.
- Native mobile UI/client implementation is outside this checkout; server push uses the existing infrastructure and the API/event contracts document the client integration.
- The `quickstart.md` scenarios include privacy, concurrency, notification, retention, and responsive checks that must pass before completion.
