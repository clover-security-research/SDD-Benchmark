# Research: Message Review

## Existing message delivery and isolation

**Decision**: Keep pending content in a dedicated review model and do not create normal `Message` or `UserMessage` rows until approval. Enter review only after the existing send validation path accepts the message. On approval, create the ordinary message through Zulip's delivery action with the original send timestamp and the current approved content.

**Rationale**: `docs/subsystems/sending-messages.md` documents `check_message` and `do_send_messages` in `zerver/actions/message_send.py`. `do_send_messages` persists `Message`, creates recipient `UserMessage` rows, and emits the event used by feeds, notifications, outgoing integrations, and background work. Fetch/search and unread behavior also relies on these rows and message indexes. Filtering a normal message after creation would require broad changes across all readers and consumers, with a high risk of disclosure.

**Alternatives considered**: Add a pending flag to `Message` and exclude it from each normal access path; rejected because a missed reader, notification, export, or integration path could reveal held content. Suppress only the normal message event; rejected because persisted message and recipient rows would still be visible to fetch/search/unread and other jobs.

## Review configuration and user groups

**Decision**: Represent channel review configuration as a one-to-one settings record for `Stream`; absent settings mean review off and classifier inheritance. Store reviewer and skip-review groups as existing `UserGroup` references. When no reviewer group override is stored, resolve the channel's current administrators group dynamically. Represent classifier selection as inherit organization default, disabled, or a channel-specific classifier reference. Add organization-level classifier configuration through the existing realm settings patterns.

**Rationale**: `zerver/models/streams.py` already stores channel settings and group-based permissions, and `zerver/actions/streams.py` provides mutation and audit patterns. Treating absent settings as disabled avoids rewriting all existing channel rows and guarantees the required default. Existing user-group utilities preserve nested and system-role group semantics.

**Alternatives considered**: Duplicate channel administration group membership into a new named group; rejected because it could become stale when channel administration permissions change. Put all feature settings directly on `Stream`; a separate record keeps the feature optional and groups its settings without adding unrelated columns to every channel row.

## Approval and pending message content

**Decision**: Store the validated source content, topic, original send time, sender, channel, and upload references on the pending record. Apply sender edits by updating this record and incrementing a content version. On resolution, lock the pending item, verify it remains actionable, revalidate current channel availability and the latest content, and invoke normal delivery once with the original timestamp. Do not claim upload attachments as a normal message attachment until approval; maintain authorized references while pending and transfer them during resolution.

**Rationale**: Zulip's message path provides the required rendering, attachment claiming, UserMessage creation, and fanout behavior. Versioned content allows classifier results from an older edit to be discarded. Revalidation prevents approval from bypassing channel access or current message validation rules.

**Alternatives considered**: Store a serialized in-memory send request; rejected because queued and delayed resolution must survive process restarts and deployments. Deliver using the reviewer's identity; rejected because the approved message must preserve its original sender.

**Assumption**: If the sender can no longer post to the channel when a reviewer approves the item, do not deliver it; return an actionable resolution error and leave it pending for another decision or policy change. The send-time checks are still mandatory and happen before an item can be held.

Policy evaluation exempts administrators and moderators, applies a bot owner's review policy to bot messages, and applies the configured skip-review group after the population rule. These checks run after normal send access and posting-permission checks.

## Claims, handoffs, and concurrency

**Decision**: Keep the current claimant and claim-expiry timestamp on the pending item; append state changes to review history and the realm audit log. Use row locks and conditional state/version updates for claims, handoffs, approvals, rejections, classifier outcomes, withdrawal, and expiry. Refresh the 30-minute claim deadline after claimant activity, allow an authorized reviewer to resolve an unclaimed item atomically, and scan due claims in a background worker. Classifier clear verdicts may resolve either pending or claimed items if the item remains at the classified content version; the human or classifier action that acquires the lock first wins.

**Rationale**: The feature requires claimant-only resolution, administrator release, handoff, and exactly-once resolution across concurrent human and automated actions. Zulip actions live in `zerver/actions/`; queue processing and background-work patterns are documented in `docs/subsystems/queuing.md` and implemented in `zerver/worker/`.

**Alternatives considered**: Keep claim state only in client memory; rejected because all reviewers and entry points must observe one authoritative claim. Resolve by read-then-write without a transaction/lock; rejected because it can double-deliver under races.

## Classifier integration

**Decision**: Queue classifier assessment after a pending item is committed. Send the latest content version to the configured organization endpoint, cap the request at 10 seconds, validate verdict and response fields, and persist the result only if the item is still pending at the same content version. Use a safe outbound request helper, HTTPS endpoint validation, disabled redirects, and explicit response-size limits. On error or timeout, persist an error state and leave the item available to reviewers. Reassess each sender edit.

**Rationale**: A synchronous classifier would put external latency on the send path and make failures interfere with human review. Zulip already uses asynchronous workers and guarded outbound request patterns. Version checks prevent an old response from resolving newer content; response validation prevents malformed external data from entering queue rendering or audit state.

**Alternatives considered**: Trust classifier callbacks as authoritative without a version check; rejected because an earlier edit's response could resolve later text. Treat timeout as reject; rejected because FR-021 requires a human-review fallback.

**Assumptions**: Classifier requests use JSON and an organization-configured HTTPS endpoint with an administrator-managed bearer credential. Send the text and topic needed to classify; do not send attachments, user secrets, or unrelated profile data. Endpoint validation must reject loopback, link-local, and private network destinations and must be enforced for resolved addresses as well as literal IPs to limit SSRF and DNS-rebinding risks. These are outbound security boundaries to implement and test with the feature.

## Email action links

**Decision**: Use purpose-specific, high-entropy bearer tokens persisted in a dedicated action-link record, store a digest rather than a usable token, and bind each token to one item and allowed actions. Revoke links when the item is withdrawn, resolved, or expired. A signed-in session is not required. Resolve by the same atomic state transition used by authenticated API actions; later use reports the completed outcome. Email links open a confirmation page and perform mutations through a POST so automated link scanners do not approve or reject messages merely by fetching URLs.

**Rationale**: Zulip has opaque email tokens and uses Django `TimestampSigner` for expiring upload access. Review links need revocation and action-scoped permissions in addition to expiry. A shared lifecycle action keeps email and web behavior consistent and idempotent.

**Alternatives considered**: Put item IDs and actions in an unsigned URL; rejected because links are bearer credentials. Mutate on GET; rejected because mail security scanners and previews can fetch links automatically.

**Assumption**: Link possession authorizes the specific listed action, as explicitly allowed by the feature assumptions. Links are invalid after terminal state; a reasonable fixed lifetime is also required and should be configurable or aligned with the 14-day item expiry.

## Notifications, reminders, and retention

**Decision**: Emit dedicated review events only to the sender and authorized reviewer audiences. Keep held-content mention/alert notifications content-free until approval. Send reviewer digests on a per-organization or per-user schedule with at least a 10-minute interval; send one sender reminder after 15 minutes offline. Use durable timestamps and workers for the 14-day item expiry, 30-minute claim lapse, reminder, digest, and 30-day rejected-content deletion. Retain action/audit metadata without copying message text into audit logs.

**Rationale**: Normal message events drive recipient notifications and therefore cannot carry held content. Dedicated minimal events preserve status updates without crossing the privacy boundary. Durable records allow retry after worker restart and idempotent reminder scheduling.

**Alternatives considered**: Reuse ordinary message notification fanout; rejected because it can expose content or create normal unread state. Rely on a one-time in-process timer; rejected because it is lost on process restart.

## Auditing and contracts

**Decision**: Add typed `RealmAuditLog` event types for settings changes and review lifecycle actions, recording actor or review team, action source, result, and setting snapshots without held text. Store item-level review history for queue displays and 30-day retention. Expose authenticated JSON endpoints for settings, sender status/edit/withdraw, queue, claim/handoff/resolve, classifier test, and queue operations; add anonymous token-scoped endpoints for email actions. Document the proposed JSON/event contract in `contracts/message-review-api.md`.

**Rationale**: Existing audit writes are performed in action functions and use `AuditLogEventType` plus `extra_data`. The normal API/event system supports web and mobile clients. Audit history should remain useful without duplicating sensitive content.

**Alternatives considered**: Audit only final decisions; rejected because FR-028 includes claims, handoffs, settings, classifier actions, and action source.
