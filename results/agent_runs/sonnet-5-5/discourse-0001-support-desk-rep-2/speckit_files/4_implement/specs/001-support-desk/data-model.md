# Data Model: Support Desk

Tables are plugin-owned, prefixed `support_desk_`. Types follow Rails/PostgreSQL; all timestamps `timestamptz`. Migrations follow `.skills/discourse-migration` (no destructive changes, indexes added in the same migration for new empty tables).

## support_desk_desks (Desk)
| Field | Notes |
|---|---|
| id | pk |
| group_id | unique FK groups; must have `incoming_email` (validated at create, FR-001) |
| agent_group_id, lead_group_id | FK groups; only site admins may set (FR-035) |
| prefix | string, default `SD`, `^[A-Z][A-Z0-9]{1,9}$`, immutable once tickets exist (FR-006) |
| next_number | bigint, default 1, atomically incremented (FR-002) |
| trusted_hosts | text[] defaulting to the shipped list (FR-024) |
| permitted_macro_group_ids | int[] admin-maintained (FR-020) |
| sla_policy | jsonb: per priority `first_response_minutes`, `resolution_minutes` |
| auto_close_days | int default 14 |
| portal_title, portal_logo_upload_id | |
| created_by_id, timestamps | |

## support_desk_approved_hosts
`desk_id`, `host`, `status` (`pending`/`approved`), `approved_by_id`, `approved_at`. Unique `(desk_id, host)`. Only consulted by this desk's file fetcher (story 7 sc. 7).

## support_desk_tickets (Ticket)
| Field | Notes |
|---|---|
| id, desk_id, number | unique `(desk_id, number)` |
| topic_id | unique FK topics (idempotent conversion) |
| requester_id | FK users (staged or real) |
| status | enum: new, open, pending, on_hold, solved, closed |
| priority | enum: low, normal, high, urgent; default normal |
| assignee_id | FK users; must be agent/lead of desk |
| sla_first_response_due_at, sla_resolution_due_at, first_responded_at | |
| solved_at, closed_at, solved_cycle (int default 0) | |
| related_ticket_id | FK self (reopen-after-14-days, subject-reference flag) |
| tags | via core topic tags |
Indexes: `(desk_id, status, updated_at)`, `(requester_id)`, `(assignee_id, status)`.
Reference string `PREFIX-number` is derived, never stored separately (single source of truth).

State transitions: new→open|pending|on_hold|solved; open↔pending↔on_hold; any→solved; solved→open (reply ≤14 days, FR-012); solved→closed (auto-close, FR-034); solved >14 days + reply ⇒ new ticket linked. Closed is terminal. Auto-replies/bounces never transition (FR-011).

## support_desk_participants (Participant)
`ticket_id`, `user_id`, `added_via` (`cc`,`agent`,`portal`), `added_by_id`, `added_at`, `removed_at`, `removed_by_id`. Also `notified_at` (set once the single "added" email is sent). Unique `(ticket_id, user_id)`; index `(user_id, ticket_id)` for portal lists. Active = `removed_at IS NULL`.

## support_desk_macros (Macro)
`desk_id`, `name` (unique per desk, case-insensitive), `reply_template` (text, nullable), `actions` jsonb ordered array of `{type, ...}` with types `set_status`, `set_priority`, `add_tags`, `assign` (`applier`|`user_id`), `add_requester_to_group` (`group_id`), `add_note` (`text`); `last_editor_id`, timestamps. Actions are schema-validated on save; group ids re-validated at apply.

## support_desk_macro_applications
`ticket_id`, `macro_id`, `application_key`, `actor_id` (nullable = system), `source` (`composer`,`email`,`api`,`sla_rule`), `result` jsonb per action. Unique `(ticket_id, application_key)` → idempotency (FR-022).

## support_desk_sla_rules / support_desk_sla_rule_firings
Rule: `desk_id`, `name`, `condition` jsonb (`status`, `for_minutes` or `sla_breached`), `macro_id`, `enabled`, position. Firing: unique `(sla_rule_id, ticket_id, period_key)` where `period_key` = ticket's last status-change id → fires once per qualifying period.

## support_desk_timeline_events (Timeline event, immutable)
`ticket_id` (nullable), `desk_id` (nullable; at least one of the two is required, so desk-setting and group changes can be recorded), `event_type`, `actor_id` (nullable ⇒ `system`), `actor_label` (`system` when null), `details` jsonb, `created_at` only. No update/delete in application code. **Never rendered to requesters/participants.**

## support_desk_post_meta
`post_id` unique, `ticket_id`, `kind` (`public`, `internal_note`, `agent_note`, `auto_reply`, `bounce`, `system`), `source_incoming_email_id`. This is the allow-list index: customer outputs select `kind = 'public'` posts only.

## support_desk_portal_sign_in_tokens
`email` (normalized), `token_digest` unique, `expires_at` (30 min), `consumed_at`, `ip_address`. Issuing a new token invalidates earlier ones for that email (set `consumed_at`).

## support_desk_portal_sessions
`user_id`, `email` (verified address, resolved to the person on every request), `token_digest` unique, `expires_at` (30 days), `last_seen_at`, `ip_address`, `user_agent`, `revoked_at`. Independent from `user_auth_tokens`.

## support_desk_linked_files
`ticket_id`, `post_id`, `url`, `host`, `status` (`pending`,`fetched`,`failed`,`blocked`,`pending_approval`), `reason`, `attempts`, `upload_id`, timestamps. Unique `(post_id, url)`.

## support_desk_ratings
`ticket_id`, `recipient_user_id`, `solved_cycle`, `token_digest` unique, `value` (`good`/`bad`, nullable until used), `comment` (≤1000, plain text), `rated_at`, `emailed_at` (the solved email for this recipient and cycle was sent). Unique `(ticket_id, recipient_user_id, solved_cycle)`.

## Relationships
Desk 1—* Ticket; Ticket 1—1 Topic; Ticket 1—* Participant, TimelineEvent, PostMeta, LinkedFile, Rating, MacroApplication; Desk 1—* Macro, SlaRule, ApprovedHost; User 1—* PortalSession.

## Validation rules (from requirements)
- One desk per group; group has `incoming_email` (FR-001). Prefix immutable with tickets (FR-006).
- Assignee must be an agent/lead of the desk; requester may not be removed.
- Macro group action target ∈ desk.permitted_macro_group_ids and not automatic/staff/TL (FR-020).
- Comment and note text stored as plain text/Markdown cooked by core; display always escaped.
