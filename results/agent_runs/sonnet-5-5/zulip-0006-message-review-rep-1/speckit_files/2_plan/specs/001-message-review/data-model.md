# Data Model: Message Review

## Stream (new columns)

| Field | Type | Notes |
|-------|------|-------|
| `review_policy` | small int | 0 off (default), 1 guests, 2 new members, 3 everyone |
| `can_review_messages_group` | FK UserGroup (RESTRICT) | `GroupPermissionSetting`, default channel administrators; refused as nobody while policy ≠ off |
| `can_skip_review_group` | FK UserGroup (RESTRICT) | default nobody; any group allowed (FR-004) |
| `review_classifier_mode` | small int | 0 inherit (default), 1 custom URL, 2 off |
| `review_classifier_url` | text, null | used when mode is custom |
| `review_trusted_group` | FK UserGroup, null | marks the feature-created, channel-dedicated trusted-senders group; Approve & trust only offered when `can_skip_review_group == review_trusted_group` |

## Realm (new column)

`default_review_classifier_url` (text, null).

## HeldMessage

| Field | Notes |
|-------|-------|
| `id` | returned to sender as `held_message_id` |
| `realm`, `sender`, `recipient`, `stream` | stream/channel messages only |
| `subject`, `content`, `rendered_content`, `sending_client` | latest version |
| `attachments` | M2M `Attachment` (new `held_messages` relation; update `zerver/lib/attachments.py` ownership logic) |
| `date_sent` | original send time, used on delivery |
| `state` | pending, approved, rejected, withdrawn, expired |
| `version` | incremented on each sender edit |
| `claimed_by`, `claimed_at`, `claim_handed_off` | claim lapses 30 min after `claimed_at`; hand-off keeps claim through reviewer-status loss |
| `classifier_verdict`, `classifier_reason`, `classifier_error`, `classified_version` | latest classifier result |
| `resolved_by` (null for classifier/expiry), `resolution_path` (queue, email, classifier, expiry, sender), `resolved_at`, `rejection_reason` | |
| `delivered_message` | FK Message, null until approved |
| `purge_after` | set on non-approved resolution (+30 days) |

Indexes: partial index on `(realm, state, date_sent)` for pending items (queue, oldest first); `(sender, state)` for the per-user cap; `(stream, state)`.

**State transitions**: `pending → approved | rejected | withdrawn | expired`; terminal states are final. Resolution is the only writer of terminal states and runs under a row lock with a state check.

**Validation**: per-sender pending count ≤ `MAX_PENDING_HELD_MESSAGES`; sender edits only while pending and by the sender; approve requires matching `version`; hand-off recipient is a reviewer with channel content access; claimer-only resolution unless unclaimed.

## HeldMessageEvent (append-only)

`held_message`, `type` (created, edited, claimed, released, handed_off, classified, approved, trusted, rejected, withdrawn, expired), `actor` (null for system/classifier), `path`, `data` JSON (hand-off recipient and note, classifier verdict, version, issued-to for email), `created_at`. No updates or deletes except the 30-day content purge, which keeps rows.

## HeldMessageEmailLink

`token_hash` (unique), `held_message`, `recipient`, `role` (reviewer | sender), `expires_at`, `revoked_at`, `created_at`.

## Reviewer notification state

`ReviewDigestState(user, last_sent_at)` for the 10-minute digest limit.

## RealmAuditLog

New event types for review settings changes (old/new values), organization default classifier changes, and trusted-group membership added by a reviewer.
