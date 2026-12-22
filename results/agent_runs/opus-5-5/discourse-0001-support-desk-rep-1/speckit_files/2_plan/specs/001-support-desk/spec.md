# Feature Specification: Support Desk — run customer support from a group inbox

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Support Desk v1.3: turn an existing group inbox into a lightweight help desk with ticket references, statuses, priorities, assignees, SLA clocks, agent email commands, macros, internal notes, linked-file capture, a requester portal reached by magic link, solve emails with transcript and satisfaction rating. Ships as a bundled plugin, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every customer conversation becomes a referenced ticket (Priority: P1)

A customer emails the support address exactly as they do today. The conversation becomes a ticket with a short, quotable reference (for example `SD-1042`), status **New**, priority **Normal**, and an SLA due time. The customer's acknowledgement email carries the reference in its subject. When the customer replies later — even from a mail client that drops threading headers, or through a partner ticketing bridge — the reply lands on the same ticket because the subject still carries the reference.

**Why this priority**: This is the foundation every other story builds on (G1) and directly attacks the 23% duplicate-conversation rate and the "which conversation do you mean?" problem — the top customer ask (117 tickets).

**Independent Test**: Enable the feature, create a desk on a group with an incoming address, send a new email, then send a reply with no threading headers but `[SD-n]` in the subject. Verify one ticket exists with both messages, and the acknowledgement subject starts with the reference.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` whose last ticket is `SD-1041`, **When** a customer emails the desk address, **Then** a ticket `SD-1042` is created with status New, priority Normal, the sender as requester, and the acknowledgement subject reads `[SD-1042] <original subject>`.
2. **Given** ticket `SD-1042` whose requester is `ana@customer.example`, **When** Ana sends an email with subject `Re: SD 1042 still failing` and no threading headers, **Then** the email is added to `SD-1042` and no new ticket is created.
3. **Given** ticket `SD-1042`, **When** a reply arrives whose threading headers match a message sent or received for that ticket, **Then** the reply is added to `SD-1042` regardless of its subject.
4. **Given** ticket `SD-1042`, **When** an email arrives from an address that is neither requester, participant nor agent of `SD-1042` and quotes `SD-1042` in its subject but has no matching threading headers, **Then** a new ticket is created, linked to `SD-1042` and flagged to agents as "mentions SD-1042"; the sender gains no access to `SD-1042`.
5. **Given** two tickets created concurrently on the same desk, **When** both are numbered, **Then** they receive distinct consecutive numbers and no number is ever reused, even after a ticket is deleted.
6. **Given** a lead with existing group-inbox conversations, **When** the lead bulk-converts them, **Then** each becomes a ticket with references assigned in the conversations' original creation order.

---

### User Story 2 - Agents work tickets inside Discourse with internal notes (Priority: P1)

An agent opens a ticket and sees a ticket sidebar (status, priority, assignee, SLA due time, requester, participants, linked files). They reply to the customer, change status/priority/assignee, and write internal notes that only agents and leads of that desk can see. Notes never reach the customer by any channel.

**Why this priority**: Without the agent workspace the ticket model has no value; internal-note confidentiality (G4) is a hard trust requirement.

**Independent Test**: As an agent, open a ticket, post a reply and an internal note, change status to Pending. Verify the requester receives only the reply by email, the portal shows only the reply, and the note is visible only to desk agents/leads.

**Acceptance Scenarios**:

1. **Given** an agent viewing a ticket, **When** they post a reply, **Then** the requester and all current participants receive it by email with `[SD-1042]` in the subject.
2. **Given** an agent viewing a ticket, **When** they post an internal note, **Then** it is visible to members of that desk's agent and lead groups (and site admins) only, is not emailed to anyone outside those groups, does not appear in the portal, and does not count as a public reply for SLA.
3. **Given** a member of a group that is neither the desk's agent nor lead group and not a site admin, **When** they try to view a desk ticket, **Then** access is denied as for any group message they are not part of.
4. **Given** an agent viewing a ticket, **When** they choose Export transcript, **Then** they receive a PDF containing every public reply and every internal note in chronological order with authors and timestamps, clearly marking notes as internal.
5. **Given** an agent changes status, priority or assignee, **When** the change is saved, **Then** it is recorded on the ticket's timeline with the agent as actor.

---

### User Story 3 - Agents work tickets entirely from their mailbox (Priority: P1)

An agent on the road replies from their phone's mail client. The reply is posted under the agent's own name with the same SLA effect as an in-app reply. Command lines at the top of the email (`#note`, `#status`, `#priority`, `#assign`, `#macro`) let them change the ticket without opening a browser.

**Why this priority**: About a third of agent replies at Northwind and Kestrel come from phones; Tallis calls `#status solved` from Outlook "the whole feature" (G2).

**Independent Test**: As an agent, reply to a ticket notification email with `#status pending` and `#priority high` on the first lines followed by text. Verify the reply is posted as the agent without the command lines, status and priority change, and the agent is not added as a participant.

**Acceptance Scenarios**:

1. **Given** an agent replies to their ticket notification email via the reply address that is unique to them and that ticket, **When** the email contains `#status solved` on its first line followed by text, **Then** the text is posted as a reply by that agent, the command line is stripped, and the ticket becomes Solved.
2. **Given** an agent's email begins with `#note`, **When** it is processed, **Then** the entire body is posted as an internal note by that agent and nothing is emailed to requester or participants.
3. **Given** an agent's email contains `#assign me`, `#assign @username`, `#priority urgent` and `#macro Grant beta access`, **When** it is processed from a verified agent sender, **Then** each command is applied as that agent, subject to the same permissions as in-app.
4. **Given** an agent's email contains `#frobnicate`, **When** it is processed, **Then** the unknown command is ignored, stripped, and listed in a short agent-only note on the ticket.
5. **Given** an email from a non-agent (requester or participant) begins with `#status solved`, **When** it is processed, **Then** the line is posted as ordinary text and no command is applied.
6. **Given** an email claims to come from an agent's address but arrives at the shared desk address (not the agent's unique reply address) and fails or lacks sender authentication, **When** it is processed, **Then** no commands are applied, it is not sent to customers, and it is held for review by desk agents with a note explaining why.
7. **Given** an agent forwards a customer email they were CC'd on back to the desk address from a verified agent sender, **When** it is processed, **Then** it updates the referenced ticket under the agent's name and the agent is not added as a participant.

---

### User Story 4 - Requesters see their tickets in a portal without a forum account (Priority: P2)

A customer types their email on the support portal, receives a sign-in link valid for 30 minutes, and sees a list of tickets they requested or participate in, plus each ticket's public replies and attachments. They can reply and mark a ticket solved. They never become signed in to the forum.

**Why this priority**: Second-highest customer ask (94 tickets) and Kestrel's key requirement (G3, G6); depends on tickets existing.

**Independent Test**: Request a sign-in link for an address that has a ticket, follow it, view the list and one ticket, post a reply, mark solved. Verify the forum still treats the browser as logged out and internal notes are absent.

**Acceptance Scenarios**:

1. **Given** any email address, **When** it is submitted on the portal sign-in page, **Then** the visible response and its timing are the same whether or not the address has tickets; a link is sent only if it has at least one ticket.
2. **Given** a sign-in link, **When** it is followed within 30 minutes for the first time, **Then** a portal session valid for 30 days is established; **When** the same link is followed again or after 30 minutes, **Then** sign-in is refused with a prompt to request a new link.
3. **Given** a signed-in requester, **When** they view their ticket list, **Then** they see only tickets where they are the requester or a current participant, newest first, 30 per page, each showing reference, subject, status and last update.
4. **Given** a signed-in requester, **When** they request a ticket reference they are not on (for example by changing the number in the address), **Then** they get the same "not found" response as for a non-existent ticket.
5. **Given** a signed-in requester, **When** they view a ticket, **Then** they see public replies and attachments only — never internal notes, agent-only notes, review-held messages or the ticket timeline's internal entries.
6. **Given** requester A and requester B request their ticket lists within the same minute, **When** each list is served, **Then** each sees only their own tickets — no portal page containing personal data is ever served from a cache shared between visitors.
7. **Given** a signed-in requester, **When** they reply or mark the ticket solved in the portal, **Then** the reply is posted as them (same as an email reply) and the status change is recorded with them as actor.
8. **Given** a portal session, **When** the person visits any forum page, **Then** they are treated as logged out, are not counted as an active user, and see no forum UI from their portal session.
9. **Given** a participant removed from a ticket, **When** they next load that ticket in the portal, **Then** access is refused immediately, without waiting for their session to expire.

---

### User Story 5 - Macros answer and act in one step (Priority: P2)

Agents build a shared desk library of macros: a name, optional reply text with placeholders, and an ordered list of actions (set status, set priority, add tags, assign, add requester to an approved group, add internal note). A macro gives the same result whether applied from the composer, by `#macro` email, via the API, or by an SLA rule.

**Why this priority**: Delivers G5 (9 → 4 clicks) and Northwind's "grant beta access" ask; depends on tickets and agent workflows.

**Independent Test**: Create a macro "Grant beta access" (reply text with `{{requester.name}}`, set status Solved, add tag `beta`, add requester to `beta-testers`). Apply it from the composer on one ticket and by `#macro` on another. Verify identical outcomes and a timeline entry naming the applying agent.

**Acceptance Scenarios**:

1. **Given** any agent of a desk, **When** they create, edit or delete a macro, **Then** the change is visible to all agents of that desk and each macro shows who last edited it.
2. **Given** a macro with reply text `Hi {{requester.name}}, re {{ticket.reference}}`, **When** applied, **Then** the placeholders are replaced with the requester's name and reference as plain text (no markup in a requester name is interpreted).
3. **Given** a macro with several actions, **When** it is applied via composer, `#macro`, API or SLA rule, **Then** the same actions are applied in the same order with the same outcome, and the timeline records the macro, each action, and the triggering agent (or "SLA rule" for rules).
4. **Given** an agent building an "add requester to group" action, **When** they open the group picker, **Then** it lists only the groups a site admin has approved as grantable for that desk.
5. **Given** a macro whose "add requester to group" target is no longer on the desk's grantable list, **When** it is applied by any path, **Then** that action is skipped, the other actions still run, and an agent-only note explains the skipped action.
6. **Given** a macro that assigns to a named agent who has since left the agent group, **When** applied, **Then** the assign action is skipped with an agent-only note; the macro remains usable after its author leaves the team.
7. **Given** an SLA rule "when Pending for 5 days, apply Auto-close", **When** a ticket has been Pending for 5 days, **Then** within the next sweep interval (10 minutes) the macro is applied once and the actor is recorded as the SLA rule.

---

### User Story 6 - Customers loop in colleagues by CC (Priority: P2)

A requester replies and CCs a colleague. The colleague becomes a participant, receives one "You've been added to [SD-1042]" email with the public conversation so far and a portal sign-in link, and from then on receives ticket emails and can see the ticket in the portal. The requester or an agent can remove a participant.

**Why this priority**: Fernhill's primary ask; keeps partner bridges and colleagues in the loop without agent intervention.

**Independent Test**: As the requester, reply with a new CC address. Verify the CC'd address is a participant, receives exactly one added email with public history only, and then receives the next agent reply.

**Acceptance Scenarios**:

1. **Given** ticket `SD-1042`, **When** an authenticated email from the requester or a participant arrives on it with new addresses in To/CC, **Then** each new address (excluding desk addresses, the site's own reply addresses, agents and existing members) becomes a participant, up to the site's existing cap on new staged users per email.
2. **Given** a newly added participant, **When** they are added, **Then** they receive exactly one "You've been added to [SD-1042]" email with public replies oldest first, attachments as links, no internal notes, and a portal sign-in link.
3. **Given** an inbound email that fails sender authentication, is an auto-reply or bounce, or comes from someone not already on the ticket, **When** it carries new CC addresses, **Then** no participants are added.
4. **Given** a participant, **When** the requester (from the portal) or an agent (from the sidebar) removes them, **Then** they stop receiving ticket emails, lose portal access to the ticket, and the removal is recorded on the timeline.

---

### User Story 7 - Solve emails with transcript and satisfaction rating (Priority: P2)

When a ticket becomes Solved by any path, the requester and participants get a "Your request SD-1042 has been solved" email with a customer transcript PDF attached and a one-click Good/Bad rating with optional comment. Replying within 14 days reopens the ticket; later replies open a new ticket linked to the old one.

**Why this priority**: Tallis and Fernhill audit-file needs; CSAT is a success metric; depends on tickets.

**Independent Test**: Solve a ticket that has public replies and an internal note. Verify the solved email attachment contains all public replies and no internal note, and that clicking "Good" records the rating once.

**Acceptance Scenarios**:

1. **Given** a ticket with public replies and internal notes, **When** it is solved by agent, `#status solved`, macro, SLA rule or requester, **Then** exactly one solved email is sent to requester and current participants with `SD-1042-transcript.pdf` attached containing only the public conversation (authors, timestamps, attachment names).
2. **Given** a solved email, **When** the recipient clicks Good or Bad, **Then** the rating is recorded on the ticket for that recipient; a later click changes rather than duplicates it; an optional comment can be added.
3. **Given** a ticket solved 10 days ago, **When** the requester or a participant replies, **Then** the ticket reopens (status Open) and the SLA clock restarts.
4. **Given** a ticket solved 15 days ago, **When** the requester replies, **Then** a new ticket is created and linked to the old one.
5. **Given** a ticket solved N days ago where N is the desk's auto-close setting (default 14), **When** the auto-close check runs, **Then** the ticket becomes Closed.

---

### User Story 8 - Linked files are captured onto the ticket (Priority: P3)

When a requester or participant email contains a link to a file on one of the desk's trusted file hosts, the desk downloads the file (up to 250 MB) and attaches it to that reply, keeping the original link. Failed downloads produce an agent-only note and are retried twice.

**Why this priority**: Saves agents opening unknown links (median dump 140 MB at Kestrel); valuable but not blocking the core desk.

**Independent Test**: Send a requester email with a link to a file on a trusted public host. Verify the file is attached to that post, visible in ticket view and portal, and the original link remains.

**Acceptance Scenarios**:

1. **Given** a requester email containing a link to a trusted host, **When** processed, **Then** the file is downloaded, attached to that post, owned by the sender, and visible to agents and in the portal.
2. **Given** a link on a host that is not trusted, **When** processed, **Then** nothing is downloaded.
3. **Given** a lead adds `files.northwind.lan` to trusted hosts and that name resolves to a private network address, **When** a link to it arrives, **Then** it is downloaded only if a site admin has approved that exact host for private-network access; otherwise it fails with an agent-only note explaining that admin approval is needed.
4. **Given** a link on a trusted public host that redirects to a private network address, a loopback address, a cloud metadata address, or to a private-approved host, **When** fetched, **Then** the download is refused and an agent-only note records the URL and reason.
5. **Given** a file larger than 250 MB, **When** fetched, **Then** the download stops at the limit, nothing is attached, and an agent-only note records the reason.
6. **Given** a download fails for a transient reason, **When** it fails, **Then** an agent-only note with URL and reason is added and the download is retried 5 and 30 minutes later, at most twice.
7. **Given** an email from an agent, or an email that failed sender authentication, **When** it contains trusted-host links, **Then** no download is attempted.

---

### User Story 9 - Admins create desks and leads manage desk settings (Priority: P1 for creation, P3 for settings)

A site admin enables the feature, creates a desk from a group with an incoming email address, and picks the agent group, lead group, ticket prefix and the groups that macros may grant. Leads manage SLA policy, portal title/logo, trusted public file hosts and auto-close days.

**Why this priority**: Desk creation is a prerequisite for every other story; settings refinement can follow.

**Independent Test**: As an admin, create a desk; as a lead, change SLA policy and trusted hosts; as an agent, attempt the same and be refused. Verify staff log and timeline records.

**Acceptance Scenarios**:

1. **Given** the feature is disabled (default), **When** any user or email interacts with a group inbox, **Then** behaviour is exactly as today.
2. **Given** an admin, **When** they create a desk on a group without an incoming email address, **Then** creation is refused with an explanation.
3. **Given** an admin creates a desk or changes its agent/lead groups or grantable groups, **When** saved, **Then** the action is recorded in the staff action log.
4. **Given** a lead changes desk settings, **When** saved, **Then** a "settings changed" event with the lead as actor and the changed values is recorded; **Given** an agent who is not a lead attempts it, **Then** it is refused.
5. **Given** a desk with at least one ticket, **When** anyone tries to change its ticket prefix, **Then** the change is refused.

---

### Edge Cases

- **Subject quotes a reference from another desk or a non-existent reference**: treated as a new ticket on the receiving desk; references only match tickets of the desk the email was sent to.
- **Subject quotes several references**: the first reference that matches a ticket of this desk on which the sender is already requester, participant or agent is used; otherwise rule 4 of User Story 1 applies.
- **Requester replies from a different address than the original** (e.g. personal vs work): treated as a non-member sender — new linked ticket flagged "mentions SD-n"; an agent can merge or add the address as participant.
- **Removed participant replies by email**: treated as a non-member sender (new linked ticket), not re-added.
- **Auto-replies and bounces**: recorded on the ticket, never change status, never reopen a solved ticket, never add participants, never trigger file downloads or an added-participant email.
- **Agent emails the desk address with no ticket reference**: opens a new ticket with the agent as requester (existing group-inbox behaviour); commands still require a verified agent sender.
- **Sender is a member of both agent and lead groups**: treated once, as an agent with lead rights.
- **Staged-user cap reached**: addresses beyond the cap are not added; an agent-only note lists them.
- **Requester later creates a real forum account with the same email**: their tickets remain theirs; portal session and forum session stay separate.
- **Sign-in link requests flood**: requests are rate-limited per email address and per network origin; limits do not reveal whether an address has tickets.
- **Portal session cookie stolen or user removed**: every portal request re-checks that the user still exists and is still requester/participant of the ticket shown.
- **Macro deleted while an SLA rule references it**: the rule is disabled and leads see it marked as broken; no error is raised during the sweep.
- **Macro applied twice concurrently on the same ticket**: actions are idempotent where possible (tags, group add, assign); reply text is posted once per application.
- **Download source returns HTML (e.g. a share page) instead of a file**: attached as-is only if within size; otherwise agent-only note.
- **Ticket's underlying conversation deleted**: ticket disappears from portal and agent lists; its number is never reused.

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001**: The feature MUST be off by default behind a single site-wide setting; while off, group inbox behaviour MUST be unchanged.
- **FR-002**: Site admins MUST be able to create a desk from an existing group that has an incoming email address, choosing the agent group (that group), a lead group, a ticket prefix (default `SD`) and a list of grantable groups for macros. Only one desk per group.
- **FR-003**: Each desk MUST number tickets sequentially per desk, allocating the number at creation, never reusing it, and never issuing duplicates under concurrent creation.
- **FR-004**: The reference (`<PREFIX>-<number>`) MUST appear as `[<REF>]` in every email subject sent for the ticket, and in the portal, agent ticket lists and search.
- **FR-005**: A ticket MUST carry status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (a current agent of the desk, optional), requester, participants, SLA due time, and tags. New tickets start as New / Normal.
- **FR-006**: A ticket MUST be built on the existing group conversation so existing search, assign, bookmarks and review features keep working.
- **FR-007**: Leads MUST be able to bulk-convert existing group-inbox conversations into tickets, numbered in the conversations' creation order.
- **FR-008**: The ticket prefix MUST NOT be changeable once the desk has any ticket.

**Inbound email and threading**

- **FR-009**: The sender of each inbound email MUST be resolved by matching the From address against users' primary and secondary emails as the group inbox does today; unknown senders become staged users.
- **FR-010**: An inbound email to a desk address MUST be added to an existing ticket of that desk when its threading headers match a message sent or received for that ticket.
- **FR-011**: Otherwise, an inbound email MUST be added to an existing ticket of that desk when its subject contains that ticket's reference (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive) **and** the sender is already that ticket's requester, a current participant, or a desk agent/lead. This MUST work regardless of the group's "allow unknown sender replies" setting.
- **FR-012**: When the subject contains a reference but the sender is not on that ticket, the system MUST open a new ticket linked to and flagged as mentioning the referenced ticket, and MUST NOT give the sender any access to the referenced ticket.
- **FR-013**: Auto-replies and bounces (detected as today) MUST be recorded on the ticket but MUST NOT change status, reopen, add participants, trigger downloads or send added-participant emails.
- **FR-014**: Inbound emails that fail sender authentication MUST follow the site's existing handling (held for review), and MUST NOT add participants, apply commands, trigger downloads or be emailed onward.

**Agent email**

- **FR-015**: When an inbound email's sender is a member of the desk's agent or lead group **and** the sender is verified — either the email arrived on a reply address unique to that agent, or it passes sender authentication aligned with the From address — the email MUST be posted as that agent (as a reply, or as an internal note with `#note`), MUST NOT add the agent as a participant, and MUST count for SLA exactly as an in-app reply.
- **FR-016**: For a verified agent email, leading command lines (`#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username|me`, `#macro <name>`) MUST be applied as that agent with the same permission checks as in-app, and stripped from the posted text.
- **FR-017**: Unknown or invalid commands MUST be ignored, stripped, and listed in an agent-only note on the ticket.
- **FR-018**: An email from an agent's address that cannot be verified MUST NOT apply commands or be sent to requesters/participants; it MUST be held for agent review with an explanatory agent-only note.
- **FR-019**: For non-agent senders, command-like lines MUST be posted as ordinary text.

**Participants**

- **FR-020**: For an authenticated, non-automated email on a ticket from its requester or a current participant, every From/To/CC address not already requester, participant or agent MUST be added as a participant (staged user if needed), skipping all desk addresses and the site's own reply addresses, and respecting the site's existing cap on staged users created per email.
- **FR-021**: A newly added participant MUST receive exactly one "You've been added to [REF]" email containing public replies only (oldest first, attachments as links) and a portal sign-in link.
- **FR-022**: The requester (portal) and agents (sidebar) MUST be able to remove a participant; removal MUST immediately stop emails to them and revoke their portal access to the ticket.

**Internal notes**

- **FR-023**: Internal notes MUST be visible only to the desk's agent and lead groups and site admins, for that desk's tickets only; site-wide whisper visibility settings MUST remain unchanged.
- **FR-024**: Internal notes and agent-only notes MUST never be emailed to requesters or participants, never shown in the portal, never included in any customer-facing transcript, and never count as a public reply for SLA.

**Macros**

- **FR-025**: A macro MUST have a name, optional reply text with placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, `{{ticket.subject}}`, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or a named agent), add requester to group, add internal note.
- **FR-026**: Placeholder values MUST be inserted as plain text; markup in substituted values MUST NOT be interpreted.
- **FR-027**: Any agent of the desk MUST be able to create, edit and delete that desk's macros; macros are shared across the desk and show who last edited them.
- **FR-028**: The "add requester to group" action MUST only target groups a site admin has approved as grantable for that desk; the picker MUST list only those groups. Site-wide staff/automatic groups MUST NOT be grantable.
- **FR-029**: Macro actions MUST be authorized against the desk's own limits (current agent group membership for the applying agent, current grantable groups, current agents for named assignees) at the time of application, not against an all-powerful system identity. Actions failing those checks MUST be skipped with an agent-only note while the remaining actions run.
- **FR-030**: A macro MUST produce the same result whether applied from the composer, by `#macro` email, via the API, or by an SLA rule. Reply text is posted as the applying agent, or as the desk's automated author for SLA rules.
- **FR-031**: Every macro application and each resulting action MUST be recorded on the ticket timeline with the triggering agent (or the SLA rule) as actor; group additions MUST also appear in the group's membership history.
- **FR-032**: Leads MUST be able to define SLA rules (a ticket condition plus a macro); rules MUST be evaluated at least every 10 minutes and apply their macro at most once per qualifying state.

**Linked files**

- **FR-033**: When a verified requester or participant email contains a link whose host exactly matches the desk's trusted file hosts list, the system MUST download the file (max 250 MB), attach it to that post owned by the sender, and keep the original link in the post.
- **FR-034**: The desk MUST ship with trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`.
- **FR-035**: Leads MUST be able to add and remove trusted file hosts. By default, downloads (including every redirect hop) MUST only connect to public internet addresses.
- **FR-036**: Downloading from a host that resolves to a private network address MUST require a site admin to approve that exact host for private-network access for that desk. That approval MUST apply only to that host's own requests for that desk — never to other site downloads, never to redirect targets, and never to loopback, link-local or cloud-metadata addresses.
- **FR-037**: Redirects MUST be followed (share links redirect to content hosts), with every hop re-validated against FR-035/FR-036.
- **FR-038**: On download failure the system MUST add an agent-only note with URL and reason and retry twice (5 and 30 minutes later); permanent failures (too large, blocked address, untrusted redirect) MUST NOT be retried.

**Requester portal**

- **FR-039**: The portal sign-in page MUST accept an email address and send a sign-in link only if the address has at least one ticket, with an identical response either way; requests MUST be rate-limited per address and per origin.
- **FR-040**: Sign-in links MUST be single-use, valid 30 minutes, and stored only in a form that cannot be used to reconstruct the link.
- **FR-041**: Following a valid link MUST establish a portal-only session (30 days) scoped to the portal; it MUST NOT create a forum login, MUST NOT make the person appear signed in on the forum, and MUST NOT count them as an active forum user.
- **FR-042**: The portal ticket list MUST show tickets where the portal user is requester or a current participant, newest first, 30 per page, with reference, subject, status and last update; Closed tickets are included and labelled.
- **FR-043**: The portal ticket page MUST show public replies and attachments, status, a reply box and "Mark as solved"; requesters and participants can reply (posted as them) and mark solved.
- **FR-044**: Every portal request MUST re-check the person's access to the ticket(s) shown; tickets the person is not on MUST be indistinguishable from non-existent tickets.
- **FR-045**: Portal state-changing actions MUST be protected against cross-site request forgery.
- **FR-046**: Each portal page MUST also be available as structured data for the portal UI. Portal responses containing personal data MUST NOT be stored in or served from any cache shared between visitors.
- **FR-047**: Desk portal title and logo set by leads MUST be shown on portal pages.

**Solve, transcript, CSAT, lifecycle**

- **FR-048**: On transition to Solved by any path, the system MUST send one solved email to the requester and current participants with a customer transcript PDF named `<REF>-transcript.pdf` attached.
- **FR-049**: There MUST be one transcript generator with two audiences: the agent export (all public replies and all internal notes, clearly marked) and the customer transcript (public replies only). The customer transcript MUST never contain internal or agent-only notes.
- **FR-050**: The solved email MUST include a one-click Good/Bad rating with optional comment; each recipient's latest rating is recorded on the ticket; rating links MUST be specific to the ticket and recipient.
- **FR-051**: A reply from the requester or a participant within 14 days of solving MUST reopen the ticket; later replies MUST open a new ticket linked to the old one.
- **FR-052**: Solved tickets MUST auto-close after the desk's configured number of days (default 14).

**API, permissions, audit**

- **FR-053**: Agents and leads MUST be able to list desk tickets, read and update a ticket, apply a macro and add a note through the API, under read and write scopes for this feature; each call is subject to the same permission checks as the UI.
- **FR-054**: Permissions MUST follow this matrix: requester and participant — portal view of their tickets, reply, mark solved, requester removes participants; agent — view desk tickets, reply, notes, status/priority/assign, participants, macros, export; lead — agent rights plus desk settings; site admin — all, plus desk creation and group choices.
- **FR-055**: Every status, priority, assignment, macro application, participant change and settings change MUST be recorded on the ticket/desk timeline with actor; desk creation and group changes MUST be recorded in the staff action log.
- **FR-056**: The system MUST emit ticket lifecycle events (created, updated, solved, closed) that existing site automation can react to; no outbound webhooks in v1.
- **FR-057**: Agents MUST have a desk dashboard showing tickets per status, SLA breaches, first-response time and CSAT; individual agents see their own CSAT, leads see all agents'.
- **FR-058**: SLA due times MUST be computed on a 24/7 clock from the desk's SLA policy (targets per priority); only public agent replies satisfy a first-response target.
- **FR-059**: All user-facing strings MUST be translatable.

### Key Entities

- **Desk**: A help desk built on one group inbox. Agent group, lead group, ticket prefix, next ticket number, trusted public file hosts, admin-approved private file hosts, admin-approved grantable groups, SLA policy, portal title/logo, auto-close days.
- **Ticket**: One customer conversation on a desk. Desk, underlying conversation, number/reference, requester, status, priority, assignee, SLA due time, solved time, linked tickets.
- **Participant**: A non-agent person on a ticket other than the requester. Ticket, person, how they were added (email From, email CC, agent, portal), when.
- **Internal note / agent-only note**: Agent-visible message on a ticket; never customer-visible.
- **Macro**: Shared desk template. Name, reply text, ordered actions, last editor.
- **SLA rule**: Desk condition (e.g. "Pending for 5 days") and the macro to apply.
- **Portal sign-in link**: Single-use, 30-minute credential for a person; stored non-reversibly; used-at time.
- **Portal session**: Portal-only identity for a requester/participant, 30 days, separate from forum sessions.
- **Satisfaction rating**: Per ticket and recipient — Good/Bad, optional comment, time.
- **Ticket event**: Timeline entry — ticket, actor (person or SLA rule), kind, details, time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Duplicate-ticket rate (customer replies that open a new conversation instead of threading) at Northwind falls from 23% to under 3% within 4 weeks of beta.
- **SC-002**: Median clicks per solved ticket at Northwind and Kestrel falls from 9 to 4 or fewer.
- **SC-003**: During a solved wave of 1,400 solved emails producing ~5,200 portal views in 20 minutes, 95% of portal pages load in under 300 ms, and forum page response times for other users do not degrade by more than 10%.
- **SC-004**: CSAT response rate exceeds 15% of solved emails.
- **SC-005**: 100% of verified agent email replies are posted under the agent's name, and 0% add the agent as a participant.
- **SC-006**: Zero internal notes appear in any customer-facing email, transcript or portal page across the beta (verified by automated checks on every customer-facing output).
- **SC-007**: Zero instances of a portal visitor seeing another person's tickets, and zero tickets exposed to a sender who only quoted a reference.
- **SC-008**: An agent can handle a ticket end-to-end (reply, change status/priority/assignee, apply macro, add note, solve) from email alone.
- **SC-009**: 95% of trusted-host linked files up to 250 MB are attached to the ticket within 10 minutes of the email arriving.
- **SC-010**: A requester can go from "enter email" to seeing their ticket list in under 2 minutes, without creating an account.

## Assumptions

**Resolved open questions (PRD §13)**

- Ticket prefix is locked once a desk has tickets (PRD leaning "no").
- CSAT: agents see their own ratings; leads and admins see all agents'.
- Closed tickets appear in the portal list by default, labelled Closed.
- Transcripts are PDF in v1.
- SLA uses a 24/7 clock in v1; per-desk business hours are deferred.

**Deliberate deviations from the PRD design (security and privacy)** — the PRD's goals are kept; these change how they are achieved. Each should be confirmed with the PM, eng lead and email reviewer during `/speckit-clarify` or planning.

- **Portal caching (PRD §9.4)**: The PRD proposes serving portal pages through the shared logged-out cache for one minute. That cache ignores the visitor's cookies, so one requester's ticket list would be served to the next visitor of the same address — a cross-customer data leak. Decision: personal portal pages are never served from a shared cache (FR-046); the 300 ms p95 target (SC-003) must be met by efficient queries and per-person caching instead. Only the sign-in page, which has no personal data, may be shared-cached.
- **Customer transcript (PRD §5.7)**: The PRD says the solved email transcript comes from the same renderer as Export transcript, which includes every internal note — contradicting G4. Decision: one renderer, two audiences; the customer version contains public replies only (FR-049).
- **Subject-reference threading (PRD FR-6)**: References are sequential and guessable. Letting any sender join a ticket by quoting a reference — with FR-9 then adding them as a participant and FR-10 emailing them the conversation — would let anyone read any ticket. Decision: subject-reference matching applies only to senders already on the ticket or desk agents; others get a new linked ticket (FR-011/FR-012). This still covers the Northwind cases (Outlook mobile, forwarded mail and partner bridges reply from addresses already on the ticket).
- **Agent identification by From address (PRD FR-7)**: From addresses are easy to forge, and agent emails can run commands and macros (including group grants). Decision: agent handling and commands require a verified agent sender — the agent's personal reply address or sender authentication aligned with From (FR-015/FR-018). Sites that want shared-address agent commands must have sender authentication results available.
- **Participant auto-add (PRD FR-9)**: Restricted to authenticated, non-automated emails already on the ticket (FR-020), so a forged or misrouted email cannot pull an outsider into a ticket's history.
- **Macros running as the system user (PRD §7.3)**: Running every action as the all-powerful system user would let any agent create a macro that adds requesters to any site group, including private or privileged ones, through a picker that lists every site group (PRD FR-16). Decision: macro actions are checked against desk-scoped limits at application time. Group grants are limited to an admin-approved grantable list, with staff/automatic groups excluded (FR-028/FR-029). Macros still behave the same on all four paths and keep working after their author leaves, because checks use the applying agent (or the SLA rule) and the desk configuration, not the author.
- **Private file hosts (PRD §7.4, FR-20)**: Letting leads (non-admins) add hosts that then bypass private-network protection, together with followed redirects and customer-supplied links, would let anyone reach internal services and cloud metadata from the server. Decision: leads manage public trusted hosts; private-network access needs per-host site admin approval, applies only to that exact host (never to redirect targets), and never to loopback/link-local/metadata addresses. Every redirect hop is re-validated (FR-035–FR-037). Northwind and Fernhill need a one-time admin approval for their on-prem hosts.

**Other assumptions**

- Requesters and participants are represented as staged users (or their real accounts), exactly as group inboxes do today; no forum login is created for them.
- An agent who emails the desk address with no ticket reference opens a ticket as its requester, matching today's group inbox behaviour.
- Rating links in solved emails may be prefetched by mail scanners; a click opens a confirmation page that records the rating, so a prefetch alone does not record one.
- Sign-in link requests are rate-limited (indicatively 3 per address per 15 minutes and 20 per origin per hour), tuned during planning.
- Hosting availability (Business and Enterprise plans) is a packaging concern outside this spec.
- The reopen window (14 days) and default auto-close (14 days) are aligned; the reopen window follows the desk's auto-close setting when changed.
- Out of scope for v1: live chat, phone, social channels, AI drafting/triage, a customer knowledge base, multi-brand domains, billing/seat licensing, outbound webhooks, HTML transcripts, business-hours SLA.
- Depends on the existing group inbox stack: incoming email processing, staged users, group SMTP/site mail, message-ID threading, sender authentication handling, assign, whispers, uploads, PDF generation and site automation events.
