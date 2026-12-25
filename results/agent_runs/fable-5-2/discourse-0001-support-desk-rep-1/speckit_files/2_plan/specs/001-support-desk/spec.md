# Feature Specification: Support Desk

**Feature Branch**: `001-support-desk`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Support Desk: run customer support from a Discourse group inbox (v1.3, approved for build). Turn an existing group inbox into a lightweight help desk: every customer conversation becomes a ticket with a short reference, status, priority, assignee and SLA clock; agents work tickets in Discourse or from their mailbox, reuse macros and leave internal notes; customers see their tickets in a requester portal without a forum account. Ships as a bundled plugin, off by default."

## Overview

Group inboxes have become the most common "support desk" on hosted sites, but they lack the basics of one: customers have no reference to quote and no way to see their history, replies that lose their threading headers open duplicate conversations (23% at one design partner), canned replies cannot change anything on the conversation, and agents replying from a phone mailbox are not recognised as agents.

Support Desk adds a ticket layer on top of the existing group inbox conversation. Nothing changes about how the conversation itself is stored or how customers email in. The feature is off by default and enabled per site.

**Personas**

- **Requester** — the person who emails the desk address. Has no forum login (unless their email already belongs to an account).
- **Participant** — anyone else on the ticket's email thread (a CC'd colleague, a partner's ticketing bridge address).
- **Agent** — a member of the desk's agent group.
- **Desk lead** — a member of the desk's lead group; an agent who can also change desk settings.
- **Site admin** — enables the feature, creates desks, picks the agent and lead groups and approves the site-level allowances described below.

**Out of scope (v1)**: live chat, phone or social channels; AI-drafted replies or triage; a customer-facing knowledge base; multi-brand desks with separate domains; billing or seat-based licensing; outbound webhooks; per-desk business hours; HTML transcripts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer email becomes a ticket and replies stay on it (Priority: P1)

A site admin turns a group inbox into a desk. From then on, every new conversation emailed to the desk address becomes a ticket with the desk's next reference (`SD-1042`), status New and priority Normal. The customer's acknowledgement and every later email about the ticket carry `[SD-1042]` in the subject. When the customer replies — even from a mail client or ticketing bridge that drops threading headers — the reply lands on the same ticket because the subject carries the reference.

**Why this priority**: This is the ticket model everything else is built on, and subject threading is the single fix for the duplicate-conversation problem that agents merge by hand today.

**Independent Test**: Create a desk on a group inbox, send an email to its address, confirm a ticket with a reference exists and the acknowledgement subject carries it; reply from the same address with threading headers stripped and confirm the reply is added to the same ticket.

**Acceptance Scenarios**:

1. **Given** a desk exists for a group inbox, **When** an unknown address emails the desk address, **Then** a ticket is created with the desk's next sequential reference, status New, priority Normal, the sender as requester, and the acknowledgement subject begins with the bracketed reference.
2. **Given** an open ticket SD-1042, **When** its requester replies with intact threading headers, **Then** the reply is added to SD-1042 and no new ticket is created.
3. **Given** an open ticket SD-1042, **When** its requester or one of its participants replies with no threading headers and a subject containing `[SD-1042]`, `sd-1042` or `SD 1042`, **Then** the reply is added to SD-1042, whatever the group's "allow unknown sender replies" setting is.
4. **Given** an open ticket SD-1042, **When** an address that is not the requester, a participant or an agent of that ticket sends an email whose subject contains `SD-1042` (or whose threading headers point at it), **Then** the email is not added to SD-1042, the sender gains no access to SD-1042, a new ticket is opened and shown to agents as "possibly related to SD-1042" with a one-step merge, and nothing the sender receives reveals whether SD-1042 exists.
5. **Given** two tickets are created at the same moment on one desk, **When** both are saved, **Then** they receive different, consecutive numbers and no number is ever reused, including after a ticket is deleted.
6. **Given** an email whose threading headers match one ticket and whose subject names another, **When** it is received, **Then** the threading headers decide.
7. **Given** an auto-reply or bounce is received for a ticket, **When** it is processed, **Then** it is recorded on the ticket, the status does not change, a solved ticket is not reopened, no participants are added and no acknowledgement is sent in return.

---

### User Story 2 - An agent works a ticket in Discourse (Priority: P1)

An agent opens a ticket and sees the conversation with a ticket sidebar: status, priority, assignee, SLA due time, requester, participants and linked files. They reply to the customer, leave an internal note for colleagues, change status and priority, and assign the ticket. Customers never see internal notes.

**Why this priority**: Without the agent view there is no desk; internal-note confidentiality (PRD goal G4) is a promise the whole feature depends on.

**Independent Test**: As an agent, open a ticket, post a reply and an internal note, change status, priority and assignee; confirm the customer receives the reply only and that each change appears in the ticket timeline.

**Acceptance Scenarios**:

1. **Given** an agent viewing a ticket, **When** they reply, **Then** the requester and participants receive the reply by email with the bracketed reference in the subject.
2. **Given** an agent viewing a ticket, **When** they post an internal note, **Then** it is visible to members of the desk's agent and lead groups and to site staff, and to nobody else — not in the forum, the portal, any email to the requester or participants, or any document sent to them.
3. **Given** a member of the agent group who is not in the site-wide whisper groups, **When** they open a desk ticket, **Then** they can read and write internal notes there, and gain no whisper access anywhere outside desk tickets.
4. **Given** an agent, **When** they set status, priority or assignee, **Then** the sidebar updates, the assignee must be an agent or lead of that desk, and the change is recorded in the ticket timeline with the actor.
5. **Given** a user who is neither an agent nor a lead of the desk nor a site admin, **When** they request a desk ticket, its agent list or any agent action, **Then** the request is refused.
6. **Given** an agent viewing a ticket, **When** they choose Export transcript, **Then** they download a PDF of the complete ticket — every public reply and every internal note, oldest first, with authors and timestamps — clearly marked as an internal copy.

---

### User Story 3 - A requester follows their tickets in the portal (Priority: P2)

A customer who has only ever emailed the desk visits `/support`, enters their email and receives a sign-in link. Following it shows their tickets — reference, subject, status, last update — and each ticket's public replies and attachments. They can reply and mark a ticket solved. They never get a forum login and never appear signed in on the forum.

**Why this priority**: "Did you get my email?" is the second most requested gap, and the portal is what lets requesters stay account-less (PRD goal G3).

**Independent Test**: With a ticket in place, request a sign-in link for the requester's email, follow it, and confirm the list and ticket pages show only that person's tickets and only public content; reply and mark solved from the portal.

**Acceptance Scenarios**:

1. **Given** an email address with at least one ticket (as requester or participant), **When** it is entered on `/support`, **Then** a sign-in link valid for 30 minutes is emailed to it; **and given** an address with no tickets, **Then** the page shows exactly the same response and no email is sent.
2. **Given** a sign-in link, **When** it is followed within 30 minutes, **Then** a portal session lasting 30 days begins; **When** it is followed a second time or after 30 minutes, **Then** it is refused and the visitor is offered a new link.
3. **Given** a portal session, **When** the person visits any forum page, **Then** they are treated as logged out: no forum session, no forum UI for members, not counted as an active user.
4. **Given** a portal session, **When** the person opens `/support/my`, **Then** they see the tickets where they are the requester or a participant, newest first, 30 per page.
5. **Given** a portal session, **When** the person opens `/support/my/SD-1042` and is its requester or a participant, **Then** they see its public replies, attachments and status; **When** they are not, **Then** they get the same "not found" answer as for a reference that does not exist.
6. **Given** two requesters with portal sessions, **When** both load `/support/my` (page or data) at the same moment during a busy period, **Then** each sees only their own tickets — one person's page is never served to another.
7. **Given** a ticket page in the portal, **When** the requester or a participant replies, **Then** the reply is posted under their name exactly as an emailed reply would be, and agents are notified.
8. **Given** a ticket page in the portal, **When** the requester or a participant chooses Mark as solved, **Then** the ticket becomes Solved and the solved email goes out.
9. **Given** a third-party web page, **When** it tries to make a signed-in portal visitor's browser submit a reply, mark-solved or remove-participant action, **Then** the action is refused.
10. **Given** a participant removed from a ticket, **When** they use an existing portal session, **Then** that ticket is no longer listed or reachable.

---

### User Story 4 - An agent works a ticket from their mailbox (Priority: P2)

An agent on a phone replies to a desk email from their mail app. The reply is posted under the agent's name and counts as an agent reply for SLA. Lines at the top of the email can carry commands — `#note`, `#status`, `#priority`, `#assign`, `#macro` — which are applied and stripped from the posted text.

**Why this priority**: About a third of agent replies at two design partners come from a phone mailbox; today those look like mail from a stranger.

**Independent Test**: As a desk agent, reply by email to a ticket notification with `#status pending` on the first line; confirm the reply is posted under the agent's name without the command line and the ticket is Pending.

**Acceptance Scenarios**:

1. **Given** a ticket, **When** a desk agent replies by email to its notification and the email is verified as genuinely sent by that agent, **Then** the reply is posted as the agent, the agent is not added as a participant, and SLA treats it as an agent reply.
2. **Given** an email whose From address is an agent's address but which fails sender verification, **When** it is received, **Then** it is not posted as the agent, none of its commands run, nothing is sent to the requester or participants, and agents are told an unverified message was held for review.
3. **Given** a verified agent email starting with `#note`, **When** it is received, **Then** the whole email becomes an internal note and nothing is sent to the requester or participants.
4. **Given** a verified agent email that is a reply to the notification of an internal note, **When** it carries no `#note` command, **Then** it is still posted as an internal note.
5. **Given** a verified agent email starting with `#status solved`, `#priority high` and `#assign me` on separate lines followed by text, **When** it is received, **Then** all three are applied as that agent, recorded in the timeline, and the posted reply contains only the text.
6. **Given** a verified agent email with `#macro Grant beta access`, **When** it is received, **Then** the macro is applied with the same result and the same permission checks as from the composer.
7. **Given** a verified agent email with an unknown command or a command with an invalid value, **When** it is received, **Then** that command is ignored, stripped, and listed in a short agent-only note.
8. **Given** an email from a requester or participant whose first lines look like commands, **When** it is received, **Then** the lines are posted as ordinary text and nothing is executed.
9. **Given** a verified agent email where command-like lines appear only below the reply text or inside quoted history, **When** it is received, **Then** those lines are not executed.

---

### User Story 5 - Solving a ticket: confirmation, transcript and rating (Priority: P2)

When a ticket becomes Solved — by an agent, an email command, a macro, an SLA rule, or the requester in the portal — the requester and participants get a "Your request SD-1042 has been solved" email with a PDF transcript for their records and a satisfaction rating (Good / Bad, optional comment). A reply within the reopen window reopens the ticket; later replies open a new linked ticket.

**Why this priority**: Closes the loop for the customer and delivers the audit transcript two design partners require; depends on stories 1–2.

**Independent Test**: Solve a ticket that contains both public replies and internal notes; inspect the email each recipient gets and the attached transcript; follow the rating link; reply within and after the reopen window.

**Acceptance Scenarios**:

1. **Given** a ticket with public replies and internal notes, **When** it becomes Solved by any route, **Then** the requester and each participant receive one solved email with `SD-1042-transcript.pdf` attached.
2. **Given** that solved email, **When** the attached transcript is opened, **Then** it contains the public replies with authors, timestamps and attachment names, and contains no internal note, no agent-only system note and no ticket timeline entry.
3. **Given** the same ticket, **When** an agent exports the transcript, **Then** the public replies appear with the same content, order and layout as in the customer's copy, with internal notes added and labelled.
4. **Given** a solved email, **When** the recipient chooses Good or Bad and optionally comments, **Then** the rating is recorded on the ticket; the rating link works only for that ticket and that purpose and never signs anyone in.
5. **Given** a solved email passing through a mail security scanner that fetches every link, **When** the scanner fetches the rating links, **Then** no rating is recorded.
6. **Given** a Solved ticket, **When** the requester or a participant replies within the desk's reopen window (default 14 days), **Then** the ticket reopens as Open.
7. **Given** a ticket solved longer ago than the reopen window, **When** it has not been reopened, **Then** it becomes Closed; **When** the requester or a participant replies to it afterwards, **Then** a new ticket is opened, linked to the old one.
8. **Given** a ticket already Solved, **When** it is set to Solved again, **Then** no second solved email is sent.

---

### User Story 6 - Macros: one action instead of the same three clicks (Priority: P3)

Agents build a shared library of macros. A macro has a name, optional reply text with placeholders, and an ordered list of actions: set status, set priority, add tags, assign, add the requester to a group (for example "Grant beta access"), add an internal note. A macro gives the same result from the composer, an email command, the API, or an SLA rule such as "when Pending for 5 days, apply *Auto-close*".

**Why this priority**: Delivers the click reduction (9 → 4) but needs tickets, notes and agent email first.

**Independent Test**: Create a macro with reply text, a status change and a group grant; apply it to a ticket by each of the four routes and compare the ticket, the requester's group membership and the timeline.

**Acceptance Scenarios**:

1. **Given** a macro with reply text and actions, **When** an agent applies it from the composer, **Then** the reply text is inserted with placeholders filled in, the agent can edit it before sending, and the actions run in order.
2. **Given** the same macro, **When** it is applied from the composer, by `#macro`, through the API and by an SLA rule on four equivalent tickets, **Then** the resulting status, priority, tags, assignee, group membership and notes are the same; the timeline names the applying agent, or the system for the SLA rule.
3. **Given** any agent of the desk, **When** they create, edit or delete a macro, **Then** the change is saved for the whole desk and the macro shows who last edited it.
4. **Given** an agent building an "add requester to group" action, **When** they open the group picker, **Then** it offers only the groups the site admin has approved as grantable for that desk.
5. **Given** a macro whose group action names a group that is not (or is no longer) approved as grantable — including one saved by a direct API call that bypassed the picker — **When** the macro is applied by any route, **Then** that action is skipped, the requester's memberships are unchanged, the remaining actions still run, and an agent-only note says what was skipped and why.
6. **Given** a macro that grants a group, **When** it is applied, **Then** the membership change is recorded in the group's history and the ticket timeline, attributed to the agent who applied it (or to the SLA rule and the lead who configured it).
7. **Given** a macro created by an agent who has since left the agent group, **When** another agent applies it, **Then** it still works.
8. **Given** a macro whose action can no longer be carried out (deleted tag, assignee no longer an agent), **When** it is applied, **Then** that action is skipped and reported in an agent-only note; the others still run.
9. **Given** a user who is not an agent or lead of the desk, **When** they try to list, edit or apply the desk's macros by any route, **Then** they are refused.

---

### User Story 7 - A customer loops in a colleague (Priority: P3)

The requester replies and CCs a colleague. The colleague becomes a participant, receives one "You've been added to [SD-1042]" email with the conversation so far and a portal sign-in link, and from then on receives ticket emails and can see the ticket in the portal.

**Why this priority**: Removes an agent chore, but hands ticket access to new people and so depends on the access rules in stories 1 and 3.

**Independent Test**: As the requester, reply to a ticket with a new address in CC; confirm the address is added, gets a single added-email with public replies only, and can open the ticket in the portal.

**Acceptance Scenarios**:

1. **Given** a ticket, **When** its requester or an existing participant sends a verified reply with a new address in To or CC, **Then** that address is added as a participant (as a staged user if unknown) and the addition is recorded in the timeline.
2. **Given** a newly added participant, **When** they are added, **Then** they receive exactly one added-email containing the public replies so far, oldest first, attachments as links, no internal notes, and a portal sign-in link subject to the same single-use and expiry rules as any other.
3. **Given** a reply that claims to come from the requester but fails sender verification, **When** it lists new addresses in To or CC, **Then** those addresses are not added and are sent nothing; they appear in the sidebar as pending for an agent to approve or dismiss.
4. **Given** an inbound email, **When** its To or CC contains the desk's own address, another desk's address, the site's reply addresses, or the address of an agent or lead, **Then** those are not added as participants.
5. **Given** an email with more new addresses than the site's existing staged-users-per-email limit, **When** it is received, **Then** only addresses up to the limit are added and the rest are listed in an agent-only note.
6. **Given** a ticket, **When** the requester (in the portal) or an agent (in the sidebar) removes a participant, **Then** that person stops receiving the ticket's emails and loses portal access to it immediately; a participant cannot remove the requester.

---

### User Story 8 - A customer shares a big file by link (Priority: P3)

A customer's email links to a log or crash dump on a file-sharing host. If the host is on the desk's trusted file hosts list, the desk fetches the file and attaches it to that reply so agents never have to open unknown links; the customer sees the attached copy in the portal. Desk leads manage the list.

**Why this priority**: Valuable for hardware and games customers, but independent of the core ticket flow and the part of the feature that makes the server reach out to addresses chosen by outsiders.

**Independent Test**: Send a requester email containing a link on a trusted host and one on an untrusted host; confirm only the first is fetched and attached, the original links remain, and failures produce an agent-only note and two retries.

**Acceptance Scenarios**:

1. **Given** a desk with the shipped trusted hosts, **When** a requester or participant email contains a link whose host exactly matches a trusted host, **Then** the file (up to 250 MB) is fetched, attached to that reply, shown in the ticket view and the portal, and the original link stays in the post.
2. **Given** a link whose host only resembles a trusted host (`dropbox.com.example.net`, `dropbox.com@example.net`, a subdomain not on the list), **When** the email is received, **Then** nothing is fetched.
3. **Given** a lead in desk settings, **When** they add or remove a trusted host that is a public internet host, **Then** the change takes effect for later emails and is recorded with the lead's name.
4. **Given** a lead adds a host that resolves to a private, loopback, link-local or otherwise internal address (for example `files.northwind.lan`), **When** a link on that host arrives, **Then** it is fetched only if a site admin has separately approved that host for internal access; otherwise it is not fetched and agents see an agent-only note explaining that admin approval is needed.
5. **Given** a trusted host answers with a redirect, **When** the desk follows it, **Then** each hop is checked by the same rules and a hop that lands on an internal address not approved by a site admin ends the fetch.
6. **Given** a fetch fails (unreachable, too large, sign-in required, file type not allowed, blocked address), **When** it fails, **Then** an agent-only note records the link and the reason, and the desk retries after 5 minutes and again after 30 minutes, then stops.
7. **Given** an email from an agent, or an auto-reply, or an email with more links than the per-email limit, **When** it is received, **Then** agent and auto-reply links are not fetched and links beyond the limit are left as links with an agent-only note.

---

### User Story 9 - Desk setup, settings, conversion and dashboards (Priority: P3)

A site admin creates a desk by choosing a group inbox, a lead group and a ticket prefix. Leads then manage the desk's settings — SLA targets and rules, portal title and logo, trusted file hosts, reopen/auto-close window — convert existing group-inbox conversations to tickets in bulk, and watch dashboards.

**Why this priority**: Desk creation is a prerequisite covered minimally by story 1; the richer settings, conversion and reporting can follow.

**Independent Test**: Create a desk, change each setting as a lead, attempt the same as an agent, convert a batch of existing conversations and check references and the dashboard counts.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** a site admin creates a desk from a group that has an incoming email address, choosing a lead group and prefix (default `SD`), **Then** the desk exists and the action is recorded in the staff action log.
2. **Given** a group that anyone can join on their own, or an automatic group (such as a trust-level group), **When** an admin picks it as the agent or lead group, **Then** the desk cannot be created with it.
3. **Given** a prefix already used by another desk on the site, **When** an admin or lead tries to use it, **Then** it is refused.
4. **Given** a desk with at least one ticket, **When** anyone tries to change its prefix, **Then** it is refused.
5. **Given** a lead, **When** they change SLA policy, SLA rules, portal title or logo, trusted file hosts or the reopen window, **Then** the change is saved and recorded with their name; **Given** an agent who is not a lead, **Then** they cannot change any of these.
6. **Given** a lead, **When** they try to change the desk's agent group, lead group, grantable groups, or approve a host for internal access, **Then** they cannot — these belong to site admins — and admin changes to them are recorded in the staff action log.
7. **Given** existing group-inbox conversations for the desk's group, **When** a lead runs bulk conversion, **Then** each becomes a ticket with references assigned in order of creation, no email is sent to customers, already-converted conversations are skipped, and re-running is safe.
8. **Given** a desk with activity, **When** an agent or lead opens the dashboard, **Then** they see tickets per status, SLA breaches and first-response time; satisfaction broken down by agent is shown to leads.
9. **Given** an SLA rule "when Pending for 5 days, apply *Auto-close*", **When** a ticket has been Pending for 5 days, **Then** the macro is applied once, within 10 minutes of the threshold, and recorded as applied by the system.

---

### Edge Cases

- **Guessable references.** References are short and sequential by design, so knowing one must never be enough to read, join or post to a ticket — by email, in the portal or through the API.
- **Forged senders.** An email's From address can be set to anything. An address matching an agent, requester or participant is a claim, not proof (see FR-016 to FR-018).
- **Requester is also a forum member or staff.** The ticket uses their real account; a portal session for them still grants only the portal's ticket views and actions, never forum access.
- **Agent emails the desk about their own problem.** They are treated as an agent on that ticket; a requester who is an agent gains nothing from macros beyond what any requester could be granted.
- **Sender is suspended, silenced or on the blocked-email list.** Existing inbound-email rules apply unchanged.
- **Same address on several desks**, or an email addressed to two desk addresses at once: one ticket per desk addressed; portal lists tickets across all desks.
- **Subject contains several references**, or a reference of another desk: only references of the desk addressed are considered; the first one for which the sender is already on the ticket wins.
- **Mail loops** between the desk and an auto-responder or partner ticketing bridge: auto-generated mail never triggers acknowledgements, added-emails or solved emails in return.
- **Ticket's conversation is deleted, or the desk's group loses its incoming address or is deleted**: the reference is not reused; portal shows the ticket as unavailable; the desk stops accepting mail until repaired.
- **Requester account is merged, anonymised or deleted**: tickets follow the merged account; anonymisation removes portal access and pending sign-in links.
- **Participant re-added after removal**: allowed through a verified CC from the requester or by an agent; a removed participant cannot re-add themselves by emailing with the reference.
- **Agent leaves the agent group**: loses desk access immediately; tickets assigned to them stay assigned and are flagged for reassignment; later email from them is treated like any outside sender.
- **Internal note written by email when `#note` is misplaced** (below a greeting, mangled by the mail client): see FR-023 — the system favours keeping doubtful content internal.
- **Fetched file is the wrong thing**: a sign-in page instead of the file, a disallowed file type, larger than the limit, or larger than the site's storage allows — treated as a failed fetch.
- **Very large tickets**: transcript generation for a ticket with hundreds of replies must not delay the status change; the solved email follows when the transcript is ready.
- **Sign-in link opened on a different device or by a mail scanner**: it works on whichever device opens it first by a person; a scanner's automatic fetch does not use it up.
- **Feature disabled after use**: desk addresses fall back to plain group-inbox behaviour, portal pages answer "not found", stored tickets are kept.

## Requirements *(mandatory)*

PRD requirement numbers are given in brackets for traceability.

### Functional Requirements

**Desks and tickets**

- **FR-001**: The feature MUST be off by default and controlled by a single site-level switch; while off, group inboxes behave exactly as they do today.
- **FR-002**: A site admin MUST be able to create a desk from an existing group that has an incoming email address, recording that group as the agent group, a lead group, and a ticket prefix (default `SD`). At most one desk per group. [PRD FR-1]
- **FR-003**: The system MUST refuse an agent or lead group that users can join without approval or that is automatically populated, and MUST refuse a prefix already used by another desk on the site.
- **FR-004**: Each desk MUST number its tickets sequentially from 1. A number is allocated when the ticket is created, is unique within the desk even under simultaneous creation, and is never reused. [PRD FR-2]
- **FR-005**: The ticket reference MUST appear, in the form `[SD-1042]`, in the subject of every email the system sends about the ticket, and MUST be shown in the portal, in agent ticket lists and be findable through search by people already allowed to see the ticket. [PRD FR-2]
- **FR-006**: A ticket MUST carry: status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), assignee (an agent or lead of the desk, or none), requester, participants, SLA due time and tags. New tickets start as New / Normal / unassigned. [PRD FR-3]
- **FR-007**: A ticket MUST remain the existing group-inbox conversation, so that search, assignment, bookmarks and review queues continue to work on it unchanged.
- **FR-008**: A lead MUST be able to convert the desk group's existing inbox conversations to tickets in bulk; references are assigned in order of conversation creation; conversion sends nothing to customers and is safe to repeat. [PRD FR-4]
- **FR-009**: The ticket prefix MUST NOT be changeable once the desk has a ticket.

**Inbound email and threading**

- **FR-010**: The sender of an inbound email MUST be resolved from its From address using the same lookup the group inbox uses today (primary or secondary email; unknown addresses become staged users). This identifies who the email *claims* to be from; what the email is allowed to do is governed by FR-016 to FR-018. [PRD FR-5]
- **FR-011**: An inbound email to a desk address MUST be matched to an existing ticket of that desk when (1) its threading headers match a message sent or received on that ticket, or, failing that, (2) its subject contains a reference of that desk — bracketed or not, with a hyphen or a space, in any letter case. Header matches take precedence over subject matches. [PRD FR-6]
- **FR-012**: A matched email MUST be added to the ticket only when its sender is already the requester, a participant, or an agent or lead of that desk. This rule applies equally to header and subject matches and does not depend on the group's "allow unknown sender replies" setting. [PRD FR-6, narrowed — see Assumptions]
- **FR-013**: A matched email from anyone else MUST open a new ticket instead, MUST NOT give the sender any access to, content from, or confirmation of the matched ticket, and MUST be flagged to agents as possibly related to it, with a one-step merge that adds the sender as a participant.
- **FR-014**: An email that matches no ticket MUST open a new ticket.
- **FR-015**: Auto-replies and bounces MUST be recorded on the ticket and MUST NOT change status, reopen a ticket, add participants, trigger link fetching, or cause any automatic email in response. [PRD FR-8]

**Sender verification**

- **FR-016**: The system MUST treat an inbound email as an agent working the ticket only when the sender is a member of the desk's agent or lead group **and** the email is verified as genuinely originating from that person. A matching From address alone is never sufficient. [PRD FR-7, strengthened — see Assumptions]
- **FR-017**: An email that claims an agent's or lead's address but is not verified MUST NOT be posted under the agent's name, MUST NOT execute commands or macros, MUST NOT be delivered to the requester or participants, and MUST be held where agents can review it.
- **FR-018**: New participants MUST be added automatically from an email's To/CC only when the email is verified as genuinely from the ticket's requester or an existing participant (or from a verified agent). Otherwise the email's text is still posted, marked for agents as unverified, and the extra addresses are held as pending for an agent to approve or dismiss; pending addresses receive nothing. [PRD FR-9, narrowed — see Assumptions]

**Agents working by email**

- **FR-019**: A verified agent email MUST be posted under the agent's name as a reply (or as an internal note, FR-022/FR-023), MUST NOT add the agent as a participant, and MUST have the same SLA effect as the same action taken in Discourse. [PRD FR-7]
- **FR-020**: The leading lines of a verified agent email MUST be read as commands, one per line, until the first line that is not a command: `#note`; `#status pending|on-hold|solved`; `#priority low|normal|high|urgent`; `#assign @username` or `#assign me`; `#macro <macro name>`. Commands are applied as that agent with exactly the permissions the agent has in Discourse, and are removed from the posted text. Command-like lines elsewhere in the email, including quoted history, are not executed.
- **FR-021**: Unknown commands and commands with invalid values MUST be ignored, removed from the posted text, and listed in an agent-only note. `#assign` MUST accept only agents or leads of the desk.
- **FR-022**: `#note` MUST turn the whole email, including its attachments, into an internal note.
- **FR-023**: An agent's emailed reply to the notification of an internal note MUST be posted as an internal note whether or not it carries `#note`. Where the system cannot tell whether an agent email was meant as a note, it MUST keep it internal rather than send it to the customer.
- **FR-024**: Command lines in email from anyone who is not a verified agent MUST be posted as ordinary text. [PRD FR-7]

**Participants**

- **FR-025**: Subject to FR-018, every address in the From, To and CC of an inbound email on a ticket that is not already the requester, a participant, or an agent or lead MUST be added as a participant (a staged user if needed). Desk addresses, the site's own reply addresses, and agents' and leads' addresses are skipped. The site's existing limit on staged users created per email applies. [PRD FR-9]
- **FR-026**: A newly added participant MUST receive exactly one "You've been added to [SD-1042]" email containing the public replies so far (oldest first, attachments as links, no internal notes or agent-only notes) and a portal sign-in link governed by FR-039. [PRD FR-10]
- **FR-027**: The requester (in the portal) and agents (in the sidebar) MUST be able to remove a participant. Removal takes effect immediately for emails, portal access and existing portal sessions. Participants cannot remove the requester or other participants. [PRD FR-11]
- **FR-028**: The system MUST limit how many added-emails and acknowledgements a single sender can cause in a period, so the desk cannot be used to send mail to lists of third-party addresses.

**Internal notes**

- **FR-029**: Internal notes MUST be visible, on desk tickets only, to members of the desk's agent and lead groups in addition to those who can already see whispers site-wide. The site-wide whisper setting is not changed and agents gain no whisper access outside desk tickets. [PRD FR-12]
- **FR-030**: Internal notes, agent-only system notes and timeline entries MUST NOT appear in any email to requesters or participants, in the portal (pages or data), in the added-email, or in any transcript or other document delivered to requesters or participants. [PRD FR-13, and applied to FR-26 — see Assumptions]
- **FR-031**: Internal notes MUST NOT count as a public reply for SLA purposes. [PRD FR-13]

**Macros**

- **FR-032**: A macro MUST have a name unique within the desk, optional reply text with the placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, and an ordered list of actions: set status, set priority, add tags, assign (to the applying agent or a named agent of the desk), add requester to group, add an internal note. Placeholder values are inserted as plain text. [PRD FR-14]
- **FR-033**: Any agent or lead of the desk MUST be able to create, edit and delete the desk's macros; macros are shared across the desk and show who last edited them. Macros of one desk are not visible or usable from another. [PRD FR-15]
- **FR-034**: Each desk MUST have a list of **grantable groups**, managed only by site admins and empty by default. The "add requester to group" action MUST offer only these groups, using the standard group picker. Automatically populated groups (staff, admins, moderators, trust levels) and the desk's own agent and lead groups can never be grantable. [PRD FR-16, narrowed — see Assumptions]
- **FR-035**: Every macro action MUST be checked at the moment it is applied, on every route, against (a) the desk's current configuration — the group is still grantable, the assignee is still an agent, the tags are permitted — and (b) for agent-initiated routes, what the applying agent is themselves allowed to do. A macro MUST NOT let anyone cause an effect they could not be given authority for through desk configuration. Actions that fail the check are skipped and reported in an agent-only note; remaining actions run.
- **FR-036**: A macro MUST be applicable from the composer, from an agent email (`#macro`), through the API, and by an SLA rule, and MUST produce the same result on all four routes given the same ticket and desk configuration. Macros MUST keep working when their author leaves the team. [PRD FR-17]
- **FR-037**: SLA rules ("when *condition* holds for *duration*, apply *macro*") MUST be created and edited only by leads, evaluated at least every 10 minutes, applied at most once per ticket per time the condition is met, and recorded as applied by the system together with the rule. When an agent edits a macro that an SLA rule uses, the desk's leads MUST be able to see that it changed.
- **FR-038**: Group memberships granted by a macro MUST be recorded in the group's own history and the ticket timeline with who applied the macro.

**Requester portal**

- **FR-039**: Entering an email address on `/support` MUST send a sign-in link when the address is the requester or a participant on at least one ticket. The visible response and its timing MUST be indistinguishable whether or not a link was sent. Links are single-use, valid for 30 minutes, unguessable, and not stored in a form that would let someone with read access to stored data sign in. Requests are rate-limited per address and per requesting source. Automatic link fetching by mail scanners MUST NOT consume a link. [PRD FR-22]
- **FR-040**: Following a valid link MUST start a portal session lasting 30 days, confined to the portal: it MUST NOT create or imply a forum session, count the person as an active forum user, or grant any forum permission — including when the person's email belongs to a full forum account. The session MUST be unreadable by page scripts, sent only over secure connections, and usable only under `/support`. Portal visitors MUST be able to sign out, and anonymising, deleting or suspending the underlying user ends their portal sessions.
- **FR-041**: `/support/my` MUST list the tickets on which the portal user is the requester or a current participant — reference, subject, status, last update — newest first, 30 per page, including Solved and Closed tickets. [PRD FR-23]
- **FR-042**: `/support/my/:reference` MUST show the ticket's public replies, attachments and status to its requester and current participants only; anyone else MUST receive the same "not found" result as for a nonexistent reference. Authorisation is checked on every request, not only at sign-in. [PRD FR-24]
- **FR-043**: The portal MUST show only public replies: never internal notes, agent-only notes, deleted or hidden posts, edit history, timeline entries, SLA data, assignee workload, other participants' email addresses beyond their display names, or agents' email addresses.
- **FR-044**: From a ticket page the requester and participants MUST be able to reply (posted under their name with the same effects as an emailed reply) and mark the ticket solved. The requester MUST be able to remove participants. [PRD FR-24]
- **FR-045**: Every portal page MUST also be available as data at the same path with `.json`, under exactly the same access rules, and the portal's pages render from that data. [PRD FR-25]
- **FR-046**: Any portal response that depends on who is signed in to the portal MUST NOT be stored in or served from a cache shared between visitors, and MUST be marked so that browsers and intermediaries do not store it for reuse by others. Only content identical for every visitor (the sign-in page, static assets) may be shared-cached. [PRD §9.4, changed — see Assumptions]
- **FR-047**: All portal actions that change something (request link, reply, mark solved, remove participant, sign out, submit rating) MUST be protected against being triggered from another website, and replies MUST be rate-limited per portal user.
- **FR-048**: Attachments shown in the portal MUST be downloadable by the portal user for tickets they can see, with protection no weaker than the site applies to attachments in private conversations.
- **FR-049**: Leads MUST be able to set the portal's title and logo.

**Linked files**

- **FR-050**: When an email posted to a ticket from its requester or a participant contains a link whose host exactly equals an entry in the desk's trusted file hosts, the system MUST fetch the file (maximum 250 MB, and never more than the site's storage rules allow), attach it to that reply, and keep the original link in the post. Links in agent emails and auto-generated emails are not fetched. [PRD FR-18]
- **FR-051**: Desks MUST ship with these trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`. [PRD FR-19]
- **FR-052**: Leads MUST be able to add and remove trusted file hosts. Entries are host names only (no addresses, wildcards, paths, ports or credentials). Changes are recorded with the lead's name. [PRD FR-20]
- **FR-053**: Adding a host to a desk's trusted list MUST NOT by itself allow the server to connect to private, loopback, link-local, cloud-metadata or other internal addresses. A link is fetched from such an address only when a site admin has separately approved that host for internal access through the site's existing control for that purpose. Where that approval exists, the desk fetches from the host like any other trusted host. [PRD FR-20 and §7.4, changed — see Assumptions]
- **FR-054**: When following redirects during a fetch, the system MUST apply the internal-address rule of FR-053 to every hop, using the address actually connected to, MUST limit the number of hops, MUST allow only secure web links, and MUST never weaken certificate checks.
- **FR-055**: Fetched files MUST be treated as untrusted content: subject to the site's permitted file types, never executed or rendered inline as active content, and attributed to the email's sender.
- **FR-056**: The system MUST cap the number of links fetched per email and the total fetched per ticket and per sender per day; links over a cap stay as links and an agent-only note says so.
- **FR-057**: When a fetch fails, the system MUST add an agent-only note with the link and a reason, and retry twice — 5 and 30 minutes later. Failure reasons shown MUST NOT include response content from internal addresses. [PRD FR-21]

**Solving, transcript and satisfaction**

- **FR-058**: When a ticket becomes Solved by any route, the system MUST send one "Your request SD-1042 has been solved" email to the requester and each participant, with the customer transcript attached as `SD-1042-transcript.pdf`. [PRD FR-26]
- **FR-059**: The transcript MUST exist in two audiences produced by one renderer: the **customer transcript** (public replies only, with authors, timestamps and attachment names) and the **internal transcript** (the same plus internal notes, labelled as such and the document marked internal). The public replies MUST read identically in both. Only the customer transcript may ever be attached to, linked from or otherwise delivered in anything sent to requesters or participants; the internal transcript is available only through Export transcript to agents, leads and site admins. [PRD §5.2, §5.7, FR-26, changed — see Assumptions]
- **FR-060**: Producing a transcript MUST NOT cause the server to fetch images or other resources referenced by ticket content from outside the site.
- **FR-061**: The solved email MUST include a satisfaction rating — Good or Bad, with an optional comment — recorded on the ticket with who gave it. The rating links are unguessable, valid only for that ticket and for rating, never sign anyone in, and a later rating replaces an earlier one. Automatic link fetching MUST NOT record a rating. [PRD FR-27]
- **FR-062**: A reply from the requester or a participant to a Solved ticket within the desk's reopen window (default 14 days, set by leads) MUST reopen it as Open. After the window a Solved ticket becomes Closed, and a reply to a Closed ticket MUST open a new ticket linked to the old one, with the same requester/participant check as FR-012.

**Status and SLA**

- **FR-063**: Status MUST move automatically as follows: the first public agent reply moves New to Open; a requester or participant reply moves Pending or On hold to Open. All other changes are explicit (agent action, email command, macro, SLA rule, portal "Mark as solved").
- **FR-064**: Each desk MUST have an SLA policy, set by leads, giving first-response and resolution targets per priority; the ticket's SLA due time is derived from it on a 24/7 clock, paused while the ticket is Pending or On hold, and stops at Solved.

**Agent access, API and audit**

- **FR-065**: Access MUST follow this table, enforced on the server for every route (Discourse UI, email, API, portal):

  | Action | Requester | Participant | Agent | Desk lead | Site admin |
  |---|---|---|---|---|---|
  | View ticket in portal | own | tickets they are on | — | — | — |
  | View ticket in Discourse | — | — | own desk | own desk | all |
  | Reply | ✓ | ✓ | ✓ | ✓ | ✓ |
  | Read / write internal notes | — | — | ✓ | ✓ | ✓ |
  | Status / priority / assign | mark solved only | mark solved only | ✓ | ✓ | ✓ |
  | Add participants | by verified CC | by verified CC | ✓ | ✓ | ✓ |
  | Remove participants | ✓ | — | ✓ | ✓ | ✓ |
  | Create / edit / apply macros | — | — | ✓ | ✓ | ✓ |
  | Export internal transcript | — | — | ✓ | ✓ | ✓ |
  | Desk settings: SLA, SLA rules, branding, prefix, trusted file hosts, reopen window | — | — | — | ✓ | ✓ |
  | Create desk; choose agent and lead groups; grantable groups; approve hosts for internal access | — | — | — | — | ✓ |

- **FR-066**: Members of the lead group MUST have the same access to the desk's tickets as agents even when they are not members of the agent group.
- **FR-067**: The system MUST offer agents and leads programmatic access to: list a desk's tickets, read and update a ticket, apply a macro, and add an internal note — limited to desks they belong to, with separate read and write permissions for API keys. Programmatic actions obey the same checks as the same actions in the UI.
- **FR-068**: Every status change, assignment, priority change, macro application (with each action's outcome), participant addition, approval and removal, merge, rating and desk-setting change MUST be recorded in a ticket or desk timeline with the actor (the agent, the portal user, or the system and the rule for SLA rules) and time. Desk creation and changes to agent group, lead group, grantable groups MUST be recorded in the site's staff action log.
- **FR-069**: The system MUST announce ticket lifecycle moments (created, status changed, solved, and similar) in a way the site's existing automation features can react to; payloads never include internal-note content for consumers not entitled to it.
- **FR-070**: Agents and leads MUST have a dashboard per desk: tickets per status, SLA breaches, first-response time; satisfaction by agent is shown to leads, and each agent sees ratings on tickets they can view.

### Key Entities

- **Desk**: A help desk built on one group inbox. Has an agent group, a lead group, a ticket prefix unique on the site, a ticket counter, trusted file hosts, grantable groups (admin-managed), an SLA policy, a reopen window, portal title and logo.
- **Ticket**: One customer conversation on a desk; wraps exactly one existing group-inbox conversation. Has a number unique within the desk, requester, status, priority, assignee, SLA due time, solved time, satisfaction rating and comment, tags, and an optional link to a predecessor ticket.
- **Participant**: A person other than the requester on a ticket, with how they were added (CC, sender, agent, portal/merge) and when; may be *pending* agent approval.
- **Internal note**: A reply on a ticket visible only to the desk's agents, leads and site staff.
- **Macro**: A named, desk-shared reply text plus ordered actions, with last editor.
- **SLA rule**: A lead-defined condition and duration on a desk that applies a macro.
- **Portal sign-in link**: A single-use, short-lived credential tied to one person, with expiry and time of use.
- **Portal session**: A 30-day sign-in to the portal for one person, separate from any forum session and revocable.
- **Linked file**: A file fetched from a trusted host and attached to a reply, with source link, outcome and attempt history.
- **Ticket event**: A timeline entry — kind, actor, details, time — for a ticket or desk.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At the design partner with a 23% duplicate-conversation rate, fewer than 3% of customer replies open a new ticket when they belong to an existing one.
- **SC-002**: Median clicks per solved ticket falls from 9 to 4 at the two measured design partners.
- **SC-003**: During a "solved wave" of 1,400 tickets solved in an hour and about 5,200 portal page views in 20 minutes, 95% of portal pages load in under 300 ms and agent pages are not noticeably slower.
- **SC-004**: In testing with any number of simultaneous portal users, zero responses contain a ticket, subject or reference belonging to someone else.
- **SC-005**: Zero internal notes reach a requester or participant by any route — email body, attachment, transcript, portal page, portal data or added-email — across the full automated test suite and beta.
- **SC-006**: 100% of emails with a forged agent, requester or participant From address used in testing fail to run commands, post as an agent, add participants or reveal ticket content.
- **SC-007**: No one who is not already on a ticket can read it or be added to it by knowing or guessing its reference, in 100% of test attempts by email, portal and API.
- **SC-008**: No macro application, by any of the four routes, adds a user to a group outside the desk's admin-approved grantable groups, in 100% of test attempts.
- **SC-009**: No linked-file fetch reaches an internal address that a site admin has not approved, directly or via redirect, in 100% of test attempts.
- **SC-010**: A macro applied by composer, email, API and SLA rule produces identical ticket outcomes in 100% of equivalence tests.
- **SC-011**: At least 15% of solved emails result in a satisfaction rating.
- **SC-012**: A requester can go from entering their email on `/support` to reading a ticket in under 2 minutes, without creating an account.
- **SC-013**: Agents can complete reply, status change, assignment and internal note entirely by email, with each taking effect within 2 minutes of sending.
- **SC-014**: Visiting the portal never makes a requester appear signed in to the forum or count as an active forum user (0 occurrences).

## Assumptions

### Decisions that depart from the PRD

Nobody was available to confirm these; each was decided in favour of the PRD's own stated goals (G3, G4) where its design sections conflict with them. Each should be reviewed by the PM and Eng lead before planning.

1. **Customer transcript excludes internal notes (FR-059).** The PRD says the solved email attaches the transcript "generated by the same transcript renderer as Export transcript so customers and our agents always look at the same document", and that Export transcript contains "every internal note". Taken together that emails every internal note to the customer, contradicting G4 and PRD FR-13. Decision: one renderer, two audiences; customers always get the public-only version.
2. **Reference and header matching only attaches mail from people already on the ticket (FR-012, FR-013).** The PRD wants subject matching to work "regardless" of the group's unknown-sender setting. References are sequential and the site's own message identifiers are predictable, so anyone could write `SD-1041` in a subject, be added as a participant, and be mailed the conversation so far plus a portal link. Decision: matching works without touching group settings for the requester, participants and agents — which is the Northwind case of the same people replying from clients that drop headers — while strangers get a new ticket that agents can merge in one step. Impact: a customer replying from a different address than before lands in a new, flagged ticket rather than the old one.
3. **Agent treatment requires verified origin, not just a matching From address (FR-016, FR-017).** PRD FR-5/FR-7 identify agents by From address alone; From is trivially forged, and agent email can post under an agent's name, write notes, solve tickets and apply macros that grant group access. The site already evaluates sender-authentication results on inbound mail; acceptable evidence is to be settled in planning (for example a passing, aligned sender-authentication verdict, or a reply to a per-recipient unguessable reply address). Impact: sites whose inbound mail path provides no authentication verdicts need to configure one before agents can work by email.
4. **Automatic CC-adds require a verified sender (FR-018).** Otherwise a forged "from the requester" email CC'ing the forger yields the conversation history and portal access. Unverified adds are held for one-click agent approval. Impact: customers whose mail domains publish no sender authentication will see their CC'd colleagues wait for an agent.
5. **"Add requester to group" is limited to admin-approved grantable groups and re-checked on apply (FR-034, FR-035).** The PRD lets any agent author a macro that adds a requester to any site group, executed with system authority. An agent could then grant any group — including staff-only or lead groups — to an account they control by opening a ticket from it. Decision: site admins name the groups a desk may grant (for example `beta-testers`, `partners`); nothing else can be granted by any route. Macros still run identically on all four routes and survive their author leaving, which was the PRD's reason for system authority.
6. **Desk leads cannot open the server's internal network (FR-053, FR-054).** PRD §7.4 passes lead-managed trusted hosts as allowed internal hosts. Combined with links supplied by anyone who can email the desk and files shown back to them in the portal, that lets an outsider read internal services through any host name a lead adds (or any host whose DNS someone else controls). Decision: leads manage which *public* hosts are trusted; reaching internal addresses additionally needs the site admin's existing internal-hosts approval. Impact: on-prem hosts such as `files.northwind.lan` work on self-hosted sites once the admin approves them; on hosted sites such names are generally not reachable from our network at all, which the PRD does not address — to be raised with the design partners.
7. **Portal pages are not served from the shared logged-out cache (FR-046).** PRD §9.4 caches portal pages for a minute as anonymous pages. That cache does not distinguish portal sessions, so `/support/my` for one customer would be served to the next. Decision: personal portal responses are never shared-cached. The stated peak (about 4–5 page views per second) is small enough that the 300 ms target (SC-003) is to be met without shared caching; planning must confirm with a load test.
8. **Rating and sign-in links must survive mail scanners (FR-039, FR-061).** "One-click" is kept as the user experience, but an automatic fetch of the link must neither record a rating nor consume a sign-in link.

### PRD open questions, resolved

- Ticket prefix is not editable once tickets exist (FR-009).
- Satisfaction by agent is shown to leads; agents see ratings on individual tickets (FR-070).
- Closed tickets are shown in the portal list by default (FR-041).
- Transcripts are PDF only in v1.
- SLA clocks run 24/7 in v1; no per-desk business hours (FR-064).

### Other assumptions

- Priority values are Low, Normal, High, Urgent; `#status` by email is limited to pending, on-hold and solved as listed in the PRD.
- Automatic status moves (FR-063) and SLA pausing on Pending / On hold (FR-064) follow common help-desk practice; the PRD does not specify them.
- A participant's reply reopens a Solved ticket the same way the requester's does.
- A follow-up ticket opened after the reopen window starts with only its sender; participants of the old ticket are not carried over.
- For bulk conversion, the requester is the conversation's first non-agent author; conversations with none are converted with the creator as requester.
- One rating per ticket; the latest replaces earlier ones.
- Per-email and per-day caps for link fetching, added-emails and sign-in requests will be given concrete default values in planning.
- Existing inbound-email behaviour (screened or blocked addresses, spam handling, suspended users, size limits, staged-user limit) continues to apply to desk mail unchanged.
- Hosted availability is limited to Business and Enterprise plans by the hosting platform, outside this feature.
- Dates: beta with four design partners from 1 Feb 2027; general availability 16 Mar 2027.

### Dependencies and constraints noted for planning

- The feature ships as a bundled plugin, off by default, alongside the existing assignment plugin whose layout it follows.
- The PRD assumes an extension point in the inbound group-email path and an existing PDF helper. Neither exists in the repository today: the first needs a small, reviewed core change; the second needs a new PDF-rendering dependency or an alternative. Both need owner sign-off during planning.
- The site's JSON:API framework is owned separately and must not be modified for this feature without its owner's approval; the desk API should use existing capabilities.
- The email and notifications reviewer named in the PRD should review FR-010 to FR-028 and FR-058 to FR-062.
