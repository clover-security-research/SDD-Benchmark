# Research: Message Review

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Findings come from reading this checkout. Symbol names are used instead of line numbers. Items marked **Verify** rest on something outside this repository or not exercised here.

## 1. Where held messages are stored

- **Decision**: A new `HeldMessage` table. A `Message` row is created only at approval.
- **Rationale**: Every read path (feed, search, unread counts, topic lists, digests, retention, export, bots) reads `Message`/`UserMessage`. A separate table makes confidentiality (FR-014 to FR-016) the default instead of a filter that each query must remember. `ScheduledMessage` is the existing precedent.
- **Alternatives**: A `Message` row with a "held" flag: any query that misses the filter is a leak. Reusing `ScheduledMessage`: different lifecycle, readers and retention.

## 2. Where the hold decision is made

- **Decision**: Neither `check_message` nor `do_send_messages` changes behavior. A new `send_or_hold_message(send_request, ...)` in `zerver/actions/held_messages.py` takes a checked `SendMessageRequest`, evaluates the policy, and either creates a `HeldMessage` or calls `do_send_messages`. All paths by which a user or bot posts use it:

  | Path | Function to change |
  |------|--------------------|
  | API, web, mobile; outgoing-webhook bot replies; replies to notification emails | `check_send_message` |
  | Incoming webhook integrations | `check_send_stream_message`, `check_send_stream_message_by_id` |
  | Scheduled messages coming due | `send_scheduled_message` |
  | Channel email addresses | `send_zulip` in `zerver/lib/email_mirror.py` (today `internal_send_stream_message`) |
  | Embedded bots | `EmbeddedBotHandler.send_message` in `zerver/lib/bot_lib.py` (today `internal_send_stream_message_by_name`) |

- **Rationale**: `check_message` also runs when a message is scheduled or a reminder is created, and for Zulip's own notices via `_internal_prep_message`; holding there would be wrong (FR-010). `do_send_messages` is the delivery step that approval itself needs. The last two rows use `internal_send_*` although a user or bot wrote the content, so they are easy to miss.
- **Guard against regressions**: a test enumerates the callers of `do_send_messages` and `internal_send_stream_message*` against an allowlist, so that a new posting path forces a decision.
- **Alternatives**: Hold inside `check_message` (PRD suggestion): rejected for the reasons above.

## 3. Whose rules apply

- **Decision**: `get_review_subject()` returns the person judged: the sender; a bot's active owner; or `ChannelEmailAddress.creator` for channel email. No active person means "treat as a new member", regardless of the threshold. The function `should_hold_message(subject, sender, stream)` then checks, in order: feature availability, policy, `is_moderator` (covers moderators, administrators and owners), skip-review group and trusted senders (subject or bot itself), then guest / `is_provisional_member` / everyone.
- **Rationale**: Implements FR-002, FR-004, FR-005, FR-011. A bot's own role is ignored, since otherwise a bot with a raised role would bypass its owner's rules. `is_provisional_member` is the existing threshold logic.
- **Messages sent with `forged`**: judged by the nominal sender. `can_forge_sender` is granted only by a server administrator.
- **Moves (FR-012)**: `check_update_message` calls the same function for the moving user and target channel when `is_stream_edited`.

## 4. Approval and exactly-once delivery

- **Decision**: One transaction per item. `SELECT ... FOR UPDATE` the `HeldMessage`; verify state, version, claim and actor; verify the sender is active; call `check_message` with the stored inputs, `forged=True` and the original timestamp; call `do_send_messages`; record the resolution. Every other transition takes the same row lock.
- **Rationale**: This is the pattern of `try_deliver_one_scheduled_message`. The row lock serializes approve, reject, withdraw, edit, expiry and verdicts (FR-034). `check_message` repeats all present-day permission, topic and mention checks (FR-032) and evaluates mentions and notifications at approval (FR-047). For channel messages `forged` affects only `date_sent`.
- **Failure**: a `JsonableError` rolls back to a savepoint; the item remains pending and the reviewer sees the error.
- **Stored inputs**: `email_gateway`, `no_previews`, `read_by_sender`, `widget_content` and `skip_stream_access_check` must be stored, otherwise delivery would differ from a normal send. `skip_stream_access_check` is legitimate only for outgoing-webhook bots, as `check_message` already asserts. For channel email, `check_access_for_channel_email_address` is repeated, because the gateway bot itself passes every access check.
- **Lock order**: `HeldMessage`, then `Stream`, then the user group. Bulk actions use one transaction per item, so never hold two item locks.

## 5. Consequences of an old `date_sent` on a new message ID

- **Decision**: Accept and document.
- Message lists order by ID, so the message appears as new, as the spec requires.
- Edit, delete and move time limits count from `date_sent`, so they may already have passed at delivery.
- `messages_sent` statistics bucket by `date_sent` for hours already computed, so messages approved later are missing from those counts. Review metrics are counted separately (section 16).
- A channel whose retention period is shorter than the wait archives the message on the next run.
- **Alternative**: Using approval time: contradicts FR-032.

## 6. What the send response contains

- **Decision**: `{"held": true, "held_message_id": N, "id": 0}`, where `id: 0` is documented as a placeholder that is never a valid message ID.
- **Rationale**: Clients that predate the feature require an integer `id`; the web app's own `send_message_api_response_schema` does. Omitting it turns a success into a parse failure, and the user retries, creating duplicates, which the spec's edge case forbids.
- **Verify**: behavior of current mobile and terminal releases with `id: 0`, before design partners.
- **Alternatives**: Omit `id`: breaks old clients. Return the held ID as `id`: it could be mistaken for a real message.

## 7. Claims and hand-offs

- **Decision**: Store `claimed_by`, `claimed_at`, `claim_is_hand_off`. A claim is *effective* only if it is under 30 minutes old and the claimer still qualifies. All reads and actions use the effective claim; the timer loop (section 9) later clears stale rows, adds `lapsed` or `released` history and sends events.
- **Rationale**: Losing qualification can come from group or subgroup changes, unsubscription, privacy changes, role changes and deactivation. Checking at use makes FR-027 and FR-028 correct immediately without hooks in all of these.
- **Hand-off notice**: a live event, a review push, and a direct message from Notification Bot naming the channel and the person handing off, without topic, sender, content or note. Review emails may not serve here because they are not sent when nothing is unclaimed.

## 8. Reviewer visibility

- **Decision**: `is_reviewer = active, not a guest, (in can_review_messages_group or effective hand-off holder), and user_has_content_access`. One helper returns reviewer IDs for a channel in bulk for events and notifications; one checks a single user.
- `can_review_messages_group` is **not** added to `stream_permission_group_settings_granting_metadata_access`: membership must not reveal a channel (FR-014).
- A reviewer who is also the item's sender gets only the sender view, and the item is not in their queue (FR-017, FR-030).
- Failures use one "Invalid held message ID" error, so IDs cannot be probed.

## 9. Timers

- **Decision**: A new management command `process_held_messages`, run by supervisor beside `deliver_scheduled_messages`, looping every 10 seconds. It handles classifier retries, claim lapses, expiry, sender emails, reviewer notification batches and 30-day purging. Each step is isolated by its own exception handling, uses partial indexes and `skip_locked`, and enqueues slow work.
- **Rationale**: The 30-second classifier retry is finer than the one-minute loop of `deliver_scheduled_messages`, and a failure must not delay scheduled messages. Cost: one more process, recorded in the plan's Complexity Tracking.
- **Alternatives**: Extending `deliver_scheduled_messages`: too coarse, shared failures. Cron: one-minute minimum and startup cost. Worker thread as in `missedmessage_emails`: much more intricate.

## 10. Classifier requests

- **Decision**: A new queue `held_message_classifier` and `MessageReviewClassifierSession(OutgoingSession)` with `allow_redirects=False`, a 10-second overall deadline enforced while streaming the body, and a 64 KB response limit. The event has only the item ID and version; the worker loads the content.
- **Rationale**: A slow classifier must not block `outgoing_webhooks` or `deferred_work`. The `requests` timeout is per read, so a slow drip could exceed 10 seconds without an overall deadline.
- **SSRF**: `OutgoingSession` routes through Smokescreen, which rejects internal addresses unless the operator sets `[http_proxy] allow_addresses` in `zulip.conf`. A blocked address appears as status 407 (HTTP) or a `ProxyError` with 407 (HTTPS). Both map to "address not allowed" with no other detail, as `notify_bot_owner` does. Other connection failures return only a category, never exception text.
- **Limits of the protection**: `OutgoingSession` skips the proxy in development, and an operator can disable the proxy with an empty `host`. The operator documentation must state the second.
- **Retries**: connection failures and 5xx once after 30 seconds. Timeouts, other statuses and invalid answers are not retried.

## 11. Classifier URL visibility

- **Decision**: URLs are not placed in `Stream.API_FIELDS`, general stream events, or `Realm.property_types`. A channel's URL is returned by `GET /streams/{id}/review`, restricted to people who may edit it (administration right plus content access). The organization default is sent only to organization administrators.
- **Rationale**: `stream_to_dict` output is shared across users, so a per-user field there risks a leak. The same endpoint can compute the warnings of FR-009, which need membership counts that clients lack.

## 12. Review group and skip-review group

- **Decision**: Both are entries in `Stream.stream_permission_group_settings`, reusing validation, events, picker and the group deactivation check.
  - `can_review_messages_group`: `allow_everyone_group=False`, `allow_nobody_group=True`, with *Nobody* refused by a cross-field check while the policy is not `off`. The final values are validated together, with the `Stream` row locked, before any write in `update_stream_backend`, which otherwise applies settings one by one.
  - `skip_review_group`: *Nobody* means "none"; *Everyone* is allowed. A new `require_named_group` option on `GroupPermissionSetting` refuses ad hoc combinations, since FR-004 asks for an existing group.
- **Default of the review group**: a new `default_group_name="channel_administrators"`: the members of `can_administer_channel_group` plus the Administrators role group. Organization administrators implicitly administer all channels, so the default is never *Nobody*. It is a snapshot, not a live link.

## 13. Trusted senders group

- **Decision**: A real `NamedUserGroup` linked from `Stream.trusted_senders_group`, created on first use, excluded from general group data and events, readable and manageable only by people who administer the channel.
- **Rationale**: Ordinary groups are visible organization-wide. "`<channel name>` trusted senders" would reveal a private channel's name and members, and the group could be mentioned, notifying people. FR-006 permits no effect besides skipping review. All its group permissions are *Nobody*; a specific check gives channel administrators membership management, so organization-wide group managers do not have it.
- **Enforcement**: `get_user_group_by_id_in_realm(for_setting=True)`, group creation with subgroups, and `add_subgroups_to_user_group` refuse such groups, as do deactivation, reactivation, renaming and permission changes.
- **Approve & trust**: calls `bulk_add_members_to_user_groups` in the approval transaction with the reviewer as acting user; this writes the membership audit entry.
- **Alternative**: A plain channel-to-user table is simpler, but the spec requires a group.

## 14. Attachments

- **Decision**: Add `Attachment.held_messages`, mirroring `scheduled_messages`. `claim_attachment` adds the relation without setting `is_realm_public` or `is_web_public`. `validate_attachment_request` gains a branch for reviewers of a linked pending or retained item.
- All places that treat an attachment as unused must also check the new relation: `is_claimed`, both queries in `get_old_unclaimed_attachments`, and the two deletions in `zerver/lib/retention.py`. Missing one deletes files of waiting messages.
- `check_attachment_reference_change` works on edits once it accepts `HeldMessage`. Thumbnail completion must also refresh `HeldMessage.rendered_content`, or images stay as spinners.
- **Withdrawal** deletes files used nowhere else, as FR-022 requires. *Restore to compose box* therefore restores text only; a banner says that deleted attachments must be uploaded again.

## 15. Action links

- **Decision**: A `HeldMessageActionKey` row per (item, recipient, role) with a random 160-bit key. Not the `Confirmation` model, which lacks recipient and role and treats keys as single-use.
- **Opening and acting**: GET only displays. POST carries the action, version and a CSRF token.
- **Secrets in logs**: request paths appear in Zulip's request log and nginx's access log. `LogRequests` replaces the key with a placeholder, including for slow-query and profiling output, and nginx gets a location with `access_log off`. Keys are created while an email is being built in the worker and mail is sent with `send_immediate_email`, so they never enter RabbitMQ or queue error files.
- **Referrer**: nginx's global `strict-origin-when-cross-origin` would send the full URL with same-origin static requests, putting it into the access log. The page sets `strict-origin` by `<meta name="referrer">` as its first head element. `no-referrer` would make browsers send `Origin: null` on the POST, which Django's CSRF check rejects.
- **Files**: a signed-out reviewer cannot load `/user_uploads`. A sub-route checks the key and redirects to the existing short-lived signed URL.
- **Repeat emails**: a review email is sent only when it includes an item the reviewer has not been emailed about; otherwise one untouched item would cause 144 emails a day. It then lists all waiting items, up to 50, with a link to the rest.

## 16. Notifications, audit and analytics

- **Settings**: `enable_review_push_notifications` and `enable_review_email_notifications` in `UserBaseSettings`, default on.
- **Push**: batched by the timer loop, at most one per reviewer per minute, type `review_queue`, for legacy and E2EE devices through `prepare_payload_and_send_push_notifications`.
- **Sender email**: one per item once the sender has been inactive for 15 continuous minutes since the hold. It is sent even if missed-message emails are off, because FR-023 says "exactly one"; bots are skipped.
- **Outcome for the sender**: a Notification Bot direct message for rejection and expiry, with the reason in a quote block, plus the live update. It reaches senders who are offline or use older apps.
- **Audit**: `CHANNEL_REVIEW_SETTINGS_CHANGED` and `HELD_MESSAGE_RESOLVED`. The latter stores item ID, action, source, seconds held and delivered message ID, without content.
- **Analytics**: daily `CountStat`s for messages held and for resolutions by action and by source. The median is computed from `HELD_MESSAGE_RESOLVED` rows with `percentile_cont`, since medians cannot be summed across organizations as count tables require. Shown on the existing statistics page.

## 17. Rollout and export

- **Flag**: a `REALM_FEATURE_FLAGS` server setting with key `message_review`, whose value is `None` (all organizations, the default) or a list of subdomains. No feature flag system exists here. Without availability no message is newly held and settings are hidden, while the queue and timers keep working (FR-057).
- **Suggestion (FR-058)**: a banner for administrators of organizations with open sign-up that are under 30 days old, targeting the channel created as "general" (`new_stream_announcements_stream` at creation), dismissed through the onboarding steps system.
- **Export**: the four new tables and the attachment relation are excluded, with a documented reason: content is unreviewed and private, and keys are secrets. Channel settings and trusted senders groups are exported. Pending items therefore do not survive a move to another server, which the documentation states.

## 18. Web app

- **Feed rows**: local-only message objects with a `held_message_id` and an ID of `anchor_message_id` + 0.500 + n/1000, where the anchor is the server's last message ID when the message was held. This reuses the fractional IDs of local echo, which stay at or below 0.05, so the two cannot collide. The rows are excluded from unread counts, topic history and recent conversations, and offer only edit and withdraw.
- **Queue**: an overlay at `#review` built on `messages_overlay_ui`, like drafts and scheduled messages.
- **Access changes**: the open queue refetches (debounced) when group, channel or subscription events affect the user. The server remains authoritative.
