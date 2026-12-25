# Phase 1 Data Model: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are Django models in the `zerver` app. Field names are the
planned names; types are Django field types. "R-nn" refers to
`research.md`.

## 1. `HeldMessage` (new, `zerver/models/held_messages.py`)

A channel message stopped before delivery. Never a `Message` row until
approved (R-01).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | The "held message identifier" of FR-008. |
| `realm` | FK `Realm`, CASCADE | |
| `stream` | FK `Stream`, CASCADE | Never changes after creation. |
| `sender` | FK `UserProfile`, CASCADE | Original sender (a bot stays the sender even though its owner is evaluated). |
| `sending_client` | FK `Client`, CASCADE | Used for the delivered message. |
| `topic_name` | CharField(`MAX_TOPIC_NAME_LENGTH`) | Blanked when content is deleted. |
| `content` | TextField | Blanked on withdrawal and after retention. |
| `rendered_content` | TextField, null | Rendered at hold/edit time (R-11). |
| `rendered_content_version` | IntegerField, null | |
| `has_attachment` | BooleanField | |
| `has_mention` | BooleanField | Reviewer payload only (FR-011). |
| `date_sent` | DateTimeField | Original send time; becomes the delivered message's `date_sent`. |
| `date_held` | DateTimeField, default now | Queue ordering; expiry clock. |
| `last_edit_time` | DateTimeField, null | |
| `version` | PositiveIntegerField, default 1 | +1 on each sender edit (R-06). |
| `state` | PositiveSmallIntegerField | `PENDING=1, APPROVED=2, REJECTED=3, WITHDRAWN=4, EXPIRED=5`. |
| `claimed_by` | FK `UserProfile`, null, SET_NULL | |
| `claimed_at` | DateTimeField, null | |
| `claim_expires_at` | DateTimeField, null | Claim is effective only while in the future (R-07). |
| `claim_via_handoff` | BooleanField, default False | Distinguishes FR-025 access. |
| `classifier_status` | PositiveSmallIntegerField | `NONE=1, QUEUED=2, ANSWERED=3, FAILED=4`. |
| `classifier_version` | PositiveIntegerField, null | Version the stored verdict/error refers to. |
| `classifier_verdict` | CharField(10), null | `approve`, `reject`, `review`. |
| `classifier_reason` | CharField(500), null | Reviewer payload only. |
| `classifier_error` | CharField(500), null | Reviewer payload only. |
| `classifier_attempts` | PositiveSmallIntegerField, default 0 | For the current version. |
| `classifier_retry_at` | DateTimeField, null | Set for the single retry (R-13). |
| `resolved_at` | DateTimeField, null | |
| `resolved_by` | FK `UserProfile`, null, SET_NULL | Null for classifier/system. |
| `resolution_route` | PositiveSmallIntegerField, null | `QUEUE=1, EMAIL=2, CLASSIFIER=3, SYSTEM=4`. |
| `resolution_reason` | CharField(1000), null | Rejection reason; "Expired"; archived-channel reason. |
| `delivered_message_id` | BigIntegerField, null | Plain integer, not an FK, so message deletion/archiving needs no cascade logic. |
| `sender_email_sent` | BooleanField, default False | FR-015 "exactly one". |
| `content_deleted` | BooleanField, default False | Set by withdrawal and retention. |

**Indexes**

- `(realm, state, stream, date_held, id)`: review queue (R-19).
- `(sender, state)`: sender's pending list and cap.
- Partial on `claim_expires_at` where `state = PENDING AND claimed_by IS NOT NULL`: lapse sweep.
- Partial on `classifier_retry_at` where not null: retry sweep.
- Partial on `(state, resolved_at)` where `content_deleted = false`: retention sweep.

**Constraints**

- Check: `state = PENDING` ⇔ `resolved_at IS NULL`.
- Check: `claimed_by IS NULL` ⇔ `claim_expires_at IS NULL`.
- Check: `state = APPROVED` ⇒ `delivered_message_id IS NOT NULL`.

**Validation rules**

- Created only by `do_hold_messages_for_review`, only for channel messages
  that passed `check_message` (FR-007), only when the sender has fewer than
  `MAX_PENDING_HELD_MESSAGES_PER_USER` pending items (FR-016).
- `sender` can never be `claimed_by` or `resolved_by` (FR-036); enforced in
  `access_held_message_for_review` and asserted in the `do_*` functions.
- Content, topic and attachments may change only while `PENDING`, only by
  the sender, only through `check_message` (FR-012).

**State transitions**

```text
                 sender edit (version += 1; classifier re-queued)
                 claim / release / lapse / hand-off (claim fields only)
                        ┌──────────┐
                        ▼          │
   hold ───────────► PENDING ──────┘
                        │
      ┌─────────────────┼──────────────────┬─────────────────────┐
      ▼                 ▼                  ▼                     ▼
  APPROVED          REJECTED           WITHDRAWN              EXPIRED
  (reviewer via     (reviewer via      (sender via            (system,
   queue/email,      queue/email,       queue/email;           14 days)
   or classifier;    classifier, or     system when sender
   delivers a        system when the    is deactivated)
   Message)          channel is
                     archived)
```

- All four right-hand states are terminal. No transition leaves them.
- `PENDING → APPROVED` requires: caller passes R-05 (or is the classifier
  with no effective claim), `expected_version == version`, no effective
  claim by another user, and a successful re-run of `check_message` as the
  sender (FR-028, FR-029). If the re-check fails the item stays `PENDING`.
- `PENDING → REJECTED` by a human requires the same access, version and
  claim conditions.
- `WITHDRAWN`: content deleted immediately. `REJECTED`/`EXPIRED`: content
  deleted after `HELD_MESSAGE_REJECTED_RETENTION_DAYS`. `APPROVED`: held
  copy of the content is deleted at approval (the `Message` is now the
  record).
- Turning review off, or the sender becoming exempt, causes no transition.

## 2. `HeldMessageHistory` (new)

Append-only record of what happened to a held message (FR-027, R-08).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `held_message` | FK `HeldMessage`, CASCADE | |
| `realm` | FK `Realm`, CASCADE | |
| `event_type` | PositiveSmallIntegerField | `HELD, EDITED, CLAIMED, RELEASED, CLAIM_LAPSED, HANDED_OFF, CLASSIFIED, CLASSIFIER_FAILED, APPROVED, REJECTED, EXPIRED, WITHDRAWN`. |
| `event_time` | DateTimeField, default now | |
| `actor` | FK `UserProfile`, null, SET_NULL | Null for classifier and system. |
| `route` | PositiveSmallIntegerField | Same enum as `resolution_route`. |
| `version` | PositiveIntegerField | Item version at the time. |
| `extra_data` | JSONField | `from_user_id`, `to_user_id`, `note` (≤ 1000 chars); `verdict`, `reason`, `error`; `reason` for rejection; `released_by_admin`. Never message content. |

Index: `(held_message, id)`. Visible only through
`access_held_message_for_review`.

## 3. `HeldMessageEmailLink` (new)

Permission for one recipient to act on one held message without signing in
(FR-047–FR-051, R-14).

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `realm` | FK `Realm`, CASCADE | |
| `held_message` | FK `HeldMessage`, CASCADE | |
| `recipient` | FK `UserProfile`, CASCADE | The only person the link acts for. |
| `role` | PositiveSmallIntegerField | `SENDER=1, REVIEWER=2`. Fixed at creation; not derived from the URL. |
| `token_hash` | CharField(64), unique | SHA-256 hex of the emailed token. The raw token is never stored. |
| `date_created` | DateTimeField | |
| `used_at` | DateTimeField, null | Set when an action is confirmed through it. |

Constraints: unique `(held_message, recipient, role)`; check that
`role = SENDER` ⇒ `recipient = held_message.sender` is enforced in code at
creation and re-checked at use (cannot be a DB check across tables).

Lifetime: usable only while the held message is `PENDING` and the
recipient currently has the role's rights; rows are deleted when the held
message's content is deleted. Not exported.

## 4. `HeldMessageReviewerNotice` (new)

Marks that a reviewer has already been told about an item by email or push,
when no email link row exists (content-free emails, push). Keeps the digest
from repeating items (R-15).

| Field | Type |
|---|---|
| `held_message` | FK `HeldMessage`, CASCADE |
| `user` | FK `UserProfile`, CASCADE |
| `channel_type` | PositiveSmallIntegerField (`EMAIL=1, PUSH=2`) |
| `date_sent` | DateTimeField |

Unique `(held_message, user, channel_type)`.

## 5. `Stream` (changed) — "Channel review settings"

| Field | Type | Notes |
|---|---|---|
| `review_policy` | PositiveSmallIntegerField, default `OFF=1` | `OFF=1, GUESTS=2, NEW_MEMBERS=3, EVERYONE=4` (FR-002). |
| `can_review_messages_group` | FK `UserGroup`, RESTRICT | New entry in `stream_permission_group_settings`; requires content access to change; grants metadata access (R-04). |
| `can_skip_message_review_group` | FK `UserGroup`, RESTRICT | New entry; Nobody = none chosen; requires content access to change. |
| `trusted_senders_group` | OneToOne `NamedUserGroup`, null, SET_NULL | The dedicated group created by Approve & trust (R-10). Server-managed. |
| `message_review_classifier_mode` | PositiveSmallIntegerField, default `INHERIT=1` | `INHERIT=1, CUSTOM=2, OFF=3` (FR-037). |
| `message_review_classifier_url` | URLField(2048), null | Required iff mode is `CUSTOM`. Validated per R-13. |
| `message_review_classifier_token` | CharField(64), null | Sent to the classifier in a header. |
| `message_review_classifier_inherit_confirmed` | BooleanField, default False | Private channels use the realm default only when true. |

Rules:

- `review_policy != OFF` ⇒ `can_review_messages_group` is not Nobody.
- All eight fields are changeable only by users who can administer the
  channel; on a private channel also only by users with content access.
- New API fields on the channel object: `review_policy`,
  `can_review_messages_group`, `can_skip_message_review_group`,
  `trusted_senders_group_id`, `message_review_classifier_mode`,
  `message_review_effective_classifier`; and, only for channel
  administrators, `message_review_classifier_url`.

## 6. `Realm` (changed) — "Organization review settings"

| Field | Type | Notes |
|---|---|---|
| `enable_message_review` | BooleanField, default False | Rollout switch; operator-set (R-20). |
| `message_review_default_classifier_url` | URLField(2048), null | Organization administrators only (FR-037). |
| `message_review_default_classifier_token` | CharField(64), null | |

`waiting_period_threshold` (existing) is the new-member threshold.

## 7. `UserProfile` / `RealmUserDefault` (changed)

Added to `UserBaseSettings` so they follow the standard settings API:

| Field | Default | Purpose |
|---|---|---|
| `enable_review_queue_email_notifications` | True | FR-044 digest. |
| `enable_review_queue_push_notifications` | True | FR-044 push. |

Plus `UserProfile.last_review_digest_at` (DateTimeField, null) for the
10-minute limit.

## 8. `Attachment` (changed)

`held_messages = ManyToManyField("zerver.HeldMessage")` (R-12). An
attachment is "unclaimed" only when it has no messages, no scheduled
messages and no held messages.

## 9. Trusted senders group

Not a new model: a `NamedUserGroup` created by the feature, referenced by
`Stream.trusted_senders_group` (R-10). Name
`"<channel name> trusted senders"` with a numeric suffix if taken;
`can_manage_group` = copy of the channel's administrators at creation;
other settings default.

## 10. Classifier

Not stored as a model. Configuration is the URL/token/mode fields on
`Stream` and `Realm`; per-item results are the `classifier_*` fields of
`HeldMessage` and `CLASSIFIED` / `CLASSIFIER_FAILED` history entries.

## 11. Existing tables written by the feature

- `RealmAuditLog`: new `AuditLogEventType` values (R-08); no content.
- `analytics.RealmCount`: `held_messages::day`,
  `held_messages_resolved::day` (R-21).
- `OnboardingStep`: `intro_message_review_banner`.
- `Message`, `UserMessage`, `Attachment.messages`: only on approval, through
  `do_send_messages`.

## 12. Migrations

Ordered, each deployable on its own (`docs/subsystems/schema-migrations.md`):

1. Add `Stream.review_policy`, classifier fields, `trusted_senders_group`;
   `Realm` fields; user setting fields (all with defaults or null).
2. Add the two `Stream` group FKs as nullable.
3. Backfill both FKs to the realm's Nobody system group, in batches
   (`RunPython`, `atomic = False`).
4. Make both FKs non-null.
5. Create `HeldMessage`, `HeldMessageHistory`, `HeldMessageEmailLink`,
   `HeldMessageReviewerNotice`, `Attachment.held_messages`, with indexes and
   constraints.

## 13. Visibility matrix

| Data | Sender | Review-group member | Hand-off claim holder | Org admin (not reviewer) | Channel admin (not reviewer) | Anyone else |
|---|---|---|---|---|---|---|
| Existence, content, topic, attachments of a pending item | own only | yes | that item only, while claim lasts | no | no | no |
| `review_state` waiting / in review | own only | yes | yes | no | no | no |
| Claimer identity, hand-off notes, history | no | yes | yes | claim holder only, via release endpoint | no | no |
| Classifier verdict, reason, error | no | yes | yes | no | no | no |
| Rejected/expired content (≤ 30 days) | no (reason only) | yes | no | no | no | no |
| Classifier URL | no | no | no | realm default only | yes | no |
| Audit log entries (no content) | no | no | no | yes | no | no |
