# Research: Message Review

**Feature**: `001-message-review` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

There were no `NEEDS CLARIFICATION` markers in the Technical Context. All open technical
choices are resolved below. Nobody was available to answer questions, so each decision was
made from the spec and from reading the existing code. Each one is marked
**(confirm with maintainers)** where AGENTS.md would normally call for a discussion first.

Codebase facts referenced below were verified in this checkout (Zulip 14.0-dev, API feature level 526).

---

## R1. Where held messages live

- **Decision**: Put them in a new `HeldMessage` table, separate from `Message`/`UserMessage`. A held
  message becomes a `Message` only on approval, through `check_message(..., forged=True,
  forged_timestamp=<original send time>)` followed by `do_send_messages`. This is the same path
  `send_scheduled_message` (`zerver/actions/scheduled_messages.py`) uses. `HeldMessage.delivered_message`
  links the two afterwards.
- **Rationale**: FR-010/FR-036/SC-002 require that held content never appears in any read path or
  notification. Every existing read path (narrow/search in `zerver/lib/narrow.py`, unreads,
  `get_recipient_info` notifications, missed-message emails, push, digests, `archive_messages`
  retention, soft-deactivation catch-up, exports) works on `Message`/`UserMessage`. Keeping held
  content out of those tables leaves it out of every read path with no extra filters to get wrong.
  Calling `check_message` again at approval time also re-checks the sender's permission to post
  (FR-025) and runs mention, notification and alert-word processing only on delivery (FR-036, US8).
- **Forged timestamp**: `check_message` already accepts `forged`/`forged_timestamp`. The approve
  path calls it as a privileged internal caller (not through the API's `can_forge_sender` check),
  so the delivered message's `date_sent` is the original send time (US1 AS7). This means the
  delivered message gets a new `id` that is larger than its neighbours while its `date_sent` is
  older. Zulip orders by `id`, so the approved message shows up at the bottom of the conversation
  with an older timestamp. That matches how imported or forged messages already behave, and it is
  the behavior the spec asks for. **(confirm with maintainers)**
- **Alternatives considered**: (a) A `Message` row with a "held" flag: rejected because every read
  path would need a filter and one leak violates SC-002. (b) Reusing `ScheduledMessage` with a new
  `delivery_type`: rejected because its semantics (time-based delivery, `failed`, the
  reminder-specific fields) and its sender-only access model don't fit claim, version, verdict and
  reviewer access. Mixing them would make both harder to reason about.

## R2. Where in the send path holding happens

- **Decision**: Add the review check in `check_message`'s stream branch **after**
  `access_stream_for_send_message`, the `can_create_topic_group` check and the topic and content
  validation, but before building the `SendMessageRequest`. `check_message` gains a field on its
  result (or a small `HoldDecision`) that callers branch on: `send_message_backend` →
  `do_hold_message` instead of `do_send_messages`. Internal sends (`internal_send_*`, from bots
  with no human owner), DMs and `archived_channel_notice` sends are never held.
- **Rationale**: FR-008 requires that review never lets through a message the sender couldn't post,
  and that users who can't post get the existing error. Doing the check in `check_message` means
  webhooks (`check_send_webhook_message`), email gateway sends, `/messages` and the scheduled-message
  delivery path all get the same behavior (spec edge case "Webhook and API sends").
- **Scheduled messages**: When a scheduled message to a reviewed channel comes due, it is held
  rather than delivered. `ScheduledMessage.delivered` stays `False`, a new `held_message` FK points
  to the held item, and the scheduled message is removed from the scheduled list. **(confirm with maintainers)**
- **Edits after approval**: These go through the normal `PATCH /messages/{id}` and are not re-reviewed (spec non-goal).
- **Alternatives**: Holding in the view layer only: rejected because webhooks and the email gateway
  would bypass it.

## R3. Review policy field and exemptions

- **Decision**: Add `Stream.message_review_policy`, a `PositiveSmallIntegerField` backed by
  `StreamMessageReviewPolicyEnum` (`off=1, guests=2, new_members=3, everyone=4`). It is exposed in
  the API as the string name, the same way `topics_policy`/`StreamTopicsPolicyEnum` is. Exemptions
  are evaluated in this order (FR-006): no human owner (cross-realm/system bot) → never held;
  effective user = bot owner for bots; realm owner/admin/moderator → never held; member of
  `can_review_messages_group` → never held; member of `can_skip_message_review_group` → never held;
  then the policy (`guests`: `is_guest`; `new_members`: `is_guest or is_provisional_member`, which
  uses the existing `Realm.waiting_period_threshold` in days; `everyone`: always).
- **Rationale**: This reuses `UserProfile.is_provisional_member` (`zerver/models/users.py`), so the
  "new member" threshold is the existing waiting-period setting. With a threshold of 0, only guests
  are held (spec Assumptions).

## R4. Review group setting

- **Decision**: Add a new channel group permission setting, `can_review_messages_group`, in
  `Stream.stream_permission_group_settings`, with
  `GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False,
  default_group_name="channel_creator")`. That is the same default as `can_administer_channel_group`.
  When a channel is created, the value is initialized as a copy of the `can_administer_channel_group`
  value. The data migration for existing channels does the same: named group → same group id;
  anonymous group → new anonymous group with the same direct members and subgroups. The API rejects
  turning a policy on while the setting resolves to "nobody", and rejects setting it to "nobody"
  while a policy is on (FR-003, US2 AS4). "No possible members" is defined as: the system Nobody
  group, or an anonymous group with no direct members and no subgroups.
- **Rationale**: Using a standard group setting gives the same picker, the same validation and the
  same event and audit behavior as the other channel permissions (US2 AS6). The default matches "the
  channel's administrators" when the channel is created. `allow_everyone_group=False` keeps guests
  out of reviewing through role groups, the same as `can_administer_channel_group`.
- **Trade-off**: The value is a snapshot. If `can_administer_channel_group` changes later, the review
  group does not follow it. The settings UI shows the review group explicitly, so this is visible.
  **(confirm with maintainers)**
- **Alternatives**: A nullable FK meaning "same as administrators": rejected because group settings
  are non-null everywhere, and a special value would need custom handling in the API, the client
  pill widget and exports.

## R5. Skip-review group and the dedicated trusted-senders group

- **Decision**: Add `can_skip_message_review_group` as a channel group permission setting
  (`allow_nobody_group=True, allow_everyone_group=True, default_group_name=SystemGroups.NOBODY`).
  "None chosen" is represented by Nobody. On the first **Approve & trust** while the value is
  Nobody, `do_resolve_held_message` creates a `NamedUserGroup` named "<channel name> trusted
  senders". If that name is taken, it appends " (2)", " (3)" and so on. The group's
  `can_manage_group` is a copy of the channel's `can_administer_channel_group` value, and its
  `can_add_members_group` is a copy of the channel's `can_review_messages_group` value. The new
  group's id is stored in `Stream.message_review_trusted_senders_group` (nullable FK, `SET_NULL`)
  so it is recognized as the dedicated group even after a rename. The channel setting is then
  updated to it, with an audit entry.
- **Approve & trust offer rule** (FR-024): offered if the setting is Nobody (the group will be
  created) or equals `message_review_trusted_senders_group` (any reviewer of the channel may add
  members). Otherwise it is offered if the setting is a non-system named group and the reviewer
  passes the normal `can_add_members` check (`zerver/lib/user_groups.py`). It is never offered for
  system (role-based) groups or anonymous groups. For anonymous groups, "add a member" is not
  well-defined without editing the setting.
- **Rationale**: This closes the privilege-escalation hole the spec describes while keeping
  one-click trust for the default setup. Membership changes go through
  `bulk_add_members_to_user_groups` with `acting_user`, so the existing
  `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` audit entry is written (US5 AS1).

## R6. Classifier configuration

- **Decision**: Add `Realm.message_review_classifier_url` (nullable URL, max 2048) for the
  organization default, `Stream.message_review_classifier_mode` (enum `inherit=1, off=2,
  custom=3`), and `Stream.message_review_classifier_url` (nullable). Only realm administrators may
  set either URL or choose `custom`. Channel administrators may switch between `inherit` and `off`
  (FR-005). The URL scheme must be `https`, or `http` when `settings.DEVELOPMENT` is set.
- **Rationale**: These are scalar settings in the style of existing `Realm`/`Stream` property
  settings (`Realm.property_types`, `do_set_realm_property`), and they reuse the
  `REALM_PROPERTY_CHANGED`/`CHANNEL_PROPERTY_CHANGED` audit types.
- **Authentication to the classifier**: Not in the spec. The plan adds no shared secret in this
  release. Organizations restrict access at their classifier (for example by network or a URL token
  in the path). A follow-up could add HMAC signing. **(confirm with maintainers)**

## R7. Classifier transport, timeouts, retries and SSRF

- **Decision**: Classification runs in a new queue worker, `message_review_classifier`
  (`zerver/worker/message_review_classifier.py`, `QueueProcessingWorker`). It is enqueued with
  `queue_event_on_commit` when an item is created or edited. The request is a POST of JSON
  (contracts/classifier.md) through `OutgoingSession(role="message_review_classifier", timeout=10)`,
  which forces the Smokescreen proxy in production. On a connection error or HTTP 5xx, the worker
  sets `HeldMessage.classifier_retry_at = now + 30s`, and the `process_held_messages` loop
  re-enqueues it once. A timeout, a second failure, a 4xx, or an unparseable or invalid verdict
  stores `classifier_error` and leaves the item pending (FR-031). The **Test** endpoint calls the
  same function synchronously with a synthetic payload, using the same 10 s timeout. It returns the
  status, the elapsed time in ms, and `response.text[:2000]`. A Smokescreen refusal (HTTP 407/403
  from the proxy, or a `ProxyError`) is reported as "Refused by the server's outgoing proxy" (US7 AS7).
- **Rationale**: `OutgoingSession` is the existing, required way to make outgoing HTTP requests
  (`zerver/lib/outgoing_http.py`; outgoing webhooks use it). Smokescreen denies private ranges by
  default. Self-hosted administrators allow internal addresses with `[http_proxy] allow_addresses`
  in `/etc/zulip/zulip.conf` (`docs/production/deployment.md`). FR-032/FR-047 are documented there.
- **Note**: In development, `OutgoingSession` does not use the proxy, so private addresses work
  there. Tests mock the HTTP layer with `responses`.
- **Alternatives**: Calling the classifier synchronously in the send request: rejected because it
  would add up to 10 s of latency to sends and break if the classifier is down.

## R8. Concurrency: exactly one transition out of pending

- **Decision**: Every mutation runs inside `transaction.atomic(durable=True)` and starts with
  `HeldMessage.objects.select_for_update().get(id=…)`. It then checks `state`, the claim and the
  version before writing. Approval creates the `Message` inside the same transaction
  (`do_send_messages` uses `send_event_on_commit`, so events go out only after commit). The state
  machine is in data-model.md. A losing actor gets a `JsonableError` subclass,
  `HeldMessageAlreadyResolvedError`, whose `data` includes `state`, `resolved_by_user_id` /
  `resolved_by` (`user` | `classifier` | `system`) and `resolved_at`, or `claimed_by_user_id`
  (FR-023).
- **Rationale**: Row locks are the established Zulip pattern (`select_for_update` in billing,
  `do_update_message`, user group membership). SC-010 is tested with
  `zerver.lib.test_helpers`-style concurrency tests that resolve the same row from two
  connections/threads.

## R9. Versions and "resolve the version you reviewed"

- **Decision**: `HeldMessage.version` starts at 1 and is incremented by every sender edit.
  Resolve, bulk-resolve and one-click POSTs must include `version`. If it doesn't match, the request
  fails with code `HELD_MESSAGE_VERSION_MISMATCH` ("This message was edited; please review the
  latest version."). Classifier verdicts are stored with `classifier_version`, and are applied only
  if that equals `version` and the item is unclaimed (FR-020, FR-030).

## R10. One-click email links

- **Decision**: Add a new model, `HeldMessageActionToken`, with fields `held_message`, `recipient`
  (UserProfile), `role` (`sender` | `reviewer`), `token_hash` (SHA-256 hex, unique), `created_at`
  and `email_version`. The token is `secrets.token_urlsafe(32)` (256 bits) and appears only in the
  email URL: `/review/action/<token>/?action=approve|reject|approve_and_trust|withdraw|view`. Only
  the hash is stored.
  - `GET` is state-free (FR-038). It validates the token: the item must be pending and the
    recipient must be active. A reviewer recipient must still pass `can_review_held_message`, and a
    sender recipient must still be the sender. The page then renders the current version (noting
    if it differs from `email_version`) with a confirmation form that has the primary action and
    the alternative action.
  - `POST` (CSRF-protected with Django's normal form CSRF; the GET sets the cookie) performs the
    action as `recipient` with `via=email`.
  - If the item is no longer pending, the page shows only the outcome (FR-039). If the recipient
    lost the right, it shows a generic "This link is no longer valid."
  - Both views are rate-limited per IP (the existing `rate_limit_request_by_ip` domain pattern,
    as for `/accounts/find`).
- **Rationale**: This meets FR-037–FR-040. `confirmation.Confirmation` was rejected because of its
  120-bit plaintext keys and lack of role and recipient binding (plan Complexity Tracking).
- **Sign-in**: The page does not require a session. It shows the item, the realm name, and "You are
  acting as <recipient name>" (spec edge case "Email links forwarded").

## R11. Events and initial state

- **Decision**: Add two event types (contracts/events.md):
  - `held_messages` (ops `add`/`update`/`remove`) is sent only to the sender. Its payload includes
    content, topic, version and `status` (`waiting`/`in_review`). It does not include the claimer's
    identity or classifier details. On `remove` it includes `reason` (`approved` with
    `message_id`, `rejected` with the rejection reason, `withdrawn`, `expired`, `auto_rejected`).
  - `review_queue` (ops `add`/`update`/`remove`) is sent only to the current reviewers of the
    channel, plus any hand-off claimer. It carries the full reviewer payload.

  `fetch_initial_state_data` gets the `held_messages` key (the sender's pending items) and the
  `review_queue` key (`{can_review_any_channel: bool, unclaimed_count: int, items: [...]}`, with
  items capped at 200, plus `has_more`). Recipients are computed per event with the access check in
  `zerver/lib/message_review.py` (FR-041).
- **Rationale**: Two separate events make it impossible to accidentally send reviewer-only fields
  to the sender. The design copies `scheduled_messages` events (`zerver/lib/event_types.py`).

## R12. Reviewer access and losing rights

- **Decision**: `can_review_held_message(user, item)` returns true if any of these hold: (a) the
  user is in `item.stream.can_review_messages_group` (recursive), is not a guest when the setting
  disallows everyone, and is not the sender; or (b) `item.claimed_by == user and item.claim_kind ==
  hand_off` and the hand-off conditions still hold (the user reviews at least one channel and
  `user_has_content_access` for the item's channel). This is checked on every action (FR-028).
  Claims held by users who lose these rights are released in two ways: eagerly from
  `do_change_user_role`, `do_deactivate_user`, `bulk_remove_members_from_user_groups`,
  `do_change_stream_group_based_setting` (review group) and `bulk_remove_subscriptions` (private
  channels), all through one helper, `release_invalid_held_message_claims(realm, user_ids)`; and as
  a safety net in each `process_held_messages` tick. Email tokens re-check rights at use time.
- **Self-approval**: The sender can never resolve their own item. The send path never holds
  reviewers' messages in their own channels (FR-006).

## R13. Time-based processing

- **Decision**: Add a supervisor program, `process_held_messages`, modeled on
  `deliver_scheduled_messages` (`zulip-once.conf.template.erb`). It wakes every minute and does the
  following, each step under row locks:
  1. Lapse claims with `claim_last_action_at < now-30min` (FR-018).
  2. Expire pending items with `date_sent < now-14d` (FR-027).
  3. Re-enqueue due classifier retries.
  4. Send sender "waiting" emails when the sender has been inactive for 15 minutes (see R14).
  5. Send reviewer digests and pushes (see R15).

  A daily `zulip::cron` `purge-held-message-content` runs `purge_held_message_content`. It clears
  `content`, `rendered_content` and the mention fields (keeping the topic for the audit log), and deletes attachments that only
  rejected items more than 30 days old reference. Withdrawn content is cleared immediately (spec
  Assumptions).
- **Rationale**: These are existing operational patterns. On Zulip Cloud the `app_frontend_once`
  host runs them.

## R14. Sender "waiting" email

- **Decision**: Fifteen minutes after `date_sent`, if the item is still pending and
  `sender_waiting_email_sent` is false, the loop checks the sender's presence. It uses
  `UserPresence.last_active_time`, the same signal as `filter_presence_idle_user_ids`. If the
  sender has had no activity since the item was held, the loop sends
  `held_message_waiting` through `send_future_email`/`send_email` with sender-role tokens (View,
  Withdraw) and sets the flag (FR-015). The sender's `enable_offline_email_notifications` does
  **not** suppress this email, because it is transactional. **(confirm with maintainers)**

## R15. Reviewer notifications

- **Decision**: Add two new per-user settings in `UserBaseSettings`,
  `enable_review_queue_push_notifications` and `enable_review_queue_email_notifications`, both
  defaulting to `True`. They appear in `notification_setting_types` and in the web notification
  settings (shown only to users who can review). A new table, `ReviewerNotificationState`
  (`user`, `last_email_at`, `last_push_at`), throttles both kinds to at most one per 10 minutes per
  reviewer. Emails cover the unclaimed items in the reviewer's channels that the reviewer hasn't
  been emailed about yet. They include channel, topic, sender, rendered content (as of the email),
  and the Approve / Reject / Open links (one reviewer token per item). Push notifications use a
  new payload type, `review_queue`, containing only counts and channel names (FR-034). The payload
  is added to `zerver/lib/push_notifications.py` and documented in `api_docs/mobile-notifications.md`.
  Mobile clients that don't know the type ignore it.
- **Rationale**: This copies the `ScheduledMessageNotificationEmail` batching idea without using
  that table, which is tied to `Message`.

## R16. Web app UI

- **Decisions** **(confirm UX with maintainers)**:
  - **Channel settings**: Add a "Message review" subsection in the channel's **Permissions** panel
    (`stream_settings_ui.ts`, `stream_settings_components.ts`). It has a policy dropdown,
    group-setting pills for the review and skip-review groups (`group_setting_pill.ts`), and a
    classifier dropdown (inherit/off, plus a custom URL for realm admins). When the policy is
    `new_members` and the threshold is 0, it shows the note "Only guests will be held until the
    organization sets a waiting period".
  - **Organization settings**: Add a classifier URL field and a **Test** button under
    *Organization settings → Moderation*.
  - **Sender feed**: A new `held_messages_feed_ui.ts`, modeled on `scheduled_messages_feed_ui.ts`,
    renders the sender's pending items for the current conversation as message-like rows with a
    **Waiting for review** / **In review** label and **Edit** / **Withdraw** actions. Edit reuses
    the existing message-edit form markup in a held mode that calls `PATCH /held_messages/{id}`.
    Withdraw shows a confirm dialog and then a "Restore to compose box" banner.
  - **Local echo**: `echo.ts` skips local echo when the client predicts the message will be held
    (the same approach as the recent "Skip local echo for disallowed group mentions" change). If
    the server still answers `held`, the echoed message is removed and the held row appears from
    the `held_messages` event.
  - **Review queue view**: A new left-sidebar entry, "Review queue", with a live unclaimed count. It
    is shown only when `review_queue.can_review_any_channel` is true or the user holds a hand-off.
    The view lives at the `#review-queue` hash route and is built like `inbox_ui`/`recent_view_ui`
    (list, row selection up to 50, bulk Approve/Reject, a details panel with History, a hand-off
    user picker with a note).
  - **Rejection notice**: When the sender gets `held_messages` `remove` with `rejected`, the client
    shows a feed notice, "Your message to #X was not approved", with the reason, until it is
    dismissed.

## R17. API shape of a held send

- **Decision**: `POST /messages` to a reviewed channel returns `{"result": "success", "held":
  true, "held_message_id": N}` with no `id` (FR-009). Every other successful send now includes
  `"held": false` so clients can branch on it. Webhook responses add `held_message_id`. This is
  documented as a behavior change. Old clients that require `id` will lose their local echo; the
  feature is off on Cloud until mobile ships (R19). **(confirm with maintainers; API compatibility)**
- **Limit**: When the sender already has `settings.MAX_PENDING_HELD_MESSAGES_PER_USER` (default 20)
  pending items in the realm, the request fails with a 400 and code `TOO_MANY_HELD_MESSAGES` (FR-016).

## R18. Open sign-up suggestion (FR-045)

- **Decision**: Add a new `OnboardingStep` (`zerver/lib/onboarding_steps.py`) named
  `message_review_suggestion`, shown as a one-time banner to realm admins when
  `realm.invite_required` is false and the realm's `new_stream_announcements_stream` (the "main
  channel") has review `off`. **Turn on** sets that channel's policy to `new_members` through the
  normal API. **Dismiss** marks the onboarding step as seen.

## R19. Feature flag

- **Decision**: Add a server setting, `MESSAGE_REVIEW_ENABLED_REALM_SUBDOMAINS: list[str] | None =
  None`. `None` (the default, used on self-hosted servers) enables the feature everywhere (FR-046).
  Zulip Cloud sets it to the design-partner subdomains on 2027-02-01 and removes it at beta. When
  disabled for a realm, the policy can't be changed from `off` and the register response sends
  `realm_message_review_enabled: false`, which hides the UI.
- **Rationale**: Zulip has no generic per-realm feature-flag framework. Server settings that
  select realms are the existing approach.

## R20. Audit, history, analytics, export, attachments

- **Audit**: New `AuditLogEventType` values in an unused range: `HELD_MESSAGE_APPROVED = 1101`,
  `HELD_MESSAGE_REJECTED = 1102`, `HELD_MESSAGE_EXPIRED = 1103`, `HELD_MESSAGE_AUTO_REJECTED = 1104`.
  `extra_data` holds `held_message_id`, `stream_id`, `via` (`queue|email|classifier|automatic`) and
  `reason`. Settings changes reuse `CHANNEL_PROPERTY_CHANGED`/`CHANNEL_GROUP_BASED_SETTING_CHANGED`
  and `REALM_PROPERTY_CHANGED`. Trusting reuses the user-group membership audit types (FR-043).
- **History**: Add the append-only `HeldMessageEvent` table, readable through
  `GET /review_queue/{id}/history` (US9 AS3).
- **Analytics**: Add `LoggingCountStat("held_messages_created::day", RealmCount, DAY)` and
  `LoggingCountStat("held_messages_resolved::day", RealmCount, DAY)` with subgroup
  `"<action>:<via>"`, incremented with `do_increment_logging_stat` from the actions. The median time to
  resolution is computed on demand from `HeldMessage` metadata, which is kept after purge, in a
  `/stats` panel and on the activity dashboard (FR-044). The approve/reject ratio and the
  classifier and email shares come from the subgroups.
- **Export/import**: `HeldMessage`, `HeldMessageEvent` and the attachment M2M are included in
  full realm exports only. They are excluded from member exports of other users' data. Tokens and
  `ReviewerNotificationState` are not exported (spec Assumptions).
- **Attachments**: Add an `Attachment.held_messages` M2M, like `scheduled_messages`. `is_claimed()`,
  `get_old_unclaimed_attachments` (used by `do_delete_old_unclaimed_attachments`) and retention all treat a held reference as a claim. In
  `validate_attachment_request`, a path referenced by a held message is allowed for the sender and
  for users with `can_review_held_message` (spec edge case "Attachments"). On approval, the normal
  `do_claim_attachments` runs for the delivered message.
