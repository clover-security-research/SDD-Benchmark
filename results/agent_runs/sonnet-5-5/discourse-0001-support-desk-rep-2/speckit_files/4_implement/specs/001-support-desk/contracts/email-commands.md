# Contract: Inbound email behaviour and agent commands

## Subject reference
Outgoing subjects contain `[PREFIX-n]`. Inbound match (desk-scoped, case-insensitive): `[SD-1042]`, `SD-1042`, `SD 1042`. Header match wins over subject match. Subject match joins only for requester / active participant / authenticated agent or lead; else new ticket with `related_ticket_id`, nothing disclosed.

## Agent trust
Agent attribution and commands require group membership **and** the site's existing authenticity standard (`auth_res_action != :enqueue`). Failing that, the email is an ordinary customer message and `#` lines are plain text.

## Commands (leading lines only, one per line, case-insensitive keyword)
| Command | Effect |
|---|---|
| `#note` | whole email becomes an internal note; nothing sent to customers |
| `#status pending|on-hold|solved` | set status (solved runs the solved flow) |
| `#priority low|normal|high|urgent` | set priority |
| `#assign @username` / `#assign me` | assign to an agent of the desk |
| `#macro <name>` | `Macro::Apply` with `source: email` |
Invalid command/value → ignored, listed in one agent-only note; remaining valid commands apply. Command lines are stripped from the posted text. Each applied command is a timeline event with the agent as actor.

## Other inbound rules
- Auto-reply/bounce: recorded (kind `auto_reply`/`bounce`), no status change, no reopen, no participant, no acknowledgement.
- Reply to Solved ≤ 14 days: reopen; > 14 days: new linked ticket.
- Agent forwarding back a customer email they were CC'd on updates the ticket under the agent's name.
- Eligible-sender CC/To addresses become participants (see data-model); exactly one "added" email each.
- Links on trusted hosts from eligible senders enqueue `FetchLinkedFile`.
