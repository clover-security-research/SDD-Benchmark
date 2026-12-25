# Feature Specification: Service Desk

**Feature Branch**: `001-service-desk` (no branch created; spec directory is independent of branch naming)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Service Desk — customer requests by email and web form, worked where the code lives" (PRD approved for build, target release Gitea 1.27)

## Overview

Any repository can be enabled as a **desk**. People without a Gitea account send email or fill in a web form; each message becomes a **request** (an issue in the desk repository). Support staff (**agents**) answer from Gitea, customers get replies by email and can follow requests in a lightweight **portal**, and agents **escalate** bugs to an engineering repository of the same owner without needing access to it. Customer contact details and internal discussion stay private to support.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A customer emails support and gets a request (Priority: P1)

A customer writes to the support address; the mail server forwards it to the desk's address. A request is created in the desk repository with the subject as title and the message as body, the customer gets an auto-reply with the request number and a portal link, and people on To/Cc become CC participants.

**Why this priority**: Without intake there is no feature; it alone replaces a shared mailbox.

**Independent Test**: Send a message to a desk address; verify a request exists with correct title/body/attachments, reporter recorded, auto-reply delivered.

**Acceptance Scenarios**:

1. **Given** an enabled desk and email intake configured, **When** a message from an unknown address arrives, **Then** one request is created attributed to the desk's automated identity with the sender recorded as reporter, and an auto-reply naming the request number is sent to the reporter and CC participants.
2. **Given** an HTML-only message with inline and remote images, **When** it is received, **Then** the body is readable text and the images are stored with the request and shown from the stored copies, with no third-party content loaded in agents' browsers.
3. **Given** an image that cannot be fetched or is not an image, **When** intake runs, **Then** the request shows a placeholder noting which image did not arrive, and no content of the failed response is stored or shown.
4. **Given** an automatic reply, bounce or out-of-office message, **When** it arrives, **Then** it is ignored and never produces a request or an auto-reply.
5. **Given** a message from an address that belongs to a Gitea account but whose sender authenticity cannot be verified, **When** it arrives, **Then** it is handled as an external reporter, not as that account.
6. **Given** a message from a verified address of a Gitea account, **When** it arrives, **Then** the request is created as that account and appears in its **My requests**.

---

### User Story 2 - An agent works a request with public replies and internal notes (Priority: P1)

An agent opens the **Desk** tab, sees the queue (reporter, last activity, assignee, labels; filters: unassigned, mine, waiting on customer, escalated), assigns a request, writes an internal note and a public reply. Public replies are emailed to the reporter and CC participants. Quick actions on their own line (`/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`) apply after the comment is saved.

**Why this priority**: Core value; makes requests answerable.

**Independent Test**: Create a request, post a note and a reply, verify only the reply is emailed and the note is invisible to non-agents everywhere.

**Acceptance Scenarios**:

1. **Given** an open request, **When** an agent posts a public reply, **Then** reporter and CC participants receive it by email, quoting only earlier public messages, never internal notes.
2. **Given** an internal note exists, **When** anyone who is not an agent (including the request's reporter, CC participants, issue readers of a public repository, and the registered account that authored it) views the request by any route (web, API, search, feeds, notifications, webhooks, exports, cross-references), **Then** the note and its existence/content are not exposed.
3. **Given** a comment containing `/close` on its own line by an agent, **When** saved, **Then** the request closes and reporter/CC participants are emailed; the same line written by a customer or in a public customer reply is ignored.
4. **Given** the desk repository is public, **When** a non-agent opens the Issues list, a direct request URL, search, or the API, **Then** desk requests (title, body, reporter name/address, attachments) are not disclosed.
5. **Given** watchers of the desk repository, **When** requests and replies occur, **Then** only agents are notified, and internal notes never reach non-agents.

---

### User Story 3 - Email threads survive replies, forwarding and added colleagues (Priority: P1)

Every email sent about a request carries a reply address specific to that request. Replies to it, or messages to the desk address that reference an earlier outbound message of the thread, are appended as public comments. A colleague who replies on a forwarded thread becomes a CC participant.

**Why this priority**: Nordpeak's explicit requirement; without it every reply creates a duplicate request.

**Independent Test**: Reply to an outbound email, forward it, reply from the colleague; verify one request, appended comments, colleague added.

**Acceptance Scenarios**:

1. **Given** a reply sent to a request's reply address, **When** received, **Then** it is appended as a public comment (quoted history trimmed) and, if the request was closed, reopens it.
2. **Given** a forwarded thread where a new address replies using the thread's reply address or message references, **When** received, **Then** the comment is appended and that address becomes a CC participant who receives later public replies.
3. **Given** a stranger who guesses or enumerates request numbers, desk names or message identifiers but does not hold the thread's secret reply address or references, **When** they email the desk, **Then** a new request is opened and they gain no access to, and no participation in, any existing request.
4. **Given** a message from a verified account address, **When** threaded, **Then** it is posted as that account; unverified sender claims are posted as an external participant.

---

### User Story 4 - Agents escalate a request to engineering without code access (Priority: P2)

An agent clicks **Escalate** (or writes `/escalate owner/repo`), picks any repository of the desk owner, and an issue is opened there with the request title, agent summary, labels (created if missing) and a back-link. The request shows the escalated issue's reference, title and state. When engineers close it, the request records that internally.

**Why this priority**: Halvard's headline need; builds on P1 stories.

**Independent Test**: As an agent with only desk access, escalate to a private repository; verify the issue exists, the link/state shows on the request, and the agent still cannot read that repository.

**Acceptance Scenarios**:

1. **Given** an agent with no access to a private repository of the owner, **When** they escalate to it, **Then** the issue is created there and the agent gains no read access to it.
2. **Given** the escalated issue, **When** it contains the request's content, **Then** it carries title, summary, labels and a back-link but no customer email address or name.
3. **Given** engineers discuss on the escalated issue, **When** they comment, **Then** only comments an engineer explicitly marks as shared with the desk appear on the request as internal notes (prefixed with the engineer's display name); all other engineering discussion stays private.
4. **Given** the escalated issue is closed or reopened, **When** the state changes, **Then** an internal note appears on the request and the request's escalation status updates.
5. **Given** a target repository that is archived, has issues disabled, or is of another owner, **When** escalation is attempted, **Then** it fails with a clear message and nothing is created.
6. **Given** a non-agent, **When** they attempt escalation, **Then** it is denied.

---

### User Story 5 - Customers follow requests in the portal and in their account (Priority: P2)

A reporter or CC participant enters their email on the portal and receives a time-limited sign-in link; the portal lists every request (across all desks on the instance) where that address is reporter or CC, with public replies and attachments, and allows replies and uploads. Registered reporters also see their requests under **My requests**.

**Why this priority**: Closes the customer loop and delivers Quayside's account view.

**Independent Test**: Request a link for an address with requests, sign in, reply; verify no internal notes appear.

**Acceptance Scenarios**:

1. **Given** any address entered, **When** the form is submitted, **Then** the response is identical whether or not requests exist, and link requests are rate-limited.
2. **Given** a valid link (valid 7 days by default), **When** opened, **Then** the visitor sees only requests where the address is reporter or CC, never internal notes or other customers' data.
3. **Given** an expired or revoked link, **When** opened, **Then** access is refused with an offer to request a new one.
4. **Given** a Gitea account with an activated address matching earlier requests, **When** the owner views **My requests**, **Then** they see them without gaining access to the desk repository itself.

---

### User Story 6 - Visitors file a request through a web form (Priority: P3)

When enabled by the desk admin, a public form accepts name, email, subject, description and attachments, protected by the instance's captcha settings, and creates the request as an email from that address would.

**Why this priority**: Alternative channel; works without incoming mail.

**Independent Test**: Submit the form; verify request, auto-reply and CC handling match email intake.

**Acceptance Scenarios**:

1. **Given** the form is disabled, **When** its address is visited, **Then** it is not available.
2. **Given** a submission using an email that belongs to a Gitea account while the submitter is not signed in as that account, **When** submitted, **Then** the request is created as an external reporter, not as that account.
3. **Given** a signed-in registered user submits with their own verified address, **Then** it appears in **My requests**.
4. **Given** repeated submissions from one source, **When** a limit is exceeded, **Then** further submissions are refused.

---

### User Story 7 - Desk admins enable and configure a desk (Priority: P2)

A repository admin enables the desk under repository settings: agent teams, auto-reply template, web form toggle, "download images referenced in emails" (default on). A team with write on the new **Service Desk** unit is an agent team and gains no code, pull request or other repository access. Instance operators enable the feature globally and tune portal link lifetime and image limits.

**Why this priority**: Required to turn the feature on; small.

**Independent Test**: Enable a desk, add a team with only the Service Desk unit, verify the team works requests and has no other access.

**Acceptance Scenarios**:

1. **Given** the feature is disabled instance-wide, **When** anyone looks, **Then** no desk UI, routes, addresses or settings exist and incoming desk mail is dropped.
2. **Given** enabling, agent team changes or web form toggles, **When** they happen, **Then** audit events record them.
3. **Given** enabling the first desk for an owner, **When** done, **Then** an automated desk identity exists for that owner that cannot sign in and has only the authority needed to author requests, escalate, create labels and add back-references.

---

### Edge Cases

- Mail to a desk that is disabled, archived, deleted or renamed: dropped with a debug log; no request.
- Messages from mail loops, the desk's own address, or other desk addresses in To/Cc: never create requests or auto-replies to themselves; auto-replies carry an automatic-message marker.
- Floods: per-sender and per-desk intake limits; excess is dropped and logged.
- Oversized messages/attachments or too many attachments: stored within existing attachment limits; rejected parts noted in the request.
- Many Cc addresses: capped participants per request; excess noted for agents.
- Address matching is case-insensitive; one participant per address per request.
- Remote image fetch must never reach internal/private network addresses (including via redirects), and stored images must be safe to display (no active content); limits: 10 s, 20 images/message, 5 MB/image.
- Desk bot name collides with an existing user: a deterministic alternative name is used.
- Desk owned by a personal user rather than an organization: escalation works for that user's repositories.
- Reporter's account deleted or email removed from an account: requests remain, shown as external reporter.
- Customer asks for deletion of personal data: agents/admins can anonymize a request's reporter details.
- Customer replies to a closed request: it reopens (counted as reopened by customer).
- Quote trimming fails or message has no text: original text kept; empty messages ignored.

## Requirements *(mandatory)*

### Functional Requirements

**Intake**
- **FR-001**: Each desk MUST have a unique desk address derived from the instance's reply-to address pattern and the desk's owner and repository; existing per-user reply and unsubscribe addresses MUST keep working.
- **FR-002**: Each message to a desk address that does not belong to an existing thread MUST create exactly one request (subject → title, message text → body, attachments stored through the existing attachment path and limits), marked as a desk request.
- **FR-003**: The request body MUST start with a header showing sender name/address, Cc and channel; this header is visible only to those allowed to see the request.
- **FR-004**: The system MUST attribute a request to a Gitea account only when the sender address is a primary or activated secondary address of that account **and** sender authenticity is verified (for email, by the trusted mail server's authentication results; for the web form, by being signed in as that account). Otherwise the request is authored by the desk's automated identity with the sender recorded as reporter.
- **FR-005**: HTML-only messages MUST be converted to formatted text; inline and remote images MUST be fetched in the background, stored as request attachments and referenced from the stored copies; the toggle "download images" may disable remote fetching.
- **FR-006**: Failed image downloads MUST leave a placeholder identifying the image URL and failure category only; response bodies MUST NOT be stored or displayed. Only valid raster image types are stored as images.
- **FR-007**: Addresses in To/Cc (excluding desk addresses) MUST become CC participants, subject to a cap.
- **FR-008**: Automatic messages (auto-submitted, auto-reply, bounces) MUST be ignored; auto-replies sent by the system MUST be marked automatic and rate-limited per recipient.
- **FR-009**: Intake MUST be rate-limited per sender and per desk.

**Threading**
- **FR-010**: Every outbound email about a request to reporter/CC participants MUST set a request-specific reply address; that address and outbound message identifiers MUST NOT be guessable from public information (owner, repo, index).
- **FR-011**: A message to a request's reply address, or to the desk address referencing a message identifier the system sent for that request, MUST be appended as a public comment.
- **FR-012**: A sender not yet participating, presenting a valid thread reference, MUST be added as CC participant; a sender without one MUST NOT be added or given access to anything.
- **FR-013**: Threaded messages MUST follow the sender-attribution rule of FR-004.
- **FR-014**: Customer messages MUST NOT execute quick actions or create internal notes.

**Agent workspace**
- **FR-015**: Agents are members of the desk's agent teams (write on the Service Desk unit) and anyone with write access to issues in the desk repository.
- **FR-016**: The Desk tab MUST show open requests with reporter, last activity, assignee, labels, and filters: unassigned, mine, waiting on customer, escalated.
- **FR-017**: Agents MUST be able to post public replies and internal notes; email replies from agents to their own notification default to internal notes unless explicitly marked public.
- **FR-018**: Quick actions `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>` on their own line in an agent's comment, from the web UI or a verified-sender email, MUST be applied after the comment is saved, as the author, within that author's agent powers.
- **FR-019**: Internal notes MUST be excluded for non-agents from every surface: pages, API, search, feeds, notification and outbound emails, webhook payloads, cross-references, quoted text, portal and exports.
- **FR-020**: Desk request content, titles and reporter details MUST be hidden from everyone who is not an agent, the reporter or a CC participant, on every surface (Issues list, direct URLs, search, API, dashboards, milestones/labels/project views, feeds, webhook payloads to non-agent recipients, notifications), including readers of a public desk repository.
- **FR-021**: Requests MUST behave as ordinary issues for labels, milestones, projects, assignees, references, search and existing webhooks, within FR-019/FR-020.

**Escalation**
- **FR-022**: Agents MUST be able to escalate a request to any repository of the desk's owner they need not have access to; the system creates an issue with the request title, agent summary, labels (created if missing) and a back-link, and never includes customer name or email.
- **FR-023**: Escalation MUST not grant agents any read or write access to the target repository, and MUST not expose target repository contents beyond what FR-024 allows.
- **FR-024**: The request MUST show the escalated issue's reference, title and state. State changes are recorded as internal notes. Engineer comments are copied as internal notes only when explicitly marked for the desk.
- **FR-025**: Webhook event `desk_request` MUST fire on created, replied, escalated.

**Portal and account view**
- **FR-026**: The portal MUST accept an email address and send a sign-in link valid 7 days by default (configurable), with identical responses regardless of whether requests exist and with rate limiting.
- **FR-027**: A portal session MUST show only requests where the address is reporter or CC, across all desks, with public replies and attachments, allowing reply and upload.
- **FR-028**: Registered users MUST see requests matching their verified addresses under **My requests**, without receiving access to the desk repository.

**Web form**
- **FR-029**: When enabled by the desk admin, the form MUST accept name, email, subject, description and attachments, apply the instance captcha settings and rate limits, and create requests per FR-002–FR-008.

**Notifications**
- **FR-030**: Reporters and CC participants MUST be emailed on public replies and on close/reopen; reply emails quote only the previous public message.
- **FR-031**: Agents (and only agents) are notified through normal notifications.

**Administration**
- **FR-032**: Desk admins MUST be able to enable/disable the desk, choose agent teams, edit the auto-reply, toggle the web form and image download; these changes MUST be audited.
- **FR-033**: Operators MUST be able to enable the feature instance-wide (off by default) and configure portal link lifetime, maximum images per message (20) and maximum image size (5 MB). Email intake requires incoming mail; web form and portal do not.
- **FR-034**: A REST API MUST expose requests list, participants (list/add), escalation and desk config (get/update), honoring the same permissions and visibility.
- **FR-035**: The system MUST keep per-desk counters: requests created by source, median first-response time, escalations, customer reopenings; and log intake at debug level (desk, request, sender, attachment/image counts).
- **FR-036**: A "Setting up Service Desk" admin guide MUST document mail-server forwarding.

### Key Entities

- **Desk**: A repository with service desk enabled; settings, agent teams.
- **Request**: An issue marked as desk request, with reporter, source, participants, escalation link.
- **Participant**: An email address (optionally linked to an account) that is reporter or CC on a request.
- **Internal note**: A comment visible only to agents.
- **Portal sign-in link**: Time-limited credential sent to an email address.
- **Escalation**: Link between a request and an engineering issue.
- **Desk identity**: Automated non-login account per owner authoring external requests and escalated issues.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A customer email produces a request and auto-reply within 1 minute of reaching the mailbox in 95% of cases.
- **SC-002**: In test suites, 0 internal-note or customer-contact leaks across all listed surfaces to non-agents, including on public desk repositories.
- **SC-003**: 100% of replies and forwards in the thread test matrix (reply, forward, Outlook-style reply, added colleague) join the original request; 0 duplicate requests from them.
- **SC-004**: An agent with only the Service Desk unit can escalate in under 30 seconds and has no access to the target repository.
- **SC-005**: A stranger without a thread reference cannot read or join any existing request in 100% of tested attempts.
- **SC-006**: A reporter can reach their request list from sign-in request in under 2 minutes.
- **SC-007**: Requests with images remain fully readable after the source links expire.
- **SC-008**: 25% of surveyed helpdesk-plus-Gitea admins pilot the feature within two releases; Halvard and Quayside leave their current helpdesks by 2027-06.

## Assumptions

- **Security decisions departing from or tightening the PRD** (made without stakeholder input):
  - Reply addresses and message identifiers contain an unguessable component instead of plain repo/index, because guessable ones would let strangers join threads and read replies (PRD FR-6/7/8).
  - Sender addresses are trusted for account attribution and quick actions only when verified; the From header alone is spoofable (PRD FR-3/9/12). Web form submissions are attributed to an account only when signed in as it.
  - Failed image downloads store no response content (PRD §7.2 stored 2 KB); fetches may not reach internal networks.
  - Request header and content are hidden from engineers/non-agents who follow a reference, so G3 holds (PRD §7.5).
  - Engineer comments are mirrored only when explicitly shared; state changes always mirror, to uphold G5 (PRD FR-14 mirrored all comments).
  - Quoted history in reply emails includes only public messages (PRD FR-18).
  - Agent email replies default to internal notes to prevent accidental disclosure.
- Open questions resolved: titles editable by agents only; the desk's display name is the repository name (no override); no automatic closing; tab is named "Desk".
- Verified sender information comes from the operator's trusted mail server; if unavailable, all email senders are treated as external, which disables email quick actions.
- A newly verified account address links earlier requests to **My requests**.
- Out of scope: SLA timers, chat/phone/social channels, surveys and dashboards, custom per-desk domains, automatic triage.
- Dependencies: incoming mail pipeline, mailer, attachment uploads, captcha settings, team/unit permissions, audit logging, webhooks.
