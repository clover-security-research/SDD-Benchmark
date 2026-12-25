# Feature Specification: Gitea Service Desk

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft specification for the approved Gitea 1.27 feature  
**Input**: Gitea Service Desk product requirements, reviewed with design partners on 2026-12-17.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for help by email (Priority: P1)

A customer emails support and continues the conversation from their usual mail client.

**Why this priority**: A customer and their colleagues can reach support without Gitea accounts.

**Independent Test**: Send a message with an attachment and a colleague on copy through the support forwarding address. Reply from the acknowledgement and from a forwarded copy.

**Acceptance Scenarios**

1. **Given** an enabled desk, **when** the customer emails it, **then** one numbered issue contains the subject, text and attachment, and both participants receive the number, reply instructions and portal link.
2. **Given** the acknowledgement, **when** a colleague replies from a forwarded copy, **then** the comment appears on the original request and the colleague receives subsequent public replies.
3. **Given** a reply sent to the plain desk address, **when** its mail headers reference an earlier outbound request message, **then** the reply joins that conversation.

### User Story 2 - Work a private support conversation (Priority: P1)

Agents triage the queue, coordinate privately and answer customers from the desk.

**Why this priority**: The desk needs a complete two-way conversation even in a public code repository.

**Independent Test**: Work a sample request as a desk-only agent and compare the resulting history as an agent, participant and unrelated repository watcher.

**Acceptance Scenarios**

1. **Given** an unassigned request, **when** an agent claims and labels it, **then** it leaves Unassigned and appears under Mine with its labels.
2. **Given** an internal note between two public messages, **when** the agent sends the second public message, **then** recipients see the new reply and the preceding public message. Only agents can retrieve the note or its attachments.
3. **Given** a customer reply containing an agent command, **when** it is saved, **then** it appears as customer text and causes no privileged action.

### User Story 3 - Hand a bug to engineering (Priority: P2)

A support agent sends a summary to the team that owns the code and follows engineering progress from the request.

**Why this priority**: The handoff removes duplicate issue entry without requiring code access.

**Independent Test**: As a desk-only agent, escalate a sample request to a private sibling repository. Comment on and close the target issue as an engineer.

**Acceptance Scenarios**

1. **Given** an agent with no target membership, **when** they select the target and confirm the summary, **then** engineering receives a linked, labeled issue and the agent sees its reference, title and state.
2. **Given** the linked issue, **when** engineering comments and closes it, **then** the agent sees attributed internal updates and the closed target state. The customer receives an update when the agent replies publicly.

### User Story 4 - Follow requests across desks (Priority: P2)

A reporter or copied colleague visits one portal to read and reply. Registered customers can start from their dashboard.

**Why this priority**: Customers can recover their history even after losing the original email.

**Independent Test**: Use one address on two desks, once as reporter and once on copy, and a different address on a third request.

**Acceptance Scenarios**

1. **Given** the first address, **when** its owner uses the emailed sign-in link, **then** both participating requests appear, the third is inaccessible, and a reply with a file reaches the selected request.
2. **Given** requests reported using a registered customer's primary and activated secondary addresses, **when** they open My requests, **then** both appear under the same account.

### User Story 5 - Offer an account-free web form (Priority: P2)

A repository admin publishes a support form that visitors can use without setting up email forwarding.

**Why this priority**: Projects can accept reports directly from a support page.

**Independent Test**: Enable the form with inbound mail disabled, submit a report, then disable the form and try another submission.

**Acceptance Scenarios**

1. **Given** the enabled form, **when** a visitor supplies their contact details, subject, description and an allowed file and satisfies the configured captcha, **then** the request reaches the same queue and acknowledgement flow as an emailed report.
2. **Given** the disabled form, **when** a visitor submits to its address, **then** no request is created.

### Edge Cases

- Ignore automatic mail replies, including messages identified by Auto-Submitted as automatically generated or by X-Autoreply. Repeated recipient addresses produce one participant per address. Exclude the reporter and desk delivery aliases from CC.
- A reply address identifying a request takes precedence over mail references. A plain desk address can thread only to a request on that desk. Unresolvable or ambiguous destinations must never deliver content to a different desk.
- An expired or already redeemed sign-in link gives no access. The visitor can request a fresh link.
- Failure to retrieve an image leaves the text readable. Opening a request never contacts the sender's image host.
- Closing the engineering issue updates the escalation while leaving the support request available for the agent to resolve.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Use the configured reply-address pattern with `desk-<owner>-<repo>` in place of `%{token}`. Existing account reply and unsubscribe addresses continue to work. |
| FR-002 | Create a marked issue in the desk repository with the email subject as title, message text as body and accepted attachments subject to normal upload limits. Show agents the reporter name, address, CC list and intake channel with the request. Acknowledge creation to the reporter and CCs using the desk's template, request number, reply instructions and portal link. |
| FR-003 | Match the From address, or form email, to a primary or activated secondary account address. Attribute matching requests to that account and group them in its history. For other senders the owner's desk bot authors the issue and the customer remains its named reporter. |
| FR-004 | Convert HTML-only messages to Markdown and store referenced inline images as request attachments. With remote downloads enabled, accept the request before retrieving referenced public images, then display stored copies. Respect the instance proxy, a ten-second timeout per image and configurable limits defaulting to 20 images per message and 5 MiB each. For failed, oversized or non-image downloads, identify the unavailable image to agents without exposing fetched private content. |
| FR-005 | Include the other people on To and Cc as participants. Record each person's role, address and how they joined. |
| FR-006 | All customer mail about a request uses the desk display name, instance sender address and a stable Reply-To using `desk-<owner>-<repo>-<index>` in the same address pattern. Customers can save, forward or reuse it in a fresh email. |
| FR-007 | Append mail to the request address as a public comment. At the plain desk address, match In-Reply-To or References to an outbound Message-ID for that desk. Create a request when neither identifies an existing conversation. |
| FR-008 | Add a new sender of threaded mail as a CC participant so they can follow the request and receive later replies. Include newly copied colleagues under the same recipient rules as intake. |
| FR-009 | Attribute threaded messages using the same address matching as creation. Attribution alone grants no agent authority. |
| FR-010 | Show agents a Desk queue of open requests with reporter, last activity, assignee and labels. Support filters for unassigned, mine, waiting on customer and escalated. Requests support ordinary issue numbering, search, references, milestones, projects, labels and assignment within their visibility rules. |
| FR-011 | Let agents choose public reply or internal note. Only agents may read internal notes and their files, including through ordinary issue views, programmatic access, search, notifications and integrations. Limit customer details, request content and public attachments to the request's participants and desk agents across those same surfaces, including direct links in public repositories. |
| FR-012 | After saving an authorized agent's web or email comment, apply standalone lines in the agent's own new text: `/close`, `/reopen`, `/label <name>`, `/assign @user` and `/escalate <owner>/<repo>`. Ignore commands in quoted or forwarded text. |
| FR-013 | After confirming the agent can work the request, allow escalation to any issue-enabled repository of the same owner, including private and newly created repositories. Create an issue as the owner's desk bot with the request title, agent summary, labels (create missing labels) and a permission-respecting back-link. This action grants no target membership or code access. |
| FR-014 | Show the target reference, title and current state on the request. Mirror engineering comments as internal notes naming the engineer, and record target state changes as internal notes. |
| FR-015 | At `/-/desk/portal` email a sign-in link to the submitted address, valid for seven days by default. Show its reporter and CC requests across desks. At `/-/desk/portal/requests/<owner>/<repo>/<index>` show public history and files and accept replies and uploads within normal limits. Enforce participation on each access. |
| FR-016 | Show registered customers their linked requests under **My requests** on the dashboard. Agents can identify one customer history across that account's activated addresses within desks they may work. |
| FR-017 | Let admins enable the public form at `/<owner>/<repo>/desk/new` and edit its instructions. Collect name, email, subject, description and optional attachments, apply instance captcha settings, and use the email intake rules for request creation, identity and acknowledgement. |
| FR-018 | Email the reporter and CC participants on public replies, closure and reopening. Quote the immediately preceding public message below each new public reply, including the original report when it is the first reply. |
| FR-019 | Deliver normal issue notifications for new requests and replies to authorized desk repository watchers. Preserve issue and issue-comment events and provide desk-request created, replied and escalated events for authorized integrations. Apply the same visibility rules to every delivery. |
| FR-020 | Instance operators can enable Service Desk (default off), set the portal link lifetime and adjust remote image limits. Repository admins control desk enablement, agent teams, acknowledgement template, form availability and image downloading (default on). Audit enablement, disablement, agent team changes and form toggles. |
| FR-021 | Members of designated agent teams, teams with write access to the Service Desk unit, and users with issue write access can work the desk. A Service Desk-only grant confers no code, pull request or other repository rights. Repository admins manage settings. Provision one non-interactive bot named `<owner>-desk` when the owner's first desk is enabled. |
| FR-022 | Support programmatic request listing, participant listing and addition, escalation, and reading and changing desk configuration. Apply agent permissions to request operations and administrator permissions to configuration. Existing issue and comment access must enforce desk visibility. |
| FR-023 | Per desk, report requests created by source, median elapsed time from creation to first public agent reply, escalations, and customer reopenings. Exclude acknowledgements and internal notes from first response. Debug intake records identify desk, request index, sender address, attachment count and image count, accessible to authorized operators. |
| FR-024 | Provide a “Setting up Service Desk” administrator guide covering dedicated and public repositories, mail-server forwarding from a support alias, and operation of the form and portal without incoming mail. |

### Key Entities

- **Desk** — a repository accepting support requests, with its agent teams, form, acknowledgement and mail preferences.
- **Request** — a numbered issue with a reporter, intake channel, public conversation, internal notes, files and support state.
- **Participant** — the reporter or a copied colleague, identified by email and linked to an account when applicable.
- **Portal sign-in link** — time-limited access delivered to one participant address.
- **Escalation** — a relationship from a support request to an engineering issue recording the initiating agent and target progress.
- **Desk bot** — the owner's shared author for guest requests, engineering handoffs and attributed engineering updates.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In acceptance trials of direct reply, forwarded reply, fresh mail to the request address and a referenced reply to the plain desk address, all four reach the original request with zero duplicate requests.
- **SC-002** — In the public-repository scenario, unrelated viewers receive zero request details and participants receive zero internal notes or internal files, including quoted mail and direct file links.
- **SC-003** — A desk-only agent can complete a private-repository handoff and observe the engineer's comment and closure with zero additional repository grants and no manual copying between issues.
- **SC-004** — A customer without an account can submit through each intake channel and follow up with a file. A registered reporter using two activated addresses can find both reports from one dashboard.
- **SC-005** — Within two releases, at least 25% of surveyed administrators who run a separate helpdesk alongside Gitea pilot Service Desk. Halvard and Quayside migrate off their current helpdesks by June 2027. These are post-release adoption measures.

## Assumptions

- Only agents edit request titles. Outbound mail uses the desk name without a per-desk display-name override. Waiting requests stay open until acted on. The repository tab is **Desk**.
- A public agent reply marks an open request waiting on customer. A customer reply clears waiting and reopens a closed request once. Internal notes leave waiting status unchanged.
- A forwarded conversation is an intentional invitation. Knowing or guessing a predictable request address alone must not disclose history. Where the sender's connection to the thread is unconfirmed, confirm the invitation with an existing participant before sharing history. Address matching identifies customer correspondence. Privileged actions require authenticated agent authorship.
- The escalation summary for an email command is the agent's accompanying text. With no summary, prompt the agent to supply one before opening the issue. Engineering sees the title, summary, labels and back-link explicitly shared in the handoff. Following the link still requires request access.
- Confidentiality takes precedence when ordinary issue discovery, watcher delivery or webhook settings would otherwise expose a desk conversation. Only operator-authorized public image sources may be retrieved. Failure diagnostics identify the URL and available status and omit raw response excerpts.
- Incoming mail is required only for email intake. Outbound mail is a dependency for acknowledgements, notifications and portal sign-in. Portal links are single use.
- The 1.27 scope excludes SLA timers, business hours, timed escalation or closure, chat, phone, social channels, satisfaction surveys, reporting beyond the specified measures, per-desk mail domains and automated triage.
- Release targets are kickoff January 11, intake and workspace February 8, staging beta with Halvard and Nordpeak February 22, freeze March 15 and general availability April 20, 2027.
