# Data Model: Message Review

This is the proposed persistence model for the requirements in [spec.md](spec.md). Names are design names; implementation should follow the nearest Zulip model and migration conventions.

## Entities

### Channel review policy

One policy record per channel, or equivalent channel fields if neighboring settings conventions make that simpler.

- `stream`: unique reference to the channel.
- `policy`: `off`, `guests`, `new_members`, or `everyone`.
- `review_group`: required `UserGroup` while policy is active; defaults to the channel administrators.
- `skip_review_group`: nullable `UserGroup`; membership bypasses policy. System role groups are allowed, but approval-and-trust is disabled when selected.
- `classifier_mode`: `inherit`, `off`, or `channel`.
- `classifier`: nullable reference to the channel-specific configuration, required only for `channel` mode.
- `updated_by`, `updated_at`: setting actor and update time, if not covered by existing channel setting audit fields.

**Validation**: Active policy cannot be saved without an eligible review group. Changes to referenced groups must not silently leave an active channel without an eligible reviewer group. References must be in the same organization. Channel-specific classifier mode requires a valid configured classifier. `inherit` resolves to the organization's default; `off` suppresses it.

### Organization review settings

One record per organization for feature-wide defaults.

- `realm`: unique organization reference.
- `default_classifier`: nullable configured classifier.
- optional organization-level notification defaults only if required by existing user preferences; otherwise use current preferences.

When `skip_review_group` is unset, the first approve-and-trust action creates a channel-specific trusted-senders group owned by the channel administrators, adds the sender through a narrow internal membership action, and saves that group as the skip-review group.

### Classifier configuration

An organization-scoped external classifier endpoint.

- `realm`: organization reference.
- `name`: administrator-facing label.
- `endpoint_url`: HTTPS URL subject to shared outbound request validation.
- `credential`: optional write-only secret; never returned to settings reads, audit records, or logs. Use the repository's sensitive-token storage conventions and keep access limited to classifier dispatch and authorized configuration updates.
- `enabled` and timestamps: lifecycle/status fields.

Configuration testing must not create a message review event. Classifier secrets and raw response payloads do not belong in realm audit `extra_data`.

### Held message

A message that passed normal posting validation but is not yet an ordinary delivered message.

- `sender`, `stream`, `realm`: foreign keys with organization consistency validation.
- `reserved_message_id`: unique ID allocated from the normal message ID sequence at submission and used if approval materializes the ordinary `Message`; withdrawn/rejected IDs remain gaps.
- `content`, `rendered_content`, `topic`: latest validated content version.
- `original_sent_at`, `created_at`, `updated_at`: original order time and review lifecycle timestamps.
- `client` and any required sender-side compose metadata: enough to produce a compatible approval delivery.
- `attachments`: references to claimed uploads, served only through review-aware authorization.
- `content_revision`: monotonically increasing revision for edit/classifier race checks.
- `status`: `pending`, `approved`, `rejected`, `withdrawn`, or `expired`.
- `resolved_at`, `resolved_by`, `resolution_source`, `resolution_reason`: final outcome metadata.
- `classifier_verdict`, `classifier_reason`, `classifier_error`, `classified_revision`, `classifier_updated_at`: latest classification metadata.
- `claimer`, `claimed_at`, `last_claim_activity_at`: current claim; nullable when unclaimed.
- `handoff_recipient`: nullable current recipient for an item handed outside the channel review group; the review event log records each handoff.
- `delete_content_after`: retention deadline for rejected content/attachments; set to the 30-day deadline for rejected items. Remove held payload and held attachment association immediately after approval materializes the ordinary message or withdrawal returns the draft to the sender.

**Indexes and constraints**: Index pending items by `(realm, status, created_at)` and by `(stream, status, created_at)`; index sender pending items for the 20-item cap; index hand-off/claim lookups. Use transactions and appropriate row locking when checking the sender cap and resolving an item. Only `pending` items accept edits, claims, hand-offs, or decisions. Approval must use the latest revision and preserve `original_sent_at`.

### Review event

Append-only metadata history for an item's lifecycle. Store no message body or attachment bytes/URLs in events.

- `held_message`: reference to the held item while retained.
- `event_type`: created, sender edit, claim, claim lapse/release, hand-off, classifier result/error, approve, approve-and-trust, reject, withdraw, expire, or email action.
- `actor`: nullable user for system/classifier/email-team actions.
- `action_source`: web, email, classifier, or system.
- `created_at`: event time.
- `details`: minimal structured metadata such as revision, prior/new status, hand-off recipient, or reason.

The model is append-only to application code. Remove message-specific events with the held content when the 30-day retention deadline is reached; durable administrative outcomes remain in `RealmAuditLog` without message content.

### Review notification state

Track delayed sender notices and reviewer digest throttling using the existing scheduled-email/worker patterns. Persist enough per-item/per-reviewer scheduling state to ensure one sender email after 15 minutes offline and no reviewer email digest more often than every 10 minutes. Respect each reviewer's existing email/mobile notification preferences. Queue count and channel-name mobile pushes carry no held message content.

### Review action link

An expiring bearer capability for an email action page.

- `held_message`: referenced pending item.
- `token_digest`: digest of a high-entropy random token; never persist the raw token.
- `audience`: sender or reviewer team.
- `selected_action`: view, approve, approve-and-trust, reject, or withdraw as applicable; used as the email page default.
- `allowed_actions`: audience-specific set of permitted operations, so the page can offer another action while the item remains pending.
- `created_at`, `expires_at`, `revoked_at`, `last_used_at`: lifecycle metadata.

Every mutation rechecks item state inside a transaction. Resolution, withdrawal, and expiry revoke mutation authority for all associated capabilities; retained tokens may show only the final status and outcome. GET requests are read-only; a POST confirms the selected action.

### Existing records reused

- `UserGroup`/`NamedUserGroup` for review and skip-review memberships, including nested-group membership.
- `RealmAuditLog` for setting changes, trust-group membership changes, and summarized resolution outcomes/action sources.
- Existing attachment and email delivery records where appropriate, with review-specific access control and retention.

## State transitions

```text
pending --approve--> approved
pending --approve and trust--> approved
pending --reject--> rejected
pending --sender withdraw--> withdrawn
pending --14-day expiry--> expired
```

Only `pending` items are actionable. The first successful resolver wins under row locking; subsequent UI, API, and email visits return the recorded final state. Rejected content is visible only to authorized reviewers and organization administrators until `delete_content_after`; after cleanup, only non-content audit metadata remains. Organization administrators do not automatically view pending content unless they are reviewers. Approved payloads are removed once the normal message is created, and withdrawn payloads are returned to the sender before removal.

## Policy evaluation order

1. Perform existing channel-send permission and message validation.
2. Exempt channel administrators, organization administrators, and moderators; for bots, evaluate the owner.
3. Apply skip-review group membership.
4. Apply the selected policy: `guests` holds guests; `new_members` holds guests and members below `Realm.waiting_period_threshold`; `everyone` holds all otherwise-eligible senders.
5. If held, enforce the sender's pending-item limit and create a review record. Otherwise use the existing normal send path.

Direct messages and edits to already-delivered messages remain outside this model.
