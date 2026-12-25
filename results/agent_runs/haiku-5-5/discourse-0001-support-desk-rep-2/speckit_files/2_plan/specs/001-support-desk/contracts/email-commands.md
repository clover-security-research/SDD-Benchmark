# Contract: Email commands and routing

**Covers**: FR-007 to FR-013, FR-019, FR-022, FR-023 (email path). Feature: [spec.md](../spec.md) | Plan: [plan.md](../plan.md)

This is the external contract that desk agents and customers rely on when they email the desk. It defines routing, the command grammar, and the outcome of each case. Behaviour is covered by the test cases in the last section.

## Routing (inbound email to a desk group address)

Routing runs in this order. The first rule that matches decides the outcome.

1. **Bounce or automatic reply** (out-of-office, bounce): record the email on the matched ticket when one exists, and leave the status unchanged (FR-013). If no ticket matches, the bounce is dropped as today.
2. **Subject reference**: the first reference in the subject that matches a ticket on the receiving desk (`SD-1042`, `SD 1042`, `[SD-1042]`, case-insensitive). Ignores `allow_unknown_sender_topic_replies` (FR-008). A reference to another desk, or to a number that does not exist on this desk, does not match and is ignored (spec edge cases).
3. **Reply headers**: `In-Reply-To` and `References` (first five message IDs) matched against `IncomingEmail` and `EmailLog` for this desk's tickets (FR-007a).
4. **New ticket**: otherwise a new ticket is created with the next reference, status `new`, priority `normal` (FR-002, US1 scenario 1).

If step 2 matches more than one reference on this desk, the first wins and the email is posted there. An agent-only note lists the other reference (spec edge case).

## Sender classes

| Class | Test | Effect |
|---|---|---|
| Agent | Sender's address is one of the user's own emails, the user is in the desk's agent or lead group, and `ensure_authenticated!` passes | Reply posted under the agent's name. Agent commands apply. Agent is not added as a participant (FR-009). |
| Requester or participant | Known or new sender, not an agent | Reply posted as the sender. Addresses on the email become participants (FR-014). Commands are ordinary text (FR-012). |
| Agent-looking but not verified | Agent group member, but the address is not theirs or authentication fails | Treated as an ordinary external sender (spec edge case; research R2). |

## Command grammar

Commands are recognised only in the leading block of an agent's email. The block is the consecutive lines at the top that each start with `#`, followed by a command word. Blank lines are not allowed inside the block. The first line that is not a command ends the block (FR-010).

```text
#note                          → whole email posted as an internal note (no other commands needed)
#status  <new|open|pending|on hold|solved|closed>
#priority <low|normal|high|urgent>
#assign  me | @username
#macro   <macro name>
```

Rules:
- `#note` applies to the whole email. It is posted as an internal note, and the command line is removed from the text (spec US3 scenario 2).
- `#status` and `#priority` values are case-insensitive. `on hold` and `on_hold` are both accepted.
- `#assign @username` is refused if the username does not exist or is not in the agent group. The refusal is an agent-only note, and the email is still posted (spec US3 scenario 4).
- Each command line is removed from the posted text (FR-010). Command lines are applied in the order they appear.
- Unknown commands (for example `#frobnicate`) and unknown values (for example `#status reopened`) are ignored. The rest of the email is posted. An agent-only note lists every ignored item (FR-011).

## Command effect (agent path)

| Command | Effect | Timeline event |
|---|---|---|
| `#note` | Post as internal note | none (the note is the event) |
| `#status <value>` | Set status. `solved` sends the solved email to requester and participants (FR-041). | `status_changed` |
| `#priority <value>` | Set priority | `priority_changed` |
| `#assign me` | Assign to the sending agent | `assigned` |
| `#assign @user` | Assign to the named agent | `assigned` |
| `#macro <name>` | Apply the named macro exactly as the composer does (FR-022) | `macro_applied` plus each action's own event |

The reply text is posted once, after the commands are applied (FR-025). Status is applied before the post, so a `solved` status does not show a `#status` line in the text (spec US3 scenario 3).

## Non-agent sender with commands

A requester or participant who writes `#status solved` gets the line posted as ordinary text. The ticket does not change (FR-012, spec US3 scenario 6).

## Macros by email

`#macro <name>` runs `SupportDesk::Macros::Apply` with the agent as the applying actor. Macro actions run with desk authority (FR-023). If the name is unknown, an agent-only note is added and the rest of the email is posted.

## Test cases (acceptance)

| # | Input | Expected |
|---|---|---|
| E1 | New email to desk address, no reference | One ticket, number next, status `new`, priority `normal` |
| E2 | Reply with no threading headers, subject `Re: [SD-1042] ...` | Added to `SD-1042`, no new ticket |
| E3 | Reply with matching `In-Reply-To`, no reference in subject | Added to that ticket |
| E4 | Subject `sd 1042` | Matched to `SD-1042` |
| E5 | Subject reference, group `allow_unknown_sender_replies` off, unknown sender | Still matched (FR-008) |
| E6 | Out-of-office on a ticket | Recorded, status unchanged (FR-013) |
| E7 | Subject `SD-9999` (no such ticket) | New ticket, reference not used |
| E8 | Subject `SD-1042` on desk `OTHER` | Not matched on this desk; new ticket |
| E9 | Subject `SD-1 and SD-2` | Posted to `SD-1`; agent note lists `SD-2` |
| E10 | Agent from own address, `#note` first line | Internal note, not public |
| E11 | Agent, `#status solved` first line | Ticket solved; solved email sent; command line absent from post |
| E12 | Agent, `#assign @nobody` | Email posted; agent note reports unknown user |
| E13 | Agent, `#status reopened` and `#frobnicate` | Both ignored; post made; agent note lists both |
| E14 | Requester writes `#status solved` | Posted as text; status unchanged |
| E15 | Agent writes from an address not theirs | Treated as external; no commands |
| E16 | Agent email with failed authentication | Treated as external; no commands (research R2) |
| E17 | Agent `#macro grant-beta` | Macro applied; same result as composer |
| E18 | Requester copies new address | Participant added, one "You've been added" email |
| E19 | Copied address is the desk's own address | Not added |
| E20 | Participant limit exceeded | Up to `maximum_staged_users_per_email` added; email still posted |
