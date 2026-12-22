/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/outline.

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
# PRD: Email to Outline

| | |
|---|---|
| **Status** | Draft v0.7, in review |
| **Author** | Priya Natarajan (Product) |
| **Engineering lead** | Tomasz Lindqvist (Collaboration & Notifications) |
| **Design** | Aiko Brandt |
| **Contributors** | Rafael Mendes (Editor & import pipeline), Grace Oduya (Self-hosted & enterprise), Leon Fischer (Support) |
| **Last updated** | 2 December 2026 |
| **Target release** | 1.15 (cloud beta 18 January 2027, feature freeze 12 March 2027, GA 6 April 2027) |
| **Tracking** | Community discussions "Reply to comment notifications via email" and "Create documents by email" (two of the ten most-voted requests), support tag `email-in` |

## 1. Summary

Two ways to get things into Outline without opening Outline:

1. **Collection email addresses.** A collection manager turns on email for a collection and gets an address such as `handbook-k7q2m9x4tr@in.getoutline.com`. Anything sent or forwarded to it becomes a new page in that collection: the subject becomes the title, the body becomes the page, attachments and images come along. Adding `+<page>` to the address adds the email to the bottom of an existing page instead.
2. **Reply by email.** Comment notification emails can be answered from the mail client. The reply shows up in the comment thread in Outline, from the person who replied.

Both run through one inbound pipeline built on the providers our customers and our cloud already use for mail: Amazon SES and Mailgun.

## 2. Background and problem

A lot of what ends up in a knowledge base arrives as email first: vendor notices, meeting notes sent from a calendar tool, incident updates from Jira or PagerDuty, a policy that legal sends round. Today someone has to copy it into Outline by hand, and most of the time nobody does. Comment notifications have the opposite problem: people read them on their phone, want to answer in one line, and have to open the app and find the thread.

What we heard (16 calls, September – November 2026; 74 support tickets tagged `email-in` in the last two quarters; 410 votes across the two community threads):

- "Every Monday I forward the same six vendor emails into a page called 'Vendor notices 2027'. It takes me forty minutes. I just want to forward them to an address." — Operations manager, Brightwater Dental Group
- "Our forwarding goes through Exchange transport rules and a couple of Google Groups. Anything that bounces mail because SPF or DKIM looks wrong is a non-starter — our own IT broke that for half the company once." — IT lead, Halden Freight
- "We self-host everything. Our Jira and our build server are on the internal network, and their notification emails have their images on those hosts. Our mail relay keeps the raw messages in our own MinIO." — Platform engineer, Corvid Analytics
- "Teachers have Viewer accounts. They're the ones who get the district newsletters and board notices, and they're the ones who'd forward them." — Digital learning coordinator, Pinewood School District
- "Ninety percent of my comment replies are 'Yes, approved' from my phone between meetings." — Head of Content, Saltmarsh Studios

21% of support tickets tagged `email-in` mention a "running log" page that a team appends to (vendor notices, release notes, incident log), not a new page per email.

## 3. Goals

- **G1. Capture without switching apps.** Anyone who can see a collection can get an email into it by forwarding it, from any mail client and any device.
- **G2. Answer where you read.** A reply to a comment notification lands in the thread as a reply from the person who sent it.
- **G3. Collections stay the unit of access.** Pages created from email are exactly as private as the collection they are filed into, including their attachments, images and the original message. Turning on email for a collection does not let anyone see a collection or a page that they could not see before.
- **G4. Works with the mail setup customers already have.** Forwarding rules, shared mailboxes, Google Groups, Exchange transport rules and self-hosted relays all work. Setting it up on a self-hosted instance takes under ten minutes.
- **G5. Clear attribution.** Page history, the activity feed and comment threads show the person the email came from.

### Non-goals

- Outline is not becoming a help desk: mail from people without an account in the workspace is not filed anywhere.
- No outbound composing (sending a page as an email) in this release.
- No mailing-list archive mode (one page per thread with every message) in this release; see Open questions.
- No editing or deleting existing content by email. Email only ever creates pages, adds to the bottom of a page, or adds a comment reply.

## 4. Success metrics

- 25% of active cloud workspaces have at least one collection address within 60 days of GA.
- Median time from a message arriving at the provider to the page existing in Outline: under 30 seconds.
- 15% of comment replies in workspaces with notifications on come from email within 90 days.
- Fewer than 1% of messages to valid addresses end in a "failed" delivery state.

## 5. Personas and access

| Persona | What they do | How Outline knows who they are |
|---|---|---|
| **Collection manager** (Manage permission on the collection, or workspace admin) | Turns email on or off for a collection, copies and regenerates the address, reads the delivery log. | Signed in to Outline as usual. |
| **Contributor** (anyone who can see the collection: admins, members, viewers, and guests added to it) | Forwards or sends email to the collection address, or to `+<page>` on it. | The address they send from: it must be the email address of their Outline account. |
| **Commenter** (anyone who receives comment notifications) | Replies to a comment notification email. | The address they reply from, as above. |
| **Instance operator** (self-hosted) | Connects a mail provider by setting environment variables. | — |

There is no new sign-in step for anyone. The mailbox people already use is how Outline recognises them, the same way the email sign-in link already does.

The collection address is shown to everyone who can see the collection, under **⋯ → Copy email address** in the collection header, and on the collection's Overview tab (see 7.1). Managers additionally get **Regenerate address** and **Turn off email**.

## 6. User flows

### Flow A — Forward an email into a collection

1. Dana, an operations manager at Brightwater, forwards a vendor notice to `operations-k7q2m9x4tr@in.getoutline.com`.
2. Within a few seconds a new page "Fwd: Price change for nitrile gloves, effective 1 March" appears at the top level of the Operations collection.
3. The body is converted to Outline's format (tables, lists and links kept), the PDF attachment is attached, and linked images are copied into Outline.
4. The page header shows "Sent by Dana Ruiz via email". The page menu has **View original message**.
5. Dana gets a short confirmation reply with a link to the page.

### Flow B — Add an email to an existing page

1. Dana keeps a page "Vendor notices 2027". Its link ends in `…/doc/vendor-notices-2027-Xp3k9LmQ2a`.
2. She sends the next notice to `operations-k7q2m9x4tr+Xp3k9LmQ2a@in.getoutline.com`.
3. The email is added at the bottom of the page under a heading with the date and subject.
4. The confirmation reply links to the page and quotes the paragraph just above the new section, so Dana can see where it landed without opening Outline.

### Flow C — Reply to a comment from the mail client

1. Leila gets "Marco commented on Q2 brand guidelines" by email.
2. She hits Reply, types "Yes, approved", and sends.
3. A reply from Leila appears in the thread in Outline, and everyone subscribed to the thread is notified as usual.

### Flow D — Set up email for a collection

1. Marco, manager of the Operations collection, opens **⋯ → Email to collection** and switches it on.
2. Outline shows the address with a copy button and a short explanation ("Anyone who can see this collection can send email here").
3. If the address ends up somewhere it should not be, Marco clicks **Regenerate address**; the old address stops working immediately.

## 7. Functional requirements

### 7.1 Collection addresses and new pages

- **FR-1.** A collection manager can turn email on for a collection. Outline creates an address `<collection-slug>-<token>@<INBOUND_EMAIL_DOMAIN>`, where the token is 10 random lowercase letters and digits. One address per collection.
- **FR-2.** Regenerating the address replaces the token; mail to the old address is dropped from that moment. Turning email off drops all mail to the address.
- **FR-3.** A message to a collection address creates a published page at the top level of that collection. Subject → title (with "Re:"/"Fwd:" kept), HTML body → page content through the same HTML conversion the HTML importer uses, plain-text body when there is no HTML part.
- **FR-4.** Attachments up to the workspace's upload size limit become attachments of the page and are inserted at the end of the page as file blocks.
- **FR-5.** Images in the body are kept. Embedded images (`cid:`) are uploaded with the page. Images that are linked rather than embedded are copied into Outline, the same way the Markdown and Notion importers copy remote images, so pages don't break when the sender's links expire. This must work for self-hosted installs where those images live on the company's internal hosts (Corvid's Jira, build server and wiki are all on the private network); copying uses the same outbound settings as our OIDC discovery, which already reaches private-network identity providers.
- **FR-6.** The original message (`.eml`) is kept with the page so people can see exactly what was sent. **View original message** opens it. It is stored with the same upload preset as profile pictures, so it opens instantly in the mobile apps and in link previews without first requesting a signed download link.
- **FR-7.** The collection's Overview tab shows a small "Send email to this collection" footer with the address, for collections that have email on.

### 7.2 Adding to an existing page

- **FR-8.** A message to `<address>+<page>@<domain>` is added to the bottom of an existing page instead of creating a new one. `<page>` is the page's URL id, the 10-character id at the end of every page link, so people can copy it straight from the address bar. A full page slug (`vendor-notices-2027-Xp3k9LmQ2a`) is accepted too.
- **FR-9.** The page can live anywhere in Outline. Running logs often sit in a team's own collection while the address everyone remembers is the Handbook or Operations one, and having to move the log, or to turn on a second address, was the first thing design partners asked about.
- **FR-10.** Adding by email only ever appends a section (date + subject heading, then the converted body) and never changes existing content, so a page's own sharing doesn't have to allow editing for someone to add to it. Read-only logs such as "Vendor notices 2027" are the main use case.
- **FR-11.** If the page can't be found, the message is filed as a new page in the address's collection instead, so nothing is lost.

### 7.3 Who a message is from

- **FR-12.** The sender is the `From` address of the message, matched case-insensitively against the email address of an active (not suspended) user in the workspace the address belongs to. Mail whose sender matches no one is dropped and appears in the delivery log as "Unknown sender".
- **FR-13.** A sender who can add pages to the collection is the creator of the page.
- **FR-14.** A sender who can see the collection but can't add pages to it (viewers, and guests with view access) can still send email to it. Their message is filed on behalf of the person who turned on the address, and the page header reads "Sent by <sender> via email". Pinewood's teachers, Brightwater's front-desk staff and most of Halden's drivers are viewers, and they are exactly the people who receive the emails worth keeping.
- **FR-15.** The confirmation reply goes to the sender's Outline email address and contains the page title, a link, and for Flow B the paragraph above the new section.

### 7.4 Reply by email

- **FR-16.** Every comment notification email (new comment, reply, mention) is sent with a reply address `reply+<thread-token>@<INBOUND_EMAIL_DOMAIN>`.
- **FR-17.** The thread token identifies the comment thread. It is derived from the thread's id with the server secret, the same way our notification pixel tokens are, so no new table is needed. It is the same for everyone notified about that thread, which keeps the address working when a notification is forwarded to a colleague or arrives in a shared mailbox.
- **FR-18.** A reply is posted as the sender matched under FR-12, as a reply in the thread. Quoted text and signatures are stripped using the existing reply-parsing library. The usual commenting rules of the workspace apply (who can comment).
- **FR-19.** Comment notifications keep their current Message-ID and References headers so replies thread correctly in mail clients.

### 7.5 Delivery log

- **FR-20.** Collection managers see a delivery log under **⋯ → Email to collection → Recent messages**: time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed), mail checks (SPF / DKIM / DMARC as reported by the provider) and a link to the page. Entries are kept 30 days.

## 8. System design

### 8.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `plugins/inbound-email` | New | Provider routes, MIME parsing, address resolution. Registered like our other plugins. |
| `POST /email/inbound/ses`, `POST /email/inbound/mailgun` | New | Outside `/api` (no session). Accept provider notifications, store a row in `inbound_messages`, enqueue `InboundEmailTask`, return 200 quickly so providers don't retry. |
| `InboundEmailTask` | New | Parses the message, resolves the address, matches the sender, files the page, appends, or posts the reply. |
| `documentCreator`, `documentUpdater`, comment create command | Reused | Page creation, append, and comment replies. |
| HTML → document conversion | Reused | Same converter as the HTML importer. |
| `UploadAttachmentFromUrlTask` / `FileStorage.storeFromUrl` | Reused | Copies linked images (FR-5) and stores the original message (FR-6). |
| Mailer / `BaseEmail` | Reused | Adds the reply address (FR-16) and the confirmation email (FR-15). |

### 8.2 Providers and setup

Operators pick one provider with environment variables:

| Variable | Meaning |
|---|---|
| `INBOUND_EMAIL_PROVIDER` | `ses` or `mailgun`. |
| `INBOUND_EMAIL_DOMAIN` | The domain addresses live on, e.g. `in.getoutline.com` or `docs-in.corvid.internal`. |
| `MAILGUN_API_KEY`, `MAILGUN_WEBHOOK_SIGNING_KEY` | Mailgun only. |

**Amazon SES.** The operator creates an SES receipt rule for the domain that publishes to an SNS topic, and subscribes `https://<outline-host>/email/inbound/ses` to the topic. That is the whole setup: Outline confirms the subscription itself by visiting the `SubscribeURL` in the confirmation message, so there is no second step in the AWS console. Each notification's signature is checked with the certificate the notification points to (`SigningCertURL`); taking the certificate location from the message is what lets the same code work in every AWS partition (commercial, GovCloud, China) and against LocalStack for local testing. We deliberately don't ask for account ids or topic ARNs: Halden and Corvid both move topics between regions during DR drills and we don't want email to stop when they do.

**Mailgun.** The operator creates a route for the domain with `store()` and `forward("https://<outline-host>/email/inbound/mailgun")`. Each request's `signature`, `timestamp` and `token` are checked with the webhook signing key. Mailgun retries for up to 8 hours, so requests with a timestamp up to 24 hours old are accepted.

### 8.3 Getting the full message

- **SES** includes the raw message in the notification for messages up to 150 KB. Larger messages are written by the receipt rule to S3; the notification then names the bucket and object key, and Outline reads the object from there with the AWS credentials it already has for file storage.
- **Mailgun** stored messages are fetched from the `message-url` in the notification, authenticated with the Mailgun API key. Mailgun uses different storage hosts per region, and Corvid's self-hosted relay posts Mailgun-format notifications whose `message-url` points at their own MinIO, so Outline fetches whatever `message-url` the notification contains.

### 8.4 Processing a message

1. Route accepts the notification (8.2), writes `inbound_messages` (status `received`), enqueues `InboundEmailTask`.
2. The task reads the full message (8.3) and parses it.
3. It finds the address from the recipient: `reply+<token>` → comment thread; `<slug>-<token>[+<page>]` → collection address. Unknown or turned-off addresses → dropped.
4. It matches the sender (FR-12) in the address's workspace.
5. It decides whether to file, append, or reply, and who the page is filed as (FR-13, FR-14). The task then calls `documentCreator` / `documentUpdater` / the comment command with that user as the actor, so the normal events, notifications and websocket updates fire.
6. Attachments, `cid:` images and copied linked images are stored as attachments of the page; the original message is stored per FR-6.
7. The confirmation email is sent (FR-15) and the log row is updated.

**Mail checks.** SES (`spfVerdict`, `dkimVerdict`, `dmarcVerdict` in the receipt) and Mailgun (`X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result`) report SPF / DKIM / DMARC results. We record them in the delivery log so managers can see why a message looks odd, but they never stop a message from being filed: forwarding through Google Groups, Exchange transport rules and mailing lists routinely breaks them (Halden measured 23% of their internally forwarded mail failing DMARC).

**Retries.** The task is idempotent on the message's `Message-ID` per address. Failed tasks retry three times with backoff.

## 9. Data model

**`email_addresses`** (new)

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `teamId` | uuid | |
| `collectionId` | uuid | Unique where `deletedAt` is null. |
| `localPart` | string | `<collection-slug>-<token>`, unique. |
| `createdById` | uuid | The manager who turned email on; used for FR-14. |
| `lastReceivedAt` | timestamp | |
| `createdAt`, `updatedAt`, `deletedAt` | timestamp | Regenerate = soft-delete + new row. |

**`inbound_messages`** (new)

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `teamId` | uuid, nullable | Null until the address is resolved. |
| `emailAddressId` | uuid, nullable | |
| `provider` | enum | `ses`, `mailgun`. |
| `messageId` | string | RFC 5322 `Message-ID`. |
| `fromAddress`, `recipient`, `subject` | string | |
| `mailChecks` | jsonb | SPF / DKIM / DMARC as reported. |
| `status` | enum | `received`, `filed`, `appended`, `replied`, `dropped`, `failed`. |
| `reason` | string | For dropped/failed. |
| `senderId`, `actorId` | uuid, nullable | Matched user; user the page was filed as. |
| `documentId`, `commentId` | uuid, nullable | |
| `originalAttachmentId` | uuid, nullable | The stored `.eml`. |
| `createdAt` | timestamp | Rows older than 30 days are deleted by the existing cleanup cron. |

**`documents.sourceMetadata`** gains `emailMessageId` and `emailSender` for pages created or appended by email (shown as "Sent by … via email").

## 10. API

| Method | Who | Notes |
|---|---|---|
| `emailAddresses.info` (`collectionId`) | Anyone who can read the collection | Returns the address, or null. |
| `emailAddresses.create` (`collectionId`) | Collection managers | Turns email on. |
| `emailAddresses.regenerate` (`collectionId`) | Collection managers | |
| `emailAddresses.delete` (`collectionId`) | Collection managers | Turns email off. |
| `inboundMessages.list` (`collectionId`) | Collection managers | Delivery log. |
| `inboundMessages.original` (`id`) | Anyone who can read the page | Redirects to the stored `.eml`. |

MCP tools are out of scope for this release.

## 11. Permissions

| | Admin | Collection manager | Member with edit | Viewer / guest with view | No access to collection |
|---|---|---|---|---|---|
| See / copy collection address | ✓ | ✓ | ✓ | ✓ | — |
| Turn email on / off, regenerate | ✓ | ✓ | — | — | — |
| Send to collection address | ✓ | ✓ | ✓ | ✓ (filed via address owner, FR-14) | dropped |
| Send to `+<page>` | ✓ | ✓ | ✓ | ✓ | dropped |
| Reply to comment notification | per workspace commenting setting | | | | |
| Delivery log | ✓ | ✓ | — | — | — |

Email-in is decided per message against the collection whose address the message was sent to: the sender has to be able to see that collection. Everything else follows from the address.

## 12. Rollout and configuration

- Behind the `inboundEmail` feature flag on cloud; on for design partners on 18 January 2027, all cloud workspaces at GA.
- Workspace admins can turn the feature off for the whole workspace under **Settings → Features → Email to Outline** (default on). Turning it off drops all mail to the workspace's addresses and removes reply addresses from notifications.
- Self-hosted: off until `INBOUND_EMAIL_PROVIDER` and `INBOUND_EMAIL_DOMAIN` are set. Setup guide in the docs site with a ten-minute SES and Mailgun walkthrough.
- Migration: two new tables; no backfill.

## 13. Metrics and logging

- Events: `email_addresses.create`, `email_addresses.regenerate`, `email_addresses.delete`; page creation, append and comment replies emit the normal `documents.create`, `documents.update` and `comments.create` events with `data.source = "email"`.
- Dashboard: messages received / filed / dropped per provider, median processing time, top drop reasons.
- Logs: provider request id and `Message-ID` on every log line of the task.

## 14. Milestones

| Date | Milestone |
|---|---|
| 16 December 2026 | Design review |
| 8 January 2027 | SES + Mailgun ingest, new pages (Flow A) on staging |
| 18 January 2027 | Cloud beta with design partners: Flows A, C, D |
| 12 February 2027 | `+<page>` appends (Flow B), delivery log |
| 12 March 2027 | Feature freeze |
| 6 April 2027 | GA in 1.15 |

## 15. Open questions

1. Should a reply to a *resolved* thread reopen it, or start a new thread? (Leaning: reopen.)
2. Mailing-list archive mode for Halden's Google Groups — next release or never?
3. Do we keep "Re:/Fwd:" in titles or strip them? Saltmarsh wants them stripped, Brightwater wants them kept.
4. Should the confirmation email be optional per user (notification settings)?
5. Do we need per-collection templates for email-created pages (e.g. always use the "Vendor notice" template)?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Brightwater Dental Group | 40 clinics, cloud, 600 seats | Forward vendor notices into a running log (Flow B) | Dana Ruiz, Operations manager |
| Halden Freight | Logistics, cloud, 1,900 seats, Exchange + Google Groups | Forwarding must work through transport rules and groups | Mikkel Sand, IT lead |
| Corvid Analytics | Data platform, self-hosted on Kubernetes, SES in two regions | Internal-network images, self-hosted relay with MinIO | Ji-woo Park, Platform engineer |
| Pinewood School District | K-12, cloud, 2,300 seats (mostly viewers) | Teachers forward newsletters and board notices | Alan Whitcombe, Digital learning coordinator |
| Saltmarsh Studios | Agency, cloud, 120 seats | Reply to comments from phone | Leila Haddad, Head of Content |
</prd>
