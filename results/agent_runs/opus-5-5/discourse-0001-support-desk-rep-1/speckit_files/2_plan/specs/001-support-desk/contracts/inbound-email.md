# Contract: Inbound email to a desk

Applies only when `support_desk_enabled` is true and the destination is a desk's group address, or a `PostReplyKey` whose post belongs to a desk ticket. Otherwise core handling is unchanged (FR-001).

## Classification (evaluated once per email)

| Input | Derived flag |
|-------|-------------|
| `is_bounce?` or `is_auto_generated?` | `automated` |
| `authentication_verdict == :fail` or forced `:enqueue` | `auth_failed` |
| `authentication_verdict == :pass` and `!from_email_substituted?` | `auth_aligned` |
| sender in desk agent or lead group | `agent_sender` |
| arrived via `PostReplyKey` owned by sender, post in a desk ticket | `reply_key` |
| `agent_sender && (reply_key \|\| auth_aligned)` | `verified_agent` |

## Routing table (first matching row wins)

| # | Condition | Outcome |
|---|-----------|---------|
| 1 | `auth_failed` | Hold (`auth_failed`); system note; no post, commands, participants, downloads or mail (FR-014) |
| 2 | `agent_sender && !verified_agent` | Hold (`agent_unverified`); system note explaining why (FR-018) |
| 3 | `automated` | If a ticket resolves by headers/reference: record `auto_reply_recorded` event (+ system note with subject/sender); never status change, reopen, participants, downloads. Otherwise drop as today (`block_auto_generated_emails` honoured) (FR-013) |
| 4 | Ticket resolved by reply key | Post on that ticket |
| 5 | Ticket resolved by threading headers within this desk | Post on that ticket (FR-010) |
| 6 | Subject reference(s) for this desk, sender is requester / current participant / agent / lead of that ticket | Post on first such ticket (FR-011) |
| 7 | Subject references a ticket of this desk but sender is not on it | New ticket + link `mentions` + flag (FR-012) |
| 8 | Resolved ticket is `closed` | New ticket + link `follow_up_of` (FR-051) |
| 9 | Otherwise | New ticket; sender (staged if unknown) is requester; agent sender becomes requester (edge case) |

Reference pattern: `/(?<![A-Za-z0-9])\[?(PREFIX)[-\s]?(\d{1,9})\]?(?![A-Za-z0-9])/i` with the desk prefix regex-escaped. Matches `[SD-1042]`, `SD-1042`, `SD 1042`, `sd-1042`. References to other desks or non-existent numbers are ignored.

## Posting

- **Verified agent**: run command parser; if `#note` present → create internal Note (no post, no mail); else post reply as agent (counts as public agent reply for SLA, sets `first_response_at` if unset). Agent is never added as participant (SC-005). Forwarded customer mail from a verified agent (US3-7) is posted on the resolved ticket as the agent.
- **Requester / participant**: post reply as sender; status `solved → open` (within window), `pending/on_hold → open`; update `last_customer_reply_at`; participant addition (below); linked-file capture enqueued.
- **Command-like lines from non-agents**: posted verbatim (FR-019).

## Agent command grammar (verified agents only)

Commands are read from the first lines of the elided body; parsing stops at the first non-blank line not starting with `#`. Each command is one line; case-insensitive keyword; surrounding whitespace ignored.

```text
#note
#status   pending | on-hold | on hold | solved | open
#priority low | normal | high | urgent
#assign   me | @username | username
#macro    <macro name, rest of line, case-insensitive exact match>
```

- Applied in order of appearance, after the reply/note is created, each via the same service and guardian as in-app (FR-016).
- `#note` anywhere in the leading block turns the whole remaining body into an internal note.
- Unknown keyword or invalid argument → stripped, collected, one system note `"Ignored commands: …"` (FR-017).
- Command lines are removed from the posted text; if nothing remains and no `#note`, no post is created (commands still apply).

## Participants (FR-020)

Only when: not `automated`, not `auth_failed`, sender is the ticket's requester or a current participant. Candidates: From, To, CC addresses. Excluded: desk incoming addresses of every desk, `should_invite?`-excluded addresses (notification email, reply-by-email pattern, group/category inbound addresses), agents/leads of this desk, existing requester/participants, addresses of removed participants (not re-added automatically). New users staged; total new staged users capped at `maximum_staged_users_per_email`; overflow listed in a system note. Each added participant → `participant_added` event + one added-participant email.

## Linked-file capture trigger (FR-033)

Only for posts by requester/participants from non-`automated`, non-held email. Links extracted from the cooked post; host must exactly match `desk.trusted_file_hosts` or `support_desk_private_file_hosts`; one `FileCapture` row + job per unique URL (max 10 per email).
