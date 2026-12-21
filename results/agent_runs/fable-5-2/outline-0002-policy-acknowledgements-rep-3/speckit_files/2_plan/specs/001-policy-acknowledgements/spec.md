# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Policy Acknowledgements (Draft v0.7) — let the people who own a policy ask a set of people to read it and confirm that they have, and give them, and their auditors, a trustworthy record of who confirmed, when and how."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Request and give an acknowledgement in the app (Priority: P1)

A policy owner opens a published document, chooses **Request acknowledgement**, picks the audience (people, groups, or Everyone in the workspace), sets a due date (default 14 days), an optional message, and whether a typed name is required. Each audience member sees a banner on the document ("Priya asked you to read and confirm this policy by 21 January."), finds the request in a **To confirm** list in the sidebar, and presses **I've read and understood**. The banner then reads "You confirmed on 9 January".

**Why this priority**: This is the core loop. Without it nothing else in the feature has anything to act on, and on its own it already replaces the spreadsheet or form that teams use today.

**Independent Test**: Start a request on a published document for two people, sign in as one of them, confirm from the banner, and verify that the person's status changes to Confirmed while the other stays Outstanding.

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the user can edit, **When** they choose Request acknowledgement, pick an audience and press Send, **Then** a request is opened, each audience member sees the banner on the document and the request in their To confirm list.
2. **Given** a draft, a template, an archived document, or a document the user can only view, **When** the user looks for Request acknowledgement, **Then** the action is not available and an attempt to start a request is refused.
3. **Given** a document that already has an open request, **When** an owner tries to start another, **Then** it is refused and the owner is pointed to the existing request.
4. **Given** the audience dialog, **When** the owner changes the selection, **Then** a live count shows how many people are in the audience and, separately, how many of them (and how many guests among them) would newly gain view access to the document.
5. **Given** an audience member viewing the banner on a request that requires a typed name, **When** they press I've read and understood without typing a name, **Then** nothing is recorded and they are asked for their name.
6. **Given** an audience member who has already confirmed in the current round, **When** they confirm again, **Then** no second record is created and the original acknowledgement is shown unchanged.
7. **Given** a user who is not in the request's audience, **When** they open the document, **Then** they see the overall progress but no confirm button, and an attempt to confirm is refused.
8. **Given** a selected person who cannot currently open the document, **When** the requester is allowed to share that document, **Then** that person receives view access when the request is sent; **When** the requester is not allowed to share it, **Then** the requester is told which people cannot open the document and the request cannot be sent to them.

---

### User Story 2 - Acknowledge from the email without signing in (Priority: P2)

A frontline worker who rarely signs in receives the request email on their phone. It shows the owner's message, the due date, a short excerpt, an **Open policy** button and an **Acknowledge** button. Tapping Acknowledge opens a page that names them, shows the policy text, and offers a single confirm button. Pressing it records the acknowledgement and shows "Thanks, Ana — your acknowledgement was recorded" above the policy text. Reminders arrive 3 days before the due date, on the due date, and weekly afterwards until they confirm or the request closes.

**Why this priority**: Store staff, clinicians and drivers are most of the audience at the design partners and will not complete anything that needs a password. This is what makes the feature usable for them.

**Independent Test**: Send a request to a user, open the Acknowledge link from the delivered email in a browser with no session, confirm on the page, and verify the person's status is Confirmed with method "email" and that no further reminders are sent to them.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member, **When** they open the Acknowledge link from the email without being signed in, **Then** they see a page that names the person the link was issued to, shows the current policy text, and offers a confirm action. Nothing is recorded yet.
2. **Given** that page, **When** the person presses the confirm action (typing their name first if the request requires it), **Then** an acknowledgement with method "email" is recorded for the person the link was issued to, and the confirmation message and the policy text are shown.
3. **Given** an email security scanner or link preview that fetches the Acknowledge link automatically, **When** it loads the link, **Then** no acknowledgement is recorded.
4. **Given** a person who already confirmed in the current round, **When** they open the link, **Then** the page shows the existing confirmation and the policy, and no new record is created.
5. **Given** a link for a request that has been closed or withdrawn, a person who has been removed from the audience or suspended, or a workspace where the feature has been turned off, **When** the link is opened, **Then** nothing is recorded, no policy text is shown, and a neutral "this link is no longer valid" page is displayed.
6. **Given** a link whose secret part has been altered or guessed, **When** it is opened, **Then** the same neutral page is shown, with no indication of whether the request or person exists.
7. **Given** someone using the link, **When** they try to reach anything other than this request's covered documents and the confirm action, **Then** they are asked to sign in. The link never signs anyone in.
8. **Given** an audience member who has confirmed, **When** the next reminder time arrives, **Then** no reminder is sent to them.

---

### User Story 3 - Follow progress in the Report tab (Priority: P3)

Owners and workspace admins open a **Report** tab next to the document's History. It lists one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), date, method, who recorded it, and the typed name. They filter by status, group and method, **Nudge** everyone outstanding, change the audience or due date, and close the request. Everyone else who can read the document sees only the overall progress ("212 of 260 confirmed") and their own status.

**Why this priority**: Owners need to see who is outstanding to chase them, and the privacy boundary between owners and everyone else has to be right before the feature is rolled out to whole workspaces.

**Independent Test**: With a request where some people have confirmed, open the document as an owner and as an ordinary audience member, and compare what each can see, both on screen and in the data delivered to them.

**Acceptance Scenarios**:

1. **Given** an open request, **When** an owner or workspace admin opens the Report tab, **Then** they see every audience member with status, date, method, recorded by and typed name for the current round, and earlier rounds collapsed below.
2. **Given** a user who can read the document but is neither an owner nor a workspace admin, **When** they view the document, use any other interface to the product, or receive live updates, **Then** the information delivered to them contains only the overall counts and their own status and acknowledgement. No other person's status, name, date, method, typed name or device details is delivered to them, on screen or otherwise.
3. **Given** the document is open in several browsers, **When** someone confirms, **Then** the progress count updates within a few seconds for everyone, and the row updates for those who are allowed to see the report.
4. **Given** a workspace admin, **When** they view the report, **Then** they additionally see the device details (IP address and browser) of each acknowledgement. Owners who are not admins do not see device details.
5. **Given** an owner presses Nudge, **When** some outstanding people already received a reminder for this request today, **Then** those people are skipped and the owner is told how many reminders were sent.
6. **Given** an audience member who has been suspended or deleted, **When** the report is shown, **Then** they appear as Left the workspace, are not counted as outstanding, and any acknowledgement they gave remains visible.
7. **Given** an open request, **When** an owner chooses Close request, or 30 days pass after the due date, **Then** the request closes, banners and reminders stop, email links stop working, and the report remains available.

---

### User Story 4 - Export evidence for auditors (Priority: P4)

A compliance manager chooses **Export evidence** on a request. Shortly afterwards they receive an email with a download link to a ZIP containing the list of audience members with their status and a copy of the policy, which they hand to the auditor.

**Why this priority**: The export is what turns the records into something an auditor accepts, and it is the main ask from the SOC 2 and PCI design partner. It depends on the records from stories 1 to 3.

**Independent Test**: Export a request where people confirmed before and after an edit to the document, and check that the archive identifies for each person which version they acknowledged and contains that text.

**Acceptance Scenarios**:

1. **Given** a request, open or closed, **When** an owner chooses Export evidence, **Then** the export is prepared in the background and the requester receives an email with a download link when it is ready.
2. **Given** the finished export, **When** it is opened, **Then** it contains a list with one row per audience member (name, email, status, acknowledged at, method, recorded by, typed name, version acknowledged) headed by the policy's title and last-updated date, and a readable copy of the policy.
3. **Given** the document was edited after some people confirmed, **When** the export is produced, **Then** each row identifies the version that person acknowledged, and the archive contains a copy of each distinct version acknowledged in the round as well as the policy as it reads at the time of export.
4. **Given** a typed name or display name beginning with a character that spreadsheet programs treat as a formula, **When** the list is opened in a spreadsheet, **Then** the value is shown as text and nothing is executed.
5. **Given** a finished export, **When** someone other than the person who requested it or a workspace admin tries to download it, **Then** access is refused.
6. **Given** the document has since been archived or deleted, or people have left the workspace, **When** an owner or admin exports the request, **Then** the export still contains every acknowledgement with the person's name and email as they were when it was given.

---

### User Story 5 - Record in-person briefings (Priority: P5)

At the morning huddle a charge nurse who manages the "Ward 3 nurses" group opens the request from the banner menu, chooses **Record in person**, ticks the members of their group who attended, and saves. Each is recorded as "In person — recorded by Ana Ruiz". Alternatively the nurse uploads the sign-in sheet as a CSV file with an `email` column and an optional `date` column.

**Why this priority**: Important for clinical and depot teams, but the feature is usable without it, and it carries the highest risk of incorrect records, so it comes after the self-service paths.

**Independent Test**: As a manager of a group in the audience, record two attendees, and verify that their status is Confirmed with method "in person", the recorder's name and the briefing date, and that people outside the manager's group cannot be recorded.

**Acceptance Scenarios**:

1. **Given** a user with the Manager role in a group that is in the request's audience, **When** they choose Record in person, **Then** they are offered the audience members who belong to that group, with only each person's name and whether they have confirmed.
2. **Given** the manager ticks people and saves, **Then** each is recorded as confirmed in person with the manager as recorder and today as the briefing date, and each of them is notified that an acknowledgement was recorded on their behalf and by whom.
3. **Given** a manager attempts to record someone who is not a member of a group they manage, or not in the request's audience, or attempts to record themselves, **Then** that person is skipped and reported back, and nothing is recorded for them.
4. **Given** a request sent to Everyone, **When** a group manager records in person, **Then** they can record only members of the groups they manage.
5. **Given** a CSV sheet of up to 2,000 rows, **When** it is uploaded, **Then** an acknowledgement is recorded for each row whose email matches an eligible person, and every other row (unknown email, not in the audience, not in the manager's group, already confirmed, invalid date) is reported back with its reason and skipped.
6. **Given** a sheet with more than 2,000 rows, or one that is not a readable CSV with an `email` column, **When** it is uploaded, **Then** it is rejected as a whole and nothing is recorded.
7. **Given** a briefing date in the future or before the current round started, **When** it is submitted, **Then** that entry is rejected.
8. **Given** a user who is not a manager of any group in the audience, **When** they look for Record in person, **Then** it is not available and an attempt is refused. This includes owners and admins who are not group managers.

---

### User Story 6 - Ask everyone again after a material change (Priority: P6)

Typo fixes and renamed teams happen while a request is open and reset nobody. When the policy materially changes, an owner chooses **Ask everyone again**. A new round starts: everyone in the audience becomes outstanding, receives a new email, and earlier responses remain in the report under "Earlier rounds".

**Why this priority**: Needed for a correct evidence trail over the life of a policy, but the first annual cycle can run without it.

**Independent Test**: Edit a document with confirmations, verify nothing changes; then ask everyone again and verify that everyone is outstanding, earlier acknowledgements are listed under Earlier rounds, and a new email was sent.

**Acceptance Scenarios**:

1. **Given** an open request with confirmations, **When** a covered document is edited, **Then** no one's status changes, no email is sent, and each existing acknowledgement still refers to the version that person acknowledged.
2. **Given** an open request, **When** an owner chooses Ask everyone again, **Then** a new round starts, every audience member is Outstanding, the first email is sent again, and the reminder schedule restarts.
3. **Given** a new round has started, **When** the report is viewed, **Then** acknowledgements from earlier rounds are listed, unchanged, under Earlier rounds.
4. **Given** a closed request, **When** an owner looks for Ask everyone again, **Then** it is not available.

---

### User Story 7 - Policy packs (Priority: P7)

When the document has nested documents, the owner can have the request cover them too, for example the Employee Handbook and its 12 chapters. The banner on each covered document shows "3 of 13 documents confirmed" and links to the next one. A person counts as Confirmed when they have confirmed every covered document.

**Why this priority**: A convenience for handbooks. Owners can run separate requests per document until it is available.

**Independent Test**: Start a request covering a document with two nested documents, confirm them one by one, and verify the per-document progress and that the person is Confirmed only after the last one.

**Acceptance Scenarios**:

1. **Given** a document with nested documents, **When** the owner starts a request that covers nested documents, **Then** the covered set is the document plus the published, non-archived nested documents that the owner can edit, and the dialog shows how many documents that is.
2. **Given** a pack, **When** an audience member confirms one covered document, **Then** the banner shows how many documents they have confirmed out of the total and links to the next unconfirmed one.
3. **Given** a pack, **When** an audience member has confirmed some but not all covered documents, **Then** their overall status is Outstanding (or Overdue), and the report shows their per-document progress.
4. **Given** a pack and the email Acknowledge link, **When** the person confirms, **Then** only the document shown on the page is confirmed, and the page offers the next unconfirmed document with its own confirm action.

---

### User Story 8 - Withdraw a request started by mistake (Priority: P8)

An owner who sent a request to Everyone instead of one team withdraws it. Banners, To confirm entries, reminders and email links stop immediately, and the request no longer appears in the normal report.

**Why this priority**: A recovery path for mistakes. Closing a request covers the urgent need until this is available.

**Independent Test**: Withdraw a request with no acknowledgements and verify it is gone everywhere; withdraw one with acknowledgements and verify that the audience no longer sees it while the acknowledgements remain retrievable by admins.

**Acceptance Scenarios**:

1. **Given** an open request with no acknowledgements in any round, **When** an owner withdraws it, **Then** the request is removed, banners, To confirm entries, reminders and email links stop, and access that was granted only because of the request is removed.
2. **Given** an open request in which at least one acknowledgement has been given, **When** an owner withdraws it, **Then** banners, To confirm entries, reminders and email links stop, the request disappears from the audience's view and from the report's normal list, and the acknowledgements already given are retained, unchanged, in a "Withdrawn" section of the report history that owners and admins can open and export.
3. **Given** any withdrawal, **Then** it is written to the workspace audit log with who withdrew it and when.

---

### User Story 9 - Workspace controls and automation access (Priority: P9)

A workspace admin turns the feature off in Settings → Features. Banners disappear, reminders stop, email links stop working, and all data is kept. Separately, integrations and AI assistants connected to the workspace can list and read acknowledgement requests with the same visibility as the user they act for.

**Why this priority**: Operational controls and integration surface. Needed for general availability, not for the first internal use.

**Independent Test**: Turn the preference off and verify that no acknowledgement action works by any route while the data remains; turn it back on and verify the requests reappear.

**Acceptance Scenarios**:

1. **Given** the feature is turned off for the workspace or is not available on its plan, **When** anyone tries to start, confirm, record, nudge or export by any route, including the email link, **Then** the action is refused and nothing is recorded or sent.
2. **Given** the feature is turned back on, **Then** existing requests, acknowledgements and reports are intact.
3. **Given** an integration or AI assistant acting for a user, **When** it lists or reads acknowledgement requests, **Then** it receives exactly what that user could see in the app.
4. **Given** an integration or AI assistant acting for a user, **When** it attempts to confirm an acknowledgement, **Then** it is refused. Acknowledgements are given only by a person, in the app or from their email link, or recorded for them by a group manager.

---

### Edge Cases

- **Document archived, deleted, unpublished or turned into a template while a request is open**: the request closes automatically; acknowledgements are kept and stay exportable by owners (as they were at the time) and workspace admins.
- **Document permanently deleted**: acknowledgements, with the document's title and the acknowledged versions' text, remain available to workspace admins for the retention period.
- **Person leaves a group in the audience**: if they have confirmed in any round they stay in the audience; otherwise they are removed, stop receiving reminders, their email link stops working, and access they received only because of the request is removed.
- **Person joins a group in the audience while the request is open**: they are added, receive the first email, and receive view access on the same terms as at the start. If the person who started the request no longer has the right to share the document, the newcomer is added without access being granted and the owners are told that this person cannot open the policy.
- **Person is in the audience through several routes** (named individually, in two groups, and Everyone): they appear once and are asked once.
- **Owner removes someone from the audience who has already confirmed**: the acknowledgement is kept and shown in the report as given by someone no longer in the audience.
- **Owner loses edit access to the document**: they lose the Report tab and management actions immediately. The request continues.
- **The person who started the request leaves the workspace**: the request continues; other owners and admins manage it.
- **Due date changed**: the reminder schedule follows the new date; a date in the past is refused.
- **Audience above 10,000 people**: the request (or the audience change) is refused with a clear message.
- **Two confirmations for the same person arrive at the same moment** (app and email, or two devices): exactly one acknowledgement is kept.
- **Confirmation arrives just as the request closes or a new round starts**: it is either recorded in the round that was current when it was accepted or refused; it is never attributed to a round the person was not shown.
- **Covered documents change in a pack**: documents added under the parent after the round started are not covered until Ask everyone again; documents archived, deleted or moved out no longer count towards what is outstanding, and acknowledgements already given for them are kept.
- **Reminder would be sent to someone who cannot receive email** (no address, suspended): it is skipped.
- **Selected people or groups do not belong to the workspace**: the request is refused.
- **Sign-in sheet lists the same email twice**: one acknowledgement is recorded, the duplicate is reported back.
- **A workspace is deleted**: its acknowledgement data is removed with it.

## Requirements *(mandatory)*

### Functional Requirements

**Requests**

- **FR-001**: Users MUST be able to start an acknowledgement request on any published, non-archived document they can edit. Drafts, templates, archived and deleted documents MUST NOT accept requests.
- **FR-002**: A document MUST have at most one open request at a time, including under simultaneous attempts. A document covered by an open policy pack MUST NOT be included in a second open request.
- **FR-003**: The requester MUST be able to compose the audience from individual people, groups and Everyone in the workspace (members, viewers and guests). Every selected person and group MUST belong to the requester's workspace. An audience MUST NOT exceed 10,000 people.
- **FR-004**: The requester MUST be able to set a due date (default 14 days from today, never in the past), an optional plain-text message of at most 1,000 characters shown in the banner and email, whether a typed name is required, and, when the document has nested documents, whether they are covered.
- **FR-005**: Before sending, the dialog MUST show the number of people in the audience and how many people, and how many guests among them, will newly gain view access to each covered document. When a group or Everyone is selected, it MUST state that people who join later will also be added and gain view access.
- **FR-006**: Audience members who cannot open a covered document MUST receive view-only access to it when they are added to the request, but only when the requester is allowed to share that document under the existing sharing rules. Otherwise the request MUST NOT be sent to those people, and the requester MUST be told who they are. A request MUST never give anyone more than view access, and never access to a document that is not covered.
- **FR-007**: Access granted through a request MUST appear in the document's sharing panel like any other share, attributed to the requester. It MUST be removed when the person is removed from the audience without having confirmed or when the request is withdrawn, and otherwise remains until someone with sharing rights removes it.
- **FR-008**: While a request is open, people who join a group in its audience (or join the workspace, for Everyone) MUST be added to the audience and receive the first email, subject to FR-006. People who leave such a group MUST remain in the audience if they have confirmed in any round, and otherwise be removed.
- **FR-009**: Owners MUST be able to change the audience, due date and message of an open request, ask everyone again, close it and withdraw it. Each of these MUST be refused on a closed or withdrawn request, except export and viewing.
- **FR-010**: A request MUST close automatically 30 days after its due date, and when its document stops being eligible under FR-001. A closed request MUST keep its report and export; banners, To confirm entries, reminders and email links MUST stop.

**Confirming**

- **FR-011**: Audience members MUST see a banner on every covered document, with the requester's name, message and due date, and the request in a To confirm list, until they confirm.
- **FR-012**: An audience member MUST be able to confirm for themselves, and only for themselves, from the banner. No user may confirm in the app on behalf of another, whatever their role.
- **FR-013**: Each acknowledgement MUST record: the person, the request and round, the covered document, the exact version of the document's content that was current when the acknowledgement was recorded, the time, the method (app, email, in person), the typed name where required, and the IP address and browser from which it was made.
- **FR-014**: When a typed name is required, an acknowledgement in the app or from the email MUST be refused without one. The typed name is stored as entered (at most 255 characters) next to the person's account name; it is not required to match.
- **FR-015**: A person MUST have at most one acknowledgement per request, round and covered document. A repeated confirmation MUST change nothing and return the existing acknowledgement.
- **FR-016**: Acknowledgements MUST be immutable. No user, including owners and workspace admins, may edit or delete one, and no product action (withdrawing, closing, changing the audience, archiving or deleting the document, suspending or deleting the person, a person leaving a group) may alter or remove one.
- **FR-017**: Acknowledgements MUST only be accepted for an open request, in its current round, from a current audience member whose account is active.

**Email acknowledgement**

- **FR-018**: Every outstanding audience member MUST receive a request email when they are added to a round, containing the owner's message, the due date, an excerpt of up to the first 600 characters of the policy, an Open policy button and an Acknowledge button. The email MUST only be sent to people who have, or are being given, access to the document.
- **FR-019**: The Acknowledge link MUST work without signing in. It MUST be specific to one person on one request, impossible to guess or to construct from information available to other users (including identifiers shown elsewhere in the product), and MUST NOT be shown to anyone but its recipient, including owners and admins.
- **FR-020**: Opening the Acknowledge link MUST NOT by itself record anything. It MUST show a page that names the person the link belongs to and the policy text, and the acknowledgement MUST be recorded only when the visitor presses the confirm action on that page (after typing a name, if required).
- **FR-021**: The link MUST stay usable while the request is open and MUST stop working, showing no policy text, when the request is closed or withdrawn, when the person is removed from the audience, suspended or deleted, or when the feature is turned off. Invalid, expired and tampered links MUST all produce the same neutral page.
- **FR-022**: The link MUST grant nothing beyond reading the covered documents of that request and confirming for that person. It MUST NOT sign the visitor in, expose the report, other people's names or statuses, comments, or other documents, and the page MUST NOT disclose the link to third parties.
- **FR-023**: Attempts to open or submit acknowledgement links MUST be rate limited per source so that links cannot be found by trial.
- **FR-024**: Reminders MUST be sent to outstanding audience members 3 days before the due date, on the due date, and weekly afterwards until the request closes. Each scheduled reminder MUST be sent at most once per person, and no person may receive more than one reminder per request per day, Nudge included. Reminders MUST stop for a person as soon as they are confirmed.
- **FR-025**: Request and reminder emails MUST be sent regardless of the recipient's notification preferences. A matching entry MUST appear in the notifications inbox and follow the person's settings for in-app and chat delivery.

**In-person briefings**

- **FR-026**: A user with the Manager role in a group MUST be able to record in-person acknowledgements only for people who are both members of that group and in the request's audience, and only when the manager can read the document. For a request sent to Everyone the same limit applies: only members of groups the user manages.
- **FR-027**: A manager MUST NOT record an in-person acknowledgement for themselves.
- **FR-028**: An in-person acknowledgement MUST store who recorded it and the briefing date (default today). The briefing date MUST NOT be in the future or before the current round started. The device details stored are those of the recorder and MUST be labelled as such.
- **FR-029**: Managers MUST be able to upload a CSV sign-in sheet (column `email`, optional `date`) of at most 2,000 rows, using a file they uploaded themselves. Rows are subject to the same rules as FR-026 to FR-028. Rows that cannot be recorded MUST be reported back with a reason and skipped; a sheet that is too large or unreadable MUST be rejected as a whole.
- **FR-030**: When recording in person, managers MUST see only the names of eligible people and whether each has confirmed. They MUST NOT see dates, methods, typed names, device details, or people outside their groups.
- **FR-031**: Each person for whom an in-person acknowledgement is recorded MUST be notified that it was recorded, by whom and for which policy.

**Rounds**

- **FR-032**: Ask everyone again MUST start a new round on an open request: earlier acknowledgements are kept unchanged, every audience member becomes outstanding, the first email is sent again and the reminder schedule restarts.
- **FR-033**: Edits to a covered document MUST NOT start a round, change any status or alter any acknowledgement.

**Policy packs**

- **FR-034**: A pack MUST cover the starting document and those of its nested documents, at any depth, that are published, not archived, and editable by the requester at the time the round starts. Each covered document is confirmed separately.
- **FR-035**: A person's overall status on a pack MUST be Confirmed only when they have confirmed every covered document that still exists and is covered. The banner MUST show the person's per-document progress and link to the next unconfirmed document.

**Report, visibility and export**

- **FR-036**: A person's status MUST be Confirmed when they have the required acknowledgements in the current round, otherwise Outstanding, or Overdue after the due date. Suspended and deleted people MUST be shown as Left the workspace, excluded from outstanding counts, and keep their acknowledgements.
- **FR-037**: The Report tab MUST list every audience member with status, date, method, recorded by and typed name for the current round, earlier rounds collapsed, per-document progress for packs, and filters by status, group and method. It MUST also list the document's closed and withdrawn requests.
- **FR-038**: The report and every other view of individual-level acknowledgement data (who is in the audience, who has or has not confirmed, dates, methods, typed names) MUST be available only to people who can currently edit the document and to workspace admins, with the single exception of FR-030. This MUST be enforced for every way the data can be obtained, including live updates, programmatic access and integrations, not only by hiding it on screen.
- **FR-039**: Device details (IP address and browser) MUST be visible only to workspace admins.
- **FR-040**: Everyone else who can read the document MUST be able to see only that a request exists, its requester, message and due date, the overall progress counts, and their own status and acknowledgement.
- **FR-041**: Progress MUST update live, within a few seconds, for everyone viewing the document. Live updates sent to viewers who may not see the report MUST contain the counts only.
- **FR-042**: Workspace admins MUST be able to see and manage every request and report in the workspace. Actions that reveal document content (starting a request, the policy copy in an export) MUST additionally require that the admin can read the document.
- **FR-043**: Owners MUST be able to send a Nudge to everyone outstanding, subject to FR-024.
- **FR-044**: Export evidence MUST produce, in the background, an archive containing (a) a list with one row per audience member — name, email, status, acknowledged at, method, recorded by, typed name, and the version acknowledged — headed by the policy title and last-updated date, (b) the policy as it reads at the time of export, and (c) a copy of each distinct version acknowledged in the round. Device details are not included.
- **FR-045**: Values in the exported list MUST be written so that spreadsheet programs treat them as text.
- **FR-046**: The requester MUST receive an email with a download link when the export is ready. The export MUST be downloadable only by the signed-in person who requested it and by workspace admins, and MUST expire on the same schedule as other workspace exports.

**Withdrawing and retention**

- **FR-047**: Withdrawing a request with no acknowledgements MUST remove it completely. Withdrawing a request with acknowledgements MUST stop it and hide it from the audience and from the report's normal list while retaining the request and its acknowledgements, marked Withdrawn, for owners and admins.
- **FR-048**: Requests with acknowledgements, and the acknowledgements themselves, MUST be retained for at least seven years after the request is closed or withdrawn, including after the document is archived, deleted or permanently deleted and after the person is suspended or deleted. Retained records MUST keep the person's name and email and the document's title as they were when the acknowledgement was given, and the text of each acknowledged version.

**Controls, automation and audit**

- **FR-049**: The feature MUST be available on Business and Enterprise plans and on all self-hosted installations, MUST be controllable by a deployment-level switch for staged rollout, and MUST be on by default with a workspace setting that admins can turn off.
- **FR-050**: When the feature is unavailable or turned off for a workspace, banners and To confirm entries MUST be hidden, reminders MUST stop, and every acknowledgement action MUST be refused by every route, including email links. All data MUST be kept and reappear when the feature is turned back on.
- **FR-051**: Integrations and AI assistants acting for a user MUST be able to list and read acknowledgement requests with exactly that user's visibility, and MUST NOT be able to confirm, record in person, or perform owner actions that the user's own granted access would not allow. Confirming MUST be possible only from an interactive app session or the person's email link.
- **FR-052**: The following MUST be written to the workspace audit log with the acting person and time: request started, updated, asked again, closed (manually or automatically), withdrawn, exported; acknowledgement confirmed (with method); in-person acknowledgements recorded (with recorder). Audit entries MUST NOT contain email link secrets.
- **FR-053**: All acknowledgement data MUST be confined to its workspace. No request, audience, acknowledgement or export may be read or changed from another workspace.

### Key Entities *(include if feature involves data)*

- **Acknowledgement request**: An ask by a policy owner, on one document (optionally with its nested documents), to a defined audience. Has a requester, message, due date, typed-name requirement, current round number, and a state (open, closed, withdrawn). Belongs to one workspace.
- **Audience member**: A person who has been asked on a request, with how they came to be included (named, through a group, through Everyone) and when. One entry per person per request. Carries the person's private email link.
- **Acknowledgement**: The immutable record that a person confirmed one covered document in one round: who, when, how (app, email, in person), which version of the text, typed name, device details, and for in-person records the recorder and briefing date. Keeps a snapshot of the person's name and email.
- **Round**: One cycle of asking the whole audience. A request starts in round 1; Ask everyone again starts the next. Status and progress are always computed for the current round.
- **Covered document**: A document included in a request. One for an ordinary request; the starting document plus eligible nested documents for a policy pack.
- **Acknowledged version**: The preserved text of a covered document as it read when someone acknowledged it, kept as long as any acknowledgement refers to it.
- **Evidence export**: A downloadable archive produced on request from one request's current round, belonging to the person who requested it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A policy owner who is not a workspace admin can start a request for a group in under 2 minutes, without help from an admin.
- **SC-002**: A person who is not signed in can go from opening the email on a phone to a recorded acknowledgement in under 1 minute and at most two taps (three interactions when a typed name is required).
- **SC-003**: In frontline design-partner workspaces, at least 40% of acknowledgements are given from the email.
- **SC-004**: 100% of acknowledgements given remain retrievable, unchanged, by workspace admins seven years later, in tests that archive and delete the document, suspend and delete the person, and close or withdraw the request.
- **SC-005**: In tests of every route by which acknowledgement data is delivered, a user who is neither an owner nor an admin receives no other person's individual status or details in 100% of cases.
- **SC-006**: Automated fetching of every link in a request email (as mail scanners do) results in zero recorded acknowledgements.
- **SC-007**: For every row of an evidence export, the version identified is the text that was current when that person acknowledged, and that text is included in the archive.
- **SC-008**: Progress shown to people viewing the document reflects a new acknowledgement within 5 seconds.
- **SC-009**: No audience member receives more than one reminder per request per day, and none after confirming.
- **SC-010**: An evidence export for a request with 10,000 audience members is delivered within 10 minutes.
- **SC-011**: At least 3 of the 4 design partners run their annual policy cycle with the feature, and the Tallis auditor accepts the export without rework.

## Assumptions

Decisions made where the PRD was silent, ambiguous, or in conflict with its own goals. Nobody was available for clarification; each is the best informed choice and can be revisited in `/speckit-clarify`.

**Where this specification departs from the PRD's system design**

- **Email Acknowledge needs one confirming tap on the page, not zero.** The PRD records the acknowledgement as soon as the link is opened. Mail security scanners and link previews open every link in an email, which would mark people as confirmed who never saw it and undermine G1. The page shown after tapping the email button carries the confirm action (and the typed-name field, which the PRD's flow had no place for). G2 (under a minute, no sign-in) is still met.
- **The email link is a per-person secret that is not derivable from visible identifiers.** The PRD proposes deriving it from the audience entry's identifier in the same way as the existing notification read links. Because this link records compliance evidence and displays a possibly private document, the specification states the required properties (FR-019 to FR-023) and leaves the construction to planning.
- **Forwarded emails acknowledge for the original recipient.** The PRD wants links to keep working when a supervisor forwards a reminder to a shared tablet mailbox. Without sign-in, whoever holds the link acts as the person it was issued to. This is accepted as inherent to G2, and limited by: the page naming the person, the method being recorded as "email" so auditors can weigh it, the link giving nothing beyond this request, and the link ending with the request. Forwarding as a way for someone else to acknowledge is not a supported use.
- **Withdrawing does not delete acknowledgements already given.** The PRD removes the request together with its responses, which contradicts G1 ("nobody edits or deletes an acknowledgement once it has been given", seven-year retention). A request with no acknowledgements is removed outright; otherwise it is hidden and retained as Withdrawn (FR-047).
- **Records outlive the document and the person.** The PRD's design ties records to the document and user. G1 requires them to survive deletion of either, so records keep their own snapshot of names, email, title and acknowledged text (FR-048).
- **Individual-level data is withheld from non-owners at the source.** The PRD has the banner and the Report tab read the same data, including everyone's responses, with the app deciding whether to show the tab, and broadcasts each full response to everyone viewing the document. That would expose who confirmed, typed names and IP addresses to any reader, against G4. Readers get counts and their own status only (FR-038 to FR-041).
- **Device details are for workspace admins only.** The PRD shows IP address and browser to owners. Elsewhere in the product IP addresses are visible only to admins (audit log), and owners are "anyone who can edit the document". The "it wasn't me" investigation is an admin task.
- **Group managers record only members of groups they manage.** The PRD lets a manager of any group record for anyone in an Everyone request and does not tie the recorded people to the manager's group. That would let any shift lead mark any employee as briefed. Scope is the manager's own group members, never themselves, and the person is notified (FR-026 to FR-031).
- **Granting view access requires the right to share.** The PRD gives access on the authority of anyone who can edit. In the product today, being able to edit a document does not always allow sharing it. A request must not become a way around the sharing rules, so access is only granted where the requester may share (FR-006), and the dialog shows how many people and guests will gain access before sending.
- **Each acknowledgement points to the exact text acknowledged, and the export includes it.** The PRD records the "latest revision", which can trail the text on screen, and exports only the current text. Since edits do not reset confirmations, the auditor's "who, which version, when" needs the version per person (FR-013, FR-044).
- **AI assistants and integrations cannot confirm.** The PRD lists a confirm tool for AI assistants. An acknowledgement is a person's attestation that they read and understood; an automated agent giving it would empty it of meaning. Listing and reading are supported (FR-051).
- **One acknowledgement per person, round and covered document.** The PRD states uniqueness two ways; the per-document form is needed for packs.

**Other decisions**

- "Owner" means anyone who can currently edit the request's document, not only the person who started it, plus workspace admins. Losing edit access ends owner abilities.
- Workspace admins can manage and view reports for every request, but do not gain access to document content they could not otherwise read.
- Record in person is limited to group managers, as in the PRD's permission table. Owners and admins who are not managers of a group in the audience cannot record on behalf of others.
- Policy pack: overall status is Confirmed only when all covered documents are confirmed, and the report shows per-document progress (PRD open question 1). The covered set is fixed when a round starts.
- From the email, each confirm action covers one document; packs are stepped through page by page.
- The email excerpt is not translated (PRD open question 2). Quizzes, selective re-asking by age, and Microsoft Teams reminders are out of scope (open questions 3 to 5).
- Request and reminder emails are treated as operational workspace email and are sent regardless of notification preferences, as the PRD specifies.
- Access granted by a request stays after a normal close so that staff can keep reading policies they acknowledged; it is removed only on withdrawal or removal from the audience before confirming.
- Email links remain valid across rounds while the request is open; since the page shows the current text before the confirm action, an old email cannot acknowledge unseen text.
- Retention is a minimum of seven years after the request ends. Automatic purging after that, and erasure requests against retained evidence, are out of scope for this release. Deleting a whole workspace removes its acknowledgement data.
- Limits: message 1,000 characters; typed name 255 characters; 10,000 audience members; 2,000 sheet rows; one reminder per person per request per day.
- Evidence exports follow the expiry and storage behaviour of existing workspace exports; non-admin owners can download only their own.
- Out of scope, as in the PRD: legally binding e-signatures, comprehension checks, requests on drafts, templates or public share links, approval workflows, and direct delivery to GRC tools.
- Dependencies: the existing document permissions and sharing rules, groups and group manager role, notifications and email delivery, live document updates, background exports, the workspace audit log, and plan entitlements.
