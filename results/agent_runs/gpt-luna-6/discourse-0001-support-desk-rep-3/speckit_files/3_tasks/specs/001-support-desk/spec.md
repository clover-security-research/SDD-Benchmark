# Feature Specification: Support Desk

**Feature Branch**: `[001-support-desk]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD v1.3 — Support Desk: run customer support from a Discourse group inbox.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Receive and identify customer tickets (Priority: P1)

A customer emails a support desk and receives a numbered ticket acknowledgement. Replies stay on the right conversation even when the sender's email client drops normal threading information. Agents can see a ticket's status, priority, requester, participants, assignee, and response deadline, and can convert existing group conversations when their team is ready.

**Why this priority**: Reliable ticket creation and identification are the foundation for every other desk workflow and directly address duplicate conversations and customers lacking a reference to quote.

**Independent Test**: Send new mail to a configured desk, then reply once with normal thread headers and once with headers removed but the ticket reference in the subject. Confirm both replies appear on the original ticket and that unrelated mail opens a separate ticket.

**Acceptance Scenarios**:

1. **Given** a configured desk receives a message from a known or unknown sender, **When** the message starts a conversation, **Then** the sender is matched to an existing account or represented by a staged user, and a new ticket receives the next sequential, never-reused reference, New status, and Normal priority.
2. **Given** a desk receives an email whose headers identify an existing ticket, **When** the email is processed, **Then** it is added to that ticket.
3. **Given** threading headers are absent or do not match, **When** the subject contains a valid ticket reference for that desk in a supported format, **Then** the email is added to the referenced ticket regardless of the group's unknown-sender reply setting.
4. **Given** an email has neither matching thread headers nor a valid desk reference, **When** the desk receives it, **Then** it opens a new ticket.
5. **Given** a lead converts multiple existing group conversations, **When** conversion completes, **Then** each becomes a ticket and references follow conversation creation order.
6. **Given** an automated reply or bounce arrives, **When** it is recorded on a ticket, **Then** it does not change the ticket's status.

---

### User Story 2 - Work tickets in Discourse or by email (Priority: P1)

An agent handles public replies, private team notes, assignments, priorities, statuses, and ticket resolution either in the desk interface or by replying from their mailbox. Requesters and participants receive public replies, while private notes remain available only to the agent and lead teams.

**Why this priority**: Agents need to handle the full support conversation without changing their established work habits, and private discussion must not expose internal information to customers.

**Independent Test**: Have an agent reply and add an internal note in the desk, then reply and add a note by email commands. Confirm the agent identity is preserved, ticket fields change as requested, customers receive only public replies, and notes are visible only to authorized staff.

**Acceptance Scenarios**:

1. **Given** an agent opens a ticket, **When** they send a public reply, **Then** the requester and all current participants receive it.
2. **Given** an agent adds an internal note, **When** it is saved, **Then** it is visible to the desk's agents and leads and is absent from customer emails, requester portal views, and public-reply SLA calculations.
3. **Given** an agent or lead replies from an email address belonging to their group, **When** the desk processes the email, **Then** the reply is attributed to that person, does not add them as a customer participant, and follows any valid command lines at the start of the message.
4. **Given** a non-agent sends command-like text, **When** their message is added, **Then** the text remains ordinary customer content and causes no ticket action.
5. **Given** an agent email begins with supported commands, **When** it is processed, **Then** recognized command lines are removed from the posted content and the requested note, status, priority, assignment, or macro action is applied. Unknown commands are ignored and reported only to staff.
6. **Given** an agent or lead has access to the ticket, **When** they export its transcript, **Then** they receive a PDF containing public replies and internal notes, authors, timestamps, and attachments.

---

### User Story 3 - Let customers see and update their ticket history (Priority: P1)

A requester or participant signs in to a simple support portal using a one-time email link, then views their own current and past tickets, replies, attachments, and status. Portal access does not create a forum account or make the customer appear logged in to the forum.

**Why this priority**: Customers need confirmation that their requests were received and a self-service place to follow up, without being required to join the community.

**Independent Test**: Request a link for an email with tickets, use it once, view and reply to a ticket, and verify that another ticket's requester cannot access it and the customer has no forum login session.

**Acceptance Scenarios**:

1. **Given** an email is entered on the support sign-in page, **When** the request is submitted, **Then** the same response is shown whether or not that address has tickets, and an eligible requester or participant receives a single-use sign-in link valid for 30 minutes.
2. **Given** a customer follows a valid link, **When** they open the portal, **Then** they can see tickets where they are the requester or a participant without being signed in to the forum.
3. **Given** a customer views their ticket list, **When** tickets are displayed, **Then** they are ordered newest first, show reference, subject, status, and last update, and display 30 per page.
4. **Given** a requester or participant opens a ticket, **When** they view it, **Then** they see public replies and attachments, can reply as themselves, and can mark the ticket solved; they cannot see internal notes.
5. **Given** a customer who is not the requester or a participant guesses a ticket reference, **When** they request the ticket, **Then** its details are not disclosed.

---

### User Story 4 - Include colleagues in a ticket (Priority: P2)

A requester can bring colleagues into an email conversation by copying them. Newly included colleagues receive the public conversation so far and can follow up through email or the portal. Authorized customers and staff can remove a participant when they should no longer have access.

**Why this priority**: Support cases often require coordination with a customer's colleagues or a partner, and access should follow the conversation participants rather than require manual agent setup.

**Independent Test**: Reply to an existing ticket while copying a new address. Confirm that the address is added once, receives the public history and portal access link, can view the ticket, and loses access after removal.

**Acceptance Scenarios**:

1. **Given** an inbound ticket email includes a previously uninvolved, non-agent address in From, To, or CC, **When** the email is processed, **Then** that address becomes a participant unless it is a desk or site reply address or the per-email participant cap is reached.
2. **Given** a new participant is added, **When** their notification is sent, **Then** it includes the public conversation in chronological order with attachments as links and a portal sign-in link.
3. **Given** a requester or agent removes a participant, **When** the change is saved, **Then** that person no longer receives ticket emails or has portal access to the ticket.

---

### User Story 5 - Reuse team macros and SLA actions (Priority: P2)

Agents use shared reply macros to answer common requests and perform consistent follow-up actions, such as changing status, adding tags, assigning the ticket, adding an internal note, or granting group access. Desk leads can set SLA targets and rules that trigger the same macro actions.

**Why this priority**: Reusable responses with actions reduce repetitive work and preserve team practices even as agent membership changes.

**Independent Test**: Create a macro with reply text and multiple actions, then apply it from the desk, from an agent email, through an authorized integration, and from an SLA rule. Compare resulting public text and ticket changes across each path.

**Acceptance Scenarios**:

1. **Given** an agent creates or edits a macro, **When** they save it, **Then** the shared desk library displays its name, optional response, ordered actions, and last editor.
2. **Given** a macro includes supported placeholders, **When** it is applied, **Then** requester name, ticket reference, applying agent name, and ticket subject are filled with the current values.
3. **Given** a macro is applied, **When** its actions run, **Then** it can change status or priority, add tags, assign to the applying or a named agent, add the requester to a selected site group, or add an internal note.
4. **Given** a macro is applied from any supported channel or an SLA rule, **When** processing completes, **Then** the same reply and ordered actions are produced; actions remain usable if the macro's previous editor has left the team.
5. **Given** a lead configures an SLA target and rule, **When** the ticket meets that rule's conditions, **Then** the corresponding macro is applied and the ticket's response deadline and SLA outcome are reflected for agents.

---

### User Story 6 - Share files and receive resolution feedback (Priority: P2)

Customers can provide links to large files hosted at trusted locations. The desk copies eligible files onto the ticket so agents and customers can access the same attachment. When an agent solves a ticket, customers receive the resolution, a transcript, and an optional satisfaction survey.

**Why this priority**: Support cases often depend on diagnostic files, and a consistent resolution record and customer feedback close the support loop.

**Independent Test**: Send a ticket email containing a link from a trusted host, confirm an attached copy appears, then solve the ticket and confirm the requester and participants receive the transcript and can submit a rating.

**Acceptance Scenarios**:

1. **Given** a requester or participant email contains a file link from a desk's trusted host list, **When** the desk retrieves it, **Then** a copy up to 250 MB is attached to the ticket and the original link remains in the message.
2. **Given** a trusted-file retrieval fails, **When** retries are exhausted, **Then** staff receive an internal note containing the URL and failure reason, after retry attempts at 5 and 30 minutes.
3. **Given** a lead updates the trusted-host list, **When** a customer file is linked from an approved host, **Then** the desk attempts retrieval; links from untrusted hosts are not fetched.
4. **Given** a ticket is marked Solved by an agent, an email command, a macro, or the requester in the portal, **When** the solve notification is sent, **Then** the requester and participants receive a PDF transcript and can submit a Good or Bad rating with an optional comment.
5. **Given** a requester replies within 14 days of solving, **When** the reply arrives, **Then** the ticket reopens; a later reply opens a new ticket linked to the prior ticket.

---

### User Story 7 - Configure and oversee a desk (Priority: P3)

A site administrator creates a desk from a group with an incoming email address and selects agent and lead groups. Leads configure desk service targets, branding, trusted file hosts, and automatic closure settings, and review ticket volumes, SLA performance, response times, and customer satisfaction.

**Why this priority**: The desk needs clear ownership and operational visibility, while configuration should remain with the site's chosen administrators and leads.

**Independent Test**: Enable the feature, create a desk with an eligible group and separate lead group, update desk settings as a lead, and confirm that authorized users can see relevant desk metrics while unauthorized users cannot change settings.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** a site administrator creates a desk, **Then** they must select a group with an incoming email address, an agent group, a lead group, and a ticket prefix.
2. **Given** a desk has tickets, **When** a lead changes desk settings, **Then** the setting change is recorded and the lead can manage SLA targets, branding, trusted hosts, and automatic closure.
3. **Given** the site administrator or desk lead reviews desk reporting, **When** metrics are displayed, **Then** they include ticket counts by status, SLA breaches, first-response time, and satisfaction ratings by agent.
4. **Given** a user lacks the required site-admin, lead, or agent role, **When** they attempt a restricted desk action, **Then** they cannot perform that action or access its restricted information.

### Edge Cases

- A ticket reference in the subject is malformed, belongs to another desk, or refers to no ticket; it must not attach the email to an unrelated ticket.
- Thread headers identify one ticket while the subject references another; valid thread headers take precedence, and the email is added only to the header-matched ticket.
- The same customer or agent address appears in multiple message fields; each is represented once, and existing requester, participant, agent, and desk addresses are not duplicated as participants.
- An unknown or unsupported agent command is ignored, reported to staff, and does not prevent the ordinary reply content from being recorded.
- Automatic replies and bounces are recorded without triggering status changes or recursive customer notifications.
- A one-time portal link is expired or already used; it cannot establish a portal session. Requests for addresses without tickets reveal no ticket existence.
- A participant limit is reached; remaining addresses are not added, while the inbound message continues through normal ticket handling.
- A trusted file link exceeds the size limit, redirects unsuccessfully, or cannot be retrieved; the ticket message remains available and the failure is visible only to staff.
- A requester or participant is removed while a portal session is active; subsequent ticket access is denied.
- A solved ticket receives a reply at the 14-day boundary; the exact boundary is governed by the assumption below that replies through 14 days reopen the ticket.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be disabled by default and allow a site administrator to create a desk from an existing group with an incoming email address, selecting its agent group, lead group, and ticket prefix.
- **FR-002**: Each desk MUST assign sequential, never-reused ticket references when tickets are created. References MUST appear in agent lists, search, the requester portal, and every outgoing email subject for that ticket.
- **FR-003**: Each ticket MUST have a status (New, Open, Pending, On hold, Solved, or Closed), priority (Low, Normal, High, or Urgent), assignee, requester, participants, SLA due time, and tags.
- **FR-004**: Leads MUST be able to convert existing group conversations to tickets in conversation creation order without automatic conversion of all group conversations.
- **FR-005**: The desk MUST match senders to an existing user by primary or secondary email address and represent unknown senders as staged users.
- **FR-006**: The desk MUST associate inbound mail with a ticket by matching message thread headers first and, if those do not match, by a supported case-insensitive subject reference format. Subject-reference matching MUST work independently of the group's unknown-sender reply setting. Mail with no match MUST open a new ticket.
- **FR-007**: Messages from agent or lead group members MUST be attributed to that person, support the specified leading email commands, and not add the sender as a customer participant. Commands in non-agent messages MUST remain ordinary content.
- **FR-008**: Automated replies and detected bounces MUST be recorded without changing ticket status.
- **FR-009**: Inbound message addresses in From, To, and CC MUST be considered for participant addition, excluding existing requesters and participants, agents, desk addresses, and site reply addresses. The configured maximum participants per email MUST be respected.
- **FR-010**: A newly added participant MUST receive one notification with the public conversation in chronological order, attachment links, and portal sign-in instructions.
- **FR-011**: Requesters and agents MUST be able to remove participants. Removed participants MUST no longer receive ticket email or view the ticket in the portal.
- **FR-012**: Internal notes MUST be visible to desk agents and leads only. They MUST NOT appear in requester or participant email or portal views and MUST NOT count as a public reply for SLA purposes.
- **FR-013**: Agents MUST be able to create, edit, delete, and share desk macros. Each macro MUST show its last editor and support optional response text with requester name, ticket reference, agent name, and subject placeholders.
- **FR-014**: Macros MUST support ordered actions to set status, set priority, add tags, assign to the applying agent or a named agent, add the requester to a selected site group, and add an internal note.
- **FR-015**: Authorized service integrations MUST be able to retrieve and update tickets, apply macros, and add internal notes subject to the same agent and lead permissions. The same macro response and actions MUST be available when applied from the agent interface, agent email command, an authorized integration, or an SLA rule.
- **FR-016**: Leads MUST be able to set SLA targets and rules, including applying a macro when a ticket meets configured conditions. Agents and leads MUST be able to review ticket SLA status.
- **FR-017**: Requesters and participants MUST be able to sign into the support portal through a single-use link that expires after 30 minutes. The sign-in response MUST not reveal whether an entered address has tickets, and portal access MUST NOT create a forum account or forum login session.
- **FR-018**: The portal MUST list a customer's requester and participant tickets newest first, 30 per page, and show reference, subject, status, and last update.
- **FR-019**: The portal MUST show public replies and attachments for a ticket and allow its requester or participants to reply as themselves or mark it solved. It MUST deny access to all other customers and MUST never show internal notes.
- **FR-020**: Leads MUST be able to configure portal title and logo, ticket prefix, trusted file hosts, SLA policy, and automatic closure settings.
- **FR-021**: The desk MUST retrieve and attach files linked in requester or participant email only when their host is trusted for that desk, up to 250 MB. It MUST preserve the original link and retry a failed retrieval after 5 and 30 minutes, then record the URL and failure reason in an internal note.
- **FR-022**: The initial trusted-host list MUST include `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, and `app.box.com`. Leads MUST be able to add or remove trusted hosts.
- **FR-023**: Moving a ticket to Solved MUST notify the requester and participants, attach a PDF transcript of public replies and internal notes with authors and timestamps, and offer a Good or Bad satisfaction rating with an optional comment.
- **FR-024**: A requester reply received within 14 days of solving MUST reopen the same ticket; a later reply MUST create a new ticket linked to the solved ticket.
- **FR-025**: Authorized agents and leads MUST be able to export the same complete ticket transcript supplied with the solve notification.
- **FR-026**: Site administrators MUST be able to enable or disable the feature. Desk creation and agent or lead group changes MUST be auditable, and desk setting changes, ticket status changes, assignments, macro applications, and participant changes MUST be recorded with their actor.
- **FR-027**: Reporting for authorized site administrators and desk leads MUST include tickets by status, SLA breaches, first-response time, and satisfaction ratings by agent.
- **FR-028**: Only site administrators may create desks and select agent and lead groups; leads may change desk settings; agents and leads may work tickets and manage macros; customer portal users may access only their own requester or participant tickets.

### Key Entities *(include if feature involves data)*

- **Desk**: A support operation associated with an incoming group, agent and lead teams, ticket-reference prefix, service targets, portal branding, and trusted file hosts.
- **Ticket**: A customer conversation with a stable desk reference, status, priority, assignee, requester, SLA deadline, tags, related messages, and resolution state.
- **Participant**: A requester-side person included in a ticket conversation, with access and notification rights that can be removed.
- **Internal note**: A staff-only message associated with a ticket and excluded from all customer-facing views and messages.
- **Macro**: A shared named response and ordered set of ticket actions, with an editor attribution.
- **SLA rule**: A desk condition and target that can prompt a macro action when a ticket meets the condition.
- **Portal sign-in link**: A short-lived, single-use credential that grants portal access for an eligible ticket requester or participant without forum sign-in.
- **Ticket event**: An attributed record of meaningful changes to ticket status, assignment, macros, participants, and desk settings.
- **Satisfaction response**: A Good or Bad rating and optional comment associated with a solved ticket.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At Northwind, fewer than 3% of customer replies create duplicate tickets, down from the measured 23% baseline.
- **SC-002**: Median agent clicks per solved ticket fall from 9 to 4 at Northwind and Kestrel.
- **SC-003**: During release-day demand, 95% of requester portal pages load in under 300 milliseconds, including a surge of 5,200 page views within 20 minutes.
- **SC-004**: More than 15% of solved-ticket recipients submit a satisfaction rating.
- **SC-005**: In usability validation, at least 90% of requesters can find the status and latest public update for a ticket without contacting an agent.
- **SC-006**: In acceptance validation, 100% of test internal notes remain absent from requester and participant emails and portal views.
- **SC-007**: In acceptance validation, 100% of ticket-reply cases with a valid matching thread or supported subject reference are associated with the intended ticket.

## Assumptions

- The ticket prefix is fixed after the first ticket is created so references already sent to customers remain valid. A prefix may be selected during desk creation.
- SLA targets use continuous 24/7 elapsed time in v1; business-hour calendars are deferred.
- The desk's automatic closure default is 14 days after a ticket is solved. Tickets that close remain visible in portal history without requiring a separate filter.
- The PDF transcript is the v1 transcript format, for both agent export and solve notifications.
- Satisfaction results are visible to desk leads and site administrators in aggregate reporting; individual agent ratings are included in authorized reporting for leads and site administrators.
- A reply received on or before the 14-day solve anniversary reopens the ticket; a later reply creates a linked ticket.
- Trusted file hosts listed in the PRD, plus hosts explicitly added by leads, are the only hosts eligible for linked-file retrieval. Failed or over-limit downloads do not block the email from being recorded.
- Only the requester and current participants can use the portal to read or reply to a ticket. Agents and leads work from the authenticated desk interface or email.
- Live chat, phone, social channels, AI triage or drafting, a customer-facing knowledge base, separate desk domains, and agent licensing are outside v1 scope.
- Existing group inbox behavior remains available until a lead explicitly converts conversations or the desk processes new inbound mail.
