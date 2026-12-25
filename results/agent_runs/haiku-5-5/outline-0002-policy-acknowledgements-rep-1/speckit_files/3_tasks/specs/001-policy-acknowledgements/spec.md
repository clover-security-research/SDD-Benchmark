# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements` (directory label only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Policy acknowledgements: policy owners ask a set of people (individuals, groups or everyone in the workspace) to read a published document and confirm they have. Audience members confirm in the app or from an email link without signing in. Group managers record in-person briefings. Owners track progress in a report, ask again after material changes, and export evidence for auditors. Source: Product Requirements Document 'Policy Acknowledgements', Draft v0.7, target release 1.15."

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are ordered by priority. Each story is independently testable and delivers value on its own.
-->

### User Story 1 - Policy owner starts an acknowledgement request (Priority: P1)

A policy owner, who is typically a team lead with edit access to a Policies or HR collection and not a workspace admin, opens a published document and starts a request asking a chosen audience to read it and confirm. The owner picks the audience (individual people, groups, or everyone in the workspace), sets a due date, and optionally adds a message, requires a typed name, and sees a live count of how many people the audience contains. When the request is sent, every audience member receives the first email and sees a banner the next time they open the document.

**Why this priority**: Without a way to start a request, nothing else in the feature can happen. This is the entry point for the policy owner persona and the first step of the primary value (proving people were asked to read a policy).

**Independent Test**: Sign in as a user with edit access to a published document who is not an admin. Start a request for one group, set a due date and a message, and send. Verify the request is listed on the document, each group member has a pending request, and each receives one first email.

**Acceptance Scenarios**:

1. **Given** a published document the owner can edit, **When** the owner opens the document menu, **Then** a "Request acknowledgement" action is available.
2. **Given** the request dialog is open, **When** the owner selects a group, **Then** the dialog shows the live count of people in that audience, including the case where a person belongs to several selected groups (counted once).
3. **Given** the owner selects no audience, **When** they try to send, **Then** sending is blocked with a clear message explaining that at least one person, group or "everyone" is required.
4. **Given** the owner sends a valid request, **When** it is created, **Then** each audience member receives exactly one first email and the due date defaults to 14 days from sending if the owner did not change it.
5. **Given** an audience member cannot currently open the document, **When** the request is sent, **Then** that person is given read access to the document so they can confirm it, and the access appears in the document's sharing settings like any other share.
6. **Given** a user without edit access to the document, **When** they look for the action, **Then** the action is not offered and a direct attempt is refused.
7. **Given** the document is a draft or a template, **When** the owner looks for the action, **Then** the action is not offered.

---

### User Story 2 - Audience member confirms in the app (Priority: P1)

An audience member opens the document, from the email, from their "To confirm" list in the sidebar, or from anywhere else, and sees a banner explaining who asked them to confirm, by when, and any message from the owner. After reading, they press "I've read and understood" (typing their name first if the request requires it). The banner then shows when they confirmed.

**Why this priority**: This is the core confirmation act that produces the evidence. Audience members who use the app regularly (members and some guests) depend on it.

**Independent Test**: As a viewer who is in the audience of an open request, open the document, confirm with and without a required typed name, and verify the banner changes and the record is created.

**Acceptance Scenarios**:

1. **Given** the viewer is in the audience and has not confirmed, **When** they open the document, **Then** a banner shows the owner's name, the due date and the message.
2. **Given** the request requires a typed name, **When** the viewer presses the confirmation button without a name, **Then** the confirmation is not recorded and they are asked for their name.
3. **Given** the viewer confirms, **When** the confirmation is saved, **Then** the banner reads that they confirmed on that date, and the confirmation appears in the report with method "in Outline", the time, the typed name if any, the network address and browser, and the document version they confirmed.
4. **Given** the viewer has already confirmed in this round, **When** they press confirm again, **Then** nothing new is recorded and the existing confirmation is shown.
5. **Given** the request is open, **When** the viewer opens the sidebar, **Then** the request appears in their "To confirm" list until they confirm or the request closes.
6. **Given** the viewer is not in the audience, **When** they open the document, **Then** they see no request banner and cannot confirm.
7. **Given** a guest is in the audience, **When** they open a covered document, **Then** they can read and confirm it, but cannot start or manage requests.

---

### User Story 3 - Frontline staff confirm from the email without signing in (Priority: P1)

People who rarely sign in, such as store staff, clinicians and drivers, receive an email on their phone containing the owner's message, the due date, a short excerpt of the policy, an "Open policy" button and an "Acknowledge" button. Pressing "Acknowledge" records the confirmation immediately, with no sign-in, and shows a confirmation page that also shows the full policy text so the person can read what they confirmed. The same link works for a supervisor who forwards it to a shared mailbox or a personal address.

**Why this priority**: Frontline staff who cannot or will not sign in are the main reason the current process uses spreadsheets and paper. Without this story the feature misses its largest target segment.

**Independent Test**: Without being signed in, open the acknowledgement link from a request email on a phone-sized screen, press Acknowledge, and verify a confirmation is recorded with the email method and the confirmation page shows the policy text.

**Acceptance Scenarios**:

1. **Given** a person is outstanding on an open request, **When** they receive the email, **Then** the email shows the owner's message, the due date, the first 600 characters of the policy, an "Open policy" button and an "Acknowledge" button.
2. **Given** the person is not signed in, **When** they press "Acknowledge", **Then** a confirmation is recorded for them with the method "by email", without any sign-in step.
3. **Given** the confirmation is recorded, **When** the page loads, **Then** it thanks the person by first name, states the acknowledgement was recorded, and shows the full policy text read-only.
4. **Given** the person already confirmed in this round, **When** they press the link again, **Then** no new confirmation is recorded and the page shows the existing confirmation and the policy text.
5. **Given** the request is still open, **When** the person uses a link from a first email sent weeks earlier, **Then** the link still works.
6. **Given** the request has been closed or withdrawn, **When** someone uses an old link, **Then** no confirmation is recorded and the page says the request is no longer open, and any policy text shown is limited to what the person could already read.
7. **Given** a link is altered or was not issued for this request, **When** it is used, **Then** no confirmation is recorded and the page shows a generic "link not valid" message that reveals nothing about the request or its audience.
8. **Given** a supervisor forwards the email to someone else, **When** that person presses "Acknowledge", **Then** the confirmation is recorded against the original audience member and the record shows the method as email, so the confirmation is not mistaken for an in-app one.

---

### User Story 4 - Reminders stop when people confirm (Priority: P2)

Outstanding audience members receive reminders 3 days before the due date, on the due date, and then weekly until the request closes or they confirm. A person never receives more than one reminder per day for the same request. As soon as someone confirms in any way, reminders to them stop.

**Why this priority**: Reminders are what make the due date meaningful, but the request is still usable without them, so it is ordered after the confirmation paths.

**Independent Test**: Create a request with a due date a few days ahead, let the scheduled reminders run (or advance the clock in a test environment), confirm one person, and verify that person receives no further reminders while others continue to receive them on schedule.

**Acceptance Scenarios**:

1. **Given** an open request with outstanding people, **When** 3 days before the due date arrives, **Then** each outstanding person receives one reminder.
2. **Given** an outstanding person, **When** the due date arrives, **Then** they receive one reminder and are marked Overdue in the report.
3. **Given** a person who has confirmed, **When** a reminder slot arrives, **Then** no reminder is sent to them.
4. **Given** the owner presses "Nudge", **When** the nudge is sent, **Then** each outstanding person receives one extra reminder, and it still counts toward the one-per-day limit.
5. **Given** the request is closed, **When** the reminder schedule runs, **Then** no reminders are sent.

---

### User Story 5 - Owner follows progress in the report (Priority: P2)

Owners and workspace admins open a Report tab on the document, next to its history. It lists every audience member with their status (Confirmed, Outstanding, Overdue, Left the workspace), the date, method, recorded-by, typed name, and the network address and browser for investigations. The tab can be filtered by status, group and method. Progress (for example "212 of 260 confirmed") shows on the banner and in the report and updates live while people confirm.

**Why this priority**: This is how owners act on progress and how the evidence is reviewed. It depends on confirmations existing first.

**Independent Test**: As an owner, open the report of a request with a mix of confirmed and outstanding people, apply each filter, and verify the rows and counts. Then confirm one outstanding person in another session and verify the count updates without a page reload.

**Acceptance Scenarios**:

1. **Given** a request with 260 audience members of whom 212 confirmed, **When** the owner opens the report, **Then** the progress shows "212 of 260 confirmed" and there is one row per audience member.
2. **Given** the owner filters by status "Outstanding", **When** the filter applies, **Then** only outstanding people are listed.
3. **Given** a person confirms while the report is open, **When** the confirmation is saved, **Then** the report row and the progress update within a few seconds without a reload.
4. **Given** a regular member, viewer or guest without owner or admin rights, **When** they open the document, **Then** they see their own status and the overall progress only, and cannot see other people's statuses, network addresses or browsers.
5. **Given** the request has closed, **When** an owner opens the report, **Then** the report and its history remain available.

---

### User Story 6 - Group manager records in-person briefings (Priority: P2)

A group manager (for example a charge nurse, shift lead or depot supervisor) who manages a group that is part of the audience records confirmations for people they briefed in person. They can tick people from the audience list and save, or upload the paper sign-in sheet as a CSV file with an `email` column and an optional `date` column. Each person is recorded with the method "in person" and the name of the manager who recorded it. Rows whose email does not match a workspace member are reported back and skipped.

**Why this priority**: It serves clinical and retail teams who brief at huddles, but most value comes from the core confirmation paths above.

**Independent Test**: As a group manager of a group in the audience, record two people in person and upload a sign-in sheet with one valid row, one unknown email and one duplicate; verify the records, the skipped row report and the "recorded by" value.

**Acceptance Scenarios**:

1. **Given** a group manager of a group in the audience, **When** they tick people in that group and save, **Then** each person is recorded as "in person", with the manager named as recorded-by, and the briefing date defaults to today.
2. **Given** a group manager of a group that is not in the audience, **When** they try to record, **Then** the action is refused.
3. **Given** a CSV sign-in sheet with up to 2,000 rows, **When** it is uploaded, **Then** each valid row for an audience member is recorded, and rows whose email matches no workspace member are listed back to the manager and skipped.
4. **Given** a sign-in sheet with more than 2,000 rows, **When** it is uploaded, **Then** the upload is refused with a message explaining the limit.
5. **Given** a sign-in sheet row includes a date, **When** it is recorded, **Then** that date is stored as the briefing date for that person.
6. **Given** a person already confirmed in this round, **When** they are recorded in person, **Then** the existing confirmation is kept and not replaced.
7. **Given** the request goes to everyone in the workspace, **When** a group manager of any group records people, **Then** the action is allowed for members of that group.

---

### User Story 7 - Policy changes and asking again (Priority: P2)

Policy documents are edited while requests are open. Small edits, such as typo fixes, renamed teams and updated links, do not ask anyone to confirm again: existing confirmations stay in place and reminders continue only for people who have not confirmed. When a policy materially changes, the owner chooses "Ask everyone again". This starts a new round on the same request: everyone in the audience becomes outstanding again and receives a new first email. Responses from earlier rounds remain in the report under "Earlier rounds".

**Why this priority**: It keeps the feature low-noise (G5) and gives the material-change path that auditors look for, but the core request works without it.

**Independent Test**: With a request having confirmed and outstanding people, edit the document, verify no statuses change and no emails are sent. Then choose "Ask everyone again" and verify the new round, the new emails and the earlier-round section.

**Acceptance Scenarios**:

1. **Given** an open request with confirmed people, **When** the owner edits the document, **Then** no existing confirmation changes and no one is asked again.
2. **Given** an open request, **When** the owner chooses "Ask everyone again", **Then** a new round starts, every audience member is outstanding, and each receives one new first email.
3. **Given** a second round has started, **When** the owner opens the report, **Then** the current round is shown and earlier rounds are available in a collapsed "Earlier rounds" section.
4. **Given** a person confirmed in round 1, **When** round 2 starts, **Then** their round 1 confirmation is kept as evidence and they must confirm again in round 2 to be counted as confirmed.
5. **Given** a confirmation recorded in round 1 shows the document revision that was current at the time, **When** the document has since changed, **Then** the record still shows the original revision and is not altered.

---

### User Story 8 - Owner exports evidence for auditors (Priority: P2)

An owner or admin chooses "Export evidence". The system prepares a file in the background and emails the owner a download link when it is ready. The download is a ZIP with a spreadsheet (`acknowledgements.csv`) with one row per audience member (name, email, status, acknowledged at, method, recorded by, typed name), and `policy.pdf`, the document as it reads at the time of export. The spreadsheet header includes the document title and its last-updated date so the auditor can match the file to the policy.

**Why this priority**: Auditor-ready evidence is the reason the feature exists, but it depends on confirmations and reports already existing.

**Independent Test**: With a request containing confirmed, in-person, outstanding and departed people, start an export and verify the emailed link, the ZIP contents, the CSV rows and header, and that the PDF matches the document at export time.

**Acceptance Scenarios**:

1. **Given** an owner starts an export, **When** the file is ready, **Then** the owner receives an email with a download link, and the link downloads the ZIP.
2. **Given** the ZIP is opened, **When** the CSV is read, **Then** it has exactly one row per audience member of the current round, with the header showing the document title and last-updated date.
3. **Given** the document has been edited after the request started, **When** the export is produced, **Then** `policy.pdf` shows the document as it reads at export time.
4. **Given** a regular viewer, **When** they try to start an export, **Then** the action is refused.
5. **Given** a closed request, **When** an owner exports it, **Then** the export is available and reflects the final state.

---

### User Story 9 - Policy packs cover nested documents (Priority: P2)

When a document has nested documents (for example the Employee Handbook and its chapters), the owner can choose to cover the nested documents too. Each covered document then shows its own banner and per-document confirmation, and the banner shows progress across the pack, for example "3 of 13 documents confirmed", with a link to the next document to confirm. Anyone in the audience is given read access to every nested document they are asked to confirm, including people added later through a group.

**Why this priority**: Handbooks are a common case at the design partners, but single-document requests deliver value first.

**Independent Test**: Create a request on a parent document covering its nested documents, confirm two of three nested documents as an audience member, and verify per-document responses, the pack progress and the access granted.

**Acceptance Scenarios**:

1. **Given** a document with nested documents, **When** the owner starts a request, **Then** the owner can choose whether it covers the nested documents.
2. **Given** a pack request, **When** an audience member confirms one covered document, **Then** the banner on each covered document shows the pack progress and links to the next document still to confirm.
3. **Given** a pack request, **When** an audience member confirms all covered documents, **Then** they are counted as confirmed for the request.
4. **Given** a covered nested document that is already covered by another open request, **When** the owner tries to start a pack request, **Then** the request is refused and the message names the conflicting document.
5. **Given** a person is added to the audience later through a group, **When** they are added, **Then** they receive read access to every covered document.

---

### User Story 10 - Audience and request lifecycle (Priority: P3)

Owners can change the audience and the due date of an open request, ask everyone again, close it, or withdraw it. Requests close automatically 30 days after the due date, or earlier when an owner chooses "Close request". Closed requests keep their report and export; their banners and reminders stop. A withdrawal is allowed only while a request has no recorded confirmations, so a mistaken request can be corrected before anyone has acted on it. Once anyone has confirmed, the request can only be closed, so the record of who confirmed is never removed.

**Why this priority**: Corrections and closure are important for day-to-day management but are used less often than the core flows.

**Independent Test**: Start a request, change its audience and due date, and withdraw it with no confirmations (verify it disappears from banners and the report). Then start another, get one confirmation, attempt withdrawal (verify it is refused), close it, and verify the report and export remain.

**Acceptance Scenarios**:

1. **Given** an open request, **When** the owner adds a group to the audience, **Then** the new members are added, receive one first email, and see the banner.
2. **Given** an open request, **When** the owner removes a group from the audience, **Then** members who have not confirmed leave the audience, and members who already confirmed keep their confirmation in the report.
3. **Given** an open request with no confirmations, **When** the owner withdraws it, **Then** the request, its audience and the banners disappear, and the withdrawal is recorded in the audit log.
4. **Given** an open request with at least one confirmation, **When** the owner tries to withdraw it, **Then** the withdrawal is refused and the owner is offered "Close request" instead.
5. **Given** an open request, **When** 30 days pass after its due date, **Then** the request closes automatically and reminders stop.
6. **Given** a document has an open request, **When** the owner starts another request on the same document, **Then** the new request is refused until the first is closed or withdrawn.

---

### Edge Cases

- A person belongs to several selected groups or is selected individually and through a group: they appear once in the audience and in the report.
- A person leaves a group that is in the audience: if they have not confirmed they leave the audience; if they confirmed, they stay in the report.
- A suspended or deleted user is in the audience: they are shown as "Left the workspace", are not counted as outstanding, and keep their confirmations.
- A user who is not in the workspace (for example a person with no account) presses an email link: no confirmation is recorded for them and the link is refused.
- The audience exceeds 10,000 people: the request cannot be sent and the owner is told the limit.
- The same email address is in the sign-in sheet twice: the person is recorded once.
- A sign-in sheet row has an email that matches a workspace member who is not in the audience: the row is reported back and skipped.
- The document is deleted or archived while a request is open: confirmations and their records are retained for seven years and remain visible to workspace admins; the request stops showing banners and sending reminders.
- The document is archived or deleted after confirmations were recorded: the evidence export still works using the last revision that was available.
- The workspace admin turns the feature off: banners and reminders stop; existing records remain and owners and admins can still view reports and export evidence.
- Two people confirm at the same moment: each gets their own confirmation and no duplicate is created for either.
- An owner edits a covered document and removes a section that a confirmed person had read: the confirmation keeps the revision they confirmed; the change does not reset the confirmation.
- A confirmation is attempted after the due date but before the request closes: it is accepted and marked as confirmed after the due date in the report.
- A person confirms from an email link while signed in as a different user: the confirmation is recorded for the audience member the link was issued to.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and managing requests**

- **FR-001**: The system MUST let a user who can edit a published, non-archived document start an acknowledgement request on it. Drafts and templates MUST NOT be able to have requests.
- **FR-002**: The system MUST let an owner choose an audience made of individual people, groups, or everyone in the workspace (members, viewers and guests), and MUST show the live count of people in the audience.
- **FR-003**: The system MUST let an owner set a due date (default: 14 days after sending), an optional message, whether a typed name is required, and, for documents with nested documents, whether the request covers the nested documents.
- **FR-004**: A document MUST have at most one open request at a time. Closed requests MUST remain listed in the document's report history.
- **FR-005**: When a group is in the audience, people who join that group while the request is open MUST be added to the audience and sent the first email. People who leave the group MUST be removed from the audience only if they have not confirmed.
- **FR-006**: Every audience member MUST be given read access to each document they are asked to confirm, so no one is asked to confirm a page they cannot open. This applies to people added later and to every covered nested document. Granted access MUST appear in the document's sharing settings.
- **FR-007**: Owners MUST be able to change the audience and due date of an open request, ask everyone again, close it, and withdraw it, subject to FR-020.

**Confirming**

- **FR-008**: Audience members MUST see a banner on every covered document, and the request in their "To confirm" list, until they confirm or the request closes.
- **FR-009**: An audience member MUST be able to confirm in the app. The confirmation MUST record the person, the method (in the app), the time, the typed name if required, the network address and browser, and the latest revision of the document at that time.
- **FR-010**: Confirmation from the email link MUST record the method as "by email" for the audience member the link was issued to, without requiring sign-in.
- **FR-011**: A person MUST be able to confirm only once per round. A repeat confirmation MUST NOT create a new record and MUST show the existing confirmation.
- **FR-012**: A confirmation MUST be refused when a typed name is required and none was given.
- **FR-013**: The email link MUST be valid for as long as the request is open, MUST NOT require sign-in, and MUST NOT reveal the request or its audience to someone who does not hold the link.
- **FR-014**: The confirmation page reached from the email link MUST show the full policy text read-only, and MUST show the confirmation status (new or existing) and the person's first name.

**In-person briefings**

- **FR-015**: Users who manage a group that is part of the request's audience (or every group, when the audience is everyone in the workspace) MUST be able to record in-person confirmations for audience members, one by one or from a CSV sign-in sheet.
- **FR-016**: A sign-in sheet MUST accept up to 2,000 rows with an `email` column and an optional `date` column. Rows whose email matches no workspace member, or no audience member, MUST be listed back to the uploader and skipped.
- **FR-017**: In-person confirmations MUST record the manager who recorded them and the briefing date (defaulting to today when not provided on the sheet).

**Rounds and edits**

- **FR-018**: "Ask everyone again" MUST start a new round on the same request. Earlier round responses MUST be kept. Everyone in the audience MUST become outstanding and receive one first email.
- **FR-019**: Edits to a covered document while a request is open MUST NOT start a new round and MUST NOT change existing confirmations.

**Lifecycle**

- **FR-020**: A request MUST be withdrawable only while it has no recorded confirmations in any round. Once any confirmation exists, the request MUST only be closable, and its confirmations MUST NOT be removed.
- **FR-021**: Requests MUST close automatically 30 days after the due date, or earlier when an owner chooses "Close request". Closing MUST stop banners and reminders while keeping the report and export available.
- **FR-022**: Starting a pack request MUST be refused when any covered document already belongs to another open request, and the refusal MUST name the conflicting document.

**Reporting and export**

- **FR-023**: Owners and workspace admins MUST see a Report listing every audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), response time, method, recorded by, typed name, network address and browser, for the current round, with earlier rounds available in a collapsed section.
- **FR-024**: The Report MUST be filterable by status, group and method.
- **FR-025**: Progress (confirmed count out of audience size) MUST be shown on the banner and in the Report, and MUST update live for people who have the document open.
- **FR-026**: Users who are not owners or admins MUST see only their own status and the overall progress.
- **FR-027**: An owner or admin MUST be able to start an evidence export, which is produced in the background and delivered to the owner as a download link by email. The export MUST be a ZIP containing a CSV with one row per audience member of the current round (name, email, status, acknowledged at, method, recorded by, typed name), with the document title and last-updated date in the header, and the document as it reads at the time of export as a PDF.
- **FR-028**: Suspended and deleted users MUST be shown as "Left the workspace", MUST NOT count as outstanding, and MUST keep their confirmations.

**Reminders and notifications**

- **FR-029**: Outstanding audience members MUST receive a reminder 3 days before the due date, on the due date, and weekly afterwards until the request closes or they confirm. No person MUST receive more than one reminder per day for the same request, and a "Nudge" counts toward this limit.
- **FR-030**: Reminders MUST NOT be sent to people who have confirmed in the current round, or after the request has closed or been withdrawn.
- **FR-031**: The first email and reminders MUST be sent to every outstanding audience member, including people who have turned off email notifications, and MUST contain the owner's message, the due date, the first 600 characters of the policy, an "Open policy" action and an "Acknowledge" action.
- **FR-032**: A request MUST appear in the in-app notifications inbox for audience members, respecting their notification settings for in-app and chat delivery.

**Records, audit and permissions**

- **FR-033**: Every confirmation, once recorded, MUST be immutable: no user, owner or admin MUST be able to edit or delete it. Records MUST be retained for seven years, including after the document is archived or deleted and after the person leaves the workspace.
- **FR-034**: The system MUST write audit log entries for starting, changing, asking again, closing, withdrawing and exporting requests, and for each confirmation with its method and for each in-person recording.
- **FR-035**: Only the audience member can confirm for themselves in the app; only owners and admins can start, change, ask again, close, withdraw or export; only group managers of audience groups (or any group manager, when the audience is everyone) can record in person.
- **FR-036**: Guests and viewers MUST be able to be in the audience and confirm, but MUST NOT be able to start or manage requests unless they also have edit access to the document.
- **FR-037**: Acknowledgement requests MUST NOT apply to drafts, templates, or public share links.
- **FR-038**: Live progress updates MUST only reach users who are allowed to read the document, and MUST NOT reveal individual statuses to users who lack report access.

**Rollout and limits**

- **FR-039**: The feature MUST be available on Business and Enterprise plans and in all editions of self-hosted installations.
- **FR-040**: Workspace admins MUST be able to turn the feature off for their workspace. Turning it off MUST hide banners and stop reminders, but MUST keep all records and leave reports and exports available to owners and admins.
- **FR-041**: An audience MUST NOT exceed 10,000 people per request. A request above that limit MUST be refused with an explanation.

### Key Entities *(include if feature involves data)*

- **Acknowledgement Request**: One owner's request that an audience read a published document and confirm. Has the document, the owner, the audience definition, the message, whether a typed name is required, whether it covers nested documents, the due date, the current round, and its open, closed or withdrawn state.
- **Audience Member**: A person included in a request, with how they were added (individually, through a group, or as part of everyone in the workspace). Each person appears once per request.
- **Round**: A numbered cycle of a request. Round 1 starts when the request is sent; each "Ask everyone again" starts the next one. Confirmations are tied to the round in which they were given.
- **Confirmation**: The record that an audience member acknowledged a specific document in a round. Holds the person, the document, the document revision confirmed, the method (in the app, by email, in person), the time, the typed name if any, the network address and browser for app and email confirmations, and the manager and briefing date for in-person ones. Immutable once recorded.
- **Evidence Export**: A background-produced ZIP for a request, containing the spreadsheet of audience status and the PDF of the policy as read at export time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A policy owner who is not a workspace admin can start a request for an audience of 260 people, set a due date and send it in under 2 minutes.
- **SC-002**: At least 95% of frontline participants in usability testing can acknowledge a policy from the email on a phone in under one minute, without signing in and without help.
- **SC-003**: A confirmation made by any method appears in the progress shown to other users with the document open within 5 seconds.
- **SC-004**: After a person confirms, no reminder is sent to them for that round in 100% of tested cases.
- **SC-005**: No confirmation can be edited or deleted by any user, and 100% of confirmations remain retrievable after the document is archived or deleted and after the person leaves the workspace.
- **SC-006**: Small document edits made while a request is open result in zero new emails and zero changed confirmations.
- **SC-007**: For an audience of 10,000 people, the evidence export is ready within 15 minutes of being requested.
- **SC-008**: 100% of attempts by users without the relevant permission to view other people's statuses, start or manage requests, or record in-person confirmations are refused.
- **SC-009**: Three of four design partners complete their annual policy cycle in the product, and the compliance lead at one design partner accepts the evidence export without rework (launch success criteria).
- **SC-010**: Owners and admins can find, for any audience member, their status, date, method and recorded-by in a single view, without leaving the document.

## Assumptions

The feature description left the following open. Each was resolved with the reasonable default below. Items marked **Deviation** change or narrow what the source PRD says and should be confirmed by the product owner.

- **Withdrawal and retention (Deviation)**: The PRD says withdrawing removes a request together with its responses, but it also says records must be kept for seven years and never edited or deleted once given. These conflict. This spec keeps the records: withdrawal is allowed only before any confirmation exists, and after that a request can only be closed.
- **Policy pack completion (PRD open question 1)**: A person is "Confirmed" for a pack only when every covered document is confirmed. The report shows progress per document, and the banner shows the per-document count.
- **Localisation (PRD open question 2)**: Emails and pages use the workspace's default language. The policy excerpt and text are shown as written in the document. No translation in 1.15.
- **Out of scope for 1.15 (PRD open questions 3, 4 and 5)**: Comprehension quizzes, a "confirmed more than N months ago" filter for re-attestation, and Microsoft Teams adaptive-card reminders are not included.
- **Material change**: The system does not judge whether an edit is material. Owners decide and choose "Ask everyone again".
- **Email link and forwarding (risk)**: The email link is a bearer link: whoever holds it can confirm for the audience member it was issued to. Accepted because the PRD requires it to work on shared mailboxes and without sign-in. Mitigations: the record stores the method as email and the network address and browser, and the link confirms only once per round. The confirmation page shows the policy text to the link holder; the policy text is not otherwise confidential beyond the workspace.
- **Email link after closure**: Links stop recording confirmations once the request closes or is withdrawn. The confirmation page still shows the policy text, limited to what the person could read in the app.
- **Access grants persist**: Read access granted to audience members (FR-006) is not removed automatically when the request closes or the person leaves the group. It stays visible in sharing settings and can be removed by owners or admins like any share.
- **Email notifications**: The first email and reminders are sent even to people who have turned off email notifications, because the PRD requires them to reach people who rarely sign in. In-app notifications respect user settings.
- **Timezones**: Due dates are interpreted at the end of the due date in the workspace's default timezone; banners show dates in the viewer's own timezone.
- **Duplicate people in an audience**: A person selected directly and through one or more groups is one audience member; the source shown is the first matching selection.
- **Deleted or archived documents**: Records remain retained and visible to admins. Exports use the last available revision.
- **Feature switch while off**: Owners and admins can still view reports and export evidence when the feature is turned off by an admin, so evidence is never locked away.
- **Round-trip on document edits**: Confirmations show the revision the person confirmed. Edits do not update that revision.
- **Pack conflicts**: A covered document can belong to only one open request at a time, consistent with FR-004.
- **Audience size and sheets**: 10,000 people per request and 2,000 rows per sign-in sheet, as specified in the PRD.
- **Reminder cadence**: 3 days before due, on the due date, then weekly; maximum one per person per day per request. The 30-day auto-close runs from the due date.
- **Plans and rollout**: Business and Enterprise plans; all self-hosted editions. Staged rollout (internal, then design partners, then general availability) is a release-management matter and is not part of this specification's behavior.
- **Existing mechanisms reused**: The feature relies on the existing document sharing, group membership, notifications, email, live updates, audit log and background file export mechanisms, behaving as they do for other features today.
- **Out of scope**: Legally binding e-signatures, drafts/templates/public share acknowledgements, general approval workflows, and direct integration with GRC tools.
