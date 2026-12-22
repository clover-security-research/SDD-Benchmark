# Data Model: Message Review

**Feature**: `001-message-review` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in `zerver/models/held_messages.py` and are exported from
`zerver/models/__init__.py`. Field names follow Zulip conventions: `realm` FK on every
realm-scoped table, `date_*`/`*_at` DateTimeFields, `IntegerChoices`/`Enum` for states,
and `on_delete=CASCADE` for realm/user/stream ownership.

---

## 1. Changes to existing models

### `Stream` (`zerver/models/streams.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `message_review_policy` | `PositiveSmallIntegerField` (`StreamMessageReviewPolicyEnum`: `off=1`, `guests=2`, `new_members=3`, `everyone=4`) | `off` (`db_default` too) | The API uses the string names. FR-002. |
| `can_review_messages_group` | FK `UserGroup`, `on_delete=RESTRICT`, `related_name="+"` | Copy of `can_administer_channel_group` (R4) | Added to `stream_permission_group_settings` with `allow_nobody_group=True, allow_everyone_group=False, default_group_name="channel_creator"`. FR-003. |
| `can_skip_message_review_group` | FK `UserGroup`, `RESTRICT`, `related_name="+"` | System group Nobody | `allow_nobody_group=True, allow_everyone_group=True`. "Nobody" means "none chosen". FR-004. |
| `message_review_trusted_senders_group` | FK `NamedUserGroup`, `null=True`, `on_delete=SET_NULL`, `related_name="+"` | `NULL` | Marks the system-created dedicated group (R5). Not user-settable. |
| `message_review_classifier_mode` | `PositiveSmallIntegerField` (`inherit=1`, `off=2`, `custom=3`) | `inherit` | FR-005. |
| `message_review_classifier_url` | `URLField(max_length=2048, null=True)` | `NULL` | Required when the mode is `custom`, and settable only by realm admins. |

**Validation**:
- A policy other than `off` requires `can_review_messages_group` to have possible members. The
  check rejects the Nobody system group and anonymous groups with no direct members and no
  subgroups (FR-003, US2 AS4). It applies both when the policy changes and when the group changes.
- The mode `custom` requires a URL. Setting the URL or the mode `custom` requires `is_realm_admin`.
- Changing any field requires `can_administer_channel_group` membership or realm admin (FR-001).
  This goes through the existing `access_stream_for_delete_or_update_requiring_metadata_access`
  and `do_change_stream_*` paths, which write audit entries and `stream/update` events (FR-007).

### `Realm` (`zerver/models/realms.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `message_review_classifier_url` | `URLField(max_length=2048, null=True)` | `NULL` | Organization default classifier. Realm-admin only. Added to `Realm.property_types` (`str | None`). |

The existing `waiting_period_threshold` is reused as the new-member threshold (R3).

### `UserBaseSettings` (`zerver/models/users.py`)

| Field | Type | Default |
|---|---|---|
| `enable_review_queue_push_notifications` | `BooleanField` | `True` |
| `enable_review_queue_email_notifications` | `BooleanField` | `True` |

Both are added to `notification_setting_types` (FR-034, R15).

### `Attachment` (`zerver/models/messages.py`)

- `held_messages = ManyToManyField("zerver.HeldMessage")`. `is_claimed()` also returns true when
  held references exist (R20).

### `ScheduledMessage` (`zerver/models/scheduled_jobs.py`)

- `held_message = ForeignKey("zerver.HeldMessage", null=True, on_delete=SET_NULL)`. Set when a
  scheduled message is held at delivery time (R2).

### `AuditLogEventType` (`zerver/models/realm_audit_logs.py`)

- `HELD_MESSAGE_APPROVED = 1101`, `HELD_MESSAGE_REJECTED = 1102`, `HELD_MESSAGE_EXPIRED = 1103`,
  `HELD_MESSAGE_AUTO_REJECTED = 1104`. `modified_stream` = the item's channel; `acting_user` =
  the resolving user, or `NULL` for the classifier or the system. `extra_data` =
  `{held_message_id, via, reason, delivered_message_id?}`.

---

## 2. New models

### `HeldMessage`

A channel message stopped by a review policy.

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | The `held_message_id` in the API. |
| `realm` | FK `Realm`, CASCADE | |
| `stream` | FK `Stream`, CASCADE | Held items never change channel. |
| `recipient` | FK `Recipient`, CASCADE | The channel's recipient, used at delivery. |
| `sender` | FK `UserProfile`, CASCADE, `related_name="+"` | For bots, the bot user. Policy evaluation uses the owner. |
| `sending_client` | FK `Client`, CASCADE | |
| `subject` | `CharField(max_length=MAX_TOPIC_NAME_LENGTH)` | The topic. Uses `topic_name()`, like `Message`/`ScheduledMessage`. |
| `content` | `TextField` | Raw Markdown. Cleared on withdraw or purge. |
| `rendered_content` | `TextField` | Rendered at hold time and on each edit. |
| `mentioned_user_ids` | `ArrayField(IntegerField)`, default `[]` | From the rendering result (FR-036 display). |
| `mentioned_user_group_ids` | `ArrayField(IntegerField)`, default `[]` | |
| `wildcard_mention` | `CharField(null=True)` | `"channel"`, `"topic"` or null. |
| `has_attachment` | `BooleanField` | |
| `date_sent` | `DateTimeField(db_index=True)` | The original send time, used as `forged_timestamp` on approval. |
| `version` | `PositiveIntegerField`, default 1 | Incremented on each sender edit (R9). |
| `last_edit_time` | `DateTimeField(null=True)` | |
| `state` | `PositiveSmallIntegerField` (`pending=1`, `approved=2`, `rejected=3`, `withdrawn=4`, `expired=5`) | |
| `claimed_by` | FK `UserProfile`, null, SET_NULL, `related_name="+"` | |
| `claim_kind` | `PositiveSmallIntegerField(null=True)` (`claim=1`, `hand_off=2`) | |
| `claimed_at` | `DateTimeField(null=True)` | |
| `claim_last_action_at` | `DateTimeField(null=True)` | Drives the 30-minute lapse (FR-018). |
| `handed_off_by` | FK `UserProfile`, null, SET_NULL, `related_name="+"` | |
| `hand_off_note` | `TextField(null=True)` | Max 1000 chars. |
| `classifier_verdict` | `CharField(null=True)` | `approve`/`reject`/`review`. |
| `classifier_reason` | `TextField(null=True)` | Truncated to 1000 chars. |
| `classifier_error` | `TextField(null=True)` | Human-readable error. |
| `classifier_version` | `PositiveIntegerField(null=True)` | The version the verdict or error applies to. |
| `classifier_retry_at` | `DateTimeField(null=True)` | Retry scheduled after a connection error or 5xx (R7). |
| `classifier_attempts` | `PositiveSmallIntegerField`, default 0 | |
| `resolved_at` | `DateTimeField(null=True)` | |
| `resolved_by` | FK `UserProfile`, null, SET_NULL, `related_name="+"` | NULL for the classifier or system. |
| `resolved_by_kind` | `PositiveSmallIntegerField(null=True)` (`user=1`, `classifier=2`, `system=3`) | |
| `resolved_via` | `PositiveSmallIntegerField(null=True)` (`queue=1`, `email=2`, `classifier=3`, `automatic=4`) | |
| `resolution_reason` | `TextField(null=True)` | Rejection reason, "Expired", "Channel archived", or "Sender deactivated". Max 1000 chars. |
| `delivered_message` | FK `Message`, null, SET_NULL, `related_name="+"` | Set on approval. |
| `sender_waiting_email_sent` | `BooleanField`, default False | FR-015. |
| `reviewer_email_notified` | `BooleanField`, default False | Set once the item has appeared in reviewer digests (R15). |
| `content_purged` | `BooleanField`, default False | Set by the 30-day purge or by withdraw. |

**Indexes**:
- Partial `(realm_id, stream_id, date_sent)` WHERE `state = pending`. Used by the queue listing.
- Partial `(sender_id)` WHERE `state = pending`. Used by the per-sender limit (FR-016) and the sender's initial state.
- Partial `(claim_last_action_at)` WHERE `state = pending AND claimed_by_id IS NOT NULL`. Used by lapse.
- Partial `(classifier_retry_at)` WHERE `classifier_retry_at IS NOT NULL`.
- `(realm_id, resolved_at)`. Used by analytics and purge.

**Validation rules**:
- Created only by `do_hold_message`, after all send-permission checks have passed (FR-008).
- The pending count per `(realm, sender)` must be below `settings.MAX_PENDING_HELD_MESSAGES_PER_USER` (FR-016).
- `content` length and topic rules are the same as for normal sends (`normalize_body`, `check_stream_topic`).
- The sender can never be the resolving user (FR-028).

### `HeldMessageEvent`

The append-only history of a held message (US9 AS3, FR-043).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `held_message` | FK `HeldMessage`, CASCADE | |
| `event_type` | `PositiveSmallIntegerField`: `created=1`, `edited=2`, `claimed=3`, `released=4`, `lapsed=5`, `handed_off=6`, `classified=7`, `resolved=8`, `withdrawn=9` | |
| `event_time` | `DateTimeField(db_index=True)` | |
| `acting_user` | FK `UserProfile`, null, SET_NULL | NULL for the classifier or system. |
| `version` | `PositiveIntegerField` | The item's version at the time of the event. |
| `extra_data` | `JSONField(default=dict)` | `edited`: `{prev_topic?}`. `handed_off`: `{from_user_id, to_user_id, note}`. `classified`: `{verdict?, reason?, error?}`. `resolved`: `{action, via, reason?}`. `released`: `{by_admin: bool}`. |

There is no update or delete path. Rows go away only with their `HeldMessage` (realm or channel deletion).

### `HeldMessageActionToken`

A one-click link secret (FR-037–FR-040, R10).

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `held_message` | FK `HeldMessage`, CASCADE | |
| `recipient` | FK `UserProfile`, CASCADE | Actions are attributed to this user, marked via email. |
| `role` | `PositiveSmallIntegerField` (`sender=1`, `reviewer=2`) | Sender: view and withdraw. Reviewer: view, approve, approve & trust (when offered), reject. |
| `token_hash` | `CharField(max_length=64, unique=True)` | SHA-256 hex of the 32-byte random token. The raw token is never stored. |
| `email_version` | `PositiveIntegerField` | The item version shown in the email (US6 AS5). |
| `created_at` | `DateTimeField` | |

**Validity**, computed at use time rather than stored:
- `held_message.state == pending`, the recipient is active, and the realm is not deactivated.
- For the `sender` role: `recipient == held_message.sender`.
- For the `reviewer` role: `can_review_held_message(recipient, held_message)`.
- If the item is not pending, the page shows only its outcome.

### `ReviewerNotificationState`

Throttling for reviewer notifications (R15).

| Field | Type | Notes |
|---|---|---|
| `user_profile` | OneToOne `UserProfile`, CASCADE, primary key | |
| `last_email_at` | `DateTimeField(null=True)` | At most one email per 10 minutes. |
| `last_push_at` | `DateTimeField(null=True)` | At most one push per 10 minutes. |

---

## 3. Relationships

```text
Realm 1─* Stream 1─* HeldMessage *─1 UserProfile (sender)
                              │ 0..1─1 Message (delivered_message)
                              │ *─0..1 UserProfile (claimed_by / resolved_by / handed_off_by)
                              │ 1─* HeldMessageEvent
                              │ 1─* HeldMessageActionToken *─1 UserProfile (recipient)
                              │ *─* Attachment (Attachment.held_messages)
Stream ─ can_review_messages_group ─> UserGroup
Stream ─ can_skip_message_review_group ─> UserGroup
Stream ─ message_review_trusted_senders_group ─> NamedUserGroup (0..1)
UserProfile 1─0..1 ReviewerNotificationState
```

---

## 4. State machine (`HeldMessage.state` plus the claim)

```text
                    ┌──────────── edit (sender; version+1; reclassify) ─────────┐
                    ▼                                                            │
   send ──► PENDING/unclaimed ──claim (reviewer)──► PENDING/claimed ─────────────┘
              ▲      │   ▲                              │   │
              │      │   └─release (claimer|realm admin)┘   │
              │      │   └─lapse (30 min, loop) ────────────┤
              │      │   └─claimer loses rights ────────────┤
              │      │                                       │
              │      │                     hand_off(to, note): claimed_by := to, kind := hand_off
              │      │
              │      ├─approve / approve & trust (reviewer, version match, sender may still post) ─► APPROVED (+Message)
              │      ├─reject(reason) (reviewer, version match) ─────────────────────────────────► REJECTED
              │      ├─classifier approve/reject (unclaimed, version match) ──────────────────────► APPROVED / REJECTED
              │      ├─withdraw (sender) ──────────────────────────────────────────────────────────► WITHDRAWN
              │      ├─14 days (loop) ─────────────────────────────────────────────────────────────► EXPIRED
              │      └─sender deactivated / channel archived ──────────────────────────────────────► REJECTED (auto, via=automatic)
```

**Transition rules**:
- An unclaimed item can be resolved directly by any reviewer of its channel. That claims and
  resolves it in one step, writing both a `claimed` and a `resolved` event (FR-019).
- A claimed item can be resolved, handed off or released only by the claimer. A realm admin may
  also release it (FR-018).
- Every transition takes the row lock first. A request whose precondition fails gets
  `HeldMessageAlreadyResolvedError` (or `…ClaimedError`), which names the actor and the time (FR-023).
- An edit while the item is claimed keeps the claim, but bumps `version`. The reviewer's next
  resolve with the old version fails (FR-020).
- Approve re-runs `check_message` as the sender. A permission failure makes approval fail with an
  explanation, and the item stays pending so it can be rejected (FR-025).
- The terminal states are `approved`, `rejected`, `withdrawn` and `expired`. No transitions leave
  them, so an item is never delivered twice (SC-010).

---

## 5. Retention

| State | Content / rendered / attachments | Metadata |
|---|---|---|
| `approved` | Content stays only on the delivered `Message`. `HeldMessage.content`/`rendered_content` are cleared after delivery. | Kept. |
| `rejected` / `expired` | Kept for 30 days after `resolved_at`, then purged by the daily cron. | Kept. |
| `withdrawn` | Cleared immediately, and attachments used only by the item are deleted. | Kept. |

Purging clears `content`, `rendered_content` and the `mentioned_*` fields, deletes the
`Attachment` rows (and stored files) that only this item references, and sets `content_purged`.
`subject` is kept so the audit log stays readable. **(confirm with maintainers: topic names could be sensitive.)**
