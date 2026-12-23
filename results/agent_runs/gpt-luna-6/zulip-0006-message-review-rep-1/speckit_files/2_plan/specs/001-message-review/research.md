# Research: Message Review

## Decisions

### Keep pending content outside the normal message tables

**Decision**: Validate normal channel-send permissions with Zulip's existing message validation path, then persist a qualifying submission as a `HeldMessage` and related review data. Do not create an ordinary `Message` or `UserMessage`, emit a normal `message` event, or enqueue normal mention notifications before approval. On approval, materialize the latest held version as an ordinary message using the canonical message action path and its original send timestamp.

**Rationale**: `do_send_messages` creates `Message` and per-recipient `UserMessage` rows, then drives ordinary event fanout, unread state, search, and notifications. The message query system also makes public and history-visible messages available outside their original recipients. Retrofitting every read and notification path with a held-state filter creates a broad privacy risk. A separate table makes normal retrieval unable to return pending content by construction.

**Alternatives considered**: Insert an ordinary message with a special status and teach message retrieval, search, unread, event, export, and notifications to filter it. Rejected because there are many independent consumers and a missed filter could disclose content. Store the pending content as an ordinary message addressed to just the sender and reviewers. Rejected because public-channel history and subscription changes can grant later access outside those recipients.

### Give sender a private timeline representation

**Decision**: Return a distinct `review_request_id` for held sends and fetch/render pending items through an explicitly authorized review API. In the sender's channel view, merge these items into the chronological timeline as a distinct waiting/in-review row; do not assign them ordinary message IDs or feed them into message-list unread/search state.

**Rationale**: FR-007 requires the sender to see the held item in context, while FR-008 forbids ordinary channel retrieval. A separate timeline row satisfies both without weakening the standard message model's access rules.

**Alternatives considered**: Show held content only in the queue or a separate inbox. Rejected because it does not satisfy the in-channel sender experience. Treat held items as synthetic normal messages. Rejected because normal message list code relies on persistent message IDs and ordinary message side effects.

### Use narrow access checks for review records and attachments

**Decision**: Centralize authorization for each held item: sender, effective reviewer-group members, or current hand-off recipient. Organization administrators may release claims and inspect rejected content/audit as the spec allows, but do not automatically gain access to pending content unless they are reviewers. Serve held attachments only through a review-aware authorization path. Emit content-bearing events only to those authorized users; use minimal IDs/status/count data for broader queue updates.

**Rationale**: `validate_attachment_request` ordinarily grants access based on file ownership, ordinary message recipients, and channel history. A held item has no ordinary message association, so its attachments need review-specific access checks. Event-recipient selection is itself a security boundary.

**Alternatives considered**: Reuse ordinary attachment URLs and rely on the held message body not being shared. Rejected because URLs and underlying access rules can bypass message visibility. Send complete item content to all channel subscribers and hide it in the client. Rejected because client rendering is not an authorization boundary.

### Reuse group and audit primitives

**Decision**: Store review, skip-review, and hand-off identities as references to existing `UserGroup` objects and use recursive membership helpers. Use existing `RealmAuditLog` records for setting changes, trusted-sender membership changes, and resolution summaries; add a review-specific append-only event model for item lifecycle details.

**Rationale**: Zulip supports nested user groups and already audits channel group-based settings. Ordinary user-facing group-management actions enforce permissions that approve-and-trust must not require, so that action should use a narrow internal membership action while retaining membership events and audit effects. Message lifecycle history has different retention and volume needs from administrative audit logs.

**Alternatives considered**: Copy group members into review-specific membership tables. Rejected because membership changes and nested groups would drift. Store every edit/claim/classifier lifecycle event solely in `RealmAuditLog`. Rejected because it is not a message lifecycle event store and its retention/foreign-key behavior is not designed for this queue.

### Run classifier calls and lifecycle timers asynchronously

**Decision**: Queue classifier calls after the held item commits, and queue subsequent retries, notifications, expiry, claim lapse, and content cleanup through Zulip workers/scheduled work. Include the held content revision in classifier jobs and accept a result only if it still matches the current revision. Use the shared outbound HTTP protections and a strict response schema.

**Rationale**: The send request should not wait on an external service, and the existing queue system is used for expensive or delayed work. Version checks prevent a classifier result for a previous edit from resolving the current message. Zulip has reusable outbound HTTP timeout and retry patterns but no existing organization classifier integration.

**Classifier contract assumption**: An administrator configures an HTTPS JSON endpoint. It receives message Markdown, topic, and attachment metadata only (no delivery URLs or file bytes), and returns `approve`, `reject`, or `review` with an optional reason. Store any optional endpoint credential as a write-only, access-restricted database secret, following existing Zulip API-token storage conventions; never return or log it. The repository has no reusable field-encryption model, so do not introduce a new encryption subsystem for this feature. Connection/server errors get one retry after 30 seconds; all final errors and timeouts leave the message for human review. Configuration testing uses the same validator and reports status, elapsed time, and a readable result/error. The organization explicitly opts into sending message content to this configured classifier.

**Alternatives considered**: Call the classifier synchronously in the send or edit request. Rejected because a 10-second timeout and retry would delay user actions. Allow arbitrary response fields or executable rules. Rejected because it would be hard to validate, audit, and safely evolve.

### Use purpose-built email action capabilities

**Decision**: Generate opaque, message-scoped email action tokens with expiry/revocation state; store only a token digest. The token grants the sender or reviewer team only its allowed operations for one item, and the email-selected action is the page's default. A GET opens the page without changing state, and a POST confirms any allowed action while the item is pending. Protect resolution with a transaction/row lock so the first valid decision wins. Later visits show final status but cannot mutate it.

**Rationale**: Existing confirmation keys provide strong random keys and expiry, but their default lifecycle is not a close fit for repeated views, alternate actions, message-scoped authorization, and atomic first-resolution-wins. Email link scanners also make state-changing GET requests unsafe. The landing page can show the item/action without sign-in and require one explicit confirmation click.

**Alternatives considered**: Reuse confirmation rows unchanged. Rejected because their one-time-use behavior conflicts with reusable read-only views and alternate actions. Mutate on GET. Rejected because automated mail scanners can follow links.

### Reuse the existing new-member threshold

**Decision**: Evaluate the new-member policy using `Realm.waiting_period_threshold` and the same account-age/full-member semantics used by existing Zulip permission checks. Do not add a second organization age threshold.

**Rationale**: The repository already exposes `waiting_period_threshold` for when a user is considered a full member for restrictions on new members. Reusing it avoids competing definitions and makes policy changes consistent with other permissions.

**Alternatives considered**: Add a feature-specific age threshold. Rejected because the spec names the organization's existing threshold and a second setting could disagree with the existing permission model.

### Preserve current message validation and make unsupported clients explicit

**Decision**: Apply existing send-permission checks before review policy selection. Preserve the required `id`, `message_url`, and `message_link` fields in the existing send response by reserving an ID from the ordinary message sequence for a held item and using that ID if approved; also return a distinct `review_request_id` and `review_status`. Gate held sends on a `message_review` client capability so clients that cannot display review state receive a clear unsupported-client response on review-enabled channels rather than a silent successful send. Update the web app in this repository and document the REST/event contracts. Use the existing push system for reviewer mobile notifications; native mobile app UI/push handling is a separate-repository integration dependency. The responsive browser UI is the in-repository mobile review target.

**Rationale**: Zulip's standard POST `/messages` response and event schemas are consumed by clients outside the web app. A held record is not available through ordinary message retrieval, so a legacy client must not receive an apparently successful send that it cannot find or edit. Zulip API changes use OpenAPI, feature-level changelog entries, and event compatibility conventions.

**Alternatives considered**: Change the existing send response by omitting its required `id` or returning `null`. Rejected because this would break the current API response contract. Reuse a separate review ID as the message ID. Rejected because message IDs come from a shared sequence and the ordinary message must keep a stable ID after approval. Silently accept for all old clients. Rejected because the sender would not be able to inspect or withdraw the pending content.

### Keep rejected content only for the specified audit interval

**Decision**: Keep rejected message content and attachment access review-restricted for 30 days; delete the content and associated attachment data after that period. Expire unresolved items after 14 days, record the `Expired` outcome, and revoke email capabilities. Preserve the administrative resolution summary in the realm audit log without copying message content into audit fields.

**Rationale**: This meets FR-019/020 and avoids retaining message bodies in append-only audit records beyond the stated retention interval.

**Alternatives considered**: Store content in lifecycle event snapshots or audit metadata. Rejected because it would defeat the 30-day deletion requirement.

## Repository findings

- `docs/subsystems/sending-messages.md`: the normal send pipeline is validation/rendering followed by a complex, optimized transaction that creates message receipts and fanout data.
- `docs/subsystems/events-system.md`: actions use `send_event_on_commit`; the action must calculate recipients correctly, because event payloads can disclose private content. New event types require schema and API documentation.
- `docs/subsystems/notifications.md`: normal message notifications are produced from message events and recipient state; held-message mentions must bypass this path until approval.
- `docs/subsystems/queuing.md` and `docs/subsystems/email.md`: RabbitMQ workers and scheduled email are standard for asynchronous and delayed work.
- `zerver/models/groups.py`, `zerver/lib/user_groups.py`, and `zerver/actions/user_groups.py`: group records, recursive membership, and membership event/audit patterns.
- `zerver/actions/streams.py::do_change_stream_group_based_setting`: channel group setting update and realm audit pattern.
- `zerver/models/realm_audit_logs.py`: organization-level audit event types and records.
- `confirmation/models.py`: 120-bit random keys and expiry, but default action lifecycle is not suitable unchanged for this feature.
- `zerver/lib/outgoing_http.py` and `zerver/lib/outgoing_webhook.py`: shared outbound HTTP controls, timeouts, and remote-failure patterns.
- `zerver/lib/attachments.py::validate_attachment_request`: ordinary file access depends on ownership, message receipts, and channel access; held attachments need separate checks.
- `web/src/navigation_views.ts`, `web/src/left_sidebar_navigation_area.ts`, and `web/src/stream_settings_ui.ts`: navigation and channel settings integration points.
- `docs/documentation/helpcenter.md`: user-facing feature needs a Starlight help article following current MDX patterns.

## Resolved planning assumptions

- The review queue is responsive in this repository; native mobile app UI/push handling is a separate integration dependency. The server uses existing push delivery for reviewer counts and channel names.
- New-member eligibility uses `Realm.waiting_period_threshold` and existing full-member semantics.
- Classifier input is text and attachment metadata, not attachment contents.
- Email action links open a selected action without sign-in, then require a POST confirmation to prevent mail scanners from performing mutations.
- A message is eligible for review only after the ordinary send-permission check succeeds; later approval is a visibility transition, not a second submission by the sender. A held record and its payload are removed after approval has created the ordinary message; withdrawal returns the latest draft to the sender and then removes its held payload. Only rejection retains content for the specified 30-day period.
- The constitution file is an unfilled template, so there are no ratified project principles to interpret.
