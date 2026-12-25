# Data Model: Message Review

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Model names follow Zulip conventions (`zerver/models/`). Field types are Django field types. Nothing here is a migration; migrations are planned in tasks.md (research D22).

## Entities

### HeldMessage (`zerver/models/messages.py`)

A channel message stopped by a review policy. Not a `Message` until approved (D1).

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | Held message identifier used in audit and events |
| `realm` | FK `Realm`, indexed | Scoping for every query |
| `sender` | FK `UserProfile` | Bots are held under the owner's rules (FR-006) |
| `stream` | FK `Stream` | Channel at hold time. Changes after hold are not reflected (edge case). `on_delete=CASCADE` is not used; see Deletion below |
| `topic_name` | CharField(`MAX_TOPIC_NAME_LENGTH`) | Latest topic. Approval uses the topic as it is at approval time |
| `content` | TextField | Latest raw Markdown |
| `rendered_content` | TextField | Latest rendered HTML, recomputed on each edit |
| `has_mention` | BooleanField | "Mentions people" marker for reviewers (FR-033, US9-4) |
| `attachments` | M2M `Attachment` through `HeldMessageAttachment` | Latest attachment set. Approval refused if an attachment was deleted (edge case) |
| `sending_client` | FK `Client` | Needed to build the send request |
| `sent_time` | DateTimeField | Original send time. Becomes `Message.date_sent` on approval (FR-021) |
| `last_edited_time` | DateTimeField, null | Set on each sender edit |
| `version` | PositiveIntegerField | Increments on each edit. Classifier verdicts carry it (D14) |
| `state` | PositiveSmallIntegerField(choices) | `PENDING`, `APPROVED`, `REJECTED`, `WITHDRAWN`, `EXPIRED` |
| `claimed_by` | FK `UserProfile`, null | Current claimer. Null means unclaimed |
| `claimed_at` | DateTimeField, null | Used for 30-minute lapse (FR-016) |
| `handed_off_by` | FK `UserProfile`, null | Last hand-off source, for display (FR-018) |
| `classifier_verdict` | CharField, null | `approve`, `reject`, `review`, or `error` |
| `classifier_reason` | TextField, null | Shown to reviewers and, on reject, to the sender (US7-2) |
| `classifier_error` | TextField, null | Connection or format error text (FR-027) |
| `key_hash` | CharField(64), unique | SHA-256 hex of the one-click key (D9). Raw key exists only in emails |
| `resolved_by` | FK `UserProfile`, null | Actor on resolution. For email actions this is the channel review group (FR-038), so the field also needs `resolved_by_group` below |
| `resolved_by_group` | FK `UserGroup`, null | Set when the actor is the review group via email |
| `resolved_via` | PositiveSmallIntegerField(choices), null | `QUEUE`, `EMAIL`, `CLASSIFIER`, `EXPIRY`, `WITHDRAW` |
| `resolved_time` | DateTimeField, null | |
| `rejection_reason` | TextField, null | Optional for human reject (FR-017) |
| `delivered_message` | FK `Message`, null | Set on approval (FR-021, mirrors `ScheduledMessage.delivered_message`) |
| `offline_notice_sent` | BooleanField, default False | Sender email sent once (FR-013) |
| `date_created` | DateTimeField, default now | Hold time |

**Indexes**:
- `(realm, state, stream)` partial on `state = PENDING`: review queue and counts.
- `(sender, state)` partial on `state = PENDING`: sender limit of 20 (FR-014).
- `(state, date_created)` partial on `state = PENDING`: 14-day expiry job (FR-024).
- Unique on `key_hash`.

**Deletion**: A held message is not deleted when its channel is deleted; the channel-deletion path rejects held items with "Channel no longer available" (edge case). The foreign key uses `on_delete=RESTRICT` to block silent loss. Rows for rejected content are purged after 30 days (FR-023), and the purge keeps `HeldMessageEvent` rows with the content fields cleared.

**Withdrawal**: On withdraw, `content`, `rendered_content` and attachments are cleared, `state = WITHDRAWN`, and the row is kept only for history. The sender receives the content for "Restore to compose box" through the withdraw response (research spec clarification: withdrawn content is not otherwise kept).

### HeldMessageAttachment (`zerver/models/messages.py`)

Join table between `HeldMessage` and `Attachment`. It is separate from `Message`'s attachments so that `do_claim_attachments` runs only on approval.

### HeldMessageEvent (`zerver/models/messages.py`)

History entry (FR-020). Append-only.

| Field | Type | Notes |
|---|---|---|
| `held_message` | FK `HeldMessage`, indexed | |
| `event_type` | PositiveSmallIntegerField(choices) | `CREATED`, `EDITED`, `CLAIMED`, `RELEASED`, `HANDED_OFF`, `CLASSIFIED`, `RESOLVED`, `WITHDRAWN`, `EXPIRED`, `PURGED` |
| `actor` | FK `UserProfile`, null | Null for system jobs |
| `actor_group` | FK `UserGroup`, null | Set for email actions (FR-038) |
| `via` | PositiveSmallIntegerField(choices), null | `QUEUE`, `EMAIL`, `CLASSIFIER`, `SYSTEM` |
| `handed_off_to` | FK `UserProfile`, null | For `HANDED_OFF` (FR-018) |
| `note` | TextField, null | Hand-off note or reject reason |
| `version` | PositiveIntegerField, null | Version for `EDITED` and `CLASSIFIED` |
| `event_time` | DateTimeField, default now | |

**Rules**: Events store actor and note but never content, except `EDITED` may store the previous content hash, not text. This keeps history readable without a second copy of content.

### Stream review fields (`zerver/models/streams.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `review_policy` | PositiveSmallIntegerField(choices) | `OFF` | `OFF`, `GUESTS`, `NEW_MEMBERS`, `EVERYONE` (FR-002) |
| `can_review_messages_group` | FK `UserGroup`, RESTRICT | Channel administrators | `GroupPermissionSetting`. Must not be nobody while policy is not `OFF` (FR-003) |
| `can_skip_message_review_group` | FK `UserGroup`, RESTRICT, null | null | Optional. Null means the trusted-senders group is created on first trust (D7) |
| `message_classifier_url` | TextField, null | null | null inherits realm default; `""` means off for this channel; value overrides (FR-005) |

**Validation (in `zerver/actions/streams.py`)**:
- `can_review_messages_group` nobody while `review_policy != OFF` → refused with explanation (US1-4).
- Non-organization-administrator channel admin cannot set review group to nobody (US1-4).
- `message_classifier_url` must be an `http` or `https` URL with a host, or empty, or null.

### Realm review fields (`zerver/models/realms.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `message_review_enabled` | BooleanField | False | Feature flag (FR-044, D17) |
| `default_message_classifier_url` | TextField, null | null | Org default classifier URL (FR-042) |

### Audit event types (`zerver/models/realm_audit_logs.py`)

New `AuditLogEventType` values, following the existing `CHANNEL_GROUP_BASED_SETTING_CHANGED` pattern:
- `CHANNEL_MESSAGE_REVIEW_POLICY_CHANGED`
- `CHANNEL_MESSAGE_CLASSIFIER_URL_CHANGED`
- `REALM_MESSAGE_REVIEW_ENABLED_CHANGED`
- `REALM_DEFAULT_MESSAGE_CLASSIFIER_URL_CHANGED`
- `HELD_MESSAGE_RESOLVED` (FR-040): `extra_data` holds held message ID, action, actor, `resolved_via`

Group-setting changes reuse `CHANNEL_GROUP_BASED_SETTING_CHANGED`. Adding a skip-review member reuses the existing group membership entries (FR-040).

## Relationships

```text
Realm 1 ── * HeldMessage ── * HeldMessageEvent
                 │
                 ├── * HeldMessageAttachment ── * Attachment
                 ├── 0..1 Message (delivered_message, after approval)
                 ├── 0..1 UserProfile (claimed_by, resolved_by, handed_off_by)
Stream 1 ── * HeldMessage
Stream ── UserGroup (can_review_messages_group, can_skip_message_review_group)
```

## State machine

```text
                 hold
   (send) ─────────────────► PENDING ──────────────────────────────┐
                               │  ▲                                 │
            edit (sender)      │  │ release / lapse                 │
            (version++)        │  │                                 │
                               │  claim ──► CLAIMED (claimed_by set) │
                               │                                    │
         approve ──────────────┼──► APPROVED  (Message created;      │
         approve & trust ──────┘    delivered_message set)          │
         reject ───────────────┼──► REJECTED  (content purged 30 d)  │
         classifier approve/reject ─┤                                │
         withdraw (sender) ────┼──► WITHDRAWN (content cleared)      │
         14 days unresolved ───┴──► EXPIRED   (rejected with reason) │
                                                                     │
   Any transition out of PENDING is final. Later actions show the existing decision (FR-036).
```

**Rules**:
- Only `PENDING` items are editable by the sender, claimable, or handed off (US2-4, US6-4).
- Hand-off requires the claimer (US6-4). The recipient must review at least one channel in the realm (FR-018, Clarification).
- Claim lapse returns the item to `PENDING` without a state change, and writes `RELEASED` with `via=SYSTEM`.
- Bulk resolve is refused for items from more than one channel (FR-019, US3-8). Limit 50 items.
- Action keys stop working on any non-`PENDING` state (FR-037).

## Validation rules from requirements

| Rule | Source | Where enforced |
|---|---|---|
| Sender pending limit default 20, operator-configurable | FR-014 | `zerver/actions/message_review.py` on hold, before any write |
| Claim lapse 30 minutes | FR-016 | Lazy check plus maintenance job |
| Expiry 14 days | FR-024 | Maintenance job |
| Rejected content retained 30 days | FR-023 | Maintenance job |
| Bulk limit 50, one channel | FR-019 | `zerver/views/message_review.py` request validation, then action |
| Classifier timeout 10 s, one retry after 30 s for connection and 5xx | FR-027 | `OutgoingSession` config and queue worker |
| Classifier request contents, no attachment bodies | FR-028 | `zerver/lib/message_review.py` request builder, tested |
| Digest at most one per 10 minutes | FR-031 | Maintenance job; throttle stored per reviewer user (new `UserProfile` field or a small per-user table, decided in tasks.md) |
| Push contains only counts and channel names | FR-031 | Push builder, tested |
| Preview 2,000 characters on Test | FR-029 | Classifier test action |
