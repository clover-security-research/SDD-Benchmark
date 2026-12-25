# Data Model: Support Desk

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to `plugins/support-desk` and are created in `db/migrate` with `bin/rails g plugin_migration … --plugin-name=support-desk`. Ids are `bigint`, and every table has timestamps unless noted. Columns that reference core tables (`topic_id`, `post_id`, `user_id`, `group_id`, `upload_id`) are indexed without database foreign keys, as elsewhere in Discourse. Migrations write no rows. The enums of `Ticket` and of the rules on it are integers; all others are strings.

## Relationships

```text
Group ──1:1── Desk ──< Ticket ──1:1── Topic (private message)
               │        ├──< Participant, ParticipantProposal
               │        ├──< Message ──1:1── Post (public)
               │        ├──< HeldMessage, Note            (never Posts)
               │        ├──< Attachment ──1:1── Upload    (random key)
               │        ├──< FileFetch, Delivery, TicketEvent
               │        ├──< MacroApplication, Rating
               │        └──> Ticket (previous_ticket)
               ├──< Macro, SlaTarget, SlaRule, TrustedHost
               └──< MacroGroup, ChangeLog
User ──< PortalLink, PortalSession, RatingLink
```

## Configuration

### Desk — `support_desk_desks`

| Column | Type | Rules |
|---|---|---|
| `group_id` | bigint | Agent group. Required, unique. Must have `incoming_email`; not automatic |
| `lead_group_id` | bigint | Required, different from `group_id`, not automatic |
| `name` | string(100) | Required. Used for `{{agent.name}}` in SLA rules and as sender name |
| `prefix` | string(10) | Required, default `SD`. `\A[A-Z][A-Z0-9]{1,9}\z`, stored upper-case. Unique on `lower(prefix)`. Fixed once `last_ticket_number > 0` |
| `last_ticket_number` | integer | Default 0. Only ever increased |
| `auto_close_days` | integer | Default 14, 1–365 |
| `portal_title` | string(100) | Optional |
| `portal_logo_upload_id` | bigint | Optional, public upload |
| `active` | boolean | Default true |

A group may be the agent group or the lead group of at most one desk. Changing `group_id` or `lead_group_id` updates `topic_allowed_groups` on every ticket in a job.

### MacroGroup — `support_desk_macro_groups`

Groups a site admin allows macros to grant. `desk_id`, `group_id`, `allowed_by_id`. Unique `(desk_id, group_id)`. Refused: automatic groups, category moderation groups, any desk's agent or lead group.

### TrustedHost — `support_desk_trusted_hosts`

| Column | Type | Rules |
|---|---|---|
| `desk_id`, `host` | bigint, string(253) | Unique together. Lower-case exact host; no scheme, port, wildcard or IP literal |
| `internal` | boolean | Set when the name resolves to a private address; re-evaluated at each fetch |
| `added_by_id` | bigint | Required |
| `approved_by_id`, `approved_at` | bigint, timestamp | Set only by a site admin. Lost when the row is deleted |

The FR-042 hosts are added by the desk creation service.

### SlaTarget — `support_desk_sla_targets`

`desk_id`, `priority`, `first_response_minutes`, `next_response_minutes` (nullable, > 0). Unique `(desk_id, priority)`. No row means no clock.

### Macro — `support_desk_macros`

| Column | Type | Rules |
|---|---|---|
| `desk_id`, `name` | bigint, string(100) | Unique on `(desk_id, lower(name))` |
| `reply_text` | text | Optional, up to `max_post_length` |
| `actions` | jsonb | Ordered array, at most 20. See below |
| `created_by_id`, `last_edited_by_id` | bigint | Informational; never used for permissions |

A macro needs reply text or at least one action. Deletion is refused while an SLA rule uses it.

| Action `type` | Fields | Checked on save | Checked on apply |
|---|---|---|---|
| `set_status` | `status` | In enum, not `new` | – |
| `set_priority` | `priority` | In enum | – |
| `add_tags` | `tags[]` | Tags exist and are usable | Applier may use them |
| `assign` | `target`: `me` or `user_id` | Current agent or lead | Same again; `me` skipped for rules |
| `add_to_group` | `group_id` | In MacroGroup and eligible | Same again |
| `add_note` | `text` | Present | – |

### SlaRule — `support_desk_sla_rules`

`desk_id`, `name`, `status`, `after_minutes` (> 0), `macro_id`, `enabled`.

### SlaRuleFiring — `support_desk_sla_rule_firings`

`sla_rule_id`, `ticket_id`, `status_period`, `macro_application_id`. Unique on the first three.

### ChangeLog — `support_desk_change_logs`

Settings and macro history (FR-038, FR-064): `desk_id`, `actor_id`, `subject_type`, `subject_id`, `action`, `field_changes` jsonb (old and new values; `changes` is taken by Active Record). Kept after the subject is deleted. The FR-065 actions are also written with `StaffActionLogger#log_custom`.

## Tickets

### Ticket — `support_desk_tickets`

| Column | Type | Rules |
|---|---|---|
| `desk_id`, `number` | bigint, integer | Unique together. `reference` is `PREFIX-number` |
| `topic_id` | bigint | Unique |
| `requester_id` | bigint | Null if the user was deleted, or while a ticket opened by an unverified agent address awaits a decision |
| `status` | integer | `new` 0, `open` 1, `pending` 2, `on_hold` 3, `solved` 4, `closed` 5 |
| `priority` | integer | `low` 0, `normal` 1 (default), `high` 2, `urgent` 3 |
| `assignee_id` | bigint | Current agent or lead, or null |
| `status_changed_at`, `status_period` | timestamp, integer | Both change with every status change |
| `sla_kind` | integer | `first_response`, `next_response` or null |
| `sla_started_at`, `sla_paused_at`, `sla_paused_seconds` | | Clock state |
| `sla_due_at`, `sla_breached_at` | timestamp | Derived; breach is recorded once per clock |
| `first_responded_at` | timestamp | First public agent reply |
| `solved_at` | timestamp | Kept when the ticket is closed; cleared on reopening |
| `last_public_at` | timestamp | Required, because the API's default sort needs a column without nulls. Orders the portal list. Never touched by notes or held messages |
| `previous_ticket_id` | bigint | Set by a late reply (FR-060) |
| `converted_at` | timestamp | Set by bulk conversion |

Indexes: `(desk_id, status, sla_due_at)`, `(desk_id, assignee_id, status)`, `(requester_id, last_public_at DESC)`, `(status, status_changed_at)`, partial `(sla_due_at) WHERE sla_breached_at IS NULL`.

Tags are the topic's tags.

#### Status transitions

| Trigger | From | To |
|---|---|---|
| First public agent reply | New | Open |
| Reply from someone on the ticket | Pending, On hold | Open |
| Reply within 14 days of `solved_at` | Solved, Closed | Open |
| Reply after 14 days | Solved, Closed | Unchanged; new linked ticket |
| Agent, macro, command or API | any | Any except New |
| "Mark solved" in the portal | New, Open, Pending, On hold | Solved |
| `auto_close_days` after `solved_at` | Solved | Closed, no email |
| Held message, auto-reply, bounce, note | any | Unchanged |

Entering Solved from any other status sends the solved email. Solved → Closed → Solved counts as a new move.

#### SLA clock

- Starts when a customer message arrives and no clock is running: `first_response` before the first agent reply, then `next_response`. More customer messages do not restart it.
- Ends when an agent posts a public reply, or on Solved or Closed.
- Pauses in Pending and On hold.
- `sla_due_at = sla_started_at + target + sla_paused_seconds`; null while paused or without a target. Recomputed when priority or targets change.
- Notes, held messages and automatic messages never affect it.

### Participant — `support_desk_participants`

`ticket_id`, `user_id` (unique together, index on `user_id`), `added_by_id`, `source` (`email_cc`, `agent`, `portal`, `held_approval`, `conversion`). Mirrors `topic_allowed_users`: both rows change in one transaction. The requester, desk staff, desk addresses and site reply addresses are never participants.

**On the ticket** means: the requester, a participant, or someone with desk access (member of the agent or lead group now, or a site admin).

### ParticipantProposal — `support_desk_participant_proposals`

Addresses awaiting an agent (FR-024): `ticket_id`, `email`, `display_name`, `message_id` or `held_message_id`, `state` (`pending`, `accepted`, `dismissed`), `decided_by_id`. Unique pending `(ticket_id, lower(email))`. **No user is staged until accepted.**

### Message — `support_desk_messages`

Desk facts about a public post: `ticket_id`, `post_id` (unique), `source` (`email`, `forum`, `portal`, `macro`, `held_approval`, `conversion`), `sender_kind` (`customer`, `agent`, `system`), `verification`, `incoming_email_id`, `elided`. `verification` and `elided` are shown to desk staff only.

### HeldMessage — `support_desk_held_messages`

`ticket_id`, `incoming_email_id`, `from_email`, `from_name`, `sender_id` (null if unknown; the user is staged on approval), `reason` (`not_on_ticket`, `unverified_agent`), `verification`, `subject`, `body`, `elided`, `state`, `decided_by_id`, `decided_at`, `result_post_id`, `result_ticket_id`.

```text
pending ─┬─ approve ──────────► published, sender becomes a participant
         ├─ publish only ─────► published, sender not added
         ├─ move ─────────────► published on a new ticket, sender is requester
         └─ dismiss ──────────► dismissed
```

Decisions are final and taken under a row lock. A message held as `unverified_agent` can only be published as text from an unverified sender, never under the agent's name, and its commands never run.

### Note — `support_desk_notes`

`ticket_id`, `user_id` (system user for automatic entries), `kind` (`note`, `system`, `auto_reply`, `bounce`), `raw`, `cooked`, `after_post_number` (display position), `macro_application_id`, `idempotency_key` (optional, unique on the ticket). Read only through `Note.visible_to(guardian)`.

### Attachment — `support_desk_attachments`

`public_id` (random, 128 bits, unique), `ticket_id`, `upload_id`, `owner_type` and `owner_id` (`Post`, `Note` or `HeldMessage`), `filename`, `filesize`, `content_type`, `source` (`email`, `composer`, `portal`, `linked_file`). Access follows the owner; approving a held message changes the owner to the new post.

### FileFetch — `support_desk_file_fetches`

`ticket_id`, `post_id`, `url`, `host`, `state` (`queued`, `running`, `succeeded`, `failed`, `refused`), `attempts` (max 3), `next_attempt_at`, `failure_reason` (enum, never remote content), `bytes`, `attachment_id`. Unique `(post_id, md5(url))`.

| Result | State | Retried |
|---|---|---|
| Timeout, connection error, 5xx, 429 | `failed` | After 5 min, then 30 min |
| Web page returned, 4xx | `failed` | Yes (FR-047) |
| Too large, type not allowed, address refused, host not approved, limit reached | `refused` | No |

### MacroApplication — `support_desk_macro_applications`

`ticket_id`, `macro_id`, `macro_name` (kept if the macro goes), `applied_by_id` (null for rules), `sla_rule_id`, `route` (`composer`, `email`, `api`, `sla_rule`), `idempotency_key`, `state` (`running`, `completed`), `steps` jsonb (`index`, `type`, `state`, `reason`), `post_id`. Unique `(ticket_id, idempotency_key)`. Exactly one of `applied_by_id` and `sla_rule_id` is set.

### Delivery — `support_desk_deliveries`

One customer email to one person: `ticket_id`, `user_id`, `kind` (`acknowledgement`, `reply`, `added`, `solved`, `portal_link`, `agent_notice`), `dedup_key`, `post_id`, `state` (`pending`, `sending`, `sent`, `skipped`), `sent_at`, `skip_reason`. Unique `(kind, dedup_key, user_id)`. `ticket_id` is null for `portal_link`. Before sending, the job checks the person is still on the ticket.

### TicketEvent — `support_desk_ticket_events`

The timeline: `ticket_id`, `actor_id`, `kind`, `data` jsonb, `macro_application_id`, `sla_rule_id`, `created_at`. Append-only. Kinds: `created`, `converted`, `status_changed`, `priority_changed`, `assignee_changed`, `tags_changed`, `participant_added`, `participant_removed`, `macro_applied`, `held`, `held_decided`, `sla_breached`, `transcript_exported`, `forwarded`, `rated`. Desk staff only; the portal shows none of it.

## Portal

### PortalLink — `support_desk_portal_links`

`user_id`, `email`, `token_hash` (SHA-256, unique), `ticket_id` (optional landing page), `expires_at` (30 minutes), `used_at`. Used up with `UPDATE … WHERE used_at IS NULL AND expires_at > now()`.

### PortalSession — `support_desk_portal_sessions`

`user_id`, `email`, `token_hash` (unique), `expires_at` (30 days, not extended), `last_used_at`, `revoked_at`. Valid only while the user exists, is not suspended, and `email` is still theirs.

### RatingLink and Rating — `support_desk_rating_links`, `support_desk_ratings`

RatingLink: `ticket_id`, `user_id`, `token_hash` (unique), `expires_at` (90 days). It gives no session. Rating: `ticket_id`, `user_id` (unique together, so the latest wins), `score` (`good`, `bad`), `comment` (up to 2000), `agent_id` (assignee when solved).

Expired links, sessions and rating links are purged daily.

## When core records change

| Event | Effect |
|---|---|
| User leaves the agent and lead groups | Their tickets become unassigned (event recorded). Access ends at once, as it is never cached |
| Users merged (`merging_users`) | Requester, participants, ratings and authorship move to the target, duplicates dropped; portal sessions deleted |
| User suspended or deleted | Sessions stop working; participant rows removed on deletion |
| Email removed or moved to another account | Sessions for that email stop working |
| Topic deleted | Ticket hidden from the portal, API and lists; returns if recovered |
| Group of a desk deleted | Refused while the desk exists |
| `TopicAllowedUser` added outside the plugin | Desk staff: row removed. Others: participant created |
