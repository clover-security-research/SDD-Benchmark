# Feature Specification: Gitea Service Desk

**Feature Branch**: None assigned

**Created**: 2026-12-09

**Status**: Draft for Gitea 1.27

**Input**: Approved Gitea Service Desk PRD for account-free email and web intake, customer follow-up, and engineering escalation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and follow a request by email (Priority: P1)

A customer emails support and continues the conversation from their mail client. Colleagues can join through CC or a forwarded thread.

**Why this priority**: Email intake replaces the shared mailbox and gives customers a single conversation without creating an account.

**Independent Test**: Send a message with a CC and attachment, then reply through the request address and the desk address.

**Acceptance Scenarios**:

1. Given an enabled email desk, when an external customer emails it with a subject, body, file and CC, then one issue appears in the desk with those details and both participants receive an acknowledgement with its reference and a portal link.
2. Given an acknowledgement, when the original reporter replies or a forwarded recipient writes to the request's reply address, then both messages join the same request and the colleague receives subsequent updates.
3. Given a reply sent to the desk address with a reference to a message Gitea sent for that desk, when it arrives, then the reply joins the original request. An unrelated message to that address starts a new request.
4. Given a message with an activated account address or an HTML-only body with images, when it is processed, then verified identity is attributed correctly and the rendered request uses stored image copies or unavailable notices.

### User Story 2 - Work a confidential support queue (Priority: P1)

An agent sorts incoming work, assigns a request, makes an internal note and sends a customer-visible reply.

**Why this priority**: Agents need a shared workflow and a reliable boundary between staff discussion and customer communication.

**Independent Test**: Work a request in a public repository as an agent, then inspect it as a participant and as a repository reader.

**Acceptance Scenarios**:

1. Given open requests with different assignees, labels and states, when an agent opens Desk, then reporter, last activity, assignee and labels are visible and the four queue filters return matching requests.
2. Given a private note followed by a public reply, when participants open the portal or read their email, then they see the public reply and its permitted context only. The note and its attachments remain available to agents.
3. Given a permitted agent command entered on its own line in a web comment or authenticated email reply, when the comment is saved, then the action takes effect. The same command from a customer has no effect.
4. Given a non-agent repository watcher, when a desk request arrives or receives replies, then issue views, discovery, notifications and integrations reveal no restricted information.

### User Story 3 - Escalate without repository access (Priority: P2)

A support agent files a bug in the owner's engineering repository and follows progress from the desk.

**Why this priority**: Support can hand off work and keep customers informed without access to engineering repositories.

**Independent Test**: Escalate to a private repository using a desk-only agent, then comment on and close the issue as an engineer.

**Acceptance Scenarios**:

1. Given an agent without access to the target and an eligible repository under the same owner, when the agent escalates with a summary, then a linked issue appears with the approved title, summary and labels and the desk shows its reference, title and state.
2. Given a linked issue, when an engineer comments, closes or reopens it, then the desk reflects the state and records engineering activity privately. The customer thread receives no engineering content.
3. Given a valid escalation command from a permitted email sender, when the comment is saved, then the same handoff occurs. An out-of-owner target is rejected.

### User Story 4 - Follow requests in the portal or dashboard (Priority: P2)

A reporter or CC participant signs in by email to view their public conversation and add information. Registered reporters can also find their history from their dashboard.

**Why this priority**: Customers need a history across desks that survives lost email threads.

**Independent Test**: Seed requests across desks for two addresses and sign in with one address.

**Acceptance Scenarios**:

1. Given a valid email sign-in link, when the recipient uses it, then the portal lists all and only requests matching that address as reporter or CC, and allows public replies and file uploads.
2. Given an expired or used link, when it is presented, then no session opens. A signed-in participant who opens another request's direct link is denied access.
3. Given requests associated with a registered reporter's verified addresses, when they open **My requests**, then they can open their own request history without agent permissions.

### User Story 5 - Offer a web form (Priority: P2)

A repository admin publishes a support form so visitors can submit requests without an email client or account.

**Why this priority**: Desks can accept structured browser submissions, including on instances without incoming mail.

**Independent Test**: Enable a desk and its web form with incoming mail disabled and submit as a signed-out visitor.

**Acceptance Scenarios**:

1. Given an enabled form, when a visitor supplies name, email, subject, description and an allowed file and passes any configured CAPTCHA, then the request reaches the same queue as an email request and the visitor can receive an acknowledgement and follow it through the portal.
2. Given a disabled form or a failed CAPTCHA, when the visitor attempts submission, then no request is created.

### Edge Cases

- Automatic email responses are ignored. Reprocessing an already accepted message with the same message identifier in the same desk does not create a second issue or comment.
- A request-specific address takes precedence over thread headers. The plain desk address uses the first known same-desk match in In-Reply-To, then the newest known same-desk match in References. Unknown or conflicting references cannot link requests across desks. Invalid or ambiguous desk addresses cannot route to an unrelated request.
- A repeated participant address receives one notification. The desk, its forwarding aliases known to the operator, and the request's own reply address are excluded from participant delivery.
- A missing or oversized attachment follows existing upload limits. A failed image fetch leaves the request readable and adds an unavailable notice within the applicable limits.
- An unavailable escalation destination leaves the desk request usable and gives the agent an error. Retrying a completed escalation returns the existing link.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators MUST be able to enable Service Desk instance-wide, default off. Repository admins MUST be able to enable it for a public or private repository, select agent teams, edit the acknowledgement template and toggle the form and remote images. Email intake requires incoming mail. The form and portal require outgoing mail for customer email and work independently of incoming mail.
- **FR-002**: Each email desk MUST have an address based on the configured reply address with `desk-<owner>-<repo>` in its token position. Customer request mail MUST use `desk-<owner>-<repo>-<index>` in the same position as Reply-To and use the configured instance sender with the desk name as display name. Existing personal replies and unsubscribe links keep working.
- **FR-003**: A new message MUST become a confidential repository issue with the subject, message text, source and reporter, using existing attachment limits. Initial To and Cc recipients other than desk routing addresses MUST be included as participants. The reporter and those participants MUST receive the acknowledgement with the request reference and a route to portal sign-in.
- **FR-004**: The email From address or form email field MUST identify the claimed reporter. A verified match to an account's primary or activated secondary address MUST attribute the request or reply to that account. Other senders MUST be represented by a non-sign-in owner desk bot with the claimed name and address recorded for support.
- **FR-005**: HTML-only email MUST render as Markdown with inline image parts and eligible remote images stored as request attachments. Remote images are enabled by default per desk, honor instance proxy settings and are retrieved independently of request creation. Instance defaults are 20 images per message and 5 MB per image, with a 10-second timeout per fetch. Failed or skipped images MUST have a local unavailable notice. Viewing the request MUST cause no remote image loads in the browser.
- **FR-006**: Mail to a request reply address MUST append to that request. Mail to the plain desk address MUST append when it references a recognized outgoing message from the same desk thread. A new sender on a threaded message MUST become a CC participant and receive subsequent public updates, subject to the identity and access rules below.
- **FR-007**: Desk agents MUST include people with write access to repository issues and organization teams granted write access to the repository's Service Desk unit. A grant limited to that unit MUST let agents work the desk without granting code, pull request or other repository access. Repository admins manage the desk and its grants.
- **FR-008**: The Desk tab MUST show open requests with reporter, last activity, assignee and labels. It MUST support unassigned, mine, waiting on customer and escalated filters. Agents MUST be able to assign and label requests, change their state and post either public replies or internal notes.
- **FR-009**: After saving an authorized agent comment, the desk MUST apply standalone `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` actions from web or email. Quoted history and participant comments MUST have no command authority.
- **FR-010**: Agents MUST be able to escalate to any issue-enabled repository of the same owner, including private repositories they cannot open. The desk bot MUST create the issue and missing labels using the approved request title, agent summary and approved labels, with a permission-checked back-link. Eligible repositories created after desk setup MUST also be selectable.
- **FR-011**: The desk MUST display the linked issue reference, title and current state to agents. Engineering comments and close/reopen events MUST appear as internal notes attributed to their engineering author through the bot. Engineering activity MUST NOT change the customer's request state automatically.
- **FR-012**: At `/-/desk/portal`, visitors MUST be able to request a single-use sign-in link valid for seven days by default, configurable by the operator. The request response MUST be the same for addresses with and without matching requests. A verified address MUST see only its reporter and CC requests across desks, with public replies, attachments and the ability to reply and upload files.
- **FR-013**: Registered reporters MUST see their requests under **My requests**. Agents MUST be able to see one customer history for verified addresses associated with the same account within their authorized desks.
- **FR-014**: When enabled, `/<owner>/<repo>/desk/new` MUST accept name, email, subject, description and attachments using the instance CAPTCHA settings, and create a request with the same visibility, attachment rules and acknowledgement as an email submission.
- **FR-015**: The reporter and CC participants MUST receive email for public agent replies and close/reopen events. Public reply emails MUST quote the preceding customer-visible message when one exists. Authorized watchers MUST receive normal new-request and reply notifications.
- **FR-016**: Desk requests MUST support ordinary issue labels, milestones, projects, assignees, references, search, issue integration and notifications within the request's access rules. Desk request listing, participant listing and addition, escalation, and desk configuration MUST be available to authorized integration clients. Existing issue and comment integrations MUST respect desk permissions. Authorized integrations MUST be able to subscribe to desk request creation, public reply and escalation, as well as applicable existing issue and comment events.
- **FR-017**: Request data MUST be visible only to desk agents and authorized reporter/CC participants. Internal notes and their attachments MUST be visible only to agents, including through issue and desk integrations. Apply these rules to direct links, lists, search, projects, references, exports, notifications, integration deliveries and attachments, on public and private repositories. Engineering membership alone grants no access to the original request.
- **FR-018**: Operators MUST have per-desk counts for creation by source, escalations and customer reopens, plus median time from creation to first public agent reply. Desk enable/disable, agent team changes and form toggles MUST be audited. Restricted diagnostic logs MUST record the desk, issue index, sender and attachment/image counts for intake.
- **FR-019**: Release documentation MUST explain how to enable a desk, forward a support mailbox while preserving the original sender, and configure the form and portal.

### Key Entities

- **Desk** — Repository-scoped settings, agent grants, routing address and acknowledgement template.
- **Request** — Confidential issue with a reference, reporter, source, public conversation and workflow state.
- **Participant** — Reporter or CC address with optional verified account association and a record of how it joined.
- **Message and attachment** — Intake or reply content and files, with visibility inherited from the message or note and outbound identifiers for thread matching.
- **Portal sign-in link** — One-time proof of access to an address with an expiry.
- **Escalation** — Relationship from a request to an engineering issue, recording the initiating agent and visible progress.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a release trial of 40 valid submissions split across email and form, all 40 produce exactly one request and the correct acknowledgement recipients. In a 20-reply threading trial covering direct replies, forwarding and header-based replies, all 20 reach the intended request.
- **SC-002**: At least 9 of 10 first-time participants can submit a web request within three minutes and find it and reply within three minutes of receiving their sign-in email, without assistance.
- **SC-003**: At least 9 of 10 desk-only agents can escalate a prepared request within two minutes. In every completed trial, the target's close state is visible from the desk and the agent still cannot open the engineering repository.
- **SC-004**: The release access matrix shows zero disclosure of internal notes or their attachments to participants and zero disclosure of private request data to unrelated users across both public and private desk repositories.
- **SC-005**: At least 25% of surveyed admins who use a separate helpdesk alongside Gitea pilot Service Desk within two releases. Halvard and Quayside migrate off their current helpdesks by June 2027.

## Assumptions

- Agents alone edit request titles. Outbound mail uses the desk name without a custom display-name override. The tab is **Desk**. Waiting on customer never closes a request on a timer.
- Agents explicitly set waiting on customer. Any participant reply clears it and reopens a closed request, counting one customer reopen for that transition. Escalation leaves the request open unless an independent agent or customer action changes its state.
- Sender matching supplies attribution only after verification. Email or form claims alone cannot confer account or agent authority. Mail with unverified identity can be accepted as customer content, but privileged email actions and account association require trusted sender verification or address ownership confirmation. A forwarded thread permits incoming contributions, with address verification before new participants receive restricted history or outbound updates.
- Escalation includes only material cleared for engineering. The agent can edit the proposed title, labels and summary before web escalation. For email escalation the unquoted comment text supplies the summary, and escalation requires agent confirmation if sharing the proposed content needs review. One active engineering issue per request is sufficient for this release.
- The PRD's contact confidentiality goal takes precedence over ordinary issue visibility and unrestricted integration payloads. Contact details appear in authorized views. Remote fetching is limited to permitted public image destinations, including after redirects. Unavailable-image notices show the requested URL and status or failure category and omit response-body excerpts.
- Acknowledgements link to portal sign-in. Sign-in credentials are issued to individual addresses. Desks retain their existing records if disabled and stop accepting new requests while disabled.
- The trial sizes and timing thresholds in SC-001 through SC-004 are proposed release acceptance targets. The approved release target is Gitea 1.27 with staging beta on 2027-02-22, feature freeze on 2027-03-15 and GA on 2027-04-20.
- SLA timers, business hours, time-based escalation, live chat, phone and social channels, surveys, additional reporting dashboards, per-desk mail domains and automated or AI triage are outside 1.27 scope.
- Prior art reviewed covers confidential repository service tickets and external email participants in GitLab, and authenticated ticket follow-up in GitHub Support. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/) · [GitHub Support ticket follow-up](https://docs.github.com/en/support/contacting-github-support/viewing-and-updating-support-tickets)
