# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD v1.3 — Support Desk: run customer support from a Discourse group inbox. Turn an existing group inbox into a lightweight help desk with tickets, references, statuses, SLA, macros, internal notes, agent-by-email commands, linked-file capture, and a requester portal that needs no forum account."

## Overview

Support Desk turns an existing group inbox into a help desk. Each customer conversation becomes a **ticket** with a short reference (for example `SD-1042`), a status, a priority, an assignee and an SLA clock. Agents work tickets in Discourse or from their own mailbox, use **macros** for common answers that also perform actions, and write **internal notes**. Requesters see their tickets in a **portal** without a forum account. The feature ships off by default.

## Clarifications

### Session 2026-12-24

No one was available to answer questions. Each decision below was made by the spec author. Where a decision departs from or tightens the source PRD, the reason is given so the owners can review it.

- Q: Can an unauthenticated third party who knows or guesses a reference (`SD-1042`) put themselves on a ticket and read it? → A: No. A subject reference only attaches an email to a ticket when the sender is already the requester, a participant or an agent of that ticket. Anyone else who quotes a reference gets a new ticket, linked to the referenced one for agents only, and gains no access to the referenced ticket. (PRD FR-6/FR-9 would otherwise let anyone obtain the full conversation history via the "you've been added" email.)
- Q: Is an email whose `From` matches an agent address enough to act as that agent? → A: No. `From` is trivially forged. Agent treatment (posting as the agent, commands, macros) requires that the sender passes the site's sender-authentication checks. Otherwise the email is handled as an ordinary external sender and no commands run.
- Q: Who may a macro add people to, and with whose authority does it run? → A: A macro's "add requester to group" action may only target groups on a desk-level allowlist that only site admins can edit. Automatic, staff and admin-level groups can never be on it. Macros keep working after their author leaves, but they never exceed what the allowlist permits. Creating or editing a macro that contains a group action is limited to desk leads. (PRD §7.3/FR-15/FR-16 would otherwise let any agent grant any group, including admin, to any requester.)
- Q: Does the solved email's transcript include internal notes? → A: No. The customer transcript contains public replies only. The agent "Export transcript" includes internal notes. They are two distinct outputs. (PRD §5.7 requires the "same document", which would leak internal notes and conflicts with G4.)
- Q: May portal pages be served from a cache shared between visitors? → A: No. Portal pages show one person's private data and must never be served to anyone but that person. The 300 ms p95 target must be met without sharing responses between requesters. (PRD §9.4 proposes the shared anonymous cache.)
- Q: Can a desk lead make the site fetch from internal/private network addresses? → A: Only site admins can approve a trusted file host that resolves to a private or internal address. Leads can add public hosts and can request internal hosts for admin approval. Internal-host approval applies only to that exact host for linked-file fetches, never to redirect targets, and never to loopback, link-local or cloud-metadata addresses. (PRD §7.4 would let a lead point the server at any internal service.)
- Q: Ticket prefix editable after tickets exist? → A: No. It is locked once the desk has any ticket, so references in old emails keep matching. (PRD open question 1.)
- Q: Who sees CSAT results? → A: Desk leads and site admins see individual ratings and comments. Agents see only aggregate desk figures. (PRD open question 2.)
- Q: Is "Closed" visible in the portal list? → A: Closed tickets are hidden from the default portal list and shown when the requester selects a "Show closed" filter. (PRD open question 3.)
- Q: PDF or HTML transcript? → A: PDF only in v1. (PRD open question 4.)
- Q: Business hours for SLA? → A: Not in v1. SLA clocks run 24/7. (PRD open question 5.)
- Q: What does "assign to the applying agent" do when an SLA rule applies the macro? → A: The action is skipped and recorded as skipped on the ticket timeline, because there is no applying agent. Macros that contain it are flagged when selected for an SLA rule.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every email conversation becomes one referenced ticket (Priority: P1)

A customer emails the support address. The conversation becomes a ticket with the next reference for the desk. The customer's acknowledgement carries the reference in the subject. When the customer, or a colleague, replies later — even from a mail client that drops threading information — the reply lands on the same ticket because the subject carries the reference.

**Why this priority**: This is the foundation. Every other story depends on tickets and references, and it addresses the top customer ask and the 23% duplicate-conversation problem.

**Independent Test**: Enable the feature, create a desk on a group with an incoming address, send an email, then send a reply with all threading headers removed but the reference in the subject. Verify one ticket with two replies.

**Acceptance Scenarios**:

1. **Given** a desk exists, **When** a new customer emails its address, **Then** one ticket is created with status New, priority Normal, the next reference, and an acknowledgement whose subject contains `[SD-n]`.
2. **Given** an existing ticket, **When** its requester replies with no threading headers and the subject contains `SD-1042`, `[SD-1042]` or `sd 1042` (any case), **Then** the reply is added to that ticket and no new ticket is created.
3. **Given** a ticket SD-1042 and an email from a sender who is neither its requester, a participant nor an agent, **When** its subject contains `SD-1042`, **Then** a new ticket is created, no content of SD-1042 is disclosed to that sender, and the sender is not added to SD-1042.
4. **Given** a desk's group has "allow unknown sender replies" turned off, **When** a requester replies using a subject reference, **Then** the reply is still added to the ticket.
5. **Given** a ticket with a reference, **When** any email is sent about it, **Then** its subject contains `[SD-n]`; references are never reused.
6. **Given** an auto-reply or bounce arrives for a ticket, **When** it is processed, **Then** it is recorded on the ticket and the ticket's status does not change.

---

### User Story 2 - Agents work a ticket entirely from their mailbox (Priority: P1)

An agent replies from their phone to a desk email. The reply appears under the agent's own name, counts for SLA, and the first lines can set status, priority, assignee, apply a macro, or turn the email into an internal note.

**Why this priority**: A third of agent replies at design partners come from a mail client, and one partner's entire need is `#status solved` from Outlook.

**Independent Test**: As an agent whose email passes sender authentication, send an email with `#status solved` and reply text to a ticket. Verify the post is under the agent's name, the commands are stripped, and the ticket is Solved.

**Acceptance Scenarios**:

1. **Given** an authenticated email from an agent or lead, **When** it replies to a ticket, **Then** it is posted as that agent, the agent is not added as a participant, and it counts as the agent's public reply for SLA.
2. **Given** such an email beginning with `#note`, **Then** the whole email becomes an internal note and is never sent to requesters or participants.
3. **Given** commands `#status`, `#priority`, `#assign @username` / `#assign me`, and `#macro <name>`, **When** processed, **Then** each is applied as that agent, stripped from the posted text, and recorded on the ticket timeline with the agent as actor.
4. **Given** an unknown command, **Then** it is ignored and listed in an agent-only note.
5. **Given** an email claiming an agent's address in `From` that fails sender authentication, **Then** it is handled as an external sender: no commands run, command lines are posted as ordinary text, and no internal note, status change or macro results.
6. **Given** a sender who is not an agent writes `#status solved`, **Then** the line is posted as ordinary text and nothing changes.
7. **Given** an agent forwards back a customer email they were CC'd on, **Then** it updates the ticket under the agent's name, and the agent is not treated as the requester.

---

### User Story 3 - Internal notes never reach customers (Priority: P1)

Agents discuss a ticket in internal notes, in Discourse or by email. Requesters and participants never see them.

**Why this priority**: Trust-critical. A single leak is a serious incident.

**Independent Test**: Add notes by every route, then inspect every customer-visible output.

**Acceptance Scenarios**:

1. **Given** an internal note on a ticket, **Then** it is absent from every email to requesters and participants, from the portal pages and their data, from the customer transcript, and from the "you've been added" history email.
2. **Given** an internal note, **Then** it is visible only to members of the agent and lead groups (and admins) on that desk's tickets, with no change to whisper visibility elsewhere on the site.
3. **Given** an internal note, **Then** it does not count as a public reply for SLA.
4. **Given** agent-only system notes (unknown commands, failed file downloads), **Then** they follow the same rules as internal notes.

---

### User Story 4 - Requester portal without a forum account (Priority: P2)

A requester enters their email at the portal, receives a sign-in link, and sees their tickets and their own history, can reply and can mark a ticket solved. They never get a forum login and never look signed in to the forum.

**Why this priority**: Second most requested capability; removes the "did you get my email?" load.

**Independent Test**: As an email-only customer with two tickets, request a link, follow it, list tickets, open one, reply, mark solved.

**Acceptance Scenarios**:

1. **Given** any email address, **When** it is submitted for a sign-in link, **Then** the response is identical whether or not the address has tickets, and a link is sent only if it has at least one.
2. **Given** a sign-in link, **Then** it works once, within 30 minutes; a second use or a late use fails with a message offering a new link.
3. **Given** a signed-in requester, **Then** a portal session lasts 30 days and is not a forum session: no forum UI is shown, no forum login state is created, and they are not counted as an active forum user.
4. **Given** a portal user, **When** they open the ticket list, **Then** they see only tickets where they are the requester or a participant, newest first, 30 per page, with Closed tickets behind a "Show closed" filter.
5. **Given** a portal user, **When** they open a ticket they are not on (including by guessing a reference), **Then** they get the same "not found" response as for a ticket that does not exist.
6. **Given** a ticket page, **Then** it shows public replies, attachments and status only, and lets the requester or a participant reply (posted as them) and mark it solved.
7. **Given** two different requesters, **Then** no portal response for one is ever delivered to the other, regardless of load or caching.
8. **Given** every portal page, **Then** an equivalent machine-readable form is available at the same path with `.json`.
9. **Given** a participant who is also a real forum account, **Then** the portal still shows only their ticket data and grants no extra forum access.

---

### User Story 5 - Macros that reply and act (Priority: P2)

An agent applies a macro to insert reply text and run a list of actions (status, priority, tags, assign, add requester to an approved group, internal note). The result is the same whether applied from the composer, by email, through the API, or by an SLA rule.

**Why this priority**: Cuts median clicks per solved ticket from 9 to 4.

**Independent Test**: Create a macro with reply text and three actions; apply by all four routes to equivalent tickets; compare outcomes.

**Acceptance Scenarios**:

1. **Given** a macro with placeholders for requester name, ticket reference, agent name and ticket subject, **When** applied, **Then** the placeholders are filled in.
2. **Given** any agent, **When** they create, edit or delete a macro without a group action, **Then** it succeeds and the macro shows who last edited it.
3. **Given** an agent who is not a lead, **When** they try to create or edit a macro containing a group action, **Then** it is refused; leads and admins can.
4. **Given** a macro group action, **Then** the group picker offers only groups on the desk's allowlist; automatic, staff and admin-level groups can never be offered or applied.
5. **Given** a macro applied by any of the four routes, **Then** the same actions run in order, and the timeline records each action with the real acting agent (or "SLA rule" for rule-triggered), not a generic system identity.
6. **Given** the macro's author has left the team, **Then** the macro still works.
7. **Given** a group action is applied, **Then** the group membership change appears in the group's normal history.
8. **Given** a macro applied by an SLA rule, **Then** reply text is posted by the desk's designated system author and "assign to applying agent" is skipped and recorded.
9. **Given** a macro whose group is later removed from the allowlist, **Then** applying the macro skips that action and records why.

---

### User Story 6 - Colleagues and partners join by CC (Priority: P2)

A requester CCs a colleague. The colleague becomes a participant, receives one "you've been added" email with the public conversation so far and a portal link, and receives later ticket emails.

**Why this priority**: Fernhill and Northwind rely on this; it also underpins partner ticketing bridges.

**Independent Test**: Reply as the requester with a new CC; verify participant creation, the single welcome email, and no internal content.

**Acceptance Scenarios**:

1. **Given** a message from the requester or an existing participant, **When** it has new To or CC addresses, **Then** each becomes a participant (a staged user if needed), subject to the existing per-email staged-user cap, except desk addresses, the site's own reply addresses and agents.
2. **Given** a message from a sender who is not the requester, a participant or an agent, **Then** no address on it becomes a participant.
3. **Given** a new participant, **Then** they receive exactly one welcome email with public replies oldest first, attachments as links, and a portal sign-in link — never internal notes.
4. **Given** an address that is a known auto-responder, no-reply or mailing-list address, **Then** the participant is added without a welcome email loop: an automatic reply to a welcome email never triggers another welcome or reply.
5. **Given** the requester or an agent, **Then** they can remove a participant from the ticket sidebar or portal, and a removed participant loses portal access to that ticket.

---

### User Story 7 - Solve, transcript and satisfaction rating (Priority: P2)

When a ticket becomes Solved, the requester and participants get a solved email with a PDF transcript of the public conversation and a one-click Good/Bad rating with optional comment. A requester reply within 14 days reopens it. A later reply opens a new linked ticket.

**Why this priority**: Required by design partners for audit files; closes the loop with customers.

**Independent Test**: Solve by each route; verify the email, attachment contents, rating and reopen window.

**Acceptance Scenarios**:

1. **Given** a ticket moves to Solved by an agent, `#status solved`, a macro or the requester in the portal, **Then** the requester and participants get a solved email with `SD-n-transcript.pdf`.
2. **Given** the customer transcript, **Then** it contains every public reply with author, timestamp and attachments, and no internal notes or agent-only system notes.
3. **Given** an agent uses Export transcript, **Then** the PDF contains public replies and internal notes, each labelled, with authors and timestamps.
4. **Given** a rating link in the solved email, **Then** one click records Good or Bad against that ticket and offers an optional comment. The link is specific to the recipient and ticket, can only record one rating per recipient (later clicks change it), and cannot be used to read ticket data.
5. **Given** a Solved ticket, **When** the requester replies within 14 days, **Then** it reopens; after 14 days, the reply opens a new ticket linked to the old one.
6. **Given** automatic closing after N days solved (default 14), **Then** the ticket becomes Closed.

---

### User Story 8 - Customer files shared as links are captured (Priority: P3)

When a requester or participant email links to a file on a trusted host, the desk downloads it (up to 250 MB), attaches it to that reply and keeps the original link. Leads manage the host list; internal hosts need admin approval.

**Why this priority**: Valuable (crash dumps) but the ticket flow works without it.

**Independent Test**: Send an email linking a file on a shipped trusted host and one on an admin-approved internal host; verify attachments.

**Acceptance Scenarios**:

1. **Given** a link on a trusted host in a requester or participant email, **Then** the file is attached to that reply, the link stays in the post, and it appears in the ticket view, the portal and later emails.
2. **Given** the shipped host list (drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com, app.box.com), **Then** each is trusted on a new desk.
3. **Given** a lead adds or removes a public host, **Then** it takes effect for subsequent emails and the change is recorded.
4. **Given** a lead requests an on-prem host (for example `files.northwind.lan`), **Then** it is fetched only after a site admin approves that host.
5. **Given** a trusted host redirects, **Then** every redirect destination is re-checked; a redirect to a private, loopback, link-local or metadata address is refused unless that exact host is admin-approved.
6. **Given** a file larger than 250 MB, or a failed download, **Then** an agent-only note records the URL and reason, and up to two retries occur at about 5 and 30 minutes.
7. **Given** a link from an agent, an unknown sender who was not accepted onto the ticket, or a host not on the list, **Then** nothing is downloaded.
8. **Given** downloads, **Then** they apply to nothing else on the site (no change to other site fetches).

---

### User Story 9 - Desks, conversion, settings and reporting (Priority: P3)

A site admin creates a desk from a group with an incoming address and picks agent and lead groups. Leads configure SLA, branding, prefix and hosts and convert existing group-inbox PMs into tickets. Dashboards show tickets per status, SLA breaches, first-response time and CSAT.

**Why this priority**: Required to start, but the scope is administrative and can follow the core flows.

**Independent Test**: Create a desk, change settings as a lead, convert existing PMs, view the dashboard.

**Acceptance Scenarios**:

1. **Given** a site admin and a group with an incoming address, **Then** they can create exactly one desk for that group with an agent group, a lead group and a prefix (default `SD`); creation and group changes are written to the staff action log.
2. **Given** a non-admin, **Then** they cannot create a desk or change its groups.
3. **Given** a lead, **Then** they can change SLA policy, portal title and logo, prefix (until the first ticket exists), trusted public hosts and auto-close days; agents cannot. Each change is recorded on the timeline with the actor.
4. **Given** a lead runs bulk conversion, **Then** each eligible group-inbox PM becomes a ticket, numbered in creation order, with no change to its posts.
5. **Given** SLA rules, **Then** they are evaluated at least every 10 minutes and apply a macro when their condition is met.
6. **Given** dashboards, **Then** leads and admins see individual CSAT; agents see aggregates only.

---

### Edge Cases

- Two emails for the same new conversation arrive at once: each ticket number is unique and no number is skipped or reused; duplicates are not created for a single email.
- The same address is requester and CC on one message, or appears in both To and CC: one participant, not two.
- A subject references a ticket of a different desk: it does not match; a new ticket opens on the receiving desk.
- An agent loses agent-group membership: subsequent emails from them are treated as external; their earlier posts and macros remain.
- A requester's address belongs to a real forum account: that account is used; the portal still grants only ticket data.
- A staged requester is later merged or becomes a real account: portal access to their tickets continues.
- Email security scanners fetch sign-in or rating links automatically: a scanner fetch must not consume a sign-in link or record a rating.
- A very large email, many CCs, or many links: bounded by the staged-user cap and a per-email limit on downloaded links.
- Portal load of about 5,200 page views in 20 minutes after 1,400 solved emails stays within the speed target without sharing responses between users.
- A macro references a deleted agent, group, tag or macro: the action is skipped and recorded; remaining actions continue.
- Whisper audience on desk topics is removed when the desk is deleted or a topic is no longer a ticket.
- The feature is switched off: tickets remain as ordinary group PMs, the portal and desk emails stop, and nothing is deleted.
- A non-desk group's inbox is unaffected in every respect.

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001**: A site admin MUST be able to create one desk per group from a group with an incoming email address, choosing an agent group (that group), a lead group, and a ticket prefix (default `SD`).
- **FR-002**: Each desk MUST number tickets sequentially from 1. A number MUST be allocated at ticket creation, never reused and never skipped by concurrent arrivals. The reference MUST appear as `[PREFIX-n]` in the subject of every email sent about the ticket, and in the portal, agent lists and search.
- **FR-003**: A ticket MUST have status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (any agent), requester, participants, SLA due time and tags.
- **FR-004**: The prefix MUST be locked once the desk has any ticket.
- **FR-005**: A lead MUST be able to convert existing group-inbox PMs to tickets in bulk; references follow PM creation order; posts are unchanged.
- **FR-006**: The feature MUST be controlled by a site setting that is off by default; when off, no desk behaviour, portal or desk emails are active.

**Inbound email**

- **FR-007**: The sender of every inbound email MUST be resolved by primary or secondary address with the group inbox's existing lookup; an unknown sender becomes a staged user.
- **FR-008**: An inbound email to a desk address MUST join an existing ticket of that desk when (a) its reply headers match a message sent or received for that ticket, or (b) its subject contains that desk's reference in any of the forms `[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive. Otherwise it MUST open a new ticket. Rule (b) MUST work regardless of the group's "allow unknown sender replies" setting.
- **FR-009**: Joining by rule (b) MUST be allowed only when the sender is the ticket's requester, a participant or an agent/lead. Any other sender MUST get a new ticket, visibly linked to the referenced one for agents only, with no disclosure of and no access to the referenced ticket. The same MUST hold for rule (a) when the sender is not authorised on that ticket.
- **FR-010**: An email MUST be treated as an agent working the ticket only when the sender is in the agent or lead group AND passes the site's sender-authentication checks. Such an email is posted as that agent (reply, or internal note with `#note`), does not add the agent as a participant, counts as the agent's public reply for SLA when it is a reply, and has its commands applied as that agent. Otherwise it MUST be handled as an external sender with commands posted as plain text.
- **FR-011**: Agent email MUST support, one per line before the reply text: `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username` / `#assign me`, `#macro <macro name>`. Commands MUST be stripped from the posted text; unknown commands MUST be ignored and listed in an agent-only note.
- **FR-012**: Auto-replies and bounces MUST be recorded on the ticket and MUST NOT change status, add participants, or cause outbound emails.

**Participants**

- **FR-013**: When the sender is the requester or a participant (or an agent), every other address on From, To and CC MUST become a participant (staged user if needed), except addresses already on the ticket, desk addresses, the site's own reply addresses, and agents; the existing staged-users-per-email cap applies.
- **FR-014**: Each newly added participant MUST receive exactly one welcome email with the public conversation so far, oldest first, attachments as links, and a portal sign-in link. It MUST contain no internal content.
- **FR-015**: The requester, an agent or a lead MUST be able to remove a participant; removal MUST end their portal and email access to that ticket.

**Internal notes**

- **FR-016**: Internal notes MUST be visible only to the agent and lead groups and administrators, applied to desk tickets only, without changing site-wide whisper settings.
- **FR-017**: Notes MUST NOT be emailed to requesters or participants, appear in the portal or its data, appear in any customer-facing transcript or history email, or count as a public reply for SLA.

**Macros**

- **FR-018**: A macro MUST have a name, optional reply text with the placeholders requester name, ticket reference, agent name and ticket subject, and an ordered list of actions: set status, set priority, add tags, assign (applying agent or named agent), add requester to group, add internal note.
- **FR-019**: Any agent MUST be able to create, edit and delete macros shared across the desk; each shows who last edited it. Macros containing an "add requester to group" action MUST be creatable and editable only by leads and admins.
- **FR-020**: The "add requester to group" action MUST be limited to a desk-level allowlist of groups editable only by site admins. Automatic, staff and admin-level groups MUST never be allowed. The picker MUST list only allowlisted groups, and the allowlist MUST be re-checked every time the action runs.
- **FR-021**: A macro MUST give the same result from the composer, from `#macro`, from the API, and from an SLA rule. Actions MUST be attributed in history to the real actor (the agent, or the SLA rule), never to an anonymous system identity, and macros MUST keep working when their author is gone.
- **FR-022**: A macro action that cannot run (missing target, not allowlisted, no applying agent) MUST be skipped and recorded with the reason, and the remaining actions MUST continue.
- **FR-023**: Group additions MUST be recorded in the group's normal membership history.

**Linked files**

- **FR-024**: When a requester or participant email contains a link on a trusted host, the file MUST be downloaded (up to 250 MB) and attached to that reply, keeping the original link in the post. Links in emails from other senders MUST NOT be fetched.
- **FR-025**: A new desk MUST ship the host list in User Story 8. Leads MUST be able to add and remove public hosts. A host that resolves to a private or internal address MUST work only after a site admin approves that exact host.
- **FR-026**: Downloads MUST check every redirect destination. Loopback, link-local and cloud-metadata addresses MUST never be reachable. An internal-host approval MUST apply only to the approved host, only for these downloads, and never to redirect destinations or any other site fetch.
- **FR-027**: On failure the desk MUST add an agent-only note with the URL and reason and retry twice (about 5 and 30 minutes later).
- **FR-028**: Downloaded files MUST follow the site's normal upload rules for type and safety and be owned by the email's sender.

**Portal**

- **FR-029**: An email submitted for sign-in MUST return an identical response whether or not it has tickets, with rate limiting per address and per client; a link is sent only when at least one ticket exists. Links MUST be single-use, valid 30 minutes, and unconsumable by automated link scanners.
- **FR-030**: The portal session MUST last 30 days, MUST be separate from the forum session, and MUST NOT create a forum login, mark the visitor as signed in, count them as active, or show forum UI.
- **FR-031**: The portal ticket list MUST show tickets where the user is requester or participant, newest first, 30 per page, with reference, subject, status and last update; Closed tickets MUST be behind a filter.
- **FR-032**: The ticket page MUST show public replies, attachments and status and let the requester and participants reply (posted as them) and mark solved. Access to a ticket the user is not on MUST be indistinguishable from a missing ticket.
- **FR-033**: Every portal page MUST have a machine-readable equivalent at the same path with `.json`.
- **FR-034**: Portal responses MUST NOT be shareable between requesters by any cache. Portal pages MUST stay under 300 ms at the 95th percentile during a solved-wave of 1,400 solved emails and about 5,200 views in 20 minutes.

**Solve, transcript, CSAT**

- **FR-035**: On Solved (by agent, `#status solved`, macro, or the requester) the requester and participants MUST receive a solved email with `PREFIX-n-transcript.pdf` attached.
- **FR-036**: The customer transcript MUST contain public replies only, each with author, timestamp and attachments. The agent "Export transcript" MUST contain public replies and internal notes, labelled, with authors and timestamps.
- **FR-037**: The solved email MUST contain a one-click Good/Bad rating with optional comment, specific to the recipient and ticket, recorded on the ticket, and not consumable by automated scanners.
- **FR-038**: A requester reply within 14 days of Solved MUST reopen the ticket; afterwards it MUST open a new ticket linked to the old one. Auto-close after N days solved (default 14) MUST be a desk setting.

**Access, API, audit**

- **FR-039**: Permissions MUST follow this table:

| Action | Requester | Participant | Agent | Lead | Admin |
|---|---|---|---|---|---|
| View ticket in portal | own | tickets they are on | — | — | — |
| View ticket in Discourse | — | — | desk tickets | desk tickets | all |
| Reply | yes | yes | yes | yes | yes |
| Internal notes | — | — | yes | yes | yes |
| Status / priority / assign | mark solved | mark solved | yes | yes | yes |
| Add / remove participants | add (CC), remove | add (CC) | yes | yes | yes |
| Create / edit macros (no group action) | — | — | yes | yes | yes |
| Create / edit macros with group action | — | — | — | yes | yes |
| Apply macros, export transcript | — | — | yes | yes | yes |
| Desk settings | — | — | — | yes | yes |
| Trusted internal host approval, macro group allowlist, create desk | — | — | — | — | yes |

- **FR-040**: Agents and leads MUST be able to list a desk's tickets, read and update a ticket, apply a macro and add an internal note through an API restricted to agents and leads, with read and write permission scopes for API keys. Results for a ticket MUST match the in-app behaviour.
- **FR-041**: Every status, assignment, macro application (with each action's result), participant and desk setting change MUST be recorded on the ticket timeline with its actor. Desk creation and agent/lead group changes MUST be written to the staff action log. Trusted-host and allowlist changes MUST be recorded.
- **FR-042**: A ticket's status changes and creation MUST be announced as events that site automation can use.
- **FR-043**: Dashboards MUST show tickets per status, SLA breaches, first-response time and CSAT (individual for leads/admins, aggregate for agents).
- **FR-044**: SLA rules MUST be configurable per desk by leads, evaluated at least every 10 minutes, and each can apply one macro on a condition such as time spent in a status. SLA clocks run 24/7.
- **FR-045**: Every user-visible string MUST be translatable.

### Key Entities

- **Desk**: One per group. Agent group, lead group, prefix, next number, trusted hosts (and which are admin-approved internal), macro group allowlist, SLA policy, portal title and logo, auto-close days.
- **Ticket**: One per conversation, tied to its private conversation. Reference, status, priority, assignee, requester, SLA due time, solved time, CSAT rating and comment, link to a previous ticket.
- **Participant**: A person on a ticket other than the requester and agents, with how and when they were added.
- **Macro**: Shared desk-level reply text plus ordered actions, with last editor.
- **SLA rule**: A condition and the macro it applies.
- **Portal sign-in link**: Single-use, short-lived, tied to one person.
- **Ticket event**: Timeline entry with kind, actor and details.
- **Internal note**: A post on the ticket visible only to agents and leads.
- **Linked file**: A downloaded file attached to a reply with its source link and status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the largest design partner, replies that open a duplicate ticket fall from 23% to under 3%.
- **SC-002**: The median clicks to solve a ticket fall from 9 to 4 for desks using macros.
- **SC-003**: Portal pages respond in under 300 ms at the 95th percentile when 1,400 solved emails produce about 5,200 views in 20 minutes.
- **SC-004**: More than 15% of solved emails receive a satisfaction rating.
- **SC-005**: In testing, zero internal notes appear in any customer-visible email, transcript, portal page or its data, across all routes that create notes.
- **SC-006**: In testing, zero requesters can see another requester's tickets, by guessing references, replaying links, or under load.
- **SC-007**: 100% of forged-sender emails (agent address, failed authentication) result in no status change, note, macro or group change.
- **SC-008**: No macro can add anyone to a group outside the admin-approved allowlist, by any of the four routes.
- **SC-009**: Agents can handle a ticket end to end (reply, note, status, priority, assign, macro) from email alone, with 100% of those actions attributed to the agent in the timeline.
- **SC-010**: Files up to 250 MB linked on trusted hosts are attached on the first attempt or after retries for at least 95% of working links, and no request ever reaches an unapproved internal address.
- **SC-011**: Requesters can go from the solved email to seeing their ticket in the portal in under 1 minute without creating an account.

## Assumptions

- The feature is built as an optional, off-by-default bundled plugin using the existing group inbox, staged users, whispers, assign and email pipelines; existing behaviour for non-desk groups is unchanged.
- Sender authentication relies on the checks the email pipeline already provides (such as authentication results from the receiving mail system). Where a site has none, agent-by-email is unavailable rather than insecure.
- "Admin-level" groups means automatic groups, staff groups and any group granting admin or moderator privileges.
- A group may belong to at most one desk. Multiple desks may exist on a site.
- SLA conditions in v1 are time-in-status and time-to-first-response against targets set by the lead; no business hours.
- The desk's system post author for rule-triggered replies is a designated account chosen by the lead from agents, falling back to a dedicated desk identity.
- Beta partners are Northwind, Kestrel, Tallis and Fernhill from 1 Feb 2027; GA 16 Mar 2027.
- Out of scope in v1: live chat, phone and social channels, AI drafting or triage, a customer knowledge base, multi-brand desks, billing or seat licensing, outbound webhooks (site automation can use ticket events), HTML transcripts, and automatic migration of existing group inboxes.
- Hosted plan gating (Business and Enterprise) is handled outside this feature.
- The PRD's API paths, plugin layout and data tables are design inputs for planning, not requirements of this specification. Any API built on the framework's JSON:API Kit must use the Kit as it exists; Kit changes need approval from its code owner, per the repository rules.
