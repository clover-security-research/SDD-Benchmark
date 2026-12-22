# Data Model: Support Desk

**Feature**: `001-support-desk` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables live in the plugin (`plugins/discourse-support-desk/db/migrate`) and are prefixed `support_desk_`. Models are namespaced `DiscourseSupportDesk::*`, with `self.table_name` set explicitly. Load `.skills/discourse-migration` before writing migrations. The design reuses core records wherever the spec builds on existing group inbox capabilities:

| Spec entity | Storage |
|---|---|
| Desk | `support_desk_desks` (+ `support_desk_grantable_groups`, `support_desk_sla_targets`) |
| Ticket | core `topics` (group private message) + `support_desk_tickets` (1:1) |
| Public reply | core `posts` with `post_type = regular` |
| Internal note / agent-only system note | core `posts` with `post_type = whisper` (visibility per desk, see research R5) |
| Participant | `support_desk_participants`, mirrored in core `topic_allowed_users` |
| Requester | core `users` (often `staged`) referenced by `support_desk_tickets.requester_id`, also the PM's `topic_allowed_users` |
| Macro | `support_desk_macros` |
| SLA rule | `support_desk_sla_rules` + `support_desk_sla_rule_applications` |
| Portal sign-in link | `support_desk_portal_sign_in_tokens` |
| Portal session | `support_desk_portal_sessions` |
| Ticket event / desk timeline | `support_desk_events` |
| Held email (FR-012) | `support_desk_held_emails` (refs core `incoming_emails`) |
| Linked-file fetch | `support_desk_file_fetches` (refs core `uploads`, `posts`) |
| Staff action log | core `user_histories` via `StaffActionLogger#log_custom` |
| Group history | core `group_histories` via `GroupActionLogger` |

---

## Enumerations

Use integer enums (`enum :status, {...}`) with explicit values. Never reorder them.

| Enum | Values |
|---|---|
| `Ticket.status` | `new: 1, open: 2, pending: 3, on_hold: 4, solved: 5, closed: 6` |
| `Ticket.priority` | `low: 1, normal: 2, high: 3, urgent: 4` (default `normal`) |
| `Ticket.csat_rating` | `good: 1, bad: 2` (nullable) |
| `Participant.added_via` | `email_from: 1, email_to: 2, email_cc: 3, agent: 4, portal: 5, conversion: 6` |
| `Event.kind` | `created: 1, status_changed: 2, priority_changed: 3, assignee_changed: 4, participant_added: 5, participant_removed: 6, macro_applied: 7, macro_action_failed: 8, note_added: 9, reopened: 10, linked: 11, csat_recorded: 12, file_fetched: 13, file_fetch_failed: 14, held_email: 15, desk_settings_changed: 16, sla_breached: 17, converted: 18` |
| `FileFetch.status` | `pending: 1, succeeded: 2, failed_temporary: 3, failed_permanent: 4` |
| `HeldEmail.state` | `held: 1, released: 2, discarded: 3` |

---

## support_desk_desks — **Desk**

| Column | Type | Constraints / notes |
|---|---|---|
| id | bigserial | PK |
| group_id | integer | NOT NULL, FK `groups`, **unique**. This is the agent group, which owns the inbox (FR-001) |
| lead_group_id | integer | NOT NULL, FK `groups` |
| prefix | string(6) | NOT NULL, `^[A-Z]{2,6}$` (stored upper-case), **unique index on `lower(prefix)`** (FR-001) |
| last_ticket_number | bigint | NOT NULL, default 0. Atomic `UPDATE … RETURNING` (research R8) |
| trusted_file_hosts | string[] | NOT NULL, default = FR-027 list, editable by leads (FR-028) |
| internal_file_hosts | string[] | NOT NULL, default `{}`, **site admin only** (FR-029) |
| auto_close_days | integer | NOT NULL, default 14, 1..365 (FR-041) |
| portal_title | string(100) | nullable |
| portal_logo_upload_id | integer | nullable, FK `uploads` |
| created_by_id | integer | NOT NULL, FK `users` |
| created_at / updated_at | timestamp | |

**Validation**
- `group.incoming_email` must be present when the desk is created (FR-001).
- `prefix` is immutable once `support_desk_tickets` has any row for the desk, including soft-deleted ones (FR-006). Enforce this in the `Desk::UpdateSettings` service and with a model validation.
- Hosts are normalised to lower-case hostnames without a scheme, path or port. They must be valid hostnames, at most 100 per list and at most 253 characters each.
- `lead_group_id` and `group_id` must not be automatic groups.

**Relationships**: `belongs_to :group`, `belongs_to :lead_group`; `has_many :tickets, :macros, :sla_rules, :sla_targets, :grantable_groups, :events, :held_emails`.

## support_desk_grantable_groups — desk's admin-approved grantable groups (FR-022)

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| desk_id | bigint | FK, NOT NULL |
| group_id | integer | FK `groups`, NOT NULL; unique `(desk_id, group_id)` |
| created_by_id | integer | site admin |
| created_at | timestamp | |

**Validation**: `group.automatic == false` and `group.id` not in `Group::AUTO_GROUPS.values`. Only site admins may create or destroy rows. Applying a macro re-checks both conditions **and** that the row still exists.

## support_desk_sla_targets (FR-042)

| Column | Type | Notes |
|---|---|---|
| desk_id | bigint | FK |
| priority | integer | `Ticket.priority`; unique `(desk_id, priority)` |
| first_response_minutes | integer | nullable (nullable = no target), > 0 |
| next_response_minutes | integer | nullable, > 0 |

Seeded defaults for new desks: Urgent 60/120, High 240/480, Normal 480/1440, Low 1440/2880 (minutes). Leads can edit them.

---

## support_desk_tickets — **Ticket**

| Column | Type | Constraints / notes |
|---|---|---|
| id | bigserial | PK |
| desk_id | bigint | NOT NULL, FK |
| topic_id | integer | NOT NULL, FK `topics`, **unique**. The group private message (`archetype = private_message`, allowed group = desk group) |
| number | bigint | NOT NULL; **unique `(desk_id, number)`** |
| requester_id | integer | NOT NULL, FK `users` |
| status | integer | NOT NULL, default `new` |
| priority | integer | NOT NULL, default `normal` |
| assignee_id | integer | nullable, FK `users`. Must be an agent of the desk at assignment time (FR-025) |
| status_changed_at | timestamp | NOT NULL. Starts SLA rule periods (R18) |
| first_response_at | timestamp | nullable |
| last_customer_reply_at | timestamp | nullable |
| last_agent_reply_at | timestamp | nullable |
| sla_due_at | timestamp | nullable (R18) |
| sla_breached_at | timestamp | nullable |
| solved_at | timestamp | nullable |
| closed_at | timestamp | nullable |
| solved_assignee_id | integer | nullable. Assignee at the moment of solving, used for per-agent CSAT (FR-050) |
| csat_rating | integer | nullable |
| csat_comment | text | nullable, ≤ 2000 chars |
| csat_rated_by_id | integer | nullable |
| csat_rated_at | timestamp | nullable |
| previous_ticket_id | bigint | nullable, FK self. Set when a reply to a Closed ticket opens a new one (FR-041) |
| mentioned_ticket_id | bigint | nullable, FK self. Set when an unaccepted email mentioned this reference (FR-010) |
| deleted_at | timestamp | nullable. Soft delete; the number is never reused |
| created_at / updated_at | timestamp | |

**Derived**: `reference = "#{desk.prefix}-#{number}"`.

**Indexes**: `(desk_id, status, updated_at DESC)` for agent lists and dashboards; `(requester_id, updated_at DESC)` for the portal list; `(desk_id, sla_due_at) WHERE sla_due_at IS NOT NULL`; `(status, status_changed_at)` for SLA rules; `(status, solved_at) WHERE status = 5` for auto-close; `(assignee_id) WHERE assignee_id IS NOT NULL`.

**State transitions** (all through `Ticket::UpdateFields` or internal transition helpers, under a row lock):

```text
            agent public reply              customer reply
  ┌──────┐ ─────────────────────▶ ┌──────┐ ◀──────────────────── ┌─────────┐
  │ new  │                        │ open │ ─── agent sets ─────▶ │ pending │
  └──┬───┘                        └──┬───┘ ─── agent sets ─────▶ │ on_hold │
     │  agent/macro/rule/portal/     │                           └────┬────┘
     │  #status solved               │ solved (any path)              │ solved
     ▼                               ▼                                ▼
  ┌──────────────────────────────────────────────────────────────────────┐
  │ solved ── requester/participant reply within auto_close_days ──▶ open │
  └──────────┬───────────────────────────────────────────────────────────┘
             │ AutoCloseSolvedTickets (solved_at + auto_close_days)
             ▼
         ┌────────┐   customer reply ──▶ NEW ticket (previous_ticket_id = this)
         │ closed │
         └────────┘
```

- Agents may set any status except `new`. Customers (portal, email) can only set `solved` (spec assumption).
- A customer reply to `pending` or `on_hold` moves the ticket to `open`.
- Entering `solved` sets `solved_at` and `solved_assignee_id`, emits `support_desk_ticket_solved`, and enqueues **one** solved email **after commit** only if the previous status was not `solved`.
- Leaving `solved` clears `solved_at` and emits `support_desk_ticket_reopened`.
- Auto-generated mail and bounces never change status (FR-014).
- Every transition writes a `support_desk_events` row with its actor (FR-046).

## support_desk_participants — **Participant**

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| ticket_id | bigint | FK, NOT NULL |
| user_id | integer | FK `users`, NOT NULL; unique `(ticket_id, user_id)` |
| added_via | integer | enum |
| added_by_id | integer | nullable. Sender or agent who caused the addition |
| incoming_email_id | integer | nullable |
| welcomed_at | timestamp | nullable. Set when the single welcome email is enqueued (FR-016, so it is sent exactly once) |
| created_at | timestamp | |

**Rules**
- Never the requester. Never a member of the desk's agent or lead group. Never a desk, reply-by-email or `notification_email` address (FR-015).
- Creating a participant also creates the `topic_allowed_users` row and `TopicUser` watching (as `add_other_addresses` does). Removal deletes both rows inside one transaction, which stops emails and portal access immediately (FR-017).
- Index on `(user_id)` for the portal list.

## support_desk_macros — **Macro**

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| desk_id | bigint | FK |
| name | string(100) | NOT NULL; **unique index `(desk_id, lower(name))`** (FR-020) |
| reply_text | text | nullable, ≤ `max_post_length` |
| actions | jsonb | NOT NULL, default `[]`, ordered, ≤ 20 entries |
| created_by_id | integer | historical only, grants no authority (FR-023) |
| last_editor_id | integer | NOT NULL (FR-021) |
| created_at / updated_at | timestamp | `updated_at` shown as "last edited" |

**`actions` element schema** (validated by the service contract):

```json
{ "type": "set_status", "status": "pending" }                 // pending|on_hold|solved|open
{ "type": "set_priority", "priority": "urgent" }
{ "type": "add_tags", "tags": ["beta"] }                      // ≤ 10 names
{ "type": "assign", "to": "applier" }                         // or { "to": "user", "user_id": 123 }
{ "type": "add_requester_to_group", "group_id": 45 }           // must be grantable when saved AND when applied
{ "type": "add_note", "text": "Granted beta per policy" }
```

Placeholders in `reply_text`: `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}` only. Unknown placeholders are left as-is.

## support_desk_sla_rules — **SLA rule**

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| desk_id | bigint | FK |
| status | integer | `Ticket.status` (`new`, `open`, `pending`, `on_hold`, `solved`) |
| elapsed_minutes | integer | > 0, ≤ 525600 |
| macro_id | bigint | FK `support_desk_macros`, ON DELETE CASCADE |
| enabled | boolean | default true |
| last_editor_id | integer | |
| created_at / updated_at | timestamp | |

## support_desk_sla_rule_applications (at most once per qualifying period, FR-043)

| Column | Type | Notes |
|---|---|---|
| sla_rule_id | bigint | FK |
| ticket_id | bigint | FK |
| period_started_at | timestamp | equals `ticket.status_changed_at` at evaluation |
| created_at | timestamp | |

Unique `(sla_rule_id, ticket_id, period_started_at)`. Insert with `ON CONFLICT DO NOTHING` and apply only if a row was inserted.

---

## support_desk_portal_sign_in_tokens — **Portal sign-in link**

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| user_id | integer | FK `users` |
| token_hash | string(64) | NOT NULL, **unique**. `SHA256(token)`; the raw token is never stored |
| expires_at | timestamp | `created_at + 30.minutes` |
| used_at | timestamp | nullable. Set atomically with `UPDATE … WHERE used_at IS NULL AND expires_at > now() RETURNING` |
| requested_ip | inet | |
| created_at | timestamp | |

A scheduled cleanup deletes rows older than 7 days.

## support_desk_portal_sessions — **Portal session**

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| user_id | integer | FK `users` |
| secret_hash | string(64) | NOT NULL, unique. `SHA256(session secret)`; the cookie carries `id` + secret, encrypted |
| csrf_token_hash | string(64) | NOT NULL |
| expires_at | timestamp | `created_at + 30.days` |
| revoked_at | timestamp | nullable. Set on sign-out, user anonymisation or destruction |
| last_seen_at | timestamp | throttled update (≤ 1 per 5 min). **Not** `users.last_seen_at` (FR-032) |
| client_ip | inet | |
| user_agent | string(300) | |
| created_at | timestamp | |

**Validity check on every request**: not expired, not revoked, the user exists, `!user.suspended?`, and the primary email does not end with `UserAnonymizer::EMAIL_SUFFIX` (FR-037).

## support_desk_events — **Ticket event / desk timeline**

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| desk_id | bigint | NOT NULL |
| ticket_id | bigint | nullable (null means a desk-level event, such as `desk_settings_changed`) |
| actor_id | integer | NOT NULL. `Discourse.system_user.id` for "system" (FR-024) |
| kind | integer | enum |
| details | jsonb | `{from:, to:}`, `{macro_id:, macro_name:}`, `{user_id:}`, `{setting:, from:, to:}`. **Never note text** |
| created_at | timestamp | |

Indexes: `(ticket_id, created_at)` and `(desk_id, created_at) WHERE ticket_id IS NULL`.

## support_desk_held_emails — **Held email** (FR-012, research R4)

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| desk_id | bigint | FK |
| incoming_email_id | integer | FK `incoming_emails`, unique |
| claimed_user_id | integer | the agent whose address was in `From` |
| matched_ticket_id | bigint | nullable |
| reason | string | `unauthenticated_agent_sender` or `auto_generated_unmatched` |
| state | integer | enum |
| reviewed_by_id | integer | nullable |
| reviewed_at | timestamp | nullable |
| created_at | timestamp | |

## support_desk_file_fetches — linked-file downloads (FR-026–FR-030)

| Column | Type | Notes |
|---|---|---|
| id | bigserial | PK |
| ticket_id | bigint | FK |
| post_id | integer | FK `posts`. The reply the file is attached to |
| user_id | integer | the sender, who owns the upload |
| url | string(2000) | the original link (not changed in the post) |
| status | integer | enum |
| attempts | integer | default 0, max 3 (first attempt plus 2 retries) |
| failure_reason | string | `too_large`, `disallowed_type`, `refused_address`, `not_trusted_host`, `http_error`, `timeout`, `connection_error` |
| upload_id | integer | nullable, FK `uploads` |
| created_at / updated_at | timestamp | |

Unique `(post_id, url)` so re-processing the same email cannot fetch twice.

---

## Core records touched (no schema change)

| Core record | Use |
|---|---|
| `topics` / `topic_allowed_groups` / `topic_allowed_users` | The ticket conversation, desk group access, and requester and participant access |
| `posts` | Public replies (`regular`), internal and agent-only notes (`whisper`) |
| `incoming_emails`, `email_logs`, `post_reply_keys` | Header threading, agent reply-key authentication |
| `users` (staged) | Requesters and participants (FR-007) |
| `uploads`, `upload_references` | Fetched files, portal logo |
| `user_histories` | Staff action log (`log_custom`) |
| `group_histories` | Macro group grants (`GroupActionLogger`) |
| `api_keys` scopes | `support_desk:read`, `support_desk:write` |

## Topic, post and serializer extensions

- `Topic` → `has_one :support_desk_ticket` (through `reloadable_patch` and `TopicExtension`).
- `topic_view` serializer → `support_desk_ticket` (sidebar payload), included only when `guardian` is an agent or lead of that desk, or an admin.
- `topic_list_item` serializer → `support_desk_reference`, with the same condition.
- When this payload changes, update the TypeScript `Fields` interface and type test for the topic model in the same change (CLAUDE.md, "Model types follow the server").
