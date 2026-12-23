# Support Desk Data Model

This is the feature-level model design. Public conversation bodies and uploads remain in existing Discourse Topic, Post, and Upload records. Foreign keys below are conceptual; implementation migrations should follow Discourse conventions and enforce uniqueness in PostgreSQL.

## Desk

Represents one support operation.

- `id`
- `incoming_group_id`: required Group with a configured incoming email address
- `agent_group_id`: required Group whose members may work tickets
- `lead_group_id`: required Group whose members may configure and oversee the desk
- `ticket_prefix`: required, unique within the site; immutable after first ticket creation
- `next_reference_sequence`: monotonically increasing allocation counter
- `portal_title`, `portal_logo_upload_id`
- `trusted_file_hosts`: normalized host allowlist, initially seeded from FR-022
- `first_response_target_seconds`, `resolution_target_seconds`: elapsed 24/7 durations
- `automatic_closure_days`: defaults to 14 after solve
- timestamps and creator/updater actor references as needed for audit

Relationships: has many Tickets, Macros, SLA rules, TicketEvents, and SatisfactionResponses through tickets. References existing Groups and Upload.

Validation: all groups exist and satisfy group-role constraints; incoming group has an incoming email address; prefix and trusted hosts are valid; prefix cannot change after a ticket exists; counter is positive and only advances.

## Ticket

Desk lifecycle record mapped one-to-one to a Topic.

- `id`, `desk_id`, `topic_id` (unique)
- `reference_sequence` (unique with desk), formatted to customers from desk prefix and sequence
- `requester_user_id`; requester email is sourced from the user record and normalized for matching
- `assignee_user_id` (nullable)
- `status`: New, Open, Pending, On hold, Solved, Closed
- `priority`: Low, Normal, High, Urgent
- `tag_ids` or existing Topic tags as the authoritative representation
- `sla_due_at`, `first_public_response_at`, `solved_at`, `closed_at`
- `previous_ticket_id` for a later reply that creates a new ticket after the 14-day reopen window
- timestamps

Relationships: belongs to Desk, Topic, requester, optional assignee, and optional previous Ticket; has many TicketParticipants, InternalNotes, TicketEvents, and linked Uploads through Topic Posts or notes.

Validation/state rules: exactly one ticket per Topic; reference sequence never reused; status and priority are finite enums; only a public agent response updates `first_public_response_at`; internal notes do not; reply on or before the 14-day solve anniversary reopens the same ticket, and a later reply starts a linked ticket.

## TicketParticipant

An additional requester-side person who can receive public mail and use the portal.

- `id`, `ticket_id`
- `user_id` when represented by an existing or staged Discourse User
- normalized `email` and optional display name
- `added_at`, `added_by_user_id`
- `removed_at`, `removed_by_user_id`

Relationships: belongs to Ticket and optionally User. Enforce uniqueness for active normalized email per ticket. Removed records remain as history, but removal immediately revokes mail delivery and portal access. The requester is not duplicated as a participant.

## InternalNote

Staff-only content separate from Post storage.

- `id`, `ticket_id`, `author_user_id`
- `raw`/cooked content fields consistent with Discourse post rendering conventions
- attachment references using Upload records
- timestamps

Relationships: belongs to Ticket and author. Only agent/lead policy can read or create notes. Customer serializers, mailers, and portal queries must never load this association. Staff transcript rendering may include it.

## Macro and MacroAction

Shared desk response and ordered actions.

**Macro** fields: `id`, `desk_id`, `name`, optional response template, `created_by_user_id`, `last_editor_user_id`, timestamps.

**MacroAction** fields: `id`, `macro_id`, `position`, `action_type`, validated JSON payload.

Supported action types: set status, set priority, add tags, assign to applying agent, assign to named agent, add requester to a selected site group, add internal note. Action order is stable. Macro application produces a TicketEvent and invokes the same services regardless of source.

## SlaRule

Desk-owned condition and action for automated follow-up.

- `id`, `desk_id`, `name`, `enabled`
- condition data for ticket status/priority/tags and elapsed response/resolution target
- `macro_id` to apply when the rule matches
- timestamps and actor references

An evaluation marker or unique event key records each applied rule per ticket/condition window. Workers recheck rule, ticket state, and desk membership before applying actions.

## PortalCredential

Single-use sign-in request credential, independent of forum email tokens.

- `id`, `desk_id`, normalized `email`
- `token_digest` (never plaintext at rest)
- `expires_at` (30 minutes after issue), nullable `consumed_at`, `created_at`
- optional request metadata needed for throttling/abuse control

Redemption is atomic and single-use. Redemption creates a desk-only secure portal session, not a Discourse user session. Each ticket request rechecks that the email is the requester or an active participant.

## TicketEvent

Append-only, actor-attributed audit event.

- `id`, `desk_id`, `ticket_id` (nullable for desk configuration events)
- `actor_user_id` (nullable for automated actions, with explicit system actor type)
- `event_type`, `subject_type`, `subject_id`
- structured `details` JSON, `created_at`

Records desk creation and group changes, settings changes, ticket status and assignment changes, macro applications, and participant changes. Do not store raw portal tokens or unnecessary customer content in event details.

## SatisfactionResponse

Customer feedback attached to a solved ticket.

- `id`, `ticket_id`, `submitted_by_user_id` or verified portal email
- `rating`: Good or Bad
- optional comment
- `created_at`

One active response per ticket; reports aggregate rating by agent, desk, and period. Validate ticket is solved and submitter has current requester/participant access.

## Integrity and Indexes

- Unique `tickets(topic_id)` and `tickets(desk_id, reference_sequence)`.
- Unique active participant email per ticket; index `(ticket_id, removed_at)`.
- Index tickets by `(desk_id, status, updated_at)`, `(desk_id, sla_due_at)`, `(requester_user_id, updated_at)`, and assignee/status.
- Unique or otherwise idempotent `ticket_events` key for scheduled macro/SLA applications.
- Index portal credentials by `(desk_id, email, expires_at)` and unique token digest.
- Foreign keys and deletion behavior should preserve auditability and stable reference non-reuse; avoid cascading away issued reference history.
