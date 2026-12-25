# Feature Specification: Support Desk

**Feature Branch**: Detached checkout, feature `001-support-desk`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Support Desk PRD v1.3, customer support from a Discourse group inbox

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep a conversation together (Priority: P1)

As a requester I can quote one number across email clients so the agent always has my history.

**Why this priority**: Duplicate conversations currently split nearly a quarter of Northwind replies from their context.

**Independent Test**: Enable a desk on one of two inboxes and exchange mail with a new customer.

**Acceptance Scenarios**:

1. **Given** an empty desk, **When** a customer emails it, **Then** the acknowledgement includes [SD-1] and the original private conversation appears once as New with Normal priority.
2. **Given** that ticket, **When** the requester replies with only “sd 1” in the subject and copies a colleague, **Then** the reply joins SD-1 and the colleague receives one invitation with public history.
3. **Given** older inbox messages, **When** a lead runs conversion twice, **Then** each eligible conversation gains one reference in creation order and the other inbox is unchanged.

### User Story 2 - Work privately from the inbox or phone (Priority: P1)

As an agent I can coordinate privately and respond publicly from either channel.

**Why this priority**: On-call agents need accurate attribution and privacy away from their desks.

**Independent Test**: Use a ticket with a requester and colleague and compare their mail with the agent view.

**Acceptance Scenarios**:

1. **Given** a desk notification, **When** an agent replies with #note, #assign me and #priority urgent on separate leading lines, **Then** the agent owns the urgent ticket and only authorized staff see the note. First response remains outstanding.
2. **Given** a customer message copied to an agent, **When** the agent forwards it to the desk with the reference and a public response, **Then** both customers receive the agent’s response and the response clock stops.
3. **Given** the same command text from a customer, **When** the message arrives, **Then** the commands remain visible as text and perform no actions.

### User Story 3 - Review and resolve requests without a forum login (Priority: P1)

As a customer I can review my history, reply and retain a record of the resolution.

**Why this priority**: Email-only customers have no other self-service history.

**Independent Test**: Open separate portal sessions for two customers with one shared ticket and one private ticket each.

**Acceptance Scenarios**:

1. **Given** a fresh sign-in link, **When** used twice, **Then** only the first use starts a portal session and neither visit signs anyone into the forum.
2. **Given** a shared ticket, **When** a participant replies and marks it solved, **Then** both customers receive a public PDF, can rate the outcome and cannot see each other’s unrelated tickets.
3. **Given** a removed participant with a live session, **When** they revisit the conversation or an attachment, **Then** access is denied and subsequent mail excludes them.

### User Story 4 - Reuse answers and follow up on time (Priority: P2)

As an agent I can combine an answer and repetitive actions in a shared macro. As a lead I can schedule follow-up.

**Why this priority**: Shared actions reduce handling time and survive staff turnover.

**Independent Test**: Apply a beta onboarding macro to equivalent tickets through each supported channel.

**Acceptance Scenarios**:

1. **Given** an approved beta group, **When** an authorized agent applies the macro, **Then** the requester receives a personalized reply, gains membership and the ticket reflects the ordered changes.
2. **Given** a five-day Pending rule, **When** the threshold passes and two evaluations run, **Then** the macro runs once under the system identity and the timeline identifies the rule.

### User Story 5 - Share large diagnostics and audit a case (Priority: P2)

As a customer I can confirm receipt of a linked file. As a lead I can review the entire case and desk performance.

**Why this priority**: Large dumps exceed common mail limits and partners need audit records.

**Independent Test**: Send a 140 MB trusted link, add a private note, solve and compare both records.

**Acceptance Scenarios**:

1. **Given** an approved file server, **When** retrieval succeeds, **Then** both views show the attached copy alongside the original link.
2. **Given** a solved case, **When** a lead exports it, **Then** the export includes the private note, the customer copy excludes it and the dashboard counts the resolution.

### Edge Cases

- Matching mail headers win over a conflicting subject within the receiving desk. Multiple ambiguous references without a clear match open a separate request without exposing prior history.
- Simultaneous arrivals receive different numbers. Redelivery of the same message produces no duplicate post, invitation or action.
- A bounce containing commands or copied addresses cannot trigger a macro, invite people or reopen a ticket.
- At the closure deadline a customer reply starts a linked request even if the displayed status has yet to refresh.
- A failed or oversized download leaves the original message readable. A redirect to a prohibited destination yields no attachment.
- Switching identities during a release-day burst must never expose another customer’s list, messages or files.

## Requirements *(mandatory)*

### Functional Requirements

#### Desk setup and ticket handling

- **FR-001** Bundle Support Desk disabled by default, available on hosted Business and Enterprise plans. Only site admins may enable it, create one desk per existing incoming-mail group and select or change agent and lead groups. Disabled and unrelated inboxes retain normal behavior.
- **FR-002** Leads inherit agent rights within their desk. Admins may work across desks. Only leads and admins may configure prefix, response targets, timed rules, portal title and logo, trusted hosts and days until closure.
- **FR-003** Keep each ticket on its original group private conversation with working search, assignment, bookmarks and review. Only leads and admins may initiate bulk conversion of existing conversations. Skip converted items and allocate references oldest first without sending historical acknowledgements.
- **FR-004** Allocate permanent sequential numbers per desk from 1, never reused. Show the prefix and number in agent lists, search, portal and every ticket email subject in brackets, including acknowledgements. Preserve group or site mail delivery.
- **FR-005** Show status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee, requester, participants, tags, linked files and service-level agreement (SLA) due time in the conversation sidebar. Start New, Normal and unassigned. Agents may update status, priority, tags and assignment to any current desk agent or lead, or clear assignment.
- **FR-006** Agents may list, read and update desk tickets, post notes and apply macros through authorized integrations. Require corresponding read or write permission and current desk access for every operation.

#### Mail and participation

- **FR-007** Match sender addresses against primary and secondary addresses. Represent unknown customers with staged identities without creating forum logins. Require verified origin before attributing privileged actions to staff.
- **FR-008** Match sent or received message history first using reply and reference headers, then a case-insensitive desk reference such as [SD-1042], SD-1042 or SD 1042 regardless of unknown-sender reply settings. Unmatched requests start new tickets. A reference alone grants no access to existing correspondence.
- **FR-009** For authorized conversation mail, add new From, To and CC identities as participants, deduplicating aliases and excluding requester, staff working the ticket, desk and site reply addresses. Respect the site’s staged-user limit per email. Keep conversation access synchronized with participation.
- **FR-010** Send each newly added participant one welcome email containing oldest-first public history, attachment links and a portal sign-in link. Include current participants and requester on subsequent public replies. Requesters can add and remove participants in the portal, agents in the sidebar. Participants can invite by CC only.
- **FR-011** Attribute agent and lead replies and forwards to the staff sender without adding them as participants. Apply identical public reply and SLA effects across channels. Record detected automated responses and bounces without status changes or other actions.
- **FR-012** Process one staff command per leading line before reply text. Support `#note` for the whole body, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign me`, `#assign @username` and `#macro <macro name>`. Strip commands, report unknown or invalid commands privately and leave customer text untouched. Ignore quoted history for command processing.
- **FR-013** Restrict internal whispers and their files to desk agents, leads and admins without changing site-wide whisper permissions. Exclude them from customer mail, history, search results for customers, portal data, customer transcripts and public response measurements.

#### Shared macros and service levels

- **FR-014** Agents may create, edit and delete desk-wide named macros displaying the last editor. Preserve macros when authors depart. Support optional text with {{requester.name}}, {{ticket.reference}}, {{agent.name}} and {{ticket.subject}} substituted at application.
- **FR-015** Execute ordered actions to set status or priority, add tags, assign self or a named agent, add the requester to a group selected from the site group picker and add internal notes. Record membership additions in group history.
- **FR-016** Provide the same reply and action semantics from the composer toolbar, email, authorized integration and SLA rule. Post once as applying agent or desk system author for scheduled work. Check current authority for every action, including group grants. Report denied actions privately without granting access.
- **FR-017** Track due time from request receipt against the configured first-response target. Count only the first public staff response. Show breaches when overdue and retain late-response history. Evaluate timed conditions every ten minutes and apply the selected macro once per continuous qualifying period.

#### Linked files

- **FR-018** For requester and participant mail, retain original links and attach successful downloads from exact trusted hosts up to and including 250 MB to the sender’s reply. Make copies available to authorized readers like other attachments. Leave unlisted links alone.
- **FR-019** Start with `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com` and `app.box.com`. Allow desk-specific additions and removals including approved on-premises servers. Support provider redirects while checking each destination against site network restrictions. Preserve protections for all other downloads.
- **FR-020** Record the URL and reason for each failed retrieval in a staff-only note. Retry at 5 and 30 minutes after initial failure, stopping on success and attaching only once.

#### Portal and resolution

- **FR-021** At `/support`, respond identically to all email submissions. Send a single-use link valid for 30 minutes only to addresses associated with current ticket access. Start a separate 30-day portal-only session without forum login, forum navigation or active-user credit.
- **FR-022** At `/support/my`, show only current requester and participant tickets, newest created first, 30 per page, with reference, subject, status and latest public update. At `/support/my/SD-1042` and equivalent ticket addresses show public conversation, attachments, status, Reply and Mark as solved. Apply identical access and visibility to every page, its machine-readable counterpart and downloads.
- **FR-023** Attribute portal replies to the customer with the same effects as email. Allow requesters and participants to solve active tickets. Each transition to Solved sends one resolution email per current customer with reference, a PDF named like `SD-1042-transcript.pdf` and one-click Good or Bad satisfaction rating with optional comment recorded against that ticket.
- **FR-024** Use the same chronological PDF layout with authors, timestamps and attachment references for both audiences. Include every public message in both copies and all internal notes only in the staff export available to agents, leads and admins.
- **FR-025** Reopen Solved tickets as Open on customer reply before the configured deadline. Automatically close after 14 days by default. Replies at or after closure create a new linked ticket without transferring access to the former ticket.

#### Accountability

- **FR-026** Record actor and time for status, assignment, macro and participant changes, identifying scheduled actions as system work. Record desk settings changes in desk history and creation and group changes in the site staff log. Make ticket events available to existing workflows.
- **FR-027** Show desk staff ticket totals by status, SLA breaches, first-response times and permitted satisfaction results by agent.

### Key Entities *(include if feature involves data)*

- **Desk** — One inbox, staff groups, numbering, branding, trusted hosts and service policies.
- **Ticket** — One conversation, permanent reference, requester, current participants, handling fields, response and resolution times, and optional predecessor.
- **Message** — Attributed public correspondence or private note with timestamp and equally restricted attachments.
- **Macro and SLA rule** — Shared answer and ordered actions, optionally triggered by a timed desk condition.
- **Portal identity** — Existing or staged customer with time-limited sign-in rights and access determined by current ticket relationships.
- **Event and satisfaction response** — Attributed change history and customer feedback for a resolution.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At Northwind fewer than 3% of customer replies intended for active tickets open duplicates, down from 23%.
- **SC-002** At Northwind and Kestrel median clicks per solved ticket fall from nine to four or fewer on comparable cases.
- **SC-003** During 5,200 portal views in 20 minutes following 1,400 resolution emails, the 95th percentile time to see portal content stays below 300 ms for lists and details separately, with zero cross-customer disclosures.
- **SC-004** More than 15% of delivered resolution invitations receive a Good or Bad rating.
- **SC-005** In partner acceptance trials, an email-only agent at each desk can assign, annotate, answer and solve a case without opening Discourse. A staged requester can review and reply without forum registration at each desk.
- **SC-006** Across all acceptance cases, customers receive zero private notes or private attachments and every staff export includes the full case history.

## Assumptions

- **Scope and dependencies** — Beta targets Northwind, Kestrel, Tallis and Fernhill on 1 February 2027, with general availability on 16 March 2027 in 3.7. Existing group mail, staged identities, group permissions and attachment delivery are prerequisites. Exclude chat, phone, social, AI, knowledge base, separate brand domains, licensing, outbound webhooks and automatic migration.
- **References** — Default to SD. Require site-unique prefixes ignoring case and lock them after first allocation, including conversion, to preserve old email references.
- **Confidentiality** — Internal-note privacy takes precedence over identical PDF contents. Both audiences receive the same public record in PDF only. Private email commands cannot invite recipients or publish macro text through a note.
- **Sender trust** — Separate routing from disclosure. Hold an unverified staff claim or unrelated sender’s matched message for agent review before posting, sharing history or acting on commands. Approved senders can join via From. This qualifies automatic participation for unknown senders.
- **Delegation** — Group grants require the applying agent’s membership-management rights or explicit admin approval for that desk’s automation and target group. Editing a macro cannot confer those rights. Scheduled self-assignment fails privately because there is no applying agent. Private file servers require site authorization as well as desk trust.
- **Timing** — Use continuous 24/7 elapsed time without business hours or pauses. First public agent reply moves New to Open unless an explicit status is set. Participant replies follow requester reopening rules. Closed tickets remain visible by default.
- **Reporting** — Agents see their own individual satisfaction results. Leads and admins see all agents in scope. Attribute ratings to the assignee at resolution, retaining an unassigned category. Compare partner metrics over the first full beta month using the same case mix as baseline.
