# Feature Specification: Support Desk

**Feature Branch**: not created by this step
**Created**: 2026-12-24
**Status**: Draft
**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Support Desk: run customer support from a Discourse group inbox (PRD v1.3, approved for build)."

## Overview

Support Desk turns an existing Discourse group inbox into a help desk. Each customer email conversation becomes a **ticket** with a stable reference (for example `SD-1042`), a status, a priority, an assignee and a response clock. Agents work tickets inside Discourse or entirely from their email client, reuse **macros** for common replies and actions, and leave **internal notes** for each other. Requesters get a **portal** where they see their tickets without ever holding a forum account or appearing signed in on the forum.

Scope of this specification: the v1 behaviour described in the PRD (beta 1 Feb 2027, general availability 16 Mar 2027), delivered as an opt-in, bundled capability that is off by default.

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one is independently testable and delivers value on its own.
-->

### User Story 1 - A customer email becomes a referenced ticket (Priority: P1)

A customer emails the desk address. The conversation becomes one ticket with a reference. Every later message that carries the reference, or that continues the email thread, lands on the same ticket, even when the customer's mail client drops threading headers.

**Why this priority**: This is the foundation of the feature. Without a stable per-conversation ticket, nothing else (status, macros, portal, transcripts) has a unit to act on. It also fixes the largest measured pain: 23% of customer replies at the design partner Northwind currently open new conversations.

**Independent Test**: Send a new email to a desk address, confirm a ticket with the next reference exists in status New and priority Normal, confirm the acknowledgement subject carries the reference, then send replies with (a) intact threading headers, (b) no threading headers but the reference in the subject, and (c) a different subject with the reference in the body only. Confirm (a) and (b) join the ticket and (c) opens a new one.

**Acceptance Scenarios**:

1. **Given** a desk whose latest reference is `SD-1041`, **When** a new customer email arrives at the desk address, **Then** a ticket `SD-1042` is created in status New with priority Normal, and the acknowledgement subject reads `[SD-1042] <original subject>`.
2. **Given** ticket `SD-1042` exists, **When** a customer replies with broken threading headers but a subject containing `Re: [SD-1042] Firmware update fails`, **Then** the reply is added to `SD-1042` and no new ticket is created.
3. **Given** ticket `SD-1042` exists, **When** a reply has a subject of `sd 1042 - still broken` or `SD 1042 still broken` (any letter case, with or without brackets), **Then** the reply is added to `SD-1042`.
4. **Given** ticket `SD-1042` exists, **When** a reply's threading headers match a message the desk sent or received for `SD-1042` but its subject has no reference, **Then** the reply is added to `SD-1042`.
5. **Given** a desk has the group setting "allow unknown sender replies" turned off, **When** a reply with a valid subject reference arrives from a sender not otherwise known to the group, **Then** the reply is still added to the referenced ticket.
6. **Given** a desk with tickets `SD-1042` and `SD-1043`, **When** a reply's subject names `SD-9999` (a reference that does not exist on this desk), **Then** a new ticket is opened and the unknown reference is not treated as a match.

---

### User Story 2 - Agents handle a ticket end-to-end in Discourse (Priority: P1)

An agent opens a ticket, replies to the requester, writes an internal note that the requester never sees, changes status, priority and assignee, manages participants, and exports the full case as a PDF for engineering, legal or a partner.

**Why this priority**: This is the core agent workflow. Without it the feature has no operator-facing value.

**Independent Test**: As an agent, open a ticket created by email, post a reply, post an internal note, change status to Pending and assign it to self, then export the transcript. Confirm the reply reaches the requester, the note reaches only agent and lead members, and the export contains both.

**Acceptance Scenarios**:

1. **Given** a ticket with a requester, **When** an agent posts a reply, **Then** the requester and participants receive it by email and it appears on the ticket in the portal.
2. **Given** a ticket, **When** an agent posts an internal note, **Then** only members of the desk's agent and lead groups and site admins can read it, and it is absent from the requester's emails, the portal and any participant email.
3. **Given** a ticket, **When** an agent changes status, priority or assignee, **Then** the change is visible in the ticket's timeline with the agent as actor and the change is applied immediately.
4. **Given** a ticket, **When** an agent exports the transcript, **Then** a PDF is produced containing every public reply and every internal note, each with its author and timestamp, and any attachments are listed.
5. **Given** a ticket sidebar, **When** an agent views it, **Then** status, priority, assignee, response due time, requester, participants, tags and linked files are shown.

---

### User Story 3 - Agents work tickets from their email client (Priority: P1)

An agent on a phone replies to a ticket notification (or forwards a customer email back to the desk). The reply is recorded as that agent's work on the ticket, not as a new external participant, and one-line commands at the top of the email change the ticket.

**Why this priority**: About a third of agent replies at the design partners are sent from Outlook on a phone, and the desk lead at Tallis stated that `#status solved` from Outlook is "the whole feature" for mobile approvers.

**Independent Test**: From an agent's mail account, reply to a ticket notification with `#status solved` and `#priority urgent` on the first two lines, followed by reply text. Confirm the reply is posted under the agent's name, the status and priority change, the commands are not visible in the posted text, and the sender is not listed as a participant.

**Acceptance Scenarios**:

1. **Given** an agent in the desk's agent group, **When** they reply by email to any desk email for a ticket, **Then** the reply is posted under their name, the ticket's response clock treats it as an agent response, and they are not added as a participant.
2. **Given** an agent's email starting with `#note` on the first line, **When** it arrives, **Then** the whole email is stored as an internal note and nothing is emailed to requesters or participants.
3. **Given** an agent's email whose leading lines are `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username` or `#assign me`, **When** it arrives, **Then** each command is applied as that agent, and the command lines are removed from the posted text.
4. **Given** an agent's email with `#macro <macro name>`, **When** it arrives, **Then** the macro's reply text and actions are applied exactly as if the agent had applied it from the composer (see User Story 5).
5. **Given** an agent's email containing an unknown command (for example `#close`), **When** it arrives, **Then** the command is ignored, the rest of the email is processed, and an agent-only note lists the unknown command.
6. **Given** a non-agent sender's email whose first line is `#status solved`, **When** it arrives, **Then** the line is posted as ordinary text and changes nothing.

---

### User Story 4 - Requesters see their tickets in a portal without a forum account (Priority: P2)

A customer who has only ever emailed the desk signs in to a portal with a one-time link sent to their email, sees their tickets and their history, replies, and marks tickets solved. They never receive a forum session and never appear signed in on the forum.

**Why this priority**: The second-most-requested capability (94 tickets in the last two quarters) and the answer to "did you get my email?". It is P2 because agents can run the desk without it, though the feature is weaker without it.

**Independent Test**: Using an address that has a ticket, request a sign-in link on the portal start page, follow it, confirm the ticket list shows the ticket, open it, reply, mark it solved. Confirm the forum shows no signed-in state in the same browser, and that the link cannot be used a second time.

**Acceptance Scenarios**:

1. **Given** an email address with at least one ticket, **When** it is entered on the portal start page, **Then** a sign-in link is emailed, valid for 30 minutes and usable once.
2. **Given** an email address with no tickets, **When** it is entered on the portal start page, **Then** the response is identical to the one for a known address and no email is sent.
3. **Given** a valid, unused sign-in link, **When** it is opened, **Then** a portal session is started that lasts 30 days, and the visitor is shown their ticket list.
4. **Given** a used or expired sign-in link, **When** it is opened, **Then** the visitor is asked to request a new link and no session is started.
5. **Given** an active portal session, **When** the requester visits any forum page, **Then** they are not shown as signed in, are not counted as an active user, and are shown no forum-only interface.
6. **Given** a requester with tickets, **When** they open the list, **Then** tickets where they are requester or participant are shown newest first, 30 per page, with reference, subject, status and last update.
7. **Given** a requester viewing a ticket, **When** they reply, **Then** the reply is posted under their name exactly as an email reply would be, and it is delivered to agents and other participants.
8. **Given** a requester viewing a ticket, **When** they mark it solved, **Then** the ticket becomes Solved and the solved notification is sent as in User Story 7.
9. **Given** a participant (not the requester) of a ticket, **When** they open the portal, **Then** they see that ticket and can reply, but they cannot see tickets they are not on.
10. **Given** a visitor who is not signed in to the portal, **When** they request any ticket page or its data, **Then** access is refused and no ticket content is disclosed.

---

### User Story 5 - Macros apply the same reply and actions from every path (Priority: P2)

An agent applies a saved macro that inserts a reply and performs actions such as setting status, adding tags, or adding the requester to a group (for example "Grant beta access" adds the requester to `beta-testers`). The same macro produces the same result from the composer, from an email command, from the API and from an automatic SLA rule.

**Why this priority**: Macros are the largest measured productivity lever (target: median clicks per solved ticket from 9 to 4).

**Independent Test**: Create a macro that sets status Pending, adds tag `beta`, adds the requester to `beta-testers` and includes an internal note. Apply it once from the composer, once via `#macro`, once via the API and once via a rule. Confirm each result is identical and that the ticket timeline records each application.

**Acceptance Scenarios**:

1. **Given** a macro with reply text using `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, **When** it is applied, **Then** the placeholders are replaced with the ticket's values and the reply is posted for the applying agent.
2. **Given** a macro with an "add requester to group" action, **When** it is applied, **Then** the requester becomes a member of that group, the membership appears in the group's history, and any category that group unlocks becomes visible to them.
3. **Given** a macro whose actions include a status change and an assignment to "the applying agent", **When** it is applied via an SLA rule with no human actor, **Then** the status changes, and the assignment is made to the desk's default assignee (no assignment is made if none is configured), and nothing fails.
4. **Given** a macro, **When** it is applied from any of the four paths, **Then** the actions run in order and each action completes or is reported as failed in the ticket timeline; a failed action does not undo the actions before it.
5. **Given** a macro whose author has left the desk team, **When** it is applied by another agent, **Then** it still works identically.
6. **Given** a macro, **When** any agent edits it, **Then** the edit is saved and the macro shows who last edited it and when.
7. **Given** a macro, **When** an agent deletes it, **Then** it is removed from the library; any SLA rule that referenced it is disabled and the agent who deleted it is warned that the rule was disabled.
8. **Given** an "assign to a named agent" action, **When** the named user is not an agent or lead of the desk, **Then** the action is rejected at save time with a clear message.
9. **Given** the "add requester to group" action, **When** an agent configures it, **Then** the picker lists the site's groups as the standard group picker does.

---

### User Story 6 - Colleagues join the conversation without an agent's help (Priority: P2)

A customer replies and copies a colleague. The colleague is added to the ticket, receives a "you've been added" email containing the conversation so far, and from then on receives ticket emails and can see the ticket in the portal.

**Why this priority**: Removes an agent step for multi-person customers and supports partner ticketing bridges, a case raised by Fernhill and Northwind.

**Independent Test**: From a requester's account, reply with a CC to a new address. Confirm the address becomes a participant, receives one welcome email with the prior public replies, and can sign in to the portal to see the ticket. Then remove them and confirm they stop receiving emails and lose portal access.

**Acceptance Scenarios**:

1. **Given** an inbound email on a ticket with a `From`, `To` or `CC` address that is not the requester, a participant or an agent, **When** it is processed, **Then** that address is added as a participant (creating a staged user if needed).
2. **Given** a newly added participant, **When** they are added, **Then** they receive exactly one "You've been added to [SD-1042]" email with the public replies so far, oldest first, attachments as links, and a portal sign-in link.
3. **Given** desk addresses and the site's own reply addresses appear in `To` or `CC`, **When** the email is processed, **Then** they are not added as participants.
4. **Given** an email carries more new addresses than the site's per-email staged-user limit allows, **When** it is processed, **Then** only the allowed number are added and the rest are not added, and the email is still posted to the ticket.
5. **Given** a participant, **When** the requester or an agent removes them, **Then** they stop receiving ticket emails and lose access to the ticket in the portal, and the removal is recorded in the timeline.
6. **Given** an address that is the requester of the ticket, **When** it appears in CC, **Then** it is not added a second time.

---

### User Story 7 - Solving a ticket notifies the customer with a transcript (Priority: P3)

When a ticket is solved, the requester and participants receive a "solved" email with a PDF transcript for their records and a one-click satisfaction rating. A solved ticket reopens if the requester replies within 14 days; after that a reply opens a new, linked ticket.

**Why this priority**: Customer audit files (Tallis, Fernhill) and satisfaction measurement depend on it, but the desk is usable without it.

**Independent Test**: Solve a ticket with a public reply and an internal note. Confirm the solved email goes to the requester and participants with a transcript PDF containing the public reply and not the note. Rate the ticket Good with a comment and confirm it is recorded. Reply within 14 days and confirm the ticket reopens. Repeat after 14 days and confirm a new linked ticket opens.

**Acceptance Scenarios**:

1. **Given** a ticket moves to Solved by any path (agent, `#status solved`, macro, or requester in the portal), **When** the change is saved, **Then** the requester and participants receive one "Your request SD-1042 has been solved" email.
2. **Given** a solved email, **When** it is sent, **Then** it carries `SD-1042-transcript.pdf` containing every public reply with author and timestamp, and no internal notes.
3. **Given** a solved email, **When** the recipient uses the rating link and chooses Good or Bad with an optional comment, **Then** the rating is recorded on the ticket and the recipient sees a confirmation.
4. **Given** a solved ticket, **When** the requester replies within 14 days of it being solved, **Then** the ticket reopens to Open and the reply is posted there.
5. **Given** a solved ticket, **When** a reply arrives more than 14 days after it was solved, **Then** a new ticket is created, is linked to the old one, and the old ticket stays Solved.
6. **Given** a ticket left Solved for the configured auto-close period (default 14 days), **When** the period elapses, **Then** the ticket becomes Closed, and any later reply is handled as in scenario 5.
7. **Given** an agent exports a transcript (User Story 2), **When** it is generated, **Then** it uses the same layout as the customer's transcript and additionally includes internal notes.

---

### User Story 8 - Customers' big files are fetched and attached (Priority: P3)

A customer shares a log or crash dump by link. When the link points at a trusted file host, the desk downloads the file and attaches it to the ticket so agents and the requester can see it, while keeping the original link in the message.

**Why this priority**: Crash dumps (median 140 MB at Kestrel) are a real workflow, but the feature works without automatic fetching.

**Independent Test**: Send a reply with a link to a test file on a trusted host and another to an untrusted host. Confirm the trusted file appears as an attachment on the reply, the untrusted link is not fetched, and the original link remains in the text. Then make a download fail and confirm the agent-only note and two retries.

**Acceptance Scenarios**:

1. **Given** a requester or participant email with a link on a trusted host, **When** it is processed, **Then** the file is downloaded (following redirects), attached to that reply, and the original link is kept in the text.
2. **Given** a link on a host that is not trusted, **When** the email is processed, **Then** nothing is fetched.
3. **Given** a file larger than 250 MB, **When** it is downloaded, **Then** the download is stopped, nothing is attached, and an agent-only note records the URL and the reason.
4. **Given** a download that fails, **When** the failure occurs, **Then** an agent-only note records the URL and reason, and the desk retries at 5 minutes and 30 minutes after the failure, after which it gives up.
5. **Given** a lead has added an on-prem host to the trusted list, **When** a link on that host is processed, **Then** the file is fetched even though the host resolves to a private network address.
6. **Given** a trusted host responds with a redirect to a host that is not trusted and resolves to a private network address, **When** the download follows the redirect, **Then** the redirect is refused, the download fails, and an agent-only note records it.
7. **Given** an attached file, **When** it is shown, **Then** it is visible in the portal, the ticket view and emails like any other attachment, and it is owned by the sender of the email.

---

### User Story 9 - Leads set up and run the desk (Priority: P3)

A site admin creates a desk from an existing group with an incoming email address and picks the agent and lead groups. A lead configures the ticket prefix, response targets, portal title and logo, trusted file hosts and auto-close period. A lead can convert existing group-inbox conversations into tickets in bulk.

**Why this priority**: Required to launch the beta, but the one-time setup and conversion are not used day to day.

**Independent Test**: As an admin, create a desk from a group with an incoming address. As a lead, change the prefix on a new desk, add a trusted host, and set a response target. Convert three existing group-inbox conversations and confirm they receive references in creation order.

**Acceptance Scenarios**:

1. **Given** a site admin, **When** they create a desk from a group that has an incoming email address and select an agent group and a lead group, **Then** the desk is created with ticket prefix `SD` by default and the action is recorded in the staff action log.
2. **Given** a group without an incoming email address, **When** an admin tries to create a desk from it, **Then** creation is refused with a clear message.
3. **Given** a group already used by a desk, **When** an admin tries to create a second desk from it, **Then** creation is refused.
4. **Given** a desk lead, **When** they change a desk setting (prefix, response targets, portal title or logo, trusted hosts, auto-close period), **Then** the change is saved and recorded in the ticket timeline with kind `settings_changed`.
5. **Given** a non-lead agent, **When** they try to change a desk setting, **Then** the change is refused.
6. **Given** a set of existing group-inbox conversations, **When** a lead runs the conversion, **Then** each becomes a ticket with the next reference in order of creation, and running it again does not create duplicates.
7. **Given** an agent or lead group is changed on a desk, **When** the change is saved, **Then** it is recorded in the staff action log.
8. **Given** a desk whose ticket prefix is changed after tickets exist, **When** the change is requested, **Then** it is refused (see Assumptions).

---

### Edge Cases

- **Two inbound emails for the same new ticket arrive at the same moment**: each ticket receives a distinct reference; no reference is issued twice, and a reference is never reused after deletion.
- **Subject references a ticket on a different desk**: the reference only matches tickets on the desk that received the email.
- **Subject reference matches a ticket, but threading headers point to a different ticket**: the subject reference wins only when the headers do not match a ticket; header-matched tickets take precedence (see Assumptions).
- **Agent's email contains a command and is itself a forward from a customer**: the agent's command lines apply; the quoted customer text is posted as part of the reply, not parsed as commands.
- **Agent is also the requester of the same ticket**: the agent-group rule applies: the email is posted as the agent and the agent is not added as a participant.
- **Auto-reply or bounce arrives on a ticket**: it is recorded on the ticket but changes no status and creates no response-clock event.
- **Reply arrives on a Closed ticket**: handled like a reply to a Solved ticket older than 14 days (new linked ticket).
- **Macro with actions that all fail**: the reply text is still posted (if present), each failure is recorded in the timeline, and the agent is shown the failures.
- **Macro applied to a ticket whose requester is a real forum account**: the group add and status changes apply to that account; the portal sign-in still does not create a forum session.
- **Requester whose email already belongs to a real account**: the real account is the requester; the portal sign-in still does not sign that user in on the forum.
- **Large number of CCs on one email**: the per-email staged-user limit caps additions; the remainder are not added and the email is still processed.
- **Trusted file link is an expired or permission-denied share**: treated as a failed download and follows the retry rules.
- **Portal used during a burst of solved emails**: pages stay responsive; page content may be up to one minute stale (see Assumptions).
- **Requester has many tickets (more than 30)**: the list paginates and page navigation keeps newest-first order.
- **Ticket is converted from a group-inbox conversation that has no requester email**: conversion is refused for that conversation with a reason shown to the lead; other conversations still convert.
- **Desk is deleted or its group is removed**: ticket references are retained for audit; the portal no longer shows its tickets and inbound email reverts to ordinary group-inbox behaviour.
- **Macro "set status solved" triggered from an SLA rule**: the solved notification is sent as for any other solve.

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001**: A site admin MUST be able to create a desk from an existing group that has an incoming email address. A desk MUST record its agent group (the chosen group), a lead group, and a ticket prefix that defaults to `SD`.
- **FR-002**: A group MUST belong to at most one desk at a time.
- **FR-003**: Each desk MUST number its tickets sequentially. A reference is allocated when its ticket is created, is never reused, and is unique within the desk. Gaps are permitted.
- **FR-004**: The reference MUST appear in every email subject sent for the ticket in the form `[SD-1042]`, and in the portal, agent lists and search results.
- **FR-005**: A ticket MUST have a status (New, Open, Pending, On hold, Solved, Closed), a priority (Low, Normal, High, Urgent), an optional assignee (an agent or lead), a requester, zero or more participants, a response due time, and zero or more tags.
- **FR-006**: A new ticket MUST start in status New with priority Normal.
- **FR-007**: A lead MUST be able to convert existing group-inbox conversations of a desk into tickets in bulk. Converted tickets MUST receive references in creation order. Repeating the conversion MUST NOT create duplicates.
- **FR-008**: Every status, priority, assignment, macro application, participant change and settings change MUST be recorded in the ticket timeline with the actor (a person, or "system" for automatic rules).

**Inbound email routing**

- **FR-009**: The sender of every inbound email MUST be matched to a user by the same address lookup the group inbox uses today. An unknown sender MUST become a staged user.
- **FR-010**: An inbound email MUST be added to an existing ticket of the receiving desk when either (1) its threading headers match a message the desk sent or received for that ticket, or (2) its subject contains a reference of that desk. Matching is case-insensitive and accepts `SD-1042`, `SD 1042` and `[SD-1042]`, using the desk's prefix.
- **FR-011**: When both rules match different tickets, the header-matched ticket MUST win.
- **FR-012**: Subject-reference matching MUST work whether or not the group allows unknown sender replies. Desks MUST NOT require any change to group settings to route replies.
- **FR-013**: An inbound email that matches no ticket MUST open a new ticket.
- **FR-014**: Auto-replies and bounces (identified by the existing auto-submitted and auto-reply markers and existing bounce detection) MUST be recorded on the ticket and MUST NOT change its status or response clock.

**Agent email**

- **FR-015**: When the sender is a member of the desk's agent or lead group, the email MUST be posted as that agent: as a public reply, or as an internal note if the email starts with `#note`. The agent MUST NOT be added as a participant.
- **FR-016**: Command lines in an agent's email MUST be recognised only at the start of the email, one per line, before the reply text. Recognised commands are `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me`, and `#macro <macro name>`.
- **FR-017**: Recognised command lines MUST be removed from the posted text. Unknown commands MUST be ignored and listed in an agent-only note on the ticket.
- **FR-018**: Commands MUST be applied as the sending agent. `#assign` MUST accept only agents or leads of the desk.
- **FR-019**: When the sender is not an agent or lead, command lines MUST be posted as ordinary text and MUST NOT change the ticket.

**Participants**

- **FR-020**: Every address on an inbound email for a ticket (`From`, `To`, `CC`) that is not the requester, a participant, an agent, a desk address or one of the site's own reply addresses MUST be added as a participant, creating a staged user if needed.
- **FR-021**: The site's per-email staged-user limit MUST apply to participant additions. Addresses beyond the limit MUST NOT be added, and the email MUST still be posted.
- **FR-022**: A newly added participant MUST receive exactly one "You've been added to [SD-1042]" email containing the public replies so far (oldest first, attachments as links) and a portal sign-in link.
- **FR-023**: The requester or an agent or lead MUST be able to remove a participant. A removed participant MUST stop receiving ticket emails and MUST lose portal access to that ticket. The removal MUST be recorded in the timeline.

**Internal notes**

- **FR-024**: Internal notes MUST be visible only to members of the desk's agent and lead groups and to site admins.
- **FR-025**: The desk MUST add its agent and lead groups to the audience allowed to write whispers for that desk's tickets only. The site-wide whisper setting MUST NOT change.
- **FR-026**: Internal notes MUST NEVER be emailed to requesters or participants, MUST NEVER appear in the portal, MUST NEVER appear in customer-facing transcripts, and MUST NOT count as a public reply for response-time purposes.

**Macros and automation**

- **FR-027**: A macro MUST have a name, optional reply text, and an ordered list of actions. Supported actions: set status, set priority, add tags, assign (to the applying agent, to a named desk agent, or to the desk's default assignee when there is no human actor), add requester to group, and add internal note.
- **FR-028**: Reply text MUST support the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`. A placeholder with no value MUST render as empty text rather than an error.
- **FR-029**: Any agent or lead MUST be able to create, edit and delete macros. The macro library is shared across the desk, and each macro MUST show who last edited it and when.
- **FR-030**: The "add requester to group" action MUST use the standard group picker and list the site's groups. Adding a requester to a group MUST go through the standard group membership path so that membership history is recorded.
- **FR-031**: A macro MUST be applicable from the composer, from an email command (`#macro`), via the API, and by an automatic SLA rule. All four paths MUST produce the same reply, actions and timeline entries.
- **FR-032**: Macro actions MUST run in order with the desk's system authority, not the applying person's authority, so that a macro works when its author has left or when no human is involved.
- **FR-033**: A failed action MUST NOT undo earlier actions in the same macro. Each failure MUST be recorded in the timeline and shown to the agent who applied the macro, when there is one.
- **FR-034**: SLA rules MUST be able to apply a macro when a ticket has been in a given status for a given time (for example "Pending for 5 days"). Rules MUST be evaluated at least every 10 minutes.
- **FR-035**: Deleting a macro MUST disable any SLA rule that referenced it and warn the deleting agent.

**Linked files**

- **FR-036**: When a requester or participant email contains a link whose host exactly matches (case-insensitively) one of the desk's trusted file hosts, the desk MUST download the file, attach it to that reply as an upload, and keep the original link in the text. Only requester and participant emails are eligible; agent emails MUST NOT trigger downloads.
- **FR-037**: The shipped trusted hosts MUST be: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`.
- **FR-038**: Leads MUST be able to add and remove trusted file hosts. A trusted host MAY resolve to a private network address; that permission applies only to downloads from trusted hosts and MUST NOT change how any other part of the site fetches URLs.
- **FR-039**: Downloads MUST follow redirects. Every redirect target MUST be checked: a redirect target that is not itself a trusted host and that resolves to a private or otherwise internal address MUST be refused.
- **FR-040**: Downloads MUST stop and fail when the file exceeds 250 MB.
- **FR-041**: A failed download MUST add an agent-only note with the URL and the reason, and MUST be retried twice, at 5 minutes and 30 minutes after the failure.

**Requester portal**

- **FR-042**: The portal start page MUST accept an email address and MUST show the same confirmation whether or not that address has tickets. A sign-in link MUST be emailed only when the address has at least one ticket.
- **FR-043**: Sign-in links MUST be single-use and valid for 30 minutes. Requesting a new link MUST invalidate no existing session.
- **FR-044**: A successful sign-in MUST start a portal session that lasts 30 days. The portal session MUST be separate from the forum session: visiting the portal MUST NOT sign the visitor in to the forum, MUST NOT count them as an active user, and MUST NOT show forum-only interface.
- **FR-045**: This separation MUST hold even when the address belongs to a real forum account.
- **FR-046**: The portal MUST show, to the requester and to participants, only tickets where they are the requester or a participant. Portal users MUST NOT see internal notes, other customers' tickets, or agent-only notes.
- **FR-047**: The portal list MUST show tickets newest first, 30 per page, with page navigation, and each entry shows reference, subject, status and last update.
- **FR-048**: The portal ticket page MUST show public replies and attachments, the status, a reply box, and a "Mark as solved" action.
- **FR-049**: A requester or participant reply from the portal MUST be posted under their name and delivered exactly as an email reply would be.
- **FR-050**: Every portal page MUST also be available as data (the same address with `.json` appended), with the same access rules.
- **FR-051**: A portal user MUST be able to sign out, which ends their portal session.

**Solve, transcript and rating**

- **FR-052**: A ticket moving to Solved, by any path, MUST send the solved email once to the requester and participants.
- **FR-053**: The solved email MUST attach the transcript `[reference]-transcript.pdf` containing the ticket's public replies, oldest first, each with author and timestamp, and attachments listed. It MUST NOT contain internal notes.
- **FR-054**: The agent-facing "Export transcript" MUST produce a PDF with the same layout as the customer transcript, and MUST additionally include every internal note with its author and timestamp.
- **FR-055**: The solved email MUST include a one-click satisfaction rating (Good or Bad) with an optional comment. The most recent rating MUST be recorded on the ticket.
- **FR-056**: A reply to a Solved ticket within 14 days of it being solved MUST reopen the ticket to Open.
- **FR-057**: A reply to a Solved ticket more than 14 days after it was solved, or to a Closed ticket, MUST open a new ticket linked to the old one.
- **FR-058**: Solved tickets MUST move to Closed after a lead-configurable period, default 14 days, unless they are reopened first.

**Response clock and reporting**

- **FR-059**: Each ticket MUST have a response due time derived from the desk's response target. The target is measured from the requester's first message to the first public agent reply. Internal notes and automated messages MUST NOT satisfy it.
- **FR-060**: The desk MUST show agents a dashboard of tickets per status, response-target breaches, first-response time and CSAT. Per-agent CSAT MUST be visible only to leads and admins; agents see desk-level CSAT.

**Access control**

- **FR-061**: Agents and leads MUST see all tickets of their desk in Discourse. Site admins MUST be able to see all tickets.
- **FR-062**: Only agents, leads and site admins MUST be able to apply macros, add internal notes, change status, priority or assignee, and export transcripts. Requesters and participants may only mark a ticket solved.
- **FR-063**: Only leads and site admins MUST be able to change desk settings: response target, portal title and logo, ticket prefix, trusted file hosts and auto-close period.
- **FR-064**: Only site admins MUST be able to create desks and choose their agent and lead groups.

**API**

- **FR-065**: The desk MUST expose: list tickets for a desk, read and update a ticket by reference, apply a macro to a ticket, and add an internal note. Access MUST require agent or lead rights, and the API scopes MUST be `support_desk:read` for reads and `support_desk:write` for changes.
- **FR-066**: API actions MUST respect the same permission rules and produce the same timeline entries as the equivalent Discourse actions.

**Rollout and configuration**

- **FR-067**: The capability MUST be controlled by a site setting that defaults to off and is exposed to the client. It MUST be available on Business and Enterprise plans on hosted sites.
- **FR-068**: Enabling the capability MUST NOT change behaviour for any group that is not a desk.
- **FR-069**: Existing group-inbox conversations MUST NOT be converted automatically; conversion happens only when a lead runs it (FR-007).

**Performance and reliability**

- **FR-070**: Portal pages MUST remain responsive during release-day bursts (see SC-004 and SC-005).
- **FR-071**: Agent pages MUST NOT be slowed by portal traffic.
- **FR-072**: Inbound email processing MUST NOT lose messages if a ticket, macro, download or notification step fails. A failed step MUST be recorded and retried where this specification says so.

### Key Entities *(include if feature involves data)*

- **Desk**: A support queue built on one existing group. Holds the agent group, lead group, ticket prefix, response target, trusted file hosts, auto-close period, portal title and logo, and the next reference number.
- **Ticket**: One customer conversation. Has a reference, desk, status, priority, assignee, requester, participants, response due time, tags, solved time, and rating. It is the discussion thread that the group's conversation already is, plus these support fields.
- **Participant**: A person other than the requester who is on a ticket (colleague, partner bridge address). Records how they were added (from an email CC or From, by an agent, or via the portal) and when.
- **Macro**: A named, shared library entry with reply text and an ordered list of actions. Records its last editor.
- **SLA rule**: A desk-level condition (status held for a duration) that applies one macro automatically.
- **Portal sign-in link**: A single-use, 30-minute credential tied to one email identity.
- **Ticket event**: A timeline entry for a ticket with actor, kind, details and time. Used for history and audit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Replies that carry a ticket reference in the subject, or that continue an email thread, land on the correct ticket in at least 97% of cases in the design-partner beta. Duplicate-ticket rate falls from 23% to below 3% at the primary design partner.
- **SC-002**: The median number of agent actions (clicks and commands) to solve a ticket falls from 9 to 4 across the design partners.
- **SC-003**: An agent can complete the full cycle of reply, status change, and assignment from a phone mail client using email commands alone, in under 60 seconds, in usability testing with at least five agents.
- **SC-004**: During a burst of 1,400 solved emails within one hour, 95% of portal page loads complete in under 300 ms, measured at the desk's own servers.
- **SC-005**: During the same burst, agent-facing ticket pages show no measurable slowdown compared with a normal hour.
- **SC-006**: Zero internal notes appear in any customer-facing email, portal page or customer transcript in acceptance testing across all personas.
- **SC-007**: Zero forum sessions or forum active-user counts result from portal visits in acceptance testing.
- **SC-008**: Customer satisfaction responses are recorded on at least 15% of solved tickets.
- **SC-009**: A macro applied through each of its four paths produces identical replies, actions and timeline entries in acceptance testing.
- **SC-010**: Trusted-host attachments appear on the ticket within 10 minutes of the email for files up to 250 MB in at least 95% of cases.

## Assumptions

Decisions taken where the PRD left a choice open or where two PRD requirements conflict. Each is a reasonable default and can be revisited with the product owner.

- **Feature name and location**: This feature is "support-desk" (spec directory `001-support-desk`). It ships as a bundled capability off by default, as the PRD requires.
- **Open question 1 (ticket prefix after tickets exist)**: Decided: the prefix is locked once a desk has any ticket, because changing it would break references already quoted by customers. Leads may still change it before the first ticket.
- **Open question 2 (CSAT visibility)**: Decided: per-agent CSAT is visible to leads and admins; agents see desk-level CSAT only. This follows the PRD's "CSAT by agent" dashboard while avoiding individual scorekeeping by default.
- **Open question 3 (Closed in portal)**: Decided: Closed tickets appear in the portal list by default, labelled Closed, because customer history is the second-highest request. A filter is not included in v1.
- **Open question 4 (PDF vs HTML)**: Decided: PDF only in v1, as the PRD states. HTML is out of scope.
- **Open question 5 (business hours)**: Decided: response targets run on a 24/7 clock in the beta. Per-desk business hours are out of scope for v1.
- **Conflict: "same transcript" vs. "internal notes never sent to customers"**: The PRD asks that the customer and agent transcripts use the same renderer and also that internal notes never reach requesters. Decided: one renderer with two audiences. The customer version omits internal notes; the agent export includes them. Both share layout, so the customer and agent see the same public content.
- **Conflict: header match vs. subject reference**: Decided: when a header match and a subject reference point to different tickets, the header match wins (FR-011), since it reflects the actual thread.
- **Requester is an agent**: Decided: agent-group membership takes precedence (FR-015); the email is posted as the agent and the agent is not added as a participant.
- **Closed and old-solved replies**: Decided: a reply to a Closed ticket, or to a Solved ticket older than 14 days, opens a new ticket linked to the old one (FR-057). The 14-day reopen window and the 14-day default auto-close period are independent settings with the same default.
- **Participant cap**: Decided: the existing per-email staged-user limit is the only cap; no separate per-ticket cap is added in v1.
- **Participant removal**: Decided: removed participants are not re-added automatically by later emails they send. An explicit re-add is needed; the CC rule does not override a removal recorded by an agent.
- **Trusted-host matching**: Decided: exact host match only (no subdomain wildcards), as the PRD's list of hosts implies. Leads add subdomains explicitly.
- **Private-network downloads**: Decided: private-network access applies only to downloads that start at a trusted host. Redirects to private addresses are refused unless the redirect target is itself trusted. This prevents a trusted host from being used to reach internal services.
- **Retries of linked files**: Decided: retries are re-attempted from the original link and do not re-run ticket routing.
- **Portal session and sign-out**: Decided: sessions last 30 days and can be ended by sign-out. Portal sessions are not revoked when a requester's ticket is closed.
- **Portal freshness**: Decided: portal pages may be up to one minute out of date, which is acceptable for requesters and is what makes the burst target achievable (SC-004).
- **Response target values**: The PRD does not give default response or resolution targets. Decided: the default first-response target is 4 hours, with no default resolution target; leads set both per desk.
- **Rating**: Decided: one rating per solved episode; a later rating replaces an earlier one. Ratings given after a reopen are attributed to the ticket's most recent solve.
- **Macros referencing removed groups**: Decided: if a group referenced by a macro is later deleted, the action is marked failed and shown to agents; no other action is affected.
- **Assignment by a macro without a human actor**: Decided: "assign to applying agent" with no human actor falls back to the desk's default assignee, or leaves the ticket unassigned when none is set.
- **Unknown sender**: The PRD states an unknown sender "becomes a staged user", consistent with today's group inbox. No additional verification is required.
- **Self-hosted sites**: Decided: the plan restriction (Business and Enterprise) applies to hosted sites only, as the PRD states; self-hosted sites may enable the capability without a plan check.
- **Language**: Interface and emails are in English for v1; localization is out of scope.
- **Accessibility**: Portal and agent pages meet the same accessibility standard as the rest of the product; no separate audit is in scope.
- **Existing behaviour**: Group-inbox behaviour for groups that are not desks, including threading, staged users, whispers and assignment, is unchanged.
- **Dependencies**: Existing group incoming email, staged-user creation, group whispers, group assignment, group email notifications and group membership history already exist and are reused.
- **Proposed targets not in the PRD**: The 10-minute attachment target (SC-010), the 60-second mobile-cycle target (SC-003) and the 97% routing target (SC-001) are proposed here as acceptance thresholds for the beta; the product owner should confirm or adjust them.

## Out of Scope (v1)

- Live chat, phone or social channels.
- AI-drafted replies or triage (may follow on top of the ticket model).
- A customer-facing knowledge base.
- Multiple brands or domains per desk.
- Billing or seat-based licensing.
- Outbound webhooks (customers may use the workflow events the feature emits).
- Automatic conversion of existing group inboxes.
- HTML transcripts, business-hours response targets and portal localization.
