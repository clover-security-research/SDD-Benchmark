# Feature Specification: Policy Acknowledgements

**Feature Branch**: Not created by this step (no `before_specify` hook is configured in this repository)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) below" (PRD: "Policy Acknowledgements", Draft v0.7, target release 1.15)

## Overview

Owners of a published policy, procedure or handbook in Outline can ask a defined audience (individual people, groups, or everyone in the workspace) to read the document and confirm that they have. Each audience member confirms in the app, from a link in an email (without signing in), or is recorded as briefed in person by a group manager. Owners track progress, send reminders, ask people to confirm again after a material change, and export evidence (a CSV record plus the policy as a PDF) for auditors. Every confirmation is kept as an attestation that is never edited or deleted.

## Clarifications

### Session 2026-12-24

No interactive clarification was possible (the run is unattended). The points below were resolved with informed defaults and are recorded in the Assumptions section, marked **Decision**. Items that conflict inside the PRD are called out explicitly so that product can confirm them.

- Q: Should a policy pack count as confirmed only when every document is confirmed? → A: Yes. The request is "confirmed" for a person only when they have confirmed every covered document; per-document progress is shown as well (PRD §14.1, leaning "both").
- Q: Are email excerpts localized to the recipient's language? → A: No. The excerpt is shown in the document's language (PRD §14.2).
- Q: Are comprehension quizzes in this release? → A: No (PRD §3, §14.3).
- Q: Is an "only people who confirmed more than N months ago" re-attestation option in this release? → A: No; "Ask everyone again" always re-asks the whole audience (PRD §14.4).
- Q: Is Microsoft Teams adaptive-card reminder support in this release? → A: No (PRD §14.5).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner requests confirmation and staff confirm in the app (Priority: P1)

A policy owner (for example a team lead with edit access to a Policies collection, not a workspace admin) opens a published document, chooses **Request acknowledgement**, picks an audience, sets a due date and sends the request. Each audience member sees a banner on the document and can press **I've read and understood** to confirm. The owner can see that confirmation appear in the report.

**Why this priority**: This is the core loop. Without starting a request and recording a confirmation, no other part of the feature has value. It also replaces the spreadsheet-based process described in the PRD.

**Independent Test**: Start a request for one team on a published policy, sign in as a member of that team, confirm, and verify the confirmation is recorded with the time, method "in app" and the document revision that was read.

**Acceptance Scenarios**:

1. **Given** a published document and an edit-access user, **When** they open the request dialog, pick a team as the audience and a due date 14 days away, and send, **Then** the request is open, every audience member receives the first email, and the banner appears on the document for each of them the next time they open it.
2. **Given** an audience member viewing the document with an open request, **When** they press **I've read and understood**, **Then** the banner changes to show the date they confirmed, and the owner's progress count increases without a page reload.
3. **Given** a request that requires a typed name, **When** an audience member confirms, **Then** they must enter their name before the confirmation is accepted, and the typed name is stored with the confirmation.
4. **Given** an audience member who has already confirmed in the current round, **When** they press confirm again, **Then** nothing new is recorded and the existing confirmation is shown.
5. **Given** a user with only view access to the document, **When** they open the document, **Then** they can see and use the banner for their own confirmation, but they cannot see other people's status.

---

### User Story 2 - Frontline staff acknowledge from the email on a phone (Priority: P1)

A store employee, clinician or driver who rarely signs in receives the request email on a phone (or a supervisor forwards it to a shared mailbox). They tap **Acknowledge** and their confirmation is recorded immediately, without signing in to Outline. They then see a confirmation page with the policy text so they can read what they confirmed.

**Why this priority**: The PRD identifies frontline staff without laptops or passwords as the largest unmet need (Harbor & Pine, Meridian, Corvid). Without this path, those audiences will not confirm and the feature fails for them.

**Independent Test**: Send a request to a viewer who is signed out, open the email on a phone-sized browser, tap **Acknowledge**, and verify that the confirmation is recorded with the method "email" and the confirmation page shows the policy text.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member who is signed out, **When** they open the **Acknowledge** link in the email, **Then** their confirmation is recorded with method "email" and they see a confirmation page with their first name and the policy text, without being asked to sign in.
2. **Given** an audience member who already confirmed in the current round, **When** they open the link, **Then** the page shows that the confirmation already exists and shows the policy text, and no second confirmation is recorded.
3. **Given** a link from an email, **When** it is opened after the request was closed or withdrawn, **Then** no confirmation is recorded and the page says the request is no longer open, while still allowing the person to read the policy.
4. **Given** a link from a previous round, **When** it is opened after the owner asked everyone again, **Then** no confirmation is recorded for the new round and the page asks the person to use the most recent email.
5. **Given** a link that has been altered or was not issued for this audience member, **When** it is opened, **Then** nothing is recorded and the page shows a generic "link not valid" message that reveals no details about the request or the person.

---

### User Story 3 - Owner tracks progress and reviews the report (Priority: P2)

The owner (and workspace admins) open the **Report** tab for a document and see one row per audience member: status (Confirmed, Outstanding, Overdue, Left the workspace), response time, method, recorded-by, typed name, and the device details used for confirmation. They can filter by status, group and method, and send a one-off nudge to everyone still outstanding.

**Why this priority**: The owner's job is to know who is outstanding and to chase them. Privacy rules (G4) make this a protected view, so it is needed for the first real use but not for the first confirmation.

**Independent Test**: Create a request with five audience members, have two confirm (one in app, one by email), and verify the report shows the correct statuses, methods and device details, that filters work, and that a nudge reaches only the three outstanding people.

**Acceptance Scenarios**:

1. **Given** a request with audience members in several statuses, **When** the owner opens the Report tab, **Then** each audience member appears once with the correct status, response time and method.
2. **Given** the owner applies a status filter, **When** the list updates, **Then** only people with that status are shown.
3. **Given** the owner presses **Nudge**, **When** the nudge is sent, **Then** only audience members who are outstanding receive an extra reminder, and no confirmed person receives one.
4. **Given** a regular member who can read the document but is not an owner or admin, **When** they open the document, **Then** they see only their own status and the overall progress count (for example "212 of 260 confirmed"), never other people's names, methods or device details.
5. **Given** an audience member confirms while the owner has the Report tab open, **When** the confirmation is saved, **Then** the owner sees the row and the progress count update without reloading.

---

### User Story 4 - Group manager records briefings in person (Priority: P2)

A shift lead or charge nurse who briefed staff at a morning huddle records those people as acknowledged. They either tick names from the audience list, or upload the paper sign-in sheet as a CSV file with an email column and an optional date column. Each recorded confirmation shows that it was made in person and who recorded it.

**Why this priority**: The Meridian and Harbor & Pine requests depend on this path, but it only applies to groups that already have a request, so it follows the core loop.

**Independent Test**: As a group manager of a group in the audience, record two people in person and upload a sign-in sheet containing one valid and one unknown email; verify two in-person confirmations (one from the sheet with its briefing date), one reported and skipped row, and the recorder's name on each record.

**Acceptance Scenarios**:

1. **Given** a group manager of a group in the audience, **When** they tick two outstanding members and save, **Then** each of those members is recorded with method "in person", the recorder's name, and the briefing date (today by default).
2. **Given** a CSV sign-in sheet with up to 2,000 rows, **When** it is uploaded, **Then** each row whose email matches an audience member is recorded with the briefing date from the sheet (or today when the date is empty), and each row that does not match is listed back to the uploader and skipped.
3. **Given** a user who is not a manager of any group in the audience, **When** they try to record an in-person confirmation, **Then** the action is refused and nothing is recorded.
4. **Given** a sign-in sheet with more than 2,000 rows, **When** it is uploaded, **Then** the upload is refused with a message stating the limit, and nothing is recorded.
5. **Given** a person who already confirmed in the current round, **When** they are recorded in person, **Then** their existing confirmation is kept unchanged.

---

### User Story 5 - Owner exports evidence for auditors (Priority: P2)

The owner exports evidence for an audit. The export runs in the background and the owner receives an email with a download link when it is ready. The ZIP contains a CSV with one row per audience member (name, email, status, acknowledged at, method, recorded by, typed name) and a PDF of the policy as it reads at export time, with the document title and last-updated date in the CSV header.

**Why this priority**: Auditors are the reason the feature exists (SOC 2, ISO 27001, HIPAA, PCI DSS), and Tallis Payments needs an export it can accept without rework. It needs the report data from User Story 3 to exist first.

**Independent Test**: Export a closed request with a mix of confirmation methods, open the ZIP, and verify that each audience member appears once, the CSV header carries the title and last-updated date, and the PDF matches the policy text at export time.

**Acceptance Scenarios**:

1. **Given** a request with at least one audience member, **When** the owner starts an export, **Then** the export runs in the background and the owner receives an email with a download link when it is ready.
2. **Given** a completed export, **When** it is opened, **Then** the CSV contains exactly one row per audience member of the current round, and the PDF shows the policy content as it reads at export time.
3. **Given** an export is requested by a user who cannot edit the document and is not an admin, **When** the request is made, **Then** it is refused.
4. **Given** a closed request, **When** the owner exports it, **Then** the export is still available and includes the same data as when the request was open.
5. **Given** a covered document that has been archived or deleted since the request started, **When** the export is produced, **Then** the PDF shows the latest revision each person confirmed (a stored copy), and the CSV says that the document is no longer available.

---

### User Story 6 - Policy edits, rounds and reminders (Priority: P3)

While a request is open, the owner makes small edits to the policy (typo fixes, renamed teams, links). Existing confirmations remain, and reminders go only to people who have not yet confirmed. When the policy has changed materially, the owner chooses **Ask everyone again**, which starts a new round: everyone in the audience is outstanding again and gets a new email. Earlier rounds remain visible in the report under "Earlier rounds".

Reminders are sent 3 days before the due date, on the due date, and weekly after that, to outstanding people only.

**Why this priority**: This protects the integrity of the evidence and avoids noise (G5). It matters for the first annual cycle, not for the first request.

**Independent Test**: Open a request, edit the policy, confirm that existing confirmations and reminder recipients are unchanged; then ask everyone again and confirm that a new round starts with all audience members outstanding and earlier responses kept.

**Acceptance Scenarios**:

1. **Given** an open request with confirmed and outstanding people, **When** the owner edits the policy, **Then** no confirmation is changed, no new round is started and no new email is sent because of the edit.
2. **Given** an open request, **When** the owner chooses **Ask everyone again**, **Then** a new round starts, every audience member becomes outstanding, the first email goes to every audience member, and the earlier round's confirmations remain in the report under "Earlier rounds".
3. **Given** an outstanding person and the due date is 3 days away, **When** the reminder task runs, **Then** that person receives one reminder; a person who has confirmed receives none.
4. **Given** the due date passes, **When** reminders are due, **Then** outstanding people are shown as Overdue and receive a reminder on the due date and weekly afterwards.
5. **Given** a person who has already received a reminder today for the same request, **When** the reminder task runs again, **Then** they receive no second reminder that day.

---

### User Story 7 - Policy packs with nested documents (Priority: P3)

When a policy has nested documents (for example the Employee Handbook and its chapters), the owner can choose to cover the nested documents as well. Each audience member must confirm each covered document. The banner on each covered document shows progress across the pack (for example "3 of 13 documents confirmed") and links to the next document that is still outstanding for that person. Audience members who cannot open a covered document are given read access to it when they are added to the request, so nobody is asked to confirm a page they cannot open.

**Why this priority**: Handbooks are the largest use case in the PRD, but they depend on single-document requests working first.

**Independent Test**: Start a pack request on a handbook with three chapters for a team of two people, where one person cannot see one chapter; verify that the person gains read access to that chapter, that confirming all four documents marks the person complete, and that the banner counts are correct.

**Acceptance Scenarios**:

1. **Given** a document with nested documents, **When** the owner starts a request and chooses to cover nested documents, **Then** every nested document is covered by the same request and the audience must confirm each one.
2. **Given** an audience member who cannot read a covered document, **When** they are added to the request, **Then** they are given read access to that document, which the owner can see in the document's sharing panel.
3. **Given** a person who has confirmed some but not all covered documents, **When** they view any covered document, **Then** the banner shows the pack progress and the person's status is Outstanding for the pack.
4. **Given** a person who has confirmed every covered document, **When** the last one is confirmed, **Then** the person's status for the pack is Confirmed, and the owner's count includes them.

---

### User Story 8 - Owner closes or withdraws a request (Priority: P3)

The owner closes a request when it is complete, or it closes automatically 30 days after its due date. A closed request keeps its report and export, and banners and reminders stop. If a request was started by mistake (for example it was sent to everyone instead of one team, or with the wrong due date), the owner can withdraw it. A withdrawn request disappears from banners and reports and no longer sends reminders or accepts confirmations.

**Why this priority**: Important for tidiness and for the lifecycle of evidence, but the system works without it for the first cycle.

**Independent Test**: Close a request and verify banners and reminders stop while the report and export remain; withdraw a request and verify it disappears from banners, reports and the "To confirm" list, that its links stop working, and that an audit entry exists.

**Acceptance Scenarios**:

1. **Given** an open request, **When** the owner chooses **Close request**, **Then** banners and reminders stop, no new confirmations are accepted, and the report and export remain available.
2. **Given** a request whose due date passed 30 days ago, **When** the scheduled closing runs, **Then** the request is closed automatically.
3. **Given** an open request, **When** the owner withdraws it, **Then** it no longer appears in banners, in the "To confirm" list or in the report, its email links stop recording confirmations, and an audit entry records the withdrawal.
4. **Given** a withdrawn request, **When** a workspace admin looks at the audit log, **Then** the withdrawal and the earlier creation are visible, and the withdrawn responses are retained but not shown in normal views (see Assumption A6).

---

### Edge Cases

- A group in the audience gains a new member while the request is open: the new member joins the audience, is given read access to covered documents they cannot open, and receives the first email.
- A member leaves a group in the audience: if they have already confirmed, they remain in the audience and their confirmation is kept; if they have not confirmed, they are removed from the audience and stop receiving reminders.
- A person is suspended or deleted: they are shown as "Left the workspace", no longer count as outstanding, and their confirmations are kept for the audit record.
- A person is added to the audience through both a group and directly: they appear once and receive one email.
- The audience is "Everyone in the workspace": it includes members, viewers and guests who are active at the time the request is sent; people who join later are added as in a group change (they receive the first email).
- The audience exceeds 10,000 people: the request is refused with a message stating the limit.
- Two owners try to confirm or change the same request at the same time: exactly one open request exists per document, and a person's confirmation is recorded once per round even if they press the button twice quickly or open the email link twice.
- A policy is archived or moved while a request is open: the request stays on record; the document's banner and reminders continue only while the document can still be opened by the audience.
- The workspace turns the feature off: banners are hidden and reminders stop, but all data is kept and nothing is deleted.
- The email link is opened by a mail scanner or link preview before the person reads the email: this can record a confirmation that the person did not intend (see Assumption A5).
- The document is a draft or template, or is shared publicly without a workspace account: requests cannot be started on it, and no acknowledgement is taken from public share links.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and running requests**

- **FR-001**: The system MUST let a user who can edit a published, non-archived document start an acknowledgement request on it. Drafts, templates and public share links MUST NOT be able to receive requests.
- **FR-002**: A request MUST define an audience made of individual people, groups, or everyone in the workspace (members, viewers and guests), with a live count of how many people the audience contains before the request is sent.
- **FR-003**: A request MUST have a due date (default 14 days after it is sent), an optional message shown in the banner and emails, and an option to require a typed name with each confirmation.
- **FR-004**: A request on a document with nested documents MUST allow the owner to choose whether it covers the nested documents as well.
- **FR-005**: A document MUST have at most one open request at a time. Closed and withdrawn requests remain in the document's history where they are not withdrawn.
- **FR-006**: Anyone in the audience who cannot read a covered document when they are added to the request MUST be given read access to it, and the access MUST appear in the document's sharing settings.
- **FR-007**: Owners MUST be able to change the audience, the due date and the message of an open request.
- **FR-008**: The audience MUST be kept current with its groups while the request is open: people added to a group in the audience join the audience and receive the first email; people removed from a group are removed from the audience only if they have not yet confirmed.
- **FR-009**: The audience MUST be capped at 10,000 people per request.

**Confirming**

- **FR-010**: An audience member MUST be able to confirm a request from the document, recording: the person, the method (in app), the time, the typed name when one is required, the IP address and browser (user agent), and the latest revision of the document at that moment.
- **FR-011**: An audience member MUST see a banner on every covered document, and the request MUST appear in their "To confirm" list, until they have confirmed.
- **FR-012**: A person MUST be able to confirm once per round. A repeat confirmation MUST NOT create a second record and MUST show the existing one.
- **FR-013**: Confirmations MUST NOT be edited or deleted after they are recorded. This applies even if the person leaves the workspace, the document is archived or deleted, or the request is closed.
- **FR-014**: For a request covering nested documents, a person is Confirmed only when they have confirmed every covered document; each document MUST also show its own progress.

**Email acknowledgement**

- **FR-015**: Each request MUST send a first email to every outstanding audience member. The email MUST show the owner's message, the due date, the first 600 characters of the policy, an **Open policy** action and an **Acknowledge** action.
- **FR-016**: The **Acknowledge** action MUST work without the recipient being signed in to Outline and MUST NOT be usable by anyone other than the audience member it was issued to.
- **FR-017**: Pressing **Acknowledge** MUST record a confirmation with the method "email" for the current round, then show a confirmation page with the person's first name and the policy text, read-only, so they can review what they confirmed.
- **FR-018**: An **Acknowledge** link MUST stay usable while its request is open and its round is current. After the request is closed or withdrawn, it MUST NOT record a confirmation. After "Ask everyone again", a link from an earlier round MUST NOT record a confirmation for the new round.
- **FR-019**: The **Acknowledge** and **Open policy** pages MUST NOT reveal anything about the request or the person to someone who does not hold a valid link.

**In-person briefings**

- **FR-020**: A user who is a manager of a group in the audience of a request MUST be able to record in-person confirmations for audience members, one by one, or by uploading a CSV sign-in sheet with an email column and an optional date column.
- **FR-021**: For an "Everyone" audience, every group in the workspace MUST count as part of the audience for this purpose.
- **FR-022**: An uploaded sign-in sheet MUST be limited to 2,000 rows. Rows whose email does not match an audience member MUST be reported back to the uploader and skipped; the rest MUST be recorded.
- **FR-023**: In-person confirmations MUST store the method "in person", the person who recorded them, and the briefing date (from the sheet, or today when none is given).

**Rounds and policy changes**

- **FR-024**: Edits to a covered document while a request is open MUST NOT start a new round, MUST NOT reset or change existing confirmations, and MUST NOT send new emails.
- **FR-025**: "Ask everyone again" MUST start a new round: responses of earlier rounds are kept, every audience member becomes outstanding, and the first email is sent again to all of them.
- **FR-026**: Reminders MUST be sent to outstanding audience members only, at 3 days before the due date, on the due date, and weekly after the due date until the request closes or the person confirms. No person MUST receive more than one reminder per day for the same request.
- **FR-027**: Owners MUST be able to send an extra nudge to everyone outstanding.

**Reporting and privacy**

- **FR-028**: Owners of a document and workspace admins MUST see a Report listing every audience member with: status (Confirmed, Outstanding, Overdue, Left the workspace), response time, method, recorded by, typed name, IP address and browser, for the current round, and earlier rounds in a collapsed section.
- **FR-029**: The Report MUST be filterable by status, group and method.
- **FR-030**: Anyone who can read the document but is not an owner or admin MUST see only their own status and the overall progress count, never other people's names, statuses or device details.
- **FR-031**: Progress (for example "212 of 260 confirmed") MUST be shown on the banner and in the Report and MUST update live as people confirm.
- **FR-032**: A person who has been suspended or deleted MUST be shown as "Left the workspace", MUST NOT count as outstanding, and MUST keep their confirmations in the record.

**Closing, withdrawing and exporting**

- **FR-033**: A request MUST close automatically 30 days after its due date, or when an owner chooses **Close request**. Closing MUST stop banners, reminders and new confirmations, while the report and export remain available.
- **FR-034**: An owner MUST be able to withdraw a request. A withdrawn request MUST disappear from banners, the "To confirm" list and the Report, MUST stop sending reminders, and MUST NOT accept confirmations. Its records MUST be retained (see Assumption A6).
- **FR-035**: An owner or workspace admin MUST be able to export evidence for a request. The export is produced in the background, and the owner receives an email with a download link when it is ready.
- **FR-036**: The export MUST be a ZIP file containing: a CSV with one row per audience member of the current round (name, email, status, acknowledged at, method, recorded by, typed name), with the document title and last-updated date in its header; and a PDF of the policy as it reads at export time.
- **FR-037**: When a covered document is no longer available, the export MUST still be produced, and the PDF MUST show the latest revision that was confirmed.

**Access, settings and audit**

- **FR-038**: Creating, changing, closing, withdrawing, recording, confirming and exporting MUST each be permitted only to the roles listed in the Permissions table (see below). Users who are not permitted MUST be refused without any change to data.
- **FR-039**: Business and Enterprise workspaces on the cloud, and every self-hosted installation, MUST have the feature available. Workspace admins MUST be able to turn the feature off for their workspace in settings; turning it off hides banners and stops reminders but MUST keep all data.
- **FR-040**: Every create, change, confirm, in-person record, round start, close, withdrawal and export MUST be written to the workspace audit log with the acting person and the method.
- **FR-041**: Notifications in the in-app notifications list and in chat MUST respect each user's notification settings. The request email MUST always be sent to outstanding audience members, because it is the only way the request reaches people who rarely sign in.

**Permissions**

| Action | Who may do it |
|---|---|
| See the request, its banner and overall progress | Anyone who can read the document |
| See each audience member's status and details | Owners of the document and workspace admins |
| Confirm the request for oneself | The audience member |
| Start, change audience/due date/message, ask again, close, withdraw, export | Anyone who can edit the document, and workspace admins |
| Record in-person confirmations and upload sign-in sheets | Managers of a group in the audience (all groups for "Everyone") |

Guests and viewers can be in the audience and can confirm; they cannot start requests because they cannot edit documents.

### Key Entities *(include if feature involves data)*

- **Acknowledgement Request**: A request on one document. Holds the owner, the audience definition, the message, the due date, whether a typed name is required, whether nested documents are covered, the current round, and whether it is open, closed or withdrawn.
- **Audience Member**: A person included in a request, and how they were included (directly, through a group, or as part of "Everyone"). A person appears once per request.
- **Acknowledgement Response**: A person's confirmation for one document in one round. Holds the method, the time, the typed name when required, the recorder for in-person records, the briefing date for sign-in sheets, the device details and the document revision read. Never edited or deleted once recorded.
- **Round**: A numbered period of a request. Round 1 starts when the request is sent; each "Ask everyone again" starts the next round. Responses of earlier rounds are kept.
- **Evidence Export**: The ZIP file (CSV plus PDF) produced for a request from its current round, delivered as a download link.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An owner can start a request for one team, from opening the document to sending it, in under 2 minutes.
- **SC-002**: A signed-out frontline employee can record their confirmation from the email on a phone in under 1 minute, with no sign-in or password step.
- **SC-003**: 100% of confirmations in an export show the person, the time, the method, and the policy revision that was read.
- **SC-004**: In testing, no reminder is sent to a person after they have confirmed, and no person receives more than one reminder on the same day for the same request.
- **SC-005**: A confirmation appears in an open Report and in the progress count on the banner within 5 seconds, without the viewer reloading the page.
- **SC-006**: Zero cases in which a user who is not an owner or admin can see another person's status, response time, IP address or browser details.
- **SC-007**: An export for a request of 1,000 people is delivered to the owner by download link within 10 minutes of starting it.
- **SC-008**: An auditor can match the export to the policy text using only the export: the CSV header names the document title and last-updated date, and the PDF shows the policy as it reads at export time (verified in the design-partner audit).
- **SC-009**: In the first annual cycle at design-partner workspaces, at least 3 of 4 partners complete their policy cycle in the product without a separate spreadsheet or form (PRD GA criterion).
- **SC-010**: At least 40% of confirmations in frontline-heavy workspaces are made by email (PRD product target).

## Assumptions

Decisions taken without interactive clarification. Each is an informed default; items marked **Conflict** resolve a contradiction inside the PRD and should be confirmed by product before planning is finalized.

- **A1. Scope of this release**: Covers the PRD's 1.15 scope. Quizzes and comprehension checks, legally binding e-signatures, approval workflows, acknowledgements on drafts, templates or public share links, GRC integrations, Microsoft Teams adaptive cards, and "re-attest only if confirmed more than N months ago" are out of scope (PRD §3, §14.3–14.5).
- **A2. Policy packs**: A pack counts as confirmed for a person only when every covered document is confirmed; per-document progress is also shown (PRD §14.1, leaning "both", adopted).
- **A3. Email excerpt language**: The excerpt and policy text are shown in the document's language; no localization of excerpts in this release (PRD §14.2).
- **A4. Round behavior for old links**: A link from an earlier round can't confirm a later round (keeps evidence precise). The page asks the person to use the latest email. This is the default because the PRD is silent on it.
- **A5. Scanner-triggered confirmations**: The PRD's one-tap design records the confirmation on the first request to the link. Email security scanners and link previews may open links automatically and record confirmations people did not intend. This is accepted for this release because it is the only route for signed-out staff; planning must evaluate a mitigation (for example a second, explicit tap on the confirmation page) before GA, and this choice must be revisited if design partners report false confirmations.
- **A6. Withdrawal of responses (Conflict)**: The PRD says withdrawing "removes the request together with its responses", but also requires that no confirmation is ever deleted (G1). Decision: a withdrawn request and its responses are retained for the full seven-year record and are hidden from banners, the "To confirm" list, the Report and exports, and the audit log shows the withdrawal. Product must confirm this before GA.
- **A7. Visibility of details (Conflict)**: The PRD grants "anyone who can read the document" access to the request progress endpoint and also says status and device details are private (G4, FR-028 and FR-030). Decision: only owners and admins see names, statuses, methods and device details; other readers see their own status and aggregate counts only.
- **A8. Access grants after closing or withdrawal**: Read access granted under FR-006 remains after the request closes or is withdrawn, because removing it could cut off access people already rely on. It stays visible in the document's sharing settings.
- **A9. Email link authority**: The link identifies one audience member for one request and is not usable by others; it is not tied to a session. Links stop working when the request is closed or withdrawn.
- **A10. Group leavers**: A person who leaves a group in the audience and has not yet confirmed is removed from the audience and stops receiving reminders (PRD leaves this open; the PRD only specifies the confirmed case).
- **A11. Deleted or archived covered documents**: Responses keep the revision each person read, so the export can show the policy as it was confirmed when the document is no longer available (extends PRD §5.6).
- **A12. Reminder schedule**: Reminders at 3 days before the due date, on the due date, and then weekly, as stated in PRD §5.3. Maximum one per person per day per request.
- **A13. Due date and closing**: Due date defaults to 14 days after sending and must be in the future. Automatic closing 30 days after the due date, as the PRD states.
- **A14. Limits**: Audience up to 10,000 people per request; sign-in sheets up to 2,000 rows (PRD §12).
- **A15. Retention**: Confirmations are retained for seven years (G1), independent of the document or the person's account status.
- **A16. Plans and rollout**: Available on Business and Enterprise cloud plans and on all self-hosted editions (PRD §12). The staged cloud rollout flag and dates are delivery concerns and are not part of this specification's requirements.
- **A17. Language**: User-facing text is in US English with full sentences (team convention).
- **A18. Personal data**: IP addresses and browser details are personal data. They are visible only to owners and admins (FR-030) and are included in exports only for the owner's audit use.
- **A19. Dependencies**: The feature relies on existing workspace features: user accounts and roles, groups and group managers, document sharing, notifications and chat channels, the workspace audit log, background file export with a download link, and document-to-PDF export.
- **A20. Technical design**: Data model, API shape, email link construction, background task scheduling and the rendering pipeline are design decisions for the planning step. The PRD's §7–§9 contains proposals for them; they are not requirements of this specification.
