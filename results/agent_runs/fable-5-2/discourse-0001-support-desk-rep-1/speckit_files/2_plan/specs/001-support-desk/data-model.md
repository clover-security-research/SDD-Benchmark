# Phase 1 Data Model: Support Desk

**Feature**: `001-support-desk` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables belong to the plugin and are prefixed `support_desk_`. Models live in `plugins/discourse-support-desk/app/models/discourse_support_desk/`. Migrations follow the repository's migration skill (load `.skills/discourse-migration` before writing them). Every foreign key column is indexed. No core table gains a column.

Existing core records reused, not duplicated: `Group` (agent group, lead group, grantable groups), `Topic` (the conversation), `Post` (replies; internal notes are whisper posts), `User` (requesters and participants, staged where needed), `Upload`, `IncomingEmail`, `Tag`, `GroupHistory`, `UserHistory`.

---

## Desk — `support_desk_desks`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `group_id` | bigint, not null, **unique** | Agent group; must have `incoming_email` (FR-002: one desk per group) |
| `lead_group_id` | bigint, not null | |
| `prefix` | string(10), not null | Stored upper-case; default `SD` |
| `next_ticket_number` | integer, not null, default 1 | Allocator (research R3) |
| `reopen_window_days` | integer, not null, default 14 | 1–365 |
| `sla_policy` | jsonb, not null | `{ "low"|"normal"|"high"|"urgent": { "first_response_minutes": int, "resolution_minutes": int } }` |
| `trusted_file_hosts` | string[], not null | Seeded with the FR-051 list |
| `portal_title` | string(100) | |
| `portal_logo_upload_id` | bigint | |
| `created_by_id` | bigint, not null | |
| timestamps | | |

**Indexes**: unique `group_id`; unique `lower(prefix)`.

**Validations**
- `prefix`: `/\A[A-Z][A-Z0-9]{1,9}\z/`, unique on the site (FR-003); immutable once any ticket exists (FR-009) — enforced in the model *and* in the update service.
- `group` and `lead_group`: not `automatic`, not `public_admission`, no auto-approved membership requests (FR-003); `group.incoming_email` present.
- `trusted_file_hosts`: each entry passes the host-entry rule (research R12); max 50.
- `sla_policy`: all four priorities present, positive integers.

**Who may change what** (enforced in services, FR-065): leads — `reopen_window_days`, `sla_policy`, `trusted_file_hosts`, `portal_title`, `portal_logo_upload_id`, `prefix` (until first ticket); site admins only — `group_id`, `lead_group_id`, grantable groups.

## Grantable group — `support_desk_desk_grantable_groups`

| Column | Type | Notes |
|---|---|---|
| `desk_id` | bigint, not null | |
| `group_id` | bigint, not null | |
| `created_by_id` | bigint, not null | Site admin |
| `created_at` | | |

**Indexes**: unique `(desk_id, group_id)`.
**Validations**: group is not automatic, and is neither the desk's agent group nor its lead group (FR-034). Empty by default.

## Ticket — `support_desk_tickets`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null | |
| `number` | integer, not null | Allocated at creation |
| `topic_id` | bigint, not null, **unique** | The group-inbox PM topic. Row is kept if the topic is deleted |
| `requester_id` | bigint, not null | `users.id` |
| `status` | integer enum, not null, default `new` | `new, open, pending, on_hold, solved, closed` |
| `priority` | integer enum, not null, default `normal` | `low, normal, high, urgent` |
| `assignee_id` | bigint | Must be in desk agent or lead group at assignment time |
| `status_changed_at` | datetime, not null | Drives SLA rules |
| `first_responded_at` | datetime | First public agent reply |
| `first_response_due_at` | datetime | |
| `resolution_due_at` | datetime | |
| `sla_paused_at` | datetime | Set while `pending` / `on_hold` |
| `sla_paused_seconds` | integer, not null, default 0 | |
| `solved_at` | datetime | |
| `closed_at` | datetime | |
| `rating` | integer enum | `good, bad` |
| `rating_comment` | text (≤ 2,000) | |
| `rated_by_id` | bigint | |
| `rated_at` | datetime | |
| `predecessor_ticket_id` | bigint | Follow-up after the reopen window (FR-062) |
| `possibly_related_ticket_id` | bigint | Set when a stranger's mail matched another ticket (FR-013); cleared on merge or dismiss |
| `needs_reassignment` | boolean, not null, default false | Assignee left the agent groups |
| timestamps | | |

**Indexes**: unique `(desk_id, number)`; unique `topic_id`; `(desk_id, status)`; `(requester_id, updated_at desc)`; `(status, status_changed_at)`; `assignee_id`.

**Derived**: `reference` = `"#{desk.prefix}-#{number}"`. Tags are the topic's tags.

**State transitions** (single writer: `Tickets::ChangeStatus`)

```text
            first public agent reply
   new ─────────────────────────────▶ open ◀──────────────────────────────┐
    │                                  │ ▲                                 │
    │        agent / command /         │ │ requester or participant reply  │
    │        macro / SLA rule          ▼ │                                 │
    ├──────────────────────────▶ pending / on_hold                         │
    │                                  │                                   │
    │   agent / command / macro / SLA rule / portal "Mark as solved"       │
    └──────────────┬───────────────────┘                                   │
                   ▼                                                       │
                solved ── requester or participant reply within window ────┘
                   │
                   │ reopen window elapsed (scheduled job)
                   ▼
                closed ── reply ⇒ NEW ticket with predecessor_ticket_id (never reopens)
```

- Entering `solved` from another status sets `solved_at` and enqueues the solved-email job once (FR-058). `solved → solved` is a no-op.
- Requesters/participants may only trigger `→ solved` (portal) and the automatic reply moves (FR-065).
- Auto-generated mail and internal notes never change status (FR-015, FR-031).
- `#status` by email accepts only `pending`, `on-hold`, `solved`.

## Participant — `support_desk_ticket_participants`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null | |
| `user_id` | bigint, not null | Staged user if unknown |
| `state` | integer enum, not null | `active, pending, removed` |
| `added_via` | integer enum, not null | `cc, sender, agent, merge, conversion` |
| `added_by_id` | bigint | Actor (sender user or agent) |
| `incoming_email_id` | bigint | Email that introduced the address |
| `approved_by_id`, `approved_at` | | For `pending → active` |
| `removed_by_id`, `removed_at` | | |
| `added_email_sent_at` | datetime | Guarantees exactly one added-email (FR-026) |
| timestamps | | |

**Indexes**: unique `(ticket_id, user_id)`; `(user_id, state)`.

**Rules**
- The requester is never a participant row.
- `active` ⇔ a `topic_allowed_users` row exists for `(topic_id, user_id)`; kept in sync in the same transaction.
- `pending`: no topic access, no mail, no portal access (FR-018).
- `removed → active` only by a verified CC from the requester or by an agent — not by the removed person's own mail (edge case).
- Portal access is evaluated from this table on every request (FR-027, FR-042).

## Held email — `support_desk_held_emails`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null | |
| `ticket_id` | bigint | Matched ticket, if any |
| `incoming_email_id` | bigint, not null, unique | |
| `claimed_user_id` | bigint, not null | The agent/lead the From address claims |
| `reason` | integer enum | `unverified_agent` |
| `state` | integer enum | `held, released, discarded` |
| `resolved_by_id`, `resolved_at` | | |
| timestamps | | |

Released mail is posted as text only; its commands are never executed (FR-017).

## Macro — `support_desk_macros`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null | |
| `name` | string(100), not null | |
| `reply_text` | text | Optional; placeholders per FR-032 |
| `actions` | jsonb, not null, default `[]` | Ordered list, see below |
| `created_by_id` | bigint, not null | Informational only — never used for authorisation |
| `updated_by_id` | bigint, not null | "Last edited by" (FR-033) |
| timestamps | | |

**Indexes**: unique `(desk_id, lower(name))`.

**Action shapes** (validated by a typed registry; max 20 per macro)

| `type` | Params | Apply-time check (FR-035) |
|---|---|---|
| `set_status` | `status` | Valid transition |
| `set_priority` | `priority` | Valid value |
| `add_tags` | `tag_names[]` | Tags exist and are permitted to the actor's guardian |
| `assign` | `assignee: "applying_agent"` or `user_id` | Target is a current agent/lead of the desk; `applying_agent` is skipped on the system route |
| `add_requester_to_group` | `group_id` | Group is **currently** in the desk's grantable groups, not automatic, not the agent/lead group |
| `add_internal_note` | `raw` | — |

## SLA rule — `support_desk_sla_rules`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null | |
| `condition_status` | integer enum, not null | Ticket status the rule watches |
| `duration_minutes` | integer, not null | ≥ 10 |
| `macro_id` | bigint, not null | Same desk |
| `enabled` | boolean, default true | |
| `macro_reviewed_at` | datetime, not null | Compared with `macro.updated_at` to flag edits (FR-037) |
| `created_by_id`, `updated_by_id` | bigint | Leads |
| timestamps | | |

### Rule run — `support_desk_sla_rule_runs`

`rule_id`, `ticket_id`, `condition_since` (the ticket's `status_changed_at` when it ran), `applied_at`. **Unique** `(rule_id, ticket_id, condition_since)` — "at most once per time the condition is met".

## Portal sign-in link — `support_desk_portal_tokens`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `user_id` | bigint, not null | |
| `token_hash` | string, not null, **unique** | Raw token is never stored (FR-039) |
| `expires_at` | datetime, not null | created + 30 minutes |
| `used_at` | datetime | Set atomically on POST |
| `purpose` | integer enum | `sign_in_request, participant_added` |
| `created_at` | | |

Expired/used rows are purged by a daily job. Deleted when the user is anonymised.

## Portal session — `support_desk_portal_sessions`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `user_id` | bigint, not null | |
| `token_hash` | string, not null, **unique** | |
| `expires_at` | datetime, not null | created + 30 days |
| `revoked_at` | datetime | Sign-out; user anonymised, deleted, suspended |
| `last_seen_at` | datetime | Portal-only; never touches `users.last_seen_at` |
| `created_at` | | |

A session grants portal views/actions only, for tickets where the user is requester or an `active` participant — even when the user is a full forum account or staff (edge case).

## Rating token — `support_desk_rating_tokens`

`ticket_id`, `user_id` (recipient), `token_hash` (unique), `expires_at`, `created_at`. Unique `(ticket_id, user_id)`; regenerated if the ticket is solved again after reopening.

## Linked file — `support_desk_linked_files`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ticket_id` | bigint, not null | |
| `post_id` | bigint, not null | The reply that contained the link |
| `user_id` | bigint, not null | Email sender; owner of the upload |
| `url` | string(2,000), not null | Original link (kept in the post too) |
| `host` | string, not null | Matched trusted host |
| `status` | integer enum | `pending, fetched, failed, skipped` |
| `failure_reason` | integer enum | `unreachable, too_large, sign_in_required, type_not_allowed, blocked_address, over_limit` |
| `attempts` | integer, default 0 | Max 3 (initial + 5 min + 30 min) |
| `next_attempt_at` | datetime | |
| `upload_id` | bigint | When fetched |
| timestamps | | |

**Indexes**: unique `(post_id, url)`; `(status, next_attempt_at)`; `(user_id, created_at)`.
No response content is ever stored (FR-057).

## Ticket / desk event — `support_desk_events`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `desk_id` | bigint, not null | |
| `ticket_id` | bigint | Null for desk-level events |
| `kind` | integer enum, not null | `ticket_created, status_changed, priority_changed, assigned, macro_applied, participant_added, participant_pending, participant_approved, participant_dismissed, participant_removed, merged, rated, email_held, email_released, linked_file_fetched, linked_file_failed, sla_rule_applied, desk_setting_changed, macro_changed, converted` |
| `actor_id` | bigint | Agent or portal user; null when `actor_type = system` |
| `actor_type` | integer enum | `agent, portal_user, system` |
| `sla_rule_id` | bigint | For system actions |
| `route` | integer enum | `ui, email, api, sla_rule, portal` |
| `details` | jsonb | Old/new values; for `macro_applied`, each action's outcome and skip reason. Never note or reply bodies |
| `created_at` | | |

**Indexes**: `(ticket_id, created_at)`; `(desk_id, created_at)`.
Append-only. Never exposed to the portal (FR-030, FR-043).

---

## Relationships

```text
Group (agent) 1──1 Desk 1──* Ticket 1──1 Topic 1──* Post (regular = public reply, whisper = internal note)
Group (lead)  1──* Desk
Desk *──* Group            via desk_grantable_groups (admin-managed)
Desk 1──* Macro 1──* SlaRule 1──* SlaRuleRun *──1 Ticket
Ticket *──1 User (requester)        Ticket 1──* Participant *──1 User
Ticket 1──* LinkedFile *──1 Post, 0..1 Upload
Ticket 1──* Event                   Desk 1──* Event
Ticket 0..1──1 Ticket (predecessor) Ticket 0..1──1 Ticket (possibly related)
User 1──* PortalToken, PortalSession, RatingToken
```

## Lifecycle hooks on core records

| Core event | Effect |
|---|---|
| User merged | Requester/participant/assignee/session rows move to the surviving user (`:merging_users`) |
| User anonymised, deleted or suspended | Portal sessions revoked, portal tokens deleted |
| User leaves agent/lead groups | Their assigned tickets get `needs_reassignment = true`; they lose desk rights immediately because rights are computed from membership |
| Topic deleted | Ticket row kept; portal shows "unavailable"; number not reused |
| Group deleted or loses `incoming_email` | Desk marked needing repair; handler stops claiming its mail |
| Feature disabled | All rows kept; handler claims nothing; portal answers not found |

## Read model used for every customer-facing surface

`DiscourseSupportDesk::PublicReplies.for(ticket)` — the single allow-list query (research R8): posts on the ticket topic with `post_type = regular`, not deleted, not hidden, ordered by `post_number`. Used by portal ticket page and JSON, the added-email, and the customer transcript. Nothing customer-facing reads `Post` any other way.
