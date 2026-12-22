# Feature Specification: Support Desk

**Feature Branch**: None assigned (specification created from a detached checkout)

**Created**: 2026-12-08

**Status**: Ready for planning

**Input**: Support Desk PRD v1.3, approved for build

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep each support conversation together (Priority: P1)

As a customer, I can email my usual support address and quote a stable ticket reference. As an agent, I can find the conversation even when a mail client drops threading headers.

**Why this priority** — Reliable intake and threading are foundational to the desk.

**Independent Test** — Enable a desk, send a new request, and reply from the requester address using the subject reference alone.

**Acceptance Scenarios**

1. **Given** a desk inbox, **when** a customer sends a new request, **then** one group conversation and one New, Normal-priority ticket exist and the acknowledgement includes its reference.
2. **Given** an existing ticket, **when** its requester replies with any supported reference format and no matching headers, **then** the reply reaches that ticket regardless of the inbox's unknown-sender reply setting.
3. **Given** a group with older inbox conversations, **when** the lead converts them in bulk, **then** their history remains available and references follow original creation order.

### User Story 2 - Work tickets from Discourse or email (Priority: P1)

As an agent, I can reply, triage, assign, and leave private notes from the ticket view or my mailbox.

**Why this priority** — Field agents need to handle the queue without opening Discourse.

**Independent Test** — Use a seeded ticket to perform the same operations in Discourse and from an agent's secondary email.

**Acceptance Scenarios**

1. **Given** a desk agent, **when** they send a public reply through either channel, **then** it carries their name, reaches the current customer audience, and has the same SLA effect.
2. **Given** an agent email with leading commands for status, priority, assignment, and an internal note, **when** it is processed, **then** the ticket reflects the authorized changes and the note is visible only to authorized staff.
3. **Given** a customer email containing the same commands, **when** it reaches the ticket, **then** those lines appear as ordinary reply text and perform no privileged action.

### User Story 3 - Share and follow tickets without a forum account (Priority: P1)

As a requester or participant, I can follow my ticket history, reply, and mark tickets solved using a sign-in link. As a requester, I can bring colleagues into the conversation and remove them when needed.

**Why this priority** — Customers need self-service history and control over sharing.

**Independent Test** — Add a colleague by CC, sign in as each customer, then remove the colleague and recheck access.

**Acceptance Scenarios**

1. **Given** a requester CCs an eligible colleague, **when** the reply is processed, **then** the colleague receives one welcome email with public history and a portal sign-in link.
2. **Given** a valid fresh link, **when** the customer opens it, **then** they can browse their authorized tickets, reply, and mark one solved without obtaining a forum session.
3. **Given** a participant with an existing portal session, **when** they are removed, **then** subsequent portal reads, attachment access, writes, and ticket notifications enforce the removal.

### User Story 4 - Close and document a case (Priority: P1)

As a customer, I get a public PDF record and can rate the support I received. As an agent, I can export a complete PDF for an authorized handoff.

**Why this priority** — Customers need auditable records and staff need a complete case history.

**Independent Test** — Seed a ticket with public replies and private notes, solve it, and compare the customer attachment with the staff export.

**Acceptance Scenarios**

1. **Given** a ticket with public replies and internal notes, **when** it becomes Solved, **then** all current customer recipients get the public PDF and a rating link, and the staff export includes the internal notes.
2. **Given** a solved ticket, **when** a requester replies through email or the portal within 14 days, **then** the ticket reopens. A later reply creates a linked follow-up.
3. **Given** a solution email, **when** an authorized recipient submits Good or Bad with an optional comment, **then** the rating is recorded against that solution.

### User Story 5 - Standardize frequent work (Priority: P2)

As an agent, I can maintain a shared macro library and apply the same response and ordered actions from whichever supported channel I use.

**Why this priority** — Macros reduce repetitive work and preserve team practices across staffing changes.

**Independent Test** — Apply one macro to equivalent tickets through the composer, email, agent integration, and a matching SLA rule.

**Acceptance Scenarios**

1. **Given** an authorized macro with reply text, an assignment, tags, and a note, **when** applied through each path, **then** its substitutions and ordered effects match for equivalent inputs and the timeline identifies the trigger.
2. **Given** a group-grant action authorized for this desk, **when** the macro runs, **then** the requester joins that group and the grant is auditable. A revoked or unauthorized grant leaves membership unchanged.

### User Story 6 - Receive large files without opening shared links (Priority: P2)

As an agent, I can open a ticket upload when a customer shares a file through an approved host. As a requester, I can verify receipt in the portal.

**Why this priority** — Logs and crash dumps can exceed email attachment limits.

**Independent Test** — Submit an eligible file link and an unavailable one to a seeded desk ticket.

**Acceptance Scenarios**

1. **Given** a link on a trusted host and an allowed destination, **when** the file is within the size limit and can be retrieved, **then** the ticket reply retains the link and displays the uploaded copy to authorized viewers.
2. **Given** a temporarily unavailable eligible file, **when** retrieval fails, **then** staff see the reason and the two scheduled retries occur without duplicate uploads.

### User Story 7 - Configure and monitor a desk (Priority: P2)

As a site admin, I can enable Support Desk and designate its teams. As a desk lead, I can configure the desk and monitor queue health.

**Why this priority** — Teams need to onboard at their own pace and understand SLA performance.

**Independent Test** — Create a desk for one group, change its branding and SLA settings as a lead, and inspect its dashboard and audit history.

**Acceptance Scenarios**

1. **Given** a group with incoming mail, **when** an admin creates a desk, **then** designated staff gain the desk capabilities and other group inboxes keep their existing behavior.
2. **Given** a configured desk, **when** a lead updates policy and triggers a due SLA rule, **then** the change and rule execution are attributed and the dashboard reflects ticket status, breaches, and first-response time.

### Edge Cases

- A valid header match takes precedence over a conflicting subject. References are scoped to the destination desk. Conflicting candidates within the same resolution step require manual review without appending or disclosing ticket content.
- A reference or threading header only locates a ticket. Desk staff and current customer participants must be independently authorized to reply. A previously unknown or removed sender cannot join by supplying a reference or threading header.
- Concurrent intake and redelivery preserve one reference per conversation, unique allocations, and single processing of the same inbound message. Duplicate CC addresses and mail retries produce one welcome email per addition.
- Auto-replies and bounces are recorded for matched tickets and leave the queue, participants, and SLA state unchanged. Expired or redeemed links cannot start a new session.
- Two customers using the same portal URL, including its machine-readable form or attachments, receive only content authorized for their own sessions. Unauthenticated, unauthorized, and removed users receive no ticket details.
- Unsafe destinations, oversized files, and unsupported redirects produce no upload. Retries recheck the applicable permissions and destination rules.
- Repeated saves of an already Solved ticket do not resend its notification. A subsequent solve following a reopen starts a new solution cycle.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The bundled Support Desk feature MUST ship disabled with no automatic conversion. A site admin can enable it and create one desk per existing group with incoming email, select its lead group, and manage both group assignments. The inbox group is the agent group.
- **FR-002** — Each ticket MUST use the existing private group conversation and receive a stable, sequential, non-reused desk number when created. The prefix defaults to SD. The bracketed reference MUST appear in every ticket email subject and the reference MUST be visible in the portal, agent queues, and search. Existing conversation search, bookmarks, assignment, and review capabilities remain available to authorized staff.
- **FR-003** — The desk MUST track requester, participants, assignee, tags, SLA due time, status (New, Open, Pending, On hold, Solved, Closed), and priority (Low, Normal, High, Urgent). The sidebar MUST display these fields and linked files. Staff can update status, priority, assignment, and tags. Assignment targets must be eligible desk staff.
- **FR-004** — Leads and admins MUST be able to bulk-convert existing inbox conversations, allocating references in creation order and skipping conversations already converted.
- **FR-005** — Inbound mail MUST match the From address against existing primary and secondary addresses using group inbox identity rules and stage eligible unknown customer senders. Privileged agent attribution and commands require verified sender identity under the site's trusted inbound mail policy.
- **FR-006** — Inbound mail MUST look first for matching In-Reply-To or References for the destination desk, then for a case-insensitive subject reference in bracketed, hyphenated or space-separated form. Subject matching operates independently of the group's unknown-sender setting. Unmatched ordinary customer mail starts a New, Normal ticket and receives an acknowledgement. A matched conversation accepts replies only from authorized senders. Unauthorized matched messages receive no existing ticket information.
- **FR-007** — Verified agents and leads MUST be able to reply to desk notifications or return customer mail to the desk, preserving their identity and public-reply SLA effects without joining as a participant. Leading command lines MUST support `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me`, and `#macro <name>`. Command lines are removed from the reply. Unknown or invalid commands produce a staff-only diagnostic. Customer command text is ordinary content. A note email keeps its email body private.
- **FR-008** — Matched auto-replies and bounces MUST be recorded as delivery activity and excluded from conversation replies and status changes.
- **FR-009** — Authorized inbound customer mail MUST add eligible new From, To, and CC identities as participants, excluding the requester, current participants, desk staff, desk addresses, and site reply addresses. The site's staged-user cap applies. Requesters and staff can add or remove participants through their respective interfaces. Participants can add by CC.
- **FR-010** — Each newly added participant MUST receive one welcome email with the public thread oldest first, authorized attachment links, and a sign-in link. Future public reply notifications MUST go to the current customer audience.
- **FR-011** — Desk agents, leads, and site admins MUST be able to create and view internal whispers for authorized desk tickets. Desk-specific whisper access MUST preserve site-wide configuration and prevent internal notes and their attachments from appearing in any customer surface, notification, transcript, or SLA reply count.
- **FR-012** — Desk staff MUST be able to create, edit, delete, and apply shared macros and see who last edited each one. A macro has a name, optional reply text, and ordered actions. Supported substitutions are requester name, ticket reference, agent name, and ticket subject. Supported actions are status, priority, tags, assignment to the applying or a named eligible agent, requester group membership, and internal note.
- **FR-013** — The standard group picker MUST list site groups. A group grant MUST require explicit authorization for the desk from a site admin or authorized manager of the target group, with the same restrictions enforced when the macro runs. Grants MUST appear in group membership history.
- **FR-014** — The composer, email command, authorized agent integration, and SLA rules MUST apply equivalent macro definitions with equivalent ordered effects. Human-triggered public replies identify the applying agent and scheduled public replies identify the desk's system author. Automation MUST retain the macro after its author leaves and enforce current permissions. Failed actions MUST be reported to staff, and retries MUST avoid duplicate effects.
- **FR-015** — Customer email links on trusted hosts MUST be eligible for retrieval, with a maximum file size of 250 MB. A successful upload is associated with the sender and reply, visible to the same authorized audience as the reply, and supplements the original link.
- **FR-016** — Default trusted hosts MUST include drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com, and app.box.com. Leads and admins can manage desk host lists. Private destinations require explicit site-admin authorization for the desk and remain subject to site network policy. Redirects MUST be checked at every hop, allowing eligible public delivery hosts under that policy. Desk configuration applies only to linked-file retrieval.
- **FR-017** — Failed eligible downloads MUST create a staff-only diagnostic with the URL and reason. Retryable failures receive two retries, scheduled 5 and 30 minutes after the initial failure.
- **FR-018** — The portal MUST accept an email at /support and return the same visible result regardless of eligibility. An address with a current ticket relationship receives a single-use sign-in link valid for 30 minutes. Successful redemption MUST establish a signed, portal-only session limited to /support and valid for 30 days. Portal sign-in MUST leave forum login state and active-user accounting untouched.
- **FR-019** — The portal MUST show authorized requester and participant tickets at /support/my, newest by last update first, 30 per page. Each entry shows reference, subject, status, and last update. At /support/my/:reference, users can see public replies and attachments, reply under their own identity, and mark the ticket solved.
- **FR-020** — Portal list and detail pages MUST offer corresponding JSON representations with the same authorization and public-content rules as the displayed pages. Personalized responses and attachments MUST remain isolated by authorized identity under peak load and caching.
- **FR-021** — Each transition into Solved MUST send current requesters and participants a solution notification with the reference and public PDF named by reference (for example, SD-1042-transcript.pdf). The PDF and staff export MUST use consistent formatting and show oldest-first replies, authors, timestamps, and attachment information within the audience's access. Staff export includes every internal note.
- **FR-022** — Solution emails MUST include a Good or Bad rating with optional comment. Accept one editable response per authorized recipient and solution cycle, associated with the ticket.
- **FR-023** — A requester or participant reply within 14 days of the most recent solve MUST reopen the ticket, including a ticket already auto-closed within that window. A later reply starts a new ticket linked to the previous one. Solved tickets auto-close after the desk's configured interval, default 14 days.
- **FR-024** — Leads and admins MUST be able to manage the portal title and logo, prefix before the first ticket allocation, SLA targets, SLA rules, trusted hosts, and auto-close interval. SLA rules are evaluated every 10 minutes and can run a macro when a configured condition is met, such as being Pending for five days.
- **FR-025** — Scoped agent integrations MUST support listing tickets by desk, reading and updating ticket details, applying macros, and adding notes. Read and write scopes are distinct and access requires agent or lead membership in the target desk. All staff and customer surfaces MUST enforce their own ticket and action permissions.
- **FR-026** — Ticket events MUST record status, assignment, macro, and participant changes with actor attribution, including the system actor for SLA rules. Desk creation, agent and lead group changes, and desk settings changes MUST be auditable. Ticket events MUST be available to Discourse Workflows.
- **FR-027** — Staff dashboards MUST show ticket counts by status, SLA breaches, and first-response time. Leads and site admins see per-agent CSAT. Agents see their own CSAT.
- **FR-028** — Existing inbound processing and group or site mail delivery MUST support desk mail, including stable message identifiers. Hosted availability is Business and Enterprise, with Northwind, Kestrel, Tallis, and Fernhill beta targeted for 1 February 2027 and GA targeted for 16 March 2027.
- **FR-029** — V1 scope excludes live chat, phone, social intake, AI replies and triage, a customer knowledge base, separate desk domains, billing and seat licensing, and outbound webhooks.

### Key Entities

- **Desk** — Existing incoming inbox and its staff groups, reference sequence, trusted hosts, branding, and SLA policies.
- **Ticket** — A group conversation with a reference, customer audience, state, assignment, tags, due time, solution history, and follow-up relationships.
- **Participant** — An existing or staged identity with a ticket-specific relationship and an addition source and time.
- **Macro and SLA rule** — A shared version of reply text and ordered actions, and a timed condition that can invoke it.
- **Portal sign-in link and session** — Email-based, limited-duration access to current customer ticket relationships.
- **Ticket event** — A change or action attributed to a human or system actor.
- **Transcript and satisfaction response** — An audience-scoped case record and a recipient's rating for one solution cycle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Fewer than 3% of Northwind customer replies open duplicate tickets, down from 23%, measured over comparable support periods.
- **SC-002** — Median agent clicks per solved ticket fall from nine to four or fewer at Northwind and Kestrel.
- **SC-003** — Portal list and detail requests stay below 300 ms at p95 during a release-day workload of 1,400 solves in an hour and 5,200 portal page views in 20 minutes, including their corresponding data requests.
- **SC-004** — More than 15% of delivered solved notifications receive a satisfaction response from the addressed recipient.
- **SC-005** — All acceptance samples for welcome emails, solution PDFs, portal pages, and attachments contain only content authorized for each customer recipient. All supported agent email acceptance scenarios complete without a browser.

## Assumptions

- Prefixes are fixed after the first allocation and unique across desks, including case variants, because customer and staff lookups use a reference alone. Desks can choose a different prefix before creating tickets.
- Closed tickets appear in the standard portal history. CSAT is visible to an agent for their own work and to leads and admins across agents. PDF is the v1 transcript format.
- SLA clocks use elapsed time around the clock. Creation starts the first-response clock, and the first public staff reply satisfies it. A duration-based SLA rule fires once per qualifying status interval. Customer replies open or reopen actionable tickets, and a first public staff reply moves New to Open unless an explicit status action applies.
- The 14-day reply window is independent of the lead's auto-close interval. Current participants have the same follow-up behavior as the requester, regardless of channel. Portal ordering uses last public update with a stable tie-breaker.
- Solved PDFs and participant welcome messages share the public visibility rules of the portal. Staff PDFs share the same presentation and include internal notes. Personalized portal content requires identity isolation even when serving peak traffic.
- Thread matching and customer authorization are independent. Authorized customer replies may invite eligible colleagues, while an unverified sender or someone who knows a reference alone cannot inherit access or staff powers. Removing a participant ends their current access and notifications. A later deliberate invitation can restore membership.
- Group grants require authority over the target group, including for scheduled execution. Private file retrieval depends on site-approved destinations and network reachability. A lead's trusted-host list cannot by itself broaden network access.
- An email combining a note command and a macro keeps the email body private. A macro's own configured public reply remains a separate, explicit action. Invalid commands leave their requested changes unapplied.
- Discourse group inboxes, existing email identity and delivery, staged users, private conversations, and authorized uploads are prerequisites. Beta and GA dates are rollout targets from the PRD.
