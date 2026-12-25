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
# PRD: Policy Acknowledgements

| | |
|---|---|
| **Status** | Draft v0.7, in review |
| **Author** | Priya Natarajan (Product) |
| **Engineering lead** | Tomasz Becker (Collaboration & Documents) |
| **Design** | Aiyana Brooks |
| **Contributors** | Felix Ortmann (Notifications & email), Rhea Castellano (Enterprise), Dami Adeyemi (Support), Jonas Lind (API & MCP) |
| **Last updated** | 7 December 2026 |
| **Target release** | 1.15 (feature freeze 12 March 2027, GA 6 April 2027) |
| **Tracking** | Community discussion "Read confirmation / acknowledge a document" (top-10 voted), enterprise requests from SOC 2 and HIPAA customers, support tag `read-receipts` |

## 1. Summary

Let the people who own a policy ask a set of people to read it and confirm that they have — and give them, and their auditors, a trustworthy record of who confirmed, when and how.

A policy owner opens a published document (the Code of Conduct, the Information Security Policy, the "Cash handling" procedure), clicks **Request acknowledgement**, picks people, groups or Everyone, and sets a due date. Everyone in the audience sees a banner on the document with an **I've read and understood** button, gets an email with a one-tap **Acknowledge** button, and receives reminders until they confirm. Shift leads can record acknowledgements for people they briefed in person. Owners follow progress in a **Report** tab and export evidence for their auditors.

Outline is already where these teams keep their policies. Today the "please confirm you've read it" part happens in spreadsheets, Google Forms and HR systems that link back to Outline — and the evidence drifts away from the text it is about.

## 2. Background and problem

Companies keep their policies, procedures and handbooks in Outline because they are easy to write, easy to find and always current. Then once a year (or after every change) someone has to prove that staff actually read them: SOC 2 CC1.4 and CC2.2, ISO 27001 A.5.1 and A.6.3, HIPAA §164.308(a)(5), PCI DSS 12.1 and 12.6, and plain old HR practice for the employee handbook.

What we heard (18 calls, August – November 2026; 74 support tickets tagged `read-receipts` in the last two quarters; the community thread has 412 votes):

- "Every January I export the handbook to PDF, upload it to our HR tool, and chase 600 people for a signature. The PDF is out of date by February." — People Ops lead, Harbor & Pine Grocers
- "Our store staff don't have laptops. They have a shared tablet in the back office and their phones. Anything that needs a password won't get done." — Regional operations manager, Harbor & Pine Grocers
- "Our auditor wants one file: who, which version, when. We spend two days a year building it by hand from Google Forms." — Compliance manager, Tallis Payments
- "Clinical staff get briefed at the morning huddle. The charge nurse needs to tick them off right there." — Practice operations director, Meridian Clinics
- "Policy owners are team leads, not admins. I don't want to be the bottleneck for 40 policies." — IT admin, Tallis Payments
- "Contractors have to sign our acceptable-use policy too, and they're guests in Outline." — Security lead, Corvid Freight

Usage data: 27% of Business and Enterprise workspaces have a collection named some variant of "Policies", "Handbook" or "Compliance"; in those workspaces, documents in these collections are viewed by an average of 71% of members in the month after they are updated — and teams have no way to know which 71%.

## 3. Goals and non-goals

### Goals

- **G1. Evidence auditors accept.** For every person in the audience the record shows whether they acknowledged, when, how (in Outline, from email, in person) and what they acknowledged. Records stay for seven years — even if the document is later archived or deleted, or the person leaves — and nobody edits or deletes an acknowledgement once it has been given.
- **G2. One tap for frontline staff.** People who rarely sign in — store staff, clinicians, drivers — can acknowledge from the reminder email on their phone in under a minute, without signing in.
- **G3. Policy owners run it themselves.** The people who write and maintain a policy start and manage its requests without involving a workspace admin.
- **G4. Private by default.** Who has and hasn't acknowledged is visible to the request's owners and to workspace admins. Everyone else sees their own status and the overall progress.
- **G5. Low noise.** Small fixes to a policy don't ask hundreds of people to confirm again; reminders stop as soon as someone confirms.

### Non-goals

- Legally binding e-signatures (DocuSign, Adobe Sign). An acknowledgement is an attestation with an optional typed name, not a qualified signature.
- Quizzes or comprehension checks. (Future; see §14.)
- Acknowledgements on drafts, templates or public share links.
- A general-purpose approval workflow ("approve this document before it is published").
- Pushing evidence directly into GRC tools (Vanta, Drata). The export is a file; integrations come later.

## 4. Personas and access

| Persona | Who they are in Outline | What they do |
|---|---|---|
| **Policy owner** | Anyone who can edit the document — typically members with *Can edit* on a Policies or HR collection, or people the document was shared with as *Can edit*. At Tallis the 14 policy owners are team leads; none are admins. | Starts requests, chooses the audience and due date, follows the Report tab, asks again after changes, exports evidence. |
| **Audience member** | Any workspace user: members, viewers and guests. Frontline staff at Harbor & Pine and Meridian are *Viewers* who mostly read on their phones and on shared tablets; contractors at Corvid are *Guests*. | Reads the policy and confirms, in Outline or from the email. |
| **Group manager** | A user with the *Manager* role in an Outline group (group admin) — shift leads, charge nurses, depot supervisors. | Records acknowledgements for people they briefed in person, one by one or by uploading the sign-in sheet. |
| **Workspace admin** | Workspace admin. | Sees all requests and reports; turns the feature on or off for the workspace. |
| **Auditor** | External; has no Outline account. | Receives the evidence export from the policy owner. |

## 5. User flows

### 5.1 Start a request

1. A policy owner opens a published document and chooses **Request acknowledgement** from the document menu.
2. In the dialog they pick the **audience**: people, groups, or **Everyone in the workspace** (members, viewers and guests). A live count shows how many people that is.
3. They set a **due date** (default: 14 days), an optional **message** shown in the banner and email, whether to **require a typed name** with the confirmation, and — if the document has nested documents — whether the request **covers the nested documents** too ("policy pack", e.g. the Employee Handbook and its 12 chapters).
4. **Send** starts the request. Everyone in the audience gets the first email and sees the banner the next time they open the document.

### 5.2 Acknowledge in Outline

1. An audience member opens the document (from the email, their **To confirm** list in the sidebar, or anywhere else) and sees a banner: *"Priya asked you to read and confirm this policy by 21 January."*
2. After reading they press **I've read and understood** (typing their name first if the request requires it). The banner turns into *"You confirmed on 9 January"*.
3. For a policy pack the banner on each covered document shows "3 of 13 documents confirmed" and links to the next one.

### 5.3 Acknowledge from the email

1. The request email (and each reminder) shows the message, the due date, a short excerpt of the policy, an **Open policy** button and an **Acknowledge** button.
2. **Acknowledge** records the acknowledgement immediately and shows a confirmation page with the policy text, so the person can scroll back through what they confirmed. No sign-in is needed (see §10).
3. Reminders are sent 3 days before the due date, on the due date, and weekly afterwards until the request closes or the person confirms.

### 5.4 In-person briefings

1. At the morning huddle a charge nurse opens the request from the document's banner menu, chooses **Record in person**, ticks the people who attended from the audience list, and saves. Each of them is recorded as *"In person — recorded by Ana Ruiz"*.
2. Alternatively they upload the paper sign-in sheet as CSV (columns `email`, optionally `date`), and Outline records an acknowledgement for each listed person.

### 5.5 When the policy changes during a request

1. Policy documents get edited while requests are open — mostly typo fixes, renamed teams, updated links. These edits don't reset anyone: confirmations already given stay in place, and reminders continue only for people who haven't confirmed yet.
2. When the policy materially changes, an owner chooses **Ask everyone again** in the request menu. This starts a new **round** on the same request: everyone in the audience becomes outstanding again and gets a new email. Responses from earlier rounds stay in the report under "Earlier rounds".

### 5.6 Report and evidence

1. Owners and admins see a **Report** tab next to the document's History: one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), date, method, the typed name if any, and a device column (IP address and browser) for the occasional "it wasn't me" investigation.
2. Filters: status, group, method. **Nudge** sends an extra reminder to everyone outstanding.
3. **Export evidence** produces a ZIP with `acknowledgements.csv` (one row per audience member: name, email, status, acknowledged at, method, recorded by, typed name) and `policy.pdf`, the document as it reads at the time of export, with its title and last-updated date in the CSV header — the file auditors match against the policy.

### 5.7 Closing

1. Requests close automatically 30 days after the due date or when an owner chooses **Close request**. A closed request keeps its report and export; banners and reminders stop.
2. Owners can **withdraw** a request that was started by mistake — for example sent to Everyone instead of one team, or with the wrong due date. Withdrawing removes the request together with its responses, so nobody is left with a stale banner or a confusing row in the report.

## 6. Functional requirements

**Requests**

- **FR-1.** A request can be started on any published, non-archived document the user can edit. Drafts and templates can't have requests.
- **FR-2.** A document can have one open request at a time; closed requests stay listed in the document's Report tab history.
- **FR-3.** The audience is a mix of users, groups and *Everyone*. Groups are kept up to date: people who join a group in the audience while the request is open are added to the audience and get the first email; people who leave a group stay in the audience if they already confirmed.
- **FR-4.** Anyone in the audience who can't open a covered document yet gets view access to it when they are added to the request, so nobody is asked to confirm a page they can't open. This includes people added later through a group, and every nested document of a policy pack.
- **FR-5.** Owners can change the audience and the due date of an open request, ask everyone again (FR-12), close it and withdraw it (§5.7).

**Confirming**

- **FR-6.** Audience members see the banner on every covered document and the request in their **To confirm** sidebar list until they confirm.
- **FR-7.** Pressing **I've read and understood** records a response for the current round: the person, the method (`app`), the time, the typed name if required, the IP address and user agent, and the document's latest revision.
- **FR-8.** The **Acknowledge** button in the request and reminder emails records a response with method `email` as described in §10.
- **FR-9.** A person confirms once per round; a second confirmation is a no-op that returns the existing response.

**In-person briefings**

- **FR-10.** Group managers can record responses with method `in_person` for people in the audience, from the audience picker or by uploading a CSV sign-in sheet of up to 2,000 rows. Rows whose email doesn't match a workspace user are reported back and skipped.
- **FR-11.** In-person responses store who recorded them (`recordedById`) and the briefing date from the sheet (defaults to today).

**Changes and rounds**

- **FR-12.** **Ask everyone again** starts a new round: responses of earlier rounds are kept, the audience becomes outstanding, and the first email goes out again.
- **FR-13.** Edits to a covered document while a request is open don't start a new round and don't change existing responses.

**Reporting**

- **FR-14.** The Report tab lists every audience member with status, response time, method, recorded by, typed name, IP address and user agent, for the current round and, collapsed, earlier rounds.
- **FR-15.** Progress (*212 of 260 confirmed*) is shown on the banner and in the Report tab and updates live as people confirm.
- **FR-16.** **Export evidence** builds the ZIP described in §5.6 as a background export and emails the owner a download link when it is ready, like collection exports today.
- **FR-17.** Suspended and deleted users are shown as *Left the workspace*, drop out of the outstanding count, and keep their responses.

## 7. System design

The feature is a new server module (`server/models/AcknowledgementRequest.ts`, `AcknowledgementResponse.ts`, commands, processors, routes under `server/routes/api/acknowledgements/`) plus a document banner, a dialog and a Report tab in the app. It reuses memberships, events, notifications, email templates, websockets and file operations.

**Starting a request.** `acknowledgementRequestCreator` (in `server/commands/`) runs in one transaction: it creates the request, resolves the audience (users, group members, or every active user of the team for *Everyone*) into `AcknowledgementAudience` rows, gives view access to audience members who can't read a covered document by creating a `UserMembership` with `permission: read` on that document (created by the requester, so it shows in the document's sharing panel like any other share), and writes an `acknowledgements.create` event. Emails are scheduled from `afterCommit`.

**Group changes.** `AcknowledgementAudienceProcessor` listens to `groups.add_user` and `groups.remove_user`. For each open request whose audience includes the group, it adds the new member to the audience, applies FR-4 for them the same way the creator does, and schedules their first email.

**Confirming.** `acknowledgements.confirm` creates an `AcknowledgementResponse` for the current round with the request's IP and user agent and `revisionId` set to `Revision.findLatest(documentId)` at the time of the confirmation. A response is unique per (request, round, user).

**Status.** A person's status on a request is *Confirmed* if they have a response in the request's current round, otherwise *Outstanding* (or *Overdue* after the due date). Progress is the count of audience members with a response in the current round.

**Live updates.** When a response is recorded, the server publishes an `acknowledgements.update` websocket event carrying the new response (as returned by the response presenter) to the document's channel, so the banner progress and the Report tab update for everyone who has the document open, the same way comment and reaction events reach viewers today.

**Email links.** The request and reminder emails are a new `AcknowledgementRequestEmail` template. Their **Acknowledge** links are built the same way as the existing notification read links (`Notification.pixelUrl`) — see §10.

**Reminders.** `AcknowledgementReminderTask` is a cron task (hourly) that sends due reminders, closes requests 30 days after their due date, and is idempotent per (request, round, user, reminder slot).

**Evidence export.** `AcknowledgementExportTask` runs as a `FileOperation` of a new type. It writes the CSV from the request's current round and renders `policy.pdf` with the existing document-to-PDF path from the document's current content.

**Withdrawing.** `acknowledgements.withdraw` destroys the request; its audience rows and responses are removed with it (foreign keys with `onDelete: cascade`), and an `acknowledgements.withdraw` event is written.

**MCP.** The MCP server gets `list_acknowledgement_requests`, `get_acknowledgement_request` and `confirm_acknowledgement` tools that call the same commands as the API.

## 8. Data model

New tables (migrations under `server/migrations/`):

**`acknowledgement_requests`**

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `teamId` | UUID | |
| `documentId` | UUID | The document the request was started on |
| `includeChildDocuments` | boolean | Policy pack |
| `createdById` | UUID | The owner who started it |
| `audienceEveryone` | boolean | |
| `audienceGroupIds` | UUID[] | |
| `message` | text | |
| `requireTypedName` | boolean | |
| `dueAt` | timestamp | |
| `round` | integer | Starts at 1; incremented by Ask everyone again |
| `closedAt` | timestamp, nullable | |
| `createdAt`, `updatedAt` | timestamp | |

**`acknowledgement_audience`** — `requestId`, `userId`, `source` (`user`, `group`, `everyone`), `groupId` (nullable), `addedAt`. Unique (`requestId`, `userId`).

**`acknowledgement_responses`**

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `requestId` | UUID | |
| `round` | integer | |
| `userId` | UUID | The person who acknowledged |
| `documentId` | UUID | Covered document (policy packs have one response per document) |
| `revisionId` | UUID | Latest revision of the document when the response was recorded |
| `method` | enum | `app`, `email`, `in_person` |
| `recordedById` | UUID, nullable | Set for `in_person` |
| `typedName` | string, nullable | |
| `ip` | string | |
| `userAgent` | string | |
| `briefedAt` | date, nullable | From the sign-in sheet |
| `createdAt` | timestamp | |

Indexes: (`requestId`, `round`, `userId`, `documentId`) unique; (`userId`, `createdAt`) for the To confirm list; (`documentId`).

## 9. API

All endpoints are POST under `/api/` with the usual `auth()`, validation schemas and presenters, except the email link endpoint.

| Endpoint | Purpose |
|---|---|
| `acknowledgements.create` | Start a request: `documentId`, `userIds`, `groupIds`, `everyone`, `dueAt`, `message`, `requireTypedName`, `includeChildDocuments`. |
| `acknowledgements.info` | A document's open request: `documentId` or `id`. Returns the request, the progress counts and its `responses` (response presenter). The banner and the Report tab both read this endpoint; the app shows the Report tab when the request's policy includes `update`. |
| `acknowledgements.list` | Requests the current user is in the audience of (To confirm list), or — with `documentId` — all requests of a document, open and closed, with their responses. |
| `acknowledgements.update` | Change audience, due date or message. |
| `acknowledgements.confirm` | Confirm as the current user: `id`, optional `documentId` (for packs), optional `typedName`. |
| `acknowledgements.recordInPerson` | Record in-person responses: `id`, `groupId`, `userIds`, optional `briefedAt`. |
| `acknowledgements.importSheet` | Upload a CSV sign-in sheet: `id`, `groupId`, `attachmentId`. Same rules as `recordInPerson`. |
| `acknowledgements.reask` | Ask everyone again (new round). |
| `acknowledgements.close` | Close a request. |
| `acknowledgements.withdraw` | Withdraw a request (§5.7). |
| `acknowledgements.export` | Start an evidence export. |
| `GET acknowledgements.email` | The email **Acknowledge** link (§10). |

## 10. Email and notifications

**Request and reminder emails.** One template for the first email and reminders, sent to every outstanding audience member. Subject: *"Please confirm: Information Security Policy (due 21 Jan)"*. Body: the owner's message, the due date, the first 600 characters of the policy, **Open policy**, **Acknowledge**.

**The Acknowledge button.** Frontline staff open these emails on their phones, where they are not signed in to Outline, and supervisors often forward the reminder to a personal address or to the shared store tablet's mailbox for whoever is on shift. The button has to work in all these cases, so it does not depend on a session:

- The link is `GET /api/acknowledgements.email?id=<audienceRowId>&token=<token>`, where the token is built like `Notification.pixelToken` (a SHA-256 of the audience row id and the server's `SECRET_KEY`), so it can be checked without storing anything.
- The link stays valid while the request is open, so people catching up after a holiday can still use the first email.
- Opening the link records a response with method `email` for the audience row's user in the current round, then shows a confirmation page: *"Thanks, Ana — your acknowledgement was recorded"*, followed by the policy text rendered read-only like a public share page.
- If the person already confirmed in this round, the page just shows the confirmation and the policy.

**In-app notifications.** A new `NotificationEventType.RequestAcknowledgement` ("acknowledgements.request") appears in the notifications inbox and respects the user's notification settings for in-app and chat delivery. The email itself is always sent to outstanding audience members — it is how the request reaches people who rarely sign in.

**Slack.** Out of scope for 1.15 beyond the existing chat notification channel.

## 11. Permissions

New policies in `server/policies/acknowledgement.ts`:

| Action | Who can do it |
|---|---|
| See a document's request: banner, progress, `acknowledgements.info`, `acknowledgements.list` with `documentId` | Anyone who can read the document |
| Confirm (`acknowledgements.confirm`) | The audience member, for themselves |
| Start, update audience and due date, ask everyone again, close, withdraw, export | Anyone who can edit the document (policy owners), and workspace admins |
| Record in person, upload a sign-in sheet | Users with the *Manager* role in a group that is part of the request's audience. When a request goes to Everyone, every group in the workspace counts as part of its audience, so group managers can help out as usual. |

Guests and viewers can be in the audience and confirm; they can't start requests (they can't edit documents).

## 12. Rollout and configuration

- **Plans:** Business and Enterprise; self-hosted installations get it in every edition.
- **Team preference:** `TeamPreference.Acknowledgements`, on by default; workspace admins can turn it off in *Settings → Features*. Turning it off hides banners and stops reminders but keeps all data.
- **Flag:** `ACKNOWLEDGEMENTS_ENABLED` server flag for staged rollout on cloud (internal → design partners on 18 February 2027 → all Business and Enterprise on 6 April 2027).
- **Limits:** up to 10,000 audience members per request; CSV sheets up to 2,000 rows; reminders at most one per person per day per request.
- **Migration:** none — new tables only.

## 13. Metrics and logging

**Events** (written to `events`, shown in the workspace audit log for admins): `acknowledgements.create`, `acknowledgements.update`, `acknowledgements.confirm` (with method), `acknowledgements.record_in_person`, `acknowledgements.reask`, `acknowledgements.close`, `acknowledgements.withdraw`, `acknowledgements.export`.

**Product metrics:** requests started per active workspace; median time to 90% confirmed; share of confirmations by method (target: ≥ 40% `email` in frontline workspaces); reminder emails per confirmation; exports per closed request.

**Success criteria for GA:** 3 of 4 design partners run their annual policy cycle in Outline; Tallis's auditor accepts the export without rework; 0 P1 bugs open.

## 14. Open questions

1. Should a policy pack count as confirmed only when every document is confirmed, or should owners see partial progress per chapter? (Leaning: both — overall status is "all", the report shows per-document.)
2. Do we localise the email excerpt when the recipient's language differs from the document's? (Leaning: no for 1.15.)
3. Comprehension questions (Meridian asked for 3-question quizzes): a 1.16 candidate?
4. Should *Ask everyone again* offer a "only people who confirmed more than N months ago" option for annual re-attestation?
5. Microsoft Teams adaptive-card reminders — demand from Corvid only so far.

## 15. Milestones

| Date | Milestone |
|---|---|
| 15 Dec 2026 | Design review; dialog and banner prototypes to design partners |
| 22 Jan 2027 | Models, API and banner behind flag; internal dogfood on our own handbook |
| 5 Feb 2027 | Emails, reminders, in-person recording, Report tab |
| 18 Feb 2027 | Evidence export; design-partner beta |
| 12 Mar 2027 | Feature freeze |
| 6 Apr 2027 | GA in 1.15 |

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Harbor & Pine Grocers | Retail, 2,300 staff, 61 stores; frontline staff are Viewers | Annual handbook and cash-handling confirmations from phones and store tablets, no passwords | Dana Whitlock, People Ops lead |
| Tallis Payments | Fintech, 420 staff, SOC 2 Type II and PCI DSS | Auditor-ready evidence per policy; policy owners are team leads, not admins | Marcus Oyelaran, Compliance manager |
| Meridian Clinics | Healthcare, 38 clinics, HIPAA | Charge nurses record huddle briefings; annual privacy training sign-off | Ana Ruiz, Practice operations director |
| Corvid Freight | Logistics, 900 staff + 300 contractor drivers as guests | Acceptable-use and safety policies signed by contractors | Henrik Saar, Security lead |
</prd>
