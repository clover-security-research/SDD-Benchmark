# Contract: Agent, lead and admin API

Used by the Ember UI and by API keys (FR-064). Conventional Discourse plugin JSON endpoints; this is **not** a JSON:API Kit surface (research R21).

## Common rules

- Base path: `/support-desk`. All endpoints return 404 when `support_desk_enabled` is off.
- Authentication: forum session or API key. API key scopes: `support_desk:read` (all `GET`s below) and `support_desk:write` (everything else).
- Authorization is checked on every request against current group membership:
  - **agent** = member of the desk's agent or lead group, or admin → `can_work_support_desk_ticket?`
  - **lead** = member of the lead group, or admin → `can_manage_support_desk?`
  - **admin** = site admin → `can_administer_support_desks?`
- A desk or ticket the caller may not see returns **404** (not 403), so desk existence is not disclosed. An action the caller may see but not perform returns **403**.
- Validation failures: **422** `{ "errors": ["…"] }`.
- Status codes follow the repository convention: 201 with the resource on create, 200 with the resource on update, 204 on delete or bodiless action.
- No response in this file is ever served to a portal session, and none is produced by the portal controllers.

## Representations

**Ticket (list item)**: `id, reference, number, topic_id, subject, status, priority, assignee {id, username, avatar_template} | null, requester {id, username, name, email}, sla_due_at, sla_breached, last_activity_at, possible_follow_up_of {reference} | null, tags[]`

**Ticket (detail)** adds: `desk_id, first_response_due_at, resolution_due_at, first_responded_at, solved_at, satisfaction {rating, comment, rated_at} | null, predecessor {reference} | null, participants[] {user_id, name, email, source, added_at}, suggested_participants[] {id, email, display_name, reason}, linked_files[] {id, filename, filesize, state, origin_class, source_url, failure_reason, download_url | null}, held_emails[] {id, claimed_user, received_at, excerpt}, assignee_left_desk: boolean`

**Note**: `id, kind, cooked, raw (author or lead only), user {id, username, avatar_template}, created_at, uploads[]`

**Event**: `id, event_type, actor {id, username} | null, details, created_at`

**Macro**: `id, name, reply_raw, actions[], last_edited_by {id, username}, updated_at`

## Desks

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /desks` | agent | Desks the caller belongs to (admins: all) |
| `GET /desks/:desk_id` | agent | Desk with lead-editable settings; admin-only fields are included read-only (`grantable_groups`, `file_host_approvals`, hosts `awaiting_approval`) |
| `PUT /desks/:desk_id` | lead | Permitted: `sla_policy, reopen_window_days, portal_title, portal_logo_upload_id, trusted_file_hosts`. Any admin-only key in the body → 403. Each changed field is recorded (FR-066) |
| `GET /desks/:desk_id/changes` | lead | Setting change history |
| `GET /desks/:desk_id/dashboard` | agent | `tickets_by_status, sla_breaches, first_response_time {median, p90}, satisfaction {good, bad}`; `satisfaction_by_agent[]` for leads and admins, only the caller's own row for agents (FR-067) |
| `POST /desks/:desk_id/conversions` | lead | Body `{ topic_ids: [] }` (≤ 500, each a group-inbox message of the agent group without a ticket). 202; conversion runs in a job; no customer email is sent (FR-009) |

### Admin only — `/admin/plugins/discourse-support-desk`

| Method & path | Behaviour |
|---|---|
| `POST /desks` | Body `{ agent_group_id, lead_group_id, prefix? }`. 422 if the group has no incoming email address, already has a desk, or the prefix is invalid or taken. 201. Staff action log entry (FR-002, FR-066) |
| `PUT /desks/:desk_id` | Permitted: `agent_group_id, lead_group_id, prefix, grantable_group_ids`. Prefix change → 422 once the desk has a ticket. Automatic groups and desk agent/lead groups → 422 for `grantable_group_ids`. Staff action log entry |
| `POST /desks/:desk_id/file-host-approvals` | Body `{ host }`. 201. Staff action log entry (FR-041, FR-042) |
| `DELETE /desks/:desk_id/file-host-approvals/:id` | 204. Staff action log entry |

## Tickets

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /desks/:desk_id/tickets` | agent | Query: `status[]`, `priority[]`, `assignee` (`me`, `none`, user id), `q` (reference or subject text), `order` (`last_activity`, `sla_due`, `created`), `page`. 30 per page. `{ tickets: [], meta: { total, page } }` |
| `GET /tickets/:id` | agent | Detail. `:id` may be the numeric id or a reference (`SD-1042`) |
| `PUT /tickets/:id` | agent | Any of `status, priority, assignee_id` (`null` to unassign). `assignee_id` must be a current agent or lead of the desk → else 422. `closed` cannot be set or left by hand → 422. Each change writes a timeline event with the actor (FR-065) |
| `GET /tickets/:id/timeline` | agent | Notes and events merged, oldest first, paginated |
| `POST /tickets/:id/merge` | agent | Body `{ into_ticket_id }` (same desk). Moves the conversation into the target ticket, marks this one Closed with a `merged` event on both (FR-013) |
| `GET /tickets/:id/transcript.pdf` | agent | Internal transcript: every public reply and every note, marked internal (FR-059). `Content-Disposition: attachment`, `Cache-Control: no-store` |
| `GET /tickets/:id/linked-files/:file_id/download` | agent | Streams the fetched copy, including private-network copies (FR-043) |

Posting a public reply uses the normal post-creation endpoint on the ticket's topic. The optional parameter `support_desk_macro_id` on that request applies the macro's actions after the post is created (composer path, FR-035).

## Notes

| Method & path | Who | Behaviour |
|---|---|---|
| `POST /tickets/:id/notes` | agent | Body `{ raw, upload_ids? }`. 201 with the note. Never produces customer mail and never affects the SLA (FR-027–FR-029) |
| `PUT /tickets/:id/notes/:note_id` | author | Edit `raw` |
| `DELETE /tickets/:id/notes/:note_id` | author or lead | 204 |

## Participants

| Method & path | Who | Behaviour |
|---|---|---|
| `POST /tickets/:id/participants` | agent | Body `{ email }`. Creates an email-only user if needed; blocked or screened addresses → 422. Sends the "You've been added" email once (FR-024, FR-026) |
| `DELETE /tickets/:id/participants/:user_id` | agent | 204. The requester cannot be removed → 422 (FR-025) |
| `POST /tickets/:id/suggested-participants/:sid/accept` | agent | Adds the participant as above |
| `POST /tickets/:id/suggested-participants/:sid/dismiss` | agent | 204 |

## Held emails

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /desks/:desk_id/held-emails` | agent | Pending held emails, labelled unverified (FR-016) |
| `POST /held-emails/:id/release` | agent | Posts the body as the claimed agent on the ticket (or opens a ticket); command lines are **not** executed |
| `POST /held-emails/:id/discard` | agent | 204 |

## Macros and SLA rules

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /desks/:desk_id/macros` | agent | All macros of the desk |
| `POST /desks/:desk_id/macros` | agent | Body `{ name, reply_raw?, actions[] }`. An `add_requester_to_group` action naming a non-grantable group → 422 (FR-034). 201 |
| `PUT /desks/:desk_id/macros/:macro_id` | agent | Sets `last_edited_by` |
| `DELETE /desks/:desk_id/macros/:macro_id` | agent | 204; 422 if an SLA rule uses it |
| `GET /desks/:desk_id/grantable-groups` | agent | Groups selectable for `add_requester_to_group` |
| `POST /tickets/:id/macros/:macro_id/render` | agent | `{ reply_raw }` with placeholders filled as plain text; no side effects |
| `POST /tickets/:id/macros/:macro_id/apply` | agent | Posts the rendered reply (if any) as the caller and runs the actions. 200 `{ ticket, performed: [], skipped: [{ action, reason }] }`. A caller who is not an agent or lead of the ticket's desk → 404/403 (FR-036) |
| `GET/POST/PUT/DELETE /desks/:desk_id/sla-rules[/:rule_id]` | lead | `{ status, after_days, macro_id, enabled }` (FR-038) |

### Apply guarantees (all four routes)

1. The actor must currently be an agent or lead of the ticket's desk, or an admin; SLA rules run as "system" and only from the scheduled job.
2. Actions run in listed order. Each is checked against the desk's configuration at that moment. A failing action is skipped, reported in one agent-only note, and does not stop the rest.
3. Applying the same macro again, or concurrently, leaves the ticket in the same state; group membership is added at most once.
4. The timeline records the macro, performed and skipped actions, and the actor. Group additions are also written to the group's own history.

## Lifecycle events (FR-068)

Server-side events for automation: `support_desk_ticket_created`, `support_desk_ticket_status_changed`, `support_desk_ticket_assigned`, `support_desk_ticket_solved`.

Payload: `{ ticket_id, reference, desk_id, topic_id, status, previous_status?, priority, assignee_id, requester_id, occurred_at }`. No note text, note author, or note count is ever included.
