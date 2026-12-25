# Public client contract (proposed)

Use Zulip's normal authentication, parameter parsing, JSON success/error envelopes and Unix timestamps. Examples below omit the /api/v1 prefix. Use distinct held_id and message id namespaces.

| Interface | Input and result |
| --- | --- |
| POST /messages | Ordinary success keeps id. A held success contains status=held and held_id instead. Apply policy to all clients regardless of feature-level awareness. Older clients that assume id need an upgrade for accurate send feedback. A pending-limit error includes the configured limit. |
| PATCH /streams/{stream_id} | Accept review_policy, review_group, skip_review_group, classifier_mode and destination. Validate the resulting configuration atomically, including active policy with Nobody. Return effective settings in standard stream data. Channel administrators and realm administrators may change settings. Realm default classifier uses the realm settings endpoint and administrator permission. |
| PATCH /settings | Reviewer push and digest email preferences. Expose controls when the user reviews at least one channel. |
| GET /message-review | scope=mine or queue, opaque cursor, bounded limit. Mine lists own pending items. Queue lists pending items for current review groups plus active incoming hand-offs, deduplicated and ordered by original time then held_id. Return next cursor. |
| GET /message-review/{held_id} and /history | Return current authorized projection. Reviewer fields include sender, channel, topic, send time, rendered body, attachment links, status, revision, classifier status/reason/error, claimer, hand-off note and available actions. Sender fields include own editable source, status and decision/reason. Use a separate administrator audit projection for retained rejected content. |
| PATCH /message-review/{held_id} | Sender supplies expected revision and updated source/topic/attachment references. Return revised projection. |
| POST /message-review/{held_id}/{action} | Actions are withdraw, claim, release, handoff, approve, approve-and-trust and reject. Handoff takes recipient ID and optional note, reject an optional reason. Decisions carry the displayed revision. Return terminal receipt with time and published ID where accessible, or new owner/state. |
| POST /message-review/bulk | Approve or reject a list of 1–50 distinct (held_id, revision) pairs. Validate shape, size and duplicates before writes, use one transaction per item, return ordered success/skipped results and safe reason codes. |
| POST /message-review/test-classifier | Authorized settings editor supplies proposed destination and scope. Return the synthetic probe result described in [integrations](integrations.md). |

Deny inaccessible identifiers uniformly without disclosing pending content or existence. Distinguish stale revision, invalid transition, changed ownership and failed trust to entitled users. On conflict return or refetch current allowed actions. Recheck permissions and availability for each operation.

## Registration and changes

Add a message_review event type and registration fields for own pending projections and reviewer counts by channel. Counts include assigned items visible only to that reviewer. Paginate full queue content separately. Emit item upsert/remove and count replacement only to affected user queues after commit. Removals on lost entitlement carry an ID alone. Process membership revocations in registration replay and invalidate/refetch before displaying private detail. Use state version for idempotence and avoid stale upserts resurrecting removals. Test replay from initial snapshot against fresh registration after each transition.

## Interaction

Merge sender placeholders into the visible feed at original time. Use local_id and queue_id to replace the local echo, clear echo bookkeeping and reconcile event-before-response or response-before-event. Preserve ordinary fetch/search, inbox, unread, digest and Recent conversations semantics. Show Waiting for review or In review, normal edit controls, Withdraw and explicit Restore to compose box. Remove the placeholder on publication regardless of event order.

Review queue navigation has a live badge, oldest-first items, selection across channels, claim/release, hand-off, History and decision controls. Expose the current claim to other channel reviewers. Only a claimer or realm administrator may release. Show trust only for a mutable or as-yet-unselected skip group. In Permissions explain organization-wide membership effects, show effective classifier, and allow a synthetic test before saving. Mobile consumes the same scoped projections and actions. Document endpoints, event variants and feature-level changes together.
