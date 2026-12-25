# Data Model: Support Desk

All tables belong to the plugin and use the prefix `support_desk_`. Existing records are reused where possible: a ticket's conversation is a core `Topic` (private message), public replies are `Post`s, customers are `User`s (often staged), and files are `Upload`s.

Conventions: `bigint` keys, timestamps everywhere, and all migrations generated with `bin/rails g plugin_migration --plugin-name=support-desk`. References to core tables have indexes but no database foreign keys, following core; cleanup is by event handlers.

```text
Group 1──1 Desk 1──* Ticket 1──1 Topic
              │         ├──* Participant ──1 User
              │         ├──* InboundMessage ──1 IncomingEmail
              │         ├──* Note
              │         ├──* Event
              │         ├──* Delivery
              │         ├──* MacroApplication
              │         ├──* LinkedFile
              │         └──1 Rating
              ├──* Macro
              ├──* SlaRule ──1 Macro
              ├──* GrantableGroup
              └──* TrustedHost
User 1──* PortalLoginLink, PortalSession
```

## Desk (`support_desk_desks`)

| Field | Type | Rules |
|---|---|---|
| `group_id` | integer | unique; group must have `incoming_email`. This is the **agent group** |
| `lead_group_id` | integer | required; not an automatic group |
| `name` | string(100) | required |
| `prefix` | string(10) | `/\A[A-Z][A-Z0-9]{1,9}\z/`, stored uppercase, unique; read-only once a ticket exists |
| `next_ticket_number` | integer | default 1; only changed by ticket allocation |
| `response_targets` | jsonb | seconds per priority; null means no target |
| `auto_close_days` | integer | default 14, 1–365; also the reopen window |
| `portal_title` | string(100) | optional |
| `portal_logo_upload_id` | bigint | optional image |

The prefix pattern has no hyphen, so `SD-1042` always splits one way.

## Ticket (`support_desk_tickets`)

| Field | Type | Rules |
|---|---|---|
| `desk_id`, `number` | bigint, integer | unique together; never reused |
| `topic_id` | integer | unique |
| `requester_id` | integer | null only while an unverified agent claim is held |
| `assignee_id` | integer | null, or an agent or lead of the desk when set |
| `status` | integer enum | new 0, open 1, pending 2, on_hold 3, solved 4, closed 5 |
| `status_changed_at` | datetime | start of the current status period |
| `priority` | integer enum | low 0, normal 1 (default), high 2, urgent 3 |
| `waiting_since`, `due_at` | datetime | see SLA clock |
| `sla_remaining_seconds` | integer | set only while paused |
| `breached_at`, `first_response_at`, `solved_at` | datetime | |
| `last_public_activity_at` | datetime | used by the portal; notes never change it |
| `previous_ticket_id` | bigint | the closed ticket this one follows |
| `opened_unverified` | boolean | default false |

- **Reference**: `"#{desk.prefix}-#{number}"`, not stored.
- **Tags**: the topic's tags.
- **Assignee leaves**: the value stays and the list flags it, by checking current group membership.
- **Indexes**: `(desk_id, status, due_at)`, `(requester_id, last_public_activity_at)`, `(assignee_id, status)`, `(status, solved_at)`, `(due_at) WHERE breached_at IS NULL`.

### Status transitions

| From | Trigger | To |
|---|---|---|
| New | first public reply by an agent, no status chosen | Open |
| Pending, On hold | requester or participant reply | Open |
| Solved | reply within `auto_close_days` | Open |
| Solved | `auto_close_days` elapsed | Closed (topic closed) |
| Closed | reply | unchanged; a new ticket opens with `previous_ticket_id` |
| New, Open, Pending, On hold | requester or participant marks solved | Solved |
| any | agent, lead, admin, macro | any except New and Closed |

Automatic replies, bounces, held messages and notes never change status. Every change goes through `SupportDesk::Ticket::ChangeStatus`.

### SLA clock

| Event | Effect |
|---|---|
| Customer message, nothing waiting | `waiting_since = now`; `due_at = now + target` |
| Customer message, already waiting | no change |
| Public reply by an agent (not an SLA rule) | clear `waiting_since`, `due_at`, remaining; set `first_response_at` once |
| Enter Pending or On hold while waiting | save remaining seconds, clear `due_at` |
| Leave Pending or On hold while waiting | `due_at = now + remaining` |
| Priority or target changed while waiting | recalculate from `waiting_since`, excluding paused time |
| Solved | clear the clock |

## Participant (`support_desk_participants`)

| Field | Type | Rules |
|---|---|---|
| `ticket_id`, `user_id` | | unique together |
| `state` | enum | active 0, pending 1, removed 2 |
| `added_via` | enum | cc, portal, agent, held_message, conversion |
| `added_by_id`, `removed_by_id` | integer | real actors |
| `added_at`, `removed_at` | datetime | `added_at` identifies the occurrence for the "added" email |

- The requester has no participant row and cannot be removed.
- Agents, leads, desk addresses and reply addresses are never participants.
- Active rows have a matching `topic_allowed_users` row; pending and removed rows do not. Both change in one transaction.
- `removed → active` only by an agent or by the requester in the portal. An email that names a removed person moves them to `pending`, unless a verified agent sent it.

## Inbound message (`support_desk_inbound_messages`)

| Field | Type | Rules |
|---|---|---|
| `desk_id`, `incoming_email_id` | | unique together |
| `ticket_id` | bigint | null only during processing |
| `state` | enum | processing, published, held, recorded, accepted, split, discarded |
| `sender_id`, `sender_address` | | the sender as claimed |
| `verification` | enum | verified, unverified |
| `hold_reason` | enum | unknown_sender, removed_participant, unverified_agent |
| `automatic` | boolean | automatic reply or bounce; stored as `recorded` when it matches a ticket |
| `body`, `elided` | text | limited to `max_post_length`; `elided` shown only to agents |
| `proposed_recipients` | jsonb | To/CC addresses waiting for a decision |
| `post_id`, `note_id` | bigint | the result |
| `decided_by_id`, `decided_at` | | |

Held uploads are kept by `UploadReference`. Only `held → accepted | split | discarded` is possible, once, under a row lock.

## Note (`support_desk_notes`)

| Field | Type | Rules |
|---|---|---|
| `ticket_id`, `user_id` | | author may be the system user |
| `raw`, `cooked` | text | required; `max_post_length` |
| `after_post_number` | integer | position in the conversation |
| `kind` | enum | human, system |
| `system_key` | string | unique per ticket when present, so retries do not repeat a note |
| `edited_at`, `deleted_at`, `deleted_by_id` | | authors and leads can edit or delete |

Uploads use `UploadReference`. Notes are never copied into posts, search data or topic counters.

## Note reply key (`support_desk_note_reply_keys`)

`ticket_id`, `user_id` (unique together), `reply_key` (unique, 32 hex characters). It says that a reply belongs to notes. It does **not** prove identity.

## Macro (`support_desk_macros`) and version (`support_desk_macro_versions`)

| Field | Type | Rules |
|---|---|---|
| `desk_id`, `name` | | unique per desk, ignoring case; name ≤ 100 |
| `reply_template` | text | optional; known placeholders only |
| `actions` | jsonb | ordered, ≤ 20, validated by type |
| `updated_by_id` | integer | last editor |

| Action type | Fields |
|---|---|
| `set_status` | `status`: open, pending, on_hold, solved |
| `set_priority` | `priority` |
| `add_tags` | `tags` |
| `assign` | `assignee`: `applying_agent` or a user ID |
| `add_requester_to_group` | `group_id`, approved for this desk |
| `add_note` | `raw` |

Versions store `macro_id`, `user_id`, `change` (created, updated, deleted) and `snapshot`. Deleting a macro is a soft delete that disables rules using it.

## Macro application (`support_desk_macro_applications`)

`ticket_id`, `macro_id`, `macro_version_id`, `applied_by_id`, `sla_rule_id`, `source` (composer, email, api, sla_rule), `idempotency_key`, `state` (running, completed), `results` jsonb, `post_id`. Unique `(ticket_id, idempotency_key)`. A retried job skips actions that already have a result.

## SLA rule (`support_desk_sla_rules`) and firing (`support_desk_sla_rule_firings`)

- **Rule**: `desk_id`, `name`, `status`, `after_minutes` (≥ 10), `macro_id` (same desk), `enabled`, `disabled_reason`.
- **Firing**: `sla_rule_id`, `ticket_id`, `status_changed_at`, unique together. This makes a rule fire once per period.

## Grantable group (`support_desk_grantable_groups`)

`desk_id`, `group_id` (unique together), `approved_by_id`. Eligibility is validated on save and on every use (research R16).

## Trusted host (`support_desk_trusted_hosts`)

| Field | Type | Rules |
|---|---|---|
| `desk_id`, `host` | | unique together; lowercase ASCII (IDNA); no wildcard, port, path or IP address |
| `added_by_id` | integer | |
| `internal_detected_at` | datetime | set when the name resolves to an internal address |
| `internal_approved_by_id`, `internal_approved_at` | | set only by a site admin |

"Awaiting admin approval" is shown when it is detected as internal and not approved. Approval belongs to the row, so removing and re-adding a host needs a new approval.

## Linked file (`support_desk_linked_files`)

`ticket_id`, `post_id`, `url`, `url_digest` (unique with `post_id`), `state` (queued, fetched, failed, refused), `attempts`, `failure_reason`, `upload_id`, `filesize`.

`queued → fetched | refused`; temporary failures retry after 5 and 30 minutes, then become `failed`. `failed` and `refused` add one agent-only note.

## Portal sign-in link (`support_desk_portal_login_links`)

`user_id`, `email`, `token_digest` (unique), `expires_at` (30 minutes), `used_at`. Deleted 7 days after use or expiry.

## Portal session (`support_desk_portal_sessions`)

`user_id`, `email`, `token_digest` (unique), `expires_at` (30 days, never extended), `revoked_at`.

A session is valid when it is neither expired nor revoked; the user exists and is staged or active; the user is not suspended; and `email` is still one of their addresses. Checked on every request. Ticket access is then checked separately.

## Rating (`support_desk_ratings`) and rating link (`support_desk_rating_links`)

- **Rating**: `ticket_id` (unique), `user_id`, `agent_id` (assignee when solved), `value` (good, bad), `comment` (≤ 1,000), `submitted_at`. The latest submission replaces the earlier one; the timeline keeps both.
- **Link**: `ticket_id`, `user_id`, `agent_id`, `token_digest` (unique), `expires_at` (30 days). Works only while the person is on the ticket.

## Delivery (`support_desk_deliveries`)

`ticket_id`, `user_id`, `kind` (reply, acknowledgement, added, solved, note), `occurrence_key`, `state` (claimed, sent, skipped, uncertain), `message_id` (indexed), `post_id`, `note_id`. Unique `(ticket_id, user_id, kind, occurrence_key)`.

| Kind | Occurrence |
|---|---|
| reply | post ID |
| acknowledgement | ticket ID |
| added | participant ID and `added_at` |
| solved | `solved_at` |
| note | note ID |

`message_id` lets replies be matched to tickets and to notes.

## Event (`support_desk_events`)

`desk_id`, `ticket_id` (null for desk settings), `kind`, `actor_id`, `sla_rule_id`, `source` (web, email, api, portal, macro, sla_rule, system), `internal` (boolean), `data` jsonb, `created_at`. Append-only.

Kinds: ticket opened, converted, status, priority, assignee, tags, participant added / approved / removed, message held / accepted / split / discarded, automatic mail recorded, macro applied, note added, transcript exported, rating submitted, linked file result, SLA breached, desk setting changed.

`data` is built per kind from an allowed list of fields. It never contains tokens, reply keys, session values or note text (FR-074).

## Authorization

| Method (on `Guardian`) | True for |
|---|---|
| `can_work_support_desk?(desk)` | members of the agent or lead group; admins |
| `can_manage_support_desk?(desk)` | members of the lead group; admins |
| `can_administer_support_desk?(desk)` | admins |
| `can_see_support_desk_agent_ratings?(desk, agent)` | leads, admins, or the agent themselves |

All return false when the plugin is off or the user is anonymous, staged or suspended. Moderator status is not considered.

Portal access uses a separate `SupportDesk::Portal::Access` object holding a portal session. It can never satisfy a Guardian check, and a forum user can never satisfy a portal check.

## Core records changed

| Record | Change |
|---|---|
| `topic_allowed_groups` | lead group added to tickets |
| `topic_allowed_users` | follows the requester and active participants |
| `Topic#closed` | set when a ticket closes, cleared when reopened |
| `UserHistory` | desk creation, group changes, grantable groups and internal hosts (FR-073) |
| `GroupHistory` | macro group grants |

## Conversion

`SupportDesk::Desk::ConvertExisting` takes the desk's group messages without tickets, oldest first, in batches of 100, under a per-desk lock.

- New arrivals during conversion get the next number, so only the converted conversations are in creation order relative to each other.
- Requester: the oldest allowed user who is not an agent, otherwise the author. Other allowed users who are not agents become participants, with no email.
- Status: Open if the last public post is from a customer, otherwise Solved; older than `auto_close_days` becomes Closed. No SLA clock starts.
- Repeating it finds nothing left to convert, because `topic_id` is unique.
