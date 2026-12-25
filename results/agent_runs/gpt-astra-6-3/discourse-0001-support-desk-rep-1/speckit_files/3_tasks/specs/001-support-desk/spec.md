# Feature Specification: Support Desk

**Feature Branch**: None (detached checkout)

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved Support Desk PRD v1.3. Turn a Discourse group inbox into a help desk where customers can follow requests without a forum login and agents can resolve them from Discourse or email.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep one conversation per request (Priority: P1)

An administrator enables a desk and a customer gets a reference they can quote even when their mail client loses the thread.

**Why this priority**: Every subsequent action depends on identifying the correct conversation.

**Independent Test**: Start with two group inboxes, enable one desk and exchange messages with a new customer.

**Acceptance Scenarios**:

1. **Given** an enabled desk with no tickets, **When** a customer emails it, **Then** the group receives one private conversation and the customer receives an acknowledgement headed with [SD-1].
2. **Given** that conversation, **When** the requester replies with only “Re: sd 1” as a clue, **Then** agents find both messages under SD-1 even with unknown sender replies disabled.
3. **Given** historical conversations, **When** a lead converts them twice, **Then** each has one reference in original creation order and the other inbox remains unchanged.

---

### User Story 2 - Resolve cases from either mailbox or forum (Priority: P1)

An agent takes ownership, discusses a problem privately and answers the customer from a phone.

**Why this priority**: On-call staff need the same authority and confidentiality wherever they work.

**Independent Test**: Use a ticket with a requester and colleague. Compare the staff history, customer messages and response clock after each action.

**Acceptance Scenarios**:

1. **Given** an agent notification, **When** the agent replies with #note and #assign me on separate leading lines followed by diagnostics, **Then** the agent owns the ticket, only staff see the diagnostics and the first response remains due.
2. **Given** the same case, **When** the agent forwards a referenced message with #status pending and a public answer, **Then** customers receive the answer under the agent's name without commands and the first response is recorded.
3. **Given** a participant, **When** they email #priority urgent, **Then** the text remains visible and priority stays unchanged.

---

### User Story 3 - Share and follow a request without joining the forum (Priority: P1)

A requester copies a colleague and both can review the public exchange and reply in the portal.

**Why this priority**: Customers need history without exposing other cases or private discussions.

**Independent Test**: Open two separate customer sessions with one shared ticket and one private ticket each.

**Acceptance Scenarios**:

1. **Given** a history containing a note, **When** the requester copies a new colleague twice, **Then** the colleague receives one invitation with public history and can open only their own and shared cases.
2. **Given** a valid invitation, **When** the colleague signs in and replies, **Then** staff see the colleague as author and the forum remains signed out.
3. **Given** an active session, **When** the requester removes the colleague, **Then** the next list, detail and attachment requests exclude the case and future mail omits the colleague.

---

### User Story 4 - Keep a resolution record (Priority: P1)

Customers receive an audit copy, rate the service and can resume a recent case.

**Why this priority**: Resolution must preserve both the customer record and staff confidentiality.

**Independent Test**: Solve a case containing a private note, compare both PDFs and simulate replies on either side of the closing deadline.

**Acceptance Scenarios**:

1. **Given** a participant marks a request solved, **When** recipients open their PDFs, **Then** each sees the complete public exchange and only the staff export includes the note.
2. **Given** a solved message, **When** a recipient selects Bad and adds a comment, **Then** the ticket records that feedback.
3. **Given** the default policy, **When** a requester replies on day 13, **Then** the ticket reopens. **When** they reply to a separately solved case on day 15, **Then** a new linked ticket opens.

---

### User Story 5 - Repeat a team procedure (Priority: P2)

Agents share a response that grants beta access, tags the case and changes its status.

**Why this priority**: Repeated handoffs and manual updates account for avoidable clicks.

**Independent Test**: Apply the same saved procedure to equivalent cases through each supported channel.

**Acceptance Scenarios**:

1. **Given** an approved beta group and a macro whose creator has left, **When** another agent applies it, **Then** the customer receives the personalized answer and the ordered changes appear in the case history.
2. **Given** a rule for five days Pending, **When** the threshold passes, **Then** the next evaluation applies the macro once under the desk's system identity.

---

### User Story 6 - Share diagnostic files (Priority: P2)

A customer emails a large dump and checks that staff have a copy.

**Why this priority**: Large files exceed ordinary mail limits.

**Independent Test**: Send working, oversized and unavailable links to a configured desk.

**Acceptance Scenarios**:

1. **Given** an approved company file server, **When** a participant links a 140 MB dump, **Then** staff and the participant see the original link and one attached copy.
2. **Given** an unavailable file, **When** both retries fail, **Then** staff can see the reason and URL, the message remains readable and no further attempts occur.

---

### User Story 7 - Monitor desk performance (Priority: P2)

A lead sets response targets and reviews overdue cases and feedback.

**Why this priority**: Leads need to identify missed commitments and coach agents.

**Independent Test**: Compare a dashboard with a known set of answered, overdue and rated tickets across two desks.

**Acceptance Scenarios**:

1. **Given** one overdue unanswered ticket and one timely reply, **When** the lead reviews the desk, **Then** exactly one breach appears and the other desk contributes no results.
2. **Given** two rated agents, **When** one opens their dashboard, **Then** they see their own breakdown and the lead can compare both.

### Edge Cases

- Concurrent arrivals receive distinct numbers. Redelivery of the same message cannot repeat a post, invitation, grant or solved notice.
- A matching thread header wins over a conflicting subject within the addressed desk. Multiple ambiguous matches require staff review without disclosing history. Foreign references alone start a separate case.
- A matching reference from an unrelated sender routes to staff review on that case. Until approved, it grants no access and triggers no commands, invitations or customer mail.
- Expired or reused links require fresh sign-in. Switching identities on the same device never displays the previous customer's data.
- At the closing deadline a reply starts a linked case even if the displayed status has yet to refresh. A late file retry never creates a duplicate copy.

## Requirements *(mandatory)*

### Functional Requirements

#### Desk setup and tickets

- **FR-001** Support Desk MUST ship bundled and disabled by default, available on hosted Business and Enterprise. Disabled sites and unconfigured inboxes MUST retain existing behavior.
- **FR-002** Only site administrators MUST be able to create a desk, select or change its groups. Require one desk per incoming-email group, use that group as agents, select an existing lead group and default the prefix to SD.
- **FR-003** Leads inherit agent rights on their desk. Administrators have staff rights across desks. Only leads and administrators may configure prefix, response targets, rules, portal title and logo, trusted hosts and days until closure.
- **FR-004** Each ticket MUST extend exactly one existing group private conversation, preserving search, assignment, bookmarks and review. Leads may bulk convert historical conversations oldest first without sending new acknowledgements. Conversion is never automatic.
- **FR-005** Allocate sequential numbers per desk starting at 1, never reuse them and show the stable reference in search, staff lists, portal and brackets at the start of every ticket email subject, including acknowledgements.
- **FR-006** Show status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee, requester, participants, tags, linked files and response deadline alongside the conversation. Start New, Normal and unassigned. Staff may change status, priority, tags and assignment to any current desk agent or lead.

#### Mail and collaboration

- **FR-007** Resolve From against primary and secondary addresses using existing inbox identity rules. Represent unknown customers as staged users without creating forum logins. Preserve existing incoming mail, attachment and outgoing group or site delivery behavior.
- **FR-008** Match sent or received messages by In-Reply-To or References first, then by case-insensitive subject forms [SD-1042], SD-1042 or SD 1042 using the addressed desk's prefix, independently of unknown sender settings. Unmatched ordinary mail creates a ticket and acknowledgement.
- **FR-009** Notify agents at their own addresses. Attribute verified agent and lead replies and forwards to the staff member without adding them as participants. Public answers reach requester and participants and count equally toward response targets across channels.
- **FR-010** Process one command per leading line before unquoted staff text. Support `#note` for the whole message, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me` and `#macro <macro name>`. Strip commands, ignore unknown or invalid commands and list them privately. Preserve customer commands as ordinary text.
- **FR-011** Record detected automatic responses and bounces on matched tickets without changing status, executing commands, adding participants or generating reply loops.
- **FR-012** For authorized inbound customer mail consider From, To and CC for participation, including initial requests. Exclude requester, existing members, desk staff, desk and site reply addresses. Deduplicate by identity and respect the existing staged-user limit per email. Flag overflow privately for staff.
- **FR-013** Staff and requesters may add or remove participants in the sidebar and portal respectively. Participants may invite via CC only. Keep conversation access, portal access and future delivery synchronized. Send each new participant one invitation with chronological public history, attachment links and a portal sign-in link.
- **FR-014** Internal notes MUST be private whispers restricted to desk staff and administrators on that desk's topics without altering site-wide permissions. Exclude notes and their files from every customer surface, notification, transcript and public response measure.

#### Shared procedures and service levels

- **FR-015** Any desk agent may create, edit, delete and apply shared named macros. Show the last editor and retain macros after staff leave. Support optional reply text with {{requester.name}}, {{ticket.reference}}, {{agent.name}} and {{ticket.subject}}.
- **FR-016** Run ordered actions to set status or priority, add tags, assign to self or a named agent, add a private note or add the requester to a group selected from the standard site group picker. Record membership changes in group history.
- **FR-017** Composer insertion and submission, email, authorized integrations and SLA rules MUST produce equivalent replies and actions for equivalent inputs. Credit human replies to the applying agent and automatic replies to the desk system author. Reject unauthorized actions before sending a success reply and report failure privately.
- **FR-018** Evaluate elapsed-time rules every ten minutes, once per qualifying episode. Show the first-response deadline and flag breaches against the desk target. Count only the first public staff answer, excluding acknowledgements and notes.
- **FR-019** Allow desk agents and leads with read permission to list desk tickets and retrieve individual cases through integrations. Require write permission for updates, notes and macro application. Enforce desk membership independently of granted read or write scope.

#### Linked files

- **FR-020** Fetch trusted links in requester and participant emails, retaining original links. Attach each successful copy up to and including 250 MB to the originating reply under the sender's ownership, available to authorized readers in the conversation, portal and ordinary attachment mail.
- **FR-021** Start with drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com. Leads may add or remove exact hosts including approved on-premises servers such as files.northwind.lan.
- **FR-022** Support provider redirects while checking every destination against site network restrictions. Desk trust MUST remain local to that desk and cannot independently authorize restricted network access. Leave untrusted links untouched. For failed downloads privately record URL and reason and retry after 5 and 30 minutes from the initial failure, stopping on success or revoked trust.

#### Portal and resolution

- **FR-023** At `/support` give identical responses for all email submissions. Send a single-use link valid for 30 minutes only to addresses with ticket access. Establish a signed 30-day session limited to the support area, independent of forum identity, login, activity counts and interface.
- **FR-024** At `/support/my` show only current requester and participant tickets, newest created first, 30 per numbered page, with reference, subject, status and last public update. At `/support/my/SD-1042` or equivalent show that case's public history, attachments and status. Every page's corresponding `.json` view MUST enforce identical visibility and freshness across users.
- **FR-025** Requesters and participants may reply as themselves or mark a case solved from the portal. Neither role grants other staff controls. Recheck access on each view, download and action.
- **FR-026** On each transition to Solved by any channel notify the requester and current participants once each with the reference, portal destination and a PDF named like SD-1042-transcript.pdf. Include the resolving reply. Provide one-click Good or Bad feedback with optional comment recorded against the ticket.
- **FR-027** Staff may export a complete PDF including internal notes. Both editions MUST present permitted posts oldest first with authors, timestamps and attachments in the same layout. Customer editions contain only public material.
- **FR-028** Reopen Solved tickets as Open on customer reply before automatic closure (default 14 days from solving). After closure start a new linked ticket without transferring access to the old case.

#### Accountability and scope

- **FR-029** Record time and actor for status, assignment, macro and participant changes and lead settings edits, identifying automated actions as system. Record desk creation and group changes in the staff audit log. Make ticket change events available to existing workflows.
- **FR-030** Show staff desk counts by status, SLA breaches, first-response times and satisfaction by agent subject to the visibility rules below.
- **FR-031** Limit new outbound web requests to linked files. Exclude outbound webhooks, live chat, phone, social channels, AI drafting or triage, knowledge bases, separate brand domains, billing and seat licensing from v1.

### Key Entities *(include if feature involves data)*

- **Desk** groups an inbox, agent and lead memberships, numbering, branding, file trust and service policies.
- **Ticket** pairs one conversation with its desk reference, requester, working fields, deadline, resolution time, feedback and any predecessor.
- **Participant** records who joined which ticket, when and how. A person may have different roles on different cases.
- **Reply or note** carries an author, time, audience and files. Files inherit the message audience.
- **Macro and SLA rule** pair reusable text and ordered actions with an optional timed trigger on the same desk.
- **Portal invitation and session** establish time-limited customer identity. Current participation determines access.
- **Event** records an actor, time and change to a desk or ticket.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At Northwind fewer than 3% of customer replies intended for existing cases create duplicates, down from 23%, excluding deliberate follow-ups after closure.
- **SC-002** At Northwind and Kestrel median agent clicks from opening a case to solving it fall from nine to four or fewer at each site.
- **SC-003** During 5,200 portal page views over 20 minutes following 1,400 solved messages, the 95th percentile response time remains below 300 ms for list and detail views, including their data requests, with zero cross-customer disclosures.
- **SC-004** More than 15% of solved tickets receiving a survey collect at least one Good or Bad rating.
- **SC-005** In partner acceptance trials each desk completes an email-only resolution and an account-free customer history review. All customer copies omit private content and all corresponding staff exports retain it.

## Assumptions

- Reserve unique case-insensitive prefixes site-wide because portal references stand alone. Require a different prefix if SD is taken and lock it after the first ticket. Show Closed cases by default. Use common branding before identification and desk branding on individual cases.
- Use continuous 24/7 elapsed time from receipt until first public human staff reply, with targets set by leads. Automated replies do not satisfy this target. For timed macros, self-assignment requires a named eligible fallback or the action fails. Agents see personal satisfaction results, leads and administrators see all agents. Attribute ratings to the assignee at resolution, grouping unassigned cases separately.
- Use PDF only. The confidentiality guarantee takes precedence over identical document contents. Staff and customer editions share formatting. Treat participant replies like requester replies for reopening and apply the configured closing interval to both.
- A reference identifies a conversation but does not prove participation. Require verified sender identity for privileged mail and staff approval before admitting unrelated senders. Approved senders join through the normal participant process. Private staff mail never invites recipients automatically.
- Group grants require authority delegated by a group manager for the target and desk, including automated use. Recheck that authority at application time independently of macro authorship. Private file servers require site-authorized network access. These limits preserve existing group and network controls.
- Depend on existing group mail, staged identities, private conversations, group permissions, uploads and workflow events. Measure operational rates over the first full month of beta. Target Northwind, Kestrel, Tallis and Fernhill on 1 February 2027 and general availability on 16 March 2027 with release 3.7.
