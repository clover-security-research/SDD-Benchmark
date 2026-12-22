# Feature Specification: Gitea Service Desk

**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Gitea Service Desk PRD for release 1.27

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get help by email (Priority: P1)

A customer emails support and continues the conversation from their mailbox without creating an account.

**Why this priority**: Customers can use their existing support address and mail client while agents work in Gitea.

**Independent Test**: Send an HTML-only report with attachments and a CC, then reply through the acknowledgement and through the original support address.

**Acceptance Scenarios**

1. **Given** an enabled email desk, **when** a customer sends a report, **then** the desk receives one issue with the subject, readable body, and allowed attachments, and the reporter and CCs receive the request number and portal link.
2. **Given** an acknowledgement, **when** the customer replies or sends to the desk with matching thread headers, **then** the reply appears on the original request. An eligible colleague replying to a forwarded thread joins future correspondence.
3. **Given** a report with inline and remote images, **when** an agent opens it, **then** available images render from stored copies and unavailable images show a fallback.

### User Story 2 - Work the desk queue (Priority: P1)

A support agent finds and assigns requests, replies to customers, and discusses requests privately with support colleagues.

**Why this priority**: One workspace replaces the shared mailbox while keeping customer data and staff discussion restricted.

**Independent Test**: Give an agent only Service Desk access and seed requests with varying assignment and conversation states.

**Acceptance Scenarios**

1. **Given** open requests, **when** an agent filters the queue, **then** unassigned, mine, waiting on customer, and escalated each show the matching requests.
2. **Given** an agent posts a note and then replies publicly, **when** a participant opens the request or checks email, **then** only the public conversation is visible and the reply quotes the preceding public message.
3. **Given** a verified agent uses a valid standalone quick action, **when** the web or email comment is saved, **then** the authorized action takes effect. The same text from a customer or inside quoted mail leaves agent-controlled fields unchanged.
4. **Given** a public desk repository, **when** an unrelated visitor follows a direct issue or attachment link or searches for the request, **then** the request and its contents remain inaccessible.

### User Story 3 - Hand off a bug to engineering (Priority: P1)

A support agent escalates a request and follows engineering progress without acquiring repository access.

**Why this priority**: Support can hand off work without copying the customer conversation or gaining code access.

**Independent Test**: Escalate to a private repository of the same owner from an agent account with no access there.

**Acceptance Scenarios**

1. **Given** an agent selects a same-owner target and supplies a summary, **when** escalation succeeds, **then** engineering sees an issue with the title, summary, labels, and restricted backlink, and the agent sees the issue reference, title, and state.
2. **Given** a linked engineering issue, **when** engineers comment, close, or reopen it, **then** support sees the new comments and closure as internal notes and sees the current issue state independently of the support request state.

### User Story 4 - Follow requests in the portal (Priority: P2)

Reporters and CC participants can find and update their requests in one place. Registered reporters also have a dashboard view.

**Why this priority**: Customers can recover their history without searching old emails.

**Independent Test**: Seed participant requests in two desks, plus another customer's request, and sign in by email.

**Acceptance Scenarios**

1. **Given** a valid emailed sign-in link, **when** a participant opens it, **then** they see all matching requests across desks and can reply or upload allowed files. An expired or redeemed link cannot start a session.
2. **Given** a registered reporter with requests tied to their primary and activated secondary addresses, **when** they open My requests, **then** they see one combined reporter history.

### User Story 5 - Offer web intake (Priority: P2)

A repository admin enables the form so customers can file requests directly from the project's website.

**Why this priority**: Customers can file reports without a mail client, and desks can accept them without incoming mail.

**Independent Test**: Enable the form on a desk with outgoing mail configured and incoming mail disabled, then submit a request with an attachment.

**Acceptance Scenarios**

1. **Given** an enabled form, **when** a visitor submits valid details and passes the instance's configured captcha, **then** the desk receives an issue with the same attribution, limits, and acknowledgement as email intake.
2. **Given** a disabled form or a failed captcha, **when** a visitor tries to submit, **then** no request is created.

### Edge Cases

- Duplicate recipient addresses create one participant each. The desk address, its known forwarding alias, and the reporter are excluded from the CC list.
- Automatic replies are ignored. A nonexistent request address or conflicting thread references do not silently create a new request or attach content to another desk.
- Reprocessing a delivered message with the same identity does not duplicate its issue, comment, or acknowledgement.
- An image that exceeds a limit, comes from a disallowed destination, or fails to download leaves the request readable with an unavailable-image indicator.
- If escalation fails, the request remains actionable and shows the failure. Retrying the same handoff does not create duplicate linked issues.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Each enabled email desk MUST have an intake address derived from the instance reply-address pattern using `desk-<owner>-<repo>`. Request notifications MUST use the request-specific reply address with `-<index>` appended. Existing personal reply and unsubscribe addresses MUST continue to work. Desk and request addresses MUST resolve unambiguously.
- **FR-002** — New mail MUST create a desk-marked repository issue with the subject, message body, and attachments subject to existing upload rules. The desk MUST acknowledge intake to the reporter and participants with the request number and portal access instructions.
- **FR-003** — Reporter identity MUST come from the message's From address or the form email field. Requests and email replies MUST resolve a matching primary or activated secondary account address. Unmatched addresses MUST be represented by the non-signing-in desk bot with the actual reporter or participant recorded. Customer submissions MUST have no agent privileges based solely on an asserted address.
- **FR-004** — HTML-only email MUST become readable Markdown. Referenced inline images and eligible remote images MUST be stored as attachments and referenced by stored copies. Remote retrieval MUST respect instance proxy settings and the desk toggle, default on, with a 10-second timeout and configurable defaults of 20 remote images per message and 5 MB per image. Agent browsers MUST never fetch the original image automatically. Failed retrieval MUST show a local fallback with safe diagnostic metadata.
- **FR-005** — Eligible original To and Cc recipients MUST become CC participants. A reply at the request address or a message to the desk with In-Reply-To or References matching an outbound message for that desk MUST append a public comment. An eligible new sender on a forwarded thread MUST become a CC participant and receive later replies.
- **FR-006** — The Desk queue MUST show open requests with reporter, last activity, assignee, and labels and provide unassigned, mine, waiting on customer, and escalated filters. Agents MUST be able to assign requests to themselves and manage permitted issue fields.
- **FR-007** — Agents MUST be able to choose public reply or internal note. The desk MUST apply authorized standalone `/close`, `/reopen`, `/label <name>`, `/assign @user`, and `/escalate <owner>/<repo>` actions after saving an agent's web or email comment.
- **FR-008** — Authorized agents MUST be able to escalate to any repository of the desk owner, including private and newly created repositories, without target access. The resulting issue MUST contain the title, agent-approved summary, labels created as needed, and backlink. The request MUST show the linked issue's reference, title, and current state. New engineering comments with author attribution and closure MUST appear as internal notes.
- **FR-009** — The instance portal MUST email sign-in links with a configurable lifetime defaulting to seven days. After redeeming a link, an address MUST see public details, replies and attachments only for requests where it is the reporter or a CC, with the ability to reply and upload permitted attachments. Registered reporters MUST see their reporter history under My requests.
- **FR-010** — The optional repository form MUST accept name, email, subject, description and attachments without a Gitea account, honor instance captcha settings and produce the same request as email intake. The form and portal MUST work without incoming mail.
- **FR-011** — The desk MUST email participants on agent public replies and close or reopen events. Public-reply mail MUST put the previous public message below the new content. Outbound mail MUST use the configured instance sender and the desk name as display name. Eligible agent watchers MUST receive normal issue notifications for intake and public replies.
- **FR-012** — Repository admins MUST be able to enable or disable the desk, select organization agent teams, configure the acknowledgement, and toggle the form and remote image downloads. The instance feature MUST be off by default. An organization team with Service Desk write access or a user with issue write access MUST qualify as an agent, and Service Desk-only grants MUST confer no code, pull request, or other repository access.
- **FR-013** — Customer identities, contents, and attachments MUST be restricted to agents and the request's participants. Internal notes and their attachments MUST be visible only to agents. These rules MUST hold across issue views, search, direct links, project views, notifications, programmatic access and integrations even in public repositories.
- **FR-014** — Requests MUST support ordinary issue indexing and references, labels, milestones, projects, assignees and search subject to desk visibility. Authorized integrations MUST be able to list requests, read or add participants, escalate, and read or update desk configuration according to the same role rules. Existing issue integrations MUST continue to support authorized request and comment access. Desk created, replied and escalated events and ordinary issue and comment events MUST respect the same disclosure rules.
- **FR-015** — Operators MUST have per-desk counts for requests by source, escalations, and customer-triggered reopens, plus median time from request creation to first agent public reply. Desk enablement, agent team changes and form toggles MUST be auditable. Operator debug diagnostics MUST report desk, request number when available, sender, and attachment and image counts, with access restricted to operators.
- **FR-016** — Setup documentation MUST cover enabling a desk in a dedicated or existing repository, outgoing mail prerequisites and forwarding a customer-facing support address to the desk intake address.

### Key Entities

- **Desk configuration** — Repository, enabled channels, agent grants, acknowledgement, and image preference.
- **Request** — Restricted repository issue with reporter identity, source, participants, public conversation, internal notes and attachments.
- **Participant** — Reporter or CC identified by email, with an account association when eligible and a record of how they joined.
- **Portal sign-in link** — Address-scoped authorization with expiry and redemption state.
- **Escalation** — Link from a support request to a distinct engineering issue with an initiating agent and target state.
- **Desk bot** — Owner-scoped identity for unattributed intake and delegated escalation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a staging trial of at least 20 valid reports split across email and form, every report produces exactly one request and an acknowledgement within two minutes under normal configured mail delivery.
- **SC-002** — Every case in a test matrix covering direct replies, Outlook replies, known references and forwarded conversations lands on the original request and includes eligible new participants in subsequent replies.
- **SC-003** — Zero disclosures of request contents to unrelated users and zero disclosures of internal notes to participants across the access surfaces in FR-013.
- **SC-004** — At least 90% of design-partner participants complete their assigned primary workflow on the first attempt. In the escalation trial, support-only agents complete a private-repository handoff in under two minutes with zero new permissions granted.
- **SC-005** — Within two releases, 25% of surveyed admins running both a helpdesk and Gitea have piloted Service Desk. Halvard and Quayside migrate from their existing helpdesks by June 2027.

## Assumptions

- Agents alone can edit request titles. Mail uses the desk name with no per-desk display-name override. The tab is named **Desk**. Waiting requests have no automatic 14-day closure.
- Waiting on customer means an open request whose latest public message is an agent reply. A participant reply reopens a closed request and counts as a customer-triggered reopen.
- Portal links are single-use. Portal access is based on the verified mailbox, including when the mailbox belongs to an existing account.
- Scope is one owner and one desk per repository, with intake allowed for public and private repositories. A request address that would collide with another desk or request is unavailable until resolved. A forwarded reply must carry verifiable thread context before it grants a new participant access.
- A form submission or ordinary From header may associate the request with an account for history. Agent email commands require verified agent identity. For email escalation, accompanying unquoted text supplies the summary. Missing summary or a disallowed target leaves the saved comment intact and reports a failed action to the agent.
- Privacy takes precedence over ordinary issue visibility. An engineering backlink does not confer desk access. The agent reviews the title, summary and labels for sharing before escalation. Integration delivery requires an authorized recipient and internal notes stay in agent-only views. Remote image fallback records only safe URL and outcome details, with no arbitrary response content. Remote retrieval is restricted to allowed public image destinations.
- Release 1.27 excludes SLA timers, business schedules, timed escalation policies, live chat, phone and social intake, surveys and dashboards beyond the specified counters, per-desk mail domains, and automatic or AI-assisted triage.
- Release milestones follow the PRD, with design-partner review on 2026-12-17, kickoff on 2027-01-11, intake and workspace on 2027-02-08, staging beta on 2027-02-22, feature freeze on 2027-03-15, and GA on 2027-04-20.
- The PRD's mail, issue and integration contracts inform planning. The specification describes their required observable behavior. Prior art reviewed includes confidential email tickets and external participation in GitLab and structured issue forms and support ticket access in GitHub. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/) · [GitHub issue forms](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository) · [GitHub Support](https://docs.github.com/en/support/contacting-github-support/creating-a-support-ticket)
