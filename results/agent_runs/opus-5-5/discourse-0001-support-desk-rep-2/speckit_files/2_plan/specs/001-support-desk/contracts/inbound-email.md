# Contract: Inbound email to a desk

**Implements**: FR-008 to FR-019, D-1 and D-5. **Code**: `SupportDesk::Inbound::TargetResolver` (the consumer of [core-inbound-hook.md](./core-inbound-hook.md)).

## Decision procedure (evaluated in order)

```text
0. desk = Desk for context.group (or nil → return nil: core behaviour). Plugin disabled → nil.
1. Classify sender:
   is_desk_member = user in desk.group or desk.lead_group
   agent_authenticated = is_desk_member && (verdict == :pass || reply_key_user == user)
2. Find ticket candidate:
   a. header_matched_post → its topic is a ticket of this desk           → match_kind = :headers
   b. else Message-ID in In-Reply-To/References ∈ support_desk_outbound_messages for a ticket of this desk
                                                                           → match_kind = :headers
   c. else references in subject (R-5 regex, this desk's prefix only), first whose ticket "has" the sender
      (requester | active participant | desk member)                       → match_kind = :subject
   d. else references exist but sender is on none                          → mentioned_ticket = first existing
3. Agent branch (is_desk_member):
   - not agent_authenticated                → :enqueue_for_review (reason email_auth_res_enqueue,
                                              reviewable_by_group = desk.group). No commands run.  [D-5]
   - no ticket match                        → nil (core plain group PM; no ticket)                   [R-21]
   - parse commands (below); if #note       → create Note(source: email) + uploads → :handled
   - else                                   → :reply as user, raw = body without command lines,
                                              skip_add_other_addresses: true; after create apply commands;
                                              ParticipantCollector (sender is authenticated agent) [US6-6]
4. Customer branch:
   - ticket matched and ticket.status ∈ {solved} and solved_at > now - reopen_window → reopen (status open)
   - ticket matched and (solved past window or closed) → :create_topic, new Ticket(previous_ticket_id)
   - ticket matched otherwise                → :reply, skip_add_other_addresses: true,
                                              then ParticipantCollector, status rules (R-21), FileFetch enqueue
   - auto-generated / bounce on matched ticket → :reply with no status change, no participants, no downloads [FR-017]
   - no match                                → :create_topic, new Ticket(status new, priority normal,
                                              mentioned_ticket_id if 2d), send acknowledgement
```

Notes:
- If a subject matches but the sender is not on the ticket (2d), the mail **never** reaches the referenced ticket, its participants or its content (FR-011).
- An `allow_unknown_sender_topic_replies` setting of either value gives the same result for desk tickets (FR-010).

## Commands (`SupportDesk::Inbound::CommandParser`)

- Commands are read only from the sender's own text (`context.body`, after core quote and forward trimming), starting at the top.
- Leading blank lines are skipped. Parsing stops at the first line that is not a command.
- Lines in a forwarded block (`---------- Forwarded message`, `Begin forwarded message:`) are never parsed.
- Matching is case-insensitive, one command per line:

| Line | Effect (same service and Guardian checks as the UI) |
|---|---|
| `#note` | The whole remaining email becomes an internal Note. No post is created. |
| `#status pending\|on-hold\|solved` | `SupportDesk::Ticket::Update(status:)` |
| `#priority low\|normal\|high\|urgent` | `SupportDesk::Ticket::Update(priority:)` |
| `#assign me` / `#assign @username` | `SupportDesk::Ticket::Assign` (the assignee must be a desk agent or lead) |
| `#macro <name>` | `SupportDesk::Macro::Apply` (case-insensitive name lookup within the desk) |

- Unknown or invalid commands (for example `#escalate` or `#status foo`) are skipped. All of them are listed in **one** system Note (FR-015) and recorded as a `TicketEvent(command_rejected)`.
- Command lines are removed from the posted text (FR-014).
- A non-agent sender's command lines stay in the text and have no effect (FR-016).
- Commands run in this order: reply post, then status, priority, assign and macro. This lets a `#status solved` solved email include the reply.

## Participant collection (`SupportDesk::Inbound::ParticipantCollector`, FR-019)

The collector runs only when the match kind is `:headers` or `:subject`, **and** the sender is the requester, an active participant or an authenticated agent.

- **Candidates**: the `From`, `To` and `CC` addresses, minus:
  - the requester, active participants and desk agents or leads;
  - the incoming addresses of every desk, plus the group's `email_username` and aliases;
  - `SiteSetting.reply_by_email_address` and its VERP or reply-key forms;
  - `SiteSetting.notification_email`.
- At most `SiteSetting.maximum_staged_users_per_email` new users are created in one email.
- `added_via` is `email_from` for the sender (only if the sender is not already on the ticket, which cannot happen under these rules) and `email_cc` for the rest.
- Each new participant triggers `Jobs::SupportDesk::SendParticipantWelcome`.

## Fixture coverage (`plugins/support-desk/spec/fixtures/emails/`)

| Fixture | Scenario |
|---|---|
| `new_ticket.eml` | US1-1 |
| `reply_no_headers_subject_ref.eml` | US1-2 (`RE: sd 1042 still failing`) |
| `reply_in_reply_to.eml` | US1-3 |
| `stranger_subject_ref.eml` | US1-4 and US6-2 (D-1) |
| `auto_reply.eml`, `bounce.eml` | US1-5 |
| `agent_commands_pass.eml` | US4-1 (`Authentication-Results: …; dmarc=pass`) |
| `agent_note.eml` | US4-2 |
| `agent_unknown_command.eml` | US4-4 |
| `agent_forged_fail.eml`, `agent_no_auth_results.eml` | US4-5 (D-5) |
| `customer_commands.eml` | US4-6 |
| `agent_forward_with_commands_in_quote.eml` | US4-7 |
| `requester_cc_colleague.eml` | US6-1 |
| `cc_desk_addresses.eml` | US6-3 |
| `cc_over_limit.eml` | US6-4 |
| `agent_cc_colleague.eml` | US6-6 |
| `requester_trusted_link.eml` | US8-1 |
