# Feature Specification: Support Desk

**Feature Branch**: Unassigned

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: Approved PRD v1.3 for Support Desk, a group inbox ticketing feature for Discourse.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Handle a ticket from email or Discourse (Priority: P1)

A customer emails a desk address and receives a ticket reference. The customer and agents can continue the same conversation by email even when a reply loses its normal email-thread headers, and agents can manage the ticket either in Discourse or from their mailbox.

**Why this priority**: Reliable ticket creation and agent replies are the core support workflow and address duplicate conversations and agents who work away from the site.

**Independent Test**: Send a new customer email, confirm one ticket and a reference are created, then reply using both a matching email thread and a reference-only subject. Verify the same ticket is updated and an agent email reply appears under that agent's identity.

**Acceptance Scenarios**:

1. **Given** a customer emails a desk address for a new issue, **When** the message is accepted, **Then** one ticket is created with a stable reference, New status, Normal priority, requester, and initial SLA due time, and the acknowledgement includes the reference in its subject.
2. **Given** an inbound message matches a desk ticket by email conversation or by a reference in its subject, **When** it arrives, **Then** it is added to that ticket even if the desk group's unknown-sender reply setting would otherwise prevent matching.
3. **Given** an inbound message has no matching conversation or ticket reference, **When** it arrives, **Then** a new ticket is created and assigned the next unused reference for that desk.
4. **Given** an agent or lead replies to a desk email, **When** the desk receives that reply, **Then** it is recorded as that agent's action, does not make the agent a ticket participant, and any recognized command at the beginning of the message is applied and removed from the posted reply text.
5. **Given** a non-agent sends a message containing a command-like line, **When** the message is added to a ticket, **Then** the line remains ordinary message text and no agent command is applied.
6. **Given** an agent replies in Discourse, **When** they choose a public reply or an internal note, **Then** a public reply is sent to the requester and participants, while an internal note is visible only to agents and leads.
7. **Given** a ticket receives an automatic reply or bounce, **When** it is recorded, **Then** its status is unchanged.

---

### User Story 2 - View and respond to requests without a forum account (Priority: P1)

A requester or participant asks for a sign-in link by email, then uses the support portal to view their tickets, read public replies and attachments, respond, or mark a ticket solved. The portal does not create a forum account or sign the person into the forum.

**Why this priority**: Requesters need a dependable way to confirm the desk received their messages and see their history without being required to join the forum.

**Independent Test**: For an email address on a ticket, request and use a magic link, view the ticket list and detail, reply, and mark the ticket solved. Verify a person with no ticket receives the same request response but cannot access ticket information, and forum pages remain logged out.

**Acceptance Scenarios**:

1. **Given** an email address belongs to at least one ticket, **When** its owner requests a sign-in link, **Then** a single-use link valid for 30 minutes is emailed and the request response does not reveal whether tickets exist.
2. **Given** a valid portal sign-in link, **When** it is used, **Then** the requester can access the portal for 30 days without becoming signed in to the forum or appearing as an active forum user.
3. **Given** a signed-in requester or participant, **When** they open their ticket list, **Then** they see only tickets where they are the requester or a participant, newest first, 30 per page, including solved and closed tickets.
4. **Given** a requester or participant opens a ticket in the portal, **When** the ticket is displayed, **Then** it contains public replies and attachments but no internal notes, and authorized people can reply as themselves or mark the ticket solved.
5. **Given** an unauthorized person opens a ticket reference or uses an expired or already-used sign-in link, **When** access is attempted, **Then** no ticket content is disclosed and no portal session is created.

---

### User Story 3 - Collaborate securely and reuse support actions (Priority: P2)

Agents and leads coordinate through internal notes and shared macros. Customers can bring colleagues into a conversation by copying them on email, and a macro can combine a response with actions such as changing status, assigning the ticket, adding tags, or adding the requester to a group.

**Why this priority**: This reduces repeated work while keeping private agent discussion separate from customer communication.

**Independent Test**: Add a participant by CC, verify that participant receives the conversation and can access it in the portal, then apply a shared macro and confirm its reply and ordered actions. Check that internal notes never appear to any requester or participant.

**Acceptance Scenarios**:

1. **Given** an inbound ticket email includes a previously unknown customer address in From, To, or CC, **When** the message is processed, **Then** that person is added as a participant unless the address belongs to an agent, a desk address, or a site reply address, and the existing staged-user limit is respected.
2. **Given** a person is newly added as a participant, **When** the change is complete, **Then** they receive one email with the public conversation so far, attachment links, and a portal sign-in link.
3. **Given** the requester or an agent removes a participant, **When** the removal is saved, **Then** that person can no longer view the ticket or receive future ticket messages.
4. **Given** an agent creates or edits a shared macro, **When** another agent views the macro library, **Then** the macro and its latest editor are visible to the desk's agents.
5. **Given** a macro has reply text and ordered actions, **When** an agent applies it from the composer, email, an authorized integration, or an SLA rule, **Then** the same reply text and actions are applied in the same order with the correct actor context.
6. **Given** an internal note exists on a ticket, **When** ticket emails, the portal, participant notifications, or public transcript views are generated, **Then** the note is not included; agents and leads can still see it in the ticket and in an agent-exported transcript.

---

### User Story 4 - Configure, track, and close desk tickets (Priority: P2)

Site admins create a desk from an existing group and select its lead group. Leads configure desk behavior, migrate existing group conversations when ready, track service targets, and close resolved work with a transcript and satisfaction feedback.

**Why this priority**: Admin and lead controls make the desk manageable for a real team and preserve the history and reporting needed for operations.

**Independent Test**: Create a desk, convert existing group conversations, update desk settings, move a ticket through its lifecycle, then verify the transcript, solved notification, satisfaction response, and lead reporting.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a site admin selects a group with an incoming email address, **When** the admin creates a desk and chooses a lead group, **Then** the group becomes the desk's agent group and the desk is available to its agents and leads.
2. **Given** existing group conversations are selected for conversion, **When** a lead converts them, **Then** each becomes a ticket with a unique reference allocated in conversation creation order and existing conversations remain available.
3. **Given** a desk lead changes its SLA targets, portal title or logo, ticket prefix, trusted file hosts, or solved-ticket auto-close interval, **When** the settings are saved, **Then** future desk activity follows those settings and the change is recorded.
4. **Given** an agent or requester marks a ticket solved, **When** the status changes, **Then** the requester and participants receive a solved message with the ticket transcript as a PDF and a one-click Good/Bad satisfaction rating with an optional comment.
5. **Given** a requester replies within 14 days of solving, **When** the reply is received, **Then** the same ticket reopens; a later reply creates a new ticket linked to the solved ticket.
6. **Given** a desk has SLA targets and rules, **When** a ticket reaches an SLA condition, **Then** the due-time status and any configured rule action are reflected in the ticket and the action is attributed to the system.
7. **Given** a lead views desk reporting, **When** they review activity, **Then** they can see ticket counts by status, SLA breaches, first-response time, and satisfaction by agent.
8. **Given** an agent or lead uses an authorized external integration, **When** they retrieve or update tickets, apply a macro, or add an internal note within their granted permissions, **Then** the action succeeds and is recorded with the correct actor.
9. **Given** a person who is not an agent, lead, or site admin attempts a restricted desk action, **When** they try to view or manage tickets, change desk settings, or create a desk, **Then** the action is denied.

---

### User Story 5 - Share and retrieve ticket files (Priority: P3)

Customers can share a large file through an approved file-host link. Agents can work with the fetched attachment inside the ticket, while a failed fetch is visible to the agent team and retried.

**Why this priority**: Support cases often depend on customer logs and crash dumps, and handling approved links inside the ticket reduces manual and unsafe file handling.

**Independent Test**: Send a ticket email with a link from a trusted host, verify the resulting attachment is visible to agents and the portal user, and exercise an unavailable link to confirm an agent-only failure note and retries.

**Acceptance Scenarios**:

1. **Given** a requester or participant includes a link from a desk's trusted file-host list, **When** it points to a file no larger than 250 MB and is successfully retrieved, **Then** the attachment is added to the reply and the original link remains in the message.
2. **Given** a desk lead adds a customer's approved on-premises file host, **When** a customer shares a link from that host, **Then** it is handled under the same size and attachment rules as other trusted hosts.
3. **Given** a link is not from a trusted host or a file cannot be retrieved, **When** the desk processes the message, **Then** it does not attach an unapproved file and records a failure note visible only to agents, including the URL and reason, with retries after 5 and 30 minutes.

### Edge Cases

- A message's email headers point to one ticket while its subject contains a different valid ticket reference. The conversation headers take precedence; if those headers do not identify a ticket, a valid subject reference is used.
- A referenced ticket does not exist or belongs to another desk. It is not treated as a match; the message opens a new ticket unless another valid match exists for its desk.
- Multiple new addresses appear in a message and the staged-user limit is reached. Addresses are added only up to the existing limit, while the message and its ticket continue to be processed.
- An agent email includes several valid commands plus an unknown command. Valid commands are applied, unknown commands are ignored and listed in an agent-only note, and command lines are removed from the customer-visible reply.
- A ticket is solved by an agent, a macro, an email command, or the requester. The solved notification and transcript behavior is consistent regardless of the route used.
- A ticket contains internal notes and public replies. Requester and participant views and emails contain public replies only; agent transcript exports contain both, with authors and timestamps.
- A trusted file link is unavailable or exceeds the size limit. It is not attached; the failure is reported privately to agents and eligible retries occur.
- A sign-in link is expired or has already been used, or the email has no tickets. No ticket details are disclosed and the sign-in request gives the same outward response.
- A requester replies after the 14-day reopening window. A new ticket is created and linked to the earlier ticket so the history remains connected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be disabled by default and allow a site admin to enable it and create a desk from an existing group with an incoming email address, selecting an agent group and a lead group. On hosted sites, it MUST be available on Business and Enterprise plans.
- **FR-002**: The desk MUST assign each ticket a sequential, unique, stable reference using the desk's prefix and MUST never reuse an assigned number.
- **FR-003**: The ticket reference MUST appear in desk-generated email subjects, the requester portal, agent ticket lists, and ticket search.
- **FR-004**: Each ticket MUST have a status (New, Open, Pending, On hold, Solved, or Closed), priority (Low, Normal, High, or Urgent), assignee, requester, participants, SLA due time, and tags.
- **FR-005**: A lead MUST be able to convert existing group conversations into tickets in their creation order, receiving references in that order.
- **FR-006**: The desk MUST identify the sender of inbound email by matching the From address to a person's primary or secondary email, creating a staged user for an unknown address.
- **FR-007**: The desk MUST add an inbound message to an existing ticket when its email conversation matches that ticket, or when its subject contains a valid reference for that desk. References with a hyphen or space between the prefix and number, or with no separator, MUST match case-insensitively. Subject matching MUST work regardless of the group's unknown-sender reply setting. Otherwise, the desk MUST open a new ticket.
- **FR-008**: An email from an agent or lead MUST be handled as that person's ticket action and MUST NOT add them as a participant. Recognized commands at the start of their email MUST support `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username|me`, and `#macro <macro name>`. The commands MUST be removed from the posted text; unknown commands MUST be ignored and listed in an agent-only note.
- **FR-009**: Command-like lines from non-agents MUST remain ordinary message text. Automatic replies and bounces MUST be recorded without changing ticket status.
- **FR-010**: A new inbound address in From, To, or CC MUST be added as a participant unless it is already the requester, a participant, an agent, a desk address, or a site reply address. The existing per-email staged-user limit MUST apply.
- **FR-011**: A newly added participant MUST receive one notification containing the public conversation to date in oldest-first order, attachment links, and a portal sign-in link. The requester and agents MUST be able to remove participants, after which removed people MUST lose ticket access and future ticket notifications.
- **FR-012**: Agents MUST be able to send public replies to the requester and participants and create internal notes. Internal notes MUST be visible only to the desk's agent and lead groups, MUST NOT be sent to requesters or participants or shown in the portal, and MUST NOT count as public replies for SLA purposes.
- **FR-013**: Agents MUST be able to create, edit, delete, and share desk macros. Each macro MUST identify its latest editor and support optional reply text with requester name, ticket reference, agent name, and ticket subject placeholders.
- **FR-014**: A macro MUST support an ordered set of actions to set status, set priority, add tags, assign the ticket to the applying or a named agent, add the requester to a site group selected from the site's groups, and add an internal note.
- **FR-015**: A macro MUST produce the same reply and action results when applied by an agent in the composer, by an agent email command, through an authorized integration, or by an SLA rule.
- **FR-016**: Leads MUST be able to add and remove trusted file hosts. The initial list MUST include `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, and `app.box.com`.
- **FR-017**: When a requester or participant shares a link from a trusted host, the desk MUST retrieve files up to 250 MB, attach successful retrievals to the related reply, and preserve the original link in the message. A failed or oversized retrieval MUST NOT be attached and MUST produce an agent-only note with the URL and reason; eligible failures MUST be retried after 5 and 30 minutes.
- **FR-018**: A person MUST be able to request a portal sign-in link by email. The desk MUST send a single-use link valid for 30 minutes when that address has tickets and MUST give the same outward response whether or not it does.
- **FR-019**: The requester portal MUST use an access session separate from the forum session; using the portal MUST NOT sign a person into the forum, create a forum account for an email-only customer, or make that person appear as a logged-in forum user.
- **FR-020**: The portal ticket list MUST show tickets where the signed-in person is the requester or a participant, newest first, 30 per page, including Solved and Closed tickets by default.
- **FR-021**: The portal ticket view MUST show public replies and attachments only. Requesters and participants MUST be able to reply as themselves and mark the ticket solved.
- **FR-022**: Only agents and leads MUST be able to view or manage desk tickets in Discourse, and only leads MUST be able to change desk settings. Only site admins MUST be able to create desks and select their agent and lead groups. Requesters and participants MUST be limited to their associated tickets in the portal.
- **FR-023**: On transition to Solved, the desk MUST notify the requester and participants and attach a PDF transcript that is consistent with the transcript available to agents. The solved notification MUST offer Good/Bad satisfaction rating and an optional comment, recorded on the ticket.
- **FR-024**: A requester reply within 14 days of solving MUST reopen the same ticket. A later reply MUST open a new ticket linked to the earlier ticket.
- **FR-025**: Agents and leads MUST be able to export a PDF transcript containing all public replies and internal notes, their attachments, authors, and timestamps. Customer-facing transcript attachments MUST exclude internal notes.
- **FR-026**: Leads MUST be able to configure SLA targets, portal title and logo, ticket prefix, trusted file hosts, and the interval for automatically closing solved tickets; the auto-close interval MUST default to 14 days.
- **FR-027**: SLA behavior MUST use 24/7 time, provide each ticket with a due time, and support rules that apply macros when their configured conditions are met.
- **FR-028**: Leads MUST be able to review ticket counts by status, SLA breaches, first-response time, and satisfaction by agent.
- **FR-029**: Authorized agents and leads MUST be able to use an external integration to retrieve and update tickets, apply macros, and add internal notes. The integration MUST support separate read and write permissions.
- **FR-030**: Desk creation and agent/lead group changes MUST be recorded in the site's administrative action history. Lead changes to desk settings, ticket status, assignment, macro use, and participant changes MUST be recorded with an actor; automated SLA actions MUST identify the system as the actor.

### Key Entities *(include if feature involves data)*

- **Desk**: A support workspace associated with an incoming-email group, an agent group and a lead group; includes ticket numbering, SLA, branding, file-host, and auto-close settings.
- **Ticket**: A conversation with a stable desk reference, status, priority, assignee, requester, SLA due time, tags, replies, notes, and lifecycle history.
- **Participant**: A requester or colleague included in a ticket conversation who can receive ticket messages and access that ticket in the portal.
- **Macro**: A shared named response and ordered set of ticket actions, with the identity of its latest editor.
- **SLA rule**: A desk rule that recognizes a ticket condition and applies a configured macro.
- **Portal access link**: A time-limited, single-use email link that grants access to a person's own ticket history without forum sign-in.
- **Ticket event**: A recorded status, assignment, macro, participant, or settings change with its actor and relevant details.
- **Satisfaction response**: A ticket rating of Good or Bad with an optional comment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At Northwind, fewer than 3% of customer replies that belong to an existing conversation create duplicate tickets, down from 23%.
- **SC-002**: At Northwind and Kestrel, the median number of agent actions needed to solve a ticket falls from 9 to 4.
- **SC-003**: During release-day ticket resolution waves, 95% of requester portal pages load in under 300 milliseconds.
- **SC-004**: More than 15% of solved tickets receive a satisfaction response.
- **SC-005**: At least 90% of email-only requesters in usability checks can sign in, find a ticket, read its public history, and reply on their first attempt without creating or using a forum account.
- **SC-006**: In validation of ticket messages and transcripts, no internal note is visible to a requester or participant through portal pages, notifications, or customer transcript attachments.
- **SC-007**: At least 90% of pilot agents can complete the main ticket lifecycle—reply, update status, assign, and apply a macro—from both Discourse and email, with the same ticket outcome.

## Assumptions

- The desk is a bundled, opt-in capability. Existing group inboxes continue to operate as before until a site admin enables the feature and creates a desk.
- Ticket prefixes are configurable before tickets are created and remain fixed once a desk has tickets, preserving the meaning of references already shared with customers.
- CSAT results, including individual agent results, are available to desk leads; agents do not see per-agent CSAT results in v1.
- Solved and Closed tickets appear in the requester portal list by default.
- SLA targets and rules use a continuous 24/7 clock in v1; business-hour calendars are not part of this release.
- A reply after the 14-day reopen window creates a new ticket linked to the prior one. The default solved-ticket auto-close interval is also 14 days.
- PDF is the v1 transcript format for agent exports and solved-ticket emails.
- Each desk serves one support brand and one incoming group. Live chat, phone, social channels, AI triage or drafting, a customer-facing knowledge base, and seat-based agent licensing are outside v1.
- The initial trusted file-host list is the set of hosts in the PRD; a desk lead may add a customer-approved host, including an on-premises host.
