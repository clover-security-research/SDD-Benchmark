# Contract: Inbound Email Handling and Commands

How the plugin's handler (see [core-extension-points.md](./core-extension-points.md)) treats mail for a desk. Requirements: FR-009 to FR-021, FR-036, FR-059.

## Classification

Evaluated in this order for every message the handler owns.

| # | Condition | Class | Outcome |
|---|---|---|---|
| 1 | Bounce or auto-generated | **automatic** | Recorded as an `auto_reply` note on the matched ticket. No post, no status or SLA change, no participants, no file fetching, no outgoing mail. Unmatched automatic mail is left to core's existing handling. |
| 2 | Sender is a current member of the desk's agent or lead group, and verification is `:pass` and the sender was not substituted | **verified agent** | Posted as the agent; commands run. |
| 3 | Sender is a current agent or lead, otherwise | **unverified agent** | Held (`support_desk_held_emails`). No post, no commands, nothing to customers. The agent is emailed the reason. |
| 4 | Anyone else, verification `:pass` and not substituted | **verified customer** | Posted as the sender. Proposed participants are added. |
| 5 | Anyone else, verification `:gray` | **unverified customer** | Posted as the sender. Proposed participants are held as pending. |
| 6 | Anyone else, verification `:fail` | — | Core's existing rejection of unauthenticated private messages applies. |

Agent membership is read at processing time: someone removed from the group a minute ago is class 4–6.

## Finding the ticket

1. **Headers** (core's existing rules, unchanged): if they match a post on a ticket of this desk, that ticket is the target. Headers win over the subject.
2. **Subject reference**: otherwise, scan the subject left to right for references of *this desk's prefix* in the forms `[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive, with word boundaries. Take the first one for which the sender is the requester, an active participant, or a current agent or lead. This applies whatever the group's "allow unknown sender replies" setting is.
3. **Otherwise** a new ticket is opened. If the subject contained a reference of this desk that did not qualify, it is stored in `quoted_reference` and an agent-only notice names it. Nothing sent to the sender differs from any other new ticket (FR-012).

Then, by the target ticket's status, for customer mail:

| Target status | Result |
|---|---|
| New, Open, Pending, On hold | Reply added; Pending and On hold become Open |
| Solved, within the reopen window | Reply added; ticket becomes Open |
| Solved, after the window; or Closed | New ticket with `previous_ticket_id` set |
| Detached | New ticket |

Agent mail never opens a linked ticket; a verified agent reply to a Closed ticket is recorded as an internal note with a notice.

## Command block (verified agent mail only)

### Grammar

```text
command-block = 1*( command-line / blank-line )      ; at the very start of the selected body
command-line  = "#" keyword [ SP argument ] EOL
keyword       = "note" / "status" / "priority" / "assign" / "macro"
```

- The block is the run of lines from the top of the body in which every non-blank line begins with `#` immediately followed by a letter. It ends at the first other line. At most 10 command lines are read; an eleventh makes the block invalid.
- `# Heading` (hash, space) is Markdown and is not a command line; it ends the block.
- Keywords and arguments are case-insensitive. Surrounding whitespace is ignored.

| Command | Arguments | Effect |
|---|---|---|
| `#note` | none | The whole message becomes an internal note |
| `#status` | `pending`, `on-hold`, `solved` | Sets status |
| `#priority` | `low`, `normal`, `high`, `urgent` | Sets priority |
| `#assign` | `me` or `@username` | Assigns to the sender, or to that user if they are a current agent or lead |
| `#macro` | macro name (rest of the line) | Applies the desk's macro of that exact name, case-insensitive |

### Processing

1. Parse the block. Each line is **valid** or **not understood** (unknown keyword, bad argument, user not an agent, macro missing or ambiguous, duplicate of the same keyword).
2. Remove the whole block from the text to be posted.
3. Apply valid commands in the order written, as the agent, through the same services and policies the web interface uses. Each records a ticket event with `via: email`.
4. Decide what happens to the remaining text:

| Block contents | Remaining text is… |
|---|---|
| All valid, no `#note` | Posted as a public reply (counts as an agent reply for SLA) |
| All valid, with `#note` | Stored as an internal note |
| Any line not understood | Stored as an internal note. The agent is emailed which lines were not understood and told that nothing was sent to the customer (FR-018). |
| Text is empty after removal | Nothing is posted |

5. The agent is never added as a participant (FR-015). Addresses the agent CCs are proposed as participants and added (class 2).

### For everyone else

Lines that look like commands are ordinary text and are posted unchanged (FR-019).

## Participants proposed by mail

- Candidates: From, To and CC of the opening email, and of later mail from the requester, an active participant or a verified agent.
- Excluded: the requester, existing participants in any state, agents and leads, any group inbox address, the site's reply addresses, and addresses the site screens or blocks.
- Capped by the site's limit on staged users per email; the remainder are dropped with a notice.
- Class 2 and 4 mail: added as `active`, then one "you've been added" email each, rate-limited per proposing sender.
- Class 5 mail: recorded as `pending`; nothing is sent and no access is given until an agent approves.

## Linked files

After a post is created from class 4 or 5 mail, links in the body are examined as described in research R15. Class 1, 2 and 3 mail never triggers a fetch.

## Outgoing mail produced by inbound mail

| Trigger | Mail | To |
|---|---|---|
| New ticket (class 4, 5) | Acknowledgement, subject begins `[SD-N]` | Requester |
| Public reply posted | Core's group inbox delivery, subject carries `[SD-N]` | Requester and active participants, minus the author |
| Participant becomes active | "You've been added to [SD-N]" | That participant, once |
| Command not understood | Feedback | The agent |
| Agent mail held | Feedback with the reason | The claimed agent's address, rate-limited to one per hour per address, and only when verification was `:gray` (never on `:fail`, to avoid mailing a forged address's owner on demand) |
| Automatic mail | None | — |
