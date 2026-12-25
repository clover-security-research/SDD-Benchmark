# Contract: Inbound Email

How one incoming email changes a desk. Implemented by `SupportDesk::InboundEmail::Handler`. Decisions: research R3–R6.

## Order of processing

1. Core checks: screened address, site archived, recipient limit. Bounces go to core's bounce handling, and the desk records them.
2. Claim the message, or return false so core continues unchanged.
3. `ensure_authenticated!`. Failed authentication stops here: no ticket effect and no email.
4. For each desk addressed, create the inbound message row. If it exists, stop: already processed.
5. Match a ticket: threading, then subject reference.
6. Automatic mail: if it matched, record it on that ticket for agents and stop. If not, open a ticket (FR-015) with no acknowledgement, no added participants, no file retrieval and no notification emails. Unmatched bounces open nothing.
7. Decide admission, publish or hold, then run follow-up jobs after commit.

## Admission

| Sender | Matched ticket | No match |
|---|---|---|
| Verified agent or lead | published as them; commands run | new ticket as its requester; commands run |
| Unverified, address of an agent or lead | **held** (`unverified_agent`) | new ticket with a neutral first post; message **held** |
| Requester or active participant | published; marked unverified if so | new ticket |
| Removed participant | **held** (`removed_participant`) | new ticket |
| Anyone else | **held** (`unknown_sender`) | new ticket |
| Requester or participant, ticket Closed | new ticket linked to the old one | — |

- "Agent or lead" means of **this** desk. An agent of another desk is an ordinary sender here.
- A verified agent's public reply to a Closed ticket reopens it as Open, unless they set another status.
- An agent who is also the requester is treated as an agent when verified and as an unverified agent otherwise.
- `allow_unknown_sender_topic_replies` is not consulted.

**Several references in one subject**: threading wins. Otherwise use the single referenced ticket that includes the sender. If there is not exactly one, open a new ticket. A subject with one reference and an unrelated sender is held.

**What a held sender receives**: nothing. No reply, rejection, acknowledgement or different error.

## Commands

Read only for **verified** agents and leads, from consecutive lines at the very start of the body. The first line that is not a command ends the block.

| Command | Effect |
|---|---|
| `#note`, `#notes`, `#internal`, `#private` (any case) | whole message becomes an internal note |
| `#status pending\|on-hold\|solved` | set status |
| `#priority low\|normal\|high\|urgent` | set priority |
| `#assign @username\|me` | assign to an agent or lead of this desk |
| `#macro <name>` | apply the desk's macro, matched ignoring case |

- The whole block is parsed before anything is published, so `#note` counts wherever it is in the block.
- Command lines are always removed. Unknown or invalid ones are listed in an internal note.
- An explicit `#status` wins over a macro's status and over automatic changes.
- With no text left, commands run and no reply is posted.
- For everyone else these lines are ordinary text.

## Replies to note notifications

If the reply key, `In-Reply-To` or `References` identifies a note delivery and the sender is a verified agent or lead, the message is an internal note. If any of them does, a note wins over a public reply. An unverified sender's message is held.

## Quoted and forwarded text

- An agent's trimmed quote is stored on the inbound message for agents and never posted.
- The sender is always the outer `From`. A quoted or forwarded person is never the sender, and addresses inside forwarded mail are not added.

## Recipients

After publishing, for each `To` and `CC` address not already on the ticket:

| Introduced by | Result |
|---|---|
| Verified requester, participant or agent | active; receives the "added" email |
| Verified agent, naming a removed person | active again |
| Verified requester or participant, naming a removed person | pending |
| Any unverified sender | pending |

Skipped: agents, leads, desk and category addresses, reply addresses, the site's notification address, and anything `EmailValidator` refuses. Limits are in research R23; the excess is listed in a note.

## Deciding a held message

| Decision | Result |
|---|---|
| Accept | Posted as the sender, who becomes a participant. For `unverified_agent`: posted as the accepting agent, nobody added, commands shown as text and not run |
| Split | New ticket from the message, with the sender as requester |
| Discard | Kept for the audit trail; uploads released |

Only after acceptance or splitting are links fetched and recipients considered. Those recipients stay pending.
