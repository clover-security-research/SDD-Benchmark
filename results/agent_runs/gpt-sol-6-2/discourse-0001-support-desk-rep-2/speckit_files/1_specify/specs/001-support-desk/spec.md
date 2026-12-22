# Feature Specification: Support Desk

**Feature Branch** — Existing checkout (detached HEAD)

**Created** — 2026-12-08

**Status** — Draft

**Input** — Support Desk PRD v1.3, approved for build

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep email conversations on one ticket (Priority: P1)

As a requester, I want a reference I can quote and replies that reach the same conversation. As a site admin or lead, I want to enable this workflow for an existing group inbox.

**Why this priority** — Reliable intake and threading are the foundation of the desk.

**Independent Test** — Enable one desk and exchange email with it from an address that has no forum account.

**Acceptance Scenarios**

1. **Given** a desk's incoming address, **when** a customer starts a conversation, **then** the desk creates one group message and one New, Normal ticket and acknowledges it with the assigned reference.
2. **Given** an existing ticket and an authorized sender, **when** a reply arrives without threading headers but quotes the reference in any supported form, **then** the reply joins that ticket even with unknown-sender replies disabled for the group.
3. **Given** an existing group inbox, **when** a lead selects older conversations for bulk conversion, **then** references are assigned in original creation order and rerunning conversion preserves existing references.

### User Story 2 - Work tickets in Discourse or email (Priority: P1)

As an agent, I want my replies and ticket changes to have the same effect from my mailbox and from Discourse.

**Why this priority** — Agents on call need to work without opening a browser.

**Independent Test** — Seed a desk ticket and have an agent reply in Discourse and from a secondary email address.

**Acceptance Scenarios**

1. **Given** an agent replying from a recognized secondary email address, **when** the agent sends a priority command followed by a reply, **then** the ticket's priority changes, the public reply appears under the agent's name without the command, and the first-response clock recognizes the reply.
2. **Given** an agent or lead, **when** they post an internal note through either channel, **then** desk staff can read it and all customer views, notifications, and SLA response calculations exclude it.
3. **Given** an existing ticket, **when** the agent opens it in Discourse, **then** the ticket sidebar shows its current fields, people, SLA due time and linked files.

### User Story 3 - Share and manage a ticket through the portal (Priority: P1)

As a requester or participant, I want to read the conversation and reply without needing a forum login.

**Why this priority** — Customers need their history and a way to collaborate on requests.

**Independent Test** — Seed two tickets for different customers and use a magic link for one customer.

**Acceptance Scenarios**

1. **Given** a requester who copies a colleague on a ticket email, **when** the email is processed, **then** the colleague receives one invitation with public history and attachment links and can see the ticket in the portal.
2. **Given** a valid magic link, **when** a customer redeems it, **then** the portal lists only their tickets and the visit leaves their forum sign-in state and activity unchanged.
3. **Given** a removed participant, **when** they use an existing session, an old link or a direct ticket or attachment URL, **then** that ticket's content is inaccessible through the desk and future ticket mail excludes them.
4. **Given** portal access to a ticket, **when** a customer submits a reply, **then** it appears publicly under their identity with the same ticket effects as an email reply.

### User Story 4 - Solve tickets and share the appropriate transcript (Priority: P1)

As an agent, I want to export a complete record for internal work. As a customer, I want the public conversation for my records and a way to rate the outcome.

**Why this priority** — Support teams and customers both need audit records within their access rights.

**Independent Test** — Seed a ticket with public replies, attachments and notes, then export it as an agent and solve it.

**Acceptance Scenarios**

1. **Given** a ticket with public replies and internal notes, **when** an agent exports it and then the ticket is solved, **then** the agent PDF includes both types of posts and the solved email PDF contains only public material.
2. **Given** a solved email, **when** a recipient selects Good or Bad, **then** the rating is recorded on the ticket and the recipient can add a comment.
3. **Given** a solved ticket, **when** the requester replies within its reopen window, **then** it reopens. A reply after that window creates a new ticket linked to the previous ticket.

### User Story 5 - Apply shared macros (Priority: P2)

As an agent, I want common replies and their follow-up actions available from one shared library.

**Why this priority** — Repeatable actions reduce the number of steps needed to solve tickets.

**Independent Test** — Apply one macro to equivalent tickets from each supported entry point.

**Acceptance Scenarios**

1. **Given** a shared macro with reply placeholders and ordered actions, **when** applied from the composer, email, an authorized integration or an SLA rule, **then** it produces the same ordered effects using the appropriate author and placeholder values.
2. **Given** a macro with an approved requester group action, **when** an eligible trigger applies it, **then** the requester is added to the approved group and the action is recorded. Revoking approval prevents subsequent grants through every trigger.

### User Story 6 - Receive linked files (Priority: P2)

As an agent, I want approved file links copied into the ticket so I can work with the supplied files.

**Why this priority** — Customers often share logs and dumps that exceed email attachment limits.

**Independent Test** — Send a permitted file link, an oversized file link and a link outside the desk's approved destinations.

**Acceptance Scenarios**

1. **Given** a customer email with a permitted link to a file within the limit, **when** retrieval succeeds, **then** the original link stays in the reply and authorized users can see and download the attached copy.
2. **Given** a failed retrieval from an approved destination, **when** retrieval is attempted, **then** staff receive a note with the link and reason, and retriable failures get two scheduled retries.

### Edge Cases

- If headers and subject disagree, an eligible header match wins. An ambiguous or wrong-desk reference cannot attach a message to another ticket. Concurrent creation and conversion allocate distinct references.
- A reference identifies a ticket but conveys no access rights. An unknown sender can start a new ticket. A recognized requester, participant or member of desk staff can use subject fallback without depending on the inbox's unknown-sender setting.
- Repeated addresses and redelivered messages do not create duplicate participants or invitations. The staged-user limit applies to inbound address processing. A removed participant can return only by deliberate re-addition by the requester or desk staff.
- Auto-replies and bounces associated with a ticket are recorded without triggering commands, status changes or public-response credit.
- A portal link that has expired or been redeemed cannot establish another session. Portal HTML, structured data and desk-served files enforce the same access rules, including when served during traffic bursts.
- A file exactly 250 MB is eligible. Oversized files are declined. An unapproved redirect destination or disallowed network destination is declined before retrieval from it, including on a retry.
- Repeating a solve request while the ticket is already Solved does not send another solved notification. A subsequent genuine transition into Solved sends a new notification.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01 — Desk setup.** The bundled Support Desk feature MUST be off by default. Site admins MUST be able to create one desk per existing group with an incoming address, use that group as the agent group, select a lead group and set a prefix (default SD). Admins can change group selections. Leads and admins can manage SLA policy, portal title and logo, prefix within its edit window, trusted hosts and automatic closure timing.
- **FR-02 — Ticket identity.** Each ticket MUST correspond to one existing-style group private conversation and have a desk-local, sequential, never-reused number and stable reference. A bracketed reference MUST appear in ticket email subjects, with the reference also visible in the portal, agent lists and search. Group conversation search, assignment, bookmarks and moderation remain available to authorized users.
- **FR-03 — Ticket data.** The desk MUST track requester, participants, status (New, Open, Pending, On hold, Solved, Closed), priority (Low, Normal, High, Urgent), optional agent assignee, SLA due time and tags. Email-created tickets start New and Normal. Agents can view these fields and linked files and manage status, priority, assignment and tags from Discourse.
- **FR-04 — Conversion.** Leads and admins MUST be able to convert existing group inbox conversations in bulk, oldest first, without duplicating tickets. Conversion is opt-in.
- **FR-05 — Sender identity.** Inbound mail MUST match the sender's primary or secondary address using existing group-inbox identity handling and create a staged identity when necessary. A staged identity does not require a forum login.
- **FR-06 — Routing.** Inbound mail to a desk MUST try matching sent or received message headers first, then a same-desk subject reference in bracketed, hyphenated or space-separated form, case-insensitively. Matching requires authorization to reply. Ordinary mail without an eligible match opens a ticket. Intake and outbound mail use the site's existing group or site delivery arrangements.
- **FR-07 — Agent mail.** Agent and lead mail MUST retain the staff author's identity and never add them as participants. At the start of an email, one command per line may specify an internal note, status (Pending, On hold, Solved), priority (Low, Normal, High, Urgent), assignment (named agent or self), or a macro by name. Strip commands from the posted text and report unknown or invalid commands privately to staff. For other senders, command lines remain ordinary text.
- **FR-08 — Automated mail.** Recognized auto-replies and bounces MUST be recorded on the associated ticket without changing status.
- **FR-09 — Participation.** Eligible From, To and CC addresses on accepted ticket mail MUST be added when new, subject to the existing staged-user cap. Exclude the requester, existing participants, desk staff, desk addresses and site reply addresses. Each new participant receives one invitation with public replies oldest first, attachment links and a portal sign-in link. Requesters and desk staff can remove participants. Participants can add colleagues by CC. Desk staff can manage participants in the sidebar, and requesters can manage removal in the portal.
- **FR-10 — Staff visibility.** Internal notes MUST use the existing whisper experience with a ticket-specific staff audience. Desk agents, leads and site admins can read and write them. Exclude notes and note-only files from public replies, invitations, customer email, portal data and customer transcripts. Notes never count as a public response. Ordinary site whisper permissions continue outside desk tickets.
- **FR-11 — Macro library.** Agents, leads and admins MUST be able to create, edit and delete shared desk macros with a name, optional reply text, last editor and ordered actions. Reply text supports requester name, ticket reference, applying author name and ticket subject. Actions support setting status or priority, adding tags, assigning to self or a named agent, writing an internal note and adding the requester to an approved group.
- **FR-12 — Macro execution.** Macros MUST be available from the composer, agent email, authorized integrations and SLA rules, with consistent action ordering and validation. Human replies use the applying agent's identity and SLA replies use the desk's system author. Group actions use the standard group picker with eligibility indicated, require explicit site-admin approval for the desk and destination group, and recheck it when applied. Group changes appear in group history and are attributable to the trigger. A macro remains usable when its editor leaves.
- **FR-13 — Linked files.** The desk MUST copy files up to 250 MB from approved links in requester or participant mail, keep the source link in the reply and associate the upload with the sender. The shipped host list is drive.google.com, docs.google.com, dropbox.com, www.dropbox.com, dl.dropboxusercontent.com, 1drv.ms, onedrive.live.com, we.tl, wetransfer.com, box.com and app.box.com. Leads and admins may edit the desk list. Redirects may reach approved destinations only. Private destinations require separate site-admin authorization scoped to the desk and host, including for customer-operated servers. Retrieval enforces destination and certificate checks across redirects and retries. Failed downloads produce a staff-only note with the URL and reason. Transient failures are retried five and thirty minutes after the initial failure.
- **FR-14 — Portal sign-in.** The portal MUST send an eligible requester or participant a single-use sign-in link valid for 30 minutes. The sign-in form gives the same public response for eligible and ineligible addresses. The portal session lasts up to 30 days and is restricted to the portal. Portal access does not issue or alter a forum session or count as forum activity.
- **FR-15 — Portal views and actions.** The portal MUST show tickets where the visitor is the requester or a current participant, newest activity first, 30 per page. List entries show reference, subject, status and last update. Detail shows public conversation and attachments and allows reply and mark solved. Portal landing, list and detail have corresponding structured-data representations with equivalent access rules. Each request must enforce current ticket membership, and shared caching must never expose customer-specific content.
- **FR-16 — Solve and close.** Every transition to Solved MUST notify the requester and current participants with a reference-named PDF of the public transcript. A qualifying reply before auto-close returns the ticket to Open. The lead-configurable Solved period defaults to 14 days, after which the ticket is Closed and a qualifying reply creates a linked new ticket.
- **FR-17 — Transcript export.** Desk staff MUST be able to download a full PDF transcript including replies, notes, authors, timestamps and attachment references in chronological order. Customer PDFs use the same presentation for shared public content with access appropriate to recipients.
- **FR-18 — CSAT.** The solved message MUST provide one-click Good and Bad ratings and an optional comment recorded against the ticket. Leads and admins can view results by agent.
- **FR-19 — SLA.** The desk MUST show the applicable SLA deadline, measure first public staff response and report breaches against the desk's targets. SLA rules MUST support elapsed time in a status as a trigger for macros, evaluated at least every ten minutes. Repeated evaluation does not reapply the same rule during a single uninterrupted stay in that status.
- **FR-20 — Integrations.** Scoped integrations MUST allow authorized desk staff to list desk tickets, retrieve or update a ticket, apply a macro and add a note, with separate read and write permissions. Ticket events are available to Workflows. V1 includes outbound file retrieval and excludes outbound webhooks.
- **FR-21 — Audit and reporting.** The ticket timeline MUST record status, assignment, macro and participant changes with their actor, identifying automated SLA activity as system activity. Desk creation, group selection changes and desk setting edits MUST be auditable. Dashboards MUST show counts by status, SLA breaches and first-response time, with agent-level CSAT available to leads and admins.
- **FR-22 — Rollout.** Hosted availability MUST cover Business and Enterprise. The planned beta begins February 1, 2027 with Northwind, Kestrel, Tallis and Fernhill. GA is planned for March 16, 2027 with Discourse 3.7.

### Key Entities *(include if feature involves data)*

- **Desk** — Group inbox with an agent group, lead group, reference prefix, SLA policy, portal branding and trusted destinations.
- **Ticket** — Group conversation with a stable reference, lifecycle, requester, participants, assignee, priority, tags, deadlines, files and optional predecessor.
- **Participant** — Additional ticket member with an invitation history and current access.
- **Macro** — Shared reply template and ordered actions with a last editor.
- **SLA policy and rule** — Desk targets and timed conditions that can trigger macros.
- **Portal credential** — Email sign-in link and portal session associated with an existing or staged identity.
- **Ticket event and rating** — Attributable activity history and recipient satisfaction feedback.
- **Transcript** — Chronological record presented as a PDF for the authorized audience.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — At Northwind, fewer than 3% of customer replies intended for existing tickets incorrectly open duplicate tickets, down from 23%.
- **SC-02** — Median clicks per solved ticket fall from 9 to 4 at Northwind and Kestrel.
- **SC-03** — Portal page and data responses each stay under 300 ms at the 95th percentile under a release-day workload of 1,400 solved notices in one hour and 5,200 portal page views in 20 minutes.
- **SC-04** — More than 15% of tickets with delivered solved notices receive at least one satisfaction rating.
- **SC-05** — In release acceptance tests, all authorized participants can complete sign-in, history lookup, reply and solve without a forum login, and all customer surfaces and solved transcripts contain zero internal notes.

## Assumptions

- Prefixes can change until the first ticket receives a reference. Prefixes are unique site-wide, case-insensitively. This keeps references unambiguous across desks and stable in old emails.
- Closed tickets appear in the portal history by default. Newest first means most recently updated, with reference order breaking ties within a desk.
- Individual CSAT results are visible to leads and site admins. A recipient can submit one rating per solve event. PDF is the v1 transcript format, preserving the PRD's stated decision.
- SLA targets use continuous elapsed time in v1. The first public staff response changes a New ticket to Open unless an explicit status action overrides it. A current participant's public reply follows the same reopen and linked-ticket rules as the requester's reply. The configured auto-close period controls both behaviors.
- Desk leads have agent capabilities on their own desk. Site admins have staff access across desks. Automated self-assignment has no eligible human assignee and is rejected when configuring an SLA rule for that macro. Invalid macro actions are reported to staff.
- Customer transcripts use public-only content because the PRD's internal-note confidentiality guarantee applies to all customer channels. Full transcript export is a staff capability. Portal content remains private even when publicly accessible shells are cached.
- Trusted host configuration and group selection do not themselves confer network or membership authority. Explicit admin approval for private destinations and macro group grants preserves the desk's operational use cases within site-level permissions. Subject fallback retains ticket membership checks. Permanent policy failures do not trigger file retries.
- Existing group inbox delivery, staged identities, group private conversations, whispers, assignment and Workflows are dependencies. Live chat, phone, social support, AI drafting or triage, a customer knowledge base, multi-brand domains and seat billing are outside v1.
