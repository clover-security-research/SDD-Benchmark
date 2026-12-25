# Feature Specification: Gitea Service Desk

**Feature Branch**: Detached checkout, feature directory `001-service-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Gitea 1.27 Service Desk PRD. Customers ask for help without an account. Support works requests alongside issues and hands bugs to engineering without copying conversations or gaining code access.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get help by email (Priority: P1)

A customer emails support, includes a colleague and continues the conversation from a phone.

**Why this priority**: An account-free conversation is the core service.

**Independent Test**: Send mail through a forwarded support address and follow the acknowledgement from two mailboxes.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** a new sender emails a subject, body and file with a colleague copied, **Then** one numbered request contains all three and both people receive an acknowledgement with the number, reply instructions and portal link.
2. **Given** that acknowledgement, **When** a colleague replies to the saved reply address with a different subject or replies through the desk address retaining the original message reference, **Then** each reply appears once on the same request.
3. **Given** a forwarded conversation, **When** a new colleague replies, **Then** they become a participant and receive subsequent public replies.

### User Story 2 - Work a private queue (Priority: P1)

Support triages requests, discusses them privately and sends customers a clear answer.

**Why this priority**: Teams must be able to trust the separation between internal discussion and customer correspondence.

**Independent Test**: Use a public repository with a sample request, a desk-only agent, a reporter and an unrelated watcher.

**Acceptance Scenarios**:

1. **Given** an unassigned request, **When** the agent claims and labels it, **Then** it moves from Unassigned to Mine and the agent gains no code permissions.
2. **Given** an internal note between two public messages, **When** an agent answers, **Then** participants receive the answer quoting the preceding public message and no part of the note. The unrelated watcher sees neither request nor note.
3. **Given** an agent reply with a standalone close action, **When** saved through the web or authenticated agent mail, **Then** the request closes and participants receive notice. A customer reply reopens it and notifies participants.

### User Story 3 - Submit and track requests online (Priority: P1)

Visitors submit a form and follow conversations across desks. Registered customers find their history on the dashboard.

**Why this priority**: Customers need an alternative when incoming mail is unavailable.

**Independent Test**: Disable incoming mail, submit a form and use the emailed portal link with a second desk containing a CC invitation.

**Acceptance Scenarios**:

1. **Given** the enabled form, **When** a visitor satisfies the configured captcha and submits contact details, subject, description and a file, **Then** the desk receives one request and the visitor receives its acknowledgement.
2. **Given** a valid sign-in link, **When** the visitor opens the portal, **Then** both participating conversations appear, unrelated requests stay hidden and a reply with a file reaches the correct desk.
3. **Given** an activated secondary address, **When** its owner submits a request, **Then** My requests and the agent's customer history associate it with the same account as the primary address.

### User Story 4 - Hand a bug to engineering (Priority: P2)

An agent sends a summary to a private engineering repository and follows progress from the desk.

**Why this priority**: This removes duplicate ticket entry once a support conversation exists.

**Independent Test**: Escalate a labelled sample request as an agent without target access and have an engineer comment and close the resulting issue.

**Acceptance Scenarios**:

1. **Given** a same-owner target missing a label, **When** the agent confirms escalation, **Then** engineering receives the title, summary, labels and back-link and the agent sees the new reference, title and open state without gaining repository access.
2. **Given** a linked issue, **When** engineering comments and closes it, **Then** the desk shows the closed state and attributed internal updates. The customer receives no engineering discussion and the request stays open.

### User Story 5 - Operate a desk (Priority: P2)

An administrator configures a dedicated support repository or enables support alongside public code.

**Why this priority**: Operators need control over rollout, staffing and mail handling.

**Independent Test**: Start with default settings, enable one desk, change its team and form, review audit records and disable it.

**Acceptance Scenarios**:

1. **Given** instance enablement, **When** a repository admin selects a team and enables the form, **Then** team members can work the queue and the changes are auditable.
2. **Given** a disabled desk, **When** someone submits mail or visits its form, **Then** no request is created and ordinary issue correspondence continues.

### Edge Cases

- Automatic replies produce neither requests nor further mail. Unknown, ambiguous or cross-desk reply destinations must never attach content to an unrelated issue.
- Repeated addresses receive one participant role per request, with reporter taking precedence. An inactive secondary address gives no account attribution.
- Invalid, spent or expired links reveal no history. A visitor can request a fresh link. Direct links to files enforce the same audience as their message.
- A failed image transfer leaves the text readable. Files rejected by existing upload limits must be identified to the submitter.
- Quoted commands and customer instructions remain inert. A failed command leaves the saved comment intact and reports the failure privately to the agent.
- A failed escalation leaves the request available for retry without showing a successful handoff.

## Requirements *(mandatory)*

### Functional Requirements

#### Setup and permissions

- **FR-01**: Service Desk MUST default off instance-wide. When allowed, repository admins alone can enable or disable their desk, choose agent teams, edit the acknowledgement, toggle the optional form and control remote image downloads (on by default).
- **FR-02**: Agents MUST include members with write permission on the Service Desk unit and anyone with issue write permission there. Desk-only grants MUST confer no code, pull request or other repository privileges. Removing the last qualifying grant ends agent access.
- **FR-03**: Only agents may browse desk issues in repository views, including Desk and Issues. Only agents and the request's participants may see contact details and public correspondence. Only agents may see internal notes and their files. These limits MUST hold across direct links, search, references, projects, integrations, exports and notifications, including on public repositories.
- **FR-04**: Each owner MUST have one non-signing-in desk bot named `<owner>-desk` from first enablement, able to author unmatched submissions and perform confirmed escalations in current and future repositories of that owner.

#### Intake and correspondence

- **FR-05**: Email intake MUST require incoming mail enabled. Replace the configured reply address placeholder `%{token}` with `desk-<owner>-<repo>` for intake and `desk-<owner>-<repo>-<index>` for replies. Preserve existing personal reply and unsubscribe behavior.
- **FR-06**: Each new submission MUST create one marked, numbered issue with subject as title, message as body, permitted attachments and a header showing reporter name, address, copied recipients and source. Preserve labels, milestones, projects, assignment, references, search and issue events.
- **FR-07**: Use email From or form email as reporter. Attribute submissions and replies matching a primary or activated secondary address to that account, otherwise to the bot with the actual sender recorded. Agents MUST see a unified history within desks they can access.
- **FR-08**: Include other To and Cc addresses except desk routing addresses as CC participants. Agents MUST be able to list and add participants. Record whether each joined at intake, by reply or by agent invitation.
- **FR-09**: Convert HTML-only mail to Markdown. Preserve inline images and, when enabled, copy remote images as attachments without delaying intake. Render stored copies without browser contact with third parties. Honor instance proxy settings, a ten-second timeout per download and configurable defaults of 20 remote images per message and 5 MiB each. Preserve image media type and apply existing attachment limits.
- **FR-10**: Replace failed or non-image downloads with a linked `image-unavailable.txt` diagnostic for agents containing the URL, available response status and up to the first 2 KiB of safe response text. Disabled or excess images show an unavailable indication without fetching them.
- **FR-11**: Send the customized acknowledgement to reporter and CCs. All request mail to participants MUST use the instance sender, desk display name and request reply address. Public replies MUST quote only the preceding public message below the new text. Notify all participants of public replies, closure and reopening.
- **FR-12**: Route replies by request address even without prior correspondence headers. At the plain desk address match In-Reply-To or References against messages sent for that desk, otherwise create a request. Append threaded mail as public comments and add new senders as CCs for future correspondence and portal access.

#### Agent work and escalation

- **FR-13**: Desk MUST show open requests with reporter, last activity, assignee and labels. Support Unassigned, Mine, Waiting on customer and Escalated filters. Agents can assign, label, retitle, close, reopen and choose public reply or internal note.
- **FR-14**: After saving an agent comment from the web or email, apply standalone lines `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` under the agent's current authority. Account attribution alone MUST NOT authorize actions.
- **FR-15**: Agents MUST be able to choose any repository of the same owner, including private ones, without membership. On confirmation or authorized command the bot opens an issue with request title, agent summary, back-link and matching labels, creating missing labels. Exclude contact headers, conversation and files from automatic transfer. Reject other owners.
- **FR-16**: Show linked reference, current title and state on the request to agents. Mirror new engineering comments and state changes as bot-authored internal notes prefixed by engineer display name. Neither back-links nor mirroring grant repository access.
- **FR-17**: Authorized watchers MUST receive normal new issue and reply notifications. Existing issue and comment integrations MUST support requests alongside dedicated created, replied and escalated events. Authorized clients MUST be able to list requests, read and post issue comments, list and add participants, escalate and read or update settings under the same role restrictions as the website.

#### Customer access and operations

- **FR-18**: At `/-/desk/portal`, email a sign-in link valid for a configurable seven days by default. Show all and only requests involving that address across desks, including public replies and files. Allow replies and uploads at `/-/desk/portal/requests/<owner>/<repo>/<index>`.
- **FR-19**: Registered reporters MUST also see requests across their eligible addresses under dashboard **My requests**.
- **FR-20**: When enabled, `/<owner>/<repo>/desk/new` MUST accept name, email, subject, description and attachments under existing captcha settings. Apply the same creation, attribution, file and acknowledgement rules as email. Form and portal MUST work independently of incoming mail.
- **FR-21**: Report per desk the number created by source, median time from creation to first public human agent reply, distinct requests escalated and distinct requests reopened by customers. Exclude unanswered requests from the median.
- **FR-22**: Audit enablement, disablement, team changes and form toggles with actor, desk and time. Restricted debug records MUST identify desk, request number when assigned, sender address and attachment and image counts per intake message.
- **FR-23**: Provide a “Setting up Service Desk” administrator guide covering instance and repository controls, prerequisites, dedicated and shared repositories, and forwarding a support mailbox to the desk address.

### Key Entities *(include if feature involves data)*

- **Desk** — A repository's intake settings, agent teams, mail identity and queue.
- **Request** — A desk issue with source, original message identity, reporter, participants, assignment, activity and state.
- **Participant** — A unique address on a request, with role, joining method and optional account association.
- **Message** — An attributed public contribution or internal note with attachments sharing its visibility.
- **Portal link** — A time-limited invitation bound to one mailbox with expiry and use status.
- **Escalation** — A relationship between a request and an engineering issue recording the initiating agent and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: In staging, at least 9 of 10 first-time customers complete submission and a follow-up without staff help or account creation, with both intake channels represented.
- **SC-02**: In 20 staged conversations covering saved addresses, forwards, changed subjects and retained references, all replies reach the intended request with zero duplicate requests.
- **SC-03**: Across all acceptance scenarios, zero internal notes reach customers and zero unrelated viewers receive request details, including on a public repository.
- **SC-04**: In five private-repository handoffs, agents complete all five without code access or manual copying and correctly identify engineering closure from the desk.
- **SC-05**: At least 25% of surveyed administrators running a separate helpdesk pilot Service Desk within two releases. Halvard and Quayside confirm migration off their prior helpdesks by June 2027.

## Assumptions

- For 1.27, only agents edit titles, outgoing display names follow the desk name, waiting requests never close automatically, and the tab reads **Desk**. These resolve the four PRD questions.
- An agent public reply marks an open request waiting on customer. A participant follow-up clears waiting and reopens a closed request. Internal notes and engineering closure leave customer status unchanged.
- Forwarding delegates participation as specified in the PRD. A reply address alone does not open the portal, but sending to it adds the sender to the full public history. This carries a privacy risk because addresses are predictable. Portal links are single-use and require mailbox access. Agent commands require authenticated authorship independent of the claimed sender.
- Customer confidentiality takes precedence over unrestricted ordinary issue distribution. Engineering receives only the explicit handoff fields, which agents should review for sensitive content. Operational debug access is restricted to trusted operators. Image diagnostics omit sensitive content and remote retrieval is limited to public destinations.
- For email escalation, use the newly authored text excluding commands and quotations as summary, falling back to the title for a command-only message. The form defaults off. Disabling intake preserves existing records and their visibility restrictions.
- Outbound email is required for acknowledgements and portal sign-in. The staging sample sizes and completion thresholds are proposed acceptance targets. Staging beta is targeted for 2027-02-22, freeze for 2027-03-15 and release for 2027-04-20.
- Scope excludes SLA timers, business hours, timed escalations, chat, phone, social channels, surveys, additional dashboards, custom per-desk mail domains and automated or AI triage.
