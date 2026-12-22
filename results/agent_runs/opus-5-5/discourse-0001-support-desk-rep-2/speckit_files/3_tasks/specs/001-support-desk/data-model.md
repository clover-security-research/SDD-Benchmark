# Data Model: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new plugin tables, created by pre-deploy migrations in `plugins/support-desk/db/migrate/`. Core tables are reused without changing their schema: `topics`, `posts`, `topic_allowed_users`, `topic_allowed_groups`, `groups`, `users`, `uploads`, `upload_references`, `incoming_emails`, `email_logs`, `group_histories`, `user_histories`, `reviewables` and `assignments` (from discourse-assign). Timestamps are `timestamptz`. Integer enums are declared with Rails `enum` and never reorder existing values.

## Entity overview

```text
Group (agent) 1──1 Desk ──1 Group (lead)
                   │
   ┌──────────┬────┼─────────────┬──────────────┬───────────────┐
   │          │    │             │              │               │
 Ticket*   Macro*  SlaRule*  GrantableGroup*  TicketEvent*   (desk-level events)
   │ 1──1 Topic (group PM)       │
   ├─ requester → User           └─ Group
   ├─ Participant* → User (+ topic_allowed_users row)
   ├─ Note* (+ UploadReference)
   ├─ TicketEvent*
   ├─ OutboundMessage*
   ├─ FileFetch* → Post, Upload
   ├─ Rating* / RatingToken*
   └─ SlaRuleApplication*
User 1──* PortalToken, PortalSession
```

## support_desks (Desk)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| group_id | int FK groups, **unique** | The agent group. It must have `incoming_email` present (FR-001). There is at most one desk per group. |
| lead_group_id | int FK groups, not null | May equal `group_id`. It can't be an automatic group. |
| name | string(100) | Defaults to the group's full name. |
| slug | string(100), unique | Used in agent routes `/desk/:slug`. |
| prefix | string(6), not null | Matches `/\A[A-Z]{2,6}\z/`. Unique site-wide, case-insensitive (`unique index on lower(prefix)`). It is **immutable once `last_ticket_number > 0`** (US9-5). |
| last_ticket_number | int, default 0 | Only increments (R-4). |
| trusted_file_hosts | text[] | Defaults to the FR-033 list. Each entry is a lower-cased hostname with no scheme, port or path. |
| sla_first_response_minutes | jsonb | `{low:1440, normal:480, high:240, urgent:60}` |
| sla_next_response_minutes | jsonb | Defaults to 2× the first-response values. |
| reopen_window_days | int, default 14 | 1–365 |
| auto_close_days | int, default 14 | 1–365 |
| portal_title | string(100) | Optional. |
| portal_logo_upload_id | int FK uploads | Optional. Referenced through `UploadReference`. |
| created_by_id | int FK users | |
| created_at / updated_at | | |

Validations: the group exists and is not automatic; `group.incoming_email.present?`; the prefix is valid and unique; trusted hosts parse as hostnames. Changes to settings write a desk-level `TicketEvent(kind: settings_changed, data: {field, old, new})`. Creating a desk and changing its groups write `StaffActionLogger#log_custom("support_desk_created" | "support_desk_groups_changed")`.

## support_desk_tickets (Ticket)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| desk_id | bigint FK, not null | |
| topic_id | int FK topics, **unique** | A group PM whose `topic_allowed_groups` includes `desk.group_id` (FR-005) |
| number | int, not null | **unique (desk_id, number)** |
| requester_id | int FK users, not null | The OP author, or a staged user |
| status | int enum | `new:0, open:1, pending:2, on_hold:3, solved:4, closed:5` |
| priority | int enum | `low:0, normal:1, high:2, urgent:3` (default `normal`) |
| status_changed_at | timestamptz | Set on every status change, and used by SLA rules |
| sla_due_at | timestamptz null | See R-18 |
| first_response_at | timestamptz null | |
| last_public_activity_at | timestamptz | Portal "last update" |
| solved_at, closed_at | timestamptz null | |
| solve_count | int default 0 | Incremented on each transition to Solved (CSAT `solve_number`) |
| rating | int enum null | `good:1, bad:2` (the latest rating) |
| rating_comment | text null | Max 2,000 characters |
| mentioned_ticket_id | bigint FK tickets null | Set by D-1 mentions ("mentions SD-1042") |
| previous_ticket_id | bigint FK tickets null | Set when a reply arrives after the reopen window or after closing |
| deleted_at | timestamptz null | Soft delete. The number is never reused. |
| created_at / updated_at | | |

Indexes:
- `(desk_id, status, sla_due_at)` for the queue
- `(requester_id, created_at DESC)` for the portal
- `(desk_id, status, status_changed_at)` for SLA rules
- `(topic_id)` unique

Derived: `reference = "#{desk.prefix}-#{number}"`. The assignee is read from `discourse-assign` `Assignment(target: topic, active: true)`.

### Status state machine

```text
          agent public reply / command / macro
 New ─────────────────────────────────────────► Open
  │                                              │ ▲
  │ #status pending|on-hold, macro, API          │ │ requester/participant reply
  ▼                                              ▼ │
 Pending / On hold ◄──────────────────────────► Open
  │            any → Solved (agent, #status solved, macro, SLA rule, portal "mark solved")
  ▼
 Solved ──(requester/participant reply within reopen_window_days)──► Open
  │ └──(reply after window) → new Ticket(previous_ticket_id = this)
  │ (auto_close_days elapsed, hourly job)
  ▼
 Closed  (read-only for macros; a reply opens a new linked ticket)
```

Rules:
- Auto-replies and bounces never change the status (FR-017).
- Every transition writes a `TicketEvent(status_changed)` with the actor.
- Every transition into Solved increments `solve_count` and enqueues `Jobs::SupportDesk::SendSolvedEmail` after commit (FR-045).
- Every status change recomputes `sla_due_at`.

## support_desk_participants (Participant)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| ticket_id | bigint FK, not null | |
| user_id | int FK users, not null | Must not be the requester, a desk agent or a desk lead at the time of adding |
| added_via | int enum | `email_from:0, email_cc:1, agent:2, portal:3` |
| added_by_id | int FK users null | `nil` when added by email |
| removed_at | timestamptz null | |
| removed_by_id | int FK users null | |
| created_at | | |

There is a partial unique index `(ticket_id, user_id) WHERE removed_at IS NULL`, plus `(user_id) WHERE removed_at IS NULL` for the portal list. Adding a participant also creates the core `topic_allowed_users` row, and removing one deletes it in the same transaction (R-16). Each change writes a `TicketEvent` and fires `:support_desk_participant_added`/`_removed`.

## support_desk_notes (Note, internal)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| ticket_id | bigint FK, not null | |
| user_id | int FK users | The author: an agent or lead, or `Discourse.system_user` for system notes |
| kind | int enum | `agent:0, system:1` (system notes cover unknown commands, failed downloads and skipped macro actions) |
| raw | text, not null | Length is limited by `max_post_length` |
| cooked | text | `PrettyText.cook(raw)` |
| source | int enum | `composer:0, email:1, macro:2, api:3, system:4` |
| created_at / updated_at | | |

Index `(ticket_id, created_at)`. Uploads link through `UploadReference(target: note)`. Visibility: `can_see_ticket_notes?(ticket)` allows the desk agent group, the desk lead group and admins (FR-022). No serializer, mailer or portal presenter references this model (FR-023, SC-006).

## support_desk_ticket_events (TicketEvent)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| desk_id | bigint FK, not null | |
| ticket_id | bigint FK null | `nil` for desk-level events (`settings_changed`) |
| kind | int enum | `created, status_changed, priority_changed, assigned, unassigned, participant_added, participant_removed, macro_applied, settings_changed, converted, merged_mention, reopened, solved, rated, file_attached, command_rejected` |
| actor_kind | int enum | `user:0, system:1` |
| actor_id | int FK users null | |
| sla_rule_id | bigint null | Set when an SLA rule triggered the event |
| data | jsonb | For example `{from:"pending", to:"open"}`, `{macro_id, macro_name, skipped:[...]}` or `{field, old, new}` |
| created_at | | |

Index `(ticket_id, created_at)` and `(desk_id, created_at) WHERE ticket_id IS NULL`. Rows are append-only (FR-007).

## support_desk_macros (Macro)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| desk_id | bigint FK, not null | |
| name | string(100), not null | Unique on `(desk_id, lower(name))` (FR-024) |
| reply_raw | text null | May contain `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}` |
| actions | jsonb, not null, default `[]` | An ordered array of at most 20 entries (see below) |
| created_by_id, last_edited_by_id | int FK users | Shown in the UI. The macro belongs to the desk (FR-026). |
| deleted_at | timestamptz null | Soft delete. Rules that point at a deleted macro are disabled. |
| created_at / updated_at | | |

Action schema (validated on save; authorized again on every apply — FR-027/028):

```json
{ "type": "set_status",    "status": "pending|on_hold|solved|open" }
{ "type": "set_priority",  "priority": "low|normal|high|urgent" }
{ "type": "add_tags",      "tags": ["beta"] }
{ "type": "assign",        "to": "applier" | { "user_id": 123 } }
{ "type": "add_note",      "raw": "text" }
{ "type": "add_to_group",  "group_id": 45 }
```

`add_to_group.group_id` must be an **enabled** `support_desk_grantable_groups` row of the same desk when the macro is saved, and again when it is applied.

## support_desk_grantable_groups (GrantableGroup)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| desk_id | bigint FK | |
| group_id | int FK groups | Unique on `(desk_id, group_id)`. Rejected if the group is automatic, if it is in `whispers_allowed_groups`, or if it is the agent or lead group of any desk. |
| approved_by_id | int FK users | Must be a site admin |
| approved_at | timestamptz | |
| enabled | bool default false | Toggled by leads |
| enabled_by_id | int FK users null | |

## support_desk_sla_rules (SlaRule) and support_desk_sla_rule_applications

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| desk_id | bigint FK | |
| status | int (ticket status enum) | One of `new`, `open`, `pending`, `on_hold` or `solved` |
| duration_minutes | int | 10 to 525,600 |
| macro_id | bigint FK macros | |
| enabled | bool default true | |
| disabled_reason | string null | For example `macro_deleted` |

The applications table has `id`, `sla_rule_id`, `ticket_id`, `status_changed_at` and `created_at`, with a **unique index on (sla_rule_id, ticket_id, status_changed_at)**. That index enforces "at most once per qualifying period".

## support_desk_outbound_messages (OutboundMessage)

`id`, `ticket_id`, `user_id` (the recipient), `message_id` (string, indexed), `kind` (enum `ack, welcome, solved, sign_in, notification`) and `created_at`. These rows drive FR-009 header matching for mail the desk sends itself (R-6).

## support_desk_file_fetches (FileFetch)

`id`, `ticket_id`, `post_id`, `url` (text), `status` (enum `pending, done, failed_retryable, failed_permanent`), `attempts`, `last_error` (string), `upload_id` (null) and timestamps. There is a unique index on `(post_id, md5(url))`, so each link is fetched once per post (edge case).

## support_desk_portal_tokens (Portal sign-in link)

| Column | Type | Rules |
|---|---|---|
| id | bigint PK | |
| user_id | int FK users | |
| token_hash | string(64), unique | SHA-256 hex. The raw token is never stored (FR-038). |
| desk_id | bigint FK | Used for branding |
| expires_at | timestamptz | `created_at + 30 minutes` |
| consumed_at | timestamptz null | Single use, set with an atomic conditional update |
| created_at | | |

A daily job deletes tokens that are more than 7 days past their expiry.

## support_desk_portal_sessions (Portal session)

`id`, `user_id`, `token_hash` (unique, SHA-256), `desk_id` (branding), `expires_at` (30 days), `last_seen_at`, `revoked_at` and `created_at`. The signed cookie `_sd_portal` (path `/support`) holds the raw session token. A session row grants **only** portal access (FR-039).

## support_desk_rating_tokens and support_desk_ratings (Satisfaction rating)

- **Tokens**: `token_hash` (unique), `ticket_id`, `user_id`, `solve_number`, `expires_at` (30 days) and `used_at`.
- **Ratings**: `ticket_id`, `user_id`, `solve_number`, `score` (`good:1, bad:2`), `comment` (≤2,000 characters), `agent_id` (the assignee at solve time) and `created_at`. There is a unique index on `(ticket_id, solve_number, user_id)`, and a later submission for the same key updates the row.
- When a rating is recorded, the ticket's `rating` and `rating_comment` are updated to the latest values (US7-4).

## Settings (`plugins/support-desk/config/settings.yml`)

| Setting | Default | Client | Notes |
|---|---|---|---|
| `support_desk_enabled` | false | yes | The single feature flag (FR-051) |
| `support_desk_linked_file_max_mb` | 250 | no | Hidden. Used by the download cap. |
| `support_desk_portal_signin_per_email_per_15m` | 3 | no | Hidden |
| `support_desk_portal_signin_per_ip_per_hour` | 10 | no | Hidden |
| `support_desk_portal_session_days` | 30 | no | Hidden |

Desk-specific values live on the `support_desks` row. Site-level dependencies: `email_in_authserv_id`, `maximum_staged_users_per_email`, `allowed_internal_hosts`, `authorized_extensions`, `assign_allowed_on_groups` and `enable_staged_users`.

## Requirement traceability (entities)

| FR | Entity / field |
|---|---|
| FR-001/002/006 | Desk (`group_id` unique, `prefix`, `last_ticket_number`) |
| FR-004/005 | Ticket and Topic |
| FR-007 | TicketEvent |
| FR-009/010/011 | OutboundMessage, Ticket.`mentioned_ticket_id` |
| FR-018 | Ticket.`previous_ticket_id`, Desk.`reopen_window_days` |
| FR-019–021 | Participant + `topic_allowed_users` |
| FR-022/023 | Note |
| FR-024–030 | Macro, GrantableGroup, TicketEvent(`macro_applied`), `group_histories` |
| FR-031 | Desk SLA columns, SlaRule, SlaRuleApplication |
| FR-032–036 | Desk.`trusted_file_hosts`, FileFetch |
| FR-037–044 | PortalToken, PortalSession |
| FR-045–048 | Ticket.`solve_count`, RatingToken, Rating |
