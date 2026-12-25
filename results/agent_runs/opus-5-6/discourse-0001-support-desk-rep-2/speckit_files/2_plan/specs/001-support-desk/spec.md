# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3, approved for build). Turn an existing group inbox into a lightweight help desk: ticket references, status, priority, assignee and SLA clock; agents working from Discourse or their mailbox; macros; internal notes; linked-file fetching; and a requester portal that needs no forum account. Ships as a bundled plugin, off by default."

**Terms used below**

- **Verified sender**: the site's trusted mail service positively confirmed that the email really came from the domain in its `From` address, or the email was sent to the unguessable reply address that the desk issued to that same person. An email with no confirmation either way is *unverified*. An email whose check *failed* is rejected, as group inboxes do today.
- **On the ticket**: the requester, a current participant, or an agent, desk lead or site admin with access to the desk.
- **Held message**: an inbound message stored on the ticket and visible only to agents until an agent approves or dismisses it.
- **Internal host**: a file host that resolves to a private (non-public) network address.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every customer email becomes a ticket with a reference (Priority: P1)

A customer emails the support address. The conversation becomes a ticket with a short reference, and the acknowledgement quotes it. Later replies land on the same ticket even when the mail client drops threading information.

**Why this priority**: Everything else depends on tickets existing. It also fixes the most expensive problem today: 23% of customer replies at Northwind open a duplicate conversation.

**Independent Test**: Create a desk from a group with an incoming address, email it, then reply without threading headers but with the reference in the subject. One ticket exists and holds both messages.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` whose last ticket is `SD-1041`, **When** a new customer emails the desk address, **Then** ticket `SD-1042` is created with status New and priority Normal, and the acknowledgement subject starts with `[SD-1042]`.
2. **Given** ticket `SD-1042`, **When** its requester replies without threading headers and with `sd 1042` in the subject, **Then** the reply is added to `SD-1042` and no new ticket is created, whatever the group's "allow unknown sender replies" setting is.
3. **Given** ticket `SD-1042`, **When** someone who is not on the ticket emails the desk with `SD-1042` in the subject, **Then** the message is held on `SD-1042` for an agent, and the sender does not become a participant and receives no ticket content or access.
4. **Given** a held message, **When** an agent approves it, **Then** it becomes a public reply and its sender becomes a participant.
5. **Given** ticket `SD-1042` in Pending, **When** an out-of-office reply arrives, **Then** it is recorded and the status stays Pending.
6. **Given** two emails arriving at the same moment, **When** both open tickets, **Then** each gets a different number.

---

### User Story 2 - Agents work a ticket in Discourse (Priority: P1)

An agent opens a ticket, sees its status, priority, assignee, SLA due time and people in a sidebar, replies to the customer, and discusses the case with colleagues in internal notes that customers never see.

**Why this priority**: Together with Story 1 this is the minimum usable help desk.

**Independent Test**: As an agent, reply, add an internal note, and change status, priority and assignee. Confirm that the customer received only the reply.

**Acceptance Scenarios**:

1. **Given** an open ticket, **When** an agent posts a reply, **Then** the requester and participants receive it by email with the reference in the subject.
2. **Given** an open ticket, **When** an agent posts an internal note, **Then** only the desk's agents, its leads and site admins can see it, and no email containing it goes to the requester or any participant.
3. **Given** a participant with a full forum account who can see whispers elsewhere on the site, **When** a note is posted on their ticket, **Then** they cannot see it on the forum, in the portal, in search, in notifications or by email.
4. **Given** a site where no group has whisper access, **When** a desk is created, **Then** agents and leads can use internal notes on that desk's tickets and whispering does not become available anywhere else.
5. **Given** a ticket with replies and notes, **When** an agent exports the transcript, **Then** they get a PDF with every public reply and every note, each note visibly labelled as internal.
6. **Given** a member of another desk's agent group, **When** they try to open this ticket, **Then** access is refused.

---

### User Story 3 - Requesters follow their tickets in the portal (Priority: P1)

A customer enters their email address, receives a sign-in link, and sees their tickets. They can read public replies, respond and mark a ticket solved, all without a forum account.

**Why this priority**: Customer history is the second most requested capability and a commitment to all four design partners.

**Independent Test**: As a customer known only by email, request a link, sign in, view the list and one ticket, reply, and mark it solved. The forum still treats the visitor as signed out.

**Acceptance Scenarios**:

1. **Given** an address with at least one ticket, **When** it is entered on the sign-in page, **Then** a single-use link valid for 30 minutes is emailed.
2. **Given** an address with no tickets, **When** it is entered, **Then** the page responds exactly as in scenario 1 and no email is sent.
3. **Given** a signed-in requester, **When** they open their list, **Then** they see only tickets where they are requester or participant, newest first, 30 per page.
4. **Given** two customers signed in to the portal, **When** both load the same portal address within seconds of each other, **Then** each sees only their own tickets.
5. **Given** a signed-in requester, **When** they request a ticket they are not on, **Then** they get the same "not found" response as for a reference that does not exist.
6. **Given** a signed-in requester, **When** they visit the forum, **Then** they are signed out there and are not counted as an active user.
7. **Given** a participant viewing a ticket, **When** they are removed from it, **Then** their next request for it is refused, even though their portal session is still valid.

---

### User Story 4 - Agents work tickets from their mailbox (Priority: P2)

An agent away from their desk replies to a ticket email from their phone. The reply appears under their name, and simple commands at the top set status, priority or assignee, add a note or apply a macro.

**Why this priority**: About a third of agent replies come from a phone, and it is Tallis's and Fernhill's main request. It builds on Stories 1 and 2.

**Independent Test**: From an agent's mailbox, reply to a notification with `#status solved` and a line of text. The ticket is solved, the text is posted under the agent's name and the command line is absent.

**Acceptance Scenarios**:

1. **Given** a verified email from an agent beginning `#status pending`, **When** it arrives, **Then** the remaining text is posted as the agent's reply, the status becomes Pending, and the SLA is affected as if they had replied in Discourse.
2. **Given** a verified agent email containing `#note` among its leading commands, **When** it arrives, **Then** the whole message becomes an internal note and nothing goes to the customer.
3. **Given** an email that carries an agent's `From` address but is unverified, **When** it arrives, **Then** no command runs, nothing is posted under the agent's name, nothing goes to the customer, the message is held, and the agent is told.
4. **Given** a customer email starting with `#status solved`, **When** it arrives, **Then** the line is posted as ordinary text and the status does not change because of it.
5. **Given** a verified agent email with an unknown command, **When** it arrives, **Then** the rest is processed normally and an internal note lists the unknown command.
6. **Given** a verified agent email whose quoted history contains command-like lines, **When** it arrives, **Then** only commands in the agent's own leading lines are applied.

---

### User Story 5 - Macros answer and act in one step (Priority: P2)

Agents build a shared library of macros that insert a reply and carry out follow-up actions, including granting the requester access to a group such as `beta-testers`. The result is the same from the composer, email, the API or an SLA rule.

**Why this priority**: It delivers the clicks-per-ticket goal (9 to 4) once tickets are in use.

**Independent Test**: An admin allows `beta-testers` for macro use. An agent creates "Grant beta access" and applies it by each of the four routes, with identical outcomes.

**Acceptance Scenarios**:

1. **Given** a macro with reply text, a status change and a tag, **When** an agent applies it, **Then** the filled-in reply is posted as the agent and all actions are carried out in order.
2. **Given** an admin has allowed `beta-testers` for the desk, **When** an agent applies a macro granting it, **Then** the requester joins the group, and both the ticket timeline and the group's history identify the macro and who applied it.
3. **Given** a group the admin has not allowed, **When** an agent creates or edits a macro to grant it by any route, including the API, **Then** saving is refused and the group is not offered in the picker.
4. **Given** an existing macro granting a group that is no longer allowed, **When** it is applied by any route, **Then** that action is refused, the other actions run, and an internal note explains what was skipped.
5. **Given** a macro whose author has left the agent group, **When** a current agent or an SLA rule applies it, **Then** it still works.
6. **Given** the rule "Pending for 5 days: apply Auto-close", **When** a ticket reaches that condition, **Then** the macro is applied once and recorded as triggered by that rule.

---

### User Story 6 - Colleagues are looped in by CC (Priority: P2)

A requester CCs a colleague. The colleague receives the conversation so far, gets later emails, and can view the ticket in the portal. The requester or an agent can remove them.

**Why this priority**: Fernhill relies on it, and it removes a routine agent task. It must not become a way for outsiders to obtain a conversation.

**Independent Test**: Reply as a verified requester with a new CC address. The colleague gets one "added" email with public replies only, and can open the ticket in the portal.

**Acceptance Scenarios**:

1. **Given** a verified email from the requester that CCs a new address, **When** it arrives, **Then** that address becomes a participant and receives one "You've been added" email with the public conversation, oldest first.
2. **Given** an unverified email in the requester's name that CCs a new address, **When** it arrives, **Then** the reply is recorded, but the address is only proposed to agents and receives nothing until an agent confirms it.
3. **Given** a CC list containing the desk address, an agent and the site's reply addresses, **When** the email arrives, **Then** none of them becomes a participant.
4. **Given** a ticket with internal notes, **When** a participant is added, **Then** the email contains neither the notes nor any sign that they exist.
5. **Given** a participant, **When** the requester or an agent removes them, **Then** they receive no further ticket emails and lose portal access to the ticket at once.

---

### User Story 7 - Solving a ticket sends a record and asks for a rating (Priority: P2)

When a ticket is solved, the requester and participants receive a "solved" email with a PDF transcript for their records and a satisfaction rating.

**Why this priority**: Tallis and Fernhill need the transcript for audit, and CSAT is a success metric.

**Independent Test**: Solve a ticket containing replies and notes. The attached transcript contains every public reply and none of the notes, and rating it records the score.

**Acceptance Scenarios**:

1. **Given** a ticket with public replies and internal notes, **When** it is solved by any route, **Then** each customer on it receives the solved email with `SD-1042-transcript.pdf` containing the public replies only.
2. **Given** a ticket solved 13 days ago, **When** the requester replies, **Then** it reopens.
3. **Given** a ticket solved 15 days ago, **When** the requester replies, **Then** a new ticket is created and linked to the old one.
4. **Given** a solved email, **When** a mail scanner opens its links automatically, **Then** no rating is recorded and no sign-in link is used up.
5. **Given** a rating link, **When** it is forwarded to someone else, **Then** it gives them no access to the ticket or the portal.

---

### User Story 8 - Shared files are fetched onto the ticket (Priority: P3)

A customer sends a link to a crash dump on a trusted file host. The desk downloads the file and attaches it, so agents need not follow the link and the customer can see it was received.

**Why this priority**: Valuable for hardware and IT desks, but the ticket is workable without it.

**Independent Test**: Email a link to a file on a trusted host. The file appears on the reply in Discourse and the portal, and the original link is still there.

**Acceptance Scenarios**:

1. **Given** a customer reply linking to a file on a trusted public host, **When** it is processed, **Then** the file is attached to that reply and the link is kept.
2. **Given** a lead adds `files.northwind.lan`, which is an internal host, **When** a site admin has not yet approved it, **Then** the settings page shows it as awaiting approval and nothing is fetched from it.
3. **Given** a site admin has approved that internal host for the desk, **When** a customer links to a file on it, **Then** the file is fetched like any other.
4. **Given** a link on a trusted host that redirects to an internal address not approved for the desk, **When** it is fetched, **Then** the download is refused.
5. **Given** a failing download, **When** the first attempt fails, **Then** an internal note gives the URL and reason, and it is retried 5 and 30 minutes later.
6. **Given** a link that leads to a web page rather than a file, **When** it is fetched, **Then** the page is not attached and the attempt is reported as failed.

---

### User Story 9 - Admins and leads set up and oversee a desk (Priority: P3)

A site admin creates a desk and picks its groups. Leads set SLA targets, branding and trusted hosts, convert existing conversations, and watch dashboards.

**Why this priority**: Creating a desk is a prerequisite delivered with Story 1. The remaining settings, conversion and reporting can follow.

**Independent Test**: Create a desk, change settings as a lead, convert a batch of conversations, and compare the dashboard with the known tickets.

**Acceptance Scenarios**:

1. **Given** a group with an incoming address, **When** an admin creates a desk from it with a lead group, **Then** the desk is active and the action is in the staff log.
2. **Given** a lead, **When** they try to change the agent or lead group, the groups macros may grant, or internal-host approval, **Then** they are refused.
3. **Given** 200 existing conversations in the group's inbox, **When** a lead converts them, **Then** they receive references in creation order and no customer is emailed.
4. **Given** the plugin is off, **When** anyone uses the site, **Then** group inboxes behave exactly as they do today and no support page is reachable.

### Edge Cases

**Inbound email**

- Headers point to one ticket and the subject to another: headers win.
- The subject has several references: the first one that exists on this desk is used. If none exists, a new ticket opens. `SD-10` never matches within `SD-1042` or `WSD-10`.
- Threading headers match, but the sender is not on the ticket: treated as a subject match from a stranger, that is, held. Message identifiers for site-generated mail are predictable and prove nothing.
- An agent emails the desk about something new: a ticket is created with the agent as requester, unless it is a forward of a customer's email (see FR-017).
- A held message carries links, CCs or attachments: no link is fetched and no address is added until approval.
- Two automatic systems reply to each other: automatic messages never trigger acknowledgements, participant additions or status changes.
- An email exceeds the staged-user cap: addresses beyond it are not added and an internal note says so.

**People and access**

- An agent leaves the agent group: desk access ends immediately, their assigned tickets become unassigned, and their past replies and macros remain.
- A requester with a real forum account: the portal shows only their tickets and never signs them in to the forum.
- A requester address is attached to a different account, or the account is suspended: existing portal sessions stop working.
- A removed participant emails the ticket again: the message is held.
- A sign-in link has expired or been used: the page offers to send a new one and reveals nothing about any ticket.

**Macros, solving and files**

- Customer names or subjects contain formatting, mentions, placeholders or command text: they are inserted as plain text and never interpreted.
- A macro is deleted while an SLA rule uses it: deletion is refused, naming the rule.
- A named assignee has left the agent group: the assign action is skipped and noted.
- A macro is submitted twice, or processing is retried: reply, actions and emails happen once.
- A transcript cannot be produced: the solved email goes out without it, an internal note tells agents, and the internal transcript is never substituted.
- A file is over 250 MB, of a disallowed type or refused for safety: it is reported without a retry, because retrying cannot help.
- A link's address resolves differently between checking and downloading: the address actually connected to is the one that must be permitted.

## Requirements *(mandatory)*

### Functional Requirements

#### Desks and tickets

- **FR-001**: Site admins MUST be able to create one desk per existing group that has an incoming email address, recording the agent group (that group), a lead group and a ticket prefix (default `SD`).
- **FR-002**: Ticket prefixes MUST be unique across the site, ignoring case, so that a reference identifies exactly one ticket. A prefix MUST NOT be changeable once the desk has a ticket.
- **FR-003**: Each desk MUST number tickets sequentially from 1. Numbers MUST be allocated once at creation, be unique under simultaneous arrivals, and never be reused.
- **FR-004**: The reference MUST appear as `[SD-1042]` in the subject of every email sent for the ticket, and in the portal and agent lists. Agents MUST be able to find a ticket by searching for its reference.
- **FR-005**: A ticket MUST carry status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (a current agent or lead, or nobody), requester, participants, SLA due time and tags.
- **FR-006**: A ticket MUST remain an ordinary group conversation, so that existing search, assignment, bookmarks and review continue to work on it.
- **FR-007**: The first public agent reply MUST move a New ticket to Open. A customer reply MUST move a Pending or On hold ticket to Open. Held and automatic messages MUST NOT change status.
- **FR-008**: Leads MUST be able to convert existing conversations from their own desk's group inbox to tickets in bulk, numbered in creation order. Conversion MUST skip existing tickets, send no email, and not immediately trigger SLA rules because of the conversation's past age.
- **FR-009**: Desk access MUST follow current membership of the agent and lead groups and MUST be checked on every view and action, through every route. One desk's agents and leads MUST have no access to another desk's tickets, macros, settings or reports unless they belong to that desk too.

#### Inbound email

- **FR-010**: The sender MUST be identified by matching the `From` address to a user's primary or secondary email, as group inboxes do today. An unknown sender becomes a staged user.
- **FR-011**: An email to a desk address MUST be matched to an existing ticket of that desk by (1) threading headers, then (2) a reference in the subject in any of the forms `[SD-1042]`, `SD-1042` or `SD 1042`, ignoring case. With no match it MUST open a new ticket. The group's "allow unknown sender replies" setting MUST NOT affect this.
- **FR-012**: A matched email from someone on the ticket MUST be added as their reply. A matched email from anyone else MUST be added as a held message. A header or subject match alone MUST NOT grant participation, disclose content or cause any ticket content to be sent.
- **FR-013**: Agents MUST be able to approve a held message (publishing it and adding its sender as a participant), publish it without adding the sender, move it to a new ticket, or dismiss it. Agents MUST be notified of held messages.
- **FR-014**: Emails whose sender check failed MUST be rejected as today. The absence of a check result MUST be treated as unverified, never as verified.
- **FR-015**: A verified email from a member of the desk's agent or lead group MUST be processed as that person working the ticket: posted under their name, with the same SLA effect as in Discourse, and without adding them as a participant.
- **FR-016**: An unverified email bearing an agent's or lead's address MUST NOT be posted under their name, run commands or reach customers. It MUST be held, and that agent MUST be informed at their registered address without the message being repeated to anyone else.
- **FR-017**: When a verified agent forwards a customer's email to the desk, the action MUST be attributed to the agent. The forwarded content's stated author MUST NOT be treated as a verified sender.
- **FR-018**: Commands MUST be recognised only in consecutive leading lines of a verified agent's own text, one per line: `#note`; `#status pending|on-hold|solved`; `#priority low|normal|high|urgent`; `#assign @username` or `#assign me`; `#macro <name>`. They MUST be subject to the same permissions as in Discourse and removed from the posted text.
- **FR-019**: Unknown or invalid commands MUST be ignored and listed in an internal note. If `#note` is present, the message MUST be internal regardless of other commands' validity or order.
- **FR-020**: Command-like lines from anyone who is not a verified agent MUST be treated as ordinary text.
- **FR-021**: Auto-replies and bounces MUST be recorded on the matching ticket, and MUST NOT change status, add participants, fetch files or trigger an automatic response.
- **FR-022**: Desk setup MUST tell admins when the site is not configured to verify inbound senders, and which capabilities are limited as a result.

#### Participants

- **FR-023**: Each `From`, `To` and `CC` address on a **verified** email from someone on the ticket MUST be added as a participant unless it is the requester, an existing participant, an agent or lead, a desk address or one of the site's reply addresses. The existing limit on staged users per email MUST apply.
- **FR-024**: Addresses on an unverified email or a held message MUST NOT be added or contacted automatically. They MUST be shown to agents, who can add them in one step.
- **FR-025**: A new participant MUST receive exactly one "You've been added to [SD-1042]" email containing public replies only, oldest first, with attachments as links, and their own portal sign-in link.
- **FR-026**: The requester and agents MUST be able to remove a participant, from the portal and the ticket sidebar respectively. Removal MUST immediately end their ticket emails and access, including to attachments.
- **FR-027**: The requester, participants and agents MUST be able to see who is currently on the ticket.

#### Internal notes

- **FR-028**: Internal notes MUST be visible only to the desk's current agents and leads, and site admins. This MUST hold on desk tickets even for people who can see whispers elsewhere on the site, and creating a desk MUST NOT change who can whisper elsewhere.
- **FR-029**: Notes, held messages and other agent-only entries MUST NOT reach requesters or participants through any channel, including reply, added and solved emails, quoted history, transcripts, portal pages and data, search, notifications, attachments, and counts or timestamps that reveal their existence.
- **FR-030**: Notes MUST NOT count as a public reply for SLA purposes.

#### Macros and SLA

- **FR-031**: Any agent of a desk MUST be able to create, edit, delete and apply its macros. A macro has a name unique in the desk, optional reply text and an ordered list of actions: set status, set priority, add tags, assign to the applying agent or a named agent, add requester to a group, add an internal note.
- **FR-032**: Reply text MUST support `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`. Substituted values MUST be treated as plain text.
- **FR-033**: Macros MUST be able to add a requester only to groups that a **site admin** has allowed for that desk. The list MUST be empty by default. It MUST NOT accept built-in automatic groups, groups that confer staff rights, or any desk's agent or lead group.
- **FR-034**: The allowed list MUST be enforced when a macro is saved and again when it is applied, on all four routes. The picker MUST show only allowed groups and MUST NOT reveal others.
- **FR-035**: Macros MUST NOT give whoever applies or edits them any power beyond an agent's ordinary desk permissions, apart from adding the requester to an allowed group. This includes limits on which tags may be used and who may be assigned.
- **FR-036**: A macro MUST give the same result from the composer, email, the API and an SLA rule, and MUST keep working after its author leaves. Where a rule applies it, replies MUST come from the desk's system identity, `{{agent.name}}` MUST show the desk's name, and "assign to the applying agent" MUST be skipped.
- **FR-037**: If one action fails or is refused, the others MUST still run and an internal note MUST say which did not. Repeated processing MUST NOT duplicate replies, actions or emails.
- **FR-038**: Each macro MUST show who last edited it. Creation, edits and deletion MUST be recorded with the person and what changed.
- **FR-039**: Leads MUST be able to set first-response and next-response targets per priority. The clock MUST run around the clock, pause in Pending and On hold, and stop in Solved and Closed.
- **FR-040**: Leads MUST be able to create SLA rules that apply a macro when a ticket has been in a given status for a given time. A rule MUST fire at most once per period in that status.

#### Linked files

- **FR-041**: When a reply from a requester or participant, by email or portal, links to a host on the desk's trusted list, the desk MUST download the file (up to 250 MB) and attach it to that reply, keeping the original link. Held messages MUST NOT trigger downloads until approved.
- **FR-042**: New desks MUST start with these trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`. Matching MUST be on the exact host name.
- **FR-043**: Leads MUST be able to add and remove trusted hosts. A host at an internal address MUST NOT be fetched from until a **site admin** approves that host for that desk. Approval MUST affect only that desk's linked-file downloads and MUST lapse if the host is removed.
- **FR-044**: Redirects MUST be followed to public hosts even if they are not on the list. Every address contacted, including each redirect, MUST be checked, and an internal address permitted only for an approved host. Loopback, link-local and cloud-metadata addresses, and any range the site has blocked, MUST be refused even for an approved host.
- **FR-045**: Fetched files MUST obey the site's allowed file types and be offered as downloads rather than displayed as web pages. A web page returned in place of a file MUST be treated as a failure.
- **FR-046**: The number of files fetched per message, and the volume per ticket and desk in a period, MUST be limited so that outside senders cannot exhaust storage or bandwidth. Default: 10 files per message.
- **FR-047**: A failed download MUST produce an internal note with the URL and a plain-language reason, and be retried after 5 and 30 minutes. The note MUST NOT include content returned by the remote server. Permanent refusals MUST NOT be retried.

#### Requester portal

- **FR-048**: The sign-in page MUST email a link if the address is on at least one ticket. The visible response, including its timing, MUST NOT reveal whether it is. Requests MUST be rate limited per address and per origin.
- **FR-049**: Sign-in links MUST be personal, single-use and valid for 30 minutes, and MUST be used up only by a deliberate action, not by a mail scanner opening them. They MUST appear only in emails sent to that one recipient.
- **FR-050**: Signing in MUST create a portal-only session of up to 30 days. It MUST NOT sign the person in to the forum, create a login, count them as active or grant any access beyond their tickets. People MUST be able to sign out, and sessions MUST end if the account is suspended, removed or merged.
- **FR-051**: The list MUST show the person's tickets (as requester or participant) with reference, subject, status and last public update, newest first, 30 per page. Closed tickets are included and labelled.
- **FR-052**: The ticket page MUST show public replies, attachments, status and people on the ticket, and let requesters and participants reply (as an email reply would) and mark it solved. The requester MUST also be able to add and remove participants.
- **FR-053**: Every portal page and its data form MUST check on each request that the person is currently on the ticket. A ticket they are not on MUST be indistinguishable from one that does not exist.
- **FR-054**: Personal portal pages and data MUST never be stored in, or served from, a cache shared between visitors. Only content identical for everybody, such as the sign-in page, may be shared. The load target in SC-006 MUST be met under this constraint.
- **FR-055**: Portal actions that change anything MUST NOT be triggerable by simply opening a link or by another website.
- **FR-056**: Opening a ticket attachment, including through a link in an email or transcript, MUST require current access to that ticket.

#### Solving, transcript and rating

- **FR-057**: Each move to Solved, by any route, MUST send one "Your request SD-1042 has been solved" email to each of the requester and participants, with the customer transcript attached.
- **FR-058**: There MUST be two forms of transcript sharing one layout. The **customer transcript**, attached to solved emails, MUST contain public replies only. The **internal transcript**, from Export transcript, MUST contain all replies and notes with notes labelled, and be available only to agents, leads and site admins. Both MUST show authors, timestamps and attachment names, oldest first.
- **FR-059**: Exporting a transcript MUST be recorded on the ticket timeline, and the export screen MUST warn that it contains internal notes.
- **FR-060**: A customer reply within 14 days of solving MUST reopen the ticket, even if it has since been Closed. Later replies MUST open a new ticket linked to the old one, without carrying over its participants.
- **FR-061**: Solved tickets MUST become Closed automatically after a number of days set by leads (default 14). Closing sends no email.
- **FR-062**: The solved email MUST offer Good and Bad ratings with an optional comment. The email link opens a page with the choice preselected, and one confirmation records it. The link MUST be personal, allow rating of that ticket only, and grant no other access. The latest rating per person counts.

#### API, oversight and rollout

- **FR-063**: Agents and leads MUST be able to list and read tickets, update them, apply macros and add notes through the API, with separate read and write key scopes. The API MUST enforce the same permissions as the user interface.
- **FR-064**: Changes to status, priority, assignee, participants, macros applied, held-message decisions and settings MUST be recorded with time and actor. For macros the record MUST name the person or SLA rule that triggered it, not just a system account.
- **FR-065**: Desk creation, changes to agent or lead groups, allowed macro groups and internal-host approvals MUST appear in the staff action log.
- **FR-066**: Dashboards MUST show tickets per status, SLA breaches, first-response time and CSAT. Leads see CSAT for every agent. Agents see the desk total and their own.
- **FR-067**: Leads MUST be able to change SLA targets and rules, the prefix (before the first ticket), portal title and logo, trusted hosts and the auto-close period. Only site admins may create desks, change their groups, allow macro groups or approve internal hosts.
- **FR-068**: The feature MUST be off by default. While off, existing group inbox behaviour MUST be unchanged. Existing inboxes MUST never be converted automatically.
- **FR-069**: Ticket events MUST be available to the site's existing workflow automation. The feature MUST NOT send webhooks or make outbound web requests other than linked-file downloads.

#### Permissions summary

| Action | Requester | Participant | Agent | Desk lead | Site admin |
|---|---|---|---|---|---|
| View ticket in portal | own | tickets they are on | only as a customer | only as a customer | only as a customer |
| View ticket in Discourse | — | — | desk tickets | desk tickets | all |
| Reply | ✓ | ✓ | ✓ | ✓ | ✓ |
| See and write internal notes; decide held messages | — | — | ✓ | ✓ | ✓ |
| Change status, priority, assignee | mark solved | mark solved | ✓ | ✓ | ✓ |
| Add participants | ✓ | by CC | ✓ | ✓ | ✓ |
| Remove participants | ✓ | — | ✓ | ✓ | ✓ |
| Create, edit, delete, apply macros | — | — | ✓ | ✓ | ✓ |
| Export internal transcript | — | — | ✓ | ✓ | ✓ |
| Desk settings, SLA rules, bulk conversion | — | — | — | ✓ | ✓ |
| Create desk, pick groups, allow macro groups, approve internal hosts | — | — | — | — | ✓ |

### Key Entities

- **Desk**: A help desk built on one group. Has an agent group, lead group, unique prefix, next ticket number, SLA targets, portal branding, trusted hosts, allowed macro groups and an auto-close period.
- **Ticket**: One customer conversation on one desk. Has a permanent number, status, priority, assignee, requester, SLA due time, solved time and optional link to an earlier ticket.
- **Participant**: A person other than the requester who is on a ticket, with how and when they were added.
- **Held message**: An inbound message awaiting an agent's decision, with its sender, the reason it was held and any proposed participants.
- **Internal note**: An agent-only entry on a ticket.
- **Macro**: A desk's shared reply text and ordered actions, with its last editor.
- **SLA rule**: A condition on status and time that applies a macro.
- **Trusted host**: A file host a desk may download from, with whether it is internal and who approved it.
- **Portal sign-in link and session**: Short-lived proof of control of an address, and the resulting portal-only access.
- **Rating**: A person's Good or Bad score for a ticket, with optional comment.
- **Ticket event**: A timeline record of what changed, when, and who or what caused it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At Northwind, fewer than 3% of customer replies open a duplicate ticket, down from 23%.
- **SC-002**: Median clicks per solved ticket fall from 9 to 4 at Northwind and Kestrel.
- **SC-003**: No internal note, held message or other agent-only content appears in any customer email, attachment, transcript or portal response, across tests of every customer-facing channel and in beta.
- **SC-004**: No portal visitor is shown another person's tickets, including when many people load the same addresses at the same time.
- **SC-005**: Quoting a ticket reference, or forging a customer's or agent's address, never yields ticket content, portal access, an executed command or a group membership in any abuse test.
- **SC-006**: 95% of portal pages load in under 300 ms while 1,400 tickets are solved in an hour and 5,200 portal pages are viewed in 20 minutes.
- **SC-007**: A customer who knows only their email address can reach their ticket list in under 2 minutes, excluding mail delivery time.
- **SC-008**: Agents can reply, change status, priority and assignee, add a note and apply a macro entirely from a phone mailbox, with no visit to the site.
- **SC-009**: All four ways of applying a macro produce identical ticket outcomes for every action type, apart from the SLA-rule differences stated in FR-036.
- **SC-010**: More than 15% of solved emails receive a rating.
- **SC-011**: With the feature off, existing group inbox behaviour is unchanged.

## Assumptions

### Where this specification departs from the PRD

The PRD's literal wording conflicts with its own goals, or would open a security gap, in the places below. Each was resolved without a stakeholder and should be **confirmed by the PM and eng lead before planning is final**.

| # | PRD | Decision here | Reason |
|---|---|---|---|
| D1 | §5.7, §7.6: the solved email uses the same transcript as Export, which includes internal notes | Two forms, one layout; customers get public replies only (FR-058) | The literal reading emails internal notes to customers, violating G4 and PRD FR-13 |
| D2 | §9.4: portal pages use the shared cache for logged-out pages | Personal pages are never shared-cached (FR-054) | That cache treats all logged-out visitors alike and does not distinguish portal sessions, so one customer could be served another's tickets |
| D3 | PRD FR-6, FR-9: any email quoting a reference joins the ticket, and its sender becomes a participant | Strangers' messages reach the right ticket but are held (FR-012, FR-013) | References are sequential and guessable; with PRD FR-10, anyone could email `SD-1042` and be sent the conversation |
| D4 | PRD FR-9: every CC is added automatically | Automatic only from verified email; otherwise one agent confirmation (FR-023, FR-024) | A forged `From` with an attacker in CC would otherwise disclose the conversation |
| D5 | PRD FR-5, FR-7: the `From` address alone identifies an agent | Agent authorship and commands need a verified sender (FR-015, FR-016) | `From` is easily forged; commands can change tickets and, through macros, grant group access |
| D6 | PRD FR-14 to FR-16, §7.3: any agent's macro can add to any site group, acting as the system | Site admins allow specific groups per desk (FR-033 to FR-035) | Otherwise any agent could grant membership of any private or privileged group. An admin list works on all four routes and survives authors leaving, which checking the author's or applier's own rights would not |
| D7 | PRD FR-20, §7.4: any host a lead adds is reachable even on the internal network | A site admin approves internal hosts per desk, once (FR-043, FR-044) | Leads are not site admins, and customers supply the URLs; together they could reach internal services. No site-wide setting needs editing |
| D8 | PRD FR-27: one-click rating | One click plus a confirmation on the page (FR-062) | Mail scanners open links and would record false ratings |

### Answers to the PRD's open questions

- **Prefix editing**: not allowed after the first ticket.
- **CSAT visibility**: leads see all agents; agents see the desk total and their own.
- **Closed tickets in the portal**: shown by default, labelled.
- **Transcript format**: PDF only in v1.
- **Business hours**: SLA runs 24/7 in v1.

### Other decisions

- Prefixes are unique per site because the portal and API identify tickets by reference alone. Fernhill's two desks therefore need different prefixes.
- Default SLA targets are unset; the clock starts once a lead sets them.
- Participants' replies reopen a solved ticket in the same way as the requester's. The 14-day reopen window is fixed and independent of the auto-close period.
- On conversion, the first non-agent author becomes the requester, other customers already on the conversation become participants, archived conversations become Closed and the rest become Open.
- The portal list combines all desks on the site. Desk branding applies on ticket pages, and the list uses the site's branding when a person has tickets on several desks.
- A person on a ticket who is also a site-wide whisperer is treated as a customer on that ticket unless they are an agent or lead of its desk, or a site admin.
- Allowed file types follow existing site settings, so admins must allow the crash-dump types they expect. The 250 MB limit applies to fetched files regardless of the ordinary attachment limit.
- Transcripts list attachments by name and do not embed them.
- Bridges such as ServiceNow become participants once added by a customer's verified email or approved once by an agent; later messages then thread automatically.
- Out of scope for v1: live chat, phone and social channels; AI drafting or triage; a customer knowledge base; multi-brand desks on separate domains; seat licensing; business hours; HTML transcripts; outbound webhooks.

### Dependencies and findings to carry into planning

Checked against the repository on 2026-12-25:

- The feature relies on existing group inboxes, staged users, inbound and outbound mail, assignment, tags and groups.
- Verifying senders depends on the site's trusted mail service being configured. It is **not configured by default**, in which case today's check accepts mail without confirming it. Design partners must have this configured before the beta, or agents must use the desk's personal reply addresses.
- Existing group mail delivery can send one message with everyone copied. Personal links (sign-in, rating) cannot be included in such a message.
- Existing inbound processing already adds `To`, `CC` and `BCC` recipients to conversations by itself. It must not bypass FR-023 and FR-024 on desk tickets.
- Whisper visibility today is one site-wide decision that does not consider the topic. Per-desk visibility (FR-028) needs a change to how that is decided, not just a setting.
- The PDF helper named in the PRD (`PrawnDocument`) and the PDF library behind it are **not present** in this repository, nor is the inbound mail hook the PRD names. Both need to be provided.
- Attachments are reachable by anyone holding their address under default site settings, so FR-056 needs explicit work.
- Default site settings allow only image file types as attachments.
- Timeline: beta with four design partners on 1 February 2027; general availability on 16 March 2027.
