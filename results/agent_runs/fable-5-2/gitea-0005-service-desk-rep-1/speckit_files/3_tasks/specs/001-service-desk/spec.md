# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD approved for build, target release Gitea 1.27). PRD requirement numbers are cited as *PRD FR-n*, PRD goals as *G1*–*G6*.

## Overview

Service Desk lets a repository accept requests from people who have no Gitea account. Customers write to a support address or fill in a web form; each message becomes a request in a desk repository. Support staff (agents) answer from Gitea, customers receive answers by email and can follow their requests in a lightweight portal, and agents can escalate a request to the engineering repository that owns the code without having access to that repository.

Two properties of the feature are treated as hard constraints throughout this specification because the PRD states them as goals: customer contact details and request content stay with the customer and the desk's agents (G3), and internal notes never reach customers (G4). Where a mechanism described in the PRD would break one of these goals, or would let an unauthenticated email act with a Gitea account's rights, this specification keeps the PRD's intent and changes the mechanism. Every such change is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer opens a request by email (Priority: P1)

A customer without a Gitea account writes to a company's support address. The company's mail server forwards the message to the desk address of a desk repository. Gitea creates a request, acknowledges it by email, and includes the colleagues the customer copied.

**Why this priority**: Email intake is the reason the feature exists (G1). Nothing else can be used or demonstrated without requests arriving.

**Independent Test**: Enable a desk on a repository, send an email to its desk address from an address with no Gitea account, and confirm that a request appears for agents and that the sender receives an acknowledgment they can reply to.

**Acceptance Scenarios**:

1. **Given** a repository with the desk enabled, **When** a message arrives at its desk address, **Then** a request is created with the subject as title, the message text as body and the message's attachments, and it is marked as a desk request.
2. **Given** a new request, **When** it is created, **Then** the sender receives an acknowledgment that names the request number, explains that replying adds information, and links to the portal sign-in page.
3. **Given** a message that copies two colleagues on `Cc`, **When** the request is created, **Then** both colleagues are CC participants and receive the acknowledgment.
4. **Given** a message whose recipients include the company's public support alias and the desk address itself, **When** the request is created, **Then** neither address becomes a participant.
5. **Given** an HTML-only message with inline images, **When** the request is created, **Then** the body is readable formatted text and the inline images are shown from copies stored with the request.
6. **Given** a message marked as an automatic reply, **When** it arrives, **Then** no request, comment or acknowledgment is produced.
7. **Given** a repository without an enabled desk, **When** a message arrives at what would be its desk address, **Then** nothing is created and no email is sent in response.

---

### User Story 2 - An agent works the queue (Priority: P1)

A support agent opens the **Desk** tab of the desk repository, picks a request, assigns it, discusses it with colleagues in internal notes and answers the customer with a public reply.

**Why this priority**: Without the agent workspace, incoming requests cannot be answered; together with Story 1 it forms the smallest useful product.

**Independent Test**: With one request in the queue, an agent assigns it, posts an internal note and a public reply; the customer's mailbox receives only the public reply, and a signed-in user who is not an agent can find neither the request nor the note anywhere in Gitea.

**Acceptance Scenarios**:

1. **Given** open requests, **When** an agent opens the Desk tab, **Then** each request shows reporter, last activity, assignee and labels, and the queue can be filtered by unassigned, assigned to me, waiting on customer and escalated.
2. **Given** a request, **When** an agent posts a public reply, **Then** the reporter and every CC participant receive it by email, sent under the desk's name.
3. **Given** a request, **When** an agent posts an internal note, **Then** no email is sent to the reporter or CC participants and the note is visible only to the desk's agents.
4. **Given** a public reply that follows an internal note, **When** the email to the customer is built, **Then** the quoted context below the reply is the previous public message, not the internal note.
5. **Given** an agent's comment with `/close`, `/label billing` or `/assign @kwabena` on separate lines, **When** the comment is saved, **Then** the actions are applied, limited to what that agent may do in the web interface, and the action lines are not sent to the customer.
6. **Given** a user who can read issues in the desk repository but is not an agent, **When** they browse, search, follow a reference or use the API, **Then** they see no desk request content, no customer contact details and no internal notes.
7. **Given** an agent who watches the desk repository, **When** a request is created or a customer replies, **Then** the agent is notified through Gitea's normal notifications; watchers who are not agents are not notified.

---

### User Story 3 - A desk admin sets up a desk (Priority: P1)

A repository admin enables Service Desk for a repository, chooses which teams are agents, edits the acknowledgment text, and decides whether the web form is available.

**Why this priority**: A desk must be enabled and staffed before Stories 1 and 2 can happen.

**Independent Test**: As a repository admin, enable the desk, grant a team only the Service Desk permission on the repository, and confirm that team members can work requests but can open no code, pull requests or other repositories.

**Acceptance Scenarios**:

1. **Given** an instance where Service Desk is switched on by the operator, **When** a repository admin enables the desk in repository settings, **Then** the repository's desk address is displayed and starts accepting messages.
2. **Given** a team that holds only the Service Desk permission on the desk repository, **When** a member signs in, **Then** they can see and work the Desk tab and cannot see code, pull requests, or anything in other repositories.
3. **Given** an instance where Service Desk is switched off, **When** any user opens repository settings, **Then** the desk cannot be enabled and no desk address accepts mail.
4. **Given** a desk admin changes whether the desk is enabled, which teams are agents, whether the web form is on, or which repositories are escalation targets, **When** the change is saved, **Then** it is recorded in the audit log.

---

### User Story 4 - Customers and their colleagues continue the conversation by email (Priority: P2)

The customer replies from their mail client. A colleague who was forwarded the thread replies too and is kept in the loop from then on.

**Why this priority**: A request that cannot be continued by email is of little use, and threads that survive forwarding are a named design-partner need. It builds directly on Stories 1 and 2.

**Independent Test**: Reply to a public-reply email from the reporter's address and from a second, previously unknown address that was forwarded the email; both replies appear on the same request and the second address receives the next public reply.

**Acceptance Scenarios**:

1. **Given** a request, **When** the reporter replies to any email Gitea sent about it, **Then** the reply is appended to that request as a public comment and agents are notified.
2. **Given** a colleague who was forwarded a desk email, **When** they reply to it, **Then** their message is appended to the request, they become a CC participant, agents see on the request that a new participant joined, and they receive later public replies.
3. **Given** a participant who writes a new email to the plain desk address quoting an earlier desk email, **When** it arrives, **Then** it is threaded into the existing request instead of opening a new one.
4. **Given** someone who is not a participant and was never sent a desk email for request #412, **When** they write to any address or use any message headers they can construct from public information, **Then** they are not added to #412, cannot post to it and learn nothing about it.
5. **Given** a closed request, **When** a participant replies, **Then** the reply is appended and the request is reopened.
6. **Given** a customer message containing lines such as `/close`, user mentions, issue references or closing keywords, **When** it is stored, **Then** these are kept as plain text and trigger no action, notification or cross-reference.
7. **Given** a request, **When** it is closed or reopened by an agent, **Then** the reporter and CC participants are told by email.

---

### User Story 5 - An agent escalates a request to engineering (Priority: P2)

An agent decides a request is a bug and hands it to the engineering repository that owns the code, although the agent has no access to that repository. The agent then follows engineering's progress from the request.

**Why this priority**: Escalation without code access is the primary ask of the largest design partner (G5), but the desk already delivers value without it.

**Independent Test**: As an agent with only the Service Desk permission, escalate a request to a private repository configured as an escalation target; an issue appears there, engineers' comments show up on the request as internal notes, and the agent still cannot open the engineering repository.

**Acceptance Scenarios**:

1. **Given** a desk whose escalation targets include `halvard/firmware-ota`, **When** an agent chooses **Escalate**, picks that repository, writes a summary and confirms, **Then** an issue is opened there with the request title (editable before confirming), the summary, the request's labels and a link back to the request.
2. **Given** an escalated request, **When** an agent views it, **Then** it shows the escalated issue's reference, title and current state.
3. **Given** an escalated issue, **When** an engineer comments on it or closes it, **Then** the comment or state change appears on the request as an internal note naming the engineer, and nothing is sent to the customer.
4. **Given** an agent's comment containing `/escalate halvard/firmware-ota` on its own line, **When** it is saved, **Then** the request is escalated as in scenario 1 with the rest of the comment as summary.
5. **Given** a repository that is not an escalation target of the desk, **When** an agent tries to escalate to it by any means, **Then** the escalation is refused with a message that does not reveal whether the repository exists.
6. **Given** an engineer without agent access, **When** they follow the back-link on the escalated issue, **Then** they see that it leads to a desk request they cannot open; no customer name, address or message content is shown to them.
7. **Given** an escalated issue, **When** an engineer views it, **Then** it is visibly marked as linked to a desk request and states that comments on it are shared with that desk's agents.

---

### User Story 6 - A customer follows requests in the portal (Priority: P2)

A customer opens the portal, proves ownership of their email address through a sign-in link, and sees all requests they are part of, across every desk of the instance.

**Why this priority**: The portal completes G1 ("follow it by email and in the portal") but customers can already be served by email alone.

**Independent Test**: Request a sign-in link for an address that is reporter on one request and CC participant on another in a different desk; after signing in, exactly those two requests are listed with public replies and attachments, and a reply posted from the portal reaches the agents.

**Acceptance Scenarios**:

1. **Given** the portal sign-in page, **When** a visitor enters any email address, **Then** the page shows the same confirmation whether or not that address has requests, and a sign-in link is emailed only to that address.
2. **Given** a sign-in link, **When** it is used within 7 days, **Then** a portal session starts for that address; **When** it is used again or after it expired, **Then** it is refused.
3. **Given** a portal session, **When** the visitor opens the list, **Then** it shows every request on which the address is reporter or CC participant and no others.
4. **Given** a request in the portal, **When** the visitor views it, **Then** they see the original message, public replies and the attachments of those messages, and never internal notes, attachments of internal notes, escalation details or agents' email addresses.
5. **Given** a request in the portal, **When** the visitor posts a reply with an attachment, **Then** it is appended as a public comment from that address under the same limits as email attachments.
6. **Given** a portal session, **When** the visitor tries the address of a request they are not part of, or any other Gitea page, **Then** they get the same "not found" answer as for a request that does not exist and no Gitea account rights.

---

### User Story 7 - A visitor opens a request through the web form (Priority: P3)

A project links its desk's web form from its website. A visitor enters name, email, subject, description and attachments and submits.

**Why this priority**: A second intake channel that reuses everything from Story 1; valuable for public projects but not needed for the first usable release.

**Independent Test**: Enable the web form, submit it as an anonymous visitor, and confirm the request is indistinguishable in the queue from an emailed one except for its source.

**Acceptance Scenarios**:

1. **Given** a desk with the web form enabled, **When** a visitor submits valid input, **Then** a request is created and acknowledged as for an email from that address, with source "web".
2. **Given** a desk with the web form disabled, **When** anyone opens the form address, **Then** it is not available.
3. **Given** an instance with a captcha configured, **When** the form is shown, **Then** the captcha must be solved to submit.
4. **Given** repeated submissions from one origin or naming one email address, **When** the configured limit is exceeded, **Then** further submissions are refused for a period.

---

### User Story 8 - A customer with a Gitea account sees their requests in their account (Priority: P3)

A customer's IT contact already has a Gitea account on the vendor's instance. Requests sent from their address appear under **My requests** on their dashboard, and agents see one history for that person.

**Why this priority**: Requested by one design partner (G6); the portal already serves these customers.

**Independent Test**: Send a request from an address that is a verified address of an existing account; sign in as that account and find the request under My requests with the same content the portal would show.

**Acceptance Scenarios**:

1. **Given** an account with a verified email address, **When** a request is created from that address, **Then** it is linked to the account, appears under the account's **My requests**, and agents see the account next to the reporter.
2. **Given** a registered reporter viewing one of their requests, **When** they open it, **Then** they see what the portal shows — public messages only — and can reply.
3. **Given** an email that merely claims an account's address in its `From` header, **When** it is processed, **Then** it is handled as a customer message from that address and is never performed with the account's rights: it cannot act as an agent, run quick actions, or reach anything the portal would not show to that address.
4. **Given** an account whose email address has not been proven to belong to its holder, **When** the holder opens My requests, **Then** requests for that address are not shown until the address is confirmed through an emailed link.

---

### Edge Cases

- **Mail loops**: The company's support alias forwards to the desk, so an alias left as a participant would send every reply back into the desk. Desk admins list the desk's alias addresses; these, the instance's own sending and incoming addresses, and messages Gitea itself sent are never turned into participants, requests or comments.
- **Ambiguous addresses**: Owner and repository names may contain hyphens and digits, so `desk-halvard-support-412` could name request 412 of `halvard/support` or a repository `halvard/support-412`. An address must resolve to exactly one desk or request; a message is never delivered to a desk other than the one it was addressed to.
- **Renames and transfers**: After a desk repository or its owner is renamed, addresses already sitting in customers' mailboxes keep reaching the same request. After a transfer to another owner, existing escalation links stay readable but new escalations follow the new owner's targets.
- **Spoofed senders and backscatter**: The sender address of an email is unproven. An acknowledgment may therefore reach someone who never wrote; it carries no message content from the request and intake is rate limited, so the desk cannot be used to deliver chosen text to third parties or to flood an address.
- **Many recipients**: A message copying dozens of addresses adds participants only up to the per-request cap; the rest are listed for agents but not mailed.
- **Remote images that cannot be fetched**: The body shows a neutral "image unavailable" marker with the original address as text. Nothing from the failed response is stored.
- **Remote image addresses pointing at internal systems**: Not fetched; handled as "image unavailable".
- **Oversized or disallowed attachments**: Handled as today for reply-by-email attachments; the request is still created and agents see which files were dropped.
- **Desk disabled later**: Existing requests remain visible to agents, the portal and My requests; new messages to its addresses are dropped without a response and logged.
- **Participant removed**: An agent removes a participant; later messages from that address to the request's reply address are held for agents to review and the address is not re-added automatically.
- **Escalated issue deleted or moved**: The request shows the escalation as no longer available; nothing else changes.
- **Agent replies to a notification email**: A reply to the notification of an internal note is stored as an internal note; a reply to the notification of a public message is stored as a public reply.

## Requirements *(mandatory)*

### Functional Requirements

#### Desk setup and roles

- **FR-001**: Instance operators MUST be able to switch Service Desk on or off for the whole instance; it is off by default. Email intake additionally requires the instance's incoming-mail feature; the web form and portal work without it.
- **FR-002**: Repository admins MUST be able to enable or disable the desk for their repository and to configure agent teams, the acknowledgment text, the web form, remote-image downloading (on by default), the desk's alias addresses and its escalation targets.
- **FR-003**: The system MUST provide a repository permission **Service Desk**. A team with write on this permission is an agent team of that repository's desk. Holding only this permission MUST NOT give access to code, pull requests, ordinary issues or any other repository.
- **FR-004**: Desk agents are the members of the desk's agent teams and anyone who may write issues in the desk repository. Desk admins are the repository's admins.
- **FR-005**: The acknowledgment text MUST be plain text with a fixed set of placeholders (request number, desk name, portal sign-in address). It MUST NOT be able to include the request's message content or run arbitrary template logic.
- **FR-006**: Enabling or disabling a desk, changing agent teams, toggling the web form and changing escalation targets MUST be recorded as audit events.

#### Intake

- **FR-007** *(PRD FR-1)*: Each desk repository MUST have one desk address derived from the instance's incoming-mail address pattern and the repository's owner and name. Existing per-user reply and unsubscribe addresses MUST keep working unchanged.
- **FR-008** *(PRD FR-2)*: A message received at a desk address MUST create a request in that repository with the subject as title, the message text as body and its attachments, subject to the existing attachment limits, and mark it as a desk request with source "email".
- **FR-009** *(PRD FR-3)*: The reporter of a request is the address in the message's `From` header (web form: the email field), recorded together with the display name. Requests from email and web form MUST be shown as written by the reporter "via the desk" and attributed to the desk's automated identity, not to any Gitea account.
- **FR-010** *(PRD FR-3, FR-9)*: When the reporter or a participant address is a verified address of a Gitea account, the request MUST be linked to that account for **My requests** and for the agents' view of the person's history. The link MUST NOT make the message count as an action of that account.
- **FR-011** *(PRD FR-4)*: HTML-only messages MUST be converted to formatted text. Inline images MUST be stored with the request and shown from the stored copies. Requests MUST render without the agent's browser loading anything from third-party servers.
- **FR-012** *(PRD FR-4)*: When remote-image downloading is on for the desk, images referenced by web address MUST be fetched once at intake and stored with the request, limited to 20 images per message, 5 MB per image and 10 seconds per download (operator-configurable). Fetching MUST:
  - only use web (`http`/`https`) addresses and obey the instance's outbound-request restrictions, including after redirects, so that addresses inside the operator's network are never contacted;
  - store a file only when its content is verified to be an image of an allowed type, judged by the content and not by what the remote server declares;
  - never store, show or log any part of a response that was not stored as an image;
  - replace every image that was not stored with a neutral "image unavailable" marker that carries the original address as text and no detail about why the download failed.
- **FR-013**: Stored images and attachments from customers MUST be served so that they cannot run as active content in an agent's or customer's browser.
- **FR-014** *(PRD FR-5)*: Addresses in `To` and `Cc` MUST become CC participants, except the desk's own addresses, the desk's configured alias addresses and the instance's own mail addresses. At most 10 participants are added to a request automatically; further addresses are listed for agents, who can add them.
- **FR-015**: Customer-supplied text (subject, body, names) MUST be treated as untrusted: mentions, issue references, closing keywords and quick-action lines in it MUST NOT notify anyone, create cross-references, change state or run actions.
- **FR-016**: Automatic replies and messages that Gitea itself sent MUST be dropped at intake. Every email the desk sends MUST be marked as automatically generated so other systems do not answer it.
- **FR-017**: Intake by email and web form MUST be rate limited per sender address, per desk and, for the web form, per origin, with operator-configurable limits.

#### Threading

- **FR-018** *(PRD FR-6)*: Every email sent to reporters and CC participants about a request MUST use that request's reply address as `Reply-To`. The reply address is stable for the life of the request, is not bound to a Gitea account, and can be saved, forwarded and pasted into new emails. It MUST contain a component that cannot be guessed or derived from the desk's name and the request number.
- **FR-019** *(PRD FR-7)*: A message received at a request's reply address MUST be appended to that request as a public comment.
- **FR-020** *(PRD FR-7)*: A message received at the plain desk address that refers, through its reply headers, to an email Gitea sent for a request MUST be threaded into that request when the sender is already a participant of it. Otherwise it MUST open a new request.
- **FR-021** *(PRD FR-8)*: When a message arrives at a request's reply address from an address that is not yet a participant, that address MUST be added as a CC participant, subject to the cap in FR-014, and the addition MUST be visible to agents on the request.
- **FR-022**: Agents MUST be able to add and remove participants. A removed address MUST NOT be re-added automatically.
- **FR-023**: A participant's reply to a closed request MUST reopen it.
- **FR-024**: Messages from customers MUST never be stored as internal notes or as agent replies, whatever address they claim to come from.

#### Agent workspace

- **FR-025** *(PRD FR-10)*: The **Desk** tab of a desk repository MUST show the queue of open requests with reporter, last activity, assignee and labels, and filters for unassigned, assigned to me, waiting on customer (the latest public message is from an agent) and escalated.
- **FR-026** *(PRD FR-11)*: Agents MUST be able to post a public reply or an internal note. The composer MUST make the choice explicit and the two kinds MUST look clearly different before and after posting.
- **FR-027** *(PRD FR-12)*: Quick actions `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>`, each on its own line, MUST be applied after an agent's comment is saved, with exactly the rights that agent has in the web interface. Quick-action lines MUST be removed from what customers receive.
- **FR-028** *(PRD FR-12)*: Quick actions MUST run only for comments whose author is a signed-in agent or an agent replying by email through Gitea's existing account-bound reply addresses. A message that is identified only by its `From` header MUST NOT run quick actions.
- **FR-029**: An agent's email reply to a notification MUST become an internal note when the notification was about an internal note, and a public reply when it was about a public message.
- **FR-030**: Requests are issues of the desk repository (G2): agents MUST be able to use labels, milestones, projects, assignees, references and search on them like on other issues.

#### Confidentiality

- **FR-031** *(G3)*: A desk request — its existence, title, body, comments, attachments, participants and reporter details — MUST be accessible only to the desk's agents, and its public part to its reporter and CC participants. This MUST hold on every surface, including issue lists, direct links, references and their previews from other issues, search, dashboards, activity feeds, project boards, notifications, the API, exports and attachment downloads.
- **FR-032** *(G3)*: Reporter and participant names and addresses MUST be shown as request details to agents and MUST NOT be written into text that is shown to anyone else.
- **FR-033** *(G4)*: Internal notes and their attachments MUST be visible only to the desk's agents, in the web interface and API. They MUST NOT appear in any email, quoted context, portal page, My requests page or other output that reaches a reporter or CC participant.
- **FR-034**: Customers MUST NOT be shown agents' email addresses. Emails to customers are sent under the desk's name from the instance's sending address.
- **FR-035**: The existence or non-existence of requests, participants and repositories MUST NOT be distinguishable by people who are not entitled to see them, in the portal, the web form, escalation and error messages.

#### Escalation

- **FR-036** *(PRD FR-13)*: Each desk MUST have a list of escalation targets among the repositories of the desk repository's owner. A repository can be added as a target only by someone who administers that repository; an organization owner can instead allow all repositories of the organization, including future ones. Agents can escalate to these targets without holding any access to them.
- **FR-037** *(PRD FR-13)*: Escalation MUST open an issue in the chosen target with the request title (editable by the agent before confirming), the agent's summary, the request's labels (created in the target when missing) and a link back to the request. Customer contact details and attachments MUST NOT be copied.
- **FR-038**: The automated identity that performs escalation MUST be created by the system, MUST NOT be able to sign in, and MUST be limited to creating and tracking escalated issues and their labels in the desk's escalation targets. It MUST NOT be given organization ownership or any other standing access, and an existing account MUST never be adopted as this identity.
- **FR-039** *(PRD FR-14)*: A request MUST show each escalated issue's reference, title and state to agents. New comments on the escalated issue and its closing or reopening MUST be added to the request as internal notes that name the engineer.
- **FR-040**: An escalated issue MUST show its participants that it is linked to a desk request and that its comments are shared with that desk's agents. The back-link MUST reveal nothing about the request to people who are not agents of the desk.

#### Portal and My requests

- **FR-041** *(PRD FR-15)*: The portal MUST accept an email address and send a sign-in link to it. The response MUST be identical whether or not the address is known. Link requests MUST be rate limited per address and per origin.
- **FR-042** *(PRD FR-15)*: A sign-in link MUST be valid for 7 days (operator-configurable), usable once, and consumed only by a deliberate confirmation step, so that automated link scanners do not use it up.
- **FR-043** *(PRD FR-15)*: A portal session MUST show every request on which the address is reporter or CC participant, across all desks of the instance, with public messages and their attachments, and MUST allow replying and uploading attachments under the existing limits.
- **FR-044**: A portal session MUST grant nothing beyond FR-043: it is not a Gitea account session and gives no access to any repository, page or API.
- **FR-045**: Emails sent by the desk MUST NOT contain links that sign the recipient in; they link to the portal sign-in page.
- **FR-046** *(PRD FR-16)*: A signed-in user MUST see, under **My requests** on their dashboard, the requests on which one of their verified email addresses is reporter or CC participant, with the same content and abilities as the portal.
- **FR-047**: For My requests, an address counts as verified only when the instance has proof that the account holder receives mail at it. On instances that do not confirm email addresses at registration, the user MUST first confirm the address through an emailed link.

#### Web form

- **FR-048** *(PRD FR-17)*: When enabled by the desk admin, the web form of a desk MUST accept name, email, subject, description and attachments, apply the instance's captcha settings, and create the request as an email from that address would, with source "web".

#### Notifications and integrations

- **FR-049** *(PRD FR-18)*: Reporters and CC participants MUST be emailed on every public reply and when a request is closed or reopened. Each public-reply email MUST quote the previous public message of the thread below the new reply.
- **FR-050** *(PRD FR-19)*: Agents MUST be notified through Gitea's normal notifications. Watchers of the desk repository are notified of new requests and replies only when they are agents of the desk.
- **FR-051**: Agents and desk admins MUST be able to list requests, list and add participants, escalate, and read and change the desk configuration through the API, each under the same rules as in the web interface.
- **FR-052**: A webhook event for desk requests (created, replied, escalated) MUST be available. Desk request content MUST be delivered to a webhook — through this event or through the existing issue and comment events — only when a desk admin has opted that webhook in; internal notes are included only when separately opted in and are marked as internal.

#### Measurement and logging

- **FR-053**: Each desk MUST expose to its agents the counters: requests created by source, median time to first public reply, requests escalated, and requests reopened by customers.
- **FR-054**: Intake MUST be traceable in the instance's debug log per message: desk, request number, sender address, and number of attachments and images. Message content MUST NOT be logged.

### Key Entities *(include if feature involves data)*

- **Desk**: The Service Desk configuration of one repository: enabled state, agent teams, acknowledgment text, web form state, remote-image setting, alias addresses and escalation targets.
- **Request**: An issue of the desk repository marked as a desk request, with reporter name and address, optional linked account, source (email or web) and its unguessable reply address.
- **Participant**: An email address attached to a request as reporter or CC, with an optional linked account and how it was added (at intake, by replying to the thread, or by an agent).
- **Message**: A comment on a request, either public (visible to participants, sent by email) or internal (agents only).
- **Escalation**: The link between a request and the issue opened for it in an engineering repository, with who escalated and when.
- **Portal sign-in link**: A single-use, expiring proof that the holder controls an email address.
- **Desk identity**: The system-created, sign-in-less author of requests from people without a session and of escalated issues.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person without a Gitea account can open a request by email and receives the acknowledgment within 2 minutes of the instance receiving the message.
- **SC-002**: A desk admin can take a repository from "no desk" to "first test request answered" in under 15 minutes using only the admin guide.
- **SC-003**: An agent holding only the Service Desk permission can assign, answer and escalate a request in under 2 minutes without being granted access to any other repository.
- **SC-004**: In acceptance testing, 100% of replies sent from the three most common mail clients (including a forwarded-then-replied thread and a thread with an added colleague) land on the original request.
- **SC-005**: In a review covering every listed surface of FR-031 and FR-033, a non-agent account, a portal session and an anonymous visitor retrieve zero customer contact details, zero request contents of requests they are not part of, and zero internal notes.
- **SC-006**: In testing, no email, web form submission or portal action from an unauthenticated sender results in an action recorded as performed by a Gitea account, and no remote-image address inside the operator's network is contacted.
- **SC-007**: A customer can go from the portal sign-in page to reading their request in under 1 minute after receiving the sign-in email.
- **SC-008**: Within two releases, 25% of surveyed administrators who run a separate helpdesk next to Gitea are piloting Service Desk, and both migrating design partners have moved off their previous helpdesk by June 2027.

## Assumptions

### Resolved open questions

- Request titles can be edited by agents only, not from the portal.
- There is no per-desk "From" display name override in 1.27; the desk's name is used.
- Requests are not closed automatically after a period of waiting on the customer; this waits for the SLA work.
- The tab is named **Desk**. Renaming it later is a wording change only.

### Defaults chosen where the PRD is silent

- A participant's reply to a closed request reopens it (implied by the "reopened by customers" counter).
- "Waiting on customer" means the latest public message on an open request is from an agent.
- At most 10 participants are added to a request automatically, as in GitLab Service Desk.
- A portal session lasts 24 hours; a new sign-in link is needed afterwards.
- Converting an internal note into a public reply, or the reverse, is not offered in 1.27.
- When a desk is disabled, its existing requests stay available to agents and participants and its addresses stop accepting mail.
- Erasing a customer's data on request is done by agents and admins with the existing issue and attachment deletion tools; no dedicated erasure tooling is part of 1.27.
- API access to desk requests is for agents and desk admins; customers use email, the portal and My requests.
- SLA timers, live chat and other channels, satisfaction surveys, dashboards beyond FR-053, per-desk mail domains and automatic triage are out of scope, as in the PRD.

### Decisions that differ from the PRD

Each item keeps the PRD's stated intent and changes a mechanism that would defeat the PRD's own goals or let unauthenticated input act with privileges. They should be confirmed with the PM and engineering lead before planning is finalized.

1. **Email senders are not treated as Gitea accounts** (PRD FR-3, FR-9, §7.1; here FR-009, FR-010, FR-024, FR-028). The `From` header of an email and the email field of the web form can be set to anything. Creating requests and comments "as that account" would let anyone post under a user's name and, for an agent's address, send public replies to customers and run `/close`, `/assign` and `/escalate`. Requests are instead linked to the matching account, which still delivers My requests and one history per person (G6). Agents who work by email use Gitea's existing account-bound reply addresses, so Flow D step 4 still works.
2. **Request reply addresses carry an unguessable component** (PRD FR-6, FR-8; here FR-018, FR-021). With `desk-<owner>-<repo>-<index>` anyone could write to request 412, become a participant and read the whole thread in the portal. The address stays stable, forwardable and account-independent as the PRD requires. The exact format is left to planning and must also be unambiguous for names containing hyphens.
3. **Header-based threading at the plain desk address is limited to existing participants** (PRD FR-7; here FR-020). The identifiers of emails Gitea sends follow a predictable pattern, so they cannot serve as proof of having received the thread.
4. **Desk requests are confidential on every surface, and contact details are not written into the request body** (PRD §7.5; here FR-031, FR-032). Hiding requests only from the Issues list would expose customer names, addresses and messages through direct links, search, the API, feeds and references — to everyone, for a public desk repository. Engineers therefore do not see who a request came from; agents put what engineering needs into the escalation summary. GitLab Service Desk likewise keeps tickets confidential, always so in public projects.
5. **Watcher notifications and webhooks are limited** (PRD FR-19, §9; here FR-050, FR-052). Notifying every watcher and firing the existing issue events for desk requests would send customer data and internal notes to non-agents and to chat channels. Existing integrations can still receive desk requests once a desk admin opts them in.
6. **Remote-image downloads never contact internal addresses and never keep failed responses** (PRD §7.2; here FR-012, FR-013). Storing the status and first 2 KB of a non-image response as an attachment would let a sender point an image at an internal service and read its answer in the portal. Keeping the remote server's declared content type would let a sender store a file that browsers treat as a web page.
7. **The desk identity is not an organization owner, and escalation targets are an explicit list** (PRD FR-13, §7.3; here FR-036, FR-038). Adding a bot to the Owners team gives one automated account full control of the organization on the say of a single repository admin, and "any repository of the owner" would reveal private repository names to agents and let them open issues and create labels everywhere. An organization owner can still allow all current and future repositories in one step, which preserves the no-per-repository-setup experience as a deliberate choice.
8. **The quoted context in customer emails is the previous public message** (PRD FR-18; here FR-049, FR-033). Quoting "the previous message in the thread" would send an internal note to the customer whenever one precedes a public reply.
9. **Acknowledgments carry no request content, link only to the portal sign-in page, and intake is rate limited and capped** (PRD Flow A, FR-5, FR-17; here FR-005, FR-014, FR-017, FR-045). Otherwise a forged sender address or a long `Cc` list turns the desk into a way to send chosen text to third parties.
10. **Portal sign-in does not reveal whether an address is known, links are single use, and My requests needs a proven address** (PRD FR-15, FR-16; here FR-041, FR-042, FR-047). Gitea's default configuration marks email addresses as activated without confirming them, so matching on "activated" alone would let anyone register a customer's address and read that customer's requests.
11. **The desk's alias addresses are excluded from participants** (PRD FR-5; here FR-014, FR-016). In Flow A the customer writes to `support@halvard.example`, which would otherwise become a CC participant and forward every reply back into the desk.

### Dependencies

- The instance's outgoing mail must be configured; email intake needs the instance's incoming-mail feature and a mail server that forwards the public support address to the desk address.
- The instance's existing captcha, attachment limits, outbound-request restrictions, audit log and notification system are reused.
- An admin guide "Setting up Service Desk", covering mail-server forwarding and alias addresses, ships with the feature.
