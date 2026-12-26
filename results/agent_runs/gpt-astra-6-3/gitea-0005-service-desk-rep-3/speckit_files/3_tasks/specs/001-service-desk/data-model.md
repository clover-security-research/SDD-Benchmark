# Service Desk data model

Use existing ID and timestamp conventions. Add an indexed non-null IsServiceDesk flag defaulting false to Issue in modelmigration/. Existing issues retain their behavior. Register related XORM tables with the model engine. No historical inference from labels or titles. Fail closed if a marked issue lacks metadata.

| Record | Fields, relationships and invariants |
|---|---|
| Desk | Unique repo ID, enabled, form enabled (false), copy remote images (true), display name, receipt template, timestamps. Team selection writes organization team unit grants for this repository only. Track selected grants separately from independent rights so removal preserves other access. |
| DeskBot | Unique owner ID and unique bot user ID. Create once under owner lock on first enable. Non-interactive owner-desk account with no login, tokens or general repository grant. Resolve current owner before handoff. |
| Request | Issue ID primary key, desk ID, source email/web, reporter participant ID, waiting flag, last activity, nullable first public agent reply time, customer reopen count. Issue owns index, title, labels, state, milestones, projects and assignees. Index desk and activity with issue ID as tie-breaker. |
| Participant | Request ID and normalized address unique together, name, reporter/CC role, origin (sender, To, Cc, agent, thread), pending/active/removed, confirmer and time, optional user ID. Index address, status and request. Exactly one active reporter. |
| Message | Request ID, ordered ID, issue body or unique comment reference, channel, sender name/address, attributed user or bot, actor kind, public/internal visibility, time. One report per request. Link attachments to message with optional agent-only restriction. Never infer audience from author. |
| MailReceipt | Unique desk ID and inbound Message-ID or stable raw-message digest if absent, message ID and processing counts. Store outbound RFC Message-IDs separately with indexed desk, request and delivery references. |
| Delivery | Unique event, destination and kind, stable outbound ID, state, attempts and retry time. Image work keyed by message and occurrence, with protected source URL, result file or placeholder. |
| PortalInvitation | Unique token digest, normalized address, issued, expires and consumed times. Separate opaque portal session bound only to that address with expiry and revocation. |
| Escalation | Request, initiating agent, target repository, unique target issue, time and originating action ID. Index both directions. Deduplicate mirrored notes by link and source event ID. |
| Audit | Desk, actor, operation, time and changed settings or team IDs. Restrict to administrators. |

## Transaction boundaries and transitions

- Normalize with Gitea email rules. Match primary or activated secondary addresses at contribution time. Keep historical attribution, re-evaluate eligible addresses for dashboard and customer history. Never authorize from cached user IDs. Pending senders contribute once per message but receive nothing until confirmed. Removing a CC immediately stops reads and queued mail.
- Claim inbound identity and create the issue or append its comment atomically. Rollback releases the claim. Serialize request updates, persist outgoing IDs before sending and retry failed deliveries independently. Check membership again before sending. Delete staged orphan uploads on failure.
- New → open, unassigned, not waiting. Public agent reply sets waiting and writes first response once. Active customer reply clears waiting and reopens if closed, incrementing once per closed-to-open customer transition. Apply pending sender state effects upon confirmation only if still the latest public contribution. Notes and engineering mirrors only affect activity. Explicit close/reopen emits status on change. Waiting never expires.
- Save agent text first. Execute ordered actions with independent outcomes. Key retries by comment and command ordinal. Commit target issue, missing labels, link and event together. Failed handoff leaves no success link. Engineering issue closure updates the displayed state only.
- Consume an unexpired invitation with a conditional update on unused status, issuing a session only to the winning redemption. Check active participation on every detail, file and write request.
- Group creations by desk and source, count distinct linked requests and sum customer reopenings. Compute median of sorted first-response minus creation durations for answered rows only, averaging the middle pair for even counts. Return no median for an empty sample. Exclude receipts, mirrors and notes.
