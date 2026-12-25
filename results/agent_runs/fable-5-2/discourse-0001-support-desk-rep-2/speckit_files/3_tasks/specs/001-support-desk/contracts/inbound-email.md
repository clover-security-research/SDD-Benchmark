# Contract: Inbound email

How mail sent to a desk address, or in reply to desk mail, is handled (FR-010–FR-023, FR-040). Everything here applies only when `support_desk_enabled` is on and the destination group has a desk; otherwise the group inbox behaves exactly as before.

Core's existing checks run first and unchanged: blocked (screened) senders, sender lookup by primary or secondary email, staged-user creation, recipient caps, spam and authentication failures, auto-generated detection.

## 1. Classify the sender

| Class | Condition |
|---|---|
| **Verified agent** | From user is in the desk's agent or lead group **and** (the mail was addressed to a reply address issued to that same user, **or** the site has a trusted authentication service id configured and the `Authentication-Results` verdict for the From address is `pass`) |
| **Unverified agent claim** | From user is in the agent or lead group, and neither proof holds |
| **Customer** | anyone else |

A verified agent is always acting as an agent on their own desk, even if they are also the requester of the ticket.

## 2. Find the ticket

Evaluated in order; the first that applies wins.

| # | Condition | Result | `arrival` |
|---|---|---|---|
| 1 | Addressed to a reply address of a post on a desk ticket | That ticket | `reply_key` |
| 2 | `In-Reply-To` / `References` match a message the desk sent or received for a ticket of this desk (core's existing lookup) | That ticket | `headers` |
| 3 | Subject contains this desk's reference as a whole token — `[SD-1042]`, `SD-1042`, `sd 1042`; not `ISD-10423`, not `SD-1042x` — **and** the sender is currently the requester, an active participant or a verified agent of that ticket. With several references, the first for which this holds | That ticket, regardless of the group's "allow unknown sender replies" setting | `subject` |
| 4 | Subject contains an existing reference of this desk but rule 3 did not hold | **New ticket**, flagged `possible_follow_up_of` the referenced ticket (agents only). The sender gets an ordinary acknowledgement for the new ticket and nothing from or about the referenced one | — |
| 5 | Anything else, including references of other desks or unknown numbers | New ticket | — |

Then, for a matched ticket:

| Ticket state | Customer email | Verified agent email |
|---|---|---|
| New / Open | appended | appended |
| Pending | appended; status → Open | appended |
| On hold | appended; status unchanged | appended |
| Solved, within reopen window | appended; status → Open | appended; status unchanged unless a command changes it |
| Solved past the window (not yet closed) | **new ticket** with `predecessor` = old ticket | appended; status unchanged unless a command changes it |
| Closed | **new ticket** with `predecessor` = old ticket | not posted; the agent is told by email that the ticket is closed |

## 3. Act on the email

### Unverified agent claim

- Not posted, no command runs, no participant added, no email to requester or participants.
- Stored as a held email on the matched ticket (or on the desk when none matched), labelled "Unverified sender", with Release and Discard for agents (see agent-api.md).

### Verified agent

Leading lines of the body are read as commands, one per line, until the first line that is not of the form `#word…`:

| Line | Effect |
|---|---|
| `#note` | The whole email becomes an internal note; nothing is sent to the customer |
| `#status pending` \| `on-hold` \| `solved` | Sets the status |
| `#priority low` \| `normal` \| `high` \| `urgent` | Sets the priority |
| `#assign me` \| `#assign @username` | Assigns; the user must be an agent or lead of the desk |
| `#macro <macro name>` | Applies the desk macro with that name (case-insensitive), same service as every other route |

Rules:

- Recognised lines are removed from the posted text. Remaining text is posted as a public reply by that agent; if nothing remains, only the commands are applied.
- Commands are applied in order, as that agent, with that agent's permissions, and recorded in the timeline.
- **Unrecognised or malformed command line** (`#noet`, `#status done`): the whole email is kept as an internal note, no command from the email is applied, nothing goes to the customer, and the agent receives a short email naming the line (FR-018).
- **Recognised but not applicable** (`#assign @someone-not-on-the-desk`, unknown macro name): that command is not applied and is reported to the agent by email and in an agent-only note; the other commands and the reply proceed.
- The agent is never added as a participant. A public reply counts for the SLA exactly as one posted in Discourse.
- An agent emailing a desk address without matching any ticket opens a new ticket only if the mail has other non-agent recipients to act as requester; otherwise it is kept as a held email for review.

### Customer

- Posted as the sender (email-only user created if unknown). `#…` lines are ordinary text.
- If no ticket matched, a ticket is created: next number, status New, priority Normal, sender as requester; acknowledgement sent with subject `[SD-N] <original subject>`.

## 4. Participants from To / CC

Applies when the email was appended to, or created, a ticket and the sender is the requester, an active participant or a verified agent.

For each From, To and CC address that is not already the requester, a participant, or an agent:

| Condition | Result |
|---|---|
| Address is a desk address, any group or category incoming address, the site notification or reply address, or an agent's address | skipped |
| Address is blocked by the site's rules | skipped |
| More new email-only users than the site's per-message cap | extra addresses not added; agent-only note |
| Address was previously removed from this ticket | not added; suggested to agents |
| `arrival` is `subject` and the sender was not authenticated (`pass`) | not added; all new addresses become **suggested participants** |
| otherwise | added as participant; one "You've been added" email |

## 5. Auto-replies and bounces

Recorded on the ticket and in the timeline. They do not change status, do not meet or pause any SLA target, do not add participants, do not run commands, do not trigger linked-file fetches, and do not cause acknowledgement, "added" or solved emails (FR-020).

## 6. Linked files

Only for emails from the ticket's requester or an active participant, after the reply is posted:

- A link is fetched only when its host **exactly** equals a trusted file host of the desk (no subdomain or suffix matching).
- At most 5 per email and 20 per requester per day; the rest are listed in an agent-only note.
- No credentials are sent. `http`/`https` on standard ports only.
- A connection to a private-network address is made only for a host with a site-admin approval for this desk, at every redirect step. Loopback, link-local, unspecified and metadata addresses are never contacted. The decision is made on the address actually connected to.
- Result: attached to the reply (public origin), or agent-only copy plus customer receipt (private origin). The original link always stays in the text.
- Web page instead of file, disallowed type, over 250 MB, or network failure: agent-only note with link and reason; retried about 5 and 30 minutes later, then abandoned.

## Outbound subject

Every email sent for a ticket — replies to requester and participants, agent notifications, plugin emails — has a subject containing `[PREFIX-N]`. The token is added once and not duplicated on replies.
