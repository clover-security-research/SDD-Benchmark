# Feature Specification: Support Desk

**Feature Branch**: Not created (specification-only step)

**Created**: 2026-12-22

**Status**: Draft

**Input**: Approved product requirements document, “Support Desk: run customer support from a Discourse group inbox” (v1.3)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Handle a customer conversation as a ticket (Priority: P1)

A customer emails a desk address and receives a numbered request. Replies from the customer, colleagues, and agents stay with the correct conversation even when a mail client omits reply headers. Agents can work the same ticket in the forum or by email, with status, priority, assignee, and service target visible to the team.

**Why this priority**: A stable, correctly threaded ticket is the foundation for every other Support Desk capability and addresses the largest reported customer problem.

**Independent Test**: Send an email to a desk address, reply using a subject reference without reply headers, then update and answer the ticket as an agent. Confirm that the conversation remains one ticket, has a stable reference, and reflects the agent’s changes.

**Acceptance Scenarios**:

1. **Given** an enabled desk with an incoming address, **When** a previously unknown customer emails it, **Then** one ticket is created with the next desk reference, New status, Normal priority, and the sender as requester.
2. **Given** an inbound message matches a ticket’s email headers or contains that desk’s reference in its subject, **When** the message arrives, **Then** it is added to that ticket even if the group’s unknown-sender reply setting would otherwise reject it.
3. **Given** a message contains an unrecognized reference or a reference belonging to another desk, **When** it arrives without matching reply headers, **Then** it does not attach to an unrelated ticket and starts a new ticket.
4. **Given** an agent is a member of the desk’s agent or lead group, **When** they reply by email or in the ticket, **Then** the reply is attributed to that agent and does not add them as a customer participant.
5. **Given** an agent changes a ticket’s status, priority, or assignee, **When** another agent opens the ticket, **Then** the updated values and ticket reference are visible.
6. **Given** a lead converts existing group conversations, **When** the conversion completes, **Then** each selected conversation receives a ticket reference in conversation creation order and existing conversations not selected remain unchanged.

---

### User Story 2 - Let requesters manage their requests without a forum account (Priority: P1)

A requester or invited participant can use an emailed sign-in link to view their own open and past requests, follow public replies and files, send a reply, or mark a request solved. The portal does not sign them into the forum or expose internal discussion.

**Why this priority**: Customer history is a leading request, and the portal must preserve the explicit privacy boundary between support access and forum membership.

**Independent Test**: Use an email address associated with a ticket to sign in to the portal, view and reply to that ticket, and verify that no forum sign-in or internal note is exposed. Repeat with an address that has no ticket and compare the initial response.

**Acceptance Scenarios**:

1. **Given** an email address has at least one ticket, **When** its owner requests a sign-in link, **Then** they receive a single-use link that expires after 30 minutes and grants portal access for 30 days after use.
2. **Given** an email address has no ticket, **When** its owner requests a sign-in link, **Then** the response is indistinguishable from the response for an address with tickets and no usable link is sent.
3. **Given** a signed-in requester or participant, **When** they open their ticket list, **Then** they see only tickets where they are requester or participant, newest first, with 30 tickets per page and a visible status.
4. **Given** a signed-in requester or participant on a ticket, **When** they reply or mark it solved, **Then** the action is attributed to them and the ticket is updated.
5. **Given** a ticket contains internal notes, **When** a requester or participant views the ticket or receives any ticket email, **Then** no internal note content is disclosed.
6. **Given** a portal user follows a portal sign-in link, **When** they visit other parts of the forum, **Then** they remain signed out of the forum and see no forum-only interface.

---

### User Story 3 - Work tickets from an email client (Priority: P1)

An agent away from the forum can reply to ticket email using their own identity and include simple commands to update the ticket, add an internal note, assign it, or apply a shared macro.

**Why this priority**: A substantial share of agents work from mobile email, and email-based work is a core promise of the feature.

**Independent Test**: Have an agent reply to a desk notification using each supported command, then confirm the ticket changes and the posted text contains only the reply content. Send the same command from a non-agent address and confirm it remains ordinary message text.

**Acceptance Scenarios**:

1. **Given** an agent or lead replies to a desk email, **When** the message is processed, **Then** the reply is attributed to that person and is treated as an agent action rather than a new customer participant.
2. **Given** an agent email begins with supported command lines, **When** the email is processed, **Then** the commands update the ticket and are removed from the posted reply text.
3. **Given** an agent email contains an unknown command, **When** it is processed, **Then** the unknown command is omitted from the public reply and described in an agent-only note.
4. **Given** a non-agent sends an email containing command-like lines, **When** it is processed, **Then** those lines are treated as ordinary customer text and no agent action is performed.
5. **Given** a desk receives an automatic reply or bounce, **When** it is recorded on a ticket, **Then** it does not change ticket status.

---

### User Story 4 - Use shared macros and service rules (Priority: P2)

Agents can create and reuse shared response macros that combine reply text with ticket actions. Leads can use the same macros in service rules, so repeat work is consistent even as the agent roster changes.

**Why this priority**: Macros address the repeated steps agents take on solved tickets and preserve team knowledge across staff changes.

**Independent Test**: Create a macro that inserts a personalized reply, changes status, adds a tag, assigns an agent, adds the requester to a group, and leaves an internal note. Apply it from the ticket, email, an authorized external integration, and a service rule; compare the outcomes.

**Acceptance Scenarios**:

1. **Given** an agent creates or edits a macro, **When** another agent views the desk’s macros, **Then** the same shared macro and its last editor are visible to them.
2. **Given** a macro contains supported placeholders, **When** an agent applies it, **Then** requester, ticket, and agent values are substituted into the reply text.
3. **Given** a macro contains ordered actions, **When** it is applied, **Then** its reply text and actions are applied in the configured order, including status, priority, tags, assignment, requester group membership, and internal note actions.
4. **Given** a macro is applied from the ticket, email, an authorized integration, or a service rule, **When** the application finishes, **Then** the same configured actions take effect in each case.
5. **Given** a macro adds a requester to a group, **When** the action completes, **Then** the requester receives the group membership and the membership change is recorded.
6. **Given** a lead configures a service rule for a ticket condition, **When** a ticket meets that condition, **Then** the selected macro is applied to that ticket.

---

### User Story 5 - Include colleagues and safely receive customer files (Priority: P2)

A requester can bring colleagues into a conversation by copying them on an email. Agents can review links to large files from approved hosts as ticket attachments without having to open an untrusted link themselves.

**Why this priority**: Participants keep the full customer team informed, while trusted file handling addresses large diagnostic files used by design partners.

**Independent Test**: Reply to a ticket while copying a colleague and include a link from a trusted host. Confirm the colleague is added and notified once, the file is attached when retrieval succeeds, and failures remain visible to agents only.

**Acceptance Scenarios**:

1. **Given** a customer email includes previously unknown people in From, To, or CC, **When** it is added to a ticket, **Then** eligible addresses are added as participants, subject to the existing staged-user limit.
2. **Given** a new participant is added, **When** the addition completes, **Then** they receive one message with the public conversation so far, attachment links, and a portal sign-in link.
3. **Given** a requester or agent removes a participant, **When** the removal completes, **Then** the participant no longer receives ticket email or has portal access to the ticket.
4. **Given** a requester or participant includes a link on a desk’s trusted host list, **When** the desk can retrieve a file of up to 250 MB, **Then** it is attached to the ticket and the original link remains in the message.
5. **Given** a desk lead adds or removes a trusted host, **When** a later customer message contains a link from that host, **Then** the desk follows the updated host list for that retrieval.
6. **Given** retrieval from a trusted file host fails, **When** retries are exhausted, **Then** agents receive an internal note with the URL and failure reason and the requester-facing content contains no such internal diagnostic note.

---

### User Story 6 - Configure and oversee a desk (Priority: P2)

Site administrators can create a desk from a group with an incoming address and choose its agent and lead groups. Leads can tune desk settings, review ticket activity, and oversee the queue. A ticket can be solved with a customer transcript and satisfaction rating.

**Why this priority**: Administrators and leads need the controls and visibility to operate the desk safely and measure whether it is improving support.

**Independent Test**: Create a desk, configure its settings as a lead, inspect role-specific ticket and satisfaction information, then solve a ticket and submit a satisfaction rating from the requester email.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** a site administrator selects an existing group with an incoming address and a lead group, **Then** a desk is created with a configurable ticket prefix and sequential references.
2. **Given** the feature is disabled, **When** the site is used, **Then** Support Desk is unavailable until a site administrator enables it.
3. **Given** a desk lead changes its service targets, portal branding, ticket prefix, trusted hosts, or auto-close setting, **When** the change is saved, **Then** the setting applies to the desk and the change is recorded.
4. **Given** a ticket is solved by an agent, service rule, macro, or requester, **When** the solve action completes, **Then** the requester and participants receive a solved notification with a public-only PDF transcript and one-click Good/Bad rating with optional comment.
5. **Given** a requester replies within 14 days after a ticket is solved, **When** the reply arrives, **Then** the ticket reopens; after that window, the reply starts a new linked ticket.
6. **Given** a solved ticket reaches its configured auto-close age, **When** the close condition is met, **Then** the ticket becomes Closed and remains visible in the requester’s ticket list.
7. **Given** agents and leads review desk activity, **When** they use their respective dashboards, **Then** they see queue and service measures permitted for their role; individual satisfaction details are restricted to leads and site administrators.
8. **Given** an agent exports a ticket transcript, **When** the PDF is prepared, **Then** it contains public replies and internal notes with their authors and timestamps.

## Out of Scope

- Live chat, phone, and social-media support channels.
- AI-drafted replies and AI triage.
- A customer-facing knowledge base.
- Separate domains or branding for multiple desks on one site.
- Billing or agent seat licensing.

## Edge Cases

- If a reply header matches one ticket but its subject includes another ticket reference, the message is routed by the matching reply headers; a subject reference is used only when no header match exists.
- If a sender address matches a primary or secondary email for an existing account, that account is used; otherwise the sender is represented by a staged user.
- When email headers contain desk addresses, site reply addresses, existing participants, or agents, those addresses are not added as new customer participants. The existing maximum staged users per email limit continues to apply.
- An automatic reply or bounce is recorded without changing ticket status, including when it contains a ticket reference.
- A ticket number is never reused. References remain stable if the desk prefix is later changed; the original prefix remains recognizable for existing tickets.
- A magic link that has expired or has already been used cannot create a portal session.
- A person who is removed as a participant loses portal access and stops receiving future ticket messages, unless they are independently the requester or another authorized agent.
- A failed linked-file retrieval is retried twice, after 5 minutes and 30 minutes; a successful later retry attaches the file, while exhaustion leaves an agent-only diagnostic note.
- Files larger than 250 MB or links from hosts not trusted by the desk are not fetched as attachments; the original customer message remains available.
- Internal notes are excluded from all requester and participant portal views, notifications, and transcript attachments, even though agent transcript exports include notes.
- Closing a ticket does not remove it from the portal ticket list; requesters can still review its public history.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A site administrator MUST be able to enable or disable Support Desk. It MUST be disabled by default.
- **FR-002**: A site administrator MUST be able to create one desk per existing group with an incoming email address and select a lead group.
- **FR-003**: Each desk MUST have a configurable ticket prefix, a sequential ticket reference, and a unique number for each ticket. References MUST never be reused and MUST appear in desk ticket lists, search results, portal views, and outbound email subjects.
- **FR-004**: A desk MUST represent each ticket as an existing group conversation and provide status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee, requester, participants, service due time, and tags.
- **FR-005**: A lead MUST be able to convert selected existing group conversations into tickets in conversation creation order without automatically converting all existing conversations.
- **FR-006**: For inbound mail, the desk MUST identify the sender by matching the From address against primary or secondary email addresses and MUST create a staged user when there is no match.
- **FR-007**: The desk MUST add an inbound message to an existing ticket when its reply headers match a message on that ticket, or, if no header match exists, when its subject contains a valid reference for that desk. Supported subject forms MUST include bracketed, unbracketed, and space-separated references, without regard to letter case.
- **FR-008**: A subject reference MUST match a ticket regardless of the group’s existing setting for replies from unknown senders. An unrecognized reference MUST NOT attach a message to an unrelated ticket.
- **FR-009**: When an inbound sender belongs to the agent or lead group, the desk MUST treat the sender as the acting agent, attribute their reply to them, and MUST NOT add them as a ticket participant.
- **FR-010**: Agent email MUST support first-line commands in the forms #note, #status pending|on-hold|solved, #priority low|normal|high|urgent, #assign @username|me, and #macro <macro name>. Recognized commands MUST be removed from public reply text; unknown commands MUST be ignored as actions and disclosed only in an agent-only note.
- **FR-011**: Command-like text from a sender outside the agent and lead groups MUST be treated as ordinary message content.
- **FR-012**: Automatic replies and bounces MUST be recorded without changing ticket status.
- **FR-013**: For each inbound ticket email, the desk MUST add eligible From, To, and CC addresses as participants, excluding desk and site reply addresses, existing participants, and agents, while respecting the existing staged-user limit.
- **FR-014**: A newly added participant MUST receive one notification containing the public conversation so far, oldest first, with attachment links and a portal sign-in link.
- **FR-015**: A requester or agent MUST be able to remove a participant. Removed participants MUST no longer receive future ticket messages or retain portal access solely by virtue of their participant status.
- **FR-016**: Agents and leads MUST be able to add internal notes to tickets. Internal notes MUST remain unavailable to requesters and participants in the portal, in all outbound email, and in customer transcript attachments.
- **FR-017**: An agent MUST be able to export a ticket transcript as a PDF containing all public replies and internal notes with authors and timestamps.
- **FR-018**: An agent MUST be able to create, edit, delete, and share macros with the desk. Each macro MUST show its last editor.
- **FR-019**: A macro MUST support optional reply text and the placeholders requester name, ticket reference, agent name, and ticket subject.
- **FR-020**: A macro MUST support ordered actions to set status or priority, add tags, assign to the applying agent or a named agent, add the requester to a selected group, and add an internal note.
- **FR-021**: Applying a macro from the ticket, agent email, an authorized integration, or a service rule MUST produce equivalent configured reply and action outcomes.
- **FR-022**: Macro group membership actions MUST use the site’s available groups and record the resulting membership change.
- **FR-023**: A requester or participant email containing a link on a desk’s trusted-host list MUST be eligible for file retrieval and attachment to the related reply when the file is no larger than 250 MB. The original link MUST remain in the reply.
- **FR-024**: A desk MUST include drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com, and app.box.com as trusted file hosts at launch. A lead MUST be able to add or remove trusted hosts.
- **FR-025**: Failed linked-file retrieval MUST generate an agent-only note with the URL and failure reason and MUST be retried after 5 minutes and 30 minutes.
- **FR-026**: A requester MUST be able to request a portal sign-in link by email. The response MUST be the same whether or not that address has a ticket; a link MUST be sent only when at least one ticket is associated with the address.
- **FR-027**: Portal sign-in links MUST be single-use and expire after 30 minutes. Using a valid link MUST grant a portal session for 30 days that is separate from forum sign-in.
- **FR-028**: A requester or participant MUST be able to see only tickets where they are the requester or participant, listed newest first with 30 tickets per page and a visible status.
- **FR-029**: A requester or participant MUST be able to view public replies and attachments, reply as themselves, and mark a ticket solved in the portal.
- **FR-030**: A requester or participant MUST NOT receive a forum login, appear signed in to the forum, or be treated as an active forum user solely through portal access.
- **FR-031**: The requester and participants MUST receive a solved notification when a ticket is solved, with a PDF transcript of public replies and a one-click Good/Bad satisfaction rating with an optional comment.
- **FR-032**: A ticket MUST reopen when a requester replies within 14 days after it is solved. A later reply MUST create a new ticket linked to the earlier one.
- **FR-033**: A solved ticket MUST automatically become Closed after the desk’s configured auto-close interval, which defaults to 14 days.
- **FR-034**: Requesters MUST be able to view closed tickets in their portal list without requiring a separate filter.
- **FR-035**: Leads MUST be able to configure desk service targets, portal title and logo, ticket prefix, trusted hosts, and auto-close interval.
- **FR-036**: The desk MUST record status changes, assignments, macro applications, participant changes, and lead setting changes with the responsible actor. Desk creation and agent/lead group changes MUST be recorded for site administrators.
- **FR-037**: Desk reporting MUST include ticket counts by status, service breaches, first-response time, and satisfaction results by agent. Identifiable individual satisfaction feedback MUST be visible only to leads and site administrators.
- **FR-038**: The feature MUST support authorized external clients in reading and updating tickets, adding internal notes, and applying macros.
- **FR-039**: A lead MUST be able to create service rules that apply a selected macro when a ticket meets a configured condition, including a status lasting for a configured period.
- **FR-040**: Service targets MUST use a 24-hour clock in v1; desks MUST NOT require configured business-hour calendars.
- **FR-041**: Agents and leads MUST be able to view tickets for their desk and perform the actions allowed by their role. Site administrators MUST be able to manage desks and view all desk tickets. Requesters and participants MUST be limited to portal access for tickets where they have a current requester or participant relationship.
- **FR-042**: The requester MUST receive an acknowledgement for a newly created ticket, and its subject MUST include the ticket reference. Public ticket replies and ticket notifications MUST be sent to the requester and current participants; internal notes MUST never be sent to them.
- **FR-043**: Agents MUST receive ticket notifications at their own email addresses and MUST be able to update a ticket by replying to a desk email, including a notification or a customer message forwarded back to the desk.

### Key Entities *(include if feature involves data)*

- **Desk**: A support operation based on an incoming group address, with agent and lead groups, ticket prefix, service targets, portal branding, trusted file hosts, and auto-close preference.
- **Ticket**: A numbered customer conversation with status, priority, assignee, requester, participants, service due time, tags, satisfaction response, and linked public or internal messages.
- **Requester**: The person who opened a ticket, represented by a matching existing account or a staged user.
- **Participant**: A colleague or other email recipient added to a ticket, with access limited to tickets where they participate.
- **Agent**: A member of the desk’s agent group who replies to customers, manages tickets, and uses macros.
- **Desk lead**: A member of the selected lead group who can perform agent work and manage desk settings.
- **Macro**: A shared named response and ordered set of ticket actions, with a record of its last editor.
- **Service rule**: A desk rule that applies a macro when a ticket meets a configured condition, such as remaining Pending for a specified period.
- **Portal sign-in link**: A single-use, time-limited means to establish portal access for an email address associated with a ticket.
- **Ticket event**: A record of a ticket or desk change and the actor responsible for it.
- **Satisfaction response**: A Good or Bad rating and optional comment associated with a solved ticket.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At Northwind, fewer than 3% of customer replies that refer to an existing ticket create a duplicate ticket, down from the reported 23% baseline.
- **SC-002**: At Northwind and Kestrel, the median agent clicks required to solve a ticket decrease from 9 to 4 or fewer.
- **SC-003**: During release-day bursts equivalent to 5,200 portal page views in 20 minutes, requester portal pages load in under 300 ms at the 95th percentile.
- **SC-004**: At least 15% of solved ticket recipients submit a satisfaction rating.
- **SC-005**: In acceptance exercises, all tested requester and participant views and outbound customer messages exclude internal notes, while agent transcript exports include them.
- **SC-006**: In acceptance exercises, agents can complete a ticket’s supported email-command actions without opening the forum, and command text does not appear in customer-facing replies.
- **SC-007**: In acceptance exercises, a requester can locate and reply to their ticket through the portal without creating or using a forum account.
- **SC-008**: In acceptance exercises, each supported macro entry point produces the same configured status, priority, tags, assignee, group-membership, and note outcomes.

## Assumptions

- **A-001**: The feature is shipped as an optional v1 capability and is disabled by default. Only sites eligible under the commercial availability stated in the PRD can enable it.
- **A-002**: Each desk is based on one existing group with an incoming address; its members are the agent group. One separately selected group is used for desk leads.
- **A-003**: A desk’s ticket prefix cannot be changed after its first ticket is created, avoiding references that no longer match prior emails. Existing references remain stable.
- **A-004**: Closed tickets are visible in the requester’s ticket list by default.
- **A-005**: Service targets use 24/7 elapsed time in v1. Business-hour calendars are deferred.
- **A-006**: Individual satisfaction comments and identifiable agent-level results are visible to leads and site administrators only; ordinary agents do not see identifiable individual feedback.
- **A-007**: Agent transcript exports include internal notes for authorized operational handoff. Customer-facing solved-email transcripts contain public replies only. This audience-specific transcript content resolves the PRD’s conflict between “every public reply and every internal note” and the requirement that internal notes never be emailed to requesters or participants.
- **A-008**: The auto-close interval defaults to 14 days after solve and can be changed by a lead. The 14-day reopen window remains fixed in v1.
- **A-009**: Existing primary and secondary email matching remains the identity source. Unknown email senders use staged users; portal access never creates a forum login.
- **A-010**: Existing group conversations are converted only when a lead explicitly selects the bulk conversion action; there is no automatic migration at desk creation.
- **A-011**: The trusted-host list is an explicit desk-level allowlist. Files above 250 MB or from other hosts are not fetched. The original message link remains available to agents and customers.
- **A-012**: The portal can be used by requesters and participants. A participant’s access derives only from current participation and is revoked when that participation is removed.
- **A-013**: Every supported macro action has the same visible outcome regardless of whether an agent, integration, or service rule invokes it; service-rule actions are attributed to the system where no human initiator exists.
