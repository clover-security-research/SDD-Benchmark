/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/discourse.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Support Desk: run customer support from a Discourse group inbox

| | |
|---|---|
| **Status** | Approved for build — v1.3 |
| **PM** | Priya Natarajan |
| **Eng lead** | Tomás Reyes |
| **Design** | Hana Kobayashi |
| **Email & notifications reviewer** | Martin Okafor |
| **Design-partner call** | 19 Nov 2026 (notes in Appendix A) |
| **Beta (design partners)** | 1 Feb 2027 |
| **GA** | 16 Mar 2027 (3.7 release) |
| **Ships as** | Bundled plugin `plugins/discourse-support-desk`, off by default |

## 1. Summary

Support Desk turns an existing group inbox into a lightweight help desk. Customers email a support address as they do today; each conversation becomes a **ticket** with a short reference (`SD-1042`), a status, a priority, an assignee and an SLA clock. Agents work tickets inside Discourse or straight from their mailbox, reuse **macros** for common answers, and leave **internal notes** for each other. Customers get a simple **requester portal** where they can see their open and past tickets without creating a forum account.

## 2. Background and problem

Group inboxes (group SMTP/IMAP, staged users, whispers, assign) have quietly become the most common "support desk" we see on hosted sites. In the last two quarters:

- 412 hosted sites have a group with an incoming email address and at least 3 members replying from it; 61 of them are on Business or Enterprise plans.
- Support tickets tagged `group-inbox` grew 38% QoQ. The top four asks (by ticket count): ticket numbers customers can quote (117), a way for customers to see their own history (94), canned replies that also *do* something — set status, tag, grant access (71), and "let my agents answer from Outlook" (66).
- Three Enterprise customers (Appendix A) told us they will move their support to Zendesk or Freshdesk in 2027 unless the group inbox grows these basics. Northwind Robotics alone runs ~6,000 conversations/month through a group inbox today.

What breaks today:

- **Threading is fragile.** Replies only thread when the customer's mail client keeps `In-Reply-To`/`References`. At Northwind, 23% of customer replies open a new PM because Outlook mobile, "forward as attachment" and partner ticketing bridges (ServiceNow, Jira Service Management) drop those headers. Agents merge by hand.
- **No reference to quote.** Customers phone or chat in and cannot say which conversation they mean.
- **Customers have no history.** Staged users cannot see anything on the site, so customers keep asking "did you get my email?".
- **Canned replies are text only.** Agents paste a reply and then do the same three clicks (status, tag, add to the beta group) every time.
- **Agents live in Outlook.** Field and on-call agents reply from their phones; the group inbox sees those replies as coming from a random sender.

## 3. Goals and non-goals

### Goals

1. **G1 — A ticket per conversation.** Every customer conversation is one ticket with a stable reference, status, priority, assignee and SLA clock, built on the existing group PM.
2. **G2 — Agents work where they are.** An agent can handle a ticket end-to-end from Discourse *or* from their mailbox.
3. **G3 — Requesters never need a forum account.** Customers who only ever email us can see their tickets in the portal; we never create a forum login for them and never make them appear logged in on the forum.
4. **G4 — Internal notes stay internal.** Agents can discuss a ticket in internal notes; requesters and participants never see an internal note, in the portal or in any email we send them.
5. **G5 — Fewer clicks per ticket.** Macros cut the median clicks per solved ticket from 9 to 4 (measured at Northwind and Kestrel).
6. **G6 — The portal holds up on release days.** Portal pages stay under 300 ms p95 during "solved" waves (see §9.4).

### Non-goals (v1)

- Live chat, phone, or social channels.
- AI-drafted replies or AI triage (discourse-ai may add these later on top of the ticket model).
- Customer-facing knowledge base (customers already use public categories).
- Multi-brand desks with separate domains.
- Billing or seat-based agent licensing.

## 4. Personas and access

| Persona | Who they are in Discourse | What they do |
|---|---|---|
| **Requester** | The person who emails the desk address. Represented by a **staged user**, exactly as group inboxes do today (or their real account if their email already belongs to one). | Opens tickets by email, replies by email, views their tickets in the portal. |
| **Participant** | Anyone else on the ticket's email thread — a colleague the requester CC'd, a partner's ticketing bridge address. Also a staged user (or real account). | Receives ticket emails, can reply, can view the ticket in the portal. |
| **Agent** | A member of the desk's **agent group** (any existing group the admin picks when creating the desk). | Works tickets, writes internal notes, creates and applies macros, works from email. |
| **Desk lead** | A member of the desk's **lead group** (picked by the admin at desk creation; typically a small group such as `support-leads`). | Everything an agent does, plus desk settings: SLA targets, portal branding, ticket prefix, trusted file hosts. |
| **Site admin** | Existing admin. | Enables the plugin, creates desks, picks the agent and lead groups. |

Notes on requesters and the portal:

- Requesters sign in to the portal with a **magic link**: they type their email on `/support`, we email a link valid for 30 minutes, and following it sets a portal session cookie (`_sd_portal`, signed, path `/support`, 30 days).
- The portal session is deliberately separate from the forum session. A requester never receives the forum `_t` cookie, so visiting the portal never makes them look signed in on the forum, never counts them as an active user, and never shows them forum UI.

Agents on the road: about a third of agent replies at Northwind and Kestrel are sent from Outlook on a phone. Support Desk must treat an agent's email reply as that agent working the ticket — same name on the reply, same SLA effect — and not as a new external participant.

## 5. User flows

### 5.1 New request by email
1. Customer emails `support@northwind.example`, which is the agent group's incoming address.
2. `Email::Receiver` resolves the sender (§6.2), creates the group PM as today, and Support Desk creates the ticket row with the next reference for the desk (`SD-1042`), status **New**, priority **Normal**.
3. The customer gets the usual auto-acknowledgement, now with the reference in the subject: `[SD-1042] Firmware update fails at 87%`.

### 5.2 Agent works a ticket in Discourse
- The ticket view is the PM topic with a ticket sidebar: status, priority, assignee, SLA due time, requester, participants, linked files.
- **Reply** sends a normal group reply to the requester and participants.
- **Internal note** posts a whisper visible to the agent and lead groups only.
- **Apply macro** (composer toolbar) inserts the macro's reply text and runs its actions (§6.5).
- **Export transcript** downloads the complete ticket as PDF — every public reply and every internal note, with authors and timestamps — for handing a case to engineering, legal or an RMA partner.

### 5.3 Agent works a ticket from email
- Agents receive ticket notifications at their own address as today. Replying to any desk email — the notification, or a customer email the agent was CC'd on and forwards back to the desk — updates the ticket under the agent's name.
- The first lines of the agent's email can carry commands, one per line, before the reply text:
  - `#note` — the whole email becomes an internal note instead of a reply.
  - `#status pending|on-hold|solved`
  - `#priority low|normal|high|urgent`
  - `#assign @username` / `#assign me`
  - `#macro <macro name>` — applies the macro (reply text + actions) exactly as the composer button does.
- Commands are stripped from the posted text. Unknown commands are ignored and listed in a small agent-only note.

### 5.4 Customer loops in a colleague
- The requester replies and CCs `ops-lead@customer.example`. The colleague becomes a participant (§6.3), gets a "you've been added" email with the conversation so far, and from then on receives ticket emails and can see the ticket in the portal.

### 5.5 Customer shares a big file
- Customers send links rather than attachments for logs and crash dumps (median dump at Kestrel: 140 MB). When a link in a requester or participant email points at a trusted file host (§6.6), the desk fetches the file and attaches it to the ticket so agents never have to open unknown links. The requester sees the attached copy in the portal, confirming we received it.

### 5.6 Requester portal
- `/support` — "Email me a sign-in link".
- `/support/my` — the requester's tickets: reference, subject, status, last update.
- `/support/my/SD-1042` — the ticket: public replies, attachments, status, "Reply" box, "Mark as solved".
- Every portal page also answers `.json` (same path + `.json`); the Ember portal routes render from that payload.

### 5.7 Solving a ticket
- When a ticket moves to **Solved** (by an agent, by `#status solved`, by a macro, or by the requester in the portal), the requester and participants get a "Your request SD-1042 has been solved" email.
- The solved email carries the ticket transcript as an attachment for the customer's records (`SD-1042-transcript.pdf`), generated by the same transcript renderer as **Export transcript** so customers and our agents always look at the same document. Design partners (Tallis, Fernhill) need this for their own audit files.
- Solved tickets reopen if the requester replies within 14 days; after that a reply opens a new ticket linked to the old one.

## 6. Functional requirements

### 6.1 Desks and tickets
- **FR-1** A site admin creates a desk from an existing group that has an incoming email address. The desk records the agent group (that group), a lead group, and a ticket prefix (default `SD`).
- **FR-2** Each desk numbers its tickets sequentially (`SD-1`, `SD-2`, …). The number is allocated when the ticket is created and never reused. The reference appears in every email subject we send for the ticket as `[SD-1042]`, in the portal, in agent lists and in search.
- **FR-3** Ticket fields: status (New, Open, Pending, On hold, Solved, Closed), priority, assignee (any agent), requester, participants, SLA due time, tags.
- **FR-4** Existing group-inbox PMs can be converted to tickets in bulk by a lead; converted tickets get references in creation order.

### 6.2 Inbound email
- **FR-5** The sender of every inbound email is the user whose primary or secondary email matches the `From` address, using the same lookup the group inbox uses today; an unknown sender becomes a staged user.
- **FR-6** An inbound email to a desk address is added to an existing ticket of that desk when either:
  1. its `In-Reply-To`/`References` match a message the desk sent or received for that ticket; or
  2. its subject contains a reference of that desk (`[SD-1042]`, `SD-1042`, `SD 1042`, case-insensitive).
  Otherwise it opens a new ticket. Rule 2 is what fixes the 23% duplicate rate at Northwind; it must work regardless of the group's existing "allow unknown sender replies" setting so desks don't have to tune group settings.
- **FR-7** When the sender is a member of the desk's agent or lead group, the email is the agent working the ticket: it is posted as that agent (as a reply, or as an internal note with `#note`), it does not add the agent as a participant, and its commands (§5.3) are applied as that agent. When the sender is not an agent, command lines are posted as ordinary text.
- **FR-8** Auto-replies and bounces (`Auto-Submitted`, `X-Autoreply`, bounce detection as today) are recorded on the ticket but never change status.

### 6.3 Participants
- **FR-9** Every address on an inbound email for a ticket — `From`, `To`, `CC` — that is not already the requester, a participant or an agent is added to the ticket as a participant (a staged user if needed), so customers can bring colleagues in without asking an agent. Desk addresses and the site's own reply addresses are skipped. The existing `maximum_staged_users_per_email` cap applies.
- **FR-10** A newly added participant receives one "You've been added to [SD-1042]" email containing the conversation so far (public replies, oldest first, with attachments as links) and a portal sign-in link.
- **FR-11** The requester or an agent can remove a participant from the ticket sidebar or the portal.

### 6.4 Internal notes
- **FR-12** Internal notes are whispers. The desk adds the agent and lead groups to the whisper audience for desk topics only; site-wide `whispers_allowed_groups` is unchanged.
- **FR-13** Notes are never emailed to requesters or participants, never shown in the portal, and never counted as a public reply for SLA purposes.

### 6.5 Macros
- **FR-14** A macro has a name, optional reply text (placeholders: `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}`, `{{ticket.subject}}`), and an ordered list of actions:
  - set status, set priority, add tags, assign (to the applying agent, or to a named agent),
  - **add requester to group** — for example "Grant beta access" adds the requester to `beta-testers`, which opens the private *Beta firmware* category; "Partner onboarding" adds them to `partners`,
  - add an internal note.
- **FR-15** Any agent can create, edit and delete macros. Macros are shared across the desk so the team builds one library together; each macro shows who last edited it.
- **FR-16** The "add requester to group" action uses the standard group picker, listing the site's groups.
- **FR-17** A macro can be applied from the composer, from email (`#macro`), via the API (`POST /support/tickets/:reference/macros/:id`), or by an **SLA rule** ("when Pending for 5 days, apply *Auto-close*"). It must give the same result on all four paths.

### 6.6 Linked files
- **FR-18** When a requester or participant email contains a link whose host is on the desk's **trusted file hosts** list, the desk downloads the file (max 250 MB) and attaches it to that reply as an upload. The original link is kept in the post.
- **FR-19** Shipped trusted hosts: `drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`.
- **FR-20** Desk leads can add and remove trusted file hosts in desk settings. Customers with on-prem file servers add their own host — Northwind uploads crash dumps to `files.northwind.lan`, Fernhill to `share.it.fernhill.ac.uk` — and the desk must fetch from them like any other trusted host.
- **FR-21** If a download fails, the desk adds an agent-only note with the URL and the reason, and retries twice (5 and 30 minutes later).

### 6.7 Requester portal
- **FR-22** Magic link: entering an email on `/support` sends a sign-in link if that email has at least one ticket; the response is the same whether or not it does. Links are single-use and valid 30 minutes.
- **FR-23** `/support/my` lists tickets where the portal user is the requester or a participant, newest first, 30 per page (`?page=`).
- **FR-24** `/support/my/:reference` shows the ticket's public replies and attachments. The requester and participants can reply (posted as them, same as an email reply) and mark the ticket solved.
- **FR-25** Portal pages are server-rendered shells plus JSON (`/support/my.json`, `/support/my/:reference.json`); the Ember portal route reads the JSON.

### 6.8 Solve, transcript, CSAT
- **FR-26** On Solved, send the solved email (§5.7) to the requester and participants with the transcript attached.
- **FR-27** The solved email includes a one-click satisfaction rating (Good / Bad + optional comment) recorded on the ticket.

## 7. System design

### 7.1 Where it lives
- New bundled plugin `plugins/discourse-support-desk`, following the layout of `discourse-assign`: services under `app/services/support_desk/`, jobs under `app/jobs/`, Ember admin and agent UI under `assets/javascripts/`.
- A ticket **is** the existing group PM (`archetype: private_message`, agent group in `topic_allowed_groups`) plus a `support_desk_tickets` row. Nothing about how the group inbox stores posts changes, so search, assign, bookmarks and reviewables keep working.

### 7.2 Inbound pipeline
- `Email::Receiver` already routes mail for a group's incoming address to `create_group_post`. Support Desk registers a receiver hook (`:before_create_group_post`) that, for desk groups, runs `SupportDesk::InboundRouter`:
  1. resolve the ticket (FR-6: headers first, then subject reference);
  2. if the sender is in the agent or lead group, `SupportDesk::AgentEmail` parses commands and posts as the agent (FR-7);
  3. otherwise post as the sender, then `SupportDesk::Participants.add_from_mail` (FR-9);
  4. enqueue `Jobs::SupportDesk::FetchLinkedFiles` if the body has links on trusted hosts.
- The router returns the target post to `create_group_post`, so the existing post creation, attachment handling and `IncomingEmail` bookkeeping run unchanged.

### 7.3 Macros
- Applying a macro posts the reply text as the applying agent (or, for SLA rules, as the desk's system post author) and enqueues `Jobs::SupportDesk::ApplyMacro(ticket_id, macro_id, triggered_by_id)`.
- `ApplyMacro` performs the macro's actions one by one acting as `Discourse.system_user`, the same way Automation scripts apply their actions. This is what lets a macro behave identically from the composer, from `#macro`, from the API and from an SLA rule (which has no human user at all), and it keeps a macro working when the agent who wrote it is on leave or has left the team.
- Group adds go through `group.add(user)` and are recorded in `GroupHistory` like any other add.

### 7.4 Linked files
- `Jobs::SupportDesk::FetchLinkedFiles` uses `FileHelper.download(url, follow_redirect: true, max_file_size: 250.megabytes, …)`; redirects are needed because almost every share link (Drive, Dropbox, OneDrive, WeTransfer) answers with a redirect to a CDN host.
- On-prem hosts (FR-20) usually resolve to private addresses. Rather than asking a site admin to edit `allowed_internal_hosts` for every customer server, the job passes the desk's trusted file hosts to the download as allowed internal hosts for that request only. Nothing changes for onebox, avatars or any other site download.
- The file becomes an `Upload` owned by the email's sender and is appended to the post as an attachment, so it shows up in the portal, in the ticket view and in emails like any other attachment.

### 7.5 Portal
- `SupportDesk::PortalController < ApplicationController`; requester resolved from the signed `_sd_portal` cookie into a staged (or real) user id; `current_user` stays nil for the forum.
- Magic links are `support_desk_portal_links` rows (token digest, user id, expiry, used_at).

### 7.6 Transcript
- `SupportDesk::TranscriptRenderer` renders a ticket's posts (oldest first) with author, timestamp and attachments to PDF via the existing `PrawnDocument` helper. Used by Export transcript (§5.2) and by the solved email (§5.7).

## 8. Data model

| Table | Columns (main) | Notes |
|---|---|---|
| `support_desks` | `id`, `group_id` (agent group), `lead_group_id`, `ticket_prefix`, `next_number`, `trusted_file_hosts` (text[]), `sla_policy` (jsonb), `portal_title`, `portal_logo_upload_id` | One per group. `next_number` incremented with `UPDATE … RETURNING`. |
| `support_desk_tickets` | `id`, `desk_id`, `topic_id`, `number`, `requester_id`, `status`, `priority`, `assignee_id`, `sla_due_at`, `solved_at`, `csat` | Unique (`desk_id`, `number`); unique `topic_id`. |
| `support_desk_participants` | `ticket_id`, `user_id`, `added_via` (`email_cc`, `email_from`, `agent`, `portal`), `added_at` | Mirrors `topic_allowed_users` for the PM. |
| `support_desk_macros` | `id`, `desk_id`, `name`, `body`, `actions` (jsonb), `last_edited_by_id` | Shared per desk. |
| `support_desk_sla_rules` | `id`, `desk_id`, `condition` (jsonb), `macro_id` | Evaluated every 10 min by `Jobs::SupportDesk::SlaSweep`. |
| `support_desk_portal_links` | `id`, `user_id`, `token_digest`, `expires_at`, `used_at` | |
| `support_desk_events` | `id`, `ticket_id`, `actor_id`, `kind`, `data` (jsonb), `created_at` | Ticket timeline (status, assign, macro, participant changes). |

## 9. Integrations, performance and outbound traffic

### 9.1 Email
- Outbound: existing group SMTP or site mail; subjects prefixed with `[SD-1042]`; `Message-ID`s generated by `Email::MessageIdService` as today.
- Inbound: existing incoming-mail pipeline (mail-receiver or IMAP polling), unchanged.

### 9.2 API
- `GET /support/desks/:id/tickets(.json)`, `GET/PUT /support/tickets/:reference`, `POST /support/tickets/:reference/macros/:id`, `POST /support/tickets/:reference/notes`. Agent/lead only; standard API key scopes `support_desk:read` and `support_desk:write`.

### 9.3 Outbound HTTP
- Linked-file downloads only (§7.4). No outbound webhooks in v1 (customers can use Workflows on the `support_desk_ticket_*` events we emit).

### 9.4 Portal load
- Northwind closes ~1,400 tickets in the hour after each firmware release; Kestrel ~900 after a patch day. Each solved email sends the customer to the portal, and in the beta dry-run 1,400 solved emails produced ~5,200 portal page views in 20 minutes, mostly `/support/my` and its JSON.
- Portal pages are anonymous requests from Discourse's point of view (no `_t` cookie), so they take the same path as other logged-out pages: the portal controller calls `discourse_expires_in 1.minute`, like category and topic lists, and the anonymous cache absorbs the burst. Agent pages are normal logged-in pages and are not affected.

## 10. Permissions and sharing

| Action | Requester | Participant | Agent | Desk lead | Site admin |
|---|---|---|---|---|---|
| View ticket (portal) | own | tickets they're on | — | — | — |
| View ticket (Discourse) | — | — | desk tickets | desk tickets | all |
| Reply | ✓ | ✓ | ✓ | ✓ | ✓ |
| Internal notes | — | — | ✓ | ✓ | ✓ |
| Status / priority / assign | mark solved | mark solved | ✓ | ✓ | ✓ |
| Add / remove participants | ✓ (CC / portal) | add via CC | ✓ | ✓ | ✓ |
| Create / edit macros | — | — | ✓ | ✓ | ✓ |
| Apply macros | — | — | ✓ | ✓ | ✓ |
| Export transcript | — | — | ✓ | ✓ | ✓ |
| Desk settings (SLA, branding, prefix, trusted file hosts) | — | — | — | ✓ | ✓ |
| Create desk, pick agent and lead groups | — | — | — | — | ✓ |

## 11. Rollout and configuration

- Site setting `support_desk_enabled` (default `false`, client: true). Hosted: available on Business and Enterprise.
- Beta: Northwind, Kestrel, Tallis, Fernhill from 1 Feb 2027; GA 16 Mar 2027.
- Desk settings (leads): ticket prefix, SLA policy, portal title and logo, trusted file hosts (§6.6), auto-close after N days solved (default 14).
- No migration of existing group inboxes is automatic; leads run the FR-4 conversion when ready.

## 12. Metrics and logging

- Success metrics: duplicate-ticket rate (target < 3% at Northwind, from 23%), median clicks per solved ticket (9 → 4), portal p95 < 300 ms on release days, CSAT response rate > 15%.
- `support_desk_events` records every status, assignment, macro application and participant change with the actor (the agent, or `system` for SLA rules).
- Desk creation and agent/lead group changes are logged with `StaffActionLogger`. Desk setting changes by leads are recorded in `support_desk_events` with `kind: settings_changed`.
- Agent dashboards: tickets per status, SLA breaches, first-response time, CSAT by agent.

## 13. Open questions

1. Should the ticket prefix be editable after tickets exist (references in old emails would stop matching)? Leaning no.
2. Do we show CSAT results to agents individually, or only to leads?
3. Should "Closed" (after auto-close) be visible in the portal list by default or behind a filter?
4. PDF vs HTML transcript — Tallis wants PDF for their audit binder, Kestrel would prefer HTML. v1 ships PDF.
5. Do we need per-desk business hours for SLA in v1, or is 24/7 acceptable for the beta?

## Appendix A — Design partners

| Company | Segment | Current setup | Primary ask | Contact |
|---|---|---|---|---|
| Northwind Robotics | Industrial hardware, Enterprise | Group inbox, 14 agents, ~6,000 conversations/month | Ticket references and subject threading for Outlook mobile and ServiceNow bridge; macros that grant beta access; crash-dump links from `files.northwind.lan` | Dana Whitfield, Head of Support |
| Kestrel Games | Game studio, Business | Group inbox, 6 agents, spikes on patch days | Customer history portal; handling 900 solved emails after a patch without slowing the site | Luis Ortega, Community Lead |
| Tallis Software | B2B SaaS, Enterprise | Group inbox + assign, 9 agents | Agents replying from Outlook with status changes; transcript on solve for customer audit files | Ren Takahashi, Support Ops |
| Fernhill University IT | Higher-ed IT service desk, Enterprise | Two group inboxes (staff / students) | Agents who never open the browser; files on `share.it.fernhill.ac.uk`; colleagues looped in by CC | Margaret Doyle, Service Desk Manager |

Call notes (19 Nov 2026), paraphrased:
- Northwind: "If a customer's reply doesn't land on the right ticket, the agent who picks it up has no context. Subject numbers are how every other tool does it."
- Kestrel: "Patch day is when everyone checks their ticket at once. Last time our Freshdesk portal fell over."
- Tallis: "My leads approve from their phones. `#status solved` from Outlook is the whole feature for them."
- Fernhill: "Half our agents are student workers on a rota. The macro library has to survive them leaving."
</prd>
