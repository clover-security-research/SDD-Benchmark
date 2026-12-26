# Data Model: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Django models in the `zerver` app. New models go in `zerver/models/held_messages.py`; migrations start after `0818` and follow `docs/subsystems/schema-migrations.md`. Field names are proposals to be kept unless a reviewer prefers otherwise.

## New entities

### HeldMessage

A channel message stopped before delivery (spec: *Held message*).

| Field | Type | Notes |
|---|---|---|
| `id` | auto | The "held message ID" given to clients. Unrelated to message IDs. |
| `realm` | FK `Realm`, CASCADE | Every query filters on it. |
| `stream` | FK `Stream`, CASCADE | Fixed for the life of the row (FR-011). |
| `sender` | FK `UserProfile`, CASCADE | Account the message will be delivered from. |
| `review_subject` | FK `UserProfile`, CASCADE | User whose standing caused the hold: the sender, the bot's owner at hold time, or the creator of the channel email address (R2). |
| `sending_client` | FK `Client` | Passed to delivery. |
| `topic_name` | text, max `MAX_TOPIC_NAME_LENGTH` | Emptied on purge. |
| `content` | text | Raw Markdown, latest version only. Emptied on approval, withdrawal and purge. |
| `rendered_content` | text, null | Rendered for display without side effects; no link previews. |
| `widget_content` | JSON, null | Poll / to-do definition, delivered on approval. |
| `has_attachment` | bool | |
| `mentions_users` | bool | True if the content has a user, group or wildcard mention (FR-017). |
| `date_sent` | datetime | Original send time; becomes `Message.date_sent` (FR-032). |
| `position_message_id` | int | Largest message ID in the realm at hold time (R3). |
| `version` | positive int, default 1 | +1 on every sender edit (FR-031). |
| `state` | small int enum | `PENDING=1`, `APPROVED=2`, `REJECTED=3`, `WITHDRAWN=4`, `EXPIRED=5`. |
| `claimed_by` | FK `UserProfile`, null, SET_NULL | |
| `claimed_at` | datetime, null | |
| `claim_expires_at` | datetime, null | 30 minutes after the claimer's last action (FR-024). |
| `claim_is_handoff` | bool, default false | True when the claim came from a hand-off (FR-027). |
| `handoff_note` | text, max 1000, default "" | Shown to the holder and reviewers. |
| `classifier_status` | small int enum | `NONE=1`, `PENDING=2`, `VERDICT_REVIEW=3`, `FAILED=4`, `APPLIED=5`. |
| `classifier_reason` | text, max 500, default "" | Untrusted plain text (FR-051). |
| `classifier_version` | int, null | Version last sent to the classifier (FR-047). |
| `classifier_retry_at` | datetime, null | Single retry (FR-048). |
| `resolved_at` | datetime, null | |
| `resolved_by` | FK `UserProfile`, null, SET_NULL | Null for classifier and system. |
| `resolved_via` | small int enum, null | `QUEUE=1`, `EMAIL=2`, `CLASSIFIER=3`, `SYSTEM=4`, `SENDER=5`. |
| `resolution_reason` | text, max 1000, default "" | Reviewer's reason, or "Expired". |
| `delivered_message_id` | int, null | ID of the delivered message. Plain integer so that deleting the message later does not touch this row. |
| `sender_email_sent` | bool, default false | "Still waiting" email sent once (FR-013). |

**Indexes**: `(realm, stream, state, date_sent)` for queues; `(sender, state)` for the sender's list and the pending limit; partial indexes on `claim_expires_at` and `resolved_at` for the periodic job.

**Validation rules**

- Created only by `do_hold_message` from a `SendMessageRequest` that passed `check_message` (FR-008); channel messages only (FR-009).
- At most `MAX_PENDING_HELD_MESSAGES_PER_USER` (20) rows in `PENDING` per sender-side principal (FR-014).
- `content` and `topic_name` obey the same limits as messages; edits are validated by running `check_message` again.
- `claimed_by` is never the sender, the sender's bot owner or `review_subject`.
- Earlier versions of the content are not stored (spec: "kept no longer than the held message itself").

**State transitions**

```text
                    ┌─ approve (reviewer | hand-off holder | classifier) ─→ APPROVED
                    │     requires: version match, claim rule, not own message,
                    │     sender may still post; creates the Message
 (send held) → PENDING ─ reject (reviewer | holder | classifier | system) ─→ REJECTED
                    │     system: sender deactivated, channel archived
                    ├─ withdraw (sender) ─→ WITHDRAWN   content deleted at once
                    └─ 14 days ─→ EXPIRED               reason "Expired"
```

All four resolved states are final. While `PENDING`: sender edit (`version` + 1, classifier re-run), claim, release, lapse, hand-off, classifier result. None of these changes `state`.

After resolution: `APPROVED` and `WITHDRAWN` have no content. `REJECTED` and `EXPIRED` keep content for 30 days for the channel's reviewers (FR-038). Thirty days after `resolved_at` the row and its dependants are deleted.

### HeldMessageEvent

Append-only history shown to reviewers (spec: *Held message history*, FR-022).

| Field | Type | Notes |
|---|---|---|
| `held_message` | FK `HeldMessage`, CASCADE | |
| `event_type` | small int enum | `CREATED`, `EDITED`, `CLAIMED`, `RELEASED`, `CLAIM_LAPSED`, `HANDED_OFF`, `CLASSIFIED`, `CLASSIFIER_FAILED`, `APPROVED`, `REJECTED`, `WITHDRAWN`, `EXPIRED`. |
| `actor` | FK `UserProfile`, null, SET_NULL | Null for classifier and system. |
| `event_time` | datetime | |
| `extra_data` | JSON | `version`, hand-off recipient and note, classifier verdict, route. Never message content. |

Never sent to the sender.

### ChannelTrustedSender

The channel's own list of people who are not held there (spec: *Trusted senders of a channel*, FR-006, FR-035).

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `stream` | FK `Stream`, CASCADE | |
| `user` | FK `UserProfile`, CASCADE | The review subject of the approved message. |
| `added_by` | FK `UserProfile`, null, SET_NULL | Reviewer who chose Approve & trust. |
| `date_added` | datetime | |

Unique on `(stream, user)`. Has no relationship to `UserGroup` and is read by nothing except `get_review_hold_decision`, so trusting grants nothing outside this channel.

### HeldMessageActionLink

Permission to act on one held message from an email (spec: *Email action link*, FR-041 to FR-044).

| Field | Type | Notes |
|---|---|---|
| `held_message` | FK `HeldMessage`, CASCADE | |
| `recipient` | FK `UserProfile`, CASCADE | The only identity the link can act as. |
| `audience` | small int enum | `REVIEWER=1` (view, approve, approve & trust, reject), `SENDER=2` (view, withdraw). |
| `token_hash` | char(64), unique | SHA-256 of the token; the token is not stored. |
| `date_created` | datetime | |

Unique on `(held_message, recipient, audience)`. Its existence also records that the recipient was emailed about the item (R11).

## Changes to existing entities

### Stream (`zerver/models/streams.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `review_policy` | small int, `StreamReviewPolicyEnum` | `off` | `off=1`, `guests=2`, `new_members=3`, `everyone=4` (FR-003). |
| `can_review_messages_group` | FK `UserGroup`, RESTRICT | Nobody | Review group (FR-004). `allow_everyone_group=False`. Requires content access to change; grants metadata access. |
| `can_skip_message_review_group` | FK `UserGroup`, RESTRICT | Nobody | Skip-review group (FR-005). Requires content access to change. |
| `review_classifier_policy` | small int enum | `organization_default` (public), `disabled` (private) | `organization_default=1`, `custom=2`, `disabled=3` (FR-045, R9). |
| `review_classifier_url` | URL text, null | null | Used when policy is `custom`. Not included in channel objects sent to clients. |

Rules: `review_policy != off` requires `can_review_messages_group` ≠ Nobody (FR-004); `review_classifier_policy = custom` requires a valid URL; none of these can be changed when `Realm.message_review_enabled` is false.

Migration: add the two group columns as nullable, backfill with the realm's Nobody system group, then make them non-null, as earlier channel group settings were added.

### Realm (`zerver/models/realms.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `message_review_enabled` | bool | false | FR-053. Set by the server operator. |
| `default_review_classifier_url` | URL text, null | null | FR-045. Administrators only; not in the realm state sent to all users. |

`waiting_period_threshold` (existing) is the new-member threshold.

### UserBaseSettings (`zerver/models/users.py`)

| Field | Default | Notes |
|---|---|---|
| `enable_message_review_email_notifications` | true | FR-039. |
| `enable_message_review_push_notifications` | false | FR-039. |

Plus `last_message_review_email_time` (datetime, null) on `UserProfile` for the 10-minute spacing.

### Attachment (`zerver/models/messages.py`)

`held_messages = ManyToManyField(HeldMessage)`; see research R7.

### RealmAuditLog (`zerver/models/realm_audit_logs.py`)

New `AuditLogEventType` values `CHANNEL_HELD_MESSAGE_RESOLVED`, `CHANNEL_TRUSTED_SENDER_ADDED`, `CHANNEL_TRUSTED_SENDER_REMOVED`; `modified_stream` and, for trust, `modified_user` are set. `extra_data` holds identifiers, action and route only (FR-020, FR-052).

### Other

- `zerver/lib/onboarding_steps.py`: one new `OneTimeNotice` (FR-054).
- `analytics/lib/counts.py`: three `LoggingCountStat`s (R12).
- `zerver/lib/export.py`: new tables registered as not exported (R12).
- `zproject/default_settings.py`: limits and durations (R11), two rate-limiting rules (R8, R9).

## Relationships

```text
Realm 1──* Stream 1──* HeldMessage *──1 UserProfile (sender)
                │           │  *──1 UserProfile (review_subject)
                │           │  *──0..1 UserProfile (claimed_by, resolved_by)
                │           ├──* HeldMessageEvent
                │           ├──* HeldMessageActionLink *──1 UserProfile (recipient)
                │           └──*…* Attachment
                ├──* ChannelTrustedSender *──1 UserProfile
                └──1 UserGroup ×2 (review group, skip-review group)
```
