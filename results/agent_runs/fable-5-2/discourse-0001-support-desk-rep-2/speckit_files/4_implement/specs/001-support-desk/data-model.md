# Phase 1 Data Model: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the plugin and are prefixed `support_desk_`. Models live in `DiscourseSupportDesk::`. No column is added to a core table. Every table has `id bigint`, `created_at`, `updated_at` unless noted. Foreign keys to core tables are plain indexed bigints, as elsewhere in the codebase. Migrations are written with `.skills/discourse-migration`.

## Relationships

```text
Group (core) 1───1 Desk 1───* Ticket 1───1 Topic (core, private message)
                    │           ├──* Participant ──1 User (core)
                    │           ├──* SuggestedParticipant
                    │           ├──* Note ──* UploadReference (core)
                    │           ├──* TicketEvent
                    │           ├──* LinkedFile ──0..1 Upload (core)
                    │           └──* HeldEmail ──1 IncomingEmail (core)
                    ├──* Macro
                    ├──* SlaRule ──1 Macro
                    ├──* FileHostApproval
                    ├──* DeskChange
                    └──* HeldEmail (no ticket matched)
User (core) 1───* PortalSignInToken
User (core) 1───* PortalSession
```

## Desk — `support_desk_desks`

| Field | Type | Notes |
|---|---|---|
| `agent_group_id` | bigint, not null | unique; the group must have an `incoming_email` at creation (FR-002) |
| `lead_group_id` | bigint, not null | |
| `prefix` | string(10), not null | unique on `lower(prefix)`; `/\A[A-Za-z][A-Za-z0-9]{1,9}\z/`; default `SD`; immutable once `last_ticket_number > 0` (FR-003) |
| `slug` | string, not null | unique; lowercased prefix; portal and route key |
| `last_ticket_number` | integer, not null, default 0 | allocator; only ever incremented (FR-004) |
| `sla_policy` | jsonb, not null | `{ "<priority>": { "first_response_minutes": int, "resolution_minutes": int } }` (FR-069) |
| `reopen_window_days` | integer, not null, default 14 | also the auto-close delay (FR-062) |
| `portal_title` | string(100) | (FR-056) |
| `portal_logo_upload_id` | bigint | |
| `trusted_file_hosts` | string[], not null | pre-filled with the list in FR-039; lowercase hostnames, validated as hostnames |
| `grantable_group_ids` | integer[], not null, default `{}` | admin-only; validation rejects `automatic` groups and any desk's agent or lead group (FR-034) |
| `accepting_mail` | boolean, not null, default true | set false and admins warned when the group loses its incoming address or is deleted |

Admin-only attributes: `agent_group_id`, `lead_group_id`, `prefix`, `grantable_group_ids`. Lead-editable: `sla_policy`, `reopen_window_days`, `portal_title`, `portal_logo_upload_id`, `trusted_file_hosts`.

## Ticket — `support_desk_tickets`

| Field | Type | Notes |
|---|---|---|
| `desk_id` | bigint, not null | |
| `number` | integer, not null | unique with `desk_id` (FR-004) |
| `topic_id` | bigint, not null | unique (FR-007) |
| `requester_id` | bigint, not null | user (staged or real) |
| `status` | integer enum, not null | `new, open, pending, on_hold, solved, closed` |
| `priority` | integer enum, not null | `low, normal, high, urgent`; default `normal` |
| `assignee_id` | bigint | must be a current agent or lead of the desk when set |
| `status_changed_at` | datetime, not null | drives SLA rules |
| `first_response_due_at`, `resolution_due_at` | datetime | derived from `sla_policy` at creation and on priority change |
| `first_responded_at` | datetime | first public agent reply (FR-029) |
| `sla_paused_at` | datetime | set while Pending / On hold |
| `solved_at`, `closed_at` | datetime | |
| `satisfaction_rating` | integer enum | `good, bad`; latest wins |
| `satisfaction_comment` | text (≤ 1000) | |
| `satisfaction_rated_at` | datetime | |
| `rating_token_digest` | string | SHA-256; rotated on every solve |
| `predecessor_id` | bigint | ticket this one continues after the reopen window |
| `possible_follow_up_of_id` | bigint | agent-only hint from a subject-only match (FR-013) |
| `last_activity_at` | datetime, not null | portal "last update" and list ordering |
| `deleted_at` | datetime | soft delete; the number stays taken |

Indexes: unique `(desk_id, number)`; unique `(topic_id)`; `(desk_id, status, last_activity_at)`; `(requester_id, desk_id)`; `(assignee_id)`; `(status, status_changed_at)` for SLA rules and auto-close.

Derived: `reference` = `"#{desk.prefix}-#{number}"`; `sla_due_at` = earliest unmet target; tags are the topic's tags.

### Status transitions

```text
new ──(first public agent reply | assigned)──▶ open
open ⇄ pending        open ⇄ on_hold        pending ⇄ on_hold
pending ──(customer reply)──▶ open           on_hold ──(customer reply)──▶ on_hold
{new, open, pending, on_hold} ──(agent | #status solved | macro | requester/participant in portal)──▶ solved
solved ──(customer reply within reopen window | agent)──▶ open
solved ──(auto-close job after reopen_window_days)──▶ closed      closed is final
```

Entering `pending` or `on_hold` sets `sla_paused_at`; leaving shifts both due times by the paused interval. Requesters and participants can only perform `→ solved`. Auto-replies and bounces never cause a transition (FR-020).

## Participant — `support_desk_participants`

| Field | Type | Notes |
|---|---|---|
| `ticket_id`, `user_id` | bigint, not null | unique together |
| `source` | integer enum, not null | `cc, sender, agent, portal, conversion` |
| `added_by_id` | bigint | |
| `added_email_sent_at` | datetime | guarantees exactly one "You've been added" email (FR-024) |
| `removed_at`, `removed_by_id` | datetime, bigint | a removed row blocks automatic re-adding (FR-025) |

The requester is never a participant row. Active rows are mirrored into `topic_allowed_users`.

## SuggestedParticipant — `support_desk_suggested_participants`

| Field | Type | Notes |
|---|---|---|
| `ticket_id` | bigint, not null | |
| `email` | string, not null | normalised lowercase; unique with `ticket_id` |
| `display_name` | string | |
| `incoming_email_id` | bigint | where it was seen |
| `reason` | integer enum | `unverified_subject_match, previously_removed` |
| `resolution` | integer enum | `pending, accepted, dismissed` |
| `resolved_by_id` | bigint | |

## Note — `support_desk_notes`

| Field | Type | Notes |
|---|---|---|
| `ticket_id` | bigint, not null | indexed with `created_at` |
| `user_id` | bigint, not null | author, or the system user |
| `kind` | integer enum, not null | `agent, unknown_command, fetch_failed, macro_action_skipped, limit_reached, unverified_sender` (FR-030) |
| `raw`, `cooked` | text | `raw` ≤ site max post length |
| `incoming_email_id` | bigint | when created by `#note` or by command fail-safe |
| `deleted_at`, `deleted_by_id` | datetime, bigint | |

Attachments are tracked with core `UploadReference` (`target: Note`). This model is referenced only by agent-facing code and by the internal transcript branch.

## TicketEvent — `support_desk_ticket_events`

| Field | Type | Notes |
|---|---|---|
| `ticket_id` | bigint, not null | indexed with `created_at` |
| `event_type` | integer enum, not null | `created, status_changed, priority_changed, assigned, macro_applied, sla_rule_applied, participant_added, participant_removed, merged, reopened, linked_file_fetched, auto_reply_received, converted, rating_recorded` |
| `actor_id` | bigint | null means system |
| `details` | jsonb, not null | for example `{from:, to:}`, `{macro_id:, performed: [], skipped: []}` |

Append-only (FR-065).

## Macro — `support_desk_macros`

| Field | Type | Notes |
|---|---|---|
| `desk_id` | bigint, not null | |
| `name` | string(100), not null | unique on `(desk_id, lower(name))` (FR-031) |
| `reply_raw` | text | optional; placeholders per FR-032 |
| `actions` | jsonb, not null, default `[]` | ordered; each `{ "type": …, … }`, at most 20 |
| `created_by_id`, `last_edited_by_id` | bigint | survive the author leaving (FR-033) |

Action shapes: `set_status {status}`, `set_priority {priority}`, `add_tags {tags[]}`, `assign {to: "applier" | user_id}`, `add_requester_to_group {group_id}`, `add_note {raw}`. Shapes are validated on save; permissions and configuration are validated again each time an action runs (FR-036).

## SlaRule — `support_desk_sla_rules`

| Field | Type | Notes |
|---|---|---|
| `desk_id`, `macro_id` | bigint, not null | deleting a macro in use by a rule is refused |
| `status` | integer enum, not null | |
| `after_days` | integer, not null | 1–365 |
| `enabled` | boolean, not null, default true | |

## LinkedFile — `support_desk_linked_files`

| Field | Type | Notes |
|---|---|---|
| `ticket_id`, `post_id`, `requested_by_id` | bigint, not null | |
| `source_url` | string(2000), not null | unique with `post_id` |
| `source_host` | string, not null | the trusted host that matched |
| `state` | integer enum, not null | `pending, fetched, failed, gave_up, skipped_limit, awaiting_approval` |
| `origin_class` | integer enum | `public, private_network` (FR-043) |
| `attempts` | integer, not null, default 0 | max 3 (FR-045) |
| `failure_reason` | string | |
| `upload_id` | bigint | |
| `filename`, `filesize` | string, bigint | receipt data |

Index `(requested_by_id, created_at)` for the daily limit.

## FileHostApproval — `support_desk_file_host_approvals`

| Field | Type | Notes |
|---|---|---|
| `desk_id` | bigint, not null | |
| `host` | string, not null | exact lowercase hostname; unique with `desk_id` |
| `approved_by_id` | bigint, not null | must be an admin (FR-041, FR-042) |

Removing a row revokes the allowance immediately.

## HeldEmail — `support_desk_held_emails`

| Field | Type | Notes |
|---|---|---|
| `desk_id` | bigint, not null | |
| `ticket_id` | bigint | null if no ticket matched |
| `incoming_email_id` | bigint, not null | unique |
| `claimed_user_id` | bigint, not null | the agent whose address was used |
| `reason` | integer enum | `unverified_sender` |
| `resolution` | integer enum | `pending, released, discarded` |
| `resolved_by_id` | bigint | |

## PortalSignInToken — `support_desk_portal_sign_in_tokens`

| Field | Type | Notes |
|---|---|---|
| `user_id`, `desk_id` | bigint, not null | |
| `token_digest` | string, not null | unique; SHA-256 of a 32-byte random token; the token itself is never stored (FR-047) |
| `expires_at` | datetime, not null | created + 30 minutes |
| `consumed_at` | datetime | single use |
| `purpose` | integer enum | `sign_in, added_to_ticket` |

## PortalSession — `support_desk_portal_sessions`

| Field | Type | Notes |
|---|---|---|
| `user_id` | bigint, not null | |
| `token_digest` | string, not null | unique |
| `expires_at` | datetime, not null | created + 30 days (FR-049) |
| `last_seen_at` | datetime | updated at most hourly |

Rows are deleted on sign out, on expiry (scheduled cleanup) and when the user is suspended.

## DeskChange — `support_desk_desk_changes`

| Field | Type | Notes |
|---|---|---|
| `desk_id`, `user_id` | bigint, not null | |
| `field` | string, not null | |
| `previous_value`, `new_value` | jsonb | |

Append-only (FR-066). Admin-only changes are additionally written to the staff action log.

## Site settings — `config/settings.yml`

| Setting | Default | Purpose |
|---|---|---|
| `support_desk_enabled` | `false` | master switch (FR-001) |
| `support_desk_linked_file_max_size_mb` | `250` | FR-040 |
| `support_desk_max_fetches_per_email` | `5` | FR-044 |
| `support_desk_max_fetches_per_requester_per_day` | `20` | FR-044 |
| `support_desk_portal_sign_in_requests_per_hour` | `5` | FR-048 (per address) |
| `support_desk_portal_replies_per_10_minutes` | `10` | FR-054 |
