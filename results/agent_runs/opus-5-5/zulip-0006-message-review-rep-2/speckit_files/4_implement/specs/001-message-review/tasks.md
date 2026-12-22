---

description: "Task list for implementing Message Review"
---

# Tasks: Message Review

**Input**: Design documents from `/specs/001-message-review/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec's "Independent Test" sections, `quickstart.md` ("Leak tests (SC-002): must
exist and pass"; 100% coverage for new backend modules) and `AGENTS.md` ("All server changes must include
nice tests") all require them. Following Zulip commit discipline, each test task lands **in the same
commit** as the implementation it covers. Where a test task comes before implementation tasks, write the
test first, watch it fail, then implement it.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US9, from spec.md)
- Include exact file paths in descriptions

## Path Conventions

Zulip monorepo (plan.md "Project Structure"): backend in `zerver/{models,lib,actions,views,worker,management}`,
routes in `zproject/urls.py`, server-rendered pages and emails in `templates/zerver/`, web app in
`web/src/`, `web/templates/`, `web/styles/`, `web/tests/`, help center in `starlight_help/src/content/docs/`,
API docs in `zerver/openapi/zulip.yaml` and `api_docs/`.

## Decisions made while generating tasks

Nobody was available to answer questions, so these decisions were made here. They should be checked
with `/speckit-analyze` or design review:

- **D-T1 (phase order)**: Phases follow plan.md "Delivery slices" rather than strict P-number order. US9
  (channel configuration, P1) comes before US1 because it is US1's configuration. US8 (reviewer
  notifications, P3) comes before US6 (one-click links, P2) because US6's reviewer buttons live in the US8
  digest email (plan: "Slices 8 and 9 depend on 3", one-click links are slice 9).
- **D-T2 (email buttons)**: US3 sends the sender's waiting email with **View**/**Withdraw** buttons that
  open the conversation in the app (sign-in required). US8 sends the reviewer digest with an **Open**
  button to `#review-queue/{held_message_id}`. US6 then adds per-recipient one-click token links:
  **View**/**Withdraw** in the sender email and **Approve**/**Reject** in the digest. Each increment is a
  working email.
- **D-T3 (export/import placement)**: Export and import of the new tables are in Phase 2 with the models,
  not in the US2 slice. The exhaustive table-list checks in `zerver/lib/export.py` fail as soon as the
  tables exist.
- **D-T4 (access function placement)**: `get_held_message_viewer_ids` and `get_reviewed_stream_ids`
  (research R-04) are foundational. Every story uses them, and keeping them in one place is required for
  plan gate G3.
- **D-T5 (sidebar badge)**: The Review queue sidebar entry and live badge ship with US1 (plan slice 3).
  US8 adds the notification settings, digest email and push.
- **D-T6 (feature level)**: One API feature level (527, provisional) covers the whole feature. US9
  creates the `api_docs/changelog.md` entry and the `version.py` bump. Later stories append to the same
  entry. If the work is split across several merged PRs, each PR gets its own feature level instead.

## Implementation notes

Decisions and deviations recorded while running `/speckit-implement` (nobody was available to answer
questions):

- **I-1 (feature level, T038, T062)**: The repository uses the unmerged-changes process
  (`api_docs/unmerged.d/ZF-2f69e7.md`), so the API changes are documented there with
  `**Changes**: New in Zulip 14.0 (feature level ZF-2f69e7).` instead of a hand-picked feature level 527.
  `API_FEATURE_LEVEL` in version.py is not edited; the release process assigns the number.
- **I-2 (analytics, T151)**: The `"<state>:<via>"` subgroup is longer than the 16-character `subgroup`
  column. `held_messages_resolved::day` uses the final state as its subgroup, and a second stat,
  `held_messages_resolved_via::day`, uses the resolution method.
- **I-3 (enum values in the API)**: `message_review_policy` and `message_review_classifier_mode` are sent
  and accepted as enum names (`"new_members"`, `"inherit"`, ...), not integers.
- **I-4 (classifier URLs)**: The channel classifier URL is not part of stream objects. Administrators get
  it from `realm_message_review_channel_classifier_urls` in `/register` and from admin-only `stream`
  `update` events. Everyone else gets only `realm_message_review_classifier_configured`.
- **I-5 (export)**: Held messages are exported with realm exports, but not with single-user exports,
  matching scheduled messages. The `held_message_id` inside audit log `extra_data` is not remapped on
  import.
- **I-6 (`POST /messages` response)**: When a message is held, the response has `held_message_id` and no
  `id`, so `id` is no longer always present in the OpenAPI schema. Clients that assume `id` should be
  reviewed; this is listed for maintainer review.
- **I-7 (T159)**: The optional new-organization banner was not implemented; the spec allows it to slip
  after beta.
- **I-8 (T160)**: All new modules reach 100% line coverage. The SC-002 leak test is
  `HeldMessageLeakTest` in zerver/tests/test_message_review.py.
- **I-9 (T162, quickstart S1–S7)**: S2–S7 were checked with the backend test suites, not by hand in a
  dev server: the email-link, classifier (with `responses`), sweeper, export/import and leak tests
  cover the steps. S1 was run in a browser through Puppeteer: setting the policy with the API, holding
  two messages as cordelia, seeing them in her feed, and seeing them in desdemona's review queue with
  a live sidebar count. S6 step 5 (Smokescreen on a production-like install) was not run. Deviation
  found and fixed: one `PATCH /streams/{stream_id}` request that set a policy and a review group
  together checked the policy against the old group; the policy is now applied after the group
  settings.
- **I-10 (T163, quickstart S8)**: Run with Puppeteer (`web/e2e-tests/_claude_message_review_test`, not
  committed). Screenshots covered the sender's feed rows, the review queue (unselected, selected,
  narrow width, dark theme), channel settings, organization settings, notification settings and
  channel creation. Bugs found and fixed: channel settings failed to render (a Handlebars strict-mode
  error in the classifier URL input); the bulk-action bar showed with nothing selected; and the
  shortcut hint had a stray space. Not covered: 50+ items, image attachments, the reject and
  hand-off modals, the email landing page and a long-string language. These still need a manual
  pass.
- **I-11 (T164)**: Self-review checklist run: lint, mypy, node and backend suites pass. No debug
  code was found, and no new `Any` without a matching existing signature. Raw HTML is inserted only
  from compiled templates. The **(product)** decisions in research.md, I-1–I-7 and the `POST
  /messages` response change (I-6) need maintainer and product review before merge (plan gates G2,
  G5, G10).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag and server settings that every later task reads

- [X] T001 Add `MESSAGE_REVIEW_ENABLED: bool = True`, `MESSAGE_REVIEW_LIMIT_TO_REALMS: set[str] | None = None` and `MAX_PENDING_HELD_MESSAGES_PER_USER = 20` to zproject/default_settings.py (research R-15, R-22), with matching commented entries in zproject/prod_settings_template.py if that file documents comparable limits
- [X] T002 Create zerver/lib/message_review.py with `message_review_enabled_for_realm(realm)` as the only accessor of the flag settings from T001 (research R-15), and test both settings in a new zerver/tests/test_message_review.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Prep refactor, data model, migrations, export/import, and the single access-control source

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prep commit (no behavior change)

- [X] T003 Add an explicit `date_sent_override: datetime | None` parameter to `check_message` / `build_message_send_dict` / `do_send_messages` in zerver/actions/message_send.py, so a message can keep its original timestamp without `forged`'s mirror semantics (research R-06), with tests in zerver/tests/test_message_send.py. This is a separate prep commit (plan gate G8)

### Models

- [X] T004 Add `MessageReviewPolicyEnum`, `MessageReviewClassifierModeEnum`, `HeldMessageState`, `HeldMessageClassifierVerdict`, `HeldMessageResolutionVia`, `HeldMessageEventType` and `HeldMessageActionTokenRole` enums to a new zerver/models/held_messages.py, with values exactly as defined for data-model.md `Stream.message_review_policy`, `Stream.message_review_classifier_mode`, `HeldMessage.state`, `HeldMessage.classifier_verdict`, `HeldMessage.resolved_via`, `HeldMessageEvent.event_type` and `HeldMessageActionToken.role`
- [X] T005 Add the `HeldMessage` model to zerver/models/held_messages.py with all fields and the five indexes in data-model.md §4 (`HeldMessage.realm`, `HeldMessage.stream`, `HeldMessage.recipient`, `HeldMessage.sender`, `HeldMessage.sending_client`, `HeldMessage.subject`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.has_attachment`, `HeldMessage.date_sent`, `HeldMessage.version`, `HeldMessage.last_edit_time`, `HeldMessage.state`, `HeldMessage.claimed_by`, `HeldMessage.claimed_at`, `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_version`, `HeldMessage.classifier_retry_at`, `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolved_via`, `HeldMessage.resolution_reason`, `HeldMessage.delivered_message`, `HeldMessage.sender_waiting_email_sent`, `HeldMessage.content_purged_at`), including an `is_claim_valid(now)` helper implementing the 30-minute rule of data-model.md `HeldMessage.claimed_at`
- [X] T006 Add the `HeldMessageEvent` model to zerver/models/held_messages.py per data-model.md §5 (`HeldMessageEvent.held_message`, `HeldMessageEvent.event_type`, `HeldMessageEvent.acting_user`, `HeldMessageEvent.event_time`, `HeldMessageEvent.version`, `HeldMessageEvent.extra_data`) with the `(held_message_id, id)` index
- [X] T007 Add the `HeldMessageActionToken` model to zerver/models/held_messages.py per data-model.md §6 (`HeldMessageActionToken.key`, `HeldMessageActionToken.held_message`, `HeldMessageActionToken.user`, `HeldMessageActionToken.role`, `HeldMessageActionToken.version_shown`, `HeldMessageActionToken.date_created`)
- [X] T008 Add the `HeldMessageReviewerNotificationState` model to zerver/models/held_messages.py per data-model.md §7 (`HeldMessageReviewerNotificationState.user_profile`, `HeldMessageReviewerNotificationState.last_digest_sent_at`, `HeldMessageReviewerNotificationState.last_push_sent_at`, `HeldMessageReviewerNotificationState.last_notified_max_held_message_id`)
- [X] T009 Export the new models and enums from zerver/models/__init__.py
- [X] T010 [P] Add the review columns to `Stream` in zerver/models/streams.py per data-model.md §1 (`Stream.message_review_policy`, `Stream.can_review_messages_group`, `Stream.can_skip_message_review_group`, `Stream.message_review_trusted_senders_group`, `Stream.message_review_classifier_mode`, `Stream.message_review_classifier_url`), add them to `API_FIELDS`, and register the two group settings in `stream_permission_group_settings` (and **not** in the `..._requiring_content_access` / `..._granting_metadata_access` lists)
- [X] T011 [P] Add `Realm.message_review_classifier_url` to zerver/models/realms.py per data-model.md §2 and to `Realm.property_types`
- [X] T012 [P] Add `UserBaseSettings.enable_message_review_emails` and `UserBaseSettings.enable_message_review_push_notifications` to zerver/models/users.py per data-model.md §3 and to `notification_setting_types`
- [X] T013 [P] Add `Attachment.held_messages` (data-model.md §8 `Attachment.held_messages`) to zerver/models/messages.py and make `Attachment.is_claimed()` also check `held_messages`
- [X] T014 [P] Add `HELD_MESSAGE_APPROVED = 1101`, `HELD_MESSAGE_REJECTED = 1102`, `HELD_MESSAGE_EXPIRED = 1103` and `HELD_MESSAGE_WITHDRAWN = 1104` to `AuditLogEventType` in zerver/models/realm_audit_logs.py (data-model.md §9)
- [X] T015 Add the `"channel_administrators"` default-group sentinel next to `"channel_creator"` in zerver/lib/streams.py. It resolves to the value chosen for `can_administer_channel_group` at channel creation and is the default of data-model.md `Stream.can_review_messages_group` (research R-16). Cover it in zerver/tests/test_subs.py

### Migrations (each in its own commit, `docs/subsystems/schema-migrations.md`)

- [X] T016 Create zerver/migrations/0819_heldmessage_and_related.py for the four new tables plus the `zerver_attachment_held_messages` M2M (T005–T008, T013), with the partial indexes from data-model.md §4
- [X] T017 Create zerver/migrations/0820_stream_message_review_settings.py, which adds the `Stream` columns from T010 with the two group FKs nullable
- [X] T018 Create zerver/migrations/0821_set_default_message_review_groups.py, a batched data migration that sets data-model.md `Stream.can_review_messages_group` to a copy of each channel's `can_administer_channel_group` value and `Stream.can_skip_message_review_group` to the realm's Nobody system group, following migrations `0764`–`0766`
- [X] T019 Create zerver/migrations/0822_alter_stream_message_review_groups.py, which makes the two group FKs non-null
- [X] T020 Create zerver/migrations/0823_message_review_user_settings.py for `Realm.message_review_classifier_url` and the `UserBaseSettings` fields on `UserProfile` and `RealmUserDefault` (T011, T012)

### Export, import, deletion (D-T3)

- [X] T021 Add `zerver_heldmessage`, `zerver_heldmessageevent` and `zerver_attachment_held_messages` to realm export in zerver/lib/export.py, modeled on `zerver_scheduledmessage`. Add `zerver_heldmessageactiontoken` and `zerver_heldmessagereviewernotificationstate` to `NON_EXPORTED_TABLES`. Include the sender's own held messages in `export_single_user` (research R-21, FR-043)
- [X] T022 Import the new tables with id remapping for `sender`, `stream`, `recipient`, `claimed_by`, `resolved_by`, `delivered_message`, `HeldMessageEvent.acting_user` and the attachment M2M in zerver/lib/import_realm.py (research R-21)
- [X] T023 Add export/import round-trip tests for held messages and their events in zerver/tests/test_import_export.py

### Single access-control source (D-T4, plan gate G3)

- [X] T024 Implement `get_reviewed_stream_ids(user)` and `get_held_message_viewer_ids(held_message)` in zerver/lib/message_review.py exactly per research R-04 (sender; active recursive members of the channel's **current** `can_review_messages_group` with `user_has_content_access`; the current claimer while their claim is valid and they have content access)
- [X] T025 Implement `access_held_message_for_review(user, held_message_id, *, for_update=False)` and `access_held_message_as_sender(user, held_message_id, *, for_update=False)` in zerver/lib/message_review.py. They raise `Invalid held message ID` for anyone not entitled, so existence is never revealed (contracts/rest-api.md `GET /held_messages/{id}`)
- [X] T026 Add `HELD_MESSAGE_LIMIT_REACHED`, `HELD_MESSAGE_NOT_PENDING`, `HELD_MESSAGE_VERSION_MISMATCH`, `HELD_MESSAGE_ALREADY_CLAIMED` and `HELD_MESSAGE_SENDER_CANNOT_POST` to `ErrorCode` in zerver/lib/exceptions.py, with `JsonableError` subclasses carrying the extra fields listed in contracts/rest-api.md
- [X] T027 Write tests for T024–T025 in zerver/tests/test_message_review.py: review-group members with and without content access (private channel, guest, unsubscribed), nested groups, deactivated users, claimer access, and a non-entitled user getting the same error as for a nonexistent id
- [X] T028 Run `./tools/test-migrations` and `./tools/test-backend zerver.tests.test_message_review zerver.tests.test_import_export zerver.tests.test_subs` to confirm Phase 2 leaves the tree green

**Checkpoint**: Foundation ready. Models exist, flag is readable, access is defined in one place.

---

## Phase 3: User Story 9 - Channel administrator configures review (Priority: P1, configuration for Story 1)

**Goal**: Channel and organization administrators can view and change review settings through the API and web UI, with validation and audit logging.

**Independent Test**: Change each review setting as a channel administrator and as an organization administrator, verify a non-administrator is refused, verify each change is audit-logged with old and new values, and verify turning review on with no usable reviewer is refused.

### Tests for User Story 9

- [X] T029 [P] [US9] Write zerver/tests/test_message_review_settings.py covering US9 acceptance scenarios 1–5: channel admin vs. realm admin vs. member permissions; data-model.md validation rules V-S1 (review group Nobody, or no member with content access, while policy ≠ off; turning policy on while group unusable), V-S2 (classifier URL and mode=custom are realm-admin only, inherit/off allowed for channel admins), V-S3 (skip-review group permission for non-admins, anonymous group refusal), V-S4 (audit rows with old and new values); and the URL being `null` for non-admins in stream objects and events
- [X] T030 [P] [US9] Add `test_events.py` cases in zerver/tests/test_events.py for `stream`/`update` with each new property and for `realm`/`update_dict` with `message_review_classifier_url` / `message_review_classifier_configured`, and `user_settings`/`update` for the two notification settings

### Implementation for User Story 9

- [X] T031 [US9] Implement `do_change_stream_message_review_settings(stream, *, acting_user, policy=..., classifier_mode=..., classifier_url=...)` in a new zerver/actions/message_review.py. It enforces V-S1 and V-S2 for data-model.md `Stream.message_review_policy`, `Stream.message_review_classifier_mode` and `Stream.message_review_classifier_url` (URL validated with `check_url`, `http`/`https` only; task-specific addition: it is required when mode is custom and cleared to `NULL` otherwise). It writes `CHANNEL_PROPERTY_CHANGED` audit rows and sends `stream`/`update` events, with `value: null` for the URL to non-admins (contracts/events.md)
- [X] T032 [US9] Hook V-S1 (for data-model.md `Stream.can_review_messages_group`) and V-S3 (for data-model.md `Stream.can_skip_message_review_group`) into the group-setting change path `do_change_stream_group_based_setting` in zerver/actions/streams.py, reusing the `zerver/lib/user_groups.py` permission helpers for "may add members"
- [X] T033 [US9] Accept `message_review_policy`, `can_review_messages_group`, `can_skip_message_review_group`, `message_review_classifier_mode` and `message_review_classifier_url` in `update_stream_backend` and in channel creation (`add_subscriptions_backend`) in zerver/views/streams.py, plus creation-time validation in zerver/lib/streams.py (contracts/rest-api.md `PATCH /streams/{stream_id}`)
- [X] T034 [US9] Make the stream API dict builders in zerver/lib/streams.py (and the subscription dict builders in zerver/lib/subscription_info.py if they build stream fields separately) include the new fields, sending data-model.md `Stream.message_review_classifier_url` only to realm admins and `null` to everyone else
- [X] T035 [US9] Wire data-model.md `Realm.message_review_classifier_url` through `PATCH /realm` in zerver/views/realm.py and `do_set_realm_property` in zerver/actions/realm_settings.py (realm admin only, `check_url` validated, `REALM_PROPERTY_CHANGED` audit). Send `realm`/`update_dict` with the URL to admins and `message_review_classifier_configured` to everyone
- [X] T036 [US9] Add `realm_message_review_enabled`, `realm_message_review_classifier_url` (admins only) and `realm_message_review_classifier_configured` to `fetch_initial_state_data`, and their `apply_event` handling, in zerver/lib/events.py (contracts/rest-api.md "/register additions")
- [X] T037 [US9] Update event schemas in zerver/lib/event_types.py for the new stream properties, realm keys and user settings
- [X] T038 [US9] Document the new stream fields, `PATCH /streams/{stream_id}` and channel-creation parameters, `PATCH /realm` parameter, `/register` keys, events and the two user settings in zerver/openapi/zulip.yaml, each with `**Changes**: New in Zulip 12.0 (feature level 527).` Create the feature-level 527 entry in api_docs/changelog.md and bump `API_FEATURE_LEVEL` in version.py (D-T6, `.claude/rules/api-changelog.md`)
- [X] T039 [P] [US9] Add the new stream fields to the zod schemas in web/src/stream_types.ts and the realm keys to web/src/state_data.ts
- [X] T040 [US9] Add a "Message review" subsection to *Channel settings → Permissions*: policy dropdown, two group pickers built with web/src/group_setting_pill.ts, classifier mode dropdown, and a URL input that is shown and editable only for realm admins. Files: web/templates/stream_settings/ (new partial plus the permissions template), web/src/stream_edit.ts, web/src/stream_settings_ui.ts and web/src/stream_settings_components.ts (or the module that owns channel permission settings). Hide it when `realm_message_review_enabled` is false
- [X] T041 [US9] Add the organization default classifier URL field (admin only, no Test button yet) to *Organization settings → Organization permissions* in web/templates/settings/organization_permissions_admin.hbs and web/src/settings_org.ts
- [X] T042 [US9] Handle the new `stream`/`update` properties and realm `update_dict` keys in web/src/server_events_dispatch.js and web/src/stream_events.ts, so open settings panels update live
- [X] T043 [P] [US9] Add node tests for the new stream fields and event handling in web/tests/stream_events.test.cjs (or the existing stream settings test module)

**Checkpoint**: Review settings can be configured and audited. Nothing is held yet.

---

## Phase 4: User Story 1 - Hold messages from new members and approve them from the queue (Priority: P1) 🎯 MVP

**Goal**: Messages matching a channel's review policy are held, visible only to the sender and entitled reviewers, and delivered on approval with the original sender and send time.

**Independent Test**: Turn on review for one channel, send as a new member, confirm no other subscriber can see the message in any view or count, approve it as a reviewer, and confirm normal delivery.

### Tests for User Story 1

- [X] T044 [P] [US1] Add hold-rule tests to zerver/tests/test_message_review.py: each policy value of data-model.md `Stream.message_review_policy` against guests, new members (`waiting_period_threshold`), old members, moderators, admins and owners; skip-review group members; bots using their owner, and ownerless bots never held; DMs never held; `internal_send_*` never held; email-gateway sends held; feature flag off ⇒ never held (US1-1, US1-2, US1-5, US1-6, FR-002, FR-004, FR-005, FR-008, FR-045)
- [X] T045 [P] [US1] Add send-path tests to zerver/tests/test_message_send.py: held response `{"held_message_id": N}` without `id`; existing send errors take precedence over holding; `HELD_MESSAGE_LIMIT_REACHED` once the limit of data-model.md V-H2 is reached; content and topic validated as for messages (data-model.md V-H1)
- [X] T046 [US1] Add visibility tests to zerver/tests/test_message_review.py: a held message never appears for a non-entitled user in `GET /messages` (all narrows, search), unread counts, `UserMessage`, or events; `GET /held_messages?as=sender`/`?as=reviewer` and `GET /held_messages/{id}` return the right items oldest first (US1-1, US1-3, FR-010, FR-017)
- [X] T047 [US1] Add approve tests to zerver/tests/test_message_review.py: delivered with original sender, `sending_client` and `date_sent`; `HeldMessage.delivered_message` set; removed from queues; mentions notify only on approval; version mismatch refused with `current_version`; concurrent approve ⇒ exactly one delivery; sender deactivated / unsubscribed from private channel / lost `can_send_message_group` / channel archived ⇒ `HELD_MESSAGE_SENDER_CANNOT_POST` and item rejected with `via=system`; `HELD_MESSAGE_APPROVED` audit row (US1-4, FR-016, FR-020, FR-024, FR-028, edge case "Sender loses permission")
- [X] T048 [P] [US1] Add `check_held_messages_add`, `check_held_messages_remove` and `check_held_message_counts_update` cases in zerver/tests/test_events.py for hold and approve, asserting sender-shaped vs. reviewer-shaped payloads and recipient lists
- [X] T049 [P] [US1] Add held-message attachment access tests to zerver/tests/test_attachments.py: the sender and entitled reviewers can fetch; other users get 403/404; after approval normal message rules apply (research R-19)

### Implementation for User Story 1

- [X] T050 [US1] Implement `should_hold_message(sender, stream)` in zerver/lib/message_review.py per research R-02 exemptions, using data-model.md `Stream.message_review_policy` and `Stream.can_skip_message_review_group`, `bot_owner` for bots, and `Realm.waiting_period_threshold` for "new member"
- [X] T051 [US1] Add `hold_for_review: bool` to `SendMessageRequest` and call `should_hold_message` as the last step of `check_message` in zerver/actions/message_send.py, after every existing validation and rendering. Never set it for `internal_send_*` paths (research R-02, FR-008)
- [X] T052 [US1] Implement `do_hold_message(send_request)` in zerver/actions/message_review.py. It locks the sender's `UserProfile` row and enforces data-model.md V-H2 (`MAX_PENDING_HELD_MESSAGES_PER_USER`), creates the `HeldMessage` with the fields of data-model.md §4 (`HeldMessage.subject`, `HeldMessage.content`, `HeldMessage.rendered_content`, `HeldMessage.date_sent`, `HeldMessage.version` = 1, `HeldMessage.state` = pending), claims attachments via `do_claim_attachments` against data-model.md `Attachment.held_messages`, records a `created` `HeldMessageEvent`, and sends `held_messages`/`add` (sender-shaped and reviewer-shaped, to disjoint lists) and `held_message_counts`/`update` via `send_event_on_commit` (contracts/events.md)
- [X] T053 [US1] Route held send requests to `do_hold_message` in `check_send_message` (zerver/actions/message_send.py) and return `{"held_message_id": N}` without `id` from `send_message_backend` in zerver/views/message_send.py (research R-03, FR-009). Make sure the email gateway path (zerver/lib/email_mirror.py) handles a held result without error
- [X] T054 [US1] Generalize `do_claim_attachments` in zerver/actions/uploads.py to accept a `HeldMessage` (as it already accepts `ScheduledMessage`)
- [X] T055 [US1] Implement held-message API dict builders in zerver/lib/message_review.py: the reviewer shape and the sender shape (no `classifier`, no `can_approve_and_trust`, `claim` reduced to `{"claimed": true}`), plus the `HeldMessageEvent` history shape (contracts/rest-api.md "Shared object HeldMessage")
- [X] T056 [US1] Implement `get_held_message_counts_for_user(user)` and `send_held_message_counts_update(stream_ids)` in zerver/lib/message_review.py, using the `pending_by_stream` index (contracts/events.md `held_message_counts`)
- [X] T057 [US1] Implement `do_approve_held_message(held_message_id, *, acting_user, version, via)` in zerver/actions/message_review.py. Use `transaction.atomic(durable=True)` + `select_for_update`, check `state == pending` and version (data-model.md V-H3). Re-run `check_message` for the sender with `date_sent_override` (T003) and the original `sending_client`, then call `do_send_messages`. On a permission failure, transition to rejected with `via=system` and the reason "The sender can no longer post to this channel." and raise `HELD_MESSAGE_SENDER_CANNOT_POST`. On success set data-model.md `HeldMessage.state`, `HeldMessage.resolved_at`, `HeldMessage.resolved_by`, `HeldMessage.resolved_via`, `HeldMessage.delivered_message`, purge content (`HeldMessage.content_purged_at`), remove attachment links, record an `approved` event and a `HELD_MESSAGE_APPROVED` audit row, and send `held_messages`/`remove` (to viewers computed before the transition, sender copy with `final_state` and `message_id`) and the counts update (research R-05, R-06, data-model.md state transitions)
- [X] T058 [US1] Add `GET /held_messages` (`as`, `anchor_held_message_id`, `num`), `GET /held_messages/{held_message_id}` (with `history` for reviewers) and `POST /held_messages/{held_message_id}/resolve` (only `action=approve` here; the caller must be in the review group, the item unclaimed or claimed by them) in a new zerver/views/message_review.py, returning "Message review is not enabled." for disabled realms except `as=sender` (contracts/rest-api.md)
- [X] T059 [US1] Register the routes from T058 in zproject/urls.py
- [X] T060 [US1] Add `held_messages` (the sender's pending items) and `held_message_counts` to `fetch_initial_state_data`, and `apply_event` handling for `held_messages` and `held_message_counts`, in zerver/lib/events.py. Add their schemas to zerver/lib/event_types.py
- [X] T061 [US1] Add a held-message branch to `validate_attachment_request` in zerver/lib/attachments.py, after the existing message checks. It grants access when the attachment is linked to a pending held message and the requester is in `get_held_message_viewer_ids` (research R-19)
- [X] T062 [US1] Document the changed `POST /messages` response, `HELD_MESSAGE_LIMIT_REACHED`, the three new endpoints, the HeldMessage object, the `held_messages` and `held_message_counts` events and the `/register` keys in zerver/openapi/zulip.yaml, and extend the feature-level 527 entry in api_docs/changelog.md
- [X] T063 [P] [US1] Create web/src/held_messages.ts: the sender's held items from `/register` and events, and the "was not approved"/"approved" handling from `remove` events
- [X] T064 [P] [US1] Create web/src/held_messages_review.ts: per-channel counts from `held_message_counts`, `get_reviewed_stream_ids()`, total unclaimed count, and lazy queue fetching
- [X] T065 [US1] Add `stream_data.user_would_be_held(stream_id)` in web/src/stream_data.ts, a client-side hint computed from role, `date_joined`, `realm_waiting_period_threshold`, the stream's policy and skip-review group membership (data-model.md §10 "Would-be-held"). In web/src/echo.ts, skip local echo when it is true, and when a send response contains `held_message_id`, remove any local echo and add the held item through `held_messages.ts` (research R-12)
- [X] T066 [US1] Create web/src/held_messages_feed_ui.ts and web/templates/held_message_row.hbs, modeled on web/src/scheduled_messages_feed_ui.ts. They render the sender's held messages below the feed for the current channel/topic, labeled *Waiting for review*, plus a compact "You have N messages waiting for review in #channel" indicator in other narrows
- [X] T067 [US1] Create web/src/review_queue_overlay_ui.ts and web/templates/review_queue_overlay.hbs / web/templates/review_queue_item.hbs, modeled on web/src/scheduled_messages_overlay_ui.ts. List items oldest first with channel, topic, sender, send time, rendered content with attachments, claim state and history; keyboard selection; an **Approve** button on each row that posts `/resolve` with the shown `version` and shows the current version on `HELD_MESSAGE_VERSION_MISMATCH` (SC-009, R-13)
- [X] T068 [US1] Add the `#review-queue` and `#review-queue/{held_message_id}` routes in web/src/hash_util.ts and web/src/hashchange.ts, and initialization in web/src/ui_init.js
- [X] T069 [US1] Add the **Review queue** entry with a live unclaimed-count badge to web/src/left_sidebar_navigation_area.ts and its template. Show it only when `held_messages_review.get_reviewed_stream_ids()` is non-empty (FR-034, D-T5)
- [X] T070 [US1] Handle `held_messages` and `held_message_counts` events in web/src/server_events_dispatch.js
- [X] T071 [P] [US1] Add web/styles/review_queue.css and held-row styles (following web/styles/scheduled_messages.css), working in light and dark themes and at narrow widths
- [X] T072 [P] [US1] Add node tests: web/tests/held_messages.test.cjs, web/tests/held_messages_review.test.cjs, held-response cases in web/tests/echo.test.cjs, and the sidebar entry in web/tests/left_sidebar_navigation_area.test.cjs

**Checkpoint**: Hold → queue → approve works end to end (quickstart S1).

---

## Phase 5: User Story 2 - Reject a message so no one else ever sees it (Priority: P1)

**Goal**: Reviewers can reject with a reason, unresolved items expire after 14 days, rejected/expired content is purged after 30 days, and no non-entitled user ever learns the content.

**Independent Test**: Hold a message, reject it with a reason, and verify the sender sees the reason and that no other non-reviewer received any event, notification, email, push or search result with its content at any point.

### Tests for User Story 2

- [X] T073 [P] [US2] Write the SC-002 leak test in zerver/tests/test_message_review.py exactly as specified in quickstart.md "Leak tests": a held message with `@**all**`, a user mention, a group mention and an alert word; for every non-entitled user, assert no `GET /messages` hit (including search), no `message`/`held_messages`/`held_message_counts` event with content, no missed-message email, digest entry or push enqueued, no `UserMessage` row, and 403/404 on the attachment. Repeat after reject, withdraw (once US3 lands, add it then) and expire; after approve, assert notifications fire exactly once (US2-2, FR-010, FR-016)
- [X] T074 [US2] Add reject tests to zerver/tests/test_message_review.py: sender's `remove` event carries `final_state: "rejected"` and the reason; reason over the data-model.md `HeldMessage.resolution_reason` limit refused; `HELD_MESSAGE_REJECTED` audit row; realm admins can read the item during retention; concurrent approve/reject ⇒ one winner (US2-1, FR-025, FR-028)
- [X] T075 [P] [US2] Write zerver/tests/test_process_held_messages.py for the sweeper with mocked time: expiry at 14 days with reason "Expired" and `HELD_MESSAGE_EXPIRED` audit row (US2-4); purge of rejected/expired content after 30 days (content cleared, tokens and attachment links deleted, audit row kept) (US2-3); approved/withdrawn items untouched by purge
- [X] T076 [P] [US2] Extend zerver/tests/test_delete_unclaimed_attachments.py so files referenced only by a rejected-and-purged or expired-and-purged held message are cleaned up, and files of a pending held message are kept

### Implementation for User Story 2

- [X] T077 [US2] Implement `do_reject_held_message(held_message_id, *, acting_user, version, reason, via)` in zerver/actions/message_review.py with the same lock/version/state checks as approve. Set data-model.md `HeldMessage.resolution_reason` (task-specific narrowing: `None` when no reason is given), record a `rejected` event and a `HELD_MESSAGE_REJECTED` audit row, keep content for retention, and send `remove` events (sender copy with `final_state` and `reason`) and the counts update
- [X] T078 [US2] Accept `action=reject` with optional `reason` in `POST /held_messages/{held_message_id}/resolve` in zerver/views/message_review.py, and let realm admins read rejected/expired items via `GET /held_messages/{id}` during retention (research R-04)
- [X] T079 [US2] Implement `do_expire_held_message(held_message)` in zerver/actions/message_review.py: `state=expired`, `via=system`, reason "Expired", `expired` history event, `HELD_MESSAGE_EXPIRED` audit row, `remove` events (FR-027)
- [X] T080 [US2] Implement `purge_held_message_content(held_message)` in zerver/actions/message_review.py. It clears data-model.md `HeldMessage.content` and `HeldMessage.rendered_content`, sets `HeldMessage.content_purged_at`, deletes `HeldMessageActionToken` rows and removes `Attachment.held_messages` links. Use it in approve (T057) too, so one function owns purging (research R-18, R-19)
- [X] T081 [US2] Implement `process_held_messages_tick(now)` in zerver/actions/message_review.py with expiry (`pending_by_time` index) and the 30-day purge (`purge` index). Later stories add their steps to this function
- [X] T082 [US2] Create zerver/management/commands/process_held_messages.py, a supervisor loop modeled on `deliver_scheduled_messages` that runs `process_held_messages_tick` every minute, with `--once` for testing
- [X] T083 [P] [US2] Add a `zulip_process_held_messages` program to puppet/zulip/templates/supervisor/zulip-once.conf.template.erb, its log to puppet/zulip/templates/logrotate/zulip.template.erb, and the process pattern to puppet/kandra/files/process_exporter.yaml
- [X] T084 [US2] Add the sender rejection/expiry email `held_message_resolved` (`.subject.txt`, `.html`, `.txt`) in templates/zerver/emails/, sent from `do_reject_held_message` / `do_expire_held_message` only when the sender is offline, following `missed_message.*` (research R-17)
- [X] T085 [US2] Show the "Your message to #channel was not approved" notice with the reason (or "Expired") in web/src/held_messages.ts / web/src/held_messages_feed_ui.ts when a sender `remove` event with `final_state` arrives
- [X] T086 [US2] Add **Reject** with a reason modal (web/src/dialog_widget.ts, new template web/templates/review_queue_reject_modal.hbs) to web/src/review_queue_overlay_ui.ts
- [X] T087 [US2] Document `action=reject`, `reason` and the realm-admin retention read in zerver/openapi/zulip.yaml and extend api_docs/changelog.md
- [X] T088 [P] [US2] Add node tests for the rejection notice in web/tests/held_messages.test.cjs

**Checkpoint**: MVP complete (US9 + US1 + US2, all P1). The core promise (SC-002, SC-003) is tested.

---

## Phase 6: User Story 3 - Sender edits or withdraws a waiting message (Priority: P2)

**Goal**: Senders can edit (new version, live in queues) or withdraw a pending message, see *In review* when claimed, and get one "waiting for review" email.

**Independent Test**: Hold a message, edit its content, topic and attachments, and verify the queue shows the latest version live. Withdraw another held message and verify it disappears everywhere.

### Tests for User Story 3

- [X] T089 [P] [US3] Add tests to zerver/tests/test_message_review.py: `PATCH /held_messages/{id}` increments data-model.md `HeldMessage.version`, updates `HeldMessage.last_edit_time`, re-renders, re-claims attachments, records `edited` history, and sends `update` events; only the sender may edit; editing a non-pending item ⇒ `HELD_MESSAGE_NOT_PENDING`; approve with the old version after an edit ⇒ `HELD_MESSAGE_VERSION_MISMATCH` (US3-1, US3-4, US3-6)
- [X] T090 [US3] Add withdraw tests to zerver/tests/test_message_review.py (content purged immediately, `HELD_MESSAGE_WITHDRAWN` audit row, `remove` events, only the sender may withdraw) and add the withdraw case to the leak test from T073 (US3-2, FR-013)
- [X] T091 [P] [US3] Add sweeper tests to zerver/tests/test_process_held_messages.py: exactly one waiting email per held message after 15 minutes when the sender is offline (presence), none when online or no longer pending, with **View** and **Withdraw** buttons only (US3-5, FR-014)
- [X] T092 [P] [US3] Add `check_held_messages_update` cases for edits in zerver/tests/test_events.py

### Implementation for User Story 3

- [X] T093 [US3] Implement `do_edit_held_message(held_message, *, content, topic)` in zerver/actions/message_review.py. Validate per data-model.md V-H1 (`HeldMessage.content`, `HeldMessage.subject`), re-render as the sender, increment `HeldMessage.version`, update `has_attachment` and attachment links, record an `edited` event, and send `update` events to viewers
- [X] T094 [US3] Implement `do_withdraw_held_message(held_message, *, acting_user, via)` in zerver/actions/message_review.py: `state=withdrawn`, purge immediately via `purge_held_message_content`, `withdrawn` event, `HELD_MESSAGE_WITHDRAWN` audit row, `remove` events
- [X] T095 [US3] Add `PATCH /held_messages/{held_message_id}` (sender-only content/topic; returns `version`) and `DELETE /held_messages/{held_message_id}` (withdraw) to zerver/views/message_review.py and zproject/urls.py
- [X] T096 [US3] Add the sender waiting-email step to `process_held_messages_tick` in zerver/actions/message_review.py. Use presence as for missed-message emails and set data-model.md `HeldMessage.sender_waiting_email_sent` so the email is sent at most once. Add the email templates `held_message_waiting` (`.subject.txt`, `.html`, `.txt`) in templates/zerver/emails/ with **View**/**Withdraw** buttons that open the conversation in the app (D-T2)
- [X] T097 [US3] Document `PATCH`/`DELETE /held_messages/{id}` and the `held_messages`/`update` event in zerver/openapi/zulip.yaml and extend api_docs/changelog.md
- [X] T098 [US3] Add **Edit** (reusing the existing message edit UI in web/src/message_edit.ts, routed to `PATCH /json/held_messages/{id}`) and **Withdraw** with "Restore to compose box" (`compose_actions.start` plus the draft restore helpers in web/src/drafts.ts) to held rows in web/src/held_messages_feed_ui.ts (research R-12)
- [X] T099 [US3] Show *In review* vs. *Waiting for review* from the sender-shaped `claim` field, updated live from `update` events, in web/src/held_messages_feed_ui.ts and web/templates/held_message_row.hbs (US3-3)
- [X] T100 [US3] Update open review-queue items live on `update` events (new version, content, history) in web/src/review_queue_overlay_ui.ts
- [X] T101 [P] [US3] Add node tests for edit/withdraw state handling in web/tests/held_messages.test.cjs

**Checkpoint**: Senders can fix or withdraw held messages; reviewers never approve an unseen version.

---

## Phase 7: User Story 4 - Team review: claim and hand off (Priority: P2)

**Goal**: Reviewers claim items to avoid duplicate work, claims lapse after 30 minutes, items can be handed off with a note, and up to 50 items can be resolved at once.

**Independent Test**: With two reviewers, have one claim an item and verify the other sees the claimer's name and cannot resolve it. Hand it off and verify it appears claimed by the recipient.

### Tests for User Story 4

- [X] T102 [P] [US4] Add claim/release/hand-off tests to zerver/tests/test_message_review.py: claim conflicts ⇒ `HELD_MESSAGE_ALREADY_CLAIMED` with `claimed_by_user_id`; only the claimer resolves or hands off; claimer or realm admin can release; claim-and-resolve in one step for unclaimed items; hand-off to an ineligible user (no review group anywhere, or no content access to a private channel) refused with the generic error; hand-off note longer than the 1,000-character limit refused; `hand_off_candidates` result; history entries (US4-1, US4-3, US4-4, US4-5, US4-6)
- [X] T103 [P] [US4] Add sweeper lapse tests to zerver/tests/test_process_held_messages.py (claim cleared after 30 minutes, `claim_lapsed` event, `update` events) and access-loss tests (claimer removed from the review group or losing channel access ⇒ claim released, counts updated) (US4-2, edge cases)
- [X] T104 [US4] Add bulk tests to zerver/tests/test_message_review.py: 1–50 items, mixed success / version mismatch / not entitled, per-item results; 51 items refused (US4-7, FR-023)
- [X] T105 [P] [US4] Add `check_held_messages_update` cases for claim, release, lapse and hand-off (including the `add` to the recipient) in zerver/tests/test_events.py

### Implementation for User Story 4

- [X] T106 [US4] Implement `do_claim_held_message`, `do_release_held_message_claim` and `do_hand_off_held_message(held_message_id, *, acting_user, recipient, version, note)` in zerver/actions/message_review.py, setting data-model.md `HeldMessage.claimed_by` and `HeldMessage.claimed_at` under the V-H3 lock, recording `claimed`/`released`/`handed_off` events (with `HeldMessageEvent.extra_data` from/to/note), and sending `update` events plus `add` to a newly entitled recipient (research R-08)
- [X] T107 [US4] Make `do_approve_held_message` and `do_reject_held_message` enforce the claim rules of FR-019: refuse when another user holds a valid claim, and claim-and-resolve when the item is unclaimed. Refresh `claimed_at` on any claimer action. Release a claim whose holder is no longer entitled during access checks (research R-04 lazy release)
- [X] T108 [US4] Implement `get_hand_off_candidate_ids(held_message)` in zerver/lib/message_review.py (active, same realm, non-empty `get_reviewed_stream_ids`, content access to the item's channel; FR-021)
- [X] T109 [US4] Implement `do_bulk_resolve_held_messages(items, *, acting_user, action, reason, via)` in zerver/actions/message_review.py, processing each item in its own transaction through the single-item functions and collecting per-item results (FR-023)
- [X] T110 [US4] Add `POST .../claim`, `POST .../release`, `POST .../hand_off`, `GET .../hand_off_candidates` and `POST /held_messages/bulk_resolve` (with a maximum of 50 enforced in parameter validation) to zerver/views/message_review.py and zproject/urls.py (contracts/rest-api.md)
- [X] T111 [US4] Add the claim-lapse step (`claim_lapsed` event + `update` events) to `process_held_messages_tick` in zerver/actions/message_review.py
- [X] T112 [US4] Implement `release_held_message_claims_for_lost_access(stream_ids)` in zerver/actions/message_review.py and call it, together with `send_held_message_counts_update`, from `do_change_stream_group_based_setting` and `do_change_stream_permission` in zerver/actions/streams.py, from `bulk_remove_subscriptions` in zerver/actions/streams.py, and from user-group membership removal in zerver/actions/user_groups.py (research R-04)
- [X] T113 [US4] Document the claim, release, hand-off, candidates and bulk endpoints and their errors in zerver/openapi/zulip.yaml and extend api_docs/changelog.md
- [X] T114 [US4] Add **Claim**, **Release**, "Claimed by <name>" state, **Hand off** (user pill typeahead in web/src/user_pill.ts limited to `hand_off_candidates`, with a note field) and bulk selection checkboxes with Approve/Reject for up to 50 items and a per-item result summary to web/src/review_queue_overlay_ui.ts and its templates
- [X] T115 [P] [US4] Add node tests for claim-state rendering and bulk selection limits in web/tests/held_messages_review.test.cjs

**Checkpoint**: A team of reviewers can share one queue without duplicate work.

---

## Phase 8: User Story 5 - Approve & trust (Priority: P2)

**Goal**: A reviewer can approve a sender and stop future reviews of that sender in the channel without group-management permission, only through the channel's own trusted-senders group (or a group they may already manage).

**Independent Test**: Approve & trust a sender, then send a new message from that sender and verify it is delivered without being held.

### Tests for User Story 5

- [X] T116 [P] [US5] Add tests to zerver/tests/test_message_review.py for US5 scenarios 1–5: first use creates "<channel name> trusted senders" (name collision suffix, length truncation) managed by the channel's administrators, set as skip-review group, sender added, with `USER_GROUP_CREATED`, `CHANNEL_GROUP_BASED_SETTING_CHANGED` and `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` audit rows attributed to the reviewer; later uses add to the existing group; system group ⇒ not offered and refused; other named group ⇒ only for reviewers with `can_add_members_group`; hand-off-only holder ⇒ refused; `can_approve_and_trust` in the reviewer-shaped object; the next send by the trusted sender is delivered

### Implementation for User Story 5

- [X] T117 [US5] Implement `can_approve_and_trust(user, held_message)` in zerver/lib/message_review.py per research R-09's offer rule, reading data-model.md `Stream.can_skip_message_review_group` and `Stream.message_review_trusted_senders_group`, and include its result in the reviewer-shaped dict (T055)
- [X] T118 [US5] Implement `create_trusted_senders_group_for_channel(stream, *, acting_user)` in zerver/lib/user_groups.py (or zerver/actions/user_groups.py next to group creation). It creates the `NamedUserGroup` with `can_manage_group`, `can_add_members_group` and `can_remove_members_group` copied from the channel's `can_administer_channel_group` (anonymous groups cloned), sets data-model.md `Stream.message_review_trusted_senders_group`, and sets `Stream.can_skip_message_review_group` through `do_change_stream_group_based_setting` with the reviewer as actor (research R-09)
- [X] T119 [US5] Support `action=approve_and_trust` in `do_approve_held_message` (zerver/actions/message_review.py) and the `/resolve` view. After delivery, add the sender through `bulk_add_members_to_user_groups(..., acting_user=reviewer)` and record `trusted: true` in the `approved` event and audit `extra_data` (data-model.md §9). Send the `stream`/`update` event for `message_review_trusted_senders_group_id`
- [X] T120 [US5] Document `approve_and_trust`, `can_approve_and_trust` and `message_review_trusted_senders_group_id` in zerver/openapi/zulip.yaml and extend api_docs/changelog.md
- [X] T121 [US5] Show an **Approve & trust** button only when the item's `can_approve_and_trust` is true, in web/src/review_queue_overlay_ui.ts and web/templates/review_queue_item.hbs
- [X] T122 [US5] Update `stream_data.user_would_be_held` in web/src/stream_data.ts to account for the trusted-senders group change, with a case in web/tests/echo.test.cjs or the stream_data tests

**Checkpoint**: Trusted senders stop being reviewed without an administrator.

---

## Phase 9: User Story 8 - Reviewer notifications (Priority: P3; ordered before US6 per D-T1)

**Goal**: Reviewers get notification settings, a throttled email digest and count-only mobile pushes while unclaimed items wait. (The live sidebar badge shipped with US1, D-T5.)

**Independent Test**: Hold messages in a channel and verify the badge count updates in real time, a push with counts and channel names is sent, and the digest email is sent no more than once per 10 minutes per reviewer.

### Tests for User Story 8

- [X] T123 [P] [US8] Add sweeper tests to zerver/tests/test_process_held_messages.py: digest at most once per 10 minutes per reviewer, only when new unclaimed items exist since the last notice, listing each item with content as of the email and an **Open** button; none when `enable_message_review_emails` is off (US8-2, US8-3, FR-035)
- [X] T124 [P] [US8] Add tests to zerver/tests/test_push_notifications.py (and zerver/tests/test_e2ee_push_notifications.py for the E2EE path) asserting the `held_messages_summary` payload has only realm, user and per-channel counts and channel names (no topic, sender or content), and none when `enable_message_review_push_notifications` is off

### Implementation for User Story 8

- [X] T125 [US8] Add the reviewer digest step to `process_held_messages_tick` in zerver/actions/message_review.py, throttled by data-model.md `HeldMessageReviewerNotificationState.last_digest_sent_at` and `HeldMessageReviewerNotificationState.last_notified_max_held_message_id`, honoring `UserBaseSettings.enable_message_review_emails`
- [X] T126 [US8] Add the email templates `held_message_reviewer_digest` (`.subject.txt`, `.html`, `.txt`) in templates/zerver/emails/, listing channel, topic, sender and content as of the email for each waiting message, with an **Open** button to `#review-queue/{held_message_id}` (D-T2)
- [X] T127 [US8] Add a `held_messages_summary` push payload builder and sender to zerver/lib/push_notifications.py for both the legacy and E2EE paths, called from the sweeper when a reviewer's unclaimed count goes up and they are offline. Throttle it by data-model.md `HeldMessageReviewerNotificationState.last_push_sent_at` and honor `UserBaseSettings.enable_message_review_push_notifications` (research R-17)
- [X] T128 [US8] Add a "Message review" section with the two checkboxes to the notifications settings in web/src/settings_notifications.ts and its template (web/templates/settings/notification_settings.hbs or the module that renders it), and to `realm_user_settings_defaults`. Show it only to users who review at least one channel (FR-034)
- [X] T129 [US8] Document the push payload in zerver/openapi/zulip.yaml (or the push notification payload docs the mobile app uses) and extend api_docs/changelog.md
- [X] T130 [P] [US8] Add node tests for the settings section visibility in web/tests/ (the settings_notifications test module, or a new one)

**Checkpoint**: Reviewers learn about waiting items without watching the app.

---

## Phase 10: User Story 6 - One-click actions from email (Priority: P2)

**Goal**: Email recipients can act from email without signing in, safely: per-recipient, per-role tokens, a read-only GET, a confirming POST and a re-check at confirmation.

**Independent Test**: Trigger a reviewer email, open an Approve link in a signed-out browser, confirm, and verify the message is delivered and the audit log attributes the action to the email's recipient "via email".

### Tests for User Story 6

- [X] T131 [P] [US6] Write zerver/tests/test_message_review_email_links.py covering US6 scenarios 1–7 and contracts/one-click-links.md: GET never changes state (also with `?action=approve`); unknown key or wrong realm ⇒ generic invalid page; POST approve/reject with the right version acts and records `via=email` with the token's user as actor; a stale version shows the "changed" page; a second reviewer sees "Already approved by <name> at <time>"; a deactivated or no-longer-entitled reviewer is refused; a sender token with `action=approve`/`reject`/`approve_and_trust` is refused; tokens stop working when the item is not pending; response headers `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`; IP rate limiting
- [X] T132 [P] [US6] Extend the email tests in zerver/tests/test_process_held_messages.py: the digest has per-recipient **Approve**/**Reject** token links, and the sender waiting email has **View**/**Withdraw** token links, each token bound to recipient, role and version shown

### Implementation for User Story 6

- [X] T133 [US6] Implement `create_held_message_action_token(held_message, user, role)` in zerver/lib/message_review.py. It generates data-model.md `HeldMessageActionToken.key` from `secrets.token_bytes(20)` encoded as lowercase base32 and records `HeldMessageActionToken.version_shown` (research R-18)
- [X] T134 [US6] Implement `get_allowed_token_actions(token)` in zerver/lib/message_review.py, computed at confirmation time from data-model.md `HeldMessageActionToken.role` and the current entitlement (`get_held_message_viewer_ids`, `can_approve_and_trust`). The sender role allows only view/withdraw and only when the token's user is the sender (spec deviation 2)
- [X] T135 [US6] Add `GET /review/{key}` (read-only landing page; optional `action` preselects) and `POST /review/{key}` (CSRF-protected; performs `action` against `version` by calling `do_approve_held_message` / `do_reject_held_message` / `do_withdraw_held_message` with `acting_user=token.user` and `via=EMAIL`) to zerver/views/message_review.py, with the response headers and IP rate limiting from contracts/one-click-links.md
- [X] T136 [US6] Register `/review/<key>` in zproject/urls.py outside the authenticated `/json` and `/api` routes, on the realm subdomain
- [X] T137 [US6] Create templates/zerver/message_review_action.html covering every landing-page state in contracts/one-click-links.md (invalid; final state without content; no longer entitled; pending; pending and changed), with attachments shown as file names and links only and a `noindex` robots meta tag
- [X] T138 [US6] Add **Approve**/**Reject** token links to the reviewer digest (T126) and switch the sender waiting email's **View**/**Withdraw** buttons (T096) to token links in templates/zerver/emails/ and in the sweeper steps in zerver/actions/message_review.py (D-T2)
- [X] T139 [US6] Add the "Changed your mind?" link on the success page, offered only while the item can still be changed (per contracts/one-click-links.md POST step 5)

**Checkpoint**: Reviewers can approve from their phone without signing in; scanners cannot act.

---

## Phase 11: User Story 7 - Organization classifier decides first (Priority: P3)

**Goal**: An organization-run classifier sees each held version first. Clear approvals and rejections apply automatically, and everything else stays in the human queue. Every request goes through the outgoing proxy.

**Independent Test**: Configure a classifier that returns `approve`, `reject` or `review`; hold messages and verify the outcome; make the classifier time out and verify the item stays in the human queue with the error shown.

### Tests for User Story 7

- [X] T140 [P] [US7] Write zerver/tests/test_message_review_classifier.py with `responses` mocks for each row of the outcome table in contracts/classifier-protocol.md: approve ⇒ delivered `via=classifier`; reject ⇒ rejected and sender notified; review ⇒ pending with reason; stale version ⇒ `classified` event with `stale: true` and not applied; connection error / 5xx ⇒ data-model.md `HeldMessage.classifier_retry_at` set, then one retry; timeout / 4xx / invalid JSON ⇒ no retry, `HeldMessage.classifier_error` set; proxy refusal ⇒ "Address not allowed by this server's outgoing request policy"; classifier verdict applied despite a reviewer claim; request body has exactly the fields in contracts/classifier-protocol.md; channel mode inherit/off/custom resolution (US7-1–US7-5, US7-7)
- [X] T141 [US7] Add tests for `POST /realm/message_review_classifier/test` to zerver/tests/test_message_review_classifier.py: realm admin only; the fixed sample payload; status, elapsed time, `valid_verdict`, body truncated to 2,000 characters; `response_body` null for proxy refusal or connection failure (US7-6, FR-033)

### Implementation for User Story 7

- [X] T142 [US7] Create zerver/lib/message_review_classifier.py: `get_classifier_url_for_stream(stream)` (resolves data-model.md `Stream.message_review_classifier_mode` / `Stream.message_review_classifier_url` / `Realm.message_review_classifier_url`), `build_classifier_payload(held_message)` and the fixed test payload, `call_classifier(url, payload)` via `OutgoingSession(role="message_review_classifier", timeout=10)` with the headers in contracts/classifier-protocol.md, response parsing (data-model.md `HeldMessage.classifier_reason`), and error mapping including Smokescreen refusal detection (research R-11)
- [X] T143 [US7] Create zerver/worker/message_review_classifier.py with `@assign_queue("message_review_classifier")`, modeled on zerver/worker/outgoing_webhooks.py. Consume `{held_message_id, version}`, call the classifier, and hand the result to `do_apply_classifier_result`
- [X] T144 [US7] Register the `message_review_classifier` queue in `$base_queues` in puppet/zulip/manifests/app_frontend_base.pp and anywhere else that lists queues (for example the dev queue list used by `run-dev` and the test that checks worker queues)
- [X] T145 [US7] Implement `do_apply_classifier_result(held_message_id, *, version, verdict, reason, error, retryable)` in zerver/actions/message_review.py. Under the V-H3 lock, apply approve/reject for the current version (`via=classifier`, `resolved_by` null), store data-model.md `HeldMessage.classifier_verdict`, `HeldMessage.classifier_reason`, `HeldMessage.classifier_error`, `HeldMessage.classifier_version` and `HeldMessage.classifier_retry_at` for review/errors, record `classified` events (`stale: true` for superseded versions), and send `update` events
- [X] T146 [US7] Enqueue classification with `queue_event_on_commit` from `do_hold_message` and `do_edit_held_message` when a classifier is in effect for the channel, and add the retry re-enqueue step (`classifier_retry_at <= now`) to `process_held_messages_tick` in zerver/actions/message_review.py
- [X] T147 [US7] Add `POST /realm/message_review_classifier/test` (realm admin only) to zerver/views/message_review.py and zproject/urls.py, returning the shape in contracts/rest-api.md
- [X] T148 [US7] Document the test endpoint and the `classifier` object in zerver/openapi/zulip.yaml, write api_docs/message-review-classifier.md from contracts/classifier-protocol.md, link it from api_docs/sidebar_index.md, and extend api_docs/changelog.md
- [X] T149 [US7] Add the **Test** button and result display (status, time, valid verdict, body) next to the classifier URL inputs in web/src/settings_org.ts and the channel settings module from T040, for realm admins only (FR-006, US9-5)
- [X] T150 [US7] Show the classifier verdict, reason and error on queue items in web/src/review_queue_overlay_ui.ts and web/templates/review_queue_item.hbs

**Checkpoint**: Organizations with a classifier see only the items it is unsure about.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Analytics, documentation, operations notes and final verification

- [X] T151 [P] Add `LoggingCountStat`s `held_messages_created::day` and `held_messages_resolved::day` (subgroup `"<state>:<via>"`) to analytics/lib/counts.py, incremented from `do_hold_message` and the resolve/expire/withdraw actions, with tests in analytics/tests/test_counts.py (FR-042, research R-20)
- [X] T152 [P] Add a median time-to-resolution section, computed from data-model.md `HeldMessage.date_sent` and `HeldMessage.resolved_at`, to the server activity report in corporate/views/installation_activity.py (or corporate/views/realm_activity.py), with a test
- [X] T153 [P] Write starlight_help/src/content/docs/message-review.mdx (configuring review, including the classifier section), following `docs/documentation/helpcenter.md`
- [X] T154 [P] Write starlight_help/src/content/docs/review-messages.mdx (queue, claim, hand off, approve & trust, email links)
- [X] T155 [P] Write starlight_help/src/content/docs/messages-waiting-for-review.mdx (what senders see, editing, withdrawing)
- [X] T156 Add the three articles to the sidebar in starlight_help/astro.config.mjs and cross-link them from starlight_help/src/content/docs/channel-permissions.mdx and starlight_help/src/content/docs/moderating-open-organizations.mdx
- [X] T157 [P] Add a section on where the hold decision happens to docs/subsystems/sending-messages.md (research R-23)
- [X] T158 [P] Document that classifier requests use the outgoing proxy and `[http_proxy] allow_addresses` / `allow_ranges` in the outgoing-proxy section of docs/production/ (for example docs/production/deployment.md), and list the new `process_held_messages` daemon wherever docs/production/ enumerates supervisor processes
- [X] T159 (Optional, may slip after beta per spec Assumptions) Add the "Turn on review for new members in #general?" banner for administrators of new open-sign-up organizations, using the existing navbar alert framework in web/src/navbar_alerts.ts
- [X] T160 Run `./tools/test-backend --coverage` for the new modules (zerver/lib/message_review.py, zerver/lib/message_review_classifier.py, zerver/actions/message_review.py, zerver/views/message_review.py, zerver/worker/message_review_classifier.py, zerver/management/commands/process_held_messages.py) and reach 100% coverage, using the `/fix-backend-coverage` skill if needed
- [X] T161 Run `./tools/lint`, `./tools/test-js-with-node` (with `--coverage`) and `./tools/test-migrations`, and fix all failures
- [X] T162 Run quickstart.md scenarios S1–S7 in the dev environment and record any deviations
- [X] T163 Run quickstart.md S8 with the `/visual-test` skill per `.claude/rules/ui-testing.md`: feed row (waiting, in review), review queue (empty, 1 item, 50+ items, long topic, image attachment), reject modal, hand-off typeahead, channel settings (admin and non-admin), personal settings (reviewer and non-reviewer), landing page in all states, in light and dark themes, narrow width and a long-string language
- [X] T164 Run the `/self-review` skill checklist and confirm that the **(product)** decisions in research.md and the spec's PRD deviations are listed for maintainer and product review (plan gates G2, G5, G10)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** T003 (prep) is independent of the model tasks. Migrations T016–T020 depend on the model tasks T004–T014. T021–T023 depend on T016.
- **US9 (Phase 3)**: Depends on Phase 2.
- **US1 (Phase 4)**: Depends on Phase 2. In tests it can run without US9 by setting stream fields directly. In the product it needs US9 to turn review on.
- **US2 (Phase 5)**: Depends on US1 (it reuses the resolve endpoint, events and queue UI).
- **US3 (Phase 6)**: Depends on US1. It needs US2's sweeper (T081, T082) for the waiting email (T096).
- **US4 (Phase 7)**: Depends on US1. It needs US2's sweeper for lapse (T111).
- **US5 (Phase 8)**: Depends on US1.
- **US8 (Phase 9)**: Depends on US1 and US2's sweeper.
- **US6 (Phase 10)**: Depends on US8 (digest email) and US3 (sender waiting email, withdraw action).
- **US7 (Phase 11)**: Depends on US1 and US3 (versions and re-classification on edit).
- **Polish (Phase 12)**: Depends on the stories being delivered. Help center articles can be drafted once US1/US2 behavior is fixed.

### User Story Dependencies (completion graph)

```text
Setup → Foundational ─┬─► US9 (P1)
                      └─► US1 (P1) ─► US2 (P1) ─┬─► US3 (P2) ─────────────┬─► US6 (P2)
                                     │          ├─► US4 (P2)              │
                                     │          └─► US8 (P3) ─────────────┘
                                     ├─► US5 (P2)
                                     └─► US7 (P3, after US3)
```

### Within Each User Story

- Tests are written first and fail, then the implementation lands in the **same commit** as its tests
- Models → lib helpers → actions → views/routes → events → OpenAPI docs → web app
- Every commit passes `./tools/lint` and the relevant tests (AGENTS.md "Commit Discipline")

### Parallel Opportunities

- Phase 2: T003 (prep) alongside the model work; T010–T014 (different model files)
- US9: T029 and T030 (test files), T039 (web schemas) alongside backend work
- US1: T044, T045, T048, T049 (separate test files), T063/T064 (new web modules), T071/T072
- After US1 and US2: US3, US4, US5 and US8 can proceed in parallel. They all touch zerver/actions/message_review.py and zerver/views/message_review.py, so coordinate merges in those files
- Polish: T151–T158 are independent files

---

## Parallel Example: User Story 1

```bash
# Launch the US1 test tasks together:
Task: "Add hold-rule tests to zerver/tests/test_message_review.py"            # T044
Task: "Add send-path tests to zerver/tests/test_message_send.py"              # T045
Task: "Add held-message attachment access tests to zerver/tests/test_attachments.py"  # T049

# Launch the independent web modules together:
Task: "Create web/src/held_messages.ts"                                       # T063
Task: "Create web/src/held_messages_review.ts"                                # T064
Task: "Add web/styles/review_queue.css and held-row styles"                   # T071
```

## Parallel Example: User Story 2

```bash
Task: "Write the SC-002 leak test in zerver/tests/test_message_review.py"     # T073
Task: "Write zerver/tests/test_process_held_messages.py"                      # T075
Task: "Extend zerver/tests/test_delete_unclaimed_attachments.py"              # T076
Task: "Add zulip_process_held_messages to puppet supervisor/logrotate"        # T083
```

## Parallel Example: User Story 7

```bash
Task: "Write zerver/tests/test_message_review_classifier.py outcome tests"    # T140
Task: "Create zerver/lib/message_review_classifier.py payload/parsing (after T140 is written)"  # T142
Task: "Register the message_review_classifier queue in puppet"                # T144
```

---

## Implementation Strategy

### MVP First (all P1 stories: US9 + US1 + US2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL: blocks all stories)
3. Complete Phase 3 (US9) and Phase 4 (US1)
4. Complete Phase 5 (US2). The spec says rejection "must ship together with approval", so the MVP is not
   releasable to design partners before US2
5. **STOP and VALIDATE**: run quickstart S1, S2 (reject parts) and the SC-002 leak test
6. Enable for design-partner realms via `MESSAGE_REVIEW_LIMIT_TO_REALMS`

### Incremental Delivery

1. Setup + Foundational → foundation ready (no user-visible change; flag-gated)
2. US9 + US1 + US2 → MVP (hold, approve, reject, expiry)
3. US3 → senders can edit/withdraw; waiting email
4. US4 → team review (claims, hand-off, bulk)
5. US5 → Approve & trust
6. US8 → reviewer digests and pushes
7. US6 → one-click email actions
8. US7 → classifier
9. Polish → analytics, help center, docs, full verification

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. Developer A: US9, then US1, then US2 (MVP critical path)
3. After US2: Developer A takes US3 → US6, Developer B takes US4 and US5, Developer C takes US8, then US7
4. A help center writer drafts T153–T155 from spec.md while US3–US7 are in progress

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- data-model.md is the canonical source for field constraints. Tasks cite `Entity.field` rather than restating them
- Every new or changed API surface needs `zerver/openapi/zulip.yaml` docs and an `api_docs/changelog.md` entry in the same commit (`.claude/rules/api-changelog.md`)
- Migrations, access control and unauthenticated links are security-sensitive: a maintainer must review them before merge (plan gate G2)
- Avoid: vague tasks, duplicate access-control logic outside zerver/lib/message_review.py, and cross-story edits that break an earlier story's tests
