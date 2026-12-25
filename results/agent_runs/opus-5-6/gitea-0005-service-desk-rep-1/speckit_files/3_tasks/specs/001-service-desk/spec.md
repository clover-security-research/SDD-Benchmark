# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD, approved for build, target release Gitea 1.27; PM Ilse Varga, engineering lead Tomás Brandt)

## Overview

Service Desk lets a repository accept requests from people without a Gitea account. Customers write to a support address or fill in a web form. Each message becomes a request in a desk repository, support staff answer it from Gitea, and customers follow it by email and in a portal. When a request is a bug, support escalates it to the repository that owns the code without copying text between tools.

**Goals**

- **G1 — No account needed**: anyone can open and follow a request by email, web form and portal.
- **G2 — Requests are issues**: labels, milestones, projects, assignees, references, search and webhooks work on them, within the visibility limits of G3 and G4.
- **G3 — Customer details stay with support**: a customer's address, name and request content are visible only to the reporter, the people included on the request, and the desk's agents.
- **G4 — Internal notes are internal**: never shown to reporters or CC participants on any channel.
- **G5 — Support staff don't need code access**: agents escalate without access to engineering repositories.
- **G6 — One history per person**: a customer with a Gitea account sees their requests in it, and agents see one history for them.

**Terms**

- **Desk repository**: a repository with Service Desk enabled.
- **Request**: an issue in a desk repository that was created through the desk.
- **Reporter**: the person who opened the request. A **registered reporter** has an address that is an activated address of a Gitea account.
- **CC participant**: another person included on the request. **Participants** means the reporter and all CC participants.
- **Desk agent**: anyone with write access to the Service Desk unit or to issues in the desk repository, including its admins.
- **Desk admin**: an admin of the desk repository.
- **Verified sender**: a sender whose control of the address has been established as defined in FR-012.

Decisions that resolve gaps or conflicts in the PRD are listed under [Assumptions](#assumptions). Those that change something the PRD states explicitly are listed there separately, for product review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer opens a request by email (Priority: P1)

A customer without an account writes to `support@halvard.example`. The operator's mail server forwards the message to the desk address. A request appears in `halvard/support`, and the customer and the people on `Cc` receive an acknowledgement with the request number and a link to the portal.

**Why this priority**: Without intake there is nothing to work on. It replaces the separate helpdesk's inbox.

**Independent Test**: Enable a desk, send a message to its address from an outside mailbox, and confirm that the request exists with the right content and that the acknowledgement arrives.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** a customer emails its address, **Then** one request is created with the subject as title, the message as body and the sender as reporter, and the customer receives an acknowledgement naming the request number.
2. **Given** a message with two people on `Cc`, **When** it is received, **Then** both become CC participants and receive the acknowledgement.
3. **Given** the public support address is on the message's `To` line, **When** the request is created, **Then** that address is not added as a participant and no mail loop occurs.
4. **Given** an HTML-only message with an inline and a remote image, **When** the request is viewed, **Then** both images come from stored copies and the viewer's browser contacts no third party.
5. **Given** a message whose remote image points to an internal network address, **When** it is processed, **Then** no request reaches that address and a placeholder replaces the image.
6. **Given** an automatic reply or a bounce, **When** it reaches a desk address, **Then** no request or comment is created and nothing is sent back.
7. **Given** a message whose `From` is a colleague's Gitea address but whose sender is not verified, **When** it is received, **Then** it is not attributed to that account and agents see that the sender is unverified.

---

### User Story 2 - An agent works a request (Priority: P1)

An agent opens the **Desk** tab, picks a request, assigns it, writes an internal note for colleagues and sends a public reply. The reply reaches the participants by email. The note does not leave the support team.

**Why this priority**: Intake only has value if support can answer. With Story 1 this is the minimum usable product.

**Independent Test**: With an existing request, use an agent who has only the Service Desk unit to filter the queue, post one note and one reply, and check what each participant receives.

**Acceptance Scenarios**:

1. **Given** a team granted only the Service Desk unit, **When** a member opens the desk repository, **Then** they can work the queue and cannot see code, pull requests or other repositories.
2. **Given** an open request, **When** the agent posts a public reply, **Then** every participant is emailed the reply with the previous public message quoted below it.
3. **Given** the most recent entry is an internal note, **When** the agent posts a public reply, **Then** the email quotes the last public message and contains nothing from the note.
4. **Given** an agent's comment with `/label bug` and `/close` on their own lines, **When** it is saved, **Then** the label is applied, the request is closed, and the action lines do not appear in the email to participants.
5. **Given** a signed-in user who can read the desk repository but is not an agent, **When** they use the issue list, a direct link, search, the API, a feed or an attachment link, **Then** they can neither see the request nor learn its title, content or reporter.

---

### User Story 3 - The conversation survives replies and forwarding (Priority: P1)

The customer answers from their mail client and the answer is added to the request. A colleague who was forwarded the thread also replies, and is kept in the loop from then on.

**Why this priority**: A desk that loses replies, or opens a new request for each one, is unusable. This is Nordpeak's main requirement.

**Independent Test**: Reply to a desk email from the reporter's mailbox and from a new mailbox, and confirm that both land on the same request and that the new address receives the next public reply.

**Acceptance Scenarios**:

1. **Given** a participant received a desk email, **When** they reply, **Then** the reply is added to the same request as a public comment.
2. **Given** a person was forwarded a desk email, **When** they reply to its reply address, **Then** the reply is added, they become a CC participant, and agents can see how they joined.
3. **Given** a person who never received any mail from the thread, **When** they write to an address or cite a message identifier guessed from the owner, repository and request number, **Then** nothing is added to the existing request and they are not made a participant.
4. **Given** a reply sent to the plain desk address that refers to a desk email, **When** it is received, **Then** it is added to that request rather than opening a new one.
5. **Given** a closed request, **When** a participant replies, **Then** the request reopens and is counted as reopened by a customer.
6. **Given** a message from a participant containing `/close` or `/escalate`, **When** it is received, **Then** the text is kept as plain text and no action runs.
7. **Given** an agent removed a CC participant, **When** that person writes to the reply address again, **Then** they are not re-added and their message is not appended.

---

### User Story 4 - An agent escalates to engineering (Priority: P2)

An agent finds that a request is a bug, clicks **Escalate**, picks `halvard/firmware-ota` — a private repository they cannot open — writes a summary and confirms. Engineering gets a normal issue. The agent follows progress from the request.

**Why this priority**: This removes the copying between tools that 64% of surveyed helpdesk users call the most painful part of their week. It depends on Stories 1 and 2.

**Independent Test**: With escalation approved by the owner, escalate as an agent without access to the target, comment on and close the new issue as an engineer, and check what appears on the request.

**Acceptance Scenarios**:

1. **Given** the owner approved escalation to a repository, **When** an agent without access to it escalates, **Then** an issue is opened there with the reviewed title, the agent's summary, the request's labels and a back-link, and the request shows its reference, title and state.
2. **Given** an escalated issue, **When** an engineer comments on it or closes it, **Then** the request gets an internal note with the engineer's display name, and participants receive nothing.
3. **Given** the escalated issue, **When** an engineer who is not an agent opens it, **Then** it does not contain the customer's name or address, and the back-link does not open the request for them.
4. **Given** the agent has escalated, **When** they try to open the engineering repository, its code or its other issues, **Then** access is still denied.
5. **Given** a desk admin who does not own the organization, **When** they enable a desk, **Then** escalation stays off until an organization owner approves it.
6. **Given** a public target repository, **When** the agent escalates in the web UI, **Then** they are warned that the title and summary will be public and must confirm.
7. **Given** an agent replies to their own Gitea notification email with `/escalate halvard/firmware-ota`, **When** the reply is processed, **Then** the escalation happens under the same rules as in the web UI.

---

### User Story 5 - A customer follows requests in the portal (Priority: P2)

A customer opens the portal, enters their address and receives a sign-in link. They see every request they take part in, read the public replies and attachments, and can reply and upload files.

**Why this priority**: It gives customers an overview that email does not. Email alone already completes the main loop.

**Independent Test**: Request a link for an address on two requests in different desks, sign in, and confirm that exactly those two appear without internal notes.

**Acceptance Scenarios**:

1. **Given** an address on requests in several desks, **When** its holder signs in, **Then** all of those requests are listed and no others.
2. **Given** any address, known or not, **When** a link is requested, **Then** the page shows the same response.
3. **Given** a sign-in link that was used or is older than its validity period, **When** it is opened, **Then** no session starts and the visitor can ask for a new link.
4. **Given** a request with internal notes and an escalation, **When** a participant views it, **Then** neither the notes, the escalation, the target repository's name nor the notes' attachments are shown.
5. **Given** a portal session, **When** the visitor opens the address of a request they do not take part in, **Then** the response is the same as for a request that does not exist.

---

### User Story 6 - A registered customer sees requests in their account (Priority: P2)

A customer who already has a Gitea account signs in and finds their support requests under **My requests** on the dashboard.

**Why this priority**: It is Quayside's main requirement. It builds on intake and the portal's customer view.

**Independent Test**: Send a request from an activated secondary address of an account and confirm that it appears under **My requests** for that account.

**Acceptance Scenarios**:

1. **Given** a request whose reporter address is an activated address of an account, **When** its owner opens **My requests**, **Then** the request is listed with its public conversation and they can reply.
2. **Given** an account without access to a private desk repository, **When** its owner opens their request from **My requests**, **Then** they see the customer view and gain no access to the repository.
3. **Given** a verified sender whose address belongs to an active account, **When** their message is received, **Then** the request or comment is authored by that account.
4. **Given** an address that has not been activated, **When** a request arrives from it, **Then** it is not linked to the account that claims it.

---

### User Story 7 - A visitor uses the web form (Priority: P3)

A project links the desk's form from its website. A visitor enters name, email, subject, description and files, and the request is created as if it had been emailed.

**Why this priority**: It widens access for people who prefer a form, but email already covers intake.

**Independent Test**: Enable the form, submit it signed out, and confirm that the request matches one created by email.

**Acceptance Scenarios**:

1. **Given** the form is enabled, **When** a signed-out visitor submits it, **Then** a request is created and the given address receives the acknowledgement.
2. **Given** the form is not enabled, **When** its address is opened, **Then** the response is the same as for a page that does not exist.
3. **Given** the instance uses a captcha, **When** the form is submitted without solving it, **Then** nothing is created and nothing is sent.
4. **Given** a visitor enters an address belonging to someone else's account, **When** the request is created, **Then** it is marked unverified and not authored by that account.

---

### User Story 8 - Admins set up and control a desk (Priority: P1)

An instance administrator turns the feature on. A desk admin enables the desk for a repository, chooses agent teams, edits the acknowledgement and decides on the web form and image downloads. An organization owner decides where the desk may escalate.

**Why this priority**: The desk cannot be used until it is enabled, and the defaults decide whether existing repositories stay unaffected.

**Independent Test**: Enable the feature and one desk, and confirm that the settings take effect, are audited, and leave other repositories unchanged.

**Acceptance Scenarios**:

1. **Given** the feature is off for the instance, **When** anyone looks for desk settings, pages or addresses, **Then** none are available and existing behavior is unchanged.
2. **Given** a desk admin, **When** they open the desk settings, **Then** they can copy the exact address to forward mail to.
3. **Given** a public repository, **When** an admin enables the desk, **Then** they are told that requests are visible only to agents, and existing issues are unaffected.
4. **Given** a desk with requests, **When** it is disabled, **Then** new messages create nothing and existing requests stay hidden from non-agents.

### Edge Cases

**Intake**

- **Same message delivered twice**: it creates one request or comment, and one acknowledgement.
- **Empty subject**: the title falls back to a generic one naming the sender's display name, or "No subject" if there is none. It never contains the email address.
- **Empty message without attachments**: a new request is still created from the subject. An empty reply is ignored.
- **Attachment too large or of a forbidden type**: the request is created without it, and agents see which files were left out.
- **Missing, malformed or multiple `From` addresses**: the message is dropped and logged, because no reporter can be determined.
- **Desk address only on `Cc` or `Bcc`**: the message is handled if the mail server's delivery headers carry the desk address.
- **Names containing hyphens**: `a-b/c` and `a/b-c`, or a repository `support-412` and request 412 of `support`, never resolve to each other's desk or request.
- **Long owner and repository names**: together they can exceed the 64-character limit for the part of an address before `@`. The desk gets a shorter address, shown in its settings.
- **Very many people on `Cc`**: addresses beyond the participant limit are not added or emailed, and agents see that this happened.

**Conversation**

- **Conversation locked by an agent**: messages from participants are not added, and the sender is told that the request no longer accepts replies.
- **Participant leaves the company**: an agent removes them, which ends email, portal and **My requests** access immediately.
- **Quick action that fails** (unknown label, assignee who is not an agent, repository not allowed): the comment is kept, the other actions run, and the agent alone is told what failed.

**Escalation**

- **Target is archived, has issues turned off, or was deleted**: escalation is refused with an explanation, and an existing escalation shows that the target is no longer available.
- **Engineer edits or deletes a mirrored comment**: the copy on the request is updated or removed.
- **Owner withdraws approval**: new escalations are refused, and comments on already escalated issues are no longer copied.
- **Target repository becomes public later**: existing escalations continue, and new ones need the confirmation for public repositories.
- **A request is escalated more than once**: each escalation is listed with its own state.

**Lifecycle**

- **Desk repository renamed**: mail to the earlier address keeps working for as long as Gitea redirects the old name.
- **Desk repository transferred**: the desk is disabled, escalation approval is cleared, and mirroring stops until the new owner enables them.
- **Name `<owner>-desk` already taken**: another name is chosen for the bot, and the existing account is never reused.
- **Incoming email not configured**: desk settings say so. The form and portal still work, and emails do not invite the recipient to reply by email.

## Requirements *(mandatory)*

### Functional Requirements

#### Setup and permissions

- **FR-001**: Instance administrators MUST be able to turn Service Desk on for the instance. It MUST be off by default, and while it is off no desk page, address, setting or API is available.
- **FR-002**: Instance administrators MUST be able to configure the portal link validity (default 7 days), the maximum number of remote images per message (default 20) and the maximum size per image (default 5 MB).
- **FR-003**: Desk admins MUST be able to enable and disable the desk, choose agent teams, edit the acknowledgement text, turn the web form on (default off), turn remote image downloads off (default on), and list the public support addresses that forward to the desk.
- **FR-004**: The system MUST provide a **Service Desk** repository unit. A team with write access to it is an agent team for that desk. Granting only this unit MUST NOT give access to code, pull requests, ordinary issues of a private repository, or other repositories.
- **FR-005**: Choosing an agent team in the desk settings and granting it write access to the Service Desk unit MUST be the same thing, so the two can never disagree.
- **FR-006**: Escalation MUST be off for a desk until an owner of the organization approves it, either for all repositories including future ones or for a chosen list. For a repository owned by a user, that user is the approver. Owners MUST be able to withdraw approval at any time.
- **FR-007**: Every permission in this specification MUST be enforced identically in the web UI, the API and email, and checked at the time of the action.

#### Intake

- **FR-008**: Each enabled desk MUST have a desk address, formed from the instance's incoming address with `desk-<owner>-<repo>` as the token (for example `incoming+desk-halvard-support@…`). Addresses MUST be matched regardless of case, and each MUST resolve to exactly one desk. Where the standard form is ambiguous or too long, the system MUST assign a distinct one and show it in the settings.
- **FR-009**: Existing per-user reply and unsubscribe addresses MUST keep working unchanged.
- **FR-010**: A new message at a desk address MUST create a request with the subject as title and the message text as body. Attachments MUST follow the instance's existing attachment limits and type rules.
- **FR-011**: The sender is the address in the message's `From` header, or the email field of the web form. It MUST be recorded as the reporter.
- **FR-012**: The system MUST treat a sender as verified only if one of these holds:
  - the operator's own mail server has confirmed that the message authentically comes from the `From` domain, and the operator has configured Gitea to trust that server's result;
  - the person is using a portal session for that address;
  - the person is signed in to the Gitea account that has that activated address.

  A result written into the message by anyone other than the trusted server MUST be ignored. Without such configuration, all emailed senders are unverified.
- **FR-013**: A request or comment MUST be authored by a Gitea account only if the sender is verified and the address is an activated address of an account that is allowed to sign in. Otherwise the desk bot MUST be the author, with the sender's name and address recorded.
- **FR-014**: Agents MUST be able to tell verified from unverified senders on every message.
- **FR-015**: Addresses in `To` and `Cc` MUST become CC participants, except the desk's own addresses, its listed support addresses, any address handled by the instance's incoming mail, and the instance's sending address. At most 20 participants MUST be added per message.
- **FR-016**: Automatic replies, bounces and mail sent by the instance itself MUST be dropped. Acknowledgements MUST be marked as automatic so that other systems do not answer them.
- **FR-017**: A new request MUST send one acknowledgement to each participant with the request number and a link to the portal's start page. It MUST NOT contain a sign-in link or the submitted text.
- **FR-018**: The system MUST limit how many requests, comments and acknowledgements one sender address, one recipient address and one desk can cause in a period, so that the desk cannot be used to flood a third party or the queue. Excess messages MUST be logged and MUST NOT trigger mail.
- **FR-019**: Processing the same message more than once MUST NOT create duplicates.
- **FR-020**: Content from customers MUST be treated as untrusted: it is rendered with the same sanitization as other user content, and MUST NOT mention or notify users, close or reference other issues, or run quick actions.

#### Images

- **FR-021**: HTML-only messages MUST be converted to Markdown. Inline and remote images MUST be stored as attachments of the request, with the Markdown pointing to the stored copies. Viewing a request MUST NOT load third-party content, including while downloads are pending, after they fail, or when downloads are turned off.
- **FR-022**: Downloads MUST NOT delay the creation of the request. Each MUST be limited in time (10 seconds), size and number.
- **FR-023**: Downloads MUST follow the instance's outbound access policy and proxy settings. Internal, loopback, link-local and other non-public destinations MUST be refused unless the instance administrator allowed them. The check MUST apply to the address actually connected to and to every redirect. Only `http` and `https` are allowed, and no credentials or cookies are sent.
- **FR-024**: A downloaded file MUST be stored as an image only if its actual content is a supported image type, regardless of the type the remote server declares. It MUST NOT be able to run scripts when opened.
- **FR-025**: When a download fails, is refused or is not an image, the Markdown MUST link to an `image-unavailable.txt` attachment giving the URL and a general reason, visible to agents only. It MUST NOT contain any part of the response.

#### Threading

- **FR-026**: Every desk email to a participant MUST use the request's reply address, which starts with `desk-<owner>-<repo>-<index>` and ends with an unguessable part unique to the request. It MUST work from any mailbox without a Gitea account and MUST NOT expire while the request exists. Agents MUST be able to replace it, after which the earlier address no longer works.
- **FR-027**: A message at a request's reply address MUST be added to that request as a public comment. A message at a request address with a missing or wrong unguessable part MUST be dropped and logged, without revealing whether the request exists.
- **FR-028**: A message at the plain desk address that refers to a desk email MUST be added to that request. Identifiers of desk emails to participants MUST therefore be unguessable too. A reference that does not match a sent message MUST be ignored and a new request opened.
- **FR-029**: When a threaded message comes from an address that is not a participant, that address MUST become a CC participant. The addition MUST be visible to agents with how and when it happened. Other addresses on a threaded message's `To` and `Cc` lines MUST be added under the rules of FR-015.
- **FR-030**: Agents MUST be able to view, add and remove CC participants. A removed address MUST lose access at once. Its later messages to that request MUST be dropped, and only an agent can add it again.
- **FR-031**: Quoted earlier text and signatures MUST be removed from replies, as reply-by-email does today.
- **FR-032**: A participant's reply to a closed request MUST reopen it, unless the conversation is locked.

#### Agent workspace

- **FR-033**: Agents MUST have a **Desk** tab showing open requests with reporter, last activity, assignee and labels, and filters for unassigned, mine, waiting on customer and escalated. A request is waiting on the customer when it is open and its latest public message is from an agent.
- **FR-034**: Agents MUST be able to open a reporter's other requests in the same desk. For a registered reporter, requests from all activated addresses of the account MUST appear together.
- **FR-035**: Agents MUST be able to post either a public reply or an internal note, and the editor MUST make clear which one is being written. An internal note MUST NOT be convertible into a public reply.
- **FR-036**: Agents MUST be able to answer from their own Gitea notification emails. An answer to a notification about an internal note MUST become an internal note, and any other answer a public reply.
- **FR-037**: The quick actions `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` MUST run after a comment is saved when they stand on their own line. They MUST run only for comments by an agent made in the web UI, through the API, or by replying from an activated address of the agent's account to that agent's own notification email. They MUST have exactly the permissions of that agent.
- **FR-038**: Quick action lines MUST be removed from anything shown or sent to participants. A comment made only of quick actions MUST NOT send a public reply.
- **FR-039**: Only agents MUST be assignable to a request, and only agents may change its title, labels, assignees or milestone.

#### Visibility

- **FR-040**: A request's existence, title, content, attachments, history and participants MUST be visible in the repository only to its agents. This MUST hold on every surface, including issue lists and direct links, search, dashboards, projects and milestones, references from other issues, activity and feeds, notifications, attachment links and the API. It MUST hold in public repositories and after the desk is disabled.
- **FR-041**: Participants who are not agents MUST see only the customer view, in the portal or under **My requests**: title, open or closed state, public messages, their attachments, and the participants. They MUST NOT see internal notes, labels, assignees, escalations or other history.
- **FR-042**: Internal notes, their edits and their attachments MUST be visible only to agents, and MUST NOT appear in any email to a participant, in quoted text, in the portal, in **My requests**, in webhooks, or in API responses to non-agents.
- **FR-043**: The reporter's name and address, CC addresses and source MUST be shown to agents as details of the request. They MUST NOT be written into its title or body.
- **FR-044**: Desk requests MUST NOT trigger repository automation (Actions workflows).

#### Escalation

- **FR-045**: Agents MUST be able to escalate a request to any repository the owner approved, without having access to it. Before confirming in the web UI, they MUST be able to edit the title and the summary. The new issue contains these, the request's labels (created in the target if missing), a link to the request and the name of the escalating agent.
- **FR-046**: The new issue MUST NOT automatically include the reporter's name or address, the request body, its comments or attachments. The agent MUST be reminded not to include customer details.
- **FR-047**: Escalating to a repository that people beyond the owner's members can read MUST require an explicit confirmation in the web UI or API. The `/escalate` quick action MUST be refused for such repositories, with an explanation to the agent.
- **FR-048**: With `/escalate`, the title is the request's title and the summary is the rest of the agent's comment.
- **FR-049**: Escalation MUST give the agent no access to the target beyond what FR-050 describes. The repository picker MUST show only the names of approved repositories.
- **FR-050**: The request MUST show each escalated issue's reference, title and state to agents. New comments on it and its closing or reopening MUST be copied to the request as internal notes with the author's display name. Later edits and deletions MUST be applied to the copies. Nothing else from the target repository may be copied.
- **FR-051**: The escalated issue MUST visibly state that its comments are shared with the agents of the named desk. Maintainers of the target repository MUST be able to stop the sharing for that issue.
- **FR-052**: Text written on the request after escalation MUST NOT be copied to the escalated issue automatically.
- **FR-053**: Requests from senders without a verified account, and escalated issues, MUST be authored by a desk bot account belonging to the owner. The bot MUST NOT be able to sign in or hold credentials, MUST NOT be a member of the Owners team, and MUST have no standing access to repositories beyond what desk functions need.

#### Portal and My requests

- **FR-054**: The portal at `/-/desk/portal` MUST accept an email address and send it a sign-in link. The page's response MUST NOT reveal whether the address is known. Mail MUST be sent only to addresses that take part in at least one request, and requests for links MUST be rate limited per address and per visitor.
- **FR-055**: A sign-in link MUST be unguessable, work once, expire after the configured validity, and be stored only in a form from which it cannot be recovered. Opening it MUST ask for a confirmation before it is used up, so that mail scanners do not consume it.
- **FR-056**: A portal session MUST end after 24 hours or when the visitor signs out. It MUST give no access to a Gitea account or to anything outside the portal.
- **FR-057**: A portal session MUST list every request, across all desks of the instance, on which the address is currently a participant, and allow reading, replying and uploading files under the instance's attachment rules. Access MUST be checked again for each request and attachment.
- **FR-058**: Registered reporters and CC participants with an account MUST find requests involving any of their activated addresses under **My requests** on their dashboard, whether or not the original sender was verified. They see the customer view and need no access to the desk repository.

#### Web form

- **FR-059**: When enabled, the form at `/<owner>/<repo>/desk/new` MUST accept name, email, subject, description and attachments without an account, use the instance's captcha settings, and follow the same rules as email intake.
- **FR-060**: The form and portal MUST be reachable without signing in even if the repository is private or the instance requires sign-in. They MUST reveal nothing beyond the desk's name.

#### Notifications

- **FR-061**: Participants MUST be emailed on public replies, including those of other participants, and when a request is closed or reopened. The author of a message MUST NOT be emailed their own message.
- **FR-062**: A public-reply email MUST quote the previous public message below the new one. If there is none, nothing is quoted.
- **FR-063**: Each participant MUST be sent a separate email. Desk emails MUST use the instance's sending address with the desk's name as display name, and MUST NOT contain an agent's email address.
- **FR-064**: Agents who watch the desk repository MUST be notified of new requests and replies like for any issue. Watchers, mentioned users and participants who are not agents MUST NOT receive Gitea's normal notifications about a request.

#### Integrations, metrics and records

- **FR-065**: The API MUST allow agents to list requests, view and add participants, and escalate, and desk admins to read and change the desk configuration. Access tokens MUST carry the matching permission. Existing issue endpoints MUST return requests to agents and treat them as not existing for everyone else.
- **FR-066**: The system MUST provide a `desk_request` webhook event for requests created, replied to and escalated. Existing `issues` and `issue_comment` events MUST be sent for desk requests only to webhooks that explicitly subscribe to `desk_request` as well. Internal notes and participants' email addresses MUST NOT be included in any payload.
- **FR-067**: Each desk MUST show its agents the number of requests created by source, the median time to first public reply, the number escalated, and the number reopened by customers.
- **FR-068**: Audit events MUST be recorded for: desk enabled or disabled, agent teams changed, web form toggled, escalation approval changed, and each escalation with the agent and target.
- **FR-069**: Each processed message MUST be logged at debug level with desk, request number, sender address, and number of attachments and images. Reply addresses' unguessable parts, sign-in links and message content MUST NOT be logged.
- **FR-070**: Deleting a request or its repository MUST also delete its reporter and participant details, reply address and stored files.
- **FR-071**: An admin guide, "Setting up Service Desk", MUST cover forwarding for `support@` addresses, configuring sender verification, granting a support team access, approving escalation, and enabling a desk on a public repository.

### Key Entities

- **Desk configuration**: one per desk repository. Holds whether the desk is enabled, its agent teams, acknowledgement text, public support addresses, the web form and image settings, and the owner's escalation approval.
- **Request**: an issue marked as a desk request, with its reporter's name and address, linked account if any, source (email or web), whether the sender was verified, and its reply address.
- **Participant**: an address on a request, with its role (reporter or CC), linked account if any, how and when it was added, and whether it was removed. An address appears at most once per request.
- **Request message**: a comment on a request. Either public or internal, with its actual sender and verification state.
- **Portal sign-in link**: a one-time link for one address, with expiry and use.
- **Escalation**: a link between a request and an issue in another repository, with the agent who created it, the time, and whether comments are still shared.
- **Desk bot**: the non-login account, one per owner, that authors requests from people without a verified account and escalated issues.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of emailed requests appear in the desk queue, and their acknowledgement is sent, within 2 minutes of reaching the instance's mailbox.
- **SC-002**: A first-time visitor can submit a request through the web form in under 2 minutes without an account.
- **SC-003**: An agent can escalate a request in under 30 seconds from the open request, without access to the target and without copying text from another tool.
- **SC-004**: In a test set of replies from common mail clients, including Outlook and forwarded threads, at least 98% land on the right request and none land on a wrong one.
- **SC-005**: In a review of every surface where issues appear, a non-agent finds no title, content, attachment or contact detail of any request, and a participant finds no internal note.
- **SC-006**: In testing, no forged sender causes a message to be authored by a Gitea account or a quick action to run, and no one who has not received mail from a thread can add to it or join it.
- **SC-007**: In testing, no message causes the instance to contact a destination its outbound policy forbids.
- **SC-008**: A desk admin can set up a working desk from the admin guide in under 15 minutes, given an instance with incoming email configured.
- **SC-009**: The first page of the queue opens within 2 seconds for a desk with 50,000 requests.
- **SC-010**: Halvard and Quayside move off their current helpdesk by June 2027, and 25% of surveyed administrators who run a helpdesk next to Gitea pilot Service Desk within two releases.

## Assumptions

### Changes to the PRD that need product review

These keep the PRD's goals but alter something it states explicitly. Each was decided here because nobody was available to ask.

| PRD | Decision | Reason |
|-----|----------|--------|
| FR-3, FR-9, §7.1: attribute messages to an account by the `From` address | Attribute only verified senders (FR-012, FR-013). Others are authored by the bot but still appear in **My requests**. | `From` can be forged, so anyone could post as any user, including an agent. **My requests** matches on address, so Quayside's need is met either way. |
| FR-6, §7.6: reply address and message identifiers built only from owner, repository and number | Add an unguessable part to both (FR-026, FR-028) | Anyone could otherwise guess the address, join any request through FR-8, and receive the conversation. It still needs no account and can be saved, forwarded and pasted. |
| FR-12: quick actions in an email reply | Accept them only in replies to the agent's own notification email (FR-037) | Those addresses are already tied to an account, whereas a desk address accepts mail from anyone. |
| FR-13, §10: any agent can escalate to any repository of the owner | An owner approves it once, for all repositories or a list (FR-006) | A repository admin could otherwise enable a desk and gain a way to write to, and read comments from, every private repository in the organization. With approval for all, it works as the PRD describes. |
| §7.3: the bot joins the Owners team | The bot gets no standing access (FR-053) | Owners can administer the whole organization. The desk needs only to create issues and labels in approved repositories. |
| §7.2: the shared HTTP client, the response's declared type, and 2 KB of failed responses | Apply the outbound policy, check the content, and store no response text (FR-023 to FR-025) | The shared client does not restrict destinations, so a crafted email could make Gitea read internal services and store the answer. |
| §7.5: requests are treated like any other issue outside the Issues list | Hide them from non-agents everywhere (FR-040) | G3 cannot hold otherwise, above all on a public repository such as OpenCairn's. |
| §7.5: a header with name and addresses in the body, for engineers to see | Show the details to agents only, outside the body (FR-043) | It contradicts G3, and the body is copied to search, notifications and webhooks. |
| §9: existing webhook events fire for desk requests | Send them only to webhooks that also subscribe to the desk event (FR-066) | Webhooks set up earlier, such as public chat channels, would otherwise start receiving customer content. |
| FR-19: all watchers are notified | Notify only watchers who are agents (FR-064) | Anyone can watch a public repository. |
| FR-18: quote the previous message | Quote the previous *public* message (FR-062) | The previous entry may be an internal note, which G4 protects. |

### Answers to the PRD's open questions

- **Title editing**: only agents can edit the title in 1.27.
- **"From" display name**: no override in 1.27. The desk's name is the repository's full name.
- **Automatic closing** of requests waiting on the customer: not in 1.27; it belongs with later SLA work.
- **Tab name**: "Desk", unless the design preference test finds otherwise before the feature freeze. The name is ordinary translatable text.

### Other assumptions

- Anyone holding a request's current reply address was given the thread by a participant, so they may join it, as the PRD intends. Agents see each addition, and can remove the person and replace the address.
- A CC participant sees the whole public conversation, including messages from before they joined.
- The sign-in link works once because it can be forwarded by mistake. The PRD's 7 days apply to the unused link. The 24-hour session length is a default chosen here.
- The limit of 20 added participants per message and the exact rate limits are defaults chosen here. The plan sets the rate limits, which must allow normal support traffic.
- People with write access to issues in the desk repository are agents, as the PRD states. On a public project's main repository this includes its maintainers.
- When an HTTP proxy is configured, restricting the destinations it can reach is the proxy's responsibility, as elsewhere in Gitea.
- Requests are kept until deleted. Automatic retention periods are not part of 1.27. Copies already sent by email or webhook cannot be recalled.
- Ordinary issues in a desk repository are unaffected, and cannot be converted to or from requests in 1.27.

### Dependencies

- Email intake needs the instance's incoming email to be configured, with a reply address that contains the token placeholder. All desk email needs outgoing mail.
- Forwarding `support@` to the desk address and authenticating incoming mail are done by the operator's mail server.
- The feature builds on Gitea's existing issues, teams and units, attachments, captcha, webhooks, notifications, audit log and outbound access policy.
- **Dates**: kickoff 2027-01-11, intake and agent workspace 2027-02-08, portal, escalation and web form 2027-02-22, feature freeze 2027-03-15, release in 1.27 on 2027-04-20.

### Out of scope for 1.27

- SLA timers, business hours and time-based escalation.
- Live chat, phone and social media channels.
- Satisfaction surveys, and dashboards beyond the counters in FR-067.
- Custom email domains per desk.
- Automatic or AI-assisted triage.
