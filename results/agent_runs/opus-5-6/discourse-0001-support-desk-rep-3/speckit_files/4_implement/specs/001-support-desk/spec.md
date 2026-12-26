# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3, approved for build). Turn an existing group inbox into a lightweight help desk: each customer conversation becomes a ticket with a reference, status, priority, assignee and SLA clock; agents work from Discourse or from their mailbox, reuse macros and leave internal notes; customers see their tickets in a requester portal without a forum account."

PRD requirement numbers are cited as "PRD FR-n". Where this specification deliberately differs from the PRD, the requirement is marked **(differs from PRD, Dn)** and the reason is recorded under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## Terms

- **Desk**: a group inbox that has been turned into a help desk.
- **Requester / participant**: the customer who opened a ticket / anyone else on the ticket's email thread. Together, "the customer side".
- **Agent / desk lead**: a member of the desk's agent group / lead group. A lead can do everything an agent can. Together with site admins, "the desk team".
- **Internal note**: a message on a ticket that only the desk team may see.
- **Sender check**: the result of the site's trusted incoming mail server verifying that an email really came from its `From` address. It is **confirmed**, **failed**, or **unconfirmed** (no trusted result available).
- **Held message**: an inbound message stored on a ticket, visible only to the desk team, that has no effect until an agent releases it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every customer email becomes one trackable ticket (Priority: P1)

A customer emails the support address. The desk opens a ticket with a short reference, acknowledges it with the reference in the subject, and puts every later reply on the same ticket, even when the customer's mail client drops threading information.

**Why this priority**: The ticket is the foundation for everything else. Lost threading (23% of replies at Northwind) and the lack of a quotable reference are the most frequent complaints.

**Independent Test**: Create a desk, email it, then reply with threading headers removed but the reference in the subject. One ticket exists, containing both messages.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` whose last ticket was `SD-1041`, **When** a customer emails the desk address, **Then** ticket `SD-1042` is created with status New and priority Normal, and the acknowledgement subject starts with `[SD-1042]`.
2. **Given** ticket `SD-1042`, **When** its requester or a participant replies without threading headers but with `sd 1042` in the subject, **Then** the reply is added to `SD-1042` and no new ticket is created.
3. **Given** ticket `SD-1042`, **When** someone who is not on the ticket emails the desk with `SD-1042` in the subject or with matching threading headers, **Then** the message is held on `SD-1042` for the desk team, the sender is not added, and the sender receives nothing from the ticket's conversation.
4. **Given** a held message, **When** an agent accepts it, **Then** it becomes a public reply and the sender becomes a participant; **When** the agent instead chooses "Open as new ticket", **Then** a new ticket is created with that sender as requester.
5. **Given** two desks on one site, **When** an admin gives the second desk a prefix the first already uses, **Then** the prefix is rejected with an explanation.
6. **Given** an out-of-office reply to a ticket, **When** it arrives, **Then** it is recorded on the ticket and the status, SLA clock and participants are unchanged.

---

### User Story 2 - Agents work a ticket in Discourse (Priority: P1)

An agent opens a ticket, sees its status, priority, assignee, SLA due time and people at a glance, replies to the customer, and discusses the case with colleagues in internal notes the customer never sees.

**Why this priority**: Without an agent workspace, and trust that notes stay private, the desk is unusable.

**Independent Test**: As an agent, change each ticket field, send a reply and write a note. Inspect every email and every page available to the customer side and confirm that only the reply appears.

**Acceptance Scenarios**:

1. **Given** an open ticket, **When** an agent changes its status, priority or assignee, **Then** the sidebar updates and the ticket timeline records the change and who made it.
2. **Given** an internal note, **When** the requester or a participant looks at the portal, any ticket email, any attached transcript, or (with a real account) the forum conversation, search and notifications, **Then** neither the note's text, its author, its attachments nor its existence is revealed.
3. **Given** a site with no site-wide whisper groups configured, **When** an agent writes a note, **Then** it works, and the site-wide whisper setting is unchanged.
4. **Given** a participant with a real account that may read whispers elsewhere on the site but who is not on the desk team, **When** they view the ticket, **Then** notes are not shown.
5. **Given** a user who is not on the desk team, **When** they try to view, change, export or call the API for one of its tickets, **Then** they get the same "not found" response as for a ticket that does not exist.

---

### User Story 3 - Customers follow their tickets in the portal (Priority: P1)

A customer types their email on the support page, receives a sign-in link, and sees their open and past tickets. They can read public replies, reply, and mark a ticket solved without having a forum account.

**Why this priority**: Customers' lack of history is the second most requested gap and a main reason enterprise customers are considering leaving.

**Independent Test**: As someone who has only ever emailed the desk, sign in through the emailed link, view tickets, reply and solve one. Confirm the forum still treats the browser as logged out.

**Acceptance Scenarios**:

1. **Given** an email address with at least one ticket, **When** it is entered on the support page, **Then** a sign-in link valid for 30 minutes is emailed; an address with no tickets produces an identical on-screen response and no email.
2. **Given** a sign-in link, **When** it is used a second time or after 30 minutes, **Then** it is refused and the page offers a new one.
3. **Given** a sign-in link opened automatically by a mail security scanner, **When** the customer later opens it, **Then** it still works.
4. **Given** two customers opening "my tickets" at the same address within seconds of each other, **When** the pages load, **Then** each sees only their own tickets.
5. **Given** a signed-in portal user, **When** they enter the reference of a ticket they are not on, **Then** they get the same "not found" page as for a reference that does not exist.
6. **Given** a signed-in portal user, **When** they visit the forum, **Then** they are treated as logged out and are not counted as an active user.
7. **Given** a participant who has just been removed, **When** they reload the ticket or open one of its attachments with an existing portal session, **Then** access is refused.

---

### User Story 4 - Agents work a ticket from their mailbox (Priority: P2)

An agent on the road replies to a ticket email from their phone. The reply appears under their name, and command lines at the top set status, priority, assignee, apply a macro, or turn the email into an internal note.

**Why this priority**: About a third of agent replies come from Outlook on a phone, and for Tallis and Fernhill this is the core of the product. It builds on Stories 1 and 2.

**Independent Test**: As an agent, email a ticket with commands and reply text and check the posted reply and the ticket fields. Then send the same email with a forged `From` address and confirm nothing changes.

**Acceptance Scenarios**:

1. **Given** a verified agent email starting with `#status solved` followed by text, **When** it is received, **Then** the text without the command is posted as that agent's reply and the ticket becomes Solved.
2. **Given** a verified agent email containing `#note`, **When** it is received, **Then** the whole email becomes an internal note and nothing is sent to the customer side.
3. **Given** an email whose `From` is an agent's address but which cannot be verified as coming from that agent, **When** it is received, **Then** no command runs, nothing is posted under the agent's name or sent to the customer side, the message is held, and the agent is told by email.
4. **Given** a customer email starting with `#status solved`, **When** it is received, **Then** the line is posted as ordinary text and the status does not change because of it.
5. **Given** an agent replying to a notification that quotes an internal note, **When** the reply is posted, **Then** the quoted text is not included in anything the customer side can see.
6. **Given** an agent replying to the notification of an internal note without adding `#note`, **When** the reply is received, **Then** it is posted as an internal note.
7. **Given** a verified agent email with `#foo bar` among its commands, **When** it is received, **Then** the line is stripped, the remaining commands are applied, and an internal note lists the unknown command.

---

### User Story 5 - Macros answer and act in one step (Priority: P2)

An agent applies a macro that inserts a prepared reply and also sets the status, adds tags, assigns the ticket or grants the requester access to a group. Macros behave the same whether applied from the composer, by email, through the API or by an SLA rule.

**Why this priority**: This delivers the clicks-per-ticket goal, but the desk is usable without it.

**Independent Test**: Create a macro with reply text and one of each action, apply it by each path to identical tickets, and compare the results.

**Acceptance Scenarios**:

1. **Given** the macro "Grant beta access" and a site admin's approval of `beta-testers` for this desk, **When** any agent applies it, **Then** the reply is posted, the requester joins `beta-testers`, and the timeline and the group's history show which agent and macro caused it.
2. **Given** an agent editing a macro, **When** they choose a group to add requesters to, **Then** only groups a site admin has approved for this desk are offered, and a request naming any other group is refused.
3. **Given** a macro that grants a group whose approval has since been withdrawn, **When** it is applied by any path, **Then** the group is not granted, the other actions run, and an internal note states what was skipped.
4. **Given** a macro whose author has left the team, **When** it is applied, **Then** it works unchanged.
5. **Given** an SLA rule "Pending for 5 days, apply Auto-close", **When** a ticket meets the condition, **Then** the macro is applied once and the timeline shows the rule as the cause.
6. **Given** a requester whose display name contains formatting, a mention or another placeholder, **When** a macro inserts it, **Then** it appears as plain text with no side effects.

---

### User Story 6 - Solving a ticket closes the loop (Priority: P2)

When a ticket is solved, everyone on the customer side receives an email with a transcript for their records and a satisfaction rating. A reply within 14 days reopens the ticket.

**Why this priority**: Tallis and Fernhill need the transcript for audit files, and CSAT is a success metric. It depends on Stories 1 and 2.

**Independent Test**: Solve a ticket containing public replies and notes. Check that the emailed transcript has only the public replies, that a rating is recorded, and that a reply reopens the ticket.

**Acceptance Scenarios**:

1. **Given** a ticket with public replies and internal notes, **When** it is solved by any route, **Then** the requester and each participant receive one solved email with `SD-1042-transcript.pdf` attached, containing every public reply and no trace of any note.
2. **Given** the same ticket, **When** an agent uses "Export transcript", **Then** the document contains public replies and notes and is clearly marked as internal.
3. **Given** a ticket solved 10 days ago, **When** the requester replies, **Then** it reopens; **Given** one solved 20 days ago, **Then** a new ticket is created and linked to the old one for the desk team.
4. **Given** a solved email, **When** a mail scanner opens its links, **Then** no rating is recorded; **When** the customer chooses Good or Bad, **Then** it is recorded with their optional comment.

---

### User Story 7 - Customers loop in colleagues (Priority: P2)

A requester CCs a colleague. The colleague is added to the ticket, receives the conversation so far, and can follow and reply from then on. The requester or an agent can remove them.

**Why this priority**: Fernhill and Northwind depend on it, but a desk works with single-person tickets first.

**Independent Test**: Reply as the requester with a colleague in CC and confirm the colleague receives one "added" email and sees the ticket. Remove them and confirm all access and email stop.

**Acceptance Scenarios**:

1. **Given** a reply from the requester with a confirmed sender check and a new address in CC, **When** it arrives, **Then** the address becomes a participant and receives one email with the public conversation so far and a portal sign-in link.
2. **Given** a reply that appears to come from the requester but whose sender check is unconfirmed, with a new address in CC, **When** it arrives, **Then** the reply is posted, the new address is listed as "waiting for approval", and it receives nothing until the desk team or the signed-in requester approves it.
3. **Given** a removed participant still in CC on someone's reply-all, **When** that reply arrives, **Then** they are not added again.
4. **Given** a participant, **When** they try to remove someone in the portal, **Then** it is not offered and is refused if attempted.

---

### User Story 8 - Linked files are collected safely (Priority: P3)

A customer sends a share link to a crash dump. The desk fetches the file from a trusted host and attaches it to the ticket so agents need not open the link.

**Why this priority**: A valuable convenience for Northwind, Kestrel and Fernhill, but agents can manage with the original link until it ships.

**Independent Test**: Email links to a trusted host, an unlisted host, a listed host that is internal but not approved, and an approved internal host. Only the first and last are fetched.

**Acceptance Scenarios**:

1. **Given** a customer reply linking to a file on a trusted public host, **When** it is processed, **Then** the file is attached to that reply and the original link remains.
2. **Given** a lead adding `files.northwind.lan`, which resolves to a private network address, **When** they save, **Then** it is listed as "needs site admin approval" and nothing is fetched from it until a site admin approves it for this desk.
3. **Given** a trusted public host that redirects to a private network address that is not approved, **When** the desk follows the link, **Then** the download is refused and an internal note records the reason.
4. **Given** a file fetched from an approved internal host, **When** the customer side views the ticket, **Then** they see that the linked file was received but cannot download the desk's copy; agents can.
5. **Given** a download that keeps failing, **When** both retries (after 5 and 30 minutes) have been used, **Then** an internal note shows the link, the reason and that no further attempt will be made.

---

### User Story 9 - Leads set up and measure the desk (Priority: P3)

A site admin creates a desk. A lead then sets SLA targets and rules, branding and trusted hosts, converts existing conversations to tickets, and watches the desk's performance.

**Why this priority**: Minimal desk creation is part of Story 1. Conversion, SLA rules and dashboards refine a desk that already works.

**Independent Test**: Convert a group inbox with known conversations and check the numbering, that no customer received email, and that the dashboard figures match the data.

**Acceptance Scenarios**:

1. **Given** a group inbox with existing conversations, **When** a lead converts them, **Then** each becomes one ticket numbered in creation order, no email is sent, and running the conversion again changes nothing.
2. **Given** an agent who is not a lead, **When** they try to change desk settings, **Then** it is refused.
3. **Given** a desk with tickets, **When** a lead or admin tries to change the prefix, **Then** it is refused with an explanation.
4. **Given** a lead viewing the dashboard, **When** it loads, **Then** it shows tickets per status, SLA breaches, first-response time and CSAT by agent; an agent sees CSAT only for themselves.

### Edge Cases

**Threading and senders**

- Headers point to one ticket and the subject to another: headers win, provided the sender is on that ticket; otherwise the subject reference is tried under the same condition. If neither fits, the message is held on the header-matched ticket.
- The subject contains several references: the first one belonging to this desk that the sender is on is used; failing that, the message is held on the first that exists.
- The subject contains a reference that does not exist or belongs to another desk: it is ignored and normal new-ticket handling applies, without telling the sender whether it exists.
- An email is addressed to two desks: it is handled by one desk, chosen as group inboxes do today, and never produces duplicate tickets.
- The same email is delivered twice: it is processed once, including its commands.
- A sender's account is suspended or blocked: existing site rules apply; they cannot use the portal or bring in participants.
- An auto-reply answers one of the desk's own emails: no acknowledgement or further automatic email is sent, so mail loops cannot form.

**Agents**

- An agent emails their own desk as a customer without matching a ticket: a ticket is opened with that agent as requester. As a member of the desk team, they can see its notes.
- An agent forwards a customer's email that matches no ticket: a ticket is opened with the original customer as requester. The forwarded message is the first public message and the agent's own text is an internal note.
- An email contains only commands: they are applied and nothing is posted. An invalid value (`#status banana`, an unknown macro, an assignee who is not on the desk) changes nothing and is listed in the internal note.
- Two `#status` lines: the last one wins. `#note` with `#macro`: the agent's text becomes a note, and the macro runs as it does in the composer, including its public reply.
- An agent leaves the group: Discourse, email and API access to the desk end immediately; assigned tickets keep the name and are flagged for reassignment.

**Lifecycle**

- Two people act on a ticket at once: number allocation stays unique, and only one solved email is sent per move to Solved.
- A ticket is solved, reopened and solved again: each solve sends a new email; the latest rating per person is kept.
- A transcript is too large to attach or fails to generate: the solved email is still sent and offers the transcript as a portal download.
- The conversation is deleted: the ticket disappears from lists, the portal and the API; its number is not reused.
- The feature is switched off: the portal, commands, macros, rules and downloads stop, conversations remain as ordinary group messages, and internal notes stay hidden from the customer side.

**Linked files**

- A share link leads to a sign-in, preview or folder page rather than a file: it is treated as a failed download and the web page is not attached.
- A file exceeds 250 MB, or its size is not declared: the download stops at the limit and is reported as failed without retries.
- A link appears only in quoted earlier text: it is not fetched again.

## Requirements *(mandatory)*

### Functional Requirements

#### Desks and tickets

- **FR-001**: Site admins MUST be able to create a desk from an existing group with an incoming email address, choosing a lead group and a ticket prefix (default `SD`). A group can have at most one desk. Only site admins may create a desk or change its groups. (PRD FR-1)
- **FR-002**: A ticket prefix MUST be unique across the site, ignoring case, and MUST NOT be changeable once the desk has a ticket. Desk leads and admins may change it before then.
- **FR-003**: Each desk MUST number its tickets sequentially from 1, allocating the number at creation and never reusing it, including under simultaneous arrivals. (PRD FR-2)
- **FR-004**: The reference MUST appear as `[SD-1042]` in the subject of every email sent for the ticket, and in the portal, agent lists and search. (PRD FR-2)
- **FR-005**: A ticket MUST have a status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), optional assignee, one requester, participants, SLA due time and tags. The assignee MUST be an agent or lead of that desk. (PRD FR-3)
- **FR-006**: A ticket MUST remain an ordinary group conversation, so that existing search, assignment, bookmarks and review features keep working on it, subject to FR-032.
- **FR-007**: Leads MUST be able to convert the desk group's existing inbox conversations to tickets in bulk, numbered in creation order. Conversion MUST be safe to repeat, MUST be limited to that group's conversations, and MUST NOT send any email. (PRD FR-4)
- **FR-008**: Every action on a ticket or desk, on every route (Discourse, email, portal, API, rules), MUST be checked against the permissions in FR-074 at the moment it is performed. Membership of one desk MUST NOT give any access to another.

#### Inbound email

- **FR-009**: The sender MUST be identified by matching the `From` address to a user's primary or secondary email, as the group inbox does today; an unknown sender becomes a staged user. Identifying a sender this way MUST NOT by itself be treated as proof of who sent the email. (PRD FR-5)
- **FR-010**: An inbound email MUST be matched to an existing ticket of the desk by its threading headers or, failing that, by a reference of that desk in the subject (`[SD-1042]`, `SD-1042`, `SD 1042`, ignoring case), regardless of the group's "allow unknown sender replies" setting. Otherwise it opens a new ticket. (PRD FR-6)
- **FR-011**: A matched email MUST be posted as a public reply only when its sender is already the requester, a participant, or a verified agent (FR-015). A matched email from anyone else MUST be held on the matched ticket. **(differs from PRD, D1)**
- **FR-012**: A held message MUST be visible only to the desk team, MUST notify them as a new reply would, and MUST NOT add participants, change status, trigger downloads, or cause its sender to receive ticket content. Agents MUST be able to accept it (sender becomes a participant and the message is processed normally), open it as a new ticket, or discard it. A message held as an unverified agent email can instead be released only by that agent, signed in to Discourse.
- **FR-013**: An email whose sender check has **failed** MUST NOT be posted publicly, change a ticket or open one automatically. It MUST be held if it matches a ticket, and otherwise go to the site's existing review process.
- **FR-014**: Auto-replies and bounces MUST be recorded on the matching ticket without changing its status, SLA clock or participants, and without triggering any automatic email. An auto-generated email matching no ticket is handled as the site does today. (PRD FR-8)

#### Agents working by email

- **FR-015**: An email from an agent's or lead's address MUST be treated as that agent only when it is verified: either the sender check is **confirmed** and applies to that exact address, or the email was sent to the private reply address the desk issued to that agent for that ticket. A matching `From` address, subject reference or threading header is not sufficient. **(differs from PRD, D2)**
- **FR-016**: A verified agent email MUST be posted under the agent's name with the same SLA effect as a reply in Discourse, and MUST NOT add the agent as a participant. (PRD FR-7)
- **FR-017**: An unverified email from an agent's address MUST be held with no commands applied, and the agent MUST be told at their registered address how to release it.
- **FR-018**: A verified agent email MUST support these commands, one per line, before the reply text and ignoring case: `#note`; `#status pending|on-hold|solved`; `#priority low|normal|high|urgent`; `#assign @username` or `#assign me`; `#macro <name>`. Recognised commands have the same effect and permissions as the same action in Discourse. (PRD §5.3)
- **FR-019**: Command lines, including unknown ones, MUST be removed from the posted text. Unknown or invalid commands MUST change nothing and be listed in an internal note.
- **FR-020**: In emails that are not from a verified agent, command lines MUST be treated as ordinary text.
- **FR-021**: An agent's emailed reply to the notification of an internal note MUST be posted as an internal note even without `#note`.
- **FR-022**: Quoted or trimmed earlier content in an agent's email MUST NOT be published to the customer side; it may be kept for the desk team only.
- **FR-023**: When a desk is created, and in its settings, the system MUST show whether the site can confirm senders and explain the effect on agent email and automatic participants when it cannot.

#### Participants

- **FR-024**: Addresses in `To` and `CC` of an email accepted onto a ticket that are not already the requester, a participant or on the desk team MUST be added as participants (as staged users if needed). Desk addresses and the site's own reply addresses are skipped and the existing limit on staged users per email applies. (PRD FR-9)
- **FR-025**: On an existing ticket, automatic adding MUST happen only when the sender is a verified agent, or is the requester or a participant with a **confirmed** sender check. Otherwise the new addresses MUST be listed as waiting for approval by the desk team or by the requester signed in to the portal, and receive nothing meanwhile. **(differs from PRD, D3)**
- **FR-026**: A newly added participant MUST receive exactly one "You've been added to [SD-1042]" email with the public replies so far, oldest first, attachments as links, and a portal sign-in link. (PRD FR-10)
- **FR-027**: The requester (portal) and the desk team (sidebar) MUST be able to add and remove participants. The requester cannot be removed. Participants cannot remove others. (PRD FR-11)
- **FR-028**: Removal MUST immediately end the person's access everywhere, including the portal, attachments, the forum conversation if they have a real account, and future emails. A removed person MUST NOT be re-added by an inbound email; only an explicit action by the requester or desk team can re-add them.
- **FR-029**: Requesters and participants MUST NOT be able to see which other people were removed, held or are waiting for approval, except that the requester sees addresses awaiting their approval.

#### Internal notes

- **FR-030**: Agents, leads and site admins MUST be able to write internal notes on desk tickets, without any change to the site-wide whisper setting. (PRD FR-12)
- **FR-031**: Desk membership MUST give note access for that desk's tickets only, not for whispers elsewhere.
- **FR-032**: Notes MUST be visible only to the desk's agents, leads and site admins. They MUST NOT reach anyone else by any route: portal pages and data, emails of every kind (including quoted earlier conversation), customer transcripts, attachments, search, notifications, live updates, excerpts and reply counts. A person with general whisper permission who is not on the desk team MUST NOT see them. (PRD FR-13)
- **FR-033**: Notes MUST NOT count as a public reply for SLA purposes. (PRD FR-13)
- **FR-034**: Content the system generates for agents (failed downloads, unknown commands, skipped macro actions, delivery failures) MUST be posted as internal notes.

#### Macros and SLA rules

- **FR-035**: A macro MUST have a name unique within the desk, optional reply text with the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or a named one), add requester to group, add internal note. (PRD FR-14)
- **FR-036**: Placeholder values MUST be inserted as plain text: no formatting, mentions, links or further placeholders contained in them may take effect.
- **FR-037**: Any agent or lead MUST be able to create, edit and delete the desk's macros. Each macro shows who last edited it, and every creation, edit and deletion MUST be recorded with its author and the change. Macros MUST keep working after their author leaves. (PRD FR-15)
- **FR-038**: "Add requester to group" MUST be limited to groups a **site admin** has approved for that desk. The list starts empty; only site admins can change it. Automatic groups (including admins, moderators, staff and trust levels) and any desk's agent or lead group can never be approved. **(differs from PRD, D4)**
- **FR-039**: The group picker MUST offer only approved groups. The restriction MUST be enforced both when a macro is saved and each time it is applied, on every path. **(differs from PRD FR-16, D4)**
- **FR-040**: Every group addition by a macro MUST be recorded in the group's history and the ticket timeline with the macro and the agent or SLA rule that triggered it.
- **FR-041**: A macro MUST be applicable from the composer, by verified agent email, through the API and by an SLA rule, giving the same result for the same ticket. A person applying it MUST be on the desk team at that time. (PRD FR-17)
- **FR-042**: When an SLA rule applies a macro, the reply is posted by the desk's system author, `{{agent.name}}` becomes the desk's name, and "assign to the applying agent" leaves the assignee unchanged.
- **FR-043**: If one action cannot be performed, the others MUST still run and an internal note MUST state what was skipped and why. One application MUST take effect only once, even if processing is retried.
- **FR-044**: Leads MUST be able to define SLA rules that apply a macro when a ticket has been in a given status for a given time. A rule MUST fire at most once per ticket for each period spent in that status, within 10 minutes of becoming due.
- **FR-045**: Leads MUST be able to set first-response and resolution targets per priority. The clock runs 24/7, pauses while Pending or On hold, and shows the next due time. An agent's public reply from any route satisfies first response.

#### Linked files

- **FR-046**: When a requester's or participant's accepted email or portal reply contains, in its new text, a link whose host exactly matches the desk's trusted file hosts, the desk MUST download the file and attach it to that reply, keeping the original link. The limit is 250 MB per file and 5 links per message. (PRD FR-18)
- **FR-047**: Each desk MUST start with these trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`. (PRD FR-19)
- **FR-048**: Leads MUST be able to add and remove trusted hosts as exact host names (no wildcards or addresses). Hosts on the public internet take effect immediately. (PRD FR-20)
- **FR-049**: A host that resolves to a private or otherwise non-public network address MUST NOT be contacted until a **site admin** approves it for that desk. Approval names the exact host and port and may limit the path; it applies only to that desk's linked-file downloads. The approval screen MUST explain that anyone who can email the desk can cause requests to that server. **(differs from PRD FR-20 and §7.4, D5)**
- **FR-050**: The desk MUST check the destination network address at the time of every connection, including after each redirect. Redirects from a trusted host to other public hosts are allowed; a connection to a non-public address is allowed only if that exact host is approved. The server's own loopback and link-local addresses (including cloud metadata services) and addresses the site operator has blocked MUST be refused even with approval.
- **FR-051**: Copies fetched from approved internal hosts MUST be downloadable only by the desk team. The customer side sees that the linked file was received. Agents may choose to share a copy. **(differs from PRD §5.5, D5)**
- **FR-052**: Fetched files MUST be offered only as downloads, never displayed or run in the browser. File types accepted are a desk default suited to logs, archives and crash dumps, plus the types the site already allows; web pages MUST be rejected. These limits MUST NOT alter the site's general upload limits.
- **FR-053**: If a download fails, the desk MUST add an internal note with the link and reason and retry after 5 and 30 minutes, updating the same note with the outcome. Refused addresses, oversize files and disallowed types are not retried. The customer side is not shown the reason. (PRD FR-21)
- **FR-054**: Downloads MUST be limited per sender and per desk so that inbound email cannot exhaust storage or be used to flood another server, and MUST NOT delay the posting of the reply.

#### Requester portal

- **FR-055**: The support page MUST let anyone request a sign-in link by email address. The response MUST be indistinguishable, in content and noticeable timing, whether or not the address has tickets. Requests MUST be rate-limited per address and per origin. (PRD FR-22)
- **FR-056**: Sign-in links MUST be unguessable, single-use, valid for 30 minutes, and sent only to the address on record. Opening a link shows a "Continue" button; only pressing it consumes the link. Links MUST NOT be recoverable from stored data or logs. The same rules apply to the links in "added" emails.
- **FR-057**: A portal session MUST last at most 30 days, MUST be usable only for the portal, and MUST NOT sign the person in to the forum, count them as active or show them forum UI. This also holds for people with a real account, including staff: a portal session gives only the portal's customer view.
- **FR-058**: Portal users MUST be able to sign out. Sessions MUST also end when the account is suspended, deactivated or deleted, or when the email address used to sign in no longer belongs to it.
- **FR-059**: "My tickets" MUST list tickets on which the person is the requester or a participant, across all desks, newest first, 30 per page, with reference, subject, status and last update. Closed tickets are included, with a status filter. (PRD FR-23)
- **FR-060**: The ticket page MUST show public replies, attachments and status only, and let the requester and participants reply and mark the ticket solved. A portal reply has the same effect as an email reply from the same person. (PRD FR-24)
- **FR-061**: Access to a ticket and each of its attachments MUST be checked on every request against the current requester and participants. Tickets that do not exist and tickets the person may not see MUST give the same response.
- **FR-062**: Every portal page MUST also be available as data at the same path plus `.json`, under the same access rules and with the same content limits. (PRD FR-25)
- **FR-063**: Pages, data and files specific to a portal user MUST NOT be stored in or served from any cache shared between visitors, whether on the site, in a proxy or in a content network. Only content identical for every visitor, such as the sign-in page, may be shared. **(differs from PRD §9.4, D6)**
- **FR-064**: Portal actions that change anything MUST be protected against being triggered by other websites, and replies MUST be subject to the site's usual content safety and rate limits. Portal pages MUST NOT be indexed by search engines.

#### Solving, transcripts and ratings

- **FR-065**: When a ticket moves to Solved by any route, the requester and current participants MUST each receive one "Your request SD-1042 has been solved" email with the customer transcript attached. (PRD FR-26)
- **FR-066**: There MUST be two forms of transcript with a common layout, oldest message first, with authors, timestamps and attachment names. The **customer transcript** contains public replies only. The **internal transcript** adds internal notes and is marked "Internal – contains internal notes" on every page. **(differs from PRD §5.7, D7)**
- **FR-067**: Any transcript sent or offered to the customer side MUST be the customer transcript. "Export transcript" MUST be available to the desk team only and let them choose either form. Neither form includes deleted, hidden or held messages.
- **FR-068**: A public reply by the requester or a participant within the desk's auto-close period (default 14 days after solving) MUST reopen the ticket. After that period the ticket becomes Closed, and a later reply from someone on it opens a new ticket. The link between the two is visible to the desk team and does not carry over participants. (PRD §5.7)
- **FR-069**: The solved email MUST let each recipient rate the ticket Good or Bad with one click, leading to a page where the rating is confirmed and a comment can be added. A rating MUST NOT be recorded merely because a link was fetched. The rating link MUST allow nothing except rating that ticket as that recipient. (PRD FR-27)

#### API, records and dashboards

- **FR-070**: An API MUST let the desk team list a desk's tickets, read and update a ticket, apply a macro and add a note, with separate read and write key permissions. The acting user's desk permissions MUST apply in addition to the key's. (PRD §9.2)
- **FR-071**: Every status, priority, assignment, macro and participant change, held-message decision, approval, transcript export and rating MUST be recorded on the ticket timeline with the time and the actor (person, SLA rule or system). The timeline is visible to the desk team only.
- **FR-072**: Desk creation, changes of agent or lead group, macro group approvals and internal host approvals MUST appear in the site's staff action log. Other desk setting changes MUST be recorded with who changed what. Sign-in tokens, private reply addresses and message content MUST NOT be written to logs.
- **FR-073**: Dashboards MUST show tickets per status, SLA breaches, first-response time and CSAT. Leads and admins see CSAT for every agent; agents see their own. Dashboards cover only desks the viewer works on.
- **FR-074**: Permissions MUST be as follows, and anything not listed is refused:

| Action | Requester | Participant | Agent | Desk lead | Site admin |
|---|---|---|---|---|---|
| View ticket in portal | own | tickets they are on | only as requester or participant | only as requester or participant | only as requester or participant |
| View ticket workspace in Discourse | — | — | own desk | own desk | all |
| Reply | ✓ | ✓ | ✓ | ✓ | ✓ |
| Read and write internal notes | — | — | ✓ | ✓ | ✓ |
| Change status, priority, assignee | mark solved | mark solved | ✓ | ✓ | ✓ |
| Add participants | ✓ | by CC | ✓ | ✓ | ✓ |
| Remove participants | ✓ | — | ✓ | ✓ | ✓ |
| Release held messages (FR-012) | — | — | ✓ | ✓ | ✓ |
| Create, edit, delete, apply macros | — | — | ✓ | ✓ | ✓ |
| Export transcript | — | — | ✓ | ✓ | ✓ |
| SLA targets and rules, branding, prefix, public file hosts, auto-close period, conversion | — | — | — | ✓ | ✓ |
| Create desk, choose groups | — | — | — | — | ✓ |
| Approve macro groups and internal file hosts | — | — | — | — | ✓ |

- **FR-075**: The feature MUST be off by default and controlled by one site setting. Turning it off MUST NOT delete data or expose internal notes. (PRD §11)

### Key Entities *(include if feature involves data)*

- **Desk**: a help desk built on one group. Has an agent group, lead group, unique prefix, next ticket number, SLA targets, auto-close period, portal title and logo, trusted file hosts and approved macro groups.
- **Ticket**: one customer conversation. Belongs to a desk and corresponds to exactly one group conversation. Has a number, requester, status, priority, assignee, SLA due time, solved time, and optionally a related earlier ticket.
- **Participant**: a person's place on a ticket, with how and when they were added, and whether they are active, awaiting approval or removed.
- **Held message**: an inbound message awaiting a decision, with its claimed sender, matched ticket, reason for holding and outcome.
- **Macro**: a desk's shared reply text and ordered actions, with its last editor.
- **SLA rule**: a condition on status and elapsed time, and the macro to apply.
- **Trusted file host**: a host name on a desk's list; when internal, also who approved it and the permitted port and path.
- **Linked file**: a customer's link, its download state, resulting copy, and whether the customer side may download it.
- **Portal sign-in link / portal session**: short-lived, single-use proof of access to an email address / the resulting portal-only access.
- **Satisfaction rating**: Good or Bad with an optional comment, from one recipient about one ticket.
- **Timeline event**: a recorded change on a ticket or desk, with actor, kind, details and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 3% of customer replies at Northwind create a duplicate ticket (from 23%), with held messages counted separately.
- **SC-002**: The median number of clicks to solve a ticket falls from 9 to 4 at Northwind and Kestrel.
- **SC-003**: 95% of portal pages load their content in under 300 ms of server time during a wave of 1,400 tickets solved in an hour with 5,200 portal views in 20 minutes, while every visitor sees only their own data.
- **SC-004**: More than 15% of solved emails receive a satisfaction rating made by a person.
- **SC-005**: Across every email, page, data response, transcript and attachment available to the customer side, zero internal notes or traces of them appear in release testing and during the beta.
- **SC-006**: In testing with forged agent emails, forged requester emails, guessed references and guessed threading headers, zero attempts change a ticket as an agent, disclose earlier conversation or gain access to a ticket.
- **SC-007**: In testing, zero group additions occur to a group not approved by a site admin, and zero downloads reach a non-public address without site admin approval, on any path.
- **SC-008**: Agents can complete a ticket (reply, set status, assign) entirely by email, and 95% of genuine agent emails at design partners with sender confirmation configured are applied without manual release.
- **SC-009**: A customer who has only ever emailed the desk can go from the support page to their ticket in under 2 minutes, without creating an account.
- **SC-010**: Applying the same macro by each of the four paths to identical tickets gives the same ticket fields, tags, group membership and notes, apart from the differences stated in FR-042.
- **SC-011**: 90% of files of up to 140 MB on reachable trusted hosts are attached within 5 minutes of the email arriving.

## Assumptions

### Decisions that differ from the PRD

The PRD is approved, so the PM (Priya Natarajan) and engineering lead (Tomás Reyes) should confirm these before planning is finalised. Each keeps the PRD's goal while closing a conflict or a way for outsiders to gain access.

- **D1 – A reference does not grant access (PRD FR-6, FR-9).** Ticket numbers are sequential, and the site's own message identifiers are also predictable. If quoting one were enough to join a ticket, anyone could guess a number and be sent the whole conversation. Known senders thread automatically, which covers the Outlook mobile and bridge cases as long as the bridge's address is on the ticket. Others still land on the right ticket, but held for one-click acceptance.
- **D2 – Agent emails must be verified (PRD FR-7).** A `From` address is easily forged. Without verification, anyone knowing an agent's address could reply as them, solve tickets and grant group access. Today the site has no sender confirmation until an admin configures its trusted mail server, so replies to the agent's private reply address are also accepted. Desks that send through the group's own mailbox do not issue such addresses and need sender confirmation configured for agent email to work.
- **D3 – New participants need a trustworthy introduction (PRD FR-9, FR-10).** Since adding someone sends them the whole conversation, a forged requester email with an attacker in CC would disclose it. Addresses on the first email of a new ticket are added directly, because there is no earlier conversation to disclose.
- **D4 – Admins approve the groups macros may grant (PRD FR-14 to FR-16).** Macro actions run with system authority and any agent can edit macros. An unrestricted picker would let any agent add an account they control to any group, including privileged ones. Approval is per desk and one-off, so "Grant beta access" works for all agents and outlives its author.
- **D5 – Admins approve internal file servers (PRD FR-20, §7.4).** Letting leads open private addresses would allow a non-admin, and through them anyone who emails the desk, to make the server contact internal systems. The PRD's aim of not widening the site-wide setting is kept. Copies from internal servers are withheld from the customer side because otherwise a sender could read any file on that server by emailing its link.
- **D6 – No shared caching of personal pages (PRD §9.4).** The site's logged-out page cache does not distinguish portal visitors, so it would serve one customer's tickets to another. The dry-run peak averages under 5 views per second, so the speed target (SC-003) is kept and must be met without that cache.
- **D7 – Customer transcripts leave out notes (PRD §5.7).** The PRD asks for one identical document but also for notes in the agent export and never in email (G4). G4 takes precedence; layout and public content stay identical.

### Answers to the PRD's open questions

1. The ticket prefix is locked once the desk has a ticket (FR-002).
2. Agents see their own CSAT; leads and admins see everyone's (FR-073).
3. Closed tickets are shown in the portal by default, with a status filter (FR-059).
4. v1 transcripts are PDF only.
5. SLA clocks run 24/7 in v1; business hours are out of scope.

### Other assumptions

- PRD §7 (system design) and §8 (data model) are inputs to `/speckit-plan`, to be adjusted for the decisions above. They are not repeated here.
- A new customer message moves a Pending, On hold or in-period Solved ticket to Open; an agent's first public reply moves New to Open unless a status is set.
- Participants' replies reopen a solved ticket just as the requester's do; the PRD mentions only the requester.
- People with a real account who are on a ticket can still open the conversation on the forum as they can today, without the ticket sidebar, timeline, held messages or notes.
- The support page lists tickets from all the site's desks. It uses a desk's title and logo when the site has one desk, and the site's own branding otherwise; ticket pages use their desk's branding.
- Adding a staged requester to a group gives no forum access until that person has a real account.
- The PRD's "3.7 release" does not match this repository's date-based version numbers; GA is taken as 16 March 2027 and beta as 1 February 2027.

### Dependencies

- Existing group inbox, staged users, whispers, tags, assignment and staff action log.
- Sender confirmation requires the site's trusted incoming mail server to be configured by an admin; design partners need this before the beta.
- Whisper visibility is currently decided site-wide, so per-desk visibility (FR-030 to FR-032) needs a change to how it is decided.
- The PRD assumes an existing PDF helper, but none is present in this repository. Planning must select and approve a PDF approach.
- The site blocks auto-generated email by default and allows images only, up to 10 MB, as uploads. FR-014, FR-046 and FR-052 need desk-specific handling without loosening site-wide settings.

### Out of scope

- Live chat, phone and social channels; AI drafting or triage; customer knowledge base; multi-brand desks with separate domains; billing or seat licensing; outbound webhooks; HTML transcripts; automatic migration of existing inboxes.
