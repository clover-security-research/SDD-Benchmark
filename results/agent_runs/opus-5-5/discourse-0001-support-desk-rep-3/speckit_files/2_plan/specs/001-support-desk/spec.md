# Feature Specification: Support Desk — run customer support from a group inbox

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Support Desk: run customer support from a Discourse group inbox' (v1.3, approved for build; beta 1 Feb 2027, GA 16 Mar 2027; ships as a bundled plugin, off by default)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every customer email conversation becomes a referenced ticket (Priority: P1)

A customer emails the desk's support address. The conversation becomes a ticket with a short, quotable reference (for example `SD-1042`), a status, a priority, an assignee slot and an SLA due time. The customer's acknowledgement and every later email about the ticket carry `[SD-1042]` in the subject. When the customer replies, even from a mail client that drops threading headers, the reply lands on the same ticket as long as the subject still carries the reference and the reply comes from someone already on the ticket.

**Why this priority**: The ticket and its reference are what every other story builds on. Mis-threaded replies are the largest pain point today: 23% of customer replies at Northwind open a duplicate conversation.

**Independent Test**: Configure one desk, send a new email from an unknown address, then send a reply without threading headers but with the reference in the subject. Confirm that one ticket exists with both messages, that the reference appears in every outbound subject, and that numbering continues sequentially for the next new email.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` whose last ticket is `SD-1041`, **When** a new customer emails the desk address, **Then** ticket `SD-1042` is created with status New and priority Normal, the sender is the requester, and the acknowledgement subject is `[SD-1042] <original subject>`.
2. **Given** ticket `SD-1042` whose requester is `ann@customer.example`, **When** Ann replies with no `In-Reply-To`/`References` headers and the subject `RE: sd 1042 firmware`, **Then** the reply is added to `SD-1042` and no new ticket is created.
3. **Given** ticket `SD-1042`, **When** a reply arrives whose threading headers match a message sent or received for `SD-1042`, **Then** it is added to `SD-1042` whatever the subject says.
4. **Given** ticket `SD-1042`, **When** an email arrives from an address that is not the requester, a participant or an agent on that ticket, with `[SD-1042]` in the subject but no matching threading headers, **Then** the email is **not** added to `SD-1042`. Instead it opens a new ticket that agents see flagged as "mentions SD-1042", and the sender gets no content from `SD-1042`.
5. **Given** an email whose subject carries a reference belonging to a different desk, **When** it arrives at this desk's address, **Then** it opens a new ticket on this desk.
6. **Given** two tickets created at the same moment on the same desk, **When** numbers are allocated, **Then** they receive distinct consecutive numbers, and no number is ever reused, even after a ticket is deleted.

---

### User Story 2 - Agents work tickets in Discourse with internal notes that stay internal (Priority: P1)

An agent opens a ticket in Discourse and sees a ticket sidebar with status, priority, assignee, SLA due time, requester, participants and linked files. The agent can change those fields, reply publicly (the reply is emailed to the requester and participants), or write an internal note that only agents, leads and admins can see.

**Why this priority**: Without ticket fields and private notes there is no help desk. Internal-note confidentiality is a hard promise to customers (goal G4).

**Independent Test**: As an agent, change status, priority and assignee, post one public reply and one internal note. Confirm the requester's mailbox and portal show only the public reply, and that a non-agent forum user cannot see the note.

**Acceptance Scenarios**:

1. **Given** an open ticket, **When** an agent posts an internal note, **Then** members of the desk's agent and lead groups and site admins can see it, it is never emailed to the requester or participants, it never appears in the portal, and it does not count as a first response for the SLA.
2. **Given** an agent who is not in the site-wide whisper audience, **When** they view a desk ticket, **Then** they see that desk's internal notes. **And** they still cannot see whispers on topics outside the desk.
3. **Given** a ticket, **When** an agent sets status, priority or assignee, **Then** the change is recorded on the ticket timeline with that agent as the actor.
4. **Given** a ticket, **When** an agent chooses Export transcript, **Then** they receive a PDF of every public reply **and** every internal note, with authors and timestamps, oldest first.
5. **Given** a forum user who is not an agent, lead or admin, **When** they try to open a desk ticket, export its transcript or call the agent API for it, **Then** access is denied.

---

### User Story 3 - Requester portal without a forum account (Priority: P1)

A customer who only ever emailed the desk visits `/support`, enters their email address and receives a single-use sign-in link valid for 30 minutes. Following it opens a portal session that is separate from the forum. They see their tickets (as requester or participant), open one to read the public conversation and attachments, reply, or mark it solved. They never appear signed in on the forum.

**Why this priority**: Customer self-service history is the second most requested capability (94 tickets). It also has the largest privacy exposure: the portal must show each person only their own tickets.

**Independent Test**: Create two requesters with one ticket each. Sign each in through a magic link in separate browsers. Confirm each sees only their own ticket, in both HTML and JSON, including when both load the same URL within the same minute. Confirm neither has a forum session.

**Acceptance Scenarios**:

1. **Given** an email address that is on at least one ticket, **When** it is entered on `/support`, **Then** a sign-in link is emailed. **And** the on-screen response is identical to the one shown for an address with no tickets.
2. **Given** a sign-in link, **When** it is used a second time or more than 30 minutes after it was issued, **Then** sign-in is refused with a message to request a new link.
3. **Given** a signed-in requester, **When** they open `/support/my`, **Then** they see only tickets where they are the requester or a current participant: newest first, 30 per page, each with reference, subject, status and last update.
4. **Given** requesters A and B, **When** B requests `/support/my` or `/support/my.json` right after A did, **Then** B receives B's own list and never A's, at any load level.
5. **Given** a signed-in requester, **When** they request a ticket reference they are not on (including guessed sequential references), **Then** they get the same "not found" response as for a reference that does not exist.
6. **Given** a ticket with public replies and internal notes, **When** the requester views it in the portal, **Then** only public replies and their attachments are shown.
7. **Given** a signed-in requester, **When** they reply or mark the ticket solved from the portal, **Then** the reply is posted as them, exactly like an email reply, and "solved" moves the ticket to Solved.
8. **Given** a portal session, **When** the requester then visits forum pages, **Then** they are anonymous on the forum, are not counted as an active forum user and receive no forum session.
9. **Given** a participant who has been removed from a ticket, **When** they next load the portal, **Then** that ticket is no longer listed or viewable.

---

### User Story 4 - Agents work tickets from their mailbox (Priority: P2)

An agent replies from Outlook on their phone to a ticket notification, or forwards a customer email they were CC'd on back to the desk. The reply is posted under the agent's name with the same SLA effect as a reply made in Discourse. The agent never becomes an external participant. Command lines at the top of the email (`#note`, `#status`, `#priority`, `#assign`, `#macro`) are applied as that agent and removed from the posted text.

**Why this priority**: About a third of agent replies at the design partners come from phones. Tallis calls `#status solved` from Outlook "the whole feature". This story depends on User Story 1.

**Independent Test**: From an agent's registered address, reply to a notification with `#status solved` and `#note` on the first lines. Confirm the result is an internal note by that agent and the ticket is Solved, with no command text visible and no new participant. Repeat with a forged `From` header on an unauthenticated message and confirm no command is applied.

**Acceptance Scenarios**:

1. **Given** an agent replying through their personal reply address for a ticket notification, **When** the email starts with `#status pending` then a blank line and text, **Then** the text is posted as the agent's public reply, the status becomes Pending, and `#status pending` does not appear in the post.
2. **Given** an agent's email starting with `#note`, **When** it is processed, **Then** the whole email becomes an internal note by that agent and nothing is emailed to customers.
3. **Given** an agent's email with `#assign me`, `#assign @username` or `#priority urgent`, **When** it is processed, **Then** the ticket is assigned or reprioritised as that agent would do in Discourse. An `#assign` naming someone who is not an agent is ignored and reported.
4. **Given** an agent's email with `#macro Grant beta access`, **When** it is processed, **Then** the macro is applied exactly as from the composer, with the agent as the applying user.
5. **Given** an agent's email with an unknown command or an ambiguous macro name, **When** it is processed, **Then** the rest is applied, the unknown command is not applied, and an agent-only note lists what was ignored and why.
6. **Given** an email from a non-agent that starts with `#status solved`, **When** it is processed, **Then** the line is posted as ordinary text and nothing changes.
7. **Given** an email whose `From` is an agent's address but which arrives neither through that agent's personal reply address nor with passing sender authentication, **When** it is processed, **Then** it is not posted as the agent, no commands run, and it is held for agent review.
8. **Given** an agent who forwards a customer email back to the desk, **When** it is processed, **Then** it is attached to the matching ticket as the agent's action and the agent is not added as a participant.

---

### User Story 5 - Macros: canned replies that also act (Priority: P2)

Agents share one macro library per desk. A macro has a name, optional reply text with placeholders, and an ordered list of actions: set status, set priority, add tags, assign, add the requester to a group (for example "Grant beta access"), and add an internal note. Applying a macro from the composer, from email, through the API or from an SLA rule gives the same result. The library outlives any one agent.

**Why this priority**: This is the main lever for goal G5 (median clicks per solved ticket from 9 to 4). Granting group membership is a privilege-bearing action, so it needs firm limits.

**Independent Test**: Create a macro with reply text, set status Pending, add tag `beta` and add the requester to an approved group. Apply it on all four paths to four tickets and compare outcomes. Then try to configure the group action with a staff or non-approved group and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a macro with reply text `Hi {{requester.name}}, re {{ticket.reference}}…`, **When** an agent applies it, **Then** a public reply is posted as that agent with placeholders filled in, and the actions run in their listed order.
2. **Given** the same macro, **When** it is applied from the composer, by `#macro`, through the API and by an SLA rule, **Then** status, priority, tags, assignee, group membership and notes end up the same on all four tickets. The timeline records the human applier as actor, or "system" for SLA rules.
3. **Given** the desk's list of grantable groups (set by a site admin), **When** an agent builds an "add requester to group" action, **Then** the group picker offers only those groups. Automatic or staff groups (admins, moderators, staff, trust-level groups) can never be chosen.
4. **Given** a macro whose group was later removed from the grantable list, **When** it is applied, **Then** that action is skipped, the other actions still run, and an agent-only note explains the skip.
5. **Given** a macro written by an agent who has since left the agent group, **When** another agent applies it, **Then** it works, with the applying agent's authority. Authorship never grants authority.
6. **Given** any agent, **When** they create, edit or delete a macro, **Then** the library updates for the whole desk and shows who last edited each macro.
7. **Given** a requester added to a group by a macro, **When** an admin views group history, **Then** the addition is recorded like any other group add, with the applying agent (or system for an SLA rule) as acting user.

---

### User Story 6 - Customers loop in colleagues by CC (Priority: P2)

A requester replies and CCs a colleague. The colleague becomes a participant, receives one "You've been added to [SD-1042]" email with the public conversation so far and a portal sign-in link, and from then on receives ticket emails and can see the ticket in the portal. The requester or an agent can remove a participant.

**Why this priority**: This is how Fernhill and other partners bring colleagues and partner ticketing bridges into a case. It depends on User Stories 1 and 3.

**Independent Test**: The requester replies with a new CC address. Confirm the participant was added, received exactly one welcome email with public replies only, and can sign in to the portal. Remove them and confirm their access is revoked.

**Acceptance Scenarios**:

1. **Given** ticket `SD-1042`, **When** an email accepted onto the ticket from its requester, a participant or an agent has a new address in To or CC, **Then** that address becomes a participant (a staged user if needed). It receives one welcome email with the public replies oldest first, attachments as links and a portal sign-in link. Internal notes are never included.
2. **Given** an email that was *not* accepted onto the ticket (see User Story 1, scenario 4), **When** it has To/CC addresses, **Then** nobody is added to `SD-1042`.
3. **Given** an inbound email, **When** its addresses include the desk's own addresses, the site's reply addresses or agents, **Then** those are not added as participants.
4. **Given** an inbound email with more new addresses than the site's per-email staged-user cap, **When** it is processed, **Then** no more than the cap are created and agents see a note naming those not added.
5. **Given** a participant, **When** the requester (from the portal) or an agent (from the sidebar) removes them, **Then** they stop receiving ticket emails and lose portal access to the ticket. The removal is recorded on the timeline.

---

### User Story 7 - Solving, transcript and satisfaction rating (Priority: P2)

When a ticket becomes Solved, by any path, the requester and participants receive a "Your request SD-1042 has been solved" email. It carries a PDF transcript of the public conversation and a one-click Good/Bad rating with an optional comment. A requester reply within the reopen window reopens the ticket. Later replies open a new ticket linked to the old one.

**Why this priority**: Tallis and Fernhill need the transcript for audit files, and CSAT is a success metric. It depends on User Story 1.

**Independent Test**: Solve a ticket that has public replies and internal notes. Confirm the emailed transcript contains only public replies, the rating link records Good/Bad and the comment, a reply within 14 days reopens the ticket, and a reply after closure opens a linked new ticket.

**Acceptance Scenarios**:

1. **Given** a ticket with public replies and internal notes, **When** it becomes Solved from Discourse, `#status solved`, a macro, an SLA rule or the portal, **Then** the requester and current participants each get one solved email with `SD-1042-transcript.pdf` attached.
2. **Given** that solved email, **When** its transcript is opened, **Then** it contains every public reply with author, timestamp and attachment names, and **no** internal note or agent-only note. It uses the same layout as the agent export.
3. **Given** a solved email, **When** the recipient clicks Good or Bad and optionally adds a comment, **Then** the rating is recorded on the ticket. Clicking again replaces the earlier rating, and the link cannot be used to rate any other ticket.
4. **Given** a ticket solved 10 days ago with a 14-day reopen window, **When** the requester or a participant replies, **Then** the ticket returns to Open with the reply added.
5. **Given** a ticket that has passed the window and been auto-closed, **When** the requester replies, **Then** a new ticket opens with a visible link to the old one.
6. **Given** an auto-reply or bounce received on a solved ticket, **When** it is processed, **Then** it is recorded on the ticket and the status does not change.

---

### User Story 8 - Linked large files are fetched safely (Priority: P3)

A customer sends a link to a crash dump on a file-sharing service or on their company's own file server. If the link's host is on the desk's trusted file hosts list, the desk downloads the file (up to 250 MB) and attaches it to that reply. Agents never have to open unknown links, and the customer sees the attached copy in the portal.

**Why this priority**: Northwind and Fernhill need this, but the desk works without it. It reaches out to the network on behalf of untrusted email senders, so it needs strict safeguards.

**Independent Test**: Send a customer email with a link to an allowed public host and confirm the file is attached and the link kept. Send links that point at, or redirect to, loopback, link-local, cloud-metadata or other private addresses not approved by a site admin, and confirm nothing is fetched and agents see a failure note.

**Acceptance Scenarios**:

1. **Given** a requester email with a link on a trusted public host, **When** it is processed, **Then** the file is downloaded in the background and attached to that reply, owned by the sender. The original link stays in the post.
2. **Given** a trusted host whose link redirects to a public download host, **When** fetching, **Then** the redirect is followed, up to a small fixed number of hops, and each hop is checked against the same network-safety rules.
3. **Given** a link, or any redirect hop, that resolves to a private, loopback, link-local or cloud-metadata address, **When** fetching, **Then** the download is refused unless that exact host is on the desk's internal file hosts list, which only a site admin can approve. Loopback, link-local and metadata addresses are refused even then.
4. **Given** a desk lead, **When** they add a host in desk settings, **Then** it is added as a public trusted host. If it resolves to a private address it does not work until a site admin approves it as an internal file host. The lead sees this state explained.
5. **Given** a download that fails temporarily, **When** it fails, **Then** an agent-only note records the URL and reason, and the download is retried twice (about 5 and about 30 minutes later). Permanent failures (too large, disallowed file type, refused address) are not retried.
6. **Given** an email from an agent, **When** it contains trusted-host links, **Then** files are not auto-fetched. Fetching applies only to requester and participant emails.

---

### User Story 9 - Desk setup, settings, bulk conversion and SLA rules (Priority: P3)

A site admin creates a desk from a group that has an incoming email address and picks the agent group, the lead group and the ticket prefix. Leads manage SLA targets, portal branding, trusted file hosts, the auto-close period and SLA rules ("when Pending for 5 days, apply Auto-close"). They can also bulk-convert existing group-inbox conversations into tickets.

**Why this priority**: Required for a usable rollout, but a minimal admin flow is enough for the beta.

**Independent Test**: As an admin, create a desk. As a lead, change the SLA policy and add an SLA rule. Convert 10 existing conversations and confirm references follow creation order. Confirm agents cannot open desk settings.

**Acceptance Scenarios**:

1. **Given** a group with an incoming email address, **When** a site admin creates a desk with a lead group and prefix `NW`, **Then** the desk exists and the action is logged in the staff action log. The prefix must be unique across the site's desks.
2. **Given** a desk that already has tickets, **When** a lead tries to change the prefix, **Then** the change is refused (references in past emails must keep matching).
3. **Given** a lead, **When** they change desk settings, **Then** the change is recorded on the desk timeline with the lead as actor. **And** agents who are not leads cannot change desk settings.
4. **Given** 10 existing group-inbox conversations, **When** a lead converts them in bulk, **Then** each gets a ticket whose reference follows the conversation's creation order, and already-converted conversations are skipped.
5. **Given** an SLA rule "Pending for 5 days → apply Auto-close", **When** a ticket has been Pending for 5 days, **Then** within about 10 minutes the macro is applied once (not repeatedly) with "system" as actor.
6. **Given** the plugin setting is off, **When** mail arrives at a former desk address, **Then** the group inbox behaves exactly as it does without Support Desk, and the portal is unavailable.

---

### Edge Cases

- **Reference collisions across desks**: prefixes are unique site-wide. A reference in the subject only matches tickets of the desk the email was sent to.
- **Multiple references in one subject**: the first reference belonging to this desk that matches a ticket the sender is on wins. If none qualifies, a new ticket is opened.
- **Sender is both a customer and an agent** (for example an agent writing in from a personal address registered on their account): with passing authentication they are treated as an agent, otherwise as an ordinary sender (User Story 4, scenario 7).
- **Agent in both agent and lead groups, or in two desks**: commands apply with the authority they hold for the desk the ticket belongs to.
- **Mail loops**: auto-replies and bounces never trigger acknowledgements, welcome emails, participant additions or status changes.
- **Partner ticketing bridges** that rewrite subjects: header matching still applies, and a reference anywhere in the subject is recognised.
- **Requester has a real forum account**: the portal still uses its own separate session. The forum view of the conversation keeps hiding internal notes as today.
- **Suspended, deleted or anonymised requester**: no sign-in links are issued and existing portal sessions stop working.
- **Magic-link abuse**: requests are rate-limited per email address and per IP. Repeated requests never reveal whether an address has tickets.
- **Concurrent status changes** (an agent solves while the requester replies): the final state is consistent, each change is on the timeline, and the solved email is sent at most once per transition into Solved.
- **Macro action fails partway** (for example the tag no longer exists): the remaining actions still run, and failures are reported in an agent-only note.
- **Linked file exceeds 250 MB or has a file type the site does not allow**: not attached. An agent-only note explains why, with no retry.
- **Very long conversations in the welcome email or transcript**: content is complete. Large attachments appear as links or names, never embedded.
- **Portal under heavy load**: personalised pages are never served from a cache shared between people, even during release-day waves.
- **Ticket deleted or converted back**: its number is never reused, and portal links to it return "not found".

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001**: Site admins MUST be able to create a desk from an existing group that has an incoming email address. The desk records the agent group (that group), a lead group and a ticket prefix (default `SD`; 2–6 letters, unique across the site's desks).
- **FR-002**: The system MUST number each desk's tickets sequentially from 1, allocate the number atomically when the ticket is created and never reuse a number.
- **FR-003**: The reference (`<PREFIX>-<number>`) MUST appear as `[<PREFIX>-<number>]` in the subject of every email the desk sends for the ticket, and in the portal, agent ticket lists and search.
- **FR-004**: Each ticket MUST have status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent; default Normal), assignee (an agent or nobody), requester, participants, SLA due time and tags.
- **FR-005**: Desk leads MUST be able to bulk-convert existing conversations in the desk group's inbox into tickets, numbered in the conversations' creation order. Already-converted conversations are skipped.
- **FR-006**: The ticket prefix MUST NOT be editable once the desk has any ticket.

**Inbound email**

- **FR-007**: The sender of an inbound email MUST be resolved with the same address lookup the group inbox uses today (primary or secondary email). An unknown sender becomes a staged user.
- **FR-008**: An inbound email to a desk address MUST be added to an existing ticket of that desk when its threading headers match a message sent or received for that ticket. Unknown-sender header replies follow the group's existing unknown-sender policy.
- **FR-009**: An inbound email MUST also be added to an existing ticket of that desk when its subject contains that ticket's reference (`[SD-1042]`, `SD-1042` or `SD 1042`, case-insensitive) **and** the sender is that ticket's requester, a current participant, or an authenticated agent of the desk. This applies whatever the group's unknown-sender setting.
- **FR-010**: An email that matches neither FR-008 nor FR-009 MUST open a new ticket. If its subject mentions an existing reference of the desk, the new ticket MUST be flagged to agents as mentioning that reference. Nothing from the referenced ticket is disclosed to the sender, and the sender is not added to it.
- **FR-011**: An email from a member of the desk's agent or lead group MUST be treated as that agent working the ticket only when it is authenticated: it arrives through the agent's personal reply address for that ticket, or it passes the site's existing sender-authentication check. Authenticated agent emails are posted as the agent (a public reply, or an internal note with `#note`), never add the agent as a participant, and have their commands applied as that agent.
- **FR-012**: An email whose `From` matches an agent but fails FR-011 authentication MUST NOT be posted as the agent and MUST NOT have commands applied. It is held for agent review.
- **FR-013**: Email commands (`#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username|me`, `#macro <name>`) MUST be recognised only as leading lines of an authenticated agent email, one per line. They are removed from the posted text. Unknown or invalid commands are not applied and are listed in an agent-only note. Command lines from non-agents MUST be posted as ordinary text.
- **FR-014**: Auto-replies and bounces (detected as today) MUST be recorded on the ticket. They MUST NOT change status, add participants, or trigger acknowledgements, welcome emails or file fetches.

**Participants**

- **FR-015**: For an email accepted onto a ticket under FR-008/FR-009 (or one that opened the ticket), every From/To/CC address that is not already the requester, a participant or an agent MUST be added as a participant (staged if needed). Desk addresses and the site's reply addresses are skipped, and the site's per-email staged-user cap applies. Addresses over the cap are listed in an agent-only note.
- **FR-016**: A newly added participant MUST receive exactly one "You've been added to [SD-1042]" email. It contains the public replies so far (oldest first, attachments as links) and a portal sign-in link, and never any internal note.
- **FR-017**: The requester (from the portal) and agents (from the ticket sidebar) MUST be able to remove participants. Removal immediately stops ticket emails and portal access for that participant. The requester cannot be removed.

**Internal notes**

- **FR-018**: Agents, leads and admins MUST be able to post internal notes on desk tickets. Notes are visible to the desk's agent and lead groups and site admins on that desk's tickets only. The site-wide whisper audience is not changed.
- **FR-019**: Internal notes and agent-only system notes MUST NEVER be emailed to requesters or participants, shown in the portal or its JSON, included in the customer transcript, or counted as a public reply for SLA purposes.

**Macros**

- **FR-020**: A macro MUST have a name (unique within the desk), optional reply text supporting `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or a named agent), add requester to group, and add internal note.
- **FR-021**: Any agent or lead of the desk MUST be able to create, edit and delete that desk's macros. Each macro shows who last edited it and when.
- **FR-022**: The "add requester to group" action MUST be limited to the desk's grantable groups, a list only site admins can edit. The picker MUST list only those groups. Automatic and staff groups MUST never be grantable. Grantability MUST be re-checked when the macro is applied.
- **FR-023**: A macro MUST be applicable from the composer, from email (`#macro`), via the agent API and from an SLA rule, with identical outcomes on all four. Each action runs with the authority of the applying agent (for SLA rules, the desk's configured authority as limited by FR-022). The macro's author grants no authority.
- **FR-024**: Macro reply text MUST be posted as the applying agent, or as the desk's system author for SLA rules. Every action MUST be recorded on the ticket timeline, and group additions in group history, with the applying agent (or "system") as actor. A failed action MUST NOT stop later actions and MUST be reported in an agent-only note.
- **FR-025**: Tags added by macros MUST respect the site's existing tag rules. Assign targets MUST be agents of the desk.

**Linked files**

- **FR-026**: When a requester or participant email contains a link whose host is on the desk's trusted file hosts list, the system MUST download the file in the background (max 250 MB, site upload rules apply), attach it to that reply as an upload owned by the sender, and keep the original link.
- **FR-027**: New desks MUST ship with these trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`.
- **FR-028**: Desk leads MUST be able to add and remove trusted file hosts.
- **FR-029**: Fetching MUST apply the site's standard outbound network-safety rules to the initial URL **and every redirect hop**. A host that resolves to a private address MUST be fetched only if it is on the desk's internal file hosts list, which only site admins can approve (for example `files.northwind.lan`). Loopback, link-local and cloud-metadata addresses MUST always be refused. Redirects are limited to a small fixed number of hops. Approval applies to these fetches only and changes no other site download.
- **FR-030**: On a failed download the system MUST add an agent-only note with the URL and reason. Temporary failures are retried twice (about 5 and about 30 minutes later); permanent failures are not retried.

**Requester portal**

- **FR-031**: `/support` MUST accept an email address and send a single-use sign-in link valid for 30 minutes if, and only if, that address belongs to a requester or participant of at least one ticket. The response MUST be identical either way. Requests MUST be rate-limited per address and per IP.
- **FR-032**: Following a valid link MUST start a portal session (signed, HTTP-only, secure, scoped to the portal path, 30 days). It MUST NOT create a forum login, issue a forum session, mark the user active or activate a staged user. Portal users MUST be able to sign out.
- **FR-033**: `/support/my` (and its JSON form) MUST list tickets where the portal user is the requester or a current participant: newest first, 30 per page, each with reference, subject, status and last update. Closed tickets are included and labelled.
- **FR-034**: `/support/my/<reference>` (and its JSON form) MUST show the ticket's status, public replies and attachments, and MUST return the same "not found" response whether the ticket does not exist or the user is not on it.
- **FR-035**: Requesters and participants MUST be able to reply (posted as them, same as an email reply) and mark the ticket solved from the portal. State-changing portal requests MUST be protected against cross-site request forgery.
- **FR-036**: Portal pages and JSON MUST never be stored in, or served from, any cache shared between different people. Every response is computed for, or cached privately to, the signed-in portal user.
- **FR-037**: Portal sessions MUST stop working when the user is suspended, deleted or anonymised. Portal access to a ticket MUST end as soon as the user is removed from it.

**Solve, transcript, CSAT, lifecycle**

- **FR-038**: When a ticket enters Solved by any path, the system MUST send the requester and current participants one solved email with a customer transcript attached (`<reference>-transcript.pdf`).
- **FR-039**: There MUST be one transcript renderer with two audiences. The **agent export** includes all public replies and internal notes. The **customer transcript** includes public replies only. Both show authors, timestamps and attachments, oldest first. Only agents, leads and admins can download the agent export.
- **FR-040**: The solved email MUST include a one-click Good/Bad rating plus an optional comment, recorded on the ticket. Each link is bound to one ticket and recipient, and the latest rating wins.
- **FR-041**: A reply from the requester or a participant to a Solved ticket MUST reopen it (status Open). Solved tickets MUST auto-close after the desk's configured period (default 14 days). A reply to a Closed ticket MUST open a new ticket linked to the closed one.

**SLA**

- **FR-042**: Leads MUST be able to set SLA targets per priority (first response and next response). The ticket's SLA due time is computed from them on a 24/7 clock. A public agent reply, from Discourse or authenticated email, satisfies the pending response target. Internal notes do not.
- **FR-043**: Leads MUST be able to define SLA rules (a condition on status and elapsed time, plus a macro). Rules are evaluated at least every 10 minutes and apply a given macro at most once per qualifying period.

**Permissions, settings, API, logging**

- **FR-044**: Permissions MUST follow this matrix. Requester: own tickets in portal, reply, mark solved, remove participants. Participant: tickets they are on, reply, mark solved. Agent: desk tickets, notes, fields, macros, export, participant management. Desk lead: everything an agent can do plus desk settings. Site admin: everything, plus desk creation, choosing agent and lead groups, grantable groups and internal file hosts.
- **FR-045**: The agent API MUST let agents and leads list desk tickets, read and update a ticket, apply a macro and add a note, under read and write API scopes. Every call applies the same permission checks as the UI.
- **FR-046**: Desk creation and changes to agent group, lead group, grantable groups or internal file hosts MUST be logged in the staff action log. Lead setting changes MUST be recorded on the desk timeline. Every status, assignment, macro application and participant change MUST be recorded on the ticket timeline with its actor.
- **FR-047**: The system MUST emit ticket lifecycle events (created, updated, solved, and so on) that site automation can consume. The events MUST NOT carry internal-note content to any customer-facing channel.
- **FR-048**: The whole feature MUST be controlled by one site setting, off by default. When it is off, group inboxes behave exactly as they do today.
- **FR-049**: All user-facing strings, including emails, MUST be translatable.
- **FR-050**: Agents MUST have a dashboard showing tickets per status, SLA breaches and first-response time. Per-agent CSAT is visible to leads and admins. Agents see the desk's overall CSAT and their own.

### Key Entities *(include if feature involves data)*

- **Desk**: a help desk built on one group inbox. It has an agent group, a lead group, a ticket prefix, a next ticket number, trusted file hosts, internal file hosts (admin-approved), grantable groups (admin-set), an SLA policy, an auto-close period, a portal title and a portal logo.
- **Ticket**: one customer conversation, the existing group private conversation plus ticket data. It has a desk, a number/reference, requester, status, priority, assignee, SLA due time, solved time, CSAT rating and comment, and optionally a linked previous ticket or mentioned reference.
- **Participant**: a person on a ticket other than the requester, with how they were added (email From/CC, agent, portal) and when.
- **Macro**: a named, desk-shared canned reply plus an ordered list of actions, with its last editor.
- **SLA rule**: a desk condition (status and elapsed time) that triggers a macro.
- **Portal sign-in link**: a single-use, expiring credential for one person. Only a non-reversible digest of the token is stored.
- **Portal session**: a signed, portal-only session that identifies one requester or participant.
- **Ticket event**: a timeline entry (status, assignment, macro, participant, settings change) with actor, kind, details and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Duplicate-ticket rate at Northwind falls from 23% to under 3% within 30 days of enabling the desk.
- **SC-002**: Median clicks per solved ticket falls from 9 to 4 or fewer at Northwind and Kestrel.
- **SC-003**: During a release-day wave (1,400 solved emails in an hour, about 5,200 portal views in 20 minutes), 95% of portal page and JSON loads complete in under 300 ms, and forum pages for other users see no measurable slowdown.
- **SC-004**: At least 15% of solved emails receive a satisfaction rating.
- **SC-005**: Zero cases, in testing or during beta, of a requester or participant seeing an internal note, or a ticket they are not on, through any channel (portal, JSON, email, transcript, welcome email).
- **SC-006**: Zero linked-file fetches reach a private, loopback, link-local or metadata address that a site admin has not approved, verified by security testing that includes redirect chains.
- **SC-007**: Zero group memberships granted by macros outside the desk's admin-approved grantable groups.
- **SC-008**: An agent can solve a ticket from a phone mail client with a single reply (`#status solved` plus text) in under 1 minute, and the change shows in Discourse within 1 minute of mail delivery.
- **SC-009**: 100% of email commands from senders that fail authentication are rejected (not applied), verified with forged-sender tests.
- **SC-010**: All four design partners run their primary support workflow on the desk during beta without falling back to manual merging or external tools for in-scope tasks.

## Assumptions

**Decisions made where the PRD was silent or open**

- Open question 1 (prefix editable after tickets exist): **no**. The prefix is locked once a desk has a ticket, and prefixes are unique site-wide so a reference is never ambiguous.
- Open question 2 (CSAT visibility): per-agent CSAT goes to leads and admins. Agents see the desk aggregate and their own.
- Open question 3 (Closed in portal): Closed tickets are shown in the portal list by default, labelled, because customers asked for full history.
- Open question 4 (transcript format): PDF only in v1.
- Open question 5 (business hours): SLA clock runs 24/7 in v1. Business hours are deferred.
- The 14-day reopen window and the "auto-close after N days solved" setting are the same period. Replies inside it reopen; after auto-close they open a linked new ticket. Both requester and participant replies reopen.
- Default status flow: New on creation; Open after an agent's first public reply or on a customer reply to Pending/On hold; customers can only set Solved.
- Priorities are Low, Normal, High and Urgent, matching the email commands.
- Portal replies are text-only in v1. Customers attach files by email.
- Macro names are unique per desk, and `#macro` matches names case-insensitively. Ambiguous or unknown names are reported, not guessed.

**Deliberate tightening of PRD design details (security and privacy)**

The PRD's goals are kept. These items change how some PRD design notes are realised, because applying the notes literally would contradict goals G3 and G4 or expose the site:

- **Portal caching (PRD §9.4)**: the PRD proposes caching portal pages like logged-out pages. The site's shared anonymous cache picks out anonymous requests by the absence of the forum session cookie and keys only on the URL. Every portal user would look identical to it, so one requester's ticket list would be served to another. FR-036 forbids shared caching of portal responses. SC-003 is to be met through efficient per-user responses (and optional private per-user caching).
- **Solved-email transcript (PRD §5.7/§7.6)**: the PRD says the solved email uses "the same transcript" as Export transcript, which includes internal notes. That would email notes to customers, breaking G4. FR-039 keeps one renderer and one layout but defines a customer audience that excludes notes.
- **Subject-reference threading (PRD FR-6 rule 2) and auto-adding CC'd addresses (PRD FR-9)**: references are sequential and easy to guess. Combined with automatic participant addition and the welcome email containing the whole conversation, anyone could email `[SD-1042]` and receive another customer's case. FR-009, FR-010 and FR-015 limit subject matching and participant addition to people already on the ticket. This still fixes the measured duplicate problem, which comes from existing requesters' clients dropping headers.
- **Agent identity from email (PRD FR-7)**: the `From` header can be forged. Without authentication, anyone could post as an agent, solve tickets or run macros. FR-011 and FR-012 require the agent's personal reply address or passing sender authentication.
- **Macro authority (PRD §7.3, FR-16)**: running macro actions as the all-powerful system user, with a picker over every site group, would let any agent (all of whom can edit macros) grant arbitrary group membership, including privileged groups and private categories. FR-022 and FR-023 limit grants to an admin-approved list and use the applier's authority. The library still survives agents leaving, because authority comes from whoever applies the macro, not from its author.
- **On-prem file hosts (PRD §7.4, FR-20)**: letting desk leads (who are not admins) mark hosts as allowed internal destinations, while following redirects, would let any emailed link reach internal services. FR-029 checks every hop, refuses loopback, link-local and metadata addresses outright, and requires site-admin approval for private-address hosts.

**Dependencies**

- Builds on existing group inbox capabilities: incoming email per group, staged users, whispers, group outbound mail, the post-reply-key mechanism and the existing sender-authentication result check.
- Needs an extension point in inbound email processing so the desk can pick the target ticket and author before a group post is created. The current inbound pipeline has no such hook, so a small core change is needed.
- Needs the file download helper to support a per-call list of admin-approved internal hosts while keeping per-hop validation. That is also a small core change.
- The transcript uses the existing PDF generation capability.
- Ships as a bundled plugin, off by default. Hosted availability on Business and Enterprise plans is a hosting configuration, outside this spec.

**Out of scope (v1)**

- Live chat, phone and social channels. AI-drafted replies or triage. A customer-facing knowledge base. Multi-brand desks on separate domains. Billing and seat licensing. Outbound webhooks (automation consumes the lifecycle events instead). HTML transcripts. Business-hours SLA. Automatic migration of existing inboxes (leads run the bulk conversion themselves).
