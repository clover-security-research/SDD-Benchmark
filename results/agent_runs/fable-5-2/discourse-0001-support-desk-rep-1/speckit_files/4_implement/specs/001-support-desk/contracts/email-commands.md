# Contract: Inbound Email Handling and Agent Email Commands

Requirements: FR-010 to FR-028, FR-062. Background: [research R4 to R7, R10](../research.md).

## 1. Routing decision for mail addressed to a desk

Input: an email that core has accepted for a group whose desk exists and is healthy, with the sender user already resolved from From (existing lookup; staged user if unknown).

```text
auto-generated or bounce?
  └─ yes → record on the matched ticket (if sender gate passes) as an agent-visible entry;
           no status change, no reopen, no participants, no link fetch, no outgoing mail. STOP.

match ticket T:
  1. threading headers  → ticket of THIS desk that sent/received that message id
  2. else subject       → reference(s) with THIS desk's prefix; first one the sender is already on

sender S relative to T:
  ├─ agent/lead of desk
  │     ├─ verified   → AGENT PATH (section 3)
  │     └─ unverified → HOLD (section 2)
  ├─ requester or active participant of T
  │     ├─ T closed   → new ticket, predecessor = T
  │     ├─ verified   → reply on T; new To/CC → active participants
  │     └─ unverified → reply on T flagged "unverified"; new To/CC → pending participants
  └─ anyone else (incl. removed or pending participants, or no T matched)
        → new ticket; if T matched: possibly_related = T (agents only)
```

Guarantees:

- The group's "allow unknown sender replies" setting is never read or changed.
- A stranger's mail never adds them to T, never triggers any mail about T, and their acknowledgement mentions only the new reference.
- An agent or lead is never added as a participant.
- An agent emailing with no matched ticket opens a new ticket with themselves as requester and gets no agent path on it unless verified.

## 2. Verification

| Evidence | Verified? |
|---|---|
| Trusted `Authentication-Results` (configured authserv-id) with DMARC `pass`, sender address not taken from a substitute header | Yes |
| Sent to a reply-key address belonging to that user for a post on that ticket, and DMARC verdict is not `fail` | Yes |
| DMARC `fail` | Core's existing rejection/hold applies |
| Anything else (no authserv-id configured, `none`, `neutral`, missing header) | No |

**HOLD** (unverified mail claiming an agent/lead): no post under the agent's name; no command or macro runs; nothing is sent to requester or participants; a held-email record is created and an agent-only note on the ticket (or on the desk's review list if no ticket matched) says an unverified message claiming to be from *that agent* is waiting. Agents may **release** it (posted as plain text attributed to the releasing action, commands never executed) or **discard** it.

## 3. Agent path

### Grammar

Applied to the body *after* quoted history and signatures have been trimmed by the existing inbound-mail logic.

```text
commands   = { blank-line } , { command-line } ;
command-line = "#" , name , [ whitespace , argument ] , end-of-line ;
```

Parsing stops at the first line that is not a command line. Names and arguments are case-insensitive; surrounding whitespace is ignored. At most 10 command lines are read.

| Command | Argument | Effect |
|---|---|---|
| `#note` | none | The whole email, with its attachments, becomes an internal note |
| `#status` | `pending` · `on-hold` · `solved` | Status change |
| `#priority` | `low` · `normal` · `high` · `urgent` | Priority change |
| `#assign` | `me` · `@username` | Assign; target must be an agent or lead of the desk |
| `#macro` | macro name (rest of line, exact name match within the desk, case-insensitive) | Apply macro via the shared apply service |

### Behaviour

- Every command line that was read is removed from the posted text, valid or not.
- Unknown commands, invalid values, unknown macros and refused assignees are ignored and listed in one short agent-only note.
- Commands execute as the agent through the same services and permission checks as the UI; each change is recorded in the timeline with `route: email`.
- Order: `#note` decides the post type first; the post is created; then `#priority`, `#assign`, `#macro`, `#status` run in the order written.
- A body that is empty after removing commands creates no post; the commands still run.
- Command-like lines after the first non-command line, in quoted history, or in the elided part are never executed.
- Mail from anyone who is not a verified agent is never parsed for commands; such lines are posted as ordinary text.

### Keeping doubtful content internal

The email is posted as an **internal note** when any of these is true:

1. A leading `#note` command.
2. It replies (reply key or `In-Reply-To`) to a post that is itself an internal note.
3. A line starting with `#note` appears anywhere in the first 10 lines of the trimmed body (misplaced below a greeting, indented or otherwise mangled). An agent-only notice explains why it was kept internal.

An internal note sends nothing to the requester or participants and does not count as an agent reply for SLA.

## 4. Participants from To / CC

Considered only for verified requester/participant mail (active) or unverified mail (pending), never for auto-generated mail.

Skipped addresses: any desk address, any group incoming address, the site's notification and reply-by-email addresses, and addresses of agents or leads of the desk.

Limits: the site's existing staged-users-per-email limit; per-sender daily cap on added-emails. Addresses over a limit are listed in an agent-only note and receive nothing.

Each newly **active** participant receives exactly one "You've been added to [SD-n]" email: public replies so far, oldest first, attachments as links, a portal sign-in link (single-use, 30 minutes). Pending participants receive nothing until approved.

## 5. Outgoing mail about a ticket

- Subject of every ticket email contains `[PREFIX-n]` exactly once.
- Acknowledgement: one per new ticket, never in response to auto-generated mail, subject to the per-sender hourly cap.
- Solved email: one per transition into Solved, to requester and each active participant, with `PREFIX-n-transcript.pdf` (customer transcript) and rating links.
- No mail to requester or participants ever contains internal-note content, agent-only notes or timeline entries.

## Contract tests to write (fixtures as `.eml`)

1. Headers stripped, subject `Re: [SD-1042] …` / `sd-1042` / `SD 1042`, from requester → lands on SD-1042 with the group's unknown-sender setting both on and off.
2. Same subject from a stranger → new ticket, `possibly_related` set, stranger not in `topic_allowed_users` of SD-1042, acknowledgement contains only the new reference.
3. Valid `In-Reply-To` for SD-1042 from a stranger → same as 2.
4. Headers point at SD-7, subject names SD-9 → SD-7.
5. Forged agent From with `#status solved` and `#macro Grant beta access` → held; status unchanged; no membership change; no outgoing customer mail.
6. Verified agent with three commands then text → all applied, text only posted.
7. Verified agent, `#note` after "Hi team," → internal note with notice.
8. Verified agent replying to a note notification without `#note` → internal note.
9. Requester mail beginning `#status solved` → posted verbatim, status unchanged.
10. Commands inside quoted history only → not executed.
11. Forged requester From with a new CC → reply posted flagged unverified, CC pending, CC receives nothing.
12. CC list containing desk address, another desk's address, reply address, an agent → none added.
13. CC list over the staged-user limit → only up to the limit added; rest in an agent-only note.
14. Auto-reply to a Solved ticket → recorded; still Solved; no acknowledgement.
15. Removed participant mails with the reference → new ticket, not re-added.
16. Reply to a Closed ticket from its requester → new ticket linked to the old one.
