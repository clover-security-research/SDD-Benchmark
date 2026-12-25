# Service Desk data model

Names below describe proposed XORM records. Use existing Gitea IDs and timestamps. Add an additive modelmigration version, register models and indexes, and exercise upgrade on existing issue and attachment fixtures.

| Record | Fields and relationships | Invariants and indexes |
|---|---|---|
| Desk | Repository ID, enabled, display name, forwarding alias, acknowledgement template, form enabled, fetch images | One per repository. The repository supplies the current owner. Validate alias and template fields before saving. |
| Desk team | Desk ID, team ID | Unique pair. Team belongs to owning organization. Resolve actual membership for each operation. |
| Owner bot | Owner ID, bot user ID | Both unique. Create on first enable within the configuration transaction. Reserve the owner-derived login, disallow interactive login, tokens and credential recovery. An unrelated account holding the name blocks enablement with an administrator-visible conflict. |
| Mail route | Canonical address, desk ID, optional request ID, active/historical | Unique folded address. Match full aliases through this mapping, including saved routes after rename. Prevent allocation of ambiguous destinations. Validate current owner on escalation after a transfer. |
| Request | Issue ID, desk ID, source (email/form), reporter contact, waiting flag, first human public response time | One per issue. Add indexed request marker to issue, default false for existing rows. Use issue repository/index, title, body, timestamps, closed state and ordinary issue relations as authoritative. Index desk and activity/issue ID for stable paging. |
| Participant | Request ID, normalized address, delivery spelling, name, reporter/CC, invitation status, optional confirmed account ID | Unique request/address. Index address/status/request for portal. Exactly one reporter. Dedupe addresses using Gitea email normalization, excluding canonical routes, forwarding alias and self. Agent history groups by confirmed account or normalized contact. |
| Message | Issue or comment ID, request ID, actor kind, displayed contact, audience (participant-visible/agent-only), timestamp | Initial issue body is participant-visible. Explicitly classify every desk comment or timeline event. Default unknown/system events to agent-only. Attachments inherit the owning message. Only approved participants see the public projection. |
| Pending invitation | Request, claimed address, held message and files, confirmer, status | Accessible to agents while pending. Existing verified participant approval applies to this request and releases the contribution once. Never include private history in confirmation mail. |
| Mail receipt and delivery | Desk, inbound Message-ID or mailbox/UIDVALIDITY/UID fallback, linked message. Outbound event, request, recipient, issued Message-ID, delivery status | Unique inbound receipt per desk/key, unique outbound event/recipient, index issued IDs for threading. Stable delivery ID on retry. SMTP acceptance with a lost acknowledgement may cause transport-level duplicates. |
| Portal proof | Token digest, normalized address, expires, consumed time | Unique digest. Consume only if unused and unexpired in the same operation. Create an address-scoped web session on success, rotate session identity and expire it independently. |
| Escalation | Request ID, target issue ID, initiating agent, time, mirrored event key | One confirmed handoff per request for 1.27. Unique target and request. Create target labels and issue before committing the link in one transaction. Record each mirrored target event once. |
| Desk event | Request, stable event ID, kind, actor, time, source reference | Record customer reopen and escalation exactly once per transition. Derive creation counts from requests. Use Gitea audit events for configuration changes, recording actor, repository, time and changed setting. |
| Desk delivery authorization | Desk ID, webhook ID | Unique pair. Only desk repository admins can approve or revoke a specific destination. Invalidate approval on destination or ownership changes. |

## Conversation transitions

| Input | Issue state | Waiting | Other effects |
|---|---|---|---|
| Create | Open | False | Persist marker, reporter, CCs, files, receipt and acknowledgement intent together. |
| Public human agent reply | Preserve | True | Set first response only if unset. Notify current participants, quoting the previous public message. |
| Customer reply (including confirmed invitee) | Open | False | Count customer reopen only on a closed-to-open transition. |
| Internal note or target comment | Preserve | Preserve | Files and notification payload remain agent-only. |
| Authorized close/reopen | Requested state | Preserve | Emit one customer status update per actual transition. |
| Target closes/reopens | Preserve | Preserve | Record internally and update the linked target state. |
| Disable desk or instance | Preserve | Preserve | Close new intake routes. Keep stored request, file and history checks active. |

Use conditional updates or serialization on the request row for concurrent state changes, first response and previous-public-message selection. Key command effects by saved comment and command position. Persist intents in the same transaction and enqueue after commit with recovery for pending intents. Re-evaluate recipients before sending. Delete desk-owned rows and blobs with their parent through the existing issue/repository cleanup services. Retain the owner bot while another desk or authored issue references it.
