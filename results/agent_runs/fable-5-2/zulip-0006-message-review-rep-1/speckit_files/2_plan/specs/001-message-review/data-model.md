# Data Model: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are Django models in the `zerver` app (PostgreSQL). New models live in
`zerver/models/held_messages.py` and are re-exported from `zerver/models/__init__.py`. Field
names are proposals for `/speckit-tasks`; the constraints and rules are the design.

## Overview

```text
Realm ──< Stream ──< HeldMessage >── UserProfile (sender)
            │            │  ├──< HeldMessageHistory
            │            │  ├──< HeldMessageActionLink >── UserProfile (recipient)
            │            │  ├──>< Attachment            (Attachment.held_messages)
            │            │  └──> Message                (delivered_message, once approved)
            │            └──> UserProfile               (claimed_by, resolved_by)
            ├──> UserGroup       can_review_messages_group
            ├──> UserGroup       can_skip_review_group
            └──> NamedUserGroup  trusted_senders_group (system-created, nullable)
```

## 1. `HeldMessage` (new)

A channel message stopped by a review policy. Not a `Message` until approved (research R-1).

| Field | Type | Notes |
|-------|------|-------|
| `id` | auto | The "held message identifier" of FR-010. A separate sequence from message IDs. |
| `realm` | FK `Realm`, CASCADE | |
| `sender` | FK `UserProfile`, CASCADE | The sender as it will appear on the delivered message (may be a bot). |
| `stream` | FK `Stream`, CASCADE | Never changes (FR-015). |
| `recipient` | FK `Recipient`, CASCADE | The stream's recipient, as on `ScheduledMessage`. |
| `sending_client` | FK `Client`, CASCADE | Used when delivering. |
| `subject` | `CharField(MAX_TOPIC_NAME_LENGTH)` | Topic; column named as on `Message`/`ScheduledMessage`. |
| `content` | `TextField` | As written. Blank after withdrawal, approval or purge. |
| `rendered_content` | `TextField` | Rendered for the sender and reviewers. Blank when `content` is. |
| `rendered_content_version` | `IntegerField` | As on `Message`. |
| `widget_content` | `TextField`, null | JSON for polls/todo widgets, replayed on delivery. |
| `has_attachment` | `BooleanField` | |
| `mentions` | `JSONField` | Summary from the renderer: user IDs, group IDs, stream/topic wildcard flags (FR-022, FR-034). |
| `date_sent` | `DateTimeField` | Original send time; becomes the delivered message's `date_sent` (FR-033). |
| `read_by_sender` | `BooleanField` | Preserved for delivery, as on `ScheduledMessage`. |
| `version` | `PositiveIntegerField`, default 1 | +1 on each sender edit (FR-031). |
| `last_edit_time` | `DateTimeField`, null | |
| `state` | `PositiveSmallIntegerField` | `WAITING=1`, `APPROVED=2`, `REJECTED=3`, `WITHDRAWN=4`, `EXPIRED=5`. |
| `claimed_by` | FK `UserProfile`, null, SET_NULL | |
| `claimed_at` | `DateTimeField`, null | |
| `claim_expires_at` | `DateTimeField`, null | Claim is in force only while in the future (research R-10). |
| `claim_via_handoff` | `BooleanField`, default False | True when the current claim was received by hand-off. |
| `handoff_note` | `CharField(500)`, null | Note of the current hand-off; plain text (A-13). |
| `classifier_status` | `PositiveSmallIntegerField` | `NONE=0`, `PENDING=1`, `VERDICT_REVIEW=2`, `ERROR=3`, `VERDICT_APPROVE=4`, `VERDICT_REJECT=5`. |
| `classifier_reason` | `TextField`, null | Classifier's reason, or the error description. Never sent to the sender. |
| `classifier_version` | `PositiveIntegerField`, null | Version the latest verdict/error refers to. |
| `resolved_at` | `DateTimeField`, null | |
| `resolved_by` | FK `UserProfile`, null, SET_NULL | Null for classifier and system resolutions. |
| `resolved_via` | `PositiveSmallIntegerField`, null | `QUEUE=1`, `EMAIL=2`, `CLASSIFIER=3`, `SYSTEM=4`, `SENDER=5`. |
| `resolution_reason` | `CharField(500)`, null | Reviewer's reason, or `Expired` / `Sender deactivated` / `Channel archived`. |
| `delivered_message` | FK `Message`, null, SET_NULL | Set on approval. |
| `content_purge_at` | `DateTimeField`, null | `resolved_at` + 30 days for rejected/expired (FR-038). |
| `sender_notified_at` | `DateTimeField`, null | "Waiting for review" email sent (FR-019: exactly once). |
| `reviewers_notified_at` | `DateTimeField`, null | Included in a reviewer email/push batch. |

**Indexes** (partial, as on `ScheduledMessage`):

- `(realm, stream, date_sent)` where `state = WAITING`: the review queue, oldest first.
- `(sender, date_sent)` where `state = WAITING`: the sender's held messages and the limit of FR-013.
- `(claim_expires_at)` where `state = WAITING` and `claimed_by` is not null: lapse sweep.
- `(date_sent)` where `state = WAITING`: expiry sweep.
- `(content_purge_at)` where `content_purge_at` is not null: purge sweep.

**Constraints and validation**:

- `CheckConstraint`: `claimed_by`, `claimed_at` and `claim_expires_at` are all null or all set.
- `delivered_message` is set in the same transaction that sets `state = APPROVED`, and at no
  other time. This is enforced in code rather than by a constraint, because the key becomes
  null again if the delivered message is later deleted.
- Content obeys the same limits as a message (`normalize_body`, `truncate_topic`).
- `resolution_reason` and `handoff_note` ≤ 500 characters, plain text.
- A sender may have at most `settings.MAX_HELD_MESSAGES_PER_USER` (20) rows in `WAITING`;
  counted in the hold transaction after locking the sender's `UserProfile` row (FR-013).

**State transitions** (each under `select_for_update` on the row, research R-6):

```text
                     ┌── approve / approve & trust (reviewer, version must match;
                     │   sender re-checked; not own message) ──────────────► APPROVED
                     │   classifier "approve" (unclaimed, version must match)
 (send, policy       │
  covers sender) ──► WAITING ── reject (reviewer) / classifier "reject" ───► REJECTED
                     │           sender deactivated / channel archived
                     │
                     ├── withdraw (sender only) ───────────────────────────► WITHDRAWN
                     │
                     └── 14 days without resolution ───────────────────────► EXPIRED
```

- All four end states are terminal. Nothing leaves them, and only `WAITING` can be edited,
  claimed, handed off, classified or resolved.
- Within `WAITING`: sender edits (`version` + 1, classifier re-queued); claim; release; lapse;
  hand-off; classifier verdict `review` or error.
- On `APPROVED`: `content` and `rendered_content` are blanked (the `Message` now holds them)
  and attachment links move to the message through `do_claim_attachments`.
- On `WITHDRAWN`: `content`, `rendered_content`, `subject`, `mentions` are blanked and
  attachments removed at once (A-8).
- On `REJECTED` / `EXPIRED`: content is kept until `content_purge_at`, then blanked and
  attachments removed.
- Any terminal transition clears the claim fields.

**Sender-visible status** (derived, FR-018): `in_review` if a claim is in force, else
`waiting`.

## 2. `HeldMessageHistory` (new)

Append-only record of what happened to a held message (FR-029). Rows are only inserted;
there is no update or delete code path other than cascade when the organization, channel or
held message row is deleted.

| Field | Type | Notes |
|-------|------|-------|
| `id` | auto | |
| `held_message` | FK `HeldMessage`, CASCADE | |
| `realm` | FK `Realm`, CASCADE | For export and indexing by organization. |
| `event_type` | `PositiveSmallIntegerField` | `CREATED`, `EDITED`, `CLAIMED`, `RELEASED`, `LAPSED`, `HANDED_OFF`, `CLASSIFIED`, `RESOLVED`, `WITHDRAWN`, `EXPIRED`. |
| `event_time` | `DateTimeField` | |
| `acting_user` | FK `UserProfile`, null, SET_NULL | Null for classifier and system. |
| `via` | `PositiveSmallIntegerField`, null | Same values as `HeldMessage.resolved_via`. |
| `extra_data` | `JSONField` | By type: `EDITED` `{version}`; `RELEASED` `{by_administrator}`; `HANDED_OFF` `{from_user_id, to_user_id, note}`; `CLASSIFIED` `{version, verdict or error, reason, applied}`; `RESOLVED` `{action, reason, version, trusted}`. **Never message content.** |

Index: `(held_message, id)`.

Shown in full to people entitled to review the item. The sender is never shown history.

## 3. `HeldMessageActionLink` (new)

A credential issued in an email to one recipient for one held message (FR-049, research R-15).

| Field | Type | Notes |
|-------|------|-------|
| `id` | auto | |
| `held_message` | FK `HeldMessage`, CASCADE | |
| `recipient` | FK `UserProfile`, CASCADE | The individual the email was sent to; the actor of any action (FR-053). |
| `role` | `PositiveSmallIntegerField` | `REVIEWER=1` (approve, approve & trust, reject), `SENDER=2` (view, withdraw). Fixed at creation. |
| `token_hash` | `CharField(64)`, unique | SHA-256 of a 256-bit random token. The token itself is never stored. |
| `created_at` | `DateTimeField` | |
| `last_used_at` | `DateTimeField`, null | |

- Unique `(held_message, recipient, role)`; a later email to the same person re-issues the
  token for the same row.
- A `SENDER` link is only ever created with `recipient = held_message.sender` (bots receive no
  email), and a `REVIEWER` link only for a user who is a channel reviewer when the email is
  built. Entitlement is checked again each time the link is used.
- Validity is not stored: a link works only while the item is `WAITING` and the recipient is
  still entitled. Rows are deleted when the item's content is purged, and in any case 30 days
  after resolution.
- Never exported.

## 4. `Stream` (changed)

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `review_policy` | `PositiveSmallIntegerField` | `OFF` | Enum `StreamReviewPolicyEnum`: `off=1`, `guests=2`, `new_members=3`, `everyone=4`; API uses the names (FR-002). In `Stream.API_FIELDS`. |
| `can_review_messages_group` | FK `UserGroup`, RESTRICT | channel creator; for existing channels, the current value of `can_administer_channel_group` | In `stream_permission_group_settings`, `..._requiring_content_access` and `..._granting_metadata_access`. `allow_nobody_group=True`, `allow_everyone_group=False`. In `API_FIELDS`. |
| `can_skip_review_group` | FK `UserGroup`, RESTRICT | `role:nobody` | In `stream_permission_group_settings`. `allow_nobody_group=True`, `allow_everyone_group=True`. In `API_FIELDS`. |
| `trusted_senders_group` | FK `NamedUserGroup`, null, SET_NULL | null | The group the system created for this channel (FR-036). Not in `API_FIELDS`; the queue item's `can_trust` carries the consequence. |
| `review_classifier_mode` | `PositiveSmallIntegerField` | `INHERIT` | `inherit=1`, `custom=2`, `off=3` (FR-041). **Not** in `API_FIELDS`. |
| `review_classifier_url` | `URLField(max_length=2048)`, null | null | Required iff mode is `custom`. `http`/`https` only. **Not** in `API_FIELDS`, events or `/register` (FR-008). |

**Validation**:

- `review_policy ≠ off` requires a review group that is neither `role:nobody` nor an empty
  anonymous group (FR-003), checked whichever side changes.
- Changing `can_review_messages_group`, the classifier fields, or `review_policy` from `off`
  to another value requires content access to the channel in addition to the permission to
  administer it (FR-006, research R-4).
- Any change is refused when the feature is not enabled for the organization (FR-054).
- Changing `review_policy` to `off` leaves waiting items in place (A-10).

**Migrations** (see `docs/subsystems/schema-migrations.md`): add nullable group columns,
back-fill in a separate non-atomic data migration in batches, then make them non-null — the
three-step pattern used for the existing `can_*_group` stream settings. `review_policy` and the
classifier fields are added with constant defaults (no table rewrite in PostgreSQL ≥ 11).

## 5. `Realm` (changed)

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `default_review_classifier_url` | `URLField(max_length=2048)`, null | null | Organization default classifier (FR-041). Set by organization administrators through a dedicated endpoint. **Not** in `Realm.property_types`, `/register` or realm events. |

`Realm.waiting_period_threshold` (existing) is the new-member threshold (A-19).

## 6. `UserBaseSettings` (changed; applies to `UserProfile` and `RealmUserDefault`)

| Field | Type | Default |
|-------|------|---------|
| `enable_review_queue_email_notifications` | `BooleanField` | True |
| `enable_review_queue_push_notifications` | `BooleanField` | True |

Added to `property_types` so the existing `PATCH /settings`, `user_settings` events and
realm-level defaults apply. `UserProfile` also gets `last_review_queue_email_time`
(`DateTimeField`, null) to enforce "at most one email every 10 minutes" (FR-047).

## 7. `Attachment` (changed)

| Field | Type | Notes |
|-------|------|-------|
| `held_messages` | `ManyToManyField(HeldMessage)` | Like `scheduled_messages`. A link is created only for files the sender may themselves reference (research R-8). It does not change `is_realm_public` / `is_web_public`. |

Access rule added to `validate_attachment_request`: a user may open a file linked to a held
message they are entitled to review while it is `WAITING`, or, as a channel reviewer, while a
rejected/expired item's content is retained. `get_old_unclaimed_attachments` counts these links
as references.

## 8. Trusted senders group (existing `NamedUserGroup`, created by the system)

- Created on the first Approve & trust in a channel whose skip-review group is `role:nobody`.
- `name`: "\<channel name\> trusted senders", truncated/de-duplicated to satisfy the existing
  name rules; `description` names the channel.
- `can_manage_group`: a copy of the channel's `can_administer_channel_group` at creation.
  Other group settings take their defaults.
- Recorded in `Stream.trusted_senders_group` and set as `can_skip_review_group`.
- Members are added only as **direct** members, with the reviewer as `acting_user`
  (`USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` audit entry).

## 9. `RealmAuditLog` (existing table, new usage)

| Event | Type | `extra_data` |
|-------|------|--------------|
| Review policy / classifier mode / classifier address changed | `CHANNEL_PROPERTY_CHANGED` | old value, new value, property name; addresses stored without user-info or query string |
| Review group / skip-review group changed | `CHANNEL_GROUP_BASED_SETTING_CHANGED` | existing format |
| Organization default classifier changed | `REALM_PROPERTY_CHANGED` | as above |
| Held message resolved | `HELD_MESSAGE_RESOLVED` (new, next free value in the channel/message range) | `{held_message_id, action: approved│rejected│withdrawn│expired, via, trusted}`; `acting_user` = individual or null; `modified_stream`; **no content** |
| Sender trusted | `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` (+ `USER_GROUP_CREATED` the first time) | existing format |

## 10. Statistics (existing `analytics` tables)

`LoggingCountStat`s on `RealmCount`: `messages_held::day`,
`held_messages_resolved::day` (subgroup `"<outcome>:<via>"`),
`held_message_resolution_seconds::day` (FR-057).

## Entitlement summary

| Actor | See content | Edit / withdraw | Claim | Approve / reject | Approve & trust | Hand off | Release | History |
|-------|-------------|-----------------|-------|------------------|-----------------|----------|---------|---------|
| Sender | own | yes, while waiting | – | never own (FR-027) | never | – | – | no |
| Channel reviewer (member of `can_review_messages_group`, active, not guest) | yes | no | if unclaimed | if claimer, or unclaimed (claims in one step) | if R-11 conditions hold | if claimer | own claim | yes |
| Hand-off claimer (not a channel reviewer) | yes, while claim in force and can read channel | no | – | yes | **no** | yes | own claim | yes |
| Organization administrator who is neither | **no** | no | no | no | no | no | any claim (metadata only) | no |
| Classifier | sent content | – | – | automatic, if waiting, unclaimed, same version | – | – | – | – |
| Anyone else | no; cannot tell the item exists | | | | | | | |
