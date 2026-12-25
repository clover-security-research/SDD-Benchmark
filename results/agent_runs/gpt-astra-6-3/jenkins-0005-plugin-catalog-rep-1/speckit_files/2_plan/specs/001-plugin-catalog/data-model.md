# Controller data model

Store schema version, monotonic ID counters, settings, records and pending audit deliveries in plugin-catalog/state.xml under JENKINS_HOME. Use stable Jenkins user IDs and UTC instants. Keep credential-bearing data out of projections. On load failure preserve the original file and suspend execution with an administrator diagnostic.

| Record | Fields and invariants |
|---|---|
| Settings | enabled defaults false, initialized defaults false, optional validated local cron, last claimed minute, state revision. First enable atomically imports all installed wrappers including disabled plugins as exact pins and sets initialized. Never repeat import. |
| Entry | Unique short name, generation, policy, pin or anchor, source reference, notes, creator, createdAt, optional request ID. Pinned requires exact version, Latest patch requires anchor, Latest has no ceiling. Removal invalidates outstanding actions by generation even after re-addition. |
| Site | Stable ID, kind, name, metadata URL, PEM, optional Secret, parameter default token, owner, creation time, configuration generation and position. Preserve ordered IDs and deletion history. Token replacement and clearing are explicit. |
| Release | Site and generation or request-local source, plugin ID, version, required core, required and optional dependency minimums, size, artifact location, published hashes, signature result, observation time and current listing flag. Backup evidence binds prior manifest and SHA-256 to local file. |
| Request | Sequential ID, requester, submittedAt, current revision, state, decision time, entry and action links. One plugin per resolved revision. |
| Revision | Immutable number, editor, time, justification, source, requested and effective version, plugin ID, pin choice, preview details or diagnostic, reviewed archive SHA-256, policy conflict and changes from previous revision. Require nonblank justification. |
| Vote | Request ID, voter, revision seen, time, decision and comment. Unique approval per voter per request. Rejection requires nonblank comment. Preserve both prior approvals and any subsequent rejection evidence permitted before closure. |
| Action | Stable ID, entry generation or dependency parent IDs, kind, initiator, automatic flag, optional request and window IDs, plugin, prior and resolved version, source, masked URL, SHA-256, status, reason, advisory, queued/start/completion times and replacement journal. Unknown values remain null. |
| Window | ID, scheduled/manual/immediate trigger, actor, original initiator references, start, finish, stage, action IDs, expected versions and outcome counts. Only one unfinished run. |
| Audit event | Sequence, time, actor, initiator, automatic flag, operation, entity IDs, sanitized changes and outcome, delivery flags for both sinks. |

## Transitions

- Pending accepts owner revisions, including failed previews. Each edit appends a revision without resetting votes. Compare submitted revision and displayed policy at vote time. Reject stale submissions. Rejection closes immediately. Second distinct approval requires resolved preview and atomically closes review, creates or reuses entry and enqueues exactly one action keyed by request ID. Existing policy wins. Preserve explicit vendor origin for the linked action and report incompatible policies. Closed requests are immutable. Derive fulfillment separately from linked action.
- Queued → running → installed, skipped or failed. Removal can skip queued work directly. Mark unchanged work skipped with reason. Running includes awaiting restart. Persist intent before each file move and reconcile disk and loaded wrapper versions on startup. Only an active matching wrapper proves installation. Record mismatches as failures. Return untouched interrupted work to queued after reconciliation. Finish windows without changes immediately.
- Keep completed actions for 400 days after completion. Purge daily, preserving linked evidence for at least 400 days after the latest relevant completion. Never purge open work. Retain revision and decision records independently. Retry pending audit deliveries by event ID on startup, allowing deduplication after interruption.
