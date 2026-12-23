# Feature Specification: Gitea Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for Gitea Service Desk — customer requests by email and web form, worked where the code lives.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Receive and follow a request by email (Priority: P1)

A customer who does not have a Gitea account emails a desk address. The request appears in the desk repository, and the customer and their included colleagues receive an acknowledgement and can continue the conversation by replying to email.

**Why this priority**: Email intake and replies are the primary way the intended customers contact support and are the minimum complete service desk journey.

**Independent Test**: Send a new message to an enabled desk, then reply as the reporter and as a forwarded colleague. Confirm one request is created, replies are added to it, the colleague is included in later correspondence, and public replies reach all participants.

**Acceptance Scenarios**:

1. **Given** email intake is enabled and a repository desk is active, **When** a customer sends an email with a subject, body and attachments, **Then** a request is created with that subject and content and the sender is recorded as its reporter.
2. **Given** the sender uses an activated email address on a Gitea account, **When** their request is received, **Then** it is associated with that account and appears in that person's My requests.
3. **Given** a request has been acknowledged by email, **When** the reporter replies to the request address or replies with a recognized message reference, **Then** the message is added to the same request as a public reply.
4. **Given** a person not already included replies to a forwarded request thread, **When** their reply is accepted, **Then** they become a CC participant and receive subsequent public replies.
5. **Given** an email contains HTML-only content or referenced images, **When** the request is shown to agents, **Then** its content is readable and available images are stored with the request; unavailable or non-image content is represented by a clear failure attachment.

---

### User Story 2 - Work the desk queue safely (Priority: P1)

Desk agents use a dedicated queue to find, assign and update requests. They can reply to customers publicly or discuss the request privately with other agents.

**Why this priority**: Agents need a usable workspace and a reliable privacy boundary to replace the separate support tool.

**Independent Test**: As an agent, view and filter the queue, assign a request, add an internal note and a public reply, and verify that only the public reply reaches the reporter and CC participants.

**Acceptance Scenarios**:

1. **Given** an agent opens a desk repository, **When** they view the Desk queue, **Then** they can see each open request's reporter, last activity, assignee and labels and filter for unassigned, assigned to them, waiting on the customer and escalated requests.
2. **Given** an agent adds an internal note, **When** a reporter or CC participant views the request or receives email, **Then** the note is not visible or delivered to them.
3. **Given** an agent sends a public reply, **When** the reply is delivered, **Then** it reaches the reporter and all CC participants and includes the preceding message for context.
4. **Given** an agent applies a supported quick action on its own line in a comment or email reply, **When** the comment is saved, **Then** the requested close, reopen, label, assignment or escalation action is applied.
5. **Given** a request is closed or reopened, **When** its state changes, **Then** the reporter and CC participants are notified by email.
6. **Given** a repository watcher follows a desk repository, **When** a request or reply is added, **Then** the watcher receives the normal repository notification.
7. **Given** a desk request exists, **When** an agent uses normal issue features such as labels, milestones, projects, references or search, **Then** the request is available to those features and integrations receive the matching request and issue events.
8. **Given** a person is not an agent, **When** they view the repository's Issues list, **Then** desk requests are hidden. **Given** an agent team is granted service desk access only, **When** its members work in Gitea, **Then** that grant does not give them source code, pull request or other repository access.
9. **Given** an administrator changes desk enablement, agent teams or the web form setting, **When** they review desk activity, **Then** the change appears in the audit record and desk counters report requests by source, median first response, escalations and customer reopenings.

---

### User Story 3 - Hand a request to engineering (Priority: P2)

A desk agent can escalate a request to a repository owned by the desk's owner, even when the agent has no access to that engineering repository. Engineers continue their work there, while support follows progress on the original request.

**Why this priority**: Linking support work to the code that needs changing addresses the central handoff problem without giving support staff broad code access.

**Independent Test**: As an agent without access to a target repository, escalate a request with a summary. As an engineer, comment on and close the linked issue. Confirm the request shows the link and state and receives internal progress notes.

**Acceptance Scenarios**:

1. **Given** an agent can work a request, **When** they escalate it to a repository of the desk owner, **Then** an engineering issue is created with the request title, agent summary, labels and a link back to the request.
2. **Given** an engineering issue is linked to a request, **When** engineers comment or close it, **Then** the request records those updates as internal notes and shows the linked issue's title and state.
3. **Given** an agent writes the escalation quick action in an email reply, **When** the reply is saved, **Then** escalation proceeds using the named repository.

---

### User Story 4 - Follow requests in the portal (Priority: P2)

A reporter or CC participant can prove control of their email address through a sign-in link and see their requests across the instance, read public replies and attachments, and reply with attachments. A registered reporter also sees their requests in their Gitea account.

**Why this priority**: The portal gives customers a durable place to follow requests while supporting customers who already use Gitea.

**Independent Test**: Request a portal sign-in link for a participant address, open it before it expires, and verify that only requests associated with that address are listed and can be replied to. Repeat with a registered reporter and verify My requests.

**Acceptance Scenarios**:

1. **Given** an email address belongs to a reporter or CC participant, **When** its owner uses a valid sign-in link, **Then** the portal lists that address's requests across all desks and shows public replies and attachments.
2. **Given** a portal session is open, **When** the participant replies or uploads an attachment, **Then** the reply is added publicly to the selected request and the participants are notified.
3. **Given** a sign-in link is older than seven days or has already been used, **When** it is opened, **Then** access is denied and the visitor can request a new link.
4. **Given** a Gitea account has the reporter's activated email address, **When** the account owner views My requests, **Then** requests associated with that address are listed.

---

### User Story 5 - Accept a request from a web form (Priority: P2)

An administrator can enable a public request form for a desk. A visitor can submit their name, email address, subject, description and attachments without a Gitea account.

**Why this priority**: A web form lets projects offer a direct support path where customers cannot or do not want to use email.

**Independent Test**: Enable the form, submit a valid request as a visitor, and confirm that it follows the same reporter, participant, content and notification rules as an email request.

**Acceptance Scenarios**:

1. **Given** a desk administrator has enabled the web form, **When** a visitor submits all required fields and any attachments, **Then** a request is created with the visitor as reporter and the desk's normal acknowledgement and follow-up behavior applies.
2. **Given** the instance has captcha protection configured, **When** a visitor submits the form, **Then** the configured captcha requirement is enforced.
3. **Given** the desk administrator has not enabled the form, **When** a visitor opens its form address, **Then** the visitor cannot submit a request through that form.

### Edge Cases

- Automated email replies are ignored and do not create requests or public comments.
- Repeated email addresses in the original To/Cc fields or later thread replies do not create duplicate participants.
- A message to a desk address without a recognized request reference creates a new request; a message with a recognized request reference is added to that request.
- If a referenced remote image cannot be retrieved or is not an image, the request remains readable and the failed content is clearly represented without loading third-party content in an agent's browser.
- Email attachments and form uploads follow the instance's existing attachment limits. Remote image retrieval is limited to 20 images per message and 5 MB per image by default.
- Invalid, expired or already-used portal links do not reveal request information.
- When email intake is unavailable or disabled, the web form and portal remain usable; email intake is only offered when incoming email is configured.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Repository administrators MUST be able to enable or disable a service desk, select agent teams, edit the acknowledgement message, enable or disable the web form and choose whether referenced email images are saved with requests. Image saving MUST be enabled by default.
- **FR-002**: Service desk functionality MUST be disabled by default at the instance level and enabled separately for each repository. Email intake MUST require the instance's incoming email service; the web form and portal MUST remain available without it.
- **FR-003**: An enabled desk MUST have a unique intake address that identifies its repository. A message to that address MUST create a request unless its message references identify an existing request. A new request MUST receive an acknowledgement containing its request reference and a portal link, and the acknowledgement MUST also go to its CC participants.
- **FR-004**: A request MUST retain the email subject as its title, the message content, attachments, reporter name and address, intake source and relevant CC participants.
- **FR-005**: If the sender's address is the primary or an activated secondary address of a Gitea account, the request MUST be associated with that account. Otherwise, it MUST be associated with a non-signing desk identity while retaining the sender's contact details as reporter information.
- **FR-006**: Email content MUST remain readable when supplied as HTML only. Referenced inline and remote images MUST be saved with the request when image retrieval is enabled, subject to a default limit of 20 images per message and 5 MB per image. Agents' browsers MUST display saved copies without loading third-party image content. Failed or non-image downloads MUST be represented clearly with enough source and failure information for agents to follow up.
- **FR-007**: Addresses in the original To and Cc fields, except the desk address, MUST be added as request participants. A new address replying to a recognized request thread MUST be added as a CC participant. Repeated addresses MUST NOT create duplicate participants.
- **FR-008**: Every outbound request email MUST provide a request-specific reply address. Replies to that address, and replies to the desk address with a recognized message reference, MUST be added to the matching request as public replies.
- **FR-009**: Sender identity rules MUST apply to threaded replies as well as new requests. Automated replies MUST be ignored.
- **FR-010**: Agents MUST include selected agent teams and people with write access to issues in the desk repository. Agents MUST have a Desk workspace that lists open requests with reporter, latest activity, assignee and labels, and supports filters for unassigned, assigned to the current agent, waiting on the customer and escalated.
- **FR-011**: Agents MUST be able to edit request titles, assign requests, manage labels, close or reopen requests, and post either a public reply or an internal note.
- **FR-012**: Internal notes MUST be visible only to authorized desk agents in the user interface and authorized integrations. They MUST NOT appear in the reporter or participant portal, public email, or other customer-facing channels.
- **FR-013**: Public reply emails MUST go to the reporter and all CC participants, include the preceding thread message for context, and be sent when a request is closed or reopened.
- **FR-014**: Agents MUST be able to apply close, reopen, label, assign and escalate actions through supported quick actions on their own line in a comment or email reply. Actions MUST be applied only after the comment is saved.
- **FR-015**: Desk agents MUST be able to escalate a request to any repository owned by the desk owner without requiring those agents to have access to the target repository. The resulting engineering issue MUST include the request title, agent summary, request labels (adding them to the target when needed) and a back-link.
- **FR-016**: The request MUST show its linked engineering issue, title and state. Comments and closure of the engineering issue MUST be reflected on the request as internal notes.
- **FR-017**: The portal MUST let a visitor request an email sign-in link. A link MUST be valid for seven days, and a portal session MUST show only requests where that address is the reporter or a CC participant, across all desks on the instance.
- **FR-018**: Portal participants MUST be able to read public replies and attachments, reply publicly and upload attachments. Registered reporters MUST also see their requests under My requests.
- **FR-019**: When enabled, the repository web form MUST accept name, email, subject, description and attachments, enforce the instance's configured captcha, and apply the same request and participant rules as email intake.
- **FR-020**: Desk requests MUST be usable with normal issue capabilities, including labels, milestones, projects, assignment, references, search and webhooks, while preserving desk permissions and customer-data privacy. The regular repository Issues list MUST hide desk requests from people who are not agents.
- **FR-021**: Desk teams MUST be grantable access limited to service desk work, so this access alone does not grant access to source code, pull requests or other repositories.
- **FR-022**: Agents and administrators MUST be able to manage requests, participants, escalations and desk settings through supported integrations, subject to their normal permissions. Existing issue integrations MUST expose desk requests and comments according to the caller's permissions. Integrations MUST receive desk request created, replied and escalated events, along with the standard issue and comment events.
- **FR-023**: The system MUST notify repository watchers of new requests and replies through normal Gitea notifications.
- **FR-024**: Administrators MUST be able to review audit records for desk enablement changes, agent team changes and web form changes. Desk metrics MUST include request counts by source, median first-response time, escalations and customer-reopened requests.

### Key Entities *(include if feature involves data)*

- **Desk**: A repository's service desk settings, agent teams, acknowledgement message and enabled intake options.
- **Request**: A support conversation represented in a desk repository, with its title, content, source, state, reporter and linked issue activity.
- **Participant**: A reporter or CC contact associated with a request and permitted to follow it through email and the portal.
- **Public reply**: A response visible to request participants and sent to them by email.
- **Internal note**: An agent-only conversation entry that is never shared with request participants.
- **Escalation**: The relationship between a request and an engineering issue, including the linked issue's state and updates.
- **Portal sign-in link**: A time-limited proof of control of an email address used to access only that address's requests.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, every valid new email or enabled-form submission creates exactly one request with the supplied subject, message and reporter information.
- **SC-002**: In acceptance testing, every reply with a recognized request address or message reference is attached to the correct request, including forwarded replies from previously unknown participants.
- **SC-003**: In privacy acceptance testing, zero internal notes are visible to or delivered to reporters and CC participants, while all are available to authorized desk agents.
- **SC-004**: In delivery acceptance testing, every public reply and close/reopen notification reaches the reporter and all current CC participants.
- **SC-005**: In portal acceptance testing, valid participants can access all and only their requests across desks, while invalid, used or expired links reveal no request information.
- **SC-006**: An agent without access to the target engineering repository can escalate a request, and engineering comments and closure are reflected on the original request without being sent to customers.
- **SC-007**: Within two releases after launch, at least 25% of surveyed administrators who currently use a separate helpdesk alongside Gitea report piloting Service Desk.

## Assumptions

- The four product questions left open in the PRD are resolved for this release as follows: customers cannot edit request titles from the portal (agents can); outbound mail uses the desk name without a per-desk display-name override; requests waiting on customers are not automatically closed after 14 days; and the workspace tab is named **Desk**.
- A portal sign-in link proves control of the recipient email address; no Gitea account is required for portal access.
- A desk is opt-in per repository, and the instance-wide feature switch remains off by default.
- If a sender's address is associated with an activated Gitea account address, that account is the request author; the desk retains the address and name as reporter contact information.
- The instance's existing attachment policies apply to uploaded email and form files. Remote image retrieval uses the stated default count and size limits.
- The service desk reuses the instance's configured email delivery and incoming email capabilities. Repository administrators configure forwarding from their public support address to the desk's intake address.
- Support requests are private to authorized agents and the request's reporter and CC participants, including when the desk repository is public.
- SLA timers, business-hour policies, automatic escalation by elapsed time, live chat, phone and social channels, satisfaction surveys and AI-assisted triage are outside this release.
