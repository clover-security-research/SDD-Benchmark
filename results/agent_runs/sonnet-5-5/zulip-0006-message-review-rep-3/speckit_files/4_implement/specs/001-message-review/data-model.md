# Data Model: Message Review

Django models, migrations under `zerver/migrations/`. Names are greppable
and follow existing conventions (`zerver/models/`).

## Stream (existing, new columns)

| Field | Type | Notes |
|---|---|---|
| `review_policy` | smallint enum | `OFF=1` (default), `GUESTS=2`, `NEW_MEMBERS=3`, `EVERYONE=4` (FR-002) |
| `can_review_messages_group` | FK UserGroup (RESTRICT) | Registered in `stream_permission_group_settings`; default = channel administrators; "nobody" rejected while policy != OFF (FR-003) |
| `can_skip_review_group` | FK UserGroup, null | Registered as group setting; any realm group allowed (FR-004) |
| `review_trusted_group` | FK UserGroup, null, SET_NULL | Set only when the server auto-created the "<channel> trusted senders" group; drives Approve & trust eligibility (FR-005/006) |
| `review_classifier_mode` | smallint enum | `INHERIT=1` (default), `CUSTOM=2`, `OFF=3` (FR-007) |
| `review_classifier_url` | text, null | Required iff mode is CUSTOM; validated URL |

## Realm (existing, new columns)

| Field | Type | Notes |
|---|---|---|
| `default_review_classifier_url` | text, null | Org default classifier (story 6.7, 7) |
| `message_review_enabled` | bool, default False | Rollout switch (FR-051); combined with a server setting default |

## HeldMessage (new)

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm | |
| `stream` | FK Stream | |
| `recipient` | FK Recipient | Channel recipient |
| `sender` | FK UserProfile | |
| `sending_client` | FK Client | |
| `topic_name` | varchar(MAX_TOPIC_NAME_LENGTH) | Latest |
| `content` / `rendered_content` | text, null | Nulled by retention job (30 days after terminal non-approval) |
| `rendered_content_version` | int | As in other message tables |
| `date_sent` | datetime | Original send time, used at delivery |
| `attachments` | M2M Attachment | Latest set |
| `state` | smallint enum | `PENDING`, `APPROVED`, `REJECTED`, `WITHDRAWN`, `EXPIRED` |
| `version` | int, default 1 | Incremented on sender edit; checked on resolve (FR-028) |
| `claimed_by` | FK UserProfile, null | |
| `claimed_at` | datetime, null | Claim lapses 30 min after (FR-019) |
| `handoff_note` | text, null | Latest note (also in event history) |
| `classifier_verdict` | smallint, null | approve/reject/review |
| `classifier_reason` | text, null | |
| `classifier_error` | text, null | |
| `classifier_version` | int, null | Version the verdict applies to |
| `action_key` | varchar(64), unique | `secrets.token_urlsafe(32)` (FR-040) |
| `resolved_by` | FK UserProfile, null | null for classifier/expiry/email-team |
| `resolution_route` | smallint, null | `QUEUE`, `EMAIL`, `CLASSIFIER`, `EXPIRY`, `SENDER` |
| `resolved_at` | datetime, null | |
| `resolution_reason` | text, null | Reject reason shown to sender |
| `delivered_message` | FK Message, null | Set on approval |
| `sender_email_sent` | bool | At most one waiting email (edge case "Email limits") |

**Indexes**: `(realm, state, date_sent)`, `(stream, state)`, `(sender, state)` (pending-cap check), unique `action_key`.

**State transitions** (all under `select_for_update`):

```
PENDING --approve--------> APPROVED   (delivers Message; re-checks send permission, FR-029)
PENDING --reject---------> REJECTED
PENDING --withdraw(sender)-> WITHDRAWN
PENDING --14 days--------> EXPIRED    (reason "Expired")
PENDING --sender deactivated/deleted--> REJECTED/closed, never delivered
terminal states are final; later actions return "already resolved"
```

**Validation**: pending count per sender < `MAX_PENDING_HELD_MESSAGES`
(setting, default 20) at hold time (FR-015); sender != resolver (FR-020);
hand-off recipient is a reviewer of some channel, active, not self, and for
private channels can see the channel's held content.

## HeldMessageEvent (new, append-only)

| Field | Type | Notes |
|---|---|---|
| `held_message` | FK HeldMessage | |
| `event_type` | smallint enum | created, edited, claimed, released, handed_off, classified, resolved, withdrawn, expired |
| `actor` | FK UserProfile, null | null for system/classifier/"review team" |
| `route` | smallint | queue / email / classifier / expiry / sender |
| `target_user` | FK UserProfile, null | Hand-off recipient |
| `note` | text, null | Hand-off note or reject reason |
| `timestamp` | datetime | |
| `metadata` | JSON | Versions, verdict, etc. No content after retention |

Never updated or deleted except by realm deletion cascade.

## ReviewerNotificationState (new)

`user` (OneToOne UserProfile), `last_digest_sent` (datetime) — enforces the
10-minute reviewer email cap (FR-036).

## Audit (existing RealmAuditLog, new event types)

- `STREAM_REVIEW_SETTINGS_CHANGED` (old/new values, actor) (FR-049)
- `HELD_MESSAGE_RESOLVED` (item, action, actor, route)
- Group changes from Approve & trust reuse `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED`
  and group creation events.
- Org default classifier change reuses `REALM_PROPERTY_CHANGED`.

## Derived: Reviewer

A user is a reviewer if `is_user_in_group(stream.can_review_messages_group)` for
at least one channel, or they hold a current claim. Computed via a helper in
`zerver/lib/message_review.py`; organization administrators are treated as
channel administrators.
