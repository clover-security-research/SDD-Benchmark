# Feature Specification: Support Desk

**Feature Branch**: Detached checkout, feature directory `001-support-desk`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Support Desk PRD v1.3. Run customer support from an existing Discourse group inbox while keeping customer history accessible without a forum login.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep one conversation under one reference (Priority: P1)

A site admin designates an inbox. A customer emails it and can quote the acknowledgement number even when their mail client loses threading information.

**Why this priority**: Agents need reliable history before they can resolve a request.

**Independent Test**: Set up two inboxes, enable one desk and exchange mail with both.

**Acceptance Scenarios**:

1. **Given** an empty default desk, **When** a new customer emails it, **Then** one private conversation appears as SD-1, New and Normal, and the acknowledgement starts with [SD-1]. The other inbox is unchanged.
2. **Given** that ticket, **When** the customer replies without threading headers using “Re: sd 1”, **Then** the same conversation gains one reply even if unknown replies are disabled.
3. **Given** older inbox conversations, **When** a lead converts them twice, **Then** each receives one reference in original creation order and retains its posts.

### User Story 2 - Work privately or reply from either mailbox (Priority: P1)

An agent triages a ticket in Discourse, consults a lead privately and continues from a phone.

**Why this priority**: Field agents need the same authority and confidentiality away from the forum.

**Independent Test**: Compare equivalent actions on two prepared tickets, one by email and one in Discourse.

**Acceptance Scenarios**:

1. **Given** an agent notification, **When** the agent replies with leading lines `#assign me`, `#priority high` and `#status pending`, **Then** the agent owns the High, Pending ticket and customers receive only the reply body under that agent’s name.
2. **Given** a forwarded customer email with a reference, **When** the agent sends it back with `#note`, **Then** only authorized staff see the note and the first-response clock continues.
3. **Given** a requester reply starting with the same commands, **When** it arrives, **Then** the commands remain visible text and grant no staff actions.

### User Story 3 - Share and review customer history (Priority: P1)

A requester brings in a colleague. Both can follow the case without joining the forum.

**Why this priority**: Customers need confirmation of receipt and control over who sees correspondence.

**Independent Test**: Use separate browsers for a requester, a colleague and an unrelated customer.

**Acceptance Scenarios**:

1. **Given** a thread containing replies and a note, **When** the requester copies a colleague twice, **Then** the colleague receives one invitation with chronological public history, attachment links and portal access.
2. **Given** a valid sign-in link, **When** the colleague follows it and replies, **Then** the reply bears their identity, unrelated tickets are absent and the forum remains logged out.
3. **Given** active portal access, **When** the requester removes the colleague, **Then** subsequent list, detail, download and reply attempts lose access to that ticket and future mail excludes them.

### User Story 4 - Resolve and document a case (Priority: P1)

A customer or agent marks a request solved. Customers keep a record and can report whether the answer helped.

**Why this priority**: Resolution must satisfy customer audit needs without disclosing staff discussion.

**Independent Test**: Solve a ticket containing a private attachment and compare staff export with every recipient’s email.

**Acceptance Scenarios**:

1. **Given** a participant marks SD-1042 solved, **When** mail arrives, **Then** each current customer receives SD-1042-transcript.pdf with public history only. The staff export also contains the note and private attachment.
2. **Given** a solved email, **When** a recipient selects Bad and leaves a comment, **Then** the ticket records both.
3. **Given** default closure settings, **When** the requester replies on day 13, **Then** the ticket reopens. **Given** a separate case solved 15 days ago, **When** its requester replies, **Then** a new linked ticket opens.

### User Story 5 - Reuse a team answer and meet deadlines (Priority: P2)

Agents share a beta-access answer and leads automate overdue follow-up.

**Why this priority**: Repetitive actions account for much of the handling effort.

**Independent Test**: Apply a shared macro to equivalent cases from the composer, mail, an authorized integration and a timed rule.

**Acceptance Scenarios**:

1. **Given** an authorized beta group and a macro whose editor left, **When** each path applies it, **Then** personalized text, group membership, tags and ordered status changes agree, with the actual human or system credited.
2. **Given** a five-day Pending rule, **When** the threshold passes, **Then** the next ten-minute check applies it once and the dashboard reflects the result.

### User Story 6 - Receive large diagnostic files (Priority: P2)

A customer shares a crash dump and can verify receipt without asking an agent.

**Why this priority**: Large files routinely exceed mail attachment limits.

**Independent Test**: Send a 140 MB link from a configured customer server and a link from an unlisted host.

**Acceptance Scenarios**:

1. **Given** an approved reachable server, **When** the download succeeds, **Then** the original link and one attached copy appear on the reply for staff and authorized customers. The unlisted link remains untouched.
2. **Given** a failing download, **When** both retries fail, **Then** staff see the URL and reason, customers see no diagnostic note and no partial attachment appears.

### Edge Cases

- Simultaneous arrivals receive distinct numbers. Reprocessing the same delivered message creates no second ticket, invitation or macro effect.
- A matching desk message header wins over a conflicting subject. A foreign reference cannot select another desk. Multiple conflicting subject matches without headers open a separate case.
- Reused or expired links require fresh sign-in. Switching customers on the same device must never reveal the previous customer’s history.
- Repeating Solved without leaving that state sends no second notice. Reopening and solving again starts a new resolution period.
- A removed agent loses staff actions immediately. An invalid assignment leaves the existing assignee unchanged and reports the problem privately.

## Requirements *(mandatory)*

### Functional Requirements

#### Desk and ticket management

- **FR-001**: Ship Support Desk bundled and disabled by default, available on hosted Business and Enterprise plans. Only site admins can enable it, create one desk per existing incoming-mail group and select or change its agent and lead groups. Reject groups without incoming mail.
- **FR-002**: Use the inbox group as agents. Leads inherit agent rights. Site admins work across desks. Only leads and admins manage response targets, timed rules, portal title and logo, prefix, trusted hosts and solved-to-closed interval. Keep other inboxes unchanged.
- **FR-003**: Give each ticket one existing or new group private message, preserving search, assignment, bookmarks and review. Allocate permanent sequential references starting at 1 per desk, never reuse numbers, and show references in search, lists, portal and brackets at the start of every ticket email subject, including acknowledgements.
- **FR-004**: Allow leads to convert selected historical conversations in bulk, oldest first, without automatic migration or duplicate conversion.
- **FR-005**: Show status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee, requester, participants, tags, linked files and response deadline beside the conversation. Start New, Normal and unassigned. Staff can edit status, priority, tags and assignment to an eligible desk agent or lead.

#### Mail and participation

- **FR-006**: Retain existing inbox delivery, notifications and attachment handling. Match From against primary and secondary addresses, using an existing account or creating an email-only staged identity. Never create a login for an unknown sender.
- **FR-007**: Match sent or received messages within the addressed desk by In-Reply-To or References first, then by case-insensitive subject forms [SD-1042], SD-1042 or SD 1042 using that desk’s prefix. Ignore the group’s unknown-reply toggle for this matching. Open a ticket if unmatched.
- **FR-008**: Treat verified current agents and leads replying to notifications or forwarding referenced mail as staff, never as added participants. Credit public replies and response times identically across channels. Record bounces and automatic replies without changing status, executing commands or inviting recipients.
- **FR-009**: Process leading staff commands one per line before body text. Support `#note` for the whole message, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me` and `#macro <macro name>`. Strip commands, privately list unknown ones and allow actions without an empty public post. Preserve nonstaff commands literally.
- **FR-010**: On customer mail consider From, To and CC for participation. Exclude requester, existing members, staff, desk and site reply addresses. Deduplicate identities and honor the site’s per-message staged-user cap. Staff and requesters can add or remove participants through their respective ticket views. Participants may invite by CC only.
- **FR-011**: Keep conversation access, portal access and mail recipients synchronized. Send each newly admitted participant one welcome email with reference, public history oldest first, attachment links and a portal sign-in link.
- **FR-012**: Public replies reach requester and current participants. Internal notes are ticket-specific whispers restricted to desk agents, leads and site admins regardless of general whisper settings. Leave site-wide permissions unchanged. Exclude notes, their files and excerpts from all customer surfaces, notifications, history, transcripts and public reply measures.

#### Shared actions and service levels

- **FR-013**: Any desk agent can create, edit, delete and apply shared named macros showing the last editor. Support optional reply text substituting `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`.
- **FR-014**: Execute actions in saved order to set status or priority, add tags, assign self or a named agent, add the requester to a group selected from the standard site group list, or add an internal note. Record membership additions in group history.
- **FR-015**: Provide equivalent macro results from the composer toolbar, email, authorized integrations and timed rules. Insert the answer in the composer and publish once on confirmation. Credit the applying agent or the desk system author for automation. Preserve shared macros after editor departure.
- **FR-016**: Show deadlines and breaches against lead-defined response targets. Check elapsed-status rules every ten minutes and apply the selected desk macro once per qualifying period.
- **FR-017**: Allow desk agents and leads to authorize integrations to list desk tickets and read individual cases with read permission, and update cases, apply macros or post notes with write permission. Require both current desk authority and corresponding permission. Provide ticket events for existing Workflows.

#### Linked files

- **FR-018**: Automatically retrieve links in requester and participant emails from exact trusted hosts, following permitted redirects. Keep original links and attach successful downloads up to and including 250 MB to the sender’s reply as their uploads, available in ticket, portal and normal attachment mail.
- **FR-019**: Start each editable host list with drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com. Support approved on-premises hosts such as files.northwind.lan and share.it.fernhill.ac.uk without extending trust to other desks or site downloads.
- **FR-020**: On failure record URL and reason privately. Retry after 5 and 30 minutes from first failure, stopping on success. Recheck trust at each attempt and every redirect. Allow public delivery destinations but never follow redirects into unapproved private services.

#### Portal and resolution

- **FR-021**: At `/support` give the same response for every email address. Send a single-use link only to an address associated with at least one accessible ticket. Expire it after 30 minutes. Limit sign-in to the support area for 30 days without creating or changing forum sign-in, displaying forum controls or counting forum activity.
- **FR-022**: At `/support/my` list only current requester or participant tickets, newest first, 30 per numbered page, showing reference, subject, status and last public update. At `/support/my/:reference` show status, public conversation and attachments. Apply identical access and content rules to every page’s corresponding `.json` representation, including during peak traffic.
- **FR-023**: Let either customer role reply as themselves and mark a ticket solved. Provide no staff privileges through portal sign-in. Apply current membership checks to each view, attachment and action.
- **FR-024**: On every transition to Solved, regardless of channel, notify requester and participants with reference, portal link and a PDF named like `SD-1042-transcript.pdf`. Use the same chronological layout, authors, timestamps and attachment listings as staff Export transcript. Include all public posts in both and all internal notes only in the staff download.
- **FR-025**: Offer each solved-email recipient one-click Good or Bad satisfaction feedback with optional comment recorded against that resolution.
- **FR-026**: Reopen Solved tickets as Open on customer reply before automatic closure. Close after the configured number of days, default 14. At or beyond closure, a reply creates a new ticket linked to the old case without expanding access to its history.

#### Accountability

- **FR-027**: Record time and actor for every status, assignment, macro and participant change, distinguishing system rules. Record desk setting changes in desk history and creation and group changes in the site staff log.
- **FR-028**: Give agents desk counts by status, service-level breaches, first-response times and satisfaction reporting with the visibility defined below.

### Key Entities *(include if feature involves data)*

- **Desk** owns an inbox, staff groups, numbering sequence, branding, host list, targets and closure policy.
- **Ticket** connects one conversation to its reference, requester, lifecycle, assignment, deadlines, tags, related cases and feedback per resolution.
- **Participation** records who joined a ticket, when and by which channel. **Portal access** binds a customer identity to expiring sign-in rights and current memberships.
- **Message** carries authorship, time, visibility and attachments. **Transcript** preserves the history appropriate to its audience.
- **Macro** belongs to one desk and combines text and ordered actions. **SLA rule** associates a duration and condition with a macro.
- **Event** records the actor, time and change for a desk or ticket.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At Northwind, fewer than 3% of customer replies incorrectly open duplicate tickets, down from 23%, excluding intentional post-closure follow-ups.
- **SC-002**: Median clicks per solved ticket fall from nine to four or fewer at both Northwind and Kestrel for comparable case mixes.
- **SC-003**: With 1,400 solved notices driving 5,200 portal views over 20 minutes, mostly history lists, the 95th percentile portal page response stays below 300 ms with zero cross-customer disclosures.
- **SC-004**: More than 15% of delivered satisfaction invitations receive a rating.
- **SC-005**: In design-partner acceptance trials, each partner completes an email-only agent resolution and an account-free customer history review without assistance. No customer receives internal content in any tested channel.

## Assumptions

- Prefixes default to SD, must be unique across the site ignoring case and lock at first issuance. A second desk chooses an unused prefix. Closed tickets appear by default. PDF is the sole v1 transcript format. Confidentiality overrides identical staff and customer contents.
- Agents see their own satisfaction breakdown and desk totals. Leads and admins see all agent breakdowns. Attribute feedback to the assignee at resolution, with a separate unassigned bucket.
- Response targets run continuously, including weekends, from receipt to first public staff answer. A missed target stays reportable. No business-hour calendars in v1. Apply the same reopening window to participants as requesters.
- A reference identifies a conversation but does not prove entitlement to history. Require verified sender identity for staff actions and an existing member’s invitation before granting an unfamiliar sender history access. Hold unconfirmed matches for staff review. Leave excess staged recipients uninvited and flag them privately.
- Group grants require authority for the selected group, including explicit approval for automation. Timed rules use the system author for personalization and require a named agent for assignment. Private file servers require explicit site authorization as well as desk trust.
- Depend on existing group mail, staged identities, private conversations, group permissions and upload facilities. Rollout targets Northwind, Kestrel, Tallis and Fernhill on 1 February 2027 and general availability with 3.7 on 16 March 2027.
- Exclude live chat, phone, social channels, AI drafting or triage, knowledge bases, separate brand domains, billing, seat licensing and outbound webhooks. Linked files are the only new outbound web requests.
