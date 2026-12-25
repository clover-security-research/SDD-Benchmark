# Data Model: Support Desk

All tables are created by plugin migrations and prefixed `support_desk_`. Timestamps `created_at`/`updated_at` are on every table. IDs are bigint.

## support_desk_desks (Desk)
| Field | Notes |
|---|---|
| group_id | unique; group must have an incoming email (checked on create) |
| lead_group_id | required; may differ from group |
| prefix | default `SD`; `^[A-Z][A-Z0-9]{1,9}$`; immutable once any ticket exists (FR-006) |
| next_number | int, default 1; row-locked increment |
| auto_close_days | int, default 14, 1..365 |
| portal_title, portal_logo_upload_id | branding |
| sla_first_response_minutes, sla_resolution_minutes | nullable; 24/7 clock |
Relations: has many tickets, macros, sla_rules, trusted_hosts, grantable_groups, timeline events.

## support_desk_tickets (Ticket)
| Field | Notes |
|---|---|
| desk_id, topic_id | unique `topic_id`; unique `(desk_id, number)` |
| number | int, allocated from desk counter, never reused |
| status | enum: new, open, pending, on_hold, solved, closed |
| priority | enum: low, normal (default), high, urgent |
| assignee_id | nullable; must be in agent or lead group (validated) |
| requester_id | nullable on anonymize; placeholder shown |
| sla_due_at, first_response_at | indexed `sla_due_at` |
| solved_at, closed_at, solve_cycle | solve_cycle int, default 0 |
| linked_ticket_id | nullable previous ticket |
| pending_since / status_changed_at | for SLA rules |
Tags use core `topic_tags` on the topic.
**State transitions**: new→open (first agent response or agent change); any→pending/on_hold (agent/macro/command); any→solved (agent, command, macro, portal, SLA; increments `solve_cycle`); solved→open (requester reply ≤ 14 d); solved→closed (auto-close job); closed is terminal (new linked ticket on reply). Auto-reply/bounce never transitions.

## support_desk_participants (Participant)
`ticket_id`, `user_id` (may be staged), `added_by_user_id` nullable, `source` (cc|to|from|agent), `added_at`, `removed_at` nullable, `removed_by_id`. Unique active row per `(ticket_id, user_id)` (partial index where `removed_at IS NULL`); re-adding after removal creates a new row (US6-6). `added_email_sent_at` guards the "added" email to exactly once per addition.

## support_desk_internal_notes (Internal note)
`ticket_id`, `user_id` (author or system), `raw`, `cooked`, `source` (ui|email|macro|api|system), `visible` always agents; optional upload links. Never joined into any customer-facing query.

## support_desk_macros (Macro)
`desk_id`, `name` (unique per desk, case-insensitive), `reply_raw` nullable (placeholders `%{requester_name}`, `%{ticket_reference}`, `%{agent_name}`, `%{ticket_subject}`), `actions` (jsonb ordered list: `{type: set_status|set_priority|add_tags|assign|add_requester_to_group|add_note, ...}`), `last_edited_by_id` (nullable, FK nullified when user deleted), authorship has no authority.

## support_desk_sla_rules (SLA rule)
`desk_id`, `condition` jsonb (e.g. `{status: pending, for_days: 5}`), `macro_id`, `position`, `enabled`.

## support_desk_trusted_hosts (Linked-file host)
`desk_id`, `hostname` (lowercase, exact), `shipped` bool, `internal` bool (resolves to private network), `approval_status` (approved|pending), `approved_by_id`. Loopback/metadata addresses are never approvable. Shipped list per FR-029.

## support_desk_grantable_groups
`desk_id`, `group_id`; validation rejects automatic and staff-conferring groups (checked at write and at macro apply).

## support_desk_portal_login_tokens
`token_digest` (unique), `email_normalized`, `expires_at` (+30 min), `consumed_at`, `requested_ip`. Raw token only in the email.

## support_desk_portal_sessions
`token_digest` (unique), `user_id` (staged or real, the person), `expires_at` (+30 d), `revoked_at`, `last_seen_at`. Separate from forum `UserAuthToken`.

## support_desk_timeline_events
`desk_id`, `ticket_id` nullable, `actor_id` nullable, `actor_type` (user|system|portal_user), `kind`, `details` jsonb, indexed `(ticket_id, created_at)`.

## support_desk_linked_files
`ticket_id`, `post_id`, `url`, `host`, `upload_id` nullable, `status` (pending|fetched|failed), `attempts`, `last_error`.

## support_desk_solved_notifications
`ticket_id`, `solve_cycle`, `sent_at`; unique `(ticket_id, solve_cycle)` guarantees exactly one solved email per solve.

## support_desk_ratings
`ticket_id`, `token_digest` (unique), `recipient_user_id`, `score` (good|bad), `comment` (≤1000), `rated_at` null until confirmed; rating once per token. Rows are created when the solved email is issued.

## Validation summary
Prefix immutability; assignee membership; macro name uniqueness; grantable-group safety; trusted host lowercase/exact; one desk per group; internal-host approval gating; comments/lengths bounded server-side.
