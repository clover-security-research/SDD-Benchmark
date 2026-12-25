# Contract: Email commands and routing

**Feature**: [spec.md](../spec.md) | **Research**: R4, R5, R6

This contract covers what agents write in email and how inbound mail is routed. It is the user-facing grammar, so changes are contract changes.

## Routing order for an inbound email on a desk group

1. **Sender resolution**: the sender is matched by the group inbox's existing address lookup. Unknown senders become staged users (FR-009).
2. **Header match**: `In-Reply-To` and `References` (first 5 IDs) are matched to a message the desk sent or received for a ticket (FR-010). A match wins (FR-011).
3. **Subject match**: a case-insensitive reference of the desk's prefix in the subject (FR-010). Accepted forms: `SD-1042`, `SD 1042`, `[SD-1042]`, any letter case, with or without brackets. Only tickets of the receiving desk match.
4. **No match**: a new ticket opens with the next reference (FR-013).
5. **Auto-replies and bounces**: recorded on the ticket. Status and response clock are unchanged (FR-014).

Subject matching runs whether or not the group allows unknown sender replies (FR-012).

## Agent commands

Applies when the sender is a member of the desk's agent or lead group (FR-015). Commands are recognised only in the leading lines of the email, one per line, before the reply text (FR-016).

| Line | Effect |
|------|--------|
| `#note` | The whole email is stored as an internal note. Nothing is emailed to requesters or participants (User Story 3 scenario 2). |
| `#status pending` \| `#status on-hold` \| `#status solved` | Sets status as the sender. |
| `#priority low` \| `normal` \| `high` \| `urgent` | Sets priority as the sender. |
| `#assign @username` | Assigns to that user. Only desk agents or leads (FR-018). |
| `#assign me` | Assigns to the sender. |
| `#macro <macro name>` | Applies the named macro as if from the composer (FR-031). |

Rules:
- Recognised command lines are removed from the posted text (FR-017).
- Unknown `#word` lines are ignored. The rest of the email is processed, and an agent-only note lists the unknown commands (User Story 3 scenario 5).
- Quoted customer text in an agent's forward is posted as reply text, not parsed as commands (edge case).
- An agent's email is never a source of linked-file downloads (FR-036).
- The agent is not added as a participant (FR-015).

## Non-agent senders

Command lines are posted as ordinary text and change nothing (FR-019, User Story 3 scenario 6).

## Requester and participant emails

- Posted as public replies under the sender's name (User Story 1 scenarios 1–4).
- Addresses in `From`, `To` and `CC` that are not the requester, a participant, an agent, a desk address or a site reply-by address are added as participants, up to `maximum_staged_users_per_email` (FR-020, FR-021).
- Links whose host exactly matches a trusted file host start a download (FR-036).
- A reply to a Solved ticket within 14 days reopens it to Open. Later, or on a Closed ticket, it opens a linked new ticket (FR-056, FR-057).

## Examples

Agent reply from a phone, changing status and priority:

```text
#status solved
#priority urgent

Fixed in build 4.2.1. Please confirm the update installs.
```

Result: the two command lines are removed, status becomes Solved, priority becomes Urgent, and the posted reply reads `Fixed in build 4.2.1. Please confirm the update installs.`. The solved notification follows (FR-052).

Internal note:

```text
#note
Checked with engineering. Crash dump attached on the original link.
```

Result: the email is stored as an internal note. Nothing is emailed to requesters or participants.

Unknown command:

```text
#close
Thanks, that's all.
```

Result: `#close` is ignored, the reply is posted, and an agent-only note lists `#close` as unknown.
