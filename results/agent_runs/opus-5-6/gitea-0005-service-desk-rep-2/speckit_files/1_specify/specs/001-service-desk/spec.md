# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (target release Gitea 1.27). References such as "PRD FR-6" or "PRD §7.3" point to that document; plain `FR-0xx` numbers are defined here.

## Overview

Service Desk lets a repository accept requests from people without a Gitea account. Customers send an email or fill in a web form, support staff ("agents") answer from Gitea, customers follow along by email or in a small portal, and agents hand bugs to the engineering repository that owns the code.

Three promises shape every requirement:

1. **Customer data stays with support.** Contact details and request content are visible only to the reporter, the people included on the request, and the desk's agents.
2. **Internal notes stay internal.** They never reach a customer on any channel.
3. **Support staff do not need code access**, and Service Desk does not become a way to obtain it.

Where the PRD's proposed design conflicts with these promises, this specification keeps the promise and records the change under [Deviations from the PRD](#deviations-from-the-prd).

### Terms

- **Desk**: Service Desk as enabled on one repository. **Request**: an issue received through a desk.
- **Agent**: a person allowed to work a desk's requests (see FR-046). **Reporter**: who the request is from. **CC participant**: another person included on it. **Participants**: the reporter and CC participants.
- **Customer view**: the restricted view of a request given to participants: title, state, public messages and their attachments.
- **Verified sender**: an email whose `From` address was confirmed by the operator's trusted mail server, a portal visitor who proved control of the address, or a signed-in user using one of their own activated addresses. All other senders are **unverified**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer emails support and gets an answer (Priority: P1)

A customer without an account writes to the support address. A request appears in the desk, the customer gets a confirmation, an agent answers from Gitea, and the customer's reply lands in the same request.

**Why this priority**: This is the core loop. With it alone, a team can stop using a shared mailbox.

**Independent Test**: Enable a desk, send it an email from an address with no account, reply as an agent, reply again as the customer, and check that everything is on one request and the customer received the answer.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** a customer emails its address, **Then** one request is created with the subject as title and the message as body, and the customer receives a confirmation with the request number and a portal link.
2. **Given** a request, **When** an agent posts a public reply, **Then** the reporter and every CC participant receive it by email.
3. **Given** a customer received an email about a request, **When** they reply from their mail client, **Then** the reply is added to that request as a public comment and no new request is created.
4. **Given** a message whose `From` address belongs to a Gitea account but which is not verified, **When** it arrives, **Then** the request is authored by the desk bot, agents see the sender marked as unverified, and nothing is posted as that account.
5. **Given** someone who knows only the owner, repository and request number, **When** they send mail to an address guessed from those, **Then** nothing is added to the existing request and they do not become a participant.

---

### User Story 2 - An agent works the queue and discusses internally (Priority: P1)

An agent opens the Desk tab, picks a request, assigns it, leaves an internal note for colleagues and sends a public reply.

**Why this priority**: Agents need a place to work requests, and internal notes are only useful if they are reliably private.

**Independent Test**: With an agent, a participant and an unrelated repository reader, add an internal note and a public reply, then inspect every place each person can see the request.

**Acceptance Scenarios**:

1. **Given** open requests, **When** an agent opens the Desk tab, **Then** they see reporter, last activity, assignee and labels, and can filter by unassigned, mine, waiting on customer and escalated.
2. **Given** an internal note was the latest entry, **When** an agent posts a public reply, **Then** the email quotes the previous *public* message and contains nothing from the note.
3. **Given** a request with internal notes, **When** a participant opens it in the portal or My requests, receives email about it, or queries the API, **Then** neither the notes nor their attachments, count or authors are revealed.
4. **Given** a desk on a public repository, **When** a visitor or a non-agent repository member looks for a request by direct link, search, API, project board, milestone, activity or reference, **Then** they learn nothing of its title, content or people.
5. **Given** a team granted only the Service Desk permission on a private repository, **When** a member signs in, **Then** they can work the desk but cannot see code, pull requests, ordinary issues or other repositories.

---

### User Story 3 - An agent escalates a bug to engineering (Priority: P2)

An agent without access to the firmware repository sends a bug there. Engineers discuss it as usual, and the agent follows progress on the request.

**Why this priority**: This is the main advantage over a separate helpdesk, but it requires stories 1 and 2.

**Independent Test**: As an agent with no access to a private repository of the same owner, escalate a request, comment on and close the new issue as an engineer, and check what the agent sees and still cannot see.

**Acceptance Scenarios**:

1. **Given** an owner who allowed escalation, **When** an agent picks a target repository, reviews the title and summary and confirms, **Then** an issue is opened there and the request shows its reference, title and state.
2. **Given** an escalated issue, **When** an engineer comments on or closes it, **Then** an internal note naming the engineer appears on the request.
3. **Given** the agent has no access to the target repository, **When** they follow the reference, **Then** access is refused as before; escalation grants no access.
4. **Given** the owner has not allowed escalation for this desk, **When** a repository admin or agent tries to escalate, **Then** it is refused and no repository names are disclosed.
5. **Given** a public target repository, **When** an agent escalates, **Then** they are warned that title and summary will be public and must confirm; no customer contact details are included.
6. **Given** a customer's message contains `/escalate`, `/close` or another quick action, **When** it is received or quoted in an agent's reply, **Then** no action runs.

---

### User Story 4 - A customer follows requests in the portal (Priority: P2)

A customer enters their email address, follows the emailed sign-in link, and sees and answers all their requests.

**Why this priority**: Gives customers an overview without an account, though email already covers the essential exchange.

**Independent Test**: Request a link for an address that is reporter on one request and CC on another, on different desks, and check that exactly those two are listed and can be answered.

**Acceptance Scenarios**:

1. **Given** an address with requests, **When** its owner uses a sign-in link, **Then** they see every request where the address is a participant, with public messages and attachments only, and can reply and upload files.
2. **Given** any address, known or unknown, **When** it is entered, **Then** the page shows the same response.
3. **Given** a sign-in link that was already used or has expired, **When** it is opened, **Then** access is refused and a new link is offered.
4. **Given** a portal session, **When** the visitor opens any other part of Gitea or another person's request, **Then** they have no more access than an anonymous visitor.
5. **Given** a participant was removed from a request, **When** they return to an open portal session, **Then** that request is no longer accessible.

---

### User Story 5 - A visitor uses the web form (Priority: P2)

A visitor opens the form linked from a project's website and submits a request with a screenshot.

**Why this priority**: A second entry point for people who do not want to write an email, and the only one on instances without incoming mail.

**Independent Test**: Enable the form, submit it while signed out, and check the request, attachments and confirmation email.

**Acceptance Scenarios**:

1. **Given** the form is enabled, **When** a visitor submits name, email, subject, description and files, **Then** a request is created and a confirmation is sent to that address.
2. **Given** a signed-out visitor enters an address belonging to a Gitea account, **When** they submit, **Then** the request is not authored by that account, and the visitor is not told that the account exists.
3. **Given** the instance uses a captcha, **When** it is not solved, **Then** no request is created and the visitor's input is kept.
4. **Given** the form is disabled, **When** its address is opened, **Then** the visitor sees "not found".

---

### User Story 6 - A registered customer sees requests in their account (Priority: P3)

A customer whose address belongs to a Gitea account finds their requests under My requests.

**Why this priority**: Important to partners such as Quayside, but builds on the customer view from story 4.

**Independent Test**: Send a request from an account's activated address to a desk on a private repository and open My requests as that account.

**Acceptance Scenarios**:

1. **Given** a request whose reporter address is an activated address of an account, **When** that user opens My requests, **Then** the request is listed, even if the message was unverified.
2. **Given** the user has no access to the desk repository, **When** they open the request, **Then** they get the customer view and no access to the repository.
3. **Given** a verified message from that address, **When** the request is created, **Then** it is authored by the account.

---

### User Story 7 - An admin sets up a desk (Priority: P1)

A repository admin enables the desk, chooses agent teams, adjusts the confirmation text and copies the desk address into the mail server's forwarding rule.

**Why this priority**: Nothing works until a desk can be enabled.

**Independent Test**: Enable a desk on an organization repository, choose a team, and check the shown address, permissions and audit log.

**Acceptance Scenarios**:

1. **Given** Service Desk is on for the instance, **When** a repository admin enables it, **Then** settings show the desk address and the desk accepts requests.
2. **Given** the resulting address would be the same as another desk's, **When** the admin enables it, **Then** a distinct address is provided so mail can never reach the wrong desk.
3. **Given** a desk with requests, **When** it is disabled, **Then** intake stops and existing requests and notes stay as restricted as before.

### Edge Cases

**Intake**

- Two owner/repository/number combinations can read the same when joined by hyphens, and long names can exceed the length limit of an email address: see FR-002.
- The public support address (`support@…`) usually appears in `To`. Treating it as a CC participant would send every reply back into the desk in a loop: see FR-010 and FR-013.
- The same message is delivered or processed twice: only one request or comment results.
- Empty subject: the title becomes "(no subject)". Subject over the title limit: it is shortened, and the full subject is kept at the top of the body.
- An email with neither text nor usable attachments is not turned into a request.
- Attachments over the size or count limit or of a disallowed type are skipped; the request is still created, with an internal note listing what was skipped.
- Mail to a disabled, deleted or unknown desk is not processed and does not trigger a reply.

**Threading**

- A removed CC participant writes to an address they saved: see FR-019.
- A reply to a closed request reopens it, whether it came by email or portal.
- A reply to a deleted request is not processed and does not open a new request.

**Images**

- An image URL points to an internal address, redirects to one, never finishes, or returns something that is not an image: it is replaced by an "image unavailable" marker (FR-024).

**Escalation**

- The escalated issue is deleted or moved to another owner: copying stops and the request shows that the target is no longer available.
- An engineer edits or deletes a comment that was copied: the copy is updated or removed.
- The same request is escalated twice: allowed, for different teams; each escalated issue is listed separately.
- The desk repository is transferred to another owner: escalation permission is withdrawn until the new owner grants it.

**Accounts**

- A person is both an agent and a participant of a request: they are treated as an agent in Gitea and as a participant in the portal.
- An account is deactivated or may not sign in: messages from its address are treated as coming from someone without an account.

## Requirements *(mandatory)*

### Functional Requirements

#### Intake

- **FR-001**: Each desk MUST have an email address formed from the instance's incoming-mail address and `desk-<owner>-<repo>`, shown in the desk's settings. Existing per-user reply and unsubscribe addresses MUST keep working unchanged.
- **FR-002**: A desk address MUST identify exactly one desk. Where names would make it ambiguous or longer than email permits, the system MUST provide a distinct, shorter address instead of refusing or guessing.
- **FR-003**: Each new message at a desk address MUST create one request in the desk repository, with the subject as title and the full message text, including forwarded content, as body. Processing the same message again MUST NOT create a duplicate.
- **FR-004**: Attachments MUST follow the instance's existing attachment rules for size, number and type.
- **FR-005**: The sender MUST be taken from the `From` address (web form: the email field) and recorded as reporter, together with whether the sender is verified.
- **FR-006**: A request or message MUST be authored by a Gitea account only if the sender is verified and the address is an activated address of an account that may sign in. In every other case it MUST be authored by the desk bot, with the sender recorded as its source.
- **FR-007**: For email, only a verification result issued by a mail server the operator has configured as trusted, and matching the `From` address, MUST count as verification. Results supplied by the sender MUST be ignored. With no trusted server configured, all email senders are unverified and intake still works.
- **FR-008**: Agents MUST see a clear mark on requests and messages from unverified senders.
- **FR-009**: Being the author or a participant of a request MUST NOT give an account any access to the desk repository beyond the customer view of that request.
- **FR-010**: Other addresses in `To` and `Cc` of a new message MUST become CC participants, except this instance's own desk and reply addresses and the desk's configured public support addresses. At most 20 CC participants are added per message; agents MUST be told when some were left out.
- **FR-011**: The reporter MUST receive a confirmation with the request number and a portal link. CC participants MUST receive it only if the sender is verified. Confirmations MUST NOT repeat content submitted by the sender and MUST NOT contain a link that signs anyone in.
- **FR-012**: Submitted content MUST NOT cause side effects beyond the request itself: no quick actions, no user or team mention notifications, and no cross-reference entries or state changes on other issues.
- **FR-013**: Automatic replies MUST be ignored, and the desk's own automatic messages MUST be marked as automatic, so that two mail systems cannot answer each other endlessly.
- **FR-014**: The system MUST limit requests per sender address and per desk, and confirmations per recipient address (default 5 per hour), so that a desk cannot be flooded or used to send bulk mail to third parties. The limits MUST be configurable by the operator.

#### Threading

- **FR-015**: Every email to participants about a request MUST use that request's reply address as `Reply-To`. The address MUST remain readable (desk and request number, shortened if needed) and MUST contain a part that cannot be guessed. It MUST keep working when saved, forwarded or pasted into a new email, and after the repository is renamed.
- **FR-016**: A message to a valid request reply address MUST be added to that request as a public comment. If the address names a request but its unguessable part is missing or wrong, the message MUST NOT be added to any request or reveal whether the request exists.
- **FR-017**: A message to the plain desk address that refers to an email Gitea sent about a request of that desk MUST be added to that request. Email identifiers used for this MUST NOT be guessable; an unrecognized reference results in a new request.
- **FR-018**: When a threaded message comes from an address that is not a participant, that address MUST be added as CC participant. Other people in its `To` and `Cc` MUST be added only if the sender already was a participant. Every addition MUST be visible to agents on the request, including who caused it.
- **FR-019**: Agents MUST be able to add and remove CC participants. Removal MUST immediately end email delivery and access. From then on, reply addresses and email references issued earlier MUST be accepted only from the request's current participants, and a removed address MUST NOT be able to re-add itself.
- **FR-020**: Threaded messages MUST follow the same authorship rule as new requests (FR-006). Quoted history and signatures MUST be removed as in existing reply-by-email.

#### Email content and images

- **FR-021**: HTML-only messages MUST be converted to formatted text, without active content.
- **FR-022**: Images in a message, embedded or linked, MUST be stored with the request and shown from the stored copy. Viewing a request MUST NOT load third-party content, including when image downloading is off, pending or failed.
- **FR-023**: Image downloads MUST reach only public internet addresses unless the operator has explicitly allowed others through the instance's existing outbound restrictions. This MUST hold for every redirect and for the address actually connected to. Downloads MUST honor the instance proxy settings, and MUST NOT send credentials or cookies.
- **FR-024**: Downloads MUST be limited to 10 seconds per image and, by default, 20 images per message and 5 MB per image, and MUST NOT delay creation of the request. Only content confirmed by inspection to be a common raster image MUST be stored; the type claimed by the remote server MUST NOT be trusted. Otherwise the image MUST be replaced by an "image unavailable" marker.
- **FR-025**: The marker MUST show the original URL as plain text. Agents MUST additionally see a general reason (unreachable, too large, not an image, not allowed). Response content or other details from the remote server MUST NOT be stored or shown.
- **FR-026**: Desk admins MUST be able to turn off downloading of linked images; embedded images are still stored.

#### Agent workspace

- **FR-027**: The Desk tab MUST list open requests with reporter, last activity, assignee and labels, with filters for unassigned, mine, waiting on customer and escalated. "Waiting on customer" means the latest public message was written by an agent.
- **FR-028**: Agents MUST be able to post either a public reply or an internal note. The composer MUST clearly show which is selected and, for a public reply, who will receive it. An internal note MUST NOT be convertible into a public reply.
- **FR-029**: Reporter and participant names and addresses MUST be shown to agents in a separate request details area, and MUST NOT be written into the request's title or body by the system.
- **FR-030**: Agents MUST be able to use `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` on their own line in a comment. They run after the comment is saved, with that agent's own permissions; a failure MUST be reported to the agent and MUST NOT undo the comment.
- **FR-031**: Quick actions by email MUST be accepted only through the agent's personal reply address, which Gitea already ties to their account, and never on the basis of a `From` address. Only text newly written by the agent counts; quoted text, customer messages, portal and form submissions and copied engineering comments MUST NOT trigger actions.
- **FR-032**: An agent's email reply to a notification MUST be posted as an internal note if the notification was about an internal note, and as a public reply otherwise. The notification MUST state which applies.
- **FR-033**: Quick action lines MUST be removed from what customers see. If nothing else remains, no customer email is sent.
- **FR-034**: Only agents of the desk MUST be assignable to a request.

#### Visibility

- **FR-035**: A request and everything on it MUST be visible only to the desk's agents and, in customer view, to its participants. This applies regardless of whether the repository is public and on every surface, including direct links, issue lists and counts, search, API, project boards, milestones, references and previews, autocompletion, activity and feeds, notifications, exports and attachment links. People without access MUST get the same result as for an issue that does not exist.
- **FR-036**: Internal notes, including their attachments, edits and existence, MUST be visible only to agents, and MUST be absent from the customer view, customer email, webhooks and any API response to a non-agent.
- **FR-037**: An attachment MUST be accessible only to people who can see the message it belongs to; knowing its link is not enough.
- **FR-038**: Requests MUST otherwise behave as issues for agents: labels, milestones, projects, assignees, references and search work on them.
- **FR-039**: Requests MUST remain restricted when the desk or Service Desk is disabled or the repository's visibility changes. Requests MUST NOT be movable to another repository or convertible into ordinary issues.
- **FR-040**: Request events MUST be sent only to webhooks that a repository admin, or the owner or instance admin for wider webhooks, has explicitly subscribed to desk requests. Existing webhooks MUST NOT start receiving them when a desk is enabled. Subscribed webhooks receive created, replied and escalated events and the usual issue and comment events, without contact details or internal notes.
- **FR-041**: Requests and their comments MUST NOT trigger Actions workflows.

#### Permissions and administration

- **FR-042**: Service Desk MUST be off by default for the instance, and each desk off until a repository admin enables it.
- **FR-043**: Desk admins MUST be able to configure agent teams, confirmation text, public support addresses, the web form and image downloading.
- **FR-044**: A new Service Desk repository permission MUST exist. Granting only this permission MUST give access to the desk and its requests, and not to code, pull requests, ordinary issues or other repositories.
- **FR-045**: Choosing agent teams MUST grant or withdraw that permission, so there is one source of truth, and MUST require the same authority as changing the repository's team access today.
- **FR-046**: Agents are people with write permission for Service Desk or for issues in the desk repository. Losing the permission MUST end access immediately.
- **FR-047**: The desk bot MUST be a dedicated account that cannot sign in or hold access credentials. It MUST NOT be a member of any team, including Owners, or hold standing access to other repositories. If the name `<owner>-desk` is taken, a different name MUST be used; an existing account MUST never be taken over.
- **FR-048**: The audit log MUST record: desk enabled or disabled, agent teams changed, web form switched, escalation permission changed, each escalation with agent and target, and participants removed.
- **FR-049**: The API MUST offer listing requests, listing, adding and removing participants, escalating, and reading and changing desk settings, under the same rules as the web interface and the existing token scopes.
- **FR-050**: Repository admins MUST be able to permanently delete a request, including contact details, internal notes, attachments and copied content held by the desk.

#### Escalation

- **FR-051**: Escalation MUST be unavailable until an owner of the organization (or the owning user) allows it for the desk. The owner chooses between all repositories, including future ones, and a selected list. Being admin of the desk repository MUST NOT be sufficient. The owner MUST be told that agents will see the names of these repositories and later comments on escalated issues.
- **FR-052**: Agents MUST be able to escalate to any repository in that scope that has issues enabled and is not archived, without having access to it. Repositories outside the scope MUST be refused in the same way as nonexistent ones.
- **FR-053**: Escalation MUST open an issue with the title, the agent's summary, the request's labels (created if missing) and a link back. The agent MUST be able to edit title and summary first. With the quick action, the rest of the comment is the summary. Customer messages, contact details and attachments MUST NOT be copied automatically.
- **FR-054**: If the target repository is public, the agent MUST explicitly confirm that title, summary and labels will be public. The quick action MUST NOT escalate to a public repository; it MUST direct the agent to the dialog.
- **FR-055**: Each escalation MUST be checked against the agent's current permission and the owner's current scope, and MUST be limited to creating that issue and its labels. The new issue MUST name the agent who escalated it.
- **FR-056**: The request MUST show the reference, title and state of each escalated issue to agents.
- **FR-057**: New comments on an escalated issue, and its closing and reopening, MUST appear on the request as internal notes naming their author. Attachments are mentioned, not copied. The request MUST NOT expose anything else from the target repository.
- **FR-058**: The escalated issue MUST visibly state that comments on it are shared with the agents of the named desk.
- **FR-059**: Copying MUST stop when the owner withdraws the target from the scope, the issue leaves the owner's repositories, or the desk is disabled.
- **FR-060**: The link back MUST NOT reveal the request's title or content to people who cannot see the request.

#### Portal and My requests

- **FR-061**: The portal MUST accept an email address and send it a sign-in link valid for 7 days by default, configurable by the operator. The response MUST be the same whether or not the address is known, and email is sent only to addresses that participate in a request.
- **FR-062**: A sign-in link MUST be unguessable, stored only in a form from which it cannot be recovered, usable once, and used up only when the visitor confirms sign-in, so that automated link scanners do not consume it.
- **FR-063**: Sign-in link requests MUST be limited per address (default 5 per hour) and per client (default 20 per hour).
- **FR-064**: A portal session MUST last at most 24 hours, offer sign-out, and give access only to the customer view of requests on which its address currently is a participant, across all desks. It MUST NOT sign the visitor in to a Gitea account.
- **FR-065**: Participants MUST be able to reply and upload attachments from the customer view. They MUST NOT be able to change title, labels, assignee or state directly.
- **FR-066**: Signed-in users MUST find under My requests all requests whose reporter address is one of their activated addresses, and open them in customer view.
- **FR-067**: Agents MUST be able to see the other requests of the same reporter in their desk, matched by address and, for registered reporters, by all activated addresses of the account.

#### Web form

- **FR-068**: When enabled, the form MUST accept name, email, subject, description and attachments, and create a request under the same rules as email. When disabled, it MUST appear not to exist.
- **FR-069**: Entering an address MUST NOT count as verification. Only a signed-in user using one of their activated addresses is verified. The form MUST NOT reveal whether an address belongs to an account.
- **FR-070**: The form MUST use the instance's captcha settings and MUST be limited per client (default 10 submissions per hour) even when no captcha is configured. Files from abandoned submissions MUST be removed.
- **FR-071**: The form and portal MUST work for signed-out visitors, also when the repository is private or the instance requires sign-in, and MUST reveal nothing about the repository except the desk's name.

#### Notifications

- **FR-072**: Participants MUST be emailed on public replies and when a request is closed or reopened. A public-reply email MUST quote the previous public message, and never an internal note.
- **FR-073**: Agents who watch the desk repository, are assigned or take part in a request MUST be notified through Gitea's normal notifications. Watchers who are not agents MUST NOT be notified about requests.
- **FR-074**: Registered participants who are not agents MUST receive only the customer emails, and each person at most one email per event.
- **FR-075**: Customer emails MUST show the desk's name as sender. Links to attachments MUST lead to the customer view.
- **FR-076**: A public reply to a closed request by a participant MUST reopen it and count as "reopened by customer".

#### Metrics and logging

- **FR-077**: Agents and desk admins MUST be able to see, per desk: requests created by source, median time to first public reply, requests escalated, and requests reopened by customers.
- **FR-078**: Intake MUST be traceable at debug log level with desk, request number, sender address and number of attachments and images. Logs MUST NOT contain sign-in links, the unguessable part of reply addresses, or message content.

### Key Entities

- **Desk**: one per repository; enabled state, address, public support addresses, confirmation text, web form and image settings, and the escalation scope granted by the owner.
- **Request**: an issue marked as received through a desk; reporter name and address, linked account if any, whether the sender was verified, and source (email or web).
- **Participant**: an address on a request; role (reporter or CC), how it was added and by whom, and whether it was removed.
- **Message**: a comment on a request; public or internal, with author, sender verification and attachments.
- **Reply address**: the unguessable address that leads to one request; replaced when a participant is removed.
- **Escalation**: links a request to an issue in another repository of the same owner; who escalated and when.
- **Portal sign-in link and session**: temporary proof that a visitor controls an address.
- **Desk bot**: account that authors messages without a verified account and escalated issues.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of emails appear in the desk queue within 2 minutes of reaching the instance's mailbox, regardless of images they link to.
- **SC-002**: A repository admin can enable a desk and receive a first test request in under 15 minutes using the admin guide, on an instance with incoming mail already set up.
- **SC-003**: At least 99% of customer replies in a test set covering common mail clients (including Outlook, Gmail and Apple Mail), forwarded threads and added colleagues land on the right request; none land on a wrong one.
- **SC-004**: An agent without access to the target repository can escalate a request in under 30 seconds, and engineering updates appear on the request within 1 minute.
- **SC-005**: In a test covering every surface listed in FR-035 and FR-036, on a public and a private repository, no customer data is visible to non-agents and no internal note to participants.
- **SC-006**: In a test with forged senders, guessed reply addresses and quick actions in customer text, no message is attributed to an account, added to an existing request or able to trigger an action.
- **SC-007**: In a test with links to internal addresses, directly and through redirects, no connection to an address the operator has not allowed is made.
- **SC-008**: 90% of beta customers who request a portal link reach their request list on the first attempt.
- **SC-009**: 25% of surveyed administrators who run a separate helpdesk pilot Service Desk within two releases, and Halvard and Quayside leave their current helpdesk by June 2027.

## Assumptions

### Deviations from the PRD

These replace parts of the PRD's proposed design. **They need confirmation from the product and engineering leads before planning is finalized.**

| PRD | This specification | Reason |
|---|---|---|
| FR-3, FR-9, FR-17: a matching address is enough to post as a Gitea account | Only verified senders post as an account (FR-006, FR-007, FR-069). My requests still lists every request from the address | `From` and form fields can be filled in by anyone, so any user could be impersonated |
| FR-6: reply address `desk-<owner>-<repo>-<index>`; §7.6: existing message identifiers | Both get an unguessable part (FR-015, FR-017) | They are predictable. With FR-8, a stranger could guess one, join the request and read it in the portal |
| FR-12: quick actions from any agent email reply | Only through the agent's personal reply address (FR-031) | A forged `From` could otherwise close or escalate requests |
| §7.2: shared HTTP client; failed downloads store the first 2 KB of the response; the response's type is kept | Outbound restrictions apply, no response content is stored, type is inspected (FR-023 to FR-025) | The shared client does not restrict destinations. An email could make the server read internal services and return the result |
| §7.3: bot joins the Owners team | Bot has no team; escalation is a narrow action within a scope the owner allows (FR-047, FR-051, FR-055) | It would give one repository's desk full control of the organization. "All repositories, including future ones" stays available as a scope |
| §10: any desk may escalate to any repository of the owner | The owner must allow it once per desk (FR-051) | A repository admin could otherwise use a desk to list and read discussions in private repositories |
| §7.5: only the Issues list hides requests; everything else treats them as issues | Restricted on every surface (FR-035 to FR-037) | On public repositories (OpenCairn) customer data would be public, contradicting goal G3 |
| §7.5: `From`/`Cc` header block in the body | Shown to agents in request details (FR-029) | The body is copied into search, email, webhooks and references |
| §9: existing webhooks receive desk requests | Explicit subscription (FR-040) | Existing chat integrations would start publishing customer content |
| FR-18: quote the previous message | Quote the previous *public* message (FR-072) | The previous message can be an internal note |
| FR-19: all watchers are notified | Only watchers who are agents (FR-073) | Anyone can watch a public repository |
| Flow A: CC participants always get the confirmation | Only if the sender is verified (FR-011) | The desk could be used to send mail to arbitrary people |
| §8: separate list of agent teams | The repository permission is the only source (FR-045) | Two lists can disagree about who has access |

### Decisions on the PRD's open questions

- **Title editing**: agents only. **Sender name**: the desk's name (the repository's name); no override in 1.27. **Automatic closing** of requests waiting on the customer: not in 1.27. **Tab name**: "Desk", pending the design team's preference test.

### Other decisions

- Portal links keep the PRD's 7-day validity because they are single-use and sent only to the address they open; operators can shorten it.
- Anyone holding a request's reply address was given the thread, so they may join it (PRD FR-8) and then see all its public messages. Agents see each addition and can remove people.
- Agents see comments from private escalated issues by design (PRD Flow D). Owner consent and the notice on the issue make this explicit.
- Per-request CC limits, rate limits and the portal session length are initial defaults to be reviewed during the beta.
- Attachment retention and general deletion follow existing repository rules; no automatic expiry of requests is added.
- Renaming a repository changes its desk address; settings remind the admin to update forwarding. Request reply addresses keep working.

### Dependencies

- Email intake needs the instance's incoming mail to be configured; the confirmation, replies and portal links need outgoing mail. The web form does not need incoming mail.
- Attributing email to accounts needs a receiving mail server that checks sender authenticity and records the result. The admin guide "Setting up Service Desk" must cover this, `support@` forwarding, and the operator's responsibility for restricting destinations when an outbound proxy is used.
- Desks owned by a user rather than an organization have no teams; their agents are collaborators with write access to issues.

### Out of scope for 1.27

- SLA timers, business hours, time-based escalation; chat, phone and social channels; satisfaction surveys and further dashboards; custom email domains per desk; automatic or AI-assisted triage.
- Sending replies from engineering issues directly to customers.
