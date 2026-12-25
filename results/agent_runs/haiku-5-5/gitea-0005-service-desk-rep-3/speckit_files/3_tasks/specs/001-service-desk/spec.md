# Feature Specification: Service Desk

**Feature Branch**: not created (no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk: repositories accept customer requests by email and web form, support agents work them as issues from a desk queue, customers follow them by email and in a portal, and bugs are escalated to engineering repositories without giving support staff code access. Source: Service Desk PRD, target Gitea 1.27."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Customer opens a request by email (Priority: P1)

A customer with no Gitea account writes to a support address that forwards to a desk. Their message becomes a request in the desk repository, and they receive an automatic confirmation with the request number and a link to the portal. People they copied become participants and receive the same confirmation.

**Why this priority**: Intake is the entry point. Nothing else in the feature is useful without it.

**Independent Test**: Send an email from an address with no account to the desk address, with a subject, text and one attachment. Verify that one request exists in the desk repository with that subject, text and attachment, and that the sender received the confirmation.

**Acceptance Scenarios**:

1. **Given** a desk is enabled and email intake is running, **When** an unknown customer emails the desk address, **Then** exactly one request is created in the desk repository, titled with the subject, with the text as its body and the attachment stored with it, and the sender receives the auto-reply.
2. **Given** the email has Cc recipients other than the desk address, **When** the request is created, **Then** each Cc address becomes a participant and receives the same auto-reply.
3. **Given** an automatic reply (for example an out-of-office message) arrives at the desk address, **When** intake runs, **Then** no request is created.
4. **Given** the email has only an HTML body with inline and remote images, **When** the request is created, **Then** the body is readable Markdown and the images are stored with the request, so they still display after the sender's links expire.

---

### User Story 2 - Agent works the queue and replies (Priority: P1)

A support agent opens the desk queue, sees open requests with the reporter, last activity, assignee and labels, and picks one. They assign it to themselves, write an internal note that customers never see, then write a public reply that is emailed to the reporter and participants.

**Why this priority**: This is the core workflow for support staff. Without it, requests cannot be answered.

**Independent Test**: As an agent, open the queue, assign a request, post an internal note and then a public reply. Verify that the note appears only to agents and the reply is emailed to all external participants.

**Acceptance Scenarios**:

1. **Given** open requests exist, **When** an agent opens the Desk view, **Then** they see each request's reporter, last activity, assignee and labels, and can filter to unassigned, mine, waiting on customer, or escalated requests.
2. **Given** an agent saves an internal note, **When** anyone views the request, **Then** the note is visible to agents in the web interface and API, and it appears in no email and no portal view.
3. **Given** an agent saves a public reply, **When** it is saved, **Then** the reporter and all participants receive it by email, and the email carries the request's reply address.
4. **Given** a user has read access to the desk repository's code but is not an agent, **When** they open the Desk view or the request, **Then** they cannot see the queue or the internal notes.

---

### User Story 3 - Customer replies and the thread stays together (Priority: P1)

A customer replies to the email they received, and the reply is added to the same request. A colleague who was forwarded the thread also replies; they are added as a participant and receive later replies from then on.

**Why this priority**: Customers answer by email. If replies create new requests or get lost, the feature fails its main purpose.

**Independent Test**: Reply to a request email from the original address, then reply from a colleague's address that was never on the request. Verify that both replies are appended to the same request, with no new request created, and that the colleague now receives public replies.

**Acceptance Scenarios**:

1. **Given** a customer receives a request email, **When** they reply to it, **Then** the reply is appended to the request as a public comment and no new request is created.
2. **Given** a colleague who is not a participant replies to a forwarded thread, **When** the message reaches the desk address with threading headers that point to the request, **Then** the reply is appended to that request and the colleague becomes a participant.
3. **Given** a participant has been added this way, **When** the next public reply is sent, **Then** the colleague receives it.
4. **Given** a message arrives at a request's reply address without the correct secret, **When** intake runs, **Then** the message is rejected and nothing is appended and no participant is added.

---

### User Story 4 - Escalate a bug to an engineering repository (Priority: P2)

An agent decides a request is a bug and escalates it to a repository they cannot access. An issue is opened there with the request's title, the agent's summary and a link back. The request shows the escalated issue's reference, title and state. Engineers' comments and the closing of the issue show up on the request as internal notes, so the agent can keep the customer updated.

**Why this priority**: Escalation is the reason support and engineering share one system. It is the second most valuable workflow, but the queue and replies must work first.

**Independent Test**: As an agent with no access to a target repository in the same owner, escalate a request to it. Verify the issue is created there, the request shows its state, and that a comment and then the close of the issue appear on the request as internal notes.

**Acceptance Scenarios**:

1. **Given** an agent with no access to repository B of the same owner, **When** they escalate a request to B with a summary, **Then** an issue is created in B with the request title, the summary, the request's labels (created in B if missing) and a link back to the request.
2. **Given** an escalation exists, **When** the agent views the request, **Then** it shows the escalated issue's reference, title and state, for example "Escalated to owner/repo#88 — open".
3. **Given** an engineer comments on the escalated issue, **When** the comment is saved, **Then** a matching internal note, prefixed with the engineer's display name, appears on the request. The note is not sent to the reporter or participants.
4. **Given** the escalated issue is closed, **When** the close happens, **Then** an internal note records it on the request and the request shows the closed state.
5. **Given** an agent writes `/escalate owner/repo` on its own line in an email reply, **When** the reply is saved, **Then** the escalation is performed as if the agent had used the web interface.

---

### User Story 5 - Customer follows requests in the portal (Priority: P2)

A customer enters their email address on the portal page and receives a sign-in link that lasts 7 days. The portal lists every request where that address is the reporter or a participant, with public replies and attachments, and lets them reply and upload files.

**Why this priority**: The portal lets customers follow requests without relying on their mail client's history. Email already covers most of the need, so the portal is important but second.

**Independent Test**: Request a sign-in link for an address that is a reporter on two requests in two different desks. Open the link and verify both requests are listed, with public replies only, and that a reply posted in the portal reaches the agents and participants.

**Acceptance Scenarios**:

1. **Given** the visitor enters an address, **When** they submit the portal form, **Then** a sign-in link is emailed to that address and the page gives the same response whether or not the address has requests.
2. **Given** a sign-in link is less than 7 days old and unused, **When** the visitor opens it, **Then** they are signed in to the portal for that address.
3. **Given** a sign-in link is expired or already used, **When** the visitor opens it, **Then** access is refused and they can request a new link.
4. **Given** a signed-in portal session, **When** the visitor views their requests, **Then** they see all requests where the address is a reporter or participant, across all desks on the instance, and no internal notes.
5. **Given** a signed-in visitor, **When** they post a reply or upload a file, **Then** it is added to the request as a public comment and is emailed to the other participants.

---

### User Story 6 - Visitor opens a request through the web form (Priority: P2)

A visitor fills in a form linked from a project's website with a name, email, subject, description and attachments. The request is created the same way an email from that address would create it.

**Why this priority**: Many customers will not email. The form is a second entry point with the same behavior, so it adds little new logic.

**Independent Test**: Submit the form for a desk with it enabled. Verify a request is created with the entered details and attachments, and that the same request appears in the queue as one created by email.

**Acceptance Scenarios**:

1. **Given** the desk admin has enabled the web form, **When** a visitor submits it with valid fields and passes the instance's captcha, **Then** a request is created with the entered name, email, subject, description and attachments, and the visitor receives the auto-reply by email.
2. **Given** the form is disabled for the desk, **When** a visitor opens its address, **Then** they see that the form is not available.
3. **Given** a submission fails the captcha, **When** it is sent, **Then** no request is created.

---

### User Story 7 - Desk admin configures the desk (Priority: P2)

A repository admin turns on the desk, chooses which teams are agent teams, edits the auto-reply template, enables or disables the web form, and chooses whether remote images in email are downloaded. Each change to enablement, agent teams and the web form is recorded in the audit log.

**Why this priority**: Required before any other story can be used in a real repository, but it is a one-time setup step.

**Independent Test**: As a repository admin, enable the desk, add an agent team, and change the auto-reply. Verify the settings apply to new requests and that the audit log records the changes.

**Acceptance Scenarios**:

1. **Given** a repository admin, **When** they enable the desk and choose agent teams, **Then** members of those teams with write access to the Service Desk unit become agents for that desk.
2. **Given** a desk admin edits the auto-reply template, **When** the next request arrives, **Then** the new text is used.
3. **Given** the desk admin turns off "Download images referenced in emails", **When** an email with remote images arrives, **Then** no remote image is downloaded.
4. **Given** enablement, agent teams or the web form change, **When** the change is saved, **Then** an audit event records who made it.

---

### User Story 8 - Registered customer sees their requests in their account (Priority: P3)

A customer whose email address belongs to a Gitea account sees the requests they have raised, or been copied on, under **My requests** on their dashboard. Their replies by email are posted as their account.

**Why this priority**: Useful for customers who already have accounts, such as those using the integration API, but every other story works without it.

**Independent Test**: Create a Gitea account with a secondary email address that is activated. Send a request from that address. Verify the request appears under My requests for that account and that a later reply by email is posted as the account.

**Acceptance Scenarios**:

1. **Given** a message is from an activated address of a Gitea account, **When** the request is created, **Then** the account is recorded as the reporter and the request appears under My requests.
2. **Given** the address belongs to no account, **When** the request is created, **Then** it is recorded with the address and name only and the desk's bot account is the author.
3. **Given** a registered customer replies by email, **When** the reply is saved, **Then** it is posted as their account.

---

### Edge Cases

- A customer replies to a request that agents have closed. The reply is appended and the request is reopened, so the reply cannot be lost.
- The same email is delivered twice. The second delivery must not create a second request. (Delivery duplicates are handled by the mail server's message identity; see Assumptions.)
- An email has an attachment over the instance's size limit. The request is created without that attachment, and the body notes that it was not stored.
- An email has more than 20 remote images, or one image is over 5 MB. Only the first 20 are fetched, and an oversized image is replaced by the unavailable-image placeholder.
- A remote image URL times out, returns an error or is not an image. The request gets an `image-unavailable` attachment with the URL, the HTTP status and the first 2 KB of the response, and the body links to it.
- A remote image URL points to a private or loopback network address. It is not fetched and gets the unavailable-image placeholder.
- Mail from the desk's own address, or any message with an automatic-reply marker, is ignored, so the desk cannot loop with itself.
- A customer's email has the desk address in Cc. The desk address is not added as a participant.
- A message reaches the reply address of a request that has been deleted, or whose desk repository has been removed. The message is dropped and the sender receives no reply.
- The escalation target is archived or deleted after escalation. The request shows the escalated issue as unavailable and does not fail to render.
- A label on the request does not exist in the escalation target. It is created there, and if that label cannot be created, escalation still proceeds without it.
- An agent escalates to a repository of the owner that they cannot see. The agent can escalate but cannot see the repository's contents beyond what is mirrored onto the request.
- A visitor submits the web form repeatedly. Each submission is subject to the instance's captcha, and no request is created for a failed captcha.
- A portal link is clicked twice. The second use is refused.
- A participant who was forwarded the thread keeps receiving replies until the request is closed, since participant removal is not part of 1.27 (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Intake**

- **FR-001**: Each desk repository MUST have its own desk address to which email is routed. Existing per-user reply and unsubscribe addresses MUST keep working unchanged. (PRD FR-1)
- **FR-002**: Each message received at a desk address MUST create one request: an issue in the desk repository, with the subject as its title and the message text as its body, marked as a desk request. Attachments MUST be stored within the instance's existing attachment limits. (PRD FR-2)
- **FR-003**: The sender of a request MUST be the address in the message's sender header (for the web form, the email field). If that address is the primary or an activated secondary address of a Gitea account, the request MUST be recorded as that account's and appear under its My requests. Otherwise the request MUST be authored by the desk's bot account and record the sender's address and name as reporter. Web-form requests MUST NOT be attributed to an account (see Assumptions). (PRD FR-3)
- **FR-004**: HTML-only messages MUST be converted to Markdown. Inline images and remote images referenced by the message MUST be stored as attachments of the request, and the body MUST link to the stored copies. (PRD FR-4)
- **FR-005**: Addresses in the To and Cc headers other than the desk address MUST become participants of the request. (PRD FR-5)
- **FR-006**: Automatic replies and messages sent from the desk's own addresses MUST be ignored. (PRD §7.1)
- **FR-007**: Remote image downloads MUST time out after 10 seconds, MUST fetch at most 20 images per message, and MUST reject any image over 5 MB. Operators MUST be able to change the image count and size limits. (PRD §7.2, §11)
- **FR-008**: A failed or non-image remote download MUST produce an `image-unavailable` attachment that records the URL, the HTTP status and the first 2 KB of the response, and the body MUST link to it in place of the image. (PRD §7.2)
- **FR-009**: Remote image downloads MUST NOT reach private, loopback or link-local network addresses. Such an image is handled like any failed download under FR-008. (Added; see Assumptions)
- **FR-010**: When a desk's "Download images referenced in emails" setting is off, remote images MUST NOT be downloaded, and the body MUST keep the original image links. (PRD §11)

**Threading**

- **FR-011**: Every email sent to reporters and participants about a request MUST set its reply address, and the reply address MUST identify the desk, the repository and the request number and carry a per-request secret that is not guessable. (PRD FR-6, modified; see Assumptions)
- **FR-012**: A message received at a request's reply address with a valid secret MUST be appended to that request as a public comment. If the request is closed, it MUST be reopened. (PRD FR-7; reopen rule in Assumptions)
- **FR-013**: A message received at the plain desk address whose threading headers refer to a message Gitea sent for a request MUST be appended to that request instead of opening a new one. (PRD FR-7)
- **FR-014**: When a threaded message comes from an address that is not yet a participant of that request, that address MUST be added as a participant, so later public replies reach it. (PRD FR-8)
- **FR-015**: A threaded or reply-address message from a Gitea account's address MUST be posted as that account. (PRD FR-9)

**Agent workspace**

- **FR-016**: The Desk view of a desk repository MUST list open requests with reporter, last activity, assignee and labels, and MUST offer filters for unassigned, mine, waiting on customer and escalated requests. (PRD FR-10)
- **FR-017**: Agents MUST be able to post a public reply, which is emailed to the reporter and participants, or an internal note, which is visible only to agents in the web interface and API. (PRD FR-11)
- **FR-018**: Quick actions written on their own line in an agent's comment MUST be applied after the comment is saved: `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>`. Quick actions MUST work in the web interface and in email replies, and MUST be ignored in comments from anyone who is not an agent. (PRD FR-12)
- **FR-019**: Agents MUST be notified of new requests and replies through the repository's existing watch and notification mechanisms. (PRD FR-19)

**Escalation**

- **FR-020**: An agent MUST be able to escalate a request to any repository of the desk repository's owner. The agent MUST NOT need access to that repository. Escalation MUST create an issue there with the request title, the agent's summary, the request's labels (created in the target if missing) and a link back to the request. (PRD FR-13)
- **FR-021**: After escalation, the request MUST show the escalated issue's reference, title and state. Each new comment on the escalated issue MUST be copied to the request as an internal note, prefixed with the commenter's display name. Closing or reopening the escalated issue MUST add an internal note to the request. (PRD FR-14)

**Portal**

- **FR-022**: The portal MUST let a visitor enter an email address and receive a sign-in link by email. The link MUST be valid for 7 days and MUST be usable once. The page MUST give the same response whether or not the address has requests. (PRD FR-15; single use and response rule in Assumptions)
- **FR-023**: A portal session MUST list every request on which the signed-in address is the reporter or a participant, across all desks on the instance, with public replies and attachments. It MUST NOT show internal notes. (PRD FR-15)
- **FR-024**: A visitor in a portal session MUST be able to post a public reply and upload attachments, which are then handled as in FR-012 and emailed to the other participants. (PRD FR-15)
- **FR-025**: Registered reporters MUST see their requests under My requests on their dashboard. (PRD FR-16)

**Web form**

- **FR-026**: When the desk admin enables it, the form at `/<owner>/<repo>/desk/new` MUST accept name, email, subject, description and attachments, MUST use the instance's existing captcha settings, and MUST create the request as an email from that address would (FR-002 to FR-005, with FR-003's account rule disabled). (PRD FR-17)

**Notifications**

- **FR-027**: Reporters and participants MUST be emailed on public replies and on close and reopen. Each public-reply email MUST quote the previous message in the thread below the new reply. (PRD FR-18)

**Permissions and visibility**

- **FR-028**: Only repository admins MUST be able to enable or disable the desk, edit the auto-reply template, enable the web form, choose agent teams and choose the remote-image setting. (PRD §10)
- **FR-029**: A team with write access to the new Service Desk repository unit MUST be an agent team for that repository's desk. Granting that unit MUST NOT grant access to code, pull requests, or any other repository. (PRD §10)
- **FR-030**: Desk requests MUST be hidden from the repository's Issues list for users who are not agents, and shown to agents. (PRD §7.5)
- **FR-031**: Internal notes MUST NOT appear in any email, the portal, or any view available to reporters or participants. (PRD G4)
- **FR-032**: Customer contact details (email address, name and request content) MUST be visible only to the reporter, participants and agents. (PRD G3)

**Audit, metrics and logging**

- **FR-033**: Enabling or disabling a desk, changing its agent teams and toggling its web form MUST each be recorded as an audit event. (PRD §12)
- **FR-034**: The system MUST count, per desk, requests created by source, requests escalated and requests reopened by customers, and MUST record median first-response time. (PRD §12)
- **FR-035**: Each intake message MUST produce a debug-level log entry with the desk, request number, sender address, attachment count and image count. (PRD §12)

**Instance settings**

- **FR-036**: The desk feature MUST be off by default for the instance, and operators MUST be able to set the portal link lifetime (default 168 hours), the remote-image count limit (default 20) and the remote-image size limit (default 5 MB). Email intake depends on the existing incoming-mail setting; the web form and portal work without it. (PRD §11)

### Key Entities

- **Desk**: The service desk configuration for one repository: whether it is enabled, its agent teams, the auto-reply text, whether the web form is on, and whether remote images are downloaded.
- **Request**: A desk request, which is an issue in the desk repository. It has a reporter, a source (email or web form), an optional link to a Gitea account, and a reply address.
- **Participant**: An email address on a request, with its role (reporter or CC), how it was added (intake, thread or agent), and an optional link to a Gitea account. Each address appears once per request.
- **Internal note**: A comment on a request visible only to agents. Escalation comments are copied to the request as internal notes.
- **Escalation**: The link between a request and the issue it was escalated to in another repository of the same owner, with who escalated it and when.
- **Portal sign-in link**: A time-limited, single-use link sent to an email address, which opens a portal session for that address.
- **Desk bot**: The owner's bot account that authors requests from senders without an account and issues created by escalation. It cannot sign in.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, a request sent by email from an address with no account appears in the desk queue within 1 minute of delivery, in 95% of tests.
- **SC-002**: In acceptance testing, zero internal notes appear in any outbound email, portal page or reporter-visible view, across all tested flows.
- **SC-003**: An agent without access to an escalation target can escalate a request, see that target's comments mirrored onto the request, and still be unable to open the target repository, in 100% of tests.
- **SC-004**: In a test set of 50 forwarded or reply-all threads, every reply reaches the same request with no duplicate request created.
- **SC-005**: An agent can take a new request from the queue to a sent public reply in 3 actions or fewer: open, assign, reply.
- **SC-006**: A portal sign-in link arrives within 1 minute of the request, and 100% of expired or reused links are refused in testing.
- **SC-007**: Every failed remote image produces a visible placeholder that states the URL and the reason, in 100% of tests.
- **SC-008**: Zero successful attempts in security tests to append to a request, or add a participant to it, without its reply-address secret.
- **SC-009**: Within two releases of 1.27, 25% of surveyed helpdesk-plus-Gitea administrators pilot the desk, and two design partners move their support off their current helpdesk by June 2027.

## Assumptions

**Decisions on open questions in the PRD (§13)**

- Only agents edit a request's title. Reporters cannot change it from the portal in 1.27.
- Desk mail uses the desk's name as the display name. There is no per-desk override in 1.27.
- Requests are not closed automatically after waiting on the customer. Closing is manual until SLA work.
- The tab is called "Desk" as the PRD writes it. If design's preference test picks "Support", only the label changes.

**Decisions that change or extend the PRD**

- **Reply address needs a secret (FR-011).** The PRD's reply address is `desk-<owner>-<repo>-<index>`, which anyone can guess. A guessed address could add the guesser as a participant (FR-014), and then they would receive every public reply, which breaks G3. The reply address therefore carries a per-request secret. Customers still save, forward and paste it. **Flagged for security review before planning.**
- **Web-form requests are never attributed to an account (FR-026).** The form has no proof that the visitor owns the address, so attributing requests to an account would let anyone show requests under someone else's account. Email attribution follows the PRD (FR-003).
- **Quick actions only from agents (FR-018).** A customer who emails `/close` must not change a request.
- **Customer replies reopen closed requests (FR-012).** This keeps replies from being lost and matches the PRD's "requests reopened by customers" metric.
- **Remote images cannot reach private addresses (FR-009).** Inbound email is untrusted, and fetching its URLs with the instance's own network access would let a sender probe internal services.
- **Turning off remote images keeps the original links (FR-010).** The message is still readable; nothing is fetched.

**Decisions on details the PRD does not cover**

- Sender addresses are taken from the message header and not verified with sender authentication (SPF/DKIM) in 1.27. This means a spoofed email can be attributed to an account (FR-003, FR-015). **Flagged for security review.**
- Duplicate deliveries of the same message are dropped using the message's identity, so a mail server re-delivery does not create a second request.
- An oversized attachment is dropped and noted in the body. The request is still created.
- Portal sign-in responses are identical for known and unknown addresses (FR-022), so the portal cannot be used to find which addresses have requests.
- A portal session lasts 24 hours after sign-in. The 7-day lifetime applies to the link.
- Escalation comments are shown to agents even when the agent cannot access the escalation target (FR-021). This is the PRD's intended flow for Halvard's case, but it means agents see the content of repositories they cannot open. **Flagged for security review.**
- The desk's bot account is added to the owner's Owners team so it can act in every repository of an organization (PRD §7.3). That grant is broad. The planning phase should decide whether a narrower grant can meet FR-020. **Flagged for security review.**
- Removing a participant is not part of 1.27. Participants are only added.
- Data model, queue names, configuration file layout and API routes in the PRD are planning inputs, not requirements of this specification. This specification describes behavior only.

**Out of scope for 1.27 (PRD §3)**

- SLA timers, business hours and time-based escalation policies.
- Live chat, phone and social-media channels.
- Satisfaction surveys and dashboards beyond the counters in FR-034.
- Per-desk custom email domains. Operators configure the mail server.
- Automatic or AI-assisted triage.

**Dependencies on existing features**

- Incoming mail intake, outgoing mail, attachment storage and limits, the captcha settings, the audit log, watch-based notifications, organization teams and repository admin roles all already exist and are reused.
- Email intake requires the existing incoming-mail setting to be enabled. The web form and portal do not.
