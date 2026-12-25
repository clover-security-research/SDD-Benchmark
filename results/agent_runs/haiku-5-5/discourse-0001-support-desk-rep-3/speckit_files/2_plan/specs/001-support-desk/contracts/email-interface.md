# Contract: Email interface

**Feature**: 001-support-desk | **Covers**: FR-007 to FR-015, FR-023, FR-027, FR-033 (email side), US1, US3

Inbound email is the main agent and customer interface. This contract fixes what the desk
accepts and what it does with it. Routing code lives in `SupportDesk::InboundRouter`, called
from the prepended `Email::Receiver#create_group_post`.

## 1. Ticket matching

Input: an inbound email addressed to a desk's group inbox address.

Order of checks (first match wins):

1. **Subject reference.** Search the subject, left to right, for the desk's prefix followed by
   optional space or hyphen and digits, case-insensitive:

   ```text
   /(?<![A-Za-z0-9])#{Regexp.escape(prefix)}[ -]?(?<number>\d+)(?![0-9])/i
   ```

   - Only this desk's prefix matches. `[OPS-12]` never matches a `SD` desk (spec Edge Case).
   - The first match in the subject is used even when later matches exist (spec Edge Case).
   - If the number resolves to a ticket on this desk, add the email to that ticket. If it does
     not, skip to step 2. **Do not drop the email and do not attach it elsewhere** (US1 #5).

2. **Reply headers.** Use the existing `In-Reply-To`/`References` lookup against `IncomingEmail` and
   `EmailLog`, restricted to topics of this desk.

3. **New ticket.** Create a ticket with status `new` and priority `normal`. The reply-to-existing rule
   does not apply (spec Edge Case).

Output: `{ ticket_id, action: "added_to_ticket" | "created_ticket" | "linked_new_ticket", matched_by:
"subject" | "headers" | "none" }`.

## 2. Sender classification

| Sender | Classification | Effect |
|---|---|---|
| Agent or lead of the desk | `agent` | Public reply or note; commands applied (FR-009). |
| Existing requester or participant | `customer` | Public reply; commands are ordinary text (FR-009). |
| Unknown address | `customer` | Staged requester created (FR-007). |
| Auto-reply, out-of-office, bounce | `automated` | Recorded; status unchanged (FR-010). |

Sender lookup uses the same primary or secondary address lookup as the group inbox
(Assumptions, Identity).

Forwarded email from an agent (US3 #2) is an `agent` email whose referenced ticket is the one
named in the subject. It is treated as an agent reply, not a customer message.

## 3. Agent command grammar (FR-011)

Commands are read only from the contiguous command lines at the start of the agent's own text,
after quoted content has been removed by the core reply trimmer. One command per line.

```text
command      := note | status | priority | assign | macro | unknown
note         := "#note"                       ; whole email becomes an internal note
status       := "#status" SP ("pending" | "on-hold" | "solved")
priority     := "#priority" SP ("low" | "normal" | "high" | "urgent")
assign       := "#assign" SP ("@" username | "me")
macro        := "#macro" SP macro-name        ; macro-name is matched by exact name
unknown      := "#" word ...                  ; ignored, listed in an agent-only note
```

Rules:
- Command lines are removed from the posted text (US3 #4).
- The first line that is not a command ends the command block. Later `#` lines are ordinary text.
- `#note` as the first command makes the whole email an internal note. The other lines of the
  email become note text and nothing is sent to customers (US3 #3).
- Unknown commands are ignored. The rest of the email is processed. An agent-only note lists the
  unknown command (US3 #5).
- Commands always apply to the ticket the email is attached to. There is no cross-ticket syntax
  (Edge Case).
- For a customer, command lines are posted as ordinary text and change nothing (US3 #6).

Ordering: when several commands are present they run in the order written, then the reply text is
posted, then the email's linked files are queued.

## 4. Outcomes for agent emails

| Input | Result |
|---|---|
| Reply text, no commands | Public reply posted as the agent. Counts as agent work (FR-012). Agent is not added as a participant (FR-009). |
| `#note` first | Internal note posted (whisper). Nothing is emailed to customers (FR-017). |
| `#status solved` + text | Status set to solved, reply posted, solved notice sent to requester and participants (FR-035). |
| `#macro <name>` | Macro applied with the same effects as the composer (FR-021). Reply text is posted as the agent. |
| `#frobnicate` | Ignored. Agent-only note: "Unknown command ignored: #frobnicate". |

## 5. Outcomes for customer emails

- Public reply posted under the sender. Command-looking lines are posted as text.
- Participants: any address on the email (sender, To, Cc) that is not requester, participant,
  agent or desk/site address is added (FR-013). The site's `maximum_staged_users_per_email` limit is
  applied (FR-013, US6 #4). The added participant receives one "You've been added" email (FR-014).
- Linked files: a link on a trusted host is recorded as a `SupportDeskLinkedFile` and fetched by a
  job. An untrusted link is not fetched (FR-027). The link stays in the reply.

## 6. Reopen and closed rules

- Requester reply to a `solved` ticket within 14 days: ticket becomes `open`, reply is added (FR-038).
- Requester reply to a `solved` ticket after 14 days, or to a `closed` ticket: a new ticket is created
  with `previous_ticket_id` set. The first message carries the old reference in its body. (US7 #5)

## 7. Errors and rejections

| Condition | Behaviour |
|---|---|
| Desk disabled (`support_desk_enabled` false) | Email goes through the existing group-inbox path (Edge Case). |
| Desk has no agents | New tickets are created; an agent-only note warns. |
| Empty body after command removal (agent) | Ticket updated with the commands only; no empty post is created. |
| Email from the group's own address | Ignored by the existing `sent_by_group_mailbox?` rule. |

## 8. Concurrency

Two emails for the same ticket are processed under a row lock on the ticket. Both are posted, and
order follows arrival (Edge Case).
