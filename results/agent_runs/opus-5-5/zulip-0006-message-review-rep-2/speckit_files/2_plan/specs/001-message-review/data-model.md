# Data Model: Message Review

**Feature**: `001-message-review` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models live in the `zerver` app. Migrations are numbered after the current last migration
(`0818_usersetting_web_right_click_opens_message_actions_menu`) and follow
`docs/subsystems/schema-migrations.md`. Group-setting columns use the three-step pattern (add nullable
column → backfill → set non-null) used by `0764`–`0766`.

## Entity overview

```text
Realm 1───* Stream 1───* HeldMessage *───1 UserProfile (sender)
                │             │  1
                │             ├──* HeldMessageEvent (append-only history)
                │             ├──* HeldMessageActionToken (one per email recipient & role)
                │             ├──* Attachment (M2M, Attachment.held_messages)
                │             └──? Message (delivered_message, after approval)
                ├── can_review_messages_group ─────► UserGroup
                ├── can_skip_message_review_group ─► UserGroup
                └── message_review_trusted_senders_group ─► NamedUserGroup (nullable)
UserProfile 1───1 HeldMessageReviewerNotificationState (digest/push throttling)
```

---

## 1. Channel review settings: new `Stream` columns (`zerver/models/streams.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `message_review_policy` | `PositiveSmallIntegerField` (`MessageReviewPolicyEnum`) | `1` (off) | `off=1`, `guests=2`, `new_members=3`, `everyone=4`. In `API_FIELDS`. |
| `can_review_messages_group` | `ForeignKey(UserGroup, on_delete=RESTRICT, related_name="+")` | copy of `can_administer_channel_group` | In `stream_permission_group_settings`; `allow_nobody_group=True`, `allow_everyone_group=False`, `default_group_name="channel_administrators"` (new sentinel, R-16). In `API_FIELDS` as `can_review_messages_group_id`. **Not** in `..._requiring_content_access` or `..._granting_metadata_access`. |
| `can_skip_message_review_group` | `ForeignKey(UserGroup, on_delete=RESTRICT, related_name="+")` | Nobody system group | `allow_nobody_group=True`, `allow_everyone_group=True`. In `API_FIELDS`. |
| `message_review_trusted_senders_group` | `ForeignKey(NamedUserGroup, null=True, on_delete=SET_NULL, related_name="+")` | `NULL` | Set when Approve & trust creates the channel's group. In `API_FIELDS` as `message_review_trusted_senders_group_id` (clients need it to show the offer rule). |
| `message_review_classifier_mode` | `PositiveSmallIntegerField` (`MessageReviewClassifierModeEnum`) | `1` (inherit) | `inherit=1`, `off=2`, `custom=3`. |
| `message_review_classifier_url` | `URLField(max_length=2048, null=True)` | `NULL` | Required iff mode = custom. **Not** sent to non-admins: the URL is included in stream API objects only for realm admins (it may reveal internal hostnames). Everyone else gets `null`. |

**Validation rules**

- V-S1: `message_review_policy != off` ⇒ the resolved review group has ≥ 1 active member with content access
  (FR-003, US9-3). Checked on policy change and on review-group change.
- V-S2: changing any of these fields requires `can_administer_channel_group` permission or realm admin
  (FR-001). Changing `message_review_classifier_url`, or setting mode=custom, requires realm admin (FR-006).
  Setting mode to inherit/off is allowed for channel admins.
- V-S3: a non-admin setting `can_skip_message_review_group` to a non-system named group must have permission
  to add members to that group. Non-admins cannot set an anonymous group with explicit members (FR-004).
- V-S4: each change writes `RealmAuditLog` (`CHANNEL_PROPERTY_CHANGED` or
  `CHANNEL_GROUP_BASED_SETTING_CHANGED`) with old/new values (FR-007) and sends a `stream`/`update` event.
  The URL value in the event and in audit `extra_data` follows the admin-only visibility above.

## 2. Organization review settings: new `Realm` column (`zerver/models/realms.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `message_review_classifier_url` | `URLField(max_length=2048, null=True)` | `NULL` | Organization default classifier. Realm-admin-only to change (`property_types`). Sent in `/register` (`realm_message_review_classifier_url`) to admins only; others get a boolean `realm_message_review_classifier_configured`. |

Reuses `Realm.waiting_period_threshold` (days) for "new member" (spec Assumption).

## 3. Reviewer notification settings: new `UserBaseSettings` fields (`zerver/models/users.py`)

| Field | Type | Default |
|---|---|---|
| `enable_message_review_emails` | `BooleanField` | `True` |
| `enable_message_review_push_notifications` | `BooleanField` | `True` |

They are added to `notification_setting_types`, so they appear in `/register`, `PATCH /settings`,
`RealmUserDefault` and `realm_user_settings_defaults` automatically (FR-034).

## 4. `HeldMessage` (new; `zerver/models/held_messages.py`)

| Field | Type | Notes |
|---|---|---|
| `id` | `AutoField` | `held_message_id` in the API. |
| `realm` | `FK Realm, CASCADE` | |
| `stream` | `FK Stream, CASCADE` | |
| `recipient` | `FK Recipient, CASCADE` | The stream's recipient (mirrors `ScheduledMessage`). |
| `sender` | `FK UserProfile, CASCADE` | The bot itself for bot sends. Policy uses `bot_owner` (R-02). |
| `sending_client` | `FK Client, CASCADE` | Preserved for the delivered message. |
| `subject` | `CharField(max_length=MAX_TOPIC_NAME_LENGTH)` | Topic. Named `subject` like `Message`/`ScheduledMessage`. |
| `content` | `TextField` | Raw Markdown. Emptied on purge. |
| `rendered_content` | `TextField` | Rendered as the sender. Emptied on purge. |
| `has_attachment` | `BooleanField` | |
| `date_sent` | `DateTimeField` | Original send time. Becomes `Message.date_sent` on approval (FR-024). |
| `version` | `PositiveIntegerField`, default 1 | Increments on each sender edit (FR-012). |
| `last_edit_time` | `DateTimeField null` | |
| `state` | `PositiveSmallIntegerField` (`HeldMessageState`) | `pending=1`, `approved=2`, `rejected=3`, `withdrawn=4`, `expired=5`. |
| `claimed_by` | `FK UserProfile null, SET_NULL, related_name="+"` | |
| `claimed_at` | `DateTimeField null` | Claim valid iff `claimed_at > now − 30 min`. |
| `classifier_verdict` | `PositiveSmallIntegerField null` | `approve=1`, `reject=2`, `review=3`. |
| `classifier_reason` | `TextField null` | Truncated to 1,000 chars. |
| `classifier_error` | `TextField null` | User-facing error string (e.g. "Timed out after 10 seconds"). |
| `classifier_version` | `PositiveIntegerField null` | Version the stored verdict/error applies to. |
| `classifier_retry_at` | `DateTimeField null` | Set for the single 30 s retry (R-10/R-11). |
| `resolved_at` | `DateTimeField null` | |
| `resolved_by` | `FK UserProfile null, SET_NULL, related_name="+"` | Null for classifier/system. |
| `resolved_via` | `PositiveSmallIntegerField null` | `app=1`, `email=2`, `classifier=3`, `system=4` (expiry, permission-loss rejection). |
| `resolution_reason` | `TextField null` | Max 1,000 chars. "Expired" for expiry. |
| `delivered_message` | `FK Message null, SET_NULL` | |
| `sender_waiting_email_sent` | `BooleanField` default False | FR-014 "exactly one". |
| `content_purged_at` | `DateTimeField null` | When content/rendered_content were wiped. |

**Indexes**

- `zerver_heldmessage_pending_by_stream`: `(stream_id, date_sent)` WHERE `state = 1`. Used for the review
  queue, ordered oldest first, and per-channel counts.
- `zerver_heldmessage_pending_by_sender`: `(sender_id, date_sent)` WHERE `state = 1`. Used for the
  sender's own items, the pending limit, and `/register`.
- `zerver_heldmessage_pending_by_time`: `(date_sent)` WHERE `state = 1`. Used by the sweeper for expiry
  and sender emails.
- `zerver_heldmessage_purge`: `(resolved_at)` WHERE `content_purged_at IS NULL AND state IN (3, 5)`.
- `(realm_id, resolved_at)`: used for analytics (median resolution time).

**Validation rules**

- V-H1: `content` and `subject` obey the same limits and normalization as `Message`
  (`normalize_body`, `check_stream_topic`, `MAX_MESSAGE_LENGTH`) (spec: Message limits).
- V-H2: per sender, at most `settings.MAX_PENDING_HELD_MESSAGES_PER_USER` (20) rows in `pending` (FR-015).
- V-H3: all mutations of a pending row happen under `select_for_update` and check `state == pending`.
  Resolve, hand-off and classifier-apply also check the expected `version` (FR-020).

**State transitions**

```text
             ┌──────────── sender edit (version += 1) ─────────────┐
             ▼                                                     │
 [hold] ─► PENDING ──────────────────────────────────────────────┘
             │  claim / release / lapse / hand-off: no state change (claim fields only)
             ├── approve | approve&trust (person, email, classifier) ─► APPROVED  (content purged; delivered_message set)
             ├── reject (person, email, classifier) ─────────────────► REJECTED  (content kept 30 d, then purged)
             ├── approve fails permission re-check ──────────────────► REJECTED  (via=system, reason explains)
             ├── withdraw (sender: app or email) ────────────────────► WITHDRAWN (content purged immediately)
             └── 14 days without resolution ──────────────────────────► EXPIRED   (content kept 30 d, then purged)
```

APPROVED, REJECTED, WITHDRAWN and EXPIRED are terminal. No transition ever goes back to PENDING. On entering a
terminal state: the claim is cleared, all tokens stop working (they check `state`), attachment M2M links
are removed when content is purged, and a `held_messages` `remove` event goes to the entitled users
(computed *before* the transition).

## 5. `HeldMessageEvent` (new; append-only history, FR-041)

| Field | Type | Notes |
|---|---|---|
| `id` | `AutoField` | |
| `held_message` | `FK HeldMessage, CASCADE` | |
| `event_type` | `PositiveSmallIntegerField` | `created=1, edited=2, claimed=3, released=4, claim_lapsed=5, handed_off=6, classified=7, approved=8, rejected=9, withdrawn=10, expired=11`. |
| `acting_user` | `FK UserProfile null, SET_NULL` | Null for classifier/system. |
| `event_time` | `DateTimeField` | |
| `version` | `PositiveIntegerField` | Version at the time of the event. |
| `extra_data` | `JSONField` default `{}` | `handed_off`: `{from_user_id, to_user_id, note}`. `classified`: `{verdict, reason, error, stale}`. Resolutions: `{via, reason, trusted}`. **Never stores message content**, so purging the content of `HeldMessage` is enough to remove it (R-20). |

Index: `(held_message_id, id)`. Rows are never updated. They are deleted only by cascade.

## 6. `HeldMessageActionToken` (new; one-click email links, FR-036–FR-040)

| Field | Type | Notes |
|---|---|---|
| `id` | `AutoField` | |
| `key` | `CharField(max_length=32, unique=True)` | 160-bit random, base32 lowercase (R-18). |
| `held_message` | `FK HeldMessage, CASCADE` | |
| `user` | `FK UserProfile, CASCADE` | The email's recipient; the actor recorded for actions. |
| `role` | `PositiveSmallIntegerField` | `reviewer=1`, `sender=2`. |
| `version_shown` | `PositiveIntegerField` | Version rendered in the email. |
| `date_created` | `DateTimeField` | |

**Rules**: usable only while `held_message.state == pending` (FR-039). The allowed actions are computed at
confirm time from `role` plus the current entitlement (FR-038): the reviewer role gets
view/approve/reject, plus approve&trust if `can_approve_and_trust`; the sender role gets view/withdraw,
and only if `user == held_message.sender`. Rows are deleted when the held message's content is purged.
Not exported.

## 7. `HeldMessageReviewerNotificationState` (new; throttling, FR-035)

| Field | Type | Notes |
|---|---|---|
| `user_profile` | `OneToOneField UserProfile, CASCADE` | |
| `last_digest_sent_at` | `DateTimeField null` | ≤ 1 digest per 10 min. |
| `last_push_sent_at` | `DateTimeField null` | |
| `last_notified_max_held_message_id` | `IntegerField` default 0 | Notify only when new unclaimed items exist since the last notice. |

Not exported (operational state).

## 8. `Attachment.held_messages` (new M2M; `zerver/models/messages.py`)

`held_messages = models.ManyToManyField("zerver.HeldMessage")`. `Attachment.is_claimed()` checks
`messages`, `scheduled_messages` **or** `held_messages`. Access rules: R-19.

## 9. `RealmAuditLog` (`zerver/models/realm_audit_logs.py`)

New `AuditLogEventType` values: `HELD_MESSAGE_APPROVED = 1101`, `HELD_MESSAGE_REJECTED = 1102`,
`HELD_MESSAGE_EXPIRED = 1103`, `HELD_MESSAGE_WITHDRAWN = 1104`. `modified_stream` is set and
`extra_data = {"held_message_id", "via", "trusted", "reason"?}`. Approve & trust additionally produces the
existing `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` (and `USER_GROUP_CREATED` plus
`CHANNEL_GROUP_BASED_SETTING_CHANGED` the first time).

## 10. Derived / non-persisted concepts

- **Entitled viewers** of a held message: `get_held_message_viewer_ids()` (R-04).
- **Reviewed channels** of a user: channels where the user is a recursive member of
  `can_review_messages_group` and has content access. Computed by `get_reviewed_stream_ids(user)` and
  used for the sidebar entry, settings visibility, hand-off eligibility and `/register` counts.
- **Would-be-held** (client-side hint): computed from role, `date_joined`, `waiting_period_threshold`,
  the stream policy and skip-review group membership. Only a hint for skipping local echo; the server
  decides.
