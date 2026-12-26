# Data Model: Support Desk

**Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables belong to `plugins/discourse-support-desk`, are prefixed `support_desk_`, and have `id` (bigint) and timestamps. Foreign references are indexed bigint columns, following core practice of not declaring database foreign keys. Enums are integers. Tokens are stored only as SHA-256 digests.

## Relationships

```text
Group ──1:1── Desk ──< Ticket ──1:1── Topic (private message) ──< Post (public replies)
               │         ├──< Participant >── User
               │         ├──< Note ──< PrivateFile
               │         ├──< HeldMessage ──< PrivateFile
               │         ├──< LinkedFile ──1:1── PrivateFile
               │         ├──< Event, Delivery, Rating, MacroApplication, SlaRuleFiring
               │         └──> Ticket (related earlier ticket)
               ├──< Macro, SlaTarget, SlaRule, FileHost, ApprovedGroup
User ──< PortalSession, SignInToken, ReplyToken
```

## Desk — `support_desk_desks`

| Field | Type | Rules |
|---|---|---|
| `group_id` | bigint | unique; group must have `incoming_email` |
| `lead_group_id` | bigint | required; not an automatic group |
| `prefix` | string(10) | default `SD`; `\A[A-Z][A-Z0-9]{1,9}\z`; stored upper case; unique on `lower(prefix)`; read-only once a ticket exists |
| `next_ticket_number` | integer | default 1; only the allocation query changes it |
| `auto_close_days` | integer | default 14; 1–90 |
| `portal_title`, `portal_logo_upload_id` | string(100), bigint | optional |
| `linked_file_extensions` | string[] | defaults to log, archive and dump types; HTML and SVG types rejected |

Changing the agent or lead group (site admin only) updates `topic_allowed_groups` for the desk's tickets in a job. If the group is deleted, the desk becomes inactive and its data is kept.

## Ticket — `support_desk_tickets`

| Field | Type | Rules |
|---|---|---|
| `desk_id`, `topic_id` | bigint | required; `topic_id` unique |
| `number` | integer | unique with `desk_id`; never reused |
| `status` | enum | `new` 0, `open` 1, `pending` 2, `on_hold` 3, `solved` 4, `closed` 5 |
| `priority` | enum | `low` 0, `normal` 1 (default), `high` 2, `urgent` 3 |
| `assignee_id` | bigint | must be an agent or lead when set; kept and flagged if they leave |
| `status_period` | integer | +1 on every status change |
| `status_changed_at` | datetime | |
| `solve_sequence`, `solved_at` | integer, datetime | sequence +1 on every move to Solved |
| `first_response_due_at`, `first_responded_at`, `first_response_breached_at` | datetime | |
| `resolution_due_at`, `resolution_breached_at` | datetime | |
| `sla_paused_at` | datetime | set while Pending or On hold |
| `sla_paused_seconds` | integer | total time paused so far, so that due times set later (a new priority) still leave it out |
| `related_ticket_id` | bigint | earlier ticket; desk team only |
| `last_public_activity_at` | datetime | portal sort order |

Indexes: `(desk_id, number)` unique, `(desk_id, status, last_public_activity_at)`, `(assignee_id, status)`, partial `(desk_id, first_response_due_at)` and `(desk_id, resolution_due_at)` where not breached.

`reference` is derived: `"#{desk.prefix}-#{number}"`. Tags are the topic's core tags. A ticket whose topic is deleted is excluded by the default access scopes.

### Status transitions

| Event | From | To |
|---|---|---|
| Ticket created | — | New |
| First public agent reply, no status chosen | New | Open |
| Customer-side public reply | Pending, On hold | Open |
| Customer-side public reply within the auto-close period | Solved | Open |
| Customer-side reply after the period, even if the job has not yet closed it | Solved, Closed | new ticket with `related_ticket_id` |
| Requester or participant marks solved | any except Solved, Closed | Solved |
| Desk team, macro or SLA rule | any except Closed | Open, Pending, On hold, Solved |
| Auto-close period ends | Solved | Closed |

Closed is final, and New cannot be chosen. Auto-replies, held messages and notes never change status. Leaving Solved clears `solved_at`. Entering Pending or On hold sets `sla_paused_at`; leaving moves unmet due times by the paused duration.

## Participant — `support_desk_participants`

The requester has a row too, so one query decides customer-side access.

| Field | Type | Rules |
|---|---|---|
| `ticket_id`, `user_id` | bigint | unique together when `user_id` is set; `user_id` is null only while waiting |
| `email` | string(513) | set while waiting; unique per ticket on `lower(email)` when set |
| `role` | enum | `requester` 0, `participant` 1; one requester per ticket (partial unique index) |
| `state` | enum | `active` 0, `waiting_approval` 1, `removed` 2 |
| `added_via` | enum | `email`, `portal`, `agent`, `held_message`, `conversion` |
| `added_by_id`, `state_changed_by_id`, `state_changed_at` | | audit |

**Access rule**: a person is on the customer side of a ticket if and only if they have an `active` row. Index `(user_id, state)`.

Transitions: `waiting_approval → active` (requester or desk team), `waiting_approval → removed`, `active → removed` (not for the requester), `removed → active` (explicit action only, never from email). Each change to or from `active` updates `topic_allowed_users` in the same transaction. No staged user is created for a waiting address.

## Note — `support_desk_notes`

`ticket_id`, `user_id`, `raw`, `cooked`, `cooked_version`, `after_post_number` (display position), `kind` (`person` 0, `system` 1), `deleted_at`, `deleted_by_id`.

Desk team only. Written by a person or by the system for FR-034. Mentions notify desk team members only.

## Held message — `support_desk_held_messages`

| Field | Rules |
|---|---|
| `desk_id` | required |
| `ticket_id` | null only for an unverified agent email that matched no ticket |
| `incoming_email_id`, `message_id` | message ID indexed so later replies can be matched |
| `claimed_email`, `claimed_name`, `claimed_user_id` | shown as "claims to be" |
| `raw`, `subject`, `other_recipients` | parsed body; attachments become private files |
| `reason` | `unknown_sender`, `failed_check`, `unverified_agent`, `quote_guard` |
| `as_note` | the held email was meant as an internal note, so accepting it writes a note and never a public reply |
| `state` | `held` → `accepted`, `opened_as_ticket`, `discarded` (final) |
| `decided_by_id`, `decided_at` | |

`unverified_agent` and `quote_guard` rows can be released only by `claimed_user_id`, signed in to Discourse. Any desk team member may discard them. Commands in a released message are applied then, as that agent.

## Private file — `support_desk_private_files`

`desk_id`, `ticket_id`, `owner_type`/`owner_id` (Note, HeldMessage, LinkedFile, Ticket for transcripts), `created_by_id` (only this person can attach an unowned file to a note), `original_filename`, `filesize`, `sha256`, `storage_key` (random, unique), `store` (`local`, `s3`). Never exposes `storage_key`. Unowned files are removed daily after 24 hours.

## Macro — `support_desk_macros`

`desk_id`, `name` (unique per desk, ignoring case, at most 100), `reply_raw`, `actions` (jsonb array, ordered, at most 20), `last_edited_by_id`, `deleted_at`.

| Action `type` | Parameters |
|---|---|
| `set_status` | `status` |
| `set_priority` | `priority` |
| `add_tags` | `tag_ids` |
| `assign` | `to`: `"applier"` or a user ID |
| `add_requester_to_group` | `group_id` |
| `add_note` | `raw` |

**Macro application** — `support_desk_macro_applications`: `macro_id`, `ticket_id`, `trigger` (`person`, `sla_rule`), `applied_by_id`, `sla_rule_id`, `idempotency_key` (unique), `skipped_actions` (jsonb), `post_id`.

**Approved group** — `support_desk_approved_groups`: `desk_id`, `group_id` (unique together), `approved_by_id`. Site admins only; automatic groups and any desk's agent or lead group are invalid.

## SLA

- **Target** — `support_desk_sla_targets`: `desk_id`, `priority` (unique together), `first_response_minutes`, `resolution_minutes` (each optional, positive).
- **Rule** — `support_desk_sla_rules`: `desk_id`, `macro_id`, `status`, `after_minutes` (at least 5), `enabled`.
- **Firing** — `support_desk_sla_rule_firings`: `sla_rule_id`, `ticket_id`, `status_period` (unique together).

## Linked files

- **File host** — `support_desk_file_hosts`: `desk_id`, `host` (lower case, unique per desk, no wildcard or IP address), `state` (`active`, `needs_approval`), `internal`, `port`, `path_prefix`, `added_by_id`, `approved_by_id`, `approved_at`. Changing the host, port or path removes the approval. FR-047's hosts are inserted when a desk is created.
- **Linked file** — `support_desk_linked_files`: `ticket_id`, `post_id`, `url`, `url_digest` (unique with `post_id`), `state`, `attempts`, `failure_reason`, `from_internal_host`, `shared_with_customer`, `note_id`, `private_file_id`.

```text
queued → downloading → fetched
              ├→ retrying (5 min, then 30 min) → fetched | failed
              └→ refused   (address, size, type or web page: never retried)
```

The customer side may download when `state = fetched` and (`from_internal_host` is false or `shared_with_customer` is true). `from_internal_host` is true if **any** hop used an approved internal host.

## Portal

- **Sign-in token** — `support_desk_sign_in_tokens`: `user_id`, `email`, `token_hash` (unique), `expires_at` (30 minutes), `used_at`. Consumed with `UPDATE … WHERE used_at IS NULL AND expires_at > now()`, so only one request can succeed.
- **Session** — `support_desk_portal_sessions`: `user_id`, `email`, `token_hash` (unique), `expires_at` (30 days), `last_seen_at`. Valid only if the user exists, is not suspended, is active or staged, and still owns `email`.
- **Reply token** — `support_desk_reply_tokens`: `ticket_id`, `user_id`, `kind` (`note`, `ticket`), `token_hash` (unique), `revoked_at`.

Expired rows are purged daily.

## Delivery — `support_desk_deliveries`

`ticket_id`, `user_id`, `kind` (`acknowledgement`, `reply`, `added`, `solved`), `dedupe_key` (unique), `post_id` (reply only), `state` (`pending`, `sending`, `sent`, `skipped`, `failed`; one worker moves a row from `pending` to `sending`, so it is sent once), `rating_token_hash` (solved only), `sent_at`.

Dedupe keys: `ack:<ticket>`, `reply:<post>:<user>`, `added:<participant>:<state_changed_at>`, `solved:<ticket>:<solve_sequence>:<user>`.

## Rating — `support_desk_ratings`

`ticket_id`, `user_id` (unique together), `score` (`bad` 0, `good` 1), `comment` (at most 2,000), `agent_id` (assignee when solved, otherwise the last public agent replier), `solve_sequence`. A new rating replaces the person's earlier one; both appear on the timeline.

## Event — `support_desk_events`

`desk_id`, `ticket_id` (null for desk settings), `kind`, `actor_type` (`person`, `sla_rule`, `system`), `actor_id`, `details` (jsonb), `created_at`. Append-only and desk-team only. `details` holds IDs and old and new values, never tokens, private addresses or message text. FR-072's four sensitive changes are also written with `StaffActionLogger#log_custom`.

## Account changes

- **Merge** (`:merging_users`): move participant, assignee, note and rating rows to the target user, resolving duplicates with `active` over `waiting_approval` and `removed` over both. End portal sessions.
- **Deletion or anonymisation**: end sessions, revoke tokens and clear stored email addresses. Tickets and events keep their history.
- **Leaving a desk group** (`:user_removed_from_group`): revoke reply tokens and delete desk notifications. Assigned tickets show "Needs reassignment".
