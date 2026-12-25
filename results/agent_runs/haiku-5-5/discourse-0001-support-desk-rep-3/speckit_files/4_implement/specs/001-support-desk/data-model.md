# Data Model: Support Desk

**Feature**: 001-support-desk | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

The model adds plugin tables beside existing core tables. A ticket is a private-message topic
from the group inbox, with a one-to-one extension row. Messages stay in core `posts`, so search,
notifications and history are shared (spec Key Entities, Ticket).

Table names use the plugin prefix `support_desk_`. Migrations follow `.skills/discourse-migration`
(in `plugins/discourse-support-desk/db/migrate`).

## Existing core records used

| Core record | Used for |
|---|---|
| `groups` (with `incoming_email`) | The desk is built on one group that has an incoming address (FR-001). |
| `topics` (private message, group inbox) | The conversation. A ticket is one such topic. |
| `topic_allowed_users` | Participant access and email delivery. Kept in sync with `support_desk_participants` (see below). |
| `posts` (`post_type` whisper for internal notes) | Messages. Notes are whisper posts on the ticket topic (research R4). |
| `users` (staged accounts) | Requesters and participants. Created through `Email::Receiver#find_or_create_user`. |
| `uploads` | Attachments, including fetched linked files. |
| `incoming_emails`, `email_logs` | Reply-header matching (research R2). |

## Entities

### SupportDeskDesk — `support_desk_desks`

One desk per group. Holds configuration and the numbering counter.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | bigint, unique, FK `groups` | The inbox group. Must have `incoming_email` at creation (FR-001, Acceptance 2). |
| `agent_group_id` | bigint, FK `groups`, not null | Agents. Membership decides who is an agent (Assumptions). |
| `lead_group_id` | bigint, FK `groups`, not null | Leads. Must differ from the agent group. |
| `ticket_prefix` | string(10), not null, default `SD` | Uppercase letters and digits, starting with a letter. Locked once any ticket exists (FR-006). |
| `portal_slug` | string(40), unique, not null | Portal URL segment, lowercase. Generated from the group name, editable by leads only while no ticket exists (same lock as the prefix). See contracts/portal-api.md. |
| `next_ticket_number` | integer, not null, default 1 | Incremented atomically; never decremented (FR-002). |
| `trusted_file_hosts` | text array, not null, default: shipped list | Initial value is the 11 hosts in FR-024. Lead-editable (FR-025). |
| `sla_policy` | jsonb, not null | Due hours per priority (research R10). Defaults Low 72, Normal 24, High 8, Urgent 4. |
| `auto_close_hours` | integer, not null, default 336 | Solved to Closed after 14 days (FR-039). |
| `portal_title` | string | Shown on portal pages. |
| `portal_logo_upload_id` | bigint, FK `uploads`, nullable | |
| `conversion_progress` | jsonb, nullable | Status of the bulk conversion of existing private messages (T151, research R3). Null when no conversion has run. |
| `created_by_id` | bigint, FK `users`, not null | Audit. |
| timestamps | | |

Validation rules:
- `group.incoming_email` must be present (FR-001).
- `ticket_prefix` is changeable only while `NOT EXISTS (support_desk_tickets WHERE desk_id = id)`
  (FR-006). Rejected with a clear error otherwise.
- Only site admins may set `group_id`, `agent_group_id`, or `lead_group_id` (FR-001, Access table).
- `trusted_file_hosts` entries are lowercase hostnames without scheme or path.
- `auto_close_hours` between 24 and 8760.

### SupportDeskTicket — `support_desk_tickets`

One row per customer conversation. Extends a private-message topic.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, FK, not null | |
| `topic_id` | bigint, unique, FK `topics`, not null | One ticket per topic. |
| `number` | integer, not null | Desk-sequential, starts at 1. Unique with `desk_id` (FR-002). |
| `status` | enum: `new`, `open`, `pending`, `on_hold`, `solved`, `closed` | FR-003. Starts as `new` (FR-005). |
| `priority` | enum: `low`, `normal`, `high`, `urgent` | Starts as `normal` (FR-005). |
| `assignee_id` | bigint, FK `users`, nullable | Must be an agent or lead. |
| `requester_id` | bigint, FK `users`, not null | Staged or existing account (Assumptions, Identity). |
| `sla_due_at` | timestamp, nullable | Derived from `sla_policy` (FR-040). |
| `solved_at` | timestamp, nullable | Set on move to solved. Drives the 14-day reopen window (FR-038) and auto-close (FR-039). |
| `closed_at` | timestamp, nullable | |
| `satisfaction_rating` | enum: `good`, `bad`, nullable | Latest rating replaces earlier (Assumptions). |
| `satisfaction_comment` | text, nullable | Max length set in the model. |
| `rated_at` | timestamp, nullable | |
| `rated_by_user_id` | bigint, FK `users`, nullable | Recipient who rated. |
| `previous_ticket_id` | bigint, FK `support_desk_tickets`, nullable | Set on a new ticket opened after solve or close (FR-038, US7 #5). |
| `last_agent_work_at` | timestamp, nullable | Recorded for SLA evaluation (FR-012). |
| timestamps | | |

Indexes:
- unique `(desk_id, number)`
- unique `(topic_id)`
- `(desk_id, status)` for lists and the sweep
- `(requester_id)` for the portal
- partial index on `sla_due_at` where status is not solved or closed

State transitions (decisions where the spec is silent are marked **D**):

| From | Event | To | Rule |
|---|---|---|---|
| (new) | inbound email, no match | `new` | FR-005, US1 #1. |
| `new` | agent public reply | `open` | **D**: first agent reply starts work. |
| any non-solved, non-closed | agent or `#status` change | chosen status | FR-003. |
| any non-solved, non-closed | `#status solved`, macro, agent, or portal "mark solved" | `solved` | Sets `solved_at`; sends solved notice (FR-035). |
| `pending`, `on_hold` | requester reply | `open` | **D**: customer reply re-opens active work. |
| `solved` | requester reply within 14 days of `solved_at` | `open` | FR-038. Reply is added to the ticket. |
| `solved` | requester reply after 14 days | (no change) | New ticket is created with `previous_ticket_id` (FR-038). |
| `solved` | `solved_at + auto_close_hours` elapsed, not reopened | `closed` | FR-039. The sweep rechecks status under row lock. |
| `closed` | requester reply, any time | (no change) | New ticket with `previous_ticket_id` (spec Assumptions). |
| any | auto-reply, out-of-office, bounce | (no change) | FR-010: recorded, status untouched. |

Validation rules:
- A `solved` ticket cannot have `assignee_id` changed without an event row (FR-041).
- `satisfaction_comment` is optional and bounded.

### SupportDeskParticipant — `support_desk_participants`

A person on a ticket other than the requester. Records how they were added.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id` | bigint, FK, not null | |
| `user_id` | bigint, FK `users`, not null | |
| `added_via` | enum: `cc`, `sender`, `agent`, `portal` | Spec Key Entities. |
| `added_by_user_id` | bigint, FK `users`, nullable | Set for agent or portal removal and addition. |
| `removed_at` | timestamp, nullable | Soft removal keeps audit history (FR-015). |
| `welcomed_at` | timestamp, nullable | Set when the one "You've been added" email is sent (FR-014). Prevents duplicates. |
| timestamps | | |

Indexes and rules:
- Partial unique index on `(ticket_id, user_id) WHERE removed_at IS NULL`.
- Agents, the requester, desk addresses, and the site's reply addresses are never participants
  (FR-013, Assumptions).
- Adding a row also adds the user to `topic_allowed_users`. Removing sets `removed_at` and removes
  the topic access. Past posts remain (FR-015, US6 #5).

### SupportDeskTicketEvent — `support_desk_ticket_events`

Timeline entry for a ticket. Append-only.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id` | bigint, FK, not null | |
| `actor_user_id` | bigint, FK `users`, nullable | Null when `actor_kind = system`. |
| `actor_kind` | enum: `user`, `system`, not null | FR-041. |
| `event_type` | string, not null | One of: `status_changed`, `priority_changed`, `assigned`, `tags_changed`, `macro_applied`, `participant_added`, `participant_removed`, `settings_changed`, `rating_recorded`, `reopened`, `auto_closed`, `unknown_command`, `linked_file_failed`, `linked_file_fetched`, `ticket_created`, `ticket_linked`. |
| `details` | jsonb, not null, default `{}` | Old and new values; command names; URL and reason for fetch failures (FR-026). |
| `created_at` | timestamp, not null | |

Rules:
- Unchanged status writes no `status_changed` event (spec Edge Case, macro).
- Events are shown in agent views only. Requesters never see them (FR-034).

### SupportDeskMacro — `support_desk_macros`

Shared, named reply template with ordered actions.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, FK, not null | |
| `name` | string(100), not null | Unique per desk. `#macro <name>` matches it. |
| `reply_text` | text, nullable | Placeholders: `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, `{{ticket.subject}}` (FR-018). Unknown placeholders are left as typed with a note (Assumptions). |
| `actions` | jsonb, not null, default `[]` | Ordered list. Each entry has `type` and its parameters. |
| `created_by_id` | bigint, FK `users`, not null | Informational. Does not gate execution (FR-022). |
| `last_edited_by_id` | bigint, FK `users`, not null | Shown in the UI (FR-019). |
| timestamps | | Last save wins (Assumptions). |

Action types (FR-018), with parameters:
- `set_status`: `status`
- `set_priority`: `priority`
- `add_tags`: `tags` (array)
- `assign`: `target` = `applying_agent` or a named agent `user_id`
- `add_requester_to_group`: `group_id` (must pass the picker filter, FR-020)
- `add_internal_note`: `body`

Validation: at least one of `reply_text` or `actions`; each action type must be known; the group
picker filter is applied on write and on apply, so a stale group cannot be used.

### SupportDeskLinkedFile — `support_desk_linked_files`

One row per link found in a requester or participant email on a trusted host (FR-023).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id`, `post_id` | bigint, FK | The reply the link came from. |
| `source_url` | text, not null | Kept on the reply (FR-023). |
| `status` | enum: `pending`, `fetched`, `failed`, `abandoned` | `abandoned` when the size limit is exceeded or retries end. |
| `attempts` | integer, not null, default 0 | Retries at +5 min and +30 min (FR-026). |
| `next_attempt_at` | timestamp, nullable | |
| `upload_id` | bigint, FK `uploads`, nullable | Set on success. |
| `last_error` | text, nullable | Reason recorded in the agent-only note (FR-026). |
| timestamps | | |

### SupportDeskPortalToken — `support_desk_portal_tokens`

Single-use sign-in link (FR-028).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, FK, not null | |
| `user_id` | bigint, FK `users`, not null | Requester or participant on at least one ticket. |
| `token_hash` | string, unique, not null | SHA-256 of the random token. Raw token is only in the email. |
| `expires_at` | timestamp, not null | Created + 30 minutes. |
| `consumed_at` | timestamp, nullable | Set on first use. Used for single-use check. |
| `created_at` | timestamp | |

### SupportDeskPortalSession — `support_desk_portal_sessions`

Portal session, separate from forum sessions (FR-032).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, FK, not null | |
| `user_id` | bigint, FK `users`, not null | |
| `token_hash` | string, unique, not null | Cookie holds the raw token. |
| `expires_at` | timestamp, not null | Created + 30 days. |
| `last_used_at` | timestamp | |

## Relationships

```text
Group (inbox) 1—1 SupportDeskDesk
SupportDeskDesk 1—* SupportDeskTicket
SupportDeskDesk 1—* SupportDeskMacro
SupportDeskDesk 1—* SupportDeskPortalToken / SupportDeskPortalSession
SupportDeskTicket 1—1 Topic (private message)
SupportDeskTicket *—1 User (requester)
SupportDeskTicket 1—* SupportDeskParticipant
SupportDeskTicket 1—* SupportDeskTicketEvent
SupportDeskTicket 1—* SupportDeskLinkedFile
SupportDeskTicket 0—1 SupportDeskTicket (previous_ticket_id)
Topic 1—* Post; notes are Posts with post_type whisper
```

## Derived values (not stored)

- **Reference**: `"#{desk.ticket_prefix}-#{ticket.number}"`, for example `SD-1042`. Used in subjects
  (`[SD-1042] ...`), the portal, lists, and search (FR-002).
- **Is locked**: a desk prefix is locked when any ticket exists (FR-006).
- **Agent work**: an agent public reply, or an agent email reply, updates `last_agent_work_at`.
  Internal notes do not count (FR-017).

## Access rules (summary)

Full table in spec.md "Access & Roles". Implemented as:
- `SupportDesk::Guardian` extensions for desk, ticket, note and macro reads and writes.
- Portal access is decided by `SupportDeskParticipant` (active rows) or `requester_id`, never by the
  forum session.
