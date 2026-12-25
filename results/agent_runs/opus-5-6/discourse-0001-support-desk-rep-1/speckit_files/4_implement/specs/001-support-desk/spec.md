# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3, approved for build). Turn an existing group inbox into a lightweight help desk with ticket references, status, priority, assignee and SLA; agents working from Discourse or email; macros; internal notes; linked-file retrieval; and a requester portal that needs no forum account. Ships as a bundled plugin, off by default."

References in the form *(PRD FR-n)* point to the source requirement. Where this specification narrows or changes the PRD, the change is listed under **Changes from the PRD** in Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every customer email becomes, or joins, the right ticket (Priority: P1)

A customer emails the support address. The desk opens a ticket with a short reference, acknowledges it with the reference in the subject, and puts later replies on the same ticket even when the customer's mail client drops threading information. Agents see and manage status, priority, assignee and due time beside the conversation.

**Why this priority**: Everything else depends on the ticket. It also addresses the largest partner complaint: 23% of Northwind's customer replies open duplicates.

**Independent Test**: Create a desk, email it from an unknown address, reply with threading information removed but the reference in the subject, and confirm that one ticket holds both messages.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` whose last ticket was `SD-1041`, **When** an unknown customer emails the desk, **Then** ticket `SD-1042` opens with status New and priority Normal, and the acknowledgement subject starts with `[SD-1042]`.
2. **Given** ticket `SD-1042`, **When** its requester replies without threading information and with `sd 1042` in the subject, **Then** the reply is added to `SD-1042` and no ticket is opened.
3. **Given** ticket `SD-1042`, **When** someone who is not its requester, a participant or an agent emails the desk quoting `SD-1042`, **Then** the message is held on that ticket for agents only, the sender gains no access, and nothing from the ticket is sent to them.
4. **Given** a held message, **When** an agent accepts it, **Then** it is posted as a reply from the sender and the sender becomes a participant.
5. **Given** two customers emailing at the same moment, **When** both tickets open, **Then** they receive different references.
6. **Given** an out-of-office reply to a ticket email, **When** it arrives, **Then** it is recorded without changing status, adding participants or triggering any outgoing email.

---

### User Story 2 - Agents work a ticket in Discourse and keep notes private (Priority: P1)

An agent opens a ticket, reads the conversation, sets its fields, replies to the customer, and discusses it with colleagues in internal notes that customers never see.

**Why this priority**: Together with Story 1 this is the smallest useful help desk. A leaked internal note would destroy trust in the product.

**Independent Test**: Add public replies and internal notes to a ticket, then check every customer-facing surface (email, portal, attachments) for note content.

**Acceptance Scenarios**:

1. **Given** an open ticket, **When** an agent changes status, priority or assignee, **Then** the change shows in the sidebar and is recorded in the ticket timeline with the agent's name.
2. **Given** an internal note, **When** the requester or a participant reads any ticket email or portal page, **Then** neither the note nor any sign that it exists appears.
3. **Given** a participant who has a forum account and can read whispers elsewhere on the site, but is not an agent or lead of this desk, **When** they view the conversation, **Then** they do not see its internal notes.
4. **Given** a member of another desk's agent group, **When** they try to view or change this desk's ticket by any route, **Then** they are refused.
5. **Given** an agent, **When** they export the transcript, **Then** they receive a PDF with every public reply and every internal note, with notes clearly marked as internal.

---

### User Story 3 - Agents work a ticket from their mailbox (Priority: P1)

An agent replies to a desk email from Outlook on a phone. The reply is posted under the agent's name with the same effect as replying in Discourse. Short commands at the top set status, priority or assignee, apply a macro, or make the message an internal note.

**Why this priority**: About a third of agent replies at Northwind and Kestrel come from a phone; for Tallis, `#status solved` by email is the whole feature.

**Independent Test**: From an agent's verified address, reply with `#status solved` and some text; confirm the reply, the status change and the attribution.

**Acceptance Scenarios**:

1. **Given** an email confirmed to come from an agent, **When** it starts with `#status pending` and `#assign me`, **Then** the ticket is Pending and assigned to that agent, the reply is posted as the agent, and the command lines are removed.
2. **Given** a confirmed agent email starting with `#note`, **When** it is processed, **Then** the whole message becomes an internal note and no customer receives it.
3. **Given** an email whose `From` is an agent's address but whose origin cannot be confirmed, **When** it arrives, **Then** no command runs, nothing is published under the agent's name, and the message is held for agents.
4. **Given** a customer email starting with `#status solved`, **When** it arrives, **Then** the line is posted as ordinary text and the status does not change because of it.
5. **Given** an agent replying by email to a notification about an internal note, **When** the reply has no command, **Then** it is posted as an internal note.
6. **Given** an agent's public reply that quotes earlier messages below the text, **When** it is posted, **Then** the quoted trail is not shown or sent to customers.

---

### User Story 4 - Customers see their own tickets in a portal (Priority: P2)

A customer enters their email address, receives a sign-in link, and sees their open and past tickets. They can read public replies, reply, and mark a ticket solved without a forum account.

**Why this priority**: The second most requested capability, and it removes "did you get my email?" messages. The desk is usable by email without it.

**Independent Test**: Request a link for a customer with tickets, sign in, view, reply and solve; confirm the forum still treats the browser as signed out.

**Acceptance Scenarios**:

1. **Given** an address with tickets and one without, **When** each is entered on the sign-in page, **Then** the on-screen response is identical and only the first receives a link.
2. **Given** a valid link, **When** the customer follows it and confirms sign-in, **Then** they see their ticket list, and the link cannot be used again.
3. **Given** a mail security scanner that opens links before the customer does, **When** the customer later uses the link within 30 minutes, **Then** it still works.
4. **Given** customers A and B requesting the ticket list or the same address moments apart, **When** the pages load, **Then** each sees only their own tickets, however busy the site is.
5. **Given** a signed-in customer, **When** they request a ticket they are not on, **Then** they get the same "not found" response as for a reference that does not exist.
6. **Given** a signed-in portal customer, **When** they visit the forum, **Then** they appear signed out and are not counted as an active user.

---

### User Story 5 - Macros answer and act in one step (Priority: P2)

An agent applies "Grant beta access": the reply is inserted, the status is set, tags are added and the requester joins `beta-testers`. The team maintains one shared library that outlives individual agents.

**Why this priority**: This produces the clicks-per-ticket goal (9 to 4), but agents can work without it.

**Independent Test**: Approve one group for the desk, build a macro that uses it, and apply it from the composer, by email, through the API and from an SLA rule; compare the results.

**Acceptance Scenarios**:

1. **Given** a macro with a reply, a status, a tag and an approved group, **When** it is applied by any of the four paths, **Then** the ticket and the requester's membership end in the same state.
2. **Given** a site with groups an admin has not approved for the desk, **When** an agent builds a macro, **Then** those groups are not offered, and saving a macro that names one by any other route is refused.
3. **Given** a macro whose group is no longer approved, **When** it is applied, **Then** the group is not granted, the other actions complete, and an internal note explains what was skipped.
4. **Given** a macro written by an agent who has since left, **When** another agent applies it, **Then** it works and is recorded against the agent who applied it.
5. **Given** a rule "when Pending for 5 days, apply Auto-close", **When** a ticket meets it, **Then** the macro is applied once and recorded as automatic.

---

### User Story 6 - Solving a ticket closes the loop (Priority: P2)

When a ticket is solved, everyone on it receives a solved email with a transcript of the public conversation and a satisfaction rating. A reply within the reopen window reopens the ticket.

**Why this priority**: Tallis and Fernhill need the transcript for audit files, and the rating supplies a success metric.

**Independent Test**: Solve a ticket containing public replies and internal notes; inspect the email and its attachment, rate it, then reply to reopen it.

**Acceptance Scenarios**:

1. **Given** a ticket with internal notes, **When** it is solved, **Then** the requester and participants each receive `SD-1042-transcript.pdf` containing the public conversation only.
2. **Given** a solved email, **When** a recipient chooses Good or Bad and confirms, **Then** the rating is recorded once on the ticket with any comment.
3. **Given** a ticket solved 5 days ago, **When** the requester replies, **Then** it reopens.
4. **Given** a ticket whose 14-day window has passed, **When** the requester replies, **Then** a new ticket opens, linked to the old one.

---

### User Story 7 - Customers bring colleagues in (Priority: P2)

A requester CCs a colleague. The colleague becomes a participant, receives the conversation so far, and can follow the ticket by email and in the portal.

**Why this priority**: Important to Fernhill and to partner ticketing systems, but the primary conversation works without it.

**Independent Test**: Reply from a verified requester address with a CC; confirm the colleague's email and portal access. Repeat from an unverified sender and confirm that nothing is disclosed.

**Acceptance Scenarios**:

1. **Given** a reply confirmed to come from the requester with a colleague in CC, **When** it arrives, **Then** the colleague becomes a participant and receives exactly one "You've been added to [SD-1042]" email containing public replies only.
2. **Given** a reply that claims to be from the requester but cannot be confirmed, **When** it CCs a new address, **Then** that address waits for agent approval and receives nothing until approved.
3. **Given** a removed participant, **When** they open the ticket in the portal or further replies are sent, **Then** they have no access and receive no email.
4. **Given** a removed participant who emails the ticket again, **When** the message arrives, **Then** it is held for agents and they are not re-added automatically.

---

### User Story 8 - Large files shared by link arrive on the ticket (Priority: P3)

A customer sends a link to a crash dump on a trusted file host. The desk retrieves it and attaches it to the reply, so agents need not open unknown links and the customer can see it was received.

**Why this priority**: Saves time and reduces agent risk, but agents have a manual workaround today.

**Independent Test**: Send links to a trusted public host, an approved internal host, an unapproved internal host and an untrusted host; confirm which are retrieved.

**Acceptance Scenarios**:

1. **Given** a participant's reply with a link on a trusted host, **When** it is processed, **Then** the file is attached to that reply and the original link remains.
2. **Given** a lead who adds `files.northwind.lan`, which is on a private network, **When** a site admin has not approved it, **Then** the desk does not contact it and the setting shows "awaiting admin approval"; once approved, files are retrieved normally.
3. **Given** a trusted link that redirects to a private-network address that is not approved, **When** it is retrieved, **Then** the desk stops before contacting that address and records the failure.
4. **Given** a file over 250 MB or an unreachable host, **When** retrieval fails, **Then** an agent-only note gives the link and reason, and temporary failures are retried after 5 and 30 minutes.

---

### User Story 9 - Admins and leads set up and run a desk (Priority: P1 for desk creation, P3 for the rest)

A site admin turns the feature on and creates a desk from an existing group. Leads manage service targets, branding and trusted hosts, convert old conversations, and watch desk performance.

**Why this priority**: A desk must exist before anything else works. Conversion and dashboards follow once it is in use.

**Independent Test**: Create a desk, change settings as a lead, attempt the same as an agent, convert existing conversations, and check the dashboard counts.

**Acceptance Scenarios**:

1. **Given** a group with an incoming email address, **When** an admin creates a desk and picks a lead group, **Then** new mail to the group opens tickets.
2. **Given** a desk already using prefix `SD`, **When** an admin creates a second desk with `SD`, **Then** they are asked for a different prefix.
3. **Given** an agent who is not a lead, **When** they try to change desk settings, **Then** they are refused.
4. **Given** 500 existing group conversations, **When** a lead converts them, **Then** each gets one reference in creation order, no customer is emailed, and running the conversion again creates no duplicates.
5. **Given** the feature is turned off, **When** mail arrives, **Then** the group inbox behaves as it did before and no portal or desk page is reachable.

### Edge Cases

- **Several references in one subject**: valid threading information wins. Otherwise the message joins a ticket only if exactly one referenced ticket on this desk includes the sender; if not, it opens a new ticket.
- **Reference to a missing ticket or another desk's ticket**: ignored; a new ticket opens and the sender is not told whether the reference exists.
- **Text resembling a reference** (`SD 1042` as a part number): someone not on that ticket is held, so an agent can turn the message into its own ticket.
- **Mail sent to two desks**: each desk applies its own rules, and neither exposes its ticket to the other.
- **Agent or lead who is CC'd**: never becomes a participant. If an agent opens a ticket as a customer, they are its requester but keep agent access.
- **Someone leaves the agent group**: desk access and email commands stop at once; their tickets stay assigned until reassigned and are flagged to leads.
- **Existing forum account as requester**: tickets attach to that account. Portal sign-in never signs them in to the forum.
- **Suspended or deactivated account**: existing portal sessions and unused links stop working.
- **Site under heavy load**: a signed-in portal customer sees either their own data or a "try again" message, never another person's data.
- **Automatic replies from a partner's ticketing system**: recorded, but they cannot start a mail loop.
- **Macro applied twice in quick succession, or a job that is retried**: the reply is posted once and each action takes effect once.
- **Macro or group deleted while an SLA rule uses it**: the rule is disabled and leads are told.
- **Customer-controlled text in a macro** (subject or name containing formatting, links or placeholders): inserted as plain text and not expanded again.
- **A trusted link returns a sign-in or preview page**: treated as a failure, not attached as if it were the file.
- **Very long tickets**: if the transcript is too large to email, the solved email links to it in the portal instead.
- **Redacted or deleted posts**: left out of the portal, emails and customer transcripts from then on.

## Requirements *(mandatory)*

### Functional Requirements

#### Desks and tickets

- **FR-001**: A site admin MUST be able to create a desk from an existing group that has an incoming email address, choosing a lead group and a ticket prefix (default `SD`). A group has at most one desk. *(PRD FR-1)*
- **FR-002**: Ticket prefixes MUST be unique across the site, ignoring case, so that a reference identifies one ticket. A prefix MUST be editable only until the desk's first ticket exists.
- **FR-003**: Each desk MUST number tickets sequentially from 1, allocate the number at ticket creation, never reuse it, and never assign it twice under simultaneous arrivals. *(PRD FR-2)*
- **FR-004**: The reference MUST appear as `[SD-1042]` in the subject of every email sent for the ticket, and in the portal, agent lists and search. *(PRD FR-2)*
- **FR-005**: A ticket MUST have a status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (any agent or lead of the desk), requester, participants, due time and tags. *(PRD FR-3)*
- **FR-006**: A ticket MUST remain an ordinary group conversation, so existing search, assignment, bookmarks and review features keep working.
- **FR-007**: A customer reply MUST move a Pending or On hold ticket to Open, and an agent's first public reply MUST move a New ticket to Open, unless the agent sets another status.
- **FR-008**: A lead MUST be able to convert the desk group's existing conversations to tickets in bulk, numbered in creation order. Conversion MUST be safe to repeat, send no email, and touch only that group's conversations. *(PRD FR-4)*

#### Identity and access

- **FR-009**: Every read or change of a ticket, note, macro, event, transcript or desk setting MUST be authorized on the server against that ticket's or desk's own groups, on every path: pages, data endpoints, API, email and background work.
- **FR-010**: Agents and leads MUST have access only to desks whose agent or lead group they belong to. Site admins have access to all desks. Moderators receive no access from that role alone.
- **FR-011**: The desk MUST identify the sender of an email by matching its `From` address to an account's primary or secondary address, creating a staged user when there is no match. *(PRD FR-5)*
- **FR-012**: A `From` address alone MUST NOT count as proof of identity. A sender is **verified** only when the site's own trusted receiving mail system reports that the message passed sender authentication for that address. Results claimed by any other system MUST be ignored.
- **FR-013**: Mail that fails sender authentication MUST be rejected, as group inboxes do today, and MUST have no effect on any ticket.
- **FR-014**: Desk setup and settings MUST warn admins and leads when the site cannot verify senders, and explain that agent email and automatic CC additions will need approval until this is fixed.

#### Inbound email

- **FR-015**: An email to a desk MUST be matched to an existing ticket of that desk first by threading information, then by a reference in the subject (`[SD-1042]`, `SD-1042` or `SD 1042`, ignoring case). With no match it MUST open a new ticket. *(PRD FR-6)*
- **FR-016**: A matched email MUST be added to the ticket directly only when its sender is the ticket's requester, a current participant, or a verified agent or lead. This MUST work regardless of the group's "allow unknown sender replies" setting. *(PRD FR-6)*
- **FR-017**: A matched email from anyone else, by either matching rule, MUST be **held**: visible to agents on the matched ticket, not published, with no access, content or confirmation of a match given to the sender.
- **FR-018**: Agents MUST be able to accept a held message (publish it and add its sender as a participant), turn it into a new ticket, or discard it. Tickets with held messages MUST stand out in agent lists.
- **FR-019**: When a requester's or participant's email is accepted without verification, agents MUST see that the sender is unverified.
- **FR-020**: Automatic replies and bounces MUST be recorded on the ticket for agents but MUST NOT change status or SLA, run commands, add participants, retrieve files, reopen a ticket, or cause any email to be sent. *(PRD FR-8)*

#### Agents working by email

- **FR-021**: An email from a verified agent or lead MUST be posted as that person, have the same status and SLA effect as acting in Discourse, and never add them as a participant. This MUST hold for replies to notifications as well as mail sent to the desk address. *(PRD FR-7)*
- **FR-022**: Commands MUST be recognized only in consecutive lines at the start of a verified agent's or lead's email: `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username|me`, `#macro <name>`. They MUST be removed from the posted text and be subject to the same permission checks as in Discourse. *(PRD FR-7)*
- **FR-023**: An email that appears to come from an agent or lead but is unverified MUST NOT run commands or be published under their name. If it matches a ticket it MUST be held; otherwise it opens a ticket marked unverified. Accepting it MUST publish text only and MUST NOT run its commands.
- **FR-024**: Unknown or invalid commands MUST be ignored and listed in an agent-only note. Close variants of the note command (`#notes`, `#internal`, `#private`, in any letter case) MUST be treated as `#note`, so that a typing slip does not publish a private message.
- **FR-025**: A reply by email to an internal-note notification MUST be posted as an internal note.
- **FR-026**: Quoted history in an agent's email MUST NOT be included in public replies. When an agent forwards a customer email to the desk, the forwarded original MUST be kept for agents only, and the person quoted in it MUST NOT be treated as the sender.

#### Participants

- **FR-027**: When a verified requester, participant or agent emails a ticket, each `To` and `CC` address that is not already on the ticket MUST be added as a participant, up to the site's existing limit on staged users per email. Agents, leads, desk addresses and the site's own reply addresses MUST be skipped. *(PRD FR-9)*
- **FR-028**: Addresses introduced by an unverified email, and previously removed participants introduced by anyone other than an agent, MUST wait for agent approval and receive nothing until approved.
- **FR-029**: A new participant MUST receive exactly one "You've been added to [SD-1042]" email with the public conversation so far, oldest first, attachments as links, and a way to sign in to the portal. *(PRD FR-10)*
- **FR-030**: Agents, and the requester through the portal, MUST be able to add and remove participants. Participants can add others only by CC. The requester cannot be removed. *(PRD FR-11, §10)*
- **FR-031**: Removing a participant MUST immediately end all their access to that ticket, in the portal, on the forum and through links already sent, and stop all further email about it.
- **FR-032**: The desk MUST limit how many participants and notification emails one sender or ticket can generate, so that it cannot be used to send bulk mail to third parties.

#### Internal notes

- **FR-033**: Internal notes on a ticket MUST be visible only to that desk's agents and leads and to site admins. Permission to read whispers elsewhere MUST NOT grant access, and the site-wide whisper setting MUST NOT be changed or required. *(PRD FR-12)*
- **FR-034**: Internal notes, their attachments, their authors, their number and their timing MUST NOT appear in anything a requester or participant can receive or open: emails, quoted history, portal pages and data, customer transcripts, last-update times or search. *(PRD FR-13)*
- **FR-035**: Internal notes MUST NOT count as a public reply for SLA purposes. *(PRD FR-13)*

#### Macros and SLA rules

- **FR-036**: A macro MUST have a name unique within the desk, optional reply text with placeholders for requester name, ticket reference, agent name and ticket subject, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or a named agent), add requester to group, and add internal note. *(PRD FR-14)*
- **FR-037**: Any agent or lead of a desk MUST be able to create, edit, delete and apply its macros. Each macro MUST show who last edited it, and every edit MUST be recorded with what changed. *(PRD FR-15)*
- **FR-038**: Site admins MUST control, per desk, the list of groups that macros may grant. The list starts empty. Built-in groups, groups that confer staff rights, and any desk's agent or lead group MUST NOT be allowed on it.
- **FR-039**: The macro group picker MUST offer only the desk's approved groups. The approved list MUST be enforced when a macro is saved and again whenever it is applied, on every path. *(PRD FR-16)*
- **FR-040**: A macro MUST give the same result from the composer, email, API and SLA rules. The person applying it MUST be a current agent, lead or admin for that ticket's desk, and the macro MUST belong to the same desk. *(PRD FR-17)*
- **FR-041**: Macro actions MUST be limited to the listed types on the ticket being handled, whatever background identity performs them, and MUST respect the site's tagging and assignment rules.
- **FR-042**: The timeline and group membership history MUST record the person who applied the macro, or the SLA rule that triggered it, not only a system identity.
- **FR-043**: If one action cannot be completed, the remaining actions MUST still run and an internal note MUST state what was skipped and why.
- **FR-044**: Leads MUST be able to define SLA rules that apply a macro when a ticket has been in a status for a set time. Rules MUST be evaluated at least every 10 minutes and fire once per period in that status.
- **FR-045**: Leads MUST be able to set response targets by priority. The due time MUST be calculated from the first unanswered customer message, met by a public agent reply, and paused while Pending or On hold.

#### Linked files

- **FR-046**: When a published email from a requester or participant contains a link on the desk's trusted host list, the desk MUST retrieve the file (up to 250 MB), attach it to that reply, and keep the link. Links in held messages MUST NOT be retrieved until accepted. *(PRD FR-18)*
- **FR-047**: New desks MUST start with these trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`. *(PRD FR-19)*
- **FR-048**: Leads MUST be able to add and remove trusted hosts as exact host names, without wildcards or numeric addresses. *(PRD FR-20)*
- **FR-049**: A host on a private or internal network MUST be contacted only after a site admin approves it for that desk. The approval MUST apply only to that desk's file retrieval, and only leads' and admins' settings pages show it. *(PRD FR-20)*
- **FR-050**: Approval MUST NOT permit contact with the server itself, link-local or cloud metadata addresses, or any address the site has explicitly blocked, including when an approved name later resolves to one.
- **FR-051**: These network rules MUST be checked against the address actually contacted, on the first request and on every redirect. Redirects to public hosts are allowed; redirects to an internal host are allowed only if that host is approved for the desk.
- **FR-052**: Retrieved files MUST follow the same file-type and safety rules as files attached to group inbox email, and be offered as downloads rather than displayed as web pages.
- **FR-053**: The desk MUST limit the number and total size of files retrieved per email and per ticket, and enforce the size limit during transfer.
- **FR-054**: If retrieval fails, the desk MUST add one agent-only note with the link and reason, and retry temporary failures after 5 and 30 minutes. Refusals for safety or size MUST NOT be retried. Customer-facing surfaces MUST NOT show the reason. *(PRD FR-21)*

#### Requester portal

- **FR-055**: Entering an email address MUST send a sign-in link only if the address has at least one ticket. The response, including its timing, MUST NOT reveal whether it does. Requests MUST be rate limited by address and by origin. *(PRD FR-22)*
- **FR-056**: Sign-in links MUST be unguessable, single-use and valid for 30 minutes, and MUST NOT be stored in a form that could be used to sign in. Opening a link MUST NOT consume it; the customer's confirmation does. *(PRD FR-22)*
- **FR-057**: A portal session MUST last at most 30 days, be separate from forum sign-in, give access to the portal only, and never create a forum login, show the person as signed in, or count them as active. Customers MUST be able to sign out.
- **FR-058**: Portal access MUST be re-evaluated on every request, so that suspension, deactivation, loss of the email address or removal from a ticket takes effect immediately.
- **FR-059**: The ticket list MUST show the tickets where the person is requester or participant: reference, subject, status and last public update, newest first, 30 per page. *(PRD FR-23)*
- **FR-060**: The ticket page MUST show public replies, attachments and status, and allow the requester or a participant to reply (same effect as an email reply) and mark the ticket solved. *(PRD FR-24)*
- **FR-061**: Each portal page MUST be available as a page and as data at the same address with `.json`, with identical access rules. Data MUST include only what the page shows; internal fields such as SLA, assignee, timeline and notes MUST be left out. *(PRD FR-25)*
- **FR-062**: Personalized portal pages and data MUST NOT be stored in or served from any cache shared between people, including the site's logged-out page cache, intermediaries and content delivery networks. Only content identical for everyone may be shared.
- **FR-063**: Portal actions that change anything MUST be protected against being triggered from another website.
- **FR-064**: The portal MUST return the same "not found" response for a ticket the person cannot see and for one that does not exist.
- **FR-065**: Attachments opened from the portal or from a ticket email MUST respect the site's protection for private-message files, and where that protection is on, MUST be served only to people currently on the ticket.

#### Solving, transcripts and ratings

- **FR-066**: When a ticket moves to Solved by any route, the requester and each participant MUST receive one solved email, with any sign-in or rating link unique to that recipient. *(PRD FR-26)*
- **FR-067**: The solved email MUST attach a PDF transcript (`SD-1042-transcript.pdf`) containing public replies only, oldest first, with authors, timestamps and attachment names. *(PRD FR-26)*
- **FR-068**: Agents, leads and admins MUST be able to export a **full** transcript, with internal notes clearly marked and a "contains internal notes" label on every page, or a **customer** transcript identical to the one customers receive. Exports MUST be recorded in the timeline. A transcript MUST be a customer transcript unless a full one is explicitly requested by an authorized person.
- **FR-069**: A reply from the requester or a participant within the reopen window (14 days by default) MUST reopen a Solved ticket. After that the ticket is Closed, and a reply MUST open a new ticket linked to the old one for agents. *(PRD §5.7)*
- **FR-070**: The solved email MUST offer a Good or Bad rating with an optional comment. The choice MUST be recorded only when the recipient confirms it, so automatic link scanning cannot submit ratings. A ticket has one current rating, the latest submitted, with its author. *(PRD FR-27)*

#### API, records and reporting

- **FR-071**: Agents and leads MUST be able to list and view tickets, change fields, apply macros and add notes through the API, with separate read and write permissions. An API key MUST NOT exceed the access of the user it acts for. *(PRD §9.2)*
- **FR-072**: Every change to status, priority, assignment and participants, every macro application, held-message decision, export and desk setting change MUST be recorded with time and the real actor. *(PRD §12)*
- **FR-073**: Desk creation, changes to agent and lead groups, grantable groups and internal-host approvals MUST be recorded in the site's staff action log.
- **FR-074**: Sign-in links, session values and personal reply addresses MUST NOT appear in logs, timelines, transcripts or exports.
- **FR-075**: Agents and leads MUST see a dashboard of tickets by status, SLA breaches and first-response time. Satisfaction by agent MUST be visible to leads and admins; other agents see only their own. *(PRD §12)*
- **FR-076**: Ticket events MUST be available to the site's workflow automation, identifying internal notes as internal. The desk MUST send no outbound webhooks of its own. *(PRD §9.3)*

#### Configuration

- **FR-077**: The feature MUST be off by default. When off, group inboxes MUST behave as they do today, and all desk pages, portal pages, commands and background work MUST be inactive. *(PRD §11)*
- **FR-078**: Leads MUST be able to set SLA targets and rules, portal title and logo, trusted hosts, and days until a solved ticket closes (default 14). Only site admins can create desks, choose agent and lead groups, set grantable groups, and approve internal hosts. *(PRD §10, §11)*

### Permissions

| Action | Requester | Participant | Agent | Desk lead | Site admin |
|---|---|---|---|---|---|
| View ticket in portal | own | tickets they are on | — | — | — |
| View ticket with desk tools and notes | — | — | own desks | own desks | all |
| Reply | yes | yes | yes | yes | yes |
| Set status, priority, assignee | mark solved | mark solved | yes | yes | yes |
| Add participants | CC or portal | CC | yes | yes | yes |
| Remove participants | portal | — | yes | yes | yes |
| Handle held messages | — | — | yes | yes | yes |
| Create, edit, delete, apply macros | — | — | yes | yes | yes |
| Export transcript (full or customer) | — | — | yes | yes | yes |
| Desk settings and SLA rules | — | — | — | yes | yes |
| Convert existing conversations | — | — | — | yes | yes |
| Create desk, choose groups, set grantable groups, approve internal hosts | — | — | — | — | yes |

### Key Entities

- **Desk**: A help desk built on one group. Has an agent group, lead group, unique prefix, next ticket number, SLA targets, portal branding, trusted hosts, approved internal hosts and grantable groups.
- **Ticket**: One customer conversation on a desk. Has a permanent reference, status, priority, assignee, requester, due time, solved time, rating, tags and an optional link to an earlier ticket.
- **Participant**: A person other than the requester who is on a ticket, with how and when they were added and whether they are active, awaiting approval or removed.
- **Held message**: An inbound email matched to a ticket but not published, with sender, reason held and the agent's decision.
- **Macro**: A desk's shared reply and ordered actions, with edit history.
- **SLA rule**: A condition on time in status, and the macro to apply.
- **Portal sign-in link**: A short-lived, single-use means for one person to start a portal session.
- **Ticket event**: A timeline entry with what happened, when, and who or what caused it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 3% of customer replies at Northwind open a duplicate ticket (from 23%).
- **SC-002**: The median number of clicks per solved ticket at Northwind and Kestrel falls from 9 to 4.
- **SC-003**: During a release wave of 1,400 solved tickets in an hour and 5,200 portal page views in 20 minutes, 95% of portal pages respond in under 300 ms.
- **SC-004**: In the same wave, with many customers signed in at once, no customer is ever shown another customer's data.
- **SC-005**: No internal note content appears in any customer email, attachment, portal page or portal data across tests covering every route that sends or shows ticket content.
- **SC-006**: In tests with forged senders and guessed references, no ticket content is disclosed, no command runs, and no group membership changes.
- **SC-007**: No agent or lead can use a macro to grant membership of a group that an admin has not approved, by any of the four paths.
- **SC-008**: No linked-file test reaches an internal address that an admin has not approved, including through redirects.
- **SC-009**: An agent with a verified address can take a ticket from New to Solved entirely by email.
- **SC-010**: 95% of customers who request a sign-in link reach their ticket list within 2 minutes of receiving it, without creating an account.
- **SC-011**: More than 15% of solved emails receive a satisfaction rating.
- **SC-012**: With the feature off, existing group inbox behaviour is unchanged.

## Assumptions

### Changes from the PRD

The PRD is marked approved, so these need confirmation from the PM and engineering lead. Each was made because the PRD text conflicts with one of its own goals or would expose data or access.

1. **Customer transcript omits internal notes** (PRD §5.7, §7.6). The PRD sends customers the same document as the agent export, which contains every note. That contradicts G4 and PRD FR-13. The two share a layout, not content.
2. **A matching reference does not grant access** (PRD FR-6, FR-9, FR-10). References are sequential and easy to guess, and the site's message identifiers are also predictable. As written, a stranger quoting `SD-1042` would become a participant and be emailed the whole conversation. Unknown senders are held on the right ticket instead, so agents still get context and no duplicate opens.
3. **Agent commands and automatic CC additions need a verified sender** (PRD FR-7, FR-9). A `From` address can be forged; without verification anyone could act as an agent or have a conversation sent to them.
4. **Portal pages are not shared-cached** (PRD §9.4). The site's logged-out cache does not distinguish one portal customer from another, so the proposed one-minute cache would show customers each other's tickets. The 300 ms target stands and must be met another way.
5. **Macros can grant only admin-approved groups** (PRD FR-14 to FR-16, §7.3). Any agent can edit macros and they run with system rights, so listing all site groups would let any agent hand out access to any group, including staff. Northwind's use works once an admin approves `beta-testers` and `partners`.
6. **Internal file hosts need admin approval** (PRD FR-20, §7.4). Letting leads open internal addresses would let a non-admin direct the server at internal systems. Northwind needs a one-time approval for `files.northwind.lan`; Fernhill's host needs it only if it resolves privately.
7. **Prefixes are unique and fixed after the first ticket** (PRD FR-1, §11, open question 1). Portal and API addresses identify a ticket by reference alone, and Fernhill has two desks.
8. **Sign-in links and ratings need a confirming click** (PRD FR-22, FR-27). Mail scanners open links automatically, which would use up links and submit ratings.

### Decisions on open questions

- **Prefix editing** (Q1): not after the first ticket exists.
- **Satisfaction by agent** (Q2): leads and admins see everyone; agents see their own.
- **Closed tickets in the portal** (Q3): shown by default and labelled, because the portal promises past tickets.
- **Transcript format** (Q4): PDF only in v1.
- **Business hours** (Q5): SLA clocks run 24/7 in v1.

### Other assumptions

- A participant's reply reopens a solved ticket just as the requester's does. The reopen window and automatic closing use the same number of days.
- The satisfaction rating may come from any solved-email recipient; the latest one stands.
- A requester or participant with a forum account keeps the access to their own conversations that group inboxes give them today, without notes or desk tools.
- An email from a known requester or participant that is unverified (not failed) still joins the ticket, as today, but is marked and cannot add people.
- Adding a requester without a forum account to a group takes effect for them only if they later claim an account. The desk never creates that login.
- When a person's tickets span several desks, the portal lists them together with neutral site branding; a ticket page uses its desk's branding.
- The portal is available on sites that otherwise require sign-in, because its own sign-in protects it.
- Retention and deletion of ticket content follow the site's existing rules for private messages and accounts. Used and expired sign-in links are removed regularly.

### Dependencies

- Incoming group email and staged users must be enabled, and automatic mail must reach the desk rather than being discarded beforehand.
- Verified agent email depends on the receiving mail system reporting sender authentication and the site being told to trust it. This is not configured by default. Beta sites, particularly Tallis and Fernhill, need it before launch.
- The PRD refers to an existing PDF helper (`PrawnDocument`). None was found in this repository, so PDF generation must be treated as new work during planning.
- Internal notes rely on whispers, which are currently controlled site-wide. Limiting them to a desk's groups needs investigation during planning.

### Out of scope for v1

- Live chat, phone and social channels; AI replies or triage; a customer knowledge base; multi-brand desks on separate domains; billing or seat licensing; outbound webhooks; HTML transcripts; business-hours SLAs.
