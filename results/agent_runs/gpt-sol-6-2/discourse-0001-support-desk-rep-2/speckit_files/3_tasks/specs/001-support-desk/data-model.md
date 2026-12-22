# Support Desk data model

Proposed plugin records use site-local IDs and timestamps. Retain foreign keys or historical identifiers as appropriate when a Discourse user or topic is removed. Preserve allocated numbers and staff audit history through archival.

| Record | Fields and relationships | Constraints and access |
|---|---|---|
| Desk | Inbox group, lead group, prefix, next number, portal title and logo upload, close interval, trusted hosts, system author, SLA policy | Inbox group unique and configured for mail. Agent group is the inbox group. Prefix normalized and unique across desks, default SD when available and locked once allocated. Close interval positive, default 14 days. |
| Ticket | Desk, topic, immutable number/reference, requester User, predecessor Ticket, status, priority, current status entry, last public activity, SLA due, first public staff response, close deadline | Unique topic and desk/number. Requester may be staged. Predecessor belongs to same desk. Use topic assignments via Assign and existing topic tags with desk validation. Index desk/status, SLA due, close deadline and customer listing order. |
| Participant | Ticket, User, active/removed status, activation generation, adding/removing actor and times | Unique ticket/User. Retain removed membership so routine mail never reactivates it. Exclude requester and desk staff when admitting addresses. Index user/active membership for portal listing. |
| Macro | Desk, normalized name, reply template, ordered typed action payload, last editor | Unique case-insensitive name per desk. Validate placeholders, action arguments, assignee eligibility and approved destinations. Last editor is historical metadata. |
| Group grant / private host grant | Desk, destination group or normalized exact hostname, approving admin, approval and revocation times | Separate site-admin records with uniqueness per desk/destination. Check active grant at execution. |
| SLA policy / rule / execution | Desk targets, rule status/elapsed duration/macro, execution status-entry ID and rule ID | Continuous elapsed time. Unique rule and status-entry pair. Persist deadline and first response for breach reporting and stable historical measurements. |
| Portal token / session | User, token digest, expiry, consumed/revoked timestamp | Unique digest, token TTL 30 minutes, session max 30 days. Active ticket membership evaluated independently of credential validity. |
| Ticket event / solve event | Ticket, event type, actor User or system, source, timestamp, typed details, resulting status and solve-time assignee as applicable | Append events in mutation transaction. Each solve event defines one notification generation. Desk settings audit uses staff action history. |
| Rating | Solve event, recipient, Good/Bad, optional comment | Unique per solve event/recipient. Validate recipient and current access, bind comment to the same rating. |
| Delivery / file retrieval | Durable operation key, event and recipient or source post and normalized URL, attempt state, scheduled time, optional upload, last failure | Unique inbound Message-ID reservation and operation keys for invitations, solve deliveries, automation and downloads. Linked copies inherit post audience, associate with sender and use protected delivery. |
| Transcript | Derived ordered projection of posts, authors, timestamps and attachment references | Staff projection includes notes. Customer projection includes public posts and public attachment references. Order by post chronology with deterministic tie-breaker. |

## Lifecycle and concurrency

- Email intake starts New and Normal. Convert legacy conversations in original creation order, breaking ties by topic ID. Advance the desk counter transactionally and retain references when a conversion is replayed.
- New moves to Open on first public staff reply unless an explicit status operation overrides it. Staff and authorized macros can set lifecycle status. A genuine status transition creates a fresh status entry. Notes and automated mail do not earn response credit or trigger reopening.
- Entering Solved sets the close deadline and creates a solve event. Repeated solve requests are idempotent for that entry. An eligible customer reply before the deadline reopens the ticket. After the deadline, close the old ticket if necessary and create a linked ticket for the reply. Evaluate the deadline while holding the ticket lock.
- Revoke portal ticket access immediately on participant removal. Deduplicate invitations by participant activation and solve mail by solve event and recipient. Workers recheck audience and persist outcome before scheduling further work. Use existing mail delivery bookkeeping and stable message identity for ambiguous transport retries.
