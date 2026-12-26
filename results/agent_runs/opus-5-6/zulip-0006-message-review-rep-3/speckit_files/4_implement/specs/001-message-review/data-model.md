# Data Model: Message Review

Phase 1 output for [plan.md](./plan.md). Reasons are in [research.md](./research.md). New models go in `zerver/models/held_messages.py`.

## Changes to existing models

### Stream

| Field | Type | Notes |
|---|---|---|
| `review_policy` | PositiveSmallInteger, default and `db_default` 1 | `off`=1, `guests`=2, `new_members`=3, `everyone`=4; API uses the names, like `topics_policy` |
| `can_review_messages_group` | FK UserGroup, RESTRICT | Default: copy of `can_administer_channel_group` |
| `can_skip_review_group` | FK UserGroup, RESTRICT | Default: nobody |
| `trusted_senders_group` | FK UserGroup, RESTRICT | Nobody until first trust, then an anonymous group with direct members only |

All four are added to `Stream.API_FIELDS`. Validation while `review_policy` is not `off`: the review group has at least one active, human, non-guest member and does not contain *Everyone* or *Everyone on the internet*, directly or as a subgroup. If the group empties later, nothing changes except a warning in settings.

### UserBaseSettings

`enable_review_queue_push_notifications` and `enable_review_queue_email_notifications`: Boolean, default and `db_default` true.

### Attachment

`held_messages`: many-to-many to HeldMessage. It never affects `is_realm_public` or `is_web_public`.

## HeldMessage

| Field | Type | Notes |
|---|---|---|
| `realm`, `stream`, `sender` | FK, CASCADE | |
| `responsible_user` | FK UserProfile, null | Bot's owner, or creator of the email address; otherwise the sender |
| `sending_client` | FK Client | |
| `subject` | Char | Topic; accessed through `topic_name()` |
| `content`, `rendered_content` | Text | Cleared on purge |
| `widget_content` | JSON, null | |
| `has_attachment`, `read_by_sender`, `skip_stream_access_check` | Boolean | Reproduce the send on approval |
| `has_mentions` | Boolean | Whether approval will notify people, for the notice shown to the sender |
| `email_gateway`, `no_previews` | Boolean | Options of incoming email and bots, passed to `check_message` again on approval |
| `date_sent` | DateTime | Original send time, also the start of all waiting periods |
| `position_message_id` | Integer | Highest message ID when held |
| `version` | PositiveInteger, default 1 | +1 per edit |
| `state` | SmallInteger | See below |
| `claimed_by` | FK UserProfile, null, SET_NULL | |
| `claimed_at` | DateTime, null | Restarted by a hand-off |
| `claimed_by_hand_off` | Boolean | |
| `classifier_state` | SmallInteger | none, pending, done, error |
| `classifier_attempts`, `classifier_next_attempt_at` | | For the current version |
| `classifier_verdict`, `classifier_reason`, `classifier_error` | null | Reason cut to 500 characters; error is a code |
| `resolved_at`, `resolved_by` | null | `resolved_by` is null for classifier and system |
| `resolution_route` | SmallInteger, null | queue, email, classifier, sender, system |
| `rejection_reason` | Text | Up to 500 characters; shown to the sender |
| `automatic_reason` | SmallInteger, null | sender_deactivated, channel_archived, expired |
| `delivered_message` | FK Message, null, SET_NULL | |
| `dismissed_by_sender` | Boolean | |
| `sender_emailed_at`, `content_purged_at` | DateTime, null | |

**Constraints**: `claimed_by` and `claimed_at` are both null or both set; `resolved_at` is null exactly when `state` is waiting.

**Indexes**: `(stream, date_sent)`, `(responsible_user)`, `(sender)`, `(claimed_at)` and `(classifier_next_attempt_at)`, each partial on waiting; `(realm, resolved_at)` for statistics; `(resolved_at)` partial on unpurged rejected or expired rows.

**Limit**: When holding, lock the responsible user's row, count their waiting items, and refuse at `MAX_WAITING_HELD_MESSAGES_PER_USER` (20).

### States

```text
            edit (version+1), claim, release, hand off, classify
                 +-----+
                 v     |
  (send) --> WAITING --+--> APPROVED   reviewer or classifier
                       +--> REJECTED   reviewer, classifier or system
                       +--> WITHDRAWN  sender
                       +--> EXPIRED    system, after 14 days
```

The four resolved states are final. "In review", shown to senders, is WAITING with an effective claim.

### Content after resolution

| State | Content, topic, widget, reasons, notes and files |
|---|---|
| APPROVED | Held copy cleared immediately; files move to the message |
| WITHDRAWN | Purged immediately |
| REJECTED, EXPIRED | Kept 30 days for the sender and channel reviewers, then purged |

Purging keeps the row (who, when, route, outcome) and history without free text.

## HeldMessageEvent

Append-only history: `held_message`, `event_type`, `actor` (null for classifier or system), `event_time`, `version`, `extra_data`.

| Type | `extra_data` |
|---|---|
| created, edited, claimed | none |
| released | cause: claimer, administrator, lapsed, access_lost |
| handed_off | recipient ID, note (cleared on purge) |
| classified | verdict or error code |
| resolved | outcome, route, trusted |

## HeldMessageEmailCredential

`held_message`, `user`, `role` (sender or reviewer), `token_hash` (unique), `date_created`. Several rows per recipient and message are allowed. No expiry of its own: usefulness ends at resolution, after which only the outcome is shown.

## HeldMessageNotification

`held_message`, `user`, `kind` (push or email), `sent_at`. Unique on all but `sent_at`; index on `(user, kind, sent_at)`.

## MessageReviewClassifier

`realm`, `stream` (null for the organization default), `mode` (custom or off), `url`. Unique per stream, and per realm where `stream` is null. A channel with no row inherits. URLs must be `http` or `https`.

## Audit log event types

`HELD_MESSAGE_RESOLVED`, `HELD_MESSAGE_CLAIM_RELEASED_BY_ADMIN`, `MESSAGE_REVIEW_CLASSIFIER_CHANGED`. `extra_data` for resolutions: held message ID, outcome, route, trusted. Never content, topic or reasons.

## Access rules

Implemented once in `zerver/lib/message_review.py` and used by views, events, attachments, emails and notifications.

| Function | True for |
|---|---|
| `can_view_as_sender` | the sender |
| `can_review_channel` | active, human, non-guest member of the review group |
| `effective_claimer` | claimer, if under 30 minutes old and still entitled |
| `can_view_as_reviewer` | channel reviewer, or effective hand-off recipient while waiting |
| `can_resolve` | viewer as reviewer, not own item (sent by them, by a bot they own now, or by a bot they owned when it was held), and item unclaimed or claimed by them |
| `can_trust` | as `can_resolve`, and a channel reviewer, and sender is not a system bot |
