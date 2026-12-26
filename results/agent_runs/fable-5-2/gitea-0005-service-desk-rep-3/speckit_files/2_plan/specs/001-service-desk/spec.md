# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD, approved for build, target release Gitea 1.27)

## Overview

Service Desk lets a repository accept requests from people who have no Gitea account. Customers write to a support address or fill in a web form; each message becomes a request in a desk repository; support staff (agents) answer from Gitea; customers receive answers by email and can follow their requests in a lightweight portal; and when a request turns out to be a bug, an agent escalates it to the engineering repository that owns the code.

Goals carried over from the PRD, referenced throughout this document:

- **G1 — No account needed.** Anyone can open a request by email or web form and follow it by email and in the portal.
- **G2 — Requests are issues.** Labels, milestones, projects, assignees, references and search work on requests with no new tooling.
- **G3 — Customer contact details stay with support.** A customer's email address, name and request content are visible only to the reporter, the people they included, and the desk's agents.
- **G4 — Internal notes are internal.** Internal notes are never shown to reporters or CC participants on any channel.
- **G5 — Support staff don't need code access.** Agents can work requests and hand them to engineering without access to engineering repositories.
- **G6 — One history per person.** A customer with a Gitea account sees their requests in their account, and agents see one history for them.

Personas: **Reporter** (customer, usually without an account), **CC participant** (colleague the reporter included or who joined the thread), **Registered reporter** (reporter whose verified email address belongs to a Gitea account), **Desk agent** (member of an agent team of the desk, or anyone who can write to issues in the desk repository), **Desk admin** (administrator of the desk repository), **Engineering** (members of the code repositories that receive escalations).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer emails support and an agent answers (Priority: P1)

A customer without a Gitea account writes to a company's support address. The message becomes a request in the desk repository, and the customer and everyone they put on Cc receive an acknowledgement with the request number. An agent opens the desk queue, takes the request, and writes a public reply, which reaches the customer and CC participants by email. The customer replies from their mail client and the reply lands on the same request.

**Why this priority**: This is the whole product in its smallest form. Without email in, reply out and reply back in, nothing else has value.

**Independent Test**: Enable a desk on a repository, send an email to its desk address from an address with no account, answer it as an agent, reply to the answer from the mail client, and confirm one request holds the whole conversation and every participant got the right emails.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** a person without an account emails the desk address, **Then** a request is created with the subject as title and the message as content, the sender is recorded as reporter, and the sender receives an acknowledgement naming the request number and telling them they can reply to add information.
2. **Given** an incoming message with other addresses on To and Cc, **When** the request is created, **Then** those addresses become CC participants and receive the same acknowledgement, and the desk's own address does not become a participant.
3. **Given** an open request, **When** an agent posts a public reply, **Then** the reporter and all CC participants receive it by email, with the request's own reply address as the address replies go to.
4. **Given** a customer received a public reply, **When** they reply from their mail client, **Then** the reply is appended to the same request as a public comment and no new request is opened.
5. **Given** a customer replies to the plain desk address instead of the request's reply address, **When** the message refers to an earlier email Gitea sent about a request, **Then** it is appended to that request instead of opening a new one.
6. **Given** an incoming message with attachments, **When** it is processed, **Then** the attachments are stored on the request subject to the instance's existing attachment type and size limits.
7. **Given** an incoming message that is an automatic reply (out-of-office, bounce), **When** it is processed, **Then** it is dropped and neither creates a request nor adds a comment.
8. **Given** a public-reply email, **When** the customer reads it, **Then** the previous public message of the thread is quoted below the new reply.
9. **Given** a request is closed or reopened, **When** the state changes, **Then** the reporter and CC participants are told by email.

---

### User Story 2 - Customer data and internal notes stay inside the desk (Priority: P1)

An agent discusses a request with colleagues in internal notes before answering the customer. Neither the customer nor anyone outside the desk's agents ever sees those notes. Equally, people who can see the desk repository but are not agents — including anonymous visitors of a public repository that has a desk — never see requests, customers' names or email addresses.

**Why this priority**: G3 and G4 are promises to customers and to support teams. A desk that leaks a customer's email address or an agent's candid note is worse than no desk, and a desk on a public repository (the OpenCairn case) makes this reachable by anyone on the internet.

**Independent Test**: On a public repository with a desk, create a request with an internal note and a public reply. As an anonymous visitor, as a signed-in non-agent who watches the repository, as the reporter in the portal, and as the reporter by email, try every way of reaching the request and confirm what each can see.

**Acceptance Scenarios**:

1. **Given** a request with an internal note, **When** the reporter or a CC participant views the request in the portal, receives any email about it, or (as a registered reporter) views it in their account, **Then** the internal note and its attachments are absent.
2. **Given** an internal note was the most recent entry on a request, **When** an agent then posts a public reply, **Then** the email to the customer quotes the previous *public* message, never the internal note.
3. **Given** a desk on a public repository, **When** a person who is not an agent, reporter or CC participant of a request tries to reach it — by its number, by direct link, through the issue list, search, a cross-reference, an activity feed, a dashboard, a project board, the programmatic interface or an attachment link — **Then** they learn nothing about its title, content, participants or attachments.
4. **Given** a non-agent watches a desk repository, **When** a request is created or replied to, **Then** they receive no notification about it.
5. **Given** an agent, **When** they open a request, **Then** they see the reporter's name and address, the CC participants, public replies and internal notes, with internal notes visually distinct from public replies.
6. **Given** an agent is composing a comment, **When** they choose between public reply and internal note, **Then** the choice is explicit and visible before sending, so a note cannot be sent to the customer by accident.
7. **Given** an integration subscribed to the repository's existing issue and comment events, **When** an internal note is written, **Then** the note is not delivered to that integration.

---

### User Story 3 - An agent works the desk queue (Priority: P1)

An agent opens the Desk tab of the desk repository and sees the open requests with reporter, last activity, assignee and labels. They filter to unassigned requests, assign one to themselves, label it, answer it and close it — using the buttons or by typing quick actions in their comment.

**Why this priority**: Agents need a working surface to handle more than a handful of requests; it completes the minimum loop together with stories 1 and 2.

**Independent Test**: With several requests in different states, open the Desk tab as an agent, apply each filter, and work one request to closure using quick actions only.

**Acceptance Scenarios**:

1. **Given** an agent, **When** they open the Desk tab, **Then** they see open requests with reporter, last activity, assignee and labels.
2. **Given** the queue, **When** the agent applies the filters *unassigned*, *mine*, *waiting on customer* or *escalated*, **Then** only matching requests are listed.
3. **Given** a person who is not an agent, **When** they view the repository, **Then** the Desk tab is not offered and the queue cannot be opened.
4. **Given** an agent's comment containing `/close`, `/reopen`, `/label <name>`, `/assign @user` or `/escalate <owner>/<repo>` on a line of its own, **When** the comment is saved, **Then** the action is applied with the agent's own permissions and the action line is not shown to the customer.
5. **Given** a reporter's or CC participant's message containing such a line, **When** it is appended to the request, **Then** it is treated as plain text and no action is applied.
6. **Given** agents watch the desk repository, **When** a request is created or a customer replies, **Then** they are notified through Gitea's normal notifications.
7. **Given** a team granted only the Service Desk permission on the desk repository, **When** a member signs in, **Then** they can work requests there and have no access to code, pull requests or any other repository.

---

### User Story 4 - Colleagues join a forwarded thread (Priority: P2)

A customer forwards the support thread to a colleague, who replies. The colleague's reply lands on the request and the colleague receives later replies. The thread survives forwarding, different mail clients and people being added along the way.

**Why this priority**: Customers do this constantly (the Nordpeak case); without it, replies from colleagues open duplicate requests or vanish.

**Independent Test**: Forward a public-reply email to a third address, reply from there, and confirm the reply is on the request and the third address receives the next public reply.

**Acceptance Scenarios**:

1. **Given** a person who received a forwarded thread, **When** they reply to the request's reply address, **Then** the reply is appended as a public comment and they become a CC participant who receives later public replies.
2. **Given** a person who was never sent any email about a request and knows only the desk repository's name and the request number, **When** they try to write to the request or join it, **Then** they cannot: their message does not reach the request and they do not become a participant.
3. **Given** a new CC participant joined through the thread, **When** agents look at the request, **Then** they see who joined and how (at intake, through the thread, or added by an agent).
4. **Given** a participant was added by mistake, **When** an agent removes them, **Then** they receive no further emails and no longer see the request in the portal.

---

### User Story 5 - Escalating a request to engineering (Priority: P2)

An agent decides a request is a bug. They click Escalate, choose the engineering repository, add a summary and confirm. An issue appears in the engineering repository with a link back; the request shows where it was escalated and the state of that issue. Engineers discuss in their own issue as usual; their comments show up on the request as internal notes so the agent can keep the customer informed, and the agent sees when the issue is closed. The agent needs no access to the engineering repository.

**Why this priority**: This is what replaces "copying tickets into issues", the most painful task named in the survey, and the primary ask of the Halvard case. It depends on stories 1–3.

**Independent Test**: As an agent with only the Service Desk permission, escalate a request to a private repository of the same owner, comment on and close the new issue as an engineer, and confirm what the agent sees on the request and what the agent still cannot see in the engineering repository.

**Acceptance Scenarios**:

1. **Given** a desk whose owner is an organization that has allowed escalation for it, **When** an agent escalates a request to a repository of that organization, **Then** an issue is opened there with the request's title, the agent's summary, the request's labels (created there if missing) and a link back to the request.
2. **Given** an escalated request, **When** an agent views it, **Then** it shows the escalated issue's reference, title and current state.
3. **Given** an escalated issue, **When** an engineer comments on it or closes it, **Then** an internal note with the engineer's name and the comment or state change appears on the request.
4. **Given** an agent without access to the engineering repository, **When** escalation has happened, **Then** the agent can see only the escalated issue's reference, title, state and mirrored comments — nothing else of that repository becomes visible or changeable to them.
5. **Given** an escalated issue, **When** an engineer views it, **Then** it is clearly marked as an escalation from a desk whose agents will see the comments written on it.
6. **Given** escalation, **When** the issue is created in the target repository, **Then** it does not automatically carry the customer's name, email address, CC list or message content.
7. **Given** an agent types `/escalate <owner>/<repo>` in a comment in the web interface, **When** the comment is saved, **Then** the request is escalated exactly as through the button.
8. **Given** a repository that belongs to a different owner than the desk, or a desk not allowed to escalate, **When** an agent tries to escalate to it, **Then** the escalation is refused with an explanation.

---

### User Story 6 - Following requests in the portal (Priority: P2)

A reporter opens the portal, enters their email address and receives a sign-in link. After following it they see every request on which their address is reporter or CC participant, across all desks of the instance, with public replies and attachments, and they can reply and upload files.

**Why this priority**: Gives account-less customers one place to see everything and a channel that does not depend on finding old emails. Email alone (story 1) already works without it.

**Independent Test**: With requests in two different desks for one address, sign in to the portal with that address and confirm both are listed, replies can be posted, and a request belonging to a different address cannot be opened.

**Acceptance Scenarios**:

1. **Given** the portal, **When** a visitor enters an email address, **Then** a sign-in link is sent to that address, and the page shows the same confirmation whether or not that address has any requests.
2. **Given** a sign-in link, **When** it is opened within 7 days, **Then** the visitor is in a portal session for that address; after 7 days it no longer works.
3. **Given** a portal session, **When** the visitor views their list, **Then** it contains exactly the requests on which their address is reporter or CC participant, across all desks.
4. **Given** a portal session, **When** the visitor opens a request, **Then** they see the public conversation and its attachments, and can reply and upload attachments; the reply appears on the request as a public comment from them.
5. **Given** a portal session, **When** the visitor tries to open a request or an attachment on which their address is not a participant, **Then** it behaves as if it does not exist.
6. **Given** any email Gitea sends about a request, **When** it is forwarded to someone else, **Then** nothing in it lets the recipient into the original recipient's portal session.

---

### User Story 7 - Customers with accounts see their requests in their account (Priority: P3)

A customer's IT contact already has a Gitea account. When they email support from an address verified on that account, the request appears under **My requests** on their dashboard, and agents see that the reporter is that account, with the customer's other requests one click away.

**Why this priority**: The Quayside case; valuable for customers who already hold accounts but not needed for a desk to function.

**Independent Test**: Email a desk from an address verified on an account, sign in as that account and find the request under My requests; repeat from an address that is on an account but not verified and confirm no link to that account is made.

**Acceptance Scenarios**:

1. **Given** an account with a verified email address, **When** a request has that address as reporter or CC participant, **Then** the request appears under My requests for that account, showing the public conversation only.
2. **Given** an address that is attached to an account but has not been verified by its owner, **When** a request arrives from it, **Then** the request is handled as coming from a person without an account and does not appear in that account.
3. **Given** a message whose sender Gitea can confirm is the account holder (see FR-011), **When** it is processed, **Then** the request or comment is shown as written by that account.
4. **Given** a message that merely claims an account holder's address as sender and cannot be confirmed, **When** it is processed, **Then** it is shown as received from that address through the desk, is not presented as written by the account, and carries none of the account's permissions.
5. **Given** an agent viewing a request from a registered reporter, **When** they look at the reporter, **Then** they can reach that person's other requests in the same desk.

---

### User Story 8 - Opening a request through the web form (Priority: P3)

A project links its desk's web form from its website. A visitor enters name, email, subject, description and attachments and submits; a request is created just as if they had emailed it, and they receive the acknowledgement by email.

**Why this priority**: A second intake channel for desks that do not want to publish an address, and the only one on instances without incoming email. Email intake covers most partners.

**Independent Test**: Enable the form on a desk, submit it as an anonymous visitor, and confirm the request, the acknowledgement email and the captcha behaviour.

**Acceptance Scenarios**:

1. **Given** a desk with the web form enabled, **When** a visitor submits name, email, subject, description and attachments, **Then** a request is created with the same result as an email from that address, and the acknowledgement is sent to it.
2. **Given** a desk with the web form disabled, or a disabled desk, **When** someone opens the form address, **Then** it is not available.
3. **Given** the instance has a captcha configured, **When** the form is shown, **Then** the captcha must be solved to submit.
4. **Given** an anonymous visitor enters an email address that belongs to someone's account, **When** they submit, **Then** the request is not presented as written by that account (the address is unconfirmed, as in story 7 scenario 4).
5. **Given** many submissions from one origin in a short time, **When** the limit is exceeded, **Then** further submissions are refused for a while.

---

### User Story 9 - Setting up and running a desk (Priority: P3)

An instance administrator turns Service Desk on for the instance. A desk admin enables the desk on a repository, chooses agent teams, edits the acknowledgement text, turns the web form and the downloading of images referenced in emails on or off, and sees the address customers should write to. Integrations can read the queue, manage participants, escalate and change the desk's settings programmatically, and can subscribe to desk events.

**Why this priority**: Required for anyone to use the feature, but simple; a minimal version (enable + address) is implied by story 1 and the rest can follow.

**Independent Test**: With Service Desk off, confirm nothing desk-related is offered; turn it on, enable a desk as repository admin, change each setting and confirm its effect and its audit record.

**Acceptance Scenarios**:

1. **Given** Service Desk is off for the instance (the default), **When** anyone uses Gitea, **Then** no desk settings, tabs, addresses, form or portal are available.
2. **Given** Service Desk is on, **When** a repository admin enables the desk in the repository's settings, **Then** the desk address is displayed and mail to it creates requests.
3. **Given** a desk, **When** the desk admin selects agent teams, **Then** members of those teams become agents of that desk and of no other.
4. **Given** a desk admin edits the acknowledgement text, **When** the next request arrives, **Then** the acknowledgement uses the new text.
5. **Given** a desk is enabled or disabled, its agent teams change, or its web form is toggled, **When** the change is saved, **Then** an audit record is written.
6. **Given** a desk is disabled, **When** mail arrives at its address or at one of its requests' reply addresses, **Then** no request or comment is created.
7. **Given** an integration acting for an agent, **When** it lists requests, lists or adds participants, or escalates, **Then** it succeeds under the same rules as the agent in the web interface; **and given** one acting for a non-agent, **Then** it is refused. Reading and changing desk settings is limited to desk admins.
8. **Given** an integration subscribed to desk events, **When** a request is created, publicly replied to or escalated, **Then** it is notified.
9. **Given** a desk admin, **When** they look at the desk's figures, **Then** they see requests created by source, median first-response time, requests escalated and requests reopened by customers.

---

### Edge Cases

- **Forged sender.** The sender line of an email can be set to anything. A message claiming an agent's or administrator's address must never gain that person's identity or permissions unless Gitea can confirm it (FR-011); quick actions in such a message are ignored.
- **Guessing addresses.** Owner name, repository name and request numbers are known or guessable. Knowing them must not be enough to write into a request or become a participant (FR-015, FR-016).
- **Ambiguous names.** Owner and repository names may themselves contain hyphens and digits (`acme/support-12` versus request 12 of `acme/support`, `a-b/c` versus `a/b-c`). Every desk and reply address must resolve to exactly one desk or request (FR-003).
- **Images that point inward.** A message can reference an "image" located on the operator's internal network or the server itself. Such references are not fetched, and nothing about what was or was not reachable is disclosed (FR-008, FR-009).
- **"Images" that are not images.** A reference that returns a web page, script or other non-image content is not stored; the request shows that the image was unavailable.
- **Too many or too large images.** References beyond the per-message count or per-image size limit are left as unavailable.
- **Message with no subject or no readable text.** A request is still created with a placeholder title; an empty body is allowed when attachments are present.
- **Attachment refused by the instance's limits.** The request is created without that attachment and notes that a file was not accepted.
- **Mail loops.** A CC participant address that is itself a desk address, a reply address or the instance's sending address is not added as a participant; automatic replies are dropped.
- **Using the desk to send unwanted mail.** A sender can name arbitrary addresses as reporter or on Cc so that they receive acknowledgements. Intake limits the number of CC participants taken from one message and the rate of requests and sign-in links per sender/origin (FR-019).
- **Reply to a closed request.** The reply is appended and agents are notified; the request reopens so it returns to the queue and counts as reopened by the customer.
- **Request to a disabled desk or after the desk repository is archived, transferred, renamed or deleted.** No request is created for a disabled or archived desk. After rename or transfer the new address works; whether old addresses keep working follows Gitea's existing redirect behaviour for the repository.
- **Reporter address changes ownership of an account.** If an address stops being a verified address of an account, its requests leave that account's My requests; the portal continues to work for whoever controls the address.
- **Escalation target unavailable.** If the target repository is archived, has issues turned off or was deleted, escalation is refused with a reason; if it disappears afterwards, the request keeps the last known reference and state.
- **Escalating twice.** A request may be escalated to more than one repository; each escalation is shown separately.
- **Comment on an escalated issue is edited or deleted.** The mirrored internal note keeps the original text; it is a record of what was said, not a live copy.
- **Captcha not configured.** The web form works without a captcha and relies on rate limiting alone; the settings page tells the desk admin so.

## Requirements *(mandatory)*

### Functional Requirements

#### Intake

- **FR-001**: An instance administrator MUST be able to turn Service Desk on or off for the whole instance; it is off by default. Email intake additionally requires the instance's incoming-email processing to be on; the web form and portal work without it.
- **FR-002**: Each enabled desk MUST have one desk address, derived from the instance's incoming-mail address pattern and the desk's owner and repository names, shown to the desk admin. Existing reply-by-email and unsubscribe addresses MUST keep working unchanged.
- **FR-003**: Every desk address and request reply address MUST resolve to exactly one desk or request, whatever characters owner and repository names contain.
- **FR-004**: Each message received at a desk address that does not belong to an existing request MUST create a request in that desk's repository, with the subject as title and the message text as content, marked as a desk request and recording whether it came by email or web form.
- **FR-005**: Attachments MUST be stored on the request under the instance's existing attachment rules and limits.
- **FR-006**: The reporter of a request is the address in the message's sender line (web form: the email field). Other addresses on To and Cc, except the desk's own addresses, MUST become CC participants.
- **FR-007**: Messages that contain only formatted (HTML) content MUST be converted so that they read correctly as request content.
- **FR-008**: When the desk has image downloading on, images referenced by a message — embedded in the message or located elsewhere — MUST be stored with the request and the request content MUST point to the stored copies, so that viewing a request never loads third-party content and the request stays readable after the sender's links expire. Downloading MUST respect the per-message count limit (default 20), the per-image size limit (default 5 MB) and a time limit per image.
- **FR-009**: Image downloading MUST:
  - (a) contact only destinations the instance permits for outbound requests, never the server itself or the operator's internal network, including when a destination redirects;
  - (b) store only content that is verifiably an image of a type Gitea already displays safely, regardless of what the remote side declares it to be;
  - (c) when an image cannot be stored, put a short "image unavailable" placeholder naming the original location in its place, and MUST NOT store or show any part of the remote response or any detail that reveals what the server could reach.
- **FR-010**: Automatic replies MUST be dropped as they are for reply-by-email today.

#### Sender identity

- **FR-011**: Content MUST be shown as written by a Gitea account, and MUST carry that account's permissions, only when Gitea has confirmed the sender is that account holder: they are signed in, or the message arrived by email and the instance has verified that it genuinely originates from an address verified on that account. A sender line alone is not confirmation.
- **FR-012**: In all other cases the request or comment MUST be shown as received through the desk from the stated name and address, authored by the desk's automated identity (FR-036), with no account permissions.
- **FR-013**: A request MUST be linked to a Gitea account — for My requests and for the agent's view of the reporter — when the reporter or CC address is one that the account's owner has verified. Unverified addresses, including an unverified primary address, MUST NOT create a link.

#### Threading

- **FR-014**: Every email Gitea sends to reporters and CC participants about a request MUST direct replies to that request's reply address, which stays valid for the life of the request and works when saved, forwarded or pasted into a new email by someone who has no Gitea account.
- **FR-015**: A request's reply address and the references carried by emails about it MUST NOT be derivable from the owner name, repository name and request number alone.
- **FR-016**: A message received at a request's reply address, or at the plain desk address while referring to an email Gitea sent about a request, MUST be appended to that request as a public comment. If its sender is not yet a participant, the sender MUST be added as a CC participant. No other route lets a non-participant write to or join a request, apart from being added by an agent.
- **FR-017**: Agents MUST be able to see each participant's role (reporter or CC) and how they were added (intake, thread, agent), and MUST be able to add and remove CC participants.
- **FR-018**: A reply to a closed request MUST be appended and MUST reopen the request.
- **FR-019**: Intake MUST limit the number of CC participants accepted from one message, and MUST rate-limit request creation and sign-in-link emails per sender and origin, so the desk cannot be used to flood third parties with mail.

#### Visibility and confidentiality

- **FR-020**: A request — its existence, title, content, attachments, reporter and participants — MUST be visible only to the desk's agents, to its reporter and CC participants (public parts only), and to nobody else, on every surface: the request page, issue lists, the Desk tab, search, cross-references, activity feeds, dashboards, project boards, notifications, attachment links and the programmatic interface. This holds for public repositories.
- **FR-021**: Reporter and participant names and addresses MUST be kept as request details shown to agents, not written into the request's content.
- **FR-022**: Agents MUST be able to post either a public reply or an internal note, choosing explicitly before sending. Internal notes and their attachments MUST be visible to agents only and MUST never reach a reporter or CC participant through any channel, including quoted text in emails, the portal, My requests and notifications.
- **FR-023**: Notifications about requests through Gitea's normal notification system MUST go only to people who are agents of the desk; agents who watch the desk repository are notified of new requests and replies as for any issue.
- **FR-024**: Existing issue and comment events for integrations MUST fire for requests and public replies as for other issues in the repository, and MUST NOT carry internal notes. A new desk event MUST be available for request created, publicly replied and escalated.

#### Agent workspace

- **FR-025**: The desk repository MUST offer agents a Desk tab listing open requests with reporter, last activity, assignee and labels, with filters for unassigned, mine, waiting on customer and escalated.
- **FR-026**: Requests MUST support labels, milestones, projects, assignees, references and search exactly as issues do, for the people allowed to see them.
- **FR-027**: Quick actions — `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>` — on a line of their own in a comment MUST be applied after the comment is saved, only when the comment's author is confirmed (FR-011) as an agent of the desk, and with that agent's permissions. Action lines MUST be omitted from what is sent to customers. In anyone else's message they are plain text.
- **FR-028**: A new repository permission **Service Desk** MUST exist. A team with write on it for a repository is an agent team of that repository's desk; granting only this permission gives no access to code, pull requests or other repositories. Anyone who can write to issues in the desk repository is also an agent.

#### Escalation

- **FR-029**: An agent MUST be able to escalate a request to a repository of the desk repository's owner without holding any access to that repository. For an organization-owned desk, escalation MUST first be allowed for that desk by an owner of the organization; once allowed, any repository of the organization that accepts issues can be chosen, including ones created later.
- **FR-030**: Escalation MUST open an issue in the chosen repository with the request's title, the agent's summary, the request's labels (created in the target when missing) and a link back to the request. Before confirming, the agent MUST be able to edit the title and summary. The customer's name, addresses and message content MUST NOT be copied automatically.
- **FR-031**: The request MUST show each escalated issue's reference, title and state.
- **FR-032**: New comments on an escalated issue MUST be copied to the request as internal notes naming the engineer, and closing or reopening the escalated issue MUST add an internal note.
- **FR-033**: An escalated issue MUST be visibly marked for its readers as an escalation whose comments are shared with the originating desk's agents.
- **FR-034**: Escalation MUST NOT give agents any view of or ability in the target repository beyond FR-031 and FR-032.
- **FR-035**: Escalation MUST be refused, with a reason, for repositories of another owner and for repositories that do not accept issues.
- **FR-036**: Requests from unconfirmed senders, escalated issues and mirrored notes are authored by an automated desk identity that cannot sign in. That identity MUST hold only the abilities these tasks need — acting on its desk's requests, and opening issues and applying labels in permitted escalation targets — and MUST NOT hold ownership or administrative rights over the organization or its repositories.

#### Portal

- **FR-037**: The portal MUST accept an email address and send a sign-in link to it, valid for 7 days by default (configurable by the instance administrator). The response MUST be the same whether or not the address has requests. Sign-in links MUST be unguessable and MUST be sent only in the message produced by this step — never embedded in acknowledgements, replies or other emails, which link to the portal's entry page instead.
- **FR-038**: A portal session MUST list every request on which the session's address is reporter or CC participant, across all desks of the instance, and nothing else.
- **FR-039**: In a portal session the visitor MUST be able to read the public conversation and its attachments, reply, and upload attachments under the instance's attachment limits. A reply is a public comment attributed to the session's address.
- **FR-040**: Requests and attachments outside FR-038 MUST be indistinguishable from non-existent ones in the portal.
- **FR-041**: Registered reporters MUST see the requests linked to their account (FR-013) on their dashboard under **My requests**, with the same content the portal would show.

#### Web form

- **FR-042**: When the desk admin enables it, the desk MUST offer a form at a stable address under the desk repository that takes name, email, subject, description and attachments and creates a request with the same handling as an email from that address (FR-004 to FR-013). The form MUST use the instance's captcha when one is configured and MUST be rate-limited.

#### Notifications to customers

- **FR-043**: On request creation the reporter and CC participants MUST receive an acknowledgement, using the desk's acknowledgement text, that names the request number, invites them to reply by email and links to the portal.
- **FR-044**: Reporters and CC participants MUST be emailed on every public reply and on close and reopen. A public-reply email MUST quote the previous public message of the thread below the new reply.
- **FR-045**: Emails to customers MUST show the desk's name as sender name and MUST NOT expose agents' email addresses.

#### Administration

- **FR-046**: Repository admins of the desk repository MUST be able to enable and disable the desk, choose agent teams, edit the acknowledgement text, toggle the web form and toggle image downloading (on by default), from the repository's settings.
- **FR-047**: Enabling or disabling a desk, changing its agent teams, toggling its web form and allowing or revoking escalation MUST each be recorded in the audit log.
- **FR-048**: The programmatic interface MUST let agents list a desk's requests, list and add a request's participants and escalate a request, and MUST let desk admins read and change the desk's settings, under the same rules as the web interface. Requests and their comments are also reachable through the existing issue interface under FR-020 and FR-022.
- **FR-049**: Each desk MUST report: requests created by source, median first-response time, requests escalated, and requests reopened by customers.
- **FR-050**: Intake MUST leave a diagnostic record per processed message (desk, request number, sender address, number of attachments and images) at the most verbose logging level only.
- **FR-051**: An administrator guide "Setting up Service Desk" MUST explain enabling the feature, forwarding a company's `support@` address to a desk address, and the sender-confirmation and outbound-request settings that FR-009 and FR-011 rely on.

### Key Entities

- **Desk**: The service-desk configuration of one repository: whether it is enabled, its agent teams, acknowledgement text, web-form switch, image-download switch, and whether escalation across the organization is allowed.
- **Request**: An issue in the desk repository marked as a desk request, with its reporter (name, address, linked account if any), its source (email or web form) and the identifiers needed to thread later messages.
- **Participant**: An email address attached to a request as reporter or CC, with how it was added (intake, thread, agent) and the linked account if the address is verified on one.
- **Comment visibility**: Every comment on a request is either a public reply or an internal note.
- **Portal sign-in link**: A time-limited, unguessable credential tied to one email address.
- **Escalation**: A link between a request and the issue opened for it in another repository of the same owner, with who escalated and when.
- **Desk identity**: The automated author, one per owner, of requests from unconfirmed senders, escalated issues and mirrored notes.
- **Service Desk permission**: The repository permission that makes a team an agent team.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person without an account can open a request and receive its acknowledgement within 2 minutes of sending an email, and within 1 minute of submitting the web form.
- **SC-002**: 95% of customer replies sent from common mail clients (including after forwarding and with added recipients) land on the original request rather than opening a new one.
- **SC-003**: In verification testing, 0 internal notes are observable by reporters or CC participants across email, portal, My requests and notifications.
- **SC-004**: In verification testing on a public desk repository, 0 requests, customer names or customer addresses are observable by anyone who is not an agent or participant, across every surface listed in FR-020.
- **SC-005**: An agent holding only the Service Desk permission can take a request from the queue through reply, escalation and closure without being granted anything else, and after doing so can still see nothing of the engineering repository beyond the escalated issue's reference, title, state and mirrored comments.
- **SC-006**: An agent can escalate a request in under 30 seconds and at most 3 interactions, with no text copied by hand.
- **SC-007**: In verification testing, 0 messages with a forged sender line result in content shown as written by, or actions taken with the permissions of, the claimed account.
- **SC-008**: In verification testing, 0 image references pointing at the server or the operator's internal network are fetched, and no failed download exposes remote content to anyone.
- **SC-009**: A customer can go from the portal entry page to reading their requests in under 2 minutes, including receiving the sign-in link.
- **SC-010**: A desk admin can set up a working desk (enable, pick agent team, see the address) in under 5 minutes once the instance has the feature on.
- **SC-011**: 25% of surveyed administrators who run a separate helpdesk next to Gitea pilot Service Desk within two releases; the Halvard and Quayside design partners migrate off their current helpdesk by June 2027.
- **SC-012**: Existing reply-by-email and unsubscribe behaviour shows no regressions after the feature ships.

## Assumptions

### Scope

- Out of scope for 1.27, as in the PRD: SLA timers, business hours and time-based escalation policies; live chat, phone and social channels; satisfaction surveys and reporting beyond FR-049; per-desk custom email domains; automatic or AI-assisted triage.
- The PRD's system-design and data-model sections (pipeline reuse, queue names, table and column names, routes, configuration key names) are input for planning, not requirements of this specification, except where a behaviour they describe is restated above.
- Operators forward their public support addresses to desk addresses on their own mail server.

### PRD open questions, resolved

- Request titles are editable by agents only, not by reporters in the portal.
- No per-desk sender-name override in 1.27; the desk's name is used (FR-045).
- No automatic closing of requests that wait on the customer; that belongs with the SLA work.
- The tab is named "Desk" unless design's preference test says otherwise before feature freeze; the name is a label and changes nothing else.

### Decisions where the PRD's design conflicted with its own goals

These depart from the letter of the PRD. Each keeps the stated user outcome and removes a way of breaking G3, G4 or G5 or of misusing the instance. They should be confirmed with the PM and engineering lead before planning.

1. **Sender identity (PRD FR-3, FR-9, FR-12, §7.1).** The PRD attributes a message to a Gitea account whenever the sender line matches one of its addresses, and runs quick actions as the comment's author. A sender line can be forged by anyone, so this would let an outsider post as any user and, by naming an agent's address, close, reassign and escalate requests. FR-011 to FR-013 and FR-027 separate *linking* a request to an account (by verified address, which is all G6 and My requests need) from *acting as* the account (only when the sender is confirmed). On instances that cannot confirm email senders, emailed quick actions are not applied and agents use the web interface; this narrows Flow D step 4.
2. **Verified addresses only (PRD FR-3).** The PRD matches "the primary or an activated secondary" address, while its §7.1 says activated addresses only. An unverified primary address would let someone register an account with a customer's address and collect that customer's requests. FR-013 requires verification for every address.
3. **Reply addresses and thread references (PRD FR-6, FR-7, FR-8, §7.6).** With a reply address made of owner, repository and request number, and predictable message references, anyone who can guess a request number could write into the request and, through the join-on-reply rule, become a CC participant who then reads the whole conversation in the portal. FR-015 requires an unguessable element; forwarding, saving and pasting still work, so the Nordpeak outcome is unchanged. The exact address format is left to planning, which must also satisfy FR-003.
4. **Where requests are visible (PRD §7.5, FR-19, §9 webhooks).** The PRD hides requests only from the Issues list and treats them as ordinary issues elsewhere, starts each request body with the reporter's name, address and Cc list, and notifies all watchers. On a public repository (the OpenCairn setup the PRD recommends) that publishes customers' addresses and messages to anyone, and to any watcher by email. FR-020, FR-021 and FR-023 restrict every surface to agents and participants and keep contact details out of the content. Engineers who are not agents see an escalated issue, not the request.
5. **Internal notes in integrations and quotes (PRD §9, FR-18).** Existing comment events would deliver internal notes to chat integrations, and "quote the previous message" would quote an internal note to the customer when it is the latest entry. FR-024 and FR-044 exclude internal notes from both. Existing events still fire for requests and public replies as the PRD asks; whoever configures such an integration on a desk repository is thereby choosing to send request content to it.
6. **Remote images (PRD FR-4, §7.2).** Fetching sender-supplied locations from the server, keeping whatever content type the remote side declares, and saving the status and first 2 KB of failed responses as an attachment the reporter can read in the portal would let an outsider make the server read internal systems and hand back the result, and would store hostile content as "images". FR-009 keeps the feature and removes those three behaviours; agents still learn which image did not come through. Planning note: this instance's outbound allow-list is not enforced on requests sent through a configured proxy, so honouring the proxy settings alone does not satisfy FR-009(a).
7. **The desk's automated identity (PRD §7.3).** Adding the bot to the organization's Owners team would give an automated account, driven by content from anonymous senders, full control of the organization, created as a side effect of a repository admin enabling a desk. FR-036 limits it to what its tasks need.
8. **Who may switch on escalation (PRD FR-13, §7.4, §10).** Escalation deliberately lets agents create issues and labels in repositories they cannot access, see mirrored comments from them, and choose among all of the owner's repositories, private ones included. Since any repository admin can enable a desk and name themselves an agent, FR-029 requires an organization owner to allow it once per desk; after that it behaves as the PRD describes, with no per-repository setup. FR-033 tells engineers their comments are shared, and FR-030 keeps customer details from being copied into a repository with a wider audience.
9. **Portal sign-in links (PRD Flow A, FR-15).** The acknowledgement "with a link to the portal" is read as a link to the portal's entry page, not a sign-in link, because customers forward these emails and a sign-in link opens every request of that address across all desks (FR-037). The 7-day validity is kept as specified.

### Other defaults chosen

- A reply to a closed request reopens it (FR-018); this is what "requests reopened by customers" counts.
- Mirrored engineering comments are copies taken when written; later edits or deletions are not propagated.
- A request can be escalated more than once.
- Only agents add or remove participants outside intake and threading.
- A registered reporter keeps whatever abilities Gitea gives the author of an issue only when the request was created by a confirmed sender; otherwise they interact as any reporter does.
- Limits in FR-019 and FR-042 get conservative defaults in planning and are adjustable by the instance administrator.
- "Waiting on customer" means the most recent public message on an open request is from an agent.
- Median first-response time is measured from request creation to the first public reply by an agent.

### Dependencies

- The instance's outgoing mail must be configured for any customer-facing email; incoming mail must be configured for email intake.
- Confirming email senders (FR-011) depends on the operator's receiving mail server recording whether a message passed sender authentication.
- Existing Gitea capabilities are reused: issues, labels, teams and repository permissions, attachments and their limits, captcha, notifications, audit log, and integration events.
