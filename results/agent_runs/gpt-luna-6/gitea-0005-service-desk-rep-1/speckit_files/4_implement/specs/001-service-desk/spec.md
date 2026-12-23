# Feature Specification: Gitea Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD for Gitea Service Desk — customer requests by email and web form, worked where the code lives.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Receive and answer customer requests (Priority: P1)

A customer without a Gitea account emails a desk address. The request appears in the desk queue, support agents can discuss it privately or reply to the customer, and the customer can continue the conversation by email.

**Why this priority**: This is the central service desk workflow and removes the need to copy customer conversations into a separate helpdesk.

**Independent Test**: Email a new request, confirm it appears in the desk queue with the sender and message, then send both an internal note and a public reply. Verify the customer and CC participants receive only the public reply and that an email reply is added to the same request.

**Acceptance Scenarios**:

1. **Given** a desk is enabled and incoming email is configured, **When** an unregistered customer emails its desk address, **Then** one desk request is created with the message subject, content, sender details, and any included CC participants, and the sender receives an acknowledgment with a way to follow the request.
2. **Given** an agent can access the desk, **When** they add an internal note, **Then** it is visible to agents and absent from customer email and portal views.
3. **Given** an agent adds a public reply, **When** it is sent, **Then** the reporter and CC participants receive it, including enough preceding conversation to understand the reply.
4. **Given** a customer or newly forwarded colleague replies to a request email, **When** the reply is received, **Then** it is added to the existing request and a newly participating sender is included in future public replies.

---

### User Story 2 - Submit and follow a request without an account (Priority: P1)

A customer submits a request through a desk's web form or opens a private portal session using an emailed sign-in link. They can see their own requests, read public replies and attachments, and respond without creating a Gitea account.

**Why this priority**: A web option and request portal make the service accessible to customers who do not use email for support and provide a consistent place to follow conversations.

**Independent Test**: Enable the web form, submit a request as an unregistered email address, request a portal link for that address, and verify that the visitor can read and reply to the request but cannot see requests belonging to another address.

**Acceptance Scenarios**:

1. **Given** a desk admin has enabled the web form, **When** a visitor provides their name, email, subject, description, and optional attachments, **Then** a request is created with the same participant, notification, and visibility behavior as an email request.
2. **Given** a visitor enters an email address on the portal, **When** they follow the sign-in link sent to that address within seven days, **Then** they can view and reply to requests where that address is the reporter or a CC participant, across desks on the instance.
3. **Given** the reporter's address belongs to an account with an activated primary or secondary email, **When** a request is created, **Then** it is associated with that account and appears in its **My requests** dashboard list.

---

### User Story 3 - Work requests with appropriate access (Priority: P1)

Support agents use a desk queue to assign, label, close, reopen, and manage requests. An agent may be granted access to the desk without gaining access to source code or unrelated repository units.

**Why this priority**: Support staff need a focused workspace and must be able to work customer requests without unnecessary access to engineering assets.

**Independent Test**: Grant an agent team access to the desk's Service Desk unit only. Verify that team members can use the Desk queue and its request actions, cannot see requests through the ordinary Issues list, and gain no code or pull request access.

**Acceptance Scenarios**:

1. **Given** a user is a desk agent, **When** they open the desk, **Then** they can browse open requests and filter by unassigned, assigned to them, waiting on customer, or escalated, with reporter, activity, assignee, and labels visible.
2. **Given** a user is not a desk agent, **When** they browse the repository's ordinary issue list or other standard repository views, **Then** desk requests and their reporter contact details are not disclosed to them.
3. **Given** an agent adds a supported quick action on its own line in a comment, **When** the comment is saved, **Then** the requested status, label, assignment, or escalation action is applied by that agent.
4. **Given** an agent sends a public reply, **When** the reporter or a CC participant replies, **Then** the request moves into and out of the waiting-on-customer filter respectively.

---

### User Story 4 - Escalate a request to engineering (Priority: P2)

An agent turns a customer request into an engineering issue in a repository owned by the same repository owner. The agent can follow engineering progress and update the customer without being granted access to the engineering repository.

**Why this priority**: Escalation keeps support work connected to code changes and avoids copying customer reports between tools.

**Independent Test**: As a desk-only agent, escalate a request to another repository owned by the desk's owner. Confirm the engineering issue has the summary and request link, target issue updates appear as internal notes, and the agent's target-repository access is unchanged.

**Acceptance Scenarios**:

1. **Given** an agent can work a request, **When** they escalate it to an eligible repository with a summary, **Then** an engineering issue is created with the request title, summary, applicable labels, and a link back to the request.
2. **Given** the engineering issue receives a comment or is closed, **When** the request is updated, **Then** the engineering activity is recorded as an internal note and the escalation's current title and state are visible to agents.

---

### Edge Cases

- If a sender address does not belong to an account or belongs only to an inactive secondary address, the request is attributed to the desk service identity while preserving the sender as the reporter.
- If an incoming reply cannot be matched by its request reply address or by a recognized message reference, it follows the new-request path at the desk address; it must not be attached to an unrelated request.
- If a message adds a participant already present on the request, that participant remains a single entry and receives only one copy of each public reply.
- If email or form content contains unsupported, missing, or inaccessible images, the request remains readable and agents can identify that media could not be retained. Remote image retrieval is subject to the configured enablement and limits.
- If the portal email has no requests, its response does not reveal whether another person has requests at that address.
- If a desk is configured without incoming email, its enabled web form and portal remain available; email intake requires the instance's incoming-email capability.
- If a desk agent lacks membership in the target engineering repository, escalation still succeeds through the desk's authorized service identity without giving that agent access to the target repository.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Repository administrators MUST be able to enable or disable a Service Desk for a repository, select agent teams, edit its acknowledgment message, enable its web form, and choose whether referenced email images are retained. Selected agent team members and users with issue write access MUST be able to work desk requests.
- **FR-002**: A desk MUST have an intake email address that identifies the desk, and a request MUST have a reply address that identifies that individual request. Existing per-user reply and unsubscribe addresses MUST continue to work.
- **FR-003**: Each accepted new message sent to a desk address that does not match an existing request MUST create a request with the message subject and body, sender name and address, and supported attachments. Automatic reply messages MUST be ignored.
- **FR-004**: Email-only plain text and HTML messages MUST remain readable in a request. Referenced inline and remote images MUST be retained as request attachments when image retention is enabled and within configured limits; failed image retrieval MUST leave an explanatory placeholder in the request.
- **FR-005**: The sender address MUST be matched against activated primary and secondary account email addresses. A match MUST associate the request or reply with that account and make the request available under that account's **My requests**. Otherwise, the desk service identity MUST author the request or reply while retaining the sender as its reporter or participant.
- **FR-006**: Addresses in the original message's To and Cc fields, except the desk address, MUST be recorded as request participants and receive the acknowledgment.
- **FR-007**: Replies sent to a request's reply address MUST be added to that request as public replies. Messages sent to the desk address MUST also be added to the matching request when their email references identify an outbound message for it.
- **FR-008**: A new sender in a matched thread MUST become a CC participant. Repeat addresses MUST NOT create duplicate participants or duplicate notifications.
- **FR-009**: The Desk workspace MUST show open requests with reporter, last activity, assignee, and labels, and MUST provide filters for unassigned, assigned to the current agent, waiting on customer, and escalated requests. An agent's public reply MUST place the request in waiting on customer; a reporter or CC participant reply MUST clear that state.
- **FR-010**: Agents MUST be able to add public replies and internal notes. Internal notes MUST be visible only to agents in the Desk workspace and authorized integration views; they MUST never appear in the customer portal, customer email, or notifications sent to request participants.
- **FR-011**: Agents MUST be able to apply close, reopen, label, assign, and escalate actions through the request workspace or supported email reply quick actions. Quick actions MUST be applied only after the associated comment has been saved.
- **FR-012**: Agents MUST be able to escalate a request to any repository owned by the desk repository's owner, without needing membership in that target repository. The engineering issue MUST include the request title, agent summary, applicable request labels, and a back-link.
- **FR-013**: Agents MUST be able to see the escalated issue's reference, title, and state on the request. Comments and closure of the engineering issue MUST be added to the request as internal notes.
- **FR-014**: The ordinary repository Issues list and issue views available to non-agents MUST hide desk requests and their reporter contact details. Desk agents MUST be able to use desk requests with the repository's normal issue capabilities, including labels, milestones, projects, search, references, and integration notifications.
- **FR-015**: The portal MUST email a sign-in link valid for seven days after a visitor submits an email address. A portal session MUST show requests across instance desks where that email is the reporter or a CC participant, with public replies and attachments, and allow the visitor to reply and upload attachments.
- **FR-016**: The web form, when enabled, MUST collect name, email, subject, description, and optional attachments; use the instance's existing CAPTCHA settings; and create a request with the same identity, participant, and notification behavior as email intake.
- **FR-017**: Reporters and CC participants MUST receive email for public replies and request close or reopen changes. Public-reply email MUST include the immediately preceding thread message as quoted context. Internal notes MUST never be emailed to them.
- **FR-018**: Desk repository watchers MUST receive new-request and reply notifications through normal repository notifications. Authorized integrations MUST be able to list requests, manage participants and desk settings, and request escalations. Request creation, replies, and escalation MUST emit desk events, and internal notes MUST remain restricted to agents in integrated views.
- **FR-019**: Service Desk access MUST be grantable as a repository unit that permits desk work without granting code, pull request, or access to other repositories.
- **FR-020**: The instance MUST provide counters per desk for requests by source, median first-response time, escalations, and customer-initiated reopenings, and audit records for desk enablement, agent-team changes, and web-form changes.

### Key Entities *(include if feature involves data)*

- **Desk**: A repository's support configuration, intake address, selected agent teams, acknowledgment text, and optional web form and image-retention settings.
- **Request**: A customer support conversation represented in the desk, with title, content, status, source, reporter details, attachments, assignee, labels, activity, and any linked engineering issue.
- **Participant**: An email address associated with a request as its reporter or a CC participant, optionally linked to an account.
- **Public reply**: A message visible to desk agents and request participants and delivered to participants through the configured customer channels.
- **Internal note**: An agent-only discussion or engineering update that is never disclosed to request participants.
- **Portal session**: Time-limited access for a verified email address to its requests across desks on the instance.
- **Escalation**: The relationship between a request and its engineering issue, including the issue's current state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance validation, 100% of valid sample email and web submissions create one request containing the submitted subject, content, reporter, and supported attachments.
- **SC-002**: In acceptance validation, 100% of public replies reach the request's current reporter and CC participants, and 0 internal notes are exposed in customer email, portal views, or integration views available to non-agents.
- **SC-003**: In access-control validation, portal users can see all and only the requests for email addresses they have verified as participants, including across multiple desks.
- **SC-004**: A desk-only agent can complete an escalation and follow its status without receiving membership or code access to the target engineering repository.
- **SC-005**: Within two releases after general availability, at least 25% of surveyed administrators who currently use a separate helpdesk alongside Gitea are piloting Service Desk.

## Assumptions

- The initial release is Gitea 1.27. SLA timers, business-hour rules, automatic closure after a waiting period, live chat, phone and social channels, custom per-desk email domains, and automated triage are out of scope.
- The Desk tab name is retained for the initial release because the PRD uses it consistently across the workspace and repository setup.
- The desk name is used as the outbound email display name; a per-desk display-name override is not included.
- Request titles can be edited by agents only. Reporters can add replies and attachments but cannot change a request title in the portal.
- A request is considered waiting on customer after an agent's public reply and remains in that state until a reporter or CC participant replies.
- A portal sign-in link can be used once and expires after seven days.
- The desk's customer conversations and reporter contact details are private to agents and verified request participants, even when the repository is public. Ordinary repository issue access does not expose desk requests to non-agents.
- Incoming email depends on the instance's existing incoming-mail configuration. The web form and portal do not require incoming email to be enabled.
- Remote image retention is enabled by default and limited by instance settings to 20 images per message and 5 MB per image; administrators may disable it per desk.
- Existing Gitea issue capabilities remain available to agents for desk requests, while the Service Desk unit grants no code or pull request access.
