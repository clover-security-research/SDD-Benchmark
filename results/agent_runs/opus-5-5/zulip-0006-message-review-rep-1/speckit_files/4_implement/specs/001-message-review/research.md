# Research: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-12

Nobody was available to answer questions during planning. Every open
point below was decided by the planner, based on the existing code
cited in each entry. Entries marked **(confirm with maintainers)**
should be raised on chat.zulip.org before implementation, per
AGENTS.md "When to Pause and Discuss" (database migrations, an API
change that may not be compatible, and security-sensitive code).

---

## R1. Where held messages live: a separate table, not a flagged `Message`

- **Decision**: Store held messages in a new `HeldMessage` table
  (modeled on `ScheduledMessage` in `zerver/models/scheduled_jobs.py`).
  No `Message`, `UserMessage` or `ArchivedMessage` row exists for a
  held message until approval. Approval creates a normal message
  through `check_message` + `do_send_messages`, the same path
  `send_scheduled_message` in `zerver/actions/scheduled_messages.py`
  uses.
- **Rationale**: The central guarantee (FR-010, SC-003) is that held
  content shows up nowhere except for the sender and the item's
  reviewers. Every existing read path (message fetch, narrow/search,
  unread counts, Inbox, Recent conversations, digests, missed-message
  emails, push, `get_messages_backend`, export, retention, the
  `message` event) reads `Message`/`UserMessage`. If held messages are
  not in those tables, each of those paths is safe without changes.
  A flag on `Message` would mean adding a filter to every one of those
  paths, plus any path added later. That is the kind of mistake that is
  easy to make and hard to notice, which AGENTS.md says the design
  should prevent.
- **Alternatives considered**:
  - A `Message` with a `held` flag and no `UserMessage` rows for other
    users: search and the `messages` endpoint for channels with public
    history read `Message` directly, so it leaks unless every
    query is filtered. Rejected.
  - Reusing `ScheduledMessage` with a new `delivery_type`: its API
    (`/scheduled_messages`), events and web UI assume only the sender
    can see a row, and it has no claim, version or history fields.
    Bolting reviewer access onto it would weaken a model that is
    currently private to its owner. Rejected. The new model copies its
    shape instead.

## R2. Where the hold decision is made

- **Decision**: `check_message` (`zerver/actions/message_send.py`)
  evaluates the review policy *after* all existing channel access and
  `can_send_message_group` checks (FR-008). It records the result as a
  new `SendMessageRequest.held_for_review: bool`. A new function,
  `send_or_hold_message()` in `zerver/actions/message_review.py`,
  either calls `do_send_messages` or creates a `HeldMessage`. It
  returns `SentMessageResult | HeldMessageResult`. `do_send_messages`
  asserts that no request has `held_for_review=True`, so an entry point
  that forgets to handle holding fails loudly in tests rather than
  silently delivering the message.
- Entry points that carry user-authored channel content and must use
  `send_or_hold_message`:
  - `check_send_message` (API `POST /messages`, outgoing-webhook bot
    replies in `zerver/lib/outgoing_webhook.py`, email replies in
    `send_mm_reply_to_stream`)
  - `check_send_stream_message` and `check_send_stream_message_by_id`
    (incoming webhooks via `zerver/lib/webhooks/common.py`)
  - `email_mirror.send_zulip` (email gateway; it calls
    `internal_send_stream_message` with the real user as sender)
  - `send_scheduled_message` (a scheduled message is delivered into
    a channel that has review enabled).
- **Never held** (FR-006): senders where `is_cross_realm_bot` /
  system bots (Notification Bot, Welcome Bot), realm owners, admins
  and moderators. Bots are evaluated using their `bot_owner`'s role,
  group memberships and account age. This matches how
  `check_stream_access_based_on_can_send_message_group` in
  `zerver/lib/streams.py` treats bots. For `forged` sends
  (`can_forge_sender`), the policy is evaluated for the effective
  `sender`.
- **Cost when review is off**: the first check is
  `stream.review_policy == ReviewPolicyEnum.off`, a field on the
  already-loaded `Stream`. This adds no queries (SC-010).
- **Return values**: webhooks and `check_send_stream_message` return
  `int | None` message IDs today. Their callers only log or ignore the
  ID. They will treat a held result as "accepted"; webhook responses do
  not change.
- **Alternatives considered**: Hooking into `do_send_messages`. It is
  batched and also used for system/internal messages, and its contract
  is that it creates `Message` rows. Rejected.

## R3. Policy evaluation details

- **Decision**:
  - `guests`: `sender.is_guest` (for bots, the owner).
  - `new_members`: guest, **or** `is_provisional_member` semantics
    (`date_joined` younger than `realm.waiting_period_threshold` days),
    evaluated at send time.
  - `everyone`: everyone who is not exempt.
  - Exempt under every policy: owners, admins and moderators, Zulip
    system bots, and members of `can_skip_review_group` (recursive
    membership, via the existing `user_has_permission_for_group_setting`
    helpers).
  - A deactivated `can_skip_review_group` named group is treated as
    Nobody (spec edge case).

## R4. Review-group and skip-review-group settings

- **Decision**: Add two `Stream` group-permission settings to
  `Stream.stream_permission_group_settings`:
  - `can_review_messages_group`
    (`allow_nobody_group=True, allow_everyone_group=False`, default
    Nobody)
  - `can_skip_review_group`
    (`allow_nobody_group=True, allow_everyone_group=True`, default
    Nobody)

  They use the same picker, API (`group-setting-values`), events and
  audit logging (`CHANNEL_GROUP_BASED_SETTING_CHANGED`) as other
  channel settings.
- **Default "channel administrators" (FR-003, AS 7.5)**: The default
  is stored as Nobody. When a request changes `review_policy` from
  `off` to anything else and the effective review group would be
  Nobody, the server copies the channel's current
  `can_administer_channel_group` value into `can_review_messages_group`
  in the same transaction. A named group is referenced directly; an
  anonymous group is copied into a new anonymous group. Both changes
  are audit-logged. The web UI pre-fills the picker with "Channel
  administrators". Setting the group to Nobody while the policy is not
  `off` is refused, and so is turning review on while an explicitly
  sent review group is Nobody.
- **Rationale**: Avoids a migration that would create one anonymous
  group per existing channel. There are millions of streams on Zulip
  Cloud. Turning review on is the only moment the default matters.
- **Alternatives considered**: A nullable FK meaning "same as
  administrators". This would break the uniform
  `GroupPermissionSetting` machinery (API, events, web settings code).
  Rejected.
- **`allow_everyone_group=False` for reviewers**: this matches
  `can_administer_channel_group`. Content access through review must
  never extend to guests via "Everyone". As with
  `stream_permission_group_settings_requiring_content_access`, guests
  are not granted access via system groups.
- **Reviewer access does not grant ordinary channel access** (spec
  assumption): `can_review_messages_group` is **not** added to
  `stream_permission_group_settings_granting_metadata_access` or to the
  content-access lists.

## R5. Approve & trust and the trusted-senders group

- **Decision**: Add a nullable
  `Stream.review_trusted_senders_group` (FK `NamedUserGroup`,
  `on_delete=SET_NULL`) that identifies the channel's dedicated group.
  - On the first Approve & trust with skip-review = Nobody,
    `do_create_user_group` creates
    "<channel name> trusted senders". Its `can_manage_group` and
    `can_add_members_group` are set to a copy of the channel's
    `can_administer_channel_group`. The new group is set as
    `can_skip_review_group` and as `review_trusted_senders_group`, all
    in the same transaction as the approval.
  - Reviewers may add members **only** when
    `can_skip_review_group_id == review_trusted_senders_group_id`. In
    that case `bulk_add_members_to_user_groups` is called with
    `acting_user=reviewer`, so the membership change gets the usual
    `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` audit entry (US4 AS5).
  - Any other named group: offered only if the reviewer passes the
    group's `can_add_members_group` check (`access_user_group_for_update`
    with `permission_setting="can_add_members_group"`).
  - System (role) groups: never offered.
  - Anonymous group values: offered only to reviewers who can
    administer the channel. The update goes through
    `do_change_stream_group_based_setting`.
- **Name collisions**: if "<channel name> trusted senders" already
  exists, suffix " (2)", " (3)", and so on. The group is not renamed
  when the channel is renamed.
- **Rationale**: the spec's "Decisions that deviate from the PRD"
  require that reviewers bypass group permissions only for the
  dedicated group.

## R6. Concurrency and version binding (FR-020, FR-023, US3 AS9)

- **Decision**: Every state change runs in
  `transaction.atomic(durable=True)` with
  `HeldMessage.objects.select_for_update().get(id=...)`. This is the
  same pattern `do_update_message` and the scheduled-message paths
  use. `HeldMessage.version` is a positive integer that increments on
  each sender edit (content or topic, which includes attachment
  changes, since attachments are claimed from content). Resolve,
  hand-off and one-click confirm requests must send the `version`
  they displayed. If it does not match, the server returns error code
  `HELD_MESSAGE_VERSION_MISMATCH` with the current item. Classifier
  verdicts carry the version they were computed for and are ignored,
  apart from a history entry, if it is stale.
- **Losers get context**: the error code `HELD_MESSAGE_ALREADY_RESOLVED`
  (or `HELD_MESSAGE_CLAIMED`) includes `resolved_by`/`claimed_by` and a
  timestamp (FR-037, US3 AS9).

## R7. Claim lapse, expiry, retention, digests, retries: one periodic daemon

- **Decision**: A claim is active iff `claim_expires_at > now()`. All
  permission checks use this, so a lapsed claim is treated as
  unclaimed immediately, even before cleanup runs. A new management
  command, `process_message_review_jobs`, runs as a supervisor program
  next to `zulip_deliver_scheduled_messages`
  (`puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`)
  and loops once a minute. Each pass it:
  1. clears lapsed claims and sends `held_message` update events
     (US3 AS3; the sender's label returns to "Waiting for review");
  2. expires pending items older than 14 days (`reason="Expired"`,
     actor = system; FR-028);
  3. deletes the content and rendered content of rejected/expired
     items older than 30 days and withdrawn items immediately (the
     withdraw path itself also clears content; this step is a safety
     net). The metadata row stays for analytics and the audit log
     (FR-027);
  4. sends the sender's "waiting for review" email for items pending
     15 minutes whose sender has been idle (one per item, tracked with
     `sender_email_sent`; FR-014);
  5. sends reviewer digests at most every 10 minutes per reviewer,
     tracked by `UserProfile`-keyed rows in `MessageReviewDigestState`
     (FR-040);
  6. re-enqueues classifier retries whose `classifier_retry_at` has
     passed (FR-031).
- **Rationale**: Mirrors `deliver_scheduled_messages`
  (`zerver/management/commands/deliver_scheduled_messages.py`), the
  established pattern for minute-granularity server jobs. Lazy claim
  evaluation keeps correctness independent of daemon latency.
- **Alternatives considered**: `ScheduledEmail` for the sender email.
  It is keyed to users, not objects, and cancelling it on
  resolve/withdraw is awkward. Delayed RabbitMQ messages: Zulip's queue
  has no delayed delivery. Both rejected.

## R8. Classifier: queue worker + Smokescreen

- **Decision**: A new queue `message_review_classifier`, processed by a
  `MessageReviewClassifierWorker` in
  `zerver/worker/message_review_classifier.py`, modeled on
  `zerver/worker/outgoing_webhooks.py`. Requests use
  `OutgoingSession(role="message_review_classifier", timeout=10)` from
  `zerver/lib/outgoing_http.py`. That session forces requests through
  the Smokescreen proxy in production, so classifier traffic gets the
  same SSRF protection as outgoing webhooks (FR-032). Operators allow
  internal classifier addresses with `[http_proxy] allow_addresses`,
  as documented in `docs/production/deployment.md` "Customizing the
  outgoing HTTP proxy". That doc gets a classifier example.
- **Retry policy (FR-031)**: on a connection error, timeout, or HTTP
  5xx, set `classifier_retry_at = now + 30s` once. The daemon (R7)
  re-enqueues it. A second failure, a 4xx, or an invalid response body
  stores `classifier_error` on the item and leaves it for humans.
- **Test button**: `POST /message_review/classifier/test` runs the
  request synchronously in the web request with the same session and
  the fixed sample payload, and returns status, elapsed ms and the
  first 2,000 characters. It is rate-limited per user
  (`RateLimitedUser` with a new `message_review_classifier_test` domain)
  so it cannot be used as a high-rate proxy probe.
- **Authentication of Zulip to the classifier (planner decision)**:
  each configured URL (the org default, and each channel override) has
  a server-generated random `token`, included in the JSON payload,
  following the outgoing-webhook `token` convention. It is shown only
  to the users who can edit that URL. Without this, anyone who learns a
  classifier URL could post verdict-shaped traffic at it. The token
  costs little and matches existing practice.
- **Ignored**: verdicts for outdated versions or non-pending items
  (history entry only).

## R9. One-click email links (FR-035–FR-039)

- **Decision**: A new model `HeldMessageActionLink` with fields
  `(held_message, recipient UserProfile, role ∈ {reviewer, sender},
  token_hash, created, expires_at)`. Tokens are 32 random bytes
  (`secrets.token_urlsafe`). Only the SHA-256 hash is stored, so a
  database read does not yield working links. Links are served by
  non-API web views under `/review/link/<token>/`:
  - `GET` renders the landing page (template
    `templates/zerver/message_review/action_link.html`). It shows the
    current version, a "changed since this email" flag (the email
    embeds the version it showed), the allowed actions, and a POST
    form with a CSRF token. `GET` never changes state (FR-036).
  - `POST` (with `action`, `version`) re-checks validity and runs the
    same `do_resolve_held_message` / `do_withdraw_held_message` action
    as the API, with `acting_user=recipient` and
    `via=HeldMessageResolutionChannel.EMAIL` (FR-039).
  - On every use, validity requires: not expired (≤14 days), the item
    is pending, the recipient is active, and the recipient is still
    authorized for the action (re-evaluated, not cached; FR-038).
- **Attachments on the landing page**: the page renders attachments as
  file names, not images. Unauthenticated access to uploads would need
  a new signed-URL scheme, which is out of scope. "Open" links to the
  Review queue after sign-in.
- **Alternatives considered**: `confirmation.models.Confirmation`. It
  stores keys in plaintext, has a single generic `content_object`, and
  no recipient/role, so the per-recipient, per-role scoping the spec
  requires would live outside it anyway. Rejected in favor of a small
  dedicated model. The landing-page view reuses the
  `render(... "zerver/..._link_error.html")` style of
  `zerver/views/unsubscribe.py` for invalid links.

## R10. Attachments (spec edge case "Attachments in held messages")

- **Decision**: Add `Attachment.held_messages =
  ManyToManyField("zerver.HeldMessage")` (mirrors `scheduled_messages`)
  and maintain it with the same `do_claim_attachments` logic that
  scheduled messages use.
  - Extend `validate_attachment_request` (`zerver/lib/attachments.py`):
    if no existing rule grants access, allow it when the user is
    authorized to review a *pending* held message that references the
    attachment. The owner is already allowed.
  - Extend `get_old_unclaimed_attachments` and `Attachment.is_claimed`
    so attachments referenced by held messages are not deleted.
  - On approval, attachments are claimed by the new `Message` through
    the normal send path.
- **Rationale**: Keeps the existing realm-public/subscription rules
  untouched. The new rule only adds access for authorized reviewers.

## R11. Notifications

- **Mentions (FR-041)**: held messages are rendered with
  `render_incoming_message`, so reviewers see formatted content, but
  nothing from the rendering result's mention data is used. No
  `UserMessage` rows, no `missedmessage_*` queue events, no alert-word
  processing. On approval, `check_message` re-renders the approved raw
  content at delivery time, as `send_scheduled_message` does, and the
  normal pipeline handles mentions. Link previews are not fetched while
  held (`no_previews=True` when rendering the held copy).
- **Reviewer push (FR-040)**: a new push payload type
  `"message_review"` with `realm`, `channel_ids`/`channel_names` and
  `count`, with no content. It is sent through
  `zerver/lib/push_notifications.py` to reviewers who have
  `enable_message_review_push_notifications` turned on.
  **(confirm with maintainers)** Older mobile clients must ignore
  unknown types. This needs verification against the Flutter app,
  which is out of scope for this repo per the spec.
- **User settings**: `enable_message_review_email_notifications` and
  `enable_message_review_push_notifications`. Both are `BooleanField`
  with default `True` on `UserBaseSettings`
  (`zerver/models/users.py`). They are added to the notification
  settings list so they appear in the API, events, and the web
  notification settings UI.
- **Rejection / expiry notice to sender (FR-027)**: a Notification Bot
  DM to the sender, matching `send_failed_scheduled_message_notification`
  ("Your message to #**channel** was not approved"), with the reason
  and the sender's original content quoted. The DM has a single
  recipient, so no one else sees the content. The `held_messages`
  remove event also carries the final state so the web UI can update
  its label immediately.

## R12. Sender view of held messages (FR-011)

- **Decision**: Held messages are **not** inserted into `message_store`
  or message lists (avoiding fake IDs leaking into unread counts and
  other client-side surfaces). Instead, a new
  `web/src/held_messages_feed_ui.ts` renders them in the sender's
  matching channel/topic view as an indicator block at the bottom of
  the feed, following `web/src/scheduled_messages_feed_ui.ts`. Each one
  shows the label **Waiting for review** / **In review**, with Edit and
  Withdraw actions.
- **Rationale for "at its position"**: approval creates a new message
  ID, so the delivered message appears at the end of the conversation.
  The bottom of the feed is where the held message will be delivered.
  It is shown with the original send time, as FR-024 requires.
- **Delivered timestamp**: approval sets `date_sent` to the original
  send time. Ordering is by message ID, so a delivered message can
  show an earlier timestamp than the message above it. Zulip already
  tolerates this for imported and forged messages. **(confirm with
  maintainers)**: whether to instead show "sent at X, approved at Y".

## R13. Review queue UI (web)

- **Decision**: An overlay at `#review-queue`, following the pattern of
  `scheduled_messages_overlay_ui.ts` and `reminders_overlay_ui.ts`
  (a list of user-specific items with per-item actions). It has a left
  sidebar entry with a live count badge in
  `left_sidebar_navigation_area.ts`. The entry is shown only when
  `is_message_reviewer` or the user has a handed-off claim. Client
  state lives in `web/src/review_queue.ts` and is updated by
  `server_events_dispatch.js`. Settings UI goes in
  `stream_settings` permissions (Review section) and organization
  settings (default classifier).
- **Alternatives considered**: a full-width view like Inbox. It needs
  more navigation plumbing and offers nothing more for a list of action
  items. Rejected for now; it can be revisited after design-partner
  feedback.

## R14. API compatibility of `POST /messages` **(confirm with maintainers)**

- **Decision**: When held, `POST /messages` returns `result: "success"`
  with `held_message_id` and **no** `id`. This is gated by a new
  feature level. Clients that predate the feature never see held
  responses unless a channel administrator turns review on. On Zulip
  Cloud that is additionally limited to design-partner organizations
  (R16).
- **Alternatives considered**: Returning an error code for old
  clients. The send did succeed and the sender can see the item, so
  that would be wrong. Returning a fake `id` is unsafe. Rejected.

## R15. Real-time events

- **Decision**: Two new event types (in `zerver/lib/event_types.py`,
  `zerver/lib/events.py` `apply_event`, and
  `zerver/tests/test_events.py`):
  - `held_messages` (`op: add | update | remove`): sent to the sender
    only. It is the sender-side state, analogous to the
    `scheduled_messages` event.
  - `review_queue` (`op: add | update | remove`, plus
    `count` summaries): sent to the item's current reviewers (members
    of `can_review_messages_group`, computed with
    `get_recursive_group_members`) and its claimer. The sender is
    excluded (FR-034).
  - When a user stops being a reviewer of a channel, or a hand-off
    recipient becomes ineligible, they receive `review_queue` remove
    events for the affected items and any claim they held is released.
    This happens in the actions that change group membership,
    subgroups, the channel's `can_review_messages_group`, user
    deactivation and role changes. To reduce the risk of missing a
    trigger, those actions call one helper,
    `release_unauthorized_review_claims(realm, stream_ids=None)`.
    Server-side authorization is checked on every access regardless,
    so a missed event only leaves a stale entry in that client's
    queue; it never grants access.
- **Register**: `held_messages` (sender's pending list),
  `review_queue_count`, `is_message_reviewer`, and
  `realm_message_review_available`.

## R16. Rollout gating (FR-043)

- **Decision**: A new server setting `MESSAGE_REVIEW_REALM_ALLOWLIST:
  set[str] | None = None` (`zproject/default_settings.py`).
  `None` means every realm (self-hosted default, no configuration
  needed). Zulip Cloud sets the design partners' `string_id`s. Realms
  outside the list get `realm_message_review_available=false`, and
  attempts to set `review_policy` other than `off` fail. Because the
  default policy is `off`, nothing changes for any organization until
  review is turned on.
- **Alternatives considered**: A `Realm` field toggled in `/support`.
  It needs a migration and an API field that would be removed after
  the partner phase. Rejected for a temporary control.

## R17. Audit log and analytics

- **Audit log (FR-007, FR-029, FR-039)**:
  - Channel settings changes reuse `CHANNEL_GROUP_BASED_SETTING_CHANGED`
    and `CHANNEL_PROPERTY_CHANGED` (review policy, classifier mode/URL).
  - Realm classifier URL changes use `REALM_PROPERTY_CHANGED`.
  - New `AuditLogEventType` values (next free numbers in the 600s
    channel range, to be assigned at implementation): `HELD_MESSAGE_APPROVED`,
    `HELD_MESSAGE_REJECTED`, `HELD_MESSAGE_EXPIRED`,
    `HELD_MESSAGE_WITHDRAWN`, `HELD_MESSAGE_HANDED_OFF`. `extra_data`
    records `held_message_id`, `via` (queue/email/classifier/automatic),
    `version`, `reason`, and `message_id` when approved.
    `acting_user` is the person, or `None` for classifier and system.
- **Analytics (FR-045)**: `LoggingCountStat`s in `analytics/lib/counts.py`:
  `message_review_held::day` (RealmCount) and
  `message_review_resolved:resolution:day` (RealmCount; subgroup is
  `approved_queue|approved_email|approved_classifier|rejected_queue|…|expired`).
  From these, the approve/reject ratio, classifier share and email
  share all follow. The median time to resolution is computed from
  `HeldMessage.date_sent`/`resolved_at`, whose metadata rows are kept
  after their content is deleted. It is exposed via a new
  `get_message_review_stats` helper, used by `/stats` and `/activity`
  support views.

## R18. Withdraw "Restore to compose box" (PRD open question 1)

- **Decision**: The web client already holds the raw content in the
  `held_messages` state. On withdraw it opens compose with that content
  and the same channel/topic, reusing `compose_actions.start` with
  content, as the scheduled-message "edit" flow does. No server change
  is needed.

## R19. Constitution

- **Finding**: `.specify/memory/constitution.md` is still the
  unfilled Spec Kit template, with placeholder principles only.
- **Decision**: Use the repository's own binding rules as the gates:
  `AGENTS.md`, `.claude/rules/*.md`, and the docs they cite
  (`docs/contributing/commit-discipline.md`,
  `docs/subsystems/schema-migrations.md`,
  `docs/documentation/api.md`, `docs/documentation/helpcenter.md`).
  See the Constitution Check in [plan.md](./plan.md).

---

## Maintainer decisions

No maintainer was available to answer the tracked questions while
implementing (`/speckit-implement`, 2026-12-12). For each tracked
item, the planner decision stands and implementation proceeded. Each
item should still be raised on chat.zulip.org before the work is
merged.

| Item | Outcome |
|---|---|
| G3 security design | Planner decision stands: all access rules live in the single-purpose predicates in `zerver/lib/message_review.py`; held content is stored outside `Message`/`UserMessage` (R1). |
| G4 migration plan | Planner decision stands: one schema-only migration using `db_default`, no per-row data migration (R4). |
| G10 cross-subsystem scope | Planner decision stands: delivered in the slices listed in plan.md. |
| R11 push payload type | Planner decision stands: a new counts-only `message_review` payload type. Delivered only to devices whose app registered with the server; older clients are expected to ignore unknown types (to verify against the Flutter app). |
| R12 delivered `date_sent` | Planner decision stands: the delivered message keeps the original send time (FR-024). |
| R14 held `POST /messages` response | Planner decision stands: `held_message_id` and no `id`, gated by the new feature level. |
