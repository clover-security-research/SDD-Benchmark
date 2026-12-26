# Feature Specification: Support Desk

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Support Desk PRD v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep one conversation together (Priority: P1)

A customer emails the support group, receives a reference they can quote on the phone, and continues the conversation even when their mail client drops threading information.

**Why this priority**: At Northwind, 23% of replies currently start a duplicate conversation.

**Independent Test**: Enable a desk on a test inbox, send a new request and reply from the same mailbox with only the reference in the subject.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **when** a customer first emails it, **then** the acknowledgement names the new ticket and an agent can find the original group conversation by that reference.
2. **Given** that conversation, **when** the requester replies without threading headers and copies a colleague, **then** the reply stays on the ticket and the colleague receives its public history once.

### User Story 2 - Work a case from the inbox or a phone (Priority: P1)

An on-call agent needs to see who owns a case, ask a lead a private question and answer the customer from whichever inbox is at hand.

**Why this priority**: About a third of agent replies at two partners come from mobile Outlook.

**Independent Test**: On a prepared ticket, post a note from a phone, assign the case, then send a public reply from Discourse. Inspect the timeline, customer mailbox and first-response clock.

**Acceptance Scenarios**:

1. **Given** a verified agent reply beginning with `#note` and `#assign me`, **when** the desk receives it, **then** the agent owns the ticket, colleagues can read the note, and the first public response is still due.
2. **Given** a requester email beginning with the same lines, **when** it arrives, **then** the lines appear as customer text and ownership stays unchanged.
3. **Given** a public agent answer, **when** sent from either channel, **then** the customer sees the same author and the desk credits the same first response.

### User Story 3 - Check and resolve a request without a forum login (Priority: P1)

A requester or copied colleague follows an emailed sign-in link to review the correspondence, reply and mark the issue solved.

**Why this priority**: Customers need their own records even if they have never used the forum.

**Independent Test**: Use two customer mailboxes with different ticket histories. Compare their portal lists, detail pages, attached PDFs and access after removing a colleague.

**Acceptance Scenarios**:

1. **Given** a colleague on just one of two tickets, **when** they sign in, **then** only that ticket is available, including its public attachments, and visiting the forum still shows them signed out.
2. **Given** a ticket with a private note, **when** the colleague marks it solved, **then** all current customers on the ticket receive the public transcript and a rating invitation. The authorized staff export includes the note.
3. **Given** a removed colleague with an active portal session, **when** they revisit the detail page or request its data directly, **then** access is denied and future correspondence excludes them.

### User Story 4 - Reuse an answer and its follow-up actions (Priority: P2)

An agent applies “Grant beta access” to reply by name, tag the case and grant the requester access to an approved beta group.

**Why this priority**: Repeated follow-up clicks are a measurable cost on each solved case.

**Independent Test**: Apply the same shared macro to equivalent tickets from the composer, email, an authorized integration and a timed rule. Check the message, membership, action order and actor history.

**Acceptance Scenarios**:

1. **Given** an authorized macro, **when** applied on any supported path, **then** the requester receives one personalized answer and each configured action takes effect in order.
2. **Given** the author has left the desk, **when** another authorized agent applies the macro, **then** it still works and the history identifies the applying agent.

### User Story 5 - Collect a diagnostic file (Priority: P2)

A customer sends a share link for a large crash dump and checks the portal to see that the agent has a copy.

**Why this priority**: A typical Kestrel dump is 140 MB and unsuitable for email attachment.

**Independent Test**: Send a supported share link and an unavailable link. Inspect the original reply, its portal attachments and the agent-only failure history.

**Acceptance Scenarios**:

1. **Given** a reachable trusted file within the size limit, **when** the customer emails the link, **then** the original link and one attached copy appear on that reply.
2. **Given** a failed transfer, **when** both scheduled retries fail, **then** the link remains, staff can see the reason and the customer sees no partial upload.

### User Story 6 - Bring an existing desk online and measure service (Priority: P2)

An admin enables a desk. Its lead chooses when to convert old conversations, sets service targets and reviews outcomes.

**Why this priority**: Partners need to retain their existing inbox and control their own rollout.

**Independent Test**: Configure one of two group inboxes, convert selected messages twice and compare reference order, dashboards and staff history.

**Acceptance Scenarios**:

1. **Given** historical conversations, **when** a lead runs conversion, **then** each selected conversation has one reference in creation order and the other inbox continues normally.
2. **Given** a desk target and an unanswered ticket past its deadline, **when** the lead opens reporting, **then** the ticket contributes to breaches and its current status count.

### Edge Cases

- Concurrent requests receive distinct references. Repeated delivery of one message, conversion of an existing ticket or retry of a successful action must not duplicate posts, invitations, grants or solved mail.
- A matching reply header takes precedence over a different reference in the subject. Ambiguous subject-only matches start a separate ticket without exposing either history.
- A reference locates a ticket. A sender outside its audience starts a separate request unless an authorized correspondent has added them. Failed sender verification cannot authorize staff commands or disclosure.
- Mail delivery notices do not invite participants, execute commands, reopen tickets or cause mail loops.
- Personalized pages, data and downloads must remain isolated across successive requests from different portal users, including under release-day load.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required outcome |
| --- | --- |
| FR-001 | Ship Support Desk as a bundled, default-off plugin. Only a site admin can enable it, create one desk per existing incoming-email group and select or change its agent and lead groups. Other inboxes retain existing behavior. |
| FR-002 | Allocate a sequential, never-reused number at creation. Show the stable reference in agent lists, search and portal views and bracket it in every ticket email subject. Default prefix is SD. |
| FR-003 | Keep the original group private message, posts, search, assignments, bookmarks and review functions. Show status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee, SLA deadline, requester, participants, tags and linked files. New requests start New, Normal and unassigned. Agents can update status, priority, tags and assignment to an eligible desk agent. |
| FR-004 | A lead can bulk-convert existing inbox conversations in original creation order. Enabling a desk leaves historical conversations untouched until conversion. |
| FR-005 | Resolve primary and secondary sender addresses to their existing users under normal group mail identity checks. Represent unknown customers as staged users without creating a forum login. |
| FR-006 | For the addressed desk, match incoming reply headers against its sent or received messages first. Otherwise match a case-insensitive subject reference such as [SD-1042], SD-1042 or SD 1042, independently of the group's unknown-sender reply setting. Open a ticket when no authorized match exists. Acknowledge new requests through normal desk mail delivery. |
| FR-007 | Treat verified agent and lead mail, including forwarded correspondence, as work under that person's name without enrolling them as a participant. Parse one command per leading line before reply text: #note makes the body private, #status accepts pending/on-hold/solved, #priority accepts low/normal/high/urgent, #assign accepts me or @username, and #macro takes a desk macro name. Strip commands from staff posts and list unknown commands in a staff-only note. Preserve all command lines in customer mail as literal text. |
| FR-008 | Record recognized auto-replies and bounces on the ticket without changing its status or satisfying a response deadline. |
| FR-009 | On accepted customer mail, add eligible From, To and CC addresses once, reusing existing identities and respecting the site's staged-user-per-message cap. Exclude the requester, existing participants, desk staff, desk addresses and site reply addresses. |
| FR-010 | Send each newly added participant one invitation containing public correspondence oldest first, links to public attachments and a portal sign-in link. Include current participants on subsequent public ticket mail. |
| FR-011 | Requesters can add and remove participants through the portal. Desk staff can manage them from the sidebar. Participants can invite colleagues by copying them on email. Removal ends that person's ticket access and future mail unless independently entitled. |
| FR-012 | Provide separate Reply and Internal note actions on the ticket. Internal notes are whispers available only to authorized desk staff and admins on that desk's topics. Preserve whisper permissions elsewhere. |
| FR-013 | Exclude notes and their attachments from every customer surface, including email history, notifications, portal pages, their data, and solved transcripts. Only public agent replies satisfy first response. |
| FR-014 | Support named macros with optional reply text and ordered actions to set status or priority, add tags, assign to self or a named agent, add the requester to a group, or add a note. Expand {{requester.name}}, {{ticket.reference}}, {{agent.name}} and {{ticket.subject}} for the actual ticket and applying actor. |
| FR-015 | Agents can create, edit and delete their desk's shared macros and see the last editor. Macros survive staff turnover. |
| FR-016 | Offer the site's standard group picker for group grants. Record successful grants in group membership history. A macro may grant only memberships authorized for the applying actor or explicitly delegated to the desk for that automation. Editing a macro cannot expand that authority. |
| FR-017 | Offer macro application in the composer, by #macro, by scoped integration and by timed SLA rule. Apply equivalent authorized actions in order on every path, use the applying agent as public author or the desk system author for rules, and attribute the trigger in history. Evaluate timed conditions every ten minutes, including “Pending for five days”. |
| FR-018 | Fetch trusted links in requester and participant mail, up to 250 MB per file. Keep the link and attach the received file to its originating reply as the sender's upload, visible wherever that reply's attachments are visible. Leave other links as text. |
| FR-019 | Initially trust drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com. |
| FR-020 | Leads may add or remove exact trusted hosts per desk. Support provider redirects and authorized on-premises sources, including files.northwind.lan and share.it.fernhill.ac.uk. Every destination must satisfy site network protections, including redirects. Private-source access is limited to expressly approved destinations for that desk. |
| FR-021 | Record a failed file fetch with its URL and reason in a staff-only note. Retry at five and thirty minutes after the initial failure, stopping on success or after the second retry. |
| FR-022 | At /support, accept an email address and show the same response regardless of ticket membership. Send eligible addresses a single-use sign-in link valid for 30 minutes. Redemption grants a signed, support-only session scoped to /support for 30 days. It grants no forum session, forum UI or active-user credit, including for customers with existing accounts. |
| FR-023 | At /support/my list only tickets where the visitor is requester or current participant, newest first, 30 per page, with reference, subject, status and last update. Support page selection and access to past tickets. |
| FR-024 | At /support/my/:reference show public replies, attachments and status. Both requester and current participants can reply as themselves and mark solved. Enforce ticket membership on each read, download and change. |
| FR-025 | Provide a page and corresponding .json representation for each portal route with identical audience and content rules. The portal uses that data to display each signed-in visitor's history. |
| FR-026 | On every transition to Solved, from any supported channel, send the requester and current participants a solved notice with a PDF named for the reference (e.g. SD-1042-transcript.pdf). Both the customer PDF and staff export present chronological posts with authors, timestamps and attachments. The staff export also contains internal notes and is restricted to desk staff and site admins. |
| FR-027 | Include a one-click Good or Bad satisfaction rating and optional comment in the solved notice. Record feedback on its ticket. |
| FR-028 | A requester reply within 14 days of solving reopens the ticket. A later reply starts a new ticket linked to its predecessor. Leads can configure automatic closure after N solved days, default 14. |
| FR-029 | Leads and admins can configure prefix, SLA targets, auto-close interval, portal title and logo, and trusted file hosts. Leads inherit agent permissions. Admins can work all desks. Other agents and leads can work only their own desks. |
| FR-030 | Provide scoped staff integration access to list desk tickets, read and update a ticket, apply a macro and add a note. Require desk authority plus support_desk:read or support_desk:write as appropriate. Emit ticket events for site workflows. Linked-file retrieval is the only feature-initiated outbound HTTP traffic. |
| FR-031 | Record status, assignment, macro and participant changes with ticket, time and actor (system for a timed rule). Record lead setting edits as settings_changed against the desk. Record desk creation and staff-group changes in the site staff log. |
| FR-032 | Provide desk dashboards with counts by status, SLA breaches, first-response time and satisfaction by agent, subject to the reporting visibility below. |

### Key Entities *(include if feature involves data)*

- **Desk** groups one incoming inbox, its agents and leads, reference sequence, service policy, branding and trusted hosts.
- **Ticket** represents one private conversation with one requester, current participants, one reference, lifecycle, priority, optional owner, SLA deadline, solved time and feedback. Public replies and internal notes carry their own authors, times and attachments.
- **Participant membership** records who joined which ticket, when and by which channel. One person can have different roles on different tickets.
- **Macro and SLA rule** belong to a desk. A macro holds reusable content, ordered actions and its last editor. A rule associates a timed condition with a macro.
- **Portal sign-in link and session** identify a customer for support access. A link has an expiry and redemption state. Membership determines current ticket access.
- **History event** identifies the desk or ticket, actor, time and change. **Satisfaction response** associates a recipient's rating and optional comment with a solved ticket.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At Northwind, fewer than 3% of customer replies create unintended duplicate tickets, down from 23%.
- **SC-002** At Northwind and Kestrel, median agent clicks per solved ticket fall from nine to four or fewer.
- **SC-003** During a wave of 1,400 solved notices and 5,200 portal page views in 20 minutes, the 95th percentile portal response time stays below 300 ms, including ticket lists and their data responses.
- **SC-004** More than 15% of tickets with delivered solved notices receive a satisfaction rating.
- **SC-005** In acceptance trials, an email-only requester can open, review, reply to and solve a ticket without a forum login. A mobile agent can assign, annotate and solve a ticket without opening Discourse.
- **SC-006** Across the portal, public correspondence and customer PDFs in the acceptance scenarios, customers receive zero internal notes or other customers' unrelated tickets.

## Assumptions

- **References and history.** Prefixes are site-unique regardless of case so a portal reference identifies one ticket. A lead may edit a prefix until its first reference is issued. The portal sorts by ticket creation time, includes Closed tickets by default and displays last activity separately.
- **Service time.** V1 measures elapsed time around the clock. The first public agent response changes New to Open unless the agent explicitly selects another status. Notes and automatic acknowledgements do not count. The reopen window includes its 14-day boundary and follows the original solved time even if a lead chooses a different auto-close interval.
- **Feedback.** Agents can see their own satisfaction results. Leads can compare individual agents within the desk and admins across desks. Attribute feedback to the assignee at solve time, with unassigned cases counted separately.
- **Transcript audience.** PDF is the v1 format. The PRD requests both identical documents and confidential notes. Both editions use the same public chronology and formatting. Only the staff edition includes the confidential material.
- **Authority.** A ticket number and a claimed sender address alone do not establish identity or membership. Subject-only threading works for authorized correspondents even when the group's ordinary reply setting is restrictive. Rule execution requires desk-authorized actions. A rule using self-assignment without an eligible human assignee fails visibly to staff.
- **File access.** Trusting a file host for ingest and authorizing access to a private network destination are separate decisions. A site admin authorizes private destinations. A lead can then enable them for the relevant desk. This preserves access to partner file servers without granting unrestricted internal network access.
- **Dependencies and rollout.** Use existing group inbox mail delivery and receipt, staged identities, private conversations, uploads and site access controls. Hosted availability is Business and Enterprise. Beta is scheduled for Northwind, Kestrel, Tallis and Fernhill on 1 February 2027, with general availability on 16 March 2027 in release 3.7.
- **Scope.** V1 excludes chat, phone and social intake, AI drafting or triage, a customer knowledge base, separate brand domains, seat licensing and outbound webhooks.
