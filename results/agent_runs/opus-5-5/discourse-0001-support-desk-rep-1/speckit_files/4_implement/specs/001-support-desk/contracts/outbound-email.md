# Contract: Outbound email

All templates live in `plugins/discourse-support-desk/config/locales/server.en.yml` under `discourse_support_desk.emails.*` (translatable, FR-059). Delivery uses the desk group's SMTP settings when `group.smtp_enabled`, otherwise site mail. Every subject contains `[REF]` (FR-004).

| Email | Trigger | Recipients | Subject | Body | Attachments |
|-------|---------|-----------|---------|------|-------------|
| Acknowledgement / agent reply / customer reply fan-out | core (group SMTP or user notification) | core recipients: `topic_allowed_users` (requester + current participants) | core subject with `[REF] ` prefix via `:message_builder_subject` | core | core |
| Added participant | `participant_added` (once per participant row) | new participant | `You've been added to [REF] <subject>` | Public replies oldest first (author, time, text), attachments as links, portal sign-in link (fresh login token, 30 min) | none |
| Portal sign-in link | portal sign-in request (job) | the address, only if it has ≥1 ticket on the desk | `Sign in to <portal title>` | Link `/support/:slug/sign-in/:token` valid 30 minutes, single use | none |
| Solved | transition to `solved`, once per `solve_cycle` | requester + current participants | `[REF] Your request has been solved` | Summary, reopen instructions (reply within `auto_close_days`), Good / Bad rating links (per recipient, signed) | `<REF>-transcript.pdf` (customer audience) |
| Held-message / note notification | note created, held mail | desk agents (per watching level) via core notifications | — (in-app notifications only) | — | — |

## Rules

- **Notes are not posts** (research R9): no outbound email ever reads `support_desk_notes`, `support_desk_ticket_events` or `support_desk_held_messages`. Leak specs assert a sentinel string in notes never appears in any delivered email body, subject or attachment (SC-006).
- Subject prefix modifier: if `opts[:topic_id]` maps to a ticket and the subject does not already contain `[REF]` (case-insensitive), result is `"[REF] " + subject`. Applies to every mail built for that topic.
- Rating links: `GET /support/:slug/rate/:signed_token?rating=good|bad` → confirmation page; `POST` records (scanner prefetch-safe). Token = message verifier over `(ticket_id, user_id)`, purpose `support_desk_rating`.
- Removed participants receive nothing further (their `topic_allowed_users` row is gone).
- Held mail produces no outbound mail to customers (FR-014, FR-018).
