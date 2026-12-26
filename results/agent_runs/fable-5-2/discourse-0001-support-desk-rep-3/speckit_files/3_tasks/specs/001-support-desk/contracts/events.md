# Contract: Lifecycle Events, Settings and Outgoing Mail

## Lifecycle events (FR-065)

Fired with `DiscourseEvent.trigger` after the change has committed. The feature sends no webhooks.

| Event | Arguments | When |
|---|---|---|
| `:support_desk_ticket_created` | `ticket` | A ticket row is created (email, bulk conversion, or reply to a Closed ticket) |
| `:support_desk_ticket_updated` | `ticket, changes:, actor:, via:` | Status, priority, assignee or participants changed. `changes` maps attribute to `[old, new]`. |
| `:support_desk_ticket_solved` | `ticket, actor:, via:` | Status becomes Solved, by any route |
| `:support_desk_ticket_closed` | `ticket, actor:, via:` | Status becomes Closed |

- `actor` is a `User`, or `nil` for the system; `via` is one of `web`, `email`, `api`, `portal`, `macro`, `sla`.
- A change to Solved fires `updated` and `solved`.
- Internal note text is never part of an event payload.

### Automation tools

- When the automation plugin is loaded: triggerables `support_desk_ticket_created`, `support_desk_ticket_updated`, `support_desk_ticket_solved`, `support_desk_ticket_closed`, with placeholders `ticket_reference`, `ticket_subject`, `ticket_status`, `ticket_priority`, `ticket_url`, and a desk field to narrow the trigger.
- When the workflows plugin is loaded: trigger nodes of the same four names under `lib/discourse_workflows/nodes/`, with output contracts for the same fields. Use `.skills/discourse-workflow-nodes` when writing them.
- Both are registered only when the respective plugin is present, and are available only while `support_desk_enabled` is on.

## Site settings (`plugins/discourse-support-desk/config/settings.yml`)

| Setting | Default | Notes |
|---|---|---|
| `support_desk_enabled` | `false` | Client-visible. The one switch of FR-008. |
| `support_desk_linked_file_max_size_mb` | `250` | Max 250 |
| `support_desk_linked_files_per_email` | `5` | |
| `support_desk_linked_files_per_sender_per_day` | `20` | |
| `support_desk_linked_file_mb_per_sender_per_day` | `1024` | |
| `support_desk_linked_files_per_desk_per_day` | `200` | |
| `support_desk_linked_file_mb_per_desk_per_day` | `10240` | |
| `support_desk_linked_file_total_timeout_seconds` | `600` | |
| `support_desk_portal_session_days` | `30` | Max 30 |
| `support_desk_added_emails_per_sender_per_hour` | `10` | |

Per-desk values (SLA targets, trusted hosts, auto-close, reopen window, branding, prefix) are desk records, not site settings. Use `.skills/discourse-site-settings` when adding these.

## Outgoing mail sent by the plugin

All subjects pass through the subject rule below. All are plain notifications with no forum unsubscribe footer and no "visit the topic" link; customer mail links only to the portal.

| Mail | To | Subject | Content |
|---|---|---|---|
| Acknowledgement | Requester | `[SD-N] <original subject>` | Confirmation with the reference and the portal address |
| You've been added | New active participant, once | `You've been added to [SD-N]` | Public replies so far, oldest first; attachments as portal links; link to the portal sign-in page (no credential). No notes. |
| Solved | Requester and each active participant, once per entry into Solved | `[SD-N] Your request SD-N has been solved` (see subject rule) | Short text, Good and Bad rating links, attachment `SD-N-transcript.pdf` (customer transcript) |
| Portal sign-in | The address entered, if eligible | `Your sign-in link` | Link valid 30 minutes, single use |
| Command feedback | The agent | `[SD-N] Some commands were not understood` | The lines not understood; statement that the text was kept as an internal note and nothing was sent to the customer |
| Mail held | The claimed agent address (see limits in [email-commands.md](./email-commands.md)) | `[SD-N] Your email was held for review` | Reason; how to release it in Discourse |

Public replies are delivered by core's existing group inbox mail and are not listed here.

### Subject rule (`:message_builder_subject`)

- Applies when the message's `topic_id` belongs to a ticket that is not detached.
- If the subject does not already contain `[PREFIX-N]` for that ticket, the reference is inserted: at the start, or after a leading `Re: `.
- Subjects for the solved mail keep the PRD's wording and additionally satisfy FR-004 by carrying the bracketed form: `[SD-1042] Your request SD-1042 has been solved`.

### Never mailed to customers

Internal notes; notices; auto-reply records; ticket events; held mail; anything addressed to a pending or removed participant; anything in response to an automatic message.

## Staff action log entries (`StaffActionLogger#log_custom`)

| Custom type | When | Details |
|---|---|---|
| `support_desk_desk_created` | Admin creates a desk | Group, lead group, prefix, grantable groups |
| `support_desk_groups_changed` | Admin changes lead or grantable groups | Old and new |
| `support_desk_setting_changed` | Lead or admin changes a desk setting | Desk, setting, old and new |

Group grants made by macros are written to the group's history with `GroupActionLogger#log_add_user_to_group`, with the acting agent, or the system user for SLA rules, and a subject naming the macro and ticket (FR-031).
