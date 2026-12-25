# Data Model: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by plugin migrations in `plugins/discourse-support-desk/db/migrate/`. Each migration follows the `discourse-migration` skill. Tables are prefixed `support_desk_`. Entities reuse existing core tables where the spec says so: `topics` (the ticket conversation), `posts` (replies and internal notes), `users` and staged users, `groups` and `group_users`, `uploads`, `incoming_emails` and `email_logs` (reply header matching), `user_histories` (staff action log), and `discourse-assign`'s assignment rows.

## Entities

### Desk (`support_desk_desks`)

One desk is built on one existing group that has an incoming email address.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | bigint, not null, unique | The group that receives mail. Must have `groups.incoming_email` (FR-001). |
| `agent_group_id` | bigint, not null | Members are agents (FR-009). |
| `lead_group_id` | bigint, not null | Members are leads (FR-048). Also count as agents for note visibility (FR-017). |
| `prefix` | string(12), not null, default `'SD'` | Alphanumeric, validated. Immutable once any ticket exists (spec, Assumptions). |
| `next_number` | integer, not null, default 1 | Allocated under row lock. Never decremented (FR-002). |
| `portal_title` | string | Shown in the portal. |
| `logo_upload_id` | bigint, nullable | Portal logo. |
| `auto_close_days` | integer, not null, default 14 | Days a solved ticket waits before auto-close (FR-046). Min 1. |
| `sla_policy` | jsonb, not null, default `{}` | Free-form policy text and targets. The SLA rules themselves are in `support_desk_sla_rules`. |
| `created_by_id` | bigint, not null | Site admin who created the desk (FR-049). |
| `created_at`, `updated_at` | timestamps | |

Indexes: unique `(group_id)`.
Leads are also agents for permissions: a lead who is not in the agent group still has agent rights on the desk (FR-017, FR-048). Permission checks test both groups.

Validation:
- `group` must have `incoming_email` (FR-001; refused with a clear message otherwise, spec US9 scenario 2).
- `prefix` is refused for change once `support_desk_tickets` has any row for this desk (spec, Assumptions).

### Ticket (`support_desk_tickets`)

One customer conversation on a desk. The conversation itself is the `topics` row.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK `support_desk_desks` | |
| `topic_id` | bigint, not null, unique, FK `topics` | The conversation. |
| `number` | integer, not null | Reference number. Unique per desk. |
| `status` | string(16), not null, default `'new'` | One of `new`, `open`, `pending`, `on_hold`, `solved`, `closed` (FR-003). |
| `priority` | string(8), not null, default `'normal'` | One of `low`, `normal`, `high`, `urgent` (FR-003). |
| `requester_user_id` | bigint, not null | Staged user or real account (spec, Assumptions). |
| `sla_due_at` | timestamp, nullable | |
| `status_changed_at` | timestamp, not null | Used by SLA rules (`status held for N days`). |
| `solved_at` | timestamp, nullable | Starts the 14-day reopen window (FR-045). |
| `auto_close_at` | timestamp, nullable | Set when solved; cleared on reopen (FR-046). |
| `rating` | string(4), nullable | `good` or `bad` (FR-044). |
| `rating_comment` | text, nullable | |
| `rated_at` | timestamp, nullable | |
| `linked_ticket_id` | bigint, nullable, FK self | Set when a reply after the reopen window opens a new ticket (FR-045). |
| `created_at`, `updated_at` | timestamps | |

Indexes:
- unique `(desk_id, number)`
- `(desk_id, status)` for lists and SLA scans
- `(status, status_changed_at)` partial where `status IN ('pending','on_hold')` for SLA rule scans
- `(auto_close_at)` partial where `status = 'solved'` for auto-close scans

Invariants:
- `number` is assigned once, on create, and never changed (FR-002).
- `solved_at` is non-null exactly when `status IN ('solved','closed')` and the ticket was solved.
- A Solved ticket receives at most one solved email per solve (spec edge case).

Tags are the topic's existing tags, not a new table (spec FR-003).
Assignee is `discourse-assign`'s assignment on the topic, not a column here (research R7).

### Participant (`support_desk_participants`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null, FK | |
| `user_id` | bigint, not null, FK `users` | Staged user or real account. |
| `added_via` | string(16), not null | `copy`, `sender`, `agent`, `portal` (spec entity). |
| `added_by_user_id` | bigint, nullable | Null for `copy` and `sender` added by the system. |
| `removed_at` | timestamp, nullable | Soft removal (FR-016). A removed participant stops receiving ticket emails and loses portal access. |
| `created_at`, `updated_at` | timestamps | |

Indexes: unique `(ticket_id, user_id)`; `(user_id)` for the portal ticket list.

Rules:
- The requester is not stored here. It is `support_desk_tickets.requester_user_id`.
- An agent or lead is never a participant (FR-009, spec US6 scenario 2).
- Re-adding a removed participant clears `removed_at` rather than inserting a second row.

### Ticket event (`support_desk_events`)

Timeline entries (FR-051, FR-024).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null, FK | |
| `actor_user_id` | bigint, nullable | Null means `system` (SLA rules and auto-close). |
| `kind` | string(32), not null | `status_changed`, `priority_changed`, `assigned`, `tags_changed`, `macro_applied`, `participant_added`, `participant_removed`, `settings_changed`, `file_failed`, `command_ignored`, `reference_conflict`, `macro_needs_attention`, `rated`, `reopened`, `auto_closed`, `converted`. |
| `details` | jsonb, not null, default `{}` | For example `{from: "open", to: "solved"}`. |
| `created_at` | timestamp, not null | Each event keeps its own timestamp (spec edge case, concurrent emails). |

Index: `(ticket_id, created_at)`.

### Macro (`support_desk_macros`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK | Shared across the desk (FR-020). |
| `name` | string, not null | Unique per desk (case-insensitive). |
| `reply_text` | text, nullable | Supports `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, `{{ticket.subject}}` (FR-019). |
| `actions` | jsonb, not null, default `[]` | Ordered list, validated by `SupportDesk::Macros::ActionSchema`. Each entry is `{type, value}`. Types: `set_status`, `set_priority`, `add_tags`, `assign`, `add_requester_to_group`, `add_internal_note` (FR-019). |
| `last_edited_by_id` | bigint, not null | Shown in the UI (FR-020). Not required to be an active user (spec US4 scenario 4). |
| `created_at`, `updated_at` | timestamps | |

Constraints:
- `actions` is validated on write, including `group_id` existence and `assign` target membership in the agent group.
- A macro deleted while an SLA rule references it sets `support_desk_sla_rules.needs_attention` (spec edge case).

### SLA rule (`support_desk_sla_rules`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK | |
| `status` | string(16), not null | Condition: ticket held in this status (FR-026). |
| `days` | integer, not null | Min 1. |
| `macro_id` | bigint, nullable, FK `support_desk_macros` on delete set null | Null when the macro is deleted. |
| `needs_attention` | boolean, not null, default false | Set when the macro is deleted (spec edge case). |
| `created_at`, `updated_at` | timestamps | |

A rule fires at most once per ticket per status entry. The fired marker is kept in `support_desk_sla_firings (rule_id, ticket_id, status_changed_at)` unique, so a rule does not refire on every scheduler tick.

### Trusted file host (`support_desk_trusted_hosts`)

Shipped hosts (FR-028) are a constant in `lib/support_desk/trusted_hosts.rb`, not rows.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK | |
| `host` | string, not null | Lowercased hostname. |
| `allow_private` | boolean, not null, default true | Lead-added hosts may resolve to private addresses (FR-029). Redirect targets never get this (FR-030). |
| `added_by_user_id` | bigint, not null | |
| `created_at` | timestamp | |

Unique `(desk_id, host)`.

### Linked file (`support_desk_linked_files`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null, FK | |
| `post_id` | bigint, not null, FK `posts` | The reply that contained the link. |
| `source_url` | text, not null | The original link, kept in the post text (FR-027). |
| `upload_id` | bigint, nullable | Set on success. Owned by the email's sender (FR-033). |
| `status` | string(16), not null | `pending`, `attached`, `failed`, `refused`. |
| `attempts` | smallint, not null, default 0 | Max 3 (first attempt plus two retries, FR-031). |
| `failure_reason` | string | Recorded in the agent-only note. |
| `next_attempt_at` | timestamp, nullable | |
| `created_at`, `updated_at` | timestamps | |

Index: `(status, next_attempt_at)` for retry scans.

### Portal sign-in link (`support_desk_sign_in_links`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK | Portal is per desk (research R10). |
| `user_id` | bigint, not null, FK `users` | Staged user or real account. |
| `token_digest` | string(64), not null, unique | SHA-256 of the token. The token itself is never stored (spec entity). |
| `expires_at` | timestamp, not null | 30 minutes after issue (FR-035). |
| `consumed_at` | timestamp, nullable | Single use. Set on first successful use (spec edge case). |
| `created_at` | timestamp | |

Written only when the email has tickets (FR-034). The same response is returned in both cases.

### Portal session (`support_desk_portal_sessions`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null, FK | |
| `user_id` | bigint, not null, FK `users` | |
| `token_digest` | string(64), not null, unique | SHA-256 of the cookie token. |
| `expires_at` | timestamp, not null | 30 days (FR-035). |
| `created_at`, `last_seen_at` | timestamps | |

Independent of forum sessions (FR-036). A portal session never creates or reads a row in the forum's session table.

### Customer rating token

Not a table. The solved email's rating link carries a signed token (`ActiveSupport::MessageVerifier`, purpose `support_desk_rating`) that binds ticket ID and requester ID and expires with the reopen window (research R12). The rating is recorded on `support_desk_tickets.rating` on POST.

## Relationships

- `Desk` 1—* `Ticket`, `Macro`, `SLARule`, `TrustedHost`, `SignInLink`, `PortalSession`
- `Desk` 1—1 `Group` (`group_id`) and 1—1 agent and lead groups
- `Ticket` 1—1 `Topic`; 1—* `Participant`, `Event`, `LinkedFile`
- `Ticket` *—0..1 `Ticket` (`linked_ticket_id`) for reopen-after-window
- `Macro` 1—* `SLARule` (nullable)

## State transitions

Ticket status, with the actor and the recorded event:

```text
new ──agent/email/macro/API──▶ open | pending | on_hold | solved | closed
open ⇄ pending ⇄ on_hold
any (not solved) ──solve──▶ solved      (solved email sent once; sets solved_at, auto_close_at)
solved ──requester reply within 14 days──▶ open   (event: reopened)
solved ──requester reply after 14 days──▶ new ticket with linked_ticket_id = old one
solved ──auto_close_days elapsed──▶ closed       (event: auto_closed, actor system)
closed ──requester reply──▶ new ticket linked to closed one (spec edge case)
```

Status set by an automatic reply or bounce does not change the ticket (FR-013). The recorded post still lands on the ticket.

Priority is `low < normal < high < urgent`, but there is no ordering rule beyond that.

## Validation rules from requirements

| Rule | Source |
|---|---|
| Reference number unique per desk, never reused | FR-002 |
| Prefix immutable once a ticket exists | Spec, Assumptions |
| Only lead or site admin changes SLA, portal title or logo, trusted hosts, auto-close days | FR-048 |
| Only site admin creates a desk or sets its groups | FR-049 |
| Group changes and desk creation recorded in staff action log | FR-050 |
| Internal notes never reach email, portal or customer transcript | FR-018, SC-005 |
| Download max 250 MB, retries at 5 and 30 minutes | FR-027, FR-031 |
| Sign-in link single use, 30 minutes | FR-035 |
| Portal session 30 days | FR-035 |
| Staged-user cap per email (`maximum_staged_users_per_email`) | FR-014 |
