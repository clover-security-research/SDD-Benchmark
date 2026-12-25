# Contract: Inbound email behaviour and agent commands

## Routing (desk addresses only)
1. Existing threading-header match → that ticket.
2. Else subject reference (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive, own-desk prefix, first match only) **and** sender is that ticket's requester, participant or agent → that ticket.
3. Else new ticket.
A non-member sender with a valid reference gets a new ticket, no information about the target, and no recipient is added to it.

## Outbound subjects
Every desk email subject contains `[PREFIX-number]`.

## Commands (verified agents only)
Leading lines, one per line:
```
#note
#status pending|on-hold|solved
#priority low|normal|high|urgent
#assign @username | #assign me
#macro <macro name>
```
- Verified = the sender passes the site's existing group-inbox sender checks. Otherwise the whole email is customer text.
- Commands are stripped from the posted text; invalid ones are ignored and listed in one agent-only note.
- `#note` makes the whole email an internal note (nothing sent to customers).
- Non-agent senders: lines posted verbatim, no effect.
- A command-only email (`#status solved`) changes state and posts no reply text.
- Agents are never added as participants; forwarded back mail updates the ticket under the agent's name.

## Automatic mail
Auto-replies and bounces are recorded on the ticket only: no status change, no participants, no acknowledgement, no reopen.

## Outgoing emails (all omit internal notes)
Acknowledgement, reply notifications, "You've been added to [SD-n]" (public replies oldest first, attachment links, portal link), solved email (`SD-n-transcript.pdf` public-only, rating links).
