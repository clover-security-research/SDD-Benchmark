# Service Desk data model

Use Gitea numeric IDs and UTC timestamps. Register additive changes in modelmigration/migrations.go under the next available version. Existing issue markers default false. No existing issue or team becomes a desk record. Test fresh and populated upgrades on supported engines.

| Record | Fields, constraints and relationships |
|---|---|
| Desk | Unique repo ID, enabled, form enabled (initially false), acknowledgement template, download images (initially true), created/updated. Derive name and address from repository. Team grants use repository team unit associations |
| Owner identity | Unique owner ID and unique bot user ID. Provision once under concurrency, reserve owner-desk name, reject collisions with an actionable admin error. Disable interactive login and credentials. Resolve by ID across renames |
| Request | Unique marked issue ID, existing repository/index, source email or form, original reporter name/address, waiting flag, first public agent reply time nullable. Issue retains title, body, state, assignees, labels, projects and milestones |
| Participant | Unique (issue ID, normalized address), original address, name, reporter or CC, origin, approval and mailbox proof times, optional user ID. Exactly one reporter. Index address then issue for portal queries |
| Message | Request ID, root or unique comment association, public/internal, sender name/address, actor user or bot, actor role at send, verification state, created time. Root body lives on issue, later text on comment. Index request and chronological ID |
| File | Existing attachment UUID bound to message, diagnostic flag, media type and size. Inherit message visibility, diagnostics always agent-only. Unbound uploads stay private to submitting session |
| Mail reference | Unique normalized inbound delivery key or outbound Message-ID, direction, request, message and recipient where applicable. Retain outbound references for threading. Use canonical envelope/content digest for missing inbound IDs |
| Invitation and session | Unique random token digest, normalized address, purpose, optional request/message binding, expires and consumed times. Separate expiring server-side session scoped to one address. Never store bearer values in logs |
| Escalation | Source issue, unique target issue, initiating agent, time and unique operation ID. Allow distinct targets. Read target title/state live. Store unique target event ID per mirror |
| Work and activity | Unique operation key, kind, object IDs, attempt state and next attempt. Record creation, escalation and customer reopen with desk, request and time. Separate immutable admin audit rows record actor, time, setting and old/new values |

## Invariants and transitions

- Normalize with account email rules. Match primary and activated secondary addresses only. Retain distinct address participation, deduplicate account history by issue ID and recheck verified ownership at read time. A confirmed submission can bind its pending bot contribution to that account without changing the recorded role or granting command privileges.
- Atomically claim delivery key, allocate issue index or lock existing request, persist participants, message, attachments and pending events. Roll back on conflicting routing or duplicate delivery. Retry workers from durable records and recheck audiences before sending. SMTP retries reuse Message-ID.
- New requests start open and unassigned. Agent public reply sets waiting and records the first response once. Customer reply clears waiting and reopens if closed, recording that transition. Close clears waiting. Explicit reopen starts active. Notes and engineering events leave status unchanged. No inactivity timer.
- Disablement at either level stops intake and replies, including queued mutations, while authorized reads remain protected. Last grant removal ends agent access immediately. Repository transfer requires reevaluating owner, bot and target authority before further delegation.
- Report over half-open UTC intervals by desk. Group creations by source and compute median elapsed time for answered requests created in range, averaging the two middle values for even samples and showing no value for none. Count distinct source issues with escalation or customer reopen events in range. Index desk, event type and time.
