# Data Model: Support Desk

All tables are prefixed `support_desk_`. Foreign keys and indexes are listed; migration details follow the repo migration skill at implementation.

## desks
`id`, `group_id` (unique FK, incoming-email group), `agent_group_id`, `lead_group_id`, `prefix` (default `SD`, `[A-Z0-9]{1,10}`), `next_number` (int, default 1), `portal_title`, `portal_logo_upload_id`, `auto_close_days` (default 14), `system_author_user_id` (nullable), `sla_policy` (jsonb: first-response and resolution targets), timestamps.
- Rules: one desk per group; `prefix` immutable once any ticket exists (FR-004); agent/lead group changes admin-only and staff-logged.

## tickets
`id`, `desk_id`, `topic_id` (unique), `number`, `status` (enum: new, open, pending, on_hold, solved, closed), `priority` (low, normal, high, urgent), `requester_user_id`, `sla_due_at`, `first_agent_reply_at`, `status_changed_at`, `solved_at`, `previous_ticket_id` (nullable), `related_ticket_id` (agent-only link), timestamps.
- Unique `(desk_id, number)`; index `(desk_id, status, status_changed_at)`, `(requester_user_id)`.
- Transitions: new→open|pending|on_hold|solved; open↔pending↔on_hold; →solved; solved→open (requester reply ≤14 days) ; solved→closed (auto, N days); closed is terminal (later reply opens a new linked ticket). Auto-replies/bounces never transition.

## participants
`id`, `ticket_id`, `user_id`, `added_via` (cc, to, manual), `added_by_user_id`, `welcome_sent_at`, `removed_at`, timestamps. Unique `(ticket_id, user_id)`. Removal sets `removed_at` and ends portal/email access.

## macros
`id`, `desk_id`, `name` (unique per desk, case-insensitive), `reply_text`, `actions` (jsonb ordered list: `{type, ...args}` for set_status, set_priority, add_tags, assign, add_requester_to_group, add_internal_note), `has_group_action` (bool, derived, indexed), `last_edited_by_user_id`, timestamps.
- Rules: `add_requester_to_group` creatable/editable only by lead/admin (FR-019); `group_id` validated against allowlist at save **and at apply**; placeholders limited to the four in FR-018.

## macro_group_allowlist_entries
`id`, `desk_id`, `group_id`, `created_by_user_id`. Unique `(desk_id, group_id)`. Admin-only writes; rejects automatic, staff and admin/moderator-privilege groups.

## sla_rules
`id`, `desk_id`, `condition` (jsonb: `time_in_status` or `time_to_first_response`, threshold), `macro_id`, `position`, `enabled`.

## trusted_hosts
`id`, `desk_id`, `host` (lowercased, unique per desk), `internal` (bool: resolves privately), `approved_by_user_id` (admin, required before an `internal` host is usable), `approved_at`, `added_by_user_id`. Seeded with the eleven shipped hosts per desk.

## portal_login_tokens
`id`, `email` , `token_digest` (unique), `expires_at` (30 min), `consumed_at`, `ip_address`. Raw token never stored.

## portal_sessions
`id`, `session_digest` (unique), `user_id` (staged or real, used only for ticket data), `expires_at` (30 days), `revoked_at`.

## ticket_events
`id`, `ticket_id`, `kind` (status_changed, assigned, macro_applied, macro_action_result, participant_added/removed, setting_changed, host_changed, allowlist_changed, note_added, rating, linked_file_failed, …), `actor_user_id` (nullable), `actor_kind` (user, sla_rule, email_agent), `details` (jsonb), `created_at`. Agent-only; never rendered in the portal.

## linked_files
`id`, `ticket_id`, `post_id`, `source_url`, `upload_id` (nullable), `status` (pending, done, failed), `attempts`, `last_error`, `next_attempt_at`.

## csat_ratings
`id`, `ticket_id`, `user_id` (recipient), `rating` (good, bad), `comment`, timestamps. Unique `(ticket_id, user_id)` (later clicks update). Individual rows visible to lead/admin only.

## Entity relationships
Desk 1—N Ticket; Ticket 1—1 Topic; Ticket 1—N Participant, TicketEvent, LinkedFile, CsatRating; Desk 1—N Macro, SlaRule, TrustedHost, AllowlistEntry; SlaRule N—1 Macro.

## Visibility invariant
Customer-visible content = posts of type regular on the ticket topic (+ their uploads). Notes (whispers) and agent-only system notes are excluded by construction in the single `public_replies` scope; all customer outputs must use it.
