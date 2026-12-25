# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3). Turn a group inbox into a lightweight help desk: tickets with references, statuses, priorities, assignees and SLA clocks; agents working from Discourse or from their mailbox; macros; internal notes; participants via CC; linked-file capture; a requester portal that needs no forum account; solved email with transcript and satisfaction rating."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every email conversation becomes a referenced ticket that replies find (Priority: P1)

A customer emails the support address and gets an acknowledgement whose subject carries a short reference such as `[SD-1042]`. When they (or a colleague, a partner ticketing bridge, or a phone-bound mail app that strips threading information) reply, the reply lands on the same ticket, because the reference in the subject is enough to find it. Agents see one conversation with full context instead of duplicates.

**Why this priority**: This is the foundation (G1) and the top customer ask. Nothing else works without tickets, and the main pain at the largest design partner is 23% of replies opening a duplicate conversation.

**Independent Test**: Enable a desk on a group with an incoming address, send an email, confirm a ticket `SD-n` (status New, priority Normal) and an acknowledgement with `[SD-n]` in the subject. Reply with threading information removed but the reference in the subject; confirm the reply joins the ticket.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` and next number 1042, **When** an unknown customer emails the desk address, **Then** a ticket `SD-1042` is created with status New and priority Normal, the sender is represented without a forum login, and the acknowledgement subject contains `[SD-1042]`.
2. **Given** ticket SD-1042 whose requester is a customer, **When** that customer replies with no threading information but a subject containing `SD-1042`, `[SD-1042]`, `SD 1042` or any letter-case variant, **Then** the reply is added to SD-1042 and no new ticket is created.
3. **Given** the group's "allow unknown sender replies" setting is off, **When** a known participant's reply is matched only by subject reference, **Then** it is still added to the ticket.
4. **Given** ticket SD-1042 belongs to customer A, **When** an unrelated, unknown sender emails the desk with `SD-1042` in the subject, **Then** the message does not join SD-1042, does not reveal or grant access to it, and opens a separate new ticket that agents see as referencing SD-1042 (see FR-007).
5. **Given** a ticket SD-1042 and another desk's ticket also numbered 1042, **When** a reply quotes a reference with the other desk's prefix, **Then** it is matched only against tickets of the desk that received the email.
6. **Given** a ticket solved more than 14 days ago, **When** the requester replies, **Then** a new ticket is opened and linked to the old one; **Given** solved fewer than 14 days ago, **Then** the ticket reopens.
7. **Given** an automatic reply or bounce arrives for a ticket, **When** it is processed, **Then** it is recorded on the ticket but the ticket's status does not change and no acknowledgement is sent in response.

---

### User Story 2 - Agents work a ticket end-to-end from their mailbox (Priority: P1)

An agent replies from their phone's mail app to a desk email. The reply is posted under the agent's own name, counts as an agent response for the SLA, and does not turn the agent into an external participant. Command lines at the top of the email set status, priority and assignee, apply a macro, or turn the email into an internal note. A lead can approve a case with just `#status solved`.

**Why this priority**: G2 and a primary ask of two partners; about a third of agent replies are sent from a mailbox today.

**Independent Test**: As an agent, reply to a desk email with `#status solved` followed by reply text; confirm the post is attributed to the agent, commands are removed from the text, the status becomes Solved and the timeline records the agent as actor.

**Acceptance Scenarios**:

1. **Given** an agent in the agent group whose email is verified, **When** they reply to a desk notification, **Then** the reply is posted as that agent and the agent is not listed as a participant.
2. **Given** an agent email beginning with `#note`, **When** processed, **Then** the whole email becomes an internal note and nothing is sent to the requester or participants.
3. **Given** an agent email starting with `#status pending`, `#priority high`, `#assign @name` or `#assign me`, **When** processed, **Then** each change is applied as that agent and recorded on the timeline, and the command lines are removed from the posted text.
4. **Given** `#macro Grant beta access`, **When** processed, **Then** the result is the same as applying that macro from the composer (see User Story 5).
5. **Given** an unknown command or invalid value (for example `#status banana`), **When** processed, **Then** it is ignored and listed in a short agent-only note; valid commands in the same email still apply.
6. **Given** a sender who is not an agent or lead writes lines beginning with `#status solved`, **When** processed, **Then** they are posted as ordinary text and change nothing.
7. **Given** an email whose `From` address claims to be an agent but cannot be authenticated to the standard the site already requires for trusting a reply, **When** processed, **Then** it is treated as an ordinary customer message: no agent attribution, no commands, no internal-note behaviour.
8. **Given** an agent forwards back a customer email they were CC'd on, **When** processed, **Then** it updates the ticket under the agent's name.

---

### User Story 3 - Requesters see their tickets without a forum account (Priority: P1)

A customer who only ever emails goes to the support portal, enters their email, receives a sign-in link, and sees a list of their tickets and each ticket's public replies and attachments. They can reply or mark the ticket solved. They never get a forum login and never appear signed in on the forum. On release days the portal remains fast for everyone at once.

**Why this priority**: G3 and G6; second-highest customer ask and the headline need of a design partner.

**Independent Test**: Request a link for an email with tickets, follow it, view the list and a ticket, reply and mark solved; check that no forum session was created and that a second customer never sees the first customer's data.

**Acceptance Scenarios**:

1. **Given** an email address with at least one ticket, **When** it is entered on the portal sign-in page, **Then** a sign-in link is emailed, valid 30 minutes and usable once; **Given** an address with no tickets, **Then** the on-screen response is identical and no email is sent.
2. **Given** a valid link, **When** followed, **Then** a portal session of 30 days starts, limited to the portal, and the visitor is not signed in to the forum, is not counted as an active forum user and sees no forum interface.
3. **Given** a used or expired link, **When** followed, **Then** the visitor is told it is no longer valid and offered a new one.
4. **Given** a signed-in requester or participant, **When** they open "my tickets", **Then** they see only tickets they requested or are a participant on, newest first, 30 per page, each with reference, subject, status and last update.
5. **Given** a ticket with public replies and internal notes, **When** opened in the portal (page or its data feed), **Then** only public replies and attachments appear; internal notes, agent-only notes and internal event details never do.
6. **Given** a requester or participant on a ticket, **When** they reply in the portal, **Then** the reply is posted as them and behaves like an emailed reply; **When** they mark it solved, **Then** the solved flow runs.
7. **Given** two different requesters load the portal list in quick succession, **When** the portal is under load, **Then** each only ever receives their own tickets; one person's portal pages are never served to another person.
8. **Given** 1,400 solved emails sent within an hour that produce about 5,200 portal views in 20 minutes, **When** customers click through, **Then** 95% of portal page views complete in under 300 ms.
9. **Given** a portal user whose email belongs to a real forum account, **When** they use the portal, **Then** the portal session still grants no forum access and no portal action exceeds what a requester may do.
10. **Given** repeated sign-in requests for one address or from one source, **When** a threshold is exceeded, **Then** further requests are limited without revealing whether the address has tickets.

---

### User Story 4 - Customers loop in colleagues; participants stay safe (Priority: P2)

A requester CCs a colleague. The colleague becomes a participant, receives a "You've been added to [SD-1042]" email with the public conversation so far and a portal sign-in link, and from then on receives ticket emails and sees the ticket in the portal. The requester or an agent can remove them.

**Why this priority**: Real customer behaviour (partner bridges, IT service desks) but the ticket and portal work without it.

**Independent Test**: Reply as the requester with a CC; confirm one participant added, one "added" email containing only public replies, and the colleague can view the ticket in the portal.

**Acceptance Scenarios**:

1. **Given** the requester, an existing participant or an agent emails the ticket with new addresses in From/To/CC, **When** processed, **Then** each new address (excluding the requester, current participants, agents, desk addresses and the site's own reply addresses) becomes a participant, up to the existing per-email staged-user cap.
2. **Given** an unknown sender, or a sender who matched only by guessing a reference, **When** their email lists other addresses, **Then** no one is added as a participant and no conversation history is emailed.
3. **Given** a newly added participant, **When** added, **Then** they get exactly one "added" email with public replies oldest-first, attachments as links and a sign-in link; internal notes are never included.
4. **Given** a participant, **When** the requester or an agent removes them in the sidebar or the portal, **Then** they stop receiving ticket emails and lose portal access to the ticket.
5. **Given** a participant who is removed, **When** they email the ticket later, **Then** they are not re-added automatically unless an eligible sender adds them again.

---

### User Story 5 - Macros that reply and act, safely (Priority: P2)

Agents build a shared library of macros. A macro has a name, optional reply text with placeholders, and ordered actions: set status, set priority, add tags, assign, add the requester to a group, add an internal note. Applying a macro gives the same outcome from the composer, an emailed `#macro` command, the API, or an SLA rule, and keeps working when its author leaves.

**Why this priority**: G5; third-highest ask, but depends on tickets (P1).

**Independent Test**: Create "Grant beta access" (reply text, set Open, add requester to `beta-testers`); apply it by all four paths on separate tickets and compare outcomes.

**Acceptance Scenarios**:

1. **Given** a macro, **When** applied by composer, `#macro`, API or SLA rule, **Then** the reply text (placeholders filled), status, priority, tags, assignment, group membership and notes are identical across paths, apart from who is credited with the reply (the applying agent, or the desk's system identity for SLA rules).
2. **Given** any agent, **When** they create, edit or delete a macro, **Then** the library is shared desk-wide and each macro shows who last edited it.
3. **Given** the author of a macro has been removed from the agent group, **When** another agent applies the macro, **Then** it works as before.
4. **Given** an "add requester to group" action, **When** configured, **Then** only groups on the permitted-target list set by the site administrator can be chosen. Staff, automatic, owner-restricted or otherwise privileged groups are never permitted, and the same check is enforced again whenever the macro runs, so an agent cannot use a macro to give a customer access the agent could not give directly.
5. **Given** a customer-controlled value (name or subject) inserted through a placeholder, **When** the reply is posted, **Then** it appears as plain text and cannot create mentions, formatting or links that act on others.
6. **Given** a macro referencing a deleted tag, group or named agent who has left the agent group, **When** applied, **Then** the remaining actions run, the failed action is reported in an agent-only note, and the failure is on the timeline.
7. **Given** a group add, **When** performed by a macro, **Then** it is recorded in group history and the timeline with the applying agent (or `system` for SLA rules) as the credited actor.
8. **Given** the same macro applied twice to one ticket by retry or double-click, **When** processed, **Then** actions are idempotent: no duplicate notes or duplicate group history entries.

---

### User Story 6 - Agents work tickets in Discourse with internal notes and transcripts (Priority: P2)

In the web interface an agent sees the conversation with a ticket sidebar (status, priority, assignee, SLA due time, requester, participants, linked files), replies publicly, posts internal notes visible only to agents and leads, applies macros from the composer, and exports a PDF transcript of the complete ticket.

**Why this priority**: Core agent experience, but each piece can be delivered after P1 stories.

**Independent Test**: Post a note and a reply; confirm the requester and participants see only the reply by email and in the portal; export the transcript and confirm it contains both.

**Acceptance Scenarios**:

1. **Given** an internal note, **When** posted, **Then** it is visible only to members of the agent and lead groups (and site admins), is never emailed to requesters or participants, never shown in the portal, and does not stop or satisfy the SLA first-response clock.
2. **Given** site-wide whisper permissions, **When** the desk is enabled, **Then** those permissions do not change for any non-desk conversation.
3. **Given** an agent or lead, **When** they export the transcript, **Then** the PDF has every public reply and every internal note, oldest first, with author, timestamp and attachments, and is clearly marked as internal.
4. **Given** a requester or participant, **When** they try to reach the export, **Then** it is refused.
5. **Given** a lead, **When** they open any ticket of the desk, **Then** they can see and act on it, even if they are not in the agent group.

---

### User Story 7 - Customers share large files by link and agents get the file (Priority: P2)

When a requester or participant email contains a link to a trusted file host, the desk fetches the file (up to 250 MB) and attaches it to that reply; the original link stays. The requester sees the attached copy in the portal. Leads can add their own file hosts, including on-premises servers, with appropriate approval.

**Why this priority**: Important for two partners (crash dumps), but independent of the other stories.

**Independent Test**: Email a link on a shipped trusted host to a small test file; confirm it is attached. Add a host, confirm it is used. Simulate failure; confirm an agent note and two retries.

**Acceptance Scenarios**:

1. **Given** the shipped trusted hosts (drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com, app.box.com), **When** a customer email links to one, **Then** the file is fetched, attached to that reply as an upload attributed to the email's sender, and the link remains.
2. **Given** a link to a host not on the list, **When** processed, **Then** nothing is fetched.
3. **Given** a download fails (unreachable, too large, disallowed file type, link expired), **When** processed, **Then** an agent-only note records the URL and the reason, and fetching is retried twice, 5 and 30 minutes later.
4. **Given** a file over 250 MB, **When** fetched, **Then** it is not attached and the agent note says it exceeded the limit.
5. **Given** a lead adds an on-premises host (for example an internal crash-dump server), **When** it resolves to a private network address, **Then** it is fetched only after a site administrator has approved that host for that desk; until approved, the lead sees it as "pending approval" and the agent note explains why files from it are not fetched.
6. **Given** any trusted host redirects to another location, **When** the redirect points to a private, loopback or cloud-metadata address that is not itself an approved host, **Then** the fetch is refused and noted for agents.
7. **Given** approval of a private host for one desk, **When** any other site feature, desk, avatar download or embed fetches from that host, **Then** the approval has no effect there.
8. **Given** the file type is not allowed by the site's normal upload rules, **When** processed, **Then** it is not attached and the reason is noted.
9. **Given** the link was in an email from someone not eligible to add content (see FR-007), **When** processed, **Then** nothing is fetched.

---

### User Story 8 - Solved email with transcript and satisfaction rating (Priority: P3)

When a ticket is solved (by an agent, `#status solved`, a macro or the requester), the requester and participants receive "Your request SD-1042 has been solved" with a transcript PDF attached and a one-click Good/Bad rating with optional comment.

**Why this priority**: Valuable for audit files and CSAT metrics, but not needed for the desk to function.

**Independent Test**: Solve a ticket that contains internal notes; check the email, open the attached PDF and rate.

**Acceptance Scenarios**:

1. **Given** a ticket that moves to Solved by any route, **When** it happens, **Then** requester and participants each receive one solved email named for the reference, with `SD-1042-transcript.pdf` attached.
2. **Given** the ticket has internal notes, **When** the solved email is generated, **Then** the customer transcript contains public replies and their attachments only, with the same layout and rendering as the agent export; no internal note, agent-only note or internal event appears in the email, attachment or links.
3. **Given** a recipient selects Good or Bad, **When** the one-click link is used, **Then** the rating (and optional comment) is recorded on the ticket once per recipient and is not guessable or transferable to other tickets.
4. **Given** a ticket is solved, reopened and solved again, **When** solved again, **Then** a new solved email is sent and a new rating can be given.
5. **Given** the transcript cannot be generated, **When** solving, **Then** the solved email is still sent without the attachment, and agents are notified of the failure.

---

### User Story 9 - Leads and admins configure and convert desks (Priority: P3)

A site admin enables the feature, creates a desk from a group that has an incoming email address, picks the agent and lead groups, and approves permitted macro group targets and private file hosts. Leads set prefix, SLA policy and rules, portal title and logo, trusted hosts and auto-close days, and bulk-convert existing group conversations into tickets. Leads and admins can see dashboards.

**Why this priority**: Required to operate, but setup is a one-time activity.

**Independent Test**: Create a desk, change settings as a lead, convert 20 existing conversations, and review the timeline and staff log.

**Acceptance Scenarios**:

1. **Given** the feature is disabled (default), **When** anyone emails a group inbox, **Then** behaviour is exactly as today; no ticket numbering, portal, or subject changes occur.
2. **Given** a group without an incoming email address, **When** an admin tries to create a desk from it, **Then** it is refused with an explanation. A group can have at most one desk.
3. **Given** a lead (non-admin), **When** they try to create a desk or change the agent or lead group, **Then** it is refused; **When** they change desk settings, **Then** the change is recorded with their name.
4. **Given** existing group conversations, **When** a lead runs bulk conversion, **Then** each becomes a ticket numbered in creation order, repeat runs do not create duplicates, and numbers are never reused even if a run fails midway.
5. **Given** tickets exist, **When** a lead tries to change the prefix, **Then** it is refused (existing references in customers' emails must keep working).
6. **Given** SLA policy and rules (for example "when Pending for 5 days, apply Auto-close"), **When** the condition is met, **Then** the rule fires once per qualifying period, and records `system` as the actor.
7. **Given** a solved ticket untouched for the auto-close period (default 14 days), **When** it elapses, **Then** the ticket becomes Closed.
8. **Given** a lead, **When** they view dashboards, **Then** they see tickets per status, SLA breaches, first-response time and CSAT by agent; an agent sees their own CSAT only.

---

### Edge Cases

- Two emails for a new conversation arrive at the same moment: each gets a distinct number, none skipped silently, none reused.
- A reference is quoted that does not exist, belongs to another desk, or has a different prefix: treated as no match, opens a new ticket.
- A subject contains several references: the first valid one the sender is entitled to is used.
- A customer replies to a solved or Closed ticket (see Story 1 scenario 6).
- An email has an attachment and also a trusted link: both are retained.
- A requester's address is later merged into a real account: their tickets and portal access follow the account.
- An agent is removed from the agent group: later emails from them are treated as ordinary senders; earlier posts stay attributed to them.
- An agent is also the requester of a ticket (testing): their email is treated as agent work.
- A participant is also an agent: they are treated as an agent.
- The solved email recipient list is empty or all addresses bounce: the ticket is still solved.
- Very long threads and large attachments: transcript generation completes, or fails gracefully (Story 8 scenario 5).
- A customer sends the same sign-in request many times: only the latest link is valid, and requests are rate limited.
- Email security scanners open sign-in links automatically: a link is consumed only by a deliberate action, not by a plain preview fetch.
- Whether a ticket subject, requester name or file name contains markup: it is shown as text everywhere.

## Requirements *(mandatory)*

### Functional Requirements

**Desks and tickets**

- **FR-001**: A site admin MUST be able to create a desk from an existing group that has an incoming email address, designating that group as the agent group, a lead group, and a ticket prefix (default `SD`). A group MUST have at most one desk.
- **FR-002**: Each desk MUST number tickets sequentially (`SD-1`, `SD-2`, …), allocated at creation, never reused, without gaps being filled and without duplicates under concurrent arrivals.
- **FR-003**: The reference MUST appear in every email subject sent for the ticket as `[SD-n]`, in the portal, in agent ticket lists and in search.
- **FR-004**: Tickets MUST carry status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (an agent), requester, participants, SLA due time and tags. New tickets start as New/Normal.
- **FR-005**: A lead MUST be able to convert existing group conversations to tickets in bulk, numbered in creation order, safely repeatable.
- **FR-006**: The ticket prefix MUST NOT be changeable once the desk has tickets.

**Inbound email**

- **FR-007**: An inbound email MUST join an existing ticket of the receiving desk if (a) its reply headers match a message the desk sent or received for that ticket, or (b) its subject contains that desk's reference in any of the forms `[SD-n]`, `SD-n`, `SD n`, case-insensitively, regardless of the group's "allow unknown sender replies" setting. Matching alone MUST NOT grant access: a subject-matched email joins the ticket only if its sender is the requester, a current participant or an agent/lead. Otherwise it opens a new ticket flagged to agents as referencing the original; the original ticket's content and existence are not disclosed to that sender.
- **FR-008**: The sender MUST be resolved from the `From` address using the same lookup the group inbox uses today (primary or secondary address); unknown senders MUST become staged users, never forum logins.
- **FR-009**: An email from a member of the agent or lead group MUST be treated as that agent working the ticket (posted under their name, SLA effect as an agent response, not added as participant) only when the message's authenticity meets the standard the site already requires before trusting a reply; otherwise it is treated as an ordinary sender and its commands are inert.
- **FR-010**: Agent emails MUST support command lines before the reply text: `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username` / `#assign me`, `#macro <name>`. Commands are stripped from the posted text; unknown or invalid commands are ignored and listed in an agent-only note; non-agents' command lines are plain text.
- **FR-011**: Auto-replies and bounces MUST be recorded on the ticket and MUST NOT change status, reopen a ticket, create a participant or trigger acknowledgements.
- **FR-012**: A reply to a Solved ticket within 14 days MUST reopen it; after that it MUST open a new ticket linked to the old one.

**Participants**

- **FR-013**: When an eligible sender (requester, current participant or agent) emails a ticket, every other address in From/To/CC that is not the requester, a participant, an agent, a desk address or a site reply address MUST be added as a participant (staged user if needed), subject to the existing per-email staged-user cap. Each participant records how and when they were added.
- **FR-014**: A newly added participant MUST receive exactly one "You've been added to [SD-n]" email with public replies oldest-first, attachments as links, and a portal sign-in link; internal content MUST NOT appear.
- **FR-015**: The requester or an agent MUST be able to remove a participant from the ticket sidebar or portal; removed participants lose email and portal access to the ticket.

**Internal notes**

- **FR-016**: Internal notes MUST be visible only to agent and lead groups (and site admins) on desk tickets only, without changing site-wide whisper permissions elsewhere.
- **FR-017**: Internal notes, agent-only notes (command errors, download failures, macro failures) and timeline details MUST NOT appear in any email, attachment, link or page delivered to a requester or participant, and MUST NOT count as a public reply for SLA.

**Macros**

- **FR-018**: A macro MUST have a name, optional reply text with placeholders (requester name, ticket reference, agent name, ticket subject) and an ordered list of actions: set status, set priority, add tags, assign (applying agent or a named agent), add requester to a group, add internal note. Placeholder values MUST be inserted as plain text.
- **FR-019**: Any agent MUST be able to create, edit and delete macros; macros are shared desk-wide and show who last edited them. Macros MUST keep working after their author leaves.
- **FR-020**: The "add requester to group" action MUST only offer and execute for groups on a site-admin-maintained permitted list for the desk, which MUST exclude staff/admin/moderator, automatic and trust-level groups; the check MUST run at both save and apply time.
- **FR-021**: A macro MUST produce the same result when applied from the composer, from email, from the API and from an SLA rule.
- **FR-022**: Macro application MUST be idempotent per application and failures of one action MUST NOT block the rest, and MUST be reported in an agent-only note.

**Linked files**

- **FR-023**: Links in emails from eligible requesters/participants whose host is on the desk's trusted list MUST be fetched (max 250 MB), attached to that reply as an upload attributed to the sender, original link retained, subject to the site's normal upload rules.
- **FR-024**: The shipped trusted hosts list MUST be as listed in User Story 7; leads MUST be able to add and remove hosts.
- **FR-025**: A trusted host that resolves to a private network address MUST be fetched only once a site administrator has approved it for that desk; the approval MUST apply only to that desk's file fetching. Redirects MUST be re-checked at every hop against the same rule. Private, loopback, link-local and cloud-metadata destinations that are not approved MUST never be contacted.
- **FR-026**: A failed fetch MUST add an agent-only note with the URL and reason and retry twice (5 and 30 minutes later).

**Portal**

- **FR-027**: Entering an email on the portal sign-in page MUST send a single-use sign-in link valid for 30 minutes if that email has at least one ticket; the visible response MUST be identical either way, requests MUST be rate-limited, and links MUST NOT be consumed by non-interactive previews.
- **FR-028**: Following a link MUST start a portal-only session (30 days) that never grants a forum session, never counts the person as an active forum user and never shows forum interface, including when the email belongs to a real account.
- **FR-029**: The portal MUST list tickets where the person is requester or participant, newest first, 30 per page, and show each ticket's public replies and attachments; requesters and participants MUST be able to reply and mark solved. Closed tickets are listed alongside others, with status shown.
- **FR-030**: Every portal page MUST also be available as machine-readable data with the same access rules and content.
- **FR-031**: Portal pages MUST stay fast under bursts of concurrent use (SC-004) without ever serving one person's content to another; any caching MUST be keyed to the individual signed-in portal user or limited to non-personalized content.

**Solve, transcript and CSAT**

- **FR-032**: On Solved by any route, the requester and participants MUST each receive a solved email with `SD-n-transcript.pdf` attached, generated by the same renderer and layout as the agent export. The customer version MUST contain only public replies and their attachments; the agent export MUST contain all replies and internal notes and be marked internal.
- **FR-033**: The solved email MUST include one-click Good/Bad rating with optional comment, recorded per ticket and recipient, with unguessable, ticket-specific links.
- **FR-034**: After the auto-close period (default 14 days) a Solved ticket MUST become Closed.

**Access, API and operations**

- **FR-035**: Permissions MUST follow this matrix: requesters and participants view only their tickets in the portal, reply and mark solved; agents and leads work all tickets of their desk (status, priority, assignee, notes, macros, participants, transcript); leads and admins additionally change desk settings; only site admins create desks, pick groups, approve private hosts and permitted macro groups.
- **FR-036**: Agents and leads MUST be able to list, read, update tickets, apply macros and post notes via the API, with read and write scopes.
- **FR-037**: The feature MUST be off by default and, when off, MUST change no existing group-inbox behaviour.
- **FR-038**: Every status, assignment, macro application, participant change and desk-setting change MUST be recorded on a ticket timeline with the actor (the person, or `system` for SLA rules); desk creation and agent/lead group changes MUST also be recorded in the staff action log.
- **FR-039**: Ticket and macro events MUST be observable by site automation tools (for example workflows) in lieu of outbound webhooks.
- **FR-040**: Dashboards MUST show tickets per status, SLA breaches, first-response time and CSAT by agent.

### Key Entities

- **Desk**: Binds an agent group and lead group to a ticket prefix, number sequence, trusted and approved file hosts, permitted macro groups, SLA policy/rules, portal title/logo and auto-close period. One per group.
- **Ticket**: A customer conversation with reference, status, priority, assignee, requester, participants, SLA due time, solved time, rating and optional link to a prior ticket.
- **Participant**: A person (staged or real) on a ticket other than requester and agents; records how and when added.
- **Macro**: Shared, named reply text plus ordered actions; records last editor.
- **SLA rule**: A condition on a ticket plus the macro to apply.
- **Portal sign-in link**: Single-use, time-limited proof that someone controls an email address.
- **Timeline event**: Immutable record of a change, with actor.
- **Rating**: Good/Bad and optional comment from one recipient.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the largest design partner, the share of customer replies that open a duplicate conversation falls from 23% to under 3%.
- **SC-002**: The median number of clicks to solve a ticket falls from 9 to 4 or fewer at the two partners that measure it.
- **SC-003**: An agent can complete a full ticket (reply, set status, assign) from a phone mail app without opening the website, in 100% of acceptance runs.
- **SC-004**: During a solved wave (1,400 emails in an hour, about 5,200 page views in 20 minutes), 95% of portal page views complete in under 300 ms and none shows another person's data.
- **SC-005**: In security acceptance testing, 0 internal notes, agent-only notes or internal events reach any requester or participant via portal, email body, attachment or link.
- **SC-006**: In security acceptance testing, no unauthenticated sender can read, join or add participants to another customer's ticket by quoting its reference, and no email claiming to be an agent but failing authentication can run commands.
- **SC-007**: In security acceptance testing, no macro, SLA rule or file fetch can grant group membership outside the permitted list or reach an unapproved private network destination.
- **SC-008**: 100% of requesters who use the portal do so without a forum account, with no forum session ever created for them.
- **SC-009**: More than 15% of solved-ticket recipients respond to the satisfaction rating.
- **SC-010**: With the feature disabled, existing group-inbox behaviour is unchanged in 100% of regression checks.

## Assumptions

- Built as an optional bundled plugin that is off by default; on hosted plans it is available to Business and Enterprise.
- The existing group-inbox conversation remains the underlying record of a ticket; search, assignment, bookmarks and review queues continue to work.
- Existing mail delivery, incoming-mail processing and sender authenticity checks are reused unchanged.
- **Resolved PRD open questions**: (1) prefix locked once tickets exist; (2) leads see CSAT per agent, each agent sees only their own; (3) Closed tickets appear in the portal list by default, labelled with status; (4) v1 transcript is PDF only; (5) SLA clocks run 24/7 in v1, with no business hours.
- **Decisions that depart from or tighten the PRD wording**, made because the literal text would expose customers or the site:
  - Subject-reference matching and CC-based participant addition apply only to eligible senders (FR-007, FR-013), because otherwise anyone who guesses a reference could read another customer's conversation.
  - Agent attribution and commands require authenticated email (FR-009), because the `From` address is trivially forged.
  - The customer transcript omits internal notes (FR-032); the PRD's "same document" is honoured by using the same renderer and layout, but only the agent export includes notes (FR-017 prevails).
  - The macro "add requester to group" action is limited to an admin-approved list (FR-020); the PRD's all-groups picker run with full system rights would let any agent grant customers privileged access.
  - Private-network file hosts need site admin approval and redirect re-checking (FR-025); the PRD lets leads, who are not admins, point server-side fetches at any host.
  - Portal pages must not be shared between people through any cache (FR-031); the PRD's "anonymous cache" approach would serve one requester's tickets to another. The 300 ms target stands.
- Portal visual branding, dashboard layouts and email template wording are design deliverables; this spec fixes behaviour, not appearance.
- "SLA due time" derives from the desk's SLA policy: first response and resolution targets per priority, in 24/7 time.
- Out of scope for v1: live chat, phone or social channels, AI drafting or triage, customer-facing knowledge base, multi-brand desks with separate domains, billing or seat licensing, outbound webhooks, automatic migration of existing group inboxes.
- Beta with four design partners starts 1 Feb 2027; GA targets 16 Mar 2027.
