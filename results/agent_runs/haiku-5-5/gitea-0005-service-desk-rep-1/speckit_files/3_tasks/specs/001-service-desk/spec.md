# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD approved for build, target Gitea 1.27)

## User Scenarios & Testing *(mandatory)*

Actors are described in the PRD's persona table: **reporter** (a customer, usually without a Gitea account), **CC participant** (a colleague the reporter includes), **registered reporter** (a reporter whose address belongs to a Gitea account), **desk agent** (support staff), **desk admin** (repository admin of the desk repository), and **engineering** (members of the organization's code repositories).

### User Story 1 - Customer opens a request by email and gets an answer by email (Priority: P1)

A customer with no Gitea account writes to the organization's support address. Their message becomes a request in the desk repository, they receive an acknowledgement with the request number and a reply address, a support agent answers publicly, and the customer answers by replying to that email. Every reply stays on the same request.

**Why this priority**: This is the core value of the feature. Without email intake and a threaded reply loop, no other story works, and it replaces the mailbox-plus-helpdesk setup that most customers run today.

**Independent Test**: Send an email from an address with no Gitea account to the desk address, check that a request appears in the desk repository with the subject as title and the message as body, post a public reply as an agent, and reply to the customer's email from the reply address. Confirm the reply appears on the same request.

**Acceptance Scenarios**:

1. **Given** a desk repository with email intake enabled and an address without a Gitea account, **When** the address sends an email to the desk address, **Then** a new request is created in the desk repository with the email subject as title and the message text as body, and the request is attributed to the desk bot with the sender recorded as reporter.
2. **Given** a new request was created from email, **When** intake finishes, **Then** the reporter receives an automatic acknowledgement that states the request number, asks them to reply to the email to add information, and links to the portal.
3. **Given** a reporter's acknowledgement, **When** the reporter replies to the reply address shown in the acknowledgement, **Then** the reply is added to the same request as a public comment.
4. **Given** an agent posts a public reply on a request, **When** the reply is saved, **Then** the reporter and every CC participant receive the reply by email, and the email's reply address is the request's reply address.
5. **Given** an automatic out-of-office or auto-generated message arrives at a desk address, **When** intake processes it, **Then** no request is created and no comment is added.

---

### User Story 2 - Agent works the desk queue without code access (Priority: P1)

A support agent opens the Desk tab of the desk repository, sees open requests with reporter, last activity, assignee and labels, picks one, assigns it to themselves, writes an internal note for colleagues, and then posts a public reply. The agent can do all of this without having access to any code repository.

**Why this priority**: The desk is for support staff, who are often not developers. Separating the queue and internal notes from code access is what makes the feature safe for organizations like Halvard Instruments to adopt.

**Independent Test**: Create a team with the Service Desk unit granted to write on the desk repository and nothing else. Log in as a member of that team, and confirm that the queue, reply, internal note, assignment, labels and close all work, while code, pull requests and other repositories are not visible or editable.

**Acceptance Scenarios**:

1. **Given** an agent on a team granted write on the Service Desk unit of the desk repository, **When** they open the Desk tab, **Then** they see open requests with reporter, last activity, assignee and labels, and can filter for unassigned, mine, waiting on customer and escalated.
2. **Given** an agent viewing a request, **When** they post an internal note, **Then** the note appears only to agents, in the web interface and the API, and is not sent to the reporter or any CC participant.
3. **Given** an agent posts a comment with `/close`, `/reopen`, `/label <name>`, or `/assign @user` on its own line, **When** the comment is saved, **Then** the action is applied to the request after the comment is saved, and the comment is kept as written.
4. **Given** an agent with only the Service Desk unit, **When** they try to view or change code, pull requests or repositories other than the desk repository, **Then** access is denied.
5. **Given** a user with issue write access in the desk repository but no agent team, **When** they open the Desk tab, **Then** they are treated as a desk agent.

---

### User Story 3 - Customer replies stay in the thread, including forwarded colleagues (Priority: P2)

A reporter forwards the acknowledgement or a reply to a colleague, who replies to the thread. Replies that reach the request's reply address, or that reference a message Gitea sent for the request, are added to the same request. A colleague who was not on the request is added as a CC participant and receives later public replies.

**Why this priority**: Customers forward mail constantly (Nordpeak Logistics). Losing the thread or opening duplicate requests would make the feature unreliable in real mail clients.

**Independent Test**: Create a request by email, forward the acknowledgement to a second address and have that address reply. Confirm the reply is added to the original request, the second address becomes a CC participant, and a later public reply reaches it.

**Acceptance Scenarios**:

1. **Given** a request's reply address, **When** a message arrives there, **Then** it is added to that request as a public comment.
2. **Given** a message arrives at the plain desk address with a reference header that points to a message Gitea sent for a request, **When** intake processes it, **Then** it is added to that request instead of creating a new one.
3. **Given** a threaded message from an address that is not yet a participant, **When** it is added to the request, **Then** that address becomes a CC participant and receives later public replies and close/reopen notices.
4. **Given** a message sent to the desk address that quotes an earlier message without a matching reference header, **When** intake processes it, **Then** a new request is created.
5. **Given** an email with `To` or `Cc` addresses other than the desk address, **When** the request is created, **Then** those addresses become CC participants and receive the acknowledgement.

---

### User Story 4 - Escalate a bug to an engineering repository without granting access (Priority: P2)

An agent decides that a request is a bug and escalates it to an engineering repository in the same organization, which the agent cannot see. An issue is opened there with the request title, the agent's summary and a link back. The request shows the escalated issue's reference, title and state. Engineers' comments come back to the request as internal notes, and when the engineering issue is closed the request says so so the agent can tell the customer.

**Why this priority**: Turning a support request into an engineering issue in one step is the main reason to keep the desk inside Gitea. It is what separates the feature from a plain mailbox.

**Independent Test**: As an agent without access to a private engineering repository, escalate a request to that repository, check that the issue is created there with title, summary and back-link, add a comment and close the issue as an engineer, and confirm both appear on the request as internal notes and status.

**Acceptance Scenarios**:

1. **Given** a request and an agent with the Service Desk unit, **When** the agent escalates it to a repository of the same owner that the agent cannot access, **Then** an issue is opened there with the request title, the agent's summary, the request's labels (created in the target when missing) and a link back to the request.
2. **Given** an escalation exists, **When** the request is viewed, **Then** it shows the escalated issue's reference, title and state with a link.
3. **Given** an engineer comments on the escalated issue, **When** the comment is saved, **Then** a copy appears on the request as an internal note, labelled with the engineer's display name, and is not sent to the reporter or CC participants.
4. **Given** the escalated issue is closed, **When** the close happens, **Then** an internal note is posted on the request saying so.
5. **Given** an agent writes `/escalate <owner>/<repo>` on its own line in an email reply to a request, **When** the reply is processed, **Then** the request is escalated exactly as through the web interface.

---

### User Story 5 - Customer follows requests in a portal (Priority: P2)

A reporter who has no account opens the portal, enters their email address, receives a sign-in link, and sees every request on which that address is the reporter or a CC participant, with public replies and attachments. They can reply and upload files from the portal.

**Why this priority**: Customers need to find past requests without searching their mail, and the portal is the destination of the acknowledgement link. It is needed before the feature can be used by customers who do not want to rely on email alone.

**Independent Test**: Create two requests from the same address on two desks and one from a different address. Sign in to the portal with the first address using the emailed link and confirm only the two requests are listed, with public replies only, and that a reply uploaded from the portal appears on the request.

**Acceptance Scenarios**:

1. **Given** a visitor enters an email address on the portal page, **When** they submit it, **Then** a sign-in link is sent to that address that is valid for 7 days.
2. **Given** a valid sign-in link, **When** the visitor opens it, **Then** they see every request on which their address is reporter or CC participant, across all desks of the instance.
3. **Given** a portal session, **When** the visitor views a request, **Then** they see public replies and attachments and do not see internal notes or other customers' details.
4. **Given** a portal session, **When** the visitor posts a reply or uploads a file, **Then** it is added to the request as a public comment and is handled as a reply from that address.
5. **Given** a sign-in link older than 7 days or already used, **When** it is opened, **Then** access is refused and the visitor is offered a new link.

---

### User Story 6 - Customer uses the web form (Priority: P2)

A visitor on the organization's website fills in name, email, subject, description and attachments on the desk's web form and gets a request exactly as if they had emailed it from that address.

**Why this priority**: Many organizations (OpenCairn Foundation) want to put a form on their website instead of an address, and it reuses the intake path, so it is cheap once email intake exists.

**Independent Test**: With the web form enabled, submit the form with a name, email, subject, description and one attachment, and confirm the request matches the one an equivalent email would create.

**Acceptance Scenarios**:

1. **Given** the desk admin has enabled the web form, **When** a visitor opens the form URL for the desk, **Then** the form shows name, email, subject, description and attachment fields and the instance's configured captcha.
2. **Given** the desk admin has not enabled the web form, **When** a visitor opens the form URL, **Then** they are told the form is not available.
3. **Given** a valid submission, **When** it is accepted, **Then** the request is created with the same title, body, reporter, CC handling and attachment handling as an email from that address, and the visitor receives the same acknowledgement by email.
4. **Given** a submission that fails the captcha, **When** it is sent, **Then** no request is created and the visitor sees the form again with their input kept.

---

### User Story 7 - Registered customers see their requests in their account (Priority: P3)

A reporter whose email address belongs to a Gitea account, such as a customer's IT contact using the integration API, sees their requests under **My requests** on their dashboard, and agents see the request as coming from that account.

**Why this priority**: Quayside Health Software wants one history per person, but most customers are not Gitea users, so this builds on the portal and intake stories.

**Independent Test**: Create a Gitea account with a verified primary address, send an email from that address to the desk, and confirm the request appears under **My requests** for that account and is attributed to that account.

**Acceptance Scenarios**:

1. **Given** a sender address that is the primary or an activated secondary address of a Gitea account, **When** a request is created from email or the web form, **Then** it is attributed to that account and appears under **My requests** on its dashboard.
2. **Given** a threaded message from such an address, **When** it is added to a request, **Then** it is posted as that account.
3. **Given** a sender address with no matching activated account, **When** a request is created, **Then** it is attributed to the desk bot and the address is recorded as reporter.

---

### User Story 8 - Images in customer emails are kept with the request (Priority: P3)

An HTML email with inline or remotely hosted screenshots arrives. The images are stored with the request so agents can read it without loading third-party content, and the request still reads correctly after the sender's links expire. When an image cannot be fetched, agents can see what went wrong and tell the customer.

**Why this priority**: Bug reports often rely on screenshots, but this is a quality improvement over text-only intake and can ship after the core flows.

**Independent Test**: Send an HTML email with one inline image and two remote image links, one of which returns an error. Confirm the two working images are stored as request attachments with the Markdown pointing to them, and the failing one is replaced by a placeholder attachment with the URL and error details.

**Acceptance Scenarios**:

1. **Given** an HTML-only email with inline images and remote image references, **When** the request is created, **Then** the body is shown as Markdown and each image points to a stored copy on the request.
2. **Given** a remote image cannot be downloaded or is not an image, **When** intake processes it, **Then** a placeholder attachment records the URL, the HTTP status and the start of the response, and the body links to the placeholder instead of the image.
3. **Given** the desk admin has turned off "Download images referenced in emails", **When** an email with remote images arrives, **Then** the remote images are not downloaded and the body keeps their original links.

---

### Edge Cases

- An email with no subject, or an empty body, still creates a request with a placeholder title such as the sender address, and does not fail intake.
- A reply that arrives at a request's reply address after the request was closed reopens it only when the reporter or a CC participant sends it; the request then notifies the agent watchers. A close is reversed only by a customer reply, not by an automatic process.
- A message from a registered account's address that is not in the request's participants is added as a CC participant, and the account is linked as the participant.
- A quick action (`/close`, `/escalate`, etc.) inside quoted text in an email reply is not applied; only lines the agent wrote in the new part of the reply count.
- Quick actions written by a customer, reporter or CC participant are never applied; they stay in the comment as text.
- An agent posts a public reply that quotes the previous message: internal notes are never included in the quoted text sent to customers.
- A reply that arrives with a reference header for a request that has been deleted or moved is treated as a new request sent to the desk address.
- The same address appears in both `To` and `Cc` of one email: it is recorded as one participant.
- An attachment larger than the instance's normal attachment limit is refused in the same way as an attachment uploaded through the web interface, and the reporter is told the file was not stored.
- Remote image URLs that resolve to private or loopback addresses are not fetched.
- An escalation target that the desk's owner does not have (wrong name or repository renamed) is rejected with a clear message, and no issue is created.
- Two emails with the same request reply address arrive at nearly the same time: both are added as separate comments, neither is lost.
- A repository that is not a desk is not reachable through the desk address or the web form.

## Requirements *(mandatory)*

### Functional Requirements

**Intake**

- **FR-001**: Each desk repository MUST have a desk email address derived from the instance's reply address setting and the repository's owner and name, so that mail to that address creates requests in that repository.
- **FR-002**: Each message received at a desk address MUST create a request unless it is threaded into an existing request under FR-011 or is an automatic reply, which MUST be dropped. A request MUST be an issue in the desk repository, with the message subject as title and the message text as body, marked as a desk request.
- **FR-003**: Attachments in a message MUST be stored under the instance's existing attachment rules and size limits. Refused attachments MUST be reported to the sender.
- **FR-004**: The sender of a request MUST be the address in the message's `From` header (or the email field in the web form). If that address is the primary or an activated secondary address of a Gitea account, the request MUST be attributed to that account; otherwise it MUST be attributed to the desk bot with the address recorded as reporter.
- **FR-005**: HTML-only messages MUST be converted to Markdown for display on the request.
- **FR-006**: Addresses in `To` and `Cc` other than the desk address MUST become CC participants of the request.

**Reply address and threading**

- **FR-007**: Every email Gitea sends to reporters and CC participants about a request MUST set the request's reply address as its `Reply-To`. The reply address MUST encode the desk and request number and MUST NOT depend on a Gitea account, so that reporters can keep it and reuse it.
- **FR-008**: A message received at a request's reply address MUST be added to that request as a public comment.
- **FR-009**: A message received at the plain desk address whose reference headers contain a message identifier Gitea sent for a request MUST be added to that request instead of creating a new one.
- **FR-010**: When a threaded message comes from an address that is not a participant of the request, that address MUST be added as a CC participant of the request.
- **FR-011**: A threaded message MUST follow the same sender rule as FR-004: a message from a Gitea account's address MUST be posted as that account.

**Agent workspace**

- **FR-012**: The desk repository MUST have a **Desk** tab showing the queue of requests with reporter, last activity, assignee and labels, and filters for unassigned, mine, waiting on customer and escalated.
- **FR-013**: Agents MUST be able to post a **public reply**, which is emailed to the reporter and CC participants, or an **internal note**, which is visible only to agents in the web interface and the API.
- **FR-014**: Quick actions written by an agent on their own line — `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>` — MUST be applied after the comment is saved, whether written in the web interface or in an email reply. They MUST be ignored when written by anyone other than an agent, and when they appear in quoted text.
- **FR-015**: Agents MUST be able to assign, label, close and reopen requests and see the request's internal notes.

**Escalation**

- **FR-016**: Escalation MUST open an issue in a chosen repository of the desk repository's owner, with the request title, the agent's summary, the request's labels (created in the target when missing) and a link back to the request. Agents MUST be able to choose any repository of that owner without holding access to it.
- **FR-017**: A request MUST show the escalated issue's reference, title and state. Comments on the escalated issue MUST be copied to the request as internal notes, labelled with the commenter's display name, and closing the escalated issue MUST post an internal note on the request.
- **FR-018**: Escalation MUST be refused with a clear message when the agent is not allowed to act on the request, or when the target repository does not exist under that owner. Refusal MUST NOT create an issue.

**Portal**

- **FR-019**: The portal MUST accept an email address and send a sign-in link valid for 7 days to that address. A link MUST be single-use. Links that are expired or used MUST be refused.
- **FR-020**: A portal session MUST list every request on which the address is the reporter or a CC participant, across all desks of the instance, with public replies and attachments.
- **FR-021**: A portal session MUST let the visitor reply and upload attachments; these MUST be added to the request as public comments from that address.
- **FR-022**: A registered reporter's requests MUST also appear under **My requests** on their dashboard.

**Web form**

- **FR-023**: When the desk admin enables it, the desk's web form MUST accept name, email, subject, description and attachments, MUST use the instance's existing captcha settings, and MUST create the request exactly as an email from that address would under FR-002 to FR-006.

**Notifications**

- **FR-024**: Reporters and CC participants MUST receive an email for each public reply and each close or reopen of a request. Each public-reply email MUST quote the previous message in the thread below the new reply.
- **FR-025**: Quoted text in a public-reply email MUST NOT include internal notes.
- **FR-026**: Agents MUST be notified of new requests and replies through the repository's normal notification settings, like any issue.
- **FR-027**: The first message of a request sent by email MUST trigger an automatic acknowledgement to the reporter and each CC participant that states the request number, asks them to reply to the email to add information, and links to the portal.

**Images**

- **FR-028**: Inline images and remote image references in an email MUST be stored as attachments of the request when the desk's "Download images referenced in emails" setting is on, and the request body MUST point to the stored copies.
- **FR-029**: Remote image downloads MUST respect the instance's outbound proxy settings, MUST time out after 10 seconds, MUST NOT fetch more than 20 images per message or more than 5 MB per image (instance settings, see FR-035), and MUST NOT fetch addresses that are private, loopback or link-local.
- **FR-030**: When a remote image cannot be downloaded or is not an image, a placeholder attachment MUST be stored that records the URL, the HTTP status and the first 2 KB of the response, and the body MUST link to the placeholder instead of the image.

**Permissions**

- **FR-031**: The desk admin role (repository admin of the desk repository) MUST be the only role that can enable or disable the desk, edit the auto-reply, enable the web form, choose agent teams and change the image download setting.
- **FR-032**: A new repository unit named **Service Desk** MUST exist. A team with write access on this unit of a repository MUST be an agent team for that repository's desk. Granting only this unit MUST NOT give access to code, pull requests, or any other repository.
- **FR-033**: Agents MUST be the members of agent teams plus any user with write access to issues in the desk repository.
- **FR-034**: Requests MUST appear in the repository's **Issues** list only to agents. Non-agents MUST NOT see desk requests there.

**Administration and configuration**

- **FR-035**: The instance MUST provide a Service Desk section of settings with: whether the feature is enabled (default off), how long portal sign-in links last (default 7 days), the maximum number of remote images per message (default 20), and the maximum size of each remote image (default 5 MB). The web form and portal MUST work without email intake being enabled; email intake MUST require the existing incoming-mail settings to be enabled.
- **FR-036**: Enabling the desk for an owner MUST create a bot account for that owner that cannot sign in. For organization owners, the bot MUST be able to act in every repository of the organization, including repositories created later, so escalation and label creation work without per-repository setup.
- **FR-037**: Enabling or disabling a desk, changing agent teams, and enabling or disabling the web form MUST be recorded in the existing audit log.
- **FR-038**: Each intake event MUST be logged at debug level with the desk, request number, sender address, and the number of attachments and images.

**Integrations**

- **FR-039**: Every request and comment MUST be available through the existing issue interfaces (API, search, labels, milestones, projects, references, webhooks, notifications) with no separate setup.
- **FR-040**: A `desk_request` webhook event MUST fire when a request is created, receives a public reply, or is escalated. Existing issue and comment events MUST fire for desk requests as for other issues.
- **FR-041**: The REST API MUST provide: listing desk requests; listing, adding and reading participants of a request; escalating a request; reading and updating a desk's configuration. Desk configuration changes through the API MUST follow the same permissions as the web interface.

**Metrics**

- **FR-042**: The instance MUST count, per desk: requests created (by source: email or web), median time to first public reply, requests escalated, and requests reopened by a customer.

### Key Entities

- **Desk**: A repository that accepts customer requests. Has enabled state, agent teams, auto-reply text, web form toggle, image download setting. One per repository.
- **Request**: An issue in a desk repository, with reporter name and address, the reporter's account when there is one, source (email or web), and the first message identifier. Appears in the queue and the portal.
- **Participant**: An address attached to a request, with role (reporter or CC), whether it was added at intake, through threading or by an agent, and the linked account if one exists. Unique per request and address.
- **Portal Sign-in Link**: A single-use link tied to an address, with expiry and used time. Only a hash of the link is stored.
- **Escalation Link**: A connection between a request and the issue it was escalated to, with who escalated and when.
- **Desk Bot**: A non-login account per owner that authors requests from non-account senders and escalated issues.
- **Agent Team**: An ordinary organization team with write access on the Service Desk unit of the desk repository.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person with no Gitea account can open a request by email and see it in the desk queue within 5 minutes of the email arriving at the mail server.
- **SC-002**: 100% of public replies sent to customers exclude internal notes, verified by automated tests covering each outbound channel (email, portal, web form).
- **SC-003**: An agent holding only the Service Desk unit can complete the queue, reply, note, assign, label, close and escalate tasks, and gets access denied for 100% of attempts to view or change code, pull requests or other repositories.
- **SC-004**: A customer's reply sent from the reply address or from a message that references a request is added to the correct request in 100% of test cases covering the threading paths, and no duplicate requests are created for threaded messages.
- **SC-005**: Escalated-issue comments and close events reach the request as internal notes within 1 minute.
- **SC-006**: A reporter can list their requests in the portal within 1 minute after opening a sign-in link, and sees no requests for other addresses.
- **SC-007**: 95% of inline and remote images in typical HTML bug-report emails are stored with the request, and 100% of images that cannot be stored leave a visible placeholder explaining why.
- **SC-008**: Within two releases of 1.27, 25% of surveyed helpdesk-plus-Gitea administrators are piloting Service Desk.
- **SC-009**: Two design partners (Halvard Instruments and Quayside Health Software) have moved their support queues off their current helpdesk by June 2027.

## Assumptions

These are decisions taken where the PRD was open or silent. Each one is a default that can be changed in planning without rewriting the user stories.

- **Open question 1 (reporter editing the title)**: Reporters cannot change a request's title from the portal; only agents can. This keeps the title stable for references and escalation. Reporters can still reply and attach files.
- **Open question 2 (From display name override)**: No per-desk "From" display name override in 1.27. Outbound mail uses the desk's name as display name.
- **Open question 3 (automatic close after 14 days waiting on customer)**: Not in 1.27. Requests waiting on a customer stay open until an agent closes them, consistent with the non-goal of time-based escalation.
- **Open question 4 (tab name)**: The tab is named **Desk** as the PRD's working name. If the design preference test favours **Support**, only the label changes; the behavior is the same.
- **Agent definition**: The PRD defines agents both as members of agent teams and as anyone with write access to issues in the desk repository. Both groups are treated as agents (FR-033). Agents with write access to the repository's issues but no team keep their existing repository access and gain desk access.
- **Attribution by address**: The sender's address is trusted as stated in the `From` header, as the PRD requires. Because email headers can be forged, a message can be attributed to a Gitea account it was not sent from. Mitigating this (for example, requiring a verification step before attribution) is a planning decision and is out of scope for this specification.
- **Escalation visibility**: Engineers' comments on an escalated issue are visible to agents on the request, even though agents cannot open the engineering repository. This is intended and is the reason for FR-017.
- **Bot permissions**: Granting the desk bot rights across the organization is what allows escalation to any repository without agent access. The scope of those rights is a planning decision; the requirement is that the bot is the only account that performs the escalation write.
- **Acknowledgement**: The acknowledgement is sent only for the first message of a request, not for each threaded reply.
- **Reopening**: A closed request reopens when a reporter or CC participant replies; agents reopen explicitly with `/reopen` or the web interface.
- **Portal scope**: The portal lists requests across all desks of the instance, as the PRD specifies. Each request is shown only to addresses that are reporter or CC participant on it.
- **Mail server**: Operators configure forwarding from their public support address to the desk address. Per-desk custom email domains are out of scope (PRD §3).
- **Platform**: Email intake requires the instance's incoming-mail settings to be enabled. The web form and portal work without email intake.
- **Non-goals (1.27)**: SLA timers, business hours, escalation policies by time, live chat, phone, social channels, satisfaction surveys, reporting beyond the counters in FR-042, and automatic or AI-assisted triage are out of scope.
- **Dates**: Target release is Gitea 1.27 (feature freeze 2027-03-15, release 2027-04-20). Milestones are in the PRD and are not part of this specification.
- **Documentation**: An admin guide, "Setting up Service Desk", covering mail forwarding is a delivery item, not a behavior requirement.
