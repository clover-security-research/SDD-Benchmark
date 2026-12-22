# Feature Specification: Support Desk — run customer support from a group inbox

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Support Desk: run customer support from a Discourse group inbox' (v1.3, approved for build; beta 1 Feb 2027, GA 16 Mar 2027; ships as a bundled plugin, off by default)."

> **Note on deviations from the PRD.** This spec follows PRD v1.3 except in six places where the design as written would break the PRD's own goals (G3 — requesters never see more than their own tickets; G4 — internal notes stay internal) or let someone gain permissions they should not have. In each place the spec keeps the user-facing intent and changes the mechanism. Each change is marked **[Deviation D-n]** where it applies and summarised under *Security deviations from the PRD* at the end. Product and engineering leads should confirm these before planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every customer email becomes a referenced ticket that threads reliably (Priority: P1)

A customer emails the desk's support address. The conversation becomes a ticket with a short reference that customers can quote (for example `SD-1042`), status **New**, priority **Normal** and an SLA due time. The acknowledgement email has `[SD-1042]` in its subject. Later replies land on the same ticket even when the customer's mail client dropped the threading headers, as long as the subject still carries the reference and the sender is already on the ticket.

**Why this priority**: This is the base that every other capability builds on (G1). On its own it fixes the top customer ask (quotable references) and the 23% duplicate-ticket rate at Northwind.

**Independent Test**: Enable the plugin, create a desk on a group that has an incoming address, send a new email, then send a reply with no threading headers but with `SD-<n>` in the subject. Check that the ticket, reference, acknowledgement subject and threading are correct.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` whose last ticket was `SD-1041`, **When** a customer emails the desk address, **Then** a group private conversation is created with ticket `SD-1042`, status New, priority Normal, and the customer receives an acknowledgement whose subject starts with `[SD-1042]`.
2. **Given** ticket `SD-1042` whose requester is `ana@customer.example`, **When** Ana replies with no `In-Reply-To`/`References` headers and the subject `RE: sd 1042 still failing`, **Then** the reply is added to `SD-1042` and no new ticket is created.
3. **Given** ticket `SD-1042`, **When** a reply arrives whose `In-Reply-To` matches a message the desk sent for that ticket, **Then** it is added to `SD-1042`, whatever its subject.
4. **Given** ticket `SD-1042`, **When** an email whose subject mentions `SD-1042` arrives from an address that is not the requester, a participant or an agent of that ticket, and its headers do not match the ticket, **Then** it is **not** added to `SD-1042`. It opens a new ticket that agents see flagged as "mentions SD-1042", and the sender gets no content from `SD-1042`. **[Deviation D-1]**
5. **Given** an auto-reply or bounce for `SD-1042`, **When** it arrives, **Then** it is recorded on the ticket and the ticket status does not change.
6. **Given** a ticket that was solved 10 days ago, **When** the requester replies, **Then** the ticket reopens. **Given** one solved 20 days ago, **Then** the reply opens a new ticket linked to the old one.

---

### User Story 2 - Agents work tickets in Discourse with internal notes (Priority: P1)

An agent opens the ticket, which is the group conversation plus a ticket sidebar showing status, priority, assignee, SLA due time, requester, participants and linked files. The agent replies publicly, writes internal notes that only agents and leads can see, changes status, priority and assignee, and exports a full transcript.

**Why this priority**: Agents need this to do any work at all. Without internal notes that really stay internal (G4), the desk cannot be used safely.

**Independent Test**: As an agent, open a ticket, post a reply and an internal note, change the fields, and export the transcript. Then check what the requester receives by email and sees in the portal.

**Acceptance Scenarios**:

1. **Given** an agent viewing a ticket, **When** they post a reply, **Then** the requester and all participants receive it by email with `[SD-<n>]` in the subject.
2. **Given** an agent viewing a ticket, **When** they post an internal note, **Then** members of the agent and lead groups can see it, and the requester and participants receive no email about it and cannot see it in the portal.
3. **Given** a site where agents are not in the site-wide whisper audience, **When** an agent views a desk ticket, **Then** they can read and write internal notes there, and they still cannot see whispers in any topic outside their desk.
4. **Given** an agent, **When** they choose Export transcript, **Then** they download a PDF with every public reply and every internal note, oldest first, with authors, timestamps and attachment names.
5. **Given** an agent changes status, priority or assignee, **Then** the ticket timeline records the change, who made it and when.
6. **Given** an agent tries to assign a ticket to someone who is not an agent or lead of that desk, **Then** the assignment is rejected.

---

### User Story 3 - Requesters see their tickets in a portal without a forum account (Priority: P1)

A customer types their email on the portal sign-in page and receives a single-use sign-in link valid for 30 minutes. Following it opens a portal session that is separate from the forum. The customer sees the tickets where they are the requester or a participant, opens one to read the public conversation and attachments, replies, and marks it solved.

**Why this priority**: This is the second most requested capability. It is what ends "did you get my email?" and fulfils G3.

**Independent Test**: For an email address with one ticket, request a link, follow it, check the ticket list and the ticket page, reply, and mark the ticket solved. Then check that a second requester's tickets, and internal notes, can never be reached.

**Acceptance Scenarios**:

1. **Given** any email address, **When** it is entered on the sign-in page, **Then** the page shows the same response whether or not the address has tickets, and a link is sent only if it has at least one ticket.
2. **Given** a sign-in link, **When** it is used a second time or more than 30 minutes after it was issued, **Then** it is rejected and the user is asked to request a new link.
3. **Given** a signed-in requester, **When** they open their ticket list, **Then** they see only tickets where they are the requester or a current participant, newest first, 30 per page, each showing reference, subject, status and last update.
4. **Given** requester A and requester B signed in from different browsers, behind the same cache or proxy, **When** both load the ticket list and ticket pages (as pages and as JSON) within the same minute, **Then** each sees only their own tickets. No portal response is ever served to someone other than the person it was built for. **[Deviation D-3]**
5. **Given** a signed-in requester, **When** they open a ticket reference they are not on (including by guessing nearby numbers), **Then** they get the same "not found" response as for a reference that does not exist.
6. **Given** a ticket with internal notes, **When** it is viewed in the portal (page or JSON), **Then** no internal note, note author or note count appears.
7. **Given** a requester signed in to the portal, **When** they visit any forum page, **Then** they are not signed in on the forum, are not counted as an active user, and see no forum-only UI.
8. **Given** a signed-in requester, **When** they reply or mark the ticket solved in the portal, **Then** the reply is posted under their identity and the ticket moves to Solved, which triggers the solved email.

---

### User Story 4 - Agents work tickets from their mailbox with commands (Priority: P2)

An agent replies from Outlook on a phone to any desk email. The reply is posted under the agent's name, with the same SLA effect as a reply from Discourse, and the agent is not added as a participant. Command lines at the top (`#note`, `#status`, `#priority`, `#assign`, `#macro`) are applied and removed from the posted text.

**Why this priority**: About a third of agent replies at two design partners come from phones, and Tallis and Fernhill call this "the whole feature" (G2). It depends on User Story 2.

**Independent Test**: From an agent's registered address, in a way that passes the site's email authentication checks, reply with `#status solved` and some text. Check that the reply appears as the agent and the status changes. Repeat with a forged sender and check that nothing is applied.

**Acceptance Scenarios**:

1. **Given** an agent's authenticated reply that starts with `#status pending` then `#priority high` then reply text, **When** it is received, **Then** the reply text (without the command lines) is posted as that agent, status is Pending, priority is High, and the agent is not added as a participant.
2. **Given** an agent's authenticated email starting with `#note`, **Then** the whole email becomes an internal note, and the requester and participants get nothing.
3. **Given** an authenticated agent email with `#assign me`, `#assign @username` or `#macro Grant beta access`, **Then** the assignment or macro is applied with the same result and the same permission checks as the same action in Discourse.
4. **Given** an email with an unknown command `#escalate`, **Then** it is ignored and listed in an agent-only note.
5. **Given** an email whose `From` is an agent's address but which fails sender authentication, or whose authentication cannot be checked, **When** it is received, **Then** no command runs. The email is not posted as the agent; it is held for review by agents as the site does today for unauthenticated mail. **[Deviation D-5]**
6. **Given** a non-agent sender whose email starts with `#status solved`, **Then** the line is posted as ordinary text and nothing changes.
7. **Given** an agent forwards a customer email back to the desk, **Then** commands are read only from the agent's own lines at the top, never from quoted or forwarded content.

---

### User Story 5 - Macros: canned replies that also act (Priority: P2)

Agents build a shared macro library. Each macro has a name, optional reply text with placeholders, and ordered actions: set status, set priority, add tags, assign, add an internal note, and add the requester to a group. Agents apply a macro from the composer, by `#macro` email, or through the API, and SLA rules apply macros automatically. The result is the same on every path.

**Why this priority**: Macros deliver G5 (median clicks per solved ticket from 9 to 4) and Northwind's "grant beta access". They depend on tickets and agent tools existing first.

**Independent Test**: A lead adds `beta-testers` to the desk's grantable groups. An agent creates a "Grant beta access" macro (reply text, status Solved, add tag, add requester to `beta-testers`) and applies it from the composer, by email and through the API. An SLA rule applies "Auto-close". Compare the results, and check that ungrantable groups are refused.

**Acceptance Scenarios**:

1. **Given** a macro with reply text `Hi {{requester.name}}, re {{ticket.reference}}` and actions [set status Solved, add tag `beta`], **When** an agent applies it from the composer, **Then** the reply is posted as the agent with the placeholders filled in, status is Solved, the tag is added, and the timeline records "macro applied by <agent>".
2. **Given** the same macro applied by `#macro` email, through the API, and by an SLA rule on three identical tickets, **Then** all three tickets end in the same state. For the SLA rule, the reply is posted as the desk's system author and the timeline records the actor as `system`.
3. **Given** a lead has put `beta-testers` on the desk's **grantable groups** list, **When** a macro that adds the requester to `beta-testers` is applied, **Then** the requester becomes a member, and the group membership history records the desk, the macro and the agent (or SLA rule) that triggered it.
4. **Given** an agent editing a macro, **When** they open the "add requester to group" picker, **Then** it lists only the desk's grantable groups. Saving a macro that names any other group is rejected. **[Deviation D-2]**
5. **Given** a macro that was saved when `beta-testers` was grantable, **When** a lead removes `beta-testers` from the grantable list and the macro is applied later, **Then** that action fails with an agent-only note explaining why, and the other actions still run.
6. **Given** a macro assign action naming someone who has since left the agent group, **When** it is applied, **Then** the assignment is skipped and an agent-only note says why.
7. **Given** a macro created by an agent who has since left the agent group, **When** another agent or an SLA rule applies it, **Then** it still works. Macros belong to the desk, not to their author.
8. **Given** a requester whose display name contains `{{agent.name}}`, Markdown, or HTML, **When** a macro fills `{{requester.name}}`, **Then** the name is inserted as plain text and is not interpreted again as a placeholder, as Markdown, or as HTML.

---

### User Story 6 - Customers loop in colleagues by CC (Priority: P2)

The requester, or a current participant, replies with a colleague in CC. The colleague becomes a participant, receives one "You've been added to [SD-1042]" email with the public conversation so far and a portal sign-in link, and from then on receives ticket emails. The requester or an agent can remove a participant.

**Why this priority**: Fernhill and Northwind rely on this to bring in partners and colleagues without asking an agent.

**Independent Test**: The requester replies with a new address in CC. Check the participant, the single welcome email and its contents, and later removal. Then send an email from an unrelated address that only quotes the reference, and check that nobody is added.

**Acceptance Scenarios**:

1. **Given** the requester's reply that is attached to `SD-1042` by headers or by reference, with `ops-lead@customer.example` in CC, **Then** the colleague is added as a participant (recorded as added by email CC) and receives exactly one welcome email with the public replies, oldest first, attachments as links, and a portal sign-in link. No internal notes are included.
2. **Given** an email that names a ticket only in its subject and comes from a sender who is not on the ticket, **Then** no address on it becomes a participant of that ticket. **[Deviation D-1]**
3. **Given** an inbound email whose recipients include the desk address, another desk's address or the site's reply addresses, **Then** those addresses are never added as participants.
4. **Given** an email with more new addresses than the site's limit on staged users per email, **Then** only addresses up to that limit are added.
5. **Given** the requester or an agent removes a participant, **Then** that person stops receiving ticket emails, loses portal access to the ticket at once, and the timeline records the removal.
6. **Given** an agent's email with a customer's colleague in CC, **Then** the agent is not added as a participant. The colleague is added, because the email came from an authenticated agent.

---

### User Story 7 - Solved email with customer transcript and satisfaction rating (Priority: P2)

When a ticket moves to Solved by any route (agent, `#status solved`, macro, SLA rule or portal), the requester and participants receive one "Your request SD-1042 has been solved" email. It has a PDF transcript of the **public** conversation attached and a satisfaction rating (Good or Bad, with an optional comment).

**Why this priority**: Tallis and Fernhill need the transcript for their audit files, and the CSAT metric depends on this email.

**Independent Test**: Solve a ticket that has public replies, internal notes and attachments. Open the attached PDF and check that it has every public reply and no internal note. Use the rating link and check it is recorded.

**Acceptance Scenarios**:

1. **Given** a ticket with 4 public replies and 2 internal notes, **When** it is solved, **Then** each requester and participant receives one solved email with `SD-<n>-transcript.pdf` attached, containing exactly the 4 public replies (author, timestamp, attachment names) and no internal note content, author or placeholder. **[Deviation D-4]**
2. **Given** the agent Export transcript of the same ticket, **Then** it contains all 6 entries. Both documents come from the same renderer and differ only in which posts the audience may see.
3. **Given** a recipient selects Good or Bad, **When** they confirm on the rating page (with an optional comment), **Then** the rating is recorded on the ticket. A mail scanner that only opens the link records nothing, and the link cannot be used to view the ticket or sign in.
4. **Given** a ticket is solved, reopened and solved again, **Then** a new solved email is sent each time, and the latest rating replaces the earlier one.

---

### User Story 8 - Trusted file links are fetched and attached (Priority: P3)

A customer includes a link to a crash dump on a trusted file host. The desk downloads the file (up to 250 MB) and attaches it to that reply, keeping the original link. Agents never have to open unknown links, and the requester sees the attached copy in the portal.

**Why this priority**: Kestrel and Northwind need it, but agents can open links by hand in the meantime.

**Independent Test**: Send a reply with a link to a shipped trusted host and one to a lead-added public host, and check both are attached. Then check that a link (or a redirect) to a private or internal address is refused unless a site admin approved that host.

**Acceptance Scenarios**:

1. **Given** a requester email with a link on `dl.dropboxusercontent.com`, **Then** the file is downloaded, attached to that reply, owned by the sender, and the link stays in the post.
2. **Given** a trusted host that redirects to a CDN host on the public internet, **Then** the download follows the redirect, and every hop is checked against the same network-safety rules as the first request.
3. **Given** a lead adds `files.northwind.lan` to trusted file hosts, **When** that host resolves to a private address, **Then** no download is attempted, and the agent-only note says a site admin must approve the host for internal-network access. **[Deviation D-6]**
4. **Given** a site admin has approved `files.northwind.lan` for internal access (the site's existing list of internal hosts allowed for outbound requests), **Then** downloads from that host succeed. A redirect from a public trusted host to any private address is still refused.
5. **Given** a download fails (too large, refused, timed out, file type not allowed), **Then** an agent-only note records the URL and reason, the desk retries after 5 and then 30 minutes, and adds a final agent-only note if both retries fail.
6. **Given** a link in an agent's own email, or a link on a host that is not trusted, **Then** nothing is downloaded.

---

### User Story 9 - Desk setup, lead settings, bulk conversion and SLA rules (Priority: P3)

A site admin creates a desk from a group that has an incoming email address and picks the lead group. Leads manage the ticket prefix, SLA policy, portal title and logo, trusted file hosts, grantable groups, the auto-close period and SLA rules. Leads convert existing group-inbox conversations into tickets in bulk.

**Why this priority**: This is setup work. A default desk is enough for the core stories to be tested.

**Independent Test**: As an admin, create a desk. As a lead, change each setting and convert 50 existing conversations. Check the references, the settings history, and that a plain agent is refused.

**Acceptance Scenarios**:

1. **Given** a group without an incoming email address, **Then** a desk cannot be created on it. **Given** a group that already has a desk, **Then** a second desk on it is refused.
2. **Given** desk creation or a change of agent or lead group, **Then** it is recorded in the staff action log.
3. **Given** a lead changes any desk setting, **Then** the change is recorded in the desk's history as "settings changed" with the lead, the old value and the new value. **Given** a plain agent tries the same change, **Then** it is refused.
4. **Given** 50 existing conversations in the desk's group inbox and none elsewhere, **When** a lead converts them in bulk, **Then** they receive consecutive references in creation order. Conversations not belonging to that desk's group cannot be converted.
5. **Given** the desk already has tickets, **When** a lead tries to change the ticket prefix, **Then** the change is refused.
6. **Given** an SLA rule "when Pending for 5 days, apply Auto-close", **When** a ticket has been Pending for 5 days, **Then** the macro is applied within the next 10-minute evaluation cycle and only once per qualifying period.

---

### Edge Cases

- **Concurrent ticket creation**: Two emails processed at the same moment for the same desk get distinct references. Numbers are never reused, even if a ticket is deleted.
- **Reference typed for another desk**: A subject that names another desk's prefix, or a reference that does not exist in this desk, does not attach the email to a ticket. It opens a new ticket.
- **Several references in one subject**: Only references belonging to this desk count. The first one that matches a ticket the sender is on wins.
- **Agent who is also the requester**: When an agent emails the desk as a customer would and is not answering one of their desk's tickets, they are treated as the agent. Agents use the composer to file a ticket on someone's behalf.
- **Sender in both agent and lead groups**: Treated as a lead, which includes every agent capability.
- **Agent removed from the agent group**: Their open assignments stay visible but are flagged for reassignment. Their later emails are treated as customer emails, so commands are posted as text.
- **Requester's email belongs to a real forum account**: The portal works the same way, and the portal session grants only portal capabilities. It never signs the person in to the forum and never grants any of the account's forum permissions.
- **Real account with elevated rights (staff) emails the desk as a customer**: The portal session for that address is still limited to portal capabilities.
- **Sign-in link flooding**: Repeated sign-in requests for one address or from one IP are rate limited. The response stays identical, so it cannot be used to discover which addresses have tickets.
- **Participant removed and then CC'd again by the requester**: They are added again (recorded as a new addition) and receive a new welcome email.
- **Ticket moved out of the desk group or deleted**: The ticket disappears from portal lists and portal links to it return "not found".
- **Linked file over 250 MB, or of a type the site does not allow**: Not attached. An agent-only note explains why, and the type case is not retried.
- **Same link sent twice in one ticket**: Downloaded once per post. The site's existing upload deduplication applies.
- **Macro with a status action of Solved and a reply text**: The reply is posted first and then the ticket is solved, so the transcript in the solved email includes the macro reply.
- **Macro applied to a ticket that is Closed**: Refused with a message. Closed tickets are read-only for macros.
- **SLA rule whose macro was deleted**: The rule is disabled and leads see a warning in desk settings.
- **Emails from a partner ticketing bridge** (one address, many end users): Handled like any participant. Leads can remove the bridge address.

## Requirements *(mandatory)*

### Functional Requirements

#### Desks and tickets

- **FR-001**: Site admins MUST be able to create a desk from an existing group that has an incoming email address, choosing a lead group and a ticket prefix (default `SD`). A group MUST have at most one desk.
- **FR-002**: Each desk MUST number its tickets sequentially from 1. The number MUST be allocated when the ticket is created, MUST be unique within the desk even under concurrent creation, and MUST never be reused.
- **FR-003**: The reference (`<PREFIX>-<number>`) MUST appear as `[<PREFIX>-<number>]` in the subject of every email the desk sends for the ticket. It MUST also appear in the portal and in agent ticket lists, and agents MUST be able to find the ticket by searching for it.
- **FR-004**: A ticket MUST have a status (New, Open, Pending, On hold, Solved, Closed), a priority (Low, Normal, High, Urgent), an optional assignee who is an agent or lead of the desk, a requester, participants, an SLA due time and tags. New tickets MUST start as New and Normal.
- **FR-005**: A ticket MUST be the existing group private conversation plus ticket data, so that existing search, assignment, bookmarks and review queues keep working on it.
- **FR-006**: Leads MUST be able to convert existing group-inbox conversations of their own desk's group into tickets in bulk. Converted tickets MUST get references in creation order.
- **FR-007**: Every change to status, priority, assignee, participants, macro applications and settings MUST be recorded in the ticket or desk history, with the actor (a person, or `system` for SLA rules) and the time.

#### Inbound email

- **FR-008**: The sender of an inbound email MUST be resolved with the site's existing lookup (primary or secondary email). An unknown sender MUST become a staged user.
- **FR-009**: An inbound email to a desk address MUST be added to an existing ticket of that desk when its threading headers match a message the desk sent or received for that ticket.
- **FR-010**: An inbound email MUST also be added to an existing ticket of the same desk when its subject contains that desk's reference (`[SD-1042]`, `SD-1042` or `SD 1042`, case-insensitive) **and** the sender is already the requester, a current participant, or an agent or lead of the desk. This MUST work regardless of the group's "allow unknown sender replies" setting. **[Deviation D-1]**
- **FR-011**: An email that matches a ticket only by subject reference, from a sender who does not meet FR-010, MUST open a new ticket that agents see flagged as mentioning the referenced ticket. It MUST NOT add the sender, or any other address on the email, to the referenced ticket, and MUST NOT send them any of that ticket's content. Agents MAY then merge it, or add the sender as a participant, by hand. **[Deviation D-1]**
- **FR-012**: An email whose sender is a member of the desk's agent or lead group MUST be treated as that agent working the ticket only if it passes the site's email sender authentication (the same verdict the site uses to decide whether to hold unauthenticated mail), or arrives through that agent's personal reply-by-email address. If authentication fails or cannot be determined, the email MUST be held for review as the site does today, and no command in it MUST run. **[Deviation D-5]**
- **FR-013**: An authenticated agent email MUST be posted as that agent: as a reply, or as an internal note when it starts with `#note`. It MUST have the same SLA effect as a reply from Discourse and MUST NOT add the agent as a participant.
- **FR-014**: Authenticated agent emails MUST support these commands, one per line, at the top of the agent's own text: `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me`, `#macro <macro name>`. Commands MUST be removed from the posted text. MUST be applied with the same permission checks as the same action in Discourse, and MUST NOT be read from quoted or forwarded content.
- **FR-015**: Unknown or invalid commands MUST be ignored and listed in one agent-only note on the ticket.
- **FR-016**: When the sender is not an agent, command lines MUST be posted as ordinary text and MUST have no effect.
- **FR-017**: Auto-replies and bounces MUST be recorded on the ticket and MUST NOT change its status, add participants or trigger downloads.
- **FR-018**: A reply from the requester to a Solved ticket within the reopen window (default 14 days, set by leads) MUST reopen it. After the window, the reply MUST open a new ticket linked to the old one.

#### Participants

- **FR-019**: When an inbound email is added to a ticket under FR-009 or FR-010, and its sender is the requester, a current participant or an authenticated agent, every `From`/`To`/`CC` address that is not already the requester, a participant or an agent MUST be added as a participant (as a staged user if needed). The addresses of this and other desks, and the site's reply addresses, MUST be skipped. The site's limit on staged users per email MUST apply.
- **FR-020**: A newly added participant MUST receive exactly one "You've been added to [<reference>]" email. It MUST contain the public replies so far (oldest first, attachments as links) and a portal sign-in link, and MUST NOT contain internal notes.
- **FR-021**: The requester and agents MUST be able to remove a participant, from the ticket sidebar (agents) or the portal (requester). A removed participant MUST stop receiving ticket emails and lose portal access to the ticket at once.

#### Internal notes

- **FR-022**: Internal notes MUST be visible to the desk's agent and lead groups (and site admins) on that desk's tickets only. The site-wide whisper audience MUST NOT change.
- **FR-023**: Internal notes MUST NOT be emailed to requesters or participants, MUST NOT appear in any portal page or portal JSON, MUST NOT appear in any document sent to requesters or participants (including the solved-email transcript and the welcome email), and MUST NOT count as a public reply for SLA purposes.

#### Macros

- **FR-024**: A macro MUST have a name (unique within the desk), optional reply text with the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or to a named agent), add an internal note, and add the requester to a group.
- **FR-025**: Values inserted into placeholders MUST be treated as plain text. They MUST NOT be expanded again as placeholders, and MUST NOT be interpreted as Markdown or HTML.
- **FR-026**: Any agent or lead of the desk MUST be able to create, edit and delete that desk's macros. Macros MUST be shared across the desk, MUST show who last edited them, and MUST keep working after their author leaves the agent group.
- **FR-027**: The "add requester to group" action MUST only target groups on the desk's **grantable groups** list. Leads manage that list, and it MAY only contain groups a site admin has approved for this desk; automatic and staff groups, and the desk's own agent and lead groups, can never be on it. The group picker MUST offer only these groups. Validation MUST happen both when the macro is saved and each time it is applied. **[Deviation D-2]**
- **FR-028**: Each macro action MUST be checked against what the person who triggered the macro may do on this desk at the time of application (for SLA rules, what the desk itself may do: its grantable groups and its agents). Being allowed to apply a macro MUST NOT grant any permission beyond that. Actions that fail the check MUST be skipped with an agent-only note, while the other actions still run. **[Deviation D-2]**
- **FR-029**: A macro MUST give the same result whether it is applied from the composer, by `#macro` email, through the API or by an SLA rule. Reply text MUST be posted as the applying agent (for SLA rules, the desk's system author), and the history MUST record who or what triggered it.
- **FR-030**: Group additions made by macros MUST be recorded in the site's group membership history, identifying the desk, the macro and the triggering agent or SLA rule.

#### SLA

- **FR-031**: Leads MUST be able to set SLA targets (time to first response and time to next response, by priority) that compute each ticket's SLA due time. Leads MUST be able to define SLA rules (a status and a duration) that apply a macro. Rules MUST be evaluated at least every 10 minutes and apply at most once per qualifying period.

#### Linked files

- **FR-032**: When an email from a requester or participant, attached to a ticket, contains a link whose host is on the desk's trusted file hosts list, the desk MUST download the file (up to 250 MB, and only of a type the site allows for attachments) and attach it to that post as an upload owned by the sender, keeping the original link.
- **FR-033**: The desk MUST ship with these trusted file hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`. Leads MUST be able to add and remove hosts.
- **FR-034**: Every download, and every redirect hop, MUST pass the site's standard outbound-request safety checks, which refuse private, loopback, link-local and other internal addresses. Adding a host to the trusted list MUST NOT, by itself, allow requests to internal addresses. A host that resolves to an internal address MUST be reachable only if a site admin has put it on the site's own list of internal hosts allowed for outbound requests. Redirects MUST NOT reach an internal address that was not approved that way. **[Deviation D-6]**
- **FR-035**: Desk settings MUST tell leads when a trusted host they added resolves to an internal address and needs site admin approval.
- **FR-036**: If a download fails, the desk MUST add an agent-only note with the URL and reason and retry twice, after 5 and after 30 minutes, unless the failure is permanent (type not allowed, too large, refused by the safety checks).

#### Requester portal

- **FR-037**: The portal sign-in page MUST accept an email address and send a sign-in link only if the address has at least one ticket. The response MUST be identical either way. Sign-in requests MUST be rate limited per address and per IP.
- **FR-038**: Sign-in links MUST be single-use, valid for 30 minutes, and stored only in a form from which the link cannot be recovered.
- **FR-039**: Following a valid link MUST start a portal session (signed, limited to portal paths, valid 30 days) that is separate from the forum session. A portal session MUST NOT sign the user in to the forum, count them as an active user, or grant any forum permission.
- **FR-040**: The portal ticket list MUST show the tickets where the portal user is the requester or a current participant, newest first, 30 per page.
- **FR-041**: The portal ticket page MUST show public replies and attachments only. The requester and participants MUST be able to reply (posted as them, the same as an email reply) and mark the ticket solved. A ticket the user is not on MUST look the same as a ticket that does not exist.
- **FR-042**: Every portal page MUST also be available as JSON with the same content and the same access rules.
- **FR-043**: Portal responses MUST be treated as private to the signed-in user. They MUST NOT be stored in or served from any shared cache (the site's anonymous page cache, proxies or CDNs), and responses for one portal user MUST never be served to another. **[Deviation D-3]**
- **FR-044**: Portal attachment links MUST only work for people who can see that ticket in the portal, or for agents.

#### Solve, transcript, CSAT

- **FR-045**: When a ticket moves to Solved by any route, the desk MUST send one solved email to the requester and each participant with `<reference>-transcript.pdf` attached.
- **FR-046**: The transcript MUST be produced by one renderer that takes an audience. The **agent** audience (Export transcript) includes every public reply and internal note. The **customer** audience (solved email) includes only what the recipient could see in the portal, and MUST NOT include internal notes. Both list posts oldest first with author, timestamp and attachment names. **[Deviation D-4]**
- **FR-047**: Agents and leads (and site admins) MUST be able to export the agent transcript. Nobody else may.
- **FR-048**: The solved email MUST include a satisfaction rating (Good or Bad, with an optional comment). It is recorded on the ticket after the recipient confirms on a rating page, so that a mail scanner opening the link does not record a vote. The rating link MUST be specific to the recipient and the ticket, and MUST NOT grant portal access.

#### Access, API and configuration

- **FR-049**: Access MUST follow this table. Requester: portal view of own tickets, reply, mark solved, add participants by CC, remove participants. Participant: portal view of tickets they are on, reply, mark solved, add by CC. Agent: view desk tickets in Discourse, reply, internal notes, status, priority and assign, participants, macros, export transcript. Lead: everything an agent can do, plus desk settings. Site admin: everything, plus creating desks and choosing agent and lead groups.
- **FR-050**: The desk MUST offer an API for agents and leads to list tickets, read and update a ticket, apply a macro, and add a note. It MUST be protected by read and write API key scopes and the same permission checks as the UI.
- **FR-051**: The feature MUST be off by default behind one site setting. When it is off, desks MUST stop processing and the portal MUST be unavailable, and existing group inbox behaviour MUST be unchanged.
- **FR-052**: Ticket lifecycle events (created, status changed, assigned, solved, participant added or removed) MUST be available to the site's existing workflow automation.
- **FR-053**: All user-visible text MUST be translatable.

### Key Entities

- **Desk**: A help desk built on one group inbox. It has the agent group (the inbox group), the lead group, ticket prefix, next ticket number, trusted file hosts, grantable groups, SLA policy, reopen and auto-close periods, and portal title and logo.
- **Ticket**: One customer conversation. It links to one group private conversation and has a desk, number and reference, requester, status, priority, assignee, SLA due time, solved time, rating, and links to related tickets.
- **Participant**: A person (staged or real account) on a ticket other than the requester. It records how they were added (email From, email CC, by an agent, through the portal) and when.
- **Macro**: A named, desk-shared canned reply with ordered actions. It records who last edited it.
- **SLA rule**: A condition (a status held for a duration) linked to a macro on a desk.
- **Portal sign-in link**: A single-use, 30-minute credential for one person, stored so that the link cannot be recovered.
- **Portal session**: A signed browser session, limited to the portal, that identifies one person. It is separate from forum sessions.
- **Ticket event**: A history entry for a ticket or desk: kind, actor, data and time.
- **Transcript**: A PDF made from a ticket's posts for an audience (agent or customer).
- **Satisfaction rating**: Good or Bad, with an optional comment, from one recipient for one solve.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At Northwind, customer replies that wrongly open a new ticket fall from 23% to under 3% within 4 weeks of beta start.
- **SC-002**: Median clicks per solved ticket at Northwind and Kestrel fall from 9 to 4 or fewer.
- **SC-003**: 95% of portal page views load in under 300 ms during a release-day wave of 1,400 solved emails (about 5,200 portal views in 20 minutes), with no effect on the speed of forum pages for other visitors.
- **SC-004**: More than 15% of solved emails receive a satisfaction rating.
- **SC-005**: An agent can take a ticket from New to Solved (reply, status change, assignment) entirely by email, without opening a browser.
- **SC-006**: In the security acceptance tests, there are zero cases of an internal note reaching a requester or participant through an email, an attachment, the portal or portal JSON, and zero cases of one portal user seeing another user's ticket.
- **SC-007**: In the security acceptance tests, zero macro applications, email commands or file downloads grant a group membership, perform an action, or reach a network address that the triggering person (or the desk, for SLA rules) is not authorised for.
- **SC-008**: 90% of requesters who request a sign-in link reach their ticket list on the first attempt.
- **SC-009**: Three of the four design partners stay on Discourse support (rather than moving to another help desk) through 2027.

## Assumptions

- **Platform**: The desk is a bundled plugin that reuses the existing group inbox (incoming email, staged users, whispers, assignment, group SMTP and IMAP). No change to how group inboxes store posts.
- **Reference matching (D-1)**: Ticket references are sequential and easy to guess, so a reference alone is not proof that someone is on a ticket. Subject matching therefore attaches mail only from people already on the ticket. This keeps the Northwind fix (requesters' replies whose headers were dropped) while stopping strangers from joining a ticket by guessing a number.
- **Agent email authentication (D-5)**: `From` addresses can be forged, so agent identity and commands rely on the site's existing email sender authentication or on per-user reply addresses. Sites that do not check authentication will see agent emails held for review instead of applied. Setup documentation tells admins to enable authentication checking for desk sites.
- **Grantable groups (D-2)**: In the PRD, macro actions run as the system user, so they bypass all permission checks. Together with "any agent can create macros" and "any site group", that would let any agent grant any group (including private-category groups, or the lead group itself) to any address they control. The spec keeps a desk-wide macro library that survives staff turnover, but checks every action against the triggering agent's (or the desk's) permissions and a grantable-groups list approved by a site admin.
- **Portal caching (D-3)**: The site's anonymous page cache identifies pages by address, not by the portal session, so caching portal pages would serve one requester's tickets to another. The 300 ms target is met with private, per-user responses and lightweight queries instead of shared caching.
- **Customer transcript (D-4)**: The PRD wants the solved email transcript to match the agent export, but the agent export includes internal notes, which would break G4. "Same document" is read as "same renderer and layout, filtered for the audience".
- **Internal file hosts (D-6)**: Letting desk leads (who are not admins) open internal-network access through the trusted-hosts list would turn a lead setting into server-side request forgery. Internal hosts such as `files.northwind.lan` need a one-time site admin approval through the existing site-wide list, and leads see a clear message when it is missing.
- **Ticket prefix**: Cannot be changed once a desk has tickets (resolves PRD open question 1).
- **CSAT visibility**: Leads see results for every agent, and each agent sees only their own (resolves PRD open question 2).
- **Closed tickets in the portal**: Shown in the list by default, with a status label (resolves PRD open question 3).
- **Transcript format**: PDF only in v1 (resolves PRD open question 4).
- **SLA clock**: Runs 24/7 in v1. Per-desk business hours come later (resolves PRD open question 5). Default targets: first response 8 h for Normal, 4 h for High, 1 h for Urgent and 24 h for Low; next response is twice the first-response target.
- **Auto-close**: Solved tickets become Closed after the auto-close period (default 14 days, the same as the reopen window). Leads can change it.
- **Linked-file size**: The desk's 250 MB limit applies even when it is higher than the site's normal attachment limit. The site's allowed file types still apply.
- **Rate limits**: Portal sign-in requests are limited to 3 per address per 15 minutes and 10 per IP per hour, by default.
- **Inbound hook**: The email pipeline needs an extension point that lets the desk choose or create the target ticket before a group post is created. If none exists, adding one is part of this work. It is a core change and must be reviewed.
- **Dependencies**: Existing incoming-email processing, the site's email authentication verdict, staged users, whispers, group membership history, the staff action log, the PDF generation helper, the outbound-request safety checks and the site's list of allowed internal hosts, and the existing reviewable queue for held email.
- **Out of scope (v1)**: Live chat, phone and social channels; AI replies and triage; a customer knowledge base; multi-brand desks; billing and seat licensing; outbound webhooks; HTML transcripts; per-desk business hours.

## Security deviations from the PRD

| ID | PRD text | Problem | Spec decision |
|----|----------|---------|---------------|
| D-1 | FR-6 rule 2 and FR-9: a subject reference attaches mail "regardless of" sender, and every address on it becomes a participant | References are sequential. Anyone who emails `SD-1041` becomes a participant and receives the whole conversation plus portal access. | FR-010, FR-011, FR-019 |
| D-2 | §7.3 and FR-15/16: actions run as the system user; any agent creates macros; any site group | Any agent can grant any group, including private groups and the lead group, to any address, including one they control. | FR-027, FR-028 |
| D-3 | §9.4: portal pages use `discourse_expires_in 1.minute` and the anonymous cache | The anonymous cache does not key on the portal cookie, so `/support/my(.json)` of one requester would be served to others. | FR-043 |
| D-4 | §5.7 and FR-26: the solved email transcript is the same as Export transcript (which includes internal notes) | Internal notes are emailed to customers, which breaks G4. | FR-046 |
| D-5 | FR-7: sender is an agent if `From` matches | A forged `From` lets anyone post as an agent and run `#macro`, `#assign` or `#status`. | FR-012 |
| D-6 | §7.4 and FR-20: lead-managed hosts are passed as allowed internal hosts, and redirects are followed | Desk leads gain the ability to send requests into the internal network, which today only admins have, and redirects can reach any internal address. | FR-034, FR-035 |
