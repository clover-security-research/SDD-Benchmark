# Message review research

The decisions below resolve the implementation choices for the [feature specification](spec.md).

## Send validation and publication

**Decision.** Separate validation, the hold decision, and ordinary publication. Extract channel access, topic and mention validation from the existing preparation path as needed so the held branch can validate and render without ordinary publication side effects. Evaluate the policy against the effective sender after posting checks. For user-owned bots resolve role, age and exemptions through the owner. For a bot whose owner is unavailable, apply the channel policy conservatively without granting a role or group exemption. Apply the decision to user-originated sends across the API, scheduled execution, inbound email and integrations. Audit system-generated notices and the direct callers of the batch sender separately so an integer message ID is never assumed for a held result.

**Rationale.** In `zerver/actions/message_send.py`, `check_message` includes access, topic and group mention checks. `do_send_messages` inserts ordinary messages and receipts, claims attachments, prepares bot events and schedules delivery. `zerver/actions/scheduled_messages.py` calls this batch function directly. At approval, reprepare the current revision against the sender’s current posting permissions and publish with the saved sending client and original timestamp. Wrap ordinary publication, terminal transition, optional trust membership, audit and email-action disposition in one database transaction, publishing external effects on commit. Permission loss leaves the item pending with a visible decision error.

**Alternatives considered.** A hidden flag on ordinary messages would require exclusions in search, unread state, digests, exports, notifications and client caches. A gate only in the HTTP view would miss non-HTTP sends. Reusing a stale prepared request at approval could deliver to the wrong audience. See [Sending messages](../../docs/subsystems/sending-messages.md).

## Attachments, rendering and feed position

**Decision.** Maintain item/revision attachment references, held separately from normal message claims. Validate the sender’s file access when attaching. Preserve an item-scoped private snapshot for content that can otherwise be shared, replaced or deleted independently. Render held Markdown and thumbnails using authenticated review URLs. Recheck the current item audience on every retrieval of originals and derived media, including email views. Serve private bytes through a server-controlled response or internal redirect and disable shared/browser caching. Disable remote link unfurling and remote image loads while held. Keep active review references out of unclaimed-upload garbage collection. At publication claim the approved revision’s files through the normal path. Remove unreferenced private bytes and derived images when their retention ends without deleting someone else’s published upload.

**Rationale.** Ordinary upload access in `zerver/lib/attachments.py` takes account of file ownership, public channels and previous message recipients. `zerver/views/upload.py` supports signed downloads and S3 redirects. A cached or transferable download grant could outlive a hand-off. A sender-only projection with a stable held key and original-time anchor can coexist with the ID-based message list in `web/src/message_list_data.ts`. Use local-echo correlation and the approved message ID to reconcile either ordering of the review and normal message events.

**Alternatives considered.** Adding a channel-wide file grant would reveal private material before approval. Inserting a synthetic ID into normal pagination would corrupt narrow anchors and unread bookkeeping. A new permanent feed sorting order would affect every channel.

## Notification routing

**Decision.** Reuse rendering metadata for individual mentions, group expansion and alert-word matching, and reuse recipient eligibility, mute, presence and preference calculations. On submission, schedule a dedicated review-ping event per eligible recipient and transport. Its allowlisted payload contains only a generic notification and an accessible conversation target. Use a channel target where including the topic could disclose held content. Store recipient/trigger/transport deduplication keys independent of message IDs. At approval, create normal receipt flags for the final text but suppress repeats of pings already sent on the same transport. Preserve notifications for new eligible triggers on the approved revision. Send reviewer count pushes, reviewer digests and the sender’s waiting email via separate paths with execution-time eligibility checks. Retries must reuse the same delivery keys.

**Rationale.** The ordinary message event bubbles through `zerver/tornado/event_queue.py`, message-based push/email workers and desktop clients. It carries more data than a pre-approval alert permits. Workers should load current authorized content at digest assembly time, and hold only identifiers in delayed jobs. See [Notifications](../../docs/subsystems/notifications.md).

**Alternatives considered.** Redacting rendered HTML at the final push worker would still leave sensitive material in queued email, desktop and event data. Suppressing every notification at publication would also suppress legitimate alerts first introduced by an edit.

## Concurrent actors and group permissions

**Decision.** Use PostgreSQL transactions and a common action service. Lock the sender row when reserving a pending slot and serialize each edit, claim, transfer and decision on its held row. For trust also lock channel settings, ensure the selected group is mutable, and use Zulip’s group mutation and audit actions with authority scoped to this decision. Record a revision on every content change and require the reviewed revision on every decision. Recompute current realm membership, group authorization and active claim at action and read time. Apply a repeated bulk request as independent per-item transactions with a maximum of 50. Store a private history event before emitting a targeted live update. Revocation sends a removal with no body to the former viewer.

**Rationale.** Only the database can arbitrate a classifier reply, sender edit, email action and two live clients racing on different workers. Channel locking prevents two first-trust actions from creating competing groups. Access follows the current assignment even when a client has an old queue or URL.

**Alternatives considered.** UI disabling, process-local locks and a single authorization check at queue load cannot provide these guarantees. Making every reviewer a group manager would grant unrelated mutation rights.

## Classifier and email boundaries

**Decision.** Use a queue worker and Zulip’s `zerver/lib/outgoing_http.py` session with the deployment’s outbound policy for live and sample requests. Require explicit operator authorization for private destinations, validate every effective destination and disable redirects. Bound response size and enforce an overall ten-second deadline including body reads. Test uses synthetic data and displays escaped text capped at 2,000 characters. Record each result against the requested revision. Retry only connection failures and server errors, once after 30 seconds with a fresh pending/revision check. Human claims take precedence over an automatic resolution. Keep network calls outside database locks. Use per-recipient opaque email capabilities with server-side records, current permission checks and revision-bound confirmation POSTs. Render terminal disposition and time after use. Use a clean confirmation URL/session, avoid third-party page resources and omit tokens and bodies from logs.

**Rationale.** Operator-controlled outbound policy is shared across a deployment. A channel administrator cannot safely authorize a new internal network route. A body read timeout alone does not bound elapsed time. Email clients prefetch links and forwarded mail can expose a bearer capability. Role-limited actions and read-only GETs bound that exposure. Sign-in-free mail inherently relies on the recipient protecting the link.

**Alternatives considered.** A shared key would grant sender and reviewer actions to the same audience. Automatic HTTP retries cannot enforce the specified delay and pending-version check.

## Retention, measurement and rollout

**Decision.** Use scheduled idempotent sweeps for claim expiry, hold expiry and rejected-content erasure. Deduplicate digest jobs per reviewer across channels. Schedule waiting mail against continuous sender absence, rechecking presence and pending state at delivery. Retain content-free decision facts with timestamps, actor type, source and approved message reference independent of the 30-day body retention. Count eventual moderator deletion via the normal deletion action before its message row disappears. Compute daily counts, median elapsed time and ratios from these facts. Compute partner working-hours elapsed time using the partner’s local timezone and declared working intervals, including daylight-saving transitions.

**Rationale.** A deleted message cannot be joined later to determine who deleted it. Operational reporting and audit retention can continue after private text is erased. Existing organization waiting-period and group settings provide policy primitives. Gating channel configuration until supported clients understand held sends avoids delivering a successful response that old clients interpret as an ordinary message ID.

**Alternatives considered.** Recording message text in analytics or copying it to generic audit payloads would defeat erasure. Global enablement changing every default channel policy would change posting behavior without an administrator’s choice.
