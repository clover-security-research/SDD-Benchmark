---

description: "Task list for implementing Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec requires automated tests (SC-003 leak-proof suite, every story's "Independent Test"), the plan makes the leak-proof suite a merge gate (G6), and AGENTS.md requires that every server change ship with tests in the same commit. Test tasks in each story are written first and must fail before the matching implementation tasks are done; they are committed together with that implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Zulip monolith (plan.md "Project Structure"): server code in `zerver/` (`models/` → `lib/` → `actions/` → `views/`, plus `worker/` and `management/commands/`), routes and settings in `zproject/`, web app in `web/src/`, `web/templates/`, `web/styles/`, `web/tests/`, server-rendered pages and emails in `templates/zerver/`, help center in `starlight_help/src/content/docs/`, API docs in `zerver/openapi/zulip.yaml` and `api_docs/`.

## Decisions made while generating these tasks

Nobody was available to answer questions; these choices were made from the design documents and are recorded here:

- **Story order**: US7 (configure review, P1 "delivered with Story 1") is placed before US1 because turning review on through the API is how US1 is tested and used. US1, US2 and US7 together form the MVP.
- **One-click link infrastructure is built in US2**, not US5, because US2 AS6 (the sender's "waiting for review" email with View/Withdraw buttons) needs it. US2 builds the link model helpers, the landing page and the sender role; US5 adds the reviewer role, digests and push.
- **`release_unauthorized_review_claims` is built in US3** together with claims and hand-off. Before US3, server-side authorization (Phase 2 predicates) is already checked on every access, so a reviewer removed from a review group loses access immediately; US3 adds claim release and `review_queue` remove events.
- **Approve & trust group logic is entirely in US4**; US1's resolve action only supports `approve` and `reject`, and rejects `approve_and_trust` until US4.
- **Analytics (FR-045) and the new-organization suggestion (FR-044)** are not part of any user story; they are in the final phase, matching plan.md delivery slice 8.
- **All schema changes are in one Phase 2 migration** (plan.md: `zerver/migrations/NNNN_message_review.py`). Fields are only exposed in the API by the story that uses them.
- **Local echo**: following commit "echo: Skip local echo for disallowed group mentions", the web app skips local echo when sending to a channel whose `review_policy` is not `off`, so a held message never appears as a locally echoed message to the sender.
- **Sender edit UI**: R12 places held messages in a feed indicator modeled on `scheduled_messages_feed_ui.ts`; editing therefore follows the scheduled-message edit flow (open compose with the content, save sends `PATCH /held_messages/{id}`), which is the "normal edit UI" available for an item that is not in the message list.
- **Analytics helper location**: `get_message_review_stats` goes in a new `analytics/lib/message_review_stats.py` (R17 names the helper but not the file).
- **Constitution**: `.specify/memory/constitution.md` is the unfilled template (R19); the gates are the repository rules listed in plan.md "Constitution Check".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Clear the "pause and discuss" gates and add server settings used by every story

- [ ] T001 Record the outcome of maintainer discussion for plan.md's tracked items (G3 security design, G4 migration plan, G10 cross-subsystem scope, R11 push payload type, R12 delivered `date_sent`, R14 held `POST /messages` response without `id`) under a new "Maintainer decisions" section in specs/001-message-review/research.md; if no answer is available, record that the planner decision stands and proceed
- [ ] T002 Add `MESSAGE_REVIEW_REALM_ALLOWLIST: set[str] | None = None` and `MESSAGE_REVIEW_MAX_PENDING_PER_USER = 20` to zproject/default_settings.py (research R16, FR-015, FR-043), and keep both at their defaults in development
- [ ] T003 [P] Create the feature's API changelog entry with `tools/create-api-changelog`, producing api_docs/unmerged.d/ZF-XXXXXX.md; every later task that changes the API appends its line to this file (FR-046, `.claude/rules/api-changelog.md`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Send-path refactor, schema, permission predicates and serializers that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prep refactor (no behavior change; plan.md delivery slice 1)

- [ ] T004 Add `held_for_review: bool = False` to `SendMessageRequest` and an assertion in `do_send_messages` that no request has `held_for_review=True`, in zerver/actions/message_send.py (research R2)
- [ ] T005 Create zerver/actions/message_review.py with `send_or_hold_message()` returning a `SentMessageResult` (for now it always calls `do_send_messages`), and route the user-content entry points through it without changing behavior: `check_send_message` and `check_send_stream_message`/`check_send_stream_message_by_id` in zerver/actions/message_send.py, `send_zulip` in zerver/lib/email_mirror.py, `send_scheduled_message` in zerver/actions/scheduled_messages.py, bot replies in zerver/lib/outgoing_webhook.py, and zerver/lib/webhooks/common.py (research R2); existing tests must pass unchanged

### Schema (single migration; G4)

- [ ] T006 [P] Add `ReviewPolicyEnum`, `ReviewClassifierModeEnum` and the fields data-model.md `Stream.review_policy`, `Stream.can_review_messages_group`, `Stream.can_skip_review_group`, `Stream.review_trusted_senders_group`, `Stream.review_classifier_mode`, `Stream.review_classifier_url` and `Stream.review_classifier_token` to zerver/models/streams.py, using `db_default`; do not yet register the group settings in `stream_permission_group_settings` (done in T023)
- [ ] T007 [P] Add data-model.md `Realm.message_review_classifier_url` and `Realm.message_review_classifier_token` to zerver/models/realms.py (not yet in `Realm.property_types`; done in T028)
- [ ] T008 [P] Add data-model.md `UserProfile.enable_message_review_email_notifications` and `UserProfile.enable_message_review_push_notifications` to `UserBaseSettings` in zerver/models/users.py with `db_default`; do not yet add them to `notification_setting_types` (done in T105)
- [ ] T009 Create zerver/models/message_review.py (layout of zerver/models/scheduled_jobs.py) with the `HeldMessageState`, `HeldMessageResolutionChannel` and classifier verdict enums and the `HeldMessage` model with data-model.md `HeldMessage.id`, `HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.sender`, `HeldMessage.sending_client`, `HeldMessage.subject` (with `topic_name()`/`set_topic_name()`), `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.has_attachment`, `HeldMessage.date_sent`, `HeldMessage.version`, `HeldMessage.state`, `HeldMessage.claimed_by`, `HeldMessage.claim_expires_at`, `HeldMessage.claimed_via_hand_off`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_version`, `HeldMessage.classifier_retry_at`, `HeldMessage.sender_email_sent`, `HeldMessage.resolved_by`, `HeldMessage.resolution_via`, `HeldMessage.resolved_at`, `HeldMessage.resolution_reason` and `HeldMessage.delivered_message`, plus the five partial indexes listed under data-model.md "HeldMessage → Indexes"
- [ ] T010 Add `HeldMessageHistoryEntry` to zerver/models/message_review.py with data-model.md `HeldMessageHistoryEntry.held_message`, `HeldMessageHistoryEntry.event_type`, `HeldMessageHistoryEntry.acting_user`, `HeldMessageHistoryEntry.timestamp`, `HeldMessageHistoryEntry.version`, `HeldMessageHistoryEntry.via` and `HeldMessageHistoryEntry.extra_data`, and the `(held_message, id)` index
- [ ] T011 Add `HeldMessageActionLink` to zerver/models/message_review.py with data-model.md `HeldMessageActionLink.held_message`, `HeldMessageActionLink.recipient`, `HeldMessageActionLink.role`, `HeldMessageActionLink.token_hash`, `HeldMessageActionLink.email_version`, `HeldMessageActionLink.created_at` and `HeldMessageActionLink.expires_at`
- [ ] T012 Add `MessageReviewDigestState` to zerver/models/message_review.py with data-model.md `MessageReviewDigestState.user_profile` and `MessageReviewDigestState.last_digest_sent_at`, and re-export all four new models and their enums from zerver/models/__init__.py
- [ ] T013 [P] Add data-model.md `Attachment.held_messages` to zerver/models/messages.py and make `Attachment.is_claimed()` consider it (research R10)
- [ ] T014 [P] Add `HELD_MESSAGE_APPROVED`, `HELD_MESSAGE_REJECTED`, `HELD_MESSAGE_EXPIRED`, `HELD_MESSAGE_WITHDRAWN` and `HELD_MESSAGE_HANDED_OFF` to `AuditLogEventType` in zerver/models/realm_audit_logs.py, numbered in the channel (600s) range, with the `extra_data` keys from data-model.md "RealmAuditLog" documented next to them
- [ ] T015 Generate and hand-check the schema-only migration zerver/migrations/NNNN_message_review.py (`db_default`, no per-row data migration, research R4), then run `./tools/test-migrations`
- [ ] T016 Handle the new tables in zerver/lib/export.py (pending `HeldMessage` rows via a `get_exportable_held_message_ids` custom fetch modeled on `get_exportable_scheduled_message_ids`; `HeldMessageHistoryEntry`, `HeldMessageActionLink` and `MessageReviewDigestState` explicitly excluded), import them in zerver/lib/import_realm.py, make `do_scrub_realm` in zerver/actions/realm_settings.py delete them, and cover this in zerver/tests/test_import_export.py (data-model.md "Data lifecycle")

### Permission predicates and serialization

- [ ] T017 Create zerver/lib/message_review.py with the single-purpose predicates from data-model.md "Permission predicates": `is_message_review_available(realm)` (R16), `is_reviewer_of_channel`, `has_active_claim` (a claim is active iff data-model.md `HeldMessage.claim_expires_at` is in the future, research R7), `can_view_held_message` (including the active hand-off claimer per data-model.md `HeldMessage.claimed_via_hand_off`), `can_resolve_held_message` (never the sender, FR-034), `can_release_claim`, and `access_held_message(user, held_message_id)` that raises the standard "Invalid held message" error without revealing existence (contracts/rest-api.md)
- [ ] T018 Add the sender-view and reviewer-view `HeldMessage` and `HistoryEntry` serializers from contracts/rest-api.md "Objects" to zerver/lib/message_review.py (sender view: `status` of `waiting_for_review`/`in_review`, no classifier fields, no names of reviewers who have not acted)
- [ ] T019 Add predicate and serializer tests (sender exclusion, recursive group membership, lapsed claim treated as unclaimed, non-reviewer gets "Invalid held message") in zerver/tests/test_message_review.py

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 7 - Configure review for a channel (Priority: P1, delivered with US1) 🎯 MVP

**Goal**: Channel and organization administrators can set the review policy, review group, skip-review group and classifier settings for a channel, and the organization default classifier URL; every change is validated and audit-logged.

**Independent Test**: As a channel administrator, change each review setting through the API and web UI and verify it takes effect; verify non-administrators are refused, Nobody is refused as the review group while review is on, the channel administrators are copied in as reviewers when review is turned on, and each change is in the audit log with old and new values (quickstart scenario 1).

### Tests for User Story 7

- [ ] T020 [P] [US7] Add settings tests to zerver/tests/test_subs.py: default `off` for new and existing channels (AS1); each setting changed via `PATCH /streams/{stream_id}` and at creation via `POST /users/me/subscriptions` (AS2); non-administrator refused (AS3); Nobody review group refused while on and turning on refused with an explicit Nobody group (AS4); default copy of a named and of an anonymous `can_administer_channel_group` (AS5, R4); refusal for a realm outside `MESSAGE_REVIEW_REALM_ALLOWLIST`; classifier mode/URL validation and token generation; URL and token hidden from non-administrators
- [ ] T021 [P] [US7] Add audit log tests (actor, old and new values; token never logged) for every channel review setting and for the realm classifier URL in zerver/tests/test_audit_log.py (FR-007)
- [ ] T022 [P] [US7] Add `BaseAction` tests in zerver/tests/test_events.py for `stream` `op: update` with each new property (classifier URL only to channel administrators), `realm` `op: update_dict` for `message_review_classifier_url` (administrators only), and the `realm_message_review_available` register key (contracts/events.md "Changed events")

### Implementation for User Story 7

- [ ] T023 [P] [US7] Add `can_review_messages_group` (`allow_nobody_group=True`, `allow_everyone_group=False`, default Nobody) and `can_skip_review_group` (`allow_nobody_group=True`, `allow_everyone_group=True`, default Nobody) to `Stream.stream_permission_group_settings` in zerver/models/streams.py, implementing data-model.md `Stream.can_review_messages_group` and `Stream.can_skip_review_group`; keep both out of the content- and metadata-access setting lists (research R4)
- [ ] T024 [US7] Implement review-setting validation in zerver/lib/streams.py per data-model.md "Stream → Validation rules": data-model.md `Stream.review_policy` versus `Stream.can_review_messages_group` (Nobody refused while on; copy `can_administer_channel_group` when turning on, research R4), the allowlist check, and data-model.md `Stream.review_classifier_mode`, `Stream.review_classifier_url` and `Stream.review_classifier_token` (URL required for `custom`; URL and token cleared otherwise; token generated when a custom URL is set)
- [ ] T025 [US7] Add `do_change_stream_review_policy` and `do_change_stream_review_classifier` to zerver/actions/streams.py, writing `CHANNEL_PROPERTY_CHANGED` audit rows with old/new values (never the token) and sending `stream` update events with the URL and token only to users who can administer the channel; group settings keep using `do_change_stream_group_based_setting` (FR-007)
- [ ] T026 [US7] Accept `review_policy`, `can_review_messages_group`, `can_skip_review_group`, `review_classifier_mode` and `review_classifier_url` in `PATCH /streams/{stream_id}` and channel creation in zerver/views/streams.py, using the existing channel-administration permission checks (FR-001)
- [ ] T027 [US7] Add `review_policy`, `can_review_messages_group`, `can_skip_review_group`, `review_trusted_senders_group_id` and `review_classifier_mode` to stream objects (and `review_classifier_url`/`review_classifier_token` for channel administrators only) in zerver/lib/types.py, zerver/lib/streams.py and zerver/lib/subscription_info.py, and add the new `stream` update properties to zerver/lib/event_types.py and zerver/lib/event_schema.py
- [ ] T028 [P] [US7] Add data-model.md `Realm.message_review_classifier_url` and `Realm.message_review_classifier_token` to `PATCH /realm` in zerver/views/realm.py and zerver/actions/realm_settings.py (realm administrators only; `""` clears; token regenerated when the URL changes; `REALM_PROPERTY_CHANGED` audit row without the token; event to administrators only)
- [ ] T029 [US7] Send `realm_message_review_available` to everyone and `realm_message_review_classifier_url`/`realm_message_review_classifier_token` to administrators only in `fetch_initial_state_data` and `apply_event` in zerver/lib/events.py
- [ ] T030 [US7] Document all US7 API changes (stream parameters and fields, `PATCH /realm` parameter, register keys, events) with `**Changes**` notes in zerver/openapi/zulip.yaml and append them to api_docs/unmerged.d/ZF-XXXXXX.md
- [ ] T031 [P] [US7] Add the new stream properties and realm fields to the web data types and state in web/src/stream_types.ts, web/src/sub_store.ts and web/src/state_data.ts, and handle the `stream` and `realm` update events in web/src/server_events_dispatch.js with tests in web/tests/dispatch_subs.test.cjs and web/tests/dispatch.test.cjs
- [ ] T032 [US7] Add the *Review* section (policy dropdown, review-group and skip-review-group pickers pre-filled with "Channel administrators", classifier mode and URL) to web/templates/stream_settings/channel_permissions.hbs and wire it in web/src/stream_settings_components.ts, web/src/stream_edit.ts and web/src/group_permission_settings.ts, disabled for users who cannot administer the channel and hidden when `realm_message_review_available` is false
- [ ] T033 [P] [US7] Add the organization default classifier URL field to web/templates/settings/organization_settings_admin.hbs and web/src/settings_org.ts (administrators only)
- [ ] T034 [P] [US7] Write starlight_help/src/content/docs/message-review.mdx (overview, turning on review, policies, review and skip-review groups), register it in starlight_help/astro.config.mjs, and add the review settings to starlight_help/src/content/docs/channel-permissions.mdx, following docs/documentation/helpcenter.md
- [ ] T035 [US7] Visually verify the Review settings section with the `visual-test` skill (light and dark themes, narrow width, administrator and non-administrator) per `.claude/rules/ui-testing.md`

**Checkpoint**: Review can be configured; with policy `off` nothing changes for anyone

---

## Phase 4: User Story 1 - Hold messages for review and approve or reject them (Priority: P1) 🎯 MVP

**Goal**: Messages from senders covered by a channel's policy are held in `HeldMessage` instead of being delivered; reviewers see them in a Review queue and approve (delivered with the original send time) or reject (sender notified with the reason); unresolved items expire after 14 days; held content is visible to nobody else.

**Independent Test**: Turn on review with policy `guests`, send as a guest, verify only the guest and the channel's reviewers can see it on every surface (leak-proof suite), approve one held message and reject another, and verify delivery and the rejection notice (quickstart scenarios 2, 5, 6, 12 and the leak-proof suite).

### Tests for User Story 1

- [ ] T036 [US1] Add hold-decision tests to zerver/tests/test_message_review.py: `off` delivers (AS1); `guests` holds a guest and returns `held_message_id` with no `Message` row (AS2); `new_members` uses `waiting_period_threshold` (AS3); `everyone` with and without the skip-review group (AS4); owners, administrators and moderators never held (AS5); bots evaluated as their owner; Zulip system bots never held; forged sends evaluated for the effective sender; a deactivated skip-review group treated as Nobody; existing permission errors take precedence (AS9)
- [ ] T037 [US1] Add `HeldMessageVisibilityTest` (SC-003 merge gate) to zerver/tests/test_message_review.py exactly as described in quickstart.md "Leak-proof suite": pending, rejected and withdrawn items in public, private and web-public channels, checked for a non-reviewer subscriber, a non-subscriber, a spectator and a reviewer of another channel across `GET /messages` (all narrows and search), `GET /messages/{id}`, `/messages/matches_narrow`, `/register` unread and recent data, digest, missed-message and push payloads (mocked), event queues, `/user_uploads/` and export
- [ ] T038 [US1] Add resolution tests to zerver/tests/test_message_review.py: approve delivers to the current channel/topic with the original sender and `date_sent` and then behaves normally (AS7); mentions and alert words notify only on approval (FR-041); reject sends the Notification Bot DM with the reason to the sender only (AS8); stale `version` returns `HELD_MESSAGE_VERSION_MISMATCH`; resolving a non-pending item returns `HELD_MESSAGE_ALREADY_RESOLVED` with resolver and time; approval fails and leaves the item pending when the sender can no longer post; the sender cannot resolve their own item (FR-034); audit rows and history entries for each resolution (FR-029)
- [ ] T039 [P] [US1] Add tests that held messages are also produced through every entry point routed in T005: zerver/tests/test_webhooks_common.py, zerver/tests/test_email_mirror.py, zerver/tests/test_scheduled_messages.py and zerver/tests/test_outgoing_webhook_system.py
- [ ] T040 [P] [US1] Add a test in zerver/tests/test_message_send.py that sending to a channel with `review_policy` `off` uses exactly the same number of queries as before (SC-010), and that the held `POST /messages` response has `held_message_id` and no `id` (FR-009)
- [ ] T041 [P] [US1] Add attachment tests to zerver/tests/test_attachments.py and zerver/tests/test_upload.py: a held message's upload is readable by its sender and the channel's reviewers, 403 for everyone else, not deleted as unclaimed while pending, and claimed by the delivered message on approval
- [ ] T042 [P] [US1] Add `BaseAction` tests in zerver/tests/test_events.py for `held_messages` `add`/`remove` (sender only) and `review_queue` `add`/`remove` with `count` (reviewers excluding the sender), and the `review_queue_count` and `is_message_reviewer` register keys (contracts/events.md)
- [ ] T043 [P] [US1] Add tests for `process_message_review_jobs` expiry (14 days, reason "Expired", system actor, sender notified; FR-028) and content purge (rejected/expired after 30 days, withdrawn safety net; FR-027) using `time_machine`, and for channel archival rejecting pending items with "Channel archived" and sender deactivation withdrawing them, in zerver/tests/test_message_review.py after T038

### Implementation for User Story 1

- [ ] T044 [US1] Implement `should_hold_message(sender, stream)` in zerver/lib/message_review.py per research R2/R3, reading data-model.md `Stream.review_policy` and `Stream.can_skip_review_group`, returning early with no queries when the policy is `off` (SC-010)
- [ ] T045 [US1] In `check_message` in zerver/actions/message_send.py, set `SendMessageRequest.held_for_review` from `should_hold_message` only after all existing channel access and `can_send_message_group` checks pass (FR-008)
- [ ] T046 [US1] Add the `held_messages` and `review_queue` event types and the `review_queue_count` and `is_message_reviewer` register keys to zerver/lib/event_types.py and zerver/lib/events.py (`fetch_initial_state_data`, `apply_event`), with `review_queue` events sent per recipient with that recipient's `count` (contracts/events.md)
- [ ] T047 [US1] Add `HeldMessageVersionMismatchError`, `HeldMessageAlreadyResolvedError` and `HeldMessageClaimedError` with the error codes and body fields from contracts/rest-api.md to zerver/lib/exceptions.py
- [ ] T048 [US1] Implement holding in `send_or_hold_message` in zerver/actions/message_review.py: render with `no_previews` and without using mention data (R11), create the `HeldMessage` (data-model.md `HeldMessage.subject`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.has_attachment`, `HeldMessage.date_sent`, `HeldMessage.version`, `HeldMessage.state`, `HeldMessage.sending_client`), claim uploads through data-model.md `Attachment.held_messages` using `do_claim_attachments` in zerver/actions/uploads.py, append a `created` history entry (data-model.md `HeldMessageHistoryEntry.event_type`), and send `held_messages`/`review_queue` `add` events on commit; return `HeldMessageResult`
- [ ] T049 [US1] Return `{"held_message_id": …}` without `id`, `message_url` or `message_link` from `POST /messages` for a `HeldMessageResult` in zerver/views/message_send.py, and treat a held result as accepted in the webhook and email-gateway callers (research R2, R14)
- [ ] T050 [US1] Implement `do_resolve_held_message` for `approve` and `reject` in zerver/actions/message_review.py: `transaction.atomic(durable=True)` with `select_for_update`, version check against data-model.md `HeldMessage.version`, implicit claim of an unclaimed item, FR-034 check, approval through `check_message` + `do_send_messages` with the original `date_sent` (item stays pending if `check_message` raises), setting data-model.md `HeldMessage.state`, `HeldMessage.resolved_by`, `HeldMessage.resolution_via`, `HeldMessage.resolved_at`, `HeldMessage.resolution_reason` and `HeldMessage.delivered_message`, a Notification Bot DM on reject modeled on `send_failed_scheduled_message_notification`, `HELD_MESSAGE_APPROVED`/`HELD_MESSAGE_REJECTED` audit rows, history entries and `remove` events; `approve_and_trust` is refused until US4
- [ ] T051 [US1] Add `GET /review_queue`, `GET /held_messages/{held_message_id}` and `POST /held_messages/{held_message_id}/resolve` (with `typed_endpoint`) to new zerver/views/message_review.py and register the routes in zproject/urls.py (contracts/rest-api.md)
- [ ] T052 [US1] Extend `validate_attachment_request` and `get_old_unclaimed_attachments` in zerver/lib/attachments.py so that authorized reviewers of a pending held message may read its uploads and held uploads are not deleted (research R10)
- [ ] T053 [US1] Create zerver/management/commands/process_message_review_jobs.py (pattern of zerver/management/commands/deliver_scheduled_messages.py, once-a-minute loop with `--once`) with the expiry step (data-model.md `HeldMessage.state` to `expired`, reason "Expired", system actor, `HELD_MESSAGE_EXPIRED` audit row, sender notice) and the purge step (clear data-model.md `HeldMessage.content` and `HeldMessage.rendered_content` by data-model.md `HeldMessage.resolved_at`), and register it in puppet/zulip/templates/supervisor/zulip-once.conf.template.erb, tools/run-dev, scripts/restart-server, scripts/stop-server and puppet/zulip/templates/logrotate/zulip.template.erb alongside `deliver_scheduled_messages`
- [ ] T054 [US1] Reject pending items with "Channel archived" in `do_deactivate_stream` in zerver/actions/streams.py; add `do_withdraw_held_message` to zerver/actions/message_review.py (data-model.md `HeldMessage.state` to `withdrawn`, `HeldMessage.content` and `HeldMessage.rendered_content` cleared immediately, `HELD_MESSAGE_WITHDRAWN` audit row, history entry, `remove` events) and call it for pending items of a deactivated sender from `do_deactivate_user` in zerver/actions/users.py (spec edge cases)
- [ ] T055 [US1] Document the `POST /messages` held response, `GET /review_queue`, `GET /held_messages/{held_message_id}`, `POST /held_messages/{held_message_id}/resolve`, the new error codes, events and register keys in zerver/openapi/zulip.yaml and append to api_docs/unmerged.d/ZF-XXXXXX.md
- [ ] T056 [P] [US1] Skip local echo when sending to a channel whose `review_policy` is not `off`, and handle a `held_message_id` send response without an `id`, in web/src/echo.ts and web/src/compose.ts, with tests in the existing echo and compose node tests under web/tests/
- [ ] T057 [P] [US1] Create web/src/review_queue.ts (reviewer state from `/register` and `review_queue` events) and dispatch `review_queue` events in web/src/server_events_dispatch.js, with tests in new web/tests/review_queue.test.cjs and web/tests/dispatch.test.cjs
- [ ] T058 [US1] Create the Review queue overlay at `#review-queue` in new web/src/review_queue_overlay_ui.ts (pattern of web/src/scheduled_messages_overlay_ui.ts) with web/templates/review_queue_overlay.hbs, web/templates/review_queue_item.hbs and web/styles/review_queue.css: oldest-first items showing channel, topic, sender, send time and rendered content, Approve and Reject (optional reason) sending the displayed `version`, and on `HELD_MESSAGE_VERSION_MISMATCH` showing the new version for a fresh decision; route the hash in web/src/hash_util.ts and web/src/hashchange.ts
- [ ] T059 [US1] Add the **Review queue** left sidebar entry with a live badge count, shown only when `is_message_reviewer` is true, in web/src/left_sidebar_navigation_area.ts and web/templates/left_sidebar.hbs
- [ ] T060 [P] [US1] Write starlight_help/src/content/docs/review-queue.mdx (opening the queue, approving, rejecting), register it in starlight_help/astro.config.mjs, and add "what senders see when their message is held" to starlight_help/src/content/docs/message-review.mdx
- [ ] T061 [P] [US1] Document the held-message branch of the send flow in docs/subsystems/sending-messages.md
- [ ] T062 [US1] Visually verify the Review queue overlay and sidebar entry with the `visual-test` skill (light and dark, narrow width, empty and non-empty queue, long topics and content) and run quickstart scenarios 2, 5, 6 and 12

**Checkpoint**: A single reviewer can hold, approve and reject; held content leaks nowhere (US7 + US1 = core MVP)

---

## Phase 5: User Story 2 - Sender edits, withdraws and follows the status of a held message (Priority: P1)

**Goal**: The sender sees each held message in their feed labeled **Waiting for review** / **In review**, can edit its content, topic and attachments or withdraw it, is limited to 20 pending items, and gets one email with View/Withdraw buttons if offline for 15 minutes.

**Independent Test**: As a held sender, edit content and topic and see the reviewer's queue update live; withdraw another held message and verify it is gone for everyone; follow the label as a reviewer claims and releases; reach the pending limit; receive the 15-minute email and withdraw from its link (quickstart scenarios 4 and 7).

### Tests for User Story 2

- [ ] T063 [US2] Add sender tests to zerver/tests/test_message_review.py: `GET /held_messages` returns only the sender's pending items; `PATCH /held_messages/{id}` edits content and topic, increments the version, records `edited` history with `prev_topic`, re-claims attachments, re-checks topic rules and refuses a channel change (AS2); `DELETE` withdraws and clears content immediately (AS3, FR-013); edits and withdrawal of non-pending items are refused (AS5); the 21st pending item returns `TOO_MANY_HELD_MESSAGES` (AS7, FR-015); a reviewer's stale-version approval after an edit is refused (spec edge case)
- [ ] T064 [P] [US2] Add `BaseAction` tests for `held_messages` `update` (edit, status change) and `review_queue` `update` (edit), the `held_messages` register key, and `remove` with `state: withdrawn`, in zerver/tests/test_events.py
- [ ] T065 [P] [US2] Create zerver/tests/test_message_review_links.py with sender-link tests: the 15-minute email is sent once per item only when the sender is idle (AS6, FR-014); its links allow only view and withdraw (a tampered `?action=approve` offers no approval; FR-035); `GET` never changes state (FR-036); `POST` withdraw works without sign-in and is attributed "via email" (FR-039); links fail with an explanation once the item is not pending, after 14 days, or for a deactivated recipient (FR-038); responses carry `Referrer-Policy: no-referrer` and `Cache-Control: no-store`

### Implementation for User Story 2

- [ ] T066 [US2] Enforce `settings.MESSAGE_REVIEW_MAX_PENDING_PER_USER` inside the hold transaction in `send_or_hold_message` in zerver/actions/message_review.py, raising a new `TooManyHeldMessagesError` (code `TOO_MANY_HELD_MESSAGES`) from zerver/lib/exceptions.py (FR-015; data-model.md "Limits")
- [ ] T067 [US2] Implement `do_edit_held_message` in zerver/actions/message_review.py: sender only and pending only, topic rules re-checked with the `POST /messages` helpers, re-render, increment data-model.md `HeldMessage.version`, update data-model.md `HeldMessage.subject`, `HeldMessage.content`, `HeldMessage.rendered_content` and `HeldMessage.has_attachment`, re-claim attachments, append an `edited` history entry whose data-model.md `HeldMessageHistoryEntry.extra_data` holds `prev_topic` but never previous content, and send `held_messages` and `review_queue` `update` events
- [ ] T068 [US2] Add sender withdrawal in zerver/actions/message_review.py: sender-only and pending-only checks (refusing terminal items with a clear error, US2 AS5) around `do_withdraw_held_message` from T054, with `acting_user` set to the sender and the matching `via`
- [ ] T069 [US2] Send the `held_messages` register key (the sender's pending items) from zerver/lib/events.py, and send `held_messages` `update` events whenever the sender-visible status changes
- [ ] T070 [US2] Add `GET /held_messages`, `PATCH /held_messages/{held_message_id}` and `DELETE /held_messages/{held_message_id}` to zerver/views/message_review.py and zproject/urls.py
- [ ] T071 [US2] Add one-click link helpers to zerver/lib/message_review.py: create a link for a recipient and role with a 32-byte `secrets.token_urlsafe` token, storing only data-model.md `HeldMessageActionLink.token_hash` and setting `HeldMessageActionLink.role`, `HeldMessageActionLink.email_version`, `HeldMessageActionLink.created_at` and `HeldMessageActionLink.expires_at`; and validate a link and action live on every use (data-model.md "HeldMessageActionLink" validity rule, FR-038) with the sender role allowing only view and withdraw (FR-035)
- [ ] T072 [US2] Add the non-API `GET`/`POST /review/link/<token>/` views to zerver/views/message_review.py and the route under `i18n_urls` in zproject/urls.py per contracts/one-click-links.md (GET side-effect free, POST with CSRF, `action` and `version`, `via=email`, no-referrer/no-store headers, rate-limited per IP and token), with new templates templates/zerver/message_review/action_link.html, templates/zerver/message_review/action_link_result.html and templates/zerver/message_review/action_link_error.html (invalid-link style of zerver/views/unsubscribe.py)
- [ ] T073 [US2] Add the sender "waiting for review" step to zerver/management/commands/process_message_review_jobs.py (pending 15 minutes, sender idle per presence, at most once per item using data-model.md `HeldMessage.sender_email_sent`) and new email templates templates/zerver/emails/held_message_waiting.html, templates/zerver/emails/held_message_waiting.txt and templates/zerver/emails/held_message_waiting.subject.txt with View and Withdraw sender links; add a sample to `generate_all_emails` in zerver/views/development/email_log.py
- [ ] T074 [US2] Document `GET /held_messages`, `PATCH` and `DELETE /held_messages/{held_message_id}`, `TOO_MANY_HELD_MESSAGES`, the `held_messages` register key and `held_messages` `update` events in zerver/openapi/zulip.yaml and append to api_docs/unmerged.d/ZF-XXXXXX.md
- [ ] T075 [P] [US2] Create web/src/held_messages.ts (sender state from `/register` and `held_messages` events) and dispatch the events in web/src/server_events_dispatch.js, with tests in new web/tests/held_messages.test.cjs and web/tests/dispatch.test.cjs
- [ ] T076 [US2] Create web/src/held_messages_feed_ui.ts (pattern of web/src/scheduled_messages_feed_ui.ts) and web/templates/held_message_indicator.hbs to show each held message in the sender's matching channel/topic view with the **Waiting for review** / **In review** label and Edit and Withdraw actions (FR-011, research R12); show an error banner for `TOO_MANY_HELD_MESSAGES` in web/src/compose.ts
- [ ] T077 [US2] Implement Edit (open compose with the held content and topic, save via `PATCH /held_messages/{id}`) and Withdraw with "Restore to compose box" using `compose_actions.start` (research R18) in web/src/held_messages_feed_ui.ts and web/src/compose_actions.ts
- [ ] T078 [P] [US2] Add "Editing or withdrawing a message waiting for review" to starlight_help/src/content/docs/message-review.mdx
- [ ] T079 [US2] Visually verify the held-message indicator, its labels and the edit/withdraw flows, the landing page and the sender email with the `visual-test` skill (light and dark, narrow width) and run quickstart scenarios 4 and 7

**Checkpoint**: Senders can follow, edit and withdraw held messages; US1, US2 and US7 form the full MVP

---

## Phase 6: User Story 3 - Shared review queue with claim and hand-off (Priority: P2)

**Goal**: Reviewers claim items (visible to others, 30-minute lapse, releasable by the claimer or an administrator), hand them off with a note to eligible colleagues, and bulk-resolve up to 50 items; concurrent actions have exactly one winner.

**Independent Test**: With two reviewers on two channels, verify the combined queue, that a claim shows the claimer to the other reviewer and blocks them, that it lapses after 30 minutes, that a hand-off moves the item to the recipient as claimed by them and is refused for an ineligible recipient, and that bulk results are reported per item (quickstart scenarios 3 and 8).

### Tests for User Story 3

- [ ] T080 [US3] Add claim tests to zerver/tests/test_message_review.py: combined queue across channels, oldest first, with `channel_id` filter and pagination (AS1); claim blocks other reviewers with `HELD_MESSAGE_CLAIMED` (AS2); lapse after 30 minutes with `time_machine` and claim extension on claimer action (AS3); release by the claimer and by an organization administrator (AS4); direct resolve of an unclaimed item (AS5); concurrent claims/resolutions yield exactly one winner and the loser is told by whom (AS9, FR-023)
- [ ] T081 [US3] Add hand-off and bulk tests to zerver/tests/test_message_review.py: hand-off to an eligible recipient (item claimed by them, in their queue, note in history, `HELD_MESSAGE_HANDED_OFF` audit row; AS6); refusal for a recipient who cannot read a private channel, is not a reviewer of any channel, is the sender or is deactivated (AS7, FR-033); bulk approve/reject of up to 50 items with per-item results for items claimed by others, resolved or stale, and refusal of more than 50 (AS8, FR-022)
- [ ] T082 [US3] Add tests for `release_unauthorized_review_claims` triggers (removal from the review group, subgroup change, change of `can_review_messages_group`, deactivation, role change, hand-off recipient losing channel access) releasing claims and sending `review_queue` `remove` events, in zerver/tests/test_message_review.py
- [ ] T083 [P] [US3] Add `BaseAction` tests in zerver/tests/test_events.py for `review_queue` `update` on claim/release/lapse/hand-off, `review_queue` `add` to a hand-off recipient who is not a channel reviewer, `held_messages` `update` status changes for the sender, and `is_message_reviewer` for a hand-off recipient

### Implementation for User Story 3

- [ ] T084 [US3] Add `can_receive_hand_off(user, held)` to zerver/lib/message_review.py (active, not the sender, channel content readable under existing access rules, reviewer of at least one channel; FR-033), and include handed-off claims (data-model.md `HeldMessage.claimed_via_hand_off`) in `is_message_reviewer` and `review_queue_count`
- [ ] T085 [US3] Implement `do_claim_held_message`, `do_release_held_message_claim` and `do_hand_off_held_message` in zerver/actions/message_review.py under `select_for_update`, setting data-model.md `HeldMessage.claimed_by`, `HeldMessage.claim_expires_at` (now + 30 minutes, extended on each claimer action) and `HeldMessage.claimed_via_hand_off`, storing `to_user_id` and the note (≤ 1000 characters) in data-model.md `HeldMessageHistoryEntry.extra_data`, writing the `HELD_MESSAGE_HANDED_OFF` audit row, and sending `review_queue` and `held_messages` events (claimed-by name to reviewers, **In review** to the sender)
- [ ] T086 [US3] Add the lapsed-claim step to zerver/management/commands/process_message_review_jobs.py (clear claims whose data-model.md `HeldMessage.claim_expires_at` has passed, `claim_lapsed` history entry, `update` events; research R7)
- [ ] T087 [US3] Implement `release_unauthorized_review_claims(realm, stream_ids=None)` in zerver/actions/message_review.py and call it from the group membership and subgroup actions in zerver/actions/user_groups.py, from `do_change_stream_group_based_setting` and channel-access changes in zerver/actions/streams.py, and from `do_deactivate_user` and `do_change_user_role` in zerver/actions/users.py (research R15)
- [ ] T088 [US3] Implement bulk resolution (each item in its own transaction, at most 50, per-item results; no approve & trust) in zerver/actions/message_review.py
- [ ] T089 [US3] Add `POST`/`DELETE /held_messages/{held_message_id}/claim`, `POST /held_messages/{held_message_id}/hand_off` and `POST /held_messages/resolve` to zerver/views/message_review.py and zproject/urls.py
- [ ] T090 [US3] Document the claim, hand-off and bulk endpoints and the new `review_queue`/`held_messages` event triggers in zerver/openapi/zulip.yaml and append to api_docs/unmerged.d/ZF-XXXXXX.md
- [ ] T091 [US3] Add Claim/Release, "Claimed by <name>" state, Hand off (user picker plus note), per-item History, multi-select bulk Approve/Reject with per-item result reporting, and the administrator release action to web/src/review_queue_overlay_ui.ts, web/templates/review_queue_item.hbs and web/styles/review_queue.css, with state handling and tests in web/src/review_queue.ts and web/tests/review_queue.test.cjs
- [ ] T092 [P] [US3] Add claiming, hand-off and bulk actions to starlight_help/src/content/docs/review-queue.mdx
- [ ] T093 [US3] Visually verify claim, hand-off and bulk UI with the `visual-test` skill (two reviewers, light and dark, narrow width) and run quickstart scenarios 3 and 8

**Checkpoint**: Teams of reviewers can coordinate without collisions

---

## Phase 7: User Story 4 - Approve & trust a sender (Priority: P2)

**Goal**: A reviewer can approve a message and add its sender to the channel's skip-review group, creating a dedicated "<channel name> trusted senders" group the first time; reviewers bypass group permissions only for that dedicated group.

**Independent Test**: In a channel with no skip-review group, use Approve & trust; verify the dedicated group is created and set, the sender is a member, their next message in that channel is delivered, another channel's policy still applies, and the membership change is in the audit log with the reviewer as actor (quickstart scenario 9).

### Tests for User Story 4

- [ ] T094 [US4] Add Approve & trust tests to zerver/tests/test_message_review.py: first use creates "<channel name> trusted senders" (with " (2)" suffix on a name collision), sets it as skip-review and dedicated group, managed by a copy of the channel administrators (AS1); the trusted sender's next message in that channel is delivered and another channel's policy still applies (AS2); a reviewer without group permission can add to the dedicated group (AS3); for another named group it is offered and accepted only with `can_add_members_group` permission, never for system groups, and for anonymous group values only for channel administrators (AS4, FR-026); the membership audit row has the reviewer as actor (AS5); approval and membership change happen in one transaction; `can_approve_and_trust` in the reviewer view

### Implementation for User Story 4

- [ ] T095 [US4] Implement `can_approve_and_trust(user, held)` in zerver/lib/message_review.py per research R5, comparing data-model.md `Stream.can_skip_review_group` with `Stream.review_trusted_senders_group`, and add `can_approve_and_trust` to the reviewer-view serializer
- [ ] T096 [US4] Implement the `approve_and_trust` action in `do_resolve_held_message` in zerver/actions/message_review.py: in the approval transaction, create the dedicated group with `do_create_user_group` when the skip-review group is Nobody and set data-model.md `Stream.can_skip_review_group` and `Stream.review_trusted_senders_group` (with `stream` update events), then add the sender with `bulk_add_members_to_user_groups(acting_user=reviewer)` from zerver/actions/user_groups.py, or through `do_change_stream_group_based_setting` for anonymous group values (FR-025, FR-026)
- [ ] T097 [US4] Document `approve_and_trust`, `can_approve_and_trust` and `review_trusted_senders_group_id` in zerver/openapi/zulip.yaml and append to api_docs/unmerged.d/ZF-XXXXXX.md
- [ ] T098 [US4] Add the **Approve & trust** button (shown only when `can_approve_and_trust`) to web/templates/review_queue_item.hbs and web/src/review_queue_overlay_ui.ts, with tests in web/tests/review_queue.test.cjs
- [ ] T099 [P] [US4] Add "Trusting a sender" to starlight_help/src/content/docs/message-review.mdx and starlight_help/src/content/docs/review-queue.mdx
- [ ] T100 [US4] Visually verify the Approve & trust button with the `visual-test` skill and run quickstart scenario 9

**Checkpoint**: Review load shrinks as reviewers trust senders, without administrator involvement

---

## Phase 8: User Story 5 - Act from email and mobile, and get notified (Priority: P2)

**Goal**: Reviewers get a digest email at most every 10 minutes with per-recipient Approve/Reject/Open links that work without sign-in after a confirmation click, counts-only push notifications, live badge counts, and notification settings to control both.

**Independent Test**: Trigger a reviewer digest, use the Approve link from a browser that is not signed in, confirm, and verify the message is delivered and attributed to that reviewer "via email"; verify a second recipient's later click shows "Already approved by …"; verify the sender's links cannot approve (quickstart scenario 10).

### Tests for User Story 5

- [ ] T101 [US5] Add reviewer-link tests to zerver/tests/test_message_review_links.py: landing page shows the current version and the "changed since this email" notice (AS2, AS4); `GET` changes nothing (AS3); confirm approve, approve & trust (only if offered) and reject with reason, attributed to the recipient "via email" in history and audit log (FR-039); version mismatch re-renders with the new version; "Already approved by <name> at <time>" in the recipient's timezone (AS5, FR-037); links stop working after removal from the review group, deactivation, resolution, withdrawal, expiry and 14 days (AS7, FR-038); a reviewer link never allows withdraw
- [ ] T102 [US5] Add digest tests to zerver/tests/test_message_review_links.py: sent only to reviewers with `enable_message_review_email_notifications`, only for unclaimed items in their channels, at most once per 10 minutes per reviewer, listing channel, topic, sender and content with per-recipient Approve, Reject and Open links (AS1, FR-040)
- [ ] T103 [P] [US5] Add push tests to zerver/tests/test_push_notifications.py: the `message_review` payload contains only counts and channel names, never content, and is sent only to reviewers with `enable_message_review_push_notifications` (AS8, FR-040)
- [ ] T104 [P] [US5] Add tests for the two new settings via `PATCH /settings`, `/register` `user_settings` and `realm_user_settings_defaults` in zerver/tests/test_settings.py, and `user_settings` `update` events in zerver/tests/test_events.py

### Implementation for User Story 5

- [ ] T105 [US5] Add data-model.md `UserProfile.enable_message_review_email_notifications` and `UserProfile.enable_message_review_push_notifications` to `notification_setting_types` in zerver/models/users.py so they appear in the API, events and realm user defaults
- [ ] T106 [US5] Extend the link validation in zerver/lib/message_review.py with the reviewer role (view, approve, approve & trust when `can_approve_and_trust`, reject; FR-035), re-evaluating the live permission predicates on every use
- [ ] T107 [US5] Extend the `/review/link/<token>/` views in zerver/views/message_review.py and templates/zerver/message_review/action_link.html for reviewer actions (`?action=` preselection, "… instead" links, reject reason field, "Open in Zulip" link, attachments listed by file name; research R9), and templates/zerver/message_review/action_link_result.html for "Approved — delivered to #channel > topic" with a link to the delivered message and "Already <action> by <name> at <time>"
- [ ] T108 [US5] Add the reviewer digest step to zerver/management/commands/process_message_review_jobs.py, using data-model.md `MessageReviewDigestState.user_profile` and `MessageReviewDigestState.last_digest_sent_at` to send at most one digest per 10 minutes per reviewer, creating per-recipient reviewer links with the shown version, and new email templates templates/zerver/emails/message_review_digest.html, templates/zerver/emails/message_review_digest.txt and templates/zerver/emails/message_review_digest.subject.txt (subject with counts and channel names); add a sample to `generate_all_emails` in zerver/views/development/email_log.py
- [ ] T109 [US5] Add the counts-only `message_review` push payload type to zerver/lib/push_notifications.py and send it from zerver/actions/message_review.py when items become pending or are resolved (research R11; older-client compatibility per T001)
- [ ] T110 [US5] Document the new user settings and push payload in zerver/openapi/zulip.yaml and append to api_docs/unmerged.d/ZF-XXXXXX.md
- [ ] T111 [P] [US5] Add the two review notification settings to web/src/settings_config.ts, web/src/settings_notifications.ts and web/templates/settings/notification_settings.hbs, shown only to message reviewers, with tests in the existing settings node tests under web/tests/
- [ ] T112 [P] [US5] Document reviewer email digests, one-click actions and push notifications in starlight_help/src/content/docs/email-notifications.mdx, starlight_help/src/content/docs/mobile-notifications.mdx and starlight_help/src/content/docs/review-queue.mdx
- [ ] T113 [US5] Visually verify the digest email, the reviewer landing page and result pages (light theme, phone-width viewport) and the notification settings with the `visual-test` skill, and run quickstart scenario 10

**Checkpoint**: Reviewers can act from anywhere in two taps

---

## Phase 9: User Story 6 - Automatic classifier (Priority: P3)

**Goal**: An organization default or channel-specific classifier, called through the outgoing proxy, approves, rejects or annotates each held message (and again after each edit), with one retry on failure and a Test action for administrators.

**Independent Test**: Configure a test classifier, press Test and see status, time and response; hold messages that the classifier answers with `approve`, `reject`, `review`, a 500 error and a timeout, and verify each outcome (quickstart scenario 11 and the production-install validation).

### Tests for User Story 6

- [ ] T114 [US6] Create zerver/tests/test_message_review_classifier.py (HTTP mocked with `responses`) covering: organization default used when the channel inherits and no call when the channel is `off` (AS1, AS2); payload fields per contracts/classifier-protocol.md including bot owner role; `approve`/`reject`/`review` outcomes with `resolution_via=classifier` (AS3–AS5); one retry after 30 seconds on connection errors, timeouts and 5xx, then `classifier_error` (AS6, FR-031); no retry on 4xx, non-JSON or unknown verdicts; reclassification after an edit and stale-version or non-pending verdicts recorded as `stale_verdict_ignored` only (AS7, FR-030); reason truncated to 1,000 characters and escaped; requests made only through `OutgoingSession(role="message_review_classifier")` with redirects not followed (FR-032)
- [ ] T115 [US6] Add Test-endpoint tests to zerver/tests/test_message_review_classifier.py: fixed sample payload only, status, elapsed time and first 2,000 characters returned (AS8), channel administrator or realm administrator permission, rate limiting, and a proxy-denied error reported without a direct request (AS9)

### Implementation for User Story 6

- [ ] T116 [US6] Create zerver/lib/message_review_classifier.py: resolve the applicable URL and token from data-model.md `Stream.review_classifier_mode`, `Stream.review_classifier_url` and `Stream.review_classifier_token`, falling back to data-model.md `Realm.message_review_classifier_url` and `Realm.message_review_classifier_token`; build the request body and the fixed Test body from contracts/classifier-protocol.md; send it with `OutgoingSession(role="message_review_classifier", timeout=10)` from zerver/lib/outgoing_http.py and parse the response
- [ ] T117 [US6] Create `MessageReviewClassifierWorker` in zerver/worker/message_review_classifier.py (pattern of zerver/worker/outgoing_webhooks.py) that applies verdicts through `do_resolve_held_message` with `via=classifier` and stores data-model.md `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_version` and `HeldMessage.classifier_retry_at` (one retry), with `classified`/`classifier_error`/`stale_verdict_ignored` history entries and `review_queue` `update` events; register the queue in puppet/zulip/manifests/app_frontend_base.pp and scripts/lib/check_rabbitmq_queue.py
- [ ] T118 [US6] Enqueue classification on hold and after each sender edit in zerver/actions/message_review.py, and add the retry step (re-enqueue items whose data-model.md `HeldMessage.classifier_retry_at` has passed) to zerver/management/commands/process_message_review_jobs.py
- [ ] T119 [US6] Add `POST /message_review/classifier/test` to zerver/views/message_review.py and zproject/urls.py, rate-limited with a new `message_review_classifier_test` domain in `DEFAULT_RATE_LIMITING_RULES` in zproject/default_settings.py and zerver/lib/rate_limiter.py (research R8)
- [ ] T120 [US6] Document the Test endpoint and the `classifier` object in zerver/openapi/zulip.yaml, append to api_docs/unmerged.d/ZF-XXXXXX.md, write api_docs/message-review-classifier.md (modeled on api_docs/outgoing-webhook-payload.md) and link it from api_docs/sidebar_index.md
- [ ] T121 [P] [US6] Add a classifier example under "Customizing the outgoing HTTP proxy" in docs/production/deployment.md (`[http_proxy] allow_addresses`)
- [ ] T122 [US6] Show the classifier verdict, reason and error on queue items in web/templates/review_queue_item.hbs, and add **Test** buttons with a status/time/response display to the channel Review settings (web/src/stream_edit.ts, web/templates/stream_settings/channel_permissions.hbs) and the organization classifier setting (web/src/settings_org.ts, web/templates/settings/organization_settings_admin.hbs), with node tests under web/tests/
- [ ] T123 [P] [US6] Add "Using an automatic classifier" to starlight_help/src/content/docs/message-review.mdx, linking to the API documentation
- [ ] T124 [US6] Visually verify classifier display and Test results with the `visual-test` skill, and run quickstart scenario 11 and the production-install validation in quickstart.md

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Analytics, rollout suggestion, and whole-feature verification

- [ ] T125 [P] Add `message_review_held::day` and `message_review_resolved:resolution:day` `LoggingCountStat`s to analytics/lib/counts.py, increment them from zerver/actions/message_review.py, and add `get_message_review_stats(realm)` (held per day, median time to resolution from data-model.md `HeldMessage.date_sent` and `HeldMessage.resolved_at`, approve/reject ratio, classifier and email shares) in new analytics/lib/message_review_stats.py, with tests in analytics/tests/test_counts.py (FR-045, research R17)
- [ ] T126 [P] Show a dismissible suggestion to administrators of new organizations with open sign-up to turn on review for new members in the default general channel, as a new onboarding step in zerver/lib/onboarding_steps.py rendered in web/src/navbar_alerts.ts, with tests in zerver/tests/test_onboarding_steps.py and the navbar alerts node test (FR-044)
- [ ] T127 Extend `HeldMessageVisibilityTest` in zerver/tests/test_message_review.py to cover items that were edited, claimed, handed off, classified and linked from email, and confirm zero leaks on every surface (SC-003)
- [ ] T128 [P] Update starlight_help/src/content/docs/restrict-permissions-of-new-members.mdx to point to message review as an alternative to posting restrictions
- [ ] T129 Finalize the feature level in api_docs/unmerged.d/ZF-XXXXXX.md and the `**Changes**` notes in zerver/openapi/zulip.yaml, and run `./tools/test-backend zerver.tests.test_openapi`
- [ ] T130 Run `./tools/lint`, `./tools/test-migrations`, `./tools/test-js-with-node`, the backend test modules listed in specs/001-message-review/quickstart.md and `./tools/test-backend --coverage` for the new modules (100% of new lines; `fix-backend-coverage` skill)
- [ ] T131 Run every scenario in specs/001-message-review/quickstart.md end to end on the dev server, then the `/self-review` checklist from .claude/skills/self-review/SKILL.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 should be cleared before T015 (migration) and before security-sensitive code in Phase 2
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **US7 (Phase 3)**: Depends on Phase 2
- **US1 (Phase 4)**: Depends on Phase 2; uses US7 to turn review on through the API (tests can set fields directly, but the MVP ships them together)
- **US2 (Phase 5)**: Depends on US1 (holding and the resolve action it edits around)
- **US3 (Phase 6)**: Depends on US1; independent of US2
- **US4 (Phase 7)**: Depends on US1; independent of US2 and US3
- **US5 (Phase 8)**: Depends on US1 and on the link infrastructure from US2 (T071, T072)
- **US6 (Phase 9)**: Depends on US1 and US7 (classifier settings); edit reclassification (T118) depends on US2's `do_edit_held_message`
- **Polish (Phase 10)**: Depends on all desired stories

### User Story Dependencies

```text
Phase 2 ──► US7 ──► US1 ──┬──► US2 ──► US5
                          ├──► US3
                          ├──► US4
                          └──► US6 (edit hook needs US2)
```

### Within Each User Story

- Tests first; they must fail before implementation
- Models (Phase 2) → lib predicates → actions → views/routes → OpenAPI → web → help center → visual check
- Commit tests together with the implementation they cover (AGENTS.md commit discipline)
- Tasks in the same file are sequential (zerver/actions/message_review.py, zerver/lib/message_review.py, zerver/tests/test_message_review.py and zerver/views/message_review.py are touched by many stories)

### Parallel Opportunities

- Phase 1: T003 alongside T001/T002
- Phase 2: T006, T007, T008 in parallel; T013 and T014 in parallel after T009
- US7: T020, T021, T022 in parallel; T023 and T028 in parallel; T031, T033, T034 in parallel with server work once the API shape is fixed
- US1: T039, T040, T041, T042 in parallel with T036; T056, T057, T060, T061 in parallel once the endpoints exist
- US3, US4 and US6 can proceed in parallel after US1 (US6's edit hook waits for US2)

---

## Parallel Example: User Story 1

```bash
# Tests in separate files, together:
Task: "T039 Held-message tests for webhook, email mirror, scheduled and outgoing-webhook entry points"
Task: "T040 Query-count and held response tests in zerver/tests/test_message_send.py"
Task: "T041 Attachment access tests in zerver/tests/test_attachments.py and zerver/tests/test_upload.py"
Task: "T042 held_messages/review_queue event tests in zerver/tests/test_events.py"

# Web and docs once the API exists:
Task: "T056 Local echo and held send response in web/src/echo.ts and web/src/compose.ts"
Task: "T057 web/src/review_queue.ts state and dispatch"
Task: "T060 starlight_help/src/content/docs/review-queue.mdx"
Task: "T061 docs/subsystems/sending-messages.md"
```

---

## Implementation Strategy

### MVP First (US7 + US1, then US2)

1. Complete Phase 1: Setup (including maintainer sign-off, T001)
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3 (US7) and Phase 4 (US1)
4. **STOP and VALIDATE**: leak-proof suite green; quickstart scenarios 1, 2, 5, 6, 12, 13
5. Complete Phase 5 (US2) for a sender experience that feels like normal posting; deploy to design partners behind `MESSAGE_REVIEW_REALM_ALLOWLIST`

### Incremental Delivery (plan.md delivery slices)

1. Prep refactor (T004–T005) → no behavior change
2. Schema + US7 + US1 backend → gated by the allowlist
3. US1/US2/US7 web and help center
4. US3 → claims, hand-off, bulk
5. US4 → Approve & trust
6. US5 → email, one-click links, push
7. US6 → classifier
8. Analytics and new-organization suggestion (Phase 10)

Each slice is a reviewable PR series whose commits pass tests independently and leave review either usable or invisible.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Every change to the API updates zerver/openapi/zulip.yaml and api_docs/unmerged.d/ZF-XXXXXX.md in the same commit
- Use the `/commit-message` skill for every commit; never reference line numbers
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
