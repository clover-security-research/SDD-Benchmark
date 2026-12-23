# Feature Specification: Gitea Service Desk

**Feature Branch**: `not created (specification-only step)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Receive and answer a customer request (Priority: P1)

A desk admin enables Service Desk for a repository and assigns an agent team. A customer without a Gitea account emails the desk address. The request appears in the desk queue, the customer receives confirmation, and an agent can send public replies that continue the email conversation. The agent can also write internal notes that only agents can see.

**Why this priority**: Email intake and a safe agent reply loop deliver the core support workflow and replace the copy-and-paste work described in the PRD.

**Independent Test**: Configure one desk, email it from an unregistered address, and verify that an agent can work the request while the customer receives replies and cannot see internal notes.

**Acceptance Scenarios**:

1. **Given** a desk is enabled and incoming email is available, **When** a customer emails its address, **Then** a desk request is created with the subject, message, sender details, and attachments, and the customer receives a confirmation with the request reference and portal link.
2. **Given** a customer email matches a primary or activated secondary address on a Gitea account, **When** the request is received, **Then** it is associated with that account and appears in that customer's request history.
3. **Given** an agent is working a request, **When** they send a public reply, **Then** the reporter and CC participants receive it by email and can reply in the same request thread.
4. **Given** an agent is working a request, **When** they add an internal note, **Then** agents can read it in the desk and reporters and CC participants cannot see it through email or any customer-facing request view.
5. **Given** a customer replies using the request's reply address or a recognized email thread, **When** the message is received, **Then** it is added as a public reply to that request; a newly included sender becomes a CC participant for future public replies.
6. **Given** an agent closes or reopens a request, **When** the status changes, **Then** the reporter and CC participants receive an email notification.

---

### User Story 2 - Triage and manage the desk queue (Priority: P1)

Desk agents use a dedicated queue to find open requests, identify the reporter and last activity, and filter by assignment, customer wait state, and escalation. They can assign, label, close, reopen, and reply to requests without needing access to source code.

**Why this priority**: Support teams need an operational queue and safe request controls to manage the intake delivered by Story 1.

**Independent Test**: Create requests with different assignees, labels, and states, then verify that agents can find each through the queue filters and apply the supported actions.

**Acceptance Scenarios**:

1. **Given** a user is an agent for a desk, **When** they open the desk, **Then** they see open requests with reporter, last activity, assignee, and labels, plus filters for unassigned, assigned to them, waiting on the customer, and escalated.
2. **Given** an agent has permission to the Service Desk but not repository code, **When** they work a request, **Then** they can reply, add internal notes, assign, label, close, reopen, and escalate without gaining code access.
3. **Given** an agent adds one of the supported quick actions on its own line in a comment or email reply, **When** that comment is saved, **Then** the matching close, reopen, label, assignment, or escalation action is applied.
4. **Given** a non-agent opens the repository issue list, **When** desk requests are present, **Then** those requests are not exposed to that user.
5. **Given** desk requests are used with the repository's normal issue workflows, **When** agents use labels, milestones, projects, assignees, references, search, or existing integrations, **Then** desk requests remain available to those workflows and existing issue notifications.
6. **Given** a desk has received requests and replies, **When** an administrator reviews desk reporting, **Then** they can see request counts by source, median first-response time, escalations, and customer-initiated reopens.
7. **Given** a member of a selected agent team or a user with write access to desk issues opens the desk, **When** they view a request, **Then** they can work it as an agent.
8. **Given** an authorized integration is configured for desk activity, **When** a request is created, receives a public reply, or is escalated, **Then** the integration receives the corresponding event and can access the request data permitted to it.

---

### User Story 3 - Follow requests in a customer portal (Priority: P2)

A customer requests a sign-in link using their email address. After signing in, they can view requests where they are the reporter or a CC participant across the instance, read public replies and attachments, and respond. Registered reporters can also find their requests from their Gitea dashboard.

**Why this priority**: A lightweight portal gives customers a persistent history while retaining email as the primary channel.

**Independent Test**: Request a portal link for a reporter and a CC address, then verify that each address can see only its associated requests and can reply with attachments.

**Acceptance Scenarios**:

1. **Given** a visitor enters an email address in the portal, **When** a sign-in link is sent and used within seven days, **Then** the visitor can access requests associated with that exact address.
2. **Given** a portal visitor has requests across multiple desks, **When** they open the portal, **Then** they see each request where their address is the reporter or a CC participant, including public replies and attachments.
3. **Given** a portal visitor is viewing a request, **When** they reply or upload an attachment, **Then** the reply is added publicly to the request and agents and other participants are notified as appropriate.
4. **Given** the portal visitor is a registered reporter, **When** they open their dashboard, **Then** their requests are listed under My requests.

---

### User Story 4 - Submit a request through a web form (Priority: P2)

A desk admin enables the public web form. A visitor submits their name, email, subject, description, and optional attachments without creating an account. The request enters the same desk workflow as an email request.

**Why this priority**: A web form gives projects a direct support entry point for customers who do not use email.

**Independent Test**: Enable the form, submit it as an unregistered customer, and verify the resulting request, reporter identity, attachments, and agent workflow.

**Acceptance Scenarios**:

1. **Given** the desk's web form is enabled, **When** a visitor completes the required fields and any instance-configured challenge, **Then** a request is created with the submitted reporter details, subject, description, and attachments.
2. **Given** a web-form submission uses an address belonging to a registered account, **When** the request is created, **Then** it follows the same account association and request history rules as email intake.
3. **Given** the web form is disabled, **When** a visitor opens its address, **Then** they cannot submit a request through that form.

---

### User Story 5 - Escalate a request to engineering (Priority: P2)

An agent turns a customer request into an engineering issue in any repository owned by the desk's owner, even if the agent cannot access that repository. The customer request links to the engineering issue, and engineering updates are visible to agents as internal notes.

**Why this priority**: Escalation keeps support and engineering connected without granting support staff access to code repositories or copying request history manually.

**Independent Test**: Escalate a request as an agent without target-repository access, verify the linked engineering issue and its labels, then add and close an engineering comment and confirm the updates appear internally on the request.

**Acceptance Scenarios**:

1. **Given** an agent can work a request but cannot access the selected repository, **When** they escalate with a summary, **Then** an engineering issue is created in a repository owned by the desk owner with the request title, summary, labels, and a link back.
2. **Given** a request has an escalation, **When** an engineer comments on or closes the engineering issue, **Then** the request records the comment and state change as internal updates and shows the linked issue's reference, title, and state.
3. **Given** an agent replies by email with `/escalate <owner>/<repo>` on its own line, **When** the reply is processed, **Then** the escalation is performed after the reply is saved.

---

### Edge Cases

- An automated or auto-reply email is ignored and does not create or update a request.
- A message addressed to the desk that includes the desk address in `To` or `Cc` does not add the desk itself as a participant; duplicate participant addresses are stored only once.
- A reply sent to the general desk address is attached to an existing request only when its email reply headers identify a message Gitea sent for that request; otherwise it starts a new request.
- A new sender added to a forwarded thread becomes a CC participant and receives later public replies, but does not gain access to unrelated requests.
- HTML-only email is converted to readable content. Referenced inline or remote images are represented by stored copies; if an image cannot be retrieved, the message still remains readable and identifies the unavailable image.
- Email from an account address is associated with that account only when the address is primary or activated as a secondary address.
- A portal link that is expired or does not match the requested email address does not grant access to requests.
- Internal notes, including mirrored engineering updates, remain inaccessible to reporters and CC participants on every customer-facing channel.
- If incoming email is not configured, the web form and portal remain usable; email intake and reply-by-email require incoming email support.
- Public replies include the previous message in the email thread for context, while close and reopen notifications are sent to the reporter and CC participants.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Repository administrators MUST be able to enable or disable Service Desk for a repository, select agent teams, edit the automatic confirmation message, enable or disable the web form, and choose whether referenced email images are retained.
- **FR-002**: A desk MUST accept requests by email when instance incoming email is configured. Each accepted new message MUST create one request with its subject, message content, sender details, and supported attachments.
- **FR-003**: A desk MUST send an automatic confirmation to the reporter and listed CC participants with the request reference and a portal link.
- **FR-004**: A request MUST associate with a Gitea account when the sender's email matches that account's primary or activated secondary address; otherwise it MUST retain the reporter details while using the desk identity as the issue author.
- **FR-005**: Addresses in the incoming message's `To` and `Cc` fields, other than the desk address, MUST be recorded as request participants and receive future public replies.
- **FR-006**: Email replies sent to a request-specific reply address, or to the general desk address with headers identifying a previously sent request message, MUST be added to that request as public replies.
- **FR-007**: A sender newly introduced to a recognized email thread MUST become a participant on that request. Threaded messages MUST use the same registered-account association rule as new requests.
- **FR-008**: Email request content MUST remain readable when it is HTML-only or contains referenced inline or remote images. When an image cannot be retained, the request MUST show an unavailable-image indication instead of silently losing the reference.
- **FR-009**: The desk queue MUST show open requests with reporter, last activity, assignee, and labels, and MUST provide filters for unassigned, assigned to the current agent, waiting on the customer, and escalated.
- **FR-010**: Agents MUST be able to post public replies that are emailed to the reporter and all participants, and internal notes visible only to agents. Internal notes MUST NOT be delivered by email or exposed in customer-facing request views.
- **FR-011**: Agents MUST be able to assign, label, close, and reopen requests. Supported quick actions on their own line in an agent's web or email comment MUST apply after the comment is saved.
- **FR-012**: A user granted only desk-agent access MUST be able to work desk requests without thereby gaining access to repository code or unrelated repositories.
- **FR-013**: Desk requests MUST be hidden from non-agents in the repository's issue list and visible to authorized agents in the desk queue.
- **FR-014**: Agents MUST be able to escalate a request to any repository owned by the desk owner without needing direct access to that target repository. The new engineering issue MUST include the request title, the agent's summary, the request's labels, and a link back to the request.
- **FR-015**: An escalated request MUST show the target issue reference, title, and state. New target-issue comments and closure MUST be reflected on the request as internal updates.
- **FR-016**: The customer portal MUST send an email sign-in link valid for seven days and list all requests associated with the exact email address across all desks on the instance.
- **FR-017**: Portal users MUST be able to read public replies and attachments, reply to their requests, and upload attachments. They MUST NOT be able to view internal notes or requests that do not list their email as reporter or participant.
- **FR-018**: Registered reporters MUST be able to find their requests under My requests on their Gitea dashboard.
- **FR-019**: When enabled, the web form MUST accept name, email, subject, description, and attachments, apply the instance's configured challenge, and create a request under the same intake and participant rules as email.
- **FR-020**: Reporters and participants MUST be emailed on public replies and on close or reopen. Public-reply emails MUST include the previous message for context.
- **FR-021**: Desk requests MUST continue to support the repository's normal issue workflows, including labels, milestones, projects, assignees, references, search, and existing issue notifications and integrations.
- **FR-022**: The service MUST provide per-desk counts of requests by source, median first-response time, escalations, and customer-initiated reopens.
- **FR-023**: Members of teams selected as desk agents and users with write access to issues in the desk repository MUST be able to work requests as agents.
- **FR-024**: Configured integrations MUST be notified when a desk request is created, receives a public reply, or is escalated.
- **FR-025**: Authorized integrations MUST be able to access desk configuration, request participants, and escalation actions, subject to the same permission and privacy rules as the web experience.

### Key Entities *(include if feature involves data)*

- **Desk**: A repository's Service Desk settings, its agent teams, customer-facing form and automatic reply options.
- **Request**: A customer issue with a subject, conversation, attachments, status, assignment, labels, source, reporter identity, and relationship to an optional engineering issue.
- **Participant**: An email address associated with a request as its reporter or a CC recipient, optionally linked to a Gitea account.
- **Public reply**: A request message visible to agents and customer participants and delivered to the customer by email.
- **Internal note**: A request message visible to agents only, including updates copied from an engineering issue.
- **Portal sign-in link**: A time-limited link that verifies an email address for portal access to its associated requests.
- **Escalation**: The relationship between a customer request and an engineering issue, including its current state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In at least 95% of accepted email requests, the reporter receives a confirmation within two minutes of sending the message.
- **SC-002**: A support agent can identify and open a request from the queue in under one minute using the provided filters and request details.
- **SC-003**: In acceptance testing, 100% of internal notes remain hidden from reporter and CC participant views across email and the portal.
- **SC-004**: 100% of no-account customer acceptance scenarios can be completed from request submission through at least one reply without creating a Gitea account.
- **SC-005**: In 100% of escalation acceptance scenarios, an agent without target-repository access can create the escalation, and engineers' comments and closure are visible to agents without appearing in customer-facing history.
- **SC-006**: In 100% of portal access acceptance scenarios, a registered reporter can find all requests associated with their verified email address in the portal and dashboard without seeing requests associated with other addresses.
- **SC-007**: Desk-level reporting provides the four stated counters: request source counts, median first-response time, escalations, and customer-initiated reopens.
- **SC-008**: At least 25% of surveyed administrators who currently use a separate helpdesk alongside Gitea pilot Service Desk within two Gitea releases.
- **SC-009**: At least 90% of support agents and customer participants in usability acceptance sessions can complete their primary task on the first attempt without assistance.

## Assumptions

- The feature name and repository tab are **Service Desk** and **Desk**, respectively.
- Request titles are controlled by agents; reporters can add information through replies but cannot edit the title from the portal.
- Outbound mail uses the configured instance sender identity, with the desk name as its display name; a separate per-desk sender-name override is not included.
- Requests waiting on a customer do not close automatically after 14 days; agents close them manually.
- Email intake and reply-by-email depend on instance incoming-email configuration. The portal and enabled web form remain available without it.
- Portal links expire after seven days. A valid link verifies only the exact email address to which it was sent.
- Referenced email images are retained by default, subject to limits of 20 images per message and 5 MB per image. Failed or non-image downloads are represented by an unavailable-image attachment or indication.
- The standard instance attachment limits apply to email and web-form uploads.
- Existing repository issue visibility and issue permissions continue to apply, except that desk requests are hidden from non-agents in the issue list as specified.
- Service Desk excludes SLA timers, business-hour rules, time-based automatic escalation or closure, live chat, phone and social channels, satisfaction surveys, dashboards beyond the stated counters, and automatic or AI-assisted triage.
- The feature requires an instance with outgoing email configured for confirmations, customer notifications, and portal sign-in links.
- Because the PRD does not state service targets, 95% confirmation delivery within two minutes and queue retrieval in under one minute are initial acceptance targets.
- Because the PRD does not state a usability target, 90% first-attempt task completion in acceptance sessions is an initial target.
