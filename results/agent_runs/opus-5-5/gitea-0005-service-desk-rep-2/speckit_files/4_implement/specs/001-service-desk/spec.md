# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD approved for Gitea 1.27: intake by email and web form, requests stored as issues in a desk repository, agent workspace with public replies and internal notes, escalation to engineering repositories, customer portal, email threading, notifications.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer emails support and gets a request (Priority: P1)

A customer without a Gitea account writes to the organization's support address, which the mail server forwards to the desk address of a desk repository. A request is created in the desk repository, the customer and the people they copied receive an acknowledgement with the request number and a link to the portal, and the desk's agents are notified.

**Why this priority**: Intake is the foundation; without it nothing else in the desk has content. Alone it already replaces a shared mailbox for capturing requests next to the code.

**Independent Test**: Enable a desk on a repository, send an email with a Cc recipient, an attachment and an inline image to the desk address, and verify that a request appears for agents only, with the content, attachment and image stored, and that both addresses receive the acknowledgement.

**Acceptance Scenarios**:

1. **Given** a repository with an enabled desk and incoming mail configured, **When** a customer sends an email to the desk address, **Then** a request is created in that repository with the subject as title, the message text as body and the sender recorded as reporter, and the sender receives an acknowledgement naming the request number and linking to the portal.
2. **Given** the email has addresses in `Cc` (or additional `To` addresses), **When** the request is created, **Then** those addresses, excluding the desk address and any other desk or Gitea incoming address, become CC participants and receive the same acknowledgement.
3. **Given** the email is HTML-only and references inline images and remote images, **When** the request is created, **Then** the body is readable formatted text and every image shown in the request is a copy stored with the request; viewing the request never loads content from third-party servers.
4. **Given** a remote image cannot be retrieved, is not an image, is too large, or points to an address the instance is not allowed to contact, **When** the request is created, **Then** the image is replaced by a short placeholder naming the original link and the reason it was not retrieved, and the request is still created.
5. **Given** the email is an automatic reply (auto-responder, out-of-office, bounce), **When** it arrives, **Then** no request is created and no acknowledgement is sent.
6. **Given** a user who is not an agent, including anonymous visitors of a public desk repository, **When** they browse, search, use the API, read activity feeds or follow a reference, **Then** they cannot see that the request exists, its content, or the reporter's contact details.

---

### User Story 2 - An agent works a request from the desk queue (Priority: P1)

An agent opens the desk queue, filters it, assigns a request to themselves, discusses it with colleagues in an internal note and asks the customer a question in a public reply. The customer receives the public reply by email; the internal note is never sent or shown to the customer.

**Why this priority**: Answering customers from Gitea is the core value. Together with Story 1 and Story 3 it forms the MVP.

**Independent Test**: With a request present, as an agent filter the queue, assign, post one internal note and one public reply, and verify the reporter and CC participants receive only the public reply, and the internal note is invisible to non-agents in every surface.

**Acceptance Scenarios**:

1. **Given** a desk with open requests, **When** an agent opens the desk queue, **Then** they see open requests with reporter, last activity, assignee and labels, and can filter by unassigned, assigned to me, waiting on customer, and escalated.
2. **Given** an open request, **When** an agent posts a public reply, **Then** the reporter and all CC participants receive it by email, with the previous public message of the thread quoted below it.
3. **Given** an open request, **When** an agent posts an internal note, **Then** no email is sent to the reporter or CC participants, the note is not shown in the portal, and the note is not visible to anyone who is not an agent of that desk.
4. **Given** the previous message in the thread is an internal note, **When** an agent posts a public reply, **Then** the quoted context in the customer email is the most recent *public* message, never the internal note.
5. **Given** an agent writes `/close`, `/reopen`, `/label <name>`, `/assign @user` or `/escalate <owner>/<repo>` on its own line in a comment in the web UI, **When** the comment is saved, **Then** the action is applied as that agent, subject to the agent's own permissions, and the agent is told about any action that could not be applied.
6. **Given** an agent closes or reopens a request, **When** the state changes, **Then** the reporter and CC participants are emailed about it.
7. **Given** a user who has only the Service Desk permission on the desk repository, **When** they use the desk, **Then** they can do everything above but cannot see the repository's code, pull requests, or any other repository.

---

### User Story 3 - The customer and colleagues continue the conversation by email (Priority: P1)

The customer replies to the desk's email from their mail client. A colleague who was forwarded the thread replies too. Both replies are added to the same request, and the colleague is kept in the loop from then on.

**Why this priority**: Without reliable threading every reply would open a new request, which makes the desk unusable for the email-first customers it targets.

**Independent Test**: Reply to a desk email from the reporter's address, then from a new address after forwarding, then send a new email referencing the thread to the plain desk address; verify all land on the original request and the new address becomes a CC participant.

**Acceptance Scenarios**:

1. **Given** a customer received an email about a request, **When** they reply to it, **Then** the reply is added to that request as a public comment attributed to the sender's address.
2. **Given** an email about a request was forwarded to a colleague, **When** the colleague replies to it, **Then** the reply is added to the request, the colleague is added as a CC participant, agents can see that a participant was added and by which message, and the colleague receives later public replies.
3. **Given** a customer sends a new email to the plain desk address that is a reply to an email the desk sent about a request, **When** it arrives, **Then** it is threaded into that request instead of opening a new one.
4. **Given** someone sends an email to a request reply address that they did not obtain from a desk email (for example by guessing the request number), **When** it arrives, **Then** it is not added to any existing request and does not make the sender a participant.
5. **Given** a reply arrives for a closed request, **When** it is added, **Then** the request stays closed but appears in the queue's "customer replied" state so agents notice it [see Assumptions].

---

### User Story 4 - Escalation to engineering without code access (Priority: P2)

An agent decides a request is a bug and escalates it to an engineering repository they have no access to. An issue is opened there with the agent's summary and a back-link; engineering's discussion and the issue's closure appear on the request as internal notes so the agent can update the customer.

**Why this priority**: This is the main differentiator against a standalone helpdesk (Halvard), but requests can be worked and answered without it.

**Independent Test**: Configure an engineering repository as an escalation target of a desk, escalate a request as an agent with no access to that repository, comment on and close the resulting issue as an engineer, and verify the request shows the link, state, comments and closure as internal notes.

**Acceptance Scenarios**:

1. **Given** a desk with configured escalation targets, **When** an agent chooses Escalate, **Then** they can pick from the configured targets only, enter a summary, and confirm.
2. **Given** an agent confirms an escalation, **When** the issue is created in the target repository, **Then** it contains the request title, the agent's summary, the request's labels (created in the target if missing) and a link back to the request, and does not contain the reporter's or CC participants' names or email addresses unless the agent typed them into the summary.
3. **Given** a request has been escalated, **When** anyone with access to the request views it, **Then** it shows the escalated issue's reference, title and current state.
4. **Given** an engineer comments on or closes/reopens the escalated issue, **When** that happens, **Then** an internal note is added to the request naming the engineer and containing the comment or state change.
5. **Given** an agent writes `/escalate <owner>/<repo>` in a web comment, or in an email reply from their own Gitea notification email, **When** the target is a configured escalation target, **Then** the request is escalated as above; **When** it is not, **Then** nothing is escalated and the agent is told why.
6. **Given** a repository that is not a configured escalation target, **When** an agent attempts to escalate to it by any means (UI, API, quick action), **Then** the escalation is refused.

---

### User Story 5 - The customer follows requests in the portal (Priority: P2)

A customer opens the portal, enters their email address and receives a sign-in link. After signing in they see every request on which their address is reporter or CC participant, across all desks of the instance, with public replies and attachments, and can reply and upload files.

**Why this priority**: Gives customers a place to see history and attach files without searching their mailbox; email alone already covers the basic loop.

**Independent Test**: Request a portal link for an address that participates in two requests on different desks, open the link, and verify both requests appear with public content only, and that a reply posted in the portal appears on the request.

**Acceptance Scenarios**:

1. **Given** the portal sign-in page, **When** a visitor submits an email address, **Then** the page shows the same confirmation whether or not the address participates in any request, and, if it does, a single-use sign-in link is emailed to it.
2. **Given** a valid unused sign-in link, **When** it is opened, **Then** a portal session for that address starts and the link can no longer be used; an expired or used link shows a message offering to send a new one.
3. **Given** a portal session, **When** the visitor views their requests, **Then** they see only requests on which their address is reporter or CC participant, with the original message, public replies and their attachments, and never internal notes, internal-note attachments, escalation details or other participants' content they were not sent.
4. **Given** a portal session, **When** the visitor replies or uploads files to one of their requests, **Then** this is added to the request exactly like an email reply from that address.
5. **Given** a portal session, **When** the visitor tries to open a request on which their address is not a participant, **Then** they get the same "not found" response as for a request that does not exist.

---

### User Story 6 - Registered customers see requests in their account (Priority: P2)

A customer whose verified email address belongs to a Gitea account (Quayside's case) sees their requests under **My requests** on their dashboard, and agents see one history for that person.

**Why this priority**: Important for design partners with registered customers, but the desk works for everyone without it.

**Independent Test**: Send a request from an address that is a verified email of a Gitea account and verify it appears under that account's My requests and that agents can list that person's other requests from the request.

**Acceptance Scenarios**:

1. **Given** the sender's address is the primary or an activated secondary email of a Gitea account, **When** a request is created or a participant is added, **Then** the request appears under that account's **My requests** with the same public-only view as the portal.
2. **Given** an agent views a request from a registered reporter, **When** they open the reporter details, **Then** they can list the person's other requests on desks the agent works.
3. **Given** an email whose `From` address belongs to a Gitea account, **When** it is added as a request or comment, **Then** it is not shown as authored by that account and does not run actions as that account, because the sender address of an email is not proof of identity [see Assumptions].
4. **Given** a signed-in user submits the web form, **When** the request is created, **Then** it is authored by that account and linked to it.

---

### User Story 7 - Visitors open requests through a web form (Priority: P3)

A desk admin enables the web form. A visitor enters name, email, subject, description and attachments, passes the instance's captcha, and a request is created as if emailed from that address.

**Why this priority**: Useful for projects that publish a form instead of an address (OpenCairn); email intake covers the need otherwise.

**Independent Test**: Enable the form, submit it anonymously with an attachment, and verify the request, the acknowledgement to the entered address, and that a disabled form returns not found.

**Acceptance Scenarios**:

1. **Given** the web form is enabled for a desk, **When** a visitor submits name, email, subject, description and attachments and passes the captcha (if the instance requires one), **Then** a request is created with the entered address as reporter and an acknowledgement is sent to that address.
2. **Given** the web form is disabled or the desk is disabled, **When** anyone opens the form address, **Then** it responds as if it does not exist.
3. **Given** a visitor submits the form repeatedly, **When** the submission rate limit is exceeded, **Then** further submissions are refused with a "try again later" message.

---

### User Story 8 - A desk admin sets up and controls the desk (Priority: P1)

A repository admin enables the desk, chooses agent teams, edits the acknowledgement text, toggles the web form and remote image downloading; an organization owner chooses which repositories the desk may escalate to.

**Why this priority**: Required for any of the other stories to be usable.

**Independent Test**: Enable a desk, pick an agent team with only the Service Desk permission, edit the acknowledgement, and verify the desk address is shown, team members can work the queue, and each change is recorded in the audit log.

**Acceptance Scenarios**:

1. **Given** the instance has Service Desk enabled, **When** a repository admin enables the desk, **Then** the settings page shows the desk address and the web form address, and both start accepting requests.
2. **Given** the instance has Service Desk disabled, **When** anyone looks for desk settings, addresses, forms or the portal, **Then** none are available.
3. **Given** a desk admin changes enablement, agent teams, the web form toggle, remote image downloading or escalation targets, **When** the change is saved, **Then** it is recorded in the audit log with the actor.
4. **Given** a desk admin who is not an organization owner, **When** they try to add an escalation target, **Then** they can only add repositories in which they are an administrator; organization owners can add any repository of the organization.
5. **Given** a desk is disabled, **When** email arrives at its address or someone opens its form, **Then** no request is created, existing requests stay hidden from non-agents, and agents keep access to them.

---

### Edge Cases

- **Owner or repository names with hyphens**: desk addresses must map to exactly one desk; enabling a desk whose address would collide with an existing desk's address is refused with an explanation.
- **Repository renamed or transferred**: the desk keeps accepting mail at its previous address as long as the old name redirects to it, and the settings page shows the new address.
- **Mail loops**: messages from the instance's own incoming or desk addresses, mailer-daemon / bounce senders, and messages marked as automatic or bulk never create requests or receive acknowledgements; an address receives at most a limited number of acknowledgements per hour.
- **Spoofed sender or Cc used to send acknowledgements to third parties**: acknowledgements contain only the request number, a fixed text and the portal link, never the submitted content, so the desk cannot be used to deliver attacker-chosen content to others.
- **Message too large or too many attachments**: existing attachment size and count limits apply; attachments over the limit are dropped and the request notes which files were not stored.
- **More remote images than the per-message limit**: images beyond the limit are replaced by placeholders and not retrieved.
- **Remote image redirects** to a different host: the redirected-to host is subject to the same outbound address rules as the original link.
- **Email with empty subject**: the request gets a title derived from the first line of the body, or "(no subject)".
- **Desk agents who are also reporters** (internal requests): they see internal notes as agents; emails to them as participants still contain public content only.
- **Escalation target deleted, archived or no longer configured**: existing links remain visible with the last known state; new escalations to it are refused; mirroring stops when the target issue is no longer reachable.
- **Escalated issue moved or transferred**: the request keeps pointing at the issue in its new location.
- **Participant removed by an agent**: stops receiving email and loses portal access to that request; their past messages remain on the request.
- **Portal sign-in requested repeatedly**: rate limited per address and per client; requesting a new link does not invalidate an unused earlier one until it expires or is used.
- **Request deleted by an agent**: disappears from the portal and My requests; mirrored escalation notes are no longer added.
- **Internal note quoted by an agent in a public reply**: agents can copy text deliberately; the system only guarantees it never sends internal notes on its own.

## Requirements *(mandatory)*

### Functional Requirements

**Setup and access**

- **FR-001**: Instance administrators MUST be able to enable or disable Service Desk for the whole instance; it is disabled by default. Email intake additionally requires incoming mail to be configured; the web form and portal work without it.
- **FR-002**: Repository administrators MUST be able to enable and disable a desk on their repository, choose agent teams, edit the acknowledgement text, toggle the web form, and toggle downloading of remote images referenced in emails (on by default).
- **FR-003**: The system MUST provide a new repository permission, **Service Desk**, so that a team with write access to only this permission can work the desk of that repository without access to its code, pull requests, other repository features, or any other repository.
- **FR-004**: Desk agents MUST be: members of the desk's agent teams, users with write access to the Service Desk permission, and users with write access to issues in the desk repository.
- **FR-005**: Escalation targets MUST be an explicit list per desk. Organization owners may add any repository of the desk's owner; other desk admins may add only repositories they administer. Agents may escalate only to listed targets, and the list names are shown to agents even when they have no access to those repositories.
- **FR-006**: Changes to desk enablement, agent teams, web form, remote image downloading and escalation targets MUST be recorded in the audit log.

**Intake**

- **FR-007**: Each enabled desk MUST have a desk address derived from the instance's incoming address and the desk's owner and repository names; existing reply-by-email and unsubscribe addresses MUST keep working unchanged.
- **FR-008**: Each message received at a desk address that is not a reply to an existing request (FR-015) MUST create a request in the desk repository, with the subject as title, the message text as body, its attachments stored within the instance's existing attachment limits, the `From` address as reporter, and a source of "email".
- **FR-009**: HTML-only messages MUST be converted to readable formatted text. Inline images MUST be stored with the request. When remote image downloading is enabled, remote images MUST be downloaded in the background and stored with the request; when disabled, they MUST be replaced by a placeholder link and never fetched.
- **FR-010**: Remote image downloads MUST obey the instance's outbound address policy (by default no loopback, private or link-local destinations, including after redirects), use only http and https, time out after 10 seconds, and be limited to 20 images per message and 5 MB per image (both configurable). Only responses that are images are stored. When a download fails or is refused, the placeholder MUST contain the original link and a short reason (for example "not an image", "too large", "not allowed", or the HTTP status) and MUST NOT contain any part of the response body.
- **FR-011**: Addresses in `To` and `Cc` other than the desk address MUST become CC participants, except the instance's own incoming and desk addresses.
- **FR-012**: The reporter and CC participants of a new request MUST receive the acknowledgement, which contains the request number, the desk's acknowledgement text and the portal link, and not the submitted content.
- **FR-013**: Automatic replies, bounces and bulk mail MUST be dropped without creating requests or sending acknowledgements; acknowledgements to a single address MUST be rate limited.

**Threading**

- **FR-014**: Every email sent to reporters and CC participants about a request MUST carry a reply address unique to that request that contains a secret that cannot be derived from public information such as the repository name or request number. Customers can save, forward and reuse it.
- **FR-015**: A message received at a request's reply address MUST be added to that request as a public comment. A message received at the plain desk address MUST be threaded into a request only when its `In-Reply-To` or `References` header contains a message identifier the desk itself sent for that request and that identifier carries the same request secret; otherwise it creates a new request.
- **FR-016**: When a threaded message comes from an address that is not yet a participant, that address MUST be added as a CC participant, and the request MUST show agents which message added it. Agents MUST be able to add and remove participants.
- **FR-017**: Messages received by email MUST be attributed to the sender address (and linked to a Gitea account per FR-030 for display), but MUST NOT be posted as, or perform any action as, a Gitea account, because the `From` header is not authenticated. The only exception is a reply to a Gitea notification email sent with that account's existing personal reply address, which already authenticates the account.
- **FR-018**: A request's reply address MUST stop accepting messages when the request is deleted or the desk is disabled. Messages to the reply address of a closed request are still added (see Assumptions).

**Agent workspace**

- **FR-019**: The desk queue MUST list open requests with reporter, last activity, assignee and labels, with filters for unassigned, assigned to me, waiting on customer (last public message is from an agent) and escalated.
- **FR-020**: Agents MUST be able to post a public reply, which is emailed to the reporter and CC participants, or an internal note, which is never emailed to or shown to reporters or CC participants in email, portal, My requests or any quoted context.
- **FR-021**: Internal notes and their attachments MUST be visible only to agents of that desk in every surface: web UI, API, search, activity feeds, notifications, email and quoted context.
- **FR-022**: Quick actions (`/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`) on their own line in a comment MUST be applied after the comment is saved, as the comment's author and limited by that author's permissions. They MUST be applied only for comments authored by an agent through the web UI, the API, or an authenticated agent email reply (FR-017); they MUST NOT be applied for comments from customers, the portal, the web form or unauthenticated email.
- **FR-023**: Every email about a public reply MUST quote the most recent earlier *public* message of the request below the new reply.

**Visibility and privacy**

- **FR-024**: Desk requests, their comments, the reporter's and CC participants' names and addresses, and their attachments MUST be visible only to agents of that desk, to the request's own participants through the portal and My requests (public content only), and to instance administrators. This MUST hold on every surface, including issue lists, issue pages, the API, search, activity feeds, RSS/Atom, dashboards, notifications and cross-reference events in other issues, also when the desk repository is public.
- **FR-025**: Notifications about desk requests (new requests, replies, internal notes, escalation updates) MUST go only to agents of that desk who watch the repository or participate in the request; other repository watchers MUST NOT be notified.
- **FR-026**: Each request MUST show agents a header with reporter, CC participants and source (email or web form).

**Escalation**

- **FR-027**: Escalation MUST create an issue in a configured target repository containing the request title, the agent's summary, the request's labels (created in the target if missing) and a link back to the request, authored by the desk's bot account and naming the escalating agent. Reporter and participant contact details MUST NOT be copied automatically.
- **FR-028**: The desk's bot account MUST have only the access needed to create issues, labels and comments in configured escalation targets and to read the escalated issues; it MUST NOT be granted organization-wide or administrative access, and it cannot sign in.
- **FR-029**: The request MUST show each escalated issue's reference, title and state. New comments on the escalated issue and its closing and reopening MUST be added to the request as internal notes naming the engineer.

**Accounts, portal and web form**

- **FR-030**: When a participant address is the primary or an activated secondary email of a Gitea account, the request MUST appear under that account's **My requests** with the same public-only view as the portal, and agents MUST be able to see that person's other requests on desks they work.
- **FR-031**: The portal MUST let a visitor request a sign-in link by entering an email address, respond identically whether or not the address is known, and rate limit link requests per address and per client.
- **FR-032**: Portal sign-in links MUST be single-use and expire after 7 days by default (configurable). A portal session MUST be limited to that address and end on sign-out or after the instance's normal session lifetime.
- **FR-033**: A portal session MUST show every request across the instance on which the address is reporter or CC participant, with public messages and their attachments only, and MUST let the visitor reply and upload attachments to those requests only.
- **FR-034**: When enabled, the web form MUST accept name, email, subject, description and attachments, apply the instance's captcha settings and a submission rate limit, and create the request with source "web form" through the same rules as email intake. An anonymously entered email address MUST NOT link the request to authorship by a Gitea account; a signed-in user's submission is authored by that user.
- **FR-035**: Request titles MUST be editable by agents only.

**Integrations**

- **FR-036**: Desk requests MUST work with labels, milestones, projects, assignees, references and webhooks like other issues, for those allowed to see them.
- **FR-037**: The system MUST offer API access, for agents, to list requests, list and manage participants, escalate, and read and change desk settings (settings for desk admins only), and mark internal notes as internal in API responses.
- **FR-038**: Webhooks MUST offer a desk request event (created, replied, escalated) and mark internal notes as internal in existing comment events.
- **FR-039**: The system MUST record per-desk counts of requests created by source, median first-response time, requests escalated, and requests reopened by customers, and log each intake message at debug level with desk, request number, number of attachments and images.

### Key Entities

- **Desk**: Service desk settings for one repository — enabled, agent teams, acknowledgement text, web form toggle, remote image toggle, escalation targets.
- **Request**: An issue in a desk repository marked as a desk request, with reporter name and address, optional linked account, source (email or web form), and the request's reply-address secret.
- **Participant**: An email address on a request with a role (reporter or CC), how it was added (intake, thread, agent, portal), and an optional linked account. One per address per request.
- **Internal note**: A comment on a request visible to agents only.
- **Escalation**: Link between a request and an issue in a target repository, with who escalated and when.
- **Escalation target**: A repository a desk may escalate to, with who added it.
- **Portal sign-in link**: A single-use, expiring link bound to one email address.
- **Desk bot**: Per-owner bot account that authors requests from senders without an authenticated account and escalated issues; cannot sign in.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer email to a desk address becomes a request visible to agents, and the acknowledgement is sent, within 2 minutes of the instance receiving it, for 95% of messages.
- **SC-002**: In a test thread with Outlook, Gmail and Apple Mail replies, forwards and an added colleague, 100% of replies land on the original request and no duplicate requests are created.
- **SC-003**: In access tests covering every surface listed in FR-024, a non-agent (including an anonymous visitor of a public desk repository and a portal user of another request) sees 0 internal notes, 0 customer email addresses and 0 requests they do not participate in.
- **SC-004**: An agent with only the Service Desk permission can escalate a request to a configured engineering repository in under 1 minute and at most 3 interactions, without access to that repository's code.
- **SC-005**: 0 outbound requests for remote images reach destinations the instance's outbound policy forbids, and opening a request never loads content from a third-party server.
- **SC-006**: Messages sent to guessed reply addresses (correct repository and request number but wrong or missing secret) are added to existing requests 0% of the time.
- **SC-007**: Customers who request a portal link can see all their requests across desks within 2 minutes, without creating an account.
- **SC-008**: 25% of surveyed administrators who run a separate helpdesk pilot Service Desk within two releases; Halvard and Quayside migrate off their current helpdesk by 2027-06.

## Assumptions

- **Email sender is not identity (deviates from PRD FR-3/FR-9)**: The `From` header can be forged, so email is never posted as a Gitea account nor runs actions as one. Requests and replies from email are authored by the desk bot and attributed to the sender address; a matching verified address only links the request to that account's My requests. Agents replying by email authenticate through Gitea's existing per-account reply addresses.
- **Unguessable reply addresses (deviates from PRD FR-6/FR-7)**: The PRD's `desk-<owner>-<repo>-<index>` and the existing predictable message identifiers would let anyone post to any request and, through FR-8, join it and receive all later replies. Request reply addresses and desk message identifiers therefore include a per-request secret; header-based threading only trusts identifiers carrying it.
- **Explicit escalation targets and a least-privilege bot (deviates from PRD FR-13 and §7.3)**: Adding the bot to the Owners team would give every desk agent indirect administrative reach into every organization repository. Desk agents escalate only to targets chosen by organization owners or the target's admins, and the bot only gets the access needed there. Mirroring engineering comments into internal notes is accepted as the intended way agents follow escalations; choosing a target is consent to that.
- **Remote image fetching follows the outbound address policy (tightens PRD §7.2)**: Downloads use the same allow/block rules as other server-side fetches, and failure placeholders never include response bodies, so the feature cannot be used to read internal services.
- **Desk requests hidden from non-agents everywhere (tightens PRD §7.5)**: The PRD hides them only from the Issues list; to meet G3 for public desk repositories (OpenCairn), every surface applies the agent check, and notifications go only to agents (tightens FR-19).
- **Quoted context is public-only**: Reply emails quote the previous public message, never an internal note (G4).
- **Acknowledgements carry no submitted content** so spoofed senders or Cc lists cannot use the desk to relay content to third parties.
- **Replies to closed requests** are added to the request without reopening it and flagged for agents; automatic closure after inactivity is out of scope for 1.27 (PRD open question 3).
- **Open question 1**: Only agents can edit request titles.
- **Open question 2**: Desk emails use the desk (repository) name as display name; no per-desk override in 1.27.
- **Open question 4**: The tab is labelled "Service Desk", matching the permission name; this is a wording choice that design can change without affecting behavior.
- **Portal link lifetime**: The PRD's 7 days is kept as the default, made single-use to limit damage from forwarded or leaked links.
- **Retention**: Requests follow normal issue lifecycle; deleting a request removes it and its participants. No separate retention policy in 1.27.
- **Instance administrators** can see all requests, as they can see all issues today.
- Out of scope for 1.27 (from PRD non-goals): SLA timers and business hours, live chat, phone and social channels, satisfaction surveys and dashboards beyond FR-039, per-desk custom email domains, automatic or AI triage.
- Dependencies: existing incoming mail (IMAP) pipeline, mailer, attachment storage and limits, captcha settings, teams and repository permissions, audit log, outbound address policy and proxy settings, bot accounts.
