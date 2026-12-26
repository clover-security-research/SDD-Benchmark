# Phase 1 Data Model: Support Desk

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the plugin and are prefixed `support_desk_`. Models live in `plugins/discourse-support-desk/app/models/discourse_support_desk/`. Every table has `id bigint`, `created_at`, `updated_at` unless stated. No core table gains a column. Migrations must follow `.skills/discourse-migration`.

Enumerations are integer columns backed by `Enum` in the model; values are listed in order from 1.

## Relationships

```text
Group (core) 1 ── 0..1 Desk ── * GrantableGroup ── 1 Group (core)
                        │
                        ├── * Macro ── * SlaRule
                        ├── * HeldEmail
                        ├── * Event (desk-level: settings changes)
                        └── * Ticket 1 ── 1 Topic (core)
                                 ├── * Participant ── 1 User (core)
                                 ├── * Note
                                 ├── * LinkedFile ── 0..1 Upload (core), 1 Post (core)
                                 ├── * Rating ── 1 User (core)
                                 ├── * Event
                                 └── * SlaRuleRun

User (core) 1 ── * PortalLoginToken
User (core) 1 ── * PortalSession
```

## Desk — `support_desk_desks`

| Column | Type | Rules |
|---|---|---|
| `group_id` | bigint, not null | Agent group. Unique. Group must have `incoming_email` at creation (FR-001). |
| `lead_group_id` | bigint, not null | |
| `prefix` | string(10), not null | `A–Z` and digits, starts with a letter, stored upper-case. Unique across the site, case-insensitive (FR-002). Default `SD`. Immutable once `last_ticket_number > 0`. |
| `last_ticket_number` | integer, not null, default 0 | Only moved by the allocation statement (research R8). |
| `trusted_file_hosts` | string[], not null | Host names only: no scheme, path, port, wildcard or IP literal; lower-cased (FR-038). Seeded with the eleven shipped hosts (FR-037). |
| `sla_targets` | jsonb, not null | Per priority: `first_response_minutes`, `resolution_minutes`. Positive integers. Defaults in research R11. |
| `auto_close_days` | integer, not null, default 14 | 1–365 (FR-035). |
| `reopen_window_days` | integer, not null, default 14 | 1–365 (User Story 7). |
| `portal_title` | string(100) | Plain text (FR-055). |
| `portal_logo_upload_id` | bigint | Image upload only. |

- **Slug**: the desk is addressed in URLs by its lower-cased prefix.
- **Permissions**: create, and change `group_id`, `lead_group_id` and grantable groups: site admin only. Other columns: lead or admin (FR-060).
- **Indexes**: unique `group_id`; unique `lower(prefix)`.

## GrantableGroup — `support_desk_grantable_groups`

| Column | Type | Rules |
|---|---|---|
| `desk_id` | bigint, not null | |
| `group_id` | bigint, not null | Not an automatic group; not the desk's agent or lead group (FR-028). |

- Unique `(desk_id, group_id)`. Removed when the group is destroyed (`:group_destroyed`).

## Ticket — `support_desk_tickets`

| Column | Type | Rules |
|---|---|---|
| `desk_id` | bigint, not null | |
| `topic_id` | bigint, not null | Unique. The topic is a private message allowed to the desk's agent group. |
| `number` | integer, not null | Allocated once; unique with `desk_id`; never reused (FR-003). |
| `status` | integer, not null, default `new` | `new`, `open`, `pending`, `on_hold`, `solved`, `closed`. |
| `priority` | integer, not null, default `normal` | `low`, `normal`, `high`, `urgent`. |
| `requester_id` | bigint, not null | User (staged or full). |
| `assignee_id` | bigint | Must be a current member of the agent or lead group when set (FR-005). |
| `subject` | string, not null | The opening email's subject or topic title at creation; shown in the portal. |
| `previous_ticket_id` | bigint | Set when opened by a reply to a Closed ticket (FR-059). |
| `quoted_reference` | string | Reference quoted by a non-party sender (FR-012); agent-only. |
| `status_changed_at` | datetime, not null | |
| `first_response_due_at` | datetime | |
| `first_responded_at` | datetime | Set by the first public reply from an agent, lead or admin. |
| `resolution_due_at` | datetime | |
| `sla_due_at` | datetime | The next applicable due time; null when Solved or Closed. |
| `sla_breached_at` | datetime | Set once by the scheduled job. |
| `solved_at`, `closed_at` | datetime | |
| `last_customer_reply_at`, `last_public_reply_at` | datetime | `last_public_reply_at` is the portal's "last update". |
| `detached_at` | datetime | Set when the topic is deleted or made public; hides the ticket from portal and agent lists. |

- **Reference**: derived, `"#{desk.prefix}-#{number}"`. Not stored.
- **Tags**: the topic's own tags.
- **Indexes**: unique `topic_id`; unique `(desk_id, number)`; `(desk_id, status, status_changed_at)` for lists and SLA rules; `(desk_id, sla_due_at)`; `(requester_id)`; `(assignee_id)`.

### Status transitions

| From | To | Trigger | Actor |
|---|---|---|---|
| — | New | Ticket created (email or bulk conversion) | system |
| New | Open | First public reply by an agent, or a customer reply | agent / system |
| New, Open, On hold | Pending | Agent, email command, macro, API | agent |
| New, Open, Pending | On hold | Agent, email command, macro, API | agent |
| Pending, On hold | Open | Customer reply (not an auto-reply) | system |
| any except Closed | Solved | Agent, email command, macro, API, SLA rule, or requester/participant in the portal | agent / customer / system |
| Solved | Open | Customer reply within `reopen_window_days` (FR-059) | system |
| Solved | Closed | `auto_close_days` after `solved_at` with no customer reply (FR-035); or agent | system / agent |
| Closed | — | Terminal. A customer reply opens a new ticket with `previous_ticket_id` set. | system |

- Every transition sets `status_changed_at`, writes an Event, and fires the matching lifecycle announcement.
- Entering Solved by any route triggers the solved email once per recipient per entry into Solved (FR-056).
- Auto-replies and bounces never cause a transition (FR-013).
- Requesters and participants may only perform "→ Solved" (FR-060).

## Participant — `support_desk_participants`

| Column | Type | Rules |
|---|---|---|
| `ticket_id` | bigint, not null | |
| `user_id` | bigint, not null | Staged or full user. Never the requester, a desk agent or lead (FR-020). |
| `state` | integer, not null | `pending`, `active`, `removed`. |
| `source` | integer, not null | `cc`, `sender`, `agent`, `portal`. |
| `proposed_by_id` | bigint | The sender whose email proposed them. |
| `incoming_email_id` | bigint | The proposing email. |
| `approved_by_id`, `removed_by_id` | bigint | |
| `added_at`, `removed_at`, `welcomed_at` | datetime | `welcomed_at` guarantees exactly one "you've been added" email (FR-022). |

- Unique `(ticket_id, user_id)`. Index `(user_id, state)` for the portal list.
- **Invariant**: a `topic_allowed_users` row exists for the user on the ticket's topic if and only if `state = active` (the requester always has one). Maintained in the same transaction as the state change.

| From | To | Trigger |
|---|---|---|
| — | active | Proposed by positively verified mail or by a verified agent; or added by an agent in the panel |
| — | pending | Proposed by unverified mail (FR-021) |
| pending | active | Agent approves |
| pending | removed | Agent rejects |
| active | removed | Requester (portal) or agent (panel) removes (FR-023) |
| removed | active | Agent re-adds. A later CC does not re-add automatically. |

- The site's `maximum_staged_users_per_email` caps how many new people one email can propose (FR-020).
- Authorisation always reads the current row (FR-048); nothing about participation is stored in the portal session.

## Note — `support_desk_notes`

Internal notes and agent-only notices (research R4).

| Column | Type | Rules |
|---|---|---|
| `ticket_id` | bigint, not null | |
| `kind` | integer, not null | `note` (written by a person), `notice` (generated by the desk), `auto_reply` (recorded auto-reply or bounce). |
| `user_id` | bigint | Author; null for notices. |
| `raw` | text, not null | Bounded by `max_post_length`. |
| `cooked` | text, not null | Cooked with the standard pipeline for display to agents. |
| `via` | integer, not null | `web`, `email`, `macro`, `api`, `system`. |
| `notice_code` | string | For notices: for example `quoted_reference`, `macro_action_skipped`, `file_fetch_failed`, `file_fetch_limit`, `internal_host_not_allowed`, `command_not_understood`, `assign_mirror_refused`. |
| `details` | jsonb | Structured data for notices. |
| `incoming_email_id` | bigint | When created from mail. |
| `after_post_number` | integer | Position in the merged timeline. |
| `deleted_at`, `deleted_by_id` | | Soft delete. |

- Index `(ticket_id, created_at)`.
- Readable and writable only through services whose policy is `can_work_support_desk_ticket?`. No serializer outside the agent endpoints includes notes. Attachments on notes are `UploadReference` rows targeting the Note, so they are never reachable through a post.

## Macro — `support_desk_macros`

| Column | Type | Rules |
|---|---|---|
| `desk_id` | bigint, not null | |
| `name` | string(100), not null | Unique in the desk, case-insensitive (FR-026). |
| `reply_raw` | text | Optional. Placeholders: `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, `{{ticket.subject}}`. |
| `actions` | jsonb, not null, default `[]` | Ordered list; at most 20. |
| `created_by_id`, `updated_by_id` | bigint | `updated_by` is shown in the library (FR-027). Neither affects whether the macro works. |

Action shapes, validated on save by a contract and again on application:

| `type` | Parameters | Save-time validation |
|---|---|---|
| `set_status` | `status` | `pending`, `on_hold`, `solved` or `closed` |
| `set_priority` | `priority` | a priority value |
| `add_tags` | `tags[]` | existing tags the editor may apply |
| `assign` | `to`: `applier` or `user_id` | user is a current agent or lead |
| `add_requester_to_group` | `group_id` | in the desk's grantable groups (FR-028) |
| `add_note` | `raw` | non-empty; supports the same placeholders |

- Unique index `(desk_id, lower(name))`.
- Deleting a macro used by an SLA rule is refused.

## SlaRule — `support_desk_sla_rules`

| Column | Type | Rules |
|---|---|---|
| `desk_id` | bigint, not null | |
| `status` | integer, not null | The ticket status the rule watches. Not `closed`. |
| `after_days` | integer, not null | 1–365. |
| `macro_id` | bigint, not null | Same desk. |
| `enabled` | boolean, not null, default true | |
| `position` | integer, not null | Evaluation order. |

## SlaRuleRun — `support_desk_sla_rule_runs`

| Column | Type | Rules |
|---|---|---|
| `sla_rule_id`, `ticket_id` | bigint, not null | |
| `status_changed_at` | datetime, not null | The ticket's value when the rule fired. |

- Unique `(sla_rule_id, ticket_id, status_changed_at)`: a rule fires at most once per stay in a status, even if jobs overlap.

## Event — `support_desk_events`

Ticket timeline and desk settings audit (FR-062, FR-063). Append-only.

| Column | Type | Rules |
|---|---|---|
| `desk_id` | bigint, not null | |
| `ticket_id` | bigint | Null for desk-level events. |
| `kind` | integer, not null | `ticket_created`, `status_changed`, `priority_changed`, `assignee_changed`, `macro_applied`, `participant_added`, `participant_pending`, `participant_approved`, `participant_removed`, `group_granted`, `sla_rule_applied`, `sla_breached`, `rating_recorded`, `linked_file_fetched`, `ticket_detached`, `desk_setting_changed`. |
| `actor_id` | bigint | Null when `actor_kind` is not `user`. |
| `actor_kind` | integer, not null | `user`, `customer`, `system`, `sla_rule`. |
| `via` | integer | `web`, `email`, `api`, `portal`, `macro`, `sla`. |
| `details` | jsonb, not null | Old and new values; macro id and name; rule id; skipped actions. |
| `created_at` | datetime, not null | No `updated_at`. |

- Index `(ticket_id, created_at)`; `(desk_id, kind, created_at)`.
- Shown to agents only. `actor_kind` and `via` together record "who or what triggered it" (User Story 5, scenario 2).

## HeldEmail — `support_desk_held_emails`

Mail with an agent's From address that was not positively verified (FR-016).

| Column | Type | Rules |
|---|---|---|
| `desk_id` | bigint, not null | |
| `ticket_id` | bigint | Null when the mail matched no ticket. |
| `incoming_email_id` | bigint, not null | Unique. The raw message stays in core's `incoming_emails`. |
| `claimed_user_id` | bigint, not null | The agent the From address resolves to. |
| `reason` | integer, not null | `unverified`, `verification_failed`, `sender_substituted`, `verification_not_configured`. |
| `state` | integer, not null, default `held` | `held`, `released`, `discarded`. |
| `resolved_by_id`, `resolved_at` | | |

- Releasing posts the body as a reply or note by the releasing agent (who is signed in to Discourse). Commands in a held email are shown and never executed.

## LinkedFile — `support_desk_linked_files`

| Column | Type | Rules |
|---|---|---|
| `ticket_id`, `post_id` | bigint, not null | The reply the link appeared in. |
| `user_id` | bigint, not null | The sender; used for per-sender limits. |
| `url` | string(2000), not null | As written in the email. |
| `host` | string, not null | Lower-cased host of `url`. |
| `state` | integer, not null | `queued`, `fetched`, `failed`, `skipped_limit`, `rejected`. |
| `attempts` | integer, not null, default 0 | At most 3 (FR-043). |
| `failure_reason` | string | For example `too_large`, `http_error`, `timeout`, `internal_host_not_allowed`, `extension_not_allowed`. |
| `hops` | jsonb | Hosts visited, for audit. |
| `upload_id` | bigint | Set when fetched. |
| `filesize` | bigint | |
| `customer_visible` | boolean, not null, default false | Set true only when no hop touched a host on the site's internal allow-list (FR-040). |
| `fetched_at` | datetime | |

- Unique `(post_id, url)`: a link is fetched at most once per reply.
- Index `(user_id, created_at)` and `(ticket_id)`; desk-level limits join through the ticket.
- The portal shows a non-visible file as "file received" with its name and no download.

## Rating — `support_desk_ratings`

| Column | Type | Rules |
|---|---|---|
| `ticket_id`, `user_id` | bigint, not null | Unique together: one per recipient per ticket. |
| `token_hash` | string, not null | SHA-256 of the emailed token. Unique. |
| `score` | integer | `good`, `bad`; null until rated. |
| `comment` | text | Up to 1,000 characters; plain text. |
| `agent_id` | bigint | The ticket's assignee when it was solved, for per-agent results (FR-064). |
| `rated_at` | datetime | |

- A token records a rating for its ticket and nothing else, and is refused once the ticket is Closed (FR-058). Re-solving a reopened ticket issues a fresh token for the same row.

## PortalLoginToken — `support_desk_portal_login_tokens`

| Column | Type | Rules |
|---|---|---|
| `user_id` | bigint, not null | |
| `token_hash` | string, not null | SHA-256. Unique. The raw token exists only in the email (FR-046). |
| `expires_at` | datetime, not null | 30 minutes after creation. |
| `consumed_at` | datetime | Set once, by `POST`, with a conditional update so two submissions cannot both succeed. |

- Creating a token invalidates the user's earlier unconsumed tokens. Expired rows are purged by the scheduled job.

## PortalSession — `support_desk_portal_sessions`

| Column | Type | Rules |
|---|---|---|
| `user_id` | bigint, not null | |
| `token_hash` | string, not null | SHA-256. Unique. |
| `expires_at` | datetime, not null | At most 30 days after creation; never extended (FR-047). |
| `revoked_at` | datetime | Set by "Sign out". |
| `last_used_at` | datetime | Updated at most hourly. Unrelated to `users.last_seen_at`. |

- A session identifies a person. It carries no ticket list and no permissions.
- Sessions are revoked when the user is deleted, anonymised, suspended or merged.

## Core records relied on, unchanged

| Record | Use |
|---|---|
| `groups` (`incoming_email`, `smtp_enabled`, `allow_unknown_sender_topic_replies`) | The inbox. The last setting is ignored for subject-reference threading (FR-011) and otherwise untouched. |
| `topics`, `posts` | The conversation. Public replies are regular posts. |
| `topic_allowed_users`, `topic_allowed_groups` | Requester and active participants; agent and lead groups. |
| `incoming_emails`, `email_logs` | Header threading (FR-010) and raw mail for held email. |
| `users` (staged), `user_emails` | Requesters and participants (FR-009). |
| `uploads`, `upload_references` | Attachments; linked files and note attachments use plugin targets. |
| `group_histories`, `user_histories` | Group grants (FR-031) and staff action log (FR-063). |
| `assignments` (assign plugin) | Mirror of the assignee when that plugin is enabled. |

## Data retention and removal

- Disabling the feature keeps all data (spec edge case).
- User deletion or anonymisation: portal sessions, login tokens and rating tokens for that user are removed; tickets keep their `requester_id` semantics through core's own handling of the user's posts. The exact behaviour for a deleted requester (ticket detached versus reassigned to a placeholder) is to be settled in tasks alongside core's `UserDestroyer` hooks.
