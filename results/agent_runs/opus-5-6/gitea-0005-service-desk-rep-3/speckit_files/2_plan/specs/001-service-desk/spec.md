# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD approved for build, target release Gitea 1.27)

Service Desk lets a repository accept requests from people without a Gitea account. Customers write to a support address or fill in a web form. Support staff answer from Gitea, customers follow along by email and in a small portal, and bugs are escalated to the engineering repository that owns the code.

Some PRD mechanisms conflict with the PRD's own goals, mainly G3 (contact details stay with support), G4 (internal notes stay internal) and G5 (no code access for support). Where they conflict, this specification keeps the goal and changes the mechanism. Every such change is listed under [Departures from the PRD](#departures-from-the-prd) for product review.

## Terms

- **Desk repository**: a repository with Service Desk enabled.
- **Request**: an issue in a desk repository created through Service Desk.
- **Reporter**: the person a request came from.
- **CC participant**: another person included in the request.
- **Participants**: the reporter and the CC participants.
- **Desk agent**: a member of one of the desk's agent teams, or a person individually or through a team granted write access to issues in the desk repository. Access that a repository gives to everyone, or to all signed-in users, never makes someone an agent.
- **Desk admin**: an administrator of the desk repository.
- **Public reply**: a comment that participants receive and can see.
- **Internal note**: a comment only desk agents can see.
- **Verified sender**: a sender whose control of the address has been established (FR-012).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer opens a request by email (Priority: P1)

A customer without a Gitea account writes to the company's support address. The message becomes a request in the desk repository, and the customer and the colleagues on Cc receive a confirmation with the request number.

**Why this priority**: Without intake there is no service desk. It delivers value alone: requests land beside the team's other work.

**Independent Test**: Enable a desk, send an email with an attachment and a Cc to the desk address, and check the request, its participants and the confirmation emails.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** a customer without an account emails the desk address, **Then** a request is created with the subject as title and the message as body, the customer is recorded as reporter, and a confirmation with the request number and a link to the portal is sent.
2. **Given** a message with two people on Cc, **When** it is received, **Then** both become CC participants and receive the confirmation.
3. **Given** a message sent to `support@halvard.example` and forwarded to the desk, **When** participants are derived, **Then** neither the support address nor the desk address becomes a participant.
4. **Given** an HTML-only message with embedded and remote images, **When** an agent opens the request, **Then** the text is readable, the images come from stored copies, and the agent's browser contacts no third party.
5. **Given** a message referencing an image on an address internal to the server's network, **When** it is processed, **Then** no connection is made to that address and the request shows that the image is unavailable.
6. **Given** a message from an unauthenticated sender that claims a Gitea user's address, **When** the request is created, **Then** it is not authored by that user and agents see the sender marked as unverified.
7. **Given** an automatic reply or a delivery failure notice, **When** it reaches the desk address, **Then** no request, comment or email results.

---

### User Story 2 - An agent works a request (Priority: P1)

A desk agent opens the Desk tab, picks a request, assigns it, discusses it in internal notes and answers the customer with a public reply.

**Why this priority**: Together with intake this is the minimum usable service desk.

**Independent Test**: With an account whose only grant is the Service Desk unit on the desk repository, triage, annotate and answer a request, then check what the customer received.

**Acceptance Scenarios**:

1. **Given** several open requests, **When** an agent opens the Desk tab, **Then** they see reporter, last activity, assignee and labels, and can filter by unassigned, mine, waiting on customer and escalated.
2. **Given** a request, **When** an agent writes an internal note, **Then** agents see it and no participant receives or can view it on any channel.
3. **Given** a request whose latest comment is an internal note, **When** an agent posts a public reply, **Then** the email quotes the latest earlier *public* message and contains nothing from the note.
4. **Given** an agent comment with `/label bug` and `/assign @user` on their own lines, **When** it is saved, **Then** the actions the agent is allowed to perform are applied and the command lines are not sent to participants.
5. **Given** a customer message containing `/close` or `/escalate halvard/firmware-ota`, **When** it is added, **Then** the text is kept as plain text and no action runs.
6. **Given** a signed-in user who can read a public desk repository but is not an agent, **When** they open a request by its URL, search for it, or read it through the API, **Then** they get the same result as for a request that does not exist.

---

### User Story 3 - Customers and colleagues continue the thread by email (Priority: P1)

A customer replies from their mail client and the reply joins the request. A colleague who was forwarded the thread also replies and is kept in the loop.

**Why this priority**: A desk that cannot hold a conversation is only a form.

**Independent Test**: Reply as the reporter, then from a second address using the forwarded reply address, and check the thread, the participants and later deliveries.

**Acceptance Scenarios**:

1. **Given** a request email, **When** the customer replies, **Then** the reply is added to that request as a public comment and no new request opens.
2. **Given** a colleague who was forwarded the thread, **When** they reply to the request's reply address, **Then** their message is added, they become a CC participant, agents see that they joined through the thread, and they receive later public replies.
3. **Given** someone who knows only the desk address, repository name and request number, **When** they try to construct a reply address or message reference, **Then** nothing is added to the request and they do not become a participant.
4. **Given** a participant an agent has removed, **When** they write to the reply address again, **Then** they are not added back automatically and an agent decides whether to accept the message.
5. **Given** a closed request, **When** a participant replies, **Then** the reply is added and the request reopens.

---

### User Story 4 - An agent escalates to engineering (Priority: P2)

An agent hands a request to an engineering repository they cannot access and follows progress from the request.

**Why this priority**: It removes the copying administrators complain about most, but depends on stories 1 and 2.

**Independent Test**: As an agent without access to a private repository that accepts escalations, escalate a request, comment on and close the resulting issue as an engineer, and check the request.

**Acceptance Scenarios**:

1. **Given** the organization's owner has allowed escalation to `halvard/firmware-ota`, **When** an agent without access to it escalates a request, **Then** an issue opens there with the confirmed title, the agent's summary, the labels and a back-link, and the request shows its reference, title and state.
2. **Given** an escalated request, **When** an engineer comments on the issue, **Then** the comment appears on the request as an internal note naming the engineer.
3. **Given** an escalated request, **When** the issue is closed, **Then** the request shows it as closed and an internal note records it.
4. **Given** an engineer who is not a desk agent, **When** they follow the back-link, **Then** they cannot see the request, its reporter or its contents.
5. **Given** a repository not allowed for escalation, **When** an agent tries to escalate to it by any route, **Then** escalation is refused without revealing whether the repository exists.
6. **Given** an agent who has escalated a request, **When** they try to open the target repository, **Then** they have no more access than before.
7. **Given** a public target repository, **When** the agent is about to escalate, **Then** they are warned that the title and summary will be public before they confirm.

---

### User Story 5 - A customer follows requests in the portal (Priority: P2)

A customer enters their email address, receives a sign-in link and sees every request they take part in.

**Why this priority**: It gives customers an overview, but email already covers the core conversation.

**Independent Test**: Request a link, sign in, and check the listed requests, visible content, reply and upload.

**Acceptance Scenarios**:

1. **Given** an address that participates in requests on two desks, **When** its owner signs in, **Then** both desks' requests are listed with public replies and attachments, and no internal notes, escalations, labels or assignees.
2. **Given** any email address, **When** a link is requested, **Then** the page responds identically whether or not the address is known.
3. **Given** a sign-in link that has been used or is older than 7 days, **When** it is opened, **Then** it does not sign anyone in and a new link is offered.
4. **Given** a portal session, **When** the visitor changes the address of a request or attachment to one they do not take part in, **Then** they get a not-found result.
5. **Given** a mail scanner that opens links automatically, **When** it fetches a sign-in link, **Then** the link remains usable by the customer.

---

### User Story 6 - A customer uses the web form (Priority: P2)

A visitor opens a request from a form linked on the project's website.

**Why this priority**: It serves projects without a mail setup, but email is the main channel.

**Independent Test**: Enable the form, submit it signed out, and compare the request with an emailed one.

**Acceptance Scenarios**:

1. **Given** an enabled form, **When** a signed-out visitor submits name, email, subject, description and attachments, **Then** a request is created with the same handling as an unverified email and a confirmation is sent.
2. **Given** a signed-out visitor who enters a Gitea user's address, **When** they submit, **Then** the request is not authored by that user and is marked unverified.
3. **Given** a signed-in user who enters one of their own confirmed addresses, **When** they submit, **Then** the request is authored by their account.
4. **Given** a disabled form or desk, or a private repository whose form is disabled, **When** the form's URL is opened, **Then** the result is the same as for a page that does not exist.

---

### User Story 7 - A registered customer sees requests in their account (Priority: P2)

A customer with a Gitea account finds their requests under My requests, and agents see one history for them.

**Why this priority**: Required for Quayside's adoption; others can start without it.

**Independent Test**: Send requests from two confirmed addresses of one account and check My requests and the agent's view.

**Acceptance Scenarios**:

1. **Given** an account with two confirmed addresses, **When** requests arrive from both, **Then** both appear under My requests and agents see them as one person's history.
2. **Given** a registered reporter without access to the private desk repository, **When** they open a request from My requests, **Then** they see the participant view and gain no access to the repository.
3. **Given** an address on the account that is not confirmed, **When** a request arrives from it, **Then** it does not appear under My requests.

---

### User Story 8 - A desk admin sets up a desk (Priority: P1)

A desk admin enables Service Desk, picks agent teams, and edits the auto-reply and form settings.

**Why this priority**: Nothing works before a desk is enabled.

**Independent Test**: Enable a desk, configure it, and confirm that non-admins cannot.

**Acceptance Scenarios**:

1. **Given** Service Desk is enabled on the instance, **When** a desk admin enables it for a repository, **Then** the settings show the desk address and the Desk tab appears for agents only.
2. **Given** a repository admin who is not an organization owner, **When** they enable a desk, **Then** neither they, the agents nor the desk bot gain access to other repositories.
3. **Given** incoming email is not configured, **When** a desk is enabled, **Then** the form and portal work and the settings explain that email intake is unavailable.
4. **Given** any change to desk status, agent teams, web form or escalation targets, **When** it is saved, **Then** an audit event is recorded.

### Edge Cases

**Intake**

- An empty subject becomes "(no subject)". Overlong subjects are shortened and the full subject is kept in the body.
- A message with neither text nor usable attachments creates nothing.
- The same message delivered twice creates one request or comment.
- Attachments that are too large or of a forbidden type are skipped, and the request lists what was skipped.
- `halvard/support-eu` and `halvard-support/eu` would produce the same desk address. The desk enabled later gets a distinct address; mail never goes to the wrong desk.
- Mail servers may change the letter case of an address. Desk and reply addresses still work.
- A message to a disabled desk, or to a deleted or unknown repository, creates nothing and discloses nothing to the sender.
- A message naming several desk addresses creates one request, in the desk it was delivered to.

**Conversation**

- After a desk repository is renamed, reply addresses already sent keep working.
- After a desk repository is transferred to another owner, the desk is disabled until an admin there enables it, and all escalation permissions are dropped.
- When a request is locked, participant replies are not added and the sender is told the request no longer accepts replies.
- An internal note cannot be converted into a public reply, or the reverse. The agent writes a new comment.
- If a public reply is edited, no email is sent again; the portal shows the current text.

**Accounts**

- A deactivated or sign-in-prohibited account is never the author of a message. Its messages are treated as coming from someone without an account.
- When an address is removed from an account, its requests leave that account's My requests.
- If an account named `<owner>-desk` already exists, it is never reused. The bot gets another name.

**Escalation**

- If the target repository is archived, has issues disabled or stops accepting escalations, new escalations are refused. When permission is withdrawn, copying of comments stops at once.
- If the escalated issue is deleted, the request shows that it is no longer available.
- If an engineer edits or deletes a copied comment, the internal note is updated or removed.

## Requirements *(mandatory)*

### Functional Requirements

#### Setup and access

- **FR-001**: Operators MUST be able to turn Service Desk on for the instance. It is off by default. While off, no desk pages, addresses or API operations are available.
- **FR-002**: Desk admins MUST be able to enable and disable the desk, choose agent teams, edit the auto-reply, switch the web form, switch remote image download, and list the public support addresses that forward to the desk.
- **FR-003**: System MUST provide a Service Desk repository permission. Write access to it makes a team an agent team of that desk, and it grants no access to code, pull requests, ordinary issues or other repositories. It MUST NOT be grantable to anonymous visitors or to all signed-in users.
- **FR-004**: Agents holding only the Service Desk permission MUST be able to see the queue, reply, write notes, assign, label, close, reopen, manage participants and escalate.
- **FR-005**: Every desk operation in the web UI, API and email MUST check the acting person's current permission. Hiding a control is not sufficient.
- **FR-006**: Requests from people without an account, and escalated issues, MUST be authored by a desk bot that cannot sign in or hold credentials. The bot MUST have no team membership and no standing access beyond creating and updating requests in desks of its owner and issues it opened by escalation. An existing account MUST NOT be adopted as the bot.

#### Intake

- **FR-007**: Each desk MUST have one stable desk address derived from the instance's incoming address and readable owner and repository names, for example `incoming+desk-halvard-support@…`. Each address MUST resolve to exactly one desk and MUST stay within email address length limits. Existing per-user reply and unsubscribe addresses MUST keep working unchanged.
- **FR-008**: A message received at a desk address MUST create a request with the subject as title and the message as body, unless it belongs to an existing request (FR-019).
- **FR-009**: Attachments MUST follow the instance's attachment size, count and type rules, whichever channel they arrive through.
- **FR-010**: The sender MUST be recorded as reporter with name, address and source (email or web form). Contact details MUST be stored as request details visible to agents, and MUST NOT be written into the title, body or comments.
- **FR-011**: A request or reply MUST be authored by a Gitea account only when the sender is verified, the address is a confirmed address of that account, and the account is active and allowed to sign in. Otherwise the desk bot is the author and the sender is recorded.
- **FR-012**: A sender MUST be treated as verified only if one of these holds: the operator's own receiving mail server reports that the message passed authentication for the domain in `From`; the message arrived through a personal reply address issued to that account; the person is signed in to Gitea with that confirmed address; or the person is in a portal session for that address. Authentication results that the operator's mail server did not add MUST be ignored. If the operator has not configured a trusted mail server, email senders are unverified.
- **FR-013**: Agents MUST see a clear "unverified sender" mark on requests and replies from unverified senders. Unverified messages MUST still be accepted.
- **FR-014**: Addresses in `To` and `Cc` MUST become CC participants, except any desk or reply address of the instance, the instance's sending address and the desk's listed support addresses. A request MUST have at most 20 CC participants by default; further addresses are listed for agents but not emailed.
- **FR-015**: Customer content MUST be displayed as untrusted content. Mentions, issue references, closing keywords and quick actions in it MUST have no effect: they notify nobody, create no cross-references and change nothing.
- **FR-016**: HTML-only messages MUST be converted to formatted text. Embedded images MUST be stored with the request. Remote images MUST be downloaded and stored when the desk allows it, and otherwise shown as plain links. No request view may load third-party content.
- **FR-017**: Remote image downloads MUST meet all of the following:
  - Only web addresses are fetched. Loopback, private, link-local and other internal destinations are refused unless the operator has explicitly allowed them. The check applies to the address actually connected to and to every redirect, and the instance's outbound rules and proxy settings are followed.
  - No credentials, cookies or instance details are sent.
  - By default, at most 20 images per message, 5 MB per image and 10 seconds per download. Limits apply while data is being received.
  - Only content that is itself recognized as a supported raster image is stored. The type declared by the remote server is not trusted.
  - On failure, the request shows that the image is unavailable, with its original address as text and a general reason. No part of the response, and no detail distinguishing internal hosts or ports, is stored or shown.
  - Slow or failing downloads never delay the creation of a request.
- **FR-018**: Automatic replies, delivery failure notices, bulk or mailing-list messages and messages sent by this instance MUST NOT create requests or comments or trigger emails.

#### Threading

- **FR-019**: Each request MUST have a reply address containing an unguessable component, used as `Reply-To` on every email to participants. It MUST NOT be derivable from the owner, repository, request number or any other reply address. A message to it is added to that request as a public comment. A message to the plain desk address is added to an existing request only when it refers to an earlier desk email by an equally unguessable message identifier; any other message creates a new request.
- **FR-020**: Reply addresses MUST be shown only in emails to participants and to agents. They MUST keep working while the request exists, and agents MUST be able to replace one, which stops the old address from working.
- **FR-021**: When a message to the reply address comes from someone who is not a participant, they MUST be added as a CC participant. Agents MUST see who joined and how. The participant limit in FR-014 applies.
- **FR-022**: Agents MUST be able to list, add and remove participants. Removal MUST end emails and portal access immediately. A removed person MUST NOT be added again automatically; their later messages are held for an agent to accept or discard.
- **FR-023**: Every participant email MUST offer a way to stop receiving emails about that request without signing in, affecting only the recipient's own participation.
- **FR-024**: A participant's reply to a closed request MUST reopen it and count as reopened by the customer. A locked request accepts no participant replies.

#### Agent workspace

- **FR-025**: The Desk tab MUST list open requests with reporter, last activity, assignee and labels, with filters for unassigned, mine, waiting on customer and escalated. "Waiting on customer" means the latest public message is from an agent.
- **FR-026**: Agents MUST choose explicitly between a public reply and an internal note, and the choice MUST be clearly visible while writing.
- **FR-027**: Internal notes, their attachments and their existence MUST be visible only to desk agents. This covers the web UI, API, search, emails and quotes in emails, notifications, activity feeds, webhooks, portal, My requests, edit history and exports available to non-agents.
- **FR-028**: An agent's emailed reply to a notification MUST become an internal note if the notification was about an internal note, and a public reply otherwise. The notification MUST state which applies.
- **FR-029**: The quick actions `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>`, each on its own line, MUST be applied after the comment is saved. They MUST run only in comments written by an agent in the web UI or API, or emailed by an agent through that agent's personal reply address. A matching `From` address MUST NOT be sufficient, and the desk bot MUST NOT be able to trigger actions.
- **FR-030**: Each quick action MUST be subject to the agent's permission for the same action in the UI. The agent MUST be told privately about actions that failed. Command lines MUST be removed from what participants receive or see, and a comment containing only commands is not sent to them.

#### Visibility

- **FR-031**: Requests, including titles, contents, comments, attachments and participant details, MUST be visible only to desk agents and, in the participant view, to the request's participants. This applies whether the repository is public or private.
- **FR-032**: FR-031 MUST hold on every surface where issues appear, including: direct links, issue lists and counts, search, API, project boards, milestones, labels, cross-references and link previews, notifications, watcher emails, activity and RSS feeds, profiles, dashboards and attachment links. To anyone else a request MUST look like one that does not exist.
- **FR-033**: The participant view MUST contain only the title, state, public messages, attachments of public messages and names of their authors. It MUST NOT show internal notes, escalations, labels, assignees, projects or other participants' email addresses, except to the reporter, who sees the addresses they included.
- **FR-034**: Being a reporter or author of a request MUST NOT grant any access to the desk repository or to the normal issue view.
- **FR-035**: For desk agents, requests MUST otherwise work like issues, with labels, milestones, projects, assignees, references and search.

#### Escalation

- **FR-036**: An owner of the desk repository's organization or account MUST decide which repositories accept escalations: none (default), a chosen list, or all including future ones. A desk admin who is not an owner MUST NOT be able to widen this.
- **FR-037**: Agents MUST be able to escalate to any allowed repository without having access to it. The picker MUST list only allowed repositories, by name only.
- **FR-038**: Before escalating, the agent MUST see and be able to edit the title and summary that will be shared, and MUST be warned if the target is visible to more people than the desk. Through a quick action, the request title is used, the rest of the comment is the summary, and escalation to a public repository is refused with a pointer to the UI.
- **FR-039**: Escalation MUST open an issue with that title and summary, the request's labels (created in the target if missing) and a back-link. Reporter details, customer messages and attachments MUST NOT be copied automatically.
- **FR-040**: The request MUST show the escalated issue's reference, title and state to agents. New comments on it and closing or reopening it MUST appear as internal notes naming the person who acted. Attachments and content from other linked issues are not copied.
- **FR-041**: The escalated issue MUST carry a visible notice that its comments are copied to the desk's agents.
- **FR-042**: Escalation MUST NOT give agents any access to the target repository beyond the information in FR-040. Copying MUST stop when the target no longer accepts escalations.

#### Portal and My requests

- **FR-043**: The portal MUST accept an email address and send a sign-in link valid for 7 days by default. The response and its timing MUST NOT reveal whether the address is known, and email is sent only to addresses that take part in a request.
- **FR-044**: A sign-in link MUST be unguessable, work once, and require a deliberate confirmation on the opened page. Links MUST NOT be recoverable from stored data or logs, and MUST use the instance's configured address.
- **FR-045**: A portal session MUST cover one email address, expire after 24 hours, offer sign-out, and give no access to anything else in Gitea.
- **FR-046**: The portal MUST list all requests on the instance in which the address currently participates, show each in the participant view, and allow replies and uploads. Participation MUST be checked on every request.
- **FR-047**: Confirmation and reply emails MUST link to the portal's normal entry page and never contain a sign-in link, because customers forward them.
- **FR-048**: Users MUST see under My requests every request in which one of their confirmed addresses participates, in the participant view. Agents MUST see such requests as one history per account, limited to desks where they are agents, with unverified messages marked.

#### Web form

- **FR-049**: When enabled, the form MUST accept name, email, subject, description and attachments from signed-out visitors, use the instance's captcha settings, and handle the request like an email. An address typed by a signed-out visitor is unverified.
- **FR-050**: The form of a private repository MUST reveal only the desk's display name.

#### Notifications and integrations

- **FR-051**: Participants MUST be emailed on public replies, closing and reopening. Each participant MUST receive a separate email that does not reveal other participants' addresses. A public-reply email MUST quote the previous public message, never an internal note.
- **FR-052**: The auto-reply MUST go once per request to each participant. It MUST NOT repeat the submitted name, subject or body, so that the desk cannot be used to send content to third parties.
- **FR-053**: Watchers who are desk agents MUST be notified of new requests and replies as for other issues. Other watchers MUST receive nothing.
- **FR-054**: Webhooks MUST receive events about requests only when an administrator has selected desk events for that webhook; this includes the usual issue and comment events for requests. Existing webhooks MUST NOT start receiving them. Payloads MUST NOT contain internal notes, participant addresses or reply addresses.
- **FR-055**: The API MUST let agents list requests, list and add participants, and escalate, and let desk admins read and change desk settings, with the same rules as the UI and existing token scopes. The existing issue API MUST follow FR-027 and FR-031.

#### Abuse protection, records and data

- **FR-056**: System MUST limit how many requests, replies, auto-replies and sign-in links one address, one network source (web) and one desk can cause within a period. Exceeding a limit MUST NOT affect other desks or ordinary reply-by-email, and MUST be visible to operators.
- **FR-057**: Values taken from messages or forms MUST NOT be able to alter the headers or recipients of outgoing email.
- **FR-058**: System MUST record audit events for enabling and disabling a desk and for changes to agent teams, web form and escalation targets.
- **FR-059**: Per-desk counters MUST be available to agents: requests created by source, median first-response time, requests escalated, and requests reopened by customers.
- **FR-060**: Per-message intake details (desk, request number, sender address, attachment and image counts) MUST be logged only at debug level. Message content, reply addresses and sign-in links MUST never be logged.
- **FR-061**: Desk admins MUST be able to delete a request with its messages, attachments, participant details and copied notes. Disabling a desk MUST keep existing requests under the same visibility rules and stop intake, the form and outgoing desk email.
- **FR-062**: An admin guide "Setting up Service Desk" MUST cover mail forwarding, sender authentication, agent teams, escalation targets and desks on public repositories.

### Key Entities

- **Desk**: Service Desk settings of one repository: status, address, listed support addresses, agent teams, auto-reply, web form and image switches.
- **Request**: an issue marked as a desk request, with reporter, source, verification status and reply address.
- **Participant**: an email address taking part in one request as reporter or CC, how it was added, its linked account if any, and whether it was removed or opted out. Unique per request.
- **Desk message**: a public reply or internal note on a request, with its author or recorded sender and verification status.
- **Escalation**: the link between a request and an issue in another repository, with who created it and when.
- **Escalation permission**: an owner's decision on which repositories accept escalations.
- **Portal sign-in link and session**: time-limited proof that a visitor controls an email address.
- **Desk bot**: the non-sign-in account that authors requests from people without an account and escalated issues.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of emailed requests appear in the desk queue within 1 minute of reaching the instance's mailbox, regardless of the images they reference.
- **SC-002**: A desk admin with working incoming email can enable a desk and receive a first test request within 10 minutes using only the guide.
- **SC-003**: An agent can escalate a request in under 30 seconds without copying text between pages.
- **SC-004**: At least 98% of customer replies sent with a mail client's Reply function, including from Outlook and from forwarded threads, join the right request.
- **SC-005**: In tests covering every surface in FR-027 and FR-032, no internal note, request content or contact detail reaches anyone not entitled to it.
- **SC-006**: In tests with forged senders, guessed reply addresses and customer-written commands, no message is attributed to the wrong account, added to an unrelated request or able to trigger an action.
- **SC-007**: Agents with only the Service Desk permission can complete every agent task while having access to zero code repositories.
- **SC-008**: 90% of beta customers who request a sign-in link reach their requests on the first attempt.
- **SC-009**: 25% of surveyed administrators who run a helpdesk beside Gitea pilot Service Desk within two releases.
- **SC-010**: Halvard and Quayside move off their current helpdesk by June 2027.

## Assumptions

### Departures from the PRD

Each entry gives the PRD section, what changes, and why. They need confirmation from the PM and engineering lead before planning is final.

- **Reply address (PRD FR-6, FR-7, §7.6)**: `desk-<owner>-<repo>-<index>` and today's message identifiers can be guessed. With automatic participants (PRD FR-8), anyone could write into any request and then receive its replies and read its history. Both now contain an unguessable part. Saving, forwarding and pasting the address still work.
- **Sender attribution (PRD FR-3, FR-9, FR-17)**: `From` and the form's email field can be set to anything, so posting as the matching account would allow impersonation. Attribution now needs a verified sender. Unverified requests still appear under My requests, so G6 holds.
- **Quick actions (PRD FR-12, §7.1)**: running actions as the comment's author would let a forged agent address, or a customer whose message the bot authors, close or escalate requests. Email actions now need the agent's personal reply address.
- **Desk bot (PRD §7.3)**: the bot is not in the Owners team. That would give it full control of the organization, and let a repository admin create such an account by enabling a desk.
- **Escalation targets (PRD FR-13, §10)**: copied comments show agents content from private repositories, so an organization owner must allow the targets. One choice, "all repositories", gives the PRD's behavior.
- **Visibility (PRD §7.5)**: hiding requests only in the Issues list would expose them through links, search, API and feeds, and publicly on desks such as OpenCairn's. The restriction now covers every surface.
- **Header block (PRD §7.5)**: name and addresses are not placed in the request body, because the body travels to search, references and integrations. Agents see them as request details. Engineers rely on the agent's summary.
- **Watchers (PRD FR-19)**: anyone can watch a public repository, so only watchers who are agents are notified.
- **Webhooks (PRD §9)**: existing chat integrations do not pick up requests automatically, because those channels often include non-agents. An administrator selects desk events once.
- **Quoted message (PRD FR-18)**: the previous *public* message is quoted, because the previous message may be an internal note.
- **Remote images (PRD FR-4, §7.2)**: downloads are limited to external destinations and verified images, and failure responses are not stored. Otherwise a sender could make the server read internal services and show the result. The PRD's shared HTTP client does not restrict destinations today; the instance has separate outbound rules that do.
- **Auto-reply and support addresses (PRD FR-5)**: public support addresses are excluded from participants, because Gitea would otherwise email them and create a loop.

### Resolved open questions (PRD §13)

- Only agents can edit a request's title in 1.27.
- The sender display name is the desk name; there is no override in 1.27. The desk name is the repository's name.
- Closing after 14 days of waiting is not automatic in 1.27. It belongs with the SLA work.
- The tab is called "Desk". It can be renamed after the preference test without affecting behavior.

### Other decisions

- Every address that joins a request by thread sees the full public history, not only messages after joining. This follows PRD FR-8 and FR-15: holding the reply address is treated as an invitation, and agents can remove people.
- Anyone the thread is forwarded to can reply. This is intended for Nordpeak's use, and agents see each person who joins.
- All individuals and teams with write access to issues in a desk repository are agents. Projects enabling a desk on their main repository should review that list, and the guide says so.
- Engineers' names and comments shown to agents are an accepted effect of escalation, made visible by the notice in FR-041.
- An issue can be escalated within the desk repository itself, creating an ordinary issue. Requests cannot be escalated to become requests in another desk.
- Requests are kept as long as other issues; there is no automatic deletion in 1.27.
- The 20-participant and 24-hour session limits are defaults chosen here. Exact rate limits are set during planning.
- GitLab Service Desk was reviewed as prior art: its tickets are confidential by default even in public projects, participants are emailed only for public comments, and participant numbers are capped. This specification follows the same direction.

### Dependencies

- Email intake needs incoming email to be configured on the instance. Outgoing email is needed for replies, confirmations and portal sign-in.
- Attributing emails to accounts needs a receiving mail server that checks sender authentication and removes forged results. Forwarding can break some checks, in which case the sender is shown as unverified.
- Existing attachments, captcha, notifications, audit log, outbound rules and repository permissions are reused.

### Out of scope for 1.27

- SLA timers, business hours and time-based escalation or closing.
- Live chat, phone and social media channels.
- Satisfaction surveys, and dashboards beyond the counters in FR-059.
- Custom email domains per desk.
- Automatic or AI-assisted triage.
