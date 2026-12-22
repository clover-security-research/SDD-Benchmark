# Data Model: Support Desk

**Feature**: `001-support-desk` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

All tables belong to the plugin `plugins/discourse-support-desk` (migrations in `plugins/discourse-support-desk/db/migrate/`, generated with `bin/rails g plugin_migration … --plugin-name=discourse-support-desk`; follow `.skills/discourse-migration`). Models live in `DiscourseSupportDesk::` with `self.table_name` set explicitly. Timestamps (`created_at`, `updated_at`) are present on every table unless noted. Integer FKs use `bigint` where the referenced core column is `bigint` (`posts.id`, `uploads.id` follow core types).

Existing core entities reused unchanged: `topics` (the conversation, `archetype = private_message`), `posts`, `topic_allowed_users`, `topic_allowed_groups`, `users` (staged or real), `user_emails`, `groups`, `group_users`, `incoming_emails`, `email_logs`, `post_reply_keys`, `uploads`, `upload_references`, `assignments` (discourse-assign), `user_histories` (staff log), `group_histories`.

---

## Enumerations

| Enum | Values (stored as integer, `Enum` / `ActiveRecord::Enum`) |
|------|-------------------------------------|
| `TicketStatus` | `new: 0, open: 1, pending: 2, on_hold: 3, solved: 4, closed: 5` |
| `TicketPriority` | `low: 0, normal: 1, high: 2, urgent: 3` |
| `ParticipantSource` | `email_from: 0, email_cc: 1, agent: 2, portal: 3, conversion: 4` |
| `NoteKind` | `internal: 0` (written by an agent), `system: 1` (agent-only system note: unknown commands, skipped macro actions, download failures, held mail, staged-user cap) |
| `EventKind` | `created, status_changed, priority_changed, assignee_changed, tags_changed, participant_added, participant_removed, macro_applied, macro_action_applied, macro_action_skipped, note_added, held, held_released, held_discarded, file_captured, file_capture_failed, linked, auto_reply_recorded, rating_recorded, settings_changed, converted` |
| `TicketLinkKind` | `mentions: 0` (new ticket quoted another's reference), `follow_up_of: 1` (reply after close), `merged_into: 2` (reserved) |
| `HeldReason` | `auth_failed: 0, agent_unverified: 1` |
| `CaptureStatus` | `pending: 0, succeeded: 1, failed_transient: 2, failed_permanent: 3` |
| `Rating` | `bad: 0, good: 1` |

---

## Desk — `support_desk_desks`

| Column | Type | Constraints / notes |
|--------|------|---------------------|
| `id` | bigint PK | |
| `group_id` | integer | NOT NULL, FK groups, **unique** (one desk per group, FR-002). Agent group = this group. |
| `lead_group_id` | integer | NOT NULL, FK groups |
| `slug` | string(50) | NOT NULL, unique, `[a-z0-9-]`; portal URL segment (defaults from group name) |
| `ticket_prefix` | string(10) | NOT NULL, default `SD`, `/\A[A-Z][A-Z0-9]{0,9}\z/` (stored upper-case) |
| `last_ticket_number` | integer | NOT NULL default 0; incremented with `UPDATE … RETURNING` (R3) |
| `trusted_file_hosts` | string[] | NOT NULL, default FR-034 list; each entry lower-case hostname, no scheme/port/wildcard, max 100 entries |
| `sla_policy` | jsonb | NOT NULL, default `{first_response:{low:1440,normal:480,high:120,urgent:30}, resolution:{low:10080,normal:2880,high:1440,urgent:240}}` (minutes, positive ints ≤ 525600) |
| `auto_close_days` | integer | NOT NULL default 14, 1..365 (also the reopen window) |
| `portal_title` | string(100) | nullable (falls back to group full name) |
| `portal_logo_upload_id` | bigint | nullable FK uploads (via `UploadReference`) |
| `created_by_id` | integer | NOT NULL FK users |

**Validation**: group must have non-blank `incoming_email` (FR-002, US9-2); `lead_group_id` may equal `group_id`; neither may be an automatic group. `ticket_prefix` immutable once `last_ticket_number > 0` (FR-008, US9-5) — enforced in the update service **and** a model validation.
**Relationships**: has_many tickets, macros, sla_rules, grantable_groups, private_file_hosts, desk_events.
**Permissions**: create/delete and `group_id`/`lead_group_id`/grantable/private hosts — site admin only; `sla_policy`, `portal_*`, `trusted_file_hosts`, `auto_close_days` — lead or admin.

## Desk event — `support_desk_desk_events`

`id`, `desk_id` (FK, NOT NULL), `actor_id` (FK users, NOT NULL), `kind` (`settings_changed`, `converted`, `sla_rule_changed`, `macro_changed`), `details` jsonb (changed keys with before/after), `created_at`. Index `(desk_id, created_at)`.

## Grantable group — `support_desk_grantable_groups`

`id`, `desk_id` (FK cascade), `group_id` (FK groups cascade), `approved_by_id` (FK users), `created_at`. Unique `(desk_id, group_id)`.
**Validation**: group not `automatic`; not the agent/lead group of any desk; not a category moderation group (R13). Admin-only writes, staff-logged.

## Private file host — `support_desk_private_file_hosts`

`id`, `desk_id` (FK cascade), `host` string(253) lower-case exact hostname, `approved_by_id`, `created_at`. Unique `(desk_id, host)`. Admin-only writes, staff-logged (FR-036).

---

## Ticket — `support_desk_tickets`

| Column | Type | Constraints / notes |
|--------|------|---------------------|
| `id` | bigint PK | |
| `desk_id` | bigint | NOT NULL FK desks |
| `topic_id` | integer | NOT NULL FK topics, **unique** |
| `number` | integer | NOT NULL; unique `(desk_id, number)` |
| `requester_id` | integer | NOT NULL FK users |
| `status` | integer | NOT NULL default `new` |
| `status_changed_at` | datetime | NOT NULL (drives SLA rule "state started at") |
| `priority` | integer | NOT NULL default `normal` |
| `assignee_id` | integer | nullable FK users; mirror of assignment (R12); must be current agent |
| `sla_due_at` | datetime | nullable (R18) |
| `sla_breached_at` | datetime | nullable |
| `first_response_at` | datetime | nullable — first public agent reply |
| `last_customer_reply_at` | datetime | nullable |
| `solved_at` | datetime | nullable |
| `solve_cycle` | integer | NOT NULL default 0 — idempotency key for solved email |
| `solved_assignee_id` | integer | nullable — CSAT attribution |
| `closed_at` | datetime | nullable |

**Derived**: `reference = "#{desk.ticket_prefix}-#{number}"`.
**Indexes**: `(desk_id, status, updated_at)`, `(desk_id, assignee_id)`, `(requester_id)`, `(sla_due_at) WHERE status IN (new, open)`, `(status, solved_at) WHERE status = solved`.
**Lifecycle**: deleting the topic leaves the row (soft, hidden with topic) so numbers are never reused; lists join `topics` with `deleted_at IS NULL`.

### Status transitions

```text
new ──agent public reply──▶ open
new/open/pending/on_hold ──agent/macro/API/#status──▶ any of open, pending, on_hold, solved
open/pending/on_hold ──requester/participant reply──▶ open
solved ──requester/participant reply (within auto_close_days)──▶ open   (SLA restarts)
solved ──requester "Mark as solved"── (no-op)
any non-closed ──requester/participant portal "Mark as solved"──▶ solved
solved ──auto-close sweep (solved_at + auto_close_days)──▶ closed
closed ──any reply──▶ (unchanged; new ticket created with link follow_up_of)
```

- Agent public reply on `new` sets `open` unless the same action sets another status.
- Auto-replies/bounces never change status (FR-013).
- Entering `solved` sets `solved_at`, `solve_cycle += 1`, `solved_assignee_id`, enqueues the solved email once per cycle. Leaving `solved` clears `solved_at`.
- `closed` is terminal.

## Ticket link — `support_desk_ticket_links`

`id`, `ticket_id` (FK cascade), `linked_ticket_id` (FK cascade), `kind` (`TicketLinkKind`), `created_at`. Unique `(ticket_id, linked_ticket_id, kind)`. Both tickets on the same desk. Linking grants **no** access (FR-012).

## Participant — `support_desk_participants`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `ticket_id` | bigint | NOT NULL FK cascade |
| `user_id` | integer | NOT NULL FK users |
| `source` | integer | `ParticipantSource` |
| `added_by_id` | integer | nullable (the email sender, agent or portal user) |
| `removed_at` | datetime | nullable |
| `removed_by_id` | integer | nullable |
| `added_email_sent_at` | datetime | nullable — guarantees exactly one added-participant email (FR-021) |

Unique partial index `(ticket_id, user_id) WHERE removed_at IS NULL`; index `(user_id) WHERE removed_at IS NULL` (portal list).
**Invariants**: a current participant always has a `topic_allowed_users` row; removal deletes it in the same transaction. Requester is never a participant row. Agents/leads are never participants (FR-015, SC-005).

## Note — `support_desk_notes`

`id`, `ticket_id` (FK cascade, NOT NULL), `kind` (`NoteKind`), `user_id` (nullable — null for system notes), `raw` text (max 32 000 chars), `cooked` text, `data` jsonb (structured details for system notes, e.g. `{reason:"unknown_command", commands:["#frobnicate"]}`), `incoming_email_id` (nullable — note created from `#note` email), `created_at`, `updated_at`. Index `(ticket_id, created_at)`.
Upload references via `UploadReference` (`target_type = "DiscourseSupportDesk::Note"`) with uploads created `for_private_message`.
**Visibility**: desk agents, desk leads, site admins (FR-023). Never read by customer-facing code (R9).

## Ticket event (timeline) — `support_desk_ticket_events`

`id`, `ticket_id` (FK cascade), `actor_id` (nullable FK users), `sla_rule_id` (nullable — actor is an SLA rule), `kind` (`EventKind` string, max 50), `details` jsonb (e.g. `{from:"open", to:"pending"}`, `{macro_id:, macro_name:, via:"email"}`), `created_at`. Index `(ticket_id, created_at)`.
**Invariant**: exactly one of `actor_id` / `sla_rule_id` set, except system-originated events (auto-close sweep) where both null and `details.via = "auto_close"`.

## Held message — `support_desk_held_messages`

`id`, `desk_id` (FK), `ticket_id` (nullable FK — set when headers/reply key identified the ticket), `incoming_email_id` (FK, NOT NULL, unique), `claimed_user_id` (nullable — user resolved from From), `reason` (`HeldReason`), `resolved_at`, `resolved_by_id`, `resolution` (`released|discarded`), `created_at`. Index `(desk_id) WHERE resolved_at IS NULL`.
**Rules**: no side effects at hold time beyond one system note/desk badge; release goes through the non-agent inbound path with commands disabled (R8).

## Macro — `support_desk_macros`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `desk_id` | bigint | NOT NULL FK cascade |
| `name` | string(100) | NOT NULL; unique `(desk_id, lower(name))` — `#macro <name>` resolves case-insensitively |
| `reply_raw` | text | nullable, max 10 000 chars, placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, `{{ticket.subject}}` only (others rejected at validation) |
| `actions` | jsonb | NOT NULL default `[]`, max 20 items, schema below |
| `created_by_id` | integer | FK users |
| `last_edited_by_id` | integer | NOT NULL FK users (FR-027) |

**Action schema** (validated by the macro contract; unknown keys rejected):

```text
{ "type": "set_status",   "value": "open|pending|on_hold|solved" }
{ "type": "set_priority", "value": "low|normal|high|urgent" }
{ "type": "add_tags",     "tags": ["beta", ...] }                 # tag names, site tagging rules apply
{ "type": "assign",       "to": "applying_agent" | {"user_id": 123} }
{ "type": "add_requester_to_group", "group_id": 45 }              # must be in grantable list at save AND at apply time
{ "type": "add_note",     "raw": "text with placeholders" }
```

Order is significant and preserved. Deleting a macro sets `macro_id = NULL` and `broken_at` on referencing SLA rules.

## SLA rule — `support_desk_sla_rules`

`id`, `desk_id` (FK cascade), `name` string(100), `condition` jsonb, `macro_id` (nullable FK `ON DELETE SET NULL`), `enabled` boolean default true, `broken_at` datetime nullable, `created_by_id`, timestamps.
**Condition schema**: `{ "status": "pending|on_hold|solved|new|open", "for_minutes": 1..525600, "priority": optional [..] }` — qualifies when `ticket.status = status AND status_changed_at <= now - for_minutes`.

## SLA rule run — `support_desk_sla_rule_runs`

`id`, `sla_rule_id` (FK cascade), `ticket_id` (FK cascade), `state_started_at` datetime (copy of `ticket.status_changed_at`), `created_at`. **Unique** `(sla_rule_id, ticket_id, state_started_at)` — "at most once per qualifying state" (FR-032).

## File capture — `support_desk_file_captures`

`id`, `ticket_id` (FK cascade), `post_id` (FK posts cascade), `url` text (max 2000), `host` string, `status` (`CaptureStatus`), `attempts` integer default 0, `last_error` string(500), `upload_id` (nullable FK), `bytes` bigint nullable, timestamps. Unique `(post_id, url)`.
**Transitions**: `pending → succeeded | failed_transient | failed_permanent`; `failed_transient → pending` on retry (attempts ≤ 3 total: initial + 2 retries at +5 min, +30 min) → after the last attempt `failed_permanent`.

## Portal login token — `support_desk_portal_login_tokens`

`id`, `user_id` (FK cascade), `desk_id` (FK cascade), `token_hash` string(64) **unique** (SHA-256 hex; raw token never stored, FR-040), `expires_at` (created + 30 min), `used_at` nullable, `created_at`. Cleanup job deletes rows older than 1 day.

## Portal session — `support_desk_portal_sessions`

`id`, `user_id` (FK cascade), `token_hash` string(64) unique, `expires_at` (created + 30 days), `last_used_at`, `revoked_at` nullable, `client_ip` inet, `user_agent` string(300), `created_at`. Index `(user_id)`. Cleanup job deletes expired rows.
**Rule**: possession of a session never implies access; each request re-derives access (FR-044).

## Satisfaction rating — `support_desk_ratings`

`id`, `ticket_id` (FK cascade), `user_id` (FK — recipient who rated), `rating` (`Rating`), `comment` text (max 2000, nullable), `solve_cycle` integer, `assignee_id` (copy of `solved_assignee_id`), `rated_at`. **Unique** `(ticket_id, user_id)` — a later click updates (FR-050).

---

## Requirement → entity traceability

| FR | Entities |
|----|----------|
| FR-002, FR-008 | Desk |
| FR-003, FR-004, FR-005, FR-007 | Desk.last_ticket_number, Ticket |
| FR-010–FR-014 | Ticket, TicketLink, HeldMessage, TicketEvent(auto_reply_recorded) |
| FR-015–FR-019 | Note, TicketEvent, HeldMessage |
| FR-020–FR-022 | Participant (+ `topic_allowed_users`) |
| FR-023, FR-024 | Note (not a post) |
| FR-025–FR-032 | Macro, GrantableGroup, SlaRule, SlaRuleRun, TicketEvent |
| FR-033–FR-038 | Desk.trusted_file_hosts, PrivateFileHost, FileCapture |
| FR-039–FR-047 | PortalLoginToken, PortalSession, Participant, Desk.portal_* |
| FR-048–FR-052 | Ticket.solve_cycle/solved_at, Rating, TicketLink(follow_up_of) |
| FR-055 | TicketEvent, DeskEvent, `user_histories` |
| FR-057, FR-058 | Ticket SLA columns, Rating |
