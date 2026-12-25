# Service Desk data model

Use existing numeric IDs and UTC timestamps. Register new tables and indexes in modelmigration and model definitions. Existing issues default to ordinary visibility. Use portable composite unique indexes and perform related writes in one transaction.

| Record | Fields and invariants |
|---|---|
| Desk | Repository ID primary key, enabled, acknowledgement template, form enabled (false), copy remote images (true). Derive display name and addresses from current owner and repository. Unique desk/team pairs grant Desk write to current members of selected owner teams. |
| Owner bot | Unique owner ID and unique bot user ID. Provision once on first enable, reserve the normalized username, prohibit interactive and token login. Fail enablement on unrelated name collision. Reuse by ID across desks. |
| Request | Unique issue ID with permanent issue.is_desk flag. Reuse repository/index, title, body, created/updated, closed, labels, projects, milestone and assignees. Store source (email/form), waiting flag, nullable first human public reply time and first customer reopen time. Index repository, marker, closed and updated on issues. |
| Participant | Request ID plus normalized mailbox unique, original address, display name, role (reporter/CC), joined via intake/reply/invitation and timestamp. Insert exactly one reporter first. Normalize with Gitea email lookup rules. Index mailbox and request for history. Resolve optional account via primary or activated secondary email at read time. |
| Message | Request, sequence unique within request, optional issue comment ID (root uses issue body), actual sender, attributed user or bot ID, actor class, audience (public/internal), source, timestamp. Store body once on issue/comment. Only explicit public contributions enter customer history. System events default private. |
| File | Existing attachment UUID bound to request and message, media type, purpose (upload, inline, remote, diagnostic), placeholder key and copy status. Diagnostics always internal. Check custody before binding uploads and authorize every read including thumbnails. |
| Mail delivery | Desk, request, message, direction, recipient, event, Message-ID and status. Index outbound IDs for desk-scoped threading. Uniquely claim inbound ID per desk, using stable mailbox UID validity and UID when absent. Unique outbound event/recipient key. |
| Portal credential | Unique random token digest, normalized mailbox, expiry and nullable consumed time. Consume conditionally once before expiry. Store only mailbox and expiry in a separate scoped session, expiring no later than the link. |
| Escalation | Unique request/target repository pair, unique engineering issue ID, initiating agent and timestamp. Fetch live title and state by ID. Unique mirror key per link and source event ID. |
| Audit | Desk, actor ID, time, action and changed team IDs or toggle values. Append alongside the admin change. Restrict to administrators. |

## Consistency and lifecycle

- Resolve the account for attribution at write time. Preserve original sender independently. Recheck eligible addresses for dashboard and agent history. Never group unmatched people by bot ID.
- Serialize updates with a conditional request revision increment and retry stale writes. Allocate message order and record pending work in the transaction. Replay pending deliveries and image jobs after restart with stable keys. Ignore duplicate inbound deliveries before comments, commands or mail. A rolled-back intake leaves no claim.
- Start open and unassigned. A public human agent answer sets first reply once and marks an open request waiting. A customer reply clears waiting, reopens if closed and records first customer reopening once. Close and manual reopen clear waiting. Notes and mirrors affect activity only. Send state mail only on actual transitions.
- Commit comment before commands. Commit target labels, engineering issue and link together before notifying. Repeated handoff to the same target returns the existing link. Reject desk requests as engineering targets for mirroring. Do not recursively mirror bot events.
- Compute per-desk lifetime counts by source, distinct linked requests and requests with customer reopening. Sort non-null first-reply durations and average the middle pair for even counts. Return no median for an empty set.
- Disablement stops intake and form submission. Keep history, grants for protected reads and visibility markers independent of the intake switch. On repository deletion clean up related records, files and pending work through existing deletion services. Revalidate owner on transfer before further bot operations.
