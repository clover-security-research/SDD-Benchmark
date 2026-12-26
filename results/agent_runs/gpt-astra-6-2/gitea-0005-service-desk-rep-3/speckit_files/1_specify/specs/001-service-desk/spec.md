# Feature Specification: Gitea Service Desk

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for planning  
**Input**: Approved Gitea Service Desk PRD for 1.27, targeting staging on 2027-02-22, feature freeze on 2027-03-15 and release on 2027-04-20.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get help by email (Priority: P1)

A customer emails support, includes a colleague and continues the conversation in their usual mail client.

**Why this priority**: This is the shortest path from an external report to an actionable issue.

**Independent Test**: Send a message with an attachment through a forwarded support address. Follow its acknowledgement from two mailboxes.

**Acceptance Scenarios**:

1. **Given** an enabled desk, **when** a customer emails it with a colleague on Cc, **then** one numbered request contains the subject, text and attachment, and both people receive the number, reply instructions and portal link.
2. **Given** a forwarded conversation, **when** the new colleague confirms participation and replies, **then** the reply appears in the original request and the colleague receives subsequent public updates.
3. **Given** a registered reporter, **when** they use their primary or activated secondary address, **then** the agent sees their account on the request and the reporter finds it in My requests.

### User Story 2 - Work a private support queue (Priority: P1)

An agent finds an unassigned request, claims it, consults a teammate privately, then answers the customer.

**Why this priority**: Staff need to resolve requests without disclosing internal discussions, including on a public project.

**Independent Test**: Use an open request, a desk-only agent, a participant and an ordinary repository watcher. Compare their views and notifications.

**Acceptance Scenarios**:

1. **Given** an unassigned request, **when** the agent assigns it to themselves, **then** it moves from Unassigned to Mine for that agent.
2. **Given** an internal note between two public messages, **when** the agent sends the second public message, **then** each participant receives that reply quoting the first public message. Only agents can read the note or download its files.
3. **Given** an ordinary public-repository watcher, **when** they search, follow a direct issue reference or receive repository updates, **then** none reveals the request or its participants.

### User Story 3 - Hand a bug to engineering (Priority: P2)

A support agent escalates a request and follows the fix without joining the engineering team.

**Why this priority**: The handoff removes duplicate ticket entry while preserving separate support and code permissions.

**Independent Test**: Escalate a sample request into a private same-owner repository as a desk-only agent, then comment and close as an engineer.

**Acceptance Scenarios**:

1. **Given** an agent with a summary ready, **when** they confirm a target, **then** engineering receives a labeled issue with the request title, summary and reference, and the desk shows its reference, title and state.
2. **Given** that linked issue, **when** an engineer comments and closes it, **then** the agent sees the update and closure as internal notes. The agent decides what to tell the customer.

### User Story 4 - Follow requests across desks (Priority: P2)

A participant opens a sign-in link to read and update requests without creating an account.

**Why this priority**: The portal provides a common history even when a customer has lost the original emails.

**Independent Test**: Use one address as reporter on one desk and CC on another, with a third unrelated request.

**Acceptance Scenarios**:

1. **Given** a fresh link delivered to that mailbox, **when** redeemed, **then** the visitor sees the first two requests, their public conversations and attachments, and can reply with a file.
2. **Given** an expired or redeemed link, **when** opened in a fresh session, **then** it grants no access and the visitor can request another.

### User Story 5 - Offer a web intake form (Priority: P2)

A project admin publishes a support form that visitors can use without repository access.

**Why this priority**: Projects can accept requests even without incoming mail.

**Independent Test**: Enable the form on a public project with incoming mail disabled and submit a request with a file as a visitor.

**Acceptance Scenarios**:

1. **Given** the form is enabled, **when** a visitor submits valid contact details, subject, description and file and meets the configured captcha requirement, **then** support receives one web request and the reporter receives the acknowledgement.
2. **Given** the admin disables the form, **when** a visitor submits to its previous address, **then** no request is created.

### Edge Cases

- Automatic replies are discarded. Replies addressed to a missing request or with ambiguous routing never create or update an unrelated issue.
- Repeated addresses, the reporter's own address and support forwarding aliases do not create duplicate participants or notification loops.
- Disabled downloads, unreachable images, oversized files and non-image responses leave the message text readable. Viewing the request never contacts the sender's image host.
- An unverified account address, a forwarded message and quoted command text confer no agent authority. A participant who is also an agent sees only public content in the customer portal.
- A target outside the owner, or one unable to accept issues, produces a visible escalation failure with no successful link recorded.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Each enabled desk accepts mail at the configured reply address with its token replaced by `desk-<owner>-<repo>`. Existing user reply and unsubscribe addresses retain their behavior.
- **FR-002** A new message creates one desk-marked repository issue with its own index, subject as title, message text as body, original attachments subject to instance upload limits, source and reporter details. The acknowledgement identifies the request and explains how to reply or open the portal.
- **FR-003** Use the From address for email and the email field for the form. Attribute verified primary and activated secondary addresses to their account, combining those requests in one customer history for agents. Otherwise the owner's non-interactive `<owner>-desk` bot authors the issue and the sender remains the named reporter.
- **FR-004** Convert HTML-only messages to Markdown and preserve embedded images as attachments. With remote downloads enabled, replace eligible image references with stored copies, honoring instance outbound network and proxy restrictions. Intake can finish before downloads. Defaults are 20 remote images per message, 5 MiB each and a ten-second timeout per image. Failed downloads link to an image-unavailable text attachment identifying the permitted URL and failure status without disclosing private network data or sensitive response content.
- **FR-005** Include additional To and Cc addresses as distinct CC participants, excluding desk routing addresses. Agents can see reporter name, address, source and participant list on the request and can add participants.
- **FR-006** Every customer notification uses the configured reply address with token `desk-<owner>-<repo>-<index>` as Reply-To. Saving, forwarding or composing a new message to that address preserves routing.
- **FR-007** Append replies at the request address as public comments. At the plain desk address, match In-Reply-To or References against a message previously sent for that desk before opening a new request.
- **FR-008** A new correspondent replying to a forwarded thread joins as CC upon confirmed participation and receives subsequent public replies. Merely knowing a numbered address cannot grant access to request history.
- **FR-009** Apply the same account attribution rule to a threaded comment as to the initial request. A claimed email address alone cannot authorize posting as another user.
- **FR-010** The Desk tab lists open requests with reporter, last activity, assignee and labels. Agents can filter by unassigned, mine, waiting on customer and escalated. Requests support ordinary issue labels, milestones, projects, assignments, references and search within their visibility rules.
- **FR-011** Agents choose a public reply or an internal note. Internal notes, their attachments and mirrored engineering updates appear only to desk agents in authorized repository views and integrations. Customer history, quotes, notifications and public feeds exclude them.
- **FR-012** After an authenticated agent's comment is saved, apply standalone authored lines for `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>` from the web or email. Ignore quoted history and customer commands. Show an invalid action's failure to the agent and retain the comment.
- **FR-013** Agents can choose any issue-capable repository of the same owner, including private and newly created repositories. On confirmation the desk bot creates an issue with the request title, agent's summary, request labels (creating missing labels) and back-link. The handoff grants neither code access to support nor request access to engineers.
- **FR-014** Display the engineering issue reference, current title and state on the request. Mirror engineering comments and state changes as bot-authored internal notes identifying the engineer. Closing the engineering issue leaves the support request under agent control.
- **FR-015** At `/-/desk/portal` visitors enter their email to receive a single-use sign-in link valid for seven days by default. A session lists all requests across instance desks where that address is reporter or CC. Each request at `/-/desk/portal/requests/<owner>/<repo>/<index>` supports reading public messages, downloading their files, replying and uploading files.
- **FR-016** My requests on the signed-in dashboard lists requests involving the account's verified addresses, once per request.
- **FR-017** The optional form at `/<owner>/<repo>/desk/new` accepts name, email, subject, description and attachments. Apply instance captcha settings and the same creation, attribution, file and acknowledgement rules as email.
- **FR-018** Email the reporter and CCs for public replies, closure and reopening using the instance sender and desk display name. Quote the immediately preceding customer-visible message below each new public reply when one exists.
- **FR-019** Notify authorized desk repository watchers of new requests and replies through ordinary issue notifications. Enforce the same audience on direct links, lists, searches, project cards, references, files, issue and comment access, and webhook deliveries, including on public repositories.
- **FR-020** Instance operators can enable Service Desk (off by default) and configure portal link lifetime and remote image count and size limits. Repository admins can enable or disable their desk, select agent teams, edit acknowledgements, toggle the form and toggle remote downloads (on by default). Provide a “Setting up Service Desk” guide covering support-address forwarding.
- **FR-021** Desk agents include issue writers and members of designated teams with write access to the Service Desk unit. That unit alone grants desk work privileges without access to code, pull requests or other repositories. Only repository admins may change desk settings.
- **FR-022** Authorized integrations can list requests, read or add participants, escalate and read or update settings under the same permissions as the workspace. Existing issue and comment integrations continue to work. Emit desk request events for creation, reply and escalation alongside applicable issue and issue-comment events.
- **FR-023** For each desk, report creation counts by source, median time from creation to first public human agent reply, escalation count and customer reopen count. Audit enablement, disablement, team changes and form toggles. Restricted debug logs identify the desk, request index, sender and attachment and image counts for each processed message.

### Key Entities

- **Desk** — A repository's support channel, intake address, settings, teams and owner-scoped bot.
- **Request** — A support issue with a reporter, intake source, participants, public history, internal notes, attachments and work state.
- **Participant** — A reporter or CC identified by mailbox, with an account association when verified. Participation is specific to a request.
- **Portal sign-in link** — A time-limited invitation to authenticate one mailbox and view its participating requests.
- **Escalation** — A link between the support request and the engineering issue, recording the initiating agent and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In the staging acceptance exercise, both email and form reporters complete submission and receive a numbered acknowledgement without creating an account. All three follow-ups (direct reply, forwarded reply and reply with matching message history) reach the original request exactly once.
- **SC-002** Across the public-repository scenarios, unrelated users see zero request details, and reporters and CCs see zero internal notes or internal attachments on any customer channel.
- **SC-003** A Halvard desk-only agent completes the handoff to a private engineering project and follows the engineer's comment and closure with zero code-access grants or manual copies between systems.
- **SC-004** A Quayside tester using two verified addresses sees every participating request exactly once in My requests. An unaffiliated mailbox sees zero of them.
- **SC-005** Within two releases, at least 25% of surveyed administrators using both Gitea and a helpdesk are piloting Service Desk. By June 2027 Halvard and Quayside confirm they have migrated from their previous helpdesks.

## Assumptions

- For 1.27 the tab is **Desk**. Only agents can edit titles. Outgoing mail uses the desk name without a per-desk display-name override. Waiting requests stay open until explicitly closed, including past 14 days.
- A public agent reply marks an open request waiting on customer. A participant's reply clears waiting and reopens a closed request, counting one customer reopen. Internal notes do neither.
- Mailbox confirmation is required before attributing an untrusted submission to an account. A new correspondent must demonstrate an invitation from a participant or obtain agent approval and verify their mailbox before receiving private history. These checks reconcile forwardable addresses with the PRD's confidentiality goal.
- Customer privacy applies to every issue surface. An escalation intentionally shares only the selected title, summary, labels and restricted back-link. Agents review those fields for customer details before sharing. For email escalation the agent's newly authored prose supplies the summary, or the title serves as the summary for a command-only message.
- Image failure diagnostics may include up to 2 KiB of safe diagnostic text from an allowed public destination. Blocked destinations and sensitive responses produce a status-only diagnostic. Instance operators control access to diagnostic logs containing customer addresses.
- Incoming mail is needed for email intake. The form and portal work with incoming mail disabled. Outgoing delivery is required for acknowledgements, notifications and portal sign-in. Operators manage custom support aliases at their mail server.
- Release scope excludes SLA timers, business hours, timed escalation, chat, phone, social channels, satisfaction surveys, additional reporting dashboards, per-desk mail domains and automated or AI triage.
