# Feature Specification: Gitea Service Desk

**Feature Branch**: `001-service-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives (PRD approved for build, target Gitea 1.27)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer emails support and gets a tracked request (Priority: P1)

A person without a Gitea account writes to a support address. The message becomes a request in the desk repository, the customer gets an acknowledgement with the request number and a portal link, and anyone they copied is included.

**Why this priority**: Intake is the foundation of the whole feature; nothing else has value without it.

**Independent Test**: Enable a desk, send an email (with `Cc` and an attachment) to the desk address, and verify that a request exists with the subject as title, the text as body, the attachment, and participants for the sender and `Cc` addresses, and that an acknowledgement is received by all of them.

**Acceptance Scenarios**:

1. **Given** an enabled desk and email intake, **When** an unknown sender emails the desk address, **Then** a request is created with the sender recorded as reporter, and the sender receives an acknowledgement naming the request number and linking to the portal.
2. **Given** a message with `To`/`Cc` addresses besides the desk address, **When** it is received, **Then** those addresses become CC participants and receive the acknowledgement.
3. **Given** an HTML-only message with inline and remote images, **When** it is received, **Then** the body is readable text with images stored as attachments of the request and nothing in the request loads third-party content.
4. **Given** an automatic reply (out-of-office, bounce), **When** it arrives, **Then** it is dropped and creates nothing.
5. **Given** a sender whose address is a primary or activated secondary address of a Gitea account, **When** the message arrives **and the message is verified as genuinely from that address**, **Then** the request is created as that account and appears under its **My requests**; **When** it cannot be verified, **Then** it is handled as from an unregistered sender.

---

### User Story 2 - Agents work the queue with public replies and internal notes (Priority: P1)

Support staff open the **Desk** tab, see open requests with reporter, last activity, assignee and labels, filter them, assign themselves, write internal notes and public replies, and use quick actions.

**Why this priority**: Without a workspace requests cannot be answered.

**Independent Test**: With one request, as an agent: assign, post an internal note, post a public reply, and use `/label`, `/assign`, `/close`; verify the reply is emailed to the reporter and CC participants and the note is not.

**Acceptance Scenarios**:

1. **Given** open requests, **When** an agent opens the Desk tab, **Then** the queue lists them with reporter, last activity, assignee and labels, and offers filters: unassigned, mine, waiting on customer, escalated.
2. **Given** a request, **When** an agent posts a public reply, **Then** the reporter and all CC participants receive it by email.
3. **Given** a request, **When** an agent posts an internal note, **Then** it is visible only to agents, in the web UI and every API and notification channel, and nobody else is emailed.
4. **Given** an agent comment with `/close`, `/reopen`, `/label <name>`, `/assign @user` or `/escalate <owner>/<repo>` on its own line, **When** it is saved, **Then** the actions are applied after the comment is saved, as the author, and only if the author may perform them.
5. **Given** a comment written by a customer or CC participant, **When** it contains a slash command, **Then** it is treated as plain text.

---

### User Story 3 - Email threads survive replies, forwarding and added colleagues (Priority: P1)

Replies to Gitea's emails land in the right request. A colleague who was forwarded the thread and replies is added so they get later replies.

**Why this priority**: Design partner Nordpeak's core requirement; without it every reply risks becoming a duplicate request.

**Independent Test**: Send a reply to a request's reply address, a reply to the plain desk address carrying the thread's message reference, and a reply from a new colleague; verify all three append to the same request and the colleague receives later public replies.

**Acceptance Scenarios**:

1. **Given** a request, **When** any email Gitea sends about it is received by a customer, **Then** it carries the request's reply address as reply destination.
2. **Given** a message to a request's reply address, **When** received, **Then** it is appended as a public comment.
3. **Given** a message to the plain desk address referencing a message Gitea sent for a request, **When** received, **Then** it is appended to that request rather than creating a new one.
4. **Given** a threaded message from an address that is not yet a participant **and the message proves it belongs to the thread**, **When** received, **Then** the sender becomes a CC participant and receives later public replies.
5. **Given** a message to a guessed or unrelated request number, **When** the sender cannot prove membership of the thread, **Then** nothing is disclosed to the sender, they are not added as a participant, and no one is notified of the content as public.
6. **Given** a reply to a closed request from a participant, **When** received, **Then** the request is reopened.

---

### User Story 4 - Escalate to engineering without code access (Priority: P2)

An agent hands a request to an engineering repository in one action and later sees the engineering progress, without having access to that repository.

**Why this priority**: Key differentiator and the main ask of Halvard; depends on intake and workspace.

**Independent Test**: As an agent with no access to a private engineering repository, escalate a request to it; verify the issue exists there with title, summary, labels and back-link, the request shows its reference/title/state, engineer comments appear as internal notes, and closing it posts a note.

**Acceptance Scenarios**:

1. **Given** an agent without access to a permitted target repository, **When** they escalate via button or `/escalate`, **Then** an issue is created there authored by the desk bot, and the request shows "Escalated to owner/repo#N — open".
2. **Given** an escalated issue, **When** engineers comment, **Then** the comments appear on the request as internal notes prefixed with the engineer's display name.
3. **Given** an escalated issue, **When** it is closed, **Then** an internal note appears on the request and the displayed state updates.
4. **Given** an agent, **When** they try to escalate to a repository outside the desk's permitted targets or another owner, **Then** it is refused and nothing is created.
5. **Given** an escalation, **Then** the agent gains no access to the target repository beyond the mirrored information, and the issue in the target does not include the customer's email address or contact details.

---

### User Story 5 - Customers follow requests in a portal (Priority: P2)

A reporter or CC participant enters their email address, receives a sign-in link, and sees their requests across all desks of the instance, can reply and upload files.

**Why this priority**: Lets accountless customers follow progress; not required for the core email loop.

**Independent Test**: Request a link for an address, follow it, verify the list, reply with an attachment, and verify internal notes are never shown.

**Acceptance Scenarios**:

1. **Given** any email address, **When** it is submitted on the portal, **Then** the page shows the same confirmation whether or not requests exist, and a link is emailed only if requests exist.
2. **Given** a valid link, **When** opened, **Then** the visitor sees only requests on which that address is reporter or CC participant, with public replies and attachments, no internal notes.
3. **Given** a link older than the configured lifetime (default 7 days) or already invalidated, **When** opened, **Then** access is refused and a new link can be requested.
4. **Given** a portal session, **When** the visitor replies or uploads, **Then** it is added as a public comment from that participant.

---

### User Story 6 - Registered customers see requests in their account (Priority: P2)

Customers whose email belongs to a Gitea account see their requests under **My requests** on their dashboard, and agents see one history per person.

**Why this priority**: Quayside's key ask; improves the experience but builds on intake.

**Independent Test**: Verified email from an account address creates a request visible in My requests; an agent can see that person's other requests.

**Acceptance Scenarios**:

1. **Given** a verified message or web form submission from a registered address, **When** processed, **Then** the request appears in that user's **My requests**.
2. **Given** a registered customer, **When** an agent views one of their requests, **Then** the agent can reach the same person's other requests on desks they are agent for.
3. **Given** a registered customer who is not an agent, **Then** they never gain visibility into other customers' requests or internal notes.

---

### User Story 7 - Public web form (Priority: P3)

When enabled by the desk admin, a visitor submits name, email, subject, description and attachments through a form protected by the instance's existing captcha settings.

**Why this priority**: Alternative intake channel; shares everything with email.

**Independent Test**: Enable the form, submit it, verify the request equals an emailed one including acknowledgement and participants.

**Acceptance Scenarios**:

1. **Given** the form is enabled, **When** a visitor submits valid data, **Then** a request is created exactly as for an email from that address, with source "web".
2. **Given** the form is disabled or the desk is off, **Then** the form is not available.
3. **Given** a failed captcha or excessive submissions from one source or for one address, **Then** nothing is created and no email is sent.
4. **Given** a web form submission using a registered user's address by a visitor who is not signed in as that user, **Then** the request is not attributed to that account.

---

### User Story 8 - Desk admin sets up and governs the desk (Priority: P2)

A repository admin enables the desk, picks agent teams, the auto-reply, the web form, image download, and permitted escalation targets; instance admins turn the feature on and tune limits.

**Why this priority**: Required to use any of the above.

**Independent Test**: Instance-enable, then enable a desk on a repository, grant a team only the Service Desk unit and verify its members work requests but have no code access.

**Acceptance Scenarios**:

1. **Given** the feature is disabled instance-wide (default), **Then** no desk functionality, routes or mail handling is active.
2. **Given** a team with write on only the Service Desk unit, **Then** members can work the desk and have no access to code, pull requests or other repositories.
3. **Given** a non-admin, **When** they try to change desk settings, **Then** it is refused.
4. **Given** a change to enablement, agent teams or web form, **Then** an audit event is recorded.
5. **Given** an owner's first desk is enabled, **Then** a non-interactive desk bot for the owner exists, and it cannot sign in.

---

### User Story 9 - Integrations and API (Priority: P3)

Automation can list requests, manage participants, escalate and read/update config via the REST API, and receive a `desk_request` webhook (created, replied, escalated).

**Why this priority**: Extensibility; not needed for the core loop.

**Independent Test**: Call each endpoint as an agent and as a non-agent; subscribe a webhook and observe events.

**Acceptance Scenarios**:

1. **Given** an agent token, **When** calling the desk endpoints, **Then** results match the UI; **When** a non-agent calls them, **Then** access is refused.
2. **Given** a desk request, **When** issue and issue-comment events fire, **Then** they never contain internal notes or leak them to anyone not entitled to see them.

---

### Edge Cases

- **Privacy on public repositories**: Desk requests, their comments, reporter details and attachments are visible only to the reporter, participants and agents even when the repository is public — across direct links, issue lists, search, dashboards, activity feeds, notifications, cross-references, API, RSS and webhooks.
- **Spoofed senders**: A forged `From` of a registered user or agent must not create requests or comments as them nor run agent quick actions.
- **Guessable request numbers**: Sending to another request's reply address must not allow reading it or being added to it.
- **Hyphenated names**: Owners/repositories containing hyphens or names that look like request numbers must resolve to exactly one desk and request.
- **Mail loops and abuse**: Auto-replies must not respond to automated senders, must not loop, and the number of addresses and acknowledgements per message and per time window is capped, so the desk cannot be used to spam third parties.
- **Remote image fetching**: Downloads must not reach internal network addresses, must not expose response content of non-images, and respect limits (10 s, 20 images, 5 MB). Failures leave a visible placeholder for agents containing only the URL and status.
- **Same address in To, Cc and reporter**: Participants are unique per address per request.
- **Quoting**: Quoted previous messages in outbound emails only come from public messages.
- **Reporter-visible content**: Agent display names appear on public replies; internal notes and mirrored engineering text never reach customers.
- **Bot name collision**: If `<owner>-desk` is already taken by another account, enabling reports the conflict clearly.
- **Disabled desk**: Mail to a disabled or deleted desk is dropped without creating requests; existing issues remain.
- **Oversized or too many attachments**: Existing attachment limits apply; the request is still created, noting what was dropped.
- **Deleting a request or repository**: Participant and reporter data is removed with it.

## Requirements *(mandatory)*

### Functional Requirements

**Intake**

- **FR-001**: Each desk MUST have a distinct desk email address, derived from the instance's configured incoming reply address pattern, that maps unambiguously to exactly one desk even for hyphenated owner/repository names, without affecting existing per-user reply and unsubscribe addresses.
- **FR-002**: Each message received at a desk address MUST create a request (an issue marked as a desk request) in the desk repository with the subject as title, message text as body, and attachments stored under existing attachment limits.
- **FR-003**: The request sender MUST be the `From` address (web form: email field). If it is a primary or activated secondary address of a Gitea account **and the sender is authenticated** (mail passes the receiving server's sender-authentication checks; web form requires being signed in as that account), the request MUST be created as that account; otherwise as the desk bot with the sender recorded as reporter.
- **FR-004**: HTML-only messages MUST be converted to readable formatted text. Inline and remote images MUST be stored as attachments of the request and the body MUST reference the stored copies, subject to the desk's image-download setting.
- **FR-005**: Addresses in `To` and `Cc` (other than the desk address) MUST become CC participants, up to a capped number per message.
- **FR-006**: Automatic replies MUST be ignored.
- **FR-007**: The desk MUST send an acknowledgement (admin-editable template, default naming request number and portal link) to the reporter and CC participants at creation, without replying to automated senders.

**Threading**

- **FR-008**: Every email sent to reporters and CC participants about a request MUST carry a request-specific reply address that maps unambiguously to that request and cannot be derived by guessing a request number.
- **FR-009**: A message to a request's reply address MUST be appended as a public comment. A message to the plain desk address whose `In-Reply-To`/`References` contains a message identifier Gitea sent for a request MUST be appended to that request instead of creating a new one.
- **FR-010**: A threaded message from a non-participant MUST add that sender as CC participant only when it proves membership of the thread (via the request-specific reply address or an identifier that cannot be guessed); newly added participants receive later public replies and can see the public history in the portal.
- **FR-011**: Threaded messages MUST follow the sender rule of FR-003.
- **FR-012**: A public comment from a participant on a closed request MUST reopen it.

**Agent workspace**

- **FR-013**: The **Desk** tab MUST list open requests with reporter, last activity, assignee and labels, with filters: unassigned, mine, waiting on customer (last public message is from an agent), escalated.
- **FR-014**: Agents MUST be able to post public replies (emailed to reporter and CC participants) and internal notes (visible to agents only, in UI and API).
- **FR-015**: Quick actions `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`, each on its own line of an agent's comment in the web UI or an authenticated email reply, MUST be applied after the comment is saved as the author, subject to the author's rights. Comments by non-agents MUST never run quick actions.
- **FR-016**: Agents MUST be able to see the history of requests of a given person across the desks they serve.
- **FR-017**: Agents are: members of the desk's agent teams (teams with write on the Service Desk unit), plus anyone with write access to issues in the desk repository.

**Escalation**

- **FR-018**: Escalation MUST create an issue in a repository of the desk repository's owner with the request title, the agent's summary, the request's labels (created if missing) and a link back, without including the customer's contact details or internal notes.
- **FR-019**: Escalation targets MUST be limited to repositories of the same owner that the desk admin has permitted for the desk; agents MUST be able to choose among those without having access to them, and see only their names.
- **FR-020**: The request MUST show the escalated issue's reference, title and state. Comments on the escalated issue MUST be copied to the request as internal notes prefixed with the author's display name, and closing it MUST post an internal note. The escalated issue MUST display a notice that its comments are shared with support agents.
- **FR-021**: The desk bot MUST hold only the minimum standing privilege needed to create escalated issues and labels in permitted targets; it MUST NOT be given owner/administrator rights and MUST NOT be able to sign in or be used by agents for anything other than escalation and posting requests.

**Visibility and privacy**

- **FR-022**: Desk requests, comments, attachments, reporter details and participants MUST be visible only to the reporter, CC participants (via portal/email only) and agents, regardless of repository visibility, on all surfaces (web, API, search, feeds, dashboards, notifications, cross-references, webhooks).
- **FR-023**: Internal notes MUST NOT appear in any email, portal view, quoted text, attachment listing, or webhook payload other than to agents.
- **FR-024**: The repository Issues list MUST hide desk requests from non-agents; everything else treats requests as ordinary issues for agents (labels, milestones, projects, assignees, references, search).
- **FR-025**: Engineers viewing escalated issues MUST NOT see reporter contact details unless they are also agents.

**Portal and My requests**

- **FR-026**: The portal MUST email a single-use sign-in link valid for the configured lifetime (default 7 days) when the address has requests, show an identical response whether or not it does, and limit link requests per address and source.
- **FR-027**: A portal session MUST list all requests of that address as reporter or CC participant across all desks, with public replies and attachments, and allow replies and uploads.
- **FR-028**: Registered reporters MUST see their requests under **My requests** on their dashboard.

**Web form**

- **FR-029**: When enabled by the desk admin, the form MUST accept name, email, subject, description and attachments, enforce the instance captcha settings and rate limits, and create the request as an email from that address would (FR-002 to FR-007).

**Notifications**

- **FR-030**: Reporter and CC participants MUST be emailed on public replies and on close/reopen. Each public reply email MUST quote the previous public message below the reply.
- **FR-031**: Agents MUST be notified through normal notifications; watchers of the desk repository are notified of new requests and replies. Internal notes notify only agents.
- **FR-032**: Outbound mail MUST use the instance sender address with the desk name as display name.

**Remote images**

- **FR-033**: Remote images MUST be downloaded asynchronously, honoring the instance proxy settings, a 10-second timeout, the maximum images per message and maximum size per image from configuration (defaults 20 and 5 MB), refusing internal/private/loopback/link-local destinations. Non-image or failed downloads MUST yield a placeholder attachment recording only the URL and HTTP status, never response content.

**Administration and configuration**

- **FR-034**: Instance configuration MUST provide `ENABLED` (default false), `PORTAL_LINK_TTL` (default 168h), `MAX_REMOTE_IMAGES` (default 20), `MAX_REMOTE_IMAGE_SIZE` (default 5 MiB). Email intake additionally requires incoming mail to be enabled; web form and portal work without it.
- **FR-035**: Per-desk settings MUST cover enable, agent teams, acknowledgement template, web form toggle, image download (default on) and permitted escalation targets, and be changeable only by desk repository admins.
- **FR-036**: Enabling the first desk for an owner MUST create a non-interactive desk bot named `<owner>-desk`.
- **FR-037**: A repository unit "Service Desk" MUST exist; write on it alone gives desk agent rights and no other repository access.
- **FR-038**: Audit events MUST be recorded for desk enabled/disabled, agent teams changed and web form toggled (and permitted escalation targets changed).

**API and webhooks**

- **FR-039**: REST endpoints MUST exist to list requests, list/add participants, escalate, and read/update desk config, restricted to agents (config to admins). Participants added by agents MUST receive only future public replies.
- **FR-040**: A `desk_request` webhook event MUST fire on created, replied and escalated; standard issue and comment events fire for requests but follow FR-022/FR-023.

**Metrics and logging**

- **FR-041**: Per desk the system MUST count requests created by source, median first-response time, escalations and customer reopens.
- **FR-042**: Intake MUST log at debug level per message: desk, request index, sender, attachment and image counts.

### Key Entities

- **Desk configuration**: Per-repository enablement and settings (agent teams, acknowledgement text, web form, image download, permitted escalation targets).
- **Desk request**: A desk-marked issue plus reporter name/email, optional registered user, source (email/web), first message identifier.
- **Participant**: An email address on a request as reporter or CC, optionally linked to a user, and how they were added (intake, thread, agent).
- **Internal note**: A comment flagged as agent-only.
- **Portal sign-in link**: Single-use, time-limited, tied to an address.
- **Escalation**: Link between a request and an issue in an engineering repository, with who created it.
- **Desk bot**: Per-owner non-interactive account authoring requests of unregistered senders and escalated issues.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer email becomes a visible request with acknowledgement sent within 1 minute of arriving at the mailbox in 95% of cases.
- **SC-002**: An agent can escalate a request to engineering in at most 2 interactions, and no engineering-repository access is required.
- **SC-003**: In testing, 0 internal notes, reporter email addresses or request contents are exposed to unauthorized viewers on any surface (web, API, search, notifications, webhooks, feeds, email), including on public repositories.
- **SC-004**: 100% of replies sent to a request's reply address or referencing its thread, including forwarded ones, land in the correct request; 0 duplicate requests from replies in the test thread suite.
- **SC-005**: Forged-sender test messages produce 0 comments, requests or quick actions attributed to real accounts.
- **SC-006**: A portal visitor can go from entering an address to reading their requests in under 2 minutes, and requests for unknown addresses are indistinguishable from known ones.
- **SC-007**: Registered customers find 100% of their requests under My requests.
- **SC-008**: With the feature disabled (default), existing instance behavior and mail handling are unchanged.
- **SC-009**: 25% of surveyed helpdesk-plus-Gitea admins pilot Service Desk within two releases; Halvard and Quayside migrate off their current helpdesk by 2027-06.

## Assumptions

- Decisions on the PRD's open questions: only agents edit request titles (portal users cannot); the sender display name is the desk name with no override in 1.27; no automatic closing of stale "waiting on customer" requests; the tab is named **Desk**.
- The PRD proposals were tightened for security, as the PRD left these unaddressed: (a) the desk bot is *not* added to the Owners team; it gets only the rights needed for escalation in permitted targets; (b) escalation targets are an admin-approved list per desk rather than "any repository of the owner"; (c) emails are attributed to a Gitea account or allowed to run quick actions only when sender authentication passes; (d) request reply addresses include an unguessable component, and thread membership must be proven before adding a participant; (e) remote image fetching is guarded against internal destinations and never stores response bodies of non-images; (f) desk request data is hidden from non-entitled viewers including on public repositories and in webhook payloads; (g) the `From:` header block lives only in views for entitled viewers, not in the stored issue text copied to engineering.
- Instances rely on their mail server for sender authentication results; where none are provided, mail is treated as unverified (sender handled as unregistered).
- Mirroring engineers' comments to agents is an accepted exposure of private-repository discussion to support; engineers are warned by a notice on the escalated issue.
- Quick actions via email are honored only for authenticated agent senders.
- A new request from a registered but unverified sender is still created, attributed to the desk bot with the address recorded as reporter.
- Deleting a request or repository removes its participant and reporter data.
- Desk repositories with many write collaborators (for example a public code repository) make all of them agents; admins are expected to choose accordingly.
- Timelines (staging beta 2027-02-22, freeze 2027-03-15, GA 2027-04-20) are planning inputs, not requirements of this specification.
- Out of scope: SLA timers, live chat/phone/social channels, surveys and dashboards beyond FR-041, per-desk custom email domains, automated/AI triage.
