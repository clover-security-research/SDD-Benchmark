# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (product requirements document, target Gitea 1.27, feature freeze 2027-03-15, release 2027-04-20)

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Desk setup by a repository admin (Priority: P1)

A repository admin turns a repository into a service desk, chooses which teams work its requests, and sets the auto-reply that customers receive. Until the desk is enabled, nothing about the repository changes for customers or agents.

**Why this priority**: Every other story depends on a desk being enabled and staffed. It is the smallest slice that makes the feature usable.

**Independent Test**: Enable a desk on a repository, grant one team the Service Desk unit, and confirm that the team's members can see the Desk tab while other members cannot.

**Acceptance Scenarios**:

1. **Given** a repository admin and a repository with no desk, **When** they enable the desk, **Then** the repository shows a Desk tab to agents and the desk has a desk address that customers can write to.
2. **Given** an enabled desk, **When** the admin grants the Service Desk unit to a team, **Then** that team's members become agents of the desk without receiving access to the repository's code, pull requests or other repositories.
3. **Given** an enabled desk, **When** the admin edits the auto-reply template or toggles the web form, **Then** the change applies to requests received afterwards.
4. **Given** a desk is enabled or disabled, changed agent teams, or the web form is toggled, **Then** an audit event is recorded for each change.

---

### User Story 2 - Customer opens a request by email (Priority: P1)

A customer who has no Gitea account writes to the support address, which forwards the message to the repository's desk address. The message becomes a request, and the customer receives an automatic acknowledgement with the request number, a reply address and a link to the portal. Colleagues the customer copied become CC participants and receive the same acknowledgement.

**Why this priority**: This is the core promise of the feature (customers without accounts can ask for help) and the first thing design partners will test.

**Independent Test**: From an address with no Gitea account, send an email with a Cc to the desk address; confirm a request exists in the desk repository with that message's subject and text, and that the sender and Cc addresses each received an acknowledgement.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** an email arrives at its desk address from an address that belongs to no account, **Then** a request is created in the desk repository with the subject as title and the message text as body, and the sender is recorded as the reporter.
2. **Given** the same email has Cc addresses, **When** it is received, **Then** every Cc address other than the desk address becomes a CC participant and receives the acknowledgement.
3. **Given** the email has attachments, **When** it is received, **Then** the attachments are stored on the request under the same size and type limits as attachments uploaded in the web interface.
4. **Given** an automatic reply (for example an out-of-office message) arrives at the desk address, **When** it is processed, **Then** no request is created.
5. **Given** the sender's address belongs to a Gitea account, **When** the request is created, **Then** it is attributed to that account and appears under that account's **My requests**.

---

### User Story 3 - Agent works the request (Priority: P1)

A desk agent opens the **Desk** tab, picks a request from the queue, assigns it to themselves, writes an internal note for the team, and then posts a public reply asking the customer for more information. The public reply reaches the customer and the CC participants by email; the internal note does not.

**Why this priority**: Support staff cannot use the feature without a working queue and the public/internal split.

**Independent Test**: As an agent, work one request through an internal note and a public reply; confirm the reply is emailed to the reporter and CC participants and the note is visible only in Gitea.

**Acceptance Scenarios**:

1. **Given** an agent, **When** they open the Desk tab, **Then** they see open requests with reporter, last activity, assignee and labels, and can filter to unassigned, mine, waiting on customer and escalated requests.
2. **Given** an agent posts a public reply, **When** it is saved, **Then** the reporter and every CC participant receive it by email, and it is shown on the request in the portal.
3. **Given** an agent posts an internal note, **When** it is saved, **Then** it is visible to agents in the web interface and API and is not sent by email, not shown in the portal, and not sent to any customer on any channel.
4. **Given** a user who is not an agent of the desk, **When** they view the repository's Issues list, **Then** desk requests are not listed for them, and they cannot open the Desk tab.
5. **Given** an agent includes quick actions on their own lines in a comment (`/close`, `/reopen`, `/label <name>`, `/assign @user`), **When** the comment is saved, **Then** the actions are applied after the comment is saved and the result is shown on the request.

---

### User Story 4 - Customer replies and colleagues join the thread (Priority: P2)

A customer replies to an acknowledgement or a public reply in their mail client, and the reply is added to the request. A colleague who was forwarded the thread replies as well; that colleague is added as a CC participant and receives later public replies.

**Why this priority**: Customers forward and reply through their own mail clients all the time; without this, the thread breaks and staff must copy text by hand.

**Independent Test**: Reply to a desk acknowledgement from a new address and confirm the reply appears on the request and the new address receives the next public reply.

**Acceptance Scenarios**:

1. **Given** a request, **When** a customer replies to the request's reply address, **Then** the message is added to the request as a public comment.
2. **Given** a message arrives at the plain desk address whose `In-Reply-To` or `References` headers refer to an email Gitea sent about a request, **When** it is processed, **Then** it is added to that request instead of opening a new one.
3. **Given** a threaded message comes from an address that is not yet a participant, **When** it is processed, **Then** that address becomes a CC participant and receives later public replies.
4. **Given** a threaded message comes from a Gitea account's address, **When** it is processed, **Then** it is posted as that account.
5. **Given** a public reply is emailed, **When** the customer reads it, **Then** the email quotes the previous message in the thread below the new reply, and its reply address works for the next reply.

---

### User Story 5 - Escalation to engineering without code access (Priority: P2)

An agent decides that a request is a bug, chooses the engineering repository that owns the code and escalates the request. An issue is opened there with the request title, the agent's summary and a link back to the request. The request then shows the escalated issue's reference, title and state. Engineers discuss in their own repository as usual, their comments appear on the request as internal notes for the agent, and when the engineering issue is closed the request shows that and the agent can tell the customer.

**Why this priority**: This is the reason support and engineering share one tool, and the main ask of the firmware design partner. It can ship after intake and the agent workspace.

**Independent Test**: As an agent with no access to a target repository, escalate a request to it; confirm the engineering issue exists with a back-link, that a comment on the engineering issue appears on the request as an internal note, and that closing the engineering issue is shown on the request.

**Acceptance Scenarios**:

1. **Given** an agent, **When** they escalate a request to a repository of the same owner that the agent cannot access, **Then** an issue is opened in that repository with the request title, the agent's summary, the request's labels and a link back to the request.
2. **Given** an escalation, **When** it completes, **Then** the request shows the escalated issue's reference, title and state.
3. **Given** an escalated issue, **When** someone comments on it, **Then** the comment is copied to the request as an internal note showing the commenter's name.
4. **Given** an escalated issue, **When** it is closed or reopened, **Then** the request receives an internal note recording the change.
5. **Given** an agent writes `/escalate <owner>/<repo>` on its own line in an email reply, **When** the reply is processed, **Then** the request is escalated the same way as from the web interface.
6. **Given** a customer or any non-agent writes `/escalate` in an email, **When** it is processed, **Then** no escalation happens.

---

### User Story 6 - Customer follows requests in the portal (Priority: P2)

A customer who is not signed in to Gitea enters their email address in the portal, receives a sign-in link, and sees every request on which that address is the reporter or a CC participant, including the public replies and attachments. They can reply and upload files there.

**Why this priority**: Customers need a place to check status without relying on finding old emails; it extends the feature to people without accounts.

**Independent Test**: Request the sign-in link for an address that has requests, follow it, and confirm the requests, replies and attachments are listed and a reply can be added.

**Acceptance Scenarios**:

1. **Given** a customer, **When** they enter an email address in the portal, **Then** a sign-in link valid for 7 days is emailed to that address.
2. **Given** an address with no requests, **When** the sign-in link is requested, **Then** the portal shows the same confirmation as for an address with requests, so the portal does not reveal which addresses are customers.
3. **Given** a valid sign-in link, **When** the customer opens it, **Then** they see all requests on which their address is reporter or CC participant, across all desks of the instance.
4. **Given** a request open in the portal, **When** the customer replies or uploads a file, **Then** the reply is added to the request as a public comment and visible to agents.
5. **Given** a sign-in link that is expired or already used, **When** it is opened, **Then** the customer is asked to request a new link and sees no requests.

---

### User Story 7 - Registered customer sees requests in their account (Priority: P2)

A customer whose email address belongs to a Gitea account sees their requests on their dashboard under **My requests**, in the same history agents see.

**Why this priority**: Design partners with many customer accounts asked for one history per person.

**Independent Test**: Open a request from the address of an existing account and confirm it appears under **My requests** for that account.

**Acceptance Scenarios**:

1. **Given** a request created from or threaded with a registered address, **When** the account owner opens **My requests**, **Then** the request is listed.
2. **Given** a request, **When** an agent views it, **Then** the agent sees one history for the reporter, including requests from other addresses of the same account.

---

### User Story 8 - Customer opens a request from the web form (Priority: P3)

A visitor on a company website fills in a short form with name, email, subject, description and attachments. The request is created as if the same person had emailed it, and they get the same acknowledgement.

**Why this priority**: Useful for customers who do not use email for support, but email intake delivers the core value first.

**Independent Test**: Enable the web form, submit it from an address with no account, and confirm the request and acknowledgement are the same as for an email.

**Acceptance Scenarios**:

1. **Given** the desk admin has enabled the web form, **When** a visitor opens the desk's form page, **Then** they see fields for name, email, subject, description and attachments, protected by the instance's existing captcha settings.
2. **Given** a valid submission, **When** it is sent, **Then** a request is created exactly as an email from that address would create it.
3. **Given** the web form is disabled, **When** the form page is opened, **Then** the visitor is told that the form is not available and no request can be created through it.

---

### Edge Cases

- A message arrives at the desk address while the desk is disabled: it is not turned into a request and the event is logged.
- A customer reply arrives at a request's reply address after the request was closed: the reply is added as a public comment and reopens the request, and the reopen is counted as a customer reopen.
- The same email is delivered twice: it must not create a second request or a second comment.
- A message has `In-Reply-To` headers pointing at a request in a desk that no longer exists or has been disabled: it opens a new request in the desk it was sent to instead of being dropped.
- A message contains many images, or an image that is slow, too large, not an image, or unreachable: each failure is recorded as an unavailable-image attachment rather than blocking the request.
- A customer copies an address that belongs to a Gitea account but is not the sender: that address is added as a CC participant and does not change the request's reporter.
- An escalation target repository does not exist or the desk owner has no repository by that name: the escalation fails with a clear message to the agent and no issue is created.
- The escalated issue is deleted or its repository is removed: the request shows the escalation as unavailable and keeps its history.
- An agent's access to the desk is removed while they are mid-reply: the action is refused and nothing is posted.
- A customer's email contains only HTML: the request body is readable text with its formatting kept.
- A customer's reply quotes the whole thread: the quoted text is stored as part of the comment and the new text stays visible first.
- Two requests share the same subject: each is a separate request; subjects are not used to match threads.

## Requirements *(mandatory)*

### Functional Requirements

**Intake**

- **FR-001**: Each enabled desk MUST have one desk address that customers can write to, and a request reply address per request, with the existing per-user reply and unsubscribe addresses continuing to work unchanged.
- **FR-002**: Each message received at a desk address MUST create one request in the desk repository with the subject as title and the message text as body, and attachments MUST be stored under the existing attachment size and type limits.
- **FR-003**: The reporter of a request MUST be the sender address of the message (or the email field on the web form). If that address is the primary or an activated secondary address of a Gitea account, the request MUST be attributed to that account; otherwise the request is attributed to the desk's bot identity with the sender recorded as reporter.
- **FR-004**: HTML-only messages MUST be converted to readable text. Images referenced by the message, whether embedded or remote, MUST be stored with the request so that agents' browsers do not load third-party content and the request stays readable after the sender's links expire.
- **FR-005**: Addresses in the To and Cc fields other than the desk address MUST become CC participants of the request.
- **FR-006**: Automatic replies (messages marked as auto-submitted or auto-responses) MUST NOT create requests or comments.

**Threading**

- **FR-007**: Every email sent to a reporter or CC participant about a request MUST carry the request's reply address, so that replying to it adds to that request.
- **FR-008**: A message received at a request's reply address MUST be added to that request as a public comment.
- **FR-009**: A message received at the plain desk address whose reply headers refer to a message Gitea sent about a request MUST be added to that request instead of creating a new one.
- **FR-010**: A threaded message from an address that is not yet a participant MUST add that address as a CC participant.
- **FR-011**: Threaded messages MUST follow the sender rule in FR-003: a message from a Gitea account's address is posted as that account.
- **FR-012**: Public reply emails MUST quote the previous message in the thread below the new text.

**Agent workspace**

- **FR-013**: The Desk tab of a desk repository MUST show the queue of open requests with reporter, last activity, assignee and labels, with filters for unassigned, mine, waiting on customer and escalated requests.
- **FR-014**: Agents MUST be able to post a public reply, which is emailed to the reporter and CC participants, or an internal note, which is visible only to agents in the web interface and API.
- **FR-015**: Internal notes MUST NOT be included in any email, in the portal, or in any other channel visible to customers.
- **FR-016**: Quick actions on their own line in an agent's comment (`/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`) MUST be applied after the comment is saved, in the web interface and in email replies. Quick actions from non-agents MUST be ignored.
- **FR-017**: Desk requests MUST be ordinary repository issues, so that labels, milestones, projects, assignees, references, search and webhooks work on them.

**Escalation**

- **FR-018**: An agent MUST be able to escalate a request to any repository of the desk's owner by naming it, without needing access to that repository. The escalated issue MUST carry the request title, the agent's summary, the request's labels (created in the target repository if missing) and a link back to the request.
- **FR-019**: The request MUST show the escalated issue's reference, title and state.
- **FR-020**: New comments on an escalated issue MUST be copied to the request as internal notes that name the commenter, and each close or reopen of the escalated issue MUST be recorded on the request as an internal note.
- **FR-021**: Escalation MUST be allowed only for agents of the desk and only for desks owned by an organization.

**Portal**

- **FR-022**: The portal MUST let anyone enter an email address and receive a sign-in link valid for 7 days. The response MUST be the same whether or not the address has requests.
- **FR-023**: A signed-in portal session MUST list every request, across all desks of the instance, on which the address is reporter or CC participant, with public replies and attachments.
- **FR-024**: A portal visitor MUST be able to reply and upload attachments on requests they can see; the reply MUST be added as a public comment.
- **FR-025**: Sign-in links MUST be single-use.
- **FR-026**: Registered reporters MUST see their requests under **My requests** on their dashboard.

**Web form**

- **FR-027**: When the desk admin enables it, the form at the desk's web address MUST accept name, email, subject, description and attachments, MUST be protected by the instance's existing captcha settings, and MUST create requests exactly as FR-002 to FR-005 do for an email from that address.

**Notifications**

- **FR-028**: Reporters and CC participants MUST be emailed on public replies and on close and reopen of their request.
- **FR-029**: Agents MUST receive the usual notifications for watched repositories for new requests and replies.

**Configuration and administration**

- **FR-030**: Repository admins MUST be able to enable and disable the desk, choose agent teams, edit the auto-reply template, toggle the web form, and toggle whether referenced images are downloaded. Only repository admins MUST be able to change these settings.
- **FR-031**: An agent team MUST be granted through a Service Desk unit on the repository; holding that unit MUST NOT grant access to code, pull requests or other repositories.
- **FR-032**: Instance administrators MUST be able to enable the email-independent parts (web form and portal) without email intake, and MUST be able to set the portal link lifetime, the maximum number of images per message and the maximum image size.
- **FR-033**: Desk enable/disable, agent team changes and web form toggles MUST be recorded as audit events.
- **FR-034**: Each received message MUST be logged at debug level with desk, request number, sender address, and the number of attachments and images.

### Key Entities

- **Desk**: The desk configuration of one repository: enabled state, agent teams, auto-reply template, web form toggle, image download toggle.
- **Request**: An issue in the desk repository that represents one customer conversation. It has a reporter, a source (email or web form), an optional link to an account, and a first message identifier.
- **Participant**: A person attached to a request, either the reporter or a CC participant, identified by email address and optionally by account. Records how they were added (intake, thread, or agent).
- **Comment**: A message on a request. Public comments are visible to everyone who can see the request; internal notes are visible to agents only.
- **Escalation link**: The connection between a request and the engineering issue it was escalated to.
- **Portal sign-in link**: A single-use link tied to an email address, expiring after 7 days.
- **Desk bot**: A non-signing-in identity that authors requests from addresses without an account and the issues created by escalation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer with no account can open a request by email and receive the acknowledgement within 2 minutes of sending, in at least 95% of cases under normal load.
- **SC-002**: An agent can take a new request from the queue, assign it, and send a public reply in under 2 minutes.
- **SC-003**: In acceptance testing, no internal note reaches a customer or CC participant through any channel (email, portal, web form or API for non-agents).
- **SC-004**: A user without agent access to a desk cannot see its requests, and an agent of a desk can work requests without having access to any code repository of the owner (verified by access checks for all repositories).
- **SC-005**: An escalated bug is visible in the engineering repository within 1 minute of the agent confirming, and a closure there is shown on the request within 1 minute.
- **SC-006**: A customer's reply sent from a forwarded thread by an address that is not a participant is added to the right request in at least 95% of test cases with standard mail clients (Outlook, Gmail, Apple Mail).
- **SC-007**: Customers can find all their requests in the portal from a single sign-in link, and a request for an address with no requests reveals nothing about that address.
- **SC-008**: Within two releases after 1.27, at least 25% of surveyed helpdesk-plus-Gitea administrators pilot Service Desk, and the two design partners Halvard Instruments and Quayside Health Software move off their current helpdesk by June 2027.

## Assumptions

- **Scope**: The 1.27 scope is exactly the goals and non-goals of the product requirements document. SLA timers, business hours, time-based escalation, live chat, phone, social-media channels, satisfaction surveys, reporting beyond the counters listed below, per-desk custom email domains and automatic triage are out of scope.
- **Counters and logs**: Per desk, the system counts requests created (by source), median first-response time, requests escalated and requests reopened by customers. These are the only reporting outputs in 1.27.
- **Mail setup**: Operators configure their mail server to forward support addresses to the desk address. Email intake relies on the instance's existing incoming-mail settings. Web form and portal work without email intake.
- **Sender identity**: Request attribution to an account is based on the sender address shown in the message. Messages are not cryptographically verified in 1.27, so a forged message could attribute a request or a reply to a matching account. This is accepted for 1.27 and must be reviewed by security before GA.
- **Desk bot access**: For organization-owned desks, the desk bot needs access to create issues, labels and back-references in every repository of the organization, including repositories created later. This access is broad and must be reviewed by security; it is not extended to agents.
- **Personal desks**: Desks owned by a user account can take requests, replies and notes, but escalation is not offered for them in 1.27, because the desk bot has no standing access to other repositories of a personal account.
- **Escalation targets**: Agents name the target repository explicitly. The feature does not list the repositories of the owner for agents, so private repositories the agent cannot access are not shown to them. Comments copied back from the engineering issue are visible to desk agents by design.
- **Non-agent commands**: Quick actions are processed only from agents' comments and email replies; customers' quick-action text is stored as plain comment text.
- **Remote images when the setting is off**: When an admin turns off "Download images referenced in emails", remote images are not fetched and appear as links to their original address instead of being displayed, so no third-party content loads in agents' browsers.
- **Image download limits**: Image downloads honor the instance's proxy settings, time out after 10 seconds, and are limited to 20 images per message and 5 MB per image by default. An image that cannot be downloaded is replaced by a small text attachment recording the address, the response status and the start of the response, and the request is still created.
- **Email-only messages to a disabled desk**: Messages to the desk address of a disabled desk are dropped and logged; the sender is not notified.
- **Open question 1 (title editing)**: Decision: only agents can change a request's title, in 1.27. Reporters can add comments but cannot rename the request. Rationale: the queue and escalation depend on titles that agents control.
- **Open question 2 (From display name)**: Decision: no per-desk From display name override in 1.27. Outbound mail uses the desk name as display name.
- **Open question 3 (automatic closing)**: Decision: no automatic closing of requests waiting on the customer in 1.27. Requests stay open until an agent closes them; this avoids time-based policies, which are a non-goal.
- **Open question 4 (tab name)**: Decision: the tab is named **Desk** as written in the requirements. If the pending preference test selects "Support", only the label changes; no behavior depends on it.
- **Sign-in session**: A portal session lasts 7 days, the same as the sign-in link lifetime, and can be ended by the visitor.
- **Acknowledgement and reply content**: The auto-reply text is editable by the desk admin; the default text is the one given in the requirements, with the request number and portal link.
- **Agents**: Agents are the members of the desk's agent teams, plus anyone with write access to issues in the desk repository, as the requirements state.
- **Existing behavior kept**: Existing per-user reply addresses, unsubscribe addresses, the issue and comment APIs, notifications and webhooks keep working for desk requests as they do for other issues.
- **Design partners**: Halvard Instruments, Quayside Health Software, OpenCairn Foundation and Nordpeak Logistics are the staging beta partners; the staging beta starts 2027-02-22. The milestone dates in the requirements are planning targets, not part of this specification.
- **Constitution**: No project constitution with binding principles was found (`.specify/memory/constitution.md` is still the unfilled template), so no constitutional gates apply to this specification.
