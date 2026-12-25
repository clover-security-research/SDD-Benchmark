# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (product requirements document, target release 1.27)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer emails support and gets an answer (Priority: P1)

A customer without a Gitea account writes to a support address. Gitea turns the message into a request in a desk repository and acknowledges it. A support agent opens the desk queue, takes the request, optionally writes an internal note, and sends a public reply that reaches the customer (and anyone they copied) by email. The customer replies from their mail client and the reply lands on the same request.

**Why this priority**: This is the core loop. Without intake, replies and threading there is no Service Desk. It alone replaces a shared mailbox.

**Independent Test**: Enable a desk, send an email to its address, confirm a request and an auto-reply appear, post a public reply as an agent, confirm the customer receives it, reply as the customer and confirm the reply is appended to the same request.

**Acceptance Scenarios**:

1. **Given** an enabled desk and an email from an unknown address with two people on `Cc`, **When** the message arrives at the desk address, **Then** one request is created with the subject as title and the message as body, the sender is recorded as reporter, the Cc'd people become CC participants, and the reporter and CC participants receive an auto-reply containing the request number and a portal link.
2. **Given** an open request, **When** an agent posts a public reply, **Then** the reporter and all CC participants receive it by email, and replies to that email go to the request's own reply address.
3. **Given** an open request, **When** an agent posts an internal note, **Then** no email is sent to the reporter or CC participants and the note is visible only to agents.
4. **Given** a customer replies to a Gitea email, **When** the reply arrives at the request's reply address, **Then** it is appended as a public comment on that request and agents are notified through normal notifications.
5. **Given** an automatic reply (out-of-office, bounce, auto-submitted message) arrives at the desk, **When** it is processed, **Then** it is dropped and creates no request or comment.
6. **Given** an email that contains only HTML, **When** it becomes a request, **Then** the body is readable plain-formatted text and referenced images are stored with the request instead of loaded from third-party servers.

---

### User Story 2 - Threads survive forwarding and added colleagues (Priority: P1)

A customer forwards a Gitea reply to a colleague, or a colleague is added mid-thread. The colleague's reply joins the existing request instead of opening a new one, and the colleague is kept in the loop from then on.

**Why this priority**: Nordpeak's explicit requirement; broken threading produces duplicate requests and lost context, which is the main failure of shared mailboxes.

**Independent Test**: Forward a reply to a third address, reply from it to the request's reply address, and confirm the comment is appended and the third address receives later public replies.

**Acceptance Scenarios**:

1. **Given** a request with a reporter, **When** a colleague who is not yet a participant replies to the request's reply address, **Then** the reply is appended as a public comment and the colleague becomes a CC participant who receives later public replies.
2. **Given** a message to the plain desk address whose reply headers reference an email Gitea sent for a request and whose sender is already a participant, **When** it is processed, **Then** it is appended to that request instead of opening a new one.
3. **Given** a message to the plain desk address whose reply headers reference a request but whose sender is not a participant, **When** it is processed, **Then** it opens a new request carrying a note for agents that it may relate to the referenced request, and the sender is not added to the existing request.
4. **Given** a message arrives from an address belonging to a Gitea account, **When** it is appended to a request, **Then** it is attributed to that account only if the sender passes the sender-verification rule in the Assumptions; otherwise it is attributed to the sender as an ordinary participant.

---

### User Story 3 - Escalate a request to engineering without code access (Priority: P1)

A support agent who has no access to engineering repositories hands a request to the team that owns the code, in one action. Engineering works the issue in its own repository; agents see progress on the request and keep the customer informed.

**Why this priority**: Halvard's primary ask and the main differentiator versus a standalone helpdesk (no copy-pasting between tools).

**Independent Test**: As an agent with only desk access, escalate a request to a private repository of the same owner and verify the issue exists there, the request shows its reference and state, engineer comments appear as internal notes, and closing it posts a note.

**Acceptance Scenarios**:

1. **Given** an agent with no access to repository R of the desk's owner, **When** the agent escalates a request to R with a summary, **Then** an issue is created in R with the request title, the summary, the request's labels (created in R if missing) and a link back to the request, and the request displays the issue's reference, title and state.
2. **Given** an escalated request, **When** an engineer comments on the escalated issue, **Then** the comment appears on the request as an internal note naming the engineer, and the customer sees nothing.
3. **Given** an escalated request, **When** the escalated issue is closed, **Then** an internal note is posted on the request and the displayed state changes to closed.
4. **Given** an agent writes `/escalate owner/repo` on its own line in a comment (web or email), **When** the comment is saved, **Then** the escalation happens as if the Escalate action had been used.
5. **Given** the escalation target is outside the desk owner's repositories, **When** an escalation is attempted, **Then** it is refused with a clear message.

---

### User Story 4 - Agent workspace: queue, quick actions, internal notes (Priority: P2)

Agents see a Desk tab listing open requests with reporter, last activity, assignee and labels, filter by unassigned, mine, waiting on customer, and escalated, and act on requests with public replies, internal notes and quick actions.

**Why this priority**: Makes the loop in Story 1 efficient for teams; a minimal agent flow is already covered by P1 stories.

**Independent Test**: Create several requests in different states, apply each filter and confirm the lists; use each quick action in a comment and confirm the effect.

**Acceptance Scenarios**:

1. **Given** requests that are unassigned, assigned, awaiting customer reply and escalated, **When** an agent applies each filter, **Then** exactly the matching open requests are listed.
2. **Given** an agent comment with `/close`, `/reopen`, `/label <name>`, `/assign @user` or `/escalate <owner>/<repo>` on its own line, **When** it is saved, **Then** the action is applied with the author's own permissions and the command line is not shown to or emailed to customers.
3. **Given** a customer (reporter or CC participant, by any channel) writes quick-action text such as `/close`, **When** the message is processed, **Then** no action is executed and the text is shown as ordinary content.
4. **Given** a quick action the author is not allowed to perform, **When** the comment is saved, **Then** the comment is kept, the action is not applied, and the author is told why.

---

### User Story 5 - Registered customers see requests in their account (Priority: P2)

A reporter whose email address belongs to a Gitea account has requests created under that account. They appear under **My requests** on the dashboard, and agents see one history for that person.

**Why this priority**: Quayside's primary ask (G6); valuable but the desk works without it.

**Independent Test**: Email the desk from the primary and from an activated secondary address of an account; confirm both requests appear in that account's My requests. Email from an unactivated address and confirm it does not.

**Acceptance Scenarios**:

1. **Given** a Gitea account with an activated secondary email, **When** a message or web form arrives from that address, **Then** the request belongs to that account and appears under My requests.
2. **Given** an address that exists only as an unactivated email, **When** a message arrives from it, **Then** it is handled as an unregistered reporter.
3. **Given** a registered reporter, **When** an agent views the reporter, **Then** all of that person's requests in the desk are findable in one place.

---

### User Story 6 - Customer portal (Priority: P2)

A customer enters their email address at the portal and receives a sign-in link. After signing in they see every request on which that address is the reporter or a CC participant, across all desks on the instance, with public replies and attachments, and can reply and upload files.

**Why this priority**: Lets customers follow requests without an account (G1) but email already works as the primary channel.

**Independent Test**: Request a link, open it, confirm the listing, reply with an attachment, confirm it is a public comment; confirm expired and already-used links fail.

**Acceptance Scenarios**:

1. **Given** any email address, **When** it is submitted at the portal, **Then** the response is identical whether or not requests exist for it, and a sign-in link is emailed only if the address is known to the desk system.
2. **Given** a valid link (default 7 days), **When** it is opened, **Then** a session shows only requests where that address is reporter or CC participant, never internal notes.
3. **Given** an expired or already-used link, **When** it is opened, **Then** access is refused and the visitor can request a new link.
4. **Given** a portal session, **When** the visitor replies or uploads a file, **Then** it is added as a public comment from that participant.
5. **Given** a portal visitor attempts to open a request they are not a participant of, **When** the page loads, **Then** it behaves as not found.

---

### User Story 7 - Web form (Priority: P3)

A visitor fills in a form (name, email, subject, description, attachments) linked from a project's website. The request is created exactly as if the visitor had emailed it.

**Why this priority**: Alternative channel for people who will not email; same pipeline as email.

**Independent Test**: Enable the form, submit it, confirm a request and auto-reply result; disable it and confirm the form is unavailable.

**Acceptance Scenarios**:

1. **Given** the web form is enabled and captcha is configured on the instance, **When** a visitor submits valid input after passing captcha, **Then** a request is created, sender rules and CC rules behave as for email, and the auto-reply is sent.
2. **Given** the web form is disabled for the desk or the desk is disabled, **When** the form address is visited, **Then** it behaves as not found.
3. **Given** invalid or incomplete input or oversized attachments, **When** it is submitted, **Then** the visitor sees what to correct and nothing is created.

---

### User Story 8 - Configure and operate a desk (Priority: P2)

An instance admin enables Service Desk on the instance. A repository admin enables a desk on a repository, picks agent teams, edits the auto-reply, toggles the web form and image downloading. Support staff in a team with only the Service Desk permission can work the desk without any code access.

**Why this priority**: Required to ship, but each setting is simple.

**Independent Test**: Enable at instance and repository level, grant a team only the Service Desk permission, and confirm members can use the Desk tab but cannot read code, pull requests or other repositories.

**Acceptance Scenarios**:

1. **Given** Service Desk is disabled on the instance, **When** any user or visitor looks for it, **Then** no desk UI, address handling, portal, form or API is available.
2. **Given** a team granted only the Service Desk permission on a repository, **When** a member visits that repository, **Then** they can use the Desk but not browse code, pull requests, or any other repository.
3. **Given** a non-admin agent, **When** they try to change desk settings, **Then** it is refused.
4. **Given** a desk is enabled, disabled, its agent teams change or its web form is toggled, **When** it happens, **Then** an audit event is recorded.
5. **Given** the first desk for an owner is enabled, **When** it completes, **Then** a non-interactive service identity for that owner exists that can author requests from unregistered senders and escalated issues, and cannot sign in.

---

### User Story 9 - Requests stay private and consistent with Gitea (Priority: P2)

Requests are issues, so labels, milestones, projects, assignees, references, search, API and webhooks work on them. But customer details and internal notes must stay with the people allowed to see them, in every place issues surface.

**Why this priority**: Goals G2–G4; a leak here is a trust failure, so it must be verified across all surfaces.

**Independent Test**: In a public repository with a desk, as a non-agent, look for a request and an internal note in every listed surface and confirm none is exposed.

**Acceptance Scenarios**:

1. **Given** a request in a public repository, **When** a non-agent views the Issues list, search, dashboard issue lists, activity feeds, direct issue URL, API issue endpoints, and cross-repository references, **Then** the request and its comments are not exposed.
2. **Given** an internal note, **When** notifications, emails, webhook payloads for generic issue events, RSS/feeds and the portal are produced, **Then** the note appears only to agents.
3. **Given** a non-agent watcher of the desk repository, **When** a request or reply is created, **Then** that watcher receives no notification containing request content or customer contact details.
4. **Given** an agent-visible request, **When** an engineer opens an escalated issue, **Then** the escalated issue contains only the agent's summary, request title, labels and a link back, not the customer's name, address or message text.

---

### Edge Cases

- A message arrives with no subject, an extremely long subject, or an empty body: a request is still created with a placeholder or truncated title.
- The same message is delivered twice (mail server retry): only one request or comment results.
- An email arrives for a desk that is disabled or does not exist: the message is rejected or dropped without creating anything and without sending a reply to the sender.
- The auto-reply is sent to addresses an attacker put on `Cc`: the number of CC participants per request is capped and auto-replies are rate limited per sender and per desk so the desk cannot be used to flood third parties or be flooded itself.
- A sender with the same address in different letter case is the same participant.
- Remote image download fails, times out, points to an internal/private network address, or returns something that is not an image: the image is not stored, no content from the response is kept beyond the URL and status, and agents see a placeholder explaining what did not come through.
- A message has more images than the limit or an image over the size limit: extras are not downloaded and a placeholder is shown.
- Attachments exceed existing upload limits: the message still creates a request, with a note listing what was rejected.
- The owner's service identity name is already taken by another account: enabling the desk fails with a clear message rather than reusing the other account.
- The escalation target is deleted, archived, or has issues disabled: escalation is refused with a clear message; if the escalated issue is deleted later, the request shows it as unavailable.
- An engineer's comment on an escalated issue is itself a mirrored note: it is never mirrored back, avoiding loops.
- An agent loses agent status mid-conversation: they immediately lose access to the Desk, internal notes and requests.
- The desk is disabled while requests exist: intake and the form stop; existing requests stay visible to agents and in the portal.
- A user changes or removes the email address that linked requests to their account: previously linked requests keep their association.
- A request is created from an address that is a registered account but the sender cannot be verified (see Assumptions): no account privileges are granted.

## Requirements *(mandatory)*

### Functional Requirements

**Intake**

- **FR-001**: Each desk MUST have its own incoming address derived from the instance's incoming-mail address pattern and the repository identity. Existing personal reply and unsubscribe addresses MUST keep working unchanged.
- **FR-002**: Each message received at a desk address MUST create a request: an issue in the desk repository titled with the subject and with the message text as body, marked as a desk request. Attachments MUST be stored within the instance's existing attachment rules and limits.
- **FR-003**: The request's reporter MUST be the address in the message's `From` header (web form: the email field). If that address is the primary or an activated secondary email of a Gitea account, the request MUST be created as that account and appear in its My requests; otherwise it MUST be created by the owner's service identity with the sender recorded as reporter.
- **FR-004**: HTML-only messages MUST be converted to readable formatted text. Images referenced by the message (embedded parts and remote links) MUST be stored with the request and the body MUST reference the stored copies, so agents' browsers never load third-party content. This download MUST be switchable per desk (default on).
- **FR-005**: Addresses in `To` and `Cc` other than the desk address MUST become CC participants, up to a per-request cap.
- **FR-006**: Automatic replies, bounces and messages sent by the desk itself MUST be dropped. The system MUST rate limit request creation and auto-replies per sender and per desk.
- **FR-007**: Redelivery of the same message MUST NOT create duplicates.
- **FR-008**: Each request body MUST begin with a short header block showing sender name and address, Cc addresses and channel (email or web).
- **FR-009**: The auto-reply MUST state the request number, invite replies to the same email, and link to the portal; its text MUST be configurable per desk.

**Threading**

- **FR-010**: Every email sent to reporters and CC participants about a request MUST set a request-specific reply address. This address MUST NOT be derivable from public information (repository name and request number); it MUST contain a per-request secret component. *(Decision: refines the PRD's `desk-<owner>-<repo>-<index>` example; see Assumptions.)*
- **FR-011**: A message received at a request's reply address MUST be appended to that request as a public comment.
- **FR-012**: A message received at the plain desk address whose reply headers reference an email the system sent for a request MUST be appended to that request only if the sender is already a participant; otherwise it MUST open a new request flagged for agents as a possible reply to the referenced one.
- **FR-013**: When a message arrives at a request's reply address from an address that is not yet a participant, that address MUST be added as a CC participant. Agents MUST be able to see how and when each participant was added and to remove participants; adding a participant MUST be visible on the request.
- **FR-014**: A message from an address belonging to a Gitea account MUST be attributed to that account only when the sender is verified (see Assumptions). Unverified messages MUST be attributed to the address as a participant and MUST NOT be able to post internal notes or run quick actions.

**Agent workspace**

- **FR-015**: The Desk tab MUST list open requests with reporter, last activity, assignee and labels, with filters for unassigned, mine, waiting on customer, and escalated. A request is "waiting on customer" when the last public message is from an agent.
- **FR-016**: Agents MUST be able to post a public reply (emailed to reporter and CC participants) or an internal note (visible only to agents, in the web UI and API).
- **FR-017**: Quick actions `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>` on their own line in an agent's comment, whether entered in the web UI or sent by email, MUST be applied after the comment is saved, with the author's permissions. The command lines MUST be removed from what customers see or receive. Quick actions from email MUST be honored only for verified senders.
- **FR-018**: Customers' messages, through any channel, MUST NEVER execute quick actions or create internal notes.
- **FR-019**: Agents MUST be able to add and remove participants and see the full public history of a registered reporter in one place.

**Escalation**

- **FR-020**: Escalation MUST open an issue in a chosen repository of the desk repository's owner with the request title, the agent's summary, the request's labels (created in the target if missing) and a link back to the request. The agent MUST NOT need access to the target, and the target need not be known in advance (agents can pick from the owner's repositories).
- **FR-021**: Escalated issues MUST NOT include the customer's name, address or message content unless the agent put them in the summary.
- **FR-022**: The request MUST show the escalated issue's reference, title and state. New comments on the escalated issue MUST be copied to the request as internal notes naming the commenter; closing and reopening the escalated issue MUST be recorded as internal notes. The agent's access to the escalated issue's content is limited to these mirrored notes and state.
- **FR-023**: Escalation MUST be refused for targets outside the owner's repositories, for repositories that cannot accept issues, and for non-agents. Escalation MUST NOT grant agents any additional rights in the target repository.

**Portal**

- **FR-024**: The portal MUST accept an email address and send a sign-in link (default validity 7 days, configurable by the instance admin) if the address is known; the response MUST NOT reveal whether the address is known. Requests for links MUST be rate limited per address and per client.
- **FR-025**: A sign-in link MUST be single-use; expired or used links MUST be refused. A portal session MUST show every request on which the address is reporter or CC participant across all desks of the instance, with public replies and attachments only, and allow replying and uploading attachments.
- **FR-026**: Registered reporters MUST also see their requests on their dashboard under My requests.

**Web form**

- **FR-027**: When enabled by the desk admin, a public form MUST accept name, email, subject, description and attachments, apply the instance's captcha setting, and create the request exactly as an email from that address would (FR-002 to FR-009).

**Notifications**

- **FR-028**: Reporters and CC participants MUST be emailed on public replies and on close/reopen. Each public-reply email MUST quote the previous *public* message below the new reply; internal notes MUST NEVER be quoted.
- **FR-029**: Agents MUST be notified through the normal notification system. Watchers who are not agents MUST NOT receive request content, customer contact details or internal notes.

**Visibility**

- **FR-030**: Desk requests MUST behave as ordinary issues for labels, milestones, projects, assignees, references, search and API for agents. Non-agents MUST NOT see desk requests, their comments or the reporter's details in any surface (lists, search, direct URL, API, references, activity feeds, dashboards, notifications), even in public repositories. Internal notes MUST be visible only to agents in every surface.
- **FR-031**: Webhooks for the generic issue and issue-comment events MUST fire for desk requests but MUST NOT carry internal notes. A dedicated desk event MUST be available for created, replied and escalated.

**Permissions and configuration**

- **FR-032**: A new repository permission, Service Desk, MUST exist. A team with write on it is an agent team for that desk; granting only it MUST give no access to code, pull requests or other repositories. Agents are also anyone with write access to issues in the desk repository.
- **FR-033**: Repository admins MUST be able to enable/disable the desk, choose agent teams, edit the auto-reply, toggle the web form and the image download setting. Instance admins MUST be able to turn the feature on (default off) and set portal link validity, maximum images per message (default 20) and maximum image size (default 5 MiB).
- **FR-034**: The system MUST provide an owner-level non-interactive service identity, created when the first desk for that owner is enabled, that authors requests from unregistered senders and escalated issues. It MUST NOT be able to sign in, and its permissions MUST be limited to what intake and escalation require.
- **FR-035**: The REST API MUST allow agents to list requests, list and add participants, escalate a request, and desk admins to read and change desk configuration, in addition to existing issue endpoints.

**Remote images**

- **FR-036**: Remote images MUST be fetched in the background so intake stays fast, honoring instance proxy settings, with a 10-second timeout, the configured maximum count and size per message, and without reaching internal or private network destinations.
- **FR-037**: When an image cannot be stored (failure, timeout, limit, not an image, blocked destination), a placeholder attachment MUST record the URL and failure reason only. Content of non-image responses MUST NOT be stored or shown.
- **FR-038**: Stored images MUST be served in a way that cannot execute active content in agents' or customers' browsers.

**Observability**

- **FR-039**: Per desk, the system MUST count requests created (by channel), median first-response time, requests escalated and requests reopened by customers, visible to desk admins and agents.
- **FR-040**: Desk enabled/disabled, agent teams changed and web form toggled MUST be recorded as audit events. Each processed incoming message MUST be logged at debug level with desk, request number, sender address, attachment count and image count.

### Key Entities

- **Desk configuration**: Per-repository settings: enabled, agent teams, auto-reply text, web form switch, image download switch.
- **Request**: An issue flagged as desk request, with reporter name, address, optional linked account, channel, and the identifier of its first message.
- **Participant**: Address attached to a request with role (reporter/CC), how and when added, optional linked account. Unique per request, case-insensitive.
- **Internal note**: A comment on a request visible only to agents.
- **Portal sign-in link**: Single-use, expiring credential sent to an address.
- **Escalation**: Link between a request and the issue created from it in an engineering repository.
- **Service identity**: Owner-level non-interactive account that authors unregistered senders' requests and escalated issues.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer email becomes a visible request with an acknowledgment sent within 2 minutes of arriving at the mail server in at least 95% of cases under normal operation.
- **SC-002**: An agent with no access to the engineering repository escalates a request in no more than 3 interactions (open request, pick target, confirm) and the escalated issue exists immediately.
- **SC-003**: In a verification run of every listed surface (see Story 9) with a non-agent, 0 requests, customer details or internal notes are exposed.
- **SC-004**: 100% of internal notes are absent from every email, portal page and generic webhook payload sent or shown to customers or non-agents.
- **SC-005**: In a test set of replies, forwards and added-colleague scenarios, at least 95% land on the correct request and 0% create a duplicate request when sent to the request's reply address.
- **SC-006**: A registered reporter finds a request they sent in their account within one minute of it being created, for both primary and activated secondary addresses.
- **SC-007**: A customer can open the portal, sign in and reply to a request within 3 minutes of requesting the link.
- **SC-008**: Setting up a desk (enable, choose agent team, test message) takes an administrator under 15 minutes following the setup guide.
- **SC-009**: 25% of surveyed administrators who run a helpdesk alongside Gitea pilot Service Desk within two releases; the two named design partners complete migration off their current helpdesk by June 2027.
- **SC-010**: Flooding a desk with 500 messages from one sender in 10 minutes creates a bounded number of requests and auto-replies without degrading intake for other senders.

## Assumptions

- **Scope**: Delivered for release 1.27; SLA timers, chat/phone/social channels, surveys and dashboards, per-desk mail domains and automated triage are out of scope.
- **Open question decisions** (made without stakeholder input, revisit if needed): (1) the request title can be edited by agents only; (2) the sender display name is the desk (repository) name with no override; (3) no automatic closing of requests waiting on customer; (4) the tab is named "Desk".
- **Sender verification**: Email headers can be forged and the shared desk/request addresses are not bound to a person. For a sender that matches a Gitea account, account attribution and email-borne quick actions require verification: the message must arrive through a reply address issued to that specific account (as for existing reply-by-email) or carry a positive authentication result from the receiving mail server. Unverified messages are attributed to the address as a participant and never gain privileges. Web-form submissions from a registered address are created as a participant of that address without account privileges. The web form's email field is unverified; the auto-reply goes to that address.
- **Request reply address**: To prevent anyone who can guess "repository + number" from subscribing to a customer's thread, the request address includes a per-request secret; the PRD's example format is a floor, not a contract. Existing already-sent addresses keep working.
- **Header threading**: Message-ID values are guessable, so header-only threading never adds new participants (FR-012).
- **Privacy vs. mirroring**: Mirroring engineers' comments into internal notes deliberately exposes those comments to desk agents without code access. Engineering teams are expected to know their comments on escalated issues are visible to agents. Escalation target listing shows all repository names of the owner to agents.
- **Service identity**: Named after the owner with a `-desk` suffix; for organizations it must be able to create issues and labels in all of the organization's repositories, including later-created ones, but it is not a human account and cannot sign in. The least-privilege mechanism is a planning decision.
- **Agents' scope**: Agent status is evaluated live from team membership and repository access; agent teams are ordinary organization teams.
- **Portal sessions**: A portal session lasts 24 hours after sign-in; the link is single-use. Portal access is unaffected by whether the visitor has a Gitea account.
- **Disabled desk**: Existing requests remain readable and the portal keeps working for them; new intake stops.
- **Participant cap**: The CC cap defaults to 20 addresses per request and rate limits default to conservative values; these are tunable by the instance admin.
- **Counters**: Counters are shown to desk admins and agents in the Desk area of the repository.
- **Documentation**: An administrator guide, "Setting up Service Desk", covers mail-server forwarding for support addresses.
- **Dependencies**: Email intake requires the instance's incoming-mail feature to be enabled; the web form and portal work without it. Outbound mail requires the existing mailer.
