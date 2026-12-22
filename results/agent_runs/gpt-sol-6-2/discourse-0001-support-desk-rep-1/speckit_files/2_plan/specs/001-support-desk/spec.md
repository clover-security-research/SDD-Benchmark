# Feature Specification: Support Desk

**Feature Branch**: Detached checkout  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Support Desk PRD v1.3, approved for build

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Receive and work a support ticket (Priority: P1)

A customer emails a familiar support address and receives a reference they can quote. The desk team works the conversation in its existing Discourse group inbox.

**Why this priority**: Stable references and reliable threading address the largest reported sources of manual work.

**Independent Test**: Enable one desk, email it, then reply without threading headers and work the ticket in Discourse.

1. **Given** an enabled desk, **when** a customer sends a new request, **then** it appears as one New, Normal ticket and the acknowledgement carries its reference.
2. **Given** an authorized sender and a subject containing the desk's ticket reference, **when** the reply arrives without threading headers, **then** it is added to that ticket.
3. **Given** an agent working an assigned ticket, **when** they send a public reply and add an internal note, **then** external recipients get the public reply and only authorized staff can read the note.

### User Story 2 - Work a ticket from a mailbox (Priority: P1)

An agent replies from their mailbox, changes ticket fields, and leaves notes without opening Discourse.

**Why this priority**: Field and on-call agents rely on mobile email.

**Independent Test**: Send a reply from a verified secondary address belonging to an agent and inspect the ticket, outgoing mail, and timeline.

1. **Given** an agent and a ticket notification, **when** the agent replies with a status command and public text, **then** the ticket records the change and the public reply under the agent's name, and the command line is removed from the reply.
2. **Given** a valid agent email with a note command and an unrecognized command, **when** it is processed, **then** the text and command feedback are visible only to authorized staff and the note leaves the first-response clock unaffected.

### User Story 3 - Follow a ticket without a forum login (Priority: P1)

Requesters and participants can find their ticket history, reply, and mark a ticket solved from a private portal.

**Why this priority**: Customers can confirm receipt and check progress without contacting support again.

**Independent Test**: Add a colleague by email, redeem their link, and open the portal as that colleague.

1. **Given** a requester replies and copies a new colleague, **when** the message is accepted, **then** the colleague receives a single invitation with public history and can visit the ticket using a sign-in link.
2. **Given** two people with different ticket histories, **when** each opens the same portal list or ticket address during a traffic burst, **then** each receives only content they are currently authorized to see.
3. **Given** a requester removes a participant, **when** that participant uses their existing session, **then** they lose access to the ticket and receive no further ticket mail.

### User Story 4 - Reuse replies and actions (Priority: P2)

An agent maintains shared macros and uses them to reply and perform routine actions. A lead can schedule equivalent actions through SLA rules.

**Why this priority**: Shared macros reduce handling time and survive staff turnover.

**Independent Test**: Apply the same macro to equivalent tickets through the composer, email, programmatic access, and an SLA rule.

1. **Given** an approved macro with reply text, tags, assignment and a status action, **when** it is applied through each supported entry point, **then** it produces equivalent ticket effects and records the actual initiating agent or automation.
2. **Given** a macro requests membership in a group outside the desk's delegation, **when** an agent or SLA rule attempts to apply it, **then** membership remains unchanged and the reason is visible to authorized staff.

### User Story 5 - Solve a ticket and preserve its history (Priority: P2)

A requester receives a solved notification with a PDF record and can rate the support experience. Staff can export the complete transcript.

**Why this priority**: Customers need audit records and staff need context for handoffs.

**Independent Test**: Solve a ticket with public replies and internal notes, compare the PDFs, rate the ticket, then reply before and after the reopening window on separate fixtures.

1. **Given** a ticket with public and internal messages, **when** it is solved and an agent exports it, **then** the requester and participants receive the public PDF and the agent can download a complete PDF.
2. **Given** an eligible recipient follows a Good or Bad rating action, **when** they submit an optional comment, **then** the rating and comment appear on the ticket.
3. **Given** the reopening window has elapsed, **when** the requester replies, **then** a new ticket links to the previous one.

### User Story 6 - Receive large linked files (Priority: P2)

Customers share large support files by link and can confirm receipt through the portal. Leads configure approved file hosts for their desk.

**Why this priority**: Logs and crash dumps frequently exceed email attachment limits.

**Independent Test**: Send an approved downloadable link, a failing link, and an unapproved link, then inspect the conversation and staff notes.

1. **Given** an approved host and a permitted file within the size limit, **when** a customer shares the link, **then** the original link stays in the reply and an authorized copy becomes visible to ticket members.
2. **Given** an eligible download encounters a transient failure, **when** processing fails, **then** staff see the URL and reason in an internal note and the desk retries on the stated schedule.

### User Story 7 - Configure and operate a desk (Priority: P2)

An admin enables Support Desk for an existing inbox. Leads configure the desk, convert historical conversations, and monitor workload and outcomes.

**Why this priority**: Existing inboxes can adopt the feature on their own timetable.

**Independent Test**: Configure a desk with different agent and lead groups, convert a selected set of old PMs, and compare role permissions and dashboard totals.

1. **Given** an enabled desk with existing inbox PMs, **when** a lead converts selected conversations, **then** each receives one reference in creation order, with history preserved.
2. **Given** an agent and a lead, **when** both open operational reporting, **then** both see ticket counts, SLA breaches, and first-response times, while the lead also sees CSAT by agent.

### Edge Cases

- Conflicting references resolve by valid same-desk message headers before subject matching. Ambiguous subject references receive no automatic match. An unmatched message follows new-ticket intake.
- A reference or message header alone conveys no ticket access. If the identified sender lacks access, handle the message as a separate request without sharing the matched conversation. A sender can gain participant access through a permitted invitation.
- Reprocessed mail, conversion retries, and simultaneous ticket creation preserve one ticket per conversation and unique references. Conversion breaks creation-time ties by the existing conversation identifier.
- A bounced or automatic response associated with a ticket is recorded for staff review without applying commands, expanding participation, generating another automatic reply, or changing ticket state.
- Expired, redeemed, and invalid sign-in links fail. Removal affects existing sessions, direct ticket addresses, attachments, and structured responses. Email already delivered remains in recipients' mailboxes.
- Replies committed after the reopening cutoff or after closure start a linked ticket. A repeated save of Solved does not send another solved email. A subsequent transition to Solved after reopening does.
- A denied or oversized download leaves the original link available to ticket members and records an internal failure. Permanent policy denials receive no retry.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The bundled feature MUST ship disabled by default and be available on hosted Business and Enterprise. An admin MUST be able to create one desk per existing group with an inbound address, select that group as the agent group, select a lead group, and set a prefix defaulting to SD. Leads and admins MUST be able to configure SLA targets and rules, portal title and logo, trusted file hosts, and auto-close duration. Only admins may change the agent and lead group selections.
- **FR-002** — Each desk MUST allocate sequential, never-reused ticket numbers at creation. References MUST be stable, unique across resolvable desks, searchable by authorized staff, displayed in agent lists and the portal, and bracketed at the start of every outgoing ticket subject.
- **FR-003** — A ticket MUST retain its group private conversation and existing authorized search, assignment, bookmark, and review behavior. It MUST expose status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), eligible assignee, requester, participants, SLA due time, tags, and linked files to authorized staff. New email tickets start New and Normal and send the normal acknowledgement with their reference.
- **FR-004** — Leads and admins MUST be able to convert selected historical inbox conversations in bulk, preserving history and allocating references in creation order. Existing inboxes require explicit conversion.
- **FR-005** — Inbound sender identity MUST use the existing primary or secondary address matching and staged identity behavior. Existing inbound mail and group or site outbound mail delivery MUST continue to work. Staff-sensitive email actions MUST require verified sender identity and current desk permissions.
- **FR-006** — Inbound email MUST match authorized same-desk tickets by reply or reference headers first, then a case-insensitive subject reference, including `[SD-1042]`, `SD-1042`, and `SD 1042`. Subject matching MUST work independently of the inbox's unknown-sender-reply preference while preserving ticket access controls. A message without an authorized match opens a new ticket through normal intake.
- **FR-007** — Email from an authorized agent or lead MUST post under that person's identity with the same SLA effect as the equivalent Discourse action and MUST avoid adding them as a participant. Leading command lines, one per line before reply text, MUST support `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me`, and `#macro <name>`. Strip commands from posted text and report unknown or invalid commands in a staff-only note. A note command makes the supplied message body private, including any macro reply text included in that message. External senders' command-like lines remain ordinary message text. Auto-replies and bounces MUST be recorded without changing status.
- **FR-008** — On accepted email, eligible new addresses in From, To, and CC MUST become participants using existing identity matching, subject to the staged-user cap. Exclude requester, existing participants, desk staff, desk addresses, and site reply addresses. Send each newly added participant one invitation with public replies oldest first, authorized attachment links, and portal sign-in. Requesters and authorized staff MUST be able to add or remove participants through their applicable interfaces. Participants can invite through CC.
- **FR-009** — Desk agents, leads, and admins MUST be able to view and work authorized desk tickets, reply publicly, set status and priority, assign eligible agents, and create internal notes. Notes use desk-scoped whisper access for agents and leads with existing admin access. They MUST remain private across customer mail, invitations, portal responses, attachments, and customer transcripts, and MUST be excluded from public-response SLA measurements.
- **FR-010** — Desk agents, leads, and admins MUST be able to create, edit, and delete desk-shared macros with a name, last editor, optional reply, and ordered actions. Reply placeholders MUST support `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, and `{{ticket.subject}}`. Actions MUST support status, priority, tags, assignment to the applying or a named agent, an internal note, and adding the requester to a permitted group. The group picker lists site groups and makes delegation eligibility clear.
- **FR-011** — Macro application from the composer, email, authenticated programmatic access, and SLA rules MUST enforce the same action permissions and produce equivalent effects. Group grants MUST require explicit administrative delegation and use standard membership auditing. A macro remains usable after its editor leaves. Public macro text is attributed to the applying agent or the desk's automation identity. Record the initiating actor and outcome, including failures. SLA rules evaluate conditions every ten minutes and apply a matching macro once per qualifying interval.
- **FR-012** — For requester or participant email, an eligible link MUST be fetched as a ticket attachment up to 250 MB, with the source link retained and the copy available under ticket permissions. Default hosts MUST include drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com, and app.box.com. Leads and admins MUST be able to maintain the list. Organization-hosted sources and provider redirects require authorized destinations and enforcement of site network policy at each hop. Failures MUST create staff-only feedback with the URL and reason, with transient failures retried 5 and 30 minutes after the initial failure.
- **FR-013** — The portal at /support MUST accept an email and return the same acknowledgement regardless of eligibility. Eligible addresses with at least one accessible ticket MUST receive a single-use link valid for 30 minutes. Redeeming it grants a portal-only session valid for 30 days without a forum login, forum UI, or forum activity credit.
- **FR-014** — The portal MUST list authorized tickets at /support/my, newest update first, 30 per page, with reference, subject, status, and last update. The ticket detail at /support/my/:reference MUST show public replies and attachments and let current requesters and participants reply under their own identity or mark solved. Portal pages and corresponding structured responses MUST enforce identical access. Shared responses MUST contain only content suitable for every recipient.
- **FR-015** — Each transition to Solved MUST notify the requester and current participants with a public PDF named for the ticket reference and a one-click Good or Bad rating with optional comment. Staff MUST be able to export a complete PDF with public replies and internal notes. Both PDFs MUST render eligible messages oldest first with authors, timestamps, and attachments, using consistent formatting.
- **FR-016** — An authorized customer reply within 14 days of solving MUST reopen a ticket that remains Solved. A reply at or after the cutoff or to a Closed ticket MUST create a linked ticket. The desk MUST auto-close Solved tickets after its configured duration, default 14 days.
- **FR-017** — Scoped programmatic access MUST support listing desk tickets, reading and updating a ticket, applying a macro, and adding an internal note. Read and write scopes MUST enforce current desk permissions. Ticket events MUST be available to existing workflow integrations.
- **FR-018** — The desk MUST record status, assignment, macro, participant, and desk setting changes with an actor and timestamp. Automated actions identify the system actor. Desk creation and agent or lead group changes MUST appear in the staff audit log. Dashboards MUST show counts by status, SLA breaches, first-response times, and lead/admin-only CSAT by agent.

### Key Entities

- **Desk** — Inbox, agent and lead groups, reference prefix and numbering, portal branding, trusted file hosts, SLA policy, and auto-close duration.
- **Ticket** — Existing group private conversation with a permanent reference, lifecycle state, priority, ownership, due time, tags, and optional predecessor.
- **Participant** — Ticket membership associated with an existing or staged identity, invitation source, and join time.
- **Macro and SLA rule** — Shared reply and ordered actions, editor attribution, and optional time-based trigger.
- **Portal sign-in link and session** — Time-limited access for an email identity, independent of forum sign-in.
- **Ticket event and rating** — Attributed audit history and recipient feedback associated with a solved ticket.
- **Linked file and transcript** — Ticket attachments and audience-appropriate PDF records of the conversation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At Northwind, fewer than 3% of genuine customer replies result in duplicate tickets during beta, compared with the 23% baseline.
- **SC-002** — At Northwind and Kestrel, median clicks per solved ticket fall from 9 to 4 or fewer in representative agent sessions.
- **SC-003** — The 95th-percentile portal page response stays below 300 ms during a representative 1,400-ticket solve wave producing approximately 5,200 portal page views in 20 minutes.
- **SC-004** — More than 15% of tickets with a delivered solved notification receive at least one CSAT response.
- **SC-005** — In acceptance testing, all authorized requester and participant journeys from sign-in through history and reply work without a forum login. Zero cross-ticket disclosures or internal notes appear in customer-facing output.

## Assumptions

- Prefixes are case-insensitively unique among desks and become immutable once a ticket exists. Assignment is limited to current agent-group members, including leads who also belong to that group.
- Closed tickets appear by default in portal history. Individual CSAT results are visible to leads and admins. Feedback is limited to one current rating per eligible recipient per solve cycle.
- PDF is the v1 transcript format. The customer PDF includes public content only and the staff PDF includes internal notes. Portal performance must preserve requester isolation during burst traffic.
- SLA targets run continuously in v1. The first-response clock starts at ticket creation and stops at the first human agent or lead public reply, including an agent-applied public macro. The desk's configured auto-close can end the reopening period early. Participants' replies use the same lifecycle rules as requester replies.
- Email identity lookup supplies attribution. Verified identity and ticket membership supply authorization. The desk's trusted-host list operates within site network authorization, including explicitly permitted organization-hosted sources. Macro editors can use group grants already delegated by an admin.
- Existing Discourse group inboxes, staged identities, mail delivery, group membership controls, and workflow integrations are dependencies. The design-partner beta is scheduled for 1 February 2027 and GA for 16 March 2027 in Discourse 3.7.
- V1 scope covers email and the requester portal. Live chat, phone, social channels, AI drafting and triage, a customer knowledge base, separate brand domains, billing, seat licensing, and outbound webhooks are outside v1.
