# Data Model: Message Review

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Field names are proposed for the Django models in `zerver/models/`. Existing model names are from this checkout. Types are Django field types. "FK" is a foreign key.

## Channel review settings (changes to `Stream`, `zerver/models/streams.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `review_policy` | small integer with choices: off, guests, new_members, everyone | off | FR-002. Changing it never changes pending items (A-8). |
| `can_review_group` | FK to `UserGroup`, non-null | channel administrators group | FR-003. Must not be "nobody" while `review_policy` is not off. Uses `GroupPermissionSetting`. |
| `can_skip_review_group` | FK to `UserGroup`, nullable | null | FR-004. Null until the first trust action creates "<channel name> trusted senders". |
| `review_classifier_url` | text, nullable | null | FR-005. **NULL** inherits `Realm.review_default_classifier_url`; **empty string** turns the classifier off; a non-empty value is the address. |

Validation:
- `review_policy != off` requires `can_review_group` to contain at least one user (Story 9 scenario 2).
- A classifier address must pass the address validation in R-5 (no link-local or metadata addresses). The Test action uses the same validation.

## Realm settings (changes to `Realm`, `zerver/models/realms.py`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `review_default_classifier_url` | text | "" | Organization default classifier (FR-005). Empty means no default. |

The new-member threshold reuses the existing `waiting_period_threshold` (A-19); no field is added.

The feature switch is the server setting `MESSAGE_REVIEW_ENABLED` (R-8), not a database field.

## HeldMessage (new, `zerver/models/held_messages.py`)

One row per held message. Not a `Message` until approved (research R-1).

| Field | Type | Notes |
|---|---|---|
| `id` | auto | |
| `realm` | FK `Realm` | Denormalized for scoping queries. |
| `stream` | FK `Stream` | Channel. Required. |
| `sender` | FK `UserProfile` | Original sender. Bot senders are held under the owner's rules (FR-006). |
| `topic_name` | char, max = `MAX_TOPIC_NAME_LENGTH` | Latest topic. |
| `content` | text | Latest raw content. |
| `rendered_content` | text | Latest rendered content, refreshed on edit. |
| `has_attachment` | boolean | |
| `has_mentions` | boolean | Computed at hold and on edit with the delivery parser (R-7). Drives the queue flag (FR-014). |
| `sent_at` | datetime | Original send time. Becomes the delivered message's timestamp (FR-019). |
| `state` | small integer: pending, approving, approved, rejected, withdrawn, expired | See state machine. |
| `claimed_by` | FK `UserProfile`, nullable | Current claim holder (FR-015). |
| `claimed_at` | datetime, nullable | |
| `claim_expires_at` | datetime, nullable | `claimed_at + 30 minutes`; refreshed by actions on the claim (FR-015). |
| `action_key_hash` | char (SHA-256 hex), unique | One-click key, stored hashed (R-4). Cleared to null on resolution. |
| `resolved_by` | FK `UserProfile`, nullable | Reviewer, or the channel's review group marker for email, or null for classifier. |
| `resolved_via` | small integer: queue, email, classifier, system | FR-038. `system` covers expiry and deactivation. |
| `resolved_at` | datetime, nullable | |
| `rejection_reason` | text, nullable | Shown to sender (FR-016, FR-021). |
| `classifier_verdict` | small integer: none, approve, reject, review, error | Latest verdict (A-20). |
| `classifier_reason` | text, nullable | Shown on the item. |
| `classifier_error` | text, nullable | Shown on the item when the classifier fails (FR-026). |
| `delivered_message` | FK `Message`, nullable | Set on approval (research R-1). |
| `request_timestamp` | datetime | Hold time. |
| `withdrawn_at` | datetime, nullable | For the restore-to-compose option (A-3). |
| `purge_after` | datetime, nullable | Set on reject (30 days, FR-021) and withdraw (immediate, so this is set to now). |

Indexes:
- Reviewer queue: partial index on `(stream_id, sent_at)` where `state` is pending.
- Sender's pending count: partial index on `sender_id` where `state` is pending (FR-013).
- Expiry and maintenance: index on `request_timestamp` where `state` is pending.
- Unique index on `action_key_hash`.

Constraints:
- `state = approved` requires `delivered_message` not null.
- `state = pending` or `approving` requires `resolved_at` null.

## HeldMessageHistoryEntry (new, same module)

Append-only history (FR-037).

| Field | Type | Notes |
|---|---|---|
| `held_message` | FK `HeldMessage` | |
| `event` | small integer: created, edited, claimed, released, claim_lapsed, handed_off, classified, classifier_error, resolved, withdrawn, restored | |
| `actor` | FK `UserProfile`, nullable | Null for system events such as claim lapse. |
| `via` | small integer: queue, email, classifier, system | |
| `note` | text, nullable | Hand-off note (FR-017), rejection reason, or classifier reason. |
| `handed_to` | FK `UserProfile`, nullable | Set on hand-off. |
| `created_at` | datetime | |

Written in the same transaction as the state change it records.

## Audit entries (changes to `AuditLogEventType`, `zerver/models/realm_audit_logs.py`)

New event types, each using the existing `RealmAuditLog` `extra_data` old/new pattern:
- Channel review settings changed (FR-038; old and new values of each field).
- Review resolution recorded (held message id, action, actor, channel, `resolved_via`). FR-038 requires this audit entry in addition to the history entry.

Trusted-sender additions reuse the existing group membership audit entries (FR-038).

## Digest throttle (new, on `UserProfile` or a small table)

| Field | Type | Notes |
|---|---|---|
| `review_digest_last_sent_at` | datetime, nullable | Enforces "at most one digest every 10 minutes" (FR-029). Set when a digest is queued, not when delivered. |

## Relationships

- `Stream` 1 to many `HeldMessage`.
- `UserProfile` (sender) 1 to many `HeldMessage`.
- `HeldMessage` 1 to many `HeldMessageHistoryEntry`.
- `HeldMessage` optional to one `Message` (`delivered_message`).
- `Stream.can_review_group` and `can_skip_review_group` each reference a `UserGroup`.

## State machine

```text
                  hold (policy applies)
   (none) ───────────────────────────────▶ pending
                                            │  ▲
                 claim / lapse / release ───┘  │
                                            │
   pending ── resolve by reviewer, email or classifier ──▶ approving ──▶ approved
      │                                       │              (delivered_message set)
      │                                       └──▶ rejected (kept 30 days, then purged)
      ├── sender withdraws ───────────────────▶ withdrawn (purge immediately; restore offered)
      ├── 14 days with no resolution ─────────▶ expired   (rejected with reason "Expired")
      ├── sender deactivated ─────────────────▶ rejected  (reason "Sender account deactivated")
      └── channel deleted, archived or private ▶ rejected (reason "Channel no longer available")
```

Rules:
- `approving` is an intermediate state set by the winning conditional update. It moves to `approved` only after delivery succeeds. A maintenance worker retries rows left in `approving` too long, so a crash cannot lose or double-deliver (research R-3).
- Only `pending` items can be claimed, edited, withdrawn or resolved (Story 2 scenario 3).
- Every transition writes one `HeldMessageHistoryEntry` in the same transaction.
- `action_key_hash` is cleared when the item leaves `pending` or `approving`, which stops one-click actions (FR-035).

## Validation rules from requirements

- Sender edit allowed only in `pending` (Story 2, FR-009).
- Hand-off target must review at least one channel (FR-017, A-7). Hand-off is refused otherwise (Story 4 scenario 2).
- Bulk action: at most 50 items, all in one channel (FR-018, A-5).
- Pending cap per sender: 20 by default, from a server setting (FR-013).
- Claim lapses at `claim_expires_at` (FR-015).
- Approve refused, item kept, when the sender can no longer post (FR-023, A-17).
- Trust refused when the skip-review group is role-based (FR-004).
