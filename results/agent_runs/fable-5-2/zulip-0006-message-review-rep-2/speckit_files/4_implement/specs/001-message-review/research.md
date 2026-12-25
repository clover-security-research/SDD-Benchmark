# Phase 0 Research: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every decision
below was made from the specification and from reading this repository,
and is recorded here so it can be reviewed. Items that
`AGENTS.md` ("When to Pause and Discuss") says deserve a maintainer's
opinion before merging are collected in R-22.

Symbols named below were read in this checkout (base commit `3ed5a54415`,
API feature level 526, Zulip 14.0-dev).

---

## R-01. Where a held message is stored

- **Decision**: A new table `HeldMessage` (`zerver/models/held_messages.py`).
  A held message is **not** a `Message` row until it is approved.
- **Rationale**: FR-010 and SC-002 require that held content is invisible in
  every message surface: narrows, search, unread counts, Inbox, Recent
  conversations, topic lists, notifications, exports. All of those read
  `zerver_message` / `zerver_usermessage` (`zerver/lib/narrow.py`,
  `zerver/lib/message.py`, `zerver/lib/topic.py`, `zerver/lib/export.py`).
  Keeping held content out of those tables makes invisibility a structural
  property rather than a filter that every present and future query must
  remember. `ScheduledMessage` (`zerver/models/scheduled_jobs.py`) is the
  existing precedent for "a message that does not exist yet".
- **Alternatives considered**:
  - *A `Message` row with a "held" flag*: every query on messages would need
    a new predicate, including `Stream.first_message_id`, topic history,
    full-text search and retention; one missed query is a disclosure. Rejected.
  - *Reusing `ScheduledMessage`*: its lifecycle (deliver at a time, fail,
    notify) and visibility (owner only) are different, and it has no state
    machine, claim or version. Rejected.

## R-02. Where the review policy is evaluated on send

- **Decision**: `check_message` (`zerver/actions/message_send.py`) computes
  `SendMessageRequest.held_for_review` as its last step, after every existing
  check has passed. `do_send_messages` diverts flagged requests to a new
  `do_hold_messages_for_review` (in `zerver/actions/held_messages.py`) instead
  of creating `Message` rows. `SentMessageResult` gains
  `held_message_id: int | None`, and `message_id` becomes `int | None`.
- **Rationale**: FR-007 needs evaluation after all checks; the "other routes"
  edge case needs one choke point. Every path that creates a channel message
  goes `check_message` → `do_send_messages`: the API view, scheduled messages
  (`send_scheduled_message`), reminders, the email gateway
  (`zerver/lib/email_mirror.py`), incoming webhooks and outgoing-webhook
  replies (`zerver/lib/webhooks/common.py`, `zerver/lib/outgoing_webhook.py`),
  embedded bots, and `internal_send_*`. Making `message_id` optional means
  mypy forces each of the ~20 callers to decide what a held result means,
  so no route can ignore it silently.
- **Approval path**: approving calls `check_message` again as the original
  sender with `forged_timestamp` set to the original send time and a new
  keyword `review_approved=True` that skips only the hold evaluation. All
  other checks re-run, which implements the FR-029 re-check.
- **Alternatives considered**: evaluating in `send_message_backend` only
  (misses scheduled, email and webhook routes); raising an exception from
  `do_send_messages` (several callers run inside `transaction.atomic`, e.g.
  `send_scheduled_message`, and an exception would roll back the hold).

## R-03. Who is held: `message_review_required_for_sender`

- **Decision**: One function in `zerver/lib/message_review.py`,
  `message_review_required_for_sender(sender, stream, ...) -> bool`, used by
  send, by message edit/move checks (FR-017) and nowhere duplicated:
  1. `False` if the feature is off for the realm (R-20), the policy is `off`,
     or the sender is a cross-realm system bot
     (`is_cross_realm_bot_email`) or one of the realm's internal bots
     (`settings.REALM_INTERNAL_BOTS`).
  2. If the sender is a bot with an owner, evaluate the **owner** instead.
     An ownerless bot is evaluated by its own role and age.
  3. `False` for organization administrators/owners and moderators.
  4. `False` for recursive members of the channel's review group or
     skip-review group.
  5. Policy `guests`: `True` iff guest. Policy `new_members`: `True` iff guest
     or `UserProfile.is_provisional_member` (which already implements
     `Realm.waiting_period_threshold`). Policy `everyone`: `True`.
- **Rationale**: FR-002, FR-006. `is_provisional_member` is the existing
  "new member" concept; reusing it avoids a second threshold.
  `UserGroupMembershipDetails` already caches recursive group IDs inside
  `check_message`, so the send path adds no query when the policy is `off`
  and one cached lookup otherwise.
- **Channel email addresses**: `ChannelEmailAddress.sender` is the user the
  message is posted as. When it is a real user, that user's rules apply. When
  it is the Email Gateway bot (a system bot), rule 1 would exempt every
  email from the internet, which would be a way around review. Decision: for
  email-gateway messages whose sender is the Email Gateway bot, the policy is
  evaluated against `ChannelEmailAddress.creator`; if there is no creator,
  the message is held whenever the policy is not `off`. Recorded in R-22.
- **Alternatives considered**: evaluating a bot by its own role (contradicts
  the spec's Bots edge case).

## R-04. Channel settings

- **Decision**: Four additions to `Stream`, following the existing
  group-permission machinery:
  - `review_policy`: `PositiveSmallIntegerField`, enum `off=1, guests=2,
    new_members=3, everyone=4`, default `off`.
  - `can_review_messages_group`: entry in
    `Stream.stream_permission_group_settings` with `allow_nobody_group=True`
    (needed while the policy is `off`), `allow_everyone_group=False`,
    default `"channel_creator"` for new channels (the same default mechanism
    as `can_administer_channel_group`) and Nobody for channels that exist
    when the migration runs.
  - `can_skip_message_review_group`: entry with `allow_nobody_group=True`,
    `allow_everyone_group=True`, default Nobody. Nobody means "none chosen".
  - `message_review_classifier_mode` (`inherit=1, custom=2, off=3`) and
    `message_review_classifier_url` (see R-13).
  - `trusted_senders_group`: nullable one-to-one FK to `NamedUserGroup`,
    set only by the feature (R-10). Never settable through the API.
- **Validation** (in `zerver/views/streams.py` update/create paths):
  - The policy may be other than `off` only if the resulting review group is
    not Nobody (FR-003). The web app pre-fills the review group picker with
    the channel's current administrators when review is first turned on,
    which is how "defaults to the channel's administrators" is delivered for
    existing channels.
  - `can_review_messages_group`, `can_skip_message_review_group`,
    `review_policy` and both classifier fields are added to a
    content-access-required set. Group settings join
    `Stream.stream_permission_group_settings_requiring_content_access`; the
    non-group fields get the same check
    (`user_has_content_access`) in the update view (FR-004).
  - `can_review_messages_group` is added to
    `stream_permission_group_settings_granting_metadata_access`, because a
    reviewer must be able to see the channel's name and settings.
- **Rationale**: FR-001–FR-005. The existing picker, API value format
  (`group-setting-values`), audit event
  (`CHANNEL_GROUP_BASED_SETTING_CHANGED`), import/export handling and
  frontend widgets (`settings_components.ts`, `stream_edit.ts`) all key off
  `stream_permission_group_settings`, so the two groups get them for free.
- **Why `review_policy` is included in the content-access set**: on a private
  channel, switching the policy from `everyone` to `off` (or widening the
  skip group) releases future messages unreviewed; switching it on diverts
  them to the review group. The spec lists the three content-exposing
  settings; the policy is added here as the same class of change.
- **Alternatives considered**: a nullable FK for the skip-review group
  (breaks the invariant that group settings are never null, which the API
  schema and frontend rely on).

## R-05. Review access: `access_held_message_for_review`

- **Decision**: One function family in `zerver/lib/message_review.py` is the
  only way views and actions obtain a `HeldMessage`:
  - `access_held_message_as_sender(user, id, lock=...)`: sender only.
  - `access_held_message_for_review(user, id, lock=...)`: allowed iff the user
    is active, is **not** the sender (FR-036), and is either (a) a recursive
    member of the channel's `can_review_messages_group` right now, or (b) the
    current, unexpired claim holder where the claim came from a hand-off and
    the user can still read the channel (`user_has_content_access`).
  - Both raise the same "Invalid held message ID" error for missing and
    forbidden items so existence is not disclosed.
  - `get_review_capabilities(user, held_message)` returns which actions are
    permitted (`approve`, `approve_and_trust`, `reject`, `claim`, `release`,
    `hand_off`); views, the queue payload, the email page and bulk actions
    all use it, so the offered and accepted actions cannot diverge.
- **Rationale**: FR-019 ("checked at the moment of every view and action"),
  FR-025, FR-036. `AGENTS.md` asks that access control not be duplicated.
- **Organization administrators** get no access by role: FR-022 lets them
  release a claim through a separate endpoint that returns no item content.
- **Alternatives considered**: caching reviewer sets (stale on group change,
  which is exactly the case FR-049 and the "removed while holding a claim"
  edge case care about).

## R-06. States, versions and concurrency

- **Decision**: `HeldMessage.state` ∈ `pending, approved, rejected,
  withdrawn, expired`; all others are terminal. `HeldMessage.version` starts
  at 1 and increments on every sender edit. Every mutating action runs in
  `transaction.atomic(durable=True)` and takes
  `select_for_update()` on the `HeldMessage` row first; it then re-checks
  state, claim and version before changing anything.
- **Version binding (FR-028, SC-006)**: approve, approve & trust and reject
  require an `expected_version` parameter (queue, bulk and email form). A
  mismatch fails with error code `HELD_MESSAGE_CHANGED` and the response
  carries the current item. Classifier verdicts carry the version they were
  computed for and are dropped if it differs (FR-039). Reject is also
  version-bound so a reviewer never rejects text they did not see.
- **Simultaneous attempts (FR-023)**: the row lock serialises them; the loser
  sees the post-commit state and gets `HELD_MESSAGE_ALREADY_CLAIMED` (with the
  claimer's user ID) or `HELD_MESSAGE_ALREADY_RESOLVED` (with state and time).
- **Rationale**: `check_update_message` uses the same
  `transaction.atomic(durable=True)` plus row-lock pattern
  (`access_message(..., lock_message=True)`), and `prev_content_sha256` is
  the existing precedent for "apply only to what I saw".
- **Alternatives considered**: a content hash instead of a counter (cannot
  express topic or attachment changes without hashing all of them; a counter
  is simpler and is also what the classifier contract needs).

## R-07. Claims, lapse and hand-off

- **Decision**: Claim state lives on the row: `claimed_by`, `claimed_at`,
  `claim_expires_at`, `claim_via_handoff` (bool). A claim is *effective* iff
  `claim_expires_at > now` and the holder still passes R-05. Effectiveness is
  computed at read time by one helper (`get_effective_claim`), so a lapsed or
  invalid claim never blocks anyone even if cleanup has not run yet.
  `claim_expires_at` is reset to now + 30 min by claim, hand-off receipt and
  any failed/successful action by the claimer; viewing does not reset it.
- **Eager cleanup** so the sender's label and other reviewers update:
  - The periodic job (R-15) clears lapsed claims and sends events.
  - A `deferred_work` event `release_ineligible_review_claims` is queued on
    commit from user-group membership changes
    (`zerver/actions/user_groups.py`), `do_change_stream_group_based_setting`
    for the review group, user deactivation and unsubscription from a private
    channel. It re-evaluates effective claims for the realm.
- **Hand-off target (FR-024)**: active, human or bot is irrelevant but must
  not be the sender; reviewer of at least one channel in the realm; passes
  `user_has_content_access` for the item's channel. All failures return one
  explanatory error per cause.
- **Alternatives considered**: a separate `HeldMessageClaim` table (no need;
  at most one claim exists and history is recorded in R-08).

## R-08. History and audit

- **Decision**: `HeldMessageHistory` rows are append-only (no update or
  delete code path; rows are removed only when the realm or held message row
  is deleted). Event types: `held, edited, claimed, released, claim_lapsed,
  handed_off, classified, classifier_failed, approved, rejected, expired,
  withdrawn`. Each has `actor` (nullable), `route` (`queue, email,
  classifier, system`), `version`, and `extra_data` JSON (hand-off from/to
  and note, classifier verdict/reason/error, rejection reason). History
  never stores message content.
- **`RealmAuditLog`** new event types (`AuditLogEventType`, next free block
  1100–1105): `HELD_MESSAGE_APPROVED`, `HELD_MESSAGE_REJECTED`,
  `HELD_MESSAGE_EXPIRED`, `HELD_MESSAGE_WITHDRAWN`,
  `CHANNEL_REVIEW_SETTINGS_CHANGED` (policy and classifier fields; old/new
  values), `REALM_MESSAGE_REVIEW_CLASSIFIER_CHANGED`. `extra_data` holds
  held message ID, route and, for email, the link recipient; never content
  and never the full classifier URL's credentials (R-13). Group changes reuse
  `CHANNEL_GROUP_BASED_SETTING_CHANGED`; trust reuses
  `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` with `acting_user` = reviewer
  (already written by `bulk_add_members_to_user_groups`).
- **Rationale**: FR-027, FR-053. Two stores because the item history is
  reviewer-visible product data, while `RealmAuditLog` is the
  administrator-facing log the spec names.

## R-09. Sender view, edit and withdraw

- **Decision**:
  - The sender's pending items are part of `/register` state
    (`held_messages`, at most `MAX_PENDING_HELD_MESSAGES_PER_USER`) and are
    kept live with `held_message` events (contract: `contracts/events.md`).
    The sender payload is built by a dedicated serializer
    (`held_message_to_sender_dict`) containing only: id, channel, topic,
    content, rendered content, send time, version, `review_state`
    (`waiting` | `in_review`), and after resolution the outcome and
    rejection reason. It has no reviewer, note, history or classifier fields
    (FR-014). A separate serializer builds the reviewer payload; they share
    no code path that could leak a field.
  - The web app renders them in the message feed the way locally echoed
    messages are rendered (`web/src/echo.ts`), inserted in matching narrows
    after the last server message, with a "Waiting for review"/"In review"
    label and Edit/Withdraw controls.
  - Edit = `PATCH /held_messages/{id}` → `check_message` again as the sender
    (same checks as a new message, FR-012) → update row, bump version, reset
    classifier fields, re-enqueue classifier, send events. If after the edit
    the sender would no longer be held (e.g. they were trusted meanwhile),
    the item still stays pending (spec edge case "sender becomes exempt").
    The channel cannot be changed by an edit.
  - Withdraw = `DELETE /held_messages/{id}`: state `withdrawn`, content,
    rendered content and topic blanked, attachments released and deleted
    (R-12). "Restore to compose box" is implemented in the web app from the
    content it already holds at the moment of withdrawal; the server keeps
    nothing.
- **Pending cap (FR-016)**: `settings.MAX_PENDING_HELD_MESSAGES_PER_USER = 20`,
  checked in `do_hold_messages_for_review` under a lock on the sender's
  `UserProfile` row to make the cap exact under concurrent sends.

## R-10. Approve & trust

- **Decision**:
  - Permitted iff the reviewer is in the channel's review group (not a
    hand-off recipient) **and** either
    (a) `stream.can_skip_message_review_group` is Nobody (a dedicated group
    will be created), or
    (b) it is exactly `stream.trusted_senders_group` (the dedicated group), or
    (c) it is a non-system `NamedUserGroup` on which the reviewer already
    passes the existing add-members check
    (`can_add_members_group` / `can_manage_group` via
    `zerver/lib/user_groups.py`).
    System role groups and anonymous (unnamed) setting groups always fail.
  - Creating the dedicated group: `NamedUserGroup` named
    `"<channel name> trusted senders"`; if that name is taken, append
    `" (2)"`, `" (3)"`, … An existing group is never looked up by name. Its
    `can_manage_group` is a copy of the channel's current
    `can_administer_channel_group` value; all its other permission settings
    are Nobody / defaults. `stream.trusted_senders_group` and
    `stream.can_skip_message_review_group` are set to it, with normal events
    and audit entries.
  - Order inside one transaction: approve (deliver) first, then add the
    member. If delivery fails nothing is trusted.
- **Known limitation**: the dedicated group's managers are a snapshot of the
  channel's administrators at creation; later changes to the channel's
  administrators are not mirrored. Organization administrators can always
  manage it. Recorded in R-22.
- **Rationale**: FR-031, FR-032, spec deviation 6.

## R-11. Mentions and notifications of a held message

- **Decision**: Nothing is notified while held, because no `Message` or
  `UserMessage` rows exist and no `message` event is sent. On approval the
  message goes through the full `do_send_messages` pipeline, so mentions,
  group mentions, alert words, push and email notifications happen then.
  `HeldMessage.has_mention` is computed from the `MessageRenderingResult` at
  hold and edit time and is exposed only in the reviewer payload (FR-011).
- **Rendering**: content is rendered at hold/edit time with
  `render_message_markdown` and stored (`rendered_content`,
  `rendered_content_version`) for the sender, reviewers and email pages. URL
  previews and thumbnails are not generated until delivery.

## R-12. Attachments

- **Decision**:
  - `Attachment.held_messages = ManyToManyField("zerver.HeldMessage")`,
    mirroring `Attachment.scheduled_messages`; claimed at hold and edit time
    from `rendering_result.potential_attachment_path_ids` restricted to the
    sender's own uploads (as `do_claim_attachments` does).
  - `validate_attachment_request` (`zerver/lib/attachments.py`) gains one
    branch: a non-owner may read an attachment if it is linked to a held
    message that `access_held_message_for_review` grants them and whose
    content has not been deleted. `is_realm_public` is computed only from
    `Message` rows, so a held attachment is never realm-public.
  - `get_old_unclaimed_attachments` must also require `held_messages=None`;
    otherwise the weekly cleanup would delete files of pending items.
  - On withdrawal and on retention deletion the link is removed and any
    attachment left with no message, scheduled message or held message is
    deleted immediately (same deletion helper as
    `do_delete_old_unclaimed_attachments`).
  - The email action page shows attachment names and sizes only; download
    requires sign-in.
- **Rationale**: the Attachments edge case; FR-034.

## R-13. Classifier requests

- **Decision**:
  - All requests use `OutgoingSession` (`zerver/lib/outgoing_http.py`) with
    `role="message_review_classifier"`, `timeout=10`, and
    `allow_redirects=False`. `OutgoingSession` routes through the Smokescreen
    proxy, which by default refuses loopback, private, link-local and cloud
    metadata addresses and is the operator's single place to approve internal
    destinations (`[http_proxy] allow_addresses / allow_ranges` in
    `/etc/zulip/zulip.conf`, `docs/production/deployment.md`). The proxy
    checks the address it actually connects to, so DNS tricks do not bypass
    it. A 3xx answer is treated as a classifier error (FR-041).
  - **Fail closed without the proxy**: if the outgoing proxy has been
    disabled (`http_proxy.host` empty) and
    `settings.MESSAGE_REVIEW_CLASSIFIER_ALLOW_WITHOUT_PROXY` is not set,
    saving, testing and calling classifiers are refused with an explanatory
    error. In the development environment, where `OutgoingSession` uses no
    proxy, the same code path applies an in-process check that every
    resolved address is global (`ipaddress.ip_address(...).is_global`)
    unless the host is listed in the setting below, so behaviour can be
    tested.
  - **URL validation at save and at use**: scheme must be `https`; `http` is
    accepted only for hosts in
    `settings.MESSAGE_REVIEW_CLASSIFIER_INTERNAL_HOSTS` (operator-approved
    internal destinations, FR-042). No userinfo (`user:pass@`) in the URL,
    length ≤ 2048, must parse with a host. Syntactic IP-literal hosts that
    are not global are refused immediately with an explanation, without a
    request (acceptance scenario 6.6); hostnames that resolve internally are
    refused by the proxy at request time and reported the same way.
  - **Request**: `POST` JSON per `contracts/classifier-webhook.md`, with
    header `X-Zulip-Message-Review-Token` (a per-configuration random secret
    shown once in settings) so the classifier can authenticate the server.
  - **Response handling**: body read is capped at 64 KiB; must be JSON with
    `verdict` ∈ `approve | reject | review` and optional string `reason`
    (truncated to 500 chars). Anything else is an error (FR-040).
  - **Execution**: a new queue worker `message_review_classifier`
    (`zerver/worker/message_review_classifier.py`), modelled on
    `zerver/worker/outgoing_webhooks.py`. Events carry
    `(held_message_id, version, attempt)`. Connection errors and 5xx get one
    retry: the worker records `classifier_retry_at = now + 30s` and the
    periodic job (R-15) re-enqueues it. Timeouts, 4xx, unreadable answers and
    the second failure are final: `classifier_status = failed`, error text
    stored for reviewers, history entry, event to reviewers.
  - **Applying a verdict**: lock the row; apply only if state is `pending`,
    `version` matches and there is no effective claim (FR-039, scenario 6.8).
    `approve`/`reject` call the same `do_approve_held_message` /
    `do_reject_held_message` as humans with `route=classifier`, `actor=None`.
    If the approval's re-check fails (sender can no longer post) the item
    stays pending with the failure shown.
  - **Test (FR-043)**: `POST /streams/{id}/message_review_classifier/test`
    and the realm-level equivalent send a fixed sample payload through the
    same function and return `{ok, status_code, duration_ms, body_preview}`
    where `body_preview` is the first 2,000 characters, returned as a JSON
    string and inserted by the web app as text (never as HTML). Rate limit:
    new `RateLimitedUser` domain `message_review_classifier_test`
    (`DEFAULT_RATE_LIMITING_RULES`: 5 per minute, 30 per hour).
- **Which classifier applies (FR-037)**:
  `get_effective_classifier(stream)` →
  `custom` ⇒ channel URL; `off` ⇒ none; `inherit` ⇒ realm default **only if**
  the channel is public (`not invite_only`) or
  `stream.message_review_classifier_inherit_confirmed` is true. That boolean
  is set only by an update that passed the FR-004 content-access check.
  The stream API object includes a computed, read-only
  `message_review_effective_classifier` (`"none" | "channel" |
  "organization"` plus the host name) so the Review section always shows
  where held messages go.
- **Secrecy of the URL**: the classifier URL and token are returned in API
  payloads only to users who can administer the channel (URL may embed a
  path secret). Others see only the effective mode. Audit entries record the
  URL's scheme and host, not path or query.
- **Alternatives considered**: calling `requests` directly with an
  in-process IP blocklist (re-implements Smokescreen and is vulnerable to
  DNS rebinding between check and connect); following redirects through the
  proxy (safe against internal targets but lets a public classifier forward
  held content to an arbitrary third party unseen; refused for simplicity).

## R-14. Email action links

- **Decision**: New model `HeldMessageEmailLink` (not `Confirmation`):
  one row per (held message, recipient, role), `role` ∈ `sender | reviewer`,
  storing `token_hash` = SHA-256 of a 32-byte `secrets.token_urlsafe` token.
  The raw token exists only in the email. The role and recipient are read
  from the row, never from the URL; the URL's `action` segment only
  pre-selects a radio button.
  - `GET /held_message/email/<token>[?action=…]` renders
    `templates/zerver/held_message_email_action.html`: the current content
    (rendered server-side), the proposed action, the other actions this
    recipient is permitted right now, a hidden `expected_version`, and a
    confirm button. **GET never changes state** (FR-048).
  - `POST` to the same URL with `action` and `expected_version` performs the
    action through the same `do_*` functions as the queue, with
    `route=email` and `actor` = the link's recipient (FR-051). Django CSRF
    protection stays on (the page is same-origin and sets the cookie).
  - Permitted actions are recomputed on GET and again on POST from
    `get_review_capabilities(link.recipient, held_message)` for a reviewer
    link, or `{view, withdraw}` for a sender link (FR-047, FR-049). A
    reviewer link whose recipient is deactivated, is no longer a reviewer of
    the channel, or is the sender, is refused. A hand-off recipient does not
    get email links (links are issued only to review-group members).
  - A resolved item shows "Already approved by the review team at 10:42"
    and nothing else; no content is shown on a resolved item (FR-050).
  - If an effective claim by someone else exists, the page says who holds it
    and offers no action.
  - Version mismatch on POST re-renders the page with the new content and a
    notice; nothing is applied (scenario 5.8).
  - Responses set `Referrer-Policy: no-referrer`,
    `Cache-Control: no-store`, `X-Robots-Tag: noindex`, and the page loads
    no third-party resources; rendered content has images and links to
    uploads replaced by names so no authenticated or external fetch happens
    (FR-052).
  - The view is served only on the realm's own subdomain and rate-limited by
    IP (`rate_limit_request_by_ip`, new domain
    `held_message_email_link_by_ip`).
  - When `realm.message_content_allowed_in_email_notifications` is false, or
    the recipient's `message_content_in_email_notifications` is false, no
    link rows are created; the email has no content and its buttons point at
    `/#review-queue` (reviewer) or the conversation (sender), which require
    sign-in (FR-046).
- **Rationale**: spec deviations 1–3. `Confirmation` was not reused because
  it stores keys in clear text, is keyed to a single object with a type, and
  its `mark_object_used`/status model does not fit "valid while the item is
  pending and the recipient is still entitled".
- **Alternatives considered**: signed stateless tokens (`django.core.signing`):
  cannot be listed or revoked, and the page still needs a DB read for state;
  a hashed row costs one indexed lookup and can be deleted with the item.

## R-15. Time-based work

- **Decision**: One management command `process_held_messages`
  (`zerver/management/commands/`), run under supervisor like
  `deliver_scheduled_messages` (added to
  `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`), looping
  every 10 seconds over small indexed queries:
  1. Clear lapsed claims; send events (FR-021).
  2. Re-enqueue classifier retries whose `classifier_retry_at` has passed.
  3. Sender waiting email: pending, held ≥ 15 minutes ago,
     `sender_email_sent = False`, and the sender has had no presence activity
     since the hold (`UserPresence.last_active_time`); send once (FR-015).
  4. Reviewer digests (FR-044/045): for each reviewer with email
     notifications on and `last_review_digest_at` older than 10 minutes, send
     one email listing pending, unclaimed items they can review that have
     not already been emailed to them (tracked by the existence of their
     `HeldMessageEmailLink`, or a `HeldMessageReviewerNotice` row when links
     are not issued). No new items ⇒ no email. Recipients are computed at
     send time from R-05.
  5. Expire pending items older than
     `settings.HELD_MESSAGE_EXPIRY_DAYS = 14` (FR-035) via
     `do_reject_held_message(reason="Expired", route=system, state=expired)`.
  6. Delete content, rendered content, topic, classifier reason and
     attachments of rejected/expired items older than
     `settings.HELD_MESSAGE_REJECTED_RETENTION_DAYS = 30` (FR-034); delete
     their email links. The row and history stay for statistics.
- **Digest wording**: "at most one every 10 minutes while there are unclaimed
  items" is implemented as "at most one every 10 minutes, containing items
  new to you". Re-sending the same items every 10 minutes for up to 14 days
  would be treated as spam by reviewers; recorded in R-22.
- **Push (FR-044)**: sent from the same step via the existing push pipeline
  (`zerver/lib/push_notifications.py`) as a non-message notification whose
  payload has only the realm, a count and channel names; honours a new user
  setting. The exact payload for the legacy and E2EE push formats must
  follow `api_docs/mobile-notifications.md`; that document is updated in the
  same commit.
- **Alternatives considered**: `ScheduledEmail` per held message (cannot
  express "only if still pending and sender still offline" or batching per
  reviewer); cron every minute (too coarse for the 30-second classifier
  retry and SC-008).

## R-16. Sender-facing outcome messages

- **Decision**: Outcomes reach the sender as a `held_message` event with
  `op: "resolved"` (web app shows a banner in the conversation: "Your message
  to #channel was not approved", with reason and "Restore to compose box"
  for rejections) and, for rejection and expiry, as a direct message from
  Notification Bot containing the same sentence and reason but not the
  message content. The DM makes the outcome durable for offline senders and
  for clients that do not know the event.
- **Rationale**: FR-033, FR-035 ("the sender is told").
  `internal_send_private_message` from Notification Bot is how the server
  already tells users about failed scheduled messages
  (`send_failed_scheduled_message_notification`).

## R-17. What clients get on send

- **Decision**: `POST /messages` for a held message returns an error-shaped
  JSON response with a dedicated code:
  `{"result": "error", "code": "MESSAGE_HELD_FOR_REVIEW", "msg": "Your
  message was received and is waiting for review. Do not send it again.",
  "held_message_id": 17}` with HTTP status 400, raised by
  `send_message_backend` **after** the hold has committed. The web app
  treats this code as success (clears compose, shows the held message).
- **Rationale**: FR-008 and the "apps that do not know about held messages"
  edge case. A success response without the integer `id` that every existing
  client and bot library reads would crash or silently mis-handle; an error
  with a plain sentence is something every client already displays. The
  message text tells the user not to retry, and the pending cap bounds
  accidental duplicates.
- **Alternatives considered**: HTTP 200 with `held_message_id` and no `id`
  (breaks `result["id"]` in existing integrations); 200 with a fake `id`
  (clients would wait for a message event that never arrives); an opt-in
  request flag for a success shape (more API surface; can be added later).
  This is an API-design choice that `AGENTS.md` says to discuss; see R-22.
- Scheduled messages: when delivery results in a hold, the scheduled message
  is marked delivered and the sender gets the normal held state; no failure
  notice is sent. Email gateway and webhooks: the hold is logged; nothing is
  returned to the external party beyond the usual success.

## R-18. FR-017: edits and moves by users who would be held

- **Decision**: In `check_update_message`
  (`zerver/actions/message_edit.py`), using R-03's function:
  - Content edit of a channel message: refused if the editor would currently
    be held in that channel.
  - Topic change (other than resolve/unresolve, which adds or removes only
    the fixed prefix) in a channel where the editor would be held: refused,
    whether or not they sent the messages.
  - Moving messages to another channel: refused if the editor would be held
    in the **target** channel.
  Error: "Your messages in this channel require review, so you cannot edit
  or move messages here."
- **Rationale**: FR-017 and the two "getting around review" edge cases. The
  spec's wording covers the user's own messages; other users' topics are
  included because a topic name is content that every subscriber sees, and
  `can_move_messages_within_channel_group` may include the held population.
  Widening recorded in R-22.

## R-19. Queue API shape and scale

- **Decision**: REST endpoints under `/json/held_messages` and
  `/api/v1/held_messages` (contract: `contracts/rest-api.md`). The queue is
  fetched with `GET /held_messages/review_queue?anchor_id&limit` (limit ≤
  100, ordered by `date_held, id`), not embedded in `/register`. `/register`
  carries only `review_queue: {pending_count}` and the sender's own
  `held_messages`. Reviewers receive `review_queue_item` events (add / update
  / remove) with the full reviewer payload, so the count and an open queue
  update without a reload.
- **Query plan**: the reviewer's channel set is computed once per request as
  "channels whose `can_review_messages_group_id` is in the user's recursive
  group IDs" (same approach as
  `get_metadata_access_streams_via_group_ids`), then one indexed query on
  `HeldMessage(realm, state, stream, date_held)` plus the hand-off claims of
  that user. No per-item queries (`.claude/rules/python.md`); senders,
  attachments and classifier fields are fetched with
  `select_related`/`prefetch_related`. Tests assert query counts with
  `assert_database_query_count`.
- **Bulk (FR-026)**: `POST /held_messages/bulk` with ≤ 50
  `{id, expected_version}` pairs and one action (`approve` | `reject`);
  approve & trust is not available in bulk. Each item is processed in its
  own transaction; the response lists per-item `result`/`code`/`msg`.
- **Web UI**: an overlay modelled on the scheduled messages and drafts
  overlays (`scheduled_messages_overlay_ui.ts`, `messages_overlay_ui.ts`),
  hash `#review-queue`, with a left-sidebar row and count rendered through
  `left_sidebar_navigation_area.ts`. The row is shown iff the user is in the
  review group of at least one channel they have metadata for, computed
  client-side from `sub_store` and `user_groups` and therefore live; when
  that becomes true the client fetches the count.
- **Alternatives considered**: a full main view like Inbox (more work, and
  the queue is a triage list, which overlays already model).

## R-20. Rollout switch

- **Decision**: `settings.MESSAGE_REVIEW_ENABLED` (server, default `False`
  until general availability) and `Realm.enable_message_review` (default
  `False`, not user-editable; set by a server operator with
  `manage.py change_realm_message_review --enable/--disable`, the same
  operator-only pattern as other rollout flags). `realm.message_review_enabled()`
  is the single predicate, modelled on `Realm.web_public_streams_enabled()`
  with `WEB_PUBLIC_STREAMS_ENABLED`. When false: R-03 returns `False`; review
  fields are rejected by the channel update API; `/register` omits
  `held_messages`/`review_queue` and sets
  `realm_message_review_enabled: false`; the web app hides all UI; the
  periodic job still expires and cleans existing items.
- **Rationale**: FR-055, scenario 7.5 ("server or organization").

## R-21. Statistics, onboarding hint, export, help

- **Statistics (FR-054)**: `LoggingCountStat`s in `analytics/lib/counts.py`:
  `held_messages::day` (RealmCount) and
  `held_messages_resolved::day` (RealmCount, subgroup
  `"<outcome>:<route>"`, e.g. `approved:email`, `rejected:classifier`),
  incremented with `do_increment_logging_stat`. Approve/reject ratio and
  classifier/email shares derive from the subgroups. Median time to
  resolution is computed on request from `HeldMessage(date_held,
  resolved_at)` per day (rows are retained after content deletion). A new
  chart on the existing `/stats` page (`analytics/views/stats.py`,
  `web/src/stats/`) shows them for organization administrators.
- **Onboarding hint (FR-056)**: new `OneTimeNotice`
  `intro_message_review_banner` in `zerver/lib/onboarding_steps.py`; the web
  app shows it to administrators in channel settings for the realm's default
  new-user channel when the realm has open sign-up
  (`invite_required` false) and the feature is enabled; dismissal uses the
  existing `mark_onboarding_step_as_read` endpoint.
- **Export / import**: `zerver_heldmessage`, `zerver_heldmessagehistory`,
  `zerver_heldmessageemaillink`, `zerver_heldmessagereviewernotice` and
  `zerver_attachment_held_messages` are added to the non-exported table list
  in `zerver/lib/export.py` for every export type (FR-010: exports of channel
  content must not contain held content; email tokens must never be
  exported). `Stream` review fields are exported; on import the two new
  group settings are handled by the existing group-setting import code, and
  `trusted_senders_group` is remapped through the user-group ID map.
  `message_review_classifier_url`/token are cleared on import, as a URL on
  another server's network is not meaningful after a move.
- **Realm deletion / scrubbing**: `do_scrub_realm` and user deletion paths
  must delete held content; covered by `on_delete=CASCADE` plus an explicit
  scrub step.
- **Help center (FR-058)**: new articles under
  `starlight_help/src/content/docs/` (`message-review.mdx` for
  administrators, `review-held-messages.mdx` for reviewers,
  `messages-waiting-for-review.mdx` for senders) following
  `docs/documentation/helpcenter.md`, plus a production doc section on
  approving internal classifier hosts.

## R-22. Decisions to confirm with maintainers

`AGENTS.md` asks to pause for discussion on security-sensitive code,
migrations, unclear API design and multi-subsystem changes. All apply.
Nobody was available, so the plan proceeds with the choices above; these
are the ones most worth a second opinion before the work is merged:

1. **Send response shape** (R-17): error code `MESSAGE_HELD_FOR_REVIEW`
   rather than a success without `id`.
2. **Email-gateway messages posted as the Email Gateway bot** (R-03) are
   evaluated against the address's creator rather than exempted as a system
   bot.
3. **`review_policy` changes on private channels require content access**
   (R-04), one setting more than FR-004 lists.
4. **Topic edits by held users are blocked for all messages in the channel**
   (R-18), wider than FR-017's "their messages".
5. **Reviewer digest contains only items new to the reviewer** (R-15).
6. **Classifier refuses to run when the outgoing proxy is disabled** unless
   the operator opts in, and never follows redirects (R-13).
7. **Trusted-senders group managers are a snapshot** of the channel
   administrators (R-10).
8. **Reject is version-bound** like approve (R-06).
9. **Review group grants channel metadata access** (R-04); reviewers of a
   private channel can therefore see that it exists and its settings.
10. The migration adds two non-null group FKs to `zerver_stream`; it follows
    the three-step pattern used for earlier channel group settings (nullable
    column → backfill in batches → `NOT NULL`), per
    `docs/subsystems/schema-migrations.md`.

### Decisions made while implementing

Nobody was available during `/speckit-implement` either. These choices were
made where the design documents were silent or contradicted each other, and
want the same second opinion:

11. **Realm flag event and register key**: clients are told the effective
    value (`realm.message_review_enabled()`, which also depends on the
    server setting) as `realm_message_review_enabled`, and the `realm`
    update event uses property `message_review_enabled`, not
    `enable_message_review` as `contracts/events.md` wrote.
12. **Register keys are gated by event type name**: `held_messages` is
    returned when the client fetches event type `held_message`, and
    `review_queue` for `review_queue_item`, because `apply_events` only
    applies events whose type was fetched. `contracts/rest-api.md` named
    the state keys instead.
13. **Classifier details are not part of channel objects.** Only
    `message_review_classifier_mode` is. The effective classifier, its host
    and (for those who may administer the channel and read it) the URL come
    from `GET /streams/{stream_id}/message_review_classifier`, so that no
    per-user variant of channel objects and `stream` events is needed to
    keep the URL secret. A `stream` update event for
    `message_review_classifier_mode` is sent on every classifier change so
    clients know to fetch again.
14. **`message_review_classifier_inherit_confirmed`** is set by a request
    that explicitly sets the mode to `inherit` (which requires content
    access), cleared by `off`/`custom`, and cleared when a public channel
    becomes private.
15. **Order of changes in one channel update**: the policy is turned off
    before the groups are changed and turned on after, so that "policy on ⇒
    review group is not Nobody" holds at every step.
16. **The cap on pending items** applies per sender account, including bots
    and the Email Gateway bot.
17. **Approve & trust adds the evaluated user**: the bot's owner when the
    held message was sent by a bot with an owner, since that is who the
    policy is evaluated against.
18. **Approve & trust on a named skip-review group** reuses the existing
    `can_add_members_group` check of `access_user_group_for_update`.
19. **Attachments** are linked to a held message only when the sender owns
    them. Other uploads the message links to are claimed at approval by
    `do_claim_attachments`, as for any message.
20. **Rejection and expiry notices** go from Notification Bot to the sender,
    or to the owner of a bot sender; nothing is sent for system bots and
    deactivated users.
21. **Email links outlive approval and withdrawal** until the retention
    period ends, contrary to `data-model.md` §3 "Lifetime" and T102: the
    contract requires a second reviewer following their link to be told the
    outcome (FR-050), which needs the row. A kept row has no content and
    permits nothing, since the item is no longer pending. Links of rejected
    and expired items are deleted with the content, as specified.
22. **Deactivating a user withdraws their pending items** with route
    `system` (spec edge case), and a deactivated sender's item can never be
    approved.
23. **Channel creation accepts the classifier parameters** and returns the
    one-time token (`message_review_classifier_token`, or
    `message_review_classifier_tokens` keyed by channel name for
    `POST /users/me/subscriptions`).
24. **Claim release after eligibility changes** is queued only for realms
    where the feature is enabled; a claim that is not effective blocks
    nobody in any case (R-07).
25. **Statistics** are one chart (`message_review_over_time`) with a
    `summary` object for the ratios and the median time to resolution,
    available to organization administrators only.
26. **Commit-series tasks (T148, T149)** do not apply to a run whose
    instructions are to leave all changes uncommitted in the working tree;
    the decisions above and items 1–10 are the list T149 asks for.

27. **The review group defaults to Nobody for new channels too**, not to
    the channel's creator. Because the review group grants metadata access
    (item 9), a creator default would have left every channel creator with
    a second, invisible grant of access to channels whose administration
    was later taken from them, even where review is never used. A channel
    can therefore only be created with review on when the request names a
    review group. In a channel's settings the web app proposes the
    channel's administrators when review is turned on while nobody can
    review; in the creation form the creator picks the group, and the
    server's error is shown if they do not.
28. **The development and test realm `zulip` has the feature enabled** by
    `populate_db`, so that the feature is usable in the development
    environment without a manual step.
29. **The web app configures a channel's classifier after creation**, in
    the channel's Review settings, not in the creation form (T126 lists
    `stream_create.ts`). The one-time token and the Test button need an
    existing channel to be useful, and the creation API still accepts the
    classifier parameters (item 23) for other clients.
30. **"Review queue" is a built-in navigation view** (fragment
    `review-queue`), so users can pin or hide its left-sidebar row like
    "Scheduled messages"; the row is shown only to users with something to
    review or the ability to review a channel.
31. **A sender edits a held message in a small inline form** (topic and
    content) rather than the message edit form, which is tied to delivered
    message rows; it has no preview, uploads or typeahead.
32. **The email action page sends `Referrer-Policy: same-origin`**, not
    `no-referrer` as contracts/email-actions.md and quickstart.md say. With
    `no-referrer` browsers submit the page's own form with `Origin: null`,
    which CSRF protection refuses, so the Confirm button could never work
    (found in a real browser). `same-origin` still keeps the token out of
    every cross-origin request.

No `NEEDS CLARIFICATION` items remain.
