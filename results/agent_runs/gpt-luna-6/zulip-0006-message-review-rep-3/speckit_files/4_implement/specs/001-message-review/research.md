# Research: Message Review

## Repository Context

- Zulip uses Django models in `zerver/models/`, write actions in `zerver/actions/`, typed views in `zerver/views/`, and TypeScript/JavaScript application code in `web/src/`.
- `check_message` in `zerver/actions/message_send.py` validates message input, recipient access, posting permissions, and Markdown before `do_send_messages` performs delivery. `do_send_messages` creates ordinary `Message` and `UserMessage` rows, emits message events, and triggers notification and integration work. See `docs/subsystems/sending-messages.md`.
- Normal history and search are not safely isolated merely by omitting `UserMessage` rows. Some web-public history/search paths query `Message` directly (`zerver/lib/narrow.py`), and ordinary fetch, search, and unread behavior is spread across multiple paths.
- Zulip already has durable worker and email patterns (`zerver/lib/queue.py`, `zerver/worker/`, `zerver/lib/send_email.py`), outgoing HTTP helpers (`zerver/lib/outgoing_http.py`), group membership models, and append-only organization audit records (`zerver/models/realm_audit_logs.py`).
- The constitution file is an uncustomized template. Repository-level design constraints are documented in `AGENTS.md`, `docs/subsystems/sending-messages.md`, `docs/subsystems/schema-migrations.md`, `docs/subsystems/events-system.md`, `docs/subsystems/notifications.md`, and `docs/subsystems/email.md`.

## Decisions

### 1. Store pending messages outside the ordinary Message table

**Decision**: Introduce a dedicated held-message model containing the pending content and associated review state. Create an ordinary `Message` only when the item is approved.

**Rationale**: Ordinary `Message` rows are indexed and consumed by history, search, exports, and public archive paths. Some web-public queries do not rely on recipient `UserMessage` rows. Keeping pending content in separate tables makes it structurally absent from those paths and allows the review API to be the only pending-content access surface.

**Alternatives considered**:

- Add a pending flag to `Message` and filter every history, search, export, and message API. Rejected because missing one of the many read paths could disclose content.
- Insert a normal `Message` without recipient rows and rely on `UserMessage` checks. Rejected because web-public history/search paths can read `Message` directly.

### 2. Branch after ordinary send authorization; promote through standard delivery

**Decision**: Run existing message validation and send-permission checks before evaluating the channel review policy. For a held message, persist the rendered/normalized payload and upload references without invoking ordinary recipient fanout. On approval, atomically transition the review item and deliver its latest version through the established send action, preserving the original sender and original `date_sent`.

**Rationale**: This preserves existing channel send restrictions while preventing normal message events, unread state, search indexing, notifications, webhooks, and bot triggers from firing before approval. Zulip's standard delivery path should own those behaviors after approval.

**Alternatives considered**:

- Add special held-state behavior to every existing ordinary message consumer. Rejected as a broader and less auditable privacy change.
- Deliver to the channel at send time and retract on rejection. Rejected because recipients could already have read, searched, or received the content.

### 3. Use review-specific queue APIs, events, and sender feed items

**Decision**: Implement dedicated queue and sender-waiting APIs and scoped review events. Review events go only to current authorized channel reviewers, handed-off reviewers for the relevant item, and the sender for their own item. The client presents a sender's pending item at its original timestamp in their feed through a review-specific representation; it does not send an ordinary `message` event before approval.

**Rationale**: Zulip event recipient lists are a security boundary (`docs/subsystems/events-system.md`). A distinct review event avoids confusing ordinary clients and makes it possible to update claim state, queue counts, and history without exposing content to channel subscribers.

**Alternatives considered**:

- Reuse ordinary message events with a “held” marker. Rejected because ordinary event recipients and client message handling are built around channel visibility.
- Make a review-only inbox with no sender feed placement. Rejected because the spec requires the held item to appear in the sender's message feed.

### 4. Serialize state transitions using row locks and explicit versions

**Decision**: Every claim, handoff, edit, withdrawal, resolution, expiry, and email action locks the held-item row in a transaction and checks its current state. Edits increment a version; classifier results include the submitted version and are discarded if stale. Enforce the first terminal resolution as authoritative.

**Rationale**: Browser and email actions can race with one another, claims can lapse while a reviewer acts, and classifier responses can arrive after a sender edit. Row locking and version checks make these outcomes deterministic.

**Alternatives considered**:

- Use only application-level checks without locking. Rejected because concurrent requests could resolve or promote the same item twice.
- Let stale classifier results resolve current content. Rejected because the verdict would not apply to the latest version.

### 5. Keep the classifier asynchronous and use existing outgoing HTTP infrastructure

**Decision**: Configure an organization default classifier and optional per-channel override/disable. Submit each held version to the configured HTTPS JSON endpoint from a worker using `OutgoingSession`; cap response time at 10 seconds, retry a connection/server failure once after 30 seconds, validate a bounded verdict schema, and record failures for reviewers. Never block the user's send request on external HTTP. Use version identifiers to reject stale results. Validate endpoint URLs against unsafe schemes and local/private network destinations to limit server-side request forgery.

**Rationale**: Network calls must not add remote latency to posting. Zulip has an outgoing HTTP wrapper and worker patterns for integrations. Strict URL and response validation are needed because organization settings cause the server to make outbound requests.

**Alternatives considered**:

- Call the classifier synchronously during send. Rejected because a slow/unavailable service would block posting and queue latency.
- Add a new worker service or HTTP library. Rejected because existing queue and HTTP infrastructure supports this integration.
- Treat classifier failures as rejection. Rejected because the spec requires human review on service failure.

### 6. Make email actions bearer capabilities with live state checks

**Decision**: Generate high-entropy per-recipient action tokens, persist only token digests with item, allowed actions, recipient scope, and expiry, and validate the held item's current state on each visit/action. Consume or invalidate action capability after state changes; subsequent visits show the actual outcome without repeating it. Use this only for the actions offered in the relevant email.

**Rationale**: A signed URL alone cannot enforce one-use or current item state. The spec explicitly treats email links as bearer links, so access must be limited to the specific item and actions and stop working when it is no longer pending.

**Alternatives considered**:

- Rely on login and normal reviewer authorization. Rejected because the spec requires a usable link without sign-in.
- Use a time-limited signed URL without a database record. Rejected because it cannot reliably enforce single resolution and report the winning outcome.

### 7. Reuse existing group, notification, audit, and email systems

**Decision**: Reference existing organization user groups for reviewer and skip-review groups; create a channel-specific trusted-senders group when needed. Use review-specific sanitized mention notices before approval, normal notifications after approval, scheduled/durable worker patterns for waiting emails/digests and expiry, item-level review events for detailed history, and `RealmAuditLog` for policy/trust configuration changes.

**Rationale**: These systems already represent group permissions, notification preferences, durable email work, and organization audit history. Item-level activity can be higher-volume than organization configuration changes and should remain queryable with the held item.

**Alternatives considered**:

- Send ordinary mention notifications with the held body. Rejected because it discloses pending content to users who cannot review it.
- Put every edit/claim into the organization-wide audit table. Rejected because it duplicates item history at high volume and complicates item retention.

### 8. Retain rejected content for 30 days; delete withdrawn payload promptly

**Decision**: Preserve rejected and expired item payloads and review history for the specified 30-day audit period, then delete payload and attachment references with a periodic cleanup worker. Scrub withdrawn message payload promptly while retaining a non-content audit tombstone.

**Rationale**: The specification defines rejected-content retention but does not require retention of voluntarily withdrawn content. Removing withdrawn content promptly minimizes unnecessary retention while retaining the fact of the action for history.

**Alternatives considered**:

- Retain all terminal item content indefinitely. Rejected because it conflicts with the explicit audit retention period and data minimization.
- Retain withdrawn content for the full rejected-message period. Rejected because the specification says withdrawn content is never delivered and defines no such retention need.

## Resolved Design Questions

- **Public interface**: Use Zulip's typed JSON endpoint patterns and document the new endpoint/event shapes in the implementation's OpenAPI and event schema documentation.
- **Attachment handling**: Keep upload objects in existing storage and associate their IDs with the held item under review-specific access checks. Do not create public message attachment links while pending. Classifier requests include attachment metadata, not file bytes or public download URLs.
- **Mention handling**: Parse mention and alert-word metadata at send time. Before approval, any resulting notice contains no held body or topic; standard message notifications run after approval only.
- **Queue ordering**: Use original send timestamp plus a stable item ID for oldest-first reviewer queues. The sender's pending representation uses the original send timestamp in their message feed.
- **Batch actions**: Accept at most 50 distinct item IDs, authorize and resolve each independently, and return a per-item success or current-state/access failure so one ineligible item does not hide other outcomes.
- **Policy defaults**: No policy row means review is off. Default reviewers are the channel's administrators; an enabled policy cannot save an empty reviewer group.
- **Classifier security**: Require HTTPS for non-development endpoints and reject loopback/link-local/private network targets and redirects to disallowed destinations. Do not put classifier credentials in review queue events, logs, or exported policy data.

