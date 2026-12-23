# Data Model: Message Review

## ChannelReviewSettings

One-to-one optional settings record for a `Stream`. If no row exists, review is off, the reviewer group is the channel's current administrator group, the skip-review group is unset, and classifier use inherits the organization default.

| Field | Type / rule | Purpose |
|---|---|---|
| `stream` | One-to-one FK, cascade with channel | Scope policy and reviewer groups to one channel. |
| `review_policy` | Choice: off, guests, new members, everyone; default off | Select sender population whose messages are held. “Everyone” is reduced by the skip-review group. |
| `reviewer_group` | Nullable FK to `UserGroup`, restricted deletion | Overrides the dynamic channel-administrator group. Must resolve to at least one eligible reviewer while review is enabled. |
| `skip_review_group` | Nullable FK to `UserGroup`, restricted deletion | Members bypass review. System-role groups are allowed, but cannot be populated through approve-and-trust. |
| `classifier_mode` | Choice: inherit, disabled, selected; default inherit | Resolve the organization classifier, turn classification off, or use the channel override. |
| `classifier` | Nullable FK to `MessageReviewClassifier`, restricted deletion | Channel-specific classifier when mode is selected. |
| `updated_at` | Timestamp | Settings change tracking. |

**Validation**: Review enabled requires a non-empty reviewer group after dynamic group resolution. Groups and classifiers must belong to the same organization. Existing and newly created channels without a settings row behave as review off.

## MessageReviewClassifier

Organization-owned endpoint configuration for the classifier. Organization settings identify the default classifier; channel settings can override or disable it.

| Field | Type / rule | Purpose |
|---|---|---|
| `realm` | FK, cascade | Organization boundary. |
| `name` | Bounded text, unique within realm | Administrator-facing identifier. |
| `endpoint_url` | HTTPS URL; reject private/loopback/link-local destinations and redirects | Classifier endpoint. |
| `credential` | Protected secret field; never serialized to clients or audit log | Bearer credential for outbound requests. |
| `created_by` | Nullable FK to user | Attribution. |
| `updated_at` | Timestamp | Configuration change tracking. |

Classifier test requests return connectivity, elapsed time, and a bounded response sample without creating or resolving a review item. Responses accept only `approve`, `reject`, or `review`, an optional bounded reason, and a result version. The implementation should use the existing standard for secret storage available in Zulip at implementation time.

## HeldMessage

Separate pending-review entity. It becomes a normal `Message` only on approval. Pending content is accessible through sender/reviewer-authorized review endpoints and is absent from ordinary message feeds and indexes.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | Primary key | Review item identifier, distinct from normal message IDs. |
| `realm` | FK, cascade | Organization boundary and queue scope. |
| `stream` | FK, cascade | Channel where the message was submitted. |
| `sender` | FK, protect or set null per user-deletion policy | Original sender and ownership checks. |
| `content` | Text | Latest raw message content. |
| `topic` | Bounded text | Latest topic. |
| `attachment_path_ids` | JSON/list of validated upload references | Attachments remain unavailable to other users until approval. |
| `date_sent` | Timestamp | Original send time, preserved on approval. |
| `state` | Choice: pending, claimed, approved, rejected, withdrawn | Current lifecycle state. Expiry is a rejection with reason `Expired`. |
| `claimant` | Nullable FK to `UserProfile` | Current reviewer responsible for the item; may be a handoff recipient not in the channel's reviewer group. |
| `claim_expires_at` | Nullable timestamp, indexed | 30-minute inactivity claim deadline. |
| `content_version` | Positive integer | Incremented on each sender edit; classifier results must match this version. |
| `classifier` | Nullable FK to classifier | Classifier used for this version. |
| `classifier_version` | Nullable positive integer | Version classified. |
| `classifier_verdict` | Nullable choice: approve, reject, review, error | Last classifier outcome for current version. |
| `classifier_reason` | Nullable bounded text | Human-readable result or failure, visible to reviewers. |
| `state_changed_at` | Timestamp | Queue ordering and lifecycle timestamp. |
| `expires_at` | Timestamp, indexed | 14-day expiry deadline. |
| `resolved_message` | Nullable one-to-one FK to `Message` | Approved normal message; null for rejected, withdrawn, or expired items. |
| `resolution_reason` | Nullable bounded text | Rejection reason or `Expired`, visible to sender. |
| `reminder_sent_at` | Nullable timestamp | Ensures one sender reminder per item. |
| `rejected_content_delete_at` | Nullable timestamp, indexed | 30-day rejected-content deletion deadline. |

**Indexes**: `(realm, state, date_sent, id)` for queue listing; `(sender, state)` for pending limits and sender view; `(claimant, state)` for handed items; `(state, expires_at)` and `(state, claim_expires_at)` for lifecycle workers; `(state, rejected_content_delete_at)` for retention. Add indexes only after confirming query plans and existing index conventions.

**Validation and transitions**:

- A held item is created only after normal channel and posting permission checks succeed.
- Only the sender may edit or withdraw their own pending item; an edit increments `content_version`, refreshes `expires_at` only if product semantics are later changed (default: original send time remains the expiry anchor), and queues classification for the new version.
- A reviewer in the channel's review group may claim an unclaimed item or resolve it directly; direct resolution commits the implicit claim and resolution together. Only the claimant may resolve or hand off a claimed item; organization administrators may release a claim. A handoff target must be an active organization reviewer.
- Every claimant action refreshes the 30-minute inactivity deadline. Handoff assigns the new claimant a fresh deadline.
- Every terminal transition is atomic, from a nonterminal state to exactly one terminal outcome. Approval creates one normal message and links it; rejection records its reason and retention deadline; withdrawal prevents delivery; expiry records the `Expired` reason.
- Classifier auto-resolution uses the same locked transition as human actions and succeeds only if the item is pending or claimed and its content version still matches the request. The claim is cleared when the classifier resolves an item.
- Pending count is capped by the organization-configured maximum, default 20. Bulk resolution accepts at most 50 IDs and returns a per-item result.

## MessageReviewHistory

Append-only item action history used by reviewers, with a matching `RealmAuditLog` event for organization administrators. Rows are associated with the held item and are removed with rejected content after the 30-day retention window where the privacy policy requires deletion.

| Field | Type / rule | Purpose |
|---|---|---|
| `held_message` | FK, cascade | Item whose history is recorded. |
| `actor` | Nullable FK to user | Human actor, if any. |
| `event_type` | Choice: submitted, edited, claimed, claim_released, handed_off, classifier_result, approved, rejected, withdrawn, expired | Event. |
| `source` | Choice: queue, email, classifier, sender, system | Action source. |
| `from_user` / `to_user` | Nullable user FKs | Handoff participants. |
| `note` | Nullable bounded text | Handoff or rejection note; no copy of message content. |
| `created_at` | Timestamp | Event time. |

## MessageReviewActionLink

Purpose-scoped bearer link for sender or reviewer email actions.

| Field | Type / rule | Purpose |
|---|---|---|
| `held_message` | FK, cascade | Item that may be viewed or acted on. |
| `token_digest` | Unique digest of random high-entropy token | Token lookup without storing the usable credential. |
| `allowed_actions` | Small set of enumerated actions | Restrict token capability. |
| `created_at` / `expires_at` | Timestamps, indexed | Link lifetime. |
| `revoked_at` | Nullable timestamp | Revocation on resolution, withdrawal, or expiry. |

Token actions use the same authorization and state-transition code as authenticated actions, are atomic and idempotent, and do not mutate on GET.

## Realm and audit-log integration

- Add a nullable organization default classifier reference and a pending-item limit setting to `Realm`, defaulting to 20.
- Add new `AuditLogEventType` values for review settings changes, claims/releases, handoffs, classifier decisions, human/email resolutions, and automated expiry/removal. Store actor or review-team identity, result, and action source in `extra_data`; never store held message content or classifier credentials there.
- Migrations must leave all existing channels with effective review off and must not create any pending items.
