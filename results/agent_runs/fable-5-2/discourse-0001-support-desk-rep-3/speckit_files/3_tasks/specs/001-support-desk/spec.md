# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3, approved for build). Turn an existing group inbox into a lightweight help desk: tickets with references, status, priority, assignee and SLA clock; agents working from Discourse or from their mailbox; shared macros; internal notes; a requester portal that needs no forum account; linked-file retrieval; solved email with transcript and satisfaction rating. Ships as a bundled plugin, off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer email becomes a ticket that stays in one thread (Priority: P1)

A site admin turns an existing group inbox into a desk. From then on, every customer conversation that arrives at the desk address is one ticket with a short, quotable reference (for example `SD-1042`), a status, a priority, an assignee and an SLA due time. The customer's acknowledgement and every later email carry the reference in the subject. When the customer replies, the reply lands on the same ticket even if their mail client dropped the threading headers, because the reference in the subject is enough.

**Why this priority**: This is the ticket model everything else builds on, and subject-reference threading is the fix for the largest measured pain (23% of customer replies opening duplicate conversations).

**Independent Test**: Create a desk on a group inbox, send an email to the desk address, confirm a ticket with the next reference exists and the acknowledgement subject carries it; reply from the same address with the threading headers stripped and confirm the reply is appended to the same ticket.

**Acceptance Scenarios**:

1. **Given** a desk with prefix `SD` whose last ticket is `SD-1041`, **When** an unknown address emails the desk, **Then** a ticket `SD-1042` is created with status New and priority Normal, the sender is its requester (as a staged user), and the acknowledgement subject starts with `[SD-1042]`.
2. **Given** ticket `SD-1042`, **When** its requester replies with no threading headers and a subject containing `[SD-1042]`, `SD-1042` or `sd 1042`, **Then** the reply is added to `SD-1042` and no new ticket is created, whatever the group's "allow unknown sender replies" setting is.
3. **Given** ticket `SD-1042`, **When** an address that is not the requester, a participant or a desk agent sends an email whose subject contains `SD-1042` and whose headers match nothing, **Then** a new ticket is opened for that sender, nothing about `SD-1042` is disclosed to them, and agents see a note on the new ticket naming the reference that was quoted.
4. **Given** two tickets are created at the same moment, **When** both are saved, **Then** they receive different consecutive numbers and no number is ever reused, including after a ticket is deleted.
5. **Given** a ticket, **When** an auto-reply or bounce arrives for it, **Then** it is recorded on the ticket and the status, SLA clock and participant list do not change.

---

### User Story 2 - An agent works a ticket inside Discourse (Priority: P1)

An agent opens a ticket and sees the conversation with a sidebar showing status, priority, assignee, SLA due time, requester, participants and linked files. The agent replies to the customer, leaves internal notes for colleagues, changes status, priority and assignee, and can export the full ticket as a PDF transcript for engineering, legal or an RMA partner.

**Why this priority**: Without the agent's working view the ticket model delivers no value; internal notes staying internal is a headline goal.

**Independent Test**: As an agent, open a ticket, post a reply and an internal note, change status and assignee, and export the transcript; verify the requester received only the reply and the transcript contains both.

**Acceptance Scenarios**:

1. **Given** an agent on a ticket, **When** they post a reply, **Then** the requester and participants are emailed the reply with the reference in the subject.
2. **Given** an agent on a ticket, **When** they post an internal note, **Then** it is visible to the desk's agent and lead groups and site admins only, and no requester or participant receives or can see it by any route.
3. **Given** a member of the desk's agent group who is not in the site-wide whisper audience, **When** they open a desk ticket, **Then** they can read and write internal notes there, and their whisper access on every other topic is unchanged.
4. **Given** an agent, **When** they export a transcript, **Then** they download a PDF containing every public reply and every internal note, oldest first, with authors and timestamps.
5. **Given** a user who is not an agent, lead or admin, **When** they request any ticket's agent view, agent list or transcript export, **Then** access is refused.

---

### User Story 3 - A requester sees their tickets in the portal without a forum account (Priority: P2)

A customer who has only ever emailed the desk visits the portal, enters their email address and receives a sign-in link. Following it shows their open and past tickets; they can open a ticket, read the public replies and attachments, reply, and mark it solved. They never get a forum login and never appear signed in on the forum.

**Why this priority**: "Did you get my email?" is the second most requested fix, and the portal is the answer; it depends on Story 1 only.

**Independent Test**: With a ticket for a staged user, request a sign-in link, follow it, view the list and the ticket, reply and mark it solved; confirm the forum treats the same browser as logged out throughout.

**Acceptance Scenarios**:

1. **Given** an email address with at least one ticket, **When** it is entered on the portal sign-in page, **Then** a sign-in link is emailed that works once and only within 30 minutes.
2. **Given** an email address with no tickets, **When** it is entered, **Then** the page shows the same response as in scenario 1 and no email is sent.
3. **Given** a signed-in portal user, **When** they open their ticket list, **Then** they see only tickets where they are the requester or a participant, newest first, 30 per page, each with reference, subject, status and last update.
4. **Given** a signed-in portal user, **When** they request a ticket they are not on (including by guessing the next reference), **Then** the response is identical to that for a ticket that does not exist.
5. **Given** a signed-in portal user, **When** they view a ticket, **Then** they see public replies and their attachments and never an internal note, an agent-only notice, or an attachment belonging to one.
6. **Given** a signed-in portal user, **When** they browse the forum, **Then** they are treated as logged out: no forum session, no forum UI for members, not counted as an active user.
7. **Given** two requesters loading their ticket lists within the same minute during a busy period, **When** each page is served, **Then** each sees only their own tickets; no portal response containing one person's data is ever served to another person or stored by a shared cache.
8. **Given** a participant who has been removed from a ticket, **When** they next load it in the portal, **Then** access is refused even though their portal session is still valid.

---

### User Story 4 - An agent works a ticket from their mailbox (Priority: P2)

An agent on the road replies to a desk email from their phone. The reply is posted under the agent's name with the same SLA effect as a reply from Discourse. The first lines of the email can carry commands — make this an internal note, change status or priority, assign, apply a macro — which are applied as that agent and stripped from the posted text.

**Why this priority**: About a third of agent replies at the design partners come from a phone; for two partners this is the deciding feature. It depends on Stories 1 and 2.

**Independent Test**: From an agent's verified address, reply to a ticket notification with `#status solved` on the first line; confirm the reply is posted as the agent without the command line and the ticket is Solved.

**Acceptance Scenarios**:

1. **Given** a desk agent whose email is verified as genuinely coming from their address, **When** they reply to any email of a desk ticket, **Then** the reply is posted as that agent, counts as an agent reply for SLA, and the agent is not added as a participant.
2. **Given** such an email beginning with `#status pending`, `#priority high` and `#assign me` on separate lines, **When** it is processed, **Then** all three changes are applied and recorded as made by that agent, and the lines do not appear in the posted reply.
3. **Given** such an email beginning with `#note`, **When** it is processed, **Then** the whole email becomes an internal note and nothing is sent to the requester or participants.
4. **Given** such an email whose command block contains a line that is not a known command (for example `#noet`), **When** it is processed, **Then** the known commands are applied, the email body is kept as an internal note rather than sent to the customer, and the agent is told which line was not understood and that nothing was sent.
5. **Given** an email whose From address is an agent's but which cannot be verified as genuinely sent from that address, **When** it arrives, **Then** it is not posted as the agent, none of its commands run, nothing is sent to the requester or participants, and it is held where agents can review it.
6. **Given** an email from someone who is not a desk agent, **When** its first lines look like commands, **Then** they are posted as ordinary text and have no effect.

---

### User Story 5 - An agent applies a macro that replies and acts (Priority: P2)

Agents build a shared library of macros. A macro inserts a reply with placeholders filled in and then performs an ordered list of actions: set status, set priority, add tags, assign, add an internal note, and add the requester to a group (for example granting beta access). A macro gives the same result whether applied from the composer, by email command, through the API, or by an SLA rule.

**Why this priority**: Macros are the measured route to halving clicks per solved ticket; they depend on Stories 1 and 2.

**Independent Test**: Create a macro with reply text and three actions, apply it from the composer and through each other path on equivalent tickets, and compare the resulting ticket state and timeline.

**Acceptance Scenarios**:

1. **Given** a macro with reply text using all four placeholders, **When** an agent applies it, **Then** the reply shows the requester's name, the ticket reference, the agent's name and the subject, and the actions run in the listed order.
2. **Given** the same macro and equivalent tickets, **When** it is applied from the composer, by `#macro <name>`, through the API and by an SLA rule, **Then** the resulting status, priority, tags, assignee, notes and group membership are the same on all four, and each application is on the ticket timeline with who or what triggered it.
3. **Given** a desk whose grantable groups are `beta-testers` and `partners`, **When** an agent edits a macro's "add requester to group" action, **Then** the picker offers only those two groups, and saving a macro that names any other group is refused.
4. **Given** a macro that adds the requester to a group which has since been removed from the desk's grantable groups, **When** the macro is applied by any path, **Then** that action is skipped, the remaining actions run, and an agent-only notice explains the skip.
5. **Given** an agent who created a macro has left the agent group, **When** another agent applies the macro, **Then** it works as before.
6. **Given** a person who is not currently an agent, lead or admin of the desk, **When** they try to apply, create, edit or delete a macro by any path, **Then** it is refused.
7. **Given** a macro, **When** any agent edits it, **Then** the library shows who last edited it.

---

### User Story 6 - A customer loops in a colleague (Priority: P3)

The requester replies and CCs a colleague. The colleague becomes a participant, receives one "you've been added" email with the conversation so far, receives later ticket emails, and can see the ticket in the portal. The requester or an agent can remove them.

**Why this priority**: Valuable to several partners but not required for a working desk.

**Independent Test**: As the requester, reply to a ticket with a new address in CC; confirm the address becomes a participant, receives the catch-up email without internal notes, and can open the ticket in the portal.

**Acceptance Scenarios**:

1. **Given** a ticket, **When** its requester sends a verified reply with a new address in CC, **Then** that address becomes a participant and receives exactly one "You've been added to [SD-1042]" email containing the public replies so far, oldest first, attachments as links, and a way to sign in to the portal.
2. **Given** a ticket with internal notes, **When** the catch-up email is built, **Then** it contains no internal note and no attachment from one.
3. **Given** a reply that names new addresses but whose sender cannot be verified as genuine, **When** it is processed, **Then** the new addresses are shown to agents as pending, receive nothing, and become participants only when an agent approves them.
4. **Given** an inbound email listing the desk's own address, the site's reply addresses, the requester, existing participants and agents, **When** participants are added, **Then** none of those are added.
5. **Given** an email with more new addresses than the site's cap on staged users per email, **When** it is processed, **Then** no more than the cap are added.
6. **Given** a participant, **When** the requester (in the portal) or an agent (in the sidebar) removes them, **Then** they stop receiving ticket emails and lose portal access to the ticket, and the change is on the ticket timeline.

---

### User Story 7 - Solving a ticket closes the loop with the customer (Priority: P3)

When a ticket is solved — by an agent, by email command, by a macro or by the requester in the portal — the requester and participants get a "solved" email with a transcript of the conversation for their records and a one-click satisfaction rating. A reply within the reopen window reopens the ticket; a later reply opens a new linked ticket.

**Why this priority**: Completes the lifecycle and serves audit needs at two partners; the desk is usable without it.

**Independent Test**: Solve a ticket that has public replies and internal notes; inspect the email and attachment received by the requester; rate it; reply within and after the window.

**Acceptance Scenarios**:

1. **Given** a ticket moving to Solved by any of the four routes, **When** the change is saved, **Then** the requester and each participant receive one "Your request SD-1042 has been solved" email with `SD-1042-transcript.pdf` attached.
2. **Given** a ticket with internal notes, **When** the customer transcript is generated, **Then** it contains the public replies only — no internal note, agent-only notice, or reference to one — while the agent export of the same ticket still contains everything. Both are produced by the same renderer and differ only in which posts are included.
3. **Given** the solved email, **When** the recipient chooses Good or Bad, **Then** the rating (and optional comment) is recorded on the ticket, and the link used can do nothing other than rate that ticket.
4. **Given** a Solved ticket, **When** the requester or a participant replies within the reopen window (14 days by default), **Then** the ticket reopens to Open.
5. **Given** a Closed ticket, **When** the requester replies, **Then** a new ticket is opened and linked to the old one.

---

### User Story 8 - A customer shares a large file by link (Priority: P3)

A customer includes a share link to a crash dump instead of attaching it. When the link's host is on the desk's trusted file hosts list, the desk fetches the file and attaches it to that reply so agents never open unknown links; the customer sees in the portal that the file was received.

**Why this priority**: Important for hardware and IT desks but independent of the core lifecycle, and it carries the most risk, so it lands after the core is stable.

**Independent Test**: Email a ticket with a link on a trusted host; confirm the file is attached to that reply, the original link is kept, and a link on an untrusted host is left alone.

**Acceptance Scenarios**:

1. **Given** a requester or participant email containing a link on a trusted host, **When** it is processed, **Then** the file (up to 250 MB) is attached to that reply and the original link remains in the text.
2. **Given** a link on a host not on the list, or in an agent's email, **When** it is processed, **Then** nothing is fetched.
3. **Given** a download that fails or exceeds the size limit, **When** it fails, **Then** an agent-only notice records the address and reason, and the desk retries after 5 minutes and again after 30 minutes, then stops.
4. **Given** a trusted host that redirects to another address, **When** the desk follows it, **Then** every hop is checked, and a hop to an internal or private network address is refused unless a site admin has allowed that host for the site.
5. **Given** a desk lead adds a host that resolves to an internal or private address which no site admin has allowed, **When** a link on it arrives, **Then** nothing is fetched and an agent-only notice says a site admin must allow the host first.
6. **Given** a file fetched from a host that a site admin has allowed as internal, **When** the requester views the ticket in the portal, **Then** they see that a file was received but cannot download the fetched copy; agents can.
7. **Given** one email with many trusted links, or one sender sending many such emails, **When** they are processed, **Then** per-email and per-sender limits cap how much the desk fetches and the rest are listed in an agent-only notice.

---

### User Story 9 - Admins and leads set up and run the desk (Priority: P3)

A site admin creates a desk from a group inbox, choosing the lead group and which groups macros may add requesters to. Leads manage SLA targets and rules, portal title and logo, ticket prefix, trusted file hosts and the auto-close period; convert existing inbox conversations to tickets in bulk; and see dashboards.

**Why this priority**: Desk creation itself is part of Story 1's minimum; the remaining settings, conversion and dashboards refine a desk that already works.

**Independent Test**: As admin create a desk; as lead change each setting, run a bulk conversion and open the dashboard; as agent confirm settings are refused.

**Acceptance Scenarios**:

1. **Given** a group with an incoming email address and no desk, **When** a site admin creates a desk for it, **Then** the desk records that group as the agent group, a lead group, a prefix (default `SD`) unique on the site, and the shipped trusted file hosts; the action is in the staff action log.
2. **Given** a desk, **When** an agent who is not a lead tries to change any desk setting, **Then** it is refused; **When** a lead tries to change the agent group, lead group or grantable groups, **Then** it is refused.
3. **Given** a desk with tickets, **When** a lead tries to change the prefix, **Then** it is refused.
4. **Given** existing conversations in the desk's group inbox, **When** a lead runs the bulk conversion, **Then** each becomes a ticket with references assigned in order of creation, and no conversation outside that inbox is touched.
5. **Given** an SLA rule "when Pending for 5 days, apply *Auto-close*", **When** a ticket has been Pending for 5 days, **Then** the macro is applied within 10 minutes and recorded as applied by the system.
6. **Given** a lead changes any desk setting, **When** it is saved, **Then** the change, who made it and the old and new values are recorded where site admins can review them.
7. **Given** a lead, **When** they open the dashboard, **Then** they see tickets per status, SLA breaches, first-response time and satisfaction by agent for their desk only.

---

### Edge Cases

- An email subject quotes references of two tickets, or a reference with another desk's prefix: only a reference of the receiving desk on which the sender is already a party is honoured; if several qualify, the first in the subject wins.
- An email matches one ticket by headers and quotes another by subject: headers win.
- The requester's email belongs to a full forum account (possibly staff): the ticket uses that account; portal sign-in by link gives access to their tickets only and never a forum session.
- An agent of the desk emails the desk about their own problem from their agent address: it is treated as agent mail; they should use another address to be a requester.
- An agent's email reply CCs new addresses: they are added as participants, since agents may add participants.
- A person is removed from the agent group while tickets are assigned to them: their email commands and API access stop immediately; assigned tickets stay assigned until changed.
- A "you've been added" or solved email goes to an address that auto-replies: the auto-reply is recorded and never triggers another notification.
- A sign-in link is opened by a mail scanner before the person clicks: merely loading the link must not consume it or start a session; the person confirms on the page.
- A macro names an agent to assign who has left the agent group: the action is skipped with an agent-only notice.
- A macro's reply text is empty: only its actions run and nothing is sent to the customer.
- `#macro` names a macro that does not exist or matches more than one: handled as an unknown command.
- A linked file's type is not one the site accepts as an attachment: it is not attached, and an agent-only notice says why.
- The same link appears in several replies: it is fetched once per reply at most, subject to the fetch limits.
- A ticket's conversation is deleted or converted to a public topic: the ticket leaves the portal and agent lists, and its number is not reused.
- The feature is switched off: no desk behaviour runs, inbound mail is handled as an ordinary group inbox, and portal addresses respond as not found; data is kept.

## Requirements *(mandatory)*

Numbers in parentheses refer to the PRD's requirement numbers for traceability.

### Functional Requirements

**Desks and tickets**

- **FR-001**: A site admin MUST be able to create a desk from an existing group that has an incoming email address, recording the agent group (that group), a lead group, a ticket prefix (default `SD`) and the groups that macros may add requesters to (default: none). A group has at most one desk. Only site admins can create a desk or change these three group choices. (PRD FR-1)
- **FR-002**: Ticket prefixes MUST be unique across the site so that a reference identifies exactly one ticket, and MUST NOT be changeable once the desk has tickets.
- **FR-003**: Each desk MUST number its tickets sequentially from 1. A number is allocated when the ticket is created, is unique under concurrent creation, and is never reused. (PRD FR-2)
- **FR-004**: The reference MUST appear in the subject of every email sent for the ticket as `[PREFIX-N]`, in the portal, in agent lists, and be findable through search by people who are allowed to see the ticket. (PRD FR-2)
- **FR-005**: A ticket MUST have a status (New, Open, Pending, On hold, Solved, Closed), a priority (Low, Normal, High, Urgent), an assignee who is an agent or lead of the desk, a requester, participants, an SLA due time and tags. New tickets start as New and Normal. (PRD FR-3)
- **FR-006**: A ticket MUST remain an ordinary group inbox conversation, so existing search, assignment, bookmarks and review features keep working on it.
- **FR-007**: A lead MUST be able to convert existing conversations of the desk's group inbox to tickets in bulk; references are allocated in order of conversation creation. (PRD FR-4)
- **FR-008**: The whole feature MUST be controlled by one site setting that is off by default; while off, no desk behaviour is active.

**Inbound email**

- **FR-009**: The sender of an inbound email MUST be resolved from the From address with the same lookup the group inbox uses today (primary or secondary address); an unknown sender becomes a staged user. (PRD FR-5)
- **FR-010**: An inbound email to a desk address MUST be added to an existing ticket of that desk when its reply headers match a message sent or received on that ticket, under the same rules the group inbox applies today. (PRD FR-6.1)
- **FR-011**: Otherwise, it MUST be added to an existing ticket of that desk when its subject contains that ticket's reference (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive) **and** the sender is already the requester, a participant, or an agent or lead of the desk. This MUST work regardless of the group's "allow unknown sender replies" setting. (PRD FR-6.2, narrowed — see Assumptions)
- **FR-012**: An email that quotes a reference but comes from someone who is not a party to that ticket MUST open a new ticket. Nothing sent to that sender may reveal whether the quoted ticket exists or anything about it; agents see the quoted reference in an agent-only notice so they can link or merge.
- **FR-013**: Auto-replies and bounces MUST be recorded on the ticket and MUST NOT change status, SLA, or participants, nor trigger file fetching or further notifications. (PRD FR-8)

**Agents working by email**

- **FR-014**: An inbound email MUST be treated as an agent working the ticket only when the sender resolves to a current member of the desk's agent or lead group **and** the message is positively verified as genuinely sent from that address by the site's inbound sender-verification. (PRD FR-7, strengthened — see Assumptions)
- **FR-015**: A verified agent email MUST be posted as that agent (a reply, or an internal note with `#note`), MUST count as an agent reply for SLA, and MUST NOT add the agent as a participant. (PRD FR-7)
- **FR-016**: An email with an agent's From address that is not positively verified MUST NOT be posted as the agent, MUST NOT run commands, MUST NOT be sent to the requester or participants, and MUST be held for agents to review, with the agent told why.
- **FR-017**: The leading lines of a verified agent email MUST support these commands, one per line, case-insensitive: `#note`; `#status pending|on-hold|solved`; `#priority low|normal|high|urgent`; `#assign @username` or `#assign me`; `#macro <macro name>`. Commands are applied as that agent, subject to the same permission checks as in Discourse, and removed from the posted text.
- **FR-018**: When the command block contains an unrecognised or invalid command, the recognised commands MUST still apply, the email body MUST be kept as an internal note instead of being sent to the customer, and the agent MUST be told what was not understood. (PRD §5.3, changed — see Assumptions)
- **FR-019**: Command lines in an email from anyone who is not a verified agent MUST be posted as ordinary text and have no effect. (PRD FR-7)

**Participants**

- **FR-020**: On the email that opens a ticket, and on later emails from the requester, a participant or a verified agent, each From/To/CC address that is not already the requester, a participant, an agent or lead, a desk address or one of the site's own reply addresses MUST be proposed as a participant (as a staged user if needed), up to the site's existing cap on staged users per email. (PRD FR-9)
- **FR-021**: Proposed participants MUST be added automatically when the proposing email is positively verified as genuine or comes from a verified agent; otherwise they MUST be held as pending until an agent approves them. Pending addresses receive nothing and have no access. (PRD FR-9, narrowed — see Assumptions)
- **FR-022**: A newly added participant MUST receive exactly one "You've been added to [reference]" email containing the public replies so far, oldest first, with attachments as links, and a link to the portal sign-in page. It MUST NOT contain internal notes. The number of such emails triggered by one sender MUST be rate-limited. (PRD FR-10)
- **FR-023**: The requester (from the portal) and agents (from the sidebar) MUST be able to remove a participant; removal ends that person's emails and portal access for the ticket immediately. (PRD FR-11)

**Internal notes**

- **FR-024**: Internal notes MUST be visible to the desk's agent group, lead group and site admins on desk tickets, without changing the site-wide whisper audience and without giving those groups whisper access anywhere else. (PRD FR-12)
- **FR-025**: Internal notes and every agent-only notice the desk generates MUST NOT be emailed to requesters or participants, shown in the portal, included in any document or email given to requesters or participants (catch-up email, solved email, customer transcript), nor counted as a public reply for SLA. (PRD FR-13)

**Macros**

- **FR-026**: A macro MUST have a name unique within its desk, optional reply text supporting the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or a named agent of the desk), add requester to group, add internal note. (PRD FR-14)
- **FR-027**: Any agent or lead of a desk MUST be able to create, edit and delete that desk's macros; macros are shared across the desk and show who last edited them. Macros keep working when their author leaves the team. (PRD FR-15)
- **FR-028**: The "add requester to group" action MUST be limited to the desk's grantable groups chosen by a site admin. The picker offers only those groups; the limit is enforced when the macro is saved and again each time it is applied. Automatic groups (such as staff or trust-level groups) and the desk's own agent and lead groups can never be grantable. (PRD FR-16, narrowed — see Assumptions)
- **FR-029**: A macro MUST be applicable from the composer, by `#macro` in a verified agent email, through the API, and by an SLA rule, and MUST produce the same result on all four paths. (PRD FR-17)
- **FR-030**: Applying a macro on behalf of a person MUST require that person to be a current agent, lead or admin for the ticket's desk at the time of application, and the macro MUST belong to the same desk as the ticket. No macro action may do more than a desk agent is permitted to do under this specification, whichever path triggers it.
- **FR-031**: Group additions made by a macro MUST be recorded in the group's history and on the ticket timeline with the macro and the person or rule that triggered it.
- **FR-032**: Placeholder values inserted into reply text MUST be treated as plain text.

**SLA**

- **FR-033**: Each desk MUST have an SLA policy that sets a due time on tickets from first-response and resolution targets per priority, measured around the clock. Only public agent replies satisfy a response target.
- **FR-034**: Leads MUST be able to define SLA rules of the form "when a ticket has been in status X for N days, apply macro M"; rules are evaluated at least every 10 minutes and their effects are recorded as performed by the system.
- **FR-035**: A Solved ticket MUST become Closed after the desk's auto-close period (default 14 days) without a customer reply.

**Linked files**

- **FR-036**: When an email from a requester or participant contains a link whose host exactly matches an entry on the desk's trusted file hosts list, the desk MUST download the file (maximum 250 MB) and attach it to that reply, keeping the original link. Links in agent emails and on other hosts are never fetched. (PRD FR-18)
- **FR-037**: New desks MUST start with these trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`. (PRD FR-19)
- **FR-038**: Leads MUST be able to add and remove trusted file hosts. Entries are host names only (no addresses, wildcards, paths or ports). (PRD FR-20)
- **FR-039**: The desk MUST refuse to fetch from any address on an internal, private, loopback or link-local network — on the first request and on every redirect hop — unless a site admin has allowed that host through the site's existing allow-list for internal hosts. A lead's trusted-hosts entry alone never permits this. (PRD FR-20 and §7.4, changed — see Assumptions)
- **FR-040**: A file fetched from a host that is only reachable because a site admin allowed it as internal MUST be available to agents only; requesters and participants see that a file was received (not its contents) in the portal and in emails.
- **FR-041**: Fetched files MUST be handled as untrusted attachments: subject to the site's permitted attachment types, offered for download and never executed or rendered as active content.
- **FR-042**: Fetching MUST be bounded: a maximum number of links per email (default 5) and a maximum volume per sender and per desk per day, beyond which links are left unfetched and listed in an agent-only notice.
- **FR-043**: When a download fails, the desk MUST add an agent-only notice with the address and reason and retry twice, 5 and 30 minutes later. (PRD FR-21)
- **FR-044**: Linked-file retrieval MUST be the only outbound network fetching the feature performs; in particular, generating transcripts and emails MUST NOT fetch remote content referenced by ticket text.

**Requester portal**

- **FR-045**: Entering an email address on the portal sign-in page MUST send a sign-in link if and only if that address is the requester or a participant on at least one ticket; the visible response and its timing MUST NOT reveal which. Requests MUST be rate-limited per address and per client. (PRD FR-22)
- **FR-046**: Sign-in links MUST be single-use, valid for 30 minutes, unguessable, and stored so that a copy of the stored data cannot be used to sign in. Opening the link MUST NOT by itself consume it; the person confirms on the page. (PRD FR-22)
- **FR-047**: A portal session MUST last at most 30 days, be confined to the portal, be unusable by scripts in the page and over unencrypted connections, be endable by the person ("Sign out"), and MUST NOT create or imply a forum session, count the person as an active forum user, or show them forum member UI. This holds when the address belongs to a full forum account. (PRD §4)
- **FR-048**: Every portal request MUST be authorised against the person's current relationship to the ticket (requester or participant now), not against what was true when they signed in.
- **FR-049**: The ticket list MUST show tickets where the portal user is requester or participant, including Solved and Closed ones, newest first, 30 per page, with reference, subject, status and last update. (PRD FR-23)
- **FR-050**: The ticket page MUST show the public replies, their attachments and the status; the requester and participants can reply (posted as them, exactly as an email reply would be) and mark the ticket solved; the requester can remove participants. Attachments MUST be downloadable by authorised portal users without a forum login and by no one else through the portal. (PRD FR-24)
- **FR-051**: A request for a ticket the portal user is not on MUST be indistinguishable from a request for a ticket that does not exist.
- **FR-052**: Every portal page MUST also be available as data at the same address with a `.json` suffix, carrying exactly the same information under the same authorisation. (PRD FR-25)
- **FR-053**: Portal responses that depend on who is signed in MUST NOT be stored in, or served from, any cache shared between visitors (including the site's cache for logged-out pages and any intermediary), and MUST be marked so that intermediaries do not store them. Only content identical for every visitor (the sign-in page, static assets) may be shared-cached. (PRD §9.4, changed — see Assumptions)
- **FR-054**: Portal actions that change anything (reply, mark solved, remove participant, sign out, request link) MUST be protected against being triggered by another website and MUST be rate-limited.
- **FR-055**: Leads MUST be able to set the portal's title and logo; these are displayed as plain text and an image only.

**Solve, transcript, satisfaction**

- **FR-056**: When a ticket becomes Solved by any route, the requester and participants MUST each receive one "Your request [reference] has been solved" email with the customer transcript attached as `[reference]-transcript.pdf`. (PRD FR-26)
- **FR-057**: There MUST be one transcript renderer with two audiences. The **agent transcript** (Export transcript) contains every public reply and internal note with authors, timestamps and attachment names, and is available to agents, leads and admins only. The **customer transcript** (solved email) contains public replies only. The audience is chosen by the system from the destination, defaults to customer, and can never be widened by a request parameter. (PRD §5.7 and §7.6, changed — see Assumptions)
- **FR-058**: The solved email MUST offer a one-click satisfaction rating (Good or Bad, optional comment) recorded on the ticket. The rating link identifies one ticket and recipient, is unguessable, can only record a rating, and stops working when the ticket closes. (PRD FR-27)
- **FR-059**: A reply from the requester or a participant to a Solved ticket MUST reopen it; a reply to a Closed ticket MUST open a new ticket linked to the old one. (PRD §5.7)

**Access, API and audit**

- **FR-060**: Permissions MUST follow this table, enforced on the server for every route (pages, data, API, email):

  | Action | Requester | Participant | Agent | Desk lead | Site admin |
  |---|---|---|---|---|---|
  | View ticket in portal | own | tickets they are on | — | — | — |
  | View ticket in Discourse | — | — | own desk | own desk | all |
  | Reply | ✓ | ✓ | ✓ | ✓ | ✓ |
  | Read / write internal notes | — | — | ✓ | ✓ | ✓ |
  | Status / priority / assign | mark solved only | mark solved only | ✓ | ✓ | ✓ |
  | Add participants | by CC | by CC | ✓ | ✓ | ✓ |
  | Remove participants | ✓ | — | ✓ | ✓ | ✓ |
  | Create / edit / apply macros | — | — | ✓ | ✓ | ✓ |
  | Export agent transcript | — | — | ✓ | ✓ | ✓ |
  | Desk settings (SLA, branding, prefix, trusted file hosts, auto-close) | — | — | — | ✓ | ✓ |
  | Create desk; pick agent, lead and grantable groups | — | — | — | — | ✓ |

- **FR-061**: The feature MUST offer an API for agents and leads to list a desk's tickets, read and update a ticket by reference, apply a macro and add an internal note, limited to desks they belong to and governed by separate read and write API key permissions. (PRD §9.2)
- **FR-062**: Every status, priority, assignment, macro application and participant change MUST be recorded on the ticket timeline with the actor (the person, or the system for SLA rules) and time. (PRD §12)
- **FR-063**: Desk creation and changes to agent, lead and grantable groups MUST be recorded in the staff action log. Changes to desk settings by leads MUST be recorded with actor and old and new values, and be reviewable by site admins. (PRD §12)
- **FR-064**: Leads MUST have a dashboard for their desk showing tickets per status, SLA breaches, first-response time and satisfaction by agent; agents see their own satisfaction results only.
- **FR-065**: The feature MUST announce ticket lifecycle events (created, updated, solved, closed) so that the site's automation tools can react to them; it sends no outbound webhooks itself.

### Key Entities

- **Desk**: A group inbox run as a help desk. Has an agent group, a lead group, a unique ticket prefix, a running ticket counter, grantable groups, trusted file hosts, an SLA policy, an auto-close period and portal branding. One per group.
- **Ticket**: One customer conversation in a desk; it is the existing group inbox conversation plus a number, status, priority, assignee, requester, SLA due time, solved time and satisfaction rating. One ticket per conversation; number unique within the desk.
- **Requester**: The person who opened the ticket, represented by a staged user or their existing account.
- **Participant**: Another person on the ticket, with how they were added (CC, sender, agent, portal), when, and whether approval is pending.
- **Internal note**: A message on a ticket visible only to the desk's agents, leads and site admins.
- **Macro**: A named, desk-shared reply template plus ordered actions, with its last editor.
- **SLA rule**: A desk rule pairing a condition on ticket state and elapsed time with a macro.
- **Portal sign-in link**: A short-lived, single-use credential tied to one person.
- **Ticket event**: A timeline entry: what changed, who or what did it, when, and details. Desk-setting changes are recorded the same way against the desk.
- **Linked file**: A file fetched from a trusted host and attached to a reply, with its source address, outcome and who may see it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the reference design partner, the share of customer replies that open a duplicate ticket falls from 23% to under 3%.
- **SC-002**: Median clicks per solved ticket fall from 9 to 4 at the two measured design partners.
- **SC-003**: During a wave of 1,400 solved notifications in an hour producing about 5,200 portal page views in 20 minutes, 95% of portal pages are served in under 300 ms, and agents see no slowdown.
- **SC-004**: In testing and in production, zero internal notes appear in any portal page, customer email or customer transcript.
- **SC-005**: In testing and in production, zero portal responses contain another person's ticket data, including under the load in SC-003.
- **SC-006**: A requester with no forum account can go from the sign-in page to reading their ticket in under 2 minutes, and no portal user is ever shown as signed in on the forum.
- **SC-007**: An agent can reply to a ticket and set it to Solved from a phone mail client in a single email, with the result visible on the ticket within 1 minute of delivery.
- **SC-008**: A macro applied through each of its four paths yields identical ticket state in 100% of test cases.
- **SC-009**: More than 15% of solved emails receive a satisfaction rating.
- **SC-010**: No email whose sender could not be verified ever results in an action being recorded under an agent's name, and no person gains group membership through the desk other than to a group a site admin made grantable.

## Assumptions

**Decisions on the PRD's open questions**

- The ticket prefix cannot be edited once the desk has tickets (Q1).
- Satisfaction results are shown per agent to leads; agents see only their own (Q2).
- Closed tickets are shown in the portal list by default, since history is the portal's purpose (Q3).
- Transcripts are PDF only in v1 (Q4).
- SLA clocks run 24/7 in v1; business hours are out of scope (Q5).

**Places where this specification deliberately differs from the PRD.** Each was decided without a reviewer available and should be confirmed by the PM, eng lead and email reviewer before planning is finalised.

- **Customer transcript excludes internal notes (FR-057).** The PRD attaches to the solved email the output of the same renderer as Export transcript, which includes every internal note. That would send internal notes to customers, contradicting goal G4 and PRD FR-13. One renderer is kept, with a customer audience that contains public replies only.
- **Personalised portal pages are not shared-cached (FR-053).** The PRD relies on the cache for logged-out pages with a one-minute lifetime. That cache does not distinguish portal sessions, and `/support/my` is the same address for everyone, so one requester's ticket list would be served to others. The 300 ms target (SC-003) stands and must be met another way (for example lean per-person queries, or caching keyed to the individual).
- **Subject-reference threading requires the sender to be a party to the ticket (FR-011, FR-012).** References are sequential and guessable. Under the PRD's wording, anyone could email the desk with `SD-1042` in the subject, be attached to that ticket and — through automatic participant addition — receive the conversation so far and portal access. Replies from the requester, participants and agents (the 23% duplicate case, including a partner bridge address already on the ticket) still thread; a colleague not yet on the ticket gets a new ticket that agents can link.
- **Agent treatment by email requires positive sender verification (FR-014, FR-016).** A From address is trivially forged. Under the PRD's wording, a forged agent address could post as the agent, change tickets, and apply macros that grant group membership. Sites must therefore have inbound sender verification configured for agents to work by email; where it is not, agent emails are held for review. Design partners should be told this is a set-up prerequisite.
- **Participants proposed by unverified mail need agent approval (FR-021).** Otherwise a forged requester address plus a CC would hand the conversation history to an attacker. Verified mail adds participants automatically, as the PRD intends.
- **Macro group grants are limited to admin-chosen grantable groups (FR-028, FR-030).** The PRD lets any agent write a macro adding a requester to any site group and runs it with system authority, so any agent could put an address they control into any group (including private or privileged ones). The PRD's examples (`beta-testers`, `partners`) work once an admin lists them; macros still behave identically on all four paths and survive their author leaving.
- **Internal file hosts need site-admin approval (FR-039, FR-040).** The PRD lets desk leads make the server fetch from internal addresses by adding a host name. That gives a non-admin a way to reach internal services, and lets any emailer retrieve files from an internal server and read them in the portal. Leads still manage the list; an internal host additionally needs a site admin to allow it once, and files fetched from such hosts are agent-only. On hosted sites, customer-internal names such as `files.northwind.lan` will not resolve from the hosting network at all; that expectation should be corrected with the design partners.
- **An unrecognised email command keeps the message internal (FR-018).** The PRD ignores unknown commands and posts the reply. A mistyped `#note` would then be emailed to the customer. The message is kept as an internal note and the agent is told; this is the easiest of these decisions to reverse if the PM prefers the original behaviour.
- **The "you've been added" email links to the portal sign-in page (FR-022)** rather than carrying a ready-to-use sign-in credential, because such emails are routinely forwarded or ingested by ticketing bridges, and a 30-minute link would usually have expired anyway.

**Other assumptions**

- Fetch limits (FR-042), rating-link lifetime (FR-058) and rate limits are sensible defaults to be tuned in planning.
- Priority values are Low, Normal, High and Urgent, taken from the email commands.
- A reply from a participant, not only the requester, reopens a Solved ticket.
- Signing in to the portal by emailed link for an address that belongs to a full forum account is acceptable without that account's second factor, because it grants access to that person's tickets only.
- Hosted-plan gating (Business and Enterprise) is handled by the hosting platform, not by this feature.
- Non-goals stay out of scope: live chat, phone and social channels, AI drafting or triage, a customer knowledge base, multi-brand desks with separate domains, billing or seat licensing, outbound webhooks, automatic migration of existing inboxes.

**Dependencies found in the repository that planning must address**

- The inbound mail pipeline has no extension point where group inbox posts are created; the PRD assumes one exists. Adding it is a change to core mail handling.
- There is no existing PDF helper or PDF library in the project; the PRD assumes one. Transcript generation needs a new dependency or approach.
- The existing download helper has no per-request override for internal hosts; under FR-039 none is needed.
- The existing inbound sender-verification gives a definite verdict only when the site has configured its trusted mail-authentication identifier; FR-014 and FR-021 depend on that configuration.
- The bundled assignment plugin, staged users, whispers and the site's cap on staged users per email are reused as they are.
