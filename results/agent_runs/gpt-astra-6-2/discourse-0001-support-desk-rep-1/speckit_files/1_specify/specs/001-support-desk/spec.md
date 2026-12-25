# Feature Specification: Support Desk

**Feature Branch**: Detached checkout (feature directory `001-support-desk`)

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Support Desk PRD v1.3. Customers email an existing Discourse group inbox and track their requests without a forum login. Agents work the same conversation from Discourse or their mailbox.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep a customer conversation together (Priority: P1)

A customer needs a reference they can quote to an agent, even when their mail client loses the reply headers.

**Why this priority**: At Northwind, agents manually reconcile duplicate conversations for 23% of customer replies.

**Independent Test**: Enable one desk, send a new request, then reply twice from the requester’s mailbox using different mail clients.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **when** a new customer emails it, **then** one New ticket appears at Normal priority and the acknowledgement includes its reference.
2. **Given** that ticket, **when** the customer replies first with intact headers and later with only the reference in the subject, **then** both replies appear on the original private conversation.
3. **Given** an existing group inbox, **when** a lead converts selected historical conversations, **then** each retains its history and gains one reference in creation order.

### User Story 2 - Work the ticket from a browser or mailbox (Priority: P1)

An agent can assign an urgent case, ask colleagues a private question and answer the customer from a phone.

**Why this priority**: About a third of agent replies at two design partners originate in mobile Outlook.

**Independent Test**: Use a seeded ticket and compare a browser agent’s reply and private note with an agent’s emailed equivalents.

**Acceptance Scenarios**:

1. **Given** an agent notification, **when** the agent replies with assignment and priority commands above their answer, **then** the sidebar reflects both changes, customers see the agent’s answer, and the public response counts toward the SLA.
2. **Given** a forwarded customer message identified by reference, **when** an authenticated agent sends a private note, **then** colleagues see it under that agent’s name and no customer receives its content or attachments.
3. **Given** a participant, **when** they send the same command lines, **then** the lines appear as ordinary reply text and cause no command actions.

### User Story 3 - Share a request and see its history (Priority: P1)

A requester brings in a colleague by CC. Both can follow the case through email or the portal.

**Why this priority**: Customers need confirmation and history without becoming forum members.

**Independent Test**: Start with two unrelated tickets, add a colleague to one, and compare portal lists, detail pages and email deliveries before and after removal.

**Acceptance Scenarios**:

1. **Given** a thread with public replies and private notes, **when** the requester CCs a new colleague, **then** the colleague receives one invitation with the public history and can sign in to see that ticket.
2. **Given** two customers visiting the same portal address in succession, **when** either loads a page or its JSON equivalent, **then** each sees only their own authorized content, including during a release-day burst.
3. **Given** a signed-in colleague, **when** the requester removes them, **then** further page, attachment and reply requests are denied for that ticket and subsequent ticket emails omit them.

### User Story 4 - Close the loop with a customer (Priority: P1)

A customer keeps a dated record when a ticket is solved and can report whether the answer helped.

**Why this priority**: Two partners require a customer-facing audit copy for solved cases.

**Independent Test**: Solve a seeded ticket containing one public reply and one internal note. Inspect the customer email, staff export, rating and subsequent reply.

**Acceptance Scenarios**:

1. **Given** an open ticket, **when** an agent, macro or portal participant marks it solved, **then** each current customer recipient receives the reference, a customer-visible PDF and a rating invitation.
2. **Given** the same ticket, **when** an agent exports it, **then** the PDF also includes the private discussion, with authors and timestamps.
3. **Given** a solved ticket, **when** the requester replies within its reopening window, **then** the same ticket reopens. After the window, the reply starts a linked ticket.

### User Story 5 - Apply a shared answer and its actions (Priority: P2)

An agent applies “Grant beta access” to send instructions, tag the ticket and enroll the requester in an approved group.

**Why this priority**: Repeating the same actions after every reply drives up handling time.

**Independent Test**: Apply the same macro to equivalent tickets from the composer, email, an integration and an elapsed-time rule.

**Acceptance Scenarios**:

1. **Given** a shared macro with approved actions, **when** applied through each channel, **then** the personalized reply and ordered effects match for equivalent inputs, with the actual trigger recorded.
2. **Given** the macro author has left the team, **when** an authorized colleague applies it, **then** it still works and shows its last editor.
3. **Given** a ticket that has been Pending for five days, **when** its configured rule is evaluated, **then** the macro runs once for that occurrence under the desk’s system identity.

### User Story 6 - Receive a large diagnostic file (Priority: P2)

A customer emails a link to a crash dump and sees the received copy alongside their reply.

**Why this priority**: Kestrel’s median dump is 140 MB. Access to a durable copy saves agents a separate download.

**Independent Test**: Submit a trusted share link, an approved on-premises link, an unlisted link and an oversized file.

**Acceptance Scenarios**:

1. **Given** a permitted destination, **when** retrieval succeeds within the size limit, **then** the original link and one attached copy appear on the public reply for agents and authorized customers.
2. **Given** a failed download, **when** the agent views the case, **then** they see the URL and reason privately. The original message remains available during retries.
3. **Given** an unlisted initial host, **when** a customer shares its link, **then** the link remains in the message without triggering a download.

### Edge Cases

- Concurrent arrivals receive distinct references. Reprocessing the same message or bulk-converting an existing ticket produces no duplicate ticket, invitation or attachment.
- A matching header takes precedence over a conflicting subject. Only the destination desk is searched. Ambiguous subject matches start a separate ticket.
- A ticket reference identifies a conversation. An unrelated sender quoting it opens a separate request without receiving existing history. Only authorized thread members can introduce new participants.
- A repeated address, the desk itself, a reply address and a desk staff member each receive zero participant invitations. Excess staged recipients beyond the existing per-message cap receive no history.
- Expired and previously used links cannot establish a session. A removed participant cannot regain ticket access by following an older portal link.
- Repeated saves of an already solved ticket generate no additional solved email. A new transition to Solved after reopening creates a fresh notification.

## Requirements *(mandatory)*

### Functional Requirements

The first 27 identifiers correspond to the approved PRD.

- **FR-001** A site admin can enable Support Desk and create one desk per existing group with an incoming address, select that group as its agent group, choose a lead group and set a prefix (default SD). Only admins create desks or change the designated groups.
- **FR-002** Each desk allocates increasing sequential numbers at creation and never reuses them. Display the stable reference in agent lists, search and portal views and in brackets in every ticket email subject.
- **FR-003** The private conversation is the ticket. Its sidebar shows requester, participants, linked files, SLA due time, tags, eligible agent assignee, priority (Low, Normal, High, Urgent) and status (New, Open, Pending, On hold, Solved, Closed). New tickets start New and Normal.
- **FR-004** Leads can bulk-convert existing group conversations on demand in original creation order. Enabling a desk alone converts none. Search, assignment, bookmarks and review continue to work on the original conversations.
- **FR-005** Match the sender’s From address against existing primary and secondary email addresses using group-inbox identity rules. Create a staged identity for an unknown customer. Privileged actions require verified sender identity and current desk membership.
- **FR-006** Match incoming replies first by In-Reply-To or References against sent or received ticket mail, then by desk reference in the subject, accepting bracketed, hyphenated and space-separated forms without case sensitivity. Authorized replies thread independently of the group’s unknown-sender setting. Unmatched mail opens a ticket.
- **FR-007** Agents and leads can respond under their own name from notifications or by forwarding a CC’d message to the desk. Their mail never makes them participants. Process command lines above the reply in order: `#note` makes the message internal, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign me` or `#assign @username`, and `#macro <name>`. Strip commands from posted staff text and list unknown commands in an agent-only note. Customer command lines remain literal text.
- **FR-008** Record detected auto-replies and bounces on the ticket. Neither changes status or executes commands.
- **FR-009** For authorized inbound customer mail, add new eligible From, To and CC addresses as participants, using existing accounts or staged users. Exclude requester, current participants, agents, leads, desk and site reply addresses. Honor the site’s maximum staged users per email.
- **FR-010** Send each newly added participant one “You've been added” email with reference, portal sign-in link and public conversation in chronological order, including accessible attachment links.
- **FR-011** Requesters can add and remove participants in the portal. Agents and leads can manage them in the sidebar. Participants can introduce colleagues by CC. Removal revokes future deliveries and access across ticket surfaces.
- **FR-012** Staff can post internal notes as whispers available to desk agents, leads and site admins. Membership in an unrelated group confers no access. Desk whisper permissions apply only to desk conversations.
- **FR-013** Exclude notes and their attachments from customer mail, invitations, portal content, customer transcripts and public-response SLA calculations.
- **FR-014** Each macro has a name, optional reply text supporting {{requester.name}}, {{ticket.reference}}, {{agent.name}} and {{ticket.subject}}, and ordered actions to set status or priority, add tags, assign self or a named agent, add the requester to a group, or add an internal note.
- **FR-015** Agents and leads can create, edit, delete and apply shared macros within their desk. Display the last editor and preserve macros after staff turnover.
- **FR-016** Group enrollment uses the site’s standard group picker. Only groups approved for desk enrollment may receive requesters through a macro. Record each successful enrollment in group history.
- **FR-017** Composer, agent email, authorized integration and SLA rules produce the same macro reply and ordered actions given equivalent inputs and authority. Attribute manual replies to the applying agent and unattended replies to the desk system author. Enforce enrollment permissions at application time on every path.
- **FR-018** Retrieve trusted links in requester or participant email up to and including 250 MB per file. Keep the original URL and attach the copy to that sender’s reply with the reply’s visibility.
- **FR-019** Initial trusted hosts are drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com.
- **FR-020** Leads and admins can add or remove exact hostnames per desk. Support approved on-premises servers such as files.northwind.lan and share.it.fernhill.ac.uk. Check the destination at every redirect and connection, permit safe public delivery redirects, and restrict private-network access to explicitly approved destinations for this desk.
- **FR-021** Record download failures privately with URL and reason. Retry at five and thirty minutes after initial failure, stopping after success or the second retry. Apply the same destination and size limits on retries.
- **FR-022** At /support, accept an email and return the same acknowledgement regardless of eligibility. Send a single-use sign-in link valid for 30 minutes only to an identity with ticket access. Redemption establishes a signed, portal-only session scoped to /support for 30 days. This grants no forum login, exposes no forum UI and does not count as forum activity.
- **FR-023** At /support/my list tickets where the visitor is requester or current participant, newest created first, 30 per page using the page parameter. Show reference, subject, status and last public update.
- **FR-024** At /support/my/:reference show public replies, attachments and status. Requester and current participants can reply under their own identities and mark the ticket solved.
- **FR-025** Each portal page has a corresponding .json representation. Both surfaces enforce identical, current ticket access, including when pages are served repeatedly to different visitors.
- **FR-026** Every transition to Solved sends the requester and each current participant a solved notification with a PDF named for the ticket (e.g., SD-1042-transcript.pdf). Staff may export a complete PDF. Both versions present authorized posts oldest first with authors, timestamps and attachments.
- **FR-027** Each solved email offers a one-click Good or Bad satisfaction rating and an optional comment, recorded against the ticket.
- **FR-028** Leads and admins configure SLA targets, elapsed-time macro rules, portal title and logo, prefix before first issue, trusted file hosts and auto-close interval (default 14 days). Evaluate eligible rules every ten minutes. Show first-response due time and breaches to staff. Public agent email and browser replies have the same SLA effect.
- **FR-029** A requester reply within the reopening window returns a solved ticket to Open. Once the window expires, auto-close the case and route later replies to a new ticket linked to the old one.
- **FR-030** Desk staff can list, read and update authorized tickets, apply macros and post notes through integrations. Enforce desk membership and separate read and write scopes. Site admins can operate across desks.
- **FR-031** Record status, assignment, macro applications and participant changes with ticket, time and responsible actor, including system-triggered actions. Record desk settings changes in desk history and desk creation and staff group changes in the site staff log. Publish ticket change events for existing workflows.
- **FR-032** Staff dashboards show tickets by status, breached SLAs, first-response time and satisfaction results within the viewer’s reporting permissions.
- **FR-033** Ship as the bundled discourse-support-desk plugin, disabled by default. Hosted availability is Business and Enterprise. Beta targets Northwind, Kestrel, Tallis and Fernhill on 1 February 2027, with general availability targeted for Discourse 3.7 on 16 March 2027.

### Key Entities

- **Desk** binds an incoming group address to its staff, reference sequence, branding, rules and file-host policy.
- **Ticket** identifies one private group conversation, its requester, lifecycle, ownership, linked cases and satisfaction feedback.
- **Participant membership** records who joined a ticket, how and when. It controls delivery and access to its public history.
- **Reply, internal note and linked file** belong to a conversation and carry an author, time and audience. A transcript captures the history visible to its intended recipient.
- **Macro and SLA rule** represent reusable desk actions and a time condition that can trigger them.
- **Portal sign-in link and session** represent temporary proof of mailbox control and subsequent portal access for one identity.
- **Desk and ticket events** supply the actor and timing needed for history, reporting and workflow triggers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At Northwind, fewer than 3% of customer replies incorrectly open a duplicate ticket, down from 23%.
- **SC-002** At Northwind and Kestrel, median clicks per solved ticket fall from nine to four or fewer, measured on comparable support cases.
- **SC-003** Portal response time stays below 300 ms at the 95th percentile for a release wave of 1,400 solved notifications producing 5,200 portal views over 20 minutes, including ticket lists and their data responses.
- **SC-004** More than 15% of solved tickets receiving a satisfaction invitation get a rating.
- **SC-005** In partner acceptance trials, an email-only agent can assign, prioritize, annotate, answer and solve a case entirely from their mailbox. A staged customer can review, reply to and solve their case with zero forum sign-ins.
- **SC-006** Across invitation, solved-mail, PDF, attachment and portal acceptance cases, customers receive zero internal notes and zero records from unrelated tickets, including under the SC-003 load.

## Assumptions

- Prefixes are unique across the site because customers use reference-only addresses in the portal. The default SD is offered when available. Issuing the first reference locks the prefix.
- Agents see their own CSAT and aggregate desk results. Leads and admins can compare individual agents. Closed tickets appear in the default portal list so the customer’s history is complete.
- SLA time runs 24/7 in v1. First response runs from receipt to the first public staff answer. A first answer moves New to Open unless the agent explicitly selects another status. Each desk chooses its targets.
- Reopening uses the configured solved-to-close interval, default 14 days. A reply at the exact deadline reopens the ticket. A current participant’s reply follows the same lifecycle as the requester’s.
- PDF is the v1 transcript format. “Same document” means the same format and public history. The explicit privacy promise requires that only the staff export include internal notes.
- Existing email verification and group mail delivery are dependencies. Header and subject matches locate tickets but never establish identity or grant access. New external correspondents gain history through an authorized invitation or CC.
- Site admins approve groups eligible for macro enrollment and private network destinations eligible for desk retrieval. A lead can configure those destinations for their own desk. Scheduled macros use the same delegated permissions. Self-assignment requires a human agent, so rules cannot select a macro requiring self-assignment.
- V1 covers email, the agent workspace, the requester portal and scoped integrations. Live chat, phone, social channels, AI drafting and triage, knowledge bases, multi-brand domains, licensing and outbound webhooks are outside scope. Linked-file retrieval is the only new outbound HTTP traffic.
