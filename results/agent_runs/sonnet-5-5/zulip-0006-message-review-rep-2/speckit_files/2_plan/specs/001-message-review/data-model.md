# Data Model: Message Review

## Stream (modified)
| Field | Type | Notes |
|---|---|---|
| `review_policy` | int enum | 0 off (default), 1 guests, 2 new_members, 3 everyone |
| `can_review_messages_group` | FK UserGroup | default: channel administrators; "nobody" rejected when policy ≠ off |
| `can_skip_review_group` | FK UserGroup (nullable-equivalent via nobody group) | any group incl. system groups |
| `review_classifier_mode` | int enum | 0 inherit (default), 1 custom, 2 off |
| `review_classifier_url` | URL text, blank | used when mode = custom |
| `trusted_senders_group` flag | derived | skip group is "channel-specific" iff group name/`channel` linkage marks it as created for this channel (stored as `Stream.review_trusted_senders_group` FK, nullable) |

Validation: policy ≠ off ⇒ review group not nobody; `review_trusted_senders_group` set only by the auto-create path; Approve & trust allowed iff `can_skip_review_group` is nobody/unset (will be created) or equals `review_trusted_senders_group`.

## Realm (modified)
- `default_review_classifier_url` (text, blank).

## UserBaseSettings (modified; also RealmUserDefault)
- `enable_review_notifications_email` (bool, default True), `enable_review_notifications_push` (bool, follows push defaults), plus `last_review_digest_sent` on `UserProfile`-adjacent state (non-setting).

## HeldMessage (new)
| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | external identifier returned to sender |
| `realm`, `stream`, `topic_name` | FK/text | topic editable while pending |
| `sender` | FK UserProfile | |
| `sending_client` | FK Client | |
| `content`, `rendered_content`, `rendered_content_version` | text | latest version; sensitive |
| `date_sent` | datetime | original send time, used at delivery |
| `state` | enum | pending, approved, rejected, withdrawn, expired |
| `version` | int | incremented per sender edit (stale classifier results) |
| `claimed_by`, `claimed_at`, `claim_via_handoff` | FK/datetime/bool | claim lapses 30 min after `claimed_at` |
| `classifier_verdict`, `classifier_reason`, `classifier_error`, `classifier_version` | text/int | latest result |
| `resolved_by`, `resolved_at`, `resolution_route`, `resolution_reason` | FK/datetime/enum(queue,email,classifier,system)/text | |
| `delivered_message` | FK Message, null | set on approval |
| `content_purge_after` | datetime, null | resolved_at + 30 d for rejected/withdrawn/expired |
| `attachments` | M2M Attachment | |
Indexes: `(realm, state, date_sent)`, `(stream, state, date_sent)`, `(sender, state)`, `(claimed_by, state)`. Constraint: `delivered_message` set ⇔ state = approved.

State transitions: pending → approved | rejected | withdrawn | expired; terminal states are immutable. Claim substate: unclaimed ⇄ claimed (claim, release, lapse, hand-off).

## HeldMessageEvent (new, append-only)
`held_message` FK, `type` (created, edited, claimed, released, handed_off, classified, approved, rejected, withdrawn, expired, trusted), `actor` FK null, `route` (queue/email/classifier/system), `recipient` FK null (hand-off), `note` text, `data` JSON (no content except as already in the item), `time`.

## HeldMessageEmailLink (new)
`held_message` FK, `recipient` FK UserProfile, `purpose` (sender/reviewer), `token_hash` (unique, SHA-256), `expires_at`, `created_at`. Valid only while item pending and recipient eligible; verified at confirmation.

## Audit (RealmAuditLog)
New `AuditLogEventType` values: stream review settings changed (extra_data old/new), realm default classifier changed, held message resolved (action/actor/route). Trust adds the existing `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED`.

## Analytics
`CountStat`: held messages per day per realm. Median resolution time, approve/reject ratio, classifier/email shares are computed from `HeldMessage.resolved_at/resolution_route`.
