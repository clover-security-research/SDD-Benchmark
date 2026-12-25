# Feature Specification: Gitea Service Desk

**Feature Branch**: Detached checkout, feature `001-service-desk`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Gitea 1.27 Service Desk PRD for support by email and web form, customer follow-up and engineering handoff.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and continue a request by email (Priority: P1)

A customer without an account wants to report a fault and bring a colleague into the conversation without repeating the history.

**Why this priority**: Email is the primary route from a shared mailbox into support.

**Independent Test**: Send a message with a colleague copied and a photo attached, then reply using two different mail clients.

**Acceptance Scenarios**:

1. **Given** a forwarded support address, **when** a customer emails it, **then** one numbered issue contains the subject, description and photo, and the reporter and copied colleague each receive the number, reply instructions and portal link.
2. **Given** an acknowledgement, **when** a colleague replies to its request address with a changed subject or replies to the desk with the original message reference, **then** the reply appears once on the original request and the verified colleague receives subsequent replies.
3. **Given** a registered customer's activated secondary address, **when** they submit and follow up, **then** both contributions belong to their account and the request appears once in My requests.

### User Story 2 - Work a confidential queue (Priority: P1)

A support agent needs to triage, discuss and answer reports alongside ordinary issues, including in a public project.

**Why this priority**: Customers need answers and staff need a private place to collaborate.

**Independent Test**: Give a team only Service Desk write access and compare a seeded request as agent, reporter and unrelated watcher.

**Acceptance Scenarios**:

1. **Given** an unassigned request, **when** an agent claims and labels it, **then** it moves from Unassigned to Mine and the agent gains no code or pull request access.
2. **Given** a private note between two public messages, **when** the agent replies publicly, **then** recipients see the reply and previous public message only, and unrelated watchers see neither the issue nor its files.
3. **Given** a saved agent reply containing a standalone close command, **when** it takes effect, **then** participants receive closure notice and a subsequent customer reply reopens the request.

### User Story 3 - Submit and follow requests on the web (Priority: P1)

A visitor wants to submit files and return to all their conversations without creating an account.

**Why this priority**: The web route also serves installations without inbound email.

**Independent Test**: With incoming mail off, submit the form and use the emailed link alongside an existing CC invitation from another desk.

**Acceptance Scenarios**:

1. **Given** an enabled form, **when** a visitor completes the configured human verification and submits valid details, **then** they receive the same acknowledgement as an email reporter.
2. **Given** a valid portal link, **when** the visitor signs in, **then** both desks' relevant public conversations appear and a reply with a file reaches the selected request only.
3. **Given** an expired or used link or another customer's request URL, **when** opened without appropriate access, **then** no private content appears.

### User Story 4 - Hand a bug to engineering (Priority: P2)

An agent needs to involve the right engineering team and track its work without access to the code.

**Why this priority**: Handoff removes duplicate entry once the support conversation exists.

**Independent Test**: Escalate a seeded request to a private sibling repository and have an engineer comment and close the issue.

**Acceptance Scenarios**:

1. **Given** an agent without target membership, **when** they confirm a target and summary, **then** engineering receives the title, summary, labels and restricted back-link, and the agent sees the linked issue and state.
2. **Given** that link, **when** engineering comments and closes the issue, **then** attributed internal updates appear, the customer request stays open and the customer hears nothing until support replies.

### User Story 5 - Run a desk (Priority: P2)

An administrator wants to choose channels and staff and measure service.

**Why this priority**: Operators need controlled rollout and evidence for migration.

**Independent Test**: Configure a desk, process a known sample, inspect totals and disable it.

**Acceptance Scenarios**:

1. **Given** instance approval, **when** an admin selects teams, changes the acknowledgement and enables the form, **then** selected agents can work requests and the next submission uses the new text.
2. **Given** recorded activity, **when** an admin disables the desk, **then** new intake stops, prior records remain protected and the change is auditable.

### Edge Cases

- Ignore automatic replies and duplicate delivery of the same message. Count each address once, excluding the reporter and desk routing aliases from CC.
- Reject ambiguous destinations, unknown request numbers and conflicting cross-desk references without disclosing or updating another conversation. A changed subject alone never starts a second thread on a valid request address.
- Preserve readable text when media fails. Identify rejected uploads and explain applicable limits. Never load external images in the reader's browser.
- Ignore quoted commands and commands from customers. Report failed actions privately to the agent and preserve the saved comment. A failed handoff must never display a successful link.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Service Desk MUST default off instance-wide. Once enabled, only repository admins may enable or disable their desk, choose agent teams, edit acknowledgements or toggle the form and remote image downloads. Downloads default on. Support dedicated and mixed public or private repositories.
- **FR-002** Desk agents MUST include issue writers and teams with Service Desk write permission on that repository. Desk-only access MUST grant no code, pull request or unrelated repository privileges. Removing the last qualifying grant ends agent access.
- **FR-003** Incoming mail MUST use the configured reply address pattern with `desk-<owner>-<repo>` for intake and `desk-<owner>-<repo>-<index>` for replies. Preserve ordinary reply and unsubscribe behavior. Support mail-server forwarding and provide a “Setting up Service Desk” guide covering forwarding and channel prerequisites.
- **FR-004** Each new submission MUST become a marked issue with subject as title, message as body, source, reporter name and address, copied recipients and files under existing upload limits. Agents MUST see these details and retain issue numbering, references, search, labels, milestones, projects and assignment.
- **FR-005** Use the sender's From address or submitted email for reporting and reply attribution. Match primary and activated secondary addresses to one account and history, including My requests on the dashboard. Otherwise use the owner's non-sign-in desk bot named `<owner>-desk` and retain the actual sender. Never treat an address match alone as authority to perform agent actions.
- **FR-006** Convert HTML-only mail to Markdown. Store referenced inline images and, when enabled, remote images as attachments and point the message to local copies. Intake MUST proceed independently of remote retrieval. Respect instance network restrictions and proxy settings, permit only public image sources, and limit each attempt to 10 seconds. Default configurable limits are 20 remote images per message and 5 MiB each.
- **FR-007** Preserve valid image media types. For failed or non-image downloads provide an agent-only `image-unavailable.txt` linked in place of the image with safe URL, available status and up to 2 KiB of safe diagnostic text. Omit sensitive or blocked content. Mark skipped images when downloads are disabled or limits reached.
- **FR-008** Include other To and Cc addresses as participants. Send the configured acknowledgement with number, reply instructions and portal link to reporter and CCs. All customer request mail MUST use the configured sender, desk display name and request-specific reply address.
- **FR-009** Append mail to a request address as a public comment. At the general desk address match In-Reply-To or References against previously sent request message identifiers before creating a request. Apply the same attribution and attachment rules to replies. Add a new forwarded sender as CC upon verified participation.
- **FR-010** The Desk tab MUST list open requests with reporter, last activity, assignee and labels and offer Unassigned, Mine, Waiting on customer and Escalated filters. Agents can edit titles, assign, label, close and reopen requests.
- **FR-011** Agents MUST explicitly distinguish public replies from internal notes. Email participants on public replies, closure and reopening. Quote only the preceding public message below each reply. Notify authorized watchers of new requests and replies through normal issue notifications.
- **FR-012** After saving an authenticated agent's web or email comment, apply standalone lines `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` under that agent's permissions. Exclude action lines from customer correspondence.
- **FR-013** Agents MUST be able to choose any same-owner issue destination, including private and future repositories, without target membership. On confirmation or authorized command the owner bot MUST open an issue with title, agent summary, matching labels created if absent and a back-link. Share only these fields. Reject other owners and explain unavailable issue destinations.
- **FR-014** Show agents the target reference, current title and state. Mirror engineering comments and state changes as bot-authored internal notes identifying the engineer. Never close the customer request automatically on engineering closure.
- **FR-015** At `/-/desk/portal` email a single-use sign-in link valid for a configurable seven days by default. Show only requests involving that address as reporter or CC across all desks. At `/-/desk/portal/requests/<owner>/<repo>/<index>` allow reading public messages and files, replying and uploading files.
- **FR-016** The optional public form at `/<owner>/<repo>/desk/new` MUST accept name, email, subject, description and attachments, honor instance captcha settings and apply equivalent intake rules.
- **FR-017** Only agents may browse desk issues in repository views or read internal notes and their files. Limit customer content to agents and relevant participants except for intentional handoff fields. Enforce these boundaries on direct links, search, references, project cards, downloads, integrations, notifications and quoted history, even in public repositories.
- **FR-018** Authorized integrations MUST support listing requests, reading and adding participants, escalating, reading and changing admin settings and accessing issues and comments under the same permissions. Deliver creation, reply and escalation events alongside ordinary issue and comment events only to authorized destinations.
- **FR-019** Per desk, report creations by source, median time from creation to first public agent reply among answered requests, escalated requests and customer-reopened requests. Audit enablement, disablement, agent team changes and form toggles with actor and time. Restrict per-message debug records of desk, index, sender and file and image counts to authorized operators.

### Key Entities

- **Desk** — one repository's intake address, agent grants, acknowledgement and channel preferences, with a bot shared by the owner's desks.
- **Request** — a numbered issue with origin, reporter, conversation, files, status and mail references.
- **Participant** — a unique address per request with reporter or CC role, optional account and origin through intake, thread or agent invitation.
- **Message** — an attributed public contribution or agent-only note whose files inherit its audience.
- **Portal invitation** — an address-specific sign-in opportunity with expiry and usage status.
- **Escalation** — a link from a request to an engineering issue recording who initiated it and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In staging, at least 9 of 10 first-time visitors submit a request and locate its acknowledgement within five minutes without assistance or an account.
- **SC-002** All 20 trial conversations spanning direct replies, changed subjects, forwarded colleagues and mail references stay on the intended request with zero duplicate issues.
- **SC-003** Across the acceptance scenarios, unauthorized readers receive zero protected messages or files and customers receive zero internal notes.
- **SC-004** At least 9 of 10 trial agents complete a handoff and identify the engineering outcome without code access or manual ticket copying, and rate the process easy or very easy.
- **SC-005** Within two releases, 25% or more of surveyed administrators using both products pilot Service Desk. Halvard and Quayside migrate off their previous helpdesks by June 2027.

## Assumptions

- Only agents edit titles. Use **Desk** as the tab name and the desk name as the sender display name without an override. Waiting requests never close automatically, including after 14 days.
- An agent's public reply starts Waiting on customer. A customer reply clears it and reopens a closed request. Notes do neither. Count distinct escalated and customer-reopened requests per reporting period.
- Outgoing mail is required for acknowledgements and portal links. Only email intake requires incoming mail. Disabling a desk suspends new submissions and replies while retaining authorized read access.
- A request address or message reference routes mail but does not prove an invitation. Require evidence of forwarding or participant approval and mailbox verification before granting a new sender history access. Verify claimed account identity before attributing actions. Keep unverified submissions as bot-authored reports pending confirmation.
- For command escalation use the agent's accompanying prose as summary, falling back to the title when absent. Agents review what they share with engineering. A back-link grants no access. Confidentiality takes precedence over unrestricted issue distribution and raw download diagnostics.
- Trial sample sizes, timing and satisfaction thresholds are proposed acceptance targets. The staging beta is scheduled for 2027-02-22, freeze for 2027-03-15 and Gitea 1.27 release for 2027-04-20.
- This release excludes SLA timers, business hours, timed escalation, chat, phone, social channels, satisfaction survey features, dashboards beyond the stated metrics, custom per-desk mail domains and automated or AI triage.
