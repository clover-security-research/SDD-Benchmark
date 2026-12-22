# Feature Specification: Policy Acknowledgements

**Feature Branch**: `001-policy-acknowledgements`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD: Policy Acknowledgements' (Draft v0.7, 7 December 2026, target release 1.15): let the people who own a policy ask a set of people to read it and confirm that they have, and give them and their auditors a trustworthy record of who confirmed, when, how and what they confirmed."

## Overview

Teams keep their policies, procedures and handbooks in the knowledge base, but the "please confirm you've read it" step happens elsewhere (spreadsheets, forms, HR tools), so the evidence drifts away from the text it is about. This feature lets a policy owner request acknowledgement of a published document from people, groups or the whole workspace; lets audience members confirm in the app, from an email on their phone without signing in, or through a supervisor who briefed them in person; and gives owners a live report and an evidence export that auditors accept.

The PRD's goals drive the requirements below:

- **G1 – Evidence auditors accept**: who, when, how and *which version*; retained for seven years; never edited or deleted once given.
- **G2 – One tap for frontline staff**: acknowledge from email on a phone in under a minute, without signing in.
- **G3 – Policy owners run it themselves**: no workspace admin required.
- **G4 – Private by default**: individual status is visible only to the request's owners and workspace admins.
- **G5 – Low noise**: small edits don't trigger re-confirmation; reminders stop on confirmation.

Where the PRD's system design conflicts with these goals (notably withdrawal deleting responses, live updates broadcasting individual responses to every reader, the evidence export using the current text instead of the acknowledged versions, and an email link that records an acknowledgement on a simple page load), this specification follows the goals and records the decision under **Assumptions & Decisions**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Policy owner requests acknowledgement and audience confirms in the app (Priority: P1)

A policy owner (anyone who can edit a published document, not necessarily an admin) opens the document, chooses **Request acknowledgement**, picks people, groups or Everyone in the workspace, sets a due date (default 14 days), optionally writes a message and requires a typed name, and sends. Each audience member sees a banner on the document ("Priya asked you to read and confirm this policy by 21 January") and the request in a **To confirm** list. After reading, they press **I've read and understood** (typing their name first if required) and the banner changes to "You confirmed on 9 January".

**Why this priority**: This is the core loop; without it there is nothing to report, remind or export. On its own it already replaces the spreadsheet/forms process for staff who use the app.

**Independent Test**: As an editor, start a request on a published document for two users; sign in as each audience member, confirm from the banner, and verify the banner state, the To confirm list and the progress count ("2 of 2 confirmed").

**Acceptance Scenarios**:

1. **Given** a published, non-archived document the user can edit with no open request, **When** they start a request for a user, a group and a due date, **Then** a request is created, every resolved audience member sees the banner and the request appears in their To confirm list.
2. **Given** the request dialog is open, **When** the owner changes the audience selection, **Then** a live count shows how many distinct people are in the audience and how many of them will be granted view access because they cannot currently open a covered document.
3. **Given** a draft, a template, an archived document or a document the user can only read, **When** the user looks for **Request acknowledgement**, **Then** the action is unavailable and a direct attempt is rejected.
4. **Given** a document that already has an open request, **When** an owner tries to start another, **Then** it is rejected with a message pointing to the open request.
5. **Given** an audience member viewing a covered document, **When** they press **I've read and understood**, **Then** an acknowledgement is recorded for the current round with method "in the app", the time, the exact document version they were shown, and the device details, and the banner shows "You confirmed on <date>".
6. **Given** a request that requires a typed name, **When** the audience member tries to confirm without typing a name, **Then** confirmation is blocked until a non-empty name is entered.
7. **Given** a person who already confirmed in the current round, **When** they confirm again, **Then** no second record is created and the existing confirmation is returned.
8. **Given** a person who is not in the audience, **When** they open the document, **Then** they see no confirm button, and a direct confirm attempt is rejected.
9. **Given** the document was edited after the audience member opened it, **When** they confirm, **Then** the recorded version is the version that was displayed to them, or they are asked to review the latest version first; a confirmation is never attributed to a version they were not shown.

---

### User Story 2 - Frontline staff acknowledge from the email without signing in (Priority: P1)

Store staff, clinicians and drivers rarely sign in. The request email and each reminder show the message, due date, an excerpt of the policy, **Open policy** and **Acknowledge**. Tapping **Acknowledge** on a phone opens a page with the full policy text and a single confirm button (plus a name field if the request requires a typed name). Confirming records the acknowledgement with method "from email" and shows "Thanks, Ana — your acknowledgement was recorded". Reminders arrive 3 days before the due date, on the due date, and weekly afterwards until the person confirms or the request closes.

**Why this priority**: Frontline audiences are the main reason customers chase people today (G2). Without it, the largest audiences in design-partner workspaces would not complete.

**Independent Test**: Start a request for a viewer, open the email's Acknowledge link in a browser with no session, confirm, and verify the record, method, version and page content; then verify the link no longer offers a confirm action and that reminders stop.

**Acceptance Scenarios**:

1. **Given** an outstanding audience member with an email in the current round, **When** they open the Acknowledge link without being signed in, **Then** they see the policy text read-only and a confirm button, and **no acknowledgement is recorded merely by opening the link**.
2. **Given** the confirm page from a valid link, **When** the person presses confirm (entering their name first if required), **Then** an acknowledgement is recorded for that audience member in the current round with method "from email", the version shown on the page, and the device details of the confirming browser.
3. **Given** the person already confirmed in this round, **When** they open the link again, **Then** the page shows their existing confirmation and the policy text, without recording anything.
4. **Given** a link with a tampered or mismatched token, an audience entry that no longer exists, a request that was closed or withdrawn, a link from an earlier round after **Ask everyone again**, a recipient who was suspended or deleted, or the feature is turned off for the workspace, **When** the link is opened, **Then** no acknowledgement can be recorded, no policy text is shown, and a friendly explanation is displayed (with a sign-in link where useful).
5. **Given** a link-preview or security scanner fetches the Acknowledge link, **When** the fetch completes, **Then** no acknowledgement is recorded.
6. **Given** reminder slots at due − 3 days, due date and weekly after the due date, **When** each slot passes, **Then** each outstanding audience member receives exactly one reminder per slot, at most one acknowledgement email per person per request per calendar day, and no reminder after they confirm or the request closes.
7. **Given** the workspace turned the feature off, **When** reminder time comes, **Then** no reminders are sent and banners are hidden, while all existing data is kept.

---

### User Story 3 - Owner follows progress and exports audit evidence (Priority: P1)

Owners and workspace admins open a **Report** tab next to the document's History: one row per audience member with status (Confirmed, Outstanding, Overdue, Left the workspace), date, method, recorded by, typed name, the version acknowledged, and device details (IP address and browser). They filter by status, group and method, nudge everyone outstanding, and choose **Export evidence** to receive a ZIP by email containing a CSV of every audience member and the exact policy text each person acknowledged.

**Why this priority**: Auditor-ready evidence (G1) is the reason compliance customers buy the feature; Tallis's auditor accepting the export is a GA criterion.

**Independent Test**: With a request where some people confirmed against different document versions, open the Report as owner, verify statuses and filters, export, and verify the CSV rows and that each acknowledged version's text is included and matches what each person confirmed.

**Acceptance Scenarios**:

1. **Given** an owner or admin, **When** they open the Report tab, **Then** they see every audience member of the current round with status, response time, method, recorded by, typed name, acknowledged version, IP address and browser, and earlier rounds collapsed underneath.
2. **Given** a reader who is neither an owner nor an admin (including audience members), **When** they view the document, **Then** they see only their own status and the overall progress count ("212 of 260 confirmed"), never other people's names, statuses, typed names, IP addresses or browsers — through the interface, the API or live updates.
3. **Given** the Report tab is open, **When** someone confirms, **Then** the progress count updates live for everyone viewing the document, and the new row appears live only for owners and admins.
4. **Given** the due date has passed, **When** a person still has no confirmation, **Then** their status is Overdue.
5. **Given** a suspended or deleted user, **When** the report is shown, **Then** they appear as Left the workspace, are excluded from the outstanding count, and keep any acknowledgement they gave.
6. **Given** an owner presses **Nudge**, **When** the nudge is processed, **Then** every outstanding member receives one extra reminder, subject to the one-email-per-person-per-request-per-day limit, and repeated presses within that day send nothing further.
7. **Given** an owner requests **Export evidence**, **When** the background export finishes, **Then** the owner receives a download link by email, and the ZIP contains: a CSV with one row per audience member per round (name, email, status, acknowledged at, method, recorded by, typed name, briefing date, acknowledged version identifier and timestamp) with the document title, request dates and export time in the header; and a PDF of each distinct document version that was acknowledged, plus the version current at export, each labelled with its version identifier and timestamp.
8. **Given** a policy pack, **When** the report or export is produced, **Then** it shows overall status per person (confirmed only when every covered document is confirmed) and per-document status for each person.

---

### User Story 4 - Group managers record in-person briefings (Priority: P2)

At the morning huddle a charge nurse (manager of an Outline group) opens the request from the banner menu, chooses **Record in person**, ticks the attendees from the members of their group who are in the audience, and saves. Each is recorded as "In person — recorded by Ana Ruiz". Alternatively they upload the paper sign-in sheet as a CSV with an `email` column and an optional `date` column.

**Why this priority**: Required by healthcare and retail partners whose staff are briefed in person, but the feature delivers value without it.

**Independent Test**: As a group manager whose group is in a request's audience, record two members in person and import a CSV with valid, unknown and out-of-scope emails; verify records, recorder, briefing dates and the per-row result report.

**Acceptance Scenarios**:

1. **Given** a user who manages a group that is part of the request's audience (or any group when the request targets Everyone), **When** they record attendees in person, **Then** an acknowledgement with method "in person", recorder and briefing date (default today) is created for each selected person who is an audience member, a current member of that managed group, and outstanding in the current round.
2. **Given** a group manager, **When** they try to record someone who is not a member of a group they manage, or who is not in the audience, **Then** that person is rejected and nothing is recorded for them.
3. **Given** a CSV sign-in sheet of up to 2,000 data rows, **When** it is imported, **Then** each row is processed under the same rules and the manager receives a result listing recorded, already confirmed, unknown email, not in audience, not in your group and invalid date rows.
4. **Given** a CSV with more than 2,000 data rows, or that is not a valid CSV with an `email` column, **When** it is uploaded, **Then** it is rejected without recording anything.
5. **Given** a briefing date that is in the future or before the current round started, **When** it is submitted, **Then** that row is rejected as an invalid date.
6. **Given** a person who already confirmed in the current round by any method, **When** they are recorded in person, **Then** the existing acknowledgement is kept unchanged and reported as already confirmed.

---

### User Story 5 - Owner manages an open request: audience, due date, rounds, close, withdraw (Priority: P2)

Owners change the audience, due date or message of an open request; when the policy changes materially they choose **Ask everyone again** to start a new round; they close a request; and they withdraw one started by mistake (wrong audience or due date).

**Why this priority**: Needed for real-world operation over the life of a policy, but a first request can run without it.

**Independent Test**: Run a request through audience change, due-date change, a second round, closing, and separately a withdrawal after some confirmations; verify state, emails, banners and that all acknowledgements remain in the audit record.

**Acceptance Scenarios**:

1. **Given** an open request, **When** the owner adds people or groups, **Then** the new audience members receive the first email, see the banner and are granted view access if needed; **When** they remove someone, **Then** that person stops seeing the banner and receiving reminders, and any acknowledgement they already gave is retained.
2. **Given** an open request, **When** the owner changes the due date, **Then** reminder slots and Overdue status follow the new date.
3. **Given** an open request in round N, **When** the owner chooses **Ask everyone again**, **Then** round N+1 starts, every current audience member becomes outstanding and receives a new email, links from round N stop working, and round N acknowledgements stay in the report under "Earlier rounds".
4. **Given** an owner edits a covered document during an open request, **When** the edit is saved, **Then** no new round starts, existing acknowledgements are unchanged, and the report shows which people confirmed an earlier version than the current one.
5. **Given** an open request, **When** the owner closes it, or 30 days pass after the due date, **Then** banners, To confirm entries, email links and reminders stop, and the report and export remain available.
6. **Given** an open request, **When** the owner withdraws it, **Then** banners, To confirm entries, email links and reminders stop immediately and the request no longer appears in the document's normal request history; **if any acknowledgements were given**, the request and its acknowledgements are retained as a withdrawn request visible to workspace admins (and in the export/audit log), never deleted.
7. **Given** a closed or withdrawn request, **When** an owner tries to change, re-ask or confirm it, **Then** the action is rejected.

---

### User Story 6 - Groups stay in sync and everyone in the audience can open what they must confirm (Priority: P2)

When someone joins a group in an open request's audience, they are added to the audience, get view access to covered documents if needed, and receive the first email. When someone leaves the group, they leave the audience unless they already confirmed. Contractors who are guests and viewers who cannot see the collection can still read and confirm the policy.

**Why this priority**: Keeps long-running requests accurate as teams change and ensures nobody is asked to confirm a page they cannot open.

**Independent Test**: Add and remove users from an audience group during an open request; verify audience membership, access grants, emails, and report rows.

**Acceptance Scenarios**:

1. **Given** an open request whose audience includes group G, **When** a user joins G, **Then** they are added to the audience, receive the first email, and gain view access to every covered document they cannot already open.
2. **Given** an open request whose audience includes group G, **When** a user leaves G and is not otherwise in the audience, **Then** they are removed from the audience if they have not confirmed in any round, and kept (with their acknowledgement) if they have.
3. **Given** an audience member who cannot open a covered document, **When** they are added to the request, **Then** they get view-only access to that document, shown in the document's sharing panel as granted by the request owner for this acknowledgement request.
4. **Given** view access would be granted to people the requesting owner is not allowed to share the document with (for example guests when the workspace does not allow sharing with guests, or a document whose sharing is restricted), **When** the request is created or a member joins later, **Then** those people are not granted access and are listed to the owner as unable to open the policy instead.
5. **Given** a person was granted view access only by a request and is later removed from the audience without having confirmed, or the request is withdrawn, **When** the change is applied, **Then** the access granted by the request is removed (access they had from elsewhere is unaffected).
6. **Given** the owner who started the request no longer has edit access to the document, **When** a new member joins an audience group, **Then** the member is added to the audience but no new access is granted on that owner's behalf, and current owners are informed.

---

### User Story 7 - Policy packs (Priority: P3)

When a document has nested documents, the owner can choose to cover them too (for example the Employee Handbook and its 12 chapters). The banner on each covered document shows "3 of 13 documents confirmed" and links to the next unconfirmed one.

**Why this priority**: Valuable for handbooks, but single-document requests cover most use cases.

**Independent Test**: Start a pack request on a document with nested documents; confirm some; verify per-document banners, the pack counter, next-document link and overall status.

**Acceptance Scenarios**:

1. **Given** a pack request, **When** an audience member confirms one covered document, **Then** an acknowledgement is recorded for that document only and the banner on every covered document shows the updated "x of n documents confirmed".
2. **Given** a pack request, **When** the person has confirmed every covered document in the round, **Then** their overall status is Confirmed; otherwise Outstanding/Overdue.
3. **Given** the set of covered documents is fixed when the request starts (or the round begins), **When** nested documents are added, removed, archived or deleted later, **Then** the covered set changes only when the owner explicitly updates the request; archived or deleted covered documents stay in the record with their acknowledged versions.
4. **Given** a pack request from the email, **When** the person taps Acknowledge, **Then** the confirm page lists every covered document's text and records acknowledgements for all outstanding covered documents in one confirmation.

---

### User Story 8 - Assistant and integration access (Priority: P3)

Users can list the requests they need to confirm and read a request's status through the assistant (MCP) interface and API with the same permissions as the app.

**Why this priority**: Requested by API & MCP; not required for design-partner cycles.

**Independent Test**: Using an API key/assistant connection, list To confirm requests and fetch a request; verify results match the app and respect privacy rules.

**Acceptance Scenarios**:

1. **Given** a connected assistant, **When** it lists or fetches requests, **Then** it receives exactly what the user could see in the app (own status and overall progress, or the full report for owners/admins).
2. **Given** a connected assistant or API key, **When** it tries to confirm an acknowledgement, **Then** confirmation is refused; confirmations require the person themselves via the app session, the email confirm page, or an in-person record.

---

### Edge Cases

- **Email forwarded to another address or shared tablet**: the link only ever acknowledges for the original recipient; the page names the person ("Confirming as Ana Ruiz — not you? Don't confirm") and the record notes the method "from email" with the confirming device's IP address and browser.
- **Email scanners and link previews**: opening a link never records anything; only the explicit confirm action does.
- **Unauthenticated policy view**: the email page shows only the covered document(s) of that request in read-only form — no navigation, search, comments, other documents, or sharing — and only while the link is valid.
- **Large audiences**: "Everyone" in a 10,000-person workspace resolves completely; requests over 10,000 people are rejected with a clear message before anything is created or sent.
- **Overlapping audience sources**: a person who is both named directly and in a group appears once; removing one source keeps them if another source still applies.
- **Deleted or suspended users**: excluded from outstanding counts and reminders; their name and email at the time of the request are retained in the record so evidence remains readable after the account is deleted.
- **Document archived, moved, trashed or permanently deleted**: the request closes (if open) and all acknowledgements, the acknowledged versions' text and the audience record are retained for the retention period.
- **Request owner leaves the workspace**: the request continues; any current editor of the document or admin can manage it; export emails go to the person who requested the export.
- **Due date in the past or more than one year ahead when creating/updating**: rejected.
- **Typed name requirement turned on after some people confirmed**: existing acknowledgements remain valid; the requirement applies only to new confirmations.
- **Feature turned off at workspace level or by the server flag**: banners, To confirm, reminders, email confirmations and new requests stop; reports, exports and stored data remain available to admins.
- **Concurrent confirmations** (app and email at the same moment, double taps): exactly one acknowledgement per person per covered document per round.
- **Request on a document the user can read but whose collection they cannot**: they can confirm the document only.
- **Clock and time zones**: due dates are shown in the viewer's time zone; "on the due date" reminders use the workspace's default time zone when the recipient's is unknown.

## Requirements *(mandatory)*

### Functional Requirements

**Starting and managing requests**

- **FR-001**: Users who can edit a document, and workspace admins, MUST be able to start an acknowledgement request on a published, non-archived, non-template document; drafts, templates, archived documents and public share links MUST NOT be eligible.
- **FR-002**: A document MUST have at most one open request at a time; previous closed requests MUST remain listed in the document's report history for owners and admins.
- **FR-003**: A request MUST capture: audience (any mix of individual users, groups and Everyone in the workspace, the latter covering members, viewers and guests), due date (default 14 days from now), optional message, whether a typed name is required, and whether nested documents are covered (policy pack).
- **FR-004**: The request dialog MUST show a live count of distinct audience members and of people who will be granted view access, broken down by guests and others, before sending.
- **FR-005**: The system MUST reject requests whose resolved audience exceeds 10,000 people or is empty.
- **FR-006**: Owners (users who can edit the document) and admins MUST be able to change the audience, due date and message of an open request, start a new round, close it, and withdraw it.
- **FR-007**: Requests MUST close automatically 30 days after the due date; closing MUST stop banners, To confirm entries, email links and reminders while keeping the report and export.
- **FR-008**: Withdrawing a request MUST stop banners, To confirm entries, email links and reminders immediately and remove the request from non-admin views. A withdrawn request with no acknowledgements MAY be deleted; a withdrawn request with any acknowledgement MUST be retained with its acknowledgements and marked withdrawn, visible to workspace admins and included in the audit log.

**Audience and access**

- **FR-009**: Group-based audiences MUST stay in sync while the request is open: users who join an audience group are added and receive the first email; users who leave are removed unless they have confirmed in any round of the request or are in the audience through another source.
- **FR-010**: Audience members who cannot open a covered document MUST be granted view-only access to it when added (at creation, through a later group join, or through an audience update), for every covered document of a policy pack. Grants MUST be visible in the document's sharing panel as made on behalf of the requesting owner for this request.
- **FR-011**: Access MUST only be granted where the acting owner is currently permitted to share that document with that person under the workspace's and document's sharing rules; people who cannot be granted access MUST be reported to owners rather than silently given access.
- **FR-012**: Access granted solely by a request MUST be removed when the person leaves the audience without confirming or when the request is withdrawn; access from other sources MUST NOT be affected.

**Confirming**

- **FR-013**: Audience members MUST see a banner on every covered document and the request in their To confirm list until they confirm in the current round or the request closes.
- **FR-014**: Confirming in the app MUST record: the person, the method "in the app", the time, the typed name if required, IP address and browser (user agent), the covered document, and the exact document version displayed to the person when they confirmed.
- **FR-015**: Each person MUST have at most one acknowledgement per covered document per round; repeated confirmations MUST return the existing acknowledgement without changes, including under concurrent submissions.
- **FR-016**: When typed names are required, every confirmation path used by the person themselves (app and email page) MUST require a non-empty typed name; in-person records MUST NOT require one.
- **FR-017**: Only the audience member themselves MUST be able to confirm for themselves; confirmation through API keys or assistant (MCP) connections MUST NOT be allowed.
- **FR-018**: Once given, an acknowledgement MUST NOT be editable or deletable by any user, including admins, for the retention period.

**Email and reminders**

- **FR-019**: The first email MUST be sent to each audience member when they join the request (at creation, through a later group join or audience update, and at the start of each new round), after the request is saved. Subject: "Please confirm: <title> (due <date>)"; body: message, due date, the first 600 characters of the policy, **Open policy** and **Acknowledge**.
- **FR-020**: Reminders MUST be sent to outstanding members 3 days before the due date, on the due date, and weekly afterwards until the person confirms or the request closes; each reminder slot MUST be sent at most once per person per round, and no person MUST receive more than one acknowledgement email per request per calendar day (including nudges).
- **FR-021**: The acknowledgement emails MUST always be sent to outstanding audience members regardless of notification preferences; an in-app notification ("Acknowledgement requested") MUST also be created and MUST respect the user's in-app and chat notification settings.
- **FR-022**: The **Acknowledge** link MUST work without a session and MUST be bound to a single audience member, request and round; it MUST be unforgeable without the server secret and MUST stop working when the request is closed or withdrawn, a new round starts, the person is removed from the audience, the person is suspended or deleted, or the feature is turned off.
- **FR-023**: Opening the Acknowledge link MUST NOT record an acknowledgement; it MUST show a page naming the person, showing the covered policy text read-only, and offering an explicit confirm action (with typed name if required). Confirming on that page MUST record an acknowledgement with method "from email", the version shown, and the confirming device's IP address and browser.
- **FR-024**: The email page MUST show only the covered documents of that request, MUST NOT expose any other workspace content, and MUST show the existing confirmation (without recording anything) if the person already confirmed in the current round.
- **FR-025**: Requests to the email link and confirm page MUST be rate limited.

**In-person briefings**

- **FR-026**: Users who manage a group that is part of the request's audience (any group when the audience is Everyone) MUST be able to record in-person acknowledgements for people who are both audience members and current members of a group they manage, individually from a picker or by uploading a CSV sign-in sheet.
- **FR-027**: In-person acknowledgements MUST store method "in person", who recorded them, the briefing date (from the sheet, default today), the time recorded, and the document version current at the time of recording.
- **FR-028**: Briefing dates MUST NOT be in the future or earlier than the start of the current round.
- **FR-029**: CSV sheets MUST have an `email` column and optional `date` column, MUST contain at most 2,000 data rows, and MUST be rejected entirely if malformed or over the limit; the uploaded file MUST belong to the uploader's workspace. For valid sheets, every row MUST be processed and a per-row result returned (recorded, already confirmed, unknown email, not in audience, not in your group, invalid date); email matching MUST be exact and case-insensitive within the workspace.

**Changes and rounds**

- **FR-030**: **Ask everyone again** MUST start a new round: all current audience members become outstanding and receive the first email again, earlier rounds' acknowledgements remain unchanged and visible as "Earlier rounds".
- **FR-031**: Edits to covered documents during an open request MUST NOT start a new round or change existing acknowledgements; the report MUST indicate which acknowledgements refer to an earlier version than the current one.
- **FR-032**: For policy packs, the covered set MUST be fixed when the request starts and change only when an owner updates it; a person's overall status MUST be Confirmed only when every covered document is confirmed in the current round.

**Reporting, privacy and evidence**

- **FR-033**: A person's status MUST be: Confirmed (all covered documents confirmed in the current round), Overdue (not confirmed after the due date), Outstanding (otherwise), or Left the workspace (suspended or deleted, excluded from outstanding counts, keeping their acknowledgements).
- **FR-034**: Anyone who can read the document MUST be able to see the request's existence, due date, message, overall progress ("x of y confirmed") and their own status; only owners (document editors) and workspace admins MUST be able to see per-person status, names, method, recorder, typed names, versions, IP addresses and browsers. This MUST be enforced by the server for every access path (interface, API, list endpoints, live updates, assistant tools), not only by hiding interface elements.
- **FR-035**: Progress MUST update live for everyone viewing the document; per-person details MUST be delivered live only to owners and admins.
- **FR-036**: The Report MUST list every audience member with status, response time, method, recorded by, typed name, briefing date, acknowledged version, IP address and browser, for the current round and collapsed earlier rounds; it MUST support filtering by status, group and method.
- **FR-037**: **Nudge** MUST send one extra reminder to every outstanding member, subject to FR-020's daily limit.
- **FR-038**: **Export evidence** MUST run in the background and email the requesting owner a download link when ready, available only to that person (and admins). The ZIP MUST contain a CSV with one row per audience member per round (name, email, status, acknowledged at, method, recorded by, typed name, briefing date, document, acknowledged version identifier and timestamp), a header with document title, request start, due and close dates and export time, and a PDF of each distinct acknowledged document version plus the version current at export, each labelled with its version identifier and timestamp.
- **FR-039**: Acknowledgement records, the audience record (including each person's name and email at the time) and the text of every acknowledged version MUST be retained for at least seven years from the acknowledgement, regardless of document archival or deletion, user suspension or deletion, or request closure or withdrawal; only deletion of the whole workspace removes them earlier.
- **FR-040**: The system MUST write audit events, visible in the workspace audit log to admins, for: request created, updated, confirmed (with method), recorded in person, re-asked, closed, withdrawn, exported, and access granted or revoked by a request.

**Configuration and integrations**

- **FR-041**: Workspace admins MUST be able to turn the feature on or off (on by default); turning it off MUST hide banners and To confirm entries, stop reminders, disable email confirmation and new requests, and keep all data and admin access to reports and exports.
- **FR-042**: The feature MUST be controllable by a server-level switch for staged rollout and MUST be available on Business and Enterprise cloud plans and in every self-hosted edition.
- **FR-043**: The assistant (MCP) interface MUST offer listing the user's requests and reading a request, applying FR-034; it MUST NOT offer confirming (FR-017).

### Key Entities *(include if feature involves data)*

- **Acknowledgement Request**: A request on one document (optionally covering its nested documents as a fixed covered set) in a workspace; who started it; audience definition (individual users, groups, Everyone); message; typed-name requirement; due date; current round number; state (open, closed, withdrawn) with timestamps.
- **Covered Document**: A document included in a request — the starting document and, for packs, the nested documents fixed at start or by owner update.
- **Audience Member**: A person in a request's audience, with the source(s) that put them there (direct, group, Everyone), when they were added, their name and email at the time, and whether view access was granted by the request.
- **Round**: A numbered cycle of a request; starts at 1 and increments with Ask everyone again; status and progress are computed for the current round.
- **Acknowledgement**: An immutable record that a person confirmed a covered document in a round: method (in the app, from email, in person), time, acknowledged document version, typed name, IP address and browser, recorder and briefing date for in-person records.
- **Acknowledged Version Snapshot**: The text of a document version that at least one acknowledgement refers to, retained for the evidence period independently of the document's lifecycle.
- **Reminder Delivery**: A record that a given email (first, slot reminder or nudge) was sent to a person for a request and round, used to guarantee once-per-slot and once-per-day limits.
- **Evidence Export**: A background export of a request's report and acknowledged versions, owned by the requesting user and delivered by email link.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A frontline audience member can go from opening the email on a phone to a recorded acknowledgement in under 1 minute without signing in, in at least 90% of moderated test sessions.
- **SC-002**: A policy owner without admin rights can start a request for a 600-person audience in under 3 minutes and without admin involvement.
- **SC-003**: For 100% of acknowledgements, the evidence export identifies who, when, how and the exact version text they acknowledged; Tallis Payments' auditor accepts the export without rework.
- **SC-004**: 0 acknowledgements are recorded by email link prefetching, scanners or tampered links in security testing, and 0 per-person details are disclosed to non-owner, non-admin readers through any access path.
- **SC-005**: 0 acknowledgements are lost or altered after document archival/deletion, user deletion, request closure or request withdrawal, verified by retention tests over all lifecycle paths.
- **SC-006**: Progress counts reflect a new confirmation for viewers within 5 seconds.
- **SC-007**: Nobody receives more than one acknowledgement email per request per day, and no reminders are sent after a person confirms or the request closes (verified across a full request lifecycle).
- **SC-008**: A request for "Everyone" in a 10,000-person workspace is created and all first emails are queued within 5 minutes; an evidence export for 10,000 people is delivered within 15 minutes.
- **SC-009**: At least 3 of 4 design partners run their annual policy cycle in the product before GA; at least 40% of confirmations in frontline workspaces come from email.
- **SC-010**: Median time to 90% confirmed is tracked per request and, for design partners, improves on their previous process.

## Assumptions

- **Withdrawal never deletes evidence** (PRD §5.7 and §7 vs. G1): the PRD says withdrawing removes the request with its responses by cascade. That contradicts "nobody edits or deletes an acknowledgement once it has been given" and seven-year retention. Decision: a withdrawn request with zero acknowledgements may be deleted; otherwise it is retained and marked withdrawn, hidden from non-admin views (so no stale banner or confusing report row), and visible to admins and in the audit log.
- **Records outlive documents and users**: acknowledgements, audience records (with name/email snapshot) and acknowledged version text are never removed by deletion of a document, revision, or user; only workspace deletion removes them.
- **The evidence export includes the versions people acknowledged** (PRD §5.6/§7 vs. G1): the PRD exports only the current text and only the current round. Because edits during a request don't reset confirmations (FR-031), people can acknowledge different versions; the export therefore includes every acknowledged version's text, the current version, and all rounds.
- **The version recorded is the one shown to the person**, not merely the latest at the time of confirmation, so a concurrent edit cannot attribute a confirmation to text the person never saw.
- **Per-person data is never sent to plain readers** (PRD §7 Live updates and §9 `info`/`list` vs. G4): the PRD's live update carries each full response (including IP and browser) to every document viewer, and the info/list endpoints return responses to anyone who can read the document. Decision: readers receive only progress counts and their own status; per-person details go only to owners and admins, enforced server-side.
- **The email link opens a confirm page; it does not confirm on load**: email security scanners and link previews routinely fetch links, which would create false acknowledgements and undermine G1. One explicit tap on the page still meets G2.
- **Email link scope**: the token is bound to audience member, request and round (the PRD's id-only token would let a round-1 link confirm a materially changed round-2 policy) and stops working on close, withdrawal, new round, removal, suspension/deletion or feature disablement. The PRD's "valid while the request is open" holds within a round.
- **Forwarded emails**: anyone holding a forwarded link can confirm for the original recipient; this is accepted to meet G2 for shared tablets, mitigated by naming the person on the page, scoping the page to the covered policy only, recording device details, and labelling the method "from email" so auditors can weigh it.
- **Typed name applies to email confirmations too**; the PRD's one-tap email flow would otherwise bypass the requirement.
- **In-person recording is limited to members of groups the recorder manages** (PRD §11): the PRD lets any manager of any group (every group for Everyone requests) record for anyone in the audience, which would let any group manager attest on behalf of any employee. Decision: managers record only for current members of a group they manage who are in the audience.
- **Access grants follow sharing rules** (PRD FR-4): granting view access is a permission change made on the owner's behalf, including later group joins that a group manager (not a document editor) can trigger. Decision: grants happen only where the owner may currently share with that person, are labelled as made by the request, and are removed if the person leaves the audience without confirming or the request is withdrawn.
- **"Everyone" includes guests** as the PRD states (contractors must confirm); the dialog shows how many guests will gain access before sending.
- **Assistant/API confirmation is excluded**: an attestation that a person read a policy must come from the person; MCP gets read-only tools. This narrows the PRD's `confirm_acknowledgement` tool.
- **Policy packs** (open question 1): overall status is Confirmed only when every covered document is confirmed; the report and export show per-document status. The covered set is fixed at start and changes only when an owner updates the request. The email confirm page acknowledges all outstanding covered documents at once.
- **Uniqueness is per person, covered document and round** (resolving the PRD's inconsistency between §7 and §8).
- **Email excerpt localisation** (open question 2): not localised; excerpt is in the document's language.
- **Out of scope**: comprehension quizzes, "only people who confirmed more than N months ago" re-ask filters, Microsoft Teams cards, legally binding e-signatures, approval workflows, GRC integrations, Slack beyond existing chat notifications.
- **Due date bounds**: must be in the future and at most one year ahead.
- **Reminder timing**: slots are evaluated hourly; "on the due date" uses the recipient's time zone or the workspace default.
- **Closed requests remain accessible** to owners and admins for report and export; closed requests cannot be reopened (a new request is started instead).
- **Retention of IP/browser data** follows the acknowledgement's seven-year retention, as it is part of the evidence; it is visible only to owners and admins.
- **Dependencies**: existing document permissions and sharing, groups and group manager role, revisions history, email delivery, in-app notifications and settings, real-time updates, background exports (file operations) and PDF rendering, audit log, workspace feature settings and plan entitlements.
- **Project constitution** is an unfilled template, so no additional governance constraints were applied beyond the repository's AGENTS.md guidance.
