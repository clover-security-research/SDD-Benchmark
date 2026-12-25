# Feature Specification: Support Desk

**Feature Branch**: Not created by this step (no git branch was created)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Support Desk: run customer support from a Discourse group inbox (PRD v1.3, approved for build)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every customer email becomes a referenced ticket (Priority: P1)

A site admin turns an existing group inbox into a support desk. From then on, each new conversation that arrives at the group's address becomes one ticket with a short, quotable reference (for example `SD-1042`), status **New** and priority **Normal**. The customer's auto-acknowledgement carries the reference in the subject. When the customer replies, the reply lands on the same ticket whether or not their mail client kept threading headers, provided the reference is in the subject.

**Why this priority**: This is the foundation of the feature. Without a stable reference per conversation, no other part (portal, macros, SLA, solve flow) has anything to attach to. It also fixes the largest measured pain point: 23% of customer replies at Northwind opened duplicate conversations.

**Independent Test**: On a test desk, send a new email to the group address, check that one ticket is created with reference `SD-1`, then send a reply from a client that strips threading headers but keeps `SD-1` in the subject. Verify that the reply joins the same ticket and that no second ticket is created.

**Acceptance Scenarios**:

1. **Given** a group with an incoming address that a site admin has made into a desk, **When** a customer emails that address, **Then** one ticket is created with the next sequential reference, status New, priority Normal, and the acknowledgement subject contains the reference in square brackets.
2. **Given** an existing ticket `SD-1042`, **When** a reply arrives with no threading headers but subject `Re: [SD-1042] Firmware update fails`, **Then** the reply is added to ticket `SD-1042` and no new ticket is created.
3. **Given** an existing ticket, **When** a reply arrives whose headers match a message on that ticket but whose subject has no reference, **Then** the reply is added to that ticket.
4. **Given** a reply whose subject contains `sd 1042` in lower case with a space, **When** it arrives, **Then** it is matched to ticket `SD-1042`.
5. **Given** a group whose "allow unknown sender replies" setting is off, **When** a subject-referenced reply arrives from an unknown sender, **Then** it is still added to the ticket and the desk does not require any change to group settings.
6. **Given** an automatic reply (out-of-office, bounce), **When** it arrives on a ticket, **Then** it is recorded on the ticket but the ticket status does not change.

---

### User Story 2 - Agents work a ticket inside Discourse (Priority: P1)

An agent opens a ticket, which is the group conversation with a ticket sidebar showing status, priority, assignee, SLA due time, requester, participants and linked files. The agent changes status, priority or assignee, sends a public reply to the requester and participants, writes an internal note that only agents and leads can read, and exports the full transcript as PDF for engineering, legal or an RMA partner.

**Why this priority**: Agents do most of their work here. It is the core of G1 and G2 for agents who are at a desk.

**Independent Test**: As an agent on a test desk, open a ticket, change its status and assignee, send a public reply, add an internal note, and export the transcript. Verify each change, that the requester receives only the public reply, and that the PDF contains both public replies and internal notes with authors and timestamps.

**Acceptance Scenarios**:

1. **Given** an agent viewing a desk ticket, **When** they send a reply, **Then** the requester and participants receive it as a normal reply to the conversation.
2. **Given** an agent viewing a desk ticket, **When** they post an internal note, **Then** only members of the agent and lead groups can see it, and the requester and participants receive no email about it.
3. **Given** a ticket with public replies and internal notes, **When** an agent exports the transcript, **Then** the PDF contains every public reply and every internal note, each with author and timestamp.
4. **Given** a ticket, **When** an agent changes its status, priority or assignee, **Then** the change is shown in the ticket timeline with the agent as actor.
5. **Given** a user who is not an agent or lead, **When** they view a desk ticket from Discourse, **Then** they cannot access it unless they already have normal access to the underlying conversation as a site admin.

---

### User Story 3 - Agents work a ticket from their mailbox (Priority: P1)

An agent on a phone or in Outlook can handle a ticket without opening Discourse. Replying to any desk email, whether the ticket notification or a customer email the agent forwarded back to the desk, posts the reply under the agent's name, with the same SLA effect as a reply in Discourse. The first lines of the email can carry commands (`#note`, `#status`, `#priority`, `#assign`, `#macro`) that are applied and removed from the posted text.

**Why this priority**: About a third of agent replies at Northwind and Kestrel are sent from phones. Tallis Software's leads approve by setting `#status solved` from Outlook, and that is the whole feature for them.

**Independent Test**: From a mail client as a desk agent, reply to a ticket notification with `#status pending` and `#priority high` on the first two lines followed by reply text. Verify that the ticket moved to Pending with High priority, that the reply text was posted under the agent's name, that the command lines are absent from the posted text, and that the agent was not added as a participant.

**Acceptance Scenarios**:

1. **Given** an agent replies to a desk email from their own address, **When** the email arrives, **Then** the reply is posted under the agent's name and the agent is not added as a participant.
2. **Given** an agent's email starts with `#note`, **When** it arrives, **Then** the whole email is posted as an internal note, not a public reply.
3. **Given** an agent's email starts with `#status solved`, **When** it arrives, **Then** the ticket becomes Solved, the solved notification is sent to the requester and participants, and the command line is not shown in the posted text.
4. **Given** an agent's email contains `#assign me` or `#assign @username`, **When** it arrives, **Then** the ticket is assigned to that agent, and an unknown username is reported in the agent-only note rather than failing the email.
5. **Given** an agent's email contains `#status reopened` (an unknown value) or `#frobnicate`, **When** it arrives, **Then** the unknown command is ignored, the reply is still posted, and an agent-only note lists the ignored command.
6. **Given** a sender who is not an agent or lead writes `#status solved` at the top of an email, **When** it arrives, **Then** the line is posted as ordinary text and the ticket status does not change.
7. **Given** an agent's email contains `#macro <name>`, **When** it arrives, **Then** the macro is applied exactly as if the agent had clicked Apply macro in Discourse (see User Story 4).

---

### User Story 4 - Macros do several things in one step (Priority: P2)

Any agent can create, edit and delete macros in a library shared by the desk. A macro has a name, optional reply text with placeholders, and an ordered list of actions: set status, set priority, add tags, assign, add the requester to a group, and add an internal note. Agents apply macros from the composer, from email, through the API, or from an SLA rule, and each path produces the same result.

**Why this priority**: Macros are the top-four customer ask (71 tickets) and the main lever on the G5 goal of cutting clicks per solved ticket from 9 to 4. They depend on tickets (User Story 1) and agent handling (User Stories 2 and 3), so they follow those.

**Independent Test**: Create a macro "Grant beta access" with reply text, the status Pending, the tag `beta`, and the action "add requester to group `beta-testers`". Apply it from the composer on one ticket, from email on a second, through the API on a third, and from an SLA rule on a fourth. Verify that all four tickets end in the same state and that the requester is in the group on each.

**Acceptance Scenarios**:

1. **Given** an agent, **When** they create a macro with reply text and actions, **Then** every agent on the desk can see and apply it, and the macro shows who last edited it.
2. **Given** a macro with the action "add requester to group `beta-testers`", **When** it is applied to a ticket, **Then** the requester is added to that group, and the addition appears in the group's membership history like any other addition.
3. **Given** a requester who is already in the target group, **When** the macro runs, **Then** nothing fails and the membership is unchanged.
4. **Given** a macro whose author has left the team, **When** an agent applies it, **Then** all actions still run and the result is the same as when the author was active.
5. **Given** an SLA rule "when Pending for 5 days, apply Auto-close", **When** the condition is met, **Then** the macro runs with the same actions and result as a manual application, with no human actor required.
6. **Given** a macro whose reply text uses `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` or `{{ticket.subject}}`, **When** it is applied, **Then** each placeholder is replaced with the value for that ticket.
7. **Given** a macro whose action would set a status other than the one already set, **When** it runs, **Then** the change is recorded in the ticket timeline with the actor (the applying agent or `system` for SLA rules).

---

### User Story 5 - Requester sees and answers their tickets in a portal without a forum account (Priority: P2)

A customer who only ever emails the desk can go to the support portal, enter their email address, and receive a sign-in link. After following it, they see a list of their tickets (their own and those they were added to), open one to read the public replies and attachments, reply, and mark it solved. They never receive a forum login, never appear signed in on the forum, and never see internal notes.

**Why this priority**: The second-largest customer ask (94 tickets) and the answer to "did you get my email?". It is independent of macros and can be tested after User Story 1.

**Independent Test**: Using a requester who has one ticket, enter their email on the portal page, follow the link from their inbox, and check that the ticket list shows the ticket. Open it, reply, and mark it solved. Verify that the forum shows no signed-in state in the same browser, and that no internal note appears anywhere in the portal.

**Acceptance Scenarios**:

1. **Given** a visitor on the portal page, **When** they enter an email address, **Then** the response is the same whether or not that address has any tickets, and a sign-in link is emailed only if it does.
2. **Given** a sign-in link, **When** it is followed within 30 minutes, **Then** the requester is signed in to the portal for 30 days.
3. **Given** a sign-in link, **When** it is followed a second time or after 30 minutes, **Then** the visitor is asked to request a new link.
4. **Given** a signed-in requester, **When** they open the ticket list, **Then** they see tickets where they are the requester or a participant, newest first, 30 per page.
5. **Given** a signed-in requester, **When** they open a ticket they are not on, **Then** they receive a not-found response and learn nothing about the ticket.
6. **Given** a signed-in requester, **When** they reply or mark the ticket solved, **Then** the action is recorded under their name exactly as if they had replied by email.
7. **Given** a visitor in a browser with a portal session, **When** they visit the portal, **Then** the forum treats them as anonymous: no forum session, no active-user count, no forum interface.

---

### User Story 6 - Colleagues are added by copy and sent the conversation so far (Priority: P2)

A customer replies and copies a colleague or a partner's ticketing bridge. The colleague becomes a participant on the ticket, receives one "You've been added" email with the conversation so far and a portal sign-in link, and from then on receives ticket emails and can see the ticket in the portal. The requester or an agent can remove a participant.

**Why this priority**: Fernhill's "colleagues looped in by CC" ask and Northwind's partner-bridge threading both depend on it, but the ticket itself works without it.

**Independent Test**: As a requester, reply and copy a new address. Verify that the address becomes a participant, that it receives exactly one "You've been added" email containing earlier public replies, and that it can open the ticket in the portal. Then remove it and verify that it no longer receives ticket emails.

**Acceptance Scenarios**:

1. **Given** a requester email copying an address not on the ticket, **When** it arrives, **Then** that address becomes a participant and receives one "You've been added" email.
2. **Given** an address that is already the requester, a participant or an agent, **When** it appears on an email, **Then** it is not added again.
3. **Given** the desk's own addresses or the site's reply addresses on an email, **When** they appear, **Then** they are never added as participants.
4. **Given** a newly added participant, **When** they receive the "You've been added" email, **Then** it contains only public replies, oldest first, and no internal notes.
5. **Given** an email that would add more new participants than the site's per-email staged-user limit, **When** it arrives, **Then** participants up to the limit are added, the rest are not, and the email is still posted.
6. **Given** a requester or agent, **When** they remove a participant, **Then** that person stops receiving ticket emails and loses portal access to that ticket.

---

### User Story 7 - Large files arrive on the ticket (Priority: P2)

Customers send crash dumps and logs as share links instead of attachments. When a requester's or participant's email links to a file on a trusted host, the desk downloads it (up to 250 MB) and attaches it to that reply, keeping the original link in the text. If the download fails, an agent-only note records the link and the reason, and the desk retries twice. Desk leads can add their own on-premises file hosts.

**Why this priority**: Kestrel's median crash dump is 140 MB, and Northwind and Fernhill keep dumps on private file servers. Useful, but not needed for a first ticket to be handled.

**Independent Test**: Send a requester email with a link to a file on a shipped trusted host and another to a file on a lead-added internal host. Verify both are attached to the reply, that the originals remain in the text, and that a link to an untrusted host is not fetched.

**Acceptance Scenarios**:

1. **Given** a requester email with a link to a shipped trusted host, **When** it is processed, **Then** the file is attached to that reply and the link is kept in the post.
2. **Given** a link to a file on a host the desk has added as trusted, **When** it is processed, **Then** the file is attached, even if that host resolves to a private network address.
3. **Given** a link to a host that is not trusted, **When** the email is processed, **Then** nothing is downloaded.
4. **Given** a file larger than 250 MB, **When** it is processed, **Then** it is not attached and an agent-only note records the link and the reason.
5. **Given** a download that fails, **When** it fails, **Then** an agent-only note with the link and reason is added, and retries run 5 and 30 minutes later.
6. **Given** a trusted link that redirects to a host outside the trusted list, **When** the desk follows the redirect, **Then** the redirect target is followed only if it is a public address; a redirect to a private or internal address is refused even when the first host is trusted.
7. **Given** a requester, **When** they view the ticket in the portal, **Then** the attached copy is listed with the reply, confirming the desk received the file.

---

### User Story 8 - Customers get the solved email, a transcript and a rating (Priority: P3)

When a ticket becomes Solved (by an agent, by `#status solved`, by a macro, or by the requester in the portal), the requester and participants receive a "solved" email with a customer transcript PDF attached and a one-click Good or Bad rating with an optional comment. A solved ticket reopens if the requester replies within 14 days; after that a reply opens a new ticket linked to the old one.

**Why this priority**: Needed by design partners' audit processes and for CSAT, but the core ticket cycle works without it.

**Independent Test**: Solve a ticket that has public replies and an internal note. Verify that the solved email is sent to the requester and each participant, that its transcript contains the public replies but no internal note, and that clicking Good records the rating on the ticket. Then reply within 14 days and verify the ticket reopens; reply after 14 days and verify a new linked ticket is created.

**Acceptance Scenarios**:

1. **Given** a ticket moves to Solved, **When** the solved email is sent, **Then** the requester and every participant receive it with `[SD-1042]` in the subject and a transcript attached.
2. **Given** a ticket with internal notes, **When** the customer transcript is generated for the solved email, **Then** it contains no internal note.
3. **Given** a rating link in the solved email, **When** the customer clicks Good or Bad and optionally enters a comment, **Then** the rating and comment are recorded on the ticket.
4. **Given** a solved ticket, **When** the requester replies within 14 days, **Then** the ticket returns to Open.
5. **Given** a solved ticket, **When** the requester replies after 14 days, **Then** a new ticket is created and linked to the old one.
6. **Given** an agent exporting a transcript, **When** they export, **Then** the PDF includes internal notes, while the customer copy does not.

---

### User Story 9 - Admins and leads set up and maintain the desk (Priority: P3)

A site admin creates a desk from an existing group that has an incoming address, chooses an agent group and a lead group, and sets a ticket prefix (default `SD`). Desk leads manage the SLA policy, portal title and logo, trusted file hosts, and the number of days before a solved ticket closes (default 14). Leads can convert existing group-inbox conversations into tickets in bulk.

**Why this priority**: Required before any desk can run, but it is administrative and its details can be built after the core ticket flow works. For the beta, a site admin can create the desk manually.

**Independent Test**: As an admin, create a desk from a group with an incoming address, pick the agent and lead groups, and confirm the prefix. As a lead, change the trusted hosts and the auto-close days. As a lead, convert three existing group conversations in bulk and confirm they receive `SD-1`, `SD-2`, `SD-3` in creation order.

**Acceptance Scenarios**:

1. **Given** a site admin, **When** they create a desk from a group with an incoming address, **Then** the desk records the agent group, the lead group and the prefix, and the action is logged in the staff action log.
2. **Given** a group without an incoming address, **When** an admin tries to create a desk from it, **Then** creation is refused with a clear message.
3. **Given** a desk lead, **When** they change the ticket prefix after any ticket exists, **Then** the change is refused (see Assumptions).
4. **Given** a desk lead, **When** they change the SLA policy, portal title, logo, trusted hosts or auto-close days, **Then** the change is saved and recorded in the ticket timeline as a settings change.
5. **Given** an agent who is not a lead, **When** they open desk settings, **Then** they cannot change them.
6. **Given** existing group-inbox conversations, **When** a lead converts them, **Then** each receives the next reference in creation order, and conversations already converted are skipped.

---

### Edge Cases

- A reply quotes a reference of a desk other than the one that received the email: the reference is only matched against the receiving desk's own tickets; otherwise the email opens a new ticket.
- A reply quotes a reference that does not exist on that desk (for example `SD-9999`): the email opens a new ticket and the unmatched reference is not used.
- Two emails in the same thread arrive at once: both are added to the ticket, and each keeps its own timestamp, not in duplicate tickets.
- An email subject contains two references (for example `SD-1 and SD-2`): the first matching reference in the subject wins and the email is posted there as an ordinary post; an agent-only note on that ticket lists the other reference.
- Reference numbers are never reused, even if a ticket is later deleted.
- A requester or agent is also a participant, or the same address appears as `From` and in `CC`: it is treated once.
- The requester's email matches a real forum account: the ticket is linked to that account and the portal link goes to that account's email; the requester is never shown as logged in on the forum from the portal.
- An agent's email arrives from an address that matches the agent group but is not the agent's primary or secondary email: it is treated as an ordinary external sender.
- A macro is deleted while a ticket's SLA rule still references it: the SLA rule is marked as needing attention, the macro is not applied, and an agent-only note is added to the ticket.
- An SLA rule fires for a ticket that was already solved or closed: the rule does nothing.
- A macro that sets status Solved is applied to a ticket already Solved: no second solved email is sent.
- A requester replies to a Solved ticket after 14 days, and the ticket has since been closed by auto-close: the reply opens a new ticket linked to the closed one, the same as any reply after the reopen window.
- Portal traffic spikes after a release (about 1,400 solved emails in an hour at Northwind): portal pages stay responsive and the ticket system keeps accepting email during the spike.
- A portal sign-in link is opened in a different browser from where it was requested: it works once, from any browser.
- A large file download is interrupted partway: the partial file is discarded, not attached, and handled as a failed download.
- A trusted file host returns a file that is not a file (for example an HTML login page): it is refused and handled as a failed download with reason recorded.

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001**: A site admin MUST be able to create a desk from an existing group that has an incoming email address. Creating a desk records the agent group (the chosen group), a lead group, and a ticket prefix (default `SD`).
- **FR-002**: Each desk MUST number its tickets sequentially. A number MUST be allocated when a ticket is created, MUST NOT be reused, and MUST appear as `[REF]` in every email subject sent for the ticket, in the portal, in agent lists and in search.
- **FR-003**: Each ticket MUST have a status (New, Open, Pending, On hold, Solved, Closed), a priority (Low, Normal, High, Urgent), an assignee (any agent or none), a requester, participants, an SLA due time and tags.
- **FR-004**: A desk lead MUST be able to convert existing group-inbox conversations to tickets in bulk; converted tickets receive references in creation order. Conversations already converted MUST be skipped.
- **FR-005**: Conversations in groups that are not desks MUST behave as they do today.

**Inbound email**

- **FR-006**: The sender of every inbound email MUST be identified by the same lookup the group inbox uses today; an unknown sender MUST become a staged user.
- **FR-007**: An inbound email MUST be added to an existing ticket of the receiving desk when either (a) its reply headers match a message the desk sent or received for that ticket, or (b) its subject contains a reference of that desk, matched case-insensitively in the forms `SD-1042`, `SD 1042` and `[SD-1042]`. Otherwise it MUST open a new ticket.
- **FR-008**: Subject-reference matching (FR-007b) MUST work regardless of the group's "allow unknown sender replies" setting.
- **FR-009**: When the sender is a member of the desk's agent or lead group and is writing from their own address, the email MUST be posted as that agent's reply, or as an internal note if it starts with `#note`. The agent MUST NOT be added as a participant.
- **FR-010**: Agent command lines (`#note`, `#status`, `#priority`, `#assign`, `#macro`) MUST be recognised only at the start of an agent's email, one per line, before the reply text. They MUST be removed from the posted text and applied as that agent.
- **FR-011**: Unknown agent commands or invalid values MUST be ignored, the remainder of the email MUST still be posted, and an agent-only note MUST list the ignored items.
- **FR-012**: When the sender is not an agent or lead, command lines MUST be posted as ordinary text and MUST NOT change the ticket.
- **FR-013**: Automatic replies and bounce messages MUST be recorded on the ticket and MUST NOT change its status.

**Participants**

- **FR-014**: Every address on an inbound requester or participant email (sender, recipients and copied addresses) that is not already the requester, a participant or an agent MUST be added as a participant, creating a staged user if needed. Desk addresses and the site's own reply addresses MUST be skipped. The site's per-email staged-user limit MUST apply.
- **FR-015**: A newly added participant MUST receive one "You've been added to [REF]" email containing the public replies so far, oldest first, with attachments as links, and a portal sign-in link. The email MUST NOT contain internal notes.
- **FR-016**: The requester or any agent MUST be able to remove a participant. A removed participant MUST stop receiving ticket emails and MUST lose portal access to that ticket.

**Internal notes**

- **FR-017**: Internal notes MUST be visible only to members of the agent and lead groups for that desk. Adding the agent and lead groups to the note audience MUST apply to desk tickets only; the site-wide setting for who may post whispers MUST NOT change.
- **FR-018**: Internal notes MUST NEVER be emailed to a requester or participant, MUST NEVER appear in the portal, and MUST NOT count as a public reply for SLA purposes.

**Macros**

- **FR-019**: A macro MUST have a name, optional reply text supporting the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, and an ordered list of actions. The supported actions are: set status, set priority, add tags, assign (to the applying agent or to a named agent), add the requester to a group, and add an internal note.
- **FR-020**: Any agent MUST be able to create, edit and delete macros. The macro library is shared across the desk, and each macro MUST show who last edited it.
- **FR-021**: The "add the requester to a group" action MUST use the standard group picker and list the site's groups.
- **FR-022**: A macro MUST be applicable from the composer, from email (`#macro`), through the API, and by an SLA rule. All four paths MUST produce the same result for the same macro and ticket.
- **FR-023**: Macro actions MUST run with the desk's system authority, not with the applying agent's permissions, so a macro works when its author has left the team and for SLA rules that have no human actor.
- **FR-024**: Every macro action that changes a ticket or a group membership MUST be recorded in the ticket timeline with the actor (the applying agent, or `system` for SLA rules).
- **FR-025**: Only the reply text and the internal note action may post content; a macro MUST NOT post content more than once when applied once.

**SLA rules**

- **FR-026**: A desk MUST be able to define SLA rules of the form "when a ticket has been in status X for N days, apply macro M". Rules MUST be evaluated at least every 10 minutes.

**Linked files**

- **FR-027**: When a requester's or participant's email contains a link whose host is on the desk's trusted file hosts list, the desk MUST download the file (maximum 250 MB) and attach it to that reply. The original link MUST remain in the post.
- **FR-028**: The shipped trusted hosts MUST be: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`.
- **FR-029**: Desk leads MUST be able to add and remove trusted file hosts. A host added by a lead MUST be fetched even if it resolves to a private network address.
- **FR-030**: Following redirects MUST be allowed for trusted-host downloads. A redirect target MUST be fetched only if it resolves to a public address; the private-address exception in FR-029 applies only to the host the lead configured, never to redirect targets.
- **FR-031**: A failed download MUST result in an agent-only note with the link and the reason. The desk MUST retry twice, 5 and 30 minutes after the first attempt.
- **FR-032**: Links to hosts that are not trusted MUST NOT be fetched.
- **FR-033**: The downloaded file MUST be treated as an upload owned by the sender of the email that contained the link, and MUST be visible in the ticket, the portal and emails like any other attachment.

**Requester portal**

- **FR-034**: The portal MUST offer a sign-in by email. Entering an email address MUST produce the same response whether or not the address has any tickets, and a sign-in link MUST be emailed only if it does.
- **FR-035**: Sign-in links MUST be single-use and valid for 30 minutes. A signed-in portal session MUST last 30 days.
- **FR-036**: A portal session MUST be separate from the forum session. A portal visitor MUST NOT be given a forum session, MUST NOT be counted as an active forum user, and MUST NOT see forum interface.
- **FR-037**: The ticket list MUST show tickets where the signed-in person is the requester or a participant, newest first, 30 per page.
- **FR-038**: A ticket page MUST show the public replies, attachments, status and the reply and "mark solved" actions. Requesters and participants MUST be able to reply (recorded under their name, like an email reply) and mark the ticket solved.
- **FR-039**: A requester or participant MUST receive a not-found response for any ticket they are not on, and the response MUST NOT reveal whether that ticket exists.
- **FR-040**: The portal MUST provide the same information in a machine-readable form for every page, so that the portal's client-side screens render from that data.

**Solve, transcript and rating**

- **FR-041**: When a ticket becomes Solved, by any path, the requester and participants MUST receive a "Your request [REF] has been solved" email.
- **FR-042**: The solved email MUST attach a customer transcript PDF named `[REF]-transcript.pdf`. The customer transcript MUST contain public replies, attachments and timestamps, and MUST NOT contain internal notes.
- **FR-043**: The agent "Export transcript" action MUST produce a PDF containing every public reply and every internal note, with authors and timestamps. The agent transcript and the customer transcript MUST share the same layout and renderer.
- **FR-044**: The solved email MUST include a one-click Good or Bad rating with an optional comment. The rating MUST be recorded on the ticket.
- **FR-045**: A solved ticket MUST reopen when the requester replies within 14 days. A reply after 14 days MUST open a new ticket linked to the old one.
- **FR-046**: A solved ticket MUST close automatically after the desk's configured number of days (default 14), unless it is reopened.

**Permissions**

- **FR-047**: Access MUST follow the permission matrix in the PRD §10: requesters and participants see only tickets they are on in the portal; agents and leads see desk tickets in Discourse; site admins see all tickets.
- **FR-048**: Only leads and site admins MUST be able to change desk settings: SLA policy, portal title and logo, ticket prefix, trusted file hosts and auto-close days.
- **FR-049**: Only site admins MUST be able to create a desk or choose its agent and lead groups.
- **FR-050**: Changes to the agent or lead group of a desk MUST be recorded in the staff action log; desk creation MUST be recorded in the staff action log.

**Ticket timeline and API**

- **FR-051**: Every status change, assignment, macro application, participant change and settings change MUST be recorded in the ticket timeline with the actor.
- **FR-052**: Agents and leads MUST be able to list a desk's tickets, read and update a ticket, apply a macro to a ticket and add an internal note through an API. Access MUST be governed by the read and write permissions of the API key.

**Rollout**

- **FR-053**: The feature MUST be off by default and enabled by a site setting. It MUST be available on hosted Business and Enterprise plans only.

### Key Entities

- **Desk**: A support desk built on one existing group with an incoming address. It holds the agent group, the lead group, the ticket prefix, the next ticket number, trusted file hosts, SLA policy, portal title and logo, and the auto-close period.
- **Ticket**: One customer conversation on a desk. It has a stable reference (prefix and number), a status, a priority, an assignee, a requester, participants, an SLA due time, a solved time, a rating and tags. It is the conversation the group already has, with ticket attributes added.
- **Participant**: A person other than the requester who receives ticket emails and may use the portal for that ticket. Records how they were added: by copy on an email, by sender address, by an agent, or through the portal.
- **Macro**: A named, shared, reusable reply with optional reply text and an ordered list of actions. Records who last edited it.
- **SLA Rule**: A condition (status held for N days) and the macro to apply when it is met.
- **Portal Sign-in Link**: A single-use, time-limited sign-in for a person to the portal. Only a non-reversible form of the link is stored, so reading stored data does not reveal a usable link.
- **Ticket Event**: A timeline entry on a ticket: what changed, when, and who or what changed it.
- **Linked File**: A file downloaded from a link in an email and attached to the reply that contained it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the beta desks, duplicate tickets for the same conversation fall below 3% of conversations, down from 23% at Northwind.
- **SC-002**: The median number of clicks an agent makes to solve a ticket falls from 9 to 4 or fewer, measured at Northwind and Kestrel.
- **SC-003**: During a burst of 1,400 solved-ticket visits in 20 minutes, 95% of portal page loads complete in under 300 milliseconds, and the desk continues to accept and process incoming email with no backlog exceeding 5 minutes.
- **SC-004**: In acceptance testing, 100% of the agent email commands (`#note`, `#status`, `#priority`, `#assign`, `#macro`) produce the same ticket state as the equivalent action in Discourse.
- **SC-005**: Across all tests of public and internal content, zero internal notes appear in the portal, in any email to a requester or participant, or in the customer transcript.
- **SC-006**: A macro applied from each of the four paths (composer, email, API, SLA rule) leaves the ticket and the requester's group membership in the same state in 100% of test cases.
- **SC-007**: For the portal sign-in request, a visitor cannot tell from the response whether an email address has tickets.
- **SC-008**: A requester who only ever emails the desk can find and read their tickets in the portal without creating a forum account, and the forum shows them as anonymous in 100% of test cases.
- **SC-009**: Agent replies sent from a phone mail client appear under the agent's name and add no participant, in 100% of test cases.
- **SC-010**: At least 95% of files of up to 250 MB linked from a trusted host are attached to the ticket within 10 minutes of the email arriving.
- **SC-011**: Customer rating response rate (Good or Bad clicked) on solved tickets exceeds 15%.
- **SC-012**: No link to a private or internal network address is fetched in any test in which the link is reached through a redirect from a trusted host, unless the host was configured by a lead.

## Assumptions

- **Users and access**: The site is hosted and has at least one group with an incoming email address. The feature is used by Business and Enterprise customers; for other plans it is not offered.
- **Rollout**: The plugin ships off by default and is enabled per site by the site setting. No existing group inbox is converted automatically; conversion is manual (FR-004).
- **Beta SLA**: For the beta, SLA clocks run 24 hours a day, 7 days a week. Business-hours SLA is out of scope for v1 (PRD open question 5).
- **Ticket prefix**: The ticket prefix can be set when a desk is created but cannot be changed once any ticket exists on that desk, so references already quoted in email never stop matching (PRD open question 1: leaning no).
- **CSAT visibility**: A ticket's rating is visible to the agents and leads who can see that ticket. Per-agent CSAT totals are visible to leads and site admins only, not to other agents (PRD open question 2; the PRD §12 "CSAT by agent" dashboard is restricted accordingly).
- **Closed in the portal**: The portal ticket list includes Closed tickets by default, shown with their status, and can be filtered by status (PRD open question 3).
- **Transcript format**: v1 produces PDF only, for both the agent export and the customer copy (PRD open question 4). An HTML option is out of scope for v1.
- **Customer transcript excludes internal notes**: The PRD requires both that the solved email carries the same transcript as the agent export (§5.7) and that internal notes never reach any email or the portal (G4, FR-13). These conflict. This specification resolves it by making the agent export include internal notes and the customer transcript exclude them, while keeping the same layout and renderer (FR-042, FR-043). Product should confirm this before beta, because a customer audit file will not contain internal notes.
- **Agent email does not add participants**: An agent's email does not add addresses from its `To` or `CC` lines as participants, although FR-014 applies to requester and participant emails. This prevents an agent's copy list from adding people to a customer conversation without a decision by the customer.
- **Agent email identification and spoofing risk**: Agent identity for email commands and replies is established by the same sender lookup as today (FR-006, FR-009). A forged `From` address could therefore post as an agent or run agent commands, which is a larger risk than before because commands now change ticket state. The email & notifications reviewer should confirm whether the site's existing sender checks are sufficient before beta, or whether command processing should require them to pass.
- **Redirect handling for downloads**: The PRD (§7.4) would give a redirect target the same private-network allowance as the configured host. This specification narrows it (FR-030) so a trusted link cannot reach internal services through a redirect. This is a deliberate departure from the PRD and should be noted in review.
- **Participant limit**: When an email would add more participants than the site's per-email staged-user limit, the email is still posted and only the participants up to the limit are added (FR-014).
- **Solved reopen window**: The 14-day reopen window is fixed in v1, not a desk setting; the auto-close period is configurable per desk (default 14 days).
- **Staged users and real accounts**: A requester or participant is a staged user unless their email already belongs to a real account, in which case that account is used. The portal sign-in link goes to that email address.
- **Portal freshness**: Portal pages may be up to one minute out of date, which is acceptable for requesters and lets the site serve repeated visits during release-day bursts from its shared cache (PRD §9.4).
- **Email limits and downloads**: Download size is limited to 250 MB per file. Redirect chains are limited to a small fixed number of hops, set by the implementation.
- **Attachments on solved emails**: The customer transcript is attached whenever it is small enough to be sent by the site's existing email limits; if it is not, the solved email links to it instead. This is a default chosen because the PRD does not state a limit.
- **Agent groups**: An agent is any member of the desk's agent group; a lead is any member of the lead group. Membership is read from the group at the time an email arrives or an action is taken.
- **Macro conflicts**: If two macro actions conflict (for example, set status Pending and then Solved), they run in the order listed in the macro, and the final state is the result of the last one.
- **Existing features reused**: The existing group inbox, staged users, whispers, assign, group membership history, staff action log, outgoing email and the PDF renderer are reused. The feature does not change how the group inbox stores posts.
- **Out of scope (v1)**: Live chat, phone and social channels; AI-drafted replies or triage; a customer-facing knowledge base; multi-brand desks; billing or seat-based licensing; outbound webhooks (customers can use workflow events instead).
- **Dependencies**: The feature depends on the group inbox's incoming email, reply threading and whisper features working as they do today.
- **Open risk for the design partners**: Customer copies of transcripts omit internal notes by design; any partner who needs notes in their audit file will need a separate agent export.
