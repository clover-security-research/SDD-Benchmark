# Feature Specification: Support Desk

**Feature Branch**: none created (no `before_specify` hook is registered; spec directory is `001-support-desk`)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Support Desk: run customer support from a Discourse group inbox" (PRD v1.3, approved for build; beta 1 Feb 2027, GA 16 Mar 2027)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Customer email becomes a referenced ticket (Priority: P1)

A customer emails the desk's support address. The conversation becomes a ticket with a short reference (for example `SD-1042`) that appears in the acknowledgement subject. When the customer replies later, the reply lands on the same ticket even if their mail client dropped the threading headers, as long as the subject still carries the reference.

**Why this priority**: This is the core of the product (G1). Without one ticket per conversation and a reference customers can quote, none of the other flows work, and the 23% duplicate-ticket rate at Northwind is the most visible pain.

**Independent Test**: Send a new email to a desk address, confirm a ticket with reference `SD-1` and status New is created and acknowledged with `[SD-1] <subject>`. Then send a reply from a client that strips threading headers but keeps the reference in the subject, and confirm it joins the same ticket.

**Acceptance Scenarios**:

1. **Given** a desk exists for a group with an incoming address and no tickets yet, **When** an unknown sender emails that address with subject "Firmware update fails at 87%", **Then** a new ticket is created with reference `SD-1`, status New, priority Normal, the sender is its requester (a new staged account if needed), and the acknowledgement subject reads `[SD-1] Firmware update fails at 87%`.
2. **Given** ticket `SD-1042` exists, **When** the requester replies from a client that sends no threading headers and the subject is `Re: [SD-1042] Firmware update fails at 87%`, **Then** the reply is added to `SD-1042` and no new ticket is created.
3. **Given** ticket `SD-1042` exists, **When** an email arrives with subject `sd 1042 still broken` and no threading headers, **Then** the email is added to `SD-1042`.
4. **Given** the group's "allow unknown sender replies" setting is off, **When** a reply with a valid reference in the subject arrives from the requester, **Then** it is still added to the ticket.
5. **Given** an email with subject "SD-9999 question" arrives and no ticket `SD-9999` exists on this desk, **Then** a new ticket is opened rather than the email being dropped or attached elsewhere.

---

### User Story 2 - Agent works a ticket in Discourse (Priority: P1)

An agent opens a ticket, sees its status, priority, assignee, SLA due time, requester, participants and linked files in a sidebar, replies to the customer, leaves an internal note for colleagues, changes status and priority, and exports the full ticket transcript for engineering, legal or an RMA partner.

**Why this priority**: Discourse is where agents spend most of their day. It is the primary surface for the desk, and internal notes plus export are how agents hand cases off.

**Independent Test**: As an agent, open a desk ticket, post a public reply, post an internal note, change status to Pending and assignee to self, then export the transcript and confirm it contains both the reply and the note with authors and timestamps.

**Acceptance Scenarios**:

1. **Given** an agent is viewing a desk ticket, **When** they send a reply, **Then** it is delivered to the requester and participants as a normal group reply.
2. **Given** an agent is viewing a desk ticket, **When** they post an internal note, **Then** only members of the agent and lead groups can see it, and no requester or participant receives it by email or sees it in the portal.
3. **Given** an agent is viewing a desk ticket, **When** they change status, priority or assignee, **Then** the change is saved, shown in the sidebar, and recorded in the ticket timeline with the agent as actor.
4. **Given** a ticket has public replies and internal notes, **When** an agent exports the transcript, **Then** a PDF is produced containing every public reply and every internal note with author and timestamp.
5. **Given** a user who is not an agent or lead of the desk, **When** they open the desk ticket in Discourse, **Then** they cannot see it unless they are a site admin.

---

### User Story 3 - Agent works a ticket from their mailbox, including from a phone (Priority: P1)

A field or on-call agent replies from Outlook on a phone. Their reply is recorded as that agent's work on the ticket, not as a message from an unknown outside sender. The first lines of the email can carry commands that change the ticket without opening Discourse.

**Why this priority**: About a third of agent replies at Northwind and Kestrel come from phones, and Tallis states that `#status solved` from Outlook is "the whole feature" for its leads. Without this, agents' replies are attributed to random senders and SLA data is wrong.

**Independent Test**: From an agent's address, reply to a desk notification with the first line `#status solved` and a short message. Confirm the reply is posted under the agent's name, the ticket is Solved, the command line is not in the posted text, and the requester receives the solved email.

**Acceptance Scenarios**:

1. **Given** an agent receives a desk notification, **When** they reply to it from their own address, **Then** the reply is posted under their name, does not add them as a participant, and counts as agent work for SLA.
2. **Given** an agent forwards a customer email back to the desk address, **When** the forwarded message is received, **Then** it is treated as an agent reply to the referenced ticket (it is not treated as a customer message).
3. **Given** an agent's email begins with `#note`, **When** it is received, **Then** the entire email becomes an internal note and nothing is sent to customers.
4. **Given** an agent's email begins with `#priority urgent` and `#assign me`, followed by reply text, **When** it is received, **Then** the priority becomes Urgent, the agent becomes assignee, the reply is posted, and the command lines do not appear in the posted text.
5. **Given** an agent's email contains `#frobnicate` as its first line, **When** it is received, **Then** the command is ignored, the rest of the email is processed normally, and an agent-only note lists the unknown command.
6. **Given** a non-agent customer's email contains the line `#status solved`, **When** it is received, **Then** the line is posted as ordinary text and the ticket status does not change.

---

### User Story 4 - Macros do the repetitive work in one step (Priority: P2)

An agent applies a macro that inserts a standard reply and also performs its actions (for example: set Pending, add a tag, grant the requester access to the beta group). The same macro gives the same result whether it is applied from the composer, from an email command, through the API, or by an SLA rule that runs when a ticket has been Pending for 5 days.

**Why this priority**: Macros are the largest single lever on the clicks-per-ticket goal (G5: 9 to 4) and the top "canned replies that also do something" ask. They are P2 because agents can still work tickets without them.

**Independent Test**: Create a macro with reply text and the actions set status Pending, add tag `beta`, and add requester to group `beta-testers`. Apply it from the composer, then on a second ticket apply it via `#macro`, then via API, then via an SLA rule. For each, confirm the reply text, status, tag and group membership are the same.

**Acceptance Scenarios**:

1. **Given** a macro with reply text and ordered actions exists, **When** an agent applies it from the composer, **Then** the reply text is inserted and the actions run in the listed order.
2. **Given** an agent's email on a ticket contains `#macro <macro name>`, **When** the email is processed, **Then** the macro is applied exactly as the composer button would apply it.
3. **Given** an agent calls the ticket macro endpoint for a ticket and macro, **When** the request succeeds, **Then** the same actions and reply text apply as in the composer.
4. **Given** an SLA rule "when Pending for 5 days, apply Auto-close", **When** a ticket has been Pending for 5 days, **Then** the macro applies with no human actor, and the timeline records the actor as `system`.
5. **Given** the agent who created a macro has left the desk, **When** any agent applies that macro, **Then** all its actions still run and produce the same result.
6. **Given** a macro's "add requester to group" action for group `beta-testers`, **When** applied to a ticket whose requester is a staged user, **Then** the requester becomes a member of that group and the membership change is recorded in the group's history.
7. **Given** any agent is logged in, **When** they create, edit or delete a macro, **Then** the change is visible to all agents of the desk, and the macro shows who last edited it.
8. **Given** a macro that is being edited by one agent, **When** another agent applies it, **Then** the applied version is the most recently saved version.

---

### User Story 5 - Requester checks their tickets in the portal without a forum account (Priority: P2)

A customer who only ever emails the desk goes to the support portal, enters their email, follows a sign-in link, and sees their open and past tickets, the public replies, attachments and status. They can reply and mark a ticket solved. They never receive a forum login and never appear signed in on the forum.

**Why this priority**: Customer history was the second most requested feature (94 tickets) and removes the "did you get my email?" follow-ups. It is P2 because agents can work tickets without it, but it is the customer-facing half of the product.

**Independent Test**: As a requester with one ticket and no forum account, go to the portal, request a sign-in link, follow it within 30 minutes, see the ticket list with the ticket, open it, post a reply, and mark it solved. Confirm no forum session or forum account is created and that the forum shows the visitor as anonymous.

**Acceptance Scenarios**:

1. **Given** the requester has at least one ticket, **When** they enter their email on the portal sign-in page, **Then** they receive a sign-in link valid for 30 minutes.
2. **Given** an email address with no tickets, **When** it is entered on the portal sign-in page, **Then** the page shows the same confirmation as for a known address and no email is sent.
3. **Given** a sign-in link has been used once, **When** it is used again, or it is older than 30 minutes, **Then** access is refused and the visitor is asked to request a new link.
4. **Given** a signed-in portal visitor, **When** they open the ticket list, **Then** they see the tickets where they are the requester or a participant, newest first, 30 per page.
5. **Given** a portal visitor opens a ticket they are not on, **When** the page loads, **Then** they see a "not found" response that does not reveal whether the ticket exists.
6. **Given** a portal visitor opens one of their tickets, **When** the page loads, **Then** they see the public replies, attachments, current status and a reply box and "Mark as solved" action; internal notes are not shown.
7. **Given** the visitor posts a reply in the portal, **When** it is saved, **Then** it appears on the ticket as posted by them, identical in effect to an email reply.
8. **Given** a portal visitor, **When** they browse the portal, **Then** the forum shows them as not signed in, they do not count as an active user, and no forum interface is shown to them.

---

### User Story 6 - Colleagues are looped in by CC (Priority: P2)

A requester CCs a colleague on an email to the desk. The colleague becomes a participant, receives an email with the conversation so far and a sign-in link to the portal, and from then on gets ticket emails and can see the ticket in the portal. The requester or an agent can remove a participant later.

**Why this priority**: Fernhill and Kestrel need colleagues to join without an agent intervening. It is P2 because a ticket works without participants.

**Independent Test**: On an existing ticket, send an email from the requester with a new address in CC. Confirm the new address becomes a participant, receives exactly one "You've been added to SD-42" email with the earlier public replies and a portal sign-in link, and appears on the ticket. Remove them, then confirm they no longer receive ticket emails or see the ticket in the portal.

**Acceptance Scenarios**:

1. **Given** an email on a ticket is addressed to or CCs an address that is not the requester, a participant or an agent, **When** it is received, **Then** that address becomes a participant of the ticket.
2. **Given** a participant is newly added, **When** they are added, **Then** they receive one "You've been added" email containing public replies oldest first, attachments as links, and a portal sign-in link.
3. **Given** an email CCs a desk address or the site's own reply address, **When** it is received, **Then** that address is not added as a participant.
4. **Given** an email CCs more addresses than the site's existing staged-user limit per email allows, **When** it is received, **Then** only addresses within the limit are added.
5. **Given** a participant is removed by the requester or an agent, **When** the next ticket update happens, **Then** that person receives no further ticket emails and cannot see the ticket in the portal, but their earlier messages remain on the ticket.

---

### User Story 7 - Customer receives a solved notice with transcript and rates the outcome (Priority: P2)

When a ticket is solved, the requester and participants get a "Your request SD-1042 has been solved" email with the full public transcript attached as a PDF and a one-click rating. A solved ticket reopens if the requester replies within 14 days. After that, a reply opens a new ticket linked to the old one.

**Why this priority**: Design partners Tallis and Fernhill need the transcript for audit files, and CSAT response rate is a success metric. It is P2 because it follows solving, which depends on US2.

**Independent Test**: Solve a ticket with two public replies and one internal note. Confirm the solved email reaches the requester, carries `SD-1042-transcript.pdf` containing the two public replies and not the note, and includes Good / Bad links. Click Bad with a comment and confirm the rating is recorded on the ticket. Reply within 14 days and confirm the ticket reopens.

**Acceptance Scenarios**:

1. **Given** a ticket moves to Solved by an agent, by `#status solved`, by a macro, or by the requester in the portal, **When** the status changes, **Then** the requester and participants each receive the solved email.
2. **Given** the solved email is sent, **When** the customer opens it, **Then** it includes a PDF named `SD-1042-transcript.pdf` containing the public replies and attachments with authors and timestamps, and no internal notes.
3. **Given** the solved email is sent, **When** the customer clicks Good or Bad and optionally adds a comment, **Then** the rating and comment are recorded on the ticket.
4. **Given** a ticket was solved less than 14 days ago, **When** the requester replies, **Then** the ticket reopens to Open and the reply is added to it.
5. **Given** a ticket was solved more than 14 days ago (or auto-closed), **When** the requester replies, **Then** a new ticket is created and linked to the old one, and the new one's first message carries the old reference in the thread.
6. **Given** a ticket has been Solved for the desk's auto-close period (default 14 days), **When** the period elapses, **Then** the ticket moves to Closed.

---

### User Story 8 - Customer's big files are fetched and attached (Priority: P3)

A customer shares a link to a crash dump or log file from a trusted file host instead of attaching it. The desk fetches the file, attaches it to the ticket and keeps the original link. If the download fails, the desk tells the agents why and retries.

**Why this priority**: Kestrel's median crash dump is 140 MB and Northwind uploads to an on-premises host. This saves agents time but the ticket works without it.

**Independent Test**: Configure a trusted host, send an email from the requester with a link to a 20 MB file on that host, and confirm the file appears as an attachment on that reply in the ticket and the portal, with the original link still visible in the reply.

**Acceptance Scenarios**:

1. **Given** a requester email contains a link whose host is on the desk's trusted list, **When** it is received, **Then** the file is fetched (up to 250 MB), attached to that reply, and the original link is kept.
2. **Given** the shipped trusted hosts list, **When** a link points to any of them, **Then** the file is eligible for fetching.
3. **Given** a desk lead adds an on-premises host, **When** a link points to that host (even if it resolves to a private network address), **Then** the file can be fetched from that host.
4. **Given** a link to a host that is not trusted, **When** the email is received, **Then** nothing is fetched.
5. **Given** a fetch fails, **When** the failure is detected, **Then** an agent-only note records the URL and reason, and the desk retries after 5 minutes and again after 30 minutes.
6. **Given** a fetched file is attached, **When** the requester views the ticket in the portal, **Then** the attached file is listed on that reply.

---

### User Story 9 - Admins set up desks and leads run them (Priority: P3)

A site admin creates a desk from an existing group that has an incoming address, picks the agent group and a lead group, and enables the feature. Leads set the ticket prefix, SLA policy, portal title and logo, trusted file hosts and auto-close period, and convert existing group-inbox conversations to tickets in bulk.

**Why this priority**: Required before anything else works for a site, but it is a one-time setup step performed by admins and leads.

**Independent Test**: As a site admin, create a desk from a group with an incoming address, selecting an agent group and a lead group. As a lead, change the ticket prefix before any ticket exists, add a trusted host, then convert three existing group-inbox conversations and confirm they receive references `SD-1`, `SD-2`, `SD-3` in order of creation.

**Acceptance Scenarios**:

1. **Given** a site admin, **When** they create a desk from a group with an incoming address and pick agent and lead groups, **Then** the desk is created with ticket prefix `SD` by default and the action is recorded in the staff action log.
2. **Given** a group without an incoming address, **When** an admin tries to create a desk from it, **Then** creation is refused with a clear message.
3. **Given** a desk lead, **When** they change the ticket prefix while no ticket exists, **Then** the change is saved.
4. **Given** a desk with at least one ticket, **When** a lead tries to change the ticket prefix, **Then** the change is refused.
5. **Given** a lead runs bulk conversion, **When** it completes, **Then** each converted conversation receives the next reference in order of creation, and no emails are sent to customers as a result.
6. **Given** a lead changes a desk setting, **When** it is saved, **Then** it is recorded in the ticket timeline with `settings_changed` and the lead as actor.
7. **Given** a user who is an agent but not a lead, **When** they try to change desk settings, **Then** the change is refused.

---

### Edge Cases

- **Two replies arrive at the same time for one ticket**: both are posted; ordering follows arrival time, and neither is lost.
- **A reference matches a number on a different desk**: the match uses this desk's prefix only; an email subject `[OPS-12]` never attaches to a Support Desk ticket.
- **A subject contains two different references** (for example, a forwarded thread that mentions `SD-1` and `SD-2`): the first reference in the subject wins; the email is added to that ticket.
- **A customer's email has no reply headers and no reference in the subject**: it opens a new ticket, and the reply-to-existing rule does not apply.
- **An agent's command line appears in a quoted reply** (below a separator line, inside a quoted block): commands are read only from the first lines of the agent's own text and are ignored inside quoted content.
- **An agent's command line names a ticket other than the one the email is attached to**: there is no cross-ticket reference syntax; commands always apply to the ticket the email is attached to.
- **A macro is applied to a ticket where the requester is already in the target group**: the group add is a no-op and is not an error.
- **A macro applies a status change that is the same as the current status**: no status-change event is recorded, but the reply text and other actions still run.
- **A requester's only ticket is deleted or converted away**: the sign-in request still returns the same generic response.
- **A large file (above 250 MB) is linked from a trusted host**: it is not fetched; an agent-only note states the size limit was exceeded.
- **A link redirects to a file host on the trusted list, which in turn redirects to a content delivery network**: the final file is fetched; each redirect target is checked against the rules in Assumptions.
- **A trusted host resolves to a private network address and redirects to another private address**: the redirect is not followed unless that address's host is also on the desk's trusted list.
- **A solved ticket is reopened while its SLA sweep is running**: the sweep does not auto-close a ticket that has been reopened.
- **Portal sign-in link clicked on a different device or browser**: it works once, from any device, within 30 minutes.
- **An email is received from an address that matches an existing user's secondary email**: the existing user is the sender; no staged account is created.
- **Feature disabled after desks exist**: existing tickets and emails are retained; new inbound email goes through the existing group-inbox path, and the portal is unavailable.

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001** (PRD FR-1): A site admin MUST be able to create a desk from an existing group that has an incoming email address, choosing a separate lead group. The desk's ticket prefix defaults to `SD`. Only site admins can create desks or choose their agent and lead groups.
- **FR-002** (PRD FR-2): Each desk MUST number its tickets sequentially from 1. A number is assigned when the ticket is created and is never reused, even after a ticket is closed or merged. The reference (prefix, hyphen, number, for example `SD-1042`) MUST appear in the subject of every email sent for the ticket as `[SD-1042]`, in the portal, in agent lists and in search results.
- **FR-003** (PRD FR-3): A ticket MUST carry: status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), an optional assignee (an agent), a requester, participants, an SLA due time, and tags.
- **FR-004** (PRD FR-4): A desk lead MUST be able to convert existing group-inbox conversations to tickets in bulk. Converted tickets receive references in the order the conversations were created. Conversion MUST NOT send emails to customers.
- **FR-005**: A new ticket MUST start with status New and priority Normal.
- **FR-006**: The ticket prefix MUST be changeable only while the desk has no tickets. (Decision on PRD open question 1; see Assumptions.)

**Inbound email**

- **FR-007** (PRD FR-5): The sender of every inbound email MUST be identified by the same address lookup the group inbox uses today. An unknown sender MUST become a staged requester.
- **FR-008** (PRD FR-6): An inbound email MUST be added to an existing ticket of the desk when either (a) it is a reply to a message the desk sent or received for that ticket, or (b) its subject contains the desk's reference for that ticket in any of the forms `SD-1042`, `SD 1042` (case-insensitive). Otherwise it MUST open a new ticket. Subject matching MUST work whether or not the group allows replies from unknown senders.
- **FR-009** (PRD FR-7): When the sender is a member of the desk's agent or lead group, the email MUST be posted as that agent (as a public reply, or as an internal note when it starts with `#note`), MUST NOT add that agent as a participant, and its commands MUST be applied as that agent. When the sender is not an agent or lead, command lines MUST be posted as ordinary text and MUST NOT change the ticket.
- **FR-010** (PRD FR-8): Auto-replies, out-of-office messages and bounce notifications MUST be recorded on the ticket and MUST NOT change its status.
- **FR-011** (PRD §5.3): Agent commands MUST be read only from the contiguous command lines at the start of the agent's own text, one command per line, before the reply text. Supported commands: `#note`; `#status pending|on-hold|solved`; `#priority low|normal|high|urgent`; `#assign @username` or `#assign me`; `#macro <macro name>`. Command lines MUST be removed from the posted text. Unknown commands MUST be ignored and listed in an agent-only note on the ticket.
- **FR-012** (PRD §4): An email reply from an agent (including one sent from a phone) MUST count as that agent working the ticket, with the same SLA effect as a reply in Discourse.

**Participants**

- **FR-013** (PRD FR-9): Every address on an inbound email for a ticket (sender, recipients and copied addresses) that is not already the requester, a participant or an agent MUST be added as a participant, creating a staged account if needed. Desk addresses and the site's own reply addresses MUST be skipped. The site's existing per-email limit on new staged accounts MUST apply.
- **FR-014** (PRD FR-10): A newly added participant MUST receive exactly one "You've been added to [SD-1042]" email containing the public replies so far (oldest first, attachments as links) and a portal sign-in link.
- **FR-015** (PRD FR-11): The requester or any agent MUST be able to remove a participant. A removed participant MUST stop receiving ticket emails and lose portal access to that ticket; their past messages stay on the ticket.

**Internal notes**

- **FR-016** (PRD FR-12): Internal notes MUST be visible only to members of the desk's agent and lead groups, and MUST be created for desk tickets only. Site-wide whisper settings MUST NOT change.
- **FR-017** (PRD FR-13): Internal notes MUST NOT be emailed to requesters or participants, MUST NOT appear in the portal or in any customer-facing transcript, and MUST NOT count as a public reply for SLA purposes. They MUST appear in the agent transcript export.

**Macros**

- **FR-018** (PRD FR-14): A macro MUST have a name, optional reply text, and an ordered list of actions. Supported actions: set status; set priority; add tags; assign (to the agent applying the macro or to a named agent); add the requester to a group; add an internal note. Reply text MAY use the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`.
- **FR-019** (PRD FR-15): Any agent MUST be able to create, edit and delete macros. Macros are shared across the desk, and each shows who last edited it.
- **FR-020** (PRD FR-16): The "add requester to group" action MUST use the site's standard group picker. The picker excludes automatic groups and any group that grants staff privileges (see Assumptions).
- **FR-021** (PRD FR-17): A macro MUST be applicable from the composer, from an agent email command (`#macro`), through the ticket macro API, and by an SLA rule. All four paths MUST produce the same ticket changes, group memberships, tags and internal notes. Actions run in the listed order.
- **FR-022** (PRD §7.3): A macro MUST keep working after its creator has left the desk or the site; its actions run regardless of who wrote it.

**Linked files**

- **FR-023** (PRD FR-18): When a requester's or participant's email contains a link whose host is on the desk's trusted file hosts list, the desk MUST fetch the file (up to 250 MB), attach it to that reply, and keep the original link in the reply.
- **FR-024** (PRD FR-19): The shipped trusted file hosts MUST be: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`.
- **FR-025** (PRD FR-20): Desk leads MUST be able to add and remove trusted file hosts. A trusted host MAY resolve to a private network address (on-premises file servers); this allowance applies only to that desk's trusted hosts and does not change how the site fetches anything else.
- **FR-026** (PRD FR-21): When a fetch fails, an agent-only note MUST record the URL and the reason, and the desk MUST retry twice, 5 minutes and 30 minutes after the failure.
- **FR-027**: Files from links on untrusted hosts MUST NOT be fetched.

**Requester portal**

- **FR-028** (PRD FR-22): Entering an email address on the portal sign-in page MUST send a sign-in link only if that address is the requester or a participant on at least one ticket. The page MUST show the same confirmation in both cases. Each sign-in link MUST be single-use and valid for 30 minutes.
- **FR-029** (PRD FR-23): The portal ticket list MUST show the tickets where the signed-in person is the requester or a participant, newest first, 30 per page.
- **FR-030** (PRD FR-24): The portal ticket page MUST show public replies and attachments, current status and last update. The signed-in person MUST be able to post a reply (posted as them, with the same effect as an email reply) and mark the ticket solved.
- **FR-031** (PRD FR-25, §5.6): Every portal page MUST also be available in a machine-readable form that carries the same data, and the portal interface MUST be rendered from that data.
- **FR-032** (PRD §4, G3): The portal session MUST be separate from the forum session. Using the portal MUST NOT sign the visitor in to the forum, MUST NOT create a forum account, MUST NOT count the visitor as an active user, and MUST NOT show forum interface. The portal session lasts 30 days.
- **FR-033**: A portal request for a ticket the visitor is not on MUST return the same "not found" response as a ticket that does not exist.
- **FR-034**: Portal pages MUST show attachments and public replies and MUST NOT show internal notes, internal macro activity, or agent-only notes.

**Solving, transcript and satisfaction**

- **FR-035** (PRD FR-26, §5.7): When a ticket moves to Solved by any route, the requester and participants MUST each receive a "Your request SD-1042 has been solved" email with the transcript attached as `SD-1042-transcript.pdf`.
- **FR-036** (PRD §5.2, §5.7): There are two transcript variants from one shared layout. The agent export includes every public reply and every internal note, with authors and timestamps. The customer transcript attached to solved emails and participant emails includes public replies and attachments only, with authors and timestamps, and no internal notes. (See Assumptions: the PRD asks for one renderer but also requires that notes never reach customers.)
- **FR-037** (PRD FR-27): The solved email MUST include a one-click Good / Bad satisfaction rating with an optional comment. The most recent rating MUST be recorded on the ticket.
- **FR-038** (PRD §5.7): A reply from the requester within 14 days of the ticket being Solved MUST reopen the ticket to Open and add the reply to it. A reply after 14 days MUST open a new ticket linked to the old one.
- **FR-039** (PRD §11): A Solved ticket MUST move to Closed after the desk's auto-close period, default 14 days. A Closed ticket behaves as in FR-038 after 14 days.

**SLA and timeline**

- **FR-040** (PRD §8, §12): Each ticket MUST have an SLA due time derived from the desk's SLA policy. SLA rules MUST be evaluated every 10 minutes and can apply a macro (for example, "when Pending for 5 days, apply Auto-close").
- **FR-041** (PRD §12): Every status change, assignment, macro application and participant change MUST be recorded in the ticket timeline with its actor (the agent, the requester, or `system` for SLA rules and automatic actions).

**Access, API and rollout**

- **FR-042** (PRD §10): Access MUST follow the permissions matrix in the Access & Roles section below.
- **FR-043** (PRD §9.2): Ticket listing, ticket reading and updating, internal notes and macro application MUST be available through the site's API to agents and leads, with read and write access controlled by separate API permissions.
- **FR-044** (PRD §11, §12): The feature MUST be controlled by a site setting that is off by default, and MUST be available on Business and Enterprise hosted plans. Desk creation, and changes to agent or lead groups, MUST be recorded in the staff action log.
- **FR-045** (PRD §9.3): The desk MUST make no outbound requests except fetches of linked files from trusted hosts (FR-023). No outbound webhooks in v1.

### Access & Roles

| Action | Requester | Participant | Agent | Desk lead | Site admin |
|---|---|---|---|---|---|
| View ticket in portal | own tickets | tickets they are on | — | — | — |
| View ticket in Discourse | — | — | desk tickets | desk tickets | all |
| Reply | yes | yes | yes | yes | yes |
| Internal notes | — | — | yes | yes | yes |
| Status / priority / assign | mark solved | mark solved | yes | yes | yes |
| Add / remove participants | yes (CC or portal) | add by CC | yes | yes | yes |
| Create / edit / delete macros | — | — | yes | yes | yes |
| Apply macros | — | — | yes | yes | yes |
| Export transcript | — | — | yes | yes | yes |
| Desk settings (SLA, branding, prefix, trusted hosts, auto-close) | — | — | — | yes | yes |
| Create desk; choose agent and lead groups | — | — | — | — | yes |

### Key Entities

- **Desk**: A support desk built on one existing group with an incoming address. Holds the agent group, lead group, ticket prefix, numbering position, trusted file hosts, SLA policy, portal title and logo.
- **Ticket**: One customer conversation. Has a desk-unique reference, status, priority, assignee, requester, SLA due time, solved time and rating. It is the conversation itself, so it shares its message history, search and assignment with the group conversation it came from.
- **Participant**: A person other than the requester who is on a ticket's thread. Records how they were added (by CC, by sender address, by an agent, or through the portal).
- **Macro**: A named, shared reply template with optional reply text and an ordered list of actions. Records its last editor.
- **SLA rule**: A condition on a ticket (for example, "Pending for 5 days") that applies a macro automatically.
- **Portal sign-in link**: A single-use, 30-minute link sent to a requester or participant that starts a portal session.
- **Ticket event**: One timeline entry on a ticket (status, assignment, macro, participant or settings change), with actor and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the Northwind Robotics design partner, the share of customer replies that open a new conversation instead of joining the existing ticket falls from 23% to under 3%, measured over one month after beta.
- **SC-002**: Agents who use macros complete a solved ticket in a median of 4 actions (clicks or equivalent), down from 9, measured at Northwind and Kestrel.
- **SC-003**: Requesters can see the ticket reference in every email the desk sends for that ticket, in 100% of sampled emails.
- **SC-004**: During a release-day wave of 1,400 solved notices sent within one hour, 95% of portal page loads complete within 300 milliseconds.
- **SC-005**: In a test set of ticket conversations that include internal notes, 0 internal notes appear in any email sent to a requester or participant, in any portal page, or in any customer transcript.
- **SC-006**: A customer who has never had a forum account can request a sign-in link, follow it and see their ticket list within 2 minutes, with no forum account created and no forum session started.
- **SC-007**: An agent using only their email client can change a ticket's status, priority or assignee, and post an internal note, without opening Discourse, in a single email each.
- **SC-008**: The same macro applied from the composer, by an email command, through the API and by an SLA rule produces identical ticket changes in 100% of the test runs for each path.
- **SC-009**: At least 15% of solved notices receive a satisfaction response within 30 days of the solved email.
- **SC-010**: A 140 MB file linked from a trusted host is attached to its ticket within 10 minutes of the email arriving, when the host is reachable.
- **SC-011**: Converting 1,000 existing group-inbox conversations to tickets assigns references with no gaps or duplicates and sends zero customer emails.

## Assumptions

Decisions below were made without a clarification round (the spec was produced unattended). Each is a reasonable default that the team can change.

**Process and project context**

- No feature branch was created because no `before_specify` hook is registered in this repository; the spec lives in `specs/001-support-desk/` (sequential numbering, first feature).
- `.specify/memory/constitution.md` still contains unfilled template placeholders, so no project principles were applied as constraints. The Discourse `CLAUDE.md` rules (for example on implementation placement and ui-kit usage) are for the planning and implementation steps.
- This spec describes behaviour and product surfaces only. Table names, code structure, services and jobs named in the PRD's section 7-8 are left to the planning step.

**Resolutions of the PRD's open questions (section 13)**

- **Q1 ticket prefix editability**: Locked once the desk has any ticket. The PRD leaned "no"; this keeps every reference already in customers' emails matching. Leads can still change the prefix before the first ticket, which covers setup mistakes.
- **Q2 CSAT visibility**: Leads see per-agent CSAT results; agents see only a desk-wide aggregate. Individual agent CSAT is a management measure, and the dashboard in PRD §12 is a lead view.
- **Q3 Closed tickets in the portal**: Shown in the portal list by default with a "Closed" label, so the list remains a full history (G3). No filter is required for v1.
- **Q4 PDF vs HTML transcript**: PDF only in v1, as the PRD decided. HTML is out of scope.
- **Q5 business hours**: SLA runs 24/7 in v1. Per-desk business hours are out of scope for the beta.

**Conflicts and gaps found in the PRD**

- **Transcript content**: The PRD asks for one transcript renderer for both agent export (which includes internal notes) and the customer's solved-email attachment, but also requires that internal notes never reach a customer (G4, FR-13). This spec uses one shared layout with two content rules (FR-036): the customer variant omits notes.
- **Redirects and private addresses on linked-file fetches**: The PRD needs redirects followed (share links redirect to CDN hosts) and allows on-premises hosts that resolve to private addresses. This spec allows the private-address allowance only for the desk's own trusted hosts, and requires that a redirect target to a private address is refused unless its host is also on that desk's trusted list. Without this rule, a trusted host could redirect the fetch into the site's internal network. Security review is needed at the plan stage.
- **Group picker for "add requester to group"**: The PRD says the picker lists all site groups. Because any agent can create macros, an agent could otherwise grant a customer staff privileges. The picker therefore excludes automatic groups and any group that grants staff privileges. Desk leads and site admins remain free to manage group membership through the normal group tools.
- **Who may be an agent or lead**: The PRD defines agents and leads by group membership. This spec relies on existing group membership, so removing someone from the agent group removes their agent rights at once.

**Reply, reopen and close timing**

- A reply from the requester after Solved reopens the ticket only within 14 days (FR-038). The auto-close period defaults to 14 days after Solved (FR-039). A ticket that has been auto-closed follows the same rule as a ticket solved more than 14 days ago.
- A reopened ticket is not auto-closed in the same sweep that reopened it.
- Satisfaction rating: the latest rating from any recipient replaces an earlier one on the same ticket.

**Macros and commands**

- A macro applied from a composer or email posts its reply text as the agent applying it. A macro applied by an SLA rule posts it as the system user. Authorship differs by path; results do not (FR-021).
- A macro's reply text that uses an unknown placeholder is posted with that placeholder left as typed, and the agent sees a note listing the unknown placeholder.
- If two agents edit the same macro, the last save wins.
- Command lines are read only at the top of the agent's own text (FR-011). Quoted replies below a separator are ignored for command purposes.

**Identity and participants**

- Sender identity uses the same address lookup as the group inbox today (primary or secondary email). An existing account is used when one matches.
- A staged requester or participant is created the first time their address appears on a desk ticket, subject to the existing per-email limit.
- The desk's own addresses and the site's reply addresses are never participants.
- Removing a participant does not delete their earlier messages.

**Portal**

- A portal sign-in link works once, from any device, within 30 minutes. Requesting a new link invalidates nothing already used.
- A portal session lasts 30 days.
- The portal is available to anyone who has a ticket; the portal does not show a public list of desk tickets.

**Scope and rollout**

- v1 excludes live chat, phone, social channels, AI-drafted replies, a customer knowledge base, multi-brand desks, and billing or seat licensing (PRD non-goals).
- Feature off by default, hosted on Business and Enterprise (FR-044). Existing group inboxes are not converted automatically (FR-004).
- If the feature is switched off, existing tickets and conversations are kept, and inbound email follows the existing group-inbox path.
- Notifications to agents continue as they do today.

**Dependencies**

- The existing group inbox (incoming addresses, staged users, whispers, assignment, the existing per-email staged-user limit, and the group history log) is used unchanged, and this feature is built on it.
- Existing email delivery and the existing site transcript/PDF output capabilities are reused.
- Discourse AI features (AI drafts, triage) depend on this model but are not part of v1.
