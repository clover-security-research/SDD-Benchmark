# Support Desk Data Model

Support Desk owns ticket workflow and external-customer access while reusing Discourse's group conversation (`Topic`) and public reply (`Post`) records. Internal notes use a separate model and are never represented as ordinary posts.

## Entities

### Desk (`SupportDesk::Desk`)

- **Fields**: `id`, `group_id`, `lead_group_id`, `ticket_prefix`, `next_ticket_number`, `first_response_target_hours`, `resolution_target_hours`, `portal_title`, `portal_logo_upload_id`, `trusted_hosts` (normalized host list), `auto_close_days`, timestamps.
- **Relationships**: belongs to one existing `Group` with an incoming email address; belongs to one selected lead `Group`; has many tickets, macros, service rules, and events.
- **Validation and indexes**:
  - `group_id` is unique so one incoming group address maps to at most one desk.
  - Both groups must exist; the incoming group must have an incoming address.
  - Host entries must be normalized hostnames without scheme, path, userinfo, or port; initialize from the launch allowlist in FR-024.
  - Prefix changes affect only references created after the change; existing ticket references are immutable.
  - `auto_close_days` defaults to 14; service target durations are optional elapsed-hour values.
- **State**: Available only when the site setting is enabled. Admin create/delete and role-group changes are recorded in the event history.

### Ticket (`SupportDesk::Ticket`)

- **Fields**: `id`, `desk_id`, `topic_id`, `number`, `reference_prefix`, `reference`, `requester_id`, `assignee_id`, `status`, `priority`, `first_response_due_at`, `first_responded_at`, `resolution_due_at`, `solved_at`, `closed_at`, `reopens_ticket_id` (optional), timestamps.
- **Relationships**: belongs to one desk and one group private-message `Topic`; belongs to a requester `User`; optionally belongs to an assignee `User`; has many participants, public `Post` records through its topic, internal notes, ticket events, service-rule executions, and optional satisfaction response.
- **Validation and indexes**:
  - `topic_id` unique; `(desk_id, number)` unique; `reference` unique within a desk.
  - Allocate `number` under a row lock on the desk and increment `next_ticket_number` in the same transaction. Never recycle numbers, including after deletion.
  - Store rendered `reference_prefix` and `reference` on creation so a desk prefix change cannot alter a ticket's identity.
  - Only desk agents/leads and site admins can load the staff topic. Portal users receive access only through the separate portal controller and current requester/participant relationship.
- **Status values**: `new`, `open`, `pending`, `on_hold`, `solved`, `closed`.
- **Priority values**: `low`, `normal`, `high`, `urgent`; new tickets default to `new` and `normal`.
- **State transitions**: New inbound tickets start New. Agent reply/action can move tickets among active states or solve them. Requester solve marks Solved. A requester reply within 14 days after `solved_at` reopens the same ticket; a later reply creates a new ticket linked by `reopens_ticket_id`. Auto-close moves Solved to Closed after the desk's configured interval. Closed tickets stay in portal history.

### Ticket participant (`SupportDesk::TicketParticipant`)

- **Fields**: `id`, `ticket_id`, `user_id`, `normalized_email`, `added_by_user_id`, `removed_by_user_id`, `added_at`, `removed_at`.
- **Relationships**: belongs to one ticket and one staged or registered `User`; optionally references the actor who added/removed it.
- **Validation and indexes**: unique active `(ticket_id, user_id)`; index normalized email and ticket/current state for portal authorization and notification fanout. Normalize email with the same identity rules used by Discourse.
- **State**: Active while `removed_at` is null. Removal is soft so the event remains auditable. A removed participant loses portal access and future notification delivery unless independently the requester or authorized staff.

### Internal note (`SupportDesk::Note`)

- **Fields**: `id`, `ticket_id`, `author_id`, `raw`, `cooked`, timestamps.
- **Relationships**: belongs to one ticket and author `User`.
- **Validation**: non-empty body; author must be an agent, lead, or authorized integration identity acting with staff permission.
- **Visibility**: loaded only by staff ticket serializers and authorized agent transcript export. Never included in portal responses, outbound customer mail, attachment authorization, search results for requesters, or customer PDF transcripts.

### Ticket event (`SupportDesk::TicketEvent`)

- **Fields**: `id`, `desk_id`, `ticket_id` (nullable for desk-level changes), `actor_user_id` (nullable for system actions), `actor_type` (`user`/`system`), `event_type`, `details` (structured JSON), `created_at`.
- **Relationships**: belongs to a desk and optionally a ticket and user actor.
- **Events**: ticket status and priority changes, assignment, macro application, participant add/remove, lead setting changes, group membership changes initiated by a macro, desk creation, and agent/lead group changes.
- **Validation**: event type is from a defined list; details contain identifiers and before/after values only, not message bodies or credentials.

### Macro (`SupportDesk::Macro`) and action (`SupportDesk::MacroAction`)

- **Macro fields**: `id`, `desk_id`, `name`, optional `reply_template`, `created_by_id`, `last_editor_id`, timestamps.
- **Action fields**: `id`, `macro_id`, `position`, `action_type`, `configuration` (validated JSON), timestamps.
- **Relationships**: a macro belongs to one desk, has ordered actions, and references the last editor. Actions may reference existing users/groups/tags by ID or stable key.
- **Validation**: unique macro name per desk; supported placeholders are requester name, ticket reference, agent name, and ticket subject. Action types are status, priority, tag addition, assignee, requester group membership, and internal note. Validate selected group and assignee permissions at save and application time.
- **Application behavior**: `SupportDesk::ApplyMacro` substitutes reply text, applies configured actions in stored order, creates at most one public reply, records any internal note separately, and records the invoking actor/source in the ticket event.

### Service rule (`SupportDesk::ServiceRule`)

- **Fields**: `id`, `desk_id`, `macro_id`, `name`, `enabled`, `condition_type`, `condition_configuration`, timestamps.
- **Relationships**: belongs to a desk and macro; has rule execution records.
- **V1 condition**: a ticket has remained in a configured status for a configured elapsed duration. Use 24/7 elapsed time; do not create business-hour calendars.
- **Validation**: rule and macro must belong to the same desk; duration is positive; condition status is supported.

### Service rule execution (`SupportDesk::RuleExecution`)

- **Fields**: `id`, `service_rule_id`, `ticket_id`, `condition_started_at`, `executed_at`, `outcome`.
- **Relationships**: belongs to one rule and ticket.
- **Validation/indexes**: unique `(service_rule_id, ticket_id, condition_started_at)` for idempotency. Recheck rule enabled state and ticket status under a lock before execution. Record autonomous actor as system.

### Portal sign-in token (`SupportDesk::PortalToken`)

- **Fields**: `id`, `normalized_email`, `token_digest`, `expires_at`, `used_at`, `created_at`.
- **Relationships**: email identity is resolved against current ticket requester/participant relationships when used; token is not a forum user credential.
- **Validation**: 30-minute expiry; atomic single-use consume; store only a cryptographic digest. Link requests return the same public response whether or not eligible tickets exist.
- **Abuse controls**: rate-limit by normalized email and IP; send only when the email currently has at least one ticket relationship.

### Portal session (`SupportDesk::PortalSession`)

- **Fields**: `id`, `normalized_email`, `session_digest`, `expires_at`, `revoked_at`, `created_at`, `last_used_at`.
- **Validation**: 30-day expiry; separate secure, HttpOnly, SameSite cookie; revocation/expiry checked on every request. It must not set or refresh Discourse's forum session.
- **Authorization**: each request rechecks current ticket requester/participant relationships; session membership does not snapshot ticket IDs.

### Satisfaction token (`SupportDesk::SatisfactionToken`)

- **Fields**: `id`, `ticket_id`, `normalized_email`, `token_digest`, `expires_at`, `used_at`, `created_at`.
- **Relationships**: belongs to one solved ticket and is issued to a current requester or participant in the solved notification.
- **Validation**: expires 30 days after solve and can be consumed once; store only a cryptographic digest. Recheck that the email remains the requester or a current participant when the token is used.

### Satisfaction response (`SupportDesk::SatisfactionResponse`)

- **Fields**: `id`, `ticket_id`, `rating` (`good`/`bad`), optional `comment`, `respondent_email`, `rated_at`.
- **Relationships**: one response per ticket, attached to a solved ticket; accepted using a SatisfactionToken.
- **Authorization**: respondent must be the current requester or participant through a solve-notification rating token. Individual rating/comment and identifiable agent-level reporting are visible only to leads and site admins; aggregate queue metrics may be visible to agents.
- **Privacy**: customer content is not included in the public transcript or portal access response unless requested through the rating flow.

## Existing Discourse Records Used

- **Group**: owns the incoming address and is the desk's agent group; selected lead group provides lead permissions.
- **Topic**: represents the group private-message conversation linked one-to-one to the ticket. Desk customer identities must not gain topic membership solely by using portal access.
- **Post**: represents public replies, retaining existing rendering, attachment, and email Message-ID behavior.
- **User/UserEmail**: resolves primary and secondary email identity and represents unknown inbound senders with existing staged users.
- **IncomingEmail**: remains the raw inbound-mail/idempotency record and continues to reference the processed topic/post.
- **Upload**: stores successfully retrieved linked files through existing Discourse attachment processing.

## Relationship Summary

```text
Desk 1 ── * Ticket 1 ── 1 Topic 1 ── * public Posts
  │          │
  │          ├── * Participants ── 1 User
  │          ├── * Internal Notes ── 1 User (author)
  │          ├── * Ticket Events ── 0..1 User (actor)
  │          └── 0..1 Satisfaction Response
  ├── * Macros 1 ── * Ordered Macro Actions
  └── * Service Rules 1 ── * Rule Executions ── 1 Ticket

Portal Token ── normalized email ──> current requester/participant relations
Portal Session ── normalized email ──> current requester/participant relations
Satisfaction Token ── normalized email ──> current requester/participant relations
```
