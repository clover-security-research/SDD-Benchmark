# Service Desk Data Model

Names below describe planned storage. Use Gitea model registration and existing database dialect conventions. Use stable IDs for relationships and indexes for all list and lookup keys.

| Entity | Fields and relationships | Invariants |
|---|---|---|
| Desk | Repository ID, enabled flag, acknowledgement text, web intake flag, remote download flag, desk unit/team grants | One per repository. Repository naming supplies the desk display name. Remote downloads default on, instance and desk intake default off. Existing team grants gain no desk-only privileges implicitly. |
| Request | Issue ID, desk/repository ID, source (email or form), waiting flag, intake timestamp, first public agent reply timestamp | One metadata row per protected issue. Reuse issue index, title, body, open/closed, labels, projects, milestones and assignments. Store an explicit issue discriminator for list filtering, set atomically with metadata. |
| Participant | Request ID, canonical mailbox, display name, reporter/CC role, optional matched user ID | Unique request and mailbox, one reporter created at intake. Normalize using Gitea account email lookup rules. Match primary and activated secondary addresses. Access for signed-in accounts uses current verified addresses. Reply adds only the sender. Deduplicate initial To/Cc and omit reporter and desk/system mailboxes. |
| Conversation entry | Issue body or comment ID, public/internal classification, author mailbox and display name where applicable, verified-agent action status, source engineering event ID for mirrors | For requests, customer-visible output includes the initial report and public items only. Preserve ordinary issue/comment behavior for existing records. System notes and remote-image diagnostics are internal. |
| Attachment | Existing file UUID and owning issue/comment relationship, plus desk scope for staged uploads | Authorize the actual owning message on every read. Staged uploads are bound to the uploader and submission/session, validated before association and cleaned up if abandoned. Move from staged to attached only once. Remote and embedded files inherit the owning entry's visibility. |
| Mail receipt and thread reference | Desk ID, inbound delivery identity, resulting request/comment IDs. Outbound Message-ID maps to request and delivery intent | Unique stable receipt key within the processing scope. Resolve referenced IDs only for the selected desk. Persist outbound references before sending. |
| Delivery intent | Event identifier, request, recipient mailbox, type, deterministic Message-ID, state and attempt metadata | One intent per event/type/recipient. Persist with the business change and schedule after commit. Reuse IDs on transport retry. |
| Image job | Entry and image placeholder ID, source URL, final attachment ID or failure | Bounded per message. One terminal outcome per placeholder. Store protected diagnostics separately from readable customer-facing placeholders. |
| Portal proof and session | Random token digest, canonical address, expiry and redeemed timestamp. Session binds a verified address and expiry. | Redeem with a single conditional update. All portal operations check current request participation. Scope cookies to portal paths and protect writes with CSRF. |
| Escalation | Request ID, target issue ID, initiating agent ID, creation time | One active link per request, unique target. Target issue, missing labels and link commit together. Read current target state through the desk projection. |
| Audit and measurements | Existing audit event with desk, actor and changed settings. Intake source, first public reply, escalation and customer-reopen events keyed by desk. | Deduplicate on committed events. Keep mailbox addresses out of metric labels. Restrict debug logging with desk, request index, sender and attachment/image counts. |

## State Transitions

| Trigger | Effect |
|---|---|
| Intake | Open and actionable. |
| Public agent reply | Mark an open request waiting and record the first qualifying reply once. |
| Existing participant replies | Clear waiting. Reopen a closed request and record one customer reopen. |
| New sender replies to a valid request address | Add participant and append public reply. Preserve closed status. |
| Agent close/reopen | Set issue state, clear waiting and notify participants for an actual transition. |
| Engineering comment/close/reopen | Mirror comments and closure as internal notes. Project current target state. Preserve the request state. |
| Desk disable | Block new intake while retaining authorization and historical access. Existing conversations remain available to authorized agents and participants. |

Create the underlying issue and request metadata in one transaction. Apply comment actions in order after comment commit and record an actionable result per failed action. A failed escalation rolls back its own writes and preserves the saved comment.
