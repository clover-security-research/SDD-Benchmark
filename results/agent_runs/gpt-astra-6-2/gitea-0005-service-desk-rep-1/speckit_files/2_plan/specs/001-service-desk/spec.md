# Feature Specification: Gitea Service Desk

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft specification for approved 1.27 scope  
**Input**: Gitea Service Desk PRD, design-partner review of 2026-12-17

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for help by email (Priority: P1)

A customer can start and continue a conversation from their mailbox. This is the primary intake channel and requires no Gitea account.

**Independent test** — Send a device report to a forwarded support address with a colleague copied, then reply from two mail clients.

**Acceptance scenarios**

1. Given an enabled desk, when the report arrives, both people receive the same request number, reply instructions and portal entry point. The agent sees one issue with the subject, description, reporter and attachments.
2. Given the acknowledgement, when a participant replies to the desk address with the original message reference, the response joins that issue. When a colleague replies to a forwarded request address, their message joins the same issue and they receive subsequent public updates.

### User Story 2 - Work a request privately (Priority: P1)

An agent can triage and answer customers alongside existing issue work. Keeping the two audiences distinct makes this usable even in a public repository.

**Independent test** — Give support staff only Service Desk write access, seed an open request, and compare the agent, reporter and public visitor views.

**Acceptance scenarios**

1. Given an unassigned request, when the agent assigns it to themselves, it moves from Unassigned to Mine. After a public question it appears under Waiting on customer.
2. Given an agent note between two public messages, when the agent replies publicly, participants receive the reply quoting the preceding public message. Only agents can read the note or its attachments.
3. Given a public code repository, when a visitor browses issues, follows a direct reference or searches for the request title, the customer conversation and contact information remain private.

### User Story 3 - Hand a bug to engineering (Priority: P2)

Support can involve the team that owns the code without gaining access to that team's repository. This removes the manual handoff that design partners identified.

**Independent test** — Give an agent a desk request and a private engineering target owned by the same organization.

**Acceptance scenarios**

1. When the agent selects the target, enters a summary and confirms, engineering receives one issue with the agreed handoff details. The agent sees its reference, title and state from the desk.
2. When an engineer comments and closes the issue, support sees the attributed comment and closure internally. The customer receives an update when support replies.

### User Story 4 - Follow requests across desks (Priority: P2)

A customer can find a conversation even after losing the original email. A registered customer can use their existing dashboard.

**Independent test** — Seed requests in two desks with one address as reporter and CC respectively, plus a third request for another customer.

**Acceptance scenarios**

1. When the address holder redeems a current sign-in link, the portal lists the first two requests, their public conversations and public files. A reply with an upload reaches the selected request.
2. When a registered customer signs in, My requests includes participation through their primary and activated secondary addresses. An unrelated customer cannot open those requests using the portal detail URL.

### User Story 5 - Submit from the project website (Priority: P2)

A visitor can reach support directly from a project's website, including when incoming mail is unavailable.

**Independent test** — Enable the public form on a desk with incoming mail disabled.

**Acceptance scenario** — Given a visitor who fills out the form, meets the configured captcha requirement and uploads an allowed file, submitting creates one numbered request with the file and emails an acknowledgement. Disabling the form closes this intake route.

### User Story 6 - Operate a repository desk (Priority: P2)

An administrator chooses where requests live and which staff handle them. Operators can evaluate adoption and response time without a separate reporting product.

**Independent test** — Enable the instance feature, configure one of two repositories, change the agent team and process a known sample of requests.

**Acceptance scenario** — The configured repository accepts requests, newly authorized agents can work them, and former agents lose desk access unless separately eligible. Audit history records the configuration changes and desk counters agree with the sample.

### Edge Cases

- Automatic replies identified by Auto-Submitted or X-Autoreply produce neither a request nor a reply loop. Repeated recipient addresses yield one participant and one copy of each notification.
- Unknown or ambiguous desk destinations never deliver a message to a different desk. References from another desk cannot redirect a message across desks.
- If an image is unavailable, oversized or disallowed, the request remains readable. Opening it never causes the reader's browser to contact the sender's image host.
- Expired or redeemed portal links give no access. The address holder can request a fresh link. An acknowledgement or forwarded reply address alone cannot sign a reader into the portal.
- A customer's message containing a quick action remains ordinary text. Quoted commands from earlier messages cannot trigger actions.

## Requirements *(mandatory)*

### Functional Requirements

The first nineteen identifiers correspond to the numbered functional requirements in the PRD.

- **FR-001** — A desk receives email at the configured reply address with its token replaced by `desk-<owner>-<repo>`. Existing personal reply and unsubscribe addresses retain their behavior.
- **FR-002** — A new desk message creates a numbered issue marked as a request. Its title is the subject, its body contains the message, and attachments follow existing upload types, sizes and limits. Agents see sender name, email, copied contacts and intake source.
- **FR-003** — Use the From address or form email as reporter. Attribute a confirmed match to the account with that primary or activated secondary address and group its history for agents. Otherwise the owner's non-interactive `<owner>-desk` bot authors the issue on behalf of the recorded reporter.
- **FR-004** — Convert HTML-only mail to Markdown with stored copies of inline and, when enabled, remote images. Intake can finish before remote retrieval. Respect instance proxy policy, a ten-second timeout per fetch, and configurable defaults of 20 remote images per message and 5 MiB each. Show an image-unavailable.txt attachment for failed retrieval with the source, available status and up to 2 KiB of safe diagnostic text. Only public image resources may be retrieved, including after redirects.
- **FR-005** — Include distinct To and Cc recipients as participants, excluding the desk routing addresses, its forwarding alias and the reporter. Send the configurable acknowledgement with the request number, reply instructions and portal entry point to the reporter and CCs.
- **FR-006** — Every customer email about the request uses the instance sender, the desk display name and the reusable reply address with token `desk-<owner>-<repo>-<index>`. Saving or forwarding that address preserves the destination.
- **FR-007** — Mail to the request address appends a public reply. Mail to the plain desk address joins the matching request when In-Reply-To or References contains a message identifier Gitea sent for that request. Otherwise plain desk mail opens a new request.
- **FR-008** — A colleague replying through a forwarded thread becomes a CC participant for that request and receives later public replies. Confirm their invitation before granting history access as described under Assumptions.
- **FR-009** — Apply the same account attribution rule to threaded messages as to intake. Account attribution alone confers no agent privileges.
- **FR-010** — The Desk tab lists open requests with reporter, last activity, assignee and labels. Agents can filter by unassigned, assigned to me, waiting on customer and escalated.
- **FR-011** — Agents choose public reply or internal note. Every viewing and delivery channel must restrict notes and their files to desk agents, including ordinary issue views, programmatic reads, email quotes, notifications, integrations and portal downloads.
- **FR-012** — After saving an authenticated agent's comment from the web or email, apply standalone lines in their newly authored text: `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>`. Each action requires the same authority as its interactive equivalent.
- **FR-013** — Agents can select any issue-capable repository of the same owner, including private and newly created repositories. On confirmation the desk bot creates the engineering issue with request title, agent summary, request labels (creating missing labels) and a permission-checked backlink. The handoff grants no code access.
- **FR-014** — Show target reference, title and current state on the request. Mirror engineering comments as bot-authored internal notes naming the engineer. Record target closure internally and reflect reopening. Support controls the customer-facing response and request state.
- **FR-015** — At `/-/desk/portal` an address holder can request a sign-in email. A link is valid for seven days by default. The signed-in portal lists all requests across the instance for that participant address and supports reading, replying and uploading at `/-/desk/portal/requests/<owner>/<repo>/<index>`.
- **FR-016** — My requests on the account dashboard shows the registered customer's requests with the same audience restrictions as the portal.
- **FR-017** — An enabled form at `/<owner>/<repo>/desk/new` accepts name, email, subject, description and attachments, honors instance captcha settings and applies the same attribution, acknowledgement, attachment and privacy rules as email.
- **FR-018** — Email the reporter and CCs on public replies, close and reopen. Each public-reply email quotes the previous customer-visible message below the new text.
- **FR-019** — Eligible desk repository watchers receive normal Gitea notifications for new requests and replies. Watching alone grants no access.
- **FR-020** — Requests support ordinary issue indexes, references, labels, milestones, projects, assignees, search and issue integrations. Only agents see them in repository issue lists. Enforce the request audience on direct links, search results, project cards, attachments and ordinary issue access as well.
- **FR-021** — Instance operators can enable Service Desk (default off) and configure link lifetime and remote image limits. Repository admins enable or disable the desk, choose agent teams, edit the acknowledgement, configure the form and toggle remote image retrieval (default on). The first desk establishes one bot per owner.
- **FR-022** — Selected agent teams, teams with Service Desk write permission and users with issue write access can work the desk. Service Desk access alone gives no access to source, pull requests or other repositories. Only repository admins manage desk settings.
- **FR-023** — Integrations can list requests, list/add participants, escalate and read/update settings with the corresponding user's permissions. Ordinary issue and comment integrations remain available. Deliver desk_request events for creation, reply and escalation alongside applicable issues and issue_comment events, restricted to destinations authorized for the data.
- **FR-024** — Report per-desk creations by source, median elapsed time from creation to first public human agent response, escalation count and customer reopen count. Audit enabling/disabling, team changes and form toggles. Restricted debug intake logs identify desk, request index, sender address and attachment and image counts.
- **FR-025** — Provide a “Setting up Service Desk” administrator guide covering support-address forwarding, incoming and outgoing mail prerequisites, dedicated support repositories and enabling a desk in a public code repository.

### Key Entities

- **Desk** — One repository's support configuration, intake address, agent teams and acknowledgement. Its owner supplies the bot identity shared by that owner's desks.
- **Request** — An issue belonging to one desk, with a number, source, reporter, participants, conversation, files and state. Each message and its files share an audience.
- **Participant** — A reporter or copied address on a particular request, optionally linked to a registered account. Participation in one request grants no access to others.
- **Portal sign-in link** — Single-use proof of mailbox access with an expiry. A session is scoped to its address.
- **Escalation** — A link between the support request and an engineering issue, recording the initiating agent and time. Each side retains its own audience and lifecycle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In the intake and forwarding scenarios, each original submission produces exactly one request, and all subsequent messages reach that request without manual merging.
- **SC-002** — In the public-repository and portal scenarios, unrelated visitors see zero customer records and participants see zero internal notes or internal files across the specified channels.
- **SC-003** — Halvard's support agent can complete the engineering handoff and identify the engineer's update and final state without copying the request between tools or obtaining access to firmware code.
- **SC-004** — In the cross-desk scenario, the reporter can find both eligible requests, reply and upload a file without creating an account. Quayside's registered reporter can locate the same history through My requests.
- **SC-005** — Within two releases, 25% of surveyed administrators already running a helpdesk alongside Gitea pilot Service Desk. Halvard and Quayside migrate off their previous helpdesks by June 2027.

## Assumptions

- For 1.27, agents edit titles, outgoing mail uses the desk name without an override, waiting requests stay open until explicitly closed, and the repository tab is named **Desk**.
- A public agent reply marks the request waiting on customer. A customer reply clears that flag and reopens a closed request. Internal notes leave both states unchanged.
- Privacy governs conflicts with ordinary issue sharing. Engineering receives only the explicit handoff fields. Private request details remain behind the backlink. For email escalation, use the agent's newly written prose as the summary, leaving it empty for a command-only message.
- A claimed sender address identifies the contact. Acting as a registered user or executing agent commands requires evidence of sender identity. A forward can invite a colleague, but a guessable request number cannot prove invitation. Where the forwarded invitation cannot be established, confirm inclusion with an existing participant before disclosing history or sending future updates.
- Failed-image diagnostics exclude credentials, private resources and sensitive response content. Disabling downloads leaves remote references inert while preserving inline attachments.
- Incoming mail is required for email intake only. Outgoing mail delivers acknowledgements, updates and portal links. Operators manage support aliases. Disabling a desk stops new intake and preserves the audience restrictions on existing records.
- Target milestones are kickoff January 11, intake and workspace February 8, Halvard/Nordpeak staging beta February 22, freeze March 15 and Gitea 1.27 release April 20, 2027.
- Scope excludes SLA timers and policies, business hours, chat, phone, social channels, surveys, reporting dashboards beyond desk counters, custom per-desk sending domains and automated or AI triage.
