# Feature Specification — Gitea Service Desk

**Created** 2026-12-09  
**Status** Draft  
**Input** Approved Gitea Service Desk PRD for Gitea 1.27

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and follow a request by email (Priority: P1)

A customer and their colleagues can get support from their mail clients without creating accounts.

**Why this priority** — Email replaces the shared support inbox.

**Independent Test** — Send a report with a CC and attachment to an enabled desk, then reply from the original mailbox and from a colleague's mailbox after forwarding.

1. **Given** an enabled desk, **when** a customer emails a new report with a CC, **then** one request appears in the desk queue and both addresses receive the acknowledgement.
2. **Given** an acknowledgement, **when** a customer replies to its request address or replies to the desk address with a recognized thread reference, **then** the reply appears on the original request.
3. **Given** a forwarded thread, **when** a colleague replies using its request address, **then** the colleague becomes a participant and receives subsequent public replies.

### User Story 2 - Work a private support queue (Priority: P1)

An agent can triage requests and discuss them privately, including on a public repository.

**Why this priority** — Support needs to work in Gitea while protecting customer information.

**Independent Test** — Seed a request on a public repository and inspect it as an agent, a participant, and an unrelated visitor.

1. **Given** an open request, **when** an agent assigns it, labels it, and asks the customer for more information, **then** the queue reflects those changes and the customer receives the public reply.
2. **Given** an internal note with an attachment, **when** participants or unrelated viewers use their available views and links, **then** the note and file remain agent-only.
3. **Given** an authorized agent comment containing a valid quick action, **when** the comment is saved, **then** the action runs under the agent's authorization.

### User Story 3 - Hand a bug to engineering (Priority: P2)

A support agent can escalate a bug and follow engineering progress with desk-only access.

**Why this priority** — The handoff eliminates copying and lets support work without code access.

**Independent Test** — Escalate to a private issue-enabled repository of the same owner using an agent account with access only to the desk.

1. **Given** a request and an eligible target, **when** an agent escalates through the workspace or an authorized mail command, **then** a linked issue appears with the title, summary and labels, and the agent sees its reference, title and state.
2. **Given** a linked engineering issue, **when** an engineer comments, closes or reopens it, **then** the desk reflects the state and agents see the mirrored comment and closure note. The customer receives no engineering content automatically.

### User Story 4 - Follow requests in the portal (Priority: P2)

A reporter or CC participant can use their mailbox to access the public conversation across desks. Registered customers can also find their requests from their dashboards.

**Why this priority** — Customers can find their history without hunting through email.

**Independent Test** — Use an address that participates in requests across two desks and an unrelated request on a third desk.

1. **Given** a valid sign-in link, **when** the mailbox owner opens the portal, **then** they can view and reply to their requests and download or upload public attachments.
2. **Given** an expired or redeemed link or a request belonging to another address, **when** the visitor attempts access, **then** access is denied.
3. **Given** an account with an activated secondary email, **when** it receives or submits a request as a participant at that address, **then** the request appears in My requests.

### User Story 5 - Offer account-free web intake (Priority: P2)

An administrator can publish a form for customers who prefer browser-based intake.

**Why this priority** — A public support link can work alongside email or without incoming mail configured.

**Independent Test** — Disable incoming mail, enable the form with outgoing mail configured, and submit a request with an attachment.

1. **Given** a form enabled for an active desk, **when** a visitor supplies valid information and passes any configured captcha, **then** the desk creates an equivalent request and sends an acknowledgement.
2. **Given** a disabled form or a failed captcha, **when** a visitor submits, **then** no request is created.

### Edge Cases

- An automated reply creates neither a request nor a comment. Retrying the same recognized delivery creates no duplicate request, comment, or acknowledgement.
- If a request address is invalid, ambiguous or conflicts with a recognized request in the message headers, the email does not modify any request. On the plain desk address, a header reference can thread only within that desk.
- An email from a new participant adds only the sender on replies. On initial intake duplicate addresses, the reporter's address and Gitea desk addresses are excluded from the CC list.
- An unavailable, oversized, disabled or disallowed remote image leaves a readable placeholder and does not prevent the request from being worked.
- Invalid quick actions and failed escalations preserve the comment, give the agent an actionable error, and leave no partially linked escalation.
- A request attachment inherits the visibility of the message it accompanies, including when accessed by a direct link.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** — Each enabled desk MUST accept new mail at the configured incoming reply-address pattern with token `desk-<owner>-<repo>`. Request mail MUST use the same pattern with `desk-<owner>-<repo>-<index>` as its reply address. Ordinary reply-by-email and unsubscribe addresses MUST continue to work.
- **FR-02** — New mail MUST create a desk issue with the subject, message text, reporter name and address, intake source, and attachments governed by the existing attachment policy. Initial To and Cc recipients become participants subject to the exclusions above. The reporter and participants MUST each receive an acknowledgement with the request number, reply instructions and portal access.
- **FR-03** — Intake and threaded replies MUST associate the sender or form address with its matching primary or activated secondary account address, when present. Unmatched messages use the desk's non-sign-in identity with the external author recorded. Account attribution MUST confer no additional permissions.
- **FR-04** — HTML-only mail MUST remain readable as formatted issue text. Embedded images and eligible remote images MUST be stored with the request or reply and displayed from stored copies. Remote downloads MUST respect instance proxy policy, use a 10-second timeout per image, and default to at most 20 images per message and 5 MiB per image. Remote failures MUST show a private diagnostic with the image URL and status when available. Intake and rendering MUST remain usable while downloads are pending.
- **FR-05** — Mail to a valid request address MUST add a public reply. On the plain desk address, a matching outbound message reference in either In-Reply-To or References MUST append to the matching request. An accepted reply from a new sender MUST add that address as a CC participant.
- **FR-06** — The Desk tab MUST list open requests with reporter, last activity, assignee and labels, with Unassigned, Mine, Waiting on customer and Escalated filters. Agents MUST be able to assign, label, update titles, close and reopen requests and choose public reply or internal note when posting.
- **FR-07** — Agents MUST be able to invoke `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` on standalone lines in web or email comments. Actions apply after saving, in order, with agent authorization. Quoted mail and customer comments MUST never execute commands.
- **FR-08** — An agent MUST be able to create a linked issue in any issue-enabled repository of the same owner, including private or newly created repositories, without receiving repository access. The issue MUST contain the request title, the supplied escalation summary, corresponding labels including labels created if missing, and a permission-checked back-link. The desk identity authors the engineering issue. The agent MUST be able to inspect the target reference, title and current state from the request.
- **FR-09** — Engineering comments MUST appear as internal notes attributed to the engineer by display name under the desk identity. Target closure MUST add an internal note. Target reopening MUST update the displayed state. The customer request state stays under desk control.
- **FR-10** — The instance-wide portal at `/-/desk/portal` MUST send a mailbox sign-in link that expires after seven days by default and can be redeemed once. The session MUST allow the verified address to list, open, and reply to its requests across desks and access or upload public attachments. Registered users MUST see their requests associated with current verified account addresses under My requests.
- **FR-11** — The optional form at `/<owner>/<repo>/desk/new` MUST accept name, email, subject, description and attachments, respect existing captcha settings, and apply the same reporter attribution, attachment and acknowledgement rules as email intake. Portal and web intake MUST work with outgoing mail configured and incoming mail disabled.
- **FR-12** — Public replies and close/reopen events MUST email the reporter and CC participants using the configured sender mailbox and desk name as the display name. Public-reply mail MUST quote the previous customer-visible message below the new reply. Authorized agent watchers MUST receive normal Gitea notifications for new requests and replies.
- **FR-13** — Requests MUST support issue numbering, labels, milestones, projects, assignees, references, search, and permission-checked integrations. Authorized programmatic clients MUST be able to list desk requests, list and add participants, escalate, manage configuration with admin permissions, and use existing issue and comment operations subject to desk permissions. Authorized integrations MUST support desk creation, reply and escalation events and existing issue and comment events.
- **FR-14** — Reporter details and customer request content MUST be restricted to agents and verified participants. Internal notes, their attachments and escalation details on the request MUST be agent-only. Repository issue views MUST expose desk requests only to agents. The same restrictions MUST apply to search, project views, references, direct links, notifications, and integrations. General repository webhooks MUST omit protected content unless explicitly authorized for the relevant desk visibility.
- **FR-15** — Repository administrators MUST be able to enable or disable the desk, select agent teams, configure the acknowledgement, enable the form, and toggle remote image downloads (on by default). Agents include permitted team members and users with write access to Issues. Teams granted write access only to Service Desk MUST be able to work requests without access to code, pull requests or other repositories. Repository administrators can administer and work their desk.
- **FR-16** — Service Desk MUST be off by default at the instance level. Operators MUST be able to configure the portal link lifetime and remote image limits. The admin guide MUST explain incoming and outgoing mail prerequisites, forwarding a support alias, and enabling a dedicated or existing repository desk.
- **FR-17** — Operators MUST have per-desk counts of requests by source, escalations and customer-originated reopens, plus median time to first public agent reply. Desk enablement, agent team changes and form toggles MUST be auditable. Restricted debug intake logs MUST identify desk, request index, sender and attachment and image counts.

### Key Entities *(include if feature involves data)*

- **Desk** — Repository, activation and intake settings, acknowledgement, and agent teams.
- **Request** — Confidential repository issue with reporter, source, thread, state, participants and optional engineering link.
- **Participant** — Reporter or CC mailbox with optional registered account association.
- **Message and attachment** — Customer-visible conversation or internal note and its files.
- **Portal sign-in link** — Expiring, redeemable proof of access to one mailbox.
- **Escalation** — Relationship between a request and its engineering issue, with the initiating agent.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — In acceptance testing, both intake channels create one request per valid submission, and all tested direct replies, header-based replies and forwarded replies return to the expected request.
- **SC-02** — Across public and private desk scenarios, zero unauthorized disclosures occur in the visibility tests for request data, internal notes, attachments and outbound events.
- **SC-03** — At least 90% of representative customers complete form submission or portal reply on their first attempt without help. At least 90% of representative desk agents complete a prepared escalation within two minutes without being granted engineering repository access.
- **SC-04** — In staging, at least 95% of valid requests are visible to agents within 30 seconds of accepted intake under a 20-request batch, excluding external mail delivery time.
- **SC-05** — Within two releases, 25% of surveyed admins who use both Gitea and a helpdesk are piloting Service Desk. Halvard and Quayside are targeted to migrate off their current helpdesks by June 2027.

## Assumptions

- Only agents can edit request titles. The tab is named **Desk**. The desk name supplies the sender display name for 1.27. Waiting on customer has no automatic timeout.
- A public agent reply moves an open request to Waiting on customer. A subsequent customer reply clears it. A reply from an existing participant reopens a closed request and counts as a customer reopen. A newly added sender can contribute a reply without reopening a closed request.
- An authenticated portal participant or an established participant replying by email can post to their request. New senders can join through the forwarded-thread flow. Knowledge of a request address grants no read access or agent privileges. Email commands require independently verified agent authorization, and an unauthenticated claim to an agent address cannot exercise privileges or be displayed as a verified agent action.
- Confidentiality takes precedence over the PRD's broad issue visibility and webhook defaults. Engineers see the submitted escalation title, summary, labels and back-link, and need independent desk authorization to open the link. Before submitting an escalation, agents can review what will be shared, including when the target is public.
- Remote images are eligible only from permitted public destinations. Failure diagnostics exclude arbitrary response bodies. Escalation authority is limited to desk work and does not require granting general organization administration to the desk identity.
- A web form has no CC input. For an email escalation, the current unquoted comment text excluding command lines supplies the summary. An agent can also supply a summary explicitly in the workspace.
- Disabling a desk stops new intake while preserving authorized access to existing history. SLA timers, business hours, time-based escalation, additional contact channels, satisfaction surveys, reporting dashboards, per-desk mail domains and automated triage are outside 1.27 scope. The staging beta is targeted for February 22, 2027, with feature freeze March 15 and GA April 20.
- Prior art reviewed includes confidential email intake and external participants in GitLab, and repository visibility and external ticket links in GitHub. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/) · [GitLab external participants](https://docs.gitlab.com/user/project/service_desk/external_participants/) · [GitHub repository settings](https://docs.github.com/en/enterprise-cloud@latest/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings)
