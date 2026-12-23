# Data Model: Support Desk

The records below are proposed additions to the Discourse PostgreSQL schema. They are ticket-domain records, separate from ordinary topics and posts. Exact column types and migration ordering belong to implementation; the uniqueness, visibility, and lifecycle rules here are design invariants.

## Entities

### SupportDesk

One support workspace and incoming email identity.

- **Fields**: `id`, `name`, `incoming_group_id` (the agent group and incoming-email group), `lead_group_id`, `enabled`, `ticket_prefix`, `next_ticket_number` (starts at 1), first-response and resolution SLA targets, portal title/logo upload, trusted file hosts, solved auto-close interval (default 14 days), timestamps.
- **Relationships**: belongs to an existing agent group with an incoming email address and a lead group; has tickets, macros, SLA rules, and audit events.
- **Validation**: incoming group must have an address; groups must be valid and distinct; prefix is required, normalized, and immutable after the first ticket; prefix and host configuration are validated server-side; feature and hosted entitlement gates apply to activation. Seed trusted hosts with `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, and `app.box.com`.
- **Indexes/constraints**: unique incoming group assignment; index enabled desks; transactional lock around number allocation.

### SupportDeskContact

Email-address identity used as ticket requester or participant, independent of portal sessions.

- **Fields**: `id`, normalized email, optional `user_id` for a matching primary/secondary or staged Discourse user, timestamps.
- **Relationships**: optionally belongs to a Discourse `User`; has ticket requester/participant relations, portal access tokens, and portal sessions.
- **Validation**: canonicalized email must be valid; one normalized address maps to one contact per site. Inbound senders match existing primary or secondary Discourse email addresses; unknown inbound senders use the existing staged-user creation path required by FR-006. Portal link requests alone never create or activate a Discourse user.
- **Privacy**: email addresses are not exposed to other requesters; only requester and currently active participants can access their associated tickets.

### SupportDeskTicket

One stable desk reference and lifecycle record.

- **Fields**: `id`, `support_desk_id`, monotonically allocated `number`, subject, status (`new`, `open`, `pending`, `on_hold`, `solved`, `closed`), priority (`low`, `normal`, `high`, `urgent`), optional assignee `user_id`, requester `contact_id`, tags through `SupportDeskTicketTag`, optional source topic, optional prior ticket, first-response and resolution due timestamps, first-response timestamp, optional `solved_by_user_id` or `solved_by_contact_id`, solved/closed timestamps, timestamps.
- **Relationships**: belongs to a desk and requester contact; optionally belongs to an assignee, source topic, and earlier ticket; has participants, messages, events, satisfaction response, tags, and email receipts.
- **Validation**: desk and number are immutable; every status/assignee transition goes through a domain service; reopening preserves the number; a reply within 14 days of solving reopens this ticket, while a later reply creates a new ticket linked by `prior_ticket_id`.
- **Indexes/constraints**: unique `(support_desk_id, number)`; index `(support_desk_id, status, updated_at)` for queues, `(support_desk_id, requester_contact_id, created_at)` for portal lists, `(support_desk_id, assignee_user_id, status)` for agent lists, and due/status columns for scheduled work; source topic unique when present.
- **Reference**: rendered from the desk's fixed prefix and ticket number; never stored as an independently mutable value and never reused.

### SupportDeskTicketTag

Join between a ticket and an existing Discourse `Tag`.

- **Fields**: `id`, `ticket_id`, `tag_id`, created time.
- **Relationships**: belongs to a ticket and a site tag.
- **Validation**: one row per `(ticket_id, tag_id)`; add/remove through the shared ticket action service so UI, macros, integration, and SLA history stay consistent.

### SupportDeskParticipant

Active or removed participant relation for a ticket.

- **Fields**: `id`, `ticket_id`, `contact_id`, `added_by_user_id` or system actor, `added_at`, optional `removed_at`, optional `removed_by_user_id`.
- **Relationships**: belongs to one ticket and one contact.
- **Validation**: only one active relation per `(ticket_id, contact_id)`; requester, agents, desk addresses, and site reply addresses cannot be added as participants; apply the existing maximum staged-user limit while continuing message processing.
- **Access rule**: removing a participant immediately revokes portal access and future notifications because authorization checks the active relation on every request.

### SupportDeskMessage

Public reply, internal note, or system-generated message on a ticket.

- **Fields**: `id`, `ticket_id`, optional author contact and/or acting `user_id`, visibility (`public` or `internal`), source (`email`, `agent_ui`, `portal`, `integration`, `macro`, `sla`, `system`), body/raw content and rendered content, optional source email receipt, optional source post ID for converted conversations, timestamps.
- **Relationships**: belongs to a ticket; has attachments and associated ticket events.
- **Validation**: only agents/leads may create internal notes; portal users may create public replies only; command-like lines from non-agents are stored as ordinary text; automated replies/bounces do not perform status transitions; internal notes do not update first-public-response/SLA timestamps; source posts are imported at most once.
- **Visibility**: portal serializers, participant notifications, customer transcript jobs, and attachment links query public messages only. Agent views and exports may query both.

### SupportDeskMessageAttachment

Attachment reference for a ticket message.

- **Fields**: `id`, `message_id`, existing `upload_id`, creation time.
- **Relationships**: links a support message to existing Discourse upload storage.
- **Validation**: access is checked against the parent message's ticket and viewer on every request; successful trusted-file retrievals are attached to the related public reply without removing the original URL.

### SupportDeskEmailReceipt

Ticket-specific association to Discourse's existing incoming-email receipt and outbound correlation.

- **Fields**: `id`, `incoming_email_id` or `email_log_id`, `ticket_id`, optional `message_id`, normalized message-id, direction, timestamps.
- **Relationships**: connects an existing `IncomingEmail`/`EmailLog` receipt to the ticket and message.
- **Validation**: an inbound receipt can be associated once; duplicate message IDs remain handled by `Email::Receiver`; headers that identify a ticket take precedence over a subject reference.
- **Purpose**: supports retry idempotency, subsequent `In-Reply-To`/`References` matching, and operator audit without making ticket messages ordinary forum posts.

### SupportDeskMacro and SupportDeskMacroAction

Desk-shared response and its ordered operations.

- **Macro fields**: `id`, `support_desk_id`, name, optional reply template, `updated_by_user_id`, timestamps.
- **Action fields**: `id`, `macro_id`, zero-based order, action type, validated action parameters.
- **Relationships**: macro belongs to a desk and latest editor; has ordered actions.
- **Validation**: action types are status, priority, add tag, assignment, requester group membership, or internal note; named assignees and target groups must be valid for the applying operation; reply placeholders are requester name, ticket reference, agent name, and subject. The same service runs macro actions from UI, email, integration, or SLA with explicit actor context.

### SupportDeskSlaRule

Enabled rule that applies a macro when ticket conditions are met.

- **Fields**: `id`, `support_desk_id`, name, enabled, validated conditions (first-response or resolution target breached, ticket status, priority, and tags), `macro_id`, next evaluation timestamp, timestamps.
- **Relationships**: belongs to a desk and macro; has rule-application events.
- **Validation**: conditions use the allowlisted fields above and all populated conditions must match; macro must belong to the same desk; each ticket/rule/breach transition can apply at most once; system actions are attributed to the system actor. SLA state is `on_track` or `breached` for each target; due timestamps use continuous 24/7 time and indexed due-ticket scans run every minute.

### SupportDeskEvent

Append-only audit record for ticket and desk operations.

- **Fields**: `id`, `support_desk_id`, optional `ticket_id`, actor kind (`user`, `contact`, or `system`), optional `actor_user_id` or `actor_contact_id`, event type, structured details, created time.
- **Relationships**: belongs to a desk and optionally a ticket; actor references a Discourse user or portal contact where applicable.
- **Validation**: write in the same transaction as the state change; do not update or delete as part of ordinary lifecycle operations. Use `StaffActionLogger` as well for site-history entries on desk creation and agent/lead group changes.

### SupportDeskPortalAccessToken and SupportDeskPortalSession

One-time access credential and independent portal session.

- **Token fields**: `id`, `contact_id`, token digest, expires-at (30 minutes), consumed-at, created time.
- **Session fields**: `id`, `contact_id`, session-secret digest, expires-at (30 days), revoked-at, created/last-used timestamps.
- **Relationships**: each belongs to one contact.
- **Validation**: store only cryptographic digests; consume token atomically once; issue a session only after a valid token; rate-limit link requests; return the same outward response whether a contact has tickets or not. Session cookie is isolated to the portal path and never creates forum login state.

### SupportDeskSatisfactionResponse

One customer rating response for a ticket.

- **Fields**: `id`, `ticket_id`, `contact_id`, optional `attributed_agent_user_id` captured when the ticket is solved, rating (`good` or `bad`), optional comment, created/updated timestamps.
- **Relationships**: belongs to ticket and responding contact.
- **Validation**: responding contact must be the requester or active participant; deduplicate one response per contact/ticket and allow an authorized correction to update that response. Aggregate and expose per-agent results to leads only, attributing the rating to the agent responsible when the ticket was solved rather than a later assignee.

## State and ordering rules

1. Ticket numbers are allocated transactionally while locking the desk counter; the unique database constraint is the final safeguard against races. Deleting a ticket never decrements or reuses the counter.
2. Ticket conversion sorts source conversations by creation time and stable source ID before allocation. The source topic creator becomes the requester; other non-agent authors become participants; agent-authored posts retain their Discourse user author. Imported source posts are mapped once so retries do not duplicate messages, and source topics/posts remain available.
3. Public messages may set the first-response timestamp and update SLA state; internal notes never satisfy a public-response target.
4. Solving sets `solved_at` and queues one customer notification/transcript. Replies during the 14-day window reopen the ticket. A later reply creates a linked ticket. Auto-close changes an eligible solved ticket to closed after its configured interval.
5. SLA target timestamps use a continuous 24/7 clock and UTC; business-hour calendars are out of scope for v1. Every transition and macro action records the initiating user or system actor. SLA evaluation and outbound delivery are retried idempotently; external effects run after the database transaction commits.

## Index and query requirements

- Unique ticket reference by `(support_desk_id, number)` and unique active participant relation by `(ticket_id, contact_id)`.
- Index portal list relations by contact and descending ticket update/creation time; paginate 30 tickets without loading messages for the whole page.
- Index desk/status/assignee and SLA due-state columns for agent queues and scheduled scans.
- Keep requester-visible message queries scoped to `visibility = public`; don't fetch internal records and filter them only in the client.
- Resolve reference search within the authorized desk and never rely on the reference as an access token.
