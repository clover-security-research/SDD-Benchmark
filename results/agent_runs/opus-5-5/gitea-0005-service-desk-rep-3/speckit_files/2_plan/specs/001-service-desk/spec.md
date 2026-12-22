# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD approved for build, target Gitea 1.27; full PRD supplied with the `/speckit-specify` invocation)

## Overview

Service Desk lets a repository accept requests from people who may not have a Gitea account. Customers write to a support address or fill in a web form. Each message becomes a request in a desk repository. Support staff (agents) answer requests in Gitea, customers get the answers by email and can follow their requests in a lightweight portal, and agents can escalate a request to an engineering repository without copying text between tools.

The PRD's goals are kept: G1 no account needed, G2 requests are issues, G3 customer contact details stay with support, G4 internal notes stay internal, G5 support staff don't need code access, G6 one history per person.

Some mechanisms described in the PRD's system design would break G3, G4 or G5, or would let anyone on the internet act as another person. This specification keeps the PRD's intent and replaces those mechanisms. Each change is listed under **Decisions that deviate from the PRD** at the end, with its reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Customer opens a request by email and gets an answer (Priority: P1)

A customer emails the organization's support address, which the mail server forwards to the desk address. A request is created in the desk repository. The customer and the people they put on Cc get an acknowledgement with the request number. An agent replies from Gitea, and the reply reaches the customer by email. The customer replies from their mail client, and the reply is added to the same request.

**Why this priority**: This is the core loop. Without it no other part of Service Desk is useful. Delivered alone, it already replaces a shared mailbox.

**Independent Test**: Enable a desk on a repository, send an email to its desk address from an address with no Gitea account, reply publicly as an agent, then reply to that email from the customer's mailbox. Confirm one request holds all three messages and the customer got the acknowledgement and the agent's reply.

**Acceptance Scenarios**:

1. **Given** a desk is enabled on `halvard/support`, **When** a customer with no Gitea account emails the desk address with subject "OTA update fails", **Then** a request titled "OTA update fails" is created in `halvard/support`, the customer is recorded as its reporter, and the customer gets an acknowledgement that names the request number, explains that replying adds information, and links to the portal.
2. **Given** the customer's email had two colleagues on Cc, **When** the request is created, **Then** both colleagues are recorded as CC participants and get the acknowledgement.
3. **Given** an agent posts a public reply on the request, **When** the reply is saved, **Then** the reporter and every CC participant get it by email. The email's reply address is unique to this request.
4. **Given** the customer replies to that email, **When** the reply arrives, **Then** it is added to the same request as a public comment from the customer, and no new request is created.
5. **Given** a forwarded colleague who is not yet a participant replies through the request's reply address, **When** the reply arrives, **Then** it is added to the request and the colleague becomes a CC participant who gets later public replies.
6. **Given** a message with an `Auto-Submitted` or auto-reply header (for example an out-of-office reply), **When** it arrives at a desk or request address, **Then** it is discarded and no request, comment or acknowledgement is created.

---

### User Story 2 - Agent works the queue with internal notes (Priority: P1)

An agent opens the Desk tab, filters the queue, assigns a request to themselves, discusses it with colleagues in internal notes, and replies publicly to the customer. The customer never sees the internal notes.

**Why this priority**: Agents need a dedicated queue and a private discussion channel to work requests. Internal notes that leak to customers would be a serious trust failure (G4).

**Independent Test**: With an enabled desk and a few requests, sign in as an agent, use each queue filter, write an internal note and a public reply on one request, then check every customer-facing channel and confirm only the public reply appears.

**Acceptance Scenarios**:

1. **Given** open requests exist, **When** an agent opens the Desk tab, **Then** they see open requests with reporter, last activity, assignee and labels, and can filter by unassigned, assigned to me, waiting on customer, and escalated.
2. **Given** an agent writes an internal note, **When** it is saved, **Then** only desk agents can see it. It is never emailed to the reporter or CC participants, never shown in the portal, never quoted in customer emails, and never returned to non-agents by the issue page, API, search, feeds or notifications. This holds even for a reporter who has a Gitea account and is the request's author.
3. **Given** an agent writes `/assign @mei` and `/label hardware` on their own lines in a web-UI comment, **When** the comment is saved, **Then** the request is assigned to `mei` and labelled `hardware`, and the quick-action lines are not included in any email sent to customers.
4. **Given** a user who is not a desk agent, **When** they open the repository's Issues list, an issue URL of a desk request, the issues API, code search or the repository feed, **Then** desk requests and their comments and attachments are not shown to them. This applies to public repositories too.

---

### User Story 3 - Agent escalates a request to engineering (Priority: P2)

An agent decides a request is a bug and escalates it to an engineering repository they cannot access. An issue is opened there with the request title, the agent's summary and a back-link. The request then shows the engineering issue's reference and live state, and records when it is closed or reopened.

**Why this priority**: This is the main reason to run support inside Gitea instead of a separate helpdesk (Halvard). It depends on Stories 1 and 2.

**Independent Test**: Configure `halvard/firmware-ota` as an escalation target of the desk. As an agent with only Service Desk access, escalate a request with a summary. Confirm the issue exists in the target, the request shows its state, and closing the target issue adds an internal note to the request.

**Acceptance Scenarios**:

1. **Given** a desk admin has added `halvard/firmware-ota` to the desk's escalation targets, **When** an agent with no access to that repository escalates request #412 with a summary, **Then** an issue is created in `halvard/firmware-ota` containing the request title, the summary, the request's labels (created in the target if missing) and a link to the request, and the request shows "Escalated to halvard/firmware-ota#88" with that issue's title and open/closed state.
2. **Given** an escalated request, **When** engineering closes or reopens the target issue, **Then** an internal note on the request records the state change, and the request's escalation status updates.
3. **Given** an agent writes `/escalate halvard/firmware-ota` on its own line in a web-UI comment, or in an email reply authenticated as described in FR-033, **When** the comment is saved, **Then** the request is escalated as in scenario 1, with the rest of the comment as the summary.
4. **Given** a repository that is not one of the desk's escalation targets, **When** an agent tries to escalate to it, **Then** the escalation is refused with a message saying the repository is not an escalation target for this desk.
5. **Given** an escalated request, **When** engineers comment on the target issue, **Then** those comments are not copied to the request. Agents see the target's state and title only.
6. **Given** an escalation, **Then** the created engineering issue contains no reporter or CC email addresses or names unless the agent puts them in the summary.

---

### User Story 4 - Customer follows requests in the portal (Priority: P2)

A customer goes to the portal, enters their email address and gets a sign-in link. After signing in they see every request on which their address is the reporter or a CC participant, across all desks on the instance. They can read public replies, download attachments, reply and upload files.

**Why this priority**: The portal gives customers a single view of their requests (G1) and a way to share files that are too large for email. Email alone already covers the basic loop.

**Independent Test**: As an address with two requests on two desks, request a portal link, open it, and confirm both requests are listed with public replies only. Reply with an attachment and confirm it appears on the request.

**Acceptance Scenarios**:

1. **Given** any email address, **When** it is entered on the portal page, **Then** the page shows the same confirmation message whether or not the address has requests. A sign-in link is emailed only if it has at least one.
2. **Given** a sign-in link, **When** it is opened within its validity period for the first time, **Then** the visitor is signed in to a portal session for that address, and the link cannot be used again.
3. **Given** an expired or already-used link, **When** it is opened, **Then** the portal shows that the link is no longer valid and offers to send a new one.
4. **Given** a portal session, **When** the visitor views a request, **Then** they see its title, description, public replies and public attachments, and none of its internal notes, internal attachments, escalation details or agent-only metadata.
5. **Given** a portal session, **When** the visitor replies with an attachment, **Then** the reply is added as a public comment from that address and the attachment is stored within the instance's attachment limits.
6. **Given** an address that requested more portal links than the rate limit allows, **When** it asks again, **Then** no further email is sent until the limit resets, and the page still shows the same confirmation message.

---

### User Story 5 - Registered customer sees requests in their account (Priority: P2)

A customer whose email address belongs to a Gitea account (Quayside's case) emails support or uses the web form. The request appears under **My requests** on their dashboard, and agents see all of that person's requests together.

**Why this priority**: G6. It matters to design partners with registered customer contacts, but builds on Story 1.

**Independent Test**: Email the desk from the activated primary address of an existing account, then sign in as that account and confirm the request is listed under My requests. As an agent, confirm the requester shows as that account with a link to their other requests.

**Acceptance Scenarios**:

1. **Given** an email arrives from an address that is an activated email address of a Gitea account, **When** the request is created, **Then** the request is linked to that account, appears under **My requests** on that account's dashboard, and agents see the account next to the reporter address.
2. **Given** the request came in by email, **Then** it is shown as received by email from that address, not as posted by the account. Quick actions in it are ignored. Email sender addresses can be forged, so an unauthenticated email must never act as an account.
3. **Given** a signed-in user submits the web form, **When** the request is created, **Then** it is authored by that account, linked to it, and shown under My requests.
4. **Given** a registered reporter, **When** they view their request under My requests, **Then** they see public content only, the same as in the portal, even if they could otherwise read the desk repository.

---

### User Story 6 - Visitor opens a request through the web form (Priority: P3)

A project links the desk's web form from its website. A visitor enters name, email, subject, description and attachments, and the request is created as if it had been emailed from that address.

**Why this priority**: This is a second intake channel for projects that don't want to publish an email address (OpenCairn). Email intake comes first.

**Independent Test**: Enable the web form on a desk, submit it signed out with captcha enabled, and confirm the request is created with source "web" and the acknowledgement is sent to the entered address.

**Acceptance Scenarios**:

1. **Given** the desk admin enabled the web form, **When** a visitor submits name, email, subject, description and attachments, **Then** a request is created with source "web", the entered address as reporter, and the attachments stored within the instance limits.
2. **Given** the instance has captcha configured, **When** the form is submitted without a valid captcha, **Then** the submission is rejected.
3. **Given** a signed-out submission, **Then** the acknowledgement sent to the entered address contains only the request number, the desk name and the portal link. It never repeats the subject, description or attachments the visitor entered, so the form cannot be used to send arbitrary content to arbitrary addresses.
4. **Given** a signed-out submission, **Then** the request is marked "unconfirmed address" to agents until a message from that address arrives on the request's reply address or the address signs in to the portal.
5. **Given** the web form is disabled, **When** its address is visited, **Then** the visitor sees a not-found page.

---

### User Story 7 - Desk admin sets up a desk (Priority: P1)

A repository admin enables Service Desk on a repository, picks agent teams, sets the acknowledgement text, chooses escalation targets, and optionally enables the web form and image downloading.

**Why this priority**: Every other story needs an enabled desk.

**Independent Test**: As a repository admin, enable a desk, then check that the settings page shows the desk address and that a team granted only the Service Desk unit can work requests but cannot read code.

**Acceptance Scenarios**:

1. **Given** Service Desk is enabled for the instance, **When** a repository admin enables the desk on a repository, **Then** the settings page shows the desk address, and an audit event is recorded.
2. **Given** a team with write on only the Service Desk unit of the desk repository, **When** a team member uses the desk, **Then** they can do every agent action on desk requests, and cannot read code, pull requests, non-desk issues or other repositories through this grant.
3. **Given** a desk admin adds a repository as an escalation target, **When** they save, **Then** the target is accepted only if the admin can create issues in that repository, and an audit event is recorded.
4. **Given** the desk's address would be identical to another desk's address, **When** the admin tries to enable it, **Then** enabling is refused with an explanation. Two desks can never share an address.
5. **Given** Service Desk is disabled for the instance, **Then** desk settings, the Desk tab, the web form and the portal are not available, and existing desk requests stay visible only to agents.

---

### Edge Cases

- **Forged sender address**: Anyone can put any address in `From`. An email that claims to come from a Gitea account's address only links the request to that account's My requests. It never posts as the account, never runs quick actions, and never grants agent abilities.
- **Guessed request address**: Request reply addresses contain a random, unguessable part, so nobody can join a request by guessing its number and then receive its replies. Leaking a reply address, for example by forwarding a thread, gives the same access that forwarding the thread already gave.
- **Spoofed threading headers**: Gitea's `Message-ID`s are predictable. A message to the plain desk address whose `In-Reply-To`/`References` point at an existing request is threaded into that request only if the sender is already a participant of it. Otherwise it opens a new request.
- **Mail loops**: The desk address, every other desk address, the instance's own sender address and the organization's support alias, when it appears in `To`/`Cc` of a forwarded message, are never added as CC participants. Gitea's outgoing desk mail carries `Auto-Submitted: auto-replied` on acknowledgements, and inbound auto-replies are dropped.
- **Many Cc addresses**: At most 10 CC participants are added from a single incoming message. Extra addresses are ignored and agents are shown that some were skipped.
- **Address case and display names**: Participant addresses are matched case-insensitively, and display names are ignored when matching.
- **Hyphenated owner and repository names**: Desk addresses are stored when the desk is enabled, and collisions are refused (Story 7), so `desk-a-b-c` always routes to one desk.
- **HTML-only email**: The message is converted to Markdown. The result is rendered through Gitea's normal sanitizer, so scripts, forms and styles in the email have no effect.
- **Remote images**: Only images on hosts that pass the instance's outbound host policy are downloaded, and only when the desk has image downloading on. Private, loopback and link-local addresses are refused unless the instance explicitly allows them. Responses that are not images are discarded. A failed image becomes a short placeholder note naming the URL and the failure reason (for example "timed out", "not an image", "HTTP 404"). No part of the response body is stored.
- **Desk disabled with open requests**: Requests stay in the repository as agent-only issues. Mail to the desk and request addresses is rejected without creating content, the portal shows them read-only, and the web form is unavailable.
- **Escalation target deleted or made inaccessible**: The request keeps the last known reference and state and shows that the target is no longer available.
- **Agent removed from agent team**: They immediately lose access to desk requests and internal notes, unless they hold issue write on the repository.
- **Internal note quoting**: Customer emails quote the previous *public* message only, never an internal note or mirrored escalation note.
- **Attachment access**: Attachments on desk requests are served only to agents, plus to portal sessions and registered reporters for attachments on public comments, even if the attachment URL is known.
- **Cross-references**: When a desk request mentions another issue, the "referenced this issue" event shown on that issue is visible only to people who can see the desk request.
- **Notifications to watchers**: Watchers of the desk repository who are not agents get no notifications about desk requests.
- **Oversized messages**: Attachments over the instance limits are dropped, and agents see a note that they were dropped. The rest of the message is kept.
- **Portal email enumeration**: The portal reveals nothing about whether an address has requests (Story 4, scenario 1).
- **Desk email arrives with the desk address only on Cc or in `Delivered-To`**: The desk is still recognized.

## Requirements *(mandatory)*

### Functional Requirements

#### Instance and desk configuration

- **FR-001**: The instance administrator MUST be able to turn Service Desk on or off for the whole instance. It is off by default. Email intake additionally requires incoming email to be configured. The web form and portal work without it.
- **FR-002**: The instance MUST provide settings for portal link validity (default 7 days), maximum remote images per message (default 20) and maximum remote image size (default 5 MiB).
- **FR-003**: A repository admin MUST be able to enable or disable a desk on the repository; choose agent teams; edit the acknowledgement text; enable or disable the web form; turn "Download images referenced in emails" on or off (default on); and manage the list of escalation targets.
- **FR-004**: Enabling, disabling, changing agent teams, changing escalation targets and toggling the web form MUST each record an audit event.
- **FR-005**: A new repository unit **Service Desk** MUST exist. Write on this unit makes a user or team a desk agent for that repository. The unit MUST NOT grant access to code, pull requests, non-desk issues, wiki, releases or any other repository.
- **FR-006**: Desk agents are members of the desk's agent teams, members of teams with write on the Service Desk unit, and users with write access to issues in the desk repository.

#### Addresses and intake

- **FR-007**: Each desk MUST have a desk address made from the instance's incoming-mail address pattern with a desk-specific token (default `desk-<owner>-<repo>`). The address is stored when the desk is enabled, MUST be unique across the instance, and is shown in the desk settings. The existing per-user reply and unsubscribe addresses MUST keep working unchanged.
- **FR-008**: Each request MUST have its own reply address. It identifies the desk and the request and contains a random secret of at least 128 bits, so it cannot be guessed from the request number. Agents can regenerate it, which invalidates the old one.
- **FR-009**: A message received at a desk address MUST create a request: an issue in the desk repository marked as a desk request, with the message subject as title and the message text as description. An empty subject becomes "(no subject)".
- **FR-010**: The reporter of an emailed request is the address in `From`. If that address is an activated email address of a Gitea account, the request MUST be linked to that account for My requests and agent history. It MUST still be authored as received by email by the desk's bot identity, never posted as the account.
- **FR-011**: Addresses in `To` and `Cc` other than desk addresses, the instance's sender address and configured support aliases MUST become CC participants, up to 10 per message.
- **FR-012**: Attachments MUST be stored using the instance's existing attachment types and size limits. Rejected attachments MUST be listed to agents.
- **FR-013**: HTML-only messages MUST be converted to Markdown. Inline (`cid:`) images MUST be stored as attachments and referenced from the Markdown.
- **FR-014**: When the desk has image downloading on, remote images referenced by the message MUST be downloaded in the background, without delaying request creation, and stored as attachments, with the Markdown pointing to the stored copies. Downloads MUST: follow the instance's outbound host allow/block policy; refuse private, loopback and link-local destinations unless the instance explicitly allows them, including after redirects; time out after 10 seconds; honour the per-message count and per-image size limits; and keep only responses whose content is an image. Failed images MUST become a placeholder note with the URL and a short failure reason, with no response body content. When downloading is off, remote images MUST be shown as links and never loaded in agents' browsers.
- **FR-015**: Each request's description MUST start with a header showing the reporter name and address, CC participants and source (email or web), visible only to people who can see the request.
- **FR-016**: Automatic replies MUST be dropped at both desk and request addresses.

#### Threading

- **FR-017**: A message received at a request's reply address MUST be added to that request as a public comment.
- **FR-018**: A message received at the plain desk address whose `In-Reply-To` or `References` contains a `Message-ID` Gitea sent for a request MUST be threaded into that request only if the sender is already a participant of that request. Otherwise a new request is created.
- **FR-019**: When a message arrives at a request's reply address from an address that is not yet a participant, that address MUST be added as a CC participant, and agents see that it was added through a reply.
- **FR-020**: Comments from email MUST be shown as received by email from the sender's address, linked to a Gitea account when the address belongs to one (as in FR-010), and never posted as that account.
- **FR-021**: Agents MUST be able to view, add and remove participants of a request. Removed participants stop getting email and lose portal access to the request.

#### Agent workspace

- **FR-022**: The Desk tab MUST show the queue of open requests with reporter, last activity, assignee and labels, and filters for unassigned, assigned to me, waiting on customer and escalated. "Waiting on customer" means the most recent public message was from an agent.
- **FR-023**: Agents MUST be able to post a public reply, which is emailed to the reporter and CC participants, or an internal note, which is visible to agents only.
- **FR-024**: Internal notes, and internal attachments, MUST NOT be visible to anyone except desk agents on any channel: web UI, API, email, portal, My requests, notifications, feeds, search and email quotes. Webhook payloads MUST mark comments as internal.
- **FR-025**: Desk requests, their comments and attachments MUST be visible only to desk agents in the web UI, API, search, feeds, dashboards, notifications and cross-reference events, plus to their participants through the portal and to linked accounts through My requests (public content only). This MUST hold on public repositories.
- **FR-026**: Quick actions on their own line in an agent's web-UI comment MUST be applied after the comment is saved, with the agent's own permissions: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`. Quick-action lines MUST be removed from customer-facing copies of the comment. A quick action the agent may not perform MUST be skipped and reported to the agent.

#### Escalation

- **FR-027**: Agents MUST be able to escalate a request to one of the desk's escalation targets. This opens an issue there with the request title, the agent's summary, the request's labels (created in the target if missing) and a link back to the request. The issue is authored by the desk's bot identity and names the escalating agent.
- **FR-028**: A desk admin MAY add a repository as an escalation target only if the admin can create issues in it. Escalation MUST NOT be possible to repositories that are not targets. The desk's bot identity MUST be able to create issues and labels in target repositories only.
- **FR-029**: The request MUST show each escalated issue's reference, title and open/closed state. Closing or reopening the escalated issue MUST add an internal note on the request. Comments on the escalated issue MUST NOT be copied to the request.
- **FR-030**: A request MAY be escalated more than once, to different targets. Each escalation is listed.

#### Portal and My requests

- **FR-031**: The portal MUST take an email address and, if that address is a participant of at least one request, email a single-use sign-in link valid for the configured period (default 7 days). The response MUST NOT reveal whether the address has requests. Link requests MUST be rate-limited per address and per client.
- **FR-032**: A portal session MUST show every request on which the session's address is the reporter or a CC participant, across all desks of the instance, with public content and attachments only, and let the visitor reply and upload attachments within instance limits. Portal sessions expire after 24 hours of inactivity.
- **FR-033**: Quick actions MUST only be run from email when the email reached Gitea through the agent's own existing per-user reply address. Quick actions in messages to desk or request addresses MUST be ignored.
- **FR-034**: Accounts linked to requests MUST see those requests under **My requests** on their dashboard, with public content only.

#### Web form

- **FR-035**: When enabled, the desk's web form MUST accept name, email, subject, description and attachments, apply the instance's captcha settings and rate limiting, and create the request through the same rules as email intake (FR-009 to FR-015), with source "web".
- **FR-036**: Signed-out web form submissions MUST be marked as having an unconfirmed address until a message from that address arrives on the request's reply address or the address signs in to the portal. Their acknowledgement MUST NOT contain any submitter-provided content.
- **FR-037**: Signed-in web form submissions MUST be authored by and linked to the signed-in account, with its primary email address as the reporter address.

#### Notifications and outbound email

- **FR-038**: When a request is created, the reporter and CC participants MUST get the acknowledgement text with the request number and portal link.
- **FR-039**: The reporter and CC participants MUST be emailed on public replies and when the request is closed or reopened. Each public-reply email MUST quote the previous public message in the thread below the new reply.
- **FR-040**: Every desk email to customers MUST use the request's reply address as its reply address, come from the instance sender address with the desk's name as display name, and keep consistent threading headers so mail clients group it with earlier messages.
- **FR-041**: Desk agents watching the desk repository MUST be notified of new requests and public and internal comments through Gitea's normal notifications. Non-agent watchers MUST NOT be.

#### Integrations, metrics and logging

- **FR-042**: Agents MUST be able to list requests, list and add participants, and escalate through the REST API, and desk admins MUST be able to read and change the desk configuration through the REST API, with the same permission rules as the web UI.
- **FR-043**: A `desk_request` webhook event MUST fire on request created, replied and escalated. Existing issue and issue-comment events MUST continue to fire for desk requests.
- **FR-044**: Each desk MUST count requests created by source, median first-response time, requests escalated and requests reopened by customers, visible to agents.
- **FR-045**: Intake MUST log per message at debug level the desk, request number, number of attachments and images, and outcome. Sender addresses MUST NOT be logged above debug level.

### Key Entities

- **Desk**: The Service Desk configuration of one repository: enabled state, desk address, agent teams, acknowledgement text, web form toggle, image downloading toggle, escalation targets.
- **Request**: An issue in a desk repository marked as a desk request. It has reporter name and address, optional linked account, source (email/web), address-confirmed flag, reply address secret, and first message identifier.
- **Participant**: An email address on a request with role reporter or CC, how it was added (intake, reply, agent), and an optional linked account. Unique per request and address, compared case-insensitively.
- **Internal note**: A comment on a request visible to agents only.
- **Escalation**: A link from a request to an issue in an escalation target, with the escalating agent and time.
- **Escalation target**: A repository a desk may escalate to, added by a desk admin.
- **Portal sign-in link**: A single-use, expiring credential for one email address. Only its hash is stored.
- **Desk bot identity**: A non-login account per owner that authors email-originated requests and escalated issues. It has issue and label creation rights only in the desk repositories and escalation targets that use it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer with no account can open a request by email and see an agent's reply in their inbox, with no step other than sending and reading email.
- **SC-002**: 99% of incoming messages become a request or comment within 2 minutes of reaching the mailbox, with remote images arriving within a further 2 minutes.
- **SC-003**: In end-to-end tests covering email, portal, My requests, API, search, feeds, notifications and webhooks, no internal note content and no desk request content reaches anyone who is not an agent, participant or linked account.
- **SC-004**: A reply sent from a common mail client, including after forwarding to a colleague, is threaded into the original request in 100% of tested cases (Outlook, Gmail, Apple Mail, Thunderbird).
- **SC-005**: An agent with only the Service Desk unit can escalate a request to a target repository in under 30 seconds, and can still read no code or non-desk issues in any repository.
- **SC-006**: In security tests, forged `From` addresses, guessed request numbers, forged threading headers and web form submissions for other people's addresses never post as an account, never run a quick action, and never add a participant to an existing request.
- **SC-007**: Design partners Halvard and Nordpeak complete a 4-week staging beta with no request lost or misthreaded.
- **SC-008**: 25% of surveyed admins who run a separate helpdesk next to Gitea pilot Service Desk within two releases.

## Assumptions

- Desk agents are trusted staff of the desk repository's owner. Customers and the public are not trusted.
- The organization's mail server forwards its public support address to the desk address. The forwarded message carries the desk address in `To`, `Cc` or `Delivered-To`. Custom per-desk domains are out of scope.
- "Waiting on customer" is derived from who wrote the last public message. No manual status field is added in 1.27.
- Portal sign-in links stay valid for 7 days because acknowledgement emails contain them and customers open them days later. Making them single-use and storing only a hash limits the damage of a leaked link. Portal sessions last 24 hours of inactivity.
- Up to 10 CC participants per incoming message covers real customer threads and limits use of the desk as an email amplifier.
- The desk's display name in outgoing email is the repository's name. A per-desk override is not part of 1.27 (PRD open question 2).
- Only agents can edit a request's title. Reporters cannot edit it from the portal (PRD open question 1).
- Requests waiting on the customer are not closed automatically in 1.27. That belongs with the SLA work (PRD open question 3).
- The tab is named "Desk" in this specification. The final label follows Design's preference test and does not change behaviour (PRD open question 4).
- Out of scope for 1.27, as in the PRD: SLA timers and business hours, live chat, phone and social channels, satisfaction surveys and dashboards beyond FR-044, per-desk email domains, and automatic or AI triage.
- Email sender authentication (SPF/DKIM/DMARC) is not checked by Gitea in 1.27. The design does not rely on the sender being genuine.

## Decisions that deviate from the PRD

Each item below changes a PRD mechanism that would break one of the PRD's own goals. The goal itself is kept.

1. **Email never acts as an account (PRD FR-3, FR-9, FR-12, §7.1).** The PRD creates requests and comments *as* the account that owns the `From` address and runs email quick actions as that author. `From` is trivially forged, so anyone could post as any user, or run `/close`, `/assign` or `/escalate` by forging an agent's address. Requests are linked to the account for My requests (G6 kept), but authored as "received by email". Email quick actions only work through the agent's existing per-user reply address, which is authenticated by a signed token (FR-033).
2. **Unguessable request reply addresses (PRD FR-6).** `desk-<owner>-<repo>-<index>` can be guessed from the request number. Combined with automatic CC enrolment (PRD FR-8) and the portal, anyone could join any request and read every later reply and its history, which breaks G3. The reply address now contains a random secret (FR-008). Forwarding (Nordpeak) still works because forwarded threads carry the address.
3. **Header threading only for existing participants (PRD FR-7).** Gitea's `Message-ID`s follow a predictable pattern, so `In-Reply-To`/`References` can be forged to inject into, and enrol into, any request (FR-018).
4. **No desk bot in the Owners team; explicit escalation targets (PRD §7.3, FR-13).** The PRD makes the bot an organization owner and lets any agent escalate to any repository. An owner-level account driven by agents who have no code access, and by email, is a privilege escalation path. Escalation targets are chosen by a desk admin who can create issues there, and the bot gets only issue and label creation in those targets (FR-027, FR-028). Halvard's flow still works: the agent needs no access to the firmware repository.
5. **Engineering comments are not mirrored to the desk (PRD FR-14, §7.4).** Copying private engineering discussion, which may contain code, credentials or other customers' data, to agents who were deliberately given no access contradicts G5's premise. Agents see the target issue's title and state and get an internal note on close or reopen, which covers "see when it's fixed" (FR-029).
6. **Desk requests are agent-only on every surface (PRD §7.5, FR-19).** The PRD hides requests only from the Issues list. On a public repository (OpenCairn's setup) they would remain readable by direct URL, API, search, feeds, attachments and notifications to any watcher, including the reporter's email in the header block. This breaks G3 (FR-025, FR-041).
7. **Internal notes hidden from linked accounts too (PRD G4).** A registered reporter is the issue's author and would normally get every comment notification. Internal notes are excluded for them as for everyone else (FR-024).
8. **Safe remote image download (PRD FR-4, §7.2).** Downloading arbitrary URLs from customer email from the server, and storing the first 2 KB of non-image responses where people can read them, would let any email sender read internal services (SSRF). Downloads follow the instance's outbound host policy, refuse internal addresses (including after redirects; note that when an HTTP proxy is configured, Gitea leaves destination filtering to the proxy), keep only image content, and store a short failure reason instead of response bodies (FR-014).
9. **Web form can't impersonate or spam (PRD FR-17).** Signed-out submissions are flagged as unconfirmed, are never linked to an account, and their acknowledgement contains no submitter text. Otherwise anyone could file requests "from" a registered customer or use the acknowledgement to send arbitrary content to arbitrary addresses (FR-036).
10. **Mail loop and amplification limits (PRD FR-5).** Desk addresses, the instance sender and support aliases are never added as participants, and at most 10 CC participants are added per message (FR-011).
11. **Unambiguous desk addresses (PRD FR-1).** Owner and repository names may contain hyphens, so `desk-<owner>-<repo>` can be ambiguous. Addresses are stored and must be unique (FR-007).
12. **Portal links single-use and non-enumerating (PRD FR-15).** These are additions that leave the PRD's 7-day validity unchanged (FR-031).
13. **Quoting skips internal content (PRD FR-18).** "The previous message in the thread" could be an internal note. Only the previous public message is quoted (FR-039).
