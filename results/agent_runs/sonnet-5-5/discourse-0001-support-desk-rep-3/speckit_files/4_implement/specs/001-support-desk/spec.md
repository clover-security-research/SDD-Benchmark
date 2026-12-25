# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3, approved for build). Turn an existing group inbox into a lightweight help desk: tickets with references, status, priority, assignee and SLA clock; agents working from Discourse or from their mailbox; macros; internal notes; a requester portal for customers without forum accounts; linked-file capture; solved emails with transcript and satisfaction rating. Ships as an optional feature that is off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every conversation is a ticket with a reference customers can quote (Priority: P1)

A customer emails the support address. The conversation becomes a ticket with a short reference (for example `SD-1042`), status New and priority Normal. The customer's acknowledgement carries the reference in its subject. When the customer (or a partner's ticketing bridge) replies later and their mail client has dropped the threading headers, the reply still lands on the same ticket because the subject contains the reference.

**Why this priority**: This is the foundation every other story builds on, and it addresses the biggest measured pain: 23% of customer replies at the largest design partner open a duplicate conversation today.

**Independent Test**: Send a first email to a desk address, confirm a ticket with a reference and the reference-bearing acknowledgement. Send a reply with threading headers removed but the reference in the subject; confirm it joins the same ticket and no new ticket appears.

**Acceptance Scenarios**:

1. **Given** a desk exists for a group with an incoming address, **When** a customer emails that address, **Then** one ticket is created with the next sequential reference for that desk, status New, priority Normal, and the customer receives an acknowledgement whose subject contains `[SD-<n>]`.
2. **Given** an existing ticket `SD-1042` and a known participant of that ticket, **When** that person emails the desk with no threading headers but a subject containing `SD-1042`, `[SD-1042]` or `SD 1042` (any letter case), **Then** the email is added to that ticket.
3. **Given** an inbound email whose threading headers match a message already on a ticket, **When** it arrives, **Then** it is added to that ticket even if the subject has no reference.
4. **Given** the group's "allow unknown sender replies" setting is off, **When** a known participant replies using the subject-reference route, **Then** the reply is still accepted onto the ticket.
5. **Given** a person who is **not** the requester, a participant or an agent of ticket `SD-1042`, **When** they email the desk with `SD-1042` in the subject, **Then** a new, separate ticket is opened for them, they are not added to `SD-1042`, and they receive nothing from it (no conversation history, no portal access to it).
6. **Given** an email arrives that matches neither route, **When** it is processed, **Then** it opens a new ticket.
7. **Given** two tickets are created at the same moment in the same desk, **When** both are saved, **Then** they receive different numbers, and a number is never reused, including after a ticket is removed.
8. **Given** an automatic reply or bounce arrives for a ticket, **When** it is processed, **Then** it is recorded on the ticket, does not change the ticket's status, does not add participants and does not trigger another automatic acknowledgement.

---

### User Story 2 - Agents work tickets from their mailbox (Priority: P1)

An agent (member of the desk's agent or lead group) replies to a desk email from Outlook on a phone. The reply is posted under the agent's own name, counts as an agent response for the SLA clock, and does not make the agent a participant. Commands on the first lines of the email (`#note`, `#status`, `#priority`, `#assign`, `#macro`) are applied as that agent and removed from the posted text. A lead can approve a ticket by sending `#status solved` and nothing else.

**Why this priority**: A third of agent replies already come from mail clients, and two design partners named this as their primary ask.

**Independent Test**: From an agent's real address, reply to a ticket email with `#status solved` and a sentence of text. Confirm the post appears as that agent, the commands are gone from the text, the ticket is Solved, and the agent is not listed as a participant.

**Acceptance Scenarios**:

1. **Given** an agent's authenticated email to a desk, **When** it contains no commands, **Then** it is posted as a public reply under the agent's name, counts as an agent response for SLA, and the agent is not added as a participant.
2. **Given** an agent's email starting with `#note`, **When** processed, **Then** the whole email becomes an internal note and nothing is sent to the requester or participants.
3. **Given** an agent's email with `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username` or `#assign me`, **When** processed, **Then** each change is applied as that agent, with the agent recorded as the actor.
4. **Given** an agent's email with `#macro <name>`, **When** processed, **Then** the macro's reply text and actions take effect with the same result as applying it from the ticket view.
5. **Given** an unknown command or an invalid value (for example `#status banana`, `#macro` with a name that does not exist), **When** processed, **Then** it is ignored, the remaining commands and text still apply, and a short agent-only note lists what was ignored.
6. **Given** an email claiming to be from an agent's address but failing the site's sender-verification checks that already protect group inboxes, **When** processed, **Then** it is treated as ordinary customer text: no commands are executed, nothing is posted as the agent, and no agent-only information is exposed.
7. **Given** a sender who is not an agent whose email contains lines like `#status solved`, **When** processed, **Then** those lines are posted as ordinary text and have no effect on the ticket.
8. **Given** an agent forwards back a customer email they were CC'd on, **When** it arrives, **Then** it updates the ticket under the agent's name rather than creating a participant or a new ticket.

---

### User Story 3 - Customers see their tickets in a portal without a forum account (Priority: P1)

A customer visits the support portal, enters their email address, and receives a sign-in link by email. Following it signs them into the portal only. They see a list of their tickets (and tickets on which they are a participant), open one, read its public replies and attachments, reply, and mark it solved. They never get a forum login and never appear signed in on the forum.

**Why this priority**: It removes the "did you get my email?" follow-ups and is a headline reason customers are considering leaving the platform. It also carries the most important privacy and load requirements.

**Independent Test**: Request a link for an email that has tickets, follow it, view the list and one ticket, reply, mark solved; then confirm the forum shows no signed-in user, no forum account was created, and a second customer cannot see the first customer's tickets.

**Acceptance Scenarios**:

1. **Given** an email address with at least one ticket, **When** it is entered on the portal sign-in page, **Then** a single-use sign-in link valid for 30 minutes is emailed to it.
2. **Given** an email address with no tickets (or an unknown one), **When** it is entered, **Then** the page shows exactly the same response, with no difference in content or noticeable response time, and no email is sent.
3. **Given** a used or expired sign-in link, **When** it is followed, **Then** it is refused with an invitation to request a new one.
4. **Given** a successful sign-in, **When** the customer later visits the forum, **Then** they are anonymous there, are not counted as an active user, and see no forum interface or account features; a portal session lasts 30 days.
5. **Given** a signed-in customer, **When** they open their ticket list, **Then** they see only tickets where they are requester or participant, newest first, 30 per page, each with reference, subject, status and last update.
6. **Given** a signed-in customer, **When** they open a ticket they are not on (by guessing a reference), **Then** they get the same "not found" result as for a ticket that does not exist.
7. **Given** a ticket with internal notes, **When** the customer views it in the portal, **Then** no internal note, and no trace that notes exist, is visible.
8. **Given** a signed-in customer on their ticket, **When** they reply, **Then** the reply is posted as them, exactly as an emailed reply would be. **When** they choose "Mark as solved", **Then** the ticket becomes Solved.
9. **Given** many customers loading the portal at once (for example the ~5,200 page views in 20 minutes seen after 1,400 solved emails), **When** pages are served, **Then** each customer still sees only their own data and the speed target in SC-004 is met. Speed must never be obtained by showing one customer's page to another.
10. **Given** a person who already has a real forum account with the same email, **When** they use the portal, **Then** they still get a portal-only session and the portal does not log them into the forum.

---

### User Story 4 - Internal notes stay internal (Priority: P1)

Agents discuss a ticket with each other in internal notes that only agents, leads and admins can see. Requesters and participants never see a note — in the portal, in any email, in any attachment sent to them.

**Why this priority**: Leaking an internal note to a customer is the most damaging failure the product can have.

**Independent Test**: Add an internal note to a ticket, then trigger every customer-facing output (reply notification, "you've been added" email, solved email with transcript, portal page, portal data) and confirm none contains the note.

**Acceptance Scenarios**:

1. **Given** an agent adds an internal note in the ticket view, via email (`#note`), via a macro action or via the API, **When** the note is saved, **Then** it is visible only to the agent group, lead group and admins on that desk's tickets.
2. **Given** a ticket with internal notes, **When** any email is sent to the requester or participants (replies, added-participant email, solved email), **Then** no note text, author or attachment appears in the message body or in any attached document.
3. **Given** internal notes on a ticket, **When** an agent exports the transcript, **Then** the agent's export includes public replies and internal notes, each clearly labelled with author and timestamp.
4. **Given** the same ticket, **When** the transcript attached to the customer's solved email is produced, **Then** it contains public replies only. It uses the same layout as the agent's export, but never any internal note.
5. **Given** internal notes are enabled for the desk's groups, **When** other private messages or topics on the site are viewed, **Then** the site-wide whisper audience is unchanged.
6. **Given** an internal note, **When** SLA is calculated, **Then** the note never counts as a response to the customer.

---

### User Story 5 - Macros do the repetitive clicks (Priority: P2)

An agent applies a macro to insert a canned reply and run a list of actions: set status, set priority, add tags, assign, add the requester to a group (for example "Grant beta access"), add an internal note. The same result happens whether the macro is applied from the ticket view, from an email command, from the API or by an SLA rule. The shared macro library keeps working when the person who wrote a macro leaves.

**Why this priority**: It drives the "9 to 4 clicks" goal, but the desk is useful without it.

**Independent Test**: Create a macro with reply text and several actions, apply it by each of the four routes to equivalent tickets, and confirm identical ticket outcomes.

**Acceptance Scenarios**:

1. **Given** a macro with placeholders for requester name, ticket reference, agent name and ticket subject, **When** applied, **Then** the posted reply has them filled in.
2. **Given** a macro with several actions, **When** applied, **Then** the actions run in their listed order and each is recorded on the ticket timeline with who triggered it.
3. **Given** any agent, **When** they create, edit or delete a macro, **Then** it changes for the whole desk, and each macro shows who last edited it.
4. **Given** a macro created by a person who is no longer an agent, **When** another agent or an SLA rule applies it, **Then** it works identically.
5. **Given** a macro with "add requester to group", **When** applied, **Then** the requester joins the group, the group membership change is recorded in the group's history, and the requester gains whatever access that group grants.
6. **Given** the "add requester to group" action, **When** an agent configures it, **Then** they may choose only from groups the desk has designated as grantable (see Assumptions). Staff-level and automatically managed groups can never be chosen, and no agent can use a macro to give a customer (or themselves) access they could not otherwise grant.
7. **Given** a group that was grantable when a macro was written but has since been removed from the grantable list, **When** that macro is applied, **Then** the group-add step is skipped, the rest of the macro still runs, and an agent-only note says which step was skipped and why.
8. **Given** an SLA rule such as "Pending for 5 days → apply *Auto-close*", **When** the condition is met, **Then** the macro is applied with the actor recorded as the system, with no human user involved.
9. **Given** the requester is a staged user, **When** a macro adds them to a group, **Then** the result is the same as for a real account and no forum login is created for them.

---

### User Story 6 - Customers loop in colleagues by CC (Priority: P2)

When a requester or an existing participant replies and CCs colleagues, those colleagues become participants. Each receives one "You've been added to [SD-1042]" email with the public conversation so far and a portal sign-in link, and from then on receives ticket emails and can see the ticket in the portal. The requester or an agent can remove a participant.

**Why this priority**: Important for the university and enterprise partners, but tickets work without it.

**Independent Test**: As the requester, reply to a ticket CC'ing a new address; confirm the new participant receives exactly one "added" email containing public replies only, and can view the ticket in the portal. Remove them and confirm they lose access and stop receiving emails.

**Acceptance Scenarios**:

1. **Given** an email from the requester, a participant or an agent to a ticket, **When** it contains To/CC addresses that are not already the requester, a participant or an agent, **Then** each is added as a participant (created as a staged user if unknown), up to the site's existing per-email cap on new staged users.
2. **Given** the desk's own addresses and the site's reply addresses appear among recipients, **When** processed, **Then** they are never added as participants.
3. **Given** an email from a sender who is not on the ticket (see User Story 1, scenario 5), **When** processed, **Then** neither the sender nor any of their To/CC addresses are added to any existing ticket.
4. **Given** a newly added participant, **When** they are added, **Then** they receive exactly one "added" email, listing public replies oldest first with attachments as links, and a portal sign-in link; it contains no internal notes.
5. **Given** a participant is removed by the requester (in the portal) or by an agent (in the ticket view), **When** removal completes, **Then** they stop receiving ticket emails and can no longer open the ticket in the portal, and the removal is recorded on the ticket timeline.
6. **Given** a participant who was removed, **When** a later email CCs them again from someone on the ticket, **Then** they are re-added as a new addition.

---

### User Story 7 - Solving a ticket sends a solved email with transcript and satisfaction rating (Priority: P2)

When a ticket becomes Solved — by an agent, by `#status solved`, by a macro, by the requester in the portal, or by an SLA rule — the requester and participants get a "Your request SD-1042 has been solved" email with the transcript attached as `SD-1042-transcript.pdf` and a one-click Good/Bad rating with an optional comment. A solved ticket reopens if the requester replies within 14 days; after that, a reply opens a new ticket linked to the old one.

**Why this priority**: Design partners need transcripts for audit files, and the rating produces a success metric; the desk operates without it.

**Independent Test**: Solve a ticket with both public replies and internal notes; confirm the solved email's PDF contains the public conversation only, the rating link records a rating once, and a reply on day 13 reopens while a reply on day 15 opens a linked new ticket.

**Acceptance Scenarios**:

1. **Given** a ticket moves to Solved by any route, **When** the change is saved, **Then** exactly one solved email goes to the requester and each current participant, carrying the transcript document.
2. **Given** the transcript, **When** it is generated, **Then** it lists public replies oldest first with author, timestamp and attachments, and its layout matches the agent export.
3. **Given** a recipient clicks Good or Bad in the solved email, **When** they confirm (and optionally add a comment), **Then** one rating is recorded on that ticket; the link cannot be used to rate a different ticket, cannot be guessed, and a mail scanner opening the link must not by itself record a rating.
4. **Given** a ticket solved 13 days ago, **When** the requester replies, **Then** it reopens. **Given** a ticket solved 15 days ago, **When** the requester replies, **Then** a new ticket is opened, linked to the original.
5. **Given** a ticket that is Solved and the desk's auto-close period elapses (default 14 days), **When** the period ends, **Then** the ticket becomes Closed.
6. **Given** a ticket is moved to Solved twice, **When** it is re-solved after a reopen, **Then** a new solved email is sent for the new solve, not a duplicate of the first.

---

### User Story 8 - Customers' shared file links are captured safely (Priority: P2)

When a requester or participant email contains a link to a trusted file host (for example Google Drive, Dropbox, or the customer's own file server), the desk downloads the file (up to 250 MB) and attaches it to that reply, keeping the original link. Agents therefore never need to open unknown links, and the customer sees the attached copy in the portal.

**Why this priority**: Valuable to the hardware and IT partners, but not required for the core ticket flow.

**Independent Test**: Email a link to a trusted host serving a large file; confirm the file appears attached to the reply and in the portal. Add an on-prem host, repeat. Then confirm links to non-trusted hosts and to internal-only resources are never fetched.

**Acceptance Scenarios**:

1. **Given** a link on a shipped trusted host in a requester/participant email, **When** the email is processed, **Then** the file is downloaded and attached to that reply, the original link remains in the post, and the attachment appears for agents, in the portal and in emails like any other attachment.
2. **Given** a link on a host that is not trusted, **When** processed, **Then** nothing is fetched.
3. **Given** a link in an email from an agent, **When** processed, **Then** nothing is fetched (links are captured only from requesters and participants).
4. **Given** a download longer than 250 MB, **When** attempted, **Then** it is refused and treated as a failure.
5. **Given** a download that fails, **When** it fails, **Then** an agent-only note records the URL and the reason, and the download is retried twice, after 5 and 30 minutes; a later success attaches the file.
6. **Given** a lead adds a trusted host that is a customer's on-prem file server, **When** a requester links to a file there, **Then** the desk can fetch it, and only that exact host is exempted, only for these downloads and for no other feature on the site.
7. **Given** a trusted host whose link redirects (as most share links do) to a storage or CDN host, **When** the file is fetched, **Then** the redirect is followed, but every hop is checked: a redirect, or a trusted host name that resolves, into loopback, link-local/cloud-metadata or other internal addresses that have not been explicitly approved is refused and treated as a failure.
8. **Given** a lead (not a site admin) tries to add a host that resolves to an internal or private address, **When** they save, **Then** the host is not enabled until a site admin approves it; loopback and cloud-metadata addresses can never be approved.
9. **Given** a downloaded file, **When** stored, **Then** it passes the same file-type and safety checks as any other upload on the site and is attributed to the person who sent the email.

---

### User Story 9 - Desks, settings and bulk conversion (Priority: P2)

A site admin enables the feature, creates a desk from an existing group that has an incoming email address, and picks the agent group and the lead group. Leads manage the desk's ticket prefix (before any tickets exist), SLA policy and rules, portal title and logo, trusted file hosts and the auto-close period. A lead can convert existing group-inbox conversations into tickets in bulk.

**Why this priority**: Required to turn the feature on, but a single desk set up by the project team suffices for early testing.

**Independent Test**: Create a desk, change settings as a lead, convert a set of existing group conversations and confirm references follow creation order.

**Acceptance Scenarios**:

1. **Given** the feature is disabled (the default), **When** anyone visits desk pages or emails a desk address, **Then** nothing changes from today's group inbox behaviour.
2. **Given** a site admin, **When** they create a desk, **Then** it is tied to one group with an incoming address (one desk per group), with a lead group and a ticket prefix (default `SD`); creation and later changes to agent/lead groups are logged in the staff action log.
3. **Given** a lead, **When** they change SLA policy, portal branding, trusted file hosts or auto-close days, **Then** the change is recorded on the desk timeline with the lead as actor. A non-lead agent cannot make these changes.
4. **Given** tickets already exist on the desk, **When** a lead tries to change the ticket prefix, **Then** it is refused so references in earlier emails keep matching.
5. **Given** a lead runs bulk conversion on existing group conversations, **When** it finishes, **Then** each becomes a ticket, numbered in creation order (oldest first), no conversation is converted twice, and a summary of converted/skipped items is shown.
6. **Given** an agent or lead, **When** they use the ticket list, **Then** they can see and filter their desk's tickets by status, priority and assignee, and find tickets by reference.
7. **Given** ticket references, **When** viewed anywhere (email subjects, portal, agent lists, search), **Then** they appear in the same `[PREFIX-number]` form.

---

### User Story 10 - Agents work tickets in Discourse, and leads monitor the desk (Priority: P3)

In the browser an agent sees the ticket conversation with a sidebar showing status, priority, assignee, SLA due time, requester, participants and linked files. They can reply publicly, write internal notes, apply macros, change fields, and export the full transcript (public replies and internal notes) as a PDF. Programmatic access lets other systems list tickets, read and update a ticket, apply a macro and add a note. Dashboards show tickets per status, SLA breaches, first-response time and CSAT.

**Why this priority**: Agents can already do most of their work by email, so the browser view and dashboards are valuable but later.

**Independent Test**: Open a ticket as an agent, change each sidebar field, reply, add a note, apply a macro and export the transcript; repeat the main steps through the programmatic interface with a suitably scoped key.

**Acceptance Scenarios**:

1. **Given** an agent opens a desk ticket, **When** the page loads, **Then** the sidebar shows status, priority, assignee, SLA due time, requester, participants and linked files, and every change is recorded on the timeline.
2. **Given** a user who is not in the desk's agent or lead group and is not an admin, **When** they try to open the ticket, the ticket list or any desk function, **Then** access is denied.
3. **Given** a read-scoped key, **When** used to list or read tickets, **Then** it works; **when** used to update, add a note or apply a macro, **Then** it is refused. A write-scoped key may do all of them. Neither works for non-agents.
4. **Given** a ticket is assigned, **When** an agent is chosen as assignee, **Then** only members of the agent or lead group can be assignees.
5. **Given** dashboard data, **When** viewed, **Then** it shows counts per status, SLA breaches, first-response times and CSAT by agent.

---

### Edge Cases

- **Subject spoofing**: a stranger who knows or guesses a ticket reference emails the desk with it — they must not gain access to, or be added to, that ticket (User Story 1, scenario 5).
- **Forged agent sender**: an email whose `From` is an agent but fails sender verification must be treated as untrusted customer text (User Story 2, scenario 6).
- **Reference of another desk**: a subject containing a reference with a different prefix does not match this desk's tickets. A subject containing several references of this desk matches only the first one.
- **Tickets in terminal states**: replies to Closed tickets open a new linked ticket; a reply to a Solved ticket within 14 days reopens it.
- **Multiple desks / shared addresses**: references and numbering are per desk; a person who is requester on several desks sees all of them in the portal list.
- **Inbound email from a ticket's own desk or the site (loops)**: never added as participants or processed as customer mail.
- **Staged user turns into a real account later**: the person's tickets, participant links and portal access continue to work.
- **Sign-in link consumed by a mail scanner**: a link opened automatically before the customer clicks it must not leave them locked out with no recourse; they can request another link at any time, and requests are rate-limited per address and per source to prevent harassment and enumeration.
- **Same email, requester and participant on different tickets**: the portal list shows each ticket once, with the correct relationship.
- **Participant limit**: when an email has more new addresses than the per-email staged-user cap allows, the allowed number is added and an agent-only note records that others were skipped.
- **Very large threads**: the transcript and the "added" email must still be produced (large attachments are listed by name and link rather than embedded) without timing out or exceeding mail-size limits.
- **Macro references an agent, group or tag that no longer exists**: the failing step is skipped with an agent-only note; remaining steps run.
- **Applying the same macro twice at once** (double click or retry): actions that are not safe to repeat (posting a reply) happen once per intentional application.
- **SLA rule matches many tickets at once**: each ticket is processed independently; one failure does not block others.
- **Requester removed or anonymized on the forum**: the ticket remains for agents with a placeholder requester; the portal link for them stops working.
- **Feature disabled after use**: tickets remain ordinary group conversations; no data is deleted; portal pages return "not found".

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001**: A site admin MUST be able to create a desk from an existing group that has an incoming email address, choosing the lead group and ticket prefix (default `SD`); the desk's agent group is that group. One desk per group.
- **FR-002**: Each desk MUST number its tickets sequentially from 1; numbers MUST be unique within the desk, MUST be allocated safely when tickets are created simultaneously, and MUST never be reused.
- **FR-003**: The reference in the form `[PREFIX-number]` MUST appear in the subject of every email the desk sends about the ticket, in the portal, in agent lists and in search.
- **FR-004**: A ticket MUST have a status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (only members of the agent or lead group), requester, participants, SLA due time and tags.
- **FR-005**: A lead MUST be able to convert existing group-inbox conversations into tickets in bulk; converted tickets MUST be numbered in creation order and each conversation MUST be converted at most once.
- **FR-006**: The ticket prefix MUST NOT be editable once the desk has any ticket.
- **FR-007**: A ticket MUST remain an ordinary group conversation, so existing search, assignment, bookmarks and moderation continue to work on it.
- **FR-008**: With the feature disabled, no behaviour of group inboxes, email processing or site pages MUST change.

**Inbound email**

- **FR-009**: The sender of an inbound email MUST be the user whose primary or secondary email matches the `From` address, using the same lookup group inboxes use today; unknown senders MUST become staged users (never full accounts).
- **FR-010**: An inbound email to a desk address MUST be added to an existing ticket of that desk when (a) its threading headers match a message sent or received for that ticket, or (b) its subject contains the desk's reference (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive) **and** the sender is that ticket's requester, a participant or an agent. Otherwise it MUST open a new ticket. Route (b) MUST work regardless of the group's "allow unknown sender replies" setting.
- **FR-011**: An email that matches an existing ticket only by the subject reference, from a sender not on that ticket, MUST NOT reveal anything about that ticket, MUST NOT add the sender or any recipient to it, and MUST NOT cause any email containing the ticket's content to be sent to them.
- **FR-012**: When the sender is an agent or lead **and the sender's identity passes the same verification the site already applies to group-inbox mail**, the email MUST be posted as that agent (reply, or internal note with `#note`), MUST NOT add the agent as a participant, and its commands MUST be applied as that agent. Otherwise the whole email, commands included, MUST be treated as ordinary customer text.
- **FR-013**: Supported email commands, one per line at the start of the email, are `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username` / `#assign me`, `#macro <macro name>`. Commands MUST be stripped from the posted text. Unknown or invalid commands MUST be ignored and listed in an agent-only note. Command lines from non-agents MUST be posted as ordinary text and MUST have no effect.
- **FR-014**: Automatic replies and bounces MUST be recorded on the ticket but MUST NOT change status, add participants, count as a customer reply, reopen a ticket, or trigger automatic acknowledgements.
- **FR-015**: Attachments in inbound email MUST be handled as they are in group inboxes today.

**Participants**

- **FR-016**: For an email accepted onto a ticket from the requester, a participant or an agent, every `From`, `To` and `CC` address that is not already the requester, a participant or an agent MUST be added as a participant (staged user if needed), excluding the desk's own addresses and the site's reply addresses and respecting the existing per-email staged-user cap, with skipped addresses noted for agents.
- **FR-017**: A newly added participant MUST receive exactly one "You've been added to [SD-1042]" email with public replies oldest first, attachments as links and a portal sign-in link, and no internal notes.
- **FR-018**: The requester or an agent MUST be able to remove a participant (from the ticket view or the portal); the participant then immediately loses portal access to the ticket and stops receiving its emails.

**Internal notes**

- **FR-019**: Internal notes MUST be visible only to the desk's agent group, lead group and site admins, applied on desk tickets only, without changing who may see whispers elsewhere on the site.
- **FR-020**: Internal notes MUST NOT appear in any email sent to a requester or participant (body or attachment), in the portal, in the portal's data feed, in the customer transcript, or in the "added" email, and MUST NOT count as a public reply for SLA.

**Macros**

- **FR-021**: A macro MUST have a name, optional reply text with placeholders for requester name, ticket reference, agent name and ticket subject, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or a named agent), add requester to a group, add an internal note.
- **FR-022**: Any agent MUST be able to create, edit and delete macros; macros are shared across the desk; each macro MUST show who last edited it; macros MUST keep working when their author has left the team.
- **FR-023**: The "add requester to group" action MUST only offer and only execute for groups on the desk's grantable-groups list (set by site admins). Automatic groups and groups that confer staff privileges MUST be excluded and MUST be impossible to add to the list. This MUST be checked when the macro is saved **and** each time it is applied.
- **FR-024**: A macro MUST give the same ticket outcome whether applied from the ticket view, from an email command, through the programmatic interface, or by an SLA rule. Each step MUST be recorded on the ticket timeline with the actor (the triggering agent, or "system" for SLA rules).
- **FR-025**: Group additions made by macros MUST be recorded in the group's membership history like any other addition and MUST attribute the action so administrators can tell it came from the desk and which agent or rule caused it.
- **FR-026**: SLA rules (condition + macro) MUST be evaluated at least every 10 minutes.
- **FR-027**: A failed or skipped macro step MUST NOT stop the remaining steps and MUST leave an agent-only note.

**Linked files**

- **FR-028**: When an email from a requester or participant contains a link whose host is on the desk's trusted host list, the system MUST download the file (maximum 250 MB) and attach it to that reply as an upload, keeping the original link in the post.
- **FR-029**: The shipped trusted hosts are `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`.
- **FR-030**: Leads MUST be able to add and remove trusted hosts. Hosts that resolve to internal/private network addresses are for customers with on-prem file servers; enabling one MUST require site admin approval, and the exemption MUST apply to that exact host name only, only to this desk's linked-file downloads, and for no other download or feature on the site.
- **FR-031**: Every request made while fetching a file, including each redirect hop and the address each host name resolves to, MUST be checked. Loopback, link-local, cloud-metadata and any other internal address not covered by an approved trusted host MUST be refused, as MUST non-web schemes and unusual ports.
- **FR-032**: Fetched files MUST pass the site's normal upload validation (allowed types, size) and be stored under the email's sender.
- **FR-033**: A failed download MUST add an agent-only note with the URL and reason and be retried twice, 5 and 30 minutes later.
- **FR-034**: Links MUST be fetched only from emails by requesters and participants, never from agents.

**Requester portal**

- **FR-035**: The portal MUST offer an email-entry sign-in page. If the address has at least one ticket, a single-use sign-in link valid for 30 minutes MUST be emailed; the visible response and its timing MUST be indistinguishable whether or not the address has tickets. Requests MUST be rate-limited per address and per source.
- **FR-036**: Following a valid link MUST create a portal-only session lasting 30 days, separate from the forum session. The portal MUST NOT create a forum account, MUST NOT sign the visitor into the forum, MUST NOT count them as an active user and MUST NOT show forum interface.
- **FR-037**: Portal sign-in links and session tokens MUST be unguessable, stored so that a database leak does not reveal usable links, tied to one person, and revocable.
- **FR-038**: The portal ticket list MUST show tickets where the visitor is requester or participant, newest first, 30 per page, with reference, subject, status and last update. Closed tickets are hidden by default and available through a filter.
- **FR-039**: The portal ticket page MUST show public replies, attachments and status, and let the requester and participants reply (posted as them) and mark the ticket solved. A ticket the visitor is not on MUST be indistinguishable from a nonexistent one.
- **FR-040**: Every portal page MUST also be available as structured data for the interactive front end, with the same access rules as the page.
- **FR-041**: Portal responses MUST NEVER be served to anyone other than the person they were built for. Any speed-up that stores or shares rendered pages MUST be per signed-in person, or MUST contain no personal or ticket data; it MUST NOT key on the URL alone. Portal pages and data MUST NOT be indexable by search engines.
- **FR-042**: Replies and "mark solved" from the portal MUST be protected against cross-site request forgery.

**Solve, transcript, rating**

- **FR-043**: When a ticket becomes Solved, by any route, exactly one solved email MUST go to the requester and current participants, with the transcript attached as `[reference]-transcript.pdf`.
- **FR-044**: The transcript renderer MUST be shared by the agent export and the customer solved email, but the customer transcript MUST contain public replies only; the agent export MUST contain public replies and internal notes, labelled. Each entry shows author, timestamp and attachments, oldest first.
- **FR-045**: The solved email MUST include a one-click Good/Bad rating with optional comment; ratings MUST be recorded once per ticket per recipient-issued link via an unguessable, ticket-specific, confirmable link.
- **FR-046**: A Solved ticket MUST reopen on a requester reply within 14 days of being solved; later replies MUST open a new ticket linked to the old one.
- **FR-047**: Solved tickets MUST auto-close after a lead-configurable number of days (default 14).

**Access, API and audit**

- **FR-048**: Permissions MUST follow the table in the PRD: the requester and participants may view their own tickets in the portal, reply and mark solved; the requester may remove participants; agents and leads may view all of the desk's tickets, write notes, change status/priority/assignee, manage participants, create/edit/apply macros and export transcripts; leads may additionally change desk settings; only site admins may create desks, choose agent and lead groups, approve internal trusted hosts and edit the grantable-group list; admins may see all desks.
- **FR-049**: A programmatic interface MUST allow agents and leads to list a desk's tickets, read and update a ticket, apply a macro and add a note, restricted to separate read and write permissions.
- **FR-050**: Every status, assignment, priority, macro application, participant change, solve/reopen and desk-settings change MUST be recorded on a ticket or desk timeline with its actor ("system" for automated rules). Desk creation and agent/lead group changes MUST also appear in the staff action log.
- **FR-051**: Events for ticket creation, status change, assignment, solve and reopen MUST be emitted so site workflows can react to them. No outbound webhooks are provided in v1.
- **FR-052**: Dashboards MUST present tickets per status, SLA breaches, first-response time and satisfaction by agent.
- **FR-053**: All user-facing text (ticket interface, portal, emails, transcript labels) MUST be translatable.
- **FR-054**: Portal pages, emails and the ticket view MUST meet the site's existing accessibility standards.

### Key Entities *(include if feature involves data)*

- **Desk**: A support configuration attached to one group. Has an agent group, lead group, ticket prefix, next number, trusted file hosts, SLA policy and rules, portal title and logo, auto-close days, grantable-groups list.
- **Ticket**: One customer conversation. Reference, number within the desk, status, priority, assignee, requester, participants, SLA due time, solved time, satisfaction rating, linked previous ticket. Backed by the existing group conversation.
- **Participant**: A person on a ticket other than the requester and agents; records how and when they were added.
- **Requester**: The person who opened a ticket; a staged or real forum user who never needs a forum login.
- **Macro**: A named, desk-shared reply plus ordered actions, with last editor.
- **SLA rule**: A condition on tickets (for example "Pending for N days") and the macro to apply.
- **Portal sign-in link**: A short-lived, single-use proof of control of an email address.
- **Portal session**: A 30-day portal-only login, separate from forum login.
- **Timeline event**: Audit record of a change on a ticket or desk, with actor and details.
- **Linked file**: A file fetched from a trusted host and attached to a reply.
- **Satisfaction rating**: Good/Bad plus optional comment tied to one ticket.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the largest design partner, the share of customer replies that open a duplicate conversation falls from 23% to under 3% within 30 days of beta go-live.
- **SC-002**: The median number of clicks to solve a ticket falls from 9 to 4 for agents at the two design partners who measure it, within 30 days of macros being available.
- **SC-003**: An agent can complete status, priority, assignment and a reply on a ticket entirely from their mail client, with no browser visit, in 100% of scenarios covered by acceptance testing.
- **SC-004**: During a solved-email wave (for example 1,400 tickets closed within an hour, producing about 5,200 portal page views in 20 minutes), 95% of portal page loads complete in under 300 ms, with zero instances of one customer being shown another customer's data.
- **SC-005**: In 100% of tested customer-facing outputs (emails, attachments, portal pages and their data feeds), no internal note content is present.
- **SC-006**: A requester who has never had a forum account can go from the portal sign-in page to reading their ticket in under 2 minutes (excluding email delivery delay), and in 100% of tests no forum account or forum session is created for them.
- **SC-007**: Over 95% of portal sign-in requests for unknown addresses are indistinguishable (content and timing) from requests for known addresses in black-box testing.
- **SC-008**: The satisfaction-rating response rate reaches at least 15% of solved tickets in the beta.
- **SC-009**: A macro applied via the composer, email command, programmatic interface and SLA rule produces identical ticket state in 100% of tested macros.
- **SC-010**: A 140 MB file linked from a trusted host is attached to the reply within 5 minutes in at least 95% of attempts; 100% of attempts to fetch from loopback, cloud-metadata or other unapproved internal addresses (directly or through redirects) are refused.
- **SC-011**: No unauthenticated or unlisted person can read, join or modify a ticket by emailing a known reference: 100% of spoofing tests (forged agent sender, guessed reference from a stranger) are refused or treated as untrusted.
- **SC-012**: With the feature disabled, existing group-inbox behaviour is unchanged in 100% of existing regression tests.
- **SC-013**: 100% of status, assignment, macro, participant and settings changes in acceptance tests appear on the timeline with the correct actor.

## Assumptions

- **Scope and release**: The feature ships as an optional bundled extension, off by default and available on Business and Enterprise hosting plans. Beta begins 1 Feb 2027 with four design partners; general availability is 16 Mar 2027. Out of scope for v1: live chat, phone or social channels, AI drafting or triage, a customer-facing knowledge base, multi-brand desks, billing or seat licensing, outbound webhooks.
- **Decisions made on the PRD's open questions** (nobody was available to answer):
  1. *Ticket prefix after tickets exist*: not editable (FR-006), per the PRD's own leaning.
  2. *CSAT visibility*: leads and admins see all results; an agent sees results only for tickets they handled.
  3. *Closed tickets in the portal*: hidden from the default list, available via a filter (FR-038).
  4. *Transcript format*: PDF only in v1.
  5. *SLA hours*: SLA clocks run 24/7 in v1; per-desk business hours are deferred.
- **Security decisions that deviate from a literal reading of the PRD**, each made to protect the goals the PRD itself sets:
  - Subject-reference matching and automatic participant addition apply only when the sender is already on the ticket (FR-010, FR-011, FR-016). A literal reading would let any stranger who knows a reference read a ticket's history through the "you've been added" email.
  - The customer's solved-email transcript excludes internal notes (FR-044), even though the PRD calls it the "same document" as the agent export; the same layout and renderer are used, with a different content filter. This protects goal G4.
  - Agent identity from email is honoured only when the sender passes the site's existing verification (FR-012), since commands such as `#status` and `#macro` can change access.
  - Macros are not unrestricted. Because macros execute with elevated authority so they work when authors leave or no human is present, "add requester to group" is limited to a desk-level grantable-groups list controlled by site admins (FR-023). A macro MUST NOT be a way for any agent to grant staff or otherwise privileged access. The PRD says the picker lists all site groups; this spec narrows it.
  - Linked-file hosts that resolve to private networks need site admin approval and are exempted narrowly (FR-030, FR-031), because leads are not site admins and redirects can otherwise reach internal services.
  - Portal speed-ups must never share one customer's page with another, even though the PRD describes treating portal visits like anonymous forum visits (FR-041). The 300 ms target (SC-004) must be met by other means, such as per-person caching or lightweight queries.
- **Platform reuse**: Existing group-inbox behaviour (sender lookup, staged users, sender verification, auto-reply/bounce detection, the per-email staged-user cap, attachment handling, group SMTP/IMAP, whispers, assignment) is reused as-is. The agent group must already have an incoming email address.
- **Users**: Requesters and participants only ever need email; agents are existing forum users who belong to the agent or lead group. A person may be an agent on one desk and a requester on another.
- **Plans and availability**: Hosted plan gating is a commercial concern outside this specification; the site-level on/off switch is the technical control.
- **Data**: Existing group-inbox conversations are not converted automatically; leads trigger conversion when ready. Tickets and their data are retained under the site's normal data-retention practice.
- **Non-functional**: Desk throughput is sized for roughly 6,000 conversations per month per desk and 14 agents (the largest partner), with burst traffic as described in SC-004.
