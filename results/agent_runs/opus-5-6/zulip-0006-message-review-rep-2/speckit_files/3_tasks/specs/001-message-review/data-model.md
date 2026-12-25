# Data Model: Message Review

Django models in `zerver/models/`. Migrations start at `0819`. See [research.md](research.md) for the reasons.

## Changes to existing models

### `Stream`

| Field | Type | Notes |
|---|---|---|
| `review_policy` | `PositiveSmallIntegerField`, default and `db_default` 1 | `StreamReviewPolicyEnum`: `off`=1, `guests`=2, `new_members`=3, `everyone`=4. In `API_FIELDS`. |
| `can_review_messages_group` | FK `UserGroup`, RESTRICT | Nobody allowed only while the policy is off and nothing is pending. Everyone not allowed. Default `channel_administrators`. |
| `can_skip_review_group` | FK `UserGroup`, RESTRICT | Named groups only, any role-based group allowed. Default Nobody. |
| `review_trusted_senders_group` | `OneToOneField(NamedUserGroup)`, null, RESTRICT | Not in `API_FIELDS`. |
| `review_classifier_mode` | `PositiveSmallIntegerField`, default 1 | `inherit`=1, `custom`=2, `off`=3. Not in `API_FIELDS`. |
| `review_classifier_url` | `URLField(max_length=2048)`, null | Set only when the mode is `custom`. Not in `API_FIELDS`. |

Group fields follow the usual three migrations: add nullable, backfill in batches with `atomic = False`, make non-null.

### Others

| Model | Change |
|---|---|
| `Realm` | `review_classifier_url` (`URLField`, null). Not in the public realm properties. |
| `NamedUserGroup` | `is_channel_trusted_senders_group` (`BooleanField`, default and `db_default` False). |
| `Attachment` | `held_messages` many-to-many to `HeldMessage`. |
| `UserBaseSettings` | `enable_review_email_notifications`, `enable_review_push_notifications` (default True). |

## New models (`zerver/models/held_messages.py`)

### `HeldMessage`

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `sender` | FK `UserProfile`, CASCADE | Author of the delivered message. |
| `review_subject` | FK `UserProfile`, CASCADE | Person whose standing is judged (R3). |
| `stream` | FK `Stream`, CASCADE | Never changes. |
| `subject` | `CharField(MAX_TOPIC_NAME_LENGTH)` | With `topic_name()` / `set_topic_name()`, as on `ScheduledMessage`. |
| `content`, `rendered_content` | `TextField` | Emptied when content is deleted. |
| `sending_client` | FK `Client`, CASCADE | |
| `date_sent` | `DateTimeField` | Original send time; kept on delivery. |
| `last_edit_time` | `DateTimeField`, null | |
| `version` | `PositiveIntegerField`, default 1 | |
| `state` | `PositiveSmallIntegerField` | `pending`=1, `approved`=2, `rejected`=3, `withdrawn`=4, `expired`=5. |
| `claimer` | FK `UserProfile`, null, SET_NULL | |
| `claim_expires_at` | `DateTimeField`, null | |
| `classifier_status` | `PositiveSmallIntegerField` | `none`=1, `checking`=2, `needs_review`=3, `advised`=4, `failed`=5. |
| `classifier_verdict`, `classifier_reason`, `classifier_error` | `TextField`, null | Latest version only. Reviewer-only. |
| `classifier_attempts` | `PositiveSmallIntegerField`, default 0 | Reset by each edit; at most 2. |
| `classifier_retry_at` | `DateTimeField`, null | Also used to recover requests that never finished. |
| `awaiting_review_since` | `DateTimeField`, null | Set when the item first needs a person; drives reviewer notifications. |
| `resolved_at` | `DateTimeField`, null | |
| `resolved_by` | FK `UserProfile`, null, SET_NULL | Null for classifier and system. |
| `resolution_source` | `PositiveSmallIntegerField`, null | `queue`=1, `email`=2, `classifier`=3, `sender`=4, `system`=5. |
| `rejection_reason` | `TextField`, null | Reviewer's text, "Expired" or "Sender deactivated". Shown to the sender. |
| `delivered_message` | FK `Message`, null, SET_NULL | |
| `sender_email_sent_at` | `DateTimeField`, null | At most one email. |
| `sender_dismissed_at` | `DateTimeField`, null | Sender closed the "not approved" notice. |
| `content_deleted_at` | `DateTimeField`, null | |

**Constraints**: `resolved_at` is null exactly when `state` is pending; `claimer` and `claim_expires_at` are both null or both set; a resolved item has no claim.

**Partial indexes**: pending by (`stream`, `date_sent`); pending by (`review_subject`); pending by (`claimer`); pending by `claim_expires_at`; pending by `classifier_retry_at`; rejected or expired with content by `resolved_at`. Full index on (`realm`, `date_sent`) for analytics and on (`sender`, `state`).

### `HeldMessageEvent`

Append-only history: `held_message` (CASCADE), `event_type` (`created`, `edited`, `claimed`, `released`, `claim_expired`, `handed_off`, `classified`, `delivery_blocked`, `resolved`, `withdrawn`), `acting_user` (null for system or classifier), `target_user` (hand-off), `version`, `note` (hand-off note, or the reason delivery was blocked), `event_time`. Never stores message content.

### `HeldMessageEmailLink`

`held_message` (CASCADE), `recipient` (CASCADE), `purpose` (`sender`=1, `reviewer`=2), `token_hash` (`CharField(64)`, unique), `date_created`. A person may have several links for the same item, one per email. Removed 30 days after the item is resolved.

### `MessageReviewNotificationState`

`user_profile` (one-to-one, CASCADE), `last_email_at`, `last_push_at` (null).

## State transitions

```text
                    edit (version + 1, reclassify)
                       ┌────┐
   hold ──────────► pending ──► approved   reviewer, or classifier when unclaimed
                       │  └───► rejected   reviewer, classifier when unclaimed, sender deactivated
                       ├──────► withdrawn  sender
                       └──────► expired    14 days after the hold
```

All final states are permanent. Every transition locks the row with `select_for_update`, and requires `state=pending`. Decisions also require a matching version.

**Claim (within pending)**: unclaimed → claimed (claim) → claimed by another person (hand-off) → unclaimed (release, 30 minutes without action, or loss of eligibility). A sender edit keeps the claim.

**Classifier (within pending)**: `checking` → `needs_review` (verdict `review`), `failed`, or `advised` (any verdict while claimed); an edit goes back to `checking`. An item counts as **awaiting** when it is pending, unclaimed and not `checking`.

## Content lifetime

| Event | Content, topic, notes, classifier reason | Files |
|---|---|---|
| Approved | Deleted from the held row at once; the `Message` is the copy | Claimed by the message |
| Withdrawn | Deleted at once; returned once in the response for **Restore to compose box** | Released to the uploader |
| Rejected, expired | Reviewers only, deleted after 30 days | Same, if nothing else references them |

The row, its events and `rejection_reason` are kept.

## Locking order

1. `review_subject` row, only when creating (serializes the pending limit and user deactivation)
2. `HeldMessage`
3. `Stream`
4. Trusted senders `NamedUserGroup`

`do_deactivate_user` updates the user row and then rejects held messages, which matches this order.

## Audit log

| Event | Type |
|---|---|
| Policy, classifier mode or address | `CHANNEL_PROPERTY_CHANGED`, with old and new values |
| Review or skip-review group | `CHANNEL_GROUP_BASED_SETTING_CHANGED` |
| Default classifier | `REALM_PROPERTY_CHANGED` |
| Trusted sender added or removed | `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` / `_REMOVED`, with `modified_stream` |
| Any resolution | New `HELD_MESSAGE_RESOLVED` = 1101: `held_message_id`, `version`, `action`, `source`, and `email_link_id` for email. `modified_user` is the sender; `acting_user` is the person, or null for classifier and system. |
