# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD, approved for Gitea 1.27). Any repository can accept requests from people without a Gitea account by email or web form. Support staff answer them in Gitea, customers get answers by email and follow them in a lightweight portal, and support can escalate a request to the engineering repository that owns the code without copying text between tools.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer emails support and gets an acknowledgement (Priority: P1)

A customer without a Gitea account writes to their vendor's support address, which forwards to the desk's address. A request is created in the desk repository and the customer and anyone they put on Cc get an acknowledgement with the request number, a way to reply, and a link to the portal.

**Why this priority**: Email intake is the core of the feature (G1). Without it nothing else has a request to work on.

**Independent Test**: Enable a desk on a repository, deliver an email to its desk address, and check that a request appears with the right title, body, attachments and participants, and that the acknowledgement reaches the sender and Cc addresses.

**Acceptance Scenarios**:

1. **Given** a desk is enabled on `halvard/support`, **When** a customer emails the desk address with subject "OTA update fails" and two attachments, **Then** a request is created in `halvard/support` with that subject as title, the message text as body and both attachments. The customer is its reporter.
2. **Given** the email had two colleagues on Cc, **When** the request is created, **Then** both colleagues are CC participants, and the reporter and both colleagues get the acknowledgement: "We've received your request #N. Reply to this email to add information", with a portal link.
3. **Given** an HTML-only email with an inline image and a remote image, **When** the request is created, **Then** the body reads as formatted text. Both images are stored with the request and shown from Gitea, so viewing the request loads no third-party content.
4. **Given** an automatic reply (out-of-office, bounce), **When** it arrives at the desk address, **Then** no request is created and no acknowledgement is sent.

---

### User Story 2 - An agent works the request and the customer receives public replies only (Priority: P1)

A support agent opens the desk queue, takes a request, writes internal notes for colleagues and public replies for the customer. Only public replies reach the reporter and CC participants.

**Why this priority**: Answering requests is the other half of the minimum viable desk. Keeping internal notes internal (G4) is a trust requirement for every design partner.

**Independent Test**: As an agent, open the queue, assign a request, post one internal note and one public reply. Check that only the public reply is emailed to participants and that every non-agent channel leaves out the internal note.

**Acceptance Scenarios**:

1. **Given** open requests in the desk, **When** an agent opens the Service Desk tab, **Then** the queue lists open requests with reporter, last activity, assignee and labels. It can be filtered to unassigned, assigned to me, waiting on customer, and escalated.
2. **Given** an agent writes an internal note, **When** it is saved, **Then** agents see it, marked as internal. The reporter, CC participants, portal visitors, non-agent users, notification emails, and API responses to non-agents never contain it.
3. **Given** an agent posts a public reply, **When** it is saved, **Then** the reporter and every CC participant get it by email. The email quotes the previous public message of the thread below the reply.
4. **Given** an agent writes `/assign @mei` and `/label hardware` on their own lines in a comment in the web UI, **When** the comment is saved, **Then** the request is assigned and labelled. The actions run with the agent's own permissions.
5. **Given** an agent closes or reopens a request, **When** the state changes, **Then** the reporter and CC participants are emailed about it.

---

### User Story 3 - The customer and forwarded colleagues reply by email (Priority: P1)

The customer replies from their mail client and the reply lands on the same request. A colleague who was forwarded the thread replies too, joins the request, and gets later replies.

**Why this priority**: Threads that survive forwarding and added colleagues are Nordpeak's main ask. Without threading, every reply would open a new request.

**Independent Test**: Reply to a desk email from the reporter's address, then from a new address that received a forwarded copy. Check that both are appended to the original request and that the new address becomes a CC participant.

**Acceptance Scenarios**:

1. **Given** a customer got a desk email about request #412, **When** they reply to it, **Then** the reply is added to #412 as a public comment and no new request is created.
2. **Given** a reply to the plain desk address whose threading headers reference an email Gitea sent for #412, **When** it arrives, **Then** it is added to #412.
3. **Given** a colleague who got the thread forwarded replies from an address that is not yet a participant, **When** the reply is added, **Then** the colleague becomes a CC participant and gets later public replies.
4. **Given** a sender knows only the desk address and a request number, **When** they write to an address built by guessing, **Then** the message is not added to that request. It is handled as a new request instead.

---

### User Story 4 - An agent escalates a request to engineering (Priority: P2)

An agent decides a request is a bug and escalates it to an engineering repository they cannot access. An issue is opened there, and the request shows the escalated issue's reference, title and state. Engineering's comments come back to the request as internal notes.

**Why this priority**: Escalation without code access is Halvard's main ask (G5). It builds on the P1 stories.

**Independent Test**: With an agent who has only the Service Desk unit, escalate a request to an allowed private repository. Check the created issue, the status shown on the request, the mirrored comments and the close notification.

**Acceptance Scenarios**:

1. **Given** `halvard/firmware-ota` is an allowed escalation target of the desk, **When** an agent without access to it escalates #412 with a summary, **Then** an issue is opened there with the request title, the summary, the request's labels (created in the target if missing) and a link back to the request. #412 shows "Escalated to halvard/firmware-ota#88 — open".
2. **Given** an escalated request, **When** engineers comment on #88 or close it, **Then** each comment and the closing appear on #412 as internal notes attributed to the engineer by name, and #412 shows the new state.
3. **Given** a repository that is not an allowed escalation target, **When** an agent tries to escalate to it, **Then** the escalation is refused and no issue is created.
4. **Given** an agent uses the existing reply-by-email feature to reply to a request notification and writes `/escalate halvard/firmware-ota` on its own line, **When** the reply arrives, **Then** the escalation is performed exactly as from the web UI.
5. **Given** an engineer opens #88 and follows the back-link, **When** they are not an agent, **Then** they cannot see the request or the customer's contact details. The escalated issue contains only what the agent wrote.

---

### User Story 5 - A customer follows their requests in the portal (Priority: P2)

A customer enters their email address in the portal, receives a sign-in link, and sees all requests on which they are reporter or CC participant, across all desks of the instance. They can reply and upload files.

**Why this priority**: Customers can already follow requests by email after P1. The portal adds convenience and access to history (G1).

**Independent Test**: Request a sign-in link for an address that participates in two requests on two desks, open the link, and check both requests are listed with public replies and attachments only. Reply with an attachment.

**Acceptance Scenarios**:

1. **Given** an address that participates in requests, **When** a visitor asks for a sign-in link, **Then** a link is emailed that is valid for 7 days. The page response is the same whether or not the address has requests.
2. **Given** a valid sign-in link, **When** the visitor opens it, **Then** they see every request where that address is reporter or CC participant, with public messages and attachments and no internal notes.
3. **Given** a portal session, **When** the visitor replies with an attachment, **Then** it is added to the request as a public comment from that address and the other participants are emailed.
4. **Given** an expired or already-used sign-in link, **When** it is opened, **Then** access is refused and the visitor can request a new link.

---

### User Story 6 - Registered customers see requests in their account (Priority: P2)

A customer whose verified email address belongs to a Gitea account sees their requests under **My requests** on their dashboard. Agents see one history for that person.

**Why this priority**: Quayside's main ask (G6). It needs intake (P1) first.

**Independent Test**: Send a request from an activated email address of an existing account. Check it appears under that account's My requests and in the agents' view of that person's history.

**Acceptance Scenarios**:

1. **Given** a sender address that is an activated email address of an account, **When** a request is created from it by email, web form or portal, **Then** the request is linked to that account and appears under its My requests.
2. **Given** the same person sends requests from that address over time, **When** an agent views the reporter, **Then** the agent sees all of that person's requests on the desk.
3. **Given** an email whose From header claims a registered user's address, **When** it arrives, **Then** it is not treated as authenticated: it does not act with that user's permissions and cannot run quick actions.

---

### User Story 7 - Visitors submit requests through a web form (Priority: P3)

A project links the desk's web form from its website. Visitors enter name, email, subject, description and attachments, and the request is created as if they had emailed it.

**Why this priority**: An alternative intake channel for projects that don't want to set up mail forwarding (OpenCairn). Email intake covers the core need.

**Independent Test**: Enable the web form on a desk, submit it as an anonymous visitor, and check that the request is created like an emailed one and that captcha and rate limits apply.

**Acceptance Scenarios**:

1. **Given** the desk admin enabled the web form, **When** a visitor submits it with valid input and a solved captcha (when captcha is configured), **Then** a request is created with the submitted details, with the same title, body, attachments and reporter as an email from that address.
2. **Given** the web form is disabled, **When** someone opens its URL, **Then** it is not available.
3. **Given** a visitor enters someone else's email address, **When** the request is created, **Then** the acknowledgement sent to that address contains no visitor-written text, so the form cannot be used to send arbitrary content to third parties.

---

### User Story 8 - A desk admin sets up the desk (Priority: P1)

A repository admin enables the desk, chooses agent teams, edits the acknowledgement text, toggles the web form and remote image download, and chooses which repositories requests can be escalated to.

**Why this priority**: Every other story depends on an enabled, configured desk.

**Independent Test**: As repository admin, enable the desk and configure each setting. Check that the desk address appears, agent teams gain the Desk tab, and the changes are recorded in the audit log.

**Acceptance Scenarios**:

1. **Given** Service Desk is enabled for the instance, **When** a repository admin enables the desk, **Then** the settings show the desk address and the Service Desk tab appears for agents.
2. **Given** a team that has only the Service Desk unit on the desk repository, **When** a member signs in, **Then** they can work the desk but cannot see code, pull requests, or other repositories through that grant.
3. **Given** the admin enables/disables the desk, changes agent teams or allowed escalation targets, or toggles the web form, **When** the change is saved, **Then** an audit event is recorded.
4. **Given** Service Desk is disabled for the instance, **When** any user opens repository settings, **Then** no Service Desk settings, tab, form or portal is available.

---

### Edge Cases

- **Guessable reply addresses**: request reply addresses and the identifiers Gitea uses in threading headers must not be derivable from owner, repository and request number. Otherwise anyone could join a request as a CC participant and read it in the portal.
- **Spoofed sender**: the From header is not authenticated. A spoofed address can create requests or post comments as an unauthenticated contact. It can never act as a Gitea account or run quick actions.
- **Desk address ambiguity and renames**: owner and repository names can contain hyphens, so `desk-<owner>-<repo>` can be ambiguous. Each desk address must identify exactly one desk and keep working after the repository is renamed or transferred within the same owner.
- **Desk addresses in To/Cc**: the instance's own desk and reply addresses are never added as CC participants, so a message cannot create mail loops between desks.
- **Mail loops**: all outgoing desk mail is marked as automatically generated. Incoming automatic replies are dropped.
- **Remote images pointing at internal hosts**: image URLs that resolve to loopback, private, link-local or other non-public addresses, or to hosts not allowed by the instance's outbound-host settings, are never fetched. This also applies when a proxy is configured. Failure placeholders never include response bodies from the fetched URL.
- **Remote image limits**: more than 20 images or images over 5 MB are not downloaded. Downloads time out after 10 seconds. Each skipped or failed image is replaced by a short visible note stating the URL and the reason.
- **Remote image download disabled**: remote images are not loaded when the requests are viewed. The body shows them as plain links.
- **Requests on public repositories**: on a public repository (OpenCairn), desk requests and their content remain visible only to agents and the request's participants. This holds for the issue page, issue lists, search, API, feeds, dashboards, cross-reference previews and notifications.
- **Watchers who are not agents**: watchers of a desk repository who are not agents get no notifications about desk requests.
- **Quoted previous message**: the quoted message in a public-reply email is the previous public message, never an internal note.
- **Request deleted or desk disabled**: replies to a disabled desk or a deleted request do not create requests. The sender gets no reply, to avoid backscatter. Existing requests remain as issues visible to agents.
- **Escalated issue moved or deleted**: when the target issue is deleted or transferred, the request shows the escalation as no longer available and mirroring stops.
- **Bot account name taken**: if the desk bot's preferred account name is already in use, a different unique bot name is chosen. An existing account is never reused or given bot privileges.
- **Portal sign-in abuse**: sign-in link requests are rate-limited per address and per client. The response never reveals whether an address has requests.
- **Attachments over limits**: attachments exceeding the instance's attachment limits are skipped. The request gets a visible note listing what was not stored.
- **Same address with different capitalization**: email addresses are matched case-insensitively for participants, threading and account linking.

## Requirements *(mandatory)*

### Functional Requirements

**Configuration and access**

- **FR-001**: Instance administrators MUST be able to enable or disable Service Desk instance-wide. It is disabled by default. Email intake additionally requires incoming email to be enabled. The web form and portal work without it.
- **FR-002**: Repository admins MUST be able to enable or disable a desk on their repository. They can choose agent teams from the repository owner's teams, edit the acknowledgement text, toggle the web form, toggle "Download images referenced in emails" (default on), and choose allowed escalation target repositories.
- **FR-003**: The system MUST provide a "Service Desk" repository permission unit. Team members with write on this unit are desk agents, as are users with write access to issues in the desk repository. Granting only this unit MUST NOT give access to code, pull requests, other units, or other repositories.
- **FR-004**: The system MUST record audit events when a desk is enabled or disabled, agent teams change, allowed escalation targets change, and the web form is toggled.

**Intake**

- **FR-005**: Each desk MUST have a desk address, shown in its settings. The address identifies exactly one desk, stays valid across repository renames and transfers within the same owner, and can be regenerated by the desk admin. It follows the readable `desk-<owner>-<repo>` form where that is unambiguous. Existing per-user reply and unsubscribe addresses MUST keep working unchanged.
- **FR-006**: Each message received at a desk address that does not thread into an existing request (FR-012) MUST create a request. The request is an issue in the desk repository marked as a desk request, with the subject as title, the message text as body, and attachments stored under the instance's existing attachment limits.
- **FR-007**: The reporter of a request MUST be the address in the message's From header, or the email field for the web form. A reporter display name MUST be recorded when available.
- **FR-008**: If the reporter address is an activated email address of a Gitea account, the system MUST link the request to that account so it appears under the account's My requests. The request MUST NOT be authored with that account's identity or permissions unless the sender authenticated as that account (signed in to the web form, or used their personal reply address). Otherwise the request is authored by the desk's bot account and shows the reporter as an email contact.
- **FR-009**: HTML-only messages MUST be converted to readable formatted text. Images referenced by the message (inline parts and, when enabled, remote images) MUST be stored with the request, and the body MUST reference the stored copies. No third-party content is loaded when the request is viewed.
- **FR-010**: Remote image downloads MUST happen after the request is created, without delaying intake. They MUST be limited to 20 images per message, 5 MB per image and 10 seconds per download. They MUST honor the instance's proxy settings. They MUST NOT reach loopback, private, link-local or otherwise non-public addresses, or hosts the instance's outbound-host settings disallow, whether or not a proxy is used. Only responses that are images MUST be stored. Each failure MUST be replaced by a short note with the URL and the reason (such as HTTP status, timeout, too large, not an image, or blocked host), never response content.
- **FR-011**: Addresses in To and Cc other than the desk's own address and any address of this instance MUST become CC participants. Automatic replies MUST be dropped without creating requests or sending mail.

**Threading**

- **FR-012**: Every email sent to reporters and CC participants about a request MUST use that request's reply address as Reply-To. The reply address MUST contain an unguessable per-request secret and be stable for the life of the request, so customers can save, forward and reuse it. A message received at a request's reply address MUST be added to that request as a public comment. A message sent to the plain desk address whose threading headers reference a message Gitea sent for a request MUST also be added to that request, but only when the referenced identifier contains that request's unguessable secret.
- **FR-013**: When a threaded message comes from an address that is not yet a participant, that address MUST be added as a CC participant.
- **FR-014**: Threaded messages MUST follow the same identity rule as FR-007/FR-008. A message from a registered user's address is linked to that user but authored as that user only when the user authenticated.

**Agent workspace**

- **FR-015**: Desk repositories MUST show a "Service Desk" tab to agents only. It lists open requests with reporter, last activity, assignee and labels, with filters for unassigned, assigned to me, waiting on customer (the last public message is from an agent) and escalated.
- **FR-016**: Agents MUST be able to post either a public reply or an internal note. Internal notes MUST be visible only to agents, on every surface: web UI, API, notifications, emails, search, feeds, the portal, and quoted text in emails.
- **FR-017**: Quick actions written on their own line in an agent's comment (`/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`) MUST be applied after the comment is saved, with the agent's permissions. They are accepted only from the web UI, the API, and authenticated reply-by-email (the agent's personal reply address). Lines in mail identified only by the From header MUST be treated as plain text.
- **FR-018**: Only agents MUST be able to edit a request's title. Reporters cannot edit it from the portal.

**Escalation**

- **FR-019**: Agents MUST be able to escalate a request to one of the desk's allowed escalation targets. Only a user who can create issues in a repository MUST be able to add it as an allowed target. Escalation MUST create an issue in the target with the request title, the agent's summary, the request's labels (created in the target if missing) and a link back to the request, and MUST NOT include customer contact details unless the agent writes them in the summary.
- **FR-020**: Escalation MUST be performed by the desk bot. The bot MUST have only the access needed to create issues and labels in allowed escalation targets and to post on desk requests, never organization-owner or admin rights. The bot MUST NOT be able to sign in.
- **FR-021**: The request MUST show the escalated issue's reference, title and current state. Comments on the escalated issue and its closing and reopening MUST appear on the request as internal notes attributed by the engineer's display name.

**Visibility of customer data**

- **FR-022**: Desk requests, including their title, body, comments, attachments and participants, MUST be visible only to desk agents and the request's own participants on every surface: issue page, issue lists, search, API, RSS and activity feeds, dashboards, cross-reference previews, and notifications. This MUST hold on public repositories too.
- **FR-023**: The reporter's and CC participants' names and email addresses MUST be shown to agents on the request. Agents MUST be able to add or remove CC participants.

**Portal**

- **FR-024**: The portal MUST accept an email address and email a single-use sign-in link valid for 7 days (configurable instance-wide). It MUST give the same response whether or not the address has requests, and MUST rate-limit link requests.
- **FR-025**: A portal session MUST show every request across the instance's desks on which the signed-in address is reporter or CC participant, with public messages and attachments. Visitors MUST be able to reply and upload attachments within the instance's attachment limits.
- **FR-026**: Registered reporters MUST see their linked requests on their dashboard under My requests, with the same public-only view.

**Web form**

- **FR-027**: When enabled by the desk admin, a web form MUST accept name, email, subject, description and attachments, use the instance's captcha settings, apply rate limits, and create the request through the same intake rules as email (FR-006 to FR-011).

**Notifications**

- **FR-028**: Every new request MUST send the reporter and CC participants an acknowledgement with the request number, the reply address and the portal link. It MUST NOT include text written by the sender.
- **FR-029**: Reporters and CC participants MUST be emailed on public replies and on close and reopen. Public-reply emails MUST quote the previous public message in the thread.
- **FR-030**: Outgoing desk mail MUST be sent from the instance's sender address with the desk name as display name. It MUST be marked as automatically generated.
- **FR-031**: Agents who watch the desk repository MUST be notified of new requests and replies through Gitea's normal notifications. Users who are not agents MUST NOT be notified about desk requests.

**Integrations**

- **FR-032**: The API MUST let agents list requests, list and add participants, escalate, and read desk settings. It MUST let desk admins change desk settings. Requests and comments MUST also be available through existing issue API operations, with FR-016 and FR-022 enforced.
- **FR-033**: Webhooks MUST provide a desk request event (created, replied, escalated). Existing issue and comment events MUST fire for desk requests, and their payloads MUST mark desk requests and internal notes.
- **FR-034**: The system MUST count per desk: requests created by source, median first-response time, requests escalated, and requests reopened by customers. It MUST log each intake message at debug level with desk, request number, sender, and the number of attachments and images.

### Key Entities

- **Desk**: The desk settings of a repository: enabled, agent teams, acknowledgement text, web form toggle, remote image toggle, allowed escalation targets, and desk address.
- **Desk request**: An issue marked as a desk request, with reporter address and name, linked account if any, source (email, web, portal), unguessable reply secret, and the identifier of the first message.
- **Participant**: An email address on a request, with role (reporter or CC), how it was added (intake, thread, agent), and linked account if any. Unique per request and address, compared case-insensitively.
- **Portal sign-in link**: A single-use, expiring credential for one email address.
- **Escalation**: A link between a desk request and the issue created in an engineering repository, with who escalated and when.
- **Internal note**: A comment on a desk request visible only to agents.
- **Desk bot**: A per-owner non-login account that authors requests from unauthenticated senders, escalated issues, and mirrored notes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer without an account can open a request by email and receive the acknowledgement within 2 minutes of the instance's next mail poll.
- **SC-002**: 100% of replies to desk emails, including forwarded and added-colleague replies, land on the original request in staging tests with Outlook, Gmail and Thunderbird.
- **SC-003**: In access tests, zero internal notes and zero customer contact details are visible to reporters, CC participants, portal visitors, non-agent users or anonymous visitors on any surface, including public repositories.
- **SC-004**: An agent with only the Service Desk unit can escalate a request in at most 3 clicks, and the request shows the escalated issue's state change within 1 minute.
- **SC-005**: In security tests, zero messages are appended to a request using a guessed reply address or threading header. Zero spoofed-From messages act as a Gitea account or run quick actions. Zero remote image fetches reach non-public addresses.
- **SC-006**: Halvard and Nordpeak complete the staging beta (2027-02-22) and handle their daily support volume in Service Desk without a second helpdesk tool.
- **SC-007**: 25% of surveyed helpdesk-plus-Gitea administrators pilot Service Desk within two releases.

## Assumptions

- **Open question 1 (title editing)**: only agents can edit request titles. Reporters cannot edit them from the portal, so a title can't change under an agent while they are working on it.
- **Open question 2 (From display name)**: 1.27 uses the desk name. No per-desk override.
- **Open question 3 (auto-close)**: requests waiting on the customer are not closed automatically in 1.27. This belongs with the SLA work, which is a non-goal.
- **Open question 4 (tab name)**: the tab is named "Service Desk", matching the permission unit and settings page. Design's preference test may rename it before freeze without spec changes.
- **Request reply addresses use an unguessable secret instead of the PRD's `desk-<owner>-<repo>-<index>` form**: a guessable address combined with FR-8 (unknown repliers become CC participants) and the portal would let anyone read any request. Prior art agrees: GitLab Service Desk reply addresses carry a random per-issue key.
- **The From header does not authenticate an account (deviation from PRD FR-3/FR-9)**: From is trivially spoofed, and the existing reply-by-email feature authenticates with a signed per-user address for this reason. Requests from a registered user's address are linked to the account (My requests, one history, which keeps G6) but authored by the desk bot. Authorship as the account comes only from authenticated channels. Quick actions over email therefore need the agent's personal reply address (Flow D step 4).
- **Escalation targets are an explicit allow-list (deviation from PRD FR-13 and §7.3)**: the PRD has the bot join the organization's Owners team and allows escalation into any repository. That would let any agent, including one with only the Service Desk unit, create issues and labels in every repository and receive mirrored comments from private repositories through a full-owner account. Instead, someone with issue-create rights on a target repository opts it in once per desk, and the bot gets only the access it needs there. Halvard's flow is preserved: agents still escalate into repositories they cannot read.
- **Desk requests are hidden on every surface from non-agents (deviation from PRD §7.5)**: hiding them only from the Issues list would leave customer names, addresses and content readable through direct links, the API, search and feeds, especially on public repositories like OpenCairn's. That contradicts G3. Contact details are shown to agents beside the request and are not written into the issue body.
- **Remote image downloads block non-public addresses even through a proxy, and failure notes contain no response bodies (deviation from PRD §7.2)**: otherwise anyone emailing a desk could make the server fetch internal URLs and receive the results as attachments. The instance currently skips its outbound-host allow-list for proxied requests, so the desk must enforce this itself.
- **Watcher notifications are limited to agents (refines PRD FR-19)**: on public repositories, non-agent watchers would otherwise receive customer content by email.
- **Acknowledgements contain no sender-written text**: auto-replies go to unverified addresses, so echoing content would let the desk relay spam.
- **Desk address**: the readable `desk-<owner>-<repo>` form is kept where it identifies one desk unambiguously. The address must also survive renames, because operators configure it once in their mail server.
- The desk bot is created per owner when the owner's first desk is enabled. Escalated issues and mirrored notes are attributed to it, with the acting agent or engineer named in the content.
- "Waiting on customer" means the most recent public message on an open request is from an agent.
- Existing systems are reused: incoming mail polling, attachments and their limits, captcha settings, issue labels, assignees, projects, milestones, the issue indexer, notifications, webhooks and audit logging.
- Out of scope for 1.27, per the PRD: SLA timers, business hours, time-based escalation, chat/phone/social channels, satisfaction surveys, dashboards beyond the listed counters, per-desk custom email domains, and automatic triage.
