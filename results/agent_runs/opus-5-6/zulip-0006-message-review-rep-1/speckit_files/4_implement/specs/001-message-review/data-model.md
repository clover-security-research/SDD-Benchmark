# Data Model: Message Review

New models are in `zerver/models/held_messages.py`. Rationale is in [research.md](research.md).

## HeldMessage

| Field | Type | Notes |
|-------|------|-------|
| `realm`, `stream`, `sender` | FK, CASCADE | |
| `review_subject` | FK user, null, SET_NULL | Person judged: sender, bot owner or email address creator |
| `sending_client` | FK Client | |
| `topic_name` | varchar(60) | Column `subject`, as in similar models |
| `content`, `rendered_content` | text | Emptied on approval and withdrawal |
| `has_attachment` | bool | |
| `date_sent` | datetime | Original send time |
| `anchor_message_id` | int | Last message ID on the server when held; positions the row in the sender's feed |
| `version` | int, starts at 1 | Incremented by each edit |
| `last_edited_at` | datetime, null | |
| `read_by_sender`, `email_gateway`, `no_previews`, `skip_stream_access_check` | bool | Replayed at approval |
| `widget_content` | JSON, null | Cleared when content is edited |
| `state` | smallint | See transitions |
| `claimed_by`, `claimed_at`, `claim_is_hand_off` | FK null, datetime null, bool | See effective claim |
| `classifier_status` | smallint | `none`, `pending`, `retry_scheduled`, `answered`, `failed` |
| `classifier_version`, `classifier_retry_at` | int null, datetime null | Version sent; time of the retry |
| `classifier_verdict`, `classifier_reason`, `classifier_error` | varchar | Reason at most 500 characters |
| `ready_for_review_at` | datetime, null | Set when held, or when the first classification finishes; reviewers are notified only after this |
| `sender_emailed_at` | datetime, null | Ensures a single sender email |
| `resolved_at`, `resolved_by` | datetime null, FK null | |
| `resolution_source` | smallint, null | `queue`, `email`, `classifier`, `automatic` |
| `resolution_reason` | text | At most 1,000 characters |
| `delivered_message` | FK Message, null, SET_NULL | |

**Indexes** (partial on `state = pending` unless noted): `(stream, id)`; `(sender)`; `(date_sent)` for expiry; `(claimed_at)` where claimed; `(classifier_retry_at)` where a retry is scheduled; `(resolved_at)` where not pending, for purging and analytics.

**Constraints**: pending exactly when `resolved_at` is null; `claimed_by` and `claimed_at` both null or both set; no claim unless pending.

### States

```text
             approve ──────────────► approved   (content emptied, Message created)
             reject ───────────────► rejected   (content kept 30 days)
 pending ──► withdraw (sender) ────► withdrawn  (content and unused files erased)
   ▲  │      14 days ──────────────► expired    (content kept 30 days, reason "Expired")
   └──┘      sender or review subject deactivated ───► rejected (source: automatic)
 edit: version + 1
```

- Only `pending` has outgoing transitions. Each runs under a lock on the row.
- Approval requires the current `version`. A mismatch changes nothing. Rejection does not require it, so that a sender cannot avoid rejection by editing repeatedly.
- All resolved rows, with their events, keys and unused attachments, are purged 30 days after `resolved_at`. The audit log remains.

### Effective claim

A stored claim counts only if `claimed_at` is under 30 minutes ago and the claimer is active, not a guest, has access to the channel's content, and is in the review group or has `claim_is_hand_off`. Otherwise the item is treated as unclaimed everywhere. Claimer actions that do not resolve the item (hand-off) start a new claim and period; the sender's edits do not affect it.

### Validation when holding or editing

- All checks of `check_message` pass for the resulting message.
- Holding only: the sender has fewer than `MESSAGE_REVIEW_MAX_HELD_PER_USER` (default 20) pending items, counted while locking the sender's row. Messages from the shared email gateway bot are counted per channel.
- Editing only: caller is the sender and the item is pending. The policy is not evaluated again.

## HeldMessageEvent (append-only)

| Field | Type | Notes |
|-------|------|-------|
| `held_message` | FK, CASCADE | |
| `event_type` | smallint | `created`, `edited`, `claimed`, `released`, `lapsed`, `handed_off`, `classified`, `resolved`, `withdrawn` |
| `acting_user` | FK, null | Null for classifier and automatic events |
| `event_time` | datetime | |
| `to_user`, `note` | FK null, text | Hand-offs only; note at most 1,000 characters |
| `extra_data` | JSON | Version, action, source, verdict; never message text or keys |

For actions by link, reviewers see "the #channel review team, via email"; `acting_user` is not returned (FR-053).

## HeldMessageActionKey

`held_message` (FK), `user` (FK), `role` (`sender` or `reviewer`), `key` (unique, random, 160 bits), `emailed_version`, `emailed_at`. Unique on (`held_message`, `user`, `role`). `emailed_version` drives the "changed since the email" note.

## HeldMessageReviewerNotification

One row per reviewer: `user` (unique FK), `last_email_at`, `last_push_at`. Enforces the 10-minute email and 1-minute push intervals. An item is new to a reviewer if its `ready_for_review_at` is later than the corresponding time; item IDs are not used, because classification can make items ready out of order.

## Changes to existing models

| Model | Change |
|-------|--------|
| `Stream` | `review_policy` smallint (1 `off`, 2 `guests`, 3 `new_members`, 4 `everyone`; default 1). `can_review_messages_group`, `skip_review_group`: FK UserGroup, RESTRICT. `trusted_senders_group`: OneToOne NamedUserGroup, null, RESTRICT. `review_classifier_url`: varchar(1024), null = inherit, empty = off |
| `Realm` | `default_review_classifier_url`: varchar(1024), default empty |
| `UserBaseSettings` | `enable_review_push_notifications`, `enable_review_email_notifications`: bool, default true |
| `Attachment` | `held_messages`: many-to-many |
| `AuditLogEventType` | `CHANNEL_REVIEW_SETTINGS_CHANGED = 610`, `HELD_MESSAGE_RESOLVED = 1101` |

**Rules across settings**

- `can_review_messages_group` cannot be *Nobody* while `review_policy` is not `off`, checked on the final combination.
- Classifier URLs must be `http` or `https`. Changing or testing one requires content access to the channel.
- A group referenced as `trusted_senders_group` cannot be used as a setting value, subgroup or supergroup.
- **Approve & trust** is unavailable while `skip_review_group` is a role group other than *Nobody*, and always for messages from the shared email gateway bot, since trusting that bot would exempt every channel email address.

## Migrations

Following the repository's three-step pattern for channel group settings:

1. Add the nullable group columns, policy, classifier columns, user settings and new tables.
2. Backfill in batches: `skip_review_group` = *Nobody*; `can_review_messages_group` = Administrators role group when the channel's administrator group is *Nobody* or *Administrators*, otherwise a new anonymous group containing that value and Administrators.
3. Make the group columns non-null.

New columns on large tables have database defaults, so no table rewrite is needed. No message is changed.
