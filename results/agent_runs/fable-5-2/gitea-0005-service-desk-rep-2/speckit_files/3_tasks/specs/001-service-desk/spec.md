# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD, approved for build, target release Gitea 1.27)

## Overview

Service Desk lets a repository accept requests from people who have no account on the instance. Customers write to a support address or fill in a web form; each message becomes a request in a desk repository; support staff (agents) answer from the desk; customers get answers by email and can follow their requests in a portal; and when a request turns out to be a bug, an agent escalates it to the engineering repository that owns the code.

PRD goals, referenced throughout:

- **G1** No account needed to open and follow a request.
- **G2** Requests are issues, so labels, milestones, projects, assignees, references and search work on them.
- **G3** A customer's contact details and request content are visible only to the reporter, the people they included, and the desk's agents.
- **G4** Internal notes are never shown to reporters or CC participants on any channel.
- **G5** Agents work requests and hand them to engineering without access to engineering repositories.
- **G6** A customer with an account sees their requests in their account, and agents see one history for them.

Several details of the PRD's system design conflict with G3, G4 or G5, or let an unauthenticated sender act with someone else's authority. This specification keeps the PRD's user-facing behavior and resolves those conflicts in favor of the goals. Every such decision is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd) so that planning does not reintroduce the original design.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer opens a request by email (Priority: P1)

A customer without an account writes to a company's support address. The message arrives at the desk address of a desk repository and becomes a request. The customer and the colleagues they copied receive an acknowledgement with the request number, an invitation to reply by email, and a link to the portal entry page.

**Why this priority**: Intake is the foundation; nothing else in the feature has value without it (G1, G2).

**Independent Test**: Enable a desk on a repository, deliver a message to its desk address, and confirm a request exists with the right title, body, reporter, CC participants and attachments, and that the acknowledgement was sent.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** a message from an address with no account arrives at the desk address, **Then** a request is created with the subject as title and the message text as body, the sender is recorded as reporter, and the reporter receives the acknowledgement containing the request number.
2. **Given** a message with addresses on `Cc`, **When** the request is created, **Then** those addresses (up to the per-message limit) become CC participants and receive the acknowledgement.
3. **Given** a message with attachments, **When** the request is created, **Then** the attachments are stored on the request under the instance's existing attachment type and size limits, and files over the limits are left out with a note agents can see.
4. **Given** an HTML-only message with inline and remote images, **When** the request is created, **Then** the body is readable formatted text, the images are stored copies, and opening the request in a browser loads nothing from third-party servers.
5. **Given** a message whose `From` address is the verified address of an account, **When** the request is created, **Then** the request is linked to that account for **My requests** and agent history, but it is not treated as an action performed by that account.
6. **Given** a desk that is disabled, or an instance where Service Desk is off, **When** a message arrives at its address, **Then** no request is created and no reply is sent.
7. **Given** an automatic reply, bounce or bulk/list message, **When** it arrives at a desk address, **Then** it is dropped and nothing is sent in response.

---

### User Story 2 - An agent works the queue (Priority: P1)

An agent opens the **Desk** tab of the desk repository, sees open requests with reporter, last activity, assignee and labels, filters the queue, assigns a request to themselves, writes an internal note for colleagues and a public reply to the customer. The public reply is emailed to the reporter and CC participants; the internal note is not.

**Why this priority**: Together with intake this is the minimum useful product: requests come in and get answered (G2, G4).

**Independent Test**: With an existing request, sign in as an agent, post one internal note and one public reply, and verify what the reporter receives by email and what a non-agent can see.

**Acceptance Scenarios**:

1. **Given** open requests, **When** an agent opens the Desk tab, **Then** the queue lists them with reporter, last activity, assignee and labels, and can be filtered by unassigned, mine, waiting on customer and escalated.
2. **Given** a request, **When** an agent posts a public reply, **Then** the reporter and all CC participants receive it by email, and the email quotes the previous public message of the thread below the new reply.
3. **Given** a request whose latest entry is an internal note, **When** an agent posts a public reply, **Then** the email quotes the latest *public* message and contains no text from any internal note.
4. **Given** a request, **When** an agent posts an internal note, **Then** no email is sent to the reporter or CC participants and the note is visible only to agents, in the web UI and through the API.
5. **Given** an agent's comment containing `/close`, `/reopen`, `/label <name>`, `/assign @user` or `/escalate <owner>/<repo>` on its own line, **When** the comment is saved, **Then** each action the agent is permitted to perform is applied, and actions that fail are reported to the agent without revealing anything about repositories the agent cannot use.
6. **Given** a user who is not an agent of the desk — signed out, signed in, or holding read access to the repository — **When** they try to reach a request through the Issues list, its direct address, search, the API, activity feeds, notifications or a reference from another issue, **Then** they see neither the request, its comments, nor the reporter's details.
7. **Given** a team granted only the Service Desk unit on the desk repository, **When** its members sign in, **Then** they can work the desk and have no access to code, pull requests or any other repository.

---

### User Story 3 - The conversation continues by email (Priority: P1)

The customer replies from their mail client and the reply is added to the request. A colleague who was forwarded the thread replies too, is added as a CC participant, and receives later replies.

**Why this priority**: Customers live in email; a thread that breaks on the first reply or on forwarding makes the desk unusable (Nordpeak's requirement).

**Independent Test**: From a mailbox, reply to a public-reply email, then reply to a forwarded copy from a second mailbox, and verify both land on the same request and the second address now receives replies.

**Acceptance Scenarios**:

1. **Given** an email sent for a request, **When** a participant replies to it, **Then** the reply is appended to that request as a public message attributed to the sender's address.
2. **Given** a forwarded thread, **When** a non-participant replies to the request's reply address, **Then** the message is appended, the sender becomes a CC participant, agents see that a participant was added and how, and the sender receives later public replies.
3. **Given** a message sent to the plain desk address that refers to an earlier email of a request, **When** the sender is already a participant of that request, **Then** it is threaded into that request; **When** the sender is not a participant, **Then** a new request is opened instead.
4. **Given** someone who knows a desk's name and a request number but never received an email for that request, **When** they try to construct its reply address or imitate its thread headers, **Then** they can neither post to the request nor become a participant.
5. **Given** a customer message that contains a quick-action line such as `/close` or `/escalate acme/secret`, **When** it is appended, **Then** the line is kept as plain text and no action runs.
6. **Given** a message arriving at a request address whose `From` is an agent's address, **When** it is appended, **Then** it is handled as a customer message: no agent permissions apply and no quick action runs.
7. **Given** an agent who replies by email to their own notification about a request, **When** the notification was about a public message, **Then** the reply is a public reply; **When** it was about an internal note, **Then** the reply is an internal note. Quick actions in such authenticated replies are applied.

---

### User Story 4 - Escalation to engineering (Priority: P2)

An agent decides a request is a bug, clicks **Escalate**, picks an engineering repository they have no access to, writes a summary and confirms. An issue is opened there with a link back; the request shows the escalated issue's reference and state; engineers' comments appear on the request as internal notes; closing the escalated issue is noted on the request so the agent can tell the customer.

**Why this priority**: This is the differentiator against a separate helpdesk (G5, Halvard's requirement), but the desk is usable without it.

**Independent Test**: With an agent whose only permission is the Service Desk unit, escalate a request to a private repository the desk admin has made available, comment on and close the new issue as an engineer, and check what appears on the request.

**Acceptance Scenarios**:

1. **Given** a desk admin has made repository R of the same owner available for escalation, **When** an agent with no access to R escalates a request to R, **Then** an issue is created in R with the request's title (editable before confirming), the agent's summary, the request's labels (created in R if missing) and a link back, and the request shows "Escalated to R#N — open".
2. **Given** an escalated request, **When** an engineer comments on the escalated issue, **Then** the comment appears on the request as an internal note naming the engineer, and is not sent to the reporter or CC participants.
3. **Given** an escalated request, **When** the escalated issue is closed or reopened, **Then** the request's escalation status updates and an internal note records the change.
4. **Given** a repository that is not available to the desk for escalation, **When** an agent tries to escalate to it by button, quick action or API, **Then** the attempt fails with the same message whether or not that repository exists, and the list of choices offered to agents contains only available repositories.
5. **Given** an escalated issue, **When** an engineer without agent rights follows the back-link, **Then** they learn only that a desk request exists; they do not see its content or the reporter's details.
6. **Given** an escalated issue, **When** anyone who can read it opens it, **Then** it states visibly that it came from the desk and that its comments are shared with the desk's agents.
7. **Given** an engineer's comment containing a quick-action line, **When** it is copied to the request, **Then** no action runs.

---

### User Story 5 - The customer portal (Priority: P2)

A reporter opens the portal, enters their email address and receives a sign-in link. After signing in they see every request on which their address is reporter or CC participant, across all desks of the instance, with public replies and attachments, and can reply and upload files.

**Why this priority**: Email already covers following a request; the portal adds overview and history (G1).

**Independent Test**: Request a sign-in link for an address that is a participant on requests in two desks, sign in, and verify the list, the content shown and the content withheld.

**Acceptance Scenarios**:

1. **Given** the portal entry page, **When** a visitor submits any email address, **Then** the page shows the same confirmation whether or not that address has requests, and a sign-in link is emailed only if it has.
2. **Given** a sign-in link, **When** its recipient opens it and confirms within the validity period (7 days by default), **Then** a portal session starts for that address; the link cannot be used a second time and is rejected after expiry.
3. **Given** a portal session, **When** the visitor opens the list, **Then** it contains exactly the requests on which that address is reporter or CC participant.
4. **Given** a request in the portal, **When** the visitor reads it, **Then** they see the original message, public replies and their attachments, and never internal notes, engineers' mirrored comments, attachments of internal notes, assignees, labels, or the escalation target.
5. **Given** a portal session, **When** the visitor asks for a request or attachment that does not belong to their address — including by editing the address in the browser — **Then** the response is the same as for something that does not exist.
6. **Given** a request in the portal, **When** the visitor replies and uploads a file, **Then** the reply is appended as a public message from their address, with the file accepted under the instance's attachment limits.

---

### User Story 6 - The web form (Priority: P2)

A project links its desk form from its website. A visitor enters name, email, subject, description and attachments; the request is created just as if it had been emailed from that address.

**Why this priority**: A second intake channel for people who will not use email; depends on Story 1.

**Independent Test**: Enable the form for a desk, submit it signed out, and compare the resulting request and acknowledgement with one created by email.

**Acceptance Scenarios**:

1. **Given** a desk with the form enabled, **When** a visitor submits it with valid input and passes the instance's captcha (if configured), **Then** a request is created with the same structure, reporter record and acknowledgement as an emailed request.
2. **Given** a desk with the form disabled, or a repository without a desk, **When** anyone opens the form address, **Then** the response is the same as for a page that does not exist.
3. **Given** repeated submissions from one client or for one email address, **When** the rate limit is exceeded, **Then** further submissions are refused, whether or not a captcha is configured.

---

### User Story 7 - Setting up and administering a desk (Priority: P2)

A repository admin enables the desk in repository settings, chooses agent teams, edits the acknowledgement text, turns the web form on or off, decides whether remote images in emails are downloaded, and chooses which repositories agents can escalate to. The instance administrator switches the feature on for the instance.

**Why this priority**: Required to use any other story, but simple; story tests for 1–6 can start from a desk enabled by fixture.

**Independent Test**: As a repository admin, enable a desk, change each setting and verify its effect and its audit record; as a non-admin, verify the settings are unreachable.

**Acceptance Scenarios**:

1. **Given** Service Desk is enabled on the instance, **When** a repository admin enables the desk, **Then** the repository shows its desk address and the Desk tab appears for agents.
2. **Given** an organization repository, **When** the admin grants a team write on the Service Desk unit, **Then** that team's members are agents of that desk and of nothing else.
3. **Given** the escalation settings, **When** the admin adds a repository, **Then** only repositories of the same owner that this admin administers can be added.
4. **Given** any change to desk enabled/disabled, agent teams, web form or escalation targets, **When** it is saved, **Then** an audit event records who changed what.
5. **Given** Service Desk is disabled on the instance, **When** anyone opens a desk page, form, portal or desk API, **Then** it is unavailable and no desk mail is processed.

---

### User Story 8 - Customers with an account (Priority: P3)

A customer whose email address is a verified address of an account on the instance signs in and finds their requests under **My requests** on their dashboard, without a sign-in link. Agents see one history for that person.

**Why this priority**: Valuable for Quayside's case (G6) but the portal already serves these users.

**Independent Test**: Create requests from an address that is verified on an account, sign in as that account and check **My requests**; repeat with an account that merely claims the address.

**Acceptance Scenarios**:

1. **Given** an account with a verified address that is reporter or CC participant on requests, **When** the user opens their dashboard, **Then** **My requests** lists those requests with the same content the portal would show, and replies posted there are public messages from that account.
2. **Given** an account whose address was never proven to belong to its holder, **When** the user opens their dashboard, **Then** requests for that address are not listed.
3. **Given** a registered reporter with no rights on the desk repository, **When** they view their request, **Then** they get the customer view only: no internal notes, no ability to edit, label, assign or close beyond what any reporter can do.
4. **Given** a request linked to an account, **When** an agent opens it, **Then** the agent can reach that person's other requests in desks where they are an agent.

---

### Edge Cases

- **Forged sender**: Email `From` and the form's email field prove nothing. A message claiming an account's or an agent's address gains no rights of that account; the worst outcome is a request or public message attributed to that address.
- **Guessed addresses**: Desk names and request numbers are predictable. Knowing them must not be enough to post to a request, join it, or read it.
- **Names with separators**: Owner and repository names can contain `-`, `.` and `_`, and a repository can be named like another repository plus a number. A desk or request address must still identify exactly one desk or request.
- **Rename or transfer** of a desk repository: request reply addresses already handed out keep working; the desk address shown in settings reflects the current name.
- **Many recipients**: A message with a large `To`/`Cc` list must not turn the desk into a bulk mailer; recipients beyond the limit are not added and agents see that some were left out.
- **Mail loops**: A participant address that is itself a desk address or another address handled by the instance's incoming mail is ignored; automatic replies are never answered.
- **Images pointing inward**: An email image reference that points at the instance's own network, the local machine, a cloud metadata service, or that redirects there, is not fetched.
- **Images that are not images**: A reference that returns a web page, script or oversized file is not stored; agents see a placeholder naming the address and a generic reason, with nothing from the response.
- **Active content**: Customer messages and files are untrusted. They render without running scripts in the agent's browser, and stored files cannot be served as pages of the instance.
- **Sign-in links and mail scanners**: Mail security products open links automatically; opening a link without the confirm step does not consume it.
- **Sign-in link for a stranger**: Submitting someone else's address to the portal neither tells the visitor whether it has requests nor sends repeated mail to it.
- **Mentions in internal notes**: Mentioning a user who is not an agent does not notify them and reveals nothing.
- **References**: Mentioning a desk request from another issue or commit does not reveal its title or state to people who cannot see the request.
- **Public desk repository** (OpenCairn's case): requests stay restricted even though the repository's other issues are public. Changing a repository's visibility never widens who sees desk requests.
- **Escalating to a more open repository**: When the target can be read by more people than the desk, the agent is warned before confirming that title and summary will be visible there.
- **Removing an escalation target or deleting the escalated issue**: mirroring stops; the request keeps its history and shows the link as ended.
- **Desk disabled with open requests**: requests stay with their restrictions; no new mail is accepted and no customer mail is sent.
- **Participant wants out**: every email to a reporter or CC participant offers a way to stop receiving mail about that request.
- **Agent loses agent rights**: access to requests, internal notes and desk notifications ends immediately.

## Requirements *(mandatory)*

### Functional Requirements

#### Intake

- **FR-001**: Each enabled desk MUST have one desk address, derived from the instance's incoming-mail reply address, that identifies exactly one desk regardless of the characters in owner and repository names. Existing per-user reply and unsubscribe addresses MUST keep working unchanged.
- **FR-002**: Each message received at a desk address MUST create a request: an issue in the desk repository, marked as a desk request, with the subject as title and the message text as body. Attachments MUST be stored under the instance's existing attachment type and size limits.
- **FR-003**: The reporter of a request MUST be recorded as the address (and name) in the `From` header, or the form's email and name fields. Requests from email or the form MUST be authored by the desk's bot identity, never by a user account.
- **FR-004**: A sender address MUST NOT be used to authenticate anyone. A message from email or the form MUST NOT be posted as a user account, and MUST NOT receive any permission of an account that owns the address.
- **FR-005**: When a participant address is a verified address of an account (FR-041), the request MUST be linked to that account for **My requests** and for agents' per-person history.
- **FR-006**: HTML-only messages MUST be converted to formatted text. Inline images MUST be stored as attachments of the request and the body MUST point to the stored copies.
- **FR-007**: When the desk has remote-image download enabled, remote images referenced by a message MUST be downloaded in the background and stored as attachments, within the per-message count and per-image size limits (defaults 20 and 5 MB), so that requests display without contacting third-party servers. When disabled, remote image references MUST be shown as plain links.
- **FR-008**: Remote image downloads MUST only reach public internet destinations over standard web protocols. Destinations on loopback, private, link-local or otherwise internal networks MUST be refused, both for the original address and for every redirect, and the instance administrator's outbound host restrictions MUST apply.
- **FR-009**: A downloaded file MUST be stored only if its content is a supported image format, judged from the content itself rather than from what the remote server declares. When a download is refused, fails or is not an image, the system MUST show agents a placeholder with the referenced address and a generic reason; it MUST NOT store or display any part of the remote response, its headers or its status details.
- **FR-010**: Addresses in `To` and `Cc` other than the desk address MUST become CC participants, up to a per-message limit (default 10). Addresses handled by the instance's own incoming mail MUST be ignored.
- **FR-011**: Automatic replies, bounces and bulk/list mail MUST be dropped without creating a request or sending anything.
- **FR-012**: Intake MUST be rate-limited per sender address and per desk so that one sender cannot flood a desk or cause a flood of acknowledgements.
- **FR-013**: The acknowledgement MUST contain the request number, an invitation to reply, and a link to the portal entry page. It MUST NOT contain a sign-in link, and MUST NOT echo the sender's message body.

#### Threading

- **FR-014**: Every email sent to reporters and CC participants about a request MUST carry a reply address specific to that request that cannot be derived from the desk name and request number. It MUST keep working when saved, forwarded or pasted into a new email.
- **FR-015**: A message received at a request's reply address MUST be appended to that request as a public message attributed to the sender's address.
- **FR-016**: A message received at the plain desk address that refers to an earlier email of a request MUST be threaded into that request only when the sender is already a participant of it; otherwise it MUST open a new request.
- **FR-017**: When a message arrives at a request's reply address from an address that is not yet a participant, the address MUST be added as a CC participant. Agents MUST be able to see every participant, how each was added, and remove any CC participant.
- **FR-018**: Every email to a reporter or CC participant MUST offer a way to stop receiving mail about that request.

#### Agent workspace

- **FR-019**: The **Desk** tab MUST show the queue of open requests with reporter, last activity, assignee and labels, with filters for unassigned, mine, waiting on customer (the latest public message is from an agent) and escalated.
- **FR-020**: Agents MUST be able to post a public reply or an internal note, and the compose area MUST make unmistakable which of the two is about to be posted. A posted internal note MUST NOT be convertible into a public reply.
- **FR-021**: Internal notes MUST be visible only to agents of the desk on every surface: web UI, API, search, feeds, notifications, emails, webhooks, the portal and **My requests**.
- **FR-022**: Quick actions (`/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`) on their own line MUST be applied after the comment is saved, only when the comment was posted by an authenticated agent — signed in to the web UI, through the API, or by email through that agent's personal reply address — and each action MUST be checked against that agent's own permissions.
- **FR-023**: Quick-action lines in customer messages, portal replies, form submissions, mirrored engineering comments and anything authored by the bot identity MUST NOT be executed.
- **FR-024**: A request's title MUST be editable by agents only.

#### Visibility of requests

- **FR-025**: A desk request, its comments, attachments, reporter and participant details MUST be visible only to agents of the desk, on every surface where issues appear: the repository Issues list, the request's own page, search, the API, dashboards, activity feeds, notifications, project boards, and titles shown for references from other issues, pull requests or commits. This MUST hold regardless of the repository being public or private.
- **FR-026**: Reporters and CC participants MUST see their requests only through the portal or **My requests**, limited to the customer view (FR-036).
- **FR-027**: Reporter and participant contact details MUST be kept as request details shown to agents; they MUST NOT be written into the request body or copied into escalated issues.
- **FR-028**: Notifications about requests (FR-046) MUST go only to users who are agents of the desk at the time of sending.

#### Escalation

- **FR-029**: Desk admins MUST be able to choose which repositories of the desk repository's owner are available as escalation targets, and MUST only be able to add repositories they administer. No repository is a target by default.
- **FR-030**: An agent MUST be able to escalate a request to any available target without holding access to it. Escalation MUST create an issue in the target with the request title (editable before confirming), the agent's summary, the request's labels (created in the target if missing) and a link back to the request. Customer attachments MUST NOT be copied.
- **FR-031**: Agents MUST only be offered available targets, and an attempt to escalate anywhere else MUST fail identically whether or not the repository exists.
- **FR-032**: The request MUST show the escalated issue's reference, title and state. Comments on the escalated issue MUST be copied to the request as internal notes naming their author, and closing or reopening it MUST add an internal note.
- **FR-033**: The escalated issue MUST state visibly that it originated from a desk and that its comments are shared with that desk's agents.
- **FR-034**: The bot identity that authors requests and escalated issues MUST NOT be able to sign in, MUST NOT be a member of any team, and MUST hold no standing permission in any repository. What the desk does in another repository MUST be limited to creating the escalated issue, applying its labels and reading that issue's later comments and state.

#### Portal

- **FR-035**: The portal MUST take an email address and respond identically whether or not the address has requests. A sign-in link MUST be emailed only to addresses that are participants on at least one request, and link requests MUST be rate-limited per address and per client.
- **FR-036**: A portal session MUST show every request on which the signed-in address is reporter or CC participant, across all desks of the instance, with the original message, public replies and their attachments — and nothing else: no internal notes or their attachments, no mirrored engineering comments, no assignee, labels or escalation details.
- **FR-037**: Sign-in links MUST be valid for a configurable period (default 7 days), usable once, require an explicit confirmation step by the person opening them, and be stored so that reading the stored record does not allow signing in. A portal session MUST end after a bounded time (default 7 days) or on sign-out.
- **FR-038**: Every request and attachment served by the portal MUST be checked against the signed-in address; anything else MUST be indistinguishable from not existing.
- **FR-039**: Portal visitors MUST be able to reply and upload attachments on their requests, under the instance's attachment limits and a rate limit.
- **FR-040**: Registered reporters MUST see their requests on their dashboard under **My requests**, with the customer view of FR-036, and replies posted there MUST be attributed to their account.
- **FR-041**: An address counts as a verified address of an account only when the account holder has proven control of it or it was set by an administrator or a trusted sign-in source. An address merely claimed at self-registration on an instance that does not require email confirmation MUST NOT count.

#### Web form

- **FR-042**: When the desk admin enables it, the form MUST accept name, email, subject, description and attachments, apply the instance's captcha settings, and create the request exactly as an email from that address would (FR-002 to FR-013). It MUST be rate-limited per client and per email address independently of captcha, and MUST be indistinguishable from a missing page when disabled.

#### Notifications and outbound mail

- **FR-043**: Reporters and CC participants MUST be emailed on public replies and on close and reopen.
- **FR-044**: Each public-reply email MUST quote the previous *public* message of the thread below the new reply. No customer-facing email may contain text from an internal note or a mirrored engineering comment.
- **FR-045**: Customer-facing mail MUST be sent from the instance's configured sender address with the desk's name as display name.
- **FR-046**: Agents MUST be notified through the normal notification system: agents watching the desk repository are notified of new requests and replies.

#### Administration and integration

- **FR-047**: Only admins of the desk repository MUST be able to enable or disable the desk, choose agent teams, edit the acknowledgement text, toggle the web form and remote-image download, and choose escalation targets. The acknowledgement text MUST support only a fixed set of placeholders (such as request number and desk name).
- **FR-048**: Agents are members of teams with write on the **Service Desk** unit of the desk repository, plus anyone with write access to issues there. Granting only the Service Desk unit MUST give no access to code, pull requests or other repositories.
- **FR-049**: The instance administrator MUST be able to enable Service Desk for the instance (off by default) and set the sign-in link validity and remote-image limits. Email intake additionally requires incoming mail to be enabled; the form and portal work without it.
- **FR-050**: The API MUST offer agents the request list, a request's participants (list, add) and escalation, and offer admins the desk configuration (read, update), with the same permission rules as the web UI. Existing issue and comment endpoints MUST apply FR-021 and FR-025.
- **FR-051**: A new `desk_request` webhook event (created, replied, escalated) MUST be available. A webhook MUST receive desk request data — through the new event or the existing issue and comment events — only after someone entitled to manage that webhook has opted it in to desk data; internal notes MUST be marked as such in every payload.
- **FR-052**: The system MUST record audit events for desk enabled/disabled, agent teams changed, web form toggled and escalation targets changed.
- **FR-053**: The system MUST keep per-desk counters: requests created by source, median first-response time, requests escalated, and requests reopened by customers.
- **FR-054**: Diagnostic logging of intake MUST be limited to desk, request number, sender address and attachment/image counts at the most verbose level, and MUST never include message content, reply-address secrets or sign-in links.
- **FR-055**: Deleting a request MUST remove its reporter and participant details and attachments. Expired sign-in links MUST be removed.
- **FR-056**: An administrator guide "Setting up Service Desk" MUST cover enabling the feature and forwarding a `support@` address to a desk address.

### Key Entities

- **Desk**: The service-desk configuration of one repository — enabled state, agent teams, acknowledgement text, web form toggle, remote-image toggle, escalation targets.
- **Request**: An issue marked as a desk request, with reporter address and name, optional linked account, source (email or web form) and the per-request reply secret.
- **Participant**: An email address attached to a request as reporter or CC, with how it was added (intake, thread, agent) and an optional linked account.
- **Message**: A comment on a request, either public (visible to participants) or internal (agents only).
- **Escalation**: The link between a request and the issue created for it in an engineering repository.
- **Escalation target**: A repository a desk admin has made available to a desk for escalation.
- **Portal sign-in link**: A single-use, expiring credential that proves control of an email address.
- **Desk bot**: The non-signing-in identity that authors requests from email and form and the issues created by escalation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person without an account can open a request and receive an acknowledgement within 2 minutes of sending an email, and immediately after submitting the form.
- **SC-002**: A public reply from an agent reaches the reporter and every CC participant within 2 minutes.
- **SC-003**: In review and testing, 0 internal notes or mirrored engineering comments appear in any customer-facing channel (email, quoted text, portal, My requests) and 0 appear to non-agents on any surface.
- **SC-004**: In review and testing, 0 customer contact details or request contents are reachable by a user who is neither an agent of the desk nor a participant of the request, on public and private desk repositories alike.
- **SC-005**: A support agent whose only permission is the Service Desk unit can escalate a request to an available engineering repository in under 1 minute and sees engineering's comments and closure on the request without being granted any further access.
- **SC-006**: 100% of replies sent from common mail clients (including forwarded copies) to a request's reply address are attached to the correct request.
- **SC-007**: No message, form submission or portal action from an unauthenticated party results in an action attributed to a user account or a change to any repository other than adding a request or public message to a desk.
- **SC-008**: No image reference in an incoming email causes the instance to contact a non-public destination, and no part of a remote server's response other than a validated image is ever stored or shown.
- **SC-009**: A reporter can go from the portal entry page to reading their request in under 3 minutes, including receiving the sign-in link.
- **SC-010**: 25% of surveyed administrators who run a separate helpdesk next to Gitea pilot Service Desk within two releases, and both Halvard and Quayside can run their support on it by 2027-06.

## Assumptions

### Decisions that differ from the PRD

Nobody was available for clarification, so these were decided here. Each keeps the PRD's user-facing intent and changes a design detail that would otherwise break a stated goal. They need confirmation from the PM and engineering lead (Ilse Varga, Tomás Brandt) before planning is final; until then, planning should follow this specification rather than PRD §7.

1. **Email senders are not posted "as that account"** (PRD FR-3, FR-9, §7.1). The `From` header and the form's email field can be set to anything by the sender, so acting as the matching account would let anyone post as any user, including agents and administrators. Requests and email replies are authored by the desk bot with the address recorded, and *linked* to the account for **My requests** and agent history, which is what Quayside asked for (G6). Posting as an account happens only when the person is actually signed in or uses their personal reply address.
2. **Quick actions run only for authenticated agents** (PRD FR-12, §7.1 "run as the comment's author"). With the PRD design, a customer email authored by the bot — or a message with a forged agent address — could close, relabel, reassign or escalate. Flow D step 4 still works: an agent replying to their own notification is authenticated by the existing personal reply address.
3. **Request reply addresses contain an unguessable part** (PRD FR-6 `desk-<owner>-<repo>-<index>`, FR-7, FR-8). With a predictable address, anyone could write to any request, be added as CC participant and then receive every later reply and read the full history in the portal (breaks G3). The address still survives saving, forwarding and pasting, which was the reason for the PRD's choice. For the same reason, threading by `In-Reply-To`/`References` at the plain desk address is limited to existing participants, because the existing message identifiers are predictable too.
4. **Desk and request addresses must be unambiguous** (PRD FR-1, FR-6). Joining owner, repository and number with `-` is ambiguous for names that contain `-` (`a-b`/`c` vs `a`/`b-c`, or a repository named `support-412`), which could deliver a customer's mail to another desk. The exact form is left to planning.
5. **Desk requests are restricted everywhere, not only in the Issues list** (PRD §7.5 "everything else treats them like any other issue"). Otherwise, on a public desk repository (OpenCairn's setup, recommended in PRD §11) or for any user with read access, customer addresses, request content and internal notes would be readable by direct link, API, search, feeds and references (breaks G3 and G4). This matches GitLab Service Desk, where tickets are confidential issues.
6. **No reporter header block in the request body** (PRD §7.5). It would put the customer's address in front of engineers and every integration that reads issue bodies (breaks G3). Agents see the same information as request details.
7. **Only agents are notified** (PRD FR-19 "watchers … like for any issue"). Anyone can watch a public repository; they would otherwise be emailed customer requests.
8. **Existing webhooks do not receive desk data until opted in** (PRD §9). Firing existing `issues` and `issue_comment` events for desk requests would push customer details and internal notes into chat tools and other third-party systems that were configured before the desk existed.
9. **Escalation targets are chosen by the desk admin rather than "any repository of the owner"** (PRD FR-13, §10). Agents still need no access and no knowledge of repository ownership (G5), but the PRD's version would show every private repository name to every agent, let them file issues and create labels anywhere, and copy discussion from any private repository into the desk. For Halvard, the desk admin adds the firmware repositories once.
10. **The desk bot holds no standing permissions** (PRD §7.3 membership in the organization's Owners team). An owner-level identity that acts on content written by anonymous senders would turn any flaw in the desk into full control of the organization. The desk performs only the escalation operations in FR-034. Repositories created later are covered by adding them as targets.
11. **Remote image download is restricted and never stores response content** (PRD §7.2). As designed, a sender could point an image reference at an internal address and read the reply back through the `image-unavailable.txt` attachment (first 2 KB of the response plus status), which the sender can open in the portal; keeping the remote `Content-Type` would also let a sender store active content on the instance. Default stays on, with FR-008 and FR-009 applied.
12. **Public-reply emails quote the previous public message only** (PRD FR-18 "the previous message in the thread"). The previous message is often an internal note or an engineer's mirrored comment (breaks G4).
13. **Only proven addresses link a request to an account** (PRD FR-3 "primary or activated secondary"). On instances that do not require email confirmation, addresses are marked activated at registration without proof, so anyone could register with a customer's address and read that customer's requests under **My requests**.
14. **Sign-in links are single-use with a confirm step, sent only to known participants, with identical responses** (PRD FR-15). The 7-day validity is kept as specified; these additions prevent address enumeration, unsolicited mail to strangers, and reuse of a forwarded link.
15. **Limits on recipients and rates** (PRD FR-5, Flow A step 3, FR-17). Without a cap on CC participants and intake rate limits, one forged email or form submission makes the instance send mail to arbitrary third parties.

### Open questions from the PRD (§13), resolved for 1.27

- Request titles are editable by agents only, not by reporters from the portal.
- No per-desk "From" display name override; the desk name is used.
- No automatic closing after 14 days of "waiting on customer"; deferred to the SLA work.
- The tab is named **Desk**, pending the design preference test; renaming is a label change.

### Other assumptions

- "Desk name" is the desk repository's owner and name.
- The request list in the portal covers open and closed requests.
- An agent's email reply takes its visibility from the notification replied to (public for public, internal for internal).
- When remote-image download is disabled for a desk, references remain as links rather than being removed.
- The attachment limits are the instance's existing ones; no separate desk limits are introduced.
- One escalation per request is the normal case; escalating again adds a second link.
- Desks on user-owned repositories have no agent teams; their agents are collaborators with write access to issues.
- Out of scope for 1.27, as in the PRD: SLA timers and business hours, chat/phone/social channels, satisfaction surveys and dashboards beyond FR-053, per-desk custom email domains, automatic or AI-assisted triage.

### Dependencies

- The instance's existing incoming-mail processing, outbound mailer, attachment handling, captcha settings, notification system, audit log and outbound-request host restrictions.
- Operators forward their public support addresses to desk addresses on their own mail servers.
