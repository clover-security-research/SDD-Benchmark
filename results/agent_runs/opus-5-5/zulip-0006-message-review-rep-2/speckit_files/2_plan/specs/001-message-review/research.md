# Research: Message Review

**Feature**: `001-message-review` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each section records one decision made while planning. Nobody was available to answer questions, so every
choice below was made by the planner from the spec and from existing Zulip code. Choices marked
**(product)** should be confirmed in design review before or during implementation. Code references use
symbol names, not line numbers.

---

## R-01: How a held message is stored — separate table, not a flagged `Message`

- **Decision**: Add a new `HeldMessage` model (`zerver/models/held_messages.py`), modeled on
  `ScheduledMessage` in `zerver/models/scheduled_jobs.py`. A held message is **not** a row in
  `zerver_message` and has no `UserMessage` rows until approval. On approval it is delivered through
  `do_send_messages`, the normal send path, which creates the real `Message`.
- **Rationale**: The core promise ("nobody else sees it") is safest when held content cannot be returned
  by any existing `Message` access path. Zulip has dozens of `Message` readers: `GET /messages`,
  narrow/search (`zerver/lib/narrow.py`), unread counts, Recent conversations/Inbox (`UserMessage` flags),
  export, retention, the email mirror, link previews, digests, soft-deactivation catch-up and more.
  If a held message were a flagged `Message` row, every reader would need a filter, and missing one
  would leak content (SC-002). `ScheduledMessage` already shows how to keep message-shaped content outside
  `zerver_message`: rendered content, attachments M2M, export and deletion handling, and delivery through
  `do_send_messages` later.
- **Alternatives considered**:
  - *`Message` row with an `is_held` flag plus filters*: rejected as above. It is also hard to make sure
    future code applies the filter.
  - *Extend `ScheduledMessage` with a "held" delivery type*: rejected. Its lifecycle (claim, versions,
    classifier, reviewers' visibility) and access rules differ, and reusing it would make every
    scheduled-message code path consider review states.

## R-02: Where the hold decision happens in the send path

- **Decision**: In `check_message` (`zerver/actions/message_send.py`), after
  `access_stream_for_send_message` and every other existing validation, including topic, content length,
  `can_create_topic_group`, topics policy and rendering. Call a new
  `zerver/lib/message_review.py:should_hold_message(sender, stream, ...)`. `SendMessageRequest` gains an
  optional `hold_for_review: bool` marker. `check_send_message` and the `send_message_backend` view
  then call `do_hold_message` instead of `do_send_messages` when it is set. `internal_send_*` sends
  (system bots, Notification Bot) are never held, because they are server-generated. Messages arriving
  through the email gateway are sent on behalf of a user, so they **are** subject to review via the same
  check.
- **Rationale**: FR-008 requires review to be evaluated only after all permission checks. Putting it at
  the end of `check_message` reuses those checks unchanged and keeps one source of truth for "can post".
- **Exemptions** (FR-005, FR-004, FR-002): DMs; realm administrators, owners and moderators
  (`is_realm_admin`, `is_moderator`); members of the channel's skip-review group; channels whose policy
  is off; realms where the feature flag is off (R-15). Bots use their owner (`bot_owner`) for role,
  account age (`is_provisional_member` logic against `realm.waiting_period_threshold`) and skip-review
  membership. Bots without an owner, such as system bots, are never held.
- **Alternatives considered**: a decorator on the view (rejected: it bypasses the API/email-gateway
  paths) and a hook inside `do_send_messages` (rejected: too late, because rendering and mention
  computation for notifications have already happened, and it mixes delivery with policy).

## R-03: Send API response for held messages

- **Decision**: `POST /messages` returns `{"result": "success", "msg": "", "held_message_id": N}` with
  **no** `id` field when the message is held. Add API feature level 527 (provisional; the final number is
  assigned when merged).
- **Rationale**: FR-009 asks for the held identifier *instead of* a message identifier. Returning a fake
  or `null` `id` would let old clients try to fetch or edit a message that doesn't exist.
- **Compatibility note**: old clients that require `id` may show an error after a held send. This is
  acceptable because review is off by default and enabled per channel. The changelog entry will tell
  client developers to handle the new field. The mobile app (Flutter) adds support before beta.
- **Alternatives considered**: a client capability opt-in (`held_messages`) under which old clients
  get an error instead of a hold. Rejected because it would make review-enabled channels unusable for
  old clients. **(product)**: revisit if the mobile app can't ship support before GA.

## R-04: Who may see and act on a held message (FR-022)

- **Decision**: A single function, `zerver/lib/message_review.py:get_held_message_viewer_ids(held_message)`,
  is used for events, attachments, queue fetches, email recipients and tokens. Plus
  `access_held_message_for_review(user, held_message_id)` and
  `access_held_message_as_sender(user, held_message_id)` for API access. The entitled set is:
  1. the sender;
  2. active members (recursive, via `is_user_in_group`/`get_recursive_group_members`) of the channel's
     **current** `can_review_messages_group` for whom `user_has_content_access(..., is_subscribed=...)`
     is true. This is the existing definition of "can read channel messages", which covers web-public,
     public non-guest, subscribed, and the content-access group settings;
  3. the current claimer, if they still have content access.

  Organization administrators get only "release claim" (FR-018), not content access, unless they are
  in 2 or 3. **Rejected/expired items during the 30-day retention** (spec Assumptions) are additionally
  readable by organization administrators.
- **Rationale**: One function for all checks avoids the "access control duplicated in N places"
  failure mode AGENTS.md warns about. Re-evaluating against the *current* group and channel state
  satisfies the edge cases "Review group changes while pending" and "user loses channel access".
- **Claim release on access loss**: computed lazily. Any access check that finds the claimer no longer
  entitled releases the claim in the same transaction. In addition, `do_change_stream_group_based_setting`,
  `bulk_remove_subscriptions`, `do_change_stream_permission` and user-group membership removal call
  `release_held_message_claims_for_lost_access(stream_ids)` so reviewers' queues update immediately.

## R-05: Versioning and race handling (FR-020, SC-003, concurrency edge case)

- **Decision**: `HeldMessage.version` (integer, starts at 1) increments on every sender edit. Every
  resolve, hand-off and classifier-apply operation runs in `transaction.atomic(durable=True)` with
  `HeldMessage.objects.select_for_update().get(id=...)`. It checks `state == PENDING` and
  `version == expected_version`, then acts. Mismatch → `HeldMessageVersionMismatchError` (a
  `JsonableError` subclass with code `HELD_MESSAGE_VERSION_MISMATCH` and `current_version`). A
  non-pending state raises `HELD_MESSAGE_NOT_PENDING` with the final state. Delivery (`do_send_messages`)
  happens inside the same transaction as the state change, so exactly one actor wins.
- **Rationale**: this is the standard Zulip row-lock pattern (`docs/subsystems/database-concurrency.md`).
  Binding to the version satisfies deviation 4 and the email "changed since sent" flow.
- **"Exact form approved"**: a version is identified by raw `content`, `subject` (topic) and the attachment
  set derived from content. On approval, the raw content is re-rendered by `check_message` (with the
  sender as sender), because mentions, linkifiers and permissions must be evaluated at delivery time. The
  raw text the reviewer approved is the raw text delivered.

## R-06: Delivery on approval (FR-024, FR-016, permission re-check)

- **Decision**: `do_approve_held_message` calls `check_message(sender, client=held.sending_client,
  addressee=Addressee.for_stream(stream, topic), content, forged=True,
  forged_timestamp=held.date_sent.timestamp(), acting_user=...)` and then `do_send_messages`. This
  re-runs every send permission check against the sender's *current* state, satisfying deviation 8.
  If `check_message` raises (deactivated sender, lost access, archived channel, lost
  `can_send_message_group`), the item is rejected with reason "The sender can no longer post to this
  channel." and the reviewer gets an error naming the cause. Mentions, alert words and notifications
  happen for the first time in `do_send_messages`, which gives FR-016 with no special code.
- **Forged timestamp**: `forged=True` currently implies mirror semantics in a few places, for example
  skipping some read flags. The implementation adds an explicit `date_sent_override` parameter instead of
  reusing `forged`, to avoid other side effects. Messages delivered this way have a `date_sent` older
  than neighbouring higher-id messages. Zulip already tolerates this for imported and mirrored messages.
  The web feed orders by id and shows the original time, as the spec requires.
- **Sending client**: the original `sending_client` is kept for the delivered message.

## R-07: Sender edits and withdraw (FR-012, FR-013)

- **Decision**: New endpoints `PATCH /held_messages/{held_message_id}` (content and/or topic) and
  `DELETE /held_messages/{held_message_id}` (withdraw), sender-only, mirroring
  `PATCH/DELETE /scheduled_messages/{id}`. Attachment changes follow from the content, as for normal
  messages (`do_claim_attachments` against `HeldMessage`). The web app's existing message edit UI is
  reused for held rows in the feed (R-12), with the request routed to the held-message endpoint.
- **Rationale**: held messages have no message id, so `PATCH /messages/{id}` cannot be reused without
  overloading ids. This matches the scheduled-messages precedent.
- Topic and content validation reuse `check_stream_topic`/`normalize_body`. Edits to a non-pending item
  fail with `HELD_MESSAGE_NOT_PENDING` (US3-6).

## R-08: Claims, lapse, hand-off (FR-018, FR-021)

- **Decision**: `claimed_by` (FK user, null) and `claimed_at` on `HeldMessage`. A claim is valid if
  `claimed_at > now - 30 min`. Lapse is **computed on read**: it is valid when it is checked. A periodic
  sweep (R-10) also clears lapsed claims and sends `update` events so queues refresh live. Any action by
  the claimer refreshes `claimed_at`. Hand-off sets `claimed_by = recipient`, `claimed_at = now`, and
  records a `HANDED_OFF` event with from/to/note. Recipient validation: active, same realm, member of at
  least one channel's review group (`get_reviewed_stream_ids(user)`), and `user_has_content_access` to
  the item's channel. Otherwise the request is refused with a generic error that doesn't reveal content.
- **Rationale**: computing lapse on read means no race with the sweeper. The sweeper exists only to
  push events.

## R-09: Approve & trust and the trusted-senders group (FR-026, deviation 5)

- **Decision**: New nullable `Stream.message_review_trusted_senders_group` FK (`NamedUserGroup`,
  `on_delete=SET_NULL`). The first time Approve & trust is used on a channel whose skip-review group is
  "Nobody", `create_trusted_senders_group_for_channel` creates the `NamedUserGroup` "<channel name>
  trusted senders" (with a numeric suffix if the name is taken; `MAX_NAME_LENGTH` respected by
  truncating the channel name). Its `can_manage_group`, `can_add_members_group` and
  `can_remove_members_group` are set to the value of the channel's `can_administer_channel_group`
  (anonymous groups are cloned, as `zerver/lib/user_groups.py` does for other settings). The channel's
  `can_skip_message_review_group` is then set to it (audit-logged with the reviewer as actor), and the
  sender is added through `bulk_add_members_to_user_groups(..., acting_user=reviewer)`, which produces
  the standard `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` audit entry.
- **Offer rule** (`can_approve_and_trust(user, held_message)`): the user is a review-group member (not
  just the claimer through hand-off), and either the skip-review setting is Nobody (it will create the
  group), or it is exactly the channel's trusted-senders group, or it is a non-system named group for
  which `check_group_membership_management_permissions`-style `can_add_members_group` permission holds
  for the user. Anonymous-group and system-group values → not offered. The API returns
  `can_approve_and_trust` per item so clients don't duplicate the rule.

## R-10: Background work — periodic sweep vs. queue worker

- **Decision**:
  - **Classifier calls** go to a new RabbitMQ queue `message_review_classifier` with a worker
    `zerver/worker/message_review_classifier.py`, modeled on `outgoing_webhooks.py`. It is enqueued with
    `queue_event_on_commit` on hold and after each edit, with payload `{held_message_id, version}`.
  - **Time-based work** goes in a new management command, `zerver/management/commands/process_held_messages.py`,
    which runs under supervisor like `deliver_scheduled_messages` (added to
    `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb` and logrotate). Each loop (every
    minute) it handles:
    - claim lapse (30 min) → release + events;
    - expiry (14 days) → `do_expire_held_message`;
    - classifier retries whose `classifier_retry_at <= now` → re-enqueue;
    - sender "waiting for review" email (15 min, presence-offline, at most once:
      `sender_waiting_email_sent` boolean);
    - reviewer digests (at most every 10 min per reviewer, using a per-user
      `HeldMessageReviewerNotificationState.last_digest_sent_at`, only when unclaimed items exist);
    - purge of rejected/expired content older than 30 days (`content_purged_at`).

    Emails are sent with `send_future_email`/`queue_json_publish_rollback_unsafe("email_senders", ...)`,
    as other notification emails are.
- **Rationale**: Zulip has no generic delayed-job scheduler. `deliver_scheduled_messages` is the
  accepted pattern for minute-granularity work and is single-instance under supervisor. The 30-second
  classifier retry can't block a queue worker (it would stall other jobs), so the worker records
  `classifier_retry_at` and the sweeper re-enqueues it. Retry precision is then "30–90 s", which the
  plan accepts. **(product)**: confirm "about 30 seconds" is acceptable.
- **Alternatives considered**: cron (rejected: 1-minute minimum plus process start cost; supervisor
  loop is the existing pattern), and `deferred_work` queue with sleeps (rejected: blocks the shared
  worker).

## R-11: Classifier requests and SSRF protection (FR-029–FR-033, deviation 7)

- **Decision**: All classifier HTTP goes through `OutgoingSession(role="message_review_classifier",
  timeout=10)` from `zerver/lib/outgoing_http.py`, which routes through Smokescreen in production. Halden
  allows its internal address with the existing `[http_proxy] allow_addresses` / `allow_ranges` in
  `/etc/zulip/zulip.conf` (`puppet/zulip/manifests/smokescreen.pp`). Smokescreen's refusal (HTTP 407 /
  `X-Smokescreen-Error`) is mapped to the user-visible error "Address not allowed by this server's
  outgoing request policy". No body is shown for refused requests, matching US7-6 and US7-7.
- URL validation on save: `http`/`https` only, max length 2048, via the existing `check_url`
  validator. Only organization administrators can set a URL or run **Test** (`require_realm_admin` and
  explicit checks in `do_change_stream_message_review_settings`).
- **Dev environment**: `OutgoingSession` skips the proxy when `settings.DEVELOPMENT`. Tests use
  `responses` mocks; the address-refusal path is tested by mocking the proxy refusal response. The
  quickstart says how to exercise Smokescreen in a production-like install.
- **Wire protocol**: see [contracts/classifier-protocol.md](./contracts/classifier-protocol.md). Requests
  include `X-Zulip-Message-Review-Version: 1`. Authentication of Zulip to the classifier (for example a
  shared secret) is **not** in the spec. Deferred, but the protocol reserves the
  `Authorization` header for a future realm-level secret. **(product)**
- **Retry rule**: connection errors and 5xx responses → one retry scheduled 30 s later. A timeout
  (10 s), 4xx, or unparseable response → no retry, and the error is stored. The spec groups the timeout
  with errors ("errors or does not answer within 10 seconds"), and the retry clause names only
  connection errors and server errors, so timeouts do not retry.
- **Stale verdicts**: the worker records the result against the version it sent. It applies the result
  only if `held.version == payload.version` and the state is pending (same locked transaction as R-05).
  Otherwise it records a `CLASSIFIED` event with `stale: true`.

## R-12: Web app — where the sender sees held messages (FR-011)

- **Decision**: Held messages are **not** inserted into `message_store`/`message_list` data. Like
  `scheduled_messages_feed_ui.ts`, a new `held_messages_feed_ui.ts` renders the sender's held messages
  for the current conversation view (channel+topic, and channel view) as message-like rows *below* the
  last message of the feed. The rows are labeled *Waiting for review* / *In review* and offer **Edit**
  and **Withdraw**. The combined feed and other narrows show a compact indicator ("You have N messages
  waiting for review in #help").
- **Rationale**: fake ids in `message_store` would interact with unread counts, Recent conversations,
  Inbox, navigation and local echo, all places where a held message must not appear (FR-010). The
  scheduled-messages indicator is a direct precedent.
- **Local echo**: the existing local echo is shown while sending. When the response contains
  `held_message_id`, `echo.ts` removes the locally echoed message (as on failure) and
  `held_messages.ts` adds the held item from the response/event. This follows the recent
  `echo: Skip local echo for disallowed group mentions` change. For channels where the user would be
  held, local echo is skipped (`echo.ts` uses `stream_data.user_would_be_held(stream_id)`, computed from
  the user's role, account age, review policy and skip-review membership, all available client-side).
  This avoids the message briefly appearing in the sender's feed as if it had been delivered.
- **(product)**: on
  withdraw, offer "Restore to compose box" (spec Assumption, open question 1), implemented with
  `compose_actions.start` plus the existing draft restore helpers.

## R-13: Web app — Review queue view

- **Decision**: An overlay at hash `#review-queue`, following `scheduled_messages_overlay_ui.ts`, plus a
  left-sidebar entry in `left_sidebar_navigation_area.ts` with a live unclaimed count, shown only when
  `held_messages_review.get_reviewed_stream_ids().length > 0`. List, oldest first, with keyboard
  selection; per-item Claim / Approve / Approve & trust / Reject (reason modal) / Hand off (user pill
  typeahead limited to eligible users via the server's response) / Release; checkboxes for bulk (≤ 50).
  The item details panel shows the history. SC-009 ("select, approve" in two actions) means Approve is
  available directly on the list row without claiming first (FR-019 claim-and-resolve).
- **Alternatives considered**: a full message-list "view" like Inbox. Rejected because queue items are
  not messages, and an overlay matches the closest precedent (scheduled messages).

## R-14: Channel settings and user notification settings UI

- **Decision**: A "Message review" subsection in *Channel settings → Permissions* (`stream_settings_ui.ts`
  / `stream_edit.ts` templates), using `group_setting_pill.ts` for both group settings, a dropdown for
  policy, and a classifier mode dropdown plus a URL input and **Test** button (shown/enabled for org
  admins only). Organization default classifier: *Organization settings → Organization permissions*,
  "Message review classifier" (admin only). Personal settings: *Notifications* → "Message review"
  section with two checkboxes, shown only to users who review at least one channel.
- These are stored as `UserProfile`/`RealmUserDefault` fields (via `UserBaseSettings`)
  `enable_message_review_emails` and `enable_message_review_push_notifications` (default true), so they
  plug into the existing `notification_setting_types` machinery and API.

## R-15: Feature flag (FR-045)

- **Decision**: Zulip has no per-realm feature-flag framework. Add two server settings to
  `zproject/default_settings.py`:
  - `MESSAGE_REVIEW_ENABLED: bool = True`
  - `MESSAGE_REVIEW_LIMIT_TO_REALMS: set[str] | None = None` (Zulip Cloud sets this to the design-partner
    `string_id`s before beta; `None` = all realms)

  `zerver/lib/message_review.py:message_review_enabled_for_realm(realm)` is the only accessor. When it
  returns false: `should_hold_message` returns false, the settings UI is hidden (`realm_message_review_enabled`
  in `/register`), and the review endpoints return "Feature not enabled". Settings values can still be stored
  but have no effect. Pending items created while enabled keep being processable, so flipping the flag
  off never strands senders' messages.
- **Rationale**: self-hosted 12.0 gets it with no configuration (spec Rollout). Cloud restricts it by
  configuration without a migration.
- **Alternatives considered**: a `Realm` boolean column toggled from the support panel. It would be nicer
  for Cloud ops, but it is a schema change for a temporary flag. **(product)**: switch if Cloud ops prefer.

## R-16: Group-setting defaults for new channel settings (FR-003)

- **Decision**: New `Stream.stream_permission_group_settings` entries:
  - `can_review_messages_group`: `allow_nobody_group=True`, `allow_everyone_group=False`, default
    `"channel_administrators"`, a new default sentinel handled in `zerver/lib/streams.py` next to
    `"channel_creator"`. It copies the value chosen for `can_administer_channel_group` at channel creation.
  - `can_skip_message_review_group`: `allow_nobody_group=True`, `allow_everyone_group=True`, default
    Nobody.

  Migrations follow the three-step precedent of `0764`–`0766` (`can_create_topic_group`): add nullable
  FK; a data migration that sets the value (for review: a copy of each channel's
  `can_administer_channel_group` value; for skip: the realm's Nobody system group); then alter to
  non-null. `can_review_messages_group` is added to
  `stream_permission_group_settings_requiring_content_access`? **No**: being a reviewer must not grant
  channel content access. Access still requires `user_has_content_access` (R-04).
- **"Nobody while policy on"**: validated in `do_change_stream_message_review_settings` and in
  `do_change_stream_group_based_setting` for `can_review_messages_group`. The check is "the resolved member
  set of the group, intersected with users having content access, is non-empty". This covers US9-3's "a
  group with no members who could act".
- **Admin-equivalent check for skip-review** (FR-004 / US9-4): if the actor is not a realm admin and the
  new value is a non-system named group, require `can_add_members_group` permission for that group
  (reusing `zerver/lib/user_groups.py` permission helpers). An anonymous group value made of explicit
  users/subgroups is allowed only for realm admins.

## R-17: Notifications to reviewers and senders (FR-014, FR-034, FR-035, US2-1)

- **Emails**: new templates in `templates/zerver/emails/`: `held_message_waiting` (sender),
  `held_message_reviewer_digest` (reviewers), `held_message_resolved` (sender, for rejections/expiry when
  the sender is offline; the in-app notice is the primary channel). Each has `.subject.txt`, `.html` and
  `.txt`, following `missed_message.*`. Reviewer digest items render content *as of the email* and
  include per-recipient one-click links (R-18).
- **In-app sender notice for rejection** (US2-1): delivered as a `held_messages` `remove` event carrying
  `final_state` and `reason`. The web app shows a feed banner/toast. No Notification Bot DM, because a
  DM would put the reason in message history visible to the sender only, which is fine, but it would also
  duplicate the email. **(product)**: confirm that no bot DM is wanted.
- **Mobile push**: a new payload type `held_messages_summary` from `zerver/lib/push_notifications.py`. It
  carries only `{realm_url, realm_name, user_id, counts: [{stream_id, stream_name, count}]}`, with no
  topic, sender or content (FR-035). It is sent from the sweeper when a reviewer's unclaimed count goes up
  and they are offline, rate-limited by the same 10-minute state. It is sent through both the legacy and
  E2EE push code paths that `push_notifications.py` supports.
- **Live badge**: the `held_messages` events update `held_messages_review.ts` counts. The initial state
  is `held_message_counts` in `/register`.

## R-18: One-click email tokens (FR-036–FR-040, deviations 2–3)

- **Decision**: New model `HeldMessageActionToken` (`key` = 32-char lowercase base32 from
  `secrets.token_bytes(20)` (160 bits), unique index; `held_message` FK; `user` FK; `role`
  ∈ {reviewer, sender}; `version_shown`; `date_created`). Routes:
  - `GET /review/{key}`: shows the landing page, read-only. Rendered even for a non-pending item (final
    state with actor and time, US6-3, US6-7). Response headers `Cache-Control: no-store` and
    `Referrer-Policy: no-referrer`. `<meta name="robots" content="noindex">`.
  - `POST /review/{key}` with `action`, `version` and the CSRF token from the page: the only state change.
    It re-checks the recipient is active and entitled (R-04/R-09 rules, reviewer role) or is the sender
    (sender role). Then it calls the same `do_*` action functions as the API with
    `via=HeldMessageResolutionVia.EMAIL`.
  - Token→allowed actions are derived from `role` at **confirmation time**. For example,
    `approve_and_trust` is allowed only if `can_approve_and_trust` holds then.

  Not using `confirmation.models.Confirmation`: its one-shot `status`/`expiry_date` model doesn't fit a
  token whose validity is "the held message is pending". A generic FK adds nothing here.
- **Rationale**: per-recipient, per-role tokens prevent the sender-escalation attack (deviation 2). GET is
  side-effect free, so scanners can't act (deviation 3). Binding to the user yields an accurate audit
  actor (FR-040). The token is never accepted as a login and never sets a session.
- **Rate limiting**: the POST endpoint and the GET endpoint use the existing `rate_limit_request_by_ip`
  domain (as the unauthenticated endpoints in `zerver/views/unsubscribe.py`-style views do) to prevent
  key guessing, which is already infeasible at 160 bits.
- **Lifetime**: tokens are deleted when their held message's content is purged. Content is purged
  immediately for withdrawn and approved items, and after 30 days for rejected/expired ones, so tokens
  last at most about 44 days. After resolution, GET shows only the final state, without content (US6-7).

## R-19: Attachments in held messages

- **Decision**: Add `Attachment.held_messages = ManyToManyField("zerver.HeldMessage")` (like
  `scheduled_messages`). `Attachment.is_claimed()` includes it, so the unused-upload cleanup
  (`do_delete_old_unclaimed_attachments`) keeps files while they are referenced. Removing the M2M on
  reject-purge/withdraw/approve lets normal cleanup take them (spec edge case). Access:
  `validate_attachment_request` in `zerver/lib/attachments.py` gains a branch that allows access when the
  attachment is linked to a pending held message the requester is entitled to see (R-04). It is checked
  *after* the existing message-based checks, so behavior is unchanged for normal attachments.
  `is_realm_public`/`is_web_public` are never set from held messages.
- On approval, `do_send_messages` claims the attachments for the new `Message` as usual.

## R-20: Audit log and analytics (FR-007, FR-028, FR-042)

- **Audit**: settings changes reuse `CHANNEL_PROPERTY_CHANGED` (policy, classifier mode/URL) and
  `CHANNEL_GROUP_BASED_SETTING_CHANGED` (the two group settings), and `REALM_PROPERTY_CHANGED` for
  the organization classifier URL. New `AuditLogEventType` values in a new 1100 block:
  `HELD_MESSAGE_APPROVED = 1101`, `HELD_MESSAGE_REJECTED = 1102`, `HELD_MESSAGE_EXPIRED = 1103`,
  `HELD_MESSAGE_WITHDRAWN = 1104`. `modified_stream` is the channel, `acting_user` is the person (null for
  classifier/expiry), and `extra_data` is `{"held_message_id", "via": "app"|"email"|"classifier"|"system",
  "trusted": bool}`. Withdrawal is a sender action, recorded for completeness.
- **Analytics**: `LoggingCountStat`s in `analytics/lib/counts.py`:
  `held_messages_created::day` (RealmCount) and `held_messages_resolved::day` (RealmCount, subgroup
  `"<state>:<via>"`, e.g. `approved:email`, `rejected:classifier`). These give per-day counts,
  approve/reject ratio, classifier share and email share. **Median time to resolution** cannot be a
  count. It is computed from `HeldMessage(date_sent, resolved_at)`, which keeps metadata after content
  purge, in a new section of the server activity report (`analytics/views/` support/activity pages).
  `HeldMessage` rows are deleted only with the realm or sender.

## R-21: Export, import, user and realm deletion (FR-043)

- **Decision**: Add `zerver_heldmessage`, `zerver_heldmessageevent` and
  `zerver_attachment_held_messages` to `zerver/lib/export.py` (realm config, like
  `zerver_scheduledmessage` and `custom_fetch_scheduled_messages`) and to `zerver/lib/import_realm.py`
  (id remapping for sender, stream, recipient, claimed_by, resolved_by, delivered_message). Tokens are
  **not** exported: they are credentials. `HeldMessageReviewerNotificationState` is not exported either.
  The single-user export (`export_single_user`) includes the user's own held messages as sender. User and
  realm deletion: `on_delete=CASCADE` from sender/realm. Reviewer FKs (`claimed_by`, `resolved_by`, event
  `acting_user`) use `SET_NULL` so a reviewer's deletion doesn't erase the history.
- Update `zerver/lib/export.py` table lists that must enumerate all tables (`NON_EXPORTED_TABLES` for
  tokens/notification state). The test `test_export_realm_with_*` exhaustiveness check enforces this.

## R-22: Pending-limit and rate limits (FR-015)

- `settings.MAX_PENDING_HELD_MESSAGES_PER_USER = 20` in `default_settings.py`. It is checked in
  `do_hold_message` under a `select_for_update` on the sender's `UserProfile` row to avoid concurrent
  overshoot. Error `HELD_MESSAGE_LIMIT_REACHED`: "You have too many messages waiting for review." Bulk
  actions are capped at 50 by the endpoint's parameter validation (`Json[list[int]]` with `max_length=50`).

## R-23: Documentation

- API: `zerver/openapi/zulip.yaml` documents all endpoints, events, `/register` fields, the changed
  `POST /messages` response, and the new stream fields, with `**Changes**: New in Zulip 12.0 (feature
  level 527)` notes. `api_docs/changelog.md` feature-level entry. `version.py` `API_FEATURE_LEVEL` bump
  (rules in `.claude/rules/api-changelog.md`).
- Help center (`starlight_help/src/content/docs/`): new `message-review.mdx` (configure),
  `review-messages.mdx` (reviewers: queue, claim, hand off, approve & trust, email links), and
  `messages-waiting-for-review.mdx` (senders). Plus cross-links from `channel-permissions.mdx`,
  `moderating-open-organizations.mdx` and the sidebar index. Following `docs/documentation/helpcenter.md`.
- Developer docs: a short section in `docs/subsystems/sending-messages.md` on where the hold happens,
  and the new supervisor process in `docs/production/` process lists if those enumerate daemons.
- Production: `docs/production/deployment.md` (or the outgoing-proxy doc section) notes that classifier
  requests use the outgoing proxy and `allow_addresses`.
