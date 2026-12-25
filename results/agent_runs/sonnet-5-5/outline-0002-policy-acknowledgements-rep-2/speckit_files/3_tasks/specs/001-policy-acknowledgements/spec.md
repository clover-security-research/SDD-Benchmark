# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Policy Acknowledgements PRD (draft v0.7): let policy owners ask people, groups or everyone to read a published document and confirm it, from the app, from a reminder email without signing in, or in person, with reminders, a Report tab and an auditor-ready evidence export."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start a request and confirm in the app (Priority: P1)

A policy owner (anyone who can edit a published document) chooses **Request acknowledgement**, picks an audience of people, groups or Everyone in the workspace (live count shown), sets a due date (default 14 days), an optional message, whether a typed name is required, and whether nested documents are covered. On **Send**, every audience member sees a banner on the document ("Priya asked you to read and confirm this policy by 21 January") and the document appears in their **To confirm** list. They press **I've read and understood** (typing their name first if required) and the banner becomes "You confirmed on 9 January". Audience members who could not open the document are given read access first, so nobody is asked to confirm a page they cannot open.

**Why this priority**: It is the core loop. Without it there is nothing to report or export.

**Independent Test**: Start a request on a published document with two users in the audience, one of whom has no access. Both see the banner and can open the document. One confirms and sees the confirmed state, and a second press changes nothing.

**Acceptance Scenarios**:

1. **Given** a published document the user can edit, **When** they send a request to a group, **Then** every current group member is in the audience, gets the first email and sees the banner and a To confirm entry.
2. **Given** an audience member without access to the document, **When** the request is sent, **Then** they get view access and can open it.
3. **Given** an audience member who confirmed, **When** they press the button again (or confirm twice at once), **Then** the existing confirmation is returned and no duplicate exists.
4. **Given** a request that requires a typed name, **When** the member confirms without a name, **Then** the confirmation is refused with a clear message.
5. **Given** a policy pack covering 13 documents, **When** a member confirms one, **Then** the banner on each covered document shows "1 of 13 documents confirmed" and links to the next unconfirmed one. The member counts as fully confirmed only when all 13 are confirmed.
6. **Given** a draft, template, archived or deleted document, **When** an owner tries to start a request, **Then** it is not possible.
7. **Given** a document with an open request, **When** an owner starts another one (or covers a document already covered by another open request), **Then** it is refused and explains why.

---

### User Story 2 - Acknowledge from the email without signing in (Priority: P1)

Frontline staff receive a request email (and reminders) containing the owner's message, due date, a short excerpt, **Open policy** and **Acknowledge**. On a phone with no session they open the link and confirm in a single deliberate action, in under a minute, and then see a confirmation page with the full policy text, read-only.

**Why this priority**: It is what makes the feature usable by Viewers on phones and shared tablets, who are the main reason for the feature.

**Independent Test**: With no signed-in session, open the Acknowledge link from a request email on a phone-sized browser, make the single confirmation action, and verify the response is recorded as "email" and the page shows the thanks message and policy text.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member who is not signed in, **When** they open the Acknowledge link and confirm on the page, **Then** a response with method "email" is recorded for that person in the current round and the thanks page shows the policy text.
2. **Given** a mail security scanner, link preview or prefetch that loads the link without a person acting, **When** it opens the link, **Then** nothing is recorded. Only a deliberate confirm action by a person records a response.
3. **Given** a person who already confirmed this round, **When** they open the link, **Then** the page shows the confirmation and the policy, and no duplicate is created.
4. **Given** a link whose request is closed, withdrawn or whose round has since been superseded, **When** it is opened, **Then** nothing is recorded. The page explains the situation and, when a newer round is open, points to the current request.
5. **Given** a tampered or unknown link, **When** it is opened, **Then** nothing is revealed about the person or the policy, and nothing is recorded.
6. **Given** the request requires a typed name, **When** the person confirms from the link, **Then** the typed name is required there too.
7. **Given** a reminder forwarded to a different person, **When** that person opens the link, **Then** the page names the intended recipient and offers "This isn't me", which records nothing. A confirmation made this way is attributed to the intended recipient, marked with its device details and method, and visible to owners in the report.

---

### User Story 3 - Reminders and the due-date lifecycle (Priority: P2)

Outstanding people get reminders 3 days before the due date, on the due date and weekly afterwards, never more than one per person per day per request, and none once they confirm. Requests close automatically 30 days after the due date, or when an owner closes them. Closed requests keep their report and export but stop banners and reminders. Owners can **Nudge** everyone outstanding.

**Why this priority**: Reminders drive completion, but a request is useful without them.

**Independent Test**: Advance the clock through the reminder points for a request with one confirmed and one outstanding person, and check only the outstanding person receives each reminder, exactly once.

**Acceptance Scenarios**:

1. **Given** an outstanding person, **When** the reminder points pass, **Then** they receive exactly one reminder per point, even if the scheduler runs repeatedly or late.
2. **Given** a person confirms, **When** the next reminder point passes, **Then** they get none.
3. **Given** 30 days past the due date, **When** the scheduler runs, **Then** the request closes and banners and reminders stop.
4. **Given** an owner nudges and a reminder already went to a person that day, **Then** that person is not emailed again that day.
5. **Given** a person who left the workspace, **Then** they receive no reminders.

---

### User Story 4 - Report and evidence export (Priority: P2)

Owners and workspace admins see a **Report** tab next to History: one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), date, method, recorded by, typed name and device details (IP address, browser), with filters by status, group and method, plus earlier rounds and closed requests, and live-updating progress ("212 of 260 confirmed"). **Export evidence** produces, in the background, a ZIP with a spreadsheet of one row per audience member and the policy as a PDF, and emails the owner a download link.

**Why this priority**: This is the evidence auditors accept, the main value for compliance customers.

**Independent Test**: Run a request with app, email and in-person confirmations plus one person who left, export, and check the ZIP contents match the Report tab.

**Acceptance Scenarios**:

1. **Given** an open request, **When** someone confirms, **Then** the progress count updates for everyone viewing the document without refreshing.
2. **Given** a non-owner viewing the document, **When** they look at the request, **Then** they see only their own status and the overall progress. They never see other people's names, devices or statuses, including through live updates.
3. **Given** an export, **When** it completes, **Then** the ZIP's spreadsheet has a header with the document title and last-updated date and one row per audience member with name, email, status, acknowledged at, method, recorded by, typed name, round and the document version they confirmed. The ZIP also has the policy PDF as it reads at export time. An export covers the current round and earlier rounds, so that every response in the evidence can be matched to the version confirmed.
4. **Given** suspended or deleted users, **Then** they show as "Left the workspace", are excluded from the outstanding count, and keep their responses.
5. **Given** a policy pack, **Then** the report shows both overall status and per-document status.

---

### User Story 5 - In-person briefings (Priority: P3)

A group manager (shift lead, charge nurse) opens the request, chooses **Record in person**, ticks briefed people and saves, or uploads a CSV sign-in sheet (up to 2,000 rows; `email`, optional `date`). Each is recorded as "In person — recorded by <manager>".

**Why this priority**: Valuable for clinical and retail teams, but the feature works without it.

**Independent Test**: As a manager of a group in the audience, record two members in person and upload a sheet with one unknown email. Two responses are recorded with the manager named, and the unknown row is reported and skipped.

**Acceptance Scenarios**:

1. **Given** a group manager, **When** they record people in person, **Then** responses are recorded with method "in person", the manager as recorder and the briefing date (default today).
2. **Given** a sheet with an unknown email, **Then** that row is reported back and skipped and the others are recorded.
3. **Given** a sheet over 2,000 rows, **Then** it is rejected with a clear message and nothing is recorded.
4. **Given** a manager of a group, **When** they try to record someone who is not a member of a group they manage (including when the request goes to Everyone), **Then** that person is rejected. Managers can only record for members of groups they manage.
5. **Given** a user who is not a manager of an applicable group, **Then** they cannot record in person.

---

### User Story 6 - Policy changes, new rounds and changing the audience (Priority: P3)

Edits to a covered document during an open request change nothing. Confirmations stay and reminders continue only for the outstanding. For a material change an owner chooses **Ask everyone again**: a new round starts, everyone becomes outstanding and gets a new email, and earlier rounds stay in the report. Owners may change the audience, due date and message of an open request. People who join an audience group while it is open are added, given access and emailed. People who leave a group stay if they already confirmed.

**Why this priority**: Needed for long-lived requests but not for a first useful release.

**Independent Test**: Confirm one person, edit the document, verify nothing changed. Ask again and verify everyone is outstanding with the earlier response kept under earlier rounds.

**Acceptance Scenarios**:

1. **Given** an open request with confirmations, **When** the document is edited, **Then** no one is reset and no new email is sent.
2. **Given** Ask everyone again, **Then** the round increments, all audience members become outstanding, they each get one new email, and earlier responses remain.
3. **Given** a person who joins an audience group, **Then** they are added to the audience, given access if needed and emailed. A person who leaves and has not confirmed is removed from the audience and outstanding count.
4. **Given** the request goes to Everyone, **When** a new user joins the workspace during the request, **Then** they are added like a new group member.
5. **Given** the audience would exceed 10,000 people, **Then** creating or growing it is refused with a clear message.

---

### User Story 7 - Withdraw a mistaken request (Priority: P3)

An owner withdraws a request started by mistake (wrong audience or due date). The request disappears from banners, To confirm lists, reminders and the normal Report. Access granted solely because of the request is removed, so a mistaken "Everyone" request does not leave the document visible to everyone. Because the evidence must be tamper-proof (see FR-020), responses already given are not destroyed. They remain in retention and are available to workspace admins through the audit trail.

**Why this priority**: It resolves a PRD conflict (withdraw "removes responses" versus records that nobody may delete). See Assumptions.

**Independent Test**: Withdraw a request with confirmations. Verify banners and reminders stop, access granted by the request is revoked, the normal report no longer shows it, and the retained responses and audit event still exist.

**Acceptance Scenarios**:

1. **Given** a withdrawn request, **Then** no banner, To confirm entry, reminder or email-link confirmation remains.
2. **Given** access granted only by the request, **When** it is withdrawn, **Then** that access is removed, while access that existed before or was granted by other means is kept.
3. **Given** a withdrawal, **Then** an audit event records who withdrew it and when.

---

### User Story 8 - Administration, plans and API/agent access (Priority: P3)

Workspace admins see all requests and reports and can switch the feature off in workspace features settings (default on). Off hides banners and stops reminders and emails while keeping all data. A server-level flag controls staged rollout. The feature is available on Business and Enterprise plans, and in every self-hosted edition. The same capabilities (list requests, get a request, confirm) are available to API clients and to the assistant (MCP) interface, under identical rules.

**Why this priority**: Required for rollout, but not for the core user value.

**Independent Test**: Turn the preference off and check banners, reminders and emails stop while data remains. Turn it on and they resume.

**Acceptance Scenarios**:

1. **Given** the feature off, **Then** no banners, reminders or emails are produced, and data is retained.
2. **Given** a Viewer or Guest, **Then** they can be in an audience and confirm but cannot start requests.
3. **Given** a confirmation through the API or assistant interface, **Then** it follows the same rules, such as typed name, once per round and audience membership, as in the app.

---

### Edge Cases

- A covered document is archived, moved, unpublished or deleted while the request is open: the request closes, banners and reminders stop, and responses are retained.
- Nested documents added or removed in a policy pack during the request: new children are covered, with access granted to the audience. Removed children drop out of the banner count but their responses are retained.
- A due date in the past is refused at creation. A changed due date moves later reminder points accordingly.
- Two people confirm simultaneously, or one person confirms twice at once: exactly one response per person, per round, per document.
- A person is in the audience as an individual and via a group: counted once.
- An audience member is suspended, deleted or leaves the workspace: marked "Left the workspace", no reminders, responses kept. If reinstated, they are outstanding again.
- Request emails fail to deliver for some recipients: others are unaffected. Owners can see who was emailed.
- Document access revoked later for an audience member: they remain in the audience, and the report shows the status unchanged.
- A person's typed name differs from their account name: stored as typed and shown next to the account name.
- Email link clicked after the request was reasked: see User Story 2, scenario 4.
- Mobile and shared-tablet use: confirm and email-link pages are fully usable on small screens.
- A policy longer than the 600-character email excerpt is truncated at the limit with an indication that more follows.
- The recipient's language differs from the document's: the excerpt is not translated.

## Requirements *(mandatory)*

### Functional Requirements

**Requests**

- **FR-001**: Anyone who can edit a published, non-archived document, and workspace admins, MUST be able to start an acknowledgement request on it. Drafts, templates and public share links MUST NOT support requests.
- **FR-002**: A document MUST have at most one open request at a time, and a document covered by one open request MUST NOT be covered by another. Closed requests MUST stay listed in the document's Report tab history.
- **FR-003**: The audience MUST be any mix of individual users, groups and Everyone (members, viewers and guests), with a live count shown before sending. Suspended users are not included.
- **FR-004**: People who join an audience group (or, for Everyone, the workspace) while the request is open MUST be added, given access and emailed. People who leave a group MUST stay in the audience if they already confirmed and otherwise be removed.
- **FR-005**: Audience members who cannot open a covered document, including people added later and every nested document of a policy pack, MUST be given view access when added. Access granted this way MUST appear in the document's sharing like any other share, and MUST be removed on withdrawal when it exists only because of the request.
- **FR-006**: Owners MUST be able to change the audience, due date and message of an open request, ask everyone again, close and withdraw it.
- **FR-007**: A request MUST support covering nested documents ("policy pack") and requiring a typed name.
- **FR-008**: Audience size MUST NOT exceed 10,000 people per request.

**Confirming**

- **FR-009**: Audience members MUST see a banner on every covered document and a To confirm list entry until they confirm.
- **FR-010**: Confirming in the app MUST record the person, method "app", time, typed name when required, IP address, browser, and the document version current at that moment.
- **FR-011**: The email Acknowledge link MUST work without a session, including on forwarded emails, MUST record the response only on a deliberate confirm action (never on a mere page load or prefetch), and MUST be valid only while the request is open and for the round in which the email was sent. It MUST reveal nothing about the person or policy when invalid.
- **FR-012**: A person MUST confirm at most once per round per covered document. A repeat confirmation is a no-op that returns the existing response.
- **FR-013**: Only the audience member MUST be able to confirm for themselves in the app and API. In-person recording and email-link confirmation are the only other routes.
- **FR-014**: For a policy pack, a person's overall status MUST be Confirmed only when every covered document is confirmed, and per-document status MUST be available to owners.

**In-person briefings**

- **FR-015**: Managers of a group MUST be able to record in-person responses, one by one or via CSV (up to 2,000 rows, `email` and optional `date`), only for members of groups they manage, including when the request goes to Everyone.
- **FR-016**: Rows that match no workspace user, or a user outside the manager's groups, MUST be reported back and skipped.
- **FR-017**: In-person responses MUST store the recorder and the briefing date (default today). The briefing date MUST NOT be in the future.

**Changes and rounds**

- **FR-018**: Ask everyone again MUST start a new round: earlier responses are kept, all audience members become outstanding, and each gets one new email.
- **FR-019**: Edits to a covered document during an open request MUST NOT start a round or change existing responses.

**Records and retention**

- **FR-020**: Once given, a response MUST NOT be editable or deletable by any user, including owners and admins, through any feature. Responses MUST be retained for seven years, even if the document is archived or deleted, the person leaves, or the request is withdrawn.
- **FR-021**: Each response MUST record who, when, method, round, which document and which version was confirmed.
- **FR-022**: Withdrawing a request MUST remove it from banners, lists, reminders, links and the normal Report, and MUST write an audit event, while retaining its responses under FR-020.

**Reporting and privacy**

- **FR-023**: Owners and workspace admins MUST see the Report tab with every audience member's status, response time, method, recorded by, typed name, IP address and browser for the current round, and collapsed earlier rounds, filterable by status, group and method.
- **FR-024**: All other users who can read the document MUST see only their own status and the overall progress. Other people's names, statuses and device data MUST NOT be exposed in any view, API response or live update to them.
- **FR-025**: Progress ("212 of 260 confirmed") MUST show on the banner and Report tab and update live.
- **FR-026**: Owners MUST be able to start an evidence export that is built in the background and emailed as a download link, containing a spreadsheet (see User Story 4) and the policy PDF as it reads at export time. Spreadsheet cells MUST be safe against spreadsheet formula injection from typed names and other user-supplied text.
- **FR-027**: Suspended and deleted users MUST show as "Left the workspace", drop out of the outstanding count and keep responses.

**Email, reminders and notifications**

- **FR-028**: The request and reminder emails MUST be one design with: owner's message, due date, first 600 characters of the policy, Open policy and Acknowledge. The subject is "Please confirm: <title> (due <date>)".
- **FR-029**: Reminders MUST go to outstanding people 3 days before the due date, on the due date and weekly after, at most one per person per day per request, exactly once per slot even if the scheduler repeats.
- **FR-030**: Requests MUST close automatically 30 days after the due date or when an owner closes them. Emails are always sent to outstanding audience members regardless of notification preferences. In-app and chat notifications ("acknowledgement requested") MUST respect user notification settings.
- **FR-031**: Owners MUST be able to nudge all outstanding people, subject to FR-029's daily limit.

**Administration and rollout**

- **FR-032**: A workspace preference (default on) MUST allow admins to turn the feature off, which hides banners and stops reminders and emails but keeps all data. A server-level flag MUST gate staged rollout. The feature is available to Business and Enterprise plans and all self-hosted editions.
- **FR-033**: Events MUST be recorded for create, update, confirm (with method), in-person recording, ask again, close, withdraw and export, and shown in the admin audit log.
- **FR-034**: The same list, view and confirm capabilities MUST be available to API clients and to the assistant (MCP) interface under identical rules and permissions. The email link endpoint MUST be rate-limited.

### Key Entities

- **Acknowledgement request**: A policy owner's ask on one document (optionally with nested documents): audience definition, message, due date, typed-name rule, round number, open/closed/withdrawn state.
- **Audience member**: A person in a request's audience, with how they were added (individually, via group, Everyone).
- **Response**: An immutable record that a person confirmed a document in a round: method (app, email, in person), time, recorder, typed name, briefing date, IP address, browser, and document version.
- **Round**: A cycle of a request. Ask everyone again starts a new one.
- **Evidence export**: A ZIP of the spreadsheet and policy PDF produced for auditors.
- **Reminder slot**: A scheduled reminder point, used to guarantee one reminder per slot.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A frontline user on a phone with no session completes a confirmation from the email in under 60 seconds.
- **SC-002**: A policy owner who is not an admin starts a request in under 2 minutes without help.
- **SC-003**: 100% of confirmations show who, when, method and version. Zero responses are edited or lost by any user action, including withdrawal and deletion of the document.
- **SC-004**: Non-owners can never see other people's acknowledgement status or device data (zero leaks in testing across views, API and live updates).
- **SC-005**: No person receives more than one reminder per day per request, and none after confirming.
- **SC-006**: Progress updates appear for people viewing the document within 5 seconds of a confirmation.
- **SC-007**: Exports for a 10,000-person request finish within 10 minutes, and the file matches the Report tab row for row.
- **SC-008**: Prefetching or scanning an email link records zero confirmations.
- **SC-009**: At GA, 3 of 4 design partners run their annual policy cycle in Outline and the Tallis auditor accepts the export without rework.
- **SC-010**: At least 40% of confirmations in frontline workspaces come from email.

## Assumptions

- **Withdraw versus retention (PRD conflict resolved)**: The PRD says withdrawing "removes the request together with its responses" while also saying nobody may delete a response and records stay seven years. Immutability and retention win: withdrawal hides the request and revokes request-only access, but keeps responses and the audit trail, available to admins.
- **Email link (PRD hazard resolved)**: The PRD records a response on a plain page load of a never-expiring, forwardable link. Mail scanners would acknowledge on people's behalf, and a forwarded link would attest for someone else silently. This spec requires a deliberate confirm action, ties links to the request and round, and shows the intended recipient with "This isn't me". Forwarding to a shared mailbox still lets another person confirm as the recipient, as the PRD requires. It is accepted as attestation (not an e-signature) and flagged by method and device in the report. Owners can require a typed name to reduce this.
- **Privacy**: The PRD's "info" and live update data would expose all responses to anyone who can read the document, contradicting its private-by-default goal. This spec limits it to owners and admins.
- **Export scope**: The export covers all rounds, with a round and version column, so auditors can match evidence to versions. The PRD's current-round-only export could not show earlier confirmations.
- **Everyone**: new workspace members joining during an open request are added, as with groups.
- **Closing on document changes**: archiving, unpublishing, deleting or moving the document out of reach closes the request.
- **Ask again for links**: Email links from before a new round do not confirm the new round.
- **Retention and privacy law**: Seven-year retention is applied even to deleted users' records. Handling of personal-data erasure requests is deferred to legal review.
- **Rate limits and transactional email**: Request emails are treated as transactional and ignore marketing-style unsubscribes.
- **Quizzes, e-signatures, GRC integrations, Teams/Slack reminders, translation of excerpts and "re-ask only those older than N months"** are out of scope for 1.15.
- Group managers are users with the Manager role in a group.
- Dates are shown in each user's locale and time zone, and reminder slots are computed in UTC.
