# Message review client contract

These are proposed wire names. Paths below are relative to `/api/v1`. Use Zulip authentication, typed form parameters (JSON-encoded for structured values), integer identifiers, UNIX timestamps and the standard `result`/`msg` response envelope. Every request derives the organization from the authenticated principal.

## Sending and settings

`POST /messages` retains the current delivered response. A successful hold returns, for example, `{"result":"success","msg":"","held":true,"held_id":31}`. These response variants are disjoint. A held ID belongs to its own namespace. All send paths enforce review regardless of client capabilities. An old client that assumes every success contains a message ID needs an update before rollout to reviewed channels. Ordinary sends in channels with review off retain their existing behavior. At capacity return a structured client error with instructions to withdraw an item or wait for a decision.

Extend channel updates at `PATCH /streams/{stream_id}` with review policy (`off`, `guests`, `new_members`, `everyone`), reviewer permission group using the standard group-setting representation, optional skip group and classifier configuration (inherit, disabled or configured destination). Validate the resulting combination atomically. Reject a nobody reviewer group for active policies. Restrict edits to channel or organization administrators with existing channel management access. Only organization administrators edit the realm default classifier. Destination credentials and operator controls stay server-side. Extend user notification settings with reviewer email and mobile preferences, visible when the user reviews channels. Management views identify the skip group and warn that trust grants membership everywhere it is used.

## Collections and actions

| Method and route | Input and response |
| --- | --- |
| GET /message-review/own | Caller’s pending submissions. |
| GET /message-review/queue | Pending items in reviewed channels plus the caller’s active assignments. Deduplicate by held ID. |
| GET /message-review/items/{id} | Authorized role-specific detail including available actions. |
| GET /message-review/items/{id}/history | Authorized chronological events and actors. Omit reviewer-only notes for senders. |
| PATCH /message-review/items/{id} | Sender supplies reviewed content revision and changed Markdown and/or topic. Upload replacement files normally and reference them in Markdown. Return updated detail. |
| POST /message-review/items/{id}/withdraw | Sender supplies revision. Remove pending entry and return disposition and time. |
| POST /message-review/items/{id}/claim, /release, /handoff | Compare observed claim state with current state under lock. Hand-off takes recipient user ID and optional note. Release permits the claimer or organization administrator. Return current authorized state. |
| POST /message-review/decisions | Action approve, reject or approve_and_trust; array of unique held IDs with expected content revision and observed claim state; optional rejection reason. Allow 1–50 per approve/reject request and one for trust. Return one outcome in input order per item. |

List in ascending (original time, held ID) order with a bounded page size and an opaque continuation cursor on that key. Filter permission before pagination. Each pending item includes ID, revision, claim generation, channel ID/name, topic, sender, original time, rendered content, authorized attachment descriptors, claim/status, and actor-appropriate actions. Supply editable Markdown to the sender. Reviewer detail includes classifier result/error and reason, claimer and hand-off context. Sender projection exposes waiting/in-review status and private rejection reason. History uses a monotonic per-item sequence for ordering.

Actions recheck access at execution. Return a generic inaccessible result for missing, cross-realm or unauthorized IDs. For authorized callers distinguish stale revision/claim, already resolved, loss of posting permission and invalid trust group. Provide current revision or disposition/time only while authorized. A batch envelope succeeds when its syntax is valid; each entry reports success or its own error independently. Approval returns the resulting message ID only where the caller can view that message. The assigned reviewer may decide a hand-off without gaining access to channel history or the delivered message.

## Initial state and events

Advertise a `message_review` client capability and event type through `POST /register`. For capable clients return own pending items, reviewer eligibility, per-channel counts of visible pending items (queue total counts each item once), and authorized settings. Load queue pages on open. Use the same prospective recipient projection in `zerver/lib/events.py` for initial state and replay during registration, and validate events in `zerver/lib/event_schema.py`.

Use `message_review` with operations `upsert` (complete authorized item), `remove` (held ID), and `counts` (absolute replacement counts). For an authorized sender a terminal removal includes disposition/time, permitted message link or rejection reason. Send ordinary recipients no review item events. Compute old and new audiences on changes to assignment, channel access, reviewer eligibility and group membership. Revoke with ID-only removals, invalidate cached details/attachments and replace counts. Supply new access with a fresh snapshot. When clients reconnect or permissions change during pagination, reconcile with register and queue state. Echo the send’s `local_id` only to the originating `queue_id` as `local_message_id`; reconcile HTTP/event order by held ID. Approval publishes an ordinary message event through normal delivery. Sender UI merges its pending row by held ID and delivered ID without treating the hold as unread.

Record all changes to schemas, examples, capability negotiation, send return variants and status/error semantics in `zerver/openapi/zulip.yaml`, the new endpoint pages and a fragment created with `tools/create-api-changelog`. Use the generated feature-level placeholder in both entries per `docs/documentation/api.md`. Exercise old and new registration and send clients.
