# Feature Specification: Gitea Service Desk

**Feature Branch**: Detached checkout, feature directory `001-service-desk`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Gitea 1.27 Service Desk PRD, targeting release on 2027-04-20.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and continue a request by email (Priority: P1)

A customer emails support, includes a colleague and continues the conversation from their inbox without registering.

**Why this priority**: This replaces the shared mailbox while preserving how customers ask for help.

**Independent Test**: Send a report with a photo and two recipients through a forwarding address. Reply from each mailbox and inspect the resulting issue.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **When** an unknown reporter sends a new message, **Then** one numbered request contains the subject, message and photo, and each participant receives the number, reply instructions and portal link.
2. **Given** that receipt, **When** a colleague replies to the request address with a changed subject or sends a referenced reply to the desk address, **Then** both messages appear in order on the same request.
3. **Given** a forwarded thread, **When** a new colleague replies and their inclusion is confirmed, **Then** their comment appears once and they receive subsequent public replies.

### User Story 2 - Work privately and answer customers (Priority: P1)

An agent takes a request, discusses it with teammates and sends the customer a response.

**Why this priority**: Agents need a reliable distinction between private discussion and customer correspondence.

**Independent Test**: Use a seeded request on a public repository with an agent, an ordinary watcher and a reporter. Compare their views and mail.

**Acceptance Scenarios**:

1. **Given** an unassigned request, **When** an agent takes it and labels it, **Then** it moves from Unassigned to Mine for that agent and shows the label.
2. **Given** a private note between public messages, **When** the agent replies publicly, **Then** participants receive the reply quoting the preceding public message and no note text or private files. The ordinary watcher sees neither the request nor the note.
3. **Given** an authenticated agent reply by email, **When** it contains a standalone close command, **Then** the reply is saved before closure and participants receive the status change.

### User Story 3 - Submit through a website (Priority: P1)

A visitor sends a report from the project's website without access to its repository.

**Why this priority**: This provides intake even on installations without incoming mail.

**Independent Test**: Enable the form with incoming mail off and submit a description and file while signed out.

**Acceptance Scenarios**:

1. **Given** a valid submission satisfying the instance captcha policy, **When** the visitor submits, **Then** the desk receives one web request with the file and the visitor receives the same acknowledgement as an email reporter.
2. **Given** a disabled form or failed required captcha, **When** a visitor submits, **Then** no request or receipt is created.

### User Story 4 - Find personal requests across desks (Priority: P2)

Reporters and colleagues follow requests in the portal. Registered customers also find them from their dashboard.

**Why this priority**: Customers can recover history without locating old email.

**Independent Test**: Seed two desks with reporter, CC and unrelated requests. Sign in by email and compare with a linked account.

**Acceptance Scenarios**:

1. **Given** a valid sign-in link, **When** the recipient opens it, **Then** they see only requests involving that address across both desks and can post a reply with a file.
2. **Given** a registered customer's primary and activated secondary addresses, **When** either is used to report, **Then** both requests appear under My requests and agents see one customer history within their authorized desks.
3. **Given** an expired or previously used link, **When** opened, **Then** it grants no session and the customer can request a replacement.

### User Story 5 - Hand a bug to engineering (Priority: P2)

Support sends a summarized bug to engineering and monitors progress without code access.

**Why this priority**: This removes duplicate entry and keeps the customer conversation with support.

**Independent Test**: Use a desk-only agent and a private engineering repository belonging to the same owner.

**Acceptance Scenarios**:

1. **Given** a labeled request, **When** the agent confirms a target and summary, **Then** engineering receives a linked issue with matching labels and the agent sees its reference, title and state without gaining repository access.
2. **Given** a linked issue, **When** an engineer comments and closes it, **Then** agents see attributed internal updates and the changed state. The request stays open and customers receive no engineering correspondence.

### User Story 6 - Configure and supervise a desk (Priority: P1)

An administrator sets up a dedicated support repository or enables support alongside public code.

**Why this priority**: Access boundaries and opt-in controls must work before accepting customer data.

**Independent Test**: Enable a desk, grant and revoke a team's desk-only access, change the receipt and disable intake.

**Acceptance Scenarios**:

1. **Given** instance permission, **When** a repository admin enables a desk and selects an agent team, **Then** members can work the queue without gaining code or pull request access and the next receipt uses the configured text.
2. **Given** no other agent grant, **When** the team loses desk access, **Then** its members lose queue and note access immediately. Configuration changes appear in the audit history.

### Edge Cases

- Ambiguous owner, repository or numeric suffixes must never route mail to a guessed destination. Reject ambiguous or conflicting matches without disclosing either thread.
- Ignore automatic responses and repeated delivery of the same message to the same desk. A missing or foreign request reference cannot append to another desk's request.
- An unavailable image leaves the text readable. An excessive upload must identify the omitted file without silently discarding the report.
- If escalation fails, retain the request and saved comment, show the agent the failure and do not report a successful handoff.
- A reporter who is also an agent sees only participant content in the portal. Quoted commands and commands from customers have no effect.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Service Desk MUST be off by default instance-wide. Only repository admins may enable or disable their desk, select agent teams, customize acknowledgements and toggle the form and remote images. Disabling intake must preserve existing records and their confidentiality.
- **FR-002** Agents MUST include users with issue write access and teams with Service Desk write access, including selected agent teams. Desk-only permission grants no access to code, pull requests or other repositories.
- **FR-003** Each desk MUST accept mail at the configured reply address with its token replaced by `desk-<owner>-<repo>`. Existing personal reply and unsubscribe addresses must continue working. The setup guide must explain forwarding a support mailbox and operating without incoming mail.
- **FR-004** Each new accepted message MUST create a marked issue with subject as title, message as body, source, sender name and address, and attachments subject to existing limits. Agents must see sender, CC list and source together. Add distinct To and Cc recipients except the reporter and desk delivery addresses.
- **FR-005** Use the From address or submitted email to match primary or activated secondary account addresses for both creation and replies. Attribute matched contributions to that account and group its history. Otherwise retain the actual sender and use the owner's non-interactive `<owner>-desk` bot, established on first enablement, as author. Attribution alone MUST confer no account privileges.
- **FR-006** Convert HTML-only mail to Markdown and preserve embedded images as local attachments. Remote image copying defaults on and must respect operator proxy and destination restrictions. Never load third-party images in the viewer's browser. Intake must proceed independently of downloads.
- **FR-007** Operators MUST be able to adjust the defaults of 20 remote images per message and 5 MiB per image. Allow 10 seconds per download. Preserve valid image types. For failed or non-image results link an agent-only `image-unavailable.txt` with the URL, available status and up to 2 KiB of safe diagnostic text. Never expose private network resources or secrets. Show a placeholder for disabled or excess images.
- **FR-008** The optional form at `/<owner>/<repo>/desk/new` MUST accept name, email, subject, description and attachments under existing captcha rules. Apply the email intake rules and record web origin. Neither form nor portal requires incoming mail.
- **FR-009** Send all participants the configured receipt with number, reply instructions and portal link. All request mail to participants MUST use the instance sender with desk display name and reply token `desk-<owner>-<repo>-<index>`.
- **FR-010** A direct request address MUST accept replies even without subject or header continuity. At the plain desk address, match In-Reply-To or References against outgoing request message identifiers within that desk. Append matches as public comments. Add new threaded senders as CC participants subject to the confirmation assumption below.
- **FR-011** The agent-only **Desk** queue MUST show open requests with reporter, last activity, assignee and labels, filterable by Unassigned, Mine, Waiting on customer and Escalated. Agents can assign, label, edit titles, manage participants, close and reopen requests.
- **FR-012** Agents MUST choose public reply or internal note. Only agents may see notes and their files. Email participants on public replies, closure and reopening. Quote the preceding public message below each new reply, using the original report for the first reply. Notify authorized agent watchers of new requests and replies through normal issue notifications.
- **FR-013** After saving an agent comment from web or authenticated email, apply standalone actions in order as that agent: `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>`. Report failed actions privately and retain the comment.
- **FR-014** Requests MUST support normal issue numbering, labels, milestones, projects, assignment, references, search and issue integrations. Only agents can access requests through repository views and ordinary issue or comment interfaces. Enforce the same audience on direct links, files, search results, previews, notifications, exports and integrations, including on public repositories.
- **FR-015** Authorized integrations MUST support listing requests, listing and adding participants, escalating and reading or changing configuration under the corresponding user permissions. Deliver desk events for creation, reply and escalation alongside normal issue and comment events. Restrict sensitive deliveries to authorized audiences.
- **FR-016** At `/-/desk/portal`, email a single-use sign-in link valid for an operator-configurable period defaulting to seven days. Show all open and closed requests involving that address as reporter or CC. At `/-/desk/portal/requests/<owner>/<repo>/<index>` allow only those participants to read public history, download public files, reply and upload files.
- **FR-017** Registered customers MUST see participating requests under **My requests** across linked eligible addresses with the same customer visibility rules.
- **FR-018** An authorized agent MUST be able to choose any same-owner issue destination, including private and newly created repositories, without membership. On confirmation or authorized command the owner bot opens an issue with request title, agent summary, matching labels created if missing and a permission-checked backlink. Reject other owners. Do not automatically transfer contact details, original body, files or notes.
- **FR-019** Show agents the linked reference, current title and state. Mirror engineering comments and state changes, including closure, as bot-authored internal notes naming the engineer. Only an explicit public response shares an update with customers.
- **FR-020** Per desk, count creations by source, requests escalated and customer reopenings. Report median elapsed time from creation to first public agent response, excluding unanswered requests, receipts and notes. Audit enablement, disablement, team changes and form toggles. Restricted debug records must identify desk, request number, sender and attachment and image counts per processed message.

### Key Entities

- **Desk** — one repository's intake settings, agent grants, support address and owner bot.
- **Request** — a numbered issue belonging to one desk with source, reporter, participants, state and conversation.
- **Participant** — one distinct address per request, its reporter or CC role, origin of inclusion and optional linked account.
- **Message** — an attributed report, public reply or internal note with files, visibility and any email threading references.
- **Portal invitation** — an address-bound sign-in link with expiry and use status.
- **Escalation** — the relationship between a request, initiating agent and engineering issue whose progress agents follow.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In release acceptance trials, all six stories pass on both dedicated and public desks. No participant needs a Gitea account to submit, reply or retrieve public files.
- **SC-002** Across direct, forwarded, changed-subject and referenced reply trials, every accepted reply appears exactly once on the intended request and no duplicate request opens.
- **SC-003** Across all role and channel checks, zero internal notes or private files reach customer views and zero unrelated requests are visible to non-agents.
- **SC-004** In beta, at least 9 of 10 desk-only agents can hand off a bug and locate its engineering status within two minutes without help, copying the report or obtaining code access.
- **SC-005** Within two releases, at least 25% of surveyed administrators running a separate helpdesk alongside Gitea pilot Service Desk. Halvard and Quayside confirm migration off their previous helpdesks by June 2027.

## Assumptions

- For 1.27, **Desk** is the tab name, only agents edit titles, the desk name supplies the sender display name, and waiting requests never close automatically after 14 days.
- An agent's public response sets Waiting on customer. A participant response clears it and reopens a closed request. Internal notes do neither. Count each customer reopening and each distinct escalated request.
- To reconcile forwarding with confidentiality, a new threaded sender's contribution is accepted, but CC access and mail start only after an existing participant or agent confirms inclusion. A predictable address or copied message identifier alone proves no invitation. A sender claim alone cannot authorize agent commands.
- Confidentiality takes precedence over unrestricted issue distribution. Engineering receives only the deliberate handoff. Agents review titles, summaries and labels for customer details before sharing. For command escalation, use the agent's accompanying unquoted prose as summary, falling back to the title.
- The form starts disabled. Operators provide outgoing mail for receipts and portal access, incoming mail for email intake, and existing issue and file facilities. The beta usability threshold is a proposed acceptance target.
- Scope excludes SLA and business-hour rules, timed escalation, chat, phone, social channels, surveys, additional reporting dashboards, per-desk mail domains and automated triage.
