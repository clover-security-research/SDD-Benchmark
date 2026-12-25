# Data Model: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entity names follow the spec's Key Entities. Django model names and fields are proposals for the implementation tasks; the decisions behind them are in research.md.

## Stream (existing, modified)

New fields on `zerver/models/streams.py` `Stream`:

| Field | Type | Default | Rule |
|---|---|---|---|
| `review_policy` | small integer enum: `off`, `guests`, `new_members`, `everyone` | `off` | FR-002. Exactly one value. |
| `review_group` | `GroupPermissionSetting`, non-null FK to `UserGroup` | channel administrators | FR-003. Not "nobody" while `review_policy` is not `off`. |
| `skip_review_group` | nullable FK to `UserGroup` | null | FR-004. Created on first trust when null. Any organization group, including role-based (FR-005 forbids offering trust when role-based). |
| `classifier_address` | nullable URL text | null (inherit org default) | FR-006. `null` inherits; an explicit empty value turns the classifier off for the channel. |

Constraints: `review_group` must not be "nobody" when `review_policy != off` (validated in the action layer and tested).

## Realm (existing, modified)

| Field | Type | Rule |
|---|---|---|
| `review_default_classifier_address` | nullable URL text | FR-047. Set by organization administrators. |

The new-member threshold is the existing `Realm.waiting_period_threshold`, reused unchanged (FR-047).

## HeldMessage (new)

The central entity. Held content lives here and nowhere else until approval (research R1).

| Field | Type | Rule |
|---|---|---|
| `id` | auto | Item identifier used in events, audit, and URLs. |
| `realm` | FK `Realm`, indexed | |
| `stream` | FK `Stream`, indexed with `state` | Follows renames (the name is read at render time). |
| `sender` | FK `UserProfile` | The author. Bots are allowed (FR-008). |
| `topic_name` | text, max `MAX_TOPIC_NAME_LENGTH` | Latest topic (FR-013). |
| `content` | text | Latest raw Markdown. Reviewers see the latest version (FR-013). |
| `rendered_content` | text | Rendered on each edit using the existing renderer. |
| `attachment_ids` | list of integers, or a through table | Latest attachments (FR-013). Refused at approval if no longer available (FR-027). |
| `original_date_sent` | datetime | The send time, used on approval (FR-026). |
| `sending_client` | FK `Client` | Used for the approval send. |
| `state` | enum: `pending`, `approved`, `rejected`, `withdrawn`, `expired` | Only `pending` accepts actions. Transitions below. |
| `claimed_by` | nullable FK `UserProfile` | Current claim (FR-020). |
| `claimed_at` | nullable datetime | Lapses after 30 minutes (FR-021). |
| `classifier_verdict` | nullable enum: `approve`, `reject`, `review` | Latest verdict (FR-033). |
| `classifier_reason` | nullable text | Shown to reviewers (FR-034). |
| `classifier_error` | nullable text | Shown on the item when the classifier fails (FR-035). |
| `resolved_by` | nullable FK `UserProfile` | The actor. For email actions, the channel's review group is recorded (FR-046). |
| `resolved_via` | nullable enum: `queue`, `email`, `classifier`, `expiry`, `archive`, `delete`, `withdraw` | Route (FR-046, FR-050). |
| `resolved_at` | nullable datetime | |
| `resolution_reason` | nullable text | Rejection reason shown to the sender (FR-029). |
| `delivered_message` | nullable FK `Message` | Set on approval (spec entity: "which delivered message it became"). |
| `handed_to` | nullable FK `UserProfile` | Hand-off recipient (FR-023), kept for queue membership. |
| `token_hash` | fixed-length text, unique | SHA-256 of the one-click token (research R7). The raw token is never stored. |
| `created_at` | datetime | |

Indexes: `(realm, stream, state)` for queue and badge counts; `(sender, state)` for the 20-item cap (FR-017); `(state, created_at)` for expiry (FR-031); unique index on `token_hash`.

### State transitions

```text
pending --approve--> approved          (delivered_message set, resolved_via set)
pending --reject---> rejected          (resolution_reason, content kept 30 days, FR-030)
pending --withdraw-> withdrawn         (sender only; never visible to others, FR-014)
pending --expire---> expired           (14 days, reason "Expired", FR-031)
pending --archive--> rejected          (reason "Channel archived")
pending --delete---> removed           (channel deleted; item removed, nothing delivered)
```

Terminal states never change again. Concurrent actions use a row lock; the first transition wins and the second receives the existing result (FR-032).

Claims are a separate axis: `claimed_by` can be set or cleared on a `pending` item only. Lapse clears it (FR-021).

Terminal rejected content is purged after 30 days (FR-030). The purge job removes `content` and `rendered_content` and keeps the audit history.

## HeldMessageHistoryEntry (new, append-only)

| Field | Type | Rule |
|---|---|---|
| `id` | auto | |
| `held_message` | FK `HeldMessage`, indexed | |
| `event_type` | enum: `created`, `edited`, `claimed`, `released`, `lapsed`, `handed_off`, `classified`, `classifier_failed`, `resolved`, `withdrawn`, `expired`, `purged` | FR-025. |
| `actor` | nullable FK `UserProfile` | Null for system events such as lapse and expiry. |
| `route` | enum: `queue`, `email`, `classifier`, `system` | FR-046. |
| `details` | JSON | Hand-off: `from`, `to`, `note`. Classifier: verdict, reason. Resolved: action, reason. |
| `created_at` | datetime | Order of entries is by `id`. |

Append-only is enforced in the action layer and tested. Rows are removed only with their held item after the 30-day purge of rejected content, which is the one allowed deletion, documented in the purge job.

## HeldMessageReviewNotificationState (new)

Per user, for FR-039 and FR-037 throttling.

| Field | Type | Rule |
|---|---|---|
| `user_profile` | unique FK `UserProfile` | |
| `last_digest_sent_at` | nullable datetime | At most one digest per 10 minutes (FR-039). |
| `last_push_sent_at` | nullable datetime | Push throttle. |

Notification preferences themselves reuse the existing per-user notification settings (FR-038, FR-039).

## Derived: Reviewer

Not stored. A user is a reviewer of a channel if they are a member of `stream.review_group`, using the existing recursive group membership helpers (`zerver/lib/user_groups.py`, `is_user_in_group`). A user who is a reviewer of at least one channel can be a hand-off target (FR-023). The queue lists items from every channel the user reviews, plus items handed to them.

## Validation rules (from the spec)

- Actions require `state == pending` (FR-045).
- A reviewer cannot resolve their own held item (FR-009).
- Bulk actions: at most 50 items, all in one channel (FR-024).
- Sender cap: at most 20 `pending` items per sender (FR-017), enforced at hold time.
- Approval refused if the sender can no longer post, or an attachment is no longer available (FR-027). The item stays `pending` and the reason is returned to the reviewer.
- Hand-off target must be a reviewer of at least one channel at hand-off time (FR-023). An existing hand-off stays valid if they lose review rights, but no new one is accepted (spec edge case).
- Approve & trust is refused when `skip_review_group` is a role-based system group (FR-005).

## Migration plan

Schema-only, in one migration (`zerver/migrations/0819_message_review.py`), following `docs/subsystems/schema-migrations.md`:

1. Add `Stream.review_policy` with a default (`off`) that backfills existing rows, so existing channels are unchanged (FR-048).
2. Add `Stream.review_group` as a nullable column first, backfill it to the existing channel administrators group in a separate data step, then make it non-null. The backfill is in a separate migration if the existing migration tooling requires it.
3. Add `Stream.skip_review_group` and `Stream.classifier_address` as nullable columns.
4. Add `Realm.review_default_classifier_address`, nullable.
5. Create `HeldMessage`, `HeldMessageHistoryEntry`, and `HeldMessageReviewNotificationState`, with the indexes above, in the same migration.

No existing table is rewritten. The migration is reversible for the new tables and columns. Large-table work is not needed, because held items are new rows only.

## Retention

- Pending items: until resolved, withdrawn, or expired (14 days).
- Rejected content: 30 days, then `content` and `rendered_content` are purged (FR-030). History entries are kept with `purged` recorded.
- Approved items: the delivered `Message` is the copy of record and follows normal retention. On approval the held row's `content`, `rendered_content` and attachment links are cleared, so content is not stored twice. Its metadata and history stay. (Decision made here; the spec does not address it. Revisit if product wants the held copy kept.)
