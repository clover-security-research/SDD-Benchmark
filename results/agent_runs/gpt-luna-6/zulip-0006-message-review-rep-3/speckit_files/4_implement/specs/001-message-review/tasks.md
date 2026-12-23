---
description: "Task list for Message Review feature implementation"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Include backend, event, client, and browser test tasks because the feature specification defines independent test criteria and the quickstart lists required implementation validation.

**Organization**: Tasks are grouped by user story. The feature uses Zulip's Django server and TypeScript/JavaScript web client.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses different files and has no dependency on their incomplete work.
- **[Story]**: User story served by the task (US1 through US6).
- Every task names the implementation or test file it changes.

## Path Conventions

- Server: `zerver/`, `zproject/`, `templates/`
- Web client: `web/src/`, `web/templates/`, `web/styles/`, `web/tests/`, `web/e2e-tests/`
- API documentation: `zerver/openapi/`, `api_docs/`

## Phase 1: Setup (Shared Data Model and Schema)

**Purpose**: Add the shared persistence layer needed by all review workflows. No application behavior changes until the additive schema is in place.

- [X] T001 Define `StreamMessageReviewPolicy` and `MessageReviewClassifier` in `zerver/models/message_review.py`. Follow [data-model.md](data-model.md): `StreamMessageReviewPolicy.stream` is one-to-one; `.policy` and `.classifier_mode` use the documented values; `.review_group` defaults to channel administrators and must be non-empty when enabled; `.skip_review_group` is nullable; `.classifier` is required only for channel override; `.created_by`, `.modified_by`, and timestamps preserve audit context. For `MessageReviewClassifier`, enforce organization ownership through `.realm`, keep `.name` admin-facing, validate `.endpoint_url`, never serialize/log `.authorization_token`, allow at most one `.is_default` per organization, and retain timestamps/actor as specified.
- [X] T002 Define `HeldMessage`, `HeldMessageAttachment`, `MessageReviewEvent`, and `MessageReviewEmailAction` in `zerver/models/message_review.py`. Follow [data-model.md](data-model.md): `HeldMessage.realm`, `.stream`, and `.sender` share one organization/channel context; `.original_date_sent` preserves initial send time; `.content`, `.rendered_content`, `.topic`, and `.attachments` represent the latest version with ordered, review-authorized attachments; `.version` increments on edits; `.status` uses the specified lifecycle; `.claimant` is nullable and `.claimed_at`/`.claim_expires_at` implement the 30-minute claim lapse; `.decision_actor`, `.decision_at`, and `.decision_reason` record resolution; `.delivered_message` is nullable and unique; `.classifier_version`, `.classifier_verdict`, `.classifier_reason`, and `.classifier_error` cannot apply a stale verdict; `.waiting_email_sent_at`, `.last_reviewer_digest_at`, `.expires_at`, `.resolved_at`, and `.purge_after` support idempotent notifications and retention. Model `HeldMessageAttachment.held_message`, `.uploaded_file`, and `.position` per the data-model.md relationship, upload-access, and ordering requirements. Keep `MessageReviewEvent.held_message` and `.timestamp` indexable, `.event_type` append-only, `.actor` nullable with email actions attributed to the review team, `.extra_data` bounded and free of credentials/tokens, and `.content_snapshot` optional and subject to payload retention. For `MessageReviewEmailAction`, bind `.held_message`, store a unique `.token_digest` (never the raw token), `.intended_recipient`, fixed `.allowed_actions`, and `.created_at`/`.expires_at`/`.used_at`; every use must recheck live item state and scope.
- [X] T003 Add the additive, backwards-compatible schema migration in `zerver/migrations/0819_message_review_initial.py` for the models, uniqueness constraints, and queue/sender/worker indexes specified in [data-model.md](data-model.md). Existing and new channels must remain review-off when no policy row exists.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared authorization, serialization, and transactional state-change helpers before story-specific endpoints use them.

- [X] T004 [P] Implement shared item authorization, upload authorization, and safe review-item serialization helpers in `zerver/lib/message_review.py`, covering sender, current channel reviewer, current handoff recipient, and organization administrator access.
- [X] T005 [P] Implement the shared row-locked transition and append-only event helpers in `zerver/actions/message_review.py`; ensure state updates and `MessageReviewEvent` writes commit atomically and terminal outcomes cannot be applied twice.
- [X] T006 [P] Add review-event payload validation and recipient-scope support in `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`, keeping pending content limited to the sender, authorized reviewers, and the current handoff recipient.

**Checkpoint**: Models, migration, authorization, state transition, and scoped event primitives are ready for story implementation.

## Phase 3: User Story 1 - Hold channel messages for review (Priority: P1)

**Goal**: Apply review policy after ordinary send authorization, persist held channel messages outside ordinary message storage, and protect their content until approval.

**Independent Test**: Enable guest review, send as a guest and a trusted member, confirm only the guest's message is held, verify other channel members cannot fetch/search/receive its content, and confirm a held message becomes an ordinary channel message only after reviewer approval. Direct messages and edits to delivered messages continue through existing behavior.

### Tests for User Story 1

- [X] T007 [P] [US1] Add backend coverage for policy-off sends, guest/new-member/skip-group eligibility, existing send-permission enforcement, sender pending limits, privacy across ordinary retrieval/search/unread paths, and safe mention notices in `zerver/tests/test_message_review.py`.

### Implementation for User Story 1

- [X] T008 [US1] Implement policy evaluation and held-item creation in `zerver/actions/message_review.py`, including admin/moderator bypass, bot-owner eligibility, direct-message exclusion, and the atomic 20-pending-item sender limit.
- [X] T009 [US1] Branch the validated channel-send flow into review storage in `zerver/actions/message_send.py` and return the held-item identifier, version, original timestamp, and waiting/in-review status from `zerver/views/message_send.py` without creating an ordinary `Message` or emitting a normal message event.
- [X] T010 [US1] Add the initial channel review-policy read/write endpoint in `zerver/views/message_review.py` and register it in `zproject/urls.py`; default missing policy to off and require channel or organization administrator authorization.
- [X] T011 [US1] Add sender-scoped pending-item listing/detail endpoints and authorized attachment access in `zerver/views/message_review.py`, using `zerver/lib/message_review.py` for every content read.
- [X] T012 [US1] Evaluate mentions, group mentions, and alert words at send time and issue only content-free notices to users who cannot review the item in `zerver/actions/message_review.py` and `zerver/lib/message_review.py`.
- [X] T013 [US1] Add review-specific sender waiting/in-review state to `web/src/message_review.ts` and render a pending item at its original send time in `web/src/message_review_ui.ts` and `web/src/server_events_dispatch.js`.
- [X] T014 [P] [US1] Add backend coverage for event privacy, held attachment access, normal-message non-delivery before approval, and successful promotion after approval in `zerver/tests/test_message_review_events.py`.
- [X] T015 [US1] Document the held-send response and initial policy operation in `zerver/openapi/zulip.yaml`, `api_docs/message-review.md`, and `api_docs/changelog.md`.

**Checkpoint**: A held send stays outside ordinary message retrieval and can be inspected only by its sender and authorized reviewers; review-off sends remain unchanged.

## Phase 4: User Story 2 - Review, approve, or reject a message (Priority: P1)

**Goal**: Provide a unified oldest-first reviewer queue, claims and handoffs, single and bulk decisions, and normal delivery on approval.

**Independent Test**: Reviewers see pending items from all reviewed channels and assigned handoffs; claim and approve one item and verify latest content, topic, attachments, original sender, and send time are delivered normally. Reject another with and without a reason and verify no channel delivery and sender-only decision notice. Bulk results report each item independently.

### Tests for User Story 2

- [X] T016 [P] [US2] Add backend tests for queue ordering and scope, claim/release/handoff permissions, claim lapse, direct unclaimed resolution, concurrent resolution, approval promotion, rejection retention, and per-item bulk outcomes in `zerver/tests/test_message_review.py`.
- [X] T017 [P] [US2] Add scoped queue-count, handoff, claim, and resolution event schema/application tests in `zerver/tests/test_message_review_events.py`.

### Implementation for User Story 2

- [X] T018 [US2] Implement the authorized oldest-first multi-channel queue and reviewer item detail endpoints in `zerver/views/message_review.py`, including channel context, latest content, attachments, classifier state, claim state, and history summary.
- [X] T019 [US2] Implement claim, release, handoff, and reviewer claim-release operations in `zerver/actions/message_review.py` and `zerver/views/message_review.py`; use a 30-minute inactivity expiry and grant handoff recipients access only to the assigned item.
- [X] T020 [US2] Implement approve and reject transitions in `zerver/actions/message_review.py`; approval must promote the latest version, ordered attachments, original sender, and original timestamp through normal delivery, while rejection records an optional sender-visible reason and never delivers the item.
- [X] T021 [US2] Implement bulk approve/reject for at most 50 distinct items with independent authorization and per-item outcomes in `zerver/views/message_review.py` and `zerver/actions/message_review.py`.
- [X] T022 [US2] Add scheduled claim-lapse, 14-day expiry-as-rejection, and 30-day rejected/expired payload cleanup jobs in `zerver/worker/message_review.py`, including attachment-reference cleanup and sender status updates.
- [X] T023 [US2] Build the unified reviewer queue, item history, claim/handoff controls, approve/reject dialogs, and per-item bulk results in `web/src/message_review_ui.ts`, `web/src/message_review.ts`, `web/src/hashchange.ts`, and `web/templates/message_review/queue.hbs`.
- [X] T024 [US2] Dispatch authorized queue, claim, handoff, and resolution updates through `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`; add corresponding event recipient assertions in `zerver/tests/test_message_review_events.py`.
- [X] T025 [US2] Add browser workflow coverage for multi-channel queue display, claiming, approval, rejection, handoff, and bulk outcomes in `web/e2e-tests/message-review.test.ts`.
- [X] T026 [US2] Document queue, claim, handoff, resolution, and bulk endpoints/events in `zerver/openapi/zulip.yaml`, `api_docs/message-review.md`, `api_docs/real-time-events.md`, and `api_docs/changelog.md`.

**Checkpoint**: Reviewers can complete and audit individual or bulk decisions, and approval enters the established delivery pipeline exactly once.

## Phase 5: User Story 3 - Edit or withdraw a waiting message (Priority: P2)

**Goal**: Let senders change or withdraw a pending item while preserving version history and preventing edits after resolution.

**Independent Test**: Edit the held text, topic, and attachments and confirm reviewers see the latest version plus prior history. Withdraw a separate item and confirm it disappears from both waiting views and is never delivered; resolved items reject sender changes.

### Tests for User Story 3

- [X] T027 [P] [US3] Add backend tests for pending-only edits, version increments, attachment replacement/order, edit history, withdrawal cleanup, and rejection of changes after resolution in `zerver/tests/test_message_review.py`.

### Implementation for User Story 3

- [X] T028 [US3] Implement sender-only pending edits in `zerver/actions/message_review.py` and `zerver/views/message_review.py`, recording content snapshots, incrementing `HeldMessage.version`, replacing ordered attachment references safely, and scheduling a classifier rerun when configured.
- [X] T029 [US3] Implement sender withdrawal in `zerver/actions/message_review.py` and `zerver/views/message_review.py`; remove the item from pending lists, invalidate its actions, promptly scrub content and attachment references, and retain a non-content history tombstone.
- [X] T030 [US3] Update sender feed state and reviewer item history after edits or withdrawal in `web/src/message_review.ts`, `web/src/message_review_ui.ts`, and `web/src/server_events_dispatch.js`.
- [X] T031 [P] [US3] Add browser coverage for sender edit, attachment updates, withdrawal, and resolved-item feedback in `web/e2e-tests/message-review.test.ts`.
- [X] T032 [US3] Document edit and withdrawal request/response behavior in `zerver/openapi/zulip.yaml`, `api_docs/message-review.md`, and `api_docs/changelog.md`.

**Checkpoint**: Pending edits produce a current version and durable history; withdrawn content is never delivered and is promptly removed.

## Phase 6: User Story 4 - Trust a sender and configure channel review (Priority: P2)

**Goal**: Expose all channel policy/group/classifier choices, maintain audit history, and allow reviewers to trust senders during approval.

**Independent Test**: Configure each policy and reviewer/skip group, reject an enabled policy with no eligible reviewers, use “Approve & trust” to add a sender to an individual-capable skip group, and confirm a role-based skip group does not offer that action. Confirm policy/trust changes create the required audit records.

### Tests for User Story 4

- [X] T033 [P] [US4] Add backend tests for policy values/defaults, reviewer-group validation, audit records, default trusted-group creation, individual membership, role-based group restrictions, and admin/moderator bypass in `zerver/tests/test_message_review.py`.

### Implementation for User Story 4

- [X] T034 [US4] Extend channel policy validation and audit logging in `zerver/actions/message_review.py` and `zerver/views/message_review.py` for all policy modes, review/skip groups, classifier inherit/override/disabled selection, and the non-empty reviewer requirement.
- [X] T035 [US4] Implement “Approve & trust” in `zerver/actions/message_review.py` so approval and adding the sender to the selected skip group are atomic; create the channel-owned trusted-senders group when absent and hide the action for groups that cannot accept individual users.
- [X] T036 [P] [US4] Build channel review settings and the reviewer trust action in `web/src/message_review_ui.ts` and `web/templates/message_review/settings.hbs`, showing available choices and validation errors from the server.
- [X] T037 [P] [US4] Add browser coverage for policy configuration, reviewer/skip-group selection, and “Approve & trust” availability in `web/e2e-tests/message-review.test.ts`.
- [X] T038 [US4] Document channel policy and trust operations in `zerver/openapi/zulip.yaml`, `api_docs/message-review.md`, and `api_docs/changelog.md`.

**Checkpoint**: Administrators can configure policy safely, and reviewers can trust a sender without separate group-management privileges.

## Phase 7: User Story 5 - Act on waiting items from email (Priority: P2)

**Goal**: Send delayed sender notices and throttled reviewer digests, with narrowly scoped unauthenticated email actions that honor live item state.

**Independent Test**: Verify one sender email after 15 minutes offline and reviewer digests no more often than every 10 minutes. Use a reviewer link without signing in to resolve an item; a second link and later visits must report the stored outcome without applying another action. Sender links can only view or withdraw their item.

### Tests for User Story 5

- [X] T039 [P] [US5] Add backend tests for email delivery timing/throttling, action-token expiry/scope, scanner-safe GET behavior, explicit POST action, concurrent actions, repeat visits, and email-action attribution in `zerver/tests/test_message_review.py`.

### Implementation for User Story 5

- [X] T040 [US5] Implement high-entropy email capability creation and verification in `zerver/actions/message_review.py` and `zerver/views/message_review.py`; persist only token digests, enforce recipient/item/action scope and expiry on every use, make GET display-only, and redact tokens from logs/referrers.
- [X] T041 [US5] Add the unauthenticated email-action route in `zproject/urls.py` and its minimal result/action page in `templates/zerver/message_review/email_action.html`; serialize action POSTs through the shared locked transition helper and show the winning outcome on later visits.
- [ ] T042 [US5] Implement the offline sender waiting notice after 15 minutes and reviewer digest/mobile-notification scheduling with per-item idempotency and a 10-minute digest throttle in `zerver/worker/message_review.py` and `zerver/actions/message_review.py`.
- [X] T043 [P] [US5] Add sender-waiting and reviewer-digest email templates in `templates/zerver/emails/message_review_waiting.html` and `templates/zerver/emails/message_review_digest.html`, including only the actions allowed for each recipient and snapshotting the message version included in each digest.
- [X] T044 [US5] Connect reviewer queue counts and notification preference behavior to scoped events and the web client in `zerver/lib/event_types.py`, `zerver/lib/event_schema.py`, `web/src/message_review.ts`, and `web/src/server_events_dispatch.js`.
- [X] T045 [US5] Add browser coverage for sender waiting notices, reviewer email actions, and repeat-link outcomes in `web/e2e-tests/message-review.test.ts`.
- [X] T046 [US5] Document email action endpoints and capability behavior in `zerver/openapi/zulip.yaml`, `api_docs/message-review.md`, and `api_docs/changelog.md`.

**Checkpoint**: Emails provide convenient, one-use actions while preserving item authorization, event attribution, and first-resolution-wins behavior.

## Phase 8: User Story 6 - Use an organization’s classifier (Priority: P3)

**Goal**: Configure inherited or channel-specific classifiers, process versions asynchronously, and keep errors or uncertain verdicts in the human queue.

**Independent Test**: Configure an organization default and a channel override/disable. Verify approve/reject verdicts resolve the current version, review verdicts stay queued with a reason, stale results do not override edits, and timeout/connection/server/malformed-response cases remain available to reviewers with an error. Verify the classifier test reports understood status, HTTP status, elapsed time, and a bounded preview.

### Tests for User Story 6

- [X] T047 [P] [US6] Add backend tests for classifier URL safety, credential secrecy, request payload, verdict validation, current-version checks, retries/timeouts, error visibility, and classifier test response bounds in `zerver/tests/test_message_review.py`.

### Implementation for User Story 6

- [X] T048 [US6] Implement organization default classifier configuration and channel override/disable resolution in `zerver/actions/message_review.py` and `zerver/views/message_review.py`; validate HTTPS and reject unsafe schemes, embedded credentials, private/local destinations, and disallowed redirects while never returning credentials.
- [X] T049 [US6] Implement asynchronous classifier submission in `zerver/worker/message_review.py` using the existing outgoing HTTP wrapper; send current content/topic/version and attachment metadata only, enforce the 10-second timeout and one retry after 30 seconds for connection/server errors, validate bounded verdict/reason data, and discard stale-version resolutions.
- [X] T050 [US6] Implement the administrator classifier test endpoint in `zerver/views/message_review.py` and `zerver/lib/message_review.py`, returning understood status, HTTP status, elapsed time, and a sanitized response preview capped at 1000 characters without exposing credentials.
- [X] T051 [P] [US6] Add organization classifier and channel override controls in `web/src/message_review_ui.ts` and `web/templates/message_review/settings.hbs`, including test-result status and bounded preview.
- [X] T052 [US6] Add event assertions for classifier verdict, failure, and stale-result handling in `zerver/tests/test_message_review_events.py`.
- [X] T053 [US6] Document classifier configuration, test, request, response, timeout, and retry behavior in `zerver/openapi/zulip.yaml`, `api_docs/message-review.md`, and `api_docs/changelog.md`.

**Checkpoint**: Classifier automation is asynchronous, bounded, version-aware, and fails open to human review with a useful explanation.

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete user-facing documentation and verify the integrated feature against its design and UI requirements.

- [X] T054 [P] [P] Write a Message Review help article in `starlight_help/src/content/docs/message-review.mdx` covering channel settings, sender states, reviewer decisions, and email actions using the help-center writing conventions.
- [X] T055 Run the backend and event test commands from `specs/001-message-review/quickstart.md` and resolve failures in `zerver/tests/test_message_review.py` and `zerver/tests/test_message_review_events.py`.
- [X] T056 Run `./tools/test-js-with-node` and resolve message-review client test failures in `web/tests/message_review.test.cjs`.
- [X] T057 Verify the sender and reviewer flows in `web/e2e-tests/message-review.test.ts` at narrow and wide viewport sizes and in light and dark themes; record/fix any UI issues in the affected `web/src/`, `web/templates/message_review/`, and `web/styles/message_review.css` files.
- [X] T058 Validate the completed implementation against `specs/001-message-review/quickstart.md`, including schema migration checks, event scoping, retention/expiry, concurrent browser/email resolution, and classifier failure paths.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Creates the shared additive schema. T001 precedes T002; T002 precedes T003.
- **Foundational (Phase 2)**: Depends on Phase 1 and blocks all story work. T004 and T005 can be developed in parallel after the model API is established; T006 depends on the event helper/model types.
- **User Stories (Phase 3+)**: Start after Phase 2. Stories follow priority order for delivery; later stories extend the core held-item lifecycle.
- **Polish (Phase 9)**: Depends on the desired stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2. Provides held items, privacy boundaries, send integration, and base policy configuration.
- **US2 (P1)**: Depends on US1 held-item storage and authorization; adds reviewer decisions and promotion.
- **US3 (P2)**: Depends on US1 storage and US2 item history/events; edits also schedule a new classifier evaluation when US6 is enabled.
- **US4 (P2)**: Depends on US1 policy endpoint and US2 approval action; adds full group configuration and trust behavior.
- **US5 (P2)**: Depends on US1 item storage, US2 resolution actions, and US3 withdrawal behavior.
- **US6 (P3)**: Depends on US1 held-item creation, US2 shared resolution, and US4 classifier-mode settings; US3 edits trigger classifier reevaluation.

### Within Each User Story

- Story tests are written before the implementation tasks in that story.
- Model/schema work is complete before story logic; shared authorization and locked transitions are reused across all state changes.
- Backend actions and endpoints precede their client integration; endpoint/event documentation is updated with the related interface work.
- Complete each story's independent test before proceeding to the next priority where dependencies allow.

### Parallel Opportunities

- Within US1, T007 can be prepared in parallel with the separate event test work in T014 after the foundational event contract is agreed; API documentation T015 can proceed alongside client work T013.
- Within US2, T016 and T017 are separate backend test files and can be authored in parallel; queue UI T023 can proceed after the endpoint payload is agreed while expiry work T022 uses worker files.
- Within US3, T027 and the browser workflow additions in T031 can be developed in parallel; implementation actions T028 and T029 touch distinct action branches but share the state helper.
- Within US4, T033 backend tests and T036 settings UI can proceed in parallel after the policy/API shape is agreed.
- Within US5, T039 backend tests and email template work T043 can proceed in parallel once the action contract is fixed; notification worker T042 is separate from web queue count integration T044.
- Within US6, T047 tests and T051 settings UI can proceed in parallel after the classifier configuration schema is established; worker logic T049 is independent of the test endpoint T050 after shared URL validation exists.
- Different user stories can be split across contributors only after their listed dependencies are complete.

## Parallel Example: User Story 1

```text
Task: T007 Add send-policy and privacy backend tests in zerver/tests/test_message_review.py
Task: T015 Document held-send and policy operations in zerver/openapi/zulip.yaml and api_docs/message-review.md
```

## Parallel Example: User Story 2

```text
Task: T016 Add reviewer queue and resolution backend tests in zerver/tests/test_message_review.py
Task: T017 Add scoped review-event tests in zerver/tests/test_message_review_events.py
```

## Parallel Example: User Story 3

```text
Task: T027 Add sender edit/withdraw backend tests in zerver/tests/test_message_review.py
Task: T031 Add sender edit/withdraw browser coverage in web/e2e-tests/message-review.test.ts
```

## Parallel Example: User Story 4

```text
Task: T033 Add policy/group/trust backend tests in zerver/tests/test_message_review.py
Task: T036 Build the policy settings UI in web/src/message_review_ui.ts and web/templates/message_review/settings.hbs
```

## Parallel Example: User Story 5

```text
Task: T039 Add email capability and timing backend tests in zerver/tests/test_message_review.py
Task: T043 Add sender waiting and reviewer digest templates in templates/zerver/emails/
```

## Parallel Example: User Story 6

```text
Task: T047 Add classifier behavior and safety backend tests in zerver/tests/test_message_review.py
Task: T051 Build organization and channel classifier controls in web/src/message_review_ui.ts and web/templates/message_review/settings.hbs
```

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup and Phase 2: Foundational.
2. Complete US1 to hold messages privately after existing send authorization.
3. Complete US2 to let reviewers decide and deliver approved messages through normal Zulip behavior.
4. Validate the P1 flows independently, including privacy and race behavior, before expanding the rollout.

### Incremental Delivery

1. Add US3 sender edit and withdrawal.
2. Add US4 full policy configuration and trust behavior.
3. Add US5 email actions and notifications.
4. Add US6 optional asynchronous classifier integration.
5. Complete Phase 9 cross-cutting documentation and verification.

### Parallel Team Strategy

Complete the schema and foundational access/state helpers first. Then assign separate contributors to US1/US2 in priority order, followed by US3/US4/US5 as their dependencies permit. US6 can proceed after channel classifier settings and shared resolution behavior are available.

## Notes

- Each implementation task names its target file(s); apply Zulip's existing patterns when choosing internal class/function names.
- `[P]` marks tasks that touch separate files and do not depend on unfinished work.
- Data-model constraints are cited in T001 and T002 at the exact entity/field level; those definitions remain canonical.
- The numbered migration name reflects the next migration in the current checkout and must be re-numbered if the migration graph changes before implementation.
- The checked-in constitution is an unratified template; follow repository contribution rules and the design constraints in `plan.md` and `research.md`.
