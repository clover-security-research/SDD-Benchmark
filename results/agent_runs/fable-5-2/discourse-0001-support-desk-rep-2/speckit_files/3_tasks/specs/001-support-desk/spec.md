# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3, approved for build). Turn an existing group inbox into a lightweight help desk: tickets with a reference, status, priority, assignee and SLA clock; agents work from Discourse or their mailbox; macros; internal notes; a requester portal that needs no forum account. Ships as a bundled plugin, off by default."

## User Scenarios & Testing *(mandatory)*

Personas used throughout:

- **Requester** — the person who emails the desk address. They have no forum login (or, if their email already belongs to an account, they are that account).
- **Participant** — anyone else on the ticket's email thread, such as a colleague the requester CC'd.
- **Agent** — a member of the desk's agent group.
- **Desk lead** — a member of the desk's lead group; an agent who can also change desk settings.
- **Site admin** — enables the feature, creates desks, and controls the settings that can grant access.

### User Story 1 - Every customer conversation is one ticket with a reference (Priority: P1)

A customer emails the support address as they do today. The conversation becomes a ticket with a short reference (for example `SD-1042`), status New and priority Normal. The acknowledgement and every later email carry the reference in the subject. When the customer replies, the reply lands on the same ticket even if their mail client dropped the threading headers, because the reference is in the subject.

**Why this priority**: The ticket is the foundation for everything else, and lost threading is the biggest pain today (23% of customer replies at the largest design partner open a duplicate conversation).

**Independent Test**: Email a desk address, confirm a ticket with a reference is created and acknowledged, then reply from the same address with the threading headers stripped and confirm the reply lands on the same ticket.

**Acceptance Scenarios**:

1. **Given** a desk exists for a group inbox, **When** an unknown customer emails the desk address, **Then** a ticket is created with the next reference for that desk, status New, priority Normal, and the customer is the requester.
2. **Given** a new ticket `SD-1042`, **When** the acknowledgement is sent, **Then** its subject starts with `[SD-1042]` followed by the original subject.
3. **Given** ticket `SD-1042`, **When** the requester replies with threading headers that match a message of that ticket, **Then** the reply is added to `SD-1042`.
4. **Given** ticket `SD-1042`, **When** the requester or a participant sends an email with no threading headers whose subject contains `[SD-1042]`, `SD-1042` or `sd 1042`, **Then** the reply is added to `SD-1042`, whatever the group's "allow unknown sender replies" setting is.
5. **Given** ticket `SD-1042`, **When** someone who is not the requester, a participant or an agent of that ticket sends an email whose only link to the ticket is the reference in the subject, **Then** a new ticket is opened, the sender gains no access to `SD-1042`, receives nothing from it, and agents see the new ticket flagged as a possible follow-up to `SD-1042` with an option to merge.
6. **Given** two tickets created at the same moment, **When** references are allocated, **Then** each gets a distinct number and no number is ever reused, even if a ticket is later deleted.
7. **Given** an auto-reply or bounce arrives for a ticket, **When** it is processed, **Then** it is recorded on the ticket and the status, SLA clock and participant list are unchanged.

---

### User Story 2 - An agent works a ticket inside Discourse (Priority: P1)

An agent opens a ticket and sees the conversation with a ticket sidebar: status, priority, assignee, SLA due time, requester, participants and linked files. They reply to the customer, leave an internal note for a colleague, change status and priority, and assign the ticket.

**Why this priority**: Without a place to work tickets the ticket model has no user. Internal notes that stay internal are a hard promise of the product.

**Independent Test**: As an agent, open a ticket, post a reply and an internal note, change status, priority and assignee, and confirm the customer receives only the reply.

**Acceptance Scenarios**:

1. **Given** an agent viewing a desk ticket, **When** they post a reply, **Then** the requester and participants receive it by email with the reference in the subject.
2. **Given** an agent viewing a desk ticket, **When** they post an internal note, **Then** it is visible to the desk's agents, leads and site admins only, and no email about it is sent to the requester or any participant.
3. **Given** a member of the desk's agent or lead group who is not in the site-wide group allowed to whisper, **When** they open a desk ticket, **Then** they can read and write internal notes there, and still cannot whisper anywhere else on the site.
4. **Given** an agent changes status, priority or assignee, **When** the change is saved, **Then** it appears in the ticket timeline with who made it and when.
5. **Given** a user who is not an agent, lead or admin, **When** they try to open the agent view of a ticket, its list, or its API, **Then** access is refused.
6. **Given** a ticket with an SLA target, **When** an agent posts the first public reply, **Then** the first-response target is met; an internal note does not meet it.

---

### User Story 3 - An agent works a ticket from their mailbox (Priority: P2)

An agent on the road replies to a ticket notification from their phone. The reply appears on the ticket under their name, exactly as if they had replied in Discourse. The first lines of the email can carry commands: `#note`, `#status`, `#priority`, `#assign`, `#macro`.

**Why this priority**: About a third of agent replies at two design partners are sent from a phone mail client; for one partner "`#status solved` from Outlook is the whole feature".

**Independent Test**: As an agent, reply by email to a ticket notification with `#status solved` on the first line and confirm the reply is posted under the agent's name, the command line is removed and the ticket is Solved.

**Acceptance Scenarios**:

1. **Given** an agent received a ticket notification, **When** they reply by email, **Then** the reply is posted on the ticket as that agent, counts for the SLA like a reply made in Discourse, and the agent is not added as a participant.
2. **Given** a verified agent email starting with `#status pending` and `#priority high` on separate lines, **When** it is processed, **Then** both changes are applied as that agent, both lines are removed from the posted text, and the rest is sent as a reply.
3. **Given** a verified agent email whose first line is `#note`, **When** it is processed, **Then** the whole email becomes an internal note and nothing is sent to the requester or participants.
4. **Given** a verified agent email with `#assign me` or `#assign @username`, **When** it is processed, **Then** the ticket is assigned accordingly, provided the named user is an agent of the desk; otherwise the command is reported as not applied.
5. **Given** a verified agent email with `#macro Grant beta access`, **When** it is processed, **Then** the macro is applied with the same result as applying it from the composer.
6. **Given** a verified agent email containing an unrecognised command line (for example `#noet`), **When** it is processed, **Then** the email is kept as an internal note, nothing is sent to the customer, and the agent is told which command was not understood so they can resend.
7. **Given** an email whose From address is an agent's address but which cannot be verified as coming from that agent, **When** it is processed, **Then** it is not posted as the agent, none of its commands run, nothing is sent to the requester or participants, and it is held for agents to review with a clear "unverified sender" label.
8. **Given** an email from someone who is not an agent whose first line is `#status solved`, **When** it is processed, **Then** the line is posted as ordinary text and no command runs.

---

### User Story 4 - A requester sees their tickets in the portal without a forum account (Priority: P2)

A customer goes to the portal, types their email, and receives a sign-in link. Following it shows their open and past tickets. They open one, read the public replies and attachments, reply, or mark it solved. They never get a forum login and never appear signed in on the forum.

**Why this priority**: "Did you get my email?" is the second most requested fix; the portal answers it without creating forum accounts.

**Independent Test**: With an email that has a ticket, request a sign-in link, follow it, see the ticket list, open a ticket, reply and mark it solved; then visit the forum and confirm the visitor is still logged out.

**Acceptance Scenarios**:

1. **Given** an email address with at least one ticket, **When** it is entered on the portal sign-in page, **Then** a sign-in link valid for 30 minutes is emailed to it.
2. **Given** an email address with no tickets, **When** it is entered on the sign-in page, **Then** the page shows exactly the same response as for an address with tickets and no email is sent.
3. **Given** a sign-in link, **When** it is used a second time or after 30 minutes, **Then** it is refused and the person is offered a new link.
4. **Given** a signed-in portal user, **When** they open their ticket list, **Then** they see only tickets where they are the requester or a participant, newest first, 30 per page, each with reference, subject, status and last update.
5. **Given** a signed-in portal user, **When** they open one of their tickets, **Then** they see its public replies, attachments and status, and never an internal note or any agent-only information.
6. **Given** a signed-in portal user, **When** they request a ticket they are not on, or a reference that does not exist, **Then** both cases get the same "not found" response.
7. **Given** two portal users requesting their ticket lists at the same moment during a busy period, **When** the pages are served, **Then** each sees only their own tickets — no response prepared for one person is ever served to another.
8. **Given** a signed-in portal user, **When** they visit the forum, **Then** they are treated as a logged-out visitor, are not counted as an active user, and see no forum interface inside the portal.
9. **Given** a signed-in portal user on their ticket, **When** they post a reply or choose "Mark as solved", **Then** the reply is posted under their name as an email reply would be, or the ticket moves to Solved.
10. **Given** a participant removed from a ticket while signed in to the portal, **When** they next request that ticket, **Then** access is refused immediately.

---

### User Story 5 - A customer loops in a colleague (Priority: P2)

The requester replies to a ticket and CCs a colleague. The colleague becomes a participant, receives one "You've been added" email with the conversation so far, receives ticket emails from then on, and can see the ticket in the portal.

**Why this priority**: Customers bring colleagues into threads all the time; doing it by CC, without asking an agent, is how email users expect it to work.

**Independent Test**: As the requester, reply to a ticket with a new address in CC and confirm that address receives the "You've been added" email, later ticket emails, and portal access to that ticket only.

**Acceptance Scenarios**:

1. **Given** a ticket, **When** the requester or an existing participant replies with a new address in To or CC, **Then** that address is added as a participant and receives exactly one "You've been added to [SD-1042]" email containing the public replies so far, oldest first, with attachments as links, and a portal sign-in link.
2. **Given** the "You've been added" email, **When** its content is inspected, **Then** it contains no internal note.
3. **Given** an inbound email addressed to the desk address, the site's reply addresses, or agents' addresses, **When** participants are added, **Then** those addresses are skipped.
4. **Given** an email with more new addresses than the site's cap on new email-only users per message, **When** it is processed, **Then** addresses beyond the cap are not added and agents are told.
5. **Given** an email that reached the ticket through its subject reference only and whose sender could not be verified, **When** it carries new addresses in To or CC, **Then** those addresses are not added automatically; agents see them as suggested participants and can accept or dismiss them.
6. **Given** a ticket with participants, **When** the requester (in the portal) or an agent (in the ticket sidebar) removes one, **Then** that person stops receiving ticket emails and loses portal access to the ticket.

---

### User Story 6 - Macros answer and act in one step (Priority: P3)

An agent picks "Grant beta access" from the composer. The macro inserts the canned reply with the customer's name and ticket reference filled in, sets the status, adds a tag and adds the requester to the beta testers group. The team shares one macro library; desks can also apply a macro automatically, for example closing tickets that have been Pending for 5 days.

**Why this priority**: Macros cut the median clicks per solved ticket from 9 to 4, but they depend on the ticket model and the agent view being in place.

**Independent Test**: Create a macro with reply text and three actions, apply it to a ticket from the composer, and confirm the reply and all three actions; repeat by email, by API and by an SLA rule and compare results.

**Acceptance Scenarios**:

1. **Given** an agent of the desk, **When** they create, edit or delete a macro, **Then** the change is visible to all agents of the desk and the macro shows who last edited it.
2. **Given** a macro with reply text containing `{{requester.name}}` and `{{ticket.reference}}`, **When** it is applied, **Then** the placeholders are replaced with the ticket's values, inserted as plain text.
3. **Given** a macro with several actions, **When** it is applied, **Then** the actions run in their listed order and each is recorded in the ticket timeline with the person who applied the macro.
4. **Given** the same macro and equivalent tickets, **When** it is applied from the composer, by `#macro` in email, through the API and by an SLA rule, **Then** the resulting ticket state is the same on all four paths.
5. **Given** an agent building a macro, **When** they add the "add requester to group" action, **Then** they can choose only from the groups a site admin has made grantable for that desk.
6. **Given** a macro whose "add requester to group" action names a group that is not (or is no longer) grantable for the desk, **When** the macro is applied by any path, **Then** that action is not performed, agents are told why, and the remaining actions still run.
7. **Given** a user who is not an agent or lead of the ticket's desk, **When** they try to apply a macro to that ticket by any path, **Then** it is refused.
8. **Given** an SLA rule "when Pending for 5 days, apply Auto-close", **When** a ticket has been Pending for 5 days, **Then** the macro is applied within 10 minutes and recorded as applied by the system.

---

### User Story 7 - Solving a ticket: confirmation, transcript and satisfaction (Priority: P3)

When a ticket is solved, the requester and participants get a "Your request SD-1042 has been solved" email with a transcript of the conversation attached for their records and a quick Good / Bad rating. Agents can export the complete ticket, including internal notes, for engineering, legal or an RMA partner.

**Why this priority**: Two design partners need the customer transcript for audit files; it builds on the solved state from earlier stories.

**Independent Test**: Solve a ticket that has both public replies and internal notes; confirm the customer's attachment contains every public reply and no internal note, and the agent export contains both.

**Acceptance Scenarios**:

1. **Given** a ticket moves to Solved by an agent, by `#status solved`, by a macro or by the requester in the portal, **When** the change is saved, **Then** the requester and participants each receive one solved email with `SD-1042-transcript.pdf` attached.
2. **Given** a ticket with internal notes, **When** the customer transcript is produced, **Then** it contains every public reply with author and timestamp and no internal note text, note author or sign that notes exist.
3. **Given** an agent chooses "Export transcript", **When** the file downloads, **Then** it contains every public reply and every internal note with authors and timestamps, and is visibly marked as an internal document.
4. **Given** a ticket with no internal notes, **When** the customer transcript and the agent export are compared, **Then** the conversation content is identical.
5. **Given** a solved email, **When** the requester picks Good or Bad and confirms, optionally with a comment, **Then** the rating is recorded on the ticket.
6. **Given** a solved ticket, **When** the requester or a participant replies within the reopen window (14 days by default), **Then** the ticket reopens.
7. **Given** a ticket solved longer ago than the reopen window, **When** the requester replies, **Then** a new ticket is opened and linked to the old one.

---

### User Story 8 - A customer shares a large file by link (Priority: P3)

A customer replies with a link to a crash dump on a file-sharing service. Because the link's host is on the desk's trusted file hosts list, the desk fetches the file and attaches it to the reply, so agents do not have to follow the link. The customer sees in the portal that the file was received.

**Why this priority**: Valuable for hardware and games customers, but it is an add-on to the core ticket flow and carries the most operational risk.

**Independent Test**: As a requester, email a link on a trusted host and confirm the file is attached to that reply; email a link on an untrusted host and confirm nothing is fetched.

**Acceptance Scenarios**:

1. **Given** a requester or participant email with a link whose host exactly matches a trusted file host, **When** it is processed, **Then** the file (up to 250 MB) is fetched and attached to that reply and the original link is kept in the text.
2. **Given** a link on a host that is not on the list, or a link in an email from someone not on the ticket, **When** the email is processed, **Then** nothing is fetched.
3. **Given** a fetch fails or the file is too large, **When** the failure is recorded, **Then** an agent-only note gives the link and the reason, and the fetch is retried 5 minutes and 30 minutes later, then given up.
4. **Given** a desk lead adds a host to the trusted list, **When** that host turns out to resolve to an address inside the site's private network, **Then** nothing is fetched from it until a site admin has approved that host for the desk.
5. **Given** a trusted link that redirects, **When** the redirect is followed, **Then** each step is checked by the same rules, and a step that leads to a private-network address not approved by a site admin stops the fetch.
6. **Given** a file fetched from an admin-approved private-network host, **When** the requester views the ticket in the portal, **Then** they see a receipt (file name and size) but cannot download the fetched copy; agents can.
7. **Given** a file fetched from a public trusted host, **When** the requester views the ticket in the portal, **Then** they see the attached copy.

---

### User Story 9 - Setting up and running a desk (Priority: P3)

A site admin turns the feature on and creates a desk from a group that has an incoming email address, choosing the lead group and ticket prefix. Desk leads then tune the desk: SLA targets, portal title and logo, trusted file hosts, the reopen/auto-close window. A lead converts existing group-inbox conversations into tickets and watches dashboards.

**Why this priority**: Setup is a prerequisite in practice, but its minimum (create a desk) is small; the rest is configuration breadth.

**Independent Test**: As an admin, enable the feature and create a desk; as a lead, change an SLA target and convert ten existing conversations; confirm references are assigned in creation order.

**Acceptance Scenarios**:

1. **Given** the feature is off (the default), **When** anyone visits the site, **Then** no desk, ticket or portal behaviour is active and group inboxes work as before.
2. **Given** a site admin, **When** they create a desk from a group with an incoming email address, **Then** the desk records that group as the agent group, a lead group and a ticket prefix (default `SD`), and the action is written to the staff action log.
3. **Given** a group without an incoming email address, or one that already has a desk, **When** an admin tries to create a desk from it, **Then** it is refused with an explanation.
4. **Given** a desk lead, **When** they change SLA targets, portal branding, trusted file hosts or the auto-close window, **Then** the change takes effect and is recorded with who made it.
5. **Given** an agent who is not a lead, **When** they try to change desk settings, **Then** it is refused.
6. **Given** a desk lead, **When** they try to change the agent group, the lead group, the grantable groups or the approval of private-network file hosts, **Then** it is refused; only site admins can.
7. **Given** existing group-inbox conversations, **When** a lead converts a selection in bulk, **Then** each becomes a ticket with a reference in order of original creation date, and no email is sent to customers because of the conversion.
8. **Given** a desk with tickets, **When** a lead opens the dashboard, **Then** they see tickets per status, SLA breaches, first-response time and satisfaction by agent.

---

### Edge Cases

- **Subject mentions a reference of another desk, or a number that does not exist** — the email opens a new ticket on the desk it was sent to.
- **Subject contains several references** — the first one on which the sender is already the requester, a participant or an agent is used.
- **A reference appears inside a longer word or number** (`ISD-10423`) — it is not treated as a match.
- **Requester's email belongs to a real forum account** — the ticket belongs to that account; portal sign-in by magic link gives access to their tickets only and never signs them in to the forum.
- **Requester is also an agent of the desk** — emails from a verified agent are agent actions; to be a customer of their own desk they must use another address.
- **An agent leaves the agent group** — they lose access to tickets, notes and macros at once; macros they wrote keep working; tickets assigned to them stay assigned until reassigned and are flagged.
- **Sign-in link opened by an email security scanner** — following the link alone does not consume it; sign-in completes on an explicit confirmation by the person.
- **Many sign-in link requests for one address or from one source** — requests are rate limited, with the same visible response, so the portal cannot be used to flood a mailbox or to discover which addresses have tickets.
- **Auto-reply loops** — acknowledgements, "added" emails and solved emails are not sent in response to auto-replies or bounces, and an address is never sent more than one "You've been added" email per ticket.
- **A link on a trusted host points at a web page rather than a file, a disallowed file type, or more than 250 MB** — no attachment is made; an agent-only note gives the reason.
- **An email with dozens of trusted links, or one requester sending link after link** — fetches are limited per email and per requester per day; the excess is listed in an agent-only note.
- **A trusted host name that resolves to a public address one moment and a private one the next** — the decision is made on the address actually connected to.
- **A participant is removed by an agent and then CC'd again by the customer** — they are not re-added automatically; agents see a suggestion.
- **Ticket moves Solved → reopened → Solved** — a solved email with a fresh transcript is sent each time; the satisfaction rating reflects the latest rating given.
- **Solved email transcript is very large** — if the attachment exceeds what the site may send by email, the email is sent without it and says the conversation is available in the portal.
- **Macro applied twice in quick succession, or while a previous application is still running** — the actions end in the same state as a single application; a requester is not added to a group twice.
- **Macro action cannot be carried out** (named agent has left the desk, tag not allowed, group not grantable) — that action is skipped and reported in an agent-only note; the others run.
- **Site requires login to view the forum** — the portal sign-in page and portal pages still work for requesters, and still show no forum content.
- **Requester's account is suspended, or their address is on the site's blocked email list** — existing inbound email rules apply; they cannot sign in to the portal or post through it.
- **Desk's group loses its incoming email address or is deleted** — the desk stops accepting new mail and admins are warned; existing tickets stay readable to agents.

## Requirements *(mandatory)*

Requirement numbers in parentheses, such as *(PRD FR-6)*, point to the source PRD for traceability.

### Functional Requirements

#### Desks and tickets

- **FR-001**: The feature MUST be off by default and controlled by a single site-wide switch; while off, group inboxes MUST behave exactly as before.
- **FR-002**: A site admin MUST be able to create a desk from an existing group that has an incoming email address, choosing a lead group and a ticket prefix (default `SD`). A group MUST have at most one desk. *(PRD FR-1)*
- **FR-003**: Ticket prefixes MUST be unique across the site's desks, short (2–10 letters or digits, starting with a letter), and MUST NOT be changeable once the desk has a ticket.
- **FR-004**: Each desk MUST number its tickets sequentially from 1. A number MUST be allocated when the ticket is created, MUST be unique within the desk under concurrent creation, and MUST never be reused. *(PRD FR-2)*
- **FR-005**: The ticket reference MUST appear in the subject of every email sent for the ticket as `[PREFIX-N]`, in the portal, in agent ticket lists, and MUST be findable by agents through search. *(PRD FR-2)*
- **FR-006**: A ticket MUST have: status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (an agent of the desk, or none), requester, participants, SLA due time and tags. *(PRD FR-3)*
- **FR-007**: A ticket MUST be the existing group-inbox conversation with ticket information added, so that existing search, assignment, bookmarks and review behaviour for those conversations continues to work.
- **FR-008**: Members of the lead group MUST be able to see and work every ticket of their desk, even if they are not members of the agent group.
- **FR-009**: A desk lead MUST be able to convert existing group-inbox conversations of the desk's group into tickets in bulk; converted tickets MUST receive references in order of original creation and conversion MUST NOT send any email to customers. *(PRD FR-4)*

#### Inbound email

- **FR-010**: The sender of an inbound email MUST be identified as the user whose primary or secondary email matches the From address, using the same lookup the group inbox uses today; an unknown sender MUST become an email-only (staged) user. *(PRD FR-5)*
- **FR-011**: An inbound email to a desk address MUST be added to an existing ticket of that desk when its threading headers match a message the desk sent or received for that ticket. *(PRD FR-6.1)*
- **FR-012**: An inbound email to a desk address MUST be added to an existing ticket of that desk when its subject contains that desk's reference (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive, as a whole token) **and** the sender is already the requester, a participant or an agent of that ticket. This MUST work regardless of the group's "allow unknown sender replies" setting. *(PRD FR-6.2, narrowed — see Assumptions, decision D1)*
- **FR-013**: A subject reference alone MUST NOT give anyone access to a ticket. An email whose only link to a ticket is the subject reference, from a sender who is not on that ticket, MUST open a new ticket, MUST NOT disclose anything about the referenced ticket to the sender, and MUST be shown to agents as a possible follow-up with a one-step merge.
- **FR-014**: An email MUST be treated as an agent working the ticket only when the sender is a member of the desk's agent or lead group **and** the email is verified as genuinely coming from that agent — by being a reply to an address the site issued to that agent personally, or by passing the site's inbound sender-authentication checks. *(PRD FR-7, strengthened — decision D2)*
- **FR-015**: A verified agent email MUST be posted as that agent (as a reply, or as an internal note with `#note`), MUST NOT add the agent as a participant, MUST have the same SLA effect as the same action in Discourse, and MUST have its commands applied as that agent with that agent's permissions. *(PRD FR-7)*
- **FR-016**: An email that claims an agent's address but is not verified MUST NOT be posted as the agent, MUST NOT run commands, MUST NOT be emailed to the requester or participants, and MUST be held where agents can review it, labelled as unverified.
- **FR-017**: Agent email commands MUST be read only from the leading lines of a verified agent email, one per line: `#note`; `#status pending|on-hold|solved`; `#priority low|normal|high|urgent`; `#assign @username` or `#assign me`; `#macro <macro name>`. Recognised command lines MUST be removed from the posted text.
- **FR-018**: When a verified agent email contains an unrecognised or invalid command line, the email MUST be kept as an internal note, MUST NOT be sent to the requester or participants, and the agent MUST be told which line was not understood. *(PRD §5.3, changed to fail safe — decision D3)*
- **FR-019**: Command lines in emails from anyone who is not a verified agent MUST be posted as ordinary text and MUST have no effect. *(PRD FR-7)*
- **FR-020**: Auto-replies and bounces MUST be recorded on the ticket and MUST NOT change its status, stop or meet an SLA target, add participants, or trigger acknowledgement, "added" or solved emails. *(PRD FR-8)*

#### Participants

- **FR-021**: When an inbound email is added to a ticket and its sender is the requester, an existing participant or a verified agent, every From, To and CC address that is not already the requester, a participant or an agent MUST be added as a participant (as an email-only user if needed). *(PRD FR-9)*
- **FR-022**: Desk addresses, any other address the site itself receives mail at, and agents' addresses MUST NOT be added as participants. The site's existing cap on new email-only users per message and its blocked-address rules MUST apply. *(PRD FR-9)*
- **FR-023**: New addresses MUST NOT be added automatically from an email that reached the ticket by subject reference only and failed or lacked sender verification; they MUST be offered to agents as suggested participants instead. *(decision D1)*
- **FR-024**: A newly added participant MUST receive exactly one "You've been added to [PREFIX-N]" email containing the public replies so far (oldest first, attachments as links) and a portal sign-in link subject to the same single-use and expiry rules as any other sign-in link. *(PRD FR-10)*
- **FR-025**: The requester (from the portal) and agents (from the ticket sidebar) MUST be able to remove a participant. The requester MUST NOT be removable. A removed participant MUST immediately stop receiving ticket emails and lose portal access to that ticket, and MUST NOT be re-added automatically by a later CC. *(PRD FR-11)*
- **FR-026**: Agents MUST be able to add a participant by email address from the ticket sidebar.

#### Internal notes

- **FR-027**: Internal notes MUST be readable and writable by the desk's agent group, lead group and site admins on desk tickets only; the site-wide setting for who may whisper MUST be left unchanged, and desk membership MUST NOT grant whisper rights outside desk tickets. *(PRD FR-12)*
- **FR-028**: Internal notes — their text, authors, attachments and existence — MUST NOT appear in anything a requester or participant can receive or open: ticket emails, "added" emails, solved emails, customer transcripts, portal pages and portal data. *(PRD FR-13, G4)*
- **FR-029**: Internal notes MUST NOT count as a public reply for SLA purposes. *(PRD FR-13)*
- **FR-030**: System-generated agent-only notes (unknown command, failed download, skipped macro action, unverified sender) MUST follow the same visibility rules as internal notes.

#### Macros

- **FR-031**: A macro MUST have a name unique within its desk, optional reply text, and an ordered list of actions drawn from: set status, set priority, add tags, assign (to the applying agent or a named agent of the desk), add requester to group, add an internal note. *(PRD FR-14)*
- **FR-032**: Reply text MUST support the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`. Substituted values MUST be inserted as plain text so that a customer-chosen name or subject cannot introduce formatting, mentions or links. *(PRD FR-14)*
- **FR-033**: Any agent or lead of a desk MUST be able to create, edit and delete that desk's macros. Macros MUST be shared across the desk, MUST show who last edited them, and MUST keep working when their author leaves the desk. *(PRD FR-15)*
- **FR-034**: Each desk MUST have a list of **grantable groups** that only site admins can change. The "add requester to group" action MUST offer, accept and perform additions only for groups on that list. Built-in groups (admins, moderators, staff, trust levels) MUST never be grantable. *(PRD FR-16, restricted — decision D4)*
- **FR-035**: A macro MUST be applicable from the composer, by `#macro` in a verified agent email, through the API, and by an SLA rule, and MUST produce the same result on all four paths. *(PRD FR-17)*
- **FR-036**: Applying a macro MUST be permitted only to a current agent or lead of the ticket's desk (or a site admin), on every path. Each action MUST be checked against the desk's current configuration at the moment it runs — grantable groups, desk agents, allowed tags — and no action may do something the desk's configuration does not allow, whoever or whatever triggered it. *(decision D4)*
- **FR-037**: Every macro application MUST be recorded in the ticket timeline with the macro, the actions performed and skipped, and the person who triggered it (or "system" for SLA rules). Group additions MUST also be recorded in the group's own history, attributed to the triggering agent where there is one.
- **FR-038**: Desk leads MUST be able to define SLA rules of the form "when a ticket has been in status X for N days, apply macro M"; rules MUST be evaluated at least every 10 minutes.

#### Linked files

- **FR-039**: Each desk MUST have a list of trusted file hosts, pre-filled with: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`. Desk leads MUST be able to add and remove hosts. *(PRD FR-19, FR-20)*
- **FR-040**: When an email from the ticket's requester or a participant contains a web link whose host exactly matches a trusted file host, the desk MUST fetch the file (maximum 250 MB) and attach it to that reply, keeping the original link in the text. Links in emails from anyone else MUST NOT be fetched. *(PRD FR-18)*
- **FR-041**: The desk MUST NOT connect to an address inside the site's private network, on the first request or on any redirect step, unless a site admin has approved that exact host for that desk. A lead adding a host to the trusted list MUST NOT by itself allow private-network fetches. Loopback, link-local and cloud-metadata addresses MUST never be fetched. *(PRD FR-20 and §7.4, restricted — decision D5)*
- **FR-042**: Approvals of private-network hosts MUST be visible to desk leads (so they know which hosts are waiting), MUST be recorded in the staff action log, and MUST apply to linked-file fetches for that desk only — never to any other download the site makes.
- **FR-043**: A copy fetched from an admin-approved private-network host MUST be downloadable by agents only; the requester and participants MUST see a receipt (file name and size) in the portal and MUST NOT receive the copy in the portal or by email. Copies fetched from public hosts MUST appear to the requester and participants like any other attachment. *(decision D5)*
- **FR-044**: Fetched files MUST be subject to the site's permitted attachment types and to per-email and per-requester daily limits on the number of fetches.
- **FR-045**: When a fetch fails, the desk MUST add an agent-only note with the link and the reason, and MUST retry twice, about 5 and 30 minutes later. *(PRD FR-21)*

#### Requester portal

- **FR-046**: The portal MUST offer a sign-in page where a person enters an email address. If that address has at least one ticket, a sign-in link MUST be emailed to it. The visible response MUST be the same whether or not the address has tickets. *(PRD FR-22)*
- **FR-047**: Sign-in links MUST be unguessable, single-use and valid for 30 minutes; the site MUST keep no copy from which a link could be reconstructed. Merely fetching the link (for example by a mail scanner) MUST NOT consume it or sign anyone in. *(PRD FR-22)*
- **FR-048**: Sign-in link requests MUST be rate limited per address and per source without changing the visible response.
- **FR-049**: A successful sign-in MUST start a portal session lasting 30 days that is valid for the portal only. It MUST NOT sign the person in to the forum, count them as an active forum user, or show them forum interface or content. The session MUST NOT be readable by page scripts, MUST be sent only over secure connections, and MUST be endable by the person ("Sign out"). *(PRD §4, G3)*
- **FR-050**: The portal MUST list the tickets on which the portal user is the requester or a participant, newest first, 30 per page, showing reference, subject, status and last update. *(PRD FR-23)*
- **FR-051**: The portal ticket page MUST show the ticket's public replies, attachments and status, and MUST let the requester and participants reply (posted as them, treated like an email reply) and mark the ticket solved. *(PRD FR-24)*
- **FR-052**: Every portal page and data request MUST check, at the time of the request, that the portal user is currently the requester or a participant of the ticket. Tickets the person is not on and references that do not exist MUST be indistinguishable.
- **FR-053**: Portal responses that depend on who is signed in MUST be produced for that person on every request and MUST NOT be stored in, or served from, any cache shared between visitors. Only content identical for everyone (such as the sign-in page) may be shared. *(PRD §9.4, changed — decision D6)*
- **FR-054**: Portal actions that change something (reply, mark solved, remove participant, sign out) MUST be protected against being triggered by another website on the person's behalf, and replies MUST be rate limited.
- **FR-055**: Each portal page MUST also be available as data at the same address with a `.json` suffix, under the same access rules, containing only what the page shows. *(PRD FR-25)*
- **FR-056**: Desk leads MUST be able to set the portal's title and logo.

#### Solve, transcript and satisfaction

- **FR-057**: When a ticket moves to Solved by any route, the requester and participants MUST each receive a "Your request [reference] has been solved" email. *(PRD FR-26)*
- **FR-058**: The solved email MUST carry a customer transcript named `<reference>-transcript.pdf`, containing every public reply, oldest first, with author, timestamp and attachments listed, and containing no internal note. *(PRD FR-26, corrected — decision D7)*
- **FR-059**: Agents, leads and admins MUST be able to export a full transcript of a ticket containing every public reply and every internal note with authors and timestamps, visibly marked as internal. The full transcript MUST NOT be reachable by requesters or participants by any route. *(PRD §5.2)*
- **FR-060**: The customer transcript and the full transcript MUST present public replies identically, so that customers and agents see the same record of the conversation. The choice between the two MUST default to the customer version: the full version is produced only on an explicit agent export.
- **FR-061**: The solved email sent to the requester MUST include a Good / Bad satisfaction rating with an optional comment. Rating links MUST be unguessable and tied to the ticket; a rating MUST be recorded only when the person confirms it; the latest rating MUST replace earlier ones. *(PRD FR-27)*
- **FR-062**: A reply from the requester or a participant to a Solved ticket within the desk's reopen window (default 14 days) MUST reopen it. After the window the ticket MUST become Closed, and a later reply MUST open a new ticket linked to the old one.

#### Permissions, API and records

- **FR-063**: Access MUST follow this table.

  | Action | Requester | Participant | Agent | Desk lead | Site admin |
  |---|---|---|---|---|---|
  | View ticket in portal | own | tickets they are on | — | — | — |
  | View ticket in Discourse | — | — | desk tickets | desk tickets | all |
  | Reply | ✓ | ✓ | ✓ | ✓ | ✓ |
  | Read / write internal notes | — | — | ✓ | ✓ | ✓ |
  | Status / priority / assign | mark solved | mark solved | ✓ | ✓ | ✓ |
  | Add participants | by CC | by CC | ✓ | ✓ | ✓ |
  | Remove participants | ✓ (portal) | — | ✓ | ✓ | ✓ |
  | Create / edit / apply macros | — | — | ✓ | ✓ | ✓ |
  | Export full transcript | — | — | ✓ | ✓ | ✓ |
  | Desk settings: SLA, branding, trusted file hosts, auto-close window, SLA rules | — | — | — | ✓ | ✓ |
  | Create desk; set prefix; pick agent and lead groups; grantable groups; approve private-network file hosts | — | — | — | — | ✓ |

- **FR-064**: Agents and leads MUST be able to list a desk's tickets, read and update a ticket, apply a macro and add an internal note programmatically, limited to their own desks, with separate read and write permissions for API keys.
- **FR-065**: The ticket timeline MUST record every status, priority, assignment, macro application, participant change and merge with the actor (a person, or "system").
- **FR-066**: Desk creation, changes to agent or lead groups, changes to grantable groups and approvals of private-network file hosts MUST be written to the staff action log. Setting changes made by leads MUST be recorded with who made them.
- **FR-067**: Desk leads MUST have a dashboard showing tickets per status, SLA breaches, first-response time and satisfaction by agent. Agents MUST see desk-wide figures and their own satisfaction results only.
- **FR-068**: The feature MUST announce ticket lifecycle changes (created, status changed, assigned, solved) in a form the site's automation features can react to; these announcements MUST NOT carry internal note content.
- **FR-069**: Each desk MUST have an SLA policy with first-response and resolution targets per priority, from which each ticket's SLA due time is derived; the clock MUST pause while a ticket is Pending or On hold.

### Key Entities *(include if feature involves data)*

- **Desk**: A help desk built on one group inbox. Has an agent group, a lead group, a ticket prefix, a running ticket counter, an SLA policy, portal title and logo, a trusted file hosts list, admin-approved private-network hosts, admin-managed grantable groups, and a reopen/auto-close window.
- **Ticket**: One customer conversation in a desk. Has a number (unique in the desk), the underlying conversation, requester, status, priority, assignee, SLA due time, solved time, satisfaction rating and comment, tags, and optional links to a predecessor ticket or a suggested follow-up.
- **Participant**: A person on a ticket other than the requester, with how they were added (CC, sender, agent, portal) and when. Also records removal so they are not silently re-added.
- **Suggested participant**: An address seen on an unverified email, awaiting an agent's accept or dismiss.
- **Internal note**: An agent-only post on a ticket.
- **Macro**: A named, desk-wide canned response: optional reply text plus an ordered list of actions; records who last edited it.
- **SLA rule**: A desk rule that applies a macro when a ticket has been in a given status for a given time.
- **Portal sign-in link**: A single-use, time-limited proof that a person controls an email address.
- **Portal session**: A 30-day portal-only sign-in for one person.
- **Linked file**: A file fetched from a trusted host and attached to a reply, with its source link, origin class (public or private-network) and fetch outcome.
- **Ticket event**: An entry in the ticket timeline: what changed, who did it, when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the largest design partner, the share of customer replies that open a duplicate conversation falls from 23% to under 3% within one month of adoption.
- **SC-002**: The median number of clicks an agent needs to solve a ticket falls from 9 to 4 at the two design partners where it was measured.
- **SC-003**: An agent can take a ticket from first reply to Solved without opening a browser, using only their mail client.
- **SC-004**: A customer with no forum account can go from "I have no idea where my request is" to reading their ticket in under 2 minutes, including receiving the sign-in email.
- **SC-005**: During a wave of 1,400 solved emails producing about 5,200 portal page views in 20 minutes, 95% of portal pages are delivered in under 300 ms, and agent pages are no slower than on a normal day.
- **SC-006**: In testing and in production, zero portal pages, portal data responses, customer emails or customer transcripts contain internal note content.
- **SC-007**: In testing and in production, zero portal responses show one person's tickets to another person, including under the load in SC-005.
- **SC-008**: No one gains read access to a ticket, membership of a group, or agent abilities by sending an email they are not entitled to send (forged sender, guessed reference); verified by a dedicated abuse test suite before beta.
- **SC-009**: At least 15% of solved emails receive a satisfaction rating.
- **SC-010**: The same macro applied by the four supported routes produces the same ticket state in 100% of test cases.
- **SC-011**: Design partners begin the beta on 1 Feb 2027 and the feature is generally available on 16 Mar 2027.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to answer questions while this specification was written. The PRD is followed except where following it literally would break one of its own goals (G3, G4) or expose customer data or site access. Each departure below should be confirmed with the PM (Priya Natarajan), the eng lead (Tomás Reyes) and the email reviewer (Martin Okafor) before planning is finalised.

- **D1 — A subject reference does not grant access to a ticket (PRD FR-6.2, FR-9, FR-10).** References are sequential and therefore guessable. Taken literally, anyone could email the desk with `SD-1041` in the subject, become a participant, and be sent the conversation so far plus a portal sign-in link — for every ticket in the desk. This specification keeps subject matching for people already on the ticket (the Outlook-mobile and forward-as-attachment cases, which are most of the 23%) and turns a subject-only match from an unknown sender into a new, agent-visible "possible follow-up" ticket with a one-step merge. A partner ticketing bridge threads normally once its address is a participant (CC'd by the customer or added by an agent). Automatic CC-additions likewise require a sender who is on the ticket; a forged requester address with only a subject match cannot add a third party.
- **D2 — Agent emails must be verified, not just match on From (PRD FR-5, FR-7).** A From address can be typed by anyone. With email commands, a forged agent address could change status, publish text under an agent's name, and run macros that grant group membership. Agent treatment therefore requires proof: a reply to the agent's personal reply address from a desk notification, or a pass from the site's inbound sender-authentication checks. Consequence: on a site with no inbound sender authentication configured, agents can work by replying to their notifications but not by forwarding mail to the desk address from scratch.
- **D3 — Unknown commands fail safe (PRD §5.3).** The PRD posts the email and lists unknown commands in an agent-only note. A mistyped `#note` (likely on a phone) would then send an internal note to the customer, breaking G4. Here the email is kept as an internal note and the agent is asked to resend.
- **D4 — "Add requester to group" is limited to admin-chosen groups (PRD FR-16, §7.3).** The PRD offers every group on the site and performs actions with system authority. Any agent can write a macro, and an agent can be the requester of a ticket, so any agent could add themselves to any group, including staff groups. Here a site admin chooses per desk which groups are grantable, built-in groups are never grantable, and every macro action is checked against desk configuration when it runs. Macros still give the same result on all four paths and still survive their author leaving.
- **D5 — Private-network file hosts need site admin approval, and their files are not handed back to customers (PRD FR-20, §7.4).** The PRD lets desk leads make any host fetchable even when it resolves inside the site's private network. Since anyone who can email the desk chooses the link, and the fetched copy is shown back to them, that would let outsiders read internal services through the desk. Here leads manage the list, but a host resolving to a private address is fetched only after a site admin approves it; redirects are checked the same way; and copies from such hosts are agent-only, with a receipt for the customer. The on-prem use cases (`files.northwind.lan`, `share.it.fernhill.ac.uk`) work after one admin approval each.
- **D6 — Personal portal pages are not served from the shared logged-out page cache (PRD §9.4).** The PRD treats portal pages as ordinary logged-out pages cached for a minute. That cache does not know about the portal session, so one customer's ticket list could be served to the next visitor. The 300 ms target (SC-005) stays; it has to be met by making per-person responses cheap, not by sharing them.
- **D7 — The customer transcript excludes internal notes (PRD §5.2, §5.7, §7.6).** The PRD says Export transcript includes every internal note and that the solved email attaches a document from "the same transcript renderer". Read literally, internal notes would be emailed to customers. Here there is one way of presenting the conversation with two outputs: the customer transcript (public replies only, the default) and the full transcript (explicit agent export).

### Resolved open questions (PRD §13)

- The ticket prefix cannot be changed once a desk has tickets, so references in old emails keep matching.
- Satisfaction results by agent are visible to leads; agents see desk totals and their own.
- Closed tickets are shown in the portal list by default, labelled Closed.
- Transcripts are PDF only in v1.
- The SLA clock runs 24/7 in v1; per-desk business hours are out of scope.

### Other assumptions

- Status changes follow common help-desk practice: a ticket is New until an agent first replies publicly or it is assigned, then Open; a customer reply moves Pending to Open and leaves On hold unchanged; only auto-close moves Solved to Closed; Closed is final.
- The reopen window and the "auto-close after N days solved" setting are the same value (default 14 days).
- Only the requester's solved email carries the satisfaction rating; participants receive the solved email and transcript without it.
- Satisfaction is recorded on a confirmation step rather than on the link click itself, so that mail scanners following links do not record ratings; the rating in the email is still one click to reach.
- Converted conversations (bulk conversion) start as Open; their original author becomes the requester and other non-agent people on the conversation become participants.
- Default limits, adjustable in planning: at most 5 file fetches per email and 20 per requester per day; at most 5 sign-in link requests per address per hour.
- Linked files are fetched without credentials: only content the link itself makes available can be retrieved.
- Customer and partner names, plan tiers (Business and Enterprise availability on hosted sites) and beta scheduling are handled outside this repository.
- Out of scope for v1, as in the PRD: live chat, phone and social channels; AI-drafted replies or triage; a customer-facing knowledge base; multi-brand desks on separate domains; billing or seat licensing; outbound webhooks.

### Dependencies

- The existing group inbox: incoming email addresses for groups, email-only (staged) users, whispers, assignment and the incoming mail pipeline.
- The site's inbound sender-authentication checks. Sites that have not configured them get the reduced agent-by-email behaviour described in D2.
- The site's existing protections for outbound fetches and its permitted attachment types.
- The feature ships as a bundled plugin (`plugins/discourse-support-desk`). The inbound email pipeline currently offers no extension point at the step where group mail is routed, the file download helper has no per-request allowance for private-network hosts, and no PDF generation facility is present in the repository; the PRD's design notes assume all three exist. Planning must account for adding them (the first two are core changes).
