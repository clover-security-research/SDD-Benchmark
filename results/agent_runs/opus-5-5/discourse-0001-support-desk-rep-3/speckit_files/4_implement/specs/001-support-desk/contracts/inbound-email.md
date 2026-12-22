# Contract: Inbound email routing and agent commands

**Feature**: `001-support-desk` | Related: research R2, R3, R4, R7, R9, R10; FR-007–FR-016, FR-026; User Stories 1, 4, 6, 7, 8

`DiscourseSupportDesk::EmailRouter` is registered on the core modifier `:email_receiver_route` (see [core-extension-points.md](./core-extension-points.md)). It returns `nil` (use core behaviour) when the plugin is disabled or when the destination is neither a desk group nor a `PostReplyKey` on a desk ticket.

## Inputs (from `Email::Receiver::RoutingContext`)

`destination`, `user` (resolved sender, possibly nil), `from_email`, `subject`, `to_addresses`, `cc_addresses`, `message_ids` (In-Reply-To + References, ≤ 5), `body`, `elided`, `auto_generated?`, `bounce?`, `forwarded?`, `via_reply_key?` (destination is a `PostReplyKey` whose `user_id` equals the sender), `reply_key_post`, `auth_verdict` (`:pass | :gray | :fail`).

## Step 1 — classify the sender

| Class | Condition |
|---|---|
| `authenticated_agent` | sender ∈ desk agent group ∪ lead group **and** (`via_reply_key?` with a post on this desk's ticket **or** `auth_verdict == :pass`) |
| `unauthenticated_agent` | sender ∈ agent ∪ lead group, but the authentication condition above fails |
| `customer` | everyone else (an unknown sender is staged, FR-007) |

`unauthenticated_agent` → create a `support_desk_held_emails` row. If a ticket matched (Step 2), add an agent-only system note there that points to the held email. Return `handled`. Nothing is posted as the agent, no command runs and nobody is added (FR-012, SC-009).

## Step 2 — choose the ticket (first match wins)

| # | Rule | Applies to | Result |
|---|---|---|---|
| H | `via_reply_key?` → the reply-key post's ticket | authenticated agents, and customers using their own reply key | that ticket |
| T | `message_ids` match `IncomingEmail.message_id` or a Discourse `EmailLog.message_id` whose post is on a topic of this desk's group. Unknown senders are admitted only when `group.allow_unknown_sender_topic_replies` (core rule) | all | that ticket (FR-008) |
| S | For each reference of **this desk** in the subject (`(?<![A-Za-z0-9])PREFIX[\s-]?\d+(?![0-9])`, case-insensitive), in order: the ticket exists, is not deleted, and the sender is its requester, a current participant or an `authenticated_agent` | all | first qualifying ticket (FR-009) |
| N | none of the above | all | **new ticket**; `mentioned_ticket_id` = first existing reference of this desk in the subject, if any (FR-010). References with another desk's prefix are ignored (story 1, scenario 5) |

Post-match adjustment:

- Matched ticket is `closed` and the sender is a customer → **new ticket**, `previous_ticket_id` = matched (FR-041).
- Matched ticket is `solved`, the sender is the requester or a participant, and the email is not auto-generated or a bounce → reopen (`open`) after the post is created (FR-041).

## Step 3 — build the route

| Sender | Matched | Route |
|---|---|---|
| customer | existing | `reply(topic:, user: sender, raw: body, post_type: regular, skip_other_addresses: true)` |
| customer | new | `create_topic(group:, user: sender, title: subject, raw: body, skip_other_addresses: true)` → after create: allocate a number, set requester = sender, status `new`, priority `normal`, compute SLA, enqueue the acknowledgement |
| authenticated agent | existing | `reply(…, user: agent, raw: body_without_commands, post_type: #note ? whisper : regular, skip_other_addresses: true)` |
| authenticated agent forwarding a customer email (`forwarded?`) | match via the embedded email's headers or subject (rule S, evaluated against the **agent's** authority) or new | the post is created **as the agent** with the quoted forward. The embedded original sender becomes the requester **only** for a new ticket. The agent is never a participant (story 4, scenario 8) |
| any | bounce or auto-generated | `reply(…, user: Discourse.system_user, post_type: whisper, raw: I18n "auto_reply_recorded")`. No status change, no participants, no acknowledgement, no file fetch (FR-014). With no match, the email is recorded on the held list with reason `auto_generated_unmatched` |

`skip_other_addresses: true` always applies to desk routes. Core `add_other_addresses` never runs on desk tickets. The plugin's participant logic (Step 5) replaces it.

## Step 4 — agent email commands (authenticated agents only)

Grammar, case-insensitive. Commands are read from the top of the body, one per line, and parsing stops at the first blank line or the first line that is not a command:

```text
command     := "#note"
             | "#status" SP ("pending" | "on-hold" | "solved")
             | "#priority" SP ("low" | "normal" | "high" | "urgent")
             | "#assign" SP ("me" | "@" username)
             | "#macro" SP macro-name            ; matched case-insensitively, exact name
```

| Behaviour | Rule |
|---|---|
| Removal | All recognised **and** unrecognised `#…` leading lines are removed from the posted text |
| `#note` | The whole remaining body is posted as a whisper (internal note). Nothing is emailed to customers |
| Order | Applied after the post exists, in the order written, through `Ticket::UpdateFields` and `Macro::Apply` with the agent as actor (same as the UI) |
| Invalid | Unknown command, invalid value, `#assign` naming a non-agent, or an unknown or ambiguous macro: skipped. One agent-only note lists each ignored line with a reason (FR-013, story 4 scenario 5) |
| Non-agents | Lines are posted verbatim, and nothing is applied (story 4, scenario 6) |
| SLA | A public (non-`#note`) agent reply satisfies the pending response target (FR-042) |

## Step 5 — participants (after the post is created; customers and authenticated agents only; never for bounces or auto-replies)

Candidates are the From, To and CC addresses of the accepted email (for agent forwards, the embedded email's addresses too). Each address is skipped when:

- it is the requester, a current participant, or a member of the agent or lead group;
- it is one of the desk group's `incoming_email` addresses, matches `Email::Receiver.reply_by_email_address_regex`, equals `SiteSetting.notification_email`, or is a category `email_in` address;
- the email was not accepted onto this ticket (this rule never fires here, because rejected emails open a new ticket, FR-015 and story 6 scenario 2).

New users are staged through the receiver's `find_or_create_user`. At most `SiteSetting.maximum_staged_users_per_email` users are staged. Addresses beyond the cap get one agent-only note listing the addresses not added (story 6, scenario 4). Each new participant gets a `support_desk_participants` row, a `topic_allowed_users` row, `TopicUser` watching, a `participant_added` event, and **one** welcome email (`welcomed_at` guard, FR-016).

## Step 6 — linked files (customer emails only)

For each `http(s)` link in the posted body whose host is on `desk.trusted_file_hosts` (an exact hostname or a subdomain of a listed host), create a `support_desk_file_fetches` row and enqueue `Jobs::DiscourseSupportDesk::FetchLinkedFile`. Never for agents (story 8, scenario 6), bounces or auto-replies. Fetching rules are in [core-extension-points.md](./core-extension-points.md) §2 and research R10.

| Outcome | Effect |
|---|---|
| success | upload owned by the sender. Appended to the post as an attachment line (`post.revise` by the system user with `skip_validations`, keeping the original link), and `upload_references` updated |
| permanent failure (`too_large`, `disallowed_type`, `refused_address`, `not_trusted_host`, HTTP 4xx except 408/429) | agent-only note with the URL and reason; no retry |
| temporary failure | agent-only note; retried at +5 minutes and then +30 minutes (`attempts` ≤ 3) |
