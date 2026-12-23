# Data Model: Message Review

This design keeps pending message content out of the ordinary `Message` table. The model and field names below are proposed implementation names; use existing Zulip field conventions when implementing them.

## `StreamMessageReviewPolicy`

One optional policy row per channel (`Stream`). The absence of a row means review is off, including for existing and newly created channels.

| Field | Meaning / validation |
| --- | --- |
| `stream` | One-to-one channel reference; unique. |
| `policy` | `off`, `guests`, `guests_and_new_members`, or `everyone_except_skip_group`. |
| `review_group` | Existing organization `UserGroup`; defaults to the channel's existing `can_administer_channel_group` and must resolve to at least one eligible reviewer when enabled. |
| `skip_review_group` | Nullable existing `UserGroup`; membership bypasses the policy. A channel-specific trusted-senders group may be created when the first trust action needs one. |
| `classifier_mode` | `inherit`, `channel_override`, or `disabled`. |
| `classifier` | Nullable reference to a classifier configuration; required only for `channel_override`. |
| `created_by`, `modified_by`, timestamps | Configuration audit context. Changes also create organization audit events. |

Policy evaluation is performed only after normal message authorization. Administrators and moderators bypass holding; bot sends use their owner's eligibility. Direct messages are never evaluated.

## `MessageReviewClassifier`

An optional organization-level classifier endpoint and credentials. Channel settings inherit this configuration unless overridden or disabled.

| Field | Meaning / validation |
| --- | --- |
| `realm` | Organization that owns the endpoint. |
| `name` | Admin-visible label. |
| `endpoint_url` | HTTPS URL validated against disallowed schemes, local/private destinations, and unsafe redirect targets. |
| `authorization_token` | Optional outbound credential, never serialized to clients, audit metadata, or logs. |
| `is_default` | At most one default classifier per organization. |
| timestamps and actor | Configuration history. |

The classifier receives content, topic, a monotonically increasing item version, and attachment metadata. It does not receive file bytes or publicly accessible attachment URLs.

## `HeldMessage`

One record for a channel message that has not yet been delivered as a normal Zulip message.

| Field | Meaning / validation |
| --- | --- |
| `realm`, `stream`, `sender` | Organization, channel, and original sender. Must refer to the same organization/channel context. |
| `original_date_sent` | Time the sender first submitted the item; used for display and oldest-first queue order. |
| `content`, `rendered_content`, `topic` | Latest validated/rendered message version. |
| `attachments` | Existing uploaded files linked through `HeldMessageAttachment`, guarded by held-item access checks and kept in their original order. |
| `version` | Incremented on every sender edit; classifier results are tied to a version. |
| `status` | `pending`, `approved`, `rejected`, `withdrawn`, or `expired`. Claiming is represented by claim fields while status remains pending. |
| `claimant` | Nullable reviewer who currently owns the claim. A handed-off item is claimed by the recipient. |
| `claimed_at`, `claim_expires_at` | Set on claim/handoff; claim expires after 30 minutes without action. |
| `decision_actor`, `decision_at`, `decision_reason` | Resolution details; reason is exposed to the sender only for rejection when supplied. |
| `delivered_message` | Nullable ordinary `Message` created on approval; unique when present, supporting idempotent promotion. |
| `classifier_version`, `classifier_verdict`, `classifier_reason`, `classifier_error` | Latest result/error. Result version must equal current item version before automatic resolution. |
| `waiting_email_sent_at`, `last_reviewer_digest_at` | Idempotency/throttling timestamps for notification work. |
| `expires_at`, `resolved_at`, `purge_after` | Initial 14-day expiry; terminal payload purge after the applicable retention interval. |

Indexes should support `(realm, status, original_date_sent, id)` for queue scans, sender's pending count/list, channel pending items, assigned reviewer items, and worker scans for claim lapse, expiry, notifications, and purge. An atomic transaction must enforce the maximum of 20 pending items per sender when a send is held.

## `HeldMessageAttachment`

Join record between a held item and an existing uploaded file. It preserves attachment ordering and metadata while allowing review-only authorization. Approval transfers/claims the upload through existing attachment logic so that ordinary message attachment behavior starts with delivery. Withdrawal and retention cleanup remove or release references consistently with upload cleanup rules.

## `MessageReviewEvent`

Append-only per-item timeline for edits, claims/releases, handoffs, classifier attempts/results/errors, trust actions, approval/rejection, withdrawal, expiry, and email actions.

| Field | Meaning / validation |
| --- | --- |
| `held_message` | Parent item, indexed with event time. |
| `event_type`, `timestamp` | Event kind and ordering timestamp. |
| `actor` | Nullable user for system/classifier events; email action is attributed to the channel's review team as required by the spec and tagged as an email action. |
| `extra_data` | Bounded structured metadata such as handoff note, rejection reason, classifier verdict, or item version. Never store bearer tokens or credentials. |
| `content_snapshot` | Optional version snapshot needed for reviewer-visible edit history; removed with payload at retention cleanup. |

Each state change and event append occurs in the same transaction. Organization-level setting and trust changes additionally write `RealmAuditLog` records.

## `MessageReviewEmailAction`

Persisted capability for an email link that views or acts on one held item.

| Field | Meaning / validation |
| --- | --- |
| `held_message` | Item the action is scoped to. |
| `token_digest` | Unique digest of a high-entropy random token; raw token is only included in the email URL. |
| `intended_recipient` | Reviewer or sender the email was addressed to; the URL is a bearer capability as specified, so forwarding it also forwards its narrowly scoped permissions. |
| `allowed_actions` | Fixed set appropriate to that email (for example view/withdraw for sender, or approve/reject/open for reviewer). |
| `created_at`, `expires_at`, `used_at` | Expiry and consumption details. |

Every use rechecks item status and current capability scope. The database row lock and held-item state determine the first winning resolution; later visits only report the stored result.

## State transitions

```text
pending (unclaimed) ── claim ──> pending (claimed)
pending (claimed) ── handoff ──> pending (claimed by recipient)
pending (claimed) ── 30-minute lapse/release ──> pending (unclaimed)
pending (any claim state) ── edit ──> pending (new version; classifier rerun)
pending (eligible action) ── approve ──> approved + ordinary Message delivery
pending (eligible action) ── reject/14-day expiry ──> rejected/expired
pending (sender action) ── withdraw ──> withdrawn
rejected/expired after 30 days ── purge payload and attachment references
withdrawn ── promptly purge payload, retain non-content history
```

All terminal transitions are idempotent and performed under a row lock. No terminal state transitions back to pending.

