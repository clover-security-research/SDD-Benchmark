# Data Model: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in a new module, `zerver/models/message_review.py`,
re-exported from `zerver/models/__init__.py`, following the
`zerver/models/scheduled_jobs.py` layout. Schema changes ship as Django
migrations in `zerver/migrations/`. Following
`docs/subsystems/schema-migrations.md`, adding new fields to `Stream`
and `UserProfile` uses `db_default` so the migration does not need to
rewrite tables. The migration plan must be reviewed with maintainers
before implementation (spec Assumptions; AGENTS.md).

## Changes to existing models

### `Stream` (`zerver/models/streams.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `review_policy` | `PositiveSmallIntegerField` (`ReviewPolicyEnum`: `off=1`, `guests=2`, `new_members=3`, `everyone=4`) | `off` (`db_default`) | FR-002. API values are the strings `off`, `guests`, `new_members`, `everyone`. |
| `can_review_messages_group` | `ForeignKey(UserGroup, on_delete=RESTRICT, related_name="+")` | Nobody system group | Added to `stream_permission_group_settings` with `allow_nobody_group=True, allow_everyone_group=False`. **Not** added to the content/metadata access lists (research R4). |
| `can_skip_review_group` | `ForeignKey(UserGroup, on_delete=RESTRICT, related_name="+")` | Nobody system group | `allow_nobody_group=True, allow_everyone_group=True`. FR-004. |
| `review_trusted_senders_group` | `ForeignKey(NamedUserGroup, null=True, on_delete=SET_NULL, related_name="+")` | `NULL` | Identifies the dedicated group created by Approve & trust (R5). Read-only in the API. |
| `review_classifier_mode` | `PositiveSmallIntegerField` (`ReviewClassifierModeEnum`: `inherit=1`, `custom=2`, `off=3`) | `inherit` | FR-005. |
| `review_classifier_url` | `URLField(null=True)` | `NULL` | Required iff mode = `custom`. |
| `review_classifier_token` | `CharField(max_length=32, null=True)` | `NULL` | Generated when a custom URL is set (R8). Visible only to users who can administer the channel. |

**Validation rules**:

- `review_policy != off` ⇒ `can_review_messages_group` is not Nobody
  (FR-003). When policy turns on, the default copy happens as
  described in research R4.
- `review_policy != off` is rejected if the realm is not in
  `MESSAGE_REVIEW_REALM_ALLOWLIST` (R16).
- `review_classifier_mode == custom` ⇒ `review_classifier_url` is a
  valid `http`/`https` URL. Any other mode ⇒ URL and token are cleared.
- Only users who pass `access_stream_for_administration`-style checks
  (channel administrators and realm administrators) may change these
  fields (FR-001, US7 AS3).

**Audit log**: every change creates a `RealmAuditLog` row with
`old_value`/`new_value`. Group settings use
`CHANNEL_GROUP_BASED_SETTING_CHANGED`; the other fields use
`CHANNEL_PROPERTY_CHANGED` (FR-007). The token value is never logged.

### `Realm` (`zerver/models/realms.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `message_review_classifier_url` | `URLField(null=True)` | `NULL` | Organization default classifier (FR-005). Editable by realm administrators via `PATCH /realm`. |
| `message_review_classifier_token` | `CharField(max_length=32, null=True)` | `NULL` | Generated when the URL is set. Sent only to admins. |

Reused without change: `waiting_period_threshold` (new-member age).

### `UserProfile` / `UserBaseSettings` (`zerver/models/users.py`)

| Field | Type | Default |
|---|---|---|
| `enable_message_review_email_notifications` | `BooleanField` | `True` |
| `enable_message_review_push_notifications` | `BooleanField` | `True` |

They are added to `notification_setting_types`, which puts them in the
API, `realm_user_settings_defaults` and the settings UI (FR-040).

### `Attachment` (`zerver/models/messages.py`)

| Field | Type | Notes |
|---|---|---|
| `held_messages` | `ManyToManyField("zerver.HeldMessage")` | Mirrors `scheduled_messages` (R10). `is_claimed()` and `get_old_unclaimed_attachments` consider it. |

### `RealmAuditLog` (`zerver/models/realm_audit_logs.py`)

New `AuditLogEventType` members: `HELD_MESSAGE_APPROVED`,
`HELD_MESSAGE_REJECTED`, `HELD_MESSAGE_EXPIRED`,
`HELD_MESSAGE_WITHDRAWN` and `HELD_MESSAGE_HANDED_OFF`. Numbers are
assigned at implementation in the channel (600s) range. `modified_stream`
is the channel. `extra_data`:
`{"held_message_id", "via", "version", "reason"?, "message_id"?, "to_user_id"?}`
(FR-029, FR-039).

## New models

### `HeldMessage`

A channel message stopped by a review policy (spec Key Entity "Held message").

| Field | Type | Notes |
|---|---|---|
| `id` | `AutoField` | Exposed as `held_message_id`. |
| `realm` | `FK Realm, CASCADE` | |
| `stream` | `FK Stream, CASCADE` | Fixed at creation. Senders cannot change it (spec assumption). Deleted together with the channel. |
| `sender` | `FK UserProfile, CASCADE` | For bots, the bot itself. Policy uses the owner (R2). |
| `sending_client` | `FK Client, CASCADE` | Used when the message is delivered. |
| `subject` | `CharField(MAX_TOPIC_NAME_LENGTH)` | Topic. `topic_name()`/`set_topic_name()` as in `ScheduledMessage`. |
| `content` | `TextField(null=True)` | Raw Markdown. Set to `NULL` when content is deleted (withdrawn immediately; rejected/expired after 30 days). |
| `rendered_content` | `TextField(null=True)` | Rendered with `no_previews`. No mention side effects (R11). |
| `has_attachment` | `BooleanField(default=False)` | |
| `date_sent` | `DateTimeField` | Original send time. Becomes `Message.date_sent` on approval (FR-024). |
| `version` | `PositiveIntegerField(default=1)` | Incremented on every sender edit (R6). |
| `state` | `PositiveSmallIntegerField` (`HeldMessageState`) | `pending=1`, `approved=2`, `rejected=3`, `withdrawn=4`, `expired=5`. |
| `claimed_by` | `FK UserProfile, null, SET_NULL` | |
| `claim_expires_at` | `DateTimeField(null=True)` | Claim active iff `> now()` (R7). Reset to now+30 min on each claimer action. |
| `claimed_via_hand_off` | `BooleanField(default=False)` | True when the claim came from a hand-off. Hand-off recipients see the item even if they are not reviewers of this channel (FR-016/017). |
| `classifier_verdict` | `PositiveSmallIntegerField(null=True)` | `approve`, `reject`, `review`. |
| `classifier_reason` | `TextField(null=True)` | Truncated to 1,000 characters. |
| `classifier_error` | `TextField(null=True)` | Shown on the item (FR-031). |
| `classifier_version` | `PositiveIntegerField(null=True)` | Version the verdict/error applies to. |
| `classifier_retry_at` | `DateTimeField(null=True)` | One retry (R8). |
| `sender_email_sent` | `BooleanField(default=False)` | FR-014: at most one email per item. |
| `resolved_by` | `FK UserProfile, null, SET_NULL` | Person who resolved. `NULL` for classifier/system. |
| `resolution_via` | `PositiveSmallIntegerField(null=True)` | `HeldMessageResolutionChannel`: `queue`, `email`, `classifier`, `automatic`. |
| `resolved_at` | `DateTimeField(null=True)` | |
| `resolution_reason` | `TextField(null=True)` | Rejection reason shown to sender, or "Expired" / "Channel archived". |
| `delivered_message` | `FK Message, null, SET_NULL` | Set on approval. |

**Indexes** (partial, like `ScheduledMessage.Meta.indexes`):

- `zerver_heldmessage_pending_by_stream`: `(realm, stream, date_sent)`
  where `state=pending`. Serves the Review queue (oldest first) and
  badge counts.
- `zerver_heldmessage_pending_by_sender`: `(realm, sender)` where
  `state=pending`. Serves the sender list and the per-user limit
  (FR-015).
- `zerver_heldmessage_pending_by_claimer`: `(claimed_by)` where
  `state=pending`. Serves hand-off queues and lapse cleanup.
- `zerver_heldmessage_pending_by_date`: `(date_sent)` where
  `state=pending`. Serves expiry and the email jobs.
- `zerver_heldmessage_resolved_for_purge`: `(resolved_at)` where
  `content IS NOT NULL AND state IN (rejected, expired, withdrawn)`.

**State transitions** (all under `select_for_update`, see R6):

```text
            ┌──────────── sender edit (version += 1) ────────────┐
            │                                                     │
 (send) ──► pending ──claim / release / lapse / hand-off──► pending
            │
            ├── approve / approve&trust  (person: version must match; classifier) ──► approved
            ├── reject                    (person: version must match; classifier) ──► rejected
            ├── sender withdraw / sender deactivated                               ──► withdrawn
            └── 14 days elapsed / channel archived                                 ──► expired | rejected("Channel archived")
 approved, rejected, withdrawn, expired: terminal (edits/actions refused, US2 AS5)
```

- Approval re-runs `check_message` for the sender at approval time
  (edge case "Sender loses access"). If it raises, the item stays
  `pending` and the error is returned to the reviewer.
- Approval with `approve_and_trust` and the group-membership change
  happen in one transaction (FR-025).

**Permission predicates** (in `zerver/lib/message_review.py`; each one
is the only place its rule lives):

- `can_view_held_message(user, held)`: user is the sender, a reviewer
  of `held.stream`, or the active claimer of a hand-off.
- `is_reviewer_of_channel(user, stream)`: user is an active member of
  `can_review_messages_group` (recursive).
- `can_resolve_held_message(user, held)`: not the sender (FR-034); and
  either the active claimer, or a reviewer of the channel when the
  item is unclaimed.
- `can_release_claim(user, held)`: the claimer or a realm
  administrator.
- `can_receive_hand_off(user, held)`: active, not the sender, the
  channel content is readable by them under existing access rules
  (`has_content_access` / `access_stream_by_id` semantics), and they
  are a reviewer of at least one channel (FR-033).
- `can_approve_and_trust(user, held)`: research R5.

**Limits**: the count of pending rows per sender must stay ≤
`settings.MESSAGE_REVIEW_MAX_PENDING_PER_USER` (default 20). This is
checked inside the hold transaction (FR-015).

### `HeldMessageHistoryEntry`

Append-only history (spec Key Entity "Held message history event").

| Field | Type | Notes |
|---|---|---|
| `held_message` | `FK HeldMessage, CASCADE` | |
| `event_type` | `PositiveSmallIntegerField` | `created`, `edited`, `claimed`, `released`, `claim_lapsed`, `handed_off`, `classified`, `classifier_error`, `approved`, `rejected`, `withdrawn`, `expired`, `stale_verdict_ignored`. |
| `acting_user` | `FK UserProfile, null, SET_NULL` | `NULL` = classifier or system. |
| `timestamp` | `DateTimeField` | |
| `version` | `PositiveIntegerField` | Version at the time of the event. |
| `via` | `PositiveSmallIntegerField(null=True)` | queue / email / classifier / automatic. |
| `extra_data` | `JSONField(default=dict)` | e.g. `{"to_user_id", "note"}` for hand-off; `{"verdict", "reason"}` for classifier; `{"prev_topic"}` for edits. Never contains previous content. Content history is not retained, so withdrawn and purged content is really gone. |

Index: `(held_message, id)`.

### `HeldMessageActionLink`

One-click email credential (spec Key Entity "One-click action link"; R9).

| Field | Type | Notes |
|---|---|---|
| `held_message` | `FK HeldMessage, CASCADE` | |
| `recipient` | `FK UserProfile, CASCADE` | The only person the link acts as. |
| `role` | `PositiveSmallIntegerField` | `reviewer` (view, approve, approve & trust if offered, reject) or `sender` (view, withdraw) (FR-035). |
| `token_hash` | `CharField(max_length=64, unique=True)` | SHA-256 hex of the token. |
| `email_version` | `PositiveIntegerField` | Version shown in the email (US5 AS4 "changed since"). |
| `created_at` | `DateTimeField` | |
| `expires_at` | `DateTimeField` | `created_at + 14 days` (FR-038). |

A link is valid iff `now < expires_at`, the item is `pending`, the
recipient is active, and the recipient passes the live permission
predicate for the requested action. Nothing is cached.

### `MessageReviewDigestState`

| Field | Type | Notes |
|---|---|---|
| `user_profile` | `OneToOneField(UserProfile, CASCADE)` | |
| `last_digest_sent_at` | `DateTimeField` | Enforces at most one digest per 10 minutes per reviewer (FR-040). |

## Relationships

```text
Realm 1─* Stream 1─* HeldMessage *─1 UserProfile (sender)
                         │ 1
                         ├─* HeldMessageHistoryEntry
                         ├─* HeldMessageActionLink *─1 UserProfile (recipient)
                         ├─* Attachment (M2M held_messages)
                         └─0..1 Message (delivered_message)
Stream ─ can_review_messages_group ─► UserGroup
Stream ─ can_skip_review_group ─────► UserGroup
Stream ─ review_trusted_senders_group ─► NamedUserGroup (0..1)
```

## Data lifecycle

| State | Content | Metadata row | History |
|---|---|---|---|
| pending | kept | kept | kept |
| approved | kept (then lives on as `Message`; follows realm retention via `delivered_message`) | kept | kept |
| withdrawn | deleted immediately (FR-013) | kept | kept (no content) |
| rejected / expired | deleted after 30 days (FR-027) | kept | kept |
| channel deleted | `CASCADE` | deleted | deleted |
| realm deleted / scrubbed | `CASCADE`. `do_scrub_realm` and data export (`zerver/lib/export.py`) must include/exclude the new tables explicitly. | | |

`zerver/lib/export.py` must handle the new tables. Pending held
messages are exported the same way as `ScheduledMessage`: by a custom
fetch limited to exportable sender IDs (see
`get_exportable_scheduled_message_ids`). History entries and action
links are not exported. Action links are credentials and must never
be exported.
