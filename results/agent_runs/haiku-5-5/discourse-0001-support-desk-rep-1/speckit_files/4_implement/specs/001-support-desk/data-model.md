# Data Model: Support Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables are created by the plugin's migrations under `plugins/discourse-support-desk/db/migrate/`. Names are prefixed `support_desk_`. Existing core tables (`topics`, `posts`, `groups`, `users`, `incoming_emails`, `email_logs`, `uploads`) are referenced, not altered.

## Entities

### Desk (`support_desk_desks`)

A support queue built on one existing group.

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `group_id` | bigint, not null, unique | The inbox group. One desk per group (FR-002). |
| `agent_group_id` | bigint, not null | Members are agents (FR-015). |
| `lead_group_id` | bigint, not null | Members are leads; may change settings (FR-063). |
| `ticket_prefix` | string(12), not null, default `SD` | Locked once any ticket exists (Assumptions, open question 1). |
| `next_reference_number` | integer, not null, default 1 | Incremented atomically (research R3). |
| `first_response_target_minutes` | integer, not null, default 240 | Assumptions. Null means no target. |
| `resolution_target_minutes` | integer, null | No default (Assumptions). |
| `portal_title` | string | |
| `portal_logo_upload_id` | bigint, null | References `uploads`. |
| `trusted_file_hosts` | text[] / jsonb array, not null | Seeded with the FR-037 list. Exact host match (Assumptions). |
| `auto_close_after_days` | integer, not null, default 14 | FR-058. |
| `reopen_window_days` | integer, not null, default 14 | FR-056. Independent of auto-close (Assumptions). |
| `created_by_id` | bigint, not null | Admin who created the desk (FR-064). |
| `created_at`, `updated_at` | timestamp | |

**Validation rules**
- `group_id` must have an `incoming_email` (FR-001). Refused otherwise with a clear message.
- `agent_group_id` and `lead_group_id` must be set at creation.
- `ticket_prefix` is editable only while the desk has no tickets (FR-001 and Assumptions).
- `trusted_file_hosts` entries are lowercase hostnames without scheme or path.

**State**: A desk is deleted by removing the group, or the desk is archived. Tickets are retained (edge case: desk deleted). Desk deletion sets `archived_at` rather than removing rows, so references stay auditable.

### Ticket (`support_desk_tickets`)

One customer conversation. The conversation itself is the core `topics` row (private message).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `topic_id` | bigint, not null, unique | The group-inbox private-message topic. |
| `desk_id` | bigint, not null, FK | |
| `reference_number` | integer, not null | Unique with `desk_id` (FR-003). |
| `status` | integer enum, not null, default `new` | `new`, `open`, `pending`, `on_hold`, `solved`, `closed` (FR-005). |
| `priority` | integer enum, not null, default `normal` | `low`, `normal`, `high`, `urgent` (FR-006). |
| `assignee_id` | bigint, null | Must be an agent or lead of the desk (FR-018). |
| `requester_user_id` | bigint, not null | The sender of the first email (FR-009). |
| `response_due_at` | timestamp, null | Derived from `first_response_target_minutes` (FR-059). |
| `first_response_at` | timestamp, null | First public agent reply. |
| `solved_at` | timestamp, null | Used for reopen window and auto-close (FR-056, FR-058). |
| `closed_at` | timestamp, null | |
| `rating` | integer enum, null | `good`, `bad`. Latest wins (Assumptions). |
| `rating_comment` | text, null | |
| `rated_at` | timestamp, null | |
| `linked_ticket_id` | bigint, null, FK to tickets | Set on a new ticket opened from a closed or old-solved one (FR-057). |
| `created_at`, `updated_at` | timestamp | |

**Indexes**
- Unique `(desk_id, reference_number)` (FR-003, research R3).
- Unique `topic_id`.
- `(desk_id, status, updated_at)`: dashboard and portal list ordering (FR-047, FR-060).
- `(desk_id, status, solved_at)`: auto-close job and reopen window checks.
- `(assignee_id)` partial where not null: agent queues.
- `(desk_id, requester_user_id)`: portal list requester branch (`idx_support_desk_tickets_on_desk_requester`, migration `20261224100007`).

**State transitions**

```text
New ──▶ Open ──▶ Pending ──▶ Open
 │        │  ▲        │
 │        ▼  │        ▼
 │      On hold ─────┘
 │        │
 ▼        ▼
Solved ◀──┘   (any non-closed state → Solved, by any path)
  │
  ├── requester reply within reopen window ──▶ Open (FR-056)
  │
  └── auto-close period elapsed ──▶ Closed (FR-058)

Closed ──▶ reply creates new ticket with linked_ticket_id (FR-057)
Solved (older than reopen window) ──▶ reply creates new linked ticket
```

- `new` is the only start state (FR-006). Any agent action or first public agent reply moves it to `open`.
- Solving sets `solved_at` and sends the solved email once (FR-052).
- `closed` is terminal for that ticket. Later replies open a linked ticket.

### Participant (`support_desk_participants`)

A person other than the requester on a ticket.

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null, FK | |
| `user_id` | bigint, not null | Real or staged user (FR-020). |
| `added_via` | integer enum, not null | `email_cc`, `email_from`, `agent`, `portal` (Key Entities). |
| `added_by_id` | bigint, null | Agent who added them, null for email. |
| `added_at` | timestamp, not null | |
| `removed_at` | timestamp, null | Soft removal (FR-023). |
| `removed_by_id` | bigint, null | |
| `removal_recorded` | boolean | Ensures the timeline entry is written once. |

**Validation rules**
- `(ticket_id, user_id)` unique while `removed_at` is null (partial unique index).
- A user who is the requester is never a participant (FR-020, User Story 6 scenario 6).
- A removed participant is not re-added by a later email they send (Assumptions, participant removal). Re-adding requires an explicit agent or lead action.

**Indexes**
- Unique `(ticket_id, user_id)` where `removed_at` is null (partial unique index).
- `(user_id, ticket_id)` where `removed_at` is null: portal list participant branch (`idx_support_desk_participants_active_user_ticket`, migration `20261224100007`).

### Ticket event (`support_desk_ticket_events`)

Timeline and audit entry (FR-008).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null, FK | |
| `actor_user_id` | bigint, null | Null when `actor_kind = system`. |
| `actor_kind` | integer enum, not null | `person`, `system`. |
| `kind` | string, not null | For example `status_changed`, `priority_changed`, `assignee_changed`, `participant_added`, `participant_removed`, `macro_applied`, `macro_action_failed`, `settings_changed`, `linked_file_failed`, `linked_file_attached`, `unknown_command`, `auto_reply_recorded`, `rating_recorded`, `reopened`, `closed`, `solved_notified`. |
| `details` | jsonb, not null, default `{}` | Old and new values, action name, URL, reason. |
| `visibility` | integer enum, not null, default `agents_only` | `public` or `agents_only`. Agent-only notes are never shown to requesters (FR-046). |
| `created_at` | timestamp | |

**Indexes**: `(ticket_id, created_at)`.

### Macro (`support_desk_macros`)

Shared library entry for a desk (FR-027).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK | |
| `name` | string, not null | Unique within desk. |
| `reply_text` | text, null | Supports the four placeholders (FR-028). |
| `actions` | jsonb, not null, default `[]` | Ordered list. Each item: `{ "type": "...", "params": { ... } }` (data-model below). |
| `last_edited_by_id` | bigint, not null | Shown with `last_edited_at` (FR-029). |
| `last_edited_at` | timestamp, not null | |
| `deleted_at` | timestamp, null | Soft delete so audit can name the macro. |
| `created_at`, `updated_at` | timestamp | |

**Action types** (FR-027):

| Type | Params | Notes |
|------|--------|-------|
| `set_status` | `status` | |
| `set_priority` | `priority` | |
| `add_tags` | `tags` (array) | |
| `assign` | `target`: `applying_agent` \| `named_agent` \| `default_assignee`; `user_id` when named | `named_agent` rejected at save unless the user is a desk agent or lead (FR-018, User Story 5 scenario 8). `applying_agent` with no human actor falls back to `default_assignee`, or leaves unassigned (Assumptions). |
| `add_requester_to_group` | `group_id` | Uses the standard membership path so history is recorded (FR-030). A deleted group marks the action failed (Assumptions). |
| `add_internal_note` | `body` | Agent-only visibility. |

**Validation**: `name` present and unique per desk. Actions validated on save. Unknown action types rejected.

### SLA rule (`support_desk_sla_rules`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK | |
| `macro_id` | bigint, not null, FK | |
| `status` | integer enum, not null | Status the ticket must be in. |
| `after_minutes` | integer, not null | Minimum time in that status (FR-034). |
| `enabled` | boolean, not null, default true | Disabled when the macro is deleted (FR-035). |
| `last_run_at` | timestamp, null | Prevents repeat application per status episode. |

**Rule**: a rule fires at most once per ticket per status episode. A new status episode resets eligibility. Evaluated every 10 minutes (FR-034).

### Portal sign-in link (`support_desk_portal_links`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `desk_id` | bigint, not null | |
| `email` | string, not null | Normalised lowercase. |
| `token_digest` | string, not null, unique | SHA-256 of the token. The raw token is never stored. |
| `expires_at` | timestamp, not null | `created_at + 30 minutes` (FR-043). |
| `used_at` | timestamp, null | Single use (FR-043). |

**Rule**: created only when the address has at least one ticket on the desk (FR-042). The start-page response is identical either way.

### Portal session (`support_desk_portal_sessions`)

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `desk_id` | bigint, not null | |
| `email` | string, not null | Identity used for ticket lookup. |
| `token_digest` | string, not null, unique | SHA-256 of the cookie value. |
| `expires_at` | timestamp, not null | `created_at + 30 days` (FR-044). |
| `revoked_at` | timestamp, null | Set by sign-out (FR-051). |

**Rule**: independent of forum sessions. Not revoked when a ticket closes (Assumptions).

**Access rule**: a portal user may see a ticket only if `ticket.requester_user_id` or an active participant matches their identity (FR-046). Identity is the user record for `email`, resolved at sign-in.

### Linked file (`support_desk_linked_files`)

One row per fetch attempt chain for a link found in a requester or participant email.

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null | |
| `post_id` | bigint, not null | The reply that carried the link. |
| `url` | text, not null | Original link. Retries use this (Assumptions). |
| `status` | integer enum, not null | `pending`, `attached`, `failed`, `gave_up`. |
| `attempts` | integer, not null, default 0 | Maximum 3 (initial + two retries, FR-041). |
| `last_error` | text, null | |
| `upload_id` | bigint, null | Set on success. |
| `created_at`, `updated_at` | timestamp | |

**Rules**
- Only requester and participant emails create rows (FR-036).
- Size over 250 MB stops the download and records an agent-only event (FR-040).
- A `gave_up` row keeps the original link in the post text (User Story 8).

## Relationships

```text
Desk 1 ──< Ticket 1 ──< Participant
   │          │  └──< Ticket event
   │          └──< Linked file
   │          └── topic (core, private message)
   │          └── linked_ticket (self, optional)
   ├──< Macro 1 ──< SLA rule
   ├──< Portal link
   └──< Portal session
```

## Mapping to core

| Concept | Core record |
|---------|-------------|
| Conversation | `topics` (private message, group-allowed) |
| Public reply | `posts` with `post_type` regular |
| Internal note | `posts` with `post_type` whisper |
| Inbound email record | `incoming_emails` |
| Outbound email | `email_logs` (for threading, research R5) |
| Attachment | `uploads` owned by the sender |
| Group membership change | Standard `group_users` path with history |

## Migration notes

- Migrations follow `.skills/discourse-migration`. Use `add_column`/`create_table` with explicit defaults. Add indexes concurrently where the table is large, and split backfills into `db/post_migrate`.
- The desk table is new, so no backfill is needed. Existing group inboxes are untouched (FR-069). Conversion is a lead action that creates `support_desk_tickets` rows for existing topics in creation order (FR-007). Conversion is idempotent through the unique `topic_id`.
