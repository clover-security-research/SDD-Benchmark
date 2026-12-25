# Feature Specification: Support Desk

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for planning  
**Input**: Approved Support Desk PRD v1.3. Turn an existing Discourse group inbox into a help desk that customers can use entirely by email or through a separate requester portal.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep each conversation together (Priority: P1)

A customer can quote one reference to anyone handling their case. Agents keep the context even when a customer's mobile mail client drops threading information.

**Why this priority**: A stable conversation underpins every other desk workflow.  
**Independent Test**: Enable a desk on a test inbox, send a new email, then reply from the same address using only the reference.

**Acceptance Scenarios**:

1. **Given** an empty desk with prefix SD, **when** a customer emails it, **then** the acknowledgement contains `[SD-1]` and the agent finds one New, Normal ticket with the original message.
2. **Given** that ticket, **when** the customer sends a headerless reply with `sd 1` in the subject and copies a colleague, **then** it joins the same conversation and the colleague receives one invitation containing its public history.
3. **Given** earlier inbox conversations, **when** the lead converts them twice, **then** each conversation has one reference and their numbers reflect their original creation order.

### User Story 2 - Handle a case at a desk or from a phone (Priority: P1)

An on-call agent can take ownership, discuss an issue privately and answer the customer without switching devices.

**Why this priority**: A third of agent replies at two partners originate on phones.  
**Independent Test**: On a prepared ticket, compare a browser reply and an agent email, then inspect the customer mailbox and first-response measure.

**Acceptance Scenarios**:

1. **Given** an agent notification, **when** the agent replies with leading lines `#assign me` and `#note`, **then** the agent owns the ticket, coworkers see the note under the agent's name, and the customer receives no reply.
2. **Given** the same ticket, **when** the agent sends a public response, **then** the customer receives the text, the ticket records the agent as author and the response counts toward SLA just as a browser reply would.
3. **Given** a requester email beginning with `#status solved`, **when** it arrives, **then** the line is visible as ordinary customer text and does not solve the case.

### User Story 3 - See my history and resolve a request (Priority: P1)

A requester or invited colleague can review progress, reply and mark a request solved without signing into the forum.

**Why this priority**: Email-only customers need both current status and a record they can keep.  
**Independent Test**: Use separate customer mailboxes to open portal links and compare the lists, conversations, downloaded files and solved emails.

**Acceptance Scenarios**:

1. **Given** two customers with different tickets, **when** both visit the same portal list address, **then** each sees only their own authorized history in the page and its JSON representation.
2. **Given** a case with public replies and an internal note, **when** a participant solves it, **then** each current customer recipient receives a public PDF and rating link. An authorized agent exporting the full case also sees the internal note.
3. **Given** a removed participant, **when** they revisit a saved detail or attachment link using a still-valid portal session, **then** access to that case is denied.

### User Story 4 - Reuse a team response (Priority: P2)

Agents share a macro that replies, tags the case and grants approved beta access. Leads can schedule a macro for a ticket that has waited too long.

**Why this priority**: Repeated manual actions account for five of the nine clicks targeted per resolution.  
**Independent Test**: Apply the same macro to equivalent tickets from the composer, email, an authorized integration and a timed rule.

**Acceptance Scenarios**:

1. **Given** an eligible requester and approved beta group, **when** the macro runs, **then** the requester receives the personalized reply and the ticket shows the ordered actions and who initiated them.
2. **Given** a macro whose author leaves the team, **when** another authorized agent applies it, **then** the macro remains usable with its last editor identified.

### User Story 5 - Receive a large diagnostic file (Priority: P2)

A customer shares a dump using their file service and can confirm that support received a copy.

**Why this priority**: A typical Kestrel dump is 140 MB.  
**Independent Test**: Email a working share link and a failing link from a configured host, then inspect the originating reply and retry history.

**Acceptance Scenarios**:

1. **Given** a permitted host, **when** its link delivers a 140 MB file, **then** the customer and agents see the attached copy alongside the original link.
2. **Given** a host that remains unavailable, **when** both scheduled retries finish, **then** agents can see the URL and failure reason and the customer sees no internal diagnostic.

### Edge Cases

- Concurrent arrivals receive distinct references. A repeated delivery of the same message produces one post, one set of actions and one invitation per newly added person.
- A header match takes precedence over a conflicting subject. References from another desk never route mail there. An unrelated sender quoting a reference starts a separate request without receiving the referenced history.
- Expired or reused sign-in links grant no session. Private portal responses remain isolated across customers even during a solved-email burst.
- A retry after a successful download or solve notification does not duplicate the attachment or email. Closing an already solved ticket does not send another solved notice.

## Requirements *(mandatory)*

### Functional Requirements

Numbers 001–027 correspond to FR-1 through FR-27 in the PRD.

- **FR-001** Ship Support Desk as the bundled, default-off plugin `discourse-support-desk`. A site admin can enable it and create one desk per existing group with incoming mail, choosing that agent group, a lead group and a prefix (default SD). Other inboxes retain their existing behavior.
- **FR-002** Assign consecutive desk numbers at creation, never reuse a number, and show the stable reference in search, agent lists, portal views and every ticket email subject in brackets.
- **FR-003** Keep the existing private group conversation, including search, assignment, bookmarks and review. Its sidebar shows requester, participants, linked files, SLA deadline, status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), eligible agent assignee and tags. Start New, Normal and unassigned.
- **FR-004** Leads can bulk-convert existing group conversations in creation order. Conversion is opt-in and preserves posts and participants.
- **FR-005** Resolve primary and secondary sender addresses to existing identities. Represent unknown senders as staged users without creating a forum login. Apply the inbox's sender verification before granting identity-dependent privileges.
- **FR-006** Within the receiving desk, first match reply or reference headers to sent or received messages. Otherwise recognize bracketed, hyphenated or space-separated subject references, case-insensitively. Accept this fallback for authorized correspondents regardless of the group's unknown-sender setting. Unmatched mail opens a new ticket.
- **FR-007** Attribute verified agent and lead replies, including forwarded customer mail, to that worker without adding them as a participant. Parse one leading command per line before the body: `#note` makes the body private, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign me` or `#assign @username`, and `#macro <macro name>`. Strip parsed commands, report unknown ones in an agent-only note and leave external senders' text intact.
- **FR-008** Record detected bounces and automatic replies (including Auto-Submitted and X-Autoreply indications) without triggering status changes.
- **FR-009** On accepted customer mail, add eligible From, To and CC identities once. Skip requester, current participants, desk workers, desk addresses and site reply addresses. Honor the existing per-email staged-user cap.
- **FR-010** Email each newly added participant once with the bracketed reference, public conversation oldest first, links to public attachments and a portal sign-in link.
- **FR-011** Requesters can add and remove participants in the portal. Agents and leads can manage participants in the sidebar. Participants can invite by CC. Removal ends portal, file and future mail access for that ticket.
- **FR-012** Offer Reply and Internal note in the ticket. Notes are desk-topic whispers visible to desk agents, leads and site admins. Preserve site-wide whisper permissions elsewhere.
- **FR-013** Exclude internal notes and their files from every customer surface, including mail, summaries, PDFs, portal pages and JSON. Only a public worker reply counts as a first response.
- **FR-014** Allow named macros with optional reply text supporting `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`. Run actions in saved order: set status or priority, add tags, assign to self or a named agent, add requester to a group, or post an internal note.
- **FR-015** Agents and leads can create, edit and delete macros shared within their desk. Display the last editor and retain the library through staff turnover.
- **FR-016** Provide the standard site group picker for group grants. Require authorization for the specific destination group and record successful grants in group history.
- **FR-017** Apply macros from the composer toolbar, agent email, scoped integration or SLA rule with equivalent text, substitutions and ordered effects. Credit the applying worker or the desk system author for scheduled runs. Evaluate rules every ten minutes, including “Pending for five days.” Apply once per qualifying episode.
- **FR-018** For trusted links in requester or participant emails, keep the URL and attach the downloaded copy to that reply under the sender's identity. Support redirects and files up to and including 250 MB.
- **FR-019** Initialize trusted hosts to drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com.
- **FR-020** Leads can add or remove trusted hosts per desk, including approved on-premises file servers. Scope private-network access to the specifically authorized host and desk. Validate each redirect destination under the applicable outbound access policy.
- **FR-021** On download failure, record the URL and reason in an agent-only note. Retry at five and thirty minutes after the initial failure, stopping after success or the last attempt.
- **FR-022** At `/support`, accept an email and give the same response regardless of eligibility. Email a single-use link valid for 30 minutes only to an identity with a ticket. Redemption establishes a signed, support-path-only session for 30 days. Portal use confers no forum login, forum UI or active-user credit.
- **FR-023** At `/support/my`, list tickets where the visitor is currently requester or participant, newest first, 30 per numbered page. Include reference, subject, status and last update.
- **FR-024** At `/support/my/:reference`, show the authorized public conversation and attachments, accept replies as the visitor and allow the requester or participant to mark the case solved.
- **FR-025** Serve each portal page as a browser page and at its equivalent .json address. Both representations must agree on identity, content and permissions.
- **FR-026** On each transition to Solved, regardless of origin, send requester and current participants the solved notification with a public transcript named for the reference (e.g., `SD-1042-transcript.pdf`). Agents, leads and admins can separately export the complete PDF including notes. Both editions present the same public posts, authors, timestamps and attachment references in chronological order.
- **FR-027** Include a one-click Good or Bad satisfaction rating and optional comment in the solved email. Associate the response with that ticket.
- **FR-028** Leads and admins can configure SLA targets, portal title and logo, prefix, file hosts and the solved-to-closed interval (default 14 days). A customer reply within the reopening window reopens the same case. Later replies create a new, linked case.
- **FR-029** Give agents and leads integration access to list, read and update their desk tickets, apply macros and add notes. Enforce separate read and write scopes and desk membership. Site admins can work across desks. Emit ticket events for existing workflows. Linked files are the only new outbound HTTP traffic.
- **FR-030** Record status, assignment, macro and participant changes with actor and time, including system attribution for SLA actions. Record desk settings edits as settings changes, and log desk creation and agent/lead group changes in the staff action history.
- **FR-031** Provide desk dashboards with ticket counts per status, SLA breaches, first-public-response time and CSAT by agent, subject to the visibility decision below.

### Key Entities

- **Desk** binds one incoming group address to its workers, lead group, reference sequence, branding, file hosts and service targets.
- **Ticket** adds a reference and lifecycle to one group conversation. It has one requester, current participants, an optional assignee, deadlines, resolution time and satisfaction feedback.
- **Participant membership** records who joined, when and how. It grants access to one ticket's public history.
- **Macro and SLA rule** pair a desk-owned response and ordered actions with a manual invocation or timed condition.
- **Portal link and session** represent time-limited proof of mailbox control and subsequent portal identity. Current ticket membership determines access on each visit.
- **Ticket event** records the actor, change and time for the case timeline and desk reporting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At Northwind, fewer than 3% of customer replies create unintended duplicate tickets, down from 23%.
- **SC-002** At Northwind and Kestrel, median agent clicks per solved ticket drop from nine to four or fewer.
- **SC-003** Portal page response time stays below 300 ms at the 95th percentile during 5,200 views in 20 minutes following 1,400 solved emails, primarily list views and their data requests. Concurrent identities receive only their own authorized content.
- **SC-004** More than 15% of solved tickets receiving a rating invitation receive a satisfaction response.
- **SC-005** In partner acceptance trials, a phone-only agent can take ownership, reply and solve a case. An email-only customer can recover its history and rate the outcome without a forum login. Customer-visible artifacts contain zero internal notes or note attachments.

## Assumptions

- Prefixes are unique across desks so portal references are unambiguous. Leads may edit a prefix only before the first reference is issued.
- Agents see their own individual CSAT. Leads see all agent breakdowns for their desk, and admins can see all desks. Closed tickets appear in the default portal history. “Newest” means ticket creation time.
- SLA time runs 24/7. Measure first response from ticket creation to the first public worker reply. For scheduled macros, the system author supplies the agent name. A scheduled self-assignment requires a named eligible agent instead.
- Use the configured solved interval for reopening and auto-close. A reply exactly at the deadline still reopens the case. Apply the same rule to requester and participant replies.
- PDF is the v1 audit format. Where the PRD asks for the same document for all recipients, use a common presentation with audience-specific content. The confidentiality promise takes precedence.
- Treat a subject reference as a routing hint. Existing membership or an invitation establishes access. Apply equivalent checks to mail commands, customer file access and personalized portal responses. Approve private file destinations and macro group grants within site-admin-authorized bounds, including for scheduled actions.
- Depend on existing group mail delivery, secondary email identities, staged-user limits, private topics, uploads and group permissions. Hosted availability is Business and Enterprise. Target the four design partners (Northwind, Kestrel, Tallis and Fernhill) on 1 February 2027 and general availability in release 3.7 on 16 March 2027.
- V1 excludes chat, phone and social channels, AI drafting and triage, a knowledge base, multi-domain branding, seat billing and outbound webhooks.
