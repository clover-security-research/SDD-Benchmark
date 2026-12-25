# Message Review data model

Use Django migrations and PostgreSQL. All references must belong to the same realm except the global sending Client. Use UTC timestamps and integer primary keys.

| Record | Fields and constraints |
| --- | --- |
| Stream | review mode Off by default, reviewer group or dynamic channel-admin default, nullable skip group, classifier mode inherit/disabled/custom and optional URL. Keep assignment when disabled. Reject Nobody while active or unresolved. |
| Realm and UserProfile | Nullable default classifier URL, positive realm pending limit default 20, existing waiting period, per-reviewer push and email switches following existing notification defaults. |
| HeldSubmission | Realm, Stream, sender, Client, immutable submitted time, optional feed anchor, topic, source, rendered HTML, revision starting at 1, state, classifier status/reason/attempt generation, optional claim owner/start/last activity, authority generation, waiting mail eligibility, decision actor/route/reason/time, nullable unique delivered ID. Preserve the numeric ID after ordinary message deletion. |
| ReviewAttachment | Unique submission and Attachment pair for current files. Check ownership or independent access before linking. Protect originals, thumbnails and previews via the same live authorization check. |
| ReviewEvent | Submission, sequence, revision, timestamp, action, actor kind and ID, route, from/to participants, optional private note and reason. Unique sequence per item. Append under lock. Store sensitive fields separately for deletion. |
| EmailPermission | Unique opaque token digest, item, recipient, sender/reviewer scope, allowed actions, revision, authority generation and expiry at submission plus 14 days. Retain terminal lookup separately from actionable rights. |
| ReviewDispatch | Due time, kind, item/revision or recipient, route, attempt, completion and deduplication key. Unique waiting send per item, alert per item/recipient/route, locked last-send time per reviewer/route for digests and push. |

Index pending rows by (realm, stream, submitted time, id), (realm, sender), (claim owner, last activity), and terminal purge dates. Index dispatch by unfinished due time. Lock the sender row before counting pending holds across channels. Use the same lock order for intersecting mutations, then lock stream settings and item, reloading affected memberships before commit. Serialize membership revocation with decisions through shared authorization locks. Process bulk rows in separate transactions.

## Lifecycle

- Creation enters pending, initially classifying if configured, otherwise ready. Sender edits replace source, topic, rendered output and file links atomically, increment revision and restart classification while preserving claim and deadlines. Invalidate obsolete jobs and links. Release detached private files when otherwise unused.
- Ready items can be claimed or decided directly. Renew inactivity only on authenticated claimer interaction with this item. Transfer replaces the owner and resets the clock. Release, inactivity at 30 minutes or lost eligibility clears ownership. Increment authority generation on ownership changes and revoke affected grants on group, role or account changes, including later reinstatement. Enforce deadlines on reads and writes even if workers lag.
- Pending becomes approved, rejected, expired at 14 days, or withdrawn. Exactly approved rows carry a delivery ID. No terminal transitions. Clear claims and cancel work on resolution. Withdrawals erase payload immediately. Approval drops duplicate content and uses normal message access thereafter. Rejection and expiry retain private payload for 30 days from decision, then purge source, HTML, topic, reasons, notes and file references. Keep only content-free event metadata after deletion. Never retain old bodies in history.
- Append RealmAuditLog entries for settings with old/new values, decisions with item and delivery IDs, actor and route, and trust membership changes. Keep content out of logs. Aggregate daily by realm from timestamps and routes. Correlate moderator deletion events by delivered ID before message removal.
