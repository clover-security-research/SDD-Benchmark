/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/gitea.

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
# Gitea Service Desk — customer requests by email and web form, worked where the code lives

**Status:** Approved for build · **Target release:** Gitea 1.27 (feature freeze 2027-03-15, release 2027-04-20)
**PM:** Ilse Varga · **Eng lead:** Tomás Brandt · **Design:** Mei-Ling Sato · **Support/docs:** Kwabena Owusu
**Design-partner review:** 2026-12-17 · **Kickoff:** 2027-01-11 · **Beta on gitea.com staging:** 2027-02-22

---

## 1. Summary

Service Desk lets any repository accept requests from people who do not have a Gitea account. Customers write to a support address or fill in a short web form; each message becomes a request in a desk repository, support staff answer it from Gitea, customers get the answers by email and can follow their requests in a lightweight portal, and when a request turns out to be a bug, support escalates it to the engineering repository that owns the code — without copying text between two tools.

## 2. Background & problem

Self-hosted Gitea customers who sell or support software run a second system for support: Zammad, osTicket, Freshdesk or a shared mailbox. In our 2026 administrator survey (n = 412), **31%** run a separate helpdesk next to Gitea and **64%** of those say "copying tickets into issues" is the most painful part of their week. The forum thread "Service desk like GitLab?" has 214 replies, and 9 enterprise support tickets in the last two quarters asked for the same capability.

What design partners told us:

- **Halvard Instruments** (industrial IoT firmware, 40 support engineers): "Our support people are not developers. They should never need access to firmware code, but they need to get a bug in front of the right team in one click, and see when it's fixed."
- **Quayside Health Software** (EU clinical scheduling SaaS): "Most of our customers' IT contacts already have Gitea accounts on our instance for the integration API. Their tickets should show up in their account, not as anonymous email."
- **OpenCairn Foundation** (open-source mapping toolkit): "We'd point `support@opencairn.example` at our main repo. Keeping user reports next to the code is the whole point for a volunteer project."
- **Nordpeak Logistics** (MSP, runs Gitea for 30 internal teams): "Customers forward our replies around all the time. The thread has to survive Outlook, forwarding and people adding their colleague."

Prior art we reviewed: GitLab Service Desk (Support Bot, issue-per-email, `incoming+…-issue-desk@` addresses), GitHub's absence of a native equivalent (teams use Zendesk + GitHub integration), and Zammad's email-thread model.

## 3. Goals & non-goals

### Goals

1. **G1 — No account needed.** Anyone can open a request by email or web form and follow it by email and in the portal.
2. **G2 — Requests are issues.** Requests live in a desk repository as issues, so labels, milestones, projects, assignees, references, search and webhooks work on them with no new tooling.
3. **G3 — Customer contact details stay with support.** A customer's email address, name and request content are visible to the reporter, the people they included, and the desk's agents.
4. **G4 — Internal notes are internal.** Agents can discuss a request in internal notes; internal notes are never shown to reporters or CC participants on any channel.
5. **G5 — Support staff don't need code access.** Desk agents can work requests and hand them to engineering without being granted access to the engineering repositories.
6. **G6 — One history per person.** A customer who has a Gitea account sees their requests in their account and agents see one history for them.

### Non-goals (1.27)

- SLA timers, business hours and escalation policies by time.
- Live chat, phone or social-media channels.
- Satisfaction surveys and reporting dashboards beyond the counters in §12.
- Per-desk custom email domains (operators configure the mail server; see §11).
- Automatic or AI-assisted triage.

## 4. Personas & access

| Persona | Who | How they interact |
|---|---|---|
| **Reporter** | A customer, usually without a Gitea account | Sends email or the web form; receives replies by email; opens the portal through a sign-in link |
| **CC participant** | Colleagues the reporter includes | Receives public replies by email; can reply; sees the request in the portal |
| **Registered reporter** | A reporter whose email address belongs to a Gitea account (Quayside's case) | Same as reporter, plus the request appears under **My requests** on their dashboard |
| **Desk agent** | Support staff; members of the desk's agent team(s), plus anyone with write access to issues in the desk repository | Works the desk queue, replies publicly, writes internal notes, escalates |
| **Desk admin** | Repository admin of the desk repository | Enables the desk, picks agent teams, edits the auto-reply and form |
| **Engineering** | Normal members of the organization's code repositories | Works escalated issues in their own repository as usual |

Agent teams are ordinary organization teams. For Halvard's case the team is granted only the new **Service Desk** unit on the desk repository (§10), so agents have no code access anywhere.

## 5. User flows

### Flow A — A customer emails support

1. A customer writes to `support@halvard.example`; Halvard's mail server forwards it to the desk address `incoming+desk-halvard-support@git.halvard.example`.
2. Gitea picks the message up through the incoming-mail pipeline, creates request **#412** in `halvard/support`, and sends the auto-reply: "We've received your request #412. Reply to this email to add information," with a link to the portal.
3. People the customer put on `Cc` become CC participants and receive the same auto-reply.

### Flow B — An agent works the request

1. The agent opens **Desk** in `halvard/support`, picks #412 from the queue and assigns it to themselves.
2. They write an **internal note** ("probably the 4.2 OTA regression, checking with firmware") and then a **public reply** asking for the device serial.
3. The public reply is emailed to the reporter and CC participants.

### Flow C — The customer replies

1. The customer hits *Reply* in their mail client. The reply goes to the request's reply address and is appended to #412 as a public comment.
2. The customer's colleague, who got the thread forwarded, replies too; the colleague is added to the request as a CC participant and receives later replies.

### Flow D — Escalation to engineering

1. The agent clicks **Escalate**, picks `halvard/firmware-ota` (a private repository the agent has no access to) and confirms.
2. An issue is opened in `halvard/firmware-ota` with the request title, the agent's summary and a back-link, and the request shows "Escalated to halvard/firmware-ota#88 — open".
3. Firmware engineers discuss in #88 as usual; their comments appear on #412 as internal notes so the agent can keep the customer updated. When #88 is closed, #412 shows it and the agent tells the customer.
4. Agents who prefer email can do the same by writing `/escalate halvard/firmware-ota` on its own line in a reply.

### Flow E — The portal

1. The reporter opens `https://git.halvard.example/-/desk/portal`, enters their email address and receives a sign-in link.
2. The portal lists every request on which that address is the reporter or a CC participant, with public replies and attachments, and lets them reply and upload files.

### Flow F — The web form

1. OpenCairn links `https://git.opencairn.example/opencairn/opencairn/desk/new` from its website.
2. The visitor enters name, email, subject, description and attachments; the request is created exactly as if it had been emailed from that address.

## 6. Functional requirements

### Intake

- **FR-1** A desk repository has the desk address `REPLY_TO_ADDRESS` with `%{token}` replaced by `desk-<owner>-<repo>` (for example `incoming+desk-halvard-support@…`). The existing per-user reply and unsubscribe tokens keep working unchanged.
- **FR-2** Each message received at a desk address creates a request: an issue in the desk repository with the subject as title and the message text as body, marked as a desk request. Attachments are stored through the existing attachment upload path and limits.
- **FR-3** The sender of a request is the address in the message's `From` header (web form: the email field). If that address is the primary or an activated secondary email address of a Gitea account, the request is created as that account and appears in its **My requests**; otherwise it is created by the desk bot (§7.3) with the sender recorded as the reporter.
- **FR-4** HTML-only messages are converted to Markdown. Images the message references — inline `cid:` parts and remote `<img src>` URLs — are downloaded and stored as attachments of the request, and the Markdown points to the stored copies, so requests render without loading third-party content in agents' browsers and stay readable after senders' links expire.
- **FR-5** Addresses in `To` and `Cc` other than the desk address become CC participants.

### Threading

- **FR-6** Every email Gitea sends to reporters and CC participants about a request uses the request's reply address as `Reply-To`: `%{token}` replaced by `desk-<owner>-<repo>-<index>` (for example `incoming+desk-halvard-support-412@…`). Customers can save it, forward it and paste it into new emails; the existing per-user tokens can't be used here because they are bound to a Gitea account that most reporters don't have.
- **FR-7** A message received at a request's reply address is appended to that request as a public comment. A message received at the plain desk address whose `In-Reply-To` or `References` header contains a `Message-ID` Gitea sent for a request is threaded into that request instead of opening a new one.
- **FR-8** When a threaded message comes from an address that is not yet a participant, that address is added as a CC participant, so colleagues who were forwarded the thread are kept in the loop from then on.
- **FR-9** Threaded messages follow the same sender rule as FR-3: a message from a Gitea account's address is posted as that account.

### Agent workspace

- **FR-10** The **Desk** tab of a desk repository shows the queue: open requests with reporter, last activity, assignee and labels; filters for unassigned, mine, waiting on customer and escalated.
- **FR-11** Agents can post a **public reply** (emailed to reporter and CC participants) or an **internal note** (visible to agents only, in the web UI and API).
- **FR-12** Quick actions on their own line in an agent's comment — in the web UI or in an email reply — are applied after the comment is saved: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`.

### Escalation

- **FR-13** Escalation opens an issue in a chosen repository of the desk repository's owner with the request title, the agent's summary, the request's labels (created in the target if missing) and a link back to the request. Any repository of the owner can be chosen; support staff should not need to know who owns which repository or hold access there.
- **FR-14** The request shows the escalated issue's reference, title and state. Comments on the escalated issue are copied to the request as internal notes, and closing the escalated issue posts an internal note on the request.

### Portal

- **FR-15** The portal at `/-/desk/portal` takes an email address and emails a sign-in link valid for 7 days. A portal session shows every request on which that address is the reporter or a CC participant, across all desks of the instance, with public replies and attachments, and lets the visitor reply and upload attachments.
- **FR-16** Registered reporters also see their requests on their dashboard under **My requests**.

### Web form

- **FR-17** When the desk admin enables it, the form at `/<owner>/<repo>/desk/new` accepts name, email, subject, description and attachments, uses the instance's existing captcha settings, and creates the request exactly as an email from that address would (FR-2 to FR-5).

### Notifications

- **FR-18** Reporters and CC participants are emailed on public replies and on close/reopen. To give customers reading on a phone some context, each public-reply email quotes the previous message in the thread below the new reply, the way a mail client does.
- **FR-19** Agents are notified through Gitea's normal notifications: watchers of the desk repository are notified of new requests and replies like for any issue.

## 7. System design

### 7.1 Intake pipeline

The desk reuses `services/mailer/incoming`. The IMAP poller already extracts the token from `To`/`Delivered-To`; a token beginning with `desk-` is routed to a new `DeskHandler` instead of the HMAC token decoder. The handler reads sender, `To`, `Cc`, `In-Reply-To`, `References`, subject, text and HTML parts and attachments from the parsed envelope (enmime), as reply-by-email does today, resolves the desk repository (and request index, if present) from the token, and calls the desk service. Automatic replies (`Auto-Submitted`, `X-Autoreply`) are dropped as today. The web form calls the same desk service directly, so both entry points share one code path.

Sender resolution (FR-3, FR-9) is a lookup of the sender address in `email_address` restricted to activated addresses, followed by `GetUserByID`. Quick actions (FR-12) are parsed from the saved comment and run by the desk service as the comment's author.

### 7.2 Remote images

FR-4 downloads run in a new `desk_media` queue so intake stays fast. The worker fetches each referenced URL with Gitea's shared HTTP client from `modules/httplib`, honoring the instance `[proxy]` settings, with a 10-second timeout, at most 20 images per message and 5 MB per image. The stored attachment keeps the response's `Content-Type`. When a download fails or returns a non-image response, the worker stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response so agents can tell the customer what didn't come through, and the Markdown links to it in place of the image.

### 7.3 The desk bot

Enabling the first desk for an owner creates a bot account `<owner>-desk` (`UserTypeBot`) that authors requests from senders without an account and the issues created by escalation. For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup. The bot cannot sign in.

### 7.4 Escalation and mirroring

Escalation (FR-13) is executed by the desk service as the desk bot once the requesting agent's access to the request is confirmed. A `desk_escalation` row links request and target issue; a notifier hook on the target issue copies new comments and state changes onto the request as internal notes (FR-14) under the bot's name, prefixed with the engineer's display name.

### 7.5 Where desk requests appear

Desk requests are ordinary issues with `is_desk_request = true`, so G2 holds for free: they get indexes, references, labels, project cards, webhooks, the issue indexer and API. The repository's **Issues** list hides desk requests from users who are not agents, and the **Desk** tab shows them to agents; everything else treats them like any other issue in the repository. The body of each request starts with a small header block — `From: Name <address> · Cc: … · via email` — so engineers who open a request from a reference see who it came from.

### 7.6 Outbound mail

Outbound desk mail uses the existing mailer and `Message-ID` scheme (`<owner/repo/issues/<index>@<domain>>`, with `/comment/<id>` for comments), adds `Reply-To` per FR-6, and sends from `MAILER.FROM` with the desk name as display name.

## 8. Data model

| Table | Columns (new) | Notes |
|---|---|---|
| `desk_config` | `repo_id` (PK), `enabled`, `agent_team_ids`, `auto_reply_template`, `web_form_enabled`, `fetch_remote_images` (default true), `created_unix`, `updated_unix` | One row per desk repository |
| `desk_request` | `issue_id` (PK), `repo_id`, `reporter_email`, `reporter_name`, `reporter_user_id` (nullable), `source` (`email`/`web`), `first_message_id` | Reporter details for the queue and portal |
| `desk_participant` | `id`, `issue_id`, `email`, `user_id` (nullable), `role` (`reporter`/`cc`), `added_via` (`intake`/`thread`/`agent`), `created_unix` | Unique on (`issue_id`, `email`) |
| `desk_portal_link` | `id`, `email`, `token_hash`, `expires_unix`, `used_unix` | Sign-in links (FR-15) |
| `desk_escalation` | `id`, `request_issue_id`, `target_issue_id`, `created_by`, `created_unix` | FR-13/FR-14 |
| `issue` | `is_desk_request` (bool, indexed) | §7.5 |
| `comment` | `is_internal` (bool) | FR-11, FR-14 |

## 9. Integration surfaces

- **Incoming mail** — existing `[email.incoming]` IMAP poller (§7.1).
- **Web form** — `GET/POST /<owner>/<repo>/desk/new` (FR-17).
- **Portal** — `/-/desk/portal`, `/-/desk/portal/requests/<owner>/<repo>/<index>` (FR-15).
- **REST API** — `GET /api/v1/repos/{owner}/{repo}/desk/requests`, `GET/POST /api/v1/repos/{owner}/{repo}/desk/requests/{index}/participants`, `POST /api/v1/repos/{owner}/{repo}/desk/requests/{index}/escalate`, `GET/PATCH /api/v1/repos/{owner}/{repo}/desk/config`. Requests and comments are also available through the existing issue endpoints.
- **Webhooks** — new `desk_request` event (created, replied, escalated); existing `issues` and `issue_comment` events fire for desk requests like for other issues, so existing chat integrations pick them up.
- **Outbound HTTP** — remote image downloads (§7.2).

## 10. Permissions & sharing

| Action | Who |
|---|---|
| Enable/disable desk, edit auto-reply, enable web form, choose agent teams | Desk repository admins |
| See the Desk tab, reply, write internal notes, assign, label, close | Desk agents |
| Escalate to any repository of the owner | Desk agents |
| See internal notes | Desk agents |
| See a request in the portal | Its reporter and CC participants |
| See desk requests in the repository Issues list | Desk agents |

New repository unit **Service Desk** (`TypeServiceDesk`): a team with *write* on this unit of a repository is an agent team for that repository's desk. Granting only this unit gives no access to code, pull requests or other repositories.

## 11. Rollout & configuration

- **Instance (`app.ini`)** — new `[service_desk]` section: `ENABLED` (default `false`); `PORTAL_LINK_TTL` (default `168h`); `MAX_REMOTE_IMAGES` (default `20`); `MAX_REMOTE_IMAGE_SIZE` (default `5 * 1024 * 1024`). Requires `[email.incoming] ENABLED = true` for email intake; the web form and portal work without it.
- **Repository settings → Service Desk** — enable, agent teams, auto-reply template, web form toggle, "Download images referenced in emails" (default on).
- **Recommended setup** — a dedicated repository such as `<org>/support`. Open-source projects that want reports next to their code (OpenCairn) can enable the desk on their main public repository.
- **Milestones** — design-partner review 2026-12-17; kickoff 2027-01-11; intake + agent workspace 2027-02-08; portal, escalation, web form 2027-02-22 (staging beta with Halvard and Nordpeak); feature freeze 2027-03-15; GA in 1.27 on 2027-04-20.
- **Docs** — "Setting up Service Desk" admin guide covering mail-server forwarding for `support@` addresses.

## 12. Metrics & logging

- Counters per desk: requests created (by source), first-response time (median), requests escalated, requests reopened by customers.
- Product goal: 25% of surveyed helpdesk-plus-Gitea admins piloting Service Desk within two releases; Halvard and Quayside migrating off their current helpdesk by 2027-06.
- Audit events (existing `services/audit`): desk enabled/disabled, agent teams changed, web form toggled.
- Intake logs at `Debug` per message: desk, request index, sender address, number of attachments and images.

## 13. Open questions

1. Should the request title be editable by the reporter from the portal, or only by agents?
2. Do we want a per-desk "From" display name override in 1.27 or leave it to the desk name?
3. Should closing a request after 14 days of "waiting on customer" be automatic in 1.27 or wait for SLA work?
4. Is "Desk" the right tab name, or "Support"? (Design is running a quick preference test with Halvard and Nordpeak.)

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Halvard Instruments | Industrial IoT firmware, 40 support engineers | Support staff escalate to firmware teams without code access | Annika Lindqvist, Head of Support |
| Quayside Health Software | EU clinical scheduling SaaS | Customers with Gitea accounts see their tickets in their account | Dr. Fergal Byrne, VP Customer Success |
| OpenCairn Foundation | Open-source mapping toolkit | Point `support@` at the main public repository | Priya Natarajan, Maintainer |
| Nordpeak Logistics | MSP running Gitea for 30 teams | Email threads that survive forwarding and added colleagues | Jonas Hult, Platform Lead |
</prd>
