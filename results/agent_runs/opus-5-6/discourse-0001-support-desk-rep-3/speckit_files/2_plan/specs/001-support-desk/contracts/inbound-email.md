# Contract: Inbound email

Requirements: FR-009 to FR-025, FR-068.

## 1. Does the desk claim the email?

Yes, if any of these holds, checked in this order:

1. A recipient is a private reply address for a ticket: a desk reply token, or a core reply key whose post is on a ticket.
2. A recipient is a desk group's address. With several desks, the first in core's destination order handles the email.
3. A threading header matches a post, delivery or held message on a ticket, and no recipient is some other group or category.

Otherwise the handler returns `false`.

## 2. Which ticket?

`On the ticket` means an active requester or participant, or an address on the desk team.

| Step | Condition | Result |
|---|---|---|
| 1 | Private reply address | that ticket |
| 2 | Header match, sender on the ticket | that ticket |
| 3 | Subject reference of this desk, sender on the ticket (first that fits) | that ticket |
| 4 | Header match, sender not on it | held on that ticket |
| 5 | Subject reference that exists, sender not on it (first) | held on that ticket |
| 6 | Nothing matched | new ticket |

Reference pattern, using the desk's prefix: `/\b#{prefix}[- ]?(\d{1,9})\b/i`. References to unknown tickets or other desks are ignored silently. A match on a Closed ticket, or a Solved one past its period, opens a new ticket linked to it if the sender was on it.

## 3. What happens to it?

Sender check values are defined in [research.md R5](../research.md#r5-sender-check-and-agent-verification). The first matching row applies.

| Message | Ticket matched | No ticket matched |
|---|---|---|
| Auto-generated | Recorded as a system note; no other effect | Returned to core (`false`) |
| Sender check failed | Held, `failed_check` | `AuthenticationFailedError` |
| Suspended or blocked sender | Existing site error | Existing site error |
| Agent address, not verified | Held, `unverified_agent`; agent emailed release instructions | Held on the desk with no ticket; same email |
| Agent address, verified | Commands, then reply or note (section 4) | Forward: ticket for the original sender, agent's text as a note. Otherwise: ticket with the agent as requester |
| On the ticket | Public reply | — |
| Anyone else | Held, `unknown_sender` | New ticket |

An agent who is that ticket's requester or participant is treated as an agent. Admins who are not in the desk's groups count as desk team for access, but their email is verified the same way.

A held message creates no user, adds no participant, changes no status, fetches no links and sends its sender nothing.

## 4. Commands (verified agents only)

Commands are read from the start of the trimmed text. Blank lines are skipped, and parsing stops at the first line that does not start with `#` followed by a letter. A leading `\` left by HTML conversion is ignored.

| Line | Effect |
|---|---|
| `#note` | The whole email becomes a note |
| `#status pending\|on-hold\|solved` | Last one wins |
| `#priority low\|normal\|high\|urgent` | Last one wins |
| `#assign @username` or `#assign me` | Assignee must be on the desk |
| `#macro <name>` | Name is the rest of the line, ignoring case |

Order: post the reply or note, then macros, then explicit commands, so an explicit `#status` beats a macro's. All of it is one transaction. Every command line is removed from the text. Unknown or invalid lines change nothing and are listed in one system note. A reply to a note notification is a note with or without `#note`. Elided text is never posted, and the quote guard ([R6](../research.md#r6-notifying-agents-and-replies-to-notes)) runs before any public post.

A Markdown heading such as `# Title` is not a command because of the space.

## 5. New addresses in To and CC

Skipped: desk team, anyone already on the ticket, desk and group addresses, reply addresses, the notification address, and addresses already `removed`. `maximum_staged_users_per_email` applies.

| Situation | Result |
|---|---|
| First email of a new ticket | active |
| Verified agent | active |
| Requester or participant, check confirmed | active |
| Requester or participant, check unconfirmed | `waiting_approval` |
| Held message | nothing until accepted |

Every address that becomes active gets exactly one "added" email.
